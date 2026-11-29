# NHANES Table 5 reconciliation: findings

2026-11-29. Claude (planning, verification, review) with Codex (implementation, briefs 01–03). The evidence is in `checks/`, and every number below was re-derived or spot-checked by Claude.

## Answer

**Table 5 cannot be reconciled with the released predictions, and it is not consistent with the paper's own Table 8.** It is a table carried over from the first preprint, and no evaluation in the release produces it. The audit's direction (persona < demo on the macro average) is what the released caches give under every reasonable convention. The energy-mapping defects are real, but they are second-order. They don't explain Table 5, and they don't explain Llama's +3,300 kcal bias.

| Method | Released caches (macro MAE) | Mapping-corrected (FNDDS 2021–23 exact) | Lower bound implied by Table 8 | Paper Table 5 |
| --- | ---: | ---: | ---: | ---: |
| Demo-only | 1,847.9 | 1,794.0 | 1,547 | **1,257.2** |
| Persona-guided | 1,734.4 | 1,739.3 | 1,440 | **1,417.5** |
| Domain-FT | 804.9 | 797.1 | 123 | 815.0 |
| SubPOP-FT | 3,539.0 | 3,376.4 | 3,215 | **920.1** |

## Evidence

1. **The caches are the paper's predictions.** With θ = the mean of y over each cell's matched pairs (as `evaluate.py` computes it), the released caches reproduce all 14 NHANES unrectified Table 8 biases to ≤ 0.055 pp, and the saved `results.json` reproduces every printed value. ([01_fingerprint.csv](checks/01_fingerprint.csv))
2. **Table 5 contradicts Table 8 arithmetically.** On a fixed set of pairs, MAE ≥ |mean signed error|. The equal-weight mean of the Table 8 biases implies macro MAE ≥ 1,547 (demo) and ≥ 3,215 (SubPOP), but Table 5 prints 1,257.2 and 920.1. This holds for the arXiv Table 8 values too (demo bias mean 88.02%). Mistral SubPOP alone (bias 359%) forces a three-model SubPOP MAE above 2,100 kcal. The only way out is a different model set or different predictions. ([01_spec_search.md §Interpretation](checks/01_spec_search.md))
3. **No convention reproduces it.** A full factorial of 758,016 specifications found no MAE specification within ±5% of all four cells; the closest is off by 15.8%. The factors were model subset and reducer (macro, pooled, median, n-weighted), human target (blank → 0 or dropped, Day 1, two-day mean), respondent sample (inner, left-zero, intersections), row summation (duplicates, first component, positive rows), 47 outlier rules, and MAE, median AE and RMSE. Outlier rules alone never put persona above demo. Only `first_component` summation does (+3.6 kcal), which keeps the first grounded component of each food and discards the rest. It still misses Table 5 by about 25% on SubPOP and isn't plausible as the paper's method. ([01_spec_search.md](checks/01_spec_search.md))
4. **Table 5 is a carry-over.** Table 5 is digit-identical in arXiv v1 (13 Oct 2025), v2 (18 Oct 2025) and ACL 2026. Table 8 was recomputed between arXiv and ACL: the unrectified values moved slightly, and the rectified values moved substantially (e.g. GPT persona Rec-λopt 0.48 → 3.68). Table 5 was not recomputed. No erratum is listed. No version states the model aggregation, sample or filtering behind Table 5. ([01_provenance.md](checks/01_provenance.md))
5. **The energy mapping has a join defect, but it isn't the driver.**
   - *Mechanism.* `simulate.py` records the grounder's free-text `comp.match` as `matched_desc`, then takes nutrients from a *separate* top-1 embedding search on that string. The pipeline's FNDDS release is most likely **2021–2023**, not the 2015–16 release that matches the survey. It has the highest exact-name coverage (93% of energy), and 80% of comparable names match within rounding, against 68% for 2019–20. ([03_reference_coverage.md](checks/03_reference_coverage.md))
   - *Defects.* 257 descriptions are mis-mapped, covering 9.6% of rows and 8.9% of predicted kcal. Examples: `Apple, raw` 160 kcal/100 g, which is exactly `Avocado, raw` (FNDDS: 61). `Coffee, brewed` 23 (FNDDS: 1). `Tea, iced, instant, black, unsweetened` 401 (FNDDS: 1, the dry-powder density), which creates the FT outlier days such as 11,647 → 924 kcal. `Milk, human` gets 0 kcal.
   - *Effect.* Correcting densities removes a net 3.1% of predicted energy. The macro persona − demo MAE gap moves from −109 [−139, −81] to −52 [−83, −21] kcal. Per-model directions are unchanged: GPT +67 and Qwen +213 (persona worse), Llama −393 and Mistral −95 (persona better). The fuzzy-match sensitivity (82.5% precision on a 40-name hand check) changes nothing material. ([02_energy_audit.md](checks/02_energy_audit.md))
6. **What drives Llama's +3,300 kcal.** After correction, Llama's prompting predictions still average 1.67–1.69 kcal/g against 0.68 kcal/g in human recalls. Portions per item are human-like (137–141 g vs 138 g), and there are about 20% more items. So the excess comes from the energy-dense mix of foods it generates (and the low share of beverage and water mass), not from summation or lookup errors. The mapping correction removes only 78 kcal/day of Llama demo's excess. Mistral SubPOP is different: it averages 72 grounded components a day against 18.6 for humans, and has repeated-line artefacts (one respondent has 80 `Lard` rows, 72,160 kcal). Removing repeated lines takes 2,435 kcal/day off that cell. ([02_energy_audit.md §Decomposition](checks/02_energy_audit.md))

## Implications for the project

- The audit's NHANES MAEs and direction stand. In the brief, cite Table 5 as **not reproducible from the release and inconsistent with the paper's Table 8**, and use the lower-bound argument. It is assumption-light and easy to check.
- Add a caveat to the NHANES reassignment result. About 9% of predicted energy comes from mis-mapped foods, and correcting it halves the macro persona advantage (−109 → −52 kcal) but leaves the per-model signs unchanged. The reassignment decomposition was run on uncorrected caches.
- Both Table 5 and the ATP2 persona bug are signs that tables or inputs weren't regenerated together. That can go in the note to the authors. The mapping defect (second-stage search with no exact-name lookup, and a 2021–23 database for a 2015–16 survey) is worth reporting as well.

## Limits

- `synrec/retrieval.py`, `data/fndds/items.json` and the embeddings are not released, so the FNDDS release attribution and the "second search" mechanism are inferred from the code path and the cached densities.
- 6.7% of predicted energy belongs to free-text names with no exact FNDDS match and keeps its cache density.
- The decomposition is accounting, not causal: the density term mixes food choice with any residual mapping error.
- What Table 5 actually computed is unknown. It may be an earlier cache, a model subset, or a different pipeline. The authors are the only source that can settle it.

## Reproduce

From `NHANES Reconciliation/` (bash: `unset VIRTUAL_ENV`, `PYTHONUTF8=1`):

```
.venv/Scripts/python scripts/nhanes_fingerprint.py
.venv/Scripts/python scripts/spec_search.py
.venv/Scripts/python -I scripts/energy_audit.py
.venv/Scripts/python -m pytest -q tests      # 15 passed
```

External downloads (arXiv v1/v2, ACL PDF, FNDDS 2013–2023, CDC DR2IFF_I) are in `external/`, with checksums in `checks/0*_log.md`.
