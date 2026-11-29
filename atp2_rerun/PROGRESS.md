# Progress

Status key: `[ ]` todo · `[~]` in progress · `[x]` done · `[!]` blocked

## Phase 0–1 (Claude)

- [x] Verify API availability of all three models ([PROVIDERS.md](PROVIDERS.md))
- [x] Write fidelity spec ([FIDELITY.md](FIDELITY.md)) and plan ([PLAN.md](PLAN.md))
- [x] Confirm Codex plugin ready (codex-cli 0.172.0, ChatGPT login)

## Phase 2: Task 01 provenance and code paths (Codex)

- [x] A. Persona matching, consistency, leakage scan, greedy fingerprint
- [x] B. transformers code path (BOS, Mistral greedy, default top_k) for 4.51.3 and 5.5.3
- [x] C. Tokenizer oids, Llama mirror, template history, rendered examples
- [x] D. MMMU parser recovered verbatim; un-eval'd choices behaviour
- [x] Claude review of Task 01; FIDELITY.md updated (Mistral decoding now co-primary greedy and T=0.7)

## Phase 3–4: Tasks 02–04 (Codex)

- [x] 02 Request build (`requests/*.jsonl`, manifest, byte checks)
- [x] 03 Parsers and tests
- [x] 04 Runner, pilot, mock dry-run, cost estimate
- [x] 05 Request ACL repair, BOS pilot, all three mock dry runs, and cleanup
- [x] 05 `.pytest_cache` removed by Claude (sandbox could not read it); `pytest.ini` keeps tests runnable
- [x] Claude review and sign-off (2026-11-25)

## Phase 6: Paid run (User), see [HANDOFF.md](HANDOFF.md)

- [x] Account funded, key set
- [x] Pilot passed (qwen, llama; 2026-11-26)
- [x] Full run complete for qwen and llama, parsed outputs written (19,260 requests, $1.81, 2 failed)
- [!] Mistral (`mistral_greedy`, `mistral_t07`) blocked: Featherless serves it incorrectly (HANDOFF "Scope change")

## Log

- 2026-11-25 (Claude). Provider survey: Featherless serves all three models (FP8). Qwen2.5-7B and Mistral-7B-v0.3 are deprecated at DeepInfra and Together and have no OpenRouter or HF-provider endpoints. Found that the released ATP2 answer parser is missing from the repo and that Mistral v0.3's generation_config implies greedy decoding under the released HF code. Wrote PLAN, FIDELITY, PROVIDERS and the Task 01 brief.
- 2026-11-25 (Codex). Task 01 checks A?D recorded in [provenance_report.md](checks/provenance_report.md) and [provenance_results.json](checks/provenance_results.json). Confirmed 642/642 positional persona matches and 30/642 matches by ID. Mistral is greedy via the 4.51.3 pipeline and samples via 5.5.3. The caches contain zero duplicate demo prompt groups. The complete official Llama tokenizer history is gated. Verified an exact tokenizer and generation-config mirror, six rendered examples, and the verbatim MMMU parser.
- 2026-11-25 (Codex). Completed Tasks 02–04. Built 32,742 requests and passed all seven request checks. All 33 tests passed, including four paper-cache MAE regressions. The local pilot passed and the killed-and-restarted run reached 1,020 unique results. Verified parsing, scoring, and the budget stop, then removed the mock outputs and GO file. Public model prices imply $4.7945 expected and $5.6026 pessimistic. Recommended a $10 top-up and the configured $8 cap. [Request checks](checks/request_build_checks.md) · [Parser and scoring checks](checks/parser_behaviour.md) · [Mock dry run](checks/dry_run_report.md) · [Cost estimate](checks/cost_estimate.md)
- 2026-11-25 (Codex). Task 05 reset the request ACLs and verified that rebuilding preserves all eight SHA-256s and uses inherited permissions. All 37 tests passed. The three mock pilots confirmed BOS with seven one-token completions each. All three resumed to 1,020 unique results and passed parsing, scoring, and the budget stop. Removed mock outputs and archived the Task 04 mock report under its mock name. The sandbox could inspect 50 files and six subdirectories. Access to `.pytest_cache` remained blocked. [Dry-run and ACL report](checks/dry_run_report.md) · [Updated cost estimate](checks/cost_estimate.md)
- 2026-11-25 (Claude). Review and sign-off. Outside the Codex sandbox: 37/37 tests pass, every workspace file is readable, the requests total 32,742 (12 config × condition cells), and an independent rebuild of 216 sampled requests from the upstream CSVs matched prompt text, messages, params and token counts byte for byte. The Llama prompts start with a doubled BOS (`128000, 128000`), as in the original pipeline. Offline `--dry-run` gives $4.79, and the runner refuses to start without a pilot GO. Found and had Codex fix two issues: sandbox-private ACLs on `requests/`, and a BOS adjustment that could only strip, not prepend. Removed the stale caches. FIDELITY §4 updated to `bos_adjust`. HANDOFF.md finalised: the next step is the user funding Featherless ($10) and running the pilot.

### Phase 7: Analysis

- [x] Task 06 Qwen and Llama analysis, parser checks, bootstrap intervals, and full offline test suite
- 2026-11-26 (Codex). Reparsed 19,260 requests for 642 respondents, including 576 eligible respondents. Reproduced the three registered parsers and A3 counts, confirmed EOT equality on Llama, verified all 30 placebo prompts and their sent hashes per sample, and recorded the two failed Qwen requests. Ran 10,000 joint respondent bootstrap draws and wrote 10 CSV tables, [results.json](analysis/results.json), and the [analysis report](analysis/ANALYSIS_REPORT.md). The final CLI run of `.venv/Scripts/python.exe scripts/analyze.py` took 28.616 s. All 44 tests passed, including seven Task 06 tests. The full suite used in-memory HTTP under a socket guard, and the legacy pilot tests now exercise the current config selection and billed-token checks.
- [x] Claude review of Task 06 and findings write-up ([FINDINGS.md](FINDINGS.md))
- 2026-11-26 (Claude). Reviewed the run and Task 06. Outside the sandbox, 44/44 tests pass. Claude's independent recomputation matches the headline per-sample contrasts, coverage and cache agreement. The analysis baselines equal the audit's `cv_population_median_mae` and `cv_group_median_mae` for the paper pairs to every printed digit, so the fold-order note in Codex's reply has no effect. Reviewed the mid-run `pilot.py` change (BOS decided from billed tokens): sound. Added deviation 8 (Qwen continues past `<|im_end|>` on Featherless) and the `answer_eot` parser to FIDELITY. Findings: matched personas do not reduce MAE (M − D −0.002 Qwen, −0.008 Llama, CIs include 0). The alignment bug costs at most about 0.05 points. Matched personas add respondent-specific signal, but a less accurate prediction distribution cancels it. Every arm loses to the party-median baseline (0.39 versus 0.58–0.66). The new stack reproduces the paper cache. Mistral remains open.
