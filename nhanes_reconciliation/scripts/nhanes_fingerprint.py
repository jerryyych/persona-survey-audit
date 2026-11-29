"""Fingerprint released NHANES caches and the saved upstream evaluator results.

Inputs are the upstream cache CSVs, human day totals, and results.json.
spec_search.py uses this module to write checks/01_fingerprint.csv and
include respondent-set sensitivity checks in checks/01_results.json.
"""

import json

import pandas as pd

from scripts.nhanes_common import (
    CELLS, NHANES_ROOT, SUMMATIONS, load_prediction_rows, prediction_totals,
)


TABLE_8 = dict(zip(CELLS, (
    18.12, 16.85, 213.84, 186.06, 9.15, 165.58, 108.34, 90.14, 2.75,
    359.66, 11.90, 35.10, 9.14, 17.75,
), strict=True))
PLAN_MISMATCHES = (
    ("gpt4o-mini", "silicon_sampling"), ("llama", "silicon_sampling"),
    ("llama", "subpop"), ("qwen", "subpop"),
)


def pct_bias(prediction_mean, theta):
    return 100 * abs(prediction_mean - theta) / theta


def paired_values(human, prediction):
    return pd.concat([human, prediction], join="inner", axis=1).dropna()


def fingerprint(human_zero, human_drop, output):
    """Write one CSV row per cache, returning totals and the audit metadata."""
    saved_path = NHANES_ROOT / "outputs" / "results" / "results.json"
    saved = {r["model"]: r for r in json.loads(saved_path.read_text(encoding="utf-8"))["results"]}
    records = {}
    totals = {summation: {} for summation in SUMMATIONS}
    affected = {}
    for model, method in CELLS:
        cell = model, method
        rows = load_prediction_rows(*cell)
        for summation in SUMMATIONS:
            totals[summation][cell] = prediction_totals(rows, summation)
        prediction = totals["all_rows"][cell]
        energy = pd.to_numeric(rows["energy"], errors="coerce")
        index_key = ["id", "food_idx"]
        indices = rows[index_key]
        starts = indices.loc[indices.ne(indices.shift()).any(axis=1)]
        repeated_block_ids = starts.loc[starts.duplicated(index_key), "id"].unique()
        duplicated_key = rows.duplicated([*index_key, "matched_desc"])
        recorded = saved[f"{model}:{method}"]
        info = records[cell] = {
            "model": model,
            "method": method,
            "n_rows": len(rows),
            "n_respondents": rows["id"].nunique(),
            "n_respondents_with_numeric_energy": rows.loc[energy.notna(), "id"].nunique(),
            "n_respondents_with_positive_energy": rows.loc[energy.gt(0), "id"].nunique(),
            "n_respondents_with_prediction_totals": len(prediction),
            "prediction_mean_kcal": prediction.mean(),
            "n_exact_duplicate_rows_beyond_first": int(rows.duplicated().sum()),
            "n_duplicate_keys_beyond_first": int(duplicated_key.sum()),
            "n_respondents_with_repeated_food_idx_blocks": len(repeated_block_ids),
            "n_food_idx_blocks": len(starts),
            "n_distinct_id_food_idx": len(starts.drop_duplicates(index_key)),
            "mean_food_idx_per_respondent": len(starts.drop_duplicates(index_key)) / len(prediction),
            "mean_components_per_food_idx": len(rows) / len(starts),
            "n_nonpositive_energy_rows": int(energy.le(0).sum()),
            "n_nan_energy_rows": int(energy.isna().sum()),
            "max_respondent_total_kcal": prediction.max(),
            "table_8_bias_pct": TABLE_8[cell],
            "saved_n": recorded["n_responses"],
            "saved_theta_kcal": recorded["theta_true"],
            "saved_prediction_mean_kcal": recorded["llm"]["theta_hat"],
            "saved_bias_pct": recorded["llm"]["bias"],
            "saved_signed_error_kcal": recorded["llm"]["theta_hat"] - recorded["theta_true"],
        }
        for label, human in (("blank_zero", human_zero), ("blank_drop", human_drop)):
            pair = paired_values(human, prediction)
            observed, predicted = pair.mean()
            fixed_bias = pct_bias(predicted, human.mean())
            matched_bias = pct_bias(predicted, observed)
            info.update({
                f"{label}_n_with_predictions": len(pair),
                f"{label}_prediction_mean_kcal": predicted,
                f"{label}_fixed_theta_kcal": human.mean(),
                f"{label}_fixed_bias_pct": fixed_bias,
                f"{label}_fixed_delta_pp": fixed_bias - TABLE_8[cell],
                f"{label}_matched_theta_kcal": observed,
                f"{label}_matched_bias_pct": matched_bias,
                f"{label}_matched_delta_pp": matched_bias - TABLE_8[cell],
                f"{label}_mae_kcal": (pair["energy_pred"] - pair["energy"]).abs().mean(),
            })
        info["release_minus_saved_prediction_mean_kcal"] = (
            info["blank_zero_prediction_mean_kcal"] - info["saved_prediction_mean_kcal"]
        )
        if cell in PLAN_MISMATCHES:
            affected[cell] = {
                "key_deduplicated": prediction_totals(rows.loc[~duplicated_key]),
                "no_repeated_blocks": prediction.drop(repeated_block_ids),
            }
    pd.DataFrame(records.values()).to_csv(output, index=False, float_format="%.9f")
    return totals, records, affected


def bias_sensitivity(totals, affected, human, human_drop):
    """Test predeclared row/sampling changes on the four PLAN-flagged cells."""
    predictions = totals["all_rows"]
    all_ids = human.index
    for prediction in predictions.values():
        all_ids = all_ids.intersection(prediction.index)
    results = []
    for model, method in PLAN_MISMATCHES:
        cell = model, method
        prediction = predictions[cell]
        model_ids = human.index
        for (candidate, _), other in predictions.items():
            if candidate == model:
                model_ids = model_ids.intersection(other.index)
        variants = [(name, human, cells[cell]) for name, cells in totals.items()]
        variants.extend((name, human, values) for name, values in affected[cell].items())
        variants.extend((
            ("drop_blank_human", human_drop, prediction),
            ("drop_blank_or_zero_human", human_drop[human_drop.ne(0)], prediction),
            ("positive_respondent_total", human, prediction[prediction.gt(0)]),
            ("day2_left_join_zero", human, prediction.reindex(human.index, fill_value=0)),
            ("within_model_intersection", human.loc[model_ids], prediction),
            ("all_cells_intersection", human.loc[all_ids], prediction),
            ("drop_largest_prediction", human, prediction.drop(prediction.idxmax())),
        ))
        for name, target, values in variants:
            pair = paired_values(target, values)
            observed, predicted = pair.mean()
            fixed = pct_bias(predicted, target.mean())
            matched = pct_bias(predicted, observed)
            results.append({
                "model": model, "method": method, "variant": name, "n": len(pair),
                "prediction_mean_kcal": predicted, "fixed_theta_kcal": target.mean(),
                "fixed_bias_pct": fixed, "fixed_delta_pp": fixed - TABLE_8[cell],
                "matched_theta_kcal": observed, "matched_bias_pct": matched,
                "matched_delta_pp": matched - TABLE_8[cell],
            })
    return results
