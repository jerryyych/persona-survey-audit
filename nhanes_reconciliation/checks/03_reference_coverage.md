# FNDDS reference coverage

**FNDDS 2021-2023 is the most likely source of the pipeline's `items.json`.** It has the most exact names and 3,297 exact names within cache rounding. The runner-up by coverage, 2019-2020, has 2,695 names within rounding. The released checkout omits the upstream lookup archive and retrieval index, so this is an inference.

The audit uses every FNDDS survey-food release listed by FoodData Central, using JSON for 2021–2023 and CSV for earlier releases. The 2019–2020 CSV stores USDA nutrient numbers in its nutrient ID field. The loader translates the numbers using the bundled nutrient dictionary. [USDA FoodData Central downloads](https://fdc.nal.usda.gov/download-datasets/)

Exact matching case-folds and collapses whitespace. Energy shares use signed original cache kcal. A density agrees within rounding when it fits the intersection of the ±0.005 kcal rounding intervals for nonzero-gram rows. A normalized name agrees when all comparable spellings agree. The rounding denominators exclude names with missing USDA energy or no nonzero-gram cache row.

| FNDDS | USDA names | Exact normalized cache names | Exact cache rows | Exact original kcal | Names within rounding | Comparable rows / kcal within rounding |
| --- | --- | --- | --- | --- | --- | --- |
| [2013-2014](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_%202019-04-02.zip) | 8,536 | 1,437/10,267 (14.00%) | 1,062,791 (47.37%) | 127,651,073 (40.17%) | 598/1,427 (41.91%) | 36.44% / 36.82% |
| [2015-2016](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2020-03-31.zip) | 8,690 | 2,434/10,267 (23.71%) | 1,432,746 (63.86%) | 208,439,382 (65.59%) | 1,058/2,423 (43.66%) | 40.75% / 46.58% |
| [2017-2018](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2020-10-30.zip) | 7,083 | 3,195/10,267 (31.12%) | 1,694,166 (75.51%) | 244,909,132 (77.06%) | 1,501/3,185 (47.13%) | 40.30% / 47.76% |
| [2019-2020](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_csv_2022-10-28.zip) | 5,624 | 3,983/10,267 (38.79%) | 1,986,863 (88.55%) | 291,492,396 (91.72%) | 2,695/3,972 (67.85%) | 64.95% / 65.52% |
| [2021-2023](https://fdc.nal.usda.gov/fdc-datasets/FoodData_Central_survey_food_json_2024-10-31.zip) | 5,432 | 4,135/10,267 (40.27%) | 2,041,081 (90.97%) | 296,231,561 (93.21%) | 3,297/4,123 (79.97%) | 79.73% / 78.29% |

The previous audit's 2,454 exact matches for 2015–2016 counted recorded spellings. After case and whitespace normalization there are 2,434.

### Exact reference

Exact density precedence follows descending normalized name coverage, 2021-2023 → 2019-2020 → 2017-2018 → 2015-2016 → 2013-2014. Name class uses the first release containing a name. The density join uses the first exact match with published energy.

| Fallback release | Names receiving fallback density | Rows / original kcal |
| --- | --- | --- |
| 2019-2020 | 7 | 0.35% / 0.00% |
| 2017-2018 | 19 | 0.01% / 0.01% |
| 2015-2016 | 18 | 0.04% / 0.03% |
| 2013-2014 | 26 | 0.09% / 0.08% |

`Milk, human` has no published energy in 2021-2023. The main audit uses the 2019-2020 exact density for its 7,885 rows. USDA omitted nutrients in the later release after deeming the old data unsuitable. This fallback contributes uncertainty to the correction.

| Name class | Normalized names | Rows / original kcal |
| --- | --- | --- |
| Exact in best | 4,135 (40.27%) | 90.97% / 93.21% |
| Exact in another release | 69 (0.67%) | 0.14% / 0.12% |
| Grounder free text | 6,063 (59.05%) | 8.90% / 6.67% |

Grounder free text includes any cache name with no exact match in the five archives, including reordered names and spelling variants.

### Fuzzy sensitivity

Only free-text names are eligible. The audit sorts case-folded word and number tokens, ignores separating punctuation, and uses Python difflib SequenceMatcher at ≥92.00% against 2021-2023 foods with energy. The sensitivity applies each unique highest-scoring match at the cutoff. Tied and below-cutoff names keep their cache density.

A uniform manual review of 40 of the 536 matched names (seed 0) found 33 acceptable matches, **82.50% name-level precision**. Matches had to preserve the food and energy-relevant preparation. A cheese-free taco incorrectly matched a taco with cheese. [Sample and individual judgments](03_fuzzy_review.csv)

| Cell | Best exact rows / kcal | Other exact rows / kcal | Free-text rows / kcal | Fuzzy added rows / kcal | Still uncorrected rows / kcal |
| --- | --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 84.35% / 90.18% | 0.28% / 0.17% | 15.38% / 9.65% | 0.92% / 0.92% | 14.46% / 8.73% |
| gpt4o-mini / Persona-guided | 93.49% / 95.32% | 0.09% / 0.06% | 6.42% / 4.62% | 0.65% / 0.60% | 5.77% / 4.02% |
| llama / Demo-only | 88.18% / 89.83% | 0.43% / 0.26% | 11.39% / 9.92% | 0.76% / 1.00% | 10.63% / 8.92% |
| llama / Persona-guided | 93.37% / 93.99% | 0.15% / 0.12% | 6.48% / 5.89% | 0.72% / 0.82% | 5.76% / 5.07% |
| llama / Domain-FT | 92.61% / 98.50% | 0.00% / 0.00% | 7.39% / 1.50% | 0.10% / 0.16% | 7.30% / 1.34% |
| llama / SubPOP-FT | 90.74% / 93.10% | 0.19% / 0.14% | 9.08% / 6.76% | 0.36% / 0.50% | 8.72% / 6.26% |
| mistral / Demo-only | 91.65% / 95.49% | 0.09% / 0.07% | 8.26% / 4.44% | 0.42% / 0.43% | 7.84% / 4.01% |
| mistral / Persona-guided | 92.89% / 95.50% | 0.12% / 0.08% | 6.98% / 4.42% | 0.63% / 0.64% | 6.35% / 3.78% |
| mistral / Domain-FT | 92.72% / 98.01% | 0.00% / 0.00% | 7.27% / 1.99% | 0.14% / 0.26% | 7.13% / 1.73% |
| mistral / SubPOP-FT | 92.29% / 93.36% | 0.05% / 0.04% | 7.66% / 6.60% | 0.80% / 0.95% | 6.87% / 5.64% |
| qwen / Demo-only | 86.11% / 87.66% | 0.21% / 0.19% | 13.67% / 12.15% | 0.79% / 0.70% | 12.88% / 11.45% |
| qwen / Persona-guided | 88.01% / 90.19% | 0.25% / 0.19% | 11.75% / 9.62% | 1.10% / 1.03% | 10.64% / 8.60% |
| qwen / Domain-FT | 92.26% / 98.30% | 0.00% / 0.00% | 7.74% / 1.70% | 0.15% / 0.35% | 7.59% / 1.35% |
| qwen / SubPOP-FT | 88.57% / 89.99% | 0.31% / 0.32% | 11.12% / 9.70% | 0.75% / 0.72% | 10.36% / 8.97% |

| Reference | Flagged recorded names | Flagged rows / kcal | Uncorrected rows / kcal | Net kcal removed |
| --- | --- | --- | --- | --- |
| 2015–2016 exact | 200 | 9.35% / 8.73% | 36.14% / 34.41% | 3.52% |
| Best exact | 257 | 9.64% / 8.90% | 8.90% / 6.67% | 3.08% |
| Best exact + fuzzy | 327 | 9.68% / 8.96% | 8.29% / 5.94% | 3.08% |

The revised audit gives the scenario mismatch rankings, scores, paired intervals and decomposition. [Energy audit](02_energy_audit.md) · [Description-level classifications](02_density_table.csv)
