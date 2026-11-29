"""Audit the 14 NHANES food caches against USDA FNDDS and released human days.

Inputs are the read-only upstream data, USDA FNDDS ZIPs, CDC XPT and the
seeded manual review in checks/03_fuzzy_review.csv.
Outputs are checks/02_density_table.csv, 02_extremes.csv, 02_extreme_rows.csv,
02_energy_audit.md, 02_results.json and 03_reference_coverage.md.
Run from REC with its Python venv.
"""

import json
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__" and not sys.flags.isolated:
    raise SystemExit(subprocess.call([sys.executable, "-IB", str(Path(__file__).resolve())]))
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.sparse import coo_matrix
from scipy.spatial.distance import cdist

from energy_common import (
    CDC_URL, CELLS, CHECKS, FNDDS_DOWNLOADS, FNDDS_URL, METHODS, MODELS, NUTRIENTS, PAPER, PLAN_MAE,
    load_cache, load_cdc, load_human, load_reference, normalize, parse_ingredients, reference_url,
)
from energy_reference import (
    CLASSES, FUZZY_THRESHOLD, SAMPLE_SEED, classify_names, coverage_totals, exact_reference,
    fuzzy_reference, fuzzy_sample, reference_coverage, summarize_classes,
)
from nhanes_common import load_human as load_human_totals

REPLICATES = 2000
SEED = 0
PROFILE_SCALES = np.array([100, 10, 10, 10, 10, 10])
PROFILE_CLOSE = np.array([2, 0.25, 0.25, 0.25, 0.25, 0.25])


def summarize_errors(truth, prediction, theta):
    errors = prediction - truth
    return {
        "n": int(len(errors)), "mae": float(abs(errors).mean()),
        "signed_error": float(errors.mean()), "pred_mean": float(prediction.mean()),
        "observed_mean": float(truth.mean()),
        "bias_pct_vs_theta": float(100 * abs(prediction.mean() - theta) / theta),
    }


def densities(rows):
    # A zero-gram row has no defined density. Negative grams can still identify a
    # profile because energy and nutrients are signed totals scaled by grams.
    return rows[NUTRIENTS].div(rows["grams_eaten"].replace(0, np.nan), axis=0) * 100


def atwater(profile):
    return 4 * profile["protein"] + 4 * profile["carb"] + 9 * profile["fat"]


def cache_density_table(rows):
    names = rows["matched_desc"]
    per100 = densities(rows)
    by_description = per100.groupby(names, sort=True)
    table = by_description.agg(["min", "median", "max"])
    table.columns = [f"{nutrient}_per100_{stat}" for nutrient, stat in table.columns]
    table.insert(0, "rows", rows.groupby(names).size())
    table.insert(1, "nonzero_gram_rows", by_description["energy"].count())

    # Allow cent rounding of each scaled quantity. Intersect all resulting
    # intervals, including signed rows. The midpoint estimates a common profile.
    rounding_radius = 0.005000001 * 100 / rows["grams_eaten"].abs().replace(0, np.nan)
    lower = per100.sub(rounding_radius, axis=0).groupby(names).max()
    upper = per100.add(rounding_radius, axis=0).groupby(names).min()
    consistent = lower.le(upper)
    central = ((lower + upper) / 2).where(consistent, by_description.median())
    for nutrient in NUTRIENTS:
        table[f"{nutrient}_rounding_consistent"] = consistent[nutrient].where(central[nutrient].notna())
        table[f"{nutrient}_per100_profile"] = central[nutrient]
    table["all_six_rounding_consistent"] = consistent.all(axis=1).where(central["energy"].notna())
    for label, values in (("atwater_per100", atwater(per100)),
                          ("energy_minus_atwater_per100", per100["energy"] - atwater(per100))):
        stats = values.groupby(names).agg(["min", "median", "max"])
        table = table.join(stats.add_prefix(f"{label}_"))
    table["atwater_per100_profile"] = atwater(central)
    table["energy_minus_atwater_per100_profile"] = central["energy"] - atwater(central)

    energy_by_cell = rows.groupby(["matched_desc", "cell"], observed=True)["energy"].sum().unstack(fill_value=0)
    shares = energy_by_cell.div(energy_by_cell.sum(axis=0), axis=1)
    return table.join(shares.add_prefix("pred_energy_share_")), central, lower, upper


def profile_matches(table, central, lower, upper, reference):
    code_rank = dict(zip(reference["food_code"], reference.index, strict=True))
    alpha_rank = {code: rank for rank, code in enumerate(reference.sort_values("key")["food_code"])}
    reference = reference.dropna(subset=NUTRIENTS).reset_index(drop=True)
    profiles = reference[NUTRIENTS].to_numpy()
    findings = []
    for name, row in table.loc[table["density_mismatch"]].iterrows():
        query = central.loc[name].to_numpy()
        distance = cdist([query / PROFILE_SCALES], profiles / PROFILE_SCALES)[0]
        exact = ((profiles >= lower.loc[name].to_numpy()) & (profiles <= upper.loc[name].to_numpy())).all(axis=1)
        close = (np.abs(profiles - query) <= PROFILE_CLOSE).all(axis=1)
        pool = np.flatnonzero(exact)
        classification = "rounding-compatible"
        if not len(pool):
            pool = np.flatnonzero(close)
            classification = "close"
        if not len(pool):
            pool = np.arange(len(reference))
            classification = "nearest only"
        best = reference.iloc[pool[distance[pool].argmin()]]
        own_code, other_code = int(row["reference_food_code"]), int(best["food_code"])
        own_words, other_words = set(row["key"].split()), set(best["key"].split())
        findings.append({
            "matched_desc": name, "nearest_desc": best["description"], "nearest_food_code": other_code,
            "profile_match_class": classification,
            "rounding_compatible_candidates": int(exact.sum()), "close_candidates": int(close.sum()),
            "profile_scaled_distance": float(distance[best.name]),
            "nearest_energy_per100": float(best["energy"]),
            "code_rank_distance": abs(code_rank[own_code] - code_rank[other_code]),
            "alphabetical_rank_distance": abs(alpha_rank[own_code] - alpha_rank[other_code]),
            "description_token_jaccard": len(own_words & other_words) / len(own_words | other_words),
        })
    return pd.DataFrame(findings).set_index("matched_desc")


def decompose(pred_energy, human_energy, pred_items, human_items, pred_grams, human_grams):
    """Return log ratios and exact additive LMDI contributions using calendar-day means."""
    item_ratio = pred_items / human_items
    portion_ratio = (pred_grams / pred_items) / (human_grams / human_items)
    density_ratio = (pred_energy / pred_grams) / (human_energy / human_grams)
    energy_ratio = pred_energy / human_energy
    log_ratios = np.log([item_ratio, portion_ratio, density_ratio])
    log_energy = np.log(energy_ratio)
    log_mean = human_energy if log_energy == 0 else (pred_energy - human_energy) / log_energy
    assert np.isclose(log_ratios.sum(), log_energy, atol=1e-12)
    assert np.isclose((log_ratios * log_mean).sum(), pred_energy - human_energy, atol=1e-9)
    return {
        "energy_ratio": energy_ratio, "log_energy_ratio": log_energy,
        "factors": {
            name: {"ratio": float(np.exp(change)), "log_ratio": float(change),
                   "contribution_kcal": float(change * log_mean)}
            for name, change in zip(("items", "grams_per_item", "kcal_per_gram"), log_ratios, strict=True)
        },
    }


def fit_nnls(matrix, target):
    scale = np.sqrt(np.asarray(matrix.power(2).sum(axis=0)).ravel())
    scale[scale == 0] = 1
    design = matrix.multiply(1 / scale).tocsr()

    def loss(weights):
        residual = design @ weights - target
        return 0.5 * (residual @ residual), design.T @ residual

    fit = minimize(loss, np.zeros(matrix.shape[1]), jac=True, method="L-BFGS-B",
                   bounds=[(0, None)] * matrix.shape[1],
                   options={"ftol": 1e-14, "gtol": 1e-8, "maxiter": 2000})
    assert fit.success, fit.message
    return fit.x / scale


def ingredient_matrix(ingredients, ids, keys):
    day = ids.get_indexer(ingredients.index)
    column = keys.get_indexer(ingredients["key"])
    grams = ingredients["grams"].to_numpy()
    present = day >= 0
    # One nuisance column accounts for grams of low-support ingredients.
    column = np.where(column < 0, len(keys), column)
    return coo_matrix((grams[present], (day[present], column[present])),
                      shape=(len(ids), len(keys) + 1)).tocsr()


def validate_nnls(train, test, train_ingredients, test_ingredients, reference):
    test_eligible = test[test["energy"].notna() & test["ingr_amount_proc"].gt(0)]
    rng = np.random.default_rng(SEED)
    held_out = pd.Index(np.sort(rng.choice(test_eligible.index, size=len(test_eligible) // 4, replace=False)))
    train_ids = train.index[~train.index.isin(held_out) & train["energy"].notna() & train["ingr_amount_proc"].gt(0)]
    candidates = train_ingredients.loc[train_ingredients.index.isin(train_ids) & train_ingredients["grams"].gt(0)]
    support = candidates.reset_index().groupby("key")["id"].nunique()
    support = support[support >= 20]
    keys = support.index
    train_matrix = ingredient_matrix(train_ingredients, train_ids, keys)
    fitted = fit_nnls(train_matrix, train.loc[train_ids, "energy"].to_numpy())
    test_matrix = ingredient_matrix(test_ingredients, held_out, keys)
    grams_total = np.asarray(test_matrix.sum(axis=1)).ravel()
    grams_supported = grams_total - test_matrix[:, -1].toarray().ravel()
    observed = test.loc[held_out, "energy"].to_numpy()
    predicted = test_matrix @ fitted
    official = reference.set_index("key")["energy"].reindex(keys) / 100
    shared = official.notna().to_numpy()
    official_profile = fitted.copy()
    official_profile[np.flatnonzero(shared)] = official.to_numpy()[shared]
    hybrid = test_matrix @ official_profile
    residual = 100 * (fitted[:-1][shared] - official.to_numpy()[shared])
    shared_grams = float(test_matrix[:, np.flatnonzero(shared)].sum())
    status = {
        "train_day1_n": len(train_ids), "held_out_day2_n": len(held_out),
        "minimum_positive_gram_train_days": 20, "supported_descriptions": len(keys),
        "other_kcal_per_gram": float(fitted[-1]), "shared_descriptions": int(shared.sum()),
        "shared_fndds_gram_fraction": shared_grams / grams_total.sum(),
        "supported_gram_fraction": float(grams_supported.sum() / grams_total.sum()),
        "shared_description_mae_kcal_per100": float(np.abs(residual).mean()),
        "shared_description_median_abs_error_kcal_per100": float(np.median(np.abs(residual))),
        "shared_description_signed_error_kcal_per100": float(residual.mean()),
        "shared_description_correlation": float(np.corrcoef(fitted[:-1][shared], official.to_numpy()[shared])[0, 1]),
    }
    for label, mask in {
        "all_held_out": np.ones(len(held_out), dtype=bool),
        "at_least_90_pct_supported_grams": grams_supported >= 0.9 * grams_total,
        "fully_supported_grams": grams_supported == grams_total,
    }.items():
        status[label] = {
            "nnls": summarize_errors(observed[mask], predicted[mask], observed.mean()),
            "fndds_where_shared_nnls_elsewhere": summarize_errors(observed[mask], hybrid[mask], observed.mean()),
        } if mask.any() else {"n": 0}
    return status


def baseline(caches, human):
    grouped = {}
    for cell, rows in caches:
        prediction = rows.groupby("id")["energy"].sum()
        grouped[cell] = pd.concat({"human": human, "cache": prediction}, axis=1, join="inner").sort_index()
    for method, target in PLAN_MAE.items():
        maes = [abs(frame["cache"] - frame["human"]).mean() for (_, s), frame in grouped.items() if s == method]
        assert abs(np.mean(maes) - target) < 0.1, (method, maes)
    return grouped


def human_benchmark(test, ingredient_rows, cdc, reference):
    lines = cdc[cdc["id"].isin(test.index)]
    measured = lines.dropna(subset=["grams"]).copy()
    days = measured.groupby("id").agg(food_lines=("food_line", "size"), cdc_grams=("grams", "sum"))
    counts = ingredient_rows.groupby(level=0)["grams"].agg(["size", "sum"])
    days = test[["energy", "ingr_amount_proc"]].join(days).join(counts)
    mass_error = (days["ingr_amount_proc"] - days["cdc_grams"]).abs().dropna()
    rounded_error = (days["ingr_amount_proc"] - days["sum"]).abs().dropna()
    assert len(mass_error) == test["ingr_amount_proc"].notna().sum()
    assert mass_error.max() < 0.001
    assert test["energy"].isna().equals(days["food_lines"].isna())
    blank = test["energy"].isna()
    placeholders = ingredient_rows.loc[ingredient_rows.index.isin(test.index[blank])]
    assert placeholders["key"].eq("milk, human").all() and placeholders["grams"].eq(0).all()
    days.loc[blank, "size"] = 0
    density_by_code = reference.set_index("food_code")["energy"]
    measured["fdc_energy"] = measured["food_code"].map(density_by_code) * measured["grams"] / 100
    assert measured["fdc_energy"].notna().all()
    cdc_days = measured.groupby("id")[["energy", "fdc_energy"]].sum()
    facts = {
        "n": len(days), "blank_energy": int(blank.sum()), "blank_zero_gram_placeholders": len(placeholders),
        "nonblank_grams_n": len(mass_error), "max_grams_difference_vs_cdc": float(mass_error.max()),
        "median_abs_grams_difference_vs_rounded_ingredient_list": float(rounded_error.median()),
        "max_abs_grams_difference_vs_rounded_ingredient_list": float(rounded_error.max()),
        "official_grams_lines": len(measured),
        "reference_cdc_food_code_validation": summarize_errors(
            cdc_days["energy"], cdc_days["fdc_energy"], cdc_days["energy"].mean()),
    }
    return days.rename(columns={"size": "items", "ingr_amount_proc": "grams"}).fillna(0), facts


def line_signatures(rows):
    # Published food indices identify lines. Compare exact names and input
    # descriptions plus the multiset of grounded components and gram amounts.
    fields = rows[["food_name", "input_desc", "matched_desc", "grams_eaten"]].copy()
    fields["grams_eaten"] = fields["grams_eaten"].round(6)
    fingerprints = pd.util.hash_pandas_object(fields, index=False).to_numpy()
    grouped = pd.DataFrame({"id": rows["id"], "food_idx": rows["food_idx"], "fingerprint": fingerprints})
    grouped = grouped.sort_values("fingerprint").groupby(["id", "food_idx"])["fingerprint"].agg(tuple)
    return grouped.sort_index()


def repeat_run(signatures):
    longest, size, copies = 0, 0, 0
    for width in range(1, len(signatures) // 2 + 1):
        for start in range(len(signatures) - 2 * width + 1):
            stop = start + width
            block = signatures[start:stop]
            while signatures[stop:stop + width] == block:
                stop += width
            length = stop - start
            if length > longest and length > width:
                longest, size, copies = length, width, length // width
    return size, copies


def fraction_details(rows, mask):
    return {
        "rows": int(mask.sum()), "row_fraction": float(mask.mean()),
        "energy_kcal": float(rows.loc[mask, "energy"].sum()),
        "energy_fraction": float(rows.loc[mask, "energy"].sum() / rows["energy"].sum()),
    }


def structure(items, lines, grams, energy):
    return {
        "items": float(items.mean()), "food_lines": float(lines.mean()), "grams": float(grams.mean()),
        "grams_per_item": float(grams.sum() / items.sum()), "kcal_per_gram": float(energy.sum() / grams.sum()),
    }


def score_cell(rows, evaluated, human, table, theta):
    rows = rows.copy()
    rows["cache_row_number"] = np.arange(2, len(rows) + 2)
    exact_duplicate = rows.drop(columns="cache_row_number").duplicated()
    rows["corrected_kcal"] = rows["grams_eaten"] * rows["matched_desc"].map(table["reference_energy_per100"]) / 100
    unmatched = rows["corrected_kcal"].isna()
    rows["corrected_kcal"] = rows["corrected_kcal"].fillna(rows["energy"])
    flagged = rows["matched_desc"].map(table["density_mismatch"])
    signatures = line_signatures(rows)
    line_index = pd.MultiIndex.from_frame(rows[["id", "food_idx"]])
    repeats = signatures.reset_index(name="signature").duplicated(["id", "signature"])
    repeat_mask = line_index.isin(signatures.index[repeats])
    repeat_or_duplicate = repeat_mask | exact_duplicate.to_numpy()
    rows["exact_duplicate"] = exact_duplicate
    rows["repeated_food_line"] = repeat_mask
    rows["flagged_density"] = flagged
    rows["unmatched_density"] = unmatched
    counts = rows.groupby("id").agg(
        items=("food_idx", "size"), lines=("food_idx", "nunique"), grams=("grams_eaten", "sum"),
        corrected=("corrected_kcal", "sum"),
    )
    counts["grams_of_repeated_lines"] = rows.loc[repeat_mask].groupby("id")["grams_eaten"].sum()
    counts["energy_of_repeated_lines"] = rows.loc[repeat_mask].groupby("id")["energy"].sum()
    counts["energy_of_exact_duplicates"] = rows.loc[exact_duplicate].groupby("id")["energy"].sum()
    counts["energy_of_union"] = rows.loc[repeat_or_duplicate].groupby("id")["energy"].sum()
    counts["corrected_energy_of_union"] = rows.loc[repeat_or_duplicate].groupby("id")["corrected_kcal"].sum()
    scored = evaluated.join(counts).fillna(0)
    human = human.loc[scored.index]
    predicted = structure(scored["items"], scored["lines"], scored["grams"], scored["cache"])
    human_summary = structure(human["items"], human["food_lines"], human["grams"], scored["human"])
    corrected = structure(scored["items"], scored["lines"], scored["grams"], scored["corrected"])
    result = {
        "original": summarize_errors(scored["human"], scored["cache"], theta),
        "corrected": summarize_errors(scored["human"], scored["corrected"], theta),
        "flagged": fraction_details(rows, flagged), "unmatched": fraction_details(rows, unmatched),
        "flagged_density_energy_kcal_removed": float((rows.loc[flagged, "energy"] - rows.loc[flagged, "corrected_kcal"]).sum()),
        "net_density_energy_kcal_removed": float((rows["energy"] - rows["corrected_kcal"]).sum()),
        "negative_gram_rows": int(rows["grams_eaten"].lt(0).sum()),
        "zero_gram_rows": int(rows["grams_eaten"].eq(0).sum()),
        "exact_duplicate": fraction_details(rows, exact_duplicate),
        "repeated_line": {**fraction_details(rows, repeat_mask), "food_lines": int(repeats.sum())},
        "repeat_or_duplicate": fraction_details(rows, repeat_or_duplicate),
        "remove_repeat_or_duplicate": summarize_errors(scored["human"], scored["cache"] - scored["energy_of_union"], theta),
        "corrected_and_remove_repeat_or_duplicate": summarize_errors(
            scored["human"], scored["corrected"] - scored["corrected_energy_of_union"], theta),
        "scored_structure": {"human": human_summary, "original": predicted, "corrected": corrected},
    }
    for key in ("original", "corrected"):
        result[f"{key}_decomposition"] = decompose(
            result[key]["pred_mean"], result[key]["observed_mean"],
            predicted["items"], human_summary["items"], predicted["grams"], human_summary["grams"],
        )
    top = counts.join(rows.groupby("id")["energy"].sum().rename("cache")).nlargest(10, "cache").copy()
    top["rank"] = np.arange(1, len(top) + 1)
    extreme_rows = rows[rows["id"].isin(top.index)].merge(top[["rank"]], left_on="id", right_index=True)
    top["human_kcal"] = evaluated["human"].reindex(top.index)
    max_line = extreme_rows.groupby(["id", "food_idx"])["grams_eaten"].sum().groupby("id").max()
    top["max_food_line_grams"] = max_line
    top["max_component_grams"] = extreme_rows.groupby("id")["grams_eaten"].max()
    top[["repeat_block_width", "repeat_block_copies"]] = [
        repeat_run(signatures.loc[person].tolist()) for person in top.index
    ]
    return result, scored[["human", "cache", "corrected"]], top, extreme_rows


def percentile(draws):
    return [float(bound) for bound in np.percentile(draws, [2.5, 97.5])]


def persona_bootstrap(scored):
    differences = {}
    comparisons = {}
    for model in MODELS:
        demo = scored[(model, "silicon_sampling")]
        persona = scored[(model, "concept_guided")]
        paired = demo.index.intersection(persona.index)
        assert demo.loc[paired, "human"].equals(persona.loc[paired, "human"])
        error_cols = ["cache", "corrected"]
        demo_error = demo.loc[paired, error_cols].sub(demo.loc[paired, "human"], axis=0).abs()
        persona_error = persona.loc[paired, error_cols].sub(persona.loc[paired, "human"], axis=0).abs()
        differences[model] = persona_error - demo_error
        values = differences[model].to_numpy()
        rng = np.random.default_rng(SEED)
        draws = np.concatenate([
            values[rng.integers(len(paired), size=(batch, len(paired)))].mean(axis=1)
            for batch in [100] * (REPLICATES // 100)
        ])
        comparisons[model] = {
            "n": len(paired),
            **{label: {"difference": float(values[:, j].mean()), "ci_95": percentile(draws[:, j]),
                       "demo_mae": float(demo_error.iloc[:, j].mean()),
                       "persona_mae": float(persona_error.iloc[:, j].mean())}
               for j, label in enumerate(("original", "corrected"))},
        }
    index = pd.Index(sorted(set.union(*(set(frame.index) for frame in differences.values()))))
    stacked = np.stack([frame.reindex(index).to_numpy() for frame in differences.values()], axis=1)
    valid = (~np.isnan(stacked[:, :, 0])).astype(float)
    values = np.nan_to_num(stacked).reshape(len(index), -1)
    rng = np.random.default_rng(SEED)
    probabilities = np.full(len(index), 1 / len(index))
    draws = []
    for _ in range(REPLICATES // 100):
        counts = rng.multinomial(len(index), probabilities, size=100).astype(float)
        model_sums = (counts @ values).reshape(100, len(MODELS), 2)
        draws.append((model_sums / (counts @ valid)[:, :, None]).mean(axis=1))
    draws = np.concatenate(draws)
    comparisons["macro"] = {
        "n_unique_respondents": len(index), "paired_n_by_model": {m: comparisons[m]["n"] for m in MODELS},
        **{label: {"difference": float(np.mean([comparisons[m][label]["difference"] for m in MODELS])),
                   "ci_95": percentile(draws[:, j])}
           for j, label in enumerate(("original", "corrected"))},
    }
    return comparisons


def reference_comparison(table, reference):
    table["key"] = normalize(table.index.to_series())
    by_key = reference.set_index("key")
    table["reference_food_code"] = table["key"].map(by_key["food_code"]).astype("Int64")
    for column in ("release", "description", "fuzzy_score"):
        if column in by_key:
            table[f"reference_{column}"] = table["key"].map(by_key[column])
    for nutrient in NUTRIENTS:
        table[f"reference_{nutrient}_per100"] = table["key"].map(by_key[nutrient])
    table["reference_atwater_per100"] = (
        4 * table["reference_protein_per100"] + 4 * table["reference_carb_per100"]
        + 9 * table["reference_fat_per100"]
    )
    reference_energy = table["reference_energy_per100"]
    gap = table["energy_per100_profile"] - reference_energy
    table["cache_minus_reference_per100"] = gap
    table["density_mismatch"] = gap.abs().gt(20) & gap.abs().gt(0.25 * reference_energy)
    return table


def json_records(frame):
    return json.loads(frame.to_json(orient="records", double_precision=12))


def density_audit(rows, estimates, reference, releases):
    table, central, lower, upper = estimates
    table = table.copy()
    table = reference_comparison(table, reference)
    attributions = [
        profile_matches(group, central, lower, upper, releases[release])
        for release, group in table.loc[table["density_mismatch"]].groupby("reference_release")
    ]
    table = table.join(pd.concat(attributions))
    rows["reference_energy"] = rows["matched_desc"].map(table["reference_energy_per100"]) * rows["grams_eaten"] / 100
    rows["energy_removed"] = (rows["energy"] - rows["reference_energy"]).fillna(0)
    table["net_kcal_removed"] = rows.groupby("matched_desc")["energy_removed"].sum()
    table["pred_energy_kcal"] = rows.groupby("matched_desc")["energy"].sum()
    table["abs_net_kcal_removed"] = table["net_kcal_removed"].abs()
    for desc, numeric in {"Apple, raw": 160, "Coffee, brewed": 23, "Almonds, unroasted": 626}.items():
        assert abs(table.at[desc, "energy_per100_profile"] - numeric) < 0.1
    flag = rows["matched_desc"].map(table["density_mismatch"])
    unmatched = rows["reference_energy"].isna()
    unique_source = table["rounding_compatible_candidates"].eq(1) | (
        table["rounding_compatible_candidates"].eq(0) & table["close_candidates"].eq(1)
    )
    pattern = table.loc[unique_source]
    row_gram_check = rows.loc[rows["grams_eaten"].eq(0), NUTRIENTS].abs().to_numpy().max()
    assert row_gram_check == 0
    density_facts = {
        "rows": len(rows), "raw_descriptions": len(table), "normalized_descriptions": int(table["key"].nunique()),
        "nonzero_gram_descriptions": int(table["nonzero_gram_rows"].gt(0).sum()),
        "all_six_rounding_consistent_descriptions": int(table["all_six_rounding_consistent"].eq(True).sum()),
        "consistent_descriptions_by_nutrient": {
            nutrient: int(table[f"{nutrient}_rounding_consistent"].eq(True).sum()) for nutrient in NUTRIENTS
        },
        "exact_reference_descriptions": int(table["reference_food_code"].notna().sum()),
        "flagged_descriptions": int(table["density_mismatch"].sum()),
        "flagged": fraction_details(rows, flag), "unmatched": fraction_details(rows, unmatched),
        "net_kcal_removed": float(rows["energy_removed"].sum()),
        "net_kcal_removed_on_flagged": float(rows.loc[flag, "energy_removed"].sum()),
        "all_cache_energy_kcal": float(rows["energy"].sum()),
        "abs_atwater_gap_description_median_kcal_per100": float(table["energy_minus_atwater_per100_profile"].abs().median()),
        "abs_atwater_gap_gt20_descriptions": int(table["energy_minus_atwater_per100_profile"].abs().gt(20).sum()),
        "profile_match_classes": table["profile_match_class"].value_counts().to_dict(),
        "unique_rounding_compatible_profiles": int(table["rounding_compatible_candidates"].eq(1).sum()),
        "unique_rounding_compatible_or_close_profiles": len(pattern),
        "unique_matches_adjacent_food_code_rank": int(pattern["code_rank_distance"].eq(1).sum()),
        "unique_matches_same_first_two_food_code_digits": int(
            (pattern["reference_food_code"] // 1_000_000).eq(pattern["nearest_food_code"] // 1_000_000).sum()),
        "unique_matches_adjacent_alphabetical_rank": int(pattern["alphabetical_rank_distance"].eq(1).sum()),
        "unique_matches_median_description_token_jaccard": float(pattern["description_token_jaccard"].median()),
        "unique_matches_median_food_code_rank_distance": float(pattern["code_rank_distance"].median()),
        "unique_matches_median_alphabetical_rank_distance": float(pattern["alphabetical_rank_distance"].median()),
    }
    top_cols = ["matched_desc", "rows", "pred_energy_kcal", "energy_per100_profile",
                "reference_energy_per100", "reference_release", "reference_description",
                "net_kcal_removed", "density_mismatch", "nearest_desc",
                "profile_match_class", "rounding_compatible_candidates", "close_candidates"]
    ranking = table.reset_index().sort_values(["abs_net_kcal_removed", "matched_desc"], ascending=[False, True])
    return table, {
        "density": density_facts,
        "top30_mismatches_by_abs_energy_impact": json_records(ranking.loc[ranking["density_mismatch"], top_cols].head(30)),
        "top30_all_changes_by_abs_energy_impact": json_records(ranking[top_cols].head(30)),
        "programmatic_examples": json_records(table.loc[["Apple, raw", "Coffee, brewed", "Almonds, unroasted"]].reset_index()[top_cols]),
    }


def score_reference(baseline_groups, human, table, theta):
    cell_results, scored, extreme_days, extreme_rows = {}, {}, [], []
    for cell in CELLS:
        cell_label = "/".join(cell)
        result, scored[cell], top, details = score_cell(load_cache(*cell), baseline_groups[cell], human, table, theta)
        cell_results[cell_label] = result
        extreme_days.append(top.reset_index().assign(cell=cell_label))
        # Keep the row numbers plus dietary data needed to inspect the extreme tails.
        columns = ["rank", "id", "cache_row_number", "food_idx", "food_name", "input_desc",
                   "matched_desc", "grams_eaten", *NUTRIENTS, "corrected_kcal",
                   "exact_duplicate", "repeated_food_line", "flagged_density", "unmatched_density"]
        extreme_rows.append(details[columns].assign(cell=cell_label).sort_values(["rank", "cache_row_number"]))

    macro = {}
    for method, paper in PAPER.items():
        members = [cell_results["/".join(c)] for c in CELLS if c[1] == method]
        case_macro = {"models": len(members), "scored_n_by_model": {
            m: cell_results[f"{m}/{method}"]["original"]["n"] for m, s in CELLS if s == method
        }, "table5_mae": paper}
        for condition in ("original", "corrected", "remove_repeat_or_duplicate", "corrected_and_remove_repeat_or_duplicate"):
            values = {k: float(np.mean([record[condition][k] for record in members]))
                      for k in ("mae", "signed_error", "pred_mean", "bias_pct_vs_theta")}
            case_macro[condition] = {**values, "table5_mae_residual": values["mae"] - paper}
        macro[method] = case_macro

    comparisons = persona_bootstrap(scored)
    for label, comparison in comparisons.items():
        source = macro if label == "macro" else {
            method: cell_results[f"{label}/{method}"] for method in ("silicon_sampling", "concept_guided")
        }
        for scenario in ("original", "corrected"):
            comparison[scenario]["separate_sample_mae_difference"] = (
                source["concept_guided"][scenario]["mae"] - source["silicon_sampling"][scenario]["mae"]
            )
    extreme_day_table = pd.concat(extreme_days, ignore_index=True)
    extreme_row_table = pd.concat(extreme_rows, ignore_index=True)
    result = {
        "bootstrap": {"seed": SEED, "replicates": REPLICATES, "level": 0.95},
        "cells": cell_results, "macro": macro, "persona_minus_demo": comparisons,
        "extreme_days": json_records(extreme_day_table),
    }
    return result, extreme_day_table, extreme_row_table


def build_references(rows, estimates, releases):
    table, _, lower, upper = estimates
    names = table[["rows"]].assign(
        key=normalize(table.index.to_series()), energy=rows.groupby("matched_desc")["energy"].sum(),
    )
    coverage = reference_coverage(names, releases, lower["energy"], upper["energy"])
    order = coverage["order"]
    best = order[0]
    first_release, exact = exact_reference(releases, order)
    names["name_class"] = classify_names(names, first_release, best)
    free_text = names.loc[names["name_class"].eq("free_text")]
    fuzzy = fuzzy_reference(set(free_text["key"]), releases[best])
    sensitivity = pd.concat([exact, fuzzy], ignore_index=True)
    sample = fuzzy.set_index("key").loc[fuzzy_sample(fuzzy), ["description", "fuzzy_score"]]
    review = pd.read_csv(CHECKS / "03_fuzzy_review.csv").set_index("key")
    assert sample.index.equals(review.index) and sample["description"].equals(review["description"])
    assert np.allclose(sample["fuzzy_score"], review["fuzzy_score"], rtol=0, atol=1e-12)
    assert review["accepted"].isin([0, 1]).all() and review["reason"].notna().all()

    coverage["classes"] = summarize_classes(names, names["name_class"], CLASSES)
    coverage["fuzzy"] = {
        "threshold": FUZZY_THRESHOLD, "seed": SAMPLE_SEED, "review_n": len(review),
        "review_correct": int(review["accepted"].sum()),
        "matched": coverage_totals(free_text.loc[free_text["key"].isin(fuzzy["key"])]),
    }
    coverage["cells"] = {}
    for cell, group in rows.groupby("cell", observed=True):
        counts = group.groupby("matched_desc", observed=True)["energy"].agg(rows="size", energy="sum")
        counts = counts.join(names[["key", "name_class"]])
        coverage["cells"][cell] = {
            "totals": coverage_totals(counts),
            "classes": summarize_classes(counts, counts["name_class"], CLASSES),
            "fuzzy_matched": coverage_totals(counts.loc[counts["key"].isin(fuzzy["key"])]),
        }
    normalized_fallback = exact.loc[exact["release"].ne(best)].set_index("key")["release"]
    coverage["fallback"] = {
        release: coverage_totals(names.loc[names["key"].map(normalized_fallback).eq(release)])
        for release in order[1:]
    }
    coverage["missing_best_density"] = json_records(
        names.loc[names["key"].isin(releases[best].loc[releases[best]["energy"].isna(), "key"])]
        .reset_index().assign(fallback_release=lambda x: x["key"].map(normalized_fallback))
    )
    return coverage, names, exact, sensitivity


def build_results():
    human_energy = load_human_totals()
    baseline_groups = baseline(((cell, load_cache(*cell)) for cell in CELLS), human_energy)
    theta = float(human_energy.mean())
    human_test = load_human("test")
    assert np.isclose(theta, 1755.13, atol=0.01) and human_test["energy"].isna().sum() == 43
    print("Verified the 14 cache baselines against PLAN.", flush=True)

    releases = {release: load_reference(release) for release in FNDDS_DOWNLOADS}
    historical = releases["2015-2016"]
    test_ingredients = parse_ingredients(human_test)
    human, human_facts = human_benchmark(human_test, test_ingredients, load_cdc(), historical)
    human_train = load_human("train")
    nnls = validate_nnls(human_train, human_test, parse_ingredients(human_train), test_ingredients, historical)
    print("Validated the USDA and human reference densities.", flush=True)

    columns = ["matched_desc", "grams_eaten", *NUTRIENTS]
    density_rows = []
    for cell in CELLS:
        rows = load_cache(*cell)[columns]
        assert rows.notna().all().all()
        rows["matched_desc"] = rows["matched_desc"].astype("category")
        rows["cell"] = pd.Categorical(["/".join(cell)] * len(rows), categories=["/".join(c) for c in CELLS])
        density_rows.append(rows)
    rows = pd.concat(density_rows, ignore_index=True)
    del density_rows
    estimates = cache_density_table(rows)
    coverage, names, exact, sensitivity = build_references(rows, estimates, releases)
    print(f"Selected FNDDS {coverage['order'][0]} by exact name coverage.", flush=True)

    audits = {}
    for name, reference in (("historical", historical), ("exact", exact), ("fuzzy", sensitivity)):
        table, density_result = density_audit(rows, estimates, reference, releases)
        audits[name] = (table, density_result)
    del rows

    scenarios = {}
    for name, (table, density_result) in audits.items():
        score, extreme_days, extreme_rows = score_reference(baseline_groups, human, table, theta)
        scenarios[name] = {**density_result, **score}
        if name == "exact":
            main_days, main_rows = extreme_days, extreme_rows
        print(f"Scored all 14 cells for {name}.", flush=True)

    main_table = audits["exact"][0].join(names[["name_class"]])
    fuzzy_table = audits["fuzzy"][0]
    main_table["fuzzy_target"] = fuzzy_table["reference_description"].where(fuzzy_table["reference_fuzzy_score"].notna())
    main_table["fuzzy_score"] = fuzzy_table["reference_fuzzy_score"]
    main_table["fuzzy_reference_energy_per100"] = fuzzy_table["reference_energy_per100"]
    result = {
        "sources": {"fndds": reference_url(coverage["order"][0]), "historical_fndds": FNDDS_URL,
                    "fndds_releases": {r: reference_url(r) for r in releases}, "cdc_day2_food_lines": CDC_URL},
        "theta": theta, "human": human_facts, "nnls_validation": nnls, "coverage": coverage,
        **scenarios["exact"], "comparisons": {k: scenarios[k] for k in ("historical", "fuzzy")},
    }
    return result, main_table, main_days, main_rows


def main():
    from energy_report import render_coverage_report, render_report

    result, profiles, extreme_days, extreme_rows = build_results()
    profiles.to_csv(CHECKS / "02_density_table.csv", encoding="utf-8")
    extreme_days.to_csv(CHECKS / "02_extremes.csv", index=False, encoding="utf-8")
    extreme_rows.to_csv(CHECKS / "02_extreme_rows.csv", index=False, encoding="utf-8")
    (CHECKS / "02_results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (CHECKS / "02_energy_audit.md").write_text(render_report(result, extreme_rows), encoding="utf-8")
    (CHECKS / "03_reference_coverage.md").write_text(render_coverage_report(result), encoding="utf-8")
    print(f"Audited {len(result['cells'])} cells and {result['density']['rows']:,} rows.")


if __name__ == "__main__":
    main()
