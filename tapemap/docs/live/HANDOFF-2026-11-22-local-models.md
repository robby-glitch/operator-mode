# Handoff, 22 Nov 2026: the local model, the phone answer, the PS4, the cloud brain

Written at the end of a long session (21–22 Nov) for the next one. Everything here is uncommitted and nothing is live.
Read this, then `docs/live/NOTEPAD.md` A487–A490, before touching the phone path.

## 1. The verdict so far

- No small local model can judge the market. Every one tested repeated the tool's read or got it wrong.
- Best measured for the job Mary chose ("explain in plain words"): **Gemma 4 E4B on the Fold 4's GPU** (PrivateLM, ~11 tokens/s, 4K context).
- What made it dependable was how it is used, not the model:
  1. the model writes WORDS only, code prints the numbers (it adds an extra digit to numbers: "24,8889f");
  2. code prints the tool's read under the model's words;
  3. code tells the model the key words for that minute at the END of her question. A rule in the system prompt was ignored 15 of 15; the same rule per minute was followed 17 of 17.

## 2. The phone words-only build (built, benched, NOT finished)

Spec `docs/superpowers/specs/2026-11-21-phone-words-only-design.md` · plan `docs/superpowers/plans/2026-11-21-phone-words-only.md` ·
ledger `.superpowers/sdd/progress-phone-words.md` (the durable record of every round; trust it over memory).

In `jarvis_voice.py`: `_run(..., no_digits=False, tail=None)`; `PHONE_WORDS_SYSTEM`, `PHONE_WORDS_LINES`; `_phone_tail(sh)`
(PRICE / FLOW / TOOL'S READ from `daybook.sheet`); `PHONE_BETWEEN`, `PHONE_DEFEND`, `PHONE_NOT_YET`, `PHONE_STILL`, `PHONE_UNCLEAR`,
`_phone_hint(sh)`; `_phone`'s day-memory branch (no picture) uses them. Also A487: a direction rule + EXAMPLE C in `PHONE_SYSTEM`
(the fallback recipe). Tests: appended to `test_jarvis_voice.py`; one assertion changed in `test_jarvis_agent.py`.
Tool: `tools/phone_bench.py FIRST_DAY LAST_DAY` (47 recorded minutes on 3–20 Nov; exit 2 = incomplete run; never in market hours).

Final bench, Gemma 4 E4B, `data/phone_bench_2026-11-21f.txt` [M]: answered 47 of 47 · digits 0 · wrong leg 0 · over 3 lines 0 ·
in-between verdicts opening NOT YET 17 of 17 · "writers still defend" verdicts 15 of 15 · Mixed verdicts opening NOT CLEAR 14 of 15.
**Left weak:** on Mixed verdicts 12 of 15 replies say "the writers are turning against the move", which the tool does not say.

Still owed, in order:
1. **Mary's decision on Mixed minutes.** My recommendation: code answers alone there (the three printed lines, no model words).
2. Re-review of Task 3 after fix rounds 3–4 (not done).
3. Task 4: full suite re-run (last full run 2,585 passed, but it overlapped a fix round; three focused files = 164 passed) and NOTEPAD **A491** (not written).
4. Final whole-change review; then bring the spec and plan into line with what was built (rounds 2–4 and the `test_jarvis_agent.py` change are not in them).
5. Commit only on her word (these files hold weeks of other uncommitted work). Live only after HER restart; never start the server.

The "my phone" profile's model is `gemma-4-E4B-it.litertlm` (was E2B; E2B is still on the phone). PrivateLM's server went down twice
in one day and does not restart itself.

## 3. Other models tested on the same 47 minutes

| Model | Result |
|---|---|
| Gemma 4 E2B (phone) | worse than E4B on the 3-question recipe test |
| Qwen3-4B, Qwen3.5-4B (laptop) | copied the prompt's examples in the wrong direction; Qwen3.5 with thinking uncapped never answered |
| Nemotron 3.5 Bolt E4B (laptop, 6.18 GB) | obeys the opening words perfectly, but writes bare fragments: 28 and 35 of 47 replies over 3 lines; leaves 0.05–0.3 GB RAM free |
| NVIDIA Dory 1.0 4B | cannot run here yet: llama.cpp support is an unmerged pull request (30306) |
| SenseNova-Loop-9B (SenseTime, 17 Nov; looped: 32 stored layers run as 56) | NOT tested, cannot run here yet: needs SenseTime's own llama.cpp fork (stock support = open pull request 32588); Q4_K_M file is 5.82 GB, so no phone, no PS4 (Garlic's engine is Qwen-only), laptop only with a source build and a users' report of 12 tokens/s on an RTX 3080. Its own README lists "complex instruction following" as a weakness, which is the skill our job needs. |

Model files on the laptop, `C:\Users\kaam\local-ai\models\`: Qwen3-4B (2.5 GB), Qwen3.5-4B (2.74 GB), Bolt (6.18 GB). Mary has not asked for any to be deleted.
Scratch scripts copied to `.superpowers/sdd/scratch-2026-11-22/` (`bench_local.py` points the bench at a laptop server; it takes a port, it still needs a base-URL argument for another host).

## 4. The PS4 (next thing to do)

Mary has a jailbroken **PS4 Slim** on a supported firmware. **Garlic LLM 1.20** (Qwen3.5-9B, developer-reported ~35 tokens/s, 16K context) has an
OpenAI-compatible API: press L3 on its chat screen, the top bar shows `API · <ip>:8080`. Thinking is off over the API, tools are ignored, one request at a time.
The package is downloaded and checksum-verified: `C:\Users\kaam\Downloads\garlic-llm-1.20\Garlic-LLM-1.20-experimental.pkg`.
**She installs it (USB must be exFAT), presses L3, gives the address; then run the bench against it and compare with E4B; if good, add a TapeMap profile (openai_compat, no key).**
**Update 22 Nov 17:20:** her USB stick was too small, so the package was sent over Wi-Fi by FTP and now sits on the PS4 at `/data/pkg/` (size matches). PS4 = GoldHEN, `192.168.29.5:2121` that day. She installs it from GoldHEN's Package Installer with Package Source set to HDD, then presses L3 and gives the address.
**BENCHED 22 Nov 17:29–17:49, `data/phone_bench_2026-11-22_ps4.txt` [M]** (same 47 minutes, same prompt and hints, via scratch `bench_local.py 2026-11-03 2026-11-20 http://192.168.29.5:8080/v1 Qwen3.5-9B`): answered 47 of 47 · digits 0 · wrong leg 0 · over 3 lines 1 (E4B 0) · in-between NOT YET 17 of 17 · "writers still defend" 14 of 15 (E4B 15) · Mixed opening NOT CLEAR 15 of 15 (E4B 14). Mixed content, read by hand: about 5 of 15 replies say the writers stopped or are turning (E4B 12 of 15); not checked claim by claim against the day's data. Replies are over twice as long (about 266 against 121 characters on the 17 in-between minutes). About 25 s per bench minute including the laptop's own work; a short question came back in 1.8 s. **Profile added 23 Nov on her word (NOTEPAD A494):** `ps4` in `keys/profiles.json`, `phone: true`, vision off, saved NOT active (active stays `my phone`); the app's connection test passed.
**BLIND READ 22 Nov 18:11–18:53, `data/ps4_read_2026-11-22.txt` [M]** (spec `docs/superpowers/specs/2026-11-22-ps4-blind-read-design.md`, script `.superpowers/sdd/scratch-2026-11-22/ps4_read.py`; the tool's judgement stripped from the day memory, working first, one of four reads, each minute twice): same read as the tool on 12 of 47 (try 1) and 16 of 47 (try 2); 26 of 47 minutes changed read between the two tries; NOT CLEAR chosen 1 and 3 times against the tool's 15; WARNING or TURN FORMING chosen on 38 and 32 of 47. Where the working goes wrong (three minutes read by hand): (a) correct working, then a READ that does not follow from it (5 Nov 11:45: "puts WRITING, strong defense" → WARNING, both tries); (b) roles and words swapped (13 Nov 14:30 try 2: "the down-leg is defended by PUT writers", BACK read as stopped); (c) numbers taken from the story's last leg instead of NOW (−833 lots for −162). The API has no thinking (also after she switched it on in the app); "working first" is the substitute. Agreement with the tool is not proof of who is right; she has not judged the disagreements. **PASS 2, 19:19–19:33, `data/ps4_form_2026-11-22.txt` [M]** (NOW only, roles stated, a five-fact form, code derives the read, `ps4_read.py --form`): the model's own read 17 and 17 of 47, 21 minutes changed between tries; code's read from the MODEL'S form 30 and 31 of 47; whole form copied right on 10 and 8 of 47 ("no real push" filled in as SELLERS 25 times, other side COVERING as WRITING 14 times). Code filling the form from NOW gives the tool's read on 47 of 47. **Verdict: it can explain the tool's read, it cannot make it.** Written up as NOTEPAD A491 (phone build), A492 (PS4 bench), A493 (blind read).
A day-old fork (Maple 20B model, ~104 tokens/s) was checked and not recommended. On a PS4 about 9B is the ceiling for a normal model.

## 5. The cloud brain

Cheapest capable option found: **Claude Haiku 5.5**, about ₹250 a month at 40 calls a day, about ₹3,000 at 500. She must add the key herself with a
named profile set to `claude-haiku-5-5`; never a bare `keys/anthropic.txt` (TapeMap's default Claude model is Opus 5.5). A blind test on ~20 recorded minutes is owed once the key exists.

## 6. Research reports (all in `docs/research/`)

- `2026-11-21-small-models-research.md`: shortlist, phone runtimes (OlliteRT), a small checker model on the laptop as the "second model".
- `2026-11-22-cheapest-cloud-brain.md`: prices and monthly costs.
- `2026-11-22-ps4-llm-techniques.md`: how Garlic and the fork work, the tricks, the memory ceilings, five experiments.

## 7. Ideas parked, not started

- A laptop checker model (NLI / HHEM, ~0.1B) to catch the phone contradicting the tool; first test = the 15 Mixed replies.
- A two-pass loop in TapeMap: the model fills a small form, code checks it, the model writes from the checked form.
- Laptop experiments borrowed from Garlic (3-bit 9B, guessing ahead, prompt caching): optional now that the PS4 route exists.
- Re-running a block of middle layers ("looping") on a laptop model: a curiosity experiment, gains unproven for this task.
- LFM3-1.7B and Granite 4.2 on the bench; Dory and SenseNova-Loop-9B when stock llama.cpp supports them. Run Loop-9B only if the PS4's plain 9B beats E4B on the bench: if a 9B does not help our job, a looped 9B will not either.
