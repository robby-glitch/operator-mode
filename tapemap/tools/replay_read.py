# -*- coding: utf-8 -*-
"""tools/replay_read.py -- PLAN B with and without her first-15 skip (A547; plan 2026-12-01 Task 2 Step 5), on the record.

    python -X utf8 tools/replay_read.py        -> docs/research/2026-11-28-battle-meter/replay_read_out.txt

Every day with 300+ saved 1-min futures candles (the saved tape, plus the fuel-regime flow cache's days as wl_build lists
them): execute.for_frame(jarvis.build(day)) twice, execute.F15_SKIP False then True -- the same inputs live has (Dext delta,
the OI ladder, spot, the peers, yesterday's value, the ADR). A day whose frame does not build is fed from the candles and
the peers alone and says so. Expiry = the frame's own dte 0 (the chain's record), else Tuesday [I]; expiry days are kept
apart. DESCRIPTION ONLY: every day here was already seen. Counts and sums, never a rate. Refused 09:15-15:40 IST on a
weekday. Read-only: nothing under data/ is written."""
import datetime as dt
import glob
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "docs", "research", "2026-11-28-battle-meter", "replay_read_out.txt")


def days():
    import ruler
    p = os.path.join(ROOT, "docs", "research", "2026-11-28-fuel-regime-test", "flow_cache.jsonl")
    ds = {os.path.basename(f)[12:22] for f in glob.glob(os.path.join(ROOT, "data", "tape", "fut1m_NIFTY_*.json"))}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            ds |= {json.loads(ln)["day"] for ln in fh if ln.strip()}
    return sorted(d for d in ds if sum(1 for b in ruler.ones_of(d) if b.get("c") is not None) >= 300)


def run(day):
    import execute as X
    import jarvis
    try:
        fr = jarvis.build(day, "NIFTY")
    except Exception as ex:                                 # a day the frame cannot build is still walked, from the candles
        fr = {"ok": False, "why": repr(ex)}
    full = bool(fr.get("ok") and fr.get("mins"))
    dte = (fr.get("ctx") or {}).get("dte") if full else None
    r = {"day": day, "src": "frame" if full else "candles", "E": dte == 0 if dte is not None else dt.date.fromisoformat(day).weekday() == 1,
         "E_why": "dte on the record" if dte is not None else "[I] Tuesday"}
    for on in (False, True):
        X.F15_SKIP = on
        if full:
            ex = X.for_frame(fr)
        else:
            pday, prev = X.last_session(day)
            ex = X.day_state(day, X.ruler.ones_of(day), prev_ones=prev, changed=X.contract_changed(day, pday), adr=X.adr_of(day),
                             peers={i: X.ruler.ones_of(day, i) for i in ("BANKNIFTY", "SENSEX")})
        r[on] = ex
    return r


def main():
    import fold
    now = dt.datetime.now(fold.IST)
    if now.weekday() < 5 and "09:15" <= now.strftime("%H:%M") < "15:40":
        print("refused: market hours (a replay never runs beside the live server's builds)")
        return 1
    os.chdir(ROOT)                                          # jarvis.TAPE_DIR and the record's dirs are relative
    rows = [r for r in map(run, days()) if r[False].get("ok")]
    pts, n = (lambda r, on: r[on]["plan_b"]["pts"]), (lambda r, on: r[on]["plan_b"]["n"])
    L = ["PLAN B on the record, without and with her first-15 skip (execute.F15_SKIP). Futures points, 1 lot. [M] from the saved",
         "candles; every day already seen: a description, not a test. E = expiry day (kept apart). Counts and sums only.",
         "with F15 = a signal whose push holds beyond the first 15 is skipped (F15 ✗) AND the day's first signal is taken through TREND and F15.", "",
         "day         E  inputs   upto   signals F15met first | without F15: pts (trades) | with F15: pts (trades) | taken without F15, not with"]
    for r in rows:
        sg = r[True]["signals"]
        cut = [s for a, s in zip(r[False]["signals"], sg) if a["b"] == "TAKEN" and s["b"] != "TAKEN"]
        L.append(f"{r['day']}  {'E' if r['E'] else '-'}  {r['src']:7}  {r[True]['upto']}  {len(sg):7d} {sum(s['f15'] is True for s in sg):6d} "
                 f"{(sg[0]['side'] + ' ' + sg[0]['t']) if sg else '-':10} | {pts(r, False):+8.1f} ({n(r, False)}) | {pts(r, True):+8.1f} ({n(r, True)}) | "
                 + (", ".join(f"{s['side']} {s['t']}" for s in cut) or "-")
                 + ("" if r[True]["upto"] >= "15:00" else "   (record ends before 15:00: an open trade is not counted)")
                 + ("" if r["E_why"].startswith("dte") else f"   (expiry: {r['E_why']})"))
    L.append("")
    for lab, ds in (("NOT EXPIRY", [r for r in rows if not r["E"]]), ("EXPIRY (apart)", [r for r in rows if r["E"]])):
        for on in (False, True):
            L.append(f"{lab:15} {'with F15   ' if on else 'without F15'} {len(ds):3d} days | PLAN B {sum(pts(r, on) for r in ds):+9.1f} on "
                     f"{sum(n(r, on) for r in ds)} trades | stops {sum(r[on]['plan_b']['stops'] for r in ds)}"
                     + ("   (too few days)" if len(ds) < 15 else ""))
    sg = [(r, s) for r in rows for s in r[True]["signals"]]
    L += ["", f"INPUTS: {sum(r['src'] == 'frame' for r in rows)} days from the full Jarvis frame, {sum(r['src'] != 'frame' for r in rows)} from the candles and the "
          f"peers alone (no Dext delta, no ladder, no spot, no value area): " + (", ".join(r["day"] for r in rows if r["src"] != "frame") or "none"),
          f"could not check, of {len(sg)} signals: F15 {sum(s['f15'] is None for _, s in sg)} · SYNC {sum(s['sync'] is None for _, s in sg)} · "
          f"WRITERS {sum(s['writers'] is None for _, s in sg)} · FLOW {sum(s['fs'] is None for _, s in sg)}",
          f"read, of {len(sg)} signals: first {sum(s['is_first'] for _, s in sg)} · F15 met {sum(s['f15'] is True for _, s in sg)} · "
          f"STRONG {sum(s['strong'] for _, s in sg)} · PRIOR FAST {sum(s['prior'] == 'FAST' for _, s in sg)} / SLOW {sum(s['prior'] == 'SLOW' for _, s in sg)}"]
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
