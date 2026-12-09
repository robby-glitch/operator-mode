# Fable on today's NIFTY signals — Tue 17 Nov 2026 (expiry day)

Advisory only. [M] measured, [I] inferred. s = spot, f = futures.
12 signal rows, 6 separate trade ideas. Under 15 rows: inconclusive. This is a description, not a rule.

How "after" is measured: from the first 1-min futures bar AFTER the post reached you, not from E. Stop = the signal's own stop. "15:00" = 25,422f [M].
"late" = E was already gone at the post.

## The table [M]

| # | closed / reached you | kind | side | E (s\|f) | stop (s\|f) | depth · try | first price after post | MFE | MAE | stop | at 15:00 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 09:25 / 09:28 | FADE-D | SELL | 25,324s\|25,360f | 25,368s\|25,403f | shallow (at VWAP) · sell 1 | 25,374f (14 better than E) | +48 at 09:37 | −33 | HIT 09:46 | stopped |
| 2 | 09:39 / 09:43 | plan lane | BUY | 25,375f | 25,326f | DEEP (ext 2.5σ) · buy 1 | 25,378f | +172 at 12:01 | −8 | not hit | +44 |
| 3 | 09:45 / 09:48 | ZONE 3/4 | BUY | 25,336s\|25,375f | 25,274s\|25,313f | d2 touched 09:33 · buy 1 again | 25,401f (26 LATE) | +150 at 12:01 | −31 | not hit | +21 |
| 4 | 10:00 / 10:04 | plan lane | SELL | 25,399f | 25,418f | shallow (ext 1.9σ) · sell 2 | 25,400f | +5 | −20 | HIT 10:15 | stopped |
| 5 | 10:05 / 10:08 | ZONE 3/4 | SELL | 25,366s\|25,399f | 25,406s\|25,439f | same idea as 4 | 25,407f (8 better) | +12 | −33 | HIT 10:17 | stopped |
| 6 | 10:30 / 10:33 | plan lane | SELL | 25,420f | 25,460f | DEEP (ext 2.6σ) · sell 3 | 25,424f | +6 | −38 | HIT 10:56 | stopped |
| 7 | 10:35 / 10:38 | ZONE 2/4 | SELL | 25,380s\|25,420f | 25,423s\|25,463f | same idea as 6 | 25,429f (9 better) | +12 | −37 | HIT 10:57 | stopped |
| 8 | 11:36 / 11:39 | plan lane | SELL | 25,478f | 25,497f | DEEP (ext 2.4σ) · sell 4 | 25,480f | +7 | −17 | HIT 11:46 | stopped |
| 9 | 11:40 / 11:43 | FADE | SELL | 25,439s\|25,478f | 25,494s\|25,532f | same idea as 8 | 25,485f (7 better) | +4 | −66 | HIT 11:55 | stopped |
| 10 | 11:40 / 11:43 | ZONE 3/4 | SELL | 25,439s\|25,478f | 25,462s\|25,501f | same idea as 8 | 25,485f | +4 | −66 | HIT 11:55 (bar ran through it) | stopped |
| 11 | 12:03 / 12:06 | plan lane (it said SKIP) | SELL | 25,522f | 25,551f | DEEP (ext 2.1σ) · sell 5 | 25,520f | +150 at 13:12 | −30 | not hit (high 25,550.6f, a tick away) | +99 |
| 12 | 12:10 / 12:13 | ZONE 2/4 | SELL | 25,477s\|25,522f | 25,518s\|25,563f | same idea as 11 | 25,543f (21 better) | +173 at 13:12 | −5 | not hit | +121 |

What the plan lane booked [M], each trade once:
- Plan A: BUY +24.3 (flipped 10:02) · SELL −18.7 · SELL −40.0 · SELL −18.9. Sum −53.3.
- Plan B: BUY +45.0 (flipped 10:32) · SELL −40.0 · SELL −18.9. Sum −13.9.
- The 09:39 BUY's own stop (25,326f) was never hit all day [M].

## My card at each post, no hindsight

I used only the 5-min rows that had closed before each post.

**1 · FADE-D SELL 09:28**
- Q0: yes. Day FOR: too early, first 15 minutes.
- Q3 who was forced: nobody. Up leg had fut OI +0.41 L [M] = fresh longs. CE +221 L and PE +240 L [M]: both sides writing.
- Q4 attacker fed: no.
- E 25,360f was AT VWAP (25,364f). That is not a zone.
- Q5: nothing to express.
- **Verdict then: skip / paper.** Too early, at VWAP.
- After: +48 first, then stopped. A quick booker made money, a holder lost.
- Card help: skip avoided the stop. It would also have skipped the +48. Neutral.

**2 · Plan BUY 09:43** (the day's trade)
- Q0: yes. Day FOR: two-sided, value right here.
- Q3: down leg 25,397 → 25,326f had fut OI −0.31 L [M] = longs leaving, not fresh shorts. Sellers not forced, not fed by futures.
- Q4 warning, half: CE writers adding +89 L behind price, PE 25,300s wall −34 L in one minute at 09:37 [M].
- Deep, first try, fill was there (25,378f vs E 25,375f).
- Q5: sell the ITM/ATM put, or buy the call. Expiry gamma pays a buyer if it runs [I].
- **Verdict then: take, small.** Deep and first try, with a half warning.
- From 09:45 the card turns CONFIRM: CE likhne wale bhage (−82, −30, −41 L), PE writing +130, +104, +85 L, fut OI rising [M]. "They are with you. Hold."
- Card help: YES, on the hold. Plan A flipped out at +24. The card would not have flipped (see 4). The trade went to +172 and its stop was never hit.

**3 · ZONE BUY 09:48**
- Same trade as 2, five minutes later. E 25,375f was gone: first price 25,401f, z +1.3, above VWAP.
- **Verdict then: do not chase. If already long from 2: HOLD, CONFIRM.**
- After: from 25,401f it still paid +150, with −31 on the 13:10 drop.
- Card help: kept size off a late fill. It cost the points a chaser would have made.

**4 and 5 · SELL 10:04 / 10:08**
- Day FOR: buyers in charge since 09:45.
- Q3: the CE writers were the forced side. This sell stands in front of them.
- Q4 attacker fed: YES, all three. CE writers leaving, PE writing behind price, fut OI up with price [M]. Feed just slowing in the 10:00 bar (CE +30 L).
- Shallow. Stop 19 pts on the lane.
- Q5: if at all, sell the call small. A bought put bleeds fast on dte 0 [I].
- **Verdict then: small or paper. No flip of the long. No retry.**
- After: both stopped inside 15 minutes.
- Card help: YES. Smaller loss, and the long stays on.

**6 and 7 · SELL 10:33 / 10:38**
- Known then: 10:15 bar CE −239 L (writers ran hard), then 10:20–10:30 CE +45, +65, +40 L and PE writing stopped [M]. Feed fading. THAKAAN mark at 25,460f.
- Deep. Second stopped-out side already.
- **Verdict then: take small.** I would have taken it.
- After: stopped 10:56.
- Card help: NO. It let this one through. Only the small size helped.

**8, 9, 10 · SELL 11:39 / 11:43**
- Day FOR: trend up (your DIN line said TREND ▲ at 11:15). CE writers had run a third time: −51, −79, −140 L at 11:05–11:15 [M].
- Price was sitting at the high 25,480–25,497f for 20 minutes and not coming off. That is NOTHING-stalled at the top, not a turn.
- Fourth sell try. The lane stop 25,497f sat one tick above a high touched three times [M].
- **Verdict then: skip / paper.**
- After: all three stopped. The 11:55 bar ran 60 pts through them.
- Card help: YES. Skip.

**11 and 12 · SELL 12:06 / 12:13** (the one that worked)
- Known then: 11:55 bar had fut OI +0.81 L, CE −245 L, delta +2,157 lots, BADA KHARIDAR [M]. 12:00 bar fut OI +0.43 L [M].
- Q4 attacker fed: YES, the strongest of the day. Fifth sell try. The lane itself said SKIP (TREND and FLOW checks).
- **Verdict then: paper.**
- After: the best signal of the day. +150 / +173, never near its stop, +99 / +121 at 15:00.
- Card help: NO. My warning was wrong here. This is the case I wrote about last night: the warning is right several times, then wrong on the big one.
- What was different, seen only after: the 11:55 bar was a climax (biggest volume bar of the trend, THAKAAN at 25,550f), and the next two bars had no follow-through (delta +38, −33 lots; CE writers back +59 L) [M]. One row. Not a rule.

## The day's lesson

- The pattern: one buy WITH the side that was forcing the call writers, and five sell ideas AGAINST it. The buy paid and was never in danger. Four of the five sells were stopped. The fifth, after the climax bar, was the best trade of the day.
- The points were lost in two places: flipping the paying long at +24 on a shallow sell, and retrying the sell three more times.
- My card would have helped on the hold (2), the flip (4/5) and the fourth try (8–10). It did not help on 6/7, and it would have missed 11/12.
- ONE change: an opposite signal should not FLIP a paying trade while the trade's side is still fed (other side's writers leaving, own side writing behind price, futures OI rising with price). It may open small. The stop on the paying trade stays where it is.
- 12 rows on one day. Inconclusive. Log it forward, do not build on it.

## What I could not see

- Your real fills and size. All "after" numbers are from the first futures bar after the post.
- I did not rerun the cut tool at each post minute. I read the closed 5-min rows from one cut at 14:51. The OI and chain numbers per bar are as they were at that bar's end; only the "volume vs median" column carries later information, and I did not lean on it.
- Spot levels are only on the rows where the message gave them. The plan lane logs futures only, and the basis moved during the day.
- Option premiums at each post were not checked, so Q5 lines are [I].
