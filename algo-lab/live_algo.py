"""live_algo.py -- the Algo tab's LIVE half (her "Yes, add live", 1 Nov). Every minute in market hours, today's session
so far goes through the same lines as the evening shadow (demo_sell, demo_buy, v2, v3, v4 from v4.V4_FROM), in memory, and lands in
shadow/live.json for GET /api/algo. Each line also carries `events` (5 Nov, her "make sure things get hightlighted when
something big happens"): ENTRY / EXIT / BADA (open >= 2R or >= Rs 5,000 a lot) / REFUSED (a refused leg still running
past the day's EM) / FAILED (a decided trade the chain could not fill), each stamped with the minute it happened. A position still open at the last recorded minute is OPEN, marked at its last quote.

Its own process, never the server's: reads tapemap/data, writes ONLY algo-lab/shadow/live.json (+ live.log under
pythonw). It never writes a cache: a partial day must not become the file the evening run skips to (features.py and
chainx.py skip cached days). NO ORDER PATH. Its one network call: algo_tg's Telegram line to her own chat (5 Nov, A254).
Causal by construction: the record holds only what is known.
Live frames are fill=False (what live Jarvis sees); the evening replay is fill=True, so a small live-vs-evening
difference is the K8 check, not a bug.

    pythonw live_algo.py                                  the scheduled run: weekdays 09:14 -> 15:45, a snapshot a minute
    python live_algo.py --day 2026-10-29 --upto 11:00 --out x.json    a past day as known at 11:00 (the test)
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "quant"))
import shadow          # noqa: E402  recorded(), complete_days(), legs(), v2() -- imported before features moves the cwd
import replay as D     # noqa: E402
import replay2 as R2   # noqa: E402
import chainx          # noqa: E402
import features        # noqa: E402  chdir to tapemap: jarvis reads data/ by relative path
import algo_tg         # noqa: E402  her Telegram: each event once, with the reason (A254)
import v4              # noqa: E402  the market-state line (6 Nov), from v4.V4_FROM
import v5              # noqa: E402  the anchored-VWAP line (7 Nov), from v5.V5_FROM
import v6              # noqa: E402  SIGMA (7 Nov), from v6.V6_FROM
import v7              # noqa: E402  ONE (17 Nov), from v7.V7_FROM

OPEN_AT, CLOSE_AT = "09:16", "15:45"   # 09:15's minute is readable at 09:16; F&O trades to 15:40
LAG_S = 25                             # seconds past the minute: the frame's 20 s grace, then the chain's last snapshot
AFTER = "2026-10-30"                   # = shadow.py's --after default: the last research day
OUT = os.path.join(HERE, "shadow", "live.json")


def rho_for(day):
    """v2's walk-forward rho for `day`: learned from every earlier day (the 25 research days + scored forward days)."""
    fwd = [d for d in shadow.complete_days(AFTER) if d < day]
    rows = shadow.v2(fwd, fwd[-1] if fwd else R2.DAYS[-1], AFTER)
    if not any(day in f for f in R2.FOLDS):
        R2.FOLDS.append([day])          # run_pair names the fold of every row
    return R2.learn_rho(rows)


BADA_RS = 5000            # [I] review 5 Nov: an open trade at >= Rs 5,000 a lot, or >= 2R on its own risk, is a BADA MOVE


def legs_of(r):
    """[(strike, CE/PE, +1 long / -1 short, entry px)] for a demo row (one leg) or a v2 / v3 row (legs)."""
    if r.get("legs"):
        return [(x["k"], x["cp"], x["qty"], x["entry"]) for x in r["legs"]]
    return [(r["strike"], r["opt"], -1 if r["side"] == "SELL" else 1, r["entry_px"])]


def mark_pts(q, lg):
    """Liquidation value minus entry, points per lot, from one snapshot (sell longs at bid, buy back shorts at ask)."""
    tot = 0.0
    for k, cp, qty, e in lg:
        row = q["q"].get(str(k)) if q else None
        if not row:
            return None
        b, a = (row[0], row[1]) if cp == "CE" else (row[3], row[4])
        if not b or not a:
            return None
        tot += qty * ((b if qty > 0 else a) - e)
    return tot


def em_of(o):
    em = o.get("em")
    return em.get("em") if isinstance(em, dict) else em


def events(rows, skipped, objs):
    """The line's day as time-stamped rows. Every stamp is a minute already recorded (causal): BADA is the FIRST minute
    the mark crossed min(Rs 5,000 a lot, 2R); REFUSED is the first minute a refused A / B leg (same origin) reached the
    day's EM; FAILED is a decided trade the chain could not fill."""
    ev = []
    for r in rows:
        o = objs.get(r["idx"])
        lg = shadow.legs(r)
        ev.append({"t": r["entry_t"], "kind": "ENTRY", "idx": r["idx"], "setup": r["setup"], "side": r["side"],
                   "text": f"{lg} × {r['lots']}" + (f" · {r['fallback']['planned']} unquoted" if r.get("fallback") else ""),
                   "num": None, "why": algo_tg.why_of(r), "stop": r.get("stop_fut", r.get("stop_last"))})
        if not r["exit_why"].startswith("END OF RECORD"):
            ev.append({"t": r["exit_t"], "kind": "EXIT", "idx": r["idx"], "setup": r["setup"], "side": r["side"],
                       "text": r["exit_why"], "num": round(shadow.per_lot(r))})
        if not o:
            continue
        unit = abs(r["prem_pts"] / r["R"]) if r.get("R") else None       # one R in premium points (the line's own risk)
        thr = min(x for x in (BADA_RS / o["lot"], 2 * unit if unit else None) if x)
        for m in o["mins"]:
            if r["entry_t"] < m <= r["exit_t"]:
                mk = mark_pts(o["q_first"].get(m), legs_of(r))
                if mk is not None and mk >= thr:
                    ev.append({"t": m, "kind": "BADA", "idx": r["idx"], "setup": r["setup"], "side": r["side"],
                               "text": f"{lg} open {mk:+.1f} pts", "num": round(mk * o["lot"])})
                    break
    seen = set()
    for s in skipped:
        o = objs.get(s.get("idx"))
        why = s.get("why") or ""
        if why.startswith(("no quote", "not filled")):
            ev.append({"t": s["t"], "kind": "FAILED", "idx": s["idx"], "setup": s["setup"], "side": None, "text": why, "num": None})
            continue
        if s.get("setup") not in ("A", "B") or not why.startswith(("afl gate", "filter")) or not o or s["t"] not in o["mins"]:
            continue
        i0 = o["mins"].index(s["t"])
        origin = (o["per"][i0].get("leg") or {}).get("origin_t")
        em = em_of(o)
        if not em or not origin or (s["idx"], origin) in seen:
            continue
        seen.add((s["idx"], origin))
        hit, last = None, None
        for p in o["per"][i0:]:
            lg_ = p.get("leg") or {}
            if lg_.get("origin_t") != origin:
                continue
            last = lg_
            if hit is None and (lg_.get("pts") or 0) >= em:
                hit = {"t": p["t"], "kind": "REFUSED", "idx": s["idx"], "setup": s["setup"], "side": None,
                       "text": f"refused {s['t']} ({why.replace('afl gate: ', '')}) · leg {lg_.get('pts'):.0f} pts ≥ EM {em:.0f}",
                       "num": round(lg_.get("pts") or 0)}
        if hit:
            hit["now"] = {"pts": round(last.get("pts") or 0), "quality": last.get("quality")}
            ev.append(hit)
    return sorted(ev, key=lambda e: e["t"])


def slim(r):
    entry = r.get("entry_px", abs(r.get("debit_pts") or 0))
    now = r.get("exit_px", entry + r["prem_pts"] if r["side"] == "BUY" else entry - r["prem_pts"])
    return {"idx": r["idx"], "setup": r["setup"], "side": r["side"], "legs": shadow.legs(r), "entry_t": r["entry_t"],
            "exit_t": r["exit_t"], "entry": round(entry, 2), "now": round(now, 2), "prem_pts": round(r["prem_pts"], 1),
            "rs_lot": round(shadow.per_lot(r)), "R": r["R"], "stop": r.get("stop_last", r.get("stop_fut")), "lots": r["lots"],
            "exit": r["exit_why"], "fallback": r.get("fallback"),
            "dir": r.get("dir"), "entry_fc": r.get("entry_fc"), "exit_fc": r.get("exit_fc"), "stop0": r.get("stop_fut"),
            "target": r.get("target_fut"), "fut_pts": r.get("fut_pts")}            # 7 Nov: the tab's chart markers


def snapshot(day, rho, upto=None):
    out = {"ok": True, "day": day, "written": f"{dt.datetime.now():%H:%M:%S}", "upto": upto, "idx": {}, "stale_why": None,
           "lines": {ln: {"open": [], "closed": [], "skipped": [], "events": []} for ln in shadow.LINES}}
    objs = {}
    for idx in shadow.IDXS:
        if not shadow.recorded(day, idx):
            out["idx"][idx] = {"asof": None, "why": f"could not check — no book or chain recorded for {idx} on {day}"}
            continue
        o = json.loads(json.dumps(features.extract(idx, day, fill=False, upto=upto, save=False), default=str))  # = the cache's shape
        if not o["mins"]:
            out["idx"][idx] = {"asof": None, "why": "could not check — no minute recorded yet"}
            continue
        objs[idx] = o
        path = glob.glob(os.path.join(shadow.DATA, "chain", f"chain_{idx}_{day}.jsonl*"))[0]
        R2._CX[(idx, day)] = json.loads(json.dumps(chainx.read(path, upto)[1]))       # v2's capacity read, today's so far
        out["idx"][idx] = {"asof": o["mins"][-1], "why": None}

    def put(ln, rows, skipped):
        for r in rows:
            out["lines"][ln]["open" if r["exit_why"].startswith("END OF RECORD") else "closed"].append(slim(r))
        out["lines"][ln]["skipped"] += [{"idx": s.get("idx"), "t": s.get("t"), "setup": s.get("setup"), "why": s.get("why")}
                                        for s in skipped][-5:]
        out["lines"][ln]["events"] = sorted(out["lines"][ln]["events"] + events(rows, skipped, objs), key=lambda e: e["t"])

    for ln, P in (("demo_sell", dict(D.P, filters="none")), ("demo_buy", dict(D.P, filters="none", expr="buy"))):
        for o in objs.values():
            put(ln, *D.run_day(o, P, "live_" + ln))
    if objs:
        put("v2", *R2.run_pair(day, objs, rho))
        put("v3", *R2.run_pair(day, objs, rho, line="v3"))     # 5 Nov: buy A, sell B / C, v2's risk layer at 2-5 lots
    if day >= v4.V4_FROM:                                      # 6 Nov: Jarvis's zone cards, only once known (v4.py)
        for o in objs.values():
            put("v4", *v4.run_day(o))
    if day >= v5.V5_FROM and "NIFTY" in objs:                  # 7 Nov: the anchored-VWAP pullback, NIFTY only (v5.py)
        put("v5", *v5.run_day(objs["NIFTY"]))
    if day >= v6.V6_FROM:                                      # 7 Nov: SIGMA, her VWAP-sigma engine (v6.py)
        for o in objs.values():
            put("v6", *v6.run_day(o))
    if day >= v7.V7_FROM and v7.IDX in objs:                   # 17 Nov: ONE, v4's fade + v6's pullback behind gates (v7.py)
        put("v7", *v7.run_day(objs[v7.IDX]))
    out["chart"] = {i: shadow.chart(o) for i, o in objs.items()}   # 7 Nov: today's 3-min bars + VWAP / sigma for the tab
    return out


def write(obj, path):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    for _ in range(10):                  # the server may be reading it this instant (Windows refuses the replace)
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day")
    ap.add_argument("--upto")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    if sys.stdout is None:                                       # pythonw (the scheduled run): log to a file
        sys.stdout = sys.stderr = open(os.path.join(HERE, "shadow", "live.log"), "a", encoding="utf-8")
    day = a.day or dt.date.today().isoformat()
    rho = rho_for(day)
    if a.day:                                                    # one snapshot of a past day (the test)
        snap = snapshot(day, rho, a.upto)
        write(snap, a.out)
        for ln, s in snap["lines"].items():
            print(ln, "open", [(r["idx"], r["legs"], r["entry_t"], r["prem_pts"]) for r in s["open"]],
                  "closed", [(r["idx"], r["legs"], r["entry_t"], r["exit_t"], r["prem_pts"]) for r in s["closed"]])
        return
    print(f"{dt.datetime.now():%Y-%m-%d %H:%M} live: start, rho {rho}", flush=True)
    last = None
    while True:
        now = dt.datetime.now()
        if f"{now:%H:%M}" >= OPEN_AT:
            try:
                last = snapshot(day, rho)
                write(last, a.out)
                try:
                    algo_tg.tick(last, day)                      # Telegram never stops the loop
                except Exception:
                    traceback.print_exc()
            except Exception:                                    # the last good read stays, with the reason
                traceback.print_exc()
                why = f"could not check at {now:%H:%M} — " + traceback.format_exc().strip().splitlines()[-1]
                write(dict(last, stale_why=why) if last else {"ok": False, "why": why}, a.out)
        if f"{now:%H:%M}" >= CLOSE_AT:
            print(f"{now:%Y-%m-%d %H:%M} live: closed for the day", flush=True)
            return
        time.sleep(60 - (time.time() % 60) + LAG_S)              # next minute + LAG_S


if __name__ == "__main__":
    main()
