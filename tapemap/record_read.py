"""Read the day's frame record back over HTTP — the one thing nothing has ever done.

`data/frame/frame_<day>.jsonl` holds one whole frame per signature change: on 2026-09-18
that was 2,064 rows and 55 MB. Every row carries the full coverage blob and every walls
row, which is most of the bytes and none of what a screen wants. So this streams the file
line by line and emits a compact row, and it NEVER loads the file into memory — a
whole-file read on this path is exactly what wedged the server twice on 2026-09-18.

The day's order flow is in here and is the reason this exists. The extension replays
GoCharting's loaded footprint when the tab opens late, so a file whose first frame landed
at 09:50 still carries events stamped 09:15; those events are what a chart wants to draw
from the open, whatever time the process started.

ponytail: cached by (mtime, size, idx) — a re-read only when the file actually changed.
Swap for a tail-seek if the record ever outgrows one poll's worth of parse time.
"""
import io
import json
import os
from typing import Optional

import daylog
import frame
import frame_log
import signals
import tape_log

_cache = {}          # path -> (key, rows, events)
ROW = 5.0            # ponytail: the footprint row frame._tape defaults to (Dext posts 5); read it off the record if it ever varies


def _place_at(p: float, fr: dict) -> dict:
    """frame._place over a recorded frame: its walls rows and its bands (where.buy_zone / sell_zone)."""
    w = fr.get("where") or {}
    bz, sz = w.get("buy_zone"), w.get("sell_zone")
    bn = {"d3": bz[0], "d2": bz[1], "u2": sz[0], "u3": sz[1], "sigma": w.get("sigma")} if bz and sz else None
    return frame._place(p, bn, (fr.get("walls") or {}).get("rows") or [], ROW) or {}


def _row(fr: dict) -> dict:
    """One record row, small enough to send a few thousand of."""
    w = fr.get("where") or {}
    s = fr.get("setup") or {}
    sig = s.get("signal") or {}
    return {
        "t": fr.get("ts"),
        "state": s.get("state"),
        "fire": bool(s.get("fire")),
        "signal": sig.get("state"),
        "visit": s.get("visit"),
        "gate": ((fr.get("head") or {}).get("gate") or {}).get("level"),
        "z": w.get("z"),
        "px": w.get("px"),
        "missing": fr.get("missing") or [],
    }


def read(day: str, idx: str = "NIFTY", path: Optional[str] = None):
    """`(rows, events)` for one index and day, streamed.

    `rows` is one entry per signature change, in file order. `events` is the day's tape
    events de-duplicated on (t, kind, p) and sorted by time — the order flow, including
    whatever the extension replayed out of the chart before it started posting.
    """
    p = path or frame_log.day_path(day)
    if not daylog.exists(p):                     # a week-old day is kept as .jsonl.gz (daylog.py)
        return [], []
    mp = tape_log.marks_path(day, idx)
    try:
        st = os.stat(p if os.path.exists(p) else p + ".gz")
        mst = os.stat(mp) if os.path.exists(mp) else None
        key = (st.st_mtime, st.st_size, idx, mst and (mst.st_mtime, mst.st_size))
    except OSError:
        return [], []
    hit = _cache.get(p)
    if hit and hit[0] == key:
        return hit[1], hit[2]

    # A264 THE LATE START. Each frame keeps only its 4 newest events, so a mark the decoder made before
    # the face started posting reaches the marks file (tape_log) but never a frame. Those marks are read
    # back from the file here and placed at the first frame at or after them (its walls and bands), tagged
    # `late` -- the level is that frame's, not the one standing at the mark's own minute [I].
    pend = [[frame._hhmm(int(m["t"])), m, None] for m in tape_log.read_marks(day, idx)
            if tape_log.keep_mark(m) and m.get("p") is not None]
    last = None
    rows, seen = [], {}
    try:
        with daylog.open_text(p) as fh:
            for line in fh:                      # streamed: never the whole file
                line = line.strip()
                if not line:
                    continue
                try:
                    fr = json.loads(line)
                except ValueError:
                    continue                     # a torn row is skipped, never fatal
                if fr.get("idx") != idx:
                    continue
                rows.append(_row(fr))
                last = fr
                for x in pend:
                    if x[2] is None and x[0] <= (fr.get("ts") or ""):
                        x[2] = _place_at(float(x[1]["p"]), fr)
                for e in ((fr.get("tape") or {}).get("events") or []):
                    t = e.get("t")
                    if not t:
                        continue
                    seen[(t, e.get("kind"), e.get("p"))] = {
                        "t": t, "kind": e.get("kind"), "p": e.get("p"),
                        "at": (e.get("at") or {}).get("label"),
                        # colour on her chart is the SIDE; without it a screen
                        # draws neutral or invents one, and invented is a verdict
                        "side": e.get("side"),
                        # Which kinds count as CONFIRMING evidence, decided
                        # HERE so no screen carries a second copy of the list.
                        # `signals.CONFIRMS` is the one vocabulary; a UI that
                        # spelled out absorption/exhaustion/trap for itself is
                        # the same rule in two languages, which is how the
                        # 09:25 gate drifted for weeks.
                        "confirm": e.get("kind") in signals.CONFIRMS,
                    }
    except OSError:
        return [], []

    have = {(t, k, round(float(px), 2)) for (t, k, px) in seen if px is not None}
    for hh, m, at in pend:
        if (hh, m["kind"], round(float(m["p"]), 2)) in have:
            continue
        if at is None and last is not None:      # after the last frame: that frame's levels
            at = _place_at(float(m["p"]), last)
        seen[(hh, m["kind"], m["p"])] = {"t": hh, "kind": m["kind"], "p": float(m["p"]),
                                        "at": (at or {}).get("label"), "side": m.get("side"),
                                        "confirm": m["kind"] in signals.CONFIRMS, "late": True}

    events = sorted(seen.values(), key=lambda e: e["t"])
    _cache[p] = (key, rows, events)
    return rows, events


def demo():
    """Self-check: streaming, per-index filtering, event de-duplication, the cache."""
    import tempfile
    day = "2026-09-18"
    a = {"idx": "NIFTY", "ts": "09:50", "where": {"z": -2.1, "px": 100.0},
         "setup": {"state": "ARMED", "fire": False, "visit": "buy@09:45",
                   "signal": {"state": "ARMED"}},
         "head": {"gate": {"level": "PATA NAHI"}}, "missing": [],
         "tape": {"events": [{"t": "09:15", "kind": "absorption", "p": 99.0,
                              "at": {"label": "at PDL 99"}},
                             {"t": "09:20", "kind": "initiative", "p": 101.0}]}}
    b = dict(a, ts="09:55")                       # the same event again -> one row
    c = dict(a, idx="BANKNIFTY", ts="09:56")      # another index -> filtered out
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "f.jsonl")
        with io.open(p, "w", encoding="utf-8") as fh:
            for r in (a, b, c):
                fh.write(json.dumps(r) + "\n")
            fh.write("{ torn\n")                  # must not be fatal
        rows, events = read(day, "NIFTY", path=p)
        assert len(rows) == 2, rows
        assert rows[0]["t"] == "09:50" and rows[0]["signal"] == "ARMED"
        assert rows[0]["gate"] == "PATA NAHI"
        assert len(events) == 2, events           # de-duplicated
        # The CONFIRMS vocabulary lives in signals.py and only there: an
        # absorption confirms, an initiative does not, and a screen reads the
        # flag rather than keeping its own list of kinds.
        assert events[0]["confirm"] is True, events
        assert events[1]["kind"] == "initiative" and events[1]["confirm"] is False
        assert events[0]["t"] == "09:15", events  # BEFORE the first frame: the replay
        assert events[0]["at"] == "at PDL 99"
        again, _ = read(day, "NIFTY", path=p)
        assert again is rows, "second read must come from the cache"
        other, _ = read(day, "BANKNIFTY", path=p)
        assert len(other) == 1 and other[0]["t"] == "09:56"
        # A264: a mark made at 09:16, before the face posted (only in the marks file), comes back placed at
        # the first frame's walls and tagged late; one the record already holds is not doubled.
        a2 = dict(a, walls={"rows": [{"kind": "PDL", "p": 99.0}]})
        with io.open(p, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(a2) + "\n")
        old, tape_log.DIR = tape_log.DIR, d
        try:
            ms = 1789704960000 - 1789704960000 % 86400000 - 19800000      # IST midnight of some day, in ms
            with io.open(tape_log.marks_path(day, "NIFTY"), "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"t": ms + (9 * 60 + 16) * 60000, "kind": "exhaustion", "side": 1, "p": 98.0}) + "\n")
                fh.write(json.dumps({"t": ms + (9 * 60 + 15) * 60000, "kind": "absorption", "side": -1, "p": 99.0}) + "\n")
            _, ev = read(day, "NIFTY", path=p)
        finally:
            tape_log.DIR = old
        late = [e for e in ev if e.get("late")]
        assert len(ev) == 3 and len(late) == 1, ev
        assert late[0]["t"] == "09:16" and late[0]["at"] == "at PDL 99" and late[0]["side"] == 1 and late[0]["confirm"]
    print("record_read demo ok")


if __name__ == "__main__":
    demo()
