# -*- coding: utf-8 -*-
"""The one registered test (AGREEMENT-2026-11-28.md section 9): wl_build.py, unedited, on the 16 held-out days.
Run once from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/wl_test.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wl_build as W


def name(w):
    if not w["other_zone"] and w["walk2"] < W.WALK_RUN:
        return "TURN"
    return "NO TARGET" if (w["walk2"] >= W.WALK_RUN or w["type"] == "DISCOVERY") else "ROTATION"


def summ(ws):
    p = sorted((w["pts"] for w in ws), reverse=True)
    return (f"{len(ws):3d} signals, {sum(x > 0 for x in p)} up / {sum(x <= 0 for x in p)} down, sum {sum(p):+8.1f}, "
            f"without best 1 {sum(p[1:]):+8.1f}, without best 3 {sum(p[3:]):+8.1f}")


def main():
    hold = W.split()[1]
    rows, why = [], []
    for d in hold:
        try:
            rows += W.build_day(d)
        except Exception as e:                      # a day that cannot be built is said, never skipped silently
            why.append(f"{d}: could not build ({type(e).__name__}: {e})")
    for w in rows:
        w["name"] = name(w)
    none = [w for w in rows if w["pts"] is None]
    ok = [w for w in rows if w["pts"] is not None]
    print(f"held-out days {len(hold)}: {', '.join(d[5:] for d in hold)}")
    print(f"plan signals {len(rows)}; no outcome {len(none)}; could not build: {why or 'none'}")
    for lab, E in (("NOT EXPIRY", False), ("EXPIRY (apart, used for nothing)", True)):
        rs = [w for w in ok if bool(w["E"]) == E]
        print(f"\n== {lab}: {len(sorted({w['day'] for w in rs}))} days with signals | all {summ(rs)}")
        for n in ("TURN", "ROTATION", "NO TARGET"):
            g = [w for w in rs if w["name"] == n]
            print(f"  {n:9} {summ(g)}")
            for f, lab2 in ((True, "FUEL"), (False, "paid"), (None, "fuel n/a")):
                gg = [w for w in g if w["fuel"] is f]
                if gg:
                    print(f"      {lab2:8} {summ(gg)}")
        yes = no = 0
        for d in sorted({w["day"] for w in rs}):
            dd = sorted((w for w in rs if w["day"] == d), key=lambda w: -w["pts"])
            top = dd[0]
            if top["pts"] > 0:
                yes, no = yes + (top["name"] == "TURN"), no + (top["name"] != "TURN")
            print(f"    {d}: " + " | ".join(f"{w['side']} {w['close']} {w['name']} {w['pts']:+.1f} (best {w['best']})" for w in dd))
        print(f"  days with a winner: biggest winner is a TURN on {yes}, not on {no}")


if __name__ == "__main__":
    main()
