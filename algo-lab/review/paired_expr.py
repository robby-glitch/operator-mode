"""paired_expr.py -- the demo's SELL (1-step ITM) vs BUY (same-side ATM) on the same 40 triggers, in rupees per lot.
Reads out/trades_q_{sell_itm,buy}_{in_in,hold_hold}.jsonl (the frozen research rows); writes review/out/paired_rows.json.
Every cell under 15 is INCONCLUSIVE. Per-day t is on rupees per lot summed by day (days without a trade count 0).

    python review/paired_expr.py
"""
import collections
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
sys.path.insert(0, LAB)
import replay as D  # noqa: E402  IN_DAYS / HOLD_DAYS

LOT = {"NIFTY": 65, "SENSEX": 20}


def rd(p):
    with open(os.path.join(LAB, p), encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def main():
    S = rd("out/trades_q_sell_itm_in_in.jsonl") + rd("out/trades_q_sell_itm_hold_hold.jsonl")
    B = rd("out/trades_q_buy_in_in.jsonl") + rd("out/trades_q_buy_hold_hold.jsonl")
    key = lambda r: (r["idx"], r["day"], r["setup"], r["entry_t"])
    bs = {key(r): r for r in B}
    rows = []
    for s in S:
        b = bs[key(s)]
        rows.append(dict(idx=s["idx"], day=s["day"], set=s["set"], setup=s["setup"], dte=s["dte"], dir=s["dir"], entry=s["entry_t"],
                         exit_why=s["exit_why"], s_lot=s["prem_pts"] * LOT[s["idx"]], b_lot=b["prem_pts"] * LOT[s["idx"]],
                         mix_lot=(b if s["setup"] == "A" else s)["prem_pts"] * LOT[s["idx"]],
                         s_R=s["R"], b_R=b["R"], s_rprem=s["r_prem"], b_rprem=b["r_prem"], fut=s["fut_pts"], mfe=s["mfe_fut"]))
    json.dump(rows, open(os.path.join(HERE, "out", "paired_rows.json"), "w"), indent=0)

    def agg(name, f):
        g = collections.defaultdict(list)
        for r in rows:
            g[f(r)].append(r)
        print(f"\n-- {name}")
        for k in sorted(g, key=str):
            rs = g[k]
            sl, bl, ml = (sum(r[x] for r in rs) for x in ("s_lot", "b_lot", "mix_lot"))
            print(f"  {str(k):22s} n {len(rs):2d} | sell {sl:+9,.0f} (W {sum(r['s_lot'] > 0 for r in rs):2d}, wo best {sl - max(r['s_lot'] for r in rs):+9,.0f}) R {sum(r['s_R'] for r in rs):+6.1f}"
                  f" | buy {bl:+9,.0f} (W {sum(r['b_lot'] > 0 for r in rs):2d}, wo best {bl - max(r['b_lot'] for r in rs):+9,.0f}) R {sum(r['b_R'] for r in rs):+6.1f}"
                  f" | buy>sell {sum(r['b_lot'] > r['s_lot'] for r in rs):2d} | mix {ml:+9,.0f}" + ("" if len(rs) >= 15 else " | INCONCLUSIVE"))

    agg("all", lambda r: "all")
    agg("set", lambda r: r["set"])
    agg("setup", lambda r: r["setup"])
    agg("set·setup", lambda r: (r["set"], r["setup"]))
    agg("idx·setup", lambda r: (r["idx"], r["setup"]))
    agg("setup·dte0", lambda r: (r["setup"], "DTE0" if r["dte"] == 0 else "DTE>0"))
    agg("setup·dir", lambda r: (r["setup"], r["dir"]))
    agg("setup·exit", lambda r: (r["setup"], r["exit_why"].split(" ")[0] + ("(opp)" if "opposite" in r["exit_why"] else "")))
    ratios = [r["s_rprem"] / r["b_rprem"] for r in rows if r["setup"] in "AB"]
    print(f"\nsell R_prem ÷ buy R_prem on the same A/B trade: median {statistics.median(ratios):.2f}, min {min(ratios):.2f}, max {max(ratios):.2f} (n {len(ratios)})")
    days = D.IN_DAYS + D.HOLD_DAYS
    for name, k in (("demo_sell", "s_lot"), ("demo_buy", "b_lot"), ("demo_mix", "mix_lot")):
        by = collections.defaultdict(float)
        for r in rows:
            by[r["day"]] += r[k]
        v = [by.get(d, 0.0) for d in days]
        t = statistics.mean(v) / (statistics.stdev(v) / math.sqrt(len(v)))
        print(f"per-day t, ₹/lot, {name:9s}: {t:.2f} over {len(v)} days (bar at 89 variants: {math.sqrt(2 * math.log(89)):.2f})")


if __name__ == "__main__":
    main()
