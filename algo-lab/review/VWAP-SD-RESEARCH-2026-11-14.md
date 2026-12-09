# VWAP σ-band fade: what the 7 Nov note did not cover (Sat 14 Nov 2026)

Companion to `VWAP-SD-RESEARCH.md` (7 Nov). That note covers band construction, the seven uses, "classify the day first", time of day, confluence and the measured VWAP studies. This note does not repeat them.

Tags: **[measured]** = a test with numbers and a stated sample. **[claimed]** = no measurement found. "Forum" or "vendor" says who did the measuring; a forum count with no method is still marked [measured] but weighted low.

What her record already settled (so it is not re-argued here): fading every zone trigger and holding to the flip is positive; booking at VWAP is the worst exit; stop-to-cost hurts; delta must turn to the trade's side before entry; "VWAP untouched 2 h" is a valid trend read; "against the first-15-min breakout" and "15-min range broken against + no bar held VWAP since 09:30" both failed; a plain "no trades before 10:00" nets about zero.

**Headline:** almost nothing in the trend-day / band-walk literature is measured. The opening-type and day-type rules are Dalton's descriptions, with thresholds set by indicator authors. The measured items worth testing are few: reversal after large opening moves in index futures, the time-of-day "noise area", yesterday's narrow range raising today's trend odds, stop clustering beyond levels, and the stop-loss studies. Everything else in §6 is a guess to be tested on her 60 sessions, not a known edge.

---

## 1. Recognising a trend day / opening drive early

### 1a. Dalton's four opening types

Source: Dalton, Jones & Dalton, *Mind Over Markets*, ch. "The Open as a Gauge of Market Conviction" (pp. 63–69 of the 2013 edition). The book text could not be retrieved; the definitions below are from secondary pages that agree with each other. All **[claimed]**.

| type | what happens | conviction | what it implies |
|---|---|---|---|
| Open-Drive (OD) | price moves one way from the first print and never trades back to the open | highest | the open is the day's extreme; do not fade; the open is the invalidation line |
| Open-Test-Drive (OTD) | a short probe one way to a known level (prior VAH/VAL, prior high/low), it fails, then a drive the other way | high | the probe's extreme should hold; the drive is the day's direction |
| Open-Rejection-Reverse (ORR) | a move one way meets opposite activity and price comes back through the opening range | lower | the first extreme often holds, but ORR days are often two-sided |
| Open-Auction (OA) | rotation around the open, no early side | lowest | usually a balance / range day; wait for the first hour |

Thresholds as one public script sets them ("Open Type with Measured Outcomes", TradingView): R = median high–low range of the last 20 sessions; tolerance = 0.05 R; drive = 0.20 R; window = first 30 minutes on 1-minute bars **[claimed, author's choice]**.
- OD: near side stays within 0.05 R of the open; far side travels ≥ 0.20 R; the minute-30 close sits at least half the excursion away from the open.
- OTD: near side goes beyond 0.05 R but not beyond 0.20 R first; then the far side travels ≥ 0.20 R.
- ORR: both sides travel > 0.05 R and minute 30 closes on the side opposite the first extreme.
- OA: everything else.

Measured continuation rates per open type: **none found.** Two scripts compute them (LuxAlgo "Open Types", the script above) but publish no figures. One forum post says ORR first extremes hold "about half the time" on ES since 2019 **[measured, forum, no method]**. Several pages say plainly there is no reliable published win rate.

Note for her record: her failed read was "against the first-15-min range breakout". OD is much narrower — the opposite side of the open is **never tested** (within 0.05 R). A break of the 15-minute range after a two-sided first 15 minutes is ORR or OTD, not OD. That is why OD is still worth one test (§6 K1).

### 1b. Open location vs the prior day

**[claimed]** (Dalton): the further outside yesterday's value and range the market opens, the stronger the imbalance. Three cases: open inside value (balance likely), outside value but inside range, outside range (strongest; trend or gap-and-go risk).

Measured, ES, vendor forum (Linnsoft / Investor-RT):
- 1,439 ES sessions to Oct 2017: opened outside prior value on 916 (64 %); of those, 552 (60 %) traded back into value the same day **[measured, vendor forum; from a search excerpt, the page would not load]**.
- 1,803 days: opened above the prior day's high on 486 (27 %); 152 of those (31.3 %) came back to touch the prior day's POC **[measured, vendor forum]**.

The "80 % rule" (open outside value, then two 30-minute periods inside value → 80 % chance to cross value): the 80 % is from Dalton Capital's Profile Reports, 1987–91 **[claimed]**. Independent tests posted on forums land near 60–62 % and shrink sharply with strict definitions **[measured, forum, no method]**.

NIFTY gap fills, forum count, 13 years, gaps ≥ 0.8 %: gap-ups filled the same day 44 %, gap-downs 24 % **[measured, forum, no sample size, sheet private]**. Other NIFTY gap-fill figures online (62–90 % for small gaps) have no method **[claimed]**.

### 1c. Measured: large opening moves in index futures tend to reverse intraday

- Fung, Mok & Lam (2000), S&P 500 futures 1993–96 and Hang Seng futures 1993–96: after large opening price changes (open vs prior close, several filter sizes), prices reverse intraday; **the size of the reversal rises with the size of the opening move**; not explained by bid–ask bounce; profitable after costs in HSI futures (up to 26 % a year), marginal in S&P **[measured, paper]**.
- Grant, Wolf & Yu (2005), US index futures Nov 1987–Sep 2002: highly significant intraday reversals after large opening moves, stronger after large **up** opens; significance falls sharply after a bid–ask cost proxy **[measured, paper]**.
- No NIFTY test of this was found.

This sits beside the momentum finding in the 7 Nov note (first half-hour predicts the last half-hour, Gao et al.; 12 of 16 developed markets in Li, Sakkas & Urquhart). The two are compatible: the mid-session retraces the opening move; the last 30 minutes lean with it. She is flat by 15:00, so the last-half-hour effect is mostly outside her window. Her finding "best trades fade the morning move" matches the reversal literature.

### 1d. Measured: a time-of-day "noise area" separates normal from abnormal moves

Zarattini, Aziz & Barbon, "Beat the Market" (SFI 24-97, SPY May 2007–Apr 2024), read from the paper:
- For each time of day, σ_tod = average over the last 14 sessions of |price at that time ÷ that day's open − 1|.
- Upper = max(open, prior close) × (1 + σ_tod); lower = min(open, prior close) × (1 − σ_tod). The gap widens the side it came from.
- Inside the area = noise. A move outside = abnormal pressure. Their momentum strategy entered only outside the area (checked at HH:00/HH:30, first entry 10:00), net Sharpe 1.33, hit ratio ~43 % **[measured, paper; authors sell trading products]**.
- They note the move needed to be "abnormal" by 10:30 was about half the move needed by 15:30 — the bound is time-dependent, not a fixed σ.
- Robustness: 90-day lookback and a 1.5× multiplier did better in-sample than the 14 days / 1.0× they used **[measured, in-sample]**.

For a fader this is the mirror image: the momentum edge lives on the days the fader loses big. A fade fired from outside the noise area is fading an abnormal move. Whether that is good (her reversal edge) or bad (trend day) is the question to test (§6 K4).

### 1e. Measured: yesterday's range shape and today's trend odds

Same paper, Table 5, intraday momentum P&L conditioned on yesterday's pattern **[measured, paper, SPY]**:

| yesterday | days | avg bps/day | t | hit |
|---|---|---|---|---|
| all days | 2,620 | 12 | 5.34 | 43 % |
| NR4 (narrowest range of 4) | 660 | 22 | 5.14 | 45 % |
| NR7 (narrowest of 7) | 367 | 16 | 3.07 | 43 % |
| inside day | 260 | 5 | 0.85 | 41 % |
| trend day (open ≤ 15th pct of range, close ≥ 85th) | 215 | −2 | −0.24 | 40 % |

Reading: **after a narrow day, today trends more; after a trend day, today does not.** "Yesterday trended, so be careful fading today" has no support here.

### 1f. Measured: opening relative volume

Zarattini, Barbon & Aziz, "A Profitable Day Trading Strategy for the U.S. Equity Market" (SFI 24-98, 7,000+ US stocks, 2016–23): a 5-minute opening-range breakout pays on "stocks in play" — relative volume of the opening 5 minutes vs the same window's 14-day average ≥ 100 %, top 20 by that ratio. Top-20 portfolio: Sharpe 2.81 net; a QuantConnect replication got 2.40 **[measured, paper + replication]**. The finding is that the opening move continues when **opening volume is abnormal**. Untested on an index; NIFTY futures volume in the first bars now includes the pre-open auction print (see §4).

### 1g. Day types (Market Profile) — definitions, few numbers

All definitions **[claimed]** (Steidlmayer, Dalton). IB = initial balance = first 60 minutes (09:15–10:15 for NIFTY).

| day type | IB | range extension | close | frequency figures found |
|---|---|---|---|---|
| Normal | wide | little or none | inside IB | rare in modern index futures |
| Normal variation | moderate | one side, up to about 2× IB | — | 54 % of ES days (2011–13, forum) |
| Trend | narrow | one side, range > 2× IB, one-timeframing all day | at or near the extreme, outside IB | 13–16 % of ES days (two forum studies; one says 455 sessions) |
| Double-distribution | narrow | breakout to a second value area, single prints between | in the new value | — |
| Neutral / neutral-extreme | — | both sides | middle / an extreme | 25–28 % of ES days (forum) |
| Non-trend | narrow | none | — | — |

Frequency figures are **[measured, forum, methods not shown]**. Al Brooks puts strong "trend from the open" days at ~10 % (a couple a month) and says himself his percentages are "guidelines", not tests **[claimed]**.

End-of-day trend-day definitions in use (useful as labels for her record, not as live reads): open within 10–15 % of one extreme and close within 10–15 % of the other, range ≥ 75 % of the 5-day average (Raschke, via forum) **[claimed]**; Zarattini et al. use 15th/85th percentile **[definition]**.

### 1h. One-timeframing and other structural trend reads

- **One-timeframing** (Dalton): each 30-minute bracket holds above the prior bracket's low while making a higher high (or the mirror). The end of one-timeframing is the earliest sign the trend is done. "Fading one-timeframing is one of the costliest mistakes" (marketcalls, Market Profile course) **[claimed]**.
- **Brooks's "20 gap bars"**: 20+ bars that never touch the moving average = a strong but stretched trend; the first touch of the average is usually bought (in an uptrend) **[claimed]**. Twenty 3-minute bars is one hour; her own "VWAP untouched 2 h" read is the measured local cousin (VWAP instead of Brooks's 20-bar EMA).
- **Brooks's "90 minutes"**: the high or low of the day is in place 90 minutes after the open on ~90 % of days. A 29-day ES check found 59 % **[measured, blog, tiny sample]**.
- **Day high/low timing, Indian index, 2,545 days (~10 years, 2010–20)**: day high set before 09:45 on 33 % of days, day low on 32 %; first or last 30 minutes hold the high 63 % / low 60 % of days **[measured, forum; index not named — charts are BANKNIFTY]**. So an extreme made in the first 30 minutes often stands — consistent with her big early winners.
- **Edgeful IB "rejection"**: on NQ, when the IB low forms first, the IB high breaks first 78 % of the time (last 6 months, 5-min, n not given) **[measured, vendor]**. ES IB double-break 28 % of days (review of the same vendor, period not given) **[measured, vendor]**.
- **Crabel "stretch"**: average over 10 days of the smaller of (open − low, high − open); a move from the open larger than the stretch marks an early directional day. Crabel's book tables (1980s S&P) were not retrieved **[claimed here]**.
- **Initial balance width vs average**: narrow IB → trend risk; wide IB → balance. Practitioners also warn that "narrow IB = trend day" is the most common misread **[claimed]**. For her purposes the IB is a clock rule: it is known only at 10:15.

---

## 2. When a 2σ / 3σ fade is valid vs a band walk

**No measured study of VWAP-band fades split by first vs second touch, VWAP retest, σ expansion, or volume/delta at the band was found.** What exists is practitioner rules and adjacent measured work.

Practitioner rules **[claimed]**:

| rule | source type |
|---|---|
| Do not fade while the σ bands are still widening; fade when bands run roughly parallel and VWAP is flat | ES/NQ education pages, NexusFi VWAP-band article |
| Skip the fade if price has not crossed VWAP at least once since the open (one-sided open = trend day) | mechanical rule set in a NexusFi article |
| A walk = 3 or more closes in succession at or beyond the band; it ends when closes stop reaching the band or the first close crosses the midline | LuxAlgo band-walk page |
| Closes outside the band are continuation, not reversal, until another tool confirms (attributed to Bollinger) | forum quote, unverified against the book |
| A 2σ fade is invalidated by reaching 3σ (her setup does the opposite: 2σ→3σ is the zone) | 7 Nov note |
| Fade only with clear exhaustion evidence (delta flip, absorption) | prop-firm blogs |
| The first reversal attempt against a strong trend usually fails; take the second signal | Brooks ("second entry") |
| ADX(14) < 20 before fading | one rule set |

Adjacent measured work:
- **Reversal size grows with the opening move** (Fung et al. 2000) **[measured]**. A large morning move is not by itself a reason to skip a fade.
- **Stops cluster just beyond round numbers; take-profits cluster at them** (Osler 2003, actual FX stop and take-profit orders). Prices tend to reverse at round numbers and move unusually fast once they cross **[measured, FX order data]**. The causal link is not proven (Osler's own caveat). Read for her setup: an extreme that runs through PDH/PDL or a 100-point NIFTY level and **closes back inside** is a failed stop run (fade-friendly); an extreme that runs through and **holds beyond** is the cascade (walk). Her trigger already requires a close back beyond the reference bar; this adds which level was run.
- **The noise area** (§1d): a move outside it is where measured momentum lives **[measured, SPY]**.
- **Yesterday NR4/NR7** raises today's momentum P&L (§1e) **[measured, SPY]**.

Plain answer: whether a band touch is a fade or a walk has no published measured rule. Her record is the only data that can decide it.

---

## 3. Exits, holding and flipping

Measured:
- **Kaminski & Lo (2014)**, *When do stop-loss rules stop losses?*: under a random walk, a stop always lowers expected return; stops add value only when returns have momentum; under mean reversion, stopping out misses the reversion. Monthly US equities 1950–2004: certain stop rules added 50–100 bp/month in stop-out periods **[measured + theory]**.
- **Lo & Remorov (2017)**, US stocks 1964–2014: tight stops underperform (costs plus negative short-term autocorrelation); wide stops match buy-and-hold risk-adjusted; **delaying stop execution helps tight stops because price reverts during the delay** **[measured, daily data]**.
  - Both fit her finding that stop-to-cost after 1R/2R/1σ hurt: a fade trade lives in a mean-reverting regime, where tightening cuts trades that come back.
- **Zarattini et al. noise-area strategy**: positions flip only when price crosses the **opposite** boundary, and only at HH:00/HH:30, "to mitigate overtrading" **[claimed in the paper; effect not isolated]**. VWAP as trailing stop on these momentum trades raised Sharpe 0.61 → 1.24, hit ratio 43 % (in 7 Nov note) **[measured]**.
- **Fung et al.**: reversal magnitude scales with the opening move **[measured]** → supports holding a fade of a large morning move rather than booking at VWAP (her worst exit).

Claimed:
- Brooks: in a strong trend the first opposite signal usually fails; flip on the second **[claimed]**. Her record: holding through a weak (check-failing) opposite signal helped — same direction.
- Dalton: do not reverse until value migrates / one-timeframing stops **[claimed]**.
- Scaling out in thirds at 2σ / 1σ / VWAP (7 Nov note) **[claimed]**; her record says the VWAP leg is the worst exit, so scaling there truncates the winners that pay for the 3-in-5 small stops.

No measured study of partial exits for an intraday fade was found.

---

## 4. NIFTY / Indian market specifics

Facts (exchange / regulator, not tests):

| item | what changed | date | source |
|---|---|---|---|
| F&O pre-open | NIFTY futures (current month; next month too in the last 5 days before expiry) open through a call auction 09:00–09:15: order entry to ~09:07–09:08 (random), matching ~09:08–09:12, buffer to 09:15. The 09:15 open is a single equilibrium price; if none is found, market orders are priced at the base price (prior close) | from 8 Dec 2025 | NSE/FAOP/71092; Zerodha, Business Standard |
| Equity pre-open | market orders only in the first 5 minutes, limit orders to a random close 09:08–09:10, market orders get matching priority | from 7 Sep 2026 | TradingQnA (Zerodha) thread; affects NIFTY **spot** open via constituents. Whether the futures pre-open changed too was not confirmed |
| Closing auction (CAS) | cash market: reference price = VWAP of 15:00–15:15 trades; order entry 15:20–15:30 (random close); matching 15:30–15:35; F&O stays open to 15:40 | from 3 Aug 2026 | NSE SOP (CMTR73362); 5paisa |
| Weekly expiry | NIFTY weekly and monthly expiry on **Tuesday** (BSE on Thursday) | from 1 Sep 2025 | SEBI / NSE; Business Today |
| Intraday index-options limits | delta-based intraday position limits, checked by random snapshots, extra consequences on expiry day | from 1 Oct 2025 | NSE SURV70553 |

Implications (inference, not tested):
- Her 09:15 anchor now starts from an auction price. If her feed puts the auction volume into the 09:15 bar, the first VWAP point carries a large weight at the open and early σ is compressed; check whether Dext / the feed includes it. Any NIFTY open study from before Dec 2025 (futures) or Sep 2026 (spot) describes a different opening mechanism.
- Spot NIFTY has no volume. "Spot VWAP" in chart tools is spot price with futures volume (an approximation). Her futures-based bands are the only true VWAP; levels from spot (OI strikes, prior-day spot H/L) differ by the basis, which drifts through the month. (Matches her spot/fut tagging rule.)
- Roll week: the front-month contract's volume moves to the next month in the last days before the monthly Tuesday expiry, so front-month VWAP runs on thinner volume; prior-day levels must come from the same contract.
- After 15:00 the cash market feeds the CAS; she is flat by 15:00, so the auction mostly does not touch her trades.

Measured / documented:
- **SEBI's Jane Street interim order (3 Jul 2025)**: on 15–18 BANKNIFTY expiry days (Jan 2023–Mar 2025) plus NIFTY days in May 2025, the firm bought index constituents and futures in the morning and sold them later the same day while holding large option positions. On the example day (17 Jan 2024) it was the largest net buyer from 09:15 to ~11:47 (₹4,370 crore), then unwound and the index fell **[documented by the regulator; allegations, interim order]**. This is a recorded case of expiry-day morning drives that were inventory and reversed. Whether it still happens after the order and the Oct 2025 intraday limits is unknown.
- **Expiry days, NIFTY 2006–10** (IIM Bangalore project report): higher volume, return and volatility on expiry days than other days; no "max pain" effect found **[measured, old, not peer-reviewed]**. Blogs claim 15–30 % wider expiry-day ranges in 2023–24 **[claimed, no data]**.
- **Pre-open auction (cash, 2010 design)**: Sharma & Gupta (2015) find improved opening price discovery for NIFTY and 10 stocks **[measured, paper]**.
- **No published test of NIFTY or BANKNIFTY VWAP σ bands** with a trade count and costs was found. Vendor pages quote "62 % win" and "95 % reversion from 2σ" with no data **[claimed]**.
- An order-book-imbalance study on BANKNIFTY futures ticks (Anantha, Jain & Maiti, arXiv 2507.22712) finds imbalance strongly associated with same-direction short-horizon returns **[measured, abstract only, horizon not stated]**.

---

## 5. Order flow at the bands

**No measured test of delta divergence, absorption or exhaustion at VWAP bands was found.** Indicator pages that claim it publish no sample, and several compute delta from bar shape rather than exchange aggressor data.

Practitioner rules **[claimed]**:
- Exhaustion alone is not a reversal signal; wait for a **delta flip**, **absorption** at the extreme (heavy volume, price not moving through) or **delta failure** (new price extreme, weaker delta) — NexusFi footprint guides, LuxAlgo.
- Delta divergence can persist for many bars and absorption can resolve either way (LuxAlgo).
- Exhaustion prints matter most at structural levels (anchored VWAP, prior extremes).

Measured, adjacent:
- Order imbalance moves prices in its own direction over short horizons: Nikkei 225 futures, order + limit-order imbalance explain > 90 % of intraday returns (Li et al. 2010) **[measured, contemporaneous]**; BANKNIFTY futures as above **[measured]**. So delta still on the move's side at the extreme means the move is still being pushed. This matches her measured skip rule (delta from the bar after the extreme to the trigger close must be on the trade's side).
- Data quality decides everything: her own check found our aggressor sign disagreed with Dext on 15 of 45 bars. Any delta check must use Dext.

Her record already holds the one measured order-flow rule in this whole field.

---

## 6. Candidate checks to test on her record

Inputs: 3-minute NIFTY futures bars from 09:15 (OHLCV + Dext delta), VWAP and σ, prior-day futures H/L/C of the same contract, the last 20 days' daily ranges and per-bar history. O = 09:15 open, PDH/PDL/PDC = prior day high/low/close, R20 = median daily range of 20 days, σ = band σ.

"Threshold from" = where the number comes from. **Evidence** = a measured study (usually another market). **Guess** = an author's or my choice. Every one of these must be tested on her 60 sessions before use; none is known to work on NIFTY.

| # | check | how to compute | source | threshold from | clock in disguise? |
|---|---|---|---|---|---|
| K1 | **Drive intact** at the trigger | since O, the side opposite the move never went beyond O ∓ 0.05·R20, and the move went ≥ 0.20·R20 from O. Fade fired against an intact drive = flag | Dalton OD; thresholds from the "Open Type with Measured Outcomes" script | guess | **partly** — only open-anchored days can qualify; check it is not just "before 10:00" |
| K2 | **Open location** | HOR (O > PDH), HIR (PDC < O ≤ PDH), LIR, LOR; plus gap = (O − PDC)/R20. Split fade results by category and by whether the fade points toward PDC | Dalton [claimed]; Linnsoft ES [measured, vendor]; Fung et al. reversal ∝ gap [measured] | categories structural; gap buckets guess | no |
| K3 | **Noise-area excursion** of the extreme | σ_tod(bar i) = mean over 14 days of \|close at bar i ÷ that day's O − 1\|; upper = max(O, PDC)·(1+σ_tod), lower = min(O, PDC)·(1−σ_tod). Flag whether the armed extreme is outside, and by how many σ_tod | Zarattini, Aziz & Barbon [measured, SPY] | evidence (14 days, 1.0×); 90 days / 1.5× also measured | **partly** — normalised by time of day, but early bounds are narrow, so early extremes flag more often |
| K4 | **Yesterday NR4 / NR7** | yesterday's futures range is the smallest of the last 4 (NR4) or 7 (NR7). Split fade results | same paper, Table 5 [measured, SPY] | evidence | no (a pre-open read) |
| K5 | **Yesterday was a trend day** (as a filter to **reject**) | yesterday O ≤ 15th pct and close ≥ 85th pct of its range (or mirror). Expect no effect | same paper: −2 bps, t −0.24 [measured] | evidence | no |
| K6 | **Failed break vs open-air extreme** | did the extreme trade through PDH/PDL or a 100-point level, and did the trigger bar close back inside it? Three classes: failed break / held break / no level | Osler 2003 [measured, FX]; Dalton/Brooks failed breakout [claimed] | structural | no |
| K7 | **Band-walk run before the extreme** | max run of consecutive 3-min closes beyond ±1σ (and beyond ±2σ) on the move's side in the 20 bars before arming; walk if ≥ 3 | LuxAlgo / Bollinger practice [claimed] | guess | **partly** — σ is small early, so runs come easily before 10:00; compare within time buckets |
| K8 | **σ still widening, versus normal** | ratio = (σ_t / σ_t−5) ÷ the 14-day average of the same ratio at the same bar index. Flag if > 1 | practitioner "don't fade expanding bands" [claimed] | guess | **yes, unless normalised** — raw σ always widens in the first hour |
| K9 | **One-timeframing in force** | 30-min brackets (10 bars): count consecutive brackets with higher high and low ≥ prior low (or mirror). Flag if the current bracket has not traded through the prior bracket's opposite extreme | Dalton [claimed] | bracket = convention; count guess | **yes** — needs ≥ 2 brackets (first answer 09:45, second 10:15). A 15-min bracket variant shortens it |
| K10 | **Which touch** | count of separate 2σ touches on this side today, and whether price touched VWAP (or the opposite 1σ) between them | "first touch only" practice; Brooks second entry [claimed] | structural | **partly** — first touches come earlier in the day |
| K11 | **Opening relative volume** | volume of bars 1–5 (09:15–09:30) ÷ 14-day mean of the same; exclude the auction print if the feed puts it in bar 1. Split fade results by RVOL ≥ 1 vs < 1, with drive direction | Zarattini, Barbon & Aziz [measured, US stocks] | evidence on stocks; index transfer is a guess | **partly** — fixed to the open, available at 09:30 |
| K12 | **Delta divergence / absorption at the extreme** | (a) in the 2σ→3σ re-arm sequence, a new price extreme with lower cumulative Dext delta since arming than at the previous extreme; (b) extreme bar volume ≥ 2× the 20-bar median, delta on the move's side, close in the half of the bar against the move | NexusFi, LuxAlgo [claimed] | guess | no |
| K13 | **Flip on the 2nd valid opposite trigger** | when holding, ignore the first opposite trigger that passes her checks; flip on the second (or the stop / 15:00) | Brooks [claimed]; her "hold through weak signals" finding | structural | no |
| K14 | **VWAP trail after the trade crosses VWAP** | once a fade has crossed VWAP in its favour, stop moves to VWAP; compare with hold-to-flip | Zarattini et al. VWAP stop [measured, momentum trades]; Kaminski & Lo [measured]: stops pay only with momentum | structural | no. Low prior: stop-to-cost already hurt, and winners retest |
| K15 | **Expiry / roll stratification** (not a skip) | Tuesday weekly expiry; last 5 sessions before the monthly expiry | SEBI Jane Street order [documented]; IIMB [measured, old] | calendar | **calendar rule** — report only |
| K16 | **IB width** (listed so it is not mistaken for a new idea) | (high − low of 09:15–10:15) ÷ 20-day mean | Dalton [claimed]; ">2× average = skip" in 7 Nov note | guess | **yes** — known only at 10:15; cannot touch the pre-10:00 losses |

Which are clock rules in disguise: K16 and K9 outright; K8 unless time-normalised; K1, K3, K7, K10, K11 partly (they lean on the open or on early-session σ). K2, K4, K5, K6, K12, K13, K14 are not. K15 is a calendar rule.

Test order suggested by evidence weight: K6 (measured mechanism, structural, fits her trigger), K2 (measured reversal ∝ gap), K4/K5 (measured, pre-open, cheap), K3 (measured, but check clock collinearity), K12 (claimed but in her only measured field), then K1, K11, K13. K7, K8, K9, K10, K14, K16 last.

For every test: report n, net points or R per trade, and **what the filter throws away** (her big early winners and the morning-move fades). A filter that removes the 3-in-5 small stops but also the big winners nets nothing; that is how both failed trend reads died.

---

## 7. Sources

Opening types, day types, Market Profile
- Dalton, Jones & Dalton, *Mind Over Markets* (2013 ed.), contents: https://www.oreilly.com/library/view/mind-over-markets/9781118659762/toc.html
- "Open Type with Measured Outcomes" (TradingView script, thresholds): https://kr.tradingview.com/script/CERMLJMk-Open-Type-with-Measured-Outcomes/
- LuxAlgo, Open Types: https://www.luxalgo.com/library/indicator/open-types.md
- OnlyFlow, AMT open types: https://onlyflow-website.pages.dev/lessons/amt-open-types.html
- NexusFi, open-type classification (blocked to fetch; search excerpt only): https://nexusfi.com/a/concepts/open-type-classification
- LuxAlgo, day-type taxonomy: https://www.luxalgo.com/library/concept/day-type-taxonomy/
- LuxAlgo, one-timeframing: https://www.luxalgo.com/library/concept/one-timeframing.md
- marketcalls, trend days with Market Profile: https://www.marketcalls.in/market-profile/what-traders-really-need-to-understand-about-trend-days-using-market-profile.html
- mypivots, recognising trend days (forum): https://www.mypivots.com/Board/Topic/5756/1/recognizing-trend-days
- Capital.com, hunting for trend days: https://capital.com/en-gb/analysis/hunting-for-trend-days-part-1-the-holy-grail
- Linnsoft opening statistics (HOR/HIR/LIR/LOR): https://www.linnsoft.com/comment/2191 ; homework studies: https://linnsoft.com/homework
- 80 % rule: https://www.luxalgo.com/library/concept/80-percent-rule/ ; https://nexusfi.com/a/concepts/80-percent-rule
- Edgeful, IB by rejection: https://www.edgeful.com/blog/posts/ib-by-rejection-deep-dive ; review with ES IB double-break: https://daytradingz.com/edgeful-review/
- Brooks, statistics & probabilities: https://www.brookstradingcourse.com/?p=51932 ; trend-from-open forum: https://www.brookstradingcourse.com/support-forum/general-trading-discussion/trend-from-open-50-chance-or-higher/ ; *Trading Price Action Trends* ch. 13: https://www.oreilly.com/library/view/trading-price-action/9781118172339/OEBPS/9781118172339_epub_c_13.htm
- 90-minute check on ES: https://tradingview.com/chart/ES1!/nsWMvqn4-Debunking-Al-Brook-s-90-Minute-Theory-81-Win-Rate-Strategy
- Crabel stretch (descriptions): https://oxfordstrat.com/trading-strategies/orbp-countertrend/

Measured papers
- Zarattini, Aziz & Barbon, "Beat the Market" (SFI 24-97): https://www.sfi.ch/de/publications/n-24-97-beat-the-market-an-effective-intraday-momentum-strategy-for-s-p500-etf-spy ; PDF: https://alexandria.unisg.ch/server/api/core/bitstreams/a99aba00-f967-49b3-aceb-f544dc386e0b/content
- Zarattini, Barbon & Aziz, "A Profitable Day Trading Strategy for the U.S. Equity Market" (SFI 24-98): https://ideas.repec.org/p/chf/rpseri/rp2498.html ; https://concretumgroup.com/a-profitable-day-trading-strategy-for-the-u-s-equity-market/ ; replication: https://www.quantconnect.com/research/18444/opening-range-breakout-for-stocks-in-play/
- Fung, Mok & Lam (2000), JBF 24(7): https://scholars.hkbu.edu.hk/en/publications/intraday-price-reversals-for-index-futures-in-the-us-and-hong-kon/ ; summary in Liu (2016): https://weblib.cpce-polyu.edu.hk/apps/wps/assets/pdf/w20160505.pdf
- Grant, Wolf & Yu (2005), JBF 29(5): https://ideas.repec.org/a/eee/jbfina/v29y2005i5p1311-1327.html
- Li, Sakkas & Urquhart, intraday momentum in 16 markets: https://reading-9.eprints-hosting.org/95566/1/Accepted-Version.pdf
- Osler (2003), JF 58(5): https://ideas.repec.org/a/bla/jfinan/v58y2003i5p1791-1819.html ; stop-loss cascades (NY Fed SR150): https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf
- Kaminski & Lo (2014): https://dspace.mit.edu/bitstream/handle/1721.1/114876/Lo_When%20Do%20Stop-Loss.pdf ; https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html
- Lo & Remorov (2017): https://dspace.mit.edu/handle/1721.1/107017 ; summary: https://www.cxoadvisory.com/equity-premium/stop-losses-on-stock-positions-in-depth
- Li, Endo, Kishimoto & Zuo (2010), Nikkei 225 futures order imbalance: https://ideas.repec.org/a/taf/apeclt/v17y2010i13p1241-1245.html
- Anantha, Jain & Maiti, BANKNIFTY futures order flow: https://arxiv.org/abs/2507.22712

Band walk, fades, order flow (practitioner)
- LuxAlgo, band walk: https://www.luxalgo.com/library/concept/band-walk.md
- LuxAlgo, VWAP mean-reversion vs trend regimes: https://www.luxalgo.com/library/concept/vwap-mean-reversion-vs-trend-regimes.md
- NexusFi, VWAP standard-deviation bands: https://nexusfi.com/a/indicators/vwap-standard-deviation-bands
- crosstrade, VWAP reversion: https://crosstrade.io/learn/trading-strategies/vwap-reversion
- NexusFi, advanced footprint patterns: https://nexusfi.com/a/strategies/advanced-footprint-chart-patterns
- LuxAlgo, delta divergence: https://www.luxalgo.com/library/concept/delta-divergence.md

NIFTY / India
- F&O pre-open from 8 Dec 2025: https://zerodha.com/z-connect/updates/nse-introduces-pre-open-session-for-index-and-stock-futures ; https://www.business-standard.com/markets/news/nse-f-o-pre-open-session-kicks-in-today-here-s-all-you-need-to-know-125120800080_1.html
- Equity pre-open change from 7 Sep 2026: https://tradingqna.com/t/modifications-in-pre-open-session-in-the-equity-segment-starting-september-7-2026/196662
- Closing auction from 3 Aug 2026: https://www.5paisa.com/blog/closing-auction-session-august-3-new-rules ; NSE SOP: https://nsearchives.nseindia.com/content/circulars/CMTR73362.pdf
- Tuesday expiry: https://www.businesstoday.in/markets/stocks/story/nse-receives-sebi-nod-for-tuesday-expiry-says-report-480736-2025-06-17
- Intraday index-option position limits: https://nsearchives.nseindia.com/content/circulars/SURV70553.pdf
- SEBI Jane Street interim order: https://www.mondaq.com/india/commoditiesderivativesstock-exchanges/1648134/sebis-interim-order-against-jane-street-allegations-of-index-manipulation-explained ; https://blogs.law.ox.ac.uk/oblb/blog-post/2025/07/jane-street-and-expiry-day-trap-unpacking-sebis-crackdown-algorithmic
- IIMB expiry-day report (2006–10): https://repository.iimb.ac.in/handle/2074/21032?mode=full
- Sharma & Gupta (2015), pre-open auction: https://indianjournalofentrepreneurship.com/index.php/IJF/article/view/81127
- NIFTY gap fills (forum): https://tradingqna.com/t/gap-filling-statistics/151053
- Day high/low timing, 2,545 days (forum): https://tradingqna.com/t/how-to-develop-a-winning-trading-strategy/85866
- Index has no VWAP: https://community.upstox.com/t/vwap-is-not-available-for-index/13094
