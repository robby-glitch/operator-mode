# Engines and techniques to stretch a weak Windows laptop (GTX 1650 4 GB, 7.3 GB RAM), as of 27 Nov 2026

Target box: GTX 1650 4 GB (Turing TU117, compute 7.5, no tensor cores), AMD iGPU, 7.3 GB RAM (often ~0.3 GB free in the day), SSD (type unknown: SATA vs NVMe matters a lot below), Windows 11, llama.cpp b12546 Vulkan, Qwen3/3.5-4B Q4_K_M at 8K context = 31–40 tok/s fully on GPU.

Research was done with `gh` (GitHub search and READMEs) and web search on 27 Nov 2026. Star counts and dates are as GitHub reported them that day. "Vendor claim" means the repo or paper author's own number. "Independent" means a third party measured it.

## 1. MoE expert offloading and SSD streaming: can a 20–35B MoE run on 4 GB VRAM + 7 GB RAM, and how fast?

### Takeaway
Stock llama.cpp `--n-cpu-moe` / `-ncmoe` already runs a 35B-A3B MoE on a **GTX 1650 at ~20 tok/s**. That figure is independently measured, but on a box with **32 GB RAM**, where the whole 22 GB GGUF sat in page cache. With only 7.3 GB RAM the experts must page from the SSD on every token, and speed is then bounded by SSD read speed. On a typical NVMe that likely means low single-digit tok/s. Dedicated streaming engines (MoE-Direct, CatLlamaCpp, apus, lean-qwenflash, Abyss/Strata) make SSD streaming smarter, but none has been tested on a 4 GB card with 8 GB RAM.

### Cited findings

**Stock llama.cpp `-ncmoe` on a GTX 1650 (independent measurement, the closest match found)**
- InsiderLLM, 11 Sep 2026, measured Qwen3.6-35B-A3B UD-Q4_K_M (22.1 GB GGUF) on a **GTX 1650 4 GB (3,714 MiB usable)**, i7-7700, **31–32 GB DDR4-2133**, Ubuntu 24.04, llama.cpp CUDA 12.8 build. [InsiderLLM guide](https://insiderllm.com/guides/qwen3-6-35b-a3b-gtx-1650-4gb-vs-rtx-3060/)
  - `-ngl 99 -ncmoe 38 -fa 1`: **20.63 tok/s decode** at depth 0 and **20.15 tok/s** at 4,096 depth. Server prefill was **66 tok/s**. Peak VRAM was 3,665 MiB.
  - `-ncmoe 40` (all experts on CPU): 20.22 tok/s decode, 2,701 MiB VRAM.
  - `-ncmoe 37` failed with a cudaMalloc error.
  - For comparison, an RTX 3060 12 GB at `-ncmoe 24` gave 38.6 tok/s, and prefill was 242–365 tok/s versus 65–70 on the 1650. **Prefill is the 1650's real weakness.**
  - The run printed a "no tensor cores" warning. The author did not try the suggested MMQ rebuild, so the 1650 numbers may improve.
  - RSS was 18.6–21.4 GB and page cache 23.6 GB. In other words, **the 20 tok/s depends on the whole model sitting in RAM.**
  - Context was only `-c 4096`.
- The same article covers models larger than RAM. An 82 GB model on that box read about 25–28 MiB per token from NVMe at 220–250 MiB/s. Its verdict: "mmap is the only workable mode when the model exceeds RAM." [InsiderLLM guide](https://insiderllm.com/guides/qwen3-6-35b-a3b-gtx-1650-4gb-vs-rtx-3060/)
- WillItRunAI's calculator estimates Qwen3-30B-A3B Q4_K_M on a GTX 1650 at ~2.0 tok/s, with a TTFT of 96.8 s. This is an estimate, not a measurement, and the offload mode is not stated. [willitrunai](https://willitrunai.com/de/can-run/qwen-3-30b-a3b-on-gtx-1650-4gb)
- An aiweekly alert reports a 35B MoE running on a GTX 1060 via CPU offload. InsiderLLM notes that the GTX 1060 6 GB "17 tok/s" figures come from YouTube and were not reproduced. [aiweekly](https://aiweekly.co/alerts/qwen3-35b-runs-on-gtx-1060-via-cpu-offload); [InsiderLLM](https://insiderllm.com/guides/qwen3-6-35b-a3b-gtx-1650-4gb-vs-rtx-3060/)
- `-ncmoe` needs tuning. On a 12 GB card, moving it from 8 to 30 doubled decode from 17 to 34 tok/s. [aiweekly](https://aiweekly.co/alerts/qwen3-moe-cpu-expert-offload-doubles-decode-speed-on-12gb-vram)
- An 8 GB RTX 3070 Ti reportedly reached up to 40.9 tok/s on 35B-A3B with `-ncmoe` (community post). [dev.to/plasmon_imp](https://dev.to/plasmon_imp/moe-beat-dense-27b-by-24x-on-8gb-vram-the-35b-a3b-benchmark-nobody-expected-24n)
- A Hugging Face guide (Jan 2026) explains mainline MoE offload with `-ot "exps=CPU"` and `--cpu-moe`. It also notes that CPU+GPU inference is "very sensitive to prompt processing batch size" (tune `-ub`/`-b`). [HF blog, Doctor-Shotgun](https://huggingface.co/blog/Doctor-Shotgun/llamacpp-moe-offload-guide)
- A Lemmy tip suggests combining `GGML_CUDA_ENABLE_UNIFIED_MEMORY=1` with `--n-cpu-moe 999`. This is a community tip and I did not verify it. [lemmy.world](https://lemmy.world/post/50066075)

**ik_llama.cpp (fork)**
- The repo is active: 3,426 stars, pushed 27 Nov 2026. [GitHub API](https://github.com/ikawrakow/ik_llama.cpp)
- It is reported to be ~1.9x faster on MoE thanks to fused MoE ops and AVX-512. That figure comes from a llama.cpp issue and is unverified. [llama.cpp #19480](https://github.com/ggml-org/llama.cpp/issues/19480)
- A user claims 5x faster prompt processing on Qwen3.5 4B on a Zen5 laptop CPU. [InsiderLLM newsletter 22 Mar 2026](https://buttondown.com/insiderllm/archive/your-ssd-is-the-new-gpu)
- **Backends: CPU (AVX2/NEON) and CUDA only. There is no Vulkan.** On this laptop it would need a CUDA build. [InsiderLLM newsletter](https://buttondown.com/insiderllm/archive/your-ssd-is-the-new-gpu)
- A fork README says some users report problems with partial offload via `--cpu-moe`, `--n-cpu-moe` or `-ot`. [ik_llama.cpp_fcp](https://github.com/firecoperana/ik_llama.cpp_fcp)
- ik_llama.cpp ships `llama-sweep-bench` for comparing flags. [HF guide](https://huggingface.co/blog/Doctor-Shotgun/llamacpp-moe-offload-guide)

**SSD streaming engines with a Windows path**
- **MoE-Direct** (tmxkzm1925-max): 10 stars, created 25 Jul 2026, updated 15 Nov 2026. [repo](https://github.com/tmxkzm1925-max/MoE-Direct)
  - **Ships for Windows x64 with NVIDIA CUDA.** It is byte-preserving NVMe expert streaming that outputs token-identical results to the stock read path.
  - Reference box (vendor): 32 GB RAM, RTX 5080, **Gen5 NVMe**.
    - Qwen3.5-122B-A10B Q4_K_M: **5.59–5.69 tok/s**, about 2.3x plain mmap on the same binary.
    - Kimi K2.6 (436 GB): 1.03 tok/s.
  - Lists **Qwen3.5-35B-A3B Q4_K_M (19.5 GB) as "format-validated"**, with no speed reported.
  - Needs about 2x the model size in disk space, and the builds are unsigned.
  - The author says results "scale primarily with NVMe read throughput." Keeping hot experts in VRAM is "in testing."
- **CatLlamaCpp** (hflong240): 4 stars, a llama.cpp fork, updated 5 Nov 2026. [repo](https://github.com/hflong240/CatLlamaCpp)
  - On-demand MoE expert streaming with tiers SSD (mmap) → host-RAM pool → VRAM expert cache.
  - `--moe-stream`: byte-identical output, smallest VRAM, slowest.
  - `--moe-stream-async`: a persistent VRAM cache. Output diverges and quality is controlled by `LLAMA_MOE_SYNC_BUDGET` and `SYNC_COVER`, which give ~+30–45% decode.
  - CUDA only. Its targets are big (DeepSeek-V4-Flash on 24 GB + 64 GB, Hunyuan-v3 on 32 GB). No small-GPU numbers.
  - It warns that past a threshold "the driver silently pages the working set over PCIe, ~1.5x slower." That matters on a 4 GB card.
- **apus-qwen3.6-35B-A3B** (bricesommers): 0 stars, Aug–Sep 2026. [repo](https://github.com/bricesommers/apus-qwen3.6-35B-A3B)
  - A C11 engine with no dependencies, built only for Qwen3.6-35B-A3B. It streams routed experts from NVMe through a bounded RAM cache.
  - Measured by the author on an M1 Pro 32 GB: **~2–3 tok/s decode**, peak **8.3 GiB RSS** at defaults. The author says 16 GB machines work.
  - Reads **~1.1 GiB per token** from NVMe.
  - Low RAM costs "speed only, never quality": it was tested with an 8 GB RSS budget.
  - Runs natively on Windows via MSYS2 UCRT64 with CI. **CPU only on Windows** (no GPU backend there).
- **ssd-llm-windows** (SMC1177): 0 stars, Apr–May 2026, Rust. [repo](https://github.com/SMC1177/ssd-llm-windows)
  - A Windows fork of a Mac layer-streaming runtime: only 1–2 layers in RAM, madvise prefetch, mmap KV spill.
  - No Windows numbers.

**SSD streaming engines that need much bigger hardware (no use on this laptop)**
- **lean-qwenflash** (MaxDevv): 69 stars, created 24 Oct 2026. [repo](https://github.com/MaxDevv/lean-qwenflash)
  - Runs Qwen3.8-Flash-Next (125B MoE) on **8 GB system RAM, but needs 16 GB VRAM**. It streams experts via O_DIRECT from NVMe (PCIe 3/4, ~3+ GB/s).
  - Vendor numbers on an RTX 4090 capped to 16 GB / 8 GB: 20–33 tok/s decode, 1,080–1,627 tok/s prefill.
  - 8 GB and 12 GB GPUs are "not tested yet."
- **Abyss** (zephel01): 50 stars, created 10 Oct 2026; and **Strata** (0xra0): 0 stars, Nov 2026, Windows and Linux. [Abyss](https://github.com/zephel01/Abyss); [Strata](https://github.com/0xra0/Strata)
  - VRAM → pinned RAM → SSD expert tiering for 50–280 GB MoEs.
  - The smallest published Abyss tier is 12 GB VRAM + 32 GB RAM.
- **Xolotl**: 575 stars, Oct 2026. Runs DeepSeek-V4.1-Flash 552B on an RTX 4090 + 110 GB RAM. [repo](https://github.com/Indras-Mirror/Xolotl)
- **oxe**: 0 stars, created 26 Nov 2026. Rust MoE plus Flash SSD streaming, but **Snapdragon X Linux only**. [repo](https://github.com/oxstack/oxe)
- **Flash-MoE** (Dan Woods, C/Metal, Mac only): Qwen3.5-397B at 4.4 tok/s (4-bit) and 5.7 tok/s (2-bit) on an M3 Max 48 GB with 5.5 GB resident. It cut active experts from 10 to 4 per token to fit SSD bandwidth, which drew quality criticism. [InsiderLLM newsletter 22 Mar 2026](https://buttondown.com/insiderllm/archive/your-ssd-is-the-new-gpu)
- **KTransformers** is active (19.7k stars, pushed 26 Nov 2026) and has SmallThinker and GLM4-MoE docs. [repo](https://github.com/kvcache-ai/ktransformers); [doc](https://raw.githubusercontent.com/kvcache-ai/ktransformers/main/doc/en/SmallThinker_and_Glm4moe.md)

**AirLLM-style layer streaming**
- **AirLLM**: 43.5k stars, pushed 27 Nov 2026. [repo](https://github.com/lyogavin/airllm)
  - Claims "70B on a single 4GB GPU" without quantization. Kimi K3 2.8T ran in 3.72 GB VRAM and Qwen3.8-Flash-Next in 5.95 GB VRAM (measured on an RTX 6000 Ada and an RTX 4090).
  - The README gives **no tok/s**.
  - The Qwen3.8 path wants a host with about 64 GB RAM for the n-gram table.
- **RabbitLLM** (95 stars, Windows CUDA) and **airllm-plus** (63 stars, "super-block residency and deep prefetching") are 2026 forks. [RabbitLLM](https://github.com/ManuelSLemos/RabbitLLM); [airllm-plus](https://github.com/howardleegeek/airllm-plus)

### Inferences
- **On this laptop, plain llama.cpp `-ncmoe` with mmap is the first thing to try.** It already works with Vulkan or CUDA, and the experts become SSD-paged automatically.
  - Expect far below the 20 tok/s InsiderLLM measured: their box had 4x the RAM, so the whole model was cached.
- Rough bound for disk-bound speed:
  - If ~1.1 GiB of expert reads per token is cold (apus's measured figure for 35B-A3B), then a ~3 GB/s NVMe gives roughly 2–3 tok/s and a SATA SSD (~0.5 GB/s) gives well under 1 tok/s.
  - Expert reuse across tokens (cache hits in the few free GB) can raise this.
  - These are my estimates, not measurements.
- **Freeing RAM matters more than the engine.** Closing Chrome during LLM use, or using a smaller MoE (see section 2), so the hot experts fit in page cache could move results from the SSD-bound regime toward the 1650's ~20 tok/s ceiling.
- **AirLLM-style layer streaming of dense 70B** models runs at seconds per token, not tokens per second, so it is not useful for interactive work. This is based on the design; the README publishes no tok/s.
- **MoE-Direct is the only SSD-streaming engine found that ships Windows + NVIDIA binaries** and lists Qwen3.5-35B-A3B. It is the most realistic "new engine" to trial after stock `-ncmoe`.

### Gaps
- No measurement found of any 30–35B MoE on **≤8 GB system RAM with a 4 GB GPU**, for any engine.
- The SSD model and type (SATA or NVMe, PCIe generation) on the laptop is unknown, and it dominates the result.
- I could not fetch the "Lean-QwenFlash claims 20 tok/s with 8 GB RAM" article on remio.ai (connection reset). The repo README was used instead.

## 2. Activation sparsity and predictor engines (PowerInfer, SmallThinker, TurboSparse), and 2026 "engine > model" claims

### Takeaway
PowerInfer's line of work now lives mainly in **SmallThinker**. These are models *trained* for local deployment: experts are predicted before attention so they can prefetch from the SSD. SmallThinker-21B-A3B claims ~20 tok/s on CPU within an 8 GB memory cap. Nothing found was independently measured on a weak Windows laptop. Read "engine > model" as "engine and setup matter a lot"; I found no rigorous source for the stronger claim.

### Cited findings
- SmallThinker paper (arXiv 2507.20984), vendor numbers:
  - 21B-A3B runs at >20 tok/s on ordinary CPUs with ~8 GiB memory.
  - The model card table lists **20.30 tok/s for SmallThinker-21B under an 8 GB limit versus 16.20 tok/s for Qwen3-30B-A3B** (hardware per column unclear).
  - [arXiv](https://arxiv.org/pdf/2507.20984v1); [HF card](https://huggingface.co/Tiiny/SmallThinker-21BA3B-Instruct/blob/main/README.md)
- Reported per-device: 30.19 tok/s on an i9-14900K, 23.03 on a OnePlus 13, 6.61 on a Raspberry Pi 5, all CPU only (secondary summary of the paper). [Berkowitz blog](https://joshuaberkowitz.us/blog/papers-7/smallthinker-bringing-powerful-language-models-to-local-devices-784)
- QbitAI reports 20.30 tok/s for the 21B against 10.11 tok/s for Qwen3-30B-A3B under the same conditions, at Q4_0. [QbitAI](https://www.qbitai.com/2025/07/313482.html)
- **How it works:** the router predicts experts *before* attention, so expert weights load from SSD or flash in parallel with compute. PowerInfer is the recommended runtime for offloading. [learnopoly](https://learnopoly.com/?p=31828); [HF card](https://huggingface.co/PowerInfer/SmallThinker-21BA3B-Instruct/blob/45e458513a7e3831500b12a9e9467f317ce946b8/README.md)
- A smaller sibling, **SmallThinker-4B-A0.6B**, exists. [HF card](https://huggingface.co/Tiiny/SmallThinker-4BA0.6B-Instruct/blob/main/README.md)
- The PowerInfer repo has 9.9k stars, but its last push was **11 May 2026**, so it is less active. A GitHub search for "powerinfer windows" returned no Windows-specific forks. [repo](https://github.com/SJTU-IPADS/PowerInfer)
- "Engine matters" evidence:
  - On Apple silicon, MLX reportedly runs about 3x faster than llama.cpp Metal (May 2026). [botmonster](https://botmonster.com/ai/best-local-llm-runtimes-2026/)
  - Most other guides weigh hardware and model choice equally. [search roundup: dev.to/studiomeyer_io](https://dev.to/studiomeyer_io/local-llms-in-2026-what-actually-works-on-consumer-hardware-50me)

### Inferences
- **SmallThinker-21B-A3B is the most hardware-appropriate "bigger model"** for 7 GB RAM: it was designed for an 8 GB cap.
  - The catch is that its PowerInfer offload path is Linux and research oriented, and Windows support is unclear.
  - Its GGUF may run in llama.cpp with `-ncmoe`, but then the predictor prefetch advantage is lost.

### Gaps
- No 2026 Deja Vu or TurboSparse successor engine with Windows builds was found.
- No independent SmallThinker benchmark on Windows was found.
- I did not verify whether llama.cpp mainline supports the SmallThinker architecture.

## 3. Ternary and 1-bit engines (bitnet.cpp, T-MAC, Bonsai/PrismML)

### Takeaway
1-bit and ternary models let 8B-class models fit in about 1.2 GB. PrismML Bonsai's Q1_0 format is reportedly in mainline llama.cpp, but the CUDA and Vulkan kernel status is mixed. bitnet.cpp is fast on CPU but has few strong models; its biggest is the official 2B. These shrink the footprint rather than raise quality above a 4B Q4 model.

### Cited findings
- **Bonsai-8B (PrismML), Q1_0 format:**
  - 1.15 GB, one sign bit per weight plus an FP16 scale per 128 weights. [HF card](https://huggingface.co/prism-ml/Bonsai-8B-gguf); [LW657 card](https://huggingface.co/LW657/Bonsai-8B-gguf)
  - The demo README says Q1_0 is **merged into mainline llama.cpp**. Q2_0 runs on mainline CPU and Metal, with **Vulkan still in review**. [Bonsai-demo README](https://raw.githubusercontent.com/PrismML-Eng/Bonsai-demo/main/README.md)
  - The HF card says the Q1_0 kernels live in PrismML's fork for CUDA and Metal, which conflicts with the "merged" statement. [HF card](https://huggingface.co/prism-ml/Bonsai-8B-gguf)
  - A **Bonsai-27B** exists, but only an MLX 1-bit build was found. [HF](https://huggingface.co/prism-ml/Bonsai-27B-mlx-1bit)
- Bonsai speed:
  - Vendor and press: 368 tok/s on an RTX 4090, 6.2x FP16. [AlphaSignal](https://alphasignal.ai/news/prism-ml-s-bonsai-8b-runs-6x-faster-at-1-15-gb-on-any-device)
  - 44 tok/s on an iPhone 17 Pro Max. [gitconnected](https://levelup.gitconnected.com/i-tested-the-1-bit-llm-that-fits-in-1-gb-it-shouldnt-be-this-good-3112d2825abc)
  - ~88.6 tok/s on "an older Windows laptop", device unspecified (DataCamp tutorial). [DataCamp](https://www.datacamp.com/de/tutorial/run-bonsai-locally)
- **bitnet.cpp** (Microsoft): 42.5k stars, pushed 27 Jul 2026. [repo](https://github.com/microsoft/BitNet)
  - Vendor: x86 speedups of 2.37–6.17x. A **100B BitNet model runs on one CPU at 5–7 tok/s** (a projection with dummy weights per the tech report).
  - The official GPU kernel was released 20 May 2025. CPU optimisation in Jan 2026 added another 1.15–2.1x.
  - The largest official real model is BitNet-b1.58-2B-4T.
- **T-MAC** (Microsoft) was last pushed 5 Jun 2025, so it is stale. [repo](https://github.com/microsoft/T-MAC)
- New tiny repos:
  - **bitnet-mobile-gpu**: Vulkan kernels for 1.58-bit, 0 stars, Nov 2026. [repo](https://github.com/McNopper/bitnet-mobile-gpu)
  - **bitnet-inference-lab**: 0 stars, Oct 2026. [repo](https://github.com/latachoudhary18/bitnet-inference-lab)

### Inferences
- **Bonsai-8B Q1_0 (~1.15 GB) would fit easily in 4 GB VRAM** with a large context. Whether the Vulkan build of llama.cpp has a fast Q1_0 kernel is unconfirmed; the CUDA build is the safer bet.
- Quality relative to Qwen3.5-4B Q4_K_M is the open question.

### Gaps
- No independent CPU or GPU benchmark of Bonsai or BitNet on a GTX 1650 or similar was found.
- No quality comparison against Qwen3.5-4B was found.

## 4. Speculative decoding, KV-cache compression and long context in 4 GB

### Takeaway
- **MTP speculative decoding** is in llama.cpp (`--spec-type draft-mtp`, PR #22673). It needs an MTP-head GGUF and gives 1.1–1.7x on dense Qwen3.6 in independent tests. Gains are largest on short and predictable output.
- **DFlash** has an open llama.cpp PR (#22105), and its headline numbers are from data-centre GPUs.
- For context length, the immediate lever is **KV cache quantization** (`-ctk/-ctv q8_0` or `q4_0` with flash attention). Mainline has merged the TurboQuant-style Hadamard rotation. Full 3-bit TurboQuant is available only in forks.

### Cited findings

**MTP speculative decoding**
- MTP in llama.cpp came in PR #22673. Merge dates conflict: one source says 16 May and another says July 2026. [PR](https://github.com/ggml-org/llama.cpp/pull/22673); [NVIDIA forum](https://forums.developer.nvidia.com/t/mtp-llama-cpp-a-look-at-qwen3-6-27b/370298)
- It needs an `-MTP.gguf`, and the flags are `--spec-type draft-mtp --spec-draft-n-max 2`. [jeanfbrito](https://jeanfbrito.github.io/posts/mtp-qwen3.6-27b-llama-cpp/)
- Independent RTX 3090 results, Qwen3.6-27B: 38 → 65 tok/s (1.71x). In an agentic test, short outputs gained 1.46x but long ones only 1.11x. [jeanfbrito](https://jeanfbrito.github.io/posts/qwen36-mtp-second-pass/)
- RTX 4080: +39% at 70K context with `--spec-draft-n-max 1`. [dev.to/rosgluk](https://dev.to/rosgluk/qwen-36-27b-and-35b-mtp-vs-standard-on-16gb-gpu-42jd)
- A 3090 Ti, three-month test: plain decoding beat MTP on wall-clock time for outputs under ~900 tokens. [dev.to/ianlpaterson](https://dev.to/ianlpaterson/three-months-of-speed-up-experiments-on-a-3090-ti-autoregressive-dflash-mtp-for-qwen36-27b-59ef)
- Vendor (Unsloth): 1.4–2.2x. [datacamp](https://www.datacamp.com/tutorial/multi-token-prediction-llama-cpp)

**DFlash (block-diffusion drafter)**
- The paper (arXiv 2602.06036) claims >6x lossless and 2.5x over EAGLE-3, tested on **H200/B200**. [arXiv](https://arxiv.org/html/2602.06036v1)
- **Drafters exist for Qwen3-4B, Qwen3-8B and Qwen3-Coder-30B-A3B.** [zhaohb/dflash](https://github.com/zhaohb/dflash)
- The llama.cpp PR is #22105, merge unconfirmed. [discussion #21569](https://github.com/ggml-org/llama.cpp/discussions/21569)
- On a Strix Halo with 35B-A3B, one user saw ~85 tok/s on code but ~38 on mixed workloads. [discussion #21569](https://github.com/ggml-org/llama.cpp/discussions/21569)
- **Dflash-Console**: a Windows control panel for DFlash with llama-server, 3 stars, updated 16 Nov 2026. [repo](https://github.com/ilan4ever/Dflash-Console)

**CPU-resident drafter**
- **cpu-draft-specdec**: 0 stars, created 20 Nov 2026. Research on a CPU-resident draft model distilled from Qwen3-8B that speeds up GPU generation in llama.cpp (RTX 3070, Ryzen 5500X3D). This matches this laptop's split of an idle CPU and a busy GPU. [repo](https://github.com/mlemes/cpu-draft-specdec)

**KV cache compression (TurboQuant)**
- Upstream llama.cpp merged the Hadamard KV rotation (#21038), citing TurboQuant, with WHT kernels on **CPU, CUDA and Vulkan**. [turboquant_plus](https://github.com/TheTom/turboquant_plus)
- turbo2/3/4 KV types are in forks: TheTom/turboquant_plus (Metal, CUDA, HIP, CPU) and TQ3_0 forks. [turboquant_plus](https://github.com/TheTom/turboquant_plus); [llama-turboquant](https://www.gitlink.org.cn/okapi/llama-turboquant)
- Mainline has "rotation stage only." [Morph](https://www.morphllm.com/turboquant)
- QJL residual correction raises variance 30–300%, so some implementations drop it. [search summary, morphllm](https://www.morphllm.com/turboquant)
- A Turbo3 + MTP merged fork exists. [jeanfbrito](https://jeanfbrito.github.io/posts/turbo3-mtp-merge-llama-cpp/)
- The main llama.cpp discussion is #20969. [discussion](https://github.com/ggml-org/llama.cpp/discussions/20969)

### Inferences
- **KV cache arithmetic** (my calculation from the published Qwen3-4B config: 36 layers, 8 KV heads, head_dim 128):
  - The F16 KV cache is ~144 KB/token, about 1.15 GB at 8K.
  - q8_0 roughly halves it, which should let **~16K** fit where 8K fits now. q4_0 or turbo3 could approach 24–32K.
  - Verify with llama.cpp's load log; Qwen3.5-4B's architecture may differ.
- MTP or DFlash on a 4 GB card has to fit the drafter or MTP head alongside the model and KV, so the VRAM squeeze competes with context.
  - The DFlash Qwen3-4B drafter is the most on-target, but it depends on PR #22105.
- A CPU-side drafter keeps VRAM free, which is relevant here.

### Gaps
- No MTP, DFlash or TurboQuant measurements on a 4 GB / Turing card were found.
- I did not confirm whether Qwen3.5-4B has MTP heads, or whether an MTP GGUF exists for it.
- I did not confirm whether the merged rotation enables lower-bit KV on Vulkan without quality loss.

## 5. CUDA vs Vulkan on a GTX 1650; ExLlamaV3, MLC-LLM, TensorRT-LLM on Turing

### Takeaway
In general, the CUDA and Vulkan builds of llama.cpp are about equal on token generation, and CUDA is usually ahead on prompt processing. Prompt processing is exactly where the 1650 is weakest (65 tok/s prefill on the 35B MoE). The CUDA build also unlocks ik_llama.cpp, MoE-Direct and CatLlamaCpp, which are all CUDA only. No GTX 1650 head-to-head was found.

### Cited findings
- An NVIDIA forum user reports that on Vulkan, prompt processing is "always lower" while token generation is roughly the same as CUDA. [NVIDIA forums](https://forums.developer.nvidia.com/t/vulkan-as-alternative-backend-for-llama-cpp/363516)
- A 2026 scoreboard says CUDA is the strongest overall path on NVIDIA GPUs. [knightli](https://knightli.com/en/2026/04/23/llama-cpp-gpu-benchmark-cuda-rocm-vulkan-scoreboard/)
- A test on an older Pascal card (GTX 1080 Ti) showed Vulkan slightly ahead. That data is hard to map, so treat it as unverified. [InventiveHQ](https://inventivehq.com/blog/llama-cpp-speculative-decoding-consumer-gpu)
- Community benchmark threads: [CUDA #15013](https://github.com/ggml-org/llama.cpp/discussions/15013), [Vulkan #10879](https://github.com/ggml-org/llama.cpp/discussions/10879)
- The InsiderLLM 1650 run used CUDA 12.8 with `CMAKE_CUDA_ARCHITECTURES=75`. The runtime warned about missing tensor cores and suggested an MMQ rebuild, which was not applied. [InsiderLLM](https://insiderllm.com/guides/qwen3-6-35b-a3b-gtx-1650-4gb-vs-rtx-3060/)
- A secondary source says Turing (7.5) is still supported in CUDA 13. [localaimaster](https://localaimaster.com/blog/pascal-gpus-after-cuda-13)
- I found no explicit Turing or 7.5 support statement for ExLlamaV3. [ExLlamaV3 README](https://raw.githubusercontent.com/turboderp-org/exllamav3/master/README.md)

### Inferences
- **A quick A/B is the obvious next step:** run `llama-bench` on the same Qwen3.5-4B GGUF with the official CUDA (cu12) Windows build and with the Vulkan b12546 build.
  - Try `GGML_CUDA_FORCE_MMQ` on the CUDA build, since there are no tensor cores.
- ExLlamaV3, TensorRT-LLM and MLC-LLM are not worth the effort here:
  - ExLlamaV3 support on 7.5 is unconfirmed.
  - TensorRT-LLM and MLC-LLM focus on newer or tensor-core GPUs.

### Gaps
- No GTX 1650 CUDA vs Vulkan numbers were found.
- I could not confirm MLC-LLM or TensorRT-LLM support for Turing without tensor cores in 2026.

## 6. Brand-new engines and repos (Oct–Nov 2026) claiming big models on consumer machines

### Takeaway
There is a burst of SSD and MoE-streaming engines from Sep to Nov 2026, but almost all target 12–24 GB GPUs with 32–110 GB RAM, or Macs.
- For a 4 GB / 7 GB Windows laptop, the realistic newcomers are **MoE-Direct** (Windows CUDA), **CatLlamaCpp** (CUDA fork) and **apus** (Windows CPU, 35B-A3B only).
- All are tiny, single-author repos with vendor-only numbers.

### Cited findings

| Repo | Stars | Created / updated | Claim | Windows? | Source |
|---|---|---|---|---|---|
| MaxDevv/lean-qwenflash | 69 | 24 Oct / 24 Nov 2026 | 125B MoE, 8 GB RAM + 16 GB VRAM, 20 tok/s | needs 16 GB VRAM | [repo](https://github.com/MaxDevv/lean-qwenflash) |
| tmxkzm1925-max/MoE-Direct | 10 | 25 Jul / 15 Nov 2026 | NVMe expert streaming; 122B at 5.6 tok/s | yes, CUDA | [repo](https://github.com/tmxkzm1925-max/MoE-Direct) |
| hflong240/CatLlamaCpp | 4 | 13 Jul / 5 Nov 2026 | llama.cpp fork, MoE streaming from disk | CUDA | [repo](https://github.com/hflong240/CatLlamaCpp) |
| zephel01/Abyss | 50 | 10 Oct / 26 Nov 2026 | 50–280 GB MoEs, smallest tier 12 GB + 32 GB | yes (per badge) | [repo](https://github.com/zephel01/Abyss) |
| 0xra0/Strata | 0 | 9 / 12 Nov 2026 | 125B MoE on gaming PCs | yes | [repo](https://github.com/0xra0/Strata) |
| Plenum-Tech/plenum-ai | 0 | 17 Nov 2026 | Rust, GGUF, CPU, MoE expert streaming | unknown | [repo](https://github.com/Plenum-Tech/plenum-ai) |
| tarekziade/moe-expert-streaming | 0 | 14 Nov 2026 | transformers plus SSD expert streaming, Mac 32 GB | Python | [repo](https://github.com/tarekziade/moe-expert-streaming) |
| oxstack/oxe | 0 | 26 Nov 2026 | Rust MoE plus SSD, Snapdragon X Linux | no | [repo](https://github.com/oxstack/oxe) |
| mlemes/cpu-draft-specdec | 0 | 20 Nov 2026 | CPU-resident draft for GPU spec decoding | llama.cpp | [repo](https://github.com/mlemes/cpu-draft-specdec) |
| apirathaiya/aiistream-q3.6 | 17 | 29 Sep 2026 | 35B-A3B on a 16 GB Mac, byte-identical | Mac | [repo](https://github.com/apirathaiya/aiistream-q3.6) |
| howardleegeek/airllm-plus | 63 | Feb / Nov 2026 | faster AirLLM, prefetching | Python | [repo](https://github.com/howardleegeek/airllm-plus) |
| Indras-Mirror/Xolotl | 575 | 6 Oct / 27 Nov 2026 | 552B on a 4090 + 110 GB RAM | — | [repo](https://github.com/Indras-Mirror/Xolotl) |

### Inferences
- Ranked by how much they could add on this laptop, cheapest to try first:
  1. Stock llama.cpp `-ncmoe` with mmap, plus a CUDA build A/B.
  2. KV q8_0 for 16K context.
  3. MTP or DFlash on a 4B model if PR and GGUF support exist.
  4. SmallThinker-21B-A3B, or Qwen3.5/3.6-35B-A3B via `-ncmoe` with Chrome closed.
  5. MoE-Direct, or CatLlamaCpp `--moe-stream-async`.
- **The binding constraint is the 7.3 GB RAM and the SSD read speed, not the engine.**

### Gaps
- r/LocalLLaMA and X were not searched directly; I relied on GitHub, blogs and mirrors.
- Each tiny repo's claims are unaudited, and none was run here.
