# Task 04 Featherless cost estimate

Public, unauthenticated model prices fetched at `2026-11-26T01:50:09.971327+00:00`. Prices are USD per million tokens in the first table.
Prompt counts use `tokens_with_special` from every request, including both co-primary Mistral configurations.

| Model | Prompt $/M | Completion $/M |
| --- | ---: | ---: |
| [Qwen/Qwen2.5-7B-Instruct](https://api.featherless.ai/v1/models/Qwen/Qwen2.5-7B-Instruct) | 0.17 | 0.20 |
| [meta-llama/Llama-3.1-8B-Instruct](https://api.featherless.ai/v1/models/meta-llama/Llama-3.1-8B-Instruct) | 0.20 | 0.32 |
| [mistralai/Mistral-7B-Instruct-v0.3](https://api.featherless.ai/v1/models/mistralai/Mistral-7B-Instruct-v0.3) | 0.40 | 0.80 |

| Config | Requests | Input tokens | Expected output tokens | Pessimistic output tokens | Ceiling output tokens | Expected USD | Pessimistic USD | Ceiling USD |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| qwen | 9,630 | 4,813,730 | 19,260 | 511,864 | 9,861,120 | $0.8222 | $0.9207 | $2.7906 |
| llama | 9,630 | 4,936,460 | 19,260 | 511,864 | 9,861,120 | $0.9935 | $1.1511 | $4.1429 |
| mistral_greedy | 3,852 | 2,112,374 | 7,704 | 204,950 | 3,944,448 | $0.8511 | $1.0089 | $4.0005 |
| mistral_t07 | 9,630 | 5,280,935 | 19,260 | 511,864 | 9,861,120 | $2.1278 | $2.5219 | $10.0013 |
| **Total** | 32,742 | 17,143,499 | 65,484 | 1,740,542 | 33,527,808 | $4.7945 | $5.6026 | $20.9352 |

Expected uses 2 completion tokens per response. Pessimistic assigns the full cap to 5% of responses (rounded up within each config) and the expected length to the rest. The absolute ceiling uses the cap for every response.

Recommend a **$10 top-up** and the configured **$8.00 full-run budget cap**. The top-up rounds 1.5 times the pessimistic estimate up to the next $5 multiple.

## Input tokens by condition

| Config | Condition | Requests | Input tokens |
| --- | --- | ---: | ---: |
| qwen | demo | 3,210 | 1,010,400 |
| qwen | persona_matched | 3,210 | 1,901,965 |
| qwen | persona_released | 3,210 | 1,901,365 |
| llama | demo | 3,210 | 1,063,035 |
| llama | persona_matched | 3,210 | 1,936,980 |
| llama | persona_released | 3,210 | 1,936,445 |
| mistral_greedy | demo | 1,284 | 438,098 |
| mistral_greedy | persona_matched | 1,284 | 837,304 |
| mistral_greedy | persona_released | 1,284 | 836,972 |
| mistral_t07 | demo | 3,210 | 1,095,245 |
| mistral_t07 | persona_matched | 3,210 | 2,093,260 |
| mistral_t07 | persona_released | 3,210 | 2,092,430 |

## Task 05 pilot estimate

The pilot now makes 88 generation requests before retries. That includes 75
main completions, six chat diagnostics, and seven one-token BOS confirmations.
Qwen has one candidate. Llama and Mistral each have three, and the two Mistral
configs share one probe set. There are also three to seven `/v1/tokenize`
probes in the verified mock modes.

| Generation requests | Count | Estimated USD |
| --- | ---: | ---: |
| Main completions | 75 | $0.01303108 |
| Chat diagnostics | 6 | $0.00052479 |
| One-token BOS confirmations | 7 | $0.00067827–$0.00068007 |
| **Pilot total** | **88** | **$0.01423414–$0.01423594** |

This estimate uses the recorded model rates and two output tokens per main
completion and chat diagnostic. Chat input uses local template counts. The
confirmation range uses the demo row-0 candidate counts with and without
automatic server BOS. The total excludes retries and any provider charges for
`/v1/tokenize`.
