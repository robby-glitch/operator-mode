# Bigger or smarter than a 4B dense on a GTX 1650 laptop and a Fold 4: small MoEs, looped models, low-bit quants (as of 1 Dec 2026)

Scope note: vendor benchmark numbers are self-reported unless marked otherwise. Every speed or fit figure for the user's two devices is an **ESTIMATE** (nothing was run). File sizes come from the Hugging Face API tree listings, fetched 1 Dec 2026. Devices: (a) GTX 1650 with 4 GB VRAM, 7.3 GB RAM with only about 2–3 GB free, NVMe; (b) Fold 4 with 11 GB RAM, CPU only.

## Q1. Which small MoEs exist, how good is their instruction following, and do they fit?

### Takeaway
Only two families get a strong instruction follower into this memory budget:
- **LiquidAI LFM2.5-8B-A1B** (8.3B total / 1.5B active, IFEval 91.8, IFBench 56.5). It is 2.7–5.3 GB, so it fits both devices.
- **LFM2.5-24B-A2B** (24B / 2.45B active, IFEval 96.8, IFBench 74.7). It is 7.5 GB at IQ2_XXS, the same footprint as today's Inkling.

Both are reasoning models that always think. That conflicts with "thinking off". Nemotron 3.5 Lightning 30B-A3B has a real thinking-off switch and strong IF scores, but its smallest official GGUF is 18.9 GB. The other A3B/A4B models (Qwen3.6-35B-A3B, Gemma 4 26B-A4B, gpt-oss-20b) have no file under about 9.9 GB, so they do not fit the laptop's free RAM.

### Cited Findings
**LFM2.5-8B-A1B**
- 8.3B total / 1.5B active; 24 layers (18 double-gated conv + 6 GQA); licence "other" (LFM licence). Self-reported IFEval 91.84, IFBench 56.47, Multi-IF 79.93 — [LiquidAI/LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- The card's comparison table, from Liquid's own harness:

  | Model | IFEval | IFBench |
  |---|---|---|
  | Qwen3.5-4B (dense) | 87.80 | 50.38 |
  | Gemma-4-E4B-IT | 87.74 | 39.48 |
  | Granite-4.0-H-Tiny (7B/A1B) | 82.23 | 21.28 |
  | Qwen3-30B-A3B-Thinking-2507 | 90.82 | 51.11 |

  — [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- It is a reasoning model: "assistant turns contain an explicit chain of thought before the final answer" — [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- Unsloth GGUF sizes (GB): IQ1_M 2.57, IQ2_XXS 2.70, IQ2_M 2.75, Q2_K_XL 2.93, IQ3_XXS 3.27, IQ3_S 3.57, Q3_K_XL 4.00, IQ4_XS 4.26, Q4_K_M 5.32, MXFP4_MOE 5.35 — [unsloth/LFM2.5-8B-A1B-GGUF tree](https://huggingface.co/unsloth/LFM2.5-8B-A1B-GGUF)

**LFM2.5-24B-A2B**
- 24.0B total / 2.45B active; "pure reasoning model that always thinks before it answers" (the template adds `<think>`).
- Its card table:

  | Model | IFEval | IFBench | Multi-IF |
  |---|---|---|---|
  | LFM2.5-24B-A2B | 96.75 | 74.69 | 84.38 |
  | Qwen3.6-35B-A3B | 93.06 | 64.21 | 81.53 |
  | Gemma-4-26B-A4B-it | 92.00 | 47.44 | 82.19 |
  | Nemotron-3.5-Lightning 30B-A3B | 94.19 | 71.67 | 82.34 |

  — [LiquidAI/LFM2.5-24B-A2B card](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B)
- Unsloth GGUF sizes (GB): IQ2_XXS 7.47, IQ2_M 7.54, Q2_K_XL 8.04, IQ3_XXS 8.96, Q3_K_XL 10.95 — [unsloth/LFM2.5-24B-A2B-GGUF tree](https://huggingface.co/unsloth/LFM2.5-24B-A2B-GGUF)
- A community "GSQ-RCO" low-bit GGUF of an uncensored derivative exists: abenzerps/LFM2.5-24B-A2B-Uncensored-GSQ-RCO-GGUF (Oct 2026), found via the HF API search. It is not an official build.

**Nemotron 3.5 Lightning 30B-A3B**
- 30B / 3B active; Mamba-2 + MoE + attention hybrid; licence OpenMDW-1.1.
- Reasoning is "configurable on/off via chat template (`enable_thinking=True/False`)".
- The card's NVIDIA-measured table reports IFBench (loose) of 71.88 for the first column. I could not confirm column order in the scraped text. The LFM card reports IFBench 71.67 / IFEval 94.19 for this model — [nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16)
- ggml-org GGUFs (GB): Q4_0 18.9, NVFP4 19.79, Q8_0 33.59. It also ships separate draft heads: mtp Q4_0 1.16 GB, dflash 1.19 GB, dspark 1.36 GB — [ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF)

**Older Nemotron 3 Nano 30B-A3B (Dec 2025)**
- 30B / 3.5B active; 128 experts + 1 shared, 6 active; IFBench (prompt) 71.5 — [nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B-BF16)

**Qwen3.6-35B-A3B**
- 35B / 3B active, 8 routed + 1 shared experts; Apache-2.0 — [Qwen/Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B)
- Smallest unsloth GGUFs (GB): IQ1_M 10.05, IQ2_XXS 10.76, IQ2_M 11.52, Q2_K_XL 12.29 — [unsloth/Qwen3.6-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-GGUF)
- Older Qwen3.5-35B-A3B: IFEval 91.9 — [unsloth/Qwen3.5-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen3.5-35B-A3B-GGUF)

**Gemma 4 26B-A4B**
- 25.2B / 3.8B active; 128 experts + 1 shared, 8 active; Apache-2.0. The card gives no IFEval figure — [google/gemma-4-26B-A4B-it](https://huggingface.co/google/gemma-4-26B-A4B-it)
- Smallest unsloth GGUFs (GB): IQ2_XXS 9.92, IQ2_M 10.01, Q2_K_XL 10.55 — [unsloth/gemma-4-26B-A4B-it-GGUF](https://huggingface.co/unsloth/gemma-4-26B-A4B-it-GGUF)
- An official QAT Q4_0 GGUF exists (May 2026) — [google/gemma-4-26B-A4B-it-qat-q4_0-gguf](https://huggingface.co/google/gemma-4-26B-A4B-it-qat-q4_0-gguf)

**gpt-oss-20b**
- Every unsloth quant is about 11.5–12 GB because the experts are natively MXFP4. Q2_K is 11.47 and Q4_K_M is 11.62 — [unsloth/gpt-oss-20b-GGUF](https://huggingface.co/unsloth/gpt-oss-20b-GGUF)

**Granite 4.0**
- Granite-4.0-H-Tiny: Apache-2.0; IBM's card IFEval average 82.31–87.55 across its comparison columns — [ibm-granite/granite-4.0-h-tiny](https://huggingface.co/ibm-granite/granite-4.0-h-tiny)
- Granite-4.0-H-Small smallest GGUFs (GB): TQ1_0 8.71, IQ1_S 9.59 — [unsloth/granite-4.0-h-small-GGUF](https://huggingface.co/unsloth/granite-4.0-h-small-GGUF)

**Other names: GGUF exists, but no IF numbers fetched**
- Ling-mini-2.0 GGUF — [inclusionAI/Ling-mini-2.0-GGUF](https://huggingface.co/inclusionAI/Ling-mini-2.0-GGUF)
- ERNIE-4.5-21B-A3B GGUF — [unsloth/ERNIE-4.5-21B-A3B-PT-GGUF](https://huggingface.co/unsloth/ERNIE-4.5-21B-A3B-PT-GGUF)
- SmallThinker 21BA3B and 4BA0.6B GGUF — [Tiiny/SmallThinker-21BA3B-Instruct-GGUF](https://huggingface.co/Tiiny/SmallThinker-21BA3B-Instruct-GGUF)
- Phi-mini-MoE GGUF — [gabriellarson/Phi-mini-MoE-instruct-GGUF](https://huggingface.co/gabriellarson/Phi-mini-MoE-instruct-GGUF)

**New in Nov 2026 (HF API, sorted by creation date)**
- Moon-Beam-2-8B-A1B research preview, a looped retrofit of Ling-3.0-tiny (see Q2).
- Loopie-20B-A2B-preview (see Q2).
- Many community fine-tunes of LFM2.5 and Qwen3.6.
- No new first-party small MoE from a major lab in Nov 2026 turned up. The search engine also found none — [HF models API](https://huggingface.co/api/models?search=A1B&sort=createdAt&direction=-1)

### Inferences
**Laptop fit and speed (ESTIMATES)**
- **LFM2.5-8B-A1B at Q3_K_XL (4.0 GB) or IQ3_XXS (3.27 GB).** Nearly all of it fits in 4 GB of VRAM; push a few expert layers to the CPU with `--n-cpu-moe` to leave room for KV. With 1.5B active it should write well above Inkling's 13–15 tok/s, plausibly 30–60 tok/s. It also frees most of the system RAM that Inkling now starves. This is the clearest win on memory.
- **LFM2.5-24B-A2B at IQ2_XXS (7.47 GB).** Same RAM pressure as Inkling IQ1_S. Unsloth lists Inkling UD-IQ1_S at 7.76 GB; the user's file is 6.9 GB. Per token it needs about 2.45B active versus Inkling's about 5.4B effective (3 loop passes), so writing could be somewhat faster. But it always thinks, which costs tokens on every read.
- **Qwen3.6 / Gemma 4 / gpt-oss / Nemotron 3.5.** Total size of 10 GB or more, against about 4 GB VRAM plus 2–3 GB free RAM, means streaming experts from the NVMe through mmap. Expect low single-digit tok/s and heavy paging. Not recommended.

**Phone, CPU only, 11 GB RAM (ESTIMATES)**
- LFM2.5-8B-A1B Q4_K_M (5.32 GB) fits comfortably. With 1.5B active, writing should land around 10–20 tok/s, several times Inkling's 2–4.
- LFM2.5-24B-A2B IQ2_XXS (7.47 GB) fits in 11 GB, but Android memory pressure makes it risky. Expect roughly Inkling-class speed or a bit better.

**Thinking on, quality and licence**
- **The "thinking off" requirement removes both LFM2.5 models from the "no-think" category.** Their scores were measured with reasoning on. Forcing an empty `<think></think>` is possible in a custom template, but IF quality without thinking is unmeasured.
- Nemotron 3.5 Lightning is the only strong small MoE found with an official non-thinking mode, and it does not fit.
- The LFM2.5-8B-A1B IFEval of 91.8 versus Qwen3.5-4B's 87.8, and IFBench 56.5 versus 50.4, means it beats the best 4B dense on both instruction-following benchmarks. That comparison is self-reported by Liquid.
- Licence check: LFM uses a custom "other" licence and Nemotron uses OpenMDW. Qwen, Gemma and Granite are Apache-2.0.

### Gaps
- No IFEval or IFBench numbers fetched for Ling-mini-2.0, ERNIE-4.5-21B-A3B, SmallThinker, Phi-mini-MoE, OLMoE, Moonlight, Hunyuan-A13B, Ring-lite or gpt-oss-20b.
- No measured IFEval for any of these models at IQ2/IQ3.
- No unsloth low-bit GGUF of Nemotron 3.5 Lightning was found. The API query for unsloth's repo returned an empty listing.
- Whether LFM2.5's IF holds with the think block suppressed is unknown.
- No device speed measurements exist. Every tok/s figure above is an estimate.

## Q2. Looped / recurrent-depth models besides Inkling and Dory

### Takeaway
Many looped models now exist. The practical one beyond Inkling is **NVIDIA Dory 1.0 4B**: a looped dense 4B whose NVIDIA-measured IFBench beats Qwen3.6-35B-A3B. It needs an unmerged llama.cpp branch, and reasoning is on. Ouro, Huginn, Loopie, Moon-Beam-2, RingLoop and SenseNova Loop are either research-grade, math-tuned, or waiting on open llama.cpp PRs. Several open llama.cpp PRs fix exactly the low-VRAM placement problem Inkling has on the laptop.

### Cited Findings
**Dory 1.0 4B (NVIDIA)**
- NVIDIA-measured table, NeMo harness:

  | Model | IFBench |
  |---|---|
  | Dory 1.0 4B, 1 loop | 74.29 |
  | Dory 1.0 4B, 2 loops | 77.94 |
  | Dory 1.0 4B, 4 loops | 79.00 |
  | Qwen3.5-4B | 53.83 |
  | Qwen3.5-9B | 59.00 |
  | Gemma 4 26B-A4B | 77.89 |
  | Qwen3.6-35B-A3B | 57.44 |

  — [nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16)
- Licence OpenMDW-1.1; formats BF16, MXFP8, NVFP4 and Q5_K_M GGUF.
- An option keeps one KV cache per recurrent attention layer, so there is "no KV-cache overhead relative to an equivalent non-looped model".
- llama.cpp support is in PR #30306, which is still open; the card pins a fork revision. Reasoning is enabled in the example — [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16); [llama.cpp PR #30306 (open)](https://github.com/ggml-org/llama.cpp/pull/30306)
- **Conflict:** Gemma 4 26B-A4B's IFBench is 77.89 in NVIDIA's Dory table but 47.44 in Liquid's LFM2.5-24B table. The harnesses differ, so cross-card IFBench comparisons are unreliable — [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16); [LFM2.5-24B card](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B)

**Inkling 2 Mini**
- 26.2B total / 3.4B active. The middle 12 layers run 3 times, about 5.4B effective active. Apache-2.0.
- Unsloth KLD table:

  | Quant | Size (GB) | KLD | Same top token |
  |---|---|---|---|
  | UD-IQ1_S | 7.76 | 0.0911 | 89.4% |
  | UD-IQ2_XXS | 8.49 | 0.0726 | 90.6% |
  | UD-Q2_K_XL | 9.14 | 0.0595 | 91.6% |
  | UD-IQ3_XXS | 11.66 | 0.0269 | 94.7% |
  | UD-Q4_K_XL | 17.63 | 0.0107 | 98.0% |

- "Setting reasoning effort to its minimum does not fully disable reasoning" — [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF)

**Open llama.cpp PRs on looped-model memory placement**
- PR #32777 "fit: prioritize looped MoE layers in device memory". On master, `--fit` keeps single-pass prelude layers on the GPU and spills the 3×-visited core (blk.6–17) to the CPU. That inflates the compute buffer, e.g. 983 MiB → 7,721 MiB on a 12 GB card. The PR keeps looped core experts in VRAM instead — [PR #32777](https://github.com/ggml-org/llama.cpp/pull/32777)
- PR #33058: `-ngl`/`-ts` count only the layers that hold weights (25 not 49 for Inkling), and each slot's KV stays with its weights — [PR #33058](https://github.com/ggml-org/llama.cpp/pull/33058)
- PR #33130: deduplicates MoE expert-cache state across loop passes that share the same physical experts — [PR #33130](https://github.com/ggml-org/llama.cpp/pull/33130)
- PR #32695: Inkling-2-Mini looped arch, still open — [PR #32695](https://github.com/ggml-org/llama.cpp/pull/32695)

**Ouro (ByteDance)**
- 1.4B and 2.6B, 4 recurrent steps; the authors claim they match SOTA models of up to 12B — [arXiv 2510.25741](https://arxiv.org/html/2510.25741v2)
- HF repos include Thinking variants — [ByteDance/Ouro-2.6B](https://huggingface.co/ByteDance/Ouro-2.6B)
- llama.cpp support is PR #29823, still open — [PR #29823](https://github.com/ggml-org/llama.cpp/pull/29823)

**Huginn-0125**
- Depth-recurrent model that unrolls to arbitrary depth at test time — [arXiv 2502.05171](https://arxiv.org/html/2502.05171v2); [tomg-group-umd/huginn-0125](https://huggingface.co/tomg-group-umd/huginn-0125)
- No llama.cpp PR found.
- An Oct 2026 study, at 730M params / 336B tokens, finds the full Huginn design beats Ouro on all 10 benchmarks, and the advantage transfers to MoE — [arXiv 2610.23036](https://arxiv.org/pdf/2610.23036)

**Loopie (IQuest Research, MIT)**
- Loopie-20B-A2B-preview: IFEval 84.72, versus 85.58 for Qwen3-30B-A3B-Thinking and 70.03 for GPT-OSS-20B (high).
- "Primarily optimized for mathematical and scientific reasoning".
- Also Loopie-6B-A0.6B. Transformers/vLLM only; no GGUF found — [zitian-gao/Loopie-20B-A2B-preview](https://huggingface.co/zitian-gao/Loopie-20B-A2B-preview)

**Moon-Beam-2-8B-A1B research preview (tablinum, MIT, 29 Nov 2026)**
- A loop retrofit of Ling-3.0-tiny via a small adapter trained on 14M tokens.
- GGUFs from Q8_0 down to "Lite-Beam v2" 1–2-bit (e.g. a 2.07 GB file) — [tablinum/Moon-Beam-2-8B-A1B-GGUF-Research-Preview](https://huggingface.co/tablinum/Moon-Beam-2-8B-A1B-GGUF-Research-Preview)

**Other looped models with open llama.cpp PRs**
- WebBrain-RingLoop-16B-A1.4B (looped BailingMoeV2): PR #33298, opened 29 Nov 2026 — [PR #33298](https://github.com/ggml-org/llama.cpp/pull/33298)
- SenseNova Loop: PR #32588 — [PR #32588](https://github.com/ggml-org/llama.cpp/pull/32588)

### Inferences
- **Dory 4B is the strongest "4B-sized but smarter" candidate.**
  - Size, ESTIMATE: Q5_K_M of a 4B is about 2.8–3 GB, so it fits fully in the 1650's 4 GB VRAM with almost no system-RAM cost.
  - Speed, ESTIMATE: 2 loops roughly doubles compute per token.
  - Phone, ESTIMATE: dense 4B × 2 loops on CPU is probably a few tok/s writing, similar to Inkling or slightly better, with a far smaller RAM footprint.
  - Blockers: reasoning is on by default, and you need a fork build.
- PRs #32777/#33058/#33130 target the same looped-core placement as the current laptop Inkling setup. Once merged (or applied locally) they may raise speed and/or cut RAM use. This is an ESTIMATE; the PRs were tested on 12 GB+ cards.
- Ouro 1.4B/2.6B are below a 4B in IF quality (inference from size). Loopie is math-tuned. Moon-Beam-2 is a preview. None is a clear upgrade for faithful one-line reads today.

### Gaps
- No IFEval/IFBench found for Ouro, Huginn, Moon-Beam-2, RingLoop or SenseNova Loop.
- Dory's size and phone/1650 speeds are not measured. The Dory GGUF file size was not fetched.
- Whether Dory follows instructions well with reasoning off is unmeasured.

## Q3. Newest quantization advances: which keep IFEval best at 2–3 bits?

### Takeaway
The best measured evidence for this question is in the Ternary Bonsai 2.5 card, which compares low-bit Qwen3.8-27B builds:

| Build | Bits/weight | IFEval | IFBench |
|---|---|---|---|
| FP16 | 16 | 91.3 | 71.0 |
| GSQ-RCO IQ3_XXS | 3.0 | 92.6 | 71.3 |
| GSQ-RCO IQ2_S | 2.75 | 91.1 | 71.7 |
| GSQ-RCO IQ2_XS | 2.5 | 90.2 | 68.3 |
| Unsloth UD-IQ2_XS | 2.27 | 91.1 | 65.3 |
| Bonsai 2.5 (ternary QAT-style) | 1.76 | 90.8 | 71.0 |

IFEval barely moves down to about 2.3 bits. **IFBench is the sensitive one**: it drops 3–6 points below 2.75 bits for post-training quants. A natively trained ternary model holds it. For an 8B-class model in llama.cpp K-quants, Q3_K_S is the outlier, at −5 IFEval points.

### Cited Findings
- **Bonsai 2.5 27B card, all from one table:**
  - The numbers in the table above.
  - The table also shows Bonsai 2 at 91.1 IFEval / 74.0 IFBench.
  - Sizes (GB): FP16 53.8, IQ3_XXS 10.1, IQ2_S 9.3, IQ2_XS 8.4, UD-IQ2_XS 7.6, Bonsai 5.93.
  - Instruction-following category average: FP16 81.15, IQ3_XXS 81.95, IQ2_S 81.40, IQ2_XS 79.25, UD-IQ2_XS 78.20, Bonsai 2.5 80.90.
  - These are vendor-run, with thinking on — [prism-ml/Ternary-Bonsai-2.5-27B-GGUF](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF)
- **Bonsai format and runtime:**
  - Ternary {−1,0,+1}, groups of 128 with an FP16 scale, stored in a blockwise Hadamard-rotated basis.
  - Three files of the same model. PTQ1_0 (1.76 bpw) and PQ2_0 need the PrismML llama.cpp fork. **Q2_0 runs on stock llama.cpp b11556+**, which added the Hadamard activation runtime; older builds "give wrong output without any warning".
  - MTP variants are included — [Bonsai 2.5 27B card](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF); [Bonsai 2 9B card](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf)
- **Ternary Bonsai 2 9B file sizes (GB):** PTQ1_0 2.00, PQ2_0 2.42, Q2_0 2.56, PQ2_0+MTP 2.68, DFlash2 drafter 1.57. Also 2B, 4B and 27B versions — [prism-ml/Ternary-Bonsai-2-9B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf)
- **Open upstream llama.cpp ternary/low-bit PRs:** PTQ1_0 type (#29672), AVX-512 VNNI Q2_0 dot (#32307), Q2_0M KV-cache quant for CPU+Vulkan (#33243), prism.hadamard for LFM3 (#33387) — [#29672](https://github.com/ggml-org/llama.cpp/pull/29672), [#33243](https://github.com/ggml-org/llama.cpp/pull/33243), [#33387](https://github.com/ggml-org/llama.cpp/pull/33387)
- **K-quant IFEval on Llama-3.1-8B-Instruct:**

  | Quant | IFEval |
  |---|---|
  | F16 | 78.93 |
  | Q3_K_S | 73.89 |
  | Q3_K_M | 77.19 |
  | Q3_K_L | 79.14 |
  | Q4_0 | 77.46 |
  | Q4_K_S | 80.26 |
  | Q4_K_M | 79.06 |
  | Q6_K | 77.63 |
  | Q8_0 | 78.79 |

  The paper says IFEval "is sensitive to format details rather than bit-width alone". It does not test imatrix or 2-bit — [Kurt, arXiv 2601.14277](https://arxiv.org/html/2601.14277v1)
- **K-quant sweep at 2–6 bits:** a May 2026 paper finds Q2_K "usually" keeps acceptable accuracy, but some models and tasks drop sharply at the lowest bits. The search snippet did not confirm IFEval specifically — [arXiv 2605.19645](https://arxiv.org/pdf/2605.19645.pdf)
- **QAT:**
  - Google ships official Gemma 4 QAT checkpoints (Q4_0 GGUF, unquantized QAT, and a mobile "wNa8o8" format) for E2B, E4B, 12B, 26B-A4B and 31B, "preserving similar quality to bfloat16" — [google/gemma-4-26B-A4B-it-qat-q4_0-gguf](https://huggingface.co/google/gemma-4-26B-A4B-it-qat-q4_0-gguf)
  - Dory was pre-trained natively in NVFP4 — [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16)
- **Unsloth versions:** Inkling GGUFs are labelled "Unsloth Dynamic 3.1" — [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF). Qwen3.6 MTP GGUFs say "Dynamic 2.0" — [unsloth/Qwen3.6-35B-A3B-MTP-GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF)
- **NVFP4 in llama.cpp:** a GGUF NVFP4 type exists (Nemotron 3.5 Lightning ships NVFP4.gguf). Open CUDA PRs optimise its decode: few-row MMQ for NVFP4 (#32610) and software UE4M3 decode (#33149) — [PR #32610](https://github.com/ggml-org/llama.cpp/pull/32610), [PR #33149](https://github.com/ggml-org/llama.cpp/pull/33149)

### Inferences
- **For instruction following at 2–3 bits:**
  - GSQ-RCO IQ2_S or IQ3 (2.75–3.0 bpw) held IFEval and IFBench at FP16 level on a 27B.
  - Unsloth UD-IQ2_XS (2.27 bpw) held IFEval but lost about 6 IFBench points.
  - Natively ternary models (Bonsai) held both at 1.76 bpw.
  - That is one model family and one vendor-run harness, so treat it as indicative, not general.
- **Inkling at IQ1_S (KLD 0.091, 89.4% same top token) is likely paying an IFBench-style tax.** Unsloth's table shows UD-IQ2_XXS (+0.7 GB) cuts KLD about 20%. This is an inference; Inkling's IF scores per quant were not published.
- **GTX 1650 (Turing) has no FP4 tensor hardware** (inference from GPU generation; not verified in a source here). NVFP4/MXFP4 GGUFs would run through software decode, with no speed advantage over IQ/K-quants.
- **Bonsai 2 9B Q2_0 (2.56 GB)** runs on stock llama.cpp and fits fully in 4 GB VRAM. On the phone it should be light on RAM. But it is dense 9B ternary, so CPU decode is bandwidth-bound: ESTIMATE about 4–8 tok/s on the phone.
- **Bonsai 2.5 27B (5.93 GB)** keeps FP16-level IF. But as a dense 27B it would be slow on both devices: ESTIMATE about 1–3 tok/s on the phone, and partial-offload low single digits on the laptop.

### Gaps
- IFEval/IFBench for Ternary Bonsai 2 9B, 4B and 2B were not fetched.
- No measured IFEval-vs-bits curve for an A1B–A3B MoE, and no study isolating imatrix effects on IFEval.
- No EXL3/QTIP-style trellis quant data found for llama.cpp; EXL3 is an ExLlama format, not usable on the phone (inference).
- "GSQ-RCO" method details (paper, which tool makes it) were not found beyond its use in the Bonsai table and the community repo.

## Q4. Speculative decoding / MTP options for these devices

### Takeaway
llama.cpp now has native MTP drafting (`--spec-type draft-mtp`). MTP/DFlash draft heads ship for:
- **Qwen3.6-35B-A3B**: vendor claim "~1.5–2x faster … no accuracy loss".
- **Nemotron 3.5 Lightning**.
- **Ternary Bonsai 2**.

None ships for LFM2.5 or Dory as far as found. On the RAM-starved laptop, drafting helps least for MoEs whose experts are on the CPU or SSD. It is most useful for a fully GPU-resident small model.

### Cited Findings
- Qwen3.6 MTP GGUF: "MTP enables ~1.5-2x faster inference with no accuracy loss". The run command is `--spec-type draft-mtp --spec-draft-n-max 2`; "`-np > 1` and `--mmproj` are not yet supported with MTP" — [unsloth/Qwen3.6-35B-A3B-MTP-GGUF](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF)
- Nemotron 3.5 Lightning ships separate mtp (Q4_0 1.16 GB), dflash (1.19 GB) and dspark (1.36 GB) draft GGUFs — [ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF)
- Bonsai 2 9B ships a PQ2_0+MTP file (2.68 GB, "draft depth 2 works best") and a DFlash2 block drafter (1.57 GB). MTP needs the PrismML fork — [prism-ml/Ternary-Bonsai-2-9B-gguf](https://huggingface.co/prism-ml/Ternary-Bonsai-2-9B-gguf)
- Open llama.cpp PRs:
  - adaptive MTP draft depth (#27210)
  - MTP draft with a trimmed output head (#31037)

  — [PR #27210](https://github.com/ggml-org/llama.cpp/pull/27210), [PR #31037](https://github.com/ggml-org/llama.cpp/pull/31037)

### Inferences
- The outputs are short (1–3 lines), so prompt processing dominates the latency, not writing. Drafting speeds up only the writing part, so the gain is modest here.
- Verifying k drafted tokens in an MoE activates the union of their experts. When experts live in CPU RAM or are paged from NVMe, that can cancel the gain (ESTIMATE; no measurement found for expert-offload + MTP).
- On the phone CPU, MTP can help a compute-light model. Verification is a small batch, which costs little more than one token on bandwidth-bound CPUs (inference).

### Gaps
- No MTP measurements on a GTX 1650, Snapdragon 8+ Gen 1, or with `--n-cpu-moe`.
- No MTP head found for Inkling, LFM2.5 or Dory.

## Q5. Anything clearly better at instruction following than a 4B dense within these limits?

### Takeaway
Yes on paper, with caveats. Ranked candidates:
1. **LFM2.5-8B-A1B.** IFEval 91.8 / IFBench 56.5 versus Qwen3.5-4B's 87.8 / 50.4. 2.7–5.3 GB, fits both devices, fast. Always reasons.
2. **Dory 1.0 4B (looped).** IFBench 74–79, NVIDIA-measured, versus 53.8 for Qwen3.5-4B. About 3 GB. Needs a fork; reasoning on.
3. **LFM2.5-24B-A2B at IQ2_XXS (7.47 GB).** IFEval 96.8 / IFBench 74.7. Same RAM pain as Inkling; always reasons.

No option found gives top instruction following with thinking off in under 5 GB. Nemotron 3.5 Lightning has the off switch but is 18.9 GB at its smallest official GGUF.

### Cited Findings
- LFM2.5-8B-A1B: 91.84 / 56.47 / Multi-IF 79.93, against Qwen3.5-4B at 87.80 / 50.38 / 67.43 — [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B)
- Dory 4B: IFBench 74.29 at 1 loop and 79.00 at 4 loops, against Qwen3.5-4B 53.83 and Qwen3.5-9B 59.00 — [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16)
- LFM2.5-24B-A2B: IFEval 96.75 / IFBench 74.69; "always thinks before it answers" — [LFM2.5-24B-A2B card](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B)
- Nemotron 3.5 Lightning: thinking toggle via `enable_thinking`; Q4_0 is 18.9 GB — [card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-BF16), [GGUF](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF)

### Inferences
- **For the 1–3-line faithful-read job:**
  - LFM2.5-8B-A1B is the strongest drop-in to test first on both devices. Test it with a tight thinking-token budget, or with a pre-filled empty think block.
  - Dory 4B is worth a fork build on the laptop: GPU-resident, high IFBench.
  - Inkling stays as the quality reference. If RAM is the pain, LFM2.5-8B-A1B or Dory frees about 4+ GB.
- These are vendor scores with reasoning on; cross-vendor IFBench numbers disagree (Gemma 4: 47.44 vs 77.89). Rank them only on the user's own replay set of forced-opening-word prompts, at the exact quant that will run.

### Gaps
- No independent (Artificial Analysis-style) IFBench for LFM2.5-8B-A1B or Dory was fetched.
- No measured IF at reasoning-off for any of the top three.
- No on-device measurements.
