# -*- coding: utf-8 -*-
"""The re-walk with her definitions (AGREEMENT-2026-11-28.md section 23). Description only.
Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/wl_trade2.py  -> wl_trade2_out.txt + totals"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wl_build as W
import wl_trade as T1
cb, ruler, M = W.cb, W.ruler, W.M


def clean15(day, rows):
    """Her first-15 break: a completed 15-min candle wholly beyond the first-15 range on the push side."""
    b15 = cb.resample([q for q in ruler.ones_of(day) if q], 15)
    f = b15[0]
    for w in rows:
        S = 1 if w["side"] == "BUY" else -1
        done = [b for b in b15[1:] if M(b["t"]) + 15 <= M(w["close"])]
        w["nt"] = any((b["l"] > f["h"]) if S < 0 else (b["h"] < f["l"]) for b in done)


def walk(rows):
    out, hand = [], None
    for n, w in enumerate(rows, 1):
        now, sg = w["close"], (1 if w["side"] == "BUY" else -1)
        if hand and hand["stop"] and hand["stop"] <= now:
            hand = None
        if w["pts"] is None:
            out.append([w, "LEAVE", "no outcome on record", None]); continue
        if hand:
            hs = 1 if hand["side"] == "BUY" else -1
            if hs == sg:
                out.append([w, "LEAVE", "already in", None]); continue
            open_pts = hs * (w["px"] - hand["px"])
            if open_pts > 0:
                out.append([w, "LEAVE", "holding the leg", None]); continue
            if w["nt"]:
                out.append([w, "LEAVE", "first-15 broken (her skip)", None]); continue
            for o in out:
                if o[0] is hand:
                    o[3], o[2] = round(open_pts, 1), o[2] + " -> flipped out"
            out.append([w, "TAKE", "flip", w["pts"]]); hand = w
            continue
        if w["nt"]:
            out.append([w, "LEAVE", "first-15 broken (her skip)", None]); continue
        out.append([w, "TAKE", "first signal of the day" if n == 1 else "signal", w["pts"]]); hand = w
    return out


def main():
    study, hold = W.split()
    lines, days = [], []
    for d in sorted(study + hold):
        rows = sorted(W.build_day(d), key=lambda w: w["close"])
        if not rows:
            continue
        clean15(d, rows)
        res, r1 = walk(rows), T1.walk(rows)
        took = [o for o in res if o[1] == "TAKE"]
        days.append({"day": d, "E": bool(rows[0]["E"]), "res": res, "pol": sum(o[3] for o in took), "n": len(took),
                     "stops": sum(1 for o in took if o[0]["stop"]),
                     "v1": sum(o[3] for o in r1 if o[1] == "TAKE"),
                     "alone": sum(w["pts"] for w in rows if w["pts"] is not None),
                     "planb": sum(w["pts"] for w in rows if w["pts"] is not None and w["b"] == "TAKEN")})
        lines.append(f"\n{d}{' EXPIRY' if rows[0]['E'] else ''}")
        for w, act, why, pts in res:
            lines.append(f"  {w['close']} {w['side']:4} {'15-BROKEN' if w['nt'] else '         '} alone {w['pts'] if w['pts'] is not None else 'n/a':>7} best {w['best']} "
                         f"| {act:5} {why:36} | counted {pts if pts is not None else '-'}")
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wl_trade2_out.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    def tot(ds, lab):
        took = sorted((o[3] for x in ds for o in x["res"] if o[1] == "TAKE"), reverse=True)
        print(f"{lab:16} {len(ds):2d} days | alone {sum(x['alone'] for x in ds):+8.1f} | plan B {sum(x['planb'] for x in ds):+8.1f} | first walk {sum(x['v1'] for x in ds):+8.1f} | "
              f"RE-WALK {sum(took):+8.1f} on {len(took)} trades, {sum(t > 0 for t in took)} up / {sum(t <= 0 for t in took)} down, without best 3 {sum(took[3:]):+8.1f} | "
              f"days up {sum(x['pol'] > 0 for x in ds)} / down {sum(x['pol'] < 0 for x in ds)} / no trade {sum(x['n'] == 0 for x in ds)} | worst day {min((x['pol'] for x in ds), default=0):+.1f} | most trades in a day {max((x['n'] for x in ds), default=0)}")
    ne = [x for x in days if not x["E"]]
    tot(ne, "NOT EXPIRY")
    tot([x for x in days if x["E"]], "EXPIRY (apart)")
    print("\nwhat the re-walk LEFT, not expiry:")
    left = {}
    for x in ne:
        for w, act, why, pts in x["res"]:
            if act == "LEAVE" and w["pts"] is not None:
                left.setdefault(why, []).append(w["pts"])
    for why, p in sorted(left.items(), key=lambda kv: sum(kv[1])):
        print(f"  {why:28} {len(p):3d} signals, {sum(v > 0 for v in p)} up / {sum(v <= 0 for v in p)} down, alone sum {sum(p):+8.1f}, biggest left {max(p):+.1f}")
    print("what it TOOK, not expiry:")
    took = {}
    for x in ne:
        for w, act, why, pts in x["res"]:
            if act == "TAKE":
                took.setdefault(why.split(" ->")[0], []).append(pts)
    for why, p in sorted(took.items(), key=lambda kv: -sum(kv[1])):
        print(f"  {why:28} {len(p):3d} trades, {sum(v > 0 for v in p)} up / {sum(v <= 0 for v in p)} down, sum {sum(p):+8.1f}")
    print("by day, not expiry (re-walk | first walk | plan B | alone ; trades):")
    for i in range(0, len(ne), 6):
        print("  " + " ; ".join(f"{x['day'][5:]} {x['pol']:+.0f}|{x['v1']:+.0f}|{x['planb']:+.0f}|{x['alone']:+.0f} ;{x['n']}" for x in ne[i:i + 6]))


if __name__ == "__main__":
    main()
