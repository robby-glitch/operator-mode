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
