# Qwen3.5-9B-shaped models for Garlic LLM 1.21 (PS4), ranked for "faithful 1–3 line market read", as of 1 Dec 2026

Method: HF API pulls on 1 Dec 2026 (`base_model:finetune:` / `merge:` / `adapter:` / `quantized:Qwen/Qwen3.5-9B`, each sorted by likes, downloads, createdAt, trendingScore, 100 per query → 327 unique finetune/merge ids), plus id searches ("Qwen3.5-9B-Instruct", "nothink", "NonThinking", "9B IFEval", "RAG", "faithful", "DPO", "tool", "hallucination", "qwen35-9b"). For ~60 candidates: config.json, README.md, file list, and the safetensors index or header (read by byte range; no weights downloaded) to count `mtp.*` and `visual` tensors. Garlic's own loader rules come from `pc/checkpoint.py` and `pc/convert_9b_q4s.py` on GitHub main. Every benchmark below is **vendor-reported (model-card author)** unless marked independent.

## Q1. What Garlic 1.21 will actually accept, and which candidates pass

### Takeaway
"Same shape" is stricter than 32/4096/12288/248320. Garlic's checker also wants: the stock head counts and DeltaNet dims; layer_types exactly (3×linear + 1×full)×8; `rope_theta=1e7` and `partial_rotary_factor=0.25`; `tie_word_embeddings=false`; BF16/F16/F32 tensors; **sharded safetensors with `model.safetensors.index.json`**; and text tensors under `model.language_model.*` or `model.*`. An MTP head is converted only if all `mtp.*` tensors are present. Otherwise the app uses its built-in (stock-trained) head.

### Cited Findings
- SHAPE checked = layers 32, hidden 4096, intermediate 12288, heads 16, kv heads 4, head_dim 256, vocab 248320, linear_num_key_heads 16, linear_num_value_heads 32, linear key/value head dim 128, conv kernel 4; FLOATS rms_norm_eps 1e-6, rope_theta 1e7, partial_rotary_factor 0.25; LAYER_TYPES (linear×3+full)×8; DTYPES BF16/F16/F32 — [garlic pc/checkpoint.py](https://github.com/leonardo-alegria/garlic-llm/blob/main/pc/checkpoint.py)
- "The converters take sharded safetensors with model.safetensors.index.json". Prefix is `model.language_model.` or `model.`. `tie_word_embeddings` true is rejected — [pc/checkpoint.py](https://github.com/leonardo-alegria/garlic-llm/blob/main/pc/checkpoint.py)
- Converting a fine-tune: `convert_9b_q4s.py --mix=... --out=models/<name> [--src=<owner>/<model>] [--no-mtp]`. Its own MTP head is converted if it has one. "without one the app uses the built-in head" — [pc/convert_9b_q4s.py](https://github.com/leonardo-alegria/garlic-llm/blob/main/pc/convert_9b_q4s.py)
- The maintainer says a stock-trained MTP head "should still work, but it may get fewer drafted tokens accepted". Without the MTP file the app runs at ~21 tok/s, vs 31–39 with it. Also: "I haven't run one on the console yet" — [garlic issue #16 comment, 22 Nov 2026](https://github.com/leonardo-alegria/garlic-llm/issues/16)
- 1.21 adds "Another version of Qwen3.5-9B ... can run from a folder on the console" and "Tools in the API" (OpenAI-compatible). Think mode is "Off by default" — [garlic-llm/garlic-llm-ps4 card](https://huggingface.co/garlic-llm/garlic-llm-ps4)

**Shape and loader audit** (my reads of config.json, the index or header, and the API file list, 1 Dec 2026). All of these have 32/4096/12288/248320, tie=false and BF16 unless noted.

| Model | text prefix | sharded + index.json | `mtp.*` tensors (15 = full head) | Garlic-ready? |
|---|---|---|---|---|
| Qwen/Qwen3.5-9B | model.language_model | yes (4) | 15 | yes (reference) |
| wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC | model.language_model | yes (4) | 15 | yes |
| bfdxy/Qwen3.5-9B-hallucination-unlearn (+ -ragtruth-reccon-labeled, + -iarpa-QA) | model.language_model | yes (2) | 15 (card: "the original's, untouched") | yes |
| occ-ai/Qwen3.5-9B-Unloop | model.language_model | yes (4) | 15 | yes |
| TokenRhythm/NeoHorse-1-9B | model. (text-only, 427 tensors) | yes (4) | 0 → built-in head | yes |
| XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B | model.language_model | yes (4) | 0 (config says mtp=1, but no tensors) | yes, built-in head |
| empero-ai/Qwen3.8-9B-Distill | model.language_model | **no** (single file) | 15 | needs a hand-written index.json |
| aisingapore/Qwen-SEA-LION-v5-9B | model.language_model | yes | 15 (card: inherited unchanged) | yes |
| abacusai/Smaug-Humanizer-Dial | model.language_model | yes | 15 | yes |
| flintglass/PrismVerify-9B | model.language_model | yes | 15 | yes |
| HemmingwayAI/Astrea-R8-Chat-9B | model.language_model | yes | 0 | yes, built-in head |
| kai-os/Carnice-9b, squ11z1/claude-oss, Maxenith/MAX-9B | model.language_model (text-only) | Carnice/claude-oss yes, MAX no | 0 | mostly |
| Goekdeniz-Guelmez/JOSIE-2-9B-OSS, TeichAI/Qwen3.5-9B-Fable-5-v1, Jackrong/...Gemini-3.1-Pro-Reasoning-Distill, huihui-ai abliterated, sii-research/InnoSpark3.0, FirstPrinciplesLabs/quark, DJLougen/Harmonic-9B, SL-AI/GRaPE-2.1-Flash, armand0e/...Opus-Agent, feyninc/sqrl-9b, Mindcraft-CE/Andy-4.2 | model.language_model | yes | 15 | yes |
| Tesslate/OmniCoder-9B, empero-ai/Qwable-9B-Claude-Fable-5, OrionLLM/OxCoder-9B, agentscope-ai/QwenPaw-Flash-9B (F32), 169Pi/Alpie_seed, MaralGPT-Mythos, allenai/tmax-9b, tcmofashi/mai_replier, emperorofrome/Gmcoder, BH-Language-AI nonthink-v08-merged, qubicomchat/Qubi-LLM-9B-Distill | | **no** (single file) | 0 (Qwen3.8-Distill excepted) | needs index.json |
| empero-ai/Qwythos-9B-Claude-Mythos-5-1M | | no | 0 | **fails**: rope is YaRN ×4 and `partial_rotary_factor` is absent → FLOATS check |
| obitresearch/Obit-Mallard-1.0-9B | | yes | 0 | **fails**: MLA + sparse attention in the 8 full layers (`model_type: mallard`) |
| PostHog/jeeves | | yes | 0 | **fails**: rope_parameters and full_attention_interval differ |
| the-jb/Integral-9B, mossbee/DocSEAM, liuyong9975/Calpha | | | | **fail/irrelevant**: custom architectures or extra heads |
| Cloudflare/clef-flash, Cloudflare/clairic-flash, baselabs/elephant-1, vllm-sr/d3-flash (prefix `language_model.`, no `model.` → fails the prefix check), autotrust, Valen | | | | known: decision/router models, not a chat path |

Source for the table: HF API + raw config/index for each id, e.g. [Qwen config](https://huggingface.co/Qwen/Qwen3.5-9B/raw/main/config.json), [wflying index](https://huggingface.co/wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC/resolve/main/model.safetensors.index.json), [NeoHorse](https://huggingface.co/TokenRhythm/NeoHorse-1-9B), [MiMo](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B).

### Inferences
- A single-file checkpoint is a 2-minute fix: write an index.json that maps every tensor to `model.safetensors`. That is presumably how Qwen3.8-9B-Distill was tested. Rope or attention changes cannot be fixed.
- "Has an MTP head" ≠ "has a *trained* MTP head". Most fine-tunes with 15 `mtp.*` tensors copied the stock head unchanged: bfdxy and SEA-LION say so outright, and no fine-tune card claims to train MTP. For a light fine-tune (bfdxy: 200–400 steps at lr 5e-6), the stock head should keep high acceptance. For heavy SFT/RL (wflying, NeoHorse, MiMo), expect lower acceptance → closer to 21 tok/s than 31–39.

### Gaps
- No one has posted console tok/s for any fine-tune yet (issue #16 asks for it). Draft acceptance per model is unknown.

## Q2. Per-candidate facts (maker, date, licence, purpose, scores vs stock, MTP, files, GGUF, thinking)

### Takeaway
Only two families target our job directly. **wflying RL-IF** targets instruction following, non-thinking. **bfdxy hallucination-unlearn** targets faithful, grounded short summaries, non-thinking. Both are tiny individual uploads with 0 likes and vendor-only evals. The well-liked models (NeoHorse, MiMo, Qwen3.8-Distill, Qwythos, OmniCoder) are agentic, coding or reasoning tunes. None of those reports an instruction-following gain, and the reported deltas are flat or negative.

### Cited Findings
**Stock Qwen/Qwen3.5-9B** (Alibaba Qwen, 27 Feb 2026, Apache-2.0, 2,473 likes, 5.38M downloads)
- Qwen's own table: IFEval 91.5, IFBench 64.5, MultiChallenge 54.5, BFCL-V4 66.1, TAU2 79.1. It is "thinking mode by default". Non-thinking sampling is temp 0.7, top_p 0.8, top_k 20, presence 1.5 — [Qwen card](https://huggingface.co/Qwen/Qwen3.5-9B)
- Third-party stock numbers **in non-thinking mode** are far lower: IFEval 84.29 and IFBench 33.58 (EvalScope, temp 0.6, wflying's eval) — [wflying card](https://huggingface.co/wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC). TokenRhythm's thinking-on eval gives IFEval 89.46 and IFBench 66.33 — [NeoHorse card](https://huggingface.co/TokenRhythm/NeoHorse-1-9B). occ-ai's thinking-on eval gives IFBench 62.1 — [Unloop card](https://huggingface.co/occ-ai/Qwen3.5-9B-Unloop).
- Independent: Artificial Analysis (reasoning variant, at launch) gives AA-Omniscience −56 with "82% hallucination and 14.7% accuracy", and calls 80–82% hallucination a weakness of the 4B/9B. Intelligence Index 32 (v at launch) — [AA article, 5 Mar 2026](https://artificialanalysis.ai/articles/qwen3-5-small-models). The AA non-reasoning page shows no IFBench value, only 116 tok/s — [AA model page](https://artificialanalysis.ai/models/qwen3-5-9b-non-reasoning)

**wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC** (individual "wflying", created 12 Oct 2026, Apache-2.0, 0 likes, 58 downloads)
- SFT on "task-relevant non-thinking data", then two NGRPO RLVR stages (math 15k, then 46k mix of IF + math + logic). Evaluated non-thinking (EvalScope, temp 0.6, top_p 0.95). Results: **IFEval 91.73 vs 84.29 stock (+7.44); IFBench 59.33 vs 33.58 (+25.75)**; GPQA-D 76.52 vs 78.54 (−2.0); MMLU-redux 89.95 vs 89.6 — [card](https://huggingface.co/wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC). Vendor eval. The card notes it "reproduces the release author's reported comparison results".
- Files: 4 shards + index, 775 tensors incl. 15 `mtp.*` (my index read). No GGUF quant listed on HF (quantized filter returned 0). Thinking: the template honours `enable_thinking=false` (chat_template.jinja line 149). Tool-calling: no data.

**bfdxy/Qwen3.5-9B-hallucination-unlearn (BENGAL news), -ragtruth-reccon-labeled, -iarpa-QA** (individual "bfdxy", 23–24 Nov 2026, Apache-2.0, 0 likes)
- "A drop-in replacement for Qwen/Qwen3.5-9B ... the same 775 tensors ... the MTP head is the original's, untouched". Trained with thinking off: a triple loss (CE before the span, −λ·CE on the hallucinated span, CE on the corrected continuation), lr 5e-6–1e-5, 150–400 steps at batch 1.
- ReCCon judge (Qwen3.6-35B-A3B + gpt-oss-20b), summaries or answers with ≥1 hallucinated sentence, greedy, thinking off:
  - RAGTruth summaries: **22.7% → 1.3%** (34/150 → 2/150, McNemar p<1e-8). Length kept (121 vs 114 words). Numbers per summary 1.89 vs 2.15, "slightly fewer" — [ragtruth card](https://huggingface.co/bfdxy/Qwen3.5-9B-hallucination-unlearn-ragtruth-reccon-labeled)
  - BENGAL: **25.3% → 9.1%** (99 prompts, p=0.005) — [card](https://huggingface.co/bfdxy/Qwen3.5-9B-hallucination-unlearn)
  - IARPA QA: **41.1% → 4.7%** (129 prompts, p<1e-12). Cites fewer numbers (0.73 vs 1.0x) — [iarpa card](https://huggingface.co/bfdxy/Qwen3.5-9B-hallucination-unlearn-iarpa-QA)
- General lm-eval flat (0-shot mean 66.6 vs 66.5; 5-shot 74.6 vs 74.9; GSM8K 5-shot 86.7 vs 89.0). Author caveat: "checkpoint was chosen among 24 ... on the same 150 prompts, so the numbers are somewhat optimistic". No IFEval/IFBench reported. No GGUF.

**occ-ai/Qwen3.5-9B-Unloop** (OCC AI, 12 Nov 2026, Apache-2.0, 5 likes)
- DPO to cut loops. Thinking on, both models at their own sampling settings:
  - **IFBench 63.5 vs 62.1**, with 38.6% fewer mean output tokens
  - τ²-bench 73.2 vs 69.6
  - BFCL multi-turn 49.1 vs 51.1
  - Token-limit hits 13.88% → 3.95%
- Scores are more stable across temperatures 0–1 — [card](https://huggingface.co/occ-ai/Qwen3.5-9B-Unloop)
- Full MTP (15). Official GGUF exists: [occ-ai/Qwen3.5-9B-Unloop-GGUF](https://huggingface.co/occ-ai/Qwen3.5-9B-Unloop-GGUF) (MIT on the GGUF repo). Non-thinking numbers: none.

**TokenRhythm/NeoHorse-1-9B** (TokenRhythm, 5 Sep 2026, Apache-2.0, 1,052 likes)
- Agentic/tool/coding post-train, "language-model weights only" with renamed keys. Thinking on (SGLang, temp 1.0):
  - IFEval 89.09 vs 89.46 (**−0.37**); IFBench 66.33 vs 66.33 (**+0.00**)
  - BFCL v4 67.43 vs 64.88 (+2.55); tau2 90.82 vs 88.04 (+2.78); ten-bench average 69.04 vs 65.60 — [card](https://huggingface.co/TokenRhythm/NeoHorse-1-9B)
- No MTP tensors. GGUFs: TokenRhythm/NeoHorse-1-9B-GGUF, mradermacher.

**XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B** (Xiaomi MiMo, 21 Sep 2026, updated 27 Nov, MIT, 721 likes, 42k downloads)
- SFT on 77.4B tokens (code, cyber, general agent, visual). Only agentic and coding scores, e.g. SWE Pro 44.6 vs 32.0 and Toolathlon-Verified 35.2 vs 25.9. **No IFEval, IFBench or hallucination numbers.** Ships its own MiMo v2.6 chat template; the quickstart queries "with thinking explicitly enabled" — [card](https://huggingface.co/XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B)
- No `mtp.*` tensors despite the config. GGUFs: bartowski, ggml-org.

**empero-ai/Qwen3.8-9B-Distill** (Empero, 15 Aug 2026, Apache-2.0, 243 likes)
- ~70k reasoning traces from a "Qwen3.8 2.4T A95B" teacher. lm-eval CoT: GSM8K 0.870 vs 0.885 (strict 0.850 vs 0.875); MMLU-CoT 0.751 vs 0.546. No IF or hallucination data — [card](https://huggingface.co/empero-ai/Qwen3.8-9B-Distill). Single safetensors with MTP. GGUF from empero-ai. Your test found it slightly worse than stock.

**Others checked (shape-valid, not for this job):**
- **aisingapore/Qwen-SEA-LION-v5-9B** (AI Singapore, 13 Nov 2026, MIT): SEA-language post-train. Reports SEA-IFEval only as a leaderboard image. Thinking on by default. Its card warns it can introduce "fictional elements that are not grounded in the provided context" — [card](https://huggingface.co/aisingapore/Qwen-SEA-LION-v5-9B)
- **BH-Language-AI LUMI-9B v08** (Bosnian agent, non-thinking, 22 Nov 2026): IFEval p-strict **0.730 vs 0.830 base** (worse); tool bench 98.6 vs 97.2 — [card](https://huggingface.co/BH-Language-AI/bs-qwen35-9b-agent-nonthink-v08-merged)
- **qubicomchat/Qubi-LLM-9B-Distill** (30 Nov 2026): Korean telecom RAG, thinking off. Judge-rated "core grounded" 35.8% vs 24.2% base. Domain-specific; single file — [card](https://huggingface.co/qubicomchat/Qubi-LLM-9B-Distill)
- **flintglass/PrismVerify-9B** (30 Nov 2026, Apache-2.0): a GRPO-trained *verifier* that outputs JSON FAITHFUL/UNSUPPORTED/CONTRADICTION for a [CONTEXT]+[CLAIM] pair. RAGTruth F1 0.8010 vs 0.7027 stock; ~53 output tokens; non-thinking. GGUF Q4_K_M available — [card](https://huggingface.co/flintglass/PrismVerify-9B). Not a writer, but a same-shape checker.
- **abacusai/Smaug-Humanizer-Dial** (25 Nov 2026): a humanizer that raises factual slips to 30% of texts vs 0% for stock — [card](https://huggingface.co/abacusai/Smaug-Humanizer-Dial). Avoid.
- **HemmingwayAI/Astrea-R8-Chat-9B** (Jul 2026): creative writing. "Grounding" here means story continuity (73/100 scenes). Thinking defaults off — [card](https://huggingface.co/HemmingwayAI/Astrea-R8-Chat-9B)
- **obitresearch/Obit-Mallard-1.0-9B** (30 Nov 2026): IFEval strict 91.0 vs 90.5 at the same dims, but the attention architecture differs, so Garlic can't load it — [card](https://huggingface.co/obitresearch/Obit-Mallard-1.0-9B)

### Inferences
- Thinking off is the job's mode, and published *stock non-thinking* IF scores are much weaker than Qwen's headline 91.5/64.5, which are likely thinking-on. That makes a non-thinking IF tune (wflying) the most direct gain on paper. Its IFBench +25.75 is large enough to want a local A/B before trusting it.
- bfdxy's method targets our exact failure mode (invented spans in a summary of a given text) and leaves the MTP head and the rest of the model untouched. The risk is "fewer numbers", which in our use could mean dropped numbers. Our read needs exact numbers kept, so test that.

### Gaps
- No IFEval/IFBench for bfdxy, MiMo, Qwen3.8-Distill, or any of them in non-thinking mode except wflying.
- No tool-calling data for wflying or bfdxy.
- No brevity-targeted 9B fine-tune found ("concise"/"brevity" searches: nothing relevant).

## Q3. Fine-tunes aimed at instruction following, faithfulness, grounding or brevity

### Takeaway
IF: wflying RL-IF (usable). The rest are research LoRA or adapter runs without usable evals: latkes rankalign-ifeval, ConnorYU GRPO-ifeval (no card), KCIP dolciif GRPO LoRA ("Evaluations are in progress"). Faithfulness: the bfdxy trio (usable), PrismVerify (verifier), Qubi (Korean RAG). Brevity: none. The nearest is Unloop, which cuts tokens in thinking.

### Cited Findings
- latkes/rankalign-v7-qwen3.5-9b-ifeval: n=20 eval, not an IF benchmark score — [card](https://huggingface.co/latkes/rankalign-v7-qwen3.5-9b-ifeval-s1-ep2)
- KCIP GRPO LoRA: "research artifact ... not a model tuned for use ... Evaluations are in progress" — [card](https://huggingface.co/KCIP/qwen3.5-9b-ultradata-dolciif-pol-grpo-lora)
- ConnorYU/Qwen3.5-9B-GRPO-ifeval-v0-think-step200–400 (Oct–Nov 2026, ~800 downloads each): README "Entry not found" — [repo](https://huggingface.co/ConnorYU/Qwen3.5-9B-GRPO-ifeval-v0-think-noprompt-step400)
- "IFEval 9B" id search returned only rankalign variants (Qwen and Gemma-2). No lab-released IF-tuned Qwen3.5-9B — HF search API (1 Dec 2026).

### Inferences
- The landscape has no credible-lab "Qwen3.5-9B-Instruct". The "INSTRUCT" uploads (DavidAU HighIQ-INSTRUCT, YOYO-Instruct merge) are Claude-distill or merge tunes with no IF evals beyond copies of Qwen's table.

### Gaps
- Card text was searched only for the ~60 fetched candidates. The 0-like long tail (~250 Nov uploads) was screened by id only.

## Q4. Independent evals and the final ranking

### Takeaway
No independent leaderboard (Artificial Analysis, IFBench, Open-LLM successors) covers any Qwen3.5-9B fine-tune. AA covers only stock, and its hallucination metric is closed-book knowledge, not grounded faithfulness. Every fine-tune number is vendor-reported, so the ranking must be settled by our own A/B on real reads.

### Cited Findings
- AA reports only stock Qwen3.5 9B (Omniscience 82% hallucination). The non-reasoning page lists IFBench as an eval but shows no score — [AA article](https://artificialanalysis.ai/articles/qwen3-5-small-models), [AA page](https://artificialanalysis.ai/models/qwen3-5-9b-non-reasoning)
- Web search found no community head-to-head of NeoHorse, MiMo or other 9B fine-tunes on IF — [search results incl. NYU RITS summary](https://rits.shanghai.nyu.edu/ai/qwen-3-5-small-models-9b-parameters-that-beat-120b/)

### Ranking for this job (IF > faithfulness > brevity > tools; must load in Garlic 1.21)
1. **wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC.** Best on-paper non-thinking IF: IFEval 91.73 / IFBench 59.33 vs 84.29 / 33.58 (vendor). Index + MTP present, loads as-is. Risks: an unknown individual, no GGUF for a laptop pre-test (make one with llama.cpp from the safetensors), MTP head likely stock → lower speed.
2. **bfdxy/Qwen3.5-9B-hallucination-unlearn-iarpa-QA (or -ragtruth).** Best on-paper faithfulness for "summarise this given text" (41%→4.7% and 22.7%→1.3% hallucinated, vendor judge). Near-stock weights, so IF and MTP speed should stay at stock level. Risk: cites fewer numbers, and checkpoint selection was on its own test set.
3. **Stock Qwen/Qwen3.5-9B.** The baseline and the built-in package. Known IF 91.5/64.5 (thinking, Qwen) and 84.3/33.6 (non-thinking, third party).
4. **occ-ai/Qwen3.5-9B-Unloop.** Only if thinking is ever switched on: IFBench +1.4, τ² +3.6, ~39% fewer tokens. Official GGUF, full MTP.
5. **TokenRhythm/NeoHorse-1-9B.** Best tool-calling delta (BFCL v4 +2.55, tau2 +2.78), IF flat or slightly down. No MTP.
6. **MiMo-V2.6-Distill**, **Qwen3.8-9B-Distill**: agentic or reasoning tunes with no IF evidence. The second already lost in your test.
- Excluded for this job: Qwythos, Mallard, jeeves and d3-flash (won't load); Smaug-Humanizer (adds factual slips); LUMI v08 (IFEval down 10 pts); creative or domain tunes.
- Side option: **flintglass/PrismVerify-9B** as a same-shape *checker* on the laptop. Given the code-built read as [CONTEXT] and the model's line as [CLAIM], it returns FAITHFUL/UNSUPPORTED/CONTRADICTION (GGUF available).

### Inferences
- Possible plan: GGUF-test stock vs wflying vs bfdxy-iarpa on the laptop with real Jarvis reads, thinking off, forced openers. Score opener compliance, number fidelity (exact match against the read), and line count. Convert only the winner for the PS4.

### Gaps
- No independent or third-party replication of any fine-tune's IF or faithfulness claim was found.
- Console speed with each MTP head is unmeasured.
