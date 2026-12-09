# AUDIT_OI — every OI / option read, its test status (stopped early on Mary's word, 23 Oct 2026 ~09:45 IST)

Scope cut by Mary mid-morning: the harness is built and smoke-tested (`proto/features.py` → `proto/cache/`,
`proto/audit.py`), but the 38-day population / holdout run was **not** executed (it needs ~5 min of CPU, forbidden
during her live session). This file therefore has three parts: (1) the taxonomy, one line per read; (2) what *is*
measured — the 22 Oct 38-day study plus the harness smoke test on one day (8 Oct) and today's live run; (3) the queued
run, exactly as it would be executed. Verdict words: **measured** / **smoke only** (1 day, no verdict) / **queued** /
**not measurable here** (with the data that would). [M] measured, [I] inferred. Mechanisms and sources: `RESEARCH.md`.

## 1. Taxonomy — 62 reads in 11 families (audit key in brackets)

**P — Positioning**
- P1 PCR (OI; window / ±2 / ±4; 3 threshold pairs; direct vs contrarian) [PCR-pcr*] — queued (coverage-gated).
- P2 PCR (volume, cumulative and 10-min) [PCR-vpcr*] — queued.
- P3 ΔPCR 10/30 min [PCR-change] — queued.
- P4 Walls = max-OI strikes; position inside [put wall, call wall]; touch test [WALL-RANGE, LEVELS] — queued.
- P5 Wall migration / OI shift (MenthorQ shift rule) [WALL-SHIFT] — queued.
- P6 Wall unwinding near price = breakout (Quantsapp) [WALL-UNWIND] — queued.
- P7 OI-weighted strikes / OI-implied range (Bhuyan-Chaudhury) [OI-WEIGHTED] — queued.
- P8 Max pain (any time / expiry pm; toward / away) [MAXPAIN, NEAR-MAXPAIN-EXP] — queued; IIMB: no effect on NSE stocks.
- P9 Fresh OI at a near-empty strike [FRESH] — queued.
- P10 OI concentration HHI (sign-free pin candidate) [OI-HHI, GAMMA-HHI] — queued.
- P11 Trapped inventory ratio (continuation vs reversal) [TRAPPED] — queued; **measured descriptively** 22 Oct (explained two pops).
- P12 Abnormally high total OI (leverage) — description only (needs a fixed strike set across days).
- P13 Expiry-isolated / monthly walls — **not measurable**: one expiry recorded (needs next expiry, ~34 keys).
- P14 Multi-strike OI chart — descriptive tool behind P5/P9/F3.

**F — Flow (OI change)**
- F1 Futures price × OI quadrant [FUT-QUAD]; at extremes [EXT-FUT] — **measured** (38 days, below) + queued (holdout).
- F2 Four-class buildup on options, premium × OI [BUILDUP] — queued.
- F3 Writer lead ΔPE vs ΔCE, W 5–30, 3 thresholds, direct/contrarian [WRITER-LEAD] — queued.
- F4 Writers vs buyers from the delta-stripped premium residual [RESIDUAL] — queued; **measured** 22 Oct that IV contaminates it.
- F5 OI spurt: one strike ≥ 40/60 % of a side's new OI near price [SPURT] — queued.
- F6 OI velocity / acceleration at ATM [OI-ACCEL, OI-ACCEL-STATE] — queued; jerk is noise by construction (63-s OI clock [M]).
- F7 Volume/OI churn [CHURN] — queued.
- F8 OI-vs-price divergence (30-min lead while price flat) [WRITER-LEAD: DIVERGENCE] — queued.
- F9 Aggressor-signed option flow (Hu OOI, HIRO, net premium) — **not measurable** (snapshots); live: quote-rule on Upstox `full` ticks or BVC.
- F10 Sweeps / blocks — not applicable (single venue).
- F11 Big prints at the band — flow instance (`flow/`).

**D — Dealer / hedging**
- D1 Signed GEX regime, dealer convention [GEX-SIGN]; day-level [DAY-TYPE] — queued.
- D2 Gamma flip, dealer vs Indian-writer sign [GFLIP, LEVELS] — queued.
- D3 Absolute gamma / key gamma strike / gamma HHI [KEY-GAMMA, NEAR-KEY-GAMMA, GEX-ABS] — queued.
- D4 Gamma-weighted walls — same strike as OI walls inside ±8 [M, 8 Oct]; covered by P4.
- D5 Call/put tilt (contrarian) [TILT] — queued.
- D6 DEX / writer book delta / FutEq [DEX] — queued.
- D7 Vanna flow (dealer vs writer convention) [VANNA] — queued (vanna from BS; IV-unit bug fixed [M]).
- D8 Charm flow, any time vs expiry pm [CHARM] — queued.
- D9 Real-time gamma / HIRO — **not measurable** (no prints).
- D10 Last-30-min hedging momentum by GEX sign (Baltussen) [SPECIAL] — queued (15:30–15:40 unrecorded).
- D11 Vol-control flows — out (no Indian data).
- D12 Post-expiry "unclench" — via DTE bucket in [DAY-TYPE] — queued.

**V — Volatility surface**
- V1 IV change vs price move (chase = fade) [IV-PRICE] — queued.
- V2 IV regime vs open [IV-REGIME] — queued.
- V3 IV rank / percentile (vs earlier recorded days) [SPECIAL] — queued; 252-day version needs EOD history.
- V4 Skew: 2-step smirk and 25Δ RR, 30-min change, direct vs Chordia-contrarian [SKEW] — queued.
- V5 IV vs OI per side (supply / demand) [IV-OI] — queued.
- V6 Straddle expected move used (×0.8 / 1.0 / 1.25) [EM-USED, EM-USED-STATE] — queued; 22 Oct: 99 % used at the 11:14 top [M].
- V7 Straddle decay / expansion; decay curve by DTE [STRADDLE-DECAY, SPECIAL] — queued.
- V8 Synthetic future vs futures (parity) [PARITY] — queued.
- V9 Term structure / forward vol / calendar skew — **not measurable** (one expiry).
- V10 ATM IV vs 30-min realised (VRP state) [VRP] — queued.
- V11 Event vol / IV crush — description only (no isolated event day).
- V12 Sticky-strike slope dIV/dS [SPECIAL] — **smoke only**: −2.0 vol pts per +1 % spot on 8 Oct [M].
- V13 Vol of vol / VVIX — not measurable (no liquid India VIX options).

**X — Pinning / expiry**
- X1 Pin to max pain / key gamma on expiry afternoon [NEAR-MAXPAIN-EXP, NEAR-KEY-GAMMA] — queued.
- X2 Expiry-day defence → fuel (DEFENDED by DTE) [EXT-DTE] — **measured** 22 Oct: DEFENDED highs held 14/23 on DTE 0, 7/10 DTE 1, 27/58 DTE 2+ (hypothesis).
- X3 "Gamma blast": realised range 15:00–15:29 by DTE [SPECIAL] — queued.
- X4 Straddle decay curve on expiry — V7.
- X5 Anti-cross-pinning (NIFTY on SENSEX expiry) — description only (n too small).
- X6 Charm bid into close — D8.

**T — Participant (EOD, 45 files 18 Aug–22 Oct [M])**
- T1 FII index-futures net stance and Δ → next day [PARTICIPANT] — queued (n ≈ 44).
- T2 Client vs Pro/FII option stance → next day [PARTICIPANT] — queued.
- T3 FII derivative statistics (₹ cr flows) — not on disk; downloadable.
- T4 Rollover % / cost of carry — **not measurable** (one futures contract).

**B — Basis / carry**
- B1 Basis change 10/30 min [BASIS] — queued; **measured** 22 Oct: 20–48 pts fut−spot, so every level is tagged spot/fut.
- B2 Roll-week drift flag [ROLL-WEEK] — **measured** 22 Oct (−4.9 % fut OI, no trend).

**C — Cross-index**
- C1 Agreement of writer lead / fut quadrant / IV-price / residual / buildup across the three indices [audit_CROSS] — queued.
- C2 Extreme-state agreement — **measured descriptively** 22 Oct (both turns caught on all three).
- C3 SENSEX expiry vs NIFTY — X5.

**R — Day type (first hour → afternoon continuation, VWAP crosses)**
- R1 both sides writing at open; R2 EM used by 10:15; R3 writer lead / PCR at 10:15; R4 GEX sign; R5 fut quadrant persistence; R6 IV vs open [DAY-TYPE] — queued; R1 **measured** 22 Oct: identical opening signature on a range day and a trend day.

**L — Levels (touch → rejected/broken vs plain strike lines)**
- L1 CE/PE wall, max pain, gamma flip, key gamma, CWS/PWS, fresh strikes, fut VWAP (spot-adjusted), PDH/PDL/PDC, day open [LEVELS] — queued.

**E — At the extremes (detector v2)**
- E1 OI state words [EXT-STATES] — **measured** 38 days (below); holdout re-run queued.
- E2 Futures leg [EXT-FUT]; E3 state × futures [EXT-COMBO]; E4 strong / persistent [EXT-STRONG]; E5 by DTE [EXT-DTE] — measured 22 Oct; holdout queued.
- E6 "OI speed into the ex-post pivot" — **measured and killed** (look-ahead: 40/40 slow pivots "held").

## 2. What is measured

**From the 22 Oct study (38 NIFTY days, 1,982 live-extreme episodes, no train/holdout split — `DETECTOR.md` §5):**
- No OI state at the fresh extreme separated holds from breaks at 30 min: DEFENDED highs 53 % held vs QUIET 59 %;
  DEFENDED lows 48 % vs QUIET 40 %; strong (x ≥ 3, share ≥ 50 %) and persistent (≥ 3 min) defence the same. Same on
  BANKNIFTY and SENSEX.
- The futures leg at highs did separate: fut OI flat + buyers hitting 66/93 held (71 %, median +17) vs new longs +
  buyers hitting 9/24 (38 %, median −30). At lows: new shorts + sellers hitting 23/41 (56 %) vs flat + sellers 44/111 (40 %).
- DEFENDED by DTE: near expiry defence held (14/23, 7/10), far from expiry it broke more often than not (27/58).
- Trapped inventory and ROLLING explained the recorded pops (22 Oct 11:07–11:14, 12:50–12:55; BANKNIFTY 10:34–10:40).
These are **descriptions with a stated pass bar**, not holdout-tested edges.

**From the harness smoke test (8 Oct 2026, NIFTY, one day — no verdicts, data facts only) [M]:**
- The strike window is **fixed by the opening subscription** (22150–22950 all day while spot fell to 22200: two
  strikes below spot by noon). Every two-sided read is coverage-dependent; the audit gates on ≥ 3 strikes each side.
- Chain IV is a fraction (0.13), not percent; greeks derived from it were 100× off before the fix.
- Sticky-strike slope −2.0 vol pts per +1 % spot; gamma flip (dealer conv.) leaves the ±3 % grid by noon on a trend day.
- Participant-wise OI: 45 trading days now on hand (22 fetched; 14 Sep, 2 Oct, 20 Oct = holidays).

**From today's live run (23 Oct, 09:17–09:37, all three indices)** — see the final read; the harness and the weave
ran on the live files read-only.

## 3. Queued — the run that was not executed (after 15:30 IST on any day, ~5 min CPU)

```
cd oi-lab/proto
python -X utf8 -I features.py ALL all          # 114 (index, day) caches, ~2 s each
python -X utf8 -I audit.py NIFTY               # audit_NIFTY.md/.json: 33 directional reads x ~190 variants, 13 state reads,
python -X utf8 -I audit.py BANKNIFTY           #   5 extreme tables, levels, day type, participant, special tables
python -X utf8 -I audit.py SENSEX
python -X utf8 -I audit.py CROSS               # cross-index agreement
```
Design (fixed before any result was seen): tune on 20 Aug–30 Sep (24 days), report on 1–22 Oct (14 days); best variant
per read chosen on train only; verdict on holdout only; pass bar n ≥ 30 episodes, hit ≥ base + 10 pts and median ≥ base
+ 0.045 % of spot at 30 min, same sign on train. Base for directional reads = the same direction mix at random minutes
of the same days (drift-controlled); for extremes = all fresh-extreme minutes; for levels = plain strike lines.
Then: `AUDIT_OI.md` §2 filled per read, `DETECTOR.md` and `mockup/oi_edge.html` updated only for survivors.
