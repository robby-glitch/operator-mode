# RESEARCH — the world map of how option and OI data is read, decoded and tested (NIFTY / BANKNIFTY / SENSEX desk)

Clean-room, rewritten 23 Oct 2026. Supersedes the 22 Oct catalogue (34 methods, mostly described, a handful tested).
This file is the **map**: every distinct read found in Indian practice, global dealer-positioning tools, the academic
literature and market-maker books, decoded (who must be doing what for the read to appear, and why that would move
price), with its formula, the variants worth testing, the data it needs, and whether our recordings can measure it.
The **results** are in `AUDIT_OI.md` (every read × variant, train / holdout, verdict). The per-index raw tables are
`audit_NIFTY.md`, `audit_BANKNIFTY.md`, `audit_SENSEX.md`, `audit_CROSS.md`; code in `proto/features.py`, `proto/audit.py`.

Tags: **[M]** measured on the recordings, **[I]** inferred / literature / vendor claim. Hinglish chips are the words a
live screen would show beside the number.

---

## 0. The data, re-measured (this decides what can be tested)

| Fact | Value | Consequence |
|---|---|---|
| Chain snapshot cadence [M] | median 11 s | fine for premiums, IV, quotes |
| OI update cadence [M] | a leg's OI steps every ~63 s, 85–91 % of legs together | OI is a one-minute step function; "speed" below a minute does not exist |
| **Strike window [M, new]** | **17 strikes fixed by the opening subscription** (the recorder re-centres only inside a wider subscribed set; on 8 Oct 2026 the window was 22150–22950 all day while spot fell 22543 → 22231, leaving two strikes below spot) | every two-sided read (PCR, walls, max pain, OI range, skew, flip) is **coverage-dependent**; the audit requires ≥ 3 strikes each side (`n_below`, `n_above`) and reports the rest as degraded |
| IV units [M, new] | the chain records IV as a **fraction** (0.13 = 13 %); the backtest files use percent | the 22 Oct greeks derived from IV were off by 100×; fixed in `features.py` (`iv_frac`) |
| Recorded greeks [M] | Upstox `delta`, `gamma` present on most legs; missing on some | BS fallback from IV (r = 6.5 % [I]); vanna and charm are always BS (not in the feed) |
| Futures OI [M] | 1-min bars for 15 of 38 days; 1-s book for 19 days (from 22 Sep); 5-min Upstox bars for 19 days | `features.py` builds one per-minute futures series per day from the best source and stamps it (`fut_src`) |
| Only the nearest expiry recorded | one expiry per index | term structure, rollover %, calendar skew, next-expiry walls: **not measurable here** |
| Participant-wise OI [M, new] | 45 trading days 18 Aug – 22 Oct (23 on disk + 22 fetched from `nsearchives.nseindia.com/content/nsccl/`; 14 Sep, 2 Oct, 20 Oct = 404 holidays) | EOD-only reads get n ≈ 44 next-day outcomes |
| Session end [M] | recorders stop 15:30:01; NSE F&O trades to 15:40 since 3 Aug 2026 (confirmed, sources §6) | the last ten minutes are unrecorded; "close" statistics are 15:29 statistics |
| Partial days [M] | 15 of 38 NIFTY days are partial | day-type reads use only days recorded to ≥ 15:20 |
| Expiry calendar [I→M] | NIFTY Tuesday (since 1 Sep 2025), SENSEX Thursday, BANKNIFTY monthly last Tuesday; `expiry` field present from 29 Sep | DTE buckets 0 / 1 / 2+ drive every normaliser |
| ATM OI pace by DTE [M] | median \|ΔOI\| per 10 min at ATM: 2–3 L on DTE 2+, 10–70 L on DTE 0–1 (NIFTY) | any "× normal" is meaningless without a DTE-matched baseline |

---

## 1. Who reads what — the sources, in one table each

### 1a. Indian platforms and practice (27 distinct reads found; details and URLs in §6)

| Platform / source | Reads it offers |
|---|---|
| Zerodha Varsity (origin of the Indian wording) | four-class buildup table (price × OI), "abnormally high OI = leverage", PCR (>1.3 bearish / <0.5 bullish **and** contrarian in the same chapter), max-pain algorithm with a 5 % buffer, "EOD OI not intraday" |
| Sensibull | chain with OI / ChOI / IV / IV percentile, OI-change charts (1-min redraw since Mar 2023), PCR, max pain ("no evidence that this is reliable"), multi-straddle / strangle charts, FII-DII page |
| Opstra (DefineEdge) | OI profile, OI change, straddle charts, IV percentile / rank, skew, writers dashboard / buildup, multi-strike OI, rollover, FII/DII (third-party descriptions only) |
| Quantsapp | highest-OI call = resistance / put = support, "Money Spinner" (wall unwinding = breakout), OI shift, multi-strike OI, "short covering bounce until a reasonable OI drop" |
| Fyers (17 analytics tools) | OI absolute, OI change (interval), multi-strike OI, trending OI (OI vs price divergence), OI spurts / drops ("attention filter, not a signal"), time-vs-OI log, auto ATM straddle, ATM IV chart, IV skew, futures OI, symbol-vs-futures (basis, VWAP), **DEX / GEX with delta flip and gamma flip** (Oct 2026, no formula or sign published) |
| Dhan | options buildup (four classes on premium × OI, basis unstated), OI change, PCR, volume PCR, multi-strike OI at 3/5/15/30 min |
| Upstox | OI / change-in-OI chart indicators, multi-OI, F&O discovery heatmap (constituent buildup), "max pain is a reference, not a prediction" |
| NiftyTrader | live OI change ranked by ChOI ("fresh" S/R), PCR, max pain ("expiry magnet"), buildup table |
| NSE | option chain (OI, ChOI vs prior close, volume, IV, LTP, quotes), OI-spurts page, participant-wise OI (EOD ~19:00), FII derivative statistics (flows in ₹ cr) |
| Stockmojo | GEX India (per-strike dealer gamma, call/put wall, flip), multi-strike OI "writers defend → pin" |
| OI Pulse | OI chart, big OI movement, straddle / strangle charts with VWAP, FII stats, participant OI |
| AlgoTest | buildup classes "describe patterns, do not reveal motives", OI-spurt threshold "≥ 10 % vs prior day as a starting filter", participant-file field spec |
| Folklore pinned | writers lead (rests on SEBI loss studies), writers defend / pin on expiry, "gamma blast" 15:10–15:20, straddle premium = expected range, 3-min exchange OI cycle, FII long-short ratio bands (0.3–0.4 heavily short, 0.6–0.7 long), rollover % vs 3-month average, cost of carry ≈ risk-free |
| SEBI / regulator | 89 % (FY22) → 93 % (FY22–24) of individual F&O traders lose; prop ₹33k cr + FPI ₹28k cr gross profit FY24, 96–97 % via algos; May 2025 FutEq limits (₹1,500 cr net / ₹10,000 cr gross EOD per PAN per index), Sep 2025 intraday limits (₹5,000 / ₹10,000 cr, ≥ 4 snapshots); Jane Street interim order (expiry-day index manipulation executed in cash + futures against a short-option book) |
| Indian academic | Singh & Chaudhary 2024: OI / volume ratios predict single stocks, **not** the index; Jena-Tiwari-Mitra 2019: volume PCR ~2.5-day, OI PCR ~12-day horizons (frequency-domain, in-sample); Singh & Sen IIMB 2010: NSE stock pinning weak, **no max-pain effect**; Vipul 2005: expiry ±1 day effects on stocks |

### 1b. Global tools and dealer-positioning practice (55 distinct reads found)

| Tool / source | Reads |
|---|---|
| SqueezeMetrics | GEX = Γ × OI × 100 × S × (+call / −put) (dealers long all calls, short all puts), gamma flip, "positive GEX leans against moves, negative pushes with them" (quartile: 0.55 % vs 0.85 % next-day σ, secondary quote); sign-free "G" ratio; DIX (dark-pool short ratio, equity microstructure) |
| SpotGamma | Call Wall / Put Wall (largest net call / put gamma), Zero Gamma, Volatility Trigger (gamma distribution, proprietary), Absolute Gamma, Key Gamma Strike, Key Delta Strike, Hedge Wall (largest change in gamma), CP Gamma Tilt / Delta Tilt (contrarian at extremes), HIRO (Σ delta notional of every print, aggressor-signed), vanna model ("short vanna + vol drop forces market-maker buying"), charm ("charm pins in the final two hours"), 0DTE reads |
| MenthorQ | Call Resistance / Put Support (shift rule: call resistance moving up = bullish), HVL, 0DTE levels, 1D min/max (vendor hit rates 85–87 %), Net vs Total GEX, P/C GEX / DEX / OI, Gamma Expirations; documented Net-DEX sign contradiction |
| Volland / FlashAlpha / Tier1Alpha | vanna / charm exposure per strike with inferred dealer sign; VEX / CHEX APIs; vol-control flow estimates (methodology not public); FlashAlpha 8-year SPY backtest: GEX "modestly incremental over VIX, not significant after VIX + ATM IV" |
| Unusual Whales / Cheddar Flow / Tradytics / FlowAlgo / InsiderFinance | aggressor-side tagging (ASK / BID / MID), sweeps / splits / blocks / golden sweeps, net premium, vol/OI > 1 = new positions, "top position" (size > OI) |
| Market Chameleon / Barchart | relative volume (> 2× 90-day), OI change, max pain algorithm (sign-free), IV rank / percentile (1-year) |
| ORATS | iv30d and constant-maturity IVs, ivRank / ivPct, slope (per 10 call delta), deriv (curvature), contango (< 45 d, "our strongest signal"), forward vol (fwd30_20 …), orHv vs clsHv (VRP), impliedEarningsMove, mwVol, confidence, borrow30 (parity-implied financing) |
| Cboe | VIX formula (India VIX uses it), SKEW = 100 − 10·S (moving to 25Δ RR), VVIX, put/call ratios (total / equity / index), Open-Close data (customer / pro / BD / MM × buy / sell × open / close), DataShop trade fields (no customer flag → aggressor inferred from NBBO), 0DTE research (customer flow "extremely balanced", MM hedging ≤ 0.2 % of SPX liquidity) |
| Nasdaq ISE | ISEE = opening long customer calls ÷ opening long customer puts × 100 |
| Bloomberg / OptionMetrics / OCC | OMON chain + greeks, OVDV surface (term, smile by delta, percentile), SKEW monitor; IvyDB standardised surface by delta and days; OCC consolidated OI (never signed) |
| Books | Natenberg (pin risk, synthetics, conversions / reversals, boxes, skew), Sinclair (delta-hedged P&L ≈ ½ΓS²(σ²_real − σ²_impl), variance premium favours sellers, fractional Kelly, hedge by bands), Taleb (ATM gamma → ∞ at expiry, shadow gamma = Γ + vanna·∂σ/∂S), Bennett (skew too steep on average but steepens pre-crash, term structure contango carry, vol-of-vol explains skew), Hull (C − P = S − Ke^{−rT}; futures: (F − K)e^{−rT}), Brenner-Subrahmanyam 1988 (ATM straddle ≈ 0.8·S·σ·√T = E\|ΔS\| → 1σ ≈ straddle ÷ 0.8) |

### 1c. Literature — what option data has been shown to predict, and for which underlying (45 entries; §6)

The four lessons that matter for an **index** desk:

1. **Aggregate PCR / OI ratios do not predict the index.** Pan-Poteshman's own index test is null; Billingsley-Chance 1988 null; Kim-Park 2012 KOSPI OI-value ratio null (spot leads the ratio); Singh-Chaudhary 2024 null for NIFTY-type indices. Single-stock PCR predictability (Pan-Poteshman 40 bp/day; Blau-Nguyen-Whitby) runs on **informed** flow, which index options do not carry.
2. **Where index flow does predict, it is "who", not "how much".** Chang-Hsieh-Lai 2009 (TAIEX): foreign-institution open-buys predict next day, individuals do not. Ryu-Yang 2018 (KOSPI 200): same. Seo-Byun-Kim 2020: OTM **call** OI growth predicts future index returns. Chordia-Kurov-Muravyev-Subrahmanyam 2021: public **put buying predicts positive** next-week SPX returns — the sign is the opposite of the single-stock intuition because index puts are paid-for insurance.
3. **The index-relevant mechanism is hedging, not information.** Ni-Pearson-Poteshman 2005 (pinning, 16.5 bp per expiry), Golez-Jackwerth 2012 (S&P futures pinning and anti-cross-pinning), Avellaneda-Lipkin 2003 (drift ∝ −E·∂Δ/∂t toward the strike when hedgers are long gamma; repulsion when short), Ni-Pearson-Poteshman-White 2021 (MM net gamma → next-day \|r\|), Barbon-Buraschi (gamma imbalance × illiquidity → intraday momentum / reversal), Baltussen-Da-Lammers-Martens 2021 (last-30-min momentum on the rest-of-day return, stronger with short-gamma hedging demand, 60+ futures 1974–2020). Every one of these needs the **sign** of the hedgers' book, which US open/close data gives and NSE does not.
4. **The IV surface is exact from a snapshot and its index reads are risk-premium reads**, not forecasts of direction: BKM model-free skew / kurtosis, Carr-Wu synthetic variance swap, Bollerslev-Tauchen-Zhou VRP (quarterly R² ≈ 7 %), Johnson 2017 term-structure slope, Doran-Peterson-Tarrant (OEX skew → crash odds, weak economics). Cremers-Weinbaum (parity deviations, 50 bp/week) and Xing-Zhang-Zhao (smirk, 10.9 %/yr) are **single-stock** results; Muravyev-Pearson-Broussard show option-implied prices do not lead the underlying once quotes are complete.

0DTE evidence is contested both ways (Brogaard-Han-Won: +9 % vol per sd of 0DTE trading, retail-driven; Dim-Eraker-Vilkov and Adams et al.: 0DTE gamma does not propagate volatility); Beckmeyer-Branger-Gayda (retail loses ~$358k/day in SPX 0DTE) is SEBI's 93 % in miniature.

---

## 2. The taxonomy — every distinct read, decoded

Format per read: **ID · name (Hinglish)** — *mechanism*: who must be doing what for it to appear, and why that would move
price · *formula* · *variants tested* · *data* (have? live via Upstox v3 `full`?) · *audit key* in `AUDIT_OI.md`.
Where a read cannot be measured on the recordings, the entry says exactly what data would measure it.

### Family P — Positioning (OI levels)

**P1 · PCR, open interest (put-call anupaat)** — *mechanism (direct)*: puts are mostly written, so a high put OI means
writers have sold downside = they expect support = bullish; *(contrarian)*: a high put OI means the crowd has bought
protection = fear = reversal. Both are told by the same platforms. · PCR = ΣOI^PE / ΣOI^CE · variants: window (ATM ± 8),
ATM ± 2, ATM ± 4; thresholds 0.7/1.2, 0.8/1.0, 0.5/1.3; direct vs contrarian · have (coverage-gated), live yes ·
`PCR-pcr`, `PCR-pcr2`, `PCR-pcr4`.

**P2 · PCR, volume (volume anupaat)** — today's flow rather than standing positions; divergence from OI-PCR = today's
traders leaning against the book [I]. · ΣVol^PE / ΣVol^CE (cumulative) and the 10-min increment ratio · same thresholds ·
have, live yes · `PCR-vpcr`, `PCR-vpcr10`.

**P3 · PCR change (PCR badh / ghat raha)** — rising PCR = fresh put writing (direct bullish) or fresh put buying
(contrarian). · ΔPCR over 10 / 30 min, thresholds 0.03 / 0.06 · `PCR-change`.

**P4 · Walls: max-OI strikes as support / resistance (deewar)** — writers at the wall sell into approach and hedge, so
price stalls; the reading is only meaningful **near** the wall. · CallWall = argmax_{k≥S} OI^CE, PutWall = argmax_{k≤S}
OI^PE; position x = (S − PutWall)/(CallWall − PutWall) · variants: edge 0.15 / 0.30; bounce vs break · have inside the
recorded window only (the biggest wall is often outside ± 8), live yes with a wider subscription · `WALL-RANGE`, plus the
touch test `LEVELS: CE wall / PE wall`.

**P5 · Wall migration / "OI shift" (deewar khisak rahi)** — writers rolling their short strike toward price = they
expect the level to hold closer; MenthorQ: call resistance moving up = bullish, put support moving down = bearish. ·
argmax strike now vs 15 / 30 min ago · direct vs contrarian · `WALL-SHIFT`.

**P6 · Wall unwinding near price = breakout (deewar toot rahi)** — Quantsapp "Money Spinner": wall writers buying
back = loss of supply above + demand for the option. · ΔOI_10 at the wall strike when price is within 1–2 steps ·
direct vs contrarian · `WALL-UNWIND`.

**P7 · OI-weighted strikes and OI-implied range (OI ka centre)** — Bhuyan-Chaudhury 2005: the OI distribution reveals
where option traders expect expiry; trade toward the OI centre. · CWS = ΣK·OI^CE/ΣOI^CE, PWS likewise; signals S < PWS →
up, S > CWS → down; midpoint pull > 0.2 % · evidence: 8-month single-stock sample, NSE replications in-sample only ·
`OI-WEIGHTED`, `LEVELS: CWS / PWS`.

**P8 · Max pain (max pain ki taraf)** — the writers (the heavy, hedged side) push or hedge toward the strike that
minimises their payout. Every Indian platform now labels it "reference, not prediction"; IIMB found no effect on NSE
stocks. · K* = argmin_K Σ[OI^CE·max(K−K_i,0) + OI^PE·max(K_i−K,0)] (window-biased here) · variants: any time vs
expiry afternoon; distance 0.2 % / 0.5 %; toward vs away · `MAXPAIN`, `LEVELS: max pain`, `NEAR-MAXPAIN-EXP`.

**P9 · Fresh OI at a new strike (naya strike)** — the strike that was nearly empty at 09:15 and now carries the day's
largest build is where **today's** writers chose to stand: a newer, weaker, more current level than the standing wall. ·
strike with max `oi_chg` among strikes whose 09:15 OI < ½ of now; read when within 1–2 steps of price · `FRESH`,
`LEVELS: fresh CE / fresh PE`.

**P10 · OI concentration / HHI (OI ek jagah)** — concentrated OI = concentrated hedging = pin candidate (sign-free). ·
HHI = Σ(OI_k/ΣOI)² per side; gamma-weighted version in D3 · state read: high vs low concentration → \|move\| ·
`OI-HHI`, `GAMMA-HHI`.

**P11 · Trapped inventory (fansa hua maal)** — OI written while OTM that is now ITM is under water; if those writers
cover, the move extends (continuation); if they defend, the move stalls (reversal). The 22 Oct replays explained two
pops with it. · per leg Σ positive minute ΔOI while OTM, kept where the strike is now ITM ≥ ¼ step, capped at current
OI; read as the CE / PE ratio ≥ 2 or 4 · `TRAPPED`.

**P12 · Abnormally high total OI = leverage (bheed)** — Varsity: crowded, fragile, violent unwinds. · total window OI vs
the day's own distribution · state read (folded into `OI-HHI` / `GEX-ABS` relative states; a cross-day OI percentile
needs a fixed strike set, which the moving window denies).

**P13 · Expiry-isolated (0DTE) OI** — same reads on the expiring series only. · one expiry recorded, so every read here
is already expiry-isolated; **the monthly's walls are unmeasured** (needs the next expiry subscribed: ~34 keys per
index on Upstox).

**P14 · Multi-strike OI time series** — the descriptive chart behind P5 / P9 / F3; no separate test.

### Family F — Flow (OI change)

**F1 · Four-class buildup on futures (future mein naya maal ya bhaagna)** — OI up = fresh positions, OI down =
closing; the price direction names the initiator (long / short buildup, short covering, long unwinding). ·
(sign ΔP_10, sign ΔOI_10) on the futures; thresholds 0.1 % / 0.2 % of OI · variants: buildup = continuation vs
contrarian; covering / unwinding = fade · have (1-min / book / 5-min sources), live yes · `FUT-QUAD`, and at extremes
`EXT-FUT` · roll-week negative ΔOI is labelled and not read.

**F2 · Four-class buildup on options (premium × OI)** — the same table with "price" = premium. The unresolved
ambiguity: a CE strike with premium ↑ and OI ↑ is "long buildup" (buyers) in the table and "call writing" in the
wall read. · counts of LB / SB / SC / LU over ATM ± 1, 10 min; folklore mapping CE-SB = bearish, PE-SB = bullish,
LB = buyers aggressive · `BUILDUP`.

**F3 · Writer lead: which side adds OI faster (kaun likh raha)** — direct: puts adding faster = put writers confident =
bullish; contrarian: the side adding fastest is the side about to be trapped. · (ΔOI^PE − ΔOI^CE)/(\|ΔOI^PE\| + \|ΔOI^CE\|)
over 5 / 10 / 15 / 30 min, thresholds 0.2 / 0.4 / 0.6 · `WRITER-LEAD`; plus **F8 divergence**: the 30-min lead while
price is flat (< 0.15 %) — Fyers "Trending OI" · `WRITER-LEAD: DIVERGENCE`.

**F4 · Writers vs buyers from the delta-stripped premium residual (likh rahe ya kharid rahe)** — OI up with the premium
below its delta-implied path = sellers initiated; above = buyers paid up. The only snapshot route to a side. ·
r = Δprem − Δ₀·ΔS over 10 min at ATM ± 1; CE writers = bearish, PE writers = bullish · thresholds 0 / 2 pts ·
`RESIDUAL`. Failure: IV moves contaminate r (calls' IV rises in rallies).

**F5 · OI spurts / unusual activity (ek strike pe bheed)** — one strike taking most of a side's new OI is a deliberate
stand; Fyers calls it an attention filter, AlgoTest "≥ 10 % vs prior day as a start". · share = max_k ΔOI⁺_k / Σ ΔOI⁺
over 10 min ≥ 0.4 / 0.6, strike within 1–2 steps of price; call spurt above = cap, put spurt below = floor · `SPURT`.

**F6 · OI velocity, acceleration (OI tez ho raha)** — v = ΔOI_10, a = v_t − v_{t−10} at ATM both sides; acceleration
with the move = conviction (continuation) or exhaustion (reversal). Quantised at the exchange's minute cycle; jerk is
noise by construction. · `OI-ACCEL` (dir), `OI-ACCEL-STATE` (\|move\|).

**F7 · Volume / OI churn (ghoom-phir)** — Vol/OI ≫ 1 is intraday scalping, not commitment; a churned wall is a weak
wall. · cumulative volume / OI per side, relative to the day · state read · `CHURN`.

**F9 · Aggressor-signed option flow** — Hu 2014 (OOI = Σ D·Q·Δ, next-day returns, single stocks), SpotGamma HIRO,
Unusual Whales net premium, Easley-O'Hara-Srinivas positive/negative-news volume. **Not measurable on snapshots**
(no trade prints); the live route is quote-rule / EMO signing of each option tick against the last 5-level depth in
Upstox `full` mode (~100 keys), or BVC on per-strike volume increments (V·Φ(ΔP/σ)). Chordia et al. warn the index
sign is reversed (paid put buying = bullish).

**F10 · Sweeps / splits / blocks** — multi-venue fills; NSE is a single venue per contract: **not applicable**. The
analogue (bursts of same-side fills) belongs to the order-flow instance.

**F11 · Big prints at the band** — the flow instance owns it (`flow/`).

### Family D — Dealer / hedging (US convention, and the Indian-writer reinterpretation)

**D1 · GEX, signed (gamma + ya −)** — if the hedgers are long calls / short puts (US customer convention), positive
aggregate gamma makes them sell rallies and buy dips (pinning), negative makes them chase (trend). India: the big short
holders are prop writers who may not hedge and retail buyers who never do; the sign is an assumption. · GEX =
Σ γ·OI·lot·S²·0.01 × (+CE / −PE), lakh ₹ per 1 % · state read: sign → \|move\|, continuation · `GEX-SIGN`; day-level
`DAY-TYPE: GEX sign 10:15`; Baltussen test in `SPECIAL`.

**D2 · Gamma flip / zero gamma (gamma palat level)** — the spot level where signed gamma crosses zero; above = calm,
below = trend (dealer convention). Indian-writer convention: writers are short both sides, so "above the flip" means
the call-gamma mass dominates and the short-gamma hedgers (if any) sell rallies — the sign flips. · flip found by
re-pricing BS gamma on a ± 3 % spot grid and locating the sign change nearest spot · variants: dealer vs writer
convention, distance 0.2 % / 0.5 % · `GFLIP`, `LEVELS: gamma flip`.

**D3 · Absolute gamma, key gamma strike, gamma centre (gamma ka chumbak)** — sign-free: where hedging pressure lands
*if anyone hedges*; SpotGamma's Absolute / Key Gamma Strike "acts as a magnet". · G_k = Σ_sides γ_k·OI_k; key strike =
argmax; HHI; centre of mass · `KEY-GAMMA` (magnet vs repel), `NEAR-KEY-GAMMA` (pin state), `GEX-ABS`, `GAMMA-HHI`,
`LEVELS: key gamma`.

**D4 · Call / put wall by gamma** — SpotGamma's walls are the largest **net gamma** strikes rather than OI; within ± 8
strikes the gamma-weighted argmax coincides with the OI argmax except far OTM, so P4 covers it [M, same strike on the
smoke day].

**D5 · Gamma / delta tilt (call-put jhukav)** — call gamma mass vs put gamma mass; SpotGamma reads a high tilt as
"bullish sentiment that can mark a top" (contrarian). · proxy 1/PCR₂ near the money, thresholds 1.5 / 3 · `TILT`.

**D6 · DEX / delta-adjusted OI / FutEq (writer ka delta)** — the net delta the writer community carries (short puts +,
short calls −) is what they would hedge; SEBI's FutEq position limits are the same arithmetic. · writer book delta =
Σ\|Δ_p\|·OI_p − Σ Δ_c·OI_c, normalised · variants: "writers long = bullish" vs "writers long → they sell futures" ·
`DEX`.

**D7 · Vanna (IV girne pe kharid)** — ∂Δ/∂σ: when IV falls, the deltas of a short-put book shrink and the hedger who
sold futures against it must buy them back ("vol-reset rally"). · book vanna by convention (dealer: calls − puts;
writer: −(calls + puts)); hedge flow = −sign(book vanna × ΔIV_10) · vanna from BS (not in the feed), thresholds on
\|ΔIV_10\| 0.05 / 0.15 vol pts · `VANNA`.

**D8 · Charm (time decay ka hedge)** — ∂Δ/∂t: as deltas bleed toward 0 / 1 the hedger rebalances every minute, most
aggressively in the last hours of expiry ("charm pins"). · book charm by convention; hedge flow = −sign(book charm);
variants: any time vs after 13:00 on DTE ≤ 1 · `CHARM`.

**D9 · HIRO / real-time gamma** — gamma rebuilt from the day's prints rather than last night's OI (rtgamma: opening GEX's
power "largely vanishes by the afternoon"). **Not measurable** without prints; live route as F9.

**D10 · Last-30-minute hedging momentum (Baltussen)** — the rest-of-day return predicts the last 30 min, more so when
short-gamma hedging demand is large. · sign(S_14:45 − open) × (S_15:25 − S_14:45), split by GEX sign at 14:45 · the
unrecorded 15:30–15:40 limits the window · `SPECIAL: Baltussen`.

**D11 · Vol-control / CTA flows** — needs realised-vol-targeting AUM estimates; no Indian public analogue: **out**.

**D12 · Opex "unclench"** — gamma expiring at the weekly expiry → range expansion the day after. Tested indirectly as
`DAY-TYPE: DTE bucket` (afternoon \|move\| and VWAP crosses by DTE).

### Family V — Volatility surface

**V1 · IV change against the price move (IV aur price saath ya ulta)** — IV rising with price rising = buyers paying
up for calls (chase → fade); IV falling while price rises = sellers confident (continue). Sticky-strike mechanics make
ATM IV fall mechanically in a rally, so the threshold matters. · ΔIV_ATM over 10 / 30 min vs ΔS; thresholds 0.1 / 0.3
vol pts · `IV-PRICE`.

**V2 · IV regime vs open (IV khul rahi / dab rahi)** — expanding IV = trend day in progress; compressing = sellers'
day. · IV / IV_open > 1.08 or < 0.93 · state read · `IV-REGIME`; day-level `DAY-TYPE: IV 10:15 vs open`.

**V3 · IV rank / percentile (IV kitni oonchi)** — high percentile → sell premium. Needs a long history; here the open
IV is ranked against the earlier recorded days (≥ 5) and read as a day regime (afternoon \|move\|) · `SPECIAL:
IV-open percentile`. A 252-day percentile needs the EOD chain history NSE publishes (bhavcopy) — downloadable.

**V4 · Skew: smirk / 25Δ risk reversal (put mehenge ho rahe)** — direct: puts richening = hedgers paying for downside =
bearish; Chordia: paid index put buying predicts **positive** returns; Bollen-Whaley: index IV moves on net put
pressure. · skew₂ = IV(ATM − 2 steps PE) − IV(ATM + 2 steps CE); skew₂₅ = IV(25Δ put) − IV(25Δ call) interpolated on
delta; 30-min change, thresholds 0.3 / 0.8 vol pts · coverage-gated · `SKEW`.

**V5 · IV vs OI per side: supply vs demand (supply ya demand)** — OI up with IV down = writing (supply); OI up with IV
up = buying (demand). Gârleanu-Pedersen-Poteshman's demand pressure, read per side. · ΔOI_10 and mean ΔIV_10 at ATM ± 1
per side · `IV-OI`.

**V6 · Expected move from the straddle and range used (range khatam)** — Brenner-Subrahmanyam: straddle ≈ E\|ΔS\|;
1σ ≈ straddle ÷ 0.8; when the day's range has used the expected move, the options' own yardstick says "done" → fade.
· EM = straddle / 0.8 (also 1.0, 1.25); used ≥ 80 % / 100 % after 10:30 → fade the day's direction · `EM-USED`,
`EM-USED-STATE`, `DAY-TYPE: EM used by 10:15`.

**V7 · Straddle decay / expansion — the seller's clock (straddle gal raha ya badh raha)** — straddle falling while
the index ranges = theta winning = sellers in control; rising = volatility expanding = buyers' day (OI Pulse plots it
against its VWAP). · straddle / straddle_open < 0.9 (0.8) → fade; > 1.1 → continue · `STRADDLE-DECAY`,
`STRADDLE-REGIME`; the decay **curve by DTE and time of day** is tabulated in `SPECIAL` (the "70–80 % lost 12:00–15:30
on expiry" folklore, measured).

**V8 · Put-call parity / synthetic future vs futures (option ka bhav vs future)** — Cremers-Weinbaum: calls rich vs
puts = informed bullish flow (single stocks); Muravyev-Pearson-Broussard: a parity gap is option mispricing that
reverts. · synth = K + C − P at ATM; gap = synth − F, thresholds 5 / 15 pts · `PARITY`.

**V9 · Term structure (contango / backwardation, forward vol, Johnson's SLOPE)** — **not measurable**: one expiry
recorded. Needs the next weekly / monthly chain (Upstox: subscribe both; ~34 extra keys).

**V10 · Variance risk premium (IV vs asli halchal)** — IV ≫ realised = sellers' regime (lower \|move\|). · ATM IV vs
30-min realised vol (1-min spot returns × √(375·252)) · state read `VRP`. The academic VRP (India VIX² − RV, 1–3 month
horizons) is a longer-horizon object than this desk.

**V11 · IV crush / event vol** — ORATS-style implied event move; no scheduled-event day is isolated in the sample →
**description only**; measurable on RBI / budget days once recorded.

**V12 · Sticky strike vs sticky delta (Derman)** — decides whether a rally mechanically lowers ATM IV (feeds V1, D7).
· per-day slope of ΔIV_ATM on ΔS% from 10-min changes · measured in `SPECIAL: sticky-strike slope` (smoke day: −2.0 vol
pts per +1 % spot [M]).

**V13 · Vol of vol / VVIX** — India VIX derivatives are illiquid: **not measurable**; a realised vol-of-vol from the
recorded ATM IV series is possible but is a multi-week object.

### Family X — Pinning and expiry

**X1 · Pin to the key strike on expiry afternoon (expiry pe chipakna)** — Avellaneda-Lipkin: long-gamma hedgers drift
price toward the strike; short-gamma hedgers repel it. · within one step of max pain / key gamma strike after 13:00 on
DTE 0 → \|move\| · `NEAR-MAXPAIN-EXP`, `NEAR-KEY-GAMMA`, `MAXPAIN: expiry pm`.

**X2 · Expiry-day defence becomes fuel (expiry pe defence = fuel)** — on DTE 0 the writers' gamma is enormous, a
defended level that breaks forces violent covering (SENSEX 22 Oct 12:50 → 12:55: +6.1 L defended, then −26.6 L in five
minutes). · the detector's DEFENDED state split by DTE bucket · `EXT-DTE`.

**X3 · "Gamma blast" — the last 20–30 minutes of expiry (aakhri 30 minute)** — retail term for the sharp move
15:10–15:30 on expiry; mechanism = ATM gamma + forced covering. · realised range 15:00–15:29 on DTE 0 vs other days ·
`SPECIAL: realised range 15:00-15:29 by DTE` (the last ten minutes are unrecorded).

**X4 · Straddle decay curve on expiry (expiry ki ghadi)** — see V7 / `SPECIAL`.

**X5 · Anti-cross-pinning (Golez-Jackwerth)** — price pushed away from the ATM strike before another product's
expiry; here: NIFTY on SENSEX expiry days (Thursday) and vice versa · n too small for a verdict; descriptive only.

**X6 · Charm bid into the close (D8, DTE ≤ 1 afternoon)** — `CHARM: pm dte<=1`.

### Family T — Participant data (EOD)

**T1 · FII index-futures net stance and its daily change (FII kal kya karenge)** — FIIs are the informed foreign
institutions of the TAIEX / KOSPI papers; folklore bands on the long / short ratio. · (Future Index Long − Short) level
and Δ; sign → next day's open-to-close spot · 45 files → ~44 outcomes · `PARTICIPANT`.

**T2 · Client vs Pro option stance (retail vs prop)** — Client long calls / long puts vs Pro / FII short = "retail
buys, prop writes"; contrarian on the Client, direct on Pro / FII. · (CL − CS) − (PL − PS) per category, level and Δ ·
`PARTICIPANT`.

**T3 · FII derivative statistics (daily ₹ cr flows)** — traded value, not positions; not on disk → **not measured**;
downloadable from NSE (daily "FII derivative stats").

**T4 · Rollover % and cost of carry** — (mid + far OI) / total OI on expiry day vs its 3-month average; roll cost ≈
risk-free. **Not measurable**: one futures contract recorded.

### Family B — Futures basis and carry

**B1 · Basis level and change (future ka premium)** — basis widening = longs paying up / hedgers lifting shorts;
narrowing = hedgers selling futures against a rally. Also a correctness requirement: strikes are spot, the tape is
futures (20–48 pts apart on 22 Oct). · F − S; Δbasis over 10 / 30 min, thresholds 3 / 8 pts (NIFTY-scaled) · `BASIS`.

**B2 · Roll-week drift (roll ka hafta)** — futures OI falls by construction in the monthly roll week, so F1's words
are wrong there. · flag when the futures expiry is ≤ 3 trading days away · `ROLL-WEEK` state, and the F1 gate.

### Family C — Cross-index

**C1 · Agreement of a directional read across NIFTY / BANKNIFTY / SENSEX (teen index ek saath)** — agreement =
conviction, disagreement = hedging between indices. · writer lead, futures quadrant, IV-vs-price, residual and
buildup reads evaluated on all three at the same minute; outcome on NIFTY · `audit_CROSS.md`.

**C2 · Extreme-state agreement** — the three detectors at the same minute (22 Oct 11:12–11:15: FRAGILE / CHASING→FRAGILE
/ CHASING, all three fell) · descriptive in `DETECTOR.md`; n too small for a table.

**C3 · SENSEX expiry day vs NIFTY** — X5.

### Family R — Regime / day type from the first hour

**R1 · Both sides writing at the open (dono likh rahe)** — straddle writers in control → range day? (22 Oct range
and 21 Oct trend opened identically, so this is the hypothesis to kill.) · min(ΔCE, ΔPE)/max ≥ 0.6 over 09:15–10:15 ·
outcome: afternoon continuation of the morning, VWAP crosses after 12:00 · `DAY-TYPE`.

**R2 · Expected move used by 10:15** — > 60 % used → fade; < 30 % → expansion pending · `DAY-TYPE`.

**R3 · First-hour writer lead / PCR at 10:15 → afternoon direction** · `DAY-TYPE`.

**R4 · GEX sign at 10:15 → trend vs chop** (VWAP crosses) · `DAY-TYPE`.

**R5 · Futures quadrant persistence 09:15–10:15** · `DAY-TYPE`.

**R6 · IV at 10:15 vs open; IV-open percentile** · `DAY-TYPE`, `SPECIAL`.

### Family L — Levels (touch tests, 30 min, + = rejected)

**L1** · CE wall, PE wall, max pain, gamma flip, key gamma strike, CWS, PWS, fresh CE / PE strike, futures VWAP
(spot-adjusted by the live basis), PDH / PDL / PDC (prior recorded day; PDC = 15:29 print, not the 15:40 close), day
open — each compared with the base "touch of any strike line". · tolerance 0.08 % of spot, approach from one side,
15-min gap · `LEVELS`. HVN / LVN belong to the flow instance.

### Family E — At the extremes (the 22 Oct detector, re-run from the cache)

**E1** · the OI state words (DEFENDED / RANGE / ROLLING / FRAGILE / COVERING / CHASING / PRESSING / CAPITULATE / FUEL /
QUIET) with the live-safe normaliser (today's causal median ATM pace, else a DTE- and time-matched prior from the
**training** days only) · `EXT-STATES`.
**E2** · the futures leg at the extreme (quadrant × who is hitting) · `EXT-FUT`.
**E3** · OI state × futures leg · `EXT-COMBO`.
**E4** · strong defence (x ≥ 3, share ≥ 50 %) / strong unwind (x ≤ −2) · `EXT-STRONG`.
**E5** · DEFENDED by DTE · `EXT-DTE`.
**E6** · the original "OI speed into the pivot" — measured at ex-post pivots it is look-ahead by construction (40/40
"slow" pivots held on 22 Oct); killed in `DETECTOR.md` §5–6, not re-run.

---

## 3. What is not measurable here, and what would measure it

| Read | Why not here | Data that would |
|---|---|---|
| F9 aggressor-signed option flow (Hu OOI, HIRO, net premium, EOS) | snapshots, no prints | Upstox v3 `full` option ticks + 5-level depth → quote-rule / EMO signing per strike (~100 keys), or BVC on volume increments |
| D9 real-time gamma | same | same |
| Open/close-signed OI (Pan-Poteshman PCR, GPP demand, Chordia put buying, ISEE) | NSE publishes no open/close or customer flags | does not exist in India; participant-wise OI (daily, aggregate) is the only sign proxy |
| V9 term structure, calendar skew, forward vol; P13 monthly walls; T4 rollover % | one expiry / one futures contract recorded | subscribe the next weekly and the monthly (≈ 34 keys per index) |
| V3 IV percentile (252-day) | 38 days of history | NSE EOD bhavcopy / Upstox historical option candles |
| T3 FII derivative statistics | not on disk | NSE daily FII stats CSV |
| V11 event vol / IV crush | no isolated event day | record RBI / budget days |
| V13 VVIX | no liquid India VIX options | — |
| F10 sweeps | single venue | — |
| D11 vol-control flows | no Indian AUM data | — |
| the last 10 minutes of every session | recorders stop 15:30 | extend to 15:40 |
| far walls (> 8 strikes), symmetric coverage on trend days | window fixed by the opening subscription | re-subscribe around the live spot every N minutes, or subscribe ± 15 |

---

## 4. Test design (the same for every read; details in `AUDIT_OI.md`)

- **Causal**: every feature at minute m uses data ≤ m; the extreme flag is the causal zigzag leg extreme (or 30-min
  running extreme), never the confirmed pivot.
- **Outcomes**: forward 15 / 30 / 60 min in spot points; directional reads signed by the call; extreme reads signed so
  + = held; state reads: median \|move\| and continuation; levels: + = rejected; day type: afternoon continuation and
  VWAP crosses after 12:00; participant: next day open-to-close.
- **Base rates**: directional reads against the **same direction mix at random minutes of the same days** (a read that
  says "down" on down days is not credited for the drift); extremes against all fresh-extreme minutes; levels against
  touches of plain strike lines; states against all minutes.
- **Multiple testing**: variants are counted per read (≈ 190 directional variants across 33 directional reads); the
  best variant is chosen on the **training days (20 Aug – 30 Sep)** and judged on the **holdout (1 – 22 Oct)**; the
  verdict uses the holdout only.
- **Pass bar, stated before the run**: on the holdout, n ≥ 30 episodes, hit rate ≥ base + 10 points **and** median
  ≥ base + 0.045 % of spot (≈ 10 NIFTY points) at 30 min, with the same sign of lift on the training days. Anything
  short is a description or noise. A read that passes is a **hypothesis** that then has to pass the same bar forward.

---

## 5. Live data plan (Upstox v3, [I] from the docs)

One websocket in `full` mode: NIFTY / BANKNIFTY / SENSEX, ± 10 strikes around the **live** spot re-subscribed as price
moves (the fixed window is the biggest measurement defect found), current **and next** expiry (term structure, monthly
walls), the three futures, the three indices: ≈ 260 keys, far inside the 2,000-key limit. `full` carries LTP, LTT,
5-level depth, OI, IV, greeks per tick → the OI burst (~63 s) drives the OI states, ticks drive the futures leg, and
each option tick against the last depth gives the quote-rule aggressor sign that turns F4's guess into F9's
measurement. Extend recording to 15:40. Fetch the participant file nightly (19:00).

---

## 6. Sources

**India.** Varsity buildup / OI https://zerodha.com/varsity/?p=1667 ; Varsity max pain & PCR
https://zerodha.com/varsity/chapter/max-pain-pcr-ratio/ ; Dhan buildup
https://dhan.co/support/platforms/options-trader/what-do-long-buildup-short-buildup-long-unwinding-and-short-covering-mean/ ;
Dhan OI analysis https://dhan.co/support/platforms/options-trader/what-is-oi-analysis/ ; Fyers analytics
https://support.fyers.in/portal/en/kb/platforms-tools/options/analytics ; Fyers OI change
https://support.fyers.in/portal/en/kb/articles/what-is-oi-change-in-options-analytics ; Fyers multi-strike
https://support.fyers.in/portal/en/kb/articles/what-is-multi-strike-oi-in-options-analytics ; Fyers trending OI
https://support.fyers.in/portal/en/kb/articles/what-is-trending-oi-in-options-analytics ; Fyers OI spurts
https://support.fyers.in/portal/en/kb/articles/what-is-oi-spurts-in-options-analytics ; Fyers DEX/GEX
https://fyers.in/community/t/introducing-delta-exposure-and-gamma-exposure-on-fyers/24735 ; Fyers IV skew
https://fyers.in/whats-new/introducing-iv-skew-in-option-analytics ; Quantsapp classroom
https://web.quantsapp.com/quantsapp-classroom/technical-analysis/short-term-trends-using-oi-chart ; Quantsapp OI
https://web.quantsapp.com/open-interest/ACC ; Sensibull chain tutorial https://blog.sensibull.com/2018/07/09/option-chain-tutorial/ ;
Sensibull live charts https://blog.sensibull.com/2023/01/13/live-options-charts-multi-straddle-strangle-charts/ ;
Sensibull updates https://blog.sensibull.com/2023/03/10/new-feature-updates/ ; Upstox F&O discovery https://upstox.com/fno-discovery/ ;
Upstox OI indicators https://community.upstox.com/t/analyze-trends-with-4-new-indicators-open-interest-oi-change-in-oi/9408 ;
Upstox max pain https://community.upstox.com/t/what-is-max-pain-and-how-should-traders-actually-use-it/13051 ;
NiftyTrader https://www.niftytrader.in/bank-nifty-live-oi-change/ , https://niftytrader.in/nse-option-chain/nifty ,
https://www.niftytrader.in/bse-options-max-pain-chart-live/sensex ; Stockmojo GEX https://stockmojo.in/gamma-exposure/nifty ,
https://stockmojo.in/multistrike-oi.md ; AlgoTest https://algotest.in/blog/oi-spurts.md , https://algotest.in/blog/option-chain-analysis.md ,
https://algotest.in/blog/max-pain-in-options-trading-what-it-means-and-how-it-works.md ,
https://algotest.in/blog/participant-wise-open-interest.md ; OI Pulse https://mwm.ai/apps/oipulse/1615554700 ; Opstra review
https://www.strike.money/reviews/definedge-opstra ; HDFC ProTerminal https://hdfcsec.com/proterminal-page-get-an-overview-of-the-fo-market ;
rollover / CoC https://www.5paisa.com/stock-market-guide/derivatives-trading-basics/futures-rollover-basis-cost-of-carry-open-interest ,
https://www.plindia.com/blog/understanding-derivatives-rollover-data ; expiry-day folklore
https://groww.in/blog/gamma-risk-explained-through-0-dte-options , https://www.sahi.com/blogs/nifty-expiry-day-strategies-scalping-guide ;
OI cadence https://fyers.in/community/t/option-chain-update-frequqency/21050 , https://tradingqna.com/t/nse-option-chain-data-update-frequency/51284 ,
https://kite.trade/forum/discussion/11070/live-nifty-options-data ; F&O to 15:40 https://anandrathi.com/blog/nse-extends-trading-hours ,
https://www.businesstoday.in/markets/story/new-stock-market-timings-from-august-3-fo-trading-extended-till-340-pm-546856-2026-08-03 ;
participant file https://www.nseindia.com/all-reports-derivatives (archive `nsearchives.nseindia.com/content/nsccl/fao_participant_oi_DDMMYYYY.csv`, verified 23 Oct 2026).
**SEBI.** Sep 2024 study https://www.sebi.gov.in/media-and-notifications/press-releases/sep-2024/updated-sebi-study-reveals-93-of-individual-traders-incurred-losses-in-equity-fando-between-fy22-and-fy24-aggregate-losses-exceed-1-8-lakh-crores-over-three-years_86906.html ;
Jan 2023 study https://tradingqna.com/t/highlights-from-sebis-report-analysing-p-l-of-individual-traders-in-equity-f-o-segment/142592 ;
FY25 update https://moneylife.in/article/91-percentage-of-retail-traders-lost-money-in-derivatives-losses-in-fo-surged-41-percentage-to-rs105-lakh-crore-in-fy25-sebi-study/77613.html ;
2025 framework https://resources.probe42.in/regulatory-updates/sebi-updates/equity-derivatives-framework-2025/ ,
https://www.business-standard.com/amp/markets/news/sebi-stricter-intraday-position-limits-options-market-regulation-125090200971_1.html ;
Jane Street https://blogs.law.ox.ac.uk/oblb/blog-post/2025/07/jane-street-and-expiry-day-trap-unpacking-sebis-crackdown-algorithmic .
**Indian academic.** Singh & Chaudhary 2024 https://ideas.repec.org/h/spr/prbchp/978-981-97-6242-2_6.html ; Jena-Tiwari-Mitra 2019
https://www.mdpi.com/2227-7099/7/1/24/ ; Singh & Sen IIMB 2010 https://repository.iimb.ac.in/handle/2074/21032 ; Vipul 2005
https://doi.org/10.1002/fut.20178 ; NSE Paper 81 https://nsearchives.nseindia.com/content/research/Paper81.pdf .
**Global tools.** SqueezeMetrics https://squeezemetrics.com/monitor/docs , white paper mirror
https://slopeofhope.com/wp-content/uploads/2020/11/GEX-white_paper.pdf , computation https://perfiliev.com/blog/how-to-calculate-gamma-exposure-and-zero-gamma-level/ ;
SpotGamma levels https://spotgamma.com/options-key-levels-explained/ , support https://support.spotgamma.com/hc/en-us/sections/1500001160601-SpotGamma-Key-Levels ,
Absolute Gamma https://support.spotgamma.com/hc/en-us/articles/15297255426195-Absolute-Gamma , tilt
https://support.spotgamma.com/hc/en-us/articles/1500006842661-CP-Gamma-Tilt , HIRO https://spotgamma.com/hiro-indicator/ , vanna/charm
https://spotgamma.com/vanna-and-charm-explained/ , Brenner-Subrahmanyam note https://support.spotgamma.com/hc/en-us/articles/15246449280787-Brenner-and-Subrahmanyam-Approximation ;
MenthorQ https://menthorq.com/guide/free-daily-report-explained/ ; FlashAlpha backtest
https://flashalpha.com/articles/gex-dex-vex-chex-8-year-backtest-spy-vix-control , exposures https://flashalpha.com/greeks-exposure ;
Unusual Whales API https://api.unusualwhales.com/docs/kafka/types/FlowAlert ; InsiderFinance https://insiderfinance.io/resources/explaining-the-order-flow ;
Market Chameleon https://marketchameleon.com/Learn/unusual-options-activity ; Barchart max pain https://www.barchart.com/stocks/quotes/$SPX/max-pain-chart ;
ORATS definitions https://orats.com/docs/definitions , contango https://blog.orats.com/our-strongest-signal-indicator-contango-and-its-relationship-to-constant-implied-volatility ;
Cboe VIX https://cdn.cboe.com/resources/indices/Cboe_Volatility_Index_Mathematics_Methodology.pdf , SKEW
https://cdn.cboe.com/resources/indices/documents/SKEWwhitepaperjan2011.pdf , Open-Close https://datashop.cboe.com/open-close-cboe-c2-exchange ,
trades https://datashop.cboe.com/option-trades , 0DTE https://www.cboe.com/insights/posts/0-dt-es-decoded-positioning-trends-and-market-impact ;
ISEE https://iseoptions.com/Market_Data/About_ISEE.html ; OptionMetrics https://optionmetrics.com/wp-content/uploads/2024/03/OM_IvyDB-US_Flyer_WEB_REV.pdf ;
rtgamma https://rtgamma.substack.com/p/open-gamma-vs-real-time-gamma-which ; Nomura via SpotGamma https://spotgamma.com/nomura-options-gamma-july-2020/ ;
Numerix 0DTE https://www.numerix.com/sites/default/files/file/2026-01/Numerix_White_Paper_Gamma_Hedging_of_ODTE_Options.pdf .
**Literature.** Ni-Pearson-Poteshman 2005 https://doi.org/10.1016/j.jfineco.2004.08.005 ; NPP-White 2021 https://doi.org/10.1093/rfs/hhaa082 ;
Golez-Jackwerth 2012 https://doi.org/10.1016/j.jfineco.2012.06.010 ; Avellaneda-Lipkin 2003 https://doi.org/10.1088/1469-7688/3/6/301 ;
Barbon-Buraschi https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3725454 ; Baltussen et al. 2021 https://doi.org/10.1016/j.jfineco.2021.04.029 ;
Beckmeyer-Branger-Gayda https://ssrn.com/abstract=4404704 ; Brogaard-Han-Won https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4426358 ;
Dim-Eraker-Vilkov https://ssrn.com/abstract=4692190 ; Easley-O'Hara-Srinivas 1998 https://doi.org/10.1111/0022-1082.194060 ;
Pan-Poteshman 2006 https://doi.org/10.1093/rfs/hhj024 ; Chakravarty-Gulen-Mayhew 2004 https://doi.org/10.1111/j.1540-6261.2004.00661.x ;
Hu 2014 https://doi.org/10.1016/j.jfineco.2013.12.004 ; Muravyev 2016 https://doi.org/10.1111/jofi.12380 ; Muravyev-Pearson-Broussard 2013
https://doi.org/10.1016/j.jfineco.2012.09.003 ; Chordia-Kurov-Muravyev-Subrahmanyam 2021 https://doi.org/10.1287/mnsc.2019.3529 ;
Lakonishok-Lee-Pearson-Poteshman 2007 https://doi.org/10.1093/rfs/hhl025 ; Blau-Nguyen-Whitby 2014 https://doi.org/10.1016/j.jbankfin.2014.03.023 ;
Billingsley-Chance 1988 https://doi.org/10.3905/jpm.1988.409179 ; Chang-Hsieh-Lai 2009 https://doi.org/10.1016/j.jbankfin.2008.11.001 ;
Ryu-Yang 2018 https://ideas.repec.org/a/wly/jfutmk/v38y2018i12p1533-1548.html ; Seo-Byun-Kim 2020 https://doi.org/10.1002/fut.22095 ;
Kim-Park 2012 https://www.emerald.com/insight/content/doi/10.1108/JDQS-01-2012-B0003/full/html ; Bollen-Whaley 2004
https://doi.org/10.1111/j.1540-6261.2004.00647.x ; Gârleanu-Pedersen-Poteshman 2009 https://doi.org/10.1093/rfs/hhp005 ; Chen-Joslin-Ni 2019
https://doi.org/10.1093/rfs/hhy004 ; Han 2008 https://doi.org/10.1093/rfs/hhm071 ; Cremers-Weinbaum 2010 https://doi.org/10.1017/S002210901000013X ;
Xing-Zhang-Zhao 2010 https://doi.org/10.1017/S0022109010000220 ; Doran-Peterson-Tarrant 2007 https://doi.org/10.1002/fut.20279 ;
Bakshi-Kapadia-Madan 2003 https://doi.org/10.1093/rfs/16.1.0101 ; Goyal-Saretto 2009 https://doi.org/10.1016/j.jfineco.2009.01.001 ;
Bollerslev-Tauchen-Zhou 2009 https://doi.org/10.1093/rfs/hhp008 ; Carr-Wu 2009 https://doi.org/10.1093/rfs/hhn038 ; Johnson 2017
https://doi.org/10.1017/S0022109017000825 ; Bhuyan-Chaudhury 2005 https://doi.org/10.1057/palgrave.jam.2240153 ; Fodor-Krieger-Doran 2011
https://doi.org/10.1007/s11408-011-0164-z ; Johnson-So 2012 https://doi.org/10.1016/j.jfineco.2012.05.008 ; Ge-Lin-Pearson 2016
https://doi.org/10.1016/j.jfineco.2015.08.019 ; Stoll-Whaley https://doi.org/10.2469/faj.v47.n1.58 ; Lee-Ready 1991
https://doi.org/10.1111/j.1540-6261.1991.tb02683.x ; Ellis-Michaely-O'Hara 2000 https://doi.org/10.2307/2666377 ; Easley-López de Prado-O'Hara
https://doi.org/10.1093/rfs/hhs053 , https://doi.org/10.1016/j.jfineco.2016.01.018 ; Andersen-Bondarenko critique
https://repec.econ.au.dk/repec/creates/rp/11/rp11_50.pdf .
**Upstox.** Market data feed V3 https://upstox.com/developer/api-documentation/v3/get-market-data-feed/ .
