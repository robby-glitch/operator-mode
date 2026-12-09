# -*- coding: utf-8 -*-
"""The day walked as a trader (AGREEMENT-2026-11-28.md section 11): take or leave each plan signal in time order.
Description only (every day here has been read). Run from the tapemap folder:
    python -X utf8 docs/research/2026-11-28-battle-meter/wl_trade.py     -> wl_trade_out.txt (every signal) + totals"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wl_build as W
from wl_test import name

STAND = 3


def walk(rows):
    """rows of one day in time order -> list of (w, action, why, pts counted)."""
    out, hand, stops = [], None, []                      # hand = the open trade's row; stops = stop times of taken trades
    for w in rows:
        now, sg = w["close"], (1 if w["side"] == "BUY" else -1)
        if hand and hand["stop"] and hand["stop"] <= now:  # the trade in hand was stopped before this signal
            hand = None
        nm = name(w)
        if w["pts"] is None:
            out.append([w, "LEAVE", "no outcome on record", None]); continue
        if hand:
            hs = 1 if hand["side"] == "BUY" else -1
            if hs == sg:
                out.append([w, "LEAVE", "already in", None]); continue
            open_pts = hs * (w["px"] - hand["px"])
            if open_pts > 0:
                out.append([w, "LEAVE", "holding the leg", None]); continue
            if nm == "NO TARGET":
                out.append([w, "LEAVE", "nobody to target", None]); continue
            for o in out:                                 # flip: the trade in hand is closed at this price
                if o[0] is hand:
                    o[3], o[2] = round(open_pts, 1), o[2] + " -> flipped out"
            out.append([w, "TAKE", f"flip ({nm})", w["pts"]]); hand = w
            if w["stop"]: stops.append(w["stop"])
            continue
        if nm == "NO TARGET":
            out.append([w, "LEAVE", "nobody to target", None]); continue
        if sum(1 for s in stops if s <= now) >= STAND:
            out.append([w, "LEAVE", "stand-down", None]); continue
        out.append([w, "TAKE", nm, w["pts"]]); hand = w
        if w["stop"]: stops.append(w["stop"])
    return out


def main():
    study, hold = W.split()
    lines, days = [], []
    for d in sorted(study + hold):
        rows = sorted(W.build_day(d), key=lambda w: w["close"])
        if not rows:
            continue
        res = walk(rows)
        took = [o for o in res if o[1] == "TAKE"]
        days.append({"day": d, "E": bool(rows[0]["E"]), "half": "study" if d in study else "held-out", "res": res,
                     "pol": sum(o[3] for o in took), "n": len(took),
                     "alone": sum(w["pts"] for w in rows if w["pts"] is not None),
                     "planb": sum(w["pts"] for w in rows if w["pts"] is not None and w["b"] == "TAKEN")})
        lines.append(f"\n{d}{' EXPIRY' if rows[0]['E'] else ''}")
        for w, act, why, pts in res:
            lines.append(f"  {w['close']} {w['side']:4} {name(w):9} alone {w['pts'] if w['pts'] is not None else 'n/a':>7} best {w['best']} "
                         f"| {act:5} {why:34} | counted {pts if pts is not None else '-'}")
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "wl_trade_out.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    def tot(ds, lab):
        took = sorted((o[3] for x in ds for o in x["res"] if o[1] == "TAKE"), reverse=True)
        sig = sum(len(x["res"]) for x in ds)
        print(f"{lab:26} {len(ds):2d} days | all alone {sum(x['alone'] for x in ds):+8.1f} ({sig} signals) | plan B taken {sum(x['planb'] for x in ds):+8.1f} | "
              f"WALK {sum(took):+8.1f} on {len(took)} trades, {sum(t > 0 for t in took)} up / {sum(t <= 0 for t in took)} down, without best 3 {sum(took[3:]):+8.1f} | "
              f"days up {sum(x['pol'] > 0 for x in ds)} / down {sum(x['pol'] < 0 for x in ds)} / no trade {sum(x['n'] == 0 for x in ds)} | worst day {min((x['pol'] for x in ds), default=0):+.1f}")
    ne = [x for x in days if not x["E"]]
    tot(ne, "NOT EXPIRY, all")
    tot([x for x in ne if x["half"] == "study"], "  study half")
    tot([x for x in ne if x["half"] == "held-out"], "  held-out half")
    tot([x for x in days if x["E"]], "EXPIRY (apart)")
    print("\nwhat the walk LEFT, not expiry (signals, up/down, what they did alone):")
    left = {}
    for x in ne:
        for w, act, why, pts in x["res"]:
            if act == "LEAVE" and w["pts"] is not None:
                left.setdefault(why, []).append(w["pts"])
    for why, p in sorted(left.items(), key=lambda kv: sum(kv[1])):
        print(f"  {why:22} {len(p):3d} signals, {sum(v > 0 for v in p)} up / {sum(v <= 0 for v in p)} down, alone sum {sum(p):+8.1f}, biggest left {max(p):+.1f}")
    print("\nwhat the walk TOOK, not expiry:")
    took = {}
    for x in ne:
        for w, act, why, pts in x["res"]:
            if act == "TAKE":
                took.setdefault(why.split(" ->")[0], []).append(pts)
    for why, p in sorted(took.items(), key=lambda kv: -sum(kv[1])):
        print(f"  {why:22} {len(p):3d} trades, {sum(v > 0 for v in p)} up / {sum(v <= 0 for v in p)} down, sum {sum(p):+8.1f}")
    print("\nby day, not expiry (walk | all alone | plan B taken):")
    print("  " + " ; ".join(f"{x['day'][5:]} {x['pol']:+.0f}|{x['alone']:+.0f}|{x['planb']:+.0f}" for x in ne))


if __name__ == "__main__":
    main()
