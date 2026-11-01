# RESULTS.md — v2 against the demo, same 25 days, 5 walk-forward folds

All **[M]** unless marked. Commands from `algo-lab/quant/`:
- `python replay2.py --all` → `out/v2_core_trades.jsonl / .csv`, `_skipped.jsonl`, `_run.log`;
- `python teardown.py` → `out/teardown.json`, which holds the demo lines, the head-to-head, the ablations, the nulls and the variant ledger.

v2's rules were frozen at **2026-11-01 19:23:34 IST** (DESIGN.md §4, `replay2.py` sha256 `7d150fbd2d5deae2`) before
any v2 P&L was computed. The demo is its corrected line (`--filters none`, SENSEX cap ×3.2), run in-process from the
demo's own `replay.run_day`.

**Units.**
- **R** = rupees ÷ the planned loss at the stop, priced with Black-76 on the recorded chain: the leg's own IV, ×1.1
  for short gamma, plus the exit spread. The same definition is used for both systems.
- **₹ per lot** = premium points × lot size. NIFTY 65 and SENSEX 20 are close in notional, so these two units can be
  compared across indices.
- **Premium points are never pooled across indices** (REVIEW §4).
- A cell under 15 trades is **INCONCLUSIVE**.

**Validation.**
- Folds: F1 22–28 Sep · F2 29 Sep–6 Oct · F3 7–13 Oct · F4 16–23 Oct · F5 26–30 Oct.
- v2's only learned quantity, ρ̂ per setup, comes from earlier folds only.
- The demo has no learned quantity per fold. Its rules were tuned on 22 Sep–16 Oct and corrected after it saw
  19–30 Oct, so **it is in-sample or post-hoc on every fold**. v2's structure is contaminated too, through F3 (DESIGN §4.2).
- **Neither side has a clean out-of-sample.**

---

## 1. The headline

| line | n | R (priced risk) | ₹ at ₹20k per bet | ₹ per lot | day-block bootstrap of total R, 95% | t (per day) | validation |
|---|---|---|---|---|---|---|---|
| demo, as stamped then corrected (sell 1-step ITM) | 40 | **+22.2** | +444,093 | +47,938 | +7.7 … +38.0 | 2.79 | in-sample / post-hoc |
| &nbsp;&nbsp;same trades on the demo's own R (Δ × pts × 1.25) | 40 | +29.2 | +584,400 | | +10.3 … +49.4 | 2.86 | as published |
| &nbsp;&nbsp;same trades as traded (5-lot clamp) | 40 | | +238,620 | | | | as published |
| **v2 core** | **45** | **+31.5** | **+601,033** | +47,612 | **+11.7 … +55.0** | **2.84** | **walk-forward, 5 folds** |
| reference only: demo bought ATM on every signal | 40 | +47.4 | +948,071 | +54,043 | +11.7 … +88.9 | 2.36 | post-hoc on all 25 days |

**Reading it.**
- **At equal priced risk, v2 made +9.3 R more than the demo on the same days** (+₹157k at ₹20k per bet).
- The rupees per lot are the same (+₹47.6k vs +₹47.9k). The gain comes from two places:
  1. **sizing that actually equalises risk:** v2's risk per bet was ₹17.5k–₹20.0k, against the demo's ₹1.3k–₹17.0k;
  2. **the expression engine buying A** once it had learned that A moves more than implied.
- **Buying everything did better still.** That line was only knowable after the fact; it is shown so nobody mistakes
  v2 for the ceiling.
- **The deflated bar is t ≥ 2.98 at 85 variants (§6), and nothing clears it.** v2 reaches 2.84, the demo 2.79–2.86.
- **Without its best trade** (NIFTY 21 Oct A long put, +9.0 R), v2 is +22.5 R.

### Per fold (R on priced risk · ₹ per lot)

| fold | demo n | demo R | demo ₹/lot | v2 n | v2 R | v2 ₹/lot | ρ̂ used by v2 (A · B, n) |
|---|---|---|---|---|---|---|---|
| F1 | 5 | +5.9 | +8,371 | 8 | +5.6 | +7,685 | prior (no trades yet): F1 abstains |
| F2 | 7 | +1.9 | +3,187 | 11 | +1.7 | +3,527 | A 1.06 (2) · B 0.86 (1) |
| F3 | 9 | +4.0 | +12,673 | 8 | **+8.6** | +15,527 | A 1.30 (5) · B 0.85 (4) |
| F4 | 8 | +6.0 | +12,606 | 7 | **+11.5** | +10,897 | A 1.33 (8) · B 0.79 (6) |
| F5 | 11 | +4.4 | +11,100 | 11 | +4.1 | +9,976 | A 1.46 (12) · B 0.85 (7) |

- **Before ρ̂ had data (F1–F2), v2 and the demo were level:** +7.3 vs +7.8 R.
- **After it learned (F3–F5): v2 +24.2 vs the demo +14.4 R.** Every fold is n < 15, so INCONCLUSIVE.
- **The walk-forward learned on its own what the post-hoc study found.** From the first fold with data, A's realised
  move exceeded the implied move (ρ̂ 1.06 → 1.46) and B's fell short of it (0.79–0.86).

---

## 2. v2 cells (every cell n < 15 is INCONCLUSIVE; under 15 the numbers describe, they do not decide)

| cell | n | W / L | R | without best | ₹ per lot |
|---|---|---|---|---|---|
| **A · BUY** (long ATM, the engine's pick) | 8 | 6 / 2 | **+18.6** | +9.6 | +32,144 |
| A · SELL (1-step ITM other side) | 6 | 3 / 3 | +2.9 | −1.0 | +849 |
| B · SELL | 11 | 5 / 6 | +7.0 | +1.4 | +9,612 |
| C · SELL (§1d-gated fade) | 10 | 7 / 3 | +3.8 | +2.3 | +6,219 |
| **R · iron fly (new)** | 10 | **1 / 9** | **−0.8** | −0.8 | −1,212 |
| NIFTY | 29 | 16 / 13 | +28.0 | +19.0 | +43,402 |
| SENSEX | 16 | 6 / 10 | +3.5 | −0.4 | +4,210 |
| BUY (all) | 8 | 6 / 2 | +18.6 | +9.6 | +32,144 |
| SELL (all) | 37 | 16 / 21 | +12.9 | +7.3 | +15,468 |
| long put / long call | 4 / 4 | 4-0 / 2-2 | +17.0 / +1.6 | | +27,153 / +4,991 |
| short call / short put | 12 / 14 | 8-4 / 6-8 | +8.1 / +0.1 | | +11,073 / +485 |
| credit spread | 1 | 1 / 0 | +5.6 | | +5,122 |
| 0 DTE | 10 | 4 / 6 | +5.5 | −0.1 | −131 |
| 1–2 trading days to expiry | 23 | 9 / 14 | +4.0 | +1.8 | +10,003 |
| 3+ trading days | 12 | 9 / 3 | +22.0 | +13.0 | +37,740 |

**Exits** (n, R):

| exit | n | R |
|---|---|---|
| TIME 15:00 | 8 | **+24.2** |
| STOP at the PALAT line | 12 | −8.0 |
| 0-DTE 14:30 | 2 | +9.5 |
| TARGET VWAP | 5 | +3.5 |
| PALAT (opposite TREND) | 5 | +0.5 |
| end of record | 3 | +2.6 |
| fly exits (TREND leg / u3 / d3 / time) | 10 | −0.8 |

- **The risk cap and the day stop never fired**, so their ablations are identical to core.
- **R on the 12 stops:** −1.97, −1.10, −1.01, −0.94, −0.81, −0.80, −0.46, −0.40, −0.21, −0.20, −0.10, +0.05.
  Priced risk held at −1.1 R or better except the one 0-DTE short (NIFTY 19 Oct).

**The rotation fly failed as registered.** 1 win in 10, with each loss small. The reasons, read off the rows [I]:
- four legs pay four spreads;
- the TREND-leg and u3/d3 exits cut it before theta accrued;
- the IV ≥ RV gate let 10 of 14 eligible days through.

The plain 10:00 straddle on the same gear made +₹19.8k per lot (REVIEW §10). That was found after looking, so it is a
**candidate for registration, never a swap-in**.

**Expression facts at the A decisions** (count = BUY · SELL):

| day · idx | count | pick | R |
|---|---|---|---|
| 21 Oct NIFTY | 3 · 0 | BUY | +9.0 |
| 8 Oct NIFTY | 2 · 1 | BUY | +5.8 |
| 29 Oct NIFTY | 2 · 1 | BUY | +3.4 |
| 12 Oct NIFTY | 3 · 0 | BUY | +2.2 |
| 24 Sep SENSEX | 0 · 2 | SELL (0 DTE) | +3.9 |
| 28 Sep NIFTY | 1 · 1 | SELL (tie) | +2.0 |
| 19 Oct NIFTY | 1 · 2 | SELL (0 DTE) | −2.0 |
| 21 Oct SENSEX | 3 · 0 | BUY | −1.1 |

On 21 Oct SENSEX's A fired ▲ at 09:35 and NIFTY's fired ▼ at 09:56. One market cannot trend both ways. A
"cross-index conflict = no second A" rule is a candidate, seen post-hoc on one day, and is not applied.

---

## 3. Ablations: what each v2 part did (each one is a counted variant, a diagnostic, never a replacement)

| run | n | R | ₹ per lot | ₹ at budget | A bought | bootstrap 95% |
|---|---|---|---|---|---|---|
| **v2 core** | 45 | **+31.5** | +47,612 | +601,033 | 8 of 14 | +11.7 … +55.0 |
| without F1 (setup ρ̂) | 45 | +25.6 | +43,625 | +482,433 | 5 | +8.1 … +47.1 |
| without F2 (RV vs IV) | 45 | +31.3 | +44,515 | +595,381 | 9 | +11.5 … +54.6 |
| without F3 (clock / DTE, the contaminated fact) | 45 | +26.2 | +43,709 | +493,938 | 5 | +8.9 … +47.7 |
| without R (no fly) | 36 | +32.1 | +48,570 | +612,143 | 8 | +12.5 … +55.4 |
| without the one-bet-per-market rule | 53 | +34.4 | +53,450 | +653,551 | 8 | +11.2 … +60.6 |
| without the risk cap | 45 | +31.5 | identical: never bound | | | |

What each ablation says:
- **F1 and F3 each added ~5–6 R. F2 added nothing on this record.**
- **v2 without F3 is +26.2 R.** That is the honest line for anyone who discounts the contaminated fact, and it is still
  +4 R over the demo at equal priced risk.
- **The fly cost 0.6 R.**
- **The dedup cost 2.9 R.** That is the price of not doubling one market (on 7 days the demo doubled; REVIEW §5), and
  it is the right trade-off for a book.

---

## 4. Nulls and benchmarks (REVIEW §6 and §10)

| null | n | result | reads as |
|---|---|---|---|
| sell 1-ITM CE 09:30 → 15:00 every day | 41 | **+₹62,983 per lot** (25 W) | the record pays short-call beta: more than the demo per lot |
| sell 1-ITM PE 09:30 → 15:00 every day | 40 | −₹65,445 per lot (19 W) | the mirror |
| sell ATM straddle 10:00 → 15:00, ROTATION gear | 24 | **+₹19,762 per lot** (19 W) | variance premium on her rotation days (post-hoc candidate) |
| the same, TREND gear | 14 | −₹35,536 (5 W) | the gear at 10:00 separates it |
| ATM IV vs realised 10:00 → close | 38 | IV 12.8% vs RV 9.65%, IV higher on 34 | the premium is rich on average |
| sign-flip, demo A futures points | 16 | p = 0.016 | A's direction has some evidence (in-sample, undeflated) |
| sign-flip, demo B / C | 13 / 11 | p = 0.15 / 0.44 | no evidence of direction skill |

---

## 5. What is untested, and why

- **The leg detector out-of-sample.** Its thresholds were set on 19–30 Oct, and the A shape was found on all 25 days.
  The only judge is forward days.
- **Gap and event days** (RBI, budget, a gap through a stop): none are on the record.
- **Impact above ~100 lots.** No bid/ask size is recorded (REVIEW §9).
- **Adds and scale-outs.**
  - Not built. The atlas found 10 of 12 trend winners ran to 15:20, so a scale-out cuts the money exits.
  - The first-HOLD add (atlas §2) is a forward registration.
- **India VIX** (rows start 2 Nov), **BANKNIFTY**, **the chain-only days 20 Aug–19 Sep** for R and the straddle null:
  that last one is the cheapest next check with data on disk.
- **v2's first fold.** ρ̂ had no data, so F1 abstained there. A forward start has the same cold start unless it is
  seeded with these 25 days (a choice for her).

## 6. Variant ledger and deflation

- **Run on this record:**
  - **70 by the house** (grids 36, filters 16, C 4, v0 2, frozen 1, post-hoc 7, corrected 2, buy/sell runs 2);
  - **15 by me** (v2 core 1, ablations 6, nulls 8, one of which was declared but not run: the first-hour naive null);
  - **85 in total.**
- **Expected best-of-N noise t = √(2 ln 85) = 2.98.** v2 core's t per day is 2.84, so **not cleared**.
- Bootstrap intervals and p-values in this file are undeflated research measurements. Nothing here goes on her screen
  as a probability.

## 7. The known traps, and how each was checked

| trap | check | result |
|---|---|---|
| causal (the cache) | `causal_check2.py`: fresh `jarvis.build(upto)` vs the cached per-minute fields, 7 day × index pairs × cuts 09:50 / 13:00, incl. both roll days and 0-DTE days | all identical |
| causal (v2's layer) | `causal_v2.py`: each day cut at 10:15 / 11:40 / 13:30 (later minutes, snapshots and pushes removed) must make the same entries, expressions, lots and refusals | 18 of 18 identical |
| moving-band yardstick | ρ̂'s yardstick is the implied move, frozen at entry; the R exit's u3 / d3 is her band by design | no moving yardstick in a learned number |
| window before or past the entry | ρ̂ from earlier folds' trades, entry → exit only; RV trails the decision minute; capacity ends at the fill minute; R uses risk planned at entry | — |
| one stream counted 3× | direction comes from the leg alone; F1 and F2 share ATM IV in their denominators (a partial overlap, disclosed); F3 is the clock | F2 added 0.3 R (§3), no double counting showed |
| first-minutes self-rank | intraday RV only after 6 five-minute returns (≥ 09:50); A at 09:27–09:49 uses the prior day's RV alone; B's speed after 11:00 | no self-ranked rate read |
| futures roll at 27 Oct (and 29 Sep) | RV on spot (no futures roll); stops within one contract per day; causal_check2 identical on both roll days | 5 v2 trades flagged roll (−1.5 R total) |

## 8. Forward kill conditions (numbers; per index and per setup, from the first forward day)

| # | rule |
|---|---|
| F-K1 | **A, one market:** at 40 forward A bets (dedup), R sum ≤ 0 or fewer than 18 wins → KILL A |
| F-K2 | **Expression:** at 20 A bets, if v2's unpicked expression (logged beside every row) leads by ≥ 5 R → the engine goes to her |
| F-K3 | **B and C:** at 30 bets each, R sum ≤ 0 → KILL (no evidence of direction on the record: p 0.15 / 0.44) |
| F-K4 | **R (the fly):** already failed as registered; it stays in shadow, and only a new registration (the 10:00 straddle on the ROTATION gear with defined wings) may replace it, judged on 60 rotation days |
| F-K5 | **Risk model:** 3 of any 20 trades losing more than 1.5× planned → halt and re-price (the vol bump) |
| F-K6 | **Day / drawdown:** −2 bets in a day → flat for the day; −6 R from peak → stop, her review |
| F-K7 | **CUSUM (L3):** S ≥ 5 R on a setup → pause for review (power stated in DESIGN §6) |
| F-K8 | **Chain:** any live decision whose reads differ from the evening replay → stop until fixed |
| F-K9 | **Data:** > 30 blind minutes in 09:27–10:00 → no A that day, logged "could not see" |
| F-K10 | **0 DTE:** a sold 0-DTE structure losing ≥ 2 R → no short premium on 0 DTE until she signs |
