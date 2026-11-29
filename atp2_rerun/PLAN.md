# Plan: ATP2 re-run with correctly matched personas

## Goal

Measure whether a correctly matched persona changes ATP2 individual-level error relative to demo-only prompting on the paper's three open models. The run should reproduce the paper's prompting and output format as closely as an API allows, with the demo-only arm re-run on the same stack so the persona effect is not mixed with stack differences (TODO sub-items 1–4).

## Roles

- **Claude (planner):** design, specs, provider verification, briefs, review of Codex output, acceptance decisions.
- **Codex (executor, via the codex plugin):** implements and runs the offline preparation tasks in `codex_briefs/`, then reports back. Codex makes no paid API calls.
- **User:** funds the provider account, supplies the API key, and launches the pilot and the full run ([HANDOFF.md](HANDOFF.md)).

## Design

| Factor | Levels |
| --- | --- |
| Model / decoding config | `qwen` (sampled), `llama` (sampled), `mistral_greedy` and `mistral_t07` (co-primary: the 2025 transformers code path is greedy, while the 5.5.3 lock and the paper text give T=0.7; see FIDELITY §5) |
| Condition | `demo`, `persona_matched`, `persona_released` |
| Respondents | all 642 ATP2 rows (scoring filters to substantive human answers later, n≈576) |
| Samples | K=5 for sampled configs, K=2 for greedy |

Request count: (3 sampled configs × 5 + 1 greedy × 2) × 3 conditions × 642 = **32,742**. Prices: see [PROVIDERS.md](PROVIDERS.md). Exact token-based cost comes from Task 04.

Primary contrasts (computed after the run, not part of preparation):

1. `persona_matched − demo` MAE per model: the corrected persona effect.
2. `persona_released − persona_matched`: the effect of the alignment bug.
3. `persona_released`/`demo` on the new stack versus the paper cache: stack drift.

Every contrast is reported with answer coverage, because ATP2 Mistral's paper result hinged on coverage. Spread comes from the K samples, and paired bootstrap CIs follow TODO item 4.

## Phases

| # | Phase | Owner | Output | Done when |
| --- | --- | --- | --- | --- |
| 0 | Provider verification | Claude | PROVIDERS.md | All three models confirmed reachable via one API ✅ |
| 1 | Fidelity spec | Claude | FIDELITY.md | Prompt, persona, decoding and parser rules written ✅ |
| 2 | Provenance and code-path checks | Codex, Task 01 | `checks/provenance_report.md` | All FIDELITY [VERIFY] items resolved |
| 3 | Prompt and request build | Codex, Task 02 | `requests/*.jsonl`, `requests/manifest.json` | Byte-level checks pass |
| 4 | Parser, runner, pilot, cost | Codex, Task 03 + 04 | `scripts/`, `checks/cost_estimate.md` | Dry run passes offline, unit tests pass |
| 5 | Claude review | Claude | PROGRESS.md sign-off | Spot checks pass |
| 6 | **Pay and run** | User | `raw/`, `parsed/` | Done for qwen and llama (2026-11-26); Mistral blocked at the provider |
| 7 | Analysis | Codex (Task 06), Claude review | `analysis/`, [FINDINGS.md](FINDINGS.md) | Done for qwen and llama ✅ |

## Decisions (with rationale)

- **Provider: Featherless Pay-As-You-Go.** It is the only serverless API found serving all three models. One stack for all models keeps comparisons clean. Estimated cost is $4.79 expected and $5.60 pessimistic (`checks/cost_estimate.md`). The recommended top-up is $10, with an $8 runner cap. Its FP8 serving is a documented deviation, and HF Inference Endpoints (bf16) is the fallback for a precision check.
- **Raw `/v1/completions` with locally rendered prompts.** This controls the chat template, the Llama date string and BOS handling exactly, instead of trusting provider-side templating. Chat completions is the fallback.
- **Explicit decoding parameters per model,** taken from the original HF code path (generation_config plus transformers defaults), not the paper's one-line summary. This is the source of the Mistral greedy finding.
- **Keep the `persona_released` arm.** It costs about a third more, and without it a changed result cannot be attributed to the fix rather than the new stack.
- **Store raw text and parse later with three parsers,** because the release's parser is missing.
- **Budget guardrail.** The runner stops when cumulative `usage.cost` exceeds a cap (default $8) and is resumable.
