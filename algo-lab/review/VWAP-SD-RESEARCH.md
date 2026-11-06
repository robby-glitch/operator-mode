# How traders use intraday VWAP and its standard-deviation bands — research note (Sat 7 Nov 2026)

Her words: "research how trader use intraday vwap standard deviation stratergy".

What this is: what practitioners say they do with session VWAP and its ±σ bands, rule by rule, and what has actually been measured. Sources are practitioner playbooks (ES/NQ prop traders, Tradezella, LuxAlgo, TradingView strategy scripts, Indian broker and AlgoTest material, Brian Shannon's anchored-VWAP work) and the few measured studies. Every claim is marked **[measured]** (a test with numbers and a stated sample) or **[claimed]** (no measurement found). No number here is from our own record; §7 says where our record agrees or disagrees.

---

## 0. The bands themselves

- **VWAP** = Σ(price × volume) ÷ Σ volume from the session open (the "anchor"). Price is usually (high + low + close)/3; some platforms use the close.
- **The bands** = VWAP ± k·σ, where σ is the **volume-weighted** standard deviation of price around the running VWAP since the anchor. k = 1, 2, 3 is the common set; some desks also plot 0.5 or 2.5. There is **no standard**: Sierra Chart, TradingView, TrendSpider and NinjaTrader bands differ (price source, weighting, bar size), so the same day gives different bands on different platforms **[measured, documentation]**.
- **"1σ holds 68 %, 2σ holds 95 %"** is quoted everywhere and is a normal-distribution figure, not a measurement of prices. Intraday prices are not normal around VWAP; the ES/NQ guides that are careful say "a volatility ruler, not odds" **[claimed]**.
- **Early session:** with few bars the σ estimate is unstable; bands flare or pinch for the first 15–30 minutes. Every careful source says do not fade bands in the first half hour **[claimed, universal]**.
- **Bar size:** bands computed on 1-minute bars differ from 3- or 5-minute bands (Sierra Chart says so). Her Kite 3-minute bands are 2–8 % narrower than the tool's 1-minute bands (our §1c).
- **Percent bands** (VWAP ± p %) exist to avoid the early-session problem; rarely used on indices.

---

## 1. The seven uses

### A. Fade the outer band back to VWAP ("deviation scalp", "exhaustion fade")

The most common retail use, and the one with the worst evidence.

| | as practitioners state it |
|---|---|
| Trigger | price reaches ±2σ (scalp) or ±3σ (exhaustion); some use the first touch only |
| Confirmation | a reversal candle at the band (hammer, shooting star, engulfing, pin bar with wick > 2× body); **volume declining** into the extension (scalp) or a **volume spike** on the extension candle (exhaustion, 5× session average is quoted); footprint absorption or delta divergence on ES/NQ; RSI divergence |
| Entry | the close of the reversal candle, or the next bar's open |
| Stop | just beyond the band (0.1–0.15 % past 2σ) or 1 ATR beyond the trigger bar's extreme; **reaching 3σ invalidates a 2σ fade** |
| Target | ±1σ first (1–1.5 R), then VWAP (2–3 R); on exhaustion fades scale out in thirds at 2σ, 1σ, VWAP |
| Regime | **only on balanced / rotational days**; never on a trend day; never against a macro catalyst or a multi-day breakout |
| Time | avoid the first 30 minutes; ES desks wait for the first RTH hour's profile; quoted best windows 10:00–11:30 and 13:30–14:30 ET |
| Failure | the band walk: price rides ±2σ to ±3σ for hours and never returns; the fade is the single largest loss source named by every source |

Evidence: Tradezella quotes 60–70 % wins for the scalp and 35–45 % for the exhaustion fade, unsourced **[claimed]**. crosstrade quotes 55–65 % with filters, "closer to 45 %" without, no sample **[claimed]**. A 10-year DAX test of a plain 2σ close-and-fade (15-min, 30-pt target / 50-pt stop) lost, profit factor 0.64 **[measured]**. A 5.8-million-parameter study on ETFs and large caps found fading band extensions is the only VWAP use with a positive edge, +0.89 pp on the short side and +0.26 pp long, in-sample, strongest on 4-hour bars and near zero on 15- and 30-minute bars **[measured, in-sample]**.

### B. Buy the pullback to VWAP or the ±1σ band in a trend ("VWAP bounce", "the trend's home")

The use prop desks rate highest.

| | as practitioners state it |
|---|---|
| Context | price has held one side of VWAP for 30–60 minutes and VWAP slopes that way; or price opened beyond +1σ and stayed there |
| Trigger | a pullback that touches VWAP (within 0.1 %) or the +1σ band, with **pullback volume below the prior push's volume** |
| Entry | the first 5-minute (or 1-minute) close back away from VWAP in the trend's direction; or a break of that candle's high |
| Stop | below the bounce candle's low, or 0.2 % below VWAP, whichever is tighter; ES desks: beyond the rejection wick |
| Target | the prior swing high (1.5–2 R), then +1σ; trail the rest on 5-minute lows or the +1σ band; on strong trend days +2σ |
| Regime | trend days only; skip when price keeps crossing VWAP |
| Time | 10:00–14:00 ET; not the first 15 minutes |
| Failure | the pullback becomes the reversal; the entry is late on a fast trend because price never returns to VWAP |

The **band walk** is the hold rule that goes with it: once price closes repeatedly beyond +1σ, stop fading and buy pullbacks toward the 1σ band; exit when a close comes back inside 1σ (or through VWAP). Evidence: Tradezella quotes 55–65 % for the bounce "from backtests on liquid large caps", no data shown **[claimed]**. No published test of the pullback rule itself was found; the only NIFTY/BANKNIFTY VWAP test (15-min bars, 2011–19, bias from the prior day's VWAP, touch-and-close entries) was profitable on NIFTY before costs and not after, and lost on BANKNIFTY **[measured, blog]**.

### C. VWAP reclaim / flip / cross-and-retest

| | as practitioners state it |
|---|---|
| Context | price has been below VWAP for 15+ minutes (reclaim), or crossing it in a range (cross-and-retest) |
| Trigger | a strong candle closes above VWAP on above-average volume with its body at least half above the line; or a 5-minute close clearly through VWAP on above-average volume |
| Entry | the first pullback that holds above VWAP (the retest), not the cross itself; skip if the next candle closes back below |
| Stop | 0.15 % below VWAP or below the reclaim candle's low; cross-and-retest: beyond the retest extreme on the other side |
| Target | the morning high / prior resistance (2–3 R); opening-range or prior-day levels; at least 1.5 : 1 |
| Failure | the failed reclaim: repeated crosses in chop. Traders turn the failure into the opposite trade ("failed break = reversal") |

SMB Capital's intraday scalping names a "VWAP flip" setup; its rules are not public. Evidence: the 5.8-million-test study found **zero** significant results for VWAP crossover strategies across 74,800 tests **[measured]**. The NIFTY/BANKNIFTY touch-and-close test above is this family and failed after costs **[measured, blog]**.

### D. Band breakout after compression (continuation)

| | as practitioners state it |
|---|---|
| Context | a long time near VWAP with narrowing bands |
| Trigger | a break and hold beyond ±1σ on a volume spike; price does not return to VWAP |
| Entry | the pullback to the ±1σ band |
| Stop | the other side of VWAP |
| Target | ±2σ, or the prior day's high/low |
| Failure | a break on below-average volume; price back through VWAP within 2–3 bars; new highs without delta confirmation (then it becomes a fade) |

Evidence: the 5.8-million-test study found band breakouts **reverse** rather than continue (long breakout −0.54 pp, short −0.30 pp) **[measured, in-sample]**; opening-range breakouts measured on QQQ (2016–23) were profitable at zero slippage and about zero on five index CFDs **[measured]**. Our own record: NIFTY ORB breakouts fade (research-findings §2).

### E. Anchored VWAP (Brian Shannon's method)

Instead of the session open, the VWAP is anchored where the market's memory starts: a swing high or low, a gap, an earnings or news bar, the week's or month's open, an IPO. The anchored VWAP is the average price of everyone who traded since that event, so it is where those holders are at break-even.

| | as Shannon and his followers state it |
|---|---|
| Reading | price above a rising AVWAP = the buyers since the anchor are in control; below = sellers; the AVWAP from a selloff high acts as resistance, from a rally low as support |
| Entry (pullback) | in a trend, buy the **first** pullback to a rising AVWAP that holds; one follower quotes "retrace no more than 38.2 % of the opening leg" |
| Entry (reclaim) | after a dip through the AVWAP, buy the reclaim, with relative volume 1.5× or more quoted by followers |
| Stop | below the pullback low or below the anchor's low |
| Target | the prior high; no fixed band target |
| Combination | several AVWAPs at once (today's open, yesterday's high, the week's open): price between two converging AVWAPs ("the pinch") is a decision point; agreement of AVWAPs = confluence |
| Caveat | the anchor is a judgement; after the fact any anchor can be made to fit |

Evidence: none measured. Followers quote a ">60 % hold rate", unsourced **[claimed]**. The 5.8-million-test study did not test anchored VWAP.

### F. VWAP as the trend's side and as a trailing stop

The one use with published, positive numbers.

- **Always-in on the VWAP side** (Zarattini & Aziz 2023): on QQQ 1-minute bars, long when price is above the session VWAP, short when below, flip on each cross, flat at the close. 2018–2023: +671 %, Sharpe 2.1, max drawdown 9.4 % against buy-and-hold +126 % / 0.7 / 37 %. About 83 % of trades lose; the winners are 5.5× the losers. The result assumes near-zero costs and no spread; the authors sell a trading product **[measured, vendor working paper]**.
- **VWAP as the stop on a momentum entry** (Zarattini, Aziz & Barbon 2024, SPY 2007–2024): enter on the half-hour when price is outside a "noise band" around the open; the long stop is the higher of the band and VWAP. The VWAP stop raised Sharpe from 0.61 to 1.24 and cut the worst day from −10.3 % to −3.6 %, with a 43 % daily hit rate and positive skew; the effect was not isolated from a tighter band stop **[measured, paper]**. The same rules on 33 futures averaged Sharpe 0.60.
- The 5.8-million-test study found **trend-following on VWAP side and slope was negative** on ETFs and large caps (−0.30 to −0.45 pp) **[measured, in-sample]** — the opposite of the QQQ result, which came from one strongly trending instrument in a trending period.

### G. Option-specific uses (India)

| use | the rule as stated | evidence |
|---|---|---|
| Option premium vs its own VWAP | buy the call or put when its premium closes above its VWAP (or VWAP − 1 % as a dip buy in AlgoTest's template); sell when it closes below VWAP + 1 % | AlgoTest shows a template and says it made money in Mar–Apr 2022 when the 9:20 straddle lost; no numbers in the text **[claimed]** |
| ATM straddle vs its VWAP (sellers) | plot VWAP on the combined CE+PE premium chart; short the straddle when a 1-minute candle of combined premium closes below its VWAP, exit on a close above; time exit before the close; expiry days favoured | documented as a demonstration, no results **[claimed]** |
| 9:20 straddle | sell the ATM straddle at 09:20 (five minutes after the open), stop per leg 20–50 %, exit 15:00–15:15; VWAP on the straddle chart is used as the re-entry / exit filter | marketing pages quote ₹ per lot per week differences between 09:15, 09:20 and 09:30 entries, no method **[claimed]** |
| Index VWAP for option direction | buy CE on a VWAP break-and-retest of NIFTY/BANKNIFTY; butterflies centred on VWAP when the index is 200+ points away | vendor blog, no evidence **[claimed]** |

A caveat every careful option trader states: on a flat day premium **decays**, so "premium below its VWAP" is the default state, not a signal; the rule only means something while the premium is moving against decay.

---

## 2. The regime rule everyone states first

Every source that has traded the bands says the same thing: **classify the day before touching a band.** Fades belong to balanced days, pullbacks to trend days, and the same band touch means the opposite trade on each. The filters practitioners use:

| filter | how it is used | note |
|---|---|---|
| VWAP slope | flat = balanced; steep = trend (a dip to −1σ on a steep rising VWAP is a buy, not weakness) | no threshold is published |
| Time on one side | 30–60 minutes above/below VWAP before a bounce counts; 15 minutes below before a reclaim counts | Tradezella's numbers |
| Crosses | price keeps crossing VWAP = chop: no bounce, no fade | our `onesided.py` counts the same thing |
| ADX(14) on 5-minute bars | > 25 = trend day, skip fades | crosstrade; untested threshold |
| Opening range vs history | first-hour range > 2× the 20-day average = skip fades | crosstrade |
| Band width | narrowing = compression (breakout setup D); widening = dispersion | LuxAlgo; early-session width is an artefact |
| Catalysts | FOMC / CPI / NFP days: no fades | universal |
| Day of week | Wednesday and Thursday preferred for ES fades; avoid Friday afternoon | crosstrade, unsourced |

Our record has already tested two of these as fade filters and falsified both: the VWAP-slope-and-closes "rotation vs trend state" and the morning window (research-findings §2).

---

## 3. Time of day

- **First 15–30 minutes:** no band trades (σ is unstable, the opening drive is informed flow). ES desks wait for the first hour's volume profile.
- **Mid-session (10:00–14:00 ET):** the bounce window. **Late morning and early afternoon (11:00–14:00):** the fade window on range days.
- **Last hour:** US sources note rest-of-day momentum and hedging flows; nothing measured for NIFTY. Her practice (flat by 15:00) sits before any of it; the CAS since 3 Aug changes the last 30 minutes anyway.
- The measured US finding (first half-hour predicts the last half-hour; stronger on negative-gamma days) is about momentum, not VWAP bands.

---

## 4. What traders stack on the band (confluence, as they use it)

In order of how often it is named: a reversal candle at the band · volume declining into an extension (fade) or rising on the resume (bounce) · footprint absorption / delta divergence at the band (ES/NQ) · a volume-profile level (POC, VAH, VAL) or the prior day's high/low/close at the same price · the band coinciding with an anchored VWAP from a swing · open interest (India: a wall at the strike behind the band). All of it is **[claimed]**; the only confluence that was measured (the 5.8-million-test study's "volume confirmation" and "reversal" variants) added nothing.

---

## 5. What has actually been measured

| study | what | result | caveat |
|---|---|---|---|
| Zarattini & Aziz 2023 (SSRN 4631351) | QQQ 1-min, long above / short below session VWAP, 2018–23 | +671 %, Sharpe 2.1, 17 % of trades win | near-zero costs assumed; vendor authors; one trending instrument |
| Zarattini, Aziz & Barbon 2024 (SFI 24-97) | SPY 2007–24, momentum entry with VWAP as the stop | Sharpe 0.61 → 1.24, worst day −10.3 % → −3.6 % | VWAP stop not isolated from a tighter band |
| EdgeTools "Everyone uses VWAP wrong" (TradingView, 2026) | 5.8 M tests, 34 asset-timeframes, bands 0.25–6σ, holds 1–90 bars | fade bands: short +0.89 pp, long +0.26 pp; breakouts −0.54 pp; crossovers 0 significant of 74,800; trend-following negative | in-sample, overlapping tests, bar-close fills, indicator vendor |
| backtrex DAX fade | 15-min, 2σ close-and-fade, 30/50 pts, 2016–26, 8,943 trades | 59 % wins, profit factor 0.64, lost | counts inconsistent on the page |
| marketcalls NIFTY/BANKNIFTY | 15-min, prior-day VWAP bias, touch-and-close through VWAP, 2011–19 | NIFTY positive before costs, not after; BANKNIFTY lost | blog, numbers in images |
| propfirmpinescripts ES | 2σ / 1.5σ reversion script, 2021–26 | 54–63 % wins | no costs, no sample size |
| Tradezella, crosstrade, futureshive, justintrading | the playbooks in §1 | 55–70 % wins quoted | no data anywhere |

**The honest summary:** the band fade is the most-taught VWAP strategy and the least supported; the one broad test that finds something for it finds a small short-side edge on daily and 4-hour bars, not intraday. VWAP as the trend's side and as a trailing stop has the only positive intraday numbers, on US index products, with a low hit rate and heavy dependence on costs. Everything option-specific is undocumented.

---

## 6. The practitioner's playbook in one table

| day type | what the bands mean | the trade | the stop | the target |
|---|---|---|---|---|
| balanced / rotational (flat VWAP, repeated crosses, narrow first hour) | ±2σ / ±3σ are the edges | fade the outer band on a rejection candle with fading volume, after 10:00 | beyond the band or the trigger bar | ±1σ, then VWAP |
| trend (VWAP sloping, price on one side 30+ min, band walk beyond ±1σ) | ±1σ / VWAP is home, ±2σ is where profits are taken | buy the pullback to ±1σ / VWAP that holds, with lighter volume on the pullback | beyond the pullback wick / 0.2 % past VWAP | prior high, +1σ trail, +2σ on strong days |
| compression (bands narrowing near VWAP) | a break of ±1σ that holds is the day's first side | enter the pullback to ±1σ after the break | the other side of VWAP | ±2σ |
| the open (first 15–30 min) | σ not yet meaningful | nothing on the bands | — | — |

---

## 7. Where our own record agrees and disagrees (from research-findings, the atlas and the lab)

- **Agrees:** NIFTY/SENSEX intraday σ-stretch mean-reverts (§3): the buy-side d3 reversal is the one surviving edge (§1, §5c), which matches the measured short-side fade edge in spirit. ORB breakouts fade here (§2) as band breakouts did in the broad study.
- **Disagrees:** "sell the upper band" was rejected on 5 datasets here (§2), and a plain d2 entry was a coin flip on 180 NIFTY signals; the stack's live answer to that is the ZONE (reaching d2 is the event, the trade needs OI + flow), FADE §1i, and the zone card.
- **The trend pullback (B) is RIDE §1j** here: first look +0.50 R on 7 with the OI + flow checks, +0.86 R on 31 without them, INCONCLUSIVE.
- **The regime filters practitioners rely on (VWAP slope, morning window) were falsified here (§2).** The stack's regime read is Jarvis's market state (structure + writers), not VWAP slope.
- **BANKNIFTY trends and inverts every reversion test here (§3):** the fade belongs to NIFTY/SENSEX, the walk to BANKNIFTY.
- **Costs:** every measured VWAP edge above is cost-sensitive; this desk's zero brokerage and posting (rule 8) changes that arithmetic in its favour.

---

## 8. Sources

Practitioner: Tradezella "VWAP trading strategy: 4 setups" · LuxAlgo "VWAP bands" · justintrading "VWAP bands trading: spot algorithmic extremes in ES and NQ" · futureshive "VWAP trading strategy for ES/NQ futures" · crosstrade "VWAP reversion" · TradingView "VWAP Strategy" (Agedvagabond, H1/H2 at the 2nd band) and "BankNifty VWAP StdDev Bands" · propfirmpinescripts "VWAP mean reversion" · forex.in.rs summaries of Brian Shannon and Andrew Aziz · Shannon, *Maximum Trading Gains with Anchored VWAP* (the primary source for §1E; paraphrased) · SMB Capital "Offsides scalping" (FXReplay) · AlgoTest "Backtest an option buying strategy using VWAP", "VWAP straddle", "The 920 straddle strategy defined" · ICICIdirect / Medium on the 9:20 straddle · bankniftyoptions vendor pages.
Measured: Zarattini & Aziz 2023 (SSRN 4631351; QuantConnect replication) · Zarattini, Aziz & Barbon 2024 (SFI working paper 24-97) · EdgeTools, "Everyone uses VWAP wrong" (TradingView, 5.8 M tests) · backtrex "VWAP band fade DAX" · marketcalls "VWAP intraday trading strategy, part 4" (NIFTY/BANKNIFTY) · Sierra Chart and TradingView VWAP documentation · Gao, Han, Li & Zhou (first/last half-hour) · Baltussen, Da, Lammers & Martens (hedging demand and intraday momentum).
