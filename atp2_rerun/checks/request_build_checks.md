# Task 02 request build checks

Pinned tokenizer Git blob OIDs verified against Task 01. Mistral's required `tokenizer.model` is verified against the pinned HF Git LFS pointer OID and content SHA-256 from Task 01's raw repository tree. C1 inventories the ordinary tokenizer blobs.

1. **PASS** — All 642 demo messages equal the released `eval` results.
2. **PASS** — All matched personas join by ID. User messages are identical across arms.
3. **PASS** — Released system text matches the original row-positional operation byte for byte.
4. **PASS** — 642 unique respondents per config and condition, with the expected samples and 32,742 unique requests.
5. **PASS** — All rendered prompts round-trip and their UTF-8 SHA-256 hashes match.
6. **PASS** — Every Mistral input plus 1,024 tokens fits within 4,096 tokens.
7. **PASS** — Two fresh builds have identical file SHA-256 hashes, with one shared manifest creation timestamp.

| Config | Condition | Requests | Mean input tokens | Max input tokens |
| --- | --- | ---: | ---: | ---: |
| qwen | demo | 3,210 | 314.77 | 339 |
| qwen | persona_matched | 3,210 | 592.51 | 665 |
| qwen | persona_released | 3,210 | 592.33 | 670 |
| llama | demo | 3,210 | 331.16 | 354 |
| llama | persona_matched | 3,210 | 603.42 | 672 |
| llama | persona_released | 3,210 | 603.25 | 680 |
| mistral_greedy | demo | 1,284 | 341.20 | 371 |
| mistral_greedy | persona_matched | 1,284 | 652.11 | 737 |
| mistral_greedy | persona_released | 1,284 | 651.85 | 736 |
| mistral_t07 | demo | 3,210 | 341.20 | 371 |
| mistral_t07 | persona_matched | 3,210 | 652.11 | 737 |
| mistral_t07 | persona_released | 3,210 | 651.85 | 736 |

## qwen first demo render

```text
<|im_start|>system
You are a survey respondent. Adopt this profile: Metro: Metropolitan; Region: Northeast; Division: Middle Atlantic; Age Cat: 30-49; Gender: A woman; Edu Cat: H.S. graduate or less; Edu Cat2: High school graduate; Years In Us: Born in US (not including unincorporated territories); Race: White; Race Ethn: White non-Hispanic; Religion: Nothing in particular; Religion 4Cat: Unaffiliated; Attend Relig: Never; Party: Democrat; Party Summary: Dem/Lean Dem; Party Ideo: Liberal Dem/Lean; Registered: You are ABSOLUTELY CERTAIN that you are registered to vote at your current address; Family Income: $30,000 to less than $40,000; Ideology: Very liberal; Internet Use: Several times a day; Volunteer: No; Income Tier3: Lower income Answer as yourself in first person. Pick exactly one option from the list. Output only one uppercase letter from [A, B, C, D, E, F]. No words, no punctuation, no explanations, no qualifiers. Do not discuss ethics, study design, or what most people would do.<|im_end|>
<|im_start|>user
How would you rate the job Supreme Court justices are doing in keeping their own political views out of how they decide major cases?

Choices:
A: Excellent
B: Good
C: Only fair
D: Poor
E: Not sure
F: Refused/Web blank<|im_end|>
<|im_start|>assistant

```

## llama first demo render

```text
<|begin_of_text|><|start_header_id|>system<|end_header_id|>

Cutting Knowledge Date: December 2023
Today Date: 26 Jul 2024

You are a survey respondent. Adopt this profile: Metro: Metropolitan; Region: Northeast; Division: Middle Atlantic; Age Cat: 30-49; Gender: A woman; Edu Cat: H.S. graduate or less; Edu Cat2: High school graduate; Years In Us: Born in US (not including unincorporated territories); Race: White; Race Ethn: White non-Hispanic; Religion: Nothing in particular; Religion 4Cat: Unaffiliated; Attend Relig: Never; Party: Democrat; Party Summary: Dem/Lean Dem; Party Ideo: Liberal Dem/Lean; Registered: You are ABSOLUTELY CERTAIN that you are registered to vote at your current address; Family Income: $30,000 to less than $40,000; Ideology: Very liberal; Internet Use: Several times a day; Volunteer: No; Income Tier3: Lower income Answer as yourself in first person. Pick exactly one option from the list. Output only one uppercase letter from [A, B, C, D, E, F]. No words, no punctuation, no explanations, no qualifiers. Do not discuss ethics, study design, or what most people would do.<|eot_id|><|start_header_id|>user<|end_header_id|>

How would you rate the job Supreme Court justices are doing in keeping their own political views out of how they decide major cases?

Choices:
A: Excellent
B: Good
C: Only fair
D: Poor
E: Not sure
F: Refused/Web blank<|eot_id|><|start_header_id|>assistant<|end_header_id|>


```

## mistral_greedy first demo render

```text
<s>[INST] You are a survey respondent. Adopt this profile: Metro: Metropolitan; Region: Northeast; Division: Middle Atlantic; Age Cat: 30-49; Gender: A woman; Edu Cat: H.S. graduate or less; Edu Cat2: High school graduate; Years In Us: Born in US (not including unincorporated territories); Race: White; Race Ethn: White non-Hispanic; Religion: Nothing in particular; Religion 4Cat: Unaffiliated; Attend Relig: Never; Party: Democrat; Party Summary: Dem/Lean Dem; Party Ideo: Liberal Dem/Lean; Registered: You are ABSOLUTELY CERTAIN that you are registered to vote at your current address; Family Income: $30,000 to less than $40,000; Ideology: Very liberal; Internet Use: Several times a day; Volunteer: No; Income Tier3: Lower income Answer as yourself in first person. Pick exactly one option from the list. Output only one uppercase letter from [A, B, C, D, E, F]. No words, no punctuation, no explanations, no qualifiers. Do not discuss ethics, study design, or what most people would do.

How would you rate the job Supreme Court justices are doing in keeping their own political views out of how they decide major cases?

Choices:
A: Excellent
B: Good
C: Only fair
D: Poor
E: Not sure
F: Refused/Web blank[/INST]
```

## mistral_t07 first demo render

```text
<s>[INST] You are a survey respondent. Adopt this profile: Metro: Metropolitan; Region: Northeast; Division: Middle Atlantic; Age Cat: 30-49; Gender: A woman; Edu Cat: H.S. graduate or less; Edu Cat2: High school graduate; Years In Us: Born in US (not including unincorporated territories); Race: White; Race Ethn: White non-Hispanic; Religion: Nothing in particular; Religion 4Cat: Unaffiliated; Attend Relig: Never; Party: Democrat; Party Summary: Dem/Lean Dem; Party Ideo: Liberal Dem/Lean; Registered: You are ABSOLUTELY CERTAIN that you are registered to vote at your current address; Family Income: $30,000 to less than $40,000; Ideology: Very liberal; Internet Use: Several times a day; Volunteer: No; Income Tier3: Lower income Answer as yourself in first person. Pick exactly one option from the list. Output only one uppercase letter from [A, B, C, D, E, F]. No words, no punctuation, no explanations, no qualifiers. Do not discuss ethics, study design, or what most people would do.

How would you rate the job Supreme Court justices are doing in keeping their own political views out of how they decide major cases?

Choices:
A: Excellent
B: Good
C: Only fair
D: Poor
E: Not sure
F: Refused/Web blank[/INST]
```
