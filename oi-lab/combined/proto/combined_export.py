"""combined_export.py -- merge the OI day export, the flow day export and the weave reads into one JSON per day.

    python -X utf8 -I combined_export.py 2026-10-22 NIFTY BANKNIFTY
"""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "proto"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "flow", "proto"))
from weave import run

OI_MOCK = os.path.join(HERE, "..", "..", "mockup")
FLOW_MOCK = os.path.join(HERE, "..", "..", "flow", "mockup")
OUT = os.path.join(HERE, "..", "mockup")


def export(day, idxs):
    oi = json.load(open(os.path.join(OI_MOCK, f"data_{day}.json"), encoding="utf-8"))
    fl = json.load(open(os.path.join(FLOW_MOCK, f"flow_{day}.json"), encoding="utf-8"))
    doc = {"day": day, "idx": {}}
    for idx in idxs:
        o = oi["idx"].get(idx)
        f = fl["idx"].get(idx)
        if not o or "error" in o or not f or "error" in f:
            doc["idx"][idx] = {"error": "missing OI or flow export"}
            continue
        rows, ch, fm = run(idx, day)
        reads = {}
        for r in rows:
            reads.setdefault(r["m"], []).append({"kind": r["kind"], "read": r["read"], "why": r["why"],
                                                 "oi": r["oi"]["state"], "oi_phrase": r["oi"]["phrase"],
                                                 "flow": r["flow"]["state"], "flow_phrase": r["flow"]["phrase"]})
        fby = {m["m"]: m for m in f["minutes"]}
        for m in o["minutes"]:
            fm_ = fby.get(m["m"])
            m["tape"] = None if not fm_ else {k: fm_[k] for k in ("c", "h", "l", "vol", "buy", "sell", "delta", "cvd", "imb5", "aq5", "bq5", "ladder", "bigpx", "oi", "reads", "spread")}
            m["weave"] = reads.get(m["m"], [])
        o["flow_lot"] = f["lot"]
        doc["idx"][idx] = o
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"combined_{day}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    return path, os.path.getsize(path)


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-10-22"
    idxs = sys.argv[2:] or ["NIFTY"]
    p, n = export(day, idxs)
    print(f"wrote {p} ({n/1e6:.1f} MB)")
