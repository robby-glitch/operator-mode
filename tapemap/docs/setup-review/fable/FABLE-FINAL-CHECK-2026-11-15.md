# Final check before Monday: the six areas, with every data point (Sun 15 Nov 2026)

Her ask: "we are working on 5-6 aspect … 1. entry after entry 2. holding reading the market movement 3 target or exit
5.6 if data is lining up add to the position and 7 adding anything to skip rule . and if we are any loosing trade so
understand it early and cut our losses early anything that using these backtesting we doing with different data points."

Everything is NIFTY futures points, fills at the level (cuts, adds and trail exits at that bar's close), no slippage, one
position at a time, her hold + trail 150, GAP off. **[M]** = measured by a saved script, **[I]** = my reading. Counts and
points only. Periods: **P1** to 31 Aug 2025 (design) · **P2** 1 Sep 2025 – 12 Aug 2026 · **P3** 13 Aug – 13 Nov 2026.
Tables read P1 / P2 / P3. The line every test is measured against: **DEEP = 937 trades, +3,582 / +2,114 / +833 = +6,530,
drawdown 1,034** [M, reproduced again today].

New today: `final_check.py` → `out/final_check.txt`. 13 new reads, every one written in the script header before its
outcome was read. Folded in: my futures-OI × profile, LVN and LVN order-flow reports, the VWAP research note, NOTEPAD
A320–A367. No file outside `docs/setup-review/fable/` was touched. Advisory only.

---

## The short answer (one line per area)

| # | Area | Answer |
|---|---|---|
| 1 | Entry | Take the DEEP zone signal at the trigger close. Every "wait for proof" entry lost. Nothing new to add. |
| 2 | Holding | Her hold + trail is right as it is. The 15 / 30-minute read tells her what she is in; changing the hold on it lost (2 new tests, both fail). |
| 3 | Target / exit | No target. Same trail for grade A and B. Looser for A and tighter for B both fail (2 new tests). |
| 4 | Adding | **One new candidate passed:** add one unit after +1R only if that 3-min close is inside 1σ and the trade is GRADE A. Paper only. The plain +1R add is weaker than I said yesterday. |
| 5 | Skip rules | Nothing to add. DEEP stays the only skip. I ran no new skip test: about 250 reads have been tried and a new pass now would be luck. |
| 6 | Cut losers early | **No.** Eight more cuts tested today, all cost points. She can see a loser forming by 15 minutes; she cannot get paid for leaving. Her stop is the cut; her size (B = 3 lots) is the only early cut that works. |

**Strict truth about "proven":** by her full bar (P1, P2 and P3, whole path, random control) **nothing is proven.** The
closest are DEEP (passes in P1 and P2, not confirmed in P3) and her hold + trail (better in all three periods; a rule on
every trade has no random control). Everything else is a candidate or dead. That is why Monday is small size and a log.

---

## 1. Entry, and right after entry

| | What | Number |
|---|---|---|
| **PROVEN (nearest)** | Her zone is the right place: on days whose best leg starts after 09:20, a zone trigger was inside it | 208 of 250 days [M, `look_best_leg_history.py`, A343] |
| **PROVEN (nearest)** | DEEP: take the signal only if the extreme reached 2.33σ | +6,530 against +2,829; random skips as good 3 / 5 / 77 of 300 per period, 0 of 300 on all; **P3 not confirmed** (+833 against +1,111) [M, `out/robust.txt`, `out/final.txt`] |
| CANDIDATE | GRADE A (DEEP + tail or cover) as size | A +2,198 / +1,615 / +1,139, B +1,384 / +500 / −306; random 4 of 500. Grouped after looking [M, `out/grade_audit.txt`] |
| CANDIDATE | x2 when the push was COVERING and the fade is not against yesterday's value | DEEP extra +2,322 / +209 / +532, random 18 of 500; holdout thin [M, `out/futoi_profile.txt`] |
| CANDIDATE (ticket text) | "Yesterday's LVN, first visit" at the turn | 212 signals +1,596 / +74 / +200; already visited −56 / −136 / −40. Picked after looking [M, `out/lvn.txt`] |
| CANDIDATE (forward log) | Dext at the extreme bar: pushers not paying → bad fade; THIN top rows → good | 17 signals −682; THIN 30 signals +693 against 85 / −568. 28 days [M, `out/recorded.txt`, `out/footprint5.txt`] |
| DEAD | Wait for a 3-min close on her side | DEEP −195 / −1,705 / −54 [M, futoi E1] |
| DEAD | Resting order half-way back to the stop | DEEP −1,528 / +299 / +6, misses 430 trades [M, futoi E2] |
| DEAD | Wait for futures OI to drop; wait unless covering; wait when against value | −840 / −1,709 / −38 and worse [M, futoi E3–E5] |
| DEAD | Structure break as the entry | +2,302 / −1,528 / −36 on the path [M, `out/smc.txt`] |
| DEAD | Fade yesterday's LVN without her signal | −31 / +375 / +76; hold or break is 1,069 / 1,116 [M, `out/lvn.txt`] |
| DEAD | Her exhaustion / absorption as the trigger's filter | on 115 and 97 of 118 signals, winners and losers alike; "any flag" on 199 of 214 LVN touches [M, `out/footprint5.txt`, `out/lvnflow_r2.txt`] |
| DEAD | Delta divergence at the extreme | leans the wrong way: 53 / −146 against 62 / +271 [M] |
| DEAD | Doji, both-wicks, day shapes, sweeps, FVG, order blocks, SMT, morning-drive pullback | all failed P2 or P3 or the control [M, A344, A357, A361–A364] |

**Right after entry.** Winners and losers look the same up to the trigger; they part in the next 3 to 15 minutes. Of
trades back inside 1σ at 15 min, 201 of 836 became big; still beyond 1σ, 79 of 665 [M, `out/formation.txt`]. It is a
read, not an action: waiting for it (above) and cutting on its absence (area 6) both lose.

**New test: none.** Five kinds of delayed entry are already dead on the whole path. The research note agrees there is no
measured entry rule for band fades anywhere; her record is the only data [I, `VWAP-SD-RESEARCH-2026-11-14.md` §2].

**Monday:** *Take the DEEP signal at the trigger close, stop at the extreme. Do not wait for a second candle.*

---

## 2. Holding: reading the market while in the trade

| | What | Number |
|---|---|---|
| **PROVEN (nearest)** | Her hold (a skip-marked or weak opposite signal does not end the trade; a trade 2R up is held) + trail 150 | Plan +2,829 against +1,094 without, better in every year (+1,196 / +628 / +1,111 against +728 / −433 / +930). On DEEP +6,530 against +5,873 [M, `hold_trail_test.py` (A345–A346, by year), `out/final.txt`] |
| **PROVEN (nearest)** | The hold makes the money | 35 of the 77 big trades ran to 15:00 [M, `out/grade_tails.txt`] |
| CANDIDATE (text only) | "Futures OI above entry = more left" | rest of the trade positive in 11 of 12 cells at +30 min [M, futoi §2] |
| CANDIDATE (text only), **new picture** | STATE at +30 min. BUILDING = back inside 1σ at +15, VWAP touched by +30, VWAP flat. FADING = neither of the first two | Rest of the trade: BUILDING 245 trades +706 / +417 / +162 (42 big) · in-between 112 trades +1,321 / +983 / +261 (26 big) · **FADING 119 trades −42 / −37 / +442 (69 stopped, 9 big)** [M, today] |
| CANDIDATE (text only), **new picture** | Her OI Flow tab 30 min after entry (two years rebuilt) | Turned 10+ her way: 220 trades, 54 big, rest **+1,012 / +1,847 / +661**. Within 10: 156 trades, 13 big, −71 / −463 / +278 [M, today] |
| CANDIDATE (text only) | BANKNIFTY + SENSEX both her way at +30 | won 20 of 28, +625 more; 60 sessions, scratch script not kept [M, A334] |
| DEAD | Hold through an opposite signal while in profit and OI-up | DEEP −337 / −154 / −165 [M, futoi H1] |
| DEAD | Trail's VWAP exit waits while OI-up; LVN-trade ignores non-LVN signals; CAREFUL FLIP | nothing in it / −559 / −320 / −40 / drawdown doubles [M] |
| DEAD (new) | **T2a** While BUILDING, the trail holds through an opposite signal | **−219 / −23 / +13**; changed 20 trades; random as good 222 of 500 |
| DEAD (new) | **T2b** While FADING, the trail arms at 75 | **−137 / 0 / −17**; changed 3 trades; random 339 of 500 |
| DEAD | Strength meter that changes every candle (v1, v2) | failed its shadow test [A286–A289] |

**In trader words.** The state read is true as a description: a trade that is back inside 1σ and has touched VWAP by
30 minutes still has points left in every period, and one that has done neither has nothing left in P1 and P2. But
"holding longer than the trail" on the good state gave points back: the opposite zone signal after +150 is a real
exit, and the 20 trades that ignored it made less. And the FADING trades almost never reach the trail anyway (7 of 119
got to +150), so a tighter trail touches 3 trades. **Her hold is already as long as it pays to be.**

The OI Flow tab is the best new read: when it has turned her way half an hour in, the trade had more left in all three
periods. It follows price (A332, A358), so it confirms, it does not lead. A line of text beside the hold voice [I].

**Monday:** *Once in, the only exits are the stop, a valid opposite DEEP signal, the trail, or 15:00. At 15 and 30 minutes
read the state for your own calm: "inside 1σ, VWAP touched, tab turning my way" = sit. Nothing else = also sit.*

---

## 3. Target / exit

| | What | Number |
|---|---|---|
| **PROVEN (nearest)** | Trail arms at +150 with the day's range used; out on an opposite zone signal or a 3-min close back through VWAP; else 15:00 | part of the hold result above. Trail 100 / 150 / 200 = +6,408 / +6,530 / +6,435: flat, so not tuned [M, `out/final.txt`] |
| CANDIDATE | none | |
| DEAD | VWAP as a target (all out / half out) | DEEP −1,459 / −2,160 / −924 · −847 / −1,134 / −495 [M, futoi T1] |
| DEAD | Yesterday's POC / VAH / VAL, today's developing POC, next LVN, next HVN as targets | every one negative on DEEP in every period [M, futoi T2–T3, `out/lvn.txt`] |
| DEAD | Stop to entry after VWAP / 1R / 2R; stop-to-cost at any arm | +4,914 against +6,530; worse at every arm [M, `out/final.txt`; A321] |
| DEAD | Time stop; stop trading after the best leg; clock cut-offs 11 / 12 / 13 / 14:00 | worse, ±10 points, fail P3 [M, `out_time_and_stop.txt`] |
| DEAD (new) | **T3a** GRADE A gets no trail (stop, flip or 15:00) | **−216 / −354 / +61**; random as good 412 of 500 |
| DEAD (new) | **T3b** GRADE B's trail arms at 75 | **−156 / +142 / −5**; random 15 of 500 but not above the line in P1 or P3 |

**In trader words.** A is the better trade to be in, but not a trade to exit differently. Taking the trail off A gave
back 4 big trades (77 → 73). Tightening B is a wash. The research note says the same from the other side: in a
mean-reverting trade, tight stops and near targets cut what comes back [I, note §3].

**Monday:** *No target, no partial. Same trail for A and B.*

---

## 4. Adding when the data lines up (and size)

| | What | Number |
|---|---|---|
| PROVEN | nothing | |
| **CANDIDATE (new, passes its bar)** | **T4a: one unit at the first 3-min close after the trade has reached +1R, only if that close is inside the 1σ band and the trade is GRADE A** | 38 / 45 / 9 adds, added units **+391 / +1,291 / +187**. Random trades doubled from the entry as good: **3 of 500**. Random pick from the plain +1R adds as good: **9 of 500**. Drawdown with the adds 960 (line 1,034). 34 of the 92 adds went back to the stop (−1,891) |
| CANDIDATE (weaker than reported) | Add on the first 3-min close back through VWAP | +2,957 / +1,734 / +791 on 560 adds; 25 of 500 against trades from all periods (14 Nov), but **66 of 500 against P2+P3 trades** (today). Drawdown 1,034 → 1,457 |
| CANDIDATE → weak | Plain +1R add | Depends on the fill: at the exact level 24 of 500; at the 3-min close 44 of 500; at the minute close 76 of 500. Drawdown 1,034 → 1,783 [M, `out/grade_leftout.txt`, today, futoi A6] |
| CANDIDATE (size) | A 5 lots / B 3 lots; x2 covering and not against value | see area 1 |
| DEAD (new) | **T4b** VWAP-reclaim add on GRADE A only | +1,814 / +789 / +772, but random 32 of 500 and no better than the parent's adds (62 of 500) |
| DEAD | Add at +2R; add at +15 always; adds picked by covering, OI-up or value | 50, 134, and 21–59 of 500 with a negative period [M] |
| DEAD | x2 at yesterday's LVN; same-rupee-risk sizing; tier sizing; shallow at 1 lot | 275 of 500; 246 of 500; drawdown doubles; costs 6,748 lot-points [M] |

**In trader words.** "Add when it lines up" has one form that held: the trade is a GRADE A, it has already made its
stop distance, and price has come back inside 1σ. The picture by cell (not a test) shows it needs both: inside 1σ on a B
trade added +251 / +14 / +101; an A trade still outside 1σ added +1,042 / −268 / +644.

**Honest limits on T4a:**
- One pass out of 13 new reads; about 250 reads this weekend. P3 has 9 adds. Grade A itself is one day old. **Candidate, paper only.**
- The first unit's stop stays at the extreme, so the added unit risks about 2R.
- **Premium matters most here.** After +1R her option has already moved: a bought option costs more and a sold one pays less than at the entry, and neither is in these points. No add with real lots until it is counted in premium.

**Monday:** *No real add. Size is the "add": A = 5 lots, B = 3. Log the paper add (+1R, inside 1σ, GRADE A) on every trade.*

---

## 5. Skip rules: anything to add?

| | What | Number |
|---|---|---|
| **PROVEN (nearest)** | DEEP (skip under 2.33σ) | area 1. What it blocked, alone: −756 / −906 / **+584** |
| KEEP | Her TREND check (VWAP untouched 2 h+) and LEG PAID | dropping TREND +257 but drawdown 1,034 → 1,323; dropping LEG −122 [M, `out/final.txt`] |
| CANDIDATE (discipline) | Stand down after 3 stops in the day | no trade entered after 3 stops was ever big: 0 of 29. As points +145 / +288 / −221, so protection, not edge [M] |
| CANDIDATE (forward log) | FLOW on Dext days; extreme-bar delta; THIN; "no flag by entry" at an LVN (7 signals); "yesterday closed against the move"; "not two-sided yet" | 28–37 days, or random 32–58 of 500 [M] |
| DEAD | GAP as a rule | skipped the days that pay: gap-down days +1,040 [M, A347] |
| DEAD | Yesterday's value as a skip | +2,829 → +2,265, drawdown 1,462 → 2,136 [M, A350] |
| DEAD | OI Flow NOT BUILDING / ONE-SIDED at the trigger | P1 +3,582 → +3,172; random 78 of 200 [M, `out_look_oi_2y.txt`] |
| DEAD | Futures OI × profile skips K1–K3; LVN skips K1–K3 | all cost on DEEP; random 139–157 of 200 [M] |
| DEAD | Her "take on a flag, skip on nothing" at the LVN | removes 1 trade of 60 [M, `out/lvnflow_r2.txt`] |
| DEAD | Absorption on 2-pt rows as a rule | turns over at 4 and 5-pt rows [M] |
| DEAD | The 0–3 tick count; grade C; morning day shapes (5); clock rules; 13 structure skips; 5 SMC ideas; index sync at the extreme; the OI wall at the band; stand down after 2 stops | failed P2 / P3 or the control [M, A351, A357, A362, A363, A366, A332, A333] |
| Counted | 41 facts known at the trigger | 11 hold in all three periods; about 10 would by luck [M, `out/grade_tails.txt`] |

**New test: none, on purpose.** Reads tried so far: about 60 on the grade, 41 trigger facts, about 55 LVN splits, about 60
LVN flow rows, about 35 OI × profile rules, 13 today. One more skip that "passes" now would most likely be the luck count.
The data has nothing more to say about skips; the forward log does.

**Monday:** *Skip shallow, and what TREND and LEG PAID mark. Nothing new. After 3 stops, done for the day.*

---

## 6. Losing trades: recognise early, cut early

**What a loser looks like at 15 minutes** (DEEP line, the 662 trades still open at the +15 close; "rest" = points from that
close to the trade's end) [M, today]:

| At the +15 close | Trades | Later stopped | Became big (100+) | Rest P1 / P2 / P3 |
|---|---|---|---|---|
| Closed on the wrong side of entry | 230 | 140 | 16 | +1,255 / +1,075 / +309 |
| Back beyond 2σ (at +9 or +15) | 40 | 29 | 1 | +222 / −168 / −50 |
| VWAP still moving with the push | 108 | 65 | 18 | +1,406 / +1,252 / +373 |
| Futures OI above entry | 405 | 165 | 49 | +2,845 / +1,821 / +69 |
| **3 bad signs together** | 108 | 48 | 7 | **+1,693 / +55 / +102** |
| **4 or more together** | 57 | 41 | 7 | **+478 / +1,033 / −33** |
| GRADE B with 3+ bad signs | 101 | 58 | 8 | +1,112 / +460 / −97 |

So she can recognise it: 41 of 57 trades with four bad signs went on to stop. But those 57 trades, left alone, still made
+392, because 7 of them became big (+1,694) and the other 41 had little left to lose: they were already near the stop.

| | What | Number |
|---|---|---|
| **PROVEN (nearest)** | The stop at the extreme is the early cut | a quick stop costs a median 26 points and is over within 15 minutes [M, `out/formation.txt`] |
| CANDIDATE | none | |
| DEAD | Ten single reads at +3 / +9 / +15 as an exit | none holds in both years [M, `out/formation.txt` §5] |
| DEAD | Cuts with futures OI or yesterday's levels (C9, C15, C2, C3, C4, and price-only) | DEEP −674 to −1,292 in P1; each throws away 6 to 23 big trades [M, futoi] |
| DEAD (new) | **T6a** Cut at +15 when k or more bad signs are together. Six variants (k = 2, 3, 4 × all trades / GRADE B only), chosen on P1 | Five of six lose in P1. The one P1 winner (k = 4, B only): **+184 / −839 / +33**; random cuts as good **487 of 500**. It cut 33 trades for −559; left alone they made +86, 4 of them 100+ (+830) |
| DEAD (new, picture) | The other five | k = 3 on all trades: −1,887 / −1,307 / −80; it cut 165 trades that left alone made +1,369, 14 of them big (+3,244) |
| DEAD (new) | **T6b** Cut when her OI Flow tab has turned 10+ further against her 30 min in | **−734 / +51 / +55**; random 84 of 500; killed 8 big trades (+1,202) |
| DEAD | Time stop; stand down after 2 stops | made the plan worse [M, `out/rules.txt`, `out/final.txt`] |

**In trader words.** Today's question was whether the grade, or several bad signs together, change yesterday's "no early
exit". They do not. Cutting only B trades loses less than cutting everything, but still loses. The more signs I ask for,
the fewer trades are cut and the closer they already are to the stop, so there is nothing left to save.

**What "cut early" can honestly mean on Monday:**
1. **Cut before the entry, with size.** B at 3 lots instead of 5 takes two fifths off every B loss. This is the only loss reduction that held (drawdown 5,169 → 3,164 lot-points) [M, `out/grade_audit.txt`].
2. **Cut the day.** After 3 stops, stop.
3. **Never widen or move the stop.**

**Where futures points may be hiding something [I].** A slow stop (885 of the 1,419 stops alone) hangs near 1σ for an
hour before it fails. In futures points that hour is free. For a bought option it is an hour of time decay; for a sold
one it is an hour of income. So "sit through a FADING trade" may cost more than these numbers say when she is a buyer and
less when she is a seller. The chain exists on 51 days only, so this is unmeasured. It is the first thing to count
forward: premium at entry, at +30 and at exit, on every trade.

**Monday:** *Your stop is your early cut. If the trade looks bad at 15 minutes, do nothing: it is already near the stop,
and about 1 in 12 of those turns into a big one.* (14 of 165 with three or more bad signs.)

---

## The six areas in one table

| Area | PROVEN (nearest) | CANDIDATE | DEAD | MONDAY LINE |
|---|---|---|---|---|
| 1 Entry | Her zone; DEEP at the trigger close (P3 not confirmed) | Grade A size; covering + not against value; LVN first-visit text; extreme-bar delta, THIN (log) | Every wait or resting entry; structure break; LVN alone; exhaustion / absorption filter; divergence; candles; SMC; day shapes | DEEP signal, trigger close, stop at the extreme |
| 2 Holding | Hold + trail 150 | Text only: state at +30, OI Flow tab turning her way, futures OI above entry, index sync | Hold longer on BUILDING (T2a); tighter trail on FADING (T2b); OI-up holds; meters that change every candle | Sit. Stop, valid opposite signal, trail or 15:00 |
| 3 Exit | Her trail; 15:00 | none | Every target (VWAP, POC, VAH/VAL, LVN, HVN); stop to entry; time stop; A no trail (T3a); B trail 75 (T3b) | No target, same trail for A and B |
| 4 Add | nothing | **+1R, inside 1σ, grade A (T4a, new)**; VWAP-reclaim add (weaker); plain +1R (fill-dependent) | +2R add; +15 add; OI / profile-picked adds; VWAP add on A only (T4b); x2 at LVN; risk-parity size; shallow at 1 lot | No real add. A 5 lots, B 3. Paper-log T4a |
| 5 Skip | DEEP; TREND and LEG PAID kept | 3-stop stand-down (discipline); FLOW and footprint reads (log) | GAP; value; OI Flow at the trigger; OI × profile; LVN skips; "any flag"; tick count; shapes; clock; SMC | Shallow = paper. Nothing new. 3 stops = done |
| 6 Cut early | The stop at the extreme | none | 10 single reads; 6 OI / level cuts; 6 "signs together" cuts (T6a); OI Flow cut (T6b); time stop | The stop is the cut. Size is the early cut |

---

## Monday's plan

1. **Take:** DEEP zone signals only (extreme ≥ 2.33σ), at the trigger close, stop at the extreme. Shallow on paper.
2. **Size:** GRADE A (DEEP + tail on the 3-min extreme candle, or futures cover) = 5 lots. GRADE B = 3 lots. From Wed 18 Nov (the roll week [I]) only the tail makes an A.
3. **Hold:** stop, valid opposite DEEP signal, trail (arms at +150 with the day's range used; opposite zone signal or 3-min close back through VWAP), or 15:00. Her own rule stands: flat before 15:00, no new trade after.
4. **No target, no partial, no stop move, no early cut, no real add.**
5. **After 3 stops in the day: stand down.**
6. **Read, do not act:** at +15 and +30 the state (inside 1σ · VWAP touched · VWAP flat), the OI Flow tab against its value at entry, futures OI against entry.
7. **Forward log, one row per trade:** grade, tail, cover, sessions to expiry; state at +30; OI Flow tab change at +30; bad-sign count at +15; reached +1R and whether that close was inside 1σ (the paper add and its result); **option premium at entry, +30 and exit**; LVN first-visit; "yesterday closed against the move"; "two-sided yet".

## Kill conditions (set now)

| What | Kill |
|---|---|
| Grade A size | After 40 A and 60 B trades forward: A's points per trade not above B's → flat size |
| DEEP alone (B) | After 60 B trades forward, net negative → B to paper, plan is A only |
| DEEP itself | After 60 shallow signals on paper: shallow net positive and the all-signals line ahead of DEEP → drop DEEP |
| Paper add T4a | After 20 paper adds: net negative → drop. (About one add a week, so this is a slow count [I].) |
| Plain +1R add, VWAP-reclaim add | Paper only; after 40 each, net negative → drop |
| Early cut | Stays dead unless the premium log shows FADING trades at +30 losing premium that the futures points do not show, on 30 or more trades |
| The whole plan | DEEP line drawdown beyond 1,034 points (its two-year worst) at 1 unit → stop and review |

## Rating

| What | Was | Now | Why |
|---|---|---|---|
| **Overall** | 6 | **6** | Today closed questions; it did not open an edge |
| Location | 8 | 8 | unchanged |
| Filter | 4 | 4 | no new skip; none looked for |
| Trade management | 6 | **6** | Her hold, trail and stop survived eight more attacks, which is good. The one new candidate (T4a) is a paper line |
| Automation readiness | 7 | 7 | every read used today is a candle, band or OI fact at a bar close |
| Evidence quality | 5 | 5 | More honest failures, and two of my own candidates got weaker under a second control. Still futures points, no slippage, no premium |

Still 7 if DEEP and grade A confirm forward.

## Where the side threads agree and disagree with today

| Thread | Agrees | Disagrees / changes |
|---|---|---|
| Futures OI × profile (14 Nov) | No better entry, no target, no skip, no early cut: today's eight cuts and four hold / exit rules say the same | Its two add candidates are weaker under a P2+P3 control (VWAP add 66 of 500; +1R at the close 44 of 500). Its A1 numbers reproduce exactly here (560 adds, +2,957 / +1,734 / +791) |
| Grade review (15 Nov) | Grade A is the better trade, as size | Grade does not earn a different exit (T3a, T3b) or a different cut (T6a). It does sharpen the add (T4a). "The +1R add passes by one draw" was true only with a fill at the exact level |
| LVN, LVN order flow | Location text only; no entry, target, skip, hold or size rule | nothing new tested |
| Win / loss formation (14 Nov) | The split shows after entry and no exit pays on it | The 15-minute signs together, and by grade, were not tested then; now they are, and fail |
| OI Flow two years (A360) | Not a skip at the trigger | New: 30 minutes into the trade the tab turning her way goes with more left, in all three periods (text, not a rule) |
| Research note | Tight stops and near targets hurt a fade; no measured band-fade rule exists | "Do not fade while bands widen" [claimed]: after entry, widening bands did not mark losers (154 trades, 21 stopped, 20 big) |
| A320–A338 (60-session scratch tests) | Hold-through, OI as effect, sync as hold text | Those scripts were not kept; I treat their numbers as lower trust |

## Limits

- Futures points, fills at the level or the bar close, no slippage. Her P&L is option premium. This matters most for the add (area 4) and for sitting through a slow loser (area 6).
- The after-entry signs were first described on all two years (my formation report), so every rule built on them today is a new rule on old descriptions. A pass would still be a candidate; the fails are clean.
- OI Flow rows are rebuilt from option candles (496 of 499 sessions; none for 10–13 Nov 2026), 15-min marks.
- 13 new reads today, 1 pass. About 250 reads over the weekend.
- P3 is three months: 132 DEEP trades, 9 T4a adds.

## Files

| File | What |
|---|---|
| `final_check.py` → `out/final_check.txt` | Everything marked "new" or "today". About 10 minutes |
| `grade_audit.py`, `grade_tails.py`, `grade_leftout.py` → `out/` | Grade, tails, the +1R add at the level |
| `futoi_profile.py` → `out/futoi_profile.txt` | Entries E1–E5, holds H1–H2, targets T1–T3, adds A0–A6, skips K1–K3, cuts C9–C4 |
| `lvn.py`, `lvnflow.py` → `out/lvn*.txt`, `out/lvnflow_r*.txt` | LVN and its order flow |
| `formation.py`, `recorded.py`, `footprint5.py`, `oistrength.py`, `robust.py`, `rules.py`, `tables.py`, `final.py`, `smc.py` → `out/` | The earlier reports |

**Run from the `tapemap` folder:** `python -X utf8 docs/setup-review/fable/final_check.py > docs/setup-review/fable/out/final_check.txt`.
From any other folder the script stops with "run from the tapemap folder" (408 sessions instead of 499).
