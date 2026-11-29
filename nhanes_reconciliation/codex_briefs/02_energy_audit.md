# Brief 02 — Energy-mapping audit (food-level energy summation)

Read `00_common.md` and `../PLAN.md` first (§1 point 4 describes the join defect).

## Goal

Quantify how much of each cell's NHANES error, especially the large positive signed errors (Llama ≈ +3,300–3,750 kcal, Mistral ≈ +1,600–1,900), comes from (i) wrong kcal densities from the nutrient lookup, (ii) gram/portion inflation, (iii) item counts and repeated or duplicated rows, and whether correcting the mapping changes the persona-vs-demo comparison or brings the MAEs toward Table 5 (demo 1257.2, persona 1417.5, FT 815.0, SubPOP 920.1).

## Mechanism (from `survey-simulations/datasets/nhanes/simulate.py`, read it)

Each LLM food line is grounded into components (`comp.match`, FNDDS description + grams). The output row writes `matched_desc = comp.match`, but nutrients come from `searcher.search_many([comp.match])[0]` — a second embedding search — so the nutrient profile can belong to a different FNDDS item than the description recorded. `synrec/retrieval.py` and `data/fndds/` are not released. Grams are rescaled so components sum to the LLM's reported grams.

## Tasks

1. **Density table (`checks/02_density_table.csv`)** — across all 14 cache files, per `matched_desc`: row count, kcal/100 g and each macro per 100 g (min/median/max; confirm determinism), share of total predicted energy by cell. Atwater consistency per item: energy vs 4·protein + 4·carb + 9·fat.

2. **Reference densities.** Obtain FNDDS 2015–2016 nutrient values (public USDA ARS download, e.g. the FNDDS 2015–2016 "Ingredients/Nutrient Values" Excel files; or FoodData Central's FNDDS "Survey Foods" bulk download — find the right public URL; save under `external/fndds/`). Join by exact description (normalise whitespace/case; note `"Orange juice, 100%,  freshly squeezed"` double-space variants). If FNDDS cannot be downloaded, fall back to *NHANES-implied densities*: `human_train.csv`/`human_test.csv` list each respondent-day's FNDDS descriptions with grams (`ingr_descr_eng`) and the day's total `energy`; estimate per-description kcal/g by non-negative least squares on respondent-days, restricted to descriptions with enough support, and validate on held-out days. Use whichever is available; if both, cross-validate them against each other.

3. **Mismatch classification** — flag `matched_desc` whose cache density differs from reference by > 25% and > 20 kcal/100 g; identify, where possible, which FNDDS item the cache nutrients actually belong to (nearest profile match on energy + 5 macros per 100 g) and whether there's a systematic pattern (adjacent food code, alphabetical neighbour, embedding neighbour). Report the share of predicted energy and of rows affected per cell, and the top 30 by energy impact.

4. **Corrected scoring** — keep grams, replace densities with reference densities (unmatched descriptions keep the cache density; report the share), recompute respondent totals, and report per cell: MAE, signed error, pred mean, bias vs θ, n; macro-averages per method; and the persona − demo difference per model and macro, before vs after. Paired respondent bootstrap CI (2,000 reps, seed 0) for each persona − demo MAE difference, before and after correction.

5. **Decomposition of signed error** — per cell, compare to human Day-2 reports: mean number of grounded items and food lines per respondent, mean total grams (human: `ingr_amount_proc`, check its meaning), mean kcal/g. Log decomposition of mean predicted vs human energy into items × grams/item × kcal/g. Which factor drives Llama's +3,300 kcal and Mistral SubPOP's +6,300? Inspect extreme respondents (top 10 predicted totals per cell): show the rows — are these e.g. 2,000 g of oil, repeated blocks, parsing artefacts?

6. Tests in `tests/test_02_*.py` (density computation, NNLS on a synthetic example if used, decomposition identity holds exactly).

## Report

`checks/02_energy_audit.md` opens with a 5-line answer: how big the density defect is, which error component dominates for each model, whether the correction changes any persona-vs-demo ranking, and whether it moves the numbers toward Table 5. Numbers in `checks/02_results.json`.
