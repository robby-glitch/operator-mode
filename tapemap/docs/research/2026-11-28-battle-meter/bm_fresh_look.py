# -*- coding: utf-8 -*-
"""Brainstorm look (research only, descriptive, the 3 already-seen days): at each plan signal's trigger close, how much of
the PUSHERS' day position was made in this push (structure anchor: the last VWAP cross before the trigger, no clock).
OI Flow = the option writers backing the push; order flow = the pushers' aggressive futures lots (Dext).
Only minutes strictly before the trigger close. Run from the tapemap folder with days as arguments."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_measure as B
X, ruler, M, HM = B.X, B.ruler, B.M, B.HM


def run(day):
    ones = ruler.ones_of(day)
    st = X.day_state(day, ones)
    res = {(r["t"], r["side"]): r for r in st["results"]}
    px = {o["t"]: o for o in ones}
    oi, fl = B.load_oi(day), B.load_flow(day)
    for s in st["signals"]:
        sg = 1 if s["side"] == "BUY" else -1          # pushers are -sg
        k = M(s["t"]) + 3
        last = k - 1
        r = res.get((s["t"], s["side"]), {})
        # the push anchor: the last minute price was on the fader's side of VWAP (or the open)
        a = M("09:15")
        for m in range(last, M("09:15"), -1):
            o = px.get(HM(m))
            if o and o.get("vwap") is not None and sg * (o["c"] - o["vwap"]) > 0:
                a = m
                break
        dayf, legf = B.oi_flow(oi, M("09:15"), last), B.oi_flow(oi, a, last)
        dn, ln = (-sg) * dayf["net"] / 1e5, (-sg) * legf["net"] / 1e5
        lots = lambda m0: sum((fl["vol"][HM(m)] - sg * fl["delta"][HM(m)]) / 2 for m in range(m0, k)
                              if fl["delta"].get(HM(m)) is not None and (fl["vol"] or {}).get(HM(m)))
        dl, ll = lots(M("09:15")), lots(a)
        dd = lambda m0: sum((-sg) * fl["delta"][HM(m)] for m in range(m0, k) if fl["delta"].get(HM(m)) is not None)
        print(f"{day} {s['side']:4} close {HM(k)} push from {HM(a)} ({last - a:3d} min) | writers: push {ln:+7.1f}L of day {dn:+7.1f}L "
              f"-> {100 * ln / dn if dn > 0 else float('nan'):5.0f}% | fut lots: push {ll:6.0f} of day {dl:6.0f} -> {100 * ll / dl:3.0f}% | "
              f"net delta push {dd(a):+6.0f} day {dd(M('09:15')):+6.0f} -> alone {r.get('pts')}, best {r.get('best')}")


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
