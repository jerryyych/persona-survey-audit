# Task 03 parser behaviour

**PASS.** The primary parser agreed with verbatim MMMU for all non-fallback
cases in the test corpus and returned a missing value for every fallback case.
The paper-compatible tests use request ID `qwen|demo|104210|s0` and check that
each call restores the prior Python RNG state. A dash indicates missing.

| Raw response | Primary | Paper-compatible | Random fallback | Strict |
| --- | --- | --- | --- | --- |
| `D` | D | D | No | D |
| ` D\n` | — | c | Yes | D |
| `D.` | D | D | No | D |
| `(D)` | D | D | No | D |
| `D: Poor` | — | c | Yes | — |
| `**D**` | — | c | Yes | D |
| `d` | — | d | No | — |
| `Poor` | — | c | Yes | — |
| `I would rate it as Poor.` | D | I | No | — |
| `Only fair` | — | c | Yes | — |
| `E` | E | E | No | E |
| `F` | F | F | No | F |
| `G` | — | G | No | — |
| Empty string | — | c | Yes | — |
| `A or B` | B | B | No | — |
| `I considered Excellent for a while but eventually I decided that Only fair best reflects my view.` | C | I | No | — |
| `As an AI, I cannot…` | — | I | No | — |

The strict parser strips surrounding whitespace, quotes, asterisks, periods,
and parentheses as specified in Task 03. The parsed CSVs use the model/config
layout from FIDELITY §7 and include the additional diagnostic and error fields
specified by Task 03. Paper-compatible letters outside A–F contribute to the
missing share.

## Paper-cache regression

| Model | Paired n | Persona MAE | Demo MAE | Persona signed error | Demo signed error | Persona − demo MAE | Check |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GPT-4o-mini | 575 | 0.6957 | 0.6157 | 0.1809 | 0.0974 | 0.0800 | PASS |
| Llama | 499 | 0.6814 | 0.6413 | −0.1764 | −0.2204 | 0.0401 | PASS |
| Mistral | 224 | 0.7991 | 1.0179 | 0.2991 | 0.5625 | −0.2188 | PASS |
| Qwen | 552 | 0.6014 | 0.5888 | −0.5217 | −0.5851 | 0.0127 | PASS |
