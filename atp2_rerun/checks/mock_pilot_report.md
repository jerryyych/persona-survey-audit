# Task 05 mock pilot report

**GO** · Local mock · `2026-11-26T05:25:43.535560+00:00`

- One-token completion probes confirmed a BOS adjustment for every config. All main pilot billed prompt counts (from usage.cost) matched the HF pipeline targets.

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
| Qwen/Qwen2.5-7B-Instruct | none | 323 | 323 | 344 | match |
| meta-llama/Llama-3.1-8B-Instruct | none | 338 | 338 | 359 | match |
| meta-llama/Llama-3.1-8B-Instruct | strip | 338 | 337 | 358 | count differs |
| meta-llama/Llama-3.1-8B-Instruct | prepend | 338 | 339 | 360 | count differs |
| mistralai/Mistral-7B-Instruct-v0.3 | none | 349 | 349 | 370 | match |
| mistralai/Mistral-7B-Instruct-v0.3 | strip | 349 | 348 | 369 | count differs |
| mistralai/Mistral-7B-Instruct-v0.3 | prepend | 349 | 350 | 371 | count differs |

| Config | Confirmed BOS adjustment |
| --- | --- |
| qwen | none |
| llama | none |
| mistral_greedy | none |
| mistral_t07 | none |

## Completion and chat checks

Parser rates use successful responses and count A–F. Latency includes retries.

| Config | Transport | Success / final | Primary | Paper-compatible | Strict | Paper fallbacks | Finish reasons | Mean latency (s) | Mean USD |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| qwen | completions | 15/15 | 100.0% | 86.7% | 86.7% | 0 | stop=15 | 0.020 | $0.00008773 |
| qwen | chat | 2/2 | 100.0% | 100.0% | 100.0% | 0 | stop=2 | 0.031 | $0.00005505 |
| llama | completions | 15/15 | 100.0% | 100.0% | 100.0% | 0 | stop=15 | 0.025 | $0.00010522 |
| llama | chat | 2/2 | 100.0% | 100.0% | 100.0% | 0 | stop=2 | 0.031 | $0.00006742 |
| mistral_greedy | completions | 30/30 | 100.0% | 100.0% | 100.0% | 0 | stop=30 | 0.027 | $0.00022445 |
| mistral_greedy | chat | 2/2 | 100.0% | 100.0% | 100.0% | 0 | stop=2 | 0.031 | $0.00013880 |
| mistral_t07 | completions | 15/15 | 100.0% | 100.0% | 100.0% | 0 | stop=15 | 0.027 | $0.00022445 |

Mistral greedy repeat agreement was 15/15 by exact response text and 15/15 among pairs with two primary answers.

## Per-request token counts and cost

Chat counts provide a template diagnostic. The completion target includes special tokens added by the HF string pipeline.

| Request | Transport | Billed prompt tokens | Reported `prompt_tokens` | Local target | Local without added special tokens | USD reported | USD estimated | Attempts |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| qwen\|demo\|154578\|s0 | completions | 306 | 327 | 306 | 306 | $0.00005222 | $0.00005242 | 1 |
| qwen\|demo\|118060\|s0 | completions | 320 | 341 | 320 | 320 | $0.00005460 | $0.00005480 | 1 |
| qwen\|persona_matched\|104210\|s0 | completions | 609 | 630 | 609 | 609 | $0.00010393 | $0.00010393 | 1 |
| qwen\|demo\|104210\|s0 | completions | 323 | 344 | 323 | 323 | $0.00005511 | $0.00005531 | 1 |
| qwen\|demo\|152957\|s0 | completions | 318 | 339 | 318 | 318 | $0.00005446 | $0.00005446 | 1 |
| qwen\|persona_matched\|118060\|s0 | completions | 623 | 644 | 623 | 623 | $0.00010611 | $0.00010631 | 1 |
| qwen\|persona_released\|152957\|s0 | completions | 619 | 640 | 619 | 619 | $0.00010543 | $0.00010563 | 1 |
| qwen\|persona_matched\|152957\|s0 | completions | 619 | 640 | 619 | 619 | $0.00010543 | $0.00010563 | 1 |
| qwen\|persona_released\|118060\|s0 | completions | 623 | 644 | 623 | 623 | $0.00010611 | $0.00010631 | 1 |
| qwen\|persona_released\|154578\|s0 | completions | 575 | 596 | 575 | 575 | $0.00009795 | $0.00009815 | 1 |
| qwen\|persona_matched\|154578\|s0 | completions | 575 | 596 | 575 | 575 | $0.00009795 | $0.00009815 | 1 |
| llama\|demo\|104210\|s0 | completions | 338 | 359 | 338 | 337 | $0.00006792 | $0.00006824 | 1 |
| qwen\|persona_released\|127284\|s0 | completions | 624 | 645 | 624 | 624 | $0.00010928 | $0.00010648 | 1 |
| qwen\|demo\|127284\|s0 | completions | 317 | 338 | 317 | 317 | $0.00005409 | $0.00005429 | 1 |
| qwen\|persona_matched\|127284\|s0 | completions | 624 | 645 | 624 | 624 | $0.00010928 | $0.00010648 | 1 |
| qwen\|persona_released\|104210\|s0 | completions | 609 | 630 | 609 | 609 | $0.00010393 | $0.00010393 | 1 |
| llama\|demo\|118060\|s0 | completions | 335 | 356 | 335 | 334 | $0.00006732 | $0.00006764 | 1 |
| llama\|demo\|127284\|s0 | completions | 332 | 353 | 332 | 331 | $0.00006672 | $0.00006704 | 1 |
| llama\|persona_matched\|118060\|s0 | completions | 628 | 649 | 628 | 627 | $0.00012624 | $0.00012624 | 1 |
| llama\|demo\|152957\|s0 | completions | 337 | 358 | 337 | 336 | $0.00006772 | $0.00006804 | 1 |
| llama\|demo\|154578\|s0 | completions | 324 | 345 | 324 | 323 | $0.00006512 | $0.00006544 | 1 |
| llama\|persona_matched\|104210\|s0 | completions | 618 | 639 | 618 | 617 | $0.00012392 | $0.00012424 | 1 |
| llama\|persona_released\|104210\|s0 | completions | 618 | 639 | 618 | 617 | $0.00012392 | $0.00012424 | 1 |
| llama\|persona_released\|118060\|s0 | completions | 628 | 649 | 628 | 627 | $0.00012624 | $0.00012624 | 1 |
| llama\|persona_matched\|154578\|s0 | completions | 588 | 609 | 588 | 587 | $0.00011792 | $0.00011824 | 1 |
| llama\|persona_matched\|127284\|s0 | completions | 631 | 652 | 631 | 630 | $0.00012652 | $0.00012684 | 1 |
| llama\|persona_released\|152957\|s0 | completions | 634 | 655 | 634 | 633 | $0.00012712 | $0.00012744 | 1 |
| llama\|persona_released\|154578\|s0 | completions | 588 | 609 | 588 | 587 | $0.00011792 | $0.00011824 | 1 |
| mistral_greedy\|demo\|104210\|s0 | completions | 349 | 370 | 349 | 348 | $0.00014040 | $0.00014120 | 1 |
| llama\|persona_matched\|152957\|s0 | completions | 634 | 655 | 634 | 633 | $0.00012712 | $0.00012744 | 1 |
| llama\|persona_released\|127284\|s0 | completions | 631 | 652 | 631 | 630 | $0.00012652 | $0.00012684 | 1 |
| mistral_greedy\|demo\|104210\|s1 | completions | 349 | 370 | 349 | 348 | $0.00014040 | $0.00014120 | 1 |
| mistral_greedy\|demo\|118060\|s0 | completions | 343 | 364 | 343 | 342 | $0.00013800 | $0.00013880 | 1 |
| mistral_greedy\|demo\|118060\|s1 | completions | 343 | 364 | 343 | 342 | $0.00013800 | $0.00013880 | 1 |
| mistral_greedy\|demo\|152957\|s1 | completions | 346 | 367 | 346 | 345 | $0.00013920 | $0.00014000 | 1 |
| mistral_greedy\|demo\|152957\|s0 | completions | 346 | 367 | 346 | 345 | $0.00013920 | $0.00014000 | 1 |
| mistral_greedy\|demo\|127284\|s0 | completions | 340 | 361 | 340 | 339 | $0.00013680 | $0.00013760 | 1 |
| mistral_greedy\|demo\|127284\|s1 | completions | 340 | 361 | 340 | 339 | $0.00013680 | $0.00013760 | 1 |
| mistral_greedy\|persona_matched\|127284\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_greedy\|demo\|154578\|s0 | completions | 333 | 354 | 333 | 332 | $0.00013400 | $0.00013480 | 1 |
| mistral_greedy\|persona_matched\|152957\|s0 | completions | 675 | 696 | 675 | 674 | $0.00027080 | $0.00027160 | 1 |
| mistral_greedy\|persona_matched\|118060\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_greedy\|persona_matched\|104210\|s0 | completions | 662 | 683 | 662 | 661 | $0.00026560 | $0.00026640 | 1 |
| mistral_greedy\|persona_matched\|127284\|s1 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_greedy\|persona_matched\|104210\|s1 | completions | 662 | 683 | 662 | 661 | $0.00026560 | $0.00026640 | 1 |
| mistral_greedy\|persona_matched\|152957\|s1 | completions | 675 | 696 | 675 | 674 | $0.00027080 | $0.00027160 | 1 |
| mistral_greedy\|demo\|154578\|s1 | completions | 333 | 354 | 333 | 332 | $0.00013400 | $0.00013480 | 1 |
| mistral_greedy\|persona_matched\|118060\|s1 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_greedy\|persona_released\|118060\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_greedy\|persona_matched\|154578\|s0 | completions | 633 | 654 | 633 | 632 | $0.00025400 | $0.00025480 | 1 |
| mistral_greedy\|persona_released\|118060\|s1 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_greedy\|persona_released\|104210\|s0 | completions | 662 | 683 | 662 | 661 | $0.00026560 | $0.00026640 | 1 |
| mistral_greedy\|persona_released\|104210\|s1 | completions | 662 | 683 | 662 | 661 | $0.00026560 | $0.00026640 | 1 |
| mistral_greedy\|persona_matched\|154578\|s1 | completions | 633 | 654 | 633 | 632 | $0.00025400 | $0.00025480 | 1 |
| mistral_greedy\|persona_released\|154578\|s0 | completions | 633 | 654 | 633 | 632 | $0.00025400 | $0.00025480 | 1 |
| mistral_greedy\|persona_released\|154578\|s1 | completions | 633 | 654 | 633 | 632 | $0.00025400 | $0.00025480 | 1 |
| mistral_greedy\|persona_released\|127284\|s1 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_t07\|demo\|127284\|s0 | completions | 340 | 361 | 340 | 339 | $0.00013680 | $0.00013760 | 1 |
| mistral_t07\|demo\|118060\|s0 | completions | 343 | 364 | 343 | 342 | $0.00013800 | $0.00013880 | 1 |
| mistral_greedy\|persona_released\|127284\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_t07\|demo\|104210\|s0 | completions | 349 | 370 | 349 | 348 | $0.00014040 | $0.00014120 | 1 |
| mistral_greedy\|persona_released\|152957\|s1 | completions | 675 | 696 | 675 | 674 | $0.00027080 | $0.00027160 | 1 |
| mistral_greedy\|persona_released\|152957\|s0 | completions | 675 | 696 | 675 | 674 | $0.00027080 | $0.00027160 | 1 |
| mistral_t07\|demo\|152957\|s0 | completions | 346 | 367 | 346 | 345 | $0.00013920 | $0.00014000 | 1 |
| mistral_t07\|demo\|154578\|s0 | completions | 333 | 354 | 333 | 332 | $0.00013400 | $0.00013480 | 1 |
| mistral_t07\|persona_matched\|152957\|s0 | completions | 675 | 696 | 675 | 674 | $0.00027080 | $0.00027160 | 1 |
| mistral_t07\|persona_matched\|104210\|s0 | completions | 662 | 683 | 662 | 661 | $0.00026560 | $0.00026640 | 1 |
| mistral_t07\|persona_matched\|127284\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_t07\|persona_matched\|118060\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_t07\|persona_released\|104210\|s0 | completions | 662 | 683 | 662 | 661 | $0.00026560 | $0.00026640 | 1 |
| mistral_t07\|persona_matched\|154578\|s0 | completions | 633 | 654 | 633 | 632 | $0.00025400 | $0.00025480 | 1 |
| mistral_t07\|persona_released\|154578\|s0 | completions | 633 | 654 | 633 | 632 | $0.00025400 | $0.00025480 | 1 |
| mistral_t07\|persona_released\|152957\|s0 | completions | 675 | 696 | 675 | 674 | $0.00027080 | $0.00027160 | 1 |
| mistral_t07\|persona_released\|118060\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| mistral_t07\|persona_released\|127284\|s0 | completions | 684 | 705 | 684 | 683 | $0.00027440 | $0.00027520 | 1 |
| qwen\|demo\|118060\|s0 | chat | 320 | 341 | 320 | 320 | $0.00005480 | $0.00005480 | 1 |
| qwen\|demo\|104210\|s0 | chat | 323 | 344 | 323 | 323 | $0.00005531 | $0.00005531 | 1 |
| llama\|demo\|118060\|s0 | chat | 334 | 355 | 335 | 334 | $0.00006712 | $0.00006764 | 1 |
| mistral_greedy\|demo\|118060\|s0 | chat | 342 | 363 | 343 | 342 | $0.00013760 | $0.00013880 | 1 |
| llama\|demo\|104210\|s0 | chat | 337 | 358 | 338 | 337 | $0.00006772 | $0.00006824 | 1 |
| mistral_greedy\|demo\|104210\|s0 | chat | 348 | 369 | 349 | 348 | $0.00014000 | $0.00014120 | 1 |
