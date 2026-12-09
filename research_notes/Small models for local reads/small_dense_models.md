# Small dense open-weight LLMs (0.5B–5B, plus ~8B that fit) for a faithful 1–3 line market-read voice, as of 1 Dec 2026

Scope note: the job is to rewrite a code-built read into 1–3 plain lines, keep every number, obey forced opening words, with thinking mostly off. Ranked by instruction following (IFEval/IFBench), then faithfulness/hallucination, brevity, tool calling. Hardware: laptop GTX 1650 4 GB VRAM, ~2–3 GB free RAM, llama.cpp; phone Galaxy Z Fold 4 (SD 8+ Gen 1), PrivateLM on LiteRT-LM 0.12 GPU, or llama.cpp CPU.

Method: HF API listings for each vendor org (sorted by date), raw model cards, llama.cpp PR search via `gh`, LiteRT-LM releases via `gh`, litert-community model cards, Artificial Analysis (AA) page data. No weights downloaded.

**Caveat for every number below:** nearly every IFBench/IFEval figure is a **vendor** number from that vendor's own harness, usually with **thinking on** (the vendor default). The same model scores very differently across vendors' tables, e.g. Qwen3.5-4B IFBench is 59.2 (Qwen), 58.91 (NVIDIA) and 38.16 (Liquid). Compare numbers only within one vendor's table. Very few independent numbers exist for the Oct–Nov 2026 models.

## 1. Which new candidates exist per family (latest small versions as of Dec 2026)?

### Takeaway
The new small models since our last tests that are worth a look are **LiquidAI LFM3-1.7B** (Oct 2026), **IBM Granite 4.2 3B** (Aug 2026), **OpenBMB MiniCPM5-2B** (Sep 2026) and **Microsoft Aion-1.0-Instruct-2.3B** (Nov 2026), alongside Dory 1.0 4B and Bolt E4B. Several families have no new small text model: Qwen 3.6/3.8 (only 27B and larger), Gemma (nothing after Gemma 4), Phi (nothing after Phi-4-mini), Llama, SmolLM (nothing after SmolLM3), EXAONE, Hunyuan, GLM, DeepSeek, Apriel and OLMo.

### Cited Findings
**Qwen**
- Qwen3.5 small sizes (0.8B/2B/4B/9B, Feb 2026) are still Qwen's newest small text models. The Qwen org's Qwen3.6 releases (Apr 2026) are 27B and 35B-A3B; Qwen3.8 (Aug 2026) is 27B, Flash-Next and 2.4T-A95B. No Qwen3.6 or Qwen3.8 model under 9B appears in the org listing. — [HF Qwen org listing](https://huggingface.co/Qwen)
- Qwen3.5-4B (vendor, thinking): IFEval 89.8, IFBench 59.2, BFCL-V4 50.3, TAU2 79.9. Qwen3.5-9B: IFEval 91.5, IFBench 64.5, BFCL-V4 66.1. Thinking is the default; it can be switched off with `enable_thinking: False`. Apache-2.0. — [Qwen/Qwen3.5-4B card](https://huggingface.co/Qwen/Qwen3.5-4B)
- Qwen3.5-2B is non-thinking by default. Thinking / non-thinking scores: IFEval 87.4 / 83.4, IFBench 50.4 (thinking). The card warns it is "more prone to entering thinking loops". — [Qwen/Qwen3.5-2B card](https://huggingface.co/Qwen/Qwen3.5-2B)
- Qwen3-4B-Instruct-2507 (vendor): IFEval 83.4, BFCL-v3 61.9. Non-thinking only. — [Qwen3-4B-Instruct-2507 card](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)

**Gemma**
- Gemma 4 E2B/E4B (2026) are still the newest small Gemmas. Later Google LLM releases are Gemma 4 12B (May 2026), QAT variants (Jun 2026) and diffusiongemma-26B-A4B (Jun 2026). No Gemma 5 and no newer small T5Gemma exist; T5Gemma 2 (270M/1B/4B) dates from Oct 2025. — [HF google org listing](https://huggingface.co/google); [t5gemma-2 search](https://huggingface.co/models?search=t5gemma)
- The Gemma 4 E4B card does not list IFEval or IFBench in its main table. It lists Tau2 at 42.2%. — [google/gemma-4-E4B-it](https://huggingface.co/google/gemma-4-E4B-it)
- Other vendors' tables put Gemma 4 E4B's IFBench at 42.84 (NVIDIA) and 44.56 (Liquid), with IFEval 90.02 (Liquid). — [Bolt card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB); [LFM3 card](https://huggingface.co/LiquidAI/LFM3-1.7B)
- Official Q4_0 QAT GGUF of E4B is 5.15 GB. — [gemma-4-E4B-it-qat-q4_0-gguf](https://huggingface.co/google/gemma-4-E4B-it-qat-q4_0-gguf)

**Phi / Microsoft**
- There is no Phi-5. Phi-4-mini-instruct (Feb 2025) is still the newest small Phi. AA's embedded data shows "Phi-4 Mini Instruct" at IFBench 21.1 (independent; parsed by me from page JSON, see Gaps). — [HF search Phi-4-mini](https://huggingface.co/models?search=Phi-4-mini); [AA](https://artificialanalysis.ai/models/lfm3-1-7b)
- **Microsoft Aion-1.0-Instruct-2.3B** (18 Nov 2026, MIT) is described as the base SLM for Windows on-device. Vendor scores: IFEval 83.90 (mean of strict prompt and instruction), **IFBench 32.00** (prompt-level loose), Multi-IF 64.70, MMLU 55.15. Community GGUF Q4_K_M is 1.57 GB. — [microsoft/Aion-1.0-Instruct-2.3B](https://huggingface.co/microsoft/Aion-1.0-Instruct-2.3B); [Xylolabs GGUF](https://huggingface.co/Xylolabs/Aion-1.0-Instruct-2.3B-GGUF)
- Microsoft FrogNano-4B-2609 (Sep 2026, Apache-2.0) is a Qwen3.5-architecture research model for repository-level coding agents. It is not relevant here. — [microsoft/FrogNano-4B-2609](https://huggingface.co/microsoft/FrogNano-4B-2609)

**IBM Granite**
- **Granite 4.2** comes in 3B, 8B and 30B dense (8B card release date 25 Aug 2026; repos created 7–12 Aug), Apache-2.0. It has three modes: thinking (default), non-thinking (`enable_thinking=False`) and low-effort. — [granite-4.2-8b card](https://huggingface.co/ibm-granite/granite-4.2-8b)
- Granite 4.2 vendor table, 3B / 8B: **IFBench (prompt) 74.33 / 79.33**, BFCL v4 52.41 / 52.39, τ³-bench 50.99 / 66.34, Arena-Hard-V2 34.96 / 65.19. The card does not say whether these were run with thinking on. — [granite-4.2-3b card](https://huggingface.co/ibm-granite/granite-4.2-3b)
- Official GGUF sizes: 3B Q4_K_M 2.24 GB (Q4_0 2.13 GB); 8B Q4_K_M 5.35 GB. — [granite-4.2-3b-GGUF](https://huggingface.co/ibm-granite/granite-4.2-3b-GGUF); [granite-4.2-8b-GGUF](https://huggingface.co/ibm-granite/granite-4.2-8b-GGUF)
- Granite 4.1 3B-Instruct: IFEval Avg 82.30, BFCL v3 60.80. The "3B-LLMON preview" (12 Nov 2026) scores 81.02 and 60.71. — [granite-4.1-3b-llmon-preview](https://huggingface.co/ibm-granite/granite-4.1-3b-llmon-preview)
- AA data (independent) for older Granite 4.0: Micro IFBench 24.8, H 1B 26.2. — [AA](https://artificialanalysis.ai/models/lfm3-1-7b)

**Liquid AI**
- **LFM3-1.7B** (repo 23 Oct 2026). 1.73B params, a hybrid of 13 short-conv, 5 sliding-window-attention and 6 global-attention layers, 256K context. Licence is "LFM Open License v1.0" (not Apache). — [LiquidAI/LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B)
- LFM3 vendor table (vLLM BF16, temp 0.6, reasoning on by default), LFM3-1.7B / MiniCPM5-2B / Gemma 4 E4B / Qwen3.5-4B / Qwen3.5-9B:
  - IFEval: **96.66** / 87.83 / 90.02 / 92.52 / 92.08
  - IFBench: **73.03** / 62.08 / 44.56 / 38.16 / 48.84
  - Multi-IF: 89.10 / 73.19 / 81.03 / 80.32 / 84.44
  - BFCL V4: 71.39 / 62.65 / 48.25 / 55.12 / 62.83
  - **AA-Omniscience non-hallucination (public): 92.93** / 84.44 / 72.09 / 13.64 / 52.59 (LFM3's Omniscience accuracy is only 7.07, so it mostly abstains rather than guessing)
  - Source: [LFM3-1.7B card](https://huggingface.co/LiquidAI/LFM3-1.7B)
- The LFM3 card says `enable_thinking=False` "can be inconsistent". Recommended general sampling is temperature 0.1, top_k 50, repetition_penalty 1.1. — [LFM3-1.7B card](https://huggingface.co/LiquidAI/LFM3-1.7B)
- Official GGUF: Q4_K_M 1.10 GB; QAD-Q4_0 1.05 GB. — [LFM3-1.7B-GGUF](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF)
- LFM2.5-1.2B-Instruct gets IFBench 43.8 in AA data (independent). The vendor reports llama.cpp Q4_0 on Snapdragon 8 Gen 4 (S25 Ultra) CPU at 335 tok/s prefill and 70 tok/s decode, using 719 MB. — [AA](https://artificialanalysis.ai/models/lfm3-1-7b); [LFM2.5-1.2B-Instruct card](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct)
- Liquid "d1-2B" (Oct 2026) reads answers from a single forward pass, runs only in Transformers with its own code, and is a decision model, not a chat generator. — [LiquidAI/d1-2B](https://huggingface.co/LiquidAI/d1-2B)

**OpenBMB MiniCPM**
- **MiniCPM5-2B** (Sep 2026, Apache-2.0). 2.52B params, standard `LlamaForCausalLM`, hybrid thinking via `enable_thinking`, native tool calling. — [openbmb/MiniCPM5-2B](https://huggingface.co/openbmb/MiniCPM5-2B)
- MiniCPM5 vendor table, MiniCPM5-2B vs Qwen3.5-4B / granite-4.2-3B / Gemma-4-E4B:
  - IFBench: 66.3 vs 59.0 / **73.0** / 28.3
  - IFEval: 86.7 vs 90.2 / 93.7 / 44.4
  - BFCL v4: 66.6 vs 56.8 / 52.2 / 47.0
  - This table also shows Granite 4.2 3B ahead of MiniCPM5 on instruction following.
  - Source: [MiniCPM5-2B card](https://huggingface.co/openbmb/MiniCPM5-2B)
- Official GGUF Q4_K_M is 1.56 GB. The card recommends `min_p=0.0` in llama.cpp to avoid repetition loops. — [MiniCPM5-2B-GGUF](https://huggingface.co/openbmb/MiniCPM5-2B-GGUF); [card](https://huggingface.co/openbmb/MiniCPM5-2B)
- AA data shows MiniCPM5-1B at IFBench 35.2 (independent). — [AA](https://artificialanalysis.ai/models/lfm3-1-7b)

**NVIDIA Nemotron**
- **Dory 1.0 4B** (16 Oct 2026, OpenMDW-1.1 licence). NVIDIA table, IFBench at 1 / 2 / 4 loops: 74.29 / 77.94 / 79. Qwen3.5-4B is 53.83 and Qwen3.5-9B is 59 in the same table. The numbers are "internal estimates" under the NeMo harness. Reasoning is always on in vLLM. The only GGUF is Q5_K_M at 3.67 GB. — [Dory1.0-4B-BF16 card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16); [Dory GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-GGUF)
- llama.cpp support for Dory: PR #30306 (opened 10 Oct) is **still open** (last updated 23 Nov). A **Dory 1.5 4B** support PR (#32766, opened 21 Nov) is a draft waiting on #32765. No Dory 1.5 weights are on HF under nvidia as of 1 Dec. — [PR 30306](https://github.com/ggml-org/llama.cpp/pull/30306); [PR 32766](https://github.com/ggml-org/llama.cpp/pull/32766)
- **Bolt E4B 4GB** (23 Oct 2026, OpenMDW; post-trained from Gemma 4 E4B; 8B total, 4B effective). NVIDIA table, Bolt BF16 vs Gemma 4 E4B vs Qwen3.5 4B:
  - IFBench: 63.79 vs 42.84 vs 58.91
  - InverseIFEval: 46.84 vs 42.00 vs 30.98
  - **IHEval: 84.79** vs 67.04 vs 60.57
  - **Brevity Benchmark: 82.52** vs 79.99 vs 75.35
  - BFCL-v3: 68.51 vs 66.39 vs 70.95
  - RelyToolBench: 63.16 vs 61.60 vs 43.35
  - Source: [Bolt-E4B-4GB card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB)
- Nemotron-Labs-Sigma-distill 3B/8B (Nov 2026) are continuous-diffusion LMs, a research artifact. The card says the sampler is "numerically degraded on CPU". Not usable here. — [Sigma-distill-3B-nfe8](https://huggingface.co/nvidia/Nemotron-Labs-Sigma-distill-3B-nfe8)
- AA data shows "NVIDIA Nemotron 3 Nano 4B" at IFBench 58.2 (independent). — [AA](https://artificialanalysis.ai/models/lfm3-1-7b)

**Mistral**
- Ministral 3 3B-Instruct-2512 (Nov 2025, Apache-2.0) is still Mistral's smallest chat model. Mistral's 2026 releases are large models or specialised small ones (Shieldstral 3B safety, Voxtral, Timestral). AA data shows Ministral 3 3B at IFBench 26.8. — [HF mistralai listing](https://huggingface.co/mistralai); [AA](https://artificialanalysis.ai/models/lfm3-1-7b)

**Families with no new small text model by 1 Dec 2026**
- SmolLM: SmolLM3-3B (Jul 2025) is still the latest. Vendor IFEval is 76.7 (no-think). — [SmolLM3-3B](https://huggingface.co/HuggingFaceTB/SmolLM3-3B)
- Llama: Llama 3.2 1B/3B (2024) are still the latest small models. — [meta-llama listing](https://huggingface.co/meta-llama)
- EXAONE: 4.0-1.2B (Jul 2025) is the latest small one; 4.5 is 33B only. AA IFBench for 4.0 1.2B is 23.0. — [LGAI-EXAONE](https://huggingface.co/LGAI-EXAONE); [AA](https://artificialanalysis.ai/models/lfm3-1-7b)
- Tencent: 2026 work is Hy4 (770B MoE), WeMM-Ecom/Video (domain VLMs) and WePocketModel (a task-slot model). There is no new general small Hunyuan chat model. — [tencent listing](https://huggingface.co/tencent)
- Zhipu GLM: 5.x is large/Flash only. — [zai-org](https://huggingface.co/zai-org)
- DeepSeek: there is no small R1/V4 distill after R1-0528-Qwen3-8B (May 2025). — [deepseek-ai](https://huggingface.co/deepseek-ai)
- ServiceNow Apriel: Apriel-5B (Apr 2025) is the only small one; the rest are 15B+. — [ServiceNow-AI](https://huggingface.co/ServiceNow-AI)
- AllenAI: OLMo 3 starts at 7B. "olmicro" 275M–2.7B (15 Nov 2026) are **base only**. tmax-2b/4b are terminal-agent RL models. — [allenai](https://huggingface.co/allenai)
- Falcon: H1-Tiny (≤0.6B) and H1R-7B; there is no Falcon-H2 or H1.5. — [tiiuae](https://huggingface.co/tiiuae)

### Inferences
- On vendor IFBench at this size, **three models sit in the low-to-mid 70s: Granite 4.2 3B (74.3 IBM / 73.0 OpenBMB), LFM3-1.7B (73.0 Liquid) and Dory 4B (74.3–77.9 NVIDIA)**. MiniCPM5-2B (66) and Bolt E4B (64) are next. Gemma 4 E4B scores 28–45 in every vendor's table, so on paper all of these beat it.
- Granite 4.2 3B is the only one of these with a documented, first-class **non-thinking mode** and an Apache licence. LFM3 warns that thinking-off is inconsistent. Dory runs reasoning-on in its reference setups.

### Gaps
- No vendor publishes IFBench with thinking **off** for LFM3, Granite 4.2 3B, MiniCPM5 or Dory. Thinking-off scores may be meaningfully lower.
- Independent (AA) IFBench numbers for LFM3-1.7B, Granite 4.2 3B, MiniCPM5-2B, Dory, Bolt, Qwen3.5-4B and Gemma 4 E4B were not recoverable. The AA HTML table did not render, and my JSON parse only matched the small-model list on one page. Name-to-score matching was heuristic, so verify on artificialanalysis.ai before quoting.
- I found no HHEM or FACTS Grounding scores for any of these 2026 small models. The only faithfulness-style number is AA-Omniscience non-hallucination in Liquid's (vendor) table, plus NVIDIA's RelyToolBench/IHEval for Bolt.

## 2. Will each one run on the laptop (GTX 1650 4 GB, llama.cpp) and the phone (LiteRT-LM 0.12 GPU, or llama.cpp CPU)?

### Takeaway
On the laptop, **LFM3-1.7B (1.1 GB), MiniCPM5-2B (1.56 GB), Aion (1.57 GB) and Granite 4.2 3B (2.24 GB)** all fit fully in 4 GB VRAM on stock llama.cpp. Dory needs an unmerged fork and a 3.67 GB file. On the phone, **none of the new models load on LiteRT-LM 0.12**: their .litertlm files need 0.15–0.19+. The phone path for them is llama.cpp CPU, or upgrading PrivateLM's runtime.

### Cited Findings
- **llama.cpp support:**
  - LFM3-1.7B support was **merged** 27 Oct 2026 (PR #31252, "add LiquidAI/LFM3-1.7B and LFM3-VL-2B"). Follow-ups were merged for tensor split (#31431, 31 Oct), NVFP4 (#31608, 3 Nov) and a Metal fusion workaround (#32296, 15 Nov). — [PR 31252](https://github.com/ggml-org/llama.cpp/pull/31252); [PR 32296](https://github.com/ggml-org/llama.cpp/pull/32296)
  - MiniCPM5-2B uses the standard Llama architecture and has official GGUFs. An open PR #32746 recovers MiniCPM5 XML tool calls in chat, so tool-call parsing may be imperfect on current builds. — [MiniCPM5-2B card](https://huggingface.co/openbmb/MiniCPM5-2B); [PR 32746](https://github.com/ggml-org/llama.cpp/pull/32746)
  - Granite 4.2 has official IBM GGUFs. An NVFP4 scale fix was merged 9 Nov (#31449). — [granite-4.2-3b-GGUF](https://huggingface.co/ibm-granite/granite-4.2-3b-GGUF); [PR 31449](https://github.com/ggml-org/llama.cpp/pull/31449)
  - Bolt E4B's card shows llama.cpp server image `server-cuda13-b11459`. The Q4_K_M quant is the "4GB" variant, but I could not read the unsloth GGUF file sizes. — [Bolt card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB)
  - Dory: unmerged PR #30306; NVIDIA's instructions build from a fork pinned at commit 98a74c9; 4,096-token context in the example. — [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16)
- **LiteRT-LM releases:** v0.12.0 (18 May 2026) through v0.20.0 (23 Nov 2026). — [LiteRT-LM releases](https://github.com/google-ai-edge/LiteRT-LM/releases)
- **Minimum LiteRT-LM version per .litertlm file (litert-community):**
  - LFM3-1.7B-LiteRT (mixed int4 1.44 GB, int8 1.8 GB): built for **0.18.1**. Galaxy S26 GPU decode 32.4 tok/s (int4); Pixel 8a GPU 15.1 tok/s. — [LFM3-1.7B-LiteRT](https://huggingface.co/litert-community/LFM3-1.7B-LiteRT)
  - MiniCPM5-2B: int4 (1.55 GB) needs **≥0.18.0**; int8 (2.55 GB) needs **≥0.16**; "0.15.0 cannot create a conversation with it". — [litert-community/MiniCPM5-2B](https://huggingface.co/litert-community/MiniCPM5-2B)
  - Dory int4 (2.4 GB) was tested on **0.18.0**. S26 GPU decode is 11.08 tok/s at 2 loops and 17.32 with the 1-loop file. — [litert-community Dory](https://huggingface.co/litert-community/NVIDIA-Nemotron-Labs-Dory1.0-4B)
  - Bolt E4B int4 (4.4 GB) was made for **0.18.0**. — [litert-community Bolt](https://huggingface.co/litert-community/NVIDIA-Nemotron-3.5-Bolt-E4B)
  - Qwen3.5-2B/4B need **≥0.15**. Their gpu_composite files need 0.19/0.20. — [Qwen3.5-4B litert](https://huggingface.co/litert-community/Qwen3.5-4B); [Qwen3.5-2B litert](https://huggingface.co/litert-community/Qwen3.5-2B)
  - The current Qwen3-1.7B file needs ≥0.18 (CPU) / ≥0.19 (GPU). — [Qwen3-1.7B litert](https://huggingface.co/litert-community/Qwen3-1.7B)
  - Ministral-3-3B (2.34 GB) and SmolLM3-3B (2.0 GB) were measured on 0.16–0.17. — [Ministral litert](https://huggingface.co/litert-community/Ministral-3-3B-Instruct-2512); [SmolLM3 litert](https://huggingface.co/litert-community/SmolLM3-3B)
  - No litert-community conversion exists for Granite 4.2 (only granite-4.0-350m / h-350m) or for Aion. — [litert-community listing](https://huggingface.co/litert-community)
- **Older litert files that predate or sit near 0.12 (May 2026):**
  - gemma-4-E2B/E4B-it-litert-lm (Mar 2026; E4B 3.66 GB, gpu file 3.31 GB)
  - Qwen3-4B (Apr 2026)
  - Phi-4-mini-instruct (2025, q8 3.9 GB)
  - Qwen2.5-1.5B and DeepSeek-R1-Distill-Qwen-1.5B (2025)
  - Qwen3-4B-Instruct-2507 (2.66 GB; Android rows measured on v0.13.1)
  - Source: [litert-community listing](https://huggingface.co/litert-community); [Qwen3-4B-Instruct-2507 litert](https://huggingface.co/litert-community/Qwen3-4B-Instruct-2507)
- **Phone speed:** I found no measured speeds on Snapdragon 8 Gen 1 or 8+ Gen 1 for any of these models. The nearest vendor number is LFM2.5-1.2B Q4_0 llama.cpp CPU at 70 tok/s decode on Snapdragon 8 Gen 4 (S25 Ultra). — [LFM2.5-1.2B-Instruct card](https://huggingface.co/LiquidAI/LFM2.5-1.2B-Instruct)

### Inferences
- **Laptop fit** (4 GB VRAM, Q4_K_M weights plus a small KV cache at 4K context):
  - LFM3 (1.1 GB), MiniCPM5 (1.56 GB) and Aion (1.57 GB) fit with lots of room to spare.
  - Granite 4.2 3B (2.24 GB) fits fully.
  - Qwen3.5-4B (2.74 GB) fits.
  - Dory Q5_K_M (3.67 GB) is very tight and needs the fork.
  - Granite 4.2 8B (5.35 GB) does **not** fit: partial offload would need about 1.5–2 GB of system RAM that isn't free.
  - Gemma 4 E4B QAT Q4_0 is 5.15 GB on disk, so the E4B quant now in use is presumably a smaller community quant or relies on PLE offload. Not verified.
- **Phone:**
  - Running LFM3, MiniCPM5, Dory, Bolt or Qwen3.5 in PrivateLM's GPU path requires the bundled LiteRT-LM to be at least 0.16–0.18.1. On 0.12 the newest usable instruct models are Gemma 4 E2B/E4B, Qwen3-4B (2504) and possibly Qwen3-4B-Instruct-2507 (0.13-era; may or may not load on 0.12).
  - Via llama.cpp CPU, LFM3-1.7B Q4 (~1.1 GB) is the lightest strong option. Its conv-hybrid design suggests decode speed well above a 4B model on 4 threads, but there is **no measured figure for the 8+ Gen 1**.

### Gaps
- Exact GGUF size of Bolt E4B 4GB Q4_K_M; whether Aion's architecture is in mainline llama.cpp (community GGUFs exist, but I found no PR).
- Whether PrivateLM can be updated to bundle LiteRT-LM ≥0.18.
- Any measured tok/s for these models on SD 8+ Gen 1 or on a GTX 1650.

## 3. Which beat Dory 1.0 4B and Gemma 4 E4B on instruction following at similar size, and what is the ranked shortlist?

### Takeaway
On vendor numbers, nothing clearly **beats** Dory's 77.9 IFBench (2 loops). **Granite 4.2 3B and LFM3-1.7B tie Dory's 1-loop score (≈73–74)** at a smaller size, run on stock llama.cpp, and both clearly beat Gemma 4 E4B (28–45 in every vendor table). **LFM3-1.7B has by far the best published non-hallucination number** (92.9 vs 72.1 for Gemma 4 E4B, Liquid's table). Bolt E4B leads on brevity and instruction-hierarchy but loses to these three on IFBench.

### Cited Findings
- **IFBench by vendor table** (each table is internally consistent; tables are not comparable with each other):
  - **NVIDIA:** Dory 74.3 (1 loop), 77.9 (2 loops); Qwen3.5-4B 53.8; Qwen3.5-9B 59. — [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16)
  - **NVIDIA:** Bolt 63.8; Gemma 4 E4B 42.8; Qwen3.5-4B 58.9. — [Bolt card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB)
  - **Liquid:** LFM3-1.7B 73.0; MiniCPM5-2B 62.1; Gemma 4 E4B 44.6; Qwen3.5-4B 38.2. — [LFM3 card](https://huggingface.co/LiquidAI/LFM3-1.7B)
  - **OpenBMB:** Granite 4.2 3B 73.0; MiniCPM5-2B 66.3; Qwen3.5-4B 59.0; Gemma 4 E4B 28.3. — [MiniCPM5 card](https://huggingface.co/openbmb/MiniCPM5-2B)
  - **IBM:** Granite 4.2 3B 74.3; Granite 4.2 8B 79.3. — [Granite 4.2 3B card](https://huggingface.co/ibm-granite/granite-4.2-3b)
  - **Microsoft:** Aion 2.3B 32.0 (loose). — [Aion card](https://huggingface.co/microsoft/Aion-1.0-Instruct-2.3B)
- **Faithfulness:** AA-Omniscience non-hallucination (Liquid's table): LFM3 92.93, MiniCPM5 84.44, Gemma 4 E4B 72.09, Qwen3.5-9B 52.59, Qwen3.5-4B 13.64. — [LFM3 card](https://huggingface.co/LiquidAI/LFM3-1.7B)
- **Brevity:** NVIDIA's "Brevity Benchmark": Bolt 82.52, Gemma 4 E4B 79.99, Qwen3.5-4B 75.35. — [Bolt card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB)
- **Tool calling:**
  - BFCL V4 (Liquid): LFM3 71.39, MiniCPM5 62.65, Gemma 4 E4B 48.25. — [LFM3 card](https://huggingface.co/LiquidAI/LFM3-1.7B)
  - BFCL v4 (IBM): Granite 4.2 3B 52.41. — [Granite 4.2 3B card](https://huggingface.co/ibm-granite/granite-4.2-3b)
  - BFCL v4 (OpenBMB): MiniCPM5 66.6. — [MiniCPM5 card](https://huggingface.co/openbmb/MiniCPM5-2B)

### Inferences — ranked shortlists for this job (thinking off, 1–3 faithful lines)
**Laptop (GTX 1650 4 GB, stock llama.cpp):**
1. **LFM3-1.7B** (Q4_K_M 1.1 GB): top-tier vendor IFBench/IFEval, best non-hallucination and BFCL, tiny and fast, mainline llama.cpp since late Oct. Risks: thinking-off is "inconsistent" (vendor), and the LFM Open License is not Apache. Test with temperature 0.1.
2. **Granite 4.2 3B** (Q4_K_M 2.24 GB): matches it on IFBench in two independent vendor tables (IBM 74.3, OpenBMB 73.0), has a clean documented non-thinking mode, Apache-2.0. Weaker BFCL (52). The most likely to obey forced opening words with thinking off, but that is not measured.
3. **MiniCPM5-2B** (1.56 GB): IFBench 62–66, good BFCL, good non-hallucination (84). Set `min_p=0` to avoid loops.
4. **Dory 1.0 4B**: the highest IFBench at 2 loops, but needs a fork, is reasoning-oriented, and its 3.67 GB Q5 file is tight on 4 GB VRAM. Wait for the merge (or for Dory 1.5).
5. **Bolt E4B 4GB**: best brevity and instruction-hierarchy (IHEval) and a direct Gemma-E4B upgrade, but already tested by us and below 1–3 on IFBench.
- **Drop:** Aion 2.3B (IFBench 32), Ministral 3 3B (AA 26.8), Phi-4-mini (AA 21.1), Qwen3.5-2B, SmolLM3, EXAONE 1.2B.

**Phone (Fold 4):**
- **On PrivateLM / LiteRT-LM 0.12 as-is:** nothing new loads. Stay on Gemma 4 E4B/E2B, or try Qwen3-4B-Instruct-2507 (IFEval 83.4, non-thinking only; may need 0.13).
- **If PrivateLM's runtime can move to ≥0.18.1:** LFM3-1.7B mixed-int4 (1.44 GB) first, then MiniCPM5-2B int4 (1.55 GB, ≥0.18), then Dory int4 (2.4 GB, ≥0.18).
- **Via llama.cpp CPU, 4 threads:** LFM3-1.7B Q4 first (smallest, conv-hybrid), then MiniCPM5-2B, then Granite 4.2 3B. There is no measured 8+ Gen 1 speed for any of them.

### Gaps
- No independent, thinking-off IFBench or faithfulness test exists for LFM3, Granite 4.2 3B, MiniCPM5 or Dory. The ranking rests on vendor tables, and the only way to settle it is an in-house test on our own read prompts: number fidelity, forced-prefix obedience, line count.
- No community instruction-following fine-tunes or distills of these Oct–Nov 2026 models stood out in the HF listings. Reddit/LocalLLaMA could not be searched.
