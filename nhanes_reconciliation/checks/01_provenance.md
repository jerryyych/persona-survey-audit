# NHANES Table 5 provenance

The four individual MAEs appear in the first public preprint and carry over digit-for-digit into the second preprint and the ACL edition. Every unrectified NHANES model-by-method bias in Table 8 changed for ACL. Table 2's NHANES entries stayed fixed. This establishes carryover of Table 5 alongside a revision to Table 8. The source run and the computation that produced the MAEs remain unverified. [arXiv v1](https://arxiv.org/pdf/2510.11408v1), [arXiv v2](https://arxiv.org/pdf/2510.11408v2), [ACL paper](https://aclanthology.org/2026.acl-long.498.pdf)

## Versions and individual MAE

The arXiv submission history lists v1 on 13 October 2025 and v2 on 18 October 2025. The ACL Anthology entry lists the July 2026 proceedings PDF and a reproducibility checklist. It lists no erratum, correction, or replacement PDF. The downloaded ACL PDF has the same SHA-256 hash as the workspace's reference copy. [arXiv submission history](https://arxiv.org/abs/2510.11408), [ACL Anthology entry](https://aclanthology.org/2026.acl-long.498/)

| Edition | Table 5 location | Demo-only | Persona-guided | Domain-FT | SubPOP-FT | n and models in Table 5 |
|---|---|---:|---:|---:|---:|---|
| arXiv v1 | PDF p. 14 | 1257.2 | 1417.5 | 815.0 | 920.1 | Unreported |
| arXiv v2 | PDF p. 14 | 1257.2 | 1417.5 | 815.0 | 920.1 | Unreported |
| ACL 2026 | PDF p. 14, proceedings p. 10900 | 1257.2 | 1417.5 | 815.0 | 920.1 | Unreported |

All three §A.1 sections describe MAE in kcal between each respondent's observed and synthetic scalar outcomes at the final NHANES wave. They do not specify model aggregation, respondent selection, missing values, duplicate handling, or any outlier filter or cap. All three §B.2 sections describe a deterministic mapping from the simulated foods and reported grams to daily kcal using FNDDS densities. [arXiv v1, §§A.1 and B.2](https://arxiv.org/pdf/2510.11408v1), [arXiv v2, §§A.1 and B.2](https://arxiv.org/pdf/2510.11408v2), [ACL, §§A.1 and B.2](https://aclanthology.org/2026.acl-long.498.pdf)

Section 4 in all editions names GPT-4o-mini, Llama 3.1 8B, Mistral v0.3 7B and Qwen2.5 8B. ACL §B.4 names the Qwen fine-tuning checkpoint as Qwen2.5-7B-Instruct. Table 8 lists both prompting methods for GPT-4o-mini and all four methods for each open-weight model. Table 1 and §4 give the NHANES mean as 1,766 kcal in all editions. Equation 4 defines θ as the human population mean and gives no separate numeric Table 8 denominator. The released test data give 1,765.938 kcal when dropping the 43 blanks and 1,755.132 kcal when scoring them as zero. The saved ACL evaluator result uses a different θ whenever a cell's paired respondent set has a different human mean. The preprint denominators cannot be inferred uniquely from the printed biases. [arXiv v1](https://arxiv.org/pdf/2510.11408v1), [arXiv v2](https://arxiv.org/pdf/2510.11408v2), [ACL](https://aclanthology.org/2026.acl-long.498.pdf), [released-cache fingerprint](01_fingerprint.csv)

## Table 2 NHANES entries

All three editions print the same numbers below. Table 2 is on PDF p. 6 in both arXiv versions and PDF p. 7 (proceedings p. 10893) in ACL. Each cell shows bias % / ESS gain %. The dagger denotes an unreported ESS gain. [arXiv v1](https://arxiv.org/pdf/2510.11408v1), [arXiv v2](https://arxiv.org/pdf/2510.11408v2), [ACL](https://aclanthology.org/2026.acl-long.498.pdf)

| Synthesis | Unrectified | Rectified λ=1 | Rectified optimized λ |
|---|---:|---:|---:|
| Previous-day baseline | 7.61 / † | — | — |
| Demo-only | 88.10 / † | 13.38 / −50.51 | 1.75 / 6.07 |
| Persona-guided | 82.08 / † | 12.32 / −60.61 | 3.99 / 14.19 |
| Domain-FT | 7.03 / † | 9.41 / −32.95 | 3.33 / 2.81 |
| SubPOP-FT | 180.78 / † | 37.57 / −72.91 | 3.23 / 1.28 |

## Table 8 NHANES entries

Both arXiv versions have the same Table 8 (PDF p. 16). The ACL table is on PDF p. 16 (proceedings p. 10902). Unrectified columns show bias % with ESS unreported. Rectified columns show bias % / ESS gain %. The ACL caption adds that the per-model metrics use 100 bootstrap splits with seed 0 and may differ slightly from Table 2. [arXiv v1](https://arxiv.org/pdf/2510.11408v1), [arXiv v2](https://arxiv.org/pdf/2510.11408v2), [ACL](https://aclanthology.org/2026.acl-long.498.pdf)

| Model | Method | arXiv unrectified | ACL unrectified | arXiv optimized λ | ACL optimized λ | arXiv λ=1 | ACL λ=1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Previous-day baseline | — | 7.51 | 7.49 | — | — | — | — |
| GPT-4o-mini | Demo-only | 18.11 | 18.12 | 4.50 / 4.8 | 3.65 / 10.2 | 5.18 / −30.9 | 4.19 / −18.9 |
| GPT-4o-mini | Persona-guided | 16.77 | 16.85 | 0.48 / 22.4 | 3.68 / 17.8 | 7.59 / −41.0 | 4.73 / −28.6 |
| Llama | Demo-only | 213.77 | 213.84 | 4.48 / 9.5 | 3.65 / 7.4 | 20.87 / −87.8 | 11.05 / −86.5 |
| Llama | Persona-guided | 186.24 | 186.06 | 10.03 / 15.2 | 3.31 / 10.4 | 35.25 / −84.6 | 12.46 / −88.7 |
| Llama | Domain-FT | 9.22 | 9.15 | 4.01 / 5.4 | 3.89 / 5.5 | 12.67 / −19.9 | 4.80 / −22.5 |
| Llama | SubPOP-FT | 165.42 | 165.58 | 2.43 / 1.0 | 3.91 / 2.7 | 20.09 / −85.8 | 9.03 / −80.9 |
| Mistral | Demo-only | 108.27 | 108.34 | 11.99 / 5.4 | 3.62 / 3.6 | 20.80 / −57.8 | 8.88 / −75.4 |
| Mistral | Persona-guided | 90.15 | 90.14 | 3.08 / 25.7 | 3.62 / 11.4 | 3.39 / −68.0 | 8.22 / −74.2 |
| Mistral | Domain-FT | 2.74 | 2.75 | 9.97 / 1.0 | 3.35 / 1.4 | 13.26 / −62.9 | 4.69 / −64.3 |
| Mistral | SubPOP-FT | 359.05 | 359.66 | 7.31 / 1.0 | 3.69 / 1.4 | 90.98 / −98.5 | 39.19 / −98.7 |
| Qwen | Demo-only | 11.93 | 11.90 | 9.83 / 3.8 | 3.67 / 6.9 | 6.69 / −35.9 | 5.10 / −40.5 |
| Qwen | Persona-guided | 35.12 | 35.10 | 3.84 / 3.1 | 4.13 / 4.9 | 3.07 / −44.4 | 8.20 / −39.4 |
| Qwen | Domain-FT | 9.21 | 9.14 | 4.75 / 1.6 | 3.95 / 6.5 | 2.30 / −34.1 | 4.52 / −14.7 |
| Qwen | SubPOP-FT | 17.76 | 17.75 | 1.35 / 1.8 | 4.13 / 2.5 | 1.65 / −38.9 | 5.21 / −39.9 |

The equal-weight means of the printed Table 8 values give the following comparison with Table 2. This corrects the arithmetic description in PLAN §1. [arXiv v1](https://arxiv.org/pdf/2510.11408v1), [arXiv v2](https://arxiv.org/pdf/2510.11408v2), [ACL](https://aclanthology.org/2026.acl-long.498.pdf)

| Method | Table 2 bias % | arXiv Table 8 mean % | ACL Table 8 mean % |
|---|---:|---:|---:|
| Demo-only | 88.10 | 88.0200 | 88.0500 |
| Persona-guided | 82.08 | 82.0700 | 82.0375 |
| Domain-FT | 7.03 | 7.0567 | 7.0133 |
| SubPOP-FT | 180.78 | 180.7433 | 180.9967 |

## Evidence from the release

The saved evaluator results reproduce every rounded ACL Table 8 unrectified NHANES bias, including the previous-day baseline. The released predictions reproduce all saved denominators and sample sizes, and their means differ from the saved prediction means by at most 1.011 kcal. The repository documents partial regeneration after a storage loss and gives no cell-level regeneration manifest. The local Git history contains a single revision of the NHANES predictions and saved evaluator output, the initial release. On the saved ACL respondent pairs, the mean absolute signed model biases imply a 3,215.3 kcal lower bound for the SubPOP-FT macro MAE. The preprint's Mistral SubPOP-FT bias of 359.05% would by itself contribute more than 2,100 kcal to a three-model macro MAE computed on the same pairs if its θ were near 1,766 kcal. [Fingerprint and specification search](01_spec_search.md)

The public record supports a carried-over Table 5. An earlier cache or a different undocumented calculation could have produced its values. The arXiv versions, ACL paper and released evaluator outputs provide no MAE calculation artifact that identifies which occurred.
