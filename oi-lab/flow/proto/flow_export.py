"""flow_export.py -- per-minute order-flow data for the flow mockup (and the combined one). Writes flow/mockup/flow_<day>.json.

    python -X utf8 -I flow_export.py 2026-10-22 NIFTY BANKNIFTY
"""
from __future__ import annotations

import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "proto"))
from oilab import load_chain, hhmm
from flowlab import load_book, flow_minutes, LOT
from flowdet import detect

OUT = os.path.join(HERE, "..", "mockup")


def export(day, idxs):
    doc = {"day": day, "idx": {}}
    for idx in idxs:
        bk = load_book(idx, day)
        if not bk:
            doc["idx"][idx] = {"error": "no book record"}
            continue
        fm = flow_minutes(idx, bk)
        rows, ch, _ = detect(idx, day, fm=fm)
        reads = {}
        for r in rows:
            reads.setdefault(r["m"], []).append({k: v for k, v in r.items() if k not in ("big",)} | {"big": r["big"][:3]})
        # adaptive big-volume-at-price threshold: p99 of per-minute per-price volume over the day so far (causal)
        vals = []
        minutes = []
        for m in sorted(fm):
            f = fm[m]
            lad = sorted(f["ladder"].items())
            thr = sorted(vals)[int(0.99 * len(vals))] if len(vals) >= 200 else None
            bigpx = [{"p": p, "b": round(b, 1), "s": round(s, 1)} for p, (b, s) in lad if thr and (b + s) >= thr]
            vals.extend(b + s for _, (b, s) in lad)
            minutes.append({"m": m, "t": f["t"], "o": f["o"], "h": f["h"], "l": f["l"], "c": f["c"],
                            "vol": round(f["vol"], 1), "buy": round(f["buy"], 1), "sell": round(f["sell"], 1),
                            "delta": round(f["delta"], 1), "cvd": round(f["cvd"], 1), "trades": f["trades"], "oi": f["oi"],
                            "spread": None if f["spread"] is None else round(f["spread"], 2),
                            "imb5": None if f["imb5"] is None else round(f["imb5"], 3),
                            "imb_book": None if f["imb_book"] is None else round(f["imb_book"], 3),
                            "aq5": None if f["aq5"] is None else round(f["aq5"] / LOT[idx], 1),
                            "bq5": None if f["bq5"] is None else round(f["bq5"] / LOT[idx], 1),
                            "pulls": [f["ask_pull"], f["bid_pull"]],
                            "ladder": [[p, round(b, 1), round(s, 1)] for p, (b, s) in lad],
                            "bigpx": bigpx, "thr": thr and round(thr, 1),
                            "spot": ch["spot"].get(m), "reads": reads.get(m, [])})
        doc["idx"][idx] = {"lot": LOT[idx], "minutes": minutes,
                           "coverage": {"first": minutes[0]["t"], "last": minutes[-1]["t"], "n": len(minutes)}}
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"flow_{day}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, separators=(",", ":"))
    return path, os.path.getsize(path)


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-10-22"
    idxs = sys.argv[2:] or ["NIFTY", "BANKNIFTY"]
    p, n = export(day, idxs)
    print(f"wrote {p} ({n/1e6:.1f} MB)")
