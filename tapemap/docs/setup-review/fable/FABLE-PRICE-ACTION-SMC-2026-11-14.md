# Price action and SMC on her zone: what is real, what is a name, what the test says (Sat 14 Nov 2026)

Her words: "is there anything that we can use or like we should use like price action smc oderblock fvg etc or maybe
something else where we havent looked all".

Script `docs/setup-review/fable/smc.py`, output `out/smc.txt`. Read-only. Futures points (f), fills at the level, no slippage.
**[M]** measured, **[I]** my reading. Counts and points only. Under 15 = too few.

**The short answer.** Nothing here joins the plan. Five ideas the candles can test were run with the DEEP discipline
(direction picked on P1, run unchanged on P2 and P3, whole path, random-skip control). None beat the current plan in P1 and P2,
and none beat a random skip. Most SMC words are names for things her zone trigger already is, or for things already tested.
What is still missing is not another pattern at the entry. It is size on a confirmed trade, and the result in option premium.

**The plan every idea is measured against** (BASE in this note): DEEP + her hold + trail 150 + TREND / LEG PAID, GAP off, one position.

| | P1 design (Sep 24 – Aug 25) | P2 holdout (Sep 25 – 12 Aug 26) | P3 record (13 Aug – 13 Nov 26) | ALL |
|---|---|---|---|---|
| Current plan [M] | 353 trades · 172 stops · **+3,582** · dd 629 · ex-best-10 +455 | 452 · 237 · **+2,114** · dd 1,034 · −528 | 132 · 67 · **+833** · dd 240 · −867 | 937 · 476 · **+6,530** · dd 1,034 · +2,976 |

---

## 1. As a trader: each idea in plain words

| Idea | My view | Real, or a name for something we have? |
|---|---|---|
| **Liquidity sweep** (the extreme takes out an earlier high and closes back) | Real idea. But her trigger is already "a new extreme, then a close back". The only new part is *which* high was taken. | Mostly a name. Overlaps "beyond PDH / PDL" (tested, failed) and "the day's extreme so far". **Tested below on the earlier intraday high.** |
| **FVG / imbalance in the push** | It marks a fast, one-way push. We already measure that as approach speed and the last 5 bars' push, and both were the same in winners and losers. | A name for speed. **Tested below.** |
| **Order blocks** (the last opposite candle before the impulse) | A level or a target. Yesterday's value area, POC and HVN are the same idea with volume behind it, and they failed as a skip. As a target: every "book at a level" test lost to holding (booking at VWAP −673 on 60 sessions, A320). | A name for a prior level. Not tested: its two uses are already answered. |
| **Structure break / CHoCH after the trigger** | Real, and the cleanest SMC idea: wait for proof. The cost is price. | The same thing as the 15-minute confirmation. **Tested below as the entry.** |
| **SMT divergence** (NIFTY new extreme, BANKNIFTY not) | Real in theory. It is her SYNC line read at the extreme instead of in the trade. | Partly new. BANKNIFTY 1-min exists for 81 sessions only. **Looked at below; cannot be a test.** |
| **Round numbers (100-point levels)** | Real in NIFTY, because the strikes sit there and the writers defend them. That makes it the option-OI wall under another name (A332: effect, not cause). | A name for the OI wall. **Not testable on two years:** the candles are futures, the strikes are spot, and the premium between them moves. Forward log. |
| **Opening range** | Her own first-15-minute read. | Already tested three ways (one-way from the first 15 min, opening drive, two-sided day). All failed out of sample. |
| **Inside / outside bars** | An outside bar that closes through the extreme bar is what her trigger is. | A name for her trigger: 1,153 of 1,153 deep signals are one [M]. |
| **Volatility regime (ATR, VIX)** | Matters for size and for the trail, not for which signal to take. The bands already scale with the day, and DEEP is measured in σ. | Already inside the bands and the 14-day range. Band width against the 14-day range showed no order in P1. VIX was not tested (recent months only). |
| **Expiry day / day of week** | Calendar facts. Worth knowing, not worth a rule unless there is a reason. | **Tested below.** |
| **Something else entirely** | Two things. (1) **Adding size** on a trade that is confirmed at 15 minutes: the one place the formation work points that has not been tested. (2) **The result in premium**: every number in all this work is futures points. A 30-point quick stop and a 120-point slow winner are very different trades in an option. | New. Neither is a pattern. Both need the forward paper line. |

---

## 2. The tests

Definitions were fixed before P2 and P3 were looked at. Every one is read at the trigger close: no look-ahead.

| Idea | Definition | Free numbers |
|---|---|---|
| **SWEEP** | The extreme went beyond the day's high (low) made **before this leg began** (the leg begins at the last 3-min bar that held VWAP), and the trigger closed back inside it. HELD = went beyond and closed still beyond. INSIDE = never reached it. | 0 |
| **FVG** | A gap left in the push: a 3-min bar in the leg whose low is above the high of the bar two before it (mirror for a fall), not traded back into by the trigger close. | 0 |
| **CHOCH entry** | Do not enter at her trigger. Enter at the first 3-min close beyond the last swing against the move (the lowest low of the 5 bars before the extreme bar, for a SELL), if it comes within 30 minutes and before her stop is hit. Same stop. | 1 (5 bars) |
| **EXPIRY** | The weekly option expiry day: Thursday until 31 Aug 2025, Tuesday from 1 Sep 2025 [I]. | 0 |
| **SMT** | NIFTY's extreme is a new day extreme and BANKNIFTY futures made **no** new day extreme between the first arm and the trigger close. | 0 |

### 2a. What P1 said (each deep signal alone: her stop, else 15:00) [M]

| Idea | P1 | P2 | P3 |
|---|---|---|---|
| SWEEP (failed sweep) | 152 · won 50 · +1,245 | 191 · won 49 · +241 | 63 · won 13 · −738 |
| HELD beyond the earlier high | 153 · won 42 · +1,361 | 187 · won 49 · +539 | 64 · won 22 · +60 |
| INSIDE the earlier high | 104 · won 34 · +1,517 | 158 · won 41 · −812 | 43 · won 14 · +689 |
| FVG open | 247 · won 69 · +2,236 | 365 · won 92 · +842 | 92 · won 29 · +16 |
| No FVG | 175 · won 61 · +2,095 | 194 · won 55 · −456 | 80 · won 21 · +346 |
| Expiry day | 74 · won 21 · +1,400 | 97 · won 29 · +342 | 25 · won 7 · −8 |
| Other days | 348 · won 109 · +2,931 | 462 · won 118 · +44 | 147 · won 43 · +369 |

**P1 picked no direction for any of them.** The failed sweep, the held break and the inside extreme made about the same
(+1,245 / +1,361 / +1,517). FVG or no FVG made the same (+2,236 / +2,095). Expiry days were not worse.
With no direction from P1 there is nothing to carry to P2. I ran every one both ways on the whole path anyway, so she can see the numbers.

### 2b. Whole path, both ways, with the random-skip control [M]

"Random" = the same number of deep signals skipped at random, 200 draws; the figure is how many random draws did as well or better.
A real rule needs a small number there in P1 **and** P2. DEEP itself had 3 and 5 of 300.

| Run on top of the current plan | P1 | P2 | P3 | ALL | Random draws as good, of 200 (P1 / P2 / P3) |
|---|---|---|---|---|---|
| **Current plan** | 353 · 172 st · +3,582 · dd 629 | 452 · 237 st · +2,114 · dd 1,034 | 132 · 67 st · +833 · dd 240 | 937 · +6,530 · ex-10 +2,976 | — |
| SWEEP: take only failed sweeps | 148 · 78 st · +829 · dd 627 | 185 · 112 st · +692 · dd 1,234 | 61 · 43 st · −426 · dd 663 | 394 · +1,095 · ex-10 −1,712 | 149 / 80 / 191 |
| SWEEP: skip failed sweeps | 214 · 129 st · +1,558 · dd 905 | 294 · 167 st · +786 · dd 995 | 83 · 38 st · +1,158 · dd 299 | 591 · +3,502 · ex-10 +375 | 177 / 144 / 9 |
| SWEEP: skip HELD | 252 · 114 st · +2,562 · dd 530 | 344 · 176 st · +966 · dd 957 | 98 · 53 st · +368 · dd 346 | 694 · +3,897 · ex-10 +862 | 92 / 125 / 129 |
| SWEEP: skip INSIDE | 266 · 146 st · +2,819 · dd 877 | 319 · 197 st · +1,951 · dd 895 | 101 · 65 st · +268 · dd 484 | 686 · +5,039 · ex-10 +1,450 | 99 / 49 / 159 |
| FVG: skip when a gap is open | 166 · 73 st · +2,351 · dd 406 | 180 · 90 st · +471 · dd 931 | 75 · 35 st · +605 · dd 351 | 421 · +3,427 · ex-10 +696 | 31 / 103 / 49 |
| FVG: take only when a gap is open | 195 · 132 st · +1,130 · dd 872 | 276 · 180 st · +1,852 · dd 841 | 70 · 47 st · +137 · dd 421 | 541 · +3,119 · ex-10 −242 | 184 / 37 / 152 |
| EXPIRY: skip the expiry day | 288 · 137 st · +2,405 · dd 642 | 370 · 196 st · +1,329 · dd 803 | 109 · 56 st · +604 · dd 322 | 767 · +4,337 · ex-10 +1,323 | 167 / 142 / 125 |
| CHOCH as the entry | 139 · 50 st · +2,302 · dd 935 | 187 · 83 st · −1,528 · dd 1,835 | 52 · 20 st · −36 · dd 485 | 378 · +738 · ex-10 −2,304 | not a skip |

**Every row is below the current plan in P1 and in P2.** No row beats a random skip in both. All five fail.

### 2c. What each test shows, in trader words

- **Sweep.** Whether the extreme took out the earlier intraday high, held above it, or never reached it makes no steady difference. The one cell that stands out, "skip failed sweeps" in P3 (+1,158, 9 of 200), is the worst row in P1 (177 of 200). That is what noise looks like.
- **FVG.** A gap in the push is in 704 of 1,153 deep signals. It is the normal way price reaches her zone, so it cannot sort them.
- **CHOCH.** This is the interesting failure. The structure break *is* informative: the 731 deep signals where it never came lost −7,337 alone (won 133). But it comes a median 9 minutes later and 27 points further from the stop, on a stop that is 32 points to begin with. Paying 27 points for proof turns +6,530 into +738. Same lesson as the formation work: the proof arrives after the price.
- **Expiry day.** Not worse than other days (P1 +1,400 on 74 signals). Skipping it costs points in every period.
- **Day of week (a split only, not run as a rule).** Wednesday is negative alone in all three periods: −343 (107 signals) · −659 (106) · −67 (54). Every other day changes sign between periods. Wednesday was the day before expiry until Aug 2025 and the day after it since, so I have no reason for it. A curiosity, not a rule.
- **SMT (a look, not a test).** BANKNIFTY 1-min covers 81 sessions, 1 Jun – 13 Nov 2026: no P1, so no design period. Deep signals at a new NIFTY day extreme: BANKNIFTY did **not** confirm 75 · won 21 · lost 54 · +32; BANKNIFTY confirmed 77 · won 22 · lost 55 · +349. No separation, and if anything the wrong way. All signals: 103 · −85 against 144 · −3.
- **Outside-bar trigger.** 1,153 of 1,153 deep signals. It is her trigger.

---

## 3. What failed

Everything tested: SWEEP (four ways), FVG (both ways), CHOCH as the entry, EXPIRY skip, SMT (no separation on 81 days).
Not tested, with the reason: order blocks (their two uses, level and target, are already answered); round numbers (futures candles
cannot place a spot strike); VIX (recent months only); opening range (already tested three ways).

## 4. What goes on the forward log

1. **Spot distance from the extreme to the nearest 100-point strike**, with the OI at that strike. This is the only SMC-family idea the two years cannot answer.
2. **BANKNIFTY at the extreme** (new day extreme or not), beside her SYNC line. 81 days say nothing; the log is free.
3. **The structure break after the trigger** (the minute it came, or "never within 30 min"), as part of the 15-minute confirmation on the HOLD line. Information only.
4. Already owed and more useful than any of these: **a paper "add" line** (add at the first pullback once the trade is confirmed at 15 minutes) and **the result in option premium** per trade.

## 5. Plan and rating

- **The plan does not change.** No rule is added, none removed.
- **DEEP does not change.**
- **Rating unchanged:** overall 6 · location 8 · filter 3 · management 6 · automation 7 · evidence 5.
- One thing this note does add to the evidence: twenty-odd ideas have now been run on the entry, and one (depth) survived. The entry is as filtered as two years of candles can make it. The remaining money is in holding, in size on the confirmed ones, and in the option used.

## 6. Limits

- Each definition is one fair version of the idea. A different sweep level (yesterday's swing, a 60-minute high) or a different FVG rule is a new test, and each new version is another chance to fit noise.
- SMT: 81 sessions, BANKNIFTY futures only (SENSEX futures are too thin to read).
- The expiry weekday is a rule of thumb; holiday-shifted expiries are not corrected.
- Futures points, no slippage, each "alone" figure held to 15:00.
