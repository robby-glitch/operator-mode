"""features.py -- every OI / option read computed CAUSALLY once per minute for one (index, day), cached as JSON.

The audit (audit.py) then tests reads x variants x outcomes from the cache without touching the chain files again.
Pure stdlib. Read-only on tapemap/data; writes only oi-lab/proto/cache/feat_<IDX>_<day>.json.

    python -X utf8 -I features.py NIFTY 2026-10-08          # one day (smoke test; ~3 s)
    python -X utf8 -I features.py NIFTY all                 # every recorded day of the index (AFTER 15:30 only)
    python -X utf8 -I features.py ALL all                   # all three indices

Row fields are documented in FIELDS (bottom). Everything at minute m uses data up to and including minute m.
Units: OI in contracts, dOI windows in minutes, IV in percent (converted from the chain fraction), T in years, GEX in lakh-rupee-per-1% (see gex()).
"""
from __future__ import annotations

import json
import math
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oilab import (DATA, IST, LOT, STEP, OPEN_MIN, CLOSE_MIN, load_chain, load_fut, load_ux, days, fut_expiry, _open,
                   _path, hhmm)
from detector import dte, leg_states, running_extreme, THR_PCT, N as RUN_N, FRESH, TOL_STEPS

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
R = 0.065          # [I] risk-free for BS greeks; India 91-day T-bill ~6.5 % in 2026
WINS = (5, 10, 15, 30)


# ---------------------------------------------------------------- Black-Scholes (fallback greeks, vanna, charm, flip)

def _phi(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def _N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_greeks(S, K, T, sigma):
    """gamma, vanna, charm (q = 0 so call/put vanna and charm coincide), call delta, put delta."""
    if S <= 0 or K <= 0 or T <= 0 or sigma <= 0:
        return None
    st = sigma * math.sqrt(T)
    d1 = (math.log(S / K) + (R + 0.5 * sigma * sigma) * T) / st
    d2 = d1 - st
    pdf = _phi(d1)
    gamma = pdf / (S * st)
    vanna = -pdf * d2 / sigma                          # dDelta/dSigma (per 1.0 of sigma, i.e. per 100 vol points)
    charm = -pdf * (2 * R * T - d2 * st) / (2 * T * st)  # dDelta/dt per year (negative t direction convention)
    return {"gamma": gamma, "vanna": vanna, "charm": charm, "dc": _N(d1), "dp": _N(d1) - 1}


def iv_frac(iv):
    """Upstox records IV as a fraction (0.13 = 13 %) in the chain; the backtest files use percent. Return a fraction."""
    if not iv or iv <= 0:
        return None
    return iv / 100.0 if iv > 3 else iv


def iv_pct(iv):
    f = iv_frac(iv)
    return None if f is None else f * 100.0


def years_to_expiry(day, expiry, m):
    """Calendar time from minute m of `day` to 15:30 on `expiry`, in years (never below 1 minute)."""
    d0 = datetime.combine(date.fromisoformat(day), datetime.min.time()) + timedelta(minutes=m)
    d1 = datetime.combine(date.fromisoformat(expiry), datetime.min.time()) + timedelta(minutes=CLOSE_MIN)
    return max((d1 - d0).total_seconds(), 60) / (365 * 86400)


# ---------------------------------------------------------------- futures per-minute (1-min bars > book > 5-min ux)

def fut_minutes(idx, day):
    """{m: {c, oi, v}} from backtest 1-min bars; else from the 1-s book (last tick of each minute, vtt diff for v);
    else from the 5-min ux bars (bar close/oi assigned to each of its 5 minutes). Returns (series, source)."""
    f = load_fut(idx, day)
    if f:
        return {m: {"c": v["c"], "oi": v["oi"], "v": v["v"]} for m, v in f.items()}, "1min"
    p = _path("book", "book", idx, day)
    if os.path.exists(p):
        out, last_vtt = {}, None
        with _open(p) as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(r, dict) or "ltp" not in r:
                    continue
                dt = datetime.fromtimestamp(r["t"] / 1000, IST)
                m = dt.hour * 60 + dt.minute
                if m not in out:
                    out[m] = {"c": r["ltp"], "oi": r.get("oi"), "v": 0, "_vtt0": last_vtt if last_vtt is not None else r.get("vtt")}
                out[m]["c"] = r["ltp"]
                if r.get("oi"):
                    out[m]["oi"] = r["oi"]
                if r.get("vtt") is not None:
                    out[m]["v"] = max(0, r["vtt"] - (out[m]["_vtt0"] or r["vtt"]))
                    last_vtt = r["vtt"]
        for v in out.values():
            v.pop("_vtt0", None)
        if out:
            return out, "book"
    ux = load_ux(idx, day)
    if ux:
        out = {}
        for b in ux:
            for i in range(5):
                out[b["m"] + i] = {"c": b["c"], "oi": b.get("oi"), "v": (b.get("vol") or 0) / 5}
        return out, "ux5"
    return {}, "none"


# ---------------------------------------------------------------- per-day feature build

def build(idx, day, verbose=False):
    ch = load_chain(idx, day)
    legs, spot, minutes, step, lot = ch["legs"], ch["spot"], ch["minutes"], STEP[idx], LOT[idx]
    expiry = ch["expiry"]
    n_dte = dte(day, expiry)
    fut, fut_src = fut_minutes(idx, day)
    ux = load_ux(idx, day)
    fe = fut_expiry(idx, day)
    roll_week = bool(fe) and dte(day, fe) <= 3
    thr = THR_PCT * spot[minutes[0]]
    legstate, pivots = leg_states(spot, thr)

    # per-leg sorted minute lists and incremental "added while OTM" ledger
    leg_minutes = {key: sorted(s) for key, s in legs.items()}
    added_otm = {key: 0 for key in legs}          # running sum of positive dOI while the strike was OTM
    added_ptr = {key: 0 for key in legs}          # index into leg_minutes consumed so far
    prev_oi = {}

    def oi(key, m, back=2):
        s = legs.get(key)
        if not s:
            return None
        for mm in range(m, m - back - 1, -1):
            if mm in s:
                return s[mm]["oi"]
        return None

    def fld(key, m, f, back=2):
        s = legs.get(key)
        if not s:
            return None
        for mm in range(m, m - back - 1, -1):
            if mm in s and s[mm].get(f) is not None:
                return s[mm][f]
        return None

    day_open = spot[minutes[0]]
    hi = lo = day_open
    vwap_num = vwap_den = 0.0
    strad_open = None
    iv_open = None
    rows = []
    first_m = minutes[0]
    for m in minutes:
        S = spot[m]
        hi, lo = max(hi, S), min(lo, S)
        atm = ch["atm"].get(m) or int(round(S / step) * step)
        present = sorted({k for (k, sd) in legs if m in legs[(k, sd)]})
        if not present:
            continue
        T = years_to_expiry(day, expiry, m)
        f = fut.get(m)
        if f and f.get("v"):
            vwap_num += f["c"] * f["v"]
            vwap_den += f["v"]
        vwap = (vwap_num / vwap_den) if vwap_den else None

        # advance the trapped ledger up to m
        for key, ms in leg_minutes.items():
            i = added_ptr[key]
            k, sd = key
            while i < len(ms) and ms[i] <= m:
                mm = ms[i]
                cur = legs[key][mm]["oi"]
                sp = spot.get(mm)
                if key in prev_oi and sp is not None:
                    d = cur - prev_oi[key]
                    otm = (k >= sp) if sd == "ce" else (k <= sp)
                    if d > 0 and otm:
                        added_otm[key] += d
                prev_oi[key] = cur
                i += 1
            added_ptr[key] = i

        row = {"m": m, "t": hhmm(m), "S": S, "atm": atm, "T": round(T, 6), "hi": hi, "lo": lo,
               "n_below": sum(1 for k in present if k < S), "n_above": sum(1 for k in present if k > S),
               "k_min": present[0], "k_max": present[-1],
               "fut": f["c"] if f else None, "fut_oi": f["oi"] if f else None, "vwap": None if vwap is None else round(vwap, 1)}

        # ---- per-side totals, dOI windows, volume increments, IV, greeks ---------------------------------------
        tot = {"ce": 0, "pe": 0}
        tot2 = {"ce": 0, "pe": 0}
        tot4 = {"ce": 0, "pe": 0}
        vol = {"ce": 0, "pe": 0}
        doi = {w: {"ce": 0, "pe": 0} for w in WINS}
        dvol10 = {"ce": 0, "pe": 0}
        pos10 = {"ce": 0, "pe": 0}            # sum of positive 10-min dOI (for share)
        max10 = {"ce": (None, 0), "pe": (None, 0)}   # strike with the largest +dOI10
        min10 = {"ce": (None, 0), "pe": (None, 0)}   # strike with the largest -dOI10
        g_abs = {}                            # strike -> gamma*OI (both sides)
        gex_signed = 0.0                      # dealer convention: +calls -puts, gamma*OI*lot*S^2*0.01
        gex_abs = 0.0
        dex = {"ce": 0.0, "pe": 0.0}          # sum delta*OI (pe negative)
        vanna = {"ce": 0.0, "pe": 0.0}
        charm = {"ce": 0.0, "pe": 0.0}
        hhi = {"ce": 0.0, "pe": 0.0}
        cws_num = pws_num = 0.0
        fresh = {"ce": (None, 0.0), "pe": (None, 0.0)}   # strike with max oi_chg/oi where open OI was small
        wall = {"ce": (None, 0), "pe": (None, 0)}
        wall2 = {"ce": (None, 0), "pe": (None, 0)}
        legs_now = {}
        for k in present:
            for sd in ("ce", "pe"):
                key = (k, sd)
                v = legs.get(key, {}).get(m)
                if not v:
                    continue
                legs_now[key] = v
                o = v["oi"]
                tot[sd] += o
                if abs(k - atm) <= 2 * step:
                    tot2[sd] += o
                if abs(k - atm) <= 4 * step:
                    tot4[sd] += o
                vol[sd] += v.get("vol") or 0
                for w in WINS:
                    o0 = oi(key, m - w)
                    if o0 is not None and (m - w) >= first_m:
                        d = o - o0
                        doi[w][sd] += d
                        if w == 10:
                            if d > 0:
                                pos10[sd] += d
                                if d > max10[sd][1]:
                                    max10[sd] = (k, d)
                            elif d < min10[sd][1]:
                                min10[sd] = (k, d)
                v0 = fld(key, m - 10, "vol")
                if v0 is not None and v.get("vol") is not None and (m - 10) >= first_m:
                    dvol10[sd] += max(0, v["vol"] - v0)
                # greeks: recorded delta/gamma, BS fallback when missing/zero; vanna/charm always BS from IV
                sig = iv_frac(v.get("iv"))
                g = bs_greeks(S, k, T, sig) if sig else None
                gam = v.get("gamma") if v.get("gamma") else (g["gamma"] if g else 0.0)
                dl = v.get("delta") if v.get("delta") else (g["dc" if sd == "ce" else "dp"] if g else 0.0)
                v["_d"] = dl
                g_abs[k] = g_abs.get(k, 0.0) + gam * o
                sign = 1 if sd == "ce" else -1
                gex_signed += sign * gam * o * lot * S * S * 0.01
                gex_abs += gam * o * lot * S * S * 0.01
                dex[sd] += dl * o
                if g:
                    vanna[sd] += g["vanna"] * o
                    charm[sd] += g["charm"] * o
                if sd == "ce":
                    cws_num += k * o
                else:
                    pws_num += k * o
                oc = v.get("oi_chg")
                if oc is not None and o > 0:
                    base = o - oc
                    if base < 0.5 * o and oc > fresh[sd][1]:
                        fresh[sd] = (k, float(oc))
                if (sd == "ce" and k >= S) or (sd == "pe" and k <= S):
                    if o > wall[sd][1]:
                        wall2[sd], wall[sd] = wall[sd], (k, o)
                    elif o > wall2[sd][1]:
                        wall2[sd] = (k, o)
        for sd in ("ce", "pe"):
            if tot[sd]:
                hhi[sd] = sum((v["oi"] / tot[sd]) ** 2 for (k, s2), v in legs_now.items() if s2 == sd)
        row.update({
            "oi_ce": tot["ce"], "oi_pe": tot["pe"],
            "pcr": (tot["pe"] / tot["ce"]) if tot["ce"] else None,
            "pcr2": (tot2["pe"] / tot2["ce"]) if tot2["ce"] else None,
            "pcr4": (tot4["pe"] / tot4["ce"]) if tot4["ce"] else None,
            "vpcr": (vol["pe"] / vol["ce"]) if vol["ce"] else None,
            "vpcr10": (dvol10["pe"] / dvol10["ce"]) if dvol10["ce"] else None,
            "dvol10_ce": dvol10["ce"], "dvol10_pe": dvol10["pe"],
            "churn_ce": (vol["ce"] / tot["ce"]) if tot["ce"] else None,
            "churn_pe": (vol["pe"] / tot["pe"]) if tot["pe"] else None,
            "hhi_ce": round(hhi["ce"], 4), "hhi_pe": round(hhi["pe"], 4),
            "gex": round(gex_signed / 1e5), "gex_abs": round(gex_abs / 1e5),
            "dex_ce": round(dex["ce"]), "dex_pe": round(dex["pe"]),
            "vanna_ce": round(vanna["ce"]), "vanna_pe": round(vanna["pe"]),
            "charm_ce": round(charm["ce"]), "charm_pe": round(charm["pe"]),
            "cws": round(cws_num / tot["ce"]) if tot["ce"] else None,
            "pws": round(pws_num / tot["pe"]) if tot["pe"] else None,
            "wall_ce": wall["ce"][0], "wall_ce_oi": wall["ce"][1], "wall_pe": wall["pe"][0], "wall_pe_oi": wall["pe"][1],
            "wall2_ce": wall2["ce"][0], "wall2_pe": wall2["pe"][0],
            "fresh_ce": fresh["ce"][0], "fresh_ce_chg": fresh["ce"][1], "fresh_pe": fresh["pe"][0], "fresh_pe_chg": fresh["pe"][1],
            "max10_ce": max10["ce"][0], "max10_ce_d": max10["ce"][1], "max10_pe": max10["pe"][0], "max10_pe_d": max10["pe"][1],
            "min10_ce": min10["ce"][0], "min10_ce_d": min10["ce"][1], "min10_pe": min10["pe"][0], "min10_pe_d": min10["pe"][1],
            "share10_ce": (max10["ce"][1] / pos10["ce"]) if pos10["ce"] else None,
            "share10_pe": (max10["pe"][1] / pos10["pe"]) if pos10["pe"] else None,
        })
        for w in WINS:
            row[f"doi{w}_ce"] = doi[w]["ce"]
            row[f"doi{w}_pe"] = doi[w]["pe"]
        # wall 10-min dOI and gamma key strike
        for sd in ("ce", "pe"):
            k = wall[sd][0]
            d10 = None
            if k is not None:
                o0 = oi((k, sd), m - 10)
                d10 = (wall[sd][1] - o0) if o0 is not None else None
            row[f"wall_{sd}_d10"] = d10
        if g_abs:
            kg = max(g_abs, key=g_abs.get)
            tg = sum(g_abs.values())
            row["key_gamma_k"] = kg
            row["key_gamma_share"] = round(g_abs[kg] / tg, 3) if tg else None
            row["gamma_hhi"] = round(sum((v / tg) ** 2 for v in g_abs.values()), 4) if tg else None
            # gamma centre of mass vs spot
            row["gamma_com"] = round(sum(k * v for k, v in g_abs.items()) / tg) if tg else None

        # ---- max pain (within window) ----------------------------------------------------------------------------
        best_k, best_pain = None, None
        for K in present:
            pain = 0.0
            for (k, sd), v in legs_now.items():
                if sd == "ce":
                    pain += v["oi"] * max(K - k, 0)
                else:
                    pain += v["oi"] * max(k - K, 0)
            if best_pain is None or pain < best_pain:
                best_k, best_pain = K, pain
        row["maxpain"] = best_k

        # ---- gamma flip (dealer convention) by re-pricing gamma over a spot grid --------------------------------
        flip = None
        grid = [S * (0.97 + 0.001 * i) for i in range(61)]         # +/-3 %
        prev_sign = prev_x = None
        for x in grid:
            tot_g = 0.0
            for (k, sd), v in legs_now.items():
                sig = iv_frac(v.get("iv"))
                if not sig:
                    continue
                g = bs_greeks(x, k, T, sig)
                if g:
                    tot_g += (1 if sd == "ce" else -1) * g["gamma"] * v["oi"]
            sgn = 1 if tot_g > 0 else -1
            if prev_sign is not None and sgn != prev_sign:
                cand = (prev_x + x) / 2
                if flip is None or abs(cand - S) < abs(flip - S):
                    flip = cand
            prev_sign, prev_x = sgn, x
        row["gflip"] = None if flip is None else round(flip, 1)

        # ---- ATM straddle, IV, skew, synthetic --------------------------------------------------------------------
        c, p = legs_now.get((atm, "ce")), legs_now.get((atm, "pe"))
        strad = None
        if c and p and c.get("ltp") is not None and p.get("ltp") is not None:
            strad = c["ltp"] + p["ltp"]
            if strad_open is None and m >= first_m + 3:
                strad_open = strad
            row["synth"] = round(atm + c["ltp"] - p["ltp"], 1)
        row["straddle"] = None if strad is None else round(strad, 1)
        row["strad_open"] = None if strad_open is None else round(strad_open, 1)
        ivs = [iv_pct(x.get("iv")) for x in (c, p) if x and x.get("iv")]
        atm_iv = (sum(ivs) / len(ivs)) if ivs else None
        if atm_iv and iv_open is None and m >= first_m + 3:
            iv_open = atm_iv
        row["iv"] = None if atm_iv is None else round(atm_iv, 2)
        row["iv_open"] = None if iv_open is None else round(iv_open, 2)
        # skew: IV at the put ~2 steps below vs the call ~2 steps above; and 25-delta interpolation
        pk, ck = legs_now.get((atm - 2 * step, "pe")), legs_now.get((atm + 2 * step, "ce"))
        row["skew2"] = (round(iv_pct(pk["iv"]) - iv_pct(ck["iv"]), 2) if pk and ck and pk.get("iv") and ck.get("iv") else None)
        row["skew25"] = _skew25(legs_now)
        # per-side IV x OI co-movement at ATM +/- 1 (10 min): mean dIV, dOI already in doi10
        div = {"ce": [], "pe": []}
        for i in (-1, 0, 1):
            for sd in ("ce", "pe"):
                key = (atm + i * step, sd)
                a, b = fld(key, m - 10, "iv"), (legs_now.get(key) or {}).get("iv")
                if a and b and (m - 10) >= first_m:
                    div[sd].append(iv_pct(b) - iv_pct(a))
        row["div10_ce"] = round(sum(div["ce"]) / len(div["ce"]), 3) if div["ce"] else None
        row["div10_pe"] = round(sum(div["pe"]) / len(div["pe"]), 3) if div["pe"] else None

        # ---- buildup classes at ATM +/- 1 (10 min, premium x OI) and delta-stripped residual -----------------------
        for sd in ("ce", "pe"):
            cls = {"LB": 0, "SB": 0, "SC": 0, "LU": 0}
            resid_sum = 0.0
            n_res = 0
            for i in (-1, 0, 1):
                key = (atm + i * step, sd)
                v = legs_now.get(key)
                p0, o0, d0 = fld(key, m - 10, "ltp"), oi(key, m - 10), fld(key, m - 10, "delta")
                if not v or p0 is None or o0 is None or v.get("ltp") is None or (m - 10) < first_m:
                    continue
                dprem, d_oi = v["ltp"] - p0, v["oi"] - o0
                if d_oi == 0:
                    continue
                if d_oi > 0:
                    cls["LB" if dprem > 0 else "SB"] += 1
                else:
                    cls["SC" if dprem > 0 else "LU"] += 1
                if d0 is not None:
                    s0 = spot.get(m - 10, S)
                    resid_sum += (dprem - d0 * (S - s0))
                    n_res += 1
            row[f"bu_{sd}"] = cls
            row[f"resid10_{sd}"] = round(resid_sum / n_res, 2) if n_res else None

        # ---- ATM pace samples (for the live-safe normaliser) and band reads at the extreme -------------------------
        for sd in ("ce", "pe"):
            o0 = oi((atm, sd), m - 10)
            o1 = (legs_now.get((atm, sd)) or {}).get("oi")
            row[f"atm_d10_{sd}"] = (o1 - o0) if (o0 is not None and o1 is not None and (m - 10) >= first_m) else None

        # trapped inventory (OI added while OTM, now ITM by >= 1/4 step), per side
        tr = {"ce": 0, "pe": 0}
        for (k, sd), add in added_otm.items():
            if add <= 0 or (k, sd) not in legs_now:
                continue
            itm = (S - k) if sd == "ce" else (k - S)
            if itm >= 0.25 * step:
                tr[sd] += min(add, legs_now[(k, sd)]["oi"])     # gross adds, capped at what is still open
        row["trap_ce"], row["trap_pe"] = tr["ce"], tr["pe"]

        # ---- extremes (causal) --------------------------------------------------------------------------------------
        tol = TOL_STEPS * step
        dirn, em, ep, lastp, _ = legstate[m]
        ext = None
        if dirn == 1 and S >= ep - tol and m - em <= FRESH and lastp is not None and ep - lastp >= thr:
            ext = ("H", ep, em, "leg")
        elif dirn == -1 and S <= ep + tol and m - em <= FRESH and lastp is not None and lastp - ep >= thr:
            ext = ("L", ep, em, "leg")
        if ext is None:
            H, mH, L, mL = running_extreme(spot, m, RUN_N)
            if H is not None and S >= H - tol and m - mH <= FRESH:
                ext = ("H", H, mH, "30m")
            elif L is not None and S <= L + tol and m - mL <= FRESH:
                ext = ("L", L, mL, "30m")
        row["ext"] = ext[0] if ext else None
        if ext:
            kind, e_p, e_m, how = ext
            lo_k = int((e_p // step) * step)
            band = sorted([lo_k, lo_k + step, (lo_k - step) if (e_p - lo_k) < (lo_k + step - e_p) else (lo_k + 2 * step)])
            row["ext_how"], row["ext_p"], row["band"] = how, e_p, band
            for sd in ("ce", "pe"):
                tot_d, per = 0, {}
                okb = False
                for k in band:
                    o0, o1 = oi((k, sd), m - 10), (legs_now.get((k, sd)) or {}).get("oi")
                    if o0 is not None and o1 is not None and (m - 10) >= first_m:
                        per[k] = o1 - o0
                        tot_d += o1 - o0
                        okb = True
                row[f"band_d10_{sd}"] = tot_d if okb else None
                row[f"band_per_{sd}"] = per if okb else None
                row[f"band_share_{sd}"] = (max(tot_d, 0) / pos10[sd]) if (okb and pos10[sd]) else (0.0 if okb else None)
        # futures quadrant over 10 min
        f0 = fut.get(m - 10)
        if f and f0 and f.get("oi") and f0.get("oi"):
            row["fut_d10"] = f["oi"] - f0["oi"]
            row["fut_dpx10"] = round(f["c"] - f0["c"], 1)
        # 5-min bar delta of the bar holding m
        bar = None
        for b in ux:
            if b["m"] <= m:
                bar = b
            else:
                break
        if bar and bar.get("vol"):
            row["bar_delta"], row["bar_vol"] = bar.get("delta"), bar.get("vol")
        rows.append(row)

    doc = {"idx": idx, "day": day, "expiry": expiry, "expiry_src": ch["expiry_src"], "dte": n_dte, "step": step, "lot": lot,
           "fut_src": fut_src, "roll_week": roll_week, "open": day_open, "high": hi, "low": lo, "close": spot[minutes[-1]],
           "first": hhmm(minutes[0]), "last": hhmm(minutes[-1]), "n_min": len(minutes),
           "pivots": [{"m": p[0], "p": p[1], "kind": p[2], "conf": p[3]} for p in pivots],
           "rows": rows}
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"feat_{idx}_{day}.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, separators=(",", ":"))
    if verbose:
        print(f"{idx} {day} dte {n_dte} fut:{fut_src} roll:{roll_week} minutes {len(minutes)} -> {path} ({os.path.getsize(path)/1e6:.1f} MB)")
    return doc


def _skew25(legs_now):
    """IV(25-delta put) - IV(25-delta call), linear interpolation on recorded delta. None when not bracketed."""
    def interp(points, target):
        pts = sorted(p for p in points if p[1])
        for (d0, iv0), (d1, iv1) in zip(pts, pts[1:]):
            if d0 <= target <= d1 and d1 > d0:
                return iv0 + (iv1 - iv0) * (target - d0) / (d1 - d0)
        return None
    calls = [(v["_d"], iv_pct(v.get("iv"))) for (k, sd), v in legs_now.items() if sd == "ce" and v.get("_d")]
    puts = [(abs(v["_d"]), iv_pct(v.get("iv"))) for (k, sd), v in legs_now.items() if sd == "pe" and v.get("_d")]
    ivc, ivp = interp(calls, 0.25), interp(puts, 0.25)
    return round(ivp - ivc, 2) if (ivc and ivp) else None


FIELDS = """
m,t,S,atm,T,hi,lo              minute, time, spot, ATM strike, years to expiry, running day high/low
n_below,n_above,k_min,k_max    strikes recorded below/above spot this minute (the window is FIXED by the opening subscription
                               within a wider subscribed set; on trend days one side runs out -> coverage flag for two-sided reads)
fut,fut_oi,vwap                futures close/OI this minute (source in doc.fut_src), futures VWAP so far
oi_ce,oi_pe                    total OI in the recorded window (ATM +/- 8)
pcr,pcr2,pcr4                  PE/CE OI over the window, ATM+/-2, ATM+/-4
vpcr,vpcr10                    PE/CE cumulative volume; PE/CE 10-min volume increment
dvol10_ce/pe, churn_ce/pe      10-min volume increments; cumulative volume / OI
hhi_ce/pe, gamma_hhi           OI concentration per side; gamma*OI concentration (both sides)
gex,gex_abs                    signed (dealer: +call -put) and absolute gamma exposure, lakh-rupee per 1 % move
dex_ce/pe                      sum(delta*OI) per side (pe negative)
vanna_ce/pe, charm_ce/pe       sum(BS vanna*OI), sum(BS charm*OI) per side (unsigned; sign conventions applied in audit)
cws,pws                        call/put OI-weighted strikes (Bhuyan-Chaudhury)
wall_ce/pe (+_oi,+_d10), wall2 max CE OI strike >= spot / max PE OI strike <= spot, OI, 10-min dOI, second wall
fresh_ce/pe (+_chg)            strike with the largest OI since 09:15 among strikes whose 09:15 OI was < half of now
max10_*/min10_*                strike with the largest +/- 10-min dOI per side and the amount; share10 = its share of all +dOI
doi5/10/15/30_ce/pe            window dOI per side
key_gamma_k/share, gamma_com   strike with the most gamma*OI, its share, gamma centre of mass
maxpain, gflip                 max pain within the window; dealer-convention gamma flip (BS re-priced over +/-1.5 %)
straddle,strad_open,synth      ATM straddle, its value ~3 min after first snapshot, synthetic future K+C-P
iv,iv_open,skew2,skew25        ATM IV (%), early IV, IV(put 2 below)-IV(call 2 above), 25-delta risk reversal
div10_ce/pe                    mean 10-min IV change at ATM+/-1 per side
bu_ce/pe, resid10_ce/pe        buildup class counts at ATM+/-1 (LB/SB/SC/LU on premium x OI); delta-stripped premium residual
atm_d10_ce/pe                  10-min dOI at the ATM strike (normaliser samples)
trap_ce/pe                     OI added while OTM that is now ITM by >= 1/4 step
ext,ext_how,ext_p,band         fresh extreme flag (H/L), how, its price, the 3-strike band
band_d10_*, band_per_*, band_share_*   10-min dOI at the band per side, per strike, share of all +dOI on that side
fut_d10,fut_dpx10              futures OI and price change over 10 min
bar_delta,bar_vol              Upstox 5-min bar delta/volume of the bar holding m
"""

if __name__ == "__main__":
    idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
    day = sys.argv[2] if len(sys.argv) > 2 else "2026-10-08"
    idxs = ("NIFTY", "BANKNIFTY", "SENSEX") if idx == "ALL" else (idx,)
    for ix in idxs:
        dl = [d for d in days(ix) if d < "2026-10-23"] if day == "all" else [day]
        for d in dl:
            try:
                build(ix, d, verbose=True)
            except Exception as e:                      # noqa: BLE001 -- report, never silently skip a day
                print(f"{ix} {d}: FAILED {type(e).__name__}: {e}")
