# ATP2 Task 06 analysis

Human cohort **642**, with **576** eligible respondents (truth A–D).

D is demo, M is matched persona, and R is released persona. P_D and P_R are the respective single-draw paper caches for D and R.

`answer` is the pre-registered headline parser and `answer_eot` is the end-of-turn sensitivity. The `answer_paper_compat` diagnostic includes seeded random fallbacks. Parser outputs outside A–F count as missing.

The 95% percentile intervals use 10,000 paired respondent resamples with seed 20261126. Each draw uses the same eligible rows across all comparisons. The all-respondent agreement interval holds ineligible respondents fixed. Cross-fitted medians use five folds in upstream row order, with seed 20261119. Population medians for missing-answer imputation are refitted within the training folds in each draw, keeping each respondent's fold fixed.

Paired estimates use the common scorable eligible set for each sample and average estimates equally across samples. The sample index is an indexing convention. A paired n range gives the smallest and largest sample-specific n. Detailed sample results and full precision are in [tables/](tables/) and [results.json](results.json).

## Assertions and raw responses

- All three registered parsers and the paper-compat fallback flags reproduced the parsed CSVs.
- The 30 identical-persona message pairs were byte-identical after serializing the message payload. Their recorded sent prompt hashes agreed for each sample.
- The 95% paired MAE difference interval for the identical-persona group included zero for every config and parser.
- qwen had 9,630 unique raw request IDs on the complete respondent-by-sample grid. All 150 paired placebo prompt hashes matched.
- llama had 9,630 unique raw request IDs on the complete respondent-by-sample grid. All 150 paired placebo prompt hashes matched.
- Every recorded Llama response was one letter with one completion token, and EOT and primary agreed on every record.

| A3 cue | Agree | Disagree | Undetermined |
| --- | --- | --- | --- |
| gender | 312 | 312 | 18 |
| age | 195 | 431 | 16 |

### Failed requests

| Request ID | HTTP status | Raw text | Error |
| --- | --- | --- | --- |
| qwen\|demo\|201801093717\|s1 | 200 | null | Invalid success response or token usage |
| qwen\|persona_matched\|201701722184\|s3 | 200 | null | Invalid success response or token usage |

### Qwen stopping deviation (8)

The reference Hugging Face pipeline stops at `<|im_end|>` (EOS 151645). The Featherless output includes a bare letter followed by a newline and letter-prefixed run-ons. The EOT parser applies the primary rule to the text before the first newline.

| Arm | Requests | Letter + newline only | Letter + newline + run-on |
| --- | --- | --- | --- |
| D | 3210 | 86 | 7 |
| M | 3210 | 39 | 3 |
| R | 3210 | 62 | 4 |

## Paired per-sample MAE

Each of the error measures uses the contrast's paired set.

| Config | Parser | Contrast | Min n | Max n | MAE X | MAE Y | Δ MAE | 95% CI | Signed X | Signed Y | Exact X | Exact Y |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | M-D | 535 | 540 | 0.5853 | 0.5871 | -0.0018 | [-0.0279, 0.0233] | -0.4714 | -0.5842 | 0.5897 | 0.6106 |
| qwen | answer | R-M | 553 | 559 | 0.5952 | 0.5750 | 0.0202 | [-0.0086, 0.0487] | -0.5038 | -0.4548 | 0.5901 | 0.5926 |
| qwen | answer | R-D | 530 | 536 | 0.5986 | 0.5802 | 0.0184 | [-0.0022, 0.0390] | -0.5094 | -0.5757 | 0.5914 | 0.6147 |
| qwen | answer | P_R-P_D | 552 | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] | -0.5217 | -0.5851 | 0.5870 | 0.6051 |
| qwen | answer_paper_compat | M-D | 535 | 541 | 0.5852 | 0.5867 | -0.0015 | [-0.0275, 0.0237] | -0.4706 | -0.5837 | 0.5896 | 0.6109 |
| qwen | answer_paper_compat | R-M | 554 | 561 | 0.5951 | 0.5754 | 0.0197 | [-0.0093, 0.0483] | -0.5018 | -0.4547 | 0.5897 | 0.5922 |
| qwen | answer_paper_compat | R-D | 532 | 538 | 0.5986 | 0.5799 | 0.0187 | [-0.0019, 0.0394] | -0.5073 | -0.5754 | 0.5911 | 0.6147 |
| qwen | answer_paper_compat | P_R-P_D | 552 | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] | -0.5217 | -0.5851 | 0.5870 | 0.6051 |
| qwen | answer_strict | M-D | 556 | 559 | 0.5845 | 0.5841 | 0.0004 | [-0.0256, 0.0253] | -0.4675 | -0.5820 | 0.5877 | 0.6107 |
| qwen | answer_strict | R-M | 573 | 575 | 0.6008 | 0.5805 | 0.0202 | [-0.0080, 0.0482] | -0.5094 | -0.4599 | 0.5868 | 0.5886 |
| qwen | answer_strict | R-D | 556 | 559 | 0.6051 | 0.5843 | 0.0208 | [0.0007, 0.0410] | -0.5154 | -0.5821 | 0.5857 | 0.6105 |
| qwen | answer_strict | P_R-P_D | 552 | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] | -0.5217 | -0.5851 | 0.5870 | 0.6051 |
| qwen | answer_eot | M-D | 558 | 561 | 0.5840 | 0.5841 | -0.0000 | [-0.0262, 0.0252] | -0.4667 | -0.5819 | 0.5876 | 0.6109 |
| qwen | answer_eot | R-M | 574 | 575 | 0.6013 | 0.5811 | 0.0202 | [-0.0080, 0.0483] | -0.5101 | -0.4600 | 0.5866 | 0.5880 |
| qwen | answer_eot | R-D | 558 | 561 | 0.6046 | 0.5838 | 0.0207 | [0.0007, 0.0409] | -0.5152 | -0.5817 | 0.5863 | 0.6110 |
| qwen | answer_eot | P_R-P_D | 552 | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] | -0.5217 | -0.5851 | 0.5870 | 0.6051 |
| llama | answer | M-D | 457 | 477 | 0.6492 | 0.6571 | -0.0079 | [-0.0403, 0.0240] | -0.1847 | -0.2374 | 0.4850 | 0.4753 |
| llama | answer | R-M | 398 | 417 | 0.6489 | 0.6420 | 0.0069 | [-0.0267, 0.0416] | -0.2239 | -0.1864 | 0.4813 | 0.4918 |
| llama | answer | R-D | 440 | 457 | 0.6642 | 0.6611 | 0.0031 | [-0.0277, 0.0340] | -0.2179 | -0.2318 | 0.4705 | 0.4743 |
| llama | answer | P_R-P_D | 499 | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] | -0.1764 | -0.2204 | 0.4469 | 0.4930 |
| llama | answer_paper_compat | M-D | 457 | 477 | 0.6492 | 0.6571 | -0.0079 | [-0.0403, 0.0240] | -0.1847 | -0.2374 | 0.4850 | 0.4753 |
| llama | answer_paper_compat | R-M | 398 | 417 | 0.6489 | 0.6420 | 0.0069 | [-0.0267, 0.0416] | -0.2239 | -0.1864 | 0.4813 | 0.4918 |
| llama | answer_paper_compat | R-D | 440 | 457 | 0.6642 | 0.6611 | 0.0031 | [-0.0277, 0.0340] | -0.2179 | -0.2318 | 0.4705 | 0.4743 |
| llama | answer_paper_compat | P_R-P_D | 499 | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] | -0.1764 | -0.2204 | 0.4469 | 0.4930 |
| llama | answer_strict | M-D | 457 | 477 | 0.6492 | 0.6571 | -0.0079 | [-0.0403, 0.0240] | -0.1847 | -0.2374 | 0.4850 | 0.4753 |
| llama | answer_strict | R-M | 398 | 417 | 0.6489 | 0.6420 | 0.0069 | [-0.0267, 0.0416] | -0.2239 | -0.1864 | 0.4813 | 0.4918 |
| llama | answer_strict | R-D | 440 | 457 | 0.6642 | 0.6611 | 0.0031 | [-0.0277, 0.0340] | -0.2179 | -0.2318 | 0.4705 | 0.4743 |
| llama | answer_strict | P_R-P_D | 499 | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] | -0.1764 | -0.2204 | 0.4469 | 0.4930 |
| llama | answer_eot | M-D | 457 | 477 | 0.6492 | 0.6571 | -0.0079 | [-0.0403, 0.0240] | -0.1847 | -0.2374 | 0.4850 | 0.4753 |
| llama | answer_eot | R-M | 398 | 417 | 0.6489 | 0.6420 | 0.0069 | [-0.0267, 0.0416] | -0.2239 | -0.1864 | 0.4813 | 0.4918 |
| llama | answer_eot | R-D | 440 | 457 | 0.6642 | 0.6611 | 0.0031 | [-0.0277, 0.0340] | -0.2179 | -0.2318 | 0.4705 | 0.4743 |
| llama | answer_eot | P_R-P_D | 499 | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] | -0.1764 | -0.2204 | 0.4469 | 0.4930 |

## Coverage

Shares are pooled over samples. Sample-specific share ranges and A–F/missing counts are in the coverage CSV.

| Config | Parser | Arm | A–D count | Eligible observations | Share | Sample min | Sample max |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | D | 2722 | 2880 | 0.9451 | 0.9375 | 0.9497 |
| qwen | answer | M | 2836 | 2880 | 0.9847 | 0.9809 | 0.9878 |
| qwen | answer | R | 2823 | 2880 | 0.9802 | 0.9792 | 0.9826 |
| qwen | answer | P_R | 576 | 576 | 1.0000 | 1.0000 | 1.0000 |
| qwen | answer | P_D | 552 | 576 | 0.9583 | 0.9583 | 0.9583 |
| qwen | answer_paper_compat | D | 2723 | 2880 | 0.9455 | 0.9375 | 0.9514 |
| qwen | answer_paper_compat | M | 2837 | 2880 | 0.9851 | 0.9826 | 0.9878 |
| qwen | answer_paper_compat | R | 2829 | 2880 | 0.9823 | 0.9792 | 0.9861 |
| qwen | answer_paper_compat | P_R | 576 | 576 | 1.0000 | 1.0000 | 1.0000 |
| qwen | answer_paper_compat | P_D | 552 | 576 | 0.9583 | 0.9583 | 0.9583 |
| qwen | answer_strict | D | 2791 | 2880 | 0.9691 | 0.9670 | 0.9722 |
| qwen | answer_strict | M | 2871 | 2880 | 0.9969 | 0.9948 | 0.9983 |
| qwen | answer_strict | R | 2877 | 2880 | 0.9990 | 0.9983 | 1.0000 |
| qwen | answer_strict | P_R | 576 | 576 | 1.0000 | 1.0000 | 1.0000 |
| qwen | answer_strict | P_D | 552 | 576 | 0.9583 | 0.9583 | 0.9583 |
| qwen | answer_eot | D | 2797 | 2880 | 0.9712 | 0.9688 | 0.9740 |
| qwen | answer_eot | M | 2874 | 2880 | 0.9979 | 0.9965 | 0.9983 |
| qwen | answer_eot | R | 2880 | 2880 | 1.0000 | 1.0000 | 1.0000 |
| qwen | answer_eot | P_R | 576 | 576 | 1.0000 | 1.0000 | 1.0000 |
| qwen | answer_eot | P_D | 552 | 576 | 0.9583 | 0.9583 | 0.9583 |
| llama | answer | D | 2704 | 2880 | 0.9389 | 0.9253 | 0.9479 |
| llama | answer | M | 2455 | 2880 | 0.8524 | 0.8403 | 0.8698 |
| llama | answer | R | 2367 | 2880 | 0.8219 | 0.8003 | 0.8455 |
| llama | answer | P_R | 511 | 576 | 0.8872 | 0.8872 | 0.8872 |
| llama | answer | P_D | 559 | 576 | 0.9705 | 0.9705 | 0.9705 |
| llama | answer_paper_compat | D | 2704 | 2880 | 0.9389 | 0.9253 | 0.9479 |
| llama | answer_paper_compat | M | 2455 | 2880 | 0.8524 | 0.8403 | 0.8698 |
| llama | answer_paper_compat | R | 2367 | 2880 | 0.8219 | 0.8003 | 0.8455 |
| llama | answer_paper_compat | P_R | 511 | 576 | 0.8872 | 0.8872 | 0.8872 |
| llama | answer_paper_compat | P_D | 559 | 576 | 0.9705 | 0.9705 | 0.9705 |
| llama | answer_strict | D | 2704 | 2880 | 0.9389 | 0.9253 | 0.9479 |
| llama | answer_strict | M | 2455 | 2880 | 0.8524 | 0.8403 | 0.8698 |
| llama | answer_strict | R | 2367 | 2880 | 0.8219 | 0.8003 | 0.8455 |
| llama | answer_strict | P_R | 511 | 576 | 0.8872 | 0.8872 | 0.8872 |
| llama | answer_strict | P_D | 559 | 576 | 0.9705 | 0.9705 | 0.9705 |
| llama | answer_eot | D | 2704 | 2880 | 0.9389 | 0.9253 | 0.9479 |
| llama | answer_eot | M | 2455 | 2880 | 0.8524 | 0.8403 | 0.8698 |
| llama | answer_eot | R | 2367 | 2880 | 0.8219 | 0.8003 | 0.8455 |
| llama | answer_eot | P_R | 511 | 576 | 0.8872 | 0.8872 | 0.8872 |
| llama | answer_eot | P_D | 559 | 576 | 0.9705 | 0.9705 | 0.9705 |

## Respondent-mean absolute error

Both arms must have at least one scorable prediction per respondent.

| Config | Parser | Contrast | n | MAE X | MAE Y | Δ MAE | 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | M-D | 560 | 0.5821 | 0.5825 | -0.0004 | [-0.0264, 0.0250] |
| qwen | answer | R-M | 571 | 0.5982 | 0.5797 | 0.0186 | [-0.0101, 0.0467] |
| qwen | answer | R-D | 557 | 0.6032 | 0.5820 | 0.0212 | [0.0007, 0.0419] |
| qwen | answer | P_R-P_D | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] |
| qwen | answer_paper_compat | M-D | 561 | 0.5817 | 0.5815 | 0.0002 | [-0.0260, 0.0255] |
| qwen | answer_paper_compat | R-M | 573 | 0.5973 | 0.5800 | 0.0173 | [-0.0112, 0.0455] |
| qwen | answer_paper_compat | R-D | 560 | 0.6012 | 0.5807 | 0.0205 | [0.0000, 0.0411] |
| qwen | answer_paper_compat | P_R-P_D | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] |
| qwen | answer_strict | M-D | 564 | 0.5816 | 0.5826 | -0.0011 | [-0.0272, 0.0243] |
| qwen | answer_strict | R-M | 576 | 0.6030 | 0.5833 | 0.0197 | [-0.0087, 0.0478] |
| qwen | answer_strict | R-D | 564 | 0.6042 | 0.5826 | 0.0215 | [0.0017, 0.0417] |
| qwen | answer_strict | P_R-P_D | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] |
| qwen | answer_eot | M-D | 564 | 0.5816 | 0.5826 | -0.0011 | [-0.0272, 0.0243] |
| qwen | answer_eot | R-M | 576 | 0.6028 | 0.5833 | 0.0194 | [-0.0090, 0.0476] |
| qwen | answer_eot | R-D | 564 | 0.6039 | 0.5826 | 0.0213 | [0.0014, 0.0414] |
| qwen | answer_eot | P_R-P_D | 552 | 0.6014 | 0.5888 | 0.0127 | [-0.0074, 0.0342] |
| llama | answer | M-D | 575 | 0.6208 | 0.6315 | -0.0107 | [-0.0402, 0.0182] |
| llama | answer | R-M | 572 | 0.6346 | 0.6214 | 0.0132 | [-0.0193, 0.0455] |
| llama | answer | R-D | 573 | 0.6335 | 0.6331 | 0.0005 | [-0.0286, 0.0297] |
| llama | answer | P_R-P_D | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] |
| llama | answer_paper_compat | M-D | 575 | 0.6208 | 0.6315 | -0.0107 | [-0.0402, 0.0182] |
| llama | answer_paper_compat | R-M | 572 | 0.6346 | 0.6214 | 0.0132 | [-0.0193, 0.0455] |
| llama | answer_paper_compat | R-D | 573 | 0.6335 | 0.6331 | 0.0005 | [-0.0286, 0.0297] |
| llama | answer_paper_compat | P_R-P_D | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] |
| llama | answer_strict | M-D | 575 | 0.6208 | 0.6315 | -0.0107 | [-0.0402, 0.0182] |
| llama | answer_strict | R-M | 572 | 0.6346 | 0.6214 | 0.0132 | [-0.0193, 0.0455] |
| llama | answer_strict | R-D | 573 | 0.6335 | 0.6331 | 0.0005 | [-0.0286, 0.0297] |
| llama | answer_strict | P_R-P_D | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] |
| llama | answer_eot | M-D | 575 | 0.6208 | 0.6315 | -0.0107 | [-0.0402, 0.0182] |
| llama | answer_eot | R-M | 572 | 0.6346 | 0.6214 | 0.0132 | [-0.0193, 0.0455] |
| llama | answer_eot | R-D | 573 | 0.6335 | 0.6331 | 0.0005 | [-0.0286, 0.0297] |
| llama | answer_eot | P_R-P_D | 499 | 0.6814 | 0.6413 | 0.0401 | [-0.0200, 0.1000] |

## Missing-data sensitivity

Both variants score all eligible rows in each sample.

| Config | Parser | Contrast | Variant | Eligible n | MAE X | MAE Y | Δ MAE | 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | M-D | population_median | 576 | 0.5830 | 0.5819 | 0.0010 | [-0.0247, 0.0260] |
| qwen | answer | M-D | max_loss | 576 | 0.6198 | 0.7187 | -0.0990 | [-0.1479, -0.0514] |
| qwen | answer | R-M | population_median | 576 | 0.6024 | 0.5830 | 0.0194 | [-0.0087, 0.0472] |
| qwen | answer | R-M | max_loss | 576 | 0.6438 | 0.6198 | 0.0240 | [-0.0156, 0.0639] |
| qwen | answer | R-D | population_median | 576 | 0.6024 | 0.5819 | 0.0205 | [0.0007, 0.0406] |
| qwen | answer | R-D | max_loss | 576 | 0.6438 | 0.7187 | -0.0750 | [-0.1247, -0.0264] |
| qwen | answer | P_R-P_D | population_median | 576 | 0.5972 | 0.5833 | 0.0139 | [-0.0069, 0.0347] |
| qwen | answer | P_R-P_D | max_loss | 576 | 0.5972 | 0.6892 | -0.0920 | [-0.1406, -0.0469] |
| qwen | answer_paper_compat | M-D | population_median | 576 | 0.5833 | 0.5819 | 0.0014 | [-0.0243, 0.0264] |
| qwen | answer_paper_compat | M-D | max_loss | 576 | 0.6191 | 0.7177 | -0.0986 | [-0.1472, -0.0514] |
| qwen | answer_paper_compat | R-M | population_median | 576 | 0.6024 | 0.5833 | 0.0191 | [-0.0090, 0.0469] |
| qwen | answer_paper_compat | R-M | max_loss | 576 | 0.6389 | 0.6191 | 0.0198 | [-0.0187, 0.0580] |
| qwen | answer_paper_compat | R-D | population_median | 576 | 0.6024 | 0.5819 | 0.0205 | [0.0007, 0.0406] |
| qwen | answer_paper_compat | R-D | max_loss | 576 | 0.6389 | 0.7177 | -0.0788 | [-0.1271, -0.0323] |
| qwen | answer_paper_compat | P_R-P_D | population_median | 576 | 0.5972 | 0.5833 | 0.0139 | [-0.0069, 0.0347] |
| qwen | answer_paper_compat | P_R-P_D | max_loss | 576 | 0.5972 | 0.6892 | -0.0920 | [-0.1406, -0.0469] |
| qwen | answer_strict | M-D | population_median | 576 | 0.5830 | 0.5809 | 0.0021 | [-0.0236, 0.0271] |
| qwen | answer_strict | M-D | max_loss | 576 | 0.5885 | 0.6590 | -0.0705 | [-0.1118, -0.0316] |
| qwen | answer_strict | R-M | population_median | 576 | 0.6028 | 0.5830 | 0.0198 | [-0.0083, 0.0476] |
| qwen | answer_strict | R-M | max_loss | 576 | 0.6052 | 0.5885 | 0.0167 | [-0.0122, 0.0451] |
| qwen | answer_strict | R-D | population_median | 576 | 0.6028 | 0.5809 | 0.0219 | [0.0021, 0.0417] |
| qwen | answer_strict | R-D | max_loss | 576 | 0.6052 | 0.6590 | -0.0538 | [-0.0931, -0.0163] |
| qwen | answer_strict | P_R-P_D | population_median | 576 | 0.5972 | 0.5833 | 0.0139 | [-0.0069, 0.0347] |
| qwen | answer_strict | P_R-P_D | max_loss | 576 | 0.5972 | 0.6892 | -0.0920 | [-0.1406, -0.0469] |
| qwen | answer_eot | M-D | population_median | 576 | 0.5826 | 0.5809 | 0.0017 | [-0.0240, 0.0271] |
| qwen | answer_eot | M-D | max_loss | 576 | 0.5861 | 0.6535 | -0.0674 | [-0.1090, -0.0288] |
| qwen | answer_eot | R-M | population_median | 576 | 0.6028 | 0.5826 | 0.0201 | [-0.0080, 0.0483] |
| qwen | answer_eot | R-M | max_loss | 576 | 0.6028 | 0.5861 | 0.0167 | [-0.0118, 0.0451] |
| qwen | answer_eot | R-D | population_median | 576 | 0.6028 | 0.5809 | 0.0219 | [0.0021, 0.0417] |
| qwen | answer_eot | R-D | max_loss | 576 | 0.6028 | 0.6535 | -0.0507 | [-0.0899, -0.0142] |
| qwen | answer_eot | P_R-P_D | population_median | 576 | 0.5972 | 0.5833 | 0.0139 | [-0.0069, 0.0347] |
| qwen | answer_eot | P_R-P_D | max_loss | 576 | 0.5972 | 0.6892 | -0.0920 | [-0.1406, -0.0469] |
| llama | answer | M-D | population_median | 576 | 0.6066 | 0.6212 | -0.0146 | [-0.0420, 0.0122] |
| llama | answer | M-D | max_loss | 576 | 0.9802 | 0.7910 | 0.1892 | [0.1372, 0.2399] |
| llama | answer | R-M | population_median | 576 | 0.6135 | 0.6066 | 0.0069 | [-0.0205, 0.0344] |
| llama | answer | R-M | max_loss | 576 | 1.0646 | 0.9802 | 0.0844 | [0.0288, 0.1417] |
| llama | answer | R-D | population_median | 576 | 0.6135 | 0.6212 | -0.0076 | [-0.0330, 0.0181] |
| llama | answer | R-D | max_loss | 576 | 1.0646 | 0.7910 | 0.2736 | [0.2236, 0.3240] |
| llama | answer | P_R-P_D | population_median | 576 | 0.6510 | 0.6111 | 0.0399 | [-0.0156, 0.0938] |
| llama | answer | P_R-P_D | max_loss | 576 | 0.9375 | 0.6962 | 0.2413 | [0.1528, 0.3316] |
| llama | answer_paper_compat | M-D | population_median | 576 | 0.6066 | 0.6212 | -0.0146 | [-0.0420, 0.0122] |
| llama | answer_paper_compat | M-D | max_loss | 576 | 0.9802 | 0.7910 | 0.1892 | [0.1372, 0.2399] |
| llama | answer_paper_compat | R-M | population_median | 576 | 0.6135 | 0.6066 | 0.0069 | [-0.0205, 0.0344] |
| llama | answer_paper_compat | R-M | max_loss | 576 | 1.0646 | 0.9802 | 0.0844 | [0.0288, 0.1417] |
| llama | answer_paper_compat | R-D | population_median | 576 | 0.6135 | 0.6212 | -0.0076 | [-0.0330, 0.0181] |
| llama | answer_paper_compat | R-D | max_loss | 576 | 1.0646 | 0.7910 | 0.2736 | [0.2236, 0.3240] |
| llama | answer_paper_compat | P_R-P_D | population_median | 576 | 0.6510 | 0.6111 | 0.0399 | [-0.0156, 0.0938] |
| llama | answer_paper_compat | P_R-P_D | max_loss | 576 | 0.9375 | 0.6962 | 0.2413 | [0.1528, 0.3316] |
| llama | answer_strict | M-D | population_median | 576 | 0.6066 | 0.6212 | -0.0146 | [-0.0420, 0.0122] |
| llama | answer_strict | M-D | max_loss | 576 | 0.9802 | 0.7910 | 0.1892 | [0.1372, 0.2399] |
| llama | answer_strict | R-M | population_median | 576 | 0.6135 | 0.6066 | 0.0069 | [-0.0205, 0.0344] |
| llama | answer_strict | R-M | max_loss | 576 | 1.0646 | 0.9802 | 0.0844 | [0.0288, 0.1417] |
| llama | answer_strict | R-D | population_median | 576 | 0.6135 | 0.6212 | -0.0076 | [-0.0330, 0.0181] |
| llama | answer_strict | R-D | max_loss | 576 | 1.0646 | 0.7910 | 0.2736 | [0.2236, 0.3240] |
| llama | answer_strict | P_R-P_D | population_median | 576 | 0.6510 | 0.6111 | 0.0399 | [-0.0156, 0.0938] |
| llama | answer_strict | P_R-P_D | max_loss | 576 | 0.9375 | 0.6962 | 0.2413 | [0.1528, 0.3316] |
| llama | answer_eot | M-D | population_median | 576 | 0.6066 | 0.6212 | -0.0146 | [-0.0420, 0.0122] |
| llama | answer_eot | M-D | max_loss | 576 | 0.9802 | 0.7910 | 0.1892 | [0.1372, 0.2399] |
| llama | answer_eot | R-M | population_median | 576 | 0.6135 | 0.6066 | 0.0069 | [-0.0205, 0.0344] |
| llama | answer_eot | R-M | max_loss | 576 | 1.0646 | 0.9802 | 0.0844 | [0.0288, 0.1417] |
| llama | answer_eot | R-D | population_median | 576 | 0.6135 | 0.6212 | -0.0076 | [-0.0330, 0.0181] |
| llama | answer_eot | R-D | max_loss | 576 | 1.0646 | 0.7910 | 0.2736 | [0.2236, 0.3240] |
| llama | answer_eot | P_R-P_D | population_median | 576 | 0.6510 | 0.6111 | 0.0399 | [-0.0156, 0.0938] |
| llama | answer_eot | P_R-P_D | max_loss | 576 | 0.9375 | 0.6962 | 0.2413 | [0.1528, 0.3316] |

## Matching contribution by arm

Contribution is observed MAE minus exact shuffled MAE on each arm's scorable set.

| Config | Parser | Arm | Min n | Max n | Observed | Global shuffle | Party shuffle | Global contribution | 95% CI | Party contribution | 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | D | 540 | 547 | 0.5863 | 0.5873 | 0.5873 | -0.0010 | [-0.0046, 0.0019] | -0.0010 | [-0.0060, 0.0032] |
| qwen | answer | M | 565 | 569 | 0.5829 | 0.6077 | 0.6062 | -0.0248 | [-0.0495, -0.0011] | -0.0234 | [-0.0448, -0.0032] |
| qwen | answer | R | 564 | 566 | 0.5962 | 0.5912 | 0.5912 | 0.0050 | [-0.0134, 0.0231] | 0.0050 | [-0.0125, 0.0217] |
| qwen | answer_paper_compat | D | 540 | 548 | 0.5861 | 0.5871 | 0.5871 | -0.0010 | [-0.0046, 0.0019] | -0.0010 | [-0.0060, 0.0032] |
| qwen | answer_paper_compat | M | 566 | 569 | 0.5830 | 0.6076 | 0.6063 | -0.0246 | [-0.0492, -0.0008] | -0.0232 | [-0.0447, -0.0030] |
| qwen | answer_paper_compat | R | 564 | 568 | 0.5963 | 0.5921 | 0.5909 | 0.0042 | [-0.0142, 0.0223] | 0.0054 | [-0.0120, 0.0220] |
| qwen | answer_strict | D | 557 | 560 | 0.5844 | 0.5857 | 0.5855 | -0.0013 | [-0.0049, 0.0013] | -0.0012 | [-0.0059, 0.0030] |
| qwen | answer_strict | M | 573 | 575 | 0.5810 | 0.6064 | 0.6030 | -0.0254 | [-0.0501, -0.0020] | -0.0220 | [-0.0435, -0.0014] |
| qwen | answer_strict | R | 575 | 576 | 0.6027 | 0.5970 | 0.5977 | 0.0057 | [-0.0125, 0.0236] | 0.0050 | [-0.0122, 0.0215] |
| qwen | answer_eot | D | 558 | 561 | 0.5838 | 0.5852 | 0.5850 | -0.0013 | [-0.0049, 0.0013] | -0.0012 | [-0.0059, 0.0030] |
| qwen | answer_eot | M | 574 | 575 | 0.5811 | 0.6068 | 0.6031 | -0.0258 | [-0.0505, -0.0023] | -0.0221 | [-0.0436, -0.0015] |
| qwen | answer_eot | R | 576 | 576 | 0.6028 | 0.5971 | 0.5978 | 0.0057 | [-0.0125, 0.0235] | 0.0050 | [-0.0122, 0.0214] |
| llama | answer | D | 533 | 546 | 0.6471 | 0.6805 | 0.6655 | -0.0334 | [-0.0543, -0.0123] | -0.0184 | [-0.0351, -0.0017] |
| llama | answer | M | 484 | 501 | 0.6305 | 0.6960 | 0.6742 | -0.0655 | [-0.0901, -0.0407] | -0.0436 | [-0.0633, -0.0236] |
| llama | answer | R | 461 | 487 | 0.6450 | 0.6932 | 0.6618 | -0.0482 | [-0.0713, -0.0252] | -0.0168 | [-0.0355, 0.0011] |
| llama | answer_paper_compat | D | 533 | 546 | 0.6471 | 0.6805 | 0.6655 | -0.0334 | [-0.0543, -0.0123] | -0.0184 | [-0.0351, -0.0017] |
| llama | answer_paper_compat | M | 484 | 501 | 0.6305 | 0.6960 | 0.6742 | -0.0655 | [-0.0901, -0.0407] | -0.0436 | [-0.0633, -0.0236] |
| llama | answer_paper_compat | R | 461 | 487 | 0.6450 | 0.6932 | 0.6618 | -0.0482 | [-0.0713, -0.0252] | -0.0168 | [-0.0355, 0.0011] |
| llama | answer_strict | D | 533 | 546 | 0.6471 | 0.6805 | 0.6655 | -0.0334 | [-0.0543, -0.0123] | -0.0184 | [-0.0351, -0.0017] |
| llama | answer_strict | M | 484 | 501 | 0.6305 | 0.6960 | 0.6742 | -0.0655 | [-0.0901, -0.0407] | -0.0436 | [-0.0633, -0.0236] |
| llama | answer_strict | R | 461 | 487 | 0.6450 | 0.6932 | 0.6618 | -0.0482 | [-0.0713, -0.0252] | -0.0168 | [-0.0355, 0.0011] |
| llama | answer_eot | D | 533 | 546 | 0.6471 | 0.6805 | 0.6655 | -0.0334 | [-0.0543, -0.0123] | -0.0184 | [-0.0351, -0.0017] |
| llama | answer_eot | M | 484 | 501 | 0.6305 | 0.6960 | 0.6742 | -0.0655 | [-0.0901, -0.0407] | -0.0436 | [-0.0633, -0.0236] |
| llama | answer_eot | R | 461 | 487 | 0.6450 | 0.6932 | 0.6618 | -0.0482 | [-0.0713, -0.0252] | -0.0168 | [-0.0355, 0.0011] |

## Matching contribution contrasts

Each difference compares the two arm-specific matching contributions.

| Config | Parser | Contrast | Min n X | Max n X | Min n Y | Max n Y | Global Δ | 95% CI | Party Δ | 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | M-R | 565 | 569 | 564 | 566 | -0.0298 | [-0.0579, -0.0010] | -0.0283 | [-0.0542, -0.0026] |
| qwen | answer | M-D | 565 | 569 | 540 | 547 | -0.0238 | [-0.0487, -0.0001] | -0.0223 | [-0.0438, -0.0018] |
| qwen | answer_paper_compat | M-R | 566 | 569 | 564 | 568 | -0.0288 | [-0.0570, 0.0003] | -0.0287 | [-0.0545, -0.0029] |
| qwen | answer_paper_compat | M-D | 566 | 569 | 540 | 548 | -0.0236 | [-0.0484, 0.0003] | -0.0222 | [-0.0437, -0.0018] |
| qwen | answer_strict | M-R | 573 | 575 | 575 | 576 | -0.0311 | [-0.0591, -0.0028] | -0.0270 | [-0.0524, -0.0015] |
| qwen | answer_strict | M-D | 573 | 575 | 557 | 560 | -0.0241 | [-0.0487, -0.0005] | -0.0208 | [-0.0425, -0.0005] |
| qwen | answer_eot | M-R | 574 | 575 | 576 | 576 | -0.0314 | [-0.0595, -0.0031] | -0.0270 | [-0.0524, -0.0015] |
| qwen | answer_eot | M-D | 574 | 575 | 558 | 561 | -0.0244 | [-0.0491, -0.0009] | -0.0209 | [-0.0425, -0.0006] |
| llama | answer | M-R | 484 | 501 | 461 | 487 | -0.0173 | [-0.0485, 0.0141] | -0.0269 | [-0.0512, -0.0011] |
| llama | answer | M-D | 484 | 501 | 533 | 546 | -0.0321 | [-0.0626, -0.0023] | -0.0253 | [-0.0478, -0.0024] |
| llama | answer_paper_compat | M-R | 484 | 501 | 461 | 487 | -0.0173 | [-0.0485, 0.0141] | -0.0269 | [-0.0512, -0.0011] |
| llama | answer_paper_compat | M-D | 484 | 501 | 533 | 546 | -0.0321 | [-0.0626, -0.0023] | -0.0253 | [-0.0478, -0.0024] |
| llama | answer_strict | M-R | 484 | 501 | 461 | 487 | -0.0173 | [-0.0485, 0.0141] | -0.0269 | [-0.0512, -0.0011] |
| llama | answer_strict | M-D | 484 | 501 | 533 | 546 | -0.0321 | [-0.0626, -0.0023] | -0.0253 | [-0.0478, -0.0024] |
| llama | answer_eot | M-R | 484 | 501 | 461 | 487 | -0.0173 | [-0.0485, 0.0141] | -0.0269 | [-0.0512, -0.0011] |
| llama | answer_eot | M-D | 484 | 501 | 533 | 546 | -0.0321 | [-0.0626, -0.0023] | -0.0253 | [-0.0478, -0.0024] |

## Baselines

Party training groups below 20 use the population median for that fold.

| Config | Parser | Contrast | Scope | All eligible n | Min n | Max n | Population median MAE | Party median MAE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | M-D | average | — | 535 | 540 | 0.5875 | 0.3798 |
| qwen | answer | R-M | average | — | 553 | 559 | 0.5747 | 0.3839 |
| qwen | answer | R-D | average | — | 530 | 536 | 0.5798 | 0.3838 |
| qwen | answer | P_R-P_D | average | — | 552 | 552 | 0.5870 | 0.3931 |
| qwen | answer | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |
| qwen | answer_paper_compat | M-D | average | — | 535 | 541 | 0.5871 | 0.3802 |
| qwen | answer_paper_compat | R-M | average | — | 554 | 561 | 0.5747 | 0.3841 |
| qwen | answer_paper_compat | R-D | average | — | 532 | 538 | 0.5795 | 0.3842 |
| qwen | answer_paper_compat | P_R-P_D | average | — | 552 | 552 | 0.5870 | 0.3931 |
| qwen | answer_paper_compat | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |
| qwen | answer_strict | M-D | average | — | 556 | 559 | 0.5849 | 0.3907 |
| qwen | answer_strict | R-M | average | — | 573 | 575 | 0.5795 | 0.3912 |
| qwen | answer_strict | R-D | average | — | 556 | 559 | 0.5850 | 0.3910 |
| qwen | answer_strict | P_R-P_D | average | — | 552 | 552 | 0.5870 | 0.3931 |
| qwen | answer_strict | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |
| qwen | answer_eot | M-D | average | — | 558 | 561 | 0.5848 | 0.3906 |
| qwen | answer_eot | R-M | average | — | 574 | 575 | 0.5800 | 0.3911 |
| qwen | answer_eot | R-D | average | — | 558 | 561 | 0.5846 | 0.3908 |
| qwen | answer_eot | P_R-P_D | average | — | 552 | 552 | 0.5870 | 0.3931 |
| qwen | answer_eot | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |
| llama | answer | M-D | average | — | 457 | 477 | 0.6256 | 0.4113 |
| llama | answer | R-M | average | — | 398 | 417 | 0.6257 | 0.4187 |
| llama | answer | R-D | average | — | 440 | 457 | 0.6286 | 0.4199 |
| llama | answer | P_R-P_D | average | — | 499 | 499 | 0.6092 | 0.3988 |
| llama | answer | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |
| llama | answer_paper_compat | M-D | average | — | 457 | 477 | 0.6256 | 0.4113 |
| llama | answer_paper_compat | R-M | average | — | 398 | 417 | 0.6257 | 0.4187 |
| llama | answer_paper_compat | R-D | average | — | 440 | 457 | 0.6286 | 0.4199 |
| llama | answer_paper_compat | P_R-P_D | average | — | 499 | 499 | 0.6092 | 0.3988 |
| llama | answer_paper_compat | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |
| llama | answer_strict | M-D | average | — | 457 | 477 | 0.6256 | 0.4113 |
| llama | answer_strict | R-M | average | — | 398 | 417 | 0.6257 | 0.4187 |
| llama | answer_strict | R-D | average | — | 440 | 457 | 0.6286 | 0.4199 |
| llama | answer_strict | P_R-P_D | average | — | 499 | 499 | 0.6092 | 0.3988 |
| llama | answer_strict | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |
| llama | answer_eot | M-D | average | — | 457 | 477 | 0.6256 | 0.4113 |
| llama | answer_eot | R-M | average | — | 398 | 417 | 0.6257 | 0.4187 |
| llama | answer_eot | R-D | average | — | 440 | 457 | 0.6286 | 0.4199 |
| llama | answer_eot | P_R-P_D | average | — | 499 | 499 | 0.6092 | 0.3988 |
| llama | answer_eot | — | all_eligible | 576 | — | — | 0.5816 | 0.3906 |

## Distribution and population mean

A–D TV normalizes each distribution over its substantive answers. The paired means pool eligible observations with a substantive prediction.

| Config | Parser | Arm | Predictions n | A | B | C | D | E | F | A–D TV | Paired observations | Predicted mean | Paired human mean | Bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | D | 3210 | 0.0003 | 0.0000 | 0.0025 | 0.9321 | 0.0078 | 0.0293 | 0.3859 | 2722 | 1.0040 | 1.5860 | -0.5819 |
| qwen | answer | M | 3210 | 0.0000 | 0.0006 | 0.1190 | 0.8654 | 0.0003 | 0.0012 | 0.2674 | 2836 | 1.1185 | 1.5815 | -0.4630 |
| qwen | answer | R | 3210 | 0.0000 | 0.0000 | 0.0738 | 0.9056 | 0.0000 | 0.0003 | 0.3135 | 2823 | 1.0708 | 1.5749 | -0.5041 |
| qwen | answer | P_R | 642 | 0.0000 | 0.0000 | 0.0717 | 0.9283 | 0.0000 | 0.0000 | 0.3172 | 576 | 1.0677 | 1.5816 | -0.5139 |
| qwen | answer | P_D | 642 | 0.0000 | 0.0000 | 0.0016 | 0.9455 | 0.0016 | 0.0514 | 0.3872 | 552 | 1.0018 | 1.5870 | -0.5851 |
| qwen | answer_paper_compat | D | 3210 | 0.0003 | 0.0000 | 0.0025 | 0.9324 | 0.0081 | 0.0287 | 0.3859 | 2723 | 1.0040 | 1.5858 | -0.5817 |
| qwen | answer_paper_compat | M | 3210 | 0.0000 | 0.0006 | 0.1193 | 0.8654 | 0.0003 | 0.0012 | 0.2672 | 2837 | 1.1188 | 1.5812 | -0.4625 |
| qwen | answer_paper_compat | R | 3210 | 0.0000 | 0.0006 | 0.0745 | 0.9062 | 0.0003 | 0.0003 | 0.3124 | 2829 | 1.0728 | 1.5751 | -0.5023 |
| qwen | answer_paper_compat | P_R | 642 | 0.0000 | 0.0000 | 0.0717 | 0.9283 | 0.0000 | 0.0000 | 0.3172 | 576 | 1.0677 | 1.5816 | -0.5139 |
| qwen | answer_paper_compat | P_D | 642 | 0.0000 | 0.0000 | 0.0016 | 0.9455 | 0.0016 | 0.0514 | 0.3872 | 552 | 1.0018 | 1.5870 | -0.5851 |
| qwen | answer_strict | D | 3210 | 0.0000 | 0.0000 | 0.0025 | 0.9586 | 0.0078 | 0.0287 | 0.3863 | 2791 | 1.0029 | 1.5851 | -0.5822 |
| qwen | answer_strict | M | 3210 | 0.0000 | 0.0006 | 0.1215 | 0.8751 | 0.0003 | 0.0012 | 0.2664 | 2871 | 1.1198 | 1.5796 | -0.4598 |
| qwen | answer_strict | R | 3210 | 0.0000 | 0.0000 | 0.0741 | 0.9246 | 0.0000 | 0.0000 | 0.3147 | 2877 | 1.0699 | 1.5815 | -0.5116 |
| qwen | answer_strict | P_R | 642 | 0.0000 | 0.0000 | 0.0717 | 0.9283 | 0.0000 | 0.0000 | 0.3172 | 576 | 1.0677 | 1.5816 | -0.5139 |
| qwen | answer_strict | P_D | 642 | 0.0000 | 0.0000 | 0.0016 | 0.9455 | 0.0016 | 0.0514 | 0.3872 | 552 | 1.0018 | 1.5870 | -0.5851 |
| qwen | answer_eot | D | 3210 | 0.0000 | 0.0000 | 0.0025 | 0.9607 | 0.0078 | 0.0287 | 0.3863 | 2797 | 1.0029 | 1.5846 | -0.5817 |
| qwen | answer_eot | M | 3210 | 0.0000 | 0.0006 | 0.1218 | 0.8757 | 0.0003 | 0.0012 | 0.2662 | 2874 | 1.1200 | 1.5800 | -0.4600 |
| qwen | answer_eot | R | 3210 | 0.0000 | 0.0000 | 0.0741 | 0.9259 | 0.0000 | 0.0000 | 0.3147 | 2880 | 1.0698 | 1.5816 | -0.5118 |
| qwen | answer_eot | P_R | 642 | 0.0000 | 0.0000 | 0.0717 | 0.9283 | 0.0000 | 0.0000 | 0.3172 | 576 | 1.0677 | 1.5816 | -0.5139 |
| qwen | answer_eot | P_D | 642 | 0.0000 | 0.0000 | 0.0016 | 0.9455 | 0.0016 | 0.0514 | 0.3872 | 552 | 1.0018 | 1.5870 | -0.5851 |
| llama | answer | D | 3210 | 0.0000 | 0.0003 | 0.3673 | 0.5682 | 0.0632 | 0.0009 | 0.1737 | 2704 | 1.3861 | 1.6050 | -0.2189 |
| llama | answer | M | 3210 | 0.0003 | 0.0150 | 0.3386 | 0.4953 | 0.1452 | 0.0056 | 0.1800 | 2455 | 1.4334 | 1.6012 | -0.1678 |
| llama | answer | R | 3210 | 0.0016 | 0.0109 | 0.3056 | 0.5025 | 0.1636 | 0.0159 | 0.1550 | 2367 | 1.4039 | 1.6063 | -0.2024 |
| llama | answer | P_R | 642 | 0.0016 | 0.0078 | 0.3676 | 0.5093 | 0.1090 | 0.0047 | 0.1960 | 511 | 1.4344 | 1.5969 | -0.1624 |
| llama | answer | P_D | 642 | 0.0000 | 0.0016 | 0.3723 | 0.5981 | 0.0280 | 0.0000 | 0.1685 | 559 | 1.3846 | 1.5957 | -0.2111 |
| llama | answer_paper_compat | D | 3210 | 0.0000 | 0.0003 | 0.3673 | 0.5682 | 0.0632 | 0.0009 | 0.1737 | 2704 | 1.3861 | 1.6050 | -0.2189 |
| llama | answer_paper_compat | M | 3210 | 0.0003 | 0.0150 | 0.3386 | 0.4953 | 0.1452 | 0.0056 | 0.1800 | 2455 | 1.4334 | 1.6012 | -0.1678 |
| llama | answer_paper_compat | R | 3210 | 0.0016 | 0.0109 | 0.3056 | 0.5025 | 0.1636 | 0.0159 | 0.1550 | 2367 | 1.4039 | 1.6063 | -0.2024 |
| llama | answer_paper_compat | P_R | 642 | 0.0016 | 0.0078 | 0.3676 | 0.5093 | 0.1090 | 0.0047 | 0.1960 | 511 | 1.4344 | 1.5969 | -0.1624 |
| llama | answer_paper_compat | P_D | 642 | 0.0000 | 0.0016 | 0.3723 | 0.5981 | 0.0280 | 0.0000 | 0.1685 | 559 | 1.3846 | 1.5957 | -0.2111 |
| llama | answer_strict | D | 3210 | 0.0000 | 0.0003 | 0.3673 | 0.5682 | 0.0632 | 0.0009 | 0.1737 | 2704 | 1.3861 | 1.6050 | -0.2189 |
| llama | answer_strict | M | 3210 | 0.0003 | 0.0150 | 0.3386 | 0.4953 | 0.1452 | 0.0056 | 0.1800 | 2455 | 1.4334 | 1.6012 | -0.1678 |
| llama | answer_strict | R | 3210 | 0.0016 | 0.0109 | 0.3056 | 0.5025 | 0.1636 | 0.0159 | 0.1550 | 2367 | 1.4039 | 1.6063 | -0.2024 |
| llama | answer_strict | P_R | 642 | 0.0016 | 0.0078 | 0.3676 | 0.5093 | 0.1090 | 0.0047 | 0.1960 | 511 | 1.4344 | 1.5969 | -0.1624 |
| llama | answer_strict | P_D | 642 | 0.0000 | 0.0016 | 0.3723 | 0.5981 | 0.0280 | 0.0000 | 0.1685 | 559 | 1.3846 | 1.5957 | -0.2111 |
| llama | answer_eot | D | 3210 | 0.0000 | 0.0003 | 0.3673 | 0.5682 | 0.0632 | 0.0009 | 0.1737 | 2704 | 1.3861 | 1.6050 | -0.2189 |
| llama | answer_eot | M | 3210 | 0.0003 | 0.0150 | 0.3386 | 0.4953 | 0.1452 | 0.0056 | 0.1800 | 2455 | 1.4334 | 1.6012 | -0.1678 |
| llama | answer_eot | R | 3210 | 0.0016 | 0.0109 | 0.3056 | 0.5025 | 0.1636 | 0.0159 | 0.1550 | 2367 | 1.4039 | 1.6063 | -0.2024 |
| llama | answer_eot | P_R | 642 | 0.0016 | 0.0078 | 0.3676 | 0.5093 | 0.1090 | 0.0047 | 0.1960 | 511 | 1.4344 | 1.5969 | -0.1624 |
| llama | answer_eot | P_D | 642 | 0.0000 | 0.0016 | 0.3723 | 0.5981 | 0.0280 | 0.0000 | 0.1685 | 559 | 1.3846 | 1.5957 | -0.2111 |

| Human n | A | B | C | D | E | F |
| --- | --- | --- | --- | --- | --- | --- |
| 642 | 0.0202 | 0.1324 | 0.1963 | 0.5483 | 0.1012 | 0.0016 |

## Sampling sensitivity

Agreement treats missing as a category. Modal A–D ties favor the lower score. The population SD uses the listed contrast's sample-specific arm MAEs.

| Config | Parser | Arm | n | All agree | Pairwise agreement | Modal n | Modal MAE | Paired contrast | MAE SD |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | D | 642 | 0.8785 | 0.9413 | 561 | 0.5829 | M-D | 0.0048 |
| qwen | answer | D | 642 | 0.8785 | 0.9413 | 561 | 0.5829 | R-D | 0.0055 |
| qwen | answer | M | 642 | 0.8567 | 0.9302 | 575 | 0.5843 | M-D | 0.0117 |
| qwen | answer | M | 642 | 0.8567 | 0.9302 | 575 | 0.5843 | R-M | 0.0088 |
| qwen | answer | R | 642 | 0.9081 | 0.9534 | 572 | 0.6031 | R-M | 0.0048 |
| qwen | answer | R | 642 | 0.9081 | 0.9534 | 572 | 0.6031 | R-D | 0.0074 |
| qwen | answer_paper_compat | D | 642 | 0.8785 | 0.9417 | 562 | 0.5819 | M-D | 0.0050 |
| qwen | answer_paper_compat | D | 642 | 0.8785 | 0.9417 | 562 | 0.5819 | R-D | 0.0054 |
| qwen | answer_paper_compat | M | 642 | 0.8567 | 0.9299 | 575 | 0.5843 | M-D | 0.0119 |
| qwen | answer_paper_compat | M | 642 | 0.8567 | 0.9299 | 575 | 0.5843 | R-M | 0.0096 |
| qwen | answer_paper_compat | R | 642 | 0.9050 | 0.9519 | 574 | 0.6028 | R-M | 0.0048 |
| qwen | answer_paper_compat | R | 642 | 0.9050 | 0.9519 | 574 | 0.6028 | R-D | 0.0077 |
| qwen | answer_strict | D | 642 | 0.9486 | 0.9754 | 564 | 0.5816 | M-D | 0.0046 |
| qwen | answer_strict | D | 642 | 0.9486 | 0.9754 | 564 | 0.5816 | R-D | 0.0029 |
| qwen | answer_strict | M | 642 | 0.8769 | 0.9402 | 576 | 0.5851 | M-D | 0.0086 |
| qwen | answer_strict | M | 642 | 0.8769 | 0.9402 | 576 | 0.5851 | R-M | 0.0088 |
| qwen | answer_strict | R | 642 | 0.9346 | 0.9665 | 576 | 0.6059 | R-M | 0.0057 |
| qwen | answer_strict | R | 642 | 0.9346 | 0.9665 | 576 | 0.6059 | R-D | 0.0060 |
| qwen | answer_eot | D | 642 | 0.9595 | 0.9798 | 564 | 0.5816 | M-D | 0.0024 |
| qwen | answer_eot | D | 642 | 0.9595 | 0.9798 | 564 | 0.5816 | R-D | 0.0021 |
| qwen | answer_eot | M | 642 | 0.8816 | 0.9421 | 576 | 0.5851 | M-D | 0.0087 |
| qwen | answer_eot | M | 642 | 0.8816 | 0.9421 | 576 | 0.5851 | R-M | 0.0085 |
| qwen | answer_eot | R | 642 | 0.9393 | 0.9685 | 576 | 0.6059 | R-M | 0.0054 |
| qwen | answer_eot | R | 642 | 0.9393 | 0.9685 | 576 | 0.6059 | R-D | 0.0054 |
| llama | answer | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | M-D | 0.0209 |
| llama | answer | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | R-D | 0.0174 |
| llama | answer | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | M-D | 0.0232 |
| llama | answer | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | R-M | 0.0272 |
| llama | answer | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-M | 0.0256 |
| llama | answer | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-D | 0.0129 |
| llama | answer_paper_compat | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | M-D | 0.0209 |
| llama | answer_paper_compat | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | R-D | 0.0174 |
| llama | answer_paper_compat | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | M-D | 0.0232 |
| llama | answer_paper_compat | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | R-M | 0.0272 |
| llama | answer_paper_compat | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-M | 0.0256 |
| llama | answer_paper_compat | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-D | 0.0129 |
| llama | answer_strict | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | M-D | 0.0209 |
| llama | answer_strict | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | R-D | 0.0174 |
| llama | answer_strict | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | M-D | 0.0232 |
| llama | answer_strict | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | R-M | 0.0272 |
| llama | answer_strict | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-M | 0.0256 |
| llama | answer_strict | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-D | 0.0129 |
| llama | answer_eot | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | M-D | 0.0209 |
| llama | answer_eot | D | 642 | 0.1262 | 0.5178 | 576 | 0.5990 | R-D | 0.0174 |
| llama | answer_eot | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | M-D | 0.0232 |
| llama | answer_eot | M | 642 | 0.0794 | 0.4338 | 575 | 0.6087 | R-M | 0.0272 |
| llama | answer_eot | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-M | 0.0256 |
| llama | answer_eot | R | 642 | 0.0732 | 0.4226 | 573 | 0.6003 | R-D | 0.0129 |

## Stack drift by scorable set

Coverage and distribution tables also include P_D and P_R.

| Config | Parser | Comparison | Stack | Min n | Max n | MAE |
| --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | D-P_D | new | 540 | 547 | 0.5863 |
| qwen | answer | D-P_D | paper | 552 | 552 | 0.5888 |
| qwen | answer | R-P_R | new | 564 | 566 | 0.5962 |
| qwen | answer | R-P_R | paper | 576 | 576 | 0.5972 |
| qwen | answer_paper_compat | D-P_D | new | 540 | 548 | 0.5861 |
| qwen | answer_paper_compat | D-P_D | paper | 552 | 552 | 0.5888 |
| qwen | answer_paper_compat | R-P_R | new | 564 | 568 | 0.5963 |
| qwen | answer_paper_compat | R-P_R | paper | 576 | 576 | 0.5972 |
| qwen | answer_strict | D-P_D | new | 557 | 560 | 0.5844 |
| qwen | answer_strict | D-P_D | paper | 552 | 552 | 0.5888 |
| qwen | answer_strict | R-P_R | new | 575 | 576 | 0.6027 |
| qwen | answer_strict | R-P_R | paper | 576 | 576 | 0.5972 |
| qwen | answer_eot | D-P_D | new | 558 | 561 | 0.5838 |
| qwen | answer_eot | D-P_D | paper | 552 | 552 | 0.5888 |
| qwen | answer_eot | R-P_R | new | 576 | 576 | 0.6028 |
| qwen | answer_eot | R-P_R | paper | 576 | 576 | 0.5972 |
| llama | answer | D-P_D | new | 533 | 546 | 0.6471 |
| llama | answer | D-P_D | paper | 559 | 559 | 0.6261 |
| llama | answer | R-P_R | new | 461 | 487 | 0.6450 |
| llama | answer | R-P_R | paper | 511 | 511 | 0.6751 |
| llama | answer_paper_compat | D-P_D | new | 533 | 546 | 0.6471 |
| llama | answer_paper_compat | D-P_D | paper | 559 | 559 | 0.6261 |
| llama | answer_paper_compat | R-P_R | new | 461 | 487 | 0.6450 |
| llama | answer_paper_compat | R-P_R | paper | 511 | 511 | 0.6751 |
| llama | answer_strict | D-P_D | new | 533 | 546 | 0.6471 |
| llama | answer_strict | D-P_D | paper | 559 | 559 | 0.6261 |
| llama | answer_strict | R-P_R | new | 461 | 487 | 0.6450 |
| llama | answer_strict | R-P_R | paper | 511 | 511 | 0.6751 |
| llama | answer_eot | D-P_D | new | 533 | 546 | 0.6471 |
| llama | answer_eot | D-P_D | paper | 559 | 559 | 0.6261 |
| llama | answer_eot | R-P_R | new | 461 | 487 | 0.6450 |
| llama | answer_eot | R-P_R | paper | 511 | 511 | 0.6751 |

## Cache agreement

The difference subtracts within-new-stack pairwise agreement from cache agreement.

| Config | Parser | Comparison | Cohort | n | Cache agreement | Internal agreement | Difference | 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | D-P_D | all | 642 | 0.9414 | 0.9413 | 0.0002 | [-0.0101, 0.0095] |
| qwen | answer | D-P_D | eligible | 576 | 0.9490 | 0.9486 | 0.0003 | [-0.0111, 0.0108] |
| qwen | answer | R-P_R | all | 642 | 0.9386 | 0.9534 | -0.0148 | [-0.0265, -0.0042] |
| qwen | answer | R-P_R | eligible | 576 | 0.9444 | 0.9582 | -0.0137 | [-0.0267, -0.0019] |
| qwen | answer_paper_compat | D-P_D | all | 642 | 0.9421 | 0.9417 | 0.0003 | [-0.0100, 0.0094] |
| qwen | answer_paper_compat | D-P_D | eligible | 576 | 0.9493 | 0.9486 | 0.0007 | [-0.0108, 0.0108] |
| qwen | answer_paper_compat | R-P_R | all | 642 | 0.9393 | 0.9519 | -0.0126 | [-0.0237, -0.0025] |
| qwen | answer_paper_compat | R-P_R | eligible | 576 | 0.9451 | 0.9564 | -0.0113 | [-0.0236, 0.0000] |
| qwen | answer_strict | D-P_D | all | 642 | 0.9679 | 0.9754 | -0.0075 | [-0.0159, -0.0003] |
| qwen | answer_strict | D-P_D | eligible | 576 | 0.9733 | 0.9795 | -0.0062 | [-0.0156, 0.0017] |
| qwen | answer_strict | R-P_R | all | 642 | 0.9576 | 0.9665 | -0.0089 | [-0.0185, -0.0005] |
| qwen | answer_strict | R-P_R | eligible | 576 | 0.9628 | 0.9707 | -0.0078 | [-0.0186, 0.0016] |
| qwen | answer_eot | D-P_D | all | 642 | 0.9701 | 0.9798 | -0.0097 | [-0.0178, -0.0028] |
| qwen | answer_eot | D-P_D | eligible | 576 | 0.9753 | 0.9837 | -0.0083 | [-0.0174, -0.0007] |
| qwen | answer_eot | R-P_R | all | 642 | 0.9589 | 0.9685 | -0.0097 | [-0.0193, -0.0012] |
| qwen | answer_eot | R-P_R | eligible | 576 | 0.9639 | 0.9722 | -0.0083 | [-0.0191, 0.0010] |
| llama | answer | D-P_D | all | 642 | 0.5249 | 0.5178 | 0.0072 | [-0.0134, 0.0268] |
| llama | answer | D-P_D | eligible | 576 | 0.5191 | 0.5151 | 0.0040 | [-0.0189, 0.0259] |
| llama | answer | R-P_R | all | 642 | 0.4324 | 0.4226 | 0.0098 | [-0.0112, 0.0305] |
| llama | answer | R-P_R | eligible | 576 | 0.4313 | 0.4240 | 0.0073 | [-0.0161, 0.0304] |
| llama | answer_paper_compat | D-P_D | all | 642 | 0.5249 | 0.5178 | 0.0072 | [-0.0134, 0.0268] |
| llama | answer_paper_compat | D-P_D | eligible | 576 | 0.5191 | 0.5151 | 0.0040 | [-0.0189, 0.0259] |
| llama | answer_paper_compat | R-P_R | all | 642 | 0.4324 | 0.4226 | 0.0098 | [-0.0112, 0.0305] |
| llama | answer_paper_compat | R-P_R | eligible | 576 | 0.4313 | 0.4240 | 0.0073 | [-0.0161, 0.0304] |
| llama | answer_strict | D-P_D | all | 642 | 0.5249 | 0.5178 | 0.0072 | [-0.0134, 0.0268] |
| llama | answer_strict | D-P_D | eligible | 576 | 0.5191 | 0.5151 | 0.0040 | [-0.0189, 0.0259] |
| llama | answer_strict | R-P_R | all | 642 | 0.4324 | 0.4226 | 0.0098 | [-0.0112, 0.0305] |
| llama | answer_strict | R-P_R | eligible | 576 | 0.4313 | 0.4240 | 0.0073 | [-0.0161, 0.0304] |
| llama | answer_eot | D-P_D | all | 642 | 0.5249 | 0.5178 | 0.0072 | [-0.0134, 0.0268] |
| llama | answer_eot | D-P_D | eligible | 576 | 0.5191 | 0.5151 | 0.0040 | [-0.0189, 0.0259] |
| llama | answer_eot | R-P_R | all | 642 | 0.4324 | 0.4226 | 0.0098 | [-0.0112, 0.0305] |
| llama | answer_eot | R-P_R | eligible | 576 | 0.4313 | 0.4240 | 0.0073 | [-0.0161, 0.0304] |

## Alignment-bug strata and placebo

Within-group paired MAE comparisons are R − M.

| Config | Parser | Group | Group n | Eligible n | Min n | Max n | MAE R | MAE M | Δ MAE | 95% CI |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | answer | identical | 30 | 22 | 22 | 22 | 0.6909 | 0.7273 | -0.0364 | [-0.1259, 0.0286] |
| qwen | answer | different_persona | 612 | 554 | 531 | 537 | 0.5912 | 0.5688 | 0.0225 | [-0.0075, 0.0519] |
| qwen | answer | gender_agree | 312 | 277 | 265 | 268 | 0.5815 | 0.5507 | 0.0308 | [-0.0052, 0.0674] |
| qwen | answer | gender_disagree | 312 | 283 | 272 | 275 | 0.6055 | 0.6012 | 0.0044 | [-0.0414, 0.0493] |
| qwen | answer | gender_undetermined | 18 | 16 | 15 | 16 | 0.6467 | 0.5308 | 0.1158 | [-0.0857, 0.3294] |
| qwen | answer | age_agree | 195 | 180 | 171 | 174 | 0.6289 | 0.5803 | 0.0486 | [-0.0097, 0.1075] |
| qwen | answer | age_disagree | 431 | 384 | 367 | 376 | 0.5879 | 0.5793 | 0.0086 | [-0.0244, 0.0419] |
| qwen | answer | age_undetermined | 16 | 12 | 12 | 12 | 0.3333 | 0.3667 | -0.0333 | [-0.1091, 0.0000] |
| qwen | answer_paper_compat | identical | 30 | 22 | 22 | 22 | 0.6909 | 0.7273 | -0.0364 | [-0.1259, 0.0286] |
| qwen | answer_paper_compat | different_persona | 612 | 554 | 532 | 539 | 0.5912 | 0.5691 | 0.0221 | [-0.0079, 0.0516] |
| qwen | answer_paper_compat | gender_agree | 312 | 277 | 266 | 268 | 0.5817 | 0.5510 | 0.0307 | [-0.0053, 0.0674] |
| qwen | answer_paper_compat | gender_disagree | 312 | 283 | 272 | 277 | 0.6052 | 0.6016 | 0.0037 | [-0.0421, 0.0485] |
| qwen | answer_paper_compat | gender_undetermined | 18 | 16 | 15 | 16 | 0.6467 | 0.5308 | 0.1158 | [-0.0857, 0.3294] |
| qwen | answer_paper_compat | age_agree | 195 | 180 | 171 | 175 | 0.6285 | 0.5789 | 0.0496 | [-0.0090, 0.1087] |
| qwen | answer_paper_compat | age_disagree | 431 | 384 | 368 | 378 | 0.5880 | 0.5804 | 0.0075 | [-0.0254, 0.0409] |
| qwen | answer_paper_compat | age_undetermined | 16 | 12 | 12 | 12 | 0.3333 | 0.3667 | -0.0333 | [-0.1091, 0.0000] |
| qwen | answer_strict | identical | 30 | 22 | 22 | 22 | 0.6909 | 0.7273 | -0.0364 | [-0.1259, 0.0286] |
| qwen | answer_strict | different_persona | 612 | 554 | 551 | 553 | 0.5972 | 0.5747 | 0.0225 | [-0.0061, 0.0514] |
| qwen | answer_strict | gender_agree | 312 | 277 | 274 | 276 | 0.5836 | 0.5552 | 0.0283 | [-0.0069, 0.0643] |
| qwen | answer_strict | gender_disagree | 312 | 283 | 282 | 283 | 0.6150 | 0.6079 | 0.0071 | [-0.0375, 0.0507] |
| qwen | answer_strict | gender_undetermined | 18 | 16 | 15 | 16 | 0.6467 | 0.5308 | 0.1158 | [-0.0857, 0.3294] |
| qwen | answer_strict | age_agree | 195 | 180 | 178 | 180 | 0.6282 | 0.5823 | 0.0459 | [-0.0114, 0.1033] |
| qwen | answer_strict | age_disagree | 431 | 384 | 381 | 384 | 0.5964 | 0.5864 | 0.0099 | [-0.0227, 0.0428] |
| qwen | answer_strict | age_undetermined | 16 | 12 | 12 | 12 | 0.3333 | 0.3667 | -0.0333 | [-0.1091, 0.0000] |
| qwen | answer_eot | identical | 30 | 22 | 22 | 22 | 0.6909 | 0.7273 | -0.0364 | [-0.1259, 0.0286] |
| qwen | answer_eot | different_persona | 612 | 554 | 552 | 553 | 0.5977 | 0.5753 | 0.0224 | [-0.0062, 0.0513] |
| qwen | answer_eot | gender_agree | 312 | 277 | 276 | 277 | 0.5836 | 0.5561 | 0.0275 | [-0.0077, 0.0635] |
| qwen | answer_eot | gender_disagree | 312 | 283 | 282 | 283 | 0.6160 | 0.6082 | 0.0078 | [-0.0369, 0.0514] |
| qwen | answer_eot | gender_undetermined | 18 | 16 | 15 | 16 | 0.6467 | 0.5308 | 0.1158 | [-0.0857, 0.3294] |
| qwen | answer_eot | age_agree | 195 | 180 | 179 | 180 | 0.6283 | 0.5837 | 0.0446 | [-0.0128, 0.1022] |
| qwen | answer_eot | age_disagree | 431 | 384 | 383 | 384 | 0.5970 | 0.5865 | 0.0104 | [-0.0224, 0.0434] |
| qwen | answer_eot | age_undetermined | 16 | 12 | 12 | 12 | 0.3333 | 0.3667 | -0.0333 | [-0.1091, 0.0000] |
| llama | answer | identical | 30 | 22 | 15 | 20 | 0.6284 | 0.7110 | -0.0826 | [-0.2099, 0.0367] |
| llama | answer | different_persona | 612 | 554 | 380 | 400 | 0.6500 | 0.6391 | 0.0109 | [-0.0243, 0.0464] |
| llama | answer | gender_agree | 312 | 277 | 184 | 201 | 0.6415 | 0.6348 | 0.0067 | [-0.0431, 0.0563] |
| llama | answer | gender_disagree | 312 | 283 | 189 | 209 | 0.6537 | 0.6484 | 0.0054 | [-0.0448, 0.0549] |
| llama | answer | gender_undetermined | 18 | 16 | 10 | 14 | 0.6908 | 0.6539 | 0.0368 | [-0.1457, 0.2125] |
| llama | answer | age_agree | 195 | 180 | 123 | 137 | 0.6591 | 0.6930 | -0.0338 | [-0.0966, 0.0277] |
| llama | answer | age_disagree | 431 | 384 | 257 | 276 | 0.6519 | 0.6231 | 0.0288 | [-0.0130, 0.0715] |
| llama | answer | age_undetermined | 16 | 12 | 6 | 10 | 0.3589 | 0.4661 | -0.1072 | [-0.3050, 0.1257] |
| llama | answer_paper_compat | identical | 30 | 22 | 15 | 20 | 0.6284 | 0.7110 | -0.0826 | [-0.2099, 0.0367] |
| llama | answer_paper_compat | different_persona | 612 | 554 | 380 | 400 | 0.6500 | 0.6391 | 0.0109 | [-0.0243, 0.0464] |
| llama | answer_paper_compat | gender_agree | 312 | 277 | 184 | 201 | 0.6415 | 0.6348 | 0.0067 | [-0.0431, 0.0563] |
| llama | answer_paper_compat | gender_disagree | 312 | 283 | 189 | 209 | 0.6537 | 0.6484 | 0.0054 | [-0.0448, 0.0549] |
| llama | answer_paper_compat | gender_undetermined | 18 | 16 | 10 | 14 | 0.6908 | 0.6539 | 0.0368 | [-0.1457, 0.2125] |
| llama | answer_paper_compat | age_agree | 195 | 180 | 123 | 137 | 0.6591 | 0.6930 | -0.0338 | [-0.0966, 0.0277] |
| llama | answer_paper_compat | age_disagree | 431 | 384 | 257 | 276 | 0.6519 | 0.6231 | 0.0288 | [-0.0130, 0.0715] |
| llama | answer_paper_compat | age_undetermined | 16 | 12 | 6 | 10 | 0.3589 | 0.4661 | -0.1072 | [-0.3050, 0.1257] |
| llama | answer_strict | identical | 30 | 22 | 15 | 20 | 0.6284 | 0.7110 | -0.0826 | [-0.2099, 0.0367] |
| llama | answer_strict | different_persona | 612 | 554 | 380 | 400 | 0.6500 | 0.6391 | 0.0109 | [-0.0243, 0.0464] |
| llama | answer_strict | gender_agree | 312 | 277 | 184 | 201 | 0.6415 | 0.6348 | 0.0067 | [-0.0431, 0.0563] |
| llama | answer_strict | gender_disagree | 312 | 283 | 189 | 209 | 0.6537 | 0.6484 | 0.0054 | [-0.0448, 0.0549] |
| llama | answer_strict | gender_undetermined | 18 | 16 | 10 | 14 | 0.6908 | 0.6539 | 0.0368 | [-0.1457, 0.2125] |
| llama | answer_strict | age_agree | 195 | 180 | 123 | 137 | 0.6591 | 0.6930 | -0.0338 | [-0.0966, 0.0277] |
| llama | answer_strict | age_disagree | 431 | 384 | 257 | 276 | 0.6519 | 0.6231 | 0.0288 | [-0.0130, 0.0715] |
| llama | answer_strict | age_undetermined | 16 | 12 | 6 | 10 | 0.3589 | 0.4661 | -0.1072 | [-0.3050, 0.1257] |
| llama | answer_eot | identical | 30 | 22 | 15 | 20 | 0.6284 | 0.7110 | -0.0826 | [-0.2099, 0.0367] |
| llama | answer_eot | different_persona | 612 | 554 | 380 | 400 | 0.6500 | 0.6391 | 0.0109 | [-0.0243, 0.0464] |
| llama | answer_eot | gender_agree | 312 | 277 | 184 | 201 | 0.6415 | 0.6348 | 0.0067 | [-0.0431, 0.0563] |
| llama | answer_eot | gender_disagree | 312 | 283 | 189 | 209 | 0.6537 | 0.6484 | 0.0054 | [-0.0448, 0.0549] |
| llama | answer_eot | gender_undetermined | 18 | 16 | 10 | 14 | 0.6908 | 0.6539 | 0.0368 | [-0.1457, 0.2125] |
| llama | answer_eot | age_agree | 195 | 180 | 123 | 137 | 0.6591 | 0.6930 | -0.0338 | [-0.0966, 0.0277] |
| llama | answer_eot | age_disagree | 431 | 384 | 257 | 276 | 0.6519 | 0.6231 | 0.0288 | [-0.0130, 0.0715] |
| llama | answer_eot | age_undetermined | 16 | 12 | 6 | 10 | 0.3589 | 0.4661 | -0.1072 | [-0.3050, 0.1257] |
