# Garlic LLM and the Maple fork: how they work, their tricks, and what we can test

22 November 2026. Research only: nothing was downloaded, built or run. Both repositories were read at their `main` branch on this date (official last push 19 Nov, fork last push 21 Nov).

**Where each claim comes from.** Every claim carries a tag:

- **[R path]**: read in the repository at that path. `off/` = github.com/leonardo-alegria/garlic-llm, `fork/` = github.com/Fanom2813/garlic-llm.
- **[R issue #n]**: a GitHub issue or comment on the official repository, usually a user's log from real hardware.
- **[S]**: secondary coverage (news, model cards, third-party pages). The link is in section 9.
- **[I]**: my own inference or arithmetic. Treat it as a hypothesis.
- **not stated**: the source says nothing on it. The author's 147-page guide probably covers many of these points; it was not obtained.

---

## 1. Bottom line

1. Garlic LLM runs Qwen3.5-9B on a PS4's GPU with no driver. The author writes the GPU's raw command packets himself and compiles OpenCL C kernels with stock LLVM for the PS4's 2013 AMD chip [R off/README.md, off/chat/engine.c].
2. A homebrew app gets **4512 MiB of GPU-visible memory on a base or Slim PS4, and 4704 MiB on a PS4 Pro in native mode**, out of 8 GB [R issue #11, #5 logs]. Everything follows from that one number.
3. Four tricks produce most of the speed. Speculative decoding with Qwen3.5's own draft head: about 21 tokens/s without it, 31–39 with it [R issue #4, author]. Weights squeezed to about 4.1 bits on average. The input word table kept on disk instead of GPU memory. A 4-bit attention cache, which is what makes 16K tokens of context fit.
4. The fork adds a second engine for Maple Preview, a 20B-parameter mixture-of-experts model with ternary weights. All of Maple's weights sit in GPU memory (4.3 GB), but only about 1B are used per token. The author reports about 104 tokens/s [R fork/docs/SERVER.md]. That is "bigger" by parameter count, not by answer quality: its own guide says the model is small and unreliable with tools, and Deepgrove says the preview is tuned for maths-style reasoning [S model card].
5. **The PS4 ceiling for a dense model is about 9B parameters at roughly 4 bits.** Going to 2–3 bits buys 10–13B at a real quality cost. Ternary mixture-of-experts models reach about 20B parameters in total. Nothing like Qwen3.5-27B or 35B fits [I, section 5].
6. For a model that explains our tool's read faithfully, the PS4's best option is the stock Garlic 9B, served through the 1.20 API. Maple's speed is not what our task needs.
7. Most of the recipe already exists in llama.cpp: speculative decoding with the MTP head (merged in May 2026), prompt caching, per-tensor mixed quantisation, quantised attention cache, and Maple support with ternary formats on Vulkan [R llama.cpp, section 4].
8. The laptop's best "bigger" try is Qwen3.5-9B at a 3-bit-class quant (UD-IQ3_XXS, 3.74 GiB) fully on the 4 GB card, tested against the current 4B. Whether it fits with a useful context is unverified; it is the first experiment.
9. Model quality does not depend on the hardware. Every quality question, Maple's included, can be settled on the laptop or its CPU before anyone touches console software.
10. The independent confirmation is thin but real: five users posted logs from real consoles that match the author's speeds. Nobody has independently checked the fork's numbers.

---

## 2. How Garlic LLM works

### 2.1 In plain terms

A PS4 has an AMD graphics chip and 8 GB of memory shared between the processor and the graphics chip. Sony gives homebrew apps no way to run general maths on the graphics chip: no CUDA, no OpenCL, no Vulkan. Garlic works one layer below that:

- **Kernels** are the small programs that run on the GPU, one per maths operation. They are written in OpenCL C and compiled with an ordinary LLVM compiler for the PS4's chip family. The finished machine code is stored in a file, `kernels.bin`.
- **Command buffers** are the lists of instructions a graphics driver normally writes for you ("run this kernel on that data, then wait"). Garlic writes these by hand, in the chip's native packet format, called **PM4**.
- The model's weights are loaded once into the GPU-visible memory block. Then, for each token, the app writes about 400 kernel launches into a command buffer, submits it, and waits for a "done" marker [R off/chat/engine.c header].

Everything else (the tokenizer, which turns text into numbers; the screen; the audio; an embedded Python) runs on the processor in plain C [R off/README.md].

### 2.2 Driving the GPU without a driver

- `engine.c` reserves one large block of memory that both the processor and the GPU can use. This is Sony's "Garlic" memory type, which gives the project its name. It is CPU write-combined and GPU read/write, and is mapped through `sceKernelAllocateDirectMemory` / `sceKernelMapDirectMemory` with type 3, protection 0x33 [R off/chat/engine.c `reserve_garlic`].
- Every token: "~400 compute dispatches (embed, per layer: norm, q/k/v, q/k norm + RoPE + cache, attention, o, add, norm, gate/up, SiLU x up, down, add; final norm, logits, sample), each followed by CS_PARTIAL_FLUSH and an ACQUIRE_MEM that drops stale L1 / scalar cache lines; then an end-of-pipe event writes a label the CPU polls" [R off/chat/engine.c lines 1–8].
- Submission goes through Sony's `sceGnmSubmitCommandBuffers`, the low-level call that takes raw command buffers. The app starts from Sony's default hardware state (`sceGnmDrawInitDefaultHardwareState350`) and then sets the compute registers itself (`SH_PGM_LO`, `SH_PGM_RSRC1`, thread masks and so on) [R off/chat/engine.c `begin`, `submit_go`].
- Up to 40 token steps go into one submission (`STEPS_PER_SUBMIT 40`) [R off/chat/engine.c].
- Cache coherency is handled by hand. Quote: "The GPU's L2 is write-back and does not see the CPU's writes: invalidate it ... when a submission starts ... and write it back before the end-of-pipe label" [R off/chat/engine.c].
- Before it reads gigabytes of weights, the app runs a GPU self-test on the console ("does this console's GPU do the right thing?") [R off/chat/engine.c `gpu_selftest`]. User logs show it passing: "16384 values, 4 dispatches in 2 submissions, 0.013 ms GPU" [R issue #11].

### 2.3 How the kernels are written and compiled

- Language and compiler: OpenCL C 1.2 without its standard headers, compiled by Zig's bundled clang: `-target amdgcn-amd-amdhsa -mcpu=bonaire -O3 -ffast-math` [R off/pc/gpu.py lines 177–183]. Bonaire is the desktop chip closest to the PS4's GCN "gfx701" GPU [R off/shaders/qwen35.cl header].
- Two hardware quirks the authors found, both quoted. "FLAT instructions hang the PS4's GPU", so `-flat-for-global` is disabled. "ds128 is broken on the PS4's GPU", so the compiler is stopped from using 128-bit shared-memory loads [R fork/pc/maple/build_kernels.py; same flags in off/pc/gpu.py]. A separate team running llama.cpp on PS4 Linux confirmed the second quirk: "ds_read_b128/ds_write_b128 return wrong LDS data on the PS4 GPU explained a bug we'd been chasing" [R issue #10].
- The compiled ELF object is unpacked by `pc/export_chat.py` (official) or `pc/maple/build_kernels.py` (fork) into `kernels.bin`: one record per kernel (entry point, the RSRC1/RSRC2 register words, user SGPRs), plus the code. Builds that need scratch memory (register spills) are refused [R off/pc/export_chat.py, fork/pc/maple/build_kernels.py].
- Self-tuning at start-up. For each matrix shape, the engine times several kernel variants and keeps the fastest whose result matches the reference: `mm_tune` for the prompt kernels, `swar_tune` for the decode kernels. This takes "~1 s at start-up" [R off/chat/engine.c].

### 2.4 Memory: what homebrew gets and where everything sits

| Item | Base / Slim PS4 | PS4 Pro, native mode | Source |
|---|---|---|---|
| Direct memory the app sees | 4608 MiB | 5120 MiB | [R issue #11, #5 logs] |
| GPU block Garlic reserves | 4512 MiB (cap 4608, minus a 64 MiB margin for system dialogs) | 4704 MiB (cap 4736) | [R off/chat/engine.c `reserve_garlic`; issue #5] |
| Language model loaded, 16K context | 4119 MiB used | 4127 MiB used | [R issue #11, #5] |
| Plus voice model and MTP head | 4494 of 4512 MiB | 4502 of 4704 MiB | [R issue #11, #5] |
| System RAM left over | 433 MiB at start, ~36 MiB once everything is loaded | 35 MiB | [R issue #11, #5] |

On the Pro, the extra 512 MiB of RAM is deliberately left outside the GPU block. Quote: "Cap at 4608 MiB so on PS4 Pro in Neo mode the extra 512 MiB of RAM stays free for flexible memory (Parakeet ASR, Python, network)" [R off/chat/engine.c].

Where the 9B model's parts sit. This comes from decoding the shipped index `off/chat/assets_9b/model.idx` [R + I arithmetic]:

| Part | Format | Size | Where |
|---|---|---|---|
| All 32 layers' matrices except MLP gate/up, plus the output head (lm_head, 248,070 rows) | q4s, 4-bit | 2532 MiB (head 545 MiB of it) | GPU memory |
| MLP gate/up, all 32 layers | q3s, 3-bit | 1344 MiB | GPU memory |
| Norms and other small tensors | fp32 | 4 MiB | GPU memory |
| **Total in GPU memory** | | **3880 MiB (3.79 GiB)** | |
| Input embedding (one row per token) | q4row, 4-bit | 546 MiB | **On disk.** The CPU reads each token's row from the file, with a 4096-row cache in RAM (`ROW_CACHE 4096`) [R off/chat/engine.c, off/chat/engine.h `cpu_embed`] |
| MTP head plus draft rows | q4s | 0.20 GiB file; 234 MiB in memory | GPU memory, borrowed from the voice model's slot outside voice mode [R off/chat/engine_spec.inc header; issue #11] |
| Attention cache (TurboQuant), 16K context | 4-bit | 66 MiB per 8K positions, plus a 96.5 MiB second block | GPU memory [R off/chat/engine.c] |
| Gated DeltaNet state, 24 layers | fp32 | 50.25 MiB ("50.25 MiB for the 9B") | GPU memory [R off/chat/engine.c line 1144] |
| Speech-to-text weights | 4-bit | 338 MiB | **Flexible (system) memory**, which the GPU can also read. Quote: "no room in GPU memory (the 9B with T3): the weights in flexible (system) memory, where the GPU reads them" [R off/chat/engine.c] |

The shipped file `qwen3.5-9b-q4s.bin` is 4.32 GiB [R off/README.md], which matches the sum above.

### 2.5 The quantisation scheme

Quantisation means storing each weight in fewer bits, with a shared scale per small block of weights.

- **Q4** (`pc/q4.py`): blocks of 32 weights, `q = round(w / d) + 8` in 0..15, one fp16 scale `d` per block, so 4.5 bits per weight. The scale maps the block's largest-magnitude weight to −8 [R off/pc/q4.py]. An error-minimising variant (`quantize_q4_mse`, which tries five scale factors) exists in the same file.
- **Q3** (`pc/q3.py`): blocks of 32, `q = round(w / d) + 4` in 0..7, an fp16 scale "picked among a few candidates to minimise the block's squared error" (factors 1.0 down to 0.7). That is 12 bytes of bits plus 2 bytes of scale per block: "3.5 bits per weight" [R off/pc/q3.py].
- **Which tensors get which:** "MLP gate/up q3i (... error-minimising scale) ... other matrices q4i ..., including the untied output head (lm_head); input embedding q4 rows kept OUT of GPU memory" [R off/pc/modal_qwen35_9b.py header]. The README gives the reason: "Storing everything in Q4 would take about 384 MiB more, which the console does not have free" [R off/README.md].
- **How the split was chosen:** by memory, not by a quality search. The converter can keep some layers' gate/up at 4 bits: "gate/up layers that stay q3i ... when the memory does not reach for all: --q3=12-19 or --q3=none". The default is `0-31`, meaning all 32 layers at 3 bits [R off/pc/convert_9b_q4s.py]. The release file confirms it: 32 q3s tensors [R model.idx].
- **q4s / q3s** are the same bits rearranged into a "SWAR" layout. Two rows' 4-bit weights share one 32-bit word, multiplied against 8-bit activations: "two products per v_mad_i32_i24". The relayout is "bit for bit the same weights" [R off/shaders/spec.h, off/pc/convert_9b_q4s.py].
- **Trimmed, reordered output head.** The lm_head rows are reordered by token frequency (`pc/vocab_order.npy`). Only 250 of 248,320 rows are dropped (248,070 kept) [R model.idx + vocab_order.npy header]. The first 32,768 rows serve as the draft head's vocabulary [R off/shaders/spec.h].
- **Activations** (the numbers flowing between layers) are quantised to int8 per block of 32 for the SWAR products: `dx = max|x| / 127` [R off/shaders/spec.h].
- **Measured quality loss:** not stated in the repo. The only check is a per-matrix numeric comparison (`--check`: "relative error of q4 vs bf16" on a few rows) [R off/pc/convert_9b_q4s.py]. No perplexity or benchmark comparison is published. One user saw it "followed the supplied facts without inventing a username, lockout, cause, or remediation" on an evidence-constrained prompt [R issue #2]. That is one anecdote, not a measurement.

### 2.6 How Qwen3.5's architecture is used

- **Layer layout.** Qwen3.5-9B has 32 layers. Every fourth is full attention (heads of 256, RoPE on the first 64 dimensions, a sigmoid output gate). The other 24 are **Gated DeltaNet**, a "linear attention" layer that keeps a fixed-size 128 × 128 state per head instead of a growing cache [R off/shaders/qwen35.cl header; model.idx full_mask 0x88888888].
- **Why it helps.** Only 8 of 32 layers need an attention cache that grows with the conversation, so 16K tokens of context costs about 162 MiB [R off/chat/engine.c] instead of four times that [I].
- **The cost.** The recurrent state cannot simply be cut back to an earlier position. The engine saves and restores the DeltaNet state explicitly (`engine_state_copy`) for "think" mode and for the fork's prompt cache. Verification during speculative decoding "does not store the states" and commits only the accepted tokens (`conv_commit`, `delta_rows_v`) [R off/chat/engine.h, off/chat/engine_spec.inc header].

### 2.7 Speculative decoding with the MTP head

In plain terms: a small extra layer that ships with Qwen3.5 (the **multi-token-prediction head**, MTP) guesses the next one to three tokens cheaply. The full model then checks all the guesses in a single pass. Reading the weights is the expensive part, and one pass costs about the same whether it checks one token or three. So every accepted guess is nearly free.

- **Mechanism.** The head takes the 9B's final hidden state at position i and the embedding of token i+1, runs one full-attention layer with its own 4-bit cache, and uses the lm_head to propose token i+2. It chains up to `K_MAX` steps, and stops proposing when its top probability is below a threshold θ [R off/chat/engine_spec.inc header].
- **The cycle.** "V: the 9B over [tok, d_1..d_K] ... spec_accept on the GPU (exact: the output follows the same distribution as one token at a time) ... D: the MTP head over the j + 1 new pairs ... and the draft chain" [R off/chat/engine_spec.inc]. Acceptance is the standard exact rule, "min(1, p/q), else the residual max(0, p - q)", so output quality does not change [R off/shaders/spec.h].
- **Defaults.** θ = 0.5. Drafts per step K = 2 on a base PS4, 3 on a Pro. Both can be changed in `/data/garlic_spec.txt` [R off/chat/engine_spec.inc lines 113–125].
- **Gain.** Without the head "the app still runs, at about 21 tokens/s instead of 31–39" [R issue #4, author's comment]. That is about 1.5–1.9×. A user log shows 1.87 tokens per cycle with 70% of drafts kept on Portuguese chat (34.9 tokens/s), and 2.49 tokens per cycle with 82% kept on code (42.7 tokens/s). Each cycle cost 47.6–51.5 ms of GPU time plus about 4 ms [R issue #11]. A cycle checking three tokens costs about what one plain token costs (~48 ms at 21 tokens/s) [I]: the model is limited by reading weights from memory.
- **Voice mode** drops chat to about 22 tokens/s, "because the voice model takes the memory that speculative decoding uses" [R off/README.md].
- The 4B build has no MTP: "its own MTP head is not converted" [R off/chat/engine.h].

### 2.8 Context limit and prompt speed

- **16,384 tokens.** That is positions 0..8191 in one TurboQuant block plus 8192..16383 in a second "lendable" block. Voice mode borrows the second block (96 MiB), which halves the context to 8192 [R off/chat/engine.c, issue #11 log]. Qwen3.5's own limit is far higher (262K per secondary coverage [S]); memory is what sets 16K.
- **TurboQuant cache** (Zandieh et al., arXiv 2504.19874). Each key/value head vector is rotated by a Walsh–Hadamard transform with fixed random signs, then each coordinate is snapped to one of 16 precomputed levels: 4 bits plus one scale per vector, "No calibration". Quote: "8.25 MiB per layer and block of 8192 positions with 4 kv heads (fp16 k + int8 v: 24.1 MiB)", so about 2.9× smaller [R off/shaders/attn_tq.h, off/pc/turboquant.py]. It can be turned off with `/data/garlic_tq.txt` = 0 [R off/chat/engine.c].
- **Prompt reading in batches.** "Up to 32 prompt tokens go through each layer together: the matrices are read and unpacked once for all of them ... the Gated DeltaNet state stays in registers across the tokens" (64 tokens on a Pro) [R off/shaders/prefill.h, off/chat/engine.c].
- **Measured prompt speed.** About 86 tokens/s on a Pro in base mode, 117 tokens/s in native mode [R issue #5]. The author's own base-PS4 figure is not stated. First token after ~0.7 s on a short prompt [R issue #11].

### 2.9 What the native PS4 Pro mode changes

From the commit message: "on a Pro, the engine uses shader engines 2 and 3, prompt batches of 64 rows and three MTP drafts. A base or Slim console keeps its values" [R off commit dea60dc]. In code, it sets the thread mask for shader engines 2–3 (`SH_STATIC_THREAD_MGMT_SE2`) when `sceKernelIsNeoMode()` is 1, uses `pf_rows = 64` and K = 3, and raises the memory cap to 4736 MiB [R off/chat/engine.c, engine_spec.inc]. A user measured the same console in both modes [R issue #5]:

| | Base-compatible mode | Native mode |
|---|---|---|
| GPU block | 4512 MiB | 4704 MiB |
| Prompt reading | ~86 tokens/s | ~117 tokens/s |
| Writing (with MTP) | 35.1–41.2 tokens/s | 40.2–55.9 tokens/s |

The README says "up to 60" [R off/README.md]. That is the author's best case; no user log shows 60.

### 2.10 Dead ends and things that did not work (repo only)

The author says the dead ends are written up in the paid guide [R off/README.md]. In the repo itself:

- All-Q4 does not fit: it needs 384 MiB more [R off/README.md].
- Voice plus MTP do not fit together, so voice mode loses MTP [R off/README.md].
- In the fork, for the ternary kernel: "bigger groups and per-wave row loops gave wrong rows" [R fork/shaders/maple.cl].
- The FLAT and ds128 hardware bugs (section 2.3).
- A one-group sampler was too slow ("read all 152k logits on one compute unit: 0.7 ms") and was replaced by a two-step sampler [R fork/shaders/maple.cl].
- Anything further is not stated.

### 2.11 How the published speeds were measured

- "Speeds were measured on a base/Slim PS4" [R off/README.md], on firmware 11.52; the demo video runs at temperature 0, while the chat defaults to 0.7 [S garlicllm.dev]. Which prompts were used: not stated.
- The app logs its own figures ("api: 84 tokens in 2.4 s (34.9 tokens/s)", "spec: ... tokens per cycle ... drafts kept") to `/data/ps4ai_log.txt` [R issue #11, off/chat/main.c]. That makes user reports checkable.
- **Independent reports:** Slim, firmware 12.50: "30-40 tok/s even after having 4k of the 16k context occupied" [R issue #8]. Base, 13.50: 34.9 and 42.7 tokens/s [R issue #11]. Pro, 11.00: 35–56 tokens/s [R issue #5]. A user (#9) also converted an "abliterated" (refusal-removed) 9B with the `pc/` scripts and ran it. These match the author's claims.

### 2.12 The conversion pipeline

1. `pc/modal_qwen35_9b.py` runs on **Modal**, a paid cloud service (`cpu=16, memory=65536`, 2-hour timeout). It downloads `Qwen/Qwen3.5-9B` safetensors from Hugging Face, quantises them (gate/up to q3i, the rest to q4i, the embedding to q4row) and writes `qwen3.5-9b-mix.bin` plus a JSON index. It also has a `reference` entry point for a reference run [R off/pc/modal_qwen35_9b.py]. The README says 32–64 GB of memory is needed [R off/README.md].
2. `pc/convert_9b_q4s.py` (local) relays every matrix to the SWAR q4s/q3s layout, trims and reorders the lm_head, and writes `qwen3.5-9b-q4s.bin` plus `model.idx`. It fetches individual bf16 tensors from Hugging Face by HTTP byte range when a layer's gate/up should be 4-bit. `--mtp` writes the MTP head and its draft rows; `--check` compares the result against the source [R off/pc/convert_9b_q4s.py].
3. Kernels: `shaders/*.cl` → Zig clang → ELF → `kernels.bin`. They are already in `chat/assets_9b/`, so a build does not need step 1 or 2 [R off/README.md].
4. `build_chat.py` builds the PKG (Windows scripts; OpenOrbis toolchain, Zig, .NET) [R off/README.md].

**Input:** Hugging Face safetensors (bf16). **Output:** a custom flat binary plus an index. Not GGUF. NumPy reference implementations (`pc/qwen3_ref.py` and others) check the GPU's output [R off/README.md].

---

## 3. How the fork works

### 3.1 In plain terms

The fork turns the PS4 into a headless "inference box" on the home network. The console loads one model and only turns token numbers into token numbers. A companion program on the computer handles the chat template, the tokenizer and tool calls, and presents a normal OpenAI- or Anthropic-style API on `127.0.0.1:8000` [R fork/docs/SERVER.md]. The fork also adds a whole new engine for Maple Preview.

### 3.2 Maple Preview: the model

| | Value | Source |
|---|---|---|
| Size | 20B total, about 1B active per token | [S model card] |
| Layers | 24: 256 experts, 8 used per token, expert width 512 | [S config.json] |
| Attention | 3:1 sliding-window (512 tokens) to global; global layers use no RoPE | [S config.json, card] |
| Shape | hidden 2048, 16 query heads, 4 KV heads, head 128, vocabulary 151,936 (Qwen2 tokenizer) | [S config.json] |
| Context | 131,072 tokens claimed | [S card] |
| Licence | MIT | [S card] |
| GGUF files | TQ1_0 + Q4_K head 4.64 GiB; TQ1_0 + FP16 head 5.06; TQ2_0 + Q4_K head 5.50; TQ2_0 + FP16 head 5.91 | [S GGUF card] |
| Claims | "SOTA reasoning for its weight class", "218 tok/s M4 Mac mini" (separate on-device runtime); CPU llama.cpp on M5 Pro 231–253 tokens/s decode with the Q4_K head | [S cards] |
| Admitted weaknesses | "this preview is focused primarily on raw reasoning and, as such, may underperform on agentic benchmarks"; "received minimal post-training for agentic tasks and only small-scale general reinforcement learning" | [S card] |

Its benchmarks are maths and code reasoning (LCBv6, AIME, HMMT, GPQA-D) [S card]. None measures faithful summarisation, which is our task. It is a "reasoning" model with a thinking prefix in its chat template [S deepgrove llama.cpp page].

### 3.3 How 20B parameters fit

- **Ternary weights.** Each weight is −1, 0 or +1, plus one fp16 scale per 256 weights. TQ1_0 packs 5 "trits" per byte: "54 bytes per 256 weights", about 1.69 bits per weight [R fork/pc/maple/gguf_maple.py, convert_maple.py].
- **No re-quantisation.** "Nothing is re-quantized: the ternary bits are the GGUF's own, only rearranged for the PS4's GPU" [R fork/docs/SERVER.md].
- **Everything resident.** "the weights, whole, into GPU memory" [R fork/chat/engine_maple.inc]. `maple-ternary-t1i.bin` is 4.3 GB "loaded into GPU memory" [R fork/docs/SERVER.md]. **Experts are not paged from disk.** All 256 experts per layer are always in memory. Per token, a router picks 8 per layer: "router logits (f16); top-8; gate|up for the 8 experts" [R fork/chat/engine_maple.inc header].
- **Embedding on disk.** `maple-embed.bin` (0.6 GB, f16 rows of 2048) is "read from disk as needed", with "recently used embedding rows in RAM": 8192 rows, 32 MiB (`MP_ECACHE_ROWS`). Missing rows are "read in file order first (fewer seeks on the hard disk)" [R fork/docs/SERVER.md, engine_maple.inc].
- **Output head:** Q4_K, the full vocabulary, kept from the GGUF [R fork/shaders/maple.cl].
- **Attention cache:** fp16, not 4-bit. The global layers hold 16,384 positions each. The sliding layers use a ring of 576 positions [R fork/chat/engine_maple.inc]. My estimate is 6 global layers × 32 MiB ≈ 192 MiB [I].

### 3.4 The kernel tricks (quoted from the source)

- **Tile-interleaved ternary matrices with lookup-table decoding.** "Rows in tiles of 64, dword-interleaved ... one load fetches 256 contiguous bytes for 64 rows. A group (4 waves) takes one tile ... the input is staged in LDS once per 64 rows and read at uniform addresses (broadcast)." Decoding: "Decode by table: lo[byte] = its first 4 trits + 1 as bytes, hi[byte] = the 5th + 1 ... v_cvt_f32_ubyteN makes each a float in one instruction; sum (t + 1) x - sum x = sum t x" [R fork/shaders/maple.cl lines 236–248]. In plain words: a byte holding five ternary weights is turned into numbers by a table lookup instead of arithmetic, and the "+1 offset" trick lets the kernel use unsigned bytes.
- **Batched prompt.** 128 tokens per pass, "experts grouped by token". A `moe_lists` kernel lists, per expert, which tokens chose it, so each expert's weights are read once for all of them [R fork/docs/SERVER.md, maple.cl lines 698–784].
- **Two-stage sampler.** The one-group sampler "read all 152k logits on one compute unit: 0.7 ms". The replacement splits the vocabulary into 1024-logit groups, then picks the best of the groups' winners [R fork/shaders/maple.cl lines 568–623]. At 8.7 ms per token, 0.7 ms was about 8% [I].
- **A built-in "kernel lab"** times the expert product with parts removed (loads only, setup only, maths only, raw stream) to see what limits it [R fork/chat/engine_maple.inc, maple.cl lines 859–953]. The resulting numbers are logged on the console, not published.
- **No MTP / speculative decoding** for Maple: not present in the engine [R fork/chat/engine_maple.inc, I from its absence].

### 3.5 Prompt cache, system-prompt cache, binary protocol, discovery

- **Prompt cache.** "raw_ids holds every token the engine has read ...; a new prompt that starts with all of them only reads its new tokens." For Qwen3.5, the saved DeltaNet state is put back, because "recurrent layers cannot simply be cut back" [R fork/chat/api_run.inc]. For Maple, the cache saves the sliding layers' rings: "what a position depends on besides the global caches (which are written by position) is the sliding layers' rings" [R fork/chat/engine_maple.inc].
- **System-prompt cache.** "A second copy at the end of the system prompt ...: a new conversation of the same agent repeats the system prompt but not the turns after it" [R fork/chat/api_run.inc]. Reported effect: "about 1 s instead of a minute for an 8K-token agent prompt" [R fork/docs/SERVER.md].
- **`POST /v1/raw`.** The body is `"GRW1"`, token count, max_new, temperature, seed, stop ids, then the prompt ids. The reply streams lines: `c <reused> <prompt>`, `p <read> <seconds>`, `t <id> ...`, `d <stop|length|cancel> <n> <seconds>` [R fork/chat/api_run.inc]. **Why the text side moved to the computer:** "the console only does the maths". Chat templates (Jinja), tool-call parsing and both API dialects are much easier in Python or Swift than on the console, and the companion can render "the model's own chat template" exactly [R fork/docs/SERVER.md, fork/proxy/proxy.py header].
- **Discovery.** A UDP announcement on port 8099 every 2 s, "GARLIC1 <port> <model>". There is no authentication on the console's port 8080 or on the announcement [R fork/docs/SERVER.md].

### 3.6 What the fork's author measured, and how

Base PS4 only, through `proxy/bench.py`. It runs a short answer, a long generation, a long prompt and a cache follow-up, then reads the console's own `[maple]` profiler lines over FTP [R fork/proxy/bench.py header, fork/docs/SERVER.md]:

| | Reported |
|---|---|
| Writing, short context | ~104 tokens/s (GPU 8.7 ms per token) |
| Writing at 8K / 14K | ~80 / ~78–85 tokens/s |
| Reading a cold prompt | ~200 tokens/s at the start, ~125 at 14K |
| Follow-up turn | 0.3–1 s |
| Qwen3.5-9B on the same build | 34–40 tokens/s |

Nobody else has posted results for the fork. It is one day old with six commits, and the only outside mention is the author's own announcement [R issue #17]. "PS4 Pro untested" [R fork/docs/SERVER.md].

**My estimate of why Maple is ~3× faster** [I]: per token it reads roughly 180 MB of ternary attention and expert weights, plus about 175 MB of Q4_K head. That is ~0.36 GB per token, against ~3.8 GB per verification cycle for the 9B. So the PS4 is far from its memory-speed limit on Maple (about 41 GB/s effective against about 85 GB/s for the 9B), which points to fixed per-dispatch overhead or kernel efficiency as Maple's ceiling. The PS4's 176 GB/s peak bandwidth is a public specification, not stated in either repo.

### 3.7 Known limits and the fork's own reliability warning

- "16K context. Going further needs an 8-bit attention cache (the PS4's 4.5 GB is nearly full)." "Base PS4 tested. PS4 Pro untested." [R fork/docs/SERVER.md]
- Quote: "Maple is a small model (1B active parameters). With shell access it will sometimes run commands that make no sense. In testing, it uninstalled the very agent that was driving it (`brew uninstall`)." [R fork/docs/SERVER.md]

---

## 4. The tricks, and where each one transfers

"Laptop" = GTX 1650 4 GB + 7.3 GB RAM with llama.cpp Vulkan. "Phone" = Fold 4. "Consoles" = PS4 Pro / PS5 / others.

| # | Trick | What it does | Gain (source) | Needs | Laptop (llama.cpp) | Phone | Other consoles |
|---|---|---|---|---|---|---|---|
| 1 | **MTP speculative decoding** | A built-in draft head guesses 1–3 tokens; the full model checks them in one pass, exactly | ~21 → 31–39 tokens/s, ~1.5–1.9× [R issue #4]; 1.87–2.49 tokens/cycle [R issue #11] | A model shipped with an MTP head (Qwen3.5, Qwen3.6, Gemma 4); spare memory (~234 MiB on PS4) | **Yes, in mainline.** PR #22673 merged 16 May 2026: `--spec-type draft-mtp --spec-draft-n-max 2`; the head loads from the same GGUF (Unsloth `Qwen3.5-*-MTP-GGUF`). Reported 1.3–1.85× on CUDA; **one Vulkan user got garbage output** (it depended on #22400, not yet on Vulkan then); prompt reading gets slower; `--parallel 1` only [R PR #22673, S Unsloth] | Possible with llama.cpp on CPU; untested [I] | PS5LM uses llama.cpp, so in principle [I] |
| 2 | **Mixed precision by tensor size** | The biggest matrices (MLP gate/up) at 3.5 bits, the rest at 4.5 | Saves 384 MiB, which made the 9B fit [R off/README.md] | A per-tensor quantiser | **Yes**: `llama-quantize --tensor-type ffn_gate=q3_k ... --output-tensor-type --token-embedding-type --imatrix` [R llama.cpp tools/quantize/README.md]; Unsloth "UD" files already do something similar [S] | Same files | Same |
| 3 | **Input embedding off the GPU** | The token lookup table stays on disk or in CPU RAM; one row is fetched per token | 546 MiB of GPU memory freed for the 9B [R model.idx]; 0.6 GB for Maple [R fork/docs/SERVER.md] | A big vocabulary (Qwen3.5: 248K tokens) | **Already the default, I believe**: llama.cpp keeps `token_embd` on the CPU (I did not re-verify this). Other tensors can be pinned with `-ot` [R llama.cpp server README] | n/a | n/a |
| 4 | **4-bit attention cache (TurboQuant)** | Rotate, then 4-bit codebook per vector; no calibration | 2.9× smaller cache, so 16K context fits [R off/shaders/attn_tq.h] | Attention layers with head size 256 (as written) | **Partly**: `-ctk/-ctv q4_0, q8_0, iq4_nl...` [R llama.cpp server README]. Plain block quantisation, not TurboQuant; a third-party "turboquant" llama.cpp fork exists [S search, unverified]. Qwen3.5 has only 8 attention layers, so the cache is small anyway [I] | Yes | Yes |
| 5 | **Hybrid architecture choice** | Pick models whose context costs little (Gated DeltaNet, sliding window) | 16K context in ~162 MiB [R off/chat/engine.c] | Model choice | Yes: choose Qwen3.5 or Maple-type models | Yes | Yes |
| 6 | **Batched prompt reading** | Read each matrix once for 32–128 prompt tokens | Prompt ~86–117 tokens/s (9B) [R issue #5]; ~200 tokens/s (Maple) [R fork] | Kernels written for it | **Built in** (`-b`, `-ub` batch sizes) | Built in | Built in |
| 7 | **Prompt / system-prompt cache** | Do not re-read what the model has already read | Follow-up 0.3–1 s; 8K system prompt ~1 s vs about a minute [R fork/docs/SERVER.md] | Same prefix across requests; state save for recurrent layers | **Yes**: `cache_prompt` (default on), `--cache-reuse`, `--cache-ram`, `/slots/{id}?action=save/restore` with `--slot-save-path`, context checkpoints `--ctx-checkpoints` [R llama.cpp server README]. Our bench should put the fixed instructions first | Depends on app | Yes |
| 8 | **Ternary MoE model** | Many weights stored, few used per token, each weight ~1.7 bits | Maple ~104 vs 9B ~35 tokens/s [R fork] | A ternary-trained model (Maple Preview) | **Possibly**: mainline llama.cpp has the `maple` architecture (PR #27000, CPU-tested) and Vulkan has TQ1_0/TQ2_0, including the MoE kernel (`mul_mat_vec_id`, PRs #25850, #27765). **No CUDA kernels** [R llama.cpp source]. Whether Maple runs correctly on Vulkan GPU is unverified | Yes on CPU (TQ1_0 has an ARM dot-product path [S PR #8151]) | Yes |
| 9 | **SWAR int4×int8 products, LUT ternary decode, tile-interleaved layouts, start-up autotuning** | Hand-tuned GPU maths for one chip | Not stated separately | Writing your own kernels | **No.** llama.cpp has its own kernels [I] | No | Only for an engine rewrite |
| 10 | **Hand-written PM4 command buffers** | Drive the GPU with no API | The whole project depends on it [R] | No usable compute API | **No** (Vulkan exists) | No | PS4 only; PS5LM uses Vulkan/RADV instead [S] |
| 11 | **Moving the text side off the device** | Device does token ids only; the PC does templates and tools | Simpler console code; exact chat templates [R fork] | Two machines | Not needed (llama-server does both) | Could serve the phone the same way [I] | Yes |
| 12 | **Self-checks against a NumPy reference** | Validate each kernel on the device before use | Correctness, not speed [R both] | Discipline | Our bench plays this role | — | — |

---

## 5. Bigger models: the memory arithmetic

### 5.1 The budget

- GPU block: **4512 MiB** (base / Slim) or **4704 MiB** (Pro native) [R issue #11, #5].
- Garlic's non-weight overhead with a 16K context: 4119 − 3880 = **~240 MiB** (attention cache 162 MiB, DeltaNet state 50 MiB, command buffers, kernels, activations, RoPE table) [R + I].
- MTP head: 234 MiB if used [R issue #11].
- **Weight budget, text-only, no MTP:** 4512 − 240 ≈ **4270 MiB ≈ 4.48 GB**. **With MTP:** ≈ **4.24 GB**. Pro native: add ~0.2 GB [I].
- Free extras: the input embedding can live on disk, and flexible system memory (~0.3–0.4 GB free at start) is GPU-readable but already used by speech-to-text in Garlic [R off/chat/engine.c, issue #11]. Its GPU read speed was measured by the app (`engine_flex_test`), but the result is not published.

### 5.2 Parameter ceilings for weights resident in GPU memory

Parameters = budget in bytes × 8 ÷ bits per weight. The embedding table comes on top, from disk. All rows are [I].

| Format (bits per weight incl. scales) | With MTP (4.24 GB) | Without MTP (4.48 GB) | Real example |
|---|---|---|---|
| Q4 at 4.5 bpw (Garlic q4) | 7.5B | 8.0B | |
| Garlic mix ≈ 4.1 bpw | 8.3B | 8.7B | Qwen3.5-9B: 7.94B in GPU + 1.02B embedding on disk = 8.96B [R model.idx + I] |
| Q3 at 3.5 bpw (Garlic q3) | 9.7B | 10.2B | |
| 2-bit class, ~2.6 bpw (Q2_K-like) | 13.0B | 13.8B | |
| ~2.06 bpw (IQ2_XXS, TQ2_0) | 16.5B | 17.4B | |
| Ternary TQ1_0, 1.69 bpw | 20.1B | 21.2B | Maple: 4.3 GB resident for ~20B [R fork] |

Longer context eats into these numbers. For Maple, every 16K tokens of fp16 global cache costs ~192 MiB [I], which is why "going further needs an 8-bit attention cache" [R fork/docs/SERVER.md]. In a dense model, going below ~3 bits normally costs a lot of accuracy; that is general knowledge, not measured here [I]. Ternary is different only when the model was *trained* ternary, as Maple was [S card].

### 5.3 Mixture-of-experts: what limits it

- **Total weights must be resident.** Neither project pages experts; the fork loads "the weights, whole" [R fork/chat/engine_maple.inc]. So the total parameter count, not the active count, must fit the table above.
- **Paging experts from the hard disk** is not attempted by anyone. My rough arithmetic says it would be hopeless [I]: Maple reads ~180 MB of expert and attention weights per token. Even with a 90% hit rate in a RAM cache, ~18 MB per token from a laptop-class console hard disk (~100 MB/s sequential, worse when random; general knowledge, not measured here) gives a few tokens per second at best.
- **Routing overhead** is small but not free. Top-8 runs as a one-group kernel kept "rolled" because "every line of its code is an instruction-cache miss" [R fork/shaders/maple.cl]. Total cost: not stated.

### 5.4 What the authors say about going bigger

- The official author, asked about Qwen3-Coder-Next: "an 80B model ... Even at 4 bits that's around 45 GB, and a PS4 app gets about 4.5 GB of GPU memory. So it's roughly ten times too big. It's also a MoE model, which Garlic's engine doesn't run yet." What does fit: "a coding fine-tune of Qwen3.5-9B, because it has exactly the same tensor shapes ... you only convert the weights with the two scripts in pc/ ... treat it as 'should work'" [R issue #4].
- On swapping models generally: "a model with a different architecture would need new code, not just new weights" [R issue #3].
- The fork: "16K context. Going further needs an 8-bit attention cache (the PS4's 4.5 GB is nearly full)" [R fork/docs/SERVER.md].

### 5.5 Candidate models

| Model | Total / active | Size in a fitting format | Fits PS4? | What porting needs | Confidence |
|---|---|---|---|---|---|
| Qwen3.5-9B (stock) | 9B dense | 4.32 GiB file, 3.79 GiB on GPU | Yes, shipping | Nothing | [R] |
| Qwen3.5-9B fine-tunes (coding, abliterated, domain) | 9B | Same | Yes | **Conversion only** (Modal step + `convert_9b_q4s.py` + rebuild); the MTP head may accept fewer drafts on a fine-tune | Abliterated variant confirmed running [R issue #9]; coding fine-tune "should work" [R issue #4] |
| Qwen3.5-4B | 4B | `qwen3.5-4b-q4i.bin` | Yes | Build with `--4b`; no MTP; not released | [R off/README.md] |
| Maple Preview | 20B / ~1B | 4.3 GB GPU + 0.6 GB disk | Yes (fork) | Fork build from source | [R fork] |
| Qwen3.5-9B with all gate/up at 4 bits | 9B | +384 MiB | **No**, unless MTP is dropped (frees 234) and something else is too | Conversion flag `--q3=none` | [R + I] |
| A dense ~12B model at ~2.6 bpw (any architecture) | 12B | ~3.9 GB | Barely | **New engine** (new kernels and layer code per architecture); quality at 2-bit doubtful | [I] |
| Qwen3.5-35B-A3B (MoE) | 35B / 3B | ~7.4 GB even at 1.69 bpw | **No** | — | [I] |
| gpt-oss-20b, Gemma 4 26B MoE | 21B / 3.6B; ~26B | ~5.5–6.5 GB even at 2 bits | **No** | — | [I] |
| Qwen3.5-27B / Qwen3.8-27B dense | 27B | 6.8 GiB at IQ2_XXS (PS5LM) | **No** (PS5 only) | — | [S PS5LM coverage] |
| Other ternary models (BitNet-class, a "Ternary-Bonsai-8B" GGUF seen in search) | ≤8B | ~2 GB | Yes | New engine per architecture; smaller than the 9B, so no gain for us | [S, unverified] |

**PS4 Pro:** +192 MiB of GPU block in native mode [R issue #5], so about +0.4B parameters at 4 bits or +0.9B ternary [I]. The author leaves the Pro's extra 512 MiB for system memory on purpose [R off/chat/engine.c]. Raising that cap is speculation, and would starve speech-to-text and Python.

**PS5 (PS5LM):** a different approach. It is a port of llama.cpp itself, using its Vulkan backend on a community port of the open-source RADV driver. The native app gets "about 12 GiB of direct memory and the GPU" out of 16 GB. It runs Qwen 3.8-27B at ~20 tokens/s (UD-IQ2_XXS 6.8 GiB at 64K context, or UD-Q2_K_XL 9.2 GiB at 32K), with prompt reading at only 35–50 tokens/s [S PS5LM coverage]. These are community reports; the repository was not read. It matters to us only as proof that a ~2.5× bigger memory budget gives a ~3× bigger dense model, and that the llama.cpp-on-console route works without custom kernels. There is also a llama.cpp-on-PS4-Linux effort (Qwen3-0.6B at 75.9 tokens/s on a Pro after avoiding the ds128 bug) [R issue #10]. Nothing there runs a 9B as fast as Garlic.

**Most realistic "bigger" path on the PS4:** keep the 9B and improve its *fit* to our task (a fine-tune, converted with the existing scripts). Maple is bigger only in total parameters. Larger dense models do not fit at a quality worth having.

---

## 6. The same idea on the laptop and the phone

### 6.1 Laptop (GTX 1650 4 GB VRAM, 7.3 GB RAM, llama.cpp Vulkan)

Garlic's lesson for a 4 GB card: spend the bits where they matter, keep the token table off the GPU, and pick a model whose context is cheap.

| Model / file | Size [S Hugging Face listing] | Will it fit 4 GB? | Expected | Notes |
|---|---|---|---|---|
| Qwen3.5-4B Q4_K_M | 2.64 GiB (MTP version listed at 2.64) | Yes | ~30 tokens/s (owner's own figure) | Baseline |
| Qwen3.5-4B Q4_K_M + MTP head | as above | Yes | ~1.3–1.8× if the MTP path works on Vulkan; **risk of garbage output on Vulkan** [R PR #22673 thread] | Cheapest speed trick |
| **Qwen3.5-9B UD-IQ3_XXS** | 3.74 GiB (MTP version 4.0) | **Probably**, with the embedding (~0.5 GiB) on the CPU, an 8K context and a q8_0 cache [I]. Its attention cache is small (8 attention layers; ~32 KiB per token at fp16 [I]) | Decode ceiling ~128 GB/s ÷ ~3.2 GB ≈ 40 tokens/s; realistic 10–25 [I] | **The key "bigger" test** |
| Qwen3.5-9B UD-IQ2_M | 3.40 GiB | Yes | Faster, lower quality | Fallback |
| Qwen3.5-9B Q3_K_S / Q3_K_M | 4.02 / 4.35 GiB | No; partial CPU offload | One estimator site says ~2 tokens/s for Q4_K_M with offload [S]; a 1650 Ti user reported allocation trouble [S] | Avoid |
| Garlic-style custom mix (gate/up Q3_K, rest Q4_K, embedding Q4 on CPU) | ≈ 4.1 bpw on GPU ≈ 3.8 GiB [I] | Marginal | — | Needs the bf16 download (16.7 GiB) and `llama-quantize --tensor-type`; quantising with 7.3 GB RAM is slow but should work via mmap [I] |
| Maple Preview TQ1_0 + Q4_K head | 4.64 GiB | No, fully; try `-ngl 99 --n-cpu-moe N` or CPU only | CPU reports: ~88 tokens/s on an M4 (PR #27000), 231 tokens/s on an M5 Pro [S]. A Windows laptop CPU will be far slower; unknown | 5 GB file in 7.3 GB RAM is tight; Vulkan TQ1_0 MoE path is new and unverified for Maple |
| Qwen3.5-35B-A3B with experts on the CPU | ≥ ~11 GB at 2-bit | No (RAM) | — | Not possible here |

### 6.2 Phone (Fold 4, 12 GB RAM)

- The GPU path you have (LiteRT-LM, Gemma 4 E4B at ~11 tokens/s) does not take GGUF. GGUF on the phone's GPU crashed in your earlier test, so llama.cpp there means CPU only.
- With 12 GB RAM, the phone can hold more than the laptop. Qwen3.5-9B Q4_K_M (5.29 GiB) or Maple TQ1_0 (4.64 GiB) fit in RAM [I]. Speeds for either on a Snapdragon 8+ Gen 1 CPU: not found. My guess is a few tokens/s for the 9B and maybe 10–30 for Maple, whose ~1B active ternary weights suit a CPU [I]. That has to be measured.
- Prompt caching and MTP help on the phone exactly as on the laptop, if the app exposes llama.cpp's options.

---

## 7. Experiments, ranked from cheapest and safest to most ambitious

**⚠ = requires installing third-party console software or building it from source.** The owner decides these separately.

| # | Question | Device | Downloads | Risk | Time | Pass / fail, set in advance |
|---|---|---|---|---|---|---|
| E1 | Is a 3-bit 9B more faithful than the 4B at Q4 on *our* task, and does it fit 4 GB? | Laptop | Qwen3.5-9B UD-IQ3_XXS 3.74 GiB | Low (out-of-memory at worst) | ½ day | **Pass:** loads fully on GPU with ≥8K context, ≥8 tokens/s, and beats 4B Q4_K_M on the bench's faithfulness score by a margin fixed before the run (e.g. fewer unsupported claims). **Fail:** spills to CPU, or no quality gain |
| E2 | Does MTP speculative decoding work and pay on Vulkan? | Laptop | Qwen3.5-4B-MTP Q4_K_M 2.64 GiB (+9B-MTP IQ3_XXS 4.0 GiB if E1 passes) | Low; known Vulkan garbage-output risk | 2 h | **Pass:** ≥1.3× decode, temp-0 output identical to no-MTP on 20 prompts, acceptance ≥60%. **Fail:** garbage output or <1.15× |
| E3 | How much waiting does prompt caching remove on the bench? | Laptop | None | None | 2 h | **Pass:** with fixed instructions first and `cache_prompt` on, median time-to-first-token on repeat calls drops ≥50%. **Fail:** <20% |
| E4 | Is Maple's quality usable for plain-words explanation (judged on hardware we own)? | Laptop CPU/Vulkan | Maple TQ1_0 + Q4_K head 4.64 GiB; current llama.cpp | Medium (RAM pressure on 7.3 GB, slow) | ½–1 day | **Pass:** loads, runs the bench (speed irrelevant), faithfulness ≥ 4B Q4 with thinking handled. **Fail:** worse than 4B, or will not load. **If it fails, E8 is dropped** |
| E5 ⚠ | Official Garlic 1.20 through its API on the 47-minute bench | PS4 + laptop | 1.20 all-in-one PKG (~5.7 GB, third-party binary from garlicllm.dev; prebuilt, not built from source) | Low to console data (ordinary homebrew package [R off/README.md]); network API has no key unless `/data/garlic_api_key.txt` is set | ½ day | **Pass:** all requests complete with no stall; ≥25 tokens/s median; faithfulness ≥ laptop 4B Q4. **Fail:** stalls, or quality below the 4B |
| E6 | The heavily quantised 9B vs the 4B, same prompts | PS4 (from E5) + laptop | None beyond E1/E5 | None | 2 h after E5 | **Pass:** Garlic 9B ≥ laptop 9B IQ3_XXS and > 4B Q4 on faithfulness. Tells us whether Garlic's 4.1-bit mix beats llama.cpp's 3-bit |
| E7 | Garlic-style custom mixed quant on the laptop | Laptop | Qwen3.5-9B BF16 16.7 GiB; imatrix data | Low; disk and time | 1 day | **Pass:** fits 4 GB with 8K context and beats IQ3_XXS (E1) on faithfulness. **Fail:** does not fit or no gain |
| E8 ⚠ | The fork's Maple engine on the PS4 | PS4 + laptop | Build from source; fork code (1 day old, unreviewed); Maple GGUF 4.98 GB; Python proxy with `jinja2`, `tokenizers` | Medium (unreviewed code; unauthenticated LAN port; wasted effort if E4 failed) | 2–3 days | **Only if E4 passes.** **Pass:** 47-minute bench completes, ≥60 tokens/s, faithfulness ≥ Garlic 9B. **Fail:** any worse |
| E9 | Bigger-RAM models on the phone CPU | Phone | Maple TQ1_0 4.64 GiB or Qwen3.5-9B Q4_K_M 5.29 GiB; a llama.cpp Android build | Low; heat and battery | ½ day | **Pass:** ≥8 tokens/s with quality as in E1/E4. **Fail:** slower, or thermal throttling within 10 min |
| E10 ⚠ | A task-tuned Qwen3.5-9B on the PS4 via the official conversion | Cloud + PS4 | Fine-tune weights (bf16 ~17 GB); paid Modal run (64 GB RAM machine); full toolchain build | Medium (cost, effort, MTP mismatch) | 3–5 days | **Only if** a fine-tune beats stock Qwen3.5-9B in E1-style laptop tests first. **Pass:** runs on the PS4 at ≥25 tokens/s with the laptop-measured quality |

**E1.** This is the cheapest test of the owner's real question ("can we run bigger"), and it uses the laptop's existing `llama-server`. Run `-ngl 99 -c 8192 -ctk q8_0 -ctv q8_0`. Turn thinking off (`--chat-template-kwargs '{"enable_thinking":false}'`), as Garlic's API does [R off/README.md]. Watch the load log for anything left on the CPU. Score through the existing bench.

**E2.** Same server, plus `--spec-type draft-mtp --spec-draft-n-max 2 --parallel 1` [R PR #22673, S Unsloth]. MTP adds memory, so on the 9B it may break E1's fit. Test the 4B first. Compare outputs at temperature 0: with exact acceptance they should match. A mismatch means the Vulkan path is wrong.

**E3.** No download. Reorder the bench's prompt so the fixed system text and glossary come first and the per-minute read comes last. Then measure time-to-first-token cold versus warm. This is the fork's biggest practical trick, and llama-server already has it.

**E4.** Model quality does not change with hardware, so judge Maple here, slowly if need be. Test `-ngl 0` (CPU) first, then Vulkan with `--n-cpu-moe`. Maple is a reasoning model with a thinking prefix and admits weakness outside reasoning [S card]. Expect a fail on faithfulness, but measure it.

**E5.** Needs the console's model and firmware first: the README lists 9.00, 9.04, 11.00, 11.52, 12.02, 12.50, 13.52 and 14.00 [R off/README.md], plus 13.50 from a user [R issue #11]. Turn the API on with L3, set an API key, and point the bench at `http://<ps4>:8080/v1`. One request runs at a time, and each request clears the on-screen chat [R off/README.md]. The bench should send requests one after another, not in parallel.

**E6.** Pure analysis of E1 and E5 results. It answers the "how good is the squeezed 9B" question directly, on our task.

**E7.** Mirror Garlic's recipe in llama.cpp terms: `--tensor-type ffn_gate=q3_k --tensor-type ffn_up=q3_k`, the rest Q4_K, `--token-embedding-type q4_k`, with an importance matrix [R llama.cpp quantize README]. Only worth it if E1 shows the 9B is better but IQ3_XXS hurts.

**E8.** This means building console software from source and running a fork that is one day old and unreviewed. Its console port has no authentication [R fork/docs/SERVER.md]. Do it only if E4 shows Maple is good at our task, which its own author and Deepgrove both doubt.

**E9.** Optional. The phone has more RAM than the laptop and suits a ternary MoE on CPU. Use it only if the phone is to become a serving device.

**E10.** The "bigger in quality, same size" path. It requires a paid cloud step (Modal) and a source build. Worth it only if a fine-tune clearly wins on the laptop first.

---

## 8. What I could not verify

- The guide's contents: dead ends, kernel-level measurements, the quality loss of the q3/q4 mix. Not obtained, by instruction.
- Any perplexity or benchmark comparison of Garlic's quantised 9B against the original: not published in the repo.
- The base-PS4 prompt-reading speed of the official app: not stated by the author.
- "Up to 60 tokens/s" on the Pro: the author's figure; the best user log shows 55.9 [R issue #5].
- The fork's ~104 tokens/s and its cache timings: author-reported only; no independent run.
- The result of the app's flexible-memory bandwidth test (`engine_flex_test`): the code exists, the numbers are not published.
- Whether Maple runs correctly on llama.cpp's **Vulkan** backend: the architecture was merged as "CPU-only for now", and Vulkan gained TQ1_0/TQ2_0 separately. Nobody reports the combination. A third-party Maple GGUF card claims mainline cannot load *its* files [S].
- Whether llama.cpp's MTP path now works on Vulkan: one failure report in the PR thread, from before a dependency was ported.
- That llama.cpp keeps `token_embd` on the CPU by default: from my knowledge of the code, not re-read today.
- Qwen3.5-9B UD-IQ3_XXS fitting in 4 GB with 8K context: arithmetic only. Windows also reserves some VRAM.
- PS5LM details: secondary coverage only; its repository was not read.
- Phone speeds for 9B or Maple GGUFs: no reports found.
- My per-token byte counts and effective bandwidth figures (section 3.6) are estimates from tensor shapes, not measurements.

---

## 9. Sources

**Official repository** (github.com/leonardo-alegria/garlic-llm, read 22 Nov 2026)
- `README.md`, `CREDITS.md`
- `chat/engine.h`, `chat/engine.c` (header, `reserve_garlic`, `engine_init`, `begin`, `submit_go`, `mm_tune`, flexible-memory notes), `chat/engine_spec.inc`, `chat/api_run.inc`, `chat/main.c`
- `chat/assets_9b/model.idx` (decoded), `chat/assets_9b/mtp.idx`, `pc/vocab_order.npy` (header)
- `shaders/qwen35.cl`, `shaders/common.h`, `shaders/attn.h`, `shaders/attn_tq.h`, `shaders/prefill.h`, `shaders/spec.h`
- `pc/modal_qwen35_9b.py`, `pc/convert_9b_q4s.py`, `pc/q3.py`, `pc/q4.py`, `pc/turboquant.py`, `pc/relayout_q4i.py`, `pc/export_chat.py`, `pc/gpu.py`
- Commits `dea60dc` (PS4 Pro native mode), `8a77777` and `e889ba0` (API), `522603c`
- Issues #2, #3, #4 (author's comments on MTP and bigger models), #5 (Pro native vs base measurements), #8, #9, #10 (PS4 Linux llama.cpp), #11 (base PS4 1.20 log), #13, #17 (fork announcement): https://github.com/leonardo-alegria/garlic-llm/issues

**Fork** (github.com/Fanom2813/garlic-llm, six commits on 21 Nov 2026)
- `docs/SERVER.md`, `README.md`
- `chat/engine_maple.inc`, `shaders/maple.cl`, `shaders/attn.h` (diff: sliding window, no-RoPE), `chat/api_run.inc` (`/v1/raw`, prompt cache)
- `pc/maple/convert_maple.py`, `pc/maple/gguf_maple.py`, `pc/maple/build_kernels.py`, `pc/maple/maple_ref.py`
- `proxy/proxy.py`, `proxy/bench.py`

**Models**
- Maple Preview card and config: https://huggingface.co/deepgrove/maple-preview
- Maple GGUFs and CPU speeds: https://huggingface.co/deepgrove/maple-preview-GGUF
- Deepgrove llama.cpp fork: https://github.com/deepgrove-ai/llama.cpp
- Third-party Maple GGUF card: https://huggingface.co/stamsam/maple-preview-gguf
- Unsloth Qwen3.5 GGUF file sizes: https://huggingface.co/unsloth/Qwen3.5-9B-GGUF , https://huggingface.co/unsloth/Qwen3.5-9B-MTP-GGUF , https://huggingface.co/unsloth/Qwen3.5-4B-MTP-GGUF

**llama.cpp**
- MTP support, PR #22673 (merged 16 May 2026): https://github.com/ggml-org/llama.cpp/pull/22673
- Unsloth MTP guide: https://unsloth.ai/docs/models/mtp
- Maple architecture, PR #27000 (merged 14 Sep 2026): https://github.com/ggml-org/llama.cpp/pull/27000
- Vulkan TQ2_0, PR #25850 (merged 12 Aug 2026): https://github.com/ggml-org/llama.cpp/pull/25850 ; Vulkan TQ1_0, commit 8fe90e1f (#27765, 7 Sep 2026)
- Ternary types TQ1_0 / TQ2_0, PR #8151: https://github.com/ggml-org/llama.cpp/pull/8151
- Server options (`cache_prompt`, slots, `--cache-ram`, `-ctk/-ctv`, `--spec-type`, `-ot`, `--n-cpu-moe`): https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md
- Quantize options (`--tensor-type`, `--output-tensor-type`, `--token-embedding-type`, `--imatrix`): https://github.com/ggml-org/llama.cpp/blob/master/tools/quantize/README.md
- `ggml/src/ggml-vulkan/ggml-vulkan.cpp` and `ggml/src/ggml-cuda/*.cu` (checked for TQ types), `src/llama-arch.cpp` (maple, qwen35)

**Secondary coverage**
- Project site: https://garlicllm.dev
- TweakTown: https://www.tweaktown.com/news/114709/jailbroken-ps4-runs-a-9-billion-parameter-ai-model-at-up-to-43-tokens-per-second/index.html
- Neurohive: https://neurohive.io/en/news/garlic-llm-qwen3-5-9b-jailbroken-ps4-offline/
- Gazlog (JP): https://gazlog.jp/entry/ps4-can-run-qwen3-5-9b-with-a-catch/
- PS5LM: https://pbxscience.com/hacked-ps5-becomes-a-local-ai-server-running-a-27b-parameter-model-at-about-20-tokens-per-second/ ; https://aiweekly.co/alerts/ps5lm-serves-qwen-38-27b-at-20-tokenssec-on-jailbroken-ps5
- GTX 1650 estimates: https://willitrunai.com/ja/can-run/qwen-3.5-9b-on-gtx-1650-4gb
