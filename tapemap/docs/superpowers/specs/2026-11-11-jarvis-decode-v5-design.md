# Jarvis decode v5: NIFTY futures, redesigned from the ground up

**Date:** 2026-11-11 · **Revision 2** (same evening) · **Status:** DRAFT for Mary's signature. Nothing is built. No code, rule or registration was changed.
**Replaces (when signed and built):** `2026-11-06-jarvis-market-state-design.md` and the leg test in `legs.py`.
**Scope:** NIFTY futures only. SENSEX and BANKNIFTY stay on today's logic until this is proven.

**What revision 2 changed, and why.** Revision 1 left most order-flow reads out, citing the research "dead" list. Mary's answer: "they work … the tool is not able to decode it properly … understand the context and overall market structure". Checked the same evening, she is right on both counts:
- **The data was wrong.** Every verdict on those reads was measured on our own delta, built from a 1-second book snapshot in which 61% of volume is never matched to a trade (`oi-lab/flow/AUDIT.md`). Against Dext that delta has come out with the opposite sign for a whole day's CVD (27 Oct: ours −7,036 lots, Dext +1,568, GoCharting +5,918) and on 11 Nov it reversed the bar that broke the range (ours +2,193, Dext −1,684).
- **The context was missing.** Her footprint decoder already emits these reads (136 events on NIFTY on 11 Nov) but each one fires alone, with no idea whether the market is in a range, a break or a trend.

So revision 2 rebuilds the order-flow layer (§5, §5A, §6): Dext is the source, CVD is read as a second tape, and her decoder's events are read through the market structure.

---

## 0. The plan in one screen

| | Today | v5 |
|---|---|---|
| What decides the word | An 80-point leg, a 45-minute efficiency window, a give-back fraction | Market structure: the box, the break, the push, and the fight at the level |
| The yardstick | Raw points; bands recomputed on 1-min bars | Her own 3-min VWAP bands and her noise unit (0.25U), frozen at the event |
| When a trend ends | Half of the leg given back | Price trades back through the origin of the last push (her HOLD v2 line, §1m) |
| Order flow | Our own delta from a 1-second book; her decoder's events unread | Dext's footprint; CVD as a second tape; her decoder's events read in context |
| Evidence | 8 pieces, 5 of them the same option-chain stream | 4 independent families, each counted once |
| Option order flow | Not read | Its own family: answers "real buying or covering?" |
| Verdicts on screen | Five (word, action, day type, READ, DECODE) | One |
| Word changes | Every minute the count moves (22 in 100 min on 11 Nov) | Only on a structural event |
| Numbers | 30+, most guessed or fitted on the same ten days | Signed by her, her decoder's own, or a rank against history. One table (§12) |

---

## 1. What is wrong today, by origin

| Rule in Jarvis today | Number | Where it came from |
|---|---|---|
| Efficiency filter (forces RANGE) | 45 min, 0.3, 2 VWAP crosses | Written into the 6 Nov spec with no derivation. Never tested. 0.3 and 2 are not even in the spec |
| Trend flips | half of the leg back | A guess. It was the October study's own definition of "reversal", and the study was then graded against it |
| PALAT? warning | 0.35 of the leg back | Read off ten October days, after the fact, and judged on the same days |
| A leg counts as TREND | 100 pts before 10:00, 80 after, 1.5σ | 100 and 1.5σ fitted on those ten days. 80 is a guess |
| A swing counts | 40 pts or 2U | 40 is a guess. 2U fitted on 30 Oct alone |
| A pivot counts | max(50 pts, 0.5 × 30-min σ) | From panel research. Untested |
| Writers "running" | 10 lakh in 3 min | Fitted on 29 Oct alone |
| RANGE inside the writers' box | 1 strike step | Fitted on 4 Nov alone |
| Volatility state | 1.5×, 0.67×, 15 min, 0.3, 0.5 | All guesses |
| Action word | WITH ≥ AGAINST + 2, two 3-min closes | Anti-flicker guess. Never outcome-tested |
| Day type CHOP | 4 VWAP crosses or 3 flips, whole day | Signed §1o, but it never decays, so a choppy morning labels a trending afternoon |

**Four structural faults, beyond the numbers:**
1. The word is price-only. The 3-min bar it reads is built with volume 0 and OI empty.
2. There are three swing engines (`reader.py`, `legs.py`, the `decode.py` zigzag) and three VWAP computations (3-min canonical, Jarvis's own 1-min, a 5-min port).
3. Nothing arbitrates. The market word, the action word and the day type are computed separately and all printed.
4. **The order flow underneath is our own book delta.** `reader.py` (legs, WHO, effort), `effort.py`, `confluence.py` (the FLOW leg of her FADE), `fold.py`, `daytype.py`, `vpin.py`, the `rank.py` delta tables and HOLD v2's PUSH all take their delta from it. Per bar it usually agrees in sign with Dext (roughly 8 bars in 10 on the days the evening parity ran), but it fails on the big bars, and the big bars are the ones that decide CVD and the trade.

**What has real evidence behind it (keep):** the §1d walls; the push-and-answer handshake (8 days); her zone as a location; the causal build with "could not check" never shown as zero.

---

## 2. What "10 out of 10" means here

No decoder knows the next candle. What can be made 10/10 is the *reading*: always on time at a structural event, never self-contradicting, never silent about what it cannot see.

| # | Criterion | How it is checked |
|---|---|---|
| 1 | One verdict. Zero contradictions on the screen | By construction: one arbiter (§8). Evening sheet counts contradictions; must be 0 |
| 2 | Says BREAK in the same minute price leaves the box | By construction (§7). Evening sheet prints lateness in bars |
| 3 | Every word carries the price that ends it, taken from structure | No fraction, no clock, in any line |
| 4 | The word changes only on a structural event | Word changes per day = structural events per day |
| 5 | The same machine reads every kind of day | 14 scenario fixtures pass (§9, §13) |
| 6 | Evidence from independent families, each counted once | §5 |
| 7 | No guessed or fitted number | Every constant is in §12 with its origin |
| 8 | Honest blindness, and replay equals live | A live verdict is written once and never rewritten by backfill |
| 9 | Her bands and her footprint are the rulers, same numbers as her screens | One VWAP source (3-min); one flow source (Dext) |
| 10 | Scored every evening on forward days | Counts and moves in σ; never a rate |

**Honest limit:** the score is earned on forward sessions, not claimed today. Some stretches (a news spike, the last hour of expiry) will be labelled "low readability" rather than called well.

---

## 3. Five design principles

1. **Structure gives the context; flow is read inside it.** Price structure names the state. An order-flow event means nothing alone: absorption at a range edge defends the edge, the same absorption at a trend's new extreme warns of a turn, and in the middle of a box it is noise.
2. **The market supplies every line.** A trend's line is where its last push began. A range's lines are its own rejected edges. No fraction of a leg, no minutes on a clock.
3. **Her rulers only.** Distances are in her band σ and her noise unit U. Flow is Dext's, the footprint on her screen. Sizes ("big", "fast") are ranks against the same clock time on prior days, never fixed lots or lakhs.
4. **One stream, one vote.** Five option-chain reads are one family, not five voters.
5. **A word, once said, stands until its named event.** Evidence updates the grade under it; it does not flip the word each minute.

Her standing rules are kept as they are: the zone is a location, not a trigger (§1b); no gate on a candle close; display only, no order path; no rates.

---

## 4. The ruler

| Thing | One source | Note |
|---|---|---|
| VWAP and bands ±1, ±2, ±3σ | `contract_bars._Vwap` through `bands_on`, 3-min futures bars (§1r) | Jarvis stops recomputing its own on 1-min bars. Same numbers as her chart |
| Location word | From z = (price − VWAP) ÷ σ | VALUE (inside ±1σ) · EDGE (1–2σ) · ZONE (2–3σ, her zone) · BEYOND (past 3σ) |
| Price noise unit | U, as HOLD v2 uses it; margin 0.25U (§1m, signed) | "Beyond a level" always means beyond by 0.25U |
| Flow noise unit | D = today's running median of the absolute bar delta (earlier bars only) | The delta twin of U. A CVD swing is measured in D exactly as a price swing is measured in U |
| Frozen ruler | VWAP, σ, U and D are frozen when an episode starts | A fight is measured with the ruler it began with |
| Swings | `reader.py`'s leg engine, the only one | `legs.py`'s leg test and the `decode.py` zigzag stop feeding the state |
| Order flow | Dext's footprint: closed 1-min candles with buy and sell at each price | Folded to her 5-min footprint bars for the decoder and to 3-min for the fight. `ux_` no longer feeds any read (§5A) |
| Levels (futures, with spot beside) | `levels.py` + `jarvis._prior` | PDH, PDL, PDC, PWH, PWL, OPEN, CPR, pPOC, pVAH, pVAL, CE wall, PE wall, max pain, the day's high and low, today's box edges and push origins |
| Before 09:25 | Bands are still forming | Location says "bands forming" and measures to prior-day levels. Her zone anchors at 09:25, as today |

---

## 5. The evidence: four families, one vote each

Each family answers one question about the current state's side and returns WITH · AGAINST · FLAT (checked, takes no side) · BLIND (could not check).

| Family | Data stream | The question | The read that votes | Source |
|---|---|---|---|---|
| **Futures flow** | Dext footprint | Is the aggression getting paid? | The CVD read at the current fight: PAID · ABSORBED · THIN · PRESSURE (§5A.2), backed by her decoder's confirmed events at that place (§5A.3) | Dext, the decoder |
| **Futures positions** | Dext delta with futures OI | New positions, or closing? | The quadrant on the bars of the current push: new longs · short covering · new shorts · long liquidation (§5A.4) | Dext + Upstox OI |
| **Writers** | Option chain OI, ATM ±7 | Is the wall defending or leaving? | The §1d front at the wall in the way: BUILDING · STALLED · UNWINDING, with the handshake answer to the last push | `fronts.py`, `handshake.py` |
| **Option flow** | Dext option footprints, ATM ±3 | Real buying, or covering? | WHO at the cap and the floor (WRITE · BUY · COVER · DUMP), FIRM labels only | `optflow/optladder.py` |

**Context, shown beside, never votes:** the other two indices (`xindex.py`), VIX and the volatility rank, expected move and range used, THE READ (§1l), the One-Sided Meter (§1o).

**The option-flow fence (unchanged).** Option flow moves in the same 3-min bar as futures and reads 2–4 minutes behind, so it is never a timing signal. It can turn the grade to "warn" and can never change the state word. Its aggressor side was called "not validated" because it disagreed with our own quote-based check; after tonight that check is the suspect, not Dext, and phase 5 re-does it.

---

## 5A. Order flow, rebuilt

### 5A.1 The source

- **Dext is the one order-flow source for futures.** It is the footprint on her screen and the exchange's own buy/sell split.
- **`ux_` (our ladder from the Upstox book) feeds no read.** It stays as a depth recorder and as the evening parity check.
- **When Dext is missing, the flow families read BLIND.** They do not fall back to `ux_`.
- **CVD is read by its shape, not its level.** Even Dext and GoCharting, two exchange-level feeds, differ in CVD size (29 Oct: +2,314 against +4,974 lots). Direction, swings and breaks are robust; an absolute number across days is not.
- **Every delta-based table is rebuilt on footprint data:** the `rank.py` delta references and HOLD v2's PUSH size rank. 23 full footprint days exist (Sep–Nov).
- **The newest bar waits for Dext.** Today the newest 5-min bar is filled from our book until Dext's arrives a minute or two later. On 11 Nov that put a wrong-signed bar into her four-piece alert twice (13:35 read +76, Dext −135; 13:40 read +174, Dext −183), and a piece that joins stays joined. In v5 a flow read is BLIND for that minute or two, never guessed.

**What Dext gives (checked 11 Nov against the extension's notes and the day's files):**

| | What | Status |
|---|---|---|
| Footprint | 1-minute candles with buy and sell volume at every traded price (0.10 tick), any instrument, from 09:15 | **Taken:** NIFTY futures, about 33 NIFTY and 45 SENSEX option contracts |
| Price bars with OI | 1-minute open, high, low, close, volume and OI for a chart | **Taken** for the futures and any open chart |
| History | The same footprint for past days on request (the extension saw 10 to 23 sessions come back) | **Not used yet.** Can fill the 11 incomplete footprint days and rebuild the rank tables |
| Other instruments | BANKNIFTY futures, HDFC Bank, Reliance, ICICI Bank, anything Dext charts | **Not taken.** This is the real order flow for a heavyweight-lead read |
| Dext's option chain | Per strike: LTP, average traded price, volume, OI and OI change, IV, greeks, bid and ask with their quantities, a build-up label; plus max pain, OI support and resistance | **Not taken by the desktop bridge** (only the old Chrome extension read it). Average traded price is what a "who is trapped at this strike" read needs |
| Per-option OI by minute | From the price-bar call on an option chart | **Taken only for charts she has open** |
| Dext's own VWAP bands and CVD | Shown in the chart's legend text | **Not taken.** Useful as a daily check that our numbers match her screen |
| Stacked imbalances, POC, VAH / VAL per candle, bar statistics | Drawn by Dext on its canvas from the same 1-minute ladder | **Computed on our side** from the ladder (the decoder's DHER and KHULA; `prints.py` for POC and value area). To match her screen exactly we need her Dext settings: imbalance ratio, stack count, value-area percent, row size |
| Tick-by-tick trades | Individual trades, trade count, trade size | **Not available.** They travel on a binary socket inside the app. So a big print cannot be split into one large hand or many small ones, and nothing is known inside a minute |

Bar-statistics rows that would add something only if Dext offers them from its tick stream: number of trades, average trade size, the bar's maximum and minimum delta, large-trade volume. Everything else in that strip (volume, delta, cumulative delta, delta percent) we already compute. Reading the strip off the canvas would need a small probe first; it is not built.

### 5A.2 CVD as a second tape

CVD has a structure of its own: highs, lows, a range, breaks. The read is always the comparison with price.

**Chapter CVD.** CVD is re-zeroed when a chapter starts, so the screen can say "net −3,500 lots since this range began" instead of a session number that carries the morning with it.

**At every new swing high (mirror at lows), price against CVD:**

| Price swing high | CVD at it | Name | What it means |
|---|---|---|---|
| Higher | Higher | **PAID** | Buyers are aggressive and winning |
| Higher | Lower | **THIN** | Price rose without buyers: sellers stepped back or shorts covered. Fragile |
| Lower or equal | Higher | **ABSORBED** | Buyers were aggressive and got nothing: passive sellers sit above |
| Lower | Lower | **SELLERS LEAD** | Confirms the other side |

**The CVD box.** Inside a RANGE chapter CVD has its own high and low.

| Price | CVD | Name | What it means |
|---|---|---|---|
| Breaks its box | Breaks its box, same side | **PAID break** | Real initiative |
| Breaks its box | Still inside its box | **UNPAID break** | Price left without aggression behind it. Stop run until proven otherwise |
| Still inside | Breaks its box | **PRESSURE** | One side is aggressive and being absorbed. The range is loading |

**Pressure names both outcomes, not a prediction.** While CVD trends and price stays boxed, the screen says who is aggressive, who is absorbing, and how many lots: "sellers aggressive, −3,500 lots absorbed; if the floor goes the absorbing longs are trapped; if the top goes the shorts are". It leans only when the price swings agree (lower highs with a falling CVD, or higher lows with a rising one).

**Pullback quality inside a trend.** A counter-swing in price with no CVD swing of its own (measured in D) is a **PAUSE**: the trend side stopped pushing, nobody pushed back. A counter-swing that carries its own CVD swing is **OPPOSED**: someone is pushing back.

### 5A.3 Her decoder's events, read in context

The decoder that runs on her footprint already defines these events, each with a place, a confirm state (BAAKI → CONFIRMED or FAILED) and an OI confirm. v5 changes none of those definitions. It only decides, from the market state and the place, **whether an event counts and what it means**.

| Event (decoder name) | What it is | NIFTY, 11 Nov |
|---|---|---|
| BADA PRINT (E1) | A big single-price print, with its side and OI confirm | 21 |
| PEHAL (E2) | Initiative: aggressive buying or selling that moved price | 35 |
| DABAAV (E3) | Effort without result: heavy one-sided volume, price did not go | 8 |
| DHER (E4) | Stacked imbalances | 10 |
| KHULA (E5) | Unfinished auction at a high or low | 37 |
| THAKAAN (E6) | Exhaustion: the extreme rows are thin | 22 |
| CVD ulta (E7) | CVD divergence at a new extreme | 3 |

136 events in one day, each fired alone. On 11 Nov the decoder printed "sellers exhausted" on the very bar that broke the range floor. In context that bar was a break, where a thin extreme is a vacuum, not exhaustion. That is the gap this section closes.

**The grammar: the same event, by state and place.**

| Event | RANGE, at a box edge or in her zone | RANGE, mid-box | BREAK, at or through the edge | TREND, at a new extreme | TREND, in a pullback |
|---|---|---|---|---|---|
| PEHAL | Away from the edge: rejection has begun. Into the edge: a test is coming | Rotation. Not counted | Through the edge: the break is being paid | A trend push | Against the trend: a first counter-push. A second one is the drive route (§7) |
| DABAAV | Against the approach: the edge is defended. Supports the fade | Not counted | Just beyond the edge, against the break: the break is being absorbed, may fail | With-trend effort absorbed: TURN? | Counter-trend effort absorbed: the pullback is failing, trend intact |
| THAKAAN | The approach is tired: the edge likely holds | Not counted | On the break bar itself: not counted (a vacuum, not tiredness) | TURN? | The pullback is tired: the pause is ending |
| DHER | Against the approach: defenders are aggressive | Not counted | In the break bar: initiative. A later trade back through the stack is a FAILED STACK: breakers trapped | The push is paid; the stack becomes the pullback level | Not counted |
| KHULA | That edge is likely to be tested again | Not counted | At the break's far extreme: likely revisited, the move is not done | The extreme is not finished: argues against TURN? | The pullback may extend |
| CVD ulta | Supports the fade | Not counted | On the break bar: not counted | TURN? | Not counted |
| BADA PRINT | Whose side, and did OI confirm | Shown, not counted | Who is behind the break | Absorbing or initiating: which side, and did price move | Shown, not counted |

Rules for the table:
- An event counts only when the decoder's own state is CONFIRMED. BAAKI is shown as pending.
- "At" a place means within 0.25U of the level, with the ruler frozen at the fight's start.
- This grammar is general auction logic. It was not drawn from 11 Nov, and every cell has the status **unproven on tick data** until §13's re-check and the forward sheets say otherwise.
- The decoder speaks in 5-minute bars (her footprint chart) and the structure in 3-minute bars (her band chart). An event attaches to a fight by time and price, so the two clocks do not need to match.

### 5A.4 Delta and OI in the same bar

| Aggressor (Dext) | Futures OI | Read |
|---|---|---|
| Sellers | Up | New shorts |
| Buyers | Down | Short covering |
| Buyers | Up | New longs |
| Sellers | Down | Long liquidation |

The decoder already attaches this to its big events ("naye short", OI confirm). v5 reads it on the bars of the current push or fight. It is what separates a break fed by new positions from a bounce that is only covering.

---

## 6. The fight at a level

Her idea (NOTEPAD A265), and the engine of v5. Every time price reaches a level from §4, one **episode** opens:

| Step | Question | Answered by |
|---|---|---|
| 1. TEST | Did price reach the level (within 0.25U)? | Price |
| 2. EFFORT | Was the push into it paid, absorbed or thin? | CVD against price (§5A.2) and the decoder's events at that place (§5A.3) |
| 3. RESULT | **Held** (price back off the level) or **Taken** (traded beyond by 0.25U)? | Price |
| 4. WHO IS LEFT | Who is trapped, and is the winner still there? | Delta with OI (§5A.4), writers, option flow |

One episode gives one line, for example: `box floor 25,371f · TAKEN · PAID break · new shorts · put writers leaving`.

- Episodes are the only source of "what changed" on the panel.
- A result (Held or Taken) is a price fact. It needs no candle close.
- Episodes are logged forward to `data/fight/` with the frozen ruler and the state they happened in.

---

## 7. The state machine: the day as chapters

The day is a chain of **chapters**. A chapter starts at the open and after every trend ends. Each chapter has its own counters and its own CVD zero.

### States

| State | Meaning in trader words | Lean |
|---|---|---|
| START | New chapter; no structure yet | none |
| RANGE | A box: one rejected high, one rejected low | none, unless PRESSURE agrees with the price swings |
| BREAK ▲/▼ | Price is outside the box. Not yet accepted, not yet failed | the break side |
| TREND ▲/▼ · running | Accepted; making new extremes | the trend side |
| TREND · pause | One counter-swing inside the trend; line intact | unchanged |
| TREND · base | A small box inside the trend; line intact | unchanged |
| TURN? | The trend's line is intact but a named warning is on | unchanged, action tightens |

### Transitions (every one is a price event)

| From → To | The event | The line it sets ("wrong if") |
|---|---|---|
| START → RANGE | The swing engine has one high and one low, each rejected once | The two box edges |
| START → TREND (a drive) | A push, then a second push to a new extreme, without price trading back through the first push's origin | Origin of the last push ∓ 0.25U |
| RANGE → BREAK | Price trades beyond a box edge by 0.25U | The broken edge. Back inside = failed |
| BREAK → TREND | Either the first swing after the break forms outside the box (the retest held), or a second push extends the break | Origin of the last push ∓ 0.25U |
| BREAK → RANGE (failed break) | Price trades back inside the edge by 0.25U | The box grows to the failed extreme; the breakers are named as trapped |
| TREND running → pause | A counter-swing begins | unchanged |
| pause → running | A new extreme | Trails to the new push's origin |
| pause → base | A second swing forms without a new extreme and without taking the line | unchanged; the base's own edges are shown |
| any TREND → TURN? | A named warning (below), or the base breaks against the trend | unchanged |
| TURN? → TREND | A new extreme | Trails |
| any TREND → START (trend ended) | Price trades through the line | New chapter. No opposite trend is named until the machine earns it the same way |

Flow never moves the state. It grades it:
- A **BREAK** is shown PAID or UNPAID (§5A.2).
- A **pause** is shown PAUSE or OPPOSED.
- A **bounce after a trend** is shown "covering" or "new buying" (§5A.4). The trend's line decides whether the trend is over.

### Warnings that can raise TURN? (each is named on screen)

| Warning | Family |
|---|---|
| A new extreme that reads ABSORBED or THIN | Futures flow |
| A confirmed DABAAV, THAKAAN or CVD ulta at the new extreme | Futures flow |
| An OPPOSED pullback | Futures flow |
| The move is covering or liquidation only | Futures positions |
| The front that was building with the trend flips to UNWINDING with price 0.25U on its losing side | Writers (HOLD v2 "gave up", §1m) |
| A push against the trend that the wall does not answer | Writers (handshake) |
| The base breaks against the trend | Structure |

A warning only tightens the action. If the trend makes a new extreme the warning clears. The evening sheet counts how often each warning was followed by the trend ending, so a warning that cries wolf is seen and can be dropped on her word.

---

## 8. The verdict: one arbiter

| State | Location | Grade | Action shown | Her setup that is legal |
|---|---|---|---|---|
| START | any | — | WAIT · no structure yet | none |
| RANGE | VALUE or EDGE | — | NO TRADE · middle of the box | none |
| RANGE | ZONE (2–3σ) | Edge defended (flow) and writers at the band holding | FADE · target VWAP, then the next band | FADE (§1i: zone + OI + flow), FADE-D (§1n) |
| RANGE | ZONE | Band expanding and writers running, or the approach is PAID | NO FADE | none |
| RANGE | any | PRESSURE with price swings agreeing | LEAN with the aggressor · wait for the break | none |
| BREAK | outside the box | PAID, not AGAINST | WITH THE BREAK · enter on the retest, not the chase | RIDE (§1j) on the retest |
| BREAK | outside the box | UNPAID, or AGAINST from positions or writers | WATCH · may fail back inside | none |
| TREND running | any | no warning | HOLD · with trend only; pullback to VWAP, 1σ or the last stack is the entry | RIDE (§1j) |
| TREND pause / base | any | PAUSE | HOLD · pause is not a top | RIDE on the hold |
| TURN? | any | the named warning | TIGHTEN to the line · no new trade with the trend | none |
| Trend ended | any | — | OUT · new chapter | none |

- The screen shows: **state + action**, **the line**, **the room**, **four family rows**, **the chapter strip**, **the last four episodes**. This is the panel in `docs/jarvis-panel/`.
- The agreement count stays, now out of 4, with FLAT and BLIND shown apart.
- Her FADE needs zone, OI and flow together (§1i). In v5 the flow leg is "the edge is defended": a confirmed DABAAV, THAKAAN or CVD ulta at the band, read from Dext.
- Late-trend honesty: her atlas found the first-hour trend call carried the day on 9 of 11 days and later calls on 1 of 9 (25 days, descriptive). A TREND that begins after 10:00 is shown with that count beside it.
- After 15:00 the action reads "her no-new-trade time" beside the state (display only).

### 8A. What stays exactly as it is: the zone machine and her four pieces

The Trade tab's zone signal and its four-piece alert (A116: zone touched · thakan / roka mark · writers on her side · delta flip) are not replaced. v5 adds one thing to them: the market state they fired in.

| Her piece | In v5's words | Change |
|---|---|---|
| zone: d2 / u2 touched | Location = ZONE | none |
| thakan / roka: her footprint's exhaustion or absorption mark | The edge is defended (§5A.3) | none |
| PE / CE likh rahe: writers lead on her side | Writers family WITH | none |
| Δ flip | Futures flow turns her way | Read from Dext only; the newest bar waits for Dext |
| (new) | The state: RANGE, BREAK or TREND, and whether the approach was PAID | Shown beside the count. A fade into a PAID break or a running trend reads "NO FADE" |

**The reference case, 11 Nov (one day; a description, not a rule):**
- **09:48 SELL** (touch of u2 at 25,459f, then a 3-min close under that candle's low; entry 25,433f). The day's high was 25,467f. After the entry price went 16 points against, reached VWAP in about 7 minutes, and ended the day 270 points lower. Pieces at the time: buyers' exhaustion marked at the high, sellers' absorption at 25,425f, delta +438 then −250 lots on Dext, futures OI rising as sellers hit. v5 reads the same place as RANGE · ZONE · ABSORBED · new shorts, so the signal stays, with its context named. Nothing announced it live because the server started at 10:01.
- **12:55 BUY, 4 of 4**, and **13:20 BUY, 1 of 4**, both fired into the fall and both were stopped. The four pieces were true as facts. What was missing was that price had left a two-hour box 45 minutes earlier with CVD breaking beside it. v5 shows both as "zone touched · NO FADE".
- **The cost, stated:** v5 would also have refused the 13:55–14:05 buys, which caught a 90 to 120 point covering bounce before the market made new lows.

---

## 9. Every kind of market

| # | Market | What v5 says |
|---|---|---|
| 1 | Open drive, one way from the bell | START → TREND by the drive route, pushes PAID, inside the first hour |
| 2 | Gap and fade (open test, rejected) | START; the probe past PDH/PDL is an episode that reads HELD, often ABSORBED; first box forms |
| 3 | Balanced, rotating day | RANGE all day; CVD inside its own box; fades legal only in the zone with the edge defended and writers holding |
| 4 | Long range, then a late break | RANGE, often with PRESSURE named beforehand → BREAK in the minute, graded PAID or UNPAID → TREND on the retest or the second push |
| 5 | Trend, pause, continuation | TREND running → pause (PAUSE) → running; the line trails each push |
| 6 | Trend, then a V-turn | TURN? on a named warning → trend ends at the line → START → TREND the other way by the drive route, only if those pushes are new positions and not just covering |
| 7 | Two-stage trend | TREND running → base → running; one chapter |
| 8 | Failed break (look above and fail) | BREAK, usually UNPAID → RANGE (failed), breakers named as trapped, box grows |
| 9 | Slow grind, no pullbacks, thin flow | BREAK "outside, not yet accepted", highs or lows read THIN, line at the edge, action "no fades" |
| 10 | News spike | A bar whose range ranks above the 99th percentile for that clock time is marked SHOCK; readability "low" until the next episode resolves |
| 11 | Expiry day (0 DTE) | Same machine. Writers' OI is compared with neighbouring strikes, not with zero; option flow marked "0 DTE, noisy" [I] |
| 12 | Gap outside the prior range | Location measures to prior-day levels until 09:25; then her bands |
| 13 | Band walk (trend hugging 2σ) | TREND; location ZONE or BEYOND; the fade row reads NO FADE while the approach is PAID |
| 14 | Blind or late start | Structure rebuilt exactly from 09:15 bars. Dext can resend the day's candles as a history batch, so CVD should rebuild too (to be confirmed in phase 1). A family with no data says BLIND with its reason |

Rollover week: futures OI is summed across both months. Lunch drift is not a state; it shows as a low volatility rank.

---

## 10. Every piece in the tape: where it goes

**Drives the state:** `reader.py` swings · 3-min bands (`contract_bars`, `zone3.py`) · `levels.py` and `jarvis._prior` · HOLD v2's PUSH and 0.25U (`hold2.py`, §1m), with PUSH's size rank re-measured on Dext delta.

**Order flow (futures flow and futures positions families):** Dext footprint (`data/dext/`, `tape_NIFTY`) · the decoder's events E1–E7 with their confirm states (`data/decoder/`) · CVD structure (new, §5A.2) · delta with OI (§5A.4) · `prints.py` for the developing POC and value area.

**Writers and option flow:** `fronts.py`, `handshake.py`, `sides.py`, writers ±7, `optflow/optladder.py`.

**Context beside the call:** trapped inventory as "fuel size" (`chainside.py`, `trapped_inventory.py`), `xindex.py`, `vix_log.py`, `trademap.py` EM, `read.py` (§1l), `onesided.py` (§1o), `sensex_flow.py`.

**Must be re-pointed to Dext before they are trusted (they read our book delta today):** `reader.py` (WHO, effort), `effort.py`, `confluence.py` (the FLOW leg of FADE), `fold.py`, `daytype.py`, `vpin.py`, the `rank.py` delta tables.

**Recorder only:** `ux_` ladder, `book_log.py` (depth), the evening parity report.

**Shadow, logged on each episode, no effect:** `senses` sweep / absorption / pull, `absorption.py`, `sweep.py`, `pools.py` (these read our 5-level, 1-second book, which cannot be checked against anything better), fast VPIN, `trap.py`, `sequence.py`, `dwell.py`, and the option-flow candidates (premium not following, implied delta, trapped strikes, §1s R1–R4).

**Still out. Killed on price or OI data, which were not wrong:** 15-min ORB, gap-fade, selling any upper band as a rule, PCR level, OI speed at extremes, coil → blast, a fixed-point leg at the open, the half-leg exit.

**No longer "dead". Set aside until re-checked on Dext, in context:** delta and CVD divergence, absorption, exhaustion, stacked imbalances, unfinished auctions, effort per point, sign persistence, tape climax, "delta not following".

---

## 11. What gets deleted when v5 is live

- `mstate.py`: the efficiency filter, the HH/HL confirmation rule, the pivot rule, the volatility gauges.
- `legs.py`: the TREND-leg test, the 0.35 and half lines.
- `jarvis.py`: the 8-piece count, the action-word rule, "RANGE inside the writers' box", the day-type text on the card, the second exit line.
- `palat.py` (already unused).
- §1o stays registered and untouched; it moves from the card to context.

Old and new run side by side first (§13). Deletion is on her word.

---

## 12. Every number, and where it comes from

| Number | Used for | Origin |
|---|---|---|
| ±1, ±2, ±3σ on 3-min bars | Location; her zone | Her method, §1b / §1r, signed |
| 0.25U | "Beyond a level"; the trend line's margin | HOLD v2, §1m, signed |
| Origin of the last PUSH | The trend line | HOLD v2, §1m, signed (extended to the state: §15) |
| PUSH: delta size ≥ 90th percentile for its slot, result ≥ 0.25 | What a push is | HOLD v2, §1m, signed. The percentile table is rebuilt on Dext delta |
| The decoder's thresholds for E1–E7 | What each event is | Her extension's decoder, unchanged. Listed line by line in phase 1 |
| D (median absolute bar delta today) | CVD swings | Defined here as U's twin; no free number |
| Swing size | The one swing engine, on price and on CVD | Whatever `reader.py` uses today; read and listed in phase 1 |
| 15% off peak; top-2 strikes | Front BUILDING / UNWINDING | §1d, signed |
| Handshake push and answer sizes | Writers' answer | Fitted on 8 days, NIFTY [I]; re-expressed as ranks in phase 5 |
| Option WHO: 1.5 lakh, 0.2 × the OI change | Option-flow vote | §1s pre-registration [I] |
| 99th percentile range, same clock | SHOCK bar | Rank against prior days [I] |

No other number exists in v5. If a build step needs one that is not in this table, the build stops and the number comes to her.

---

## 13. Proving it, inside the house rules

1. **Scenario fixtures (before any live code).** Fourteen hand-built sequences of bars and deltas, one per row of §9, each with the expected chain of states, grades and lines. They test the machine, not the market.
2. **Replay as a description check.** Run over stored days chosen before looking. Only the scorecard counts of §2 are read off. Nothing is tuned.
3. **The in-context re-check (hers to sign, §15).** The decoder has logged its events forward since 5 Oct, each with what price did 6 and 12 bars later. v5's structure is replayed over those days and each event is labelled with its state and place from §5A.3. The output is one table: event × state × place → how many, and the logged outcome rows. Definitions are frozen before the table is printed; cells under 15 are marked inconclusive; counts only. This is the fair test those reads never had.
4. **Forward, in shadow, from the first day.** v5 runs beside today's Jarvis. The evening sheet prints both words against the tape, per chapter.
5. **The evening sheet, v2.** Per transition and per warning: the move for and against in σ at a fixed horizon ending before 15:00. Counts only. Per day: the ten scorecard lines, and the Dext-against-`ux_` parity.
6. **Write-once.** A verdict shown live is logged once. Backfill never overwrites it.
7. **The switch is hers.**

---

## 14. Build order

| Phase | What | Done when |
|---|---|---|
| 0 | She reads and signs this plan and §15 | Her word |
| 1 | **One ruler, one flow.** 3-min bands into Jarvis; the level map; Dext as the only delta source, with every reader of our book delta listed and re-pointed; delta rank tables rebuilt on footprint days; the decoder's, PUSH's and the swing engine's definitions listed line by line; find why `ux_` reverses the big bars; the alert's delta piece waits for Dext; the incomplete footprint days refilled from Dext's history; her Dext settings (imbalance ratio, stack count, value-area percent, row size) recorded so our marks match her screen | Band numbers match her chart and CVD matches her Dext chart on a live day |
| 2 | CVD structure (§5A.2) and `fight.py`: episodes with the four family reads and the decoder's events in context; forward log | Episodes for a live day read true to her eye |
| 3 | The state machine with chapters and lines; the 14 fixtures; the replay description check; the in-context re-check table | Fixtures pass; scorecard and re-check table printed |
| 4 | One arbiter on the card; the new panel wired; old word shown small beside | Zero contradictions on a live day |
| 5 | Option-flow family: join `optladder` groups to the futures OI change; re-do the aggressor check against Dext; log R3 | "Buying or covering" line live |
| 6 | Open handling, expiry mode, SHOCK | Fixtures 1, 2, 10, 11, 12 pass on live days |
| 7 | Delete the old pieces (§11) | Her word |

Each phase is built after the close, committed on her word, and leaves a runnable check. No restart in market hours.

**Phase 0 done (signed 11 Nov). Phase 1 started the same evening:** what was built, what was found, and three corrections to this plan are in `docs/jarvis-v5/PHASE1.md`. The corrections in one line each: the registered live setups (§1m, §1n, §1o, §1l) keep their own bar rule until she signs an amendment, so "re-pointed" means v5 reads Dext only, not that those were edited; Dext's raw futures record is already complete on 31 days, so no refill from history is needed; Dext is her reference, not ground truth (it and GoCharting disagree on the sign of 5 to 20% of the larger bars).

---

## 15. Hers to sign

**SIGNED by Mary, 11 Nov 2026, about 19:00, all six items, in her words: "Signed, start phase 1".**

1. **The trend line is the origin of the last push ∓ 0.25U** (HOLD v2's line, extended from her trade to the market state). This replaces the half give-back.
2. **Option flow becomes a counted family** that can warn and can never change the state. This lifts the "no vote before she signs" fence in §1s.
3. **§1o stays as registered**; the chapter counters are a new registration, not an edit.
4. **The order-flow reads come back**, read from Dext and through the grammar of §5A.3, with the status "unproven on tick data". The old verdicts on them are set aside, not deleted from the record.
5. **A trend that ends goes to START**, never straight to the opposite trend.
6. **The in-context re-check** (§13.3) may be run on the decoder's forward rows, with definitions frozen first and counts only.

---

## 16. Not verified, and known risks

- Nothing in this plan has been run. The reviews read code, documents and stored rows only.
- **Dext is now a single point of failure for flow.** It has stalled on low memory on three days and it needs its desktop app open. With no Dext, two of the four families read BLIND.
- **CVD size differs between feeds.** The plan reads shape only, but a threshold on CVD size must never creep in.
- **The grammar in §5A.3 is logic, not evidence.** It is how a trader reads those events; whether each cell pays is what the re-check and the forward sheets are for.
- **136 events a day may raise TURN? too often.** The evening sheet counts it; warnings that cry wolf are dropped on her word.
- Why `ux_` reverses big bars is not yet known. The likely cause is that a large trade lands between two 1-second book snapshots and is assigned to the wrong side; phase 1 confirms or corrects that.
- The exact definitions of the decoder's events, of PUSH, of U and of the swing engine were read only in part. Phase 1 lists them before anything depends on them.
- The futures footprint and the option chain only exist from when the tools start. Starting before 09:15 is part of a 10/10 read.
- A slow grind with no swing and no push stays BREAK. Honest, but she may find it too quiet.
- One conflict in the record: §1e rev 5 B and today's state end a trend on a 3-min close, while her rule is never to gate on a candle close. v5 uses a trade through the line by 0.25U.
