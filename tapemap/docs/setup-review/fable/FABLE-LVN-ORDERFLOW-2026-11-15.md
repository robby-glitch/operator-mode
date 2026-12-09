# Order flow at yesterday's LVN: take on a flag, skip on nothing? (Sun 15 Nov 2026)

Her ask: "i want to look it with oderflow what happens at lvn weather there aqbsorption exhaustion and can plan trade
accordinglg because if there is nothing at these i would skip but i want to absorption exhaustion stack imbalance trapped
traders than i will take other wise skip".

Script `docs/setup-review/fable/lvnflow.py` (argument = row size). Output `out/lvnflow_r2.txt`, `out/lvnflow_r4.txt`,
`out/lvnflow_r5.txt`. Builds on `lvn.py` (the same LVN zones and touches) and `footprint5.py` (her exhaustion and
absorption as coded on 14 Nov). Read-only. Futures points, no slippage. **[M]** measured, **[I]** my reading.

**The short answer.** The rule as she says it cannot skip anything: **one of the four flags shows on 199 of 214 LVN
touches.** "Nothing there" happens about once in 14 touches. Taking only flagged touches gives the same trades and the
same points as taking every touch. One flag, **absorption on 2-pt rows**, did separate in both halves, but it does not
survive a change of row size, so it is a thing to log, not a rule.

---

## What was read

| Thing | How |
|---|---|
| Days | 37 days have per-price order flow (Dext 27, old 5-min footprint tape 30). **28 of them have a readable LVN touch**, 11 Sep – 13 Nov 2026. H1 = 11 Sep – 13 Oct (14 days), H2 = 15 Oct – 13 Nov (14 days). |
| Touches | 219 readable LVN touches (44 first, 36 second, 139 third or later). 51 have her zone signal on the same side within 15 min. |
| Bars | 5-min from 09:15, 2-pt rows, 300% diagonal, 3 stacked (her Dext settings). Then the same at 4 and 5-pt rows. |
| Where | X0 = the 5-min bar that holds the touch, X1 = the next bar. A bar counts only if it trades within 6 pts of the LVN edge. |
| EXHAUSTION | Her coded read: new high on lower delta / lower CVD (DIV), or the top 2 rows thin (THIN). |
| ABSORPTION | Her coded read: pushers stacked 3 rows (or the top 3 rows heavy with pushers) and the bar closes 2 rows off its extreme. |
| STACKED | 3 rows in a row of 300% imbalance AGAINST the push, in the half of the bar nearest the extreme. |
| TRAPPED | Bar trades through the LVN edge, the rows beyond it are net pushers with a quarter of the bar's volume, and that bar or the next closes back inside. |
| The trade | Fade at the X1 close (flag or no flag, same moment). Stop at the extreme made since the touch. Out at 15:00. No trade if the close is already 15 pts through the level. Median stop 23 pts. |
| REJECT / FAIL | After entry, 15 pts her way first / the stop first. |

All of this was written in the script header before any outcome was read. The 4 and 5-pt runs were added after the 2-pt
run had been read (Mary's row-size question); nothing in the definitions was changed for them.

---

## 1. Base rates: how often is a flag there? [M]

| Read B (X0 or X1), 214 touches | 2-pt rows | 4-pt | 5-pt |
|---|---|---|---|
| **ANY of the four** | **199** | 190 | 181 |
| EXHAUSTION | 161 | 140 | 128 |
| ABSORPTION | 132 | 115 | 115 |
| STACKED against | 30 | 6 | 3 |
| TRAPPED | 63 | 60 | 46 |
| Nothing | 15 | 24 | 33 |

- First touches: 38 of 42 have a flag. First touch with her zone signal: 21 of 22.
- On the touch bar alone (read A): 169 of 219 have a flag at 2-pt rows.
- **A flag that is on 9 touches in 10 cannot tell her which one to skip.** [I]

## 2. Each flag, present vs absent (2-pt rows, all touches; trades · REJECT · FAIL · points)

| Flag | Present H1 | Present H2 | Absent H1 | Absent H2 |
|---|---|---|---|---|
| ANY | 57 · 30 · 27 · +180 | 90 · 59 · 31 · +1,626 | 5 · 1 · 4 · −65 | 5 · 4 · 1 · +184 |
| EXHAUSTION | 44 · 21 · 23 · +308 | 73 · 48 · 25 · +1,556 | 18 · 10 · 8 · −192 | 22 · 15 · 7 · +254 |
| **ABSORPTION** | **32 · 21 · 11 · +662** | **63 · 42 · 21 · +2,269** | **30 · 10 · 20 · −547** | **32 · 21 · 11 · −459** |
| STACKED | 3 · 0 · 3 · −151 | 23 · 16 · 7 · +1,418 | 59 · 31 · 28 · +266 | 72 · 47 · 25 · +392 |
| TRAPPED | 25 · 15 · 10 · +238 | 31 · 22 · 9 · +265 | 37 · 16 · 21 · −123 | 64 · 41 · 23 · +1,545 |
| 2 or more | 34 · 19 · 15 · +365 | 68 · 45 · 23 · +1,774 | 28 · 12 · 16 · −250 | 27 · 18 · 9 · +36 |

The parts of her two reads (description, looked at after):

| Part | Present H1 / H2 | Absent H1 / H2 |
|---|---|---|
| DIV (new extreme, lower delta or CVD) | −79 / −471 | +194 / +2,281 |
| THIN (top 2 rows thin) | +205 / +1,837 | −90 / −27 |
| Pushers STACKED into the level (3 rows, 300%) | +674 / +2,299 | −559 / −489 |
| Extreme rows HEAVY with pushers | +45 / −50 | +71 / +1,860 |

- These touch counts overlap: a level touched five times on one day gives five trades into the same afternoon. The
  whole-path table below is the honest one. [M]

## 3. The LVN fade on the whole path (one position at a time)

| Line (2-pt rows) | Trades | H1 / H2 | Drawdown | Random keep as good (of 500) H1 / H2 / all |
|---|---|---|---|---|
| Take every touch | 60 | +414 / +1,097 | 316 | — |
| **Her rule: ANY flag** | 59 | +416 / +1,097 | 314 | 209 / 94 / 108 |
| Only EXHAUSTION | 52 | +423 / +964 | 350 | 155 / 186 / 119 |
| **Only ABSORPTION** | 41 | **+636 / +1,275** | **150** | **3 / 5 / 1** |
| Only STACKED | 17 | −151 / +665 | 151 | 429 / 54 / 132 |
| Only TRAPPED | 33 | +248 / +40 | 402 | 130 / 442 / 378 |
| The ones she would skip (no flag) | 10 | −65 / +184 | 84 | — |

- **Her rule removes 1 trade of 60 and changes nothing.** [M]
- First touches: 21 trades, +599 / +390, and every one of them has a flag, so the rule cannot act there at all. [M]
- Absorption alone is the only line that beats random keeps in both halves, on the touch bar too (44 trades, +832 / +1,038, random 0 / 47 / 1). [M]

## 4. Her zone signals at an LVN touch

37 zone signals sit at a readable LVN touch. A flag was visible **by her entry minute** on 30; on 7 it was not.

| | Signals | Alone: H1 / H2 | Stopped |
|---|---|---|---|
| Flag by the entry | 30 | +75 / −196 | 19 |
| No flag by the entry | 7 | −87 / −71 | 6 |

| Whole path, 28 days (PLAN, her hold + trail) | Trades | H1 / H2 | Drawdown |
|---|---|---|---|
| Every signal | 75 | +283 / +353 | 342 |
| **Her rule (skip the 7 with no flag)** | 68 | +345 / +416 | 300 |
| Random skip of 7 at-LVN signals as good | — | 122 / 236 / 153 of 500 | — |

- Her rule adds +62 / +63 by dropping 7 signals, 6 of which stopped. A random skip of 7 does as well about 3 times in 10. **Too few to say.** [M]
- The flagged at-LVN signals are not good by themselves: 30 signals, 19 stopped, −121. The flag does not make the LVN signal a better trade. [M]

## 5. Row size: 2, 4 and 5-pt rows (Mary's question)

| All touches, read B, H1 / H2 points | 2-pt | 4-pt | 5-pt |
|---|---|---|---|
| ANY present | +180 / +1,626 | +155 / +1,691 | +98 / +1,551 |
| ANY absent (trades) | −65 / +184 (10) | −39 / +119 (17) | +17 / +259 (24) |
| **ABSORPTION present** | **+662 / +2,269** | **−203 / +1,034** | **−258 / +708** |
| **ABSORPTION absent** | **−547 / −459** | **+319 / +776** | **+374 / +1,102** |
| EXHAUSTION present | +308 / +1,556 | +56 / +1,839 | +56 / +1,867 |
| EXHAUSTION absent | −192 / +254 | +59 / −29 | +59 / −57 |
| TRAPPED present | +238 / +265 | +263 / +256 | +292 / +385 |
| TRAPPED absent | −123 / +1,545 | −148 / +1,554 | −177 / +1,425 |
| THIN part present / absent | +205 / +1,837 · −90 / −27 | +61 / +2,032 · +54 / −222 | +111 / +2,175 · +4 / −365 |
| HEAVY part present | +45 / −50 | −223 / −393 | −228 / −238 |
| Path: only ABSORPTION (random as good, all) | +636 / +1,275 (1/500) | −4 / +600 (371/500) | −51 / +591 (414/500) |
| Path: her rule on zone signals | +345 / +416 | +322 / +416 | +322 / +416 |

- **"ANY flag" says the same thing at every row size: it does not separate.** [M]
- **The absorption result lives only on 2-pt rows.** At 4 and 5-pt rows it turns over: the touches WITHOUT absorption did better. [M]
- Why [I]: the definitions are counted in rows. On 2-pt rows absorption is mostly "pushers stacked 3 rows into the level and the bar closed 4 pts off". On 4 and 5-pt rows three stacked rows are rare (119 touches → 45 → 29) and the flag becomes mostly "the extreme rows are heavy" (56 → 122 → 154), which is a bad sign at every row size.
- What holds at every row size: THIN extremes lean good (small in H1), HEAVY extremes and DIV lean bad, TRAPPED and STACKED-against separate nothing. [M]
- No standard row size exists for NIFTY futures. I am not picking one. 2-pt is her own Dext setting, so that is the one to log forward.

## 6. Controls

- **Random prices.** The same flags on 2,134 touches of random prices: absorption present +474 / +10,544 (776 trades), absent −1,269 / +11,809 (654 trades). No separation there. So the 2-pt absorption split is something seen at the LVN and not at any price. [M]
- **The phase.** At random prices the same fade made about +27 a trade in H2 and lost in H1; the LVN fade made about +18 a trade in H2. H2 paid anyone who faded a level after two bars. The plus signs in H2 are the market, not the flag. [M]
- **Dext vs the old tape**, 80 touches on 13 days that have both: ANY agrees on 78, absorption on 72. The flags do not depend on which recorder is used. [M]
- **1-min Dext "absorbed 3 min after"** (the read from the first LVN note): 15 trades, +346 / −162. Still nothing. [M]

---

## Verdicts

| Idea | Verdict | Number |
|---|---|---|
| **Her rule: take on any of the four, skip on nothing** | **NO as a filter** | flag on 199 of 214 touches; 60 trades → 59, +1,512 → +1,513 |
| Her rule on zone signals at an LVN | **can't say** | skips 7 of 37 (6 stopped), +635 → +761, random as good 153 of 500 |
| A flag makes the LVN signal a good trade | **NO** | 30 flagged signals, 19 stopped, −121 alone |
| **Absorption at the LVN, 2-pt rows** | **CANDIDATE, log only** | +662 / +2,269 vs −547 / −459; path random 1 of 500; **turns over at 4 and 5-pt rows** |
| Exhaustion as coded (DIV or THIN) | **NO** | the DIV half is negative in both halves (−79 / −471) |
| THIN extreme rows | **CANDIDATE, log only** | same direction at 2, 4 and 5-pt rows; H1 lift small |
| Stacked imbalance against the push | **can't say** | 30 touches at 2-pt (3 in H1), 6 and 3 at 4 and 5-pt |
| Trapped traders | **NO** | present +238 / +265, absent −123 / +1,545; path random 378 of 500 |
| Extreme rows heavy with pushers | **NO (a warning if anything)** | negative at 4 and 5-pt in both halves |
| KEEP from the first note | **KEEP** | 1st touch reacts (21 path trades, +599 / +390 here too); 3rd+ is weak in H1 (−206) |

**What I would do [I].** Do not use "any flag" as the gate: it never says skip. From Monday log every LVN touch with the
four flags and their parts on her 2-pt rows, plus the same on 4-pt rows, and look only at two lines: absorption (pushers
stacked into the level, bar closed off it) and the rare "no flag by entry" zone signal.

**Forward pass bar (set now, before any new data).**

- **Absorption at the LVN, 2-pt rows.** Read at 60 new trades with absorption and 60 without (about 40 sessions). PASS only if all four hold: with-absorption is positive and without is negative in **both** halves of the new sample; the whole-path line beats random keeps (25 or fewer of 500 as good); and the 4-pt run points the **same way**. Any one fails: drop it.
- **Her rule on zone signals.** Needs 15 new no-flag-by-entry signals (under 15 is inconclusive; at 7 in 28 days that is about 60 sessions). PASS if those 15 lose points alone and skipping them beats random skips (25 or fewer of 500).
- **"Any flag" on bare touches.** No bar: a no-flag touch is too rare to ever fill a sample.

**Limits.** 28 days with a readable touch, one market phase; the halves are the only out-of-sample check and H2 was a
fade-friendly stretch at any price. Touch counts overlap inside a day; one trend day can carry half a column. About 60
present/absent rows were read at three row sizes, so one row that pays in both halves (absorption at 2-pt) can be luck,
and its failure at 4 and 5-pt says treat it that way. The "parts" table and the row-size reading were looked at after
the outcomes. Entry is at the X1 close, 5–9 minutes after the touch; a faster trader would get a different fill. The
old tape is 5-min bars with some missing bars (10 touches unreadable). ux_NIFTY was left out (wrong aggressor side).
