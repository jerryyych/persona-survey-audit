"""Test Task 06 estimators against literal resamples and local run inputs."""

from itertools import permutations

import numpy as np
import pytest

from analyze import (
    ARMS,
    CODE,
    alignment_flags,
    check_placebo_prompts,
    matching,
    paired_samples,
    resample_weights,
    shuffled_mae,
)
from parsers import parse_eot, parse_primary
from rerun_data import ROOT, human_rows, load_config, read_jsonl, read_rows, succeeded
from score import CHOICE_MAP, paired_mae


def test_bootstrap_determinism():
    actual = np.array([1, 2, 4, 3, 1, 4])
    x = np.array([[1, 1], [1, 0], [1, 2], [2, 2], [2, 2], [3, 3]])
    y = np.array([[2, 1], [5, 3], [4, 4], [3, 3], [2, 1], [3, 0]])
    weights = resample_weights(len(actual), draws=200, seed=55)
    other = resample_weights(len(actual), draws=200, seed=55)
    np.testing.assert_array_equal(weights, other)
    estimate = paired_samples(x, y, actual, weights)
    assert estimate == paired_samples(x, y, actual, other)

    indices = np.random.default_rng(55).integers(0, len(actual), size=(200, len(actual)))
    deltas = []
    for sample in indices:
        xk, yk, truth = x[sample], y[sample], actual[sample, None]
        paired = (xk > 0) & (xk <= 4) & (yk > 0) & (yk <= 4)
        difference = np.abs(xk - truth) - np.abs(yk - truth)
        deltas.append(np.mean([loss[keep].mean() for loss, keep in zip(difference.T, paired.T) if keep.any()]))
    assert estimate["average"]["delta_mae_ci95"] == pytest.approx(np.percentile(deltas, (2.5, 97.5)))


def test_paired_sample_matches_score_csvs():
    parsed = ROOT / "parsed/qwen/qwen"
    if not parsed.is_dir():
        pytest.skip("Qwen run absent")
    x_path = parsed / "persona_matched/sample_0.csv"
    y_path = parsed / "demo/sample_0.csv"
    truth = {row["id"]: CODE[CHOICE_MAP[row["correct_answer"]]] for row in human_rows(load_config())
             if CHOICE_MAP[row["correct_answer"]] in "ABCD"}

    def predictions(path):
        by_id = {row["id"]: CODE.get(row["answer"], 0) for row in read_rows(path)}
        return np.array([[by_id[respondent]] for respondent in truth])

    actual = np.array(list(truth.values()))
    observed = paired_samples(predictions(x_path), predictions(y_path), actual, np.ones((1, len(actual))))
    expected = paired_mae(x_path, y_path)
    result = observed["samples"][0]
    for our_key, score_key in (("n", "n"), ("mae_x", "mae_a"), ("mae_y", "mae_b"),
                               ("signed_error_x", "mean_signed_error_a"), ("signed_error_y", "mean_signed_error_b"),
                               ("delta_mae", "diff_mae")):
        assert result[our_key] == pytest.approx(expected[score_key])


def test_shuffled_mae_agrees_with_brute_force():
    actual = np.array([4, 3, 2, 1])
    pred = np.array([2, 3, 4, 2])
    strata = np.array(["a", "b", "a", "b"])
    weights = np.array([[1, 1, 1, 1], [0, 2, 1, 1], [2, 0, 2, 0]])

    def brute_force(truth, guesses):
        return np.mean([np.abs(truth - perm).mean() for perm in permutations(guesses)])

    assert shuffled_mae(actual, pred) == pytest.approx(brute_force(actual, pred))
    _, metrics = matching(pred[:, None], actual, strata, weights)
    for draw, row in enumerate(weights):
        truth, guesses, groups = (np.repeat(values, row) for values in (actual, pred, strata))
        assert metrics["global_shuffled_mae"][draw, 0] == pytest.approx(brute_force(truth, guesses))
        within = sum((groups == group).mean() * brute_force(truth[groups == group], guesses[groups == group])
                     for group in np.unique(groups))
        assert metrics["within_party_shuffled_mae"][draw, 0] == pytest.approx(within)


def test_eot_uses_only_first_line():
    assert parse_primary("D\n") is None
    assert parse_eot("D\n") == "D"
    assert parse_eot("B\nsystem (D)") == "B"
    assert parse_eot("\nC") is None


def test_eot_equals_primary_on_llama():
    raw = ROOT / "raw/llama"
    if not raw.is_dir():
        pytest.skip("Llama run absent")
    for condition in ARMS.values():
        for record in read_jsonl(raw / f"{condition}.jsonl"):
            assert succeeded(record)
            assert parse_eot(record["text"]) == parse_primary(record["text"])


def test_placebo_prompt_identity():
    config = load_config()
    rows = human_rows(config)
    flags, _ = alignment_flags(config, rows)
    ids = [row["id"] for row, same in zip(rows, flags["identical"], strict=True) if same]
    assert check_placebo_prompts(ids) == 30


def test_reproduces_a3_counts():
    config = load_config()
    _, counts = alignment_flags(config, human_rows(config))
    assert counts == {
        "gender": {"agree": 312, "disagree": 312, "undetermined": 18},
        "age": {"agree": 195, "disagree": 431, "undetermined": 16},
    }
