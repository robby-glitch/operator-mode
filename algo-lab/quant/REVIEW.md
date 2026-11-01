# REVIEW.md — a senior quant's teardown of the demo algo (1 Nov 2026)

Every number is **[M]** with the command that made it, or **[I]**. All runs are read-only on `tapemap/` and the demo's files.
Commands run from `algo-lab/quant/`: `python teardown.py` → `out/teardown.json` (sections named below);
`python causal_check2.py` → `out/causal_check2.txt`; `python replay2.py --all` → `out/v2_core_*`.
"The demo" below means the corrected rules without the flips filter (`replay.py --filters none`, SENSEX cap ×3.2). That is
the line its author would carry forward: 40 trades over 25 days × 2 indices.

**What the demo got right, and it is more than most:** every read is causal, and the check holds on 14 more day × cut
pairs I ran (both roll days and three 0-DTE days, all fields identical [M, causal_check2]). Fills are recorded bid/ask,
never LTP. NO TRADE is the default state. It disclosed its contamination and wrote kill rules before going live. The flaws
below are the ones that cost money, not style points.

---

## Ranked by what they would cost

### 1. Nothing on disk tests the edge, and the result does not clear its own multiple-testing bar

- **Contamination, all three at once.**
  - The first-hour TREND shape was found by the atlas on all 25 days.
  - `legs.py`'s thresholds were set on 19–30 Oct, the hold-out.
  - The line now carried forward (no flips filter, unit fixed) was chosen after the hold-out was read.
  - **So no day on disk is out-of-sample for setup A.**
- **The variants tried on this record [M, teardown `multiple_testing`]:**
  - the A and B grids: 18 + 18;
  - filters: 8 + 8;
  - C: 4;
  - v0: 2;
  - post-hoc runs: 7 + 2 + 2;
  - the frozen run: 1.
  - That is **70**. Mine add 15, for 85 in total.
- **The bar.** The best of 70 noise strategies has an expected t of about √(2 ln 70) = **2.91**.
- **The demo's t, three ways:**
  - per trade: **2.73**;
  - per day, R summed by day: **2.86**;
  - on correctly priced risk (§2): 2.79.
  - **All three fall below 2.91.**
  - The day-block bootstrap puts 95% of the total at +10.3 to +49.4 R. That interval is not deflated, and it is in-sample.
- **Cost:** the whole book would be deployed on a rule that is not yet distinguishable from the best of 70 tries.
- **Fix:** forward shadow, plus a sequential test (DESIGN §6).

### 2. Risk is mis-priced and the sizing is fictional

- **The size never moved [M, teardown `sizing`].**
  - **39 of 40 trades sat at the 5-lot clamp**, so "₹20,000 per R" never sized a trade.
  - The risk each trade actually declared ranged from **₹1,327 to ₹17,030** (median ₹6,552), a 13× spread.
  - P&L was therefore driven by which trades happened to carry big risk, not by the signal.
- **The risk model understates loss [M, teardown `stop`].** `R_prem = |Δ| × stop distance × 1.25` understates the
  loss at the stop. Repricing with Black-76 (the leg's own IV, ×1.1 for short gamma, plus the exit spread) gives a median
  of **1.29×** the demo's R_prem, and up to **4.68×**.
- **Stops overshot.**
  - Of 14 STOP exits, **4 lost more than 1R**: −1.87, −1.37, −1.21, −1.21.
  - The worst was NIFTY 19 Oct A, a 0-DTE short call: **−1.87 R = ₹−31,899 at 5 lots**, 1.6× the per-trade budget.
- **Cost:**
  - Restated on correctly priced risk, the demo's +29.2 R is **+22.2 R** (₹444k at ₹20k per R, not ₹584k) [M, RESULTS §1].
  - As traded at 5 lots it made ₹238,620. At its own declared R it would have made ₹584,400.
  - The gap between those two is the sizing error.

### 3. One fixed expression for every condition: the greeks were ignored

- **The demo picked the expression with a fixed rule:** always sell one step ITM.
  - The difference between buying and selling the same signal is gamma against theta, so it is decided by one thing:
    did the underlying move more or less than the option market implied over the hold?
- **Measured on the 40 paired trades** (same entry and exit, buy ATM vs sell one step ITM) [M, teardown
  `buy_minus_sell_by_move_ratio`]:

| realised ÷ implied move over the hold | n | buy beat sell | buy − sell, ₹ per lot |
|---|---|---|---|
| < 0.7 | 15 | 2 | **−9,395** |
| 0.7 – 1.3 | 10 | 3 | +169 |
| > 1.3 | 15 | 10 | **+15,331** |

- **That is textbook convexity.** It is also exactly the "engine picks the expression" rule she asked for: forecast the
  move against the implied move, then choose the greek.
- **0 DTE [M, teardown `dte0_short_gamma`].**
  - At 5 lots the sold options carried **₹16–24k of short gamma per 1% move**, against ₹8–14k of theta per day.
  - One fast leg erases a week of decay, which is what 19 Oct did.
- **Cost:**
  - On correctly priced risk, buying ATM on every signal made **+47.4 R** against selling's +22.2 R.
  - That is post-hoc and an upper bound, since nobody knew in advance which days would move.
  - v2's causal version recovered part of it (§RESULTS).

### 4. Premium points were pooled across two indices with different units

- **The units differ [M, teardown `units`].**
  - SENSEX trades averaged **1.58×** NIFTY's absolute premium points.
  - SENSEX supplied 47% of the pooled points (512 of 1,092) but **21% of the rupees per lot** (₹10.2k of ₹47.9k).
- **What it distorted.** The headlines ("+599 vs −104", "SENSEX bled") mixed currencies, which overstated the SENSEX
  hold-out loss and the SENSEX B fix.
- **Cost:** the wrong lessons. The demo's own ₹ column was NIFTY-weighted for a different reason: 65-unit vs 20-unit
  lots at 5 lots each.
- **Fix:** report R on priced risk and ₹ per lot. Never pool points.

### 5. NIFTY and SENSEX are one market, booked as two bets

- **Correlation [M, teardown `correlation`].** Five-minute spot returns correlate at **0.97** (n 1,575).
- **Doubled bets.**
  - Both indices traded on 12 days.
  - On **7** of them it was the same setup in the same direction: double exposure to one move, counted as two
    independent trades.
- The daily R correlation across indices is −0.04, but on n 12 that is noise from different strikes and stops. It is not
  diversification of the market move.
- **Cost:** real risk on those 7 days was 2× the stated budget, and the effective n is smaller than 40.
- **v2:** one bet per market. 9 duplicates were refused, at a cost of 2.85 R on this record [M, RESULTS §3]. That cost
  is the price of not doubling.

### 6. The record is a down-drift regime, and the sell side earned its beta

- **The market [M, teardown `regime`, `null_short_*`].** NIFTY moved −1.65% from the first replay day to the last;
  SENSEX −0.6%.
- **The demo by side:**
  - short calls on ▼ days: **+23.1 R** (n 19);
  - short puts on ▲ days: **+6.1 R** (n 21).
- **The null model.** A dumb rule with no signal (sell the one-step-ITM CE at 09:30 every day, hold to 15:00):
  - made **+₹62,983 per lot** (25 of 41 days won);
  - the same thing on the PE side made **−₹65,445**.
  - **The demo's +₹47,938 per lot is below the short-call null.**
- **The direction test (sign-flip permutation, 20,000 draws, magnitudes and exits held):**
  - **A: p = 0.016** (n 16), so the first-hour direction call has some evidence;
  - B: p = 0.15 (n 13), no evidence;
  - C: p = 0.44 (n 11), no evidence.
  - All in-sample, and none deflated.
- **Cost:** in an up-drift month the short-call half of the evidence turns into a short-put half that has lost on this
  record.

### 7. A stop on the underlying cannot protect a sold option from vega and gamma

- **The demo's stop.** The PALAT line is checked on futures; the option is filled at the next snapshot.
- **The demo assumes no gap, no IV jump and no gamma acceleration.** All three happened:
  - the 4 stops past 1R (§2);
  - SENSEX 22 Oct B: PE 197 → 373 in 28 minutes.
- **The mismatch.** For a short option the loss at the stop is convex in distance and grows with IV. A linear R
  understates it most where it matters: 0 DTE and fast legs.
- **v2:**
  - reprices the stop with Black-76 and a vol bump;
  - adds a 1.5× mark-loss risk cap, a desk control and not a trading exit (it never bound on this record);
  - sells only spreads on 0 DTE after 11:00.
  - The worst v2 loss is still **−1.97 R** (NIFTY 19 Oct, a 0-DTE short call sold before 11:00). A gap through a stop
    cannot be priced away; it can only be sized.

### 8. Kill rules count trades, so a broken rule bleeds for months

- **The demo's clock [M, teardown `kill_clock`].**
  - K1 and K2 need n = 20 A rows per index. A fires 0.44 a day on NIFTY and 0.20 a day on SENSEX.
  - That is **~45 sessions (NIFTY) and ~100 sessions (SENSEX)** before the first verdict.
- **What is missing:**
  - a daily or portfolio loss limit;
  - a drawdown halt;
  - fill-drift and spread-drift monitors;
  - a data-health kill on the chain.
  - K8 (replay ≠ live) and K10 (blind) are good and kept.
- **Cost:** with the R standard deviation at **1.69** per trade [M], a rule with zero edge can run −10 R before K1 can
  even fire.
- **v2:** process kills from day 1, a −2-bet day stop, a −6 R drawdown halt, and a CUSUM on R (DESIGN §6).

### 9. The cost model is honest, but capacity at depth cannot be measured

- **Spreads [M, teardown `fills`].**
  - The spread paid was **2.0%** of gross on NIFTY and **5.3%** on SENSEX.
  - No entry filled more than 1 minute late. Costs are not the problem here.
- **Volume [M, teardown `capacity_*`].**
  - At 10% of the strike's last-5-minute volume, NIFTY entries could take a median of **4,852 lots** (min 730) and
    SENSEX **2,044** (min 188). Single legs near ATM are not capacity-bound at prop scale.
- **The gap: the chain records no bid/ask size,** so market impact at 100+ lots is unknown.
- **The fix is data, not code** (DESIGN §7).

### 10. Setup C has no evidence; the rotation-day money is in decay, not in the fade

- **C does not show an edge:**
  - its direction test is p = 0.44 [M];
  - in v2 it ran n 10, +3.8 R, p not tested.
- **The rotation-day decay [M, teardown `straddle_null`].**
  - The ATM straddle sold at 10:00 and bought back at 15:00 made **+₹19,762 per lot on the 24 ROTATION-gear days**
    (19 won), and **−₹35,536 on the 14 TREND days** (5 won).
  - ATM IV was 12.8% against 9.65% realised afterwards (IV above on 34 of 38 days).
- **What that says.** The seller's edge on her rotation days is variance premium, and the gear known at 10:00 separates
  it. **This was found on all 25 days, so it is a candidate for registration, not a result.**
- **v2's pre-registered version of it failed:** the iron fly, with zone and leg exits, ran n 10, **−0.8 R**, 1 win
  (RESULTS §2).

### 11. Code-level defects (none changed a published number, all would bite live)

- **A latent crash.** `replay.py:229`:
  `mark = (pos.entry_px - a) if pos.short else (b - pos.entry_px) if (a and b) else None` binds as
  `A if short else (B if ok else None)`. A short position with a missing ask raises `TypeError` mid-replay. It never
  occurred on the record; live chain gaps make it likely.
- **Futures points at the wrong minute.** `fut_pts` uses the decision minute's close (`per[i]['fc']`), not the futures
  price at the fill.
- **R ignores the spread.** `R_prem` leaves out the exit spread, so R on SENSEX is understated by ~5% of gross.
- **A stale quote can fill silently.** A quote up to 3 minutes old fills with no flag (0 occurrences).
- **A non-causal field sits in the cache.** `ctx.rv` (day level, "RV counts today" per NOTEPAD A208) is stored there;
  the demo never reads it. Anyone who reuses the cache must not.

---

## What it would have cost, summed

On the record, at ₹20,000 per bet [M, RESULTS §1]:

| what | ₹ |
|---|---|
| The demo as traded (clamped at 5 lots) | +238,620 |
| The demo at its own declared R | +584,400 |
| The same trades on correctly priced risk | **+444,093** (+22.2 R) |
| v2, walk-forward, same days | **+601,033** (+31.5 R, one bet per market) |

- The ₹157k difference is v2's sizing plus its expression choice. None of these numbers clears the deflated bar.
- **The real cost of the demo's flaws is not on this record. It is the forward months where:**
  - a 13×-dispersed size;
  - a doubled NIFTY + SENSEX bet;
  - and a one-way expression
  - meet an up-drift regime or a 0-DTE gap.
