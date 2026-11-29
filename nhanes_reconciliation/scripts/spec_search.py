"""Search released NHANES caches for a common ACL Table 5 specification.

Run from the workspace with .venv/Scripts/python scripts/spec_search.py.
Reads the read-only sibling checkout. Writes checks/01_fingerprint.csv,
checks/01_results.json (all specification rows), and checks/01_spec_search.md.
"""

from collections import Counter
from itertools import combinations, product
import json
from pathlib import Path
import sys
from typing import NamedTuple

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.nhanes_common import (
    CELLS, METHODS, METHOD_LABELS, MODELS, NHANES_ROOT, SUMMATIONS, WORKSPACE, load_human,
)
from scripts.nhanes_fingerprint import PLAN_MISMATCHES, TABLE_8, bias_sensitivity, fingerprint


TABLE_5 = np.array([1257.2, 1417.5, 815.0, 920.1])
PLAN_MACRO = np.array([1847.9, 1734.4, 804.9, 3539.0])
SAMPLES = ("inner", "left_zero", "within_model", "all_cells")
STATISTICS = ("mae", "median_ae", "rmse")
LIMITS = (3000, 4000, 5000, 6000, 8000, 10000)
TAILS = (.01, .025, .05, .10)
ALL_MACRO = ("macro", MODELS)
# Rows are encoded with iterencode(), which uses the pure-Python encoder. The C
# accelerator (json.dumps) intermittently crashed with an access violation partway
# through the 758,016 rows on Windows/CPython 3.12; the output is byte-identical.
ROW_ENCODER = json.JSONEncoder(separators=(",", ":"), allow_nan=False)


class OutlierRule(NamedTuple):
    variable: str
    operation: str
    limit: float | None = None

    def label(self):
        name = f"{self.variable} {self.operation}"
        return name if self.limit is None else f"{name} {self.limit:g}"


NO_OUTLIER = OutlierRule("none", "keep")
RULES = (
    NO_OUTLIER,
    *(OutlierRule(variable, operation, limit)
      for variable in ("prediction", "absolute_error")
      for operations, limits in ((("drop", "cap"), LIMITS), (("winsor", "trim"), TAILS))
      for operation, limit in product(operations, limits)),
    *(OutlierRule(variable, operation)
      for variable, operation in product(("prediction", "absolute_error"), ("zscore", "iqr"))),
    *(OutlierRule("prediction", "human_ratio", limit) for limit in (2, 3)),
)
AGGREGATIONS = tuple(
    (reducer, subset)
    for size in range(1, len(MODELS) + 1)
    for subset in combinations(MODELS, size)
    for reducer in (("macro",) if size == 1 else ("macro", "pooled", "median_model", "n_weighted"))
)


def human_targets():
    """Use the Day-2 test cohort for every recall target."""
    day2 = load_human()
    day2_drop = load_human(blanks="drop")
    day1 = load_human(day=1).loc[day2.index]
    day1_drop = load_human(day=1, blanks="drop")
    day1_drop = day1_drop.loc[day1_drop.index.intersection(day2.index)]
    return {
        "day2_blank_zero": day2,
        "day2_blank_drop": day2_drop,
        "day2_blank_and_true_zero_drop": day2_drop.loc[day2_drop.ne(0)],
        "day1_blank_zero": day1,
        "day1_blank_drop": day1_drop,
        "day_mean_blank_zero": (day1 + day2) / 2,
        "day_mean_complete": ((day1_drop + day2_drop) / 2).dropna(),
    }


def sample_arrays(human, predictions, sample):
    """Select the respondent set before applying a per-cell outlier rule."""
    support = {cell: human.index.intersection(pred.index) for cell, pred in predictions.items()}
    model_ids = dict.fromkeys(MODELS, human.index)
    shared_ids = human.index
    for (model, method), ids in support.items():
        model_ids[model] = model_ids[model].intersection(ids)
        shared_ids = shared_ids.intersection(ids)
    output = {}
    for cell, pred in predictions.items():
        ids = {
            "inner": support[cell], "left_zero": human.index,
            "within_model": model_ids[cell[0]], "all_cells": shared_ids,
        }[sample]
        output[cell] = (human.loc[ids].to_numpy(float), pred.reindex(ids, fill_value=0).to_numpy(float))
    return output


def errors_after_rule(human, prediction, rule):
    """Apply one rule on predictions or errors and return respondent absolute errors."""
    error = np.abs(prediction - human)
    variable, operation, limit = rule
    if operation == "keep" or not len(error):
        return error
    if operation == "human_ratio":
        return error[prediction <= limit * human]
    values = prediction if variable == "prediction" else error
    if operation in ("winsor", "trim"):
        limit = np.quantile(values, 1 - limit)
    if operation in ("winsor", "cap"):
        capped = np.minimum(values, limit)
        return np.abs(capped - human) if variable == "prediction" else capped
    if operation == "zscore":
        return error[np.abs(values - values.mean()) <= 3 * values.std(ddof=0)]
    if operation == "iqr":
        q1, q3 = np.quantile(values, [.25, .75])
        width = 1.5 * (q3 - q1)
        return error[(values >= q1 - width) & (values <= q3 + width)]
    return error[values <= limit]


def error_statistics(errors):
    """Return MAE, median absolute error and RMSE."""
    if not len(errors):
        return np.full(len(STATISTICS), np.nan)
    return np.array((errors.mean(), np.median(errors), np.sqrt(np.mean(np.square(errors)))))


def method_statistics(errors):
    """Compute each subset's statistics, sharing results when a model lacks a method."""
    per_cell = {cell: error_statistics(cell_errors) for cell, cell_errors in errors.items()}
    by_method = {}
    sizes = {}
    for method in METHODS:
        for reducer, models in AGGREGATIONS:
            available = tuple((model, method) for model in models if (model, method) in errors)
            key = reducer, available
            if key in by_method:
                continue
            counts = [len(errors[cell]) for cell in available]
            sizes[key] = counts
            if not counts or not all(counts):
                stats = np.full(len(STATISTICS), np.nan)
            elif len(counts) == 1:
                stats = per_cell[available[0]]
            elif reducer == "pooled":
                stats = error_statistics(np.concatenate([errors[cell] for cell in available]))
            else:
                values = np.array([per_cell[cell] for cell in available])
                if reducer == "median_model":
                    stats = np.median(values, axis=0)
                elif reducer == "n_weighted":
                    stats = np.average(values, axis=0, weights=counts)
                else:
                    stats = np.mean(values, axis=0)
            by_method[key] = stats
    return by_method, sizes


def aggregation_values(aggregation, stats, sizes):
    reducer, models = aggregation
    keys = [(reducer, tuple((model, method) for model in models if (model, method) in CELLS))
            for method in METHODS]
    return np.array([stats[key] for key in keys]).T, [sizes[key] for key in keys]


def np_values(values, places=8):
    return [round(float(value), places) if np.isfinite(value) else None for value in values]


def tail_sum(values, caps):
    """Compute sum(max(value - cap, 0)) at each cap using sorted suffix sums."""
    ordered = np.sort(values)
    suffix = np.append(np.cumsum(ordered[::-1])[::-1], 0)
    first_above = np.searchsorted(ordered, caps, side="right")
    return suffix[first_above] - caps * (len(ordered) - first_above)


def cap_curves(upstream):
    """Evaluate the macro MAE curves and find all positive-cap sign crossings."""
    charts = {}
    for variable in ("prediction", "absolute_error"):
        knots = [np.array([0, *LIMITS])]
        for (model, method), (human, pred) in upstream.items():
            if method in METHODS[:2]:
                knots.extend((pred, np.minimum(human, pred)) if variable == "prediction"
                             else (np.abs(pred - human),))
        caps = np.unique(np.concatenate(knots))
        caps = caps[caps >= 0]
        curves = {method: np.zeros(len(caps)) for method in METHODS[:2]}
        sizes = {method: [] for method in METHODS[:2]}
        for (model, method), (human, pred) in upstream.items():
            if method not in curves:
                continue
            error = np.abs(pred - human)
            if variable == "prediction":
                excess = tail_sum(pred, caps) - 2 * tail_sum(np.minimum(pred, human), caps)
            else:
                excess = tail_sum(error, caps)
            curves[method] += (error.mean() - excess / len(error)) / len(MODELS)
            sizes[method].append(len(error))
        demo, persona = curves.values()
        difference = persona - demo
        nonzero = np.flatnonzero(np.abs(difference) > 1e-8)
        crossing = []
        for before, after in zip(nonzero[:-1], nonzero[1:]):
            a, b = difference[[before, after]]
            if a * b < 0:
                crossing.append(float((caps[before] * b - caps[after] * a) / (b - a)))
        at = np.searchsorted(caps, LIMITS)
        charts[variable] = {
            "rows": [[int(cap), *np_values((demo[i], persona[i], difference[i]))]
                     for cap, i in zip(LIMITS, at)] + [[None, *np_values(
                        (demo[-1], persona[-1], difference[-1]))]],
            "crossings_kcal": crossing,
            "positive_lower_limit": bool(difference[nonzero[0]] > 0),
            "n_by_model": sizes,
        }
    return charts


def grid(targets, totals, out):
    """Write the specification rows and return fit and ranking summaries."""
    better = {}
    fits = {stat: {kind: {limit: [] for limit in ("1_kcal", "10_kcal", "5_percent")}
                   for kind in ("all_four", "prompting")} for stat in STATISTICS}
    flips = Counter()
    flips_by_summation = Counter()
    flips_by_target = Counter()
    flips_no_outlier = []
    flips_outlier_only = []
    flips_one_axis = []
    count = completed = 0
    upstream = sample_arrays(next(iter(targets.values())), totals["all_rows"], "inner")
    for (target_i, (target_name, human)), (sample_i, sample), (sum_i, summation) in product(
        enumerate(targets.items()), enumerate(SAMPLES), enumerate(SUMMATIONS),
    ):
        pairs = sample_arrays(human, totals[summation], sample)
        for rule_i, rule in enumerate(RULES):
            errors = {cell: errors_after_rule(y, p, rule) for cell, (y, p) in pairs.items()}
            stats, sizes = method_statistics(errors)
            for agg_i, aggregation in enumerate(AGGREGATIONS):
                values_by_stat, n = aggregation_values(aggregation, stats, sizes)
                for stat_i, (stat, values) in enumerate(zip(STATISTICS, values_by_stat)):
                    count += 1
                    residual = values - TABLE_5
                    finite = np.isfinite(values).all()
                    completed += int(finite)
                    row = [count, agg_i, target_i, sample_i, sum_i, rule_i, stat_i,
                           np_values(values), np_values(residual), n]
                    if count > 1:
                        out.write(",\n")
                    out.write("".join(ROW_ENCODER.iterencode(row)))
                    abs_kcal = np.abs(residual)
                    abs_relative = abs_kcal / TABLE_5
                    reversed_prompting = bool(values[1] > values[0])
                    for label, d, threshold in (("1_kcal", abs_kcal, 1),
                                                 ("10_kcal", abs_kcal, 10),
                                                 ("5_percent", abs_relative, .05)):
                        if np.all(d[:2] <= threshold):
                            fits[stat]["prompting"][label].append(count)
                        if finite and np.all(d <= threshold):
                            fits[stat]["all_four"][label].append(count)
                    if finite:
                        score = abs_relative.max()
                        if stat not in better or score < better[stat]["max_absolute_relative_residual"]:
                            better[stat] = {"row": row, "max_absolute_relative_residual": score}
                    if aggregation == ALL_MACRO and stat == "mae" and reversed_prompting:
                        flips[rule.label()] += 1
                        flips_by_summation[summation] += 1
                        flips_by_target[target_name] += 1
                        changed = sum(i != 0 for i in (target_i, sample_i, sum_i))
                        if rule == NO_OUTLIER:
                            flips_no_outlier.append(row)
                        elif not changed:
                            flips_outlier_only.append(row)
                        if changed + (rule != NO_OUTLIER) == 1:
                            flips_one_axis.append(row)
    return {
        "total_specifications": count, "jointly_evaluable_specifications": completed,
        "best_by_statistic": better,
        "best_overall_statistic": min(better, key=lambda stat: better[stat]["max_absolute_relative_residual"]),
        "matching_specification_ids": fits,
        "all_model_macro_ranking": {
            "total_mae_specs": len(targets) * len(SAMPLES) * len(SUMMATIONS) * len(RULES),
            "persona_gt_demo_count_by_outlier_rule": dict(flips),
            "persona_gt_demo_count_by_summation": dict(flips_by_summation),
            "persona_gt_demo_count_by_target": dict(flips_by_target),
            "no_outlier_reversals": flips_no_outlier,
            "outlier_only_reversals": flips_outlier_only,
            "single_axis_reversals": flips_one_axis,
            "cap_curves": cap_curves(upstream),
        },
    }


def write_report(path, inputs, summary, records):
    fits = summary["matching_specification_ids"]
    limit_names = {"1_kcal": "±1 kcal", "10_kcal": "±10 kcal", "5_percent": "±5%"}
    total = summary["total_specifications"]
    joint = summary["jointly_evaluable_specifications"]
    close = len(fits["mae"]["all_four"]["5_percent"])
    ranking = summary["all_model_macro_ranking"]

    def describe(row):
        spec_id, agg_i, target_i, sample_i, sum_i, rule_i, stat_i, *_ = row
        reducer, models = AGGREGATIONS[agg_i]
        return (f"#{spec_id:,} · {STATISTICS[stat_i]} · {reducer} of {', '.join(models)} · "
                f"{inputs['target'][target_i]} · {SAMPLES[sample_i]} · "
                f"{SUMMATIONS[sum_i]} · {RULES[rule_i].label()}")

    def mae_with_n(value, counts):
        return f"{value:,.1f} ({sum(counts):,})"

    def prompting_rows(rows):
        return [
            f"| {describe(row)} | {mae_with_n(row[7][0], row[9][0])} | "
            f"{mae_with_n(row[7][1], row[9][1])} | {row[7][1] - row[7][0]:+,.1f} |"
            for row in rows
        ]

    lines = [
        f"- **H1 (model aggregation).** {close:,} common MAE specifications reproduce all four "
        f"Table 5 cells within ±5% across {joint // len(STATISTICS):,} complete MAE specifications.",
        "- **H2 (respondent sample).** Matched Day-2 means bring three of the four PLAN "
        "fingerprint discrepancies within ±0.05 pp. The sample grid supplies no joint MAE reconciliation.",
        "- **H3 (outliers).** Outlier handling alone yields no full-model macro ranking reversal. "
        "The outlier grid supplies no joint MAE reconciliation.",
        "- **H4 (row summation).** Keeping one component per food index reverses the macro ranking "
        "by 3.6 kcal on the upstream sample. The summation grid supplies no joint MAE reconciliation.",
        "- **H5 (provenance).** Both arXiv versions carry the same MAEs as ACL. "
        "Table 8 changed for ACL while Table 2 stayed fixed. The original MAE run is unverified.",
        "", "## Released-cache baseline", "",
        "MAE is unweighted within each cell. Parentheses give matched respondent counts. "
        "Macro n counts model–respondent pairs.",
        "",
        "| Method | GPT-4o-mini | Llama | Mistral | Qwen | Macro | ACL Table 5 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for method, paper in zip(METHODS, TABLE_5):
        cells = [records.get((model, method)) for model in MODELS]
        available = [cell for cell in cells if cell is not None]
        macro = np.mean([cell["blank_zero_mae_kcal"] for cell in available])
        n = [cell["blank_zero_n_with_predictions"] for cell in available]
        values = [mae_with_n(cell["blank_zero_mae_kcal"], [cell["blank_zero_n_with_predictions"]])
                  if cell else "—" for cell in cells]
        lines.append(f"| {METHOD_LABELS[method]} | {' | '.join(values)} | "
                     f"{mae_with_n(macro, n)} | {paper:,.1f} (n unreported) |")
    lines.extend([
        "", "## Factorial search", "",
        f"The grid evaluated **{total:,}** specifications "
        f"({len(AGGREGATIONS)} model aggregations × {len(inputs['target'])} targets × {len(SAMPLES)} "
        f"samples × {len(SUMMATIONS)} summations × {len(RULES)} outlier rules × {len(STATISTICS)} statistics). "
        f"{joint:,} yielded four values. The {total - joint:,} GPT-only specifications can "
        "evaluate prompting and have no released fine-tuned cache. The grid counts specified "
        "rules even when they give identical numbers, such as pooled and n-weighted MAE.",
        "",
        "- Each aggregation uses one model subset throughout and applies the reducer to "
        "available cells. The median across models is the median of the per-model statistics. "
        "The n-weighted reducer weights those statistics by their retained respondent counts. "
        "Pooling computes the statistic on the concatenated respondent-level errors.",
        "- Day-1 `human_train.csv` and `baseline/prev_day.csv` are byte-identical. "
        "Day-1 targets are restricted to the Day-2 test cohort. The day-mean target averages "
        "daily totals after filling blanks with zero or requires two observed daily totals.",
        "- The within-model intersection includes all released methods for that model. "
        "The all-cell intersection uses all 14 cells. Both use the support after row transforms "
        "and before outlier filtering.",
        "- Outlier thresholds are applied within each sampled cell. Top-tail rules use linear "
        "quantiles and retain ties at the cutoff. Z-score and IQR drops are two-sided. "
        "Prediction caps change the prediction before error calculation, and error caps change "
        "the absolute error. Relative rules keep predictions at or below 2× or 3× observed energy.",
        "",
        "| Target | Eligible respondents | Mean kcal |", "|---|---:|---:|",
    ])
    for target, detail in inputs["target_summary"].items():
        lines.append(f"| `{target}` | {detail['n']:,} | {detail['mean_kcal']:,.2f} |")
    lines.extend([
        "", "### Match counts", "",
        "A match uses one specification across all methods. Prompting counts compare Demo-only and "
        "Persona-guided together. Every prompting match in these bands also has Persona-guided "
        "above Demo-only because even the ±5% bands are disjoint. The JSON records every matching "
        "specification ID so the fine-tuned residuals can be checked.",
        "",
        "| Statistic | Band | All four | Both prompting cells |", "|---|---|---:|---:|",
    ])
    for stat in STATISTICS:
        for label, band in limit_names.items():
            all_four = fits[stat]["all_four"][label]
            prompting = fits[stat]["prompting"][label]
            lines.append(f"| {stat} | {band} | {len(all_four):,} | {len(prompting):,} |")
    lines.extend([
        "", "### Closest specifications", "",
        "The objective is the largest absolute relative residual over the four cells. "
        "Each estimate reports the number of model–respondent pairs in parentheses. "
        "Signed residuals are in kcal in Table 5 order.",
        "",
        "| Statistic | Demo-only | Persona-guided | Domain-FT | SubPOP-FT | Signed residuals | Max relative |",
        "|---|---:|---:|---:|---:|---|---:|",
    ])
    for stat, fit in summary["best_by_statistic"].items():
        row = fit["row"]
        values = " | ".join(mae_with_n(value, counts) for value, counts in zip(row[7], row[9]))
        residual = ", ".join(f"{d:+,.1f}" for d in row[8])
        lines.append(f"| {stat} | {values} | {residual} | "
                     f"{fit['max_absolute_relative_residual']:.2%} |")
    lines.append("")
    lines.extend(f"- {describe(summary['best_by_statistic'][stat]['row'])}" for stat in STATISTICS)
    lines.extend([
        "",
        f"The overall closest statistic is **{summary['best_overall_statistic']}**. "
        "The paper specifies MAE. Each closest row above uses the first specification in grid order "
        "when scores tie. A fit requiring method-specific conventions would not reconcile the table.",
        "", "## When does Persona-guided exceed Demo-only?", "",
        f"Across the {ranking['total_mae_specs']:,} full-model macro MAE specifications, "
        f"{sum(ranking['persona_gt_demo_count_by_outlier_rule'].values()):,} reverse the ranking. "
        f"{len(ranking['no_outlier_reversals']):,} reverse it without outlier handling and "
        f"{len(ranking['outlier_only_reversals']):,} by changing only the outlier rule from upstream.",
        "",
        "Every reversal uses `first_component` on a Day-2 target. This keeps the first released "
        "row for each respondent and food index, omitting later grounded components of the same food. "
        "It is sufficient by itself. Caps combine with it to reverse the ranking on the all-cell "
        "intersection at 8,000 or 10,000 kcal for predictions and at 6,000 kcal or above among "
        "the tested absolute-error caps.",
        "",
        "| Single change from upstream | Demo MAE (n) | Persona MAE (n) | Persona − Demo |",
        "|---|---:|---:|---:|",
        *prompting_rows(ranking["single_axis_reversals"]),
        "",
        "The following rows reverse the ranking with no outlier rule.",
        "",
        "| Convention | Demo MAE (n) | Persona MAE (n) | Persona − Demo |",
        "|---|---:|---:|---:|",
        *prompting_rows(ranking["no_outlier_reversals"]),
        "",
        "### Cap curves on the upstream samples",
        "",
    ])
    cap_curves_data = ranking["cap_curves"]
    predict = cap_curves_data["prediction"]
    error = cap_curves_data["absolute_error"]
    for label, curve in (("Prediction", predict), ("Absolute-error", error)):
        crossings = curve["crossings_kcal"]
        boundaries = [0, *crossings, float("inf")]
        ranges = [
            f"({low:,.1f}, {high:,.1f})"
            for i, (low, high) in enumerate(zip(boundaries[:-1], boundaries[1:]))
            if (i % 2 == 0) == curve["positive_lower_limit"]
        ]
        if ranges:
            lines.append(f"- {label} cap. Persona exceeds Demo on {', '.join(ranges)} kcal.")
        else:
            lines.append(f"- {label} cap. No positive threshold puts Persona above Demo.")
    lines.append("The crossing check uses all breakpoints of the piecewise-linear cap curves.")
    lines.extend([
        "",
        f"Count at every point is {sum(predict['n_by_model'][METHODS[0]]):,} Demo and "
        f"{sum(predict['n_by_model'][METHODS[1]]):,} Persona model–respondent pairs.",
        "",
        "| Cap (kcal) | Pred cap: Demo MAE | Pred cap: Persona MAE | AE cap: Demo MAE | AE cap: Persona MAE |",
        "|---|---:|---:|---:|---:|",
    ])
    for (cap, p_demo, p_persona, _), (_, e_demo, e_persona, _) in zip(predict["rows"], error["rows"]):
        label = f"{cap:,}" if cap is not None else "Uncapped"
        lines.append(f"| {label} | {p_demo:,.1f} | {p_persona:,.1f} | {e_demo:,.1f} | {e_persona:,.1f} |")
    lines.extend([
        "",
        "```mermaid", "xychart-beta", '    title "Prediction caps and macro MAE"',
        '    x-axis "Cap (kcal)" [3000, 4000, 5000, 6000, 8000, 10000]',
        '    y-axis "MAE (kcal)" 0 --> 2000',
        *[f"    line [{', '.join(f'{row[i]:.1f}' for row in predict['rows'][:-1])}]" for i in (1, 2)],
        "```", "", "Series order is Demo-only, then Persona-guided.",
        "", "## Cache fingerprint and the four PLAN discrepancies", "",
        "The [fingerprint CSV](01_fingerprint.csv) reports fixed full-cohort and matched-cell "
        "bias for both blank conventions. Duplicate counts mean extra rows beyond the first. "
        "A repeated food-index block is a second noncontiguous run of the same `(id, food_idx)`.",
        "",
        "| Model and method | n | Saved matched θ | Fixed θ bias (%) | Matched θ bias (%) | ACL Table 8 (%) | Matched Δ (pp) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    for cell in PLAN_MISMATCHES:
        r = records[cell]
        lines.append(
            f"| {cell[0]} {METHOD_LABELS[cell[1]]} | {r['saved_n']:,} | {r['saved_theta_kcal']:,.3f} | "
            f"{r['blank_zero_fixed_bias_pct']:.3f} | {r['blank_zero_matched_bias_pct']:.3f} | "
            f"{TABLE_8[cell]:.2f} | {r['blank_zero_matched_delta_pp']:+.3f} |"
        )
    lines.extend([
        "",
        "The saved upstream evaluator output reproduces all 14 printed Table 8 biases rounded to "
        "two decimals. Every saved n and matched θ agrees with the released cache join. "
        "The released prediction means differ from the saved values by at most "
        f"{max(abs(r['release_minus_saved_prediction_mean_kcal']) for r in records.values()):.3f} kcal. "
        "A different denominator explains the large PLAN discrepancies. The residual release-versus-saved "
        "prediction shift is largest for Llama Demo and has no identified cause.",
        "",
        "| Sensitivity variant | GPT Demo Δ pp (n) | Llama Demo Δ pp (n) | Llama SubPOP Δ pp (n) | Qwen SubPOP Δ pp (n) |",
        "|---|---:|---:|---:|---:|",
    ])
    by_variant = {}
    for r in inputs["fingerprint_sensitivity"]:
        by_variant.setdefault(r["variant"], []).append(f"{r['matched_delta_pp']:+.3f} ({r['n']:,})")
    for variant, cells in by_variant.items():
        lines.append(f"| {variant} | {' | '.join(cells)} |")
    mistral = records[("mistral", "subpop")]
    rest = [r for cell, r in records.items() if cell != ("mistral", "subpop")]
    comparator = records[("mistral", "ft")]
    lines.extend([
        "",
        "For Llama Demo, every nontrivial row or sample change in this audit moves the bias "
        "farther from 213.84%. The saved mean and the released mean differ by 1.011 kcal "
        "on the same 6,994 matched pairs.",
        "",
        f"Mistral SubPOP has {mistral['n_rows']:,} rows versus "
        f"{min(r['n_rows'] for r in rest):,}–{max(r['n_rows'] for r in rest):,} in the other cells. "
        f"It has {mistral['n_distinct_id_food_idx']:,} distinct respondent/food indices "
        f"({mistral['mean_food_idx_per_respondent']:.1f} per respondent) and "
        f"{mistral['mean_components_per_food_idx']:.2f} rows per index. Mistral Domain-FT has "
        f"{comparator['mean_food_idx_per_respondent']:.1f} indices per respondent and "
        f"{comparator['mean_components_per_food_idx']:.2f} rows per index. "
        f"There are {mistral['n_exact_duplicate_rows_beyond_first']:,} exact extra rows, "
        f"{mistral['n_duplicate_keys_beyond_first']:,} repeated grounding keys, and "
        f"{mistral['n_respondents_with_repeated_food_idx_blocks']:,} respondents with a repeated block. "
        "The released simulation code assigns an index to each parsed food and writes a row per "
        "grounded component. The index counts explain the extra row volume.",
        "",
        "## Interpretation", "",
        "For a fixed set of respondent pairs, MAE is at least the absolute signed mean error. "
        "The saved ACL Table 8 result therefore implies the following lower bounds if Table 5 "
        "uses the same pairs, predictions, and equal model weights.",
        "",
        "| Method | Lower bound (kcal) | Model–respondent pairs | ACL Table 5 (kcal) |",
        "|---|---:|---:|---:|",
    ])
    for method, paper in zip(METHODS, TABLE_5):
        relevant = [r for (_, name), r in records.items() if name == method]
        bound = np.mean([abs(r["saved_signed_error_kcal"]) for r in relevant])
        n = sum(r["saved_n"] for r in relevant)
        lines.append(f"| {METHOD_LABELS[method]} | {bound:,.1f} | {n:,} | {paper:,.1f} (n unreported) |")
    lines.extend([
        "",
        "PLAN §1 also describes Domain-FT as within 10 kcal. Its exact baseline gap is 10.062 kcal. "
        "The largest fixed-θ discrepancy in the ten PLAN cells listed as matching is Qwen Persona "
        "(+0.026 pp), inside the brief's ±0.05 pp tolerance. The [version comparison](01_provenance.md) "
        "gives the arithmetic differences between Table 2 and the published Table 8 macro means.",
        "",
        "The publication history supports carryover of the MAE table. Identifying the run or "
        "calculation behind it requires additional evidence. See the [version provenance](01_provenance.md) "
        "and [complete specification results](01_results.json).",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    checks = WORKSPACE / "checks"
    targets = human_targets()
    human = targets["day2_blank_zero"]
    human_drop = targets["day2_blank_drop"]
    totals, records, affected = fingerprint(human, human_drop, checks / "01_fingerprint.csv")
    upstream_macro = np.array([
        np.mean([record["blank_zero_mae_kcal"] for (_, name), record in records.items() if name == method])
        for method in METHODS
    ])
    np.testing.assert_allclose(upstream_macro, PLAN_MACRO, atol=.1, rtol=0)
    alternate_files_identical = (
        (NHANES_ROOT / "data/human_train.csv").read_bytes()
        == (NHANES_ROOT / "outputs/simulated_data/baseline/prev_day.csv").read_bytes()
    )
    inputs = {
        "table5_method_order": METHODS, "table5_kcal": TABLE_5.tolist(),
        "row_fields": (
            "spec_id", "aggregation_index", "target_index", "sample_index", "summation_index",
            "outlier_index", "statistic_index", "values_kcal", "signed_residuals_kcal", "n_by_model",
        ),
        "aggregation": AGGREGATIONS, "target": list(targets), "sample": SAMPLES,
        "summation": SUMMATIONS, "outlier": RULES, "statistic": STATISTICS,
        "n_by_model_definition": "For each method, counts follow the selected model order, omitting unavailable cells.",
        "target_summary": {name: {"n": len(target), "mean_kcal": target.mean()}
                           for name, target in targets.items()},
        "day1_baseline_file_identical": alternate_files_identical,
        "fingerprint_sensitivity": bias_sensitivity(totals, affected, human, human_drop),
    }
    with (checks / "01_results.json").open("w", encoding="utf-8") as out:
        out.write('{"inputs":')
        json.dump(inputs, out, indent=2, allow_nan=False)
        out.write(',\n"specifications":[\n')
        summary = grid(targets, totals, out)
        out.write('\n],\n"summary":')
        json.dump(summary, out, indent=2, allow_nan=False)
        out.write("\n}\n")
    write_report(checks / "01_spec_search.md", inputs, summary, records)
    print(f"Evaluated {summary['total_specifications']:,} specifications")


if __name__ == "__main__":
    main()
