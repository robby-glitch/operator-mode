# UX-REVERSAL — why our Upstox ladder reverses the big bars

Written 11 Nov 2026, after close. Phase 1 of the v5 plan. A diagnosis of our own recorder.
No price outcome was read. No hit rate, no return. Nothing in the repo was changed.

- **Ours** = `data\tape\ux_NIFTY_<day>.jsonl`, built by `ladder.py` from `data\book\book_NIFTY_<day>.jsonl`.
- **Dext** = `data\dext\dext_NSE-61471_<day>.jsonl` (NIFTY NOV FUT, 1-min, per price, buy and sell). Lot 65.
- **Days**: 11 Nov, and the two sessions before it that have both files: 9 Nov and 6 Nov. 10 Nov has no record.
  27 Oct was run as an extra, because the brief names its day total.
- **Compared bars**: 5-min bars where our volume is within 3% of Dext's. 09:15 and 15:30+ left out.
- Tags: **[M]** measured from the files. **[I]** inferred.

---

## 0. The answer

| question | answer |
|---|---|
| Is the working hypothesis right? | **Half.** A big trade between two rows does flip a bar. But the ladder never uses the post-trade book, and judging a print against the book before it or after it gives almost the same result (§4). |
| What reverses the ordinary bars? | **A unit error.** The ladder gets its tick in paise (10.0), not rupees (0.1). Its "could this level have traded" limit is 5.5 points, not 0.055. It then books offers that sellers pulled and re-posted lower as BUY volume (and the mirror). |
| What reverses the two biggest bars? | **One small last print decides a whole volume step.** 11 Nov 12:11: 2,070 lots booked BUY off an 18-lot print inside a 4.5-point spread. 6 Nov 15:05: 4,400 lots booked SELL off an 11-lot print. |
| Fixable? | The unit error: **yes**, fully. The "one print decides" rule: **yes in part**, from the same feed. The side of a block that crosses between two rows: **no**. That is a hard limit of this feed. |

---

## 1. The classifier rule, in plain words (`ladder.attribute`, `ladder.side_of`, `ladder._march`)

For each pair of book rows (previous, current):

1. **V** = rise in the day's traded volume. V = 0: nothing is booked, even when the row shows a new last trade.
   Feed clock jumped more than 30 s: a gap, V goes to no side and the bar is marked partial.
2. **One price picks the side.** The current row's last traded price, against the **previous** row's best bid and ask:
   at or above the ask = BUY. At or below the bid = SELL. Between them: above the mid = BUY, below = SELL, on it = no side.
3. **Exact**: V equals the last trade's size. All of V at that price, that side.
4. **Reconstructed**: anything else. (A print exactly on the mid takes the side whose total shown size fell more; a tie is `unknown`.)
   - **First march.** Walk the attacked side of the previous book, best level first. A level whose shown size is smaller now is "eaten".
     A level that is no longer among the 5 shown counts as size 0, so all of it is "eaten". Booked at that level's price, on the print's side.
   - **Second march.** The same walk on the **other** side of the book, booked as the **opposite** aggressor.
   - Both walks stop at a level more than `tick × 0.55` past the last print.
   - **Hidden.** What is left of V is booked at the last print's price, on the last print's side.
5. The bar sums the fills. Delta = buy − sell. `exact` and `reconstructed` count rows. `hidden`, `unknown`, `unpriced` count lots.

Where the tick comes from: `server._ux_meta` → `upstox_instruments.lot_tick`. The dump gives `tick_size` in **paise**.
`reader.rupee_tick` knows this and divides by 100. The ladder path does not.
Every ux row says so: `"tick": 10.0, "tick_src": "given"` on 31 of 32 day files (23 Sep to 11 Nov). Only 22 Sep ran with 0.1. [M]
This was already found against GoCharting in `docs\reader\2-data-audit.md` §3f. It is still live.

Check that the replay is the live ladder: `ladder.Ladder(lot=65, tick=10.0)` over the book file gives the ux file's
volume and delta on 68 of 68, 46 of 46 and 64 of 64 bars. [M]

---

## 2. What the feed really sends (11 Nov, 20,561 row pairs) [M]

| kind of row | rows | lots that arrive in it |
|---|---|---|
| new last trade only (no volume step, same book) | 9,224 | 0 |
| volume step + new book, **no new last trade** | 4,580 | 21,056 |
| new last trade + volume step + new book | 3,214 | 37,683 |
| new book only | 3,159 | 0 |
| new last trade + volume step, same book | 322 | 4,943 |

| fact | 11 Nov | 9 Nov | 6 Nov |
|---|---|---|---|
| traded lots the feed ever showed as a print (sum of last-trade sizes) | 30% | 33% | 24% |
| lots in "exact" rows (step = last trade size) | 5% | 9% | 3% |
| lots booked "hidden" by the live ladder | 22% | 35% | 39% |
| lots unknown / unpriced | 542 / 0 | 29 / 0 | 132 / 0 |
| record starts | 10:00:57 | 11:54:56 | 10:16:58 |

So: the trade and its volume often come in different rows. Most volume is never shown as a print.
`oi-lab\flow\AUDIT.md` §4 said the same of its stream: a 1-second conflated snapshot, 61% of volume never tied to a print.

---

## 3. The mechanism

### Cause A — the paise tick lets the second march invent far-side volume

In a fall, sellers pull their offers and post them lower. The old offer levels leave the 5 shown levels.
The second march reads each vanished offer as traded and books it as **BUY**, up to 5.5 points above the last print.
Volume is conserved, so each such lot is taken off the SELL side. The delta moves by twice that.

How much, and where it sits ("far side" = second-march volume): [M]

| day | far-side lots | share of volume | its net | level had left the 5 shown | more than 1 pt past the last print |
|---|---|---|---|---|---|
| 11 Nov | 6,230 | 14% | +3,532 | 84% | 79% |
| 9 Nov | 2,018 | 7% | −62 | 73% | 80% |
| 6 Nov | 7,460 | 9% | +1,188 | 71% | 83% |
| 27 Oct | 4,176 | 12% | −2,948 | 91% | 85% |

What it does to the day total. `live − rupee tick` equals twice the far-side net, to within about 100 lots, on every day: [M]

| day | Dext | live ladder (tick 10.0) | same ladder, tick 0.1 | 2 × far-side net |
|---|---|---|---|---|
| 11 Nov | −8,509 | +459 | −6,707 | +7,064 |
| 9 Nov | +126 | −274 | −158 | −124 |
| 6 Nov | +4,428 | +1,976 | −394 | +2,376 |
| 27 Oct | +1,363 | −6,614 | −670 | −5,896 |

The far-side net has no steady link to Dext's delta: correlation −0.57, +0.20, −0.02, −0.30 on the four days (biggest bar left out). [M]

### Cause B — one small last print carries a whole step

Everything the book cannot explain goes to the last print's price and side. Three ways that fails:

| failure | evidence [M] |
|---|---|
| The print is **inside** the previous spread, so the mid decides. | Prints inside the spread: 58–65% of lots on Dext's side by the mid. At or through the touch: 92–97%. |
| The step's volume did **not trade at the last print's price**. | 11 Nov: for 27% of volume Dext has less than half the step at that price. 9 Nov 18%. 6 Nov 31%. |
| The volume arrives **one row before its own print**. | Steps of 40+ lots, 3 days: Dext has the volume at the row's own print → 228 on Dext's side, 35 opposite. At the **next** row's print → 39 and 25. |

The two bars that turn the day's correlation negative are each one such step:

| day, bar | the step | last print | ladder | Dext |
|---|---|---|---|---|
| 11 Nov 12:10 | 1,983 + 87 lots at 12:11:19 | 18 lots @ 25408.0, inside bid 25404.0 / ask 25408.5 | BUY 2,070 hidden @ 25408.0 | 25408.0: 0 buy, **2,070 sell** |
| 6 Nov 15:05 | 4,400 lots at 15:05:37 | 11 lots @ 24965.5, at the bid | SELL 4,400 hidden @ 24965.5 | 24970.0: **4,439 buy**, 16 sell |

### Cause C — holes in our record (not a side error)

11 Nov: 13 bars carry a feed gap of 41 to 291 seconds, 6,267 lots unseen. The rows say so (`partial`, `gap_vol`).
The ux file as written, bars with |Dext delta| > 100: 30 same sign, 16 opposite. **6 of the 16 are hole bars.** [M]

---

## 4. The hypothesis, tested directly [M]

"The book has already moved, so the volume is classified against the post-trade bid/ask."

Single prints, judged against Dext's cell at the same minute and price (cells that are 90%+ one side):

| day | print vs the book **before** it (the live rule) | print vs the book in its **own** row (after) |
|---|---|---|
| 11 Nov | 9,870 lots with Dext, 1,447 against | 9,645 with, 1,677 against |
| 9 Nov | 6,544 with, 658 against | 6,490 with, 724 against |
| 6 Nov | 11,747 with, 1,547 against | 11,664 with, 1,648 against |

No real difference. Half the rows carry no new book at all, so "before" and "after" are mostly the same stale book.
At 12:11:19 the book was identical before and after (bid 25404.0 × 3, ask 25408.5 × 1). The order that took 2,070 lots was never shown.

**Corrected statement.** A large step between two rows is booked whole on the side of one small print.
That print is judged by the mid of a stale spread, or is not the block's print at all.
Separately, on every bar, the paise tick books pulled quotes on the far side as opposite volume.

---

## 5. Evidence

### 5a. Big bars (|Dext delta| > 100 lots): how many have Dext's sign [M]

`rupee tick` = the live code with tick 0.1. `prints` = an offline test rule, see §7.

| day | bars | live | rupee tick | prints |
|---|---|---|---|---|
| 11 Nov | 37 | 25 | 34 | 37 |
| 9 Nov | 22 | 22 | 22 | 22 |
| 6 Nov | 38 | 33 | 35 | 36 |
| **three days** | **97** | **80** | **91** | **95** |
| 27 Oct (extra) | 16 | 12 | 16 | 14 |

One-minute bars, |Dext delta| > 50, three days: 290 bars. Live 244, rupee tick 267, prints 269.

Correlation with Dext over all compared bars, and with the day's biggest bar left out:

| day | live | rupee tick | prints |
|---|---|---|---|
| 11 Nov | −0.32 / +0.67 | −0.19 / +0.84 | +0.97 / +0.95 |
| 9 Nov | +0.93 / +0.92 | +0.97 / +0.96 | +0.92 / +0.89 |
| 6 Nov | −0.50 / +0.81 | −0.44 / +0.82 | −0.50 / +0.86 |

One bar sets the sign of the whole-day correlation on 11 Nov and 6 Nov.

### 5b. When the live ladder flips (97 big bars, 17 flipped) [M]

| by | flipped / bars |
|---|---|
| far-side share of bar volume | under 5%: 1/22 · 5–10%: 2/30 · 10–15%: 3/17 · 15–20%: 5/17 · 20%+: 6/11 |
| hidden share | under 10%: 6/15 · 10–20%: 4/27 · 20–35%: 3/24 · 35–50%: 2/17 · 50%+: 2/14 |
| exact share | under 3%: 6/21 · 3–6%: 6/30 · 6–10%: 5/29 · 10%+: 0/17 |
| bar volume, lots | under 600: 2/24 · 600–1000: 6/30 · 1000–1500: 6/25 · 1500–2500: 0/10 · 2500+: 3/8 |
| close − open, points | under 5: 2/18 · 5–15: 7/37 · 15–30: 3/25 · 30+: 5/17 |
| range (speed), points per 5 min | under 20: 2/10 · 20–30: 3/29 · 30–45: 9/40 · 45+: 3/18 |
| Dext delta size | under 200: 9/42 · 200–300: 3/23 · 300–600: 3/22 · 600+: 2/10 |
| hour | before 11: 0/14 · 11: 2/9 · 12: 2/21 · 13: 6/23 · 14: 5/19 · 15: 2/11 |
| Dext delta with the bar's move / against it | 8/64 · 9/33 |

Reading: the flip rate climbs with the far-side share and with nothing else in a clean line.
Not with volume. Not with speed. Not with hidden share: hidden volume tracks Dext once the block bar is left out (correlation +0.66, +0.85, +0.75).
In 15 of the 17 flipped bars the far-side volume has our wrong sign. In 2 a single step of 1,000+ lots decides.

### 5c. The key bar, 11 Nov 12:10–12:15, replayed [M]

| minute | our lots | Dext lots | ours | Dext |
|---|---|---|---|---|
| 12:10 | 255 | 255 | +205 | +127 |
| 12:11 | 2,311 | 2,311 | **+1,975** | **−2,225** |
| 12:12 | 193 | 193 | −77 | −89 |
| 12:13 | 267 | 268 | −169 | −36 |
| 12:14 | 723 | 809 | +259 | +539 |
| bar | 3,749 | 3,836 | **+2,193** | **−1,684** |

Four minutes agree in sign. One minute flips the bar. The steps in it:

| trade time | step | row's last print | previous book (bid / ask) | ladder booked | Dext's cell |
|---|---|---|---|---|---|
| 12:10:14 | 72 | 1 lot @ 25422.5 | 25411.2 / 25421.9 | BUY 72 (44 hidden) | 25422.5: 34 buy. Same side |
| 12:11:19 | **1,983** | 18 lots @ 25408.0 | 25404.0 × 3 / 25408.5 × 1, same after | **BUY 1,983, all hidden** (25408.0 is above the mid 25406.25) | 25408.0: 0 buy, 2,070 sell. **Opposite** |
| 12:11:19 (+146 ms) | 87 | no new print | same | BUY 87 hidden | same cell. **Opposite** |
| 12:11:49 | 58 | 1 lot @ 25398.0 | 25396.4 / 25398.2 | BUY 58 hidden (above the mid) | 25398.0: 8 buy, 52 sell. Opposite |
| 12:14:12 | 98 | 1 lot @ 25360.0 | 25370.2 / 25372.9, same after | SELL 98 hidden @ 25360.0 | no trade at 25360.0 in 12:14 |
| 12:14:13 | 87 | no new print | same | SELL 87 (63 hidden) @ 25360.0 | 25372.9 (our ask): 193 buy, 0 sell |
| 12:14:58 | 164 + 142 | 1 and 5 lots @ 25375.9 | 25368.2 / 25375.0 | BUY 306 | 25375.9: 300 buy, 92 sell. Same side |

1,983 + 87 = 2,070 = Dext's cell at 25408.0, to the lot. Put those lots on Dext's side and our bar reads −1,947 against Dext's −1,684.
The exchange 1-min candle agrees on the volume (150,215 units = 2,311 lots). Futures OI rose 2,146 lots at its next update (12:11:57). [M]

### 5d. Example minutes [M]

| minute | lots | live | rupee tick | Dext | what happened |
|---|---|---|---|---|---|
| 11 Nov 12:11 | 2,311 | +1,975 | +2,067 | −2,225 | Cause B. One print inside a 4.5-point spread. The unit fix does not help. |
| 11 Nov 13:49 | 461 | +67 | −31 | −122 | Cause A. 137 lots (30%) are far-side. |
| 11 Nov 12:14 | 723 | +259 | +255 | +539 | Cause B. 185 lots booked SELL at a 1-lot print's price (25360.0). Dext has no trade there, and 193 lots BUY at our ask. |
| 6 Nov 15:05 | 4,810 | −4,292 | −4,324 | +4,376 | Cause B. 4,400 lots on an 11-lot print. The three sources disagree, see §6. |

13:49 in detail. Step of 48 lots at 13:49:07, last print 1 lot @ 25229.7, below the old bid 25233.0:
- SELL 24 at bids that vanished (25233.0 to 25229.7).
- **BUY 17 at offers 25233.7 to 25234.2**, 4.0 to 4.5 points above the print. Their shown size fell or left the window. In the same row a new 8-lot offer stands lower, at 25229.9.
- SELL 7 hidden.
- Dext has no trade at any of 25233.7, 25233.8, 25234.0, 25234.1, 25234.2 in that minute.

Step of 62 lots at 13:49:21: SELL 7, **BUY 25** at offers 25227.9 / 25229.0 / 25230.0 that left the window, SELL 30 hidden.

---

## 6. What cannot be known from this data

| item | status |
|---|---|
| How Dext decides buy and sell | **Could not check.** No exchange trade-by-trade file is here. Dext is the reference because the brief says so. |
| Who is right on the 6 Nov 15:05 block | **Could not check.** GoCharting's tape that day has it at 24965.5, 4,412 lots SELL: our ladder's price and side. Dext has 24970.0, 4,439 BUY. Our row carried a fresh trade time with price 24965.5; the next row printed 24970.0. On the 100+ lot steps of that day, half the step sits at the row's own price in Dext 25 times and in GoCharting 22 times; only at the next row's price, Dext 11 and GoCharting 6. So on this bar "we reversed it" is not proven. |
| The side of the 11 Nov 12:11 block | **Not in the feed.** Price agrees with Dext (25408.0). The book was the same before and after. No third source (GoCharting is retired). |
| What the two blocks were | Both came with an OI jump of the same size (+2,146 and +4,451 lots at the next OI update). A cross that opens new positions on both sides fits. **[I]**, not shown. |
| Day totals after the unit fix | 6 Nov, block bar left out (60 bars): Dext −892, rupee tick +2,762, prints +3,171. A gap of about 3,700–4,000 lots stays, and ours leans with the bar's move against Dext in 38 of 60 bars. The parity file's own 47 bars without 15:05: Dext −495, GoCharting +3,542, live ux +6,394. On 11 Nov the prints rule lands near Dext (−6,308 vs −6,825). Four days cannot say which source drifts. |
| Whether `prints` beats `rupee tick` | **Could not check.** 95 vs 91 of 97 on three days, 14 vs 16 on 27 Oct. Too few days to rank. |
| Before the server start, and the hole bars | Nothing to compare. On 11 Nov 50 of 68 ux bars could be compared. The rest are the late start, the hole bars and the two bars after 15:30. |
| BANKNIFTY and SENSEX | **Not checked.** Their rows carry tick 20.0 and 5.0, the same unit. |
| The 77–88% sign figures in the older parity files | Not re-derived. They include hole bars and small-delta bars. |

---

## 7. Fix in principle (nothing here is built)

**Step 1 — the unit. Fully fixable.** Give the ladder the tick in rupees. `reader.rupee_tick` already does the division.
One call site: `server._ux_meta`. Measured effect: flips 17 → 6 of 97 big bars; 11 Nov total +459 → −6,707 (Dext −8,509); 27 Oct −6,614 → −670 (Dext +1,363).
Know before doing it:
- With tick 0.1 the ladder is nearly "the whole step on the last print's side": 55–67% of volume becomes hidden. The sign improves. The price placement does not.
- Old ux files stay as recorded; the row's own `tick` field tells the two apart.
- `fold.LADDER_TICK = 10.0` is pinned on purpose for the §4.9 fills. Untouched; that is her call.
- `impact.Impact` gets the same tick from `_ux_meta` and divides price moves by it. Its "lots per tick" is per 10 rupees today. It changes with the fix.

**Step 2 — stop letting one print decide. Fixable in part, from the same feed.**
- A print inside the previous spread: use the direction of the last price change, not the mid. On Dext's side: 74–80% of lots against 58–65%.
- Keep the 9,000 "new trade, no volume" rows a day as prints. Today they are dropped as quiet.
  Split each volume step over the prints seen since the last step, by their size. This is the `prints` column in §5a.
- Still opposite to Dext after this, three days: 2 of 97 big bars, both on 6 Nov: 15:05 (the 4,400-lot block) and 15:00 (the bar before it, at the same 24970 level).

**Step 3 — the hard limit. Not fixable from a 1-second book.**
A block that crosses between two rows leaves no trace of its resting side. The feed shows one fill of it (18 of 2,070 lots; 11 of 4,400).
Any side for it is a guess. The tick test got 12:11 right and 15:05 wrong (against Dext).
The honest booking is the ladder's own `unknown` bucket: a step that neither the shown book nor the seen prints can carry gets no side,
and the bar shows its delta with and without it. NOTEPAD A112 already asks for this display. No size threshold is proposed here; it needs an origin first.

**What it would take to remove the limit:** a trade-by-trade feed with the exchange's aggressor flag. Upstox `full` is not one.

---

## 8. Scripts and raw output

All in `docs\jarvis-v5\scratch\`. Read-only. They import `ladder.py`, `book_log.py`, `dext_log.py`; they copy no logic.

| file | what it does |
|---|---|
| `ux_replay.py DAY` | Replays the book through the live ladder. Feed row kinds, fills against Dext's cells, bar and minute tables, the 100+ lot steps. Output `out_<day>_live.txt`. |
| `ux_rules.py DAY [dext key]` | Splits the live rule into exact / attacked side / far side / hidden. Compares live, rupee tick, last-quote, tick test and prints against Dext. Output `rules_<day>.txt`, `bars_<day>.json`. |
| `pool.py [days]` | Pools `bars_<day>.json` for 6, 9 and 11 Nov (the default): when the sign flips (§5b). Output `pool.txt`. |
| `prepost.py DAY` | The hypothesis test (§4). Output `prepost_<day>.txt`. |
| `big_steps.py DAY [min lots]` | Each big step: where Dext places its volume. Output `big_<day>.txt`, `big40_<day>.txt`. |
| `shown2.py DAY` | Far-side volume against Dext's cells. Result is weak (37–53% not at that price on the kindest test); §3 rests on the bar-level numbers instead. |
