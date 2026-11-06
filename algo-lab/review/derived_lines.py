"""derived_lines.py -- the review's evening report, computed FROM the frozen record, never by editing it.

Reads shadow/ledger.jsonl, shadow/live.json, the research rows and the feature cache (all read-only); writes only
review/out/derived_<day>.md. Nothing here touches shadow/, cache/, replay.py or the scheduled tasks.

What it adds to the frozen SCOREBOARD:
  1. rupees per lot and MARKET MOMENTS (day + setup + direction, both indices = one moment) as the headline, R second;
  2. demo_mix  = buy A / sell B / sell C, derived row-by-row from the two frozen demo lines (no new replay);
  3. K8        = the live loop's final rows vs the evening replay, per line (identical / DIFFER);
  4. C3 / C3T  = the C fade with (a) the §1d gate read over 3 minutes (BUILDING in >= 2 of t-2..t) and (b) also the
                 TREND-into-band guard as ALGO.md §3.3 wrote it (every TREND leg into the band refused, not only flips == 0).
                 Both run replay.run_day on an in-memory copy of the cache with the states rewritten -- run_day is untouched.
  5. straddle  = the 10:00 ATM straddle null for the day (review/straddle_oos.py's rule) as a benchmark, never a trade line.

    python review/derived_lines.py                 every scored forward day + the research record
    python review/derived_lines.py --day 2026-11-02
"""
import argparse
import copy
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
sys.path.insert(0, LAB)
import replay as D          # noqa: E402  read-only: run_day, P, load, IN_DAYS, HOLD_DAYS
import shadow               # noqa: E402  read-only: LINES, legs()

LOT = {"NIFTY": 65, "SENSEX": 20}


def rd(p):
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def per_lot(r):
    return r["rs_per_lot"] if "rs_per_lot" in r else r["prem_pts"] * LOT[r["idx"]]


def moment(r):
    return (r["day"], r["setup"], r["dir"])


def cell(rs):
    v = [per_lot(r) for r in rs]
    R = [r["R"] for r in rs]
    mom = len({moment(r) for r in rs})
    return (f"trades {len(v):2d} · moments {mom:2d} · W {sum(x > 0 for x in v):2d} L {sum(x <= 0 for x in v):2d} · ₹/lot {sum(v):+9,.0f}"
            f" · wo best {sum(v) - max(v, default=0):+9,.0f} · R {sum(R):+6.2f}" + ("" if len(v) >= 15 else " · INCONCLUSIVE"))


def demo_mix(sell_rows, buy_rows):
    """buy A, sell B, sell C: pick the row from the frozen line that carries that expression. Same triggers by construction."""
    key = lambda r: (r["idx"], r["day"], r["setup"], r["entry_t"])
    b = {key(r): r for r in buy_rows}
    out = []
    for s in sell_rows:
        r = b.get(key(s)) if s["setup"] == "A" else s
        if r is None:
            r = dict(s, flags=s.get("flags", []) + ["demo_mix: no buy row for this A"])
        out.append(dict(r, variant="demo_mix"))
    return out


def rewrite_fronts(o, three_min=True, guard_all_trend=False):
    """A deep copy of the cache with each minute's front states replaced by the 2-of-3 consensus over t-2..t, and (optionally)
    flips forced to 0 so replay.run_day's C guard refuses EVERY TREND leg running into the band."""
    o2 = copy.deepcopy(o)
    per, orig = o2["per"], o["per"]          # consensus is read from the ORIGINAL minutes, never from rewritten ones
    if three_min:
        for i, p in enumerate(per):
            for f in p.get("fronts") or ():
                k, side = f[0], f[1]
                states = []
                for j in range(max(0, i - 2), i + 1):
                    m = [g for g in (orig[j].get("fronts") or ()) if g[0] == k and g[1] == side]
                    states.append(m[0][2] if m else None)
                if states.count("BUILDING") >= 2:
                    f[2] = "BUILDING"
                elif f[2] == "BUILDING":
                    f[2] = "STALLED"      # a one-minute BUILDING island reads as not yet building
    if guard_all_trend:
        for p in per:
            p["flips"] = 0
    return o2


def c_variants(days):
    out = {"C3": [], "C3T": []}
    for idx in shadow.IDXS:
        for day in days:
            o = D.load(idx, day)
            if o is None:
                continue
            P = dict(D.P, filters="none")
            rows, _ = D.run_day(rewrite_fronts(o, True, False), P, "C3")
            out["C3"] += [r for r in rows if r["setup"] == "C"]
            rows, _ = D.run_day(rewrite_fronts(o, True, True), P, "C3T")
            out["C3T"] += [r for r in rows if r["setup"] == "C"]
    return out


def k8(day, ledger_day):
    p = os.path.join(LAB, "shadow", "live.json")
    if not os.path.exists(p):
        return ["K8: could not check — shadow/live.json missing"]
    live = json.load(open(p, encoding="utf-8"))
    if live.get("day") != day:
        return [f"K8: could not check — live.json is for {live.get('day')}, not {day}"]
    out = []
    for ln in shadow.LINES:
        L = sorted((r["idx"], r["legs"], r["entry_t"], r["exit_t"], round(r["prem_pts"], 1)) for r in live["lines"][ln]["closed"] + live["lines"][ln]["open"])
        E = sorted((r["idx"], shadow.legs(r), r["entry_t"], r["exit_t"], round(r["prem_pts"], 1)) for r in ledger_day["lines"][ln])
        out.append(f"K8 {ln}: live {len(L)} rows, evening {len(E)} rows — " + ("identical" if L == E else f"DIFFER\n   live    {L}\n   evening {E}"))
    return out


def straddle(day):
    p = os.path.join(HERE, "out", "straddle_oos.jsonl")
    if not os.path.exists(p):
        return ["straddle null: could not check — run review/straddle_oos.py"]
    rows = [r for r in rd(p) if r["day"] == day]
    return [f"straddle null {r['idx']}: " + (r["why"] if "why" in r else f"ATM {r['atm']} {r['entry_ts']}→{r['exit_ts']} ₹/lot {r['rs_lot']:+,} (dte {r['dte']}, gear-proxy {r['gear_proxy']})") for r in rows] or [f"straddle null: no row for {day}"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day")
    a = ap.parse_args()
    led_p = os.path.join(LAB, "shadow", "ledger.jsonl")
    ledger = {e["day"]: e for e in rd(led_p)} if os.path.exists(led_p) else {}
    days = [a.day] if a.day else sorted(ledger)
    research = {"demo_sell": rd(os.path.join(LAB, "out", "trades_q_sell_itm_in_in.jsonl")) + rd(os.path.join(LAB, "out", "trades_q_sell_itm_hold_hold.jsonl")),
                "demo_buy": rd(os.path.join(LAB, "out", "trades_q_buy_in_in.jsonl")) + rd(os.path.join(LAB, "out", "trades_q_buy_hold_hold.jsonl")),
                "v2": rd(os.path.join(LAB, "quant", "out", "v2_core_trades.jsonl"))}
    research["demo_mix"] = demo_mix(research["demo_sell"], research["demo_buy"])
    fwd = {ln: [r for d in days if d in ledger for r in ledger[d]["lines"][ln]] for ln in shadow.LINES}
    fwd["demo_mix"] = demo_mix(fwd["demo_sell"], fwd["demo_buy"])
    lines = [f"# Derived lines — {', '.join(days) or 'no forward day'} (review/derived_lines.py; the frozen record is untouched)", ""]
    for title, rows in (("Forward (scored days)", fwd), ("Research 22 Sep – 30 Oct (all seen; context, never proof)", research)):
        lines += [f"## {title}", "", "| line | cell | numbers |", "|---|---|---|"]
        for ln, rs in rows.items():
            by = defaultdict(list)
            for r in rs:
                by[(r["idx"], r["setup"])].append(r)
            for (idx, setup), g in sorted(by.items()):
                lines.append(f"| {ln} | {idx} {setup} | {cell(g)} |")
            lines.append(f"| {ln} | **all** | {cell(rs)} |")
        lines.append("")
    cv_days = [d for d in days if d in ledger]
    if cv_days:
        cv = c_variants(cv_days)
        base = [r for r in fwd["demo_sell"] if r["setup"] == "C"]
        lines += ["## C fade variants on the scored days (comparison lines, computed here)", "",
                  f"- frozen C (demo_sell): {cell(base)}",
                  f"- C3  (§1d BUILDING in ≥ 2 of the last 3 min): {cell(cv['C3'])}",
                  f"- C3T (C3 + every TREND-into-band touch refused): {cell(cv['C3T'])}", ""]
    for d in cv_days:
        lines += [f"## {d}", ""] + [f"- {x}" for x in k8(d, ledger[d])] + [f"- {x}" for x in straddle(d)] + [""]
    out = os.path.join(HERE, "out", f"derived_{days[-1] if days else 'none'}.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"-> {out}")


if __name__ == "__main__":
    main()
