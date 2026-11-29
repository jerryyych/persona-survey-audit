"""Audit ATP1/ATP2 CSVs and released silicon-sampling caches.

Run from ATP2 Rerun as python scripts/check_provenance.py. The default input is
the read-only sibling survey-simulations checkout (--upstream overrides it).
Print deterministic UTF-8 JSON for checks A1–A6 to stdout. No network or writes.
"""

import argparse
import ast
from collections import Counter, defaultdict
import csv
import json
import math
from pathlib import Path
import re
from statistics import mean, median, quantiles

UPSTREAM = Path(__file__).resolve().parents[2] / "survey-simulations"
PROFILE_COLUMNS = (
    "metro", "region", "division", "age_cat", "gender", "edu_cat", "edu_cat2",
    "years_in_us", "race", "race_ethn", "religion", "religion_4cat", "attend_relig",
    "party", "party_summary", "party_ideo", "registered", "family_income",
    "ideology", "internet_use", "volunteer", "income_tier3", "birthplace",
    "party_lean", "hispanic",
)
PROFILE = re.compile(r"Adopt this profile: (.*?) Answer as yourself", re.DOTALL)
PERSONA_SEPARATOR = "\n\nAdditional profile information:\n"
GENDER = {
    "A woman": re.compile(r"\b(?:she|her|woman|female)\b", re.I),
    "A man": re.compile(r"\b(?:he|him|his|man|male)\b", re.I),
}
AGE_CATEGORIES = {"18-29": (18, 29), "30-49": (30, 49), "50-64": (50, 64), "65+": (65, math.inf)}
DECADES = {"twenties": 20, "thirties": 30, "forties": 40, "fifties": 50,
           "sixties": 60, "seventies": 70, "eighties": 80, "nineties": 90}
AGE = re.compile(
    r"(?P<range>\b\d{2}\s*[-–]\s*\d{2}\b)(?=\s*(?:years? old|[- ]year[- ]old)|[- ,]|$)"
    r"|(?P<plus>\b\d{2})\+"
    r"|\b(?P<exact>\d{2})(?:\s+years? old|[- ]year[- ]old)\b"
    r"|\b(?:aged?|age of)\s+(?P<aged>\d{2})\b"
    r"|\b(?:in\s+(?:her|his|their|the)\s+(?:(?P<part>early|mid|late)[ -]+)?)"
    r"(?P<decade>twenties|thirties|forties|fifties|sixties|seventies|eighties|nineties|[2-9]0s)\b",
    re.I,
)
WEAK_AGE = re.compile(r"\b(?:retired|retiree|middle[- ]aged|young adult|senior citizen|older adult|elderly)\b", re.I)
PARTY_LABEL = r"(?:Democrat(?:ic)?|Republican)"
IDEOLOGY_LABEL = r"(?:(?:very\s+|strongly\s+)?(?:liberal|conservative)|moderate)"
POLITICAL_CUES = {
    "party": re.compile(
        rf"\b(?:leans?\s+(?:towards?\s+)?(?:the\s+)?|identif(?:ies|ying)\s+as\s+(?:an?\s+)?"
        rf"|(?:an?|as)\s+(?:(?:very|strong|liberal|conservative|moderate|committed|registered|lifelong|leaning)\s+)*)"
        rf"(?P<label>{PARTY_LABEL})\b(?!\s+(?:party|candidate|governor|president))"
        rf"|\b(?P<lean>{PARTY_LABEL})(?:[- ]leaning|\s+(?:leanings?|affiliation|views))\b", re.I),
    "ideology": re.compile(
        rf"\b(?P<stance>{IDEOLOGY_LABEL})\s+(?:political\s+|ideological\s+)?"
        rf"(?:stance|ideology|views|outlook|leanings?|values|Democrat|Republican)\b"
        rf"|\b(?:politically|ideologically)\s+(?P<label>{IDEOLOGY_LABEL})\b"
        rf"|\bidentif(?:ies|ying)\s+as\s+(?:an?\s+)?(?P<identity>{IDEOLOGY_LABEL})\b", re.I),
}
TARGETS = {
    "atp2_courts": re.compile(
        r"\b(?:supreme\s+court|scotus|(?:chief\s+)?justices|chief\s+justice|"
        r"court(?:s| rulings?| decisions?| cases?)?|judicia(?:l|ry)|judges?)\b", re.I),
    "atp1_standard_of_living": re.compile(
        r"\b(?:standard(?:s)? of living|living standards?|"
        r"(?:better|worse)\s+off\b.{0,60}\b(?:parents|previous generations?)|"
        r"(?:better|worse|about the same|similar)\b.{0,65}\bthan\s+(?:(?:their|his|her|my)\s+)?parents|"
        r"(?:financial|economic)\w*\b.{0,65}\b(?:than|compared (?:to|with))\b.{0,38}\bparents|"
        r"(?:parents)\b.{0,65}\b(?:same age|standard of living|living standards?))\b", re.I),
}
MISSING = {"", "nan", "-nan", "na", "n/a", "null", "none", "<na>", "#n/a", "#na", "nat"}


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def read_messages(value):
    return ast.literal_eval(value)


def literal_check(rows):
    valid = 0
    for row in rows:
        expression = ast.parse(row["prompt"], mode="eval")
        if any(not isinstance(node, (ast.Expression, ast.List, ast.Dict, ast.Constant, ast.Load))
               for node in ast.walk(expression)):
            continue
        messages = ast.literal_eval(expression)
        if (
            isinstance(messages, list) and len(messages) == 2
            and all(isinstance(msg, dict) and set(msg) == {"role", "content"}
                    and isinstance(msg["content"], str) for msg in messages)
            and [msg["role"] for msg in messages] == ["system", "user"]
            and messages == eval(compile(expression, "<CSV literal>", "eval"), {"__builtins__": {}})
        ):
            valid += 1
    return valid


def profile_segment(row):
    system = read_messages(row["prompt"])[0]["content"]
    match = PROFILE.search(system)
    return match.group(1) if match else None


def check(status, implication, **evidence):
    return {"status": status, "fidelity_implication": implication, **evidence}


def classify_gender(intro):
    hits = [(label, pattern.search(intro)) for label, pattern in GENDER.items()]
    labels = {label for label, match in hits if match}
    return labels, [match.group() for _, match in hits if match]


def classify_age(intro):
    labels, cues = set(), []
    for match in AGE.finditer(intro):
        cues.append(match.group())
        if match["range"]:
            low, high = map(int, re.findall(r"\d+", match["range"]))
        elif match["plus"]:
            low, high = int(match["plus"]), math.inf
        elif match["exact"] or match["aged"]:
            low = high = int(match["exact"] or match["aged"])
        else:
            decade = match["decade"].lower()
            start = int(decade[:-1]) if decade.endswith("0s") else DECADES[decade]
            part = (match["part"] or "").lower()
            lo, hi = {"early": (0, 3), "mid": (4, 6), "late": (7, 9), "": (0, 9)}[part]
            low, high = start + lo, start + hi
        labels.update(label for label, (start, end) in AGE_CATEGORIES.items() if low <= end and high >= start)
    return labels, cues


def classify_politics(persona, dimension):
    labels, cues = set(), []
    for match in POLITICAL_CUES[dimension].finditer(persona):
        term = next(value.lower() for value in match.groups() if value is not None)
        if dimension == "party":
            label = "Dem/Lean Dem" if term.startswith("democrat") else "Rep/Lean Rep"
        else:
            label = term.split()[-1].title()
        labels.add(label)
        cues.append(match.group())
    return labels, cues


def count_consistency(rows, persona_for_row):
    fields = {"gender": "gender", "age": "age_cat", "party": "party_summary", "ideology": "ideology"}
    counts = {dim: Counter({"agree": 0, "disagree": 0, "undetermined": 0}) for dim in fields}
    examples = {dim: [] for dim in fields}
    weak_age_without_category = 0
    for row in rows:
        persona = persona_for_row(row)
        intro = re.split(r"(?<=[.!?])\s+", persona.strip(), maxsplit=1)[0]
        gender = classify_gender(intro)
        age = classify_age(intro)
        weak_age_without_category += len(age[0]) != 1 and bool(WEAK_AGE.search(intro))
        determinations = {
            "gender": gender,
            "age": age,
            "party": classify_politics(persona, "party"),
            "ideology": classify_politics(persona, "ideology"),
        }
        for dim, (labels, cues) in determinations.items():
            expected = row[fields[dim]]
            if dim == "ideology":
                expected = expected.split()[-1].title()
            unknown = {"party": {"DK/Refused/No lean"}, "ideology": {"Refused"}}
            if len(labels) != 1 or expected in unknown.get(dim, set()):
                result = "undetermined"
            else:
                result = "agree" if expected in labels else "disagree"
            counts[dim][result] += 1
            if result == "disagree" and len(examples[dim]) < 5:
                examples[dim].append({
                    "id": row["id"], "profile": row[fields[dim]], "inferred": sorted(labels),
                    "cues": cues[:3], "intro": intro[:240],
                })
    return {"counts": counts, "disagreement_examples": examples,
            "weak_age_cues_without_unique_category": weak_age_without_category}


def scan_target(rows, target):
    snippets = []
    matching = 0
    exact_options = ast.literal_eval(rows[0]["choices"])
    # Omit the two generic non-substantive response options from direct-phrase matching.
    substantive = tuple(option.casefold() for option in exact_options[:-2])
    with_option_phrase = 0
    exact_comparison_phrases = 0
    for row in rows:
        persona = row["persona_description"]
        match = target.search(persona)
        if not match:
            continue
        matching += 1
        has_option = any(re.search(r"\b" + re.escape(option) + r"\b", persona.casefold())
                         for option in substantive)
        with_option_phrase += has_option
        exact_comparison_phrases += has_option and any("parents" in option for option in substantive)
        if len(snippets) < 10:
            start, end = max(0, match.start() - 52), min(len(persona), match.end() + 58)
            snippets.append({
                "id": row["id"],
                "match": match.group(),
                "snippet": ("…" if start else "") + persona[start:end] + ("…" if end < len(persona) else ""),
            })
    return {"rows": len(rows), "matching_personas": matching, "snippets": snippets,
            "matching_personas_with_substantive_option_phrase_anywhere": with_option_phrase,
            "matching_personas_with_exact_parents_option_phrase": exact_comparison_phrases}


def length_stats(rows):
    values = [row["persona_description"] for row in rows]
    blank = sum(not value.strip() for value in values)
    nan_like = sum(bool(value.strip()) and value.strip().casefold() in MISSING for value in values)
    lengths = sorted(len(value) for value in values if value.strip().casefold() not in MISSING)
    distribution = {}
    if lengths:
        quartiles = quantiles(lengths, n=4, method="inclusive") if len(lengths) > 1 else lengths * 3
        distribution = {
            "min": lengths[0], "p25": quartiles[0], "median": median(lengths), "p75": quartiles[2],
            "max": lengths[-1], "mean": round(mean(lengths), 2),
        }
    return {"rows": len(rows), "blank": blank, "nan_like_nonblank": nan_like, "length_chars": distribution}


def fingerprint(dataset_dir, rows):
    prompts = {row["id"]: read_messages(row["prompt"]) for row in rows}
    groups = defaultdict(list)
    for respondent, messages in prompts.items():
        groups[messages[0]["content"].encode("utf-8")].append(respondent)
    repeats = [group for group in groups.values() if len(group) > 1]
    same_full_messages = [group for group in repeats
                          if all(prompts[i] == prompts[group[0]] for i in group)]
    caches = {}
    for file in sorted((dataset_dir / "outputs/simulated_data").glob("*/silicon_sampling.csv")):
        cache_rows = read_rows(file)
        cached = {r["id"]: r for r in cache_rows}
        differences, unscorable = [], []
        for group in repeats:
            if any(i not in cached or cached[i]["answer"].strip().casefold() in MISSING for i in group):
                unscorable.append(group)
                continue
            answers = [cached[i]["answer"] for i in group]
            if len(set(answers)) > 1:
                differences.append({"ids": group, "answers": answers})
        cached_prompts = {i: read_messages(r["prompt"]) for i, r in cached.items()}
        caches[file.parent.name] = {
            "rows": len(cache_rows),
            "duplicate_ids": len(cache_rows) - len(cached),
            "missing_ids": sorted(prompts.keys() - cached.keys()),
            "extra_ids": sorted(cached.keys() - prompts.keys()),
            "cache_prompt_matches_by_id": sum(prompts[i] == cached_prompts[i]
                                              for i in prompts.keys() & cached.keys()),
            "identical_groups": len(repeats) - len(differences) - len(unscorable),
            "different_groups": len(differences),
            "unscorable_groups": len(unscorable),
            "different_examples": differences[:5],
        }
    return {"rows": len(rows), "distinct_system_prompts": len(groups), "duplicate_groups": len(repeats),
            "group_size_histogram": dict(sorted(Counter(map(len, repeats)).items())),
            "rows_in_duplicate_groups": sum(map(len, repeats)),
            "duplicate_groups_with_equal_full_messages": len(same_full_messages), "models": caches}


def audit(upstream):
    dataset_dirs = {name: upstream / "datasets" / name for name in ("atp1", "atp2")}
    datasets = {name: read_rows(path / "data/human_test.csv") for name, path in dataset_dirs.items()}
    atp1, atp2 = datasets["atp1"], datasets["atp2"]
    atp1_by_id = {row["id"]: row for row in atp1}
    atp1_counts = Counter(row["id"] for row in atp1)
    atp2_counts = Counter(row["id"] for row in atp2)
    matched = [r for r in atp2 if atp1_counts[r["id"]] == 1]
    matched_source = [atp1_by_id[r["id"]] for r in matched]
    field_differences = Counter({column: 0 for column in PROFILE_COLUMNS})
    prompt_profile_matches = data_profile_matches = 0
    for row, source in zip(matched, matched_source, strict=True):
        differing = {column for column in PROFILE_COLUMNS if row[column] != source[column]}
        field_differences.update(differing)
        data_profile_matches += not differing
        segment = profile_segment(row)
        prompt_profile_matches += segment is not None and segment == profile_segment(source)
    literals = {name: {"matches": literal_check(rows), "rows": len(rows)} for name, rows in datasets.items()}
    a1_ok = (
        len(atp1) == 690 and len(atp2) == len(atp2_counts) == len(matched) == 642
        and prompt_profile_matches == data_profile_matches == len(atp2)
        and all(data["matches"] == data["rows"] for data in literals.values())
    )
    position_text_matches = sum(a["persona_description"] == b["persona_description"] for a, b in zip(atp1, atp2))
    position_id_matches = sum(a["id"] == b["id"] for a, b in zip(atp1, atp2))
    by_id_matches = sum(a["persona_description"] == b["persona_description"]
                        for a, b in zip(matched, matched_source, strict=True))
    lengths = {"atp1_full": length_stats(atp1), "atp1_matched": length_stats(matched_source),
               "atp2_released": length_stats(atp2)}
    fingerprints = {name: fingerprint(dataset_dirs[name], rows) for name, rows in datasets.items()}
    have_comparisons = any(data["duplicate_groups_with_equal_full_messages"] for data in fingerprints.values())
    return {
        "A1": check("PASS" if a1_ok else "FAIL", "no change" if a1_ok else
                    "proposed change: investigate ID, structured field or prompt discrepancies before building requests",
                    rows={name: len(rows) for name, rows in datasets.items()},
                    atp2_ids_once_in_atp1=len(matched), atp2_unique_ids=len(atp2_counts),
                    ids_missing_or_nonunique_in_atp1=sorted(set(atp2_counts) - {r["id"] for r in matched}),
                    structured_profile_matches=data_profile_matches, column_mismatch_counts=field_differences,
                    system_profile_matches=prompt_profile_matches, literal_eval_vs_eval=literals),
        "A2": check("PASS" if position_text_matches == len(atp2) == len(matched) and by_id_matches == 30 else "FAIL",
                    "no change" if position_text_matches == len(atp2) == len(matched) and by_id_matches == 30 else
                    "proposed change: document the observed position and ID counts",
                    positional_text_matches=position_text_matches, positional_id_matches=position_id_matches,
                    by_id_text_matches=by_id_matches, compared_by_position=min(len(atp1), len(atp2)),
                    compared_by_id=len(matched)),
        "A3": check("PASS" if len(matched) == len(atp2) else "UNRESOLVED", "no change",
                    matched=count_consistency(matched, lambda row: atp1_by_id[row["id"]]["persona_description"]),
                    released=count_consistency(atp2, lambda row: row["persona_description"])),
        "A4": check("PASS" if len(matched) == len(atp2) else "UNRESOLVED", "no change",
                    atp2_courts=scan_target(matched_source, TARGETS["atp2_courts"]),
                    atp1_target_matched_subset=scan_target(matched_source, TARGETS["atp1_standard_of_living"]),
                    atp1_target_full=scan_target(atp1, TARGETS["atp1_standard_of_living"])),
        "A5": check("PASS" if all(not (s["blank"] or s["nan_like_nonblank"]) for s in lengths.values()) else "FAIL",
                    "no change" if all(not (s["blank"] or s["nan_like_nonblank"]) for s in lengths.values()) else
                    "proposed change: define handling for missing persona text", **lengths),
        "A6": check("PASS" if have_comparisons else "UNRESOLVED", "no change", **fingerprints),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upstream", type=Path, default=UPSTREAM)
    result = audit(parser.parse_args().upstream)
    print(json.dumps(result, ensure_ascii=False, indent=2))
