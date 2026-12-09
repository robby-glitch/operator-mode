# Her HTF swings + fractals indicator on the zone fade: an independent read (Sun 15 Nov 2026)

Her ask: "look at the price action … at different time frames … hh hl ll lh … can we expect something … how to find
support or resistance … what about the fractals", and "look it from his independently and see if it help us some how".

Everything is NIFTY futures points, fills at the level (cuts and adds at that bar's close), no slippage, one position at a
time, her hold + trail 150, GAP off. **[M]** = measured by a saved script, **[I]** = my reading. Counts and points only.
Periods: **P1** to 31 Aug 2025 (design) · **P2** 1 Sep 2025 – 12 Aug 2026 · **P3** 13 Aug – 13 Nov 2026. Tables read
P1 / P2 / P3. The line: **DEEP = 937 trades, +3,582 / +2,114 / +833 = +6,530** [M, asserted again].

Scripts: `swings.py` → `out/swings.txt` (header written before any outcome, and before I opened the side thread's files);
`swings_after.py` → `out/swings_after.txt` (three checks made after looking, marked as such). 33 rule reads fixed in
advance, 3 after looking, 14 flags scanned against the grade. No file outside `docs/setup-review/fable/` was touched.

---

## Short answer

1. **It does not help the plan. Nothing passed.** Of 33 reads fixed in advance, none cleared its bar cleanly [M]. Luck alone would pass one or two.
2. **Trend labels (HH / HL / LH / LL) do not say what comes next.** After an HH on 15-min the next swing high was HH 142 / 186 / 40 times and LH 181 / 189 / 54 times. Same on 60-min and daily [M]. A label is a description of the last hour, not a forecast.
3. **Swing highs and lows are not walls.** On first touch a 15-min swing level broke 520 / 554 / 163 times and held 411 / 492 / 135. An ordinary 15-min bar high (not a swing) held as often as it broke [M]. If anything a swing is where stops rest, which fits her own liquidity-hunt thesis.
4. **Fractals are not a second tool.** Every up fractal is a swing high (527 of 527 on 15-min) whose *confirming* candle had above-average volume. They held less often than plain swings [M].
5. **Fading against the 60-min trend was not worse. It was the best cell** (+1,333 / +1,766 / +748 on the DEEP path). The textbook "only fade with the higher timeframe" would have skipped her money. Found after looking; candidate text at most.
6. **Six areas:** entry no, skip no (every skip cost points in P1), size no, cut on a lower high no, structure trail no, add borderline and it is the +1R grade-A add she already has on paper.
7. **Grade A is untouched.** No flag separates inside A. Nothing is "the same trades as tail or cover" either: the flags are simply spread evenly across A and B.
8. **The indicator has two real problems for NIFTY** (5-min never draws on her 3-min chart; a live label can print one candle early and stick). Details in §1.
9. **Rating unchanged: 6.**

---

## 1. The indicator, read line by line

| Part | What it really measures | Known live at her signal's close? |
|---|---|---|
| HTF candles | The 5m / 15m / 60m / 240 / D / W candle built from her chart's bars, drawn to the right of price | Yes, the forming candle is live |
| Swing high | A high with 2 lower highs each side (plus four equal-high cases) | **Only after the 2nd candle to its right has closed.** 15m: 45 min after that candle opened. 60m: 3 hours. D: two sessions. W: two weeks |
| HH / LH / EH | That swing high against the one swing high before it, nothing else | Same lag |
| LL / HL / EL | Same for lows | Same lag |
| Fractal (cross) | The same 2-each-side peak, **and** the volume of the candle 2 after the peak is above its 13-candle average | Same lag |
| FVG / volume-imbalance boxes | Gaps between the drawn HTF candles | Not tested here (my SMC report covered FVG: dead) |

What will mislead her on NIFTY:

1. **On a 3-min chart the 5-min set never draws.** The script only shows a timeframe that is a whole multiple of the chart's (`ValidTimeframe`); 5 is not a multiple of 3. She sees 15m, 60m, 240, D, W [I, from the code].
2. **A live label is not a confirmed label.** `request.security` feeds the *forming* higher candle in real time, so a swing prints at the **open** of the 2nd candle after it, one candle early. `AssignMarks` only ever sets a mark, never clears it. If that candle then takes the high out, the HH / LH stays on screen until the chart is reloaded. History (after a reload) is clean; live is not [I, from the code; not run in TradingView].
3. **The fractal's volume test is on the wrong candle.** It asks whether the candle two *after* the peak was busy, not the peak. On 60-min the 15:15 candle is a 15-minute stub, so it almost never passes; the 09:15 candle almost always does [I].
4. **Down fractals accept equal lows, up fractals do not** (`<=` against `>`). Small on NIFTY: 526 down against 527 up on 15-min [M].
5. **Few candles, so few levels.** It keeps 25 candles of 15-min (one session), 10 of 60-min (a day and a half), 10 each of 240 / D / W. A swing comes about once in 7 candles [M], so she sees one or two 60-min swings a side. The HH / LH is against a swing that may already be off screen.
6. **240 on NSE is two unequal candles** (09:15–13:15 and 13:15–15:30). A 240 swing needs five of them: two and a half sessions.
7. **Everything time-zone is New York.** Harmless at default settings (a new candle is detected by a change in candle time). **Do not switch on "Custom daily candle open"**: Midnight New York is 09:30 or 10:30 IST, which cuts the NSE session in two; 8:30 and 9:30 New York never fall inside it. "Interval Value" labels would print New York hours and the wrong weekday [I].
8. **If her chart is the spot index,** check the fractals print at all: they need volume [I].

---

## 2. My tests

Rebuilt exactly from the .pine (`htfBar`), on one continuous futures series as TradingView has it. A swing or fractal counts
only if its confirming candle closed by the trigger bar's close. Timeframes 15m, 60m, D for structure and levels; 5m and 15m
after entry. 240 and W left out: too slow for a 3-min fade [I].

### 2a. Pictures: can we expect something? [M]

**The label after a label** (count of next labels):

| | after HH: HH / LH | after LH: HH / LH | after HL: HL / LL | after LL: HL / LL |
|---|---|---|---|---|
| 15m | 368 / 424 | 421 / 458 | 424 / 426 | 422 / 394 |
| 60m | 101 / 118 | 118 / 128 | 127 / 107 | 107 / 130 |
| D | 12 / 16 | 17 / 17 | 10 / 18 | 18 / 22 |

(All three periods added; each period reads the same way, `out/swings.txt` D1.) A coin. HH does not make the next one HH.

**Do the levels hold?** First touch of a confirmed level, then which comes first that session: 0.10 × the 14-day range
beyond it (BREAK) or back from it (HOLD).

| Level | HOLD | BREAK |
|---|---|---|
| 15m swings | 411 / 492 / 135 | 520 / 554 / 163 |
| 15m fractals | 86 / 100 / 40 | 145 / 163 / 43 |
| 15m ordinary bar highs / lows (control) | 930 / 1,001 / 316 | 962 / 1,010 / 310 |
| 60m swings | 107 / 103 / 37 | 154 / 167 / 43 |
| 60m fractals | 23 / 19 / 8 | 38 / 35 / 8 |
| 60m control | 230 / 270 / 93 | 315 / 307 / 74 |
| D swings | 5 / 7 / 2 | 15 / 18 / 3 |

A swing level broke more often than it held in every swing row and period, and did no better than an ordinary candle's
high or low. So the indicator does not find support or resistance. It finds where the stops are [I].

### 2b. Structure at her signal [M]

UP = last confirmed swing high is HH and last swing low is HL; DOWN = LH and LL; else MIXED. WITH = the trend is her side.

| DEEP path trades | WITH | MIXED | AGAINST |
|---|---|---|---|
| 15m | 291 tr · +1,473 / +526 / +447 | 376 · +747 / +476 / −30 | 270 · +1,362 / +1,113 / +416 |
| 60m | 286 · +1,340 / +864 / −62 | 342 · +909 / −515 / +146 | 309 · **+1,333 / +1,766 / +748** |
| D | 274 · −797 / +782 / +721 | 375 · +3,261 / +489 / +354 | 288 · +1,118 / +844 / −242 |
| 15m and 60m agree | 93 · +472 / +475 / +126 | 745 · +2,896 / +976 / +344 | 99 · +215 / +663 / +363 |

- **Skip when AGAINST:** every variant lost points in P1 (best −290; 60m −1,748 / −2,572 / −914). **Fails at design.**
- **x2 when WITH:** P1 chose 15m; random doubling did as well 242 of 500. **Fail.**

### 2c. Her extreme at a confirmed level [M]

AT = within 0.05 × the 14-day range (median 11 points), level still unbroken, same contract. 15m levels from today and
yesterday, 60m five sessions, D twenty.

| DEEP path trades | AT the level | not |
|---|---|---|
| 15m swing | 165 tr · −121 / +410 / +278 | 765 · +2,933 / +1,704 / +554 |
| 60m swing | 63 · +352 / −80 / +105 | 867 · +2,459 / +2,194 / +728 |
| D swing | 4 · −36 / +39 / −18 | too few to read |
| 15m fractal | 62 · −2 / +162 / +11 | 868 · +2,813 / +1,953 / +822 |
| 60m fractal | 11 · −87 / +120 / −64 | too few to read |
| any of the five | 180 · +247 / +321 / +372 | 750 · +2,564 / +1,794 / +460 |
| extreme BEYOND the last 15m swing | 476 · +1,194 / +1,106 / +647 | 454 · +1,617 / +1,008 / +186 |
| extreme BEYOND the last 60m swing | 317 · +476 / +707 / +202 | 613 · +2,336 / +1,408 / +630 |

(7 DEEP trades in the first five sessions have no 14-day range yet and are in neither column.)

- **x2 at a level:** P1 chose the 60m swing; negative in P2; random 312 of 500. **Fail.**
- **Skip when not at any level:** −2,842 / −1,852 / −585. **Fails at design.**
- **Skip when the extreme broke the last swing:** best −732 / −756 / −360. **Fails at design.**

### 2d. After entry [M]

"Against" for a BUY = a confirmed lower high after the entry; "for" = a confirmed higher low above the entry. Mirrored for a SELL.

| Rule | Against DEEP | Verdict |
|---|---|---|
| Cut the loser at a 15m lower high | +147 / −485 / −155 (57 trades cut) | Fail |
| Exit at any 15m lower high | −660 / −330 / −453 | Fail |
| Cut the loser at a 5m lower high | −966 / −751 / −101 | Fail |
| Exit at any 5m lower high | −1,258 / −1,624 / −563 | Fail |
| Stop moves to each 15m higher low | +167 / −432 / −188 | Fail |
| Stop moves to each 5m higher low | −1,036 / −946 / +36 | Fail |
| Add one unit at the first 15m higher low | 120 units +743 / +627 / +123; random 106 of 500 | Fail |
| Add one unit at the first 5m higher low | 223 units +1,090 / +1,355 / +390; random **25 of 500** | On the bar |

The 5m add sat exactly on the bar, so I re-drew it 2,000 times on three seeds: 109, 95, 117 (bar 100). **Not a clean
pass.** And it is not new: 148 of its 223 units were added when the trade was already +1R, a median 65 minutes in, and its
money is grade A (+1,097 / +731 / +770) against grade B (−8 / +624 / −380) [M, after looking]. It is the +1R grade-A add
she already has on paper, seen through a 5-min chart she cannot draw on 3-min.

---

## 3. The six areas

| # | Area | Does the indicator help? |
|---|---|---|
| 1 | Entry | No. Structure and levels do not separate DEEP signals on the path |
| 2 | Holding | No. A swing against her is not a reason to leave; the hold + trail stays |
| 3 | Exit | No. Structure exit and structure trail both cost points in P2 and P3 |
| 4 | Adding | Nothing new. The 5m higher-low add is the +1R grade-A paper add again |
| 5 | Skip | No. All seven skip variants lost points in P1 |
| 6 | Cut losers early | No. Four more cuts, four fails. Her stop is the cut |

---

## 4. The grade question

Does a structure or level read add to grade A (DEEP + tail or cover)? **No** [M, `out/swings.txt` E].

- It is not the same trades. Tail is on 211 of 937 DEEP trades and cover on 170. Among the 309 "against 60m" trades tail is on 65 and cover on 54; among the 180 "at a level" trades 38 and 41. That is the base share, no more.
- It does not separate inside A. Scanning 14 flags inside the 340 A trades, the one P1 picked (15m AGAINST) did as well as random 248 of 500.
- The one thing I saw: "against the 60m trend" **inside grade B** made +528 / +1,373 / −47 (201 trades; random as good 15 of 2,000), and nothing inside A (633 of 2,000). Found after looking, in one of 28 cells, negative in P3. I would not touch B's size on it.

**Grade stays: A = DEEP + (tail or cover), B = DEEP alone.**

---

## 5. Against the side thread

Opened after my run was saved: `look_mtf_structure.py`, `look_fractal_levels.py` and their outputs.

| | Side thread | Mine | Agree? |
|---|---|---|---|
| Verdict | All four structure tests and both level tests FAIL | All FAIL | **Yes** |
| 60m AGAINST is the best cell | +1,802 / +662 / +329 alone; x2 random 72 of 500 | +1,691 / +1,229 / +1,106 alone; x2 random 45–50 of 2,000 (after looking) | Yes on the picture. Mine is nearer the bar because my 60m series is continuous; theirs carries 3 sessions. Still a candidate at most |
| 15m structure | 775 / 907 / 269 of the signals are MIXED; "skip 15m AGAINST" improved all three (random 32 of 200) | 15m AGAINST skip costs −1,800 / −1,051 / −658 | **No.** Their 15m and 5m bars restart every morning, so the structure is nearly always MIXED and the AGAINST cell is 30 / 39 / 7 signals. TradingView carries swings across the close; with that, the cell is 276 / 317 / 83 signals and the skip loses |
| Extreme at a 15m level | Alone +1,909 / +1,801 / +657; x2 random 35 of 500 | On the path −121 / +410 / +278; random far off | **Partly.** Same verdict, different picture |
| Fractals | Treated as the plain 2-bar swing | Rebuilt with the volume test: a subset of swings, holds less | Mine adds this |
| Do levels hold, label after label, after-entry rules | Hold picture only | Tested | Not in theirs |

Why the level pictures differ, piece by piece in my engine [M, `out/swings_after.txt` 3, after looking]:

| 15m level definition | DEEP trades at it | Points | Random as good, of 2,000 |
|---|---|---|---|
| Mine: 2 sessions, unbroken, same contract | 165 | −121 / +410 / +278 | 646 |
| 3 sessions before | 189 | +277 / +434 / +345 | 616 |
| 3 sessions, **broken levels count too** | 314 | +1,249 / +732 / +867 | 278 |
| The side thread's (also 10 points, rolls ignored) | 318 | +723 / +1,111 / +885 | 157 |

Their near-miss comes from levels price had **already traded through**. That is not support or resistance holding. It is
price coming back to where it turned before, which is closer to her own "yesterday's LVN" read than to this indicator [I].
It fails the bar in both threads.

---

## 6. How to use it on her chart

How I use higher timeframes as a trader, in one line: **to know where I am, not to decide.** The 3-min zone and DEEP decide.

1. **Keep it if she likes the picture; it changes nothing in the plan.** No rule reads it.
2. **Settings:** HTF 1 = 15, HTF 2 = 60, HTF 3 = D; untick 5, 240 and W; "Limit to next HTFs" = 3. Fractals **off** (they are swings already on screen). Custom daily open **off**.
3. **A label is real only when the two candles to its right are closed.** If it printed during the second one, wait for that close; if in doubt, reload the chart.
4. **HH / HL on 60m does not mean "do not sell".** Her best DEEP fades were against the 60-min structure. Never skip a DEEP signal on a trend label.
5. **A swing high above is not a ceiling.** Expect price to go through it more often than turn at it. Do not put a target or a stop on it, and do not add because she is "at resistance".
6. **In a trade:** a lower high against her is not an exit; a higher low for her is not a new stop. Her stop is the extreme, the trail is the trail.
7. **What it is good for [I]:** the D and 60m candles tell her at a glance whether today is inside yesterday or outside it, and how big the hour's candle is. That is context for the hold, which is where the big trades come from (35 of the 77 ran to 15:00).

---

## 7. Monday line

*Take the DEEP signal at the trigger close, grade it A or B by tail or cover, hold with the trail. The swing labels and
fractals are a picture: no skip, no size, no exit, no stop comes from them.*

Optional, paper only: write "60m WITH the move / AGAINST / MIXED" on each ticket. It is the one cell that leaned the same
way in three periods and in both threads, and a forward log is the only honest test left for it.

---

## 8. Honest limits

- Futures series, 499 sessions, 24 contract rolls, 3 calendar gaps over 4 days. Levels across a roll were dropped; swing labels across a roll were not corrected [I]. Her TradingView chart may be the spot index, whose swings differ slightly.
- The live-repaint finding (§1, point 2) is read from the code, not watched in TradingView.
- 240 and W were not tested.
- 33 reads fixed in advance, none passed cleanly; 3 checks after looking; 14 flags scanned on the grade. With about 250 reads already spent on this data, a pass here would have needed forward confirmation anyway.

## 9. Rating

Unchanged: **6.** The plan is the same as this morning. What changed is one more thing she can stop wondering about.
