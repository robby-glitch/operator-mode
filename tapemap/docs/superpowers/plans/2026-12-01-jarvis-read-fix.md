# Jarvis Read Fix Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One read per signal and one per open trade, computed once in the plan (`execute.py`) and shown the same on the ticket and the Jarvis card; plus the value-area and expiry defects.

**Architecture:** Pure functions added to `execute.py` (the plan's brain, already pure) and one new small module `valuearea.py`. `execute.day_state` gains optional inputs (`va`, `expiry`) and its signals gain read fields; `execute.for_frame` feeds them. `mstate.one_voice` makes the Jarvis card speak the plan's word. Nothing writes outside the existing forward log `data/exec/<day>.jsonl`.

**Tech Stack:** Python 3, pytest. No new dependency.

**Spec:** `docs/superpowers/specs/2026-12-01-jarvis-read-fix-design.md` (approved by her, 1 Dec: "Approve, build it").

## Global Constraints

- Work in `C:\Users\kaam\Desktop\operator mode\tapemap`. Read `CLAUDE.md` there first.
- **Do not commit. Do not start, stop or restart any server. Do not write, move or delete anything under `data/`.** Tests use synthetic frames or read `data/` read-only.
- Never print or compute a hit rate, win rate, expectancy or confidence score. Counts and sums only. Under 15 in a group = say "too few".
- "Could not check" is its own state: a missing input gives `None` and a line that says why. Never a zero, never a ✓.
- Every futures level printed ends in `f`, every spot level in `s`.
- Surgical: touch only what the task names. Match the file's existing style (long lines, terse comments citing NOTEPAD row A547).
- No clock or fraction rule is added. The definitions below are fixed; do not tune them.
- Expiry-day rows are flagged, never pooled with other days.
- A repo hook ("Fact-Forcing Gate") blocks the first Bash call and the first Edit/Write of each file. When blocked: state in plain text (1) the task in one sentence and what the command produces, or for a file: who imports it, which functions change, any data schema, and the instruction "Approve, build it"; then retry the same call.
- Existing behaviour that must not change: `_walk(..., f15=False)` (the default) gives identical results to today, so the two-year parity tests stay green.
- Report back: files changed, the test command and its output tail, anything you could not do, and anything that contradicts this plan (do not silently work around it).

## File map

| File | Responsibility | Tasks |
|---|---|---|
| `valuearea.py` (new) | Binned volume profile: POC, value area, where a price sits | 1 |
| `test_valuearea.py` (new) | Its tests | 1 |
| `execute.py` | The plan: signal read, ticket lines, walk, log rows, in-trade read | 1, 2, 3, 5 |
| `test_execute_read.py` (new) | Tests for tasks 1 (ticket line), 2, 3, 5 | 1, 2, 3, 5 |
| `mstate.py`, `test_mstate.py` | `one_voice` | 4 |
| the module that has both the Jarvis cards and the plan (find it: grep `for_frame(` and `zone_cards`) | Call `one_voice` | 4 |
| `tools/replay_read.py` (new) | Replays PLAN B with and without F15 on every seen day; prints sums | 2 |

---

### Task 1: Value area

**Files:** Create `valuearea.py`, `test_valuearea.py`, `test_execute_read.py`. Modify `execute.py` (`day_state`, `_ticket`, `for_frame`).

**Interfaces — Produces:**
- `valuearea.profile(levels, bin_pts=10) -> dict | None` where `levels` is an iterable of `(price: float, volume: float)`; returns `{"poc": float, "val": float, "vah": float, "total": float}` (poc = the busiest bin's lower edge, val = the lowest value bin's lower edge, vah = the highest value bin's upper edge) or `None` when there is no volume.
- `valuearea.where(px, va) -> "inside" | "above" | "below" | None`.
- `valuearea.of_day(day, idx="NIFTY") -> (va | None, why | None)`: reads that day's Dext futures footprint rows read-only. Find the existing loader first (`jarvis._footprint`, near `jarvis.py:947`; the file is `data/dext/dext_<contract>_<day>.jsonl`, rows `{t, levels: [{price, total_volume, ...}]}`, several rows per minute: **keep the last row per `t`**). Reuse the existing contract-to-file resolution; do not hard-code a contract id. No file = `(None, "no Dext rows for <day>")`.
- `execute.day_state(..., va=None, va_why=None)`: new keyword args, default `None`.

- [ ] **Step 1: failing tests** in `test_valuearea.py`:

```python
import valuearea


def test_one_fat_print_does_not_decide_the_poc():
    lv = [(100.0, 50), (100.5, 5)] + [(120.0 + k, 30) for k in range(10)]    # one fat price vs a busy 10-pt bin
    va = valuearea.profile(lv, 10)
    assert va["poc"] == 120.0


def test_value_area_grows_one_bin_at_a_time_to_70_percent():
    lv = [(100.0, 10), (110.0, 40), (120.0, 30), (130.0, 15), (140.0, 5)]
    va = valuearea.profile(lv, 10)
    assert (va["poc"], va["val"], va["vah"]) == (110.0, 110.0, 130.0)        # 40 + 30 = 70 of 100


def test_no_volume_is_none_and_where_says_which_side():
    assert valuearea.profile([], 10) is None
    va = {"poc": 110.0, "val": 100.0, "vah": 130.0}
    assert [valuearea.where(p, va) for p in (95, 100, 129.9, 131)] == ["below", "inside", "inside", "above"]
    assert valuearea.where(100, None) is None
```

- [ ] **Step 2:** run `python -m pytest -q test_valuearea.py` — expect an import failure.
- [ ] **Step 3: implement** `valuearea.py`:

```python
"""Binned volume profile (A547 / spec 2026-12-01 A2). prints.profile takes the single busiest raw price as the POC, so one
fat print decides it; this bins first. Display only."""


def profile(levels, bin_pts=10):
    bins = {}
    for p, v in levels:
        if v:
            k = (p // bin_pts) * bin_pts
            bins[k] = bins.get(k, 0) + v
    if not bins:
        return None
    ks, tot = sorted(bins), sum(bins.values())
    i = max(range(len(ks)), key=lambda j: bins[ks[j]])
    lo = hi = i
    acc = bins[ks[i]]
    while acc < 0.7 * tot and (lo > 0 or hi < len(ks) - 1):
        up = bins[ks[hi + 1]] if hi < len(ks) - 1 else -1
        dn = bins[ks[lo - 1]] if lo > 0 else -1
        if up >= dn:                                   # ties go up, as prints.profile
            hi += 1
            acc += up
        else:
            lo -= 1
            acc += dn
    return {"poc": float(ks[i]), "val": float(ks[lo]), "vah": float(ks[hi] + bin_pts), "total": tot}


def where(px, va):
    if not va or px is None:
        return None
    return "below" if px < va["val"] else "above" if px > va["vah"] else "inside"
```

Then add `of_day` per the interface above.

- [ ] **Step 4:** add a replay test (skips if the file is absent): `valuearea.of_day("2026-11-30")` gives `poc == 26150.0`, `val == 25910.0`, `vah == 26170.0` [M, measured 1 Dec]. If your numbers differ, stop and report them; do not change the test to fit.
- [ ] **Step 5: the ticket line.** In `execute._ticket` add one line after the GAP line. `_ticket` gains `va=None, va_why=None, open_px=None` keyword args; both call sites (`_screen`, and the `out["last"]` block in `day_state`) pass them through:

```python
"VALUE  could not check: " + (va_why or "no value area") if not va else
f"VALUE  opened {valuearea.where(open_px, va)} yesterday's value {va['val']:,.0f}–{va['vah']:,.0f}f · busiest {va['poc']:,.0f}f · information",
```

`open_px` = `ones[0]["o"]`. `day_state` returns `"va": va` in its dict. `for_frame` computes `va, va_why = valuearea.of_day(pday)` only when `not contract_changed(day, pday)`; on a contract change it passes `None, f"new contract since {pday}"`.
- [ ] **Step 6:** in `test_execute_read.py`, test that a `day_state` ticket contains the VALUE line in both forms. Build the synthetic day the way the existing execute tests do (find them: `grep -ln "day_state" test_*.py`).
- [ ] **Step 7:** run `python -m pytest -q test_valuearea.py test_execute_read.py` and every test file that imports `execute` (`grep -ln "import execute" test_*.py`). All green.

---

### Task 2: The signal read (FIRST, F15, SYNC, WRITERS, PRIOR)

**Files:** Modify `execute.py`. Extend `test_execute_read.py`. Create `tools/replay_read.py`.

**Definitions (fixed; counted in `docs/research/2026-11-28-battle-meter/wl_trade2.py::clean15` and `wl_read.py`):**

- **FIRST**: the day's first signal by time, either side (`sig[0]`).
- **F15**: the first-15 candle = the 1-min bars `09:15`–`09:29`. A 15-min candle counts once complete: its start minute + 15 ≤ the trigger's close minute (`M(e["t"]) + 2`). F15 is **met** when any completed 15-min candle after the first lies wholly beyond the first-15 range on the push side: for a SELL (fading an up push) its low > the first-15 high; for a BUY its high < the first-15 low. `None` when the first-15 bars are missing.
- **SYNC**: for each of BANKNIFTY and SENSEX, take its 3-min bars up to the trigger bar (`ruler.bands(peer_ones, 3)` rows with a VWAP, `t <= e["t"]`); fewer than 6 = could not check. "Pushing" = any of its last 5 bars reaches the peer's own day extreme so far on the push side (SELL: high ≥ the max high; BUY: low ≤ the min low). Result: `"ALL 3 pushing"` (both), `"1 of 2 pushing"`, `"NIFTY alone"` (neither), or `None` with a why.
- **WRITERS**: `ladder[t][side][strike]` in lakh (see `_other_side`). From the minute of the setup's first arm (`e["first"]`, an `HH:MM`) to the trigger close, at ATM ± `NEAR` strikes (ATM from `spot` at the trigger close, `step`): `push` = Σ change of the push side's writers (SELL: `pe`, the put writers who gain from the push up; BUY: `ce`), `fade` = Σ change of the fade side's writers (SELL: `ce`; BUY: `pe`). `"one-sided"` when `push > 0 and fade < 0`; else `"two-sided"`; `None` with a why when the ladder or spot is missing at either minute.
- **PRIOR**: among PLAN B's closed trades with `why == "STOP"`, same side as `e`, stop time ≤ the trigger close: take the latest. `"SLOW"` if any 3-min bar between its entry close and its stop closed on the trade's side of VWAP (BUY: `c > vwap`; SELL: `c < vwap`), else `"FAST"`. No such trade: `"none"`.
- **STRONG**: `F15 met and SYNC == "ALL 3 pushing" and WRITERS == "one-sided"`.

**Interfaces — Produces:**
- `execute.f15(ones, e) -> bool | None`
- `execute.sync_at(peers, e) -> (str | None, why | None)`
- `execute.writers_at(ladder, spot, e, step=50) -> (str | None, why | None)`
- `execute.prior_stop(trades, bars3, e) -> "FAST" | "SLOW" | "none"`
- each signal dict `e` already has `e["first"]` (the first-arm time): **do not reuse that key.** Add `e["is_first"]: bool`, `e["f15"]: bool | None`, `e["sync"]`, `e["writers"]`, and `chk["F15"] = e["f15"] is True`.
- `_walk(..., f15=False)`: new keyword. When `True`: a signal with `chk["F15"]` is weak with the reason `"F15 ✗"`, exactly as `"TREND ✗"` is today; and a signal with `e["is_first"]` is not made weak by TREND or F15 (her rule: the day's first signal is taken). With `f15=False` nothing changes at all.
- module constant `F15_SKIP = True`; `day_state` walks PLAN B with `f15=F15_SKIP`; PLAN A is unchanged.
- PRIOR depends on the walk, so it is filled after PLAN B's walk (for the ticket, the mark and the rows); it never feeds the walk.
- signal log rows gain `is_first`, `f15`, `sync`, `writers`, `prior`, `strong`.
- `_ticket` gains, after the TREND line: `FIRST`, `F15`, `SYNC`, `WRITERS`, `PRIOR` lines (wording below). `_mark`'s `checks` gains `"F15 ✓"` / `"F15 ✗"` / `"F15 ?"`.

Ticket wording (exact; alternatives separated by `|`):

```
FIRST  the day's first signal ✓ taken (your rule)             | FIRST  no
F15    sellers holding below the first 15 (26,058–26,156f) ✗  | F15    not held beyond the first 15 ✓ | F15    could not check: no first-15 candles
SYNC   ALL 3 pushing · shown, not counted                     | SYNC   could not check: <why>
WRITERS one-sided for the push · shown, not counted           | WRITERS two-sided · shown, not counted | WRITERS could not check: <why>
PRIOR  last same-side stop FAST · shown, not counted          | PRIOR  none
STRONG SKIP · all three with the push                          (only when strong)
```
("sellers … below" for a BUY fade, "buyers … above" for a SELL fade.)

- [ ] **Step 1: failing tests** for the four pure functions with hand-built bars: F15 met / not met / candle not yet complete / `None`; sync all three / one / alone / too few bars; writers one-sided / two-sided / missing ladder; prior FAST / SLOW / none.
- [ ] **Step 2: failing walk tests:** (a) `_walk` with the default `f15` equals the old result on a fixture where a signal has `chk["F15"]` True; (b) with `f15=True` that signal's act is `("SKIP", "F15 ✗")`; (c) with `f15=True` a first signal with both TREND and F15 bad is `TAKEN`.
- [ ] **Step 3:** implement; wire into `_signals` (needs `ones`, `peers`, `ladder`, `spot`, `step` from `day_state`; keep `_signals`' existing positional args first and add keywords), the rows, `_ticket`, `_mark`, `_walk`.
- [ ] **Step 4: replay test on the record** (skip if files absent), via `execute.for_frame(jarvis.build(day, "NIFTY"))` or, if that takes over 60 s, via `day_state` fed from `ruler.ones_of` directly. Assert PLAN B's word per signal:

| Day | Signal | Expected `b` |
|---|---|---|
| 2026-11-30 | SELL 09:48 | TAKEN |
| 2026-11-30 | SELL 12:15 | SKIP (reason contains "F15 ✗") |
| 2026-11-30 | SELL 12:57 | SKIP |
| 2026-12-01 | SELL 09:42 | TAKEN |
| 2026-12-01 | BUY 10:36 | TAKEN |
| 2026-12-01 | BUY 11:12 | SKIP (F15 ✗) |
| 2026-12-01 | BUY 11:36 | SKIP (F15 ✗) |

A skipped signal can change what is open later, so a row may differ for a reason (HOLD instead of SKIP while the 09:42 SELL is still open, for example). If a row differs, stop and report the actual word and its why; do not edit the table to fit and do not change a definition.
- [ ] **Step 5: `tools/replay_read.py`.** For every day with a futures tape (see how `docs/research/2026-11-28-battle-meter/wl_build.py` lists days) run `day_state` twice (`execute.F15_SKIP` False, then True) and print one table: per day `expiry?`, PLAN B points and trade count without and with F15; then four totals: non-expiry without / with, expiry without / with. Expiry = a NIFTY weekly expiry day; reuse an existing helper if there is one (grep `expiry` in `hold.py`, `mstate.py`, `jarvis.py`), else Tuesday. Counts and sums only. Write the output to `docs/research/2026-11-28-battle-meter/replay_read_out.txt`.
- [ ] **Step 6:** run all execute-related tests and `test_plan.py`; the two-year parity tests must pass unchanged. Report the replay table.

---

### Task 3: Expiry chip, and why the frame log starts late

**Files:** Modify `execute.py` (`day_state`, `_ticket`, `log_rows`, `for_frame`). Extend `test_execute_read.py`.

- `day_state(..., expiry=None)`: `True` → the ticket's head line ends with ` · EXPIRY · kept apart`, the returned dict has `"expiry": True`, and every row from `log_rows` has `"expiry": True`. `None` / `False` → nothing changes.
- `for_frame` passes `expiry = ((fr.get("ctx") or {}).get("dte") == 0)`; if `dte` is absent it passes `None`.
- [ ] Tests: the head line with and without; `log_rows` rows carry it.
- [ ] **Investigation, report only, change nothing:** `data/frame/frame_2026-12-01.jsonl` has its first row at 13:10 while the market opened at 09:15. Find the writer (grep `frame_` in `server.py` / `frame.py`) and say whether the file is appended from server start (a restart near 13:10) or rewritten. Check the first `shown` time in `data/jarvis/call_2026-12-01.jsonl`. One paragraph.

---

### Task 4: One voice on the Jarvis card

**Files:** Modify `mstate.py`, `test_mstate.py`, and the one caller that has both the cards and the plan.

**Interface — Produces:** `mstate.one_voice(cards, marks) -> cards` (mutates and returns). `marks` = `execute.day_state(...)["marks"]`, each `{"t", "side", "word", "label", "line", "checks"}` with `word` in `TAKE | SKIP | HOLD | IN TRADE | PAPER | DONE | PLAN ?`.

```python
def one_voice(cards, marks):
    """A547 / spec 2026-12-01 part D: where the plan has a word on a card's signal, the card says the plan's word; its own
    signs stay as detail. A card's verdict stays in the vocabulary its readers know: TAKE or SKIP. A card with a hole in its
    trigger candle (no stop) stays SKIP."""
    by = {(m["t"], m["side"]): m for m in marks or ()}
    for c in cards or ():
        m = by.get((c["t"], c["side"]))
        if m is None or m["word"] == "PLAN ?":
            c["src"] = "card only"
            continue
        c["card_verdict"], c["card_why"] = c["verdict"], c["why"]
        c["verdict"] = "TAKE" if m["word"] == "TAKE" and c.get("stop") is not None else "SKIP"
        c["why"] = f"PLAN: {m['label']} · signs shown, not counted: {c['card_why']}"
        c["src"] = "plan"
    return cards
```

- [ ] Tests: plan TAKE over a SKIP card; plan HOLD → SKIP with "PLAN: HOLD" in the why; no mark → `src == "card only"` and the verdict untouched; a card with `stop is None` keeps SKIP when the plan says TAKE.
- [ ] Wire it where the page has both. `mstate.cards` runs inside `jarvis.build` (near line 930) before the plan exists, and `execute.for_frame(fr)` needs the frame. Find where `for_frame` is called (grep `for_frame(`) and call `mstate.one_voice(fr.get("zone_cards"), ex.get("marks"))` right after, guarded by `ex.get("ok")`. Card `t` and mark `t` are both the trigger bar's start (1 Dec: `09:42`, `10:36`, `11:12`, `11:36`); verify on the record and report if they do not line up.
- [ ] The existing first-signal override in `mstate.cards` (A547 item 1) stays: it covers the "card only" case.
- [ ] Run `python -m pytest -q test_mstate.py test_mstate_replay.py test_jarvis_state.py test_jarvis.py test_jarvis_voice.py` (about 5 minutes; run it in the background if your harness times out at 2).

---

### Task 5: The in-trade read (shadow)

**Files:** Modify `execute.py` (`_screen`, `day_state`, `log_rows`). Extend `test_execute_read.py`.

**Definitions (fixed):** at the last closed 3-min bar `bar` (from `bars3`, keyed by close minute), for PLAN B's open `pos` (`S` = +1 BUY / −1 SELL, entry `px`, entered at minute `M(pos["t"]) + 2`), over the 3-min bars closed since the entry:

- `best` = the best price her way so far (BUY: max high; SELL: min low). `sigma = bar["u1"] - bar["vwap"]`.
- **MY SIDE**: `"pushing"` if this bar made the best; else with `off = S * (best - bar["c"])`: `"flattening"` if `off >= sigma`, or if some earlier bar since entry closed on her side of VWAP and this bar closed on the other side; else `"resting"`.
- **OTHER SIDE**: the series `x[t] = _other_side(ladder, spot, pos, t, step)` at each closed bar since entry (negative = the other side's writers cutting). `None` where needed → could not check. With `low = min(x)`: `"leaving"` if `x_now == low and x_now < 0`; `"building"` if `x_now > low and x_now > x_prev`; else `"holding"`.
- **ABSORBED**: not wired in this task. The line says `absorbed: not read here` (the lane's TOP / BOTTOM SIGNS are computed outside `day_state`). Do not fake it.
- **Word**: `"EXIT READ"` if flattening and building; `"WATCH"` if exactly one of flattening / building; else `"HOLD"`. A part that could not be checked is named in the line and the word comes from the parts that were read.

**Interface — Produces:** `execute.trade_read(bars3, pos, upto_m, ladder, spot, step=50) -> {"word", "mine", "other", "line"} | None` (`None` before the first 3-min bar closes after the entry). `line` example: `READ  HOLD · my side resting · other side leaving · absorbed: not read here · advice only`; with WATCH append ` · exit read if the <put|call> writers keep building and price loses VWAP <level>f`.

- `_screen`'s IN TRADE branch appends the read line to the in-trade lines it already returns; `day_state` returns the dict as `"read"`.
- `log_rows` adds one row when present: `{"kind": "read", "key": f"T|{trade_t}|{word}|{upto}", "t": upto, "trade": trade_t, "side", "word", "mine", "other"}`. A row must be written only when the word differs from the trade's last logged read. Do the dedupe in the caller that appends (it can read the file's last `kind == "read"` row for that trade) or by an argument to `log_rows`; pick the smaller diff and say which.
- PLAN B's exits, `_walk` and `voice.py` are not touched. Nothing books at VWAP.
- [ ] Tests with hand-built `bars3` and ladders: pushing / resting / flattening (by 1σ, and by the VWAP re-cross) · leaving / holding / building · the three words · a missing ladder → the line says `other side: could not check — <why>` and the word comes from MY SIDE alone.
- [ ] Replay print (not a test): for 2026-11-30 SELL 09:48 and 2026-12-01 BUY 11:36 (set `execute.F15_SKIP = False` for this print so the 11:36 buy is taken), print the read at every 3-min close from entry to exit to `docs/research/2026-11-28-battle-meter/trade_read_out.txt`, one line per bar: time, price, word, mine, other.
- [ ] Run every execute-related test.

---

## Final (controller)

- [ ] `python -m pytest -q` once, full suite, in the background. Known flaky: `test_v2feed` serve-cache (NOTEPAD A49).
- [ ] Read `replay_read_out.txt` and `trade_read_out.txt`; report both to her with the spec's §3 table confirmed or corrected.
- [ ] NOTEPAD A547: mark what is built. No commit; the restart is hers.
