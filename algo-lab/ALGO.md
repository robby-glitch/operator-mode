# ALGO.md — the best algo TapeMap can support today (1 Nov 2026, Sunday, market closed)

Written by the successor to the 31 Oct JARVIS-VISION agent, on Mary's word ("no restriction … go to his limit … buying
selling and everything"). The house's no-backtest / no-hit-rate rules were LIFTED for this exercise only. Nothing here is
a registration; nothing here changes a file in `tapemap/`; **no order path exists or is proposed**: the output of the
algo is a decision row, and the replay is a shadow.

Conventions: **[M]** measured (source named) · **[I]** inferred · *s* spot · *f* futures · agreement is a count, never a %.
Hit rates appear only as counts with n. A cell under 15 rows is INCONCLUSIVE and says so.

---

## 0. The split, declared before any tuning run (and the contamination, declared with it)

| set | days | frames | use |
|---|---|---|---|
| **IN-SAMPLE** | 22 Sep → 16 Oct 2026 (16 days: 22, 23, 24, 25, 28, 29, 30 Sep; 1, 5, 6, 7, 8, 9, 12, 13, 16 Oct) | NIFTY + SENSEX = 32 | every variant comparison in `out/tune_*.md`; every number chosen in §7 |
| **HOLD-OUT** | 19 → 30 Oct 2026 (9 days: 19, 21, 22, 23, 26, 27, 28, 29, 30 Oct) | 18 | untouched until §7 was frozen; run once, reported in RESULTS.md apart |

Partial days are kept and flagged (`partial_day`): 7 Oct (late start), 9 Oct (late start), 12 Oct (ends 13:41), 13 Oct (45 min),
16 Oct (32 min), 26 Oct (from 09:32), 28 Oct (260 min).

**Three contaminations, so the reader is not fooled:**
1. `legs.py`'s thresholds were set on 19–30 Oct (the atlas's own warning). The HOLD-OUT is therefore in-sample FOR THE LEG
   DETECTOR, and out-of-sample for everything decided here (exit, expression, stop, filters, sizing, fills). I kept the
   suggested split because the alternative (hold out 22 Sep–16 Oct) is the set the atlas never showed me per day either,
   and the recent days are the regime she trades next. A good hold-out result is slightly flattered by this; a bad one is not.
2. The first-hour-trend shape (the algo's core) was found by the atlas on ALL 25 days. No day on disk can test its
   discovery; both sets test only the rules built on top of it. The forward log is the only clean test of the shape.
3. The atlas's "tells" (flips 0, writers not PAUSED, wall ahead, Sides) were read on all 25 days. Each is counted in
   `out/tune_A.md` on the in-sample set; only `flips0` is used (its in-sample removal set is 2 rows, both losers; its
   hold-out behaviour is reported, not assumed).

---

## 1. What the algo is (five lines)

1. **It is a day-type machine, not a signal machine:** the first hour decides the gear; on a trend day it rides the leg to
   the close with the writers' side sold; on a rotation day it sells her zone only where the §1d gate says the front is
   still defending; on everything else it is flat.
2. **The core trade is the first-hour TREND ride (setup A):** the first leg of the day that `legs.py` reads as TREND between
   09:27 and 09:59 with no PALAT yet → sell the opposite-side option one step ITM, hard stop at the PALAT line (half the
   leg), hold to 15:00. Atlas [M]: 9 of 11 such days positive on futures points, 0 of 9 for calls at or after 10:00.
3. **The afternoon fresh leg (B)** is the same trade on a young leg (≤ 120 NIFTY pts) that turns TREND between 11:00 and
   14:30 with speed FAST behind it, no push against, no SQUEEZE, writers not PAUSED. Thin by construction.
4. **The rotation-day zone fade (C)** sells the defended side at her u2 / d2 touch only when the defending §1d front is
   BUILDING, stop 0.5U beyond the touch, target VWAP (23 of 24 recorded band turns crossed it). Ungated, the same trade loses
   (in-sample n 46: −474 premium pts) — the house's "selling any upper band" kill, reproduced.
5. **NO TRADE is the default state:** blind minutes, 0 DTE after 14:00, after 15:00, a second trade while one is open, and
   every minute the three setups do not fire. On the 25 days that is most minutes of most days.

---

## 2. Inputs (every sense used, where it comes from, and what is NOT used)

All inputs come from one causal frame: `jarvis.build(day, idx, upto=None, fill=True)` → `features.py` → one cached file per
(idx, day) under `algo-lab/cache/`. `fill=True` is the backtest-replay variant (book holes filled from the saved tape); it is
the one I used, and the frame's per-minute series were checked causal by `causal_check.py` (§6).

| family | field(s) read at minute i | source module | used as |
|---|---|---|---|
| price | fut o/h/l/c (`f`), spot (`s`), session VWAP + σ (1-min), day high/low so far | frame `fut/fhi/flo/fo/spot/vwap/sd` | the leg, U, z, the zone touch, stops, excursions |
| **the leg** | `leg.dir / pts / quality / extreme / origin / toot / fuelled / sigma_max`, `lean`, `flips` (PALATs so far) | `legs.py` rows (per minute, causal) | setups A / B triggers, the PALAT-line stop, the lean-flip exit |
| writers ±7 | `wst` (UP / DOWN / PAUSED / BACK / RISK), CE / PE L per 3 min | `jarvis.reads.writers` | B's gate (not PAUSED); counted on A |
| Sides 2×2 | word (REAL / BACKED / CAPPED / SQUEEZE / HOLLOW / FLAT / FAKE / QUIET), fuel side, under-water count | `sides.py` via the frame, latest 5-min slot ≤ i | B's gate (not SQUEEZE); counted on A |
| fronts (§1d) | top-4 fronts per minute: strike, side, BUILDING / STALLED / UNWINDING, peak | `fronts.py` via `timeline[i].fronts` | C's gate: the defending front must be BUILDING |
| the count | WITH n · AGAINST m and the nine pieces (sides, wf7, wall_ahead, answer, trapped, fut_oi, speed, all3, setup) | `jarvis.count` (per minute) | stamped on every row; `wall_ahead` counted as a filter, not used |
| speed | `spw` (FAST / NORMAL / SLOW / ?), its direction | `jarvis.reads.speed` | B's gate (FAST with the leg) |
| pushes | t, dir, strike, side, answer, answered-at (`am`) | `handshake` via the frame | B's "no push against in 15 min" (`am` ≤ i only; `p15 / p30` are outcomes and are NOT read) |
| effort per point | λ5 = lots / point over the last 5 min ÷ the causal day median of 5-min blocks (≥ 6 blocks) | computed here from `fvol / fhi / flo` (the oi-lab survivor's definition) | a STAMP on every row (`lam_x`); not a gate (§3.4) |
| time / vol | DTE (chain `expiry`; the calendar rule Tue / Thu where the 22–28 Sep rows carry none), EM (`trademap.em` at 09:20), range used, CPR, RV | frame `ctx` | 0-DTE rules; sizing context; reported |
| option quotes | per minute the FIRST chain snapshot: bid / ask / ltp / OI / IV / delta per strike (ATM ±8) | `data/chain` raw rows | every fill, the delta in sizing, the premium path |
| health | holes, chain gaps, `f_src`, `flow_src`, late start | frame `health` | CAN'T SEE = no decision that minute; flags on rows |

**Read but deliberately NOT used as a vote** (oi-lab AUDIT, atlas §5, §10): CVD divergence at highs (inverted); whole-book
stacking (inverted); OI speed at an extreme (killed, look-ahead); VPIN (A198 retracted); fut-OI quadrant (roll week makes it
raw, and the atlas found it does not separate); ALL 3 sync (29 of 37 losers had it); the Jarvis ACTION word itself (it
changed 52–79× a day before v3; the leg's quality is the stable object).

**Not available in the record, so not in the algo:** India VIX (no rows before 2 Nov), book depth pulls (recorded, read by
nothing), IV per strike history (the chain has IV; I did not use it beyond the rich/cheap stamp the frame carries).

---

## 3. The regime machine (states, per index, per minute)

```
 09:15 ── OPENING ──────────── 09:27 ──── FIRST-HOUR WINDOW ──── 09:59 ──── DAY GEAR ────────────── 15:00 ── CLOSED
  no trade                    first TREND leg, flips 0 ?             TREND day (A fired)  → ride / manage A; B allowed after A closed
                                 yes → A (ride)                        ROTATION day (no A) → C at the zone (§1d gate), B on a fresh leg
                                 no  → ROTATION gear                   any minute: CAN'T SEE → hold what is open, no new
 0 DTE: no new trade after 14:00; a sold 0-DTE option is bought back at 14:30 at the latest (the expiry unwind, G9)
 any day: no new trade after 15:00; everything flat at 15:00 (her practice, not a rule; 15:20 measured as the alternative)
```

States are exclusive per index: at most ONE open position per index. NIFTY and SENSEX run on their own frames (SENSEX = NIFTY's
flow + its own OI, §1q, already inside the frame).

### 3.1 Setup A — the first-hour TREND ride (the core)

**Trigger** at the close of minute i, 09:27 ≤ t ≤ 09:59: the leg's `quality` reads TREND for the FIRST time today (before
10:00 that means ≥ 100 pts with a TOOT, `legs.OPEN_PTS`), and `flips == 0` (no PALAT yet today). One A per day per index.

**Expression (sell rule):** direction d = the leg's. Sell the OTHER side one step in the money, nearest weekly expiry:
▲ → **sell PE at ATM + 1 step** · ▼ → **sell CE at ATM − 1 step** (ATM = spot rounded to the step). Her words: "ATM or even
ITM if the market is my side or there is a trend" (26 Sep). Why the seller and not the buyer, as a trader [I]: on a
100–300 pt trend day at 1–5 DTE the sold ITM option collects most of its premium and keeps collecting on a stall; the
bought ATM option needs the move to beat its own premium × 1.15 before 15:00 (T3). Both are measured (§7, RESULTS).

**Buy rule (the measured alternative, `--expr buy`):** buy the same-side ATM option. It is the frozen expression on no day;
RESULTS shows where it would have been better (0 DTE SENSEX, n 3).

**Stop (declared R):** `stop_f = extreme − d × max(1U, 0.5 × leg_pts)` — the PALAT line, the system's own reversal
(`legs.REV_FRAC / REV_U`), U = max(σ_1min, 0.1 % of price). R_fut = |entry_f − stop_f|. The intrabar touch exits (fill at the
next minute's first quote).

**Exits, in priority:** STOP (above) → an OPPOSITE TREND leg (the lean flipped and the new leg reads TREND) → TIME 15:00
→ 0-DTE 14:30 buy-back for a sold option. No trail, no breakeven lock, no PALAT? exit, no candle close, no strike touch.

**Add:** none in the frozen rules (the atlas's "first HOLD was as good an entry" is a candidate, §8).

### 3.2 Setup B — the afternoon fresh leg

**Trigger** 11:00 ≤ t ≤ 14:30, the minute the leg's `quality` TURNS TREND, leg ≤ 120 pts (NIFTY; SENSEX × round(spot/7000)
≈ 3, a unit conversion), speed FAST with the leg, no push against the leg answered in the last 15 min, Sides ≠ SQUEEZE,
writers ≠ PAUSED. One B per day per index; never while A is open. Expression, stop and exits as A.

### 3.3 Setup C — the rotation-day zone fade (the seller's place)

**Only on a day where A did not fire.** 10:00 ≤ t ≤ 14:30, at most one an hour.
**The touch (§1b, own detector):** the minute's high ≥ VWAP + 2σ when the previous minute's high was below it (a FRESH arrival
at u2) → SELL side; the mirror at d2 → BUY side. Never before 10:00 (the bands are thin, atlas §8).
**The gate (§1d):** the DEFENDING front (CE for a SELL fade, PE for a BUY fade), i.e. the strongest front by session peak on
that side among the minute's top-4, must read BUILDING. STALLED / UNWINDING / none → NO TRADE, logged with the reason.
**Not inside an unflipped TREND leg** running into the band (atlas §2 / §9: on a first-hour trend day the band is not a top).
**Expression:** sell the defended side at the front's strike if it is within 2 steps beyond spot, else ATM (sell CE at u2,
sell PE at d2). **Stop** 0.5U beyond the touch's 3-minute extreme. **Target** VWAP (the first stop of 23 of 24 recorded band
turns). Exits: STOP → TARGET → TIME 15:00.

### 3.4 Sizing (lots, from R)

`R_prem = |delta_at_fill| × R_fut × 1.25 for a sold option (× 1.0 bought)` [I: the 1.25 is the gamma allowance];
`lots = clamp(floor(₹20,000 / (R_prem × lot_size)), 2, 5)` [I: ₹20,000 is a test-scale risk budget; 2–5 lots is her test
sizing]. Lot sizes come from the frame (`jarvis.build` → NIFTY 65, SENSEX 20) [M]. Every row carries its lots and ₹.

### 3.5 Strike, expiry, index

- **Expiry:** always the nearest weekly (the only one the chain records). NIFTY Tue, SENSEX Thu (holiday shifts read from the
  chain's `expiry`).
- **Strike:** A / B one step ITM against the trend; C the defended front's strike (≤ 2 steps) else ATM. A strike outside the
  recorded ATM ±8 window, or a minute with no quote within 3 minutes, is NOT FILLED and logged `skipped`.
- **Index:** both run; one position per index. No cross-index selection rule is frozen: RESULTS reports each index apart and
  says what a "pick the larger z" rule would have changed (§8).

### 3.6 No-trade conditions (per index)

blind minute (no futures close) · before 09:27 · 0 DTE after 14:00 · after 15:00 · a position already open · A's window
passed without a TREND leg AND no C touch with a BUILDING front AND no young B leg · a filter row (logged with its reason).

---

## 4. Fills and costs

Buy at the ASK, sell at the BID of the first chain snapshot of the minute after the decision minute (the chain polls every
~10 s; the first snapshot of minute m+1 lands at m+1:00–m+1:10). Zero brokerage (her desk). The spread is paid on both
legs and recorded (`entry_spread`, `exit_spread`). No further slippage [I: she posts at prop scale; a crossed spread on a
2–5 lot test is conservative]. Premium path, MFE and MAE in both the option and the underlying are on every row.

---

## 5. How it fails (the market conditions that break it) and its blind spots

1. **A first-hour TREND leg that fails** (5 Oct, 19 Oct in the atlas): the stop is the PALAT line, so the loss is half the
   leg plus the spread; on SENSEX that is 60–100 points of the underlying. Sized at 2–5 lots it is ₹2–8k per event [M on the
   in-sample rows].
2. **A gap-and-go that is already 200+ pts by 09:32** (SENSEX 1 Oct): the leg qualifies late and the stop is wide; the algo
   has no "too far already" rule because the atlas found "leg ≥ 120 at the call" only on LATE calls. Watch this cell.
3. **A sold option on a 0-DTE afternoon:** gamma; the 14:30 buy-back caps it, the stop still fires on the underlying only.
   The premium stop is NOT modelled (her rule: never a strike or candle exit) — a fast 0-DTE spike can cost more than R_prem.
4. **Rotation days:** C is gated so hard it fires 11 times in 16 in-sample days. Most rotation days produce nothing. That is
   the design (NO TRADE is the state), and it is also where a buyer of her zone would want more.
5. **The leg detector is the single point of failure.** Everything reads `legs.py`'s quality / extreme / flips. A Dext outage
   (book-only flow), a late start (no first hour → no A), a chain gap (no fronts → no C) each turn into NO TRADE, which is
   correct, and into a missed trend day, which is a cost.
6. **SENSEX reads NIFTY's flow (§1q):** B's speed gate and A's pushes are NIFTY's; SENSEX's own OI gates C. A day where
   SENSEX diverges from NIFTY (22 Oct's 9-minute lag) is read late.
7. **The roll:** 29 Sep and 27 Oct recorded the expiring future; flow on a dying contract is flagged `roll` on those rows and
   fut-OI is never a vote.
8. **Blind spots the record cannot show:** execution at prop size (the fills here are 2–5 lots at the touch), the model's
   voice, India VIX (no rows yet), BANKNIFTY (not readable), event days (RBI / budget), a gap through the stop.

---

## 6. The measurement traps, each checked

| trap | how it was checked | result |
|---|---|---|
| **causal only** | `causal_check.py 2026-10-21 NIFTY 11:00`: `jarvis.build(upto=11:00)` vs the full build on every per-minute field the algo reads (fut/hi/lo/vol/flow/spot/vwap/sd/oi/f_src, legs rows, flips, action, speed, writers, timeline, sides ≤ t, zone ≤ t, ctx.opt ≤ t, em) | all identical for the 103 minutes < cut; `pushes` differ ONLY in `p15 / p30` (outcome fields) → not read. `legs.pauses[*].after` (an outcome), `ctx.decode / read / conf / marked` (live logs, back-filled on late days) → not stored |
| **moving-band yardstick** | z uses the minute's own VWAP σ; the leg's TREND needs ≥ 100 pts + TOOT before 10:00 (absolute) and ≥ 80 pts after; the stop is in the leg's own points; C's touch is at the minute's band (the same instrument she trades) and only after 10:00 when σ has 45 minutes behind it | the A trigger does not depend on σ alone; C does (by design: her zone IS the band) |
| **window reaching before / past the entry** | every outcome starts at the fill minute (i+1) and ends at the exit fill; MFE/MAE are between those; the effort stamp's 5-min window ends at the decision minute (an input) | no outcome window reaches back; `p15 / p30` excluded |
| **one stream counted 3×** | the gates use ONE read per family: price (the leg), options OI (Sides for B, the §1d front for C), flow (speed for B). The WITH/AGAINST count (which pools sides + wf7 + trapped from the same chain) is STAMPED, never a gate | no gate stacks correlated reads |
| **first-minutes self-rank** | speed's own median needs 10 bars (`legs.SPEED_WARM`) and the frame says `?` while warming; the effort median needs 6 five-minute blocks (from 09:45); neither gates A (09:27–09:59); B (≥ 11:00) uses speed after warm-up | A never reads a self-ranked rate |
| **the futures roll** | `data/book` first rows per day: one contract per day, no mid-day switch; 29 Sep = the Sep future on its expiry day, 27 Oct = the Oct future on its expiry day, 30 Sep → Oct contract, 28 Oct → Nov contract [M] | rows on 29 Sep / 27 Oct flagged `roll`; fut-OI never a vote; the day's leg resets at the open so the basis jump does not make a leg |
| **fills the record did not show** | every fill is a recorded bid / ask (`q_first`), never an LTP, never interpolated; 22–28 Sep books carry no volume (effort stamp None there) | a missing quote = NOT FILLED (logged) |

---

## 7. FROZEN RULES (the in-sample choices, with their numbers) — stamped below, before the hold-out run

In-sample tables: `out/tune_A.md`, `out/tune_B.md`, `out/tune_C.md` (every cell n < 15 except C's ungated kill).

| decision | chosen | the in-sample numbers that chose it (setup A, n 9 unless stated) | alternatives measured |
|---|---|---|---|
| **exit** | hard stop at the PALAT line + 15:00 + opposite TREND leg | stop·sell_itm: +332 prem pts, +151 without the best, fut +922, R +8.6 | trail (+153 / +55 / +360 / +3.7: the BE lock gave 24 Sep SENSEX's 500-pt day back at 0); palat (+143 / +45 / +282) |
| **stop level** | 0.5 × leg ≥ 1U (PALAT, registered) | v0 at 0.35 (PALAT?): 4 of 6 NIFTY rides stopped in 7–11 min on pullbacks that never flipped the lean; prem −41 → +129 (trail) | — |
| **expression** | sell ONE STEP ITM, the other side | sell_itm +332 vs sell ATM +264 vs buy +435 (buy's R +18.4 is 24 Sep SENSEX 0-DTE +227; without the best: sell_itm +151, buy +139, sell +126) | all three reported on the hold-out |
| **close** | 15:00 (her practice) | 15:00 vs 15:20: +332 vs +331 (one row differs) | 15:20 reported |
| **A filter** | flips0 | removes 2 rows (5 Oct NIFTY −58f, 1 Oct SENSEX −68f, both losers): n 9 → 7, prem +129 → +203 (trail basis) | writers (removes 1), capped (removes 5 incl. the 8 Oct +227 winner → rejected), wall (removes 3 incl. 13 Oct winner) |
| **B** | atlas §3 as written | 6 rows (1 NIFTY +133f, 5 SENSEX 2/3): INCONCLUSIVE | v0's `extreme_t == t` + `flips ≤ 1` produced 0 rows and was dropped (the 30 Sep winner had 9 opening flips) |
| **C gate** | §1d BUILDING | gated: n 11, 5/6, −5.7 prem, R +2.7; UNGATED: n 46, 12/34, −474 prem, R −24.6 (KILLED) | stop 1.0U: n 11, −29 prem |
| **C stop** | 0.5U beyond the touch | above | 1.0U |
| **sizing** | ₹20,000 / R_prem, 2–5 lots | clamps to 5 lots on nearly every row at NIFTY's 65-lot (R_prem × 65 ≈ ₹1.5–3k) | — |

### Components tried and killed (with their numbers)

| component | numbers [M, in-sample] | verdict |
|---|---|---|
| the zone fade without the §1d gate | n 46: 12 W / 34 L, −474 premium pts, −531 fut pts, R −24.6, ₹−81,832 at 2–5 lots | KILLED — the house's "selling any upper band" result, reproduced on options |
| the trail + breakeven lock (HOLD v2 shape) on A | n 9: +153 vs +332 for the plain stop; the 2R lock closed SENSEX 24 Sep at 0 before a 537-pt run; the 1U-pullback trail cut 8 Oct SENSEX at +44 | DROPPED for the frozen rules; kept as `--exit trail` |
| the PALAT exit on A (the atlas's trade) | +143 vs +332; the atlas's 3,779-pt leak, seen again | DROPPED (the lean flip still exits via the opposite-TREND-leg rule) |
| the 0.35-leg stop (legs.DEEP) | stopped 4 of 6 NIFTY rides on non-flipping pullbacks | DROPPED (v0 bug, documented) |
| Sides ≠ CAPPED as an A filter | removed 5 of 9 rows including the 8 Oct +227f winner | REJECTED |
| wall-ahead ≠ against as an A filter | removed 3 including a winner; n 6 | not used |
| buying the same side on A | in-sample best raw sum (+435) but −123 on SENSEX B and the worst without-best on A for NIFTY (−66 in v0) | NOT frozen; reported |
| B v0 (`extreme_t == t`, `flips ≤ 1`, FAST, no push against) | 0 rows in 16 days | dropped for the atlas definition |

---

## 8. Candidates NOT in the frozen rules (would be new registrations, judged forward)

- **ADD at the first HOLD after the A call** (atlas: 21 Oct 09:57 +310, 29 Oct 09:55 +208, 8 Oct 09:44 +221): a second unit
  on the first pause when WITH ≥ AGAINST, same stop.
- **Index pick:** when both indices fire A within 3 minutes, take the one with the larger `sigma_max` and more DTE.
- **0-DTE expression flip:** on 0 DTE the buyer's line (ATM same side) on A — n 3 in-sample, all SENSEX.
- **FADE → RIDE at VWAP** for C (HOLD v2's conversion) instead of the VWAP target.
- **Effort per point as C's confirmation** (λ ≥ 2× at a fresh high → the SELL fade): the oi-lab survivor; the stamp is on
  every row so its count can be read in RESULTS without a rerun.

---

## 9. Where things live

`features.py` (frame → cache) · `replay.py` (the machine; `--day --idx` one day) · `tune.py` (in-sample grids) ·
`causal_check.py` · `out/` (rows, skips, tunes) · `RESULTS.md` · `mockup/algo.html`.

Rerun one day with the frozen rules: `python replay.py --day 2026-10-21 --idx NIFTY` (from `algo-lab/`; needs the day's cache,
`python features.py --idx NIFTY --day 2026-10-21` builds it, read-only against `tapemap/`).

---

**FROZEN at 2026-11-01 13:31:44 IST (machine clock) — no hold-out minute was read before this line was written; the hold-out run starts after it.** `replay.py` defaults = these rules (exit stop · expr sell_itm · filters flips0 · close 15:00 · stop 0.5 leg ≥ 1U · C gate §1d · C stop 0.5U · risk ₹20,000 · lots 2–5).

---

## 10. After the freeze — what the hold-out run taught (written after RESULTS.md §3; nothing above this line was edited)

1. **`flips0` is KILLED on the hold-out.** It refused 4 of 5 hold-out first-hour calls (19, 21, 23, 26 Oct NIFTY; 29 Oct
   SENSEX), three of them winners (+139, +18.5, +4.1 premium; SENSEX +246). A filter chosen on two in-sample rows did not
   carry. The next registration of setup A carries NO flips filter; the `flips` field counts opening PALATs and is not
   the atlas's "legs flipped 0 times" object. `replay.py`'s default stays `flips0` so the stamped run reproduces; pass
   `--filters none` for the version that would be registered.
2. **A unit bug in B's SENSEX cap** (`round(spot / 7000)` = ×10, not the ×3.2 price ratio) let 536- and 672-pt SENSEX legs
   through as "young" (−175, −217 premium). Fixed after the stamp as `sensex_ratio = 3.2`; the in-sample numbers are
   unchanged by it; the hold-out numbers both ways are in RESULTS.md §3b.
3. **What I would carry forward** (a hypothesis for the forward log, POST-HOC on this record): the frozen machine with
   the unit fixed and no flips filter — in-sample n 21 +493 premium (+312 without the best), hold-out n 19 +599 (+353);
   every per-index / per-setup cell n < 15.
4. **The record is bearish:** short calls on ▼ days did the work in both sets; short puts on ▲ days were flat or lost.
   Two-sided by construction, one-sided in evidence. Say so on the screen until the ▲ cells fill.
5. **5 Nov 2026, on her word: the strike fallback** (`P["fallback_steps"] = 2`, `replay.nearest_quoted`). A decided trade
   whose strike has no two-sided quote within 3 minutes now takes the nearest quoted strike on the same side (1, then 2
   steps, OTM first), logged as `fallback` on the row; `--fallback_steps 0` is the frozen rule. It changes 0 of the 43
   rows on 22 Sep – 4 Nov and adds the 5 Nov SENSEX B sale (+153.1 pts, 78,900 PE for the unrecorded 79,000 PE)
   [M, `review/prove_5nov.py`].
