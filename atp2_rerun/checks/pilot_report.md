# Task 05 pilot report

**NO-GO** · Featherless · `2026-11-27T00:36:35.442049+00:00`

- Piloted configs: qwen, llama, mistral_greedy, mistral_t07.
- mistralai/Mistral-7B-Instruct-v0.3. No completion probe variant matched the HF pipeline prompt count.

## Tokenization probes

The server's `/tokenize` returns a count only, so this compares counts, not token IDs.

| Model | BOS adjustment | HF pipeline target | Local without added special tokens | Server count | Count comparison |
| --- | --- | ---: | ---: | ---: | --- |
| Qwen/Qwen2.5-7B-Instruct | none | 323 | 323 | 323 | matches HF pipeline count |
| meta-llama/Llama-3.1-8B-Instruct | none | 338 | 337 | 338 | matches HF pipeline count |
| mistralai/Mistral-7B-Instruct-v0.3 | none | 349 | 348 | 349 | matches HF pipeline count |

## Completion BOS confirmation

Each candidate used the demo row-0 prompt with `max_tokens=1`. The decision uses the billed prompt count recovered from `usage.cost`; `usage.prompt_tokens` is shown for reference only because Featherless reports it inconsistently with its own tokenizer and billing.

| Model | BOS adjustment | HF pipeline target | Billed prompt tokens | Reported `prompt_tokens` | Result |
| --- | --- | ---: | ---: | ---: | --- |
| Qwen/Qwen2.5-7B-Instruct | none | 323 | 323 | 320 | match |
| meta-llama/Llama-3.1-8B-Instruct | none | 338 | 338 | 359 | match |
| meta-llama/Llama-3.1-8B-Instruct | strip | 338 | 337 | 354 | count differs |
| meta-llama/Llama-3.1-8B-Instruct | prepend | 338 | 339 | 363 | count differs |
| mistralai/Mistral-7B-Instruct-v0.3 | none | 349 | — | — | Invalid success response or token usage |
| mistralai/Mistral-7B-Instruct-v0.3 | strip | 349 | — | — | HTTP 500 |
| mistralai/Mistral-7B-Instruct-v0.3 | prepend | 349 | — | — | HTTP 500 |

| Config | Confirmed BOS adjustment |
| --- | --- |
| qwen | none |
| llama | none |
| mistral_greedy | — |
| mistral_t07 | — |

## Completion and chat checks

Parser rates use successful responses and count A–F. Latency includes retries.

| Config | Transport | Success / final | Primary | Paper-compatible | Strict | Paper fallbacks | Finish reasons | Mean latency (s) | Mean USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| qwen | completions | 15/15 | 33.3% | 33.3% | 93.3% | 9 | stop=15 | 3.524 | $0.00008769 |
| qwen | chat | 2/2 | 100.0% | 100.0% | 100.0% | 0 | stop=2 | 2.758 | $0.00005400 |
| llama | completions | 15/15 | 100.0% | 100.0% | 100.0% | 0 | stop=15 | 1.176 | $0.00010517 |
| llama | chat | 2/2 | 100.0% | 100.0% | 100.0% | 0 | stop=2 | 1.141 | $0.00006222 |

Mistral greedy repeat agreement was 0/0 by exact response text and 0/0 among pairs with two primary answers.

## Per-request token counts and cost

Chat counts provide a template diagnostic. The completion target includes special tokens added by the HF string pipeline.

| Request | Transport | Billed prompt tokens | Reported `prompt_tokens` | Local target | Local without added special tokens | USD reported | USD estimated | Attempts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| llama\|demo\|104210\|s0 | completions | 338 | 359 | 338 | 337 | $0.00006792 | $0.00006824 | 1 |
| qwen\|demo\|118060\|s0 | completions | 320 | 320 | 320 | 320 | $0.00005480 | $0.00005480 | 1 |
| qwen\|persona_matched\|104210\|s0 | completions | 609 | 719 | 609 | 609 | $0.00010373 | $0.00010393 | 1 |
| qwen\|persona_released\|152957\|s0 | completions | 619 | 741 | 619 | 619 | $0.00010563 | $0.00010563 | 1 |
| qwen\|persona_released\|127284\|s0 | completions | 624 | 740 | 624 | 624 | $0.00010648 | $0.00010648 | 1 |
| qwen\|persona_matched\|127284\|s0 | completions | 624 | 740 | 624 | 624 | $0.00010628 | $0.00010648 | 1 |
| qwen\|demo\|154578\|s0 | completions | 306 | 311 | 306 | 306 | $0.00005242 | $0.00005242 | 1 |
| qwen\|persona_matched\|154578\|s0 | completions | 575 | 707 | 575 | 575 | $0.00009815 | $0.00009815 | 1 |
| qwen\|demo\|127284\|s0 | completions | 317 | 315 | 317 | 317 | $0.00005429 | $0.00005429 | 1 |
| llama\|demo\|118060\|s0 | completions | 335 | 358 | 335 | 334 | $0.00006732 | $0.00006764 | 1 |
| llama\|demo\|154578\|s0 | completions | 324 | 349 | 324 | 323 | $0.00006512 | $0.00006544 | 1 |
| llama\|demo\|127284\|s0 | completions | 332 | 353 | 332 | 331 | $0.00006672 | $0.00006704 | 1 |
| llama\|demo\|152957\|s0 | completions | 337 | 356 | 337 | 336 | $0.00006772 | $0.00006804 | 1 |
| llama\|persona_matched\|104210\|s0 | completions | 618 | 757 | 618 | 617 | $0.00012392 | $0.00012424 | 1 |
| llama\|persona_matched\|118060\|s0 | completions | 628 | 783 | 628 | 627 | $0.00012592 | $0.00012624 | 1 |
| llama\|persona_matched\|127284\|s0 | completions | 631 | 778 | 631 | 630 | $0.00012652 | $0.00012684 | 1 |
| llama\|persona_matched\|154578\|s0 | completions | 588 | 745 | 588 | 587 | $0.00011792 | $0.00011824 | 1 |
| llama\|persona_matched\|152957\|s0 | completions | 634 | 779 | 634 | 633 | $0.00012712 | $0.00012744 | 1 |
| llama\|persona_released\|104210\|s0 | completions | 618 | 757 | 618 | 617 | $0.00012392 | $0.00012424 | 1 |
| llama\|persona_released\|118060\|s0 | completions | 628 | 783 | 628 | 627 | $0.00012592 | $0.00012624 | 1 |
| llama\|persona_released\|152957\|s0 | completions | 634 | 779 | 634 | 633 | $0.00012712 | $0.00012744 | 1 |
| llama\|persona_released\|154578\|s0 | completions | 588 | 745 | 588 | 587 | $0.00011792 | $0.00011824 | 1 |
| llama\|persona_released\|127284\|s0 | completions | 631 | 778 | 631 | 630 | $0.00012652 | $0.00012684 | 1 |
| qwen\|persona_matched\|152957\|s0 | completions | 619 | 741 | 619 | 619 | $0.00010543 | $0.00010563 | 1 |
| qwen\|persona_released\|104210\|s0 | completions | 609 | 719 | 609 | 609 | $0.00010393 | $0.00010393 | 1 |
| qwen\|persona_matched\|118060\|s0 | completions | 623 | 744 | 623 | 623 | $0.00010611 | $0.00010631 | 1 |
| qwen\|persona_released\|154578\|s0 | completions | 575 | 707 | 575 | 575 | $0.00009815 | $0.00009815 | 1 |
| qwen\|demo\|152957\|s0 | completions | 318 | 318 | 318 | 318 | $0.00005446 | $0.00005446 | 1 |
| qwen\|persona_released\|118060\|s0 | completions | 623 | 744 | 623 | 623 | $0.00010611 | $0.00010631 | 1 |
| qwen\|demo\|104210\|s0 | completions | 323 | 320 | 323 | 323 | $0.00005931 | $0.00005531 | 1 |
| llama\|demo\|104210\|s0 | chat | 311 | 308 | 338 | 337 | $0.00006252 | $0.00006824 | 1 |
| llama\|demo\|118060\|s0 | chat | 308 | 307 | 335 | 334 | $0.00006192 | $0.00006764 | 1 |
| qwen\|demo\|118060\|s0 | chat | 315 | 307 | 320 | 320 | $0.00005375 | $0.00005480 | 1 |
| qwen\|demo\|104210\|s0 | chat | 318 | 308 | 323 | 323 | $0.00005426 | $0.00005531 | 1 |
