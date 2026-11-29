# Task 02: Build prompts and request files

Follow [00_common.md](00_common.md). Prerequisite: Task 01 has been reviewed, and FIDELITY.md reflects its results. FIDELITY.md is authoritative.

## Single source of truth: `scripts/run_config.json`

Define every config here. The build, runner, pilot, cost and parse scripts all read this file, and none of them hard-codes parameters.

```json
{
  "provider": {"name": "featherless", "base_url": "https://api.featherless.ai/v1", "api_key_env": "FEATHERLESS_API_KEY"},
  "upstream": {"path": "../survey-simulations", "commit": "d0926093b57b373760679c4b6d7ef01d4447c387"},
  "conditions": ["demo", "persona_matched", "persona_released"],
  "configs": {
    "qwen":           {"model": "Qwen/Qwen2.5-7B-Instruct",          "tokenizer_repo": "...", "tokenizer_revision": "...", "samples": 5, "params": {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "repetition_penalty": 1.05, "min_p": 0.0, "max_tokens": 1024}, "strip_leading_bos": null},
    "llama":          {"model": "meta-llama/Llama-3.1-8B-Instruct",  "...": "...", "samples": 5, "params": {"temperature": 0.7, "top_p": 0.9, "top_k": 50, "repetition_penalty": 1.0, "min_p": 0.0, "max_tokens": 1024}},
    "mistral_greedy": {"model": "mistralai/Mistral-7B-Instruct-v0.3", "...": "...", "samples": 2, "params": {"temperature": 0.0, "max_tokens": 1024}},
    "mistral_t07":    {"model": "mistralai/Mistral-7B-Instruct-v0.3", "...": "...", "samples": 5, "params": {"temperature": 0.7, "top_p": 1.0, "top_k": 50, "repetition_penalty": 1.0, "min_p": 0.0, "max_tokens": 1024}}
  },
  "budget_usd": 8.0
}
```

Fill the tokenizer repo and revision from Task 01 (C1/C2). `strip_leading_bos` stays `null` until the pilot decides it.

## `scripts/build_requests.py`

1. Download tokenizer files only (`tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, plus `tokenizer.model` if needed) at the pinned revisions into `RERUN/.hf_cache/` with `huggingface_hub`. Verify each file's oid against `checks/provenance_results.json`, and abort on mismatch.
2. Build messages per condition exactly as in FIDELITY §2–§3. For `persona_released`, *re-execute the released logic* on a deep copy: `prompt[0]["content"] += f"\n\nAdditional profile information:\n{persona_descriptions[i]}"` with row-positional `i`.
3. Render: `text = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)`.
4. Write `requests/messages_<condition>.jsonl`, one model-agnostic line per respondent: `{respondent_id, row_index, condition, messages, persona_source_id}`. `persona_source_id` is the ATP1 id whose persona was used, `null` for demo, and the ATP1 row-0..641 id for released.
5. Write `requests/<config>.jsonl` with one line per request, ordered config → condition → row → sample:

```json
{"request_id": "qwen|persona_matched|104210|s0", "config": "qwen", "model": "Qwen/Qwen2.5-7B-Instruct",
 "condition": "persona_matched", "respondent_id": 104210, "row_index": 0, "sample_idx": 0,
 "prompt": "<rendered text>", "messages": [...], "params": {...},
 "prompt_sha256": "...", "tokens_with_special": 0, "tokens_without_special": 0, "first_token_ids": [...]}
```

6. Write `requests/manifest.json` with counts per config × condition, the sha256 of every file, upstream commit, tokenizer repos, revisions and oids, package versions, and a creation timestamp.

## Checks: `checks/request_build_checks.md` (all must PASS)

1. `demo` messages equal `eval(row["prompt"])` exactly, for all 642 rows.
2. `persona_matched` system equals the demo system + `"\n\nAdditional profile information:\n"` + ATP1 persona by ID. The user message is identical across conditions.
3. `persona_released` system equals the string produced by the released code logic, byte for byte.
4. Exactly 642 unique respondents per condition, and `samples` lines per respondent. All `request_id`s are unique, and the total matches PLAN.md (32,742).
5. Rendered prompts round-trip: re-rendering from `messages` reproduces `prompt`. Spot-print one rendered prompt per config to the report.
6. Context: for Mistral, max(`tokens_with_special`) + 1024 ≤ 4096. Report max and mean tokens per config × condition.
7. A fresh rebuild produces identical file hashes (determinism).
