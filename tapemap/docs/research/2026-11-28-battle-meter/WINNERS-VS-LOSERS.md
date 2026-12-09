# Winners against losers — every piece at the trigger close (28 Nov 2026, night)

Research only. `data/` read-only, no TapeMap module touched, nothing committed, live server not started.
Built by `wl_build.py` → `wl_rows.txt` (one row per signal, every field) and `wl_tables.txt` (every table in full).
Every number is **[M]** measured from the record unless it carries **[I]** (inferred / my cut). Prices are futures (**fut**).
Counts and summed points only. "up / down" = signals that ended above / at-or-below zero.

## 0. Read this first

- **Study set:** 19 days = every second unseen day with Dext delta (16) + the 3 seen days. The other 16 days are in
  `HOLDOUT-DAYS.txt` and were **not read**: no signal, no outcome. (Their candles were opened only when one of them was the
  previous session of a study day, for PDH / PDL / PDC and yesterday's volume profile.)
- **80 plan signals.** Not expiry: **61 signals on 12 days** (23 Oct had none), 19 up, 42 down, **+459.3 pts**.
  Expiry days (13, 19, 27 Oct; 3, 17, 23 Nov): **19 signals**, 4 up, 15 down, **−380.0 pts** — shown apart in §1c, used for nothing.
- **Outcome = the signal taken ALONE**, your stop at the extreme, held to 15:00 (`execute._alone`). Not your trade.
- **Three trades are the whole result.** The best three (21 Oct +383.8, 19 Nov +332.1, 11 Nov +220.3) sum to +936.2; the
  other 58 signals sum to −476.9. So every table also shows the group **without its best 3**. A group that is only
  positive because it holds those trades has shown nothing yet.
- **Nothing here is a result.** It is a description of 12 days. Every cut below is a guess for the 16 held-out days.
- No look-ahead: each reading uses minutes strictly before the trigger bar's close. Times below are the trigger **close**.

**Day type at the trigger — how I defined it (fixed before I looked at any outcome) [I]:**
from your words ("trend is once price stay above or below the first 15 mins bars"; range = VWAP crossed).

| Label | Rule, known at the trigger close |
|---|---|
| OPENING | the trigger closes by 09:30: the first-15-minute range is not formed yet |
| DISCOVERY | price is outside the first-15 range on the push side **and** (no 3-min close on the fader's side of VWAP since 09:30 **or** VWAP untouched 120 min, the plan's TREND) |
| ROTATION | everything else |

It is the day *so far*, not the day's final label. Its known hole: a slow one-way grind *inside* a wide first-15 range reads ROTATION (5 Oct, §5).

---

## 1. Read across like a trader

Columns: **type** day type at the trigger · **zones** `first` = the other 2σ zone not visited yet today, `both` = it has been ·
**walk** 3+ closes in a row beyond 2σ before the extreme (the research's band walk) · **depth** extreme in σ (deep ≥ 2.33) ·
**room** σ from the close to VWAP (under 0 = already past VWAP) · **push** minutes since price last closed on your side of VWAP ·
**FUEL** the push's hitters marked at the trigger close, points per lot (FUEL = losing, paid = in profit) ·
**level** touched between the extreme and the trigger close · **OI** pushers' OI Flow day share / their last 15 min as % of their best 15 today ·
**flow** Dext delta from the extreme to the trigger close, with or against the fade · **plan** fade number from that side, plan B's act.

### 1a. All 19 winners, not expiry

| day | signal | pts | best | type | zones | walk | depth | room | push | FUEL | level | OI | flow | plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 Oct | SELL 09:48 | +383.8 | 426 | rotation | first | – | 2.93 deep | +0.28 | 33 | FUEL −6 | F15H | 65 / 88 | with | #1 TAKEN |
| 19 Nov | BUY 09:36 | +332.1 | 387 | rotation | first | – | 1.86 | +0.29 | 16 | FUEL −9 | PDL F15L | n/a | with | #1 TAKEN |
| 11 Nov | SELL 09:51 | +220.3 | 225 | rotation | first | walk | 2.19 | +1.26 | 19 | FUEL −2 | – | n/a | with | #1 TAKEN |
| 09 Oct | BUY 09:30 | +185.0 | 219 | opening | first | – | 5.78 deep | −3.47 | 0 | could not check | LVN | 29 / n/a | n/a | #1 TAKEN |
| 28 Oct | BUY 10:27 | +178.7 | 274 | rotation | both | walk | 2.57 deep | +1.43 | 26 | paid +3 | – | 73 / 74 | with | #2 HOLD |
| 30 Sep | SELL 13:06 | +176.7 | 211 | rotation | both | – | 3.31 deep | +1.60 | 44 | paid +10 | – | 55 / 9 | with | #4 TAKEN |
| 26 Nov | BUY 09:51 | +141.0 | 204 | rotation | first | – | 1.90 | +0.21 | 18 | FUEL −35 | HVN F15L | n/a | with | #2 TAKEN |
| 13 Nov | SELL 10:57 | +107.3 | 168 | discovery | first | – | 2.16 | +1.34 | 85 | paid +26 | HVN | n/a | with | #2 TAKEN |
| 30 Oct | BUY 10:39 | +98.8 | 178 | rotation | both | – | 2.71 deep | +0.63 | 36 | FUEL −12 | F15L | 55 / 45 | with | #2 TAKEN |
| 07 Oct | SELL 12:12 | +94.6 | 148 | rotation | both | walk | 2.51 deep | +1.25 | 117 | could not check | PDC HVN | 54 / 32 | n/a | #4 DONE |
| 05 Oct | SELL 09:54 | +93.0 | 202 | discovery | first | – | 2.63 deep | +1.76 | 31 | paid +22 | – | 70 / 64 | with | #1 TAKEN |
| 05 Oct | BUY 12:30 | +43.0 | 109 | discovery | both | walk | 3.01 deep | +1.35 | 140 | paid +17 | PDC LVN | 59 / 1 | with | #5 HOLD |
| 28 Oct | SELL 13:06 | +40.3 | 86 | rotation | both | walk | 3.02 deep | +2.10 | 111 | paid +58 | – | 65 / 94 | against | #3 TAKEN |
| 26 Nov | SELL 11:06 | +36.7 | 185 | rotation | both | walk | 2.29 | +1.72 | 75 | paid +68 | – | n/a | against | #1 HOLD |
| 30 Oct | SELL 12:15 | +32.3 | 76 | rotation | both | walk | 2.69 deep | +1.32 | 81 | paid +22 | – | 71 / 40 | with | #3 HOLD |
| 19 Nov | SELL 14:42 | +25.8 | 33 | discovery | first | – | 1.98 | +1.66 | 306 | paid +142 | – | n/a | with | #2 HOLD |
| 30 Sep | BUY 14:48 | +9.3 | 27 | rotation | both | walk | 2.85 deep | +2.26 | 41 | paid +33 | – | 78 / 74 | with | #4 HOLD |
| 09 Oct | SELL 14:30 | +8.9 | 24 | discovery | first | – | 2.02 | +1.60 | 303 | could not check | – | 92 / 18 | n/a | #2 HOLD |
| 07 Oct | BUY 13:18 | +5.4 | 83 | rotation | both | – | 2.48 deep | +1.22 | 22 | could not check | PDL LVN | 64 / 93 | with | #5 DONE |

What the eye sees in the top nine [M counts, I reading]: **eight** were the first or second fade from that side, **seven**
had no band walk, **six** came on a short push (16–36 min), **five** had the push's hitters underwater at the trigger close.
From +43 down the winners look like the losers (long push, pushers well paid, walk).

### 1b. The 20 biggest losers, not expiry

| day | signal | pts | best | type | zones | walk | depth | room | push | FUEL | level | OI | flow | plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 28 Oct | BUY 09:45 | −69.6 | 50 | rotation | both | walk | 3.84 deep | −2.45 | 0 | could not check | F15L | 76 / 57 | with | #1 TAKEN |
| 30 Oct | BUY 09:36 | −68.4 | 32 | rotation | both | – | 3.62 deep | −3.30 | 0 | could not check | PDC LVN HVN | 47 / 100 | with | #1 TAKEN |
| 21 Oct | BUY 12:33 | −62.9 | 26 | discovery | both | walk | 2.63 deep | +1.89 | 164 | paid +147 | – | 72 / 61 | with | #2 HOLD |
| 05 Oct | BUY 10:33 | −62.0 | 3 | rotation | both | – | 3.02 deep | +0.59 | 23 | FUEL −22 | F15L | 49 / 93 | with | #1 HOLD |
| 13 Nov | SELL 10:21 | −58.4 | 1 | rotation | first | – | 2.54 deep | +0.69 | 49 | FUEL −9 | LVN F15H | n/a | against | #1 TAKEN |
| 07 Oct | BUY 10:18 | −58.1 | 76 | rotation | both | walk | 2.24 | −3.26 | 0 | could not check | LVN F15L | 65 / 70 | n/a | #4 IN TRADE |
| 07 Oct | BUY 10:12 | −56.5 | 104 | rotation | both | walk | 4.80 deep | −0.88 | 0 | could not check | PDL LVN F15L | 61 / 47 | n/a | #3 TAKEN |
| 06 Nov | SELL 10:00 | −55.9 | 18 | discovery | first | walk | 2.71 deep | +1.75 | 45 | paid +105 | PDH LVN | 68 / 100 | with | #1 TAKEN |
| 30 Oct | SELL 09:57 | −55.3 | 70 | rotation | first | walk | 3.36 deep | +0.27 | 29 | FUEL −17 | PDH PDC HVN F15H | 54 / 39 | with | #2 TAKEN |
| 21 Oct | BUY 12:57 | −53.3 | 5 | discovery | both | walk | 2.10 | +1.52 | 188 | paid +118 | – | 70 / 9 | with | #3 HOLD |
| 21 Oct | BUY 14:03 | −52.9 | 3 | discovery | both | – | 1.98 | +1.51 | 254 | paid +143 | – | 72 / 18 | against | #5 HOLD |
| 11 Nov | BUY 12:51 | −52.4 | 5 | rotation | both | – | 2.86 deep | +0.92 | 40 | FUEL −1 | – | n/a | against | #1 HOLD |
| 06 Nov | SELL 10:36 | −51.0 | 103 | discovery | first | walk | 2.32 | +1.64 | 81 | paid +115 | – | 68 / 42 | against | #2 TAKEN |
| 05 Oct | BUY 11:30 | −49.7 | 25 | rotation | both | walk | 2.73 deep | +1.23 | 80 | FUEL −0 | LVN F15L | 50 / 7 | with | #3 HOLD |
| 11 Nov | BUY 14:03 | −49.7 | 44 | rotation | both | walk | 2.68 deep | +1.66 | 112 | paid +34 | – | n/a | with | #5 HOLD |
| 07 Oct | SELL 10:36 | −49.0 | 26 | rotation | both | walk | 3.01 deep | +0.79 | 21 | could not check | F15H | 50 / 100 | n/a | #2 TAKEN |
| 09 Oct | SELL 10:18 | −48.5 | 6 | discovery | first | walk | 1.94 | +1.05 | 51 | could not check | – | 93 / 20 | with | #1 HOLD |
| 19 Nov | SELL 10:24 | −44.9 | 28 | rotation | first | – | 1.93 | +1.10 | 48 | paid +20 | – | n/a | against | #1 HOLD |
| 05 Oct | BUY 11:00 | −44.1 | 2 | rotation | both | walk | 2.76 deep | +1.34 | 50 | FUEL −0 | LVN F15L | 55 / 39 | with | #2 HOLD |
| 30 Oct | SELL 09:45 | −44.0 | 9 | rotation | first | walk | 3.62 deep | +0.34 | 17 | FUEL −16 | PDH PDC LVN HVN F15H | 56 / 100 | with | #1 TAKEN |

The other 22 losers (−43.7 to −14.0) are in `wl_tables.txt`. A loser never costs more than the stop (worst −69.6); a winner
ran to +383.8. That shape is why three trades decide every table.

### 1c. Expiry days, apart (19 signals; your rule: nothing here becomes a rule)

| day | signal | pts | best | type | zones | walk | depth | room | push | FUEL | level | OI | flow | plan |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 27 Oct E | BUY 14:21 | +115.3 | 128 | rotation | both | – | 2.56 deep | +1.57 | 73 | could not check | F15L | 61 / 37 | n/a | #3 TAKEN |
| 17 Nov E | SELL 12:06 | +100.4 | 152 | discovery | both | walk | 2.14 | +1.57 | 147 | paid +64 | – | n/a | with | #4 SKIP |
| 17 Nov E | BUY 09:42 | +46.6 | 176 | rotation | first | – | 2.52 deep | −1.08 | 0 | could not check | PDH LVN | n/a | with | #1 TAKEN |
| 03 Nov E | SELL 13:45 | +44.7 | 66 | discovery | first | – | 2.15 | +1.91 | 270 | paid +111 | – | 71 / 25 | with | #3 SKIP |
| 27 Oct E | SELL 12:54 | −3.1 | 150 | rotation | first | – | 2.83 deep | +1.01 | 30 | could not check | PDH LVN | 56 / 100 | n/a | #3 TAKEN |
| 17 Nov E | SELL 10:03 | −18.7 | 5 | rotation | both | – | 1.94 | +1.03 | 24 | paid +1 | F15H | n/a | with | #1 HOLD |
| 03 Nov E | SELL 09:42 | −18.9 | 19 | rotation | first | – | 1.83 | +1.21 | 27 | paid +44 | F15H | 66 / 36 | with | #1 TAKEN |
| 17 Nov E | SELL 11:39 | −18.9 | 5 | rotation | both | – | 2.43 deep | +1.73 | 120 | paid +48 | – | n/a | with | #3 TAKEN |
| 03 Nov E | SELL 10:45 | −27.5 | 28 | discovery | first | – | 2.08 | +1.23 | 90 | paid +52 | – | 67 / 38 | against | #2 TAKEN |
| 19 Oct E | BUY 13:42 | −30.0 | 6 | discovery | first | – | 2.08 | +1.47 | 145 | paid +47 | – | 69 / 16 | with | #3 SKIP |
| 19 Oct E | BUY 12:27 | −31.4 | 9 | rotation | first | – | 2.33 | +1.62 | 70 | paid +35 | – | 68 / 35 | against | #2 TAKEN |
| 13 Oct E | SELL 10:21 | −37.0 | 74 | discovery | first | – | 1.86 | +0.94 | 66 | could not check | – | 81 / <0 | with | #1 TAKEN |
| 17 Nov E | SELL 10:33 | −40.0 | 7 | rotation | both | – | 2.59 deep | +0.88 | 54 | paid +5 | – | n/a | with | #2 TAKEN |
| 27 Oct E | SELL 09:57 | −47.7 | 1 | rotation | first | – | 2.82 deep | +0.32 | 31 | FUEL −11 | PDC HVN F15H | 46 / 100 | against | #1 TAKEN |
| 27 Oct E | SELL 10:09 | −48.0 | 94 | discovery | first | – | 2.82 deep | +1.22 | 43 | paid +17 | PDH HVN LVN | 49 / 91 | with | #2 TAKEN |
| 27 Oct E | BUY 13:36 | −51.0 | 0 | rotation | both | – | 2.22 | +0.74 | 28 | could not check | – | 60 / 56 | n/a | #2 HOLD |
| 27 Oct E | BUY 09:30 | −76.8 | 90 | opening | first | – | 2.94 deep | −2.96 | 0 | could not check | HVN | 62 / n/a | with | #1 TAKEN |
| 19 Oct E | BUY 09:33 | −93.3 | 104 | rotation | first | – | 2.11 | +0.16 | 10 | FUEL −32 | F15L | 68 / 79 | with | #1 TAKEN |
| 23 Nov E | BUY 09:39 | −144.7 | 8 | rotation | first | walk | 1.98 | +0.44 | 24 | paid +50 | LVN F15L | n/a | with | #1 TAKEN |

On expiry the picture is the other way round: the **first-push fades lost** (13 signals, 2 up, 11 down, −467.1) and both
FUEL signals lost (−141.0). Every group there is too few. It is one more reason to keep expiry apart.

---

## 2. Piece by piece (not expiry, 61 signals)

Each line: signals · up / down · points · **points without the group's best 3**. Under 15 signals = too few.

### 2a. Pieces that showed some separation (guesses for the held-out days)

| Piece | Present | Absent | Note |
|---|---|---|---|
| **Plan B's own act** | TAKEN: 29 · 10 / 19 · +973.6 · +37.4 | not taken (HOLD / IN TRADE / SKIP / DONE): 32 · 9 / 23 · −514.3 · −830.6 | your plan already sorts this sample; a new piece has to add to it |
| **First push** (other 2σ zone not visited yet today) | 21 · 9 / 12 · **+977.5 · +41.3** | zone already visited: 40 · 10 / 30 · **−518.2 · −972.4** | the only cut where the good side stays above zero without its best 3 |
| **No band walk** (under 3 closes in a row beyond 2σ before the extreme; research K7) | 27 · 11 / 16 · **+907.4 · +6.5** | walk: 34 · 8 / 26 · **−448.1 · −941.7** | the one research rule that sorted both groups with ≥ 15 |
| **FUEL** (push hitters losing at the trigger close, sign) | 15 · 5 / 10 · +693.5 · −242.7 | paid: 30 · 10 / 20 · −6.8 · −469.5 | positive only through the best 3; see 2b: it is the same reading as "little room" |
| **FUEL by size** (thirds, pts per lot) | −35 to −0: 15 · 5 / 10 · +693.5 — +2 to +33: 15 · 7 / 8 · +401.4 | **+34 to +205 (pushers well paid): 15 · 3 / 12 · −408.2 · −511.0** | the sign at zero is a coin-flip (28 Oct 10:27 read "paid" by +2.6); it is *clearly paid* pushers that mark the losers |
| **FLOW against** (delta, extreme → trigger close; your measured rule) | against: 12 · 2 / 10 · −330.6 (too few) | with the fade: 39 · 14 / 25 · +766.5 · −169.7 | same direction as the two-year record |
| **XBAR absorbed** (your side over half the extreme bar) | 15 · 3 / 12 · −241.5 · −594.9 | no: 36 · 13 / 23 · +677.4 · −217.2 | same direction as the two-year record (−784 on 35) |
| **TREND** (VWAP untouched ≥ 120 min) | 10 · 3 / 7 · −224.6 (too few) | no: 51 · 16 / 35 · +683.9 · −252.3 | all 10 are DISCOVERY |
| **Previous-day LVN** in the bounce [I: profile from 1-min candles] | 15 · 3 / 12 · −313.4 · −546.8 | no LVN: 32 · 12 / 20 · +705.6 · −230.6 | your words: LVN is "where price can go". Could not check on 14 |
| **Yesterday closed the push's way** | 31 · 7 / 24 · −206.7 · −831.1 | against: 16 · 8 / 8 · +598.9 · −146.2 | could not check on 14 |
| **OI Flow: pushers' day share**, thirds (47 signals; OI ends 9 Nov) | 29–54 (**mixed**): 15 · **1 / 14** · −356.9 | 54–65: 16 · 7 / 9 · +502.2 — 68–93: 16 · 5 / 11 · −220.0 | mixed data loses, the middle pays, very one-sided loses. Your 22 Oct words: "in chop days the data is often mixed … keep getting our stoplosses triggered" |
| **Risk** (extreme → trigger close), thirds | 14–32 pts: 20 · 7 / 13 · +256.9 — 32–48: 20 · 8 / 12 · +746.7 | 49–75 pts: 21 · 4 / 17 · −544.3 | a far-away stop is a late trigger |

### 2b. Near-automatic: true on almost every signal, so they cannot sort

| Piece | Count [M] |
|---|---|
| Bands wider than 5 bars ago (research K8, raw) | 55 of the 57 readable |
| A walk beyond **1σ** before the extreme (K7 at 1σ) | 52 of 61 |
| The extreme is the day's high / low so far | 48 of 61 |
| VWAP crossed at least once today | 53 of 61 |
| Pushers were the net aggressors in the push (Dext) | 40 of the 45 readable (the 5 others: 6 Nov × 4 and 30 Sep 13:06) |
| The trigger bar's delta went the fade's way | 42 of the 51 readable |
| Pushers' writers still net writing in the last 15 min (OI Flow) | 42 of the 43 readable |
| **FUEL ≈ little room.** FUEL with room under 1σ | 11 of the 15 FUEL signals; "paid" with room ≥ 1σ: 29 of 30. Two names, one fact: the trigger closed back at the pushers' average price |
| On DISCOVERY: FUEL never present, a named level almost never | FUEL 0 of 13 readable; named level 2 of 15; room ≥ 1σ 15 of 15 |
| On ROTATION: TREND never present | 0 of 43 |

### 2c. Dead on this sample

| Piece | What it showed [M] |
|---|---|
| **Depth** (deep ≥ 2.33σ) | deep 42 · 12 / 30 · +75.1 · −672.4 — shallow 19 · 7 / 12 · +384.2 · −309.2. Four of the top eight winners were shallow (all November). The two-year record (580 deep +4,470; 817 shallow −4,747) outweighs 61 signals; nothing here overturns it |
| **Room to VWAP** | ≥ 1σ: 38 · 14 / 24 · +156.9 · −418.8 — under 1σ: 13 · 4 / 9 · +523.0 · −333.9 (too few). The two best trades had 0.28σ and 0.29σ of room. The two-year "little room loses" (534, −2,434) is not visible here — and it is the same group as FUEL (2b) |
| **Close already past VWAP** | 10 · 1 / 9 · −220.6 (too few); 8 of them ROTATION, 0 up |
| **Named level** (PDH PDL PDC, first-15 high / low) | touched: 23 · 7 / 16 · +276.7 · **−580.2** — none: 26 · 8 / 18 · +3.0 · −509.6. A level alone does not sort |
| **HVN**, **round 100** | HVN 7 (too few). Round 100: 19 · 7 / 12 · +368.0 · −379.5 vs 42 · 12 / 30 · +91.3 |
| **ONE-SIDED** (pushers' share ≥ 70, alone) | 11 · 4 / 7 · −133.2 (too few) — no: 36 · 9 / 27 · +58.5 |
| **OI push size** (last 15 as % of best 15), thirds | no order: 14 · 4 / 10 · −113.9 — 14 · 3 / 11 · −296.5 — 15 · 5 / 10 · +218.8 |
| **"Skip if VWAP was never crossed"** (research, NexusFi) | never crossed: 8 · 2 / 6 · +465.1 — the two it would throw away are the two best trades |
| **First-15 range** alone | inside 24 · 5 / 19 · +331.8 — out on the push side 33 · 13 / 20 · +72.4 |
| Tail, grade, bars from extreme to trigger | tail 14 · 4 / 10 · −55.6. Grade A 11 · +34.5, B 31 · +40.6, S 19 · +384.2. No order |
| Time of day (information only) | first third (to ~10:09): 20 · 6 / 14 · +753.8 — middle 20 · 5 / 15 · −110.0 — last 21 · 8 / 13 · −184.5 |

---

## 3. By day type

| | ROTATION | DISCOVERY | OPENING |
|---|---|---|---|
| Signals · up / down · pts · without best 3 | 43 · 13 / 30 · +515.5 · −420.7 | 15 · 5 / 10 · −179.7 · −423.0 | 3 · 1 / 2 · +123.5 (too few) |
| Sum of best runs | 3,703 | 790 | 271 |

**ROTATION (43).** This is where the meter's pieces live.
- Paid: first push 9 · 4 / 5 · +849.6 (too few) · FUEL 14 · 5 / 9 · +737.2 (too few) · flow with the fade 27 · 10 / 17 · +866.9 · no band walk 18 · 6 / 12 · +633.7.
- Lost: close already past VWAP 8 · 0 / 8 · −387.8 · LVN in the bounce 11 · 1 / 10 · −467.7 · other zone already visited 34 · 9 / 25 · −334.1 · yesterday closed the push's way 20 · 4 / 16 · −160.8.
- The fades run and come back. Of the 30 rotation losers, 4 first ran 2R or more (best runs 445 pts, booked −117.0) and 8 more ran 1R–2R (best runs 458). Held to 15:00 they are "losers"; to the other band they were trades. That is an exit matter, not an entry piece.

**DISCOVERY (15, all too few).** The meter is blind here: FUEL is never present (the pushers are always paid) and there is almost never a known level (new ground).
- What marked the losers: band walk 9 · 1 / 8 · −329.9 against no walk 6 · 4 / 2 · +150.2 · ONE-SIDED 7 · 1 / 6 · −283.9 · TREND 10 · 3 / 7 · −224.6 · pushers not the net aggressors (6 Nov) 4 · 0 / 4 · −182.1.
- What paid: the first or second fade before TREND set in (5 Oct 09:54 +93.0; 13 Nov 10:57 +107.3) and three small late ones (+43.0, +25.8, +8.9). No discovery fade made more than +107.3.
- 11 of the 15 extremes were shallow: on a discovery push the bands have widened, so the 2σ line is touched without depth.

**OPENING (3).** No push to measure (the close is already across VWAP), no first-15 range, bands still forming. One +185.0, two small stops. Could not check anything on the +185.0 (9 Oct: Dext starts 10:11).

---

## 4. Interactions (not expiry; almost every cell is too few — read as rows, not as rules)

**Day type × FUEL**

| | FUEL | paid | could not check |
|---|---|---|---|
| ROTATION | 14 · 5 / 9 · +737.2 | 17 · 6 / 11 · +133.3 | 12 · 2 / 10 · −355.0 (8 of them: close past VWAP) |
| DISCOVERY | 0 | 13 · 4 / 9 · −140.1 | 2 |
| OPENING | 1 · 0 / 1 · −43.7 | 0 | 2 |

**Day type × named level**

| | named level | none | PD levels not checkable |
|---|---|---|---|
| ROTATION | 21 · 6 / 15 · +289.6 · −567.3 | 11 · 3 / 8 · +18.3 | 11 · 4 / 7 · +207.6 |
| DISCOVERY | 2 · 1 / 1 · −12.9 | 12 · 4 / 8 · −138.8 | 1 |

**First push × the rest** (the cut that held up best)

| | first push (21) | other zone already visited (40) |
|---|---|---|
| FUEL | 8 · 4 / 4 · **+875.8** | 7 · 1 / 6 · −182.3 |
| paid | 9 · 3 / 6 · −25.9 | 21 · 7 / 14 · +19.1 |
| no band walk | 13 · 8 / 5 · **+1,080.2 · +179.3 without best 3** | 14 · 3 / 11 · −172.8 |
| band walk | 8 · 1 / 7 · −102.7 | 26 · 7 / 19 · −345.4 |
| flow with the fade | 15 · 7 / 8 · +955.7 · +19.5 | 24 · 7 / 17 · −189.2 |
| flow against | 3 · 0 / 3 · −154.3 | 9 · 2 / 7 · −176.3 |
| ROTATION | 9 · 4 / 5 · +849.6 | 34 · 9 / 25 · −334.1 |
| DISCOVERY | 9 · 4 / 5 · +4.4 | 6 · 1 / 5 · −184.1 |
| fade #1 / #2 / #3+ | 13 · +876.0 / 6 · +176.7 / 2 · −75.2 | 9 · −348.6 / 10 · −34.4 / 21 · −135.2 |
| plan B TAKEN | 15 · 7 / 8 · **+1,111.4 · +175.2** | 14 · 3 / 11 · −137.8 |

**Deep / shallow × ONE-SIDED** (OI exists to 9 Nov)

| | one-sided (≥ 70) | not | could not check |
|---|---|---|---|
| deep | 5 · 3 / 2 · +87.8 | 30 · 9 / 21 · +271.6 | 7 · 0 / 7 · −284.3 |
| shallow | 6 · 1 / 5 · −221.0 | 6 · 0 / 6 · −213.1 | 7 · 6 / 1 · +818.3 |

Where OI could be read, shallow went 1 up / 11 down; the shallow winners are all on November days with no rebuilt OI. So "shallow paid here" (2c) cannot be set against the OI read at all.

**Room × push size** (OI Flow, sign only: are the pushers still writing in the last 15?)

| | still writing | stopped | could not check |
|---|---|---|---|
| room ≥ 1σ | 29 · 10 / 19 · −58.5 | 0 | 9 · 4 / 5 · +215.4 |
| under 1σ | 7 · 2 / 5 · +229.4 | 0 | 6 · 2 / 4 · +293.6 |
| past VWAP | 6 · 0 / 6 · −330.5 | 1 | 3 |

Dead: the pushers' writers are still writing at almost every trigger (2b), so this table has one column.

**Plan B's TAKEN signals (29) — which pieces sort the trades you would actually be in**

| | present | absent |
|---|---|---|
| first push | 15 · 7 / 8 · +1,111.4 · +175.2 | 14 · 3 / 11 · −137.8 |
| no band walk | 15 · 8 / 7 · +1,224.7 · +323.8 | 14 · 2 / 12 · −251.1 |
| no LVN in the bounce | 20 · 9 / 11 · +1,155.1 · +218.9 | 9 · 1 / 8 · −181.5 |
| FUEL | 10 · 5 / 5 · +944.6 · +8.4 | paid 9 · 4 / 5 · +226.7 — could not check 10 · 1 / 9 · −197.7 |
| flow with the fade | 19 · 8 / 11 · +1,064.7 · +128.5 | against 3 · 1 / 2 · −69.1 |
| named level | 13 · 4 / 9 · +458.4 · −398.5 | 16 · 6 / 10 · +515.2 · −66.8 |

---

## 5. What is missing

I read the 3-minute tape around the ones the pieces get wrong. Plain words, [I] throughout; the numbers quoted are [M].

**Winners no piece explains**

| Trade | What a trader would have seen that no piece holds |
|---|---|
| 30 Sep SELL 13:06, +176.7 (paid, no level) | **Your big print.** At 12:51, at the high, one 3-min bar was a net 3,008 lots sold at market (3,190 traded) and futures OI jumped +192k, gone again by 13:00. Then the writers' answer died: the bulls' net writing over 15 min went +129.6 → +11.5 lakh by the trigger while price sat at the high. Nothing in the meter looks at one print, and the "push size" read 9% only because the answer had already stopped |
| 28 Oct BUY 10:27, +178.7 (paid +2.6, no level) | **A climax, then nothing.** 10:15: −1,160 delta, the biggest bar of the leg. Next three bars: 1,069 / 808 / 836 lots traded and the low moved 8 points. Futures OI rose about +155k from the turn at 09:57: fresh shorts. FUEL read "paid" by 2.6 points a lot — the sign cannot carry this |
| 13 Nov SELL 10:57, +107.3 (paid, HVN only) | **The second try at the same high.** The 10:21 SELL was stopped; price poked 25 points above that high at 10:45 on a volume pop (728 lots, delta only +66), could not hold it, and closed back under. A failed new high over the first extreme. The meter has no memory of the first attempt |
| 5 Oct SELL 09:54, +93.0 (paid, no level) | **The answer weakened while price made the high.** The bulls' net writing over 15 min: +261.9 lakh at 09:39 → +166.9 at the trigger, with the high about 25 points higher. Your own 21 Oct observation ("strength declined though the market is going up") |
| 9 Oct BUY 09:30, +185.0 | Could not check: opening bar, no Dext until 10:11 |

**Losers that had every piece** (FUEL + a named level + deep + flow with the fade)

| Trade | What a trader would have seen |
|---|---|
| 5 Oct BUY 10:33, −62.0 (and 11:00, 11:30) | **It was the top's own leg, not a trap.** The day's high was the 09:54 SELL above. The sellers from the top were well paid; FUEL only counts hitters since the last VWAP cross, where they sat flat. After the trigger: the next bar took back the whole trigger bar, delta stayed red every bar, and the bulls' share of the last 15 minutes of OI Flow stayed under 40 for the next 24 minutes. A slow grind inside the first-15 range, which my day type calls ROTATION. I tried the same FUEL measured from the top of the leg: it did not sort either (FUEL + leg losing 7 · 3 / 4; FUEL + leg paid 8 · 2 / 6) |
| 30 Oct SELL 09:45 and 09:57, −44.0, −55.3 | **Nobody had gone anywhere.** An 85-point box around yesterday's close, 300–800 lots a bar, σ of 7–15 points: one candle took the close from −3.5σ to +3.5σ. Five "levels" touched because price was sitting in yesterday's closing area. Your words: in the morning "a 5 min candle touch the whole 3 bands and any signal generated there is less reliable". The pieces have no measure of *how far the push travelled* |
| 13 Nov SELL 10:21, −58.4 | **A flag, not a rejection.** Price reached 2σ at 09:45–09:54, then sat between +1.2σ and +1.9σ for 20 minutes on 140–240 lots a bar with no delta beyond ±51. The trigger came 7 bars after the extreme with nobody selling. FUEL "−9 a lot" was measured on almost no volume |
| 6 Nov SELL 10:00, −55.9 (PDH + LVN, deep, first push) | **The answer was still growing.** Put-writing net over 15 min was at its best of the day at the trigger (+202 lakh, "100% of best"), and price had risen 200 points on net selling (delta −6,326): the sellers were the trapped side |

**So the missing pieces are [I]:**
1. **The answer's direction, not its size**: is the pushers' OI Flow growing or fading into the extreme (5 Oct 09:54, 30 Sep fading and won; 6 Nov growing and lost). The meter has size only, and size is automatic (2b).
2. **Effort without result at the extreme**: the climax bar and the bars after it (28 Oct), and the single big print (30 Sep). Your own checklist; no saved field for it here.
3. **Whose leg it is**: a push that began at the opposite zone after that side's fade already worked is the winners' leg (5 Oct). "Other zone already visited" is the crude version of this and it is the cut that held up best.
4. **How far the push travelled**: a zone touch inside a small morning box is not a push (30 Oct).
5. **The second attempt**: a fresh extreme just past the first failed fade (13 Nov, 26 Nov, 28 Oct, 30 Oct won on fade #2). As a plain count it does not sort: fade #2 is 16 · 6 / 10 · +142.3.
6. **What happens after entry**: on 28 Oct the low was defended over the next five bars and the OI share turned (3 → 62); on 5 Oct the first bar gave it all back. That is link 3 of the AGREEMENT, seen only after the trigger. No entry piece will hold it.
7. **The exit on rotation days**: 5 of the 42 losers ran 2R or more first (best runs 549 pts, booked −168.0).

---

## 6. Could not check

| What | Why |
|---|---|
| OI Flow on 14 of the 61 signals (11 Nov on) | the rebuilt minute OI ends 9 Nov |
| FUEL on 16 of 61 | 10: no push, the close is already past VWAP · 3: no Dext minute in the push (7 Oct before 13:07) · 3: Dext covers only part of the push (7 Oct, 9 Oct) |
| PDH / PDL / PDC and yesterday's LVN / HVN on 14 of 61 | 30 Sep: no candles for 29 Sep · 28 Oct: yesterday's candles are the expired October contract · (expiry days 13 and 19 Oct: previous session part-recorded) |
| LVN / HVN from the footprint | yesterday's profile is built from 1-min candles, volume spread evenly over each candle's range, through the tool's own rule (`prints.nodes`). [I], not the footprint profile on your screen |
| Option hitters (who paid premium and is losing) | no saved option order-flow history |
| Big prints, stacked imbalances, absorption bar by bar | not in the per-minute Dext cache this study reads |
| Research rules not run | K1 drive intact, K3 noise area, K4 / K5 yesterday's range shape, K9 one-timeframing, K11 opening relative volume, K16 IB width: each needs 14–20 days of history normalised by time of day; not built tonight |
| Whether anything here holds | the 16 held-out days |

**Two corrections to tonight's AGREEMENT §3 [M]:**
- **28 Oct's three LEVEL readings are not valid.** 27 Oct was the October contract's expiry; 28 Oct trades the November contract. PDL at 09:45 and PDH at 13:06 / 13:18 compared two different contracts. In this study 28 Oct's previous-day levels are "could not check".
- **`bm_paid_score.py` had no VWAP on the days from 30 Oct** (the saved tape has none), so on 6 Nov its "push" silently ran from the open, and it took 4 Nov, not 5 Nov, as the previous session. `wl_build.py` computes the VWAP and walks back to the real previous session. 6 Nov's reading does not change (all four: paid).

---

## 7. What to carry to the held-out 16 days (guesses, frozen as written here)

Not rules. Each was found after looking, on 12 days, and three trades decide the sums.

| # | Guess | Definition (all known at the trigger close) | Here |
|---|---|---|---|
| H1 | The first push pays, the return trip does not | the other 2σ zone has not been touched by a 3-min bar since 09:30 | 21 · +977.5 against 40 · −518.2 |
| H2 | A band walk marks the losers | 3 or more closes in a row beyond 2σ on the push side, in the 20 bars before the extreme bar | 34 · −448.1 against 27 · +907.4 |
| H3 | Pushers clearly paid mark the losers; the sign at zero does not sort | FUEL in points per lot, read as sorted thirds, not as a sign | top third 15 · −408.2 |
| H4 | Mixed OI loses | pushers' OI Flow day share, sorted thirds | lowest third 15 · 1 up / 14 down |
| H5 | An LVN in the bounce is a road, not a wall | yesterday's LVN inside the extreme-to-trigger range | 15 · −313.4 |
| — | Already yours, same direction here | FLOW against, XBAR absorbed, TREND | §2a |
| — | Do not carry | depth, room, a named level alone, ONE-SIDED alone, push size, "VWAP never crossed" | §2c |

If H1 and H2 both fail on the held-out days, the honest reading is that the entry cannot be scored from these pieces and
the meter is an after-entry read only, as the AGREEMENT's FAIL line already says.
