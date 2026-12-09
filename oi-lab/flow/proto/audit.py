"""audit.py -- the systematic order-flow audit (v2): every read traders use, several concrete variants each, tested
causally on every NIFTY day with both the 1-second book and the Upstox 5-minute footprints (19 days, 22 Sep - 22 Oct
2026), scored on forward 15/30/60-minute SPOT moves against the direction-matched base rate of the same days.

An EVENT = (read, variant, side, minute, implied direction, base population). RIGHT at horizon h when
implied x (spot[m+h] - spot[m]) > 0. Base populations:
  extH / extL      every fresh-extreme minute (detector rule), implied = reversal
  barH / barL      every 5-min bar close whose bar made a new 30-min high / low, implied = reversal
  bar+1 / bar-1    every bar close, implied up / down  (base for 'anywhere' reads, matched to the read's direction)
  min+1 / min-1    every minute, implied up / down     (base for tick-level predictors)
  touch:<cls>      every fresh touch of a level class from one side, implied = bounce
Multiple-testing guard: two independent splits -- CHRONO (first 10 days tune / last 9 holdout) and ALT (even days tune /
odd days holdout). A read EARNS A PLACE only if its lift over the matched base is >= +8 points in BOTH holdouts and
BOTH tune halves, with n >= 20 in each holdout and z >= 1.5 in each holdout. INVERTED = the opposite claim passes the
same bar. Everything else: 'description only' (lift in-sample, fails a holdout) or 'noise'.

    python -X utf8 -I audit.py > ../AUDIT_table.md
"""
from __future__ import annotations

import math
import os
import statistics
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "proto"))
from collections import defaultdict
from oilab import load_chain, load_ux, hhmm, median, STEP, OPEN_MIN
from detector import leg_states, running_extreme, THR_PCT, FRESH, TOL_STEPS
from engine import walls as oi_walls
from flowlab import load_book, flow_minutes, book_days, classify, LOT

IDX = "NIFTY"
HORIZONS = (15, 30, 60)
BUCKET = 2.0
EVENTS = []
DAILY = []            # day-level descriptive facts (n = 19), reported separately


def ev(read, variant, side, m, implied, pop, day, extra=None):
    EVENTS.append({"read": read, "var": variant, "side": side, "m": m, "imp": implied, "pop": pop, "day": day, "x": extra})


# ----------------------------------------------------------------------------- loading

def bucket_ladder(ladder, b=BUCKET):
    out = {}
    for r in ladder:
        p = round(r["p"] / b) * b
        o = out.setdefault(p, [0.0, 0.0])
        o[0] += r.get("b") or 0.0
        o[1] += r.get("s") or 0.0
    return out


def load_day(day):
    ch = load_chain(IDX, day)
    spot = ch["spot"]
    bk = load_book(IDX, day)
    fm = flow_minutes(IDX, bk)
    ux = [b for b in load_ux(IDX, day) if b.get("ladder")]
    for b in ux:
        b["lad"] = bucket_ladder(b["ladder"])
    thr = THR_PCT * spot[ch["minutes"][0]]
    legs, piv = leg_states(spot, thr)
    ext = {}
    tol = TOL_STEPS * STEP[IDX]
    for m in ch["minutes"]:
        dirn, em, ep, lastp, _ = legs[m]
        S = spot[m]
        k = None
        if dirn == 1 and S >= ep - tol and m - em <= FRESH and lastp is not None and ep - lastp >= thr:
            k = "H"
        elif dirn == -1 and S <= ep + tol and m - em <= FRESH and lastp is not None and lastp - ep >= thr:
            k = "L"
        else:
            H, mH, L, mL = running_extreme(spot, m)
            if H is not None and S >= H - tol and m - mH <= FRESH:
                k = "H"
            elif L is not None and S <= L + tol and m - mL <= FRESH:
                k = "L"
        ext[m] = k
    bkb = load_book("BANKNIFTY", day)
    fmb = flow_minutes("BANKNIFTY", bkb) if bkb else {}
    return {"day": day, "ch": ch, "spot": spot, "bk": bk, "fm": fm, "ux": ux, "legs": legs, "piv": piv, "ext": ext,
            "fmb": fmb, "thr": thr}


# ----------------------------------------------------------------------------- helpers

def fwd(spot, m, h):
    if m not in spot:
        return None
    for mm in (m + h, m + h - 1, m + h + 1):
        if mm in spot:
            return spot[mm] - spot[m]
    return None


def prev_pivot(piv, m, kind):
    best = None
    for pm, pp, pk, cm in piv:
        if cm <= m and pk == kind:
            best = (pm, pp)
    return best


def leg_stats(fm, m0, m1):
    vol = buy = sell = 0.0
    hi, lo = -1e9, 1e9
    for mm in range(m0 + 1, m1 + 1):
        f = fm.get(mm)
        if not f:
            continue
        vol += f["vol"]
        buy += f["buy"]
        sell += f["sell"]
        hi = max(hi, f["h"])
        lo = min(lo, f["l"])
    return vol, buy, sell, (hi - lo) if hi > lo else 0.0


def ext_price_vol(fm, m, kind):
    f = fm.get(m)
    if not f or not f["ladder"]:
        return 0.0
    lad = {}
    for p, (b, s) in f["ladder"].items():
        q = round(p / BUCKET) * BUCKET
        lad[q] = lad.get(q, 0.0) + b + s
    k = max(lad) if kind == "H" else min(lad)
    return lad[k]


def typical(fm, m, key, lo=OPEN_MIN + 5):
    xs = [fm[mm][key] for mm in range(lo, m) if mm in fm]
    return median(xs) if len(xs) >= 10 else None


# ----------------------------------------------------------------------------- tick-level per-second features

def second_features(bk):
    """Per second: snapshot OFI (Cont-Kukanov-Stoikov on best quotes), L1 queue imbalance, microprice - mid, mid,
    trade sign, reload events (best size refreshed after depletion at the same price)."""
    out = []
    prev = None
    lot = LOT[IDX]
    depleted = {"bid": None, "ask": None}       # price at which the best size fell below 20% of its recent max
    maxq = {"bid": 0, "ask": 0}
    for r in bk:
        mid = (r["bid"] + r["ask"]) / 2
        tot = r["bq1"] + r["aq1"]
        qi = ((r["bq1"] - r["aq1"]) / tot) if tot else 0.0
        micro = ((r["ask"] * r["bq1"] + r["bid"] * r["aq1"]) / tot) if tot else mid
        ofi = 0.0
        sign = 0
        b = s = 0.0
        reload = None
        if prev is not None:
            # CKS e_n on best quotes
            if r["bid"] >= prev["bid"]:
                ofi += r["bq1"]
            if r["bid"] <= prev["bid"]:
                ofi -= prev["bq1"]
            if r["ask"] <= prev["ask"]:
                ofi -= r["aq1"]
            if r["ask"] >= prev["ask"]:
                ofi += prev["aq1"]
            b, s = classify(prev, r)
            sign = 1 if b > s else -1 if s > b else 0
            for side, px, q in (("bid", r["bid"], r["bq1"]), ("ask", r["ask"], r["aq1"])):
                if px != (prev["bid"] if side == "bid" else prev["ask"]):
                    maxq[side] = q
                    depleted[side] = None
                else:
                    maxq[side] = max(maxq[side], q)
                    if maxq[side] >= 3 * lot and q <= 0.2 * maxq[side]:
                        depleted[side] = px
                    elif depleted[side] == px and q >= 0.8 * maxq[side]:
                        reload = side
                        depleted[side] = None
        out.append({"t": r["t"], "m": r["m"], "sec": r["sec"], "mid": mid, "qi": qi, "micro": micro - mid, "ofi": ofi / lot,
                    "sign": sign, "v": (b + s) / lot, "d": (b - s) / lot, "reload": reload, "spread": r["ask"] - r["bid"],
                    "imb5": ((r["bq5"] - r["aq5"]) / (r["bq5"] + r["aq5"])) if (r["bq5"] + r["aq5"]) else 0.0,
                    "imbbook": ((r["tbq"] - r["tsq"]) / (r["tbq"] + r["tsq"])) if (r["tbq"] + r["tsq"]) else 0.0,
                    "ltp": r["ltp"]})
        prev = r
    return out


def minute_index(sf):
    by = defaultdict(list)
    for i, r in enumerate(sf):
        by[r["m"]].append(i)
    return by


def reads_tick_predictors(D, sf):
    """Academic predictors tested as 'next-move' claims at every minute (base = every minute, matched direction)."""
    day, spot, fm = D["day"], D["spot"], D["fm"]
    by = minute_index(sf)
    ms = sorted(by)
    for m in ms:
        if m not in fm or m + 1 not in fm or m < OPEN_MIN + 5:
            continue
        idx = by[m]
        last = sf[idx[-1]]
        nxt = fm[m + 1]["c"] - fm[m]["c"]                 # next-minute futures move
        nxt5 = (fm[m + 5]["c"] - fm[m]["c"]) if m + 5 in fm else None
        for imp in (1, -1):
            ev("BASE", "every minute", "any", m, imp, f"min{imp:+d}", day)
        # OFI over the last 10 s and 60 s
        ofi10 = sum(sf[i]["ofi"] for i in idx[-10:])
        ofi60 = sum(sf[i]["ofi"] for i in idx)
        for nm, val in (("10 s", ofi10), ("60 s", ofi60)):
            if abs(val) >= 5:
                ev("OFI (Cont-Kukanov-Stoikov, snapshot)", f"OFI over last {nm} >= 5 lots -> next 1-min direction", "any", m, 1 if val > 0 else -1, f"min{1 if val > 0 else -1:+d}", day)
        # L1 queue imbalance at the minute's last snapshot
        if abs(last["qi"]) >= 0.5:
            ev("Queue imbalance at best (L1)", "|I| >= 0.5 at minute end -> next 1-min direction", "any", m, 1 if last["qi"] > 0 else -1, f"min{1 if last['qi'] > 0 else -1:+d}", day)
        if abs(last["qi"]) >= 0.8:
            ev("Queue imbalance at best (L1)", "|I| >= 0.8 at minute end -> next 1-min direction", "any", m, 1 if last["qi"] > 0 else -1, f"min{1 if last['qi'] > 0 else -1:+d}", day)
        # microprice drift
        if abs(last["micro"]) >= 1.0:
            ev("Microprice (Stoikov) vs mid", "microprice - mid >= 1 pt at minute end -> next 1-min direction", "any", m, 1 if last["micro"] > 0 else -1, f"min{1 if last['micro'] > 0 else -1:+d}", day)
        # 5-level depth imbalance (minute mean) -> next 5 min (Tripathi et al. horizon)
        f = fm[m]
        if f["imb5"] is not None and abs(f["imb5"]) >= 0.3 and nxt5 is not None:
            ev("Depth imbalance (5 levels)", "|imb5| >= 0.3 (minute mean) -> next 5-min direction", "any", m, 1 if f["imb5"] > 0 else -1, f"min{1 if f['imb5'] > 0 else -1:+d}", day)
        if f["imb_book"] is not None:
            a = fm.get(m - 5)
            if a and a["imb_book"] is not None and abs(f["imb_book"] - a["imb_book"]) >= 0.05:
                d_ = f["imb_book"] - a["imb_book"]
                ev("Whole-book imbalance change (tbq/tsq)", "5-min change >= 0.05 -> next 5-min direction", "any", m, 1 if d_ > 0 else -1, f"min{1 if d_ > 0 else -1:+d}", day)
        # aggressor markout: did the aggressor win? (realized-spread logic)
        if f["vol"] > 0 and abs(f["delta"]) / f["vol"] >= 0.3 and f["vol"] >= 50:
            ev("Aggressor markout (realized-spread logic)", "minute delta ratio >= 30% on >= 50 lots -> next 1-min same direction", "any", m, 1 if f["delta"] > 0 else -1, f"min{1 if f['delta'] > 0 else -1:+d}", day)
            if nxt5 is not None:
                ev("Aggressor markout (realized-spread logic)", "same -> next 5-min same direction", "any", m, 1 if f["delta"] > 0 else -1, f"min{1 if f['delta'] > 0 else -1:+d}", day, {"h": 5})
        # sign persistence (Lillo-Farmer): share of same-sign seconds in the last 5 min
        secs = [sf[i]["sign"] for mm in range(m - 4, m + 1) for i in by.get(mm, []) if sf[i]["sign"]]
        if len(secs) >= 30:
            pos = sum(1 for x in secs if x > 0) / len(secs)
            if pos >= 0.7:
                ev("Sign persistence (Lillo-Farmer splitter)", ">=70% of trading seconds buyer-signed over 5 min -> continuation up", "any", m, 1, "min+1", day)
            if pos <= 0.3:
                ev("Sign persistence (Lillo-Farmer splitter)", ">=70% seller-signed over 5 min -> continuation down", "any", m, -1, "min-1", day)
        # change-point / metaorder: three consecutive minutes same-sign delta each >= typical |delta|
        td = typical(fm, m, "delta")
        tv = typical(fm, m, "vol")
        if tv and all(mm in fm for mm in (m - 2, m - 1)):
            ds = [fm[mm]["delta"] for mm in (m - 2, m - 1, m)]
            if all(x >= 0.3 * tv for x in ds):
                ev("Change-point in signed flow (metaorder start)", "3 consecutive minutes buying >= 30% of typical volume -> continuation up", "any", m, 1, "min+1", day)
            if all(x <= -0.3 * tv for x in ds):
                ev("Change-point in signed flow (metaorder start)", "3 consecutive minutes selling -> continuation down", "any", m, -1, "min-1", day)
        # Hawkes-style burst: trading seconds this minute >= 2x the day median -> next 5 min bigger move? (volatility, not direction)
        tt = typical(fm, m, "trades")
        if tt and nxt5 is not None and f["trades"] >= 1.8 * tt:
            DAILY.append(("burst", day, m, abs(nxt5)))
        elif tt and nxt5 is not None:
            DAILY.append(("noburst", day, m, abs(nxt5)))


# ----------------------------------------------------------------------------- extreme-minute reads (1-s book)

def reads_extreme(D, sf):
    day, spot, fm, piv, ext, fmb = D["day"], D["spot"], D["fm"], D["piv"], D["ext"], D["fmb"]
    by = minute_index(sf)
    cvd_at_pivot = {(pm, pk): fm[pm]["cvd"] for pm, pp, pk, cm in piv if pm in fm}
    leg_peak = {}
    peak, last_n = 0.0, 0
    for m in sorted(fm):
        n = sum(1 for p in piv if p[3] <= m)
        if n != last_n:
            peak, last_n = 0.0, n
        peak = max(peak, fm[m]["vol"])
        leg_peak[m] = peak
    dom = dom_absorption(D["bk"])
    reloads = defaultdict(lambda: {"bid": 0, "ask": 0})
    for r in sf:
        if r["reload"]:
            reloads[r["m"]][r["reload"]] += 1
    power = power_trades(sf)
    for m in sorted(fm):
        k = ext.get(m)
        if not k:
            continue
        f = fm[m]
        sgn = -1 if k == "H" else 1
        pop = "extH" if k == "H" else "extL"
        ev("BASE", "fresh extreme", k, m, sgn, pop, day)
        pv = prev_pivot(piv, m, k)
        beyond = False
        if pv:
            pm, pp = pv
            beyond = spot[m] >= pp if k == "H" else spot[m] <= pp
            pc = cvd_at_pivot.get((pm, k))
            if pc is not None and beyond:
                div = f["cvd"] < pc if k == "H" else f["cvd"] > pc
                if div:
                    ev("CVD divergence", "swing-to-swing: price beyond last swing, CVD not", k, m, sgn, pop, day)
                    if abs(f["delta"]) / max(f["vol"], 1) < 0.3:
                        ev("CVD divergence", "swing-to-swing + no hitting now", k, m, sgn, pop, day)
                else:
                    ev("CVD divergence", "CONTROL: price beyond last swing, CVD confirms", k, m, sgn, pop, day)
            # volume-normalised: CVD change per lot since the pivot against the extreme
            vol_since, _, _, _ = leg_stats(fm, pm, m)
            if pc is not None and beyond and vol_since > 0:
                r = (f["cvd"] - pc) / vol_since
                if (r <= -0.1) if k == "H" else (r >= 0.1):
                    ev("CVD divergence", "volume-normalised: (CVD now - CVD at swing)/volume since <= -0.1 against the extreme", k, m, sgn, pop, day)
            # pressure divergence
            v1, b1, s1, r1 = leg_stats(fm, m - 3, m)
            v0, b0, s0, r0 = leg_stats(fm, pm - 3, pm)
            if v1 > 0 and v0 > 0:
                p1 = (b1 / v1) if k == "H" else (s1 / v1)
                p0 = (b0 / v0) if k == "H" else (s0 / v0)
                if beyond and p1 < p0 - 0.10:
                    ev("Pressure divergence", "aggressor % (3 min) lower than at previous swing by >=10 pts", k, m, sgn, pop, day)
                if beyond and p1 < p0 - 0.20:
                    ev("Pressure divergence", "lower by >=20 pts", k, m, sgn, pop, day)
            # effort vs result across swings; healthy vs warning rotation
            lp = [p for p in piv if p[3] <= m]
            if len(lp) >= 3:
                (am, ap, ak, _), (bm, bp, bk_, _) = lp[-1], lp[-2]
                if ak != k and bk_ == k:
                    vc, _, _, rc = leg_stats(fm, am, m)
                    vp, _, _, rp = leg_stats(fm, bm, am)
                    if rc > 0 and rp > 0 and vc > 0 and vp > 0:
                        lam_c, lam_p = vc / rc, vp / rp
                        for mult in (1.5, 2.0):
                            if lam_c >= mult * lam_p:
                                ev("Effort vs result (swing)", f"this leg needs >={mult}x lots per point vs previous same-direction leg -> reversal", k, m, sgn, pop, day)
                        if lam_c <= lam_p / 1.5:
                            ev("Effort vs result (swing)", "CONTROL: this leg cheaper per point (<=1/1.5x)", k, m, sgn, pop, day)
                if len(lp) >= 4 and ak != k and bk_ == k:
                    # last pullback (bm->am) vs the one before (lp[-4] -> lp[-3]); shrinking counter-volume = healthy
                    cm_, cp, ck, _ = lp[-3]
                    dm_, dp, dk, _ = lp[-4]
                    if ck == k and dk != k:
                        vpull1, _, _, _ = leg_stats(fm, bm, am)
                        vpull0, _, _, _ = leg_stats(fm, dm_, cm_)
                        if vpull0 > 0 and vpull1 <= 0.6 * vpull0:
                            ev("Rotation health (Axia)", "last pullback volume <= 0.6x the previous pullback's -> continuation", k, m, -sgn, pop, day)
                        if vpull0 > 0 and vpull1 >= 1.5 * vpull0:
                            ev("Rotation health (Axia)", "last pullback volume >= 1.5x the previous pullback's -> reversal", k, m, sgn, pop, day)
            ve, vp_ = ext_price_vol(fm, m, k), ext_price_vol(fm, pm, k)
            if beyond and vp_ > 0:
                if ve >= 1.5 * vp_:
                    ev("Absorption divergence", "volume at the extreme price >=1.5x previous swing's -> reversal", k, m, sgn, pop, day)
                if ve <= vp_ / 1.5:
                    ev("Exhaustion divergence", "volume at the extreme price <=1/1.5x previous swing's -> reversal", k, m, sgn, pop, day)
                if f["vol"] <= fm[pm]["vol"] / 1.5:
                    ev("Exhaustion divergence", "extreme-minute total volume <=1/1.5x previous swing's -> reversal", k, m, sgn, pop, day)
            # lower-volume retest (VSA test / Wyckoff ST / Valtos 'seeing double'): at the previous swing price, not beyond
            if not beyond and abs(spot[m] - pp) <= 15 and fm[pm]["vol"] > 0 and f["vol"] <= 0.6 * fm[pm]["vol"]:
                ev("Lower-volume retest (VSA test / Wyckoff ST)", "retest of previous swing within 15 pts on <=0.6x its volume -> reversal", k, m, sgn, pop, day)
        # MTF delta at the extreme
        for W in (3, 5, 15):
            msW = [mm for mm in range(m - W + 1, m + 1) if mm in fm]
            if len(msW) < max(2, W // 2):
                continue
            d = sum(fm[mm]["delta"] for mm in msW)
            v = sum(fm[mm]["vol"] for mm in msW)
            if (d <= 0) if k == "H" else (d >= 0):
                ev("CVD divergence (MTF)", f"{W}-min delta against the extreme (<=0)", k, m, sgn, pop, day)
            if v > 0 and ((d / v <= -0.2) if k == "H" else (d / v >= 0.2)):
                ev("CVD divergence (MTF)", f"{W}-min delta ratio against the extreme (<=-0.2)", k, m, sgn, pop, day)
        # volume-clock delta: last 300 lots
        acc_v = acc_d = 0.0
        for mm in range(m, m - 30, -1):
            if mm in fm:
                acc_v += fm[mm]["vol"]
                acc_d += fm[mm]["delta"]
                if acc_v >= 300:
                    break
        if acc_v >= 300 and ((acc_d <= 0) if k == "H" else (acc_d >= 0)):
            ev("CVD divergence (volume clock)", "delta over the last 300 lots against the extreme", k, m, sgn, pop, day)
        # 1-min delta flips and delta reversal (Axia two-interval)
        prevf = fm.get(m - 1)
        if prevf:
            if (f["delta"] < 0 < prevf["delta"]) if k == "H" else (f["delta"] > 0 > prevf["delta"]):
                ev("Bar delta divergence (1-min)", "delta flips against the extreme at the extreme minute", k, m, sgn, pop, day)
            tv = typical(fm, m, "vol")
            if tv and ((prevf["delta"] <= -0.3 * tv and f["delta"] >= 0.3 * tv) if k == "L" else (prevf["delta"] >= 0.3 * tv and f["delta"] <= -0.3 * tv)):
                ev("Delta reversal (Axia 2-interval)", "hard minute with the extreme followed by a hard minute against it -> reversal", k, m, sgn, pop, day)
        if (f["c"] > f["o"] and f["delta"] < 0) if k == "H" else (f["c"] < f["o"] and f["delta"] > 0):
            ev("Bar delta divergence (1-min)", "extreme minute closes with the move but delta against it", k, m, sgn, pop, day)
        # tape speed / dwell / climax
        tt = typical(fm, m, "trades")
        tv = typical(fm, m, "vol")
        if tt:
            if f["trades"] >= 1.5 * tt:
                ev("Tape speed at extreme", "trading seconds >=1.5x day median (fast) -> reversal", k, m, sgn, pop, day)
            if f["trades"] <= 0.5 * tt:
                ev("Tape speed at extreme", "trading seconds <=0.5x day median (slow) -> reversal", k, m, sgn, pop, day)
        if tv:
            if f["vol"] >= 3 * tv:
                ev("Tape speed at extreme", "minute volume >=3x day median (climax minute) -> reversal", k, m, sgn, pop, day)
            if f["vol"] >= 3 * tv:
                ev("Tape speed at extreme", "CONTROL: climax minute -> continuation", k, m, -sgn, pop, day)
        idx = by.get(m, [])
        if idx:
            extp = max(sf[i]["ltp"] for i in idx) if k == "H" else min(sf[i]["ltp"] for i in idx)
            dwell = sum(1 for i in idx if abs(sf[i]["ltp"] - extp) <= 2)
            if dwell >= 40:
                ev("Dwell at the extreme price (Jigsaw oscillation)", ">=40 s of the extreme minute within 2 pts of the extreme -> breakout continuation", k, m, -sgn, pop, day)
        # lambda level: lots per point over the last 5 min vs day median
        v5, _, _, r5 = leg_stats(fm, m - 5, m)
        lam = (v5 / r5) if r5 > 0 else None
        lam_hist = []
        for mm in range(OPEN_MIN + 10, m - 5, 5):
            vv, _, _, rr = leg_stats(fm, mm - 5, mm)
            if rr > 0:
                lam_hist.append(vv / rr)
        if lam and len(lam_hist) >= 6:
            lmed = median(lam_hist)
            if lam >= 2 * lmed:
                ev("Kyle lambda level (lots per point, 5 min)", ">=2x day median at the extreme (price is expensive to move) -> reversal", k, m, sgn, pop, day)
            if lam <= 0.5 * lmed:
                ev("Kyle lambda level (lots per point, 5 min)", "<=0.5x day median (price moving on little volume) -> continuation", k, m, -sgn, pop, day)
        # delta vs futures OI
        a = fm.get(m - 10)
        if a and a["oi"] is not None and f["oi"] is not None:
            d10, o10 = f["cvd"] - a["cvd"], f["oi"] - a["oi"]
            if k == "H" and d10 > 0 and o10 < -0.0015 * f["oi"]:
                ev("Delta vs fut OI divergence", "10-min buying with fut OI falling (short covering) -> reversal", k, m, sgn, pop, day)
            if k == "L" and d10 < 0 and o10 < -0.0015 * f["oi"]:
                ev("Delta vs fut OI divergence", "10-min selling with fut OI falling (long liquidation) -> reversal", k, m, sgn, pop, day)
            if k == "H" and d10 > 0 and o10 > 0.0015 * f["oi"]:
                ev("Delta vs fut OI divergence", "buying with fut OI rising (new longs) -> continuation", k, m, -sgn, pop, day)
            if k == "L" and d10 < 0 and o10 > 0.0015 * f["oi"]:
                ev("Delta vs fut OI divergence", "selling with fut OI rising (new shorts) -> continuation", k, m, -sgn, pop, day)
        # cross-index
        if fmb:
            msb = [mm for mm in range(m - 4, m + 1) if mm in fmb]
            if len(msb) >= 3:
                db = sum(fmb[mm]["delta"] for mm in msb)
                dn = sum(fm[mm]["delta"] for mm in msb if mm in fm)
                if (dn > 0 and db < 0) if k == "H" else (dn < 0 and db > 0):
                    ev("Cross-index flow divergence", "NIFTY 5-min delta with the extreme, BANKNIFTY against -> reversal", k, m, sgn, pop, day)
                hb = max(fmb[mm]["h"] for mm in msb)
                h30 = max((fmb[mm]["h"] for mm in range(m - 29, m + 1) if mm in fmb), default=None)
                lb = min(fmb[mm]["l"] for mm in msb)
                l30 = min((fmb[mm]["l"] for mm in range(m - 29, m + 1) if mm in fmb), default=None)
                if k == "H" and h30 is not None and hb < h30 - 0.0005 * h30:
                    ev("Cross-index flow divergence", "NIFTY fresh high, BANKNIFTY below its 30-min high -> reversal", k, m, sgn, pop, day)
                if k == "L" and l30 is not None and lb > l30 + 0.0005 * l30:
                    ev("Cross-index flow divergence", "NIFTY fresh low, BANKNIFTY above its 30-min low -> reversal", k, m, sgn, pop, day)
        # DOM absorption, reloads (iceberg proxy), power trades, book stack, pulls
        side = "bid" if k == "L" else "ask"
        if any(dm in (m, m - 1, m - 2) and ds == side for dm, ds in dom):
            ev("DOM absorption at resting level", "best level absorbed >=2x its max displayed size (>=30 lots) without trading through, last 3 min -> reversal", k, m, sgn, pop, day)
        rl = sum(reloads[mm][side] for mm in (m, m - 1, m - 2))
        if rl >= 2:
            ev("Reload / iceberg proxy", ">=2 best-level reloads (depleted to <20%, refreshed to >80%) on the defending side in 3 min -> reversal", k, m, sgn, pop, day)
        if rl >= 4:
            ev("Reload / iceberg proxy", ">=4 reloads in 3 min -> reversal", k, m, sgn, pop, day)
        pt = [p for p in power if p[0] in (m, m - 1, m - 2)]
        if pt:
            ev("Power trades (Quantower/GoCharting)", ">= p99.5 volume in <=3 s at one price within 3 min of the extreme -> reversal", k, m, sgn, pop, day)
        aq, bq = (f["aq5"] or 0), (f["bq5"] or 0)
        if k == "H" and bq > 0 and aq >= 2 * bq:
            ev("Book stack at the extreme", "ask 5-level >= 2x bid at a high -> reversal", k, m, sgn, pop, day)
        if k == "L" and aq > 0 and bq >= 2 * aq:
            ev("Book stack at the extreme", "bid 5-level >= 2x ask at a low -> reversal", k, m, sgn, pop, day)
        pulls = f["ask_pull"] if k == "H" else f["bid_pull"]
        if pulls >= 2:
            ev("Depth pull (spoof) at the extreme", ">=2 best-level pulls on the extreme side in the minute -> continuation (vacuum)", k, m, -sgn, pop, day)
        # 1-min sweep
        tr = typical(fm, m, "vol")
        rng = f["h"] - f["l"]
        trng = median([fm[mm]["h"] - fm[mm]["l"] for mm in range(OPEN_MIN + 5, m) if mm in fm]) if m > OPEN_MIN + 15 else None
        if tr and trng and f["vol"] >= 3 * tr and rng >= 2 * trng:
            ev("Sweep (1-min)", "extreme minute: volume >=3x and range >=2x day median -> reversal", k, m, sgn, pop, day)
        # spread widening (Glosten-Milgrom adverse selection proxy)
        ts = typical(fm, m, "spread")
        if ts and f["spread"] and f["spread"] >= 1.5 * ts:
            ev("Spread widening at the extreme (adverse-selection proxy)", "minute mean spread >=1.5x day median -> reversal", k, m, sgn, pop, day)
    for dm, ds in dom:
        if dm in fm:
            ev("DOM absorption at resting level", "ANYWHERE: implied bounce from the absorbed side", "any", dm, 1 if ds == "bid" else -1, f"min{1 if ds == 'bid' else -1:+d}", day)
    for pm_, side_, lots in power:
        if pm_ in fm:
            ev("Power trades (Quantower/GoCharting)", "ANYWHERE: implied continuation in the aggressor's direction", "any", pm_, 1 if side_ == "buy" else -1, f"min{1 if side_ == 'buy' else -1:+d}", day)


def dom_absorption(bk):
    out = []
    lot = LOT[IDX]
    cur = {"bid": None, "ask": None}
    maxdisp = {"bid": 0, "ask": 0}
    traded = {"bid": 0.0, "ask": 0.0}
    prev = None
    for r in bk:
        if prev is not None:
            b, s = classify(prev, r)
            if r["ltp"] <= prev["bid"] + 1e-9 and cur["bid"] == prev["bid"]:
                traded["bid"] += s / lot
            if r["ltp"] >= prev["ask"] - 1e-9 and cur["ask"] == prev["ask"]:
                traded["ask"] += b / lot
        for side, px, disp in (("bid", r["bid"], r["bq1"]), ("ask", r["ask"], r["aq1"])):
            if cur[side] is None or px != cur[side]:
                if cur[side] is not None and traded[side] >= 30 and maxdisp[side] > 0 and traded[side] >= 2 * maxdisp[side] / lot:
                    moved_away = (px > cur[side]) if side == "bid" else (px < cur[side])
                    if moved_away:
                        out.append((r["m"], side))
                cur[side], maxdisp[side], traded[side] = px, disp, 0.0
            else:
                maxdisp[side] = max(maxdisp[side], disp)
        prev = r
    return out


def power_trades(sf):
    """(minute, side, lots): >= p99.5 of 3-second volume so far today, at one price (within 0.5 pt)."""
    out = []
    hist = []
    for i in range(2, len(sf)):
        win = sf[i - 2:i + 1]
        v = sum(r["v"] for r in win)
        if v <= 0:
            continue
        same = max(r["ltp"] for r in win) - min(r["ltp"] for r in win) <= 0.5
        if len(hist) >= 500 and same:
            thr = sorted(hist)[int(0.995 * len(hist))]
            if v >= thr:
                d = sum(r["d"] for r in win)
                out.append((sf[i]["m"], "buy" if d > 0 else "sell", v))
        hist.append(v)
    return out


# ----------------------------------------------------------------------------- bar-level reads (Upstox 5-min footprints)

def diag_stack(lad, k, n, side):
    ps = sorted(lad)
    runs, cur = [], []
    for i, p in enumerate(ps):
        ok = False
        if side == "buy" and i > 0:
            b, s = lad[p][0], lad[ps[i - 1]][1]
            ok = b >= 3 and b >= k * max(s, 1.0)
        if side == "sell" and i < len(ps) - 1:
            s, b = lad[p][1], lad[ps[i + 1]][0]
            ok = s >= 3 and s >= k * max(b, 1.0)
        if ok:
            cur.append(p)
        else:
            if len(cur) >= n:
                runs.append(cur)
            cur = []
    if len(cur) >= n:
        runs.append(cur)
    return runs


def profile_levels(prof, method):
    if len(prof) < 10:
        return [], []
    ps = sorted(prof)
    v = [prof[p] for p in ps]
    if method == "local":
        sm = [sum(v[max(0, i - 2):i + 3]) / len(v[max(0, i - 2):i + 3]) for i in range(len(v))]
        return ([ps[i] for i in range(2, len(ps) - 2) if sm[i] >= max(sm[i - 2:i + 3]) and sm[i] > 0],
                [ps[i] for i in range(2, len(ps) - 2) if sm[i] <= min(sm[i - 2:i + 3])])
    if method == "q":
        s = sorted(v)
        hi, lo = s[int(0.8 * len(s))], s[int(0.2 * len(s))]
        return [p for p in ps if prof[p] >= hi], [p for p in ps if prof[p] <= lo]
    if method == "n":
        return ([ps[i] for i in range(1, len(ps) - 1) if v[i] >= 2 * max(v[i - 1], v[i + 1], 1)],
                [ps[i] for i in range(1, len(ps) - 1) if v[i] * 2 <= min(v[i - 1], v[i + 1])])
    return [], []


def value_area(prof, frac=0.70):
    if not prof:
        return None
    tot = sum(prof.values())
    poc = max(prof, key=lambda p: prof[p])
    ps = sorted(prof)
    i = ps.index(poc)
    lo = hi = i
    acc = prof[poc]
    while acc < frac * tot and (lo > 0 or hi < len(ps) - 1):
        up = prof[ps[hi + 1]] if hi < len(ps) - 1 else -1
        dn = prof[ps[lo - 1]] if lo > 0 else -1
        if up >= dn:
            hi += 1
            acc += up
        else:
            lo -= 1
            acc += dn
    return {"poc": poc, "vah": ps[hi], "val": ps[lo]}


def reads_bars(D, prior):
    day, spot, fm, ux = D["day"], D["spot"], D["fm"], D["ux"]
    prof = {}
    bar_cvd = 0.0
    hh_hist, ll_hist = [], []
    ib = {"h": None, "l": None}
    orb = {"h": None, "l": None}
    vwap_pv = vwap_v = 0.0
    sq = []                       # (price, vol) for VWAP sigma
    poc_hist = []
    outside = {"above": 0, "below": 0}
    hl_run = 0                    # one-timeframing: consecutive bars with higher lows (+) / lower highs (-)
    delta_run = []
    imb_hist = {}                 # price -> last bar index with a same-side imbalance (imbalance reload)
    single_prints = []            # (bar index, price rows) for revisit rate
    opened_outside = None
    for i, b in enumerate(ux):
        m0 = b["m"]
        mc = m0 + 5
        if mc not in spot:
            continue
        vols = [x["vol"] for x in ux[:i] if x.get("vol")]
        rngs = [x["h"] - x["l"] for x in ux[:i]]
        tv = median(vols) if len(vols) >= 6 else None
        trg = median(rngs) if len(rngs) >= 6 else None
        prev6h = max((x["h"] for x in ux[max(0, i - 6):i]), default=None)
        prev6l = min((x["l"] for x in ux[max(0, i - 6):i]), default=None)
        newH = prev6h is not None and b["h"] > prev6h
        newL = prev6l is not None and b["l"] < prev6l
        lad = b["lad"]
        ps = sorted(lad)
        bar_cvd += b["delta"] or 0.0
        dl = b["delta"] or 0.0
        up, dn = b["c"] > b["o"], b["c"] < b["o"]
        rng = b["h"] - b["l"]
        pos = (b["c"] - b["l"]) / rng if rng > 0 else 0.5
        for imp in (1, -1):
            ev("BASE", "every bar close", "any", mc, imp, f"bar{imp:+d}", day)
        if newH:
            ev("BASE", "bar made new 30-min high", "H", mc, -1, "barH", day)
        if newL:
            ev("BASE", "bar made new 30-min low", "L", mc, 1, "barL", day)
        # --- bar delta divergence
        if up and dl < 0:
            ev("Bar delta divergence (5-min)", "up-close bar with negative delta -> down", "any", mc, -1, "bar-1", day)
        if dn and dl > 0:
            ev("Bar delta divergence (5-min)", "down-close bar with positive delta -> up", "any", mc, 1, "bar+1", day)
        if newH and dl < 0:
            ev("Bar delta divergence (5-min)", "new-high bar with negative delta -> reversal", "H", mc, -1, "barH", day)
        if newL and dl > 0:
            ev("Bar delta divergence (5-min)", "new-low bar with positive delta -> reversal", "L", mc, 1, "barL", day)
        if i > 0:
            pd = ux[i - 1]["delta"] or 0
            if newH and dl < 0 < pd:
                ev("Bar delta divergence (5-min)", "delta flip: new-high bar negative after a positive bar -> reversal", "H", mc, -1, "barH", day)
            if newL and dl > 0 > pd:
                ev("Bar delta divergence (5-min)", "delta flip: new-low bar positive after a negative bar -> reversal", "L", mc, 1, "barL", day)
        # delta since the bar's high/low (Sierra pullback delta / NT Delta SH) from the 1-min stream
        mins = [fm[mm] for mm in range(m0, m0 + 5) if mm in fm]
        if mins and (newH or newL):
            if newH:
                ih = max(range(len(mins)), key=lambda j: mins[j]["h"])
                dsh = sum(x["delta"] for x in mins[ih + 1:])
                if dsh <= -0.3 * sum(x["vol"] for x in mins[ih + 1:]) and sum(x["vol"] for x in mins[ih + 1:]) >= 30:
                    ev("Delta since bar high/low (pullback delta)", "new-high bar: selling >=30% of volume after the high within the bar -> reversal", "H", mc, -1, "barH", day)
            if newL:
                il = min(range(len(mins)), key=lambda j: mins[j]["l"])
                dsl = sum(x["delta"] for x in mins[il + 1:])
                if dsl >= 0.3 * sum(x["vol"] for x in mins[il + 1:]) and sum(x["vol"] for x in mins[il + 1:]) >= 30:
                    ev("Delta since bar high/low (pullback delta)", "new-low bar: buying >=30% after the low within the bar -> reversal", "L", mc, 1, "barL", day)
        # --- bar CVD divergence across successive new highs / lows
        if newH:
            if hh_hist:
                _, ph, pdl, pcvd = hh_hist[-1]
                if dl < pdl:
                    ev("CVD divergence (5-min bars)", "higher high, lower bar delta than previous new-high bar -> reversal", "H", mc, -1, "barH", day)
                if bar_cvd < pcvd:
                    ev("CVD divergence (5-min bars)", "higher high, bar-CVD below previous new-high bar's -> reversal", "H", mc, -1, "barH", day)
                if dl >= pdl and bar_cvd >= pcvd:
                    ev("CVD divergence (5-min bars)", "CONTROL: higher high with higher delta and CVD", "H", mc, -1, "barH", day)
            hh_hist.append((i, b["h"], dl, bar_cvd))
        if newL:
            if ll_hist:
                _, pl, pdl, pcvd = ll_hist[-1]
                if dl > pdl:
                    ev("CVD divergence (5-min bars)", "lower low, higher bar delta than previous new-low bar -> reversal", "L", mc, 1, "barL", day)
                if bar_cvd > pcvd:
                    ev("CVD divergence (5-min bars)", "lower low, bar-CVD above previous new-low bar's -> reversal", "L", mc, 1, "barL", day)
            ll_hist.append((i, b["l"], dl, bar_cvd))
        # --- delta surge / stack (Valtos): three bars of growing same-sign delta -> continuation
        delta_run.append(dl)
        if len(delta_run) >= 3:
            a3, b3, c3 = delta_run[-3:]
            if 0 < a3 < b3 < c3:
                ev("Delta surge (3 bars, Valtos)", "three bars of growing positive delta -> continuation up", "any", mc, 1, "bar+1", day)
            if 0 > a3 > b3 > c3:
                ev("Delta surge (3 bars, Valtos)", "three bars of growing negative delta -> continuation down", "any", mc, -1, "bar-1", day)
        # --- delta tail / absorption bar (Valtos): big delta, small range
        if tv and trg and b.get("vol"):
            if abs(dl) >= 0.5 * tv and rng <= 0.6 * trg and b["vol"] >= tv:
                ev("Delta tail / absorption bar (Valtos)", "|delta| >= 50% of median volume in a <=0.6x-range bar -> reversal against the delta", "any", mc, -1 if dl > 0 else 1, f"bar{-1 if dl > 0 else 1:+d}", day)
        # --- stacked imbalances
        if len(ps) >= 4:
            top2, bot2 = set(ps[-2:]), set(ps[:2])
            for k in (2, 3, 4):
                for n in (2, 3, 4):
                    for side_ in ("buy", "sell"):
                        runs = diag_stack(lad, k, n, side_)
                        if not runs:
                            continue
                        imp = 1 if side_ == "buy" else -1
                        at_top = any(set(r) & top2 for r in runs)
                        at_bot = any(set(r) & bot2 for r in runs)
                        ev("Stacked imbalance", f"{side_} stack {k}x n>={n} anywhere -> continuation", "any", mc, imp, f"bar{imp:+d}", day)
                        if side_ == "buy" and at_top and newH:
                            ev("Stacked imbalance", f"buy stack {k}x n>={n} at the TOP of a new-high bar -> continuation", "H", mc, 1, "barH", day)
                        if side_ == "sell" and at_top and newH:
                            ev("Stacked imbalance", f"sell stack {k}x n>={n} at the TOP of a new-high bar -> reversal", "H", mc, -1, "barH", day)
                        if side_ == "sell" and at_bot and newL:
                            ev("Stacked imbalance", f"sell stack {k}x n>={n} at the BOTTOM of a new-low bar -> continuation", "L", mc, -1, "barL", day)
                        if side_ == "buy" and at_bot and newL:
                            ev("Stacked imbalance", f"buy stack {k}x n>={n} at the BOTTOM of a new-low bar -> reversal", "L", mc, 1, "barL", day)
            # inverse imbalance / imbalance reversal at the extreme (trapped): buy imbalances in the top rows, close lower
            if any(set(r) & top2 for r in diag_stack(lad, 3, 1, "buy")) and pos <= 0.33:
                ev("Inverse imbalance at the extreme (trapped, Valtos/Dale)", "buy imbalance (3x) in the top 2 rows, bar closes in bottom third -> reversal down", "any", mc, -1, "bar-1", day)
            if any(set(r) & bot2 for r in diag_stack(lad, 3, 1, "sell")) and pos >= 0.67:
                ev("Inverse imbalance at the extreme (trapped, Valtos/Dale)", "sell imbalance (3x) in the bottom 2 rows, bar closes in top third -> reversal up", "any", mc, 1, "bar+1", day)
            # imbalance reload (Valtos): same-side imbalance at the same price in consecutive bars
            for side_ in ("buy", "sell"):
                for r in diag_stack(lad, 3, 1, side_):
                    for p in r:
                        if imb_hist.get((p, side_)) == i - 1:
                            ev("Imbalance reload (Valtos)", f"{side_} imbalance at the same price in consecutive bars -> continuation", "any", mc, 1 if side_ == "buy" else -1, f"bar{1 if side_ == 'buy' else -1:+d}", day)
                            break
                    for p in r:
                        imb_hist[(p, side_)] = i
            if i > 0:
                plad = ux[i - 1]["lad"]
                pps = sorted(plad)
                if len(pps) >= 4:
                    ptop, pbot = set(pps[-2:]), set(pps[:2])
                    if any(set(r) & ptop for r in diag_stack(plad, 3, 3, "buy")) and b["h"] <= ux[i - 1]["h"]:
                        ev("Stacked imbalance", "buy stack 3x n>=3 at previous bar's top FAILED to extend -> reversal", "H", mc, -1, "bar-1", day)
                    if any(set(r) & pbot for r in diag_stack(plad, 3, 3, "sell")) and b["l"] >= ux[i - 1]["l"]:
                        ev("Stacked imbalance", "sell stack 3x n>=3 at previous bar's bottom FAILED to extend -> reversal", "L", mc, 1, "bar+1", day)
        # --- trapped traders by volume share at the extreme
        if ps and b.get("vol"):
            tot = sum(v[0] + v[1] for v in lad.values())
            topv = sum(lad[p][0] + lad[p][1] for p in ps[-2:])
            botv = sum(lad[p][0] + lad[p][1] for p in ps[:2])
            for frac in (0.20, 0.30):
                if tot > 0 and rng > 0:
                    if topv / tot >= frac and pos <= 0.33:
                        ev("Trapped traders", f">= {int(frac*100)}% of bar volume in top 2 rows, close in bottom third -> reversal down", "any", mc, -1, "bar-1", day)
                    if botv / tot >= frac and pos >= 0.67:
                        ev("Trapped traders", f">= {int(frac*100)}% of bar volume in bottom 2 rows, close in top third -> reversal up", "any", mc, 1, "bar+1", day)
            # extreme POC (Valtos stopping volume): the bar's max-volume row is in its top/bottom 2 rows
            poc_row = max(ps, key=lambda p: lad[p][0] + lad[p][1])
            if newH and poc_row in ps[-2:]:
                ev("Extreme POC (Valtos / stopping volume)", "new-high bar whose POC sits in its top 2 rows -> reversal", "H", mc, -1, "barH", day)
            if newL and poc_row in ps[:2]:
                ev("Extreme POC (Valtos / stopping volume)", "new-low bar whose POC sits in its bottom 2 rows -> reversal", "L", mc, 1, "barL", day)
            # tails / excess vs poor high-low; thin prints (vacuum)
            if newH:
                tail = len(ps) >= 4 and all(lad[p][0] + lad[p][1] <= 2 for p in ps[-3:])
                tb, ts = lad[ps[-1]]
                poor = min(tb, ts) > 0
                revisit = any(x["h"] >= b["h"] for x in ux[i + 1:i + 7])
                if tail:
                    ev("Excess / tail (Dalton)", "new-high bar: top 3 rows <=2 lots each (buying tail rejected) -> reversal", "H", mc, -1, "barH", day, {"revisit": revisit})
                ev("Unfinished auction", "poor high (both sides printed at the top row) -> revisit/continuation", "H", mc, 1, "barH", day, {"revisit": revisit}) if poor else \
                    ev("Unfinished auction", "finished high (one side zero at the top row) -> reversal", "H", mc, -1, "barH", day, {"revisit": revisit})
            if newL:
                tail = len(ps) >= 4 and all(lad[p][0] + lad[p][1] <= 2 for p in ps[:3])
                tb, ts = lad[ps[0]]
                poor = min(tb, ts) > 0
                revisit = any(x["l"] <= b["l"] for x in ux[i + 1:i + 7])
                if tail:
                    ev("Excess / tail (Dalton)", "new-low bar: bottom 3 rows <=2 lots each (selling tail rejected) -> reversal", "L", mc, 1, "barL", day, {"revisit": revisit})
                ev("Unfinished auction", "poor low (both sides printed at the bottom row) -> revisit/continuation", "L", mc, -1, "barL", day, {"revisit": revisit}) if poor else \
                    ev("Unfinished auction", "finished low (one side zero at the bottom row) -> reversal", "L", mc, 1, "barL", day, {"revisit": revisit})
            thin_rows = [p for p in ps[1:-1] if lad[p][0] + lad[p][1] <= 1]
            if len(thin_rows) >= 3 and rng > 0 and (trg is None or rng >= 1.5 * trg):
                ev("Thin prints / vacuum (Valtos zero prints)", ">=3 interior rows with <=1 lot in a >=1.5x-range bar -> continuation of the bar's direction", "any", mc, 1 if up else -1, f"bar{1 if up else -1:+d}", day)
                single_prints.append((i, b["h"] if up else b["l"], up))
        # --- VSA / Wyckoff
        if tv and trg and b.get("vol") is not None:
            if up and b["vol"] <= 0.5 * tv and rng <= 0.6 * trg:
                ev("VSA", "no demand: up bar, volume <=0.5x, range <=0.6x median -> down", "any", mc, -1, "bar-1", day)
            if dn and b["vol"] <= 0.5 * tv and rng <= 0.6 * trg:
                ev("VSA", "no supply: down bar, volume <=0.5x, range <=0.6x median -> up", "any", mc, 1, "bar+1", day)
            if dn and b["vol"] >= 2 * tv and pos >= 0.5:
                ev("VSA", "stopping volume: down bar, volume >=2x, close upper half -> up", "any", mc, 1, "bar+1", day)
            if up and b["vol"] >= 2 * tv and pos <= 0.5:
                ev("VSA", "buying climax (weak close): up bar, volume >=2x, close lower half -> down", "any", mc, -1, "bar-1", day)
            if newH and b["vol"] >= 2.5 * tv and rng >= 1.5 * trg:
                ev("VSA", "climax: new-high bar, volume >=2.5x, range >=1.5x -> reversal", "H", mc, -1, "barH", day)
            if newL and b["vol"] >= 2.5 * tv and rng >= 1.5 * trg:
                ev("VSA", "climax: new-low bar, volume >=2.5x, range >=1.5x -> reversal", "L", mc, 1, "barL", day)
            if newH and pos <= 0.33 and b["vol"] >= 1.5 * tv:
                ev("VSA", "upthrust: new-high bar closes in bottom third on volume >=1.5x -> reversal", "H", mc, -1, "barH", day)
            if newL and pos >= 0.67 and b["vol"] >= 1.5 * tv:
                ev("VSA", "spring: new-low bar closes in top third on volume >=1.5x -> reversal", "L", mc, 1, "barL", day)
            if up and b["vol"] >= 1.5 * tv and rng <= 0.6 * trg and pos <= 0.6:
                ev("VSA", "end of rising market: narrow up bar on >=1.5x volume, mid close -> down", "any", mc, -1, "bar-1", day)
            if dn and b["vol"] >= 1.5 * tv and rng <= 0.6 * trg and pos >= 0.4:
                ev("VSA", "bag holding: narrow down bar on >=1.5x volume, mid close -> up", "any", mc, 1, "bar+1", day)
        # --- sweeps
        if prev6h is not None and b["h"] > prev6h:
            ev("Sweep", "sweep of prior 30-min high, close back below -> failed sweep, reversal" if b["c"] < prev6h else "sweep of prior 30-min high, close above -> continuation", "H", mc, -1 if b["c"] < prev6h else 1, "barH", day)
        if prev6l is not None and b["l"] < prev6l:
            ev("Sweep", "sweep of prior 30-min low, close back above -> failed sweep, reversal" if b["c"] > prev6l else "sweep of prior 30-min low, close below -> continuation", "L", mc, 1 if b["c"] > prev6l else -1, "barL", day)
        # --- one-timeframing
        if i > 0:
            if b["l"] >= ux[i - 1]["l"]:
                hl_run = hl_run + 1 if hl_run >= 0 else 1
            elif b["h"] <= ux[i - 1]["h"]:
                hl_run = hl_run - 1 if hl_run <= 0 else -1
            else:
                hl_run = 0
            if hl_run == 4:
                ev("One-timeframing (Dalton)", "4 consecutive bars holding higher lows -> continuation up", "any", mc, 1, "bar+1", day)
            if hl_run == -4:
                ev("One-timeframing (Dalton)", "4 consecutive bars holding lower highs -> continuation down", "any", mc, -1, "bar-1", day)
            if i > 1 and hl_run == 0:
                ev("One-timeframing (Dalton)", "sequence broken (bar traded through the prior bar's holding extreme) -> reversal of the prior sequence", "any", mc, 0, "bar+1", day) if False else None
        # --- big volume at price at the extreme row
        allrows = [v[0] + v[1] for x in ux[:i] for v in x["lad"].values()]
        if len(allrows) >= 200 and ps:
            thr99 = sorted(allrows)[int(0.99 * len(allrows))]
            if newH and lad[ps[-1]][0] + lad[ps[-1]][1] >= thr99:
                hv, lv = profile_levels(prof, "local")
                where = "HVN" if any(abs(ps[-1] - h) <= BUCKET for h in hv) else "LVN" if any(abs(ps[-1] - l) <= BUCKET for l in lv) else "other"
                ev("Big volume at price", f"big (>=p99) at the top row of a new-high bar ({where}) -> reversal", "H", mc, -1, "barH", day)
            if newL and lad[ps[0]][0] + lad[ps[0]][1] >= thr99:
                hv, lv = profile_levels(prof, "local")
                where = "HVN" if any(abs(ps[0] - h) <= BUCKET for h in hv) else "LVN" if any(abs(ps[0] - l) <= BUCKET for l in lv) else "other"
                ev("Big volume at price", f"big (>=p99) at the bottom row of a new-low bar ({where}) -> reversal", "L", mc, 1, "barL", day)
        # --- prior value area: initiative/responsive, acceptance/rejection, 80% rule
        if prior and prior.get("va"):
            va = prior["va"]
            if i == 0:
                opened_outside = "above" if b["o"] > va["vah"] else "below" if b["o"] < va["val"] else None
            if b["c"] > va["vah"]:
                outside["above"] += 1
                outside["below"] = 0
                if dl > 0:
                    ev("Initiative vs responsive", "close above prior VAH with positive delta (initiative buying) -> up", "any", mc, 1, "bar+1", day)
                if outside["above"] == 2:
                    ev("Value area acceptance", "2 consecutive closes above prior VAH -> acceptance, up", "any", mc, 1, "bar+1", day)
            elif b["c"] < va["val"]:
                outside["below"] += 1
                outside["above"] = 0
                if dl < 0:
                    ev("Initiative vs responsive", "close below prior VAL with negative delta (initiative selling) -> down", "any", mc, -1, "bar-1", day)
                if outside["below"] == 2:
                    ev("Value area acceptance", "2 consecutive closes below prior VAL -> acceptance, down", "any", mc, -1, "bar-1", day)
            else:
                if outside["above"] >= 1:
                    ev("Value area acceptance", "back inside after >=1 close above VAH -> rejection, expect POC", "any", mc, -1 if b["c"] > va["poc"] else 1, f"bar{-1 if b['c'] > va['poc'] else 1:+d}", day)
                if outside["below"] >= 1:
                    ev("Value area acceptance", "back inside after >=1 close below VAL -> rejection, expect POC", "any", mc, 1 if b["c"] < va["poc"] else -1, f"bar{1 if b['c'] < va['poc'] else -1:+d}", day)
                outside["above"] = outside["below"] = 0
                # 80% rule: opened outside, now 2 consecutive 30-min periods (6 bars apart) inside -> traverse to the far edge by close
                if opened_outside and i >= 12 and all(va["val"] <= x["c"] <= va["vah"] for x in ux[i - 11:i + 1]) and not D.get("rule80"):
                    D["rule80"] = True
                    far = va["val"] if opened_outside == "above" else va["vah"]
                    hit = any((x["l"] <= far) if opened_outside == "above" else (x["h"] >= far) for x in ux[i + 1:])
                    DAILY.append(("rule80", day, mc, hit))
                    ev("80% rule (Dalton)", "open outside prior VA, 2x30 min accepted inside -> traverse to the far VA edge (implied direction)", "any", mc, -1 if opened_outside == "above" else 1, f"bar{-1 if opened_outside == 'above' else 1:+d}", day)
        # --- profile so far (updated AFTER use), POC migration, IB, ORB, VWAP, levels
        for p, (bb, ss) in lad.items():
            prof[p] = prof.get(p, 0.0) + bb + ss
        if b.get("vol"):
            tp = (b["h"] + b["l"] + b["c"]) / 3
            vwap_pv += b["vol"] * tp
            vwap_v += b["vol"]
            sq.append((tp, b["vol"]))
        if m0 < OPEN_MIN + 60:
            ib["h"] = max(ib["h"] or -1e9, b["h"])
            ib["l"] = min(ib["l"] or 1e9, b["l"])
        if m0 < OPEN_MIN + 15:
            orb["h"] = max(orb["h"] or -1e9, b["h"])
            orb["l"] = min(orb["l"] or 1e9, b["l"])
        vaN = value_area(prof)
        vwap = (vwap_pv / vwap_v) if vwap_v else None
        sig = None
        if vwap and len(sq) >= 6:
            w = sum(v for _, v in sq)
            sig = math.sqrt(sum(v * (p - vwap) ** 2 for p, v in sq) / w) if w else None
        if vaN:
            poc_hist.append((mc, vaN["poc"]))
            if len(poc_hist) >= 7 and m0 >= OPEN_MIN + 60:
                old = poc_hist[-7][1]
                if vaN["poc"] > old + 2 * BUCKET:
                    ev("POC migration", "day POC moved up vs 30 min ago -> continuation up", "any", mc, 1, "bar+1", day)
                if vaN["poc"] < old - 2 * BUCKET:
                    ev("POC migration", "day POC moved down vs 30 min ago -> continuation down", "any", mc, -1, "bar-1", day)
        D.setdefault("levels", {})[mc] = {
            "hv_local": profile_levels(prof, "local")[0], "lv_local": profile_levels(prof, "local")[1],
            "hv_q": profile_levels(prof, "q")[0], "lv_q": profile_levels(prof, "q")[1],
            "hv_n": profile_levels(prof, "n")[0], "lv_n": profile_levels(prof, "n")[1],
            "vwap": vwap, "vwap_sig": sig, "poc": vaN["poc"] if vaN else None,
            "ib": dict(ib) if m0 >= OPEN_MIN + 60 else None, "orb": dict(orb) if m0 >= OPEN_MIN + 15 else None,
        }
        for name, box, after in (("Initial balance (60 min)", ib, OPEN_MIN + 60), ("Opening range (15 min)", orb, OPEN_MIN + 15)):
            if m0 >= after and box["h"] is not None and not D.get(name + "_done"):
                if b["c"] > box["h"]:
                    ev(name, "first close above the range -> continuation up", "any", mc, 1, "bar+1", day)
                    D[name + "_done"] = True
                elif b["c"] < box["l"]:
                    ev(name, "first close below the range -> continuation down", "any", mc, -1, "bar-1", day)
                    D[name + "_done"] = True
    # single-print revisit rate (descriptive) and day-level facts
    for i, px, up_ in single_prints:
        later = ux[i + 1:i + 13]
        DAILY.append(("single_revisit", day, i, any((x["l"] <= px) if up_ else (x["h"] >= px) for x in later)))
    if ux and ib["h"] is not None:
        dayrange = max(x["h"] for x in ux) - min(x["l"] for x in ux)
        DAILY.append(("ib_ext", day, ib["h"] - ib["l"], dayrange))
        # last-30-min momentum (Baltussen): sign of 09:15-15:00 return vs 15:00-15:25 return
        c1500 = next((x["c"] for x in ux if x["m"] >= 15 * 60), None)
        if c1500 is not None:
            DAILY.append(("last30", day, c1500 - ux[0]["o"], ux[-1]["c"] - c1500))
        if prior and prior.get("pdc"):
            gap = ux[0]["o"] - prior["pdc"]
            first30 = next((x["c"] for x in ux if x["m"] >= OPEN_MIN + 30), ux[-1]["c"]) - ux[0]["o"]
            DAILY.append(("gap_counter", day, gap, first30))
    vaF = value_area(prof)
    return {"va": vaF, "pdh": max(x["h"] for x in ux) if ux else None, "pdl": min(x["l"] for x in ux) if ux else None,
            "pdc": ux[-1]["c"] if ux else None, "prof": prof}


# ----------------------------------------------------------------------------- level touches

def reads_levels(D, prior, naked_pocs):
    day, spot, fm, ch = D["day"], D["spot"], D["fm"], D["ch"]
    lv = D.get("levels", {})
    last_state = {}
    tol, far = 6.0, 15.0
    cur_levels = None
    wall_cache = {}
    for m in sorted(fm):
        f = fm[m]
        px = f["c"]
        keys = [k for k in lv if k <= m]
        if keys:
            cur_levels = lv[max(keys)]
        cands = []
        if cur_levels:
            for meth in ("local", "q", "n"):
                cands += [(f"HVN ({meth})", p, "bounce") for p in cur_levels["hv_" + meth]]
                cands += [(f"LVN ({meth})", p, "through") for p in cur_levels["lv_" + meth]]
            if cur_levels["vwap"]:
                cands.append(("VWAP", cur_levels["vwap"], "bounce"))
                if cur_levels["vwap_sig"]:
                    cands += [("VWAP +/-1 sigma band", cur_levels["vwap"] + cur_levels["vwap_sig"], "bounce"),
                              ("VWAP +/-1 sigma band", cur_levels["vwap"] - cur_levels["vwap_sig"], "bounce"),
                              ("VWAP +/-2 sigma band", cur_levels["vwap"] + 2 * cur_levels["vwap_sig"], "bounce"),
                              ("VWAP +/-2 sigma band", cur_levels["vwap"] - 2 * cur_levels["vwap_sig"], "bounce")]
            if cur_levels["poc"]:
                cands.append(("Day POC", cur_levels["poc"], "bounce"))
            if cur_levels["ib"]:
                cands += [("IB high/low", cur_levels["ib"]["h"], "bounce"), ("IB high/low", cur_levels["ib"]["l"], "bounce")]
        if prior:
            for nm in ("pdh", "pdl", "pdc"):
                if prior.get(nm):
                    cands.append((nm.upper(), prior[nm], "bounce"))
            if prior.get("va"):
                cands += [("Prior VAH/VAL", prior["va"]["vah"], "bounce"), ("Prior VAH/VAL", prior["va"]["val"], "bounce"), ("Prior POC", prior["va"]["poc"], "bounce")]
        for p in naked_pocs:
            cands.append(("Naked prior POC", p, "bounce"))
        # round numbers (futures) and OI walls (spot strikes, compared on spot)
        base100 = round(px / 100) * 100
        cands.append(("Round 100 (futures)", base100, "bounce"))
        if m % 5 == 0 and m in spot:
            w = oi_walls(ch, m)
            wall_cache = {"ce": w["ce"]["k"] if w.get("ce") else None, "pe": w["pe"]["k"] if w.get("pe") else None}
        for cls, L, kind in cands:
            if L is None:
                continue
            d = px - L
            key = (cls, round(L, 1))
            st = last_state.get(key, "far")
            if abs(d) > far:
                last_state[key] = "far_above" if d > 0 else "far_below"
                continue
            if abs(d) <= tol and st in ("far_above", "far_below"):
                frm = "above" if st == "far_above" else "below"
                imp_b = 1 if frm == "above" else -1
                imp = imp_b if kind == "bounce" else -imp_b
                ev("BASE", f"fresh touch of {cls} from {frm}", frm, m, imp_b, f"touch:{cls}", day)
                ev(f"Level: {cls}", f"fresh touch from {frm} -> {'bounce' if kind == 'bounce' else 'traverse'}", frm, m, imp, f"touch:{cls}", day)
                hitting_into = (f["delta"] <= -0.3 * f["vol"]) if frm == "above" else (f["delta"] >= 0.3 * f["vol"])
                if f["vol"] > 0 and hitting_into:
                    ev(f"Level: {cls}", f"touch from {frm} WITH aggressors hitting into it -> bounce (absorption at the level)", frm, m, imp_b, f"touch:{cls}", day)
                last_state[key] = "touched"
        # OI walls on spot
        if m in spot and wall_cache:
            S = spot[m]
            for side, k in wall_cache.items():
                if k is None:
                    continue
                d = S - k
                key = ("OI wall " + side, k)
                st = last_state.get(key, "far")
                if abs(d) > 25:
                    last_state[key] = "far_above" if d > 0 else "far_below"
                    continue
                if abs(d) <= 10 and st in ("far_above", "far_below"):
                    frm = "above" if st == "far_above" else "below"
                    imp_b = 1 if frm == "above" else -1
                    ev("BASE", f"fresh touch of OI wall ({side}) from {frm}", frm, m, imp_b, f"touch:OI wall ({side})", day)
                    ev(f"Level: OI wall ({side})", f"spot touches the biggest-OI strike from {frm} -> bounce", frm, m, imp_b, f"touch:OI wall ({side})", day)
                    hitting_into = (f["delta"] <= -0.3 * f["vol"]) if frm == "above" else (f["delta"] >= 0.3 * f["vol"])
                    if f["vol"] > 0 and hitting_into:
                        ev(f"Level: OI wall ({side})", f"touch from {frm} WITH aggressors hitting into it -> bounce", frm, m, imp_b, f"touch:OI wall ({side})", day)
                    last_state[key] = "touched"


# ----------------------------------------------------------------------------- scoring

def stat(outs, hi):
    xs = [o[hi] for o in outs if o[hi] is not None]
    if not xs:
        return None, None, 0
    n = len(xs)
    return statistics.median(xs), sum(1 for x in xs if x > 0) / n, n


CANON = {"extH": -1, "extL": 1, "barH": -1, "barL": 1, "bar+1": 1, "bar-1": -1, "min+1": 1, "min-1": -1}


def canonical(e):
    """The base population's implied direction for this event's side: the base at extremes is REVERSAL, at level
    touches BOUNCE. A read that implies the opposite (continuation / traverse) must be judged against 1 - base."""
    if e["pop"] in CANON:
        return CANON[e["pop"]]
    return 1 if e["side"] == "above" else -1 if e["side"] == "below" else e["imp"]


def score(groups, spot_by_day):
    rows = defaultdict(lambda: defaultdict(list))
    base = defaultdict(lambda: defaultdict(list))
    revisit = defaultdict(list)
    flipped = {}
    for e in EVENTS:
        sp = spot_by_day[e["day"]]
        hz = (e["x"] or {}).get("h")
        outs = []
        for h in HORIZONS:
            d = fwd(sp, e["m"], h)
            outs.append(None if d is None else e["imp"] * d)
        if hz:                                                  # custom-horizon events score at that horizon for 30m slot
            d = fwd(sp, e["m"], hz)
            outs = [None, None if d is None else e["imp"] * d, None]
        key = (e["read"], e["var"].replace("|", "abs "), e["side"], e["pop"])
        tgt = base[e["pop"]] if e["read"] == "BASE" else rows[key]
        tgt["all"].append(outs)
        for g, days in groups.items():
            if e["day"] in days:
                tgt[g].append(outs)
        if e["read"] != "BASE":
            flipped[key] = (e["imp"] != canonical(e))
            if e["x"] and "revisit" in e["x"]:
                revisit[key].append(e["x"]["revisit"])
    return rows, base, revisit, flipped


def zscore(r, b, n):
    if r is None or b is None or n == 0 or b in (0, 1):
        return None
    return (r - b) / math.sqrt(b * (1 - b) / n)


def verdict(cells, control):
    """cells: {grp: (right, n, base, z)} for all/tuneC/holdC/tuneA/holdA."""
    if control:
        return "control"
    ra, na, ba, _ = cells["all"]
    if na < 15 or ra is None or ba is None:
        return "too few (n<15)"
    lifts = {g: (c[0] - c[2]) if (c[0] is not None and c[2] is not None) else None for g, c in cells.items()}
    ok = lambda g, sign: lifts[g] is not None and sign * lifts[g] >= 0.08 and cells[g][1] >= (20 if "hold" in g else 15) and (cells[g][3] is None or sign * cells[g][3] >= 1.5 or "tune" in g)
    if all(ok(g, 1) for g in ("tuneC", "holdC", "tuneA", "holdA")):
        return "EARNS A PLACE"
    if all(ok(g, -1) for g in ("tuneC", "holdC", "tuneA", "holdA")):
        return "INVERTED (opposite claim passes)"
    if lifts["all"] >= 0.08:
        return "description only (fails a holdout)"
    if lifts["all"] <= -0.08:
        return "inverted in-sample only"
    return "noise"


CACHE = os.path.join(HERE, "..", "audit_events.pkl")


def main():
    import pickle
    days = [d for d in book_days(IDX) if d < "2026-10-23"]
    groups = {"tuneC": set(days[:10]), "holdC": set(days[10:]), "tuneA": set(days[0::2]), "holdA": set(days[1::2])}
    global EVENTS, DAILY
    if "--score" in sys.argv and os.path.exists(CACHE):          # score the cached events without regenerating
        with open(CACHE, "rb") as fh:
            EVENTS, DAILY, spot_by_day = pickle.load(fh)
        report(days, groups, spot_by_day)
        return
    spot_by_day = {}
    prior = None
    pocs = []
    for day in days:
        D = load_day(day)
        spot_by_day[day] = D["spot"]
        if not D["fm"] or not D["ux"]:
            print(f"{day}: missing book or bars, skipped", file=sys.stderr)
            continue
        sf = second_features(D["bk"])
        reads_tick_predictors(D, sf)
        reads_extreme(D, sf)
        naked = [p for p, _ in pocs[-5:] if p is not None]
        prior_today = reads_bars(D, prior)
        reads_levels(D, prior, naked)
        dh, dl = max(x["h"] for x in D["ux"]), min(x["l"] for x in D["ux"])
        touched = [p for p, _ in pocs if dl <= p <= dh]
        for p in touched:
            DAILY.append(("naked_touched", day, p, True))
        pocs = [(p, d) for p, d in pocs if not (dl <= p <= dh)]
        if prior_today.get("va"):
            pocs.append((prior_today["va"]["poc"], day))
        prior = prior_today
    with open(CACHE, "wb") as fh:
        pickle.dump((EVENTS, DAILY, spot_by_day), fh)
    report(days, groups, spot_by_day)


def report(days, groups, spot_by_day):
    rows, base, revisit, flipped = score(groups, spot_by_day)
    print(f"days {len(days)}: CHRONO tune {days[0]}..{days[9]} / holdout {days[10]}..{days[-1]}; ALT tune = even-indexed days, holdout = odd-indexed days")
    print("base for a read that implies the OPPOSITE of its population's canonical direction (continuation at an extreme, traverse at a level) is 1 - base; such rows are marked (vs 1-base)")
    print("\nBASE RATES, 30-min horizon (right% = implied direction right; implied = reversal at extremes, bounce at levels, matched direction for bar/min)")
    for pop in sorted(base):
        parts = []
        for g in ("all", "tuneC", "holdC", "tuneA", "holdA"):
            med, right, n = stat(base[pop][g], 1)
            parts.append(f"{g} n={n} right={'' if right is None else round(100*right)}%")
        print(f"  {pop:<30} " + " | ".join(parts))
    print(f"\n{len(rows)} read x variant x side rows\n")
    print("| read | variant | side | n | med15 | med30 | med60 | right15 | right30 | right60 | base30 | tuneC n/right/base | holdC n/right/base/z | tuneA | holdA n/right/base/z | verdict |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for key in sorted(rows, key=lambda k: (k[0], k[2], k[1])):
        read, var, side, pop = key
        r = rows[key]
        s_all = [stat(r["all"], i) for i in range(3)]
        cells = {}
        flip = flipped.get(key, False)
        for g in ("all", "tuneC", "holdC", "tuneA", "holdA"):
            med, right, n = stat(r[g], 1)
            _, bright, bn = stat(base[pop][g], 1) if pop in base else (None, None, 0)
            if flip and bright is not None:
                bright = 1 - bright
            cells[g] = (right, n, bright, zscore(right, bright, n))
        v = verdict(cells, "CONTROL" in var)
        rv = revisit.get(key)
        rvs = (f" (revisit {sum(rv)}/{len(rv)})" if rv else "") + (" (vs 1-base)" if flip else "")
        f_ = lambda x: "" if x is None else f"{x:+.0f}"
        pr = lambda x: "" if x is None else f"{round(100*x)}%"
        cz = lambda g: f"{cells[g][1]}/{pr(cells[g][0])}/{pr(cells[g][2])}" + (f"/z{cells[g][3]:+.1f}" if cells[g][3] is not None and "hold" in g else "")
        print(f"| {read} | {var}{rvs} | {side} | {s_all[1][2]} | {f_(s_all[0][0])} | {f_(s_all[1][0])} | {f_(s_all[2][0])} | "
              f"{pr(s_all[0][1])} | {pr(s_all[1][1])} | {pr(s_all[2][1])} | {pr(cells['all'][2])} | {cz('tuneC')} | {cz('holdC')} | {cz('tuneA')} | {cz('holdA')} | {v} |")
    # day-level descriptive facts
    print("\nDAY-LEVEL / DESCRIPTIVE (n = days or events; no verdicts)")
    by = defaultdict(list)
    for rec in DAILY:
        by[rec[0]].append(rec)
    if by["burst"] and by["noburst"]:
        print(f"  Hawkes-style burst minutes (trading seconds >=1.8x median): next-5-min |move| median {median([r[3] for r in by['burst']]):.0f} pts (n={len(by['burst'])}) vs {median([r[3] for r in by['noburst']]):.0f} pts otherwise (n={len(by['noburst'])}) -- volatility, not direction")
    if by["rule80"]:
        print(f"  80% rule setups: {len(by['rule80'])} days; far VA edge reached later that day in {sum(1 for r in by['rule80'] if r[3])} of them")
    if by["single_revisit"]:
        print(f"  Single-print bars (>=3 thin interior rows, wide bar): {len(by['single_revisit'])}; revisited within 60 min: {sum(1 for r in by['single_revisit'] if r[3])}")
    if by["naked_touched"]:
        print(f"  Naked prior POCs touched on a later day: {len(by['naked_touched'])} touches recorded")
    if by["ib_ext"]:
        xs = sorted(by["ib_ext"], key=lambda r: r[2])
        half = len(xs) // 2
        print(f"  IB width vs day range: narrow-IB days (bottom half) median day range {median([r[3] for r in xs[:half]]):.0f} vs wide-IB days {median([r[3] for r in xs[half:]]):.0f} (n={len(xs)} days); median range/IB = {median([r[3]/r[2] for r in xs if r[2]]):.2f}")
    if by["last30"]:
        agree = sum(1 for r in by["last30"] if r[2] * r[3] > 0)
        print(f"  Last-30-min momentum (Baltussen): day-so-far return sign matched the 15:00-15:25 sign on {agree}/{len(by['last30'])} days")
    if by["gap_counter"]:
        counter = sum(1 for r in by["gap_counter"] if r[2] * r[3] < 0)
        print(f"  Overnight inventory counter-auction: first 30 min moved against the opening gap on {counter}/{len(by['gap_counter'])} days")


if __name__ == "__main__":
    main()
