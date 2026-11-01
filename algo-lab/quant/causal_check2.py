"""causal_check2.py -- the demo checked ONE day at ONE cut. This checks the CACHE itself (built full-day at 13:16 by the
demo) against fresh jarvis.build(upto=CUT) frames on more days and cuts, including both roll days and 0-DTE days.

A field that differs for any minute < CUT = the cache leaks the future into that minute. Read-only on tapemap/
(jarvis.build's call path writes nothing for past days: checked by grep and by the empty find -newer on data/).
Writes only algo-lab/quant/out/causal_check2.txt.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO_CACHE = os.path.join(os.path.dirname(HERE), "cache")
TAPEMAP = os.path.join(os.path.dirname(os.path.dirname(HERE)), "tapemap")
OUT = os.path.join(HERE, "out", "causal_check2.txt")
sys.path.insert(0, TAPEMAP)
os.chdir(TAPEMAP)
import jarvis  # noqa: E402

CASES = [("2026-09-29", "NIFTY"), ("2026-09-29", "SENSEX"), ("2026-10-08", "NIFTY"), ("2026-10-22", "SENSEX"),
         ("2026-10-27", "NIFTY"), ("2026-10-29", "NIFTY"), ("2026-10-29", "SENSEX")]
CUTS = ["09:50", "13:00"]
LEG_KEYS = ("dir", "origin", "extreme", "extreme_t", "pts", "toot", "quality")


def per_of(d, i):
    rows = (d.get("legs") or {}).get("rows") or []
    t = d["mins"][i]
    r = rows[i] if i < len(rows) and rows[i].get("t") == t else {}
    g = r.get("leg") or {}
    a = ((d.get("reads") or {}).get("action") or [{}] * (i + 1))[i] or {}
    s = ((d.get("reads") or {}).get("speed") or [{}] * (i + 1))[i] or {}
    w = ((d.get("reads") or {}).get("writers") or [{}] * (i + 1))[i] or {}
    tl = (d.get("timeline") or [{}] * (i + 1))[i]
    tl = tl if isinstance(tl, dict) else {}
    flips = ((d.get("legs") or {}).get("day") or {}).get("flips") or []
    return {"fc": d["fut"][i], "fh": d["fhi"][i], "fl": d["flo"][i], "spot": d["spot"][i], "vwap": d["vwap"][i],
            "sd": d["sd"][i], "lean": r.get("lean"), "leg": {k: g.get(k) for k in LEG_KEYS} if g else None,
            "flips": flips[i] if i < len(flips) else None, "wst": w.get("state"), "spw": s.get("word"), "spd": s.get("dir"),
            "W": (a.get("count") or {}).get("with"), "A": (a.get("count") or {}).get("against"),
            "fronts": [[f.get("k"), f.get("side"), f.get("state")] for f in (tl.get("fronts") or ())][:4]}


def cached(p):
    x = dict((k, p.get(k)) for k in ("fc", "fh", "fl", "spot", "vwap", "sd", "lean", "flips", "wst", "spw", "spd", "W", "A"))
    x["leg"] = {k: p["leg"].get(k) for k in LEG_KEYS} if p.get("leg") else None
    x["fronts"] = [f[:3] for f in (p.get("fronts") or ())][:4]
    return x


lines = []
for day, idx in CASES:
    with open(os.path.join(DEMO_CACHE, f"feat_{idx}_{day}.json"), encoding="utf-8") as f:
        o = json.load(f)
    for cut in CUTS:
        part = jarvis.build(day, idx, upto=int(cut[:2]) * 60 + int(cut[3:]), fill=True)
        n = len(part["mins"])
        bad = {}
        for i in range(n):
            if part["mins"][i] != o["mins"][i]:
                bad.setdefault("mins", []).append(part["mins"][i])
                continue
            a, b = per_of(part, i), cached(o["per"][i])
            for k in a:
                if json.dumps(a[k], sort_keys=True, default=str) != json.dumps(b[k], sort_keys=True, default=str):
                    bad.setdefault(k, []).append(o["mins"][i])
        msg = f"{day} {idx} cut {cut}: {n} minutes · " + ("ALL FIELDS IDENTICAL" if not bad else
                                                             "DIFF " + "; ".join(f"{k} at {v[:4]} ({len(v)} min)" for k, v in bad.items()))
        print(msg, flush=True)
        lines.append(msg)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
