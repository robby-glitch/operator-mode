# The DAY STORY Button Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A DAY STORY button on the Jarvis page that gives the day read, says what changed since her last read, and keeps her past reads one click away.

**Architecture:** `daybook.dayread` hands over its facts as values; `daybook.dayread_changes` rebuilds the read at the minute of her last read and lists only what differs. `jarvis_cmd` saves the minute of each `day read` in the day's command log and state (`reads`), so a restart keeps them. The page adds one button and a row of past-read minutes; a click on one sends `day read till HH:MM`.

**Tech Stack:** Python 3 standard library, pytest; the page is one static HTML file with plain JavaScript. No new dependency.

**Spec:** `docs/superpowers/specs/2026-11-23-day-story-button-design.md` (approved by Mary 23 Nov; her later word "i should be able to see those reads ok in that box the past reads" is in it).

## Global Constraints

- Display only, `[I]`. No signal, no gate, no order path. No registered setup is touched.
- No new threshold: every comparison in the change block is "is it a different value".
- No look-ahead: the earlier read is `dayread(fr, since)`; no line may carry a time later than the read's `upto`.
- A value not read at either time is written "not read", never guessed, never a zero.
- Never a percentage, odds, hit rate or confidence.
- Every price level carries `s` or `f`.
- Walls are compared by strike only, never by OI.
- `day read till HH:MM` is a look back: no change block, and it is not a read of hers.
- Light mode only on the page; the page's own styles; no new library.
- Replays never run on weekdays 09:00-15:45. Never start or restart the live server.
- **No `git commit`.** The owner commits on her word; these files hold her other uncommitted work. Change only the lines named; nothing else may be reformatted. After editing, diff each file against its snapshot and restore any line you did not mean to change.
- Run tests from `C:\Users\kaam\Desktop\operator mode\tapemap`. Do not run the full suite inside a task; Task 4 does.

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `daybook.py` | `_dr_chapter` (two keys), new `_dr_walls`, `_dr_stands` (uses it), `dayread` (`facts`), new `_dr_short`, `dayread_changes` | the facts and the change block |
| `test_daybook.py` | append tests | facts, each kind of change |
| `jarvis_cmd.py` | `PERSIST`, `_s`, `_step`, the `dayread` handler | the minutes of her reads |
| `test_jarvis_cmd.py` | one assertion changed, one test added | the reads and the block |
| `docs/kahani/review/mockup/jarvis3.html` | one button, one row, two small functions | the button and the past reads |
| `docs/live/NOTEPAD.md` | entry A506 | the record |

---

### Task 1: the day read's facts and `daybook.dayread_changes`

**Files:**
- Modify: `daybook.py` (`_dr_chapter` about line 890; `_dr_stands` about line 951; `dayread` about line 1018; new code above the last `if __name__ == "__main__":` block)
- Test: `test_daybook.py` (append at the end)

**Interfaces:**
- Consumes: `daybook.dayread(fr, upto=None)` as it is now: `{ok, idx, day, upto, expiry, chapters, together, stands, read, gaps, lines}`; a chapter dict has `from_t, to_t, kind, dir, name, from_f, to_f, pts, ...`; `sheet()["cond"]`, `sheet()["pieces"]["writers"]["c" | "p"]` (state words or None); `day()["writers_now_near_atm"]`, `day()["now"]["spot_s"]`; `fr["ctx"]["bada"]`. Test helpers already in `test_daybook.py`: `FR`, `_row`, `_leg_fr`, `STOP_BACK`.
- Produces: `dayread(...)["facts"] = {"price_f", "low_f", "high_f", "verdict", "dir", "defend", "other", "cond", "wall_up", "wall_dn", "prints", "expiry"}`; `daybook.dayread_changes(fr, since: "HH:MM", new: dict) -> list[str]`.

- [ ] **Step 1: Write the failing tests** (append to `test_daybook.py`)

```python
# ---- A506 THE DAY STORY: the day read's facts, and what changed since her last read -----------------------------------

def test_day_read_hands_over_its_facts():
    r = daybook.dayread(FR, "11:00")
    f = r["facts"]
    assert set(f) == {"price_f", "low_f", "high_f", "verdict", "dir", "defend", "other", "cond", "wall_up", "wall_dn", "prints", "expiry"}
    assert f["price_f"] == r["chapters"][-1]["to_f"] and f["low_f"] <= f["price_f"] <= f["high_f"]
    assert f["low_f"] == min(c["low_f"] for c in r["chapters"]) and f["high_f"] == max(c["high_f"] for c in r["chapters"])
    assert f["wall_up"].endswith("s") and f["wall_dn"].endswith("s")
    assert any(f["wall_up"] in x and f["wall_dn"] in x for x in r["stands"] if x.startswith("WALLS"))     # the WALLS line's own strikes
    assert all(p["time"] <= "11:00" for p in f["prints"]) and f["expiry"] is None
    g = daybook.dayread(_leg_fr(STOP_BACK))["facts"]
    assert (g["dir"], g["defend"], g["other"]) == (-1, "STOPPED", "BACK") and g["verdict"].startswith("TURN FORMING")
    assert g["cond"] == {"stopped": True, "back": True, "against_followed": False} and g["wall_up"] is None and g["prints"] == []


def _fake_read(upto, pts=-140, **facts):
    base = {"price_f": 25484, "low_f": 25471, "high_f": 26000, "verdict": "Mixed: the pieces do not line up — wait.", "dir": -1,
            "defend": "WRITING", "other": "STOPPED", "cond": {"stopped": False, "back": False, "against_followed": False},
            "wall_up": "25,600s", "wall_dn": "25,400s", "prints": [{"time": "11:45", "side": 1, "lots": 319, "p": 25550.0}],
            "expiry": "EXPIRY DAY"}
    ch = {"from_t": "11:15", "to_t": upto, "kind": "MOVE", "dir": -1, "name": "MOVE DOWN", "from_f": 25624, "to_f": 25624 + pts, "pts": pts}
    return {"ok": True, "upto": upto, "chapters": [ch], "facts": dict(base, **facts)}


def test_day_read_changes_lists_only_what_differs(monkeypatch):
    old = _fake_read("12:55")
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: old)
    new = _fake_read("14:18", pts=-171, price_f=25453, low_f=25402,
                     verdict="TURN FORMING against the down-leg (writers turning + push absorbed).", defend="STOPPED", other="BACK",
                     cond={"stopped": True, "back": True, "against_followed": False}, wall_up="25,500s",
                     prints=[{"time": "11:45", "side": 1, "lots": 319, "p": 25550.0}, {"time": "13:05", "side": -1, "lots": 2059, "p": 25158.0}],
                     expiry="EXPIRY UNWIND after 14:00")
    assert daybook.dayread_changes({}, "12:55", new) == [
        "CHANGED SINCE 12:55 (your last read)",
        "PRICE     25,484f → 25,453f (-31) · new day low 25,402f",
        "RUNNING   11:15 MOVE DOWN: -140 → -171",
        "VERDICT   was Mixed: the pieces do not line up — wait. → now TURN FORMING against the down-leg (writers turning + push absorbed).",
        "CALL WRITERS  WRITING → STOPPED",
        "PUT WRITERS  STOPPED → BACK",
        "COND 1    call writers stop or cover: NOT YET → HAPPENED",
        "COND 2    put writers back or writing: NOT YET → HAPPENED",
        "WALLS     above 25,600s → 25,500s",
        "NEW PRINT 13:05 seller 2,059 lots at 25,158f",
        "EXPIRY    EXPIRY DAY → EXPIRY UNWIND after 14:00"]
    assert daybook.dayread_changes({}, "12:55", _fake_read("14:18")) == ["nothing changed since 12:55"]
    assert daybook.dayread_changes({}, "14:18", _fake_read("14:18")) == ["nothing changed since 14:18 (the same minute)"]
    got = daybook.dayread_changes({}, "12:55", _fake_read("14:18", verdict=None, defend=None, wall_dn=None))
    assert "VERDICT   was Mixed: the pieces do not line up — wait. → now not read" in got            # not read is said, never guessed
    assert "CALL WRITERS  WRITING → not read" in got and "WALLS     below 25,400s → not read" in got
    turned = daybook.dayread_changes({}, "12:55", _fake_read("14:18", dir=1))                        # the leg itself changed side
    assert "LEG       was down-leg → now up-leg" in turned
    assert not any(x.startswith(("COND", "CALL WRITERS", "PUT WRITERS")) for x in turned)
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": False, "why": "could not check — no minute at or before 09:00"})
    assert daybook.dayread_changes({}, "09:00", new) == [
        "CHANGED SINCE 09:00: could not rebuild that read — could not check — no minute at or before 09:00"]
    assert daybook.dayread_changes({}, "12:55", {"ok": False, "why": "x"}) == []


def test_day_read_changes_on_the_fixture_names_new_chapters_and_prints_with_no_look_ahead():
    new = daybook.dayread(FR)
    ch = daybook.dayread_changes(FR, "11:00", new)
    assert ch[0] == "CHANGED SINCE 11:00 (your last read)"
    assert ch[1].startswith("PRICE     ") and "new day low" in ch[1]
    news = [x for x in ch if x.startswith("NEW       ")]
    assert news and news[-1].startswith(f"NEW       {new['chapters'][-1]['from_t']}")
    assert "NEW PRINT 12:40 seller 504 lots at 25,199f" in ch
    for x in ch:
        assert all(m <= new["upto"] for m in re.findall(r"\d\d:\d\d", x)), x
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `python -m pytest -q test_daybook.py -k "facts or changes"`
Expected: 3 failed (`KeyError: 'facts'`, `AttributeError: module 'daybook' has no attribute 'dayread_changes'`).

- [ ] **Step 3: `_dr_chapter` carries its low and high**

In `daybook.py`, in the dict `_dr_chapter` returns, add two keys beside `"rows": len(rows)`:

```python
            "low_f": min(r["low_f"] for r in rows), "high_f": max(r["high_f"] for r in rows),
```

- [ ] **Step 4: one helper picks the walls**

Add directly above `def _dr_stands(`:

```python
def _dr_walls(dy):
    """The wall above and below spot, as the WALLS line picks them: among the strikes day() lists, the one with the most call
    OI at or above spot and the one with the most put OI at or below. -> (up, lo), each a writers row or None (not read)."""
    ws = (dy.get("writers_now_near_atm") or []) if dy.get("ok") else []
    spot = (dy.get("now") or {}).get("spot_s") if dy.get("ok") else None
    if not ws or not spot:
        return None, None
    up = [w for w in ws if float(w["strike_s"]) >= spot and w.get("calls_lakh") is not None]
    lo = [w for w in ws if float(w["strike_s"]) <= spot and w.get("puts_lakh") is not None]
    return (max(up, key=lambda w: w["calls_lakh"]) if up else None), (max(lo, key=lambda w: w["puts_lakh"]) if lo else None)
```

In `_dr_stands`, replace these nine lines:

```python
    up = [w for w in ws if float(w["strike_s"]) >= spot and w.get("calls_lakh") is not None]
    lo = [w for w in ws if float(w["strike_s"]) <= spot and w.get("puts_lakh") is not None]
    bits = []
    if up:
        w = max(up, key=lambda w: w["calls_lakh"])
        bits.append(f"above {k(w)} calls {w['calls_lakh']}L ({ch(w.get('calls_chg15'))})")
    if lo:
        w = max(lo, key=lambda w: w["puts_lakh"])
        bits.append(f"below {k(w)} puts {w['puts_lakh']}L ({ch(w.get('puts_chg15'))})")
```

with:

```python
    up, lo = _dr_walls(dy)
    bits = []
    if up:
        bits.append(f"above {k(up)} calls {up['calls_lakh']}L ({ch(up.get('calls_chg15'))})")
    if lo:
        bits.append(f"below {k(lo)} puts {lo['puts_lakh']}L ({ch(lo.get('puts_chg15'))})")
```

- [ ] **Step 5: `dayread` returns `facts`**

In `dayread`, directly above the line that starts `lines = (list(st["header"])`, add:

```python
    wu, wl = _dr_walls(dy)                           # A506: what the lines say, as values, for dayread_changes
    wr = ((sh.get("pieces") or {}).get("writers") or {}) if sh.get("ok") else {}
    dk, ok_ = ("p", "c") if D > 0 else ("c", "p")
    sk = lambda w: None if w is None else f"{float(w['strike_s']):,.0f}s"  # noqa: E731
    bada = (fr.get("ctx") or {}).get("bada")
    facts = {"price_f": chs[-1]["to_f"], "low_f": min(c["low_f"] for c in chs), "high_f": max(c["high_f"] for c in chs),
             "verdict": sh["read"][-1].replace("VERDICT: ", "") if sh.get("ok") else None, "dir": D,
             "defend": wr.get(dk) if D else None, "other": wr.get(ok_) if D else None,
             "cond": {x: ((sh.get("cond") or {}).get(x) if sh.get("ok") else None) for x in ("stopped", "back", "against_followed")},
             "wall_up": sk(wu), "wall_dn": sk(wl),
             "prints": [{"time": x["time"], "side": x["side"], "lots": x.get("lots") or 0, "p": x["p"]}
                        for x in sorted((x for x in bada or () if str(x.get("time") or "99:99") <= t and x.get("p") and x.get("side")),
                                        key=lambda x: x["time"])],
             "expiry": exp.split(" (")[0].replace("EXPIRY   ", "") if exp else None}
```

Add `"facts": facts` to the dict `dayread` returns, and `facts` to the return list in its docstring.

- [ ] **Step 6: `dayread_changes`**

Add directly above the LAST `if __name__ == "__main__":` block of `daybook.py` (the one with the A502 comment):

```python
# ---- A506 THE DAY STORY (spec docs/superpowers/specs/2026-11-23-day-story-button-design.md, approved 23 Nov) ---------
# Her "if i already asked it before than with the new stroy it should mention what changed from the last read": the read at
# the minute of her last read is rebuilt by code (the day read never looks ahead) and compared with the read now.

def _dr_short(c):
    return f"{c['from_t']}–{c['to_t']} · {c['name']} · {c['from_f']:,}f → {c['to_f']:,}f ({c['pts']:+})"


def dayread_changes(fr, since, new):
    """The day read at `since` (HH:MM, the minute of her last read) against the read `new` -> lines; only what differs is listed.
    Display only, [I]: every comparison is "a different value", never a threshold; a value not read at either time is written
    "not read". [] when `new` is not ok."""
    if not new.get("ok"):
        return []
    if since >= new["upto"]:
        return [f"nothing changed since {since} (the same minute)"]
    old = dayread(fr, since)
    if not old.get("ok"):
        return [f"CHANGED SINCE {since}: could not rebuild that read — {old.get('why')}"]
    a, b, out = old["facts"], new["facts"], []
    nr = lambda v: "not read" if v is None else str(v)  # noqa: E731
    d = b["price_f"] - a["price_f"]
    if d or b["low_f"] < a["low_f"] or b["high_f"] > a["high_f"]:
        out.append(f"PRICE     {a['price_f']:,}f → {b['price_f']:,}f ({d:+})"
                   + (f" · new day low {b['low_f']:,}f" if b["low_f"] < a["low_f"] else "")
                   + (f" · new day high {b['high_f']:,}f" if b["high_f"] > a["high_f"] else ""))
    oc, nc = old["chapters"][-1], new["chapters"]
    same = next((c for c in nc if c["from_t"] == oc["from_t"] and c["kind"] == oc["kind"] and c["dir"] == oc["dir"]), None)
    if same is not None and same is nc[-1]:          # the chapter that was running then is still the running one
        if same["pts"] != oc["pts"]:
            out.append(f"RUNNING   {same['from_t']} {same['name']}: {oc['pts']:+} → {same['pts']:+}")
    else:                                            # it closed, or later swings re-cut it: every chapter that ends after `since`
        out += [f"NEW       {_dr_short(c)}" for c in nc if c["to_t"] > since]
    if a["verdict"] != b["verdict"]:
        out.append(f"VERDICT   was {nr(a['verdict'])} → now {nr(b['verdict'])}")
    leg = lambda D: "up-leg" if D > 0 else "down-leg" if D < 0 else "no leg"  # noqa: E731
    if a["dir"] != b["dir"]:                         # the leg changed side: the writers' roles changed with it, so they are not compared
        out.append(f"LEG       was {leg(a['dir'])} → now {leg(b['dir'])}")
    elif b["dir"]:
        dn, on, mv = ("put", "call", "up") if b["dir"] > 0 else ("call", "put", "down")
        for nm, k in ((dn, "defend"), (on, "other")):
            if a[k] != b[k]:
                out.append(f"{nm.upper()} WRITERS  {nr(a[k])} → {nr(b[k])}")
        st = lambda v: "not read" if v is None else "HAPPENED" if v else "NOT YET"  # noqa: E731
        labels = (f"{dn} writers stop or cover", f"{on} writers back or writing", f"a push against the {mv}-leg that price follows")
        for n, (k, txt) in enumerate(zip(("stopped", "back", "against_followed"), labels), 1):
            if a["cond"][k] != b["cond"][k]:
                out.append(f"COND {n}    {txt}: {st(a['cond'][k])} → {st(b['cond'][k])}")
    w = [f"{nm} {nr(a[k])} → {nr(b[k])}" for nm, k in (("above", "wall_up"), ("below", "wall_dn")) if a[k] != b[k]]
    if w:                                            # by strike only: a wall's OI moves every minute
        out.append("WALLS     " + " · ".join(w))
    out += [f"NEW PRINT {x['time']} {'buyer' if x['side'] > 0 else 'seller'} {x['lots']:,} lots at {x['p']:,.0f}f"
            for x in b["prints"] if x["time"] > since]
    if a["expiry"] != b["expiry"]:
        out.append(f"EXPIRY    {a['expiry'] or 'no expiry word'} → {b['expiry'] or 'no expiry word'}")
    return [f"CHANGED SINCE {since} (your last read)"] + out if out else [f"nothing changed since {since}"]
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `python -m pytest -q test_daybook.py test_jarvis_cmd.py test_jarvis_agent.py test_jarvis_voice.py test_trade_lane.py`
Expected: all pass (222 before this task, 225 after).

- [ ] **Step 8: Record the task**

Append to `.superpowers/sdd/progress-day-story.md`: `Task 1: complete (daybook.py, test_daybook.py; not committed, her word)`.

---

### Task 2: `jarvis_cmd` keeps the minutes of her reads and puts the change block on top

**Files:**
- Modify: `jarvis_cmd.py` (`PERSIST` line 31; `_s` about line 161; `_step` about line 185; the `dayread` handler in `_answer`)
- Test: `test_jarvis_cmd.py` (one assertion changed in `test_day_read_is_a_read_only_command_answered_by_code`; one test appended)

**Interfaces:**
- Consumes: `daybook.dayread(fr, upto=None) -> {ok, upto, lines, ...}` or `{ok: False, why}`; `daybook.dayread_changes(fr, since, new) -> list[str]` (Task 1). In `_answer`, `s = self._s(idx)` is the index's state dict and `p` the parsed command (`p.get("upto")` is the look-back minute or None).
- Produces: `Day.state(idx)["reads"] == [{"t": "12:55"}, ...]` (oldest first); a `dayread` row in `cmd_<day>.jsonl` with `upto` and `till`; the reply's `lines` = the change block (when there is an earlier read) + the read's lines.

- [ ] **Step 1: Write the failing test**

In `test_jarvis_cmd.py`, in `test_day_read_is_a_read_only_command_answered_by_code`, change `assert "dayread" not in jarvis_cmd.PERSIST` to:

```python
    assert "dayread" in jarvis_cmd.PERSIST                                             # A506: the minute of each read is kept
```

Append:

```python
def test_day_read_keeps_the_minutes_of_her_reads_and_says_what_changed(monkeypatch):
    """A506: the second read of the day starts with what changed since the first; a look back neither shows nor counts;
    a restart (a new Day over the same log) still knows the reads."""
    import daybook
    now = ["12:55"]
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": upto or now[0], "lines": ["CHAPTERS"]})
    monkeypatch.setattr(daybook, "dayread_changes", lambda fr, since, new: [f"CHANGED SINCE {since} (your last read)"])
    day = "2026-11-24"                                                                 # its own day: no row from another test
    d = jarvis_cmd.Day(day)
    a = lambda t: d.apply("NIFTY", t, FR, "page", now=at(13, 0, 0))                    # noqa: E731
    first = a("day read")
    assert first["lines"] == ["CHAPTERS"] and first["state"]["reads"] == [{"t": "12:55"}]          # the first read: no block
    now[0] = "14:18"
    back = a("day read till 12:00")                                                                # a look back
    assert back["lines"] == ["CHAPTERS"] and back["state"]["reads"] == [{"t": "12:55"}]
    second = a("day read")
    assert second["reply"] == "DAY READ NIFTY up to 14:18"
    assert second["lines"] == ["CHANGED SINCE 12:55 (your last read)", "CHAPTERS"]
    assert second["state"]["reads"] == [{"t": "12:55"}, {"t": "14:18"}]
    assert a("day read")["state"]["reads"] == [{"t": "12:55"}, {"t": "14:18"}]                     # the same minute: listed once
    a("clear")
    assert d.state("NIFTY")["reads"] == [{"t": "12:55"}, {"t": "14:18"}]                           # clear is for lines and watches
    again = jarvis_cmd.Day(day)                                                                    # a restart: rebuilt from the log
    assert again.state("NIFTY")["reads"] == [{"t": "12:55"}, {"t": "14:18"}] and again.state("SENSEX")["reads"] == []
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": False, "why": "could not check — no frame"})
    bad = a("day read")
    assert not bad["ok"] and bad["state"]["reads"] == [{"t": "12:55"}, {"t": "14:18"}]            # a failed read is not a read
```

(`at`, `FR` and `jarvis_cmd.DIR`'s test directory are the ones the other tests in this file use. If the file's tests share one directory for a whole run and `2026-11-24` is used by another test, pick another unused date.)

- [ ] **Step 2: Run the tests to see them fail**

Run: `python -m pytest -q test_jarvis_cmd.py -k "day_read"`
Expected: 2 failed (`"dayread" in PERSIST` is false; `KeyError: 'reads'`).

- [ ] **Step 3: The state and the row**

In `jarvis_cmd.py`:

Add `"dayread"` to the end of the `PERSIST` tuple:

```python
PERSIST = ("line", "zone", "watch", "remove", "clear", "note", "mark", "flat", "refused", "call", "cwatch", "dayread")
```

In `Day._s`, add `reads` to the default state:

```python
    def _s(self, idx):
        return self._st.setdefault(idx, {"watches": [], "lines": [], "zones": [], "conds": [], "reads": []})
```

In `Day._step`, directly above the line `if k not in ("line", "zone", "watch", "remove", "clear"):`, add:

```python
        if k == "dayread":                                   # A506: the minute of each of her day reads, never a look back;
            u = r.get("upto")                                # the page lists them (PAST READS) and the next read compares
            if u and not r.get("till") and (not s["reads"] or s["reads"][-1]["t"] != u):
                s["reads"].append({"t": u})
            return
```

(`clear` resets `watches`, `lines`, `zones`, `conds` only, so the reads stay.)

- [ ] **Step 4: The handler**

In `_answer`, replace the existing `dayread` block:

```python
        if k == "dayread":                                          # A502: the day read, by code, display only
            import daybook
            dr = daybook.dayread(frame if (frame or {}).get("ok") else {}, p.get("upto"))
            if not dr.get("ok"):
                return False, dr.get("why") or "could not check — no frame", [], {}
            return True, f"DAY READ {idx} up to {dr['upto']}", list(dr["lines"]), {}
```

with:

```python
        if k == "dayread":                                          # A502: the day read, by code, display only
            import daybook
            fr = frame if (frame or {}).get("ok") else {}
            dr = daybook.dayread(fr, p.get("upto"))
            if not dr.get("ok"):
                return False, dr.get("why") or "could not check — no frame", [], {}
            if p.get("upto"):                                       # A506: a look back: no change block, not a read of hers
                return True, f"DAY READ {idx} up to {dr['upto']}", list(dr["lines"]), {"upto": dr["upto"], "till": True}
            last = s["reads"][-1]["t"] if s["reads"] else None      # the minute of her last read today, if any
            ch = daybook.dayread_changes(fr, last, dr) if last else []
            return True, f"DAY READ {idx} up to {dr['upto']}", ch + list(dr["lines"]), {"upto": dr["upto"], "till": False}
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `python -m pytest -q test_jarvis_cmd.py test_jarvis_agent.py test_daybook.py test_jarvis_voice.py test_trade_lane.py`
Expected: all pass. If an existing test compares a whole state dict with `==` and now fails only because of the new `reads: []` key, add `"reads": []` to that expected dict and say so in your report; any other failure is reported, not worked around.

- [ ] **Step 6: Record the task**

Append to `.superpowers/sdd/progress-day-story.md`: `Task 2: complete (jarvis_cmd.py, test_jarvis_cmd.py; not committed)`.

---

### Task 3: the button and the past reads on the Jarvis page

**Files:**
- Modify: `docs/kahani/review/mockup/jarvis3.html` (the command form at about line 553; the script near `$("#cmd").onsubmit` at about line 1998 and `function cmdState(` )
- No automated test: this page has none. The check is in the browser (Step 5), done by the controller.

**Interfaces:**
- Consumes: the page's own `chatAdd(who, text, chips, tagc)`, `postCmd(text)` (sends one line to the server's grammar and puts its reply in the feed), `CMD` (true when the server's grammar is on), `cmdState(state)` (called with the server's `state` after each command and when the page takes the day's state), `$` (the page's selector helper). From Task 2: `state.reads == [{"t": "12:55"}, ...]` (may be missing on an older server: treat as empty).
- Produces: a button `#dstory` and a row `#dreads` in the page.

- [ ] **Step 1: Read before editing**

Read the command form (search `id="cmd"`), the block `$("#cmd").onsubmit = …`, `function postCmd(`, `function cmdState(` and the CSS rules for `.cmd` and its `button`. Find how the feed draws an answer's text (`function chatAdd(` and the function it uses to turn text into HTML). Do not change any of them except as Steps 2-4 say.

- [ ] **Step 2: The button and the row (markup)**

In the form `<form class="cmd" id="cmd" …>`, directly after its submit button `<button type="submit">→</button>`, add:

```html
<button type="button" id="dstory" title="the whole day read, and what changed since your last press">DAY STORY <small>din ki kahani</small></button>
```

Directly after the closing `</form>` of that form, add:

```html
<div id="dreads" hidden></div>
```

Give `#dstory` and `#dreads` the look of the page's own small buttons and muted text: light background, the page's existing CSS variables and font; no new colour, no dark style. `#dreads` is one row that wraps, with a small `PAST READS` label followed by one small button per minute. Put the few CSS lines beside the existing `.cmd` rules.

- [ ] **Step 3: The behaviour (script)**

Directly after the block `$("#cmd").onsubmit = m => { … };`, add:

```javascript
// A506 DAY STORY: one press = typing "day read" (the server answers by code and puts what changed since her last read on top);
// PAST READS: the minutes of today's earlier reads from the server's state; a click shows that read again (a look back)
function dayStory(text) {
  chatAdd("YOU", text);
  if (CMD) postCmd(text); else chatAdd("JARVIS", "**offline** · the day story needs TapeMap running", [], "q");
}
$("#dstory").onclick = () => dayStory("day read");
function drawReads(reads) {
  const el = $("#dreads"), r = (reads || []).filter(x => x && x.t);
  el.hidden = !r.length;
  el.innerHTML = r.length ? "<span>PAST READS</span>" + r.map(x => `<button type="button" data-t="${x.t}">${x.t}</button>`).join("") : "";
}
$("#dreads").onclick = m => { const b = m.target.closest("button"); if (b) dayStory("day read till " + b.dataset.t); };
```

In `function cmdState(` add one call, `drawReads(<its state argument>.reads);`, as its first statement (use the function's own parameter name).

- [ ] **Step 4: A read is legible in the box**

A day read is about 28 lines joined with `\n`. Look at how `chatAdd` draws text. If each `\n` already becomes its own row, change nothing. If the lines run together, make an answer whose first line starts with `DAY READ` draw pre-wrapped (`white-space: pre-wrap`) with the feed's existing font, by the smallest change in the function that turns an answer's text into HTML. Do not change how any other answer is drawn.

- [ ] **Step 5: Check in the browser (controller)**

Reload `http://localhost:8787/jarvis3.html?api=http://localhost:5173/api/jarvis`. Expected: the `DAY STORY` button sits beside the `→` button, light mode; a press adds `YOU day read` and the answer to the feed, one line per row; no error in the console. After the owner's restart: the second press starts with `CHANGED SINCE …`, the `PAST READS` row lists the minutes, and a click on one shows that read.

- [ ] **Step 6: Record the task**

Append to `.superpowers/sdd/progress-day-story.md`: `Task 3: complete (docs/kahani/review/mockup/jarvis3.html; not committed)`.

---

### Task 4: the after-close replay, the full suite, the record

**Files:**
- Modify: `docs/live/NOTEPAD.md` (append entry A506)

Run only outside market hours (not on a weekday between 09:00 and 15:45).

- [ ] **Step 1: Two non-expiry days, two reads an hour apart**

Run:

```bash
python -c "import jarvis, daybook; f = jarvis.build('2026-11-18', 'NIFTY', daybook.M('13:20') + 1); print('\n'.join(daybook.dayread_changes(f, '12:20', daybook.dayread(f, '13:20'))))"
python -c "import jarvis, daybook; f = jarvis.build('2026-11-20', 'NIFTY', daybook.M('13:04') + 1); print('\n'.join(daybook.dayread_changes(f, '12:00', daybook.dayread(f, '13:04'))))"
```

Check each day's expiry first (`f['call']['expiry']`): both must have `dte` above 0. Read each block by hand against the two full reads (`daybook.dayread(f, '12:20')['lines']` and `…(f, '13:20')['lines']`): every listed line is a real difference, and nothing that differs in the facts is missing. Write what you see; do not score anything against what price did afterwards; do not tune anything.

- [ ] **Step 2: The full suite**

Run: `python -m pytest -q -p no:cacheprovider`
Expected: everything passes (2600 passed, 4 skipped, 1 xfailed before this plan, plus the new tests).

- [ ] **Step 3: NOTEPAD A506**

Append one entry in the file's own form (`- **A506 · <date> (<day>) · …** [M]. …`): what was built, the checks and counts, the replay's observations, what is not checked (the page after her restart: the change block, PAST READS and a click on one), and that nothing is committed.

- [ ] **Step 4: Hand back to Mary**

Reload the Jarvis page for the button; restart TapeMap for the change block and the past reads.

---

## Self-review notes (done while writing)

- Spec coverage: `facts` and `dayread_changes` -> Task 1; the persisted minutes, `reads` in the state, the look back -> Task 2; the button, PAST READS, legibility -> Task 3; replay, suite, NOTEPAD -> Task 4.
- Names across tasks: `facts` (keys `price_f, low_f, high_f, verdict, dir, defend, other, cond, wall_up, wall_dn, prints, expiry`), `_dr_walls`, `_dr_short`, `dayread_changes(fr, since, new)`, state key `reads` with items `{"t": "HH:MM"}`, row fields `upto` and `till`, page ids `dstory` and `dreads`, page functions `dayStory` and `drawReads`.
- The change logic of Task 1 Step 6 was run as a scratch draft on recorded days after close (`.superpowers/sdd/scratch-2026-11-23/changes_draft.py`): 23 Nov 12:55 → 14:18 gives the block shown in the spec; 18 Nov and 20 Nov give NEW chapters, wall moves and new prints; the same minute gives the one-line answer.
- `facts` has one key more than the spec's table (`dir`, the leg's side): it is what lets the change block refuse to compare writers across a leg that changed side.
