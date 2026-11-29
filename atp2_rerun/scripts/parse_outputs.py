"""Parse raw/<config>/<condition>.jsonl into parsed/<model>/<config>/<condition>.

Writes one upstream-shaped sample CSV per recorded sample and a combined
parsed/parse_summary.csv. Source row order, failed attempts, and sent personas
come from the raw records, configured upstream CSV, and request message files.
"""

from collections import Counter, defaultdict
import csv

from parsers import parse_paper_compat, parse_primary, parse_strict
from rerun_data import PERSONA_SEPARATOR, ROOT, human_rows, load_config, read_jsonl, succeeded

PARSERS = ("answer", "answer_paper_compat", "answer_strict")
CATEGORIES = ("ad", "e", "f", "missing")
EXTRA_FIELDS = (
    "answer", "answer_paper_compat", "paper_compat_fallback", "answer_strict", "raw_response",
    "finish_reason", "request_id", "error",
)
SUMMARY_FIELDS = (
    "config", "condition", "sample_idx", "parser", "n", "failed", "paper_compat_fallbacks",
    *(f"n_{key}" for key in CATEGORIES), *(f"share_{key}" for key in CATEGORIES),
)


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def latest_samples(path):
    by_sample = defaultdict(dict)
    for record in read_jsonl(path):
        sample = by_sample[record["sample_idx"]]
        respondent = int(record["respondent_id"])
        previous = sample.get(respondent)
        if previous is None or not succeeded(previous) or succeeded(record):
            sample[respondent] = record
    return by_sample


def parse_row(human, persona, record):
    text = record.get("text")
    error = record.get("error")
    primary, compat, fallback, strict = None, None, None, None
    if succeeded(record) and isinstance(text, str):
        primary = parse_primary(text)
        compat, fallback = parse_paper_compat(text, record["request_id"])
        strict = parse_strict(text)
    else:
        error = error or "Raw record did not contain a successful text response"
    return {
        **human, "persona_description": persona, "answer": primary, "answer_paper_compat": compat,
        "paper_compat_fallback": fallback, "answer_strict": strict, "raw_response": text,
        "finish_reason": record.get("finish_reason"), "request_id": record["request_id"], "error": error,
    }


def coverage(name, condition, sample, rows):
    codes = dict.fromkeys("ABCD", "ad") | {"E": "e", "F": "f"}
    for parser in PARSERS:
        counts = Counter(codes.get(row[parser], "missing") for row in rows)
        yield {
            "config": name, "condition": condition, "sample_idx": sample, "parser": parser,
            "n": len(rows), "failed": sum(bool(row["error"]) for row in rows),
            "paper_compat_fallbacks": (sum(row["paper_compat_fallback"] is True for row in rows)
                                       if parser == "answer_paper_compat" else None),
            **{f"n_{key}": counts[key] for key in CATEGORIES},
            **{f"share_{key}": counts[key] / len(rows) for key in CATEGORIES},
        }


def parse_outputs(config, raw_root=ROOT / "raw", parsed_root=ROOT / "parsed"):
    human = {int(row["id"]): row for row in human_rows(config)}
    fields = list(next(iter(human.values()))) + list(EXTRA_FIELDS)
    personas = {}
    for condition in config["conditions"]:
        messages = read_jsonl(ROOT / "requests" / f"messages_{condition}.jsonl")
        personas[condition] = {
            item["respondent_id"]: (item["messages"][0]["content"].split(PERSONA_SEPARATOR, 1)[1]
                                    if item["persona_source_id"] is not None else "")
            for item in messages
        }
    summary = []
    for name, spec in config["configs"].items():
        for condition in config["conditions"]:
            path = raw_root / name / f"{condition}.jsonl"
            if not path.exists():
                continue
            for sample, records in sorted(latest_samples(path).items()):
                unknown = records.keys() - human.keys()
                if unknown:
                    raise ValueError(f"Unknown respondent IDs in {path}: {sorted(unknown)}")
                rows = [parse_row(row, personas[condition][respondent], records[respondent])
                        for respondent, row in human.items() if respondent in records]
                target = parsed_root / spec["output_model"] / name / condition / f"sample_{sample}.csv"
                write_csv(target, fields, rows)
                summary.extend(coverage(name, condition, sample, rows))
    if not summary:
        raise ValueError(f"No raw results found under {raw_root}")
    write_csv(parsed_root / "parse_summary.csv", SUMMARY_FIELDS, summary)
    return len(summary) // len(PARSERS)


if __name__ == "__main__":
    print(f"Wrote {parse_outputs(load_config())} sample CSVs and parsed/parse_summary.csv.")
