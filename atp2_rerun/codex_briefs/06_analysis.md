# Task 06: Analysis of the paid run (Qwen and Llama)

Follow [00_common.md](00_common.md). **No network calls of any kind** (the run is finished). Do not modify `raw/`, `raw_pilot/`, `parsed/`, `requests/`, `checks/` (except adding files), or the upstream checkout. `numpy` is available in `.venv`; pandas is not, so do not add it.

## Context (verified by Claude)

- The run covers `qwen` and `llama` only. Mistral was not reachable on Featherless for the user's account, so `mistral_greedy` and `mistral_t07` were skipped. Every script must work with whichever configs exist in `raw/` and must not fail on absent ones.
- `raw/<config>/<condition>.jsonl` has 3,210 records per cell (642 respondents × 5 samples), each request_id unique. Two Qwen records failed (`status_code` 200, `text` null, error "Invalid success response or token usage"): `qwen|demo|201801093717|s1` and `qwen|persona_matched|201701722184|s3`. Treat them as missing predictions and list them in the report.
- **Qwen stopping deviation (new, deviation 8).** The HF pipeline stops at `<|im_end|>` (EOS 151645, provenance B4). Featherless sometimes does not: about 1–3% of Qwen responses are `"D\n"` or a letter followed by run-on text such as `"D\n.Disclaimer: …\nuser\n…"` or `"D\nsystem …"`. That text is the end-of-turn marker with special tokens stripped, which the paper's pipeline would never have produced. The pre-registered primary parser returns missing for `"D\n"` (the MMMU rule looks for `" D "`), so it understates Qwen coverage. Llama is clean: every response is one letter with `completion_tokens = 1`.
- Truth: the upstream ATP2 `human_test.csv` through `rerun_data.human_rows` and the `score.py` maps (`A–D → 4–1`, E/F → NaN). **Eligible** respondents have truth A–D.
- Paper caches for the same models: `datasets/atp2/outputs/simulated_data/<model>/silicon_sampling.csv` (demo, paper stack) and `concept_guided.csv` (released persona, paper stack), one sample each. Use model dirs `llama` and `qwen`.

## Parsers

Re-derive every prediction from `raw/` and assert that the three pre-registered parsers (`answer`, `answer_paper_compat`, `answer_strict`) reproduce `parsed/` exactly. Add one sensitivity parser, defined in `scripts/parsers.py` with a unit test:

- `answer_eot`: `parse_primary(text.split("\n", 1)[0])`. This reconstructs the HF stop at the end-of-turn marker. It must equal `answer` for every Llama record (assert this).

Report all four parsers. The **headline parser is `answer` (pre-registered)**, and `answer_eot` is the main sensitivity check. `answer_paper_compat` uses a random fallback, so report it but never use it as the basis for a contrast's conclusion.

## Estimands

Arms: `D` = demo, `M` = persona_matched, `R` = persona_released. All are on the new stack. `P_D` and `P_R` are the paper-cache demo and released persona (paper stack, one sample).

For each config × parser:

1. **Coverage.** Per arm, the A/B/C/D/E/F/missing shares over all 642 respondents (pooled over samples, plus the per-sample range). Also the share of eligible respondents with an A–D prediction.
2. **Per-sample paired MAE (primary).** For a contrast X − Y and sample k, the paired set is the eligible respondents where both X_k and Y_k are A–D. Compute MAE_X, MAE_Y and their difference on that set, then average over k = 0..4 (the samples are independent, so pairing by k is only an indexing convention). Also report the mean signed error (prediction minus truth) and the exact-match rate.
3. **Respondent-mean error (secondary).** For each respondent and arm, the mean |pred − truth| over that respondent's scorable samples. The contrast uses respondents scorable at least once in both arms.
4. **Missing-data sensitivity.** Run the contrasts on all eligible respondents in two variants: (a) missing/E/F replaced by the cross-fitted population median, and (b) missing/E/F charged the maximum loss of 3. Reuse the fold rule from `../audit_persona_predictions.py` (`crossfit_baselines`: `np.random.default_rng(20261119)`, `permutation(len(rows)) % 5` over the eligible rows in upstream row order).
5. **Contrasts.** `M − D` (corrected persona effect), `R − M` (alignment-bug effect), and `R − D` (new stack). Also `P_R − P_D` on the paper cache, paired the same way, for comparison with the new-stack `R − D`.
6. **Uncertainty.** A paired respondent bootstrap: B = 10,000, `np.random.default_rng(20261126)`. Each replicate resamples eligible respondent indices once and applies them jointly to every arm, sample and statistic, and recomputes each statistic, including its paired set, on the resampled rows. Report 95% percentile CIs for every MAE difference in items 2–5 and 7.
7. **Matching contribution (reassignment).** Port `shuffled_mae` and `within_group_shuffled_mae` exactly from `../audit_persona_predictions.py` (strata = `party_summary`, with missing as `"Missing"`). For each arm and sample, on that arm's own scorable eligible set, report the observed MAE, global and within-party shuffled MAE, and the matching contribution (observed − shuffled). The key comparison is the matching contribution of M versus R (and versus D), averaged over k, with bootstrap CIs. It asks whether the correctly matched persona carries respondent-specific signal beyond the shift in the distribution of predictions.
8. **Baselines.** Cross-fitted population median and party-group median (minimum training group size 20, else the fold median), exactly as in the audit. Score them on each contrast's paired set (averaged over k) and on all eligible respondents.
9. **Distribution and population mean.** Per arm, the pooled A–F share vector versus the human shares (over all 642), the total variation distance over A–D among substantive answers, and the mean predicted score versus the human mean score over eligible respondents with an A–D prediction. Also report the population-mean bias. It is the quantity the paper's rectification targets.
10. **Sampling sensitivity.** Per config × arm × parser: the share of respondents whose 5 samples all agree (missing counts as a category), mean pairwise agreement across the 10 sample pairs, the SD across k of the per-sample MAE in item 2, and the MAE of each respondent's modal A–D answer (ties broken toward the lower score, documented).
11. **Stack drift.** For `D` versus `P_D` and `R` versus `P_R`: coverage, MAE on each one's own scorable eligible set, the distribution, and the **cache-agreement diagnostic**. That is the mean over respondents and k of 1[new_k == paper], compared with the new stack's own mean pairwise agreement from item 10. If the paper answer were one more draw from the new stack's per-respondent distribution, the two would be equal in expectation. Report both, their difference and a bootstrap CI.
12. **Alignment-bug mechanism.** Respondent flags:
    - (i) `identical` (the 30 respondents whose released persona text equals the matched one);
    - (ii) released-persona gender conflict;
    - (iii) released-persona age conflict.

    Reuse the A3 cue rules from `scripts/check_provenance.py`, importing them rather than copying, and reproduce the A3 counts 312/312/18 and 195/431/16 as an assertion. Report `R − M` within each group, with a bootstrap CI. **Placebo check:** in the `identical` group, R and M send byte-identical prompts, so `R − M` must be consistent with zero. Assert prompt identity from `requests/messages_*.jsonl` or the request prompts.

## Outputs

- `scripts/analyze.py`. It reads only local files and writes:
  - `analysis/results.json`: every number above, keyed by config, parser, estimand and arm or contrast, with n's;
  - `analysis/tables/*.csv`: one tidy table per estimand family;
  - `analysis/ANALYSIS_REPORT.md`: factual tables with n's and CIs, the two failed requests, the Qwen stopping deviation with counts per arm of `"<letter>\n"` and run-on responses, and the assertions that passed. Add no interpretation beyond one-line descriptions, because Claude writes the findings.
- `tests/test_analyze.py`. It must cover:
  - bootstrap determinism (same seed, same CIs);
  - per-sample MAE for one cell equal to `score.py`'s `paired_mae` on the corresponding parsed CSVs;
  - `shuffled_mae` against a brute-force permutation average on a small example;
  - `answer_eot == answer` on Llama;
  - the placebo prompt identity;
  - the A3 count reproduction.
- The full test suite must pass. Record the runtime of `analyze.py`.
- A dated Codex log entry appended to `PROGRESS.md` under a new "Phase 7: Analysis" heading.

## Reply with

Test counts, a short table of the headline `M − D`, `R − M` and `R − D` (per-sample paired MAE difference with 95% CI, parsers `answer` and `answer_eot`, both configs), the coverage per arm, the placebo result, the cache-agreement diagnostic, and any spec conflicts or surprises. If an assertion fails, stop and report it rather than relaxing it.
