# Brief 03 — Fix round for brief 02: reference coverage and FNDDS version

Read `00_common.md`, `../PLAN.md`, and your previous output `../checks/02_energy_audit.md` first. Brief 01 is finished; you may now read (not edit) `scripts/nhanes_common.py`. Extend the brief 02 scripts; don't fork them.

## Review findings from Claude (why this round exists)

1. **Coverage is too low to support the H6 conclusion.** Only 2,454 of 10,267 normalised descriptions match FNDDS 2015–16 exactly. Unmatched rows (36% of rows, 34% of energy) keep the cache density, so the "corrected" numbers are only partly corrected. The claim "the mapping defect is second-order; Llama's excess is food mix and item count" cannot rest on this yet.
2. **The unmatched names look like a later FNDDS release.** Top unmatched names by energy include `Egg omelet or scrambled egg, NS as to fat type`, `Rice, white, cooked, NS as to fat`, `Taco, corn tortilla, beef, cheese`, `Fish, salmon, baked or broiled`, `Baby Toddler snack, NFS`, `Ice cream, vanilla`. Others are not FNDDS names at all (`Butter`, `Apple, fresh` at 354 kcal/100 g, `Apple slices`, `Whole wheat bread`, `Chicken, grilled`). The grounder's `comp.match` is LLM free text and only the second-stage search ties it to an FNDDS item.

## Tasks

1. Download the FNDDS survey-food releases that FoodData Central publishes (2017–2018, 2019–2020, 2021–2023, and any other listed release) into separate `external/fndds/<release>/` folders. For each release, report the exact-match coverage of the cache descriptions by count, rows and energy. **Identify the release the pipeline's `items.json` most likely came from.** Coverage should jump for one release; check that release's densities against the cache for exact matches (share within rounding). Record this in `checks/03_reference_coverage.md`.
2. Build the reference from the best-matching release, falling back to other releases in a stated order. Classify every cache description as one of: exact in best release; exact in another release; not an FNDDS name (grounder free text). Report the share of rows and energy for each class and each cell.
3. For free-text names, add a **sensitivity**, not the main estimate: token-normalised fuzzy matching (stdlib `difflib` or pinned `rapidfuzz`, with a high threshold such as token-sort ratio ≥ 92) to an FNDDS name in the best release. Hand-check a random sample of 40 fuzzy matches (seed 0) and report precision. Free-text names with no acceptable match keep the cache density. Report what share is still uncorrected.
4. Re-run brief 02 tasks 3–5 under (a) best-release exact match and (b) best-release exact plus fuzzy match: mismatch table, corrected per-cell and macro MAE, persona − demo gaps with paired bootstrap CIs, and the count/portion/density decomposition, especially Llama prompting kcal/g after correction vs human 0.68. Keep the 2015–16 results alongside for comparison.
5. State plainly whether the conclusions in the five-line answer at the top of `02_energy_audit.md` survive, and update that file's five-line answer and tables to the best reference. Keep a short "Revision" note listing what changed. Update tests.

Write your log to `checks/03_log.md`. Same reply format as before.
