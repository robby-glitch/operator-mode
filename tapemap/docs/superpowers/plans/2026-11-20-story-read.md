# The Story Read: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `daybook.read_at` (the map, the engine, the clock, the lean, the story, the obvious skip at any minute) and replay it at every plan signal on 14 NIFTY days, scored against the pass bar set before the run.

**Architecture:** The new functions live in `daybook.py` next to `sheet()` and reuse its pieces: the flow with today's typical, the writer states, levels, LVN zones. They also reuse mstate rows, legs' futures-OI quadrant, `ctx.vp` / `ctx.levels` / `ctx.bada`, `pushes`, and the frame's `nf` / `sx` index series. The code is pure and causal: minutes up to `upto` only. The one disk read, `execute.adr_of`, is taken from `fr["adr"]` when the caller sets it. The replay script `tools/review/story_read_replay.py` follows the `tools/review/story_skip.py` pattern.

**Tech Stack:** Python 3.13, stdlib only, pytest.

**Spec:** `docs/superpowers/specs/2026-11-20-story-read-design.md` (approved by her on 20 Nov).

## Global Constraints

- **Nothing live changes.** No edit to `server.py`, `jarvis.py`, `jarvis_voice.py`, `execute.py`, `legs.py`, `mstate.py` or any UI. `daybook.py` gains functions only; `sheet()` and the existing functions keep their behaviour.
- **No commits.** Her standing rule is "commit only on her word". Every "commit" step below reads: stop, list the changed files, do not commit.
- **Never start or stop her servers** (8765 / 5173 / 8787). Replays run only after 15:40 IST.
- **Counts, never a rate.** No hit rate, win rate, percentage or confidence score in any output (rule 4).
- **A missing value is never zero** (rule 6). A knob that cannot be read is `None`, with a why in `missing`. It counts neither side.
- **Every level carries s / f.** Futures levels end in `f`.
- **No new fixed numbers.** Sizes use today's own typical (`sheet()`'s median 15-min |delta|, A478's typical points per lot) or existing named constants.
- **Spec clarifications used here:**
  - Knob 2 reads `sheet()`'s rolling last 15 minutes (the same yardstick the sheet already uses and tests), not a separately aligned 15-minute bar.
  - Knob 6 (OI Flow %) is `None` in this version, with why "the OI Flow tab reads the live chain; a replay frame has none". The spec allows a missing knob.
  - "At the extreme" names big prints and the absorbed flag. Naming the footprint marks waits until the replay passes, since they carry no vote.
  - The map's "next level not yet reached" means: the nearest level beyond the day's extreme so far, in the move's way. If no level is left ahead, it counts as reached, so no skip.

---

### Task 1: The map (`_accept`, `map_at`)

**Files:**
- Modify: `tapemap/daybook.py`: append after `sheet_lines()` (line ~536, before `WARN = (...)`)
- Test: `tapemap/test_daybook.py`: append

**Interfaces:**
- Consumes: `daybook.M`, `daybook._lv_name(lv, vp) -> [(name, float)]`, `daybook._lvn_zones(nodes) -> ["25,105-25,125f", ...]`
- Produces:
  - `_closes3(fr, i) -> [(t: str, close: float)]`
  - `_accept(closes, hi: float, lo: float) -> (status: str, side: int, since: str | None)`, where status is "INSIDE" / "ACCEPTED" / "REJECTED"
  - `map_at(fr, i: int) -> dict` with keys `open, value, accept, first15, move, next, way, reached, range, adr, band, expect, missing`
  - `next` is `(level: float, name: str)` or `None`

- [ ] **Step 1: Write the failing tests**

Append to `tapemap/test_daybook.py`:

```python
def test_accept_reads_her_3min_closes_against_a_range():
    """Story read, the map: accepted = every 3-min close since the break stayed outside; rejected = one came back."""
    assert daybook._accept([("09:47", 100.0), ("09:50", 101.0)], 105.0, 95.0) == ("INSIDE", 0, None)
    assert daybook._accept([("09:47", 100.0), ("09:50", 106.0), ("09:53", 107.0)], 105.0, 95.0) == ("ACCEPTED", 1, "09:50")
    assert daybook._accept([("09:50", 106.0), ("09:53", 104.0)], 105.0, 95.0) == ("REJECTED", 1, "09:53")
    assert daybook._accept([("09:50", 106.0), ("09:53", 104.0), ("09:56", 94.0)], 105.0, 95.0) == ("ACCEPTED", -1, "09:56")


def test_map_at_states_the_open_acceptance_next_level_and_expectation():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    i = fr["mins"].index("13:10")
    m = daybook.map_at(fr, i)
    assert set(m) >= {"open", "value", "accept", "first15", "move", "next", "way", "reached", "range", "adr", "band", "expect", "missing"}
    assert m["accept"]["status"] in ("INSIDE", "ACCEPTED", "REJECTED")
    assert m["expect"].startswith(("rotation inside value", "a trend", "a move to value's other edge", "no expectation yet"))
    assert m["adr"] == 300.0
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd tapemap && python -m pytest -q test_daybook.py -k "accept or map_at"`
Expected: FAIL with `AttributeError: module 'daybook' has no attribute '_accept'`

- [ ] **Step 3: Write the implementation**

Append to `tapemap/daybook.py` after `sheet_lines()`:

```python
# ---- THE STORY READ (spec docs/superpowers/specs/2026-11-20-story-read-design.md, approved 20 Nov) -------------------
# Her order (method doc §3): where is price (the MAP) -> who is pushing (the ENGINE, at the map's levels) -> the CLOCK.
# It says what each signal is FOR and skips only when map, structure, a fed push and no absorption all agree (§3).

def _closes3(fr, i):
    """Her 3-min bar closes up to minute i: [(t, close)] at the minutes where (M - 09:15) % 3 == 2."""
    return [(t, fr["fut"][j]) for j, t in enumerate(fr["mins"][:i + 1])
            if (M(t) - 555) % 3 == 2 and fr["fut"][j] is not None]


def _accept(closes, hi, lo):
    """Her 3-min closes against [lo, hi] -> (status, side, since). ACCEPTED: every close since the break stayed outside on
    `side`; REJECTED: a close came back inside after being outside (`side` = the side it came back from); INSIDE: never out."""
    st, side, since, out = "INSIDE", 0, None, False
    for t, c in closes:
        s = 1 if c > hi else -1 if c < lo else 0
        if s and (not out or s != side):
            out, side, since, st = True, s, t, "ACCEPTED"
        elif not s and out:
            out, since, st = False, t, "REJECTED"
    return st, side, since


def map_at(fr, i):
    """THE MAP at minute i (spec §1): yesterday's value, the open, acceptance on her 3-min closes, the first 15, the next
    level in the move's way and the way there, the day's range vs ADR, the band width -> the expectation. Causal."""
    mins, fut = fr["mins"], fr["fut"]
    fhi, flo = fr.get("fhi") or fut, fr.get("flo") or fut
    cx = fr.get("ctx") or {}
    vp, miss = cx.get("vp") or {}, []
    c3 = _closes3(fr, i)
    vah, val = vp.get("vah"), vp.get("val")
    op = next((x for x in fut if x is not None), None)
    if isinstance(vah, (int, float)) and isinstance(val, (int, float)):
        st, sd_, since = _accept(c3, vah, val)
        where = None if op is None else "above" if op > vah else "below" if op < val else "inside"
    else:
        st, sd_, since, where = None, 0, None, None
        miss.append("yesterday's value area: could not check — no profile for yesterday")
    j15 = [j for j, x in enumerate(mins[:i + 1]) if x < "09:30"]
    if len(j15) >= 10:
        hi15, lo15 = max(fhi[j] for j in j15), min(flo[j] for j in j15)
        s15 = _accept([c for c in c3 if c[0] >= "09:30"], hi15, lo15)
    else:
        hi15 = lo15 = None
        s15 = (None, 0, None)
        miss.append("first 15: could not check — under 10 minutes of 09:15–09:29")
    ms = fr.get("mstate") or []
    row = ms[i] if len(ms) == len(mins) else {}
    D = (row.get("dir") if row.get("conf") else 0) or (sd_ if st == "ACCEPTED" else 0) or (s15[1] if s15[0] == "ACCEPTED" else 0)
    hiD = max(x for x in fhi[:i + 1] if x is not None)
    loD = min(x for x in flo[:i + 1] if x is not None)
    lv = _lv_name(cx.get("levels"), vp)
    if D > 0:
        ahead = sorted((v, n) for n, v in lv if v > hiD)
    elif D < 0:
        ahead = sorted(((v, n) for n, v in lv if v < loD), reverse=True)
    else:
        ahead = []
    nxt = ahead[0] if ahead else None
    way = None
    if nxt:
        a_, b_ = sorted((fut[i], nxt[0]))
        hvn = [x["p"] for x in vp.get("nodes") or () if x.get("kind") == "HVN" and a_ < x["p"] < b_]
        thin = any(float(z.split("-")[0].replace(",", "")) < b_ and float(z.split("-")[1].rstrip("f").replace(",", "")) > a_
                   for z in _lvn_zones(vp.get("nodes")))
        way = f"an HVN at {hvn[0]:,.0f}f (slow)" if hvn else "thin air (LVN)" if thin else "no node"
    reached = [n for n, v in lv if loD <= v <= hiD]
    adr = fr.get("adr")
    if adr is None:
        try:
            import execute
            adr = execute.adr_of(fr.get("day"))
        except Exception as e:                       # noqa: BLE001 -- display only; said, never zero
            miss.append(f"ADR: could not check — {type(e).__name__}")
    band = (row.get("vol") or {}).get("word") or None
    if band is None:
        miss.append("band width vs recent days: could not check — no market-state row")
    arrow = {1: "▲", -1: "▼"}.get(D, "")
    if st == "INSIDE" and s15[0] != "ACCEPTED":
        expect = f"rotation inside value {val:,.0f}–{vah:,.0f}f"
    elif D and (st == "ACCEPTED" or s15[0] == "ACCEPTED"):
        expect = f"a trend {arrow} to {nxt[1]} {nxt[0]:,.0f}f" if nxt else f"a trend {arrow}, no level left ahead"
    elif st == "REJECTED":
        expect = f"a move to value's other edge {(val if sd_ > 0 else vah):,.0f}f"
    else:
        expect = "no expectation yet"
    return {"open": {"px": op, "where": where}, "value": {"vah": vah, "val": val, "poc": vp.get("poc")},
            "accept": {"status": st, "side": sd_, "since": since},
            "first15": {"hi": hi15, "lo": lo15, "status": s15[0], "side": s15[1], "since": s15[2]},
            "move": D, "next": nxt, "way": way, "reached": reached, "range": round(hiD - loD),
            "adr": None if adr is None else round(adr, 1), "band": band, "expect": expect, "missing": miss}
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd tapemap && python -m pytest -q test_daybook.py`
Expected: all pass (the earlier 7 plus the 2 new ones).

- [ ] **Step 5: Stop, no commit**

List the changed files (`daybook.py`, `test_daybook.py`). Do not commit (her word needed).

---

### Task 2: The engine, the skip, and `read_at` / `read_lines`

**Files:**
- Modify: `tapemap/daybook.py`: append after `map_at()`
- Test: `tapemap/test_daybook.py`: append

**Interfaces:**
- Consumes:
  - `map_at(fr, i)` (Task 1)
  - `sheet(fr, upto) -> {ok, upto, pieces: {flow: {state, follow, side}, writers: {c, p}, ...}}`
  - `fr["legs"]["day"]["fut_oi"][i] -> {"word"} | None`
  - `fr["ctx"]["bada"] -> [{"time", "side", "lots", "p"}]`
  - `fr["pushes"] -> [{"m", "dir", "ans", "am_m"}]`
  - `fr["nf"]`, `fr["sx"]`, `fr["bnf"] -> [float | None]`
  - `fr["exec"]["b3"] -> [[t, vwap, sigma]]`
- Produces:
  - `KNOBS` (tuple of 9 names)
  - `skip_rule(S: int, D: int, map_out: bool, next_reached: bool, k: dict) -> (bool, dict)`
  - `read_at(fr, upto: str | None = None, side: str | None = None) -> dict` with keys `ok, upto, map, knobs, why, lean, extreme, clock, so, skip, legs, wrong_if, missing`
  - `read_lines(r: dict) -> [str]` starting with `MAP`, `ENGINE`, `CLOCK`, `SO`, `WRONG`

- [ ] **Step 1: Write the failing tests**

Append to `tapemap/test_daybook.py`:

```python
def _k(D, **over):
    k = {n: D for n in daybook.KNOBS}
    k.update(over)
    return k


def test_skip_rule_needs_every_leg_and_any_one_failing_keeps_the_signal():
    """Spec §3: map out + not reached, structure, fed push, not absorbed, the rest leaning with the move -- all, or no skip."""
    assert daybook.skip_rule(-1, 1, True, False, _k(1))[0] is True
    assert daybook.skip_rule(-1, 1, False, False, _k(1))[0] is False          # map: not accepted / not out
    assert daybook.skip_rule(-1, 1, True, True, _k(1))[0] is False            # map: next level already reached
    assert daybook.skip_rule(-1, 1, True, False, _k(1, structure=0))[0] is False
    assert daybook.skip_rule(-1, 1, True, False, _k(1, push=0))[0] is False
    assert daybook.skip_rule(-1, 1, True, False, _k(1, paid=-1))[0] is False  # absorbed at her zone
    rest_even = _k(1, writers=0, fut_oi=0, oi_flow=None, big_prints=0, pushes=0, indices=0)
    assert daybook.skip_rule(-1, 1, True, False, rest_even)[0] is False       # the rest do not lean with the move
    assert daybook.skip_rule(1, 1, True, False, _k(1))[0] is False            # not a fade against the move
    assert daybook.skip_rule(-1, 0, True, False, _k(0))[0] is False           # no move


def test_read_at_never_reads_past_upto():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    a = daybook.read_at(fr, "13:10", "SELL")
    for j, t in enumerate(fr["mins"]):
        if t > "13:10":
            for key in ("fut", "fhi", "flo", "delta", "oi", "nf", "sx"):
                if j < len(fr.get(key) or ()):
                    fr[key][j] = 1.0
    b = daybook.read_at(fr, "13:10", "SELL")
    assert a == b and a["ok"] and a["upto"] == "13:10"


def test_read_lines_says_map_engine_clock_so_and_counts_not_percent():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    r = daybook.read_at(fr, "13:10", "BUY")
    lines = daybook.read_lines(r)
    assert [x.split()[0] for x in lines[:5]] == ["MAP", "ENGINE", "CLOCK", "SO", "WRONG"]
    assert "%" not in " ".join(lines)
    assert r["knobs"]["oi_flow"] is None and any("OI Flow" in m for m in r["missing"])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `cd tapemap && python -m pytest -q test_daybook.py -k "skip_rule or read_at or read_lines"`
Expected: FAIL with `AttributeError: module 'daybook' has no attribute 'KNOBS'`

- [ ] **Step 3: Write the implementation**

Append to `tapemap/daybook.py` after `map_at()`:

```python
KNOBS = ("structure", "push", "paid", "writers", "fut_oi", "oi_flow", "big_prints", "pushes", "indices")
_UPW = ("fresh longs", "short covering")


def _sg(x):
    return 1 if x > 0 else -1 if x < 0 else 0


def skip_rule(S, D, map_out, next_reached, k):
    """The OBVIOUS SKIP (spec §3): a fade (S = -1 SELL / +1 BUY) against the move D is skipped only when ALL hold -> (skip, legs)."""
    rest = KNOBS[3:]
    legs = {"map": bool(D) and S == -D and map_out and not next_reached,
            "structure": bool(D) and k.get("structure") == D,
            "push": bool(D) and k.get("push") == D,
            "paid": bool(D) and k.get("paid") != -D,
            "rest": bool(D) and sum(k.get(n) == D for n in rest) > sum(k.get(n) == -D for n in rest)}
    return all(legs.values()), legs


def read_at(fr, upto=None, side=None):
    """THE STORY READ at `upto` (spec): the map, the nine knobs (▲ +1 / ▼ -1 / even 0 / None = could not check), the lean
    count, the clock, what the signal `side` ("SELL" / "BUY" / None) is FOR, and the obvious skip. Pure but `execute.adr_of`
    when fr["adr"] is not set; causal: minutes <= upto only."""
    sh = sheet(fr, upto)
    if not sh.get("ok"):
        return {"ok": False, "why": sh.get("why"), "upto": upto}
    mins, t = fr["mins"], sh["upto"]
    i = mins.index(t)
    m, miss = map_at(fr, i), []
    D = m["move"]
    ms = fr.get("mstate") or []
    row = ms[i] if len(ms) == len(mins) else {}
    fl, wr = sh["pieces"]["flow"], sh["pieces"]["writers"]
    k, why = {}, {}
    # 1 structure
    k["structure"] = ((row.get("dir") or 0) if row.get("conf") else 0) if row else None
    why["structure"] = row.get("word") or "no market-state row"
    # 2 push, 3 paid / absorbed (her zone from her 3-min bands, as sheet() reads them)
    read = fl.get("follow") is not None
    quiet = (fl.get("state") or "").startswith("no real push")
    k["push"] = fl["side"] if read else 0 if quiet else None
    why["push"] = fl.get("state")
    b3 = [b for b in ((fr.get("exec") or {}).get("b3") or ()) if b[0] <= t]
    z = (fr["fut"][i] - b3[-1][1]) / b3[-1][2] if b3 and b3[-1][2] else None
    at_zone = z is not None and abs(z) >= 2 and _sg(z) == fl.get("side")
    k["paid"] = (fl["side"] if fl["follow"] else -fl["side"] if at_zone else 0) if read else 0 if quiet else None
    why["paid"] = "paid" if fl.get("follow") else "absorbed at her zone" if read and at_zone else "absorbed" if read else "no push"
    # 4 writers (sheet's states)
    c, p = wr.get("c"), wr.get("p")
    off, on = ("COVERING", "STOPPED"), ("WRITING", "BACK")
    k["writers"] = None if c is None or p is None else 1 if c in off and p in on else -1 if p in off and c in on else 0
    why["writers"] = f"calls {c or '?'} · puts {p or '?'}"
    # 5 futures OI (legs' 30-min quadrant with its floor)
    fo = ((fr.get("legs") or {}).get("day") or {}).get("fut_oi") or []
    q = fo[i] if i < len(fo) else "missing"
    k["fut_oi"] = None if q == "missing" else 0 if q is None else 1 if q["word"] in _UPW else -1
    why["fut_oi"] = "no futures-OI read" if q == "missing" else "under the 30-min floor" if q is None else q["word"]
    # 6 OI Flow % -- not in a replay frame (plan clarification)
    k["oi_flow"] = None
    why["oi_flow"] = "not in a replay frame"
    miss.append("OI Flow %: could not check — the OI Flow tab reads the live chain; a replay frame has none")
    # 7 big prints in the last 30 min
    now = M(t)
    bp = [x for x in (fr.get("ctx") or {}).get("bada") or () if x.get("time") and now - 30 < M(x["time"]) <= now]
    k["big_prints"] = _sg(sum((x.get("side") or 0) * (x.get("lots") or 0) for x in bp))
    why["big_prints"] = ", ".join(f"{x['time']} {'buyer' if (x.get('side') or 0) > 0 else 'seller'} {x.get('lots')} at "
                                  f"{x.get('p') or 0:,.0f}f" for x in bp[-3:]) or "none in 30 min"
    # 8 pushes answered (TOOT = went through with the push; TIKI = held against it), known by now
    pu = [x for x in fr.get("pushes") or () if x.get("am_m") is not None and x["am_m"] <= now and now - 30 < x.get("m", -99) <= now]
    k["pushes"] = _sg(sum(x["dir"] if x.get("ans") == "TOOT" else -x["dir"] if x.get("ans") == "TIKI" else 0 for x in pu))
    why["pushes"] = f"{len(pu)} answered pushes in 30 min" if pu else "none in 30 min"

    # 9 three indices: NIFTY and SENSEX over 30 min (BANKNIFTY a witness, named only)
    def ch(key):
        s = fr.get(key) or []
        return None if i >= len(s) or i < 30 or s[i] is None or s[i - 30] is None else _sg(s[i] - s[i - 30])
    a_, b_, w_ = ch("nf"), ch("sx"), ch("bnf")
    k["indices"] = None if a_ is None or b_ is None else a_ if a_ == b_ else 0
    why["indices"] = f"NIFTY {a_} · SENSEX {b_} · BANKNIFTY {w_ if w_ is not None else 'not read'} (witness)"
    for n in KNOBS:
        if k[n] is None and n != "oi_flow":
            miss.append(f"{n}: could not check — {why[n]}")
    lean = {"up": sum(v == 1 for v in k.values()), "down": sum(v == -1 for v in k.values()),
            "even": sum(v == 0 for v in k.values()), "not_read": sum(v is None for v in k.values())}
    # the skip and what the signal is FOR
    S = {"SELL": -1, "BUY": 1}.get(side or "", 0)
    out_ = ((m["accept"]["status"] == "ACCEPTED" and m["accept"]["side"] == D)
            or (m["first15"]["status"] == "ACCEPTED" and m["first15"]["side"] == D))
    skip, legs = skip_rule(S, D, out_, m["next"] is None, k)
    with_ = sum(v == D for v in k.values()) if D else 0
    against = sum(v == -D for v in k.values()) if D else 0
    if not S:
        so = "no signal: the read only"
    elif skip:
        so = f"OBVIOUS SKIP — a fade against an accepted, fed move still travelling to {m['next'][1]} {m['next'][0]:,.0f}f"
    elif D and S == -D and k["structure"] == D and with_ > against and k["paid"] != -D:
        so = "PULLBACK TRADE — the move is one-sided; target u1 / d1, not the far band"
    elif D and S == D:
        so = "WITH THE MOVE — target the next level"
    else:
        so = "THE TURN — target VWAP, then the far band"
    wrong = (f"the move's structure breaks ({row.get('line')})" if row.get("line") and (skip or so.startswith("PULLBACK"))
             else "a new extreme past the signal's stop")
    op = m["open"]["px"]
    clock = {"t": t, "range": m["range"], "adr": m["adr"],
             "moved": None if op is None else {1: "up from the open", -1: "down from the open", 0: "flat"}[_sg(fr["fut"][i] - op)]}
    return {"ok": True, "upto": t, "map": m, "knobs": k, "why": why, "lean": lean,
            "extreme": {"big_prints": why["big_prints"], "absorbed_at_zone": bool(at_zone and read and fl.get("follow") is False)},
            "clock": clock, "so": so, "skip": skip, "legs": legs, "wrong_if": wrong, "missing": m["missing"] + miss}


def read_lines(r):
    """The story read in her words: MAP / ENGINE / CLOCK / SO / WRONG IF (+ MISSING)."""
    if not r.get("ok"):
        return [f"STORY READ: {r.get('why')}"]
    m, k, w, L = r["map"], r["knobs"], r["why"], r["lean"]
    arr = {1: "▲", -1: "▼", 0: "even", None: "not read"}
    acc, f15 = m["accept"], m["first15"]
    lines = [f"MAP      opened {m['open']['where'] or '?'} yesterday's value · {acc['status'] or '?'}"
             + (f" {arr[acc['side']]} since {acc['since']}" if acc["since"] else "")
             + (f" · first 15 {f15['status'].lower()} {arr[f15['side']]}" if f15["status"] else "")
             + f" · range {m['range']} of ADR {m['adr']} · bands {m['band'] or '?'} · way: {m['way'] or '—'}"
             + f" · EXPECT {m['expect']}",
             f"ENGINE   {L['up']} ▲ · {L['down']} ▼ · {L['even']} even · {L['not_read']} not read: "
             + " · ".join(f"{n} {arr[k[n]]} ({w[n]})" for n in KNOBS if n != "oi_flow"),
             f"CLOCK    {r['clock']['t']} · range {r['clock']['range']} of ADR {r['clock']['adr']} · {r['clock']['moved'] or '?'}",
             f"SO       {r['so']}",
             f"WRONG IF {r['wrong_if']}"]
    return lines + [f"MISSING  {x}" for x in r["missing"]]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `cd tapemap && python -m pytest -q test_daybook.py test_jarvis_voice.py test_jarvis_agent.py test_jarvis_cmd.py`
Expected: all pass. The new tests pass, and nothing that uses `sheet()` changes.

- [ ] **Step 5: Stop, no commit**

List the changed files. Do not commit.

---

### Task 3: The replay on 14 days, against the pass bar

**Files:**
- Create: `tapemap/tools/review/story_read_replay.py`
- Modify: `tapemap/docs/live/NOTEPAD.md`: append one row with the result

**Interfaces:**
- Consumes:
  - `daybook.read_at(fr, upto, side)`, `daybook.read_lines(r)` (Task 2)
  - `jarvis.build(day, "NIFTY", None, fill=True)`
  - `execute.for_frame(fr) -> {ok, signals: [{t, side, px, b}], results: [{t, side, pts, best, stop}]}`
  - `execute.adr_of(day)`, `execute.HM`, `execute.M`
- Produces: a printed table per signal, the pass-bar verdict, and `--lines` to print the full story at each signal.

- [ ] **Step 1: Write the script**

Create `tapemap/tools/review/story_read_replay.py`:

```python
"""The story read (spec docs/superpowers/specs/2026-11-20-story-read-design.md) at every plan signal on the replayed NIFTY
days, scored by execute's own per-signal result (her stop at the extreme, else held to 15:00).

PASS BAR, stated in the spec before any run: (a) the skipped signals' points sum below zero; (b) no skipped signal had a
best move >= 150 pts; (c) under 15 skipped rows = INCONCLUSIVE (shown, logged forward, not live). Fail (a) or (b) = DEAD.
Counts only, never a rate. Read-only: run after 15:40 IST, never against her live server.

    python tools/review/story_read_replay.py [--lines] [YYYY-MM-DD ...]"""
import collections
import sys

sys.path.insert(0, ".")
import daybook  # noqa: E402
import execute  # noqa: E402
import jarvis  # noqa: E402

DAYS = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-11", "2026-11-12",
        "2026-11-13", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]


def main(argv):
    show = "--lines" in argv
    days = [a for a in argv if a[:2] == "20"] or DAYS
    G = collections.defaultdict(list)
    for day in days:
        fr = jarvis.build(day, "NIFTY", None, fill=True)
        ex = execute.for_frame(fr)
        if not ex.get("ok"):
            print(day, "could not check —", ex.get("why"))
            continue
        fr["exec"], fr["adr"] = ex, execute.adr_of(day)
        res = {(r["t"], r["side"]): r for r in ex.get("results") or ()}
        for s in ex["signals"]:
            up = execute.HM(execute.M(s["t"]) + 2)
            r = daybook.read_at(fr, up, s["side"])
            o = res.get((s["t"], s["side"])) or {}
            g = "could not read" if not r.get("ok") else "SKIP" if r["skip"] else r["so"].split(" — ")[0]
            G[g].append(dict(day=day, t=up, side=s["side"], pts=o.get("pts"), best=o.get("best"), stop=o.get("stop")))
            lean = r.get("lean") or {}
            print(f"{day} {up} {s['side']:4} {s['px']:,.0f}f plan {s.get('b') or '—':5} | {g:16} | "
                  f"{lean.get('up', '?')}▲ {lean.get('down', '?')}▼ {lean.get('even', '?')}= | "
                  f"pts {o.get('pts')} best {o.get('best')} stop {o.get('stop')}")
            if show and r.get("ok"):
                print("    " + "\n    ".join(daybook.read_lines(r)))
    print()
    for g, rows in sorted(G.items()):
        pts = [x["pts"] for x in rows if x["pts"] is not None]
        print(f"{g}: {len(rows)} signals · stopped {sum(1 for x in rows if x['stop'])} · points {sum(pts):+,.0f} · "
              f"best >= 150 on {sum(1 for x in rows if (x['best'] or 0) >= 150)}")
    sk = G.get("SKIP", [])
    a = sum(x["pts"] for x in sk if x["pts"] is not None) < 0
    b = not any((x["best"] or 0) >= 150 for x in sk)
    verdict = ("DEAD (a)" if not a else "DEAD (b)" if not b else "INCONCLUSIVE (c): under 15 skipped rows" if len(sk) < 15
               else "PASSES (a), (b), (c)")
    print(f"\nPASS BAR on {len(sk)} skipped: (a) points below zero {'✓' if a else '✗'} · (b) no best >= 150 {'✓' if b else '✗'} → {verdict}")


if __name__ == "__main__":
    main(sys.argv[1:])
```

- [ ] **Step 2: Check one day first, with the full story at each signal**

Run (after 15:40 IST): `cd tapemap && python tools/review/story_read_replay.py --lines 2026-11-20`
Expected: 4 signals. Each prints its row plus MAP / ENGINE / CLOCK / SO / WRONG IF lines, and nothing raises. Read 10:59 by hand against the spec's example: accepted above VAH 25,436f, next PDH 25,535f. If a line is wrong, fix `map_at` / `read_at` and rerun the Task 1–2 tests before going on.

- [ ] **Step 3: Run all 14 days**

Run: `cd tapemap && python tools/review/story_read_replay.py > ../story_read_replay.txt`
Expected: 52 signal rows, the group sums, and one PASS BAR line.

- [ ] **Step 4: Log the result in NOTEPAD**

Append one row to `tapemap/docs/live/NOTEPAD.md`:
- the next free A-number, the date, and her words ("Spec approved");
- the PASS BAR line copied verbatim, plus each group's counts and points;
- the skipped signals by day and time, with their points and best move;
- "Nothing live changed; anything live waits for her word on this result."

- [ ] **Step 5: Stop, no commit**

List the changed and created files. Do not commit. Report the PASS BAR line and the skipped rows to her.
