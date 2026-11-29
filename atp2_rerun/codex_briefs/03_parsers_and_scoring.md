# Task 03: Parsers, parsed-output writer, and scoring regression

Follow [00_common.md](00_common.md). Spec: FIDELITY §7. Use `scripts/mmmu_parser_verbatim.py` from Task 01.

## `scripts/parsers.py`

- `parse_primary(text) -> str | None`: the MMMU algorithm with `all_choices = list("ABCDEF")` and `index2ans` from the **eval'd** choices list. Where MMMU would call `random.choice`, return `None` instead. Do not copy-paste-modify the verbatim file. Wrap or re-implement it, and show in tests that it agrees with the verbatim function on every input where the verbatim function would not hit the random fallback.
- `parse_paper_compat(text, request_id) -> str`: the verbatim functions called exactly as `simulate.py` calls them (choices passed as the **un-eval'd string**). Seed Python's `random` from `int(sha256(request_id)[:8], 16)` just before the call, and restore the prior RNG state afterwards. Also return a flag saying whether the fallback fired.
- `parse_strict(text) -> str | None`: strip whitespace, quotes, `*`, `.` and parentheses; accept only a single letter A–F.

## `tests/test_parsers.py`

Cover at least: `"D"`, `" D\n"`, `"D."`, `"(D)"`, `"D: Poor"`, `"**D**"`, `"d"`, `"Poor"`, `"I would rate it as Poor."`, `"Only fair"`, `"E"`, `"F"`, `"G"`, `""`, `"A or B"`, a long ramble naming two options, and `"As an AI, I cannot…"`. Assert the documented behaviour of each parser, and write a table of the results to `checks/parser_behaviour.md`.

## `scripts/parse_outputs.py`

Reads `raw/<config>/<condition>.jsonl` (schema from Task 04) and writes `parsed/<config>/<condition>/sample_<k>.csv`. Each CSV has all 33 `atp2/data/human_test.csv` columns in their original order, with `persona_description` replaced by the persona actually sent (empty for demo). These are followed by `answer` (primary), `answer_paper_compat`, `paper_compat_fallback`, `answer_strict`, `raw_response`, `finish_reason` and `request_id`, with rows in the original order. Respondents with failed requests keep their row with an empty `answer` and a non-empty `error` column. It also writes `parsed/parse_summary.csv`, with coverage per config × condition × sample and each parser: share of A–D, E, F and missing.

## `scripts/score.py` (library + CLI)

- `load_human()`: the same as `atp2/evaluate.py` (CHOICE_MAP, then RESPONSE_MAP; E/F → NaN).
- `paired_mae(pred_a_csv, pred_b_csv)`: inner-join on `id`, keep rows where truth and both predictions are A–D, and return n, MAE_a, MAE_b, mean signed error for each, and the difference.
- **Regression test** (`tests/test_score.py`): run on the *paper cache* (`survey-simulations/datasets/atp2/outputs/simulated_data/<model>/{concept_guided,silicon_sampling}.csv`) and reproduce, to 4 decimals, the STATUS.md values below.

| model | n | persona MAE | demo MAE |
| --- | ---: | ---: | ---: |
| gpt4o-mini | 575 | 0.6957 | 0.6157 |
| llama | 499 | 0.6814 | 0.6413 |
| mistral | 224 | 0.7991 | 1.0179 |
| qwen | 552 | 0.6014 | 0.5888 |

If they do not reproduce, report the discrepancy. Do not tune the filter to force a match.
