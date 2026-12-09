# Three small models earn the next bench

The short answer: **no small model clearly beats NVIDIA's Dory 1.0 4B on instruction following, but three match it at half the size or less, and all of them beat Gemma 4 E4B on paper.** Those three are IBM's **Granite 4.2 3B**, KRAFTON's **Raon-1 nano** and Liquid's **LFM3-1.7B**. Each scores about 73–76 on IFBench, the hard instruction test, in its maker's table. Gemma 4 E4B scores 28–45 in every table that lists it. The top three to bench next are **Granite 4.2 3B** (laptop and phone; the only one with a clean, documented "thinking off" mode), **Raon-1 nano** (the best published score for sticking to a given document, and it ships a phone bundle), and **wflying's Qwen3.5-9B RL-IF** fine-tune for the PS4 (the only same-shape 9B with a measured thinking-off gain), run side by side with **bfdxy's hallucination-unlearn 9B**. Two warnings shape every table below. First, nearly every score is the maker's own, and makers' tables disagree badly: the same Qwen3.5-4B scores 59.2 on IFBench in Qwen's table and 38.2 in Liquid's. Second, almost every score was taken with thinking on, and your job runs with thinking off. Where anyone measured both, the thinking-off score was far lower: stock Qwen3.5-9B fell from 64.5 to 33.6. So the model list tells you what to test. It does not tell you who wins. The surest way to stop wrong numbers does not depend on the model at all: force the opening words into the reply yourself, restrict which numbers the model is allowed to write, and have code check every number before it reaches the screen.

A few terms, once. **IFBench** is a hard test of following exact instructions (word limits, required words, fixed formats). Its easier sibling **IFEval** is now so easy that most models score about 90, so IFBench is the number that separates them. **Thinking** means the model writes hidden working before it answers. It helps scores but costs time, so your setup keeps it off. **Vendor** means the model's maker ran the test. **Independent** means someone else did. A **GGUF** is the file format llama.cpp loads, and **Q4_K_M** or **Q4_0** is how hard it has been compressed (about 4 bits per weight).

## The scoreboards disagree by up to 30 points on the same model

Before any ranking, you need to know how shaky the numbers are. Each maker runs its own test setup, and the same model lands in very different places. The table shows IFBench for the same models in different makers' tables.

| Model | Qwen's table | NVIDIA's table | Liquid's table | OpenBMB's table |
|---|---|---|---|---|
| Qwen3.5-4B | 59.2 | 58.9 (Bolt card) / 53.8 (Dory card) | 38.2 | 59.0 |
| Gemma 4 E4B | — | 42.8 | 44.6 | 28.3 |
| Gemma 4 26B-A4B | — | 77.9 | 47.4 | — |

Sources: [Qwen3.5-4B card](https://huggingface.co/Qwen/Qwen3.5-4B), [Bolt card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB), [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16), [LFM3-1.7B card](https://huggingface.co/LiquidAI/LFM3-1.7B), [LFM2.5-24B card](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B), [MiniCPM5-2B card](https://huggingface.co/openbmb/MiniCPM5-2B).

**The rule that follows: compare models only inside one maker's table, never across tables.** A 30-point gap for Gemma 4 26B-A4B between NVIDIA and Liquid is bigger than the gap between most of the models you are choosing from. Makers also tend to pick setups where their own model shines.

Thinking mode makes this worse. Qwen's headline for Qwen3.5-9B is **IFEval 91.5 / IFBench 64.5**, with thinking on by default. A third party who tested the same model with thinking off got **IFEval 84.3 / IFBench 33.6** ([wflying card](https://huggingface.co/wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC)). That is a different test setup too, so not all of the drop is thinking, but the size of it is a warning. No maker publishes thinking-off IFBench for Granite 4.2, LFM3, MiniCPM5, Raon or Dory. Your own past tests fit this pattern. Models that looked better on paper did not win on your reads.

Independent numbers do exist, but they mostly cover older models. The one fresh, independent board for "summarise only what you were given" is Vectara's hallucination leaderboard, updated 24 Nov 2026. Its share of summaries containing an invented fact puts **Qwen3-8B at 4.8%, Qwen3-4B at 5.7% and Gemma-3-4B at 6.4%** among small models. **Phi-4-mini (23.5%) and the new Ministral 3 3B/8B (24.2% / 21.7%)** are among the worst on the whole board, and Phi-4-mini wrote 420-word summaries where the rule asked for short ones ([Vectara leaderboard](https://github.com/vectara/hallucination-leaderboard)). The same board shows newer "reasoning" generations often doing worse than older plain ones: Qwen3.5-35B-A3B invents in 10.5% of summaries, against 4.8% for Qwen3-8B. None of the newest small models (Qwen3.5-4B/9B, Gemma 4 E2B/E4B, Dory, LFM3, Granite 4.2, Raon) is on it yet.

Artificial Analysis (AA), the main independent tester, runs a different test called AA-Omniscience. It asks general-knowledge questions with no document and punishes guessing. Qwen3.5-9B scored −56 there, with an 82% hallucination rate ([AA, Qwen3.5 small models](https://artificialanalysis.ai/articles/qwen3-5-small-models)). Gemma 4 E4B scored a much better −20 ([AA, Gemma 4](https://artificialanalysis.ai/articles/gemma-4-everything-you-need-to-know)). **This test measures whether a model makes up facts it does not know. It is the wrong test for "copy the numbers I gave you".** That matters for LFM3-1.7B. Liquid's card shows it with the best non-hallucination score of any small model on this test, 92.9, but its accuracy is only 7.1, so it mostly declines to answer ([LFM3 card](https://huggingface.co/LiquidAI/LFM3-1.7B)). On FACTS Grounding, the test that does check faithfulness to a given document, KRAFTON's table gives LFM3-1.7B just **7.6**, against **44.4 for Raon-1 nano** and 40.5 for Gemma 4 E2B ([Raon-1 nano card](https://huggingface.co/KRAFTON/Raon-1-nano)). Same model, opposite verdicts, from two tests that measure different things. A community fine-tune card also hints that LFM3's IFEval may sit near 72 rather than Liquid's 96.7, though its column labels are unclear ([Voltron-1.1 mini card](https://huggingface.co/Akahsizrr/voltron-1.1-mini)).

AA also has independent IFBench scores for a few small models. I could not render AA's table, so these were read from page data and should be checked on artificialanalysis.ai before quoting: Nemotron 3 Nano 4B 58.2, LFM2.5-1.2B 43.8, MiniCPM5-1B 35.2, Ministral 3 3B 26.8, Granite 4.0 Micro 24.8 and Phi-4 Mini 21.1 ([AA page](https://artificialanalysis.ai/models/lfm3-1-7b)). They agree with Vectara on one point: Phi-4-mini and Ministral 3 are out.

## Nothing beats Dory outright; three smaller models tie it

Here is the flag you asked for. The question is whether anything beats Dory 1.0 4B or Gemma 4 E4B on instruction following at a similar size. Each row is from one maker's table, so compare down a single source, not across.

| Model | Size / file | IFBench (maker's table) | Thinking off? | Runs on stock llama.cpp? | Beats Gemma 4 E4B? | Beats Dory? |
|---|---|---|---|---|---|---|
| **Dory 1.0 4B** (NVIDIA, 16 Oct) | 4B looped; Q5_K_M 3.67 GB | 74.3 (1 loop) / 77.9 (2) / 79.0 (4), NVIDIA | Reasoning on in examples | No: PR #30306 still open | Yes | — |
| **Granite 4.2 3B** (IBM, Aug) | 3B; Q4_K_M 2.24 GB | 74.3 (IBM); 73.0 (OpenBMB) | **Yes, documented switch** | Yes | Yes (28.3 in OpenBMB's table) | Ties 1-loop Dory |
| **Raon-1 nano** (KRAFTON, 29 Oct) | 1.5B effective / 3.1B total; Q4_K_M 2.08 GB | 75.9 (KRAFTON) | Maker advises against | Yes (official GGUF) | Yes (Gemma 4 E2B 39.4 there) | Ties 1-loop Dory |
| **LFM3-1.7B** (Liquid, 23 Oct) | 1.7B; Q4_K_M 1.10 GB | 73.0 (Liquid); 73.7 (KRAFTON) | "Can be inconsistent" | Yes, since 27 Oct | Yes (44.6 there) | Ties 1-loop Dory |
| **Granite 4.2 8B** (IBM) | 8B; Q4_K_M 5.35 GB | **79.3** (IBM) | Yes | Yes | Yes | **On paper, yes, but twice the size** |
| MiniCPM5-2B (OpenBMB, Sep) | 2.5B; Q4_K_M 1.56 GB | 66.3 (OpenBMB); 62.1 (Liquid) | Yes, switch | Yes | Yes | No |
| Nemotron 3.5 Bolt E4B (already tested) | 8B total / 4B effective | 63.8 (NVIDIA) | — | Yes | Yes (42.8) | No |
| LFM2.5-8B-A1B (Liquid MoE) | 8.3B / 1.5B active; 2.7–5.3 GB | 56.5 (Liquid) | No, always reasons | Yes | Yes (39.5 there) | No |
| Aion-1.0 2.3B (Microsoft, 18 Nov) | 2.3B; Q4_K_M 1.57 GB | 32.0 (Microsoft) | — | Community GGUF | No | No |

Sources: [Dory card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-BF16), [Dory GGUF](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory1.0-4B-GGUF), [llama.cpp PR #30306](https://github.com/ggml-org/llama.cpp/pull/30306), [Granite 4.2 3B card](https://huggingface.co/ibm-granite/granite-4.2-3b), [Granite 4.2 3B GGUF](https://huggingface.co/ibm-granite/granite-4.2-3b-GGUF), [Granite 4.2 8B card](https://huggingface.co/ibm-granite/granite-4.2-8b), [Raon-1 nano card](https://huggingface.co/KRAFTON/Raon-1-nano), [Raon GGUF](https://huggingface.co/KRAFTON/Raon-1-nano-gguf), [LFM3 card](https://huggingface.co/LiquidAI/LFM3-1.7B), [LFM3 GGUF](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF), [llama.cpp PR #31252](https://github.com/ggml-org/llama.cpp/pull/31252), [MiniCPM5-2B card](https://huggingface.co/openbmb/MiniCPM5-2B), [Bolt card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB), [LFM2.5-8B-A1B card](https://huggingface.co/LiquidAI/LFM2.5-8B-A1B), [Aion card](https://huggingface.co/microsoft/Aion-1.0-Instruct-2.3B).

**Read the table this way.** On paper, Granite 4.2 3B, Raon-1 nano and LFM3-1.7B match Dory's 1-loop score at 1.7–3B, and they run on ordinary llama.cpp today. Dory still needs a special build. Only Granite 4.2 8B scores above Dory's best, and it is twice the size and overflows the laptop's graphics memory. Every one of them beats Gemma 4 E4B, but Gemma's own card lists no IFBench at all ([Gemma 4 E4B card](https://huggingface.co/google/gemma-4-E4B-it)), so its 28–45 come from rivals' tables. None of these scores is independent.

**Granite 4.2 3B is the safest bet for your job, for a reason the scores do not show.** It is the only top scorer with a documented, first-class thinking-off mode, and its IFBench of about 73–74 appears in two makers' tables, IBM's and OpenBMB's, which is the nearest thing here to a second opinion. Its weak spot is tool calling (BFCL v4 52.4) ([Granite 4.2 3B card](https://huggingface.co/ibm-granite/granite-4.2-3b)). Raon-1 nano has the best "stick to the document" score of the group (FACTS Grounding 44.4), but its makers say it "is designed for thinking mode; disabling it is not recommended" ([Raon-1 nano card](https://huggingface.co/KRAFTON/Raon-1-nano)). LFM3-1.7B is the smallest and has the best tool-calling score (BFCL v4 71.4 in Liquid's table), but Liquid warns that switching thinking off "can be inconsistent". Add its 7.6 on FACTS Grounding, and LFM3 is a model to test, not to trust.

Bolt E4B, which you have already tested, still leads one thing that matters to you. In NVIDIA's table it is the best at keeping answers short (Brevity Benchmark 82.5 vs 80.0 for Gemma 4 E4B) and at obeying the system prompt over the user's text (IHEval 84.8 vs 67.0) ([Bolt card](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E4B-4GB)). Do not drop it from the bench just because newer models post higher IFBench.

## Per-device shortlists

All three lists rank by what your job needs: obeying the forced opening words with thinking off, then not inventing, then brevity, then tool calls. Fit and speed figures marked "estimate" were not measured on your hardware.

### PS4 Slim, Garlic 1.21: only same-shape Qwen3.5-9B files

Garlic's checker is stricter than "same size". It wants Qwen3.5-9B's exact layer pattern, head counts and position settings, untied embeddings, BF16/F16/F32 tensors, and sharded safetensors with a `model.safetensors.index.json` file ([Garlic checkpoint.py](https://github.com/leonardo-alegria/garlic-llm/blob/main/pc/checkpoint.py)). A single-file model only needs a hand-written index file. That is presumably how the empero Qwen3.8 distill was loaded. A changed attention or position design cannot be fixed. There is also a speed catch. Garlic runs at about **21 tok/s without the speed-up (MTP) head and 31–39 with it**. A fine-tune that carries no head falls back to Garlic's built-in one, which "may get fewer drafted tokens accepted" ([Garlic issue #16](https://github.com/leonardo-alegria/garlic-llm/issues/16)). Most fine-tunes copied Qwen's stock head unchanged. Lightly trained ones should keep near-stock speed; heavily retrained ones will drift toward 21 tok/s (my inference).

| Rank | Model | Why | Risk | Loads as-is? |
|---|---|---|---|---|
| 1 | **wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC** (12 Oct) | Trained for instruction following **with thinking off**. Maker's thinking-off scores: IFEval 91.7 vs 84.3 stock, **IFBench 59.3 vs 33.6 stock** | Unknown individual, 0 likes, maker's eval only. Heavy retraining, so expect lower MTP speed | Yes (index + full MTP head) |
| 2 | **bfdxy/Qwen3.5-9B-hallucination-unlearn**, -iarpa-QA or -ragtruth (23–24 Nov) | Trained with thinking off to stop invented spans in summaries. Maker's judge: RAGTruth 22.7% → **1.3%** of summaries with an invented sentence; IARPA QA 41.1% → **4.7%** | Cites **fewer numbers** (0.73x on IARPA), which could mean dropped numbers in your reads. Best checkpoint picked on the same test set, so "somewhat optimistic" | Yes; MTP head "the original's, untouched" |
| 3 | **Stock Qwen3.5-9B** | Your baseline | Weak thinking-off IF by third-party test | Built in |
| 4 | occ-ai/Qwen3.5-9B-Unloop (12 Nov) | Only if you ever turn thinking on: IFBench 63.5 vs 62.1 with 39% fewer tokens | Thinking-on numbers only | Yes; official GGUF |
| 5 | TokenRhythm/NeoHorse-1-9B (Sep) | Best tool-calling gain (BFCL v4 +2.6) | IF flat; no MTP head, so about 21 tok/s | Yes |
| — | Drop: MiMo-V2.6-Distill and Qwen3.8-9B-Distill (agent/reasoning tunes with no IF evidence; the second already lost to stock in your test), Smaug-Humanizer (raises factual slips to 30% of texts), LUMI v08 (IFEval down 10 points), Qwythos, Mallard, jeeves (fail the shape check) | | | |

Sources: [wflying card](https://huggingface.co/wflying/Qwen3.5-9B-RL-IF-MATH-LOGIC), [bfdxy card](https://huggingface.co/bfdxy/Qwen3.5-9B-hallucination-unlearn), [bfdxy ragtruth](https://huggingface.co/bfdxy/Qwen3.5-9B-hallucination-unlearn-ragtruth-reccon-labeled), [bfdxy iarpa](https://huggingface.co/bfdxy/Qwen3.5-9B-hallucination-unlearn-iarpa-QA), [Unloop card](https://huggingface.co/occ-ai/Qwen3.5-9B-Unloop), [NeoHorse card](https://huggingface.co/TokenRhythm/NeoHorse-1-9B), [Smaug-Humanizer](https://huggingface.co/abacusai/Smaug-Humanizer-Dial), [LUMI v08](https://huggingface.co/BH-Language-AI/bs-qwen35-9b-agent-nonthink-v08-merged).

wflying's IFBench jump of +25.8 points is large enough to be suspicious, and nobody has repeated it. Before converting either fine-tune for the console, make a GGUF of each on the laptop and run your reads there. It will be slow, because a 9B overflows the 1650. But you only need the scores, not the speed. No one has posted console speeds for any fine-tune yet.

### Laptop, GTX 1650 4 GB + 7.3 GB RAM, llama.cpp

Everything up to about 3 GB fits fully on the graphics card, which leaves system RAM free. That removes the memory starvation Inkling causes today.

| Rank | Model | File | Why | Watch for |
|---|---|---|---|---|
| 1 | **Granite 4.2 3B** | Q4_K_M 2.24 GB | IFBench 73–74 in two makers' tables; clean thinking-off; Apache licence | Tool calling only middling |
| 2 | **Raon-1 nano** | Q4_K_M 2.08 GB | IFBench 75.9 and best FACTS Grounding (44.4); MTP variant +0.07 GB | Built for thinking on; quality with it off unpublished |
| 3 | **LFM3-1.7B** | Q4_K_M 1.10 GB | Smallest and fastest; best tool calling; maker suggests temperature 0.1 | Thinking-off "inconsistent"; FACTS 7.6; custom licence |
| 4 | MiniCPM5-2B | Q4_K_M 1.56 GB | IFBench 62–66; good tool calling | Set `min_p=0` to avoid loops; tool-call parser fix still open (PR #32746) |
| 5 | Granite 4.2 8B | Q4_K_M 5.35 GB | Highest maker IFBench here (79.3) | Overflows 4 GB VRAM; needs about 1.5–2 GB of RAM you may not have free (estimate) |
| 6 | Dory 1.0 4B | Q5_K_M 3.67 GB | Highest IFBench of the 4B class | Needs a fork build; very tight on 4 GB; reasoning on. Wait for the merge, or for Dory 1.5 (PR #32766, draft) |
| 7 | LFM2.5-8B-A1B (MoE) | IQ3_XXS 3.27 GB to Q4_K_M 5.32 GB | Inkling-class size cut in half; probably 30–60 tok/s (estimate) | Always reasons, which costs time on every read |
| Keep | Inkling 2 Mini | 6.9 GB | Your quality reference | ~55 s/read; open llama.cpp PRs #32777, #33058 and #33130 target its exact memory-placement problem |
| Drop | Aion 2.3B, Phi-4-mini, Ministral 3 3B, SmolLM3, EXAONE 4 1.2B, Qwen3.5-2B | | Low IFBench or high invention rates | |

Sources: [Granite 4.2 3B GGUF](https://huggingface.co/ibm-granite/granite-4.2-3b-GGUF), [Granite 4.2 8B GGUF](https://huggingface.co/ibm-granite/granite-4.2-8b-GGUF), [Raon GGUF](https://huggingface.co/KRAFTON/Raon-1-nano-gguf), [LFM3 GGUF](https://huggingface.co/LiquidAI/LFM3-1.7B-GGUF), [MiniCPM5 GGUF](https://huggingface.co/openbmb/MiniCPM5-2B-GGUF), [PR #32746](https://github.com/ggml-org/llama.cpp/pull/32746), [PR #32766](https://github.com/ggml-org/llama.cpp/pull/32766), [unsloth LFM2.5-8B-A1B GGUF](https://huggingface.co/unsloth/LFM2.5-8B-A1B-GGUF), [PR #32777](https://github.com/ggml-org/llama.cpp/pull/32777), [PR #33058](https://github.com/ggml-org/llama.cpp/pull/33058), [PR #33130](https://github.com/ggml-org/llama.cpp/pull/33130).

Two notes on compression. Instruction following is the first skill to slip when a model is squeezed hard. In one maker-run 27B test, IFEval held almost flat down to about 2.3 bits per weight, while IFBench lost 3–6 points below 2.75 bits for ordinary compression ([Ternary Bonsai 2.5 card](https://huggingface.co/prism-ml/Ternary-Bonsai-2.5-27B-GGUF)). On an 8B model, the Q3_K_S format cost 5 IFEval points while Q4 formats did not ([arXiv 2601.14277](https://arxiv.org/html/2601.14277v1)). These small models are small enough to keep at Q4, so do not go lower. Also, bigger mixture-of-experts models with a proper thinking-off switch exist, such as Nemotron 3.5 Lightning, but its smallest official file is 18.9 GB ([GGUF](https://huggingface.co/ggml-org/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF)). Every other strong one is 10 GB or more. None fits this laptop sensibly.

### Galaxy Z Fold 4: PrivateLM on LiteRT-LM 0.12, or llama.cpp on the processor

The blunt fact: **none of the new models loads on LiteRT-LM 0.12.** Their phone files were built for newer versions. LFM3-1.7B needs 0.18.1; MiniCPM5-2B needs 0.18 (int4) or 0.16 (int8); Dory and Bolt were built on 0.18; Qwen3.5-2B/4B need 0.15 or newer. No phone file exists for Granite 4.2 or Aion ([litert-community listing](https://huggingface.co/litert-community); [LFM3 LiteRT](https://huggingface.co/litert-community/LFM3-1.7B-LiteRT); [MiniCPM5 LiteRT](https://huggingface.co/litert-community/MiniCPM5-2B); [Dory LiteRT](https://huggingface.co/litert-community/NVIDIA-Nemotron-Labs-Dory1.0-4B)). LiteRT-LM itself has moved on to 0.20 ([releases](https://github.com/google-ai-edge/LiteRT-LM/releases)). Raon-1 nano ships its own LiteRT-LM bundle, which answers with thinking off ([Raon card](https://huggingface.co/KRAFTON/Raon-1-nano)), but the notes do not say which runtime version it needs.

| Path | Rank | Model | Why / caveat |
|---|---|---|---|
| PrivateLM GPU as-is (0.12) | 1 | Gemma 4 E4B / E2B (current) | Loads today; known stray-digit problem, so the number check below is a must |
| | 2 | Qwen3-4B-Instruct-2507 | No thinking mode at all; best irrelevance score in its class on BFCL (84.9%, independent). Its phone file was measured on 0.13.1, so it may not load on 0.12 |
| | 3 | Raon-1 nano LiteRT bundle | Worth one load attempt; runtime version not confirmed |
| If PrivateLM's runtime can move to 0.18.1 or newer | 1 | LFM3-1.7B int4 (1.44 GB) | Maker figure 15.1 tok/s on a Pixel 8a GPU |
| | 2 | MiniCPM5-2B int4 (1.55 GB) | Int8 file (2.55 GB) needs only 0.16 |
| | 3 | Dory int4 (2.4 GB) | 11.1 tok/s at 2 loops on a Galaxy S26 GPU (maker figure); a newer chip than yours |
| llama.cpp on the processor (Termux) | 1 | Granite 4.2 3B Q4_0 | Clean thinking-off; no phone file needed |
| | 2 | Raon-1 nano Q4_0 | Best document-faithfulness score |
| | 3 | LFM3-1.7B Q4_0 | Lightest; likely fastest |

Sources: [Qwen3-4B-Instruct-2507 LiteRT](https://huggingface.co/litert-community/Qwen3-4B-Instruct-2507), [BFCL data](https://gorilla.cs.berkeley.edu/data_overall.csv), [LFM3 LiteRT](https://huggingface.co/litert-community/LFM3-1.7B-LiteRT), [Dory LiteRT](https://huggingface.co/litert-community/NVIDIA-Nemotron-Labs-Dory1.0-4B).

No one has measured any of these on your phone's chip (Snapdragon 8+ Gen 1). The nearest independent anchor is Qwen3.5-2B at **15.0 tok/s on this chip's processor with Q4_0 files and 4 threads, against 2.68 tok/s on its graphics chip** ([np2-llm-bench](https://github.com/xiziphus/np2-llm-bench)). So on the llama.cpp path, use Q4_0 files and 4 threads, and expect a 2–3B model to land near that figure (estimate).

## The top three to bench next

| # | Model | Device(s) | Why it earns a slot |
|---|---|---|---|
| 1 | **Granite 4.2 3B** | Laptop GPU; phone via llama.cpp | The only top-tier IFBench score (73–74) that two makers agree on, plus a documented thinking-off mode and an Apache licence. Most likely to obey "NOT YET A TURN" with thinking off, though no one has measured that |
| 2 | **Raon-1 nano** | Laptop GPU; phone (LiteRT bundle or llama.cpp) | The only new small model that leads on sticking to a given document (FACTS Grounding 44.4 vs 40.5 for Gemma 4 E2B), plus IFBench 75.9. Its open question is quality with thinking off |
| 3 | **wflying RL-IF 9B, run beside bfdxy hallucination-unlearn 9B** | Test as GGUF on the laptop, then convert the winner for the PS4 | The only PS4-legal files aimed squarely at your two failure modes: rule-following with thinking off, and invented facts in summaries |

LFM3-1.7B is the runner-up. It is tiny and fast, but it has two red flags: unreliable thinking-off and a 7.6 grounding score. Dory waits until llama.cpp merges its support.

Use one test for all of them, built once from your own data. Take 30–50 real code-built reads, each with a known correct restatement. Run each model at the exact file and compression you would deploy, with thinking off and temperature 0. Count four things: replies that do not start with the forced opening words, any number in the reply that does not appear exactly in the read, replies longer than 3 lines, and seconds to the full answer. Gemma 4 E4B and stock Qwen3.5-9B are the yardsticks. A newcomer earns a place only if it beats them on the first two counts.

## Stop wrong numbers in code, not by choosing a model

No study has measured how well small models copy numbers word for word, so no model choice can promise clean digits. What the research does show fits your "24,8889"-type errors. Language models handle numbers digit by digit, like text, so their mistakes look like a misspelled number (an extra or duplicated digit) rather than a nearby value ([arXiv 2410.11781](https://arxiv.org/pdf/2410.11781)). A second paper traces part of the bias to a few digit-specific parts of the model ([arXiv 2506.01734](https://arxiv.org/html/2506.01734v2)). The fix is to stop the model from writing numbers freely. Here are the practical tools, strongest first.

| Method | What it does | Evidence | Where it works |
|---|---|---|---|
| **Force the reply prefix** | Your code writes "NOT YET A TURN" as the start of the model's reply; the model only continues it | Makes the opener certain rather than hoped for; no measured study on small models (gap) | Any engine that lets you pre-fill the assistant turn (llama.cpp raw completion does) |
| **Grammar-constrained decoding** | A llama.cpp GBNF grammar that allows numbers only from a list of the exact numbers in this read | Grammar-constrained generation gave clearly better exact match and truthfulness in grounded dialogue ([arXiv 2209.07800](https://arxiv.org/pdf/2209.07800)). It makes a stray digit impossible, not just unlikely | llama.cpp on the laptop and phone. Garlic and LiteRT: not known to support it |
| **Temperature 0** | Always picks the model's top word | Standard; removes random slips | Everywhere |
| **Code check of every number** | Every number in the reply must appear exactly in the read; if not, retry once or fall back to the code's own template line | Cheaper and stricter than any checker model (my inference) | Everywhere; your tool already owns the read |
| **Checker model** | A second small model judges whether each line is backed by the read | PrismVerify-9B, a same-shape Qwen3.5-9B tuned to answer FAITHFUL / UNSUPPORTED / CONTRADICTION, scores RAGTruth F1 0.80 vs 0.70 stock, with a GGUF available ([card](https://huggingface.co/flintglass/PrismVerify-9B)). Small open checkers HHEM-2.1-Open and MiniCheck also exist ([Vectara](https://github.com/vectara/hallucination-leaderboard); [MiniCheck](https://arxiv.org/pdf/2404.10774)) | Laptop. Best for wrong claims in words, such as "buyers" vs "sellers" |

Two cautions apply. First, a checker model judges meaning, so it may well pass "24,8889" as matching "24,889" (my inference). Use it for wording, never instead of the code check. Second, the code check catches a wrong number but not a dropped one. The bfdxy models, for example, cite fewer numbers. If certain numbers must always appear, check that they are present too.

For optional tool calls, two points from the notes. First, a model that knows when *not* to call a tool matters more than one that handles long tool chains. On Berkeley's independent tool-calling board, Qwen3-4B-Instruct-2507 correctly skipped irrelevant tools 84.9% of the time and Qwen3-8B 79.1%, while Llama 3.2 3B managed only 52% ([BFCL data](https://gorilla.cs.berkeley.edu/data_overall.csv)). Second, an August 2026 paper found small models call tools more reliably when the call is framed as a plain instruction to emit fixed JSON than when they use their built-in tool mode, and the gain held up under heavy compression ([arXiv 2608.22472](https://arxiv.org/abs/2608.22472)). That fits neatly with the grammar idea: one grammar can cover both the read and the JSON.

## Conclusion

The new thing this round is that the size-for-quality trade has flipped. A year ago, beating a 4B meant going bigger. Now 2–3B models from IBM, KRAFTON and Liquid claim Dory-level instruction following, fit fully on the laptop's graphics card, and could free the RAM that Inkling now eats. But that claim rests entirely on makers' tables, taken with thinking on. The one case with both numbers, stock Qwen3.5-9B, lost about half its IFBench score with thinking off. So treat every "beats Gemma" in this report as "worth testing", not "better". Your own read test is the only judge that runs in your mode.

The deeper point is that model choice is the weaker of your two levers. A forced prefix makes the opening words certain. A number grammar on llama.cpp makes stray digits impossible. A code check catches whatever slips through on Garlic and LiteRT, where grammars are not known to work. With those in place, the job of the model shrinks to choosing good words around fixed facts. That is the job the smallest, fastest model on each device can do, and it lowers the stakes of picking wrong.
