"""flowlab.py -- order-flow loaders: the 1-second book stream -> per-minute flow features. Read-only. Stdlib only.

    bk = load_book("NIFTY", "2026-10-22")          # list of ticks (dicts) sorted by t
    fm = flow_minutes("NIFTY", bk)                 # {minute: feature dict}, causal per minute
    check = validate_vs_ux("NIFTY", "2026-10-22", fm)   # my classification vs Upstox's own 5-min buy/sell split

The stream is CONFLATED (~1 snapshot/s): dvtt is the true volume traded since the previous snapshot, ltq only the last
print. Classification is per snapshot, on the quote rule against the PREVIOUS snapshot's bid/ask, with a bulk split
inside the spread -- i.e. a BVC-style rule on 1-second buckets, not a per-trade Lee-Ready (impossible here).
"""
from __future__ import annotations

import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "proto"))   # oi-lab/proto
import json
import statistics
from datetime import datetime
from oilab import DATA, IST, _open, _path, median, hhmm, OPEN_MIN, CLOSE_MIN, STEP

LOT = {"NIFTY": 65, "BANKNIFTY": 30, "SENSEX": 20}   # [M] from scrip_master (checked 23 Oct 2026)
TICK = {"NIFTY": 0.1, "BANKNIFTY": 0.1, "SENSEX": 0.1}


def book_days(idx="NIFTY"):
    out = set()
    for f in os.listdir(os.path.join(DATA, "book")):
        if f.startswith(f"book_{idx}_"):
            out.add(f.split("_")[2].split(".")[0])
    return sorted(out)


def load_book(idx, day):
    """Ticks sorted by t. Each: t, ltp, ltq, vtt, oi, tbq, tsq, bid, ask (best), bq5, aq5 (5-level qty), b, a (levels)."""
    p = _path("book", "book", idx, day)
    if not os.path.exists(p):
        return []
    out = []
    with _open(p) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict) or r.get("ltp") is None or not r.get("b") or not r.get("a"):
                continue
            dt = datetime.fromtimestamp(r["t"] / 1000, IST)
            out.append({"t": r["t"], "m": dt.hour * 60 + dt.minute, "sec": dt.hour * 3600 + dt.minute * 60 + dt.second,
                        "ltp": r["ltp"], "ltq": r.get("ltq") or 0, "vtt": r.get("vtt") or 0, "oi": r.get("oi"),
                        "tbq": r.get("tbq") or 0, "tsq": r.get("tsq") or 0,
                        "bid": r["b"][0][0], "ask": r["a"][0][0],
                        "bq1": r["b"][0][1], "aq1": r["a"][0][1],
                        "bq5": sum(q for _, q in r["b"]), "aq5": sum(q for _, q in r["a"]),
                        "b": r["b"], "a": r["a"]})
    out.sort(key=lambda r: r["t"])
    return out


def classify(prev, cur):
    """Volume since prev snapshot split into (buy, sell) by the quote rule vs prev's quotes, bulk split inside."""
    v = cur["vtt"] - prev["vtt"]
    if v <= 0:
        return 0.0, 0.0
    bid, ask, p = prev["bid"], prev["ask"], cur["ltp"]
    if ask <= bid:                                   # crossed/locked snapshot: fall back to tick rule
        return (v, 0.0) if p > prev["ltp"] else (0.0, v) if p < prev["ltp"] else (v / 2, v / 2)
    if p >= ask:
        return v, 0.0
    if p <= bid:
        return 0.0, v
    f = (p - bid) / (ask - bid)                      # position inside the spread -> buy fraction
    return v * f, v * (1 - f)


def flow_minutes(idx, bk, big_pct=0.99):
    """Per-minute causal features from the tick stream. Volume in LOTS."""
    lot = LOT[idx]
    out = {}
    cvd = 0.0
    ltqs = []                                        # running sample of print sizes for the adaptive 'big' threshold
    prev = None
    cur_m = None
    acc = None

    def close_minute():
        if acc is None:
            return
        n = acc["n"]
        acc["vwap"] = (acc["pv"] / acc["vol"]) if acc["vol"] else acc["c"]
        acc["delta"] = acc["buy"] - acc["sell"]
        acc["cvd"] = cvd
        acc["spread"] = acc["spread_sum"] / n if n else None
        acc["imb5"] = acc["imb5_sum"] / n if n else None
        acc["imb_book"] = acc["imb_book_sum"] / n if n else None
        acc["aq5"] = acc["aq5_sum"] / n if n else None
        acc["bq5"] = acc["bq5_sum"] / n if n else None
        for k in ("pv", "spread_sum", "imb5_sum", "imb_book_sum", "aq5_sum", "bq5_sum"):
            acc.pop(k, None)
        out[cur_m] = acc

    for r in bk:
        if r["m"] != cur_m:
            close_minute()
            cur_m = r["m"]
            acc = {"m": cur_m, "t": hhmm(cur_m), "o": r["ltp"], "h": r["ltp"], "l": r["ltp"], "c": r["ltp"],
                   "vol": 0.0, "buy": 0.0, "sell": 0.0, "n": 0, "trades": 0, "pv": 0.0, "oi": r["oi"],
                   "spread_sum": 0.0, "imb5_sum": 0.0, "imb_book_sum": 0.0, "aq5_sum": 0.0, "bq5_sum": 0.0,
                   "ladder": {}, "big": [], "ask_pull": 0, "bid_pull": 0}
        acc["n"] += 1
        acc["h"] = max(acc["h"], r["ltp"])
        acc["l"] = min(acc["l"], r["ltp"])
        acc["c"] = r["ltp"]
        acc["oi"] = r["oi"] if r["oi"] is not None else acc["oi"]
        acc["spread_sum"] += r["ask"] - r["bid"]
        tot5 = r["bq5"] + r["aq5"]
        acc["imb5_sum"] += ((r["bq5"] - r["aq5"]) / tot5) if tot5 else 0.0
        totb = r["tbq"] + r["tsq"]
        acc["imb_book_sum"] += ((r["tbq"] - r["tsq"]) / totb) if totb else 0.0
        acc["aq5_sum"] += r["aq5"]
        acc["bq5_sum"] += r["bq5"]
        if prev is not None:
            b, s = classify(prev, r)
            b, s = b / lot, s / lot
            v = b + s
            if v > 0:
                acc["vol"] += v
                acc["buy"] += b
                acc["sell"] += s
                acc["trades"] += 1
                acc["pv"] += v * r["ltp"]
                cvd += b - s
                px = round(r["ltp"], 1)
                lad = acc["ladder"].setdefault(px, [0.0, 0.0])
                lad[0] += b
                lad[1] += s
                q = r["ltq"] / lot
                if q > 0:
                    if len(ltqs) >= 300:
                        thr = sorted(ltqs)[int(big_pct * len(ltqs))]
                        if q >= thr:
                            acc["big"].append({"sec": r["sec"], "p": px, "lots": q, "side": "buy" if b >= s else "sell", "thr": thr})
                    ltqs.append(q)
                    if len(ltqs) > 5000:
                        del ltqs[:1000]
            # depth pulls: best-ask size collapsing while price does not trade through it (and mirror)
            if r["ask"] == prev["ask"] and prev["aq1"] >= 3 * lot and r["aq1"] <= prev["aq1"] / 3 and v == 0:
                acc["ask_pull"] += 1
            if r["bid"] == prev["bid"] and prev["bq1"] >= 3 * lot and r["bq1"] <= prev["bq1"] / 3 and v == 0:
                acc["bid_pull"] += 1
        prev = r
    close_minute()
    return out


def validate_vs_ux(idx, day, fm):
    """Compare my per-minute classification, summed to 5-min, with Upstox's own 5-min buy/sell split (ux bars)."""
    from oilab import load_ux
    ux = load_ux(idx, day)
    rows = []
    for b in ux:
        mine_b = sum(fm[m]["buy"] for m in range(b["m"], b["m"] + 5) if m in fm)
        mine_s = sum(fm[m]["sell"] for m in range(b["m"], b["m"] + 5) if m in fm)
        if mine_b + mine_s == 0 or not b.get("vol"):
            continue
        rows.append((b["m"], b["buy"], b["sell"], mine_b, mine_s))
    if not rows:
        return None
    ux_d = [r[1] - r[2] for r in rows]
    my_d = [r[3] - r[4] for r in rows]
    agree = sum(1 for a, b in zip(ux_d, my_d) if (a > 0) == (b > 0))
    # Pearson
    mx, my = statistics.mean(ux_d), statistics.mean(my_d)
    sxy = sum((a - mx) * (b - my) for a, b in zip(ux_d, my_d))
    sxx = sum((a - mx) ** 2 for a in ux_d)
    syy = sum((b - my) ** 2 for b in my_d)
    r = sxy / ((sxx * syy) ** 0.5) if sxx and syy else None
    vol_ratio = sum(r_[3] + r_[4] for r_ in rows) / sum(r_[1] + r_[2] for r_ in rows)
    return {"bars": len(rows), "sign_agree": agree / len(rows), "pearson_delta": r, "my_vol/ux_vol": vol_ratio}


if __name__ == "__main__":
    idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
    day = sys.argv[2] if len(sys.argv) > 2 else "2026-10-22"
    bk = load_book(idx, day)
    fm = flow_minutes(idx, bk)
    print(f"{idx} {day}: {len(bk)} ticks, {len(fm)} minutes, lot {LOT[idx]}")
    print("validation vs Upstox 5-min split:", validate_vs_ux(idx, day, fm))
    print(" time   o/h/l/c              vol   buy  sell  delta   cvd   trades  spread  imb5   imbBook  aq5/bq5(lots)  OI       big prints")
    for m in sorted(fm):
        f = fm[m]
        if m % 5 and not (9 * 60 + 20 <= m <= 9 * 60 + 36 or 10 * 60 <= m <= 10 * 60 + 4 or 10 * 60 + 30 <= m <= 10 * 60 + 36 or 11 * 60 + 8 <= m <= 11 * 60 + 16 or 12 * 60 + 50 <= m <= 12 * 60 + 56):
            continue
        big = " ".join(f"{b['lots']:.0f}@{b['p']}{'B' if b['side']=='buy' else 'S'}" for b in f["big"][:4])
        print(f" {f['t']} {f['o']:.0f}/{f['h']:.0f}/{f['l']:.0f}/{f['c']:.0f} {f['vol']:6.0f} {f['buy']:5.0f} {f['sell']:5.0f} {f['delta']:+6.0f} {f['cvd']:+7.0f} {f['trades']:5d}  "
              f"{f['spread'] or 0:5.1f} {f['imb5'] or 0:+5.2f} {f['imb_book'] or 0:+6.2f}  {(f['aq5'] or 0)/LOT[idx]:4.0f}/{(f['bq5'] or 0)/LOT[idx]:<4.0f}  {f['oi']}  {big}")
