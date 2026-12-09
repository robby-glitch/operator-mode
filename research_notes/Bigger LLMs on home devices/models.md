# Newest open-weight LLMs with the best quality per GB for 4–6 GB devices (as of 27 Nov 2026)

How to read this:
- **[V]** = vendor's own number from its model card. **[I-3P]** = a third party's number. **[inf]** = my inference, not measured.
- Sizes are decimal GB read from the Hugging Face file API on 27 Nov 2026 (the exact file at that quant).
- The job: short, faithful, rule-following explanations. So the score that matters is IFEval/IFBench (instruction following), plus grounding/hallucination where published. Maths/coding scores are ignored.
- Baseline to beat: **Qwen3.5-9B, IFEval 91.5 / IFBench 64.5 [V]**, the scores the TwIL-8B card quotes from Qwen's card — [TwIL-8B card](https://huggingface.co/webAI-Official/TwIL-8B).
- **Hard constraint for the PS4:** Garlic LLM's engine runs only the Qwen3.5-9B layout. Anything else needs a new engine (months of work), and the PS4 gives homebrew about 4.5 GB of GPU memory — earlier in-house survey, `tapemap/docs/research/2026-11-22-garlic-fork-model-survey.md` (local file).
- Method: Hugging Face trending and 30-day-likes lists (top 200 text-generation models each), "newest models" lists for 31 labs, about 50 model cards read directly, plus Artificial Analysis pages. Almost all instruction-following numbers are vendor-reported. Independent IF numbers at this size are close to non-existent.

## Ranked shortlist: what could beat Qwen3.5-9B for this job, per device

### Takeaway
Nothing new beats Qwen3.5-9B on the PS4: every better-scoring model has a different architecture, or doesn't fit in 4.5 GB, or both. On the laptop and the phone there are real candidates. Two Granite-4.2-8B-based models (TwIL-8B, Granite 4.2 8B itself) and a 3B KRAFTON model (Raon-1 nano) post clearly higher IFBench at equal or smaller size. A new 27B ternary model (Ternary Bonsai 2.5, 5.99 GB) is the first sub-6 GB file that keeps a 27B model's instruction-following scores.

### Cited Findings
Ranked for *this* job (instruction following and grounding first). Every IF number is [V] unless marked.

| # | Model (lab, date, licence) | Type | File at quant | IFEval / IFBench | Device fit | Source |
|---|---|---|---|---|---|---|
| 1 | **TwIL-8B** (webAI, 14 Oct 2026, licence "other") — fine-tune of Granite 4.2 8B | Dense 8.79B | Q4_K_M-balanced **5.35 GB**; Q8_0 9.35 GB | 91.8 / **74.4** (IFBench was measured on the "verbose" variant) vs Qwen3.5-9B 91.5 / 64.5 | Laptop (partial offload); phone CPU. Not the PS4 | [card](https://huggingface.co/webAI-Official/TwIL-8B) |
| 2 | **Granite 4.2 8B** (IBM, 25 Aug 2026, Apache-2.0) | Dense 8B | GGUF Q4_K_M ≈5.3 GB [inf, same layout as TwIL's 5.35 GB file] | IFBench (prompt) **79.33**; 3B = 74.33; 30B = 77.17 | Laptop, phone | [card](https://huggingface.co/ibm-granite/granite-4.2-8b) |
| 3 | **Raon-1 nano** (KRAFTON, 29 Oct 2026; GGUF 10 Nov; Apache-2.0) | Dense, 1.5B effective (3.1B total with a 1.5B per-layer embedding table, like Gemma E2B) | Q4_K_M **2.08 GB**; Q6_K 2.65 GB; Q8_0 3.39 GB; MTP variants +0.07 GB | IFBench **75.9**; **FACTS Grounding 44.4**, vs Qwen3.5-2B 45.7 / 13.8, Gemma 4 E2B 39.4 / 40.5, MiniCPM5-2B 63.8 / 28.4, LFM3-1.7B 73.7 / 7.6 | Phone (ships a **LiteRT-LM** bundle), laptop GPU fully. PS4: no (other arch) | [card](https://huggingface.co/KRAFTON/Raon-1-nano), [GGUF files](https://huggingface.co/KRAFTON/Raon-1-nano-gguf) |
| 4 | **Ternary Bonsai 2.5 27B** (PrismML, 24 Nov 2026, Apache-2.0) — Qwen3.8-27B at ternary | Dense 27.36B (24.35B language) | PTQ1_0 **5.99 GB** (card says 5.93), PQ2_0 7.25 GB, Q2_0 7.67 GB; +MTP ≈0.24 GB | IFEval **90.8** / IFBench **71.0** vs Qwen3.8-27B FP16 91.3 / 71.0 | Laptop (4 GB VRAM + RAM offload, slow [inf]); phone in theory (12 GB RAM). Needs PrismML's llama.cpp fork | [card](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF) |
| 5 | **Gemma 4 12B** (Google, 2026; older but still leads) | Dense 12B | ≈7 GB at Q4 [inf; file not checked] | **97.2 / 74.0**, Gemma 4 tech report Table 5 as quoted on the TwIL card; the IFEval variant is not stated | Laptop with offload; phone CPU | [TwIL-8B card citing arXiv 2607.02770](https://huggingface.co/webAI-Official/TwIL-8B) |
| 6 | **LFM2.5-24B-A2B** (Liquid AI, 12 Oct 2026, LFM Open licence) | MoE 24.0B total / 2.45B active | QAD-Q2_K_L **9.54 GB**; Q4_0 13.58 GB | **96.75 / 74.69**; AA-Omniscience −24.90 (vs Nemotron-3.5-Lightning −3.58) | Laptop only, at 2-bit with heavy offload (7.3 GB RAM + 4 GB VRAM is tight [inf]). "Always thinks" (cannot be turned off) | [card](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B), [GGUF](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B-GGUF) |
| 7 | **Nemotron-Labs Dory1.0-4B** (NVIDIA, 16 Oct 2026, NVIDIA licence) — looped transformer | Dense 4B | Q5_K_M **3.67 GB** | IFBench row starts **74.29** (Dory), but the row has 7 values for 5 named columns, so the mapping is uncertain | Laptop/phone once llama.cpp merges PR #30306 (until then a custom build) | [card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16), [GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-GGUF) |
| — | Already known, for comparison: Nemotron 3.5 Bolt E4B (NVIDIA, 5 Oct 2026) | Gemma 4 E4B retrain | 4GB-file repo | IFBench 63.8 vs 42.8 for plain E4B; IHEval-conflict 84.8 vs 67.0 | Laptop / phone | earlier note `tapemap/docs/research/2026-11-21-small-models-research.md` |

- Mellum2.1-12B-A2.5B-Instruct (JetBrains, 13 Nov 2026, Apache-2.0; MoE 12B/2.5B active): IFEval 87.2 Instruct / 90.6 Thinking. On JetBrains' own table that is level with Qwen3.5-9B (87.1 non-thinking / 92.2 thinking) and below Gemma 4 E4B (89.1 / 90.8). Smallest file MXFP4_MOE **7.03 GB**. Built for coding — [card](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Instruct), [GGUF](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Instruct-GGUF).

### Inferences
- **PS4:** keep Qwen3.5-9B. The only drop-ins are same-shape Qwen3.5-9B variants. The one new candidate is Ternary Bonsai 2 9B (2.00 GB; listed in the ternary section). It is smaller and probably weaker, and Garlic would need new ternary kernels. No same-shape model with a better IF score was found.
- **Laptop (4 GB GTX 1650 + 7.3 GB RAM):** test order: Granite 4.2 8B or TwIL-8B (~5.3 GB Q4_K_M, partial offload), then Raon-1 nano (fits fully on the GPU at 2.08 GB). Ternary Bonsai 2.5 27B at 5.99 GB is the "biggest brain" option, but it needs the PrismML fork and will be slow with offload.
- **Phone (Fold 4, 12 GB RAM):** Raon-1 nano is the one new model with a LiteRT-LM bundle, so it is the natural rival to Gemma 4 E4B. Granite 4.2 3B (IFBench 74.33) remains the other.
- On IFBench, the 8B Granite line beats Qwen3.5-9B by 10–15 points [V]. IFEval is saturated (91–97 everywhere) and no longer separates these models.

### Gaps
- No independent IFEval/IFBench numbers for TwIL-8B, Granite 4.2 8B, Raon-1 nano, Dory or Bonsai 2.5. Artificial Analysis pages list none of them with IF scores — [AA small](https://artificialanalysis.ai/models/open-source/small), [AA tiny](https://artificialanalysis.ai/models/open-source/tiny).
- Gemma 4 12B and Granite 4.2 8B GGUF sizes were not fetched; both are estimates.
- Raon-1 nano "is designed for thinking mode; disabling it is not recommended" ([card](https://huggingface.co/KRAFTON/Raon-1-nano)). Its LiteRT-LM bundle answers without thinking. Quality with thinking off is not published.

## New small dense models (2–12B), Sep–Nov 2026

### Takeaway
The big Western labs shipped almost no new small text models in Aug–Nov 2026. The new small dense models come from KRAFTON, NVIDIA research, IFM, Microsoft (Aion), webAI and a few tiny labs. Only Raon-1 nano and the Granite-8B line clearly beat Qwen3.5-9B on IFBench.

### Cited Findings
- Lab check on Hugging Face (repos created since 1 Aug 2026, read from the API on 27 Nov):
  - **Google:** no new Gemma text model (only EmbeddingGemma-2, TimesFM-3.0 and others).
  - **Mistral:** only Mistral-Large-4 (1T) and the Timestral time-series models.
  - **Qwen:** no new small text model; Qwen3.8 is 27B, 2.4T-A95B and Flash-Next only (plus Qwen-Drive-1.0-4B, a driving model).
  - **meta-llama, LGAI-EXAONE, tiiuae (Falcon), HuggingFaceTB (SmolLM):** nothing new.
  - **allenai:** no new OLMo chat model.
  - **IBM:** Granite 4.2 (3B/8B/30B, 25 Aug) and granite-switch-4.1-8b (14 Oct).
  — [HF API e.g. Qwen](https://huggingface.co/api/models?author=Qwen&sort=createdAt&direction=-1&limit=12)
- The earlier survey's "Qwen has released no newer 9B" still holds (no Qwen 3.6/3.8/4 small sizes) — [Qwen org](https://huggingface.co/Qwen).
- **Raon-1 nano** (KRAFTON): IFBench 75.9, FACTS Grounding 44.4 [V]. Apache-2.0. Thinking on by default — [card](https://huggingface.co/KRAFTON/Raon-1-nano).
- **Granite 4.2 8B**: IFBench 79.33 [V], Apache-2.0, released 25 Aug 2026 — [card](https://huggingface.co/ibm-granite/granite-4.2-8b).
- **TwIL-8B** (Granite 4.2 8B fine-tune): IFEval 91.8, IFBench 74.4 [V]. Two variants: "balanced" (default) and "verbose" — [card](https://huggingface.co/webAI-Official/TwIL-8B).
- **K2-Horizon-7B / 3.7B** (IFM, ~1 Sep 2026, Apache-2.0): IFEval (loose) 86.9 / 83.6, IFBench (loose) 50.7 / 47.7 after the release stage [V]. Below Qwen3.5-9B on IF. It leads AA's "tiny" Progress Index (3.7B: 242) — [card](https://huggingface.co/IFM/K2-Horizon-7B), [AA tiny](https://artificialanalysis.ai/models/open-source/tiny).
- **Microsoft Aion-1.0-Instruct-2.3B** (18 Nov 2026, MIT): IFEval 83.90, IFBench 32.00 [V] — [card](https://huggingface.co/microsoft/Aion-1.0-Instruct-2.3B).
- **Microsoft FrogNano-4B-2609** (22 Sep 2026): RL coding agent built on Qwen3.5-4B; not relevant — [card](https://huggingface.co/microsoft/FrogNano-4B-2609).
- **Nanbeige4.2-3B** (Jul 2026, Apache-2.0; looped transformer, 4B total / 3B non-embedding): claims to beat Qwen3.5-9B on agent/code/reasoning. I found no IF rows — [card](https://huggingface.co/Nanbeige/Nanbeige4.2-3B).
- **Voltron-1.1 mini** (LFM3-1.7B fine-tune, 23 Nov): reports IFEval strict 81.70 with thinking on, and a baseline row of 72.46 strict. If that baseline is LFM3-1.7B, it is far below Liquid's own 96.66; the column mapping is not certain — [card](https://huggingface.co/Akahsizrr/voltron-1.1-mini).
- Other new small models seen but off-target:
  - Lumi-4B (Portuguese; Nemotron-3-Nano-4B base; licence TODO).
  - Spark-X2.6-4B (XHToken, agent/coding).
  - NVIDIA Nemotron-Labs-Sigma-distill-8B: a continuous-diffusion LM, research.
  - Tencent WePocketModel1.0-4B: multimodal, needs ~16 GB GPU.
  - Ornith-1.5-9B (MIT; ~9B dense; I found no IF rows).
  - SenseNova-Loop-9B-Preview: new architecture, runtime support "in progress".
  — [Lumi](https://huggingface.co/ceia-research/lumi-4b), [Sigma](https://huggingface.co/nvidia/Nemotron-Labs-Sigma-distill-8B-nfe8), [WePocket](https://huggingface.co/tencent/WePocketModel1.0-4B), [Ornith](https://huggingface.co/ornith-ai/Ornith-1.5-9B), [SenseNova GGUF](https://huggingface.co/AtomicChat/SenseNova-Loop-9B-Preview-GGUF)

### Inferences
- In this window, "beats Qwen3.5-9B at following instructions" means either the Granite 4.2 family (8B dense) or Raon-1 nano. Neither runs on Garlic.
- LFM3-1.7B's vendor IFEval (96.66, earlier note) may not reproduce: the Voltron card hints at ~72 strict. It needs our own bench before trusting it.

### Gaps
- No IF numbers found for Nanbeige4.2-3B, Ornith-1.5-9B, Spark-X2.6-4B or SenseNova-Loop-9B (they may sit in benchmark images).
- Hunyuan WeMM-Ecom 0.8B–9B (23–25 Nov) are e-commerce models; not checked further — [llm-releases](https://www.llm-releases.com/open-weight-models).
- AA also lists "G9v3-3B" (AI9Stars) and Meta's "Muse Glimmer" (30B). I did not confirm whether either has open weights — [AA small](https://artificialanalysis.ai/models/open-source/small).

## Sparse MoE with ≤3–4B active that fits ~4–8 GB at 2–4 bits

### Takeaway
New MoEs abound, but almost all are 24–75B total, which puts even 2-bit files at 9–17 GB. The ones that fit 4–8 GB (Olala 7A1B, LFM2.5-8B-A1B, Ling-3.0-tiny, Mellum 12B-A2.5B) score at or below Qwen3.5-9B on instruction following. The sub-9 GB Inkling 2 Mini builds are the exception, but they have no IF data and need special runtimes.

### Cited Findings
- **Olala-v1.0-mini-7A1B** (OVHcloud, released 19 Nov 2026, Apache-2.0): about 1B active; only 7 of 36 layers keep a KV cache. IFBench **57.7** [V]. Smallest GGUF Q5_K_M **5.99 GB**. The card warns the ~1B-active model "stores less factual knowledge" and was trained to read data through tools — [card](https://huggingface.co/OVHaiLLM/Olala-v1.0-mini-7A1B), [GGUF](https://huggingface.co/OVHaiLLM/Olala-v1.0-mini-7A1B-GGUF).
- **LFM2.5-8B-A1B** (Liquid, May 2026): Q4_0 **4.84 GB**, Q4_K_M 5.16 GB — [GGUF](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B-GGUF). AA's mobile article lists it among models unbeaten on both quality and speed on an iPhone 17 Pro (no IF figure retrieved) — [AA mobile](https://artificialanalysis.ai/articles/mobile-phone-intelligence-inference).
- **Ling-3.0-tiny** (inclusionAI, 10 Aug 2026, MIT): 7.9B total / 1.3B active, hybrid linear attention. Thinking on by default, switchable with `enable_thinking=false` — [card](https://huggingface.co/inclusionAI/Ling-3.0-tiny).
- **Mellum2.1-12B-A2.5B**: IFEval 87.2 Instruct [V]; MXFP4_MOE 7.03 GB (details in the shortlist) — [card](https://huggingface.co/JetBrains/Mellum2.1-12B-A2.5B-Instruct).
- **LFM2.5-24B-A2B**: IFEval 96.75 / IFBench 74.69 [V]; QAD-Q2_K_L 9.54 GB; always thinks — [card](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B).
- **Inkling 2 Mini** (Thinking Machines, ~20 Nov 2026, Apache-2.0; 26.4B looped MoE):
  - GSQ-RCO GGUF IQ2_S = **8.98 GB** total (8.05 GB on GPU plus a 0.93 GB BF16 embedding kept in system RAM). IQ3_S 11.43 GB keeps 99.2% of the base's task average on AIME25/GPQA/LCB [V-quantizer] — [ISTA card](https://huggingface.co/ISTA-DASLab/Inkling-2-Mini-GSQ-RCO-GGUF).
  - LookAtMyQuant build: **5.38 GB** text weights (1.65 bits/param), checked only on GSM8K and HumanEval; packed format for its own runtime — [card](https://huggingface.co/shinmegamiboson/Inkling-2-Mini-LookAtMyQuant-5.4GB).
  - Active parameters conflict: the LookAtMyQuant card and AA say 5.4B active; the earlier in-house note said 3.4B active / "5.4B effective".
- Too big for 4–11 GB, all [V]:
  - **Raon-1 mini** (KRAFTON, 24 Nov, 28.8B / 4.3B active): smallest GGUF IQ4_XS 16.21 GB — [GGUF](https://huggingface.co/KRAFTON/Raon-1-mini-gguf).
  - **Kolibri-1.1** (Aleph Alpha, 20 Nov, Apache-2.0, 75B / 3.44B active): IFBench (loose) 82.7, AA-Omniscience hallucination rate 38.9; smallest GGUF IQ1_M-GSQ-RCO 16.58 GB — [card](https://huggingface.co/Aleph-Alpha/Kolibri-1.1), [GGUF](https://huggingface.co/Aleph-Alpha/Kolibri-1.1-GGUF).
  - **GigaChat4-37B-A4B** (ai-sage, 20 Nov; non-commercial licence for individuals): IFBench (loose) 75.0; Q4_K_M 23.25 GB — [card](https://huggingface.co/ai-sage/GigaChat4-37B-A4B).
  - **Maxwell-V1-Flash** (35B / 3B, Apache-2.0): IFEval 93.0, IFBench 64.8 — [card](https://huggingface.co/maxwell-model/Maxwell-V1-Flash).
  - **Flint** (Recursive, 39.8B / ~2.5B, coding) — [card](https://huggingface.co/RecursiveSI/flint).
  - **Sage-A1.5** (InternScience, ~35B class): IFBench 81.6 — [card](https://huggingface.co/InternScience/Sage-A1.5).

### Inferences
- For a 4–8 GB budget, small-active MoEs don't buy instruction following over a dense 8–9B at 4 bits. The ones that fit are 1–2.5B active and score lower on IF [V]. The best MoE IF scores (Kolibri, Sage, LFM2.5-24B) need 9.5–17 GB.
- The Inkling 2 Mini LookAtMyQuant 5.38 GB build is the only 26B-class MoE under 6 GB. It is untested on instruction following and needs its own runtime, so it is a curiosity, not a candidate.

### Gaps
- No IFEval/IFBench found for Ling-3.0-tiny, LFM2.5-8B-A1B or Inkling 2 Mini at low bits.
- How Olala's IFBench table columns map to its rival models is ambiguous in the scraped card (only the Olala value 57.7 is certain).

## Ternary / 1.58-bit / 1-bit models

### Takeaway
PrismML's Ternary Bonsai 2.5 27B (24 Nov) is the standout. At 1.76 bits per weight (5.99 GB file) its vendor scores are IFEval 90.8 / IFBench 71.0, about equal to its FP16 parent (Qwen3.8-27B) and to the 3-bit GSQ-RCO quant at 10.1 GB. That contrasts sharply with the 1-bit Bonsai-27B rejected earlier (IFEval 79). Ternary Bonsai 2 also comes at 9B (2.0 GB) and 4B (0.95 GB) on the exact Qwen3.5-9B/4B architectures, but with no IF scores published.

### Cited Findings
- **Ternary Bonsai 2.5 27B** [V]:
  - Ternary g128 weights in a blockwise Hadamard basis, 1.76 bpw.
  - Files: PTQ1_0 5.99 GB, PQ2_0 7.25 GB, Q2_0 7.67 GB, MTP variant 6.23 GB; needs PrismML's llama.cpp fork (upstream review pending).
  - A community report: about 7.8 GB total GPU use on an RTX 3080 with `-np 1`.
  — [card](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF)
- Same card's comparison table [V]:

| Build | Size | IFEval | IFBench |
|---|---|---|---|
| Qwen3.8-27B FP16 | 53.8 GB | 91.3 | 71.0 |
| GSQ-RCO IQ3_XXS | 10.1 GB | 92.6 | 71.3 |
| GSQ-RCO IQ2_S | 9.3 GB | 91.1 | 71.7 |
| GSQ-RCO IQ2_XS | 8.4 GB | 90.2 | 68.3 |
| Unsloth UD-IQ2_XS | 7.6 GB | 91.1 | 65.3 |
| Ternary Bonsai 2 27B (16 Sep) | 5.93 GB | 91.1 | 74.0 |
| **Ternary Bonsai 2.5 27B** | 5.93 GB | **90.8** | **71.0** |

  — [card](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF)
- **Ternary Bonsai 2 9B** (23 Sep 2026, Apache-2.0): "Derived from Qwen3.5-9B (architecture unchanged)". PTQ1_0 **2.00 GB**, PQ2_0 2.42 GB, MTP pack 2.68 GB — [card](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf). **Ternary Bonsai 2 4B**: PTQ1_0 0.95 GB — [card](https://huggingface.co/prism-ml/Ternary-Bonsai-2-4B-gguf).
- The earlier 1-bit **Bonsai-27B** (Qwen3.6-27B at 1.125 bpw, 3.54 GiB): IFEval 79.11 / IFBench 52.36 [V] — in-house survey `tapemap/docs/research/2026-11-22-garlic-fork-model-survey.md`.
- **LittleBit Qwen3-8B at 0.55 bpw** (12 Oct 2026, CC-BY-NC-4.0) exists; I found no IF data — [card](https://huggingface.co/LittleBitLLM/littlebit-qwen3-8b-0.55bpw).

### Inferences
- 1-bit cost about 10 IFEval points; ternary at about 1.76 bpw costs about 0.5 [V]. So "ternary yes, binary no" is the current rule of thumb for instruction following.
- Ternary Bonsai 2.5 27B (5.99 GB) is too big for the PS4's 4.5 GB. Ternary Bonsai 2 9B (2.0 GB) is the only ternary that fits Garlic's architecture, but Garlic would need ternary kernels, and its IF retention vs the 4.1-bit 9B is unpublished.
- On the laptop, Bonsai 2.5 27B is the strongest instruction follower that fits under ~6 GB, if the PrismML fork builds for CUDA on a GTX 1650 [inf; untested].

### Gaps
- No IFEval/IFBench published for Ternary Bonsai 2 9B or 4B.
- No independent IF check of Bonsai 2.5.
- Maple Preview 20B (ternary MoE) was not re-checked (already ruled out as maths-tuned).
- I found no BitNet b1.58 successor from Microsoft in this window.

## Quantization advances (bigger model at equal quality)

### Takeaway
Two developments matter. ISTA's **GSQ-RCO** writes non-uniform standard GGUF files that keep ~99% of a model at 3–3.5 bpw. PrismML's ternary format holds IF at ~1.76 bpw. Both show instruction following is the first skill to slip under compression, so IFBench retention, not KL or maths, is the number to check.

### Cited Findings
- **GSQ** (Gumbel-Softmax scalar quantization) + **RCO** (per-tensor type assignment under a size budget). The output is standard GGUF that plain llama.cpp/Ollama/LM Studio can load. Paper arXiv 2604.18556; code IST-DASLab/GSQ and IST-DASLab/RCO — [arXiv](https://arxiv.org/html/2604.18556v1), [collection](https://huggingface.co/collections/ISTA-DASLab/gsq).
- Releases include Qwen3.8-27B (IQ2_S 2.75 bits 9.3 GB; IQ3_S 3.50 bits recommended), Qwen3-8B, Qwen3.5-4B, Inkling 2 Mini and Kolibri-1.1 — [Qwen3.8-27B GSQ-RCO](https://huggingface.co/ISTA-DASLab/Qwen3.8-27B-GSQ-RCO-GGUF), [Kolibri GGUF](https://huggingface.co/Aleph-Alpha/Kolibri-1.1-GGUF).
- **Instruction following degrades first** [I-3P quantizer data]: webAI's Air-26B-A4B (Gemma 4 26B-A4B at 4.27 bpw, 13.47 GB) keeps IFEval at 0.993× but IFBench at only 0.945× of BF16. "Instruction following is the main shortfall" — [card](https://huggingface.co/webAI-Official/Air-26B-A4B-gguf).
- In the Bonsai table, Unsloth's UD-IQ2_XS (7.6 GB) drops IFBench to 65.3, against 71.0–71.7 for GSQ-RCO and ternary builds of similar or smaller size [V-PrismML] — [card](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF).
- **QAT/QAD releases:** Liquid ships QAD (quantization-aware distillation) GGUFs (LFM2.5-24B-A2B QAD-Q2_K_L 9.54 GB) — [GGUF](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B-GGUF). NVIDIA ships Qwen3.8-27B-NVFP4-QAD (IFBench 79.25 for the BF16 baseline per the search snippet; NVFP4 needs Blackwell GPUs) — [card](https://huggingface.co/nvidia/Qwen3.8-27B-NVFP4-QAD).
- **Speed, not size:** MTP heads (Raon-1 nano +0.07 GB, Bonsai +0.24 GB) and DFlash/DSpark drafters are shipped alongside many new GGUFs. They speed decoding but cost memory — [Raon GGUF](https://huggingface.co/KRAFTON/Raon-1-nano-gguf), [Bonsai 2 9B](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf).

### Inferences
- For the laptop, a GSQ-RCO GGUF of a 4B–8B model is the low-risk way to buy back quality at the same size, because it runs in stock llama.cpp.
- For the PS4, none of this changes the ceiling: Garlic does its own row-wise q4/q3 packing, and 4.5 GB is the hard limit.

### Gaps
- No GSQ-RCO build of Granite 4.2 8B, TwIL-8B or Raon-1 nano was found.
- No published quality-vs-bits curve for IFBench below 4 bits on 8–9B dense models.
- EXL3/QTIP: I found no new release notes in this window.

## Task-tuned / grounded small models (hallucination-resistant)

### Takeaway
No new small model built specifically for grounded summarisation appeared in Aug–Nov 2026. The best grounding signals at small size are Raon-1 nano's FACTS Grounding 44.4 (top of its 2B-class table) and the earlier Nemotron 3.5 Bolt E4B (IHEval-conflict, RAG training). A small non-generative checker stays the cheaper guard.

### Cited Findings
- Raon-1 nano FACTS Grounding [V]: 44.4, vs Gemma 4 E2B 40.5, MiniCPM5-2B 28.4, Qwen3.5-2B 13.8, LFM3-1.7B 7.6 — [card](https://huggingface.co/KRAFTON/Raon-1-nano).
- Kolibri-1.1 AA-Omniscience hallucination rate 38.9 (lower is better; it ranges 30.0–94.9 across rivals in its table) [V-run of an AA metric], but 75B total — [card](https://huggingface.co/Aleph-Alpha/Kolibri-1.1).
- LFM2.5-24B-A2B AA-Omniscience index −24.90 vs Nemotron-3.5-Lightning −3.58 and Gemma-4-26B-A4B −59.39 [V] — [card](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B).
- Olala's card frames the model as reading data supplied through tools rather than answering from memory. That fits a "data in the prompt" job, but its IFBench is only 57.7 — [card](https://huggingface.co/OVHaiLLM/Olala-v1.0-mini-7A1B).

### Inferences
- For "explain this structured data, don't invent facts", FACTS Grounding is the closest published proxy. Raon-1 nano is the only new small model that reports it and leads on it.
- The earlier recommendation (a small NLI/HHEM checker after the model) is still the most reliable hallucination guard. Nothing new replaces it.

### Gaps
- No small-model FACTS Grounding or RAGTruth numbers for Granite 4.2 8B, TwIL-8B or Qwen3.5-9B were found, so the grounding comparison against the baseline is missing.
- No dedicated grounded-summarisation fine-tune ≤9B from Aug–Nov 2026 was found.
