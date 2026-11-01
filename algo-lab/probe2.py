"""Probe 2: deeper frame fields + days() + SENSEX lot/step. Read-only."""
import json
import os
import sys
import time

TAPEMAP = r"C:\Users\kaam\Desktop\operator mode\tapemap"
sys.path.insert(0, TAPEMAP)
os.chdir(TAPEMAP)
import jarvis  # noqa: E402

print("DAYS:", json.dumps(jarvis.days()))
day = sys.argv[1] if len(sys.argv) > 1 else "2026-10-29"
d = jarvis.build(day, "NIFTY", upto=None, fill=True)
N = len(d["mins"])
i = 60


def j(x, n=900):
    return json.dumps(x, default=str, ensure_ascii=False)[:n]


print("\nreads.speed[60]:", j(d["reads"]["speed"][i]))
print("reads.writers[60]:", j(d["reads"]["writers"][i]))
print("reads.notrade:", j(d["reads"]["notrade"]))
print("reads.signs[:2]:", j(d["reads"]["signs"][:2]))
print("reads.manage[:1]:", j(d["reads"]["manage"][:1]))
m = d["mins"][i]
lad = d["ladder"].get(m)
print("\nladder[10:15] type:", type(lad).__name__, "keys:", list(lad)[:10] if isinstance(lad, dict) else None)
if isinstance(lad, dict):
    k0 = list(lad)[0]
    print("ladder[10:15][first]:", j(lad[k0], 600))
ctx = d["ctx"]
for k in ("em", "em_why", "levels", "pd", "pw", "cpr", "rv", "opt", "dte", "vpin", "decode", "read", "bada", "conf", "vp", "absd", "marked"):
    print(f"ctx.{k}:", j(ctx.get(k), 700))
print("\nverdict:", j(d["verdict"], 600))
print("zone[:2]:", j(d["zone"][:2], 800))
print("runs:", j(d["runs"], 600))
print("fights:", j(d["fights"], 600))
print("strikes:", d["strikes"], "step", d["step"], "lot", d["lot"], "bar", d["bar"])
print("legs.pauses[:2]:", j(d["legs"]["pauses"][:2], 800))
print("legs.missing:", j(d["legs"]["missing"], 300))
# word sequence of the ACTION word (changes only)
prev = None
seq = []
for r in d["reads"]["action"]:
    w = (r["word"], r["lean"])
    if w != prev:
        seq.append(f"{r['since']} {r['word']}{'▲' if r['lean']==1 else '▼' if r['lean']==-1 else ''} W{r['count']['with']}A{r['count']['against']}")
        prev = w
print("\nACTION sequence:", " | ".join(seq))
prev = None
seq = []
for r in d["legs"]["rows"]:
    w = (r["word"], r.get("lean"))
    if w != prev:
        seq.append(f"{r['t']} {r['word']}{'▲' if r.get('lean')==1 else '▼' if r.get('lean')==-1 else ''}")
        prev = w
print("LEG word sequence:", " | ".join(seq)[:1500])

t0 = time.time()
s = jarvis.build(day, "SENSEX", upto=None, fill=True)
print("\nSENSEX build secs", round(time.time() - t0, 2), "mins", len(s["mins"]), "lot", s["lot"], "step", s["step"], "strikes", s["strikes"])
print("SENSEX f_src:", s["health"]["f_src"], "flow_src set:", set(s["flow_src"]))
print("SENSEX notes:", s["health"]["notes"])
prev = None
seq = []
for r in s["reads"]["action"]:
    w = (r["word"], r["lean"])
    if w != prev:
        seq.append(f"{r['since']} {r['word']}{'▲' if r['lean']==1 else '▼' if r['lean']==-1 else ''} W{r['count']['with']}A{r['count']['against']}")
        prev = w
print("SENSEX ACTION sequence:", " | ".join(seq))
