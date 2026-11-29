"""Regression checks for the brief 02 density and energy arithmetic."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from energy_audit import (cache_density_table, decompose, fit_nnls, repeat_run,
                          reference_comparison)


def test_density_rounding_signed_grams_and_zero_grams():
    nutrients = {"energy": 160.0, "protein": 2.01, "fat": 14.70,
                 "carb": 8.52, "sugar": 0.66, "fiber": 6.68}
    rows = pd.DataFrame([
        {"matched_desc": "Example", "cell": "first", "grams_eaten": grams,
         **{name: round(value * grams / 100, 2) for name, value in nutrients.items()}}
        for grams in (73.7, -11.0, 300.1, 0.0)
    ])
    table, profile, lower, upper = cache_density_table(rows)
    assert table.loc["Example", "rows"] == 4
    assert table.loc["Example", "nonzero_gram_rows"] == 3
    assert table.loc["Example", "all_six_rounding_consistent"]
    for name, value in nutrients.items():
        assert lower.loc["Example", name] <= value <= upper.loc["Example", name]
    assert profile.loc["Example", "energy"] == pytest.approx(160, abs=0.002)
    assert table.loc["Example", "energy_minus_atwater_per100_profile"] == pytest.approx(-14.42, abs=0.05)
    assert table.loc["Example", "pred_energy_share_first"] == 1


def test_density_flag_uses_strict_joint_threshold_and_normalizes_whitespace():
    names = ["ORANGE  JUICE", "apple", "pear", "missing"]
    table = pd.DataFrame({"energy_per100_profile": [80.0, 125.0, 40.0, 500.0]}, index=names)
    ref = pd.DataFrame({"key": ["orange juice", "apple", "pear"], "food_code": [1, 2, 3],
                        "energy": [0.0, 100.0, 20.0], "protein": 0, "fat": 0, "carb": 0,
                        "sugar": 0, "fiber": 0})
    compared = reference_comparison(table, ref)
    assert compared["density_mismatch"].to_list() == [True, False, False, False]
    assert pd.isna(compared.loc["missing", "reference_energy_per100"])


def test_nnls_recovers_known_densities_with_zero_and_unsupported_pool():
    grams = csr_matrix([[20, 1, 0], [10, 8, 0], [1, 0, 3], [7, 2, 4], [0, 0, 2]])
    densities = np.array([2.1, 0.0, 0.7])
    fitted = fit_nnls(grams, grams @ densities)
    assert fitted == pytest.approx(densities, abs=2e-5)
    assert grams @ fitted == pytest.approx(grams @ densities, abs=2e-4)
    assert np.all(fitted >= 0)


@pytest.mark.parametrize("pred_energy", [1250.0, 3000.0, 1800.0])
def test_decomposition_reconstructs_energy_log_and_additive_differences(pred_energy):
    result = decompose(pred_energy, 1800.0, 25, 18, 4000, 2400)
    factors = result["factors"]
    assert np.prod([v["ratio"] for v in factors.values()]) == pytest.approx(pred_energy / 1800.0, abs=1e-13)
    assert sum(v["log_ratio"] for v in factors.values()) == pytest.approx(np.log(pred_energy / 1800.0), abs=1e-13)
    assert sum(v["contribution_kcal"] for v in factors.values()) == pytest.approx(pred_energy - 1800.0, abs=1e-10)


def test_repeat_run_finds_single_line_and_multiline_blocks():
    assert repeat_run(["a", "b", "c"]) == (0, 0)
    assert repeat_run(["a", "a", "a", "b"]) == (1, 3)
    assert repeat_run(["x", "a", "b", "a", "b", "a", "b", "z"]) == (2, 3)
