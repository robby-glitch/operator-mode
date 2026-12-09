# Battle meter — definitions and the first test (28 Nov 2026, night)

**Status (29 Nov): the registered test was run once on the 16 held-out days and PASSED its bar (§10). §8 is the
agreed frame; §9 the registration; §10 the result and what it does and does not show. §4 and §5 are the earlier
draft.** Nothing here is a live rule: nothing is on screen, no skip, no size change.
Research only: `data/` read-only, no TapeMap module edited, nothing committed, live server not started.
Every number is **[M]** measured or **[I]** inferred. Prices are futures (**fut**).

Read first: `HANDOFF-BRAINSTORM.md`, `FABLE-BATTLE-METER.md` (same folder).

---

## 1. What Mary said in this session (her words)

- On "what counts as a delta flip": *"its a sequence and can follow any pattern … if you understand why edge exist how it
  works from first principle and why and when it fails you will understand."*
- On the meter's job: *"i want to score in some way because … if other side is overwhelming as well they can be targetd …
  in our setup we will get the best trade of the day often and if are in it we should hold and skip any wrong signal …
  whoever is hitting are the getting paid or not if they can targated … you need to at important levels where you expect
  this happen along with our bands signals if they merge with other thing lets pdl pdh pdc lvn hvn."*
- Then: compare the winning signals with the losing ones, how the score looks on each, which pieces are missing, how the
  pieces interact; some days are a slow grinding rotation, some are price discovery; use the VWAP research and its rules.

## 2. The edge as four links (frame put to her; not objected to)

| # | Link | It fails when | Camera with that job |
|---|---|---|---|
| 1 | Someone got trapped: real size came in late, near the extreme | a slow drift: nobody trapped, nothing pays | futures hitters of this push (Dext); OI Flow push size |
| 2 | Their push stopped working: effort, no more price | — any pattern (climax, absorption, flip, CVD turn) is this one fact | the trigger bar is already its proof in price |
| 3 | Nobody rescues them | the day's owners buy the dip / sell the bounce (trend day) | OI Flow day share; seen only AFTER entry |
| 4 | They give up: exits run, writers switch | — | OI Flow answer, 10–20 min after the extreme |

A "delta flip" is therefore not a pattern to define. It is link 2, and the trigger bar carries it: on the 16 seen signals
the trigger bar's own delta already went the fade's way in 13 [M] (`bm_flip_look.py`).

## 3. What was measured tonight (3 seen days: 21 Oct, 28 Oct, 6 Nov; 16 plan signals; description only)

All at the trigger close, minutes strictly before it. Scripts in this folder.

| Number | Best trade (21 Oct 09:48, +383.8) | Other winners (28 Oct 10:27 +178.7; 13:06 +40.3) | Losers | Sorts? |
|---|---|---|---|---|
| Pushers' day lots underwater (`bm_underwater_look.py`) | 54 % | 13 %, 8 % | 4–97 % | no |
| Trapped pushers vs trapped faders, lots (`bm_trapped_look.py`) | 51 % | 14 %, 9 % | 4–99 % | no |
| Share of the pushers' day made in this push (`bm_fresh_look.py`) | 100 % | 27 %, 37 % | 3–100 % | no |
| Pushers' OI Flow day share (from `bm_out_*.txt`) | 65 | 73, 65 | 37–77 | no (70-30 marks 7 losers and the +178.7 low) |

`bm_paid_score.py` (sign-only, no tuned number) [M]:

| Piece | True on | Each alone |
|---|---|---|
| FUEL | 21 Oct 09:48; 28 Oct 09:57 | +383.8; −30.0 (best run 133) |
| LEVEL (PDH / PDL / PDC only) | 28 Oct 09:45 (PDL); 13:06, 13:18 (PDH) | −69.6; +40.3; −28.0 |
| Neither | 11 signals | −284.1 together, including 28 Oct 10:27 (+178.7) |
| OWNED by the pushers (lots) | 13 of 16 | every loser but two, and two of the three winners |

Findings [I]:
1. In futures both sides hit about half the volume at every price, so "who was paid on the day" is the distance from
   VWAP again. Only the latest hitters (this push) add information.
2. Every one-sided measure marks the day's turn as one-sided. Most one-sided = most fuel ("when every one is bearish it
   cant go down"). One-sidedness cannot lower an entry score; the after-entry read resolves it.
3. 6 Nov: price +400 with no net aggressive buying (net delta −5,600 to −6,300 lots; about flat without the two opening
   prints) [M]. The trapped side was the sellers; the four SELL fades stood with the trapped side and lost.
4. Sample is 16 signals from 3 hand-picked days. None of this is a result.

## 4. Definitions (proposed, not yet agreed)

Known at the trigger close = minutes strictly before trigger time + 3. Pushers = the side that drove price to the band.

| Reading | Definition | Tuned number? |
|---|---|---|
| Push | from the minute after price last closed on the fader's side of VWAP (else the open) to the trigger close | none (structure) |
| FUEL | the pushers' aggressive lots in the push (Dext), each marked at the trigger close price: lots × points, summed. Below zero = the latest hitters are losing = a target | none (sign) |
| LEVEL | between the extreme and the trigger close, price touched a level known before it: PDH, PDL, PDC (bars to 15:15, fut); previous-day LVN / HVN and today's first-15-minute high / low to be added | none (touch) |
| SCORE | a **count** of pieces present, shown with the pieces named. Never a %. Which pieces: open until §7 is read | — |
| ONE-SIDED | pushers' OI Flow day share ≥ 70 (her own 70-30). Proposed as a state word beside the score ("one-sided: trend or the day's turn"), not part of it | hers |
| DAY TYPE | slow rotation vs price discovery, from structure and the VWAP research rules, known at the trigger only: to be defined from §7 | open |
| ANSWER (after entry) | writers' OI Flow net since the trigger close ÷ the push's amount, at +5 / +10 / +15 / +20; and "the pushers came back with size". A hold read, display only | none |
| Size beside every share | the window's amount ÷ the day's biggest 15 minutes so far (Fable §6.1) | none |

Not in the meter: tape aggressor (wrong), concentration, walls advancing / retreating, VPIN buy share (Fable §2.3).
No vote, no average across cameras: a relay, one job per link (§2).

## 5. The first test (proposed, not yet agreed)

- **Question:** do plan signals with the score's pieces carry the points, and do signals with none lose?
- **Data:** the 16 HELD-OUT recorded days listed in `HOLDOUT-DAYS.txt` (every second unseen day with Dext delta; never
  read before the test). Expiry days flagged and reported apart; nothing from them counts.
- **Unit:** each plan signal alone (points), and its best run, by score and by piece. Counts and sums only; no hit rate,
  no expectancy.
- **Frozen before the run:** the score script and every definition in §4.
- **The bar (hers to state before any number is read). Proposed:** PASS only if (a) score-0 signals sum below zero,
  (b) the scored signals sum above zero, and (c) at least 4 of the 5 biggest winners are not in score 0. A group under 15
  signals = inconclusive. FAIL = no entry score; the meter becomes the after-entry read only.
- **Not before the test:** no size change, no skip, no display.
- **Second test, parked:** Fable's two-year OI Flow question (push size against the pushers' best 15 minutes; 499
  sessions, halves) — needs only the rebuilt minute OI.

## 6. Could not check

- Option hitters (who paid for premium and is losing): no saved history for option order flow.
- Whether any of §3 holds outside the 16 seen signals: see §7.

## 7. Winners against losers (her ask) — done, a description of 12 non-expiry days

Study set: the 3 seen days + every second unseen day (16). Full tables: `WINNERS-VS-LOSERS.md`, `wl_rows.txt`,
`wl_tables.txt` (built by `wl_build.py`). The other 16 days (`HOLDOUT-DAYS.txt`) stay unread for §5.

80 plan signals. Not expiry: 61 signals on 12 days, 19 up, 42 down, +459.3 [M]. Expiry (6 days, apart): 19 signals,
−380.0 [M]. **Three trades are the whole result** (21 Oct +383.8, 19 Nov +332.1, 11 Nov +220.3 = +936.2; the other 58
sum to −476.9) [M], so each group is also shown without its best 3.

| Piece (not expiry) | Present | Absent |
|---|---|---|
| FIRST PUSH: the other 2σ zone not visited yet today | 21 signals, +977.5 (+41.3 without best 3) | 40 signals, −518.2 |
| NO BAND WALK: fewer than 3 closes in a row beyond 2σ before the extreme (research K7) | 27, +907.4 | 34, 8 up / 26 down, −448.1 |
| First push AND no walk | 13, 8 up / 5 down, +1,080.2 (+179.3 without best 3) | first push with a walk: 8, −102.7 |
| FUEL (sign) | 15, +693.5 (−242.7 without best 3); on a first push 8, +875.8; later 7, −182.3 | paid, top third: 15, 3 up / 12 down, −408.2 |
| Day type at the trigger | ROTATION 43, +515.5 | DISCOVERY 15, −179.7; FUEL present on 0 of 13 there |
| Mixed OI: pushers' OI Flow day share 29–54 | 15, 1 up / 14 down, −356.9 | — |
| Previous-day LVN in the bounce [I: profile from 1-min bars] | 15, 3 up / 12 down, −313.4 | — |
| Plan B TAKEN | 29, +973.6 | 32, −514.3 |

Near-automatic (cannot sort): bands widening 55 of 57, pushers the net aggressors 40 of 45, trigger-bar delta the fade's
way 42 of 51, pushers' writers still writing 42 of 43 [M]. Dead on this sample: depth (shallow +384.2 vs deep +75.1, the
opposite of two years), room, a named level alone (+276.7; −580.2 without best 3), ONE-SIDED alone, push size, "skip if
VWAP never crossed" (removes the two best trades) [M]. Expiry ran the other way (first-push fades 13, −467.1) [M].

Reading [I]: the best trade of the day is the **rejection of the day's first push** — quick, no acceptance beyond 2σ, the
latest hitters underwater at the trigger. A band walk is acceptance (the pushers are paid: no target). Mixed OI is not
"rotation, fades work": when no side is committed nobody is trapped.

**Corrections to §3:** 28 Oct's three LEVEL readings compared the November contract with October-contract levels: not
valid. `bm_paid_score.py` had no VWAP from 30 Oct on (its push ran from the open) and took 4 Nov as 6 Nov's previous
session; 6 Nov's reading is unchanged. Use `wl_build.py`, not `bm_paid_score.py`, for the test.

Missing [I]: the climax bar / big print at the extreme (30 Sep 3,008-lot sell bar at the high; 28 Oct −1,160 bar), whether
the OI answer is growing or fading into the extreme, the second attempt, the after-entry answer, and the exit on rotation
days (5 of 42 losers first ran 2R or more). Could not check: OI Flow after 9 Nov (14 signals), FUEL on 16 signals,
previous-day levels on 14 signals, footprint LVN, big prints, option hitters.

## 8. Conclusion and design (29 Nov, proposed)

### 8.1 How the pieces fit the first principle

The edge is paid by the forced exits of traders trapped at the extreme. Each piece is one link of that, not a vote.

| Link | Piece that shows it at the trigger close | When it is missing |
|---|---|---|
| Someone is trapped, in size | FIRST PUSH (the day's whole inventory on that side is fresh and near the extreme) and FUEL (the push's hitters already losing) | mixed OI (nobody committed), a late drift |
| Their push failed | NO BAND WALK: price was rejected beyond 2σ, not accepted | a walk = acceptance = the pushers are paid |
| Nobody rescues them | cannot be seen at the trigger; DISCOVERY and a walk say owners exist | resolved after entry by the ANSWER row and the stop |
| There is somewhere to go | the other zone not visited yet: the day's leg is unspent | both zones visited: the leg is spent |

### 8.2 Three trades inside one setup [I, from §7]

| Name | What it is at the trigger close | 12 studied days [M] | How to execute |
|---|---|---|---|
| THE TURN | first push, no band walk (FUEL makes it stronger) | 13 signals, 8 up / 5 down, +1,080.2 (+179.3 without best 3) | take it; her stop at the extreme; re-arm if stopped while the other zone is still unvisited; HOLD for the leg, skip opposite signals while it is winning (hold rule passed on 33 days) |
| THE ROTATION | other zone already visited, no walk | 14 signals, 3 up / 11 down, −172.8 held to 15:00 | small or pass; if taken it is a VWAP trade, not a hold. Whether a quick exit makes it pay is NOT tested |
| NO TARGET | band walk and / or DISCOVERY: the pushers are paid | walk 34 signals, −448.1; DISCOVERY 15, −179.7 | no fade. This is where RIDE (pullback with the trend) belongs; a fade returns only after a fresh rejection |

### 8.3 The score

A **count 0–3** of FIRST PUSH + NO WALK + FUEL, shown with the pieces named, and the trade's name from 8.2.
Beside it, as words, never counted: day type so far (ROTATION / DISCOVERY), OI state (ONE-SIDED 70-30 = "trend or the
day's turn"; MIXED = "nobody committed"), the level touched (tagged fut or spot), expiry day flag ("no rule applies").
FUEL "could not check" is said as that, never as a zero.

### 8.4 The strip (light mode, one per signal, display only)

```
SELL 09:48  NIFTY fut      SCORE 3 of 3   THE TURN
FIRST PUSH   yes   lower zone not visited today
REJECTED     yes   1 close beyond 2σ (no walk)
FUEL         yes   push hitters losing 6 pts/lot · 3,300 lots
DAY          rotation so far · OI bulls 65-35 · level: first-15 high (fut)
AFTER ENTRY  writers' answer  +5 49% · +10 90% · +15 133%   pushers back with size: no  →  HOLD
```

After entry the last row is the hold read: the trapped giving up (answer growing, pushers not back) = hold and skip
opposite signals; the pushers back with size = rescued, the stop decides.

### 8.5 The first test (replaces §5's question)

- Run `wl_build.py`, frozen as it is, once on the 16 days in `HOLDOUT-DAYS.txt`, expiry days apart.
- Question: do THE TURN signals carry the points and do NO TARGET signals lose, also without the best 3?
- Proposed bar, hers to confirm before any number is read: PASS only if (a) THE TURN sums above zero with and without its
  best signal, (b) NO TARGET sums below zero, (c) the day's biggest winner is a TURN on more held-out days than not.
  A group under 15 signals = inconclusive, and then the strip goes to a forward log, display only, for 30 sessions.
- Before the test: no skip, no size change, nothing on screen.
- Owed after it: the climax bar / big print piece, a proper level build (spot vs fut, contract roll, footprint LVN), the
  rotation exit, and Fable's two-year OI Flow question.

## 9. The test: registered before the run (29 Nov)

Mary's word on §8.5 and its bar, 29 Nov: **"Yes, run it"**. Written before any held-out signal or outcome was read.

Frozen: `wl_build.py` as built for §7 (not edited), run by `wl_test.py` on the 16 days of `HOLDOUT-DAYS.txt`.
Each plan signal alone. Expiry days apart, used for nothing. Signals with no outcome are counted and left out.

| Name | Exact rule on `wl_build.py`'s fields |
|---|---|
| THE TURN | the other 2σ zone not visited yet today AND fewer than 3 closes in a row beyond 2σ before the extreme (any day type) |
| NO TARGET | not a TURN, and (3+ closes in a row beyond 2σ, or day type DISCOVERY) |
| THE ROTATION | everything else |

The bar: PASS only if all three hold on the non-expiry held-out signals —
(a) THE TURN sums above zero, and still above zero without its best signal;
(b) NO TARGET sums below zero;
(c) on the days that had at least one winning signal, the day's biggest winner is a TURN on more days than not.
THE TURN or NO TARGET under 15 signals = INCONCLUSIVE whatever the sums. Otherwise FAIL.

## 10. The result (29 Nov, run once; `wl_test.py` → `wl_test_out.txt`)

16 held-out days: 61 plan signals, 5 with no outcome (left out). 12 Oct and 16 Oct gave no signal with an outcome.
One expiry day (6 Oct: 3 signals, −17.2), apart. **Not expiry: 13 days, 53 signals, 14 up / 39 down, −14.4** [M].

| Name | Signals | Up / down | Sum | Without best 1 | Without best 3 |
|---|---|---|---|---|---|
| THE TURN | 25 | 8 / 17 | **+426.5** | +211.4 | −157.5 |
| THE ROTATION | 8 (too few) | 5 / 3 | +279.0 | +79.2 | −100.1 |
| NO TARGET | 20 | 1 / 19 | **−719.9** | −791.4 | −755.3 |

All [M].

| Bar | Reading | |
|---|---|---|
| (a) THE TURN above zero, with and without its best signal | +426.5; +211.4 | met |
| (b) NO TARGET below zero | −719.9 | met |
| (c) the day's biggest winner is a TURN on more days than not | 5 days against 4 | met, by one day |
| 15 signals in each group | 25 and 20 | met |

**Verdict by the registered bar: PASS.**

What it does and does not show:
- The strong half is NO TARGET: 19 of 20 lost [M]. A band walk or a price-discovery day at the trigger marked the fades
  that had nobody to target, on days never read before.
- THE TURN carries the points but stays a fat-tail trade: 17 of 25 lost, and without its best 3 it is −157.5 [M]. It is a
  place to be for the day's leg, with her small stop, not a trade that wins often.
- THE TURN repeats on one-way days, because the other zone is never visited: 8 Oct had six in a row, all lost, −200.1;
  29 Oct three, 18 Nov five [M]. "Re-arm while the other zone is unvisited" needs an end. Not registered, not tested.
- FUEL did not add anything inside THE TURN: FUEL 9 signals +129.2, paid 10 signals +65.8, could not check 6 signals
  +231.5 [M]. It was not part of the bar. Proposed [I]: show it beside the score, do not count it; the score is the
  name plus its two pieces (FIRST PUSH, NO WALK).
- THE ROTATION was positive here (+279.0 on 8 signals) and negative on the study days (−172.8 on 14): too few both
  times, nothing to conclude. It holds 27 Nov's SELL 10:18 (+199.8), the with-trend signal the plan missed.
- (c) passed by one day. 13 days is small. This is one pass on recorded days, not two years.

Owed next (her word needed for each): the strip as a display-only forward log; an end to the TURN re-arm on one-way
days; the after-entry ANSWER row as the hold read; the climax bar / big print; a proper level build; Fable's two-year OI
Flow question. The held-out days are now read: a further test needs new days (forward) or the two-year OI record.

## 11. The day walked as a trader (29 Nov, her ask) — written before the walk

Her words: "we do not need to trade every single signal … if one of our signal is already paid … we will not take any
other trade … if we are in a winning trade … we do not need to take the opposite side … look at the day itself … decide
whether to take it or leave it."

The walk, signal by signal in time order, using only what is known at that trigger close (`wl_trade.py`):

| Situation at the signal | Decision | First-principle reason |
|---|---|---|
| A trade is in hand, same side | LEAVE: already in | one position on the leg |
| A trade is in hand and winning, opposite signal | LEAVE: holding the leg | the walk against this signal is my own trade being paid |
| A trade is in hand and losing, opposite signal that is NO TARGET | LEAVE | nobody to target on that side either |
| A trade is in hand and losing, opposite signal that is a TURN or ROTATION | FLIP: close mine at this price, take it | my side is the trapped one now |
| No trade in hand, signal is NO TARGET (band walk or discovery) | LEAVE: nobody to target | the pushers are being paid |
| No trade in hand, three stops already today | LEAVE: stand-down | three rescues = the owners are there (the plan's existing number, hers to rule) |
| No trade in hand, otherwise (TURN or ROTATION) | TAKE | stop at the extreme, held to 15:00 as in the plan's "alone" outcome |

"In hand" = taken and not stopped yet. "Winning" = marked at the new signal's trigger price. A taken trade's result is
its alone outcome unless it was flipped out. All 35 recorded days with Dext; every one has been read before, so this is
a description of how the frame trades, not a test. Expiry days apart. Compared with: every signal alone, and plan B's
TAKEN signals.

## 12. The walk's result (29 Nov; `wl_trade.py` → `wl_trade_out.txt`, every signal with its decision)

Run once with §11 as written; nothing was adjusted after seeing it. A description: every day here had been read before.

| Not expiry, 27 days, 119 signals [M] | Sum | Trades | Without best 3 |
|---|---|---|---|
| Every signal alone | +444.9 | 119 | — |
| Plan B's TAKEN signals | +918.1 | — | — |
| **The walk** | **+1,105.8** | 45 (15 up / 30 down) | +174.8 |

Days: 13 up, 10 down, 4 with no trade; worst day −181.9 (18 Nov) [M]. Study half: walk +892.9, plan B +973.6. Held-out
half: walk +212.9, plan B −55.5, alone −14.4 [M]. Expiry, apart: 7 days, walk −283.3 [M].

| What the walk LEFT (not expiry) | Signals | Up / down | What they did alone |
|---|---|---|---|
| Nobody to target, no trade in hand | 36 | 5 / 31 | −679.5 (left three real winners: 11 Nov +220.3, 28 Oct +178.7, 7 Oct +94.6) |
| Holding the leg, the opposite signal was NO TARGET (price walking the band my way) | 19 | 4 / 15 | −541.4 |
| Holding the leg, the opposite signal was a clean rejection (TURN or ROTATION) | 10 (too few) | 6 / 4 | **+455.6** (1 Oct SELL 10:15 +173.0 and 10:42 +185.6; 30 Sep SELL 13:06 +176.7) |
| Stand-down after three stops | 4 | 1 / 3 | −53.0 |

| What the walk TOOK | Trades | Up / down | Sum |
|---|---|---|---|
| THE TURN | 27 | 9 / 18 | +1,087.3 |
| THE ROTATION | 14 | 5 / 9 | −4.3 |
| Flips out of a losing trade | 4 | 1 / 3 | +22.8 |

All [M].

Reading [I]:
- Her rule holds as she said it: in a trade, while price walks the band her way, the opposite signals are NO TARGET and
  leaving them was right (19 signals, −541.4).
- The one place the hold cost: a winning trade in hand and the other band gives a **clean rejection** (no walk). Then
  the leg has gone band to band and her own side has become the late side. The walk held through 10 of these (+455.6
  left; on 1 Oct the BUY in hand ended −38.4 while the two SELLs made +173.0 and +185.6). Ten signals: a lead, not a
  finding. Open for her word: does a clean rejection at the other band end the hold (book there)?
- With no trade in hand, NO TARGET kept her out of the one-way days (20 Nov, 25 Nov: no trade against −151 and −132
  alone) at the price of three real winners.
- THE ROTATION as a trade is flat (14 trades, −4.3). The points are THE TURN.
- Still a fat-tail record: 30 of 45 trades lost; without its best 3 the walk is +174.8.

## 13. The three real winners the walk left: charts (29 Nov, her ask)

`wl_chart.py` → `chart_2026-11-11.png`, `chart_2026-10-28.png`, `chart_2026-10-07.png` (3-min fut candles, her bands, every
signal with its label, the closes the label counted as a band walk circled).

All three were left for one reason: the label counted 3+ closes in a row beyond 2σ and called it a band walk [M]. On the
chart that count was not a walk at the extreme in any of them:

| Signal | What the label counted [M] | What the chart shows [I] |
|---|---|---|
| 28 Oct BUY 10:27 (+178.7) | 3 closes beyond −2σ at 09:21–09:33 | they are the opening bars, an hour earlier, bands a few points wide; price went to the upper band and back in between. At this low only 2 closes were beyond the band |
| 7 Oct SELL 12:12 (+94.6) | 4 closes beyond +2σ at 11:00–11:12 | a real walk, but an hour old: price fell back to +1σ, came up for a second attempt at 12:03, made a marginal new high and was rejected at once |
| 11 Nov SELL 09:51 (+220.3) | 3 closes beyond +2σ at 09:36–09:42 | the push itself, three small bars straight into the first-15 high; the next bar poked above it and closed back inside. First push of the day |

Defect [M]: `wl_build.py` looks for the longest run in the 20 bars before the extreme bar (an hour back), so a walk from
an earlier leg or from the opening bars is charged to this extreme. Two of the three are that defect. 11 Nov is not: its
three closes do sit right before the extreme, in the day's first half hour. Not fixed, not re-run: how a walk should be
read is hers to say first. Not checked: how many of the other 33 "nobody to target" signals carry the same old-walk count.

## 14. The blind story read: pilot on three days (29 Nov, her direction)

Her words after the charts of §13: "i would have not skipped any of them … this is why I don't rely on the back test of
AIs, because you just can't get the nuances … I'm looking for an AI who can read the market and tell me at the signal, how
exactly the signal looks." Her read of 7 Oct SELL 12:12: two sells failed, price never left the sell zone, it swept the
liquidity above those two highs and triggered again; she takes it to the other band. "3 stops is just a general rule."

Method: `wl_blind_charts.py` draws one chart per signal cut at its trigger close (no later bar, no outcome). A fresh
reader with her method in her words, and no access to any other file, read each day in order and decided TAKE / LEAVE /
BOOK before opening the next chart. Its stories: `blind/STORY-READ-pilot.md`. Outcomes were joined afterwards.

| Day | The reader [M] | Rule walk (§12) | Plan B taken | Every signal alone |
|---|---|---|---|---|
| 1 Oct | BUY 09:30 booked +12.8 at the 10:15 SELL; SELL 10:15 taken, held through 10:42, booked about +202 at 13:03; BUY 13:03 left (alone −79.9) = **about +214** | −38.4 | +135 | +240 |
| 7 Oct | left the first five (alone −197.9 together); SELL 10:36 −49.0; SELL 11:12 −18.2; SELL 12:12 taken, booked about +100 at 13:18; BUY 13:18 +5.4 = **about +38** | −29 | −207 | −165 |
| 25 Nov | SELL 09:39 −51.0; left 10:03 and 11:15; SELL 11:27 −35.0 = **−86.0** | 0 (no trade) | −103 | −132 |

Reading [I]: without being told, the reader reached her read of 7 Oct ("stopped high swept, fresh trigger"; "third
marginal high, fastest rejection yet") and booked band to band on 1 Oct. On the one-way day it still took two fades and
lost both. Three days and 17 signals: this shows the reading is possible, not that it pays.

Chart defects the reader reported, to fix before any wider run: 7 Oct has no Dext delta before 13:09; overlapping state
labels hide some earlier signals; one 7 Oct BUY (10:18) is drawn above +3σ; on 25 Nov VWAP and the bands jump on one
8,700-lot bar at 11:24 (real print or artefact: not checked); candle times are bar-open times plotted one slot late.

## 15. The reading loop (29 Nov, her direction; proposed build, not built)

Her words: "look at this as a trader and from first priciple what came up and see if we can give any more data to them or
a way to look the day and ask how confident he is on his reads … when we train or see few days the reads gonna better …
we can [see] where it has gon wrong in its think if it missess anything and teach him."

| Step | What | Guard |
|---|---|---|
| 1. Packet per signal, all as of the trigger close | day chart (3-min, bands, first-15, PDH / PDL / PDC tagged fut) + a zoom of the last 45 min on 1-min bars with delta and volume + a facts strip: gap, futures OI change with price (day and this push), OI Flow share where on record, CVD, expiry flag | nothing after the trigger; a missing camera says why |
| 2. The read | story, TAKE / LEAVE / BOOK, conviction HIGH / MEDIUM / LOW with the pieces seen and the pieces missing, what would change its mind | decided before the next chart; never a % |
| 3. The review | outcome and the after-chart shown; for each signal: right for the right reason? what was visible then and missed? | no hindsight lesson: only what was on the chart at the trigger |
| 4. The lesson | one general sentence in her words, added to `blind/LESSONS.md` only on her word | a lesson must come from her method or first principles, never from one day's result |
| 5. The next days | a fresh reader with the lessons reads days no lesson came from | counts and sums by conviction level; under 15 = too few |

First lesson candidate from the pilot [I], hers to accept: 7 Oct SELL 10:36 (−49.0) faded the first leg out of a
45-minute tight box around VWAP. In a box nobody is trapped yet; the first leg out is fresh initiative and the trapped
side is whoever faded the box. Her own words already say it: a zone "expanding and moving upwards" is not the trigger.

Name proposed for the trigger from first principles: **the TRAP CLOSE** — the bar on which the last push has failed and
the latest traders in are underwater for the first time. PUSH (fuel made) → EXTREME (last effort) → TRAP CLOSE (the
trigger) → RELEASE (their exits run). Hers to rename.

## 16. Round 1 of the reading loop (29 Nov): fuller packet, conviction, no lessons yet

`wl_packet.py` → `blind2/<day>/`; a fresh blind reader on 8 Oct, 28 Oct, 11 Nov, 20 Nov (22 signals); its stories in
`blind2/STORY-READ-round1.md`. Outcomes joined afterwards. All [M] unless said.

| Day | The reader | Every signal alone | Rule walk (§12) | Plan B taken |
|---|---|---|---|---|
| 8 Oct (six BUYs, all stopped) | left all six = 0 | −200.1 | −112 | −112 |
| 28 Oct | SELL 09:57 booked +98 at the lower band; BUY 10:27 booked +102 at the upper band; SELL 12:15 stopped −41.7 = **+158.3** | +50 | −42 | −101 |
| 11 Nov | left SELL 09:51 (+220.3, the day's best); BUYs 12:51 −52.4, 13:18 −28.0, 14:03 −49.7 = **−130.1** | +38 | −80 | +220 |
| 20 Nov (one-way up) | SELL 10:06 −60.7; SELL 11:00 −40.2; left two = **−100.9** | −151 | 0 | −101 |
| Four days | **−72.7** on 8 takes | −263 | −234 | −94 |

Conviction (too few to conclude): the four HIGH leaves were all losers alone; the one HIGH take (28 Oct SELL 12:15) was
stopped; the LOW leave was the day's best trade (11 Nov SELL 09:51).

Where the thinking went wrong, from the reader's own words [I]:
1. **11 Nov SELL 09:51, left.** It wrote "a double top under the first-15 high with a 35-pt stop is a fair fade and I may
   be wrong to pass", and counted "only 2.19σ" against it. Her standing rule (17 Nov) is that a shallow zone is size, never
   a skip. That rule was missing from the reader's brief: my omission, not a new lesson.
2. **28 Oct SELL 12:15, HIGH, stopped; it also booked the long that went on to +178.7.** Fifty minutes in a tight shelf on
   the first-15 high, then the first leg out, and it faded that leg. Same error as 7 Oct SELL 10:36 in the pilot. Lesson
   candidate: in a tight box nobody is trapped; the first leg out is fresh initiative, not a fade.
3. **Not a lesson: "the trigger is far from the extreme and VWAP is close".** The reader named this on 20 Nov SELL 10:06
   and 11 Nov BUY 12:51 and took both (both stopped). But the same picture is on the best trades of the study days
   (21 Oct 09:48: 47 pts off the extreme, 0.28σ from VWAP, +383.8). A rule here would cut the fat winners, as the blind
   judges did on 28 Nov. Left to the stop.

Defects the reader reported: file names show the side and time of LATER signals (a blind leak: six BUY files gave away
8 Oct's direction, so that day's clean sweep is not fully blind); the earlier-signals line runs off the edge; the
pushers' profit / loss averages the whole push, not the late entrants. It asked for: the stop distance in points, big
prints listed, the last 15 minutes' aggressors' average price, and whether price left the zone since the last stop.

## 17. Round 2 of the reading loop (29 Nov): two lessons, leak fixed, five new days

Packets `blind3/<day>/NN.png` (no side or time in file names, opened one at a time), lessons in `blind3/LESSONS.md`,
stories in `blind3/STORY-READ-round2.md`. 21 Oct, 6 Nov, 18 Nov, 19 Nov, 27 Nov: 24 signals. All [M] unless said; points
are per lot, size ignored.

| Day | The reader, as it traded | Every signal alone | Rule walk (§12) | Plan B taken |
|---|---|---|---|---|
| 21 Oct | SELL 09:48 taken, **booked +112 at the lower band** (held: +383.8); then four BUYs, all stopped = −64 | +145 | +384 | +384 |
| 6 Nov | two SELLs stopped, two left = −107 | −182 | −32 | −107 |
| 18 Nov | SELL 09:30 closed −33 (held: +50.2); BUYs −46.0, −73.9; BUY 13:21 +34.7 = −118 | −64 | −182 | −99 |
| 19 Nov | BUY 09:36 taken, **booked +125 at the upper band** (held: +332.1); SELL 10:24 −44.9 = +80 | +313 | +332 | +332 |
| 27 Nov | two early BUYs −25.0 and −1; **left SELL 10:18 (+199.8)**; BUY 11:06 −33.2 = −59 | +34 | +200 | −90 |
| Five days | **−268** on 17 takes | +245 | +702 | +420 |

Worse than round 1 and worse than taking every signal. Two causes, both in how it was briefed [I]:

1. **It gave the two big legs back.** It read both entries right (21 Oct SELL, 19 Nov BUY) and booked each at the other
   band on an opposite signal it rated LOW itself, then took that opposite signal. The brief said a trade that reaches the
   other band "may be booked". Her words say otherwise: in a winning trade, with price walking the band and the bands
   expanding, she stays in. Held, those two trades are +715.9 against the +237 it booked.
2. **Lesson 1 was worded too wide (my wording).** "Not picture-perfect → take small" turned doubt into trades: 17 takes
   of 24 against 8 of 22 in round 1. Its ten LOW-conviction takes all ended at or below zero as traded. Her rule is about
   zone DEPTH only: a shallow zone is size, not a skip. It is not "when in doubt, take small".

It also left 27 Nov SELL 10:18 (+199.8), reading it as chop at the bottom of a box.

What two rounds show: the reader can read an entry (it took three of the four biggest legs it was shown at entry and
left most of the no-target fades), but the result is decided by holding the one or two legs a day, and a few days per
round cannot tell a better reader from luck. Entry read and hold read have to be scored apart.

Packet defects reported: "room" printed positive for buys below VWAP (unclear sign); the pushers' net lots can be
negative with "in profit" (means the pushers were not the net aggressors: wording); the gap line hides the gap against
PDC; no best-so-far for earlier signals; a later day's packet shows the earlier day's close (days should not be read in
date order).

Proposed, for her word: (a) rewrite lesson 1 to her exact rule (depth only) and say LOW conviction means leave;
(b) lesson 3, in her words: a winning trade is held while price walks the band its way; it is booked only on an opposite
signal the reader would itself take with conviction, or when her side stops (delta no longer following price);
(c) score every round twice: the entry read and the hold read.

## 18. Why the reader decides badly, and index sync (29 Nov, her ask)

Her words: "look at the reads and look at the chart … continuous chart day by day as signal forming not just one day …
see where and why they making bad decision as a ai … what about the sync of all three index because i use them
extensively … the move in which they all are sync we can hold that."

### 18.1 The reader's own words at its three costliest decisions (round 2) [M quotes]

| Decision | What it did | What it wrote in its own doubt line |
|---|---|---|
| 21 Oct 10:30, short in hand +112 | booked the short, bought small (short held: +383.8) | "The day's first move up was the trap, so this down leg may be the real one; the pushers are being paid." |
| 19 Nov 10:24, long in hand +125 | booked the long, sold small (long held: +332.1) | "If the morning low was the trap, this up leg is the day's direction and the shelf is a pause, not a top." |
| 27 Nov 10:18 SELL (+199.8) | left it | "The failed poke at the first-15 high on a gap-down day is a fair reason to be short, just not from the bottom of the box." |

Round 1 had the same shape (11 Nov SELL 09:51, +220.3, left: "a fair fade and I may be wrong to pass").

### 18.2 Why, as a trader [I]

1. **It has the read and does not trade it.** Each time the right story is in the doubt line and the action follows the
   nearest sentence of the brief ("leg paid at the other band", "chop near VWAP: avoid"). Sentences in a brief act as
   rules and override the story.
2. **No day thesis is carried.** Every signal is judged fresh as "take or leave this fade". A trader first holds a
   thesis for the day (whose leg it is, who is trapped, am I in it) and judges the signal against that.
3. **It is asked a question at every signal, so it acts at every signal.** 18 Nov: three trades in 24 minutes of the
   open. Holding is "doing nothing", and nothing in the format rewards it.
4. **It sees one day.** No gap in context, no yesterday, no multi-day trend, so it cannot see whose inventory from
   earlier days is underwater. On both gap-down days (18 Nov, 27 Nov) it bought early and missed or cut the sell.
5. **It sees one index.** Nothing told it whether SENSEX and BANKNIFTY were turning with NIFTY or not.
6. **It saw only the signal minutes**, not what happened between them, except as candles on the chart.

### 18.3 Index sync at the trigger (`wl_sync.py`; 7 of the days the readers read, 35 NIFTY signals; description) [M]

Did the plan's own trigger fire the same side on SENSEX futures within 9 minutes before the NIFTY trigger close?

| SENSEX turned with NIFTY | Signals | Up / down | Sum alone |
|---|---|---|---|
| Yes | 19 | 6 / 13 | +466.9 |
| No | 16 | 1 / 15 | −220.1 (the one winner: 19 Nov BUY 09:36, +332.1, in the opening bars) |

Six of the seven winners on these days had SENSEX turning with NIFTY; BANKNIFTY agreed on four of the seven. On the best
trade (21 Oct 09:48) all three topped and triggered together. Limits: seven days chosen knowing the outcomes; the
two-year check of sync as a filter did not hold (her-method §12). So this is a camera to give the reader, not a rule.
Not measured yet: sync DURING the trade (are all three still extending), which is what she uses it for.

### 18.4 Proposed next packet and reading frame (for her word)

- A continuous multi-day panel: the last three sessions and today so far, with the gap and yesterday's levels.
- SENSEX and BANKNIFTY panels cut at the same minute, with their own bands; a sync line (who turned, who did not; while
  in a trade: are all three still extending).
- The tool's own reads at that minute where its forward logs hold them (the read, the decode legs, the one-sided meter).
- Thesis first: the reader keeps a running day story and must act on it; an action that contradicts its own doubt line
  is not allowed. In a trade, the default is HOLD, and booking needs a stated reason from her hold rules.
- Lesson 1 narrowed to zone depth; the hold lesson in her words.

## 19. Round 3 (29 Nov): the context image, thesis first, hold by default

Two images per signal in `blind4/<day>/` (`wl_packet.py` → NNa, `wl_context.py` → NNb: three sessions continuous, SENSEX
and BANKNIFTY, the sync line, the tool's own live reads). Lessons as in `blind3/LESSONS.md` "Round 3 wording". Two fresh
blind readers; stories in `blind4/STORY-READ-round3-A.md` and `-B.md`. Points per lot, size ignored. All [M] unless said.

| Set | Day | The reader, as it traded | Every signal alone | Rule walk | Plan B |
|---|---|---|---|---|---|
| A (re-read; the corrections came from these days) | 21 Oct | SELL 09:48 held through four opposite signals, booked +345 at 14:03; one small BUY −52.9 = **+292** | +145 | +384 | +384 |
| A | 19 Nov | **left BUY 09:36 (+332.1)**: thesis "the down drive is real"; SELL 10:24 −44.9 = **−45** | +313 | +332 | +332 |
| A | 27 Nov | three BUYs stopped; held a long that was not winning through SELL 10:18 (+199.8) = **−133** | +34 | +200 | −90 |
| B (new days) | 26 Nov | BUY 09:30 −43.7; BUY 09:51 held through the opposite signal = +141.0 = **+97** | +134 | +97 | +97 |
| B | 30 Sep | left two; BUY 09:57 −37.7; BUY 11:30 booked +86; SELL 13:06 held = +176.7 = **+225** | +17 | −95 | +97 |
| B | 29 Oct | SELL 09:33 −33.5; left three = **−34** | −113 | −85 | −91 |
| B | 26 Oct | BUY 09:30 booked +141 on an opposite signal it rated MEDIUM (held: +215.1); that SELL −74.2 = **+67** | +141 | +215 | +215 |
| | Set A | **+115** | +492 | +916 | +626 |
| | Set B | **+356** | +179 | +132 | +318 |

Entry and hold, set B: it took all three big legs at entry (26 Nov, 30 Sep, 26 Oct) and left 7 of the 12 losers. It
held two of the three legs to the end and booked the third early against lesson 3 (a MEDIUM opposite signal).

All readers so far, as traded against plan B's taken signals: pilot +166 vs −175 (3 days); round 1 −73 vs −94 (4);
round 2 −268 vs +420 (5); round 3 A +115 vs +626 (3, re-read); round 3 B +356 vs +318 (4). No stable gain over plan B.
One or two legs decide each set, and wording moves the reader more than the charts do.

Two findings that limit all of this:
1. **Readers disagree with each other.** Same 19 Nov BUY 09:36: the round-2 reader took it, the round-3 reader left it.
   A single reader's take / leave is not a stable read.
2. **The blind was not clean.** The readers' sessions auto-load this project's memory index, and a few of its lines
   describe days: "Day test 2026-10-08 — trend-down day" (round 1's six clean leaves on 8 Oct), "198K seller (30 Sep
   12:50)" (round 3 B's best call, the 13:06 SELL), a 27 Nov line, and others. The set-B reader reported it. Dates must
   be hidden on the packets before any further read, and 8 Oct and 30 Sep cannot be counted as blind.

Reading [I]: what is consistently good is the STORY — the readers name the sweep, the box, the walk, the trapped side,
and with the tool's wrong-line they hold. What is not reliable is the single take / leave decision. That points to the
AI's job as the narrator at the signal and the companion in the hold, with the decision hers, and conviction shown as
how many independent readers agree (a count).

## 20. Conviction so far, and lesson 5 (29 Nov)

Her point: "if you see enough chart you can rate you conviction in the signal right." Tally over rounds 1–3 (63 reads;
the pilot gave no conviction; 8 Oct and 30 Sep were not cleanly blind) [M]:

| The reader's own word | Reads | What happened |
|---|---|---|
| HIGH and it took the trade | 5 (too few) | 4 paid (+345 booked, +176.7, +141.0, +34.7), 1 stopped (−41.7) |
| LOW and it took the trade | 11 (too few) | none ended above zero |
| LOW and it left or held | 13 (too few) | 9 right; 4 were winners left, three of them the day's leg (19 Nov +332.1, 11 Nov +220.3, 27 Nov +199.8) |

Reading [I]: the HIGH and LOW ends already carry information, so conviction can be rated and, with enough charts,
counted. But LOW mixes two different things: "nothing is here" and "I am torn between two stories". The torn ones are
where the day's turn hides (the turn always looks wrong when it forms). They need their own word, and her eye.

Lesson 5 added to `blind3/LESSONS.md` in her words: once the day's leg is caught, no opposite trade after it.

## 21. Round 4 (29 Nov): nine unread days, dates hidden, three readers per signal

`blind5/` (BRIEF.md, packets day1–day9, READ-set{1,2}-r{1,2,3}.md). 34 signals, 102 reads. Day map: day1 12 Nov, day2
22 Oct, day3 2 Nov, day4 9 Oct, day5 16 Nov, day6 30 Oct, day7 4 Nov, day8 5 Oct, day9 13 Nov. Points per lot, size
ignored; a booked trade is marked at the booking signal's price. All [M] unless said.

| Day | Reader 1 | Reader 2 | Reader 3 | Every signal alone | Rule walk | Plan B |
|---|---|---|---|---|---|---|
| 12 Nov | −32 | −32 | −32 | +94 | +126 | +126 |
| 22 Oct | −75 | −122 | −75 | +72 | +73 | +72 |
| 2 Nov | −11 | −11 | −11 | −11 | +13 | −11 |
| 9 Oct | +185 | +185 | +185 | +145 | +185 | +185 |
| 16 Nov | +77 | +77 | +77 | −21 | −92 | −92 |
| 30 Oct | +138 | +138 | +106 | −37 | +30 | −69 |
| 4 Nov | +96 | +96 | +123 | +96 | +96 | +96 |
| 5 Oct | −113 | −69 | −113 | −48 | +93 | +93 |
| 13 Nov | −58 | −58 | −58 | +49 | +49 | +49 |
| Nine days | **+207** | **+204** | **+202** | +340 | +573 | +449 |

1. **The readers are reproducible.** Same brief, three independent readers: the same call on most signals and nine-day
   sums within five points of each other. Earlier disagreement came from the changing briefs.
2. **On clean blind days the reader is below the plan.** About +205 against +449 for plan B's taken signals and +340 for
   taking every signal.
3. **Entry:** the day's best signal was taken on 6 of the 9 days and left by all three readers on 3: 12 Nov SELL 10:09
   (+126.0), 5 Oct SELL 09:54 (+93.0), 13 Nov SELL 10:57 (+107.3). All three are sells into a morning up-move the readers
   called "pushers paid / band walk / no rejection"; the third was marked TORN by all three.
4. **Hold:** held on 9 Oct (+185) and 16 Nov (+77). On 22 Oct all three gave up a long worth +106.3 at +9 or −21 on an
   opposite signal they rated MEDIUM or TORN, against lesson 3, and then sold three times.
5. **Conviction did not sort on clean days.** HIGH and took: 13 reads, 5 up / 8 down alone (the two signals all three
   rated HIGH: 16 Nov SELL +71.5, 4 Nov BUY −60.0). LOW and left: four signals, two of them the day's best trade.
   The encouraging tally of §20 did not repeat; it came from few reads on rounds that were tuned or not cleanly blind.
6. **The tool's own read misled once:** on 12 Nov at 10:08 Jarvis said TREND up, HOLD; the SELL made +126.0.

Reading [I]: five rounds, about 120 signals. The reader is consistent and its stories name the right things, but each
lesson that fixed one mistake made another ("no target" now costs the first-push sells), and as a decider it has not
beaten the plan on any clean set. Charts of the three left winners: `chart_2026-11-12.png`, `chart_2026-10-05.png`,
`chart_2026-11-13.png`.

## 22. Her read of the three left sells, and her first-15 definition measured (29 Nov)

Her words on 12 Nov SELL 10:09, 5 Oct SELL 09:54, 13 Nov SELL 10:57: "I would have taken all three trades." Full quotes
and lessons 6–9 are in `blind3/LESSONS.md`: the day's initial signals are taken (small stop, then chase); a stopped
signal followed by another on the same side is taken again; "out of the first-15 range" means a 15-MINUTE candle closing
beyond it cleanly, "not even a wick", never 1 / 3 / 5-minute candles; and the read at the top is the move's speed,
absorption, a doji or red candle exactly in her zone.

Checked on the 27 non-expiry recorded days, 114 plan signals with an outcome, each alone (description; every day here
has been seen; three readings of her sentence were tried and all three are shown) [M]:

| Before the trigger close, on the push side | Yes | No |
|---|---|---|
| A WHOLE 15-min candle beyond the first-15 range (no overlap, not even a wick) | 43 signals, 11 up / 32 down, **−716.3** | 71 signals, 22 up / 49 down, **+1,161.2** (+225.0 without best 3) |
| Any 15-min CLOSE beyond the range | 68 signals, −514.1 | 46 signals, +959.0 (+191.5 without best 3) |
| The last 15-min candle closed beyond | 64 signals, −299.1 | 50 signals, +744.0 (−23.5 without best 3) |

All three sells she would take: a 15-min close beyond the range existed, a whole candle beyond it did not. My label had
called all three DISCOVERY from 3-minute price outside the range. Her strict reading keeps them and marks the losing
fades better than my label did.

| The signal's number in the day | Signals | Up / down | Sum | Without best 3 |
|---|---|---|---|---|
| 1st | 25 | 9 / 16 | +986.3 | +50.1 |
| 2nd | 25 | 4 / 21 | −390.4 | −811.7 |
| 3rd | 22 | 9 / 13 | +465.9 | −102.8 |
| 4th and later | 42 | 11 / 31 | −616.9 | −987.0 |

The first signal of the day with no whole-candle break: 23 signals, 9 up / 14 down, +1,066.6 (+130.4 without best 3).
With one: 2 signals, both down. Her "first signal" holds on this record; "maybe second" does not as a group (13 Nov's
second signal was one of the four that paid).

What this changes [I]: "no target" is no longer a 3-minute band walk or 3-minute price outside the range. It is her own
skip, by her own measure: a whole 15-minute candle has cleared the first-15 range on that side. And the day's first
signal is taken. To be re-described with the walk, and then only a forward log can test it.

## 23. The re-walk with her definitions (29 Nov, on her "Yes, re-walk") — written before the run

Same walk as §11, signal by signal in time order, what is known at the trigger close only (`wl_trade2.py`), with her
definitions in place of my labels:

| Situation at the signal | Decision | From |
|---|---|---|
| NO TARGET now means only this: before the trigger close a WHOLE 15-minute candle has cleared the first-15 range on the push side (no overlap, not even a wick) | — | her first-15 definition, lesson 8 |
| A trade is in hand, same side | LEAVE: already in | §11 |
| A trade is in hand and winning, opposite signal | LEAVE: holding the leg | lessons 3 and 5 |
| A trade is in hand and losing, opposite signal that is NO TARGET | LEAVE | §11 |
| A trade is in hand and losing, any other opposite signal | FLIP: close mine at this price, take it | §11 |
| No trade in hand, signal is NO TARGET | LEAVE: her first-15 skip | lesson 8 |
| No trade in hand, anything else, the first signal of the day or the tenth | TAKE; stop at the extreme, held to 15:00 | lessons 6 and 7 |

No band-walk label, no 3-minute "discovery", no three-stop stand-down ("3 stops is just a genral rule nothing concerte
in it"). All 35 recorded days with Dext; every one has been seen, so this is a description. Expiry days apart.
Compared with: every signal alone, plan B's taken signals, and the first walk (§12).

## 24. The re-walk's result (29 Nov; `wl_trade2.py` → `wl_trade2_out.txt`)

Run once with §23 as written. A description: every day here has been seen, and her first-15 definition was fitted to her
words on these same days (§22). All [M].

| Not expiry, 27 days | Sum | Trades | Without best 3 |
|---|---|---|---|
| Every signal alone | +444.9 | 119 | — |
| Plan B's taken signals | +918.1 | — | — |
| First walk (§12, my labels) | +1,105.8 | 45 | +174.8 |
| **Re-walk (her definitions)** | **+1,296.7** | 49 (16 up / 33 down) | **+360.5** |

Days: 14 up, 10 down, 3 with no trade; worst day −152.7 (18 Nov); most trades in one day 5 (7 Oct). Expiry, apart:
7 days, −384.6.

| What the re-walk LEFT | Signals | Up / down | Alone | Biggest left |
|---|---|---|---|---|
| Her first-15 skip (a whole 15-min candle beyond the range) | 21 | 3 / 18 | −559.5 | +34.7 |
| Holding the leg | 41 | 12 / 29 | −233.5 | +185.6 |
| Already in | 3 | 0 / 3 | −118.9 | — |

| What it TOOK | Trades | Up / down | Sum |
|---|---|---|---|
| The first signal of the day | 23 | 7 / 16 | +922.3 |
| Later signals | 18 | 7 / 11 | +257.7 |
| Flips out of a losing trade | 8 | 2 / 6 | +116.7 |

- Her skip left no real winner (biggest +34.7), where my label had left +220.3, +178.7 and +94.6.
- The days my labels lost and hers kept: 11 Nov +220 (was −80), 28 Oct +109 (was −42). One-way days now cost one stop
  before her skip takes over: 20 Nov −61, 25 Nov −51 (were 0).
- Still a fat-tail record: 33 of 49 trades lost.

**The open point is the hold on a rotation day.** Three days lost because a trade went band to band, was held, and came
all the way back while the opposite signal was left: 1 Oct (BUY ended −38.4; the two SELLs it left made +173.0 and
+185.6), 30 Oct (SELL ended −55.3; left BUY +98.8), 7 Oct (BUY ended −56.5; left SELL 12:12 +94.6, the one she said she
would take). Her first-15 definition does not settle it: the opposite signals left while holding sum below zero both
when the range was broken her way (22 signals, −156.8) and when it was not (19 signals, −76.7), with winners in both.
So "hold or book at the other band" is not decided by any rule here; it is the after-entry read (her side stalling, delta
no longer following, the tool's wrong-line) and her eye.

## 25. The forward-log spec (29 Nov, on her "Yes, write spec")

`SPEC-forward-walk-log-2026-11-29.md` (this folder): the §23 walk frozen, one after-close script writing
`data/walk/walk_<day>.jsonl`, one line in `eod_capture.bat`, no live display, a four-part bar after 30 forward sessions.
Draft for her review; three points open for her word (the bar, the eod line, whether flips stay). Nothing is built.
