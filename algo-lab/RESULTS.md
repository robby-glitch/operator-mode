# RESULTS.md — what the replay found (1 Nov 2026, Sunday)

Companion to `ALGO.md` (the rules, frozen at **2026-11-01 13:31:44 IST**, ALGO.md sha256 prefix `8c133ceb71205ff4` at the
stamp). Everything below is **[M]** from `replay.py` over the causal feature cache unless marked [I]. Fills are recorded
bid / ask at the next minute's first chain snapshot; zero brokerage; the spread paid. Counts and sums only. **Under 15 rows
in a cell = INCONCLUSIVE**, and that is nearly every cell: 25 days × 2 indices gives at most one first-hour trade a day.

Rows: `out/trades_frozen_all.jsonl` / `.csv` (every trade, with the minute's reads), `out/trades_frozen_all_skipped.jsonl`
(every refusal with its reason). Logs: `out/run_frozen_*.log`, `out/run_corrected_*.log`, `out/run_posthoc_*.log`.

---

## 1. The headline — the FROZEN rules, as stamped (premium points of the option; futures points of the underlying; R from the declared stop; ₹ at the row's 2–5 lots)

| set | days | n | W / L | premium pts | without the best | underlying pts | R sum (mean) | ₹ | verdict |
|---|---|---|---|---|---|---|---|---|---|
| **IN-SAMPLE** 22 Sep → 16 Oct | 16 | **21** | 12 / 9 | **+560.5** | +379.4 | +1,207 | +17.9 (+0.85) | +132,945 | n ≥ 15 (pooled over setups and indices) |
| **HOLD-OUT** 19 → 30 Oct | 9 | **16** | 7 / 9 | **−103.6** | −308.8 | −108 | +3.6 (+0.23) | +38,272 | n ≥ 15 (pooled) |

**The frozen rules did not carry.** Premium went from +560 in-sample to −104 on the hold-out. Two causes are named in §3; both
are visible in the rows, neither is "the market changed".

### 1.1 Per index

| set · index | n | W / L | premium | wo best | underlying | R sum (mean) | ₹ | verdict |
|---|---|---|---|---|---|---|---|---|
| IN · NIFTY | 12 | 8 / 4 | +346.5 | +248.8 | +642 | +12.1 (+1.01) | +111,545 | INCONCLUSIVE |
| IN · SENSEX | 9 | 4 / 5 | +214.0 | +32.9 | +565 | +5.8 (+0.65) | +21,400 | INCONCLUSIVE |
| HOLD · NIFTY | 6 | 4 / 2 | +196.8 | +99.9 | +328 | +5.2 (+0.86) | +63,976 | INCONCLUSIVE |
| HOLD · SENSEX | 10 | 3 / 7 | **−300.5** | −505.6 | −436 | −1.6 (−0.16) | −25,704 | INCONCLUSIVE |

NIFTY held in both sets; SENSEX is where the hold-out bled (§3b). The ₹ column is NIFTY-weighted (lot 65 vs 20), which is why
₹ is positive while points are negative.

### 1.2 Per side and per structure (the frozen expression only SELLS; buy vs sell is in §4)

| set · structure | n | W / L | premium | wo best | underlying | R sum | verdict |
|---|---|---|---|---|---|---|---|
| IN · short CALL (▼ days) | 11 | 8 / 3 | +528.1 | +347.1 | +1,196 | +17.0 | INCONCLUSIVE |
| IN · short PUT (▲ days) | 10 | 4 / 6 | +32.4 | −61.2 | +11 | +0.9 | INCONCLUSIVE |
| HOLD · short CALL | 6 | 3 / 3 | +236.8 | +31.7 | +293 | +3.1 | INCONCLUSIVE |
| HOLD · short PUT | 10 | 4 / 6 | −340.4 | −437.4 | −401 | +0.5 | INCONCLUSIVE |

The record is bearish (the oi-lab caveat again): short calls on ▼ days did the work in both sets; short puts on ▲ days were
flat in-sample and lost on the hold-out.

### 1.3 Per setup

| set · setup | n | W / L | premium | wo best | underlying | R sum (mean) | verdict |
|---|---|---|---|---|---|---|---|
| IN · A first-hour ride | 7 | 5 / 2 | +418.6 | +237.5 | +1,048 | +10.5 (+1.51) | INCONCLUSIVE |
| IN · B afternoon leg | 6 | 3 / 3 | +78.7 | −14.9 | +67 | +3.3 (+0.54) | INCONCLUSIVE |
| IN · C zone fade (§1d-gated) | 8 | 4 / 4 | +63.2 | +20.2 | +92 | +4.1 (+0.51) | INCONCLUSIVE |
| HOLD · A | **2** | 1 / 1 | +33.4 | −63.5 | +99 | +1.5 | INCONCLUSIVE — and the reason A fired only twice is §3a |
| HOLD · B | 9 | 4 / 5 | −116.2 | −321.4 | −113 | +3.0 (+0.33) | INCONCLUSIVE — §3b |
| HOLD · C | 5 | 2 / 3 | −20.8 | −60.7 | −94 | −0.9 (−0.17) | INCONCLUSIVE |

### 1.4 Expiry day

| set · DTE | n | W / L | premium | wo best | underlying | verdict |
|---|---|---|---|---|---|---|
| IN · 0 DTE | 5 | 2 / 3 | +160.4 | −20.7 | +590 | INCONCLUSIVE |
| IN · DTE > 0 | 16 | 10 / 6 | +400.1 | +302.4 | +616 | n ≥ 15 (pooled) |
| HOLD · 0 DTE | 4 | 1 / 3 | −109.3 | −201.6 | −235 | INCONCLUSIVE |
| HOLD · DTE > 0 | 12 | 6 / 6 | +5.7 | −199.5 | +127 | INCONCLUSIVE |

A sold 0-DTE option is the algo's sharpest edge and its sharpest knife: SENSEX 29 Sep A +181 (CE 214.5 → 33.45 by 14:29) and
NIFTY 19 Oct B +92 (CE 98.8 → 6.45) against SENSEX 22 Oct B **−175 in 28 minutes** (PE 197 → 373 when a 536-pt leg flipped).

---

## 2. Every setup-A row (both sets, the frozen rules; the four hold-out rows the `flips0` filter refused are in §3a)

| set | idx | day | call | dir | leg pts | z | flips | writers ±7 | Sides | W / A | sold | entry → exit | premium | underlying | R | exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| IN | NIFTY | 28 Sep | 09:36 | ▼ | 104 | −2.1 | 0 | DOWN | BACKED | 5 / 0 | CE 22800 | 158.75 → 84.35 | **+74.4** | +88 | +2.10 | TIME 15:00 |
| IN | NIFTY | 06 Oct | 09:56 | ▲ | 108 | 2.0 | 0 | UP | REAL | 5 / 0 | PE 22700 | 80.75 → 99.25 | −18.5 | −34 | −0.48 | STOP (0 DTE) |
| IN | NIFTY | 08 Oct | 09:43 | ▼ | 106 | −2.6 | 0 | BACK | CAPPED | 3 / 0 | CE 22400 | 172.6 → 74.85 | **+97.8** | +227 | +2.44 | TIME 15:00 |
| IN | NIFTY | 12 Oct | 09:53 | ▼ | 178 | −1.7 | 0 | DOWN | CAPPED | 3 / 0 | CE 22450 | 120.55 → 48.5 | **+72.0** | +122 | +1.38 | record ends 13:41 |
| IN | NIFTY | 13 Oct | 09:40 | ▲ | 152 | 2.2 | 0 | ? | REAL | 4 / 2 | PE 22600 | 87.6 → 71.2 | +16.4 | +38 | +0.26 | record ends 10:01 (0 DTE) |
| IN | SENSEX | 24 Sep | 09:46 | ▼ | 159 | −1.7 | 0 | DOWN | REAL | 5 / 1 | CE 74100 | 214.5 → 33.45 | **+181.1** | +561 | +4.92 | 0 DTE 14:30 |
| IN | SENSEX | 08 Oct | 09:43 | ▼ | 170 | −2.6 | 0 | DOWN | CAPPED | 3 / 0 | CE 72200 | 203.0 → 207.6 | −4.6 | +44 | −0.08 | opposite TREND leg (0 DTE) |
| HOLD | NIFTY | 29 Oct | 09:54 | ▲ | 138 | 1.8 | 0 | BACK | FLAT | 4 / 2 | PE 22800 | 173.0 → 76.05 | **+97.0** | +202 | +2.33 | TIME 15:00 |
| HOLD | SENSEX | 21 Oct | 09:35 | ▲ | 260 | 2.4 | 0 | ? | REAL | 4 / 0 | PE 74800 | 393.4 → 456.95 | −63.5 | −104 | −0.87 | STOP |

In-sample the filter `flips0` refused 5 Oct NIFTY (▲ 09:46, writers PAUSED, Sides CAPPED: −31.6 / −58f) and 1 Oct SENSEX
(▲ 09:32, flips 4, 0 DTE: −54.6 / −68f) — both losers, which is how it got chosen (ALGO §7). Read §3a before believing it.

---

## 3. Why the hold-out failed — two named causes, each with its labelled post-hoc run

**Nothing below changes the headline in §1.** These runs were made AFTER the freeze and are labelled post-hoc. They are
here so the next registration starts from the right place.

### 3a. `flips0` is dead (a filter chosen on two rows did not carry)

`flips` counts every PALAT of the day including the opening's 40-pt swings. On the hold-out the first TREND leg of the day
arrived with flips ≥ 1 on 4 of 5 early-call days, so the filter refused them:

| idx | day | call | dir | flips | what the trade would have done (frozen exit / expression) |
|---|---|---|---|---|---|
| NIFTY | 19 Oct | 09:27 | ▼ 189 | 1 | CE 22950 107 → 205 **−98.2** / −77f, STOP in 6 min (0 DTE) — the atlas's −77 |
| NIFTY | 21 Oct | 09:56 | ▼ 103 | 1 | CE 22950 214 → 74.8 **+139.2** / +320f, TIME 15:00 — the atlas's +284 day |
| NIFTY | 23 Oct | 09:55 | ▼ 105 | 5 | CE 22600 198 → 180 +18.5 / +32f, opposite TREND leg 13:42 |
| NIFTY | 26 Oct | 09:54 | ▲ 115 | 3 | PE 22600 112.5 → 108.4 +4.1 / +32f, opposite TREND leg 11:14 (late start 09:32) |
| SENSEX | 29 Oct | 09:54 | ▲ 176 | 8 | PE 73600 254 → 7.85 **+246.4** / +569f, 0 DTE 14:30 |

**Post-hoc, `--filters none`, HOLD-OUT, setup A: n 7, 5 / 2, +343.5 premium (+97.1 without the best), +974 underlying, R +8.1
(mean +1.15).** In-sample the same: n 9, 5 / 4, +332.4 (+151.3), +922f, R +8.6. The first-hour ride without the filter is
positive in BOTH sets, each n < 15. **Verdict on `flips0`: KILLED on the hold-out.** The lesson is the atlas's own warning
in reverse: a tell that removed two in-sample losers removed three hold-out winners.

### 3b. A unit bug in B's SENSEX "young leg" cap (mechanical; fixed in `replay.py` after the stamp)

The frozen code scaled the 120-pt cap for SENSEX by `round(spot / 7000)` = ×10 instead of the SENSEX / NIFTY price ratio
×3.2. So 536-pt (22 Oct, −175 / −222f, 0 DTE) and 672-pt (23 Oct, −217 / −370f) SENSEX legs were taken as "young". With the
unit corrected (`sensex_ratio = 3.2`), nothing in-sample changes (no in-sample SENSEX B leg fell between 384 and 1,200 pts) and
the hold-out reads:

| run | set | n | W / L | premium | wo best | underlying | R sum (mean) |
|---|---|---|---|---|---|---|---|
| corrected unit, frozen filter | HOLD | 14 | 7 / 7 | +289.1 | +84.0 | +484 | +5.6 (+0.40) |
| &nbsp;&nbsp;HOLD · B | | 7 | 4 / 3 | +276.5 | +71.3 | +479 | +5.0 (+0.72) |
| &nbsp;&nbsp;HOLD · SENSEX · B | | 4 | 2 / 2 | +161.3 | −43.8 | +316 | +0.9 |
| **corrected unit + no `flips0`** (what I would carry forward; POST-HOC) | **HOLD** | **19** | 11 / 8 | **+599.2** | +352.7 | +1,359 | +12.2 (+0.64) |
| &nbsp;&nbsp;same | IN | 21 | 12 / 9 | +492.8 | +311.8 | +1,117 | +17.0 (+0.81) |
| &nbsp;&nbsp;HOLD · NIFTY | | 10 | 7 / 3 | +260.5 | +121.3 | +635 | +7.8 |
| &nbsp;&nbsp;HOLD · SENSEX | | 9 | 4 / 5 | +338.7 | +92.2 | +725 | +4.5 |
| &nbsp;&nbsp;HOLD · A / B / C | | 7 / 7 / 5 | 5-2 / 4-3 / 2-3 | +343.5 / +276.5 / −20.8 | | | |

Both sets positive, both pooled n ≥ 15 only across setups and indices; every honest cell is INCONCLUSIVE. **That line is a
hypothesis for the forward log, not a result.**

---

## 4. The alternatives on the hold-out (post-hoc, labelled; the frozen-as-stamped rules otherwise)

| alternative | HOLD n | W / L | premium | wo best | underlying | R sum |
|---|---|---|---|---|---|---|
| frozen (stop · sell 1-step ITM · 15:00 · flips0) | 16 | 7 / 9 | −103.6 | −308.8 | −108 | +3.6 |
| exit trail (1U pullback + 2R breakeven lock) | 16 | 7 / 9 | −103.6 | −308.8 | −108 | +3.6 |
| exit PALAT (the atlas's trade) | 16 | 7 / 9 | −99.2 | −304.3 | −185 | +3.3 |
| expression sell ATM | 16 | 7 / 9 | −112.2 | −299.2 | −108 | +3.0 |
| expression BUY same side ATM | 16 | 6 / 10 | −181.6 | −408.5 | −123 | +4.9 |
| close 15:20 instead of 15:00 | 16 | 7 / 9 | −109.5 | −306.4 | −134 | +3.6 |

No exit, expression or clock rescues the frozen run; only §3's two causes do. **Buy vs sell:** the buyer's line lost more on the
hold-out (−182 vs −104) and won more in-sample only through one 0-DTE SENSEX row (ALGO §7). **Her 15:00 practice costs
nothing on this record** (+332 vs +331 in-sample; −104 vs −110 hold-out): keep it.

---

## 5. Setup C, the §1d gate, and the ungated kill

| run (in-sample, C alone) | n | W / L | premium | underlying | R sum (mean) | verdict |
|---|---|---|---|---|---|---|
| zone touch, NO gate, stop 0.5U, target VWAP | **46** | 12 / 34 | **−473.8** | −531 | −24.6 (−0.53) | n ≥ 15: **LOSES** — "selling any upper band", reproduced on options |
| zone touch + §1d gate (defending front BUILDING) | 11 | 5 / 6 | −5.7 | −105 | +2.7 (+0.24) | INCONCLUSIVE |
| &nbsp;&nbsp;short CALL (u2 fade) | 5 | 3 / 2 | +40.3 | +3 | +3.8 | INCONCLUSIVE |
| &nbsp;&nbsp;short PUT (d2 fade) | 6 | 2 / 4 | −46.0 | −108 | −1.2 | INCONCLUSIVE |
| hold-out, gated (inside the full machine) | 5 | 2 / 3 | −20.8 | −94 | −0.9 | INCONCLUSIVE |

The gate's value is in what it REMOVES (35 of 46 in-sample touches, the bulk of the loss), not in what it keeps. Her zone, on
this record, is a place to NOT sell unless the front is defending — and even then it is flat. The effort stamp (`lam_x`, the
oi-lab survivor) is on every C row; it was None on 22–28 Sep (that book has no volume) and 0.3–0.7 on the rows that have it,
never ≥ 2 at a fade — too few to read.

---

## 6. Measurement checks (what was checked, so the numbers mean something)

- **Causal:** `causal_check.py` — the per-minute fields read by the algo are identical between `build(upto=11:00)` and the
  full build on 21 Oct NIFTY (103 minutes); `pushes.p15 / p30` are the only differing fields and are not read; outcome fields
  of the frame (`pauses.after`, live logs) are not cached.
- **Fills:** every fill is a recorded bid / ask (`q_first`), never an LTP; 0 rows filled on a quote the record did not show;
  rows with no quote within 3 minutes are in `*_skipped.jsonl` (none in the frozen runs).
- **Roll:** one contract per book day; 29 Sep and 27 Oct recorded the expiring future (rows flagged `roll`: SENSEX 29 Sep C
  −24.7, NIFTY / SENSEX 27 Oct C −16.7 / −35.9, SENSEX 27 Oct B −20.1). Futures OI is never a vote.
- **Self-rank / warm-up:** A never reads speed or effort (both warm after 09:45 / 10 bars); B reads speed after 11:00 only.
- **Windows:** outcomes start at the fill minute; MFE / MAE are between fills; no window reaches before the entry.
- **One stream once:** each gate uses one read per family; the WITH / AGAINST count is stamped, never a gate.
- **Band yardstick:** A's trigger is the leg's absolute points (≥ 100 + TOOT before 10:00); C's touch is the moving band by
  design (it IS her zone) and only after 10:00.

---

## 7. Untested (and why)

- **The chain-only days (20 Aug → 19 Sep)** as a second out-of-sample for the §1d gate: not run (time); the gate's count on
  those days is the cheapest next check (`fronts.py` on the chain alone; no book needed).
- **India VIX:** no rows exist before 2 Nov. **BANKNIFTY:** not readable (G14).
- **The ADD at the first HOLD**, **the index pick**, **the 0-DTE buy flip**, **FADE → RIDE at VWAP** (ALGO §8): candidates, no rows.
- **Fills at prop size** (the rows are 2–5 lots at the touch), **event days**, **a gap through the stop**, **the model's voice**.
- **The leg detector's thresholds out of sample** (set on 19–30 Oct): the hold-out is in-sample for them (ALGO §0).

---

## 8. What would kill it — forward kill conditions, as numbers (per index, from the first live day the CARD logs them)

| # | rule | the number |
|---|---|---|
| K1 | **Setup A, per index:** at n = 20 forward A rows, fewer than **10** with premium > 0 → KILL A on that index. (Record so far, no filter: 10 of 16 across both indices.) |
| K2 | **Setup A, per index:** at n = 20, the sum of premium pts **without the best row ≤ 0** → KILL. (Record: +151 in, +97 hold, each n < 10.) |
| K3 | **Setup A drawdown:** **3 consecutive** STOP exits at ≤ −0.8R → pause A for 5 sessions and review the first-hour reads. |
| K4 | **Setup B, per index:** at n = 20, fewer than 10 premium-positive rows, or sum without best ≤ 0 → KILL. The SENSEX cap stays at 384 pts (3.2 × 120); a SENSEX B leg over 384 pts at the call is a bug, not a trade. |
| K5 | **Setup C:** at n = 15 gated fades, R sum ≤ 0 → KILL C (the ungated fade is already dead: R −24.6 on 46). |
| K6 | **Expression:** at n = 20 A rows, if "buy same side ATM" (logged beside every row as the shadow line) beats "sell 1-step ITM" by **≥ 100 premium pts**, the expression goes to her for signature. |
| K7 | **0 DTE:** any single sold-0-DTE row losing ≥ **3R** → no new sold option on 0 DTE after 11:00 until she signs otherwise. |
| K8 | **The chain:** any live A trigger minute whose CARD reads differ from the evening replay's reads at that minute → the causal chain broke; stop everything and fix before the next session. |
| K9 | **The gate:** if the §1d-gated C fires more than **3 times a day** on any index, the fronts read is broken (it fired 0–2 a day on the record). |
| K10 | **Blind:** a day with > 30 blind minutes between 09:27 and 10:00 → no A that day, logged as "could not see", never as a loss or a win. |

---

## 9. Without her 15:00 practice

`--close_at 15:20`: in-sample +331 vs +332, hold-out −110 vs −104 premium pts (one row differs each). The 15:00 close costs
nothing on this record; the last 20 minutes added −2 to −6 pts. Keep her practice; nothing to decide.
