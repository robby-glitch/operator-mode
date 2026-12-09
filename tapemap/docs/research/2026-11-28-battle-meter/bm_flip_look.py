# -*- coding: utf-8 -*-
"""Brainstorm look (research only, descriptive, the 3 already-seen days only): what the order flow looked like bar by bar
around each plan signal, using only minutes strictly before the trigger close. Fader's terms: + = the fade's way.
Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/bm_flip_look.py 2026-10-21 2026-10-28 2026-11-06"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_measure as B
X, ruler, M, HM = B.X, B.ruler, B.M, B.HM


def bar_delta(fl, m0, n):
    """Sum of one-minute deltas m0..m0+n-1 (None if no minute recorded)."""
    v = [fl["delta"].get(HM(m)) for m in range(m0, m0 + n)]
    v = [x for x in v if x is not None]
    return sum(v) if v else None


def run(day):
    ones = ruler.ones_of(day)
    st = X.day_state(day, ones)
    res = {(r["t"], r["side"]): r for r in st["results"]}
    px = {o["t"]: o for o in ones}
    fl = B.load_flow(day)
    for s in st["signals"]:
        sg = 1 if s["side"] == "BUY" else -1
        k = M(s["t"]) + 3
        r = res.get((s["t"], s["side"]), {})
        cand = [(px[HM(m)]["l"] if sg > 0 else -px[HM(m)]["h"], m) for m in range(max(M("09:15"), k - 45), k) if HM(m) in px]
        ext_m = min(cand)[1]
        ext_bar = ext_m - (ext_m - M("09:15")) % 3          # the 3-min bar holding the extreme
        row = []
        for b in range(ext_bar - 12, k, 3):                  # four bars before the extreme bar, up to the trigger bar
            d = bar_delta(fl, b, 3)
            o0, o1 = px.get(HM(b)), px.get(HM(b + 2))
            tag = "X" if b == ext_bar else ("T" if b == k - 3 else " ")
            if d is None or not o0 or not o1:
                row.append(f"{tag}{HM(b)} n/a")
                continue
            row.append(f"{tag}{HM(b)} d{sg * d:+6.0f} p{sg * (o1['c'] - o0['o']):+5.0f}")
        print(f"\n{day} {s['side']} {s['t']} close {HM(k)} ext {HM(ext_m)} -> alone {r.get('pts')} best {r.get('best')}")
        for i in range(0, len(row), 4):
            print("   " + " | ".join(row[i:i + 4]))


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
