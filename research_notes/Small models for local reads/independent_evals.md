# Independent cross-model evidence: small open-weight LLMs for faithful restatement, instruction following and tool calling (as of 1 Dec 2026)

Scope note: "small" = under ~10B total, or small-active MoE (~3-4B active). Independent = run by a party other than the model vendor (Vectara, Berkeley/Gorilla, Artificial Analysis). Aggregators (llm-stats, BenchLM, aireleasetracker) mostly republish vendor model-card numbers and are marked as such.

## 1. Faithfulness / low hallucination when summarising given facts

### Takeaway
The only fresh, independent, small-model-heavy board is Vectara HHEM (updated 24 Nov 2026). Among small open models, Qwen3-8B (4.8%) and Qwen3-4B (5.7%) are the best measured, with Gemma-3-4B (6.4%) and old Ministral 3B/8B (2410, ~7.3-7.4%) next; Phi-4-mini (23.5%) and the new Ministral 3 3B/8B (2512, 24.2% / 21.7%) are among the worst on the whole board. None of the newest small models the team cares about (Qwen3.5-4B/9B, Gemma 4 E2B/E4B, Dory, LFM2.5, Granite 4 micro/tiny) appear on it yet.

### Cited Findings
- Vectara Hallucination Leaderboard, "Last updated on November 24, 2026", scored by HHEM-2.3 (commercial judge); ~7,700 non-public articles (50 to 24K words); temperature 0; summarise "using only the information in the given passage" — [Vectara README](https://github.com/vectara/hallucination-leaderboard)
- Small/small-active rows on that snapshot (hallucination rate / answer rate / avg summary words) — [Vectara README](https://github.com/vectara/hallucination-leaderboard):
  - qwen/qwen3-8b 4.8% / 99.9% / 83.6
  - google/gemma-4-26b-a4b-it (4B active MoE) 5.2% / 99.8% / 67.1
  - qwen/qwen3-4b 5.7% / 99.9% / 104.7
  - google/gemma-3-4b-it 6.4% / 67.3% (refuses a third of docs) / 77.4
  - mistralai/ministral-3b-2410 7.3% ; ministral-8b-2410 7.4% (long summaries, 168-196 words)
  - CohereLabs/c4ai-aya-expanse-8b 9.5% / 77.5%
  - nvidia/Nemotron-3-Nano-30B-A3B 9.6%
  - qwen/qwen3-next-80b-a3b-thinking 9.3%; qwen/qwen3.5-35b-a3b 10.5%
  - ibm-granite/granite-3.3-8b-instruct 10.6%
  - mistralai/ministral-3-8b-2512 21.7%; ministral-3-3b-2512 24.2% (answer rate 74.3%)
  - microsoft/Phi-4-mini-instruct 23.5% (avg summary 420 words, i.e. ignores the length rule)
  - For scale: larger references — microsoft/Phi-4 (14B) 3.7%, gemma-3-12b 4.4%, ibm-granite/granite-4.0-h-small (32B MoE) 5.2%, gpt-oss-120b 14.2%, claude-opus-5-5 9.9%. Leader antgroup/finix_s1_32b 1.8%.
- Observation from the same table: newer/"reasoning" generations often score worse than older dense instruct models (Qwen3.5-35B-A3B 10.5% vs Qwen3-8B 4.8%; Ministral 3 2512 ~22-24% vs Ministral 2410 ~7%) — [Vectara README](https://github.com/vectara/hallucination-leaderboard)
- Vectara has moved to a new, harder dataset; the previous-dataset board is archived on the `hhem-2.3-old-dataset` branch, so older press numbers (e.g. sub-2% rates) are not comparable — [Vectara README](https://github.com/vectara/hallucination-leaderboard); [Vectara blog](https://vectara.com/blog/introducing-the-next-generation-of-vectaras-hallucination-leaderboard)
- Artificial Analysis AA-Omniscience (closed-book knowledge + hallucination, NOT grounded summarisation; scored -100..100, penalises wrong answers vs abstaining): Qwen3.5-9B -56 (82% hallucination rate, 14.7% accuracy), Qwen3.5-4B -57 (80% hallucination, 12.8% accuracy), Qwen3-4B-2507 -61 (84%, 12.7%) — [AA, Qwen3.5 small models, 5 Mar 2026](https://artificialanalysis.ai/articles/qwen3-5-small-models)
- AA-Omniscience: Gemma 4 E4B -20, Gemma 4 E2B -24; AA says the small Gemma 4 models score better than larger Gemma 4 variants (31B: -45) — [AA, Gemma 4, 6 Apr 2026](https://artificialanalysis.ai/articles/gemma-4-everything-you-need-to-know)
- Google FACTS Grounding (grounded long-form answers to a given document) now lives inside the FACTS Leaderboard suite with FACTS Grounding v2 (paper submitted 11 Dec 2025, NeurIPS 2026 poster); live board on Kaggle — [arXiv 2512.10791](https://arxiv.org/abs/2512.10791v1); [NeurIPS 2026 poster](https://neurips.cc/virtual/2026/poster/139445). I could not retrieve small-model rows from it (see Gaps).
- FaithJudge (Vectara's LLM-judge successor work, EMNLP 2025 industry) reports e.g. Mistral-Small-24B at 17.03% — mid-size only in what I found — [arXiv 2505.04847](https://arxiv.org/html/2505.04847v2)

### Inferences
- AA-Omniscience measures whether a model invents facts it does not know; it is the wrong proxy for "restate the numbers I gave you". Qwen3.5's poor Omniscience (-56) does not contradict Qwen3's good HHEM; the two boards test different things. For this job, HHEM-style grounded summarisation is the closer proxy.
- Gemma 4 E4B's much better Omniscience score (-20 vs Qwen3.5-9B -56) suggests it abstains more readily rather than guessing — a useful trait for "don't invent", but unverified on grounded tasks.
- Phi-4-mini and Ministral 3 (2512) are independently shown to over-write (420-word summaries vs a 20% length rule) and hallucinate ~1 in 4 summaries; strong evidence to drop them for this job.
- Older dense instruct models (Qwen3-4B/8B non-3.5) are the independently best-measured small restaters as of this snapshot; the newer generations have no grounded-faithfulness numbers yet, so any choice of them rests on your own bench.

### Gaps
- No independent grounded-faithfulness number found for: Qwen3.5-4B/9B, Qwen3.6/3.8 small, Gemma 4 E2B/E4B, Nemotron Labs Dory 1.0 4B, LFM2.5/3, MiniCPM, SmolLM3, Llama 3.2 3B, EXAONE 4 1.2B, Granite 4 micro/tiny, gpt-oss-20b, Qwen3 30B-A3B, MiMo-V2.6-Distill-Qwen-9B, Qwen3.5-9B-Unloop, NeoHorse-1-9B.
- Kaggle FACTS v2 small-model rows not retrieved (page is JS-rendered; aggregator copy garbled). Galileo Hallucination Index, LMArena small-model ranks, and tau-bench small-model rows were not reached within the call budget.

## 2. Instruction following (IFBench / IFEval)

### Takeaway
No independent IFBench numbers were found for the target small models. Artificial Analysis runs Ai2's IFBench, but its public small-model articles and pages did not expose IFBench values for Qwen3.5-4B/9B or Gemma 4 E2B/E4B. Everything else found is vendor-reported via aggregators. Treat all small-model IF claims as unverified.

### Cited Findings
- Ai2 states Artificial Analysis uses Ai2's open IFBench (58 verifiable out-of-domain constraints) in its own evaluations — [Ai2 blog](https://allenai.org/blog/ifbench-artificial-analysis); [BenchLM IFBench](https://benchlm.ai/benchmarks/ifbench)
- AA Intelligence Index (composite, independent): Qwen3.5-9B 32, Qwen3.5-4B 27, Qwen3.5-2B 16, Qwen3.5-0.8B 9, Qwen3-4B-2507 18, Falcon-H1R-7B 16, Nemotron Nano 9B V2 15 (all reasoning variants) — [AA, 5 Mar 2026](https://artificialanalysis.ai/articles/qwen3-5-small-models)
- AA Intelligence Index: Gemma 4 E4B 19, E2B 15 — [AA, 6 Apr 2026](https://artificialanalysis.ai/articles/gemma-4-everything-you-need-to-know); BUT the live Gemma 4 E4B model page shows Intelligence Index 5 (reasoning variant, rank 12 of 15 in its class, median 11), 17.5M output tokens — [AA model page, fetched 1 Dec 2026](https://artificialanalysis.ai/models/gemma-4-e4b). Likely an index-version rescale; not explained on the page — treat as conflicting.
- AA small-active MoE tier (Intelligence Index, 13 Apr 2026): Qwen3.5-35B-A3B 37, Gemma 4 26B-A4B 31, GLM-4.7-Flash 30, Nemotron Cascade 2 30B-A3B 28, gpt-oss-20B (high) ~24, Nemotron 3 Nano 30B-A3B ~24 — [AA sub-32B article](https://artificialanalysis.ai/articles/sub-32b-open-weights)
- AA IFBench at larger size only: Gemma 4 31B 76% vs Qwen3.5-27B 76% — [AA, Gemma 4](https://artificialanalysis.ai/articles/gemma-4-everything-you-need-to-know)
- Aggregator (mostly self-reported) IFBench small rows, BenchLM snapshot 15 Sep 2026: Agents-A1-4B 69.1%, MiniCPM5-2B 66.3%, LFM2.5-8B-A1B 56.5%, LFM2.5-VL-3B 25.8% — [BenchLM](https://benchlm.ai/benchmarks/ifbench)
- Nemotron Labs Dory 1.0 4B (NVIDIA, released 16 Oct 2026, 256k ctx, OpenMDW licence): IFBench 77.94%, GPQA Diamond 72.41%, SWE-bench Verified 59.5% (or 61.8 with 4 "loops", 50.3 with 1) — all VENDOR-reported; one review notes "no independent evaluation exists at time of publication" — [llm-stats Dory](https://llm-stats.com/models/nemotron-labs-dory-1.0-4b); [aireleasetracker](https://aireleasetracker.com/md/model/nvidia/nemotron-labs-dory-1.0-4b); [techjacksolutions review](https://techjacksolutions.com/?p=98030)

### Inferences
- A 4B model claiming 77.9% IFBench would sit level with Gemma 4 31B / Qwen3.5-27B on AA's independent run (76%). That gap between claim and size is exactly the pattern that over-claimed on the team's own bench; Dory should be benched locally before trust.
- IFBench/IFEval test verifiable format constraints (word counts, keywords, casing). "Start with these exact words" is closer to such constraints than to free reasoning, but a forced prefix can be enforced in the prompt (prefill) rather than relied on from the model — see section 4.

### Gaps
- Independent IFBench/IFEval scores for every model on the target list. AA model pages for Qwen3.5-4B/9B were not fetched (call budget); AA's API needs a key.

## 3. Tool / function calling (BFCL v4)

### Takeaway
BFCL v4 (Berkeley, last updated 2026-04-12, 109 rows) has NOT added Qwen3.5, Gemma 4, LFM2.5, Granite 4 (except 350m) or gpt-oss. Among small models it does have, the specialised Salesforce xLAM-2-8b (46.68%) and -3b (41.22%) beat general models; Qwen3-8B (FC) 42.57% and Qwen3-4B-Instruct-2507 (FC) 35.68% are the best general small models; Llama 3.2 3B (21.95%), Gemma-3-4B (19.62%) and Ministral-8B-2410 (11.10%) are poor.

### Cited Findings
- BFCL v4 page "Last Updated: 2026-04-12"; overall top: Claude-Opus-4-5 (FC) 77.47%, Claude-Sonnet-4-5 73.24%, Gemini-3-Pro-Preview 72.51% — [BFCL leaderboard](https://gorilla.cs.berkeley.edu/leaderboard.html); data from [data_overall.csv](https://gorilla.cs.berkeley.edu/data_overall.csv)
- Small rows (rank, overall, multi-turn, relevance, irrelevance) — [BFCL data_overall.csv](https://gorilla.cs.berkeley.edu/data_overall.csv):
  - 34 xLAM-2-8b-fc-r (FC) 46.68% | MT 70.00% | rel 87.50% | irrel 63.28%
  - 39 Qwen3-8B (FC) 42.57% | MT 41.75% | rel 93.75% | irrel 79.07%
  - 41 Qwen3-30B-A3B-Instruct-2507 (FC) 41.39% | MT 30.00%
  - 42 xLAM-2-3b-fc-r (FC) 41.22% | MT 58.38%
  - 44 Qwen3-8B (Prompt) 40.43%
  - 54 Qwen3-4B-Instruct-2507 (FC) 35.68% | MT 22.12% | irrel 84.93%
  - 64 Hammer2.1-7b 31.67%; 65 xLAM-2-1b 30.44%; 71 Qwen3-1.7B 28.41%
  - 81/83 Granite-3.1/3.2-8B ~27%; 86 MiniCPM3-4B-FC 25.55%
  - 98 Llama-3.2-3B-Instruct (FC) 21.95% | irrel 52.06%
  - 101 Gemma-3-4b-it (Prompt) 19.62%; 103 Granite-4.0-350m 18.98%
  - 105 Ministral-8B-Instruct-2410 (FC) 11.10% (0% multi-turn)
- Self-reported BFCL v4 for Qwen3.5-4B: an HF fine-tune author measured base Qwen3.5-4B at 87.3% on a 458-item subset (non-official harness, not comparable to the 109-row board) — [tooltuned-qwen-3.5-4b](https://huggingface.co/sukhrobnurali/tooltuned-qwen-3.5-4b)
- Aggregator BFCL v4 (BenchLM, Jun 2026): LFM2.5-8B-A1B 49.7%, ZAYA1-8B 39.2% — source/harness unclear — [BenchLM BFCL v4](https://www.benchlm.ai/benchmarks/bfclV4)
- Research: "Small Reasoning Models are Instruction Followers in Function Calling" (Taheri et al., arXiv 2608.22472, 23 Aug 2026) — LLMs call functions better when framed as plain instruction following than in native tool-call mode; proposed IFFC (hand the tool-call step to a small dedicated model in instruction format) beat native and prompt-based FC, with biggest gains on reasoning models, and held up under aggressive quantization — [arXiv 2608.22472](https://arxiv.org/abs/2608.22472)

### Inferences
- For an optional, simple tool call, irrelevance detection (not calling a tool when none fits) matters more than multi-turn. Qwen3-4B-2507 (84.9%) and Qwen3-8B (79.1%) are good there; xLAM (~63%) and Llama 3.2 3B (52%) over-call.
- IFFC result suggests: if tool calling is wanted, have the model emit a constrained JSON instruction rather than use native tool-call templates — this also pairs naturally with a GBNF grammar.

### Gaps
- No independent BFCL rows for Qwen3.5/3.6/3.8, Gemma 4, LFM2.5/3, Granite 4 micro/tiny, gpt-oss-20b, Phi-4-mini, SmolLM3, EXAONE 4, Dory. tau-bench / tau2 small-model rows not found.

## 4. Number-copying fidelity and prompting/decoding methods that help

### Takeaway
No paper found directly measures small models' verbatim number copying in summaries (the "24,8889f" failure). Adjacent research says number errors are string-like (digit-level) rather than value-like, and that verifier-guided or grammar-constrained decoding measurably improves faithfulness. The robust engineering answer is to not let the model emit numbers freely: constrain or post-check them in code.

### Cited Findings
- LLMs represent numbers digit-wise in base 10; their numeric errors have high string-similarity to the right answer rather than being numerically close, across models with different number tokenizations — [arXiv 2410.11781](https://arxiv.org/pdf/2410.11781). Consistent with a stray/duplicated-digit failure.
- "Benford's Curse": skewed digit frequencies in pretraining bias generation toward small leading digits; traced to a small set of digit-selective neurons; pruning them partly reduces numerical hallucination — [arXiv 2506.01734](https://arxiv.org/html/2506.01734v2)
- Financial-report summarisation study (COLM 2024) built a taxonomy of numeric hallucination; smaller models (GPT-3.5 era) tended to avoid specific numbers; larger models' numeric hallucination ~4-6.5% — [arXiv 2404.06162](https://arxiv.org/pdf/2404.06162)
- TWEAK: verify candidate continuations against input facts at each decoding step with an NLI verifier, demote hallucinated ones; decoding-only, any generator, no retraining — [arXiv 2311.09467](https://arxiv.org/html/2311.09467v2)
- Grammar (QCFG)-constrained decoding gave significantly better exact match and truthfulness than unconstrained decoding in grounded dialogue generation — [arXiv 2209.07800](https://arxiv.org/pdf/2209.07800)
- Confident decoding for faithful data-to-text — [arXiv 1910.08684](https://arxiv.org/pdf/1910.08684)
- TrueBrief: preference optimisation on synthetic hallucination-injected data raises small-LLM summarisation faithfulness — [arXiv 2601.04212](https://arxiv.org/html/2601.04212v1)
- Small checker models exist: HHEM-2.1-Open (open, on HF/Kaggle) and MiniCheck (efficient fact-checking against grounding documents) — [Vectara README](https://github.com/vectara/hallucination-leaderboard); [MiniCheck arXiv 2404.10774](https://arxiv.org/pdf/2404.10774)
- Prefix-level entailment checker (MiniTruePrefixes) inside controlled decoding gave consistent faithfulness gains across model sizes on abstractive summarisation — reported in search result for [arXiv 2511.01359](https://arxiv.org/pdf/2511.01359v1) (not fetched; verify)

### Inferences
- NLI checkers like HHEM/MiniCheck are weak at catching a single corrupted digit (an entailment model may still score "24,8889" as consistent with "24,889"). For numbers, an exact string check in code (every number in output must appear verbatim in the input read) is cheaper and stricter than any model checker; reject-and-retry or fall back to the code template on failure.
- Strongest levers for this job, in order: (a) prefill the forced opening words in the assistant turn rather than asking for them; (b) llama.cpp GBNF grammar that allows numbers only as an alternation of the literal numbers present in the read (makes digit corruption impossible); (c) temperature 0; (d) exact-match number check post-hoc; (e) optional HHEM-2.1-Open pass for non-numeric claims.
- Tokenizer: models that split numbers into single-digit tokens (reported for Qwen, Gemma, Mistral families) vs. 3-digit chunks (Llama 3) may differ in copy errors; I found no source comparing copy fidelity by tokenizer — unverified.

### Gaps
- No study found that benchmarks number-copy accuracy across small models or tokenizers.
- No measured comparison found of forced-prefix (prefill) vs. instruction-only on small models.
- No independent eval of grammar-constrained decoding's effect on fluency for 1-3 line restatements with small models.
