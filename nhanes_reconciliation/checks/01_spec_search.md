- **H1 (model aggregation).** 0 common MAE specifications reproduce all four Table 5 cells within ±5% across 247,408 complete MAE specifications.
- **H2 (respondent sample).** Matched Day-2 means bring three of the four PLAN fingerprint discrepancies within ±0.05 pp. The sample grid supplies no joint MAE reconciliation.
- **H3 (outliers).** Outlier handling alone yields no full-model macro ranking reversal. The outlier grid supplies no joint MAE reconciliation.
- **H4 (row summation).** Keeping one component per food index reverses the macro ranking by 3.6 kcal on the upstream sample. The summation grid supplies no joint MAE reconciliation.
- **H5 (provenance).** Both arXiv versions carry the same MAEs as ACL. Table 8 changed for ACL while Table 2 stayed fixed. The original MAE run is unverified.

## Released-cache baseline

MAE is unweighted within each cell. Parentheses give matched respondent counts. Macro n counts model–respondent pairs.

| Method | GPT-4o-mini | Llama | Mistral | Qwen | Macro | ACL Table 5 |
|---|---:|---:|---:|---:|---:|---:|
| Demo-only | 786.2 (6,891) | 3,777.8 (6,994) | 1,980.1 (7,027) | 847.4 (7,027) | 1,847.9 (27,939) | 1,257.2 (n unreported) |
| Persona-guided | 813.2 (7,027) | 3,306.1 (7,027) | 1,741.1 (7,025) | 1,077.1 (7,027) | 1,734.4 (28,106) | 1,417.5 (n unreported) |
| Domain-FT | — | 749.5 (7,027) | 940.5 (7,027) | 724.8 (7,027) | 804.9 (21,081) | 815.0 (n unreported) |
| SubPOP-FT | — | 3,064.3 (6,164) | 6,659.6 (7,027) | 893.2 (7,000) | 3,539.0 (20,191) | 920.1 (n unreported) |

## Factorial search

The grid evaluated **758,016** specifications (48 model aggregations × 7 targets × 4 samples × 4 summations × 47 outlier rules × 3 statistics). 742,224 yielded four values. The 15,792 GPT-only specifications can evaluate prompting and have no released fine-tuned cache. The grid counts specified rules even when they give identical numbers, such as pooled and n-weighted MAE.

- Each aggregation uses one model subset throughout and applies the reducer to available cells. The median across models is the median of the per-model statistics. The n-weighted reducer weights those statistics by their retained respondent counts. Pooling computes the statistic on the concatenated respondent-level errors.
- Day-1 `human_train.csv` and `baseline/prev_day.csv` are byte-identical. Day-1 targets are restricted to the Day-2 test cohort. The day-mean target averages daily totals after filling blanks with zero or requires two observed daily totals.
- The within-model intersection includes all released methods for that model. The all-cell intersection uses all 14 cells. Both use the support after row transforms and before outlier filtering.
- Outlier thresholds are applied within each sampled cell. Top-tail rules use linear quantiles and retain ties at the cutoff. Z-score and IQR drops are two-sided. Prediction caps change the prediction before error calculation, and error caps change the absolute error. Relative rules keep predictions at or below 2× or 3× observed energy.

| Target | Eligible respondents | Mean kcal |
|---|---:|---:|
| `day2_blank_zero` | 7,027 | 1,755.13 |
| `day2_blank_drop` | 6,984 | 1,765.94 |
| `day2_blank_and_true_zero_drop` | 6,977 | 1,767.71 |
| `day1_blank_zero` | 7,027 | 1,886.64 |
| `day1_blank_drop` | 6,984 | 1,898.26 |
| `day_mean_blank_zero` | 7,027 | 1,820.89 |
| `day_mean_complete` | 6,980 | 1,833.12 |

### Match counts

A match uses one specification across all methods. Prompting counts compare Demo-only and Persona-guided together. Every prompting match in these bands also has Persona-guided above Demo-only because even the ±5% bands are disjoint. The JSON records every matching specification ID so the fine-tuned residuals can be checked.

| Statistic | Band | All four | Both prompting cells |
|---|---|---:|---:|
| mae | ±1 kcal | 0 | 0 |
| mae | ±10 kcal | 0 | 0 |
| mae | ±5% | 0 | 0 |
| median_ae | ±1 kcal | 0 | 0 |
| median_ae | ±10 kcal | 0 | 0 |
| median_ae | ±5% | 0 | 0 |
| rmse | ±1 kcal | 0 | 0 |
| rmse | ±10 kcal | 0 | 0 |
| rmse | ±5% | 0 | 100 |

### Closest specifications

The objective is the largest absolute relative residual over the four cells. Each estimate reports the number of model–respondent pairs in parentheses. Signed residuals are in kcal in Table 5 order.

| Statistic | Demo-only | Persona-guided | Domain-FT | SubPOP-FT | Signed residuals | Max relative |
|---|---:|---:|---:|---:|---|---:|
| mae | 1,241.4 (11,797) | 1,197.2 (11,630) | 826.2 (12,192) | 1,065.7 (9,289) | -15.8, -220.3, +11.2, +145.6 | 15.83% |
| median_ae | 1,371.4 (5,065) | 1,180.5 (5,457) | 712.5 (5,978) | 1,067.4 (3,131) | +114.2, -237.0, -102.5, +147.3 | 16.72% |
| rmse | 1,047.2 (6,125) | 1,262.5 (6,125) | 898.4 (6,125) | 1,070.8 (6,125) | -210.0, -155.0, +83.4, +150.7 | 16.71% |

- #307,804 · mae · pooled of mistral, qwen · day2_blank_and_true_zero_drop · all_cells · drop_exact_duplicates · absolute_error drop 4000
- #744,344 · median_ae · macro of mistral · day_mean_complete · all_cells · drop_exact_duplicates · prediction human_ratio 3
- #194,556 · rmse · macro of qwen · day2_blank_drop · all_cells · all_rows · absolute_error winsor 0.05

The overall closest statistic is **mae**. The paper specifies MAE. Each closest row above uses the first specification in grid order when scores tie. A fit requiring method-specific conventions would not reconcile the table.

## When does Persona-guided exceed Demo-only?

Across the 5,264 full-model macro MAE specifications, 61 reverse the ranking. 12 reverse it without outlier handling and 0 by changing only the outlier rule from upstream.

Every reversal uses `first_component` on a Day-2 target. This keeps the first released row for each respondent and food index, omitting later grounded components of the same food. It is sufficient by itself. Caps combine with it to reverse the ranking on the all-cell intersection at 8,000 or 10,000 kcal for predictions and at 6,000 kcal or above among the tested absolute-error caps.

| Single change from upstream | Demo MAE (n) | Persona MAE (n) | Persona − Demo |
|---|---:|---:|---:|
| #13,669 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_zero · inner · first_component · none keep | 1,276.9 (27,939) | 1,280.6 (28,106) | +3.6 |

The following rows reverse the ranking with no outlier rule.

| Convention | Demo MAE (n) | Persona MAE (n) | Persona − Demo |
|---|---:|---:|---:|
| #13,669 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_zero · inner · first_component · none keep | 1,276.9 (27,939) | 1,280.6 (28,106) | +3.6 |
| #40,741 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_zero · left_zero · first_component · none keep | 1,275.5 (28,108) | 1,280.6 (28,108) | +5.1 |
| #67,813 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_zero · within_model · first_component · none keep | 1,294.7 (27,068) | 1,300.4 (27,068) | +5.8 |
| #94,885 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_zero · all_cells · first_component · none keep | 1,304.0 (24,512) | 1,315.6 (24,512) | +11.6 |
| #121,957 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_drop · inner · first_component · none keep | 1,278.0 (27,787) | 1,288.2 (27,934) | +10.2 |
| #149,029 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_drop · left_zero · first_component · none keep | 1,277.1 (27,936) | 1,288.2 (27,936) | +11.0 |
| #176,101 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_drop · within_model · first_component · none keep | 1,294.4 (26,952) | 1,305.0 (26,952) | +10.6 |
| #203,173 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_drop · all_cells · first_component · none keep | 1,304.2 (24,500) | 1,316.3 (24,500) | +12.0 |
| #230,245 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_and_true_zero_drop · inner · first_component · none keep | 1,277.3 (27,761) | 1,287.7 (27,906) | +10.4 |
| #257,317 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_and_true_zero_drop · left_zero · first_component · none keep | 1,276.5 (27,908) | 1,287.8 (27,908) | +11.2 |
| #284,389 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_and_true_zero_drop · within_model · first_component · none keep | 1,293.7 (26,928) | 1,304.4 (26,928) | +10.7 |
| #311,461 · mae · macro of gpt4o-mini, llama, mistral, qwen · day2_blank_and_true_zero_drop · all_cells · first_component · none keep | 1,303.5 (24,480) | 1,315.4 (24,480) | +12.0 |

### Cap curves on the upstream samples

- Prediction cap. No positive threshold puts Persona above Demo.
- Absolute-error cap. No positive threshold puts Persona above Demo.
The crossing check uses all breakpoints of the piecewise-linear cap curves.

Count at every point is 27,939 Demo and 28,106 Persona model–respondent pairs.

| Cap (kcal) | Pred cap: Demo MAE | Pred cap: Persona MAE | AE cap: Demo MAE | AE cap: Persona MAE |
|---|---:|---:|---:|---:|
| 3,000 | 985.4 | 914.8 | 1,451.7 | 1,361.8 |
| 4,000 | 1,295.9 | 1,199.0 | 1,607.4 | 1,496.9 |
| 5,000 | 1,504.0 | 1,390.3 | 1,703.6 | 1,578.2 |
| 6,000 | 1,638.8 | 1,508.8 | 1,760.3 | 1,628.5 |
| 8,000 | 1,770.8 | 1,630.1 | 1,813.0 | 1,677.9 |
| 10,000 | 1,815.6 | 1,678.4 | 1,832.7 | 1,698.3 |
| Uncapped | 1,847.9 | 1,734.4 | 1,847.9 | 1,734.4 |

```mermaid
xychart-beta
    title "Prediction caps and macro MAE"
    x-axis "Cap (kcal)" [3000, 4000, 5000, 6000, 8000, 10000]
    y-axis "MAE (kcal)" 0 --> 2000
    line [985.4, 1295.9, 1504.0, 1638.8, 1770.8, 1815.6]
    line [914.8, 1199.0, 1390.3, 1508.8, 1630.1, 1678.4]
```

Series order is Demo-only, then Persona-guided.

## Cache fingerprint and the four PLAN discrepancies

The [fingerprint CSV](01_fingerprint.csv) reports fixed full-cohort and matched-cell bias for both blank conventions. Duplicate counts mean extra rows beyond the first. A repeated food-index block is a second noncontiguous run of the same `(id, food_idx)`.

| Model and method | n | Saved matched θ | Fixed θ bias (%) | Matched θ bias (%) | ACL Table 8 (%) | Matched Δ (pp) |
|---|---:|---:|---:|---:|---:|---:|
| gpt4o-mini Demo-only | 6,891 | 1,778.457 | 19.685 | 18.115 | 18.12 | -0.005 |
| llama Demo-only | 6,994 | 1,756.658 | 214.168 | 213.895 | 213.84 | +0.055 |
| llama SubPOP-FT | 6,164 | 1,824.354 | 176.044 | 165.570 | 165.58 | -0.010 |
| qwen SubPOP-FT | 7,000 | 1,759.759 | 18.066 | 17.755 | 17.75 | +0.005 |

The saved upstream evaluator output reproduces all 14 printed Table 8 biases rounded to two decimals. Every saved n and matched θ agrees with the released cache join. The released prediction means differ from the saved values by at most 1.011 kcal. A different denominator explains the large PLAN discrepancies. The residual release-versus-saved prediction shift is largest for Llama Demo and has no identified cause.

| Sensitivity variant | GPT Demo Δ pp (n) | Llama Demo Δ pp (n) | Llama SubPOP Δ pp (n) | Qwen SubPOP Δ pp (n) |
|---|---:|---:|---:|---:|
| all_rows | -0.005 (6,891) | +0.055 (6,994) | -0.010 (6,164) | +0.005 (7,000) |
| drop_exact_duplicates | -0.565 (6,891) | -0.774 (6,994) | -0.366 (6,164) | -0.008 (7,000) |
| first_component | -12.234 (6,891) | -89.569 (6,994) | -57.250 (6,164) | -16.238 (7,000) |
| positive_rows | +0.107 (6,862) | +0.079 (6,992) | +0.009 (6,163) | +0.005 (7,000) |
| key_deduplicated | -0.574 (6,891) | -0.860 (6,994) | -0.369 (6,164) | -0.013 (7,000) |
| no_repeated_blocks | -0.005 (6,891) | +0.055 (6,994) | -0.010 (6,164) | +0.005 (7,000) |
| drop_blank_human | -0.030 (6,866) | -0.408 (6,953) | -0.195 (6,156) | -0.449 (6,960) |
| drop_blank_or_zero_human | -0.115 (6,861) | -0.593 (6,946) | -0.405 (6,150) | -0.559 (6,954) |
| positive_respondent_total | +0.107 (6,862) | +0.079 (6,992) | +0.009 (6,163) | +0.005 (7,000) |
| day2_left_join_zero | -0.752 (7,027) | -1.148 (7,027) | -23.438 (7,027) | -0.138 (7,027) |
| within_model_intersection | -0.005 (6,891) | +1.191 (6,152) | +0.052 (6,152) | +0.005 (7,000) |
| all_cells_intersection | +1.566 (6,128) | +1.051 (6,128) | -0.370 (6,128) | -1.905 (6,128) |
| drop_largest_prediction | -0.039 (6,890) | -0.094 (6,993) | -0.341 (6,163) | -0.399 (6,999) |

For Llama Demo, every nontrivial row or sample change in this audit moves the bias farther from 213.84%. The saved mean and the released mean differ by 1.011 kcal on the same 6,994 matched pairs.

Mistral SubPOP has 506,212 rows versus 100,886–160,625 in the other cells. It has 409,243 distinct respondent/food indices (58.2 per respondent) and 1.24 rows per index. Mistral Domain-FT has 19.7 indices per respondent and 1.02 rows per index. There are 1,583 exact extra rows, 2,385 repeated grounding keys, and 0 respondents with a repeated block. The released simulation code assigns an index to each parsed food and writes a row per grounded component. The index counts explain the extra row volume.

## Interpretation

For a fixed set of respondent pairs, MAE is at least the absolute signed mean error. The saved ACL Table 8 result therefore implies the following lower bounds if Table 5 uses the same pairs, predictions, and equal model weights.

| Method | Lower bound (kcal) | Model–respondent pairs | ACL Table 5 (kcal) |
|---|---:|---:|---:|
| Demo-only | 1,547.3 | 27,939 | 1,257.2 (n unreported) |
| Persona-guided | 1,439.9 | 28,106 | 1,417.5 (n unreported) |
| Domain-FT | 123.1 | 21,081 | 815.0 (n unreported) |
| SubPOP-FT | 3,215.3 | 20,191 | 920.1 (n unreported) |

PLAN §1 also describes Domain-FT as within 10 kcal. Its exact baseline gap is 10.062 kcal. The largest fixed-θ discrepancy in the ten PLAN cells listed as matching is Qwen Persona (+0.026 pp), inside the brief's ±0.05 pp tolerance. The [version comparison](01_provenance.md) gives the arithmetic differences between Table 2 and the published Table 8 macro means.

The publication history supports carryover of the MAE table. Identifying the run or calculation behind it requires additional evidence. See the [version provenance](01_provenance.md) and complete specification results in `01_results.json` (141 MB, not committed; `python scripts/spec_search.py` regenerates it).
