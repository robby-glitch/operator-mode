# Cheapest cloud "brain" - research of 22 Nov 2026

Research only. No sign-ups, no paid calls, no code changed. P = read on the provider's own page (primary). S = third-party page (secondary). Scores are from the Artificial Analysis (AA) models leaderboard page fetched 22 Nov 2026 (https://artificialanalysis.ai/leaderboards/models); that page labels each row with a reasoning setting (for example "Max"), and the score is for that setting, which bills more thinking tokens than a light setting.

## 1. Bottom line (cheapest workable, rank order, quality floor AA >= ~29)

1. **Claude Haiku 5.5** - $0.10 in / $0.01 cached / $0.50 out (P). AA 36, the best score among the sub-$1 options. Vision and tools. LIGHT/MEDIUM/HEAVY cached: about $2.7 / $9.9 / $33 a month. The tool already speaks the Anthropic API.
2. **Meta Muse Ember** - $0.10 / $0.004 / $0.50, AA 36. Prices are secondary only (S). Not checked against Meta's own page, and India access was not checked. Treat as "verify first".
3. **DeepSeek V4.1 Flash (1017)** - $0.30 in / $0.006 cached / $1.20 out at peak, half at off-peak (P). AA 33, vision and tools, 1M context. About $6.9 / $25.5 / $85 a month at peak prices. The cheapest cached input of all.
4. **MiniMax-M3.1-Flash** - $0.15 / $0.015 / $0.60 (P). AA 29. About $3.5 / $12.9 / $43.
5. **GLM-5.3-Flash (Z.ai)** - $0.15 / $0.03 / $0.50 (P). AA 28. About $3.2 / $11.8 / $39.7. Also **Qwen3.8-Flash** at $0.15 / ? / $0.47 (P), AA 29 for a "Flash-Next" row that may not be the same model; its cache price is not published.

Too weak: **Gemini 3.5 Flash-Lite** (AA 12), Mistral Small 4 Reasoning (AA 4), Mistral Medium 3.5 (AA 5), gpt-oss-120b (AA 4), Granite 4.2 8B (AA 5), and old nano/mini models (GPT-5 nano, GPT-4o-mini; no current AA score found). Do not use these for careful reasoning.

Quality ceiling if cheap is not enough: Kimi K3.1 Pro (AA 46, about $53 / $197 / $660 a month) and Gemini 4 Hydrogen (AA 54, about $40 / $147 / $492).

Honest scale: the whole cheap class costs about Rs 250 to 1,100 a month at LIGHT and MEDIUM. The choice among the top five is about quality and reliability, not money.

## 2. Price table (USD per 1M tokens)

| Provider / model | Input | Cached input | Output | Context | Tools | Vision | AA index | Source |
|---|---|---|---|---|---|---|---|---|
| Anthropic Claude Haiku 5.5 (prompt <=100k) | 0.10 | 0.01 (5-min cache write 0.125) | 0.50 | 1M (AA) | Yes | Yes (not confirmed on pricing page) | 36 | P platform.claude.com/docs/en/about-claude/pricing |
| Anthropic Haiku 5.5 (prompt >100k) | 0.50 | 0.05 | 2.50 | | | | | P same |
| Anthropic Haiku 4.5 | 1.00 | 0.10 | 5.00 | | Yes | Yes | n/a | P same |
| Meta Muse Ember | 0.10 | 0.004 | 0.50 | ~1M | ? | ? | 36 | S pricepertoken.com/pricing-page/model/meta-llama-muse-ember; AA row P |
| DeepSeek V4.1 Flash (peak) | 0.30 | 0.006 | 1.20 | 1M | Yes | Yes | 33 (Max) | P api-docs.deepseek.com/quick_start/pricing |
| DeepSeek V4.1 Flash (off-peak) | 0.15 | 0.003 | 0.60 | 1M | Yes | Yes | 33 | P same |
| DeepSeek V4 Pro 0813 (peak / off-peak) | 1.32 / 0.66 | 0.044 / 0.022 | 3.96 / 1.98 | 1M | Yes | No | 23 (Max) | P same |
| MiniMax M3.1 Flash | 0.15 | 0.015 | 0.60 | 1M (AA) | Yes (OpenAI/Anthropic-compatible) | ? | 29 | P platform.minimax.io/docs/guides/pricing-paygo |
| MiniMax M3 (<=512k) | 0.30 | 0.06 | 1.20 | 1M | Yes | ? | 19 | P same |
| Zhipu GLM-5.3-Flash | 0.15 | 0.03 | 0.50 | 1M (AA) | Yes | ? | 28 | P docs.z.ai/guides/overview/pricing |
| Zhipu GLM-5.3-FlashX | 0.37 | 0.075 | 1.25 | | | | n/a | P same |
| Zhipu GLM-5.3 | 1.40 | 0.26 | 4.40 | 1M | Yes | ? | 32 | P same |
| Zhipu GLM-4.7-Flash, 4.5-Flash | Free | Free | Free | ? | ? | ? | n/a | P same |
| Alibaba Qwen3.8-Flash (Singapore) | 0.15 | not published ("discount") | 0.47 | 1M | Yes | omni variant | 29 (Flash-Next, 256k) | P alibabacloud.com/help/en/model-studio/model-pricing |
| Alibaba Qwen3.7-Plus (<=256k) | 0.40 | not published | 1.60 | 256k / 1M | Yes | Yes | n/a | P same (labelled 20% off, limited time; list price shown) |
| Alibaba Qwen4-Max | 1.50 | 0.075 hit | 4.50 | 1M | Yes | Yes | 43 | P same |
| Moonshot Kimi K3.1 Pro | 2.00 | 0.20 | 10.00 | 1,048,576 | Yes | ? | 46 | S (several aggregators, e.g. qcode.cc); context + 5-min cache TTL are P platform.kimi.ai/docs/pricing/chat; price table did not load there |
| OpenAI GPT-6 Luna | 0.10 | 0.01 | 0.50 | 1M | Yes (not stated on page) | ? | 28 (Max) | P developers.openai.com/api/docs/pricing |
| OpenAI GPT-5.6 Luna | 0.20 | 0.02 | 1.20 | | | | n/a | P same |
| OpenAI GPT-5.4-nano / mini | 0.20 / 0.75 | 0.02 / 0.075 | 1.25 / 4.50 | | | | n/a | P same |
| OpenAI GPT-5-nano (old) | 0.05 | 0.005 | 0.40 | | | | n/a | P same |
| Google Gemini 3.5 Flash-Lite | 0.30 | 0.03 | 2.50 | 1M | Yes | Yes | 12 | P aistudio.google.com/docs/pricing |
| Google Gemini 3.6 Flash | 0.75 (1.50 from 1 Jan 2027) | 0.075 | 3.75 (7.50 from 1 Jan) | | Yes | Yes | n/a | P same |
| Google Gemini 3.8 Flash | 0.75 (1.50 from 1 Jan 2027) | 0.075 | 3.75 | | | | n/a | P same |
| Google Gemini 4 Hydrogen | 1.50 | 0.075 | 7.50 | 1M | Yes | Yes | 54 (Xhigh) | P same |
| Google Gemini 2.5 Flash-Lite | 0.10 | 0.01 | 0.40 | | | | n/a | P same; deprecated, reroutes 1 Dec 2026 (2.5 Pro/Flash) |
| xAI grok-build-0.1 | 1.00 | 0.20 | 2.00 | 500k | ? | ? | n/a | P docs.x.ai/docs/models |
| xAI Grok 4.3 / 4.20 | 1.25 | 0.20 | 2.50 | 1M | ? | ? | 35 (Grok 4.7) | P same |
| Mistral Large (pricing page) | 0.50 | up to 90% off | 1.50 | | | | 26 (Large 4) | P mistral.ai/pricing; Small/Medium prices not on page |
| Doubao Seed 2.x (BytePlus) | ~0.25-0.5 | ~0.10 | ~1.25-3 | | | | n/a | S/unclear; official table garbled - NOT verified |
| Xiaomi MiMo v2.6-flash | CNY 1.00 | ? | CNY 2.00 | | | | n/a | P mimo.mi.com/docs/en-US/price/pay-as-you-go (CNY; USD form not verified) |
| Baidu ERNIE 5.0 | 0.60-1.40 | ? | 2.10-5.60 | | | | n/a | S, sources disagree - NOT verified |
| Tencent Hy4 | ? | ? | ? | | | | 35 | price not found; AA score only |
| StepFun | ? | ? | ? | | | | n/a | price not found |

Thinking tokens: DeepSeek, Anthropic, Google ("incl. thinking"), Qwen ("both modes" same output price) and OpenAI bill reasoning as output. MiniMax and Z.ai pages do not say; assume yes. The 4,000 output tokens per call already include them.

Open-weight hosts (Groq, Cerebras, Together, Fireworks, DeepInfra, SambaNova, Novita, SiliconFlow, Parasail, Chutes) and OpenRouter per-model prices: NOT researched for current-generation models (see section 7). The OpenRouter model-list page I fetched showed no free models and no limits.

## 3. Cost table (USD per month, 21 trading days)

Method. Volumes: LIGHT 12.6M in / 3.4M out; MEDIUM 47M in / 12.6M out; HEAVY 158M in / 42M out (your figures). "Cached" assumes 4,000 of each 15,000 input tokens are cache reads: 840 / 3,150 / 10,500 calls a month, so 3.36M / 12.6M / 42M cached tokens; the rest of the input is billed at the full input price. Cache-write surcharges (Anthropic 1.25x on the first write) and storage fees are ignored; they add a few cents.

**Worked row (DeepSeek V4.1 Flash, peak price, LIGHT, cached):**
uncached input 12.6M - 3.36M = 9.24M x $0.30 = $2.772; cached 3.36M x $0.006 = $0.020; output 3.4M x $1.20 = $4.08; total = **$6.87**. No-cache: 12.6 x 0.30 + 3.4 x 1.20 = 3.78 + 4.08 = $7.86.
INR: 6.87 x 92.68 = Rs 637.

Exchange rate: Rs 92.68 per USD (Wise mid-market page, no timestamp shown, fetched 22 Nov 2026). Another source (OFX) showed 94.12 on 21 Oct 2026; use roughly Rs 93-94. Figures below use 92.68.

| Model | LIGHT no cache | LIGHT cached (Rs) | MEDIUM no cache | MEDIUM cached (Rs) | HEAVY no cache | HEAVY cached (Rs) |
|---|---|---|---|---|---|---|
| Claude Haiku 5.5 | $2.96 | $2.66 (Rs 246) | $11.00 | $9.87 (Rs 915) | $36.80 | $33.02 (Rs 3,060) |
| GPT-6 Luna (same prices) | $2.96 | $2.66 (Rs 246) | $11.00 | $9.87 (Rs 915) | $36.80 | $33.02 (Rs 3,060) |
| Muse Ember (S) | $2.96 | $2.64 (Rs 245) | $11.00 | $9.79 (Rs 907) | $36.80 | $32.77 (Rs 3,037) |
| DeepSeek V4.1 Flash, peak | $7.86 | $6.87 (Rs 637) | $29.22 | $25.52 (Rs 2,365) | $97.80 | $85.45 (Rs 7,920) |
| DeepSeek V4.1 Flash, all off-peak (best case) | $3.93 | $3.43 (Rs 318) | $14.61 | $12.76 (Rs 1,183) | $48.90 | $42.72 (Rs 3,959) |
| MiniMax M3.1 Flash | $3.93 | $3.48 (Rs 323) | $14.61 | $12.91 (Rs 1,196) | $48.90 | $43.23 (Rs 4,007) |
| GLM-5.3-Flash | $3.59 | $3.19 (Rs 296) | $13.35 | $11.84 (Rs 1,097) | $44.70 | $39.66 (Rs 3,676) |
| Qwen3.8-Flash (no cache price published) | $3.49 | n/a (<= $3.49) | $12.97 | n/a | $43.44 | n/a |
| Gemini 3.5 Flash-Lite (too weak) | $12.28 | $11.37 (Rs 1,054) | $45.60 | $42.20 (Rs 3,911) | $152.40 | $141.06 (Rs 13,074) |
| Gemini 3.6 Flash (price doubles 1 Jan 2027) | $22.20 | $19.93 (Rs 1,847) | $82.50 | $74.00 (Rs 6,858) | $276.00 | $247.65 (Rs 22,953) |
| Gemini 4 Hydrogen | $44.40 | $39.60 (Rs 3,670) | $165.00 | $147.00 (Rs 13,624) | $552.00 | $492.20 (Rs 45,617) |
| Kimi K3.1 Pro (S price) | $59.20 | $53.20 (Rs 4,931) | $220.00 | $197.30 (Rs 18,286) | $736.00 | $660.40 (Rs 61,207) |

DeepSeek peak hours are 01:00-04:00 and 06:00-10:00 UTC Mon-Fri; Indian market hours (03:45-10:00 UTC) are therefore about two-thirds peak, so a real DeepSeek bill sits between the peak and off-peak rows, nearer peak (about $5.8 / $21.6 / $72 cached).

Caveats on cost. Claude 4.7+ models use a tokenizer that makes about 30% more tokens for the same text (P, Anthropic pricing page); if Haiku 5.5 uses it, Haiku token counts and costs rise by up to 30% against other vendors' counts. Haiku 5.5 charges 5x if a single prompt exceeds 100k tokens; yours are about 15k, fine. Real token counts per vendor differ.

## 4. Free tiers

| Source | Limits found | Source type | Fits LIGHT (40/day) | MEDIUM (150/day) | HEAVY (500/day) |
|---|---|---|---|---|---|
| Google AI Studio free tier (Gemini 3.5 Flash-Lite, 3.6/3.8 Flash, 4 Hydrogen listed "Free of charge") | Pricing page: free-tier content IS used to improve products ("Yes"); paid tier No. Rate-limits page (P) only gave numbers for one model (200 RPM, 50,000 TPM, 10,000 RPD) and said per-model limits are in the AI Studio console. Older secondary figure: 5-15 RPM, 20-1,500 RPD. Limits per project, RPD resets midnight Pacific. | P (pricing, policy), S (older RPM/RPD) | Unknown | Unknown | Unknown |
| OpenRouter free (":free") models | 20 RPM; 50 requests/day, 1,000/day after buying about $10 of credits (the $10 threshold is S; docs use a placeholder). Failed requests reportedly count. No free models appeared on the model list I could read. | S + P docs reference | Yes (40 < 50) if a free tool-capable model exists | Only after $10 top-up (1,000/day) | Only after $10 top-up, tight |
| Z.ai GLM-4.7-Flash / GLM-4.5-Flash | Free, no price (P). Rate limits not found. Older models, AA score not found. | P | Unknown | Unknown | Unknown |
| Alibaba Model Studio | 1 million free tokens per model (P). One-off: about 66 calls of 15k+4k | P | No | No | No |
| DeepSeek | 10M trial tokens (S) one-off: about 500 calls | S | No | No | No |
| Groq | about 1,000 RPD, 30 RPM, Llama 3.3-class (old, weak) | S (Apr 2026) | Fits but weak model | Fits | Fits but weak |
| Cerebras | about 1M tokens/day = about 50 calls | S | Marginal | No | No |
| Mistral free | about 1B tokens/month, but data used for training (Experiment tier) | S | Yes | Yes | Yes, quality weak (AA 4-5) |
| GitHub Models | 150-1,000/day, 8K-128K context, older models | S | Maybe; context small | Maybe | No |
| Cloudflare Workers AI | about 10K neurons/day, 2K-8K context | S | No (context) | No | No |
| NVIDIA build.nvidia.com | about 1,000/day, 128K | S | Possible | Possible | Possible; terms prototyping only (not checked) |

Verdict: nothing free is confirmed to carry real use at your call size. Gemini AI Studio's free tier is the best-quality candidate but its current limits are unverified and free-tier data is used for training, which matters for private board data. Free tiers are best as a spare fallback; paid Haiku 5.5 at about Rs 250-900 a month is simpler and keeps data private.

## 5. Subscription / coding plans

| Plan | Price / quota | Terms |
|---|---|---|
| Z.ai GLM Coding Plan | From $18/month (Lite 2,000 credits per 5 h, 10,000 weekly; Pro 12,000 / 60,000; Max 28,000 / 140,000). Peak 14:00-18:00 SGT. (P docs.z.ai/devpack/overview) | Quoted from Z.ai terms (S snippets via search): "You shall not use the GLM Coding Plan quota for general-purpose API access or any scenarios outside such tools, including but not limited to directly invoking model APIs from your own applications, bots, websites, SaaS products or other systems." Also "GLM Coding Plan may only be used within officially supported tools and products." **Forbidden for your tool.** Separate pay-as-you-go keys since 16 Oct 2026. |
| Alibaba Model Studio Coding Plan | not retrieved | Quoted (S): "Do not use the plan's API key for automated scripts, application backends, or other non-interactive scenarios." **Forbidden.** |
| Kimi Code membership | prices not retrieved (Go 1x, Explore 3x, Build 7.5x quota; annual = 10 months price) | Summary (S): programming use must stay within Kimi CLI and listed coding agents; key "can also be used in compatible third-party environments where technically possible". **Unclear; I would not rely on it.** |
| MiniMax Token Plan | prices not retrieved | Key is separate from pay-as-you-go keys; page says it works with "any AI tool that supports the OpenAI-compatible or Anthropic-compatible protocol" (P) but has no explicit custom-app clause; MiniMax may adjust limits at peak. **Unclear.** |
| Xiaomi MiMo Token Plan | not retrieved | Search snippet says it mentions scripts and custom application backends; full terms not seen. **Unclear; worth reading.** |

Bottom line: the flat plans are not meant for a custom tool calling an API, and pay-as-you-go is so cheap at your volume (about Rs 250-4,000 a month) that a plan saves nothing and risks being cut off.

## 6. Practical hurdles for a user in India

- Card payment: Anthropic, OpenAI and Google take cards and bill in USD (Anthropic page: "Major credit cards are accepted", P). Indian cards can fail international/e-mandate rules; the pages say nothing about India specifically. A vendor claim (S, commercial) says Indian debit cards often decline at DeepSeek. Not verified.
- DeepSeek: prepaid, top-up by bank card, PayPal, Alipay or WeChat Pay by region (S); error 402 when empty; balance does not expire (S).
- Alibaba Cloud international: rejects prepaid/virtual/gift cards (S); unverified accounts stop after the free quota; individual verification about 3 business days, document country must match account country (S). Use the Singapore region.
- Z.ai, MiniMax, Moonshot: signup/KYC/minimum top-up not found.
- Latency from India to Chinese endpoints: not measured; the cached-read price of DeepSeek and the 1M context do not help if round trips are slow. Test before committing.
- Meta Muse Ember: availability for Indian billing not verified.

## 7. What I could not verify

- Doubao / Seed 2.x on BytePlus: official pricing table garbled; third-party numbers disagree. Not priced.
- ERNIE 5.0, Tencent Hy4, StepFun: no reliable price; Hy4 has AA 35 only.
- Kimi K3.1 Pro price: only aggregators; Moonshot's page loaded without the table.
- Muse Ember: price from aggregators only; no Meta page read; tool-calling support unknown.
- Qwen3.8-Flash and 3.7-Plus cache prices (page says "discount", no number); the AA 29 row is "Flash-Next" and may be a different model.
- Haiku 5.5 vision and GPT-6 Luna / GLM Flash / MiniMax tool and vision support were not read on a model page (only inferred or unknown, marked "?").
- Gemini free-tier limits for the current models (the page showed one model only); GLM-4.7-Flash free limits.
- OpenRouter current free model list, and OpenRouter/DeepInfra/Together/Fireworks/Groq/Cerebras prices for current open models. Cheaper hosted copies of DeepSeek/Qwen/GLM/Kimi may exist.
- Reliability, outages and latency for every provider; there was no independent data.
- AA index scores are at a high reasoning setting ("Max"); with a lighter setting scores and output tokens would be lower. They measure general intelligence, not your rule-following or number-handling task. Run a blind test of 20 real boards before choosing.
- Exchange rate has no timestamp (Wise) and moves.
- Subscription terms for Kimi, MiniMax and MiMo plans were seen only as search summaries.
- The AA headline that DeepSeek V4 Pro (23) scores below V4.1 Flash (33) looks odd; I did not investigate.

## 8. Sources

Primary:
- DeepSeek pricing: https://api-docs.deepseek.com/quick_start/pricing
- Google Gemini pricing: https://aistudio.google.com/docs/pricing ; rate limits: https://aistudio.google.com/docs/rate-limits
- OpenAI pricing: https://developers.openai.com/api/docs/pricing
- Anthropic pricing: https://platform.claude.com/docs/en/about-claude/pricing
- Alibaba Model Studio: https://www.alibabacloud.com/help/en/model-studio/model-pricing and /models
- Z.ai pricing: https://docs.z.ai/guides/overview/pricing ; coding plan: https://docs.z.ai/devpack/overview ; usage policy: https://docs.z.ai/devpack/usage-policy
- MiniMax pricing: https://platform.minimax.io/docs/guides/pricing-paygo ; token plan FAQ: https://platform.minimax.io/docs/token-plan/faq
- Kimi docs: https://platform.kimi.ai/docs/pricing/chat
- xAI models: https://docs.x.ai/docs/models
- Mistral pricing: https://mistral.ai/pricing
- Xiaomi MiMo: https://mimo.mi.com/docs/en-US/price/pay-as-you-go
- BytePlus ModelArk: https://docs.byteplus.com/docs/en/modelark/model-pricing.md (garbled)
- Artificial Analysis: https://artificialanalysis.ai/leaderboards/models

Secondary:
- OpenRouter free-APIs comparison (updated 24 Sep 2026): https://openrouter.ai/blog/tutorials/free-llm-apis-compared/
- OpenRouter limits: https://openrouter.ai/docs/api/reference/limits
- Kimi K3.1 Pro price: https://qcode.cc/en/kimi-k3-1-pro-api-pricing , https://pricepertoken.com/pricing-page/model/moonshotai-kimi-k3.1-pro
- Muse Ember price: https://pricepertoken.com/pricing-page/model/meta-llama-muse-ember
- Coding plan terms (search summaries): https://docs.z.ai/legal-agreement/subscription-terms , https://help.aliyun.com/en/model-studio/coding-plan , https://www.kimi.com/help/kimi-code/membership-guide
- Exchange rate: https://www.wise.com/in/currency-converter/usd-to-inr-rate ; OFX https://www.ofx.com/en-us/exchange-rates/inr/
- India payment notes: https://dev.to/yanlong_wang/cant-register-for-deepseek-api-heres-how-to-get-access-in-2-minutes-3jo4 , https://intl.aliyun.com/help/en/account/user-guide/account-verification-faqs
