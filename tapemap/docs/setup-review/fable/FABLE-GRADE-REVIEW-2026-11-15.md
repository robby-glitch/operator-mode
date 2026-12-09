# Review of the ladder and the grade, and the best and worst trades (Sun 15 Nov 2026)

Her ask: "review this ladder and the grade … look if we left anything … look at as a traders point of view … is there any
pattern in most winning trades or losing trades".

Reviewed: NOTEPAD A359–A366 and their scripts (`look_fut_oi.py`, `look_candles.py`, `look_deep_tail.py`, `look_grade3.py`).
Everything is futures points, fills at the level, no slippage, one position at a time, her hold + trail 150, GAP off.
**[M]** = measured by a script in this folder, **[I]** = my inference. Counts and points only.
Periods: P1 = 27 Sep 2024 – 31 Aug 2025 · P2 = 1 Sep 2025 – 12 Aug 2026 · P3 = 13 Aug – 13 Nov 2026. Tables read P1 / P2 / P3.
No file outside `docs/setup-review/fable/` was touched. Advisory only.

---

## Short answer

1. **The tests are sound.** No look-ahead, no missing depth values, no stale OI feed. I found one real mistake (the roll week was mis-dated for 96 recent sessions) and one thing that weakens COVER (it fires more than twice as often in the roll week, where it is not better).
2. **Grade A (DEEP + tail or cover) is the one thing that holds.** On the DEEP line its 340 trades made +2,198 / +1,615 / +1,139; the other 597 (grade B) made +1,384 / +500 / −306. Doubling A beat random doublings in all but 4 of 500 draws [M]. It was grouped after looking, so it is a strong candidate, not a rule.
3. **The uncomfortable part: DEEP alone (B) has made little since Aug 2025** (+500 in P2, −306 in P3). The DEEP rule's out-of-sample money sits in its A half.
4. **Trade it as size, not as a skip.** A at 5 lots, B at 3, shallow (C and D) on paper. C adds nothing on the path; "shallow at 1 lot" costs points.
5. **Best and worst trades share the same look.** Of 41 facts known at the trigger, 11 lean the same way in all three periods; luck alone gives about 10. Only grade A and cover beat their random control. Big winners and quick stops both come from stretched, far-from-VWAP entries; the middle comes from small early spikes.
6. **Two things do hold about the day:** no trade entered after 3 stops was ever a big one (0 of 29), and 35 of the 77 big trades ran to 15:00. The hold makes the big trades, not the entry.
7. **One new idea passed its bar, narrowly:** adding a unit once the trade is +1R (24 of 500 random, bar 25). Log it on paper.
8. **Rating unchanged: 6.** Filter 3 → 4.

---

## 1. The review of the ladder and the grade

Script `grade_audit.py`, output `out/grade_audit.txt`. The three ticks are copied from `look_grade3.py` unchanged.

### 1a. What I checked and found clean [M]

| Check | Result |
|---|---|
| Signals with no depth value (they would count as DEEP) | 0 of 2,055 |
| Tail candle later than the trigger bar (look-ahead) | 0. The extreme bar starts 3 to 30 min before the trigger bar (median 3) and is never the trigger bar itself |
| Tail candle off her 3-min grid, or built from fewer than three 1-min bars | 0 |
| Futures OI missing | 754 of 187,342 one-minute bars; 4 sessions with none at 09:15; 10 signals fall back to "no cover" |
| Futures OI stale | no: longest unchanged run in a day is a median 3 min, 11 at most |
| OI exactly unchanged since 09:15 counted as cover | 1 signal |
| Each test's bar set before its outcome | yes, in every script header; the fails were reported as fails |

So tail and cover are both known at the trigger close. Good work.

### 1b. What I found wrong or weak

**(i) The roll week was mis-dated (a real mistake, in `look_fut_oi.py`).** 96 of the 499 sessions (29 Apr 2026 on, 417 signals) come from the live recorder and carry no expiry date. The script took "the next expiry found in any file" for them, so the June and July 2026 roll weeks were read as not-roll and 28 Oct on as unknown. I dated them by the last Tuesday of the month [I]. With that fixed [M]:

| Sessions left to the monthly expiry | Signals | Day OI down at the trigger | COVER fires | COVER alone, per signal | Not cover, per signal |
|---|---|---|---|---|---|
| Roll week (1–5) | 484 | 235 | **180** | −4.9 / +5.0 / +17.3 | +9.8 / −2.0 / −5.4 |
| 6–10 | 483 | 138 | 102 | −9.0 / +4.8 / −7.9 | +3.8 / −3.1 / +1.9 |
| 11 or more | 1,088 | 229 | 169 | **+16.9 / +2.5 / +12.5** | −0.7 / −3.0 / −4.9 |

- COVER fires on 180 of 484 signals in the roll week and 169 of 1,088 early in the month. In the roll week near-month OI falls because positions move to the next month, not because anyone is covering.
- COVER is better than not-cover in all three periods only with 11 or more sessions left. In the roll week it was worse in P1. **Found after looking.**
- On the path, doubling DEEP-line COVER trades: all sessions 17 of 500 random; outside the roll week 64 of 500. So the roll week is not what makes cover look good, but cover is not as clean as "+970 / +1,204 / +752" reads.

**(ii) Both ticks are morning reads.** Not a rule (her no-clock rule stands); a picture, found after looking [M]:

| DEEP signals, alone, per signal | Before 11:00 | 11:00 and after |
|---|---|---|
| + cover | +30.1 / +13.7 / +39.2 | −4.1 / −4.1 / +12.1 |
| no cover | +8.3 / +1.7 / −4.4 | +11.1 / −3.9 / −3.7 |
| + tail | +19.4 / +10.3 / +8.8 | −4.5 / −5.4 / +21.5 |
| no tail | +9.4 / +2.2 / +0.6 | +12.0 / −3.3 / −4.7 |

On the path: A before 11:00 made +2,415 / +1,540 / +505 (224 trades); A after 11:00 made −217 / +75 / +634 (116 trades) [`out/grade_leftout.txt`, L4].

**(iii) Double counting is small.** 180 of 2,055 signals triggered while an earlier same-side signal was still open "alone", so they count the same move twice. On the other 1,875: A is still best in all three periods (+14.5 / +3.5 / +14.3 per signal). D is worst in P1 and P2 only; in P3 B is worst (−8.3) and D is +1.2. "Shallow with neither loses in all three" does not survive this check for P3.

**(iv) The tail is stable but thin.** Eight neighbouring definitions (wick 1× to 3× the body, 0.33 to 0.6 of the range): DEEP + tail is positive alone in all three periods under every one, and doubling adds points in every period under every one. But in P1 tail and no-tail are level (+10.4 against +10.2 per signal); the whole lift is in P2 and P3. The tail is not a stop-size effect (median stop 31.7 with a tail, 32.5 without).

**(v) Multiple testing [I].** Since my last report about 30 candle reads (5 shapes × 3 timeframes × 2 candles), 9 OI reads, 6 day shapes, the 8 cells and 4 groupings were looked at. One group passing at 4 of 500 out of roughly 60 looks is less than it sounds. What speaks for A: each part was defined before its outcome, DEEP was fixed on P1, and P1 alone would also have chosen "DEEP with one extra" (P1 cells: +17.7 and +28.1 against +6.6).

**(vi) The 3-tick loss in P1** is 24 signals on 20 days; one day (26 Mar 2025, −110) is a third of it. Too small to mean anything either way.

### 1c. The grade on the whole path (not run in A366) [M]

| Line | Trades | P1 / P2 / P3 | All | Worst drawdown |
|---|---|---|---|---|
| Her plan | 1,499 | +1,196 / +521 / +1,111 | +2,829 | 1,462 |
| DEEP line (A + B) | 937 | +3,582 / +2,114 / +833 | +6,530 | 1,034 |
| Skip D only (A + B + C) | 1,159 | +3,396 / +2,488 / +649 | +6,533 | 934 |
| A only | 360 | +2,637 / +1,365 / +1,354 | +5,356 | 586 |

| Trades by grade on the DEEP line | Trades | Points |
|---|---|---|
| A | 132 / 160 / 48 | **+2,198 / +1,615 / +1,139** |
| B | 221 / 292 / 84 | +1,384 / +500 / −306 |

- **A ×2, B ×1:** random doublings of the same count did as well on P2+P3 in 4 of 500 (bar 25), on all three periods 2 of 500.
- One tick at a time: tail 31 of 500, cover 17, tail-not-cover 66, cover-not-tail 40, both 37. Neither tick passes alone; the union does.
- **C is nothing.** Adding C to the DEEP line moves +6,530 to +6,533, worse in P1 and P3. C's own trades on that path: +57 / +180 / −9.
- **D is the loser** on her path: −1,787 / −1,798 / +314 (358 trades).

### 1d. What I trust

| Part | Trust | Why |
|---|---|---|
| D (shallow, no tail, no cover) is the worst place | High in P1, P2 | −1,787 / −1,798 on her path; P3 does not confirm (+314). Same finding as DEEP |
| A beats B | Medium-high | All three periods, alone, on the path, without overlaps, outside the roll week, 4 of 500. Grouped after looking |
| The 0–3 tick count | None | It fails; the ticks do not stack |
| Tail alone, cover alone | Low | Each a near-miss; cover is roll-week-heavy; both are morning reads |
| C worth trading | None | Zero on the path |

---

## 2. What was left out

Script `grade_leftout.py`, output `out/grade_leftout.txt`. Each fixed in the script header before its outcome was read.

| Idea | Bar | Result [M] | Verdict |
|---|---|---|---|
| **Add after proof.** Enter as now; add one equal unit the first time the trade is +1R, same stop, same exit | Added units positive in all three, and random extra units at entry as good in ≤ 25 of 500 | Reached +1R on 171 / 209 / 57 trades. Added units **+1,637 / +1,551 / +970**. Random 24 of 500. Per unit: added +9.5, first unit +7.0. Drawdown 1,034 → 1,791 | **Passes by one draw.** Paper line |
| Same, add at +2R | same | +1,991 / +971 / +664; random 50 of 500; drawdown 1,034 → 1,271 | Fails the control |
| **Same rupee risk every trade** (lots = 160 / stop, cap 10) against flat 5 | More per lot in all three, shuffled weights ≤ 25 of 500 | Per lot +9.65 / +4.07 / +7.91 against +10.15 / +4.68 / +6.31; shuffled 246 of 500. Worst single loss −160 against −475 | Fails as an edge. Useful only to cap one bad loss |
| **The re-entry** (previous trade today was a stop on the same side) | picture only | 81 / 131 / 42 trades, +887 / +360 / +553, big trades 9 / 10 / 4 | "Look again" stands in all three |

The 118 trades that reached +1R and still came back to the full stop (46 / 59 / 13) cost the added units −6,973. That is the price of the add, and it is why the drawdown rises.

**Not tested, and why:**

| Idea | Why not |
|---|---|
| Option premium instead of futures points | Her P&L is premium. Chain on 51 days only. This is the biggest unmeasured thing in the whole plan |
| Slippage on the entry and on the add | No fills recorded. The +1R add is filled "at the level" here [I] |
| Dext order flow inside grade A | 29 days; under 15 per cell |
| OI Flow strength 30 min after entry as a hold read (A360's open item) | The rebuilt two years can do it. I did not run it; it is the next best use of `oi_rebuilt\` |
| Entry on a retest instead of the trigger close | Changes the whole path; needs its own design |
| Cover measured on next-month + near-month OI together | Would remove the roll-week problem at the root. Needs next-month candles fetched |

---

## 3. The trader's view

**Would I trade the grade? Yes, as size. Not as a skip, and not the 0–3 count.**

Lot tiers on the whole path, in lot-points (lots × futures points) [M, `out/grade_audit.txt` §5]:

| Tiers | P1 / P2 / P3 | All | Lots traded | Per lot traded | Worst drawdown |
|---|---|---|---|---|---|
| DEEP 5, shallow 1 (on her path) | +12,708 / +9,270 / +3,922 | +25,900 | 5,131 | +5.05 | 4,662 |
| DEEP flat 5, shallow not traded | +17,912 / +10,572 / +4,163 | +32,648 | 4,685 | +6.97 | 5,169 |
| **A 5, B 3, shallow not traded** | +15,144 / +9,573 / +4,776 | +29,493 | 3,491 | +8.45 | **3,164** |
| A 5, B 2 | +13,759 / +9,073 / +5,083 | +27,915 | 2,894 | +9.65 | 2,570 |
| A 5, B 3, C 1 | +14,507 / +10,520 / +4,140 | +29,167 | 3,655 | +7.98 | 3,061 |

- **"Shallow at 1 lot" is wrong.** It costs 6,748 lot-points against not trading shallow at all, because a shallow trade that is open blocks or flips a DEEP one. Shallow goes on paper.
- **A 5 / B 3** keeps nine tenths of the flat-5 points with six tenths of the drawdown. I would cut B before I would raise A above her 5-lot test size.
- **C at 1 lot** buys nothing.
- I would not go to "A only" yet: it throws away +1,384 / +500 of B in P1 and P2, and A is one day old.

**How it fits her plan.** Nothing in the take / skip changes. The ticket gets one line: `GRADE A` (DEEP + tail or cover) or `GRADE B` (DEEP). Her hold, stop, trail and 15:00 are untouched. In the roll week I would read cover as "not known" and let the tail alone decide A [I].

---

## 4. Patterns in the best and the worst trades

Script `grade_tails.py`, output `out/grade_tails.txt`. The DEEP line's 937 trades.

Groups, fixed before any table:

| Group | Meaning | Trades | Points |
|---|---|---|---|
| BIG | closed +100 or better | 31 / 33 / 13 | +6,398 / +6,031 / +2,030 |
| MID | none of the others | 218 / 289 / 80 | +1,037 / +829 / +114 |
| QUICK | stopped within 15 min | 76 / 96 / 31 | −2,238 / −2,802 / −927 |
| BOTTOM | worst tenth of its period (−44 / −44 / −40 or worse) | 36 / 46 / 14 | −2,006 / −2,638 / −727 |
| MULTI | any trade on a day with 3+ stops | 51 / 96 / 42 | −1,070 / −2,190 / −505 |

The top 60 by points are all +125 or better, so BIG (77 trades) is the same list. How the 77 ended: 15:00 on 35, trail on an opposite signal 36, trail through VWAP 5, flip 1.

### 4a. What each group looked like at the trigger (medians, or "yes of group") [M]

| Fact at the trigger | BIG | MID | QUICK | BOTTOM | Same in all three? |
|---|---|---|---|---|---|
| Room: entry to VWAP, σ | 1.25 / 1.06 / 1.01 | 0.52 / 0.65 / 0.44 | 1.08 / 1.19 / 0.61 | 0.53 / 0.41 / 0.74 | **Yes: BIG far from VWAP.** But QUICK is far too |
| Minutes since VWAP was touched | 21 / 27 / 21 | 9 / 15 / 10.5 | 18 / 21 / 9 | 6 / 18 / 21 | **Yes for BIG over MID** |
| Leg into the zone / 14-day range | 0.33 / 0.35 / 0.31 | 0.26 / 0.27 / 0.27 | 0.28 / 0.30 / 0.30 | 0.40 / 0.34 / 0.34 | **Yes: BIG and BOTTOM both come off long legs** |
| Leg length, minutes | 15 / 21 / 15 | 9 / 12 / 6 | 10.5 / 15 / 6 | 12 / 15 / 15 | Yes, same |
| Day's range used / 14-day range | 0.54 / 0.51 / 0.51 | 0.41 / 0.46 / 0.47 | 0.43 / 0.48 / 0.45 | 0.52 / 0.56 / 0.49 | Yes, same |
| Band width (1σ / 14-day range) | 0.09 / 0.10 / 0.10 | 0.07 / 0.08 / 0.07 | 0.08 / 0.09 / 0.08 | 0.09 / 0.10 / 0.10 | Yes, same |
| Last 5 bars' push, σ | 2.23 / 1.81 / 2.51 | 2.66 / 2.44 / 2.90 | 2.11 / 2.22 / 2.14 | 2.22 / 2.01 / 2.24 | Yes: MID is the sharp little spike |
| Stop, points | 35 / 36 / 30 | 34 / 32 / 26 | 28 / 25 / 25 | 54 / 52 / 49 | Yes, and mechanical: tight stops go quickly, wide stops lose most |
| Leg speed, points per minute | 5.4 / 5.0 / 4.0 | 5.0 / 4.7 / 4.2 | 6.1 / 4.7 / 5.6 | **9.4 / 6.0 / 7.1** | **Yes: the biggest losses follow the fastest legs** |
| Depth of the extreme, σ | 2.77 / 2.61 / 2.93 | 2.76 / 2.79 / 2.93 | 2.65 / 2.64 / 2.82 | 2.72 / 2.70 / 2.76 | No (P2) |
| Trigger before 11:00 | 25 of 31 / 25 of 33 / 9 of 13 | 163 of 218 / 201 of 289 / 59 of 80 | 58 of 76 / 65 of 96 / 23 of 31 | 29 of 36 / 33 of 46 / 11 of 14 | No difference: every group is mostly morning |
| Grade A | 15 of 31 / 15 of 33 / 9 of 13 | 80 of 218 / 100 of 289 / 26 of 80 | 30 of 76 / 35 of 96 / 9 of 31 | 10 of 36 / 14 of 46 / 6 of 14 | **Yes: BIG has more A than QUICK and MID** |
| First trade of the day | 15 of 31 / 12 of 33 / 4 of 13 | 98 of 218 / 121 of 289 / 27 of 80 | 32 of 76 / 40 of 96 / 15 of 31 | 19 of 36 / 23 of 46 / 6 of 14 | No |
| Extreme-bar volume / its median | 1.53 / 1.56 / 1.75 | 1.86 / 1.74 / 1.65 | 1.68 / 1.52 / 1.49 | 1.71 / 1.57 / 1.03 | No (P3) |
| VWAP slope with the move | 0.47 / 0.33 / 0.44 | 0.34 / 0.28 / 0.32 | 0.40 / 0.35 / 0.33 | 0.41 / 0.33 / 0.57 | Yes for BIG over MID; QUICK the same as BIG |
| Gap with the move | −0.02 / 0.05 / 0.09 | −0.03 / −0.01 / 0.15 | −0.06 / −0.02 / 0.07 | 0.01 / −0.10 / −0.22 | No |
| Futures OI over 30 min into the push, % | 0.16 / 0.27 / −0.45 | 0.32 / 0.21 / 0.12 | 0.21 / 0.25 / 0.02 | 0.24 / 0.30 / 0.08 | No (P3 only) |

**In trader words.** The table separates the two tails from the middle, not the winners from the losers.
- A **MID** trade is a sharp little spike early in a quiet stretch: narrow bands, a 6–12 minute leg, entry half a sigma from VWAP. There is no room, so it makes or loses little.
- A **BIG** trade and a **QUICK** stop both come from a real stretch: wider bands, a longer leg, entry a full sigma from VWAP, VWAP not touched for 20 minutes. Same picture, opposite result. This is my formation report again, seen from the tails.
- A **BOTTOM** trade (the biggest losses) follows the fastest leg of all and has the widest stop. In her words: a rocket into the zone with a far stop.
- The only before-entry fact that leans to BIG over QUICK in all three periods is grade A.

### 4b. Do any of them pay? [M]

Each fact was cut without outcomes (numbers at the median of P1's trades; yes / no as is). 41 facts. "Holds" = the same half has more points per trade in all three periods. Then each holder was doubled on the DEEP line against 500 random doublings on P2+P3.

**41 facts, 11 hold, about 10 expected by luck alone.**

| Fact that holds in all three | Better half | Extra if doubled | The other half | Random as good (bar 25) |
|---|---|---|---|---|
| **Grade A** | yes | +2,198 / +1,615 / +1,139 | +1,384 / +500 / −306 | **4** |
| **Futures cover** | yes | +1,142 / +762 / +833 | +2,440 / +1,352 / −1 | **17** |
| No close beyond the other 1σ yet today | no | +1,628 / +1,949 / +425 | +1,954 / +166 / +408 | 32 |
| Yesterday closed against the move (the fade goes yesterday's way) | no | +2,784 / +1,670 / +772 | +799 / +444 / +60 | 58 |
| Day's range used above 0.43 | above | +1,420 / +1,773 / +801 | +1,392 / +341 / +31 | 66 |
| Gap not against the move | above | +1,765 / +1,720 / +468 | +1,081 / +333 / +97 | 96 |
| Day's futures OI at or below +0.55% | below | +1,902 / +1,302 / +969 | +1,680 / +673 / −136 | 99 |
| Monday or Friday | yes | +1,402 / +1,386 / +309 | +2,180 / +729 / +523 | 109 |
| Depth above 2.74σ | above | +2,886 / +1,087 / +781 | +696 / +1,027 / +52 | 150 |
| Extreme-bar volume above 1.71× | above | +924 / +620 / +586 | +867 / +251 / +449 | 175 |
| Stop above 34 points | above | +2,082 / +959 / +374 | +1,500 / +1,156 / +459 | 239 |

**One-period stories** (they flip): time of day, first trade of the day, leg speed, leg length, minutes from the extreme to the trigger, band width, VWAP slope, distance from the open, new ground beyond yesterday's range, sell against buy, first-hour direction, roll week, OI over 30 min, stop over 0.18 of the range (my 14 Nov candidate: +922 / −337 / −87 against +1,889 / +2,452 / +920, so it leans right in P2 and P3 but not in P1).

**Worth a line in the forward log, nothing more:** "yesterday closed against the move" and "not two-sided yet".

### 4c. The day [M]

| Stops already taken today when the trade was entered | Trades | BIG | Points |
|---|---|---|---|
| 0 | 241 / 292 / 73 | 21 / 21 / 7 | +2,704 / +1,512 / +68 |
| 1 | 78 / 110 / 35 | 7 / 8 / 4 | +154 / +482 / +473 |
| 2 | 26 / 38 / 15 | 3 / 4 / 2 | +869 / +408 / +71 |
| 3 or more | 8 / 12 / 9 | **0 / 0 / 0** | −145 / −288 / +221 |

| Days by stops on this line | Days | Points | Days with a BIG trade |
|---|---|---|---|
| 0 stops | 51 / 50 / 10 | **+5,589 / +5,510 / +1,465** | 20 / 21 / 7 |
| 1 stop | 61 / 70 / 22 | +154 / +404 / +25 | 7 / 8 / 4 |
| 2 stops | 36 / 46 / 8 | −1,091 / −1,610 / −152 | 3 / 4 / 1 |
| 3 or more | 11 / 22 / 9 | −1,070 / −2,190 / −505 | 0 / 0 / 0 |

- **All the money is made on days with no stop.** That is hindsight (a held winner blocks later trades), but it says what the plan is: a few clean days pay for the rest.
- **After 3 stops, nothing big ever came** in any period (29 trades). My "stand down after 3 stops" risk rule holds as a discipline. It is not an edge: P3's 9 such trades made +221.
- **After 1 or 2 stops she must still look.** 28 of the 77 big trades came after a stop that day, and the same-side re-entry made +887 / +360 / +553.
- **Nothing known by 09:30 marks a multi-stop day.** Gap, first-15-minute range, yesterday's range, the 14-day range: each flips between periods.

---

## 5. What I would do Monday

1. **Take / skip: unchanged.** DEEP signals only with real size. Shallow (C and D) on the paper line.
2. **Size: A = 5 lots, B = 3 lots.** A = DEEP + (tail on the 3-min extreme candle, or futures cover). In the roll week (last 5 sessions to the monthly expiry) only the tail counts [I].
3. **Ticket:** one new line, `GRADE A` or `GRADE B`. No tick count, no score.
4. **After 3 stops in the day: stand down.**
5. **Forward log, one row per signal:** grade letter, tail yes/no, cover yes/no, sessions left to expiry, "yesterday closed against the move", "two-sided yet", and whether the trade reached +1R (with the paper add's result).
6. **Kill conditions, set now:**
   - Grade A: after 40 A trades and 60 B trades forward, if A's points per trade are not above B's, go back to flat size.
   - DEEP alone: after 60 B trades forward, if they are net negative, B goes to paper and the plan is A only.
   - Add at +1R: after 40 paper adds, if they are net negative, drop it.
7. **Not Monday:** no clock rule, no cover-only rule, no add with real lots.

---

## 6. Rating

| What | Was | Now | Why |
|---|---|---|---|
| **Overall** | 6 | **6** | The grade is a better use of the same edge, not a new one |
| Location | 8 | 8 | Unchanged |
| Filter | 3 | **4** | A / B is a second, size-level read that holds in all three periods and beats its control. Minus: DEEP alone has made little since Aug 2025 (+500 in P2, −306 in P3) |
| Trade management | 6 | 6 | The +1R add is a candidate, by one draw |
| Automation readiness | 7 | 7 | Tail and cover are candle-and-OI facts at the bar close |
| Evidence quality | 5 | 5 | More tests, honestly failed, is good. But A was grouped after looking, about 60 reads were tried, and it is still futures points with no slippage |

Still 7 if DEEP and grade A confirm forward.

---

## Files

| File | What it does |
|---|---|
| `grade_defs.py` | Tail and cover exactly as `look_grade3.py` has them; the monthly expiry for the 96 live-recorded sessions |
| `grade_audit.py` → `out/grade_audit.txt` | §1: causality, roll week, clock and stop-size confounds, double counting, the grade on the whole path, lot tiers, tail neighbours |
| `grade_tails.py` → `out/grade_tails.txt` | §4: the groups, the 41 facts, the splits, the random controls, the day tables |
| `grade_leftout.py` → `out/grade_leftout.txt` | §2 and the before / after 11:00 picture |

**Run from the `tapemap` folder**, one at a time: `python -X utf8 docs/setup-review/fable/<name>.py`. From any other folder `lab.load()` silently returns 408 sessions instead of 499 (the live-recorded days are read by a relative path).
