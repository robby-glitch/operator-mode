"""straddle_oos.py -- the 10:00 ATM straddle sale, every recorded chain day, as a NULL (no signal, no gear engine).

Declared before the first run (3 Nov 2026, 04:40 IST):
  entry  first chain snapshot at/after 10:00: sell ATM CE + PE at BID (ATM = spot rounded to the step)
  exit   first snapshot at/after 15:00 (0 DTE: 14:30, the demo's unwind clock): buy both at ASK
  gear proxy (ONE free choice, legs.OPEN_PTS scaled): |spot 10:00 - spot 09:20| >= 100 NIFTY / 320 SENSEX -> TREND-proxy
  expiry  the chain's `expiry` when carried, else the calendar rule (NIFTY Tue, SENSEX Thu) as features.py does
  units   rupees per lot (NIFTY 65, SENSEX 20); counts, sums, sum without the best; a cell under 15 = INCONCLUSIVE
Reads tapemap/data/chain read-only; writes review/out/straddle_oos.jsonl only. Days before 22 Sep are OUT-OF-SAMPLE for the
quant's +19,762/lot finding (REVIEW §10); 22 Sep -> 2 Nov are the days that finding was read on (shown apart, never pooled).

    python review/straddle_oos.py
"""
import datetime as dt
import glob
import gzip
import json
import os
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CHAIN = os.path.join(os.path.dirname(os.path.dirname(HERE)), "tapemap", "data", "chain")
OUT = os.path.join(HERE, "out", "straddle_oos.jsonl")
LOT = {"NIFTY": 65, "SENSEX": 20}
STEP = {"NIFTY": 50, "SENSEX": 100}
TREND_PTS = {"NIFTY": 100, "SENSEX": 320}
WEEKDAY_EXPIRY = {"NIFTY": 1, "SENSEX": 3}
FIRST_RESEARCH_DAY = "2026-09-22"


def rows_of(path):
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("ts") and r.get("spot") and r.get("strikes"):
                yield r


def quotes(r):
    return {int(s["k"]): s for s in r["strikes"]}


def one_day(idx, day, path):
    at = {}
    expiry = None
    n = 0
    for r in rows_of(path):
        n += 1
        ts = r["ts"]
        expiry = expiry or r.get("expiry")
        for key, t in (("0920", "09:20:00"), ("1000", "10:00:00"), ("1430", "14:30:00"), ("1500", "15:00:00")):
            if key not in at and ts >= t:
                at[key] = r
    if not expiry:
        d = dt.date.fromisoformat(day)
        expiry = (d + dt.timedelta(days=(WEEKDAY_EXPIRY[idx] - d.weekday()) % 7)).isoformat()
    dte = (dt.date.fromisoformat(expiry) - dt.date.fromisoformat(day)).days
    e, x = at.get("1000"), at.get("1430" if dte == 0 else "1500")
    if not e or not x or "0920" not in at:
        return {"idx": idx, "day": day, "why": f"could not check — snapshots missing (rows {n}, have {sorted(at)})"}
    step = STEP[idx]
    atm = int(round(e["spot"] / step) * step)
    qe, qx = quotes(e), quotes(x)
    if atm not in qe or atm not in qx:
        return {"idx": idx, "day": day, "why": f"could not check — ATM {atm} not in the recorded window"}
    legs = []
    for cp in ("ce", "pe"):
        b, a = (qe[atm].get(cp) or {}).get("bid"), (qx[atm].get(cp) or {}).get("ask")
        if not b or not a:
            return {"idx": idx, "day": day, "why": f"could not check — no {cp} bid/ask at {atm}"}
        legs.append({"cp": cp.upper(), "k": atm, "sold": b, "bought": a})
    pts = sum(l["sold"] - l["bought"] for l in legs)
    move = e["spot"] - at["0920"]["spot"]
    return {"idx": idx, "day": day, "dte": dte, "expiry": expiry, "atm": atm, "spot_0920": at["0920"]["spot"], "spot_1000": e["spot"],
            "spot_exit": x["spot"], "entry_ts": e["ts"], "exit_ts": x["ts"], "legs": legs, "pts": round(pts, 2),
            "rs_lot": round(pts * LOT[idx]), "gear_proxy": "TREND" if abs(move) >= TREND_PTS[idx] else "ROTATION",
            "move_0920_1000": round(move, 1), "rows": n, "partial": n < 1500,
            "set": "OOS (before 22 Sep)" if day < FIRST_RESEARCH_DAY else "seen (22 Sep on)"}


def cell(rs):
    v = [r["rs_lot"] for r in rs]
    return (f"n {len(v):2d} W {sum(x > 0 for x in v):2d} L {sum(x <= 0 for x in v):2d} ₹/lot {sum(v):+9,} wo best {sum(v) - max(v, default=0):+9,}"
            f"  {'INCONCLUSIVE' if len(v) < 15 else 'n >= 15'}")


def main():
    out = []
    for idx in ("NIFTY", "SENSEX"):
        for p in sorted(glob.glob(os.path.join(CHAIN, f"chain_{idx}_*.jsonl*"))):
            day = os.path.basename(p).split("_")[2][:10]
            out.append(one_day(idx, day, p))
            print(f"{idx} {day}: " + (out[-1]["why"] if "why" in out[-1] else
                  f"{out[-1]['gear_proxy']:8s} dte {out[-1]['dte']} atm {out[-1]['atm']} ₹/lot {out[-1]['rs_lot']:+7,} {'partial' if out[-1]['partial'] else ''}"), flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in out)
    ok = [r for r in out if "why" not in r]
    print(f"\n{len(out)} index-days, {len(ok)} scored, {len(out) - len(ok)} could not check")
    for title, key in (("set", lambda r: r["set"]), ("set · idx", lambda r: (r["set"], r["idx"])),
                       ("set · gear proxy", lambda r: (r["set"], r["gear_proxy"])),
                       ("set · idx · gear proxy", lambda r: (r["set"], r["idx"], r["gear_proxy"])),
                       ("set · 0DTE", lambda r: (r["set"], "0DTE" if r["dte"] == 0 else "DTE>0")),
                       ("set · partial", lambda r: (r["set"], "partial" if r["partial"] else "full"))):
        g = defaultdict(list)
        for r in ok:
            g[key(r)].append(r)
        print(f"\n-- {title}")
        for k in sorted(g, key=str):
            print(f"  {str(k):44s} {cell(g[k])}")
    print(f"\nrows -> {OUT}")


if __name__ == "__main__":
    main()
