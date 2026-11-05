"""prove_5nov.py -- the proofs for the 5 Nov build (review ALGO-REVIEW-2026-11-05.md, "Built 5 Nov evening").

1. FROZEN: with the fixes off (replay.P fallback_steps 0; replay2.V fallback_steps 0, lots_max None) every line reproduces
   its recorded rows field for field: the research files (out/trades_q_*, quant/out/v2_core_trades.jsonl) and the forward
   ledger (shadow/ledger.jsonl, 2-5 Nov, scored by the 16:10 task with the old code).
2. FIXES ON: which rows change (the strike fallback; v2's 2-5 lots and the day stop in R).
3. v3 on 22 Sep - 5 Nov, IN-SAMPLE (the split was chosen after looking); the 0-DTE-B-buy switch decided on the 28 days
   before today only. Writes quant/out/v3_insample_trades.jsonl (the chosen v3) for the Algo tab's research block.
4. The table: Rs/lot and counts per line by day type (hindsight label, a description, never a rule).
Reads only algo-lab/cache, quant/cache and the record files. One process, ~100 MB. Writes review/out/prove_5nov.txt.

    python review/prove_5nov.py
"""
import json
import os
import sys
from collections import defaultdict

AL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, AL)
sys.path.insert(0, os.path.join(AL, "quant"))
import replay as D      # noqa: E402
import replay2 as R2    # noqa: E402
import shadow           # noqa: E402

AFTER = "2026-10-30"
FWD = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05"]
TODAY = "2026-11-05"
LOT = {"NIFTY": 65, "SENSEX": 20}
OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


def jl(*paths):
    return [json.loads(x) for p in paths for x in open(os.path.join(AL, p), encoding="utf-8")]


LEDGER = [json.loads(x) for x in open(os.path.join(AL, "shadow", "ledger.jsonl"), encoding="utf-8")]
DAYS = D.IN_DAYS + D.HOLD_DAYS + FWD


def recorded_rows(line):
    research = jl(*shadow.RESEARCH[line])
    return research + [r for e in LEDGER for r in e["lines"].get(line, [])]


DEMO_KEY = ("day", "idx", "setup", "strike", "entry_t", "exit_t", "prem_pts", "R", "lots", "exit_why")
V2_KEY = ("day", "idx", "setup", "structure", "entry_t", "exit_t", "prem_pts", "R", "lots", "rs_per_lot", "exit_why")


def keyset(rows, key):
    return sorted(tuple(r.get(k) for k in key) for r in rows)


def demo_rows(expr, steps):
    P = dict(D.P, filters="none", expr=expr, fallback_steps=steps)
    out = []
    for day in DAYS:
        for idx in shadow.IDXS:
            o = D.load(idx, day)
            if o:
                out += D.run_day(o, P, "prove")[0]
    return out


def v2_rows(steps, lots_max):
    R2.V.update(fallback_steps=steps, lots_max=lots_max)
    return shadow.v2(FWD, TODAY, AFTER)


def v3_rows(zero_dte_buy):
    R2.V.update(fallback_steps=2, lots_max=5, v3_0dte_buy=zero_dte_buy)
    return shadow.v3(DAYS)


def rs_lot(r):
    return r["rs_per_lot"] if "rs_per_lot" in r else r["prem_pts"] * LOT[r["idx"]]


def compare(name, got, want, key):
    a, b = keyset(got, key), keyset(want, key)
    extra = [x for x in a if x not in b]
    miss = [x for x in b if x not in a]
    say(f"{name}: rows {len(a)} vs recorded {len(b)} · Rs/lot {sum(rs_lot(r) for r in got):+,.0f} vs "
        f"{sum(rs_lot(r) for r in want):+,.0f} · only-new {len(extra)} · only-recorded {len(miss)}")
    for x in extra:
        say("   new      ", x)
    for x in miss:
        say("   recorded ", x)
    return not extra and not miss


def label(day):
    o = D.load("NIFTY", day)
    per = [x for x in (o or {}).get("per", []) if x.get("fc") is not None and x["t"] <= "15:00"]
    if len(per) < 200:
        return "PARTIAL"
    op, cl = per[0]["fc"], per[-1]["fc"]
    hi = max(x["fh"] or x["fc"] for x in per)
    lo = min(x["fl"] or x["fc"] for x in per)
    em = o.get("em")
    em = em.get("em") if isinstance(em, dict) else em
    if abs(cl - op) >= 0.5 * (hi - lo):
        return "TREND"
    return "RANGE" if em and hi - lo < em else "ROTATION"


def main():
    say("# prove_5nov.py — the 5 Nov build, measured [M]")
    say("\n## 1. Fixes OFF = the frozen lines, field for field")
    ok = compare("demo_sell frozen", demo_rows("sell_itm", 0), recorded_rows("demo_sell"), DEMO_KEY)
    ok &= compare("demo_buy  frozen", demo_rows("buy", 0), recorded_rows("demo_buy"), DEMO_KEY)
    v2f = v2_rows(0, None)
    ok &= compare("v2        frozen", v2f, recorded_rows("v2"), V2_KEY)
    say(f"FROZEN REPRODUCES: {'YES' if ok else 'NO'}")

    say("\n## 2. Fixes ON (the lines as they run from 6 Nov)")
    built = {"demo_sell": demo_rows("sell_itm", 2), "demo_buy": demo_rows("buy", 2)}
    compare("demo_sell fallback", built["demo_sell"], recorded_rows("demo_sell"), DEMO_KEY)
    compare("demo_buy  fallback", built["demo_buy"], recorded_rows("demo_buy"), DEMO_KEY)
    built["v2"] = v2_rows(2, 5)
    compare("v2 fallback + 2-5 lots", built["v2"], recorded_rows("v2"), V2_KEY)
    lots = sorted({r["lots"] for r in built["v2"]})
    say(f"v2 lots now: {lots} (frozen: {min(r['lots'] for r in v2f)}–{max(r['lots'] for r in v2f)})")
    v2k = ("day", "idx", "setup", "structure", "entry_t", "exit_t", "prem_pts", "exit_why")
    compare("v2 Rs/lot rows (lots ignored)", built["v2"], recorded_rows("v2"), v2k)
    for ln in ("demo_sell", "demo_buy", "v2"):
        for r in built[ln]:
            if r.get("fallback"):
                say(f"   {ln} fallback row: {r['day']} {r['idx']} {r['setup']} {r['fallback']} {r['entry_t']}→{r['exit_t']} "
                    f"{r['prem_pts']:+.1f} pts = {rs_lot(r):+,.0f} Rs/lot · {r['exit_why']}")

    say("\n## 3. v3 (IN-SAMPLE; forward from 6 Nov)")
    default = R2.V["v3_0dte_buy"]
    pick = {}
    for z in (False, True):
        rows = v3_rows(z)
        pre = [r for r in rows if r["day"] < TODAY]
        b0 = [r for r in pre if r["setup"] == "B" and r["dte"] == 0]
        td = [r for r in rows if r["day"] == TODAY]
        say(f"v3 0dte_buy={z}: 28 days n {len(pre)} Rs/lot {sum(rs_lot(r) for r in pre):+,.0f} · B on 0 DTE n {len(b0)} "
            f"{sum(rs_lot(r) for r in b0):+,.0f} · today n {len(td)} {sum(rs_lot(r) for r in td):+,.0f}")
        pick[z] = (sum(rs_lot(r) for r in pre), rows)
    z = pick[True][0] > pick[False][0]
    say(f"chosen on the 28 days only: v3_0dte_buy = {z}" + ("" if z == default else "  <-- differs from replay2.V: edit it"))
    R2.V["v3_0dte_buy"] = default
    for abl in (("DEDUP",), ("CAP",), ("DEDUP", "CAP")):          # where v3's Rs/lot goes (counted diagnostics)
        rows = []
        for d in [d for d in DAYS if d < TODAY]:
            objs = {i: o for i in shadow.IDXS for o in [D.load(i, d)] if o}
            rows += R2.run_pair(d, objs, {}, abl=frozenset(abl), line="v3")[0]
        say(f"v3 without {'+'.join(abl)}: 28 days n {len(rows)} Rs/lot {sum(rs_lot(r) for r in rows):+,.0f}")
    built["v3"] = pick[z][1]
    with open(os.path.join(AL, "quant", "out", "v3_insample_trades.jsonl"), "w", encoding="utf-8") as f:
        for r in built["v3"]:
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n")
    for r in built["v3"]:
        if r["day"] == TODAY or r.get("fallback"):
            say(f"   v3 {r['day']} {r['idx']} {r['setup']} {r['structure']} {shadow.legs(r)} × {r['lots']} {r['entry_t']}→{r['exit_t']} "
                f"{r['prem_pts']:+.1f} pts = {rs_lot(r):+,.0f} Rs/lot · {r['exit_why']}" + (f" · fallback {r['fallback']}" if r.get("fallback") else ""))

    say("\n## 4. The table: 28 days (22 Sep – 4 Nov) + today, Rs/lot (n), fixes ON; v3 IN-SAMPLE")
    lab = {d: label(d) for d in DAYS}
    say("day types (hindsight): " + ", ".join(f"{k} {sum(v == k for v in lab.values())}" for k in ("TREND", "ROTATION", "RANGE", "PARTIAL"))
        + f" · today {lab[TODAY]}")
    say("| line | 28 days | TREND | ROTATION | RANGE | PARTIAL | today 5 Nov | frozen 28 days |")
    say("|---|---|---|---|---|---|---|---|")
    frozen = {"demo_sell": recorded_rows("demo_sell"), "demo_buy": recorded_rows("demo_buy"), "v2": recorded_rows("v2")}
    for ln in ("demo_sell", "demo_buy", "v2", "v3"):
        rows = built[ln]
        c = defaultdict(lambda: [0, 0.0])
        for r in rows:
            k = "today" if r["day"] == TODAY else lab[r["day"]]
            c[k][0] += 1
            c[k][1] += rs_lot(r)
            if r["day"] != TODAY:
                c["all"][0] += 1
                c["all"][1] += rs_lot(r)
        f = [r for r in frozen.get(ln, []) if r["day"] != TODAY]
        cell = lambda k: f"{c[k][1]:+,.0f} ({c[k][0]})"
        say(f"| {ln}{' (IN-SAMPLE)' if ln == 'v3' else ''} | {cell('all')} | {cell('TREND')} | {cell('ROTATION')} | {cell('RANGE')} | "
            f"{cell('PARTIAL')} | {cell('today')} | " + (f"{sum(rs_lot(r) for r in f):+,.0f} ({len(f)})" if f else "—") + " |")
    os.makedirs(os.path.join(AL, "review", "out"), exist_ok=True)
    with open(os.path.join(AL, "review", "out", "prove_5nov.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
