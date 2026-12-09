"""daytype.py -- the 5-min bar and timeline helpers THE READ (read.py) uses: `_bars` (closed session bars with their
VWAP) and `timeline` (the raw type of each bar and the shown labels). The day-type read itself (AAJ KA DIN, `read`)
and its /api/calls band were cut on 23 Nov 2026 on her word ("its not required i think", "Yes, cut it"): no screen
showed it. The rules `timeline` applies, as written for the day type (Mary, 2026-10-05):

    TREND ▼/▲  ENTER: >= RUN_IN closed bars in a row on one side of the session VWAP, the last close
               >= DIST_IN median bar ranges from it, and the last 30 min (W bars) moved >= NET_IN
               ranges that way, AND it has SIZE: the close is >= SIZE x IB away from the leg's swing (its
               extreme since it crossed VWAP) or from VWAP, IB = the smaller of today's initial balance
               (once built) and the prior sessions' median (`ib_ref`), else the range so far. (Added
               2026-10-05: the check day's close read TREND ▼ for a 17-pt drift. Plain today's IB delayed
               SENSEX 28 Sep's leg by 60 min on its 398-pt gap IB, hence the smaller of the two.)
               STAY while no close is more than TOL ranges back across VWAP and the
               leg (its start: the extreme since the last opposite trend, or the open -> its extreme
               since) has not been RETRACE given back.
    PIN/CHOP   >= X_PIN VWAP crosses in the last hour (X_WIN bars) -- X_PIN_BOX when expiry is <= 1
               day out and spot sits between the two biggest-OI strikes, PE below, CE above (the pin pull).
    TWO-SIDED  neither.
    EARLY      until the initial balance (09:15-10:15) is built and two closed bars agree.

The SHOWN type changes only when the new one shows on HOLD closed bars in a row AND the shown one has
lasted MIN_LIFE minutes -- unless a bar closes past the shown type's own `changes_if` level (a decisive
break), which switches it at once. One more decisive event ENDS a shown trend at once (added
2026-10-05, after the check day's 12:10-13:40 short-covering V read TREND ▼ until 13:45): the trap layer
(trap.py, via story._trap_rows) stamps FAILED at a key level (PDC, PDH, PDL, OPEN, ROUND) and the side it traps IS the trend's side
(sellers phanse in TREND ▼, buyers in TREND ▲). Applied at the close of the 5-min bar the stamp falls in,
"since" the stamp's minute; the type becomes the bar's raw PIN/CHOP, else TWO-SIDED; and the same trend
may not start again until a close goes past that trend's extreme or back across VWAP (the V it starts has
to finish before a new leg counts). A second ender -- futures OI falling against the trend for 2 bars -- was tried and dropped:
it added switches on the tuning days (SENSEX and BANKNIFTY 2026-10-01, +2 each). Thresholds tuned 2026-10-05 on the recorded sessions 2026-09-22 ..
2026-10-01 only; 2026-10-05 is the check (test_daytype.py). One off-by-one was fixed after reading the check
day -- a trend's leg started AFTER the bar where the opposite trend ended, not on it -- and changed nothing on
the tuning days.

The type is [I]. Pure: no I/O, no clock -- the caller hands in the closed bars (ux_log's) and `now`, so a
restart rebuilds the same day (the anytime-start rule).
"""
from __future__ import annotations

import statistics

import board
import grounds

OPEN, CLOSE, IB_END = 9 * 60 + 15, 15 * 60 + 30, 10 * 60 + 15
W, X_WIN = 6, 12                 # 30 min for the net move, 60 min for the VWAP crosses
RUN_IN, DIST_IN, NET_IN = 3, 0.75, 0.5
TOL, RETRACE = 0.25, 0.5         # a poke back across VWAP under TOL ranges is not a cross; half the leg given back ends it
X_PIN, X_PIN_BOX = 3, 2
HOLD, MIN_LIFE = 2, 15
SIZE = 0.5                       # a trend's move, in initial balances (tuned on 2026-09-22 .. 2026-10-01)


def _m(t_ms):
    return board.mm(grounds._hh(t_ms))


def _bars(raw, now=None):
    """Closed session bars, oldest first, each with its cumulative VWAP (ladder volume at price; typical price
    x vol for a bar that carries no ladder). A bar starting at m is closed once the clock reads m + 5."""
    out, pv, v = [], 0.0, 0.0
    for b in sorted((b for b in raw or () if isinstance(b, dict) and isinstance(b.get("t"), (int, float))
                     and b.get("c") is not None), key=lambda b: b["t"]):
        m = _m(b["t"])
        if not OPEN <= m < CLOSE or (now is not None and m + 5 > now):
            continue
        lad = b.get("ladder") or ()
        for r in lad:
            q = (r.get("b") or 0) + (r.get("s") or 0) + (r.get("u") or 0)
            pv, v = pv + r["p"] * q, v + q
        if not lad:
            q = b.get("vol") or 0
            pv, v = pv + (b["h"] + b["l"] + b["c"]) / 3 * q, v + q
        out.append({"m": m, "t": board.hm(m), "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"],
                    "oi": b.get("oi"), "vw": pv / v if v else b["c"]})
    return out


def _side(b):
    return 1 if b["c"] >= b["vw"] else -1


def _crosses(B, j0, i):
    s = [_side(x) for x in B[max(0, j0):i + 1]]
    return sum(1 for a, c in zip(s, s[1:]) if a != c)


def _atr(B, i):
    return statistics.median(x["h"] - x["l"] for x in B[:i + 1]) or 1.0


def ib_of(B, i=None):
    """The initial balance (09:15-10:15 range) of `_bars` output, or None until its last bar has closed (bar i)."""
    ib = [x for x in B[:None if i is None else i + 1] if x["m"] < IB_END]
    if not ib or ib[-1]["m"] + 5 < IB_END:
        return None
    return max(x["h"] for x in ib) - min(x["l"] for x in ib)


def _raw(B, i, prev, box, raws, block=None, ib_ref=None):
    """(type, dir, leg) of bar i alone, given the previous bar's and the raws before it -- the entry/stay rules in
    the docstring. `leg` is a trend's (start, extreme); `block` {dir: extreme} bars a trend a FAIL ended from
    starting again until a close goes past that extreme or back across VWAP."""
    b, side, atr = B[i], _side(B[i]), _atr(B, i)
    if prev[0] == "TREND":
        d, (st, ex) = prev[1], prev[2]
        ex = min(ex, b["l"]) if d < 0 else max(ex, b["h"])
        back = (b["c"] - ex) * -d / (abs(st - ex) or 1.0)
        if (b["c"] - b["vw"]) * d > -TOL * atr and back < RETRACE:
            return ("TREND", d, (st, ex))
    run = 1
    while run <= i and _side(B[i - run]) == side:
        run += 1
    net = b["c"] - B[max(0, i - W)]["c"]
    swing = B[max(0, i - run):i + 1]
    swing = max(x["h"] for x in swing) if side < 0 else min(x["l"] for x in swing)
    ib = [x for x in (ib_of(B, i), ib_ref) if x]        # the smaller: a gap-open IB must not hide a real leg
    ib = min(ib) if ib else max(x["h"] for x in B[:i + 1]) - min(x["l"] for x in B[:i + 1])
    big = max(abs(b["c"] - swing), abs(b["c"] - b["vw"])) >= SIZE * ib
    for d in list(block or ()):
        if (b["c"] - block[d]) * d > 0 or side != d:      # past the extreme, or back across VWAP: a fresh leg may start
            del block[d]
    if block and side in block:
        run = 0
    if run >= RUN_IN and abs(b["c"] - b["vw"]) >= DIST_IN * atr and net * side >= NET_IN * atr and big:
        k = max((j for j, r in enumerate(raws) if r == ("TREND", -side)), default=0)   # its last bar holds the swing
        st = max(x["h"] for x in B[k:i + 1]) if side < 0 else min(x["l"] for x in B[k:i + 1])
        seg = B[i - run + 1:i + 1]
        return ("TREND", side, (st, min(x["l"] for x in seg) if side < 0 else max(x["h"] for x in seg)))
    if _crosses(B, i - X_WIN + 1, i) >= (X_PIN_BOX if box else X_PIN):
        return ("PIN", 0, None)
    return ("TWO", 0, None)


def _levels(lab, B, i):
    """changes_if for the shown type at bar i, futures scale: {up/down: (price, why, flips)}. `flips` = a
    close past it changes the type at once (a trend's own extension does not)."""
    t, d, s = lab["type"], lab["dir"], lab["since"]
    hi, lo = max(x["h"] for x in B[:i + 1]), min(x["l"] for x in B[:i + 1])
    if t == "TREND":
        vw = (B[i]["vw"], f"VWAP ke {'neeche' if d > 0 else 'upar'} close = trend khatam", True)
        ext = (hi if d > 0 else lo, f"naya {'high' if d > 0 else 'low'} = trend jari", False)
        return {"up": ext, "down": vw} if d > 0 else {"up": vw, "down": ext}
    if t == "PIN":
        seg = B[s:i + 1]
        return {"up": (max(x["h"] for x in seg), "box ke upar close = pin toota", True),
                "down": (min(x["l"] for x in seg), "box ke neeche close = pin toota", True)}
    if t == "TWO":
        seg = B[max(0, i - X_WIN + 1):i + 1]
        return {"up": (max(x["h"] for x in seg), "ghante ke high ke upar close", True),
                "down": (min(x["l"] for x in seg), "ghante ke low ke neeche close", True)}
    return {"up": (hi, "IB ka high ab tak", True), "down": (lo, "IB ka low ab tak", True)}


def timeline(B, boxes=None, fails=None, ib_ref=None):
    """Bar by bar: the raw (type, dir) and the SHOWN label, with its hysteresis. -> (raws, labels), where labels
    is every label shown, oldest first: {type, dir, since (bar index its evidence began), named (bar index it
    was first shown on; visible at that bar's close)} and, for a trend ENDED, `end` (the chip) and `since_t`.
    `fails`: {bar index: [(trapped side, chip, 'HH:MM')]}, the KEY-level FAILED stamps."""
    boxes, fails = boxes or [False] * len(B), fails or {}
    raws, labels, lev, prev, block = [], [], None, ("", 0, None), {}
    for i in range(len(B)):
        prev = _raw(B, i, prev, boxes[i], raws, block, ib_ref)
        r = prev[:2]
        raws.append(r)
        tol = TOL * _atr(B, i)
        cur = labels[-1] if labels else None
        new = False
        if cur is None:
            labels.append({"type": "EARLY", "dir": 0, "since": 0, "named": i})
            cur = labels[-1]
        if cur["type"] == "TREND":
            d = cur["dir"]
            f = next((x for x in fails.get(i, ()) if x[0] == d), None)
            if f:
                seg = B[cur["since"]:i + 1]
                block[d] = min(x["l"] for x in seg) if d < 0 else max(x["h"] for x in seg)
                t = r[0] if r[0] == "PIN" else "TWO"
                labels.append({"type": t, "dir": 0, "named": i, "end": f[1], "since": i, "since_t": f[2]})
                prev, raws[-1] = (t, 0, None), (t, 0)
                lev = _levels(labels[-1], B, i)
                continue
        if cur["type"] == "EARLY":
            new = B[i]["m"] + 5 >= IB_END and i >= 1 and raws[-2] == r
        elif r != (cur["type"], cur["dir"]):
            held = len(raws) >= HOLD and all(x == r for x in raws[-HOLD:])
            old = B[i]["m"] - B[cur["named"]]["m"] >= MIN_LIFE
            brk = lev is not None and any(f and ((k == "up" and B[i]["c"] > p + tol) or (k == "down" and B[i]["c"] < p - tol))
                                          for k, (p, _, f) in lev.items())
            new = brk or (held and old)
        if new:
            labels.append({"type": r[0], "dir": r[1], "since": _since(B, i, r, cur), "named": i})
        lev = _levels(labels[-1], B, i)
    return raws, labels


def _since(B, i, r, cur):
    """Where the new type's evidence began: a trend at the start of its VWAP-side run, a pin at the first cross
    of its hour, anything after a trend at the bar after that trend's extreme; never before the shown one's."""
    if r[0] == "TREND":
        j = i
        while j > 0 and _side(B[j - 1]) == r[1]:
            j -= 1
    elif cur["type"] == "TREND":
        seg = range(cur["since"], i + 1)
        j = (max(seg, key=lambda k: B[k]["h"]) if cur["dir"] > 0 else min(seg, key=lambda k: B[k]["l"])) + 1
        if r[0] == "PIN":
            j = max(j, _first_cross(B, i))
    elif r[0] == "PIN":
        j = _first_cross(B, i)
    else:
        j = i
    return min(i, max(j, 0 if cur["type"] == "EARLY" else cur["since"] + 1))


def _first_cross(B, i):
    for j in range(max(1, i - X_WIN + 1), i + 1):
        if _side(B[j]) != _side(B[j - 1]):
            return j
    return i
