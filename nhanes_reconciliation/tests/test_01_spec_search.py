"""Check a hand-computed specification and respondent/outlier conventions."""

import numpy as np
import pandas as pd
import pytest

from scripts.nhanes_common import CELLS, METHODS
from scripts.spec_search import (
    OutlierRule, aggregation_values, errors_after_rule, method_statistics, sample_arrays,
)


def test_hand_computed_prediction_cap_macro_and_pooling():
    human = pd.Series([100.0, 300.0], index=[1, 2])
    predictions = {cell: pd.Series([130.0, 400.0], index=[1, 2]) for cell in CELLS}
    for method in METHODS[2:]:
        predictions["llama", method] = pd.Series([300.0, 300.0], index=[1, 2])
    predictions["llama", METHODS[0]] = pd.Series([150.0], index=[1])

    paired = sample_arrays(human, predictions, "inner")
    cap = OutlierRule("prediction", "cap", 250)
    errors = {cell: errors_after_rule(y, p, cap) for cell, (y, p) in paired.items()}
    stats, sizes = method_statistics(errors)
    models = ("gpt4o-mini", "llama")
    macro, n_macro = aggregation_values(("macro", models), stats, sizes)
    pooled, n_pooled = aggregation_values(("pooled", models), stats, sizes)

    # GPT errors are [30, 50]. Llama Demo has only [50], and Llama FT/SubPOP
    # errors are [150, 50] because only Llama supplies those two methods.
    assert n_pooled == n_macro == [[2, 1], [2, 2], [2], [2]]
    assert macro[0] == pytest.approx([45, 40, 100, 100])
    assert pooled[0] == pytest.approx([130 / 3, 40, 100, 100])
    assert pooled[1, 0] == 50
    assert pooled[2, 0] == pytest.approx(np.sqrt(5900 / 3))


def test_sampling_and_absolute_error_cap():
    human = pd.Series([100.0, 200.0, 0.0], index=[1, 2, 3])
    demo, persona = METHODS[:2]
    gpt_demo = "gpt4o-mini", demo
    predictions = {
        gpt_demo: pd.Series([250.0, 20.0], index=[1, 3]),
        ("gpt4o-mini", persona): pd.Series([100.0, 80.0], index=[1, 2]),
        ("llama", demo): pd.Series([100.0, 300.0], index=[1, 2]),
    }
    y, p = sample_arrays(human, predictions, "left_zero")[gpt_demo]
    assert p.tolist() == [250, 0, 20]
    assert errors_after_rule(y, p, OutlierRule("absolute_error", "cap", 100)).tolist() == [100, 100, 20]
    assert errors_after_rule(y, p, OutlierRule("prediction", "human_ratio", 2)).tolist() == [200]
    for sample in ("within_model", "all_cells"):
        y, p = sample_arrays(human, predictions, sample)[gpt_demo]
        assert y.tolist() == [100]
        assert p.tolist() == [250]
