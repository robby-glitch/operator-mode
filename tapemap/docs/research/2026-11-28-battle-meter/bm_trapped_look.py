# -*- coding: utf-8 -*-
"""Brainstorm look (research only, descriptive, the 3 already-seen days): WHO IS UNDERWATER at each plan signal's trigger
close. Aggressive lots (Dext) done at a worse price than the trigger close P are 'trapped': buyers who lifted above P,
sellers who hit below P. In the fader's terms: FUEL = trapped pushers (they must exit the fade's way); AGAINST = trapped
lots on the fader's own side (they must exit against the fade). Only minutes strictly before the trigger close.
Run from the tapemap folder with days as arguments."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_measure as B
X, ruler, M, HM = B.X, B.ruler, B.M, B.HM


def trapped(fl, px, sg, m0, k, P):
    """(fuel, against): pushers' lots worse than P, fader-side lots worse than P, minutes m0..k-1."""
    fuel = ag = 0.0
    for m in range(m0, k):
        d, v, o = fl["delta"].get(HM(m)), (fl["vol"] or {}).get(HM(m)), px.get(HM(m))
        if d is None or not v or not o:
            continue
        mid = (o["h"] + o["l"] + o["c"]) / 3.0
        push_lots, fade_lots = (v - sg * d) / 2.0, (v + sg * d) / 2.0
        if sg * (P - mid) > 0:      # pushers did these at a worse price than P (sold lower for a BUY fade)
            fuel += push_lots
        elif sg * (P - mid) < 0:    # the fader's own side did these at a worse price than P
            ag += fade_lots
    return fuel, ag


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
        P = px[HM(k - 1)]["c"]
        out = []
        for lab, m0 in (("day", M("09:15")), ("ex-open15", M("09:30")), ("last60", k - 60), ("last30", k - 30)):
            fu, ag = trapped(fl, px, sg, max(m0, M("09:15")), k, P)
            out.append(f"{lab} {fu:6.0f} v {ag:6.0f} = {100 * fu / (fu + ag) if fu + ag else float('nan'):3.0f}%")
        print(f"{day} {s['side']:4} close {HM(k)} | " + " | ".join(out) + f" -> alone {r.get('pts')}, best {r.get('best')}")


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
