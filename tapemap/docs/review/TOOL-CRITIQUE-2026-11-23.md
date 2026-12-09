# TapeMap: tool critique, 23 Nov 2026

Independent review. Read-only. Nothing was changed, started, stopped or posted.

**How to read the numbers.** Every count and every point value is **[M]**: measured by me from the named log, on the recorded rows only. Scores and causes are **[I]**: my judgement. Levels carry **f** (futures) or **s** (spot). No rate is printed anywhere. Evidence days: **18, 19, 20 Nov 2026** (not expiry). 23 Nov was a **MONTHLY EXPIRY** day with a late start; it is named where used and no rule is drawn from it.

---

## 1. Verdict

**Overall: 4.4 / 10 [I]. A desk would not take a trade off this screen today.**

- It was not there at the open on any evidence day. First live row: 10:50, 10:03, 12:04 [M].
- The plan marked 7 entries TAKEN in three days. All 7 were rebuilt later. None was on screen at its own minute [M].
- It speaks from at least 17 places. On each of the three days they gave opposite arrows in the same minute [M].
- The best thing in the tool is Jarvis's day word. It said RANGE through the flat stretches of 18 Nov and TREND ▲ on both up days, and held it [M].
- The hold help wobbles. On the one big trade (+357.9 f) the partner line said AGAINST 6 times and "PALAT?" sat for 59 minutes [M].
- It is honest about what it cannot see. That is its real strength. But every minute carries about five standing notes, so a two-hour hole looks like a normal minute [M].
- Shortest way up: be on at 09:15, one verdict per trigger, one steady hold line.

---

## 2. Scores

| # | Area | Score | Why, in one line | Evidence |
|---|---|---|---|---|
| 1 | Senses and recording | **5** | Rebuilds and tags honestly, but missed every open; 118 of 291 minutes not recorded on 18 Nov; the day-type read crashes on a late start | `data/jarvis/call_<day>.jsonl`, `tapemap.log*`, `daytype.py:386` |
| 2 | The read | **5** | One good word (Jarvis day word) under five others that flip or contradict it | `call_`, `data/read/`, `data/decode/`, `data/calls/` |
| 3 | Signals and the plan | **4** | Clear rule sheet and her stop, but 0 live TAKE in 3 days; two brains judge one trigger; alerts fire against the day | `data/exec/<day>.jsonl`, `state_<day>.jsonl`, `msg_<day>.jsonl` |
| 4 | In-trade help | **4** | The plan itself held the big trade; the words around it flipped 10 times; her marked-trade voice had no live use | `data/jarvis/voice_2026-11-19.jsonl`, `data/exec/2026-11-19.jsonl` |
| 5 | Jarvis as an assistant | **3** | 6 of 18 asks answered by a model on 19–20 Nov; no key at all on 18 Nov; the fence is the good part | `data/jarvis/voice_<day>.jsonl`, NOTEPAD A495–A500 |
| 6 | Screens | **4** | Light mode and Hinglish on ui-v2; but 12 tabs, tiny text, essay tabs, English jargon on the Jarvis page, three faces | browser at 1366×860, 23 Nov 19:00 |
| 7 | After-close loop | **5** | Automatic and counts-only; but the sheet said "PALAT? 0×" for weeks and says nothing about the plan or the alerts | `eod_capture.bat`, `data/jarvis/review_<day>.md` |
| 8 | algo-lab | **4** | Honest scoreboard with kill rules; 8 lines, every one negative without its best trade; a triggered kill did not stop the line | `algo-lab/shadow/SCOREBOARD.md` |
| 9 | Engineering health | **4** | 2,607 tests pass; a crash logged 4,670 times for NIFTY alone went unseen; house docs do not mention Jarvis | pytest run, `tapemap.log*`, `CLAUDE.md` |

**Overall 4.4 [I].** Weights: read 20, signals and plan 20, in-trade 15, senses 15, screens 10, assistant 5, after-close 5, algo 5, engineering 5. The four areas a trader lives in (1 to 4) carry 70.

---

## 2b. Her questions, answered with rows

### Q1. Does it speak with ONE voice? No.

Places that give a direction or an action, by my count **17**:

1. Jarvis word (TREND ▲ / RANGE) · 2. Jarvis action word (HOLD / WATCH / PALAT?) · 3. Jarvis grade (fuel healthy / tired / flat) · 4. the WITH / AGAINST count · 5. the plan word and ticket (TAKEN / SKIP / HOLD, `execute.py`) · 6. the zone card (TAKE / SKIP n of N, `mstate.py`) · 7. THE READ word, with its own BUY / SELL strike box (`read.py`) · 8. DECODE leg call (leg jaari / thak raha) · 9. DIN, the day type on the Read tab (`onesided.py`) · 10. AAJ KA DIN, a second day type (`daytype.py`) · 11. the setups FADE, RIDE, FADE-D, ZONE n/4 · 12. the engine calls (episode, verdict, breadth, plays) · 13. FLOW push and wall events (BROKEN / DEFENDED) · 14. the trade lane (E1–E15) · 15. the partner / AI voice line · 16. TEENO on the Board · 17. the algo lines on Telegram.

**A minute where they disagree: 18 Nov 14:00, NIFTY 25,252 f [M]** (`call_`, `read_`, `decode_`, `calls_`, `msg_2026-11-18.jsonl`):

| Voice | What it said at 14:00 |
|---|---|
| Jarvis word | TREND ▲ (leg, unconfirmed) · WITH 4 · AGAINST 0 |
| Jarvis action | PALAT ▲ |
| THE READ | "RANGE khatam · TREND ▼ bana" · 7/7 khilaaf |
| DECODE leg | "▲ leg jaari · 7/7 saath" |
| DIN | CHOP |
| Engine | MOVE RUNNING UP · STRONG BULL · FADE a test of 25,304 · BREAK of 25,226 down |
| Jarvis word, 14:01 | RANGE |

What price did: 25,252 f at 14:00, 25,240 f at 15:30. The READ kept TREND ▼ on all 19 marks from 14:00 to 15:30. Jarvis said RANGE for the last 77 recorded minutes. The market moved about 12 points [M].

Two more:
- **19 Nov 10:25, 25,272 f.** Jarvis: TREND ▲ · HOLD ▲. Plan: HOLD the long, do not take the sell. Sent in the same minute: "ZONE SELL · 4/4" and "FADE SELL". Zone card: SKIP 1 of 4. READ: WAIT [M].
- **20 Nov 12:50, 25,730 f.** Jarvis: TREND ▲ · HOLD ▲ · healthy. READ: TREND ▲. DIN: TREND ▲. Plan: skipped the 12:18 sell. Sent: "FADE-D SELL · E 25,722 f · stop 25,772 f" [M].

The engine's play list named an up play and a down play in the same minute on 56 of 56, 79 of 95 and 63 of 70 NIFTY rows [M] (`calls_<day>.jsonl`).

### Q2. How stable is what she sees?

NIFTY, live rows only (`call_`, `read_`, `decode_`, `msg_`) [M]:

| | 18 Nov | 19 Nov | 20 Nov |
|---|---|---|---|
| Minutes recorded live | 173 | 290 | 217 |
| Jarvis word changes | 7 | 4 | 0 |
| Action word changes (the one shown) | 13 | 9 | 11 |
| Internal state changes behind it | 37 | 45 | 35 |
| Grade changes (healthy / tired / flat) | 12 | 43 | 35 |
| Plan word changes | 1 | 4 | 4 |
| THE READ word changes | 5 | 2 | 4 |
| DECODE leg-call changes | 19 | 8 | 16 |
| Lines in the message window, 3 indices | 100 | 75 | 61 |
| Lines that pass the phone rule (`telegram_out.wants` + 10-min gate) | 30 | 21 | 15 |

The word is steady. The grade is not: "fuel healthy / tired" changed 43 times on a day the word never wavered. The grade rides on the Telegram word line.

The count behind WITH / AGAINST is thin. Two or fewer of the eight pieces voted on 131 of 173, 201 of 290 and 128 of 217 rows. `trapped` was blind on 121, 190, 137 rows; `speed` on 92, 184, 134 [M].

### Q3. Does it get her INTO a trade and help her HOLD?

**Into: no, not on these days.** Plan signals 18–20 Nov (`data/exec/`) [M]:

| Day | Signal | Plan said | Shown | Result on the plan (f pts) |
|---|---|---|---|---|
| 18 | 09:27 SELL | TAKEN | backfill 10:51 | −32.8 (flip) |
| 18 | 09:30 BUY | TAKEN | backfill 10:51 | −46.0 |
| 18 | 09:51 BUY | TAKEN | backfill 10:51 | −73.9 |
| 18 | 12:54 BUY | TAKEN | backfill 13:57 | −29.2 |
| 18 | 13:18 BUY | plan A only | backfill 13:57 | +34.7 (plan A) |
| 19 | 09:33 BUY | TAKEN | backfill 10:04 | **+357.9** |
| 19 | 10:21 SELL | HOLD (keep the long) | **live** | not taken |
| 19 | 14:39 SELL | SKIP | backfill 14:53 | not taken |
| 20 | 10:03 SELL | TAKEN | backfill 12:05 | −60.7 |
| 20 | 10:57 SELL | TAKEN | backfill 12:05 | −40.2 |
| 20 | 11:48 SELL | SKIP | backfill 12:05 | not taken |
| 20 | 12:18 SELL | SKIP | **live** | not taken |

12 signals. 2 were live; both said "do not take". 7 TAKEN on her plan (plan B), all backfilled: 1 up, 6 down, sum +75.1 f pts, all of it from one trade she never saw as an entry.

**Hold: the rule holds, the words do not.** The plan held the 19 Nov long from 09:33 to 14:41 through seven ▼ lane events, each tagged "stop 25,100 f … away · no exit hit". That is right for her. But in the same trade:
- the partner line read AGAINST, WITH, AGAINST, WITH, AGAINST, AGAINST, WITH, AGAINST, WITH, AGAINST between 10:25 and 13:36. The trade's worst point was 0.0. In those minutes the stop (25,100 f) was never nearer than 150 points [M] (`voice_2026-11-19.jsonl`, `call_2026-11-19.jsonl`);
- the action word said "PALAT? ▲" for 59 minutes from 12:45 at 25,378 f. Low in the next 60 recorded minutes: 25,370 f. Close: 25,560 f [M];
- on 20 Nov it said "PALAT? ▲" in three runs (35, 8, 12 minutes) from 14:36 at 25,745 f; the day's high 25,800 f came after that, and the close was 25,752 f [M];
- the evening sheet printed "PALAT? said 0×" on all three days (the bug of A508, fixed 23 Nov).

Her own marked-trade voice (`voice.py`, `trademap.py`) had nothing to say: the sheets read "no marks today" on 18, 19, 20 Nov, and the newest file in `data/fold/` is 5 Nov [M]. So the one voice built for her hold was not tested by these days. **Could not check it live.**

### Q4. Is it honest?

Mostly yes, and this must be kept.
- Every plan row carries `src` live / backfill and the clock time it was written. Every Jarvis row lists what is missing.
- The phone gate drops a line older than 10 minutes, so rebuilt lines stay off Telegram (`telegram_out.gate`).
- "could not check" comes with a reason on the page and in `/api/health.coverage`.

Where it is not:
- In the message window, rebuilt READ and JARVIS lines are not tagged. 12, 15 and 4 loud lines were written 8 or more minutes after their own stamp; only FLOW lines carry "backfilled" [M] (`msg_<day>.jsonl`, `at` against `t`).
- Too many standing notes. A NIFTY row carries a median of 5, 5 and 4 notes. "BANKNIFTY chain OI too small" and "EM: could not check" sit on every row all day. "Dext footprint missing … newest 1 min blind" sits on 92, 184, 134 rows [M]. The 18 Nov hole (11:57 to 13:56) was one more note in that list.
- On 23 Nov at 19:00 (expiry, after close) the Jarvis header still showed "ZONE · your rules · BUY 09:36 · TAKE · GRADE S 3 lots". By the notepad (A508) that signal was backfilled at 11:37 and stopped at 10:51 for −144.7. The tile does not say so. One sighting, expiry day: a lead, not a finding.
- AAJ KA DIN shows "could not check — ValueError: max() iterable argument is empty". That is a crash, not a reason (attack 5).

### Q5. Tool or essay?

- **ui-v2 Read tab:** a tool. Grid, pills, Hinglish, light. But very dense and small at 1366×860, and it holds six voices for one index (DECODE, DIN, four setups, THE READ, its TRADE box, ENGINE).
- **Signals tab:** an essay. Paragraphs explain the counts.
- **Board tab:** after the close it read "BOARD PADHA NAHI JA SAKA · could not check". Honest. Not judged live.
- **Jarvis page:** a chart with nine layer switches and a log. The log is English jargon: BROKEN, DEFENDED, WEAKENING, RETREATING, FUEL SPENT, OPTIONS FUEL PAUSED, TOP RISK. No Hinglish chips except "din ki kahani". 189 log lines on 23 Nov [M]. THE WORD "TREND ▼" sits above ACTION "PALAT? ▼": two words, one box.
- **The message window** floats over the right third of every tab at 1366 wide.
- **Faces:** ui-v2 (12 tabs), the Jarvis page, the Dext panel, the Option Battlefield (8790), the window, Telegram. Too many for one trader.

### Q6. Would a desk take a trade off this?

No. Section 6 has the shortest list that changes the answer.

---

## 3. Top five attacks

### Attack 1. It is not there when the trade happens.
- First live Jarvis row: 18 Nov 10:50 · 19 Nov 10:03 · 20 Nov 12:04 · 23 Nov 11:34 (expiry) [M] (`call_<day>.jsonl`). Four sessions, four missed opens.
- 18 Nov: 118 of 291 minutes in the live span were not recorded (hole 11:57–13:56). 19 Nov: 48 of 338 (14:04–14:51) [M].
- The 18 Nov log shows "jarvis pass: 6233.9 s" and a DNS failure at 13:56 (`tapemap.log.2`). It looks like the laptop slept or lost its network [I]. The tool sent no alarm in the hole; "CAN'T SEE" was written at 13:56, 119 minutes after its stamp [M].
- Result: 7 of 7 TAKEN entries were never on screen (Q3). The +357.9 f trade of 19 Nov was first written at 10:04, 31 minutes after its trigger.
- The anytime-start rule is kept in the logs. It cannot give back a trade that has already left.

### Attack 2. Many voices, opposite arrows, the same minute.
- 18 Nov 14:00: READ "TREND ▼ bana" and DECODE "▲ leg jaari 7/7 saath" in one minute, in a market that then moved 12 points (Q1).
- THE READ lagged or fought Jarvis on 2 of 3 days: TREND ▼ for 95 minutes of range on 18 Nov; TREND ▲ at 12:45 on 20 Nov against Jarvis's 10:38 [M].
- The engine stamps its own calls CONTRADICTED more than anything else: 127 of 259, 276 of 466, 145 of 335 [M]. On 19 Nov, a day that rose from 25,270 f to 25,560 f in the live span, the breadth call (STRONG BULL / LEAN BULL) was stamped CONTRADICTED 49 times and BACKED 11 [M] (`calls_2026-11-19.jsonl`).
- Two modules answer her first question of the day (trend or chop): `onesided.py` and `daytype.py`.

### Attack 3. Two brains judge one zone trigger, and the alerts fire against the day.
- Plan (`execute.py`) against zone card (`mstate.py`) on 9 triggers [M] (`exec/`, `state_<day>.jsonl`): they differ on 5. The card said SKIP (1 of 3) on the 19 Nov 09:33 BUY (+357.9 f). It said TAKE on all four 20 Nov sells (−60.7, −40.2, and two the plan skipped).
- Her four-piece alert reached 4/4 twice: NIFTY SELL 19 Nov 10:25 (25,270 f: low 25,250 f, then 25,319 f by 10:52, close 25,560 f) and SENSEX SELL 20 Nov 13:25 (83,700 f: low 83,692 f, high 84,054 f). NIFTY's Jarvis word read TREND ▲ at both minutes (SENSEX's own word read RANGE at 13:25) [M]. Two rows only; no rule from them.
- FADE-D SELL was sent twice on 20 Nov (12:50, 13:45) after DIN read TREND ▲. Her words: "trned start from morning one sided rally i skip those signals".
- Two stops for one sell: the plan's 25,315 f and the FADE line's 25,386 f, 71 points apart, 19 Nov 10:21–10:25 [M]. Her open question 3 (which stop the page shows) is still open.
- The plan took the 20 Nov 10:57 sell 19 minutes after Jarvis said TREND ▲. The plan's TREND check is a VWAP clock (120 minutes); Jarvis reads structure. Two rulers for one question.

### Attack 4. It does not help her hold.
- Her finding: the setup pays only when held. The tool's words on the one trade that paid: 6 × AGAINST, 59 minutes of PALAT?, a grade that changed 43 times that day (Q2, Q3).
- The plan's own hold was right. The noise sits in the lines around it.
- The voice built for her marked trades was not used on any evidence day. Nothing shows she can rely on it.

### Attack 5. It breaks silently, and the tests stay green.
- `daytype.py:386` raises `ValueError: max() iterable argument is empty` on every poll when the server starts after the first hour. NIFTY alone: 2,305 times on 18 Nov, 1,068 on 20 Nov, 1,297 on 23 Nov; none on 19 Nov (start 10:01) [M] (`tapemap.log*`). It is her first question of the day, and it was dead on 2 of 3 evidence days.
- pytest today: 2,607 passed, 4 skipped, 1 xfailed, 460.5 s [M]. The repo's own rule 9 says a green suite is not evidence. This proves it again.
- From the notepad (leads, not re-measured): the trend-sell log crashed every evening from 18 Nov until found on 20 Nov (A479); the sheet counted PALAT? as 0 every day (A508).
- `server.py`: 7,784 lines, 238 functions, 135 `except Exception` [M]. Fail-soft keeps the page up. It also hides a dead module for days.

---

## 4. What is good and must be kept

- **Jarvis's day word.** RANGE on 132 of 173 recorded minutes on 18 Nov; those minutes spanned 72 points (25,222 f to 25,294 f). TREND ▲ from 10:47 on 19 Nov and from 10:38 on 20 Nov, 0 changes live on 20 Nov [M]. Make this the one headline.
- **The plan (`execute.py`).** One rule sheet, her stop, a try count, a 15:00 cut. It held the 19 Nov long, kept it through the 10:21 sell, and skipped the 11:48 and 12:18 sells on 20 Nov.
- **The honest log.** `src`, `at`, "could not check" with a reason, `/api/health.coverage`, the phone's 10-minute gate.
- **The trade lane.** Each event says what it is and adds "stop … away · no exit hit". This is the right grammar for holding.
- **The fence.** A wrong model answer is refused and the engine line shows instead.
- **The day read by code** (`daybook.dayread`): code reads, the model only words it. Right design. One day old, born on an expiry day.
- **`eod_capture`.** Automatic, idempotent, counts and medians only.
- **OI Flow.** Kept on her word. I did not open it.
- **algo-lab's discipline:** kill rules written first, INCONCLUSIVE under 15, rupees per lot.

---

## 5. What to cut (her word decides each)

1. **The engine calls** on every face (Read tab ENGINE row, Board). The tool stamps them CONTRADICTED most often, and START-HERE lists the engine stream as dead. Keep the log.
2. **THE READ word as a second direction.** Keep its levels (FLIP, T1, T2) and writers. Drop its word from the header and from Telegram.
3. **DECODE "leg jaari / thak raha" lines** in the window: 19, 8, 16 changes a day.
4. **The zone card verdict.** One brain for the zone: the plan. The card's pieces can ride on the ticket as evidence.
5. **FADE / FADE-D / ZONE n/4 as stand-alone phone alerts.** Evidence on the ticket, not three more signals.
6. **One of the two day-type modules** (`onesided.py` DIN, `daytype.py` AAJ KA DIN).
7. **The grade word** "fuel healthy / tired" on the phone line.
8. **algo lines** demo_sell, demo_buy, v2, v3, v5. Keep v4 (her zone) and v7. v6's own kill rule has fired (−14.4R from peak against a limit of 6): stop it as written. It took two more paper trades on 23 Nov [M].
9. **Tabs.** 12 is too many. I opened Read, Board, Trade, Signals, Algo. Signals is an essay and should go behind the evening sheet. The other seven I did not open and do not judge.
10. **Standing health notes.** Say them once at start, not on every row.
11. **Docs.** `docs/` is 841 MB, 5,307 files: 314 md, 72 html mockups, 906 png, 304 py [M]. The live Jarvis page is `docs/kahani/review/mockup/jarvis3.html` (302 KB): move it out of a mockup folder. `CLAUDE.md` and `START-HERE.md` mention Jarvis 0 times and name a retired GoCharting extension as "the face" [M].

---

## 6. The fix list, ranked

| # | Fix | File | Smallest change that works | Score it moves |
|---|---|---|---|---|
| 1 | Be on at the open | Windows Task Scheduler (hers, like the EOD task) | A weekday 09:00 task that runs `start-v2.bat` detached. If the token is dead, the HEALTH line already goes to Telegram: make it say "TOKEN chahiye". | Senses 5→7 · Signals 4→5 |
| 2 | Alarm inside a hole | `server.py` (the pass that already logs "jarvis pass: N s") | When a pass ends more than 2 minutes after the last one, send one HEALTH line at once: "RECORDING NAHI HH:MM–HH:MM". | Senses · Honesty |
| 3 | Day type on a late start | `daytype.py:386` | If no bar before the IB end, build the first hour from the REST 1-min bars (`live.build_session` has them), else return "could not check — first hour not recorded". One test with a 12:00 start. | Senses · Engineering 4→5 |
| 4 | One verdict per trigger | `messages.py`, `telegram_out.wants` | For NIFTY, the phone gets the plan's ticket (TAKE / SKIP / HOLD, entry f, her stop f). SETUP lines go quiet when the plan says SKIP or HOLD; their pieces ride on the ticket. | Signals 4→6 · Read 5→6 |
| 5 | One stop | `messages.py` setup line | Print the plan's stop (the extreme). The band stop moves to detail. Needs her answer to open question 3. | Signals |
| 6 | A steady hold line | `jarvis_voice.py` partner line, `jarvis.action_words` | Inside a plan or marked trade show one line: HOLD · stop f · points away · the last higher low (or lower high) still held. Change it only when that swing breaks or the wrong-line is touched. No clock, no fraction. | In-trade 4→6 |
| 7 | One day word on top | `ui-v2/src/read/ReadTab.tsx`, `jarvis3.html` | Jarvis word as the only header word. READ word, DECODE call and ENGINE row move to detail. | Screens 4→5 · Read |
| 8 | Evening sheet that answers her question | `tools/jarvis_review.py` | Add three blocks: start time and holes · each plan signal (live or backfill, TAKEN / SKIP, f points) · alerts sent, by kind. Counts only. | After-close 5→7 |
| 9 | Plan's TREND check beside Jarvis's word | `execute.py` ticket | Show both as a chip ("VWAP clock: no · structure: TREND ▲"). Log forward. No rule change without a new registration. | Signals |
| 10 | Enforce the lab's kills | `algo-lab/shadow.py`, `live_algo.py` | A "stop" rule that reads TRIGGERED switches the line off until her review. | algo 4→5 |
| 11 | House docs | `CLAUDE.md` | Replace "Current state (2026-10-24)" with 20 lines: Jarvis, the plan, Dext, the three faces. | Engineering |

**One point higher (4.4 → about 5.5 [I]):** fixes 1, 3 and 4. Present at the open, the first question alive, one verdict on the phone.

**The ceiling: about 7 [I].** Why not higher:
- One laptop, one manual token a day, one process. It will miss days.
- The edge is not proven forward on this tool: 7 plan trades in three days, carried by one. The lab's eight lines are all negative without their best trade.
- Her setup pays only when held, and holding is hers. A tool can stop shaking her; it cannot hold for her.
- Writers and OI are the effect of the move, one to two bars behind (her own CAUSE-EFFECT sheet). The read can confirm; it cannot lead.
- To pass 7 it needs months of live rows, shown at their minute, with her marked trades beside them.

---

## 7. What I could not check, and why

- **Telegram delivery.** I did not open `telegr` or `keys` (rule). The phone counts are the rule applied to the log, not sends.
- **The Dext panel inside Dext.** A desktop app; not opened. I read only its folder: version 0.9.4, uncommitted, `content/embed.js` untracked, seven backup folders beside it.
- **`voice.py` / `trademap.py` live.** No marked trade on 18–20 Nov.
- **The Jarvis page in market hours.** Seen once, 23 Nov 19:00, after the close, on an expiry day.
- **Seven ui-v2 tabs:** Flow, VPIN, OI Flow, War, Speed, Validate, Options. Not opened. The Option Battlefield (8790) not opened.
- **Commands.** No POST allowed. The only command log is 23 Nov: three rows, test presses.
- **The cause of the holes.** 18 Nov: the log points to sleep or network [I]. 19 Nov 14:04–14:51: not read.
- **Her real trades.** The page says "tradebook aaj import nahi". I cannot set the tool beside what she did.
- **algo-lab code.** Not run. Scoreboard and ledger read only.
- **Days before 18 Nov.** Not measured by me.
- **Whether a late start is her choice or a failure.** The logs do not say.
- **pytest:** run once, 2,607 passed, 4 skipped, 1 xfailed, 460.5 s. Nothing else was run that writes.

---

## 8. Against the earlier reviews

Written last. The scores in section 2 were saved before I opened these three files, and I have not changed them.

Files read: `docs/jarvis-panel/fable-2026-11-15/FABLE-JARVIS-REVIEW-2026-11-15.md` (Jarvis 5 / 10, its mockup 7.5), `docs/setup-review/FABLE-STORY-REVIEW-2026-11-17.md` (method 6, execution 4), `docs/setup-review/FABLE-10-OF-10-2026-11-17.md` (reachable 8, "I will not write 10").

### 8a. What improved since them

| Their attack | Now | Evidence |
|---|---|---|
| The plan had no DEEP test, no grade, no 2R hold, no trail, no stand-down; it skipped on GAP and FLOW (15 Nov, §0.3, §5 items 1–7) | **Fixed.** All seven are in `execute.py`. | Rows carry `extz`, `grade`, `left`, `state_30`, `add`; GAP and FLOW are shown in `chk`, the skips are TREND; the 19 Nov long closed on TRAIL-SIGN [M] (`data/exec/`) |
| The page drew 1-min bands, not her 3-min bands (15 Nov, §0.6) | **Fixed** [M: `jarvis3.html` reads `bands3` and labels "3-min bands"]. Not checked against her chart. | page source |
| A plan trade got no in-trade help; only a marked trade did (15 Nov, §0.5) | **Half fixed.** A plan trade now gets the trade lane and a partner line. The lane is good. The partner line flips (Q3). | `exec/2026-11-19.jsonl`, `voice_2026-11-19.jsonl` |
| No "who is forced" read (17 Nov, gap 1) | **On screen now**: the lane's LONGS LEAVING / NEW SHORTS, the FUEL tile, the day read's futures-OI line. | lane rows E7, 18–19 Nov |
| The market word changed 23 times inside one trade on 9 Nov (15 Nov, §0.4) | **Better.** 7, 4 and 0 changes a day on 18–20 Nov [M]. | `call_<day>.jsonl` |

### 8b. What did not improve

| Their attack | Still true | Evidence |
|---|---|---|
| "Three other voices talk over it, and they flicker." Demote the ACTION word and the market word to "other voices". | THE WORD and ACTION are still the head of the right panel. The action word changed 13, 9, 11 times a day. A new flicker was added: WITH / AGAINST on the partner line. | page seen 23 Nov; 0 matches for "other voice" in `jarvis3.html` [M] |
| The zone card, the §1d gate and the old band read are dead as the zone verdict: take them off the face. | The card is still computed, logged, spoken in the voice line for SENSEX and BANKNIFTY ("TAKE (1 of 4 read) … her gate (§1d): NOT legal", 18 Nov 13:59), and it differed from the plan on 5 of 9 triggers. | `state_<day>.jsonl`, `voice_2026-11-18.jsonl` |
| Remove FUEL 500 lots, SPEED ×2, ROOM as a target and the WALL STORY stage row. | All four were on the page on 23 Nov. | page text, 19:00 |
| Add the exit rail, "EXITS HIT 0 of 4" and the stop-used bar. | Not on the page: 0 matches for "EXITS HIT" and "stop used" in `jarvis3.html` [M]. The lane's "no exit hit" is the only trace. I saw no open trade, so the in-trade panel itself was not seen. | page source |
| FADE-D is a confirmation after entry, never a reason to enter: change the wording (17 Nov, improvement 1). | FADE-D still goes out as its own entry line with E and stop: 20 Nov 12:50 and 13:45, both sells against TREND ▲. | `msg_2026-11-20.jsonl` |
| The FADE-D rows in the message stream and in `confluence_log` disagree; run a read-only compare first (17 Nov, 3b-7 and build step 0). | Not done. The notepad found the same hole again on 23 Nov (A508: the 13:15 FADE-D BUY has no window in the log; "not investigated"). No compare tool in `tools/`. | NOTEPAD A508 |
| The day read by 10:00 and a pre-open card (10-of-10, gaps 6 and 8). | No such card seen. On 18, 20 and 23 Nov the server was not up at 10:00, and the day-type module crashes on a late start (attack 5). | `tapemap.log*` |
| A story ledger: story, expectation, killer, one word a minute (10-of-10, gap 2). | The shape was built into the AI ask lane (Read / Story / Expectation / What flips it). That lane answered 6 of 18 asks on 19–20 Nov. The code day read carries "what would change it"; it is one day old. | `voice_<day>.jsonl`, A499, A502 |

Not checked by me: QUIET as one composed state; a frozen chain read as CAN'T CHECK; expression in the hold line; the forward bars F1–F4.

### 8c. Where I agree, and where I differ

- **Same finding, different road.** Fable: "what IS proven is your zone + DEEP + your stop + the hold … a read that PICKS the winning zone signals is not proven." My rows say the same: the plan is the keeper, the reads around it disagree with each other, and none of them chose well on 18–20 Nov.
- **Honesty.** Fable gave it 8. I agree it is the tool's best trait.
- **The ceiling.** Fable: 8 reachable for the read. Mine: about 7 for the whole tool. The gap is what Fable did not review: three late starts, two holes, a crash logged thousands of times, three faces. The method can be an 8 while the tool that carries it is not.
- **One row against Fable's DEEP rule.** The +357.9 f trade of 19 Nov was a shallow signal (extreme 1.86σ, grade S). Under the 15 Nov plan it was paper. Her 17 Nov ruling (shallow is size 3, never a skip) is what put it on the plan. One row; no rule from it.

### 8d. Where I now disagree with myself

- **Signals and the plan: I gave 4.** After reading the 15 Nov review I think I marked the plan's design too low. Seven tested fixes went into `execute.py` in eight days and they behaved as written on 19 Nov. As a rule sheet it is nearer 6. My 4 is for what reached her screen at the right minute, which was nothing. The score stays; read it as "delivery 4, design 6".
- **"17 voices" may be an under-count.** Fable counted about 31 reads on the Jarvis page alone. I counted only the places that name a direction or an action.
- **I called the Jarvis page's English log a fault** against her Hinglish rule. The 15 Nov review records that English was her own 28 Oct choice for Jarvis. So that is a split between two of her rules, not a defect. The jargon count stands; the language point is hers to settle.
