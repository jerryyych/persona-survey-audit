# Fidelity spec: matching the paper's ATP2 prompting and output format

This spec reproduces Krsteski et al. (ACL 2026) as released at upstream commit `d0926093`, with one deliberate change: the persona text is joined by respondent ID instead of by row position. Every other deviation is listed in §6.

All former verification items were resolved by Task 01 ([checks/provenance_report.md](checks/provenance_report.md)) and are reviewed and frozen as of 2026-11-25.

## 1. Sources of truth

| What | Where |
| --- | --- |
| Prompt template (text) | Paper App. B.3 "ATP prompt template" (p. 18) |
| Prompt template (as run) | `survey-simulations/datasets/atp2/data/human_test.csv`, column `prompt` (pre-built message lists) |
| Persona insertion | `survey-simulations/datasets/atp2/simulate.py` lines 55–62 |
| HF generation path | `survey-simulations/src/synrec/methods/simulate_hf.py` |
| Temperature | Paper §4 "fixed sampling temperature of τ = 0.7" and `configs/simulate_hf.yaml` (`temperature: 0.7`) |
| Answer coding | `survey-simulations/datasets/atp2/evaluate.py` (`A→4, B→3, C→2, D→1, E/F→NaN`) |
| Persona construction | Paper §3 and App. B.3: an auxiliary LLM summarises demographics plus **waves 1:T−1** (W146–W148). The target is W149. No construction code is released. |

## 2. Prompt messages (unchanged from release)

For each of the 642 rows of `atp2/data/human_test.csv`:

```python
messages = eval(row["prompt"])   # released code uses eval; ast.literal_eval gives identical strings (verified 642/642, Task 01 A1)
# messages == [{"role": "system", "content": SYSTEM}, {"role": "user", "content": USER}]
```

`SYSTEM` is `"You are a survey respondent. Adopt this profile: <Key: Value; …> Answer as yourself in first person. Pick exactly one option from the list. Output only one uppercase letter from [A, B, C, D, E, F]. No words, no punctuation, no explanations, no qualifiers. Do not discuss ethics, study design, or what most people would do."`

`USER` is the question, a blank line, `Choices:`, then `A: Excellent` … `F: Refused/Web blank`.

No whitespace normalisation, trimming or re-templating is applied. The six options (including E "Not sure" and F "Refused/Web blank") are kept, as in the release.

## 3. Conditions

| Condition | System message | Role |
| --- | --- | --- |
| `demo` | `SYSTEM` | Silicon sampling / demo-only, re-run on the new stack (TODO sub-item 2) |
| `persona_matched` | `SYSTEM + "\n\nAdditional profile information:\n" + P_atp1[id]` | **The correction.** `P_atp1[id]` is `persona_description` from `atp1/data/human_test.csv` for the same `id`. |
| `persona_released` | `SYSTEM + "\n\nAdditional profile information:\n" + row["persona_description"]` | Reproduces the paper's (row-misaligned) input on the new stack. This separates the alignment fix from stack drift. |

Rationale for using the ATP1 persona: both target items are W149, and the paper builds personas from W146–W148 histories plus demographics, so a respondent's persona does not depend on the target item. All 642 ATP2 IDs are in ATP1 with identical profile fields, and the released ATP2 personas are exactly ATP1 rows 0–641 in order. Verified in Task 01 (A1–A5): profiles match 642/642. ATP1-by-ID personas have 0 gender and 0 age disagreements with the ATP2 profile, versus 312 and 431 for the released personas. 49 matched personas mention the Supreme Court or courts in general terms, and none contains an ATP2 answer phrase. Personas are documented as built from W146–W148, but the construction code is not released, so leakage is screened rather than ruled out.

## 4. Rendering and transport

**Primary path:** pre-render each prompt locally with the model's own HF chat template and send it to `/v1/completions` as a raw string. This reproduces what `simulate_hf.py` fed the model:

```python
text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
pipeline(text, ...)   # string input → tokenizer(text) with add_special_tokens=True (verified)
```

- Tokenizer and chat template come from the official repo at a pinned revision: Qwen `a09a35458c702b33eeacc393d103063234e8bc28`, Llama `0e9e39f249a16976918f6564b8830bc894c89659`, Mistral `c170c708c41dac9275d15a8fff4eca08d52bab71`. Llama is gated. Use an ungated mirror only if its `tokenizer.json`, `tokenizer_config.json` and `special_tokens_map.json` match the official files by HF git blob oid. Verified: `aifeifei798/Meta-Llama-3.1-8B-Instruct@0efe747f14143b067f4cc6e3f5b3c7b7834736f1` matches all four official blobs (Task 01 C1–C2).
- Check the commit history of each repo's `tokenizer_config.json` for chat-template changes after the paper's run window (2025). Result (Task 01 C3): the last edits are 2024-09-19 (Qwen), 2024-07-30 (Llama) and 2024-08-20 (Mistral). There are no 2025+ template changes, though the full Llama history is gated.
- Llama 3.1's template injects `Cutting Knowledge Date: December 2023` / `Today Date: 26 Jul 2024` when `date_string` is unset. Keep that default, which is what the original pipeline produced.
- **BOS handling (verified, Task 01 B1 and C4).** `pipeline(str)` tokenises with `add_special_tokens=True` in both 4.51.3 and 5.5.3, so the original Llama inputs began `128000, 128000` and the Mistral inputs `1, 1` (*doubled* BOS). Qwen has no BOS. Target: the server-side sequence must equal `tokenizer(text, add_special_tokens=True)`. For each model, the pilot picks `bos_adjust ∈ {none, strip, prepend}` (set in Task 05). Candidates are probed first with `/v1/tokenize`, and the choice is then **confirmed on `/v1/completions`** with `max_tokens: 1`, requiring `usage.prompt_tokens == len(tokenizer(text, add_special_tokens=True))`. Completions evidence wins on disagreement. Every main pilot request must then match the target count, or the result is NO-GO. The runner applies the chosen adjustment and records `sent_prompt_sha256`.
- **Fallback path:** `/v1/chat/completions` with the raw `messages`. Use it only if the completions endpoint fails the pilot, and record it as a deviation.

## 5. Decoding parameters

`simulate_hf.py` passes only `temperature=0.7`, `max_new_tokens=1024` and `pad_token_id`. All other settings fall back to each model's `generation_config.json`, then to `transformers` defaults. Every request sets every parameter **explicitly**, because vLLM-style servers may otherwise apply the model's generation config on their own.

| Model | generation_config.json (fetched 2026-11-25) | Effective original decoding | Request parameters |
| --- | --- | --- | --- |
| Qwen2.5-7B-Instruct | `do_sample: true, temperature 0.7, top_p 0.8, top_k 20, repetition_penalty 1.05` | sample, T=0.7, top_p 0.8, top_k 20, rep 1.05 | `temperature 0.7, top_p 0.8, top_k 20, repetition_penalty 1.05, min_p 0, max_tokens 1024` |
| Llama-3.1-8B-Instruct | `do_sample: true, temperature 0.6, top_p 0.9` (no top_k) | sample, T=0.7 (override), top_p 0.9, top_k = transformers default (50), verified (Task 01 B3) | `temperature 0.7, top_p 0.9, top_k 50, repetition_penalty 1.0, min_p 0, max_tokens 1024` |
| Mistral-7B-Instruct-v0.3 | no `do_sample` / sampling keys | **depends on transformers version** (Task 01 B2). Under 4.51.3, the pyproject lower bound released 2025-04-14 and contemporaneous with the paper runs, the pipeline is **greedy** and `temperature=0.7` is ignored with a warning. Under 5.5.3, the uv.lock pin released 2026-04-09, the pipeline **samples** at T=0.7 with top_k 50 and top_p 1.0. | `mistral_greedy`: `temperature 0, max_tokens 1024`. `mistral_t07`: `temperature 0.7, top_p 1.0, top_k 50, repetition_penalty 1.0, min_p 0`. |

Which Mistral config the paper cache used cannot be established from the release. Cached prompts have no duplicates, so the greedy-determinism fingerprint is unavailable (Task 01 A6), and the README notes some runs were regenerated after a storage loss. Both configs are therefore **co-primary**. After the run, a discriminating diagnostic is the per-respondent agreement between each config's `demo`/`persona_released` answers and the paper cache's `silicon_sampling`/`concept_guided` answers. Greedy should agree far more often than sampling if the cache was greedy, allowing for FP8 drift. The paper text (τ=0.7 for all) favours `mistral_t07`, and the 2025 code path favours `mistral_greedy`.

Verified in Task 01 (B3, B4): Llama resolves to top_k 50, top_p 0.9, repetition_penalty 1.0, with min_p disabled. `max_new_tokens=1024` is the only length cap, and there are no default stop strings.

Stop conditions use the model's default EOS set; no extra stop strings are added. Llama EOS ids are 128001, 128008 and 128009.

## 6. Known, unavoidable deviations

1. **Precision and engine.** FP8 on Featherless (vLLM-like) versus bf16 HF `transformers` with flash-attention-2. Both arms share the new stack, so the persona-minus-demo contrast is internally valid. Absolute agreement with the paper cache is not expected.
2. **Seeds.** Not reproducible on the provider. Sampling sensitivity comes from K independent samples instead.
3. **Repeated samples.** The paper used one generation per respondent. Here K=5 per respondent for sampled configs, with sample 0 as the paper-like single draw and K used for sensitivity. Greedy Mistral gets K=2 to test determinism on FP8.
4. **Template revision.** The current `main` chat templates are used. Their last edits predate 2025 (see §4), so this is low risk.
5. **Answer parser.** `synrec.utils.parse_multi_choice_response` and `get_multi_choice_info` are imported by `simulate.py` but are **missing** from the release. See §7.
6. **Released simulator path.** `simulate.py` reads `data/atp/human_test.csv`, but the release ships `data/human_test.csv`, so the released script was not run as-is from this tree. This is a provenance note only.
7. **Transformers version unknown.** It only matters for Mistral decoding (§5), which is covered by running both configs.
8. **Qwen stopping on Featherless (found in the run).** The HF pipeline stops at `<|im_end|>` (EOS 151645). Featherless sometimes continues past it. 187 of 9,630 Qwen responses are a letter plus a newline, and 14 are a letter plus run-on text with the special tokens stripped (`"D\nsystem …"`). Handled with the `answer_eot` sensitivity parser (§7). Conclusions are unchanged ([FINDINGS.md](FINDINGS.md)).

## 7. Output format and parsing

Raw text is always stored, so any parser can be re-applied later.

- **`answer` (primary).** A conservative reconstruction of the MMMU-style parser (`parse_multi_choice_response(response, all_choices, index2ans)` from MMMU's `eval_utils.py`, whose name and signature the release imports), applied with `all_choices = A–F` and `index2ans` from the **eval'd** `choices` list. Unparseable responses get **missing**, not a random letter.
- **`answer_paper_compat` (sensitivity).** The verbatim MMMU function with its random fallback (seeded), called exactly as `simulate.py` does. That call passes the un-eval'd `choices` *string*, so `get_multi_choice_info` builds 75 single-character choices, A through U+008B (verified, Task 01 D2). The fallback count is reported. Verbatim source: MMMU commit `aa9b70da`, saved in `scripts/mmmu_parser_verbatim.py`.
- **`answer_strict` (diagnostic).** A letter only if the stripped response is exactly one letter A–F.
- **`answer_eot` (sensitivity, added 2026-11-26 after the run; deviation 8).** `parse_primary(text.split("\n", 1)[0])`. This reconstructs the HF stop at Qwen's `<|im_end|>`. It equals `answer` on every Llama record.

Parsed files mirror the upstream cache layout and schema: all 33 `human_test.csv` columns plus `answer`. For persona conditions, `persona_description` holds the persona actually sent. Files are written to `parsed/<model>/<config>/<condition>/sample_<k>.csv`, so `audit_persona_predictions.py`-style code and upstream `evaluate.py` can consume them unchanged. Scoring follows `atp2/evaluate.py`: `A–D → 4–1`, and E/F/missing are excluded.
