# Her OI Flow tab's STRENGTH around the zone signals and on one-sided days (Sat 14 Nov 2026)

Her words: "suppose market is forming new high but the strength decreses or vice versa so like to see this difference and the
difference in there strenghth when the signal genrated . and whats the pattern before that and after that till what time is
maintained and paused in it . because some trend days i have its very one sided so that i usually dont take the opposite view
unless really showing some weakness".

Scripts `docs/setup-review/fable/oistrength.py` and `oistrength_union.py`; outputs `out/oistrength.txt`, `out/oistrength_union.txt`;
this file is built by `oistrength_report.py`. Read-only on everything else. **[M]** measured, **[I]** my reading.
Outcome = each zone signal **alone** (her stop, else held to 15:00), futures points. Strength is quoted as the tab shows it (percent).
Under 15 = too few (marked *).

**The short answer.**
1. Strength follows price. It peaks after the price extreme, not before it, and the flip comes about 50 minutes after the turn. It does not find the top or the bottom.
2. Divergence (a new day high with strength off its peak) does **not** mark the extreme. On the tab itself, price ran further after a divergence row than after a confirmed one.
3. Her trend-day instinct is half right. Fading a one-sided strength day loses a little. But "wait for weakness" is the wrong half: the 13 fades taken while strength was **shrinking** at the extreme all lost.
4. The one clear pattern: **the fades that work are the ones where strength is still building with the move.** When the tab was not building with the move at the trigger (strength against the move, or falling over the last 3 rows), 23 signals: won 0, lost 23, −627. Both halves of the days, both sides.
5. After the trigger, strength falling back is a hold confirmation, like price. It is not an early warning.
6. 51 days, three months. Everything is for the forward log; item 4 is the best candidate these three months have produced.

---

## 1. Days and how the rows were built

- **51 NIFTY days with a chain, 21 Aug – 13 Nov 2026. 34 are complete** (23 or more of the 15-min rows from 09:30, and 13 or more of her 17 strikes in every row).
- Not complete, used where a row exists: 26 Aug, 2–4, 7, 9, 10, 17, 18 Sep (late starts or gaps) · 1, 6, 8, 9, 12, 16, 19 Oct (10–14 strikes) · 3 Nov (22 rows).
- Rows are built as `chain_metrics.ChainState.oi_flow` builds them: as at each mark, call / put = the sum of each strike's cumulative day OI change, DIFF = put − call, STRENGTH = DIFF / max(|call|, |put|), + = bullish. Source: `data/chain` (the recorder's `oi_chg`), and `data/chain_backfill` for minutes the recorder missed.
- **Her 17 strikes against "all strikes in the snapshot": no difference** (median gap 0.1 points of strength). The recorder stores the 17 around ATM, so the two are the same set.
- **15-min and 5-min rows** were both run. Same picture; the tables below are her 15-min view and say where 5-min differs.
- The chain is **spot**; the zone signals are **futures**. Aligned by clock. A row is visible at its mark, so a signal reads a row that is 0 to 14 minutes old. No row after the trigger bar's end is used for an entry read.
- **176 zone signals** have a visible row: BIG 29 · SMALL 24 · FLAT 9 · QUICK stop 37 · SLOW stop 77. TRUE extreme 48 · FALSE 128.

**Words used below.** "With the move" = strength on the side of the move being faded: bullish strength at a SELL, bearish at a BUY.
Fixed before any outcome was read: rising / falling = more than 5 points over the last 3 rows · strong = 50 or more · flat = inside ±20 ·
divergence = a new day extreme of spot in the last 2 rows with strength 5 or more points below its day peak · one-sided day = 50 or more
with the move in every row since 09:45, at least 4 rows · weakness = fell in each of the last 2 rows.

---

## 2. Strength at the zone signal

Most signals arrive with strength building with the move: 105 of 135 readable signals were rising over the last 3 rows, and 115 of 176 were at their day peak. That is what a push into her zone does to the option book.

| Strength at the trigger, with the move [M] | Signals | 1st half of the days | 2nd half | BIG / QUICK / SLOW | TRUE |
|---|---|---|---|---|---|
| Strong with the move (50+) | 69 · won 24 · −202 | 35 · +312 | 34 · −515 | 10 / 14 / 29 | 16 |
| Mid with the move (20 to 50) | 54 · won 19 · **+1,115** | 28 · +239 | 26 · +876 | 13 / 7 / 25 | 21 |
| Flat (−20 to +20) | 40 · won 10 · −100 | 19 · +32 | 21 · −132 | 6 / 9 / 17 | 11 |
| **Against the move (−20 or lower)** | **13 · won 0 · −386*** | 7 · won 0 | 6 · won 0 | 0 / 7 / 6 | 0 |

| Its change over the last 3 rows [M] | Signals | 1st half | 2nd half | BIG / QUICK / SLOW | TRUE |
|---|---|---|---|---|---|
| Rising with the move | 105 · won 37 · +295 | 49 · +388 | 56 · −93 | 17 / 20 / 42 | 29 |
| Flat | 17 · won 4 · +16 | 12* | 5* | 3 / 3 / 9 | 4 |
| **Falling** | **13 · won 0 · −310*** | 7 · won 0 | 6 · won 0 | 0 / 7 / 5 | 0 |

| Other columns [M] | With | Without |
|---|---|---|
| CHG IN DIR of the last row, with the move | 145 · won 44 · +442 | against: 31 · won 9 · −15 |
| Rows since strength peaked: at the peak now | 115 · won 37 · +469 | 3+ rows ago: 32 · won 6 · −320 |
| \|DIFF\| under 100 lakh / 100–300 / 300+ | 64 · +193 / 57 · +444 / 55 · −210 | no order |
| Sentiment flipped in the last 60 min | 57 · won 20 · +446 (both halves +256 / +190; TRUE 23) | never flipped today: 89 · won 23 · −43 |
| 2 or more flips so far today | 34 · won 15 · +580 | 0 flips: 89 · −43 |

By side [M]: a **BUY fade under strong bearish strength: 40 · won 9 · −511**, negative in both halves (−106, −406). A SELL fade under strong bullish strength: 29 · won 15 · +309 (+418, −109). In these three months the one-way days that hurt were the falling ones.

### The pattern that stands out: NOT BUILDING

Put the two losing rows together. **At the trigger, strength is against the move (−20 or lower) or has fallen more than 5 points over the last 3 rows.**

| NOT BUILDING [M] | Signals | Result alone |
|---|---|---|
| All | 23, on 16 days | won 0 · lost 23 · **−627** |
| 1st half of the days / 2nd half | 13 / 10 | won 0 · −292 / won 0 · −335 |
| BUY / SELL | 11 / 12 | −268 / −359 |
| QUICK stop / SLOW stop | 12 / 11 | |
| The rest (strength building with the move, or flat) | 153 | won 53 · **+1,055** |

Whole path on the chain days, her hold + trail on [M, `oistrength_union.py`]:

| Line | As it is | Skipping NOT BUILDING | 1st half | 2nd half | Random skips that did as well |
|---|---|---|---|---|---|
| Current plan (DEEP) | 93 trades · 45 stops · +1,210 · dd 240 | 87 · 40 stops · **+1,549** · dd 231 | +790 → +860 | +420 → +689 | 3 of 300 |
| Her plan without DEEP | 155 trades · 76 stops · +1,500 · dd 279 | 138 · 62 stops · **+2,154** · dd 245 | +828 → +1,136 | +672 → +1,018 | 0 of 300 |

**In trader words.** When price is at her 2σ extreme and the option writers are *not* leaning with that move (they are positioned the
other way, or they have started backing off), the move is not being paid for by a crowd that can be trapped. Somebody is getting
squeezed, and a squeeze keeps going. When the writers are still piling in with the move and it stalls, they are the fuel for the leg back.
It is the same story the futures delta told twice: a push still paying up is the better fade [I].

**The honest caveats.** The two halves of the rule were each fixed before the outcomes were read; joining them was done after.
23 signals, 51 days, one market phase. It is a skip of about one signal every two days.

---

## 3. Divergence at the extremes

### 3a. At her zone signals

| In the last 2 rows [M] | Signals | 1st half | 2nd half | BIG / QUICK / SLOW | TRUE |
|---|---|---|---|---|---|
| New day extreme, strength at its peak (confirmed break) | 128 · won 42 · +559 | 63 · +768 | 65 · −209 | 24 / 26 / 54 | 37 |
| New day extreme, strength off its peak (**divergence**) | 26 · won 8 · +118 | 10* · −89 | 16 · +207 | 4 / 5 / 10 | 9 |
| No new day extreme | 22 · won 3 · −249 | 16 · −252 | 6* | 1 / 6 / 13 | 2 |

Divergence does not pick the winners (26 · +118 against 128 · +559). On 5-min rows it is worse: 18 · won 4 · −184.

### 3b. On the tab itself: every 15-min row that printed a DHB or DLB (no zone signal needed)

| Row [M] | Rows | It was the day's extreme (spot went no more than 10 pts further) | Median further run | Median reversal by 15:00 |
|---|---|---|---|---|
| Divergence (strength 5+ points off its peak) | 72 | 22 | 46 pts | −18 (price went on) |
| Confirmed (strength at its peak) | 258 | 75 | 30 pts | 0 |
| Divergence of 15+ points | 11* | 1 | 125 pts | −88 |
| DHB: divergence / confirmed | 26 / 130 | 7 / 41 | 58 / 28 pts | −15 / +5 |
| DLB: divergence / confirmed | 46 / 128 | 15 / 34 | 38 / 33 pts | −18 / −17 |

**The answer.** A new high with strength falling was the day's high 22 times in 72. A new high with strength still rising was the day's
high 75 times in 258. That is the same share. After a divergence row price ran further, not less. So no: the divergence does not mark
the true extreme, and it gives no early warning. Her screenshot day (strength −89% shrinking to −51% while the lows stopped, then the
flip) is real and it happens, but the shrinking came **after** price had stopped falling. It described the turn; it did not announce it.

---

## 4. Before and after the trigger

Strength with the move, 5-min rows, medians [M]:

| Group | −60 min | −45 | −30 | −15 | 0 | +15 | +30 | +45 | +60 |
|---|---|---|---|---|---|---|---|---|---|
| BIG (29) | +5 | +11 | +23 | +28 | +42 | +35 | +23 | +17 | +11 |
| QUICK stop (37) | +31 | +22 | +12 | +27 | +35 | +36 | +43 | +48 | +43 |
| SLOW stop (77) | −4 | +9 | +15 | +24 | +39 | +29 | +26 | +40 | +41 |
| TRUE extreme (48) | +1 | +12 | +23 | +29 | +44 | +30 | +22 | +17 | +1 |
| FALSE extreme (128) | +2 | +13 | +17 | +29 | +42 | +39 | +44 | +48 | +47 |

- **Before:** the same in every group. Strength builds about 20 to 40 points with the move over the hour into the trigger and stands near +40 at it.
- **After, on winners:** strength falls back at once: 42 → 35 → 23 → 11 over the hour (true extremes 44 → 30 → 22 → 1).
- **After, on quick stops:** it keeps building: 35 → 36 → 43 → 48.
- **After, on slow stops:** it dips for 30 minutes (39 → 29 → 26), then rebuilds (40, 41). Same shape as the price: looks like a winner, then is not.
- **As a live hold read** [M], trades still alive 30 minutes after the trigger: strength moved 5+ points her way 64 · won 30 · +1,940 · 19 ended BIG. Flat 32 · won 18 · +471 · 8 BIG. Moved with the move 5* (too few). It confirms; it comes with the price, not ahead of it.

### How long a strength regime lasts, and the pause before a turn (34 complete days) [M]

- 105 regimes (a regime = a run of rows with the same sign). Days with 1 regime all day: 8 · 2 regimes: 6 · 3: 9 · 4 or more: 11.
- A regime lasts a median 75 minutes. The 71 that ended in a flip lasted 60 minutes and peaked at a median 27%.
- **The pause before a flip:** a median 1 shrinking row. 23 flips had 2 or more shrinking rows first; 28 had none.
- **Strong regimes (50%+) that still flipped: 10*.** These are her screenshot: a median 3 shrinking rows, and 98 minutes from the peak to the flip.
- **Which comes first:** the price extreme came a median 53 minutes before the flip; strength peaked 30 minutes before the flip. Strength peaked before the price extreme in only 11 of 71 regimes. Strength lags price by a median 9 minutes at the peak and about 50 minutes at the flip.

---

## 5. Her trend days

One-sided day = strength 50%+ with the move in every row from 09:45 to the signal (at least 4 rows).

| [M] | Signals | 1st half | 2nd half | BIG / QUICK / SLOW |
|---|---|---|---|---|
| Fade against a one-sided strength day | 17, on 7 days · won 6 · lost 11 · −135 | 9* · −82 | 8* · −53 | 1 / 5 / 6 |
| Not one-sided | 159 · won 47 · +563 | 80 · +509 | 79 · +54 | 28 / 32 / 71 |
| One-sided, with weakness (fell 2 rows running) | 1* | | | too few to tell |
| One-sided, no weakness | 16 · won 6 · −116 | | | |

Against her TREND check (VWAP untouched 120+ minutes) [M]:

| | One-sided strength: yes | One-sided strength: no |
|---|---|---|
| TREND: yes | 10* · won 6 · +38 | 21 · won 6 · −253 |
| TREND: no | **7* · won 0 · lost 7 · −174** | 138 · won 41 · +816 |

Days with a one-sided signal: 7. Days with a TREND signal: 20. Both: 5.

**The answer.**
- **Do fades against a one-sided strength day lose?** A little: 17 signals, −135, one big winner. Too small to be a rule, but it leans her way in both halves. Skipping them on the path moves the current plan from +1,210 to +1,325 (9 deep signals; 27 of 200 random skips did as well).
- **Does "weakness" make the counter-signal good?** There is almost no case: 1 signal on a one-sided day showed it. Across all days, the fades taken while strength was shrinking (13) or already against the move (13) all lost. So on these three months the answer is no, and it points the other way: weakness at the extreme went with a squeeze, not a turn.
- **Same days as TREND?** Mostly different. They overlap on 5 days. The 7 one-sided signals TREND did not catch all lost (−174, too few). So the tab sees some one-way days that the VWAP clock misses, and it is worth a line on the ticket.

---

## 6. Which patterns are clear, which are noise

| Pattern | Verdict |
|---|---|
| NOT BUILDING at the trigger (against the move, or falling 3 rows): 23 · won 0 · −627 | **Clear on these days.** Both halves, both sides, 0 of 300 random. Top candidate. |
| Mid strength with the move (20–50): 54 · +1,115 | Leans right in both halves. Not a rule by itself. |
| BUY fade under strong bearish strength: 40 · −511 | Both halves negative. A caution on falling one-way days. |
| Strength falling back after the trigger | Clear, as a hold confirmation. Lags price. |
| Sentiment flipped in the last hour / 2+ flips today: +446 / +580 | Leans right both halves: rotation days are where fades pay. |
| One-sided day | Leans her way, small. |
| Divergence (new extreme, strength off its peak) | **Noise as a turn sign.** Same share of true extremes as a confirmed break. |
| \|DIFF\| size, PCR level, CHG IN DIR sign | Noise. |
| 5-min rows against 15-min | Same picture. 15-min is enough. |
| Her 17 strikes against all strikes | Identical. |

---

## 7. Plan, forward log and rating

- **The plan's rules do not change today.** 51 days cannot make a rule.
- **Goes on the trigger ticket now, as information:** "OI FLOW: building with the move ✓ / NOT BUILDING ✗" (strength with the move, and its 3-row change), and "ONE-SIDED since 09:45" when it is.
- **Forward log, with the pass bar set now:**
  1. **NOT BUILDING.** After 20 more flagged signals: if they are net negative alone and fewer than 5 of them won, it becomes a proposed skip. Otherwise it is dropped. This is the first candidate to come out of the option data, and the only one in all this work with no winner in the flagged group.
  2. **One-sided strength day** beside her TREND check: 30 flagged signals before it may be proposed.
  3. **Strength 30 minutes after the trigger** (moved her way or not) on the HOLD line, next to the 15-minute check.
- **What does not go anywhere:** divergence as a top or bottom read, DIFF size, PCR, CHG IN DIR.
- **Rating: unchanged** (overall 6; location 8, filter 3, management 6, automation 7, evidence 5). If NOT BUILDING holds forward, the filter moves up.

## 8. Limits

- 51 days, 34 complete, 21 Aug – 13 Nov 2026: one market phase, no design year and no holdout year. The halves are the only out-of-sample check.
- The NOT BUILDING union was joined after its two parts were seen. Each part alone is 13 signals (too few).
- A 15-min row is up to 14 minutes old at the trigger. On the live tab she sees the same age.
- Spot rows against futures signals, aligned by clock.
- Each signal is taken alone, in futures points, held to 15:00.

## 9. Every signal with a visible row (176 rows, her 15-min view)

Row read = the mark of the last row visible at the trigger bar's end. Strength = as the tab shows it. With the move = the same number turned so + agrees with the move being faded. 3-row and last-row change are in points of strength, with the move (? = fewer than 4 rows yet). Break: CONF = a new day extreme in the last 2 rows with strength at its peak, DIV = a new day extreme with strength 5+ points off its peak, · = no new extreme. CHG IN DIR is the last row's, in lakh, with the move. Alone = her stop, else 15:00. All [M].

| Day | Trigger | Side | Group | Extreme | Depth | Alone | Row read | Strength | With the move | 3-row change | Last-row change | Day peak (with the move) | Break | One-sided | CHG IN DIR | PCR | Flips so far |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 08-21 | 09:42 | BUY | FLAT | false | shal | -6 | 09:45 | -42% | +42 | ? | -18 | +60 | DIV | · | -31 | 0.58 | 0 |
| 08-21 | 10:33 | SELL | SLOW | false | shal | -11 | 10:30 | +7% | +7 | +49 | +19 | +7 | · | · | +72 | 1.07 | 1 |
| 08-24 | 10:15 | BUY | SLOW | false | shal | -17 | 10:15 | -37% | +37 | +30 | +7 | +39 | CONF | · | +61 | 0.63 | 0 |
| 08-24 | 11:39 | BUY | SLOW | false | shal | -15 | 11:30 | -76% | +76 | +52 | +4 | +76 | CONF | · | +97 | 0.24 | 0 |
| 08-25 | 10:30 | BUY | BIG | TRUE | shal | +106 | 10:30 | -60% | +60 | +60 | +13 | +60 | CONF | · | +158 | 0.40 | 1 |
| 08-26 | 09:48 | SELL | BIG | TRUE | DEEP | +107 | 09:45 | +39% | +39 | ? | +18 | +39 | CONF | · | +51 | 1.65 | 0 |
| 08-26 | 10:30 | BUY | SLOW | false | DEEP | -22 | 10:30 | -47% | +47 | +87 | +39 | +47 | CONF | · | +117 | 0.53 | 1 |
| 08-26 | 11:33 | BUY | SLOW | false | DEEP | -19 | 11:15 | -42% | +42 | -6 | +1 | +47 | · | · | +9 | 0.58 | 1 |
| 08-26 | 12:33 | BUY | SLOW | false | DEEP | -22 | 11:15 | -42% | +42 | -6 | +1 | +47 | · | · | +9 | 0.58 | 1 |
| 08-26 | 13:30 | BUY | QUICK | false | shal | -14 | 11:15 | -42% | +42 | -6 | +1 | +47 | · | · | +9 | 0.58 | 1 |
| 08-27 | 11:03 | BUY | QUICK | false | shal | -20 | 11:00 | -77% | +77 | +9 | +5 | +77 | CONF | 1-SIDED | +42 | 0.23 | 0 |
| 08-31 | 10:03 | BUY | BIG | TRUE | DEEP | +68 | 10:00 | -65% | +65 | ? | +10 | +65 | CONF | · | +148 | 0.35 | 0 |
| 08-31 | 10:27 | BUY | SLOW | false | shal | -18 | 10:30 | -63% | +63 | +8 | +1 | +65 | CONF | 1-SIDED | +61 | 0.37 | 0 |
| 08-31 | 12:57 | SELL | SLOW | false | shal | -13 | 13:00 | +16% | +16 | +5 | -1 | +16 | · | · | -2 | 1.19 | 1 |
| 09-01 | 10:03 | BUY | SLOW | TRUE | shal | -20 | 10:00 | -44% | +44 | ? | +28 | +44 | CONF | · | +440 | 0.56 | 1 |
| 09-01 | 11:36 | SELL | BIG | TRUE | DEEP | +180 | 11:30 | +59% | +59 | +59 | +11 | +59 | CONF | · | +250 | 2.46 | 2 |
| 09-01 | 13:57 | BUY | QUICK | false | shal | -18 | 14:00 | -63% | +63 | +67 | +26 | +63 | CONF | · | +539 | 0.37 | 3 |
| 09-01 | 14:27 | BUY | FLAT | false | shal | -19 | 14:30 | -76% | +76 | +38 | -0 | +76 | CONF | · | -34 | 0.24 | 3 |
| 09-02 | 12:12 | BUY | SMALL | TRUE | shal | +24 | 12:15 | -54% | +54 | ? | +7 | +54 | CONF | · | +38 | 0.46 | 0 |
| 09-02 | 12:45 | SELL | QUICK | false | DEEP | -20 | 12:45 | -33% | -33 | +13 | +17 | -33 | CONF | · | +93 | 0.67 | 0 |
| 09-02 | 13:30 | SELL | SLOW | false | DEEP | -20 | 13:30 | +0% | +0 | +34 | +9 | +0 | CONF | · | +28 | 1.00 | 1 |
| 09-02 | 14:24 | SELL | QUICK | false | DEEP | -29 | 14:15 | +14% | +14 | +14 | +7 | +14 | CONF | · | +24 | 1.16 | 1 |
| 09-02 | 14:36 | SELL | BIG | false | DEEP | +30 | 14:30 | +12% | +12 | +3 | -2 | +14 | CONF | · | -9 | 1.14 | 1 |
| 09-03 | 10:45 | BUY | QUICK | false | shal | -17 | 10:45 | +25% | -25 | ? | +47 | -25 | CONF | · | +152 | 1.33 | 0 |
| 09-03 | 11:18 | BUY | SLOW | false | DEEP | -29 | 11:15 | -32% | +32 | +103 | +22 | +32 | CONF | · | +60 | 0.68 | 1 |
| 09-03 | 12:51 | BUY | SLOW | false | DEEP | -26 | 12:45 | -54% | +54 | +40 | +4 | +54 | CONF | · | +31 | 0.46 | 1 |
| 09-04 | 09:45 | BUY | SMALL | TRUE | DEEP | +17 | 09:45 | +8% | -8 | ? | +4 | -8 | CONF | · | +4 | 1.08 | 0 |
| 09-04 | 10:09 | SELL | SLOW | false | DEEP | -25 | 10:00 | +57% | +57 | ? | +50 | +57 | CONF | · | +281 | 2.34 | 0 |
| 09-04 | 11:42 | SELL | BIG | false | shal | +43 | 11:45 | +87% | +87 | +19 | +15 | +87 | CONF | · | +172 | 7.68 | 0 |
| 09-07 | 11:21 | BUY | SLOW | false | shal | -15 | 11:15 | +0% | -0 | +0 | +0 | -0 | CONF | · | +0 | ? | 0 |
| 09-07 | 13:00 | BUY | FLAT | false | shal | -1 | 13:00 | +0% | -0 | +0 | +0 | -0 | CONF | · | +0 | ? | 0 |
| 09-09 | 12:24 | BUY | FLAT | TRUE | shal | -6 | 12:15 | -48% | +48 | +58 | +24 | +48 | CONF | · | +128 | 0.52 | 1 |
| 09-09 | 13:09 | SELL | SLOW | false | shal | -20 | 13:00 | +27% | +27 | +75 | +11 | +27 | CONF | · | +46 | 1.38 | 2 |
| 09-10 | 09:57 | SELL | SLOW | false | shal | -34 | 10:00 | +4% | +4 | ? | +17 | +4 | CONF | · | +30 | 1.04 | 1 |
| 09-10 | 10:15 | BUY | SLOW | false | DEEP | -26 | 10:15 | -30% | +30 | ? | +34 | +30 | CONF | · | +77 | 0.70 | 2 |
| 09-10 | 10:51 | SELL | SLOW | false | shal | -32 | 10:45 | -4% | -4 | -8 | +22 | +4 | · | · | +53 | 0.96 | 2 |
| 09-10 | 11:00 | BUY | SLOW | false | DEEP | -17 | 11:00 | -28% | +28 | -2 | +24 | +30 | · | · | +63 | 0.72 | 2 |
| 09-10 | 11:18 | SELL | SLOW | false | DEEP | -24 | 11:15 | -27% | -27 | -1 | +1 | +4 | · | · | +1 | 0.73 | 2 |
| 09-10 | 12:30 | SELL | BIG | TRUE | DEEP | +89 | 12:30 | +51% | +51 | +62 | +11 | +51 | CONF | · | +48 | 2.04 | 5 |
| 09-10 | 13:12 | BUY | SLOW | false | shal | -30 | 13:15 | +41% | -41 | -1 | +10 | +30 | · | · | +48 | 1.69 | 5 |
| 09-10 | 13:36 | BUY | SLOW | false | shal | -16 | 13:30 | +44% | -44 | +7 | -3 | +30 | · | · | -12 | 1.78 | 5 |
| 09-10 | 14:27 | BUY | QUICK | false | DEEP | -17 | 14:30 | +5% | -5 | +27 | +8 | +30 | · | · | +21 | 1.06 | 5 |
| 09-11 | 09:54 | BUY | BIG | TRUE | DEEP | +167 | 09:45 | -39% | +39 | ? | +1 | +39 | CONF | · | +52 | 0.61 | 0 |
| 09-11 | 10:03 | BUY | BIG | TRUE | DEEP | +149 | 10:00 | -34% | +34 | ? | -4 | +39 | CONF | · | -5 | 0.66 | 0 |
| 09-11 | 10:27 | SELL | SLOW | false | DEEP | -31 | 10:30 | +27% | +27 | +66 | +22 | +27 | CONF | · | +141 | 1.37 | 1 |
| 09-11 | 10:48 | SELL | SLOW | false | DEEP | -29 | 10:45 | +29% | +29 | +63 | +2 | +29 | CONF | · | +18 | 1.41 | 1 |
| 09-11 | 11:48 | SELL | SLOW | false | shal | -22 | 11:45 | +49% | +49 | +26 | -2 | +50 | CONF | · | +1 | 1.95 | 1 |
| 09-11 | 14:06 | SELL | FLAT | false | DEEP | -7 | 14:00 | +50% | +50 | +11 | +11 | +50 | CONF | · | +84 | 1.99 | 1 |
| 09-11 | 14:36 | SELL | SMALL | false | shal | +5 | 14:30 | +58% | +58 | +19 | -3 | +61 | CONF | · | -60 | 2.39 | 1 |
| 09-15 | 10:09 | BUY | SLOW | false | DEEP | -33 | 10:00 | -67% | +67 | ? | +30 | +67 | CONF | · | +448 | 0.33 | 0 |
| 09-15 | 10:57 | BUY | QUICK | false | shal | -18 | 11:00 | -72% | +72 | +10 | +8 | +72 | CONF | · | +242 | 0.28 | 0 |
| 09-15 | 14:36 | BUY | QUICK | false | shal | -19 | 14:30 | -84% | +84 | +15 | +8 | +84 | CONF | · | +116 | 0.16 | 0 |
| 09-16 | 13:12 | SELL | SMALL | TRUE | shal | +48 | 13:15 | +67% | +67 | +13 | +8 | +67 | · | · | +41 | 3.04 | 0 |
| 09-17 | 10:18 | SELL | SLOW | TRUE | DEEP | -31 | 10:15 | +51% | +51 | ? | +49 | +51 | CONF | · | +120 | 2.04 | 1 |
| 09-17 | 11:12 | BUY | BIG | TRUE | shal | +46 | 11:15 | -33% | +33 | +74 | +37 | +33 | CONF | · | +79 | 0.67 | 2 |
| 09-17 | 12:30 | SELL | BIG | TRUE | DEEP | +74 | 12:30 | +67% | +67 | +100 | +12 | +67 | CONF | · | +63 | 3.03 | 3 |
| 09-18 | 11:09 | BUY | SLOW | false | shal | -15 | 11:00 | -30% | +30 | +18 | +4 | +30 | CONF | · | +29 | 0.70 | 0 |
| 09-18 | 12:48 | SELL | QUICK | false | shal | -18 | 11:00 | -30% | -30 | -18 | -4 | -12 | · | · | -29 | 0.70 | 0 |
| 09-18 | 14:12 | SELL | QUICK | false | DEEP | -22 | 13:30 | -6% | -6 | +20 | +0 | -6 | CONF | · | +1 | 0.94 | 0 |
| 09-18 | 14:36 | SELL | QUICK | false | DEEP | -20 | 14:30 | +32% | +32 | +63 | +39 | +32 | CONF | · | +219 | 1.48 | 1 |
| 09-22 | 09:57 | SELL | BIG | TRUE | DEEP | +94 | 10:00 | -4% | -4 | ? | +4 | -4 | CONF | · | +30 | 0.96 | 0 |
| 09-22 | 11:12 | BUY | SLOW | false | DEEP | -40 | 11:15 | -62% | +62 | +50 | -4 | +65 | CONF | · | -33 | 0.38 | 2 |
| 09-22 | 12:03 | BUY | SLOW | false | shal | -18 | 12:00 | -62% | +62 | +0 | +11 | +65 | CONF | · | +191 | 0.38 | 2 |
| 09-22 | 14:09 | BUY | SMALL | TRUE | DEEP | +28 | 14:00 | -80% | +80 | +19 | +18 | +80 | CONF | · | +261 | 0.20 | 2 |
| 09-23 | 09:57 | BUY | SMALL | TRUE | DEEP | +37 | 10:00 | -17% | +17 | ? | +3 | +17 | CONF | · | +11 | 0.83 | 1 |
| 09-23 | 10:15 | BUY | SMALL | TRUE | shal | +22 | 10:15 | -10% | +10 | +13 | -7 | +17 | DIV | · | -17 | 0.90 | 1 |
| 09-23 | 10:24 | SELL | QUICK | false | shal | -15 | 10:15 | -10% | -10 | -13 | +7 | +4 | · | · | +17 | 0.90 | 1 |
| 09-23 | 11:15 | SELL | QUICK | false | shal | -18 | 11:15 | +40% | +40 | +24 | +1 | +40 | CONF | · | -4 | 1.66 | 2 |
| 09-23 | 12:24 | SELL | SMALL | false | shal | +23 | 12:15 | +63% | +63 | +22 | +15 | +63 | CONF | · | +83 | 2.69 | 2 |
| 09-24 | 09:57 | BUY | SLOW | false | shal | -21 | 10:00 | -111% | +111 | ? | -7 | +128 | DIV | · | +44 | -0.11 | 0 |
| 09-24 | 10:30 | BUY | SLOW | false | DEEP | -33 | 10:30 | -106% | +106 | -12 | +1 | +128 | DIV | 1-SIDED | +56 | -0.06 | 0 |
| 09-24 | 12:00 | BUY | SLOW | false | DEEP | -25 | 12:00 | -108% | +108 | -0 | +1 | +128 | DIV | 1-SIDED | +30 | -0.08 | 0 |
| 09-24 | 13:00 | BUY | SLOW | false | DEEP | -18 | 13:00 | -108% | +108 | +3 | -1 | +128 | DIV | 1-SIDED | +14 | -0.08 | 0 |
| 09-24 | 13:30 | BUY | QUICK | false | DEEP | -22 | 13:30 | -113% | +113 | +4 | +6 | +128 | DIV | 1-SIDED | +64 | -0.13 | 0 |
| 09-24 | 14:00 | BUY | SMALL | TRUE | DEEP | +14 | 14:00 | -115% | +115 | +9 | -0 | +128 | DIV | 1-SIDED | +13 | -0.15 | 0 |
| 09-24 | 14:30 | BUY | SMALL | TRUE | shal | +32 | 14:30 | -114% | +114 | -2 | -2 | +128 | DIV | 1-SIDED | -54 | -0.14 | 0 |
| 09-25 | 09:54 | BUY | SLOW | false | shal | -34 | 09:45 | -3% | +3 | ? | +35 | +3 | CONF | · | +103 | 0.97 | 1 |
| 09-25 | 13:00 | BUY | BIG | TRUE | DEEP | +93 | 13:00 | -15% | +15 | +20 | +28 | +15 | CONF | · | +130 | 0.85 | 5 |
| 09-25 | 14:39 | SELL | SMALL | false | shal | +12 | 14:30 | +59% | +59 | +75 | -3 | +61 | CONF | · | -24 | 2.42 | 6 |
| 09-28 | 09:48 | BUY | SLOW | false | shal | -34 | 09:45 | -85% | +85 | ? | +7 | +85 | CONF | · | +226 | 0.15 | 0 |
| 09-28 | 14:45 | BUY | SMALL | false | shal | +8 | 14:45 | -90% | +90 | +19 | +7 | +90 | CONF | 1-SIDED | +88 | 0.10 | 0 |
| 09-29 | 12:18 | SELL | SMALL | TRUE | shal | +48 | 12:15 | +37% | +37 | +27 | +12 | +37 | CONF | · | +133 | 1.58 | 1 |
| 09-30 | 09:48 | SELL | QUICK | false | shal | -32 | 09:45 | -32% | -32 | ? | -24 | -8 | DIV | · | -70 | 0.68 | 0 |
| 09-30 | 09:54 | BUY | SLOW | false | DEEP | -38 | 09:45 | -32% | +32 | ? | +24 | +32 | · | · | +70 | 0.68 | 0 |
| 09-30 | 10:27 | SELL | SLOW | TRUE | DEEP | -17 | 10:30 | +12% | +12 | +44 | +26 | +12 | CONF | · | +70 | 1.13 | 1 |
| 09-30 | 10:48 | BUY | QUICK | false | shal | -14 | 10:45 | -21% | +21 | +1 | +32 | +32 | · | · | +93 | 0.79 | 2 |
| 09-30 | 11:27 | BUY | SLOW | TRUE | DEEP | -43 | 11:30 | -45% | +45 | +25 | +14 | +45 | CONF | · | +62 | 0.55 | 2 |
| 09-30 | 13:03 | SELL | BIG | TRUE | DEEP | +177 | 13:00 | +30% | +30 | +56 | +23 | +30 | CONF | · | +70 | 1.43 | 3 |
| 09-30 | 14:45 | BUY | SMALL | false | DEEP | +9 | 14:45 | -66% | +66 | +52 | +19 | +66 | CONF | · | +108 | 0.34 | 4 |
| 10-01 | 10:12 | SELL | BIG | TRUE | DEEP | +173 | 10:15 | +8% | +8 | +49 | +32 | +8 | CONF | · | +59 | 1.09 | 1 |
| 10-01 | 10:39 | SELL | BIG | TRUE | DEEP | +186 | 10:30 | -6% | -6 | +9 | -15 | +8 | DIV | · | -28 | 0.94 | 2 |
| 10-01 | 13:00 | BUY | SLOW | TRUE | DEEP | -80 | 13:00 | -94% | +94 | +37 | +15 | +94 | CONF | · | +106 | 0.06 | 4 |
| 10-05 | 09:51 | SELL | BIG | TRUE | DEEP | +93 | 09:45 | +47% | +47 | ? | +20 | +47 | CONF | · | +188 | 1.89 | 0 |
| 10-05 | 10:30 | BUY | SLOW | false | DEEP | -62 | 10:30 | +4% | -4 | +43 | +35 | -4 | CONF | · | +241 | 1.04 | 0 |
| 10-05 | 10:57 | BUY | SLOW | false | DEEP | -44 | 11:00 | -18% | +18 | +57 | +15 | +18 | CONF | · | +96 | 0.82 | 1 |
| 10-05 | 11:27 | BUY | SLOW | false | DEEP | -50 | 11:30 | -11% | +11 | +9 | +4 | +18 | DIV | · | +27 | 0.89 | 1 |
| 10-05 | 11:54 | BUY | QUICK | false | DEEP | -28 | 11:45 | -2% | +2 | -16 | -9 | +18 | DIV | · | -62 | 0.98 | 1 |
| 10-05 | 12:27 | BUY | SMALL | TRUE | DEEP | +43 | 12:30 | -35% | +35 | +33 | -2 | +37 | CONF | · | -4 | 0.65 | 1 |
| 10-06 | 09:42 | SELL | QUICK | false | shal | -24 | 09:45 | +48% | +48 | ? | +20 | +48 | CONF | · | +340 | 1.92 | 0 |
| 10-06 | 10:03 | SELL | SLOW | false | shal | -31 | 10:00 | +68% | +68 | ? | +20 | +68 | CONF | · | +371 | 3.14 | 0 |
| 10-06 | 12:54 | SELL | SMALL | false | shal | +38 | 12:45 | +71% | +71 | +5 | +6 | +71 | CONF | · | +102 | 3.48 | 0 |
| 10-07 | 09:42 | BUY | SLOW | false | DEEP | -40 | 09:45 | -37% | +37 | ? | +14 | +37 | CONF | · | +37 | 0.63 | 0 |
| 10-07 | 10:09 | BUY | SLOW | TRUE | DEEP | -56 | 10:00 | -30% | +30 | ? | -7 | +37 | DIV | · | -7 | 0.70 | 0 |
| 10-07 | 10:15 | BUY | SLOW | TRUE | shal | -58 | 10:15 | -27% | +27 | +4 | -3 | +37 | DIV | · | +4 | 0.73 | 0 |
| 10-07 | 10:33 | SELL | SLOW | false | DEEP | -49 | 10:30 | -10% | -10 | +26 | +17 | -10 | CONF | · | +50 | 0.90 | 0 |
| 10-07 | 11:09 | SELL | SLOW | false | DEEP | -18 | 11:00 | -0% | -0 | +26 | +13 | -0 | CONF | · | +33 | 1.00 | 0 |
| 10-07 | 12:09 | SELL | BIG | TRUE | DEEP | +95 | 12:00 | +12% | +12 | -1 | +0 | +13 | · | · | +1 | 1.14 | 1 |
| 10-07 | 13:15 | BUY | SMALL | TRUE | DEEP | +5 | 13:15 | -49% | +49 | +49 | +41 | +49 | CONF | · | +162 | 0.51 | 2 |
| 10-08 | 09:48 | BUY | SLOW | false | DEEP | -34 | 09:45 | -57% | +57 | ? | +5 | +57 | CONF | · | +43 | 0.43 | 0 |
| 10-08 | 10:45 | BUY | SLOW | false | DEEP | -40 | 10:45 | -74% | +74 | +10 | +10 | +74 | CONF | 1-SIDED | +62 | 0.26 | 0 |
| 10-08 | 11:30 | BUY | SLOW | false | DEEP | -38 | 11:30 | -92% | +92 | +18 | +19 | +92 | CONF | 1-SIDED | +133 | 0.08 | 0 |
| 10-08 | 12:27 | BUY | QUICK | false | shal | -27 | 12:30 | -95% | +95 | +4 | +3 | +95 | CONF | 1-SIDED | +24 | 0.05 | 0 |
| 10-08 | 12:42 | BUY | QUICK | false | shal | -23 | 12:45 | -96% | +96 | +6 | +1 | +96 | CONF | 1-SIDED | +41 | 0.04 | 0 |
| 10-09 | 10:15 | SELL | QUICK | false | shal | -48 | 10:15 | +108% | +108 | +39 | -3 | +111 | CONF | · | +66 | -12.15 | 0 |
| 10-09 | 14:27 | SELL | SMALL | false | shal | +9 | 14:00 | +102% | +102 | +8 | +7 | +111 | DIV | 1-SIDED | +47 | -51.42 | 0 |
| 10-12 | 10:33 | BUY | QUICK | false | shal | -16 | 10:30 | -61% | +61 | +16 | +11 | +61 | CONF | · | +108 | 0.39 | 0 |
| 10-12 | 11:21 | BUY | SLOW | false | shal | -26 | 11:15 | -88% | +88 | +28 | +19 | +88 | CONF | · | +256 | 0.12 | 0 |
| 10-16 | 10:36 | SELL | SMALL | false | shal | +20 | 10:30 | +33% | +33 | +61 | +18 | +33 | CONF | · | +107 | 1.49 | 1 |
| 10-19 | 12:24 | BUY | SLOW | false | shal | -31 | 12:15 | -55% | +55 | +47 | +13 | +62 | DIV | · | +187 | 0.45 | 0 |
| 10-19 | 13:39 | BUY | QUICK | false | shal | -30 | 13:30 | -72% | +72 | +15 | +17 | +72 | CONF | · | +327 | 0.28 | 0 |
| 10-21 | 09:45 | SELL | BIG | TRUE | DEEP | +384 | 09:45 | +42% | +42 | ? | +11 | +42 | CONF | · | +56 | 1.71 | 0 |
| 10-21 | 10:27 | BUY | SLOW | false | DEEP | -40 | 10:30 | +7% | -7 | +35 | +8 | -7 | CONF | · | +18 | 1.07 | 0 |
| 10-21 | 12:30 | BUY | SLOW | false | DEEP | -63 | 12:30 | -56% | +56 | +21 | +17 | +56 | CONF | · | +86 | 0.44 | 1 |
| 10-21 | 12:54 | BUY | QUICK | false | shal | -53 | 12:45 | -52% | +52 | +20 | -3 | +56 | CONF | · | -11 | 0.48 | 1 |
| 10-21 | 13:15 | BUY | SLOW | false | shal | -30 | 13:15 | -49% | +49 | -6 | -4 | +56 | · | · | -19 | 0.51 | 1 |
| 10-21 | 14:00 | BUY | SLOW | false | shal | -53 | 14:00 | -55% | +55 | +6 | +5 | +56 | CONF | · | +34 | 0.45 | 1 |
| 10-22 | 10:00 | SELL | QUICK | false | DEEP | -78 | 10:00 | +4% | +4 | ? | +22 | +4 | CONF | · | +27 | 1.04 | 1 |
| 10-22 | 10:42 | SELL | SLOW | false | shal | -58 | 10:45 | +36% | +36 | +32 | +35 | +36 | CONF | · | +57 | 1.55 | 3 |
| 10-22 | 11:18 | SELL | SMALL | TRUE | shal | +53 | 11:15 | +46% | +46 | +46 | +25 | +46 | CONF | · | +46 | 1.86 | 3 |
| 10-26 | 10:36 | SELL | FLAT | TRUE | shal | -74 | 10:30 | +73% | +73 | +83 | -0 | +73 | CONF | · | +52 | 3.64 | 1 |
| 10-27 | 09:54 | SELL | QUICK | false | DEEP | -48 | 09:45 | -35% | -35 | ? | +5 | -35 | CONF | · | -45 | 0.65 | 0 |
| 10-27 | 10:06 | SELL | SLOW | false | DEEP | -48 | 10:00 | -33% | -33 | ? | +2 | -33 | CONF | · | -33 | 0.67 | 0 |
| 10-27 | 12:51 | SELL | FLAT | TRUE | DEEP | -3 | 12:45 | +20% | +20 | +29 | +15 | +25 | DIV | · | +121 | 1.25 | 3 |
| 10-27 | 13:33 | BUY | SLOW | false | shal | -51 | 13:30 | -24% | +24 | +44 | +12 | +40 | · | · | +101 | 0.76 | 4 |
| 10-27 | 14:18 | BUY | BIG | false | DEEP | +115 | 14:15 | -32% | +32 | +7 | +9 | +40 | DIV | · | +80 | 0.68 | 4 |
| 10-28 | 09:42 | BUY | SLOW | false | DEEP | -70 | 09:45 | -67% | +67 | ? | +7 | +67 | CONF | · | +77 | 0.33 | 0 |
| 10-28 | 09:54 | SELL | SLOW | false | DEEP | -30 | 09:45 | -67% | -67 | ? | -7 | -60 | DIV | · | -77 | 0.33 | 0 |
| 10-28 | 10:24 | BUY | BIG | TRUE | DEEP | +179 | 10:15 | -60% | +60 | +0 | +27 | +67 | DIV | · | +98 | 0.40 | 0 |
| 10-28 | 12:12 | SELL | SLOW | false | DEEP | -42 | 12:15 | -32% | -32 | +18 | +12 | -32 | CONF | · | +48 | 0.68 | 0 |
| 10-28 | 13:03 | SELL | SMALL | false | DEEP | +40 | 13:00 | +21% | +21 | +53 | +41 | +21 | CONF | · | +102 | 1.27 | 1 |
| 10-28 | 13:15 | SELL | SLOW | false | shal | -28 | 13:15 | +43% | +43 | +66 | +22 | +43 | CONF | · | +72 | 1.76 | 1 |
| 10-29 | 09:42 | SELL | QUICK | false | shal | -30 | 09:45 | -24% | -24 | ? | +5 | -24 | CONF | · | -0 | 0.76 | 0 |
| 10-29 | 10:48 | SELL | SLOW | false | shal | -28 | 10:45 | +84% | +84 | +79 | +2 | +84 | CONF | · | +65 | 6.29 | 1 |
| 10-29 | 14:39 | SELL | QUICK | false | shal | -22 | 14:30 | +94% | +94 | +14 | +9 | +94 | CONF | · | +11 | 16.10 | 1 |
| 10-30 | 09:42 | SELL | QUICK | false | DEEP | -44 | 09:45 | +21% | +21 | ? | +6 | +21 | CONF | · | +46 | 1.26 | 0 |
| 10-30 | 09:54 | SELL | SLOW | false | DEEP | -55 | 09:45 | +21% | +21 | ? | +6 | +21 | CONF | · | +46 | 1.26 | 0 |
| 10-30 | 10:36 | BUY | BIG | TRUE | DEEP | +99 | 10:30 | -20% | +20 | +41 | +25 | +20 | CONF | · | +113 | 0.80 | 1 |
| 10-30 | 12:12 | SELL | SMALL | false | DEEP | +32 | 12:15 | +55% | +55 | +33 | +3 | +55 | CONF | · | +51 | 2.22 | 2 |
| 11-02 | 09:57 | SELL | SLOW | false | shal | -24 | 10:00 | +57% | +57 | ? | +0 | +57 | CONF | · | +81 | 2.34 | 0 |
| 11-02 | 13:18 | BUY | SLOW | false | DEEP | -55 | 13:15 | +12% | -12 | +39 | +24 | -12 | CONF | · | +242 | 1.14 | 0 |
| 11-02 | 13:42 | BUY | SMALL | false | shal | +68 | 13:45 | -12% | +12 | +49 | +12 | +12 | · | · | +96 | 0.88 | 1 |
| 11-03 | 10:42 | SELL | SLOW | false | shal | -28 | 10:45 | +58% | +58 | +9 | +8 | +58 | CONF | · | +194 | 2.39 | 0 |
| 11-03 | 13:42 | SELL | BIG | false | shal | +45 | 13:45 | +64% | +64 | +8 | +2 | +66 | CONF | · | +64 | 2.77 | 0 |
| 11-04 | 11:12 | BUY | SLOW | false | shal | -60 | 11:15 | -20% | +20 | +40 | +18 | +20 | · | · | +60 | 0.80 | 1 |
| 11-04 | 12:00 | BUY | QUICK | false | shal | -27 | 12:00 | -13% | +13 | -7 | -10 | +23 | DIV | · | -35 | 0.87 | 1 |
| 11-04 | 12:21 | BUY | BIG | TRUE | shal | +183 | 12:15 | -22% | +22 | +12 | +9 | +23 | CONF | · | +33 | 0.78 | 1 |
| 11-05 | 09:57 | SELL | SLOW | false | DEEP | -42 | 10:00 | +91% | +91 | ? | +13 | +91 | CONF | · | +118 | 10.64 | 0 |
| 11-05 | 12:30 | SELL | QUICK | false | shal | -20 | 12:30 | +72% | +72 | -10 | -9 | +91 | · | 1-SIDED weak | -59 | 3.55 | 0 |
| 11-05 | 13:51 | SELL | SMALL | false | DEEP | +42 | 13:45 | +95% | +95 | +18 | +9 | +95 | CONF | 1-SIDED | +47 | 21.72 | 0 |
| 11-05 | 14:09 | SELL | BIG | false | DEEP | +43 | 14:00 | +99% | +99 | +14 | +4 | +99 | CONF | 1-SIDED | +40 | 93.57 | 0 |
| 11-06 | 09:57 | SELL | SLOW | false | DEEP | -56 | 10:00 | +48% | +48 | ? | +36 | +48 | CONF | · | +174 | 1.91 | 0 |
| 11-06 | 10:33 | SELL | SLOW | TRUE | shal | -51 | 10:30 | +56% | +56 | +44 | +17 | +56 | CONF | · | +92 | 2.26 | 0 |
| 11-06 | 13:27 | SELL | QUICK | false | shal | -32 | 13:30 | +63% | +63 | +16 | +17 | +63 | CONF | · | +117 | 2.68 | 0 |
| 11-06 | 14:03 | SELL | SLOW | false | shal | -43 | 14:00 | +79% | +79 | +34 | +9 | +79 | CONF | · | +91 | 4.87 | 0 |
| 11-09 | 10:45 | BUY | BIG | TRUE | DEEP | +132 | 10:45 | -35% | +35 | +13 | +11 | +35 | CONF | · | +79 | 0.65 | 0 |
| 11-09 | 11:42 | SELL | FLAT | TRUE | DEEP | -16 | 11:45 | +5% | +5 | +25 | +25 | +5 | CONF | · | +223 | 1.06 | 1 |
| 11-11 | 09:48 | SELL | BIG | TRUE | shal | +220 | 09:45 | +38% | +38 | ? | +27 | +38 | CONF | · | +74 | 1.62 | 0 |
| 11-11 | 12:48 | BUY | SLOW | false | DEEP | -52 | 12:45 | +15% | -15 | +9 | +17 | -10 | DIV | · | +59 | 1.18 | 0 |
| 11-11 | 13:15 | BUY | QUICK | false | DEEP | -28 | 13:15 | +2% | -2 | +31 | +7 | -2 | CONF | · | +21 | 1.02 | 0 |
| 11-11 | 13:42 | BUY | QUICK | false | DEEP | -25 | 13:45 | +14% | -14 | -5 | -3 | -2 | DIV | · | -8 | 1.16 | 0 |
| 11-11 | 13:54 | BUY | FLAT | false | DEEP | -27 | 13:45 | +14% | -14 | -5 | -3 | -2 | DIV | · | -8 | 1.16 | 0 |
| 11-11 | 14:00 | BUY | SLOW | false | DEEP | -50 | 14:00 | +1% | -1 | +1 | +13 | -1 | CONF | · | +40 | 1.01 | 0 |
| 11-12 | 10:06 | SELL | BIG | TRUE | shal | +126 | 10:00 | +86% | +86 | ? | +4 | +86 | CONF | · | +14 | 7.16 | 0 |
| 11-12 | 12:18 | BUY | QUICK | false | shal | -32 | 12:15 | +53% | -53 | +23 | +13 | -53 | CONF | · | +46 | 2.12 | 0 |
| 11-13 | 10:18 | SELL | QUICK | false | DEEP | -58 | 10:15 | +26% | +26 | +55 | +7 | +26 | CONF | · | +38 | 1.35 | 1 |
| 11-13 | 10:54 | SELL | BIG | TRUE | shal | +107 | 10:45 | +25% | +25 | +5 | -7 | +32 | DIV | · | -41 | 1.33 | 1 |

## 10. Every day: the strength regimes (51 days, 15-min rows from 09:30)

A regime is a run of rows with the same sign. For each: its first and last row, its peak strength and when, the minute spot made its extreme in that regime's direction, and how many rows strength shrank before the flip. One-sided signals = zone signals that day read on a one-sided strength day. All [M].

| Day | Complete | Rows | Regimes | The regimes | Last row | One-sided signals |
|---|---|---|---|---|---|---|
| 2026-08-21 | yes | 24 | 5 | BEAR 09:30-10:15 peak -60% at 09:30, price extreme 09:34, shrank 3 rows → BULL 10:30-12:15 peak +26% at 11:15, price extreme 11:05, shrank 4 rows → BEAR 12:30-13:00 peak -11% at 13:00, price extreme 12:43, shrank 0 rows → BULL 13:15-13:15 peak +3% at 13:15, price extreme 13:08, shrank 0 rows → BEAR 13:30-15:15 peak -16% at 15:15, price extreme 14:09 | -16% | 0 |
| 2026-08-24 | yes | 24 | 1 | BEAR 09:30-15:15 peak -88% at 15:15, price extreme 14:15 | -88% | 0 |
| 2026-08-25 | yes | 25 | 5 | BULL 09:30-09:30 peak +45% at 09:30, price extreme 09:21, shrank 0 rows → BEAR 09:45-11:45 peak -60% at 10:30, price extreme 10:25, shrank 2 rows → BULL 12:00-13:00 peak +16% at 12:45, price extreme 11:58, shrank 1 rows → BEAR 13:15-13:45 peak -27% at 13:45, price extreme 13:25, shrank 0 rows → BULL 14:00-15:30 peak +171% at 15:30, price extreme 15:28 | +171% | 0 |
| 2026-08-26 | NO | 8 | 2 | BULL 09:30-10:00 peak +39% at 09:45, price extreme 09:48, shrank 1 rows → BEAR 10:15-11:15 peak -47% at 10:30, price extreme 10:26 | -42% | 0 |
| 2026-08-27 | yes | 24 | 1 | BEAR 09:30-15:15 peak -84% at 11:30, price extreme 14:08 | -79% | 1 |
| 2026-08-31 | yes | 24 | 4 | BEAR 09:30-12:00 peak -69% at 11:15, price extreme 11:12, shrank 3 rows → BULL 12:15-14:15 peak +23% at 14:00, price extreme 12:41, shrank 1 rows → BEAR 14:30-14:45 peak -9% at 14:45, price extreme 14:23, shrank 0 rows → BULL 15:00-15:15 peak +44% at 15:00, price extreme 14:46 | +31% | 1 |
| 2026-09-01 | yes | 24 | 4 | BULL 09:30-09:30 peak +9% at 09:30, price extreme 09:30, shrank 0 rows → BEAR 09:45-10:30 peak -44% at 10:00, price extreme 09:48, shrank 2 rows → BULL 10:45-13:15 peak +59% at 11:30, price extreme 11:31, shrank 7 rows → BEAR 13:30-15:15 peak -76% at 14:15, price extreme 14:28 | -63% | 0 |
| 2026-09-02 | NO | 14 | 3 | BEAR 12:00-13:15 peak -54% at 12:15, price extreme 12:04, shrank 4 rows → BULL 13:30-15:00 peak +25% at 14:45, price extreme 14:35, shrank 1 rows → BEAR 15:15-15:15 peak -11% at 15:15, price extreme 15:07 | -11% | 0 |
| 2026-09-03 | NO | 20 | 2 | BULL 10:30-10:45 peak +72% at 10:30, price extreme 10:24, shrank 1 rows → BEAR 11:00-15:15 peak -64% at 15:15, price extreme 15:06 | -64% | 0 |
| 2026-09-04 | NO | 19 | 1 | BULL 09:30-14:00 peak +87% at 11:45, price extreme 11:39 | +48% | 0 |
| 2026-09-07 | NO | 16 | 1 | BEAR 10:00-15:15 peak +0% at 10:00, price extreme 15:09 | +0% | 0 |
| 2026-09-09 | NO | 16 | 4 | BULL 11:30-11:45 peak +11% at 11:30, price extreme 11:45, shrank 1 rows → BEAR 12:00-12:30 peak -48% at 12:15, price extreme 12:07, shrank 1 rows → BULL 12:45-14:30 peak +27% at 13:00, price extreme 12:42, shrank 3 rows → BEAR 14:45-15:15 peak -50% at 15:15, price extreme 15:15 | -50% | 0 |
| 2026-09-10 | NO | 22 | 9 | BEAR 09:45-09:45 peak -14% at 09:45, price extreme 09:41, shrank 0 rows → BULL 10:00-10:00 peak +4% at 10:00, price extreme 09:51, shrank 0 rows → BEAR 10:15-11:15 peak -30% at 10:15, price extreme 10:13, shrank 1 rows → BULL 11:30-11:30 peak +5% at 11:30, price extreme 11:17, shrank 0 rows → BEAR 11:45-11:45 peak -11% at 11:45, price extreme 11:42, shrank 0 rows → BULL 12:00-14:30 peak +51% at 13:00, price extreme 12:21, shrank 4 rows → BEAR 14:45-14:45 peak -2% at 14:45, price extreme 14:40, shrank 0 rows → BULL 15:00-15:00 peak +1% at 15:00, price extreme 14:51, shrank 0 rows → BEAR 15:15-15:15 peak -35% at 15:15, price extreme 15:07 | -35% | 0 |
| 2026-09-11 | yes | 24 | 2 | BEAR 09:30-10:00 peak -39% at 09:45, price extreme 09:42, shrank 1 rows → BULL 10:15-15:15 peak +61% at 14:15, price extreme 14:04 | +59% | 0 |
| 2026-09-15 | yes | 23 | 1 | BEAR 09:45-15:15 peak -84% at 14:30, price extreme 14:48 | -77% | 0 |
| 2026-09-16 | yes | 23 | 1 | BULL 09:45-15:15 peak +70% at 13:30, price extreme 11:03 | +63% | 0 |
| 2026-09-17 | NO | 21 | 5 | BEAR 09:45-09:45 peak -11% at 09:45, price extreme 09:42, shrank 0 rows → BULL 10:00-11:00 peak +51% at 10:15, price extreme 10:11, shrank 3 rows → BEAR 11:15-11:30 peak -57% at 11:30, price extreme 11:08, shrank 0 rows → BULL 12:15-13:30 peak +69% at 12:45, price extreme 12:23, shrank 3 rows → BEAR 13:45-15:15 peak -27% at 14:15, price extreme 13:36 | -18% | 0 |
| 2026-09-18 | NO | 11 | 2 | BEAR 10:00-13:30 peak -30% at 11:00, price extreme 10:40, shrank 2 rows → BULL 14:30-15:15 peak +54% at 15:00, price extreme 14:58 | +47% | 0 |
| 2026-09-22 | yes | 24 | 3 | BEAR 09:30-10:00 peak -17% at 09:30, price extreme 09:27, shrank 2 rows → BULL 10:15-10:15 peak +0% at 10:15, price extreme 10:09, shrank 0 rows → BEAR 10:30-15:15 peak -80% at 14:00, price extreme 14:00 | -58% | 0 |
| 2026-09-23 | yes | 24 | 3 | BULL 09:30-09:30 peak +4% at 09:30, price extreme 09:21, shrank 0 rows → BEAR 09:45-10:15 peak -17% at 10:00, price extreme 09:54, shrank 1 rows → BULL 10:30-15:15 peak +63% at 12:30, price extreme 12:19 | +43% | 0 |
| 2026-09-24 | yes | 24 | 1 | BEAR 09:30-15:15 peak -128% at 09:30, price extreme 14:23 | -118% | 6 |
| 2026-09-25 | yes | 24 | 7 | BULL 09:30-09:30 peak +32% at 09:30, price extreme 09:30, shrank 0 rows → BEAR 09:45-10:00 peak -9% at 10:00, price extreme 09:53, shrank 0 rows → BULL 10:15-10:45 peak +20% at 10:30, price extreme 10:12, shrank 1 rows → BEAR 11:00-11:00 peak -3% at 11:00, price extreme 10:48, shrank 0 rows → BULL 11:15-12:45 peak +19% at 11:30, price extreme 11:21, shrank 0 rows → BEAR 13:00-14:00 peak -21% at 14:00, price extreme 12:57, shrank 0 rows → BULL 14:15-15:15 peak +69% at 15:15, price extreme 14:06 | +69% | 0 |
| 2026-09-28 | yes | 24 | 1 | BEAR 09:30-15:15 peak -91% at 15:15, price extreme 14:38 | -91% | 1 |
| 2026-09-29 | yes | 24 | 4 | BEAR 09:30-11:00 peak -52% at 09:30, price extreme 10:21, shrank 3 rows → BULL 11:15-14:00 peak +44% at 12:30, price extreme 12:07, shrank 4 rows → BEAR 14:15-14:15 peak -2% at 14:15, price extreme 14:04, shrank 0 rows → BULL 14:30-15:15 peak +16% at 15:15, price extreme 15:10 | +16% | 0 |
| 2026-09-30 | yes | 24 | 5 | BEAR 09:30-10:15 peak -32% at 09:45, price extreme 09:17, shrank 2 rows → BULL 10:30-10:30 peak +12% at 10:30, price extreme 10:21, shrank 0 rows → BEAR 10:45-12:30 peak -45% at 11:30, price extreme 11:17, shrank 2 rows → BULL 12:45-13:45 peak +31% at 13:15, price extreme 12:48, shrank 2 rows → BEAR 14:00-15:15 peak -69% at 15:15, price extreme 14:42 | -69% | 0 |
| 2026-10-01 | NO | 25 | 5 | BEAR 09:30-10:00 peak -41% at 09:30, price extreme 09:24, shrank 0 rows → BULL 10:15-10:15 peak +8% at 10:15, price extreme 10:07, shrank 0 rows → BEAR 10:30-10:30 peak -6% at 10:30, price extreme 10:28, shrank 0 rows → BULL 10:45-10:45 peak +8% at 10:45, price extreme 10:36, shrank 0 rows → BEAR 11:00-15:30 peak -103% at 14:15, price extreme 14:04 | -101% | 0 |
| 2026-10-05 | yes | 24 | 3 | BULL 09:30-10:30 peak +62% at 10:00, price extreme 09:50, shrank 2 rows → BEAR 10:45-13:30 peak -37% at 12:15, price extreme 12:08, shrank 1 rows → BULL 13:45-15:15 peak +32% at 15:00, price extreme 13:45 | +25% | 0 |
| 2026-10-06 | NO | 25 | 1 | BULL 09:30-15:30 peak +95% at 15:30, price extreme 15:29 | +95% | 0 |
| 2026-10-07 | yes | 24 | 3 | BEAR 09:30-11:00 peak -37% at 09:45, price extreme 10:02, shrank 1 rows → BULL 11:15-12:30 peak +13% at 11:15, price extreme 12:04, shrank 2 rows → BEAR 12:45-15:15 peak -58% at 15:15, price extreme 14:00 | -58% | 0 |
| 2026-10-08 | NO | 24 | 1 | BEAR 09:30-15:15 peak -104% at 15:15, price extreme 15:05 | -104% | 4 |
| 2026-10-09 | NO | 19 | 1 | BULL 09:30-14:00 peak +111% at 10:00, price extreme 13:59 | +102% | 1 |
| 2026-10-12 | NO | 12 | 1 | BEAR 09:30-13:30 peak -88% at 11:15, price extreme 13:16 | -77% | 0 |
| 2026-10-16 | NO | 8 | 2 | BEAR 09:30-10:00 peak -28% at 09:45, price extreme 09:36, shrank 1 rows → BULL 10:15-11:15 peak +44% at 10:45, price extreme 10:36 | +22% | 0 |
| 2026-10-19 | NO | 24 | 1 | BEAR 09:30-15:15 peak -72% at 13:30, price extreme 14:27 | -69% | 0 |
| 2026-10-21 | yes | 24 | 2 | BULL 09:30-11:15 peak +42% at 09:45, price extreme 09:34, shrank 1 rows → BEAR 11:30-15:15 peak -67% at 15:15, price extreme 14:47 | -67% | 0 |
| 2026-10-22 | yes | 24 | 10 | BEAR 09:30-09:45 peak -29% at 09:30, price extreme 09:24, shrank 1 rows → BULL 10:00-10:00 peak +4% at 10:00, price extreme 09:50, shrank 0 rows → BEAR 10:15-10:15 peak -15% at 10:15, price extreme 10:03, shrank 0 rows → BULL 10:30-12:15 peak +54% at 11:45, price extreme 11:14, shrank 2 rows → BEAR 12:30-12:45 peak -20% at 12:30, price extreme 12:18, shrank 1 rows → BULL 13:00-13:45 peak +50% at 13:15, price extreme 12:54, shrank 2 rows → BEAR 14:00-14:00 peak -0% at 14:00, price extreme 13:46, shrank 0 rows → BULL 14:15-14:15 peak +5% at 14:15, price extreme 14:01, shrank 0 rows → BEAR 14:30-14:30 peak -5% at 14:30, price extreme 14:28, shrank 0 rows → BULL 14:45-15:15 peak +24% at 14:45, price extreme 14:44 | +16% | 0 |
| 2026-10-23 | yes | 24 | 2 | BULL 09:30-10:00 peak +46% at 09:30, price extreme 09:16, shrank 2 rows → BEAR 10:15-15:15 peak -69% at 15:15, price extreme 12:51 | -69% | 0 |
| 2026-10-26 | yes | 25 | 2 | BEAR 09:30-09:45 peak -27% at 09:30, price extreme 09:25, shrank 1 rows → BULL 10:00-15:30 peak +89% at 15:30, price extreme 15:28 | +89% | 0 |
| 2026-10-27 | yes | 24 | 6 | BEAR 09:30-10:45 peak -40% at 09:30, price extreme 09:19, shrank 1 rows → BULL 11:00-11:15 peak +25% at 11:15, price extreme 10:52, shrank 0 rows → BEAR 11:30-12:00 peak -9% at 12:00, price extreme 11:22, shrank 0 rows → BULL 12:15-13:00 peak +20% at 12:45, price extreme 12:43, shrank 1 rows → BEAR 13:15-14:45 peak -35% at 14:30, price extreme 14:16, shrank 1 rows → BULL 15:00-15:15 peak +22% at 15:00, price extreme 14:59 | +6% | 0 |
| 2026-10-28 | yes | 24 | 2 | BEAR 09:30-12:45 peak -67% at 09:45, price extreme 10:30, shrank 3 rows → BULL 13:00-15:15 peak +49% at 14:00, price extreme 13:00 | +20% | 0 |
| 2026-10-29 | yes | 24 | 2 | BEAR 09:30-09:45 peak -29% at 09:30, price extreme 09:22, shrank 1 rows → BULL 10:00-15:15 peak +100% at 15:15, price extreme 14:55 | +100% | 0 |
| 2026-10-30 | yes | 24 | 3 | BULL 09:30-10:15 peak +21% at 09:45, price extreme 09:51, shrank 2 rows → BEAR 10:30-11:00 peak -28% at 10:45, price extreme 10:16, shrank 1 rows → BULL 11:15-15:15 peak +58% at 13:30, price extreme 12:55 | +54% | 0 |
| 2026-11-02 | yes | 24 | 3 | BULL 09:30-13:30 peak +57% at 10:00, price extreme 10:54, shrank 4 rows → BEAR 13:45-14:30 peak -17% at 14:15, price extreme 13:39, shrank 1 rows → BULL 14:45-15:15 peak +46% at 15:15, price extreme 15:14 | +46% | 0 |
| 2026-11-03 | NO | 22 | 1 | BULL 09:30-14:45 peak +66% at 12:15, price extreme 13:41 | +43% | 0 |
| 2026-11-04 | yes | 24 | 3 | BULL 09:30-10:30 peak +35% at 09:30, price extreme 09:33, shrank 1 rows → BEAR 10:45-14:45 peak -43% at 13:00, price extreme 12:15, shrank 1 rows → BULL 15:00-15:15 peak +14% at 15:15, price extreme 14:57 | +14% | 0 |
| 2026-11-05 | yes | 24 | 1 | BULL 09:30-15:15 peak +102% at 15:15, price extreme 14:51 | +102% | 3 |
| 2026-11-06 | yes | 24 | 1 | BULL 09:30-15:15 peak +97% at 15:15, price extreme 15:08 | +97% | 0 |
| 2026-11-09 | yes | 24 | 4 | BEAR 09:30-11:30 peak -35% at 10:45, price extreme 10:44, shrank 1 rows → BULL 11:45-11:45 peak +5% at 11:45, price extreme 11:37, shrank 0 rows → BEAR 12:00-14:15 peak -40% at 13:00, price extreme 13:17, shrank 2 rows → BULL 14:30-15:15 peak +11% at 14:30, price extreme 14:17 | +10% | 0 |
| 2026-11-11 | yes | 24 | 3 | BULL 09:30-14:15 peak +38% at 09:45, price extreme 09:45, shrank 0 rows → BEAR 14:30-14:30 peak -4% at 14:30, price extreme 14:26, shrank 0 rows → BULL 14:45-15:15 peak +25% at 15:00, price extreme 14:33 | +10% | 0 |
| 2026-11-12 | yes | 24 | 4 | BULL 09:30-13:00 peak +87% at 10:30, price extreme 10:00, shrank 4 rows → BEAR 13:15-14:30 peak -5% at 14:00, price extreme 13:24, shrank 0 rows → BULL 14:45-15:00 peak +4% at 15:00, price extreme 14:47, shrank 0 rows → BEAR 15:15-15:15 peak -5% at 15:15, price extreme 15:04 | -5% | 0 |
| 2026-11-13 | yes | 24 | 3 | BEAR 09:30-09:30 peak -28% at 09:30, price extreme 09:22, shrank 0 rows → BULL 09:45-12:00 peak +32% at 10:30, price extreme 10:46, shrank 4 rows → BEAR 12:15-15:15 peak -51% at 15:15, price extreme 14:22 | -51% | 0 |
