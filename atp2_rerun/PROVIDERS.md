# API availability of the three open models

Checked 2026-11-25 against public, unauthenticated provider endpoints. Re-check right before paying, because provider catalogs change often.

> **Update 2026-11-26 (paid run).** Qwen and Llama worked on Featherless. Mistral-7B-Instruct-v0.3 is listed as `active` (tier `warm`, `niche`) but is served incorrectly. Greedy requests return `no_response`, and sampled requests return garbled text (HANDOFF.md, "Scope change"). A listing that says `active` does not mean the model is usable. The remaining Mistral route is an HF Inference Endpoint (bf16), below.

## Summary

| Model (HF repo, current `main` sha) | Featherless.ai | Other serverless options | Status elsewhere |
| --- | --- | --- | --- |
| `Qwen/Qwen2.5-7B-Instruct` (`a09a3545…`) | **active**, $0.17 / $0.20 per M in/out tokens, ctx 32,768 | none found | DeepInfra deprecated (→ Qwen3-14B), Together deprecated 2026-07-29, OpenRouter has 0 endpoints, HF Inference Providers have no mapping |
| `meta-llama/Llama-3.1-8B-Instruct` (`0e9e39f2…`) | **active**, $0.20 / $0.32, ctx 32,768, gated (`is_gated: true`) | HF router: CoreWeave (**bf16**, $0.22/$0.22), DeepInfra (fp8, $0.02/$0.04), Groq, Amazon Bedrock. OpenRouter: DeepInfra fp8, Groq, Bedrock. Novita lists it. | DeepInfra bf16 variant deprecated, Together Turbo deprecated 2026-03-06 |
| `mistralai/Mistral-7B-Instruct-v0.3` (`c170c708…`) | **active**, $0.40 / $0.80 ("niche" multiplier), ctx 4,096, max completion 4,096 | none found | DeepInfra deprecated (→ Mistral-Small-3.2-24B), Together deprecated, OpenRouter has 0 endpoints, HF Inference Providers have no mapping |

**Featherless.ai is the only serverless provider found that serves all three.** It is the recommended provider, so all three models run on one stack.

## Evidence (reproducible GETs)

- Featherless: `GET https://api.featherless.ai/v1/models/<org>/<repo>` returned `"status":"active"` for all three, with the prices above and `availability.tier: "warm"`. The `huggingface_id` fields match the official HF repos (`66e81cbc…`, `6698d8a0…`, `664dc170…`).
- OpenRouter: `GET https://openrouter.ai/api/v1/models/<slug>/endpoints` returned `"endpoints":[]` for `qwen/qwen-2.5-7b-instruct` and `mistralai/mistral-7b-instruct-v0.3`, and four endpoints for `meta-llama/llama-3.1-8b-instruct`.
- Hugging Face: `GET https://huggingface.co/api/models/<repo>?expand[]=inferenceProviderMapping` returned `{}` for all three repos. `GET https://router.huggingface.co/v1/models` lists only Llama 3.1 8B (CoreWeave bf16, DeepInfra fp8, Groq, Bedrock).
- DeepInfra: `GET https://api.deepinfra.com/models/list` marks Qwen2.5-7B-Instruct, Mistral-7B-Instruct-v0.3 and bf16 Meta-Llama-3.1-8B-Instruct with a `deprecated` timestamp and a `replaced_by` model.
- Together: the public deprecations page (`docs.together.ai/docs/deprecations`) lists Qwen2.5-7B-Instruct (2026-07-29) and Meta-Llama-3.1-8B-Instruct-Turbo (2026-03-06). The model list API requires a key.

## Featherless facts relevant to fidelity

Source: featherless.ai/docs (Completions Endpoints, Models & Model Compatibility, Plans, Pay-As-You-Go and Credits, Concurrent Unit Limits). Last edited Nov 2026.

- **Precision.** "most models are served at FP8 precision (they are quantized before loading). Models under 5B are served at FP16 precision." All three models are 7–8B, so expect **FP8**. The paper ran **bf16** through HF `transformers`. This is a known deviation (see [FIDELITY.md](FIDELITY.md) §6). It applies equally to the demo-only and persona arms, which is why both arms are re-run.
- **Endpoints.** `/v1/chat/completions` and `/v1/completions` (raw `prompt` string; "official technical support for it has ended", but it remains available). `/v1/tokenize` returns server-side token ids for a string.
- **Sampling parameters.** `temperature` (0 = greedy), `top_p`, `top_k` (-1 = off), `min_p`, `repetition_penalty`, `presence_penalty`, `frequency_penalty`, `seed` ("Not reliable, as we use multiple servers"), `stop`, `stop_token_ids`, `max_tokens`, `min_tokens`. No `n` is documented, so each sample is a separate request.
- **Chat template.** For chat requests, "Featherless provides default template context values" before the user's `chat_template_kwargs`. Because this is not fully specified, the plan sends pre-rendered prompts to `/v1/completions` (see FIDELITY §4).
- **Billing.** Pay-As-You-Go has a $0/month base. Prepaid credits start at a **$5 minimum top-up**, are charged per successful request, and do not expire. Each response returns `usage.cost` in USD. 100 concurrent units; 7–8B models cost 1 unit per request. Requests over the budget return HTTP 429.
- **Privacy.** Featherless states that it does not log prompts or completions.
- **Gated Llama.** Featherless lists `meta-llama/Llama-3.1-8B-Instruct` as `is_gated: true`. The docs do not say whether a linked HF account with granted access is needed. The pilot will surface a 403 if it is (see HANDOFF.md).

## Alternative if bf16 fidelity is later required

Hugging Face Inference Endpoints (dedicated, billed hourly, no local hardware). Deploy each official repo at a pinned revision in bf16 with vLLM or TGI, which exposes an OpenAI-compatible API. Listed AWS prices are $0.80/h for 1×L4 (24 GB), $1.00/h for 1×A10G and $1.80/h for 1×L40S. A 7–8B bf16 model fits on one L4/A10G. At these request volumes each model should take well under an hour. The setup is heavier (endpoint creation, scale-to-zero, Llama licence acceptance on HF), so this is kept as a robustness check, not the primary path.

GPT-4o-mini is out of scope here (TODO: it is no longer available through the API; a substitute must be labelled as such).
