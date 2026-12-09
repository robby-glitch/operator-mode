# Small models for the "explain the verdict" helper — research, 21 Nov 2026

Scope: which small open models can do one job, "explain the tool's verdict in at most three plain lines, no digits, never contradict it", on a 4 GB GTX 1650 laptop (7.3 GB RAM) and a Galaxy Z Fold 4 (Snapdragon 8+ Gen 1). No price prediction anywhere.

How the evidence is labelled:
- **[P]** = checked on a primary source (model card, official docs, repo, paper).
- **[S]** = only seen in secondary coverage (news, blogs, aggregators).
- **[I]** = my own inference. Not measured by anyone.

Almost every benchmark below is the **maker's own number**. Independent numbers on faithfulness to given context at this size are scarce. Your 47-minute bench is worth more than any table here.

---

## 1. Bottom line

1. **Try first: NVIDIA Nemotron 3.5 Bolt E4B on the laptop.** It is Gemma 4 E4B, re-trained by NVIDIA for instruction following and for obeying the system prompt when the user turn conflicts with it. NVIDIA reports IHEval-conflict 84.8 vs 67.0 for plain Gemma 4 E4B, and IFBench 63.8 vs 42.8 [P, vendor numbers]. Those are exactly your failure modes. One risk: RAM (the file is 4.2–6.2 GB).
2. **Try second: Liquid LFM3-1.7B** (27 Oct 2026). It is tiny (1.1 GB at Q4) and fast. The maker reports very high instruction-following scores (IFEval 96.7, IFBench 73.0) and a 92.9% "does not make things up" rate [P, vendor]. Thinking is on by default and "can be inconsistent" to turn off [P].
3. **Third: IBM Granite 4.2 3B** (25 Aug 2026, Apache 2.0). IFBench 74.3 [P, vendor]. It is the only one of these with a `.litertlm` build that runs on a phone GPU (needs LiteRT-LM ≥0.16).
4. **Do not bother with:** Qwen3-4B-Thinking-2507 and Qwen3.5 with thinking on (the same loop-and-copy failures you already saw; Qwen's own card warns the 2B "is more prone to thinking loops" [P]). Any 7–9B on this laptop (it will not fit in 4 GB VRAM plus 7.3 GB RAM at a usable speed [I]). Aion-1.0-2.3B (IFBench 32.0 [P], and llama.cpp support is unclear). Time-series models.
5. **Phone:** PrivateLM's LiteRT-LM 0.12 is the bottleneck. Every newer `.litertlm` file (Granite 4.2, MiniCPM5, Qwen3) needs 0.16 or later [P]. **OlliteRT** (open source, Apache 2.0, LiteRT-LM 0.16.1, OpenAI API over the LAN, JSON-schema output) is the realistic replacement [P]. Its speed on an Adreno 730 is not verified.
6. **Make it smarter, top three:** (a) keep the per-minute "begin with these words" hint, and move every rule into the last user message; (b) a cheap checker after the model (Section 6); (c) GEPA prompt optimisation, with the cloud model reflecting on your 47 bench minutes. Fine-tuning works but is expensive to deploy on the phone (Section 5).
7. **Two models:** yes, but the second model should be a **non-generative checker** on the laptop CPU (an NLI cross-encoder, or Vectara HHEM-2.1-open, about 0.1B parameters). Not a second chatty LLM. First experiment: score your 15 "Mixed" replies with it.

---

## 2. Shortlist to test (ranked)

| # | Model | Exact repo / file | Size | Runs where | Settings to start with | Why it might beat Gemma 4 E4B at this job |
|---|---|---|---|---|---|---|
| 1 | **Nemotron 3.5 Bolt E4B** (NVIDIA, 23 Oct 2026, OpenMDW-1.1) | `nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB` → `Nemotron-3.5-Bolt-E4B-Q4_K_M.gguf`. If RAM is short: TurinTech community `Nemotron-3.5-Bolt-E4B-Artemis-Q3_K_XL.gguf` | 6.18 GB [P]; Q3_K_XL 4.22 GB, IQ3_XXS 3.70 GB [S] | Laptop (llama-server). No `.litertlm` build found, so not on PrivateLM | `chat_template_kwargs: {"enable_thinking": false, "conversational_mode": true}` [P]; vendor sampling temp 1.0, top_p 0.95 [P]; also try temp 0.3; `-c 8192` | Same base as your best model, plus training aimed at instruction hierarchy and RAG grounding. Vendor: IHEval-conflict 84.8 vs 67.0, GaRAGe 42.6 vs 34.7, RAGTruth F1 77.6 vs 77.0 [P] |
| 2 | **LFM3-1.7B** (Liquid AI, 27 Oct 2026, LFM Open License: free below $10M company revenue) | `LiquidAI/LFM3-1.7B-GGUF` → Q4_K_M (or `LFM3-1.7B-QAD-Q4_0.gguf`) | 1.1 GB / 1.05 GB [P] | Laptop GPU (needs llama.cpp ≥ b11960 [P]; your b12546 qualifies). Phone: GGUF on CPU in PrivateLM [I: a 1.7B should run at roughly 2× the 4B's 3–4 tok/s; not measured] | temp 0.1, top_k 50, repeat-penalty 1.1 [P]. Test `enable_thinking=false` AND thinking-on with a reasoning budget, because the card says turning it off "can be inconsistent" [P] | Highest vendor instruction-following and non-hallucination numbers at any size here (IFEval 96.66, IFBench 73.03, AA-Omniscience non-hallucination 92.93 [P]). Low temperature suits "say what the sheet says" |
| 3 | **Granite 4.2 3B** (IBM, 25 Aug 2026, Apache 2.0) | GGUF: `ibm/granite4.2:3b` (Ollama) or a community GGUF from the card's quantisations list. Phone: `litert-community/granite-4.2-3b` → `granite-4.2-3b_int4.litertlm` | int4 litertlm 2.19 GB [P]; GGUF Q4 about 2 GB [I] | Laptop; phone GPU only with LiteRT-LM ≥0.16 (OlliteRT, not PrivateLM) [P] | `enable_thinking=False` (or `low_effort=True` for brief thinking) [P]; temp 1.0, top_p 0.95 per IBM [P], also try 0.3 | IFBench 74.33 [P, vendor]: the top instruction-following score found at ≤4B. Runs on a phone GPU in the newer runtime: 12–16 tok/s decode on a Galaxy S26 [P] |
| 4 | **Qwen3-4B-Instruct-2507** (Alibaba, Jul 2025, Apache 2.0) | `unsloth/Qwen3-4B-Instruct-2507-GGUF` → Q4_K_M | 2.5 GB [P] | Laptop (fits like your Qwen3-4B) | Non-thinking only [P]; temp 0.7, top_p 0.8, top_k 20 [P] | Same speed as what you ran, but it cannot think, which removes the "burned its whole budget thinking" failure. IFEval 83.4 non-thinking (from Qwen's own table [P]). A cheap control |
| 5 | **MiniCPM5-2B** (OpenBMB, early Sep 2026, Apache 2.0) | `openbmb/MiniCPM5-2B-GGUF`; phone: `litert-community/MiniCPM5-2B` → `MiniCPM5-2B_int8.litertlm` | int8 2.55 GB, int4 1.55 GB [P] | Laptop; phone GPU with LiteRT-LM ≥0.16 (int8) or ≥0.18 (int4) [P] | Thinking off; temp 1.0, top_p 0.95; in llama.cpp set `min_p 0` (the card warns the 0.05 default causes repetition) [P] | IFBench 66.3 [P, vendor]. A phone-GPU option at 16–24 tok/s on a Galaxy S26 [P], which is a newer and faster chip than yours |

Run all five through the existing bench: 47 minutes, digits, wrong direction, follows the verdict on in-between minutes, and invented "writers turning" on Mixed minutes. Use the same appended per-minute hint for every model, so the comparison is fair.

---

## 3. The landscape

"Fits" columns: (i) laptop 4 GB VRAM at 8K context; (ii) laptop with partial CPU offload; (iii) phone.

| Model | Maker, date | Params | Licence | Context | Formats | Thinking switch | Independent / notable evidence | Fits? |
|---|---|---|---|---|---|---|---|---|
| Gemma 4 E2B | Google, 2026 (card cites a 2026 tech report) | 2.3B effective / 5.1B with embeddings [P] | Apache 2.0 [P] | 128K [P] | GGUF, `.litertlm` [P] | `<\|think\|>` at the start of the system prompt [P] | No IFEval/hallucination numbers on the card [P]. Your bench: worse than E4B | (i) yes (iii) yes, current app |
| Gemma 4 E4B | Google | 4.5B effective / 8B [P] | Apache 2.0 | 128K | GGUF Q4_K_M 4.98 GB [P]; `.litertlm` 3.65 GB [P] | same | NVIDIA's table: IFBench 42.8, IHEval-conflict 67.0 [P, third-party but a competitor] | (iii) yes, your current best. (i) likely: per-layer embedding tables stay in system RAM; NVIDIA measured 3.1–3.5 GB VRAM for the Bolt variant [P], RAM headroom [I] |
| Gemma 4 12B / 26B-A4B / 31B | Google, Jun 2026 onward [S/P] | 12B+ | Apache 2.0 | 256K | GGUF | same | — | No |
| **Nemotron 3.5 Bolt E4B** | NVIDIA, 23 Oct 2026 [P] | 8B total / 4B effective [P] | OpenMDW-1.1 [P] | 64K [P] | GGUF Q4_K_M 6.18 GB [P]; community Q3/IQ3 [S]; no `.litertlm` found | `enable_thinking` kwarg; `--reasoning-budget` in llama-server [P] | All numbers are NVIDIA's own; two of its benchmarks are not public; the quantised tool-use table shows narrow losses [S: magica.com]. Vision dropped versus Gemma [S] | (i) probably, with RAM risk; (iii) no (no LiteRT build) |
| Qwen3.5-0.8B / 2B / 4B / 9B | Alibaba, 2 Mar 2026 [S, consistent] | as named | Apache 2.0 [P] | 262K [P] | GGUF, MLX; no first-party int4 for small sizes [S] | Off by default; `enable_thinking` kwarg; no `/think` soft switch [P] | Artificial Analysis: 4B and 9B hallucinate 80–82% on AA-Omniscience (recall from memory, not from a given text) [S: AA]. 2B: IFEval 61.2 non-thinking [P]. Loops in thinking [P]. Your bench: weak | (i) 0.8B–4B yes; 9B no |
| Qwen3-4B-Instruct-2507 | Alibaba, Jul 2025 | 4B | Apache 2.0 | 262K | GGUF 2.5 GB [P] | none (non-thinking only) [P] | IFEval 83.4 [P, Qwen table] | (i) yes |
| Qwen3-4B-Thinking-2507 | Alibaba, Jul 2025 | 4B | Apache 2.0 | 262K | GGUF | always thinks | IFBench 50.4 thinking [P] | (i) yes, but skip |
| "Qwen4" | — | — | — | — | — | — | Only Qwen4-Max (closed, 16 Nov) found; **no small Qwen4** [S] | — |
| **LFM3-1.7B** (+ VL-2B, Audio-2B, Omni-2B) | Liquid AI, 27 Oct 2026 [P] | 1.73B [P] | LFM Open v1.0, free below $10M revenue [P/S] | 256K [P] | GGUF, ONNX, MLX, OpenVINO [P]; no LiteRT/MNN mentioned | On by default; `enable_thinking=False` "can be inconsistent" [P] | IFEval 96.66, IFBench 73.03, non-hallucination 92.93 (but accuracy 7.07, so it mostly declines to answer from memory) [P, vendor]. Card: not for "complex multi-step reasoning" [P] | (i) yes, easily; (iii) GGUF on CPU |
| LFM2.5-2.6B | Liquid AI, earlier 2026 | 2.6B | LFM Open | — | GGUF | — | IFEval 95.39, IFBench 60.48 (from the LFM3 table) [P] | superseded by LFM3 |
| **Granite 4.2 3B** (also 8B, 30B) | IBM, 25 Aug 2026 [P] | 3B (hub widget says 4B; LiteRT page says 3.66B) [P, inconsistent] | Apache 2.0 [P] | 128K native [P] | GGUF (community), `.litertlm` int4 2.19 GB / int8 3.76 GB [P], MLX | On by default; `enable_thinking=False`, `low_effort=True` [P] | IFBench 74.33 [P]. MiniCPM's table gives it IFEval 93.7 [P, a competitor's table] | (i) yes; (iii) only with LiteRT ≥0.16 |
| Granite 4.1 3B / 8B | IBM, ~30 Apr 2026 [S] | 3B / 8B | Apache 2.0 | — | GGUF | — | — | 3B yes; 8B no |
| **MiniCPM5-2B** (also 1B) | OpenBMB, ~6–7 Sep 2026 [S] | 2.52B [P] | Apache 2.0 [P] | 131K [P] | GGUF, `.litertlm`, MLX, GPTQ [P] | `enable_thinking` [P] | IFEval 86.7, IFBench 66.3 [P, vendor]; AA Intelligence Index 15 [S] | (i) yes; (iii) LiteRT ≥0.16 |
| Aion-1.0-Instruct-2.3B | Microsoft, 18 Nov 2026 [S]; card is under the Microsoft org [P] | 2.29B [P] | MIT [P] | 32K [P] | Safetensors only so far; community quants [P]; llama.cpp support doubtful [S] | — | IFEval 83.9, **IFBench 32.0** [P]; built for summarise/rewrite | (i) yes if a runtime loads it; low priority |
| Phi-4-mini (3.8B) | Microsoft, Feb 2025 | 3.8B | MIT | 128K | GGUF, ONNX | — | Vectara summarisation hallucination 23.5% [S: Vectara README via search] | (i) yes; old |
| No Phi-5 found | — | — | — | — | — | — | — | — |
| Ministral 3 3B | Mistral, 2 Dec 2025 [S] | 3B | Apache 2.0 | — | GGUF | reasoning variant | Vectara 24.2% hallucination [S] | (i) yes; old |
| SmolLM3-3B | Hugging Face, Jul 2025 | 3B | Apache 2.0 | 64K/128K | GGUF | `/think` `/no_think` | — | (i) yes; old |
| Llama small models | Meta | — | — | — | — | — | No new small Llama found in 2026 | — |
| DeepSeek distills | — | 1.5B/7B/8B | MIT | — | GGUF | always reasons | Maths-tuned; wrong tool for faithfulness [I] | skip |
| SenseNova-Loop-9B, Bielik-11B, Inkling 2 Small | Nov 2026 [S] | ~9B / 11B / unstated | — | — | — | — | Too big or unverified | No |

**7–9B on this laptop (ii).** A 9B at Q4_K_M is about 5.5–6 GB [S: Qwen says "~6 GB at 4-bit"]. About 3.5 GB would sit in VRAM and the rest in system RAM, which also has to hold Windows and the trading tool. Expect single-digit tokens/s, plus a real risk of paging [I]. Not recommended. A 7–9B is a cloud-model job here.

---

## 4. Running models on this phone

| Option | Can serve an OpenAI API on Wi-Fi? | GPU/NPU on Adreno 730? | Newer LiteRT files? | Stability / effort | Verdict |
|---|---|---|---|---|---|
| **PrivateLM** (current) | Yes | LiteRT on GPU; GGUF Vulkan crashes | No (pinned to 0.12) | Server fell over twice in a day (your log) | Keep only for Gemma 4 E2B/E4B |
| **OlliteRT** (`NightMean/OlliteRT`) | Yes: `/v1/chat/completions`, `/v1/completions`, `/v1/responses`, `/v1/models`, `/health`, `/metrics`; binds to the LAN with allow/block lists [P] | GPU/CPU switch; release notes mention NPU [P] | Yes: bundles LiteRT-LM **0.16.1** (v0.9.7-beta.1, 22 Sep) [P]. Loads Granite 4.2 int4/int8 and MiniCPM5 int8; not files that need ≥0.18 | Beta. Android 12+, 6 GB RAM minimum, imports `.litertlm` from storage, Apache 2.0, about 645 stars [P]. Native JSON-schema output, thinking budgets [P]. One request at a time; no grammar, no repetition penalty [P]. Fixed port-collision and restart-socket crashes [P] | **Best next thing to try.** Adreno 730 speed not published |
| Cyclenerd `android-llm-server` | Yes, port 8080, private IPs only [P] | GPU [P] | Gemma 4 E2B/E4B only; no custom import mentioned; **sampling fixed, temperature ignored** [P] | APK, Android 16+ [P], 32 stars | Too limited |
| LiteRT-LM CLI `litert-lm serve` | Yes (OpenAI-compatible, default port 9379) [P] | — | Current is v0.19 [S: Google release page] | Documented for Linux/macOS/Windows, **not Android** [P] | Useful on the laptop only, as a reference runtime |
| Google AI Edge Gallery | No server mode found | GPU | Tracks new LiteRT | — | Useful only to check that a `.litertlm` file runs on your phone |
| llama.cpp + OpenCL (Adreno backend), in Termux | Yes (`llama-server`) | Qualcomm says it is optimised for "8 Gen 1, 2, 3, Elite" [P: Qualcomm blog]; upstream docs list only Adreno 750/830 as verified [P] | GGUF, so any model | You must cross-compile. One report on an 8 Gen 2 found OpenCL **slower than CPU** [S: Qiita]. No 8+ Gen 1 number found | Only if you enjoy tinkering |
| MNN Chat (Alibaba) | **No official API server** found. A community fork adds one, but you must compile it [S] | GPU/CPU | MNN format | — | Not without building it yourself |
| MLC Chat, PocketPal, ChatterUI | No server mode found [S] | MLC: GPU | — | — | Not suitable |
| Ollama in Termux | Yes | CPU only [I] | GGUF | Same CPU speed as PrivateLM's GGUF path | No gain |
| Qualcomm AI Hub / Genie (QNN NPU) | Not as a ready app | NPU | Precompiled models per chip | Developer pipeline; 8+ Gen 1 support for new LLMs unverified | Not worth it here |

**Practical answer.** Install OlliteRT next to PrivateLM. Load `granite-4.2-3b_int4.litertlm` (2.19 GB) and `MiniCPM5-2B_int8.litertlm` (2.55 GB). Run the same bench. One caveat: the Granite page says Android GPU on LiteRT-LM 0.18.0/0.18.1 crashes on the newer externally-stored-weights files, and that older revision `31108ea` keeps weights inside [P]. OlliteRT is on 0.16.1, so use the revision the page names if a load fails. Speeds on your phone are unknown. The only published Android numbers are from a Galaxy S26, which is three chip generations newer [P]. As a rough guess, expect half those speeds [I].

---

## 5. Making the current model smarter

| Technique | Evidence | Cost here | Verdict |
|---|---|---|---|
| **Instruction at the end, per-request hint** | Your own bench: system-prompt conditional ignored 15/15; appended hint obeyed. Matches the general "recency" finding for small models [I] | Already built | **Keep.** Extend it: code picks the hint per verdict type, including Mixed (e.g. "Begin with: MIXED, WAIT. Do not say the writers are turning.") |
| **Few-shot as chat turns + retrieve the closest worked example** | Copying examples is a known small-model failure (you saw it: wrong direction copied) | Low: embed your past (sheet → good answer) pairs, retrieve 1–2 with the **same verdict type and direction** | **Do it**, but only retrieve examples that match the current direction. Never show a mismatched one |
| **Constrained decoding / grammar** | "Let Me Speak Freely?" (EMNLP 2024): strict formats hurt reasoning, but **helped classification** [P]. A 2026 follow-up says the instructions, not the decoder, cause most of the loss [P: arXiv 2604.03616, abstract only] | llama-server supports `grammar`/`json_schema` and `logit_bias` [I: long-standing feature, not re-checked]; OlliteRT has JSON-schema [P] | **Use it lightly.** A grammar that forbids the digits 0–9 and caps output at three lines removes the extra-digit failure at the source. Do not force JSON for the explanation itself |
| **"Extra digit" failure** | Gemma tokenisers split numbers into single digits [I: Gemma report, from memory]. Digit-by-digit copying is where a repeated token slips in | Free | Already solved by "no digits". If numbers are ever needed: have the model write a placeholder (e.g. `[PRICE]`) that code fills in, or ban digit tokens with `logit_bias` |
| **Thinking budgets** | Bolt card: `--reasoning-budget` in llama-server; "restricting reasoning can cut a thought short" [P/S]. Your Qwen3.5 run: capped at 1,200 gave 2/3 vs 1/3 off | Latency 10–40 s at 30 tok/s | **Low priority.** The job is restating, not reasoning. Use thinking only on Mixed minutes, if at all |
| **Self-consistency / voting** | Classic for maths; EdgeJury (arXiv 2601.00850) reports cross-reviewed small ensembles beating majority voting on TruthfulQA [S: abstract] | 3–5× latency | **Only for the verdict word**, not the prose. Better: let code own the verdict word and let a checker judge the prose |
| **Generate-then-verify with the same model** | "When Small Models Are Right for Wrong Reasons" (AAAI 2026): self-critique often **hurts** 7–9B models [S: abstract] | 2× latency | **Skip.** Verify with a different kind of model (Section 6) |
| **GEPA prompt optimisation** | GEPA (ICLR 2026 oral): beats GRPO by 6% on average (v2) with up to 35× fewer rollouts, and beats MIPROv2 by >10% [P: arXiv abstract]. Small task model + strong reflection model is the documented setup [P: gepa / DSPy docs] | 47 minutes as the train set, plus about 20 held out. A typical light run is a few hundred small-model calls (local, free) plus a few dozen cloud reflection calls [I] | **Do it.** It fits exactly: the local model is the student, Claude or Gemini reflects. The metric = your bench's failure counts. Re-score on held-out minutes so it does not overfit |
| **DSPy MIPROv2** | Beaten by GEPA in the GEPA paper [P] | Similar | GEPA instead |
| **Fine-tuning (QLoRA) on distilled answers** | Unsloth: Gemma 4 E4B QLoRA needs about 10 GB VRAM and has free Colab notebooks [S: Unsloth docs via search]; on a T4 it is tight, on an L4 it is comfortable [S]. For a narrow style task, a few hundred to about 1,000 big-model answers is the usual range [I] | Data: cloud model writes about 500–1,000 answers from recorded minutes (a few dollars). Training: free Colab T4 or an L4 at about $1/hour for 1–2 h [I] | **Laptop: easy** (export GGUF, run in llama-server). **Phone: hard** (next row) |
| **Deploying a fine-tuned Gemma 4 to the phone** | Google maintainer (litert-torch #998): official Gemma 4 `.litertlm` files come from QAT mobile checkpoints that litert-torch "can't yet convert", so fine-tunes must use PTQ int4 (not the official int2/4/8 mix) [P]. Users report about 48 GB+ RAM to export E4B, CPU crashes, empty output, and a "lightweight" flag that breaks GPU [P/S]. Builds used litert-lm-builder 0.13 [S]; **whether 0.12 (PrivateLM) loads them is unknown** | A cloud VM with 64–96 GB RAM, plus many failed attempts | **Not worth it now.** If you fine-tune, run it on the laptop as GGUF |
| **Activation steering, contrastive decoding** | Research-grade | Not exposed in llama-server or LiteRT in a usable way [I] | Skip |
| **Speculative decoding** | Bolt ships a DFlash drafter, up to +21% speed [P]; Gemma has an MTP drafter | Speed only, same answers | Optional, later |

---

## 6. Two models together

**What is known.** Small-critic gating works in RAG: Tiny-Critic RAG reports 0.86 vs 0.88 RAGAS faithfulness against a heavy baseline, at about 1/50 of the cost [S: arXiv 2603.00846 abstract]. Ensembles of different small models beat majority voting [S: EdgeJury]. Self-critique by the same small model tends to hurt [S]. Cascades fail when the checker shares the generator's blind spots [S: arXiv 2607.13918 title]. That argues for a checker of a **different kind** [I].

### Non-generative checkers (laptop CPU)

| Checker | Size | Licence | CPU speed | Reported accuracy | Notes |
|---|---|---|---|---|---|
| `cross-encoder/nli-deberta-v3-small` | ~0.1B [P] | Apache 2.0 [P] | Short pairs: tens of ms [I] | SNLI 91.65%, MNLI-mm 87.55% [P] | Returns contradiction / entailment / neutral. Best fit for "does this sentence contradict the verdict?" |
| `cross-encoder/nli-deberta-v3-base` | ~0.2B [I] | Apache 2.0 | ~2× small [I] | higher than small [I] | Step up if small is noisy |
| **Vectara HHEM-2.1-open** | 0.1B, flan-t5-base [P] | Apache 2.0 [P] | ~1.5 s for 2K tokens, <600 MB RAM [P]; short inputs much faster [I] | AggreFact-SOTA balanced accuracy 76.6%, RAGTruth-QA 74.3% [P] | Gives a 0–1 "supported" score. English only [P]. Newer HHEM-2.3 is commercial only [P] |
| LettuceDetect (ModernBERT) | base ~0.1B [P]; large reported at 79.2% RAGTruth F1 [P] | MIT [P] | not stated | example-level F1 79.22 (large) [P] | Marks **which words** are unsupported. Needs context + question + answer |
| MiniCheck-Flan-T5-Large | 770M [P] | repo Apache 2.0 [P] | ~1 s [I] | "best under 1B" per authors [P]; no updates since 2024 [P] | Claim vs document → 0/1 |
| Bespoke-MiniCheck-7B, Granite Guardian 4.1 8B (groundedness) | 7–8B | restricted / Apache 2.0 [P] | too slow | — | Too big for this laptop next to an LLM |
| Small embedding model (EmbeddingGemma 2, 740M, Apache 2.0 [P]) | — | — | fast | — | Similarity cannot tell "turning" from "not turning". **Not a contradiction detector** [I]. Use it for retrieval instead |

**Wiring.** Premise = the tool's verdict sentence plus one or two sheet lines in words. Hypothesis = each of the model's sentences, one at a time. Rule: any sentence scored "contradiction" above a threshold → regenerate once with a stronger hint → if it still fails, show the code's verdict alone. Your trading language ("writers defend the up-leg") is far from the NLI training data, so **calibrate the threshold on your own labelled replies** before trusting it [I].

**Arrangements, realistically:**

| Arrangement | Added latency | RAM impact | Verdict |
|---|---|---|---|
| Phone LLM writes → laptop NLI checks | +50–300 ms [I] | ~0.5 GB on the laptop | **Try first** |
| Laptop LLM writes → laptop NLI checks | same | LLM + 0.5 GB; tight but OK [I] | Fine when the phone is off |
| Phone LLM writes; on a flag, laptop LLM (Bolt) rewrites | +3–6 s only on flagged minutes | laptop LLM must already be loaded | Second step, a cascade |
| Two LLMs vote / debate | 2× or more | both devices busy; phone app fragile | Not worth it for three short lines |
| Phone and laptop split the work (one writes, one summarises the day) | none | — | Fine as a convenience, not a quality gain |

**First experiment (an afternoon, no model downloads beyond about 0.5 GB):** take the 15 "Mixed" replies (12 assert "writers turning against the move") and 15 good replies from other verdicts. Run `nli-deberta-v3-small` and HHEM-2.1-open with premise = the verdict text. Count how many of the 12 bad ones each flags, and how many good ones it wrongly flags. Pass bar, stated before you run it: catches ≥10/12 bad ones with ≤2 false flags. If neither passes, a plain keyword rule per verdict type (code, zero ms) is the honest fallback.

---

## 7. Other useful model types (not prediction)

| Use | Model | Size | Note |
|---|---|---|---|
| Read a chart screenshot | **Gemma 4 E4B itself** (image input, already on the phone) [P]; LFM3-VL-2B (~1.9B) [P]; Qwen3.5-2B/4B (natively image+video) [P] | already have | Start with E4B; it reads images. Keep it to "describe", never "predict" |
| Ask by voice (Hindi/English mix) | Gemma 4 E2B/E4B take audio input natively, ≤30 s clips [P]; Shruti 55M (29.5 MB) and AksharSTT Lite v4 (20 MB, Apache 2.0) for Hinglish [S, self-reported] | tiny | Test on your own voice; the numbers are all self-reported |
| Spoken alerts (TTS) | Kokoro (supported in LiteRT-LM v0.19 [S]); Zyphra ZONOS3-Mini (Nov 2026, open) [S] | small | Kokoro is the safe pick |
| Search your notes and past days | EmbeddingGemma 2, 740M (text model 270M), Apache 2.0, 8K context, 100+ languages; **do not run it in float16** [P] | ~0.3–0.7 GB | Also powers "retrieve the closest worked example" (Section 5) |
| Small classifiers | Fine-tune a DeBERTa-v3-small on "reply follows verdict / contradicts / off-topic" using your bench labels [I] | 0.1B | Becomes the custom checker if the off-the-shelf NLI is noisy |

---

## 8. What I could not verify

- **Any speed on an Adreno 730** for OlliteRT, LiteRT-LM ≥0.16, or llama.cpp OpenCL. All the phone numbers above are from a Galaxy S26.
- Whether **PrivateLM's LiteRT-LM 0.12** can load a `.litertlm` exported by newer litert-torch builds. Not addressed anywhere.
- **Independent** instruction-following or faithfulness tests of Bolt, LFM3, Granite 4.2 or MiniCPM5. Every number is the vendor's own (NVIDIA's table includes Gemma and Qwen, but NVIDIA is still an interested party).
- No Vectara hallucination-leaderboard entries for Gemma 4, Bolt, LFM3 or Granite 4.2 were found.
- Bolt's true RAM use on a 7.3 GB Windows laptop with a 6.18 GB file. The per-layer-embedding tables living in system RAM is my reading of NVIDIA's 3.1–3.5 GB VRAM figure.
- Granite 4.2 3B's exact parameter count (3B, 3.66B and 4B all appear) and its official GGUF file names and sizes.
- Aion's release-date details and llama.cpp support (secondary sources conflict; one notes a "duplicate from" commit).
- That a CUDA build of llama.cpp would beat Vulkan on the GTX 1650. NVIDIA benchmarked with CUDA, but I found no 1650 comparison.
- The exact feature lists of llama-server's `grammar`/`logit_bias` in build b12546 (from memory, not re-checked).

---

## 9. Sources

**Landscape**
- Gemma 4 model card: https://gemma.ai/models/gemma-4/model-card/ (redirect from https://ai.google.dev/gemma/docs/core/model_card_4)
- Gemma 4 on LiteRT-LM: https://ai.google.dev/edge/litert-lm/models/gemma-4 ; https://huggingface.co/litert-community/gemma-4-E4B-it-litert-lm
- Gemma 4 E4B GGUF sizes: https://huggingface.co/unsloth/gemma-4-E4B-it-GGUF
- Nemotron 3.5 Bolt E4B: https://research.nvidia.com/labs/nemotron/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB/ ; https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB ; independent caveats: https://magica.com/news/nvidia-nemotron-3-5-bolt-e4b-local-agents ; community quants: https://ollama.com/turintech/nemotron-3.5-bolt-e4b-artemis
- LFM3: https://www.liquid.ai/blog/lfm3 ; https://huggingface.co/LiquidAI/LFM3-1.7B ; https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF ; licence: https://www.liquid.ai/lfm-license , https://docs.liquid.ai/lfm/help/model-license
- Granite 4.2: https://huggingface.co/ibm-granite/granite-4.2-3b ; https://huggingface.co/litert-community/granite-4.2-3b ; https://research.ibm.com/blog/introducing-granite-4-2 ; https://artificialanalysis.ai/models/granite-4-2-3b
- Granite 4.1: https://research.ibm.com/blog/granite-4-1-ai-foundation-models
- MiniCPM5-2B: https://huggingface.co/openbmb/MiniCPM5-2B ; https://huggingface.co/litert-community/MiniCPM5-2B
- Qwen3.5: https://huggingface.co/Qwen/Qwen3.5-2B ; https://artificialanalysis.ai/articles/qwen3-5-small-models
- Qwen3-4B-Instruct-2507 GGUF: https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF
- Aion: https://huggingface.co/microsoft/Aion-1.0-Instruct-2.3B ; https://forest.watch.impress.co.jp/docs/news/2113916.html
- Ministral 3: https://docs.mistral.ai/models/ministral-3-3b-25-12 ; SmolLM3: https://huggingface.co/HuggingFaceTB/SmolLM3-3B
- Vectara leaderboard: https://raw.githubusercontent.com/vectara/hallucination-leaderboard/main/README.md
- Release trackers (secondary): https://www.nocode.mba/ai-release-tracker/2026/11 , /2026/10 , /2026/09

**Phone runtimes**
- OlliteRT: https://github.com/NightMean/OlliteRT ; https://github.com/NightMean/ollitert/releases
- android-llm-server: https://github.com/Cyclenerd/android-llm-server
- LiteRT-LM server: https://developers.google.com/edge/litert-lm/cli/openai_server ; releases: https://developers.google.com/edge/litert/releases/litert_oct ; https://github.com/google-ai-edge/LiteRT-LM
- llama.cpp Adreno OpenCL: https://www.qualcomm.com/developer/blog/2024/11/introducing-new-opn-cl-gpu-backend-llama-cpp-for-qualcomm-adreno-gpu ; https://raw.githubusercontent.com/ggml-org/llama.cpp/HEAD/docs/backend/OPENCL.md ; https://qiita.com/chibibaku/items/7892af02c722504dcf4f
- MNN API fork (secondary): https://adg.csdn.net/694deb715b9f5f31781ae8f5.html
- Android app survey (secondary): https://www.promptquorum.com/power-local-llm/best-local-llm-apps-android-2026

**Making it smarter**
- GEPA: https://arxiv.org/abs/2507.19457 ; https://dspy.ai/api/optimizers/GEPA ; https://gepa-ai.github.io/gepa/guides/use-cases/
- Format restrictions: https://arxiv.org/abs/2408.02442 ; https://arxiv.org/abs/2604.03616
- Unsloth Gemma 4 fine-tuning: https://unsloth.ai/docs/models/gemma-4/train ; https://huggingface.co/blog/pankajpandey-dev/train-gemma-with-hindi
- Gemma 4 → LiteRT conversion: https://github.com/google-ai-edge/litert-torch/issues/998 ; https://huggingface.co/edh1/gemma4-biomedical-e4b-litertlm ; https://dev.to/jdshah/my-fine-tuned-gemma-4-loaded-fine-then-broke-on-the-first-message-1nef ; https://github.com/Tarmaska11/gemma4-export

**Two models**
- HHEM-2.1-open: https://huggingface.co/vectara/hallucination_evaluation_model
- NLI cross-encoder: https://huggingface.co/cross-encoder/nli-deberta-v3-small
- MiniCheck: https://github.com/Liyan06/MiniCheck
- LettuceDetect: https://huggingface.co/KRLabsOrg/lettucedect-base-modernbert-en-v1
- Granite Guardian: https://www.ibm.com/granite/docs/models/guardian
- Tiny-Critic RAG: https://arxiv.org/abs/2603.00846 ; EdgeJury: https://arxiv.org/abs/2601.00850 ; small-model self-critique: https://arxiv.org/abs/2601.00513 ; verifier cascades: https://arxiv.org/abs/2607.13918

**Other model types**
- EmbeddingGemma 2: https://ai.google.dev/gemma/docs/embeddinggemma/model_card_2
- Hinglish STT (self-reported): https://huggingface.co/udgamlabs/shruti ; https://huggingface.co/byteknotlabs/AksharSTT-Lite-V4
