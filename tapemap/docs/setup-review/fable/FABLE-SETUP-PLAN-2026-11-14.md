# Fable's plan for the zone setup, as its owner (Sat 14 Nov 2026)

Brief: `docs/setup-review/FABLE-BRIEF-2026-11-14-SETUP.md`. Advisory only; nothing here places an order.
Every number is futures points (f), fills at the level, no slippage, one position at a time, GAP off, her hold + trail at 150 on,
unless a line says otherwise. **[M]** = measured by the scripts in this folder, **[I]** = my inference.
No existing file was edited. Scripts and their saved outputs: `docs/setup-review/fable/` and `fable/out/`.

**The three periods** (not overlapping):
P1 design = 27 Sep 2024 – 31 Aug 2025 · P2 holdout = 1 Sep 2025 – 12 Aug 2026 · P3 record = 13 Aug – 13 Nov 2026.
Rules were looked for on P1 only, then run unchanged on P2 and P3.
My walk reproduces her best version exactly: 1,499 trades, +2,829 (`lab.py` prints PARITY OK) [M].

---

## 1. Rating

| What | /10 | Why, in one line |
|---|---|---|
| **Overall** | **6** | A real location and a sound stop, held correctly; the filter is the weak part and one fix for it now exists. |
| Location (finding the leg) | 8 | In the day's best leg on 208 of 250 days when the leg starts after 09:20 [M, A343]. It loses two points because a third of the days start their best leg at the open, and 25 of the 42 misses turned before 2σ. |
| Filter as it stands | 3 | TREND and LEG PAID barely move the result (dropping both: +6,530 → +6,667 on my path) [M]; GAP is dropped; FLOW has 22 days. 830 of 1,499 trades are stops and the total without the best 10 is −724. |
| Trade management | 6 | Her hold + trail is worth +1,735 over the plain walk (+1,094 → +2,829) [M]. The stop is in the right place. Nothing I tried on top of it added (§3c). |
| Automation readiness | 7 | Every rule in §4 is computed from candles at the bar close, with a parity check and a look-ahead check. The missing parts are fills, option premium and the Dext feed's lateness. |
| Evidence quality | 5 | Two years, three periods, whole path, a random-skip control. But: no slippage, futures points and not premium, P3 does not confirm my rule, order flow on 22 days only. |

With the DEEP rule below adopted and confirmed forward, I would call it 7.

---

## 2. First-principles read

**Why the fade pays when it pays.** VWAP is where the day's volume was done. At 2σ–3σ, the people who pushed are far from
the average price and nobody new wants to pay up. If the push was a *burst* (a fast run deep into the zone), it was done by
late, weak hands: one bar of no follow-through and they leave. Their exit is the leg back. The stop sits beyond the turn, so
it is small; the leg back is the day's range. That asymmetry is the whole edge. It is not a prediction.

**Why the stops happen.** A touch of 2σ has two different causes that look alike at the trigger:

1. **A burst into the zone** (price runs well past 2σ, then closes back). This is the stretch she describes: "reaches 2σ and runs into 3σ".
2. **A walk along the band** (price tags 2σ, pauses one bar, tags it again). This is a trend carrying its band with it. Each pause prints a trigger. Each next tag is a stop.

What the stops look like on P1 (334 stops, −11,037) [M, `out/explore.txt`]:

| Fact | Count | Points |
|---|---|---|
| Never went half its risk her way before the stop | 179 of 334 | −6,087 |
| Stopped inside 15 minutes | 143 of 334 | −4,296 |
| Went 2R or more her way first, then stopped | 29 of 334 | −773 |

So most stops are not good trades that came back. They were wrong at once. That says the problem is at the entry (which touch),
not in the management. The measure that tells the two causes apart is **how far past 2σ the extreme ran**:

| All 2,055 signals, two years [M] | Signals | Median risk | Median best move, alone | Median band-walk before it (3-min closes beyond 1σ in a row) |
|---|---|---|---|---|
| Deep (extreme ≥ 2.33σ) | 1,153 | 32 | 34 | 4 bars |
| Shallow (extreme < 2.33σ) | 902 | 29 | 23 | 8 bars |

The shallow ones come after twice as long a walk along the band. That is cause 2.

**The 42 best legs with no signal** [M, `out/final.txt`]: 25 began between 1σ and 2σ (price never reached her zone; median leg
219). 17 began at 2σ or beyond with no trigger counted in the leg (three of them started 09:21–09:22, before the bands are
read at 09:25; for the rest the machine was locked from an earlier try [I]). The 25 are not fixable by the zone: they are her
RIDE days (the pullback to VWAP / 1σ on a trend).

---

## 3. Skip rules

### 3a. The one rule that survived: DEEP (1 free number)

> **Take a zone signal only when its extreme ran at least one third of the way from 2σ to 3σ:
> extreme ≥ VWAP ± 2.33σ, on the 3-min bands as they stood at the close of the extreme bar.
> A touch of 2σ that turns at once is SHALLOW: not taken, and (her rule for weak signals) it does not end an open trade.**

It is her own sentence ("reaches 2σ and **runs into** 3σ") turned into a number. It is known at the trigger close. Candles only.

**Whole path, three periods** [M, `final.py`]. Columns: trades · won · stops · points · worst drawdown · longest losing run · total without the best 10.

| Period | BASE (her hold + trail 150, GAP off) | DEEP on top |
|---|---|---|
| P1 design | 597 · 205 · 334 · **+1,196** · dd 1,181 · run 10 · −1,931 | 353 · 136 · 172 · **+3,582** · dd 629 · run 10 · +455 |
| P2 holdout | 701 · 238 · 392 · **+521** · dd 1,462 · run 19 · −2,121 | 452 · 168 · 237 · **+2,114** · dd 1,034 · run 18 · −528 |
| P3 record | 201 · 69 · 104 · **+1,111** · dd 466 · run 11 · −693 | 132 · 44 · 67 · **+833** · dd 240 · run 7 · −867 |
| ALL | 1,499 · 512 · 830 · **+2,829** · dd 1,462 · run 19 · −724 | 937 · 348 · 476 · **+6,530** · dd 1,034 · run 18 · **+2,976** |

- Stops: 830 → 476. Trades of 150+ points kept: 48 of 51. Months positive: 16 → 21 of 27 (cut 2.36, `robust.py`).
- What DEEP blocked while flat, each signal alone: P1 228 signals −756 · P2 215 signals −906 · **P3 58 signals +584**.
- **Control: skip the same number of signals at random, 300 draws** [M, `robust.py`, cut 2.36]. Random draws that did as well as the rule: P1 3 of 300 · P2 5 of 300 · **P3 77 of 300** · all periods 0 of 300.
- Slippage [I]: at 1 point each side, BASE loses 2,998 (→ −169) and DEEP loses 1,874 (→ +4,656). Fewer trades is itself part of the answer.

**What is wrong with it, plainly:**

1. **P3 does not confirm it.** −278 against BASE on her own record. One day is most of that: 11 Nov (BASE +220, DEEP −132).
2. **It skips trades she remembers** [M, `out/tables.txt`]:

| Day | Side | Trigger | Entry | Depth | Stop | Alone |
|---|---|---|---|---|---|---|
| 11 Nov 2026 | SELL | 09:48 | 25,433f | 2.19σ | 26 | +220 |
| 26 Oct 2026 | BUY | 09:27 | 22,534f | 2.18σ | 94 | +215 |
| 4 Nov 2026 | BUY | 12:21 | 23,792f | 2.30σ | 42 | +183 |
| 16 Oct 2026 | BUY | 09:39 | 22,960f | 2.23σ | 52 | +140 |
| 12 Nov 2026 | SELL | 10:06 | 25,397f | 1.71σ | 23 | +126 |
| 13 Nov 2026 | SELL | 10:54 | 25,250f | 2.16σ | 35 | +107 |

3. **It costs best legs.** A plan trade inside the day's best leg (leg after 09:20): BASE 188 of 250 · DEEP 140 of 250. It gives up 48 best legs to avoid about 350 stops. In points that trade is right in P1 and P2; she must decide whether she accepts it.
4. **The number is not sharp** [M, `depth_defs.py`]. Eleven versions (three ways to read the bands, cuts 2.2 to 3.5): all eleven beat BASE in P1 and in P2; six of eleven beat it in P3. The spread is wide (P2: +417 to +2,251).

| How depth is read | Cut | P1 | P2 | P3 | ALL | Best legs |
|---|---|---|---|---|---|---|
| Bands at the extreme bar's close (**the rule, picked on P1**) | 2.33 | +3,582 | +2,114 | +833 | +6,530 | 140 |
| same | 2.2 | +1,837 | +1,859 | +1,215 | +4,912 | |
| same | 2.5 | +2,687 | +686 | +1,086 | +4,459 | |
| Bands at the close of the bar before the extreme (the level is known before the push) | 2.5 | +2,727 | +2,251 | +1,268 | +6,246 | 153 |
| same | 2.33 | +2,141 | +1,807 | +1,483 | +5,431 | |
| Bands at the trigger bar's close | 2.2 | +3,435 | +1,444 | +1,126 | +6,004 | |
| same | 2.33 | +3,186 | +417 | +680 | +4,283 | |
| BASE | | +1,196 | +521 | +1,111 | +2,829 | 188 |

Path-free check (every signal alone, her stop, else 15:00) [M]: shallow is negative and deep is positive in **all three periods**
(P1 −2,490 / +4,345 · P2 −1,757 / +432 · P3 −236 / +430). Not a clock rule: in P1 shallow loses in every time bucket; in P2 it is mixed after 13:00.

**My word as owner:** DEEP is a rule. It is found on P1, held on P2 against a random control, is her own sentence, and has one number.
P3 is 285 signals and cannot overrule it or confirm it. I would trade deep signals at full size and log shallow ones as a
paper line from Monday (§6) with a kill condition.

### 3b. Rules already in the plan

| Rule | Free numbers | What it moves on the DEEP path (ALL, P1 / P2 / P3) [M] | Keep? |
|---|---|---|---|
| TREND (VWAP untouched 120+ min) | 1 | dropping it: +6,530 → +6,787 (+277 / −15 / −4), drawdown 1,034 → 1,323 | Keep as hers; it moves little |
| LEG PAID (other side weak after a 2R win) | 1 | dropping it: +6,530 → +6,408 | Keep |
| GAP | 0 | not run (information only, her word) | Information |
| FLOW (Dext) | 0 | **22 days only**: FLOW 37 trades +932 vs 54 trades +786; with DEEP 26 trades +752. Alone: flow against her = 27 signals −355 (deep 12 · −219, shallow 15 · −136) | Keep; forward log decides. Under 15 per cell: inconclusive |

### 3c. What I tried that failed (whole path; ALL-period points against BASE +2,829, then P1 / P2 / P3) [M, `out/rules.txt`]

| Tried | Free numbers | ALL | P1 / P2 / P3 | Verdict |
|---|---|---|---|---|
| Extreme beyond yesterday's high / low | 0 | +3,199 | +2,233 / +138 / +828 | In-sample only; drawdown 2,141. Same story as VALUE (A350) |
| Trigger more than one bar after the extreme | 1 | +1,837 | +2,493 / −1,122 / +466 | In-sample only |
| Not the first try on that side | 1 | +1,261 | +1,316 / −515 / +459 | Fails. "Look again" stands |
| Stop over 45 points | 1 | +4,601 | +3,013 / +404 / +1,184 | P2 lower than BASE; not a rule |
| Stop over 0.18 of the 14-day range | 1 | +5,103 | +2,924 / +685 / +1,494 | Small out of sample; on top of DEEP +6,924 (+3,171 / +2,586 / +1,168). **Candidate, log it** |
| After 13:00 (a clock rule) | 1 | +2,733 | +1,565 / +393 / +776 | Fails |
| 70%+ of closes outside the first 15 minutes | 1 | +2,989 | +1,733 / +163 / +1,092 | Fails out of sample |
| No close beyond the other 1σ yet (not two-sided) | 0 | +575 | +1,432 / −641 / −216 | Fails badly |
| Open never tested the other way (opening drive) | 1 | +2,185 | +1,121 / +318 / +746 | Fails: the fourth "morning trend" read to fail |
| Day's range already used up | 1 | +3,219 | +1,549 / +561 / +1,109 | About nothing |
| Gap in the move's direction | 1 | +2,209 | +1,963 / −160 / +406 | In-sample only |
| VWAP untouched 60+ minutes | 1 | +2,508 | +1,413 / +378 / +717 | Fails |
| Quiet extreme bar (volume under its median) | 0 | +2,630 | +1,529 / +522 / +579 | Nothing |
| Sells only | 0 | +1,047 | +798 / −190 / +439 | Fails. Both sides stand |
| **Futures OI rising into the trigger** (30 min) | 1 | +3,544 on 606 trades | +1,306 / +1,322 / +915, drawdown 569 | Random control: 83, 19, 40 of 300 as good. **Not a rule. Candidate, log it** |

Management on the DEEP path (ALL +6,530) [M, `out/final.txt`]:

| Tried | ALL | P1 / P2 / P3 | Verdict |
|---|---|---|---|
| No trail | +6,466 | +3,801 / +1,800 / +865 | The trail adds little, costs nothing |
| No hold, no trail | +5,873 | +3,985 / +1,285 / +602 | The hold matters out of sample |
| Trail at 100 / 200 | +6,408 / +6,435 | | Flat: the 150 is not a tuned number. Good |
| Stop to entry once closed beyond VWAP | +4,914 | +2,821 / +1,535 / +559 | Worse everywhere. Do not move the stop to cost |
| Time stop (30 min, under 10 pts) | +6,188 | +3,260 / +2,209 / +719 | Nothing |
| Stand down on a side after 2 stops | +5,583 | +3,088 / +1,807 / +688 | Worse |
| No new trade after 3 stops in the day | +6,741 | +3,727 / +2,402 / +612 | +145 / +288 / −221; drawdown 1,034 → 922. A risk rule, not an edge |

---

## 4. The whole trade plan, as the owner

**Before the open**
1. Write yesterday's high, low and close (f), and the 14-day average range. Information only.
2. Size: 5 lots on a deep signal. Nothing on a shallow one (paper line). Median stop is 32 points [M]; worst day on two years was −216 points (4 Mar 2026) [M].

**The normal day (the zone)**
3. **Where:** her 3-min VWAP bands, read from 09:25. u2→u3 sell zone, d2→d3 buy zone. Unchanged.
4. **Arm / re-arm / trigger:** unchanged. Entry at the trigger bar's close.
5. **DEEP check at the trigger:** did the extreme reach VWAP ± 2.33σ? Yes = TAKE. No = SHALLOW, skip, keep looking; the next re-arm that runs deeper is a new signal.
6. **Her checks:** TREND (VWAP untouched 120+ min) = skip. LEG PAID = no other side after a 2R win. FLOW against = skip when Dext is in. GAP, OI, SYNC, yesterday's value: read them, never vote.
7. **Stop:** the band extreme, to the tick. Never moved to cost (tested worse in all three periods).
8. **Hold:** to a valid opposite signal, the stop or 15:00. An opposite signal while the trade is 2R+ in profit is weak (A345). Nothing is booked at VWAP or at 1R.
9. **Trail:** after 150 points and the day's range at or past its 14-day average, out at the first opposite zone signal or a 3-min close back through VWAP.
10. **Both sides, look again:** a stop ends the try, not the day. Risk rule: after 3 stops in the day, stand down.
11. **Time:** nothing new from 15:00; flat at 15:00.

**The morning-drive day:** her RIDE (§1j: pullback to VWAP or ±1σ with the trend). I did not test it; A344 says +226 on 142 trades, with the result decided by a hindsight label. It covers the 25 best legs that turn before 2σ. Keep it as a separate, small, logged line. It is not part of this plan's numbers.

**What a day looks like on this plan** [M, DEEP path, 499 sessions]: no trade on 103 days · positive 175 · negative 221 · best day +497 · worst −216. Gains +23,840 on 348 trades (median 40); losses −17,311 on 589 (median −28). The ten biggest trades are +3,553 of the +6,530.

The biggest trades, to show what the hold is for:

| Day | Side | Trigger | Entry | Exit | How | Points | Depth |
|---|---|---|---|---|---|---|---|
| 28 Nov 2024 | SELL | 10:06 | 24,336f | 15:00 | time | +449 | 2.75σ |
| 4 Oct 2024 | SELL | 12:30 | 25,599f | 15:00 | time | +444 | 2.37σ |
| 15 May 2025 | BUY | 09:51 | 24,665f | 14:08 | trail | +421 | 3.05σ |
| 2 Apr 2026 | BUY | 10:12 | 22,316f | 14:38 | trail | +374 | 2.69σ |
| 30 Mar 2026 | SELL | 09:42 | 22,653f | 15:00 | time | +330 | 2.46σ |
| 21 Oct 2026 | SELL | 09:45 | 23,088f | 12:32 | trail | +314 | 2.93σ |

Five of the ten worst days, to show what it still costs:

| Day | Trades | Stops | Points |
|---|---|---|---|
| 4 Mar 2026 | 8 | 5 | −216 |
| 6 Apr 2026 | 6 | 3 | −208 |
| 22 Jan 2026 | 3 | 3 | −162 |
| 4 Feb 2025 | 4 | 4 | −161 |
| 11 Nov 2026 | 4 | 3 | −132 |

---

## 5. Can it be automated?

**Yes, as a ticket; no, as orders (house rule, and not needed).**

- **A machine can do all of §4 steps 3–11 today.** Bands, arm, trigger, DEEP, TREND, LEG, hold, trail and the 15:00 flat are all computed from 1-min exchange candles at the bar close. `execute.py` already does all but DEEP; DEEP is one line in `_signals` (the depth is `(ext − vwap) / σ` on the extreme bar).
- **Needs her eye:** the expression (buy the option or sell the other side, which strike); event days; the RIDE day; and her take / skip, until the forward log says the machine line is at least as good as her hand.
- **Missing data:** real fills (the trigger close is not a fill); option premium per trade (points are not rupees); Dext delta at the bar close (it arrives late, so FLOW reads "?" live); two more years of order flow that do not exist.
- **Honest ceiling:** the candle-only plan still stops out on half its trades and rests on about 50 trades of 150+ points in two years. A machine will take all of them; a person skips after five stops in a row. That is the case for the ticket.

---

## 6. What to log forward from Monday

Which rules the two years can test, and which they cannot:

| Rule | Two years (candles) | Forward log only |
|---|---|---|
| DEEP, TREND, LEG PAID, hold, trail, day stop, big stop | yes (done here) | confirm |
| Futures OI rising into the trigger | yes (done; not a rule) | confirm |
| FLOW (Dext delta after the extreme) | no | yes |
| Footprint at the extreme (absorption, exhaustion, volume at the extreme price) | no | yes |
| Option OI (writers at ATM ± 2 from arm to trigger) | no (Aug 2026 on) | yes |
| Her eye (take / skip) | no | yes |

Log one row per signal at its close, never rewritten:

1. **Depth**, both readings (extreme bar's bands; the bar before), and DEEP / SHALLOW.
2. **Two paper lines side by side:** BASE and DEEP, whole path, hold + trail on.
3. **FLOW:** Dext delta from the bar after the extreme to the trigger close, and the minute it became readable.
4. **Futures OI** change over the 30 minutes into the trigger.
5. **Footprint at the extreme:** her absorption and exhaustion marks, volume at the extreme price against the bar's volume.
6. **Option OI:** writers on her side and the other side at ATM ± 2, arm to trigger.
7. **Stop size** against the 14-day range (the "big stop" candidate).
8. **Her call at the trigger:** take or skip, and one reason word.
9. **The fill:** her entry and exit against the trigger close and the stop level; the option's premium in and out, rupees per lot.

**Kill conditions, set now:**
- DEEP: after 60 shallow signals forward, if the shallow ones taken alone are net positive and the BASE line is ahead of the DEEP line, drop DEEP.
- FLOW: after 30 "flow against" signals, if they are net positive alone, drop FLOW.
- OI rising and big stop: each needs 60 flagged signals before it may be proposed as a rule.

---

## Files

| File | What it does |
|---|---|
| `lab.py` | The data load, the facts at each trigger, the walk (her hold + trail), the parity check |
| `explore.py` | P1 only: the stops, and every split (places to look, never rules) |
| `rules.py` | Every candidate skip and management change on the whole path, three periods |
| `robust.py` | Cut sweep, by month, by side, the random-skip control |
| `final.py` | DEEP, management on its path, the clock check, best legs, the 42 misses |
| `depth_defs.py` | The three ways to read depth |
| `flow_check.py` | FLOW and DEEP on the 22 Dext days |
| `tables.py` | The dated tables, the day stop, DEEP against BASE for the last five weeks |
| `out/*.txt` | Each script's output as run on 14 Nov |

Run any of them from the tapemap folder: `python -X utf8 docs/setup-review/fable/<name>.py`. Each takes under a minute, one at a time.
