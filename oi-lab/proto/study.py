"""study.py -- the population view across every recorded day (descriptive; NOT a win rate claim).

For each day: run the causal detector, collapse consecutive minutes with the same (kind, state) into one EPISODE
(read at its FIRST minute, which is when a live screen would first show it), and record what spot did 15 and 30
minutes later, signed so + means the extreme held. Then tabulate by state and by lean.

    python -X utf8 -I study.py NIFTY            # all days
    python -X utf8 -I study.py NIFTY 2026-10    # days starting with 2026-10
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from collections import defaultdict
from oilab import *
from detector import run_day, fwd, dte, dte_bucket


def episodes(ch, rows):
    eps = []
    cur = None
    for r in rows:
        key = (r["kind"], r["state"])
        if cur and cur["key"] == key and r["m"] - cur["last"] <= 2:
            cur["last"] = r["m"]
            cur["n"] += 1
            continue
        cur = {"key": key, "first": r["m"], "last": r["m"], "n": 1, "lean": r["lean"], "row": r,
               "f15": fwd(ch, r["m"], r["kind"], 15), "f30": fwd(ch, r["m"], r["kind"], 30)}
        eps.append(cur)
    return eps


def q(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-"
    n = len(xs)
    med = xs[n // 2]
    held = sum(1 for x in xs if x > 0)
    return f"n={n:3d} med {med:+6.0f} p25 {xs[n//4]:+6.0f} p75 {xs[3*n//4]:+6.0f} held>0 {held}/{n}"


if __name__ == "__main__":
    idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
    pref = sys.argv[2] if len(sys.argv) > 2 else ""
    by_state = defaultdict(lambda: {"f15": [], "f30": []})
    by_lean = defaultdict(lambda: {"f15": [], "f30": []})
    by_bucket = defaultdict(lambda: defaultdict(list))
    strong = defaultdict(list)          # x >= 3 and share >= 0.5 on the defining side
    persist = defaultdict(list)         # episode lasted >= 3 minutes (read at its first minute still)
    by_flow = defaultdict(list)         # futures leg alone
    by_parent = defaultdict(list)       # the original measurement: 15-min dOI at the two bracketing strikes INTO ex-post pivots
    cover = []
    for day in days(idx):
        if not day.startswith(pref):
            continue
        try:
            ch, fut, ux, prior, rows = run_day(idx, day)
        except Exception as e:                       # a broken day is reported, never silently skipped
            print(f"{day}: FAILED {type(e).__name__}: {e}")
            continue
        n_min = len(ch["minutes"])
        eps = episodes(ch, rows)
        cover.append((day, n_min, hhmm(ch["minutes"][0]), hhmm(ch["minutes"][-1]), dte(day, ch["expiry"]), len(eps)))
        for e in eps:
            k, st = e["key"]
            by_state[(k, st)]["f15"].append(e["f15"])
            by_state[(k, st)]["f30"].append(e["f30"])
            by_lean[(k, e["lean"])]["f30"].append(e["f30"])
            by_lean[(k, e["lean"])]["f15"].append(e["f15"])
            by_bucket[dte_bucket(dte(day, ch["expiry"]))][(k, st)].append(e["f30"])
            r = e["row"]
            side = r["ce"] if k == "H" else r["pe"]
            if side and side["x"] >= 3 and side["share"] >= 0.5 and st in ("DEFENDED", "RANGE"):
                strong[(k, "DEFENCE x>=3 share>=50%")].append(e["f30"])
            if side and side["x"] <= -2 and st in ("COVERING", "FRAGILE", "CAPITULATE", "PRESSING"):
                strong[(k, "UNWIND x<=-2")].append(e["f30"])
            if e["n"] >= 3:
                persist[(k, st)].append(e["f30"])
            fl = r["flow"]
            by_flow[(k, fl.get("quad"), fl.get("delta_word"))].append(e["f30"])
        # the original measurement replicated: 15-min dOI into each ex-post pivot, defending side, bracketing strikes
        from detector import leg_states, THR_PCT, doi_partial
        _, piv = leg_states(ch["spot"], THR_PCT * ch["spot"][ch["minutes"][0]])
        for pm, pp, pk, pc in piv:
            st_ = 50
            lo = int((pp // st_) * st_)
            side = "ce" if pk == "H" else "pe"
            d = 0
            ok = False
            for kk in (lo, lo + st_):
                x, cov = doi_partial(ch, kk, side, pm, 15)
                if x is not None and cov == 15:
                    d += x
                    ok = True
            if ok:
                base = rows and next((r["base"][side] for r in rows if r["m"] >= pm), None)
                xx = d / base if base else None
                f30 = fwd(ch, pm, pk, 30)
                if xx is not None:
                    by_parent[(pk, "fast >=3x" if xx >= 3 else "slow <1x" if xx < 1 else "mid")].append(f30)
    print("coverage: day, minutes recorded, first, last, DTE, episodes")
    for c in cover:
        flag = "  <-- partial" if c[1] < 340 else ""
        print("  ", *c, flag)
    print(f"\n{len(cover)} days, {sum(c[-1] for c in cover)} episodes\n")
    print("BY OI STATE (first minute of each episode; fwd signed + = extreme held)")
    for key in sorted(by_state):
        d = by_state[key]
        print(f"  {key[0]} {key[1]:<10} 15m: {q(d['f15'])}")
        print(f"  {'':12}        30m: {q(d['f30'])}")
    print("\nBY LEAN")
    for key in sorted(by_lean):
        d = by_lean[key]
        print(f"  {key[0]} {key[1]:<11} 30m: {q(d['f30'])}")
    print("\nSTRONG READINGS ONLY (30m)")
    for key in sorted(strong):
        print(f"  {key[0]} {key[1]:<26} {q(strong[key])}")
    print("\nEPISODES THAT PERSISTED >= 3 MIN (30m, read at first minute)")
    for key in sorted(persist):
        print(f"  {key[0]} {key[1]:<10} {q(persist[key])}")
    print("\nFUTURES LEG ALONE (quadrant, delta word; 30m; n>=15)")
    for key in sorted(by_flow, key=str):
        if len(by_flow[key]) >= 15:
            print(f"  {key[0]} {str(key[1]):<20} {str(key[2]):<16} {q(by_flow[key])}")
    print("\nTHE ORIGINAL MEASUREMENT REPLICATED: 15-min dOI into ex-post zigzag pivots, defending side, bracketing pair (30m)")
    for key in sorted(by_parent):
        print(f"  {key[0]} {key[1]:<12} {q(by_parent[key])}")
    print("\nBY DTE BUCKET (30m)")
    for b in sorted(by_bucket):
        print(f" DTE {b}")
        for key in sorted(by_bucket[b]):
            print(f"  {key[0]} {key[1]:<10} {q(by_bucket[b][key])}")
