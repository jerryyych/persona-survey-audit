# Findings: ATP2 re-run with correctly matched personas (Qwen, Llama)

Claude, 2026-11-26. Numbers come from [analysis/ANALYSIS_REPORT.md](analysis/ANALYSIS_REPORT.md) and [analysis/results.json](analysis/results.json) (Codex Task 06). Claude reproduced the headline contrasts, coverage and cache agreement independently, and the baselines match the existing audit's values to all printed digits. Brackets are 95% paired respondent-bootstrap CIs (B = 10,000). MAE is in ATP2 scale points (A–D → 4–1), unweighted, over the 576 respondents with a substantive human answer. The headline parser is the pre-registered `answer`. Conclusions are unchanged under `answer_eot`, `answer_strict` and `answer_paper_compat` unless a section says otherwise.

**Scope.** This is a direct re-run of two of the paper's three open models, Qwen2.5-7B-Instruct and Llama-3.1-8B-Instruct, on Featherless (FP8, vLLM-like). Mistral-7B-Instruct-v0.3 was not run (see [Open items](#open-items)). No closed model was added, so nothing here is a substitute for GPT-4o-mini.

Arms: **D** = demo only, **M** = persona matched by respondent ID, **R** = released (misaligned) persona. All three ran on the new stack with 5 samples per respondent. **P_D** and **P_R** are the paper's cached single draws.

## Summary

1. **Fixing the persona alignment does not change individual-level error.** The matched persona is no better than demo-only: M − D = −0.002 [−0.028, +0.023] for Qwen and −0.008 [−0.040, +0.024] for Llama. The bug itself costs little. R − M = +0.020 [−0.009, +0.049] for Qwen and +0.007 [−0.027, +0.042] for Llama, so on these models it raises MAE by at most about 0.05 points. The paper's ATP2 conclusion, that the persona does not beat demo-only on these models, survives the fix.
2. **The matched persona does carry respondent-specific information, but a less accurate prediction distribution cancels it out.** Against a shuffle of its own predictions within party, M's observed MAE is lower by −0.023 [−0.045, −0.003] for Qwen and −0.044 [−0.063, −0.024] for Llama. M's matching gain is larger than R's by −0.028 [−0.054, −0.003] for Qwen and −0.027 [−0.051, −0.001] for Llama. Correct matching therefore puts usable individual signal into the predictions. It also moves the predictions away from the human mode ("Poor"), which costs about as much MAE as the signal gains.
3. **Both models do far worse than a trivial baseline that uses one field of the structured profile.** A cross-fitted party-group median scores 0.39 MAE on all 576 eligible respondents. Every arm of both models scores 0.58–0.66. Qwen answers "Poor" for 87–96% of respondents in every arm. That ties it with the population median, which also predicts "Poor" for everyone (0.582). Party is already in the prompt, so neither model uses the strongest predictor it is given.
4. **The new stack reproduces the paper's cached runs.** For both models and both comparable arms, the paper's single draw agrees with the new samples about as often as new samples agree with each other. The gap is within about 1.5 points (Llama D +0.7 [−1.3, +2.7] points, Qwen D +0.0 [−1.0, +1.0]). FP8 serving, the seeds and the template revision did not change behaviour detectably. The one visible drift is that Llama gives more "Not sure" answers (E).
5. **The persona-versus-demo verdict depends on how non-answers are scored, mainly for Llama.** The persona prompts make Llama abstain more often: E-share is 14.5% (M) and 16.4% (R) versus 6.3% (D). Charging non-answers the maximum loss gives Llama M − D = +0.189 [+0.137, +0.240], a clear persona penalty. For Qwen the same rule gives −0.099 [−0.148, −0.051], because the demo arm produces the F/E answers there. Median imputation gives about 0 for both models.
6. **Single-draw MAE comparisons are noisy for Llama.** Per-sample Llama M − D ranges from −0.054 to +0.019 across the 5 samples. The SD of a single sample's arm MAE is about 0.02, the same order as the paper's ATP2 differences. Only 7–13% of respondents get the same Llama answer in all 5 samples, against 86–96% for Qwen. The paper's single-draw Llama P_R − P_D = +0.040 [−0.020, +0.100] is within this sampling noise.

## Detail

### Headline contrasts (per-sample paired MAE, averaged over 5 samples)

| Model | Contrast | Paired n | MAE X | MAE Y | Δ [95% CI] |
| --- | --- | ---: | ---: | ---: | --- |
| Qwen | M − D (corrected persona effect) | 535–540 | 0.585 | 0.587 | −0.002 [−0.028, +0.023] |
| Qwen | R − M (alignment-bug effect) | 553–559 | 0.595 | 0.575 | +0.020 [−0.009, +0.049] |
| Qwen | R − D (new stack) | 530–536 | 0.599 | 0.580 | +0.018 [−0.002, +0.039] |
| Qwen | P_R − P_D (paper cache) | 552 | 0.601 | 0.589 | +0.013 [−0.007, +0.034] |
| Llama | M − D | 457–477 | 0.649 | 0.657 | −0.008 [−0.040, +0.024] |
| Llama | R − M | 398–417 | 0.649 | 0.642 | +0.007 [−0.027, +0.042] |
| Llama | R − D | 440–457 | 0.664 | 0.661 | +0.003 [−0.028, +0.034] |
| Llama | P_R − P_D | 499 | 0.681 | 0.641 | +0.040 [−0.020, +0.100] |

Qwen R − D excludes zero under `answer_eot` and `answer_strict`: +0.021 [+0.001, +0.041]. That is a small persona penalty that only the misaligned persona shows. The respondent-mean estimand (each respondent's error averaged over samples) gives the same picture: M − D = −0.000 (Qwen) and −0.011 (Llama), with all CIs including zero.

### Matching versus distribution (exact reassignment)

"Contribution" is observed MAE minus the exact expected MAE after shuffling the arm's predictions, either globally or within party groups. A negative value means the predictions are better matched to the right respondents than chance.

| Model | Arm | Observed | Party-shuffled | Party contribution [95% CI] |
| --- | --- | ---: | ---: | --- |
| Qwen | D | 0.586 | 0.587 | −0.001 [−0.006, +0.003] |
| Qwen | M | 0.583 | 0.606 | −0.023 [−0.045, −0.003] |
| Qwen | R | 0.596 | 0.591 | +0.005 [−0.013, +0.022] |
| Llama | D | 0.647 | 0.666 | −0.018 [−0.035, −0.002] |
| Llama | M | 0.631 | 0.674 | −0.044 [−0.063, −0.024] |
| Llama | R | 0.645 | 0.662 | −0.017 [−0.036, +0.001] |

The released persona carries no matching signal beyond party (Qwen) or demographics (Llama, where R ≈ D). That fits a persona taken from a different respondent. The matched persona does carry signal, but its predictions are more spread out: Qwen's "Only fair" share rises from 0.3% (D) to 12% (M). Because MAE is minimised by the median, a more spread-out set of predictions is penalised unless it is matched well. The shuffle MAE rises by about 0.02 for Qwen, which cancels the matching gain. The A–D distribution of M is in fact the closest to the human one for Qwen (TV 0.27 versus 0.39 for D). **MAE rewards collapsing onto the mode**, which makes it a poor sole metric for the persona question. These contrasts were not the pre-registered headline, and several CIs only just exclude zero. Treat them as strong leads, not settled results.

### Baselines (cross-fitted, five folds, same rule as the audit)

| Scope | Population median | Party-group median | Best model arm |
| --- | ---: | ---: | ---: |
| All 576 eligible | 0.582 | **0.391** | — |
| Qwen M − D paired set | 0.588 | 0.380 | 0.585 (M) |
| Llama M − D paired set | 0.626 | 0.411 | 0.649 (M) |

### Coverage (A–D share of 2,880 eligible respondent-samples)

| Model | D | M | R | P_D | P_R |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen (`answer`) | 94.5% | 98.5% | 98.0% | 95.8% | 100% |
| Qwen (`answer_eot`) | 97.1% | 99.8% | 100% | 95.8% | 100% |
| Llama | 93.9% | 85.2% | 82.2% | 97.1% | 88.7% |

### Population mean (the quantity rectification targets)

Every arm underestimates the mean rating among respondents with a substantive prediction. The human mean is about 1.58 on the 1–4 scale. The matched persona has the smallest bias in both models:

| Model | D | M | R |
| --- | ---: | ---: | ---: |
| Qwen | −0.58 | −0.46 | −0.50 |
| Llama | −0.22 | −0.17 | −0.20 |

Whether M also improves PPI/DSL rectified estimates is untested (TODO, rectification item).

### Alignment-bug mechanism

R − M does not grow where the released persona contradicts the respondent's profile:

| Group | Qwen R − M | Llama R − M |
| --- | --- | --- |
| Gender conflict (released persona) | +0.004 [−0.041, +0.049] | +0.005 [−0.045, +0.055] |
| No gender conflict | +0.031 [−0.005, +0.067] | +0.007 [−0.043, +0.056] |
| Age conflict | +0.009 [−0.024, +0.042] | +0.029 [−0.013, +0.072] |

Placebo: for the 30 respondents whose released and matched prompts are byte-identical (22 eligible), R − M is −0.036 [−0.126, +0.029] for Qwen and −0.083 [−0.210, +0.037] for Llama. Both CIs include zero, as they should.

### Stack drift and fidelity notes

- **Agreement.** Cache agreement equals within-run agreement for Llama D and R and for Qwen D. Qwen R agreement is 1.5 points lower [−2.7, −0.4] under `answer`, and Qwen is about 1 point lower in both arms under `answer_eot`. Both gaps are small next to the scale of the contrasts above.
- **MAE.** On each arm's own scorable set, new versus paper MAE is 0.586 vs 0.589 for Qwen D, 0.596 vs 0.597 for Qwen R, 0.647 vs 0.626 for Llama D, and 0.645 vs 0.675 for Llama R.
- **Deviation 8, Qwen stopping.** Featherless sometimes does not stop Qwen at `<|im_end|>`. In 187 Qwen responses (1.9%) the letter is followed by a newline, and in 14 it is followed by run-on text, such as `"D\nsystem …"` or `"D\n.Disclaimer …"`. That text is the end-of-turn marker with the special tokens stripped. The paper's HF pipeline stops there, and the MMMU-style rule then misses the bare `"D\n"`. The `answer_eot` sensitivity parser cuts the text at the first newline. It changes Qwen coverage by about 2 points and leaves every contrast's conclusion the same. Llama is clean: every response is one letter in one token.
- **BOS.** The pilot decided BOS from the billed prompt count, recovered from `usage.cost`, because Featherless's `usage.prompt_tokens` disagrees with both its tokenizer and its billing. For Llama, sending the prompt unchanged was billed at exactly the HF target (doubled BOS, 338 tokens), against 337 for strip and 339 for prepend. All 30 main pilot requests also matched. This change to `pilot.py` was made during the run, after the 2026-11-25 sign-off. Claude reviewed it on 2026-11-26 and the logic is sound.
- **Run.** 19,260 requests (2 configs × 3 arms × 642 × 5), billed **$1.81**. Two Qwen requests failed and are scored as missing (`qwen|demo|201801093717|s1` and `qwen|persona_matched|201701722184|s3`).

## What this means for the project

- The ATP2 alignment bug is real, but it does not explain the paper's ATP2 result for Qwen and Llama. With correct matching the persona is still no better than demo-only on MAE. It also stays far behind a party-median baseline.
- The more interesting result is the decomposition. Correct matching adds respondent-specific signal, but the gain does not show up in MAE because the prediction distribution moves off the mode. This is the same mechanism the brief describes for NHANES, and it supports the TODO item that reframes the brief around baselines and distribution effects.
- Repeated sampling matters. Llama's single-draw differences of 0.01–0.05 points, the size the paper reports, are within one-sample noise.

## Open items

- **Mistral-7B-Instruct-v0.3.** Featherless serves this model incorrectly (HANDOFF.md, "Scope change"). Greedy requests return `no_response`, and sampled requests that succeed return garbled text, even though the billed prompt count (349) matches the HF target. On 2026-11-26 the public listing still showed the model as `active`, in a `warm` / `niche` tier. Options: report it to Featherless support and retry, or run `mistral_greedy` and `mistral_t07` on an HF Inference Endpoint (bf16, a few dollars at $0.80–1.80/h; see PROVIDERS.md). On the endpoint, the pilot's BOS check must use `usage.prompt_tokens`, because there is no `usage.cost`. The requests are already built (`requests/mistral_*.jsonl`, 13,482 requests). Mistral matters most for coverage, because its paper-cache persona arm answered only 227 of 576 respondents.
- **The two failed Qwen requests** can be filled by rerunning `.venv/Scripts/python.exe scripts/run_requests.py --configs qwen` (well under $0.01), then `scripts/parse_outputs.py` and `scripts/analyze.py`. The expected effect is nil.
- **Multiplicity.** Many contrasts were examined. Only the three headline contrasts (M − D, R − M, R − D) were pre-specified (PLAN.md), and all three include zero.
