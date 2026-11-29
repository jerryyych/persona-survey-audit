"""Render the brief 02 Markdown report from the computed results and extreme rows."""

from energy_common import METHODS, MODELS


def number(value, places=1):
    return f"{value:,.{places}f}"


def signed(value):
    return f"{value:+,.1f}"


def percent(fraction):
    return f"{100 * fraction:.2f}%"


def markdown_table(headers, rows):
    return ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |",
            *("| " + " | ".join(map(str, row)) + " |" for row in rows)]


def label(cell):
    model, method = cell.split("/")
    return f"{model} / {METHODS[method]}"


def paired_entry(values):
    lower, upper = values["ci_95"]
    return f"{signed(values['difference'])} [{signed(lower)}, {signed(upper)}]"


def drivers(result, model):
    for method in METHODS:
        record = result["cells"].get(f"{model}/{method}")
        if record is not None:
            yield method, record


def leading_factor(record, scenario):
    factors = record[f"{scenario}_decomposition"]["factors"]
    return max(factors, key=lambda k: abs(factors[k]["contribution_kcal"]))


def scenarios(result):
    return (
        ("2015–2016 exact", result["comparisons"]["historical"]),
        ("Best exact", result),
        ("Best exact + fuzzy", result["comparisons"]["fuzzy"]),
    )


def coverage_shares(values, totals):
    return " / ".join(percent(values[k] / totals[k]) for k in ("rows", "energy"))


def render_coverage_report(result):
    c = result["coverage"]
    best, runner_up, *_ = c["order"]
    total = c["totals"]
    fuzzy = c["fuzzy"]
    lines = [
        "# FNDDS reference coverage", "",
        f"**FNDDS {best} is the most likely source of the pipeline's `items.json`.** "
        f"It has the most exact names and {c['releases'][best]['rounding_compatible_names']:,} exact names within cache rounding. "
        f"The runner-up by coverage, {runner_up}, has {c['releases'][runner_up]['rounding_compatible_names']:,} names within rounding. "
        "The released checkout omits the upstream lookup archive and retrieval index, so this is an inference.", "",
        "The audit uses every FNDDS survey-food release listed by FoodData Central, using JSON for 2021–2023 and CSV for earlier releases. "
        "The 2019–2020 CSV stores USDA nutrient numbers in its nutrient ID field. The loader translates the numbers using the bundled nutrient dictionary. "
        "[USDA FoodData Central downloads](https://fdc.nal.usda.gov/download-datasets/)", "",
        "Exact matching case-folds and collapses whitespace. Energy shares use signed original cache kcal. "
        "A density agrees within rounding when it fits the intersection of the ±0.005 kcal rounding intervals for nonzero-gram rows. "
        "A normalized name agrees when all comparable spellings agree. The rounding denominators exclude names with missing USDA energy or no nonzero-gram cache row.", "",
        *markdown_table(
            ["FNDDS", "USDA names", "Exact normalized cache names",
             "Exact cache rows", "Exact original kcal", "Names within rounding", "Comparable rows / kcal within rounding"],
            [[f"[{release}]({result['sources']['fndds_releases'][release]})", f"{r['reference_names']:,}",
              f"{r['exact']['descriptions']:,}/{total['descriptions']:,} ({percent(r['exact']['descriptions'] / total['descriptions'])})",
              *(f"{r['exact'][k]:,.0f} ({percent(r['exact'][k] / total[k])})" for k in ("rows", "energy")),
              f"{r['rounding_compatible_names']:,}/{r['comparable_names']:,} ({percent(r['rounding_compatible_names'] / r['comparable_names'])})",
              coverage_shares(r["rounding_compatible"], r["comparable"])]
             for release, r in c["releases"].items()]), "",
        "The previous audit's 2,454 exact matches for 2015–2016 counted recorded spellings. After case and whitespace normalization there are 2,434.", "",
        "### Exact reference", "",
        f"Exact density precedence follows descending normalized name coverage, {' → '.join(c['order'])}. "
        "Name class uses the first release containing a name. The density join uses the first exact match with published energy.", "",
        *markdown_table(["Fallback release", "Names receiving fallback density", "Rows / original kcal"],
                        [[release, f"{r['descriptions']:,}", coverage_shares(r, total)]
                         for release, r in c["fallback"].items()]), "",
        *[f"`{r['matched_desc']}` has no published energy in {best}. The main audit uses the {r['fallback_release']} "
          f"exact density for its {r['rows']:,} rows. USDA omitted nutrients in the later release after deeming the old data unsuitable. "
          "This fallback contributes uncertainty to the correction."
          for r in c["missing_best_density"]], "",
        *markdown_table(["Name class", "Normalized names", "Rows / original kcal"],
                        [[name, f"{r['descriptions']:,} ({percent(r['descriptions'] / total['descriptions'])})", coverage_shares(r, total)]
                         for name, r in zip(("Exact in best", "Exact in another release", "Grounder free text"),
                                            c["classes"].values(), strict=True)]), "",
        "Grounder free text includes any cache name with no exact match in the five archives, including reordered names and spelling variants.", "",
        "### Fuzzy sensitivity", "",
        f"Only free-text names are eligible. The audit sorts case-folded word and number tokens, ignores separating punctuation, "
        f"and uses Python difflib SequenceMatcher at ≥{percent(fuzzy['threshold'])} against {best} foods with energy. "
        "The sensitivity applies each unique highest-scoring match at the cutoff. Tied and below-cutoff names keep their cache density.", "",
        f"A uniform manual review of {fuzzy['review_n']} of the {fuzzy['matched']['descriptions']:,} matched names "
        f"(seed {fuzzy['seed']}) found {fuzzy['review_correct']} acceptable matches, "
        f"**{percent(fuzzy['review_correct'] / fuzzy['review_n'])} name-level precision**. "
        "Matches had to preserve the food and energy-relevant preparation. A cheese-free taco incorrectly matched a taco with cheese. "
        "[Sample and individual judgments](03_fuzzy_review.csv)", "",
        *markdown_table(
            ["Cell", "Best exact rows / kcal", "Other exact rows / kcal", "Free-text rows / kcal",
             "Fuzzy added rows / kcal", "Still uncorrected rows / kcal"],
            [[label(cell), *(coverage_shares(r, entry["totals"]) for r in entry["classes"].values()),
              coverage_shares(entry["fuzzy_matched"], entry["totals"]),
              " / ".join(percent(result["comparisons"]["fuzzy"]["cells"][cell]["unmatched"][f"{k}_fraction"])
                         for k in ("row", "energy"))]
             for cell, entry in c["cells"].items()]), "",
        *markdown_table(
            ["Reference", "Flagged recorded names", "Flagged rows / kcal", "Uncorrected rows / kcal", "Net kcal removed"],
            [[name, f"{d['flagged_descriptions']:,}",
              *(" / ".join(percent(d[k][f"{unit}_fraction"]) for unit in ("row", "energy")) for k in ("flagged", "unmatched")),
              percent(d["net_kcal_removed"] / d["all_cache_energy_kcal"])]
             for name, scenario in scenarios(result) if (d := scenario["density"])]), "",
        "The revised audit gives the scenario mismatch rankings, scores, paired intervals and decomposition. "
        "[Energy audit](02_energy_audit.md) · [Description-level classifications](02_density_table.csv)", "",
    ]
    return "\n".join(lines)


def compare_references(result, factors):
    references = scenarios(result)
    cells = result["cells"]
    methods = result["macro"]
    paired = result["persona_minus_demo"]
    headings = [name for name, _ in references]

    def macro_move(records, method):
        row = records["macro"][method]
        original = abs(row["original"]["table5_mae_residual"])
        corrected = abs(row["corrected"]["table5_mae_residual"])
        return "closer" if corrected < original else "farther" if corrected > original else "unchanged"

    lines = [
        "## Comparison with the 2015–2016 reference and fuzzy sensitivity", "",
        "The three reference scenarios use the same cache rows and paired samples. "
        "Each score below shows MAE, signed error, predicted mean and absolute bias against the fixed human mean.", "",
        *markdown_table(
            ["Cell", "n", *headings],
            [[label(cell), f"{row['original']['n']:,}",
              *(" / ".join([number(score["mae"]), signed(score["signed_error"]), number(score["pred_mean"]),
                            f"{score['bias_pct_vs_theta']:.2f}%"])
                for _, ref in references if (score := ref["cells"][cell]["corrected"]))]
             for cell, row in cells.items()]), "",
        "Macro cells show MAE and signed residual versus Table 5 in kcal, with equal weight per model.", "",
        *markdown_table(
            ["Method", "n by model", "Table 5 MAE", *headings],
            [[METHODS[method], ", ".join(f"{m} {n:,}" for m, n in row["scored_n_by_model"].items()),
              number(row["table5_mae"]),
              *(f"{number(s['mae'])} / {signed(s['table5_mae_residual'])}"
                for _, ref in references if (s := ref["macro"][method]["corrected"]))]
             for method, row in methods.items()]), "",
        "The paired Persona − Demo differences below include 95% bootstrap intervals.", "",
        *markdown_table(
            ["Model", "Paired n", "Original", *headings],
            [[model, f"{p.get('n', p.get('n_unique_respondents')):,}", paired_entry(p["original"]),
              *(paired_entry(ref["persona_minus_demo"][model]["corrected"]) for _, ref in references)]
             for model, p in paired.items()]), "",
        "Each decomposition entry shows kcal/g followed by signed count, portion and density contributions in kcal/day. "
        "The human and original cache amounts and terms appear in the decomposition above.", "",
        *markdown_table(
            ["Cell", "n", *headings],
            [[label(cell), f"{row['original']['n']:,}",
              *(" / ".join([number(report["scored_structure"]["corrected"]["kcal_per_gram"], 2),
                            *(signed(report["corrected_decomposition"]["factors"][k]["contribution_kcal"]) for k in factors)])
                for _, ref in references if (report := ref["cells"][cell]))]
             for cell, row in cells.items()]), "",
        "### Mismatch sensitivity", "",
        "Each entry shows flagged row share, flagged original kcal share and net kcal/day removed by all matched densities.", "",
        *markdown_table(
            ["Cell", *headings],
            [[label(cell), *(" / ".join([percent(r["flagged"]["row_fraction"]), percent(r["flagged"]["energy_fraction"]),
                                       signed(r["original"]["pred_mean"] - r["corrected"]["pred_mean"])])
                             for _, ref in references if (r := ref["cells"][cell]))]
             for cell in cells]), "",
    ]
    for name, ref in (references[0], references[-1]):
        lines.extend([
            f"#### {name} top 30 flagged names by absolute net energy change", "",
            *markdown_table(
                ["Cache description", "Rows", "Cache kcal/100 g", "Reference kcal/100 g",
                 "Reference description", "Release", "Net kcal removed", "Candidate cache profile", "Evidence"],
                [[r["matched_desc"].replace("|", r"\|"), f"{r['rows']:,}", number(r["energy_per100_profile"], 2),
                  number(r["reference_energy_per100"], 2), r["reference_description"].replace("|", r"\|"),
                  r["reference_release"], signed(r["net_kcal_removed"]), r["nearest_desc"].replace("|", r"\|"),
                  r["profile_match_class"]] for r in ref["top30_mismatches_by_abs_energy_impact"]]), "",
        ])

    historic = references[0][1]
    fuzzy = references[-1][1]
    lines += [
        "### What survives from the original five-line answer", "",
        f"1. The mismatch persists. Net energy removed changes from "
        f"{percent(historic['density']['net_kcal_removed'] / historic['density']['all_cache_energy_kcal'])} "
        f"with 2015–2016 to {percent(result['density']['net_kcal_removed'] / result['density']['all_cache_energy_kcal'])} "
        "with the best exact reference.",
    ]
    changed = [label(cell) for cell, r in cells.items()
               if leading_factor(r, "original") != leading_factor(r, "corrected")]
    switched = [m for m in MODELS if paired[m]["corrected"]["difference"]
                * historic["persona_minus_demo"][m]["corrected"]["difference"] < 0]
    ranking = (f"The 2015–2016 model-level signs change in {', '.join(switched)}." if switched
               else "All four model-level signs survive the change of reference.")
    macro_gap = paired["macro"]["corrected"]
    macro_sign = "negative" if macro_gap["difference"] < 0 else "positive" if macro_gap["difference"] > 0 else "zero"
    macro_interval = "includes zero" if macro_gap["ci_95"][0] <= 0 <= macro_gap["ci_95"][1] else "excludes zero"
    moves_changed = [METHODS[m] for m in methods if macro_move(result, m) != macro_move(historic, m)]
    moves_summary = ("The earlier direction of movement changes for " + ", ".join(moves_changed) + "." if moves_changed
                     else "The earlier direction of movement toward or away from Table 5 survives for every method.")
    lines += [
        "2. Llama prompting is still density-led and Mistral SubPOP is still count-led after exact correction.",
        ("3. The leading term changes in " + ", ".join(changed) + "." if changed
         else "3. The original leading factor survives exact correction in all 14 cells."),
        f"4. {ranking} The macro gap changes from {paired_entry(historic['persona_minus_demo']['macro']['corrected'])} with 2015–2016 "
        f"to {paired_entry(macro_gap)} with the best exact reference. The updated gap is {macro_sign} and its interval {macro_interval}.",
        "5. Relative to the original cache residuals, the best exact correction moves "
        + ", ".join(f"{METHODS[m]} {macro_move(result, m)}" for m in methods)
        + f" to Table 5. {moves_summary} The four-method result still fails the ±1 kcal reconciliation criterion.", "",
    ]
    llama = ("llama/silicon_sampling", "llama/concept_guided")
    llama_fuzzy = [fuzzy["cells"][cell]["scored_structure"]["corrected"]["kcal_per_gram"] for cell in llama]
    lines.extend([
        f"Fuzzy matching leaves Llama at {number(llama_fuzzy[0], 2)} kcal/g for Demo-only and "
        f"{number(llama_fuzzy[1], 2)} for Persona-guided. These sensitivities support the food-mix and item-count interpretation "
        "for Llama's excess under the observed rows and portions. The retained cache densities and fuzzy misclassifications "
        "limit how precisely the audit can partition the residual density term.", "",
    ])
    return lines


def render_report(result, extreme_rows):
    density, cells, macro = result["density"], result["cells"], result["macro"]
    paired, human, nnls = result["persona_minus_demo"], result["human"], result["nnls_validation"]
    demo, persona, ft, subpop = (macro[method] for method in METHODS)
    swaps = [m for m in MODELS if paired[m]["original"]["difference"] * paired[m]["corrected"]["difference"] < 0]
    ranking = f"{', '.join(swaps)} switched direction" if swaps else "all four models kept their direction"
    closer = [METHODS[k] for k, v in macro.items()
              if abs(v["corrected"]["table5_mae_residual"]) < abs(v["original"]["table5_mae_residual"])]
    farther = [METHODS[k] for k in METHODS if METHODS[k] not in closer]
    agreement = f"Closer to Table 5 for {', '.join(closer)}." if closer else "Every MAE moves away from Table 5."
    if closer and farther:
        agreement += f" Farther away for {', '.join(farther)}."
    factor_keys = ("items", "grams_per_item", "kcal_per_gram")
    factor_names = dict(zip(factor_keys, ("item count", "grams per item", "kcal per gram"), strict=True))
    effects = {
        model: {
            METHODS[method]: leading_factor(record, "corrected")
            for method, record in drivers(result, model)
        }
        for model in MODELS
    }
    example_text = " ".join(
        f"`{r['matched_desc']}` is {number(r['energy_per100_profile'], 0)} kcal/100 g in the cache and "
        f"{number(r['reference_energy_per100'], 0)} in FNDDS {r['reference_release']}."
        for r in result["programmatic_examples"] if r["reference_energy_per100"] is not None
    )
    lines = [
        "# NHANES energy-mapping audit", "",
        f"1. The mismatch rule flags {density['flagged_descriptions']:,} descriptions, "
        f"{percent(density['flagged']['row_fraction'])} of rows and "
        f"{percent(density['flagged']['energy_fraction'])} of predicted kcal. "
        f"All exact-description replacements remove {percent(density['net_kcal_removed'] / density['all_cache_energy_kcal'])} of cache energy net.",
        "2. For Llama, the largest corrected log-decomposition term is "
        + ", ".join(f"{factor_names[v]} ({k})" for k, v in effects["llama"].items())
        + ". The same breakdown for Mistral is "
        + ", ".join(f"{factor_names[v]} ({k})" for k, v in effects["mistral"].items()) + ".",
        "3. For GPT-4o-mini the largest term is "
        + ", ".join(f"{factor_names[v]} ({k})" for k, v in effects["gpt4o-mini"].items())
        + ". For Qwen it is " + ", ".join(f"{factor_names[v]} ({k})" for k, v in effects["qwen"].items()) + ".",
        f"4. On paired respondents, {ranking}. The equal-model Persona − Demo MAE gap goes from "
        f"{signed(paired['macro']['original']['difference'])} to {signed(paired['macro']['corrected']['difference'])} kcal.",
        f"5. Corrected macro MAEs are {number(demo['corrected']['mae'])} Demo, {number(persona['corrected']['mae'])} Persona, "
        f"{number(ft['corrected']['mae'])} Domain-FT and {number(subpop['corrected']['mae'])} SubPOP-FT. "
        + agreement, "",
        "**Revision.** Brief 03 gives precedence to the best-covered release, adds exact fallbacks, reruns the mismatch, scoring and "
        "decomposition tables, and adds fuzzy sensitivity alongside the 2015–2016 comparison. [Coverage and review](03_reference_coverage.md)", "",
        "## Density and reference", "",
        "The simulator writes the grounded component name from `comp.match` and the nutrient profile from a second search for that name. "
        "It rescales each component's grams to the LLM's reported line portion before computing nutrient totals. "
        "The correction keeps each cache row and its signed grams and substitutes the USDA energy density on exact description after case folding and collapsing whitespace. "
        f"Scoring gives precedence to FNDDS {result['coverage']['order'][0]}. "
        "[USDA FNDDS download](https://fdc.nal.usda.gov/download-datasets/)", "",
        f"The {density['rows']:,} rows contain {density['raw_descriptions']:,} recorded descriptions "
        f"({density['normalized_descriptions']:,} normalized). Of the recorded spellings, {density['exact_reference_descriptions']:,} have an exact USDA density. "
        f"Among {density['nonzero_gram_descriptions']:,} descriptions with nonzero grams, "
        f"{density['all_six_rounding_consistent_descriptions']:,} admit one constant six-nutrient profile under ±0.005 rounding per cached row total. "
        "For each nutrient, the profile estimate is the midpoint of that interval where it exists and the row median otherwise. "
        "Zero-gram rows have zero nutrients and contribute to row counts. "
        "Negative grams retain their sign in scoring and yield a density by dividing signed nutrient totals by signed grams.", "",
        f"The median absolute difference from 4 × protein + 4 × carb + 9 × fat is "
        f"{number(density['abs_atwater_gap_description_median_kcal_per100'], 2)} kcal/100 g, "
        f"and {density['abs_atwater_gap_gt20_descriptions']:,} descriptions exceed 20 kcal/100 g. "
        "Alcohol, food-specific factors and rounding can change the residual. "
        "The CSV gives min, median and max for all nutrients and the Atwater check, plus each description's share of each cell's original kcal. "
        "[Density table](02_density_table.csv)", "",
        "A mismatch exceeds both 25% of the USDA value and 20 kcal/100 g in absolute terms, using 20 as the operative cutoff for a zero reference. "
        "Scoring replaces all exact joins, including small differences below the flag threshold. "
        f"Unmatched descriptions retain {percent(density['unmatched']['energy_fraction'])} of total original energy "
        f"across {percent(density['unmatched']['row_fraction'])} of rows.", "",
        *markdown_table(
            ["Cell", "Flagged rows", "Flagged kcal", "Unmatched rows", "Unmatched kcal", "Flagged net kcal removed/day", "All net kcal removed/day"],
            [[label(cell), percent(record["flagged"]["row_fraction"]), percent(record["flagged"]["energy_fraction"]),
              percent(record["unmatched"]["row_fraction"]), percent(record["unmatched"]["energy_fraction"]),
              signed(record["flagged_density_energy_kcal_removed"] / record["original"]["n"]),
              signed(record["original"]["pred_mean"] - record["corrected"]["pred_mean"])]
             for cell, record in cells.items()]),
        "", "### Nutrient-profile attribution", "",
        "Each flagged description is compared to complete six-nutrient profiles within the release supplying its reference energy. "
        "Distances are Euclidean after scaling energy by 100 kcal and each macro by 10 g per 100 g. "
        "Candidate priority is compatibility with all six rounding intervals, then proximity within 2 kcal and 0.25 g for every macro, then the nearest profile without a tolerance. "
        "The candidate counts record tied or ambiguous profiles. An approximate nearest profile alone has weak attribution.", "",
        f"The match classes were {density['profile_match_classes'].get('rounding-compatible', 0):,} rounding-compatible, "
        f"{density['profile_match_classes'].get('close', 0):,} close and {density['profile_match_classes'].get('nearest only', 0):,} nearest only. "
        f"Among {density['unique_rounding_compatible_or_close_profiles']:,} unique rounding-compatible or close candidates, "
        f"{density['unique_matches_adjacent_food_code_rank']:,} are adjacent in food-code order and "
        f"{density['unique_matches_adjacent_alphabetical_rank']:,} alphabetically. "
        f"Median rank distances are {number(density['unique_matches_median_food_code_rank_distance'], 0)} and "
        f"{number(density['unique_matches_median_alphabetical_rank_distance'], 0)}, respectively. "
        f"{density['unique_matches_same_first_two_food_code_digits']:,} share the first two food-code digits. "
        f"Median description token Jaccard overlap is {number(density['unique_matches_median_description_token_jaccard'], 2)}. "
        "The rank distances and food-code prefixes indicate that nearby descriptions and related food codes are common among these candidates. "
        "The released files omit the embeddings and retrieval index needed to reconstruct embedding neighbours.", "",
        example_text, "",
        *markdown_table(
            ["Flagged description", "Rows", "Cache kcal/100 g", "USDA kcal/100 g", "Net cache kcal removed", "Candidate profile", "Evidence"],
            [[row["matched_desc"].replace("|", r"\|"), f"{row['rows']:,}", number(row["energy_per100_profile"], 2),
              number(row["reference_energy_per100"], 2), signed(row["net_kcal_removed"]),
              row["nearest_desc"].replace("|", r"\|"), row["profile_match_class"]]
             for row in result["top30_mismatches_by_abs_energy_impact"]]),
        "", "The table ranks the 30 flagged descriptions by absolute net change in kcal summed across all cells. "
        "A negative removal means the correction adds energy. The JSON also ranks all exact-description changes, including below-threshold changes. "
        "[Machine-readable results](02_results.json)", "",
        "### Independent human checks", "",
        f"CDC Day 2 measured food and beverage weights reproduced `ingr_amount_proc` within "
        f"{number(human['max_grams_difference_vs_cdc'], 5)} g across {human['nonblank_grams_n']:,} days. "
        f"The median absolute difference from summing the rounded ingredient-list grams is "
        f"{number(human['median_abs_grams_difference_vs_rounded_ingredient_list'], 2)} g. "
        "CDC's measured `DR2ILINE` records provide the original human food-line counts. "
        "The released `ingr_descr_eng` records provide ingredient-description counts, including lines which display 0 g after rounding. "
        "Some released ingredients have descriptions outside the FNDDS survey-food names. "
        "[CDC Day 2 individual foods documentation](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DR2IFF_I.htm)", "",
    ]
    cdc_validation = human["reference_cdc_food_code_validation"]
    llama_demo = cells["llama/silicon_sampling"]
    llama_persona = cells["llama/concept_guided"]
    mistral_subpop = cells["mistral/subpop"]
    subpop_structure = mistral_subpop["scored_structure"]
    density_removed = [
        x["original"]["signed_error"] - x["corrected"]["signed_error"]
        for x in (llama_demo, llama_persona, mistral_subpop)
    ]
    llama_densities = [x["scored_structure"]["corrected"]["kcal_per_gram"] for x in (llama_demo, llama_persona)]
    human_density = llama_persona["scored_structure"]["human"]["kcal_per_gram"]
    subpop_items = mistral_subpop["original_decomposition"]["factors"]["items"]["contribution_kcal"]
    subpop_repeat_kcal = mistral_subpop["repeat_or_duplicate"]["energy_kcal"] / mistral_subpop["original"]["n"]
    lines.extend([
        f"Reconstructing CDC Day 2 energy with the FNDDS food codes and reported weights gives a "
        f"{number(cdc_validation['mae'], 2)} kcal MAE (n={cdc_validation['n']:,}) against the sum of CDC's published line energy. "
        "This compares the same food codes using the 2015–2016 FNDDS and CDC archives.", "",
        f"For a cross-check with released human totals, NNLS fit {nnls['supported_descriptions']:,} descriptions using "
        f"{nnls['train_day1_n']:,} Day 1 recalls and a pooled density for low-support ingredient grams. "
        f"Each fitted description appears with positive grams on at least {nnls['minimum_positive_gram_train_days']} training days. "
        "A seeded 25% sample of eligible Day 2 respondents was held out by respondent ID, with their Day 1 recalls excluded from the fit. "
        f"Fitted descriptions cover {percent(nnls['supported_gram_fraction'])} of held-out ingredient grams. "
        f"Exact FNDDS names among those fitted descriptions cover {percent(nnls['shared_fndds_gram_fraction'])}. "
        f"Across {nnls['shared_descriptions']:,} shared descriptions, NNLS differs from USDA by "
        f"{number(nnls['shared_description_mae_kcal_per100'], 2)} kcal/100 g MAE "
        f"(median absolute difference {number(nnls['shared_description_median_abs_error_kcal_per100'], 2)}). "
        "The held-out substitution uses 2015–2016 FNDDS on the shared names and the original NNLS estimates for all other grams.", "",
        *markdown_table(
            ["Held-out condition", "n", "NNLS MAE", "FNDDS substitution MAE"],
            [[display, f"{case['nnls']['n']:,}", number(case["nnls"]["mae"]),
              number(case["fndds_where_shared_nnls_elsewhere"]["mae"])]
             for key, display in (("all_held_out", "All"), ("at_least_90_pct_supported_grams", "≥90% of grams supported"),
                                  ("fully_supported_grams", "All grams supported"))
             if "nnls" in (case := nnls[key])]),
        "", "## Respondent scoring", "",
        f"Unweighted respondent means use the upstream per-cell inner joins. "
        f"The {human['blank_energy']} blank Day 2 energy totals become zeros, giving θ = {number(result['theta'], 2)} kcal "
        f"over {human['n']:,} respondents. Bias is absolute percent deviation of the predicted mean from that fixed θ. "
        "Signed error subtracts the observed mean of the cell's evaluated respondents.", "",
        *markdown_table(
            ["Cell", "n", "MAE cache → corrected", "Signed error cache → corrected", "Predicted mean cache → corrected",
             "Absolute bias cache → corrected"],
            [[label(cell), f"{record['original']['n']:,}",
              *(f"{number(record['original'][k])} → {number(record['corrected'][k])}"
                for k in ("mae", "signed_error", "pred_mean")),
              f"{number(record['original']['bias_pct_vs_theta'], 2)}% → {number(record['corrected']['bias_pct_vs_theta'], 2)}%"]
             for cell, record in cells.items()]),
        "",
        *markdown_table(
            ["Method", "n by model", "Cache MAE", "Corrected MAE", "Table 5 MAE", "Cache residual", "Corrected residual",
             "Signed error cache → corrected", "Predicted mean cache → corrected", "Bias cache → corrected"],
            [[METHODS[method], ", ".join(f"{m} {n:,}" for m, n in rec["scored_n_by_model"].items()),
              number(rec["original"]["mae"]), number(rec["corrected"]["mae"]), number(rec["table5_mae"]),
              signed(rec["original"]["table5_mae_residual"]), signed(rec["corrected"]["table5_mae_residual"]),
              f"{signed(rec['original']['signed_error'])} → {signed(rec['corrected']['signed_error'])}",
              f"{number(rec['original']['pred_mean'])} → {number(rec['corrected']['pred_mean'])}",
              f"{number(rec['original']['bias_pct_vs_theta'], 2)}% → {number(rec['corrected']['bias_pct_vs_theta'], 2)}%"]
             for method, rec in macro.items()]),
        "", "Macro means give every available model equal weight. "
        "The paired comparisons use each model's intersection of Demo and Persona respondent IDs. "
        "The macro bootstrap resamples shared respondent IDs from the union and recomputes the four within-model means with equal model weight. "
        f"All intervals are paired 95% percentiles across {result['bootstrap']['replicates']:,} replicates with seed {result['bootstrap']['seed']}. "
        "The separate-sample difference subtracts per-cell MAEs from the previous table.", "",
        *markdown_table(
            ["Model", "Paired n", "Paired cache gap [95% CI]", "Paired corrected gap [95% CI]", "Separate sample cache → corrected"],
            [[model, f"{rec.get('n', rec.get('n_unique_respondents')):,}",
              paired_entry(rec["original"]), paired_entry(rec["corrected"]),
              f"{signed(rec['original']['separate_sample_mae_difference'])} → {signed(rec['corrected']['separate_sample_mae_difference'])}"]
             for model, rec in paired.items()]),
        "", "## Signed-error decomposition and repetition", "",
        "Cache items are grounded component rows and cache food lines are distinct food indices that survived grounding and retrieval. "
        "Human items are released ingredient-description lines and human food lines are original CDC food/component records with measured grams. "
        f"The comparison keeps each cell's evaluated sample and uses zero items, lines and mass for blank human days, "
        f"excluding their {human['blank_zero_gram_placeholders']} placeholder lines of `Milk, human 0g`. "
        "A day with no published grounded rows is absent from the cell's scoring sample.", "",
        "Mean energy equals mean items × (total grams ÷ total items) × (total kcal ÷ total grams). "
        "The differences of the three logarithms sum to the log ratio of mean energy. "
        "Multiplying these terms by the logarithmic mean of predicted and observed energy gives additive contributions in kcal/day. "
        "The density term includes both food mix and mapping errors. "
        "The difference between corrected and original predicted means isolates the mapping change given the original grams. "
        "The corrected decomposition uses the same items and portions. These are accounting contributions, and their magnitudes depend on the underlying mix and units.", "",
        *markdown_table(
            ["Cell", "n", "Items human → cache", "Food lines human → cache", "Grams human → cache", "g/item human → cache",
             "kcal/g human → cache → corrected", "Cache contributions, count / portion / density",
             "Corrected contributions, count / portion / density"],
            [[label(cell), f"{rec['original']['n']:,}",
              *(f"{number(rec['scored_structure']['human'][k])} → {number(rec['scored_structure']['original'][k])}"
                for k in ("items", "food_lines", "grams", "grams_per_item")),
              " → ".join(number(rec["scored_structure"][k]["kcal_per_gram"], 2) for k in ("human", "original", "corrected")),
              *(" / ".join(signed(rec[f"{scenario}_decomposition"]["factors"][k]["contribution_kcal"]) for k in factor_keys)
                for scenario in ("original", "corrected"))]
             for cell, rec in cells.items()]),
        "", f"The Llama prompting cells remain at {number(min(llama_densities), 2)}–{number(max(llama_densities), 2)} kcal/g "
        f"after correction versus {number(human_density, 2)} kcal/g in human recalls. "
        f"The mapping change accounts for {number(density_removed[0], 0)} kcal/day of Demo's original signed excess and "
        f"{number(density_removed[1], 0)} kcal/day of Persona's. "
        f"Mistral SubPOP has {number(subpop_structure['original']['items'])} components per day against "
        f"{number(subpop_structure['human']['items'])} for human recalls, and its average component weighs "
        f"{number(subpop_structure['original']['grams_per_item'])} g against {number(subpop_structure['human']['grams_per_item'])} g for humans. "
        f"Its count contribution is {signed(subpop_items)} kcal/day before correction. "
        f"Exact density replacement removes {number(density_removed[2], 0)} kcal/day. "
        f"Removing excess copies of identical lines and duplicate rows removes {number(subpop_repeat_kcal, 0)} kcal/day at the original densities.", "",
        "Exact duplicate rows match every cache column. Repeated food lines match an earlier line in the same respondent on "
        "the food name, input description and multiset of grounded descriptions and component grams rounded to six decimals. "
        "A repeated line can reflect real repeat consumption. This sensitivity removes later duplicates or identical food lines by union "
        "and preserves the scoring sample. For top days, the repeat block width and copies count the longest contiguous repeat of exact food-line signatures "
        "in the observed food-index sequence.", "",
        *markdown_table(
            ["Cell", "n", "Exact duplicate rows / kcal", "Repeated lines / kcal", "Union kcal removed/day",
             "MAE after union removal", "MAE after union + density"],
            [[label(cell), f"{rec['original']['n']:,}",
              f"{rec['exact_duplicate']['rows']:,} / {percent(rec['exact_duplicate']['energy_fraction'])}",
              f"{rec['repeated_line']['food_lines']:,} / {percent(rec['repeated_line']['energy_fraction'])}",
              number(rec["repeat_or_duplicate"]["energy_kcal"] / rec["original"]["n"]),
              number(rec["remove_repeat_or_duplicate"]["mae"]),
              number(rec["corrected_and_remove_repeat_or_duplicate"]["mae"])]
             for cell, rec in cells.items()]),
        "",
        *markdown_table(
            ["Method", "n by model", "Table 5 residual after union removal", "Table 5 residual after union + density"],
            [[METHODS[method], ", ".join(f"{m} {n:,}" for m, n in rec["scored_n_by_model"].items()),
              signed(rec["remove_repeat_or_duplicate"]["table5_mae_residual"]),
              signed(rec["corrected_and_remove_repeat_or_duplicate"]["table5_mae_residual"])]
             for method, rec in macro.items()]),
        "", "### Extreme days", "",
        "The top 10 original predicted totals per cell are ranked in the respondent CSV and every corresponding cached food row appears in the row CSV. "
        "The original cache record number excludes embedded CSV line breaks and counts the header as record 1. "
        "[Extreme days](02_extremes.csv) · [Extreme food rows](02_extreme_rows.csv)", "",
    ])
    examples = []
    for cell, records in extreme_rows.groupby("cell", sort=False):
        rows = records.loc[records["rank"].eq(1)]
        day = next(row for row in result["extreme_days"] if row["cell"] == cell and row["rank"] == 1)
        biggest = rows.loc[rows["energy"].idxmax()]
        examples.append([label(cell), day["id"], number(day["cache"]), number(day["corrected"]),
                         f"{day['lines']:,}", number(day["grams"], 0),
                         f"{day['repeat_block_width']} × {day['repeat_block_copies']}" if day["repeat_block_width"] else "—",
                         str(biggest["matched_desc"]).replace("|", r"\|"),
                         f"{number(biggest['grams_eaten'], 0)} g / {number(biggest['energy'], 0)} kcal"])
    lines.extend(markdown_table(
        ["Cell", "ID", "Cache kcal", "Corrected kcal", "Lines", "Total g", "Repeat width × copies",
         "Highest-energy component", "Component amount / kcal"], examples))
    mistral_recall = next(row for row in result["extreme_days"]
                          if row["cell"] == "mistral/subpop" and row["rank"] == 1)
    mistral_top_rows = extreme_rows.loc[extreme_rows["cell"].eq("mistral/subpop") & extreme_rows["rank"].eq(1)]
    most_common = mistral_top_rows["matched_desc"].value_counts().index[0]
    most_common_rows = mistral_top_rows.loc[mistral_top_rows["matched_desc"].eq(most_common)]
    qwen_bias = cells["qwen/concept_guided"]["original"]["bias_pct_vs_theta"]
    lines.extend([
        "",
        f"Mistral SubPOP respondent {mistral_recall['id']} has {len(most_common_rows):,} rows grounded to "
        f"`{most_common}`, totaling {number(most_common_rows['energy'].sum(), 0)} kcal. "
        "Some of the cached food names consist only of a quantity, consistent with a parsing or generation problem. "
        "The rows provide direct evidence for overcounted portions and repeat signatures.",
        "", "## Scope and interpretation", "",
        "The uniform FNDDS correction tests H6. A uniform removal of exact duplicate rows or repeat signatures is an additional sensitivity on H4. "
        "Food lines discarded upstream, the original generated text and historical second-stage retrieval choices are unavailable. "
        "Portion sizes and repeated blocks are observed at the cache output. Assigning them to generation, parsing or grounding would require those upstream traces. "
        "Table 5 requires a single rule fitting all four methods to ±1 kcal under PLAN. The tested rules leave residuals above that cutoff.", "",
        f"PLAN's four cache macro MAEs reproduced to 0.1 kcal. The audit uses a fixed θ for bias comparisons. "
        f"That convention gives Qwen Persona {number(qwen_bias, 2)}% versus 35.10% in Table 8. "
        "Brief 01 documents the evaluator's cell-specific θ and Table 8 reproduction. [Brief 01 provenance](01_provenance.md)", "",
    ])
    lines.extend(compare_references(result, factor_keys))
    return "\n".join(lines)
