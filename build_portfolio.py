"""Build the technical brief, figure, and table from the audit JSON."""

import csv
import json
from pathlib import Path

import reportlab
from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
PDF_DIR = OUTPUT / "pdf"
TITLE = "Persona prompting in survey prediction"
PAPER = "https://aclanthology.org/2026.acl-long.498/"
RELEASE = "https://github.com/skrsteski/survey-simulations"
INK = colors.HexColor("#172735")
MUTED = colors.HexColor("#475A6A")
GRID = colors.HexColor("#D9E2E9")
BLUE = colors.HexColor("#005D88")
ORANGE = colors.HexColor("#A14E1B")
PALE = colors.HexColor("#F4F7F9")
MODEL_LABELS = {"gpt4o-mini": "GPT-4o-mini", "llama": "Llama", "mistral": "Mistral", "qwen": "Qwen"}
TASK_LABELS = {"nhanes": "NHANES", "atp1": "ATP1", "atp2": "ATP2"}
TASK_ORDER = tuple(TASK_LABELS)

BODY = ParagraphStyle("Body", fontName="Helvetica", fontSize=11, leading=15.5,
                      textColor=INK, spaceAfter=10)
TITLE_STYLE = ParagraphStyle("Title", parent=BODY, fontName="Helvetica-Bold",
                             fontSize=25, leading=30, textColor=colors.black, spaceAfter=13)
HEADING = ParagraphStyle("Heading", parent=BODY, fontName="Helvetica-Bold",
                        fontSize=15, leading=19, textColor=colors.black,
                        spaceBefore=10, spaceAfter=6, keepWithNext=True)
LEAD = ParagraphStyle("Lead", parent=BODY, fontSize=12, leading=17, spaceAfter=12)
NOTE = ParagraphStyle("Note", parent=BODY, fontSize=9.2, leading=13,
                      textColor=MUTED, spaceAfter=8)
CAPTION = ParagraphStyle("Caption", parent=NOTE, spaceAfter=7, keepWithNext=True)


def draw_chart(rows):
    """Place both MAE contrasts on a common, zero-centered interpretation axis."""
    chart = Drawing(504, 229)
    left, right = 84, 488
    lower, upper = -515, 345

    def x(value):
        return left + (value - lower) / (upper - lower) * (right - left)

    def label(px, py, content, size=9, color=MUTED, bold=False, anchor="start"):
        chart.add(String(px, py, content, fontName="Helvetica-Bold" if bold else "Helvetica",
                         fontSize=size, fillColor=color, textAnchor=anchor))

    chart.add(Circle(left + 3, 216, 3.7, fillColor=BLUE, strokeColor=None))
    label(left + 13, 213, "Observed pairing", color=INK)
    chart.add(Rect(left + 117, 212.3, 7.4, 7.4, fillColor=colors.white, strokeColor=ORANGE))
    label(left + 132, 213, "Expected after reassignment", color=INK)
    label((left + x(0)) / 2, 190, "Lower MAE with persona", color=INK, anchor="middle")
    label((x(0) + right) / 2, 190, "Lower MAE with demo only", color=INK, anchor="middle")

    for tick in range(-500, 301, 100):
        px = x(tick)
        chart.add(Line(px, 43, px, 180, strokeColor=MUTED if tick == 0 else GRID,
                       strokeWidth=1.05 if tick == 0 else 0.55))
        label(px, 28, f"{tick:+d}" if tick else "0", anchor="middle")
    chart.add(Line(left, 43, right, 43, strokeColor=GRID, strokeWidth=0.65))
    label((left + right) / 2, 8, "Persona MAE minus demo-only MAE (kcal)",
          size=10, color=INK, bold=True, anchor="middle")

    for row, y in zip(rows, [165, 133, 101, 69], strict=True):
        observed = row["delta_mae"]
        reassigned = row["delta_shuffled_mae"]
        label(0, y - 3, MODEL_LABELS[row["model"]], size=10, color=INK, bold=True)
        chart.add(Line(x(observed), y, x(reassigned), y, strokeColor=MUTED, strokeWidth=0.8))
        chart.add(Circle(x(observed), y, 4.1, fillColor=BLUE, strokeColor=None))
        chart.add(Rect(x(reassigned) - 3.65, y - 3.65, 7.3, 7.3, fillColor=colors.white,
                       strokeColor=ORANGE, strokeWidth=1.2))
        label(x(observed), y + 8, f"{observed:+.0f}", color=BLUE, bold=True, anchor="middle")
        label(x(reassigned), y - 15, f"{reassigned:+.0f}", color=ORANGE, bold=True, anchor="middle")
    return chart


FIGURE_NOTE = (
    "Points compare the observed difference with the exact expected difference under uniform "
    "reassignment within each model's paired sample. Values are rounded to the nearest kcal."
)


def write_figure(chart):
    doc = SimpleDocTemplate(str(PDF_DIR / "NHANES_Reassignment.pdf"), pagesize=(556, 372),
                            leftMargin=20, rightMargin=20, topMargin=17, bottomMargin=17,
                            title="NHANES MAE before and after reassignment", invariant=1)
    title = ParagraphStyle("FigureTitle", parent=HEADING, spaceBefore=0, fontSize=16)
    doc.build([
        Paragraph("NHANES MAE before and after reassignment", title),
        Spacer(1, 4), chart, Spacer(1, 8),
        Paragraph(FIGURE_NOTE, NOTE),
        Paragraph(f'Follow-up audit of cached predictions released by <link href="{RELEASE}">'
                  "Krsteski et al.</link> at revision d092609.", NOTE),
    ])


def table_records(comparisons):
    for task in TASK_ORDER:
        for model, label in MODEL_LABELS.items():
            row = comparisons[task, model]
            yield {
                "task": TASK_LABELS[task],
                "model": label,
                "mae_unit": "kcal" if task == "nhanes" else "ordinal points",
                "eligible_n": row["eligible_n"],
                "paired_n": row["paired_n"],
                "persona_valid_n": row["valid_predictions"]["concept_guided"],
                "demo_valid_n": row["valid_predictions"]["silicon_sampling"],
                "persona_mae": row["mae"]["concept_guided"],
                "demo_mae": row["mae"]["silicon_sampling"],
                "cv_pooled_median_mae": row["cv_population_median_mae"],
                "cv_group_median_mae": row["cv_group_median_mae"],
                "day1_benchmark_mae": row["mae_on_upstream_baseline_subset"].get("previous_day"),
                "day1_benchmark_n": row["upstream_baseline_paired_n"] if task == "nhanes" else None,
            }


def write_table(records):
    with (OUTPUT / "Supporting_Table.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def format_table(records):
    header = ParagraphStyle("TableHeader", fontName="Helvetica-Bold", fontSize=8,
                            leading=10.5, textColor=colors.white)
    centered = ParagraphStyle("NumericHeader", parent=header, alignment=2)
    cell_note = ParagraphStyle("CellNote", fontName="Helvetica", fontSize=8.4,
                               leading=10.1, textColor=INK, alignment=2)
    headings = ["Task", "Model", "Paired<br/>n", "Valid n<br/>P / D", "Persona<br/>MAE",
                "Demo<br/>MAE", "Pooled<br/>median", "Group<br/>median", "Day 1<br/>(n)"]
    cells = [[Paragraph(value, header if i < 2 else centered) for i, value in enumerate(headings)]]
    for row in records:
        precision = 2 if row["mae_unit"] == "kcal" else 3
        metrics = [f"{row[key]:,.{precision}f}" for key in
                   ("persona_mae", "demo_mae", "cv_pooled_median_mae", "cv_group_median_mae")]
        day_one = ""
        if row["day1_benchmark_n"] is not None:
            day_one = Paragraph(
                f"{row['day1_benchmark_mae']:,.2f}<br/>"
                f"<font size='7.6' color='#475A6A'>({row['day1_benchmark_n']:,})</font>", cell_note
            )
        cells.append([
            row["task"], row["model"], f"{row['paired_n']:,}",
            f"{row['persona_valid_n']:,} / {row['demo_valid_n']:,}", *metrics, day_one,
        ])

    table = Table(cells, colWidths=[49, 66, 44, 65, 52, 52, 58, 63, 55], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("BOX", (0, 0), (-1, -1), 0.55, GRID),
        ("LINEABOVE", (0, 5), (-1, 5), 0.75, GRID),
        ("LINEABOVE", (0, 9), (-1, 9), 0.75, GRID),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8.4),
        ("TEXTCOLOR", (0, 1), (-1, -1), INK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("TOPPADDING", (0, 0), (-1, -1), 4.3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.3),
    ]))
    return table


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(GRID)
    canvas.line(54, 42, 558, 42)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 8.5)
    canvas.drawString(54, 28, "Survey prediction audit  /  November 2026")
    canvas.drawRightString(558, 28, str(doc.page))
    canvas.restoreState()


def write_brief(chart, records):
    doc = SimpleDocTemplate(str(PDF_DIR / "Technical_Brief.pdf"), title=TITLE,
                            author="Independent research project", pagesize=letter,
                            leftMargin=48, rightMargin=48, topMargin=49, bottomMargin=51,
                            invariant=1)
    doc.build([
        Paragraph(TITLE, TITLE_STYLE),
        Paragraph(
            "<b>Does adding a prose persona to a structured profile improve individual survey "
            "prediction?</b> A persona might help the model distinguish among respondents. Mean "
            "absolute error (MAE) can also fall when predictions shift toward more common answers. "
            "This audit tests how much the differences depend on respondent matching.", LEAD),
        Paragraph("Original study and follow-up", HEADING),
        Paragraph(
            "Krsteski et al. released the test data and cached model predictions used here [1, 2]. "
            "Their study focused on estimating survey means and also reported individual "
            "MAE for daily energy intake (Appendix A.1, Table 5), which the release does not "
            "reproduce (see the NHANES section). This audit compares "
            "structured-profile and persona prompts on the same respondents for each model, "
            "reassigns the cached predictions to measure the role of matching, and compares "
            "both prompts with held-out benchmarks.", BODY),
        Paragraph(
            "On the National Health and Nutrition Examination Survey (NHANES), persona-guided "
            "predictions had lower MAE for Llama and Mistral and higher MAE for GPT-4o-mini "
            "and Qwen. The same prompt had lower error for each model in expectation after "
            "reassignment (Figure 1).", BODY),
        Paragraph("<b>Figure 1.</b> NHANES prompt MAE differences before and after reassignment", CAPTION),
        chart,
        Spacer(1, 7),
        Paragraph(FIGURE_NOTE + " Follow-up audit of the released predictions [2].", NOTE),
        Paragraph(
            "Restoring the original links shifted persona-minus-demo MAE down by 26-95 kcal. "
            "Reassignment within age and sex groups also preserved each model's ordering.", BODY),
        Paragraph(
            "Copying Day 1 intake beat both prompts for each model on the paired cases with "
            "a Day 1 total. On the full paired samples, the Day 1 quartile median reduced "
            "MAE from 635-641 to 569-570 kcal relative to the pooled median (Table 1).", BODY),
        PageBreak(),
        Paragraph("Scoring and benchmarks", HEADING),
        Paragraph(
            "The demo-only condition (<i>silicon sampling</i> in the release) uses a structured "
            "profile, which includes political variables for the ATP items. The persona condition "
            "(<i>concept guided</i>) adds a prose description that the paper says is informed "
            "by the respondent's past answers [1, §3]. The audit joins the human "
            "record and both cached predictions by respondent ID. For each model and task, "
            "unweighted MAE is the mean absolute error on respondents with a usable target "
            "and two usable predictions.", BODY),
        Paragraph(
            "NHANES targets the reported Day 2 total. Cached food-level energy values are "
            "summed by respondent, requiring at least one energy value and a nonnegative daily "
            "total. Of 7,027 Day 2 records, 43 lack a reported total. American Trends Panel item "
            "1 (ATP1) asks about standard of living relative to one's parents at the same age. "
            "ATP2 asks respondents to rate how well Supreme Court justices keep political views "
            "out of their decisions. The audit scores A through E from 4 to 0 for ATP1 and A "
            "through D from 4 to 1 for ATP2, excluding non-substantive answers [2].", BODY),
        Paragraph("<b>Table 1.</b> Paired prompt and benchmark MAE with prediction coverage", CAPTION),
        format_table(records),
        Spacer(1, 8),
        Paragraph(
            "<b>Coverage.</b> P / D counts usable persona and demo predictions among respondents "
            "with usable human targets (6,984 for NHANES, 650 for ATP1, and 576 for ATP2). Paired "
            "<i>n</i> is the overlap. NHANES MAEs are in kcal. ATP MAEs are in ordinal scale points.", NOTE),
        Paragraph(
            "<b>Benchmarks.</b> Both median benchmarks predict a point value using other "
            "respondents' outcomes in five-fold cross-validation. They are scored on each row's "
            "paired sample. Group medians use Day 1 intake quartiles (NHANES), age and income "
            "(ATP1), or party (ATP2). Training folds determine the quartile cutoffs and medians. "
            "Missing groups and groups with fewer than 20 training records use the pooled median. "
            "Day 1 carries forward reported intake for paired cases with a Day 1 total "
            "(<i>n</i> in parentheses).", NOTE),
        PageBreak(),
        Paragraph("What reassignment measures", HEADING),
        Paragraph(
            "Uniformly permuting cached predictions keeps their distribution fixed and makes "
            "each prediction equally likely for each target. The expected MAE is the mean of "
            "|<i>y</i><sub>i</sub> - <i>p</i><sub>j</sub>| over all <i>n</i><super>2</super> "
            "target-prediction pairs for that prompt. The within-group version averages group "
            "expectations weighted by group size.", BODY),
        Paragraph(
            "The reassigned MAE difference depends only on the target and prediction "
            "distributions. Subtracting it from the observed difference measures how the "
            "original links change the relative error. This contribution can reflect any "
            "respondent-linked information, including the structured profile. Reassignment "
            "within groups preserves each group's distributions and leaves other variables "
            "uncontrolled.", BODY),
        Paragraph("ATP1 gains weakened after reassignment", HEADING),
        Paragraph(
            "Across all four models, observed persona MAE was lower by 0.051 to 0.258 points. "
            "After reassignment within age-by-income groups, the gains weakened for every "
            "model and the Qwen difference moved from -0.051 to +0.003 points. The held-out "
            "age-by-income median still beat both prompts in every paired comparison (Table 1).", BODY),
        Paragraph("ATP2: misaligned personas, and a re-run with matched ones", HEADING),
        Paragraph(
            "The 642 released ATP2 persona texts match the first 642 ATP1 texts in row order, "
            "so only 30 are attached to the same respondent ID, and for 328 the source "
            "respondent's recorded gender differs from the target's. All four ATP2 persona "
            "prediction files carry those assignments. Matched by ID, the ATP1 personas have no "
            "detectable gender or age conflicts with the ATP2 profiles.", BODY),
        Paragraph(
            "Qwen2.5-7B and Llama-3.1-8B were re-run with the paper's prompts on one serving "
            "stack in three arms, demo only, persona matched by ID, and the released persona, "
            "with five samples per respondent [3]. Matched persona minus demo MAE was -0.002 "
            "[-0.028, 0.023] points for Qwen and -0.008 [-0.040, 0.024] for Llama (95% paired "
            "bootstrap intervals). The released assignment cost +0.020 and +0.007 points "
            "relative to the matched persona, both intervals including zero. The new runs "
            "agree with the paper's cached draws, so correcting the alignment leaves the "
            "ATP2 comparison unchanged for these models.", BODY),
        Paragraph(
            "The matched persona still carries respondent-specific signal. Its MAE is 0.023 "
            "(Qwen) and 0.044 (Llama) points below the expectation after reassigning its own "
            "predictions within party, a larger gain than the released persona's. A wider "
            "prediction distribution offsets it, because MAE rewards predicting the modal "
            "answer. Every arm (0.58-0.66) lost to the held-out party median (0.39). Llama's "
            "single-draw MAE has a sampling SD of about 0.02, as large as the paper-cache "
            "differences. Mistral was not re-run because the provider served it incorrectly.", BODY),
        Paragraph(
            "For ATP2 Mistral, the persona and demo prompts gave substantive predictions for "
            "227 and 553 of 576 eligible respondents, respectively. Its 0.219-point persona "
            "advantage describes the 224 respondents scored by both. Assigning the maximum "
            "three-point loss to unusable predictions reverses the result to a 1.002-point "
            "disadvantage. A pooled-median fallback instead preserves the advantage.", BODY),
        PageBreak(),
        Paragraph("NHANES: the paper's Table 5 and the nutrient lookup", HEADING),
        Paragraph(
            "Table 5 of the paper reports macro-averaged MAE of 1,257.2 kcal for demo-only and "
            "1,417.5 for persona prompting, the reverse of the released caches (1,847.9 and "
            "1,734.4 on all 7,027 Day 2 respondents) [4]. The caches reproduce all 14 NHANES "
            "bias cells of the paper's Table 8, so they hold the paper's predictions. Because MAE "
            "is at least the absolute mean signed error on the same pairs, Table 8 implies macro "
            "MAE of at least 1,547 kcal for demo-only (printed: 1,257.2) and 3,215 for SubPOP "
            "fine-tuning (printed: 920.1). Table 5 is digit-identical in arXiv v1, v2 and the ACL "
            "version, while Table 8 was recomputed, and none of 758,016 scoring conventions "
            "tested comes within 5% of all four cells.", BODY),
        Paragraph(
            "The nutrient lookup has a separate defect. Energy comes from a second embedding "
            "search on each matched food name, apparently over FNDDS 2021-2023, and 257 "
            "descriptions carrying 8.9% of predicted energy are mis-mapped; <i>Apple, raw</i>, "
            "for example, receives avocado's 160 kcal per 100 g. Using exact FNDDS densities "
            "narrows the macro persona-minus-demo gap from -109 to -52 kcal [-83, -21] and "
            "leaves each model's sign unchanged. Figure 1 and Table 1 use the uncorrected caches. "
            "Llama's large overestimate reflects energy-dense food choices (about 1.7 kcal/g "
            "against 0.68 in the human recalls), not the lookup.", BODY),
        Paragraph("What the audit established", HEADING),
        Paragraph(
            "The audit achieved its diagnostic goal for the released predictions. The NHANES "
            "MAE rankings survive without the original respondent links, the ATP1 gains depend "
            "in part on those links, and correcting the ATP2 alignment does not change the ATP2 "
            "comparison for Qwen and Llama. Simple held-out medians beat every prompt on NHANES "
            "and ATP2, and shifts in the prediction distribution can hide respondent-specific "
            "signal in MAE.", BODY),
        Paragraph(
            "The original predictive question was only partly resolved. With two survey items, "
            "one dietary target and mostly single cached outputs per condition, the added value "
            "of correctly matched history beyond the full structured profile remains open. A "
            "direct test would compare verified raw and summarized histories against the same "
            "profile on more survey items.", BODY),
        Paragraph("Sources", HEADING),
        Paragraph(
            '[1] Stefan Krsteski, Giuseppe Russo, Serina Chang, Robert West, and Kristina '
            '<font name="Vera">Gligorić</font>. '
            "2026. <i>Valid Survey Simulations with Limited Human Data: The Roles of Prompting, "
            "Fine-Tuning, and Rectification.</i> ACL, pp. 10887-10906. "
            f'<link href="{PAPER}" color="#005D88">ACL Anthology</link>.', NOTE),
        Paragraph(
            "[2] Krsteski et al. Released test data, cached outputs, and release README, "
            f'<link href="{RELEASE}" color="#005D88">survey-simulations</link>, revision d092609. '
            "Figure 1 and Table 1 are generated by <i>audit_persona_predictions.py</i>.", NOTE),
        Paragraph(
            "[3] ATP2 re-run with matched personas: <i>atp2_rerun/FINDINGS.md</i> in this "
            "repository, with raw model outputs and analysis code.", NOTE),
        Paragraph(
            "[4] NHANES Table 5 reconciliation and nutrient-lookup audit: "
            "<i>nhanes_reconciliation/FINDINGS.md</i> in this repository.", NOTE),
    ], onFirstPage=footer, onLaterPages=footer)


def main():
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    vera_path = Path(reportlab.__file__).parent / "fonts" / "Vera.ttf"
    pdfmetrics.registerFont(TTFont("Vera", str(vera_path)))
    with (ROOT / "Persona_Prediction_Audit.json").open(encoding="utf-8") as file:
        audit = json.load(file)
    comparisons = {(row["task"], row["model"]): row for row in audit["comparisons"]}
    records = list(table_records(comparisons))
    chart = draw_chart([comparisons["nhanes", model] for model in MODEL_LABELS])
    write_table(records)
    write_figure(chart)
    write_brief(chart, records)


if __name__ == "__main__":
    main()
