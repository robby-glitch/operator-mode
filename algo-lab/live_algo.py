"""live_algo.py -- the Algo tab's LIVE half (her "Yes, add live", 1 Nov). Every minute in market hours, today's session
so far goes through the same three lines as the evening shadow (demo_sell, demo_buy, v2), in memory, and lands in
shadow/live.json for GET /api/algo. A position still open at the last recorded minute is OPEN, marked at its last quote.

Its own process, never the server's: reads tapemap/data, writes ONLY algo-lab/shadow/live.json (+ live.log under
pythonw). It never writes a cache: a partial day must not become the file the evening run skips to (features.py and
chainx.py skip cached days). NO ORDER PATH, no network. Causal by construction: the record holds only what is known.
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


def slim(r):
    entry = r.get("entry_px", abs(r.get("debit_pts") or 0))
    now = r.get("exit_px", entry + r["prem_pts"] if r["side"] == "BUY" else entry - r["prem_pts"])
    return {"idx": r["idx"], "setup": r["setup"], "side": r["side"], "legs": shadow.legs(r), "entry_t": r["entry_t"],
            "exit_t": r["exit_t"], "entry": round(entry, 2), "now": round(now, 2), "prem_pts": round(r["prem_pts"], 1),
            "R": r["R"], "stop": r.get("stop_last", r.get("stop_fut")), "lots": r["lots"], "exit": r["exit_why"]}


def snapshot(day, rho, upto=None):
    out = {"ok": True, "day": day, "written": f"{dt.datetime.now():%H:%M:%S}", "upto": upto, "idx": {}, "stale_why": None,
           "lines": {ln: {"open": [], "closed": [], "skipped": []} for ln in shadow.LINES}}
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

    for ln, P in (("demo_sell", dict(D.P, filters="none")), ("demo_buy", dict(D.P, filters="none", expr="buy"))):
        for o in objs.values():
            put(ln, *D.run_day(o, P, "live_" + ln))
    if objs:
        put("v2", *R2.run_pair(day, objs, rho))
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
