"""Probe: what a jarvis.build frame holds (keys, shapes, sample rows). Read-only; writes nothing."""
import json
import os
import sys
import time

TAPEMAP = r"C:\Users\kaam\Desktop\operator mode\tapemap"
sys.path.insert(0, TAPEMAP)
os.chdir(TAPEMAP)

import jarvis  # noqa: E402

day, idx = (sys.argv[1] if len(sys.argv) > 1 else "2026-10-29"), (sys.argv[2] if len(sys.argv) > 2 else "NIFTY")
t0 = time.time()
d = jarvis.build(day, idx, upto=None, fill=True)
print("build secs", round(time.time() - t0, 2))
N = len(d["mins"])
print("mins", N, d["mins"][0], d["mins"][-1])


def shape(v):
    if isinstance(v, list):
        return f"list[{len(v)}]" + (f" of {type(v[0]).__name__}" if v else "")
    if isinstance(v, dict):
        return f"dict[{len(v)}] keys={list(v)[:12]}"
    return f"{type(v).__name__}={str(v)[:60]}"


for k in sorted(d):
    print(f"  {k:12s} {shape(d[k])}")
print("\nREADS keys:")
for k in sorted(d["reads"]):
    print(f"  reads.{k:12s} {shape(d['reads'][k])}")
print("\nCTX keys:", list(d.get("ctx", {}).keys())[:40])
print("\nLEGS keys:", list(d["legs"].keys()))
rows = d["legs"]["rows"]
i = min(60, N - 1)
print("legs row[60]:", json.dumps(rows[i], default=str)[:1500])
print("\nlegs.day:", json.dumps({k: (v[i] if isinstance(v, list) and len(v) == N else v) for k, v in d["legs"].get("day", {}).items()}, default=str)[:800])
print("\nACTION row[60]:", json.dumps(d["reads"]["action"][i], default=str)[:1500])
print("\nCALL (final):", json.dumps(d["call"], default=str)[:3000])
print("\nHEALTH:", json.dumps(d["health"], default=str)[:1500])
print("\nsample per-minute at 60:", {k: d[k][i] for k in d if isinstance(d[k], list) and len(d[k]) == N and not isinstance(d[k][i], (dict, list))})
for k in d:
    if isinstance(d[k], list) and len(d[k]) == N and isinstance(d[k][i], dict):
        print(f"  {k}[60] =", json.dumps(d[k][i], default=str)[:600])
print("\nsides[0..2]:", json.dumps((d.get("sides") or [])[:2], default=str)[:1200])
print("\npushes[:3]:", json.dumps((d.get("pushes") or [])[:3], default=str)[:1200])
print("\nholes:", d.get("holes"))
