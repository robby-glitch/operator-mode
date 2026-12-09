# Forking Garlic LLM for a heavier model: scope and the Hugging Face survey

22 Nov 2026, evening. Research only: nothing downloaded, built or run. Builds on `2026-11-22-ps4-llm-techniques.md` (how Garlic works); this note does not repeat it.
Tags: **[R]** read in the repo or its issues · **[S]** a model card on Hugging Face (vendor's claim) · **[M]** our own bench · **[I]** my arithmetic or judgement.

## 1. Bottom line

1. **The PS4 already runs the best model it can run for our job.** The heaviest thing that fits is a 1-bit 27B (Bonsai-27B). Its maker's own table puts it *below* Qwen3.5-9B on instruction following, the one skill our job needs (section 4).
2. **A fork that swaps in a different Qwen3.5-9B is cheap and proven.** Any fine-tune with the same shapes needs no engine change, only Garlic's two conversion scripts. A user ran an abliterated one on a base PS4 [R issue #9], and someone has already published a re-packed fork, DarkGarlic [S].
3. **Every Qwen3.5-9B fine-tune I checked has the same shapes** (32 layers, hidden 4096, MLP 12288, vocabulary 248,320), so all of them are candidates [S config.json, checked one by one].
4. **Qwen has released no newer 9B.** Qwen3.6 and Qwen3.8 exist only as 27B and larger [S Qwen org listing]. The "Qwen3.8-9B" on Hugging Face is a third-party distillation into the Qwen3.5-9B shape.
5. **What a fork can't fix:** context stays at 16K, speed stays at about 35 tokens/s, and the model ceiling stays about 9B at 4 bits. Memory sets all three: 4.5 GB of GPU memory for homebrew [R].

## 2. Fork scope: three levels

| Level | What changes | Work | Risk | Worth it for us? |
|---|---|---|---|---|
| **A. Swap weights** (same-shape Qwen3.5-9B fine-tune) | Only the weights file | Edit `REPO` and `HF` in `pc/modal_qwen35_9b.py` and `pc/convert_9b_q4s.py`. Run the conversion. Build the *plain* package (`build_chat.py`) and copy the weights over with `pc/upload_model.py` [R issue #16, author] | Low. The MTP head was trained on the stock weights, so expect fewer accepted drafts: somewhere between 21 and 35 tokens/s [R] | **Yes, if a fine-tune beats stock on the laptop bench first** |
| **B. Same family, bigger and squeezed** (1-bit Bonsai-27B, which uses the Qwen3.6-27B layout) | New 1-bit matrix kernels; engine shapes generalised (64 layers, hidden 5120, MLP 17408, 48 DeltaNet heads); a GGUF-to-Garlic converter | Weeks: new OpenCL kernels for the PS4's GPU quirks, a reference check, no MTP (its drafter is 1.79 GB and won't fit) | High. Fits in about 4.0 of 4.5 GB [I]; about 10–20 tokens/s [I] | **No.** It is weaker on the skill we need (section 4) |
| **C. New architecture** (Gemma, Mamba MoE, Ling, K2…) | A whole new engine per model | Months for one person | Very high | **No.** We already benched E4B and Bolt: none beat the 9B on our job [M] |

**Practical blockers for level A, on our side:**
- Conversion step 1 needs 32–64 GB of RAM, so it runs on Modal, a paid cloud service [R]. The laptop has 7.3 GB.
- The plain build needs the OpenOrbis toolchain, Zig and .NET on Windows [R].
- A fine-tune saved without `model.safetensors.index.json` needs "small changes" to the scripts [R issue #16]. Section 3 flags each case.
- DarkGarlic uses the same title id as stock Garlic (`PSAI00001`) [S]. Installing it would most likely replace stock Garlic [I]. Our own build should change the title id.

## 3. Hugging Face: every candidate that drops into the 9B slot

All have the Qwen3.5-9B shape [S config.json]. Sorted by how well they fit our job (plain-words explanation that sticks to the tool's facts, short, thinking off).

| Model | What it is [S] | MTP head kept? | Index file? | For our job [I] |
|---|---|---|---|---|
| **Qwen/Qwen3.5-9B** (what Garlic ships) | Stock | yes | yes | **Benched: 47/47, Mixed minutes better than E4B [M]** |
| **XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B** (715 likes, MIT) | Xiaomi's fine-tune on 77B tokens: agent work, code, office tasks. Their table beats stock on every row (e.g. general agent 28.5 → 62.2) | yes | yes | **Best first try.** Credible lab, standard file layout, "general" agent data. Unknown on short, faithful answers |
| **empero-ai/Qwen3.8-9B-Distill** (242 likes) | Distilled from Qwen3.8 2.4T on 70K traces, including instruction following | yes | **no** | Second try. Risk: "every answer opens with a think block", and Garlic's API turns thinking off. It may ramble or break without it |
| **TokenRhythm/NeoHorse-1-9B** (1,052 likes) | Agent harnesses, tool use, instruction following | yes | yes | Possible third |
| **allenai/tmax-9b** | Terminal-agent RL (+6 points on Terminal Bench) | yes | no | Narrow (shell work). Skip |
| empero-ai/Qwythos-9B, Qwable-9B | Distilled from Claude traces; Qwythos is "deeply uncensored" | yes / no | no | Skip, mainly for fit: both cards say every answer opens with a think block and needs long outputs (Qwythos recommends 16,384 tokens), while Garlic's API turns thinking off. Licence: weights Apache-2.0, but Qwable's card says the Claude/GPT traces mean "the providers' terms may apply" for commercial use; Qwythos's card says nothing on it. Personal use is not the issue |
| huihui-ai abliterated, DarkGarlic | Refusals removed | yes | yes | No benefit: our prompts never get refused |
| Cloudflare/clef-flash, clairic-flash | 9B with an extra decision/extraction head, no free text | no | yes | Interesting idea (pick from typed options), but needs its own head; won't run through Garlic's chat path |
| glitch401/qwen3.5-9B-terse | 5 edited tensors for about 10% shorter maths answers | — | GGUF only | Can't feed Garlic's converter (it wants safetensors). Shorter replies are cheaper to get with `max_tokens` and the prompt |
| prism-ml/Ternary-Bonsai-2-9B | The same 9B at ternary, 1.86 GiB | — | GGUF | Smaller and lower quality; frees memory we have no use for |
| z-lab/Qwen3.5-9B-DFlash | A 1.3B draft model for faster decoding | — | — | Won't fit beside the 9B (MTP uses 234 MiB; this needs ~0.65 GB) [I] |

## 4. The "heaviest model" question: 1-bit Bonsai-27B

The only model that is clearly bigger and still fits:
- **What it is:** prism-ml/Bonsai-27B-gguf, Apache-2.0. Qwen3.6-27B with every weight reduced to one sign bit plus a scale per 128 weights (1.125 bits per weight). The file is 3.54 GiB [S].
- **Fit:** weights about 3.6 GB once the token table moves to disk, as Garlic already does. Add about 0.13 GB of 4-bit attention cache at 8K, about 0.15 GB of DeltaNet state and about 0.1 GB of buffers: about 4.0 of the 4.5 GB [I].
- **The catch** is in the maker's own scores. The two right-hand columns come from different eval setups, so treat the comparison as indicative:

| Skill [S] | Qwen3.6-27B full precision | **1-bit Bonsai-27B** | Qwen3.5-9B full precision (Qwen's card) |
|---|---|---|---|
| IFEval (instruction following) | 88.91 | **79.11** | 91.5 |
| IFBench | 68.03 | **52.36** | 64.5 |
| MMLU-Redux (knowledge) | 93.42 | **82.75** | 91.1 |
| Maths (avg of 4) | 95.33 | 91.66 | — |

- **What the table says:** squeezing to 1 bit keeps maths and code (the maker's headline) but costs the most on instruction following and knowledge. On those it lands below the 9B that Garlic already runs.
- **Our job is instruction following:** say NOT YET when told, don't invent writers turning, stay inside 3 lines. A heavier model here buys reasoning we don't use and loses the obedience we need [I].
- **The PS4 Pro wouldn't change this:** it adds only 0.19 GB of GPU memory [R]. Ternary Bonsai-27B (5.5–5.9 GB) and Maple (fork, 20B ternary, maths-tuned) were already ruled out.

## 5. What I'd do, in order

1. **Nothing on the PS4 yet.** Stock Garlic 9B is benched and works [M]. The open decision is still hers: add the PS4 profile (`openai_compat`, `phone: true`).
2. **If she wants a better brain on the same box:** run MiMo-V2.6-Distill-Qwen-9B (then Qwen3.8-9B-Distill) on the laptop as a Q4 GGUF through the same 47-minute bench, with thinking off. Convert and fork **only if one beats stock Qwen3.5-9B** on the Mixed minutes, with the margin agreed before the run. Cost if it passes: one Modal run plus a plain build of about a day.
3. **Bonsai-27B:** only as a curiosity. Bench it on the laptop CPU first (3.5 GB download, needs PrismML's llama.cpp fork). Port it only if it beats the 9B on our bench, which its own IFEval says it won't.

## 6. Not verified

- Whether GGUF quants exist for MiMo-Distill or Qwen3.8-9B-Distill (not checked; they can be made with `llama-quantize`).
- The Qwen3.5-9B column comes from Qwen's card; the Bonsai columns come from EvalScope in thinking mode. Different harnesses.
- How many MTP drafts a fine-tune accepts on Garlic (the author: "should work", no number) [R].
- Whether mainline llama.cpp now reads Bonsai's Q1_0 (the card points to PrismML's fork).
- The fit and speed numbers in section 4 are arithmetic, not measured.

## Sources

- github.com/leonardo-alegria/garlic-llm: commits to 19 Nov (none since); issues #4, #9, #16 (author on swapping weights), #17 (fork).
- Hugging Face API, 22 Nov: `?filter=base_model:finetune:Qwen/Qwen3.5-9B` sorted by downloads, likes and trending; the Qwen org listing; config.json of every model in section 3.
- Cards: XiaomiMiMo/MiMo-V2.6-Distill-Qwen-9B, empero-ai/Qwen3.8-9B-Distill, TokenRhythm/NeoHorse-1-9B, allenai/tmax-9b, Cloudflare/clef-flash, Cloudflare/clairic-flash, glitch401/qwen3.5-9B-terse, bemor187/darkgarlic-llm-ps4, prism-ml/Bonsai-27B-gguf, prism-ml/Ternary-Bonsai-2-27B-gguf, Qwen/Qwen3.5-9B, Qwen/Qwen3.6-27B.
