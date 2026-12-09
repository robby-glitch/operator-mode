"""Her 20 Nov "Yes, test it": ZONE + COUNTERATTACK = the trade; zone without a counterattack yet = WAIT (the stage framework:
location -> attack tires (THAKAN) -> defender counterattacks (FADE-D) -> price turns -> positions adjust -> labels).

RULE, written before the run. A plan signal (her zone trigger, side S, known at its 3-min close C) is
  WITH COUNTERATTACK  when a NIFTY FADE-D row of the same side has its episode window around the signal (row t <= C <= row
                      end, FADE-D's own window) AND an `entry` (FADE-D's stage-2 confirmation) at entry.t <= C;
  EPISODE, NO ENTRY   when such an episode exists but its entry is absent or later than C (attack tiring, no counterattack yet);
  NO EPISODE          otherwise.
The last two together are WAIT.
PASS BAR, written before the run: (a) the WAIT group's points sum below zero AND (b) no WAIT signal had a best move >= 150
pts; under 15 rows in WAIT = INCONCLUSIVE (shown, logged forward, not live). Fail (a) or (b) = DEAD.
Outcomes are execute's own per-signal result (her stop at the extreme, else held to 15:00), read from a story_skip.py run's
output (its rows carry them). FADE-D rows are the live forward log (data/confluence_log.jsonl), causal by their own clock.
Counts only, never a rate. Read-only.

    python tools/review/counterattack_test.py <story_skip output file>"""
import ast
import collections
import json
import re
import sys


def M(t):
    return int(t[:2]) * 60 + int(t[3:5])


def fade_d(path="data/confluence_log.jsonl"):
    out = collections.defaultdict(list)
    for line in open(path, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("setup") != "FADE-D" or r.get("index") != "NIFTY":
            continue
        e = r.get("entry")
        if isinstance(e, str):
            e = None if e in ("None", "") else ast.literal_eval(e)
        out[str(r.get("day"))[:10]].append({"side": r.get("side"), "t": r.get("t"), "end": r.get("end"), "entry": (e or {}).get("t")})
    return out


def main(path):
    fd = fade_d()
    rows = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"(\S+) (\d\d:\d\d) (BUY|SELL)\s+\S+ plan (\S+)\s+\| .+?\| pts (\S+) best (\S+) stop (\S+)", line)
        if not m:
            continue
        day, C, side = m[1], m[2], m[3]
        eps = [x for x in fd.get(day, ()) if x["side"] == side and x["t"] and x["end"] and M(x["t"]) <= M(C) <= M(x["end"])]
        hit = [x for x in eps if x["entry"] and M(x["entry"]) <= M(C)]
        g = "WITH COUNTERATTACK" if hit else "EPISODE, NO ENTRY" if eps else "NO EPISODE"
        rows.append(dict(day=day, t=C, side=side, g=g, pts=None if m[5] == "None" else float(m[5]), best=float(m[6]), stop=m[7] != "None",
                         fd=", ".join(f"{x['t']}–{x['end']} entry {x['entry'] or '—'}" for x in eps) or "—"))
    for r in rows:
        print(f"{r['day']} {r['t']} {r['side']:4} | {r['g']:18} | pts {r['pts']} best {r['best']} {'STOP' if r['stop'] else 'held'} | FADE-D {r['fd']}")
    print()
    G = collections.defaultdict(list)
    for r in rows:
        G[r["g"]].append(r)
        if r["g"] != "WITH COUNTERATTACK":
            G["WAIT (both)"].append(r)
    for g in ("WITH COUNTERATTACK", "EPISODE, NO ENTRY", "NO EPISODE", "WAIT (both)"):
        rs = G.get(g, [])
        pts = [x["pts"] for x in rs if x["pts"] is not None]
        print(f"{g}: {len(rs)} signals · stopped {sum(x['stop'] for x in rs)} · held {len(rs) - sum(x['stop'] for x in rs)} · "
              f"points {sum(pts):+,.0f} · best >= 150 on {sum(1 for x in rs if x['best'] >= 150)}")
    w = G.get("WAIT (both)", [])
    a = sum(x["pts"] for x in w if x["pts"] is not None) < 0
    b = not any(x["best"] >= 150 for x in w)
    v = "DEAD (a)" if not a else "DEAD (b)" if not b else "INCONCLUSIVE (c): under 15 WAIT rows" if len(w) < 15 else "PASSES (a), (b), (c)"
    print(f"\nPASS BAR on {len(w)} WAIT signals: (a) points below zero {'✓' if a else '✗'} · (b) no best >= 150 {'✓' if b else '✗'} → {v}")


if __name__ == "__main__":
    main(sys.argv[1])
