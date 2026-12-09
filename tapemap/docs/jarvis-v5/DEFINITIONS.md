# Jarvis decode v5, phase 1: the definitions as they stand today

Read on 11 Nov 2026 (evening). A reading list only. Nothing here is an opinion, a proposal or a measurement.
Every value is copied from the code or the signed text, with the line it was read at.

**File names used below**

| Short name | Full path |
|---|---|
| `main.js` | `C:\Users\kaam\Desktop\Go charting\orderflow-desk\dist-v2\src\main.js` (the built bundle, stamped 2026-10-25, that TapeMap's `optflow\dext_face.mjs` runs: `dext_face.mjs:26`) |
| `engine.js` | `C:\Users\kaam\Desktop\dext extension\dext-decoder\dext-decoder\lib\engine.js` (the Dext Chrome extension's copy; its header says "byte-for-byte": `engine.js:1`) |
| everything else | relative to `C:\Users\kaam\Desktop\operator mode\tapemap\` |

**State of the files tonight.** TapeMap HEAD is `7032613` (7 Nov). `decode.py`, `reader.py` and `jarvis.py` have uncommitted edits; `optflow\dext_face.mjs` is untracked. Where the committed code and the file on disk differ, both are stated (it matters in §7 only; the `reader.py` and `jarvis.py` edits are wording only).

---

## 1. Her decoder: events E1 to E7

### 1.0 Which code runs, and on what bars

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| The decoder TapeMap logs | The GoCharting extension's bundle, run without a browser, fed Dext's footprint. Its events go to `/api/frame` and into `data\decoder\decoder_<day>.jsonl` | `BUNDLE` = orderflow-desk `dist-v2/src/main.js` | `optflow\dext_face.mjs:3-8, 26`; `decoder_log.py:25, 31-32` |
| The Dext extension's copy | Same constants and same `decode()` body (both read side by side). Decoder lines sit 593 lines apart: `engine.js:220` = `main.js:813` | — | `engine.js:199-472`; `main.js:795-1024` |
| How TapeMap calls it | Over closed bars that have an open and a close, with lot 65 and three levels (PDH, PDL, PDC) | `lot` = 65 | `main.js:3071-3074`; `main.js:364, 2876` |
| How the Chrome extension calls it | With lot 1, a grid set per instrument (2 bp of price in whole ticks; NIFTY = 5), on the chart's own timeframe | `grid: 0` (auto), `timeframe: 0` (follow chart) | `dext-decoder\lib\reader.js:164, 211-214`; `dext-decoder\background.js:26, 28` |
| Bar size (TapeMap) | 5-minute bars, folded from Dext's 1-minute candles. Slots start 09:15 to 15:25 | `OPEN` = 555, `CLOSE` = 930, interval `"5m"` | `optflow\dext_face.mjs:30, 96-104, 133` |
| Units | Lots. Dext sends contracts; the bundle's adapter divides by the lot | `lotSize` = 65, `LOT` = 65 | `main.js:16, 37, 84, 101-102`; `optflow\dext_face.mjs:30` |
| Bar delta | Dext's buy volume minus sell volume, summed over the bar's minutes | — | `optflow\dext_face.mjs:111, 137`; `main.js:102` |
| Ladder cell | One row per Dext price level as sent (2 decimals), with its buy and sell lots | `PX` = 100 | `optflow\dext_face.mjs:30, 115-119, 135`; `main.js:84` |
| Open, close, OI | From Dext's 1-minute OHLC rows (first open, last close, last OI) | — | `optflow\dext_face.mjs:121-125` |
| When a bar is "closed" | The newest slot is the forming bar. A slot is posted closed only once the next slot holds two minutes | — | `optflow\dext_face.mjs:200-202` |
| Trade counts | Dext has none. They are posted as 0 and the chip says "haath ?" | — | `optflow\dext_face.mjs:41-42, 135-136` |
| What is logged | Every event, shown or not, once by id; each state change; outcome rows at +6 and +12 bars | `HORIZONS` = (6, 12) | `main.js:3347-3352`; `decoder_log.py:26, 85-102` |
| Second source on E1 | Each Dext BADA PRINT is compared with the Upstox bar of the same 5 minutes: "ulta" if that bar's delta runs against the print by at least half the print's lots. It adds a `ux` tag and words to the chip; the docstring says nothing decides on it | `UX_ULTA` = 0.5 | `server.py:1314-1338` |

### 1.1 The day's own yardsticks (no fixed lot count anywhere)

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Warm-up | No event before the 7th bar (bar index 6) | `DEC.WARM` = 6 | `main.js:813, 916-919` |
| medDelta | Median of the absolute bar delta of today's earlier bars (this bar not included) | — | `main.js:917-918` |
| medRange | Median of (high − low) of today's earlier bars (this bar not included) | — | `main.js:917-918` |
| medCell | Median size (buy + sell) of every non-empty raw ladder cell today, this bar included | — | `main.js:902, 920, 835` |
| medGrid | The same on the 5-point grid cells | `DEC.GRID` = 5 | `main.js:903-904, 920` |
| "big" delta | Absolute bar delta ≥ 2 × medDelta | `DEC.DELTA_X` = 2 | `main.js:933` |
| third(close) | Where the close sits in the bar: (close − low) ÷ (high − low). 0.5 if the bar has no range | — | `main.js:921` |
| Leg extreme (`ext`) | +1 if the bar's high is the highest of the last 6 bars (itself included); else −1 if its low is the lowest | `DEC.SWING` = 6 | `main.js:896-897, 932` |
| CVD | Running sum of bar delta from the first bar given | — | `main.js:905` |
| VWAP and σ for z | Session VWAP on (h + l + c) ÷ 3, weighted by bar volume, from the first bar; σ = √(Σ tp²·v ÷ Σ v − VWAP²). On the decoder's own 5-min bars | — | `engine.js:23-45`; `main.js:319-337` |
| The 5-point grid | Raw cells summed into rows at the nearest multiple of 5 (anchor 0), then filled so every 5-point row between the bar's lowest and highest exists | `DEC.GRID` = 5 | `main.js:721` (`engine.js:126-136`), `main.js:960-963` |

### 1.2 The trigger of each event

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| **E1 BADA PRINT** | One raw ladder cell. size = the larger of its buy and sell. Fires when all three hold: size ≥ 50 × medCell; size ≥ 25% of the bar's volume; size ÷ (buy + sell) ≥ 0.8. One event per bar: the largest such cell. Side = the larger side | `CELL_X` = 50, `CELL_SHARE` = 0.25, `ONE_SIDED` = 0.8 | `main.js:813, 828-844, 937-943` |
| **E2 PEHAL** | Big delta, no E1 on the bar, range ≥ medRange, and the close in the directional third (buy delta: third ≥ 2/3; sell delta: third ≤ 1/3). Price = the bar's high (buy) or low (sell). It keeps the bar's open | `DELTA_X` = 2; 2/3 and 1/3 | `main.js:955-958` |
| **E3 DABAAV** | Big delta AND (range ≤ medRange OR the close in the opposite third: buy delta third ≤ 1/3, sell delta third ≥ 2/3). Side = sign of delta. Price = high (buy) or low (sell). On a bar that has an E1 there is no separate E3: the split is written onto the E1 | `DELTA_X` = 2; 1/3 and 2/3 | `main.js:946-953` |
| E3's split | By OI only. "baaki": OI read pending or absent. "unconfirmed": OI reversed. "positioning": confirmed net OI change > 0 and ≥ 0.5 × the bar's absolute delta in contracts. Otherwise "absorbed" | 0.5 | `main.js:947-949` |
| **E4 DHER** | On the 5-point grid. Buy stack: a row (not the lowest) whose buy ≥ medGrid and ≥ 3 × the sell of the row below (that sell floored at 1). Sell stack: a row (not the highest) whose sell ≥ medGrid and ≥ 3 × the buy of the row above. Needs 3 or more such rows in a row; only the longest run per side. Price = the middle of the run | `DEC.IMB` = 3, `DEC.STACK` = 3, `DEC.GRID` = 5 | `main.js:964-971` |
| **E5 KHULA** | Only on a leg-extreme bar. At a high: the top grid row traded on both sides (buy > 0 and sell > 0) and buy + sell ≥ medGrid. At a low: the same on the bottom grid row. Price = the bar's high or low | `DEC.SWING` = 6 | `main.js:972-977` |
| **E6 THAKAAN** | Direction = sign of delta (if delta is 0, sign of close − open). Needs absolute delta ≥ medDelta, at least 3 grid rows, the two grid rows at the extreme in that direction together ≤ 25% of the bar's largest grid row, and the bar's extreme must be at a place (band or level). Side = the side that ran out | `DEC.EXH` = 0.25 | `main.js:978-985` |
| **E7 CVD ulta** | From bar index 6. Take the closes of the previous 6 bars. If this close is above the highest of them, and CVD now ≤ CVD at that highest-close bar, and the bar's high is at a place: event at the high, side −1. Mirror at lows (close below the lowest, CVD now ≥ CVD then, side +1). It keeps this close as `swing` | `DEC.SWING` = 6 | `main.js:987-994` |

### 1.3 BAAKI → CONFIRMED / FAILED

Every event starts BAAKI. The state is recomputed from the bars after the event each time the decoder runs (`main.js:997-1021`).

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| E1 | Checked on every later bar, no limit. FAILED ("phansa"): a close beyond his price against him by ≥ medRange. CONFIRMED ("level hold"): a close the other way by ≥ medRange. FAILED is tested first. medRange is the value at the print's bar, kept on the event | `medRange` at the print | `main.js:906-908, 941, 1001-1004` |
| E1 "tests" | A later bar that trades at or through his price while no exit fires is recorded as a test | — | `main.js:909-912` |
| E2 | FAILED if either of the next 2 bars closes back through the event bar's open, against the side. Otherwise CONFIRMED once 2 later bars exist | 2 bars | `main.js:1005-1007` |
| E3 | CONFIRMED as soon as the split is "positioning" or "absorbed" (the OI read is confirmed). Never FAILED | — | `main.js:1008-1009` |
| E4 | The next bar only. Buy stack: close above the run's top = CONFIRMED; close below the run's bottom = FAILED. Sell stack mirrored. A close inside the stack leaves it BAAKI, and no later bar is checked | 1 bar | `main.js:1010-1011` |
| E5 | CONFIRMED ("wapas aaya") when any later bar trades back to that price. Never FAILED | — | `main.js:1012-1013` |
| E6 | The next bar only. It extends past the event price (higher high, or lower low) = FAILED. Otherwise CONFIRMED | 1 bar | `main.js:1014-1015` |
| E7 | The next 2 bars. A close beyond the `swing` close in the old direction = FAILED. Otherwise CONFIRMED once 2 later bars exist | 2 bars | `main.js:1016-1018` |

### 1.4 "Place" (`at`)

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| band | Checked first. \|z\| ≥ 1.5, where z = (price − VWAP) ÷ σ at that bar, on the decoder's own session VWAP (§1.1). Named "upar band" / "neeche band" | `DEC.BAND_Z` = 1.5 | `main.js:895, 925-926` |
| level | Else: the price is within 5 points of a level. The nearest one is named | `DEC.GRID` = 5 | `main.js:927-929` |
| Which levels | "Kal ka high / low / close" (PDH, PDL, PDC of the prior day the page was fed), plus every open BADA PRINT's price. A print is a level from the bar after it until the bar its exit fires on | — | `main.js:923, 927, 3071-3074`; prior days fed: `optflow\dext_face.mjs:209-213, 224` (`PRIORS` = 5) |
| extreme | E4 and E5 only, when neither band nor level: "leg ka extreme / high / low" (the 6-bar extreme of §1.1) | `DEC.SWING` = 6 | `main.js:970, 976-977` |
| none | E1's chip says "beech mein" | — | `engine.js:443` |
| `shown` | E1: always. E2: only at a place. E3: at a place, or once split is positioning / absorbed. E4: at a place, or at an extreme on its own side. E5: only at a band or level. E6, E7: always (they cannot fire without a place) | — | `main.js:941, 952, 957, 970, 976-977, 984, 992-993` |

### 1.5 "OI confirm" and the quad label

All in contracts: bar delta × lot, bar volume × lot.

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Bar's OI change | This bar's OI minus the previous bar's OI | — | `main.js:861` |
| Publication step | A bar whose absolute OI change is larger than its own volume | — | `main.js:863` |
| OI state, ordinary bar | Looks at the next 3 bars. An opposite-signed step among them: net = OI change summed from this bar to that step; CONFIRMED if the net keeps the sign and is ≥ 0.5 × the bar's own change, else REVERSED. No such step and 3 later bars exist: CONFIRMED. Otherwise BAAKI | `DEC.OI_WIN` = 3; 0.5 | `main.js:874-882` |
| OI state, step bar | CONFIRMED at the first later bar that has OI and is not a step (net = the sum through that bar). Until then BAAKI | — | `main.js:870-873` |
| CANT | No OI on the bar or on the bar before | — | `main.js:869` |
| Quad word | From the OI change (the net when CONFIRMED, else the raw one), the bar's delta and volume. "dono taraf": \|delta\| < 10% of volume and OI change ≥ 30% of volume. "rotation": delta is 0, or \|OI change\| < 50% of \|delta\|. Else OI up + buyers = "naye long"; OI up + sellers = "naye short"; OI down + buyers = "covering"; OI down + sellers = "liquidation" | 0.1, 0.3, 0.5 | `main.js:847-852` |
| Wrappers | CANT = "OI nahi". REVERSED = "OI palat gaya". Unconfirmed step = "OI step". BAAKI = the word plus " ?" | — | `main.js:885-891` |
| Where it is attached | On E1, E2, E3, and on every bar's `per` row (the decoder's E8) | — | `main.js:915, 940-941, 952, 957` |

### 1.6 Footprint settings to compare with her Dext chart

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Imbalance ratio (E4 DHER) | 3 to 1, diagonal: buy at a row against sell one row below (sell at a row against buy one row above) | `DEC.IMB` = 3 | `main.js:814, 966-967` |
| Stacked-imbalance count | 3 rows in a row | `DEC.STACK` = 3 | `main.js:814, 965` |
| Smallest row that counts in a stack | The day's median 5-point grid cell (not a fixed lot count) | medGrid | `main.js:966-967` |
| Row size for E4, E5, E6 | Fixed 5 points, anchor 0. Her chart's row setting never reaches the decoder | `DEC.GRID` = 5 | `main.js:801-803, 903`; `optflow\dext_face.mjs:164` |
| Row size for E1 | The raw cell as Dext sends it. The decoder reports `cell: 0.1` as a fixed label; `dext_face` declares `tick_size: 0.05`, 2-decimal prices. The tick in the Dext files themselves was not checked | `row: {cell: 0.1, grid: 5}` | `main.js:1023`; `optflow\dext_face.mjs:133` |
| Big-print threshold | See E1: 50 × median cell, and 25% of the bar, and 80% one-sided | 50, 0.25, 0.8 | `main.js:813, 840` |
| Value-area percent | 70%, on the raw price rows, two rows at a time (§6) | `fraction` = 0.7 | `main.js:344`; `engine.js:48-63`; `prints.py:125` |
| Band ring | 1.5σ | `DEC.BAND_Z` = 1.5 | `main.js:813` |
| Bundle's other imbalance setting (bar read, not E4) | 3 to 1, each row ≥ 5 lots, 3 in a row, on rows of size 1.0 | `imbRatio` 3, `imbMinLots` 5, `stackRun` 3, `rowSize` 1.0 | `main.js:715-716, 738-739` |
| The board's row | 5, fixed | `ROW` = 5 | `main.js:2887` |
| Dext extension's own options (its old machine) | 3 to 1, 3 in a row | `imbalanceRatio` 3, `stackMin` 3 | `dext-decoder\background.js:13-14` |
| Her real Dext chart settings | **not found.** No file read holds the imbalance ratio, stack count, value-area percent or row size set inside the Dext app. Looked in `optflow\dext_face.mjs`, `dext-decoder\HANDOFF.md`, `dext-decoder\background.js` | — | — |

---

## 2. HOLD v2 (registration §1m)

Binding text: `docs\setup-review\HOLD-V2-PREREG.md` (read in full), summarised with its two amendments in `context\research-findings.md:844-903`. Code: `hold2.py`.

### 2.1 PUSH

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| PUSH (signed text) | A closed 5-min futures bar whose \|delta\| ranks ≥ p90 against prior days' same 15-min slot, and whose result R ≥ 0.25 | p90, 0.25 | `docs\setup-review\HOLD-V2-PREREG.md:25-27` |
| PUSH (code) | `state()` returns "PUSH" when SIZE ≥ the table's 90th point, the bar is not thin, and R ≥ the result minimum | `BIG` = 90, `RES_MIN` = 0.25 | `hold2.py:41, 71-86` |
| Slot | The bar's start second ÷ 900, whole part: its 15-minute slot of the day | 900 | `hold2.py:74`; `tools\rank_build.py:218` |
| SIZE | \|bar delta\| ÷ the median \|delta\| of that slot over the reference days | `slot_absd` | `hold2.py:76-77` |
| The p90 cut | `q[90]` of the `size` table. The table is 101 points; point k = the sorted reference sizes at position floor(k × (n − 1) ÷ 100) | — | `hold2.py:80-81`; `tools\rank_build.py:52-57` |
| R (result) | sign(delta) × (close − open) ÷ the slot's median bar range (high − low) | must be ≥ 0.25 (the table's `res_min`, else `RES_MIN`) | `hold2.py:78, 82, 85` |
| Thin | Bar volume ≤ the slot's 10th-percentile volume. A thin bar is never a push. This gate is in the code and its docstring; the PREREG's PUSH bullet names only p90 and R | `slot_vp10` | `hold2.py:8-10, 79, 84`; `tools\rank_build.py:240` |
| CLIMAX and "?" | SIZE passes but R < 0.25 = CLIMAX. SIZE passes but R cannot be read (no open, no close, or no slot range) = "?". Neither is a push | — | `hold2.py:85` |
| Origin | The push bar's open | — | `hold2.py:99`; `HOLD-V2-PREREG.md:30` |

### 2.2 U, the 0.25U margin and the line

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| U | max(σ at the push bar, 0.1% of the origin) | `U_MIN` = 0.001 | `hold2.py:42, 100` |
| σ inside U | The session σ of the push bars themselves (5-min). Typical price = (h + l + c) ÷ 3 (else (h + l) ÷ 2, else c), weighted by bar volume, from the day's first bar in the list: √(Σ tp²·v ÷ Σ v − VWAP²). 0 before any volume | — | `hold2.py:55-68` |
| The 0.25U margin | A push moves the line to origin + 0.25U for a short, origin − 0.25U for a long | `TRAIL_U` = 0.25 | `hold2.py:42, 242` |
| Line start | The setup's initial stop. For her marked trade: her thesis invalidation, else the engine's give-up level | — | `hold2.py:195, 413` |
| When a push moves it | The push is in the trade's direction, closed after entry, its origin lies between the line and price, and the new line is nearer price than the old one. It only moves toward price | — | `hold2.py:200-203, 241-247` |
| "Price" in that test | The last 1-min close seen (the push bar's close if none yet) | — | `hold2.py:241` |
| Touch | A 1-min bar's high ≥ the line (short) or low ≤ the line (long). Never a close | — | `hold2.py:262-263` |
| Profit lock | Once the best move ≥ 2 × the initial risk, the line is never worse than the entry | `LOCK_R` = 2.0 | `hold2.py:43, 272-275` |
| Gave up (Amendments 1, 2) | The trend-side front (short: CE; long: PE) reads UNWINDING at a 3-min close AND the chain spot is on its writers' losing side of the spot at the front's peak minute by more than 0.25U. Here U = max(σ of the last closed 5-min bar, 0.1% of spot) | `TRAIL_U` = 0.25, `U_MIN` = 0.001 | `hold2.py:130-138, 141-164, 229-232`; `context\research-findings.md:859-883` |
| 15:20 | Marked at the 15:20 price | `MARK` = 15 × 60 + 20 | `hold2.py:44`; `ride.py:31` |
| FADE → RIDE | At the VWAP touch bar's 3-min close, if RIDE's OI and FLOW both hold, the line restarts at VWAP ± 0.5σ | `CONV_SIG` = 0.5 | `hold2.py:43, 297-306` |

### 2.3 `source_bars(gc, ux)` and the percentile table

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| `source_bars(gc, ux)` | Per 5-min slot: the footprint bar ("gc") if it is whole; otherwise the Upstox ladder bar ("ux") of the same slot if that is whole. Whole = has an open, a close, a numeric delta and a numeric volume. Each bar is tagged with its source | `src` = "gc" / "ux" | `hold2.py:105-114` |
| What "gc" is today | The rows of `data\tape\tape_NIFTY_<day>.jsonl`: the bars posted to `/api/frame`. GoCharting's until 6 Nov; Dext's through `dext_face.mjs` since 9 Nov (stamped `src: "dext"`) | — | `confluence_log.py:432-437`; `tape_log.py:192-194`; `optflow\dext_face.mjs:1-8` |
| `push_bars` | NIFTY: gc with the ux fallback. BANKNIFTY and SENSEX: ux only | — | `confluence_log.py:426-437` |
| `_candle_fill` | A footprint bar with no open / close, on a slot Upstox also lacks, takes its open and close from the exchange's 1-min candles, if all 5 minutes exist and their high and low are within 0.2% of the bar's. Its delta is not touched | `OC_TOL` = 0.002 | `confluence_log.py:372, 400-423` |
| Own-source ranking | A bar is ranked only with the table of its own source | `refs[b.src]` | `hold2.py:95` |
| Where the table lives | Built in memory by `push_refs(index, day)` and cached per (index, day) in the server. The "gc" table is the same as the `flow` section of `data\rank\rank_ref_<IDX>_<day>.json` | — | `confluence_log.py:440-460`; `server.py:1872-1874, 3311`; `tools\rank_build.py:534, 545-546` |
| How it is built | `flow_ref`: days with ≥ 40 usable bars. Usable = starts 09:15 to 15:15, has volume, a numeric delta, a high and a low. Per 15-min slot: median \|delta\|, median (high − low), 10th-percentile volume. The `size` table: every bar's \|delta\| ÷ its slot's median with that bar's own day left out | `FLOW_MIN_BARS` = 40, `FLOW_LO` = 33300, `FLOW_HI` = 54900, `RES_MIN` = 0.25 | `tools\rank_build.py:48, 201-242` |
| From which days | Every recorded day strictly before the trade day; no cap on the count. "gc": all `tape_<IDX>_` files. "ux": all `ux_<IDX>_` files | — | `confluence_log.py:452-457`; `tools\rank_build.py:84-90` |
| Files on disk tonight | `tape_NIFTY_`: 34 day files, 2026-09-11 to 2026-11-11. `ux_NIFTY_`: 32 day files, 2026-09-22 to 2026-11-11. Names counted only; how many pass the 40-bar test was not checked | — | `data\tape\` (file listing) |
| SENSEX | Has no table (its ranked bar is 15 min), so its own push trail is off. Under §1q its line moves on NIFTY's pushes, placed at SENSEX's own open of the same slot, with U from SENSEX's 5-min σ | `BAR_MIN["SENSEX"]` = 15 | `rank.py:42`; `confluence_log.py:446-448`; `sensex_flow.py:31-43` |

### 2.4 Everything in HOLD v2 that reads the Upstox book ladder ("ux")

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Fallback push bar | A NIFTY slot with no whole footprint bar uses the ux bar. That bar can be a PUSH, ranked on the ux table | — | `hold2.py:112-114`; `confluence_log.py:452-459` |
| BANKNIFTY | Every push bar is a ux bar | — | `confluence_log.py:433-437` |
| σ and U | σ runs over the same bar list, so a ux bar's price and volume feed U wherever it fills a slot | — | `hold2.py:94, 161-164` |
| FADE → RIDE's FLOW check | `ride.flow_read` on the Upstox book's buy/sell tilt: the last 5 minutes and the 15 before. NIFTY's footprint bar can only veto it ("sources disagree") | `TILT` = 0.10, `FAST` = 5, `SLOW` = 15 | `hold2.py:302-303`; `ride.py:29, 80-92`; `confluence.py:38-39, 190-241` |
| How ux sides a trade | Per pair of 1-second book snapshots: the volume traded between them. A single print (volume = last traded quantity) is sided by the earlier snapshot's touch: at or above the ask = buy, at or below the bid = sell, else against the mid. Otherwise it is rebuilt by walking the book levels that shrank | `HALF_TICK` = 0.55, `GAP_MS` = 30000 | `ladder.py:39-41, 44-55, 88-130` |

---

## 3. The swing / leg engine in `reader.py`

Two things run this engine today, with different rulers.

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| `reader_live.py` (shadow) | 1-minute bars built from the Upstox book. Ruler frozen at the open. Legs, delta and WHO all read | — | `reader_live.py:102-166` |
| `mstate.py` (Jarvis market state) | 3-minute bars from the Jarvis frame (futures; SENSEX spot). The ruler is overwritten at every 3-min close with decode's size: max(50 ÷ 22700 × the close, 0.5 × the IV-priced 30-min σ). Lot 1, no book: only the pivots are used | `ZZ_PCT` = 50 / 22700, `ZZ_SIG` = 0.5 | `mstate.py:108-113, 297-313`; `decode.py:58` |

### 3.1 The `TH` table (every entry, with its own comment)

`reader.py:40-69`. The comment column is the code's own text.

| Name | The code's own comment | Constant = value | file:line |
|---|---|---|---|
| K | ruler = K x fold's prior-session median 1-min range, frozen at the open (judge §3.1) | 3.0 | `reader.py:41` |
| PRIOR_N | prior sessions pooled for the unit (fold.PRIOR_N) | 5 | `reader.py:42` |
| SELF_N | no prior session on disk: the ruler comes from the day's first 15 minutes (fold's fallback) | 15 | `reader.py:43` |
| THIN_UNIT | fold's 1-min unit gives way to the 5-min range / sqrt 5 only when below half of it (a thin book) | 0.5 | `reader.py:44` |
| SPREAD_X | the ruler is never under 2 x the median bid-ask spread (thin-book prints bounce across it) | 2.0 | `reader.py:45` |
| MIN_PRINTS | a tape names a side or an efficiency only on >= 30 traded frames in the leg (fewer is a sample) | 30 | `reader.py:46` |
| SHARE | a tape names the aggressor when \|net delta\| / its own volume >= this | 0.10 | `reader.py:47` |
| THIN | opposite-signed tapes both at or above this = SPLIT (no aggressor) | 0.05 | `reader.py:48` |
| UX_COVER | UX delta for a leg needs book minutes carrying >= 90% of the leg's volume | 0.90 | `reader.py:49` |
| OI_Z | OI moved when the whole one-update-tolerance range is beyond OI_Z x sigma x sqrt(updates) (fold.OI_Z) | 3.0 | `reader.py:50` |
| OI_SIGMA_N | OI updates needed before sigma is today's own (before that: the prior session's, else warming) | 15 | `reader.py:51` |
| PUB_SHARE | one publication step carrying >= half a leg's OI change: not read as positioning | 0.5 | `reader.py:52` |
| BLOCK_X | a print >= 100 x today's lots per trade (sum lots / sum trades) ... | 100 | `reader.py:53` |
| BLOCK_BAR | ... and >= 25% of its 5-minute bar | 0.25 | `reader.py:54` |
| SPREAD_WIT | spread witness: >= half the print missing from the exchange candle, or mirrored in the other month's OI | 0.5 | `reader.py:55` |
| SPREAD_MIN | ... the OI mirror within 2 minutes | 2 | `reader.py:56` |
| WARM_N | ranks mute until 3 completed legs have a defined efficiency on that tape | 3 | `reader.py:57` |
| LOW | low / easy efficiency = bottom / top third of today's legs ... | 1/3 | `reader.py:58` |
| PAIR | ... or low = at most half the last same-way leg's efficiency | 0.5 | `reader.py:59` |
| ABSORB_MAX_R | 'heavy effort, little progress' needs a low rank AND a leg under 2 rulers: a big move is not 'little' | 2.0 | `reader.py:60` |
| PAID_R | a leg of >= 3 rulers is never 'heavy effort, little progress'; a low rank there reads 'heavy effort, move paid' | 3.0 | `reader.py:61` |
| EDGE | RANGE: a trend-side pivot must extend by EDGE x delta; a pivot within it widens the band | 0.5 | `reader.py:62` |
| BREAK | BREAKOUT: a trade beyond the band by BREAK x delta | 1.0 | `reader.py:63` |
| GC_SHORT | a GC bar under 97% of the book's volume ... | 0.97 | `reader.py:64` |
| GC_SHORT_LOTS | ... and short by more than 10 lots is a short bar (audit §3d) | 10 | `reader.py:65` |
| GC_MIN_BARS | GC effort only on legs holding >= 2 whole GC bars (judge §3.1) | 2 | `reader.py:66` |
| ROLL_SESSIONS | the expiring contract's roll window, in sessions to its instrument-master expiry | 5 | `reader.py:67` |
| (not in TH) PRINT_KEEP | frames of >= 25 lots are kept as block/burst candidates (storage, not a read rule) | 25 | `reader.py:70` |
| (not in TH) GC_BAR_MS | the footprint bar length | 300000 ms | `reader.py:72` |

### 3.2 What starts and ends a leg, and the minimum size

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| The ruler (δ) | The minimum reversal, in index points. δ = K × unit | `K` = 3.0 | `reader.py:330-339` |
| unit | The median 1-min (high − low) of traded minutes, pooled over up to 5 prior sessions. If that is under half of (median 5-min range ÷ √5), the 5-min figure is used | `PRIOR_N` = 5, `THIN_UNIT` = 0.5 | `reader.py:240-263` |
| Floor on the ruler | Never under 2 × the prior sessions' median bid-ask spread | `SPREAD_X` = 2.0 | `reader.py:335-338` |
| Frozen | Set at the open; never re-sized in the day (in `reader_live`). `mstate.py` sets it again at each 3-min close | — | `reader.py:8-10`; `mstate.py:305` |
| No prior session | The unit comes from today's first 15 minutes; the buffered minutes are replayed and stamped "not causal before" that time | `SELF_N` = 15 | `reader.py:354-371` |
| Where the prior minutes come from (live) | The Upstox book record of up to 5 earlier days (book only) | — | `reader_live.py:129-142` |
| Bars | One canonical minute at a time. Extremes are minute highs and lows. A turn is confirmed only on a 1-minute close | — | `reader.py:11-12, 412-453` |
| Start of the day | The high and low are tracked from the first minute's open. A down leg starts when a later minute closes δ or more below the high; an up leg when a later minute closes δ or more above the low. If both, the later extreme wins | δ | `reader.py:415-439` |
| The first leg | The piece from the open to that first extreme is kept as a leg only if it is δ or more | δ | `reader.py:432-433, 436-437` |
| End of a leg | Up leg: a new minute high extends it. It ends when a minute after the extreme's minute closes at or below the extreme − δ. The next leg starts from that extreme. Down leg mirrored | δ | `reader.py:440-453` |
| Pivot minute | Belongs to the leg it ends. A leg's own minutes are those after its start pivot up to its end pivot | — | `reader.py:12, 481` |
| Minimum size after the first leg | No separate constant. A leg only begins after a close δ away from its start pivot, so a confirmed leg is at least δ (read from the logic at the lines given) | δ | `reader.py:443-464` |
| Confirmed leg | Measured once at confirmation and frozen | — | `reader.py:467-477` |
| Forming leg | The leg since the last pivot, measured now, never frozen | — | `reader.py:861-873` |
| Auction on top of the legs | TREND after the first leg. RANGE when a trend-side pivot fails to extend the last by 0.5δ. BREAKOUT, live on a minute's high or low, at 1.0δ beyond the band. A trend flips live when price trades through the last counter-pivot | `EDGE` = 0.5, `BREAK` = 1.0 | `reader.py:802-852` |

### 3.3 How delta is put on a leg

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| UX delta | Sum of (buy − sell) over the leg's minutes that have a book record. Each book frame is sided by `ladder.attribute` at the rupee tick | — | `reader.py:137-186, 550-558` |
| UX: coverage | The book minutes must carry ≥ 90% of the leg's volume, else "can't check" | `UX_COVER` = 0.90 | `reader.py:553-557` |
| UX: thin | Fewer than 30 traded frames in the leg: delta is shown, no side is named | `MIN_PRINTS` = 30 | `reader.py:561-563` |
| UX: excluded prints | A kept frame that is ≥ 100 × today's lots per exact trade AND ≥ 25% of its 5-minute bin's book volume. With a spread witness it is a "spread print"; else if it was one exact trade, a "block". A burst stays in delta | `BLOCK_X` = 100, `BLOCK_BAR` = 0.25 | `reader.py:508-514, 564-579` |
| UX share | delta ÷ the book volume of those minutes | — | `reader.py:581` |
| GC delta | NIFTY only. The sum of delta of the whole 5-min footprint bars that lie inside the leg | — | `reader.py:585-600, 614` |
| GC: which bars | From the first 5-minute boundary at or after the leg's first minute, to the last bar that ends by the leg's end. Needs 2 or more, else "short leg" | `GC_MIN_BARS` = 2 | `reader.py:588-595` |
| GC: arrival | Every one of those bars must have arrived by the time the leg was confirmed, else "can't check" | — | `reader.py:596-599` |
| GC: short bar | A bar with under 97% of the book's volume for that slot and short by more than 10 lots: "can't check" | `GC_SHORT` = 0.97, `GC_SHORT_LOTS` = 10 | `reader.py:601-605` |
| GC: excluded cells | A ladder cell needs a trade count to be tested as a block. `dext_face` posts trade counts of 0, so on Dext-fed bars this test has nothing to act on | `BLOCK_X` = 100, `BLOCK_BAR` = 0.25 | `reader.py:606-625`; `optflow\dext_face.mjs:135` |
| GC share | delta ÷ the bars' volume | — | `reader.py:626` |
| Efficiency | Points per 1,000 lots of net delta: \|leg points\| ÷ \|delta\| × 1000. Only when the tape is ok, its share ≥ 0.10 and its delta agrees with the leg. Ranked against today's earlier legs once 3 exist | `SHARE` = 0.10, `WARM_N` = 3 | `reader.py:666-694` |

### 3.4 WHO

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| WHO class | Leg direction × whether futures OI moved. OI up: "new longs" (up leg) / "new shorts" (down leg). OI down: "short covering" (up) / "long liquidation" (down). OI inside its noise: "rotation". OI unreadable: "OI can't check" | — | `reader.py:718-725, 733-735` |
| "OI moved" | The leg's OI change, read with a one-update tolerance at each end. It moved only if the whole tolerance range is beyond 3 × σ × √(number of OI updates) | `OI_Z` = 3.0 | `reader.py:629-655` |
| σ of OI | Robust σ (1.4826 × median absolute deviation) of today's OI updates that are not publication steps, once there are 15; before that the prior session's | `OI_SIGMA_N` = 15 | `reader.py:100-104, 404-410` |
| Publication step | An OI update larger than the volume traded since the previous update. One such step carrying half or more of the leg's change: the leg's OI is not read | `PUB_SHARE` = 0.5 | `reader.py:277-292, 656-662` |
| Aggressor | A tape names a side when \|share\| ≥ 0.10. Two tapes of opposite sign, both ≥ 0.05: SPLIT, no aggressor. Otherwise the named tape's sign | `SHARE` = 0.10, `THIN` = 0.05 | `reader.py:699-703` |
| Tapes word | AGREE, DIFFER, SPLIT, BOTH THIN (two tapes); ONE; NONE | — | `reader.py:704-709` |
| ABSORBED | The aggressor is against the leg's direction; or an aggressor is named, the efficiency rank is low and the leg is under 2 rulers | `ABSORB_MAX_R` = 2.0 | `reader.py:713-716` |
| "move paid" | Aggressor with the leg, low efficiency rank, leg of 3 rulers or more | `PAID_R` = 3.0 | `reader.py:717` |
| Low rank | Bottom third of today's legs, or at most half the last same-way leg's efficiency | `LOW` = 1/3, `PAIR` = 0.5 | `reader.py:681-694` |
| Roll | Inside the last 5 sessions to expiry every OI-down class reads "or roll" | `ROLL_SESSIONS` = 5 | `reader.py:112-123, 730` |

---

## 4. VWAP and bands

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| `contract_bars._Vwap` | Typical price = (H + L + C) ÷ 3. VWAP = Σ(TP × V) ÷ ΣV. Bands = VWAP ± 1, 2, 3 SD. With no volume yet: VWAP = the close, SD = 0 | multiples 1, 2, 3 | `contract_bars.py:155-178` |
| How its variance is weighted | By bar volume. Each bar adds V × (TP − the VWAP as it stands after that bar)². A bar is never re-measured later. SD = √(that sum ÷ ΣV) | — | `contract_bars.py:172-174` |
| `bands_on(rows)` | The same recurrence run on the rows it is given, which are the 3-minute bars. It reads each row's futures leg (h, l, c, v). A row with a missing value gets None and adds nothing | — | `contract_bars.py:210-227` |
| Bar size | 3 minutes | `SCORED_INTERVAL` = 3 | `band_rotation.py:871`; `live.py:1116-1117` |
| Where the 3-min bars come from | 1-minute session bars folded into 3-minute buckets, anchored on the first readable bar's clock minute | — | `live.py:1045`; `contract_bars.py:298-332` |
| Anchor / start time | No clock constant in `_Vwap` or `bands_on`: the sums start at the first row passed (the session's first bar). The zone machine's arming gate is a separate constant | `ANCHOR_HHMM` = "09:25" | `contract_bars.py:165-166, 221`; `band_rotation.py:227` |
| Who reads `bands_on` | The ZONE-3M machine and chip, from its start date | `ZONE3_FROM` = "2026-10-28" | `band_rotation.py:237`; `live.py:1116-1126`; `decode.py:683-688`; `trigger_log.py:1090` |
| The older bands, still on the bars | The same recurrence on 1-minute bars, then sampled into the 3-minute bucket (the last minute's value) | — | `live.py:392-406`; `contract_bars.py:258-287` |
| `jarvis.py`'s own VWAP | On the frame's 1-minute futures bars from 09:15 (Dext's 1-min bar, else the book's minute, else the saved tape). p = (h + l + c) ÷ 3. VWAP = Σ p·v ÷ Σ v | `START` = "09:15" | `jarvis.py:39, 122-147, 844-851` |
| `jarvis.py`'s own SD | Each minute: √(Σ v × (p − the VWAP now)² ÷ Σ v) over all minutes so far. Every earlier bar is measured again against the newest VWAP. Rounded to 1 decimal | — | `jarvis.py:852` |
| `mstate.py` | Computes no VWAP. It reads the frame's `vwap` and `sd` (Jarvis's 1-minute ones): bands at VWAP ± 2 × sd, the VWAP-return count, and U = max(sd, 0.1% of spot) | 2; 0.001 | `mstate.py:146, 153-160, 341, 431, 438` |
| `legs.py` | U = max(the frame's sd, 0.1% of the future) | 0.001 | `legs.py:247-248` |
| A third copy: 5-minute | `hold2.sigmas`, `faded.vwaps` and the decoder's `vwapSeries`: (h + l + c) ÷ 3 (else (h + l) ÷ 2, else c), volume-weighted from the first 5-min bar, σ = √(Σ tp²·v ÷ Σ v − VWAP²) | — | `hold2.py:55-68`; `faded.py:222-233`; `engine.js:23-45` |

**The difference in one line.** `_Vwap` / `bands_on` use 3-minute bars and add each bar's deviation against the VWAP of that bar's own moment; Jarvis and `mstate` use 1-minute bars and measure every bar against the current VWAP. The typical price and the volume weighting are the same.

---

## 5. Effort per point (`effort.py`)

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Effort per point (`lam`) | Lots traded per point of range over the last 5 minutes: the volume of minutes m − 4 … m ÷ (their highest high − their lowest low) | 5-minute window | `effort.py:16, 137-150` |
| Input: volume | The Upstox 1-second futures book record. Per row: the rise in total volume traded since the previous row, ÷ the lot, placed on the row's minute. Rows with no last price or no bid / ask level are skipped | — | `effort.py:46-64`; `server.py:1995` |
| Input: high / low | The minute's highest and lowest last-traded price, from the same rows | — | `effort.py:53-58` |
| Delta source | None. It uses total volume only: no buy/sell split, no ladder side, no Dext | — | `effort.py:46-64` |
| Day median | Median of the same ratio over the 5-minute blocks ending 09:25, 09:30, … strictly before m − 5, blocks with a range only. Needs 6, so the first read is 09:56 | `MIN_HIST` = 6, `FIRST` = "09:56", `OPEN_M` = 555 | `effort.py:31-34, 148-156` |
| x | `lam` ÷ the day median | — | `effort.py:212-213` |
| High / low effort | x ≥ 2.0 is "mehenga"; x ≤ 0.5 is "sasta" | `HI` = 2.0, `LO` = 0.5 | `effort.py:32, 214` |
| The two reads that carry a word | ≥ 2× at a fresh HIGH: "mehenga (palat?)". ≤ 0.5× at a fresh LOW: "sasta (aur girega?)". The mirrors read "read nahi" | — | `effort.py:38-39, 181-184` |
| Fresh extreme | On the chain recorder's spot per minute. A causal zigzag at 0.18% of the day's first spot. Fresh = spot within 0.25 strike step of the leg's extreme, set 5 minutes ago or less, on a confirmed leg; else within 0.25 step of the 30-minute running high / low, set 5 minutes ago or less | `THR_PCT` = 0.0018, `FRESH` = 5, `TOL_STEPS` = 0.25, `N` = 30 | `effort.py:30, 67-134` |
| Strike step | NIFTY 50, BANKNIFTY 100. SENSEX is not read | `STEP` | `effort.py:29, 191-192` |
| Display window | An extreme older than 30 minutes is not shown | `RECENT` = 30 | `effort.py:33, 200` |
| Spot input | The chain grid's minutes; REST-backfilled minutes are left out | — | `server.py:1996` |
| Other reader | The Jarvis zone card: `effort.lam_at` ÷ its median at the trigger's close and per minute | — | `jarvis.py:819-822, 836-838` |

---

## 6. POC, value area, profile (`prints.py`)

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| `prints.profile` | Volume at each RAW ladder price, summed over the bars given (buy + sell + unknown-side) | — | `prints.py:105-117` |
| POC | The price with the most volume; on a tie, the lowest such price | — | `prints.py:118-121` |
| Value area | 70% of the total. Starts at the POC. Each step compares the next two rows above with the next two below and takes the bigger pair whole; a tie goes up | 0.7 | `prints.py:122-138` |
| Row size of the profile | None of its own: the ladder prices as recorded. The footprint record is profiled raw. The Upstox view is first re-binned to the posted row size | row size default 5 | `server.py:1384, 1454, 1472` |
| Nodes | 5-point bins. The top three by volume are HVN; a bin at or under 0.35 × the median bin is LVN | 5; 3; 0.35 | `prints.py:141-160` |
| A bar's POC (`bar_flags`) | The largest row after re-binning to the row size | row size default 5 | `prints.py:79-94`; `server.py:1454, 1461` |
| A bar's stacks (`bar_flags`) | Diagonal 3 to 1, each row ≥ 5 lots, 3 or more rows in a row, on rows re-binned to the posted row size and anchor. Every stack is returned | `IMB_RATIO` = 3, `IMB_MIN_LOTS` = 5, `STACK_RUN` = 3 | `prints.py:23-25, 52-76` |
| A bar's unfinished high / low (`bar_flags`) | The RAW top (bottom) price row has both buy and sell ≥ max(3 lots, 2% of the bar's volume). On any bar | 3; 0.02 | `prints.py:95-101` |
| The decoder bundle's own profile | The same 70% paired rule on raw prices; buy + sell only | `fraction` = 0.7 | `engine.js:48-64`; `main.js:344` |
| Prior-day POC / VAH / VAL in Jarvis | `prints.prior_levels` on the prior day's footprint tape | — | `jarvis.py:2361` |

**Where the decoder differs**

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| DHER (E4) against `prints` stacks | Same 3-to-1 diagonal rule and same 3-row count. E4: fixed 5-point grid with anchor 0, filled so empty rows exist; each row must be at least the day's median grid cell; only the longest run per side. `prints`: the posted row size and her chart's anchor; each row must be at least 5 lots; every run is returned | medGrid against 5 lots | `main.js:960-971`; `prints.py:52-76` |
| KHULA (E5) against `prints` unfinished | E5: the top / bottom 5-point GRID row traded on both sides (any amount) with buy + sell ≥ the day's median grid cell, and only on a 6-bar extreme bar. `prints`: the top / bottom RAW price row with each side ≥ max(3 lots, 2% of the bar), on any bar | medGrid against max(3, 2%) | `main.js:972-977`; `prints.py:95-101` |

---

## 7. The four-piece zone alert (`decode.py` `_pieces`)

### 7.1 The window and the four pieces

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Window start | 15 minutes before the setup's first arm (never before 09:15) | `ZONE_LOOK` = 15 | `decode.py:589, 608-609` |
| Window end | Now, capped at 30 minutes after the latest arm | `faded.WINDOW` = 30 | `faded.py:51`; `decode.py:610` |
| Bar length | 5 minutes | `faded.BAR` = 5 | `faded.py:54` |
| 1. zone | The arm itself: d2 (buy) or u2 (sell) touched, on the closed 3-minute bars with the 3-minute bands of §4. True as soon as the setup exists | — | `decode.py:612-613, 688, 700-703` |
| 2. thakan / roka | A chart mark of kind "exhaustion" or "absorption" whose winner is her side, whose 5-min bar starts inside the window and has closed. The marks are the page's board marks (the `ofd_marks2` file), not E1–E7. No marks file: "?" | `ZONE_MARKS` = ("exhaustion", "absorption") | `decode.py:590, 614-628`; `server.py:1973-1981` |
| 3. PE / CE likh rahe | The writers' lead on her side ≥ 10 points at a 5-min close from the arm on. Lead = 100 × (PE written − CE written) ÷ (\|CE\| + \|PE\|), on the nine strikes ATM ± 4. A buy wants the PE lead ≥ +10; a sell wants the CE lead ≥ 10 | `faded.LEAD_PTS` = 10.0, `read.NINE` = 9 | `faded.py:50, 137-158`; `read.py:104`; `decode.py:629-639` |
| 4. Δ flip | A 5-min bar starting at or after the arm whose delta is on her side, with at least one earlier bar inside the window whose delta was against her | — | `decode.py:649-652` |
| Δ: when it reads "?" | No bar in the window, or the first bar starts after the window start (the selling into the band was never seen) | — | `decode.py:662-664` |
| n / 4 | The count of pieces that are True | — | `decode.py:697-699` |
| "Stays joined" | The docstring says a piece that joins stays joined, with its first time. The function itself recomputes every piece from the bars on each call | — | `decode.py:598` |

### 7.2 Which bars the Δ piece reads

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Which list | SENSEX: NIFTY's bars (`fin["flow"]["bars5"]`, which is NIFTY's `g["bars5"]`). NIFTY and BANKNIFTY: their own `g["bars5"]` | — | `decode.py:640`; `server.py:1977-1981` |
| `g["bars5"]` | `confluence_log.push_bars(idx, day, ux_rows=the live Upstox bars)`, kept if closed by the decode close | — | `server.py:1862-1863, 1895`; `decode.py:272` |
| `push_bars` | `hold2.source_bars(gc, ux)` (§2.3): the footprint bar when it is whole, else the Upstox ladder bar tagged `src "ux"`. Only NIFTY has a footprint list; BANKNIFTY's list is all "ux" | — | `confluence_log.py:426-437`; `hold2.py:105-114` |
| `_candle_fill` | Gives a footprint bar an open and a close only. The delta stays the footprint's | `OC_TOL` = 0.002 | `confluence_log.py:400-423` |

### 7.3 Can a bar's DELTA come from the Upstox book ladder?

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| As committed (HEAD `7032613`) | **Yes.** Every bar in the list counts. A NIFTY slot carries the book's delta whenever no whole footprint bar exists for it at read time: the newest closed slot before Dext's bar is posted (a slot closes in `dext_face` 1–2 minutes after the clock), or a slot Dext never posted. SENSEX reads the same NIFTY list. BANKNIFTY: always | — | `git diff decode.py` (old line 640); `hold2.py:112-114`; `optflow\dext_face.mjs:13-14, 200-202` |
| As the file stands on disk tonight (uncommitted; comment "v5 phase 1 (11 Nov, A272)") | NIFTY, and SENSEX on NIFTY's flow: bars tagged "ux" are removed before the flip test. If no flip is found and the newest closed slot is still a "ux" bar, the piece reads "? Δ — Dext ka HH:MM bar abhi nahi aaya" | — | `decode.py:640-648, 654-656` |
| BANKNIFTY, on disk tonight | Not covered by that guard (it applies only when the index is NIFTY or the flow is borrowed). Its bars are all "ux", so its Δ piece is the book's delta | — | `decode.py:641`; `confluence_log.py:433-437` |
| Is the on-disk version live | Not checked. No server call was made. A Python edit loads at the next server start | — | — |

---

## 8. Not found, or not read

| Name | What it is in plain words | Constant = value | file:line |
|---|---|---|---|
| Her Dext chart settings | not found: imbalance ratio, stack count, value-area percent and row size as set inside the Dext app are in no file read | — | looked in `optflow\dext_face.mjs`, `dext-decoder\HANDOFF.md`, `dext-decoder\background.js` |
| A272 | Named in the `decode.py` comment; no row with that id in `docs\live\NOTEPAD.md` (searched) | — | `decode.py:642` |
| The extension's source files | `orderflow-desk\src\engine\decoder.js` and `v2.js` (flowState PUSH) were not opened. The built bundle and the Dext copy were read instead. `hold2.state` says it is a line-for-line port of flowState; that claim was not checked against `v2.js` | — | `hold2.py:10-11` |
| How the page picks PDH / PDL / PDC | Read only as far as `priorLevels` (high, low and last close of the prior session's bars). The bundle's session layer was not read | — | `engine.js:73-92`; `main.js:3071-3072` |
| Dext's tick | The decoder labels cells 0.1; `dext_face` declares 0.05; the design says 0.10. The Dext data files were not opened | — | `main.js:1023`; `optflow\dext_face.mjs:133` |
| `fronts.read` (§1d) | Used by gave-up; its internals were not read | — | `hold2.py:148-150` |
| The rank reference files | `data\rank\rank_ref_*.json` were not opened. The table's shape is taken from `tools\rank_build.py` | — | `tools\rank_build.py:201-242` |
| Usable reference days | How many tape days pass the 40-bar test was not counted | — | — |
| `docs\setup-review\` | Only `HOLD-V2-PREREG.md` was read there | — | — |
| The decoder's design note | `docs\reader\FABLE-DECODER-DESIGN-2026-10-04.md` was not read; the code was | — | `main.js:796` |
