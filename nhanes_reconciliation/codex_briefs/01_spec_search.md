# Brief 01 — Specification search and provenance of Table 5

Read `00_common.md` and `../PLAN.md` first.

## Goal

Determine whether any single, plausible computation on the released caches reproduces the paper's Table 5 (NHANES individual MAE, kcal): **Demo-only 1257.2, Persona-guided 1417.5, Domain-FT 815.0, SubPOP-FT 920.1**. If none does, establish whether Table 5 comes from an earlier version or run.

Reference values from the ACL paper (local PDF `<workspace>/2026.acl-long.498.pdf`, Table 8, unrectified "LLM-only" NHANES bias %, θ = 1,755.13):
GPT persona 16.85, GPT demo 18.12; Llama persona 186.06, FT 9.15, demo 213.84, SubPOP 165.58; Mistral persona 90.14, FT 2.75, demo 108.34, SubPOP 359.66; Qwen persona 35.10, FT 9.14, demo 11.90, SubPOP 17.75. Table 2 row "Synthesize only" NHANES: FT 7.03, SubPOP 180.78, Demo 88.10, Persona 82.08. Table 1 dataset mean 1,766 kcal.

## Tasks

1. **`scripts/nhanes_common.py`** — loaders: human Day-2 totals (both conventions: upstream `groupby().sum()` with blank → 0, and blank dropped); cached predictions per (model, method) as respondent totals, with optional row-level transforms (see 3d). Unit tests that the upstream-convention MAE/means reproduce PLAN §1 and that bias reproduces the Table 8 cells listed as matching in PLAN §1 (±0.05 pp).

2. **Cache fingerprint (`checks/01_fingerprint.csv`)** — for each of the 14 (model, method) cells: n rows, n respondents, n respondents with predictions, prediction mean, bias vs θ under both human conventions, Table 8 value, Δ. Also: exact-duplicate rows, duplicated `(id, food_idx, matched_desc)` keys, respondents with repeated `food_idx` blocks, non-positive / NaN energies, max respondent total. Explain the Mistral `subpop.csv` row count (~506k vs ~140k elsewhere). For the 4 mismatching cells, test whether a simple transform (dropping duplicates, dropping respondents, a different respondent set) brings bias to the Table 8 value — that tells us whether the cache was regenerated or the computation differs.

3. **Specification search (`scripts/spec_search.py` → `checks/01_results.json`, `checks/01_spec_search.md`)** — a full factorial over:
   a. *Model aggregation*: each single model; every subset of models; macro-mean of per-model MAEs; pooled over all model–respondent pairs; median across models. (FT/SubPOP have only Llama/Mistral/Qwen.)
   b. *Human target*: blank → 0 (upstream); blank dropped; also drop true zeros; Day-1 total or mean of Day 1 and Day 2 if Day-1 totals can be obtained from `human_train.csv` or `baseline/prev_day.csv` (check what those files are first).
   c. *Respondent sample*: per-cell inner join (upstream); missing prediction scored as 0 kcal (left join); intersection across the methods within a model; intersection across all cells.
   d. *Prediction summation*: sum all rows (upstream); drop exact duplicate rows; keep first component per `(id, food_idx)`; drop non-positive rows.
   e. *Outlier rule* on predicted totals or on absolute errors: none; drop or cap at 3,000/4,000/5,000/6,000/8,000/10,000 kcal; winsorize/trim top 1/2.5/5/10%; drop |z| > 3; IQR (1.5×) rule; drop pred > 2× or 3× human.
   f. *Statistic*: MAE; also median AE and RMSE for completeness (Table 5 says MAE, so non-MAE matches are weak).
   For each spec output the four values and the residuals against Table 5. Report: total number of specs; specs that reproduce **all four** within 1 kcal, within 10 kcal, and within 5%; best spec by max-abs-relative residual; specs that reproduce just Demo and Persona (and whether they also reverse the ranking to persona > demo). Then separately answer: *which conventions are required for persona > demo on the macro-average?* (e.g. does any outlier rule alone flip it, and at what threshold?) — show a small curve of macro-avg demo and persona MAE vs. cap threshold.

4. **Version provenance (`checks/01_provenance.md`)** — the paper is arXiv 2510.11408. Fetch the abstract page to list versions, download every version's PDF into `external/arxiv_<v>/`, extract text with pypdf (`python -I`), and for each version record: whether the individual-MAE table exists and its values, which methods/models it lists, the per-model table (if any) NHANES values, the Table 2 NHANES numbers, models used, the NHANES dataset mean/θ, and any wording about how MAE was computed or about outliers. Also check the ACL Anthology page for the 2026.acl-long.498 entry for errata/versions. Conclude whether Table 5's values are carried over unchanged from a version whose other numbers differ from the ACL version's Tables 2/8 (i.e. stale).

5. Tests in `tests/test_01_*.py` for loaders and for at least one hand-computed spec on a tiny synthetic frame.

## Report

`checks/01_spec_search.md` should open with a 5-line answer: does any convention reproduce Table 5; which hypotheses (H1–H5 in PLAN) are ruled out, supported, or untestable; the evidence for each.
