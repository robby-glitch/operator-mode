"""Causal check: jarvis.build(day, idx, upto=CUT) vs the full-day build, on every per-minute field the algo reads,
for minutes < CUT. Any difference = a leak the replay would otherwise inherit. Read-only."""
import json
import os
import sys

TAPEMAP = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tapemap")
sys.path.insert(0, TAPEMAP)
os.chdir(TAPEMAP)
import jarvis  # noqa: E402

day, idx, cut = (sys.argv[1] if len(sys.argv) > 1 else "2026-10-21"), (sys.argv[2] if len(sys.argv) > 2 else "NIFTY"), (sys.argv[3] if len(sys.argv) > 3 else "11:00")
full = jarvis.build(day, idx, upto=None, fill=True)
part = jarvis.build(day, idx, upto=int(cut[:2]) * 60 + int(cut[3:]), fill=True)
n = len(part["mins"])
assert full["mins"][:n] == part["mins"], (full["mins"][:n][-3:], part["mins"][-3:])
diffs = {}


def cmp(name, a, b):
    bad = [i for i in range(n) if json.dumps(a[i], sort_keys=True, default=str) != json.dumps(b[i], sort_keys=True, default=str)]
    diffs[name] = bad


for k in ("fut", "fhi", "flo", "fo", "fvol", "flow", "spot", "vwap", "sd", "oi", "f_src", "flow_src"):
    cmp(k, full[k][:n], part[k][:n])
cmp("legs.rows", full["legs"]["rows"][:n], part["legs"]["rows"][:n])
cmp("legs.day.flips", full["legs"]["day"]["flips"][:n], part["legs"]["day"]["flips"][:n])
cmp("action", full["reads"]["action"][:n], part["reads"]["action"][:n])
cmp("speed", full["reads"]["speed"][:n], part["reads"]["speed"][:n])
cmp("writers", full["reads"]["writers"][:n], part["reads"]["writers"][:n])
cmp("timeline", full["timeline"][:n], part["timeline"][:n])
fs = [s for s in full["sides"] if s["t"] < cut]
ps = [s for s in part["sides"] if s["t"] < cut]
diffs["sides(t<cut)"] = [] if json.dumps(fs, sort_keys=True) == json.dumps(ps, sort_keys=True) else ["differ", len(fs), len(ps)]
fp = [p for p in full["pushes"] if (p.get("am") or p["t"]) < cut]
pp = [p for p in part["pushes"] if (p.get("am") or p["t"]) < cut]
diffs["pushes(am<cut)"] = [] if json.dumps(fp, sort_keys=True, default=str) == json.dumps(pp, sort_keys=True, default=str) else ["differ", len(fp), len(pp)]
fz = [z for z in full["zone"] if z["t"] < cut]
pz = [z for z in part["zone"] if z["t"] < cut]
diffs["zone(t<cut)"] = [] if fz == pz else ["differ", len(fz), len(pz)]
fo_ = {t: v for t, v in full["ctx"]["opt"].items() if t < cut}
po_ = {t: v for t, v in part["ctx"]["opt"].items() if t < cut}
diffs["ctx.opt(t<cut)"] = [] if fo_ == po_ else ["differ"]
diffs["ctx.em"] = [] if full["ctx"].get("em") == part["ctx"].get("em") else ["differ", full["ctx"].get("em"), part["ctx"].get("em")]
print(f"{day} {idx} cut {cut}: {n} minutes compared")
for k, v in diffs.items():
    if v:
        print(f"  LEAK {k}: {v[:8]}{' ...' if len(v) > 8 else ''}")
        if isinstance(v[0], int):
            i = v[0]
            print("    full:", json.dumps(full[k][i] if k in full else None, default=str)[:300])
    else:
        print(f"  ok   {k}")
