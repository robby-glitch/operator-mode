"""oilab.py -- read-only loaders for the TapeMap recordings + the small maths every other script here shares.

Pure stdlib on purpose (no numpy on this machine). Sizes are small: one day = ~2100 chain snapshots x 17 strikes x 2 sides.

    ch = load_chain("NIFTY", "2026-10-22")      # per-minute matrices
    fut = load_fut("NIFTY", "2026-10-22")       # 1-min futures bars (o/h/l/c/v/oi) from backtest/
    bars = load_ux("NIFTY", "2026-10-22")       # 5-min futures bars with buy/sell delta (Upstox ladder)

Nothing here writes anything.
"""
from __future__ import annotations

import gzip
import json
import os
import statistics
from datetime import datetime, timezone, timedelta

DATA = r"C:\Users\kaam\Desktop\operator mode\tapemap\data"
IST = timezone(timedelta(hours=5, minutes=30))
STEP = {"NIFTY": 50, "BANKNIFTY": 100, "SENSEX": 100}
LOT = {"NIFTY": 65, "BANKNIFTY": 30, "SENSEX": 20}      # [M] scrip_master.csv, Oct/Nov 2026 contracts (checked 23 Oct 2026)
OPEN_MIN = 9 * 60 + 15
CLOSE_MIN = 15 * 60 + 30


def _open(path):
    return gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, encoding="utf-8")


def _path(sub, prefix, idx, day):
    p = os.path.join(DATA, sub, f"{prefix}_{idx}_{day}.jsonl")
    return p if os.path.exists(p) else p + ".gz"


def days(idx="NIFTY"):
    out = set()
    for f in os.listdir(os.path.join(DATA, "chain")):
        if f.startswith(f"chain_{idx}_"):
            out.add(f.split("_")[2].split(".")[0])
    return sorted(out)


HOLIDAYS = {"2026-10-20"}      # [I] known 2026 exchange holidays that fall on an expiry weekday; extend as found


def infer_expiry(idx, day):
    """[I] Expiry for rows recorded before the chain carried an `expiry` field. NIFTY weekly = next Tuesday,
    SENSEX weekly = next Thursday, BANKNIFTY = last Tuesday of the month; a holiday expiry moves to the prior day."""
    from datetime import date, timedelta
    d = date.fromisoformat(day)
    if idx == "BANKNIFTY":
        e = date(d.year + (d.month == 12), d.month % 12 + 1, 1) - timedelta(days=1)
        while e.weekday() != 1:
            e -= timedelta(days=1)
        if e < d:                                # already past this month's -> next month
            nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 28)
            e = date(nxt.year + (nxt.month == 12), nxt.month % 12 + 1, 1) - timedelta(days=1)
            while e.weekday() != 1:
                e -= timedelta(days=1)
    else:
        want = 3 if idx == "SENSEX" else 1
        e = d
        while e.weekday() != want:
            e += timedelta(days=1)
    while e.isoformat() in HOLIDAYS or e.weekday() >= 5:
        e -= timedelta(days=1)
    return e.isoformat()


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


# ---------------------------------------------------------------- chain

def load_chain(idx, day):
    """Per-minute view of the option chain.

    Returns dict with
      minutes: sorted list of minute-of-day ints that have a snapshot
      spot:    {minute: last spot in that minute}
      atm:     {minute: atm strike}
      expiry:  'YYYY-MM-DD'
      legs:    {(k, side): {minute: {oi, ltp, iv, vol, bid, ask, delta, gamma}}}  (last snapshot of the minute)
      strikes: sorted list of all strikes seen in the day
      snaps:   raw snapshot list (ts, sec, spot, strikes) for sub-minute work
      oi_steps: per-snapshot count of legs whose OI changed vs the previous snapshot (OI update cadence evidence)
    """
    snaps = []
    with _open(_path("chain", "chain", idx, day)) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                snaps.append(json.loads(line))
            except ValueError:
                continue
    legs, spot, atm, strikes = {}, {}, {}, set()
    prev_oi = {}
    oi_steps = []
    for r in snaps:
        m = r["sec"] // 60
        spot[m] = r["spot"]
        atm[m] = r.get("atm")
        changed = 0
        present = 0
        for s in r["strikes"]:
            k = s["k"]
            strikes.add(k)
            for side in ("ce", "pe"):
                d = s.get(side) or {}
                if d.get("oi") is None:
                    continue
                present += 1
                key = (k, side)
                if key in prev_oi and prev_oi[key] != d["oi"]:
                    changed += 1
                prev_oi[key] = d["oi"]
                legs.setdefault(key, {})[m] = {
                    "oi": d["oi"], "ltp": d.get("ltp"), "iv": d.get("iv"), "vol": d.get("vol"),
                    "bid": d.get("bid"), "ask": d.get("ask"), "delta": d.get("delta"), "gamma": d.get("gamma"),
                    "oi_chg": d.get("oi_chg"), "sec": r["sec"],
                }
        oi_steps.append((r["sec"], changed, present))
    exp = snaps[0].get("expiry") if snaps else None
    return {
        "idx": idx, "day": day, "minutes": sorted(spot), "spot": spot, "atm": atm,
        "expiry": exp or infer_expiry(idx, day), "expiry_src": "M" if exp else "I", "legs": legs,
        "strikes": sorted(strikes), "snaps": snaps, "oi_steps": oi_steps,
    }


def oi_at(ch, k, side, m, back=0):
    """OI of leg at minute m (or the latest minute <= m within `back` minutes). None if unknown."""
    s = ch["legs"].get((k, side))
    if not s:
        return None
    for mm in range(m, m - back - 1, -1):
        if mm in s:
            return s[mm]["oi"]
    return None


def doi(ch, k, side, m, w):
    """OI change of leg over the window (m-w, m]. None if either end is missing."""
    a, b = oi_at(ch, k, side, m - w, back=2), oi_at(ch, k, side, m, back=0)
    if a is None or b is None:
        return None
    return b - a


def nearest_strikes(idx, px, n=1):
    """The n strikes nearest px (n=1 -> the single nearest; n=2 -> the two bracketing)."""
    st = STEP[idx]
    base = round(px / st) * st
    if n == 1:
        return [base]
    lo = (px // st) * st
    return [int(lo), int(lo + st)]


# ---------------------------------------------------------------- futures

def fut_expiry(idx, day):
    """The futures contract's expiry as stamped on the day's book record (first row), or None."""
    p = _path("book", "book", idx, day)
    if not os.path.exists(p):
        return None
    try:
        with _open(p) as f:
            return json.loads(f.readline()).get("expiry")
    except (OSError, ValueError):
        return None


def load_fut(idx, day):
    """1-min futures bars from backtest/ as {minute: {o,h,l,c,v,oi}}. Returns {} when absent."""
    p = os.path.join(DATA, "backtest", f"fut_{day}.json") if idx == "NIFTY" else \
        os.path.join(DATA, "backtest", idx, f"fut_{day}.json")
    if not os.path.exists(p):
        return {}
    d = json.load(open(p, encoding="utf-8"))
    out = {}
    for i, t in enumerate(d["timestamp"]):
        dt = datetime.fromtimestamp(t, IST)
        m = dt.hour * 60 + dt.minute
        out[m] = {"o": d["open"][i], "h": d["high"][i], "l": d["low"][i], "c": d["close"][i],
                  "v": d["volume"][i], "oi": d["open_interest"][i]}
    return out


def load_ux(idx, day):
    """5-min futures bars with Upstox-classified buy/sell volume: list of dicts sorted by t, with minute-of-day `m`."""
    p = _path("tape", "ux", idx, day)
    if not os.path.exists(p):
        return []
    rows = []
    with _open(p) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict) or "t" not in r:
                continue
            dt = datetime.fromtimestamp(r["t"] / 1000, IST)
            r["m"] = dt.hour * 60 + dt.minute
            rows.append(r)
    rows.sort(key=lambda r: r["t"])
    return rows


# ---------------------------------------------------------------- swings

def zigzag(series, thr):
    """Causal-friendly zigzag on {minute: price}. Returns [(minute, price, 'H'|'L')] confirmed pivots in order.
    A pivot is confirmed once price has moved `thr` away from it; the confirmation minute is also returned
    as the 4th tuple element so a replay knows WHEN it would have known."""
    ms = sorted(series)
    if not ms:
        return []
    piv = []
    dirn = 0
    hi_m, hi_p = ms[0], series[ms[0]]
    lo_m, lo_p = ms[0], series[ms[0]]
    for m in ms[1:]:
        p = series[m]
        if dirn == 0:                      # seed: wait until one side is thr away from the other
            if p > hi_p:
                hi_m, hi_p = m, p
            if p < lo_p:
                lo_m, lo_p = m, p
            if hi_p - lo_p >= thr:
                dirn = 1 if hi_m > lo_m else -1
                if dirn == 1:
                    piv.append((lo_m, lo_p, "L", m))
                else:
                    piv.append((hi_m, hi_p, "H", m))
            continue
        if dirn == 1:
            if p > hi_p:
                hi_m, hi_p = m, p
            elif p <= hi_p - thr:
                piv.append((hi_m, hi_p, "H", m))
                dirn, lo_m, lo_p = -1, m, p
        else:
            if p < lo_p:
                lo_m, lo_p = m, p
            elif p >= lo_p + thr:
                piv.append((lo_m, lo_p, "L", m))
                dirn, hi_m, hi_p = 1, m, p
    return piv


def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def fmt_l(x):
    """lakh formatter: 1,110,000 -> '+11.1L'."""
    if x is None:
        return "?"
    s = "+" if x >= 0 else "-"
    return f"{s}{abs(x) / 1e5:.1f}L"
