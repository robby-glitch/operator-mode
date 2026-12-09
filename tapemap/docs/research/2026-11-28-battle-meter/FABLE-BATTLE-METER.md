# The battle meter — Fable's first-principles look (28 Nov 2026)

Research only. Nothing in TapeMap was edited, nothing committed, the live server was not started, `data/` was only read.
Every number is **[M]** measured or **[I]** inferred. Sample: **3 days, 16 plan signals** — this is a description, not a rule.

Files here: `bm_measure.py` (every camera at each trigger close), `bm_after.py` (what happened after, and the order the
cameras turned in), `bm_speed_decay.py` (a property of the measure over 522 days), outputs `bm_out_<day>.txt`,
`bm_after_out.txt`.

"Trigger close" = the close of the 3-minute trigger bar (trigger time + 3 min). Readings use minutes strictly before it.
"Pushers" = the side that drove price to the band (bulls for a SELL fade, bears for a BUY fade).

---

## 1. Verdict in ten lines

1. **The idea of cameras on one fight is sound. The four states, used as an entry score at the trigger, are not** — on
   these 3 days they read backwards.
2. **All 3 winners fired while the pushers were still pushing hard on OI Flow** (88 %, 74 %, 94 % of their best 15-minute
   rate that day) [M]. **All 7 fades into a weak push (under 50 % of that best rate) lost**, −298.4 pts together [M].
3. Why: a fade signal only exists because one side just pushed price to the band. And the fuel — the latest,
   worst-priced traders — is *made* by a hard push. A slow drift traps nobody.
4. **The exhaustion she describes ("the speed slows") is real, but it shows after the trigger**: OI Flow turned a
   median of about 17–20 minutes after the price extreme; the trigger closes about 6 minutes after it [M].
5. **"Balance" is the wrong unit on its own.** It hides size (a +191 balance on a quarter-size amount), it leaves the
   −100..+100 range in 54 % of last-15 readings, and its since-open "speed" shrinks with the clock by arithmetic [M].
6. **The cameras are not 13 independent views.** They are about 4 families. Counting them equally counts the option
   writers five times.
7. **The cameras disagree by design**, so a vote (A or B) fails: on 6 Nov, a +558 day, order flow said sellers led all
   day (41–46 % buyers) while OI Flow said bulls 68–77 % [M].
8. **Combination answer: none of A, B, C. A relay, not a vote** — each family has one job at one moment (section 5).
9. **A "flip within 15 minutes = hold, else cut" rule would have cut 2 of the 3 winners** on these days [M]. Not usable
   as written.
10. One lead worth a proper test, and it needs only OI Flow, so two years can test it: **push size versus the pushers'
    own best rate today, and how long they have owned the day** (section 4.1).

---

## 2. The three days

| Day | Kind | What price did | Recorded from |
|---|---|---|---|
| 21 Oct | turn, then trend down | open 22,993f, top 23,135f at 09:35, close 22,745f [M] | frames 09:56, Dext delta all day |
| 28 Oct | rotation, then up | open 22,690f, low 22,567f at 10:22, high 22,875f at 13:00, close 22,775f [M] | frames 09:20 (writer counts empty until midday), delta all day |
| 6 Nov | trend up | open 24,450f, close 25,008f [M] | frames 11:40, delta all day |

None is an expiry day (expiries 27 Oct, 3 Nov, 9 Nov [M]). 6 Nov is one session before expiry.

### 2.1 Every signal at its trigger close

OI Flow balance is the coordinator's formula (+ = put writers lead). "% of peak" = the pushers' net OI Flow in the last
15 minutes against their best 15 minutes so far that day. Order flow = buyers' share of traded futures lots (Dext).
CVD pos = where the running delta sits in its own day range (0 low, 100 high). All [M].

| # | Signal (close) | OI Flow day | OI Flow last-15 (15/10/5 min earlier) | Speed per 5 min | Push % of peak | Buyers % day / last-15 | CVD pos | Fut OI day / price | Alone | Best |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 21 Oct SELL 09:48 | +48 | +84 (+23, +54, +58) | +3, −1, +12 | 88 | 51.2 / 50.6 | 48 (was 99) | −262k / +95 | **+383.8** | 426.2 |
| A2 | 21 Oct BUY 10:30 | −1 | −83 (−173, −158, −107) | +1, −8, −16 | 40 | 45.4 / 52.0 | 7 | −427k / −17 | −39.9 | 48.9 |
| A3 | 21 Oct BUY 12:33 | −62 | −159 (−175, −197, −163) | −7, −4, −8 | 61 | 44.6 / 51.4 | 6 | −513k / −219 | −62.9 | 25.6 |
| A4 | 21 Oct BUY 12:57 | −58 | −70 (−35, +95, +24) | +5, −1, −5 | 9 | 45.0 / 65.8 | 8 | −517k / −198 | −53.3 | 4.8 |
| A5 | 21 Oct BUY 13:18 | −56 | −126 (−6, +95, +45) | 0, 0, −4 | 23 | 45.0 / 44.3 | 5 | −523k / −243 | −30.0 | 15.0 |
| A6 | 21 Oct BUY 14:03 | −62 | −96 (−186, −156, −155) | 0, −15, 0 | 18 | 45.9 / 45.4 | 13 | −558k / −250 | −52.9 | 3.0 |
| B1 | 28 Oct BUY 09:45 | −69 | −77 (n/a, −63, −64) | −5, +1, −7 | 57 | 47.4 / 52.1 | 31 | +536k / −10 | −69.6 | 50.4 |
| B2 | 28 Oct SELL 09:57 | −41 | +131 (−72, −58, +97) | −2, +10, +14 | 101 | 50.4 / 60.1 | 96 | +638k / +10 | −30.0 | 133.0 |
| B3 | 28 Oct BUY 10:27 | −65 | −123 (−157, −146, −121) | +2, −6, −6 | 74 | 47.6 / 41.7 | 10 | +821k / −88 | **+178.7** | 273.5 |
| B4 | 28 Oct SELL 12:15 | −31 | +177 (−16, −195, +116) | +1, 0, +12 | 58 | 51.3 / 64.6 | 99 | +850k / +14 | −41.7 | 14.3 |
| B5 | 28 Oct SELL 13:06 | +45 | +188 (+126, +154, +165) | +7, +13, +18 | 94 | 54.2 / 69.6 | 100 | +715k / +131 | **+40.3** | 86.0 |
| B6 | 28 Oct SELL 13:18 | +47 | +98 (+172, +199, +198) | +4, +1, 0 | 23 | 54.3 / 56.2 | 100 | +711k / +112 | −28.0 | 47.0 |
| C1 | 6 Nov SELL 10:00 | +53 | +179 (+58, +136, +159) | +12, +9, +9 | 109 | 41.0 / 54.2 | 10 | +185k / +188 | −55.9 | 17.8 |
| C2 | 6 Nov SELL 10:36 | +55 | +167 (+67, +115, +149) | +7, +7, −2 | 42 | 44.4 / 62.2 | 33 | +173k / +230 | −51.0 | 103.4 |
| C3 | 6 Nov SELL 13:30 | +65 | +165 (+22, +114, +118) | +11, +4, +2 | 67 | 45.4 / 46.0 | 14 | +111k / +314 | −31.9 | 7.5 |
| C4 | 6 Nov SELL 14:06 | +81 | +179 (+151, +174, +132) | 0, 0, +5 | 26 | 46.3 / 55.7 | 20 | +128k / +405 | −43.3 | 25.0 |

Total of the 16 alone: +12.4 pts [M].

### 2.2 Her four states, read from OI Flow at the trigger close (my labels, [I])

| State | Signals | Alone, together [M] | Winners |
|---|---|---|---|
| PUSHING (stretched, still widening, recent agrees) | A1 A3 B1 B3 B5 C1 C2 C3 | +331.5 | 3 of 8 |
| EXHAUSTING (stretched, speed stalled) | A4 A5 A6 B6 C4 | −207.5 | 0 of 5 |
| BALANCED (day near 50-50) | A2 | −39.9 | 0 of 1 |
| No state fits (the pushers are *behind* on the day) | B2 B4 | −71.7 | 0 of 2 |

Her design says PUSHING → score the fade low, EXHAUSTING → score it high. On these days the money sat the other way.
Putting labels on was itself a judgement call (C2 and C3 could be argued either way) — a warning that the states are not
crisp yet. The numeric cut in 4.1 does not need labels.

### 2.3 The other cameras, one line each

| Camera | What it showed on these days | Use? |
|---|---|---|
| Order flow share (Dext) | Day share lives in 41–54 %. A 54-46 day is a strong day. On 6 Nov two opening minutes (−2,793 and −2,523 lots) kept the day share under 50 % for a +558 day [M]. | Yes, but not as a since-open share |
| CVD position | Same data as order flow. On 21 Oct it fell from 99 to 48 of range before the 09:48 trigger close — the one clear turn seen *at* a trigger [M]. On 6 Nov it sat at 10–33 all day on an up day [M]. | Same family as order flow |
| Write vs unwind (strike counts) | Agreed with OI Flow last-15 every time both existed (e.g. 91 % vs 100 %, 15 % vs 8 %) [M]. It is the same chain, counted instead of summed. | Not a second vote |
| Writers at the walls (advancing / retreating) | 6–17 advancing, 10–16 retreating at every signal [M]. No side, almost no change. | No information here |
| Premium pressed vs bought | Followed write vs unwind [M]. | Same family |
| Concentration | top-1 0.10–0.13, top-3 0.26–0.34 at every signal on all three days [M]. | No information here |
| Trapped writers side | PE on 21 Oct, CE on 28 Oct afternoon and 6 Nov [M]. A day label; agrees with the OI Flow day lead. | Same family |
| Tape aggressor (frame field) | Said "sellers" all of 28 Oct while Dext showed 60–70 % buyers; "buyers" on 21 Oct at 10:29 with day delta −1,950 [M]. | **Unusable** |
| Futures OI vs price | The one camera that told A1 from C1 at the trigger: A1's rally came with futures OI **falling** (−262k, covering); C1's with OI **rising** (+185k, fresh longs) [M]. B3: +821k new OI for only −88 pts — loaded shorts that could not push [M]. Two or three cases — a lead, not a finding. | Worth a proper test |
| VPIN | Its buy share is the delta again. vpin level 0.13–0.40, no pattern in 16 signals [M]. | Same family as order flow |
| Price stretch (z) | Already in the plan (it makes the signal). | Not a separate vote |
| Index sync | **Could not check** — the recorded frame files hold NIFTY only [M]; I did not rebuild the SENSEX / BANKNIFTY minute series. | — |
| Big prints | **Could not check** — not read in this pass. | — |
| Frame cameras before the server start | **Could not check** for A1, C1, C2 (server started 09:56 and 11:40) and writer counts on 28 Oct morning (empty in the frames) [M]. | — |

---

## 3. First-principles critique

**3.1 The fight is real; the scoreboard has the wrong clock.**
Her edge is trapped inventory. Trapped traders are created during the push and pay during the unwind. So the same
reading ("one side winning fast") means *fuel is being made* just before a turn and *the trend is alive* in a trend.
A balance cannot tell those apart. What can: **who is still able to add, and what happens to price when they do**.

**3.2 The last-15 reading at a band extreme is nearly automatic.**
Price is at the band *because* one side pushed for the last 15 minutes. 16 of 16 signals had the last-15 OI Flow on the
pushers' side at the trigger close [M]. A camera
that reads the same at almost every signal cannot score signals.

**3.3 "Balance" needs size next to it.**
- 21 Oct 11:05: last-15 balance +191 ("bulls dominate") on a net of +19 lakh, a quarter of the bear push before it
  (−76 lakh) [M]. Price went nowhere and the BUY was stopped.
- Over 522 rebuilt days, 54 % of last-15 balance readings are outside −100..+100, and 49 % of those sit on an amount
  under a quarter of that day's biggest 15 minutes [M]. The formula divides by the larger side only; when one side
  covers while the other writes it runs to ±200.
- Fix: show a true share (what each side did, out of everything both did — always 0–100) **and** the amount as a
  percent of the day's own biggest 15 minutes. Two numbers, never one.

**3.4 The since-open "speed" slows down by arithmetic.**
The day balance is a running total. A running total moves less every hour whatever the market does. Median 5-minute
change of the day balance: 6.1 in the first hour, 3.4 at 10–11, 1.9–2.0 from 12 to 15, over 522 days [M]. So "the speed
stalled" after midday is mostly the clock. That is exactly where the five false EXHAUSTING reads came from (A4, A5, A6,
B6, C4 — all 12:57 or later). Her own words describe a *rate* ("their speed got slow and eventually they stop
building"): measure the pushers' rate now against their own best rate today, not the change of a running total.

**3.5 The day anchor is poisoned by the open and by old legs.**
- 6 Nov: the first two minutes decided the order-flow day share for six hours [M].
- 28 Oct: the OI Flow day balance was still −31 at 12:15 while bulls had owned the tape for 90 minutes [M] (B4 lost).
- A since-open reading answers "who owns the day". It cannot also answer "is this push ending". Those need different
  anchors: the day (drop the first minutes, or start at the first 15-minute bar's close [I]), and **the push itself**
  (from the last VWAP cross or the last opposite band touch — structure, not a clock [I]).

**3.6 Cameras lead and lag — in a steady order.**
Minutes from the price extreme to each camera's 15-minute reading turning the fade's way [M]:

| Signal | Trigger close | Order flow 15-min | OI Flow 15-min | Write/unwind 15-min |
|---|---|---|---|---|
| A1 (won) | +13 | −5 (before the top) | +17 | +21 |
| A2 | +18 | +15 | +31 | +34 |
| A3 | +10 | +6 | +20 | none in 60 |
| A6 | +15 | already turned | +21 | +22 |
| B1 | +14 | +2 | +17 | not recorded |
| B3 (won) | +5 | +11 | +19 | +47 |
| B5 (won) | +6 | +21 | +24 | +25 |
| C1 | +6 | already turned | +14 | not recorded |
| C2 | +6 | +14 | +14 | not recorded |
| C3 | +5 | +2 | +45 | +56 |
| C4 | +4 | +10 | +8 | +19 |

Order flow turned before or with OI Flow in 10 of these 11 [M]; the writer counts came last every time they were
recorded. (B2 and B4 are left out: the pushers were behind on the day, so OI Flow was "already turned" before the
extreme. A4, A5 and B6 share an extreme with a neighbour.) **This order happened on losers too** — every bounce has it.
The order is how to *read* the meter, not a way to pick winners.

**3.7 Thirteen cameras are about four families.**
1. Option writers' inventory: OI Flow, write/unwind, walls, premium pressed, trapped side, concentration.
2. Aggressor flow in the future: delta, CVD, VPIN, tape aggressor, big prints.
3. Futures inventory: futures OI against price.
4. Price itself: stretch, the other indices.
`breadth.py`'s own header already warns about counting one fact three times. A count of cameras (option A or B)
would mostly count family 1.

**3.8 What I could not judge.** Expiry days, gap days as a class, and index sync: no such day or camera in this pass.
[I] Expiry day should be flagged and kept out of any test, as she already does. The opening 15 minutes: every
balance is tiny-denominator noise there (first-hour speed is three times the midday speed [M]).

**3.9 How the static-checklist failure repeats here.** The fuel-regime score shrank the morning turn winners because
early in the day there is little to read. A battle meter that scores "BALANCED / PUSHING / EXHAUSTING" from since-open
numbers has the same hole: at 09:48 on 21 Oct the meter said PUSHING (+48, rising) and the trade made +383.8. Any score
built this way sizes that trade down.

---

## 4. The coordinator's three questions

### 4.1 Among fades that fire into a push, what differs?

Checked at the trigger close, all [M]:

| Candidate | What the 16 show |
|---|---|
| (c) **Push size** — pushers' last-15 net against their best 15 min today | 50 % or more (9 signals: A1 A3 B1 B2 B3 B4 B5 C1 C3): **+310.8, all 3 winners**. Under 50 % (7: A2 A4 A5 A6 B6 C2 C4): **−298.4, no winner**, best single run 103. |
| (a) **How long the pushers have owned the day** (unbroken, on OI Flow) | 95 minutes or more (5: A4 A5 A6 C3 C4): −211.4, no winner, best single run 25. Winners: 30, 70 and 25 minutes. |
| (c)+(a) together | Strong push **and** owned under 95 min (8: A1 A3 B1 B2 B3 B4 B5 C1): +342.7, 3 winners. The other 8: −330.3, no winner. |
| (b) Order flow already turning at the trigger | A1 stands alone: 8 of the last 8 minutes against the pushers, CVD gave back 52 % of its day range. Every other signal: 0–25 % given back, winners (10 %, 0 %) and losers alike. It marked the best trade; it does not sort the rest. |
| (d) Had the other side ever led the day | 6 Nov: never, all four lost. But A1 (never, won), B1 (never, lost), B3 (never, won). Does not sort. |
| Fade number from this side today | Winners were no. 1, 2 and 3. Fades no. 4 and 5: four signals, all lost. Overlaps with (a). |

**Honest limits.** I chose these cuts after seeing 16 outcomes from 3 hand-picked days. They are a hypothesis. And
nothing I measured at the trigger separates **C1 (6 Nov 10:00, −55.9)** from **A1 and B3**: strong push, first fade,
early, pushers owning the day for 40 minutes. The only camera that differed was futures OI (rising with price on
6 Nov, falling with price on 21 Oct) — n = 2. First principles say some of this cannot be known at 10:00: the stop is
the judge, and the −56 is the price of the +384.

**What this says about skip and size, with no standing rule assumed.** On these days the weak-push fades and the
owned-day fades were the same thing the atlas called "fading a readable trend", and none paid. That is a first-principles
case for *smaller or none* there: no fresh trapped inventory, so no fuel. It is **not** a case for sizing down the
morning: the strong-push, early signals carried every point of profit, and the meter could not rank them.

### 4.2 Exhaustion after entry — is "flip in N minutes = hold, else cut" usable?

Measured from the trigger close, in the fade's direction: OI Flow net since the trigger as a percent of the push
that came before [M].

| Signal | +5 | +10 | +15 | +20 | Price vs entry at +15 | Alone |
|---|---|---|---|---|---|---|
| A1 | 49 % | 90 % | 133 % | 188 % | +53 | **+383.8** |
| B3 | 8 % | 3 % | 10 % | 32 % | +11 | **+178.7** |
| B5 | −7 % | −1 % | −11 % | −1 % | +12 | **+40.3** |
| B1 | 63 % | 128 % | 162 % | 106 % | −9 | −69.6 |
| B2 | −6 % | 56 % | 106 % | 135 % | +76 | −30.0 (best 133) |
| B6 | 4 % | 140 % | 150 % | 151 % | −8 | −28.0 |
| C2 | 24 % | 78 % | 98 % | 78 % | +37 | −51.0 (best 103) |
| C4 | 69 % | 119 % | 142 % | 181 % | −6 | −43.3 |
| C1 | 11 % | 29 % | 23 % | 9 % | −4 | −55.9 |
| A2 | −34 % | 5 % | 19 % | 23 % | +5 | −39.9 |
| A3 | 27 % | 29 % | 29 % | 22 % | −19 | −62.9 |
| B4 | −6 % | −24 % | −68 % | −55 % | −11 | −41.7 |
| A4, A5, A6, C3 | small or negative | | | | −6 to −58 | all lost |

- "Writers gave back half the push within 15 minutes": 7 signals (A1 A4 B1 B2 B6 C2 C4), +108.6 together, **1 winner**.
  Not flipped: 9 signals, −96.2 together, **2 of the 3 winners** (B3 and B5) [M].
- So the rule as worded would have **cut B3 (+178.7) at +15** — its writers had given back only 10 %.
- A fast, full flip is what a *rotation swing* looks like: B1, B6 and C4 flipped completely and then rotated straight
  back. B2 and C2 flipped and ran +133 and +103 before the plan's exit gave it back — their "loss" is an exit question,
  not an entry one.
- The opposite read — **the pushers come back with size** (net since trigger worse than −20 % of the push): A2, A4, A6,
  B4, C3 — 5 losers, 0 winners [M]. But three of those five were already stopped by then. Her tight stop already does
  this job.

**My read [I]:** in the first 20 minutes the stop is a better judge than the meter. Where the after-entry meter earns
its place is later: the hold through opposite signals (already passed on 33 days), and telling her *what kind* of win
she is in — a full fast flip is rotation (take it at VWAP / the band), a slow grind where pushers simply stop is the
day's turn (hold). A1 was both fast and huge; B3 was the slow kind. Two cases. To be tested, not believed.

### 4.3 What combination makes sense — the relay

Order seen on the two days with a clean turn:

- **21 Oct top.** 09:35 price high. Order flow had turned 5 minutes *before* it (sellers hitting into the high,
  8 straight negative minutes). 09:48 trigger closes — OI Flow still says bulls +84 and rising. 09:52–09:55 OI Flow
  turns (15–17 min after the high). 09:56 writer counts read the fade's way (21 min; 09:56 is also the day's first recorded frame). By 10:05 the last-15 OI balance is −155 [M].
- **28 Oct low.** 10:22 price low. 10:27 trigger closes — every camera still says bears. 10:33 order flow turns
  (11 min). 10:41 OI Flow turns (19 min). 11:09 writer counts turn (47 min). Price +29 at 30 minutes, +178.7 by the end [M].

So: **order flow first, then OI Flow, then the writers at the walls. Futures OI tells what the push was made of.**

---

## 5. Her open question: A, B or C?

**None of the three. A vote of any kind fails, because the cameras are supposed to disagree at a turn.**

- **A (count equally)** counts the option-writer family five times and the dead cameras (concentration, walls,
  aggressor) as real votes.
- **B (her weights)** is better, but still averages. On 6 Nov it would average OI Flow "bulls 68–77 %" with order flow
  "sellers 54–59 %" into "about balanced → fades are fine". Four fades, four losses [M].
- **C (OI Flow decides)** gets 6 Nov right and 21 Oct 09:48 wrong (OI Flow said PUSHING on the best trade of the three
  days) [M].

**D — a relay. One job per family, in the order they speak:**

| Moment | Question | Camera with the job | The others |
|---|---|---|---|
| All day | Who owns the day, and for how long? | OI Flow day share + minutes the lead is unbroken | futures OI vs price as the witness |
| At the band | Was fuel made? | Push size: OI Flow last-15 amount against the pushers' best today | futures OI: fresh positions or covering |
| At the trigger | Has the first camera turned? | Order flow (Dext): minutes against the pushers, CVD given back | — |
| 5–30 min after | Did the writers answer? | OI Flow amount since the trigger, as % of the push | write/unwind counts confirm last |
| Rest of the trade | Is anyone giving up on my side? | OI Flow rate for *her* side against its own best | order flow |

Disagreement is shown, never averaged: "order flow turned, writers not yet" is the normal state at a good trigger.
Her instinct "most important is order flow and OI" is right — they are the two families that carry information. The
correction is that they speak at different times, so they cannot be added.

---

## 6. How to take it forward

### 6.1 Definitions to fix before any test [I]

| Reading | Definition |
|---|---|
| Share | what one side did ÷ what both sides did, strike by strike, 0–100. Never the ±200 formula. |
| Size | the window's net amount ÷ the day's biggest 15-minute amount so far. Shown next to every share. |
| Rate (her "speed") | the pushers' last-15 amount ÷ their own best 15 minutes today. Not the change of a running total. |
| Day lead | share since the first 15-minute bar closed (keeps the opening prints out), plus minutes unbroken. |
| Push anchor | from the last VWAP cross or opposite band touch — structure, not a clock. |
| After-entry answer | net amount since the trigger close ÷ the push's amount. |
| Order flow | not a since-open share. Minutes against the pushers, CVD given back as % of day range, and effort per point (the one flow read that survived the oi-lab audit). |

### 6.2 Testing without fooling ourselves

- **Step 1 — two years, OI Flow only.** Push size (% of peak) and minutes-owned need nothing but the rebuilt minute OI.
  That is 499 sessions and about 1,268 plan trades [M, fuel-regime README], split in two halves, the three days above
  left out. Write the bar first, in her words, before a number is read — same discipline as the fuel-regime test.
  One question only: *do weak-push and owned-day fades lose in both halves, and do the fat winners stay in the
  strong-push group?* Judge on best-run (MFE) as well as points, because B2 and C2 show the exit hiding a good entry.
- **Step 2 — the recorded days (33 with tape) for the order-flow and after-entry reads.** Too few for a rule; enough to
  kill one. Fix the "fast flip = rotation, slow stop = turn" wording first, then count.
- **Step 3 — forward log.** Write the relay table at every trigger close and at +5/+10/+15/+20, display only, and let
  30 sessions speak.
- Not before step 1: no score, no size change, no skip.
- This needs her word: `CLAUDE.md` rule 2 is a stop rule on new backtests. Step 1 is one pre-registered question, not
  a search.

### 6.3 What the live display should show her [I]

One light-mode table, one row per job, numbers and a state word, nothing averaged:

```
BATTLE  NIFTY  10:27   SELL-side pushers: BEARS
DAY      bears own it   73-27   unbroken 70 min   (other side led: never)
PUSH     STRONG         74% of bears' best 15 min      fut OI +52k with price -22  (fresh shorts)
TURN     order flow     6 of last 8 min against bears  CVD back 10%
ANSWER   waiting        writers +0% of the push   (usually 15-20 min after the extreme)
```

- Every share has its size beside it. A share on a small amount is greyed.
- After entry the ANSWER row counts up: `+5 8% · +10 3% · +15 10% · +20 32%`, and a second line when the pushers come
  back with size.
- A missing camera says why ("writer counts: not recorded before 09:56"), never a zero.
- Drop from the meter: tape aggressor (wrong), concentration and walls advancing/retreating (flat), VPIN buy share
  (it is the delta again). Keep them on their own screens.

---

## 7. Could not check

- Index sync, big prints: not measured in this pass (reasons in 2.3).
- Frame cameras for A1, C1, C2 and 28 Oct morning writer counts: not on the record.
- Expiry-day and gap-day behaviour: no such day among the three.
- Any day after 9 Nov for OI Flow: the rebuilt minute OI ends 9 Nov [M].
- Whether any of section 4.1 holds outside these 16 signals: not tested, on purpose.
