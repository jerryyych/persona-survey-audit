# Task 01: Provenance and code-path verification

Follow [00_common.md](00_common.md). Output: `checks/provenance_report.md` (human-readable, one section per check, each ending in **PASS / FAIL / UNRESOLVED** plus evidence), `checks/provenance_results.json` (machine-readable), and `scripts/check_provenance.py` for the data checks (A).

## A. Persona matching (data)

Inputs: `survey-simulations/datasets/atp1/data/human_test.csv` (690 rows) and `.../atp2/data/human_test.csv` (642 rows).

1. Every ATP2 `id` is in ATP1 exactly once, and the 25 structured profile columns are identical by ID. Also, the ATP2 system prompt's profile segment (text between `Adopt this profile: ` and ` Answer as yourself`) equals ATP1's by ID.
2. Released ATP2 personas equal ATP1 persona rows 0–641 by position. Count how many also match by ID (expected 30).
3. **Consistency of persona with profile** for (a) ATP1-by-ID personas and (b) released ATP2 personas, each against the ATP2 profile:
   - gender: pronoun- and keyword-based (she/her/woman/female versus he/him/man/male), reporting agree / disagree / undetermined counts;
   - age: map explicit ages or decades in the text ("in her late thirties", "a 50-64-year-old", "retired", …) to the profile `age_cat` where determinable;
   - party or ideology keywords versus `party_summary` / `ideology` where determinable.

   Expected: ATP1-by-ID is near-fully consistent and released ATP2 has around 328 gender disagreements. Report both, with 5 example disagreements from each set.
4. **Target-leakage scan.** Count ATP1-by-ID personas mentioning the Supreme Court, justices, courts or judicial views (regex, case-insensitive), and quote up to 10 snippets. Personas come from W146–W148, so mentions are *not* necessarily leakage of the W149 answer. Report them neutrally so the planner can judge. Do the same for ATP1's own target (standard of living compared with parents).
5. Check for NaN or empty persona text, and the length distribution of personas (characters).
6. **Greedy-decoding fingerprint.** Find groups of ATP2 (and ATP1) rows whose `demo` system prompts are byte-identical. For each model's released `silicon_sampling.csv`, report whether answers within each group are identical. Under greedy decoding they must be; under sampling they need not be. Report group counts honestly even if there are too few to conclude anything.

## B. Original HF code path (source reading)

Use the source of `transformers` **4.51.3** (the `pyproject.toml` lower bound, close to the paper's 2025 runs) and **5.5.3** (the `uv.lock` pin). Read it from PyPI wheels or the GitHub tags; no torch install is needed. For each version, cite file and line.

1. `pipeline("text-generation")(str_prompt)`: does preprocessing tokenize with `add_special_tokens=True` (default)? Is anything different when the input is a plain string versus a chat list? Conclude whether Llama and Mistral inputs carried a doubled BOS in the original runs.
2. `generate(..., temperature=0.7)` with a generation_config lacking `do_sample` (Mistral v0.3 case): greedy or sampled? Quote the warning or validation logic.
3. Default `top_k` when sampling and the generation_config lacks `top_k` (Llama case). Also the default `top_p`, `repetition_penalty` and `min_p`.
4. `max_new_tokens=1024` and `pad_token_id` handling. Any default `stop_strings`?

## C. Model files (public HF metadata)

1. For each official repo at the pinned sha (FIDELITY §4), record the git blob or LFS oid of `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json` and `generation_config.json`. The tree API (`https://huggingface.co/api/models/<repo>/tree/<sha>`) works for gated repos' metadata even when the file download does not.
2. Llama is gated. Find an ungated mirror whose tokenizer files match the official oids exactly (try `NousResearch/Meta-Llama-3.1-8B-Instruct`, then others), and record the mirror repo and sha. Also confirm the official Llama `generation_config.json` content by oid match with a mirror. If no exact match exists, report UNRESOLVED.
3. Commit history of `tokenizer_config.json` (chat template) in each official repo (`/api/models/<repo>/commits/main`). List commits touching it with dates. Flag any template change after 2025-01-01.
4. Render one demo prompt and one persona prompt per model with `apply_chat_template(..., tokenize=False, add_generation_prompt=True)` and save them to `checks/rendered_examples/<model>_<condition>.txt`. Report token counts with `add_special_tokens=True` and `False`, and show the first 5 token ids of each.

## D. Missing answer parser

`datasets/atp{1,2}/simulate.py` import `parse_multi_choice_response` and `get_multi_choice_info` from `synrec.utils`, but neither is in the release.

1. Fetch the MMMU benchmark's `eval_utils.py` (GitHub `MMMU-Benchmark/MMMU`, `mmmu/utils/eval_utils.py` or the current path). Save the two functions **verbatim** to `scripts/mmmu_parser_verbatim.py` with the source URL and commit sha in a header comment. Confirm the signatures match the release's call sites.
2. Show what `get_multi_choice_info(choice)` returns when `choice` is the **un-eval'd** string from `test_dataset["choices"].tolist()[0]`, exactly as `simulate.py` passes it: the number of choices and the first 10 keys. Then show the result for the eval'd list. State the consequence for parsing "D", "Poor", "D. Poor" and a long rambling answer.
3. Note the data-path mismatch (`data/atp/human_test.csv` in simulate.py versus `data/human_test.csv` in the repo) as a provenance remark.

## Acceptance

Every **[VERIFY]** tag in FIDELITY.md is answered in the report. Each answer states its implication for FIDELITY §4–§7 as "no change" or "proposed change: …". Do not edit FIDELITY.md yourself.
