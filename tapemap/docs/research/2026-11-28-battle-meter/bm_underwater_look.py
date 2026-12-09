# -*- coding: utf-8 -*-
"""Brainstorm look (research only, descriptive, the 3 already-seen days): at each plan signal's trigger close, how many of
the PUSHERS' aggressive lots (Dext: buy lots for a SELL fade, sell lots for a BUY fade) were done at a worse price than the
trigger close, i.e. are underwater. Only minutes strictly before the trigger close. Run from the tapemap folder:
    python -X utf8 docs/research/2026-11-28-battle-meter/bm_underwater_look.py 2026-10-21 2026-10-28 2026-11-06"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_measure as B
X, ruler, M, HM = B.X, B.ruler, B.M, B.HM


def run(day):
    ones = ruler.ones_of(day)
    st = X.day_state(day, ones)
    res = {(r["t"], r["side"]): r for r in st["results"]}
    px = {o["t"]: o for o in ones}
    fl = B.load_flow(day)
    for s in st["signals"]:
        sg = 1 if s["side"] == "BUY" else -1          # pushers are -sg
        k = M(s["t"]) + 3
        r = res.get((s["t"], s["side"]), {})
        P = px[HM(k - 1)]["c"]                         # the trigger close price
        tot = und = und30 = tot30 = 0.0
        for m in range(M("09:15"), k):
            d, v, o = fl["delta"].get(HM(m)), (fl["vol"] or {}).get(HM(m)), px.get(HM(m))
            if d is None or not v or not o:
                continue
            lots = (v - sg * d) / 2.0                  # the pushers' aggressive lots this minute
            mid = (o["h"] + o["l"] + o["c"]) / 3.0
            w = sg * (P - mid) > 0                     # done at a worse price than P for the pushers = underwater
            tot += lots; und += lots * w
            if m >= k - 30:
                tot30 += lots; und30 += lots * w
        ext = s["ext"]
        print(f"{day} {s['side']:4} close {HM(k)}  P {P:8.1f} ({abs(P - ext):4.0f} off the extreme)  underwater {und:7.0f} lots = "
              f"{100 * und / tot if tot else 0:4.0f}% of the pushers' day ({tot:7.0f}) | last 30 min: {und30:6.0f} = "
              f"{100 * und30 / tot30 if tot30 else 0:3.0f}%  -> alone {r.get('pts')}, best {r.get('best')}")


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
