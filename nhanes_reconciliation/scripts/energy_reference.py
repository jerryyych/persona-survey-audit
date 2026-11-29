"""Measure USDA release coverage and build exact and fuzzy audit references."""

from difflib import SequenceMatcher
import random
import re

import numpy as np
import pandas as pd

from energy_common import normalize


FUZZY_THRESHOLD = 0.92
SAMPLE_SIZE = 40
SAMPLE_SEED = 0
TOKEN = re.compile(r"\d+(?:[.,]\d+)?%?|[^\W\d_]+")
CLASSES = ("exact_best", "exact_other", "free_text")


def coverage_totals(rows):
    return {
        "descriptions": int(rows["key"].nunique()),
        "rows": int(rows["rows"].sum()),
        "energy": float(rows["energy"].sum()),
    }


def reference_coverage(rows, references, lower, upper):
    """Compare exact names and test each raw name's cached row rounding interval."""
    totals = coverage_totals(rows)
    releases = {}
    for release, reference in references.items():
        density = rows["key"].map(reference.set_index("key")["energy"])
        exact = rows["key"].isin(reference["key"])
        comparable = density.notna() & lower.notna() & upper.notna()
        compatible = comparable & density.ge(lower - 1e-9) & density.le(upper + 1e-9)
        # Require agreement for every comparable spelling of each normalized name.
        by_name = compatible[comparable].groupby(rows.loc[comparable, "key"]).all()
        releases[release] = {
            "reference_names": len(reference),
            "exact": coverage_totals(rows.loc[exact]),
            "comparable_names": len(by_name),
            "rounding_compatible_names": int(by_name.sum()),
            "comparable": coverage_totals(rows.loc[comparable]),
            "rounding_compatible": coverage_totals(rows.loc[compatible]),
        }
    order = sorted(releases, key=lambda release: (releases[release]["exact"]["descriptions"], release),
                   reverse=True)
    return {"totals": totals, "releases": releases, "order": order}


def exact_reference(references, order):
    names = pd.concat([references[r] for r in order], ignore_index=True)
    first_names = names.drop_duplicates("key").set_index("key")
    profiles = names.dropna(subset=["energy"]).drop_duplicates("key")
    return first_names["release"], profiles.reset_index(drop=True)


def token_sort(name):
    return " ".join(sorted(TOKEN.findall(name.casefold())))


def fuzzy_reference(keys, best, threshold=FUZZY_THRESHOLD):
    """Return only unique top matches above the sorted-token similarity cutoff."""
    best = best.dropna(subset=["energy"]).sort_values("key").reset_index(drop=True)
    choices = best["key"].map(token_sort).tolist()
    queries = {key: token_sort(key) for key in sorted(keys)}
    alphabet = sorted(set().union(*map(set, choices), *map(set, queries.values())))
    counts = np.array([[choice.count(char) for char in alphabet] for choice in choices])
    lengths = np.array([len(choice) for choice in choices])
    matches = []
    for key, query in queries.items():
        if not query:
            continue
        # Character overlap bounds the similarity before sequence alignment.
        common = np.minimum(counts, [query.count(char) for char in alphabet]).sum(axis=1)
        candidates = np.flatnonzero(2 * common / (len(query) + lengths) >= threshold)
        scores = [(SequenceMatcher(None, query, choices[i], autojunk=False).ratio(), i)
                  for i in candidates]
        scores = sorted((score, i) for score, i in scores if score >= threshold)
        if scores and (len(scores) == 1 or scores[-1][0] > scores[-2][0]):
            score, i = scores[-1]
            profile = best.iloc[i].to_dict()
            matches.append({**profile, "target_key": profile["key"], "key": key, "fuzzy_score": score})
    return pd.DataFrame(matches, columns=[*best.columns, "target_key", "fuzzy_score"])


def fuzzy_sample(matches):
    ordered = sorted(matches["key"])
    return random.Random(SAMPLE_SEED).sample(ordered, min(SAMPLE_SIZE, len(ordered)))


def classify_names(rows, releases, best):
    matched_release = rows["key"].map(releases)
    return np.select(
        [matched_release.eq(best).to_numpy(dtype=bool, na_value=False), matched_release.notna()],
        CLASSES[:2], default=CLASSES[2],
    )


def summarize_classes(rows, category, classes):
    return {name: coverage_totals(rows.loc[category.eq(name)]) for name in classes}
