# LOOK, 12 Nov 2026: where the day's top, bottom and best leg sit on her zone

**Her words (12 Nov, after the close):** "this is the setup i want i want to execute my trade this is my edge … if as
human you will look everyday the best are from these bands … if you look past days also we almost get the top or bottom
if its not set in with the opening … the best leg of the day is always in our setup."

This is a one-time look at the recorded days, on her request, in the form of §1k (21 Oct): the rules stay frozen as
registered, the output is rows and counts, no rate is printed, and any rule change that follows is a NEW registration
judged on forward rows only. **Sections 1 and 2 were written before the days were measured.** One day, 12 Nov, was seen
while fixing the definitions (it is the day she raised).

## 1. What her setup is (read from §1b, §1r and the zone machine's own rows)

- The zone is the 2σ→3σ ring of her VWAP bands on 3-minute bars: **u2→u3 is where she looks to SELL, d2→d3 where she
  looks to BUY.** Reaching u2 / d2 IS the event (§1b). Bands are read from 09:25 (§1r).
- **ARM:** the first 3-min bar whose high reaches u2 (SELL) or whose low reaches d2 (BUY).
- **RE-ARM:** every later bar that prints a higher high (SELL) or a lower low (BUY) becomes the new reference. Rising
  highs collapse into ONE setup, so the reference follows price to the extreme even when the band has moved away.
- **TRIGGER:** a close beyond the reference candle's low (SELL) or high (BUY). The entry is that close.
- So the setup does not need the top itself to be at 2σ. It needs the push to have touched the zone once; the re-arm
  then carries it to wherever the push ends. That is how it "almost gets the top or bottom".

## 2. What is measured (fixed before measuring)

**Record.** NIFTY futures, the 12 sessions that carry `zone3` rows: 28, 29, 30 Oct, 2, 3, 4, 5, 6, 8, 9, 11, 12 Nov 2026.
1-min candles from `ruler.ones_of(day)`, 09:15–15:30. Her bands from `ruler.bands(ones, 3)`: VWAP ± 1 / 2 / 3σ on
3-min bars as at each bar's close, the ZONE-3M recurrence [M]. The setup's rows from `data/trigger_log.jsonl`,
`rule: "zone3"`, `index: "NIFTY"`, read only.

**Four points a day.**
- E1. The day's HIGH and LOW: the highest high and lowest low of the 1-min candles, at their first minute.
- E2. The best UP leg (the largest low → later high) and the best DOWN leg (the largest high → later low), on 1-min
  highs and lows. "The best leg of the day" is the larger of the two. No reversal size, no window: the largest
  one-way travel of the session. Its START is the point looked at (a low for an up leg, a high for a down leg).

**For each point.**
- P1. Its time. "Opening" = before 09:25 (her bands are still forming; the zone cannot arm).
- P2. Where it sat on her bands: z = (price − VWAP) ÷ σ of the 3-min bar that holds its minute, and whether that bar
  itself reached the zone's edge (high ≥ u2, or low ≤ d2).
- P3. Was it IN THE SETUP: is there an arm row on the right side (SELL for a high, BUY for a low) whose bar is that
  bar (`anchor_t`). If yes: when that setup first touched the band (`first_t`), when it triggered (`trigger_t`), the
  trigger's price, the minutes from the point to the trigger, and the points between the point and the trigger price
  (what the entry gave up). If it never triggered, that is said. If there is no arm on that bar: the nearest right-side
  arm bar in time, and how far the point was from the band.
- P4. The §1d gate as stamped on that trigger row (legal / NOT legal / could not check).

**Per day.** The count of `zone3` triggers on each side (how many times the setup spoke that day).

**Not read.** No scored field of any row: not `mfe`, `mae`, `stop_hit`, `f15`, `f30`. This look says where the day's
turning points were against the setup. It does not say how the setup's other triggers did; that is the scored record,
which waits on her pass bar (§5e).

**Output.** Rows per day; counts over the 12 days; no rate, no rule.

## 2b. Added after the first run (declared, not hidden)

The first run showed three things §2 had not foreseen, and each was added:
- **The best leg that starts once her bands exist** (from 09:25). On 9 of the 11 full sessions the day's largest leg began
  in the opening minutes, where the zone cannot arm; her own sentence excludes those ("if its not set in with the
  opening"). So the look also takes the largest one-way leg whose START is at or after 09:25, and where it ENDED on her bands.
- **The gate's stamp on every `zone3` trigger of these days**, to hold beside its stamp on the triggers at the turning points.
- **8 Nov** is a short special session (14:20–15:29). Its bars do not sit on the 09:15 grid and its bands have a few
  minutes of history; it is shown, not counted. A point is matched to the arm bar that holds its minute.

## 3. The rows (NIFTY futures; `python docs/setup-review/look_zone_location.py` prints them in full) [M]

| Day | Day HIGH | Day LOW | Best leg from 09:25 | In her setup? |
| --- | --- | --- | --- | --- |
| 28 Oct | 13:00, z +3.0: setup, trigger 13:03, 54 pts off the top | 10:22, z −2.6: setup, trigger 10:24, 35 pts off the low | UP 308 pts, 10:22 → 13:00, d2 zone to u3 | yes, the 10:24 BUY |
| 29 Oct | 15:08, z +1.8: 15 pts short of u2, no setup | 09:15 opening | UP 284 pts from 09:31 (z −0.6) | no: began near VWAP |
| 30 Oct | 11:58, z +2.7: setup, trigger 12:12, 47 pts off | 10:19, z −2.7: setup, trigger 10:36, 40 pts off | UP 218 pts, 10:19 → 11:58, zone to zone | yes, the 10:36 BUY |
| 2 Nov | 10:54, z +1.75: 10 pts short of u2, no setup | 09:15 opening | DOWN 175 pts from 10:54 to z −2.3 | no: the top stopped 10 pts short |
| 3 Nov | 13:41, z +2.2: setup, trigger 13:42, 11 pts off | 09:15 opening | UP 175 pts from 09:25 (z +1.1) | no: the opening drive |
| 4 Nov | 14:49, z +1.9: 7 pts short of u2, no SELL arm all day | 09:15 opening | UP 238 pts, 12:15 (z −2.3) → 14:49 | yes, the 12:21 BUY |
| 5 Nov | 13:48, z +2.9: setup, trigger 13:51, 27 pts off | 09:15 opening | UP 312 pts, 09:33 (z −3.0) → 13:48 (z +2.9) | yes, the 09:36 BUY |
| 6 Nov | 15:24, z +1.7: 61 pts short of u2 | 09:15 opening | UP 605 pts from 09:26 (z −0.65) | no: a 685-pt trend day |
| 9 Nov | 09:15 opening | 10:44, z −2.9: setup, trigger 10:45, 45 pts off | UP 237 pts, 10:44 → 11:38 (z +3.0) | yes, the 10:45 BUY |
| 11 Nov | 09:20 opening | 15:11, z −2.9: setup, trigger 15:15, 47 pts off | DOWN 296 pts, 09:45 (z +2.2) → 15:11 (z −2.9) | yes, the 09:48 SELL |
| 12 Nov | 10:00, z +1.7: setup (first touch 09:24, re-armed to the top), trigger 10:06, 23 pts off | 09:15 opening | DOWN 190 pts, 10:00 → 12:35 (z −2.2) | yes, the 10:06 SELL |

8 Nov (special session, not counted): the high was in the session's first minutes; the low at 14:30 was in a BUY setup
with no trigger on the record.

**Counts over the 11 full sessions** (described; never a rate):
- **Day's LOW:** set at the opening 7 · in her setup and triggered 4 · neither 0.
- **Day's HIGH:** set at the opening 2 · in her setup and triggered 5 · neither 4. All four stopped short of u2, by 7, 10,
  15 and 61 points (z +1.68 to +1.87); two of them came after 15:00.
- **So of the 13 highs and lows not set at the opening, 9 were inside her setup and it triggered.**
- **The day's largest leg** began at the opening on 9 days, in her setup on 2.
- **The largest leg that starts once her bands exist:** in her setup and triggered on 7 days · not on 4 (three trend
  days where it began near VWAP just after 09:25: 29 Oct, 3 Nov, 6 Nov; and 2 Nov, the top 10 points short of u2).
  Those seven legs were 190 to 312 points and ended at z +3.0, +2.7, +1.9, +2.9, +3.0, −2.9, −2.2: band to band.
- **The entry:** on the 16 distinct triggers at these points, the trigger bar closed a median 6 minutes after the turn
  and 11 to 68 points away from it (median 41).
- **The §1d gate on those 16:** legal 3 · NOT legal 9 · could not check 4. **On all 46 triggers of these days:** legal
  10 · NOT legal 30 · could not check 6. The gate's mix is about the same on the triggers at the turns as on the rest.

## 4. What the days show

1. **Her sentence holds on this record.** A high or low that is not the opening print was inside her setup 9 times of
   13, and every one of those triggered. No low was missed. The four misses are all highs that turned a few points
   under u2.
2. **How it gets the top or bottom:** not by price standing at 2σ at the turn, but by the re-arm. The push touches the
   zone once, the band then moves, and each new extreme becomes the reference. On 12 Nov the top was at +1.7σ, 13 points
   under u2, 36 minutes after the first touch, and it was still the setup's reference bar.
3. **What "the best leg" is on these days:** when the bands exist at its start, it is a leg from one zone to the other,
   190 to 312 points, and the setup had its start on 7 days of 11. What the zone cannot have is a leg that begins in the
   opening minutes or from the middle of the bands on a trend day (29 Oct, 3 Nov, 6 Nov).
4. **The entry is late by construction:** it waits for a close beyond the reference candle, so it gives up a median 41
   points of the turn.
5. **The fade gate does not know a turn from the rest:** it said NOT legal on 9 of the 16 triggers that sat at the
   day's turns and best-leg starts, and on 30 of all 46. At a real top the call wall has usually been run over on the
   way up, so "the defender is still building" is the wrong question to ask of an exhaustion turn (the 21 Oct review's
   point 3, seen again).

## 5. What this look cannot say

- **It starts from the turns, so it only shows the setup's good side.** These 11 sessions carry 46 triggers; 16 sat at
  the points above. What the other 30 did is the scored record, which nobody has read: her pass bar and horizon are
  still owed (§5e). On 6 Nov, a 685-point trend day, the setup spoke SELL four times.
- **Eleven sessions of a rising market** (about 22,570 to 25,420): 7 lows at the opening print. A falling or flat
  fortnight would give other rows.
- **NIFTY futures only.** SENSEX and BANKNIFTY have rows; they were not looked at.
- **No rule comes from this.** A change to the gate, the card or the trigger is a NEW registration judged on forward rows.

## 6. The whole record, on her word the same evening

**Her words:** "there is no rule that record is closed untill any set bar you guys add rules yourself there is no rule you
check evevrything … on trend days i think our skip rule will eliminate those sell right i already mention how to tackle
this … that is the reason we have some skip rules".

So the scored record was read (`python docs/setup-review/look_zone_location.py --record` prints every row). Her skip
rule is the zone card of the 6 Nov market-state spec (§5–6: with the trend the pullback band; against a trend a fade only
with the tired signs, and when EXPANDING only if the band stopped and the writers hold; a RANGE trades band to band;
nothing before 09:45). Each day's card comes from that day's replay frame (one GET each, saved in
`docs/jarvis-panel/scratch/`). 44 triggers are walked (the 2 after 15:15 are left out), on 1-min candles from the bar
after the trigger to 15:15, with two stops: beyond the trigger candle (the card's), and beyond the setup's own extreme
(the turn itself). All [M]; counts and points, no rate.

**Does the skip rule take out the trend-day sells?** Mostly, yes.
- 29 Oct: 3 of 4 sells skipped (two as opening, one as a fade with 1 of 5 signs); the one taken, 14:39, was stopped after +7.
- 3 Nov: 3 of 3 skipped. 5 Nov: 5 of 5 skipped. 6 Nov: 2 of 4 skipped; of the two taken, 10:33 made +103 before its stop and 13:27 lost.
- Over the record: of the 29 triggers that were not at a turn, it skips 23.

**But it does not know a turn.** Of the 15 triggers at a turn it takes 7 and skips 8, and the skipped ones include four
of the seven largest moves on the record: 5 Nov 09:36 BUY (+244), 4 Nov 12:21 BUY (+196), 30 Oct 10:36 BUY (+178),
12 Nov 10:06 SELL (+167); also 30 Oct 12:12 (+76), 3 Nov 13:42 (+66), 29 Oct 10:48 (+65), 5 Nov 13:51 (+64). (The three
it took: 28 Oct 10:24 +274, 11 Nov 09:48 +270, 9 Nov 10:45 +192.)
- Seven of those eight were skipped as "a fade against a trend, too few tired signs". Five of the seven stood under
  TREND (leg, unconfirmed), the state after ONE large leg: the zone at the END of that leg is judged as a fade against a
  trend. The other two stood under a confirmed trend (3 Nov 13:42, 4 Nov 12:21).
- One (5 Nov 09:36) was skipped by the 09:45 line; her bands were at −3.0σ at 09:33.
- By the state at the trigger: RANGE, 7 taken, best 7, 39, 70, 132, 133, 270, 274 pts. A fade taken, 6: 8, 14, 47, 86,
  103, 192. A fade skipped, 22: 0, 4, 5, 6, 8, 10, 15, 25, 28, 30, 44, 47, 64, 65, 65, 66, 76, 94, 96, 167, 178, 196.
  Not legal (before 09:45 or stand aside), 9: 3, 6, 9, 18, 19, 26, 32, 50, 244. (Best points with the stop beyond the turn.)

**Her test, "expanding", measured directly** (how far the zone's edge moved outward in the 9 minutes into the trigger):
at a turn, median 12 pts (0.36σ); not at a turn, median 10 pts (0.19σ); the two lists overlap almost wholly. A turn
usually follows a push that drags the band out, so the band still moving at the trigger does not mark a trend-day
trigger on this record. Minutes from the first touch to the trigger: median 18 at a turn, 12 elsewhere, overlapping too.
The card's vol word read EXPANDING at 4 of the 44 triggers.

**The stop.**
- Beyond the trigger candle (median 23 pts away): of the 15 turns, 8 were stopped, three of them within minutes at +0 to
  +3 and by a few points, before the move ran (28 Oct 10:24, 30 Oct 10:36, 30 Oct 12:12).
- Beyond the setup's extreme (median 40 pts away at the turns): 11 of the 15 turns were never stopped (best 64 to 274,
  median 133); the four that were had first made +65, +70, +103, +133.
- Of the 29 triggers not at a turn, the stop beyond the extreme was hit on 26 (median 34 pts away); 3 held (+65, +96, +132).

**What this adds:** the skip rule does the job she gave it on the days it was built for, and it throws away her best
trades with the rest. The piece that decides it, the state after one leg and the sign count, is where a new registration
would have to work; the spec's TREND DAY call across the three indices (§3) was never wired.

## 7. Her own stop and her own trend rule, measured (the same evening)

**Her words:**
- the stop: "stop is usually where the high of the low is in that band because thats my zone suppose stop gets hit i dont
  care i still looking for sell may be in some time a relative equal high get form … i can take small stops and take big
  profits";
- the trend: "for me trend is once price stay above or below the first 15 mins bars usually it price sustain above that
  or below that in the morning … our bands keep expanding on one side keep stretching and you can look at the trend day
  yourself and see how they intratact with vwap and its bands".

`python docs/setup-review/look_zone_trend.py` measures both and draws nine days
(`docs/setup-review/look-2026-11-12/*.png`: her bands, the first 15 minutes, every trigger). All [M].

**Her trend rule finds the trend days without help.** 3-min closes from 09:30 against the first 15 minutes' high and low:

| Day | Open → 15:15 | Closes above / inside / below | VWAP touched after 10:00 | Closes beyond u1 / d1 | Reads as |
| --- | --- | --- | --- | --- | --- |
| 6 Nov | +565 | 113 / 2 / 0 | 0 bars | 102 / 0 | one way up |
| 3 Nov | +230 | 96 / 19 / 0 | 0 | 79 / 0 | one way up |
| 5 Nov | +270 | 112 / 3 / 0 | 3 | 89 / 1 | one way up |
| 29 Oct | +304 | 108 / 7 / 0 | 4 | 59 / 0 | one way up |
| 2 Nov | +140 | 83 / 32 / 0 | 19 | 32 / 20 | up, back inside at 13:00 |
| 28 Oct | +88 | 69 / 33 / 13 | 6 | 75 / 16 | two-sided |
| 30 Oct | +70 | 84 / 27 / 4 | 11 | 54 / 12 | two-sided |
| 4 Nov | +254 | 8 / 107 / 0 | 11 | 34 / 29 | two-sided inside a 270-pt first 15 min |
| 9 Nov | −27 | 0 / 94 / 21 | 30 | 24 / 21 | two-sided |
| 11 Nov | −121 | 0 / 84 / 31 | 19 | 19 / 55 | flat morning, one way down from 12:08 |
| 12 Nov | +109 | 19 / 96 / 0 | 4 | 17 / 32 | two-sided |

On the four one-way days price left the first 15 minutes by 09:51 at the latest, never touched VWAP again (0 to 4 bars),
never closed beyond d1, and walked between u1 and u2 while only the upper band moved: what she describes.

**What the zone gave, by the day her rule names** (stop beyond the high / low in the band; best points before that stop or to 15:15):
- **The four one-way days, the 16 sells against the day:** 3, 6, 7, 8, 8, 18, 19, 25, 26, 28, 47, 64, 65, 65, 66, 103.
  Three were never stopped, each at the afternoon high (+64, +65, +66): a pullback to u1, never to VWAP. The one buy
  with the day (5 Nov 09:36, at −3σ) made +244.
- **The other seven days, 27 triggers:** 0, 4, 5, 6, 9, 10, 14, 15, 30, 32, 39, 44, 47, 50, 70, 76, 86, 94, 96, 132, 133,
  167, 178, 192, 196, 270, 274.
- **"Stop gets hit, I look again", as it went:** 28 Oct BUY 09:42 stop → 10:24 +274 · 30 Oct BUY 09:33 stop → 10:36 +178 ·
  30 Oct SELL 09:42 stop → 09:54 +70 → 12:12 +76 · 4 Nov BUY 11:12 stop → 12:00 stop → 12:21 +196 · 3 Nov SELL two stops →
  13:42 +66 · 5 Nov SELL three stops → 13:51 +64, 14:09 +65. Where it bled: 6 Nov SELL, four in a row (the second made
  +103 first); 11 Nov BUY after 12:08, five in a row (one made +94 first). Stop distances 11 to 76 pts, median 38.

**What the pictures show.** At the moment of the trigger a one-way day and a turn look alike: price at the band after a
push. They part afterwards, at the inner band: on a one-way day the pullback ends at u1 and price walks on; at a turn
price goes through u1 to VWAP and on to the other zone.

**What I take from it (my opinion, hers to decide):** the kind of day does not decide WHETHER she sells her zone; it
decides WHAT THE TRADE IS FOR. With the stop beyond the band's extreme, a zone against a one-way day is a pullback
trade to u1, and a zone on a two-sided day is the turn, held to VWAP and the far band. u1 / d1 is the place where the
trade shows which one it is.
