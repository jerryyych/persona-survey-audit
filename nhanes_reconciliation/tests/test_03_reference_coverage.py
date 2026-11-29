"""Regression tests for release precedence, rounding and fuzzy matching."""

from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from energy_reference import classify_names, exact_reference, fuzzy_reference, reference_coverage


def test_exact_name_class_is_independent_of_density_fallback():
    references = {
        "new": pd.DataFrame({"key": ["milk", "water"], "release": "new", "energy": [float("nan"), 0]}),
        "old": pd.DataFrame({"key": ["milk", "water", "cake"], "release": "old", "energy": [70, 1, 250]}),
    }
    names, densities = exact_reference(references, ["new", "old"])
    rows = pd.DataFrame({"key": ["milk", "water", "cake", "tea"]})
    assert classify_names(rows, names, "new").tolist() == ["exact_best", "exact_best", "exact_other", "free_text"]
    assert densities.set_index("key")["energy"].to_dict() == {"milk": 70, "water": 0, "cake": 250}


def test_rounding_agreement_requires_all_comparable_spellings():
    rows = pd.DataFrame({"key": ["apple", "apple", "bean", "milk"], "rows": [2, 1, 4, 1], "energy": [52, 60, 100, 0]})
    release = pd.DataFrame({"key": ["apple", "bean", "milk"], "energy": [52, 50, float("nan")]})
    result = reference_coverage(rows, {"new": release}, pd.Series([51, 59, 49, 0]), pd.Series([53, 61, 51, 0]))
    measured = result["releases"]["new"]
    assert measured["exact"] == {"descriptions": 3, "rows": 8, "energy": 212.0}
    assert measured["comparable_names"] == 2
    assert measured["rounding_compatible_names"] == 1
    assert measured["rounding_compatible"]["rows"] == 6


def test_fuzzy_normalizes_punctuation_and_rejects_ties_and_low_scores():
    best = pd.DataFrame({"key": ["bread, white", "water, tonic", "tonic-water"], "energy": [240, 40, 42]})
    matches = fuzzy_reference(["white bread", "tonic water", "whole wheat pasta"], best)
    assert matches[["key", "target_key", "fuzzy_score"]].to_dict("records") == [
        {"key": "white bread", "target_key": "bread, white", "fuzzy_score": 1.0},
    ]
