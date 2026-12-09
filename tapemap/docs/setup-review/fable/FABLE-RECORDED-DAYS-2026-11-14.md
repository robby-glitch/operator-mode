# The "log forward" row, run on the days already recorded (Sat 14 Nov 2026)

Her ask: "we have all he need to log for 20-25 days … for every signal, its depth and both paper lines … order flow, OI, the
footprint at the extreme, give it to him … ask him to tell us what is has to say".

Script: `docs/setup-review/fable/recorded.py` (output `out/recorded.txt`, rows `out/recorded_rows.json`); this file is built by
`recorded_report.py`. Read-only on everything else. Futures points, fills at the level, no slippage. **[M]** measured, **[I]** inferred.
The outcome in every split is the signal **alone** (her stop, else held to 15:00), so no split depends on a path.
Under 15 in a group is marked **too few**.

## 1. Days and sources

63 sessions, 13 Aug – 13 Nov 2026, **285 zone signals** (113 shallow, 172 deep at 2.33σ) [M].

| Source | Days | Span | Signals it reads | What is missing |
|---|---|---|---|---|
| Futures candles (depth, both lines, futures OI, stop / 14-day range) | 63 | 13 Aug – 13 Nov | 285 | nothing |
| Dext front-contract candles with price levels (`data/dext`): FLOW and the footprint | 29 | 30 Sep – 13 Nov | 118 | 27 Oct (expiry day: no Dext file matched the tape). Before 30 Sep Dext held the next month's contract only |
| Option chain per minute (`data/chain_backfill`, else `data/chain`) | 52 | 20 Aug – 13 Nov | 196 | 28 Aug, 8 Sep, 21 Sep, 14 Oct, 15 Oct, 23 Oct |
| Her extension's v2 marks, absorption / exhaustion (`ofd_marks2`) | 15 | 21 Oct – 13 Nov | 57 | 4 Nov, 5 Nov |
| Her marked NIFTY trades (`data/day_state`) | 8 | 25 Sep – 21 Oct | 2 matched a signal | from 22 Oct the day files hold no marked trade |

**Not in the record at all:** the minute Dext's delta became readable. The Dext file keeps no arrival time, so that column cannot
be built for past days. It has to be logged from Monday.
**Not used:** the old tape ladder (`tape_NIFTY_*`). Dext's own price levels cover the same days with the aggressor she trusts.

How the footprint is read (my definitions, [I]; each is one fixed number or none):
- **Ext-bar delta:** Dext delta of the 3-min bar that made the extreme, signed so + means aggressors were still pushing WITH the move.
- **Tip:** volume and delta within 5 points of the extreme, inside that bar. Tip delta + = the pushers hit the tip and got no further (absorbed).
- **Tip heavy:** a quarter or more of the bar's volume traded within 5 points of the extreme.
- **Fading:** the extreme bar's push delta is smaller than the bar before it (exhaustion).
- **Push delta:** the 15 minutes before the extreme bar.

## 2. Does anything separate the shallow winners from the shallow losers?

**No.** 113 shallow signals: won 32, lost 81, −167 alone [M].

| Read | Yes | No |
|---|---|---|
| FLOW on her side | 29 · won 7 · lost 22 · −3 | 18 · won 5 · lost 13 · −3 |
| Futures OI fell into it | 54 · won 15 · lost 39 · −414 | 59 · won 17 · lost 42 · +247 |
| Ext-bar delta with the move | 38 · won 10 · lost 28 · −96 | 9 · +90 (too few) |
| Tip heavy | 22 · won 6 · lost 16 · +262 | 25 · won 6 · lost 19 · −267 |
| Delta fading | 29 · won 8 · lost 21 · +300 | 18 · won 4 · lost 14 · −306 |
| Her marks at the extreme (absorption or exhaustion, her side) | 8 · −100 (too few) | 16 · won 5 · lost 11 · +278 |
| Her side's option writers added | 18 · won 5 · lost 13 · +225 | 66 · won 18 · lost 48 · −354 |
| Stop under 0.18 of the 14-day range | 89 · won 24 · lost 65 · +20 | 24 · won 8 · lost 16 · −187 |

- FLOW does nothing on shallow signals: the two cells are the same.
- Tip heavy and fading show +262 and +300, but look at the counts: 6 won on both sides of tip heavy; 8 of 29 against 4 of 18 on fading. The points come from the three SELLs of §3 (+453 between them). Without those three: tip heavy 19 · −191, fading 26 · −153.
- Both of those reads point the **other way** on the deep signals (fading: yes 36 · −441, no 35 · +741; tip heavy: yes 28 · +15, no 43 · +285). A read that flips sign between the two groups is not a read.
- Her own marks: with a mark is worse than without, on what little there is (22 signals with a mark in all: won 5, lost 17, −362).

## 3. Could anything have kept the three SELLs without letting the losers back in?

**No.**

| Signal | Depth | Alone | FLOW | Fut OI 30m | Ext-bar delta | Tip vol / bar | Tip delta | Fading | Marks | Opt OI hers / other |
|---|---|---|---|---|---|---|---|---|---|---|
| 11 Nov 09:48 SELL | 2.19σ | +220 | −129 (her side) | +2.18% | −163 | 344 / 903 | +90 | yes | 0 / 0 / 0 | −13.3 / +50.8 |
| 12 Nov 10:06 SELL | 1.71σ | +126 | −8 (her side) | +0.28% | +56 | 228 / 574 | +158 | yes | 0 / 0 / 0 | −19.0 / +81.5 |
| 13 Nov 10:54 SELL | 2.16σ | +107 | −70 (her side) | +0.17% | −24 | 144 / 446 | +126 | yes | 0 / 5 / 2 | +14.0 / +12.8 |

All three pass four reads: FLOW on her side, tip delta with the move, tip heavy, fading. What each lets back in with them [M]:

| "Let a shallow signal in if …" | Shallow signals it lets in | Of which the three SELLs | The rest | Whole path, 28 Dext days (BASE 77 trades +627 · DEEP 52 trades +336) |
|---|---|---|---|---|
| FLOW on her side | 29 · won 7 · lost 22 · −3 | +453 | 26 · lost 22 · −456 | 64 trades · +511 · drawdown 513 |
| Tip delta with the move | 44 · won 11 · lost 33 · +32 | +453 | 41 · −421 | 75 trades · +633 · drawdown 466 |
| Tip heavy | 22 · won 6 · lost 16 · +262 | +453 | 19 · −191 | 61 trades · +760 · drawdown 409 |
| Delta fading | 29 · won 8 · lost 21 · +300 | +453 | 26 · −153 | 66 trades · +981 · drawdown 286 |

- Every read that keeps the three lets in 16 to 33 losers with them, and the rest of what it lets in is net negative.
- "Fading" looks best on the path (+981), but I found it by looking at these three trades, it is the wrong way on deep signals (§2), and 28 days cannot carry that. I will not propose it.
- Three reads that would have **refused** them: futures OI was rising into all three; ext-bar delta was against on 11 Nov and 13 Nov; her side's writers were cutting on 11 Nov and 12 Nov.
- The honest reading: those three were good trades that a depth rule skips, and nothing recorded tells them from the 81 shallow losers.

## 4. Does anything separate the DEEP stops from the DEEP winners?

**Three reads lean the same way; one is new. All are 28 days, so candidates, not rules.** 172 deep signals: won 50, lost 122, +362 alone [M].

| Read | Yes | No |
|---|---|---|
| FLOW on her side | 55 · won 19 · lost 36 · **+554** | 16 · won 3 · lost 13 · **−255** |
| **Ext-bar delta with the move** | 54 · won 20 · lost 34 · **+982** | 17 · won 2 · lost 15 · **−682** |
| Futures OI fell into it | 68 · won 24 · lost 44 · +1,283 | 104 · won 26 · lost 78 · −921 |
| Stop under 0.18 of the 14-day range | 114 · won 35 · lost 79 · +1,006 | 58 · won 15 · lost 43 · −644 |
| Her side's option writers added | 39 · won 13 · lost 26 · +684 | 73 · won 22 · lost 51 · +127 |
| Tip heavy | 28 · +15 | 43 · +285 |
| Delta fading | 36 · −441 | 35 · +741 |
| Her marks at the extreme | 14 · −262 (too few) | 19 · won 6 · lost 13 · +332 |

- **FLOW (her rule) holds on deep signals:** 16 against her, won 3, −255. Whole path on the 28 days: DEEP 52 trades +336 → DEEP + FLOW 39 trades **+711**, drawdown 322 → 239.
- **The new one, ext-bar delta against the move:** a deep extreme whose own bar already had net aggression AGAINST the push (sellers hitting into a new high, or buyers lifting into a new low) and price still made the extreme. 17 signals: won 2, lost 15, −682. It holds on both sides (BUY 9 · −338, SELL 8 · −343) and in both halves of the days (7 · −373, 10 · −308). Whole path: DEEP 52 trades +336 → **40 trades +1,094**, drawdown 132; on BASE 77 trades +627 → 61 trades +1,051.
  - Why it could be real [I]: when the pushers are still paying up at the extreme and it fails, they are trapped, and their exit is her leg. When the extreme is made against net aggression, someone passive is carrying the move, and nobody is trapped.
  - Why I do not call it a rule: 17 signals on 28 days, found today, and it would have refused two of her three SELLs (they were shallow, where the read shows nothing: 9 signals, too few).
  - It is mostly a different set from FLOW: 5 signals fail both, 11 fail FLOW only, 12 fail ext-bar delta only (−611). Deep signals that pass both: 43 · won 18 · lost 25 · **+1,166**.
- **Futures OI falling** separates deep signals here (+1,283 against −921; DEEP line 132 trades +833 → 59 trades +1,270, drawdown 114). On the two years the same add-on **failed** (DEEP + OI: P1 +1,928 against +3,582, P2 +565 against +2,114). The two years overrule three months.
- **Big stop** agrees with the two-year candidate (58 deep signals with a stop over 0.18 of the range: −644).
- **Option OI, her side's writers adding:** leans the right way in points (+684 against +127) but as a skip it lowers the path (DEEP 93 trades +1,210 → 54 trades +698 on 50 days). Effect, not cause, as A332 said. Information only.
- **Her marks:** too few, and they lean the wrong way.

On the trades the DEEP line actually took (132; 52 on Dext days) [M]: flow against 14 trades · won 3 · −245 (too few) · ext-bar delta against 12 trades · won 1 · lost 11 · −473 (too few).

## 5. Does it change the DEEP verdict or the plan?

**The verdict on DEEP does not change, and it does not get better.**
- On these 63 days, alone: shallow 113 · −167, deep 172 · +362. Same direction as the two years, small.
- On the path DEEP is still behind BASE here (+833 against +1,111; on the 28 Dext days +336 against +627). The recorded days neither confirm it nor find a read that repairs it.
- So DEEP stays what it was: a rule on two years (design and holdout), unconfirmed on her record, to be run as a paper line beside BASE with the kill condition already set.

**The plan changes in two small ways:**
1. **FLOW stays a check, and now with the DEEP line too.** It is the one order-flow read that held on the deep signals (16 against: −255) and it is already hers.
2. **Log "ext-bar delta" at every signal from Monday** as the first candidate after DEEP. Pass bar, set now: 30 deep signals with the delta against the move; it becomes a proposal only if they are net negative alone and the deep signals with the delta with the move are net positive. Otherwise it is dropped.

**What does not go in the plan:** futures OI, option OI, tip heavy, fading, her extension's marks. None separates shallow winners from losers, two flip sign between shallow and deep, and the marks lean the wrong way.

**Ratings: unchanged.** Overall 6 · location 8 · filter 3 · management 6 · automation 7 · evidence 5. The recorded days add one candidate and remove none of the doubts.

## 6. What the recorded days cannot say

- 28 Dext days is one month and a half of one market. Every order-flow number above is from it.
- The arrival minute of Dext's delta is not recorded, so "was FLOW readable at the trigger close" is unknown for every past signal.
- Her own calls: two marked trades matched a signal (30 Sep 09:54 BUY, deep, −38 alone; 6 Oct 10:03 SELL, shallow, −31 alone). Too few to say anything about her eye.
- Lots are contracts / 65 [I].

## 7. Every signal, 13 Aug – 13 Nov 2026 (285 rows)

`?` = that source has no read for this signal (see §1), never a zero. Entry and stop are futures points (f). Depth X = on the bands at the extreme bar's close (the rule); depth P = on the bands of the bar before it. Alone = the signal by itself with her stop, else held to 15:00; best = its best move her way. FLOW, deltas and volumes are Dext lots (contracts / 65 [I]); a + ext-bar, tip or push delta is aggression WITH the move being faded. Fut OI = futures OI change over the 30 minutes into the trigger, percent. Marks = her extension's v2 marks near the extreme: absorption on her side / exhaustion on her side / any mark against her. Opt OI = change at ATM±2 from the first arm to the trigger close, lakh: her side's writers / the other side's. All [M].

| Day | Time | Side | Entry | Stop | Depth X | Depth P | | Alone | Best | BASE line | DEEP line | FLOW | Fut OI 30m | Ext-bar delta | Tip vol / bar vol | Tip delta | Push delta 15m | Fading | Marks | Opt OI hers / other | Stop / 14d | Her mark |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 08-13 | 09:36 | BUY | 24,415 | 25 | 2.40 | 2.96 | DEEP | -25 | 20 | TAKEN -25 | TAKEN -25 | ? | +0.66 | ? | ? | ? | ? | ? | ? | ? | 0.18 | — |
| 08-13 | 10:36 | BUY | 24,405 | 20 | 2.86 | 3.27 | DEEP | +52 | 109 | TAKEN +52 | TAKEN +52 | ? | +0.48 | ? | ? | ? | ? | ? | ? | ? | 0.14 | — |
| 08-13 | 11:09 | BUY | 24,405 | 15 | 2.14 | 2.20 | shallow | +52 | 109 | IN TRADE | IN TRADE | ? | +0.39 | ? | ? | ? | ? | ? | ? | ? | 0.11 | — |
| 08-13 | 12:09 | SELL | 24,485 | 29 | 3.08 | 3.94 | DEEP | +28 | 34 | HOLD-THROUGH | HOLD-THROUGH | ? | -0.15 | ? | ? | ? | ? | ? | ? | ? | 0.21 | — |
| 08-14 | 09:33 | BUY | 24,400 | 30 | 2.63 | 2.94 | DEEP | -30 | 20 | TAKEN -30 | TAKEN -30 | ? | +0.86 | ? | ? | ? | ? | ? | ? | ? | 0.22 | — |
| 08-14 | 10:36 | BUY | 24,386 | 11 | 2.48 | 2.68 | DEEP | -11 | 23 | IN TRADE | IN TRADE | ? | +0.15 | ? | ? | ? | ? | ? | ? | ? | 0.08 | — |
| 08-14 | 11:18 | BUY | 24,392 | 20 | 2.33 | 2.42 | shallow | -20 | 12 | IN TRADE | IN TRADE | ? | -0.32 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 08-14 | 11:33 | BUY | 24,385 | 15 | 2.26 | 2.44 | shallow | -15 | 1 | TAKEN -15 | SHALLOW | ? | -0.29 | ? | ? | ? | ? | ? | ? | ? | 0.11 | — |
| 08-14 | 12:30 | SELL | 24,401 | 18 | 2.01 | 2.07 | shallow | -18 | 13 | TAKEN -18 | SHALLOW | ? | +0.07 | ? | ? | ? | ? | ? | ? | ? | 0.14 | — |
| 08-14 | 14:06 | SELL | 24,457 | 20 | 2.92 | 3.16 | DEEP | -3 | 14 | TAKEN -3 | TAKEN -3 | ? | -0.38 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 08-17 | 09:36 | BUY | 24,350 | 24 | 3.91 | 5.11 | DEEP | -24 | 12 | TAKEN -24 | TAKEN -24 | ? | +1.02 | ? | ? | ? | ? | ? | ? | ? | 0.19 | — |
| 08-17 | 10:27 | BUY | 24,318 | 16 | 2.49 | 2.69 | DEEP | -16 | 2 | TAKEN -16 | TAKEN -16 | ? | -0.08 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 08-17 | 10:51 | BUY | 24,308 | 20 | 2.23 | 2.50 | shallow | +96 | 129 | TAKEN +96 | SHALLOW | ? | -0.16 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 08-17 | 13:06 | SELL | 24,409 | 16 | 2.57 | 2.67 | DEEP | -16 | 4 | HOLD-THROUGH | TAKEN -16 | ? | -0.21 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 08-17 | 13:21 | SELL | 24,413 | 16 | 2.42 | 2.56 | DEEP | -16 | 3 | HOLD-THROUGH | TAKEN -16 | ? | -0.31 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 08-17 | 13:48 | SELL | 24,411 | 25 | 2.34 | 2.41 | DEEP | +8 | 16 | HOLD-THROUGH | TAKEN +8 | ? | -0.15 | ? | ? | ? | ? | ? | ? | ? | 0.20 | — |
| 08-18 | 09:30 | SELL | 24,266 | 42 | 5.56 | 5.27 | DEEP | -2 | 56 | TAKEN -16 | TAKEN -16 | ? | +0.63 | ? | ? | ? | ? | ? | ? | ? | 0.32 | — |
| 08-18 | 09:39 | BUY | 24,282 | 20 | 3.23 | 5.89 | DEEP | -20 | 0 | TAKEN -20 | TAKEN -20 | ? | +0.76 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 08-18 | 09:48 | BUY | 24,268 | 16 | 2.98 | 3.97 | DEEP | -16 | 6 | TAKEN -16 | TAKEN -16 | ? | +0.98 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 08-18 | 10:27 | BUY | 24,270 | 34 | 2.82 | 3.46 | DEEP | -34 | 5 | TAKEN -34 | TAKEN -34 | ? | +0.74 | ? | ? | ? | ? | ? | ? | ? | 0.25 | — |
| 08-18 | 11:00 | BUY | 24,239 | 14 | 2.42 | 2.54 | DEEP | -14 | 10 | TAKEN -14 | TAKEN -14 | ? | +0.33 | ? | ? | ? | ? | ? | ? | ? | 0.10 | — |
| 08-18 | 11:33 | BUY | 24,236 | 26 | 2.40 | 3.00 | DEEP | +32 | 34 | TAKEN +32 | TAKEN +32 | ? | +0.07 | ? | ? | ? | ? | ? | ? | ? | 0.19 | — |
| 08-19 | 09:39 | BUY | 24,133 | 9 | 1.92 | 2.42 | shallow | -9 | 30 | TAKEN -9 | SHALLOW | ? | +1.09 | ? | ? | ? | ? | ? | ? | ? | 0.07 | — |
| 08-19 | 10:54 | BUY | 24,130 | 29 | 2.64 | 2.95 | DEEP | -29 | 0 | TAKEN -29 | TAKEN -29 | ? | -0.30 | ? | ? | ? | ? | ? | ? | ? | 0.22 | — |
| 08-19 | 11:12 | BUY | 24,110 | 23 | 2.78 | 3.14 | DEEP | +7 | 46 | TAKEN +7 | TAKEN +7 | ? | -0.14 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 08-19 | 14:30 | BUY | 24,113 | 23 | 2.23 | 2.29 | shallow | +4 | 43 | IN TRADE | IN TRADE | ? | +0.22 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 08-20 | 09:30 | SELL | 24,244 | 16 | 4.55 | 6.24 | DEEP | -16 | 0 | TAKEN -16 | TAKEN -16 | ? | +0.06 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 08-20 | 10:27 | SELL | 24,268 | 19 | 3.26 | 3.37 | DEEP | -19 | 10 | TAKEN -19 | TAKEN -19 | ? | -0.35 | ? | ? | ? | ? | ? | ? | ? | 0.14 | — |
| 08-20 | 12:30 | SELL | 24,281 | 16 | 2.72 | 2.85 | DEEP | -16 | 4 | TAKEN -16 | TAKEN -16 | ? | -0.30 | ? | ? | ? | ? | ? | ? | ? | 0.13 | — |
| 08-20 | 12:54 | SELL | 24,329 | 23 | 3.31 | 3.83 | DEEP | +24 | 28 | TAKEN +24 | TAKEN +24 | ? | -0.31 | ? | ? | ? | ? | ? | ? | ? | 0.18 | — |
| 08-21 | 09:42 | BUY | 24,292 | 38 | 2.12 | 2.53 | shallow | -6 | 23 | TAKEN +7 | SHALLOW | ? | -0.42 | ? | ? | ? | ? | ? | ? | +50.4 / +10.3 | 0.29 | — |
| 08-21 | 10:33 | SELL | 24,299 | 11 | 2.16 | 2.23 | shallow | -11 | 8 | TAKEN -11 | SHALLOW | ? | -0.21 | ? | ? | ? | ? | ? | ? | -1.2 / +25.1 | 0.08 | — |
| 08-24 | 09:27 | SELL | 24,326 | 19 | 4.75 | 5.78 | DEEP | +111 | 152 | TAKEN +6 | TAKEN +111 | ? | -0.69 | ? | ? | ? | ? | ? | ? | +36.4 / +43.1 | 0.15 | — |
| 08-24 | 10:15 | BUY | 24,320 | 17 | 1.97 | 2.01 | shallow | -17 | 2 | TAKEN -17 | HOLD-THROUGH | ? | +0.56 | ? | ? | ? | ? | ? | ? | +61.6 / +309.8 | 0.14 | — |
| 08-24 | 11:39 | BUY | 24,210 | 15 | 2.26 | 2.43 | shallow | -15 | 15 | SKIP | HOLD-THROUGH | ? | -0.92 | ? | ? | ? | ? | ? | ? | -240.4 / +324.1 | 0.12 | — |
| 08-25 | 10:30 | BUY | 24,150 | 17 | 1.79 | 1.89 | shallow | +106 | 120 | TAKEN +106 | SHALLOW | ? | -0.64 | ? | ? | ? | ? | ? | ? | -88.1 / +381.3 | 0.14 | — |
| 08-26 | 09:33 | SELL | 24,532 | 17 | 3.05 | 3.87 | DEEP | -17 | 0 | TAKEN -17 | TAKEN -17 | ? | +1.02 | ? | ? | ? | ? | ? | ? | +28.2 / +38.4 | 0.14 | — |
| 08-26 | 09:48 | SELL | 24,561 | 12 | 2.69 | 3.20 | DEEP | +107 | 139 | TAKEN +107 | TAKEN +107 | ? | +1.19 | ? | ? | ? | ? | ? | ? | -6.0 / +34.4 | 0.10 | — |
| 08-26 | 10:30 | BUY | 24,499 | 22 | 2.76 | 3.12 | DEEP | -22 | 21 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.73 | ? | ? | ? | ? | ? | ? | -43.9 / +62.9 | 0.17 | — |
| 08-26 | 11:33 | BUY | 24,489 | 19 | 2.36 | 2.43 | DEEP | -19 | 4 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.29 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 08-26 | 12:33 | BUY | 24,464 | 22 | 2.44 | 2.52 | DEEP | -22 | 1 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.64 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 08-26 | 13:30 | BUY | 24,440 | 14 | 2.31 | 2.35 | shallow | -14 | 7 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.35 | ? | ? | ? | ? | ? | ? | ? | 0.11 | — |
| 08-27 | 09:33 | BUY | 24,378 | 26 | 2.80 | 4.17 | DEEP | -26 | 8 | TAKEN -26 | TAKEN -26 | ? | +0.44 | ? | ? | ? | ? | ? | ? | -14.5 / +54.0 | 0.20 | — |
| 08-27 | 11:03 | BUY | 24,326 | 20 | 2.03 | 2.10 | shallow | -20 | 5 | TAKEN -20 | SHALLOW | ? | +0.51 | ? | ? | ? | ? | ? | ? | -21.4 / +101.6 | 0.16 | — |
| 08-28 | 09:36 | SELL | 24,308 | 32 | 3.04 | 5.42 | DEEP | -32 | 0 | TAKEN -32 | TAKEN -32 | ? | +0.02 | ? | ? | ? | ? | ? | ? | ? | 0.24 | — |
| 08-28 | 10:30 | SELL | 24,353 | 27 | 2.28 | 3.04 | shallow | +44 | 103 | TAKEN +44 | SHALLOW | ? | +0.07 | ? | ? | ? | ? | ? | ? | ? | 0.20 | — |
| 08-28 | 12:03 | BUY | 24,265 | 15 | 2.19 | 2.39 | shallow | +44 | 60 | HOLD-THROUGH | SHALLOW | ? | +0.55 | ? | ? | ? | ? | ? | ? | ? | 0.11 | — |
| 08-31 | 10:03 | BUY | 24,195 | 24 | 2.39 | 2.65 | DEEP | +68 | 124 | TAKEN +68 | TAKEN +68 | ? | +0.46 | ? | ? | ? | ? | ? | ? | +37.5 / +335.8 | 0.17 | — |
| 08-31 | 10:27 | BUY | 24,190 | 18 | 2.12 | 2.18 | shallow | -18 | 5 | IN TRADE | IN TRADE | ? | +0.25 | ? | ? | ? | ? | ? | ? | -19.0 / +69.6 | 0.13 | — |
| 08-31 | 12:57 | SELL | 24,255 | 13 | 2.13 | 2.16 | shallow | -13 | 3 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.10 | ? | ? | ? | ? | ? | ? | +13.6 / +43.0 | 0.09 | — |
| 09-01 | 09:27 | BUY | 24,205 | 34 | 4.52 | 4.09 | DEEP | -34 | 10 | TAKEN -16 | TAKEN -16 | ? | +0.11 | ? | ? | ? | ? | ? | ? | +121.5 / +22.4 | 0.24 | — |
| 09-01 | 09:36 | SELL | 24,189 | 26 | 3.13 | 4.27 | DEEP | -26 | 38 | TAKEN +18 | TAKEN -26 | ? | +0.05 | ? | ? | ? | ? | ? | ? | +83.3 / +279.4 | 0.19 | — |
| 09-01 | 10:03 | BUY | 24,171 | 20 | 2.26 | 2.45 | shallow | -20 | 125 | TAKEN -20 | HOLD-THROUGH | ? | +0.48 | ? | ? | ? | ? | ? | ? | -155.7 / +393.2 | 0.14 | — |
| 09-01 | 11:36 | SELL | 24,270 | 26 | 2.59 | 3.21 | DEEP | +180 | 206 | HOLD-THROUGH | TAKEN +149 | ? | -0.47 | ? | ? | ? | ? | ? | ? | -484.8 / +397.5 | 0.19 | — |
| 09-01 | 13:57 | BUY | 24,121 | 18 | 1.95 | 2.04 | shallow | -18 | 1 | TAKEN -18 | SKIP | ? | +1.28 | ? | ? | ? | ? | ? | ? | -31.3 / +172.9 | 0.13 | — |
| 09-01 | 14:27 | BUY | 24,109 | 45 | 1.89 | 2.00 | shallow | -19 | 7 | TAKEN -19 | SKIP | ? | +1.83 | ? | ? | ? | ? | ? | ? | -200.2 / +137.0 | 0.32 | — |
| 09-02 | 09:33 | BUY | 23,981 | 41 | 5.65 | 6.32 | DEEP | +24 | 68 | TAKEN -21 | TAKEN -6 | ? | +1.61 | ? | ? | ? | ? | ? | ? | ? | 0.29 | — |
| 09-02 | 09:45 | SELL | 23,960 | 22 | 2.04 | 2.06 | shallow | -22 | 6 | TAKEN -22 | HOLD-THROUGH | ? | +1.87 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 09-02 | 10:03 | BUY | 23,981 | 27 | 3.71 | 3.60 | DEEP | -27 | 47 | TAKEN -6 | IN TRADE | ? | +1.98 | ? | ? | ? | ? | ? | ? | ? | 0.19 | — |
| 09-02 | 10:06 | SELL | 23,975 | 13 | 3.15 | 3.36 | DEEP | -13 | 5 | TAKEN -13 | TAKEN -13 | ? | +1.14 | ? | ? | ? | ? | ? | ? | ? | 0.09 | — |
| 09-02 | 10:33 | SELL | 24,008 | 21 | 4.42 | 5.39 | DEEP | -21 | 65 | TAKEN +27 | TAKEN -21 | ? | +0.61 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 09-02 | 11:03 | SELL | 23,967 | 38 | 2.16 | 2.16 | shallow | -38 | 24 | IN TRADE | IN TRADE | ? | +0.21 | ? | ? | ? | ? | ? | ? | ? | 0.27 | — |
| 09-02 | 11:51 | BUY | 23,965 | 13 | 2.07 | 2.12 | shallow | -13 | 11 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.51 | ? | ? | ? | ? | ? | ? | ? | 0.09 | — |
| 09-02 | 12:12 | BUY | 23,981 | 33 | 2.08 | 2.08 | shallow | +24 | 68 | TAKEN +14 | HOLD-THROUGH | ? | +1.32 | ? | ? | ? | ? | ? | ? | -7.7 / -6.6 | 0.23 | — |
| 09-02 | 12:45 | SELL | 23,995 | 20 | 2.89 | 3.02 | DEEP | -20 | 4 | TAKEN -20 | IN TRADE | ? | -0.45 | ? | ? | ? | ? | ? | ? | -38.6 / +29.7 | 0.14 | — |
| 09-02 | 13:30 | SELL | 24,007 | 20 | 2.80 | 2.85 | DEEP | -20 | 27 | TAKEN -20 | IN TRADE | ? | -0.51 | ? | ? | ? | ? | ? | ? | -13.9 / +9.6 | 0.14 | — |
| 09-02 | 14:24 | SELL | 24,011 | 29 | 3.07 | 3.27 | DEEP | -29 | 0 | TAKEN -29 | TAKEN -29 | ? | +0.01 | ? | ? | ? | ? | ? | ? | -19.0 / +4.1 | 0.20 | — |
| 09-02 | 14:36 | SELL | 24,035 | 14 | 3.01 | 3.18 | DEEP | +30 | 35 | TAKEN +30 | TAKEN +30 | ? | -0.24 | ? | ? | ? | ? | ? | ? | -24.4 / +2.1 | 0.10 | — |
| 09-03 | 09:27 | BUY | 24,100 | 24 | 4.38 | 19.02 | DEEP | -24 | 48 | TAKEN +40 | TAKEN +40 | ? | -0.29 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 09-03 | 09:48 | SELL | 24,140 | 8 | 2.40 | 2.88 | DEEP | +126 | 134 | TAKEN +126 | TAKEN +126 | ? | -0.53 | ? | ? | ? | ? | ? | ? | ? | 0.06 | — |
| 09-03 | 10:45 | BUY | 24,088 | 17 | 2.27 | 2.41 | shallow | -17 | 8 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.25 | ? | ? | ? | ? | ? | ? | -11.3 / +19.6 | 0.12 | — |
| 09-03 | 11:18 | BUY | 24,065 | 29 | 2.72 | 2.87 | DEEP | -29 | 34 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.14 | ? | ? | ? | ? | ? | ? | -12.0 / +37.1 | 0.21 | — |
| 09-03 | 12:51 | BUY | 24,042 | 26 | 2.46 | 2.60 | DEEP | -26 | 8 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.97 | ? | ? | ? | ? | ? | ? | -9.7 / +72.1 | 0.18 | — |
| 09-04 | 09:27 | SELL | 24,040 | 15 | 4.03 | 5.59 | DEEP | -15 | 13 | TAKEN -15 | TAKEN -15 | ? | -0.11 | ? | ? | ? | ? | ? | ? | +34.1 / +28.5 | 0.10 | — |
| 09-04 | 09:45 | BUY | 24,050 | 23 | 3.60 | 4.43 | DEEP | +17 | 70 | TAKEN +15 | TAKEN +15 | ? | +0.12 | ? | ? | ? | ? | ? | ? | +82.1 / +67.5 | 0.16 | — |
| 09-04 | 10:09 | SELL | 24,066 | 25 | 2.75 | 4.01 | DEEP | -25 | 8 | TAKEN -25 | TAKEN -25 | ? | +0.38 | ? | ? | ? | ? | ? | ? | -93.1 / +217.9 | 0.17 | — |
| 09-04 | 11:42 | SELL | 24,110 | 10 | 2.01 | 2.08 | shallow | +43 | 60 | TAKEN +43 | SHALLOW | ? | -0.45 | ? | ? | ? | ? | ? | ? | -46.2 / +31.7 | 0.07 | — |
| 09-07 | 09:30 | BUY | 23,938 | 14 | 3.02 | 4.91 | DEEP | -14 | 17 | TAKEN -14 | TAKEN -14 | ? | +0.77 | ? | ? | ? | ? | ? | ? | ? | 0.10 | — |
| 09-07 | 11:21 | BUY | 23,896 | 15 | 2.19 | 2.26 | shallow | -15 | 0 | TAKEN -15 | SHALLOW | ? | +0.47 | ? | ? | ? | ? | ? | ? | -48.3 / +96.1 | 0.11 | — |
| 09-07 | 13:00 | BUY | 23,877 | 16 | 2.04 | 2.11 | shallow | -1 | 46 | SKIP | SKIP | ? | +0.77 | ? | ? | ? | ? | ? | ? | +0.9 / +19.6 | 0.11 | — |
| 09-08 | 09:33 | BUY | 23,793 | 22 | 2.14 | 2.28 | shallow | -22 | 7 | TAKEN -22 | SHALLOW | ? | +0.24 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 09-08 | 09:48 | BUY | 23,792 | 23 | 2.35 | 2.45 | DEEP | -23 | 4 | TAKEN -23 | TAKEN -23 | ? | +0.35 | ? | ? | ? | ? | ? | ? | ? | 0.16 | — |
| 09-08 | 10:06 | BUY | 23,785 | 20 | 2.53 | 2.78 | DEEP | -20 | 40 | TAKEN +16 | TAKEN +16 | ? | +0.41 | ? | ? | ? | ? | ? | ? | ? | 0.14 | — |
| 09-08 | 10:21 | SELL | 23,801 | 24 | 3.83 | 4.47 | DEEP | +47 | 76 | TAKEN +19 | TAKEN +41 | ? | +0.40 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 09-08 | 10:45 | BUY | 23,782 | 17 | 2.17 | 2.25 | shallow | -17 | 13 | TAKEN -17 | HOLD-THROUGH | ? | +0.31 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 09-08 | 11:06 | BUY | 23,777 | 12 | 2.11 | 2.15 | shallow | -12 | 12 | IN TRADE | HOLD-THROUGH | ? | +0.25 | ? | ? | ? | ? | ? | ? | ? | 0.08 | — |
| 09-08 | 12:27 | BUY | 23,760 | 24 | 3.12 | 3.62 | DEEP | -24 | 23 | TAKEN -24 | TAKEN -24 | ? | +0.73 | ? | ? | ? | ? | ? | ? | ? | 0.16 | — |
| 09-08 | 14:03 | BUY | 23,752 | 26 | 2.70 | 2.87 | DEEP | +2 | 12 | TAKEN +2 | TAKEN +2 | ? | +0.21 | ? | ? | ? | ? | ? | ? | ? | 0.18 | — |
| 09-09 | 09:36 | BUY | 23,635 | 29 | 2.75 | 2.75 | DEEP | -29 | 10 | TAKEN -14 | TAKEN -14 | ? | +1.06 | ? | ? | ? | ? | ? | ? | ? | 0.20 | — |
| 09-09 | 09:45 | SELL | 23,621 | 24 | 3.20 | 3.76 | DEEP | -24 | 45 | TAKEN +24 | TAKEN +24 | ? | +1.29 | ? | ? | ? | ? | ? | ? | ? | 0.16 | — |
| 09-09 | 10:12 | BUY | 23,597 | 21 | 3.35 | 4.74 | DEEP | +2 | 76 | TAKEN +30 | TAKEN +30 | ? | +1.68 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 09-09 | 10:33 | SELL | 23,628 | 34 | 2.58 | 3.03 | DEEP | -34 | 52 | TAKEN +23 | TAKEN -34 | ? | +0.87 | ? | ? | ? | ? | ? | ? | ? | 0.24 | — |
| 09-09 | 12:24 | BUY | 23,605 | 29 | 2.30 | 2.47 | shallow | -6 | 69 | TAKEN +45 | HOLD-THROUGH | ? | +0.46 | ? | ? | ? | ? | ? | ? | -32.7 / +65.2 | 0.20 | — |
| 09-09 | 13:09 | SELL | 23,650 | 20 | 2.02 | 2.05 | shallow | -20 | 10 | TAKEN -20 | SHALLOW | ? | +0.24 | ? | ? | ? | ? | ? | ? | +0.1 / -0.7 | 0.14 | — |
| 09-10 | 09:27 | BUY | 23,539 | 25 | 2.82 | 3.47 | DEEP | -25 | 1 | TAKEN -25 | TAKEN -25 | ? | -0.08 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 09-10 | 09:48 | BUY | 23,537 | 30 | 2.87 | 3.19 | DEEP | -30 | 18 | TAKEN -17 | TAKEN -30 | ? | -0.12 | ? | ? | ? | ? | ? | ? | ? | 0.21 | — |
| 09-10 | 09:57 | SELL | 23,520 | 34 | 2.21 | 2.31 | shallow | -34 | 19 | TAKEN -7 | HOLD-THROUGH | ? | -0.10 | ? | ? | ? | ? | ? | ? | -7.2 / +13.5 | 0.24 | — |
| 09-10 | 10:15 | BUY | 23,527 | 26 | 2.95 | 3.09 | DEEP | -26 | 40 | TAKEN -4 | TAKEN +9 | ? | +0.01 | ? | ? | ? | ? | ? | ? | -26.3 / +41.2 | 0.18 | — |
| 09-10 | 10:51 | SELL | 23,523 | 32 | 2.28 | 2.29 | shallow | -32 | 17 | TAKEN -0 | HOLD-THROUGH | ? | -0.03 | ? | ? | ? | ? | ? | ? | -0.2 / -2.5 | 0.22 | — |
| 09-10 | 11:00 | BUY | 23,524 | 17 | 2.41 | 2.49 | DEEP | -17 | 43 | TAKEN +12 | IN TRADE | ? | -0.02 | ? | ? | ? | ? | ? | ? | -21.7 / +25.2 | 0.12 | — |
| 09-10 | 11:18 | SELL | 23,536 | 24 | 2.69 | 2.78 | DEEP | -24 | 21 | TAKEN -24 | TAKEN -24 | ? | -0.02 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 09-10 | 12:30 | SELL | 23,549 | 18 | 2.63 | 2.83 | DEEP | +89 | 92 | TAKEN +13 | TAKEN +89 | ? | -0.01 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 09-10 | 13:12 | BUY | 23,536 | 30 | 2.20 | 2.26 | shallow | -30 | 9 | TAKEN -30 | HOLD-THROUGH | ? | -0.36 | ? | ? | ? | ? | ? | ? | -1.3 / +4.6 | 0.20 | — |
| 09-10 | 13:36 | BUY | 23,523 | 16 | 2.18 | 2.21 | shallow | -16 | 7 | TAKEN -16 | HOLD-THROUGH | ? | -0.04 | ? | ? | ? | ? | ? | ? | -10.7 / +7.9 | 0.11 | — |
| 09-10 | 14:27 | BUY | 23,500 | 17 | 2.81 | 3.15 | DEEP | -17 | 2 | TAKEN -17 | HOLD-THROUGH | ? | +0.24 | ? | ? | ? | ? | ? | ? | -11.3 / +3.3 | 0.12 | — |
| 09-11 | 09:33 | BUY | 23,322 | 17 | 5.48 | 5.12 | DEEP | -17 | 8 | TAKEN -16 | TAKEN -16 | ? | -0.23 | ? | ? | ? | ? | ? | ? | +92.2 / +70.6 | 0.11 | — |
| 09-11 | 09:39 | SELL | 23,305 | 24 | 6.79 | 7.71 | DEEP | -24 | 5 | TAKEN -8 | TAKEN -8 | ? | -0.42 | ? | ? | ? | ? | ? | ? | +84.3 / +114.0 | 0.17 | — |
| 09-11 | 09:54 | BUY | 23,313 | 13 | 5.25 | 5.91 | DEEP | +167 | 204 | TAKEN +160 | TAKEN +160 | ? | -0.45 | ? | ? | ? | ? | ? | ? | +13.1 / +112.1 | 0.09 | — |
| 09-11 | 10:03 | BUY | 23,331 | 26 | 2.96 | 2.92 | DEEP | +149 | 187 | IN TRADE | IN TRADE | ? | -0.41 | ? | ? | ? | ? | ? | ? | +57.6 / -20.3 | 0.17 | — |
| 09-11 | 10:27 | SELL | 23,340 | 31 | 3.50 | 4.50 | DEEP | -31 | 7 | HOLD-THROUGH | HOLD-THROUGH | ? | -0.04 | ? | ? | ? | ? | ? | ? | -130.6 / +211.8 | 0.21 | — |
| 09-11 | 10:48 | SELL | 23,351 | 29 | 3.15 | 3.37 | DEEP | -29 | 11 | HOLD-THROUGH | HOLD-THROUGH | ? | -0.15 | ? | ? | ? | ? | ? | ? | -0.3 / +34.3 | 0.20 | — |
| 09-11 | 11:48 | SELL | 23,418 | 22 | 2.05 | 2.10 | shallow | -22 | 48 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.69 | ? | ? | ? | ? | ? | ? | -78.1 / +159.2 | 0.15 | — |
| 09-11 | 14:06 | SELL | 23,473 | 44 | 2.66 | 2.93 | DEEP | -7 | 8 | SKIP | SKIP | ? | -0.78 | ? | ? | ? | ? | ? | ? | -96.3 / +53.9 | 0.30 | — |
| 09-11 | 14:36 | SELL | 23,486 | 24 | 2.19 | 2.23 | shallow | +5 | 6 | SKIP | SKIP | ? | -0.31 | ? | ? | ? | ? | ? | ? | -3.9 / +14.3 | 0.17 | — |
| 09-15 | 10:09 | BUY | 23,434 | 33 | 2.52 | 3.09 | DEEP | -33 | 10 | TAKEN -33 | TAKEN -33 | ? | +0.70 | ? | ? | ? | ? | ? | ? | ? | 0.22 | — |
| 09-15 | 10:57 | BUY | 23,374 | 18 | 2.11 | 2.15 | shallow | -18 | 15 | TAKEN -18 | SHALLOW | ? | -0.04 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 09-15 | 14:36 | BUY | 23,250 | 19 | 1.90 | 1.97 | shallow | -19 | 12 | SKIP | SKIP | ? | +0.54 | ? | ? | ? | ? | ? | ? | -157.6 / +116.4 | 0.13 | — |
| 09-16 | 09:48 | BUY | 23,251 | 53 | 1.98 | 2.32 | shallow | +12 | 95 | TAKEN +59 | SHALLOW | ? | -0.15 | ? | ? | ? | ? | ? | ? | ? | 0.32 | — |
| 09-16 | 13:12 | SELL | 23,310 | 36 | 2.22 | 2.30 | shallow | +48 | 60 | TAKEN +48 | SHALLOW | ? | +0.15 | ? | ? | ? | ? | ? | ? | -5.0 / +9.6 | 0.21 | — |
| 09-17 | 09:27 | BUY | 23,292 | 25 | 2.17 | 2.24 | shallow | -25 | 53 | TAKEN +8 | SHALLOW | ? | +0.10 | ? | ? | ? | ? | ? | ? | ? | 0.15 | — |
| 09-17 | 09:39 | SELL | 23,300 | 45 | 2.06 | 2.55 | shallow | -45 | 34 | TAKEN -5 | SHALLOW | ? | +0.33 | ? | ? | ? | ? | ? | ? | ? | 0.27 | — |
| 09-17 | 09:48 | BUY | 23,305 | 39 | 2.01 | 2.05 | shallow | -39 | 69 | TAKEN +38 | SHALLOW | ? | +0.30 | ? | ? | ? | ? | ? | ? | -16.7 / +32.5 | 0.24 | — |
| 09-17 | 10:18 | SELL | 23,343 | 31 | 2.41 | 2.64 | DEEP | -31 | 98 | TAKEN -31 | TAKEN -31 | ? | -0.25 | ? | ? | ? | ? | ? | ? | -34.1 / +47.4 | 0.19 | — |
| 09-17 | 11:12 | BUY | 23,265 | 20 | 2.31 | 2.44 | shallow | +46 | 153 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.32 | ? | ? | ? | ? | ? | ? | ? | 0.12 | — |
| 09-17 | 12:30 | SELL | 23,386 | 32 | 2.36 | 2.68 | DEEP | +74 | 104 | TAKEN +74 | TAKEN +74 | ? | -0.53 | ? | ? | ? | ? | ? | ? | -28.2 / +67.3 | 0.20 | — |
| 09-18 | 09:36 | BUY | 23,341 | 29 | 2.32 | 2.76 | shallow | +54 | 79 | TAKEN +10 | SHALLOW | ? | +0.33 | ? | ? | ? | ? | ? | ? | ? | 0.17 | — |
| 09-18 | 11:09 | BUY | 23,330 | 15 | 2.27 | 2.29 | shallow | -15 | 5 | IN TRADE | SHALLOW | ? | -0.00 | ? | ? | ? | ? | ? | ? | ? | 0.09 | — |
| 09-18 | 12:48 | SELL | 23,351 | 18 | 2.10 | 2.14 | shallow | -18 | 0 | TAKEN -18 | SHALLOW | ? | +0.06 | ? | ? | ? | ? | ? | ? | ? | 0.11 | — |
| 09-18 | 14:12 | SELL | 23,365 | 22 | 2.58 | 2.91 | DEEP | -22 | 0 | TAKEN -22 | TAKEN -22 | ? | +0.00 | ? | ? | ? | ? | ? | ? | ? | 0.13 | — |
| 09-18 | 14:36 | SELL | 23,390 | 20 | 2.60 | 3.29 | DEEP | -20 | 10 | TAKEN -20 | TAKEN -20 | ? | -0.15 | ? | ? | ? | ? | ? | ? | -23.6 / +18.6 | 0.12 | — |
| 09-21 | 09:30 | SELL | 23,401 | 14 | 2.98 | 5.82 | DEEP | -14 | 0 | TAKEN -14 | TAKEN -14 | ? | +0.08 | ? | ? | ? | ? | ? | ? | ? | 0.08 | — |
| 09-21 | 10:03 | SELL | 23,389 | 31 | 2.70 | 2.88 | DEEP | -31 | 14 | TAKEN -7 | TAKEN -8 | ? | -0.02 | ? | ? | ? | ? | ? | ? | ? | 0.19 | — |
| 09-21 | 10:09 | BUY | 23,396 | 14 | 2.13 | 2.26 | shallow | -14 | 9 | TAKEN -14 | HOLD-THROUGH | ? | -0.01 | ? | ? | ? | ? | ? | ? | ? | 0.09 | — |
| 09-21 | 10:45 | BUY | 23,398 | 22 | 2.50 | 2.61 | DEEP | +54 | 78 | TAKEN +26 | TAKEN +26 | ? | +0.03 | ? | ? | ? | ? | ? | ? | ? | 0.14 | — |
| 09-21 | 12:06 | SELL | 23,424 | 16 | 2.63 | 2.88 | DEEP | -16 | 19 | TAKEN -16 | TAKEN -16 | ? | -0.17 | ? | ? | ? | ? | ? | ? | ? | 0.10 | — |
| 09-22 | 09:33 | SELL | 23,440 | 20 | 4.07 | 4.39 | DEEP | -20 | 0 | TAKEN -20 | TAKEN -20 | ? | -0.08 | ? | ? | ? | ? | ? | ? | +170.3 / +143.6 | 0.13 | — |
| 09-22 | 09:39 | BUY | 23,462 | 26 | 6.31 | 5.81 | DEEP | -26 | 13 | TAKEN -4 | TAKEN -4 | ? | -0.08 | ? | ? | ? | ? | ? | ? | +206.2 / +211.6 | 0.16 | — |
| 09-22 | 09:57 | SELL | 23,458 | 17 | 3.04 | 4.98 | DEEP | +94 | 172 | TAKEN +122 | TAKEN +122 | ? | -0.05 | ? | ? | ? | ? | ? | ? | +104.2 / +181.9 | 0.10 | — |
| 09-22 | 11:12 | BUY | 23,410 | 40 | 3.04 | 4.57 | DEEP | -40 | 7 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.05 | ? | ? | ? | ? | ? | ? | -451.1 / +322.7 | 0.25 | — |
| 09-22 | 12:03 | BUY | 23,369 | 18 | 2.10 | 2.19 | shallow | -18 | 18 | HOLD-THROUGH | HOLD-THROUGH | ? | +0.08 | ? | ? | ? | ? | ? | ? | -100.4 / +127.8 | 0.11 | — |
| 09-22 | 14:09 | BUY | 23,336 | 50 | 2.39 | 2.52 | DEEP | +28 | 88 | SKIP | SKIP | ? | +0.38 | ? | ? | ? | ? | ? | ? | -136.4 / +42.8 | 0.31 | — |
| 09-23 | 09:57 | BUY | 23,404 | 32 | 3.13 | 3.43 | DEEP | +37 | 81 | TAKEN +13 | TAKEN +37 | ? | -0.05 | ? | ? | ? | ? | ? | ? | +2.5 / +9.0 | 0.20 | — |
| 09-23 | 10:15 | BUY | 23,419 | 38 | 2.16 | 2.23 | shallow | +22 | 65 | IN TRADE | IN TRADE | ? | +0.12 | ? | ? | ? | ? | ? | ? | +0.4 / +8.6 | 0.24 | — |
| 09-23 | 10:24 | SELL | 23,417 | 15 | 2.23 | 2.31 | shallow | -15 | 0 | TAKEN -15 | HOLD-THROUGH | ? | +0.00 | ? | ? | ? | ? | ? | ? | -19.3 / +28.6 | 0.10 | — |
| 09-23 | 11:15 | SELL | 23,437 | 18 | 2.18 | 2.24 | shallow | -18 | 6 | TAKEN -18 | HOLD-THROUGH | ? | -0.01 | ? | ? | ? | ? | ? | ? | -28.5 / +57.2 | 0.11 | — |
| 09-23 | 12:24 | SELL | 23,464 | 21 | 2.09 | 2.23 | shallow | +23 | 32 | SKIP | HOLD-THROUGH | ? | -0.64 | ? | ? | ? | ? | ? | ? | -33.4 / +36.7 | 0.13 | — |
| 09-24 | 09:57 | BUY | 23,242 | 21 | 2.28 | 2.43 | shallow | -21 | 18 | TAKEN -21 | SHALLOW | ? | +0.31 | ? | ? | ? | ? | ? | ? | -0.7 / +70.7 | 0.13 | — |
| 09-24 | 10:30 | BUY | 23,244 | 33 | 2.38 | 2.50 | DEEP | -33 | 21 | TAKEN -33 | TAKEN -33 | ? | -0.15 | ? | ? | ? | ? | ? | ? | -4.3 / +35.4 | 0.21 | — |
| 09-24 | 12:00 | BUY | 23,228 | 25 | 2.49 | 2.64 | DEEP | -25 | 7 | TAKEN -25 | TAKEN -25 | ? | -0.06 | ? | ? | ? | ? | ? | ? | -7.3 / +10.8 | 0.16 | — |
| 09-24 | 13:00 | BUY | 23,205 | 18 | 2.38 | 2.44 | DEEP | -18 | 14 | TAKEN -18 | TAKEN -18 | ? | -0.32 | ? | ? | ? | ? | ? | ? | -2.1 / +27.1 | 0.11 | — |
| 09-24 | 13:30 | BUY | 23,175 | 22 | 2.93 | 3.37 | DEEP | -22 | 12 | SKIP | SKIP | ? | -0.23 | ? | ? | ? | ? | ? | ? | -25.3 / +19.2 | 0.14 | — |
| 09-24 | 14:00 | BUY | 23,102 | 46 | 3.03 | 3.32 | DEEP | +14 | 42 | SKIP | SKIP | ? | +0.20 | ? | ? | ? | ? | ? | ? | -16.2 / +66.2 | 0.29 | — |
| 09-24 | 14:30 | BUY | 23,085 | 25 | 2.21 | 2.31 | shallow | +32 | 59 | SKIP | SKIP | ? | +0.10 | ? | ? | ? | ? | ? | ? | +8.8 / +22.8 | 0.16 | — |
| 09-25 | 09:33 | SELL | 23,141 | 24 | 3.02 | 3.67 | DEEP | -24 | 83 | TAKEN +31 | TAKEN -24 | ? | -0.41 | ? | ? | ? | ? | ? | ? | +38.6 / +75.9 | 0.14 | no mark at it |
| 09-25 | 09:54 | BUY | 23,110 | 34 | 2.21 | 2.60 | shallow | -34 | 40 | TAKEN -34 | HOLD-THROUGH | ? | -0.42 | ? | ? | ? | ? | ? | ? | -22.1 / +95.8 | 0.20 | no mark at it |
| 09-25 | 13:00 | BUY | 23,086 | 28 | 3.32 | 3.57 | DEEP | +93 | 156 | TAKEN +105 | HOLD-THROUGH | ? | +0.15 | ? | ? | ? | ? | ? | ? | -50.6 / +24.7 | 0.17 | in 23100CE long |
| 09-25 | 14:39 | SELL | 23,191 | 18 | 2.08 | 2.12 | shallow | +12 | 24 | SKIP | SHALLOW | ? | -0.61 | ? | ? | ? | ? | ? | ? | -8.9 / +11.7 | 0.11 | no mark at it |
| 09-28 | 09:48 | BUY | 22,924 | 34 | 2.14 | 2.54 | shallow | -34 | 6 | TAKEN -34 | SHALLOW | ? | -1.17 | ? | ? | ? | ? | ? | ? | -7.2 / +199.1 | 0.20 | in 23000PE long |
| 09-28 | 14:45 | BUY | 22,814 | 22 | 2.14 | 2.21 | shallow | +8 | 22 | SKIP | SKIP | ? | -1.81 | ? | ? | ? | ? | ? | ? | -66.4 / +84.6 | 0.12 | no mark at it |
| 09-29 | 09:39 | BUY | 22,630 | 52 | 2.20 | 2.96 | shallow | +51 | 134 | TAKEN +99 | SHALLOW | ? | -3.03 | ? | ? | ? | ? | ? | ? | -133.0 / +274.2 | 0.28 | no mark at it |
| 09-29 | 12:18 | SELL | 22,729 | 36 | 2.22 | 2.35 | shallow | +48 | 98 | TAKEN +48 | SHALLOW | ? | -1.60 | ? | ? | ? | ? | ? | ? | -157.8 / +250.5 | 0.19 | no mark at it |
| 09-30 | 09:30 | SELL | 22,845 | 25 | 2.69 | 3.09 | DEEP | -25 | 30 | TAKEN -8 | TAKEN -8 | -33 | +1.17 | +260 | 210 / 684 | +156 | ? | no | ? | +5.0 / +37.6 | 0.13 | no mark at it |
| 09-30 | 09:48 | SELL | 22,828 | 32 | 2.02 | 1.97 | shallow | -32 | 13 | IN TRADE | IN TRADE | -27 | +1.61 | -71 | 187 / 577 | +89 | +59 | yes | ? | +7.1 / +4.6 | 0.17 | no mark at it |
| 09-30 | 09:54 | BUY | 22,853 | 38 | 2.77 | 2.90 | DEEP | -38 | 44 | TAKEN +27 | TAKEN +27 | +63 | +1.26 | +270 | 171 / 608 | +93 | +49 | no | ? | +7.9 / +52.0 | 0.20 | took it 10:10 22750CE long |
| 09-30 | 10:27 | SELL | 22,880 | 17 | 3.34 | 3.82 | DEEP | -17 | 103 | TAKEN -17 | TAKEN -17 | -120 | +0.13 | +189 | 162 / 429 | +136 | +387 | no | ? | -37.4 / +62.4 | 0.09 | in 22750CE long |
| 09-30 | 10:48 | BUY | 22,823 | 14 | 2.13 | 2.24 | shallow | -14 | 12 | HOLD-THROUGH | HOLD-THROUGH | +22 | +0.30 | +161 | 290 / 451 | +186 | +764 | yes | ? | -41.9 / +62.1 | 0.07 | in 22750CE long |
| 09-30 | 11:27 | BUY | 22,820 | 43 | 2.94 | 3.05 | DEEP | -43 | 116 | HOLD-THROUGH | HOLD-THROUGH | +82 | +0.46 | -27 | 51 / 255 | -9 | +627 | yes | ? | -18.4 / +29.4 | 0.22 | no mark at it |
| 09-30 | 13:03 | SELL | 22,905 | 30 | 3.31 | 3.54 | DEEP | +177 | 211 | TAKEN +186 | TAKEN +186 | -2943 | -0.31 | +150 | 156 / 542 | +84 | +1086 | yes | ? | -56.2 / +52.0 | 0.16 | no mark at it |
| 09-30 | 14:45 | BUY | 22,719 | 25 | 2.85 | 3.08 | DEEP | +9 | 27 | SKIP | SKIP | +116 | +1.02 | +30 | 374 / 862 | -44 | +972 | yes | ? | -88.2 / +92.7 | 0.13 | no mark at it |
| 10-01 | 09:27 | BUY | 22,644 | 38 | 3.11 | 4.49 | DEEP | -38 | 58 | TAKEN +13 | TAKEN +13 | -8 | +0.04 | -56 | 147 / 1018 | +147 | ? | yes | ? | +6.2 / +22.4 | 0.19 | no mark at it |
| 10-01 | 10:12 | SELL | 22,657 | 46 | 3.57 | 5.00 | DEEP | +173 | 336 | TAKEN +202 | TAKEN +202 | -161 | +0.48 | +322 | 113 / 842 | +99 | -300 | no | ? | +0.7 / +61.3 | 0.23 | no mark at it |
| 10-01 | 10:39 | SELL | 22,669 | 29 | 2.62 | 2.70 | DEEP | +186 | 348 | IN TRADE | IN TRADE | -54 | +0.41 | +12 | 31 / 224 | +25 | -291 | no | ? | -4.6 / +10.9 | 0.15 | no mark at it |
| 10-01 | 13:00 | BUY | 22,455 | 80 | 2.36 | 2.72 | DEEP | -80 | 38 | SKIP | SKIP | +657 | +2.01 | -257 | 33 / 1989 | +33 | +1599 | yes | ? | -128.8 / +140.1 | 0.40 | no mark at it |
| 10-05 | 09:51 | SELL | 22,712 | 17 | 2.63 | 2.99 | DEEP | +93 | 202 | TAKEN +93 | TAKEN +93 | -12 | +0.26 | +191 | 403 / 663 | +167 | +672 | yes | ? | -63.2 / +312.5 | 0.08 | no mark at it |
| 10-05 | 10:30 | BUY | 22,652 | 62 | 3.02 | 3.69 | DEEP | -62 | 3 | HOLD-THROUGH | HOLD-THROUGH | +200 | +0.19 | +1069 | 147 / 1735 | +147 | +344 | no | ? | -69.8 / +49.3 | 0.28 | no mark at it |
| 10-05 | 10:57 | BUY | 22,618 | 44 | 2.76 | 2.96 | DEEP | -44 | 2 | HOLD-THROUGH | HOLD-THROUGH | +153 | +0.17 | +247 | 228 / 775 | +78 | +657 | yes | ? | -6.6 / +71.8 | 0.20 | no mark at it |
| 10-05 | 11:27 | BUY | 22,615 | 50 | 2.73 | 2.83 | DEEP | -50 | 25 | HOLD-THROUGH | HOLD-THROUGH | +129 | +0.22 | +69 | 111 / 371 | +67 | +245 | no | ? | -10.5 / +9.8 | 0.23 | no mark at it |
| 10-05 | 11:54 | BUY | 22,585 | 28 | 2.68 | 2.80 | DEEP | -28 | 8 | HOLD-THROUGH | HOLD-THROUGH | +79 | +0.10 | +65 | 123 / 467 | +21 | -32 | no | ? | -34.4 / +34.9 | 0.13 | no mark at it |
| 10-05 | 12:27 | BUY | 22,576 | 66 | 3.01 | 3.28 | DEEP | +43 | 109 | HOLD-THROUGH | HOLD-THROUGH | +173 | +0.09 | +357 | 148 / 825 | +6 | +579 | no | ? | -36.1 / +86.1 | 0.30 | no mark at it |
| 10-06 | 09:42 | SELL | 22,689 | 24 | 2.33 | 2.88 | shallow | -24 | 0 | TAKEN -24 | SHALLOW | +73 | -0.07 | +28 | 174 / 428 | +126 | +44 | yes | ? | +67.6 / +395.2 | 0.11 | in 22600CE short |
| 10-06 | 10:03 | SELL | 22,730 | 31 | 1.94 | 2.34 | shallow | -31 | 38 | TAKEN -31 | SHALLOW | -348 | -0.25 | -189 | 108 / 1193 | +108 | +326 | yes | ? | -134.0 / +168.6 | 0.14 | took it 10:03 22650PE long |
| 10-06 | 12:54 | SELL | 22,804 | 26 | 2.04 | 2.13 | shallow | +38 | 42 | SKIP | SKIP | -70 | -0.20 | +34 | 198 / 534 | +138 | +815 | yes | ? | -47.9 / +97.5 | 0.12 | in 22650PE long |
| 10-07 | 09:27 | BUY | 22,680 | 18 | 3.25 | 5.08 | DEEP | -18 | 16 | TAKEN -9 | TAKEN -9 | +152 | +0.13 | +21 | 263 / 751 | +61 | ? | yes | ? | +12.9 / +19.5 | 0.09 | — |
| 10-07 | 09:33 | SELL | 22,671 | 25 | 4.28 | 4.95 | DEEP | -25 | 50 | TAKEN -9 | TAKEN -9 | -77 | +0.15 | +77 | 25 / 311 | +13 | -718 | yes | ? | +15.7 / +20.5 | 0.12 | — |
| 10-07 | 09:42 | BUY | 22,680 | 40 | 3.98 | 7.20 | DEEP | -40 | 5 | TAKEN -40 | TAKEN -40 | +151 | +0.21 | +333 | 254 / 1113 | +68 | -73 | no | ? | -17.5 / +13.2 | 0.20 | — |
| 10-07 | 10:09 | BUY | 22,678 | 56 | 4.80 | 5.15 | DEEP | -56 | 104 | TAKEN +23 | TAKEN +23 | -4 | +0.30 | +279 | 303 / 1343 | +303 | +374 | yes | ? | +13.1 / +28.9 | 0.28 | — |
| 10-07 | 10:15 | BUY | 22,706 | 58 | 2.24 | 2.25 | shallow | -58 | 76 | IN TRADE | IN TRADE | +346 | +0.24 | +297 | 138 / 401 | +138 | +592 | no | ? | -10.8 / +4.2 | 0.28 | — |
| 10-07 | 10:33 | SELL | 22,701 | 49 | 3.01 | 3.88 | DEEP | -49 | 26 | TAKEN -49 | TAKEN -49 | -100 | -0.01 | +706 | 384 / 898 | +328 | +425 | no | ? | -44.3 / +35.5 | 0.24 | — |
| 10-07 | 11:09 | SELL | 22,750 | 18 | 2.66 | 2.77 | DEEP | -18 | 34 | TAKEN -18 | TAKEN -18 | -28 | +0.04 | +100 | 152 / 228 | +130 | +433 | no | ? | -10.5 / +33.4 | 0.09 | — |
| 10-07 | 12:09 | SELL | 22,740 | 42 | 2.51 | 2.64 | DEEP | +95 | 148 | TAKEN +95 | TAKEN +95 | -46 | +0.03 | +355 | 105 / 433 | +105 | +88 | no | ? | -9.5 / +4.8 | 0.21 | — |
| 10-07 | 13:15 | BUY | 22,640 | 48 | 2.48 | 3.02 | DEEP | +5 | 83 | HOLD-THROUGH | HOLD-THROUGH | +87 | +0.32 | +432 | 58 / 2406 | +58 | +839 | no | ? | -25.9 / +43.7 | 0.23 | — |
| 10-08 | 09:30 | BUY | 22,560 | 38 | 3.23 | 4.18 | DEEP | -38 | 9 | TAKEN -38 | TAKEN -38 | -28 | +0.34 | -7 | 68 / 855 | +68 | ? | yes | ? | -18.4 / +43.8 | 0.18 | — |
| 10-08 | 09:48 | BUY | 22,522 | 34 | 2.88 | 3.47 | DEEP | -34 | 29 | TAKEN -34 | TAKEN -34 | +223 | +0.29 | +190 | 90 / 638 | +90 | +840 | yes | ? | -33.2 / +55.6 | 0.17 | — |
| 10-08 | 10:45 | BUY | 22,510 | 40 | 2.35 | 2.52 | DEEP | -40 | 5 | TAKEN -40 | TAKEN -40 | +101 | -0.02 | +176 | 246 / 560 | +206 | -108 | no | ? | -11.4 / +26.3 | 0.19 | — |
| 10-08 | 11:30 | BUY | 22,418 | 38 | 2.64 | 3.46 | DEEP | -38 | 10 | SKIP | SKIP | +31 | +0.20 | +371 | 143 / 1597 | +57 | +815 | yes | ? | -61.9 / +73.6 | 0.18 | — |
| 10-08 | 12:27 | BUY | 22,377 | 27 | 2.08 | 2.21 | shallow | -27 | 0 | SKIP | SKIP | -15 | -0.04 | +242 | 393 / 742 | +115 | +606 | yes | ? | -16.3 / +31.0 | 0.13 | — |
| 10-08 | 12:42 | BUY | 22,343 | 23 | 2.04 | 2.12 | shallow | -23 | 19 | SKIP | SKIP | +94 | +0.05 | +9 | 111 / 559 | +63 | +681 | yes | ? | +0.2 / +21.3 | 0.11 | — |
| 10-09 | 09:27 | BUY | 22,446 | 75 | 5.78 | 16.71 | DEEP | +185 | 219 | TAKEN +86 | TAKEN +194 | +80 | -0.08 | +203 | 24 / 1953 | +24 | ? | yes | ? | +57.8 / -16.9 | 0.34 | — |
| 10-09 | 10:15 | SELL | 22,532 | 48 | 1.94 | 2.06 | shallow | -48 | 6 | TAKEN -48 | HOLD-THROUGH | -146 | -0.19 | +212 | 332 / 828 | +122 | -658 | no | ? | -120.8 / +317.1 | 0.22 | — |
| 10-09 | 14:27 | SELL | 22,640 | 25 | 2.02 | 2.09 | shallow | +9 | 24 | SKIP | SKIP | -82 | +0.19 | +582 | 200 / 844 | +166 | +246 | no | ? | ? | 0.11 | — |
| 10-12 | 09:27 | BUY | 22,640 | 64 | 2.45 | 3.48 | DEEP | -64 | 6 | TAKEN -64 | TAKEN -64 | +19 | +0.01 | -61 | 37 / 753 | +37 | ? | yes | ? | +42.0 / +94.3 | 0.28 | — |
| 10-12 | 10:33 | BUY | 22,518 | 16 | 1.70 | 1.87 | shallow | -16 | 21 | TAKEN -16 | SHALLOW | +81 | +0.11 | +221 | 409 / 691 | +127 | +192 | no | ? | -111.1 / +159.4 | 0.07 | — |
| 10-12 | 11:21 | BUY | 22,436 | 26 | 2.01 | 2.18 | shallow | -26 | 18 | TAKEN -26 | SHALLOW | -47 | -0.07 | +274 | 107 / 656 | +47 | +610 | yes | ? | -73.7 / +65.4 | 0.11 | — |
| 10-13 | 10:18 | SELL | 22,638 | 37 | 1.86 | 2.03 | shallow | -37 | 74 | TAKEN -37 | SHALLOW | -278 | -1.40 | +233 | 214 / 841 | +214 | +1818 | no | ? | ? | 0.15 | — |
| 10-14 | 09:27 | SELL | 22,730 | 47 | 2.45 | 2.28 | DEEP | -47 | 20 | TAKEN -39 | TAKEN -39 | -453 | +0.81 | -427 | 62 / 1163 | -36 | ? | yes | ? | ? | 0.17 | — |
| 10-14 | 09:33 | BUY | 22,769 | 59 | 2.62 | 3.49 | DEEP | -59 | 26 | TAKEN -24 | TAKEN -24 | -9 | +0.62 | +898 | 245 / 1400 | +165 | +2682 | no | ? | ? | 0.22 | — |
| 10-14 | 09:51 | SELL | 22,745 | 50 | 3.56 | 3.93 | DEEP | +120 | 165 | TAKEN -5 | TAKEN -5 | +38 | +0.70 | +69 | 49 / 453 | +43 | -1199 | no | ? | ? | 0.18 | — |
| 10-14 | 10:27 | BUY | 22,750 | 40 | 2.52 | 2.61 | DEEP | -40 | 42 | TAKEN +0 | TAKEN +0 | -862 | +0.08 | +77 | 126 / 463 | +102 | +464 | yes | ? | ? | 0.15 | — |
| 10-14 | 10:45 | SELL | 22,750 | 33 | 2.46 | 2.52 | DEEP | -33 | 0 | TAKEN -33 | TAKEN -33 | -24 | -0.05 | +124 | 107 / 272 | +95 | -46 | no | ? | ? | 0.12 | — |
| 10-14 | 11:36 | BUY | 22,725 | 35 | 3.08 | 3.32 | DEEP | -35 | 52 | TAKEN -35 | TAKEN -35 | +160 | +0.08 | +322 | 324 / 494 | +228 | +402 | no | ? | ? | 0.13 | — |
| 10-14 | 13:24 | BUY | 22,613 | 33 | 2.82 | 3.09 | DEEP | +12 | 86 | TAKEN +12 | TAKEN +12 | +296 | +0.29 | +38 | 111 / 868 | +111 | +2526 | yes | ? | ? | 0.12 | — |
| 10-14 | 13:36 | BUY | 22,628 | 38 | 2.20 | 2.25 | shallow | -3 | 72 | IN TRADE | IN TRADE | +69 | +0.37 | +160 | 73 / 412 | +67 | -370 | no | ? | ? | 0.14 | — |
| 10-15 | 09:42 | SELL | 22,772 | 36 | 2.67 | 3.48 | DEEP | -36 | 7 | TAKEN -36 | TAKEN -36 | -107 | -0.56 | +181 | 158 / 959 | +112 | +799 | no | ? | ? | 0.13 | — |
| 10-15 | 10:51 | SELL | 22,955 | 24 | 1.70 | 1.76 | shallow | -24 | 41 | TAKEN -24 | SHALLOW | -474 | -0.12 | +44 | 197 / 718 | +83 | +506 | yes | ? | ? | 0.08 | — |
| 10-16 | 09:39 | BUY | 22,960 | 52 | 2.23 | 2.79 | shallow | +140 | 194 | TAKEN +140 | SHALLOW | -14 | +0.27 | +601 | 294 / 1315 | +294 | +994 | no | ? | +60.0 / +108.3 | 0.18 | — |
| 10-16 | 10:36 | SELL | 23,120 | 35 | 2.01 | 2.44 | shallow | +20 | 64 | HOLD-THROUGH | SHALLOW | +103 | -0.26 | +453 | 321 / 1431 | +321 | +1787 | yes | ? | -282.8 / +171.4 | 0.12 | — |
| 10-19 | 09:30 | BUY | 23,061 | 93 | 2.11 | 4.87 | shallow | -93 | 104 | TAKEN -93 | SHALLOW | +175 | -0.07 | +633 | 16 / 2139 | +16 | ? | no | ? | -183.1 / +92.8 | 0.31 | — |
| 10-19 | 12:24 | BUY | 22,960 | 31 | 2.33 | 2.50 | shallow | -31 | 9 | TAKEN -31 | SHALLOW | -86 | -0.04 | +30 | 176 / 732 | +70 | +773 | yes | ? | -216.9 / +427.5 | 0.11 | — |
| 10-19 | 13:39 | BUY | 22,915 | 30 | 2.08 | 2.17 | shallow | -30 | 6 | SKIP | SKIP | +268 | +0.08 | +240 | 195 / 632 | +117 | +1277 | yes | ? | -80.2 / +181.1 | 0.10 | — |
| 10-21 | 09:45 | SELL | 23,088 | 47 | 2.93 | 4.31 | DEEP | +384 | 426 | TAKEN +314 | TAKEN +314 | -280 | -1.60 | +296 | 99 / 1376 | +51 | +282 | no | 0 / 0 / 0 | +17.2 / +79.6 | 0.16 | no mark at it |
| 10-21 | 10:27 | BUY | 22,976 | 40 | 2.99 | 3.60 | DEEP | -40 | 49 | HOLD-THROUGH | HOLD-THROUGH | -71 | -1.19 | +258 | 64 / 1108 | +64 | +1262 | no | 0 / 0 / 0 | -55.4 / +66.4 | 0.13 | in 23000PE long |
| 10-21 | 12:30 | BUY | 22,774 | 63 | 2.63 | 2.79 | DEEP | -63 | 26 | SKIP | SKIP | +171 | +0.18 | -56 | 0 / 740 | +0 | +399 | yes | 0 / 0 / 0 | -120.6 / +94.2 | 0.21 | in 23000PE long |
| 10-21 | 12:54 | BUY | 22,795 | 53 | 2.10 | 2.12 | shallow | -53 | 5 | SKIP | SKIP | +349 | +0.08 | +76 | 23 / 240 | +23 | -76 | yes | 0 / 0 / 0 | +12.2 / +11.0 | 0.18 | in 23000PE long |
| 10-21 | 13:15 | BUY | 22,750 | 30 | 2.08 | 2.10 | shallow | -30 | 15 | SKIP | SKIP | +40 | -0.06 | +96 | 54 / 222 | +34 | +117 | no | 0 / 0 / 0 | -8.8 / +6.8 | 0.10 | no mark at it |
| 10-21 | 14:00 | BUY | 22,743 | 53 | 1.98 | 2.03 | shallow | -53 | 3 | SKIP | SKIP | -53 | -0.22 | -50 | 99 / 580 | +99 | -290 | yes | 2 / 0 / 0 | -9.0 / +17.0 | 0.18 | no mark at it |
| 10-22 | 09:27 | BUY | 22,608 | 46 | 4.60 | 6.63 | DEEP | +106 | 210 | TAKEN -21 | TAKEN -21 | -91 | +0.18 | -22 | 55 / 1356 | +55 | ? | yes | 0 / 0 / 0 | +12.1 / +16.7 | 0.15 | — |
| 10-22 | 09:33 | SELL | 22,587 | 61 | 5.83 | 6.49 | DEEP | -61 | 10 | TAKEN -17 | TAKEN -17 | -223 | +0.14 | -180 | 28 / 1090 | +28 | -1530 | yes | 2 / 2 / 0 | +2.9 / +14.4 | 0.19 | — |
| 10-22 | 09:36 | BUY | 22,604 | 39 | 3.99 | 4.39 | DEEP | +111 | 215 | TAKEN +13 | TAKEN +13 | +6 | -0.04 | +223 | 149 / 671 | +107 | +965 | no | 0 / 0 / 0 | -3.3 / +12.5 | 0.12 | — |
| 10-22 | 10:00 | SELL | 22,617 | 78 | 3.05 | 3.42 | DEEP | -78 | 21 | TAKEN -78 | TAKEN -78 | -1103 | +0.28 | -304 | 113 / 966 | +113 | +386 | yes | 3 / 3 / 0 | -2.3 / +39.8 | 0.25 | — |
| 10-22 | 10:42 | SELL | 22,735 | 58 | 2.31 | 2.54 | shallow | -58 | 35 | TAKEN -58 | SHALLOW | +410 | -0.40 | +335 | 0 / 1185 | +0 | +518 | yes | 3 / 0 / 0 | -30.6 / +36.8 | 0.18 | — |
| 10-22 | 11:18 | SELL | 22,767 | 52 | 2.16 | 2.28 | shallow | +53 | 166 | TAKEN +53 | SHALLOW | +16 | +0.20 | +36 | 0 / 856 | +0 | +563 | yes | 0 / 3 / 0 | -7.1 / +10.6 | 0.16 | — |
| 10-26 | 09:27 | BUY | 22,534 | 94 | 2.18 | 3.20 | shallow | +215 | 256 | TAKEN +141 | SHALLOW | +281 | -0.54 | +19 | 16 / 1569 | +16 | ? | yes | 0 / 0 / 0 | +42.9 / +27.5 | 0.29 | — |
| 10-26 | 10:36 | SELL | 22,675 | 115 | 2.10 | 2.44 | shallow | -74 | 97 | TAKEN -74 | SHALLOW | -197 | -1.94 | +859 | 120 / 1477 | +120 | +1618 | no | 0 / 2 / 0 | -234.3 / +193.9 | 0.36 | — |
| 10-27 | 09:27 | BUY | 22,752 | 77 | 2.94 | 2.58 | DEEP | -77 | 90 | TAKEN -20 | TAKEN -20 | ? | +0.05 | ? | ? | ? | ? | ? | 0 / 0 / 0 | +19.6 / +16.4 | 0.23 | — |
| 10-27 | 09:54 | SELL | 22,731 | 48 | 2.82 | 3.58 | DEEP | -48 | 1 | TAKEN -48 | TAKEN -48 | ? | -0.05 | ? | ? | ? | ? | ? | 0 / 2 / 0 | +85.4 / +195.1 | 0.14 | — |
| 10-27 | 10:06 | SELL | 22,776 | 48 | 2.82 | 3.44 | DEEP | -48 | 94 | TAKEN -48 | TAKEN -48 | ? | -0.71 | ? | ? | ? | ? | ? | 0 / 0 / 0 | -16.2 / +65.9 | 0.15 | — |
| 10-27 | 12:51 | SELL | 22,785 | 57 | 2.83 | 3.18 | DEEP | -3 | 150 | TAKEN +64 | TAKEN +112 | ? | -3.52 | ? | ? | ? | ? | ? | 4 / 0 / 0 | -162.9 / +108.2 | 0.17 | — |
| 10-27 | 13:33 | BUY | 22,721 | 51 | 2.22 | 2.26 | shallow | -51 | 0 | TAKEN -51 | HOLD-THROUGH | ? | -1.95 | ? | ? | ? | ? | ? | 0 / 0 / 0 | -48.6 / +41.2 | 0.15 | — |
| 10-27 | 14:18 | BUY | 22,673 | 38 | 2.56 | 2.82 | DEEP | +115 | 128 | TAKEN +115 | TAKEN +115 | ? | -1.84 | ? | ? | ? | ? | ? | 3 / 0 / 0 | -178.1 / +128.9 | 0.11 | — |
| 10-28 | 09:42 | BUY | 22,680 | 70 | 3.84 | 5.15 | DEEP | -70 | 50 | TAKEN +20 | TAKEN +20 | +366 | +3.42 | +167 | 243 / 1505 | +113 | +1263 | no | 0 / 0 / 0 | +22.8 / +66.3 | 0.21 | — |
| 10-28 | 09:54 | SELL | 22,700 | 30 | 2.86 | 3.28 | DEEP | -30 | 133 | TAKEN -30 | TAKEN -30 | -47 | +2.63 | +409 | 109 / 1153 | +87 | +1138 | no | 0 / 4 / 0 | -26.8 / +35.0 | 0.09 | — |
| 10-28 | 10:24 | BUY | 22,602 | 35 | 2.57 | 2.77 | DEEP | +179 | 274 | HOLD-THROUGH | HOLD-THROUGH | +98 | +1.30 | +38 | 317 / 808 | +137 | +1192 | no | 0 / 0 / 0 | -12.5 / +66.4 | 0.11 | — |
| 10-28 | 12:12 | SELL | 22,704 | 42 | 2.60 | 2.76 | DEEP | -42 | 14 | TAKEN -42 | TAKEN -42 | -11 | -0.22 | +872 | 411 / 1222 | +411 | +402 | no | 3 / 0 / 0 | -17.7 / +2.3 | 0.13 | — |
| 10-28 | 13:03 | SELL | 22,821 | 54 | 3.02 | 3.44 | DEEP | +40 | 86 | TAKEN +40 | TAKEN +40 | +99 | -0.81 | +374 | 48 / 1970 | +48 | +1629 | yes | 0 / 0 / 0 | -78.3 / +39.1 | 0.16 | — |
| 10-28 | 13:15 | SELL | 22,802 | 28 | 2.12 | 2.15 | shallow | -28 | 47 | IN TRADE | IN TRADE | +10 | -0.53 | +78 | 170 / 290 | +98 | +1775 | yes | 0 / 0 / 0 | +1.5 / -0.4 | 0.08 | — |
| 10-29 | 09:30 | SELL | 22,794 | 34 | 2.39 | 3.64 | DEEP | -34 | 3 | TAKEN -34 | TAKEN -34 | -336 | +0.27 | +10 | 141 / 680 | +141 | ? | yes | 0 / 3 / 0 | +7.3 / +15.7 | 0.10 | — |
| 10-29 | 09:42 | SELL | 22,812 | 30 | 2.15 | 2.75 | shallow | -30 | 26 | TAKEN -30 | SHALLOW | -142 | +0.63 | +49 | 108 / 839 | +68 | -317 | no | 0 / 0 / 0 | +1.0 / +9.8 | 0.09 | — |
| 10-29 | 10:48 | SELL | 22,937 | 28 | 2.05 | 2.49 | shallow | -28 | 65 | TAKEN -28 | SHALLOW | -1131 | -0.42 | +274 | 219 / 1298 | +131 | +1328 | yes | 0 / 1 / 0 | -97.9 / +128.5 | 0.08 | — |
| 10-29 | 14:39 | SELL | 23,033 | 22 | 2.07 | 2.15 | shallow | -22 | 7 | TAKEN -22 | SHALLOW | +76 | -0.31 | +352 | 336 / 640 | +262 | +804 | no | 2 / 1 / 0 | -25.3 / +34.1 | 0.07 | — |
| 10-30 | 09:33 | BUY | 23,048 | 68 | 3.62 | 3.93 | DEEP | -68 | 32 | TAKEN -28 | TAKEN -28 | +298 | +0.20 | -37 | 139 / 831 | +75 | ? | yes | 0 / 0 / 0 | +56.5 / +80.7 | 0.20 | — |
| 10-30 | 09:42 | SELL | 23,020 | 44 | 3.62 | 4.69 | DEEP | -44 | 9 | TAKEN -44 | TAKEN -44 | -222 | +0.26 | -154 | 57 / 528 | +49 | +372 | yes | 4 / 4 / 0 | +62.7 / +87.2 | 0.13 | — |
| 10-30 | 09:54 | SELL | 23,025 | 55 | 3.36 | 3.82 | DEEP | -55 | 70 | TAKEN +30 | TAKEN +30 | -149 | +0.12 | +275 | 90 / 601 | +60 | -6 | yes | 4 / 0 / 0 | +17.6 / -3.8 | 0.16 | — |
| 10-30 | 10:36 | BUY | 22,995 | 40 | 2.71 | 2.89 | DEEP | +99 | 178 | TAKEN +99 | TAKEN +99 | +145 | +0.01 | +61 | 155 / 557 | +141 | +767 | yes | 3 / 0 / 0 | -74.2 / +63.2 | 0.12 | — |
| 10-30 | 12:12 | SELL | 23,126 | 47 | 2.69 | 3.22 | DEEP | +32 | 76 | HOLD-THROUGH | HOLD-THROUGH | -163 | -0.55 | +746 | 27 / 1334 | +27 | +383 | no | 5 / 0 / 0 | -188.4 / +209.3 | 0.14 | — |
| 11-02 | 09:57 | SELL | 23,392 | 24 | 2.05 | 2.18 | shallow | -24 | 30 | TAKEN -24 | SHALLOW | -136 | -0.86 | +58 | 104 / 530 | +78 | +1154 | no | 14 / 0 / 0 | +44.3 / +319.8 | 0.07 | — |
| 11-02 | 13:18 | BUY | 23,315 | 55 | 2.47 | 2.59 | DEEP | -55 | 0 | TAKEN -55 | TAKEN -55 | +190 | +0.01 | +302 | 102 / 692 | +42 | +834 | yes | 2 / 0 / 0 | -128.7 / +109.0 | 0.17 | — |
| 11-02 | 13:42 | BUY | 23,294 | 42 | 2.33 | 2.42 | shallow | +68 | 96 | TAKEN +68 | SHALLOW | -244 | -0.20 | +406 | 120 / 696 | +102 | +545 | no | 0 / 0 / 0 | -23.1 / +21.7 | 0.13 | — |
| 11-03 | 09:39 | SELL | 23,656 | 19 | 1.83 | 1.93 | shallow | -19 | 19 | TAKEN -19 | SHALLOW | -141 | +0.04 | -73 | 218 / 567 | +114 | +1674 | yes | 0 / 0 / 0 | +73.4 / +347.4 | 0.06 | — |
| 11-03 | 10:42 | SELL | 23,688 | 28 | 2.08 | 2.28 | shallow | -28 | 28 | TAKEN -28 | SHALLOW | +65 | -0.24 | +669 | 159 / 1279 | +117 | +496 | no | 0 / 0 / 0 | -19.0 / +74.3 | 0.09 | — |
| 11-03 | 13:42 | SELL | 23,789 | 11 | 2.15 | 2.20 | shallow | +45 | 66 | SKIP | SKIP | -7 | -0.57 | +234 | 331 / 564 | +331 | +31 | no | 0 / 0 / 0 | -202.7 / +187.4 | 0.03 | — |
| 11-04 | 11:12 | BUY | 23,850 | 60 | 2.29 | 2.47 | shallow | -60 | 39 | TAKEN -60 | SHALLOW | -473 | -1.07 | +979 | 296 / 1273 | +290 | +378 | no | ? | -16.8 / +19.1 | 0.20 | — |
| 11-04 | 12:00 | BUY | 23,806 | 27 | 2.02 | 2.08 | shallow | -27 | 6 | TAKEN -27 | SHALLOW | -31 | -0.80 | +262 | 293 / 546 | +185 | +1142 | yes | ? | -4.2 / +32.4 | 0.09 | — |
| 11-04 | 12:21 | BUY | 23,792 | 42 | 2.30 | 2.39 | shallow | +183 | 196 | TAKEN +183 | SHALLOW | -264 | +0.47 | +312 | 259 / 754 | +221 | +1021 | yes | ? | -0.5 / +15.1 | 0.14 | — |
| 11-05 | 09:30 | SELL | 24,336 | 49 | 2.38 | 2.54 | DEEP | -49 | 6 | TAKEN -49 | TAKEN -49 | -419 | +0.94 | +174 | 165 / 2442 | +165 | ? | no | ? | +20.5 / +29.5 | 0.16 | — |
| 11-05 | 09:36 | BUY | 24,398 | 68 | 3.00 | 3.12 | DEEP | +175 | 244 | TAKEN +30 | TAKEN +30 | +594 | -0.59 | +405 | 399 / 1469 | +349 | -50 | no | ? | +21.6 / +9.2 | 0.22 | — |
| 11-05 | 09:57 | SELL | 24,428 | 42 | 2.49 | 2.91 | DEEP | -42 | 47 | TAKEN -42 | TAKEN -42 | +58 | -2.63 | -196 | 837 / 1828 | +259 | +954 | yes | ? | -33.7 / +94.9 | 0.14 | — |
| 11-05 | 12:30 | SELL | 24,470 | 20 | 2.30 | 2.34 | shallow | -20 | 8 | TAKEN -20 | SHALLOW | -102 | -0.11 | -6 | 101 / 292 | +25 | +610 | yes | ? | -14.7 / +19.5 | 0.06 | — |
| 11-05 | 13:51 | SELL | 24,615 | 27 | 2.92 | 3.15 | DEEP | +42 | 64 | SKIP | SKIP | -150 | -1.18 | +96 | 252 / 1274 | +12 | +782 | yes | ? | -97.5 / +76.3 | 0.09 | — |
| 11-05 | 14:09 | SELL | 24,616 | 13 | 2.35 | 2.41 | DEEP | +43 | 65 | SKIP | SKIP | -70 | -0.57 | -98 | 567 / 650 | -17 | -35 | yes | ? | +13.6 / +13.2 | 0.04 | — |
| 11-06 | 09:57 | SELL | 24,638 | 56 | 2.71 | 2.98 | DEEP | -56 | 18 | TAKEN -56 | TAKEN -56 | -142 | +1.00 | -32 | 133 / 1048 | +133 | +876 | yes | 0 / 0 / 0 | -95.1 / +158.3 | 0.18 | — |
| 11-06 | 10:33 | SELL | 24,680 | 51 | 2.32 | 2.42 | shallow | -51 | 103 | TAKEN -51 | SHALLOW | +135 | +0.05 | -120 | 82 / 712 | +78 | +1143 | yes | 0 / 0 / 0 | -49.4 / +40.3 | 0.17 | — |
| 11-06 | 13:27 | SELL | 24,764 | 32 | 1.96 | 2.00 | shallow | -32 | 8 | SKIP | SKIP | -284 | -0.72 | -124 | 429 / 518 | -69 | +580 | yes | 0 / 0 / 2 | -41.6 / +43.0 | 0.11 | — |
| 11-06 | 14:03 | SELL | 24,855 | 43 | 2.16 | 2.25 | shallow | -43 | 25 | SKIP | SKIP | -163 | +0.16 | +352 | 207 / 1140 | +165 | +348 | no | 0 / 0 / 0 | -86.7 / +97.0 | 0.14 | — |
| 11-09 | 10:45 | BUY | 24,888 | 45 | 2.88 | 4.34 | DEEP | +132 | 192 | TAKEN +132 | TAKEN +132 | +164 | +0.19 | +504 | 37 / 1558 | +37 | +554 | no | 0 / 0 / 0 | -141.7 / +111.7 | 0.13 | — |
| 11-09 | 11:42 | SELL | 25,004 | 76 | 3.00 | 3.78 | DEEP | -16 | 132 | HOLD-THROUGH | HOLD-THROUGH | +301 | +0.35 | +405 | 83 / 1847 | +73 | +1157 | yes | 0 / 0 / 0 | -228.6 / +66.8 | 0.23 | — |
| 11-11 | 09:48 | SELL | 25,433 | 26 | 2.19 | 2.35 | shallow | +220 | 225 | TAKEN +220 | SHALLOW | -129 | +2.18 | -163 | 344 / 903 | +90 | +955 | yes | 0 / 0 / 0 | -13.3 / +50.8 | 0.08 | — |
| 11-11 | 12:48 | BUY | 25,368 | 52 | 2.86 | 2.93 | DEEP | -52 | 5 | HOLD-THROUGH | TAKEN -52 | -102 | +0.71 | +185 | 186 / 553 | +166 | +1161 | no | 0 / 0 / 0 | -28.2 / +34.9 | 0.16 | — |
| 11-11 | 13:15 | BUY | 25,335 | 28 | 2.86 | 2.97 | DEEP | -28 | 10 | HOLD-THROUGH | TAKEN -28 | -158 | +0.64 | +297 | 284 / 641 | +202 | +430 | no | 0 / 0 / 0 | -7.4 / +7.9 | 0.09 | — |
| 11-11 | 13:42 | BUY | 25,275 | 25 | 3.29 | 3.46 | DEEP | -25 | 4 | HOLD-THROUGH | TAKEN -25 | -49 | +0.09 | +122 | 182 / 678 | +116 | +998 | no | 0 / 0 / 0 | -11.1 / +10.9 | 0.08 | — |
| 11-11 | 13:54 | BUY | 25,240 | 32 | 3.54 | 3.77 | DEEP | -27 | 94 | HOLD-THROUGH | TAKEN -27 | -108 | -0.10 | +368 | 259 / 696 | +141 | +840 | no | 0 / 0 / 0 | -2.5 / +14.3 | 0.10 | — |
| 11-11 | 14:00 | BUY | 25,289 | 50 | 2.68 | 2.77 | DEEP | -50 | 44 | HOLD-THROUGH | IN TRADE | +677 | -1.48 | -123 | 213 / 727 | -55 | +1101 | yes | 0 / 0 / 0 | +0.7 / +2.8 | 0.15 | — |
| 11-12 | 10:06 | SELL | 25,397 | 23 | 1.71 | 1.82 | shallow | +126 | 167 | TAKEN +126 | SHALLOW | -8 | +0.28 | +56 | 228 / 574 | +158 | +959 | yes | 0 / 0 / 0 | -19.0 / +81.5 | 0.07 | — |
| 11-12 | 12:18 | BUY | 25,268 | 32 | 2.29 | 2.41 | shallow | -32 | 15 | HOLD-THROUGH | SHALLOW | -139 | +0.57 | +223 | 145 / 681 | +41 | +819 | yes | 0 / 0 / 0 | -30.0 / +30.7 | 0.10 | — |
| 11-13 | 10:18 | SELL | 25,203 | 58 | 2.54 | 2.73 | DEEP | -58 | 1 | TAKEN -58 | TAKEN -58 | +45 | +0.14 | -32 | 133 / 504 | +77 | +330 | yes | 5 / 0 / 0 | -15.6 / +157.0 | 0.18 | — |
| 11-13 | 10:54 | SELL | 25,250 | 35 | 2.16 | 2.28 | shallow | +107 | 168 | TAKEN +107 | SHALLOW | -70 | +0.17 | -24 | 144 / 446 | +126 | +122 | yes | 0 / 5 / 2 | +14.0 / +12.8 | 0.11 | — |
