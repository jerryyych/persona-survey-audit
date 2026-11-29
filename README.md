# Persona prompting and individual survey prediction

An independent audit of the predictions released with Krsteski et al., [*Valid Survey Simulations with Limited Human Data*](https://aclanthology.org/2026.acl-long.498/) (ACL 2026). The audit asks whether adding a prose persona to a structured respondent profile improves **individual-level** survey prediction. It also asks how much the observed error differences depend on matching predictions to the right respondents. The paper itself focuses on rectified estimates of survey means.

**[Read the technical brief (PDF, 4 pages)](output/pdf/Technical_Brief.pdf)**

## Findings

1. **NHANES rankings come mainly from the prediction distributions.** On daily energy intake, persona prompting lowered MAE for Llama and Mistral and raised it for GPT-4o-mini and Qwen. All four rankings persist after uniformly reassigning each prompt's predictions across respondents (exact expectation). Restoring the true respondent links shifts persona − demo MAE by only 26–95 kcal. Every model does worse than a held-out Day 1 quartile median (about 570 kcal). [Figure](output/pdf/NHANES_Reassignment.pdf) · [Table](output/Supporting_Table.csv)
2. **ATP1 persona gains depend partly on respondent matching.** Observed gains of 0.05–0.26 points shrink for every model after reassignment within age × income groups. For Qwen the gain disappears. A held-out age × income median beats both prompts for all four models.
3. **The released ATP2 personas are misaligned, but fixing them does not change the result.** ATP2 personas are copied from ATP1 by row position, not respondent ID. Only 30 of 642 are attached to the right respondent, and in 328 cases the donor's gender differs. In a re-run of Qwen2.5-7B and Llama-3.1-8B with matched personas (3 arms × 5 samples), matched persona − demo MAE is −0.002 [−0.028, 0.023] and −0.008 [−0.040, 0.024]. Matched personas carry respondent-specific signal, but a wider prediction distribution cancels it under MAE. Every arm (0.58–0.66) loses to a party-median baseline (0.39). [atp2_rerun/](atp2_rerun/README.md)
4. **The paper's NHANES Table 5 cannot be reproduced and contradicts its Table 8.** The released caches reproduce all 14 Table 8 bias cells. Table 8's biases imply macro MAE ≥ 1,547 kcal for demo-only, against 1,257.2 printed in Table 5, and no convention among 758,016 tested fits Table 5. A separate nutrient-lookup defect mis-maps 8.9% of predicted energy. Correcting it halves the macro persona advantage (−109 → −52 kcal) and leaves per-model signs unchanged. [nhanes_reconciliation/](nhanes_reconciliation/README.md)

**Scope.** The usable comparisons cover two ATP items and one dietary target, mostly with one cached output per condition. The audit establishes these properties of the released predictions. It does not settle whether correctly matched personal history adds predictive value beyond the full structured profile.

## Repository layout

| Path | Contents |
| --- | --- |
| `output/pdf/Technical_Brief.pdf` | Technical brief covering all results |
| `output/pdf/NHANES_Reassignment.pdf`, `output/Supporting_Table.csv` | Figure 1 and Table 1 of the brief |
| `audit_persona_predictions.py` → `Persona_Prediction_Audit.json` | Main audit: 12 task × model paired comparisons, reassignment, held-out baselines, provenance checks |
| `build_portfolio.py` | Builds the brief, figure and table from the audit JSON |
| [`atp2_rerun/`](atp2_rerun/README.md) | ATP2 re-run with matched personas: raw model outputs, analysis, fidelity spec, code and tests |
| [`nhanes_reconciliation/`](nhanes_reconciliation/README.md) | Table 5 reconciliation and energy-mapping audit: checks, code and tests |

## Reproduce

All analyses read the upstream release at a pinned revision. Clone it into this directory:

```bash
git clone https://github.com/skrsteski/survey-simulations.git survey-simulations
git -C survey-simulations checkout d0926093b57b373760679c4b6d7ef01d4447c387
```

**Main audit and brief (CPU only, no credentials).** The audit reads `survey-simulations/datasets/{nhanes,atp1,atp2}/data/human_test.csv` and the cached predictions under `outputs/simulated_data/`. Verified with Python 3.12.

```bash
python -m pip install numpy==2.3.5 pandas==3.0.1 reportlab==4.4.9
python audit_persona_predictions.py    # writes Persona_Prediction_Audit.json
python build_portfolio.py              # writes output/
```

Both commands regenerate the committed files byte for byte. Figure 1 uses `delta_mae` and `delta_shuffled_mae` from the JSON, both defined as persona minus demo MAE.

**Follow-up studies.** Each folder has its own pinned `requirements.txt` and instructions. The ATP2 analysis re-runs offline from the committed raw outputs: see [atp2_rerun/README.md](atp2_rerun/README.md). The NHANES reconciliation downloads public USDA and CDC files with checksum verification: see [nhanes_reconciliation/README.md](nhanes_reconciliation/README.md).

The upstream `reproduce.py` evaluates the paper's main population-estimation table and is separate from this audit ([upstream instructions](https://github.com/skrsteski/survey-simulations#reproducibility)).

## Open questions

- **Mistral-7B-Instruct-v0.3 ATP2 re-run.** The requests are built, but the provider served the model incorrectly. An HF Inference Endpoint (bf16) is the planned fallback.
- **Rectification.** Does the ATP2 persona bug or the large NHANES bias change the paper's PPI/DSL rectified estimates and effective-sample-size gains?
- **Incremental value of history.** Does a persona prediction add held-out value over a baseline that uses the full structured profile? Answering this needs the original ATP1 persona input histories, so that raw history can be compared with its summary.

## Notes

- **License.** The code and documentation in this repository are released under the [MIT License](LICENSE).
- **Data and licences.** Upstream data and caches come from [skrsteski/survey-simulations](https://github.com/skrsteski/survey-simulations) (MIT licence) and are not redistributed here. USDA FNDDS and CDC NHANES files are public and are fetched by script. `atp2_rerun/raw/` contains model outputs generated for this audit.
- **Tools.** Analysis code and reports for the two follow-up studies were written with AI coding assistants (Claude and Codex), with independent re-computation of the headline numbers at each step. The process record (plans, task specifications, logs) is kept in each study folder.
