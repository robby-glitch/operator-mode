"""Her 20 Nov ask: would the story-board read (daybook.sheet) at each plan signal have skipped the obvious losers?

RULE, written before any result was read: skip a FADE (a SELL into an up-leg, a BUY into a down-leg, the sheet's leg) when
the sheet's VERDICT at the signal's 3-min close says the leg is still defended -- "The <move>-leg is real" or "PAUSE, not a
turn". Take it on "TURN FORMING", "writers are turning", "First sign" or "Mixed". A signal WITH the sheet's leg is taken.
Outcome: execute's own per-signal result (her stop at the extreme, else held to 15:00). Counts only, no rate. Read-only."""
import collections
import sys

sys.path.insert(0, ".")
import daybook
import execute
import jarvis

DAYS = sys.argv[1:] or ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-11",
                        "2026-11-12", "2026-11-13", "2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20"]
M, HM = execute.M, execute.HM


def group(sig_side, sh):
    v = sh["read"][-1][len("VERDICT: "):]
    D = 1 if "the up-leg" in sh["read"][0] else -1 if "the down-leg" in sh["read"][0] else 0
    fade = (sig_side == "SELL" and D > 0) or (sig_side == "BUY" and D < 0)
    if not fade:
        return "WITH the leg / no leg (taken)", v
    if v.startswith(("The up-leg is real", "The down-leg is real", "PAUSE, not a turn")):
        return "SKIP: leg defended", v
    if v.startswith(("TURN FORMING", "The writers are turning", "First sign")):
        return "TAKE: turn signs", v
    return "TAKE: mixed", v


G = collections.defaultdict(list)
for day in DAYS:
    fr = jarvis.build(day, "NIFTY", None, fill=True)
    ex = execute.for_frame(fr)
    if not ex.get("ok"):
        print(day, ex.get("why")); continue
    fr["exec"] = ex
    res = {(r["t"], r["side"]): r for r in ex.get("results") or ()}
    for s in ex["signals"]:
        up = HM(M(s["t"]) + 2)
        sh = daybook.sheet(fr, up)
        if not sh.get("ok"):
            g, v = "could not read", sh.get("why")
        else:
            g, v = group(s["side"], sh)
        r = res.get((s["t"], s["side"])) or {}
        row = dict(day=day, t=up, side=s["side"], px=s["px"], risk=s["risk"], plan=s.get("b"), pts=r.get("pts"), best=r.get("best"),
                   stop=r.get("stop"), verdict=v, flow=(sh.get("pieces") or {}).get("flow", {}).get("state") if sh.get("ok") else None)
        G[g].append(row)
        print(f"{day} {up} {s['side']:4} {s['px']:,.0f}f plan {row['plan']:5} | {g:28} | pts {row['pts']} best {row['best']} stop {row['stop']} | {v[:95]}")
print()
for g, rows in G.items():
    stopped = sum(1 for r in rows if r["stop"]); pts = [r["pts"] for r in rows if r["pts"] is not None]
    print(f"{g}: {len(rows)} signals · stopped {stopped} · held to 15:00 {len(rows) - stopped} · points sum {sum(pts):+,.0f} · "
          f"best ≥ 60 on {sum(1 for r in rows if (r['best'] or 0) >= 60)}")
