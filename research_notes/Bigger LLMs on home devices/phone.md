# Bigger/better on-device LLMs on a Galaxy Z Fold 4 (Snapdragon 8+ Gen 1, Adreno 730, Hexagon v69, 12 GB) — state as of 27 Nov 2026

Scope note: the single most useful source found is an independent bench on the *same SoC* (SM8475, 12 GB, Android 16): xiziphus/np2-llm-bench (Nothing Phone 2, Aug 2026, 0 stars, created 15 Aug 2026). Most other numbers are on newer chips (8 Gen 2 / 8 Elite / "Snapdragon-class UFS 4.x") and are flagged as such.

## 1. NPU paths for Hexagon v69 (llama.cpp Hexagon, Genie/QNN/AI Hub, ExecuTorch QNN, MNN, GenieX, others)

### Takeaway
On v69 every mainstream LLM NPU stack (llama.cpp ggml-hexagon, Qualcomm Genie/AI Hub LLM bundles, GenieX, MNN QNN) is unsupported or broken; the only working LLM-on-NPU path is ExecuTorch QNN with a community-built Qwen3-0.6B `.pte` (~31 tok/s, self-reported). The NPU does not unlock bigger models on this phone — it is a sub-1B efficiency lane only.

### Cited Findings
- llama.cpp's ggml-hexagon backend (merged Oct 2025) ships kernels for v73/v75/v79/v81 only; Qualcomm Genie requires v73+; MNN also required v73+ per this bench; "the only working path ... is ExecuTorch QNN, and it's limited to ~1B-class models" (measured on Nothing Phone 2, SM8475, 12 GB, Android 16, Aug 2026; independent) — [xiziphus/np2-llm-bench](https://github.com/xiziphus/np2-llm-bench)
- llama.rn PR: ggml-hexagon caps v69 to v73 and loads the v73 library on the older DSP; fix is to "report no HTP device below Hexagon v73" — [a-ghorbani/llama.rn PR #34](https://github.com/a-ghorbani/llama.rn/pull/34)
- A user on 8+ Gen 1 reports the HTP session fails to open with the v69 library — [llama.cpp Discussion #18855](https://github.com/ggml-org/llama.cpp/discussions/18855)
- ExecuTorch QNN on v69: Qwen3-0.6B decode **31.3 tok/s, prefill 102.8 tok/s, TTFT 107 ms**, on OnePlus 10 Pro (SM8450 8 Gen 1, v69, Android 16). Same phone: llama.cpp CPU Llama-3.2-1B Q4_0 = 12.0 tok/s; Adreno 730 OpenCL = 1.65 tok/s. Self-reported, repo created 23 May 2026, 22 stars. Uses the `.pte` uploaded by HF user K9FxNa (`Qwen3-0.6B-SM8450-Hybrid`, 887 MB). Command-line via adb only; HTTP server is "a future design" — [avisre/snapdragon-npu-llm](https://github.com/avisre/snapdragon-npu-llm), [BENCHMARKS.md](https://github.com/avisre/snapdragon-npu-llm/blob/main/docs/BENCHMARKS.md)
- np2-llm-bench staged the same ExecuTorch QNN v69 run but did **not** complete it; explicitly treats the 31 tok/s as "someone else's claim" — [np2-llm-bench](https://github.com/xiziphus/np2-llm-bench)
- K9FxNa's HF account (checked 27 Nov 2026) has only small v69/v73 LLM/VLM bundles: Qwen3-0.6B-SM8450-Hybrid (Nov 2025, 106 downloads), Qwen3-0.6B-SM8550, InternVL3-1B, SmolVLM-500M, FastVLM-0.5B hybrids — nothing ≥1.7B for SM8450 — [HF API K9FxNa](https://huggingface.co/K9FxNa)
- MNN QNN path on exactly this chip (SM8475, soc_id 36, v69), MNN 3.6.2, QAIRT 2.38: Qwen3.5-0.8B export compiles 25 of 26 graphs; the MRoPE graph fails on int32 `ElementWiseMod` ("OpValidator not found") — open issue filed 12 Nov 2026. Reporter says CPU + disk prefix cache already gives ~2.6 s per agent step on the same phone — [alibaba/MNN #5127](https://github.com/alibaba/MNN/issues/5127)
- Qualcomm GenieX (community version of Genie; GGUF via llama.cpp on NPU/GPU/CPU or AI Hub bundles; has OpenAI-compatible server on `127.0.0.1:18181/v1` for CLI platforms) lists Android support as **Snapdragon 8 Elite / 8 Elite Gen 5** only; Android exposure is an SDK/sample app, local server listed for Windows/Linux — [qualcomm/GenieX](https://github.com/qualcomm/GenieX)
- LLM Hub's patched llama.cpp Snapdragon zip ships HTP skels **v73/v75/v79/v81/v85 only** (no v69) for LLMs; however LLM Hub *does* ship v69 QNN context binaries for its LTX-Video model (8 Gen 1 / 8+ Gen 1, 512x320), showing v69 works for non-LLM graphs — [timmyy123/LLM-Hub README](https://github.com/timmyy123/LLM-Hub)
- `xororz/local-dream` runs Stable Diffusion 1.5 on Hexagon v69 (cited as proof v69 HW works) — [avisre/snapdragon-npu-llm](https://github.com/avisre/snapdragon-npu-llm)
- llama.cpp Hexagon decode on newer 8 Gen 3: 4.7–8.4 tok/s per a third-party note (low reliability) — [Zrald1/Snap-llm-phone RESEARCH.md](https://github.com/Zrald1/Snap-llm-phone/blob/master/RESEARCH.md)

### Inferences
- For this phone, NPU = Qwen3-0.6B-class only, via adb + ExecuTorch runner; no app, no HTTP server. Not a route to bigger models.
- MNN #5127 is the live frontier for a v69 LLM >0.6B (Qwen3.5-0.8B); worth watching but not usable today.

### Gaps
- No independent verification of the 31.3 tok/s v69 figure.
- No found working v69 `.pte` / QNN binary for any model ≥1.5B. PowerServe / mllm / NexaSDK v69 status not checked directly (avisre says all public `qualcomm/*`, Volko76, imi2, PowerServe, nexa-ai binaries target v73+ — single source).

## 2. llama.cpp OpenCL (Adreno) and Vulkan on Adreno 730

### Takeaway
OpenCL runs on Adreno 730 but is 2–6× *slower* than CPU at decode for 2B–9B; only Q4_0 big-model prefill wins (+28% at 9B). Vulkan crashes are expected (driver < 1.2). The CPU with Q4_0 + i8mm/dotprod is the right engine; expect ~3.5 tok/s for a 9B dense and ~15 tok/s for a 2B.

### Cited Findings
- Same-chip bench (SM8475, 12 GB, Android 16, llama-bench pp512/tg128, 4 threads, independent, Aug 2026):
  - Qwen3.5-2B Q4_0: GPU pp 55.8 / tg 2.68; **CPU pp 99.8 / tg 15.0**
  - Qwen3.5-2B Q4_K_M: GPU 44.1 / 2.65; CPU 56.4 / 11.6
  - Qwen3.5-9B Q4_0: **GPU pp 23.6** / tg 1.57; CPU pp 18.4 / **tg 3.49**
  - Llama-3.1-8B Q4_K_M: GPU 10.2 / 1.99; CPU 14.9 / 4.11
  - Earlier CPU round: Qwen2.5-1.5B Q4_K_M tg 21.2; Llama-3.1-8B Q6_K tg 2.37. >4 threads is slower.
  - Build flags: `-DGGML_OPENCL=ON -DGGML_CPU_ARM_ARCH=armv8.2-a+dotprod+i8mm+fp16`; Q4_0 gets runtime ARM repack (+77% CPU prefill vs Q4_K_M). Vision warning: Qwen3-VL-2B mmproj tried a 13.6 GB alloc and kernel-panicked the phone — [np2-llm-bench](https://github.com/xiziphus/np2-llm-bench)
- llama.cpp OpenCL doc verified-device table starts at Adreno 750 (8 Gen 3), 810, 830, 840, X1-85, X2-90 — Adreno 730 not listed — [llama.cpp OPENCL.md](https://github.com/ggml-org/llama.cpp/blob/master/docs/backend/OPENCL.md)
- Qualcomm's original blog (Nov 2024, vendor claim) said the backend was optimized on 8 Gen 1/2/3/Elite devices — [Qualcomm developer blog](https://www.qualcomm.com/developer/blog/2024/11/introducing-new-opn-cl-gpu-backend-llama-cpp-for-qualcomm-adreno-gpu) (contradicted in practice on A730 by the np2 bench)
- A Japanese write-up found OpenCL slower than CPU even on Adreno 740 — [Qiita chibibaku](https://qiita.com/chibibaku/items/7892af02c722504dcf4f)
- LLM Hub's patched llama.cpp: Vulkan "drivers below Vulkan 1.2 (such as Mali-G57, which reports 1.1) are skipped instead of crashing" — consistent with the Fold 4 crash (phone declares Vulkan 1.1); also an OpenCL copy-kernel fix restoring flash-attn decode 7.7→17–18 tok/s on Tab S9+ (8 Gen 2) — [LLM-Hub README](https://github.com/timmyy123/LLM-Hub)
- BigMoeOnEdge: OpenCL on a Snapdragon-class phone was "fast at prefill width and wrong, so the plan refuses it" — [BigMoeOnEdge platforms.md](https://github.com/Helldez/BigMoeOnEdge/blob/main/docs/platforms.md)

### Inferences
- The owner's ~3–4 tok/s for a 4B GGUF on CPU looks low vs the same-chip 2B Q4_0 = 15 tok/s and 9B Q4_0 = 3.5 tok/s; likely causes: Q4_K_M instead of Q4_0, >4 threads, or an app build without i8mm/dotprod. Switching to Q4_0 + `-t 4` in Termux `llama-server` should give roughly 6–8 tok/s for a 4B (interpolated, not measured).
- Termux + `llama-server --host 0.0.0.0` gives an OpenAI-compatible endpoint on Wi-Fi; a 9B dense Q4_0 (~5 GB) fits in 12 GB but runs ~3.5 tok/s.

### Gaps
- No Fold 4-specific (Samsung thermal/clock) numbers found; np2 bench is on Nothing Phone 2 (same SM8475).
- No upstream llama.cpp GitHub issue found specifically for Adreno 730 Vulkan 1.1 crash (search returned nothing relevant).

## 3. Newer LiteRT-LM versions, apps that ship them, newer .litertlm models, MLC-LLM

### Takeaway
LiteRT-LM is at v0.20.0 (23 Nov 2026) vs the 0.12.0 PrivateLM pins; since 0.13 it has an OpenAI-compatible server in its CLI, and since 0.17 MTP (multi-token prediction) and a Gemma 4 12B. OlliteRT (LiteRT-LM 0.16.1) turns the phone into a LAN OpenAI server with MTP for Gemma 4 E2B/E4B — the most direct drop-in for the owner's Wi-Fi tool. Gemma 4 12B GPU `.litertlm` is 6.2 GB and might fit in 12 GB, but no Adreno 730 run was found.

### Cited Findings
- LiteRT-LM releases: v0.20.0 2026-11-23; v0.19.1 2026-11-05 (multimodal Gemma 4 on "Artisan GPU backend"); v0.19.0 2026-11-02 (accelerated logit masking with MTP-enabled decoding; Qwen3-ASR/TTS); v0.18.0 2026-10-06 (`litert-lm serve` OpenAI `/v1/embeddings`); v0.17.0 2026-09-09 ("Extended Gemma 4 (12B)": multimodal, MTP acceleration, longer context); v0.15.0 2026-08-04 (Gemma 4 12B / 26B-A4B / 31B on web); v0.13.0 2026-06-02 ("LiteRT LM CLI ... OpenAI API Compatible server") — [LiteRT-LM releases](https://github.com/google-ai-edge/LiteRT-LM/releases), [OpenAI server doc](https://ai.google.dev/edge/litert-lm/cli/openai_server)
- HF litert-community files (checked 27 Nov 2026): `gemma-4-12B-it-gpu.litertlm` **6.2 GB**, `gemma-4-12B-it.litertlm` 6.88 GB; `gemma-4-26B-A4B-it-gpu.litertlm` 16.39 GB; `gemma-4-E4B-it-gpu.litertlm` 3.31 GB. Qwen .litertlm repos include Qwen3-4B/8B/14B (Apr 2026), Qwen3.5-4B (Aug 2026), DeepSeek-R1-Distill-Qwen-7B — [HF gemma-4-12B](https://huggingface.co/litert-community/gemma-4-12B-it-litert-lm), [HF gemma-4-26B-A4B](https://huggingface.co/litert-community/gemma-4-26B-A4B-it-litert-lm), [HF litert-community](https://huggingface.co/litert-community)
- OlliteRT ("Ollama for Android"): LiteRT-LM GPU/CPU, serves OpenAI-compatible API on LAN (`http://PHONE_IP:8000/v1`), Anthropic Messages API, bearer-token auth, client IP rules, auto-start on boot, Prometheus `/metrics`; v0.9.6-beta.1 (6 Jun 2026) added MTP speculative decoding, NPU/TPU, KV-cache reuse; v0.9.7-beta.1 (22 Sep 2026) JSON-schema output, network access controls. Pins `litertlm = 0.16.1`. Gemma 4 E4B 3.4 GB "min 12 GB RAM", 32K context, MTP. 654 stars, updated 26 Nov 2026 — [NightMean/OlliteRT](https://github.com/NightMean/OlliteRT)
- Small/new LiteRT-LM repos (Oct–Nov 2026): `john-rocky/hf-to-litertlm` (HF → .litertlm converter, 32★), `john-rocky/litertlm-chat-android` (hybrid VLMs like LFM2.5-VL), `DenisovAV/litetune` (fine-tune + convert + verify), `ArtGreyGod/LocalMind` (0★, LiteRT-LM NPU/GPU/CPU + llama.cpp), `visitor257/Ponko` (.litertlm + .gguf) — [GitHub search](https://github.com/john-rocky/hf-to-litertlm), [litertlm-chat-android](https://github.com/john-rocky/litertlm-chat-android), [litetune](https://github.com/DenisovAV/litetune), [LocalMind](https://github.com/ArtGreyGod/LocalMind)
- MLC-LLM: repo pushed 21 Nov 2026 but last tagged release v0.1.dev0 (2023); historical issues of Qwen2-1.5B failing on 8 Gen 1 (Mate50) — [mlc-ai/mlc-llm #2645](https://github.com/mlc-ai/mlc-llm/issues/2645)

### Inferences
- Easiest immediate win: install OlliteRT, load Gemma 4 E4B with MTP; it already exposes the LAN OpenAI API the owner's tool needs, and newer runtime + MTP should cut the 8–10 s answers (speedup on Adreno 730 not measured).
- Gemma 4 12B GPU (6.2 GB) is the biggest dense LiteRT-LM model that plausibly fits 12 GB; needs testing via OlliteRT custom import or `litert-lm` CLI. The 26B-A4B GPU file (16.4 GB) does not fit in RAM and LiteRT-LM has no expert streaming.

### Gaps
- No published tok/s for any LiteRT-LM model on Adreno 730 / 8+ Gen 1 beyond the owner's own numbers.
- Whether the Android `-gpu.litertlm` 12B runs on Adreno 730 (memory/driver limits) is unknown; MTP speedup on this GPU unknown.
- MLC-LLM current Android speed on 8 Gen 1 not found.

## 4. MoE (30B-A3B class) and 7–9B dense on 12 GB phones: flash/expert streaming

### Takeaway
BigMoeOnEdge (Apache-2.0, llama.cpp-based, 1.2k★, v0.50.1 on 25 Nov 2026) streams MoE experts from flash and ships an Android APK that runs `bmoe-server` (OpenAI + Anthropic API); on a 12 GB Snapdragon-class UFS 4.x phone it reports 5–6 tok/s for Qwen3.6-35B-A3B and ~4–5 tok/s for Qwen3-30B-A3B. The Fold 4's older cores and UFS 3.1 will be slower — expect roughly half (inference, not measured). LLM Hub embeds the same engine.

### Cited Findings
- BigMoeOnEdge headline table: 12 GB Android phone — Qwen3.6-35B-A3B (21 GB) 5–6 tok/s; Qwen3.8-Flash-Next 125B (80 GB) 2–4 tok/s; DeepSeek V4 Flash 284B (91 GB) 1 tok/s. Server: OpenAI `/v1/chat/completions`, `/v1/responses`, Anthropic `/v1/messages`, tools, streaming; `--host 0.0.0.0 --api-key KEY` for other machines; port 8765. On Android the server ships "in the APK as a child process of the app" — [Helldez/BigMoeOnEdge](https://github.com/Helldez/BigMoeOnEdge), [platforms.md](https://github.com/Helldez/BigMoeOnEdge/blob/main/docs/platforms.md)
- Test phone is unnamed: "12 GB Android phone (Snapdragon class, UFS 4.x), Android 16", 11.3 GB usable, `armv8.2-a+dotprod+i8mm+fp16`, 4 threads. Qwen3-30B-A3B Q4_K_M (18.5 GB): 1.6–1.7 tok/s no cache; 3.98 tok/s best cache + overlap; up to 5.23 tok/s later session. Gemma-4-26B-A4B Q4_K_M (17 GB): 2.78 tok/s (cache 4000 OOMs). "`mmap`-only is a trap": Gemma aggregate 0.36 tok/s with 8 s single-token stalls. With warm cache decode is compute-bound; in-RAM ceiling ≈6.2 tok/s on that SoC — [BigMoeOnEdge benchmarks.md](https://github.com/Helldez/BigMoeOnEdge/blob/main/docs/benchmarks.md)
- NPU prefill in BigMoeOnEdge uses Hexagon on Android (v73+ via llama.cpp); OpenCL refused on correctness — [platforms.md](https://github.com/Helldez/BigMoeOnEdge/blob/main/docs/platforms.md)
- LLM Hub "flash streaming" (built on BigMoeOnEdge): Gemma 4 26B-A4B, LFM2.5-24B-A2B, Inkling 2 Mini. Measured (vendor/app-author): Galaxy Tab S9+ (8 Gen 2, 12 GB) LFM2.5-24B-A2B Q4_0 CPU prompt 16 / gen **2.2 tok/s**, NPU prompt 274 / gen 2.28, Vulkan 1.6/0.59; 8 Elite Gen 6 Gemma 4 26B-A4B Q4_0 gen 0.71–0.81, UD-Q2_K_XL 1.57–2.58. "No mmap prefetch while flash streaming ... stopped low-memory kills on 12 GB phones." Android app on Play Store; Android coding agent uses a loopback inference server (LAN exposure not stated); Desktop app serves OpenAI/Anthropic APIs — [LLM-Hub README](https://github.com/timmyy123/LLM-Hub)
- PowerInfer-2 (SJTU IPADS, academic, not independently replicated): TurboSparse-Mixtral-47B at 11.68 tok/s on OnePlus 12 (8 Gen 3, 24 GB) with 19 GB memory budget; 2.13 tok/s at 7 GB; needs specially sparsified TurboSparse models — [arXiv 2406.06282v3](https://arxiv.org/html/2406.06282v3); TurboSparse paper gives 11.1 tok/s — [arXiv 2406.05955](https://arxiv.org/pdf/2406.05955). PowerInfer repo last pushed 11 May 2026 — [SJTU-IPADS/PowerInfer](https://github.com/SJTU-IPADS/PowerInfer)
- Dense 7–9B on this exact chip (CPU): Qwen3.5-9B Q4_0 3.49 tok/s, Llama-3.1-8B Q4_K_M 4.11 tok/s — [np2-llm-bench](https://github.com/xiziphus/np2-llm-bench)
- MNN Chat added Qwen3-VL 30B-A3B support (no speed given) — [MNN Chat README](https://github.com/alibaba/MNN/blob/master/apps/Android/MnnLlmChat/README.md)

### Inferences
- A 30B-A3B MoE at ~2–4 tok/s on the Fold 4 is likely a *quality* upgrade over Gemma 4 E4B at similar or better speed than a 9B dense (3.5 tok/s), and BigMoeOnEdge's APK already serves an OpenAI API — the strongest "bigger model" lever found. The Fold 4's UFS 3.1 (from general knowledge, not sourced here) has roughly half UFS 4.0's read bandwidth, so the no-cache floor will drop; the cache-warm regime is compute-bound and the 8+ Gen 1's X2 core is ~2 generations older than likely test SoC.
- Must use the explicit expert cache (not plain mmap) and Q4_0/Q4_K_M; keep models on internal storage.

### Gaps
- No MoE streaming measurement on 8 Gen 1 / 8+ Gen 1 / UFS 3.1 found. The BigMoeOnEdge test phone's exact SoC is not named.
- Whether the Android APK's server can bind 0.0.0.0 for LAN clients (vs loopback) is not stated for Android; desktop docs show `--host 0.0.0.0`.

## 5. Termux/OpenAI-server setups and brand-new (Oct–Nov 2026) items

### Takeaway
Three ready ways to expose an OpenAI-compatible server over Wi-Fi: OlliteRT (LiteRT-LM, LAN by design), BigMoeOnEdge APK (bmoe-server, MoE streaming), MNN Chat (has an "API service" with Anthropic compat), plus plain Termux `llama-server`. LiteRT-LM's own CLI also has `serve`. Nothing new targets v69 specifically.

### Cited Findings
- OlliteRT LAN server at `PHONE_IP:8000/v1`, auth + IP rules — [OlliteRT](https://github.com/NightMean/OlliteRT)
- BigMoeOnEdge `bmoe-server` (port 8765, OpenAI + Anthropic) inside Android APK; release v0.50.1, 25 Nov 2026 — [BigMoeOnEdge](https://github.com/Helldez/BigMoeOnEdge)
- MNN Chat (Android, MNN 3.6.2 released 29 Oct 2026) has an "API service" mode; release notes mention "Improve API stability and compatibility with the Anthropic protocol" and Qwen3.5 thinking-mode toggle — [MNN Chat README](https://github.com/alibaba/MNN/blob/master/apps/Android/MnnLlmChat/README.md), [MNN releases](https://github.com/alibaba/MNN/releases)
- LiteRT-LM CLI OpenAI-compatible server since v0.13.0 (2 Jun 2026) — [LiteRT-LM releases](https://github.com/google-ai-edge/LiteRT-LM/releases)
- GenieX OpenAI server `127.0.0.1:18181/v1` (Windows/Linux CLI; Android only 8 Elite+) — [GenieX](https://github.com/qualcomm/GenieX)
- New/tiny repos seen: `jegly/Box` (offline Android AI suite, 1,051★, updated 27 Nov 2026), `KAYOYAK/NULL` (2★), `typedefai/litertlm-lingua`, `Saeedeeas123/core-litertlm` (0★) — [jegly/Box](https://github.com/jegly/Box), [KAYOYAK/NULL](https://github.com/KAYOYAK/NULL)

### Inferences
- For the owner's Wi-Fi tool: OlliteRT for Gemma 4 E4B/12B on GPU; BigMoeOnEdge APK for a 30B-A3B MoE; Termux `llama-server -t 4` with Q4_0 GGUF for dense up to 9B.

### Gaps
- MNN Chat API port/LAN binding and MNN speed on 8+ Gen 1 not found.
- mllm, NexaSDK, Llamafile Android status on v69 not directly verified (no results within budget).
- No X/Twitter, XDA, or HN sources were checked (time budget).
