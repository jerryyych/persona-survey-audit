"""Analyze local ATP2 raw runs, parsed CSVs, requests, and upstream survey/cache CSVs.

Run from the rerun workspace as python scripts/analyze.py. Writes deterministic
analysis/results.json, analysis/tables/*.csv, and analysis/ANALYSIS_REPORT.md.
Prints the elapsed runtime to stdout. Requires no network or temporary files.
"""

import csv
from collections import Counter
from itertools import combinations
import json
import re
from time import perf_counter

import numpy as np

from check_provenance import MISSING, count_consistency
from parse_outputs import PARSERS as REGISTERED
from parsers import parse_eot, parse_paper_compat, parse_primary, parse_strict
from rerun_data import ROOT, human_rows, load_config, read_jsonl, read_rows, succeeded
from score import CHOICE_MAP, RESPONSE_MAP, paper_cache_paths

ARMS = {"D": "demo", "M": "persona_matched", "R": "persona_released"}
CONTRASTS = (("M", "D"), ("R", "M"), ("R", "D"), ("P_R", "P_D"))
PARSERS = (*REGISTERED, "answer_eot")
CATEGORIES = ("missing", "D", "C", "B", "A", "E", "F")
CODE = {letter: int(RESPONSE_MAP[letter]) for letter in "ABCD"} | {"E": 5, "F": 6}
SCORES = np.arange(1, 5)
SCORE_DISTANCE = np.abs(SCORES[:, None] - SCORES)
BOOTSTRAP_SEED = 20261126
BOOTSTRAP_B = 10_000
FOLD_SEED = 20261119
QWEN_FAILURES = {
    "qwen|demo|201801093717|s1",
    "qwen|persona_matched|201701722184|s3",
}


def by_id(rows, key):
    result = {str(row[key]): row for row in rows}
    assert len(result) == len(rows), f"Duplicate {key}"
    return result


def alignment_flags(config, rows):
    matched = by_id(human_rows(config, "atp1"), "id")
    identical = np.array([
        row["persona_description"] == matched[row["id"]]["persona_description"] for row in rows
    ])
    assert identical.sum() == 30, f"Identical persona count: {identical.sum()}"
    # Use the original A3 classification, including its first-sentence cue rules.
    statuses = [count_consistency([row], lambda item: item["persona_description"])["counts"]
                for row in rows]
    groups = {"identical": identical, "different_persona": ~identical}
    counts = {}
    for dimension, expected in (("gender", (312, 312, 18)), ("age", (195, 431, 16))):
        for status in ("agree", "disagree", "undetermined"):
            groups[f"{dimension}_{status}"] = np.array([bool(row[dimension][status]) for row in statuses])
        counts[dimension] = {status: int(groups[f"{dimension}_{status}"].sum())
                             for status in ("agree", "disagree", "undetermined")}
        assert tuple(counts[dimension].values()) == expected, (dimension, counts[dimension])
    return groups, counts


def check_placebo_prompts(ids):
    payloads = {}
    for arm in ("M", "R"):
        records = list(read_jsonl(ROOT / "requests" / f"messages_{ARMS[arm]}.jsonl"))
        payloads[arm] = {
            respondent: json.dumps(row["messages"], ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            for respondent, row in by_id(records, "respondent_id").items()
        }
    for respondent in ids:
        assert payloads["M"][respondent] == payloads["R"][respondent], f"Placebo messages differ for {respondent}"
    return len(ids)


def validate_and_load(name, spec, ids, identical_ids):
    """Reparse raw cells, preserving literals for CSV checks and coding for scoring."""
    samples = spec["samples"]
    predictions = {parser: {} for parser in PARSERS}
    failures, stopping, fallbacks, sent_hashes = [], {}, {}, {}
    request_ids = set()
    for arm, condition in ARMS.items():
        records = {}
        stop_counts = Counter({"letter_newline": 0, "run_on": 0})
        fallback_counts = [0] * samples
        values = {parser: np.zeros((len(ids), samples), dtype=np.int8) for parser in PARSERS}
        sent_hashes[arm] = {}
        for record in read_jsonl(ROOT / "raw" / name / f"{condition}.jsonl"):
            respondent, k, req = str(record["respondent_id"]), record["sample_idx"], record["request_id"]
            assert req == f"{name}|{condition}|{respondent}|s{k}" and req not in request_ids, req
            request_ids.add(req)
            records[respondent, k] = record
            sent_hashes[arm][respondent, k] = record.get("sent_prompt_sha256")
        assert records.keys() == {(respondent, k) for respondent in ids for k in range(samples)}, (name, condition)

        parsed_dir = ROOT / "parsed" / spec["output_model"] / name / condition
        for k in range(samples):
            parsed = by_id(read_rows(parsed_dir / f"sample_{k}.csv"), "id")
            assert parsed.keys() == set(ids), (name, condition, k, "parsed respondent IDs")
            for i, respondent in enumerate(ids):
                record = records[respondent, k]
                req, raw = record["request_id"], record["text"]
                answers, fallback = dict.fromkeys(PARSERS), None
                if succeeded(record) and isinstance(raw, str):
                    compat, fallback = parse_paper_compat(raw, req)
                    answers = dict(zip(PARSERS, (parse_primary(raw), compat, parse_strict(raw), parse_eot(raw))))
                    fallback_counts[k] += fallback
                    if re.match(r"[A-F]\n", raw):
                        stop_counts["letter_newline" if len(raw) == 2 else "run_on"] += 1
                else:
                    failures.append({key: record[key] for key in ("request_id", "status_code", "text", "error")})
                row = parsed[respondent]
                assert row["request_id"] == req, (req, row["request_id"])
                for parser, answer in answers.items():
                    if parser in REGISTERED:
                        assert row[parser] == (answer or ""), (req, parser, answer, row[parser])
                    values[parser][i, k] = CODE.get(answer, 0)
                assert row["paper_compat_fallback"] == ("" if fallback is None else str(fallback)), req
                if name == "llama":
                    assert answers["answer_eot"] == answers["answer"], req
                    assert raw in CODE and record["usage"]["completion_tokens"] == 1, req
        for parser, value in values.items():
            predictions[parser][arm] = value
        stopping[arm] = {"n": len(records), **stop_counts}
        fallbacks[arm] = fallback_counts

    for respondent in identical_ids:
        for k in range(samples):
            left, right = (sent_hashes[arm][respondent, k] for arm in ("M", "R"))
            assert left and left == right, (name, respondent, k, "sent placebo prompt hashes")
    if name == "qwen":
        assert {row["request_id"] for row in failures} == QWEN_FAILURES, failures
        assert all(row["status_code"] == 200 and row["text"] is None
                   and row["error"] == "Invalid success response or token usage" for row in failures), failures
    return predictions, {"raw_n": len(request_ids), "failed_requests": failures,
                         "stopping_deviation": stopping, "fallbacks_by_sample": fallbacks,
                         "identical_sent_hash_pairs": len(identical_ids) * samples}


def load_paper(model, ids):
    paper = {}
    for arm, path in zip(("P_R", "P_D"), paper_cache_paths(model), strict=True):
        rows = by_id(read_rows(path), "id")
        assert rows.keys() == set(ids), (model, arm, "paper-cache respondent IDs")
        paper[arm] = np.array([[CODE.get(rows[i]["answer"], 0)] for i in ids])
    return paper


def resample_weights(n, draws=BOOTSTRAP_B, seed=BOOTSTRAP_SEED):
    """Row zero is the observed data. Other rows count common bootstrap indices."""
    indices = np.random.default_rng(seed).integers(0, n, size=(draws, n))
    counts = np.array([np.bincount(sample, minlength=n) for sample in indices])
    return np.vstack((np.ones(n), counts))


def divide(numerator, denominator):
    result = np.full(np.broadcast_shapes(np.shape(numerator), np.shape(denominator)), np.nan)
    return np.divide(numerator, denominator, out=result, where=denominator != 0)


def row_mean(values):
    return divide(np.nansum(values, axis=1), np.isfinite(values).sum(axis=1))


def weighted_sum(weights, values):
    flat = values.reshape((values.shape[0], -1))
    return (weights @ flat).reshape((len(weights), *values.shape[1:]))


def number(value):
    return float(value) if np.isfinite(value) else None


def interval(values):
    draws = values[1:][np.isfinite(values[1:])]
    limits = np.percentile(draws, (2.5, 97.5)) if len(draws) else [None, None]
    return [None if limit is None else float(limit) for limit in limits]


def sample_counts(counts):
    return {"observations_n": int(counts.sum()), "sample_n_min": int(counts.min()), "sample_n_max": int(counts.max())}


def summarize_samples(counts, metrics, ci_keys=()):
    def describe(values):
        result = {key: number(series[0]) for key, series in values.items()}
        result.update({f"{key}_ci95": interval(values[key]) for key in ci_keys})
        return result

    observed_n = counts[0].astype(int)
    return {
        "average": {
            "samples_n": len(observed_n), **sample_counts(observed_n),
            **describe({key: row_mean(series) for key, series in metrics.items()}),
        },
        "samples": [{"sample_idx": k, "n": int(n),
                     **describe({key: series[:, k] for key, series in metrics.items()})}
                    for k, n in enumerate(observed_n)],
    }


def scorable(predictions):
    return (predictions >= 1) & (predictions <= 4)


def crossfit_baselines(actual, strata):
    folds = np.random.default_rng(FOLD_SEED).permutation(len(actual)) % 5
    population, party = np.empty(len(actual)), np.empty(len(actual))
    for fold in range(5):
        valid = folds == fold
        median = np.median(actual[~valid])
        population[valid] = party[valid] = median
        for group in np.unique(strata[valid]):
            train_group = ~valid & (strata == group)
            if train_group.sum() >= 20:
                party[valid & (strata == group)] = np.median(actual[train_group])
    return folds, population, party


def fold_median_losses(actual, folds, weights):
    """Absolute loss by fold and truth, refitting each training median per draw."""
    train_bins = ((folds[:, None, None] != np.arange(5)[None, :, None])
                  & (actual[:, None, None] == SCORES))
    cumulative = np.cumsum(weighted_sum(weights, train_bins), axis=-1)
    n = cumulative[:, :, -1]
    lo = (cumulative < ((n + 1) // 2)[:, :, None]).sum(axis=-1) + 1
    hi = (cumulative < ((n + 2) // 2)[:, :, None]).sum(axis=-1) + 1
    return np.abs(((lo + hi) / 2)[:, :, None] - SCORES)


def paired_samples(x, y, actual, weights, baseline_errors=(), restrict=True):
    valid = scorable(x) & scorable(y) & np.asarray(restrict).reshape(-1, 1)
    errors = [x - actual[:, None], y - actual[:, None]]
    counts = weighted_sum(weights, valid)
    metrics = {}
    for suffix, error in zip(("x", "y"), errors, strict=True):
        metrics[f"mae_{suffix}"] = divide(weighted_sum(weights, np.abs(error) * valid), counts)
        metrics[f"signed_error_{suffix}"] = divide(weighted_sum(weights, error * valid), counts)
        metrics[f"exact_match_{suffix}"] = divide(weighted_sum(weights, (error == 0) & valid), counts)
    for label, error in baseline_errors:
        metrics[label] = divide(weighted_sum(weights, error[:, None] * valid), counts)
    metrics["delta_mae"] = metrics["mae_x"] - metrics["mae_y"]
    return summarize_samples(counts, metrics, ("delta_mae",))


def respondent_mean(x, y, actual, weights):
    def loss(pred):
        valid = scorable(pred)
        return divide((np.abs(pred - actual[:, None]) * valid).sum(axis=1), valid.sum(axis=1))

    losses = np.column_stack((loss(x), loss(y)))
    paired = np.isfinite(losses).all(axis=1)
    n = weights @ paired
    mae_x, mae_y = divide(weights @ np.where(paired[:, None], losses, 0), n[:, None]).T
    delta = mae_x - mae_y
    return {"n": int(n[0]), "mae_x": number(mae_x[0]), "mae_y": number(mae_y[0]),
            "delta_mae": number(delta[0]), "delta_mae_ci95": interval(delta)}


def missing_maes(pred, actual, weights, fold_truth, median_losses):
    valid = scorable(pred)
    observed_loss = weighted_sum(weights, np.abs(pred - actual[:, None]) * valid)
    missing = weighted_sum(weights, ~valid)
    missing_by_fold_truth = weighted_sum(weights, (~valid)[:, :, None, None] & fold_truth[:, None])
    imputed_loss = np.einsum("bkfs,bfs->bk", missing_by_fold_truth, median_losses)
    return {"population_median": (observed_loss + imputed_loss) / len(actual),
            "max_loss": (observed_loss + 3 * missing) / len(actual)}


def missing_contrasts(maes, n):
    output = {}
    for x, y in CONTRASTS:
        output[f"{x}-{y}"] = {}
        for variant in maes[x]:
            mae_x, mae_y = maes[x][variant], maes[y][variant]
            metrics = {"mae_x": mae_x, "mae_y": mae_y, "delta_mae": mae_x - mae_y}
            output[f"{x}-{y}"][variant] = summarize_samples(np.full_like(mae_x, n), metrics, ("delta_mae",))
    return output


def shuffled_mae(actual, predictions):
    """Exact mean over independent reassignments, with no simulation error."""
    ordered = np.sort(np.asarray(predictions, dtype=float))
    actual = np.asarray(actual, dtype=float)
    prefix = np.r_[0.0, np.cumsum(ordered)]
    split = np.searchsorted(ordered, actual)
    lower = split * actual - prefix[split]
    upper = prefix[-1] - prefix[split] - (len(ordered) - split) * actual
    return float((lower + upper).mean() / len(ordered))


def within_group_shuffled_mae(actual, predictions, strata):
    weighted = 0.0
    for stratum in np.unique(strata):
        group = strata == stratum
        weighted += group.sum() * shuffled_mae(actual[group], predictions[group])
    return weighted / len(actual)


def matching(pred, actual, strata, weights):
    valid = scorable(pred)
    n = weighted_sum(weights, valid)
    observed = divide(weighted_sum(weights, np.abs(pred - actual[:, None]) * valid), n)
    actual_bins = (actual[:, None, None] == SCORES) & valid[:, :, None]
    prediction_bins = pred[:, :, None] == SCORES
    groups = strata[:, None] == np.unique(strata)
    true_hist = weighted_sum(weights, actual_bins[:, :, None] & groups[:, None, :, None])
    pred_hist = weighted_sum(weights, prediction_bins[:, :, None] & groups[:, None, :, None])
    # On bootstrap rows the cross-product of score counts gives the same exact
    # reassignment expectation as the sorted-prefix algorithm for these scores.
    global_loss = np.einsum("bki,ij,bkj->bk", true_hist.sum(axis=2), SCORE_DISTANCE, pred_hist.sum(axis=2))
    group_loss = np.einsum("bkgi,ij,bkgj->bkg", true_hist, SCORE_DISTANCE, pred_hist)
    global_mae = divide(global_loss, n ** 2)
    within_mae = divide(np.nansum(divide(group_loss, true_hist.sum(axis=-1)), axis=2), n)
    for k, keep in enumerate(valid.T):
        if keep.any():
            global_mae[0, k] = shuffled_mae(actual[keep], pred[keep, k])
            within_mae[0, k] = within_group_shuffled_mae(actual[keep], pred[keep, k], strata[keep])
    metrics = {"observed_mae": observed, "global_shuffled_mae": global_mae, "within_party_shuffled_mae": within_mae,
               "global_contribution": observed - global_mae, "within_party_contribution": observed - within_mae}
    return n, metrics


def matching_results(predictions, actual, strata, weights):
    contributions = ("global_contribution", "within_party_contribution")
    arms = {arm: matching(predictions[arm], actual, strata, weights) for arm in ARMS}
    contrasts = {}
    for y in ("R", "D"):
        nx, mx = arms["M"]
        ny, my = arms[y]
        # Contributions use each arm's own scorable set, with separate n's.
        comparison = summarize_samples(nx, {key: mx[key] - my[key] for key in contributions}, contributions)
        for key in sample_counts(nx[0]):
            del comparison["average"][key]
        for row in comparison["samples"]:
            del row["n"]
        for label, counts in (("x", nx), ("y", ny)):
            for row, count in zip(comparison["samples"], counts[0], strict=True):
                row[f"n_{label}"] = int(count)
            comparison["average"].update({f"{key}_{label}": value for key, value in sample_counts(counts[0]).items()})
        contrasts[f"M-{y}"] = comparison
    return {"arms": {arm: summarize_samples(n, metrics, contributions) for arm, (n, metrics) in arms.items()},
            "contrasts": contrasts}


def coverage(pred, eligible, fallbacks=None):
    n, k = pred.shape
    category_rows = {}
    for code, label in enumerate(CATEGORIES):
        counts = (pred == code).sum(axis=0)
        category_rows[label] = {
            "n": n * k, "count": int(counts.sum()), "share": float(counts.sum() / (n * k)),
            "sample_share_min": float(counts.min() / n), "sample_share_max": float(counts.max() / n),
        }
    counts = scorable(pred[eligible]).sum(axis=0)
    eligible_n = int(eligible.sum())
    category_rows["eligible_AD"] = {
        "n": eligible_n * k, "count": int(counts.sum()), "share": float(counts.sum() / (eligible_n * k)),
        "sample_share_min": float(counts.min() / eligible_n), "sample_share_max": float(counts.max() / eligible_n),
    }
    if fallbacks is not None:
        category_rows["paper_compat_fallback"] = {
            "n": n * k, "count": sum(fallbacks), "share": sum(fallbacks) / (n * k),
            "sample_share_min": min(fallbacks) / n, "sample_share_max": max(fallbacks) / n,
        }
    return category_rows


def distribution(pred, human_codes, eligible):
    pred_counts = np.bincount(pred.ravel(), minlength=len(CATEGORIES))
    human_counts = np.bincount(human_codes, minlength=len(CATEGORIES))
    pred_ad, human_ad = int(pred_counts[1:5].sum()), int(human_counts[1:5].sum())
    tv = (np.abs(pred_counts[1:5] / pred_ad - human_counts[1:5] / human_ad).sum() / 2
          if pred_ad else None)
    eligible_predictions = pred[eligible]
    valid = scorable(eligible_predictions)
    actual = np.broadcast_to(human_codes[eligible, None], valid.shape)
    n = int(valid.sum())
    predicted_mean = number(divide(eligible_predictions[valid].sum(), n))
    actual_mean = number(divide(actual[valid].sum(), n))
    return {
        "predictions_n": pred.size, "human_n": len(human_codes),
        "predictions_ad_n": pred_ad, "human_ad_n": human_ad, "paired_score_n": n,
        "prediction_shares": {label: float(pred_counts[code] / pred.size) for label, code in CODE.items()},
        "human_shares": {label: float(human_counts[code] / len(human_codes)) for label, code in CODE.items()},
        "total_variation_ad": tv, "predicted_mean_score": predicted_mean, "human_mean_score_paired": actual_mean,
        "population_mean_bias": predicted_mean - actual_mean if n else None,
    }


def pairwise_agreement(pred):
    return np.column_stack([pred[:, a] == pred[:, b] for a, b in combinations(range(pred.shape[1]), 2)]).mean(axis=1)


def sampling(pred, eligible, actual, paired, arm):
    valid = scorable(pred[eligible])
    score_counts = (pred[eligible, :, None] == SCORES).sum(axis=1)
    # Ascending scores plus argmax select the lower score on a tie.
    mode = SCORES[score_counts.argmax(axis=1)]
    modal_valid = valid.any(axis=1)
    modal_n = int(modal_valid.sum())
    paired_sd = {}
    for x, y in CONTRASTS[:3]:
        if arm in (x, y):
            name = f"{x}-{y}"
            key = "mae_x" if arm == x else "mae_y"
            maes = [item[key] for item in paired[name]["samples"] if item[key] is not None]
            paired_sd[name] = {"sd": float(np.std(maes)) if maes else None, "samples_n": len(maes)}
    return {
        "n": len(pred), "samples_n": pred.shape[1], "sample_pairs_n": pred.shape[1] * (pred.shape[1] - 1) // 2,
        "all_samples_agree": float((pred == pred[:, :1]).all(axis=1).mean()),
        "mean_pairwise_agreement": float(pairwise_agreement(pred).mean()),
        "modal_ad_n": modal_n, "modal_ad_mae": number(divide(np.abs(mode[modal_valid] - actual[modal_valid]).sum(), modal_n)),
        "paired_sample_mae_sd": paired_sd,
    }


def own_mae(pred, actual):
    valid = scorable(pred)
    n = valid.sum(axis=0)[None, :]
    maes = divide((np.abs(pred - actual[:, None]) * valid).sum(axis=0)[None, :], n)
    return summarize_samples(n, {"mae": maes})


def cache_agreement(new, paper, eligible, weights):
    cache = (new == paper).mean(axis=1)
    internal = pairwise_agreement(new)
    values = np.column_stack((cache, internal, cache - internal))
    resampled = weights @ values[eligible]
    # Report the 642-row diagnostic with the specified eligible-row bootstrap.
    # Ineligible respondents contribute their observed, fixed agreement in each draw.
    cohorts = {
        "all": (len(eligible), resampled + values[~eligible].sum(axis=0)),
        "eligible": (int(eligible.sum()), resampled),
    }
    return {
        cohort: {
            "n": n, "cache_agreement": float(sums[0, 0] / n), "internal_agreement": float(sums[0, 1] / n),
            "delta_agreement": float(sums[0, 2] / n), "delta_agreement_ci95": interval(sums[:, 2] / n),
        }
        for cohort, (n, sums) in cohorts.items()
    }


def parser_results(predictions, human_codes, strata, flags, weights, fallbacks):
    eligible = scorable(human_codes)
    actual = human_codes[eligible]
    scored = {arm: pred[eligible] for arm, pred in predictions.items()}
    folds, population, party = crossfit_baselines(actual, strata)
    baseline_errors = (("population_median_mae", np.abs(population - actual)),
                       ("party_median_mae", np.abs(party - actual)))
    fold_truth = (folds[:, None, None] == np.arange(5)[None, :, None]) & (actual[:, None, None] == SCORES)
    median_losses = fold_median_losses(actual, folds, weights)
    paired, secondary = {}, {}
    for x, y in CONTRASTS:
        name = f"{x}-{y}"
        paired[name] = paired_samples(scored[x], scored[y], actual, weights, baseline_errors)
        secondary[name] = respondent_mean(scored[x], scored[y], actual, weights)
    sensitivity = {arm: missing_maes(pred, actual, weights, fold_truth, median_losses)
                   for arm, pred in scored.items()}
    alignment = {}
    for group, members in flags.items():
        result = paired_samples(scored["R"], scored["M"], actual, weights, restrict=members[eligible])
        alignment[group] = {"group_n": int(members.sum()), "eligible_group_n": int(members[eligible].sum()),
                            **result}
    placebo_ci = alignment["identical"]["average"]["delta_mae_ci95"]
    assert placebo_ci[0] is not None and placebo_ci[0] <= 0 <= placebo_ci[1], ("Placebo R-M CI", placebo_ci)

    return {
        "coverage": {arm: coverage(pred, eligible, fallbacks.get(arm)) for arm, pred in predictions.items()},
        "paired_mae": paired,
        "respondent_mean": secondary,
        "missing_data": missing_contrasts(sensitivity, len(actual)),
        "matching": matching_results(scored, actual, strata, weights),
        "baselines": {"all_eligible": {"n": len(actual), **{key: float(loss.mean()) for key, loss in baseline_errors}}},
        "distribution": {arm: distribution(pred, human_codes, eligible) for arm, pred in predictions.items()},
        "sampling": {arm: sampling(predictions[arm], eligible, actual, paired, arm) for arm in ARMS},
        "stack_drift": {
            f"{arm}-{paper}": {"new_arm": arm, "paper_arm": paper, "own_mae_new": own_mae(scored[arm], actual),
                               "own_mae_paper": own_mae(scored[paper], actual),
                               "agreement": cache_agreement(predictions[arm], predictions[paper], eligible, weights)}
            for arm, paper in (("D", "P_D"), ("R", "P_R"))
        },
        "alignment": alignment,
    }


def analyze():
    config = load_config()
    human = human_rows(config)
    ids = list(by_id(human, "id"))
    assert len(ids) == 642, f"Human row count: {len(ids)}"
    human_codes = np.array([CODE[CHOICE_MAP[row["correct_answer"]]] for row in human])
    eligible = scorable(human_codes)
    groups, a3_counts = alignment_flags(config, human)
    identical_ids = [i for i, same in zip(ids, groups["identical"], strict=True) if same]
    prompt_count = check_placebo_prompts(identical_ids)
    strata = np.array([row["party_summary"] if row["party_summary"].strip().casefold() not in MISSING else "Missing"
                       for row in human])[eligible]
    weights = resample_weights(int(eligible.sum()))

    result = {
        "method": {
            "bootstrap_b": BOOTSTRAP_B, "bootstrap_seed": BOOTSTRAP_SEED, "fold_seed": FOLD_SEED, "folds_n": 5,
            "headline_parser": "answer", "main_sensitivity_parser": "answer_eot",
            "n": len(human), "eligible_n": int(eligible.sum()), "a3_counts": a3_counts,
            "identical_prompt_pairs": prompt_count, "arms": ARMS | {"P_D": "silicon_sampling", "P_R": "concept_guided"},
        },
        "configs": {},
    }
    for name, spec in config["configs"].items():
        if not any((ROOT / "raw" / name / f"{condition}.jsonl").exists() for condition in ARMS.values()):
            continue
        predictions, checks = validate_and_load(name, spec, ids, identical_ids)
        paper = load_paper(spec["output_model"], ids)
        metrics = {}
        for parser in PARSERS:
            fallbacks = checks["fallbacks_by_sample"] if parser == "answer_paper_compat" else {}
            metrics[parser] = parser_results(predictions[parser] | paper, human_codes, strata, groups, weights, fallbacks)
        result["configs"][name] = {"samples_n": spec["samples"], "checks": checks, "parsers": metrics}
    assert result["configs"], "No raw configs found"
    return result


def table_rows(result):
    tables = {name: [] for name in (
        "coverage", "paired_mae", "respondent_mean", "missing_data", "matching", "baselines",
        "distribution", "sampling", "stack_drift", "alignment",
    )}
    for config, config_result in result["configs"].items():
        for parser, data in config_result["parsers"].items():
            common = {"config": config, "parser": parser}

            def add(table, row):
                tables[table].append(common | row)

            def add_samples(table, dimensions, series):
                add(table, dimensions | {"scope": "average"} | series["average"])
                for row in series["samples"]:
                    add(table, dimensions | {"scope": "sample"} | row)

            for arm, categories in data["coverage"].items():
                for category, values in categories.items():
                    add("coverage", {"arm": arm, "category": category} | values)
            for contrast, series in data["paired_mae"].items():
                add_samples("paired_mae", {"contrast": contrast}, series)
                baselines = ("population_median_mae", "party_median_mae")
                add("baselines", {"contrast": contrast, "scope": "average"} | {
                    key: value for key, value in series["average"].items()
                    if "_n" in key or key in baselines
                })
                for row in series["samples"]:
                    add("baselines", {"contrast": contrast, "scope": "sample"} | {
                        key: row[key] for key in ("sample_idx", "n", *baselines)
                    })
            add("baselines", {"scope": "all_eligible"} | data["baselines"]["all_eligible"])
            for contrast, values in data["respondent_mean"].items():
                add("respondent_mean", {"contrast": contrast} | values)
            for contrast, variants in data["missing_data"].items():
                for variant, series in variants.items():
                    add_samples("missing_data", {"contrast": contrast, "variant": variant}, series)
            for dimension in ("arm", "contrast"):
                for name, series in data["matching"][f"{dimension}s"].items():
                    add_samples("matching", {dimension: name}, series)
            for arm, values in data["distribution"].items():
                row = {key: value for key, value in values.items() if not isinstance(value, dict)}
                for entity in ("prediction", "human"):
                    row.update({f"{entity}_{letter}_share": share
                                for letter, share in values[f"{entity}_shares"].items()})
                add("distribution", {"arm": arm} | row)
            for arm, values in data["sampling"].items():
                summary = {key: value for key, value in values.items() if key != "paired_sample_mae_sd"}
                for contrast, sd in values["paired_sample_mae_sd"].items():
                    add("sampling", {"arm": arm, "contrast": contrast} | summary
                        | {"paired_sample_mae_sd": sd["sd"], "paired_mae_samples_n": sd["samples_n"]})
            for comparison, values in data["stack_drift"].items():
                dimensions = {"comparison": comparison, "new_arm": values["new_arm"], "paper_arm": values["paper_arm"]}
                for stack in ("new", "paper"):
                    add_samples("stack_drift", dimensions | {"stack": stack, "statistic": "own_mae"},
                                values[f"own_mae_{stack}"])
                for cohort, agreement in values["agreement"].items():
                    add("stack_drift", dimensions | {"statistic": "agreement", "scope": cohort} | agreement)
            for group, series in data["alignment"].items():
                add_samples("alignment", {"group": group, "group_n": series["group_n"],
                                          "eligible_group_n": series["eligible_group_n"]}, series)
    return tables


def write_table(path, rows):
    flattened = []
    for row in rows:
        record = {}
        for key, value in row.items():
            if key.endswith("_ci95"):
                record[f"{key}_low"], record[f"{key}_high"] = value
            else:
                record[key] = value
        flattened.append(record)
    fields = list(dict.fromkeys(key for row in flattened for key in row))
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(flattened)


def markdown_table(headers, rows):
    def cell(value):
        if value is None:
            return "—"
        if isinstance(value, float):
            return f"{value:.4f}"
        if isinstance(value, list):
            return "[" + ", ".join(cell(item) for item in value) + "]"
        return str(value).replace("|", r"\|")

    return [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
        *("| " + " | ".join(cell(value) for value in row) + " |" for row in rows),
    ]


def render_report(result, tables):
    method = result["method"]
    lines = [
        "# ATP2 Task 06 analysis",
        "",
        f"Human cohort **{method['n']}**, with **{method['eligible_n']}** eligible respondents (truth A–D).",
        "",
        "D is demo, M is matched persona, and R is released persona. P_D and P_R are the respective single-draw paper caches for D and R.",
        "",
        "`answer` is the pre-registered headline parser and `answer_eot` is the end-of-turn sensitivity. "
        "The `answer_paper_compat` diagnostic includes seeded random fallbacks. Parser outputs outside A–F count as missing.",
        "",
        f"The 95% percentile intervals use {method['bootstrap_b']:,} paired respondent resamples with seed "
        f"{method['bootstrap_seed']}. Each draw uses the same eligible rows across all comparisons. "
        "The all-respondent agreement interval holds ineligible respondents fixed. "
        "Cross-fitted medians use five folds in upstream row order, with seed "
        f"{method['fold_seed']}. Population medians for missing-answer imputation are refitted within the training "
        "folds in each draw, keeping each respondent's fold fixed.",
        "",
        "Paired estimates use the common scorable eligible set for each sample and average estimates equally across samples. "
        "The sample index is an indexing convention. A paired n range gives the smallest and largest sample-specific n. "
        "Detailed sample results and full precision are in [tables/](tables/) and [results.json](results.json).",
        "",
        "## Assertions and raw responses",
        "",
        "- All three registered parsers and the paper-compat fallback flags reproduced the parsed CSVs.",
        f"- The {method['identical_prompt_pairs']} identical-persona message pairs were byte-identical after serializing the message payload. "
        "Their recorded sent prompt hashes agreed for each sample.",
        "- The 95% paired MAE difference interval for the identical-persona group included zero for every config and parser.",
    ]
    for config, entry in result["configs"].items():
        checks = entry["checks"]
        lines.append(f"- {config} had {checks['raw_n']:,} unique raw request IDs on the complete respondent-by-sample grid. "
                     f"All {checks['identical_sent_hash_pairs']} paired placebo prompt hashes matched.")
    if "llama" in result["configs"]:
        lines.append("- Every recorded Llama response was one letter with one completion token, and EOT and primary agreed on every record.")
    lines.extend(["", *markdown_table(("A3 cue", "Agree", "Disagree", "Undetermined"), (
        (dim, *counts.values()) for dim, counts in method["a3_counts"].items()
    ))])

    failures = [row for entry in result["configs"].values() for row in entry["checks"]["failed_requests"]]
    lines.extend(["", "### Failed requests", "", *markdown_table(("Request ID", "HTTP status", "Raw text", "Error"), (
        (failure["request_id"], failure["status_code"], json.dumps(failure["text"]), failure["error"])
        for failure in failures
    ))])
    if "qwen" in result["configs"]:
        stopping = result["configs"]["qwen"]["checks"]["stopping_deviation"]
        lines.extend([
            "", "### Qwen stopping deviation (8)", "",
            "The reference Hugging Face pipeline stops at `<|im_end|>` (EOS 151645). "
            "The Featherless output includes a bare letter followed by a newline and letter-prefixed run-ons. "
            "The EOT parser applies the primary rule to the text before the first newline.",
            "", *markdown_table(("Arm", "Requests", r"Letter + newline only", "Letter + newline + run-on"), (
                (arm, row["n"], row["letter_newline"], row["run_on"]) for arm, row in stopping.items()
            )),
        ])

    def section(title, description, family, columns, keep=lambda row: True):
        headers, keys = zip(*columns, strict=True)
        lines.extend(["", f"## {title}", "", description, "",
                      *markdown_table(headers, ([row.get(key) for key in keys] for row in tables[family] if keep(row)))])

    core = (("Config", "config"), ("Parser", "parser"))
    contrast = (*core, ("Contrast", "contrast"))
    arm = (*core, ("Arm", "arm"))
    paired_n = (("Min n", "sample_n_min"), ("Max n", "sample_n_max"))
    delta_ci = (("Δ MAE", "delta_mae"), ("95% CI", "delta_mae_ci95"))
    average = lambda row: row["scope"] == "average"

    section("Paired per-sample MAE", "Each of the error measures uses the contrast's paired set.", "paired_mae",
            (*contrast, *paired_n, ("MAE X", "mae_x"), ("MAE Y", "mae_y"), *delta_ci,
             ("Signed X", "signed_error_x"), ("Signed Y", "signed_error_y"),
             ("Exact X", "exact_match_x"), ("Exact Y", "exact_match_y")), average)
    section("Coverage", "Shares are pooled over samples. Sample-specific share ranges and A–F/missing counts are in the coverage CSV.",
            "coverage", (*arm, ("A–D count", "count"), ("Eligible observations", "n"), ("Share", "share"),
                         ("Sample min", "sample_share_min"), ("Sample max", "sample_share_max")),
            lambda row: row["category"] == "eligible_AD")
    section("Respondent-mean absolute error", "Both arms must have at least one scorable prediction per respondent.",
            "respondent_mean", (*contrast, ("n", "n"), ("MAE X", "mae_x"), ("MAE Y", "mae_y"), *delta_ci))
    section("Missing-data sensitivity", "Both variants score all eligible rows in each sample.",
            "missing_data", (*contrast, ("Variant", "variant"), ("Eligible n", "sample_n_min"),
                             ("MAE X", "mae_x"), ("MAE Y", "mae_y"), *delta_ci), average)
    section("Matching contribution by arm", "Contribution is observed MAE minus exact shuffled MAE on each arm's scorable set.",
            "matching", (*arm, *paired_n, ("Observed", "observed_mae"), ("Global shuffle", "global_shuffled_mae"),
                         ("Party shuffle", "within_party_shuffled_mae"), ("Global contribution", "global_contribution"),
                         ("95% CI", "global_contribution_ci95"), ("Party contribution", "within_party_contribution"),
                         ("95% CI", "within_party_contribution_ci95")),
            lambda row: average(row) and "arm" in row)
    section("Matching contribution contrasts", "Each difference compares the two arm-specific matching contributions.",
            "matching", (*contrast, ("Min n X", "sample_n_min_x"), ("Max n X", "sample_n_max_x"),
                         ("Min n Y", "sample_n_min_y"), ("Max n Y", "sample_n_max_y"),
                         ("Global Δ", "global_contribution"), ("95% CI", "global_contribution_ci95"),
                         ("Party Δ", "within_party_contribution"), ("95% CI", "within_party_contribution_ci95")),
            lambda row: average(row) and "contrast" in row)
    section("Baselines", "Party training groups below 20 use the population median for that fold.",
            "baselines", (*contrast, ("Scope", "scope"), ("All eligible n", "n"), *paired_n,
                          ("Population median MAE", "population_median_mae"), ("Party median MAE", "party_median_mae")),
            lambda row: row["scope"] != "sample")
    section("Distribution and population mean", "A–D TV normalizes each distribution over its substantive answers. "
            "The paired means pool eligible observations with a substantive prediction.",
            "distribution", (*arm, ("Predictions n", "predictions_n"),
                             *((letter, f"prediction_{letter}_share") for letter in "ABCDEF"),
                             ("A–D TV", "total_variation_ad"), ("Paired observations", "paired_score_n"),
                             ("Predicted mean", "predicted_mean_score"), ("Paired human mean", "human_mean_score_paired"),
                             ("Bias", "population_mean_bias")))
    human = tables["distribution"][0]
    lines.extend(["", *markdown_table(("Human n", *"ABCDEF"), [
        (human["human_n"], *(human[f"human_{letter}_share"] for letter in "ABCDEF"))
    ])])
    section("Sampling sensitivity", "Agreement treats missing as a category. Modal A–D ties favor the lower score. "
            "The population SD uses the listed contrast's sample-specific arm MAEs.",
            "sampling", (*arm, ("n", "n"), ("All agree", "all_samples_agree"),
                         ("Pairwise agreement", "mean_pairwise_agreement"), ("Modal n", "modal_ad_n"),
                         ("Modal MAE", "modal_ad_mae"), ("Paired contrast", "contrast"), ("MAE SD", "paired_sample_mae_sd")))
    section("Stack drift by scorable set", "Coverage and distribution tables also include P_D and P_R.",
            "stack_drift", (*core, ("Comparison", "comparison"), ("Stack", "stack"), *paired_n, ("MAE", "mae")),
            lambda row: row["statistic"] == "own_mae" and average(row))
    section("Cache agreement", "The difference subtracts within-new-stack pairwise agreement from cache agreement.",
            "stack_drift", (*core, ("Comparison", "comparison"), ("Cohort", "scope"), ("n", "n"),
                            ("Cache agreement", "cache_agreement"), ("Internal agreement", "internal_agreement"),
                            ("Difference", "delta_agreement"), ("95% CI", "delta_agreement_ci95")),
            lambda row: row["statistic"] == "agreement")
    section("Alignment-bug strata and placebo", "Within-group paired MAE comparisons are R − M.",
            "alignment", (*core, ("Group", "group"), ("Group n", "group_n"), ("Eligible n", "eligible_group_n"),
                          *paired_n, ("MAE R", "mae_x"), ("MAE M", "mae_y"), *delta_ci), average)
    return "\n".join(lines) + "\n"


def main():
    start = perf_counter()
    result = analyze()
    tables = table_rows(result)
    output = ROOT / "analysis"
    (output / "tables").mkdir(parents=True, exist_ok=True)
    (output / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    for family, rows in tables.items():
        write_table(output / "tables" / f"{family}.csv", rows)
    (output / "ANALYSIS_REPORT.md").write_text(render_report(result, tables), encoding="utf-8")
    print(f"Wrote analysis/results.json, {len(tables)} tables, and analysis/ANALYSIS_REPORT.md in {perf_counter() - start:.3f} s.")


if __name__ == "__main__":
    main()
