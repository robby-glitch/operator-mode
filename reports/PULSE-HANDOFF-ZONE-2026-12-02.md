# PULSE handoff: THE ZONE, her reads, option writers

**Date:** 2 Dec 2026. **For:** the next AI assistant working on PULSE (`Desktop\Pulse\pulse`).
**Source of the rules:** her NIFTY tool, TapeMap (`Desktop\operator mode\tapemap`): `band_rotation.run_states`
(the zone machine) and `execute.py` (the plan's reads). Her words: "how we read nifty i want to read stock just
like this as well".

## Status in one paragraph

Built and tested, not yet run live. 129 backend tests pass (`uv run pytest -q` in `backend/`), the frontend
type-checks and builds. PULSE is not a git repo, so there is no diff: this file is the record. Everything loads at
the next PULSE restart. Two things are unverified: the real Upstox option-chain call (no login token was saved when
this was built), and the strategy on real stocks (PULSE holds no recorded real session; it ran on one simulated
day only). Every count behind these rules is NIFTY's. Nothing here has been measured on a stock.

## What was added

### 1. THE ZONE strategy: `backend/app/strategies/zone.py` (id `zone`, on by default, 3-minute bars)

The machine, on 3-minute bars and the session VWAP bands as they stood at each bar's close:

| Step | Rule |
|---|---|
| ARM | a bar touches the 2σ band, from the bar that holds 09:25 on. That bar is the reference. |
| RE-ARM | a later bar makes a new extreme: it becomes the reference. One push is one setup. |
| TRIGGER | a bar closes beyond the reference bar's other end (a BUY: above its high). Entry is that close. |
| EXPIRE | no trigger within 10 bars of the reference. |
| LOCK | after a trigger that side cannot arm again until price touches VWAP or the stop. |
| STOP | the push's extreme, no buffer. |
| T1 | the far 2σ band, never nearer than 2x the risk. She holds the leg; VWAP is a read, not a target. |
| WINDOW | 09:24 to 15:00 (her rule: no new trades after 15:00). |

`walk(c3, bands, open_ts)` is pure: it replays the whole day's bars each pass, so a restart gives the same signals.

Her reads on a trigger, as tags:

- **FIRST:** the day's first zone signal is taken.
- **F15:** a whole 15-minute candle beyond the first-15 range on the push side means that side is in control. A later
  signal fading it is a SKIP: it shows as an ARM tagged `SKIP` and never triggers. A 1, 3 or 5-minute poke does not
  count. The first signal is taken through it. Param `f15_skip` turns the skip off.
- **NIFTY:** is the index making its own day extreme with the push in its last five 3-minute bars ("NIFTY pushing
  too" / "stock alone at the extreme"). Shown, not counted.
- **OI:** futures OI over the push: fresh longs / shorts (fed) or covering / unwinding (tired). Shown, not counted.
- **WRITERS:** option OI at ATM ±3 since the push began: one-sided or two-sided. Shown, not counted.

No depth grading: she asked for "shallow" to be removed. The tag shows the σ number only.

### 2. Her reads on every checklist row

`stock_reads(v)` in `zone.py`, called from `engine/checklists.py::_row`, fills the new `BoardRow.reads`
(`api/models.py`). Four lines, no side taken, no effect on the five checks or the ranking:

1. who holds beyond the first 15 by a whole 15-minute candle;
2. NIFTY at its day high, day low or mid-range;
3. option writers today at ATM ±3 (against yesterday's OI): bullish, bearish, two-sided or leaving;
4. σ from VWAP, and whether price is in her SELL or BUY zone.

Shown under each row (`frontend/src/features/checklist/Boards.tsx`, class `breads` in `styles.css`) and appended
to the 5/5 Telegram alert (`alerts/formatter.py::board_entry`).

### 3. Option writers: `backend/app/data/option_oi.py`

- **Only checklist stocks** (her correction: "only stocks that comes on checklist not on all 218"). The list is
  `SignalEngine.checklist_symbols()` in `engine/lifecycle.py`: every stock on a board now, plus any that made a
  board earlier today.
- `poll()` reads each one's chain every 60 seconds in market hours through
  `UpstoxProvider.option_chain(symbol)` (`GET /v2/option/chain`, near-month expiry taken from the instrument dump).
- `OptionBook` keeps snapshots in memory: `(time, spot, {strike: (call OI, put OI, call OI yesterday, put OI yesterday)})`.
  `change(symbol, since=None)` gives the OI change at ATM ±3; `writers(book, symbol, direction, since)` gives
  one-sided / two-sided, by TapeMap's definition (`execute.writers_at`).
- Live Upstox only. Started in `main.py::lifespan`; the engine hands the book to strategies as `Market.options`.

### 4. Small supporting edits

- `strategies/base.py`: `Market` gained `index` (NIFTY's live state) and `options` (the option book).
- `engine/scoring.py::build_market`: sets `m.index`.
- `strategies/__init__.py`: `Zone` added to `ALL`.
- `frontend/src/types/contract.ts` and `contract.schema.json`: regenerated (`npm run gen:types`).
- Tests: new `backend/tests/test_zone.py`; two existing tests that list the default-on strategies now include `zone`.
- `README.md`: a short section at the end.

## House rules that apply here

- A read that cannot be made says "could not check" with the reason. A missing value is never shown as a zero or a no.
- NIFTY, OI and WRITERS are shown, not counted: they never change a trigger or a score.
- No order code anywhere. PULSE is a scanner.
- She trades the zone by holding the leg. Do not add a rule that books at VWAP.
- Do not turn anything from an expiry day into a rule.

## Check on the first live morning

1. **Does Upstox accept the token for the option chain?** TapeMap measured one token class being refused on this
   call. If it is, the writers line reads `could not check: Upstox option chain: HTTP 401`; the rest still runs.
2. **The zone's WRITERS tag** needs one option read before the push began and one after. A stock that only just
   reached the checklist will say `no option read before the push began`.
3. **Noise.** On a simulated day THE ZONE gave 288 triggers and 40 F15 skips across about 214 symbols. If a real day
   is like that, limit it (Lab toggle, or restrict it to checklist stocks).

## Not done

- Order-flow delta and the in-trade read (my side / other side) are not ported: PULSE has no data for them.
- The ten-line AI signal read built for Jarvis (`tapemap/docs/jarvis-panel/SIGNAL-READ-PROMPT-2026-12-01.md`,
  `tapemap/jarvis_voice.py::signal_read`) is not in PULSE. `backend/app/alerts/ai_note.py` is the natural place.
- PULSE's Grading view prints win % and expectancy for every strategy, THE ZONE included. Her NIFTY tool never
  shows those; whether PULSE should is her call.
- Nothing is recorded to disk for the option book, so a replay has no writers read.
