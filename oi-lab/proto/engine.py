"""engine.py -- the ranked methods computed from the recordings, one function each, plus the per-minute export
the mockup embeds. Read-only on data; writes only under oi-lab/mockup/data_*.json.

Methods here (RESEARCH.md numbering):
  M1  strike ledger: per strike/side dOI (10 min, day), premium change with the delta-stripped residual -> writer/buyer word
  M2  OI walls (max CE OI above spot, max PE OI below) and their migration through the day
  M3  trapped inventory: OI written while OTM that is now ITM (squeeze / hedge fuel), per side
  M4  ATM straddle expected move vs range used
  M5  futures basis (fut - spot) every minute, labelled
  M6  futures price x OI quadrant (10 min)
  M7  absolute gamma concentration near spot (no dealer-sign assumption)
  M8  local PCR (+/-2 strikes) and its 10-min change
  plus the detector (detector.py) for all three indices -> the cross-index strip.

    python -X utf8 -I engine.py 2026-10-22            # writes mockup/data_2026-10-22.json (all three indices)
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
import math
from oilab import *
from detector import run_day, doi_partial, W, leg_states, THR_PCT, atm_baseline, dte

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mockup")


def leg(ch, k, side, m):
    return ch["legs"].get((k, side), {}).get(m)


def writer_word(d_oi, resid, side):
    """OI up + premium (delta-stripped) down = writers initiated; OI up + premium up = buyers; OI down + premium up
    = short covering; OI down + premium down = long unwinding. Hinglish for the screen."""
    if d_oi is None or resid is None:
        return "?", "?"
    if abs(d_oi) < 1:
        return "flat", "kuch nahi"
    if d_oi > 0:
        return ("writers", "likh rahe") if resid <= 0 else ("buyers", "kharid rahe")
    return ("covering", "bhaag rahe") if resid > 0 else ("unwinding", "chhod rahe")


def ledger(ch, idx, m, span=6, w=W):
    """M1: rows for ATM +/- span strikes at minute m."""
    S = ch["spot"][m]
    atm = ch["atm"].get(m) or nearest_strikes(idx, S)[0]
    st = STEP[idx]
    rows = []
    for i in range(-span, span + 1):
        k = atm + i * st
        row = {"k": k}
        for side in ("ce", "pe"):
            now = leg(ch, k, side, m)
            if not now:
                row[side] = None
                continue
            d10, cov = doi_partial(ch, k, side, m, w)
            start = None
            for mm in range(m - w, m):
                if leg(ch, k, side, mm):
                    start = leg(ch, k, side, mm)
                    break
            resid = None
            if start and start.get("ltp") is not None and now.get("ltp") is not None and start.get("delta") is not None:
                s0 = ch["spot"].get(m - cov, S)
                resid = (now["ltp"] - start["ltp"]) - start["delta"] * (S - s0)   # premium move net of spot move
            ww, hin = writer_word(d10, resid, side)
            row[side] = {"oi": now["oi"], "d10": d10, "dday": now.get("oi_chg"), "ltp": now.get("ltp"),
                         "iv": now.get("iv"), "resid": None if resid is None else round(resid, 2),
                         "gamma": now.get("gamma"), "delta": now.get("delta"), "who": ww, "hin": hin,
                         "vol": now.get("vol")}
        rows.append(row)
    return {"atm": atm, "rows": rows}


def walls(ch, m):
    """M2: the biggest CE OI strike above spot and PE OI strike below, with their 10-min dOI."""
    S = ch["spot"][m]
    best = {"ce": None, "pe": None}
    for (k, side), s in ch["legs"].items():
        v = s.get(m)
        if not v:
            continue
        if side == "ce" and k >= S or side == "pe" and k <= S:
            if best[side] is None or v["oi"] > best[side][1]:
                best[side] = (k, v["oi"])
    out = {}
    for side in ("ce", "pe"):
        if best[side]:
            k, oi = best[side]
            d10, _ = doi_partial(ch, k, side, m, W)
            out[side] = {"k": k, "oi": oi, "d10": d10}
        else:
            out[side] = None
    return out


def trapped(ch, idx, m):
    """M3: for each strike/side, OI added (positive minute-to-minute dOI) while the strike was OTM by >= 0, summed, and
    kept only where the strike is now ITM by at least a quarter step. Returns the top 3 per side by trapped lakh."""
    S = ch["spot"][m]
    st = STEP[idx]
    out = {"ce": [], "pe": []}
    for (k, side), s in ch["legs"].items():
        itm = (S - k) if side == "ce" else (k - S)
        if itm < 0.25 * st:
            continue
        added = 0
        prev = None
        for mm in sorted(s):
            if mm > m:
                break
            sp = ch["spot"].get(mm)
            if prev is not None and sp is not None:
                otm_then = (k - sp) if side == "ce" else (sp - k)
                d = s[mm]["oi"] - prev
                if d > 0 and otm_then >= 0:
                    added += d
            prev = s[mm]["oi"]
        if added > 0:
            out[side].append({"k": k, "trapped": added, "itm": round(itm), "oi": s[m]["oi"] if m in s else None})
    for side in out:
        out[side] = sorted(out[side], key=lambda r: -r["trapped"])[:3]
    return out


def straddle(ch, idx, m):
    """M4: ATM straddle price -> 1-sigma expected move ~ straddle / 0.8, and the day's range used so far."""
    S = ch["spot"][m]
    atm = ch["atm"].get(m) or nearest_strikes(idx, S)[0]
    c, p = leg(ch, atm, "ce", m), leg(ch, atm, "pe", m)
    if not c or not p or c.get("ltp") is None or p.get("ltp") is None:
        return None
    strad = c["ltp"] + p["ltp"]
    em = strad / 0.8
    hi = max(v for mm, v in ch["spot"].items() if mm <= m)
    lo = min(v for mm, v in ch["spot"].items() if mm <= m)
    return {"atm": atm, "straddle": round(strad, 1), "em": round(em), "range": round(hi - lo), "hi": hi, "lo": lo,
            "iv": c.get("iv")}


def fut_quadrant(fut, m, w=W):
    """M6: price x fut OI over w minutes -> the four words."""
    a, b = fut.get(m - w), fut.get(m)
    if not a or not b:
        return None
    dp, doi_ = b["c"] - a["c"], b["oi"] - a["oi"]
    thr = 0.0015 * b["oi"]
    if abs(doi_) < thr:
        word = "OI flat"
    elif dp >= 0 and doi_ > 0:
        word = "long buildup"
    elif dp < 0 and doi_ > 0:
        word = "short buildup"
    elif dp >= 0:
        word = "short covering"
    else:
        word = "long unwinding"
    return {"dp": round(dp, 1), "doi": doi_, "word": word, "oi": b["oi"]}


def gamma_conc(ch, idx, m, span=3):
    """M7: sum(gamma x OI) per strike for ATM +/- span, both sides added (absolute, no dealer sign).
    Where this is concentrated, hedging (if anyone hedges) pins or accelerates. Lakh-gamma units for display."""
    S = ch["spot"][m]
    atm = ch["atm"].get(m) or nearest_strikes(idx, S)[0]
    st = STEP[idx]
    out = []
    tot = 0
    for i in range(-span, span + 1):
        k = atm + i * st
        g = 0
        for side in ("ce", "pe"):
            v = leg(ch, k, side, m)
            if v and v.get("gamma") is not None:
                g += v["gamma"] * v["oi"]
        out.append({"k": k, "g": g})
        tot += g
    for r in out:
        r["share"] = (r["g"] / tot) if tot else 0
    return out


def local_pcr(ch, idx, m, span=2, w=W):
    """M8: put OI / call OI over ATM +/- span, now and w minutes ago."""
    def pcr_at(mm):
        S = ch["spot"].get(mm)
        if S is None:
            return None
        atm = ch["atm"].get(mm) or nearest_strikes(idx, S)[0]
        st = STEP[idx]
        c = p = 0
        for i in range(-span, span + 1):
            k = atm + i * st
            vc, vp = leg(ch, k, "ce", mm), leg(ch, k, "pe", mm)
            if vc:
                c += vc["oi"]
            if vp:
                p += vp["oi"]
        return (p / c) if c else None
    now, then = pcr_at(m), pcr_at(m - w)
    return {"pcr": None if now is None else round(now, 2), "d": None if (now is None or then is None) else round(now - then, 2)}


def export_day(day, idxs=("NIFTY", "BANKNIFTY", "SENSEX")):
    doc = {"day": day, "idx": {}}
    for idx in idxs:
        try:
            ch, fut, ux, prior, rows = run_day(idx, day)
        except Exception as e:                       # noqa: BLE001 -- reported in the export, not hidden
            doc["idx"][idx] = {"error": f"{type(e).__name__}: {e}"}
            continue
        by_m = {}
        for r in rows:
            by_m.setdefault(r["m"], []).append({
                "kind": r["kind"], "how": r["how"], "state": r["state"], "phrase": r["phrase"], "lean": r["lean"],
                "why": r["why"], "band": r["band"], "ext": r["ext"],
                "ce": r["ce"] and {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in r["ce"].items() if kk not in ("per", "per_x")},
                "pe": r["pe"] and {kk: (round(vv, 3) if isinstance(vv, float) else vv) for kk, vv in r["pe"].items() if kk not in ("per", "per_x")},
                "flow": r["flow"], "base": r["base"]})
        _, piv = leg_states(ch["spot"], THR_PCT * ch["spot"][ch["minutes"][0]])
        strikes = ch["strikes"]
        # compact leg matrix: legs[side][strike_index][minute_index] = [oi, ltp, iv, delta] or null
        legs_out = {"ce": [], "pe": []}
        for side in ("ce", "pe"):
            for k in strikes:
                s = ch["legs"].get((k, side), {})
                col = []
                for m in ch["minutes"]:
                    v = s.get(m)
                    col.append(None if not v else [v["oi"], v["ltp"], None if v["iv"] is None else round(v["iv"], 4),
                                                   None if v["delta"] is None else round(v["delta"], 3)])
                legs_out[side].append(col)
        base = {}
        for (k, side), s in ch["legs"].items():
            for v in s.values():
                if v.get("oi_chg") is not None:
                    base[f"{side}:{k}"] = v["oi"] - v["oi_chg"]
                    break
        minutes = []
        for m in ch["minutes"]:
            f = fut.get(m)
            bce, sce = atm_baseline(ch, m, "ce", prior)
            bpe, spe = atm_baseline(ch, m, "pe", prior)
            minutes.append({
                "m": m, "t": hhmm(m), "spot": ch["spot"][m], "fut": f and f["c"], "fut_oi": f and f["oi"],
                "atm": ch["atm"].get(m),
                "base": {"ce": round(bce), "pe": round(bpe), "src": sce if sce == spe else f"{sce}/{spe}"},
                "reads": by_m.get(m, []),
                "walls": walls(ch, m),
                "trapped": trapped(ch, idx, m),
                "straddle": straddle(ch, idx, m),
                "futq": fut_quadrant(fut, m),
                "gamma": [round(g["share"], 3) for g in gamma_conc(ch, idx, m)],
                "pcr": local_pcr(ch, idx, m),
            })
        bars = [{"m": b["m"], "o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "vol": b.get("vol"),
                 "delta": b.get("delta"), "oi": b.get("oi")} for b in ux]
        doc["idx"][idx] = {"expiry": ch["expiry"], "expiry_src": ch["expiry_src"], "dte": dte(day, ch["expiry"]),
                           "step": STEP[idx], "lot": LOT[idx],
                           "fut_expiry": fut_expiry(idx, day),
                           "prior": {str(k): v for k, v in prior.items()},
                           "pivots": [{"m": p[0], "t": hhmm(p[0]), "p": p[1], "kind": p[2], "confirmed": hhmm(p[3])} for p in piv],
                           "strikes": strikes, "legs": legs_out, "oi_base": base,
                           "minutes": minutes, "bars5": bars,
                           "coverage": {"first": hhmm(ch["minutes"][0]), "last": hhmm(ch["minutes"][-1]), "n": len(ch["minutes"])}}
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"data_{day}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, separators=(",", ":"), default=lambda o: None if (isinstance(o, float) and math.isnan(o)) else str(o))
    return path, os.path.getsize(path)


if __name__ == "__main__":
    day = sys.argv[1] if len(sys.argv) > 1 else "2026-10-22"
    p, n = export_day(day)
    print(f"wrote {p} ({n/1e6:.1f} MB)")
