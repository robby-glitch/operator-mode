"""Replay jarvis.build + jarvis.calls for NIFTY days -> per minute (t, fut, lean, action said); then score against the
1-min zigzag turns (REV 60): PALAT? episodes and those with no 30-pt move against the lean in 60 min; the lean's lag at
turns against it; WATCH/PALAT? said in the 10 min before a pullback low the lean held through. Counts only. Read-only."""
import sys, json, statistics
sys.path.insert(0, ".")
REV = 60
DAYS = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-11", "2026-11-12",
        "2026-11-13", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]
def M(x): return int(x[:2]) * 60 + int(x[3:5])
def zig(c):
    piv = []; d = 0; hi = lo = c[0]
    for k, p in c:
        if d >= 0 and p > hi[1]: hi = (k, p)
        if d <= 0 and p < lo[1]: lo = (k, p)
        if d == 0 and p > hi[1]: hi = (k, p)
        if d >= 0 and hi[1] - p >= REV and (d == 1 or hi[0] > lo[0]): piv.append(("H", *hi)); d = -1; lo = (k, p)
        elif d <= 0 and p - lo[1] >= REV and (d == -1 or lo[0] > hi[0]): piv.append(("L", *lo)); d = 1; hi = (k, p)
    return piv
