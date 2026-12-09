# -*- coding: utf-8 -*-
"""A property of the MEASURE, not of the market's edge: how big is the 5-minute change ("speed") of the since-open
OI Flow balance at each hour, over every rebuilt day? And how often does the last-15 balance leave the -100..+100 range?
No signal, no outcome is read here. Run from the tapemap folder."""
import glob, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_measure as B

by_hour, out15, n15, small15, days = {}, 0, 0, 0, 0
for p in sorted(glob.glob(os.path.join("docs", "setup-review", "oi_rebuilt", "oi_NIFTY_*.json.gz"))):
    o = B.load_oi(os.path.basename(p)[9:19])
    if not o or len(o.get("spot") or {}) < 300:
        continue
    days += 1
    prev = None
    amounts = []
    for m in range(B.M("09:30"), B.M("15:26"), 5):
        d, w = B.oi_flow(o, B.M("09:15"), m), B.oi_flow(o, m - 15, m)
        if d and d["bal"] is not None:
            if prev is not None:
                by_hour.setdefault(m // 60, []).append(abs(d["bal"] - prev))
            prev = d["bal"]
        if w and w["bal"] is not None:
            n15 += 1
            out15 += abs(w["bal"]) > 100
            amounts.append((abs(w["bal"]), abs(w["net"])))
    if amounts:
        big = max(a for _, a in amounts)
        small15 += sum(1 for b, a in amounts if b > 100 and a < 0.25 * big)
print(f"days read {days} [M]")
for h in sorted(by_hour):
    v = by_hour[h]
    print(f"  {h:02d}:00-{h:02d}:59  median |5-min change of the day balance| {statistics.median(v):5.1f}   90th pct {sorted(v)[int(.9*len(v))]:5.1f}   n {len(v)} [M]")
print(f"last-15 balance readings outside -100..+100: {out15} of {n15} = {100*out15/n15:.0f}% [M]")
print(f"of those, readings where the net amount was under a quarter of that day's biggest 15-min amount: {small15} = {100*small15/max(out15,1):.0f}% [M]")
