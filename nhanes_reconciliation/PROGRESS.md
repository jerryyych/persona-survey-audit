# Progress

## Checklist

- [x] Verify the discrepancy exists with the upstream evaluator logic (Claude, 2026-11-29)
- [x] Establish constraints: Table 8/Table 2 fingerprint, θ conventions, mapping join defect (Claude, 2026-11-29)
- [x] Workspace, venv (`.venv`, Python 3.12, `requirements.txt`), PLAN, briefs (Claude, 2026-11-29)
- [x] Brief 01 — specification search + version provenance (Codex; reviewed and spot-checked by Claude 2026-11-29)
- [x] Brief 02 — energy-mapping audit (Codex; reviewed by Claude — coverage gap sent to fix round)
- [x] Claude review of 01, 02 and 03 (independent spot checks)
- [x] Fix round: brief 03 — FNDDS release coverage (Codex; reviewed by Claude 2026-11-29)
- [x] FINDINGS.md synthesis; TODO.md and STATUS.md updated (Claude, 2026-11-29)

## Log

- 2026-11-29 (Claude): Confirmed Table 5 mismatch. Macro-average MAE from caches: demo 1,847.9, persona 1,734.4, FT 804.9, SubPOP 3,539.0 vs paper 1,257.2 / 1,417.5 / 815.0 / 920.1. Caches reproduce Table 8 unrectified bias for 11 of 15 cells, so the predictions are largely the paper's. Found the second-stage nutrient-search defect (`Apple, raw` gets avocado nutrients). Wrote PLAN.md and briefs 00–02; dispatched 01 and 02 to Codex in parallel.
- 2026-11-29 (Codex, brief 01): 758,016-spec factorial search (model aggregation × target × sample × summation × outlier × statistic). No MAE spec matches all four Table 5 cells even within ±5%; closest misses by 15.8%. Table 5 is digit-identical in arXiv v1 (2025-10-13), v2 and ACL, while Table 8 was recomputed for ACL. Lower bound: MAE ≥ |mean signed error| on the same pairs, so the paper's own Table 8 biases imply macro MAE ≥ 1,547 (demo), 1,440 (persona), 3,215 (SubPOP), which contradicts Table 5's 1,257.2 and 920.1. Only `first_component` summation flips persona > demo (+3.6 kcal), and outlier rules alone never do. Corrected PLAN §1: all 14 Table 8 cells reproduce once θ is computed on matched pairs.
- 2026-11-29 (Claude review of 01): Independently re-checked the arXiv v1/v2 Table 5 text, the lower bounds (1,547.5 / 1,440.0), and the first-component MAEs (1,276.9 / 1,280.6). All match. Accepted.
- 2026-11-29 (Codex, brief 02): Downloaded FNDDS 2015–16 (FDC) and CDC DR2IFF_I. Exact-name density replacement changes macro MAE to demo 1,783, persona 1,739, FT 797 and SubPOP 3,355. None of these approach Table 5. The macro persona − demo gap moves from −109 [−139, −81] to −42 [−73, −11]. Per-model signs are unchanged: GPT and Qwen persona worse, Llama and Mistral persona better. Llama's excess comes from energy density (about 1.7 kcal/g vs 0.68 human) and more items, not portions. Mistral SubPOP has repeated-line artefacts (for example, 80 `Lard` rows for one respondent), and removing repeats takes off 2,435 kcal/day. Notable mismatches: Apple, raw → avocado profile; Coffee, brewed 23 vs 1; Tea, iced, instant 401 vs 1, which drives the FT extremes. 12 tests pass.
- 2026-11-29 (Claude review of 02): Accepted the method and the human-side checks. Exact-match coverage is only 2,454/10,267 names (≈66% of energy), and the unmatched names look like a later FNDDS release plus grounder free text. Sent this to brief 03 to identify the release the pipeline used, raise coverage and add a fuzzy-match sensitivity, and to check whether the H6 conclusions survive.
- 2026-11-29 (Codex, brief 03): Tested every FDC FNDDS release. 2021–2023 is the most likely pipeline source, with 93.2% of energy exact-matched and 80% of comparable names within rounding (68% for 2019–20). Uncorrected energy fell from 34.4% to 6.7%. Corrected macro MAE is demo 1,794.0, persona 1,739.3, FT 797.1 and SubPOP 3,376.4. Macro gap −52.1 [−83.2, −21.2]. Per-model signs unchanged. Llama is still at 1.69/1.67 kcal/g. Fuzzy sensitivity (82.5% precision on 40 hand-checked names) has a negligible effect. 15 tests pass.
- 2026-11-29 (Claude review of 03 + close-out): Re-ran tests (15 pass). Checked the FNDDS 2021–23 JSON: Apple, raw 61, Avocado, raw 160 (= the cache's apple value), Coffee, brewed 1, instant iced tea 1. Accepted. Wrote FINDINGS.md and updated TODO.md and STATUS.md.
