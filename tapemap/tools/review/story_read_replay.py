"""The story read (spec docs/superpowers/specs/2026-11-20-story-read-design.md) at every plan signal on the replayed NIFTY
days, scored by execute's own per-signal result (her stop at the extreme, else held to 15:00).

PASS BAR, stated in the spec before any run: (a) the skipped signals' points sum below zero; (b) no skipped signal had a
best move >= 150 pts; (c) under 15 skipped rows = INCONCLUSIVE (shown, logged forward, not live). Fail (a) or (b) = DEAD.
Counts only, never a rate. Read-only: run after 15:40 IST, never against her live server.

    python tools/review/story_read_replay.py [--lines] [YYYY-MM-DD ...]"""
import collections
import sys

sys.path.insert(0, ".")
import daybook  # noqa: E402
import execute  # noqa: E402
import jarvis  # noqa: E402

DAYS = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-11", "2026-11-12",
        "2026-11-13", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]


def main(argv):
    show = "--lines" in argv
    days = [a for a in argv if a[:2] == "20"] or DAYS
    G = collections.defaultdict(list)
    for day in days:
        fr = jarvis.build(day, "NIFTY", None, fill=True)
        ex = execute.for_frame(fr)
        if not ex.get("ok"):
            print(day, "could not check —", ex.get("why"))
            continue
        fr["exec"], fr["adr"] = ex, execute.adr_of(day)
        res = {(r["t"], r["side"]): r for r in ex.get("results") or ()}
        for s in ex["signals"]:
            up = execute.HM(execute.M(s["t"]) + 2)
            r = daybook.read_at(fr, up, s["side"])
            o = res.get((s["t"], s["side"])) or {}
            g = "could not read" if not r.get("ok") else "SKIP" if r["skip"] else r["so"].split(" — ")[0]
            G[g].append(dict(day=day, t=up, side=s["side"], pts=o.get("pts"), best=o.get("best"), stop=o.get("stop")))
            lean = r.get("lean") or {}
            print(f"{day} {up} {s['side']:4} {s['px']:,.0f}f plan {s.get('b') or '—':5} | {g:16} | "
                  f"{lean.get('up', '?')}▲ {lean.get('down', '?')}▼ {lean.get('even', '?')}= | "
                  f"pts {o.get('pts')} best {o.get('best')} stop {o.get('stop')}")
            if show and r.get("ok"):
                print("    " + "\n    ".join(daybook.read_lines(r)))
    print()
    for g, rows in sorted(G.items()):
        pts = [x["pts"] for x in rows if x["pts"] is not None]
        print(f"{g}: {len(rows)} signals · stopped {sum(1 for x in rows if x['stop'])} · points {sum(pts):+,.0f} · "
              f"best >= 150 on {sum(1 for x in rows if (x['best'] or 0) >= 150)}")
    sk = G.get("SKIP", [])
    a = sum(x["pts"] for x in sk if x["pts"] is not None) < 0
    b = not any((x["best"] or 0) >= 150 for x in sk)
    verdict = ("DEAD (a)" if not a else "DEAD (b)" if not b else "INCONCLUSIVE (c): under 15 skipped rows" if len(sk) < 15
               else "PASSES (a), (b), (c)")
    print(f"\nPASS BAR on {len(sk)} skipped: (a) points below zero {'✓' if a else '✗'} · (b) no best >= 150 {'✓' if b else '✗'} → {verdict}")


if __name__ == "__main__":
    main(sys.argv[1:])
