"""Audit released survey predictions using only cached CSVs and CPU arithmetic."""

import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA = ROOT / "survey-simulations" / "datasets"
MODELS = ("gpt4o-mini", "llama", "mistral", "qwen")
METHODS = ("concept_guided", "silicon_sampling")
ATP_ANSWERS = {"atp1": "ABCDE", "atp2": "ABCD"}
COURT_RATINGS = dict(zip(("Excellent", "Good", "Only fair", "Poor"), "ABCD"))


def prediction_path(task, model, method):
    return DATA / task / "outputs" / "simulated_data" / model / f"{method}.csv"


def score_options(answers, task):
    # Use the project convention that higher scores indicate more favorable answers.
    return answers.map({letter: 4 - index for index, letter in enumerate(ATP_ANSWERS[task])})


def read_predictions(task, model, method):
    path = prediction_path(task, model, method)
    if task == "nhanes":
        rows = pd.read_csv(path, usecols=["id", "energy"])
        totals = rows.groupby("id").energy.sum(min_count=1)
        return totals.where(totals >= 0)
    rows = pd.read_csv(path, usecols=["id", "answer"]).set_index("id")
    assert rows.index.is_unique, path
    return score_options(rows.answer, task)


def audit_provenance(human, day_one):
    atp1, atp2, nhanes = (human[task] for task in ("atp1", "atp2", "nhanes"))
    first = atp1.persona_description
    second = atp2.persona_description
    assert first.is_unique and second.is_unique
    donor_id = second.map(pd.Series(first.index, index=first))
    audit = {
        "atp2_persona_count": len(second),
        "atp2_same_persona_as_atp1_at_same_row": int(
            (second.to_numpy() == first.iloc[:len(second)].to_numpy()).sum()
        ),
        "atp2_persona_found_in_atp1": int(donor_id.notna().sum()),
        "atp2_persona_same_id_as_atp1": int(donor_id.eq(second.index).sum()),
        "atp2_persona_donor_gender_differs": int(
            donor_id.map(atp1.gender).ne(atp2.gender).sum()
        ),
        "nhanes_day2_persona_matches_day1_same_id": int(
            nhanes.persona_description.eq(day_one.persona_description.reindex(nhanes.index)).sum()
        ),
        "nhanes_day2_records": len(nhanes),
        "atp_cache_persona_and_base_prompt_matches": {},
    }
    for task in ATP_ANSWERS:
        source = human[task]
        counts = {}
        for model in MODELS:
            persona = pd.read_csv(
                prediction_path(task, model, "concept_guided"),
                usecols=["id", "prompt", "persona_description"],
            ).set_index("id")
            demo = pd.read_csv(
                prediction_path(task, model, "silicon_sampling"),
                usecols=["id", "prompt"],
            ).set_index("id")
            assert persona.index.is_unique and demo.index.is_unique
            counts[model] = {
                "condition_rows": [len(persona), len(demo)],
                "persona_same_as_human_input_on_id": int(
                    persona.persona_description.eq(source.persona_description.reindex(persona.index)).sum()
                ),
                "base_prompt_same_between_conditions_on_id": int(
                    persona.prompt.eq(demo.prompt.reindex(persona.index)).sum()
                ),
            }
        audit["atp_cache_persona_and_base_prompt_matches"][task] = counts
    return audit


def shuffled_mae(actual, predictions):
    """Exact mean over independent reassignments, with no simulation error."""
    ordered = np.sort(np.asarray(predictions, dtype=float))
    actual = np.asarray(actual, dtype=float)
    prefix = np.r_[0.0, np.cumsum(ordered)]
    split = np.searchsorted(ordered, actual)
    lower = split * actual - prefix[split]
    upper = prefix[-1] - prefix[split] - (len(ordered) - split) * actual
    return float((lower + upper).mean() / len(ordered))


def within_group_shuffled_mae(rows, method):
    weighted = sum(
        len(group) * shuffled_mae(group.actual, group[method])
        for _, group in rows.groupby("stratum")
    )
    return weighted / len(rows)


def crossfit_baselines(task, rows):
    # Identical folds for all model comparisons within each task.
    rng = np.random.default_rng(20261119)
    folds = rng.permutation(len(rows)) % 5
    for fold in range(5):
        valid = folds == fold
        train = rows.loc[~valid]
        median = train.actual.median()
        rows.loc[valid, "cv_median"] = median
        if task == "nhanes":
            cuts = np.unique(train.upstream_prediction.dropna().quantile([0.25, 0.5, 0.75]))
            train_groups = pd.cut(train.upstream_prediction, [-np.inf, *cuts, np.inf])
            test_groups = pd.cut(rows.loc[valid, "upstream_prediction"], train_groups.cat.categories)
        else:
            train_groups = train.stratum
            test_groups = rows.loc[valid, "stratum"]
        groups = train.groupby(train_groups, observed=True).actual.agg(["size", "median"])
        lookup = groups.loc[groups["size"] >= 20, "median"]
        rows.loc[valid, "cv_group_median"] = test_groups.map(lookup).astype(float).fillna(median)


def audit_task(task, human, day_one):
    if task == "nhanes":
        actual = human.energy.where(human.energy >= 0)
        age_band = pd.cut(human.age, [-np.inf, 17, 39, 59, np.inf]).astype(str)
        strata = human.sex.astype(str) + "|" + age_band
        upstream = day_one.energy.where(day_one.energy >= 0)
    else:
        answers = human.correct_answer.map(COURT_RATINGS) if task == "atp2" else human.correct_answer
        actual = score_options(answers, task)
        if task == "atp1":
            strata = human.income_tier3.astype(str) + "|" + human.age_cat.astype(str)
        else:
            strata = human.party_summary.fillna("Missing").astype(str)
        upstream = read_predictions(task, "baseline", "random")
    rows = pd.DataFrame({"actual": actual, "stratum": strata, "upstream_prediction": upstream})
    rows = rows.reindex(human.index).dropna(subset=["actual"]).sort_index()
    crossfit_baselines(task, rows)

    caches = {
        model: rows.assign(**{
            method: read_predictions(task, model, method) for method in METHODS
        })
        for model in MODELS
    }
    common_ids = rows.index
    for cache in caches.values():
        common_ids = common_ids.intersection(cache.dropna(subset=list(METHODS)).index)

    for model, cache in caches.items():
        paired = cache.dropna(subset=list(METHODS))
        concept, demo = METHODS
        mae = (paired[list(METHODS)].sub(paired.actual, axis=0)).abs().mean()
        shuffled = {method: shuffled_mae(paired.actual, paired[method]) for method in METHODS}
        within = {method: within_group_shuffled_mae(paired, method) for method in METHODS}
        delta = float(mae[concept] - mae[demo])
        delta_shuffled = shuffled[concept] - shuffled[demo]
        delta_within = within[concept] - within[demo]
        errors = paired[list(METHODS)].sub(paired.actual, axis=0)
        result = {
            "task": task,
            "model": model,
            "eligible_n": len(cache),
            "paired_n": len(paired),
            "all_models_paired_n": len(common_ids),
            "delta_mae_on_all_models_paired_subset": float(
                errors.loc[common_ids, concept].abs().mean()
                - errors.loc[common_ids, demo].abs().mean()
            ),
            "valid_predictions": cache[list(METHODS)].count().to_dict(),
            "mae": mae.to_dict(),
            "delta_mae": delta,
            "shuffled_mae": shuffled,
            "delta_shuffled_mae": delta_shuffled,
            "delta_matching_contribution": delta - delta_shuffled,
            "delta_within_stratum_shuffled_mae": delta_within,
            "delta_within_stratum_matching_contribution": delta - delta_within,
            "exact_match_rate": errors.eq(0).mean().to_dict() if task != "nhanes" else None,
            "signed_bias": errors.mean().to_dict(),
            "cv_population_median_mae": float((paired.cv_median - paired.actual).abs().mean()),
            "cv_group_median_mae": float((paired.cv_group_median - paired.actual).abs().mean()),
        }
        baseline_pairs = paired.dropna(subset=["upstream_prediction"])
        baseline_errors = baseline_pairs[[*METHODS, "upstream_prediction"]].sub(baseline_pairs.actual, axis=0).abs()
        result["upstream_baseline_paired_n"] = len(baseline_pairs)
        result["mae_on_upstream_baseline_subset"] = baseline_errors.mean().rename(
            {"upstream_prediction": "previous_day" if task == "nhanes" else "random"}
        ).to_dict()
        if task == "nhanes":
            result["delta_mae_with_absolute_loss_capped_at_3000_kcal"] = float(
                errors.abs().clip(upper=3000).mean().loc[concept]
                - errors.abs().clip(upper=3000).mean().loc[demo]
            )
        else:
            filled = cache[list(METHODS)].apply(lambda col: col.fillna(cache.cv_median))
            result["mae_on_all_eligible_with_cv_median_fallback"] = (
                filled.sub(cache.actual, axis=0).abs().mean().to_dict()
            )
            result["mae_on_all_eligible_with_max_loss_for_invalid"] = (
                cache[list(METHODS)].sub(cache.actual, axis=0).abs()
                .fillna(len(ATP_ANSWERS[task]) - 1).mean().to_dict()
            )
        yield result


def main():
    human = {
        task: pd.read_csv(DATA / task / "data" / "human_test.csv").set_index("id")
        for task in ("atp1", "atp2", "nhanes")
    }
    day_one = pd.read_csv(
        prediction_path("nhanes", "baseline", "prev_day"),
        usecols=["id", "energy", "persona_description", "recall_n"],
    ).set_index("id")
    assert all(frame.index.is_unique for frame in (*human.values(), day_one))
    assert human["nhanes"].recall_n.eq(2).all() and day_one.recall_n.eq(1).all()
    results = {
        "provenance": audit_provenance(human, day_one),
        "comparisons": [
            row for task, frame in human.items() for row in audit_task(task, frame, day_one)
        ],
    }
    (ROOT / "Persona_Prediction_Audit.json").write_text(
        json.dumps(results, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
