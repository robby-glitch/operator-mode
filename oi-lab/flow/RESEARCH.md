# RESEARCH — the world map of order-flow reads, decoded and tested

Written 23 Oct 2026 for Mary's desk. Clean-room (no TapeMap design read). Three web surveys feed this document — the
platforms (Sierra Chart, ATAS, Bookmap, Jigsaw, MotiveWave, Quantower, NinjaTrader Order Flow+, Exocharts, DeepCharts,
TradingLite, MarketDelta, GoCharting, TradingView, Dhan, Upstox, Zerodha/Sensibull, FYERS, Quantsapp, Opstra), the
schools (Axia, Jigsaw/Davies, orderflows/Valtos, Dalton/Steidlmayer, Wyckoff, VSA/Williams, the auction-market
community, Indian practice) and the microstructure literature (Kyle, Glosten-Milgrom/Harris, Easley-O'Hara PIN/VPIN,
Hasbrouck, Cont-Kukanov-Stoikov OFI, Lipton/Stoikov/Cartea queue reads, Bouchaud, Lillo-Farmer, Hawkes, Baltussen).
Every read below carries its **mechanism** (who must be doing what for it to print), a **definition** with the variants
people actually use, the **data** it needs and whether Upstox v3 live provides it, and its **audit result** on 19 NIFTY
days (`AUDIT.md`). **[M]** measured here, **[I]** inferred/literature.

## 0. What the data can say (measured, it decides every row below)

- The book stream is a **1-second conflated snapshot** (LTP, last qty, cumulative volume, OI, 5 levels, book totals).
  61 % of NIFTY volume is never attributed to a specific print; the largest single print in a month was 38 lots. So
  per-trade reads (Lee-Ready, size bands, reconstructed tape) are impossible; **every tape read here is a 1-second
  bar read**. My quote-rule classification matches Upstox's own 5-minute buy/sell split at Pearson 0.92 [M].
- Depth is 5 levels (30 with `full_d30`, Plus plan, 50 keys); no order IDs, so icebergs, queue position and "liquidity
  added vs pulled" are proxies at best.
- Lots: NIFTY 65, BANKNIFTY 30, SENSEX 20 [M]. SENSEX futures are dead for flow (97 % of seconds trade nothing).
- OI steps every ~63 s; options have no aggressor side in the 10-s chain snapshots (live `full` fixes this).
- 19 days with both legs; the sample fell more than it rose (fresh highs reversed 60 %, fresh lows held 46 %).
- Recorders stop 15:30; NSE F&O trades to 15:40 since 3 Aug 2026.

Audit verdict key: **PLACE** = survived both holdouts · **INV** = opposite claim survived · **near** = lift in both
holdouts, failed on sample size / one point · **noise** · **few** (n < 15) · **n/m** = not measurable here (reason in
AUDIT.md §4) · **day** = day-level descriptive.

## A. Footprint cell reads (per price, per bar)

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| A1 | Bid×ask volume at price | aggressors lift offers (ask vol) or hit bids (bid vol); the passive side is the other | per price: buy lots, sell lots; row size 1–5 pts (Sierra, ATAS, NT, Quantower, MotiveWave, DeepCharts, GoCharting, TV uses close-vs-open) | tape · yes (quote rule on 1-s snapshots) | the measurement under everything; built (flow page) |
| A2 | Per-level delta, delta % | net aggression at a price | ask − bid; (ask − bid)/(ask + bid) | tape · yes | built |
| A3 | Trades count, average trade size, time at price | "large players" when size is high; dwell = contested price | vol/trades; seconds at price (ATAS Time, Quantower Avg size) | per-trade size: n/m; dwell: yes | dwell at the extreme: inverted in-sample at highs (34 % vs 60 %) |
| A4 | Max single trade at level, filtered volume ≥ size | large-lot concentration | Quantower "Max one trade", Sierra Large Volume Trade | n/m (prints are sampled) | — |
| A5 | **Diagonal imbalance** | one side's aggressors overwhelm the diagonal opposite | buy(p) ≥ k·sell(p − tick); k = 150 % (ATAS default), 200–300 % (Quantower), 300 % (TV, GoCharting, LuxAlgo), 400 % (Valtos), 1000 % "major" (Valtos); min volume; ignore-zeros | tape · yes | tested as stacks (A6) |
| A6 | **Stacked imbalances** | "major players who could not fill at one price"; becomes S/R (vendors) | ≥ n consecutive same-side imbalances, n = 2–5; at the extreme vs mid-bar; "failed to extend" | tape · yes | **noise** in every k×n combination (2×/3×/4× × 2/3/4) anywhere, at the top of new-high bars (continuation claim 38–40 % vs 43 %) and at the bottom of new-low bars (59 % vs 57 % once judged against the right base); the failed-stack reversal 60 % vs 57 % |
| A7 | Unfinished auction / poor high-low / "unfinished business" | both sides still trading at the extreme: nothing rejected the price, it just stopped | min(bid, ask) at the extreme row > 0; Sierra "nonzero bid & ask at high/low"; ATAS indicator; TPO 2+ TPOs flat extreme | tape · yes | poor high → revisit: revisit rate 17/22 but price lower 63 % (inverted in-sample); poor low → continuation 70 % vs 57 % (near, n 30); finished high/low → reversal noise |
| A8 | Bar POC, naked POC extension, delta POC | fair-price magnet; delta POC = where the fight was | max-volume row; extension until traded through | tape · yes | extreme POC (A9); naked-POC touches: from below 69 % vs 51 % (near, n 16), from above inverted in-sample |
| A9 | **Extreme POC / stopping volume** | the bar's heaviest row at its extreme = the passive side absorbed the push | POC within the top/bottom 2 rows of a new-high/low bar (Valtos) | tape · yes | new-high bar: 69 % vs 57 % (near, n 16); new-low: noise |
| A10 | Absorption cell (MotiveWave) | imbalance followed by a reversal of N ticks | imbalance row then price reverses ≥ N ticks within the bar | tape · yes (bar-level) | = "stack failed to extend": noise |
| A11 | Intrabar pullback delta (Sierra pullback column, NT Delta SH/SL, DeepCharts Pull Back) | delta accumulated since the bar's high/low shows who is pressing after the extreme | Σδ since the bar high; ≥ 30 % of post-high volume | tape · yes (1-min resolution) | noise at both ends |
| A12 | **Inverse imbalance / imbalance reversal (trapped)** | aggressors at the extreme are left offside when the bar closes against them | buy imbalances in the top 2 rows, close in the bottom third (Valtos, Dale "trapped traders") | tape · yes | noise (55 % vs 57 %; 43 % vs 43 %) |
| A13 | Trapped traders by volume share | heavy volume at the extreme that reverses = inventory offside | ≥ 20 % / 30 % of bar volume in the extreme 2 rows, close in the far third | tape · yes | noise |
| A14 | Imbalance reload (Valtos) | a trader working size at one price in consecutive bars | same-side imbalance at the same price in consecutive bars | tape · yes | noise (buy: 40 % vs 43 %; sell: 54 % vs 57 %) |
| A15 | Zero / thin prints, hidden gaps, single prints (Valtos, Dalton) | a sweep or vacuum: nobody traded there | ≥ 3 interior rows ≤ 1 lot in a wide bar | tape · yes | few (n 9); single-print bars revisited 10/10 within 60 min (day) |
| A16 | Excess / tails (Dalton) | responsive other-timeframe rejection | ≥ 2–3 single-print rows at the extreme | tape/TPO · yes | few (n 2) |
| A17 | Lopsided / focus presets, value area per bar | display | — | — | — |

## B. Bar-level delta reads

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| B1 | Bar delta, min/max delta, delta change, delta % | net aggression per bar | ask − bid per bar | tape · yes | built |
| B2 | **Bar delta divergence** | price moved against the aggressors (passive side won) | up-close bar with negative delta (and mirror); new-high bar with negative delta; delta flip at the extreme bar | tape · yes | **noise** (all six variants, 1-min and 5-min) |
| B3 | Delta reversal (Axia 2-interval) | aggressive sellers exhaust and are replaced by aggressive buyers | hard minute with the extreme followed by a hard minute against it | tape · yes | noise |
| B4 | Delta surge / stack / breakout (Valtos) | growing initiative | 3 bars of growing same-sign delta | tape · yes | up: inverted in-sample (25 %, n 20); down: noise |
| B5 | Delta tail / absorption bar (Valtos) | big delta, small range = absorbed | abs(δ) ≥ 50 % of median volume in a ≤ 0.6×-range bar | tape · yes | few (n 3) |
| B6 | **Effort vs result within the bar** (Wyckoff law, COT = "did the aggressor win") | volume that fails to move price | λ = lots per point of the bar/minute vs typical; the detector's ABSORB | tape · yes | **PLACE** as λ ≥ 2× at highs (75 % vs 60 %); the flow detector's ABSORB-at-highs 68 % vs 60 % |
| B7 | Aggressor markout / realized spread ("did the aggressor get paid") | adverse selection vs the passive side | minute δ ratio ≥ 30 % on ≥ 50 lots → next 1 / 5 min same direction | tape · yes | noise (−1 to +2 points) |
| B8 | Delta-driven bar types (NT Delta Bars, Price-on-Volume) | display | — | — | — |

## C. Cumulative-delta reads

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| C1 | Session CVD (line / HL candles), reset day/session | the running score of aggression | Σδ since open | tape · yes | built |
| C2 | **CVD divergence, swing-to-swing** | price made a new extreme, aggression did not: "upar bina kharidari" | spot beyond the last confirmed swing, CVD not beyond that swing's CVD; + "no hitting now"; volume-normalised (CVD − CVD at swing)/volume since ≤ −0.1 | tape · yes | at highs **INV** (47 % vs 60 %; the CONTROL "CVD confirms" held 75 %); at lows near (60 % vs 46 %; normalised 72 % vs 46 %, holdouts z +3.7/+2.4, tune n 3/6) |
| C3 | CVD divergence, multi-timeframe | same, windowed | δ over 3 / 5 / 15 min ≤ 0 at the extreme; delta ratio ≤ −0.2 | tape · yes | noise at highs (every window); 5-min ratio at lows near-ish (55 % vs 46 %, fails CHRONO) |
| C4 | CVD divergence in volume time (Easley volume clock) | the same in bucket time | δ over the last 300 lots against the extreme | tape · yes | noise |
| C5 | 5-min-bar CVD divergence | higher high with lower bar delta / lower bar-CVD | vs the previous new-high bar | tape · yes | noise |
| C6 | Pressure divergence | buy % falling across successive highs | aggressor share (3 min) lower than at the previous swing by 10 / 20 points | tape · yes | highs inverted in-sample; lows noise |
| C7 | **Absorption divergence** | successive highs with rising absorbed volume | volume at the extreme price ≥ 1.5× the previous swing's | tape · yes | noise |
| C8 | **Exhaustion divergence** | successive extremes printing less volume | volume at the extreme price (or the extreme minute) ≤ 1/1.5× the previous swing's | tape · yes | **inverted in-sample at lows** (34 % vs 46 %, z −3.2/−4.6): a quieter new low kept falling; highs noise |
| C9 | Effort vs result across swings (Axia, Wyckoff) | this leg needs more lots per point than the last same-direction leg | λ_leg ≥ 1.5× / 2× previous | tape · yes | ≥ 2× at highs 70 % vs 60 % (near); lows noise |
| C10 | Rotation health (Axia) | counter-move volume shrinking = trend healthy | last pullback volume ≤ 0.6× / ≥ 1.5× the one before | tape · yes | not enough swings (few) |
| C11 | CVD by trade-size band (ATAS CVD Pro / Market Power) | separate large and small participants | Σδ for prints ≥ size | n/m (sampled prints) | — |
| C12 | Lower-volume retest (VSA test, Wyckoff ST, Valtos "seeing double") | the retest finds no supply | retest within 15 pts of the previous swing on ≤ 0.6× its volume | tape · yes | highs inverted in-sample (46 % vs 60 %); lows noise |

## D. DOM / depth reads

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| D1 | Bid/ask size per level, cumulative size | resting intent | 5 levels; 30 with full_d30 | depth · yes (5) / Plus (30) | built (book card) |
| D2 | **Pulling / stacking** (Jigsaw, NT, Sierra, Quantower "liquidity changes") | pullers cancel to avoid a move; stackers add to front-run a hold | signed depth change since the last BBO change; meter = +Δbid − Δask | depth · yes (snapshot differences) | as **whole-book imbalance change**: **INV** (32 % vs 44 %): the side adding resting depth was the side that lost; as best-level pulls (≥ 2/min): too few / noise |
| D3 | Recent traded at bid / at ask (reset on BBO change) | active vs passive at the touch | Σ classified volume while the best price is unchanged | tape+depth · yes | = DOM absorption (D7) |
| D4 | **Order-book imbalance** (Bookmap, Quantower, Cartea/Lipton) | more resting size on one side predicts the next tick | I = (bid − ask)/(bid + ask) at L1; over 5 levels; distance-weighted | depth · yes | L1 |I| ≥ 0.5 / 0.8 → next minute: +0 to +1 point (noise); 5-level |imb| ≥ 0.3 → next 5 min: 0 (noise) |
| D5 | Total bid − total ask depth (MotiveWave DOM Power, Sierra depth bars, tbq/tsq) | "support/resistance" | book totals from the exchange | book totals · yes | level: structural (−0.1 to −0.2 all day on NIFTY); change: **INV** (D2) |
| D6 | Microprice (Stoikov), weighted mid | fair value inside the spread | (ask·bq + bid·aq)/(bq + aq) | depth · yes | drift ≥ 1 pt → next minute: +2 points (noise) |
| D7 | **DOM absorption at a resting level** (Jigsaw "offers stay firm", Bookmap Absorption) | a passive level absorbs ≥ k× its displayed size without being traded through | traded at the best level ≥ 2× its max displayed (≥ 30 lots), level then moves away | tape+depth · yes | noise at extremes (57 % vs 60 %, 48 % vs 46 %) and anywhere |
| D8 | Reload / iceberg proxy (Jigsaw "reload", Bookmap native/synthetic icebergs) | hidden size refreshed as consumed | best size depleted to < 20 % of its max then back to > 80 % at the same price; ≥ 2 / ≥ 4 per 3 min | depth · proxy only (needs MBO for the real thing) | few (n 8 / 3) |
| D9 | Thicken-up (Jigsaw) | more contracts needed per tick as the turn nears | lots per tick rising over the last ticks of a leg | tape+depth · yes | = λ (B6 / C9) |
| D10 | Depth pull / spoof / flicker | size vanishes before being hit | best-level size collapses ≥ 3× with no trade | depth · yes (1-s; sub-second flicker invisible) | few / noise; the STACK → PULL sequence at lows (flow DETECTOR) is the informative shape |
| D11 | Number of orders per level, MBO lists, queue position, Depth Rank / Qty Ahead (Upstox) | queue reads for execution | — | n/m (Upstox gives your own order's rank only) | — |
| D12 | Large Lot Tracker, demand/supply zones from the largest resting quantities (Bookmap, Upstox) | a dominant resting participant | largest single resting order estimate; top-N resting sizes | n/m beyond 5 levels (30 with Plus) | — |
| D13 | Pre-move oscillation (Jigsaw: 2 levels for 20–30 s before the move) | the book decides before price does | seconds within 2 levels before a break | tape+depth · yes | dwell variant: inverted in-sample at highs |

## E. Heatmap / liquidity reads

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| E1 | Historical book heatmap, liquidity walls (Bookmap, Sierra, NT, Quantower, TradingLite, ATAS DOM Levels) | resting liquidity as magnet/S-R; fading before touch = pulled | max or last size per level per bar | depth · 5 levels only (30 on Plus) | n/m beyond 5 levels; what 5 levels show: book stack at the extreme 66 % vs 60 % at highs (fails ALT), bid stack at lows a negative tell (flow DETECTOR: 18/50) |
| E2 | Liquidity added vs pulled, whale filters (Bookmap LT Pro) | passive intent over time | MBO adds/cancels by size | n/m | — |
| E3 | Iceberg events (D/T/E/C), stop-run chains (Bookmap Stops & Icebergs, DeepCharts) | hidden size; forced liquidations across levels | MBO | n/m (proxies D8, sweeps) | — |
| E4 | Absorption indicator (Bookmap, DeepCharts V-Tracker P/A levels) | passive limits meeting aggression with price stalling | vendor logic | proxy = D7 / B6 | B6 PLACE, D7 noise |

## F. Profile / TPO reads

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| F1 | Volume profile POC / VAH / VAL (70 %), developing and naked POC | where business was done; untraded prior POCs attract | standard VA algorithm from the POC outward | tape · yes | day-POC touch from below with absorption 80 % vs 54 % (near, n 20); POC alone noise; naked POC from below near (n 16) |
| F2 | **HVN / LVN** | HVN = accepted value (bounce), LVN = rejected (traverse) | three detections: local maxima/minima of a 5-row-smoothed profile; top/bottom 20 % quantiles; ≥ 2× / ≤ ½ both neighbours | tape · yes | touches alone: noise (50 % ≈ base) for all three; **HVN from below with aggressors hitting into it: 59–61 % vs 50 % (near, all three methods)**; LVN(local) traverse from above 58 % vs 49 % (near); LVN(q) traverse from below worse than base |
| F3 | POC migration (dynamic levels) | value moving = trend | day POC vs 30 min ago ± 2 rows | tape · yes | down: 65 % vs 57 % (near); up: noise |
| F4 | Value-area acceptance / rejection, initiative vs responsive, the 80 % rule | trade outside value with delta = initiative; back inside = responsive; 80 % rule traverses the VA | 2 consecutive closes outside; back inside; open outside + 2×30 min inside | tape · yes | initiative buying/selling noise (42 % vs 43 %; 60 % vs 57 %); acceptance/rejection few; 80 % rule n 1 (Dalton himself: "do not really work") |
| F5 | Initial balance, range extension, day types, open types | other-timeframe presence | IB = first 60 min; extension ratio; narrow IB → trend | tape · yes | IB breakouts few (n 5 / 11); narrow-IB days had *smaller* ranges (day) |
| F6 | One-timeframing | one side never lets the prior period's extreme trade | 4 consecutive bars with higher lows / lower highs | bars · yes | up: inverted in-sample (34 % vs 43 %); down: noise |
| F7 | Single prints, ledges, minus development, poor high/low, excess tails | fast one-directional moves revisit; tails hold | TPO vocabulary | tape · yes | single prints 10/10 revisited (day); poor/finished see A7; tails few |
| F8 | P / b / double-distribution shapes, inventory too long/short, "short in the hole", overnight counter-auction (~75 %) | old business (short covering / liquidation) vs new money | profile skew; gap vs first-30-min direction | bars · yes | counter-auction 7/17 days (41 %), not 75 % (day) |
| F9 | VWAP, buyer/seller VWAP, ±1σ / ±2σ bands, anchored | institutional benchmark | Σpv/Σv; σ from the volume-weighted price spread | tape · yes | VWAP touches noise (41 % base); with absorption from above 54 % vs 41 % (near, n 24); ±2σ from above inverted in-sample; ±2σ from below 59 % vs 46 % (near, n 34) |
| F10 | Prior-day high / low / close, prior VAH / VAL / POC, round numbers, OI walls | memory levels; where stops sit | fresh touch within 6 pts (10 for OI walls on spot) | yes | PDH from below 79 % vs 63 % (few, n 14); PDL/PDC/prior VA noise or few; round-100 from above **inverted in-sample** (37 % vs 45 %), from below 55 % vs 45 % (near); OI call wall 67 % base, put wall 44 % (too few to separate) |

## G. Tape / time-and-sales reads

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| G1 | **Speed / pace of tape** (ATAS, MotiveWave, Jigsaw Pace, DeepCharts) | acceleration = breakout, stops, robots; deceleration = exhaustion | trading seconds or lots per minute vs the day median: fast ≥ 1.5×, slow ≤ 0.5×, climax ≥ 3× | tape · yes | slow at highs 69 % vs 60 % (near); fast / climax noise (climax at highs 66 % vs 60 % fails ALT); at lows noise |
| G2 | Tape patterns (ATAS): chains at one price, fast clusters (= HFT), big single prints (= bigger players) | — | min print volume, chain volume, time between prints | n/m (prints sampled) | — |
| G3 | Reconstructed tape (Jigsaw), Smart Tape aggregation | regroup split prints to the original order size | — | n/m | — |
| G4 | Hawkes self-excitation / branching ratio (Hardiman-Bouchaud) | bursts beget bursts; the level is always near-critical, only the change informs | n ≈ 1 − √(mean/var) of window counts; burst = seconds-with-trades ≥ 1.8× median | tape · yes | burst minutes: next-5-min abs(move) 11 vs 9 pts — volatility, not direction (day) |
| G5 | Sign persistence / long memory of order signs (Lillo-Farmer): "a splitter is working" | order splitting makes signs persistent | ≥ 70 % same-signed trading seconds over 5 min → continuation | tape · yes | seller-signed → down **INV** (44 % vs 56 %); buyer-signed → up inverted in-sample (30 % vs 44 %): persistent one-sided flow mean-reverted |
| G6 | Change-point in signed flow / metaorder start (Tsaknaki-Lillo-Mazzarisi) | a new metaorder shifts the flow mean | 3 consecutive minutes ≥ 30 % of typical volume same-signed | tape · yes | noise both sides |
| G7 | Volume clock / volume bars (Easley-López de Prado-O'Hara) | HFT decides in volume time | equal-volume buckets | tape · yes | C4 noise; OFI in volume time queued |

## H. Big-trade / block reads

| # | read | mechanism | definition · variants | data · live | audit |
|---|---|---|---|---|---|
| H1 | Large single / aggregated trade markers, auto thresholds (Sierra, ATAS Big Trades, NT Trade Detector, MotiveWave, DeepCharts Deep Trades) | institutional size | ≥ threshold or SD-based | n/m per print; **as volume at price**: yes | big volume at the extreme row of a new-low bar: n 1 (few); the detector's ★ (p99 of per-minute per-price volume) is the usable definition |
| H2 | **Power trades** (Quantower, GoCharting) | abnormal volume in seconds at one price = "institutional entry / turning point" | ≥ p99.5 of 3-second volume at one price | tape · yes | noise at extremes (60 % vs 60 %; 47 % vs 46 %) and anywhere |
| H3 | Large aggressor hitting large passive (DeepCharts Diamond), Auction Vista circles | the fight itself | MBO | n/m (D7 proxy) | — |
| H4 | Indian "big prints" (198K / 300K on GoCharting) | volume at one price over a bar | adaptive p99 per price per minute [M: max single print 38 lots, so this is the only definition that exists on NSE] | yes | built on both pages |

## I. OI / positioning reads (the India-native layer; the OI audit owns the detail)

| # | read | mechanism | definition | data · live | audit |
|---|---|---|---|---|---|
| I1 | OI × price quadrant (GoCharting OI Sense, Dhan buildup, ATAS OI Analyzer) | new vs closing positions | long buildup / short buildup / short covering / long unwinding | futures OI · yes | at highs: short covering 66/94 (+16) in the OI study; here "delta + OI" rows: new shorts at lows → continuation 61 % vs 54 % (split holdouts) |
| I2 | Delta vs OI divergence | buying with OI falling = borrowed money | δ_10 > 0 ∧ ΔOI_10 < 0 at a high | yes | noise as a stand-alone reversal read; the OI-leg quadrant remains the better form |
| I3 | Call / put walls, OI shift, writing vs covering via premium + IV, PCR, max pain, GEX, Vtrender MFLOW | writers defend strikes they are short; migration = regime | see `oi-lab/RESEARCH.md` and `AUDIT_OI.md` (the parallel OI audit) | chain · yes | OI-wall touches here: too few to separate |
| I4 | Liquidations, funding, net longs/shorts (Exocharts, TradingLite) | crypto-only | — | n/a on NSE | — |

## J. Academic microstructure measures (decoded for the 1-second stream)

| # | measure | formula | computable here | predicts | audit |
|---|---|---|---|---|---|
| J1 | **Kyle λ** (price impact per signed volume) | Δmid = λ·q; practitioner form lots per point over a window vs the day median | yes | liquidity, not direction — but **at extremes it is effort-vs-result** | **PLACE** both ways: λ ≥ 2× at highs → reversal 75 % vs 60 %; λ ≤ 0.5× at lows → continuation 77 % vs 54 % |
| J2 | **OFI** (Cont-Kukanov-Stoikov) | e_n = 1{b_n ≥ b_{n−1}}q^b_n − 1{b_n ≤ b_{n−1}}q^b_{n−1} − 1{a_n ≤ a_{n−1}}q^a_n + 1{a_n ≥ a_{n−1}}q^a_{n−1}; ΔP ≈ (c/depth)·OFI, R² ≈ 65 % contemporaneous at 10 s | yes (snapshot version) | contemporaneous; next-minute weakly | OFI ≥ 5 lots over 10 s / 60 s → next minute: 58 % vs 56 % up, 47 % vs 44 % down — a real +2/+3, below the bar (noise) |
| J3 | Multi-level / integrated OFI (Xu-Gould-Howison, Cont-Cucuringu-Zhang) | Σ_m β^m MLOFI^m, Ridge/PCA | yes (5 levels) | 10-s | queued |
| J4 | **Queue imbalance at best** (Lipton et al., Gould-Bonart, Cartea) | I = (q^b − q^a)/(q^b + q^a); P(up) logistic in I; AUC 0.75–0.8 on large-tick US names | yes | next mid move (seconds) | at the 1-minute horizon +0/+1 point (noise); NIFTY fut spread ≈ 4–5 pts = 40–50 ticks, i.e. a small-tick regime where the literature itself finds weak power |
| J5 | Microprice (Stoikov) | Markov expectation of the next mid given (I, spread) | yes | next mid | drift ≥ 1 pt → next minute +2 (noise) |
| J6 | Depth-imbalance predictors (Cao-Hansch-Wang; NSE: Tripathi-Dixit-Vipul 5-min, Gupta-Kumar) | imbalance along the book → 5-min returns, dead by 30 min | yes | 1–5 min | 5-level |imb| ≥ 0.3 → 5 min: 0; whole-book change → **INV** |
| J7 | Realized / effective spread, markout | eff = 2D(P − M); real = 2D(P − M_{+5}); impact = eff − real | yes (approx) | 1–5 min | aggressor markout noise (B7) |
| J8 | Glosten-Milgrom / Glosten-Harris spread decomposition | adverse-selection share of the spread | approx (spread widening as the proxy) | — | spread ≥ 1.5× median at a high → reversal 70 % vs 60 % (near) |
| J9 | VPIN / BVC (Easley-López de Prado-O'Hara; Andersen-Bondarenko critique) | buckets of V; VPIN = Σ abs(V_B − V_S)/(nV) | yes | volatility (mechanically) | not re-tested: C3/C4 cover the directional claim (noise); G4 covers the volatility claim (day) |
| J10 | PIN | daily Poisson mixture | no (multi-day) | — | n/m |
| J11 | Hasbrouck VAR impulse response, information share | permanent impact; which market leads | approx (needs many days) | research | n/m live |
| J12 | Square-root impact, propagator, latent liquidity (Bouchaud, Tóth) | ΔP = Y σ √(Q/V); transient impact decays | scale only (no metaorders) | — | n/m; the lesson used: visible 5-level depth is not supply |
| J13 | Lillo-Farmer long memory | sign autocorrelation ~ ℓ^−0.6 | yes | persistence, not returns | G5 INV |
| J14 | Hawkes / endogeneity ratio | n ≈ 1 − √(E[N]/Var[N]) | yes | clustering | G4 day |
| J15 | Volume clock | equal-volume bars | yes | — | C4 noise |
| J16 | Gamma-driven intraday momentum (Baltussen et al.), gamma fragility (Barbon-Buraschi) | last-30-min return ∝ day-so-far return when hedgers are short gamma | prices: yes; sign of gamma: assumption | last 30 min | 7/14 days matched (day; recorders stop 15:30) |
| J17 | Almgren-Chriss execution impact | — | yes but irrelevant at 5 lots | — | — |

## K. School composites (named setups that combine the rows above)

| school | setup | rows it uses | what the audit says |
|---|---|---|---|
| Jigsaw / Davies | the three reversal signals: offers stay firm → buyers fade → "the roll" | D7 → G1 slow → B3 | D7 noise, G1-slow near at highs, B3 noise; as a **sequence** it is the 11:10–11:14 top on 22 Oct (STACK → SELL-INTO → EXHAUST) — sequences are shown on the pages, the tables score single rows |
| Axia | iceberg break with pace change and LVN left behind; exhaustion move (excess / absorption); failed-break delta squeeze; healthy vs warning rotation | D8, G1, F2, B6, C2, C10 | B6 PLACE; the rest few or noise |
| Valtos | stacked / multiple / major imbalances, reload, inverse imbalance, unfinished business, delta tail / surge / stack, extreme POC, seeing double | A6, A14, A12, A7, B5, B4, A9, C12 | all noise or few except extreme POC at highs (near); Valtos himself is "not a fan" of unfinished business and it did not test |
| Dalton / Steidlmayer | IB, day types, one-timeframing, singles, tails, poor extremes, POC migration, 80 % rule, inventory, P/b | F5–F8 | POC migration down near; poor low near; 80 % rule and IB few; narrow-IB-trend and counter-auction folklore did not hold |
| Wyckoff / VSA | spring, upthrust, climax, test, no demand / no supply, stopping volume, effort vs result | C12, B6, bar rules | effort vs result (λ) PLACE; the bar patterns few or noise |
| Indian practice | OI × price, walls, writing vs covering, big prints, VWAP + CVD, PDH/PDL, expiry bursts, COT vs delta | I1–I3, H4, F9, F10, B6 | λ PLACE; OI leg in the OI audit; big prints need the volume-at-price definition |

## L. Ranking for Mary's desk (what the audit supports, in order)

1. **Effort per point at the extreme (λ)** — the one read that passed both holdouts at both ends: expensive highs
   reverse, cheap lows continue. Show it as "lots per point: 2.3× normal" beside the extreme.
2. **Absorption at a level with aggressors hitting into it** — HVN/POC/VWAP touches only matter when someone is hitting
   into them (59–80 % vs 41–54 %); a touch alone is a coin.
3. **Cross-index non-confirmation** (NIFTY fresh high, BANKNIFTY below its 30-min high) — 70 % vs 60 % at highs; a
   filter, not a trigger.
4. **Slow tape / wide spread at a high** — the exhaustion tells that came closest to passing.
5. **The inverted reads as warnings**: CVD divergence at highs, five minutes of one-sided selling, resting bids
   stacking, round-number touches from above, a quieter new low — each of these points the *other* way on these days.
6. **Volume-normalised CVD divergence at lows** — the one divergence that may survive with more days.
7. Everything in the footprint cell family (stacks, reloads, inverse imbalances, trapped-by-volume, unfinished
   auctions) is **description, not prediction**, on NSE 1-second data; keep it on the ladder for reading, never for a lean.

## Sources

Platforms: Sierra Chart Numbers Bars / VbP / TPO / depth docs (sierrachart.com/index.php?page=doc/NumbersBars.php and
StudiesReference), ATAS indicator docs and blog (atas.net), Bookmap knowledge base (bookmap.com/knowledgebase), Jigsaw
daytradr pages and nexusfi threads, MotiveWave volume/order-flow guide (docs.motivewave.com), Quantower help
(help.quantower.com), NinjaTrader Order Flow+ help (ninjatrader.com/support/helpGuides/nt8), Exocharts, DeepCharts help
center, TradingLite (github Xopry/TradingLite), MarketDelta strategy guide, GoCharting docs (gocharting.com/docs/orderflow),
TradingView footprint / CVD / TPO / profile help, Dhan, Upstox TBT features, Zerodha 20-depth, Sensibull, FYERS, Quantsapp.
Schools: Axia Futures course and blog; Jigsaw lessons 1–11 and PDFs; orderflows.com pattern catalogue and video index;
Dalton/Steidlmayer via LuxAlgo concept library, marketcalls, nexusfi; Wyckoff (StockCharts tutorial); VSA (LuxAlgo,
tradingsetupsreview, ATAS VSA series); Trader Dale; FT71 (Bookmap interview); OrderflowHQ, VolumeLens, AlgoTest, Vtrender,
marketcalls masterclass. Literature: Kyle 1985; Hasbrouck 1991/1995/2009; Glosten-Milgrom 1985, Glosten-Harris 1988;
Easley et al. 1996 (PIN), 2012 (VPIN), 2016; Andersen-Bondarenko 2014; Lee-Ready 1991; Ellis-Michaely-O'Hara 2000;
Chakrabarty-Pascual-Shkilko 2015; Cont-Kukanov-Stoikov 2014 (arXiv 1011.6402); Xu-Gould-Howison 2019 (arXiv 1907.06230);
Cont-Cucuringu-Zhang 2023; Lipton-Pesavento-Sotiropoulos 2013 (arXiv 1312.0514); Gould-Bonart 2016 (arXiv 1512.03492);
Cartea-Donnelly-Jaimungal 2018; Stoikov 2018 (microprice); Cao-Hansch-Wang 2009; Tripathi-Dixit-Vipul 2021 (NSE);
Gupta-Kumar 2025 (NSE LOB); Tóth et al. 2011 (arXiv 1105.1694); Bouchaud et al. 2004 (propagator); Lillo-Farmer 2004;
Tsaknaki-Lillo-Mazzarisi 2023 (arXiv 2307.02375); Hardiman-Bercot-Bouchaud 2013 (arXiv 1302.1405); Easley-López de
Prado-O'Hara 2012 (volume clock); Baltussen-Da-Lammers-Martens 2021 (JFE); Barbon-Buraschi (gamma fragility);
Ni-Pearson-Poteshman-White 2021. Upstox Market Data Feed V3 docs (modes, limits). The three survey reports (platforms,
schools, literature) with per-claim URLs are reproduced in the session record; the URLs above are the primary ones used.
