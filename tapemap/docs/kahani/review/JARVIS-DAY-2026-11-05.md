# Jarvis on Thu 5 Nov 2026 (SENSEX 0 DTE): the calls against the tape

Her ask: "how much was our tool able to tell or decode the market — rate the Jarvis calls ... brutal review".

Read-only. No code, server or data touched. [M] = measured from files. [I] = trader inference.
No hit rate. Labels are per call, never added up into a score.

Sources:
- **Said:** `data/jarvis/call_2026-11-05.jsonl` (680 rows: SENSEX 336, NIFTY 344, **BANKNIFTY 0**), `voice_2026-11-05.jsonl` (49).
- **Cross-reads:** `data/read/`, `data/decode/`, `data/reader/`, `data/trigger_log.jsonl` (her zone triggers).
- **Truth:**
  - spot 1-min built from `data/chain/chain_{idx}_2026-11-05.jsonl`;
  - `data/tape/fut1m_SENSEX_2026-11-05.json`;
  - SENSEX 78900 CE LTP from the chain;
  - her fills from `data/dext_orderbook_2026-11-05.csv`;
  - yardstick: `docs/review-2026-11-05/MARKET.md` (A248).
- The live server ran the code **before** the 5 Nov after-close fix (f351830). This is what her screen showed.
- Labels:

  | Label | Meaning |
  |---|---|
  | RIGHT | right word, in time |
  | LATE | right word, but after the move was mostly done |
  | WRONG | the word was against what followed |
  | FLICKER | changed and came back, or churned, inside a few minutes |
  | BLIND | no usable word: gated, could not see, or no row |

- `d15` / `d30` = spot change 15 / 30 min after the call [M].

---

## 0. The verdict in five lines

1. **The lean was right.**
   - SENSEX ▲ from 11:30 and NIFTY ▲ from 11:02 held to the close, with no flip back [M].
   - A CE holder who obeyed only the lean and its PALAT line would have stayed in from 11:41 to 15:00 [I, §3.3].
2. **The opening was dark.**
   - Both indices said OPENING until 10:00. Under it, the engine's own leg read TREND ▲ with WITH 4–8 from 09:40 [M].
   - The first real word was **HOLD ▲ at 10:00, 6 min after the morning top** [M].
3. **The SENSEX count was starved all day.**
   - 3 of 9 pieces gave no vote on all 289 rows (10:00–15:00): `wf7` blind, `answer` not counted by design, `fut_oi` flat.
   - 152 of 289 rows had N ≤ 1 (one or zero pieces voting) [M].
   - Her index was the one Jarvis read worst.
4. **The state words churned on top of a correct lean.**
   - HOLD / WATCH / PALAT? / HOLD all carry the same holder instruction ("hold, stop = PALAT line").
   - Still, the word changed 23 (SENSEX) and 22 (NIFTY) times [M].
   - The worst one: **PALAT? ▲ at 14:24, at the SENSEX pullback low**. The 78900 CE then went 387 → 634 by 14:52 [M].
5. **The calls were not what shook her out.** The screen failed to *hold* her.
   - 13 of her 19 exits came while the screen said HOLD ▲ or TREND ▲ [M].
   - The HOLD word looked the same at 0 voices as at 5 [M]. The voice never said the word [M]. Telegram muted the last two calls [I, A251].

---

## 1. SENSEX (what she traded)

**Day [M]:**
- Open 78,740.
- Low **78,553 at 09:32**.
- High **79,464 at 14:52**.
- Last 79,310.
- 0 DTE.

78900 CE [M, chain LTP]:

| Time | 78900 CE | Note |
|---|---|---|
| 09:32 | 122.5 | the low |
| 09:55 | 280.5 | morning top |
| 10:06 | 194 | PALAT ▼ |
| 10:44 | 122.7 | |
| 11:41 | 177 | HOLD ▲ |
| 12:26 | 198.5 | TREND ▲ |
| 13:48 | 630 | |
| 14:24 | 387 | PALAT? ▲ |
| 14:52 | 634 | |
| 15:00 | 552 | |
| 15:29 | **409** | spot 79,387 → 79,373, only −14 |

### 1.1 Timeline grid (spot legs [M] vs the word on screen [M])

| # | Leg (spot) | Jarvis said | Label | Evidence |
|---|---|---|---|---|
| 1 | 09:17–09:32 ▼ 78,745 → **78,553** (−192) | OPENING, lean ▲. **Lean flipped ▼ 09:32–09:35** | BLIND + WRONG flip | the lean turned ▼ in the minute of the day's low; +439 in the next 23 min |
| 2 | 09:32–09:55 ▲ 78,553 → 78,992 (**+439**) | OPENING. The leg row read `TREND ▲ · TOOT 09:42 · fuelled 09:40` from 09:44; count W4–5 A0–1 from 09:40 | **BLIND (gated)** | the engine decoded the drive by 09:40–09:44; the word could not say it (`action_words`: before 10:00, OPENING only) |
| 3 | 09:55–10:14 ▼ 78,992 → 78,707 (−285) | **10:00 HOLD ▲** (78,879) → 10:01 WATCH ▲ → **10:06 PALAT ▼** (78,766) | HOLD **LATE**; PALAT ▼ **RIGHT, late** | HOLD came 6 min after the top (d15 −69). PALAT ▼ exited the CE at 194 vs 280 at the top; the CE was 122.7 by 10:44 |
| 4 | 10:14–10:44 box 78,640–78,853 | HOLD ▼ 10:11 · PALAT? ▼ 10:17 · HOLD ▼ 10:29 · PALAT? ▼ 10:32 · HOLD ▼ 10:38 | **FLICKER** | 4 changes in 27 min; HOLD ▼ ↔ PALAT? ▼ went back and forth twice. The lean ▼ itself was right: new low 78,640 at 10:44 |
| 5 | 10:44–11:30 ▲ 78,640 → 78,843 (+203) | HOLD ▼ to 11:20, then PALAT? ▼ 11:20, then **PALAT ▲ 11:30** (78,843) | HOLD ▼ **WRONG**; PALAT ▲ **RIGHT, LATE** | count **W0 A0 on 28 rows, 10:50–11:18** while spot rose +155 from the low. PALAT ▲ came 46 min and +203 after the low |
| 6 | 11:30–12:25 grind 78,822–78,952 | PALAT ▲ → **HOLD ▲ 11:41** (78,846) | **RIGHT** | the lean ▲ never flipped again |
| 7 | 12:25–13:48 ▲ 78,942 → **79,454** (+512) | **TREND ▲ 12:26** (78,942) · HOLD ▲ 12:32–13:41 (69 min) · TREND ▲ 13:41 (79,319) | TREND 12:26 **RIGHT**; the HOLD stretch **RIGHT** for a holder; TREND 13:41 **LATE** | 12:26 is the 78,900 break (A248: 12:25–12:40). TREND was on screen 14 of these 83 min, though 40 of the 83 rows had WITH ≥ AGAINST + 2 |
| 8 | 13:48–14:22 ▼ 79,454 → 79,216 (−237) | HOLD 13:54 · WATCH 13:59 · HOLD 14:05 · WATCH 14:18 (79,326) | **FLICKER**; WATCH 14:18 **LATE** | HOLD and WATCH swapped twice in 24 min while spot sat at 79,317–79,404. By 14:18 the first −110 was already done |
| 9 | 14:22–14:52 ▲ 79,216 → **79,464** (+248, new spot high) | **PALAT? ▲ 14:24** (79,249) · HOLD ▲ 14:44 (79,403) | PALAT? **WRONG** (a shake-out); HOLD 14:44 **RIGHT on spot, by accident** | PALAT? came 2 min after the low, on **W0 A1**: the only vote against was her 14:09 / 14:16 SELL trigger. d15 +136; CE 387 → 634. The wrong-line said "back to HOLD on a real new high past **79,652f**". That was a thin-future print (640 qty, basis +198). The future never got back there; its high after 14:00 was 79,599 at 14:08. Spot made the new high at 14:52 (79,464 > 79,454). HOLD came back only because the latch lapsed (A251) |
| 10 | 14:52–15:29 ▼ 79,464 → 79,310; CE 634 → **409** | PALAT? ▲ 14:59 (79,402) · CAN'T SEE 15:02–15:11 · HOLD ▲ 15:11 on **W0 A0** · **no rows 15:12–15:30** | PALAT? **RIGHT**; then **BLIND**; HOLD ▲ **WRONG** for a 0 DTE CE | from 15:00 to 15:29 the premium fell 143 while spot fell 14: expiry decay. Jarvis has no expiry word. The server was paged out (A246) |

### 1.2 Her 19 round trips against the word on screen [M]

| Word on screen at her **exit** | Exits | Her P&L in that group (₹) |
|---|---|---|
| OPENING (09:19–09:43) | 4 | −68 |
| PALAT? ▼ (10:19) | 1 | −202 |
| PALAT ▲ (11:37) | 1 | −143 |
| **HOLD ▲ / TREND ▲ (11:43–13:47)** | **13** | +2,226 |
| Total | 19 | **+1,813** (matches A248 / her book) |

- **11:41–13:47:** the screen said HOLD or TREND ▲ for 126 minutes straight [M]. She exited 13 times inside that stretch.
- **10:19:** she bought under PALAT? ▼, whose line said "no new CE". It lost 202 [M]. Jarvis was right there.
- **09:18 entry at 202, held to 15:00:** the CE was 552, so +350 pts × 20 = +7,000 [M].

**What Jarvis's own lines would have done with that 09:18 CE** [I]:
- Its rule: only PALAT exits. HOLD, WATCH and PALAT? all say "hold, stop = the PALAT line".
- Fills are assumed at the chain LTP.

| Time | Word | Action | 78900 CE |
|---|---|---|---|
| 09:18 | OPENING | in (her fill) | 202 |
| 10:06 | PALAT ▼ | out | 194 |
| 11:41 | HOLD ▲ | in ("buy the CE on the pullback") | 177 |
| 14:59 | PALAT? ▲ | still holding: the PALAT line 79,214f was never touched | 561 |
| 15:00 | | out | 552 |

- Result: −8 + 375 = **+367 pts ≈ ₹7,340 at 20 qty** [I]. One path on one day, not a rule.
- The lean carried the trend. The state words around it are what would have made a human let go.

---

## 2. NIFTY

**Day [M]:**
- Spot open 24,341.
- Low **24,310 at 09:32**.
- High **24,576.5 at 13:48**.
- Last 24,537.
- Fut high 24,641.6 at 13:48 (A248).

### 2.1 Timeline grid

| # | Leg (spot) | Jarvis said | Label | Evidence |
|---|---|---|---|---|
| 1 | 09:19–09:32 ▼ 24,366 → **24,310** (−56) | OPENING; **lean ▼ 09:31–09:35** | BLIND + WRONG flip | lean flipped in the minute of the day's low (09:32:56) |
| 2 | 09:32–09:54 ▲ 24,310 → 24,440 (**+130**) | OPENING; count **W7–8 A0** at 09:40–09:50 | **BLIND (gated)** | the strongest count of the day, with no word |
| 3 | 09:54–10:13 ▼ 24,440 → 24,361 (−79) | **HOLD ▲ 10:00** (24,406) · PALAT? ▲ 10:02 (24,389) · RANGE 10:08 (24,370) | HOLD **LATE**; PALAT? **RIGHT**; RANGE **RIGHT** | HOLD came 6 min after the 09:54 top. The dead box 10:15–11:25 followed |
| 4 | 10:13–11:30 box 24,347–24,402 | PALAT? ▼ 10:17 · **PALAT ▲ 10:18** · ROTATION ▲ 10:23 · RANGE 10:43–11:41 | **FLICKER**, then RANGE **RIGHT** | the arrow went ▼ → ▲ in 1 min, with 3 changes in 6 min inside a 55-pt box. RANGE then held 58 min, correctly |
| 5 | 11:30–12:59 step + grind 24,375 → 24,442 | HOLD ▲ 11:41 (24,408) · WATCH 12:05 · HOLD 12:17 · WATCH 12:44 · HOLD 12:53 | HOLD 11:41 **RIGHT, a little late**; then **slow FLICKER** | 4 HOLD ↔ WATCH changes in 48 min, inside a 44-pt grind. The 11:40 BADA buyer (419 lots at 24,460f, A248) was "BADA PRINT: could not check" on **all 344 rows** |
| 6 | **13:00–13:48 ▲ 24,440 → 24,576** (fut +148) | HOLD 12:53 · **WATCH ▲ 13:08** (24,457) · TREND ▲ 13:17 (24,473) · HOLD 13:29 · TREND ▲ 13:38 (24,527) · HOLD 13:47 (24,564) | WATCH 13:08 **WRONG**; TREND 13:17 **LATE but right**; TREND 13:38 **RIGHT** | 13:00–13:02 had **W5 A1**, but the leg sat in a pause at the 13:02 close. At 13:08, W1 A2: `answer` against, plus `setup` against (her **12:30 SELL** trigger at 24,469.5, still inside its 45-min window). d30 after 13:08: +70. TREND 13:17: d30 +91 |
| 7 | 13:48–14:24 ▼ 24,576 → 24,501 (−75) | HOLD to 14:14 · **WATCH 14:14** (24,552) · PALAT? ▲ 14:24 (24,514) | WATCH **RIGHT**; PALAT? **LATE** | WATCH came before −51 more. PALAT? came in the minute of the low, on an honest W0 A5. The flow read was right; the timing was a minute or two late |
| 8 | 14:24–14:52 ▲ 24,501 → 24,575 (no new high) | PALAT? to 14:44 · **HOLD ▲ 14:44** (24,554) | HOLD **WRONG by its own line** | no new high past 24,642f; d15 0. A251 / R1 (fixed after close) |
| 9 | 14:52–15:29 ▼ → 24,537 | PALAT? 15:00 · HOLD ▲ 15:11 on **W0 A1** · no rows 15:12–15:30 | PALAT? **RIGHT**; then **BLIND** | 15:11 says HOLD with the count against. Rows are missing 15:01–15:06, 15:08–15:10 and 15:12–15:30 (RAM, A246) |

---

## 3. Flicker and the key moments

### 3.1 Word changes (live log, first word excluded) [M]

| | SENSEX | NIFTY |
|---|---|---|
| Word changes | **23** | **22** |
| Lean flips | 4: 09:32, 09:35, 10:06, 11:30 | 6: 09:31, 09:35, 10:08, 10:18, 10:43, 11:02 |
| Lean flips after 11:30 | **0** | **0** |
| Words that lived ≤ 5 min | 6 | 3 |
| A → B → A within 6 min | **4**: 10:29, 10:32, 12:26, 13:59 | **0** |
| Arrow reversed within 5 min | 0 | **1**: PALAT? ▼ 10:17 → PALAT ▲ 10:18 |
| Busiest cluster | **9 changes, 10:00–10:38** | **7 changes, 10:00–10:43** |
| Second cluster | 5 changes, 13:54–14:24 | 5 changes, 12:05–13:08 |
| Telegram | the 21st word (14:44) and later were window-only (cap 20/day, A251) [I] | same |

- **Against 31 Oct:** the 21 / 29 / 30 Oct replays gave 52–79 changes a day. Today's live log gave 22–23.
  - Those are different bases (a replay vs the live log), so the comparison is direction only.
  - The fixes of 1–4 Nov cut the churn. They did not remove it.
- **Words shown late:** each word reached the screen 1 min after its minute (321 SENSEX rows, 237 NIFTY) or 2 min after (14 SENSEX, 106 NIFTY) [M].

### 3.2 The key moments for a CE buyer

| Moment [M] | SENSEX said | NIFTY said | Useful to a CE buyer? |
|---|---|---|---|
| 09:15–09:32 drop to the low | OPENING; lean ▼ at the low | OPENING; lean ▼ at the low | **No.** It was silent, and the one directional chip flipped the wrong way at the low |
| 09:32–09:55 turn up / drive | OPENING (leg row: TREND ▲, TOOT 09:42) | OPENING (W7–8 A0) | **No.** The engine knew; the word was gated |
| 09:55–10:14 top / pullback | HOLD ▲ at 10:00, then PALAT ▼ at 10:06 | HOLD ▲ at 10:00, then PALAT? 10:02 | **Partly.** The exit was right, but 6–11 min after the top |
| 11:30 turn | PALAT ▲ at 11:30 | HOLD ▲ at 11:41 | **Yes**, late |
| 12:25–13:48 run | TREND 12:26, then HOLD 69 min, then TREND 13:41 | WATCH 13:08 at the break, TREND 13:17 | **SENSEX yes**: it never said leave. **NIFTY**: one wrong WATCH at the start |
| 14:00–14:30 pullback | WATCH 13:59 / HOLD 14:05 / WATCH 14:18 / **PALAT? 14:24 at the low** | WATCH 14:14 (right), PALAT? 14:24 at the low | **No.** It told her to be careful at the bottom, not at the top |
| 14:52 high | HOLD ▲ (since 14:44) | HOLD ▲ (since 14:44; no new high) | **No.** Nothing said "book on 0 DTE past 14:30" |
| post-15:00 expiry collapse | PALAT? 14:59, CAN'T SEE, HOLD ▲ on W0 A0, then **no rows 15:12–15:30** | PALAT? 15:00, HOLD ▲ on W0 A1, gaps | **No.** It had no expiry mode and went dark. Her own 15:00 rule covered it |

### 3.3 The cross-check that was right all day

THE READ (`read.py`) changed its word **2 times per index** all day [M]. NIFTY: TREND ▲ from 09:50. SENSEX: LEAN ▲ from 10:15. BANKNIFTY: TREND ▲ from 10:00.

| Module | Word or view | Right? |
|---|---|---|
| THE READ | the quiet, right word (above) | right |
| Jarvis | shows THE READ only as a cross-check line | — |
| DECODE §1o day type | CHOP for SENSEX from 10:50 and NIFTY from 11:00 to the close [M], on a one-sided short-covering day | wrong |
| DECODE call | 46 changes (SENSEX) / 38 (NIFTY) [M] | noisier than Jarvis |

---

## 4. What it decoded, what it got wrong, what it could not see

### 4.1 Decoded well [M]

- **SENSEX 10:06 PALAT ▼.** It got a CE out at 194 before the 10:44 trough (122.7).
- **SENSEX 11:30 PALAT ▲, and 12:26 TREND ▲ at the 78,900 break.** After that the lean never flipped. The PALAT line was never touched.
- **NIFTY 10:08–11:41 RANGE, and 10:43–11:41 held 58 min in the dead box.** That is the 4 Nov range guard working.
- **NIFTY 14:14 WATCH**, before −51.
- **NIFTY 14:20–14:24 count W1 A6 / W0 A5.**
  - Pieces against: Sides, the answer, fut OI, speed, ALL 3, setup.
  - That matches A248's "fuel DOWN, fresh shorts +934 lots".
- **The engine underneath** read the morning drive by 09:40–09:44 on both indices: TOOT 09:42, fuelled 09:37 / 09:40.

### 4.2 Wrong, with the root cause read from the row fields

| Time | Call | Piece or rule that did it [M] | Root cause |
|---|---|---|---|
| 09:31 / 09:32 | lean ▼ at the day low, both indices | `legs` OPENING leg: ▲ 290 pts → PALAT at 78,616f (SENSEX) | a fixed opening reversal rule. 31 Oct P0 #2 (scale the leg to σ before 10:00) did not stop this flip |
| 09:40–09:59 | OPENING with a qualified leg | `action_words`: `m < OPEN_M` → OPENING, whatever the count | the gate ignores its own wrong-line ("before 10:00 ≥ 100 pts and a TOOT") |
| 10:00 | HOLD ▲ both, 6 min after the top | "at once (nothing held yet)" on the 10:00 candidate | an old leg handed over at the gate's end |
| 10:50–11:18 SENSEX | HOLD ▼ on **W0 A0** (28 rows) | `HOLD if W >= A` at 0 ≥ 0 | HOLD needs no voices (A251 R3, not fixed) |
| 13:08 NIFTY | WATCH ▲ at the break | `answer` against + `setup` against (12:30 SELL trigger) | a fade trigger against a writer-backed leg still votes AGAINST. NIFTY `setup` was against on **135 of 294 rows**, with on 10 [M] |
| 14:24 SENSEX | PALAT? ▲ at the low | the leg's PALAT? on the SENSEX **future**; count W0 A1 (`setup` only) | the leg and its lines are built on a thin future whose basis swung **+67 to +204** (10:00–15:00) [M]. With §1q (SENSEX = NIFTY flow + SENSEX OI) the leg would be read on spot |
| 14:44 both | HOLD ▲ with no new extreme | the latch lapsed (A251 R1) | fixed after close, f351830 |
| 15:11 | HOLD ▲ on W0 A0 / W0 A1, 0 DTE | no expiry mode (G9 open since 31 Oct) | the 0 DTE afternoon only mutes Sides / wf7 WITH (`UNWIND_AT` 14:00); nothing speaks theta |

### 4.3 Blind [M]

- **SENSEX pieces, 10:00–15:00, 289 rows:**

  | Piece | State on 289 rows |
  |---|---|
  | `wf7` | blind 289 |
  | `answer` | flat 289 (by design, A231) |
  | `fut_oi` | flat 289 |
  | `trapped` | blind 162 |
  | `sides` | flat 225 |

  - So 152 rows had N ≤ 1 and 64 rows were W0 A0.
  - The chain window was frozen at 77300–78900 (A247), so from ~12:30 every SENSEX strike above spot was missing.
- **BADA PRINT:** "could not check — no decoder rows" on all 680 rows. The Dext footprint had the 11:40 NIFTY 419-lot buyer (A252).
- **Voice:** 49 of 49 rows fell back with `no key`.
  - On all 47 change rows the first line is `health: n gaps…`.
  - The word itself is not in the spoken lines.
- **Gaps in the call log:**
  - 11:19–11:26, both indices: shown as "laptop asleep", but it was RAM (A252).
  - **15:12–15:30, both:** Jarvis did not answer (A246).
  - Book holes 14:12–14:13 and 15:03–15:24.
- **BANKNIFTY:** 0 call rows. More in §5.

---

## 5. BANKNIFTY (brief)

**Day [M]:**
- Low 56,729 at 09:33.
- High **57,839 at 13:48** (+1,110).
- Last 57,774.
- Same shape as the other two: drive 09:33–10:30 (+404), a dip to 56,987 at 10:45, then 10:45–13:48 +852.

| Module | What it said [M] |
|---|---|
| Jarvis | **nothing: 0 rows.** The `all3` piece notes "BANKNIFTY chain OI too small to read" on every row |
| THE READ | TREND ▲ from 10:00, 2 changes all day: right |
| DECODE §1o | TREND ▲ from 10:25: right; the only index it got right |
| Her zone | 15 SELL trigger rows in `trigger_log` (10:04–13:26) fading the trend, and 3 BUY (09:35–09:37). Two sources may be logging, so read the count as rows, not trades |

---

## 6. Scores (trader judgement [I], one day)

| Layer | 31 Oct | 5 Nov | One line |
|---|---|---|---|
| **Senses** | 8 | **5** | NIFTY ~7: nine pieces live, but BADA unread and the Dext 1-min footprint arrived late, so 223 rows took their 1-min bars from the book. SENSEX ~4: 3 dead pieces, N ≤ 1 on 152 of 289 rows, a frozen chain, the leg on a thin future |
| **Judgement** | 4 | **5** | the lean was right and quiet after 11:30 on both (0 flips). Right exits at 10:06 and right RANGE. Wrong: the gated opening, HOLD after the top, WATCH at the 13:00 break, PALAT? at the 14:24 low, HOLD on empty counts, no expiry |
| **Usefulness to her holding a CE** | — | **4** | its own lines would have held the trend from 11:41. The screen showed that as 23 changing words, so the conviction was invisible: HOLD at 0 voices looked the same as HOLD at 5. It was dark for the 09:32–09:55 drive and dark after 15:12 |
| **Quietness** | ~2 (52–79/day) | **6** | 22–23 changes, 0 lean flips after 11:30. Still two morning clusters (9 and 7 changes in ~40 min) and the 13:54–14:24 SENSEX H/W/H/W/PALAT? run |
| **Overall** | 5.5 | **5** | better behaved than 31 Oct, worse on the index she trades. The right word (the lean) is there, but it is buried under the state words |

---

## 7. Top 5 fixes, ranked by how much they would have changed 5 Nov for her (proposals; nothing built)

1. **Read SENSEX on its own terms (§1q in the count and the leg, not only the pushes).**
   - Build the SENSEX leg and its lines on **spot**, not the thin future (basis +67 to +204).
   - Give `wf7`, `answer` and `fut_oi` NIFTY's reads, as §1q already says.
   - Ship A247's window fix (built, loads at her restart) so SENSEX writers above 78,900 are seen.
   - Would have changed:
     - the 14:24 PALAT? on W0 A1;
     - the unreachable "new high past 79,652f" line;
     - TREND shown 14 of 83 min with 40 rows eligible;
     - the 28 W0 A0 HOLD ▼ rows.
2. **Let a qualified opening leg speak before 10:00.**
   - The wrong-line already defines it: ≥ 100 pts and a TOOT. Both indices qualified by 09:44.
   - No lean flip on the opening's first swing: the 09:31–09:35 ▼ came at the day low on both indices.
   - Would have changed: the dark 09:32–09:55 drive (+439 SENSEX, CE 122 → 280), her 4 blind trades, and HOLD ▲ 6 min after the top.
3. **One holder word: the lean and its stop.**
   - Headline: "HOLD ▲ · stop 79,214f · WITH n".
   - It changes only on PALAT, on the stop, or on the count turning against by ACT_LEAD.
   - WATCH and PALAT? become chips under it. They already carry the same holder instruction.
   - Put the vote count in the word, and give HOLD a floor (WITH > 0, A251 R3).
   - Would have changed: 13 of 19 exits taken under HOLD / TREND, and the 13:54–14:44 H/W/H/W/PALAT?/HOLD sequence on a CE that went 387 → 634.
4. **A fade trigger must not vote against a writer-backed leg.**
   - Her zone stays as signed.
   - Only Jarvis's `setup` piece goes flat when the leg is TREND and `sides` or `wf7` are WITH.
   - Would have changed: NIFTY 13:08 WATCH at the break (12:30 SELL), SENSEX 14:24 (14:09 / 14:16 SELL), and 135 NIFTY rows against vs 10 with.
   - **Hers to sign:** this touches how her setup is weighed.
5. **0 DTE and the afternoon plumbing.**
   - An expiry word after 14:30 on 0 DTE: "book: theta". The CE went 552 → 409 on −14 spot, 15:00–15:29.
   - Voice: speak the word first.
   - Never cap TREND / PALAT? / PALAT on Telegram.
   - BADA from the Dext footprint (A252).
   - The RAM silence 15:12–15:30 (A246).
   - Her 15:00 rule limited the cost today, so this ranks last.

---

## 8. Numbers to double-check

- **Change counts (23 / 22):** consecutive distinct `word` in the live log by `at`, first row excluded.
  - JARVIS.md (A251) counted 23 / 24 from a HEAD replay. Its basis differs from this log.
- **Flicker:** A → B → A where B lived ≤ 6 min (two 3-min closes), on the `t` minute. "≤ 5 min" gives SENSEX 1 and NIFTY 0.
- **Her P&L +1,813:** FIFO pairs over 38 Success fills, qty 20. The word at a fill is the last row whose `shown` ≤ the fill time.
- **Jarvis holder path +367 pts [I]:** chain LTP at 09:18 (her fill 202), 10:06, 11:41 and 15:00. It assumes fills at LTP, and WATCH / PALAT? = hold per `call()`'s buyer line.
- **Basis +67 to +204:** call-log `fut − spot`, 10:00–15:00. The 13:48 fut print was 79,652 on 640 qty (`fut1m_SENSEX`).
- **Spot legs:** a zigzag on 1-min chain spot (thresholds SENSEX 130, NIFTY 40, BANKNIFTY 110), split by hand at A248's chapters.
