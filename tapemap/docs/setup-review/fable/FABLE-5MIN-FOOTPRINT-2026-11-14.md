# Her exhaustion and absorption, read her way on 5-minute bars (Sat 14 Nov 2026)

Her words: "if we are looking delta at that particular price might be wrong we need to look at the delta before and was there
sign of exhaustion and absorption . and second does it matter the time frame because i look at the oderflow on 5 min time
frame not 1 min is that any different or can give different results".

Script `docs/setup-review/fable/footprint5.py`, output `out/footprint5.txt`, the 5-min rows `out/footprint5_rows.json`; this
file is built by `footprint5_report.py`. Read-only on everything else. Futures points (f), fills at the level.
**[M]** measured, **[I]** my reading. Outcome = each signal **alone** (her stop, else held to 15:00). Under 15 = **too few**.

**The short answer.**
1. Her signs are there on nearly every zone signal, winners and losers alike. A zone trigger is itself "a push that stalled", so the push almost always shows exhaustion or absorption somewhere. That is why they do not separate.
2. Read on the extreme bar alone, one piece leans the right way at every bar size: **thin extreme rows** (the auction finished). One piece leans the **wrong** way on 5-min and 3-min bars: a new extreme on **lower delta** (divergence) went with losers, not winners.
3. **The timeframe matters, and she is right to ask.** Sums over a fixed window do not change with the bar size. Bar-against-bar reads do: the divergence read flips sign between 5-min and 1-min bars. 5-min and 3-min agree with each other; 1-min is noise.
4. 28 days, 118 signals. Everything here is a candidate for the forward log. Nothing changes DEEP or the plan.

---

## 1. What the Dext levels carry

Each 1-min Dext candle has `high`, `low`, `delta`, total / buy / sell volume, and a list of price levels. Each level carries
**price, buy_volume, sell_volume, neutral_volume, total_volume, delta** (aggressor volume in contracts). There is no resting
bid/ask size, but aggressive buy and sell volume per price is exactly what a footprint imbalance is built from.
**So her diagonal imbalance can be built** (buying at a row against selling one row below). Lots = contracts / 65 [I].
Bars are built from 09:15 on 2-point rows, at 5, 3 and 1 minute. 28 Dext days (30 Sep – 13 Nov 2026; 27 Oct missing), 118 signals,
all with a readable extreme bar. The bar's close comes from the exchange candle.

## 2. The definitions (written for a SELL at a high; a BUY at a low is the mirror)

X = the bar that holds the extreme. Every number is listed.

| Read | Definition | Numbers |
|---|---|---|
| **DIV** (exhaustion a) | The bar makes a new high against the 10 bars before it, and its delta **or** the session CVD at its close is lower than at the bar that made the previous high | lookback 10 (the top of her 5–10) |
| **THIN** (exhaustion b) | The top 2 rows of the bar traded under half of what an average row of that bar traded | 2 rows, one half |
| **EXHAUSTION** | DIV or THIN | |
| **STACK** | 3 rows in a row, in the upper half of the bar, each with buying ≥ 3× the selling one row below | her 300%, her 3 |
| **HEAVY** | The top 3 rows have positive delta and hold a quarter or more of the bar's volume | 3 rows, one quarter |
| **ABSORPTION** | (STACK or HEAVY) and the bar closes 2 rows (4 pts) or more off its high | 2 rows |
| ABSORPTION, her second wording | (STACK or HEAVY) and the next bar fails to make a new high | none |

Three moments: **BEFORE** = the 3 bars before X (the push) · **AT** = X · **AFTER** = later bars closing within 15 min of the trigger close that trade within 6 pts of the extreme.
A sign is **visible** at its bar's close. "By the trigger" = visible at or before the 3-min trigger close, so usable as an entry filter. No look-ahead.
Clock note: times below are the moment a bar ends (the 10:54 trigger bar ends 10:57:00; she calls that the 10:56 close).

Not built: value area 70%. It is a session-profile read, not an exhaustion or absorption read at the extreme.

## 3. Do signals with her signs win differently?

### 3a. Anywhere in the push or at X, visible by the trigger: no, because nearly all have them

| 5-min bars, by the trigger close [M] | With the sign | Without |
|---|---|---|
| EXHAUSTION (any of the 4 bars) | 115 · won 33 · lost 82 · +327 | 3 (too few) |
| ABSORPTION (any of the 4 bars) | 97 · won 26 · lost 71 · −98 | 21 · won 8 · lost 13 · +392 |
| Either | 117 · won 34 · lost 83 · +387 | 1 (too few) |
| Both | 95 · won 25 · lost 70 · −158 | 23 · won 9 · lost 14 · +452 |

On the 5-min chart the extreme bar had closed by the trigger close on 115 of 118 signals (a median 2 minutes before it).
So timing is not what blocks her read. The read is simply present almost every time.

How often each group shows it, 5-min [M] (count with the sign / signals in the group; SMALL 12 and FLAT 4 are too few):

| Sign | BIG (22) | QUICK stop (30) | SLOW stop (50) |
|---|---|---|---|
| EXHAUSTION in the push (3 bars before X) | 21 | 27 | 46 |
| EXHAUSTION at X | 13 | 17 | 32 |
| EXHAUSTION by the trigger | 21 | 30 | 48 |
| ABSORPTION in the push | 11 | 20 | 32 |
| ABSORPTION at X | 12 | 13 | 23 |
| ABSORPTION by the trigger | 17 | 25 | 42 |
| DIV at X | 8 | 16 | 26 |
| THIN at X | 7 | 5 | 12 |
| STACK at X | 7 | 7 | 14 |
| HEAVY at X | 7 | 11 | 13 |
| Either sign first seen AFTER the trigger | 1 | 3 | 2 |

Every quick stop (30 of 30) showed exhaustion by the trigger. So did 21 of the 22 big winners.

### 3b. On the extreme bar alone (the bar had closed by the trigger): two pieces lean, in opposite directions

| Read at X, 5-min [M] | With | Without |
|---|---|---|
| EXHAUSTION at X | 72 · won 21 · lost 51 · +428 | 43 · won 11 · lost 32 · −303 |
| — DIV at X | 58 · won 15 · lost 43 · +15 | 57 · won 17 · lost 40 · +110 |
| — — **lower delta than at the previous high** | 53 · won 13 · lost 40 · **−146** | 62 · won 19 · lost 43 · **+271** |
| — — lower session CVD | 20 · won 5 · lost 15 · −3 | 95 · won 27 · lost 68 · +128 |
| — **THIN at X** | 30 · won 11 · lost 19 · **+693** | 85 · won 21 · lost 64 · **−568** |
| ABSORPTION at X (closed off the extreme) | 55 · won 16 · lost 39 · +194 | 60 · won 16 · lost 44 · −69 |
| — STACK at X | 35 · won 11 · lost 24 · +73 | 80 · won 21 · lost 59 · +52 |
| — HEAVY at X | 31 · won 7 · lost 24 · +47 | 84 · won 25 · lost 59 · +79 |
| ABSORPTION at X, next bar failed | 23 · won 8 · lost 15 · −90 | 92 · won 24 · lost 68 · +215 |
| EXHAUSTION and ABSORPTION both at X | 30 · won 9 · lost 21 · +339 | 85 · won 23 · lost 62 · −214 |
| Neither at X | 18 · won 4 · lost 14 · −159 | 97 · won 28 · lost 69 · +284 |
| DIV somewhere in the push | 56 · won 15 · lost 41 · −526 | 62 · won 19 · lost 43 · +820 |

- **THIN** is the piece that works: the extreme rows of the extreme bar are thin (nobody left to trade at the top). 30 signals, won 11, +693; without it 85 signals, −568. On deep signals: 21 · won 9 · +683 against 47 · won 11 · −552. Shallow: 9, too few.
- **Divergence leans the wrong way.** A new extreme on **lower** delta went with losers (−146; in the push −526). A new extreme on **higher** delta went with winners (+271; +820). This is the same thing the earlier work found twice by another road: when the pushers are still paying up at the extreme and it fails, they are trapped, and their exit is her leg. A push that is already fading has nobody to trap [I].
- **Absorption at X** leans the right way overall (+194 against −69) but flips with depth: deep signals −253 against +384, shallow +447 against −453. I do not trust it.
- **Stacked imbalances** show nothing (35 · +73 against 80 · +52).

### 3c. Her extension's own marks (v2, 21 Oct on, 51 signals)

| Her mark, on her side, near the extreme, visible by the trigger [M] | With | Without |
|---|---|---|
| Exhaustion mark | 12 · won 3 · lost 9 · −66 (too few) | 39 · won 12 · lost 27 · +426 |
| Absorption mark | 11 · won 2 · lost 9 · −335 (too few) | 40 · won 13 · lost 27 · +695 |
| Either | 20 · won 5 · lost 15 · −239 | 31 · won 10 · lost 21 · +599 |

They lean the wrong way, as they did on the recorded-days run. 20 signals.

### 3d. As a hold confirmation (first seen in the 15 min after the trigger): too few to tell

Exhaustion first seen after the trigger: 1 signal. Absorption first seen after: 3. Her mark first seen after: 2.
The signs come before the trigger or not at all, so there is nothing here to confirm a hold with. The hold confirmation stays what
it was: price back inside 1σ, VWAP flat, delta staying hers, her writers adding.

### 3e. Whole path, 28 Dext days (her hold + trail 150, GAP off) [M]

| Line | 5-min bars | 3-min bars | 1-min bars |
|---|---|---|---|
| BASE | 77 trades · +627 · drawdown 466 | same | same |
| DEEP | 52 trades · +336 · drawdown 322 | same | same |
| BASE, needs THIN at X | 25 · +518 · dd 225 | 24 · +481 · dd 165 | 14 · +629 · dd 108 (too few) |
| DEEP, needs THIN at X | 18 · +576 · dd 144 | 17 · +550 · dd 127 | 10 · +534 (too few) |
| BASE, needs EXHAUSTION at X | 52 · +252 · dd 471 | 60 · +632 · dd 537 | 54 · +872 · dd 273 |
| BASE, needs ABSORPTION at X | 42 · +452 · dd 251 | 49 · +785 · dd 264 | 58 · +253 · dd 410 |
| DEEP, needs ABSORPTION at X | 27 · −67 · dd 354 | 30 · +174 · dd 243 | 37 · +207 · dd 318 |
| BASE, **skipped** on lower delta at X | 47 · +699 · dd 292 | 43 · +428 · dd 235 | 41 · +102 · dd 424 |
| DEEP, **skipped** on lower delta at X | 34 · +723 · dd 238 | 32 · +685 · dd 189 | 30 · +57 · dd 277 |

- Requiring THIN keeps about the same points on a third of the trades and halves the drawdown, at 5 and 3 minutes alike. 18 to 25 trades: a candidate.
- Requiring her exhaustion or her absorption as a whole does not help on 5-min bars.
- Skipping the divergence signals (the opposite of her read) lifts the DEEP line from +336 to +723 on 5-min bars and +685 on 3-min. On 1-min bars it does nothing.

## 4. The timeframe question

**What does not change with the bar size:** any sum over a fixed stretch of clock time. FLOW (delta from the bar after the extreme
to the trigger close), CVD since the trigger, volume in a 15-minute window: 1-min, 3-min and 5-min bars give the same number,
because they add up the same minutes.

**What does change:** any read that compares one bar with another, or looks inside one bar. A 5-min bar holds five 1-min bars.
"The bar that made the high" is a different bar, with a different delta, a different top row, a different close, at each size.

| Read on the extreme bar, with / without [M] | 5-min | 3-min | 1-min | Same direction? |
|---|---|---|---|---|
| Lower delta than at the previous high | −146 / +271 | −311 / +605 | **+368 / −74** | **flips at 1 min** |
| Lower session CVD | −3 / +128 | −361 / +655 | +631 / −337 | flips at 1 min |
| DIV somewhere in the push | −526 / +820 | −452 / +746 | −24 / +318 | weaker at 1 min |
| THIN at X | +693 / −568 (30 with) | +425 / −131 (29) | +591 / −297 (18) | yes, all three |
| ABSORPTION at X | +194 / −69 | +611 / −317 | +374 / −80 | yes, all three |
| ABSORPTION at X, next bar failed | −90 / +215 | +458 / −164 | +598 / −304 | flips at 5 min |
| ABSORPTION in the push | −540 / +834 | +477 / −183 | +368 / −74 | flips between 5 and 3 |
| STACK at X | +73 / +52 | +152 / +142 | +29 / +265 | nothing at any size |
| HEAVY at X fires on | 31 of 115 | 53 of 118 | 87 of 118 | on 1 min it fires almost always |

- **Her 5-min choice is sound.** 5-min and 3-min tell the same story on divergence and on thin rows. 1-min tells a different one on divergence, and its "heavy at the top" fires on 87 of 118 bars because a 1-min bar has only a few rows.
- **Which separates best:** none of the three is clearly best. THIN is the only read with the same sign and a similar size at all three. On 5-min it has the largest gap (+693 against −568).
- **Why 1-min flips [I]:** on a 1-min bar "lower delta than the previous high" compares one minute with one minute, which is mostly noise. On a 5-min bar it compares one whole push with the previous whole push.
- **The cost of 5-min:** the bar closes on a 5-minute clock and her trigger on a 3-minute one. On these days it mattered on 3 of 118 signals.

## 5. The three SELLs

| Signal | Trigger bar ends | 5-min extreme bar ends | At X (5-min) | In the push (5-min) | Exhaustion first visible | Absorption first visible | Her extension's marks |
|---|---|---|---|---|---|---|---|
| 11 Nov 09:48 | 09:51 | 09:50 | DIV (delta and CVD) · HEAVY · ABSORPTION · next bar failed | DIV · THIN | 09:35 | 09:50 | none |
| 12 Nov 10:06 | 10:09 | 10:05 | DIV (delta) only | DIV · THIN | 09:50 | never on 5-min (09:57 on 3-min) | none |
| 13 Nov 10:54 | 10:57 | 10:55 | HEAVY · ABSORPTION · next bar failed | DIV · ABSORPTION | 10:40 | 10:50 | exhaustion 10:41, no absorption |

- **Yes, her signs showed on all three, and before the trigger.** 11 Nov and 13 Nov had both exhaustion and absorption by the trigger close on the 5-min chart; 12 Nov had exhaustion only.
- **13 Nov:** she saw absorption on the 5-min bar ending 11:00. By my definition it was already on the bar ending 10:55 (heavy buying in the top 3 rows, closed off the high), with an earlier one on the bar ending 10:50. So it was visible before the 10:57 trigger close, not only after.
- **But the same signs are on the losers.** "Exhaustion or absorption by the trigger" is true for 46 of the 47 shallow signals: won 12, lost 34, +87. It keeps the three and lets every loser back in.
- None of the three had THIN at X. Two of the three had lower delta at X, the piece that leans the wrong way. So neither candidate from §3 would have kept them.

## 6. Does it change DEEP, the hold confirmation or the plan?

- **DEEP: no change.** Her signs do not rescue the shallow signals (46 of 47 have them). On deep signals THIN adds something (21 · +683 against 47 · −552), which is a reason to log it, not to change the rule on 28 days.
- **The hold confirmation: no change.** Her signs almost never appear first after the trigger (1 and 3 signals).
- **The plan: no rule changes. Two reads go on the forward log, both on 5-min bars, 2-point rows:**
  1. **THIN at the extreme bar.** Pass bar: 30 signals with it and 30 without; it becomes a proposal only if "with" is net positive alone and "without" is net negative.
  2. **Delta at the extreme against the previous high** (higher or lower), logged beside yesterday's "ext-bar delta". The record says a push still paying up is the better fade. That is the opposite of the textbook divergence read, so it needs the forward log before anyone leans on it either way.
- **What I would tell her as a trader:** her exhaustion and absorption are real things on the chart, and the tool finds them. They are the description of every zone trigger, so they cannot be the filter. What her eye may be adding is the kind (a thin, finished top) and not the presence. Logging her take / skip with the reason word is still the only way to measure that.
- **Rating: unchanged** (overall 6; location 8, filter 3, management 6, automation 7, evidence 5).

## 7. Limits

- 28 days, 118 signals, one market phase. Every group here is small; several are under 15 and marked.
- The definitions are mine. Her eye may weigh a row or a bar differently; a different cut (rows counted, the quarter, the half) would move the counts.
- My absorption does not need a second bar; her 13 Nov read did. The "next bar failed" version is in the tables.
- Dext sends no arrival time, so "visible" is the bar's clock close, not the moment Dext showed it.
- Each signal is taken alone, in futures points. Lots are contracts / 65 [I].

## 8. Every signal on the Dext days, 5-minute bars (118 rows)

Letters: Y = the sign is there, · = it is not, ? = no read. **Push** = the 3 bars before the extreme bar, in the order DIV, THIN, ABSORPTION. **At X** = the extreme bar, in the order DIV, THIN, STACK, HEAVY, ABSORPTION. Times are when a bar ends. "By trigger" = visible at or before the trigger close; "after" = first visible in the 15 minutes after it. Her marks = her extension's v2 exhaustion / absorption mark on her side near the extreme (21 Oct on). Alone = her stop, else 15:00. All [M].

| Day | Trigger | Side | Group | Depth | Alone | Push (D T A) | At X (D T S H A) | X bar ends | Trigger bar ends | Exhaustion first visible | Absorption first visible | By trigger: exh / abs | After: exh / abs | Her marks: exh / abs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 09-30 | 09:30 | SELL | SLOW | DEEP 2.69 | -25 | ·Y· | ····· | 09:30 | 09:33 | 09:20 | — | Y / · | · / · | ? / ? |
| 09-30 | 09:48 | SELL | QUICK | shal 2.02 | -32 | ·YY | ····· | 09:50 | 09:51 | 09:45 | 09:35 | Y / Y | · / · | ? / ? |
| 09-30 | 09:54 | BUY | SLOW | DEEP 2.77 | -38 | ·Y· | ····· | 09:55 | 09:57 | 09:50 | — | Y / · | · / · | ? / ? |
| 09-30 | 10:27 | SELL | SLOW | DEEP 3.34 | -17 | Y·Y | Y··YY | 10:25 | 10:30 | 10:15 | 10:10 | Y / Y | · / · | ? / ? |
| 09-30 | 10:48 | BUY | QUICK | shal 2.13 | -14 | ·YY | Y··YY | 10:50 | 10:51 | 10:35 | 10:40 | Y / Y | · / · | ? / ? |
| 09-30 | 11:27 | BUY | SLOW | DEEP 2.94 | -43 | ·Y· | Y···· | 11:20 | 11:30 | 11:10 | — | Y / · | · / · | ? / ? |
| 09-30 | 13:03 | SELL | BIG | DEEP 3.31 | +177 | ·Y· | ····· | 12:50 | 13:06 | 12:45 | — | Y / · | · / · | ? / ? |
| 09-30 | 14:45 | BUY | SMALL | DEEP 2.85 | +9 | YYY | Y···· | 14:45 | 14:48 | 14:30 | 14:40 | Y / Y | · / · | ? / ? |
| 10-01 | 09:27 | BUY | SLOW | DEEP 3.11 | -38 | ··Y | ··Y·Y | 09:25 | 09:30 | — | 09:20 | · / Y | · / · | ? / ? |
| 10-01 | 10:12 | SELL | BIG | DEEP 3.57 | +173 | ·Y· | Y·Y·Y | 10:05 | 10:15 | 09:50 | 10:05 | Y / Y | · / · | ? / ? |
| 10-01 | 10:39 | SELL | BIG | DEEP 2.62 | +186 | ·YY | ·Y··· | 10:40 | 10:42 | 10:25 | 10:25 | Y / Y | · / · | ? / ? |
| 10-01 | 13:00 | BUY | SLOW | DEEP 2.36 | -80 | ·Y· | YY··· | 13:00 | 13:03 | 12:45 | — | Y / · | · / · | ? / ? |
| 10-05 | 09:51 | SELL | BIG | DEEP 2.63 | +93 | YY· | Y··YY | 09:55 | 09:54 | 09:40 | 09:55 | Y / · | · / Y | ? / ? |
| 10-05 | 10:30 | BUY | SLOW | DEEP 3.02 | -62 | ·YY | ·Y··· | 10:30 | 10:33 | 10:15 | 10:20 | Y / Y | · / · | ? / ? |
| 10-05 | 10:57 | BUY | SLOW | DEEP 2.76 | -44 | YYY | Y···· | 11:00 | 11:00 | 10:45 | 10:50 | Y / Y | · / · | ? / ? |
| 10-05 | 11:27 | BUY | SLOW | DEEP 2.73 | -50 | ··Y | YY··· | 11:25 | 11:30 | 11:25 | 11:10 | Y / Y | · / · | ? / ? |
| 10-05 | 11:54 | BUY | QUICK | DEEP 2.68 | -28 | ··· | Y···· | 11:55 | 11:57 | 11:55 | 12:05 | Y / · | · / Y | ? / ? |
| 10-05 | 12:27 | BUY | SMALL | DEEP 3.01 | +43 | Y·Y | Y·Y·Y | 12:10 | 12:30 | 11:55 | 12:05 | Y / Y | · / · | ? / ? |
| 10-06 | 09:42 | SELL | QUICK | shal 2.33 | -24 | Y·Y | ····· | 09:45 | 09:45 | 09:40 | 09:30 | Y / Y | · / · | ? / ? |
| 10-06 | 10:03 | SELL | SLOW | shal 1.94 | -31 | YY· | YYY·Y | 10:05 | 10:06 | 09:50 | 10:05 | Y / Y | · / · | ? / ? |
| 10-06 | 12:54 | SELL | SMALL | shal 2.04 | +38 | Y·· | Y··YY | 12:50 | 12:57 | 12:45 | 12:50 | Y / Y | · / · | ? / ? |
| 10-07 | 09:27 | BUY | QUICK | DEEP 3.25 | -18 | ·YY | ···YY | 09:30 | 09:30 | 09:20 | 09:25 | Y / Y | · / · | ? / ? |
| 10-07 | 09:33 | SELL | SLOW | DEEP 4.28 | -25 | ·Y· | ···YY | 09:35 | 09:36 | 09:20 | 09:35 | Y / Y | · / · | ? / ? |
| 10-07 | 09:42 | BUY | SLOW | DEEP 3.98 | -40 | YYY | Y··YY | 09:45 | 09:45 | 09:35 | 09:30 | Y / Y | · / · | ? / ? |
| 10-07 | 10:09 | BUY | SLOW | DEEP 4.8 | -56 | ·YY | ··Y·Y | 10:05 | 10:12 | 09:55 | 09:50 | Y / Y | · / · | ? / ? |
| 10-07 | 10:15 | BUY | SLOW | shal 2.24 | -58 | ·YY | ···YY | 10:15 | 10:18 | 10:00 | 10:05 | Y / Y | · / · | ? / ? |
| 10-07 | 10:33 | SELL | SLOW | DEEP 3.01 | -49 | Y·· | ··YY· | 10:30 | 10:36 | 10:20 | 10:35 | Y / Y | · / · | ? / ? |
| 10-07 | 11:09 | SELL | SLOW | DEEP 2.66 | -18 | YY· | Y·YYY | 11:10 | 11:12 | 11:00 | 11:10 | Y / Y | · / · | ? / ? |
| 10-07 | 12:09 | SELL | BIG | DEEP 2.51 | +95 | ·YY | Y·Y·Y | 12:05 | 12:12 | 11:55 | 11:50 | Y / Y | · / · | ? / ? |
| 10-07 | 13:15 | BUY | SMALL | DEEP 2.48 | +5 | Y·Y | YY··· | 13:15 | 13:18 | 13:05 | 13:10 | Y / Y | · / · | ? / ? |
| 10-08 | 09:30 | BUY | QUICK | DEEP 3.23 | -38 | ·Y· | ·Y··· | 09:30 | 09:33 | 09:20 | 09:45 | Y / · | · / Y | ? / ? |
| 10-08 | 09:48 | BUY | SLOW | DEEP 2.88 | -34 | ·YY | Y·Y·Y | 09:50 | 09:51 | 09:40 | 09:45 | Y / Y | · / · | ? / ? |
| 10-08 | 10:45 | BUY | SLOW | DEEP 2.35 | -40 | YY· | Y··YY | 10:45 | 10:48 | 10:30 | 10:45 | Y / Y | · / · | ? / ? |
| 10-08 | 11:30 | BUY | SLOW | DEEP 2.64 | -38 | YYY | ··Y·Y | 11:30 | 11:33 | 11:15 | 11:25 | Y / Y | · / · | ? / ? |
| 10-08 | 12:27 | BUY | QUICK | shal 2.08 | -27 | YYY | Y·YYY | 12:30 | 12:30 | 12:20 | 12:20 | Y / Y | · / · | ? / ? |
| 10-08 | 12:42 | BUY | QUICK | shal 2.04 | -23 | Y·Y | ··Y·· | 12:40 | 12:45 | 12:30 | 12:30 | Y / Y | · / · | ? / ? |
| 10-09 | 09:27 | BUY | BIG | DEEP 5.78 | +185 | ·Y· | ·Y··· | 09:30 | 09:30 | 09:20 | — | Y / · | · / · | ? / ? |
| 10-09 | 10:15 | SELL | QUICK | shal 1.94 | -48 | YY· | Y·Y·Y | 10:15 | 10:18 | 10:00 | 10:15 | Y / Y | · / · | ? / ? |
| 10-09 | 14:27 | SELL | SMALL | shal 2.02 | +9 | YYY | ··Y·Y | 14:20 | 14:30 | 14:05 | 14:10 | Y / Y | · / · | ? / ? |
| 10-12 | 09:27 | BUY | QUICK | DEEP 2.45 | -64 | ·YY | ····· | 09:25 | 09:30 | 09:20 | 09:20 | Y / Y | · / · | ? / ? |
| 10-12 | 10:33 | BUY | QUICK | shal 1.7 | -16 | YYY | ···Y· | 10:35 | 10:36 | 10:25 | 10:20 | Y / Y | · / · | ? / ? |
| 10-12 | 11:21 | BUY | SLOW | shal 2.01 | -26 | YYY | Y·Y·Y | 11:20 | 11:24 | 11:05 | 11:10 | Y / Y | · / · | ? / ? |
| 10-13 | 10:18 | SELL | SLOW | shal 1.86 | -37 | ·YY | Y··YY | 10:00 | 10:21 | 09:55 | 09:50 | Y / Y | · / · | ? / ? |
| 10-14 | 09:27 | SELL | SLOW | DEEP 2.45 | -47 | ·YY | ·Y··· | 09:25 | 09:30 | 09:20 | 09:20 | Y / Y | · / · | ? / ? |
| 10-14 | 09:33 | BUY | SLOW | DEEP 2.62 | -59 | ·YY | ·YY·Y | 09:35 | 09:36 | 09:20 | 09:20 | Y / Y | · / · | ? / ? |
| 10-14 | 09:51 | SELL | BIG | DEEP 3.56 | +120 | ·YY | ···YY | 09:50 | 09:54 | 09:35 | 09:40 | Y / Y | · / · | ? / ? |
| 10-14 | 10:27 | BUY | SLOW | DEEP 2.52 | -40 | ·Y· | ···YY | 10:15 | 10:30 | 10:00 | 10:15 | Y / Y | · / · | ? / ? |
| 10-14 | 10:45 | SELL | QUICK | DEEP 2.46 | -33 | ·Y· | ··YYY | 10:45 | 10:48 | 10:30 | 10:45 | Y / Y | · / · | ? / ? |
| 10-14 | 11:36 | BUY | SLOW | DEEP 3.08 | -35 | YYY | Y··YY | 11:40 | 11:39 | 11:25 | 11:35 | Y / Y | · / · | ? / ? |
| 10-14 | 13:24 | BUY | SMALL | DEEP 2.82 | +12 | YYY | Y···· | 13:15 | 13:27 | 13:00 | 13:00 | Y / Y | · / · | ? / ? |
| 10-14 | 13:36 | BUY | FLAT | shal 2.2 | -3 | YY· | ··Y·Y | 13:35 | 13:39 | 13:20 | 13:35 | Y / Y | · / · | ? / ? |
| 10-15 | 09:42 | SELL | QUICK | DEEP 2.67 | -36 | ·Y· | YY··· | 09:40 | 09:45 | 09:30 | 09:50 | Y / · | · / Y | ? / ? |
| 10-15 | 10:51 | SELL | SLOW | shal 1.7 | -24 | YYY | ····· | 10:50 | 10:54 | 10:35 | 10:35 | Y / Y | · / · | ? / ? |
| 10-16 | 09:39 | BUY | BIG | shal 2.23 | +140 | ·Y· | ··Y·Y | 09:40 | 09:42 | 09:35 | 09:40 | Y / Y | · / · | ? / ? |
| 10-16 | 10:36 | SELL | SMALL | shal 2.01 | +20 | ·Y· | ····· | 10:20 | 10:39 | 10:05 | 10:40 | Y / · | · / Y | ? / ? |
| 10-19 | 09:30 | BUY | SLOW | shal 2.11 | -93 | ··· | ····· | 09:30 | 09:33 | 09:35 | 09:35 | · / · | Y / Y | ? / ? |
| 10-19 | 12:24 | BUY | SLOW | shal 2.33 | -31 | YYY | Y···· | 12:20 | 12:27 | 12:10 | 12:10 | Y / Y | · / · | ? / ? |
| 10-19 | 13:39 | BUY | QUICK | shal 2.08 | -30 | ··Y | Y···· | 13:30 | 13:42 | 13:30 | 13:15 | Y / Y | · / · | ? / ? |
| 10-21 | 09:45 | SELL | BIG | DEEP 2.93 | +384 | ·Y· | YY··· | 09:40 | 09:48 | 09:25 | — | Y / · | · / · | · / · |
| 10-21 | 10:27 | BUY | SLOW | DEEP 2.99 | -40 | ·YY | Y···· | 10:15 | 10:30 | 10:10 | 10:00 | Y / Y | · / · | · / · |
| 10-21 | 12:30 | BUY | SLOW | DEEP 2.63 | -63 | Y·· | Y···· | 12:25 | 12:33 | 12:15 | — | Y / · | · / · | · / · |
| 10-21 | 12:54 | BUY | QUICK | shal 2.1 | -53 | YY· | ····· | 12:40 | 12:57 | 12:25 | — | Y / · | · / · | · / · |
| 10-21 | 13:15 | BUY | SLOW | shal 2.08 | -30 | ·Y· | ···YY | 13:15 | 13:18 | 13:00 | 13:15 | Y / Y | · / · | · / · |
| 10-21 | 14:00 | BUY | SLOW | shal 1.98 | -53 | Y·Y | ··Y·Y | 13:50 | 14:03 | 13:45 | 13:35 | Y / Y | · / · | after / by |
| 10-22 | 09:27 | BUY | BIG | DEEP 4.6 | +106 | ·YY | ·YY·· | 09:25 | 09:30 | 09:20 | 09:20 | Y / Y | · / · | · / · |
| 10-22 | 09:33 | SELL | QUICK | DEEP 5.83 | -61 | ·YY | ····· | 09:35 | 09:36 | 09:20 | 09:25 | Y / Y | · / · | by / by |
| 10-22 | 09:36 | BUY | BIG | DEEP 3.99 | +111 | ·YY | ··Y·Y | 09:40 | 09:39 | 09:25 | 09:35 | Y / Y | · / · | · / · |
| 10-22 | 10:00 | SELL | QUICK | DEEP 3.05 | -78 | YY· | Y···· | 09:55 | 10:03 | 09:40 | — | Y / · | · / · | by / by |
| 10-22 | 10:42 | SELL | SLOW | shal 2.31 | -58 | ·YY | ·Y··· | 10:40 | 10:45 | 10:30 | 10:25 | Y / Y | · / · | · / by |
| 10-22 | 11:18 | SELL | SMALL | shal 2.16 | +53 | ·Y· | YY··· | 11:15 | 11:21 | 11:00 | — | Y / · | · / · | by / · |
| 10-26 | 09:27 | BUY | BIG | shal 2.18 | +215 | ·Y· | ·YY·Y | 09:30 | 09:30 | 09:25 | 09:30 | Y / Y | · / · | by / · |
| 10-26 | 10:36 | SELL | FLAT | shal 2.1 | -74 | YYY | ·YY·Y | 10:10 | 10:39 | 10:00 | 10:00 | Y / Y | · / · | by / · |
| 10-28 | 09:42 | BUY | SLOW | DEEP 3.84 | -70 | ·Y· | Y···· | 09:35 | 09:45 | 09:25 | — | Y / · | · / · | by / · |
| 10-28 | 09:54 | SELL | SLOW | DEEP 2.86 | -30 | ·Y· | YYY·Y | 09:55 | 09:57 | 09:50 | 09:55 | Y / Y | · / · | by / · |
| 10-28 | 10:24 | BUY | BIG | DEEP 2.57 | +179 | YYY | YY··· | 10:25 | 10:27 | 10:10 | 10:10 | Y / Y | · / · | · / · |
| 10-28 | 12:12 | SELL | SLOW | DEEP 2.6 | -42 | YYY | ··YYY | 12:15 | 12:15 | 12:00 | 12:05 | Y / Y | · / · | · / after |
| 10-28 | 13:03 | SELL | SMALL | DEEP 3.02 | +40 | YYY | YYY·Y | 13:05 | 13:06 | 12:50 | 12:55 | Y / Y | · / · | · / · |
| 10-28 | 13:15 | SELL | SLOW | shal 2.12 | -28 | YYY | ····· | 13:15 | 13:18 | 13:00 | 13:05 | Y / Y | · / · | · / · |
| 10-29 | 09:30 | SELL | QUICK | DEEP 2.39 | -34 | ·YY | ··Y·Y | 09:30 | 09:33 | 09:20 | 09:25 | Y / Y | · / · | by / · |
| 10-29 | 09:42 | SELL | QUICK | shal 2.15 | -30 | YYY | Y···· | 09:45 | 09:45 | 09:40 | 09:30 | Y / Y | · / · | · / · |
| 10-29 | 10:48 | SELL | SLOW | shal 2.05 | -28 | Y·· | YY··· | 10:35 | 10:51 | 10:20 | 10:45 | Y / Y | · / · | by / · |
| 10-29 | 14:39 | SELL | QUICK | shal 2.07 | -22 | ·YY | Y··Y· | 14:40 | 14:42 | 14:30 | 14:25 | Y / Y | · / · | by / by |
| 10-30 | 09:33 | BUY | SLOW | DEEP 3.62 | -68 | ·Y· | ···YY | 09:30 | 09:36 | 09:25 | 09:30 | Y / Y | · / · | · / · |
| 10-30 | 09:42 | SELL | QUICK | DEEP 3.62 | -44 | ·YY | YYY·Y | 09:40 | 09:45 | 09:25 | 09:25 | Y / Y | · / · | by / after |
| 10-30 | 09:54 | SELL | SLOW | DEEP 3.36 | -55 | YYY | ·Y··· | 09:55 | 09:57 | 09:40 | 09:40 | Y / Y | · / · | · / by |
| 10-30 | 10:36 | BUY | BIG | DEEP 2.71 | +99 | ··Y | ··YYY | 10:20 | 10:39 | — | 10:10 | · / Y | · / · | · / by |
| 10-30 | 12:12 | SELL | SMALL | DEEP 2.69 | +32 | YYY | ·YY·Y | 12:00 | 12:15 | 11:45 | 11:55 | Y / Y | · / · | · / by |
| 11-02 | 09:57 | SELL | SLOW | shal 2.05 | -24 | YYY | Y···· | 09:55 | 10:00 | 09:40 | 09:50 | Y / Y | · / · | · / by |
| 11-02 | 13:18 | BUY | SLOW | DEEP 2.47 | -55 | Y·Y | Y···· | 13:15 | 13:21 | 13:00 | 13:00 | Y / Y | · / · | · / by |
| 11-02 | 13:42 | BUY | SMALL | shal 2.33 | +68 | ·YY | ··Y·Y | 13:45 | 13:45 | 13:35 | 13:35 | Y / Y | · / · | · / · |
| 11-03 | 09:39 | SELL | QUICK | shal 1.83 | -19 | ·Y· | YY·YY | 09:40 | 09:42 | 09:25 | 09:40 | Y / Y | · / · | · / · |
| 11-03 | 10:42 | SELL | SLOW | shal 2.08 | -28 | YYY | YY··· | 10:40 | 10:45 | 10:25 | 10:25 | Y / Y | · / · | · / · |
| 11-03 | 13:42 | SELL | BIG | shal 2.15 | +45 | YY· | ···YY | 13:45 | 13:45 | 13:30 | 13:45 | Y / Y | · / · | · / · |
| 11-04 | 11:12 | BUY | SLOW | shal 2.29 | -60 | ·YY | ··Y·Y | 11:05 | 11:15 | 10:50 | 10:50 | Y / Y | · / · | ? / ? |
| 11-04 | 12:00 | BUY | QUICK | shal 2.02 | -27 | YYY | Y··YY | 12:00 | 12:03 | 11:50 | 11:45 | Y / Y | · / · | ? / ? |
| 11-04 | 12:21 | BUY | BIG | shal 2.3 | +183 | ·Y· | Y··YY | 12:20 | 12:24 | 12:15 | 12:20 | Y / Y | · / · | ? / ? |
| 11-05 | 09:30 | SELL | QUICK | DEEP 2.38 | -49 | ··· | ···YY | 09:25 | 09:33 | 09:30 | 09:25 | Y / Y | · / · | ? / ? |
| 11-05 | 09:36 | BUY | BIG | DEEP 3.0 | +175 | ·YY | ····· | 09:35 | 09:39 | 09:20 | 09:30 | Y / Y | · / · | ? / ? |
| 11-05 | 09:57 | SELL | SLOW | DEEP 2.49 | -42 | YY· | Y···· | 10:00 | 10:00 | 09:45 | — | Y / · | · / · | ? / ? |
| 11-05 | 12:30 | SELL | QUICK | shal 2.3 | -20 | Y·Y | YY·YY | 12:30 | 12:33 | 12:20 | 12:15 | Y / Y | · / · | ? / ? |
| 11-05 | 13:51 | SELL | SMALL | DEEP 2.92 | +42 | YY· | Y···· | 13:50 | 13:54 | 13:35 | — | Y / · | · / · | ? / ? |
| 11-05 | 14:09 | SELL | BIG | DEEP 2.35 | +43 | ·YY | ····· | 14:10 | 14:12 | 14:00 | 13:55 | Y / Y | · / · | ? / ? |
| 11-06 | 09:57 | SELL | SLOW | DEEP 2.71 | -56 | YYY | Y···· | 09:55 | 10:00 | 09:40 | 09:50 | Y / Y | · / · | · / · |
| 11-06 | 10:33 | SELL | SLOW | shal 2.32 | -51 | ··Y | Y·Y·Y | 10:35 | 10:36 | 10:35 | 10:25 | Y / Y | · / · | · / · |
| 11-06 | 13:27 | SELL | QUICK | shal 1.96 | -32 | Y·Y | Y···· | 13:30 | 13:30 | 13:15 | 13:25 | Y / Y | · / · | · / · |
| 11-06 | 14:03 | SELL | SLOW | shal 2.16 | -43 | YYY | ····· | 14:05 | 14:06 | 13:50 | 13:55 | Y / Y | · / · | · / · |
| 11-09 | 10:45 | BUY | BIG | DEEP 2.88 | +132 | ·YY | ·Y··· | 10:45 | 10:48 | 10:40 | 10:30 | Y / Y | · / · | · / · |
| 11-09 | 11:42 | SELL | FLAT | DEEP 3.0 | -16 | ·YY | YYY·Y | 11:40 | 11:45 | 11:25 | 11:25 | Y / Y | · / · | · / · |
| 11-11 | 09:48 | SELL | BIG | shal 2.19 | +220 | YY· | Y··YY | 09:50 | 09:51 | 09:35 | 09:50 | Y / Y | · / · | · / · |
| 11-11 | 12:48 | BUY | SLOW | DEEP 2.86 | -52 | Y·Y | Y···· | 12:45 | 12:51 | 12:30 | 12:30 | Y / Y | · / · | · / · |
| 11-11 | 13:15 | BUY | QUICK | DEEP 2.86 | -28 | ·YY | ···YY | 13:15 | 13:18 | 13:05 | 13:00 | Y / Y | · / · | · / · |
| 11-11 | 13:42 | BUY | QUICK | DEEP 3.29 | -25 | ·YY | Y···· | 13:45 | 13:45 | 13:35 | 13:30 | Y / Y | · / · | · / · |
| 11-11 | 13:54 | BUY | FLAT | DEEP 3.54 | -27 | Y·Y | Y··YY | 13:55 | 13:57 | 13:45 | 13:40 | Y / Y | · / · | · / · |
| 11-11 | 14:00 | BUY | SLOW | DEEP 2.68 | -50 | Y·Y | ·Y··· | 14:00 | 14:03 | 13:45 | 13:55 | Y / Y | · / · | · / · |
| 11-12 | 10:06 | SELL | BIG | shal 1.71 | +126 | YY· | Y···· | 10:05 | 10:09 | 09:50 | — | Y / · | · / · | · / · |
| 11-12 | 12:18 | BUY | QUICK | shal 2.29 | -32 | YYY | Y···· | 12:20 | 12:21 | 12:05 | 12:10 | Y / Y | · / · | · / · |
| 11-13 | 10:18 | SELL | QUICK | DEEP 2.54 | -58 | ·Y· | ··Y·Y | 10:00 | 10:21 | 09:55 | 10:00 | Y / Y | · / · | · / by |
| 11-13 | 10:54 | SELL | BIG | shal 2.16 | +107 | Y·Y | ···YY | 10:55 | 10:57 | 10:40 | 10:50 | Y / Y | · / · | by / · |
