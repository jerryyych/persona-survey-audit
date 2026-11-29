"""Read the released NHANES CSVs as respondent totals without modifying them.

The default root is the sibling survey-simulations checkout. Series are
indexed by integer respondent id and named energy or energy_pred.
"""

from pathlib import Path

import pandas as pd


WORKSPACE = Path(__file__).resolve().parents[1]
NHANES_ROOT = WORKSPACE.parent / "survey-simulations" / "datasets" / "nhanes"
MODELS = ("gpt4o-mini", "llama", "mistral", "qwen")
METHODS = ("silicon_sampling", "concept_guided", "ft", "subpop")
METHOD_LABELS = dict(zip(METHODS, ("Demo-only", "Persona-guided", "Domain-FT", "SubPOP-FT")))
CELLS = tuple((model, method) for model in MODELS for method in METHODS
              if model != "gpt4o-mini" or method in METHODS[:2])
SUMMATIONS = ("all_rows", "drop_exact_duplicates", "first_component", "positive_rows")


def load_human(*, day=2, blanks="zero", drop_true_zeros=False, root=NHANES_ROOT):
    """Group daily recall rows like upstream, or drop all-blank respondent totals."""
    paths = {1: "data/human_train.csv", 2: "data/human_test.csv"}
    if blanks not in ("zero", "drop"):
        raise ValueError(f"Unknown blank convention: {blanks}")
    rows = pd.read_csv(root / paths[day], usecols=["id", "recall_n", "energy"])
    rows = rows.dropna(subset=["id"])
    if not rows["recall_n"].eq(day).all():
        raise ValueError(f"{paths[day]} contains rows from a different recall day")
    daily = rows.assign(id=rows["id"].astype(int)).groupby("id")["energy"].sum(min_count=1)
    if drop_true_zeros:
        daily = daily.loc[daily.ne(0) | daily.isna()]
    return daily.fillna(0) if blanks == "zero" else daily.dropna()


def load_prediction_rows(model, method, *, root=NHANES_ROOT):
    """Read a complete released cache cell so exact duplicates use all columns."""
    path = root / "outputs" / "simulated_data" / model / f"{method}.csv"
    return pd.read_csv(path).assign(id=lambda rows: rows["id"].astype(int))


def prediction_totals(rows, summation="all_rows"):
    """Apply a row convention, coerce energies as upstream, and sum by id."""
    if summation == "drop_exact_duplicates":
        rows = rows.drop_duplicates()
    elif summation == "first_component":
        rows = rows.drop_duplicates(["id", "food_idx"])
    elif summation not in SUMMATIONS:
        raise ValueError(f"Unknown summation: {summation}")
    energies = pd.to_numeric(rows["energy"], errors="coerce")
    if summation == "positive_rows":
        energies = energies[energies.gt(0)]
    return energies.groupby(rows["id"]).sum().rename("energy_pred")


def load_predictions(model, method, *, summation="all_rows", root=NHANES_ROOT):
    """Load one cache as respondent totals under the requested summation."""
    return prediction_totals(load_prediction_rows(model, method, root=root), summation)
