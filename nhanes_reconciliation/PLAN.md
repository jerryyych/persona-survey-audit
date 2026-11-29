# NHANES MAE reconciliation plan

TODO item: *Reconcile the NHANES MAEs with the paper's Table 5 (demo-only 1,257.2 and persona-guided 1,417.5 kcal), which reverses the audit's direction.*

Owner: Claude (strategy, briefs, review). Implementation: Codex (briefs in `codex_briefs/`). Started 2026-11-29.

## 1. Is the problem real? (verified by Claude, 2026-11-29)

Recomputed with the upstream evaluator's exact `load_human`/`prepare` logic (`survey-simulations/datasets/nhanes/evaluate.py`, commit `d092609`):

| Method | GPT-4o-mini | Llama | Mistral | Qwen | Macro-avg | Paper Table 5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Demo-only (`silicon_sampling`) | 786.2 | 3,777.8 | 1,980.1 | 847.4 | **1,847.9** | **1,257.2** |
| Persona-guided (`concept_guided`) | 813.2 | 3,306.1 | 1,741.1 | 1,077.1 | **1,734.4** | **1,417.5** |
| Domain-FT (`ft`) | — | 749.5 | 940.5 | 724.8 | **804.9** | **815.0** |
| SubPOP-FT (`subpop`) | — | 3,064.3 | 6,659.6 | 893.2 | **3,539.0** | **920.1** |

Yes. The released caches give persona < demo on the macro average; the paper gives persona > demo. Magnitudes are off by ~400–600 kcal for prompting and ~2,600 kcal for SubPOP; FT is within 10 kcal.

### Constraints already established

1. **The released caches are (mostly) the paper's predictions.** Table 8's unrectified NHANES bias, `|mean(ŷ) − θ| / θ` with θ = 1,755.13, is reproduced from the caches to ±0.02 pp for GPT persona (16.85), Llama persona (186.06), Llama FT (9.15), Mistral persona/demo/FT/SubPOP (90.14/108.34/2.75/359.66), Qwen persona/demo/FT (35.10/11.90/9.14). Table 2's "Synthesize only" row is the macro-average of those cells. ~~Mismatches: GPT demo, Llama demo, Llama SubPOP, Qwen SubPOP — candidate regenerated caches.~~ **Corrected after brief 01:** these were an artefact of using a fixed θ. The evaluator's `prepare` returns θ = mean(y) over each cell's matched pairs; with that θ all 14 cells reproduce Table 8 to ≤ 0.055 pp, and the saved `results.json` reproduces every printed value. Table 2's unrectified row is the equal-weight mean of Table 8 to within 0.2 pp (not exact).
2. So Table 5 is either (a) a different computation on the same predictions, or (b) a stale table from an earlier run/version that was not updated when Tables 2/8 were.
3. **Dataset mean 1,766 (Table 1)** = Day-2 test mean with the 43 blank totals *dropped*; the evaluator's `groupby().sum()` turns blanks into 0 kcal (θ = 1,755.13, used in Tables 2/8).
4. **The energy mapping has a join defect.** In `simulate.py` the row's `matched_desc` is the grounder's component name (`comp.match`), but its nutrients come from a *second* embedding search on that name (`nutrient_matches[0]`). Densities are deterministic per `matched_desc` but some are wrong: `Apple, raw` = 160 kcal/100 g with 14.7 g fat (avocado's profile; true ≈ 52), `Coffee, brewed` = 23 (true ≈ 1), `Almonds, unroasted` 626 (≈ 579). `synrec/retrieval.py` and `data/fndds/` are not in the release.

## 2. Hypotheses and how each is tested

| ID | Hypothesis | Test | Brief |
| --- | --- | --- | --- |
| H1 | Different aggregation across models (single model, subset, pooled, median, n-weighted) | Enumerate; check joint fit of all four Table 5 cells | 01 |
| H2 | Different respondent sample (blank → 0 vs dropped, intersections across methods/models, missing predictions scored as 0) | Same grid | 01 |
| H3 | Outlier filtering / winsorizing / capping of predictions or errors | Same grid; report the threshold needed, not only whether one exists | 01 |
| H4 | Different prediction summation (dedupe rows, one component per `food_idx`, drop non-positive rows) | Same grid + duplicate audit | 01, 02 |
| H5 | Stale table from an earlier paper version / cache revision | arXiv version history of Table 5 and Tables 2/8; Table 8 fingerprint of each cache | 01 |
| H6 | Energy-mapping errors (wrong densities, gram inflation, item counts) drive the magnitudes, esp. Llama +3,290 kcal | Density audit vs FNDDS 2015–16 (or NHANES-implied densities); decompose signed error into items × grams × density | 02 |

Guardrail against forking paths: a convention only counts as an explanation if **one** rule reproduces **all four** Table 5 cells (to ±1 kcal for an exact match, or states its residuals), and is plausible given the paper text. Report the size of the search.

## 3. Deliverables

- `checks/01_spec_search.md` + `checks/01_results.json` (H1–H5)
- `checks/02_energy_audit.md` + `checks/02_results.json` (H6)
- `FINDINGS.md` (Claude's synthesis after review), then TODO.md / STATUS.md updates.
