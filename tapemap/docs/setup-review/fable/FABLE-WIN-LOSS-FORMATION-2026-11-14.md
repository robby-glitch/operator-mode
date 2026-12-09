# How winners and losers form, before and after the trigger (Sat 14 Nov 2026)

Her ask: "whats the difference usually is in the winning trade and lossing like how they look and form before and after the
signal … are there signs in flow oi futres oi price oderflow … does this these help us to find the extream of our legs".

This is a picture, not a skip-rule search. Script `docs/setup-review/fable/formation.py`, full output `out/formation.txt`.
Read-only. Futures points (f), fills at the level. **[M]** measured, **[I]** my reading. Medians and counts only.
Under 15 in a group = **too few**.

**The short answer.** Before the trigger, winners and losers look the same on every read we have. The difference shows
in the first 3 to 15 minutes **after** it, and it shows in price first. Nothing after the trigger pays as an early exit.
So the reads do not find the extreme in advance; they confirm it once it is in. Her trigger and her stop are the test.

---

## 1. The groups

Every zone signal taken **alone** (her stop, else held to 15:00). 2,035 signals, 27 Sep 2024 – 13 Nov 2026 [M].

| Group | Definition | Two years | Y1 (Sep 24 – Aug 25) | Y2 (Sep 25 – Nov 26) | Median stop | Median result | Median best move | Total |
|---|---|---|---|---|---|---|---|---|
| BIG winner | not stopped, closed +2R or +100 pts or better | 280 | 109 | 171 | 31 | +123 | 169 | +40,000 |
| SMALL winner | not stopped, closed above 0 | 249 | 99 | 150 | 34 | +28 | 69 | +8,177 |
| FLAT | not stopped, closed at or under 0 | 87 | 35 | 52 | 32 | −9 | 30 | −1,197 |
| QUICK stop | stopped within 15 min of the entry | 534 | 226 | 308 | 26 | −26 | 5 | −15,469 |
| SLOW stop | stopped later | 885 | 321 | 564 | 32 | −32 | 30 | −31,001 |

- **TRUE extreme** = from the signal's extreme, price travelled half the 14-day average range or more her way before it ever came back through the extreme. **FALSE** = it came back through first. TRUE 492 · FALSE 1,543.
- TRUE by group: BIG 246 of 280 · SMALL 111 of 249 · FLAT 16 of 87 · QUICK 1 of 534 · SLOW 118 of 885. So 118 trades had the true extreme and were still stopped later.
- When the stops come (1,419): within 3 min 71 · 4–9 min 248 · 10–15 min 215 · 16–30 min 271 · 31–60 min 250 · later 364. Median 23 minutes.
- Recent-days data: Dext order flow 118 signals (30 Sep – 13 Nov 2026: BIG 22 · SMALL 12 · FLAT 4 · QUICK 30 · SLOW 50). Option OI 203 signals (20 Aug – 13 Nov 2026: BIG 34 · SMALL 25 · FLAT 9 · QUICK 47 · SLOW 88). SMALL and FLAT are too few on Dext days.

Sign convention in every table: **+ means WITH the move being faded, so against her trade.** Time 0 is the trigger bar's close.

---

## 2. Before the trigger: they form the same way

Price against her entry, points (+ = price further out than her entry) [M, two years]:

| Group | −60 min | −30 | −15 | −9 | −3 | 0 |
|---|---|---|---|---|---|---|
| BIG | −44 | −23 | −3 | +11 | +14 | 0 |
| SMALL | −37 | −18 | +1 | +12 | +15 | 0 |
| QUICK stop | −55 | −28 | −6 | +7 | +12 | 0 |
| SLOW stop | −49 | −20 | +1 | +12 | +14 | 0 |

Distance from VWAP in σ [M, two years]:

| Group | −60 min | −30 | −15 | −9 | −3 | 0 |
|---|---|---|---|---|---|---|
| BIG | 0.77 | 1.32 | 1.58 | 1.82 | 1.69 | 1.09 |
| SMALL | 1.08 | 1.36 | 1.69 | 1.87 | 1.71 | 1.13 |
| QUICK stop | 1.03 | 1.43 | 1.75 | 1.88 | 1.77 | 1.19 |
| SLOW stop | 0.89 | 1.36 | 1.67 | 1.84 | 1.65 | 1.02 |

What was known at the trigger close (medians) [M, two years; Y1 / Y2 in brackets where it matters]:

| Fact at the trigger | BIG | SMALL | FLAT | QUICK stop | SLOW stop | Reading |
|---|---|---|---|---|---|---|
| Depth of the extreme, σ | 2.46 (2.43 / 2.49) | 2.45 | 2.46 | 2.36 (2.30 / 2.41) | 2.40 (2.36 / 2.42) | Quick stops are a little shallower. Small. |
| Stop distance, pts | 31 | 34 | 32 | 26 | 32 | A tight stop is hit sooner. Mechanical. |
| Approach speed, pts/min, last 15 min | 2.68 | 2.80 | 2.66 | 2.72 | 2.80 | Same |
| Last 5 bars' push, σ | 1.70 | 1.48 | 1.24 | 1.51 | 1.75 | Same (slow stops highest) |
| Bars of the last 20 that reached 2σ | 6 | 6 | 6 | 6 | 6 | Same |
| Closes in a row beyond 1σ (band walk) | 5 | 6 | 9 | 6 | 5 | Same, except FLAT |
| Leg into the extreme / 14-day range | 0.36 | 0.43 | 0.53 | 0.37 | 0.36 | Same |
| Leg / the day's range so far | 0.64 | 0.67 | 0.68 | 0.66 | 0.63 | Same |
| Minutes the leg took | 21 | 27 | 48 | 21 | 21 | Same |
| σ width / 14-day range | 0.108 | 0.135 | 0.172 | 0.116 | 0.115 | Same |
| σ width at −30 min against the trigger | 0.79 | 0.84 | 0.83 | 0.77 | 0.77 | Bands widen into every trigger alike |
| VWAP slope with the move, σ per 15 min | 0.22 | 0.15 | 0.14 | 0.20 | 0.20 | Same |
| Extreme-bar volume / its 20-bar median | 1.71 | 2.60 | 2.26 | 1.53 | 1.49 | A volume climax marks the SMALL and FLAT ones, not the big ones (both years) |
| Try number on this side | 2 | 2 | 3 | 2 | 2 | Same |
| Extreme beyond yesterday's high / low | 102 of 264 | 96 of 239 | 38 of 83 | 209 of 505 | 382 of 837 | Stops a little more often in new ground |
| Entry vs yesterday's close, 14-day ranges | 0.17 | 0.19 | 0.22 | 0.25 | 0.26 | Stops a little further from yesterday's close |
| Trigger time (median) | 10:26 | 11:48 | 13:45 | 10:30 | 10:27 | SMALL and FLAT are late-day trades that ran out of clock |
| Futures OI change, 30 min in, % | +0.19 | +0.10 | +0.09 | +0.17 | +0.23 | Same |

Order flow before the trigger, Dext days only (30 Sep – 13 Nov 2026) [M]:

| Dext read | BIG (22) | QUICK stop (30) | SLOW stop (50) |
|---|---|---|---|
| Delta per 3-min bar at −15 / −9 / −3 min, lots | +62 / +68 / +28 | +23 / +12 / +16 | +85 / +63 / +39 |
| The extreme bar's delta, lots | +170 | +57 | +190 |
| Trigger bar's delta, lots | −74 | −56 | −100 |
| Volume within 5 pts of the extreme, lots | 152 | 162 | 147 |
| Delta within 5 pts of the extreme, lots | +102 | +104 | +96 |

Option OI before the trigger, ATM ± 2, lakh (20 Aug – 13 Nov 2026) [M]:

| Over the 30 min into the trigger | BIG (34) | SMALL (25) | QUICK stop (47) | SLOW stop (88) |
|---|---|---|---|---|
| The other side's writers | added 90 | added 78 | added 41 | added 69 |
| Her side's writers | cut 17 | cut 17 | cut 16 | cut 14 |

**In trader words.** A winner's extreme and a loser's extreme are made the same way: the same speed, the same stretch, the
same band walk, the same widening bands, the same futures OI, the same footprint at the tip, the same option writers
(the other side piles in, her side covers, every time). There is no signature at the trigger close that a person could see live.
Three small leans, none strong enough to act on alone:
1. **Quick stops are slightly shallower and have a tighter stop** (2.36σ and 26 pts, against 2.46σ and 31). This is the DEEP rule's finding seen from the other end.
2. **On quick stops the pushers were not paying at the extreme** (extreme-bar delta +57 lots, against +170 and +190). Same read as yesterday's "ext-bar delta" candidate. 30 signals.
3. **A volume climax at the extreme goes with a small result**, not a big one. The big legs start from ordinary-volume extremes.

---

## 3. After the trigger: this is where they part

Price against her entry, points (+ = against her) [M, two years; both years and both sides agree, see `out/formation.txt`]:

| Group | +3 min | +9 | +15 | +30 | +60 |
|---|---|---|---|---|---|
| BIG | −4 | −11 | −18 | −29 | −59 |
| SMALL | −3 | −4 | −11 | −16 | −23 |
| FLAT | 0 | 0 | +2 | −1 | −10 |
| QUICK stop | **+7** | **+21** | +26 | +26 | +29 |
| SLOW stop | −1 | −2 | −2 | +5 | +12 |

Distance from VWAP in σ [M, two years]:

| Group | 0 | +3 min | +9 | +15 | +30 | +60 |
|---|---|---|---|---|---|---|
| BIG | 1.09 | 0.92 | 0.67 | 0.46 | −0.15 | −0.98 |
| SMALL | 1.13 | 1.09 | 0.94 | 0.68 | 0.43 | 0.18 |
| QUICK stop | 1.19 | 1.57 | 1.78 | 1.80 | 1.47 | 1.22 |
| SLOW stop | 1.02 | 1.03 | 0.96 | 0.96 | 1.13 | 1.12 |

The other reads, after the trigger [M]:

| Read | BIG | QUICK stop | SLOW stop | Days |
|---|---|---|---|---|
| Worst against her in the first 9 min, pts | 9 | 29 | 12 | two years |
| Best for her in the first 9 / 15 min, pts | 20 / 30 | 5 / 6 | 15 / 19 | two years |
| σ width at +15 / +30 / +60 min (1.00 at the trigger) | 1.02 / 1.02 / 1.05 | 1.12 / 1.22 / 1.39 | 1.02 / 1.05 / 1.15 | two years |
| VWAP slope with the move at +9 / +15 / +30 min (0.20–0.22 at the trigger) | 0.08 / 0.04 / 0.00 | 0.16 / 0.17 / 0.13 | 0.08 / 0.05 / 0.05 | two years |
| Volume per bar at +9 min / its normal | 0.69 | 0.92 | 0.62 | two years |
| Futures OI at +15 / +30 / +60 min, % above the trigger | +0.03 / +0.04 / +0.09 | +0.07 / +0.14 / +0.27 | +0.05 / +0.09 / +0.16 | two years |
| Dext delta per bar at +3 / +9 / +15 min, lots | −33 / −24 / −4 | +8 / +99 / +26 | −28 / −4 / −1 | Dext days |
| Dext CVD since the trigger at +9 / +15 / +60 min, lots | −186 / −187 / −1,388 | +96 / +332 / +604 | −78 / −147 / +205 | Dext days |
| Her side's writers at +15 / +30 / +60 min, lakh | +21 / +47 / +87 | −4 / −6 / 0 | +22 / +27 / +10 | option-OI days |
| The other side's writers at +15 / +30 / +60 min, lakh | +4 / −14 / −36 | +21 / +37 / +54 | +2 / +14 / +39 | option-OI days |

**What happens on the losers, in trader words.**

- **The quick stop (534 trades, −15,469).** It never works. The first bar after the entry closes 7 points against her, by 9 minutes it is 21 against, and its best move her way in 15 minutes is 6 points. Price goes straight back out to 1.8σ. The bands keep widening (12% in 15 minutes, 39% in an hour), VWAP keeps climbing with the move, volume does not dry up. On the Dext days the buying (or selling) comes back by the third bar (+99 lots) and CVD is +332 against her by 15 minutes. Her side's writers stop adding and the other side's writers add 21 lakh in 15 minutes. This is the trend resuming. The trigger was a one-bar pause.
- **The slow stop (885 trades, −31,001: the bigger bill).** For 15 minutes it looks like a winner: price sits 1 to 2 points her way, delta is on her side, her side's writers add 22 lakh, volume dries up. But it **never leaves 1σ**. It hangs between 0.96σ and 1.13σ for an hour while the winner is at 0.46σ by 15 minutes and through VWAP by 30. Its best move is 30 points, about one stop. Then price drifts back (+5 at 30 minutes, +12 at 60), the other side's writers come back (+14, +39 lakh), her side's fade (+27 → +10), and the stop goes. A slow stop is a fade that reached 1σ and found no second wave.
- **Futures OI is a one-sided sign.** On a BUY fade (a falling market) that fails, futures OI keeps building: +0.11% at 9 min, +0.31% at 30, +0.47% at 60, against +0.02 / +0.03 / 0.00 on the big BUY winners. On SELL fades it shows nothing (QUICK −0.00 / 0.00 / +0.04, BIG +0.02 / +0.07 / +0.22). Falling markets build shorts; rising ones do not build longs the same way [I].

---

## 4. True extreme against false extreme

| Read | TRUE (492) | FALSE (1,543) | Both years? | Live? |
|---|---|---|---|---|
| Price vs entry at +3 / +9 / +15 min | −4 / −11 / −19 | +2 / +5 / +6 | yes (Y1 −5 / −14 / −19 · Y2 −4 / −10 / −20) | yes, after |
| Distance from VWAP at +9 / +15 / +30 min, σ | 0.46 / 0.09 / −0.19 | 1.38 / 1.36 / 1.28 | yes | yes, after |
| Best for her in the first 9 / 15 min, pts | 22 / 33 | 10 / 13 | yes (Y1 27 / 38 · Y2 20 / 30) | yes, after |
| Worst against her in the first 9 min, pts | 10 | 16 | yes | yes, after |
| VWAP slope with the move at 0 / +9 / +15 min | 0.26 / 0.07 / 0.02 | 0.18 / 0.10 / 0.07 | yes | yes, after |
| Dext delta per bar at +3 / +9 / +15 min, lots | −53 / −26 / −46 | −6 / +20 / +12 | Dext days (32 / 86) | yes, after |
| Dext CVD since the trigger at +9 / +15 min, lots | −202 / −184 | +2 / +32 | Dext days | yes, after |
| Her side's writers at +9 / +15 / +30 min, lakh | +17 / +34 / +52 | +8 / +11 / +10 | option-OI days (59 / 144) | yes, after |
| The other side's writers at +9 / +15 / +30 min, lakh | −4 / −4 / −21 | +5 / +9 / +18 | option-OI days | yes, after |
| Band walk into the extreme, closes in a row | 4 | 6 | yes (4 / 6 in both) | at the trigger |
| Minutes the leg took | 15 | 24 | yes | at the trigger |
| VWAP untouched, minutes | 18 | 33 | yes | at the trigger |
| Depth of the extreme, σ | 2.50 | 2.39 | yes (2.49 / 2.32 · 2.51 / 2.41) | at the trigger |
| Last 5 bars' push, σ | 2.11 | 1.51 | yes | at the trigger, but see below |
| Stop distance, pts | 37 | 28 | yes | at the trigger, but see below |

- **At the trigger:** a true extreme tends to come from a **short, sharp leg** (15 minutes from VWAP, 4 closes beyond 1σ, VWAP touched 18 minutes ago) that ran **deeper** (2.50σ). A false one comes after a longer walk (24 minutes, 6 closes, VWAP untouched 33 minutes). These are leans of medians with wide overlap; they agree with DEEP and with her TREND check and add nothing new.
- **A warning on two rows:** my TRUE definition counts the stop distance as part of the travel, so "bigger stop" and "bigger last push" are partly built into the label. When the groups have the same stop (BIG 31 against SLOW 32) the push is the same (1.70 against 1.75). Do not read those two rows as signs.
- **After the trigger:** a true extreme is confirmed fast and by everything at once. Price is 11 points her way at 9 minutes and at VWAP by 15. VWAP stops climbing (slope 0.26 → 0.07 → 0.02). Dext delta stays on her side for every bar. Her side's writers add 34 lakh in 15 minutes while the other side cuts.
- **Counts for the two simplest live reads** [M, two years, signals still alive at the read]:
  - 3 minutes after the entry, the bar closed on her side of the entry: 174 of 964 ended BIG. Closed on the wrong side: 106 of 1,000.
  - 15 minutes after, price is back inside 1σ: 201 of 836 ended BIG. Still beyond 1σ: 79 of 665.

**Can the extreme be found live?** Not before it and not at the trigger. By 15 minutes after, yes: "back inside 1σ, VWAP gone flat, delta still hers, her writers adding" is what a true extreme looks like, and all four are on her screen.

---

## 5. Is there a "get out early" sign? No.

Each read was taken only on trades still alive at that minute. "Rest" = what the trade made from that minute to its end [M].

| Live read | Trades it flags | Later stopped | Ended BIG | Rest of the flagged | Rest of the others | Y1 flagged / others | Y2 flagged / others |
|---|---|---|---|---|---|---|---|
| +3 min: closed on the wrong side of her entry | 1,000 | 754 | 106 | +1,646 | −358 (964) | +180 / +1,734 | +1,466 / −2,092 |
| +9 min: closed on the wrong side | 797 | 588 | 74 | +2,038 | −130 (919) | +1,180 / +1,796 | +857 / −1,926 |
| +15 min: closed on the wrong side | 559 | 413 | 42 | +112 | +923 (942) | −78 / +2,986 | +190 / −2,063 |
| +9 min: best move so far under half her stop | 914 | 624 | 105 | +2,164 | −256 (802) | +1,453 / +1,524 | +711 / −1,780 |
| +9 min: price has been within 5 pts of her stop | 228 | 183 | 28 | +1,151 | +757 (1,488) | +884 / +2,093 | +267 / −1,336 |
| +9 min: closed back beyond 2σ | 66 | 53 | 3 | +287 | +1,621 (1,650) | +529 / +2,447 | −242 / −827 |
| +15 min: still beyond 1σ | 665 | 431 | 79 | +780 | +255 (836) | +1,188 / +1,720 | −407 / −1,465 |
| +15 min: futures OI above the trigger | 882 | 534 | 156 | +1,642 | −777 (615) | +3,378 / −470 | −1,736 / −307 |
| +9 min: Dext CVD since the trigger against her | 40 | 24 | 7 | +612 | −373 (60) | Dext days only | |
| +15 min: the other side's writers added | 82 | 50 | 19 | +950 | −498 (72) | option-OI days only | |

- Over the two years every "bad-looking" group still makes money from that minute on, in total. In Y2 it makes more than the good-looking group; in Y1 less, but still positive on all but one read (−78). The reason is plain: a trade that is underwater at 9 minutes is close to its stop, so what is left to lose is small, and 74 of those 797 still became big winners.
- No read holds in both years as an exit. Futures OI flips sign between the years.
- This agrees with yesterday's tests: the time stop, the stop-to-cost and "stand down after 2 stops" all made the plan worse.
- **The stop is the early exit.** A quick stop costs a median 26 points and is over in 15 minutes. Getting out sooner saves a few points on the losers and gives away the big ones.

---

## 6. Which signs are strong, which are noise

| Sign | Verdict |
|---|---|
| Price 3–15 min after the trigger (her side of the entry, back inside 1σ, to VWAP by 30 min) | **Strong.** Both years, both sides. It is the first and cleanest confirmation. |
| VWAP slope flattening after the trigger | **Strong.** Both years. |
| Bands widening again after the trigger (12% in 15 min) | **Strong as a description** of a quick stop; by then the stop is usually hit. |
| Dext delta staying on her side, CVD falling her way after the trigger | Agrees with price on 118 signals. Recent days only. Confirms; does not lead. |
| Option writers after the trigger (her side adding, other side cutting) | Agrees with price on 203 signals. Recent days only. Confirms; follows price (A332: effect, not cause). |
| Depth, a short sharp leg, VWAP recently touched (at the trigger) | Weak leans, both years. Already in DEEP and TREND. |
| Extreme-bar delta (pushers paying at the extreme) | A lean on 30 quick stops. Candidate from yesterday, still on the forward log. |
| Futures OI | Noise before the trigger. After it, a sign on failing BUY fades only. |
| Volume climax at the extreme | Not a sign of a big leg; goes with small results. |
| Approach speed, bars at 2σ, leg size, day's range used, tries, band width, footprint at the tip, option writers before the trigger | **Noise.** The same in every group. |
| Anything as an early exit | **Does not pay.** |

---

## 7. Six trades to open on her own chart (Dext days)

| Day | Trigger | Side | Group | Extreme | Entry | Stop pts | Result alone | Best move | Stopped | Depth | Ext-bar delta | First bar's delta after | CVD at +9 min | Price vs entry +3 / +9 / +15 min | Other side's writers at +15 min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 21 Oct 2026 | 09:45 | SELL | BIG | TRUE | 23,088f | 47 | +384 | 426 | — | 2.93σ | +296 | −203 | −657 | −20 / −55 / −53 | −22.8 lakh |
| 11 Nov 2026 | 09:48 | SELL | BIG | TRUE | 25,433f | 26 | +220 | 225 | — | 2.19σ | −163 | −327 | −499 | −16 / −46 / −26 | −4.6 |
| 2 Nov 2026 | 13:42 | BUY | SMALL | FALSE | 23,294f | 42 | +68 | 96 | — | 2.33σ | +406 | +6 | +21 | +4 / +4 / −10 | +25.2 |
| 22 Oct 2026 | 09:33 | SELL | QUICK stop | FALSE | 22,587f | 61 | −61 | 10 | 09:40 | 5.83σ | −180 | +6 | +432 | +17 / +73 / +103 | +12.9 |
| 30 Oct 2026 | 09:42 | SELL | QUICK stop | FALSE | 23,020f | 44 | −44 | 9 | 09:50 | 3.62σ | −154 | −18 | +645 | +3 / +23 / +13 | +21.3 |
| 28 Oct 2026 | 09:54 | SELL | SLOW stop | FALSE | 22,700f | 30 | −30 | 133 | 12:10 | 2.86σ | +409 | −383 | −727 | −29 / −80 / −76 | −19.3 |

How to read them side by side:
- **21 Oct and 11 Nov (big):** the first bar after the entry is heavy selling (−203, −327 lots), price is 46 to 55 points her way in 9 minutes, the other side's writers cut.
- **22 Oct and 30 Oct (quick stops):** the first bar is flat (+6, −18 lots), price is against her at once, CVD is +432 and +645 against her by 9 minutes, the other side's writers add.
- **28 Oct (slow stop):** it looks exactly like the two big ones for 15 minutes (−383 lots, 80 points her way, writers cutting), runs 133 points, and still comes all the way back by 12:10. This is the trade no early read catches, and the reason for her trail.
- **11 Nov** is also the shallow SELL that DEEP skips. After the trigger it looks like a true extreme in every column.

---

## 8. Does it change the plan or DEEP?

**DEEP: no change.** The formation picture says the same thing DEEP says, weakly (quick stops are shallower: 2.36σ against 2.46σ),
and shows why no sharper rule exists: at the trigger the groups overlap on everything.

**The plan: the rules do not change. Three things are added to how the trade is read, none of them a rule:**

1. **A 15-minute check on the HOLD line (information).** "Back inside 1σ · VWAP flat · delta hers · her writers adding" = the extreme is behaving like a true one. It is a reason to hold with conviction. It is not an entry filter and its absence is not an exit.
2. **Do not exit early on any of these reads.** Section 5 is the evidence. The stop does that job at a median 26 points.
3. **Expect the slow stop.** 885 of the 1,419 stops come after 15 minutes, from trades that were working. The only tested answers to it are the ones already in the plan: hold, and the trail after 150 points.

**One thing worth a separate test (not done here):** a trade that gets back inside 1σ within 15 minutes is confirmed, and one that
has not left 1σ after 30 minutes is a slow-stop candidate. Whether to ADD on the first, at the first pullback, is a sizing
question for the forward paper line. It needs its own whole-path test before anyone trades it.

**Rating: unchanged** (overall 6; location 8, filter 3, management 6, automation 7, evidence 5).

## Limits

- Each signal is taken alone, to 15:00. On the real path some of these are never taken, and the plan exits some earlier (flip, trail).
- Dext: 29 days, 118 signals. Option OI: 52 days, 203 signals. Every order-flow and option-OI number is from Aug – Nov 2026 only.
- Medians hide the spread. The groups overlap heavily on every read at the trigger.
- Lots are contracts / 65 [I]. Futures points, not option premium.
