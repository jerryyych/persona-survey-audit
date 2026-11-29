"""Score two ATP2 prediction CSVs against the configured upstream human data.

Pass prediction A and B paths, or use --paper-cache to score the released pairs.
Print JSON with paired n, MAEs, signed errors (prediction minus truth), and
the MAE difference (A minus B). Empty overlaps have null error metrics.
"""

import argparse
import json
import math
from pathlib import Path
from statistics import mean

from rerun_data import ROOT, human_rows, load_config, read_rows

CHOICE_MAP = {"Poor": "D", "Only fair": "C", "Good": "B", "Excellent": "A",
              "Not sure": "E", "Refused/Web blank": "F"}
RESPONSE_MAP = {"A": 4, "B": 3, "C": 2, "D": 1, "E": math.nan, "F": math.nan}
PAPER_MODELS = ("gpt4o-mini", "llama", "mistral", "qwen")


def load_human():
    return {row["id"]: RESPONSE_MAP.get(CHOICE_MAP.get(row["correct_answer"]), math.nan)
            for row in human_rows(load_config())}


def predictions(path):
    rows = read_rows(Path(path))
    result = {row["id"]: RESPONSE_MAP.get(row["answer"], math.nan) for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"Duplicate IDs in {path}")
    return result


def paired_mae(pred_a_csv, pred_b_csv):
    human, a, b = load_human(), predictions(pred_a_csv), predictions(pred_b_csv)
    errors_a, errors_b = [], []
    for respondent, truth in human.items():
        pred_a, pred_b = a.get(respondent, math.nan), b.get(respondent, math.nan)
        if all(math.isfinite(item) for item in (truth, pred_a, pred_b)):
            errors_a.append(pred_a - truth)
            errors_b.append(pred_b - truth)
    mae_a = mean(map(abs, errors_a)) if errors_a else None
    mae_b = mean(map(abs, errors_b)) if errors_b else None
    return {
        "n": len(errors_a), "mae_a": mae_a, "mae_b": mae_b,
        "mean_signed_error_a": mean(errors_a) if errors_a else None,
        "mean_signed_error_b": mean(errors_b) if errors_b else None,
        "diff_mae": mean(abs(a) - abs(b) for a, b in zip(errors_a, errors_b)) if errors_a else None,
    }


def paper_cache_paths(model):
    root = ROOT / load_config()["upstream"]["path"] / "datasets/atp2/outputs/simulated_data" / model
    return root / "concept_guided.csv", root / "silicon_sampling.csv"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pred_a", type=Path, nargs="?")
    parser.add_argument("pred_b", type=Path, nargs="?")
    parser.add_argument("--paper-cache", action="store_true")
    args = parser.parse_args()
    if args.paper_cache and args.pred_a is None and args.pred_b is None:
        result = {model: paired_mae(*paper_cache_paths(model)) for model in PAPER_MODELS}
    elif not args.paper_cache and args.pred_a is not None and args.pred_b is not None:
        result = paired_mae(args.pred_a, args.pred_b)
    else:
        parser.error("Supply two prediction CSVs or --paper-cache")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
