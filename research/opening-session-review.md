# The First 15–45 Minutes: A Critical Review

**Liquidity-pool targeting, the opening "trap", and opening inventory adjustment in NSE index derivatives**

Prepared: 2026-09-11
Scope: NIFTY / BANKNIFTY index futures and options on NSE, with cross-market literature where it is the only evidence available.
Status: research review. No strategy, no parameters, no performance claims, no backtests.

---

## 0. How to read this document

### 0.1 Evidence labels

Every substantive claim below carries one of these tags. If a claim has no tag it is a definition or a logical step, not an empirical claim.

| Tag | Meaning |
|---|---|
| **[PR]** | Peer-reviewed published research |
| **[WP]** | Working paper / conference paper, not (yet) peer reviewed |
| **[REG]** | Regulator or exchange primary document, or a direct report of one |
| **[SEC]** | Secondary reporting of a [REG] fact (broker blog, news). Verify before relying on it |
| **[PRAC]** | Practitioner / educator claim. Assume unevidenced unless the source shows data |
| **[INF]** | My inference from the above. Not a finding |

### 0.2 The three claims, stated fairly before they are attacked

1. **Liquidity-pool targeting** — price is drawn toward clusters of resting stop orders, and this is partly deliberate.
2. **Opening trap** — the first directional move after the open frequently reverses and misrepresents the session.
3. **Opening inventory adjustment** — early flow is dominated by closing/rolling/hedging of carried positions rather than new opinion, mechanically distorting early price and early OI.

### 0.3 The single most important distinction in this document

There are two completely different claims that practitioner writing routinely merges:

- **Weak form (near-tautological, well supported):** resting orders cluster at identifiable prices; executable liquidity is therefore concentrated at those prices; anyone who needs to transact size will preferentially transact where liquidity is; and order flow that arrives at those prices produces amplified, self-reinforcing moves because stop orders are positive-feedback orders. *Nobody needs to intend anything for this to happen.*
- **Strong form (extraordinary, largely unevidenced, and mostly illegal if true):** identifiable participants deliberately push price into those clusters in order to trigger them, with the intent of trading against the resulting flow.

Almost all of the credible empirical literature supports the weak form. Almost none of it supports the strong form. Practitioner literature almost universally asserts the strong form while citing evidence for the weak form. **Where this document says a piece of evidence "supports stop hunting", read it as the weak form unless explicitly stated otherwise.**

For a desk, the distinction matters less than it looks, and I will return to this in §D: **forced flow is predictable regardless of intent.** A hedger who must buy is as predictable as a manipulator who wants to buy, and far more common. Intent is the part you cannot observe and cannot trade; constraint is the part you can.

---

## 1. NSE structural facts you must fix before any analysis

These determine what the open *is*, and several of them changed very recently. Getting this wrong invalidates everything downstream.

### 1.1 Session structure

| Fact | Detail | Source class |
|---|---|---|
| Equity cash pre-open | 09:00–09:15 call auction, phases: order entry, matching, buffer; order entry closes at a random time | [REG]/[SEC] ([NSE](https://www.nseindia.com/static/products-services/equity-market-pre-open)) |
| **F&O pre-open introduced** | **8 December 2025** — NSE/BSE began a 09:00–09:15 call auction in the F&O segment | [SEC] ([Business Standard](https://www.business-standard.com/amp/markets/capital-market-news/nse-to-commence-pre-opening-session-in-f-o-segment-from-december-08-125110400728_1.html), [Zerodha](https://zerodha.com/z-connect/updates/nse-introduces-pre-open-session-for-index-and-stock-futures)) |
| **F&O pre-open scope** | Current-month index and single-stock **futures**. Next-month futures included in the last five days before expiry. **Options, far-month futures and spread contracts are excluded** | [REG]/[SEC] ([NSE](https://www.nseindia.com/static/products-services/equity-derivatives-pre-open-session), [Zerodha](https://zerodha.com/z-connect/updates/nse-introduces-pre-open-session-for-index-and-stock-futures)) |
| Auction price rule | Equilibrium price = max executable volume; ties broken by min order imbalance, then by proximity to previous close. Unmatched limit orders carry into continuous trading; unmatched market orders convert to limit at the discovered price | [SEC] ([Zerodha](https://zerodha.com/z-connect/updates/nse-introduces-pre-open-session-for-index-and-stock-futures)) |
| **Pre-open rules revised** | **7 September 2026** — market orders permitted only 09:00–09:05; 09:05–09:10 limit orders only, with a random close in the last two minutes | [SEC] ([5paisa](https://www.5paisa.com/blog/nse-pre-open-session-rules), [IndMoney](https://www.indmoney.com/blog/stocks/nse-pre-open-session-rules-changes)) |
| **Closing Auction Session (CAS)** | **3 August 2026** — F&O-eligible cash stocks now close via a 15-minute auction rather than last-30-min VWAP; broker reporting says F&O contracts continue continuous trading to ~15:40 | [SEC] ([Zerodha](https://support.zerodha.com/category/trading-and-markets/trading-faqs/general/articles/closing-auction-session), [NSE](https://www.nseindia.com/static/products-services/closing-auction-session)) — **verify the F&O timing against the NSE circular before using it** |
| Weekly expiry day | NSE moved weekly expiry Thursday → **Tuesday**, effective **1 September 2025**, per SEBI's one-expiry-day-per-exchange rule; BSE took Thursday | [REG]/[SEC] ([Ventura](https://www.venturasecurities.com/blog/changes-in-expiry-nse-and-bse/), [ICICI Direct](https://www.icicidirect.com/futures-and-options/articles/revised-expiry-days-for-nse-futures-and-options)) |

**The consequence, stated plainly.** As of today there are at least four distinct structural regimes for "the NSE open" in the recent past:

- **R0:** before 1 Sep 2025 — Thursday weekly expiry; futures and options both open cold at 09:15.
- **R1:** 1 Sep 2025 – 5 Dec 2025 — Tuesday weekly expiry; futures and options both open cold.
- **R2:** 8 Dec 2025 – 4 Sep 2026 — futures open via call auction; options still open cold.
- **R3:** from 7 Sep 2026 — futures auction with the split order-entry window; options still open cold. Plus CAS from 3 Aug 2026 changing the previous day's closing reference for F&O stocks (and possibly the F&O session end).

**[INF]** Any statistical statement about "what happens in the first N minutes" that pools R0–R3 is measuring a mixture of four different market designs. This is the single largest methodological hazard in this whole subject, and it is entirely specific to NSE right now. It is also why cross-market transfer from US/FX studies needs to be argued, not assumed.

### 1.2 Options open cold — and what that implies

Options are excluded from the pre-open auction. **[INF]** Therefore at 09:15:00 every option series transitions from *no price at all* to continuous trading, with:

- no auction-discovered reference price,
- an order book that has been assembled during the pre-open window but never crossed,
- no continuous-quoting obligation on any participant (see §1.3),
- and a theoretical fair value that has already moved overnight because the underlying has (SGX/GIFT NIFTY trades overnight; global cues move the fair index).

The futures, by contrast, arrive at 09:15 with an auction-cleared price. **[INF]** So in R2/R3 the futures book is *less* cold than the options book at exactly the same instant. Any statement like "the whole market is chaotic at the open" is too coarse: the chaos is asymmetric across instruments, and that asymmetry is measurable (see §E).

### 1.3 Market making

**[REG]/[SEC]** NSE operates a Liquidity Enhancement Scheme (LES) framework under which members can register as market makers with explicit obligations (two-way quotes within a specified band, minimum presence, minimum size) ([NSE LES](https://www.nseindia.com/static/market-data/liquidity-enhancement-scheme)). LES is applied selectively to products the exchange wants to develop.

**[INF]** NIFTY index options are the most liquid derivative in the world by contract count; they are not a product that needs a liquidity incentive, and there is no continuous-quoting obligation attached to them of the kind a US options DMM/LMM carries. Liquidity is supplied voluntarily by proprietary and algorithmic participants who can withdraw at any moment, including at 09:15:00. *Verify the current LES product list before treating "no DMM" as settled.*

This is a genuine, material structural difference from US index options and it cuts against naive transfer of US microstructure findings. It cuts **in favour** of the claim that early options prices are noisy, and **against** any claim that resembles "the market maker is obliged to absorb the flow".

### 1.4 Stop orders on NSE — a fact that reshapes claim #1

**[REG]/[SEC]** NSE **discontinued stop-loss-market (SL-M) orders for option contracts effective 27 September 2021**; only stop-loss-limit (SL) orders remain available in options. The stated reason was to reduce damage from "freak trades" in thin option books ([Zerodha bulletin](https://zerodha.com/marketintel/bulletin/305785/stop-loss-market-sl-m-orders-blocked-for-index-options)).

Three consequences, all of them inconvenient for the stop-hunting story as usually told:

1. **[INF]** In NSE **options**, a triggered stop is a *limit* order. It does not guarantee execution and it does not behave like the runaway market order that powers the price-cascade mechanism in Osler's FX work (§C). A wave of triggered SL-limit orders in options can simply fail to fill and sit in the book — which is the opposite of a cascade; it adds resting liquidity at the trigger price rather than consuming it.
2. **[INF]** The cascade mechanism, if it operates on NSE at all, must operate primarily through **futures / underlying**, not through option stops. That relocates the entire phenomenon to the instrument you have order-book data for — which is convenient, but it also means option-chain evidence is at best indirect evidence for it.
3. **[INF]** Resting stop orders in the NSE system are *untriggered* and therefore **not visible in market depth**. Nobody — including you — can see the stop cluster directly. Every claim about "where the stops are" is an inference from price structure, not an observation. This is true for the alleged hunter as much as for the alleged prey, and it is the largest single weakness of the strong-form claim.

### 1.5 Who trades, and what SEBI has changed about how they must behave

**[REG]** SEBI's *Profitability of Individual Traders in the Equity Derivatives Segment (FY25–FY26)* ([SEBI](https://www.sebi.gov.in/reports-and-statistics/research/aug-2026/study-profitability-of-individual-traders-in-the-equity-derivatives-segment-fy25-fy26-_103835.html)) reports individual participation down ~18% to ~87.5 lakh in FY26, aggregate individual net losses ~₹91,685 crore, ~87.7% of individuals net-loss-making, and >90% of aggregate losses arising in options, particularly index options. Earlier SEBI work in the same series documents proprietary traders and FPIs on the profitable side.

**[REG]/[SEC]** Regulatory changes that directly bear on early-session inventory behaviour:

- **Oct 2024 framework**: upfront option premium collection (from 1 Feb 2025); contract value raised to roughly ₹15–20 lakh (from 20 Nov 2024); extra ELM on expiry-day shorts; **intraday monitoring of index-derivative position limits from 1 Apr 2025 using a minimum of four random intraday snapshots** ([Zerodha](https://zerodha.com/z-connect/business-updates/sebis-new-rules-for-index-derivatives-heres-whats-changing), [ICICI Direct](https://www.icicidirect.com/futures-and-options/articles/intraday-monitoring-of-position-limits-for-index-derivatives-a-new-sebi-initiative)).
- **29 May 2025 circular**: position limits recast in **Futures-Equivalent (delta-adjusted) Open Interest**; net EOD FutEq OI limit and gross FutEq OI limits for index options; exchanges to disseminate FutEq OI; glide path Jul–Dec 2025 ([ICICI Direct](https://www.icicidirect.com/futures-and-options/articles/sebi-on-enhancing-trading-convenience-and-strengthening-risk-monitoring-in-equity-derivatives), [Kotak Neo](https://www.kotakneo.com/bulletins/sebi-new-f-o-rules-explained-delta-based-oi-new-mwpl-what-it-means-for-your-trading/)).

**[INF]** This is the most under-appreciated item in the whole brief, and it is *direct structural support for claim #3*. Random intraday limit snapshots plus delta-based limits create a class of participant who **must** adjust position at times not of their choosing, and whose adjustment is a function of *delta*, not of opinion. A desk that is near a FutEq OI limit and gaps into the money overnight is mechanically long or short more risk at 09:15 than it was at 15:30, without having traded. Reducing that is forced flow. It is not a view.

---

## A. Operational definitions

The requirement is that two analysts with the same data agree on whether the event occurred. That means: fixed clock windows, a named reference price, a named threshold, and a named instrument. Below, each definition is followed by the arbitrary choices it contains — because the sensitivity of results to those choices is itself a finding (see §F.3).

### A.1 Common scaffolding

Fix these once for the whole programme and never tune them per test.

- **Instrument of record for price:** NIFTY current-month futures (not spot index). Reason: the futures book is the one you have event data for, it is the instrument the hedging flow touches, and spot index is a computed average of 50 books with its own opening artefacts. **[INF]**
- **Clock:** exchange timestamps, IST, to the millisecond where available. Define `T0 = 09:15:00.000`.
- **Windows:** `W_first = [T0, T0+15m)`, `W_mid = [T0+15m, T0+45m)`, `W_rest = [T0+45m, close)`. These are the windows the brief names; do not change them mid-programme.
- **Volatility normaliser σ_d:** a *pre-session-known* scale, e.g. an EWMA of the last N sessions' realised range or the prior close's ATM IV converted to a 1-day move. It must be computable at 09:14:59. Anything computed from today's realised data is look-ahead and will manufacture every result you want. **[INF]**
- **Regime tag:** each session tagged R0/R1/R2/R3 per §1.1, plus `dte` (days to weekly expiry, Tuesday cycle), plus `gap = (auction_or_first_price − prev_settle)/σ_d`.

### A.2 Phenomenon 1 — Liquidity-pool targeting

Break it into three separately testable propositions. Practitioner writing fuses them; fusing them is what makes the claim untestable.

**P1a — Clustering (weak, structural).**
*Definition:* Define a **candidate level set** L for session d, all computable before 09:15: prior-day high, prior-day low, prior-day close, prior-day VWAP, overnight (GIFT NIFTY) session high and low, the 9:00–9:15 pre-open equilibrium price, round numbers at 50- and 100-point grids, and the prior five sessions' swing extremes under a fixed fractal rule (e.g. 5-bar pivot on 5-minute bars). L is fixed by rule, not by eye.
*P1a holds if:* resting displayed depth in the NIFTY futures book, measured as time-weighted quantity within ±1 tick of a level, is systematically larger at levels in L than at matched control prices the same distance from the touch price, with the control drawn from prices not in L. **[Measurable, no intent required.]**

**P1b — Attraction ("magnet").**
*Definition:* For each approach event — first time in `W_first ∪ W_mid` that price comes within `k·σ_d` of a level ℓ ∈ L without having touched it that session (fix k, e.g. k = 0.15) — record whether price subsequently touches ℓ within m minutes (fix m, e.g. 20).
*P1b holds if:* the touch rate conditional on approach exceeds the touch rate implied by a null in which the level's location carries no information — specifically, the same statistic computed on **placebo levels** generated by shifting every ℓ by a random offset drawn from the empirical distance distribution, on the *same* price path. The placebo, not a random walk, is the null. **[Measurable.]**

**P1c — Deliberate targeting (strong).**
*Definition:* An episode qualifies only if **all** of the following hold: (i) price traverses ℓ; (ii) within a fixed short window after traversal (e.g. 60 s) there is an abnormal execution imbalance *against* the traversal direction, measured on footprint delta; (iii) price returns through ℓ and does not re-traverse for a fixed horizon (e.g. 30 min); and (iv) prior to traversal there is an abnormal pattern of order placement and cancellation in the traversal direction — the "display then withdraw" signature — measured as order-to-trade ratio and cancel-rate in the top levels, relative to a same-time-of-day baseline.
*Note:* even all four together do **not** establish intent. They establish a *signature consistent with* intent. Condition (iv) is the only one that discriminates at all, and it is exactly the variable that regulators use for spoofing surveillance ([Duong, Foley, Kalev & Lim 2025](https://www.sciencedirect.com/science/article/abs/pii/S1386418125000710) use pre-auction amendment/cancellation surges the same way). Say this out loud in any write-up: **P1c is a detector of a pattern, not of a motive.**

### A.3 Phenomenon 2 — The opening trap

The phrase "the first move is a trap" contains four undefined terms. Pin all four.

- **"First move"** = the first excursion from the opening reference that exceeds a threshold. Define: opening reference `P_ref` = the 09:15 auction price for futures in R2/R3, or the first traded price in R0/R1 (they are not the same thing — see §F.1). The first move is complete at time `t_1` when `|P(t) − P_ref| ≥ θ·σ_d` for the first time, with θ fixed (e.g. θ = 0.25). Its **direction** `s = sign(P(t_1) − P_ref)`. Its **extreme** `E = max/min of P over [T0, t_e]` where `t_e` is the last time before the retracement threshold is hit.
- **"Reverses"** = price retraces a fraction ρ of the excursion `|E − P_ref|` measured from E, within a horizon H. Fix ρ (e.g. ρ = 1.0, i.e. full retracement back through `P_ref`) and H (e.g. H = 45 minutes from T0, and separately H = session close).
- **"Misrepresents the session"** = `sign(Close − P_ref) ≠ s`. This is a separate, cleaner event than retracement and should be scored separately. A move can retrace fully and still end the day in its original direction.
- **"Frequently"** = the only honest version of this is: **more often than the appropriate null.** The null is not 50%. It is the retracement rate of an excursion of the same size, at the same time of day, in a price process with the same volatility and the same autocorrelation. Constructing that null is most of the work (§E.2).

**Trap event T(θ, ρ, H)** := first move of size ≥ θ·σ_d, followed by retracement ≥ ρ within H.
**Misdirection event M(θ)** := first move of size ≥ θ·σ_d whose sign differs from the session's close-vs-reference sign.

Both are unambiguous given (θ, ρ, H). Neither is meaningful without its null.

### A.4 Phenomenon 3 — Opening inventory adjustment

The claim has two halves; separate them.

**P3a — Composition:** early flow is disproportionately *position-reducing* rather than *position-initiating*.
*Measurable proxy:* for each option series, OI change decomposed against volume. In a window, if ΔOI < 0 while volume > 0, contracts were net closed; if ΔOI ≈ +volume, net opened. Define, per window w and per series i, the **close ratio**
`C_w = Σ_i max(0, −ΔOI_{i,w}) / Σ_i volume_{i,w}`.
*P3a holds if:* `C_{W_first}` is systematically greater than `C` in matched later windows of the same session, controlling for volume and for expiry proximity.

**P3b — Distortion:** that composition mechanically biases early price and early OI relative to what information-driven flow would imply.
*Measurable proxy for price:* the **delta-weighted net closing flow**
`D_w = Σ_i (−ΔOI_{i,w}) · δ_i · sign_i`, where `δ_i` is the series delta and `sign_i` encodes whether the closing party was net long or short (this is the hard part — see §F.5). If P3b holds, `D_{W_first}` should have detectable contemporaneous covariance with futures returns in `W_first`, and — this is the discriminating prediction — **that covariance should not persist**: a price move attributable to inventory unwind should partially revert, while a move attributable to information should not.
*Measurable proxy for OI:* the fraction of the session's total |ΔOI| that occurs in `W_first`, versus the fraction of the session's total volume that occurs in `W_first`. If early flow is disproportionately *closing* flow, |ΔOI| share should exceed volume share early; if early flow is disproportionately *new* flow, the same inequality can arise for the opposite reason — so the sign decomposition in `C_w` is mandatory, not optional.

---

## B. The microstructure mechanics of the open

### B.1 Volatility and spreads are elevated early — this is not in dispute

**[PR]** The intraday U-shape in volume, volatility and spread is one of the oldest and most replicated facts in microstructure: Wood, McInish & Ord (1985) and McInish & Wood on intraday return and spread patterns; Admati & Pfleiderer (1988) provides the theoretical account (discretionary liquidity traders concentrate, informed traders follow, volume and volatility cluster). Spreads in limit-order-book markets are widest at the open and decline near-monotonically through the day. Summary and replication across venues: [Ahn, Bae & Chan on Hong Kong, a market without market makers](https://www.sciencedirect.com/science/article/abs/pii/S0927538X99000232).

**[PR] India-specific, which matters because the brief demands transferability be argued:**
- Intraday liquidity measures on NSE NIFTY constituents are U-shaped, and NSE displays the unusual combination of *simultaneously* high volume and wide spreads — a feature the authors flag as new to an order-driven market ([Intraday liquidity patterns in Indian stock market, Emerging Markets Review](https://www.sciencedirect.com/science/article/abs/pii/S1049007813000596)).
- Intraday volatility of **NIFTY futures** shows the U-shape, with elevated volatility sustained through roughly the first 30 minutes and a second rise in the last 15 minutes ([A Temporal Analysis of Intraday Volatility of Nifty Futures on the NSE](https://mpra.ub.uni-muenchen.de/89689/)).
- U-shape in NSE volume/volatility confirmed in [Sampath & Gopalaswamy](https://papers.ssrn.com/sol3/Delivery.cfm/SSRN_ID2255391_code551806.pdf?abstractid=2255391&mirid=1) and [their 2020 follow-up](https://journals.sagepub.com/doi/abs/10.1177/0972652720930586).

**[INF] Why this is a problem, not a support, for claims 1 and 2.** Elevated volatility at the open is *exactly* what you would expect to generate spurious evidence for both "levels get swept" and "the first move reverses". A higher-variance process touches more levels and reverses more often in absolute terms. Any test that does not normalise by the *time-of-day* volatility profile will find both phenomena in pure noise. This is the central falsification hurdle and §E is built around it.

### B.2 Open-to-open variance exceeds close-to-close variance

**[PR]** Stoll & Whaley (1990), *Stock Market Structure and Volatility*, RFS: the ratio of open-to-open return variance to close-to-close return variance is consistently > 1 for NYSE stocks, over the same calendar span — so it is not explained by information arrival timing. They attribute the excess to private information revealed in trading and to **temporary price deviations induced by the specialist and other traders** ([JSTOR](https://www.jstor.org/stable/2961956), [EconPapers](https://econpapers.repec.org/article/ouprfinst/v_3a3_3ay_3a1990_3ai_3a1_3ap_3a37-71.htm)). Related: Amihud & Mendelson (1987) on trading-mechanism effects; the 24-hour variance-ratio method is the standard tool for comparing opening mechanisms.

**[INF]** This is the strongest *academic* support for a weak version of the "opening trap": there is a genuine, measured, transitory component in opening prices in at least one major market. It says nothing about direction, nothing about intent, and nothing about whether the transitory component is large enough to be distinguishable from normal opening variance on any individual day. It also predates electronic order books and describes a specialist market. Transfer to NSE is an *argument*, not a finding.

### B.3 Price discovery in the pre-open: learning, not noise — eventually

**[PR]** Biais, Hillion & Spatt (1999), *Price Discovery and Learning during the Preopening Period in the Paris Bourse*, JPE 107: early in the pre-open the noise hypothesis cannot be rejected; as the opening approaches, informational content and efficiency of indicative prices rise and the learning hypothesis cannot be rejected ([JPE](https://www.journals.uchicago.edu/doi/abs/10.1086/250095)).

**[INF] Transfer to NSE:** partially. NSE futures now have a pre-open (R2/R3) so the Biais-Hillion-Spatt frame applies to futures from 8 Dec 2025 onward. It does **not** apply to options at all — options have no pre-open — so the 09:15 option price is not the end of a learning process, it is the first observation. This asymmetry is the sharpest structural prediction in this document and is directly testable (§E.1).

### B.4 Opening auctions can be manipulated — and here is what the evidence actually looks like

**[PR]** Duong, Foley, Kalev & Lim (2025), *Identifying and characterizing opening auction manipulation*, Journal of Financial Markets 36: using **over 1,000 prosecuted/identified manipulated opening auctions in Australia**, with order-level data, they document significant increases in order **amendments and cancellations immediately prior** to manipulated auctions, build a probability index, and find potential manipulation persists 2016–2021, concentrated around futures expiry dates ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1386418125000710), [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4247373)).

**[PR]** Comerton-Forde & Putniņš (2011), *Measuring closing price manipulation*, Journal of Financial Intermediation: built from a sample of **prosecuted** cases; estimate roughly 1% of closing prices are manipulated, with only a small fraction detected; manipulation concentrated in stocks with high information asymmetry and mid-to-low liquidity ([SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1009001)). Companion: *Stock Price Manipulation: Prevalence and Determinants*, RoF 2014 ([SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1243042)).

**[PR]** Hauser, Kedar-Levy & Milo, *Price discovery during parallel stocks and options preopening: information distortion and hints of manipulation*, Journal of Financial Markets 2022: in a market where options and stocks pre-open **in parallel**, they find lead-lag, price reversal and cancellation patterns resembling theoretical manipulation predictions ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1386418122000015)).

**[INF] Read these three carefully, because they are the strongest manipulation evidence in existence and they still do not deliver the practitioner claim.** Note what they have that stop-hunting claims do not: (a) a ground-truth sample of *prosecuted* cases; (b) order-level data including cancellations; (c) a concentration result — manipulation is found in *illiquid, high-asymmetry* securities and around *expiry*, not in the most liquid contract on the exchange every single morning. Note also the direction of transfer: the Duong et al. and Hauser et al. results concern **auction** manipulation, and NSE options have no auction. The mechanism they identify is literally unavailable in NIFTY options.

### B.5 Option inventory is a first-order price driver — the strongest pillar under claim 3

**[PR]** Muravyev (2016), *Order Flow and Expected Option Returns*, Journal of Finance 71(2): decomposes option trade price impact into inventory-risk and asymmetric-information components. **Both are large; the inventory component is larger.** Option order imbalances attributable to inventory risk have roughly five times larger impact on option prices than previously estimated, and past order imbalances have more predictive power for option returns than other common predictors ([Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12380), [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1963865), [Internet Appendix](https://www.dmurav.com/Internet%20Appendix%20to%20Order%20Flow%20and%20Option%20Returns.pdf)).

**[PR]** Gârleanu, Pedersen & Poteshman (2009), *Demand-Based Option Pricing*, RFS: market makers cannot perfectly hedge inventory, so demand pressure moves option prices — by an amount proportional to the variance of the **unhedgeable** part, with cross-effects proportional to covariance of unhedgeable parts. Empirically, end users are net long index options (especially OTM puts); **dealers are therefore short index options** ([NBER](https://www.nber.org/papers/w11843), [paper](https://nbgarleanu.github.io/DBOP.pdf)).

**[PR]** Bollen & Whaley (2004), *Does Net Buying Pressure Affect the Shape of Implied Volatility Functions?*, JF 59: changes in implied volatility are directly related to net public buying pressure; for index options, put buying pressure dominates. Delta-neutral writing appears to earn abnormal returns, but those returns go **negative once vega risk is hedged** — i.e. the smirk is a hedging-cost phenomenon, not free money ([Wiley](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.2004.00647.x)).

**[WP]** Doshi & Pederzoli, *Risky Intraday Order Flow and Option Liquidity* ([PDF](https://paolapederzoli.com/wp-content/uploads/2025/07/risky_order_flow_jfqa.pdf)) extends the intraday inventory story; Stoikov & Sağlam, *Option market making under inventory risk* ([PDF](https://people.orie.cornell.edu/sfs33/StoikovSaglam.pdf)) gives the formal quoting problem under inventory constraints.

**[INF]** This body of work is the reason claim #3 deserves to be taken seriously in a way claims #1 and #2 do not. It is peer-reviewed, it is about options specifically, it is about inventory specifically, and its central finding — inventory effects dominate information effects in option price impact — is *exactly* the mechanism claim #3 asserts. What it does **not** do is say anything about the *first 30 minutes*. Muravyev's decomposition is not a time-of-day study. The leap from "inventory dominates option price impact" to "inventory dominates the first 30 minutes" is yours to make and yours to test.

### B.6 Delta/gamma hedging flows — real, documented, and routinely overclaimed

**[PR]** Ni, Pearson & Poteshman (2005), *Stock price clustering on option expiration dates*, JFE: optionable stocks' closing prices cluster at strikes on expiration dates; returns on expiration dates are altered by ≥16.5 bp on average; the authors attribute this to **hedge rebalancing by option market makers** and, separately, to manipulation by proprietary traders ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X05000577), [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=519044)).

**[PR]** Pearson, Poteshman & White, *Does Option Trading Have a Pervasive Impact on Underlying Stock Prices?* ([PDF](https://www.ou.edu/dam/price/Finance/CFS/paper/pdf/pearsonPoteshmanWhite.pdf)).

**[WP]** *Where does gamma hedge drive the intraday market move?* (AFA 2024 submission, [abstract/PDF](https://afajof.org/management/viewp.php?n=129472)) and Park & Zhao, *Inelastic Hedging Demand and Intraday Momentum* ([NFA](https://portal.northernfinanceassociation.org/viewp.php?n=2240183764)) argue that delta-rebalancing demand triggered by gamma-vs-theta P&L contributes to intraday momentum.

**[PRAC]** The entire "GEX / dealer gamma positioning" industry ([SpotGamma](https://spotgamma.com/gamma-exposure-gex/), [MenthorQ](https://menthorq.com/guide/gamma-and-dealer-hedging/)) rests on assuming a dealer-vs-customer sign for every open contract. **That sign is not observable from an option chain.** The exchange publishes OI; it does not publish who is long and who is short. Every GEX number you have ever seen is a *model output* that assumed the sign. Treat these sources as hypothesis generators and nothing else.

**[INF] Transfer to NSE:** the *mechanism* (someone short gamma must chase; someone long gamma must fade) is arithmetic and transfers perfectly. The *empirical magnitudes* do not transfer: NSE has a Tuesday weekly expiry, retail-dominated buying, no DMM, and an options market that does not pre-open. The honest position is: the mechanism is real, its NSE magnitude is unmeasured, and the sign of aggregate dealer gamma on NSE is *unknown to you* because you cannot see who is short.

### B.7 The overnight/intraday split — why "the open" is a seam, not a moment

**[PR]** Lou, Polk & Skouras (2019), *A tug of war: overnight versus intraday expected returns*, JFE 134: strong firm-level continuation *within* each of the overnight and intraday components, with an offsetting **cross-period reversal** persisting for years; several well-known strategies earn entirely overnight or entirely intraday, with opposite signs across components ([paper](https://personal.lse.ac.uk/polk/research/TugOfWar.pdf), [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X19300650)).

**[PR]** Berkman, Koch, Tuttle & Zhang (2012), *Paying attention: overnight returns and the hidden cost of buying at the open*, JFQA: a systematic tendency for positive overnight returns followed by intraday reversal, driven by an **opening price high relative to intraday prices**; concentrated in high-retail-attention stocks with high net retail buying at the open ([JFQA](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/abs/paying-attention-overnight-returns-and-the-hidden-cost-of-buying-at-the-open/F9AAD159B512C651F09D5D52011D88E0), [SSRN](https://ssrn.com/abstract=1625495)).

**[PR]** Bogousslavsky (2021), *The cross-section of intraday and overnight returns*, JFE 141: intraday/overnight decomposition tied to institutional constraints — higher overnight margin, overnight lending fees, overnight risk — which push arbitrageurs to reduce positions before the close ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X21000854), [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2869624)). Related: Baltussen, Da & Soebhag, *End-of-Day Reversal* ([PDF](https://www3.nd.edu/~zda/EOD.pdf)).

**[INF] This is the best-evidenced version of the opening-trap intuition, and note how different it is from the practitioner version.** It is a *cross-sectional, average, multi-year* effect in equities, driven by identifiable clienteles (retail attention, arbitrageur constraints). It is not a statement that today's first move will reverse. It is a statement that, averaged over thousands of stock-days, opening prices carry a transitory component with a predictable sign *conditional on a measurable attention proxy*. Nothing in it says the effect exists in an index, in a futures contract, in India, or on any given morning.

### B.8 And now the evidence that points the other way

**[PR]** Gao, Han, Li & Zhou (2018), *Market intraday momentum*, JFE: on SPY 1993–2013, the **first half-hour return predicts the last half-hour return** with the *same* sign, stronger on volatile days, high-volume days, recession days and macro-announcement days; present in ten other actively traded ETFs ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X18301351), [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2440866)).

**[INF]** This is a direct, peer-reviewed, same-instrument-class contradiction of the "first move is a trap" claim *as a general statement about index products*. It is the most important single citation in the "against" column and any honest treatment must lead with it rather than bury it. Reconciliations are available — the trap claim is about the first *excursion* within 15 minutes while intraday momentum is about the first *30-minute return*; the trap claim concerns retracement while momentum concerns terminal sign; the markets differ — but every one of those reconciliations is a free parameter, and free parameters are how folklore survives contact with data.

### B.9 Elevated early IV and wide early option spreads: what is actually known

**[PRAC]** Indian trading blogs assert specific numbers — opening ATM weekly IV "15–25% higher than the day's average", opening spreads of "₹1.5–3 vs ₹0.5–1 later" ([MarketNetra](https://marketnetra.in/blog/best-time-trade-nifty-options-hourly-data)). **These are unsourced.** No methodology, no sample, no data appendix. Do not cite them; measure them yourself. They are listed here only so you recognise them when you see them repeated.

**[PR]** What *is* established: quoted and effective spreads systematically **overstate** realised option trading costs, because sophisticated traders time executions against high-frequency predictability in option prices — Muravyev & Pearson (2020), *Options Trading Costs Are Lower than You Think*, RFS 33(11): effective spreads accounting for timing are about one-third smaller on average, and up to five times smaller for timed trades; the effective-to-quoted ratio for algorithmic timers is 20–30% ([RFS](https://academic.oup.com/rfs/article-abstract/33/11/4973/5732665), [SSRN](https://dx.doi.org/10.2139/ssrn.2580548)).

**[INF]** Direct implication for §F: if you measure "the cost of the open" using quoted spreads you will overstate it, and if you measure the *informativeness* of early option prices using mid-quotes you may be measuring a quote that is not centred on fair value. In a market with no quoting obligation and no option pre-open, the 09:15 option mid is the weakest price in the entire session and should carry the lowest weight in any inference.

---

## C. Stop and liquidity clustering — what is actually documented

### C.1 The one genuinely strong result, and where it came from

**[PR]** Osler (2003), *Currency orders and exchange rate dynamics: an explanation for the predictive success of technical analysis*, JF ([PDF](http://technicalanalysis.org.uk/bar-charts/Osle02.pdf)) and Osler (2005), *Stop-loss orders and price cascades in currency markets*, JIMF 24(2) ([NY Fed SR150](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf), [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0261560604001147)). Findings:

- Stop-loss orders are positive-feedback orders; take-profit orders are negative-feedback.
- Both **cluster at round numbers**, in *different and predictable patterns* — take-profits cluster *at* round numbers, stops cluster *just beyond* them.
- Exchange-rate trends are unusually rapid at levels where stop orders are documented to cluster.
- The price response to stop-loss execution is **larger and longer-lasting** than to take-profit execution.
- The clustering patterns explain two technical-analysis claims simultaneously: reversals *at* round numbers, and strong trends *after* crossing them.

**Why this is strong:** Osler had the actual order book. She used a proprietary dataset of resting customer orders placed with a large FX dealer. She did not infer where stops were from price action; she looked them up. That is the difference between this and everything in §C.3.

**What it does NOT show:** it does not show anyone *drove* price to the stops. The cascade in Osler is a consequence of orders executing, not evidence of intent to make them execute. Osler herself frames it as a positive-feedback mechanism and an explanation for fat tails, not as a manipulation finding.

### C.2 Related clustering evidence, all weak-form

**[PR]** Bhattacharya, Holden & Jacobsen (2012), *Penny Wise, Dollar Foolish: Buy–Sell Imbalances On and Around Round Numbers*, Management Science 58(2): >100 million transactions; excess buying by liquidity demanders one tick below round numbers and excess selling one tick above; imbalance magnitude **monotonic in roundness** (integers > half-dollars > ...); much stronger when the quote *reaches* the integer than when it *crosses* it; measurable 24-hour return differences across price points ([Management Science](https://pubsonline.informs.org/doi/10.1287/mnsc.1110.1364), [PDF](https://host.kelley.iu.edu/cholden/Bhattacharya%20Holden%20and%20Jacobsen%20(2012).pdf)).

**[PR]** Price and trade-size clustering is documented **on NSE specifically** ([Journal of Asian Economics / ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1062976916301557), intraday transaction-level NSE data, Mar–May 2012). Clustering in *limit orders* is weaker than in trade prices but still strong — roughly 20% of orders at integers, with a secondary peak at last-digit 1, consistent with traders deliberately stepping ahead of anticipated round-number queues ([tick-size/price-clustering study](https://arxiv.org/pdf/1307.5440)).

**[PR]** Ahn, Cai & Cheung, *Price clustering on the limit-order book*, Journal of Financial Markets (Hong Kong) ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1386418105000273)).

**[PR]** Magnet effect at price limits: Cho, Russell, Tiao & Tsay (2003), *The magnet effect of price limits*, Journal of Empirical Finance 10(1) — conditional probability of a rise (fall) increases significantly as price approaches the upper (lower) limit, using 5-minute Taiwan data; note the asymmetry, evidence for the upper limit is strong and for the lower limit weak ([ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0927539802000245)).

**[INF]** The magnet-effect literature is the closest academic analogue to P1b, and it is about *hard, exchange-defined, universally visible* barriers. Prior-day highs and swing pivots are none of those things. Transfer is weak. Cite it as an existence proof that a "level" *can* attract price, not as evidence that *these* levels do.

### C.3 Technical levels specifically — genuinely mixed, and known to be fragile

**[PR]** Osler (2000), *Support for Resistance: technical analysis and intraday exchange rates*, FRBNY Economic Policy Review 6(2): using support/resistance levels **published to customers by six FX firms**, finds the levels help predict intraday trend interruptions, but predictive power **varies across exchange rates and across firms** ([FRBNY](https://www.newyorkfed.org/research/epr/00v06n2/0007osle.html)). The cross-firm variation is the important part and is usually dropped when this paper is cited: if the same "level" from a different provider works differently, much of the effect is in the level-construction rule, not in the market.

**[PR]** Park & Irwin (2007), *What do we know about the profitability of technical analysis?*, Journal of Economic Surveys 21(4): of 95 modern studies, 56 positive, 20 negative, 19 mixed — **but** most are compromised by data snooping, ex-post rule selection, and inadequate treatment of risk and transaction costs ([Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1467-6419.2007.00519.x), [SSRN review version](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=603481)).

**[WP/PRAC boundary]** Opening-range-breakout research — Zarattini & Aziz, *Can Day Trading Really Be Profitable?* ([SSRN 4416622](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4416622)); Zarattini, Barbon & Aziz, *A Profitable Day Trading Strategy for the U.S. Equity Market* ([SSRN 4729284](https://dx.doi.org/10.2139/ssrn.4729284)). These are self-published SSRN papers by a firm that sells related products; they are not peer reviewed. An independent replication of the QQQ study reports break-even at roughly 2.2 cents/share of slippage, and that 76% of the confirmation filter's P&L comes from 2022 alone ([replication repo](https://github.com/giovannibrusco/zarattini-2023-orb-qqq)). **[INF]** That replication is worth more than the original papers: it shows the effect is real in-sample and destroyed by realistic frictions and by one year's removal. It is also a useful reminder that ORB studies find *continuation* at the open, which is again the opposite of the trap claim.

### C.4 What the clustering literature does NOT show

Stated flatly, because this is the part that gets elided:

1. **It does not show that anyone drives price into clusters.** Every cited result is consistent with flow arriving exogenously and executing against whatever is resting there.
2. **It does not locate stops in equity-index order books.** Osler's result rests on a proprietary FX dealer order book. There is no equivalent published dataset for NSE, and untriggered stops on NSE are not in the depth feed (§1.4). The claim "the stops are at yesterday's low" is, in every practitioner source I found, an assertion.
3. **It does not transfer the cascade mechanism to NSE options.** Options stops on NSE are SL-limit only since 27 Sep 2021 (§1.4), and limit orders do not cascade the way market orders do.
4. **It does not survive as a level-specific claim.** Round numbers are documented. Prior-day highs, "liquidity pools", "order blocks" and "fair value gaps" are not — Osler's own cross-firm variation is the warning.
5. **It says nothing about the opening 15–45 minutes as a special period.** None of these studies is a time-of-day study of clustering.

### C.5 The practitioner corpus, assessed

**[PRAC]** ICT-derived material ("Power of Three": accumulation → manipulation → distribution; "Judas Swing": an engineered false break at the session open that sweeps resting stops before reversing; "liquidity sweep"; "kill zones") is the dominant source of the strong-form claim. Representative sources: [The Inner Circle Traders — Power of 3](https://www.theinnercircletraders.com/ict-power-of-3/), [ICT Judas Swing](https://www.theinnercircletraders.com/ict-judas-swing/), [LuxAlgo](https://www.luxalgo.com/library/concept/judas-swing/), [GrandAlgo](https://grandalgo.com/blog/ict-judas-swing-explained).

Assessment, stated as directly as the brief requires:

- **No data.** Across the sources surveyed, none presents a sample size, a null hypothesis, an out-of-sample period, or a falsification criterion. Claims are illustrated with selected charts.
- **Unfalsifiable as written.** "Price sweeps liquidity then reverses" has no time bound, no size threshold, and no definition of which high or low counts. On any given morning some level was swept and some subsequent reversal occurred. The framework cannot generate a "this did not happen today" verdict, which means it cannot generate evidence.
- **Directly asserts intent without observable support.** One surveyed source states the framework "is not conspiracy theory — it is basic market mechanics." The weak-form half of that sentence is true. The intent half is the claim under dispute and is offered without evidence.
- **Built on a session structure that is not NSE's.** The canonical Judas Swing is an *Asian-range → London-open* construction. NSE's 09:15 open has no analogous prior liquidity-building session with a defined range in the same instrument; the nearest analogue is overnight GIFT NIFTY, a different contract with different participants. Transfer is asserted, never argued.

**[INF]** The correct verdict on the practitioner corpus is not "wrong". It is **"not evidence"**. The underlying weak-form mechanics it gestures at (§C.1–C.2) are real and well documented; the corpus adds intent, specificity and certainty to them, and adds no data.

### C.6 Survivorship in trader anecdote — the mechanism, not the slogan

**[INF]** Why anecdote is worthless here, mechanically:

- SEBI's own data ([§1.5](#15-who-trades-and-what-sebi-has-changed-about-how-they-must-behave)) has ~87.7% of individual derivative traders net-loss-making in FY26. The visible, articulate, teaching population is drawn from the ~12% — and from that subset, disproportionately from those who attribute survival to a framework rather than to variance or to size.
- "I got stopped out and then it reversed" is reported; "I got stopped out and it kept going" is not, because the second one produces no story and no grievance.
- The stop-hunt narrative is *emotionally load-bearing*: it converts a loss caused by a stop placed at an obvious price into an injustice committed by an adversary. That is a strong incentive to believe and to repeat, independent of truth.
- **[PR]** Humans reliably detect structure in price series — Hasanhodzic, Lo & Viola, *Is It Real, or Is It Randomized?: A Financial Turing Test* ([arXiv](https://arxiv.org/abs/1002.4592), [SSRN](https://doi.org/10.2139/ssrn.1558149)) find subjects distinguish real from permuted returns at p ≤ 0.005. Read the implication carefully in **both** directions: real series are not featureless (so pattern claims are not automatically absurd), **and** humans are highly sensitive pattern detectors (so a human's confident report of a pattern is near-zero evidence that the pattern is exploitable).

---

## D. Who is on the other side

### D.1 The population

With no designated market maker (§1.3), early flow in NIFTY options is absorbed by some mixture of:

| Participant | What forces them to trade early | Predictability of that flow |
|---|---|---|
| Proprietary / algorithmic liquidity providers | Inventory accumulated at yesterday's close, revalued by the overnight gap. Gamma from short option positions. Intraday risk limits | **High** — direction is a function of gap sign and their book's sign, not of opinion |
| Delta hedgers of option books | Overnight move changes portfolio delta; hedge must be restored. Short-gamma books must chase; long-gamma books must fade | **High mechanism, unknown sign** — you cannot observe who is short |
| Institutions rolling/closing expiring or near-expiry structures | Tuesday weekly cycle; calendar and mandate dates | **High in timing, moderate in direction** |
| Participants near FutEq OI limits | SEBI delta-based limits + **random intraday snapshots** from 1 Apr 2025 | **High** — must reduce, cannot wait |
| Margin-constrained participants | Overnight gap raises margin; broker/RMS squares off | **High in direction** — always position-reducing, always in the adverse direction |
| Retail directional traders | Nothing. They choose to trade | **Low** |
| Genuine information traders | Overnight news | **Low, and by construction unpredictable** |

### D.2 The constraint that matters most: dealers are structurally short index options

**[PR]** Gârleanu, Pedersen & Poteshman (2009) demonstrated with holdings data that end users are net long index options — especially OTM puts — and dealers are correspondingly short. **[INF]** In India the retail-buying skew is, if anything, more extreme given SEBI's finding that >90% of individual losses arise in index options, which is the signature of a population that is net paying premium. If the same structural sign holds on NSE, then the marginal liquidity provider in NIFTY options is short optionality and therefore *short gamma*, and therefore **must hedge in the direction of the move**. That is the forced-flow generator, and it is the strongest theoretical support for both claim #1 (weak form) and claim #3.

**Caveat, and it is not small: this is transfer, not measurement.** The dealer/customer sign on NSE is not published. Treating "dealers are short gamma" as an NSE fact is exactly the error the GEX industry makes (§B.6). Until you can sign the OI, it is a hypothesis.

### D.3 Why forced flow beats intentional flow as an operating frame

**[INF]** Three reasons, in order of importance:

1. **Observability.** A constraint leaves a trace you can see (position near a limit, a gap that changes a delta, a margin threshold). Intent leaves no trace at all.
2. **Persistence.** A manipulative strategy, if it existed and were profitable, would be competed away or prosecuted. A regulatory constraint is durable by construction — SEBI's snapshots happen every day whether or not anyone profits from them.
3. **Sign stability.** Forced flow has a sign determined by arithmetic: the hedger with negative gamma buys as price rises, always. An alleged manipulator's direction is a choice, and therefore not predictable even if the manipulator is real.

**[INF]** This reframes claim #1 usefully. The defensible version is not "someone hunts stops"; it is "**flow that must transact concentrates where executable size exists, and executable size concentrates at identifiable prices; the resulting moves are amplified because some of the flow at those prices is itself positive-feedback**." Every link in that chain is either documented (Osler; Bhattacharya et al.; Gârleanu et al.; Muravyev) or mechanical. No link requires intent.

### D.4 The constraint nobody models: the option book cannot be hedged in the option book

**[INF]** At 09:15 an option market maker facing an overnight-gapped inventory has two hedging venues: the option book (no pre-open, wide, thin, no obligation on anyone else to quote) and the futures book (auction-cleared, deepest instrument on the exchange). The dominant strategy is obvious: **hedge delta in futures, defer option-level adjustments**. If true, this generates a specific, testable prediction that nobody in the practitioner literature makes:

> Early-session futures order flow should contain a hedging component that is *predictable from the overnight gap and the prior day's aggregate option positioning*, and that is **not** accompanied by contemporaneous option OI change — because the hedge is in futures, and the option position is unchanged.

That is a genuine discriminating test and it is in §E.3.

---

## E. What is measurable with the data you have, and how

Data assumed: option-chain snapshots ≈10 s (all strikes: OI, ΔOI, LTP, IV, volume, bid, ask, greeks); NIFTY futures order-book events (sweeps, pulls, level counts, quantities); per-bar footprint (per-price buy/sell volume, delta, max/min delta).

### E.0 Preconditions — do these before any test, or every result below is invalid

1. **Validate the OI field.** Reporting on NSE OI latency is contradictory: the NSE website option chain is variously described as near-real-time and as carrying a delay of seconds to minutes, while broker tick streams carry OI per tick ([Kite docs](https://kite.trade/docs/connect/v3/)). **You must establish empirically what your own feed does.** Concretely: check that (a) ΔOI is never inconsistent with contemporaneous volume (|ΔOI| ≤ volume, always); (b) the timestamp at which OI increments is not quantised to a coarse grid; (c) at 09:15:00 your OI field carries *yesterday's* closing OI and not a stale or zero value. If OI updates on a 1- or 3-minute grid, every 10-second OI test in this section collapses to a 1- or 3-minute test and must be redefined. **[INF]**
2. **Split by regime.** R0/R1/R2/R3 (§1.1). Never pool. If a regime has too few sessions to test, say so and stop; do not borrow power by pooling.
3. **Pre-register.** Write down θ, ρ, H, k, m and every threshold *before* looking. Record every variant you try. The count of variants is required input to §F.3.
4. **Build the time-of-day volatility profile first.** Estimate the intraday variance profile from *out-of-sample* sessions. Every normalisation below uses it. Without it you will rediscover the U-shape and call it a discovery.

### E.1 Test set 1 — Liquidity-pool targeting

**Test 1A — Clustering (P1a). Is displayed depth actually larger at candidate levels?**
- *Compute:* for each session and each level ℓ ∈ L, time-weighted displayed quantity within ±1 tick of ℓ during `W_first ∪ W_mid`, from futures order-book events. Control: quantity at prices at the same distance from the touch price that are *not* in L, matched on distance bucket and on time-of-day.
- *Statistic:* ratio of level depth to matched control depth; also the number of distinct price levels quoted (level count) and the cancel rate at ℓ vs control.
- *Null:* ratio = 1.
- **Falsified if:** the ratio is statistically indistinguishable from 1 across regimes, **or** if it is > 1 only for round numbers and not for the non-round members of L (prior high/low, VWAP, swing pivots). The second outcome would mean you have rediscovered round-number clustering — a known [PR] result — and found no support for the level types the thesis actually needs.
- *Why this test comes first:* if there is no excess depth at prior-day high/low, the phrase "liquidity pool" has no referent in your data and tests 1B/1C are measuring something else.

**Test 1B — Attraction (P1b). Does price reach levels more than a matched process does?**
- *Compute:* approach events as defined in §A.2 (within k·σ_d, not yet touched). Outcome: touch within m minutes.
- *Null (this is the whole test):* **placebo levels.** For each real level ℓ, generate P placebo levels by drawing an offset from the empirical distribution of |approach distance| and applying it to ℓ, on the *same session's price path*. Compute the same touch rate. Repeat P times to get a distribution.
- **Falsified if:** the real-level touch rate lies inside the placebo distribution. Also falsified — and this is the more likely outcome — if the excess touch rate disappears once you condition on `σ_d` and on the time-of-day variance profile, i.e. if real levels are touched more often only because approaches to them happen at higher-volatility moments.
- *Additional required control:* levels in L are not randomly located — prior-day high/low are, by construction, near the edges of the recent range, and price near a range edge has different dynamics than price mid-range regardless of any level. Match placebos on **distance-from-range-centre**, not just on distance-from-price.

**Test 1C — Targeting signature (P1c). Is there a display-then-withdraw pattern before traversals?**
- *Compute:* for each traversal of ℓ, in the 60 s before: order-to-trade ratio, cancellation count, mean displayed-quantity lifetime, and net added-then-cancelled quantity on the traversal side, each standardised against the same statistics at the same clock time on non-traversal sessions. In the 60 s after: footprint delta, and whether the sign of aggressive volume flips.
- *Null:* pre-traversal order-book statistics equal the time-matched baseline.
- **Falsified if:** cancellation/OTR intensity before traversals is not elevated relative to time-matched baseline. This is the *only* test in the set that bears on the strong form, and the honest prior is that it fails: the Duong et al. auction result found this signature in a market where manipulation was independently *proven* by prosecution, in *illiquid* securities, around *expiry* — none of which describes NIFTY futures at 09:20.
- **Important asymmetry:** if 1C *passes*, you have **not** demonstrated manipulation. Elevated cancellation around level traversals is fully consistent with liquidity providers legitimately widening in the face of increased adverse-selection risk near a level where they expect stop flow. Write that sentence into the result. There is no test in this data that separates "withdrew because afraid" from "withdrew to induce".

**Test 1D — The cascade mechanism, on the instrument where it can exist.**
- *Compute:* conditional on a traversal of ℓ, the distribution of futures realised volatility, trade rate and sweep depth in the following 30–120 s, vs time-matched non-traversal baselines. Separately, the same conditional on traversals of **non**-level prices matched on approach speed.
- *Null:* no difference.
- **Falsified if:** post-traversal intensity at real levels does not exceed matched non-level traversals. This is the direct NSE analogue of Osler's cascade finding and the only one of the four that has a strong published prior in its favour — though in a different market, different instrument, and different order type.
- *Extra:* run it separately for round-number levels and non-round levels. **[INF]** My expectation, stated in advance so it can be wrong: round numbers survive, prior-day high/low is marginal, swing pivots fail.

### E.2 Test set 2 — The opening trap

**Test 2A — Unconditional trap rate vs the correct null.**
- *Compute:* T(θ, ρ, H) as defined in §A.3, over a grid of θ and ρ, per regime.
- *Null — and this is where almost every practitioner analysis fails:* the retracement rate of an excursion of the same size at the same time of day under a process with (i) the measured intraday volatility profile, (ii) the measured short-horizon return autocorrelation, and (iii) the measured discreteness. Build it two ways and require both to agree:
  - **Block bootstrap** of intraday returns *within the same clock minute across sessions*, preserving the time-of-day variance profile and destroying only the cross-time ordering.
  - **Session permutation:** apply session d's realised return path to session d′'s opening reference and σ. This preserves everything about the path and destroys only the link between the path and *that day's* opening conditions.
- **Falsified if:** the observed trap rate lies inside the null distribution — which, given that a mean-zero process with an elevated early variance mechanically produces frequent full retracements of small early excursions, is the outcome to expect at small θ.
- **The decisive diagnostic:** trap rate as a function of θ. If the phenomenon is real, the excess over null should *strengthen* or at least persist as θ grows (bigger first moves are bigger traps). If the excess exists only at small θ and vanishes as θ grows, you have measured noise-driven round-tripping and nothing else. **[INF]** This single plot is worth more than the entire rest of test set 2.

**Test 2B — Misdirection vs intraday momentum. Run the opposite hypothesis at the same time.**
- *Compute:* M(θ) rate (first-move sign ≠ close-vs-reference sign). **Simultaneously** compute the Gao-Han-Li-Zhou statistic adapted to NSE: regression of the last 30-minute return on the first 30-minute return, per regime.
- *Null:* M rate = 50% under sign-symmetry; GHLZ coefficient = 0.
- **Falsified if:** M(θ) is not above 50% at any θ. **Jointly informative if:** M(θ) > 50% *and* the GHLZ coefficient is positive — because that would be internally contradictory and would tell you at least one of the two is a measurement artefact (most likely the reference-price definition, §F.1).
- *Required:* report the GHLZ result **whether or not it supports the trap**. The published finding is a positive first-half-hour → last-half-hour relation in index ETFs ([JFE 2018](https://www.sciencedirect.com/science/article/abs/pii/S0304405X18301351)). A document that reports only the trap statistic and suppresses the momentum statistic is advocacy.

**Test 2C — Conditioning, done honestly.**
- The trap claim becomes interesting only if it has a *pre-observable* conditioner. Candidates: `gap` magnitude and sign; overnight GIFT NIFTY range; `dte` (Tuesday cycle); the R2/R3 pre-open auction's own order imbalance; the pre-open equilibrium price vs the 09:15 first trade.
- *Procedure:* choose the conditioner list **in advance**, test all of them, report all of them, and apply a multiple-testing correction across the full grid of (θ, ρ, H, conditioner). See §F.3.
- **Falsified if:** no conditioner survives correction. This is a likely outcome and must be reported as the result, not as a reason to search harder.

**Test 2D — The one test that is unique to NSE and that nobody else can run.**
- In R2/R3 the futures have an auction price and the options do not. Compute, in the first 60 seconds:
  - the futures price path from the auction price, and
  - the options-implied forward (from put-call parity on the ATM strike, using option mids) path from 09:15:00.
- *Prediction if "the open is noisy because options open cold":* the options-implied forward should start dislocated from the futures price and converge, with convergence time measurable in seconds-to-minutes, and the dislocation should be larger on larger-gap days and on days with wider option spreads.
- *Prediction if "the open is noisy because information is arriving":* both should move together from the first tick, with no systematic one-way convergence.
- **Falsified if:** no systematic convergence direction is detectable. This test is clean, it discriminates between two mechanisms rather than testing one against nothing, and it uses precisely the structural asymmetry the brief identified. **[INF] I regard it as the highest-value test in this document.**

### E.3 Test set 3 — Opening inventory adjustment

**Test 3A — Composition (P3a): is early flow disproportionately closing flow?**
- *Compute:* `C_w` per §A.4 across `W_first`, `W_mid`, `W_rest` and matched later windows. Control for expiry proximity (`dte`) and for total volume.
- *Null:* `C_{W_first}` = `C` in later windows of equal volume.
- **Falsified if:** no elevation of closing share early. Also falsified in a subtler and more important way if the elevation exists but is **entirely explained by `dte`** — i.e. it is an expiry-cycle effect that happens to be visible in the morning, not an opening effect.
- *Key control that will be forgotten:* volume in `W_first` is high, and `C_w` is a ratio with volume in the denominator. Verify that the statistic is not mechanically biased by the volume profile by computing it on volume-matched sub-windows.

**Test 3B — Distortion (P3b): does the inventory component of early price mean-revert?**
- *Compute:* `D_{W_first}` (delta-weighted net closing flow) and regress `W_first` futures return on it. Then — the discriminating step — regress the `W_mid` and `W_rest` returns on the *same* `D_{W_first}`.
- *Prediction if inventory:* positive contemporaneous coefficient, **negative** subsequent coefficient (partial reversal). This is exactly Muravyev's inventory-vs-information decomposition logic ([JF 2016](https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12380)) transplanted to a time-of-day setting: inventory-driven price impact reverts, information-driven impact does not.
- *Prediction if information:* positive contemporaneous, ~zero subsequent.
- **Falsified if:** the subsequent coefficient is zero or positive. That would say early option flow carries information, not inventory — which is a perfectly respectable finding and directly contradicts claim #3.
- *Hard part, stated honestly:* `D_w` requires signing the closing party (long-closer vs short-closer). You cannot observe this. Proxies: trade-side classification from footprint on the option (if your footprint covers options, not just futures); the relation between ΔOI sign and aggressive-side volume; the IV response (a long-closer selling to close pushes IV down, a short-closer buying to close pushes IV up — so the **sign of ΔIV conditional on ΔOI < 0** is your best available signing instrument). Document the proxy's error rate or the test is uninterpretable. See §F.5.

**Test 3C — The futures-hedge prediction from §D.4.**
- *Compute:* early futures aggressive-flow imbalance (footprint delta on NIFTY futures, `W_first`). Regress on: overnight gap; prior-session aggregate ATM-region OI; and their interaction. Separately compute contemporaneous option-chain ΔOI.
- *Prediction:* futures flow imbalance loads on `gap × prior OI` **while** option ΔOI in the same window does *not* — the hedge lands in futures, the option position is unchanged.
- **Falsified if:** futures flow imbalance shows no dependence on the gap-×-positioning interaction, or if option ΔOI moves one-for-one with it (which would mean the adjustment is happening in options, contradicting §D.4).
- *This is the cleanest available test of "forced hedging flow exists at the NSE open" and it does not require signing anybody's book.*

**Test 3D — OI-share vs volume-share.**
- *Compute:* `W_first` share of session |ΔOI| vs `W_first` share of session volume, per regime, per `dte`.
- *Null:* equal shares.
- **Falsified if:** shares are equal. **Uninterpretable without 3A:** an excess |ΔOI| share is consistent with both heavy closing *and* heavy opening. Only the signed decomposition distinguishes them. Report 3D only alongside 3A.

### E.4 Tests that cannot be run with this data — say so rather than approximating

- **Anything about intent.** No test in §E can distinguish manipulation from risk management. Do not present P1c as a manipulation detector.
- **Participant identity.** NSE publishes participant-wise (client/DII/FII/pro) OI **end-of-day only**; intraday positioning by category is not disclosed ([NSE OI data](https://www.nseindia.com/market-data/oi-spurts)). Every intraday statement about "who" is inference.
- **Dealer vs customer sign on any open contract.** Not observable. Therefore aggregate gamma sign is not observable. Therefore any GEX-style construct is a model, not a measurement (§B.6).
- **Actual stop-order locations.** Untriggered stops are not in the depth feed (§1.4). Osler's result exists because she had the dealer's order blotter; you do not have the exchange's.
- **Causality of any kind**, absent an instrument or a natural experiment. You do, however, have four natural experiments sitting in front of you: 1 Sep 2025 (expiry day change), 8 Dec 2025 (futures pre-open introduced), 3 Aug 2026 (CAS), 7 Sep 2026 (pre-open revision). **[INF]** The 8 Dec 2025 event is a near-ideal difference-in-differences: futures gained an auction, options did not. If "the open is noisy because there is no auction" is true, futures-side opening noise should have dropped discontinuously on 8 Dec 2025 while options-side noise did not. That is the best causal identification available to you and it is free.

---

## F. Failure modes and false positives

Concrete, in rough order of how much damage they do.

### F.1 The reference price is not one thing

`P_ref` can be: the 09:15 futures auction price (R2/R3 only), the first traded futures price, the first quoted mid, the previous day's settlement, the previous day's last trade, or — post-CAS — the previous day's *auction-determined* close, which since 3 Aug 2026 is computed by a different mechanism than before. These differ by amounts that are meaningful relative to θ·σ_d for small θ. **A "trap" measured against the first trade and a "trap" measured against the auction price are different events.** Worse, in R0/R1 the first trade could itself be a freak trade: on 5 July 2021 a manual buy order in NIFTY near-month futures **in the first few seconds after the open** executed far from prevailing price, inside the operating range ([Business Standard](https://www.business-standard.com/amp/article/markets/nse-clarifies-on-nifty-futures-freak-trade-seeks-explanation-from-broker-121070601368_1.html)). One such print sets `P_ref`, manufactures a large "first move", and manufactures its "reversal".
*Mitigation:* define `P_ref` once, per regime, with an explicit rule; report the whole analysis under at least two definitions; exclude nothing by hand.

### F.2 Not normalising by the time-of-day variance profile

The U-shape is established on NSE specifically ([NIFTY futures](https://mpra.ub.uni-muenchen.de/89689/), [NSE liquidity](https://www.sciencedirect.com/science/article/abs/pii/S1049007813000596)). A fixed point-threshold for "a move" is a *much smaller* threshold in volatility units at 09:20 than at 12:20. Every phenomenon in this document will appear stronger in the morning for that reason alone. **This is not a subtle bias; it is large enough to produce the entire effect.**
*Mitigation:* thresholds in σ units, with σ estimated out-of-sample and time-of-day-profiled.

### F.3 Threshold mining across (θ, ρ, H, k, m, level-type, regime, dte)

The definitions in §A contain at minimum eight free parameters. A modest grid is thousands of hypotheses. Park & Irwin's survey of technical-analysis research identifies data snooping and ex-post rule selection as *the* reason 56 of 95 positive studies cannot be trusted ([Journal of Economic Surveys](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1467-6419.2007.00519.x)). The formal machinery for correcting it exists: Bailey & López de Prado's Deflated Sharpe Ratio ([SSRN](https://papers.ssrn.com/sol3/Delivery.cfm/SSRN_ID2460551_code87814.pdf?abstractid=2460551)), the Probability of Backtest Overfitting, Harvey & Liu's multiple-testing framework ([overview](https://rss.onlinelibrary.wiley.com/doi/10.1111/1740-9713.01588)).
*Mitigation:* pre-register the grid; count every variant; correct across the full count, not across the subset you liked; hold out regimes.

### F.4 Regime pooling

Four structural regimes in 12 months (§1.1). Pooling R0–R3 measures an average over four market designs and will produce a stable-looking number that describes none of them. Worse, the regime boundaries correlate with calendar time, so any drifting variable (volatility level, retail participation — which SEBI reports fell ~18% in FY26) will masquerade as a regime effect and vice versa.
*Mitigation:* regime-split always; report per-regime n; refuse to report a pooled number even when a regime is underpowered.

### F.5 OI decomposition without signing — the fatal one for claim 3

ΔOI tells you contracts were created or destroyed. It does **not** tell you whether the closer was long or short, and therefore does not tell you the sign of the delta being removed from the market. A session where longs close and a session where shorts close produce the same ΔOI and *opposite* hedging flow. Every "OI unwinding = bearish/bullish" claim in circulation silently assumes a sign.
*Mitigation:* use ΔIV conditional on ΔOI < 0 as a signing instrument, validate it on a subsample where the sign is unambiguous (e.g. deep ITM series where one side dominates), publish the estimated misclassification rate, and propagate that rate into the confidence interval. If you cannot estimate the misclassification rate, **report claim 3's price-distortion half as untested**, not as weakly supported.

### F.6 OI timing artefacts

If your feed's OI updates on a coarse grid (§E.0.1), a 10-second "OI burst at 09:15:30" may be an artefact of the first grid update after the open dumping the accumulated change of the prior interval. This will make early OI change look explosive in exactly the window under study. Reporting on NSE OI latency is inconsistent across sources; resolve it empirically.
*Mitigation:* the three validation checks in §E.0.1, run and documented before any OI test.

### F.7 Freak trades and stale option quotes

Options open cold with no quoting obligation. Early option prints include executions far from fair value — the entire reason NSE removed SL-M orders from options in Sep 2021 ([Zerodha](https://zerodha.com/marketintel/bulletin/305785/stop-loss-market-sl-m-orders-blocked-for-index-options)) — and documented cases run to multiples of fair value ([Moneylife explainer](https://www.moneylife.in/article/explainer-freak-trades-in-the-nse-derivatives-segment-and-how-to-avoid-them/64930.html)). A single such print corrupts LTP-based IV, corrupts greeks computed from LTP, and can corrupt a strike's contribution to any aggregate.
*Mitigation:* compute IV and greeks from mids with a no-arbitrage filter (monotonicity in strike, convexity, put-call parity bound against the futures), and flag rather than silently drop violations — the *rate* of violations in `W_first` versus later is itself a finding about how cold the open is.

### F.8 Survivorship and selection inside your own dataset

Levels that "worked" are the ones you remember constructing. If any part of the level set L was chosen because it looked good on charts you have already seen, L is contaminated and no correction fixes it.
*Mitigation:* L defined by rule, fixed before looking, including the ugly members (yesterday's VWAP, the 3rd-prior swing) that you expect to fail. If every member of L is a level you already believe in, the test is circular.

### F.9 Confusing "reversal happened" with "reversal was predictable"

The retracement is only observable after the extreme. Any statistic computed from the extreme — "the average trap retraced 130% of the initial move" — is conditioned on an unobservable-at-the-time quantity and cannot be interpreted as a property of the decision problem. This is the single most common error in practitioner presentation of claim #2 and it is *structural*: the trap is defined by its outcome.
*Mitigation:* every statistic must be computable from information available at the decision time. If it requires knowing E, it is descriptive only, and must be labelled as such in the output, not just in the methodology section.

### F.10 The asymmetric-attention trap in reviewing your own results

Tests 1A–1D, 2A–2D, 3A–3D will produce a mix. The failure mode is to treat passes as findings and failures as "needs more work". Symmetry rule: **a failed test retires the hypothesis for that regime until new data arrives.** Write the retirement into the log with the same prominence as a pass. Given the standing house rules on kill conditions, this should be the easy part.

### F.11 Believing a mechanism because it is arithmetically true

"Short gamma must buy as price rises" is arithmetic and cannot be false. "Therefore the NSE open is driven by short-gamma hedging" does not follow, because the antecedent — that the marginal early participant is net short gamma — is unmeasured on NSE (§D.2, §B.6). Arithmetic truth of a mechanism is not evidence of its empirical relevance. This is how the GEX industry mistakes a model for a measurement, and it is the easiest error to make while feeling rigorous.

---

## G. Verdict

Confidence is stated as my subjective credence that the phenomenon, **as operationally defined in §A**, is detectable in NSE index-derivative data at a level that survives §F.

### G.1 Liquidity-pool targeting / stop hunting

| Sub-claim | Verdict | Confidence |
|---|---|---|
| **P1a** Resting orders cluster at identifiable prices | **Supported** (round numbers strongly; other level types unestablished) | High for round numbers (~0.85); low-moderate for prior-day high/low and swing pivots (~0.35) |
| **P1b** Price is attracted to those levels beyond what volatility implies | **Untested / weakly supported by analogy only** | ~0.3 that it survives the placebo-level null |
| **P1c** The movement is deliberate | **Unsupported, and untestable with this data** | <0.15 that it is a material driver at the NSE open; ~0.0 that you could demonstrate it if it were |
| **Cascade** Traversal of a stop cluster amplifies the subsequent move | **Partially supported** — strong published prior in FX (Osler), mechanism intact in NSE futures, **broken in NSE options** by the SL-M removal | ~0.55 in futures; ~0.2 in options |

**Reasoning.** Osler (2003, 2005) is the only strong evidence and it is FX dealer-order-blotter evidence about *consequence*, not intent. Round-number clustering is independently replicated including on NSE. Everything beyond round numbers is unevidenced. The strong form asks you to believe that the most liquid derivative on earth is routinely manipulated every morning — when the actual manipulation literature, built on *prosecuted cases* with order-level data, locates manipulation in illiquid securities, around expiry, in auctions. The claim is not just unproven; the published evidence points at a different kind of security and a different mechanism. And the NSE-specific detail that options stops are limit orders since Sep 2021 removes the cascade engine from the instrument the desk cares most about.

**The version worth keeping:** liquidity concentrates at identifiable prices, some of it is positive-feedback, and traversals of those prices should therefore be locally more violent. That is P1a + cascade, it requires no intent, and tests 1A and 1D can kill it cleanly.

### G.2 The opening trap

**Verdict: partially supported as a statistical tendency in *other* markets; unsupported as stated for NSE index derivatives; measurable and worth measuring.**
**Confidence that a trap effect survives the correct null at NSE, beyond what elevated opening volatility explains: ~0.3.**

**For.** Stoll & Whaley (1990) find a genuine transitory component in opening prices via the open-to-open/close-to-close variance ratio. Berkman et al. (2012) find opening prices systematically inflated and subsequently reversed, with an identified mechanism (retail attention). Lou-Polk-Skouras and Bogousslavsky establish a robust overnight/intraday seam with opposing signs and identified clienteles. NSE's own structure gives an unusually strong reason for early prices to be noisy: **options open with no auction, no reference price, and no quoting obligation.**

**Against, and it is heavier than the "for".**
1. **A published, same-instrument-class result points the other way.** Gao-Han-Li-Zhou (JFE 2018) find the first half-hour return *positively* predicts the last half-hour in SPY and ten other liquid ETFs. Opening-range-breakout work also finds continuation, not reversal. The literature does not agree that the first move is a trap; a meaningful part of it says the opposite.
2. **The claim is defined by its outcome.** Retracement is only measurable after the extreme (§F.9). This is not a fixable inconvenience; it is what makes the claim feel true to everyone who looks at charts.
3. **Elevated opening volatility mechanically manufactures the effect.** With variance highest at the open and a mean near zero, small early excursions round-trip frequently in a process with no trap in it at all. The trap-rate-vs-θ curve (§E.2A) is the test that separates these and I expect it to show the effect concentrated at small θ.
4. **The supporting equity evidence does not transfer cleanly.** Berkman et al. is a cross-sectional, retail-attention, single-stock result. NIFTY is an index future with institutional and algorithmic participation; the attention mechanism that drives their finding has no obvious index analogue.
5. **Survivorship.** With ~87.7% of Indian individual derivative traders net-loss-making, the population producing "the open trapped me" reports is overwhelmingly a population that lost, and the narrative is exculpatory (§C.6).

**What would move me:** the E.2D convergence test showing options-implied forward systematically dislocated-then-converging at 09:15, plus a trap-rate excess that *grows* with θ, plus the 8 Dec 2025 discontinuity showing futures-side opening noise fell when the auction arrived. Any two of those three and I would move to "supported, with an identified mechanism".

### G.3 Opening inventory adjustment

**Verdict: partially supported, and the best-founded of the three. The composition half is close to structurally guaranteed; the price-distortion half is genuinely untested and the data may not be sufficient to test it.**
**Confidence: composition (P3a) ~0.7. Price distortion (P3b) as a *detectable* effect ~0.4, and lower (~0.25) that you can establish it cleanly given the OI-signing problem (§F.5).**

**For.**
- Muravyev (2016, JF) is the load-bearing citation and it is strong: in option price impact, the **inventory component exceeds the information component**, and inventory-driven order imbalance has larger predictive power for option returns than standard predictors. That is claim #3's mechanism, peer-reviewed, in options.
- Gârleanu-Pedersen-Poteshman (RFS 2009) establishes with holdings data that dealers cannot hedge perfectly and carry structurally short index-option inventory, so demand pressure moves prices — the precondition for inventory to matter at all.
- Bollen & Whaley (JF 2004) shows net buying pressure moves implied vols and that the resulting apparent edge is a hedging-cost phenomenon.
- Ni-Pearson-Poteshman (JFE 2005) demonstrates that hedge rebalancing moves the *underlying*, not merely option prices — with a measured magnitude.
- **NSE regulatory structure independently forces it:** delta-based FutEq OI limits with **random intraday snapshots** from 1 Apr 2025, upfront premium collection, and a Tuesday weekly cycle create participants who must adjust at the open regardless of view.
- The overnight gap mechanically changes every option book's delta before anyone trades. That is not a theory; it is the definition of delta.

**Against.**
1. **None of the supporting literature is a time-of-day study.** Muravyev's decomposition is not about the first 30 minutes. The inference "inventory dominates option price impact" → "inventory dominates the opening 30 minutes" is unsupported and is yours to establish.
2. **The measurement problem is severe and may be decisive.** ΔOI is unsigned (§F.5). Without a validated signing instrument, P3b's core statistic `D_w` has unknown error, and an unknown-error regressor produces an uninterpretable coefficient. I would rather you report "untested" than report a number built on an unvalidated proxy.
3. **Confound with expiry.** On a Tuesday weekly cycle, `dte` moves with the calendar and so does early closing activity. An "opening effect" that is really a "Monday-and-Tuesday effect" is easy to produce and hard to notice.
4. **The prediction is not unique to the hypothesis.** Elevated early closing flow is also what you would see if participants simply prefer to act early for liquidity reasons (Admati-Pfleiderer clustering), with no forcing at all. Test 3A alone cannot distinguish forced from merely-early. Test 3C can, partially, because a *hedge* has a sign determined by the gap while a *preference* does not.
5. **"Distorts OI" needs care.** Early OI change reflecting position closure is not a distortion of OI; it is OI doing its job. The distortion claim is really about *inference* — that reading early OI as new positioning is wrong. That is a claim about analysts, not about the market, and it is almost certainly true and almost certainly not interesting.

**What would move me to "supported":** test 3C passing — early futures flow imbalance loading on the gap-×-prior-positioning interaction while option ΔOI does not — because that is a hedging-specific prediction that no competing explanation makes, and it does not require signing anyone's OI.

### G.4 One-line summary of the three

- **Stop hunting:** the weak form is real and boring; the strong form is unevidenced and, with your data, unprovable. Test the weak form, drop the word "hunting".
- **Opening trap:** the literature is genuinely split, a major peer-reviewed result points the *opposite* way, the claim is defined by hindsight, and elevated opening volatility manufactures it for free. Treat it as unproven and make the trap-rate-vs-θ curve the decider.
- **Opening inventory adjustment:** the best-supported of the three by a wide margin, resting on Muravyev and on NSE's own delta-based limits regime; the bottleneck is not the theory, it is that you cannot sign open interest.

### G.5 If only one thing gets built

**[INF]** Test 2D (options-implied forward vs futures convergence in the first 60 seconds) and Test 3C (futures flow imbalance on gap × prior positioning). Both exploit NSE structure that no US study can exploit, both discriminate between two competing mechanisms rather than testing one against nothing, and neither requires signing open interest or observing intent.

---

## H. Sources

### Peer-reviewed — microstructure of the open and intraday patterns
- Wood, McInish & Ord (1985), intraday return/volume patterns — context via [Ahn, Bae & Chan, *Intraday patterns of spread and depth in a market without market makers*, Pacific-Basin Finance Journal](https://www.sciencedirect.com/science/article/abs/pii/S0927538X99000232)
- Admati & Pfleiderer (1988), *A Theory of Intraday Patterns* — discussed in [Ahn et al.](https://www.sciencedirect.com/science/article/abs/pii/S0927538X99000232)
- Stoll & Whaley (1990), *Stock Market Structure and Volatility*, RFS 3(1) — [JSTOR](https://www.jstor.org/stable/2961956) · [EconPapers](https://econpapers.repec.org/article/ouprfinst/v_3a3_3ay_3a1990_3ai_3a1_3ap_3a37-71.htm)
- Biais, Hillion & Spatt (1999), *Price Discovery and Learning during the Preopening Period in the Paris Bourse*, JPE 107 — [JPE](https://www.journals.uchicago.edu/doi/abs/10.1086/250095)
- Gao, Han, Li & Zhou (2018), *Market intraday momentum*, JFE — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X18301351) · [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2440866)
- Lou, Polk & Skouras (2019), *A tug of war*, JFE 134 — [PDF](https://personal.lse.ac.uk/polk/research/TugOfWar.pdf) · [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X19300650)
- Berkman, Koch, Tuttle & Zhang (2012), *Paying Attention*, JFQA — [Cambridge](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/abs/paying-attention-overnight-returns-and-the-hidden-cost-of-buying-at-the-open/F9AAD159B512C651F09D5D52011D88E0) · [SSRN](https://ssrn.com/abstract=1625495)
- Bogousslavsky (2021), *The cross-section of intraday and overnight returns*, JFE 141 — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X21000854) · [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2869624)

### Peer-reviewed — India / NSE specific
- [*Intraday liquidity patterns in Indian stock market*, Emerging Markets Review](https://www.sciencedirect.com/science/article/abs/pii/S1049007813000596) · [PDF](https://www.monash.edu/__data/assets/pdf_file/0008/925811/intraday_liquidity_patterns_in_indian_stock_market.pdf)
- [*A Temporal Analysis of Intraday Volatility of Nifty Futures on the NSE* (MPRA)](https://mpra.ub.uni-muenchen.de/89689/)
- Sampath & Gopalaswamy, [*Do Intraday Volatility Patterns Follow a 'U' Curve? Evidence from the Indian Market*](https://papers.ssrn.com/sol3/Delivery.cfm/SSRN_ID2255391_code551806.pdf?abstractid=2255391&mirid=1) · [*Intraday Variability and Trading Volume: Evidence from NSE*](https://journals.sagepub.com/doi/abs/10.1177/0972652720930586)
- [*Price and trade size clustering: evidence from the National Stock Exchange of India*, Journal of Asian Economics](https://www.sciencedirect.com/science/article/abs/pii/S1062976916301557)

### Peer-reviewed — options, inventory and hedging
- Muravyev (2016), *Order Flow and Expected Option Returns*, JF 71(2) — [Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/jofi.12380) · [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1963865) · [Internet Appendix](https://www.dmurav.com/Internet%20Appendix%20to%20Order%20Flow%20and%20Option%20Returns.pdf)
- Muravyev & Pearson (2020), *Options Trading Costs Are Lower than You Think*, RFS 33(11) — [OUP](https://academic.oup.com/rfs/article-abstract/33/11/4973/5732665) · [SSRN](https://dx.doi.org/10.2139/ssrn.2580548)
- Gârleanu, Pedersen & Poteshman (2009), *Demand-Based Option Pricing*, RFS — [NBER](https://www.nber.org/papers/w11843) · [PDF](https://nbgarleanu.github.io/DBOP.pdf)
- Bollen & Whaley (2004), *Does Net Buying Pressure Affect the Shape of Implied Volatility Functions?*, JF 59 — [Wiley](https://onlinelibrary.wiley.com/doi/10.1111/j.1540-6261.2004.00647.x) · [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=319261)
- Ni, Pearson & Poteshman (2005), *Stock price clustering on option expiration dates*, JFE — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304405X05000577) · [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=519044)
- Pearson, Poteshman & White, *Does Option Trading Have a Pervasive Impact on Underlying Stock Prices?* — [PDF](https://www.ou.edu/dam/price/Finance/CFS/paper/pdf/pearsonPoteshmanWhite.pdf)

### Peer-reviewed — clustering, levels, manipulation
- Osler (2003), *Currency Orders and Exchange Rate Dynamics*, JF — [PDF](http://technicalanalysis.org.uk/bar-charts/Osle02.pdf)
- Osler (2005), *Stop-loss orders and price cascades in currency markets*, JIMF 24(2) — [NY Fed SR150](https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf) · [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0261560604001147)
- Osler (2000), *Support for Resistance*, FRBNY Economic Policy Review 6(2) — [FRBNY](https://www.newyorkfed.org/research/epr/00v06n2/0007osle.html)
- Bhattacharya, Holden & Jacobsen (2012), *Penny Wise, Dollar Foolish*, Management Science 58(2) — [INFORMS](https://pubsonline.informs.org/doi/10.1287/mnsc.1110.1364) · [PDF](https://host.kelley.iu.edu/cholden/Bhattacharya%20Holden%20and%20Jacobsen%20(2012).pdf)
- Ahn, Cai & Cheung, *Price clustering on the limit-order book*, JFM — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1386418105000273)
- Cho, Russell, Tiao & Tsay (2003), *The magnet effect of price limits*, JEF 10(1) — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0927539802000245)
- Duong, Foley, Kalev & Lim (2025), *Identifying and characterizing opening auction manipulation*, JFM 36 — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1386418125000710) · [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4247373)
- Comerton-Forde & Putniņš (2011), *Measuring closing price manipulation*, JFI — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1009001); and *Stock Price Manipulation: Prevalence and Determinants*, RoF 2014 — [SSRN](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1243042)
- Hauser, Kedar-Levy & Milo (2022), *Price discovery during parallel stocks and options preopening*, JFM — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S1386418122000015)
- Brunnermeier & Pedersen (2005), *Predatory Trading*, JF 60(4) — [PDF](https://pages.stern.nyu.edu/~lpederse/papers/predatory_trading.pdf) · [NBER](https://www.nber.org/papers/w10755)
- Park & Irwin (2007), *What do we know about the profitability of technical analysis?*, JES 21(4) — [Wiley](https://onlinelibrary.wiley.com/doi/abs/10.1111/j.1467-6419.2007.00519.x)

### Working papers
- *Where does gamma hedge drive the intraday market move?* (AFA 2024) — [AFA](https://afajof.org/management/viewp.php?n=129472)
- Park & Zhao, *Inelastic Hedging Demand and Intraday Momentum* — [NFA](https://portal.northernfinanceassociation.org/viewp.php?n=2240183764)
- Doshi & Pederzoli, *Risky Intraday Order Flow and Option Liquidity* — [PDF](https://paolapederzoli.com/wp-content/uploads/2025/07/risky_order_flow_jfqa.pdf)
- Stoikov & Sağlam, *Option market making under inventory risk* — [PDF](https://people.orie.cornell.edu/sfs33/StoikovSaglam.pdf)
- Baltussen, Da & Soebhag, *End-of-Day Reversal* — [PDF](https://www3.nd.edu/~zda/EOD.pdf)
- Todorov & Zhang, *Intraday volatility patterns from short-dated options*, J. Econometrics — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0304407624000782) · [PDF](https://www.kellogg.northwestern.edu/faculty/todorov/htm/papers/odp.pdf)
- Hasanhodzic, Lo & Viola, *Is It Real, or Is It Randomized?* — [arXiv](https://arxiv.org/abs/1002.4592)
- Bailey & López de Prado, *The Deflated Sharpe Ratio* — [SSRN](https://papers.ssrn.com/sol3/Delivery.cfm/SSRN_ID2460551_code87814.pdf?abstractid=2460551); Bailey et al., [*How backtest overfitting in finance leads to false discoveries*, Significance](https://rss.onlinelibrary.wiley.com/doi/10.1111/1740-9713.01588)
- Zarattini & Aziz, [SSRN 4416622](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4416622); Zarattini, Barbon & Aziz, [SSRN 4729284](https://dx.doi.org/10.2139/ssrn.4729284); independent replication — [GitHub](https://github.com/giovannibrusco/zarattini-2023-orb-qqq)

### Regulatory / exchange
- SEBI, [*Profitability of Individual Traders in the Equity Derivatives Segment (FY25–FY26)*](https://www.sebi.gov.in/reports-and-statistics/research/aug-2026/study-profitability-of-individual-traders-in-the-equity-derivatives-segment-fy25-fy26-_103835.html)
- NSE, [Equity Derivatives Pre-Open Session](https://www.nseindia.com/static/products-services/equity-derivatives-pre-open-session) · [Equity Market Pre-Open](https://www.nseindia.com/static/products-services/equity-market-pre-open) · [Closing Auction Session](https://www.nseindia.com/static/products-services/closing-auction-session) · [Liquidity Enhancement Scheme](https://www.nseindia.com/static/market-data/liquidity-enhancement-scheme) · [OI Spurts](https://www.nseindia.com/market-data/oi-spurts)
- NSE Clearing, [Recent changes in Equity Derivative segment: position limits, limit monitoring, ban period](https://www.nseclearing.in/sites/default/files/2025-10/Recent%20changes%20in%20Equity%20Derivative%20segment%20focusing%20on%20position%20limits%2C%20Limit%20Monitoring%2C%20and%20Securities%20in%20Ban%20Period.pdf)

### Secondary reporting of regulatory/exchange facts — verify before relying on
- [Zerodha — NSE introduces pre-open for index and stock futures](https://zerodha.com/z-connect/updates/nse-introduces-pre-open-session-for-index-and-stock-futures) · [SEBI's new rules for index derivatives](https://zerodha.com/z-connect/business-updates/sebis-new-rules-for-index-derivatives-heres-whats-changing) · [SL-M blocked for index options](https://zerodha.com/marketintel/bulletin/305785/stop-loss-market-sl-m-orders-blocked-for-index-options) · [Closing Auction Session FAQ](https://support.zerodha.com/category/trading-and-markets/trading-faqs/general/articles/closing-auction-session)
- [Business Standard — NSE to commence pre-opening session in F&O from Dec 08](https://www.business-standard.com/amp/markets/capital-market-news/nse-to-commence-pre-opening-session-in-f-o-segment-from-december-08-125110400728_1.html) · [NSE clarifies on Nifty Futures freak trade](https://www.business-standard.com/amp/article/markets/nse-clarifies-on-nifty-futures-freak-trade-seeks-explanation-from-broker-121070601368_1.html)
- [5paisa — NSE revises pre-open session rules from 7 Sep 2026](https://www.5paisa.com/blog/nse-pre-open-session-rules) · [IndMoney](https://www.indmoney.com/blog/stocks/nse-pre-open-session-rules-changes)
- [Ventura — NSE/BSE expiry day changes](https://www.venturasecurities.com/blog/changes-in-expiry-nse-and-bse/) · [ICICI Direct — revised expiry days](https://www.icicidirect.com/futures-and-options/articles/revised-expiry-days-for-nse-futures-and-options)
- [ICICI Direct — intraday monitoring of position limits](https://www.icicidirect.com/futures-and-options/articles/intraday-monitoring-of-position-limits-for-index-derivatives-a-new-sebi-initiative) · [ICICI Direct — FutEq OI framework](https://www.icicidirect.com/futures-and-options/articles/sebi-on-enhancing-trading-convenience-and-strengthening-risk-monitoring-in-equity-derivatives) · [Kotak Neo — delta-based OI](https://www.kotakneo.com/bulletins/sebi-new-f-o-rules-explained-delta-based-oi-new-mwpl-what-it-means-for-your-trading/)
- [Moneylife — freak trades explainer](https://www.moneylife.in/article/explainer-freak-trades-in-the-nse-derivatives-segment-and-how-to-avoid-them/64930.html)

### Practitioner sources — listed for identification, NOT as evidence
- [The Inner Circle Traders — Power of 3](https://www.theinnercircletraders.com/ict-power-of-3/) · [Judas Swing](https://www.theinnercircletraders.com/ict-judas-swing/) · [LuxAlgo — Judas Swing](https://www.luxalgo.com/library/concept/judas-swing/) · [GrandAlgo](https://grandalgo.com/blog/ict-judas-swing-explained)
- [SpotGamma — Gamma Exposure](https://spotgamma.com/gamma-exposure-gex/) · [MenthorQ — dealer hedging](https://menthorq.com/guide/gamma-and-dealer-hedging/)
- [MarketNetra — hourly NIFTY options claims](https://marketnetra.in/blog/best-time-trade-nifty-options-hourly-data) (unsourced numeric claims; do not cite)
