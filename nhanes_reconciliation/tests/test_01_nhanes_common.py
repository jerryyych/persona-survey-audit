"""Assert the released-cache baselines and the row/recall loader semantics."""

import numpy as np
import pandas as pd
import pytest

from scripts.nhanes_common import CELLS, METHODS, load_human, load_predictions, prediction_totals


PLAN_MAE = (
    786.2, 813.2, 3777.8, 3306.1, 749.5, 3064.3, 1980.1, 1741.1,
    940.5, 6659.6, 847.4, 1077.1, 724.8, 893.2,
)
MATCHING_BIAS = {
    ("gpt4o-mini", "concept_guided"): 16.85,
    ("llama", "concept_guided"): 186.06,
    ("llama", "ft"): 9.15,
    ("mistral", "concept_guided"): 90.14,
    ("mistral", "silicon_sampling"): 108.34,
    ("mistral", "ft"): 2.75,
    ("mistral", "subpop"): 359.66,
    ("qwen", "concept_guided"): 35.10,
    ("qwen", "silicon_sampling"): 11.90,
    ("qwen", "ft"): 9.14,
}


def test_upstream_mae_and_plan_table_8_bias():
    human = load_human()
    measured = {method: [] for method in METHODS}
    for (model, method), expected_mae in zip(CELLS, PLAN_MAE, strict=True):
        paired = pd.concat([human, load_predictions(model, method)], axis=1, join="inner")
        mae = (paired["energy"] - paired["energy_pred"]).abs().mean()
        assert mae == pytest.approx(expected_mae, abs=0.1)
        measured[method].append(mae)
        if (model, method) in MATCHING_BIAS:
            bias = 100 * abs(paired["energy_pred"].mean() - human.mean()) / human.mean()
            assert bias == pytest.approx(MATCHING_BIAS[model, method], abs=0.05)
    assert [np.mean(measured[m]) for m in METHODS] == pytest.approx(
        [1847.9, 1734.4, 804.9, 3539.0], abs=0.1,
    )


def test_recall_blank_and_zero_conventions():
    included = load_human()
    dropped = load_human(blanks="drop")
    assert (len(included), len(dropped)) == (7027, 6984)
    assert included.mean() == pytest.approx(1755.13, abs=0.01)
    assert dropped.mean() == pytest.approx(1765.94, abs=0.01)
    assert included.loc[included.index.difference(dropped.index)].eq(0).all()
    assert (dropped == 0).sum() == 7
    assert len(load_human(blanks="drop", drop_true_zeros=True)) == 6977
    day1 = load_human(day=1)
    assert len(day1) == 8506
    assert included.index.isin(day1.index).all()


def test_prediction_summation_conventions():
    rows = pd.DataFrame({
        "id": [1, 1, 1, 1, 2, 3],
        "food_idx": [1, 1, 1, 2, 1, 1],
        "matched_desc": ["a", "a", "b", "c", "d", "e"],
        "energy": ["10", "10", "4", "-2", "0", "blank"],
    })
    assert prediction_totals(rows).to_dict() == {1: 22, 2: 0, 3: 0}
    assert prediction_totals(rows, "drop_exact_duplicates").to_dict() == {1: 12, 2: 0, 3: 0}
    assert prediction_totals(rows, "first_component").to_dict() == {1: 8, 2: 0, 3: 0}
    assert prediction_totals(rows, "positive_rows").to_dict() == {1: 24}
