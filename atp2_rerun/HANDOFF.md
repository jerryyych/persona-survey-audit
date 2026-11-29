# Handoff: paid run (user steps)

> **2026-11-26: Qwen and Llama run complete and analysed. See [FINDINGS.md](FINDINGS.md).** Mistral is still blocked (see "Scope change" below and the open items in FINDINGS).

Status: **READY for Qwen and Llama** (signed off by Claude 2026-11-25; scope reduced 2026-11-26, see "Scope change" below; Mistral blocked). All preparation is done and verified offline. The remaining steps need money and an API key.

## What will be sent

32,742 prepared requests in `requests/*.jsonl` (manifest with sha256s in `requests/manifest.json`):

| Config | Model on Featherless | Samples per respondent | Requests |
| --- | --- | ---: | ---: |
| `qwen` | `Qwen/Qwen2.5-7B-Instruct` | 5 | 9,630 |
| `llama` | `meta-llama/Llama-3.1-8B-Instruct` | 5 | 9,630 |
| `mistral_greedy` | `mistralai/Mistral-7B-Instruct-v0.3` (T=0) | 2 | 3,852 |
| `mistral_t07` | `mistralai/Mistral-7B-Instruct-v0.3` (T=0.7) | 5 | 9,630 |

Each config covers 642 respondents × 3 conditions (`demo`, `persona_matched`, `persona_released`). Estimated cost is **$4.79 expected and $5.60 pessimistic** ([checks/cost_estimate.md](checks/cost_estimate.md)). The runner stops itself at **$8.00**.

## 1. Fund the provider

1. Create an account at featherless.ai and select the **Pay-As-You-Go** plan ($0/month base).
2. Add **$10** of credits. The minimum is 5, credits do not expire, and only successful requests are billed.
3. Create an API key under Account → API keys.

## 2. Set the key

Create the file `ATP2 Rerun/.env` with one line (the scripts never print or store it):

```
FEATHERLESS_API_KEY=<your key>
```

## Scope change (2026-11-26): Qwen and Llama only

Featherless' `mistralai/Mistral-7B-Instruct-v0.3` is broken on the provider side. Greedy (T=0) requests on the real prompts return `no_response` (HTTP 500, or HTTP 200 with an error body). Sampled requests that succeed produce garbled text, even though the billed prompt count (349) matches the HF target. Until Mistral is served correctly, or run on another provider, the run covers **`qwen` and `llama` only**: 19,260 requests, about $1.82 expected.

Two related fixes:
- `pilot.py` now checks the prompt-token count Featherless *billed* (recovered from `usage.cost`), because its `usage.prompt_tokens` disagrees with its own `/tokenize` endpoint and billing dashboard. Its `/tokenize` call now sends `text` and reads `count`.
- `pilot.py --configs` pilots a subset. The GO covers only those configs, and `run_requests.py` refuses any others. Without `--configs`, `run_requests.py` runs the configs the pilot covered.

## 3. Pilot (about 60 small requests, roughly $0.01)

```bash
cd "<workspace>/ATP2 Rerun"
.venv/Scripts/python.exe scripts/pilot.py --configs qwen llama
```

The notice "None of PyTorch, TensorFlow >= 2.0, or Flax have been found" is harmless. Only tokenizers are used.

The pilot prints **GO** or **NO-GO** and writes `checks/pilot_report.md` and `checks/pilot_decisions.json`. It decides how to handle BOS for each model, so that the server sees exactly the token sequence of the paper's HF pipeline. It also checks parse rates, cost per request and Mistral greedy repeatability.

- **NO-GO with 403 on `llama`:** Llama 3.1 is a gated model. Link a Hugging Face account that has accepted the Llama 3.1 licence in Featherless settings (or ask Featherless support), then re-run the pilot.
- **Any other NO-GO:** stop and bring `checks/pilot_report.md` back for review. Do not use `--force`.

## 4. Full run

```bash
.venv/Scripts/python.exe scripts/run_requests.py
.venv/Scripts/python.exe scripts/parse_outputs.py
```

With no `--configs`, `run_requests.py` runs exactly the configs the pilot GO covers (it prints `Configs: qwen, llama`). It refuses to start without a pilot GO. It is resumable: if it stops (budget cap, network, credits, Ctrl-C), run the same command again and finished requests are skipped. Progress prints every 30 s. Raw outputs go to `raw/<config>/<condition>.jsonl`, and parsed CSVs in the upstream cache schema go to `parsed/`.

## 5. Bring back for analysis

The `raw/` and `parsed/` folders (including `parsed/parse_summary.csv`), `checks/pilot_report.md`, and the final console summary. Planned analysis: persona minus demo MAE with coverage, the alignment-bug effect, and stack drift against the paper cache (PLAN.md).
