"""Exercise the published response cases and compare with the MMMU oracle."""

import itertools
import random
from unittest.mock import patch

import pytest

from mmmu_parser_verbatim import parse_multi_choice_response
from parsers import choice_maps, parse_paper_compat, parse_primary, parse_strict

REQUEST_ID = "qwen|demo|104210|s0"
RAMBLE = "I considered Excellent for a while but eventually I decided that Only fair best reflects my view."
CASES = [
    ("D", "D", "D", False, "D"),
    (" D\n", None, "c", True, "D"),
    ("D.", "D", "D", False, "D"),
    ("(D)", "D", "D", False, "D"),
    ("D: Poor", None, "c", True, None),
    ("**D**", None, "c", True, "D"),
    ("d", None, "d", False, None),
    ("Poor", None, "c", True, None),
    ("I would rate it as Poor.", "D", "I", False, None),
    ("Only fair", None, "c", True, None),
    ("E", "E", "E", False, "E"),
    ("F", "F", "F", False, "F"),
    ("G", None, "G", False, None),
    ("", None, "c", True, None),
    ("A or B", "B", "B", False, None),
    (RAMBLE, "C", "I", False, None),
    ("As an AI, I cannot…", None, "I", False, None),
]


@pytest.mark.parametrize("text,primary,compat,fallback,strict", CASES)
def test_parser_behaviour(text, primary, compat, fallback, strict):
    before = random.getstate()
    assert parse_primary(text) == primary
    assert parse_paper_compat(text, REQUEST_ID) == (compat, fallback)
    assert random.getstate() == before
    assert parse_strict(text) == strict


def test_primary_matches_verbatim_except_random_fallback():
    index2ans, letters = choice_maps()[0]
    atoms = [*letters, *index2ans.values(), *(f"({char})" for char in letters), "other", ""]
    candidates = [case[0] for case in CASES]
    for a, b, leader, separator in itertools.product(atoms, atoms, ("", "I have thought about this carefully "), (" ", "\n", ". ")):
        candidates.append(f"{leader}{a}{separator}{b}")
    sentinel = object()
    with patch("mmmu_parser_verbatim.random.choice", return_value=sentinel):
        for text in candidates:
            direct = parse_multi_choice_response(text, letters, index2ans)
            assert parse_primary(text) == (None if direct is sentinel else direct), repr(text)


def test_paper_compat_fallback_seed_is_per_request():
    expected = [parse_paper_compat("", request_id) for request_id in (REQUEST_ID, "another")]
    assert all(fallback for _, fallback in expected)
    assert len(set(expected)) == 2
    assert parse_paper_compat("", REQUEST_ID) == expected[0]
