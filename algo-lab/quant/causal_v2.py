"""causal_v2.py -- v2's own layer, checked the demo's way: the day cut at CUT (minutes, chain snapshots and per-minute reads
after CUT removed) must make the SAME entry decisions and refusals before CUT as the full day. Prints identity only."""
import copy
import json

import replay2 as Q

CASES = ["2026-09-24", "2026-10-08", "2026-10-21", "2026-10-22", "2026-10-27", "2026-10-29"]
CUTS = ["10:15", "11:40", "13:30"]


def cut_obj(o, cut):
    c = copy.copy(o)
    k = sum(1 for m in o["mins"] if m < cut)
    c["mins"], c["per"] = o["mins"][:k], o["per"][:k]
    c["q_first"] = {m: v for m, v in o["q_first"].items() if m < cut}
    c["pushes"] = [p for p in o["pushes"] if p["t"] < cut]
    c["N"] = o["N"]                                  # the day-length flag is a calendar fact, not an outcome
    return c


def key_rows(rows, skipped, cut):
    lim = Q.hm2m(cut) - 2                            # an entry decided at m fills at m+1: both inside the cut
    ent = [(r["idx"], r["setup"], r["entry_t"], r["structure"], [(l["k"], l["cp"], l["qty"], l["entry"]) for l in r["legs"]],
            r["lots"], round(r["risk_pts"], 2), json.dumps(r["expr"], sort_keys=True)) for r in rows if Q.hm2m(r["entry_t"]) <= lim]
    ref = [(s["idx"], s["setup"], s["t"], s["why"]) for s in skipped if Q.hm2m(s["t"]) <= lim]
    return ent, ref


Q.rv_tables()
bad = 0
for day in CASES:
    full = {i: Q.D.load(i, day) for i in ("NIFTY", "SENSEX")}
    rho = {"A": 1.3, "A_n": 5, "B": 0.8, "B_n": 4}   # a fixed rho so only the day's own data can differ
    rf, sf = Q.run_pair(day, full, rho)
    for cut in CUTS:
        rc, sc = Q.run_pair(day, {i: cut_obj(o, cut) for i, o in full.items()}, rho)
        a, b = key_rows(rf, sf, cut), key_rows(rc, sc, cut)
        ok = a == b
        bad += not ok
        print(f"{day} cut {cut}: entries {len(a[0])} refusals {len(a[1])} · {'IDENTICAL' if ok else 'DIFFERENT'}")
        if not ok:
            print("   full:", a, "\n   cut :", b)
print("LEAKS:", bad)
