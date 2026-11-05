# DESIGN.md — how a real options desk builds this, and v2 in full

Conventions: **[M]** measured (command named) · **[I]** inferred · *s* spot · *f* futures · agreement is a count, never a %.
No order path anywhere: v2 outputs decision rows and a shadow replay. `tapemap/` and `tapemap/data/` are read-only.

---

## 1. The process a real desk follows (on exactly this data)

**1. Write the hypothesis as an economic statement before touching data.** "On days the first hour trends, forced
hedging by option writers keeps the move going into the close; the money is in owning delta, and the right greek to own
(gamma or theta) depends on whether the market under-prices the remaining move." That gives three separately testable
claims: (a) direction (does the first-hour leg predict the rest of the day?), (b) magnitude (does the remaining move
beat the implied move?), (c) carry (does premium decay pay the seller on the days it does not?). The demo tested only
the sum of all three, through one expression, in premium points pooled across two indices.

**2. Labels before features.** Fix the outcome first: underlying points from decision+1 minute to a fixed horizon
(15:00), in units of the implied move (ATM IV × √T). A label in points is a moving yardstick across a 6 % vs 15 % IV
day and across NIFTY vs SENSEX; the implied move normalises both.

**3. Features are read causally and audited in code.** Every per-minute read is built with an `upto` and diffed
against the full-day build on many days and cuts (done here: 7 day-index pairs × 2 cuts on the cache, 6 days × 3 cuts on
v2's own layer, all identical [M]).

**4. Validation on this record: walk-forward, never a single peeked split.** 25 days → 5 chronological folds of 5
days. Anything learned is learned on folds < k and scored on fold k. With intraday trades the purge is the day
boundary (a trade never spans two days); an embargo of one day between train and test removes next-morning carry-over.
Each fold's rules are frozen before it is scored. Results that were found after looking are labelled post-hoc.

**5. Null models and permutation tests before any claim.** What does a dumb strategy that owns the same beta earn on
the same days ("short a call every morning" on a falling record)? What does the signal earn with its direction
randomised (sign-flip permutation)? An edge is the part above the null, not the raw sum.

**6. Count every variant and deflate.** Every grid cell, filter, and "corrected" rerun is a trial. With N trials the
best of N noise strategies has an expected t-statistic of about √(2 ln N); a result must clear that, not 2.0.

**7. Expression is a separate model from direction.** Given a direction and a horizon, choose the structure whose
greeks match the forecast: long gamma when the forecast move exceeds the implied move, short gamma / theta when it does
not, defined risk when gamma is extreme (0 DTE) or the premium is rich. Price every structure on the recorded bid/ask.

**8. Risk is priced, not assumed.** Size from the option's repriced loss at the stop (Black-76 on the parity forward,
the leg's own IV, a vol bump for short gamma), not from `delta × points × 1.25`. Cap the portfolio, not the trade:
NIFTY and SENSEX on the same signal are ONE bet.

**9. Execution model with a capacity statement.** Cross the spread on the first snapshot after the decision, all legs
from one snapshot; state the participation cap (10 % of the strike's last-5-minute volume) and what size that allows.

**10. Production: shadow first, then size up on evidence.** Forward shadow log with the decision-minute reads, the
evening replay re-derives every decision (any difference = a broken causal chain = stop), kill switches on process and on
P&L, and a sequential test that tells you when n is enough.

**What 25 days can and cannot conclude.** Can: mechanics (fills, greeks, spread share, capacity), structural facts
(IV vs RV over the record, how often each setup fires, how correlated the two indices are), and whether a rule is
grossly broken. Cannot: that any setup has an edge. At ~1 trade per day per index and a per-trade R standard deviation
of 1.69 [M, teardown `multiple_testing`], a true mean of +0.3 R needs about (2 × 1.69 / 0.3)² ≈ 127 independent bets for
a 2-sigma read, before any deflation. §7 gives the count per conclusion.

---

## 2. v2 in five lines

1. **Same direction engine, one bet per market:** the demo's A (first-hour TREND leg) and B (fresh afternoon leg) and the
   §1d-gated C fade, unfiltered and with the SENSEX unit fixed; NIFTY and SENSEX firing the same way = ONE bet, not two.
2. **An expression engine that picks the greek:** three counted facts (setup's past move ÷ implied move, walk-forward;
   realised vol vs implied vol; clock and DTE) choose BUY the same side or SELL the other side; 0 DTE after 11:00 sells
   only defined-risk spreads.
3. **A new seller's trade for the days the leg engine refuses:** the rotation-day iron fly (R), sold at 10:30 only when
   implied vol is above realised, exited on her zone's outer wall (u3 / d3), a TREND leg, or the clock.
4. **Priced risk:** every structure's loss at the stop is repriced with Black-76 on the recorded chain; lots = ₹20,000 ÷
   that loss, capped at 10 % of the strike's traded volume; a 1.5× mark-loss risk cap and a −2-bet portfolio day stop.
5. **Validated walk-forward in 5 folds,** reported in R and in ₹ per lot (never premium points pooled across indices),
   against the demo and against null models, with every variant counted.

---

## 3. Inputs and states

| family | read at minute i (causal) | source | used for |
|---|---|---|---|
| price | futures o/h/l/c, spot, VWAP, σ (1-min) | demo cache `per[i]` (jarvis frame, causal [M]) | stops, zone, U |
| the leg | `legs.py` quality / dir / extreme / pts, lean, flips | cache | A / B triggers, PALAT-line stop, opposite-TREND exit, R's exit |
| writers / Sides / speed / pushes | `wst`, Sides word, speed word+dir, pushes by `t` (a push at t is known at t's close: `handshake.pushes` uses flow at t−1, t [M, code read]) | cache | B's gate (unchanged from the demo) |
| fronts §1d | defending front state | cache `fronts` | C's gate |
| chain | first snapshot of minute i: bid / ask per strike (ATM ±8 of the opening) | cache `q_first` | parity forward, IV (implied from mid with v2's own T), greeks, fills |
| realised vol | 5-min spot returns 09:20 → i, blended with the previous full day's (12 pseudo-returns) | `chainx` (raw chain spot), cache spot | F2, R's gate |
| volume | cumulative strike volume, first snapshot per minute | `chainx` (raw chain) | capacity cap |
| clock | trading-time T to expiry (holidays 2 Oct, 20 Oct), DTE, minutes to 15:00 | calendar | F3, greeks, 0-DTE rules |

**States per index:** OPENING (< 09:27) → FIRST HOUR (09:27–09:59: A may fire) → TREND gear (A fired) or ROTATION
gear (no A) → CLOSED (≥ 15:00). Blind minute (no futures close) = no new decision, open positions keep their exits.

---

## 4. FROZEN v2 RULES (the stamp at the end of this section binds them; `replay2.py` implements them)

### 4.1 Triggers (direction) — the demo's, corrected

- **A**: the first minute in 09:27–09:59 that the leg reads TREND (first TREND of the day). No flips filter.
- **B**: 11:00–14:30, the minute the leg TURNS TREND, leg ≤ 120 pts NIFTY / ≤ 384 pts SENSEX, speed FAST with it, no
  opposite push in 15 min, Sides ≠ SQUEEZE, writers ≠ PAUSED. One B per day per index.
- **C**: 10:00–14:30 on a day without A, a fresh touch of VWAP ± 2σ, not inside an unflipped TREND leg into the band,
  the defending §1d front BUILDING, at most one an hour. Stop 0.5U beyond the 3-minute extreme, target the entry VWAP.
- **R (new)**: a ROTATION-gear day (no A), the first readable minute 10:30–13:00 with no TREND leg, the day recorded
  from ≤ 09:20, one decision per day per index: sell the ATM iron fly **only if ATM IV ≥ RV** (the seller's fact).

### 4.2 The expression engine (A and B; C always sells the defended side; R always sells the fly)

Three facts, counted (BUY votes vs SELL votes; a tie = SELL, her stated default "ATM or even ITM with trend"):

| fact | BUY vote | SELL vote | abstains |
|---|---|---|---|
| **F1 SETUP** (walk-forward) | ρ̂ > 1: this setup's past trades moved more than implied over their own hold | ρ̂ ≤ 1 | no past trade of the setup |
| **F2 VOL** | RV ≥ ATM IV (gamma is cheap) | RV < ATM IV (premium is rich) | either unreadable |
| **F3 CLOCK** | entry ≤ 11:00 and DTE ≥ 1 (a long runway) | DTE = 0 or entry ≥ 13:00 (theta is fast) | 11:00–13:00 on DTE ≥ 1 |

ρ̂ = (Σ |fut pts| ÷ implied move over the trade's own hold + 5 × 1.0) ÷ (n + 5), over the setup's v2 trades in earlier
folds only (implied move = F × ATM IV × √(held min / 94,500) × √(2/π)).

**Disclosure:** F3's clock cut-offs were written AFTER the demo's post-hoc finding that A did better bought and B
better sold on all 25 days. F3 therefore encodes in-sample knowledge. RESULTS reports v2 with F3 ablated beside v2.

**Structures:** BUY → long ATM, same side as the leg. SELL → short the other side one step ITM (the demo's sale); on
0 DTE at or after 11:00 → a credit spread (that short plus a long 4 steps further out). C → short the defended side at the
front strike (≤ 2 steps) else ATM; on 0 DTE ≥ 11:00 a credit spread with a 4-step wing. R → short ATM CE + PE, long
CE / PE 4 steps out (NIFTY ±200, SENSEX ±400). Expiry: nearest weekly (the only one recorded). A leg not quoted = not filled.

### 4.3 Risk and sizing

- **Planned loss per lot** = each leg repriced with Black-76 at the futures stop (parity forward shifted by the stop
  distance, the leg's own implied vol, × 1.10 when the structure is short gamma) + the exit spread; capped at the
  structure's max loss. R: 50 % of the fly's max loss.
- **Lots** = floor(₹20,000 ÷ (planned loss × lot size)), at least 1, at most 10 % of the strike's last-5-minute volume.
- **Risk cap (desk control, not a trading exit):** mark loss ≥ 1.5 × planned (A / B / C) or ≥ 50 % of max loss (R) → out.
- **Portfolio:** one bet per market: a trade whose family (A/B by direction, C by direction, R) is already open on the
  other index is refused ("same bet already on NIFTY"). Day stop: realised + open ≤ −2 × ₹20,000 → flat, no new trade.
- **No adds, no scale-outs** in v2 (§6 says why and how they get registered).

### 4.4 Exits (her objects only; never a candle close, never a strike touch)

A / B: STOP at the PALAT line (0.5 × leg ≥ 1U) → RISK CAP → opposite TREND leg → 15:00 → 0-DTE short premium 14:30.
C: STOP → RISK CAP → TARGET VWAP → 15:00 → 0-DTE 14:30. R: RISK CAP → u3 / d3 touched (her zone's outer wall) →
a TREND leg → 14:30 (0 DTE 14:00) → a fresh B leg on the same index closes the fly first.

### 4.5 No-trade conditions

Blind minute · before 09:27 · 0 DTE after 14:00 · after 15:00 · a position open on the index (except R, which B replaces) ·
the same bet open on the other index · the day stop hit · a leg not quoted within 3 minutes · no parity forward.

### 4.6 Validation (declared with the rules)

5 chronological folds of 5 days (F1 22 Sep–28 Sep … F5 26–30 Oct). ρ̂ is the only learned quantity; everything
else above is fixed now for all folds. Every other run (ablations, nulls) is a counted diagnostic, never a replacement
for this line.

**FROZEN at the stamp below. Nothing in §4 is edited after it; changes go in §8 with their reason.**

**STAMP: 2026-11-01 19:23:34 IST · replay2.py sha256 7d150fbd2d5deae2 · no v2 P&L had been computed before this line (the smoke run printed structure, sizing and greeks only).**

---

## 5. Execution (shadow today; what a desk would wire, still with no order path in this repo)

- **Decision clock:** at each minute's close, from the frame known then (`jarvis.build(upto)` live = the cache here).
- **Fill model in the replay:** all legs from the first chain snapshot of the next minute, buy at the ask, sell at the bid,
  ≤ 3 minutes late or NOT FILLED. On this record, 0 entries filled more than 1 minute late; the spread was 2.0 % (NIFTY)
  and 5.3 % (SENSEX) of gross on single legs [M, teardown `fills`]. Four-leg flies pay four spreads, which is part of why
  R lost.
- **Live (her hands, never code):** she posts inside the spread, leg by leg, short leg last on a sale (never naked
  intrabar) and long wing first on a spread. The card shows the structure, strikes s, lots, planned ₹ loss and the
  participation cap. Size above 10 % of the strike's last-5-minute volume is refused by the card, not split by a robot.
- **Capacity statement [M]:** at 10 % participation, NIFTY entries allowed a median of 4,852 lots and SENSEX 2,044
  (minimum 730 and 188). At ₹20,000 per bet v2 traded 5–34 lots. Depth (bid/ask size) is not recorded, so impact above
  ~100 lots is unknown (§7).

## 6. Live monitoring and kill switches (numbers, from the first forward day)

| # | watch | trips at | action |
|---|---|---|---|
| P1 | causal chain | any live decision minute whose reads differ from the evening replay of that minute | stop all new decisions until fixed (the demo's K8, kept) |
| P2 | data health | > 30 blind minutes in 09:27–10:00, or a chain snapshot older than 60 s at a decision | that setup does not trade today, logged "could not see" (demo K10, widened) |
| P3 | fill drift | 5 consecutive fills whose spread is > 2× the strike's 20-day median spread | halt new entries on that index for the day |
| P4 | risk model | 3 trades in 20 losing > 1.5× planned risk | halt the setup; re-price the risk model (the B76 vol bump) |
| L1 | day stop | realised + open ≤ −2 bets (−₹40,000 at test scale) | flat, no new trade today (built into replay2) |
| L2 | drawdown | −6 R from the equity peak | stop the algo; her review before the next session |
| L3 | CUSUM on R per setup | S_t = max(0, S_{t−1} + (0.3 − R_t) − 0.15); trips at S ≥ 5 R | PAUSE the setup for her review. Honest power [I, Siegmund approximation, sd 1.69]: a zero-edge rule trips in ~14 trades on average, but a true +0.3 R rule also trips in ~22. At this noise level a fast brake cannot tell bad luck from no edge; it buys a review, not a verdict |
| L4 | expression check | every 20 directional trades: v2's pick vs the other expression on the same entries (logged shadow line) | if the unpicked side leads by ≥ 5 R, the engine goes to her for review |
| L5 | index correlation | NIFTY and SENSEX same-direction bets on one day | the second is refused (one bet per market) — a count shown, never overridden silently |
| L6 | 0 DTE | any sold 0-DTE structure losing ≥ 2 R | no new short premium on 0 DTE until she signs otherwise |

The demo's K1–K10 stay as the long-run verdicts; P1–P4 and L1–L6 are the fast brakes it did not have.

## 7. What more data would unlock (and how many days each conclusion needs)

| conclusion | needs | days at today's rate [I, from the record's trigger rates] |
|---|---|---|
| A has an edge (one market, deflated t ≥ 2.9) | ~127 independent bets at mean +0.3 R, sd 1.69 | ~160–250 sessions (A ≈ 0.6 bets/day across both indices after dedup) |
| the expression engine beats a fixed expression | 40 paired trades per side of the move ratio (> 1.3 vs < 0.7) | ~120 sessions |
| B has an edge | n ≥ 60 B trades | ~300 sessions (B ≈ 0.2/day) — or pool B into "fresh leg any time" (a new registration) |
| rotation-day premium decay is real (the straddle null) | ≥ 60 rotation days incl. ≥ 3 event days (RBI, budget, a gap) | ~90 sessions; the 20 Aug – 19 Sep chain days (chain only, no book) give a first out-of-sample look at the 10:00 straddle without the leg engine: ~20 more days, runnable now |
| the risk model's vol bump | 30 stop exits on short gamma | ~60 sessions |
| capacity at prop size | bid/ask SIZE in the chain recorder (Upstox full depth on the traded strikes), then 20 days | 20 sessions after the recorder change |
| IV regime effects | India VIX (recorded from 2 Nov, `vix_log.py`) — 60 days to see one regime change | 60+ sessions |
| a regime-neutral read | an up-drift month: today's record has NIFTY −1.65 % and the short-call null earned more than the demo | the next sustained up month |

Cheapest next checks with data already on disk: (1) the straddle null and v2's R gate on the chain-only days 20 Aug – 19 Sep;
(2) BANKNIFTY chain as a third, less-correlated market for the R setup (its OI is thin per NOTEPAD; read only).

## 8. Changes after the stamp

None to §4. Post-stamp work was measurement only: the ablations (RESULTS §3), the nulls (REVIEW §6, §10), and the demo's
R restated on priced risk (RESULTS §1). Each is a counted variant (RESULTS §6).

**5 Nov 2026, on her word (review `../review/ALGO-REVIEW-2026-11-05.md` §8).** Two defect fixes to v2, both switchable,
both OFF = the stamped v2 field for field (`review/prove_5nov.py` §1, 51 of 51 rows):
- `V["fallback_steps"] = 2`: a structure whose leg is unquoted moves whole to the nearest quoted strikes (1, then 2 steps;
  OTM first), logged as `fallback` on the row. 5 Nov SENSEX B: the 79,000 PE was outside the recorded strike window.
- `V["lots_min"], V["lots_max"] = 2, 5`: her test size (v2 sized 5–36). R and Rs/lot are lot-free; the day stop now
  counts bets in R when lots are clamped (rupees against 2 × Rs 20,000 otherwise). On 25 + 3 days Rs/lot is unchanged.
And a new shadow line **v3** = `run_pair(..., line="v3")`: the fixed expression BUY A / SELL B (`v3_choice`), C as v2,
no fly, v2's risk layer, the fixes on. IN-SAMPLE on every day to 5 Nov; forward from 6 Nov (`shadow.V3_FROM`).
