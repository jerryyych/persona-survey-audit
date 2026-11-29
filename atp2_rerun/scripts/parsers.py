"""Parse ATP2 response text with the registered rules and EOT sensitivity.

The choice list comes from the first row of the configured upstream ATP2 CSV.
The paper-compat parser also takes a request ID and returns a fallback flag.
"""

import ast
from functools import cache
import random
import re

from mmmu_parser_verbatim import get_multi_choice_info, parse_multi_choice_response
from rerun_data import human_rows, load_config, sha256_text

LETTERS = frozenset("ABCDEF")
STRICT_EDGES = re.compile(r"^[\s\"'“”‘’*().]+|[\s\"'“”‘’*().]+$")


@cache
def choice_maps():
    choices = human_rows(load_config())[0]["choices"]
    return get_multi_choice_info(ast.literal_eval(choices)), get_multi_choice_info(choices)


def parse_primary(text: str) -> str | None:
    index2ans, choices = choice_maps()[0]
    for char in ",.!?;:'":
        text = text.strip(char)
    text = f" {text} "
    matches = {choice: text.rfind(f"({choice})") for choice in choices}
    if max(matches.values()) < 0:
        matches = {choice: text.rfind(f" {choice} ") for choice in choices}
    if max(matches.values()) < 0 and len(text.split()) > 5:
        lower = text.lower()
        matches = {choice: lower.rfind(answer.lower()) for choice, answer in index2ans.items()}
    best = max(matches, key=matches.get)
    return best if matches[best] >= 0 else None


def parse_eot(text: str) -> str | None:
    return parse_primary(text.split("\n", 1)[0])


def parse_paper_compat(text: str, request_id: str) -> tuple[str, bool]:
    index2ans, choices = choice_maps()[1]
    previous = random.getstate()
    try:
        random.seed(int(sha256_text(request_id)[:8], 16))
        seeded = random.getstate()
        answer = parse_multi_choice_response(text, choices, index2ans)
        return answer, random.getstate() != seeded
    finally:
        random.setstate(previous)


def parse_strict(text: str) -> str | None:
    candidate = STRICT_EDGES.sub("", text)
    return candidate if candidate in LETTERS else None
