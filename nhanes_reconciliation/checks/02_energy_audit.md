# NHANES energy-mapping audit

1. The mismatch rule flags 257 descriptions, 9.64% of rows and 8.90% of predicted kcal. All exact-description replacements remove 3.08% of cache energy net.
2. For Llama, the largest corrected log-decomposition term is kcal per gram (Demo-only), kcal per gram (Persona-guided), grams per item (Domain-FT), kcal per gram (SubPOP-FT). The same breakdown for Mistral is kcal per gram (Demo-only), kcal per gram (Persona-guided), grams per item (Domain-FT), item count (SubPOP-FT).
3. For GPT-4o-mini the largest term is kcal per gram (Demo-only), kcal per gram (Persona-guided). For Qwen it is kcal per gram (Demo-only), kcal per gram (Persona-guided), grams per item (Domain-FT), kcal per gram (SubPOP-FT).
4. On paired respondents, all four models kept their direction. The equal-model Persona − Demo MAE gap goes from -109.3 to -52.1 kcal.
5. Corrected macro MAEs are 1,794.0 Demo, 1,739.3 Persona, 797.1 Domain-FT and 3,376.4 SubPOP-FT. Closer to Table 5 for Demo-only, SubPOP-FT. Farther away for Persona-guided, Domain-FT.

**Revision.** Brief 03 gives precedence to the best-covered release, adds exact fallbacks, reruns the mismatch, scoring and decomposition tables, and adds fuzzy sensitivity alongside the 2015–2016 comparison. [Coverage and review](03_reference_coverage.md)

## Density and reference

The simulator writes the grounded component name from `comp.match` and the nutrient profile from a second search for that name. It rescales each component's grams to the LLM's reported line portion before computing nutrient totals. The correction keeps each cache row and its signed grams and substitutes the USDA energy density on exact description after case folding and collapsing whitespace. Scoring gives precedence to FNDDS 2021-2023. [USDA FNDDS download](https://fdc.nal.usda.gov/download-datasets/)

The 2,243,710 rows contain 10,365 recorded descriptions (10,267 normalized). Of the recorded spellings, 4,230 have an exact USDA density. Among 10,192 descriptions with nonzero grams, 10,192 admit one constant six-nutrient profile under ±0.005 rounding per cached row total. For each nutrient, the profile estimate is the midpoint of that interval where it exists and the row median otherwise. Zero-gram rows have zero nutrients and contribute to row counts. Negative grams retain their sign in scoring and yield a density by dividing signed nutrient totals by signed grams.

The median absolute difference from 4 × protein + 4 × carb + 9 × fat is 1.40 kcal/100 g, and 482 descriptions exceed 20 kcal/100 g. Alcohol, food-specific factors and rounding can change the residual. The CSV gives min, median and max for all nutrients and the Atwater check, plus each description's share of each cell's original kcal. [Density table](02_density_table.csv)

A mismatch exceeds both 25% of the USDA value and 20 kcal/100 g in absolute terms, using 20 as the operative cutoff for a zero reference. Scoring replaces all exact joins, including small differences below the flag threshold. Unmatched descriptions retain 6.67% of total original energy across 8.90% of rows.

| Cell | Flagged rows | Flagged kcal | Unmatched rows | Unmatched kcal | Flagged net kcal removed/day | All net kcal removed/day |
| --- | --- | --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 10.70% | 13.93% | 15.38% | 9.65% | +152.8 | +154.4 |
| gpt4o-mini / Persona-guided | 9.10% | 9.69% | 6.42% | 4.62% | +60.5 | +54.4 |
| llama / Demo-only | 10.00% | 6.12% | 11.39% | 9.92% | +74.5 | +77.5 |
| llama / Persona-guided | 9.14% | 6.58% | 6.48% | 5.89% | +12.6 | +8.7 |
| llama / Domain-FT | 7.36% | 13.34% | 7.39% | 1.50% | +71.8 | +70.7 |
| llama / SubPOP-FT | 8.03% | 6.58% | 9.08% | 6.76% | +111.8 | +118.3 |
| mistral / Demo-only | 6.75% | 6.46% | 8.26% | 4.44% | +88.2 | +109.3 |
| mistral / Persona-guided | 9.49% | 7.18% | 6.98% | 4.42% | -38.7 | -34.9 |
| mistral / Domain-FT | 7.78% | 13.59% | 7.27% | 1.99% | +91.5 | +92.7 |
| mistral / SubPOP-FT | 12.29% | 9.86% | 7.66% | 6.60% | +366.3 | +375.6 |
| qwen / Demo-only | 10.10% | 10.53% | 13.67% | 12.15% | +90.6 | +94.2 |
| qwen / Persona-guided | 8.26% | 7.91% | 11.75% | 9.62% | +60.0 | +61.7 |
| qwen / Domain-FT | 7.40% | 12.16% | 7.74% | 1.70% | +75.3 | +78.4 |
| qwen / SubPOP-FT | 12.59% | 13.97% | 11.12% | 9.70% | +145.5 | +149.0 |

### Nutrient-profile attribution

Each flagged description is compared to complete six-nutrient profiles within the release supplying its reference energy. Distances are Euclidean after scaling energy by 100 kcal and each macro by 10 g per 100 g. Candidate priority is compatibility with all six rounding intervals, then proximity within 2 kcal and 0.25 g for every macro, then the nearest profile without a tolerance. The candidate counts record tied or ambiguous profiles. An approximate nearest profile alone has weak attribution.

The match classes were 246 rounding-compatible, 4 close and 7 nearest only. Among 185 unique rounding-compatible or close candidates, 38 are adjacent in food-code order and 36 alphabetically. Median rank distances are 12 and 8, respectively. 129 share the first two food-code digits. Median description token Jaccard overlap is 0.40. The rank distances and food-code prefixes indicate that nearby descriptions and related food codes are common among these candidates. The released files omit the embeddings and retrieval index needed to reconstruct embedding neighbours.

`Apple, raw` is 160 kcal/100 g in the cache and 61 in FNDDS 2021-2023. `Coffee, brewed` is 23 kcal/100 g in the cache and 1 in FNDDS 2021-2023. `Almonds, unroasted` is 626 kcal/100 g in the cache and 626 in FNDDS 2021-2023.

| Flagged description | Rows | Cache kcal/100 g | USDA kcal/100 g | Net cache kcal removed | Candidate profile | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| Apple, raw | 80,542 | 160.00 | 61.00 | +7,946,230.2 | Avocado, raw | rounding-compatible |
| Coffee, brewed | 39,837 | 23.00 | 1.00 | +1,937,474.7 | Coffee, macchiato | rounding-compatible |
| Milk, human | 7,885 | 0.00 | 70.00 | -1,758,171.1 | Tea, hot, leaf, green, decaffeinated | rounding-compatible |
| Pineapple, raw | 2,523 | 347.00 | 60.00 | +832,532.9 | Pineapple, dried | rounding-compatible |
| Peanut butter | 11,955 | 421.00 | 598.00 | -761,665.8 | Pie, peanut butter cream | rounding-compatible |
| Tortilla, flour | 16,232 | 218.00 | 306.00 | -660,138.0 | Tortilla, corn | rounding-compatible |
| Blueberries, raw | 2,755 | 317.00 | 64.00 | +500,602.0 | Blueberries, dried | rounding-compatible |
| Mango, raw | 750 | 319.00 | 60.00 | +247,699.8 | Mango, dried | rounding-compatible |
| Wine, red | 5,437 | 49.00 | 85.00 | -245,299.5 | Wine, light | rounding-compatible |
| Beer, light | 1,547 | 58.00 | 29.00 | +243,185.3 | Beer, higher alcohol | rounding-compatible |
| Orange juice, 100%, with calcium added, frozen, reconstituted | 957 | 148.00 | 42.00 | +229,647.9 | Orange juice, 100%, frozen, not reconstituted | rounding-compatible |
| Milk shake, fast food, chocolate | 232 | 480.00 | 150.00 | +217,595.4 | Waffle, chocolate, fast food / restaurant | rounding-compatible |
| Fruit juice drink | 2,135 | 51.00 | 10.00 | +182,174.7 | Fruit smoothie juice drink, no dairy | rounding-compatible |
| Muffin, oatmeal | 1,524 | 269.00 | 370.00 | -174,994.8 | Bread, oatmeal | rounding-compatible |
| Pear, raw | 725 | 262.00 | 59.00 | +174,491.7 | Pear, dried | rounding-compatible |
| Coffee creamer, liquid | 1,438 | 482.00 | 136.00 | +170,494.5 | Coffee creamer, powder, flavored | rounding-compatible |
| Soup, chicken | 2,568 | 91.00 | 40.00 | +161,081.3 | Soup, cream of chicken | rounding-compatible |
| Sushi, NFS | 1,172 | 381.00 | 94.00 | +150,146.0 | Cheese, NFS | rounding-compatible |
| Coffee creamer, liquid, flavored | 1,773 | 482.00 | 251.00 | +129,237.6 | Coffee creamer, powder, flavored | rounding-compatible |
| Fruit flavored drink | 2,027 | 39.00 | 64.00 | -126,701.0 | Fruit juice drink, light | rounding-compatible |
| Ham | 3,205 | 195.00 | 117.00 | +124,959.6 | Ham, prosciutto | rounding-compatible |
| Tea, iced, instant, black, unsweetened | 69 | 401.00 | 1.00 | +123,452.0 | Tea, iced, instant, black, pre-sweetened, dry | rounding-compatible |
| Macaroni or noodles with cheese | 760 | 158.00 | 223.00 | -98,352.1 | Macaroni or noodles, creamed, with cheese | rounding-compatible |
| Ranch dressing | 875 | 160.00 | 430.00 | -92,963.0 | Salad dressing, light, NFS | rounding-compatible |
| Yogurt, Greek, low fat milk, plain | 2,373 | 94.00 | 67.00 | +92,393.9 | Yogurt, Greek, whole milk, plain | rounding-compatible |
| Soup, beef | 294 | 251.00 | 47.00 | +91,398.1 | Beef, pot roast | rounding-compatible |
| Lemonade, fruit juice drink | 1,700 | 21.00 | 46.00 | -87,564.6 | Lemonade, fruit juice drink, light | rounding-compatible |
| Pork, ribs | 378 | 181.00 | 254.00 | -80,297.1 | Pork, roast | rounding-compatible |
| Tea, iced, bottled, black | 390 | 1.00 | 45.00 | -66,285.6 | Tea, hot, leaf, black | rounding-compatible |
| Cheese, Mozzarella, NFS | 1,994 | 381.00 | 296.00 | +63,545.7 | Cheese, NFS | rounding-compatible |

The table ranks the 30 flagged descriptions by absolute net change in kcal summed across all cells. A negative removal means the correction adds energy. The JSON also ranks all exact-description changes, including below-threshold changes. [Machine-readable results](02_results.json)

### Independent human checks

CDC Day 2 measured food and beverage weights reproduced `ingr_amount_proc` within 0.00010 g across 6,984 days. The median absolute difference from summing the rounded ingredient-list grams is 0.62 g. CDC's measured `DR2ILINE` records provide the original human food-line counts. The released `ingr_descr_eng` records provide ingredient-description counts, including lines which display 0 g after rounding. Some released ingredients have descriptions outside the FNDDS survey-food names. [CDC Day 2 individual foods documentation](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DR2IFF_I.htm)

Reconstructing CDC Day 2 energy with the FNDDS food codes and reported weights gives a 1.33 kcal MAE (n=6,984) against the sum of CDC's published line energy. This compares the same food codes using the 2015–2016 FNDDS and CDC archives.

For a cross-check with released human totals, NNLS fit 930 descriptions using 6,716 Day 1 recalls and a pooled density for low-support ingredient grams. Each fitted description appears with positive grams on at least 20 training days. A seeded 25% sample of eligible Day 2 respondents was held out by respondent ID, with their Day 1 recalls excluded from the fit. Fitted descriptions cover 90.41% of held-out ingredient grams. Exact FNDDS names among those fitted descriptions cover 80.15%. Across 661 shared descriptions, NNLS differs from USDA by 82.56 kcal/100 g MAE (median absolute difference 32.84). The held-out substitution uses 2015–2016 FNDDS on the shared names and the original NNLS estimates for all other grams.

| Held-out condition | n | NNLS MAE | FNDDS substitution MAE |
| --- | --- | --- | --- |
| All | 1,746 | 190.6 | 191.5 |
| ≥90% of grams supported | 1,120 | 147.8 | 132.8 |
| All grams supported | 301 | 132.7 | 39.6 |

## Respondent scoring

Unweighted respondent means use the upstream per-cell inner joins. The 43 blank Day 2 energy totals become zeros, giving θ = 1,755.13 kcal over 7,027 respondents. Bias is absolute percent deviation of the predicted mean from that fixed θ. Signed error subtracts the observed mean of the cell's evaluated respondents.

| Cell | n | MAE cache → corrected | Signed error cache → corrected | Predicted mean cache → corrected | Absolute bias cache → corrected |
| --- | --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 6,891 | 786.2 → 739.8 | 322.2 → 167.8 | 2,100.6 → 1,946.3 | 19.68% → 10.89% |
| gpt4o-mini / Persona-guided | 7,027 | 813.2 → 800.5 | 295.7 → 241.3 | 2,050.8 → 1,996.4 | 16.85% → 13.75% |
| llama / Demo-only | 6,994 | 3,777.8 → 3,698.9 | 3,757.4 → 3,679.9 | 5,514.1 → 5,436.5 | 214.17% → 209.75% |
| llama / Persona-guided | 7,027 | 3,306.1 → 3,302.1 | 3,265.4 → 3,256.7 | 5,020.5 → 5,011.9 | 186.05% → 185.56% |
| llama / Domain-FT | 7,027 | 749.5 → 747.3 | -160.8 → -231.4 | 1,594.4 → 1,523.7 | 9.16% → 13.19% |
| llama / SubPOP-FT | 6,164 | 3,064.3 → 2,952.3 | 3,020.6 → 2,902.3 | 4,844.9 → 4,726.6 | 176.04% → 169.30% |
| mistral / Demo-only | 7,027 | 1,980.1 → 1,887.3 | 1,901.4 → 1,792.1 | 3,656.5 → 3,547.3 | 108.33% → 102.11% |
| mistral / Persona-guided | 7,025 | 1,741.1 → 1,792.0 | 1,582.3 → 1,617.1 | 3,337.4 → 3,372.3 | 90.15% → 92.14% |
| mistral / Domain-FT | 7,027 | 940.5 → 916.0 | -48.6 → -141.2 | 1,706.5 → 1,613.9 | 2.77% → 8.05% |
| mistral / SubPOP-FT | 7,027 | 6,659.6 → 6,308.2 | 6,312.3 → 5,936.6 | 8,067.4 → 7,691.8 | 359.65% → 338.25% |
| qwen / Demo-only | 7,027 | 847.4 → 850.0 | 208.9 → 114.7 | 1,964.1 → 1,869.8 | 11.90% → 6.54% |
| qwen / Persona-guided | 7,027 | 1,077.1 → 1,062.8 | 616.5 → 554.9 | 2,371.6 → 2,310.0 | 35.13% → 31.61% |
| qwen / Domain-FT | 7,027 | 724.8 → 727.9 | -160.5 → -238.9 | 1,594.6 → 1,516.2 | 9.15% → 13.61% |
| qwen / SubPOP-FT | 7,000 | 893.2 → 868.6 | 312.5 → 163.5 | 2,072.2 → 1,923.2 | 18.07% → 9.58% |

| Method | n by model | Cache MAE | Corrected MAE | Table 5 MAE | Cache residual | Corrected residual | Signed error cache → corrected | Predicted mean cache → corrected | Bias cache → corrected |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Demo-only | gpt4o-mini 6,891, llama 6,994, mistral 7,027, qwen 7,027 | 1,847.9 | 1,794.0 | 1,257.2 | +590.7 | +536.8 | +1,547.5 → +1,438.6 | 3,308.8 → 3,200.0 | 88.52% → 82.32% |
| Persona-guided | gpt4o-mini 7,027, llama 7,027, mistral 7,025, qwen 7,027 | 1,734.4 | 1,739.3 | 1,417.5 | +316.9 | +321.8 | +1,440.0 → +1,417.5 | 3,195.1 → 3,172.7 | 82.04% → 80.76% |
| Domain-FT | llama 7,027, mistral 7,027, qwen 7,027 | 804.9 | 797.1 | 815.0 | -10.1 | -17.9 | -123.3 → -203.9 | 1,631.8 → 1,551.3 | 7.02% → 11.62% |
| SubPOP-FT | llama 6,164, mistral 7,027, qwen 7,000 | 3,539.0 | 3,376.4 | 920.1 | +2,618.9 | +2,456.3 | +3,215.1 → +3,000.8 | 4,994.8 → 4,780.5 | 184.59% → 172.38% |

Macro means give every available model equal weight. The paired comparisons use each model's intersection of Demo and Persona respondent IDs. The macro bootstrap resamples shared respondent IDs from the union and recomputes the four within-model means with equal model weight. All intervals are paired 95% percentiles across 2,000 replicates with seed 0. The separate-sample difference subtracts per-cell MAEs from the previous table.

| Model | Paired n | Paired cache gap [95% CI] | Paired corrected gap [95% CI] | Separate sample cache → corrected |
| --- | --- | --- | --- | --- |
| gpt4o-mini | 6,891 | +38.1 [+19.7, +57.2] | +67.1 [+49.1, +85.2] | +27.0 → +60.7 |
| llama | 6,994 | -465.8 [-536.6, -392.3] | -393.0 [-468.2, -313.5] | -471.7 → -396.9 |
| mistral | 7,025 | -239.0 [-287.3, -188.6] | -95.3 [-152.3, -36.0] | -239.0 → -95.3 |
| qwen | 7,027 | +229.7 [+182.9, +274.8] | +212.8 [+166.6, +258.4] | +229.7 → +212.8 |
| macro | 7,027 | -109.3 [-138.5, -80.8] | -52.1 [-83.2, -21.2] | -113.5 → -54.7 |

## Signed-error decomposition and repetition

Cache items are grounded component rows and cache food lines are distinct food indices that survived grounding and retrieval. Human items are released ingredient-description lines and human food lines are original CDC food/component records with measured grams. The comparison keeps each cell's evaluated sample and uses zero items, lines and mass for blank human days, excluding their 43 placeholder lines of `Milk, human 0g`. A day with no published grounded rows is absent from the cell's scoring sample.

Mean energy equals mean items × (total grams ÷ total items) × (total kcal ÷ total grams). The differences of the three logarithms sum to the log ratio of mean energy. Multiplying these terms by the logarithmic mean of predicted and observed energy gives additive contributions in kcal/day. The density term includes both food mix and mapping errors. The difference between corrected and original predicted means isolates the mapping change given the original grams. The corrected decomposition uses the same items and portions. These are accounting contributions, and their magnitudes depend on the underlying mix and units.

| Cell | n | Items human → cache | Food lines human → cache | Grams human → cache | g/item human → cache | kcal/g human → cache → corrected | Cache contributions, count / portion / density | Corrected contributions, count / portion / density |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 6,891 | 18.8 → 16.6 | 14.3 → 11.4 | 2,598.5 → 1,948.0 | 138.2 → 117.2 | 0.68 → 1.08 → 1.00 | -238.9 / -318.6 / +879.7 | -229.8 / -306.5 / +704.1 |
| gpt4o-mini / Persona-guided | 7,027 | 18.6 → 14.4 | 14.2 → 11.4 | 2,564.3 → 1,725.7 | 138.2 → 120.2 | 0.68 → 1.19 → 1.16 | -487.5 / -264.7 / +1,047.9 | -480.8 / -261.1 / +983.2 |
| llama / Demo-only | 6,994 | 18.6 → 22.9 | 14.2 → 17.5 | 2,567.5 → 3,225.9 | 138.2 → 140.7 | 0.68 → 1.71 → 1.69 | +691.2 / +58.7 / +3,007.6 | +685.4 / +58.2 / +2,936.3 |
| llama / Persona-guided | 7,027 | 18.6 → 21.9 | 14.2 → 17.9 | 2,564.3 → 2,993.1 | 138.2 → 136.7 | 0.68 → 1.68 → 1.67 | +514.6 / -34.2 / +2,785.0 | +514.1 / -34.2 / +2,776.9 |
| llama / Domain-FT | 7,027 | 18.6 → 21.3 | 14.2 → 21.0 | 2,564.3 → 2,168.3 | 138.2 → 101.7 | 0.68 → 0.74 → 0.70 | +231.9 / -512.6 / +120.0 | +226.8 / -501.4 / +43.1 |
| llama / SubPOP-FT | 6,164 | 19.1 → 23.8 | 14.4 → 20.2 | 2,668.9 → 3,094.0 | 139.9 → 130.2 | 0.68 → 1.57 → 1.53 | +677.7 / -220.5 / +2,563.4 | +668.0 / -217.4 / +2,451.6 |
| mistral / Demo-only | 7,027 | 18.6 → 22.9 | 14.2 → 17.3 | 2,564.3 → 2,987.5 | 138.2 → 130.7 | 0.68 → 1.22 → 1.19 | +539.9 / -144.2 / +1,505.7 | +530.8 / -141.8 / +1,403.1 |
| mistral / Persona-guided | 7,025 | 18.6 → 20.2 | 14.2 → 15.5 | 2,564.3 → 2,742.9 | 138.2 → 135.9 | 0.68 → 1.22 → 1.23 | +206.9 / -41.2 / +1,416.5 | +208.1 / -41.4 / +1,450.4 |
| mistral / Domain-FT | 7,027 | 18.6 → 20.1 | 14.2 → 19.7 | 2,564.3 → 2,323.4 | 138.2 → 115.6 | 0.68 → 0.73 → 0.69 | +137.6 / -308.4 / +122.2 | +133.9 / -300.0 / +24.9 |
| mistral / SubPOP-FT | 7,027 | 18.6 → 72.0 | 14.2 → 58.2 | 2,564.3 → 6,500.6 | 138.2 → 90.2 | 0.68 → 1.24 → 1.18 | +5,612.8 / -1,763.3 / +2,462.7 | +5,449.2 / -1,711.9 / +2,199.4 |
| qwen / Demo-only | 7,027 | 18.6 → 14.5 | 14.2 → 11.4 | 2,564.3 → 1,508.8 | 138.2 → 103.9 | 0.68 → 1.30 → 1.24 | -455.0 / -530.3 / +1,194.2 | -443.8 / -517.2 / +1,075.7 |
| qwen / Persona-guided | 7,027 | 18.6 → 15.4 | 14.2 → 12.4 | 2,564.3 → 1,741.0 | 138.2 → 113.2 | 0.68 → 1.36 → 1.33 | -385.3 / -407.8 / +1,409.5 | -380.0 / -402.2 / +1,337.0 |
| qwen / Domain-FT | 7,027 | 18.6 → 19.6 | 14.2 → 19.2 | 2,564.3 → 2,204.8 | 138.2 → 112.6 | 0.68 → 0.72 → 0.69 | +90.2 / -343.0 / +92.3 | +88.0 / -334.7 / +7.7 |
| qwen / SubPOP-FT | 7,000 | 18.6 → 17.2 | 14.2 → 14.3 | 2,571.0 → 1,841.5 | 138.1 → 107.2 | 0.68 → 1.13 → 1.04 | -153.6 / -484.4 / +950.4 | -147.8 / -466.3 / +777.6 |

The Llama prompting cells remain at 1.67–1.69 kcal/g after correction versus 0.68 kcal/g in human recalls. The mapping change accounts for 78 kcal/day of Demo's original signed excess and 9 kcal/day of Persona's. Mistral SubPOP has 72.0 components per day against 18.6 for human recalls, and its average component weighs 90.2 g against 138.2 g for humans. Its count contribution is +5,612.8 kcal/day before correction. Exact density replacement removes 376 kcal/day. Removing excess copies of identical lines and duplicate rows removes 2,435 kcal/day at the original densities.

Exact duplicate rows match every cache column. Repeated food lines match an earlier line in the same respondent on the food name, input description and multiset of grounded descriptions and component grams rounded to six decimals. A repeated line can reflect real repeat consumption. This sensitivity removes later duplicates or identical food lines by union and preserves the scoring sample. For top days, the repeat block width and copies count the longest contiguous repeat of exact food-line signatures in the observed food-index sequence.

| Cell | n | Exact duplicate rows / kcal | Repeated lines / kcal | Union kcal removed/day | MAE after union removal | MAE after union + density |
| --- | --- | --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 6,891 | 370 / 0.47% | 335 / 0.01% | 10.2 | 780.9 | 735.7 |
| gpt4o-mini / Persona-guided | 7,027 | 322 / 0.34% | 603 / 0.23% | 11.7 | 810.7 | 797.2 |
| llama / Demo-only | 6,994 | 271 / 0.26% | 4,087 / 0.71% | 53.9 | 3,727.1 | 3,636.7 |
| llama / Persona-guided | 7,027 | 204 / 0.16% | 8,619 / 2.74% | 145.4 | 3,168.9 | 3,145.8 |
| llama / Domain-FT | 7,027 | 6 / 0.01% | 28 / 0.01% | 0.3 | 749.4 | 747.2 |
| llama / SubPOP-FT | 6,164 | 164 / 0.13% | 8,746 / 2.46% | 125.5 | 2,944.4 | 2,848.3 |
| mistral / Demo-only | 7,027 | 449 / 0.38% | 9,420 / 2.25% | 95.8 | 1,900.6 | 1,800.9 |
| mistral / Persona-guided | 7,025 | 477 / 0.45% | 8,399 / 2.20% | 88.3 | 1,667.7 | 1,631.9 |
| mistral / Domain-FT | 7,027 | 10 / 0.01% | 295 / 0.16% | 3.0 | 940.1 | 915.8 |
| mistral / SubPOP-FT | 7,027 | 1,583 / 0.41% | 165,674 / 29.77% | 2,435.1 | 4,357.9 | 4,179.9 |
| qwen / Demo-only | 7,027 | 19 / 0.01% | 670 / 0.71% | 14.1 | 834.0 | 836.6 |
| qwen / Persona-guided | 7,027 | 51 / 0.05% | 4,401 / 5.08% | 121.6 | 964.7 | 951.1 |
| qwen / Domain-FT | 7,027 | 7 / 0.01% | 1 / 0.00% | 0.2 | 724.7 | 727.8 |
| qwen / SubPOP-FT | 7,000 | 13 / 0.01% | 4,872 / 1.50% | 31.4 | 870.0 | 847.6 |

| Method | n by model | Table 5 residual after union removal | Table 5 residual after union + density |
| --- | --- | --- | --- |
| Demo-only | gpt4o-mini 6,891, llama 6,994, mistral 7,027, qwen 7,027 | +553.4 | +495.3 |
| Persona-guided | gpt4o-mini 7,027, llama 7,027, mistral 7,025, qwen 7,027 | +235.5 | +214.0 |
| Domain-FT | llama 7,027, mistral 7,027, qwen 7,027 | -10.3 | -18.1 |
| SubPOP-FT | llama 6,164, mistral 7,027, qwen 7,000 | +1,804.0 | +1,705.2 |

### Extreme days

The top 10 original predicted totals per cell are ranked in the respondent CSV and every corresponding cached food row appears in the row CSV. The original cache record number excludes embedded CSV line breaks and counts the header as record 1. [Extreme days](02_extremes.csv) · [Extreme food rows](02_extreme_rows.csv)

| Cell | ID | Cache kcal | Corrected kcal | Lines | Total g | Repeat width × copies | Highest-energy component | Component amount / kcal |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 89290 | 6,303.7 | 6,025.1 | 12 | 3,840 | — | Burrito, beef, with beans and rice, cheese | 600 g / 1,308 kcal |
| gpt4o-mini / Persona-guided | 84380 | 9,679.3 | 9,697.0 | 16 | 5,155 | — | Peanut butter sandwich, with regular peanut butter, on white bread | 250 g / 955 kcal |
| llama / Demo-only | 88891 | 30,818.8 | 31,481.1 | 23 | 12,910 | — | Pizza with pepperoni, from restaurant or fast food, NS as to type of crust | 1,100 g / 3,102 kcal |
| llama / Persona-guided | 84142 | 52,957.7 | 51,834.2 | 17 | 19,665 | — | Hamburger, from fast food, 1 large patty | 2,000 g / 5,780 kcal |
| llama / Domain-FT | 88002 | 5,636.6 | 1,806.1 | 29 | 2,666 | — | Tea, iced, instant, black, unsweetened | 870 g / 3,489 kcal |
| llama / SubPOP-FT | 84710 | 38,719.8 | 39,704.8 | 55 | 15,065 | — | Beef, bacon, cooked | 150 g / 674 kcal |
| mistral / Demo-only | 91339 | 15,808.6 | 15,747.9 | 16 | 9,315 | — | Ice cream, vanilla | 4,800 g / 9,936 kcal |
| mistral / Persona-guided | 84668 | 27,970.7 | 28,078.5 | 113 | 28,690 | — | Lard | 240 g / 2,165 kcal |
| mistral / Domain-FT | 89020 | 11,647.0 | 897.4 | 17 | 5,068 | — | Tea, iced, instant, black, unsweetened | 2,640 g / 10,586 kcal |
| mistral / SubPOP-FT | 84214 | 73,841.6 | 73,632.6 | 93 | 9,201 | 1 × 80 | Lard | 100 g / 902 kcal |
| qwen / Demo-only | 84193 | 32,255.0 | 32,106.5 | 65 | 48,830 | 1 × 59 | Infant formula, NFS | 800 g / 528 kcal |
| qwen / Persona-guided | 85428 | 44,019.0 | 44,019.0 | 73 | 65,700 | 1 × 73 | Infant formula, Enfamil Gentlease, ready-to-feed | 900 g / 603 kcal |
| qwen / Domain-FT | 90973 | 7,046.3 | 2,297.9 | 26 | 4,066 | — | Tea, iced, instant, black, unsweetened | 1,080 g / 4,331 kcal |
| qwen / SubPOP-FT | 85002 | 51,006.9 | 50,814.4 | 94 | 9,645 | 12 × 2 | Popcorn, movie theater, with added butter | 50 g / 328 kcal |

Mistral SubPOP respondent 84214 has 80 rows grounded to `Lard`, totaling 72,160 kcal. Some of the cached food names consist only of a quantity, consistent with a parsing or generation problem. The rows provide direct evidence for overcounted portions and repeat signatures.

## Scope and interpretation

The uniform FNDDS correction tests H6. A uniform removal of exact duplicate rows or repeat signatures is an additional sensitivity on H4. Food lines discarded upstream, the original generated text and historical second-stage retrieval choices are unavailable. Portion sizes and repeated blocks are observed at the cache output. Assigning them to generation, parsing or grounding would require those upstream traces. Table 5 requires a single rule fitting all four methods to ±1 kcal under PLAN. The tested rules leave residuals above that cutoff.

PLAN's four cache macro MAEs reproduced to 0.1 kcal. The audit uses a fixed θ for bias comparisons. That convention gives Qwen Persona 35.13% versus 35.10% in Table 8. Brief 01 documents the evaluator's cell-specific θ and Table 8 reproduction. [Brief 01 provenance](01_provenance.md)

## Comparison with the 2015–2016 reference and fuzzy sensitivity

The three reference scenarios use the same cache rows and paired samples. Each score below shows MAE, signed error, predicted mean and absolute bias against the fixed human mean.

| Cell | n | 2015–2016 exact | Best exact | Best exact + fuzzy |
| --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 6,891 | 737.4 / +157.2 / 1,935.6 / 10.28% | 739.8 / +167.8 / 1,946.3 / 10.89% | 739.6 / +167.3 / 1,945.8 / 10.86% |
| gpt4o-mini / Persona-guided | 7,027 | 802.2 / +240.8 / 1,995.9 / 13.72% | 800.5 / +241.3 / 1,996.4 / 13.75% | 800.5 / +241.5 / 1,996.6 / 13.76% |
| llama / Demo-only | 6,994 | 3,667.9 / +3,647.8 / 5,404.5 / 207.93% | 3,698.9 / +3,679.9 / 5,436.5 / 209.75% | 3,697.8 / +3,678.7 / 5,435.4 / 209.69% |
| llama / Persona-guided | 7,027 | 3,295.9 / +3,250.0 / 5,005.2 / 185.17% | 3,302.1 / +3,256.7 / 5,011.9 / 185.56% | 3,301.3 / +3,255.9 / 5,011.0 / 185.50% |
| llama / Domain-FT | 7,027 | 746.3 / -233.2 / 1,521.9 / 13.29% | 747.3 / -231.4 / 1,523.7 / 13.19% | 747.3 / -231.4 / 1,523.7 / 13.18% |
| llama / SubPOP-FT | 6,164 | 2,922.5 / +2,871.3 / 4,695.6 / 167.54% | 2,952.3 / +2,902.3 / 4,726.6 / 169.30% | 2,953.7 / +2,903.6 / 4,728.0 / 169.38% |
| mistral / Demo-only | 7,027 | 1,873.3 / +1,774.8 / 3,530.0 / 101.12% | 1,887.3 / +1,792.1 / 3,547.3 / 102.11% | 1,886.6 / +1,791.4 / 3,546.6 / 102.07% |
| mistral / Persona-guided | 7,025 | 1,792.5 / +1,617.9 / 3,373.1 / 92.18% | 1,792.0 / +1,617.1 / 3,372.3 / 92.14% | 1,792.1 / +1,617.2 / 3,372.4 / 92.14% |
| mistral / Domain-FT | 7,027 | 915.5 / -142.9 / 1,612.2 / 8.14% | 916.0 / -141.2 / 1,613.9 / 8.05% | 916.0 / -141.2 / 1,613.9 / 8.05% |
| mistral / SubPOP-FT | 7,027 | 6,274.1 / +5,894.2 / 7,649.3 / 335.83% | 6,308.2 / +5,936.6 / 7,691.8 / 338.25% | 6,310.7 / +5,939.2 / 7,694.4 / 338.39% |
| qwen / Demo-only | 7,027 | 854.0 / +90.1 / 1,845.3 / 5.14% | 850.0 / +114.7 / 1,869.8 / 6.54% | 849.6 / +114.1 / 1,869.2 / 6.50% |
| qwen / Persona-guided | 7,027 | 1,064.1 / +551.4 / 2,306.6 / 31.42% | 1,062.8 / +554.9 / 2,310.0 / 31.61% | 1,062.1 / +553.8 / 2,308.9 / 31.55% |
| qwen / Domain-FT | 7,027 | 727.9 / -243.6 / 1,511.5 / 13.88% | 727.9 / -238.9 / 1,516.2 / 13.61% | 727.9 / -238.8 / 1,516.3 / 13.61% |
| qwen / SubPOP-FT | 7,000 | 868.6 / +134.1 / 1,893.9 / 7.91% | 868.6 / +163.5 / 1,923.2 / 9.58% | 868.1 / +162.7 / 1,922.5 / 9.54% |

Macro cells show MAE and signed residual versus Table 5 in kcal, with equal weight per model.

| Method | n by model | Table 5 MAE | 2015–2016 exact | Best exact | Best exact + fuzzy |
| --- | --- | --- | --- | --- | --- |
| Demo-only | gpt4o-mini 6,891, llama 6,994, mistral 7,027, qwen 7,027 | 1,257.2 | 1,783.2 / +526.0 | 1,794.0 / +536.8 | 1,793.4 / +536.2 |
| Persona-guided | gpt4o-mini 7,027, llama 7,027, mistral 7,025, qwen 7,027 | 1,417.5 | 1,738.7 / +321.2 | 1,739.3 / +321.8 | 1,739.0 / +321.5 |
| Domain-FT | llama 7,027, mistral 7,027, qwen 7,027 | 815.0 | 796.6 / -18.4 | 797.1 / -17.9 | 797.1 / -17.9 |
| SubPOP-FT | llama 6,164, mistral 7,027, qwen 7,000 | 920.1 | 3,355.1 / +2,435.0 | 3,376.4 / +2,456.3 | 3,377.5 / +2,457.4 |

The paired Persona − Demo differences below include 95% bootstrap intervals.

| Model | Paired n | Original | 2015–2016 exact | Best exact | Best exact + fuzzy |
| --- | --- | --- | --- | --- | --- |
| gpt4o-mini | 6,891 | +38.1 [+19.7, +57.2] | +71.3 [+53.1, +89.5] | +67.1 [+49.1, +85.2] | +67.2 [+49.2, +85.5] |
| llama | 6,994 | -465.8 [-536.6, -392.3] | -368.2 [-443.7, -288.4] | -393.0 [-468.2, -313.5] | -392.6 [-467.9, -312.8] |
| mistral | 7,025 | -239.0 [-287.3, -188.6] | -80.8 [-138.4, -21.0] | -95.3 [-152.3, -36.0] | -94.5 [-151.6, -35.3] |
| qwen | 7,027 | +229.7 [+182.9, +274.8] | +210.1 [+163.7, +255.7] | +212.8 [+166.6, +258.4] | +212.6 [+166.7, +258.3] |
| macro | 7,027 | -109.3 [-138.5, -80.8] | -41.9 [-73.4, -10.7] | -52.1 [-83.2, -21.2] | -51.8 [-83.0, -20.8] |

Each decomposition entry shows kcal/g followed by signed count, portion and density contributions in kcal/day. The human and original cache amounts and terms appear in the decomposition above.

| Cell | n | 2015–2016 exact | Best exact | Best exact + fuzzy |
| --- | --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 6,891 | 0.99 / -229.2 / -305.6 / +691.9 | 1.00 / -229.8 / -306.5 / +704.1 | 1.00 / -229.8 / -306.4 / +703.5 |
| gpt4o-mini / Persona-guided | 7,027 | 1.16 / -480.8 / -261.0 / +982.6 | 1.16 / -480.8 / -261.1 / +983.2 | 1.16 / -480.8 / -261.1 / +983.4 |
| llama / Demo-only | 6,994 | 1.68 / +683.0 / +58.0 / +2,906.9 | 1.69 / +685.4 / +58.2 / +2,936.3 | 1.68 / +685.3 / +58.2 / +2,935.3 |
| llama / Persona-guided | 7,027 | 1.67 / +513.7 / -34.2 / +2,770.5 | 1.67 / +514.1 / -34.2 / +2,776.9 | 1.67 / +514.0 / -34.2 / +2,776.0 |
| llama / Domain-FT | 7,027 | 0.70 / +226.7 / -501.1 / +41.2 | 0.70 / +226.8 / -501.4 / +43.1 | 0.70 / +226.8 / -501.4 / +43.2 |
| llama / SubPOP-FT | 6,164 | 1.52 / +665.5 / -216.6 / +2,422.3 | 1.53 / +668.0 / -217.4 / +2,451.6 | 1.53 / +668.2 / -217.4 / +2,452.9 |
| mistral / Demo-only | 7,027 | 1.18 / +529.3 / -141.4 / +1,386.9 | 1.19 / +530.8 / -141.8 / +1,403.1 | 1.19 / +530.7 / -141.7 / +1,402.4 |
| mistral / Persona-guided | 7,025 | 1.23 / +208.1 / -41.4 / +1,451.2 | 1.23 / +208.1 / -41.4 / +1,450.4 | 1.23 / +208.1 / -41.4 / +1,450.5 |
| mistral / Domain-FT | 7,027 | 0.69 / +133.8 / -299.9 / +23.1 | 0.69 / +133.9 / -300.0 / +24.9 | 0.69 / +133.9 / -300.0 / +24.9 |
| mistral / SubPOP-FT | 7,027 | 1.18 / +5,430.6 / -1,706.0 / +2,169.7 | 1.18 / +5,449.2 / -1,711.9 / +2,199.4 | 1.18 / +5,450.3 / -1,712.2 / +2,201.2 |
| qwen / Demo-only | 7,027 | 1.22 / -440.8 / -513.8 / +1,044.7 | 1.24 / -443.8 / -517.2 / +1,075.7 | 1.24 / -443.7 / -517.1 / +1,074.9 |
| qwen / Persona-guided | 7,027 | 1.32 / -379.7 / -401.9 / +1,333.0 | 1.33 / -380.0 / -402.2 / +1,337.0 | 1.33 / -379.9 / -402.1 / +1,335.8 |
| qwen / Domain-FT | 7,027 | 0.69 / +87.9 / -334.2 / +2.7 | 0.69 / +88.0 / -334.7 / +7.7 | 0.69 / +88.0 / -334.7 / +7.9 |
| qwen / SubPOP-FT | 7,000 | 1.03 / -146.7 / -462.7 / +743.5 | 1.04 / -147.8 / -466.3 / +777.6 | 1.04 / -147.8 / -466.2 / +776.8 |

### Mismatch sensitivity

Each entry shows flagged row share, flagged original kcal share and net kcal/day removed by all matched densities.

| Cell | 2015–2016 exact | Best exact | Best exact + fuzzy |
| --- | --- | --- | --- |
| gpt4o-mini / Demo-only | 10.14% / 13.29% / +165.0 | 10.70% / 13.93% / +154.4 | 10.74% / 14.03% / +154.8 |
| gpt4o-mini / Persona-guided | 8.16% / 8.87% / +54.9 | 9.10% / 9.69% / +54.4 | 9.14% / 9.73% / +54.2 |
| llama / Demo-only | 10.28% / 6.44% / +109.6 | 10.00% / 6.12% / +77.5 | 10.03% / 6.17% / +78.7 |
| llama / Persona-guided | 8.75% / 6.21% / +15.4 | 9.14% / 6.58% / +8.7 | 9.23% / 6.71% / +9.5 |
| llama / Domain-FT | 7.66% / 13.33% / +72.4 | 7.36% / 13.34% / +70.7 | 7.36% / 13.34% / +70.6 |
| llama / SubPOP-FT | 9.12% / 7.41% / +149.3 | 8.03% / 6.58% / +118.3 | 8.06% / 6.64% / +116.9 |
| mistral / Demo-only | 6.37% / 6.26% / +126.6 | 6.75% / 6.46% / +109.3 | 6.79% / 6.54% / +110.0 |
| mistral / Persona-guided | 8.43% / 6.27% / -35.6 | 9.49% / 7.18% / -34.9 | 9.53% / 7.23% / -35.0 |
| mistral / Domain-FT | 7.35% / 12.98% / +94.3 | 7.78% / 13.59% / +92.7 | 7.78% / 13.59% / +92.6 |
| mistral / SubPOP-FT | 11.49% / 9.37% / +418.1 | 12.29% / 9.86% / +375.6 | 12.32% / 9.88% / +373.1 |
| qwen / Demo-only | 10.96% / 11.34% / +118.8 | 10.10% / 10.53% / +94.2 | 10.12% / 10.62% / +94.9 |
| qwen / Persona-guided | 7.71% / 7.54% / +65.1 | 8.26% / 7.91% / +61.7 | 8.45% / 8.14% / +62.7 |
| qwen / Domain-FT | 7.40% / 12.08% / +83.1 | 7.40% / 12.16% / +78.4 | 7.40% / 12.16% / +78.3 |
| qwen / SubPOP-FT | 12.30% / 14.05% / +178.3 | 12.59% / 13.97% / +149.0 | 12.60% / 14.04% / +149.7 |

#### 2015–2016 exact top 30 flagged names by absolute net energy change

| Cache description | Rows | Cache kcal/100 g | Reference kcal/100 g | Reference description | Release | Net kcal removed | Candidate cache profile | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Apple, raw | 80,542 | 160.00 | 52.00 | Apple, raw | 2015-2016 | +8,668,614.8 | Avocado, raw | close |
| Coffee, brewed | 39,837 | 23.00 | 1.00 | Coffee, brewed | 2015-2016 | +1,937,474.7 | Coffee, macchiato  | close |
| Milk, human | 7,885 | 0.00 | 70.00 | Milk, human | 2015-2016 | -1,758,171.1 | Tea, hot, leaf, green, decaffeinated | rounding-compatible |
| Pineapple, raw | 2,523 | 347.00 | 50.00 | Pineapple, raw | 2015-2016 | +861,541.1 | Fruit peel, candied | nearest only |
| Peanut butter | 11,955 | 421.00 | 598.00 | Peanut butter | 2015-2016 | -761,665.8 | Cheesecake, chocolate | nearest only |
| Tortilla, flour | 16,232 | 218.00 | 306.00 | Tortilla, flour | 2015-2016 | -660,138.0 | Tortilla, corn | close |
| Blueberries, raw | 2,755 | 317.00 | 57.00 | Blueberries, raw | 2015-2016 | +514,452.6 | Blueberries, dried | rounding-compatible |
| Yogurt, NS as to type of milk or flavor | 6,530 | 93.00 | 63.00 | Yogurt, NS as to type of milk or flavor | 2015-2016 | +288,017.7 | Hot chocolate / Cocoa, made with dry mix and low fat milk | nearest only |
| Mango, raw | 750 | 319.00 | 60.00 | Mango, raw | 2015-2016 | +247,699.8 | Mango, dried | close |
| Beer, light | 1,547 | 58.00 | 29.00 | Beer, light | 2015-2016 | +243,185.3 | Beer, higher alcohol | rounding-compatible |
| Orange juice, 100%, with calcium added, frozen, reconstituted | 957 | 148.00 | 42.00 | Orange juice, 100%, with calcium added, frozen, reconstituted | 2015-2016 | +229,647.9 | Orange juice, 100%, frozen, not reconstituted | close |
| Milk shake, fast food, chocolate | 232 | 480.00 | 150.00 | Milk shake, fast food, chocolate | 2015-2016 | +217,595.4 | Waffle, chocolate, from fast food / restaurant | nearest only |
| Fruit juice drink | 2,135 | 51.00 | 10.00 | Fruit juice drink | 2015-2016 | +182,174.7 | Cherries, sour, red, raw | nearest only |
| Pear, raw | 725 | 262.00 | 57.00 | Pear, raw | 2015-2016 | +176,210.8 | Pear, dried, uncooked | rounding-compatible |
| Coffee creamer, liquid | 1,438 | 482.00 | 136.00 | Coffee creamer, liquid | 2015-2016 | +170,494.5 | Coffee creamer, powder, flavored | close |
| Muffin, oatmeal | 1,524 | 269.00 | 362.00 | Muffin, oatmeal | 2015-2016 | -161,133.8 | Bread, oatmeal | rounding-compatible |
| Sushi, NFS | 1,172 | 381.00 | 93.00 | Sushi, NFS | 2015-2016 | +150,669.2 | Cheese, NFS | nearest only |
| Coffee creamer, liquid, flavored | 1,773 | 482.00 | 251.00 | Coffee creamer, liquid, flavored | 2015-2016 | +129,237.6 | Coffee creamer, powder, flavored | close |
| Fruit flavored drink | 2,027 | 39.00 | 64.00 | Fruit flavored drink | 2015-2016 | -126,701.0 | Fruit juice drink, light | rounding-compatible |
| Tea, iced, instant, black, unsweetened | 69 | 401.00 | 1.00 | Tea, iced, instant, black, unsweetened | 2015-2016 | +123,452.0 | Tea, iced, instant, black, pre-sweetened, dry | close |
| Macaroni or noodles with cheese | 760 | 158.00 | 221.00 | Macaroni or noodles with cheese | 2015-2016 | -95,325.9 | Macaroni or noodles, creamed, with cheese | close |
| Lemonade, fruit juice drink | 1,700 | 21.00 | 46.00 | Lemonade, fruit juice drink | 2015-2016 | -87,564.6 | Lemonade, fruit juice drink, light | rounding-compatible |
| Ham luncheon meat, loaf type | 2,850 | 117.00 | 180.00 | Ham luncheon meat, loaf type | 2015-2016 | -86,887.1 | Ham, smoked or cured, canned, lean only eaten | nearest only |
| Yogurt, Greek, low fat milk, plain | 2,373 | 94.00 | 73.00 | Yogurt, Greek, low fat milk, plain | 2015-2016 | +71,861.9 | Yogurt, Greek, whole milk, plain | nearest only |
| Tea, iced, bottled, black | 390 | 1.00 | 45.00 | Tea, iced, bottled, black | 2015-2016 | -66,285.6 | Tea, hot, leaf, black | rounding-compatible |
| Cheese, Mozzarella, NFS | 1,994 | 381.00 | 295.00 | Cheese, Mozzarella, NFS | 2015-2016 | +64,293.3 | Cheese, NFS | nearest only |
| Sausage, NFS | 636 | 231.00 | 325.00 | Sausage, NFS | 2015-2016 | -55,895.7 | Lamb, ribs, cooked, lean only eaten | nearest only |
| Corn chips, plain | 757 | 365.00 | 534.00 | Corn chips, plain | 2015-2016 | -53,291.4 | Cereal, corn flakes | nearest only |
| Pork sausage | 215 | 118.00 | 325.00 | Pork sausage | 2015-2016 | -51,013.1 | Egg omelet or scrambled egg, with dark-green vegetables, fat not added in cooking | nearest only |
| Muffin, fruit | 341 | 244.00 | 375.00 | Muffin, fruit  | 2015-2016 | -50,980.0 | Muffin, English, with fruit other than raisins | close |

#### Best exact + fuzzy top 30 flagged names by absolute net energy change

| Cache description | Rows | Cache kcal/100 g | Reference kcal/100 g | Reference description | Release | Net kcal removed | Candidate cache profile | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Apple, raw | 80,542 | 160.00 | 61.00 | Apple, raw | 2021-2023 | +7,946,230.2 | Avocado, raw | rounding-compatible |
| Coffee, brewed | 39,837 | 23.00 | 1.00 | Coffee, brewed | 2021-2023 | +1,937,474.7 | Coffee, macchiato | rounding-compatible |
| Milk, human | 7,885 | 0.00 | 70.00 | Milk, human | 2019-2020 | -1,758,171.1 | Tea, hot, leaf, green, decaffeinated | rounding-compatible |
| Pineapple, raw | 2,523 | 347.00 | 60.00 | Pineapple, raw | 2021-2023 | +832,532.9 | Pineapple, dried | rounding-compatible |
| Peanut butter | 11,955 | 421.00 | 598.00 | Peanut butter | 2021-2023 | -761,665.8 | Pie, peanut butter cream | rounding-compatible |
| Tortilla, flour | 16,232 | 218.00 | 306.00 | Tortilla, flour | 2021-2023 | -660,138.0 | Tortilla, corn | rounding-compatible |
| Blueberries, raw | 2,755 | 317.00 | 64.00 | Blueberries, raw | 2021-2023 | +500,602.0 | Blueberries, dried | rounding-compatible |
| Mango, raw | 750 | 319.00 | 60.00 | Mango, raw | 2021-2023 | +247,699.8 | Mango, dried | rounding-compatible |
| Wine, red | 5,437 | 49.00 | 85.00 | Wine, red | 2021-2023 | -245,299.5 | Wine, light | rounding-compatible |
| Beer, light | 1,547 | 58.00 | 29.00 | Beer, light | 2021-2023 | +243,185.3 | Beer, higher alcohol | rounding-compatible |
| Orange juice, 100%, with calcium added, frozen, reconstituted | 957 | 148.00 | 42.00 | Orange juice, 100%, with calcium added, frozen, reconstituted | 2021-2023 | +229,647.9 | Orange juice, 100%, frozen, not reconstituted | rounding-compatible |
| Milk shake, fast food, chocolate | 232 | 480.00 | 150.00 | Milk shake, fast food, chocolate | 2021-2023 | +217,595.4 | Waffle, chocolate, fast food / restaurant | rounding-compatible |
| Fruit juice drink | 2,135 | 51.00 | 10.00 | Fruit juice drink | 2021-2023 | +182,174.7 | Fruit smoothie juice drink, no dairy | rounding-compatible |
| Muffin, oatmeal | 1,524 | 269.00 | 370.00 | Muffin, oatmeal | 2021-2023 | -174,994.8 | Bread, oatmeal | rounding-compatible |
| Pear, raw | 725 | 262.00 | 59.00 | Pear, raw | 2021-2023 | +174,491.7 | Pear, dried | rounding-compatible |
| Coffee creamer, liquid | 1,438 | 482.00 | 136.00 | Coffee creamer, liquid | 2021-2023 | +170,494.5 | Coffee creamer, powder, flavored | rounding-compatible |
| Soup, chicken | 2,568 | 91.00 | 40.00 | Soup, chicken | 2021-2023 | +161,081.3 | Soup, cream of chicken | rounding-compatible |
| Sushi, NFS | 1,172 | 381.00 | 94.00 | Sushi, NFS | 2021-2023 | +150,146.0 | Cheese, NFS | rounding-compatible |
| Coffee creamer, liquid, flavored | 1,773 | 482.00 | 251.00 | Coffee creamer, liquid, flavored | 2021-2023 | +129,237.6 | Coffee creamer, powder, flavored | rounding-compatible |
| Fruit flavored drink | 2,027 | 39.00 | 64.00 | Fruit flavored drink | 2021-2023 | -126,701.0 | Fruit juice drink, light | rounding-compatible |
| Ham | 3,205 | 195.00 | 117.00 | Ham | 2021-2023 | +124,959.6 | Ham, prosciutto | rounding-compatible |
| Tea, iced, instant, black, unsweetened | 69 | 401.00 | 1.00 | Tea, iced, instant, black, unsweetened | 2021-2023 | +123,452.0 | Tea, iced, instant, black, pre-sweetened, dry | rounding-compatible |
| Macaroni or noodles with cheese | 760 | 158.00 | 223.00 | Macaroni or noodles with cheese | 2021-2023 | -98,352.1 | Macaroni or noodles, creamed, with cheese | rounding-compatible |
| Ranch dressing | 875 | 160.00 | 430.00 | Ranch dressing | 2021-2023 | -92,963.0 | Salad dressing, light, NFS | rounding-compatible |
| Yogurt, Greek, low fat milk, plain | 2,373 | 94.00 | 67.00 | Yogurt, Greek, low fat milk, plain | 2021-2023 | +92,393.9 | Yogurt, Greek, whole milk, plain | rounding-compatible |
| Soup, beef | 294 | 251.00 | 47.00 | Soup, beef | 2021-2023 | +91,398.1 | Beef, pot roast | rounding-compatible |
| Lemonade, fruit juice drink | 1,700 | 21.00 | 46.00 | Lemonade, fruit juice drink | 2021-2023 | -87,564.6 | Lemonade, fruit juice drink, light | rounding-compatible |
| Pork, ribs | 378 | 181.00 | 254.00 | Pork, ribs | 2021-2023 | -80,297.1 | Pork, roast | rounding-compatible |
| Tea, iced, bottled, black | 390 | 1.00 | 45.00 | Tea, iced, bottled, black | 2021-2023 | -66,285.6 | Tea, hot, leaf, black | rounding-compatible |
| Cheese, Mozzarella, NFS | 1,994 | 381.00 | 296.00 | Cheese, Mozzarella, NFS | 2021-2023 | +63,545.7 | Cheese, NFS | rounding-compatible |

### What survives from the original five-line answer

1. The mismatch persists. Net energy removed changes from 3.52% with 2015–2016 to 3.08% with the best exact reference.
2. Llama prompting is still density-led and Mistral SubPOP is still count-led after exact correction.
3. The original leading factor survives exact correction in all 14 cells.
4. All four model-level signs survive the change of reference. The macro gap changes from -41.9 [-73.4, -10.7] with 2015–2016 to -52.1 [-83.2, -21.2] with the best exact reference. The updated gap is negative and its interval excludes zero.
5. Relative to the original cache residuals, the best exact correction moves Demo-only closer, Persona-guided farther, Domain-FT farther, SubPOP-FT closer to Table 5. The earlier direction of movement toward or away from Table 5 survives for every method. The four-method result still fails the ±1 kcal reconciliation criterion.

Fuzzy matching leaves Llama at 1.68 kcal/g for Demo-only and 1.67 for Persona-guided. These sensitivities support the food-mix and item-count interpretation for Llama's excess under the observed rows and portions. The retained cache densities and fuzzy misclassifications limit how precisely the audit can partition the residual density term.
