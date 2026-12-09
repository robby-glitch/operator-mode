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
