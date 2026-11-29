# NHANES Table 5 reconciliation and nutrient-lookup audit

The paper's Table 5 reports macro-averaged NHANES MAE of 1,257.2 kcal (demo-only) and 1,417.5 kcal (persona-guided), so persona is worse. The released caches give the opposite order: 1,847.9 and 1,734.4 kcal. This folder tests whether any scoring convention reconciles the two. It also audits how the pipeline converts predicted foods into energy.

**Results: [FINDINGS.md](FINDINGS.md).**

## Results

- **Table 5 cannot be reproduced and contradicts the paper's Table 8.** The released caches reproduce all 14 NHANES bias cells of Table 8, so they hold the paper's predictions. Since MAE ≥ |mean signed error| on the same pairs, Table 8 implies macro MAE ≥ 1,547 kcal for demo-only and ≥ 3,215 kcal for SubPOP-FT, but Table 5 prints 1,257.2 and 920.1. A factorial search over 758,016 conventions (model subset, aggregation, target, sample, summation, 47 outlier rules, statistic) found none within 5% of all four cells. Table 5 is digit-identical in arXiv v1, v2 and the ACL version, while Table 8 was recomputed.
- **The nutrient lookup mis-maps foods.** Energy comes from a second embedding search on each matched name, apparently over FNDDS 2021–2023. In total, 257 descriptions (8.9% of predicted kcal) get the wrong density. For example, `Apple, raw` gets avocado's 160 kcal/100 g. Correcting them narrows the macro persona − demo gap from −109 [−139, −81] to −52 [−83, −21] kcal. Per-model signs are unchanged: persona is worse for GPT-4o-mini and Qwen and better for Llama and Mistral.
- **Llama's +3,300 kcal bias comes from food choice, not summation.** Its predicted foods average about 1.7 kcal/g against 0.68 kcal/g in human recalls, with human-like portions.

| Method | Released caches | Mapping-corrected | Lower bound from Table 8 | Paper Table 5 |
| --- | ---: | ---: | ---: | ---: |
| Demo-only | 1,847.9 | 1,794.0 | 1,547 | 1,257.2 |
| Persona-guided | 1,734.4 | 1,739.3 | 1,440 | 1,417.5 |
| Domain-FT | 804.9 | 797.1 | 123 | 815.0 |
| SubPOP-FT | 3,539.0 | 3,376.4 | 3,215 | 920.1 |

All values are macro MAE in kcal over the models the paper reports for each method, on all 7,027 Day 2 respondents.

## Contents

| Path | What it holds |
| --- | --- |
| [FINDINGS.md](FINDINGS.md) | Answer, evidence, implications and limits |
| `checks/01_*` | Table 8 fingerprint, the 758,016-specification search, and the paper version history |
| `checks/02_*` | Energy-mapping audit, density table, extreme days, and the decomposition of Llama's bias |
| `checks/03_*` | Which FNDDS release the pipeline used, plus a fuzzy-match sensitivity check with 40 hand-labelled names |
| `checks/0*_log.md` | Commands run, download checksums |
| `scripts/`, `tests/` | Analysis code and 15 tests |
| [PLAN.md](PLAN.md), [PROGRESS.md](PROGRESS.md), `codex_briefs/` | Process record: hypotheses, task log, and the task specifications given to the coding assistant |

## Reproduce

Commands run from this folder, with the upstream checkout at `../survey-simulations` (see the [top-level README](../README.md)). Use Python 3.12. On bash, `export PYTHONUTF8=1` first.

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt    # .venv/bin/python on Linux/macOS
.venv/Scripts/python scripts/fetch_external.py             # USDA FNDDS + CDC DR2IFF_I, SHA-256 verified (~90 MB)
.venv/Scripts/python scripts/nhanes_fingerprint.py         # checks/01_fingerprint.csv
.venv/Scripts/python scripts/spec_search.py                # checks/01_spec_search.md, 01_results.json
.venv/Scripts/python -I scripts/energy_audit.py            # checks/02_*, 03_*
.venv/Scripts/python -m pytest -q tests
```

The third-party files are public: USDA FoodData Central survey foods (FNDDS) and the CDC NHANES 2015–2016 Day 2 individual-foods file. They are downloaded into `external/` and are not committed. `fetch_external.py --papers` also fetches the arXiv v1/v2 and ACL PDFs used for the version comparison. `checks/01_results.json` (141 MB) is also not committed, and `spec_search.py` regenerates it.
