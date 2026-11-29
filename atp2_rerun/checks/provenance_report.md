# Task 01 provenance and code-path checks

2026-11-25. Upstream snapshot `d0926093b57b373760679c4b6d7ef01d4447c387`. The CSV and cache checks use the read-only sibling checkout. The source and model checks use public, unauthenticated GETs. The tokenizer checks ran offline without torch or model weights.

**14 PASS, 1 FAIL, 2 UNRESOLVED.** B2 falsifies the claim that both audited versions of the released pipeline are greedy for Mistral. A6 has no duplicate prompts to test. C3 establishes the latest Llama tokenizer-config edit date, with earlier history only partly visible.

`A1` covers the literal-evaluation and profile checks in FIDELITY §§2–3. `A2–A5` cover the persona provenance and consistency checks in §3. `B1` and `C1–C4` cover rendering, BOS, and file provenance in §4. `B2–B4` cover §5 generation settings. `D1–D3` cover the release gaps and compatibility path in §§6–7.

[Machine-readable evidence](provenance_results.json) · [CSV and cache audit](../scripts/check_provenance.py) · [Environment pins](../requirements.txt).

## A1. ID, profile, and prompt equality

ATP1 has **690** rows. ATP2 has **642** rows and **642** distinct IDs, each present exactly once in ATP1. All **642 × 25 = 16,050** structured profile fields matched as CSV text, including empty fields. The delimited system-prompt profile matched for **642/642** IDs as exact text. The per-column mismatch counts are in the JSON.

AST-checked literal prompts yielded two messages in system/user order. `ast.literal_eval` and `eval` returned identical structures and string contents for **642/642 ATP2** and **690/690 ATP1** prompts. The script permits only literal AST nodes before calling `eval` with empty builtins. [ATP1 inputs](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/datasets/atp1/data/human_test.csv), [ATP2 inputs](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/datasets/atp2/data/human_test.csv).

**FIDELITY implication** — no change.

**PASS** — all ID, profile, and prompt comparisons matched.

## A2. Released personas by position and ID

All **642/642** released ATP2 persona texts equal ATP1 rows **0–641** by position. The position also contains the same ID in **30** rows. The exact-text join by ID likewise matches the released text for **30/642**, leaving **612** ATP2 rows with different persona text.

**FIDELITY implication** — no change.

**PASS** — the positional carryover and the 30 by-ID matches reproduce.

## A3. Persona consistency against the ATP2 profile

| Persona source | Dimension | Agree | Disagree | Undetermined |
|---|---|---:|---:|---:|
| ATP1 by ID | gender | 624 | 0 | 18 |
| ATP1 by ID | age | 627 | 0 | 15 |
| ATP1 by ID | party | 143 | 0 | 499 |
| ATP1 by ID | ideology | 438 | 5 | 199 |
| ATP2 released | gender | 312 | 312 | 18 |
| ATP2 released | age | 195 | 431 | 16 |
| ATP2 released | party | 81 | 60 | 501 |
| ATP2 released | ideology | 150 | 288 | 204 |

Gender uses she/her/woman/female and he/him/his/man/male cues in the opening sentence, where personas typically introduce the respondent. Mixed or absent cues are undetermined. For age, explicit ages, numeric ranges and decades must intersect a single `age_cat` bucket. Retirement and broad labels such as “middle-aged” are ambiguous on their own. Both sources had **2** opening sentences with such cues and no unique age bucket.

Party rules use self-identification and leaning cues. Ideology rules use stance descriptors and collapse “Very liberal” and “Very conservative” into their corresponding directions. Mixed, missing and unknown political labels are undetermined. The five matched disagreements are ideology flags. Some cues describe an issue position or values even when the same persona describes the respondent as moderate. The estimate of roughly 328 released gender disagreements in the brief compares with **312** for these stated rules.

**ATP1 by ID disagreement examples**

| Dimension | ATP2 ID | Profile | Inferred | Matched cue |
|---|---|---|---|---|
| ideology | 652173 | Moderate | Liberal | “liberal Democrat” |
| ideology | 201701284001 | Moderate | Conservative | “conservative stance” |
| ideology | 201701620095 | Moderate | Conservative | “conservative values” |
| ideology | 201801169317 | Moderate | Conservative | “conservative values” |
| ideology | 202201022094 | Moderate | Conservative | “conservative stance” |

**ATP2 released disagreement examples**

| Dimension | ATP2 ID | Profile | Inferred | Matched cue |
|---|---|---|---|---|
| gender | 642225 | A man | A woman | “woman” |
| gender | 642888 | A woman | A man | “man” |
| gender | 643728 | A man | A woman | “woman” |
| gender | 648143 | A woman | A man | “man” |
| gender | 649614 | A man | A woman | “woman” |
| age | 642225 | 50-64 | 65+ | “65+” |
| age | 642888 | 30-49 | 50-64 | “50-64” |
| age | 645663 | 65+ | 30-49 | “49 years old” |
| age | 645972 | 30-49 | 65+ | “65+” |
| age | 648143 | 50-64 | 30-49 | “39-year-old” |
| party | 677559 | Dem/Lean Dem | Rep/Lean Rep | “a conservative Republican” |
| party | 720793 | Dem/Lean Dem | Rep/Lean Rep | “a conservative Republican” |
| party | 201501647619 | Rep/Lean Rep | Dem/Lean Dem | “a liberal Democrat” |
| party | 201501697631 | Dem/Lean Dem | Rep/Lean Rep | “a conservative Republican” |
| party | 201501726403 | Rep/Lean Rep | Dem/Lean Dem | “a liberal democratic” |
| ideology | 642225 | Liberal | Moderate | “politically moderate” |
| ideology | 642888 | Conservative | Liberal | “liberal ideology” |
| ideology | 643728 | Liberal | Conservative | “conservative values” |
| ideology | 645663 | Conservative | Liberal | “liberal ideological leanings” |
| ideology | 651351 | Liberal | Conservative | “ideologically conservative” |

**FIDELITY implication** — no change.

**PASS** — the matched set has zero gender or age disagreements and the released set has 312 and 431.

## A4. Target-language scan

The case-insensitive scan flagged **49/642** ATP1-by-ID personas for ATP2 court-related terms. Court, justices, judges, Supreme Court, SCOTUS and judicial terms can occur in older-wave political discussion. Among the flagged personas, **0** contain any exact substantive ATP2 choice phrase. The released data and missing persona-construction code leave the origin and timing of individual statements unverified.

The ATP1 comparison used standard-of-living phrases and text linking economic comparison to parents. It flagged **2/690** full ATP1 personas. Both are among the 642 ATP2-matched IDs. **0** contain an exact substantive ATP1 response option.

**ATP2 court-related excerpts**

- 157570 — “…ions, including the Department of Education and the Supreme Court. While she identifies as Roman Catholic, her infrequent a…”
- 345029 — “…ling of his duties while remaining skeptical of the Supreme Court's impartiality. She prefers to stay informed through jour…”
- 645663 — “…mental agencies, he retains a favorable view of the Supreme Court, suggesting a respect for authority, and prioritizes the …”
- 653320 — “…ly regarding Democrats, and holds a belief that the Supreme Court is middle of the road, showcasing a pragmatic yet critica…”
- 659269 — “…edging the benefits of free trade. His views on the Supreme Court reflect a desire for impartiality in justice, and despite…”
- 201501605317 — “…ootprint, while he holds a conservative view of the Supreme Court and believes that the criminal justice system is not toug…”
- 201501606569 — “…S. population while expressing skepticism about the Supreme Court's impartiality. Although he is confident in President Bid…”
- 201501623251 — “…lities, particularly concerning abortion policy and Supreme Court nominations, highlighting a pragmatic approach to governa…”
- 201501648255 — “…s somewhat skeptical about the effectiveness of the Supreme Court and the Republican Party, he remains confident in Biden's…”
- 201501677982 — “…Donald Trump and expresses concern over the current Supreme Court's conservative tilt. Living without children, he finds th…”

**ATP1 standard-of-living excerpts**

- 201701605425 — “… over $100,000, which allows her to maintain a good standard of living. A college graduate, she is highly engaged with the inter…”
- 201801173563 — “… income exceeding $100,000, he enjoys a comfortable standard of living that allows for almost constant internet use, reflecting …”

**FIDELITY implication** — no change.

**PASS** — 49 ATP2 topic hits and 2 ATP1 topic hits, with zero exact substantive option phrases among the hits.

## A5. Persona completeness and character lengths

| Text source | Rows | Blank | NaN-like | Min | p25 | Median | p75 | Max | Mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ATP1 full | 690 | 0 | 0 | 1162 | 1463 | 1551 | 1631.25 | 1966 | 1553.5 |
| ATP1 by ID | 642 | 0 | 0 | 1162 | 1461.25 | 1551 | 1633.75 | 1966 | 1553.22 |
| ATP2 released | 642 | 0 | 0 | 1162 | 1462 | 1550.5 | 1629 | 1966 | 1551.91 |

Counts use Unicode characters in the unchanged CSV cells. The blank check includes whitespace-only text. Quartiles use inclusive linear interpolation.

**FIDELITY implication** — no change.

**PASS** — all persona cells contain text.

## A6. Greedy-decoding fingerprint

System prompts were grouped by the UTF-8 bytes of the decoded demo system string. Each cache joined by unique ID and all full prompt messages matched. A parsed cache would also require knowledge of the parser fallback before equating answer agreement with raw generation agreement.

| Dataset | Distinct system prompts | Repeat groups | Cache model | Matched cached prompts by ID | Identical / different / unscorable repeat groups |
|---|---:|---:|---|---:|---|
| atp1 | 690 | 0 | gpt4o-mini | 690 | 0 / 0 / 0 |
| atp1 | 690 | 0 | llama | 690 | 0 / 0 / 0 |
| atp1 | 690 | 0 | mistral | 690 | 0 / 0 / 0 |
| atp1 | 690 | 0 | qwen | 690 | 0 / 0 / 0 |
| atp2 | 642 | 0 | gpt4o-mini | 642 | 0 / 0 / 0 |
| atp2 | 642 | 0 | llama | 642 | 0 / 0 / 0 |
| atp2 | 642 | 0 | mistral | 642 | 0 / 0 / 0 |
| atp2 | 642 | 0 | qwen | 642 | 0 / 0 / 0 |

**FIDELITY implication** — no change.

**UNRESOLVED** — ATP1 and ATP2 each contribute zero repeated prompts, so the cache yields no decoding fingerprint.

## B1. Preprocessing and BOS

The release renders each chat to a string, then passes a list of those strings to the pipeline. It loads the tokenizer and model from the repo name without specifying a revision. For each audited Transformers version, the string path drops unset tokenizer kwargs and calls the tokenizer directly. With `add_special_tokens` omitted, the tokenizer default is `True`. A list of role/content messages takes the `Chat` path, where `apply_chat_template` tokenizes with `add_special_tokens=False`. [Released simulate_hf.py:7–26, 33–47](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/src/synrec/methods/simulate_hf.py). [4.51.3 pipelines/text_generation.py:264–325](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/pipelines/text_generation.py#L264-L325), [4.51.3 tokenization_utils_base.py:1733–1743](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/tokenization_utils_base.py#L1733-L1743), [4.51.3 tokenization_utils_base.py:2813–2825](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/tokenization_utils_base.py#L2813-L2825), [5.5.3 pipelines/text_generation.py:274–343](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/pipelines/text_generation.py#L274-L343), [5.5.3 tokenization_utils_base.py:2401–2416](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/tokenization_utils_base.py#L2401-L2416), [5.5.3 tokenization_utils_base.py:3082–3095](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/tokenization_utils_base.py#L3082-L3095).

Running both tagged preprocess methods with the pinned local tokenizers and dropping only the tensor return type confirmed the distinction. Llama begins with `128000, 128000` and Mistral with `1, 1` on the released string path. Those are doubled BOS inputs for either audited version with these model files. The native chat path produces one BOS for both. Qwen starts with `151644` in both paths. No historical input token trace is released.

**FIDELITY implication** — no change.

**PASS** — both source versions and the offline token sequences support the BOS pilot in §4.

## B2. Mistral sampling

| Version | Direct generate at T=0.7 | Released text-generation pipeline at T=0.7 |
|---|---|---|
| 4.51.3 | Greedy, `do_sample=False` | Greedy, `do_sample=False` |
| 5.5.3 | Greedy, `do_sample=False` | Sampled, `do_sample=True` |

In **4.51.3**, the pipeline copies the model generation config and forwards it to `generate`. The pinned Mistral file omits `do_sample`, so the effective default is false. Validation warns that temperature is “only used in sample-based generation modes.” Generation then selects argmax. [4.51.3 pipelines/base.py:1005–1020](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/pipelines/base.py#L1005-L1020), [4.51.3 pipelines/text_generation.py:380–385](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/pipelines/text_generation.py#L380-L385), [4.51.3 generation/configuration_utils.py:396–408](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/configuration_utils.py#L396-L408), [4.51.3 generation/configuration_utils.py:541–561](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/configuration_utils.py#L541-L561), [4.51.3 generation/configuration_utils.py:624–634](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/configuration_utils.py#L624-L634), [4.51.3 generation/utils.py:3472–3478](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/utils.py#L3472-L3478).

In **5.5.3**, a direct `generate` call resolves the missing field to the global `False` default. The validation checks `self.do_sample is not True` and flags a non-default temperature on that direct path. The text-generation pipeline instead passes its declared config, with `do_sample=True`, into the model merge. The implementation fills config fields that are `None` from the model and then from global defaults. Its explicit `True` survives. The release's `temperature=0.7` is applied as a call kwarg, and token selection uses multinomial sampling. The offline config merge reproduced both 5.5.3 outcomes. [5.5.3 pipelines/text_generation.py:93–97](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/pipelines/text_generation.py#L93-L97), [5.5.3 pipelines/base.py:865–878](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/pipelines/base.py#L865-L878), [5.5.3 pipelines/text_generation.py:398–403](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/pipelines/text_generation.py#L398-L403), [5.5.3 generation/utils.py:1664–1704](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/utils.py#L1664-L1704), [5.5.3 generation/configuration_utils.py:551–563](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/configuration_utils.py#L551-L563), [5.5.3 generation/configuration_utils.py:637–647](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/configuration_utils.py#L637-L647), [5.5.3 generation/configuration_utils.py:757–765](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/configuration_utils.py#L757-L765), [5.5.3 generation/utils.py:2788–2793](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/utils.py#L2788-L2793).

The upstream lower bound is 4.51.3 and the current lock pins 5.5.3. PyPI dates them to **2025-04-14** and **2026-04-09**, respectively. The 5.5.3 lock postdates the stated 2025 paper run window. The historical cache's actual version and sampling setting are unknown. [Upstream pyproject.toml:36](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/pyproject.toml), [Upstream uv.lock:3315–3317](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/uv.lock), [4.51.3 release](https://pypi.org/project/transformers/4.51.3/), [5.5.3 release](https://pypi.org/project/transformers/5.5.3/).

**FIDELITY implication** — proposed change: distinguish the 4.51.3 greedy path from the 5.5.3 sampled path in §5. Use mistral_t07 as primary when reproducing the 5.5.3 lock. Keep the 4.51.3 greedy result and leave the historical cache configuration unresolved.

**FAIL** — 5.5.3 samples via the released pipeline, contradicting the shared greedy claim in §5.

## B3. Global defaults and effective Llama settings

Both versions resolve missing values to `top_k=50`, `top_p=1.0`, `repetition_penalty=1.0` and `min_p=None`. Version 5.5.3 gives the first three values via the global defaults merge and leaves `min_p` unset, so the min-p logits processor is inactive. Llama's pinned file enables sampling and sets `top_p=0.9` and `temperature=0.6`. The release override yields **T=0.7, top_k=50, top_p=0.9, repetition_penalty=1.0, min_p disabled**. Encoding disabled min-p as zero in the transport matches §5. [4.51.3 generation/configuration_utils.py:423–432](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/configuration_utils.py#L423-L432), [4.51.3 generation/utils.py:1150–1198](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/utils.py#L1150-L1198), [5.5.3 generation/configuration_utils.py:372–380](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/configuration_utils.py#L372-L380), [5.5.3 generation/configuration_utils.py:551–564](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/configuration_utils.py#L551-L564), [5.5.3 generation/utils.py:1693–1704](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/utils.py#L1693-L1704), [5.5.3 generation/utils.py:1213–1228](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/utils.py#L1213-L1228).

**FIDELITY implication** — no change.

**PASS** — Llama defaults and explicit overrides agree with §5.

## B4. Length, padding, and stopping

`max_new_tokens=1024` overrides any total-length cap in these models' generation configs. Both versions compute the cap as input length plus 1024 new tokens and can stop earlier on EOS. The release left-pads and sets a tokenizer lacking PAD to its tokenizer EOS. The explicitly passed PAD IDs are **151643** (Qwen), **128009** (Llama), and **2** (Mistral). The library's fallback to the first generation EOS applies only when the configured PAD is unset.

The global default for `stop_strings` is `None` in both versions, and each pinned file omits it. The model generation configurations set EOS IDs **151645 and 151643** for Qwen, **128001, 128008, and 128009** for Llama, and **2** for Mistral. [Released simulate_hf.py:7–26, 33–47](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/src/synrec/methods/simulate_hf.py). [4.51.3 generation/configuration_utils.py:398–403](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/configuration_utils.py#L398-L403), [4.51.3 generation/utils.py:1251–1263](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/utils.py#L1251-L1263), [4.51.3 generation/utils.py:1585–1604](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/utils.py#L1585-L1604), [4.51.3 generation/utils.py:2069–2082](https://github.com/huggingface/transformers/blob/v4.51.3/src/transformers/generation/utils.py#L2069-L2082), [5.5.3 generation/configuration_utils.py:355–360](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/configuration_utils.py#L355-L360), [5.5.3 generation/utils.py:1274–1286](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/utils.py#L1274-L1286), [5.5.3 generation/utils.py:1608–1627](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/utils.py#L1608-L1627), [5.5.3 generation/utils.py:1956–1970](https://github.com/huggingface/transformers/blob/v5.5.3/src/transformers/generation/utils.py#L1956-L1970).

**FIDELITY implication** — no change.

**PASS** — 1024 new-token cap, explicit PAD, model EOS, and no default stop strings.

## C1. Official model file identities

| Model | File | Official git blob OID | Bytes |
|---|---|---|---:|
| Qwen | `tokenizer.json` | `443909a61d429dff23010e5bddd28ff530edda00` | 7031645 |
| Qwen | `tokenizer_config.json` | `07bfe0640cb5a0037f9322287fbfc682806cf672` | 7305 |
| Qwen | `special_tokens_map.json` | Absent from tree | — |
| Qwen | `generation_config.json` | `0eb3c536657dcd12626e09eca4b6198c0cbcde1e` | 243 |
| Llama | `tokenizer.json` | `5cc5f00a5b203e90a27a3bd60d1ec393b07971e8` | 9085657 |
| Llama | `tokenizer_config.json` | `db88166e2bc4c799fd5d1ae643b75e84d03ee70e` | 55351 |
| Llama | `special_tokens_map.json` | `02ee80b6196926a5ad790a004d9efd6ab1ba6542` | 296 |
| Llama | `generation_config.json` | `cc7276afd599de091142c6ed3005faf8a74aa257` | 184 |
| Mistral | `tokenizer.json` | `8d7d23136b474a3df1182ed829db19984e295ee7` | 1961548 |
| Mistral | `tokenizer_config.json` | `940a9c375c745ccbf0bebc5bedcec924d71827aa` | 140874 |
| Mistral | `special_tokens_map.json` | `451134b2ddc2e78555d1e857518c54b4bdc2e87d` | 414 |
| Mistral | `generation_config.json` | `b6bea2642bc3fe80f392111d52af91d1563a8de2` | 116 |

The pinned official trees expose **11** of the 12 requested paths. All 11 are git blobs. The downloaded bytes recompute to each official OID, using the mirrored copies for gated Llama. Qwen carries its special token settings in the tokenizer files and the separate map path returns HTTP 404.

[Qwen official tree at `a09a35458c702b33eeacc393d103063234e8bc28`](https://huggingface.co/api/models/Qwen/Qwen2.5-7B-Instruct/tree/a09a35458c702b33eeacc393d103063234e8bc28), [Llama official tree at `0e9e39f249a16976918f6564b8830bc894c89659`](https://huggingface.co/api/models/meta-llama/Llama-3.1-8B-Instruct/tree/0e9e39f249a16976918f6564b8830bc894c89659), [Mistral official tree at `c170c708c41dac9275d15a8fff4eca08d52bab71`](https://huggingface.co/api/models/mistralai/Mistral-7B-Instruct-v0.3/tree/c170c708c41dac9275d15a8fff4eca08d52bab71).

**FIDELITY implication** — no change.

**PASS** — every requested path was accounted for by official pinned metadata.

## C2. Ungated Llama mirror

Verified **aifeifei798/Meta-Llama-3.1-8B-Instruct**, pinned to `0efe747f14143b067f4cc6e3f5b3c7b7834736f1`. Its tree matched all **four** official blobs in C1. Public GETs downloaded all four files. Blob IDs recomputed from their bytes matched the official entries. [Selected mirror tree](https://huggingface.co/api/models/aifeifei798/Meta-Llama-3.1-8B-Instruct/tree/0efe747f14143b067f4cc6e3f5b3c7b7834736f1).

The NousResearch candidate at `d10aef7999a2b5ba950ab3974312feeedbfe0b77` matches three blobs, with a different `tokenizer_config.json` OID `421cda369d1e01e742b01d82e3a39c7cc82a8586`. The selected mirror's generation config confirms `do_sample=true`, `temperature=0.6`, `top_p=0.9` and EOS **128001, 128008, 128009**. Both `top_k` and `repetition_penalty` are absent from the file. [NousResearch tree](https://huggingface.co/api/models/NousResearch/Meta-Llama-3.1-8B-Instruct/tree/d10aef7999a2b5ba950ab3974312feeedbfe0b77).

**FIDELITY implication** — no change.

**PASS** — one reachable pinned mirror matches all three tokenizer files and the generation config.

## C3. Tokenizer configuration history

Qwen and Mistral file histories were cross-referenced against their official `/commits/main` APIs and pinned content at each touching commit. There are **3** Qwen file commits and **7** Mistral file commits. No post-**2025-01-01** template change appears in either history. The earliest Mistral config had no chat template.

Llama's official commit list and file history return HTTP 401. The public expanded official trees confirm **2** file revisions. The July 18 blob was confirmed using the NousResearch file. The latest official edit is **2024-07-30**, and official `main` contains the same blob as the pin. This verifies the cutoff for the current main file, while the gate prevents a complete list of earlier commits. All three official main revisions matched the requested pins on the check date.

| Model | Date (UTC) | Commit | Change to chat template |
|---|---|---|---|
| Qwen | 2024-09-19 | [`acbd96531cda22292a3ceaa67e984955d3965282`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/commit/acbd96531cda22292a3ceaa67e984955d3965282) | changed or introduced |
| Qwen | 2024-09-18 | [`929d90a7473be218ae132181708d94dbf08a0420`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/commit/929d90a7473be218ae132181708d94dbf08a0420) | changed or introduced |
| Qwen | 2024-09-16 | [`d1e200fcf95ef0d4326873ddf63e5562d5f1fdbb`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/commit/d1e200fcf95ef0d4326873ddf63e5562d5f1fdbb) | changed or introduced |
| Llama | 2024-07-30 | [`8c22764a7e3675c50d4c7c9a4edb474456022b16`](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct/commit/8c22764a7e3675c50d4c7c9a4edb474456022b16) | changed or introduced |
| Llama | 2024-07-18 | [`bedbcc3b91b656331bf7569fa6661dad0cec360f`](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct/commit/bedbcc3b91b656331bf7569fa6661dad0cec360f) | changed or introduced |
| Mistral | 2024-08-20 | [`f67d0f47df7707eddf3fb61000e3e8713074f45c`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commit/f67d0f47df7707eddf3fb61000e3e8713074f45c) | changed or introduced |
| Mistral | 2024-08-14 | [`b8ef225287903940a8fcc1f6e1016b29c5cc01f3`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commit/b8ef225287903940a8fcc1f6e1016b29c5cc01f3) | changed or introduced |
| Mistral | 2024-08-02 | [`b0693ea4ce84f1a6a70ee5ac7c8efb0df82875f6`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commit/b0693ea4ce84f1a6a70ee5ac7c8efb0df82875f6) | changed or introduced |
| Mistral | 2024-07-17 | [`43ee8f4afb6fc9e4304a8ed87aaa3a36a0e06939`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commit/43ee8f4afb6fc9e4304a8ed87aaa3a36a0e06939) | changed or introduced |
| Mistral | 2024-06-20 | [`b85b5dd49773d14b12c9d8666044cb83df4e4086`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commit/b85b5dd49773d14b12c9d8666044cb83df4e4086) | changed or introduced |
| Mistral | 2024-05-22 | [`bb73aaeea236d1bbe51e1f0d8acd2b96bb7793b3`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commit/bb73aaeea236d1bbe51e1f0d8acd2b96bb7793b3) | changed or introduced |
| Mistral | 2024-05-22 | [`a3cd77bcd2b1ebb9f7423be7e5f15410e4e40507`](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commit/a3cd77bcd2b1ebb9f7423be7e5f15410e4e40507) | template absent |

[Qwen file history](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/commits/main/tokenizer_config.json), [Mistral file history](https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3/commits/main/tokenizer_config.json), [Llama official expanded main tree](https://huggingface.co/api/models/meta-llama/Llama-3.1-8B-Instruct/tree/main?expand=true), [Llama official July 24 expanded tree](https://huggingface.co/api/models/meta-llama/Llama-3.1-8B-Instruct/tree/07eb05b21d191a58c577b4a45982fe0c049d0693?expand=true).

**FIDELITY implication** — proposed change: qualify the template deviation in §6. The latest official file edits are all in 2024. The complete Llama history remains gated.

**UNRESOLVED** — no post-cutoff change found, with two Llama commits verified and complete Llama history gated.

## C4. Rendered demo and persona prompts

Used ATP2 data row 0 (ID **104210**) for both conditions. The persona example appends the exact ATP1-by-ID text after the release separator. Rendering used `apply_chat_template(messages, tokenize=False, add_generation_prompt=True)`. The saved files are raw UTF-8 bytes. Llama includes both default date lines, including **Today Date: 26 Jul 2024**.

The two Transformers versions produced identical rendered byte hashes and full token-sequence hashes for both tokenization settings in all six examples.

| Model | Condition | Tokens with specials | First five with specials | Tokens without specials | First five without specials |
|---|---|---:|---|---:|---|
| Qwen | [demo](rendered_examples/qwen_demo.txt) | 323 | `[151644, 8948, 198, 2610, 525]` | 323 | `[151644, 8948, 198, 2610, 525]` |
| Qwen | [persona_matched](rendered_examples/qwen_persona_matched.txt) | 609 | `[151644, 8948, 198, 2610, 525]` | 609 | `[151644, 8948, 198, 2610, 525]` |
| Llama | [demo](rendered_examples/llama_demo.txt) | 338 | `[128000, 128000, 128006, 9125, 128007]` | 337 | `[128000, 128006, 9125, 128007, 271]` |
| Llama | [persona_matched](rendered_examples/llama_persona_matched.txt) | 618 | `[128000, 128000, 128006, 9125, 128007]` | 617 | `[128000, 128006, 9125, 128007, 271]` |
| Mistral | [demo](rendered_examples/mistral_demo.txt) | 349 | `[1, 1, 3, 1763, 1228]` | 348 | `[1, 3, 1763, 1228, 1032]` |
| Mistral | [persona_matched](rendered_examples/mistral_persona_matched.txt) | 662 | `[1, 1, 3, 1763, 1228]` | 661 | `[1, 3, 1763, 1228, 1032]` |

**FIDELITY implication** — no change.

**PASS** — all six examples rendered and tokenized consistently across versions.

## D1. Verbatim recovery of the MMMU functions

Neither imported function is defined in the released `synrec.utils`. MMMU puts `parse_multi_choice_response(response, all_choices, index2ans)` in `eval_utils.py` and `get_multi_choice_info(options)` in `data_utils.py`. Both match the arity, argument order, and unpacked return values of the ATP1 and ATP2 call sites. The two function bodies, including comments and layout, are byte-identical to MMMU at commit `aa9b70da92c2825b3d544d1a11b36856bd92f6c3`. The module adds source headers and imports, with the seed controlled by its caller. This source establishes a compatible implementation for sensitivity analysis. The historical parser is absent from the release. [MMMU parser](https://github.com/MMMU-Benchmark/MMMU/blob/aa9b70da92c2825b3d544d1a11b36856bd92f6c3/mmmu/utils/eval_utils.py#L10), [MMMU choice helper](https://github.com/MMMU-Benchmark/MMMU/blob/aa9b70da92c2825b3d544d1a11b36856bd92f6c3/mmmu/utils/data_utils.py#L58), [src/synrec/utils.py](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/src/synrec/utils.py), [ATP1 simulate.py:69–73](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/datasets/atp1/simulate.py), [ATP2 simulate.py:74–78](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/datasets/atp2/simulate.py).

**FIDELITY implication** — no change.

**PASS** — 2 functions recovered verbatim and both signatures match the call sites.

## D2. Raw choice-string behavior

The first ATP2 `choices` cell is `['Excellent', 'Good', 'Only fair', 'Poor', 'Not sure', 'Refused/Web blank']`. Passing it directly yields **75** keys, from `A` to U+008B. The first ten are **A, B, C, D, E, F, G, H, I, J** and their values are, in order, `[`, `'`, `E`, `x`, `c`, `e`, `l`, `l`, `e`, `n`. A uniform fallback can return **69/75** keys outside A–F.

Evaluating the literal first yields **6** keys, **A, B, C, D, E, F**, mapped to Excellent, Good, Only fair, Poor, Not sure, and Refused/Web blank. Each column below uses one Python RNG seeded with **42** before running the four inputs in order. Fallback is measured by comparing RNG state before and after the call.

| Response | Raw string result | Evaluated list result |
|---|---|---|
| `D` | `D` | `D` |
| `Poor` | `O` (random fallback) | `F` (random fallback) |
| `D. Poor` | `D` (random fallback) | `A` (random fallback) |
| Long answer quoted below | `a` | `D` |

> After thinking about this question for quite a while, I would say the justices are doing a poor job at keeping politics out of their decisions.

Both maps accept bare `D` as a recognized key. `Poor` and `D. Poor` are too short to reach MMMU's more-than-five-words answer-text branch, and the internal period prevents the space-delimited match for `D`. The raw key space recognizes the long example's standalone lowercase `a` as an index. The evaluated map reaches text matching and finds `Poor`. Other long raw responses can also match individual characters as substrings. The deterministic `D` on the long example uses the evaluated list as intended. The random `D` on the short raw example shows why recording the fallback count matters.

**FIDELITY implication** — no change.

**PASS** — the raw call constructs 75 character choices versus 6 answer choices after evaluation.

## D3. Released simulator input path

Both ATP simulators read `data/atp/human_test.csv` relative to the invocation directory. The files in each released dataset directory are at `data/human_test.csv`, which is also the path used by ATP2's evaluator. The audit used the actual release paths. [ATP1 simulate.py:46](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/datasets/atp1/simulate.py), [ATP2 simulate.py:49](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/datasets/atp2/simulate.py), [ATP2 evaluate.py](https://github.com/skrsteski/survey-simulations/blob/d0926093b57b373760679c4b6d7ef01d4447c387/datasets/atp2/evaluate.py).

**FIDELITY implication** — proposed change: record the released simulator path mismatch in §6.

**PASS** — both simulator paths differ from the tracked dataset paths.

## Commands and artifacts

Run commands below in the rerun folder from Git Bash. The audit script prints reproducible A1–A6 JSON from the local upstream checkout. The remaining checks used the pinned public source references above and offline tokenizer runs.

```bash
unset VIRTUAL_ENV
export PYTHONUTF8=1 UV_CACHE_DIR=.venv-cache UV_PYTHON_INSTALL_DIR=.venv-python
uv venv --python 3.12 .venv
uv pip install --no-config --default-index https://pypi.org/simple --python .venv/Scripts/python.exe transformers==4.51.3 jinja2==3.1.6
uv pip install --no-config --default-index https://pypi.org/simple --python .venv/Scripts/python.exe sentencepiece==0.2.1 protobuf==6.33.5
uv pip freeze --python .venv/Scripts/python.exe > requirements.txt
uv pip check --python .venv/Scripts/python.exe
.venv/Scripts/python.exe scripts/check_provenance.py > .venv/provenance-source/a-results.json
uv pip install --no-config --default-index https://pypi.org/simple --target .venv/v553 --python .venv/Scripts/python.exe transformers==5.5.3 jinja2==3.1.6 sentencepiece==0.2.1 protobuf==6.33.5
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1
.venv/Scripts/python.exe .venv/verify_render_and_parser.py > .venv/provenance-source/render-parser.json
PYTHONPATH=.venv/v553 .venv/Scripts/python.exe .venv/verify_transformers_553.py > .venv/provenance-source/transformers-553-runtime.json
```

The isolated 5.5.3 checks used `PYTHONPATH=.venv/v553`. Both versions used `HF_HUB_OFFLINE=1` and local model-file directories for tokenizer loading. The JSON records exact versions for the isolated check. The requirements file pins the main 4.51.3 environment.
