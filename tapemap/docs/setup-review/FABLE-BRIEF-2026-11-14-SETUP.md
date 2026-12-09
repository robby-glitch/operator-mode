# Brief for Fable: her zone setup, everything found so far, and what she asks you (Sat 14 Nov 2026)

## 0. What she asks, in her words

> "look it from first principle and whats the best way … as a trader is this is his setup which almost get the best leg of
> the day . we just need to filter the signals which needs to be skipped so how will he solve this issue as a trader what
> would be his skip rules and whole trade setup how will he plan his trades and can it be automated . … look at all the
> data points available . … rate it as well."

**Treat the setup as yours.** It finds the day's best leg on most days (§3, A343). The open problem is which signals to skip, and
how to manage the one you keep. You answer as a trader who owns this setup: your skip rules, your whole trade plan (entry,
stop, hold, trail, exits, the day's plan, both sides), whether and how far it can be automated, and a rating.

## 1. Who she is and how she trades (her standing positions; respect them)

- A NIFTY options trader at prop scale. Trading is free on this desk (zero brokerage, charges rebated). The tool is advisory only, and no order path ever exists.
- Her setup: **THE ZONE.**
  - Price reaches the 2σ band and runs into 3σ on the 3-min NIFTY futures VWAP bands. Then she fades it: SELL in the u2→u3 zone, BUY in the d2→d3 zone.
  - Her words and pieces: `docs/setup-review/PLAYBOOK-2026-11-12.md`. Read it first.
- She takes **both sides** when the data supports it. She **holds** a working trade through weak opposite signals.
- She **will not take the other side after a big leg** (LEG PAID).
- She **skips trend days** that run one-sided from the morning (VWAP untouched a long time).
- On a **morning drive** she switches to the VWAP-σ trend rule: a pullback to VWAP or ±1σ, taken with the trend (her RIDE, §1j).
- Her **trail**: once a trade has made 150–200 pts and the day's average move is used up, she cuts at the first sign her side is exhausted (cannot push through, a bottom/top in place). She does not let it come back.
- She exits on **zones, levels, order flow and OI, never on a candle pattern or a strike**. No new trades after 15:00.
- **GAP** (opened outside yesterday's high-low) is **information text only, never a rule**. That is her decision of 14 Nov.
- She **rejects** the idea that the setup is not her edge ("i know this is my edge … our tool gets the top and bottom"). Your job is to improve the filter and the management, not to re-argue the location.
- House rules for anything you write:
  - **Counts and points, never hit rates, win percentages or expectancy figures.**
  - Tag every number [M] measured or [I] inferred.
  - Tag levels f (futures) or s (spot).
  - Under 15 per side is inconclusive.
  - No clock rules (for example "no trades before 10:00") unless the evidence is structural.

## 2. The machine as built (read the code; do not edit it)

- **Bands:** `ruler.bands(ones, 3)` = `contract_bars.resample` + `bands_on`. These are 3-min bars carrying VWAP and u1..u3 / d1..d3 as of each close (causal).
- **Signals:** `execute.triggers(blist)`, the zone machine's own loop (`band_rotation.run_states`, lifted from `look_cause_effect.replay`).
  - Entry is at the trigger bar's close.
  - The stop is the band extreme (`ext`).
  - One position at a time; flat at 15:00.
- **`execute.py`**: `day_state(day, ones, delta, prev_ones, changed)` returns signals, marks, `plan_a`, `plan_b`, `plan_c` and `results` (each signal taken alone).
  - **PLAN A:** every signal; any opposite signal flips.
  - **PLAN B:** a signal is *weak* (not taken, and does not end a trade) if any check fails:
    - GAP (open outside yesterday's high-low);
    - TREND (VWAP untouched ≥ 120 min at the trigger, `vwap_untouched`);
    - FLOW (Dext delta from the bar after the extreme to the trigger close is not on the trade's side; needs Dext);
    - LEG PAID (after a ≥ 2R win this session, the other side is weak).
  - **PLAN C:** B plus a careful flip, logged only.
  - **Information only, never votes:** LIVE LEG, OI (other side adding or cutting at ATM±2), SYNC (BANKNIFTY/SENSEX), ROOM.
- **Known flaw found 14 Nov (A345):** LEG PAID is read only from **closed** trades. An open trade already ≥ 2R in profit is therefore closed by an opposite signal that the plan then skips. Her hold says it should be held.
- **Scripts you can run, all read-only:**
  - `docs/setup-review/check_execute_parity.py`: the parity on the 60-session record. It must PASS: A 257 / +1,028; B without Dext 111 / +1,608; B on Dext days 24 / +1,260.
  - `docs/setup-review/run_plan_history.py [--no-gap]`: PLAN A/B on 499 sessions.
  - `docs/setup-review/look_best_leg_history.py`: is the setup in the day's best leg.
  - `docs/setup-review/look_drive_pullback.py`: her morning-drive pullback, price only.
  - `docs/setup-review/look_prior_profile.py [--check]`: yesterday's volume profile.
  - `docs/setup-review/hold_trail_test.py [--no-gap] [--th 150] [--value] [--plain] [--day D]`: her hold + trail (+ the value skip). It patches `execute._walk` / `_signals` **in-process only**.
  - `docs/setup-review/look_edge_walk.py`, `look_cause_effect.py`, `look_zone_location.py`: the older looks.

## 3. Everything found so far (NOTEPAD `docs/live/NOTEPAD.md` rows A313–A350 hold the detail; all futures points, fills at the level, no slippage)

| Row | What was asked | What the record says |
|---|---|---|
| A313 | Is it an edge? (23 sessions) | Booked at 1R: −359. Held to the flip: +77. Held to 15:00: +721. The edge is in holding; early booking kills it. |
| A316/A317/A319 | Is the setup in the day's best leg? (60 sessions) | Best leg after 09:20: caught 28 of 29. From the open: 13 of 31. |
| A320 | 60 sessions, every trigger | FLIP 257 trades, won 99, +1,028 (avg gain 53 vs avg loss 27). HOLD 140, +1,238. Booking at VWAP −673. |
| A321 | Skip pieces (22 order-flow days) | Only FLOW separated: delta not on the trade's side = 26 trades, won 5, −404. Skipping them: FLIP +218 → +560. CTC exits are worse at every arm. |
| A323/A324 | LEG PAID, TREND, all three | After a 2R win the other side lost (44 trades, −182). All three checks on 21 OF days: stops 46 → 16, +206 → +720. TREND + LEG on 60 days: +1,028 → +1,272, drawdown 510 → 190. |
| A327–A329 | Her marks on 20 losers | She marked hold-through, live leg and careful flip. That became PLAN B / C. |
| A331/A332 | VWAP research checks; OI at the levels | GAP was found on the 60 days (in-sample). OI at the levels is effect, not cause, so it stays information only. |
| A337 | Your critique | 5/10, evidence 4. Seven tool fixes were built (bba87dc). |
| A340 | TradingView data | Her plan allows 5,000 bars (39 days) and the candles differ slightly from the exchange's, so it was not used. |
| A341 | **Two years (Upstox expired 1-min, 499 sessions, 27 Sep 2024 – 13 Nov 2026; Dec 2024 missing)** | PLAN A 1,933 trades, −5. PLAN B 991, 0. By year (B): −777 / −293 / record +1,257. Without the best 10: negative. |
| A342 | B without GAP | 1,501 trades, **+1,094**. By year: +728 / −433 / +930. Without the best 10: −1,428. |
| A343 | Best leg on two years | Best leg after 09:20: **setup in it 208 of 250**. All 42 misses had *no trigger in the leg*. PLAN B was in it 125 (188 without GAP). From the open: 86 of 249. By start: 09:21–10:00 109/122, 10:01–12:00 79/103, after 12:00 20/25. |
| A344 | Her morning-drive pullback (price only) | 142 trades, +226. True-drive days (hindsight) +1,719; failed drives −1,493. In 62 of 249 opening legs. |
| A345 | Hold when winning (fixes the LEG flaw) | B without GAP **+2,655** (with GAP −79). 5 Oct: +60 → +93. |
| A346 | + her trail (150 / 200 pts and the day's range ≥ its 14-day mean; cut at the first opposite zone signal or a close through VWAP) | **+2,829** at 150. By year: +1,196 / +628 / +1,111. Drawdown 1,462. Without the best 10: −724. Fired 53 times. 200: +2,760. |
| A347/A348 | Gap size (open vs yesterday's close) | Within 50: +1,328, positive in every period. 50–150: −1,320 (−560 / −1,316 / +512). 150+: +747, carried by a few days. "Gap down pays" = year 1 plus five days. |
| A349/A350 | Yesterday's volume profile (candle-built, about 20 pts off the footprint) | Split: AGAINST value's side (SELL above yesterday's VAH, BUY below its VAL) lost in every period; WITH it won in every period. **As a skip it FAILED:** hold + trail +2,829 → +2,265, drawdown 1,462 → 2,136. The signals it blocked were net positive. The lesson: a split of trades on one path does not survive as a skip. |

**The best tested version today:** her hold + trail at 150, GAP off. PLAN B: 1,499 trades, won 512, +2,829 over two years.
- Exits: STOP 830, FLIP 403, 15:00 213, TRAIL 53.
- So about two trades in three are stops, and the result still leans on the biggest trades.
- **That is the problem she wants solved: too many small stops among signals that sit in a setup which finds the leg.**

## 4. Data you can use (local only; all read-only)

- **NIFTY futures 1-min candles, 499 sessions, 27 Sep 2024 → 13 Nov 2026.**
  - Read them with `check_execute_parity.candles(day)`: the exchange tape (`ruler.ones_of`), else `docs/setup-review/candles/fut_NIFTY_<day>.json`.
  - The Upstox expired-contract files carry the contract `expiry`. Expiries were Thursdays until Sep 2025; check for a contract change between days.
- **BANKNIFTY / SENSEX 1-min:** `data/backtest/` (recorded months only).
- **Dext order flow** (delta per minute and footprint, the true aggressor; the only order flow she trusts) from Oct 2026:
  - `data/dext/`, read with `dext_log.read_candles`;
  - the frames `docs/jarvis-panel/scratch/frame_NIFTY_*.json` (`check_execute_parity.dext()` gives the per-minute delta of about 22 days).
- **Footprint tape** (volume at price, ladder): `data/tape/tape_NIFTY_<day>.jsonl`, 36 days, some partial.
- **Option chain OI per minute:** `data/chain/`, `data/chain_backfill/` (Aug 2026 →). OI at the levels was studied in A332 (`look_cause_effect.py`).
- **Others:** `data/vix/`, `data/xindex/` (cross-index), `data/participant/` (FII/DII participant OI csv), `data/hold/` (her marked trades), `data/trigger_log.jsonl` (the live trigger log: **read-only, never write**).
- **Her marks on the 20 losers:** `docs/setup-review/LOSERS-PLANB-2026-11-14.html` (`window.MARKS`) and NOTEPAD A327.
- **Research:** `algo-lab/review/VWAP-SD-RESEARCH.md` (7 Nov) and `VWAP-SD-RESEARCH-2026-11-14.md` (opening types, band walk, the K-checks), one folder above tapemap.
- **Order flow and OI exist only for recent months.** Say plainly which of your rules the two years can test and which only the forward log can.

## 5. How to work

- **First principles.**
  - Why does a 2σ→3σ fade pay when it pays, and what is different on the stops?
  - Look at the stops themselves: when they come, where they sit relative to the day's structure, what preceded them.
  - Look at the 42 best legs with no trigger.
- **Out of sample:**
  - design your rules on **Sep 2024 – Aug 2025**;
  - then run them unchanged on **Sep 2025 – 12 Aug 2026**;
  - then on **13 Aug – 13 Nov 2026**.
  - Report all three. A rule that only works in-sample is not a rule.
- **Run every skip as a skip, on the whole path** (A350): one position at a time, the hold and trail on. Never judge it from a split of trades taken on a different path.
- **Report:** trades, won, points, worst drawdown, longest losing run, and the total without the best 10 trades, per period. Counts and points only.
- **Fewer, structural rules beat many tuned ones.** Say how many free numbers each rule has.

## 6. Limits (hard)

- **Do not edit** any existing file: execute.py, server.py, the extension, the scripts, NOTEPAD. Write only new files under `docs/setup-review/fable/`.
- **Do not start, stop or restart** any server or .bat. **No network, no API calls.**
- **Never read** `telegr/bot.txt` or `.upstox_token`. Never print a token.
- **Memory:** the laptop has 7.3 GB with about 1 GB free. Run one heavy process at a time, and do not load every file of `data/` at once.
- **No order path, ever.** Advisory only.

## 7. Deliver

A report at `docs/setup-review/fable/FABLE-SETUP-PLAN-2026-11-14.md`, plain words, tables with dates and times, light on jargon. It holds:
1. **Your rating:** overall /10, and separately:
   - the location (finding the leg);
   - the filter as it stands;
   - the trade management;
   - automation readiness;
   - evidence quality.
2. **Your first-principles read:** why it works, why the stops happen.
3. **Your skip rules:** each with its definition, its free numbers, and its three-period numbers run on the whole path. Also say what you tried that failed.
4. **Your whole trade plan, as the owner of this setup:** the day's plan, entry, stop, hold, trail, exits, both sides, morning drive vs normal day, size.
5. **Can it be automated?** What a machine can do, what needs her eye, and what data is missing.
6. **What to log forward** from Monday to settle the rules the two years cannot test (FLOW, OI, footprint).

Keep the scripts you wrote under `docs/setup-review/fable/` so every number can be re-run.
