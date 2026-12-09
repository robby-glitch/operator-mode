# LLMs on a homebrew PS4: every engine, fork and trick (state as of 27 Nov 2026)

Scope: the owner's PS4 Slim runs GoldHEN, with FTP on port 2121, and Garlic LLM 1.20 (Qwen3.5-9B, about 4.1 bits per weight, MTP, 31–39 tok/s, 16K context, about 4.5 GB of GPU memory for homebrew).

Method: the `gh` API on all 35 listed forks of leonardo-alegria/garlic-llm (the repo reports 36), compared branch by branch against upstream `main`. Then every upstream PR and issue, plus web search.

Upstream state on 27 Nov: 265 stars, last push 23 Nov ("Back to 1.20: 1.21 is withdrawn while the cause of its failed start is found"). No GitHub releases; downloads are on garlicllm.dev and Hugging Face.

## 1. Garlic forks with real code changes, and what PR #21 "Darkgarlic cluster 2x" is

### Takeaway
Of 35 forks, 26 are byte-identical mirrors or merely behind upstream. Ten forks carry real changes, on `main` or on side branches:
- Fanom2813: Maple 20B engine plus server.
- bemor187: DarkGarlic (abliterated 9B) and a multi-PS4 pipeline cluster. This is PR #21. The code is written but has not run on hardware.
- DJTOMATO: PR #24 bundle, an abliteration script, and PS4 Pro Neo tuning.
- sacksso: an on-disk KV prefix cache, a coding agent, and prompt profiles.
- psychoastronaut: tool calling.
- paultm214-wq: Home Assistant / Wyoming voice.
- germanf "-oc": a durable task queue and a web-search bridge. Nothing in it is overclocking.
- nickrobertsz: NickLabs hub (Ollama/OpenAI/Claude API over many PS4s, with Qwen3.5-4B conversion).
- Luckydynasty: a PowerShell cluster coordinator.
- tails1154: the original API, already merged.

maltasea/garlic-llm is a non-fork copy with a PS4 Pro server-only tuning log and a failed Phi-4-mini port.

PR #21 is not "two PS4s = 2x speed". It splits one model by layers across 2–3 PS4s over Ethernet so a bigger model fits. It is slower per token and unproven on hardware.

### Cited Findings

**Forks with no code changes.** Fork list and per-fork ahead/behind counts come from `gh api repos/leonardo-alegria/garlic-llm/forks` and `compare/main...OWNER:REPO:BRANCH`, run 27 Nov 2026. Forks with zero commits ahead of upstream on any branch:
- bm6cen, Igevorse, jferguson6, syndicate-joe, CrackerCat, Luckydynasty (main only), KumarlakshmanG, yehorskorokhodko, djtrance, gairxx/langstation, leoneltst, HuntTech, juliosantos19822035-ops, lorenhsu1128, kamogeloshotholo-ai, lourinaldi, gcode9341, Yokushiro, akinjoye1990, Niskarsh, feiyunwill, kael-tombo, magooney-loon, phrost1338cy, spinzar/garlic-llm-ps4.
- DJTOMATO's and Goofyschooler's `main` branches are also level with upstream; their changes are on side branches (below). Source: [garlic-llm forks](https://github.com/leonardo-alegria/garlic-llm/network/members).

**Fanom2813/garlic-llm** (branch `garlic-server`, 6 commits, 21 Nov 2026) — [repo](https://github.com/Fanom2813/garlic-llm); [docs/SERVER.md](https://github.com/Fanom2813/garlic-llm/blob/garlic-server/docs/SERVER.md)
- What it adds: a headless "Garlic Server" package (title PSAI00003) and a new `chat/engine_maple.inc` (+939 lines) with `shaders/maple.cl` for deepgrove Maple Preview (20B MoE, 1B active, ternary).
- Server features:
  - A binary `/v1/raw` endpoint: token ids in, token ids out. The PC side does the chat template and tool parsing.
  - A prompt cache and a system-prompt cache.
  - UDP discovery on port 8099.
  - A model picker reading `/data/garlic/models`.
  - A Mac menu-bar app and a `proxy.py` that expose OpenAI and Anthropic APIs on 127.0.0.1:8000.
- Claimed speed on a base PS4:
  - Generation about 104 tok/s (8.7 ms GPU per token); about 80 tok/s at 8K and 78–85 at 14K.
  - Prompt reading about 200 tok/s at the start, about 125 at 14K.
  - Context 16K.
- Model files: `maple-ternary-t1i.bin` is 4.3 GB and sits in GPU memory. `maple-embed.bin` is 0.6 GB, read from disk with recent rows cached in RAM.
- Stated limit: "Going further needs an 8-bit attention cache (the PS4's 4.5 GB is nearly full)." The author also warns that Maple, driven as an agent with shell access, uninstalled the agent that was driving it.
- Independent confirmation — [issue #17](https://github.com/leonardo-alegria/garlic-llm/issues/17), user manichardtiger, 25 Nov, says "results are AI generated but tested by me". Setup: PS4 Pro, FW 13.02, "Garlic Server 1.22".
  - Through the proxy: 74.5 tok/s on a short answer, 118.9 tok/s on a 400-token output.
  - Decode at steady state: 142–157 tok/s by the profiler.
  - Prompt reading: about 420–481 tok/s.
  - Cache: a cached 2,155-token prompt answered in 0.7 s.
  - The same user notes that `check_converted.py` expects the older layout.
- Upstream maintainer asked for a PR with only the Maple engine and the models folder; Fanom agreed (22–23 Nov). There is no prebuilt package: build it yourself with OpenOrbis — [issue #17](https://github.com/leonardo-alegria/garlic-llm/issues/17).

**bemor187/garlic-llm: DarkGarlic and the cluster (PR #21)**
- PR #21 opened 23 Nov 2026 from branch `darkgarlic-cluster-2x`: +5,055/−290 across 50 files. The body says only "folded in", and the PR is open with no review — [PR #21](https://github.com/leonardo-alegria/garlic-llm/pull/21).
- Branch `darkgarlic` (21–23 Nov): a reskin plus the abliterated checkpoint `huihui-ai/Huihui-Qwen3.5-9B-abliterated`. It adds a NumPy-only local converter (`pc/local_qwen35_9b.py`, so no 64 GB Modal machine is needed) and a full PKG (5.66 GB) hosted on Hugging Face. It installs over Garlic with the same title id PSAI00001. Self-reported limit: "The abliterated weights … loop more often than the original" — [DARKGARLIC.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/DARKGARLIC.md).
- Also on that branch: a **model override folder**. If `/data/darkgarlic/model.idx` exists it replaces the packaged model with no rebuild — [DARKGARLIC.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/DARKGARLIC.md).
- Cluster design (`chat/cluster.c`, `cluster_proto.c`, `pc/shard_model.py`, `cluster_plan.py`, `cluster_deploy.py`, `cluster_bench.py`):
  - Pipeline parallelism over a star: the head console holds the screen, the API on :8080, the tokenizer and the first layers. Workers hold later layer ranges and listen on TCP 8091.
  - Only the hidden row travels between consoles: 16 KiB per token for the 9B, about 0.2 ms on gigabit.
  - Status quote: "The code is written, but it hasn't run on hardware yet."
  - Source: [docs/CLUSTER.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/docs/CLUSTER.md).
- Planner estimates, base PS4s, not measured — [CLUSTER.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/docs/CLUSTER.md):

  | Setup | Model | Weights | Free per console | Est. speed | Status |
  |---|---|---|---|---|---|
  | 2 consoles | Qwen3.5-9B (19 + 13 layers) | 3,880 MiB | about 2.4 GiB | about 25 tok/s | Milestone M1, test only |
  | 2 consoles | Qwen3-14B, 8K context | 6,656 MiB | — | about 14 tok/s | Needs GQA-5 kernels and a Qwen3 converter |
  | 3 consoles | Qwen3.5-27B, `mlp3` (gate/up/down at 3 bits) | 11,719 MiB | 320–485 MiB | about 8 tok/s (11–13 with MTP) | Needs GQA-6 kernels and a 27B converter |

  The 27B does not fit on 2 consoles without about 2-bit weights. MTP is off in cluster mode.
- PLAN-2X.md lists another use of two consoles: a better 9B rather than a bigger model. Options are an all-4-bit 9B (4,264 MiB, better quality), voice plus MTP at once, or **32K context** (about 170 MiB per console) — [PLAN-2X.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/docs/PLAN-2X.md).
- Its own assessment: Qwen3.5-9B "already matches or beats [Qwen3-14B] on many benchmarks" — [PLAN-2X.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/docs/PLAN-2X.md).
- The 3x branch targets `huihui-ai/Huihui-Qwen3.5-27B-abliterated`. The README asks for "Stage 2" funding (Cash App, PayPal) — [PLAN-3X.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-3x/docs/PLAN-3X.md).

**DJTOMATO/garlic-llm** — 3 side branches; [PR #24](https://github.com/leonardo-alegria/garlic-llm/pull/24) (already known)
- `feat/v120-agent-maple-tasks-audio`, pushed 27 Nov 02:17 and the source of PR #24. It adds:
  - the Maple engine ported onto 1.20;
  - a `/data/garlic/models` picker;
  - a 2-slot prompt cache, `/v1/tasks` with a durable journal, TTS `/v1/audio/speech`, and a live model switcher.
- `abliterate-9b` (16 Nov): `pc/abliterate_9b.py` "to patch qwen3.5-9b-q4s.bin from Hugging Face", plus PS4 Pro Neo-mode auto-tuning and `pc/web_search.py`.
- `feat/api-tools-audio-neo` (16 Nov) is closed [PR #6](https://github.com/leonardo-alegria/garlic-llm/pull/6).
- Source for all three: [DJTOMATO/garlic-llm](https://github.com/DJTOMATO/garlic-llm).

**sacksso/Sackso_garlic-llm_Testing** (50 commits, 19–20 Nov, all "Add files via upload") — [CONTEXTO.md](https://github.com/sacksso/Sackso_garlic-llm_Testing/blob/main/CONTEXTO.md)
- A Spanish coding-agent fork on PS4 Slim FW 13.52. It reports prefill of about 60–70 tok/s ("the bottleneck") and decode of 30–40 tok/s.
- New `chat/ctxcache.c` saves the KV snapshot to disk: TurboQuant KV plus DeltaNet states, about 116 MiB, in `/data/garlic_cache/<key>.kv`, keeping at most 3 snapshots. A conversation with an identical token prefix of at least 1,200 tokens restores it instead of re-reading.
- It also adds prompt "profiles" (`/data/garlic_profiles/NAME.txt` with temperature, max_tokens, stop and the system prompt, selectable through the API `model` field), plus an override file `/data/garlic_system.txt`.
- Status quote: "NADA de esto se ha probado en la consola" (none of this has been tested on the console). It does compile with the real toolchain and passes host tests.

**psychoastronaut/garlic-llm** `feature/tool-calling` (18 Nov): OpenAI tools / tool_choice for Qwen3.5, whole and streamed, with tests — [branch](https://github.com/psychoastronaut/garlic-llm/tree/feature/tool-calling). Upstream added tools in 1.21, which was later withdrawn.

**paultm214-wq/garlic-llm** (19 Nov): a Home Assistant server with the Wyoming protocol (speech services), an openWakeWord port (`chat/oww.c`), and tool calling — [repo](https://github.com/paultm214-wq/garlic-llm).

**germanf/garlic-llm-oc** (20–21 Nov): a durable task queue (`chat/task_queue.c`, 32-task checksummed journal), a Brave web-search bridge and a DuckDuckGo HTML search bridge (`tools/garlic_web_search.py`) — [repo](https://github.com/germanf/garlic-llm-oc).
- No engine, clock or kernel changes.
- Its docs list a follow-up: "Add optional OpenCode/RabbitMQ bridge documentation" — [docs/task-queue.md](https://github.com/germanf/garlic-llm-oc/blob/main/docs/task-queue.md).
- The queue was upstreamed as PRs #12 and #14 (closed) and is folded into PR #24.

**nickrobertsz/NickLabs-AI-at-Garlic-LLM** (20 Nov, 1 star): `nickai/` hub in Docker — [README](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/main/nickai/README.md).
- One dashboard and an Ollama/OpenAI/Claude-CLI endpoint over many PS4s. It auto-finds consoles, converts local Ollama `qwen3.5` models and pushes them over FTP.
- It reports Qwen3.5-4B at 2.37 GB, "tested, ~40 tok/s", on one console — [LARGE-MODELS.md](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/main/nickai/docs/LARGE-MODELS.md).

**Luckydynasty/garlic-llm** `cluster/predevelopment` (20–22 Nov): a PowerShell multi-console request coordinator (queue, SSE, deadlines) tested only against a simulated API. It is request routing, not model splitting — [branch](https://github.com/Luckydynasty/garlic-llm/tree/cluster/predevelopment).

**maltasea/garlic-llm** (non-fork copy, 17–18 Nov) — [TODO.md](https://github.com/maltasea/garlic-llm/blob/main/TODO.md); [faster-decoding task](https://github.com/maltasea/garlic-llm/tree/main/tasks/open)
- Server-only on a PS4 Pro: 37–38 tok/s. Measured 41.6 ms per verify pass plus 4.2 ms per draft, 1.75–1.8 tokens kept per cycle, "GPU busy 99 %".
- Rough ceiling estimated at about 75 tok/s (not measured). Kernels reach about 110 of about 218 GB/s on the Pro.
- No gain from MTP K=3 or theta tuning. The tuning file `/data/garlic_tune.txt` takes "<K> <theta> <wait_us>".
- Phi-4-mini converted by `pc/convert_gguf.py` loaded (3,569 MiB, 8K context) but output NaN after layer-0 attention. Dropped.

**Smaller items**
- tails1154: the original OpenAI API, merged as PR #1 on 13 Nov.
- Goofyschooler has an `api-experiment` branch with no commits ahead of upstream.
- Vivian1987/garlic-llm is a plain copy.
- AmazingRobin/GarlicLLM is unrelated (a web page about an OpenAI "Garlic" rumour).

### Inferences
- For the owner's job (short, faithful, rule-following explanations), the most relevant fork features are:
  - The **system-prompt / prefix caches**: Fanom's server, DJTOMATO's 2-slot cache in PR #24, and sacksso's on-disk `ctxcache`. A long fixed rulebook could then be re-read once instead of on every call. snk3x measured that a 2,500-token prompt cost about 20 s per request on 1.20 ([issue #17](https://github.com/leonardo-alegria/garlic-llm/issues/17)).
  - **Profiles**: a fixed system prompt plus sampling per API "model" name.
- The DarkGarlic cluster is the only real path to a bigger dense model on PS4 under GameOS. It needs 2–3 consoles, new kernels (GQA 5/6) and a converter that does not exist yet. The expected speed is about 8–14 tok/s.
- Maple's 104 tok/s comes from 1B active parameters. Its quality on instruction following and non-English text is untested in these threads, and its model card says it "may underperform on agentic benchmarks".

### Gaps
- No fork claims or implements a GPU/CPU overclock. The meaning of "oc" in `garlic-llm-oc` is not stated anywhere; OpenCode is a guess from its docs.
- Whether "Garlic Server 1.22" (cited by manichardtiger) is a newer Fanom build than the 21 Nov `garlic-server` branch could not be confirmed. The public branch has no 1.22 tag.
- DJTOMATO's `abliterate_9b.py` method (weight-space patch of the q4s file) was not read in detail.

## 2. The PS4 Linux llama.cpp effort behind Garlic issue #10 (the ds_read_b128 bug)

### Takeaway
The team is "JUPI" (kamdog6414/jupi, credited to "FullCircle ComXpress"). They run Arch Linux on a PS4 and a PS4 Pro, using llama.cpp's Vulkan backend through a patched Mesa RADV.

Their workaround (`-ub 1 -b 2`) sends every matmul down the matrix-vector path. With it, Qwen3-0.6B ran at about 76 tok/s on a PS4 Pro, with no result above 0.6B. A second, separate Linux project (Scottcjn/ps4-rocm, 25 Nov) gets llama.cpp at 20.5 tok/s for Qwen3-4B and is attempting ROCm/KFD. Under Linux, both are far behind Garlic's speed for any model of useful size.

### Cited Findings
- **Issue #10** (kamdog6414, 19 Nov) — [issue #10](https://github.com/leonardo-alegria/garlic-llm/issues/10):
  - Report: llama.cpp's Vulkan `mul_mm` shader compiles to 32 `ds_read_b128` under Mesa RADV (ACO and LLVM) on PS4/Pro and fails its op test.
  - Workaround: `-ub 1 -b 2` gives correct full offload. Qwen3-0.6B reaches a median 75.9 tok/s, up from 29.2.
  - Leonardo's reply (22 Nov): Garlic compiles with `-target-feature -enable-ds128` so LLVM uses `ds_read2_b64`. A Mesa/ACO build should also avoid `ds_read_b96`, and "a 2018 LLVM review already mentioned a gfx7 hardware bug with this instruction".
- **JUPI repo** (created 7 Nov 2026, 0 stars) — [jupi](https://github.com/kamdog6414/jupi):
  - A "repurposed PS4 running native Linux as an offline science & engineering instrument".
  - Arch Linux launched by the homebrew payload `linux-1024mb.bin`, with a **1 GiB VRAM carve-out**.
  - About 6.7 GiB of usable RAM, and 4 GiB of zram swap.
  - Xorg can pin up to about 3.4 GiB of GTT, which starved the box on 10 Nov.
- **Full-offload benchmark** (19 Nov) — [benchmarks/2026-11-19-full-offload](https://github.com/kamdog6414/jupi/tree/main/benchmarks/2026-11-19-full-offload):
  - Setup: PS4 Pro "JUPI 2", kernel 6.15.4, mesa-ps4 21.3.2 / LLVM 13, llama.cpp commit 3b4d6ab, flags `-ngl 99 -fa off -ub 1 -b 2`.
  - Qwen3-0.6B: generation median 75.88 tok/s. At 2,048 context, 54.22 tok/s (was 14.65). Prompt reading about 95 tok/s, one token per micro-batch.
  - VRAM: 759 of 1,024 MiB used.
  - Stated limits:
    - "One model only (0.6B). No 1B/3B result: loading a 1B next to the live service ran the node out of memory".
    - The batched mul_mm path is still broken.
    - Stability is "minutes to hours, not days".
  - Related finding: both consoles had "about 5 GB of their 6.9 GB held by the kernel in about 100,000 dead memory cgroups. That memory, not the GPU, is what stops larger models today."
- JUPI flagged its own earlier "2.86 TFLOPS" and "~7.1 TF" RADV results as unqualified. An outside recount puts them near 96–97% of Sony's 1,843 GFLOPS at 800 MHz, so the inferred "1.24 GHz" clock is unnecessary — [jupi README](https://github.com/kamdog6414/jupi).
- **Scottcjn/ps4-rocm** (created 25 Nov 2026, 0 stars) — [ps4-rocm](https://github.com/Scottcjn/ps4-rocm):
  - Claims "KFD boots on a PS4 Pro" (gfx701, 36 CUs) on the Strawberry kernel with Mesa 26.3.1.
  - llama.cpp runs through a patched RADV, with MUL_MAT passing 2,636/2,636.
  - With `GGML_VK_PREFER_HOST_MEMORY=1`: 73 tok/s for Qwen3-0.6B and 20.5 tok/s for Qwen3-4B.
  - A `pm4bridge` runs clang gfx701 kernels on KFD PM4 queues at 167 GB/s reads.
  - Key finding: FLAT memory instructions hang the PS4 GPU, so "stock llama.cpp dies on its first buffer copy". The same rule Garlic uses is `-flat-for-global`.
  - Also includes cluster tooling (llama.cpp Vulkan + RPC node installer) with a PS4 Pro as head.
- **Elias296/ps4-ki** (17 Nov): a web UI for llama.cpp on PS4 Linux with Qwen3-4B, "ca. 4 Tokens/s, 4096 Tokens Kontext" — CPU-speed class — [ps4-ki](https://github.com/Elias296/ps4-ki).
- **striker91n/ps4-flatpak-mesa** (Oct 2026): a Flatpak Mesa runtime patched for the Liverpool GPU — [repo](https://github.com/striker91n/ps4-flatpak-mesa).

### Inferences
- The Linux route gives full RAM flexibility (GTT, swap) and llama.cpp's whole model zoo. Today, though, it is limited to tiny models at practical speed, because batched GEMM is broken and Vulkan buffer copies were hanging.
- If Mesa/ACO is fixed to avoid `ds_read_b128`, `ds_read_b96` and FLAT on gfx7, batched prefill and larger GGUFs should become possible. That is the "chip-up meets system-down" convergence both sides mention.
- Switching the owner's console to Linux would also cost Garlic's GameOS path and its working 9B at 31–39 tok/s. It is not an upgrade today.

### Gaps
- No published Linux result for a 7–9B model on a PS4 GPU was found.
- Whether a Mesa build with ds128 disabled has been tested is unknown as of 27 Nov.

## 3. Other PS4 / PS5 / console LLM projects

### Takeaway
On PS4, Garlic, its forks and the two Linux efforts above appear to be the whole field. Garlic's author says he found no earlier public LLM on the PS4 GPU. The big neighbour is **PS5LM** (cobanov, 881 stars): llama.cpp Vulkan on a jailbroken PS5 with 11.4 GB for the model.
- Qwen3.5-9B Q4_K_M runs at 55 tok/s.
- A Qwen 3.8 27B 2-bit runs at about 20 tok/s with 64K context.

That is far beyond what one PS4 can do. No Xbox dev-mode LLM project was found.

### Cited Findings
- **Garlic README:** "Is this the first AI on a PS4's GPU? As far as I know, yes" — [README](https://github.com/leonardo-alegria/garlic-llm#readme).
- **PS5LM** (repo created 1 Oct 2026, pushed 25 Nov, 881 stars, 81 forks) — [PS5LM](https://github.com/cobanov/ps5lm):
  - llama.cpp Vulkan on the RDNA 2 GPU with 11.4 GB of shared memory, and OpenAI/Anthropic APIs on :8081.
  - Speeds on a PS5 Slim:

    | Model | Size | Speed |
    |---|---|---|
    | Qwen 3.5 0.8B | 0.5 GB | 207 tok/s |
    | Qwen 3.5 9B Q4_K_M | 5.3 GB | 55 tok/s |
    | Qwen 3.8 27B UD-Q2_K_XL | 9.2 GB | about 20 tok/s at 64K |

  - Ternary Bonsai 2 27B (Q2_0, 7.1 GB) is in its Suggested list.
  - Requires firmware 7.00–13.60, etaHEN, kstuff-lite and ShadowMountPlus.
  - Press coverage: [ProPakistani](https://propakistani.pk/2026/10/15/jailbroken-ps5-runs-a-27b-ai-model-at-over-20-tokens-per-second/).
- **OliverStanse/GarlicChat** (24 Nov): an Android client for Garlic's API, self-described "AI-slop" — [GarlicChat](https://github.com/OliverStanse/GarlicChat); [issue #23](https://github.com/leonardo-alegria/garlic-llm/issues/23).
- **Xbox:** a search found no llama.cpp/LLM-on-Xbox-dev-mode project. One unrelated ML precedent exists: Unpaint (Stable Diffusion) on Xbox Series dev mode — [Unpaint wiki](https://github.com/axodox/unpaint/wiki/Running-Unpaint-on-the-Xbox-Series-consoles). `maxmorrison74/xbox-llama` (23 Oct 2026) is an empty stub — [repo](https://github.com/maxmorrison74/xbox-llama).
- **Vita:** a "WoozyLLM Vita" entry exists on GameBrew; not investigated — [GameBrew](https://www.gamebrew.org/wiki/WoozyLLM_Vita).
- **Press:** coverage of Garlic is broad (Tom's Hardware, TweakTown, Neurohive and others), and the numbers trace back to the author's README — [Tom's Hardware](https://www.tomshardware.com/video-games/playstation/jailbroken-ps4-runs-9-billion-parameter-ai-model-at-up-to-43-tokens-per-second-open-source-garlic-llm-bypasses-drivers-to-talk-directly-to-the-2013-era-gpu); [Neurohive](https://neurohive.io/en/news/garlic-llm-qwen3-5-9b-jailbroken-ps4-offline/).

### Inferences
- Steam Deck / PS5 tricks (llama.cpp Vulkan, bigger GGUF quants) do not carry over to a PS4 running GameOS, because Garlic has no Vulkan. They only carry over to PS4 Linux once its Mesa bugs are fixed.
- If the owner wants a bigger local model on a console, a jailbroken PS5 is the step up, not more PS4 tricks.

### Gaps
- I found no relevant PSX-Place, Wololo, PSXHax or Hacker News threads, and no Reddit thread text: search returned only press articles.
- X/Twitter posts were seen only as titles: [IntCyberDigest](https://x.com/IntCyberDigest/status/2121713532060532823).

## 4. Techniques that could raise the PS4 ceiling (memory, disk, KV, MoE, Pro, "overclock")

### Takeaway
Ranked by how real they are on 27 Nov:
1. **Real and working:**
   - MoE / ternary models with small active parameters (Maple 20B-A1B, 104 tok/s, confirmed by a second user).
   - Prompt and prefix caching (in RAM, or on disk via sacksso).
   - The Pro's native Neo mode (up to 60 tok/s, but only on a Pro; the owner has a Slim).
2. **Designed but unproven:**
   - The multi-PS4 layer pipeline (DarkGarlic).
   - 32K context by splitting across 2 consoles.
   - An all-4-bit 9B on 2 consoles.
3. **Already in Garlic:** a 4-bit KV cache ("TurboQuant") is how 16K fits; Maple's next step would be an 8-bit attention cache.
4. **Not practical:** streaming dense weights from the HDD ("minutes per token"). No one has tried streaming MoE experts from the HDD.
5. **Myth:** GPU overclock. No fork does it, and the measured FLOPS fit stock 800 MHz.

### Cited Findings
- **Memory budget:** "a PS4 app gets about 4.5 GB of GPU memory" — [issue #4](https://github.com/leonardo-alegria/garlic-llm/issues/4). NickLabs: "the app reserves about 4.45 GB of direct memory; about 4.6 GB of weights fit. Only the embedding rows are read from disk, one row per token" — [LARGE-MODELS.md](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/main/nickai/docs/LARGE-MODELS.md).
- **Using CPU-side RAM / disk:**
  - Garlic already keeps embeddings on disk.
  - Maple keeps a 0.6 GB embedding file on disk and caches recent rows in RAM — [SERVER.md](https://github.com/Fanom2813/garlic-llm/blob/garlic-server/docs/SERVER.md).
  - sacksso's `ctxcache` saves about 116 MiB KV + DeltaNet snapshots to `/data`. It checks CPU read speed from Garlic memory first and skips the save below 15 MiB/s, a stated risk — [CONTEXTO.md](https://github.com/sacksso/Sackso_garlic-llm_Testing/blob/main/CONTEXTO.md).
- **HDD streaming:** "14 GB per token from a PS4 hard disk is minutes per token. Not practical" (27B dense) — [LARGE-MODELS.md](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/main/nickai/docs/LARGE-MODELS.md).
- **KV-cache quantization:** "The attention cache is quantized to 4 bits too, which is how a 16K context fits." Q3 for gate/up "about 3.5 bits each with their scales"; "Storing everything in Q4 would take about 384 MiB more, which the console does not have free" — [README](https://github.com/leonardo-alegria/garlic-llm#readme). DarkGarlic: the TurboQuant cache costs "about 21 MiB per full-attention layer per 16K" (8 such layers in the 9B) — [PLAN-2X.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/docs/PLAN-2X.md).
- **Free memory on one console:** the 9B uses 3,880 MiB of GPU weights with about 355 MiB free (planner) — [CLUSTER.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/docs/CLUSTER.md).
- **Voice vs MTP:** in voice mode, chat drops to about 22 tok/s "because the voice model takes the memory that speculative decoding uses" — [README](https://github.com/leonardo-alegria/garlic-llm#readme).
- **MoE that fits:** Maple Preview is 20B total / about 1B active, 24 layers, 256 experts (8 active), MIT licence, and DeepGrove claims 131K context — [HF model card](https://huggingface.co/deepgrove/maple-preview). A Dev.to analysis notes DeepGrove "has published no ternary training recipe" — [dev.to](https://dev.to/breachprotocol/the-ternary-20b-model-everyone-downloaded-today-ships-as-a-two-bit-package-21l1).
- **PS4 Pro / Neo mode:** "a native PS4 Pro mode reaches up to 60 tokens/s" (1.20 experimental); 1.19 on a Pro runs "up to 45" — [README](https://github.com/leonardo-alegria/garlic-llm#readme). maltasea: Pro mode through `param.sfo` ATTRIBUTE 0x00800000 took them from 29 to 33 tok/s, and the Pro bandwidth is about 218 vs 176 GB/s — [maltasea task](https://github.com/maltasea/garlic-llm/tree/main/tasks/open); [PLAN-3X.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-3x/docs/PLAN-3X.md).
- **Kernel headroom:** on the Pro, kernels reach about 110 of 218 GB/s, with a theoretical ceiling of about 75 tok/s for the 9B (estimate) — [maltasea TODO](https://github.com/maltasea/garlic-llm/blob/main/TODO.md).
- **1-bit / ternary 27B:**
  - PrismML's 1-bit Bonsai 27B is about 3.9 GB, or 1.125 bits per weight — [Ternary-Bonsai-27B-gguf card](https://huggingface.co/prism-ml/Ternary-Bonsai-27B-gguf/blob/main/README.md); [Bonsai-27B-mlx-1bit](https://huggingface.co/prism-ml/Bonsai-27B-mlx-1bit).
  - The card says the family is "Derived from Qwen3.6-27B … (architecture unchanged)", a hybrid of about 75% linear and 25% full attention.
  - Quality on its benchmark average: 1-bit 76.11 vs FP16 85.07 (89.5%); ternary (7.17 GB) 80.49.
  - Instruction following: IFEval for ternary is 85.03 vs FP16 88.91; IFBench 58.50 vs 68.03. No 1-bit IFEval was given.
- **27B shape vs the 9B:** 64 layers, hidden 5,120, 24/4 attention heads (GQA 6), 48 DeltaNet value heads. Garlic's kernels currently cap GQA at 4 (`GQ_MAX`) — [PLAN-3X.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-3x/docs/PLAN-3X.md).
- **Overclock:** no fork or repo implements one. JUPI withdrew its own "1.24 GHz" inference — [jupi README](https://github.com/kamdog6414/jupi). `garlic-llm-oc` contains only a task queue and search bridges — [repo](https://github.com/germanf/garlic-llm-oc).

### Inferences
- A 1-bit Bonsai-27B (about 3.9 GB) is the only 27B-class model whose weights alone fit one PS4's roughly 4.45–4.6 GB.
  - It would leave only a few hundred MB for KV, MTP and scratch.
  - It would need new 1-bit GEMV kernels, GQA-6 attention and a 27B converter. None of these exists in Garlic or any fork today.
  - Bandwidth estimate: 3.9 GB read per token at about 176 GB/s and Garlic's efficiency gives roughly the 9B's speed without MTP (about 20 tok/s). This is my estimate, not a measurement.
  - The 1-bit quality drop (about 10% on average) and the larger instruction-following drop for low-bit variants cut against the owner's priority.
- A **32K context on a single Slim** looks borderline: about 168 MiB more TurboQuant cache against about 355 MiB free with MTP loaded. Untested.
- No source shows streaming MoE experts from the HDD (2.5" 5,400 rpm class). With Maple's 8 of 256 experts per layer, random reads per token would be far too slow; Maple fits in RAM anyway. This is an inference.

### Gaps
- No measured numbers exist for:
  - any GPU overclock on PS4;
  - using the roughly 3.5 GB CPU-side ("Onion") memory for weights under GameOS;
  - 32K context on a single console.
- Whether the PS4 Slim gains anything from the Pro-mode work is not stated. The README treats base and Slim as the same speed.

## 5. Newer models people have ported to or converted for Garlic

### Takeaway
Only four models have been shown running on the console through the Garlic engine:
- the stock Qwen3.5-9B;
- Maple Preview 20B-A1B (Fanom's new engine);
- Qwen3.5-4B (NickLabs, about 40 tok/s);
- an abliterated Qwen3.5-9B (DarkGarlic / issue #9 conversion, about 45 s cold load).

Upstream's withdrawn 1.21 formalised a `/data/garlic/models` folder for any Qwen3.5-9B-shaped fine-tune. Ornith-1.5-9B was suggested as a coding fine-tune but is untested. Other architectures failed or remain plans: Phi-4-mini gave NaN, and Qwen3-14B and Qwen3.5-27B are cluster plans.

### Cited Findings
- **Fine-tunes:** "What does fit is a coding fine-tune of Qwen3.5-9B, because it has exactly the same tensor shapes … Ornith-1.5-9B is one example … I haven't tried one on the console yet" — Leonardo, 16 Nov, [issue #4](https://github.com/leonardo-alegria/garlic-llm/issues/4).
- **1.21 models folder:** 1.21 (22 Nov) added "Use another model". It runs "a fine-tune of Qwen3.5-9B that keeps its shapes and tokenizer … Other architectures and bigger models do not run", with a start-up picker. A folder without its own MTP head uses the built-in one, so fewer drafts are accepted — [README at the 1.21 commit](https://github.com/leonardo-alegria/garlic-llm/commits/main).
- **1.21 withdrawn:**
  - 1.21 was reverted on 23 Nov after CE-41839-5 launch failures on several consoles (PS4 Pro FW 9.00/11.00/13.02 and a base PS4) — [issue #20](https://github.com/leonardo-alegria/garlic-llm/issues/20).
  - On 24 Nov, Leonardo posted a test build, `Garlic-LLM-1.21-fixed-a3a82a9aa26e.pkg`, to an Arabic-support user. There is no confirmation yet that it launches — [issue #15](https://github.com/leonardo-alegria/garlic-llm/issues/15).
  - The garlicllm.dev download page still lists only 1.19 (stable) and 1.20 (experimental) — [garlicllm.dev/download](https://garlicllm.dev/download/).
- **Abliterated 9B:**
  - Leonardo explains it uses the same conversion route with the same MTP caveat — [issue #16](https://github.com/leonardo-alegria/garlic-llm/issues/16).
  - DarkGarlic ships a converted huihui-ai abliterated 9B — [DARKGARLIC.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/DARKGARLIC.md).
  - DJTOMATO has `pc/abliterate_9b.py` — [DJTOMATO abliterate-9b](https://github.com/DJTOMATO/garlic-llm/tree/abliterate-9b).
- **Qwen3.5-4B:** "2.37 GB … yes (tested, ~40 tok/s)" through NickLabs conversion of Ollama blobs — [LARGE-MODELS.md](https://github.com/nickrobertsz/NickLabs-AI-at-Garlic-LLM/blob/main/nickai/docs/LARGE-MODELS.md).
- **Maple Preview:** converted from the GGUF (`maple-preview-TQ1_0-head-Q4_K.gguf`) "Nothing is re-quantized" — [SERVER.md](https://github.com/Fanom2813/garlic-llm/blob/garlic-server/docs/SERVER.md).
- **Phi-4-mini:** loaded but gave NaN on the GPU and was dropped (14 Nov) — [maltasea TODO](https://github.com/maltasea/garlic-llm/blob/main/TODO.md).
- **Upstream 1.21 also added (withdrawn with it):**
  - Nemotron 3.5 ASR dictation for six languages;
  - Arabic and Japanese voices;
  - an 11-language UI;
  - API tools, reasoning, `context_length` and requests up to 1 MiB.
  - Source: [commit log](https://github.com/leonardo-alegria/garlic-llm/commits/main).
- **Usage note relevant to rule-following:** in a coding loop on a PS4 Pro at 52–54 tok/s, "A short briefing sent with every request … each past mistake written as a rule … After the rules were added, it got the task right on the first attempt" — snk3x, [issue #17](https://github.com/leonardo-alegria/garlic-llm/issues/17).

### Inferences
- For better instruction following without new kernels, the realistic option is a **Qwen3.5-9B instruction-tuned fine-tune** with the same shapes (and its own MTP head if it has one), loaded through the 1.21-style models folder. That route is in upstream 1.21 (withdrawn), DarkGarlic's override folder and PR #24's picker.
- Abliterated variants are not useful for this owner. Their own docs report more looping, which hurts faithful, rule-bound explanations.
- A rule briefing sent with every request, combined with a prefix or system-prompt cache, is the cheapest proven quality lever.

### Gaps
- No one has posted console results for a Qwen3.5-9B fine-tune other than the abliterated ones: no Ornith, no coder or instruct variants.
- No instruction-following comparison (IFEval or similar) of Maple vs Qwen3.5-9B on the PS4 was found.

### Security notes (factual, not grounds to discard any idea)
- Garlic's API on :8080, the Garlic Server UDP announcement on :8099 and the DarkGarlic worker port 8091 have **no authentication**, per their own docs. Fanom notes someone on the LAN "can announce a fake one" — [SERVER.md](https://github.com/Fanom2813/garlic-llm/blob/garlic-server/docs/SERVER.md); [CLUSTER.md](https://github.com/bemor187/garlic-llm/blob/darkgarlic-cluster-2x/docs/CLUSTER.md).
- GoldHEN FTP on 2121 is also unauthenticated, and NickLabs and the DarkGarlic deploy scripts push files and installers over it.
- **Unreviewed third-party binaries:** DarkGarlic's 5.66 GB all-in-one PKG on Hugging Face is built by a fork author and installs over Garlic with the same title id. The 1.21-fixed test PKG is an unreleased link. Maple and Fanom builds are source-only (build it yourself).
- sacksso's fork was uploaded as zips ("Add files via upload"), with no reviewable history.
