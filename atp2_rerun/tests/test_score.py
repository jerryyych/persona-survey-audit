"""Regress paired, substantive-answer MAE against the released ATP2 cache."""

import pytest

from score import paired_mae, paper_cache_paths


@pytest.mark.parametrize("model,n,persona,demo", [
    ("gpt4o-mini", 575, 0.6957, 0.6157),
    ("llama", 499, 0.6814, 0.6413),
    ("mistral", 224, 0.7991, 1.0179),
    ("qwen", 552, 0.6014, 0.5888),
])
def test_paper_cache(model, n, persona, demo):
    result = paired_mae(*paper_cache_paths(model))
    assert result["n"] == n
    assert round(result["mae_a"], 4) == persona
    assert round(result["mae_b"], 4) == demo
    assert result["diff_mae"] == pytest.approx(result["mae_a"] - result["mae_b"])
