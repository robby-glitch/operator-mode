"""weave.py -- OI x order flow at the same extreme minute, resolved into ONE read.

Rule of the weave (WEAVE.md): the tape leads on timing (it reads the extreme minute from ticks), OI confirms on
positioning (who is standing there, on a 63-second clock). A read exists only when both legs have spoken; a conflict is
named TEST, never averaged away.

Combined read words at a HIGH (mirror at a LOW):
  TOP      writers present (DEFENDED / RANGE / ROLLING) or the pop's fuel gone (FRAGILE / COVERING) AND the tape shows
           buyers done (EXHAUST / SELL-INTO / ABSORB / DIVERGE)
  RUN      no wall (FRAGILE / COVERING / CHASING / ROLLING / QUIET) AND the tape shows real buyers or a vacuum
           (INITIATIVE / BUYING / PULL)
  TEST     a wall (DEFENDED / RANGE) under real buying (INITIATIVE / BUYING / PULL): undecided until ABSORB or PULL
  QUIET    neither leg has a read

    python -X utf8 -I weave.py NIFTY 2026-10-22
    python -X utf8 -I weave.py study NIFTY
"""
from __future__ import annotations

import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "proto"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "flow", "proto"))
from collections import defaultdict
from oilab import load_chain, hhmm, fut_expiry
from detector import run_day, fwd, dte, prior_for, detect as oi_detect, leg_states, THR_PCT
from flowdet import detect as flow_detect, book_days
from flowlab import load_book, flow_minutes

WALL = {"DEFENDED", "RANGE", "ROLLING"}
NO_WALL = {"FRAGILE", "COVERING", "CHASING", "QUIET", "PRESSING", "CAPITULATE", "FUEL"}
DONE = {"EXHAUST", "SELL-INTO", "BUY-INTO", "ABSORB", "DIVERGE"}
REAL = {"INITIATIVE", "BUYING", "SELLING", "PULL", "LIQUIDATION"}
# note: flow COVERING at a high = buyers hitting with fut OI falling (short covering) -> "real but borrowed"


def weave(kind, oi, fl):
    """(read, why) from the two states."""
    o, f = oi["state"], fl["state"]
    if kind == "H":
        if o in WALL and f in DONE:
            return "TOP", ("absorption at the wall" if f == "ABSORB" else "writers there, buyers done")
        if o in ("FRAGILE", "COVERING") and f in DONE:
            return "TOP", "covering pop ended in both legs (no new buyers, calls were the fuel)"
        if o == "CHASING" and f in DONE:
            return "TOP", "late put writers + buyers done (bulls trapped)"
        if o in WALL and f in ("INITIATIVE", "BUYING", "PULL"):
            return "TEST", "wall under real buying -- wait for ABSORB (top) or PULL (run)"
        if o in WALL and f == "COVERING":
            return "TEST", "wall vs short covering -- covering must stop first"
        if o in NO_WALL and f in ("INITIATIVE", "BUYING", "PULL"):
            return "RUN", ("trapped call writers + new longs (squeeze)" if o in ("FRAGILE", "COVERING") else "no wall, real buyers")
        if o == "ROLLING" and f in ("INITIATIVE", "BUYING", "PULL"):
            return "RUN", "wall retreating under initiative buying"
        if o in NO_WALL and f == "COVERING":
            return "TEST", "covering pop with no wall -- watch for exhaustion"
        if o in WALL and f in ("STACK", "SELLING"):
            return "TOP?", "wall in OI and in the book / sellers hitting -- top unless buyers return"
        if o == "QUIET" and f in DONE:
            return "TOP?", "tape only: buyers done, no writers standing (weaker)"
        return "QUIET", "no combined read"
    # LOW
    if o in WALL and f in DONE:
        return "BOTTOM", ("absorption at the wall" if f == "ABSORB" else "writers there, sellers done")
    if o in ("PRESSING", "CAPITULATE", "FUEL") and f in DONE:
        return "BOTTOM", "liquidation ended in both legs (no new sellers)"
    if o == "CHASING" and f in DONE:
        return "BOTTOM", "late call writers + sellers done (bears trapped)"
    if o in WALL and f in ("INITIATIVE", "SELLING", "PULL"):
        return "TEST", "wall under real selling -- wait for ABSORB (bottom) or PULL (run)"
    if o in WALL and f == "LIQUIDATION":
        return "TEST", "wall vs long liquidation -- liquidation must stop first"
    if o in NO_WALL and f in ("INITIATIVE", "SELLING", "PULL"):
        return "RUN", ("trapped put writers + new shorts (squeeze down)" if o in ("PRESSING", "CAPITULATE") else "no wall, real sellers")
    if o == "ROLLING" and f in ("INITIATIVE", "SELLING", "PULL"):
        return "RUN", "wall retreating under initiative selling"
    if o in NO_WALL and f == "LIQUIDATION":
        return "TEST", "liquidation with no wall -- watch for exhaustion"
    if o in WALL and f in ("STACK", "BUYING"):
        return "BOTTOM?", "wall in OI and in the book / buyers hitting -- bottom unless sellers return"
    if o == "QUIET" and f in DONE:
        return "BOTTOM?", "tape only: sellers done, no writers standing (weaker)"
    return "QUIET", "no combined read"


def run(idx, day):
    ch, fut, ux, prior, oi_rows = run_day(idx, day)
    fl_rows, _, fm = flow_detect(idx, day, ch=ch)
    fl_by = {(r["m"], r["kind"]): r for r in fl_rows}
    out = []
    for o in oi_rows:
        f = fl_by.get((o["m"], o["kind"]))
        if not f:
            continue
        read, why = weave(o["kind"], o, f)
        out.append({"m": o["m"], "t": o["t"], "kind": o["kind"], "spot": o["spot"], "fut": o["fut"], "ext": o["ext"],
                    "oi": o, "flow": f, "read": read, "why": why})
    return out, ch, fm


def episodes(rows, key):
    eps, cur = [], None
    for r in rows:
        k = (r["kind"], key(r))
        if cur and cur["key"] == k and r["m"] - cur["last"] <= 2:
            cur["last"] = r["m"]
            cur["n"] += 1
            continue
        cur = {"key": k, "first": r["m"], "last": r["m"], "n": 1, "row": r}
        eps.append(cur)
    return eps


def q(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-"
    n = len(xs)
    return f"n={n:3d} med {xs[n//2]:+6.0f} p25 {xs[n//4]:+6.0f} p75 {xs[3*n//4]:+6.0f} held>0 {sum(1 for x in xs if x > 0)}/{n}"


def study(idx):
    by = {"combined": defaultdict(list), "oi": defaultdict(list), "flow": defaultdict(list)}
    cells = defaultdict(list)          # (kind, oi_state, flow_state) -> fwd30, episode = run of the same cell
    cover = []
    for day in book_days(idx):
        if day >= "2026-10-23":
            continue
        try:
            rows, ch, fm = run(idx, day)
        except Exception as e:                      # noqa: BLE001
            print(f"{day}: FAILED {type(e).__name__}: {e}")
            continue
        cover.append((day, len(rows)))
        for name, key in (("combined", lambda r: r["read"]), ("oi", lambda r: r["oi"]["state"]), ("flow", lambda r: r["flow"]["state"])):
            for e in episodes(rows, key):
                r = e["row"]
                by[name][e["key"]].append(fwd(ch, r["m"], r["kind"], 30))
        for e in episodes(rows, lambda r: (r["oi"]["state"], r["flow"]["state"])):
            r = e["row"]
            cells[(r["kind"], r["oi"]["state"], r["flow"]["state"])].append(fwd(ch, r["m"], r["kind"], 30))
    print("days:", len(cover), "joint minutes:", sum(c[1] for c in cover))
    for name in ("combined", "oi", "flow"):
        print(f"\nBY {name.upper()} READ (same days, same minutes; 30m fwd, + = extreme held)")
        for k in sorted(by[name]):
            print(f"  {k[0]} {k[1]:<12} {q(by[name][k])}")
    print("\nOI x FLOW CELLS (30m, n>=10)")
    for k in sorted(cells):
        if len(cells[k]) >= 10:
            print(f"  {k[0]} {k[1]:<11} {k[2]:<12} {q(cells[k])}")
    # the grouped combinations WEAVE.md names
    groups = {
        "wall + ABSORB": lambda o, f: o in WALL and f == "ABSORB",
        "wall + EXHAUST/SELL-INTO/BUY-INTO": lambda o, f: o in WALL and f in ("EXHAUST", "SELL-INTO", "BUY-INTO"),
        "no-wall(FRAGILE/COVERING/PRESSING/CAPITULATE) + ABSORB": lambda o, f: o in ("FRAGILE", "COVERING", "PRESSING", "CAPITULATE") and f == "ABSORB",
        "no-wall + EXHAUST": lambda o, f: o in ("FRAGILE", "COVERING", "PRESSING", "CAPITULATE") and f == "EXHAUST",
        "CHASING + ABSORB/EXHAUST": lambda o, f: o == "CHASING" and f in ("ABSORB", "EXHAUST"),
        "wall + INITIATIVE/BUYING/SELLING": lambda o, f: o in WALL and f in ("INITIATIVE", "BUYING", "SELLING"),
        "no-wall + INITIATIVE/BUYING/SELLING": lambda o, f: o in NO_WALL and f in ("INITIATIVE", "BUYING", "SELLING"),
        "any + STACK": lambda o, f: f == "STACK",
        "any + PULL": lambda o, f: f == "PULL",
        "QUIET OI + ABSORB": lambda o, f: o == "QUIET" and f == "ABSORB",
    }
    print("\nGROUPED COMBINATIONS (30m)")
    for kind in ("H", "L"):
        for name, test in groups.items():
            xs = [x for (k, o, f), v in cells.items() if k == kind and test(o, f) for x in v]
            if xs:
                print(f"  {kind} {name:<52} {q(xs)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["study"]:
        study(sys.argv[2] if len(sys.argv) > 2 else "NIFTY")
        sys.exit()
    idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
    day = sys.argv[2] if len(sys.argv) > 2 else "2026-10-22"
    rows, ch, fm = run(idx, day)
    print(f"{idx} {day}: {len(rows)} joint extreme minutes")
    last = None
    print(" time  K  spot     fut     OI state    TAPE state   READ     fwd15 fwd30  why")
    for r in rows:
        f15, f30 = fwd(ch, r["m"], r["kind"], 15), fwd(ch, r["m"], r["kind"], 30)
        mark = "*" if (r["kind"], r["read"], r["oi"]["state"], r["flow"]["state"]) != last else " "
        last = (r["kind"], r["read"], r["oi"]["state"], r["flow"]["state"])
        print(f"{mark}{r['t']} {r['kind']} {r['spot']:8.1f} {r['fut'] or 0:8.1f}  {r['oi']['state']:<10}  {r['flow']['state']:<11}  {r['read']:<8} "
              f"{'' if f15 is None else round(f15):>5} {'' if f30 is None else round(f30):>5}  {r['why']}")
