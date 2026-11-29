# ATP2 re-run with correctly matched personas

The released ATP2 persona texts (Supreme Court rating, `SCOTUS_JOB_W149`) are copied from ATP1 by row position, not by respondent ID. As a result, 612 of 642 respondents receive another respondent's persona, and in 328 cases the source respondent's gender differs from the target's. This folder re-runs ATP2 with personas matched by ID to measure what the misalignment cost. The re-run covers two of the paper's three open-weight models, `Qwen/Qwen2.5-7B-Instruct` and `meta-llama/Llama-3.1-8B-Instruct`.

**Results: [FINDINGS.md](FINDINGS.md).** Full numeric report: [analysis/ANALYSIS_REPORT.md](analysis/ANALYSIS_REPORT.md).

## Results

| Model | Matched persona − demo MAE | Released − matched persona MAE | Best arm MAE | Held-out party median |
| --- | --- | --- | ---: | ---: |
| Qwen2.5-7B | −0.002 [−0.028, +0.023] | +0.020 [−0.009, +0.049] | 0.585 | 0.380 |
| Llama-3.1-8B | −0.008 [−0.040, +0.024] | +0.007 [−0.027, +0.042] | 0.649 | 0.411 |

MAE is in ATP2 scale points (A–D → 4–1), averaged over five samples per respondent. Brackets are 95% paired respondent-bootstrap intervals (B = 10,000). The party-median column is scored on each model's matched − demo paired set.

- Correcting the alignment does not reduce individual-level error, and the bug itself costs at most about 0.05 points.
- Matched personas do carry respondent-specific signal beyond party (−0.023 and −0.044 points against a within-party shuffle). A wider prediction distribution cancels this gain under MAE.
- Every arm loses to a cross-fitted party-median baseline.
- The new stack reproduces the paper's cached draws. Llama's single-draw MAE has a sampling SD of about 0.02, the size of the paper's ATP2 differences.
- Mistral-7B-Instruct-v0.3 is not included because the provider served it incorrectly. Its requests are built and ready to run ([FINDINGS.md § Open items](FINDINGS.md#open-items)).

## Design

Three arms ran on the same stack (Featherless, FP8, raw `/v1/completions` with locally rendered chat templates): **demo** (structured profile only), **persona_matched** (ATP1 persona joined by respondent ID), and **persona_released** (the released, misaligned persona). Each arm has 642 respondents × 5 samples, for 19,260 requests costing $1.81. The headline contrasts and parser were fixed before the run ([PLAN.md](PLAN.md)). Prompt, persona, decoding and parsing were matched to the released code, and every deviation is documented in [FIDELITY.md](FIDELITY.md).

## Contents

| Path | What it holds |
| --- | --- |
| [FINDINGS.md](FINDINGS.md) | Results and interpretation |
| [PLAN.md](PLAN.md), [FIDELITY.md](FIDELITY.md), [PROVIDERS.md](PROVIDERS.md) | Pre-run design, fidelity spec against the paper's pipeline, provider survey |
| `analysis/` | `results.json`, CSV tables and the full report written by `scripts/analyze.py` |
| `raw/` | Every model response from the paid run (JSONL, one line per request, no credentials) |
| `raw_pilot/` | Pilot and BOS-probe responses |
| `checks/` | Provenance checks (persona matching by position and ID), request-build checks, parser behaviour, pilot report, cost estimate, rendered prompt examples |
| `requests/` | `manifest.json` (SHA-256 of every request file) and the per-arm message files used by parsing and analysis |
| `scripts/`, `tests/` | Request builder, runner, parsers, scorer, analysis, and the test suite |
| [PROGRESS.md](PROGRESS.md), [HANDOFF.md](HANDOFF.md), `codex_briefs/` | Process record: task log, run instructions, and the task specifications given to the coding assistant |

## Reproduce

Commands run from this folder, with the upstream checkout at `../survey-simulations` (see the [top-level README](../README.md)). Use Python 3.12 and the pinned environment:

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt    # .venv/bin/python on Linux/macOS
```

**Re-analyse the committed outputs (offline, about 10 s).** This regenerates `parsed/` and `analysis/`. The outputs match the committed files byte for byte.

```bash
.venv/Scripts/python scripts/parse_outputs.py
.venv/Scripts/python scripts/analyze.py
```

**Rebuild the request files and run the tests.** The model-specific request files (166 MB) are not committed. `build_requests.py` downloads the pinned tokenizer files with public GETs into `.hf_cache/` and rebuilds all 32,742 requests. The rebuilt files match the SHA-256s in `requests/manifest.json`. The full test suite (44 tests) needs these files.

```bash
.venv/Scripts/python scripts/build_requests.py
.venv/Scripts/python -m pytest -q
```

**Re-run the models (paid).** Put `FEATHERLESS_API_KEY=...` in `.env`, then run `scripts/pilot.py --configs qwen llama`, which must print GO, followed by `scripts/run_requests.py`, `parse_outputs.py` and `analyze.py`. [HANDOFF.md](HANDOFF.md) describes the budget cap and the BOS check.
