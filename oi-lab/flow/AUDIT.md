# AUDIT — every order-flow read, every reasonable variant, tested causally with two holdouts

NIFTY futures, 19 days with both the 1-second book and the Upstox 5-minute footprints (22 Sep – 22 Oct 2026).
Code: `proto/audit.py` (one pass per day; events cached in `audit_events.pkl`; `--score` re-scores without re-reading
data). Run at 02:02 IST on 23 Oct; re-scored at 09:0x after a scoring correction (below). Nothing here touches 23 Oct.

## 1. Method

- **Events.** Every read is a rule that fires at a minute (tick-level reads), at a bar close (5-minute footprint reads) or
  at a level touch, with an **implied direction**. A read is RIGHT at horizon h if implied × (spot[m+h] − spot[m]) > 0.
  Horizons 15 / 30 / 60 minutes; the verdict uses 30. All moves are in **spot points**, all rules use only data up to
  the event minute (bar reads fire at the bar's close; profile levels use completed bars only; "revisit" columns are
  outcomes, not inputs).
- **Base rates, direction-matched.** Each read is judged against the "do nothing special" population it is drawn from:
  every fresh-extreme minute (`extH`/`extL`, implied reversal), every new-30-min-high/low bar (`barH`/`barL`), every
  bar or minute with the same implied direction (`bar±1`, `min±1`), every fresh touch of that level class (`touch:*`,
  implied bounce). **A read that implies the opposite of its population's canonical direction (continuation at an
  extreme, traverse at a level) is judged against 1 − base** and is marked "(vs 1-base)". The first scoring run compared
  such reads against the reversal base and over-credited every "continuation at a new low" read; that run's survivors
  (sell stacks at new-low bars, sweep-close-below, poor-low continuation) are **not** survivors after the correction.
- **Multiple-testing guard.** 291 read×variant×side rows were scored. Two independent day splits: CHRONO (first 10 days
  tune, last 9 holdout) and ALT (even-indexed days tune, odd-indexed holdout). **EARNS A PLACE** requires lift ≥ +8
  points over the matched base in all four halves, n ≥ 20 and z ≥ 1.5 in both holdouts. **INVERTED** means the opposite
  claim passes the same bar. **description only** = lift in-sample but a failed half. Everything else is **noise** or
  **too few (n < 15)**. Expect ~2–3 false survivors from 291 trials at this bar; that is why the two survivors are read
  as hypotheses with a pass bar, not as edges.
- **Sample drift.** The 19 days fell more than they rose: fresh highs reversed 60 % of the time, fresh lows held only
  46 %; the CHRONO holdout (7–22 Oct) was the more bearish half (highs 68 %, lows 39 %). The matched base absorbs most of
  this, but a 19-day sample with one dominant direction cannot establish symmetric behaviour; several highs-only
  results have no lows mirror and vice versa.

## 2. Base rates (30-minute horizon)

| population | all | CHRONO tune | CHRONO holdout | ALT tune | ALT holdout |
|---|---|---|---|---|---|
| fresh high reverses (`extH`) | 60 % (n 1166) | 57 % | 68 % | 66 % | 55 % |
| fresh low reverses (`extL`) | 46 % (1374) | 50 % | 39 % | 46 % | 46 % |
| new-30-min-high bar reverses (`barH`) | 57 % (162) | 51 % | 72 % | 63 % | 52 % |
| new-30-min-low bar reverses (`barL`) | 43 % (247) | 46 % | 38 % | 44 % | 42 % |
| any bar, up is right (`bar+1`) | 43 % (1049) | 46 % | 38 % | 43 % | 43 % |
| any minute, up is right (`min+1`) | 44 % (5182) | 47 % | 37 % | 42 % | 45 % |
| level touch bounces: HVN (local / n / q) | 50 / 50 / 51 % | | | | |
| LVN (local / n / q) | 51 / 49 / 46 % · Day POC 54 % · VWAP 41 % · VWAP ±1σ 55 % · ±2σ 46 % · IB 52 % · PDH 63 % (19) · PDL 49 % · PDC 48 % · prior VAH/VAL 46 % · prior POC 52 % · naked POC 51 % · round-100 45 % · OI call wall 67 % (18) · OI put wall 44 % (32) | | | | |

## 3. Verdicts by family (the full 291-row table is in §6)

### 3.1 EARNS A PLACE (survives both holdouts)

| read | variant | n | right (30 m) vs base | CHRONO holdout | ALT holdout | median +30 m |
|---|---|---|---|---|---|---|
| **Kyle λ at a high** | lots per point over the last 5 min ≥ 2× the day median at a fresh high → reversal | 87 | **75 % vs 60 %** | 96 % vs 68 %, z +2.8 (n 23) | 72 % vs 55 %, z +2.8 (n 67) | +23 pts |
| **Kyle λ at a low** | lots per point ≤ 0.5× the day median at a fresh low → continuation | 119 | **77 % vs 54 %** | 92 % vs 61 %, z +4.4 (n 48) | 69 % vs 54 %, z +2.2 (n 49) | +27 pts |

Both are the same quantity read at opposite ends: **effort per point**. A high that needs twice the usual lots per point
is being absorbed (buyers paying a lot for nothing) and reversed three times in four; a low reached on half the usual
lots per point is a vacuum (nobody standing underneath) and kept falling three times in four. The mirrors did **not**
pass: λ ≥ 2× at a low → reversal was noise (41 % vs 46 %), λ ≤ 0.5× at a high → continuation was wrong 68 % of the time
(cheap rallies reversed; "inverted in-sample only", holdout z −3.5 / −2.1 but it fails the n bar in one half). On a
bearish sample the two surviving reads are the two that agree with the drift; that is the honest caveat.

### 3.2 INVERTED (the opposite claim survives both holdouts)

| read | the claim | n | right vs base | holdouts |
|---|---|---|---|---|
| **CVD divergence, swing-to-swing, at highs** | higher high with CVD below the last swing high → reversal | 161 | 47 % vs 60 % | 49/68 z −2.8; 39/55 z −2.9 |
| **Sign persistence (Lillo-Farmer)** | ≥ 70 % seller-signed seconds over 5 min → continuation down | 303 | 44 % vs 56 % | 53/63 z −1.6; 42/55 z −3.7 |
| **Whole-book imbalance change (tbq/tsq)** | resting bids growing vs asks over 5 min → price up (and mirror) | 203 | 32 % vs 44 % | 22/37 z −2.5; 32/45 z −2.6 |

Read plainly: the classic textbook CVD divergence at a high was followed by a *lower* price less often than any ordinary
fresh high; its CONTROL ("CVD confirms the new high") held 75 % — a confirmed high reversed *more*. Five minutes of
one-sided selling was followed by buying more often than not. When the whole book's resting bids grew relative to
asks, price fell — the passive side was the wrong side, which is the Jigsaw "pulling/stacking" lesson inverted: a
stacking bid is a target, not a floor.

### 3.3 Near-survivors (lift in both holdouts, failed only on a tune-half sample size or by one point)

| read | n | right vs base | why it fell short |
|---|---|---|---|
| CVD divergence at lows, volume-normalised ((CVD − CVD at swing)/volume ≤ −0.1) → reversal | 39 | 72 % vs 46 % | holdouts 69/39 z +3.7 and 67/46 z +2.4; tune halves n = 3 and 6 |
| CVD divergence at lows, swing-to-swing → reversal | 99 | 60 % vs 46 % | CHRONO holdout 59/39 z +3.4; ALT holdout 51/46 |
| Tape slow at a high (trading seconds ≤ 0.5× median) → reversal | 61 | 69 % vs 60 % | ALT holdout 84/55 z +2.6; CHRONO holdout 75/68 (+7) |
| Spread widening at a high (≥ 1.5× median) → reversal | 126 | 70 % vs 60 % | ALT holdout 67/55 z +2.0; CHRONO holdout 69/68 |
| Effort vs result across swings (this leg ≥ 2× lots/pt of the previous same-direction leg) at highs | 79 | 70 % vs 60 % | CHRONO holdout 65/68 |
| Cross-index: NIFTY fresh high while BANKNIFTY is below its own 30-min high → reversal | 243 | 70 % vs 60 % | CHRONO holdout 69/68; ALT 62/55 z +1.5 |
| HVN touch from below with aggressors hitting into it → bounce (3 HVN methods) | 136–390 | 59–61 % vs 50 % | CHRONO holdouts z +2.6 to +4.1; ALT +3 to +6 |
| LVN (local) touch from above → traverse down | 268 | 58 % vs 49 % | CHRONO holdout 66/49 z +3.4; ALT 62/52 z +3.0; ALT tune 55/47 |
| POC migration down over 30 min → continuation down | 101 | 65 % vs 57 % | CHRONO holdout 69/62 (+7) |
| Poor low (both sides printed at the bottom row of a new-low bar) → continuation | 30 | 70 % vs 57 % (1-base) | holdout n 8 |
| Naked prior POC touched from below → bounce | 16 | 69 % vs 51 % | n |
| Delta vs futures OI: selling at a low with OI rising (new shorts) → continuation | 160 | 61 % vs 54 % | CHRONO holdout 16/61 (n 19), ALT 67/54 z +3.7 — split |

### 3.4 Noise (no lift in either direction) — the widely taught reads that did nothing here

Bar delta divergence (1-min and 5-min, all six variants including the delta flip); CVD divergence at highs by any
window (3 / 5 / 15 min, delta-ratio, volume clock); 5-min-bar CVD divergence (both sides); pressure divergence (highs
inverted in-sample, lows noise); absorption divergence (volume at the extreme price rising across swings); exhaustion
divergence (lower volume at the new extreme → reversal: **inverted in-sample at lows**, 34 % vs 46 %, z −3.2 / −4.6 — a
quieter new low kept falling); stacked diagonal imbalances in every k×n combination, anywhere, at the top of new-high
bars and at the bottom of new-low bars (after the base correction the "continuation" lifts vanish: 59 % vs 57 %), and
the "stack that failed to extend"; imbalance reload; inverse imbalance at the extreme (trapped); trapped traders by
volume share; extreme POC; delta since bar high/low; delta surge (up: inverted in-sample, n 20); Axia delta reversal;
sweeps of the prior 30-min high/low in both outcomes (sweep-up continuation inverted in-sample, 41 % vs 57 %); 1-min
sweeps; tape speed fast / climax at either end (climax at highs 66 % vs 60 %, fails ALT); dwell at the extreme
(inverted in-sample at highs); DOM absorption at a resting level (both at extremes and anywhere); reload/iceberg proxy
(too few); power trades (any placement); book stack at the extreme (66 % vs 60 % at highs, fails ALT); depth pulls;
spread widening at lows; lower-volume retest (inverted in-sample at highs); OFI over 10 s and 60 s (58 % vs 56 % up, 47
vs 44 % down — a real but tiny +2/+3 edge at one minute, below the bar); L1 queue imbalance at |I| ≥ 0.5 and ≥ 0.8
(+0 to +1 point); microprice drift (+2); 5-level depth imbalance → 5 min (0); aggressor markout ("did the aggressor win",
1 and 5 min: −1 to +2); change-point / metaorder start (both sides); one-timeframing (up: inverted in-sample); initiative
vs responsive vs the prior value area; value-area acceptance/rejection (too few); IB and ORB breakouts (too few);
80 % rule (n 1); VSA no demand / no supply / stopping volume / climax / upthrust / spring / bag holding / end of rising
market (too few or noise; selling climax at lows inverted in-sample 26 %); unfinished auction: finished high/low → reversal
noise, poor high → continuation inverted in-sample (37 % vs 43 %); cross-index delta disagreement (noise; the price
non-confirmation version is the near-survivor); delta vs OI short-covering/long-liquidation → reversal (noise);
level touches: HVN/LVN by three methods without absorption (noise or inverted: LVN(q) traverse from below 50 % vs 54 %),
VWAP (noise; VWAP ±2σ from above inverted in-sample), day POC (noise except with absorption), PDH/PDL/PDC/prior
VAH/VAL/prior POC/OI walls (too few or noise), round-100 from above (inverted in-sample: 37 % vs 45 %).

### 3.5 Day-level reads (n = days; descriptive only)

- Hawkes-style burst minutes (trading seconds ≥ 1.8× median): next-5-min |move| 11 pts vs 9 pts otherwise — a
  volatility tell, not a direction.
- Single-print bars (≥ 3 thin interior rows in a wide bar): 10 found, **10/10 revisited within 60 min** — consistent with
  the folklore, too few to score.
- Initial balance: narrow-IB days had the *smaller* day range (193 vs 251 pts), the opposite of "narrow IB → trend day".
- Last-30-minute momentum (Baltussen): day-so-far sign matched the 15:00–15:25 sign on 7/14 days.
- Overnight-inventory counter-auction: the first 30 min moved against the opening gap on 7/17 days (41 %, not 75 %).
- 80 % rule: one setup, failed.

## 4. Not measurable on these recordings (and what would measure it)

| read | why not here | what measures it | Upstox live? |
|---|---|---|---|
| Per-trade Lee-Ready / tick / EMO classification, trade-size bands (TSize, CVD Pro), reconstructed tape | the stream is a 1-s conflated snapshot; 61 % of volume is never attributed to a print | exchange trade-by-trade feed | no (Upstox `full` is also a snapshot; NSE TBT is a co-location product) |
| Iceberg / reload detection proper, MBO order counts, queue position, "large lot tracker", liquidity added vs pulled | needs order-level (MBO) data | NSE TBT / MBO | no |
| Heatmap liquidity walls beyond 5 levels, DOM Surface, "pulling/stacking" across the book | 5 levels only | 30-level depth | partly (`full_d30`, Plus plan, 50 keys) |
| Options aggressor flow (buyer- vs writer-initiated), options vs futures flow, option order-flow toxicity | 10-s chain snapshots carry no per-change LTP | tick LTP + depth per option | yes (`full` on ~200 option keys) |
| PIN, Hasbrouck information share, Glosten-Harris decomposition | daily/multi-day parameters or per-trade indicators | months of data / trade prints | n/a intraday |
| Square-root impact of metaorders, metaorder identification | metaorders are not observable | broker-ID data | no |
| Liquidations, funding, net longs/shorts (Exocharts/TradingLite) | not a feature of NSE index futures | — | — |
| ATAS RTIndicator / HRanges, Jigsaw Reversal Footprints | proprietary, no public definition | vendor | — |
| SENSEX futures flow of any kind | 97 % of seconds trade nothing | SENSEX options tape | options only |
| Last 10 minutes of every session | recorders stop 15:30, F&O trades to 15:40 | extend recorders | yes |

## 5. Queued for after 15:30 IST (code written or trivial; needs CPU)

1. The same harness on **BANKNIFTY** (19 days) and on the **GoCharting NIFTY bars** (22 days, different volume unit).
2. **BANKNIFTY-conditioned** cross-index reads with the roles swapped.
3. Variants that fired < 15 times and need more days or looser thresholds before a verdict: reload/iceberg proxy,
   thin prints, VSA climax / upthrust / spring / stopping volume / bag holding, IB and ORB breakouts, value-area
   acceptance/rejection, 80 % rule, excess tails, PDH/PDL/PDC and prior-profile touches, OI-wall touches with absorption.
4. Horizon sweeps (5 / 10 / 45 min) for the two survivors and the near-survivors, and a 6-point effort-per-point grid.
5. Realized spread / markout at 5–60 s on the per-second stream (the harness scores minutes only).
6. OFI in volume time (equal-volume buckets) and multi-level OFI with PCA, as the literature prescribes.
7. The combined re-weave with the OI audit's survivors (the coordinator's call).

## 6. The complete table (291 rows)

Columns: read · variant · side · n · median move at 15/30/60 min (points, signed so + is right) · right-share at 15/30/60 ·
matched base at 30 · CHRONO tune n/right/base · CHRONO holdout n/right/base/z · ALT tune · ALT holdout · verdict.

| read | variant | side | n | med15 | med30 | med60 | right15 | right30 | right60 | base30 | tuneC n/right/base | holdC n/right/base/z | tuneA | holdA n/right/base/z | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 80% rule (Dalton) | open outside prior VA, 2x30 min accepted inside -> traverse to the far VA edge (implied direction) | any | 1 | -35 | -131 | -155 | 0% | 0% | 0% | 43% | 0//46% | 1/0%/38%/z-0.8 | 1/0%/43% | 0//43% | too few (n<15) |
| Absorption divergence | volume at the extreme price >=1.5x previous swing's -> reversal | H | 62 | +3 | +4 | +8 | 53% | 53% | 52% | 60% | 39/46%/57% | 23/65%/68%/z-0.3 | 28/71%/66% | 34/38%/55%/z-1.9 | noise |
| Absorption divergence | volume at the extreme price >=1.5x previous swing's -> reversal | L | 211 | +5 | -1 | -17 | 60% | 47% | 35% | 46% | 126/50%/50% | 85/44%/39%/z+0.8 | 122/45%/46% | 89/51%/46%/z+0.8 | noise |
| Aggressor markout (realized-spread logic) | minute delta ratio >= 30% on >= 50 lots -> next 1-min same direction | any | 1260 | +2 | +3 | +15 | 54% | 53% | 61% | 56% | 810/50%/53% | 450/60%/63%/z-1.0 | 678/54%/58% | 582/53%/55%/z-1.0 | noise |
| Aggressor markout (realized-spread logic) | minute delta ratio >= 30% on >= 50 lots -> next 1-min same direction | any | 1028 | -3 | -6 | -15 | 45% | 41% | 39% | 44% | 637/43%/47% | 391/38%/37%/z+0.1 | 506/37%/42% | 522/44%/45%/z-0.3 | noise |
| Aggressor markout (realized-spread logic) | same -> next 5-min same direction | any | 1351 |  | +1 |  |  | 53% |  | 56% | 861/52%/53% | 490/55%/63%/z-3.6 | 729/54%/58% | 622/52%/55%/z-1.5 | noise |
| Aggressor markout (realized-spread logic) | same -> next 5-min same direction | any | 1121 |  | -1 |  |  | 46% |  | 44% | 680/47%/47% | 441/44%/37%/z+2.9 | 551/44%/42% | 570/47%/45%/z+1.0 | noise |
| Bar delta divergence (1-min) | delta flips against the extreme at the extreme minute | H | 256 | +4 | +7 | +8 | 57% | 59% | 56% | 60% | 192/58%/57% | 64/64%/68%/z-0.7 | 131/66%/66% | 125/53%/55%/z-0.4 | noise |
| Bar delta divergence (1-min) | extreme minute closes with the move but delta against it | H | 173 | +1 | +6 | +4 | 51% | 56% | 54% | 60% | 123/56%/57% | 50/56%/68%/z-1.9 | 93/61%/66% | 80/50%/55%/z-0.8 | noise |
| Bar delta divergence (1-min) | delta flips against the extreme at the extreme minute | L | 254 | +1 | -0 | -16 | 52% | 49% | 39% | 46% | 163/52%/50% | 91/44%/39%/z+0.9 | 129/49%/46% | 125/50%/46%/z+0.8 | noise |
| Bar delta divergence (1-min) | extreme minute closes with the move but delta against it | L | 202 | -3 | -5 | -19 | 46% | 46% | 36% | 46% | 116/51%/50% | 86/38%/39%/z-0.2 | 94/46%/46% | 108/45%/46%/z-0.2 | noise |
| Bar delta divergence (5-min) | delta flip: new-high bar negative after a positive bar -> reversal | H | 24 | +4 | -0 | +17 | 54% | 50% | 62% | 57% | 19/42%/51% | 5/80%/72%/z+0.4 | 10/60%/63% | 14/43%/52%/z-0.7 | noise |
| Bar delta divergence (5-min) | new-high bar with negative delta -> reversal | H | 55 | +3 | -3 | +3 | 55% | 49% | 51% | 57% | 34/38%/51% | 21/67%/72%/z-0.6 | 31/55%/63% | 24/42%/52%/z-1.0 | inverted in-sample only |
| Bar delta divergence (5-min) | delta flip: new-low bar positive after a negative bar -> reversal | L | 31 | +3 | -4 | -23 | 53% | 42% | 36% | 43% | 21/38%/46% | 10/50%/38%/z+0.8 | 16/31%/44% | 15/53%/42%/z+0.9 | noise |
| Bar delta divergence (5-min) | new-low bar with positive delta -> reversal | L | 58 | +1 | -3 | -23 | 53% | 45% | 41% | 43% | 35/46%/46% | 23/43%/38%/z+0.5 | 24/46%/44% | 34/44%/42%/z+0.2 | noise |
| Bar delta divergence (5-min) | down-close bar with positive delta -> up | any | 149 | -2 | -7 | -16 | 41% | 40% | 35% | 43% | 82/45%/46% | 67/34%/38%/z-0.7 | 67/39%/43% | 82/41%/43%/z-0.3 | noise |
| Bar delta divergence (5-min) | up-close bar with negative delta -> down | any | 210 | +2 | +3 | +4 | 54% | 54% | 53% | 57% | 153/54%/54% | 57/54%/62%/z-1.2 | 120/54%/57% | 90/54%/57%/z-0.4 | noise |
| Big volume at price | big (>=p99) at the bottom row of a new-low bar (other) -> reversal | L | 1 | -30 | +7 | +40 | 0% | 100% | 100% | 43% | 1/100%/46% | 0//38% | 1/100%/44% | 0//42% | too few (n<15) |
| Book stack at the extreme | ask 5-level >= 2x bid at a high -> reversal | H | 233 | +4 | +11 | +15 | 59% | 66% | 62% | 60% | 202/64%/57% | 31/77%/68%/z+1.1 | 111/81%/66% | 122/52%/55%/z-0.7 | noise |
| Book stack at the extreme | bid 5-level >= 2x ask at a low -> reversal | L | 185 | -2 | -5 | -29 | 47% | 44% | 23% | 46% | 106/49%/50% | 79/38%/39%/z-0.3 | 107/40%/46% | 78/50%/46%/z+0.7 | noise |
| CVD divergence | CONTROL: price beyond last swing, CVD confirms | H | 85 | +17 | +45 | +69 | 72% | 75% | 86% | 60% | 70/71%/57% | 15/93%/68%/z+2.1 | 43/98%/66% | 42/52%/55%/z-0.3 | control |
| CVD divergence | swing-to-swing + no hitting now | H | 73 | -0 | -1 | +6 | 49% | 48% | 54% | 60% | 53/53%/57% | 20/35%/68%/z-3.2 | 35/51%/66% | 38/45%/55%/z-1.2 | inverted in-sample only |
| CVD divergence | swing-to-swing: price beyond last swing, CVD not | H | 161 | -0 | -1 | -2 | 49% | 47% | 47% | 60% | 118/47%/57% | 43/49%/68%/z-2.8 | 74/57%/66% | 87/39%/55%/z-2.9 | INVERTED (opposite claim passes) |
| CVD divergence | volume-normalised: (CVD now - CVD at swing)/volume since <= -0.1 against the extreme | H | 34 | -4 | -2 | -9 | 39% | 47% | 44% | 60% | 17/47%/57% | 17/47%/68%/z-1.9 | 24/33%/66% | 10/80%/55%/z+1.6 | inverted in-sample only |
| CVD divergence | CONTROL: price beyond last swing, CVD confirms | L | 421 | -2 | -8 | -31 | 47% | 37% | 23% | 46% | 207/45%/50% | 214/29%/39%/z-3.1 | 236/43%/46% | 185/30%/46%/z-4.5 | control |
| CVD divergence | swing-to-swing + no hitting now | L | 41 | +13 | -5 | +20 | 71% | 49% | 58% | 46% | 15/53%/50% | 26/46%/39%/z+0.7 | 8/62%/46% | 33/45%/46%/z-0.1 | noise |
| CVD divergence | swing-to-swing: price beyond last swing, CVD not | L | 99 | +12 | +7 | +18 | 73% | 60% | 58% | 46% | 28/61%/50% | 71/59%/39%/z+3.4 | 24/88%/46% | 75/51%/46%/z+0.8 | description only (fails a holdout) |
| CVD divergence | volume-normalised: (CVD now - CVD at swing)/volume since <= -0.1 against the extreme | L | 39 | +19 | +10 | +1 | 95% | 72% | 52% | 46% | 3/100%/50% | 36/69%/39%/z+3.7 | 6/100%/46% | 33/67%/46%/z+2.4 | description only (fails a holdout) |
| CVD divergence (5-min bars) | CONTROL: higher high with higher delta and CVD | H | 46 | +3 | +3 | +11 | 56% | 59% | 64% | 57% | 35/57%/51% | 11/64%/72%/z-0.6 | 23/61%/63% | 23/57%/52%/z+0.4 | control |
| CVD divergence (5-min bars) | higher high, bar-CVD below previous new-high bar's -> reversal | H | 78 | +5 | +9 | +9 | 59% | 58% | 57% | 57% | 52/46%/51% | 26/81%/72%/z+1.0 | 43/65%/63% | 35/49%/52%/z-0.4 | noise |
| CVD divergence (5-min bars) | higher high, lower bar delta than previous new-high bar -> reversal | H | 69 | +4 | +4 | +11 | 58% | 55% | 59% | 57% | 52/48%/51% | 17/76%/72%/z+0.4 | 32/69%/63% | 37/43%/52%/z-1.1 | noise |
| CVD divergence (5-min bars) | lower low, bar-CVD above previous new-low bar's -> reversal | L | 70 | +3 | -3 | -20 | 56% | 46% | 42% | 43% | 38/50%/46% | 32/41%/38%/z+0.3 | 28/54%/44% | 42/40%/42%/z-0.2 | noise |
| CVD divergence (5-min bars) | lower low, higher bar delta than previous new-low bar -> reversal | L | 118 | -2 | -7 | -24 | 47% | 39% | 33% | 43% | 77/44%/46% | 41/29%/38%/z-1.1 | 58/38%/44% | 60/40%/42%/z-0.4 | noise |
| CVD divergence (MTF) | 15-min delta against the extreme (<=0) | H | 395 | +2 | +8 | +3 | 55% | 59% | 52% | 60% | 279/57%/57% | 116/62%/68%/z-1.5 | 224/65%/66% | 171/51%/55%/z-1.0 | noise |
| CVD divergence (MTF) | 15-min delta ratio against the extreme (<=-0.2) | H | 89 | +0 | +3 | -7 | 51% | 53% | 46% | 60% | 47/53%/57% | 42/52%/68%/z-2.2 | 45/47%/66% | 44/59%/55%/z+0.6 | noise |
| CVD divergence (MTF) | 3-min delta against the extreme (<=0) | H | 389 | +4 | +4 | -6 | 55% | 55% | 46% | 60% | 292/53%/57% | 97/60%/68%/z-1.8 | 203/65%/66% | 186/44%/55%/z-2.9 | noise |
| CVD divergence (MTF) | 3-min delta ratio against the extreme (<=-0.2) | H | 165 | +5 | +4 | -7 | 60% | 53% | 46% | 60% | 119/51%/57% | 46/59%/68%/z-1.4 | 77/57%/66% | 88/50%/55%/z-0.9 | noise |
| CVD divergence (MTF) | 5-min delta against the extreme (<=0) | H | 345 | +2 | +4 | -7 | 54% | 54% | 46% | 60% | 253/53%/57% | 92/59%/68%/z-2.0 | 183/65%/66% | 162/42%/55%/z-3.3 | noise |
| CVD divergence (MTF) | 5-min delta ratio against the extreme (<=-0.2) | H | 113 | +3 | +3 | -7 | 55% | 53% | 46% | 60% | 79/49%/57% | 34/62%/68%/z-0.8 | 50/56%/66% | 63/51%/55%/z-0.6 | noise |
| CVD divergence (MTF) | 15-min delta against the extreme (<=0) | L | 281 | -2 | -1 | -13 | 46% | 48% | 46% | 46% | 153/52%/50% | 128/44%/39%/z+1.0 | 128/47%/46% | 153/49%/46%/z+0.7 | noise |
| CVD divergence (MTF) | 15-min delta ratio against the extreme (<=-0.2) | L | 74 | +5 | +2 | +4 | 55% | 51% | 55% | 46% | 49/59%/50% | 25/36%/39%/z-0.3 | 7/43%/46% | 67/52%/46%/z+1.0 | noise |
| CVD divergence (MTF) | 3-min delta against the extreme (<=0) | L | 349 | -1 | -3 | -19 | 48% | 46% | 41% | 46% | 210/50%/50% | 139/40%/39%/z+0.2 | 181/45%/46% | 168/47%/46%/z+0.2 | noise |
| CVD divergence (MTF) | 3-min delta ratio against the extreme (<=-0.2) | L | 166 | -2 | +1 | -13 | 47% | 52% | 47% | 46% | 101/60%/50% | 65/40%/39%/z+0.1 | 80/49%/46% | 86/56%/46%/z+1.8 | noise |
| CVD divergence (MTF) | 5-min delta against the extreme (<=0) | L | 290 | -1 | -1 | -13 | 49% | 49% | 43% | 46% | 167/54%/50% | 123/42%/39%/z+0.7 | 154/47%/46% | 136/51%/46%/z+1.1 | noise |
| CVD divergence (MTF) | 5-min delta ratio against the extreme (<=-0.2) | L | 104 | -2 | +2 | +4 | 48% | 55% | 54% | 46% | 64/67%/50% | 40/35%/39%/z-0.6 | 50/48%/46% | 54/61%/46%/z+2.2 | description only (fails a holdout) |
| CVD divergence (volume clock) | delta over the last 300 lots against the extreme | H | 390 | +4 | +6 | +2 | 56% | 56% | 52% | 60% | 291/54%/57% | 99/63%/68%/z-1.2 | 192/65%/66% | 198/48%/55%/z-1.9 | noise |
| CVD divergence (volume clock) | delta over the last 300 lots against the extreme | L | 383 | -2 | -3 | -16 | 48% | 46% | 42% | 46% | 231/49%/50% | 152/41%/39%/z+0.3 | 190/44%/46% | 193/48%/46%/z+0.5 | noise |
| Change-point in signed flow (metaorder start) | 3 consecutive minutes buying >= 30% of typical volume -> continuation up | any | 137 | -2 | -4 | -13 | 45% | 42% | 41% | 44% | 109/46%/47% | 28/29%/37%/z-1.0 | 40/20%/42% | 97/52%/45%/z+1.3 | noise |
| Change-point in signed flow (metaorder start) | 3 consecutive minutes selling -> continuation down | any | 240 | +4 | +5 | +24 | 60% | 55% | 73% | 56% | 175/54%/53% | 65/57%/63%/z-0.9 | 109/58%/58% | 131/53%/55%/z-0.6 | noise |
| Cross-index flow divergence | NIFTY 5-min delta with the extreme, BANKNIFTY against -> reversal | H | 277 | +3 | +4 | +13 | 55% | 57% | 65% | 60% | 229/57%/57% | 48/58%/68%/z-1.5 | 119/64%/66% | 158/52%/55%/z-0.7 | noise |
| Cross-index flow divergence | NIFTY fresh high, BANKNIFTY below its 30-min high -> reversal | H | 243 | +7 | +22 | +35 | 59% | 70% | 72% | 60% | 165/70%/57% | 78/69%/68%/z+0.2 | 143/75%/66% | 100/62%/55%/z+1.5 | description only (fails a holdout) |
| Cross-index flow divergence | NIFTY 5-min delta with the extreme, BANKNIFTY against -> reversal | L | 228 | +3 | -0 | -7 | 55% | 50% | 47% | 46% | 138/60%/50% | 90/33%/39%/z-1.2 | 131/46%/46% | 97/55%/46%/z+1.7 | noise |
| Cross-index flow divergence | NIFTY fresh low, BANKNIFTY above its 30-min low -> reversal | L | 166 | +1 | -7 | -16 | 53% | 46% | 42% | 46% | 94/54%/50% | 72/35%/39%/z-0.8 | 97/58%/46% | 69/29%/46%/z-2.9 | noise |
| DOM absorption at resting level | best level absorbed >=2x its max displayed size (>=30 lots) without trading through, last 3 min -> reversal | H | 129 | -6 | +8 | +14 | 42% | 57% | 61% | 60% | 84/61%/57% | 45/49%/68%/z-2.8 | 77/66%/66% | 52/42%/55%/z-1.8 | noise |
| DOM absorption at resting level | best level absorbed >=2x its max displayed size (>=30 lots) without trading through, last 3 min -> reversal | L | 172 | +0 | -2 | -16 | 51% | 48% | 38% | 46% | 116/50%/50% | 56/43%/39%/z+0.5 | 91/49%/46% | 81/46%/46%/z-0.1 | noise |
| DOM absorption at resting level | ANYWHERE: implied bounce from the absorbed side | any | 181 | -3 | -2 | -7 | 46% | 47% | 44% | 44% | 126/44%/47% | 55/55%/37%/z+2.6 | 95/54%/42% | 86/40%/45%/z-1.0 | noise |
| DOM absorption at resting level | ANYWHERE: implied bounce from the absorbed side | any | 176 | -4 | +3 | +4 | 41% | 51% | 53% | 56% | 115/53%/53% | 61/48%/63%/z-2.4 | 87/55%/58% | 89/47%/55%/z-1.5 | noise |
| Delta reversal (Axia 2-interval) | hard minute with the extreme followed by a hard minute against it -> reversal | H | 56 | +1 | +3 | +4 | 53% | 54% | 57% | 60% | 45/47%/57% | 11/82%/68%/z+1.0 | 29/66%/66% | 27/41%/55%/z-1.5 | noise |
| Delta reversal (Axia 2-interval) | hard minute with the extreme followed by a hard minute against it -> reversal | L | 64 | +2 | +2 | -16 | 52% | 53% | 39% | 46% | 38/55%/50% | 26/50%/39%/z+1.1 | 32/50%/46% | 32/56%/46%/z+1.1 | noise |
| Delta since bar high/low (pullback delta) | new-high bar: selling >=30% of volume after the high within the bar -> reversal | H | 29 | +2 | -3 | -5 | 57% | 41% | 45% | 57% | 19/32%/51% | 10/60%/72%/z-0.9 | 15/40%/63% | 14/43%/52%/z-0.7 | inverted in-sample only |
| Delta since bar high/low (pullback delta) | new-low bar: buying >=30% after the low within the bar -> reversal | L | 52 | +1 | -1 | -13 | 52% | 50% | 40% | 43% | 31/48%/46% | 21/52%/38%/z+1.4 | 23/57%/44% | 29/45%/42%/z+0.3 | noise |
| Delta surge (3 bars, Valtos) | three bars of growing negative delta -> continuation down | any | 59 | -1 | -2 | +3 | 47% | 49% | 55% | 57% | 44/48%/54% | 15/53%/62%/z-0.7 | 36/42%/57% | 23/61%/57%/z+0.4 | noise |
| Delta surge (3 bars, Valtos) | three bars of growing positive delta -> continuation up | any | 20 | -5 | -25 | -29 | 20% | 25% | 18% | 43% | 12/33%/46% | 8/12%/38%/z-1.5 | 4/50%/43% | 16/19%/43%/z-2.0 | inverted in-sample only |
| Delta tail / absorption bar (Valtos) | abs deltaabs  >= 50% of median volume in a <=0.6x-range bar -> reversal against the delta | any | 6 | -24 | -14 | -27 | 17% | 17% | 25% | 43% | 2/0%/46% | 4/25%/38%/z-0.5 | 2/0%/43% | 4/25%/43%/z-0.7 | too few (n<15) |
| Delta tail / absorption bar (Valtos) | abs deltaabs  >= 50% of median volume in a <=0.6x-range bar -> reversal against the delta | any | 1 | +2 | +29 | +36 | 100% | 100% | 100% | 57% | 1/100%/54% | 0//62% | 0//57% | 1/100%/57%/z+0.9 | too few (n<15) |
| Delta vs fut OI divergence | 10-min buying with fut OI falling (short covering) -> reversal | H | 168 | +1 | +8 | +16 | 51% | 61% | 61% | 60% | 139/60%/57% | 29/69%/68%/z+0.1 | 64/83%/66% | 104/48%/55%/z-1.4 | noise |
| Delta vs fut OI divergence | buying with fut OI rising (new longs) -> continuation (vs 1-base) | H | 59 | +6 | +3 | -22 | 54% | 54% | 41% | 40% | 48/58%/43% | 11/36%/32%/z+0.3 | 20/35%/34% | 39/64%/45%/z+2.4 | description only (fails a holdout) |
| Delta vs fut OI divergence | 10-min selling with fut OI falling (long liquidation) -> reversal | L | 167 | +1 | -1 | -11 | 51% | 49% | 44% | 46% | 117/56%/50% | 50/34%/39%/z-0.8 | 89/48%/46% | 78/50%/46%/z+0.7 | noise |
| Delta vs fut OI divergence | selling with fut OI rising (new shorts) -> continuation (vs 1-base) | L | 160 | -2 | +11 | +31 | 47% | 61% | 72% | 54% | 141/67%/50% | 19/16%/61%/z-4.0 | 81/54%/54% | 79/67%/54%/z+2.4 | noise |
| Depth imbalance (5 levels) | abs imb5abs  >= 0.3 (minute mean) -> next 5-min direction | any | 541 | -4 | -6 | -15 | 44% | 43% | 40% | 44% | 312/47%/47% | 229/38%/37%/z+0.0 | 341/42%/42% | 200/45%/45%/z+0.0 | noise |
| Depth imbalance (5 levels) | abs imb5abs  >= 0.3 (minute mean) -> next 5-min direction | any | 874 | +4 | +8 | +11 | 57% | 60% | 58% | 56% | 635/58%/53% | 239/65%/63%/z+0.9 | 362/65%/58% | 512/56%/55%/z+0.5 | noise |
| Depth pull (spoof) at the extreme | >=2 best-level pulls on the extreme side in the minute -> continuation (vacuum) (vs 1-base) | H | 27 | -1 | -1 | +2 | 46% | 44% | 54% | 40% | 26/46%/43% | 1/0%/32%/z-0.7 | 15/47%/34% | 12/42%/45%/z-0.3 | noise |
| Depth pull (spoof) at the extreme | >=2 best-level pulls on the extreme side in the minute -> continuation (vacuum) (vs 1-base) | L | 29 | -8 | +2 | -7 | 39% | 52% | 46% | 54% | 20/45%/50% | 9/67%/61%/z+0.4 | 15/60%/54% | 14/43%/54%/z-0.8 | noise |
| Dwell at the extreme price (Jigsaw oscillation) | >=40 s of the extreme minute within 2 pts of the extreme -> breakout continuation (vs 1-base) | H | 61 | -4 | -13 | -9 | 40% | 34% | 43% | 40% | 57/35%/43% | 4/25%/32%/z-0.3 | 26/35%/34% | 35/34%/45%/z-1.3 | noise |
| Dwell at the extreme price (Jigsaw oscillation) | >=40 s of the extreme minute within 2 pts of the extreme -> breakout continuation (vs 1-base) | L | 35 | -3 | -5 | +11 | 45% | 40% | 55% | 54% | 28/43%/50% | 7/29%/61%/z-1.7 | 16/31%/54% | 19/47%/54%/z-0.6 | inverted in-sample only |
| Effort vs result (swing) | CONTROL: this leg cheaper per point (<=1/1.5x) | H | 179 | +2 | +0 | +18 | 55% | 50% | 57% | 60% | 143/46%/57% | 36/67%/68%/z-0.2 | 88/53%/66% | 91/47%/55%/z-1.4 | control |
| Effort vs result (swing) | this leg needs >=1.5x lots per point vs previous same-direction leg -> reversal | H | 113 | +4 | +9 | +27 | 57% | 64% | 59% | 60% | 52/73%/57% | 61/56%/68%/z-2.1 | 91/63%/66% | 22/68%/55%/z+1.3 | noise |
| Effort vs result (swing) | this leg needs >=2.0x lots per point vs previous same-direction leg -> reversal | H | 79 | +3 | +24 | +36 | 54% | 70% | 70% | 60% | 45/73%/57% | 34/65%/68%/z-0.5 | 64/70%/66% | 15/67%/55%/z+0.9 | description only (fails a holdout) |
| Effort vs result (swing) | CONTROL: this leg cheaper per point (<=1/1.5x) | L | 93 | +5 | +6 | -14 | 63% | 63% | 33% | 46% | 52/60%/50% | 41/68%/39%/z+3.8 | 62/65%/46% | 31/61%/46%/z+1.7 | control |
| Effort vs result (swing) | this leg needs >=1.5x lots per point vs previous same-direction leg -> reversal | L | 306 | -1 | -6 | -11 | 49% | 42% | 42% | 46% | 135/49%/50% | 171/37%/39%/z-0.7 | 125/41%/46% | 181/43%/46%/z-0.8 | noise |
| Effort vs result (swing) | this leg needs >=2.0x lots per point vs previous same-direction leg -> reversal | L | 169 | +4 | +2 | +3 | 57% | 53% | 52% | 46% | 71/73%/50% | 98/39%/39%/z-0.1 | 50/56%/46% | 119/52%/46%/z+1.3 | noise |
| Excess / tail (Dalton) | new-high bar: top 3 rows <=2 lots each (buying tail rejected) -> reversal (revisit 2/2) | H | 2 | +17 | +26 | +27 | 50% | 100% | 50% | 57% | 1/100%/51% | 1/100%/72%/z+0.6 | 2/100%/63% | 0//52% | too few (n<15) |
| Exhaustion divergence | extreme-minute total volume <=1/1.5x previous swing's -> reversal | H | 165 | +4 | +3 | +13 | 58% | 51% | 58% | 60% | 145/53%/57% | 20/35%/68%/z-3.2 | 60/67%/66% | 105/42%/55%/z-2.6 | inverted in-sample only |
| Exhaustion divergence | volume at the extreme price <=1/1.5x previous swing's -> reversal | H | 129 | +5 | +12 | +23 | 58% | 60% | 65% | 60% | 103/59%/57% | 26/65%/68%/z-0.3 | 62/71%/66% | 67/51%/55%/z-0.6 | noise |
| Exhaustion divergence | extreme-minute total volume <=1/1.5x previous swing's -> reversal | L | 283 | -3 | -10 | -33 | 46% | 34% | 28% | 46% | 114/45%/50% | 169/27%/39%/z-3.2 | 123/42%/46% | 160/28%/46%/z-4.6 | inverted in-sample only |
| Exhaustion divergence | volume at the extreme price <=1/1.5x previous swing's -> reversal | L | 203 | -5 | -12 | -39 | 43% | 35% | 24% | 46% | 66/44%/50% | 137/31%/39%/z-2.1 | 88/52%/46% | 115/22%/46%/z-5.3 | inverted in-sample only |
| Extreme POC (Valtos / stopping volume) | new-high bar whose POC sits in its top 2 rows -> reversal | H | 16 | +6 | +10 | +11 | 69% | 69% | 60% | 57% | 12/58%/51% | 4/100%/72%/z+1.2 | 6/100%/63% | 10/50%/52%/z-0.1 | description only (fails a holdout) |
| Extreme POC (Valtos / stopping volume) | new-low bar whose POC sits in its bottom 2 rows -> reversal | L | 24 | -11 | -5 | -9 | 38% | 46% | 35% | 43% | 13/46%/46% | 11/45%/38%/z+0.5 | 15/40%/44% | 9/56%/42%/z+0.8 | noise |
| Imbalance reload (Valtos) | buy imbalance at the same price in consecutive bars -> continuation | any | 761 | -4 | -9 | -18 | 42% | 40% | 36% | 43% | 404/48%/46% | 357/31%/38%/z-2.7 | 353/43%/43% | 408/37%/43%/z-2.4 | noise |
| Imbalance reload (Valtos) | sell imbalance at the same price in consecutive bars -> continuation | any | 998 | +2 | +4 | +9 | 53% | 54% | 58% | 57% | 607/53%/54% | 391/56%/62%/z-2.4 | 549/54%/57% | 449/55%/57%/z-0.7 | noise |
| Initial balance (60 min) | first close above the range -> continuation up | any | 5 | -0 | -3 | -8 | 40% | 40% | 40% | 43% | 4/25%/46% | 1/100%/38%/z+1.3 | 2/50%/43% | 3/33%/43%/z-0.3 | too few (n<15) |
| Initial balance (60 min) | first close below the range -> continuation down | any | 11 | +14 | +22 | +35 | 55% | 64% | 80% | 57% | 6/67%/54% | 5/60%/62%/z-0.1 | 6/67%/57% | 5/60%/57%/z+0.1 | too few (n<15) |
| Initiative vs responsive | close above prior VAH with positive delta (initiative buying) -> up | any | 138 | -3 | -4 | -4 | 43% | 42% | 47% | 43% | 110/44%/46% | 28/36%/38%/z-0.3 | 87/38%/43% | 51/49%/43%/z+0.9 | noise |
| Initiative vs responsive | close below prior VAL with negative delta (initiative selling) -> down | any | 327 | +3 | +7 | +17 | 53% | 60% | 62% | 57% | 216/61%/54% | 111/58%/62%/z-0.9 | 164/58%/57% | 163/62%/57%/z+1.3 | noise |
| Inverse imbalance at the extreme (trapped, Valtos/Dale) | buy imbalance (3x) in the top 2 rows, bar closes in bottom third -> reversal down | any | 304 | +2 | +4 | +9 | 53% | 55% | 59% | 57% | 197/53%/54% | 107/60%/62%/z-0.4 | 150/60%/57% | 154/51%/57%/z-1.5 | noise |
| Inverse imbalance at the extreme (trapped, Valtos/Dale) | sell imbalance (3x) in the bottom 2 rows, bar closes in top third -> reversal up | any | 296 | -1 | -7 | -11 | 46% | 43% | 40% | 43% | 197/44%/46% | 99/40%/38%/z+0.5 | 153/44%/43% | 143/41%/43%/z-0.4 | noise |
| Kyle lambda level (lots per point, 5 min) | <=0.5x day median (price moving on little volume) -> continuation (vs 1-base) | H | 102 | -5 | -15 | -20 | 32% | 32% | 33% | 40% | 77/31%/43% | 25/36%/32%/z+0.5 | 65/29%/34% | 37/38%/45%/z-0.9 | noise |
| Kyle lambda level (lots per point, 5 min) | >=2x day median at the extreme (price is expensive to move) -> reversal | H | 87 | +7 | +23 | +11 | 61% | 75% | 58% | 60% | 64/67%/57% | 23/96%/68%/z+2.8 | 20/85%/66% | 67/72%/55%/z+2.8 | EARNS A PLACE |
| Kyle lambda level (lots per point, 5 min) | <=0.5x day median (price moving on little volume) -> continuation (vs 1-base) | L | 119 | +11 | +27 | +27 | 75% | 77% | 77% | 54% | 71/68%/50% | 48/92%/61%/z+4.4 | 70/83%/54% | 49/69%/54%/z+2.2 | EARNS A PLACE |
| Kyle lambda level (lots per point, 5 min) | >=2x day median at the extreme (price is expensive to move) -> reversal | L | 162 | +1 | -6 | -29 | 51% | 41% | 26% | 46% | 92/37%/50% | 70/47%/39%/z+1.3 | 65/45%/46% | 97/39%/46%/z-1.4 | noise |
| Level: Day POC | fresh touch from above -> bounce | above | 51 | -1 | +1 | -4 | 47% | 51% | 48% | 54% | 34/53%/53% | 17/47%/56%/z-0.8 | 26/42%/52% | 25/60%/57%/z+0.3 | noise |
| Level: Day POC | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 36 | +2 | +4 | +2 | 51% | 53% | 50% | 54% | 23/48%/53% | 13/62%/56%/z+0.4 | 21/48%/52% | 15/60%/57%/z+0.2 | noise |
| Level: Day POC | fresh touch from below -> bounce | below | 43 | +5 | +10 | +10 | 63% | 58% | 67% | 54% | 28/54%/53% | 15/67%/56%/z+0.8 | 28/61%/52% | 15/53%/57%/z-0.3 | noise |
| Level: Day POC | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 20 | +12 | +21 | +28 | 80% | 80% | 74% | 54% | 13/77%/53% | 7/86%/56%/z+1.6 | 13/77%/52% | 7/86%/57%/z+1.5 | description only (fails a holdout) |
| Level: HVN (local) | fresh touch from above -> bounce | above | 293 | -2 | -8 | -14 | 46% | 45% | 38% | 50% | 168/49%/49% | 125/38%/52%/z-2.9 | 156/45%/50% | 137/45%/50%/z-1.3 | noise |
| Level: HVN (local) | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 171 | -1 | -5 | -16 | 48% | 47% | 38% | 50% | 102/50%/49% | 69/43%/52%/z-1.3 | 97/44%/50% | 74/51%/50%/z+0.2 | noise |
| Level: HVN (local) | fresh touch from below -> bounce | below | 280 | +1 | +7 | +17 | 51% | 56% | 61% | 50% | 151/48%/49% | 129/64%/52%/z+2.9 | 150/55%/50% | 130/56%/50%/z+1.4 | noise |
| Level: HVN (local) | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 136 | +4 | +14 | +23 | 56% | 60% | 62% | 50% | 73/53%/49% | 63/68%/52%/z+2.6 | 74/64%/50% | 62/56%/50%/z+1.0 | description only (fails a holdout) |
| Level: HVN (n) | fresh touch from above -> bounce | above | 385 | -3 | -6 | -15 | 47% | 45% | 39% | 50% | 198/54%/50% | 187/35%/50%/z-3.9 | 190/46%/51% | 195/44%/49%/z-1.4 | noise |
| Level: HVN (n) | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 224 | -0 | -1 | -10 | 49% | 50% | 42% | 50% | 124/54%/50% | 100/44%/50%/z-1.1 | 109/53%/51% | 115/46%/49%/z-0.5 | noise |
| Level: HVN (n) | fresh touch from below -> bounce | below | 393 | +1 | +5 | +19 | 51% | 55% | 62% | 50% | 202/47%/50% | 191/64%/50%/z+3.9 | 203/56%/51% | 190/54%/49%/z+1.4 | noise |
| Level: HVN (n) | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 206 | +2 | +7 | +21 | 53% | 59% | 60% | 50% | 110/49%/50% | 96/71%/50%/z+4.1 | 98/62%/51% | 108/56%/49%/z+1.6 | description only (fails a holdout) |
| Level: HVN (q) | fresh touch from above -> bounce | above | 725 | -2 | -5 | -14 | 46% | 46% | 41% | 51% | 389/46%/48% | 336/45%/56%/z-3.9 | 441/44%/50% | 284/49%/53%/z-1.6 | noise |
| Level: HVN (q) | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 393 | +2 | -1 | -15 | 52% | 49% | 42% | 51% | 210/46%/48% | 183/52%/56%/z-0.8 | 239/49%/50% | 154/49%/53%/z-1.0 | noise |
| Level: HVN (q) | fresh touch from below -> bounce | below | 757 | +2 | +6 | +14 | 56% | 57% | 61% | 51% | 393/49%/48% | 364/65%/56%/z+3.8 | 438/56%/50% | 319/58%/53%/z+1.5 | noise |
| Level: HVN (q) | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 390 | +4 | +7 | +19 | 60% | 61% | 58% | 51% | 189/54%/48% | 201/68%/56%/z+3.4 | 222/63%/50% | 168/59%/53%/z+1.4 | description only (fails a holdout) |
| Level: IB high/low | fresh touch from above -> bounce | above | 47 | -3 | -1 | -12 | 42% | 47% | 45% | 52% | 31/48%/52% | 16/44%/52%/z-0.6 | 28/36%/50% | 19/63%/56%/z+0.6 | noise |
| Level: IB high/low | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 25 | -9 | -8 | -24 | 32% | 36% | 36% | 52% | 16/44%/52% | 9/22%/52%/z-1.8 | 16/25%/50% | 9/56%/56%/z-0.0 | inverted in-sample only |
| Level: IB high/low | fresh touch from below -> bounce | below | 34 | +0 | +4 | -3 | 51% | 59% | 48% | 52% | 19/58%/52% | 15/60%/52%/z+0.6 | 28/64%/50% | 6/33%/56%/z-1.1 | noise |
| Level: IB high/low | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 19 | -0 | +5 | -4 | 47% | 53% | 47% | 52% | 8/50%/52% | 11/55%/52%/z+0.2 | 14/57%/50% | 5/40%/56%/z-0.7 | noise |
| Level: LVN (local) | fresh touch from above -> traverse (vs 1-base) | above | 268 | +2 | +9 | +16 | 54% | 58% | 62% | 49% | 139/51%/49% | 129/66%/49%/z+3.8 | 148/55%/47% | 120/62%/52%/z+2.1 | description only (fails a holdout) |
| Level: LVN (local) | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 153 | +0 | -4 | -11 | 52% | 47% | 41% | 51% | 85/53%/51% | 68/40%/51%/z-1.9 | 87/49%/53% | 66/44%/48%/z-0.7 | noise |
| Level: LVN (local) | fresh touch from below -> traverse (vs 1-base) | below | 274 | -3 | -9 | -20 | 44% | 40% | 36% | 49% | 134/47%/49% | 140/34%/49%/z-3.7 | 161/39%/47% | 113/42%/52%/z-2.2 | inverted in-sample only |
| Level: LVN (local) | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 143 | +3 | +10 | +22 | 59% | 62% | 66% | 51% | 63/52%/51% | 80/69%/51%/z+3.2 | 74/70%/53% | 69/52%/48%/z+0.7 | description only (fails a holdout) |
| Level: LVN (n) | fresh touch from above -> traverse (vs 1-base) | above | 392 | +1 | +5 | +15 | 52% | 56% | 62% | 51% | 200/47%/50% | 192/65%/53%/z+3.5 | 208/55%/51% | 184/57%/52%/z+1.3 | noise |
| Level: LVN (n) | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 226 | -0 | -3 | -13 | 49% | 47% | 41% | 49% | 115/51%/50% | 111/43%/47%/z-0.9 | 123/52%/49% | 103/42%/48%/z-1.3 | noise |
| Level: LVN (n) | fresh touch from below -> traverse (vs 1-base) | below | 396 | -1 | -4 | -17 | 47% | 47% | 39% | 51% | 206/53%/50% | 190/40%/53%/z-3.5 | 218/47%/51% | 178/47%/52%/z-1.3 | noise |
| Level: LVN (n) | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 209 | +1 | +6 | +18 | 52% | 55% | 58% | 49% | 106/47%/50% | 103/63%/47%/z+3.2 | 112/59%/49% | 97/51%/48%/z+0.4 | noise |
| Level: LVN (q) | fresh touch from above -> traverse (vs 1-base) | above | 624 | +2 | +7 | +26 | 52% | 58% | 66% | 54% | 317/54%/54% | 307/62%/55%/z+2.7 | 360/54%/51% | 264/63%/58%/z+1.6 | noise |
| Level: LVN (q) | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 386 | -3 | -6 | -26 | 46% | 42% | 33% | 46% | 208/47%/46% | 178/37%/45%/z-2.4 | 232/45%/49% | 154/38%/42%/z-0.8 | noise |
| Level: LVN (q) | fresh touch from below -> traverse (vs 1-base) | below | 501 | +1 | -2 | -19 | 52% | 50% | 41% | 54% | 280/54%/54% | 221/44%/55%/z-3.2 | 290/48%/51% | 211/52%/58%/z-1.8 | noise |
| Level: LVN (q) | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 299 | -1 | +2 | +21 | 49% | 51% | 61% | 46% | 172/45%/46% | 127/59%/45%/z+3.1 | 159/57%/49% | 140/44%/42%/z+0.6 | noise |
| Level: Naked prior POC | fresh touch from above -> bounce | above | 23 | -8 | -22 | -60 | 39% | 39% | 14% | 51% | 4/0%/17% | 19/47%/58%/z-0.9 | 14/50%/52% | 9/22%/50%/z-1.7 | inverted in-sample only |
| Level: Naked prior POC | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 14 | -4 | -32 | -68 | 43% | 36% | 14% | 51% | 3/0%/17% | 11/45%/58%/z-0.8 | 9/44%/52% | 5/20%/50%/z-1.3 | too few (n<15) |
| Level: Naked prior POC | fresh touch from below -> bounce | below | 16 | -4 | +19 | +47 | 41% | 69% | 71% | 51% | 2/50%/17% | 14/71%/58%/z+1.0 | 11/55%/52% | 5/100%/50%/z+2.2 | description only (fails a holdout) |
| Level: Naked prior POC | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 11 | -9 | +18 | +25 | 36% | 64% | 70% | 51% | 2/50%/17% | 9/67%/58%/z+0.6 | 9/56%/52% | 2/100%/50%/z+1.4 | too few (n<15) |
| Level: OI wall (ce) | spot touches the biggest-OI strike from below -> bounce | below | 18 | +7 | +13 | +0 | 68% | 67% | 50% | 67% | 12/58%/58% | 6/83%/83%/z+0.0 | 8/88%/88% | 10/50%/50%/z+0.0 | noise |
| Level: OI wall (ce) | touch from below WITH aggressors hitting into it -> bounce | below | 14 | +7 | +13 | -6 | 67% | 64% | 46% | 67% | 10/60%/58% | 4/75%/83%/z-0.4 | 5/80%/88% | 9/56%/50%/z+0.3 | too few (n<15) |
| Level: OI wall (pe) | spot touches the biggest-OI strike from above -> bounce | above | 32 | -13 | -13 | -17 | 38% | 44% | 41% | 44% | 20/50%/50% | 12/33%/33%/z+0.0 | 18/50%/50% | 14/36%/36%/z+0.0 | noise |
| Level: OI wall (pe) | touch from above WITH aggressors hitting into it -> bounce | above | 22 | -14 | -27 | -30 | 33% | 32% | 35% | 44% | 14/43%/50% | 8/12%/33%/z-1.2 | 14/50%/50% | 8/0%/36%/z-2.1 | inverted in-sample only |
| Level: PDC | fresh touch from above -> bounce | above | 15 | -19 | -19 | -33 | 33% | 40% | 14% | 48% | 6/67%/38% | 9/22%/56%/z-2.0 | 9/33%/61% | 6/50%/31%/z+1.0 | inverted in-sample only |
| Level: PDC | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 9 | -28 | -11 | -41 | 33% | 44% | 12% | 48% | 2/100%/38% | 7/29%/56%/z-1.4 | 8/38%/61% | 1/100%/31%/z+1.5 | too few (n<15) |
| Level: PDC | fresh touch from below -> bounce | below | 16 | -4 | +2 | -11 | 50% | 56% | 44% | 48% | 7/14%/38% | 9/89%/56%/z+2.0 | 9/89%/61% | 7/14%/31%/z-0.9 | noise |
| Level: PDC | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 9 | +11 | +3 | +30 | 67% | 56% | 56% | 48% | 3/0%/38% | 6/83%/56%/z+1.4 | 6/83%/61% | 3/0%/31%/z-1.2 | too few (n<15) |
| Level: PDH | fresh touch from above -> bounce | above | 5 | -43 | -27 | -51 | 0% | 20% | 20% | 63% | 3/33%/62% | 2/0%/67%/z-2.0 | 3/0%/67% | 2/50%/60%/z-0.3 | too few (n<15) |
| Level: PDH | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 4 | -39 | -55 | -63 | 0% | 25% | 25% | 63% | 2/50%/62% | 2/0%/67%/z-2.0 | 2/0%/67% | 2/50%/60%/z-0.3 | too few (n<15) |
| Level: PDH | fresh touch from below -> bounce | below | 14 | +3 | +19 | +27 | 53% | 79% | 79% | 63% | 10/70%/62% | 4/100%/67%/z+1.4 | 6/100%/67% | 8/62%/60%/z+0.1 | too few (n<15) |
| Level: PDH | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 10 | +4 | +14 | +23 | 60% | 70% | 70% | 63% | 7/57%/62% | 3/100%/67%/z+1.2 | 4/100%/67% | 6/50%/60%/z-0.5 | too few (n<15) |
| Level: PDL | fresh touch from above -> bounce | above | 16 | -11 | +0 | -2 | 31% | 50% | 46% | 49% | 0//100% | 16/50%/46%/z+0.3 | 13/62%/50% | 3/0%/40%/z-1.4 | noise |
| Level: PDL | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 6 | -19 | -16 | -51 | 17% | 50% | 25% | 49% | 0//100% | 6/50%/46%/z+0.2 | 3/100%/50% | 3/0%/40%/z-1.4 | too few (n<15) |
| Level: PDL | fresh touch from below -> bounce | below | 23 | +2 | -3 | +0 | 52% | 48% | 52% | 49% | 2/100%/100% | 21/43%/46%/z-0.3 | 21/43%/50% | 2/100%/40%/z+1.7 | noise |
| Level: PDL | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 11 | +3 | -3 | +0 | 64% | 36% | 55% | 49% | 1/100%/100% | 10/30%/46%/z-1.0 | 10/30%/50% | 1/100%/40%/z+1.2 | too few (n<15) |
| Level: Prior POC | fresh touch from above -> bounce | above | 12 | -4 | -7 | -51 | 50% | 50% | 10% | 52% | 0// | 12/50%/52%/z-0.2 | 9/56%/56% | 3/33%/33%/z+0.0 | too few (n<15) |
| Level: Prior POC | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 7 | +1 | +3 | -44 | 71% | 57% | 14% | 52% | 0// | 7/57%/52%/z+0.3 | 5/60%/56% | 2/50%/33%/z+0.5 | too few (n<15) |
| Level: Prior POC | fresh touch from below -> bounce | below | 9 | -15 | +3 | +12 | 20% | 56% | 57% | 52% | 0// | 9/56%/52%/z+0.2 | 9/56%/56% | 0//33% | too few (n<15) |
| Level: Prior POC | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 7 | -14 | +3 | +15 | 29% | 57% | 67% | 52% | 0// | 7/57%/52%/z+0.3 | 7/57%/56% | 0//33% | too few (n<15) |
| Level: Prior VAH/VAL | fresh touch from above -> bounce | above | 23 | -5 | -2 | -8 | 43% | 48% | 45% | 46% | 6/67%/47% | 17/41%/46%/z-0.4 | 16/62%/48% | 7/14%/41%/z-1.4 | noise |
| Level: Prior VAH/VAL | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 14 | +3 | +6 | -4 | 57% | 64% | 50% | 46% | 4/75%/47% | 10/60%/46%/z+0.9 | 9/89%/48% | 5/20%/41%/z-1.0 | too few (n<15) |
| Level: Prior VAH/VAL | fresh touch from below -> bounce | below | 27 | -1 | -7 | -3 | 44% | 44% | 44% | 46% | 9/33%/47% | 18/50%/46%/z+0.4 | 17/35%/48% | 10/60%/41%/z+1.2 | noise |
| Level: Prior VAH/VAL | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 20 | -3 | -3 | -7 | 40% | 50% | 39% | 46% | 7/29%/47% | 13/62%/46%/z+1.1 | 13/46%/48% | 7/57%/41%/z+0.9 | noise |
| Level: Round 100 (futures) | fresh touch from above -> bounce | above | 82 | -5 | -11 | -22 | 42% | 37% | 27% | 45% | 41/41%/49% | 41/32%/40%/z-1.1 | 43/42%/52% | 39/31%/38%/z-0.9 | inverted in-sample only |
| Level: Round 100 (futures) | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 49 | -4 | -8 | -19 | 45% | 35% | 31% | 45% | 24/42%/49% | 25/28%/40%/z-1.2 | 27/41%/52% | 22/27%/38%/z-1.1 | inverted in-sample only |
| Level: Round 100 (futures) | fresh touch from below -> bounce | below | 75 | -6 | +3 | +16 | 43% | 55% | 55% | 45% | 46/57%/49% | 29/52%/40%/z+1.3 | 38/63%/52% | 37/46%/38%/z+1.0 | description only (fails a holdout) |
| Level: Round 100 (futures) | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 39 | -9 | -1 | -2 | 40% | 49% | 48% | 45% | 23/48%/49% | 16/50%/40%/z+0.8 | 18/61%/52% | 21/38%/38%/z-0.0 | noise |
| Level: VWAP | fresh touch from above -> bounce | above | 43 | +3 | -1 | -21 | 57% | 44% | 33% | 41% | 31/35%/35% | 12/67%/52%/z+1.0 | 28/36%/35% | 15/60%/52%/z+0.6 | noise |
| Level: VWAP | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 24 | +5 | +5 | -18 | 64% | 54% | 42% | 41% | 15/40%/35% | 9/78%/52%/z+1.5 | 18/44%/35% | 6/83%/52%/z+1.5 | description only (fails a holdout) |
| Level: VWAP | fresh touch from below -> bounce | below | 28 | -4 | -21 | -5 | 43% | 36% | 43% | 41% | 17/35%/35% | 11/36%/52%/z-1.0 | 18/33%/35% | 10/40%/52%/z-0.8 | noise |
| Level: VWAP | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 14 | -5 | -23 | -3 | 40% | 29% | 46% | 41% | 8/25%/35% | 6/33%/52%/z-0.9 | 9/22%/35% | 5/40%/52%/z-0.5 | too few (n<15) |
| Level: VWAP +/-1 sigma band | fresh touch from above -> bounce | above | 43 | -4 | +1 | -16 | 44% | 53% | 38% | 55% | 27/52%/54% | 16/56%/56%/z+0.0 | 26/58%/51% | 17/47%/61%/z-1.1 | noise |
| Level: VWAP +/-1 sigma band | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 24 | -0 | +4 | -32 | 50% | 58% | 39% | 55% | 13/46%/54% | 11/73%/56%/z+1.1 | 16/62%/51% | 8/50%/61%/z-0.6 | noise |
| Level: VWAP +/-1 sigma band | fresh touch from below -> bounce | below | 50 | -1 | +7 | +14 | 49% | 56% | 65% | 55% | 34/56%/54% | 16/56%/56%/z+0.0 | 29/45%/51% | 21/71%/61%/z+1.0 | noise |
| Level: VWAP +/-1 sigma band | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 24 | +2 | +11 | +6 | 56% | 62% | 52% | 55% | 17/59%/54% | 7/71%/56%/z+0.8 | 13/54%/51% | 11/73%/61%/z+0.8 | noise |
| Level: VWAP +/-2 sigma band | fresh touch from above -> bounce | above | 37 | -8 | -10 | -27 | 35% | 35% | 25% | 46% | 18/39%/48% | 19/32%/45%/z-1.2 | 23/35%/47% | 14/36%/46%/z-0.8 | inverted in-sample only |
| Level: VWAP +/-2 sigma band | touch from above WITH aggressors hitting into it -> bounce (absorption at the level) | above | 20 | -4 | -8 | -24 | 35% | 35% | 26% | 46% | 12/50%/48% | 8/12%/45%/z-1.8 | 13/31%/47% | 7/43%/46%/z-0.2 | inverted in-sample only |
| Level: VWAP +/-2 sigma band | fresh touch from below -> bounce | below | 34 | -3 | +6 | +8 | 49% | 59% | 58% | 46% | 24/54%/48% | 10/70%/45%/z+1.6 | 22/59%/47% | 12/58%/46%/z+0.8 | description only (fails a holdout) |
| Level: VWAP +/-2 sigma band | touch from below WITH aggressors hitting into it -> bounce (absorption at the level) | below | 14 | +8 | +4 | +25 | 53% | 57% | 64% | 46% | 10/50%/48% | 4/75%/45%/z+1.2 | 8/50%/47% | 6/67%/46%/z+1.0 | too few (n<15) |
| Lower-volume retest (VSA test / Wyckoff ST) | retest of previous swing within 15 pts on <=0.6x its volume -> reversal | H | 68 | -8 | -16 | -22 | 33% | 46% | 42% | 60% | 63/43%/57% | 5/80%/68%/z+0.6 | 27/52%/66% | 41/41%/55%/z-1.7 | inverted in-sample only |
| Lower-volume retest (VSA test / Wyckoff ST) | retest of previous swing within 15 pts on <=0.6x its volume -> reversal | L | 84 | -5 | -12 | -10 | 40% | 40% | 41% | 46% | 44/55%/50% | 40/25%/39%/z-1.9 | 27/52%/46% | 57/35%/46%/z-1.7 | noise |
| Microprice (Stoikov) vs mid | microprice - mid >= 1 pt at minute end -> next 1-min direction | any | 1089 | +4 | +6 | +16 | 57% | 58% | 63% | 56% | 679/55%/53% | 410/63%/63%/z+0.4 | 571/59%/58% | 518/57%/55%/z+0.9 | noise |
| Microprice (Stoikov) vs mid | microprice - mid >= 1 pt at minute end -> next 1-min direction | any | 989 | -2 | -5 | -11 | 47% | 45% | 40% | 44% | 602/49%/47% | 387/39%/37%/z+0.8 | 522/48%/42% | 467/42%/45%/z-1.2 | noise |
| OFI (Cont-Kukanov-Stoikov, snapshot) | OFI over last 10 s >= 5 lots -> next 1-min direction | any | 1681 | +2 | +7 | +15 | 54% | 58% | 62% | 56% | 1044/54%/53% | 637/65%/63%/z+1.2 | 898/57%/58% | 783/59%/55%/z+2.1 | noise |
| OFI (Cont-Kukanov-Stoikov, snapshot) | OFI over last 10 s >= 5 lots -> next 1-min direction | any | 1649 | -1 | -3 | -11 | 48% | 47% | 43% | 44% | 1098/50%/47% | 551/41%/37%/z+1.9 | 835/46%/42% | 814/48%/45%/z+1.7 | noise |
| OFI (Cont-Kukanov-Stoikov, snapshot) | OFI over last 60 s >= 5 lots -> next 1-min direction | any | 2276 | +3 | +7 | +17 | 55% | 58% | 64% | 56% | 1375/53%/53% | 901/66%/63%/z+2.1 | 1202/57%/58% | 1074/60%/55%/z+3.5 | noise |
| OFI (Cont-Kukanov-Stoikov, snapshot) | OFI over last 60 s >= 5 lots -> next 1-min direction | any | 2364 | -2 | -3 | -9 | 47% | 46% | 42% | 44% | 1626/47%/47% | 738/43%/37%/z+2.9 | 1220/43%/42% | 1144/49%/45%/z+2.9 | noise |
| One-timeframing (Dalton) | 4 consecutive bars holding higher lows -> continuation up | any | 32 | -8 | -11 | -14 | 35% | 34% | 32% | 43% | 21/43%/46% | 11/18%/38%/z-1.4 | 16/25%/43% | 16/44%/43%/z+0.1 | inverted in-sample only |
| One-timeframing (Dalton) | 4 consecutive bars holding lower highs -> continuation down | any | 23 | +2 | +10 | +28 | 54% | 61% | 73% | 57% | 14/50%/54% | 9/78%/62%/z+1.0 | 14/64%/57% | 9/56%/57%/z-0.1 | noise |
| Opening range (15 min) | first close above the range -> continuation up | any | 7 | +17 | -20 | -70 | 62% | 43% | 29% | 43% | 5/40%/46% | 2/50%/38%/z+0.3 | 4/50%/43% | 3/33%/43%/z-0.3 | too few (n<15) |
| Opening range (15 min) | first close below the range -> continuation down | any | 8 | +7 | +14 | +15 | 75% | 62% | 75% | 57% | 5/60%/54% | 3/67%/62%/z+0.2 | 3/100%/57% | 5/40%/57%/z-0.8 | too few (n<15) |
| POC migration | day POC moved down vs 30 min ago -> continuation down | any | 101 | +3 | +7 | +10 | 54% | 65% | 57% | 57% | 65/63%/54% | 36/69%/62%/z+0.9 | 46/63%/57% | 55/67%/57%/z+1.6 | description only (fails a holdout) |
| POC migration | day POC moved up vs 30 min ago -> continuation up | any | 54 | -4 | +5 | -8 | 42% | 52% | 42% | 43% | 47/53%/46% | 7/43%/38%/z+0.3 | 23/35%/43% | 31/65%/43%/z+2.4 | description only (fails a holdout) |
| Power trades (Quantower/GoCharting) | >= p99.5 volume in <=3 s at one price within 3 min of the extreme -> reversal | H | 110 | -1 | +8 | +14 | 49% | 60% | 62% | 60% | 89/61%/57% | 21/57%/68%/z-1.1 | 53/70%/66% | 57/51%/55%/z-0.6 | noise |
| Power trades (Quantower/GoCharting) | >= p99.5 volume in <=3 s at one price within 3 min of the extreme -> reversal | L | 170 | -2 | -4 | -24 | 48% | 47% | 31% | 46% | 127/46%/50% | 43/49%/39%/z+1.3 | 82/50%/46% | 88/44%/46%/z-0.4 | noise |
| Power trades (Quantower/GoCharting) | ANYWHERE: implied continuation in the aggressor's direction | any | 127 | +2 | -8 | -9 | 53% | 39% | 38% | 44% | 100/38%/47% | 27/44%/37%/z+0.8 | 60/42%/42% | 67/37%/45%/z-1.2 | noise |
| Power trades (Quantower/GoCharting) | ANYWHERE: implied continuation in the aggressor's direction | any | 133 | +5 | +7 | +23 | 54% | 57% | 70% | 56% | 102/61%/53% | 31/45%/63%/z-2.0 | 77/56%/58% | 56/59%/55%/z+0.6 | noise |
| Pressure divergence | aggressor % (3 min) lower than at previous swing by >=10 pts | H | 93 | +4 | +7 | +1 | 62% | 52% | 50% | 60% | 84/49%/57% | 9/78%/68%/z+0.6 | 16/88%/66% | 77/44%/55%/z-1.9 | inverted in-sample only |
| Pressure divergence | lower by >=20 pts | H | 63 | +4 | -2 | -9 | 61% | 44% | 42% | 60% | 61/44%/57% | 2/50%/68%/z-0.6 | 5/80%/66% | 58/41%/55%/z-2.0 | inverted in-sample only |
| Pressure divergence | aggressor % (3 min) lower than at previous swing by >=10 pts | L | 234 | -0 | -7 | -30 | 50% | 39% | 27% | 46% | 95/46%/50% | 139/35%/39%/z-1.2 | 127/42%/46% | 107/36%/46%/z-2.0 | noise |
| Pressure divergence | lower by >=20 pts | L | 127 | +1 | -6 | -26 | 51% | 42% | 34% | 46% | 43/47%/50% | 84/39%/39%/z-0.0 | 64/42%/46% | 63/41%/46%/z-0.8 | noise |
| Queue imbalance at best (L1) | abs Iabs  >= 0.5 at minute end -> next 1-min direction | any | 1288 | +3 | +6 | +15 | 55% | 57% | 61% | 56% | 873/53%/53% | 415/64%/63%/z+0.8 | 654/59%/58% | 634/55%/55%/z-0.3 | noise |
| Queue imbalance at best (L1) | abs Iabs  >= 0.5 at minute end -> next 1-min direction | any | 1214 | -2 | -4 | -8 | 46% | 45% | 43% | 44% | 797/48%/47% | 417/41%/37%/z+1.6 | 623/46%/42% | 591/45%/45%/z+0.2 | noise |
| Queue imbalance at best (L1) | abs Iabs  >= 0.8 at minute end -> next 1-min direction | any | 371 | -2 | -5 | -7 | 46% | 43% | 46% | 44% | 251/47%/47% | 120/34%/37%/z-0.7 | 168/43%/42% | 203/43%/45%/z-0.6 | noise |
| Queue imbalance at best (L1) | abs Iabs  >= 0.8 at minute end -> next 1-min direction | any | 399 | +3 | +9 | +15 | 55% | 57% | 62% | 56% | 263/55%/53% | 136/60%/63%/z-0.5 | 190/55%/58% | 209/58%/55%/z+1.0 | noise |
| Reload / iceberg proxy | >=2 best-level reloads (depleted to <20%, refreshed to >80%) on the defending side in 3 min -> reversal | H | 8 | +6 | +16 | +29 | 50% | 75% | 100% | 60% | 8/75%/57% | 0//68% | 4/100%/66% | 4/50%/55%/z-0.2 | too few (n<15) |
| Reload / iceberg proxy | >=2 best-level reloads (depleted to <20%, refreshed to >80%) on the defending side in 3 min -> reversal | L | 3 | -18 | -55 | -75 | 0% | 0% | 0% | 46% | 0//50% | 3/0%/39%/z-1.4 | 0//46% | 3/0%/46%/z-1.6 | too few (n<15) |
| Sign persistence (Lillo-Farmer splitter) | >=70% of trading seconds buyer-signed over 5 min -> continuation up | any | 220 | -7 | -15 | -22 | 36% | 30% | 25% | 44% | 116/22%/47% | 104/40%/37%/z+0.6 | 73/41%/42% | 147/25%/45%/z-4.8 | inverted in-sample only |
| Sign persistence (Lillo-Farmer splitter) | >=70% seller-signed over 5 min -> continuation down | any | 303 | +3 | -4 | +6 | 56% | 44% | 56% | 56% | 230/41%/53% | 73/53%/63%/z-1.6 | 113/49%/58% | 190/42%/55%/z-3.7 | INVERTED (opposite claim passes) |
| Spread widening at the extreme (adverse-selection proxy) | minute mean spread >=1.5x day median -> reversal | H | 126 | +6 | +19 | +14 | 66% | 70% | 67% | 60% | 87/70%/57% | 39/69%/68%/z+0.1 | 57/74%/66% | 69/67%/55%/z+2.0 | description only (fails a holdout) |
| Spread widening at the extreme (adverse-selection proxy) | minute mean spread >=1.5x day median -> reversal | L | 184 | -2 | +0 | -11 | 48% | 51% | 43% | 46% | 120/59%/50% | 64/34%/39%/z-0.8 | 77/51%/46% | 107/50%/46%/z+0.9 | noise |
| Stacked imbalance | buy stack 2x n>=2 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 79 | -4 | -8 | -13 | 41% | 39% | 32% | 43% | 55/40%/49% | 24/38%/28%/z+1.1 | 39/38%/37% | 40/40%/48%/z-1.0 | noise |
| Stacked imbalance | buy stack 2x n>=3 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 39 | -7 | -12 | -16 | 37% | 31% | 27% | 43% | 26/31%/49% | 13/31%/28%/z+0.3 | 23/35%/37% | 16/25%/48%/z-1.8 | inverted in-sample only |
| Stacked imbalance | buy stack 2x n>=4 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 21 | -8 | -12 | -22 | 44% | 29% | 26% | 43% | 14/29%/49% | 7/29%/28%/z+0.1 | 13/31%/37% | 8/25%/48%/z-1.3 | inverted in-sample only |
| Stacked imbalance | buy stack 3x n>=2 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 68 | -3 | -8 | -14 | 43% | 38% | 33% | 43% | 48/40%/49% | 20/35%/28%/z+0.7 | 32/38%/37% | 36/39%/48%/z-1.1 | noise |
| Stacked imbalance | buy stack 3x n>=3 at previous bar's top FAILED to extend -> reversal | H | 121 | +5 | +5 | +8 | 58% | 60% | 55% | 57% | 70/60%/54% | 51/61%/62%/z-0.2 | 69/62%/57% | 52/58%/57%/z+0.1 | noise |
| Stacked imbalance | buy stack 3x n>=3 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 27 | -4 | -9 | -14 | 40% | 33% | 33% | 43% | 16/38%/49% | 11/27%/28%/z-0.0 | 15/40%/37% | 12/25%/48%/z-1.6 | inverted in-sample only |
| Stacked imbalance | buy stack 3x n>=4 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 12 | -5 | -14 | -36 | 47% | 25% | 27% | 43% | 6/17%/49% | 6/33%/28%/z+0.3 | 9/33%/37% | 3/0%/48%/z-1.7 | too few (n<15) |
| Stacked imbalance | buy stack 4x n>=2 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 60 | -2 | -8 | -16 | 45% | 38% | 33% | 43% | 41/39%/49% | 19/37%/28%/z+0.9 | 30/37%/37% | 30/40%/48%/z-0.9 | noise |
| Stacked imbalance | buy stack 4x n>=3 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 21 | -4 | -12 | -36 | 42% | 29% | 26% | 43% | 12/33%/49% | 9/22%/28%/z-0.4 | 12/25%/37% | 9/33%/48%/z-0.9 | inverted in-sample only |
| Stacked imbalance | buy stack 4x n>=4 at the TOP of a new-high bar -> continuation (vs 1-base) | H | 7 | -1 | -48 | -69 | 50% | 14% | 14% | 43% | 3/0%/49% | 4/25%/28%/z-0.1 | 7/14%/37% | 0//48% | too few (n<15) |
| Stacked imbalance | sell stack 2x n>=2 at the TOP of a new-high bar -> reversal | H | 1 | +0 | +27 | +139 | 100% | 100% | 100% | 57% | 0//51% | 1/100%/72%/z+0.6 | 0//63% | 1/100%/52%/z+1.0 | too few (n<15) |
| Stacked imbalance | sell stack 2x n>=3 at the TOP of a new-high bar -> reversal | H | 1 | +0 | +27 | +139 | 100% | 100% | 100% | 57% | 0//51% | 1/100%/72%/z+0.6 | 0//63% | 1/100%/52%/z+1.0 | too few (n<15) |
| Stacked imbalance | sell stack 3x n>=2 at the TOP of a new-high bar -> reversal | H | 1 | +0 | +27 | +139 | 100% | 100% | 100% | 57% | 0//51% | 1/100%/72%/z+0.6 | 0//63% | 1/100%/52%/z+1.0 | too few (n<15) |
| Stacked imbalance | sell stack 3x n>=3 at the TOP of a new-high bar -> reversal | H | 1 | +0 | +27 | +139 | 100% | 100% | 100% | 57% | 0//51% | 1/100%/72%/z+0.6 | 0//63% | 1/100%/52%/z+1.0 | too few (n<15) |
| Stacked imbalance | sell stack 2x n>=2 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 160 | -1 | +5 | +16 | 48% | 55% | 63% | 57% | 108/52%/54% | 52/62%/62%/z-0.1 | 74/53%/56% | 86/57%/58%/z-0.1 | noise |
| Stacked imbalance | sell stack 2x n>=3 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 115 | +1 | +5 | +13 | 52% | 57% | 60% | 57% | 80/54%/54% | 35/63%/62%/z+0.1 | 52/50%/56% | 63/62%/58%/z+0.7 | noise |
| Stacked imbalance | sell stack 2x n>=4 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 59 | +4 | +7 | +9 | 61% | 59% | 59% | 57% | 43/56%/54% | 16/69%/62%/z+0.6 | 30/57%/56% | 29/62%/58%/z+0.5 | noise |
| Stacked imbalance | sell stack 3x n>=2 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 143 | -1 | +6 | +16 | 49% | 57% | 64% | 57% | 94/54%/54% | 49/61%/62%/z-0.1 | 66/52%/56% | 77/61%/58%/z+0.6 | noise |
| Stacked imbalance | sell stack 3x n>=3 at previous bar's bottom FAILED to extend -> reversal | L | 163 | -4 | -8 | -9 | 41% | 40% | 43% | 43% | 111/43%/46% | 52/35%/38%/z-0.5 | 83/46%/43% | 80/35%/43%/z-1.5 | noise |
| Stacked imbalance | sell stack 3x n>=3 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 94 | +2 | +6 | +12 | 55% | 57% | 59% | 57% | 64/55%/54% | 30/63%/62%/z+0.1 | 43/49%/56% | 51/65%/58%/z+1.0 | noise |
| Stacked imbalance | sell stack 3x n>=4 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 48 | +4 | +11 | +19 | 62% | 60% | 62% | 57% | 34/56%/54% | 14/71%/62%/z+0.7 | 24/54%/56% | 24/67%/58%/z+0.9 | noise |
| Stacked imbalance | sell stack 4x n>=2 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 121 | -1 | +6 | +20 | 49% | 59% | 66% | 57% | 77/56%/54% | 44/64%/62%/z+0.2 | 54/57%/56% | 67/60%/58%/z+0.3 | noise |
| Stacked imbalance | sell stack 4x n>=3 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 70 | +4 | +8 | +19 | 60% | 60% | 60% | 57% | 45/58%/54% | 25/64%/62%/z+0.2 | 32/56%/56% | 38/63%/58%/z+0.7 | noise |
| Stacked imbalance | sell stack 4x n>=4 at the BOTTOM of a new-low bar -> continuation (vs 1-base) | L | 33 | +6 | +9 | +28 | 64% | 61% | 71% | 57% | 23/52%/54% | 10/80%/62%/z+1.2 | 15/47%/56% | 18/72%/58%/z+1.2 | noise |
| Stacked imbalance | buy stack 2x n>=2 anywhere -> continuation | any | 732 | -3 | -7 | -15 | 44% | 42% | 38% | 43% | 446/46%/46% | 286/36%/38%/z-0.6 | 375/45%/43% | 357/40%/43%/z-1.3 | noise |
| Stacked imbalance | buy stack 2x n>=3 anywhere -> continuation | any | 436 | -2 | -8 | -16 | 44% | 42% | 36% | 43% | 244/46%/46% | 192/36%/38%/z-0.5 | 230/45%/43% | 206/38%/43%/z-1.4 | noise |
| Stacked imbalance | buy stack 2x n>=4 anywhere -> continuation | any | 214 | -5 | -9 | -17 | 43% | 43% | 34% | 43% | 105/49%/46% | 109/37%/38%/z-0.3 | 109/48%/43% | 105/37%/43%/z-1.2 | noise |
| Stacked imbalance | buy stack 3x n>=2 anywhere -> continuation | any | 633 | -3 | -7 | -14 | 44% | 43% | 38% | 43% | 377/46%/46% | 256/38%/38%/z-0.1 | 324/46%/43% | 309/39%/43%/z-1.4 | noise |
| Stacked imbalance | buy stack 3x n>=3 anywhere -> continuation | any | 327 | -2 | -6 | -12 | 43% | 43% | 38% | 43% | 179/45%/46% | 148/41%/38%/z+0.8 | 168/48%/43% | 159/39%/43%/z-1.0 | noise |
| Stacked imbalance | buy stack 3x n>=4 anywhere -> continuation | any | 143 | -5 | -8 | -16 | 43% | 44% | 34% | 43% | 67/45%/46% | 76/43%/38%/z+0.9 | 76/51%/43% | 67/36%/43%/z-1.2 | noise |
| Stacked imbalance | buy stack 4x n>=2 anywhere -> continuation | any | 543 | -3 | -7 | -15 | 44% | 43% | 37% | 43% | 316/45%/46% | 227/40%/38%/z+0.5 | 279/47%/43% | 264/38%/43%/z-1.6 | noise |
| Stacked imbalance | buy stack 4x n>=3 anywhere -> continuation | any | 251 | -4 | -8 | -15 | 42% | 40% | 36% | 43% | 138/39%/46% | 113/42%/38%/z+0.7 | 131/45%/43% | 120/35%/43%/z-1.8 | noise |
| Stacked imbalance | buy stack 4x n>=4 anywhere -> continuation | any | 97 | -4 | -10 | -24 | 43% | 41% | 31% | 43% | 42/40%/46% | 55/42%/38%/z+0.6 | 53/47%/43% | 44/34%/43%/z-1.2 | noise |
| Stacked imbalance | sell stack 2x n>=2 anywhere -> continuation | any | 837 | +2 | +6 | +12 | 54% | 57% | 61% | 57% | 535/55%/54% | 302/59%/62%/z-0.9 | 447/56%/57% | 390/57%/57%/z+0.3 | noise |
| Stacked imbalance | sell stack 2x n>=3 anywhere -> continuation | any | 576 | +2 | +5 | +13 | 54% | 56% | 61% | 57% | 366/55%/54% | 210/59%/62%/z-0.8 | 322/56%/57% | 254/57%/57%/z-0.0 | noise |
| Stacked imbalance | sell stack 2x n>=4 anywhere -> continuation | any | 321 | +4 | +6 | +11 | 57% | 56% | 59% | 57% | 199/57%/54% | 122/54%/62%/z-1.8 | 181/54%/57% | 140/59%/57%/z+0.4 | noise |
| Stacked imbalance | sell stack 3x n>=2 anywhere -> continuation | any | 728 | +2 | +7 | +13 | 55% | 58% | 62% | 57% | 460/57%/54% | 268/60%/62%/z-0.5 | 382/57%/57% | 346/60%/57%/z+1.2 | noise |
| Stacked imbalance | sell stack 3x n>=3 anywhere -> continuation | any | 450 | +2 | +6 | +14 | 56% | 57% | 62% | 57% | 283/57%/54% | 167/56%/62%/z-1.5 | 248/55%/57% | 202/59%/57%/z+0.8 | noise |
| Stacked imbalance | sell stack 3x n>=4 anywhere -> continuation | any | 233 | +4 | +5 | +11 | 56% | 55% | 60% | 57% | 146/58%/54% | 87/48%/62%/z-2.6 | 138/51%/57% | 95/60%/57%/z+0.6 | noise |
| Stacked imbalance | sell stack 4x n>=2 anywhere -> continuation | any | 646 | +2 | +7 | +14 | 55% | 59% | 63% | 57% | 406/57%/54% | 240/60%/62%/z-0.4 | 338/57%/57% | 308/60%/57%/z+1.2 | noise |
| Stacked imbalance | sell stack 4x n>=3 anywhere -> continuation | any | 343 | +3 | +6 | +13 | 57% | 57% | 60% | 57% | 208/57%/54% | 135/56%/62%/z-1.5 | 192/53%/57% | 151/61%/57%/z+1.0 | noise |
| Stacked imbalance | sell stack 4x n>=4 anywhere -> continuation | any | 159 | +4 | +4 | +8 | 57% | 53% | 56% | 57% | 100/55%/54% | 59/49%/62%/z-2.0 | 96/47%/57% | 63/62%/57%/z+0.8 | noise |
| Sweep | sweep of prior 30-min high, close above -> continuation (vs 1-base) | H | 80 | -0 | -4 | -9 | 49% | 41% | 44% | 43% | 62/47%/49% | 18/22%/28%/z-0.5 | 38/34%/37% | 42/48%/48%/z-0.1 | noise |
| Sweep | sweep of prior 30-min high, close back below -> failed sweep, reversal | H | 82 | +6 | +10 | +15 | 62% | 56% | 63% | 57% | 53/49%/51% | 29/69%/72%/z-0.4 | 45/60%/63% | 37/51%/52%/z-0.1 | noise |
| Sweep | sweep of prior 30-min low, close back above -> failed sweep, reversal | L | 121 | -1 | -5 | -18 | 48% | 42% | 35% | 43% | 83/47%/46% | 38/32%/38%/z-0.8 | 65/40%/44% | 56/45%/42%/z+0.4 | noise |
| Sweep | sweep of prior 30-min low, close below -> continuation (vs 1-base) | L | 126 | +0 | +6 | +23 | 50% | 56% | 67% | 57% | 77/56%/54% | 49/57%/62%/z-0.7 | 59/53%/56% | 67/60%/58%/z+0.3 | noise |
| Sweep (1-min) | extreme minute: volume >=3x and range >=2x day median -> reversal | H | 21 | +3 | +3 | +0 | 55% | 52% | 50% | 60% | 19/47%/57% | 2/100%/68%/z+1.0 | 8/88%/66% | 13/31%/55%/z-1.7 | noise |
| Sweep (1-min) | extreme minute: volume >=3x and range >=2x day median -> reversal | L | 28 | -4 | -2 | -37 | 43% | 50% | 33% | 46% | 22/50%/50% | 6/50%/39%/z+0.5 | 13/46%/46% | 15/53%/46%/z+0.6 | noise |
| Tape speed at extreme | CONTROL: climax minute -> continuation (vs 1-base) | H | 110 | -5 | -16 | -12 | 42% | 34% | 37% | 40% | 84/42%/43% | 26/8%/32%/z-2.6 | 40/12%/34% | 70/46%/45%/z+0.1 | control |
| Tape speed at extreme | minute volume >=3x day median (climax minute) -> reversal | H | 110 | +5 | +16 | +12 | 58% | 66% | 63% | 60% | 84/58%/57% | 26/92%/68%/z+2.6 | 40/88%/66% | 70/54%/55%/z-0.1 | noise |
| Tape speed at extreme | trading seconds <=0.5x day median (slow) -> reversal | H | 61 | +7 | +14 | -2 | 74% | 69% | 47% | 60% | 41/66%/57% | 20/75%/68%/z+0.6 | 42/62%/66% | 19/84%/55%/z+2.6 | description only (fails a holdout) |
| Tape speed at extreme | trading seconds >=1.5x day median (fast) -> reversal | H | 96 | +4 | +17 | +12 | 61% | 65% | 65% | 60% | 71/52%/57% | 25/100%/68%/z+3.4 | 31/94%/66% | 65/51%/55%/z-0.6 | noise |
| Tape speed at extreme | CONTROL: climax minute -> continuation (vs 1-base) | L | 162 | +2 | +6 | +24 | 53% | 60% | 74% | 54% | 110/63%/50% | 52/54%/61%/z-1.0 | 79/57%/54% | 83/63%/54%/z+1.6 | control |
| Tape speed at extreme | minute volume >=3x day median (climax minute) -> reversal | L | 162 | -2 | -6 | -24 | 47% | 40% | 26% | 46% | 110/37%/50% | 52/46%/39%/z+1.0 | 79/43%/46% | 83/37%/46%/z-1.6 | noise |
| Tape speed at extreme | trading seconds <=0.5x day median (slow) -> reversal | L | 45 | -0 | -5 | -15 | 49% | 40% | 34% | 46% | 33/45%/50% | 12/25%/39%/z-1.0 | 22/32%/46% | 23/48%/46%/z+0.2 | noise |
| Tape speed at extreme | trading seconds >=1.5x day median (fast) -> reversal | L | 163 | +3 | -2 | -38 | 54% | 45% | 25% | 46% | 113/39%/50% | 50/60%/39%/z+3.0 | 59/47%/46% | 104/44%/46%/z-0.4 | noise |
| Thin prints / vacuum (Valtos zero prints) | >=3 interior rows with <=1 lot in a >=1.5x-range bar -> continuation of the bar's direction | any | 5 | -9 | -13 | -9 | 20% | 20% | 40% | 57% | 4/25%/54% | 1/0%/62%/z-1.3 | 4/0%/57% | 1/100%/57%/z+0.9 | too few (n<15) |
| Thin prints / vacuum (Valtos zero prints) | >=3 interior rows with <=1 lot in a >=1.5x-range bar -> continuation of the bar's direction | any | 4 | -2 | -11 | +14 | 50% | 25% | 67% | 43% | 2/50%/46% | 2/0%/38%/z-1.1 | 3/0%/43% | 1/100%/43%/z+1.2 | too few (n<15) |
| Trapped traders | >= 20% of bar volume in bottom 2 rows, close in top third -> reversal up | any | 45 | -3 | -5 | -7 | 39% | 44% | 35% | 43% | 35/49%/46% | 10/30%/38%/z-0.5 | 25/44%/43% | 20/45%/43%/z+0.2 | noise |
| Trapped traders | >= 20% of bar volume in top 2 rows, close in bottom third -> reversal down | any | 46 | +3 | +2 | +3 | 59% | 52% | 55% | 57% | 34/50%/54% | 12/58%/62%/z-0.2 | 17/65%/57% | 29/45%/57%/z-1.3 | noise |
| Trapped traders | >= 30% of bar volume in bottom 2 rows, close in top third -> reversal up | any | 22 | -2 | -5 | -11 | 36% | 45% | 30% | 43% | 19/47%/46% | 3/33%/38%/z-0.2 | 11/45%/43% | 11/45%/43%/z+0.2 | noise |
| Trapped traders | >= 30% of bar volume in top 2 rows, close in bottom third -> reversal down | any | 16 | +2 | -2 | -16 | 62% | 50% | 27% | 57% | 11/45%/54% | 5/60%/62%/z-0.1 | 7/71%/57% | 9/33%/57%/z-1.4 | noise |
| Unfinished auction | finished high (one side zero at the top row) -> reversal (revisit 107/162) | H | 143 | +3 | +8 | +9 | 55% | 57% | 58% | 57% | 101/50%/51% | 42/71%/72%/z-0.1 | 74/62%/63% | 69/51%/52%/z-0.2 | noise |
| Unfinished auction | poor high (both sides printed at the top row) -> revisit/continuation (revisit 17/22) (vs 1-base) | H | 19 | -6 | -8 | -19 | 38% | 37% | 28% | 43% | 14/43%/49% | 5/20%/28%/z-0.4 | 9/33%/37% | 10/40%/48%/z-0.5 | noise |
| Unfinished auction | finished low (one side zero at the bottom row) -> reversal (revisit 173/236) | L | 217 | +1 | -5 | -20 | 51% | 45% | 35% | 43% | 138/48%/46% | 79/39%/38%/z+0.2 | 106/46%/44% | 111/43%/42%/z+0.2 | noise |
| Unfinished auction | poor low (both sides printed at the bottom row) -> revisit/continuation (revisit 26/33) (vs 1-base) | L | 30 | +9 | +11 | +29 | 67% | 70% | 71% | 57% | 22/68%/54% | 8/75%/62%/z+0.8 | 18/72%/56% | 12/67%/58%/z+0.6 | description only (fails a holdout) |
| VSA | climax: new-high bar, volume >=2.5x, range >=1.5x -> reversal | H | 11 | +5 | +5 | +20 | 64% | 64% | 70% | 57% | 9/67%/51% | 2/50%/72%/z-0.7 | 7/71%/63% | 4/50%/52%/z-0.1 | too few (n<15) |
| VSA | upthrust: new-high bar closes in bottom third on volume >=1.5x -> reversal | H | 8 | +6 | +2 | +5 | 78% | 50% | 83% | 57% | 6/33%/51% | 2/100%/72%/z+0.9 | 2/100%/63% | 6/33%/52%/z-0.9 | too few (n<15) |
| VSA | climax: new-low bar, volume >=2.5x, range >=1.5x -> reversal | L | 19 | -7 | -19 | -34 | 37% | 26% | 6% | 43% | 16/25%/46% | 3/33%/38%/z-0.2 | 9/33%/44% | 10/20%/42%/z-1.4 | inverted in-sample only |
| VSA | spring: new-low bar closes in top third on volume >=1.5x -> reversal | L | 15 | +5 | -9 | -27 | 56% | 47% | 43% | 43% | 5/60%/46% | 10/40%/38%/z+0.1 | 9/67%/44% | 6/17%/42%/z-1.3 | noise |
| VSA | bag holding: narrow down bar on >=1.5x volume, mid close -> up | any | 0 | +28 |  |  | 100% |  |  | 43% | 0//46% | 0//38% | 0//43% | 0//43% | too few (n<15) |
| VSA | buying climax (weak close): up bar, volume >=2x, close lower half -> down | any | 3 | -8 | +3 | +16 | 25% | 67% | 100% | 57% | 2/50%/54% | 1/100%/62%/z+0.8 | 0//57% | 3/67%/57%/z+0.3 | too few (n<15) |
| VSA | end of rising market: narrow up bar on >=1.5x volume, mid close -> down | any | 2 | +23 | +25 | +34 | 100% | 50% | 100% | 57% | 1/100%/54% | 1/0%/62%/z-1.3 | 1/0%/57% | 1/100%/57%/z+0.9 | too few (n<15) |
| VSA | no demand: up bar, volume <=0.5x, range <=0.6x median -> down | any | 18 | +2 | +7 | +20 | 50% | 56% | 69% | 57% | 9/56%/54% | 9/56%/62%/z-0.4 | 10/40%/57% | 8/75%/57%/z+1.0 | noise |
| VSA | no supply: down bar, volume <=0.5x, range <=0.6x median -> up | any | 26 | +1 | -10 | -10 | 56% | 38% | 38% | 43% | 15/60%/46% | 11/9%/38%/z-2.0 | 11/27%/43% | 15/47%/43%/z+0.3 | noise |
| VSA | stopping volume: down bar, volume >=2x, close upper half -> up | any | 11 | +0 | +0 | -27 | 45% | 55% | 36% | 43% | 9/44%/46% | 2/100%/38%/z+1.8 | 5/40%/43% | 6/67%/43%/z+1.2 | too few (n<15) |
| Value area acceptance | 2 consecutive closes above prior VAH -> acceptance, up | any | 11 | +9 | +10 | +38 | 62% | 73% | 64% | 43% | 6/100%/46% | 5/40%/38%/z+0.1 | 8/75%/43% | 3/67%/43%/z+0.8 | too few (n<15) |
| Value area acceptance | 2 consecutive closes below prior VAL -> acceptance, down | any | 20 | -1 | +13 | +6 | 45% | 50% | 53% | 57% | 8/62%/54% | 12/42%/62%/z-1.4 | 11/36%/57% | 9/67%/57%/z+0.6 | noise |
| Value area acceptance | back inside after >=1 close above VAH -> rejection, expect POC | any | 6 | -12 | -14 | -25 | 33% | 33% | 17% | 57% | 5/20%/54% | 1/100%/62%/z+0.8 | 4/0%/57% | 2/100%/57%/z+1.2 | too few (n<15) |
| Value area acceptance | back inside after >=1 close below VAL -> rejection, expect POC | any | 11 | -9 | -8 | -16 | 27% | 36% | 36% | 43% | 5/0%/46% | 6/67%/38%/z+1.4 | 5/80%/43% | 6/0%/43%/z-2.1 | too few (n<15) |
| Value area acceptance | back inside after >=1 close below VAL -> rejection, expect POC | any | 3 | +13 | +28 | +39 | 67% | 67% | 50% | 57% | 0//54% | 3/67%/62%/z+0.2 | 2/50%/57% | 1/100%/57%/z+0.9 | too few (n<15) |
| Whole-book imbalance change (tbq/tsq) | 5-min change >= 0.05 -> next 5-min direction | any | 238 | +1 | +1 | +14 | 53% | 51% | 65% | 56% | 151/50%/53% | 87/53%/63%/z-1.9 | 121/52%/58% | 117/50%/55%/z-1.2 | noise |
| Whole-book imbalance change (tbq/tsq) | 5-min change >= 0.05 -> next 5-min direction | any | 203 | -8 | -16 | -21 | 34% | 32% | 35% | 44% | 140/36%/47% | 63/22%/37%/z-2.5 | 95/32%/42% | 108/32%/45%/z-2.6 | INVERTED (opposite claim passes) |


    DAY-LEVEL / DESCRIPTIVE (n = days or events; no verdicts)
      Hawkes-style burst minutes (trading seconds >=1.8x median): next-5-min |move| median 11 pts (n=249) vs 9 pts otherwise (n=5248) -- volatility, not direction
      80% rule setups: 1 days; far VA edge reached later that day in 0 of them
      Single-print bars (>=3 thin interior rows, wide bar): 10; revisited within 60 min: 10
      Naked prior POCs touched on a later day: 12 touches recorded
      IB width vs day range: narrow-IB days (bottom half) median day range 193 vs wide-IB days 251 (n=18 days); median range/IB = 1.92
      Last-30-min momentum (Baltussen): day-so-far return sign matched the 15:00-15:25 sign on 7/14 days
      Overnight inventory counter-auction: first 30 min moved against the opening gap on 7/17 days
