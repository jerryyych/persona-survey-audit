# Task 04: Runner, pilot, mock dry-run, cost estimate

> Superseded in part by [05_review_fixes.md](05_review_fixes.md): `strip_leading_bos` became `bos_adjust` (none/strip/prepend), and the BOS choice is confirmed on `/v1/completions`.

Follow [00_common.md](00_common.md). All behaviour is driven by `scripts/run_config.json`. **No real API calls.** Everything is tested against a local mock server.

## `scripts/run_requests.py`

- CLI: `--configs`, `--conditions`, `--respondents N` (first N rows, for subsets), `--max-samples K`, `--concurrency` (default 16), `--budget-usd` (default from config), `--transport {completions,chat}` (default completions), `--base-url` (override for mock), `--dry-run` (count requests and estimate cost, no network), `--force` (skip the pilot-GO requirement).
- The API key comes from the env var named in the config, or from `RERUN/.env`. Never log or write the key.
- Transport:
  - `completions`: POST `/v1/completions` with `{"model", "prompt", **params, "stream": false}`. If the config's `strip_leading_bos` is true, remove the tokenizer's literal BOS string from the start of `prompt` (only if it is there).
  - `chat`: POST `/v1/chat/completions` with `{"model", "messages", **params}`.
- Output is append-only `raw/<config>/<condition>.jsonl`, one record per attempt-final result: `request_id, config, condition, respondent_id, sample_idx, transport, prompt_sha256, sent_prompt_sha256, params, status_code, text, finish_reason, usage, cost_usd, server_model, response_id, error, attempts, started_at, ended_at, latency_s`. Do not store the full response headers.
- **Resumable.** Skip request_ids that already have a successful record. A rerun retries only the missing or failed ones.
- Retries use exponential backoff with jitter on 429/5xx/timeouts (max 6 attempts). Do not retry other 4xx; record them. For 401/402/403, stop the whole run with a clear message (bad key, out of credits, or gated-model access).
- **Budget guard.** Running cost is the sum of `usage.cost` over all successful records in `raw/`; fall back to tokens × price when `usage.cost` is absent. Stop scheduling new requests when running cost plus in-flight estimate reaches `--budget-usd`, and print how to resume.
- Without `--force`, refuse non-pilot runs unless `checks/pilot_decisions.json` exists with `"go": true`.
- Progress line every ~30 s: done / total, failures, cost so far, ETA.

## `scripts/pilot.py`

Real-run design (about 70 requests, a few cents):

1. `/v1/tokenize` on one rendered prompt per model. Compare with local `tokens_with_special` / `tokens_without_special` to learn whether the tokenize endpoint adds BOS.
2. Completions, first 5 respondents × 3 conditions × 4 configs × 1 sample (`mistral_greedy` × 2). For each, compare `usage.prompt_tokens` with the local counts. For each model, decide the `strip_leading_bos` value that makes the server-side sequence equal the **original HF pipeline's** sequence (per Task 01 B1: doubled BOS or not). If neither variant matches, NO-GO for that model.
3. Chat transport, 2 respondents × `demo` × each model. Record `prompt_tokens`, as evidence of whether the server-side template matches the local render.
4. Report parse rates (all three parsers), finish_reason, `usage.cost` per request against the estimate, mistral_greedy repeat agreement, and latency.
5. Write `checks/pilot_report.md` and `checks/pilot_decisions.json` (`{"go": bool, "reasons": [...], "strip_leading_bos": {"qwen": ..., ...}, "transport": "completions", "measured_cost_per_request": {...}}`). Print GO or NO-GO. The pilot's raw records go to `raw_pilot/`, not `raw/`.

## `scripts/mock_server.py`

A local OpenAI-compatible stub for `/v1/completions`, `/v1/chat/completions` and `/v1/tokenize`. It returns mostly single letters, sometimes words or rambles, and sometimes 429/500. `usage.prompt_tokens` comes from the local tokenizer with a configurable "server adds BOS" flag, and it returns `usage.cost`. `tests/test_runner.py` covers retry, resume, budget stop and BOS stripping against the mock.

## End-to-end dry run (must pass, record in `checks/dry_run_report.md`)

Run the mock, then `pilot.py --base-url <mock>`, then `run_requests.py --respondents 20 --base-url <mock>`, then `parse_outputs.py`, then `score.py`. Show that every stage works, outputs have the expected schema and counts, a killed-and-restarted run resumes without duplicates, and the budget cap triggers. Afterwards delete mock outputs from `raw/`, `raw_pilot/`, `parsed/` and `checks/pilot_decisions.json`, so the real run starts clean. Keep the report.

## `scripts/estimate_cost.py` → `checks/cost_estimate.md`

- Input tokens: sum of `tokens_with_special` per config × condition from `requests/*.jsonl`.
- Prices: live public GET `https://api.featherless.ai/v1/models/<model>` (`pricing.prompt`, `pricing.completion`, USD per token). Record the fetch time.
- Output tokens, three scenarios: expected (2 tokens per response), pessimistic (5% of responses hit 1024 tokens), absolute ceiling (all hit `max_tokens`; report it but do not use it for budgeting).
- Table per config and in total. Recommend a top-up amount (rounded up to $5 multiples, at least pessimistic × 1.5) and the `budget_usd` cap.
