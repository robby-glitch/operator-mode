"""flowdet.py -- the order-flow detector at highs and lows (and in between), causal, from the 1-second book stream.

Same extremes as the OI detector (spot zigzag leg, fresh <= 5 min, or the 30-min running extreme) so the two legs are
read at the same minutes and can be combined. Every feature at minute m uses ticks up to the end of minute m.

Per minute (from flowlab.flow_minutes): vol, buy, sell, delta, cvd, trades, spread, imb5 (5-level book imbalance),
imb_book (whole-book tbq/tsq imbalance), aq5/bq5, oi, ladder, big prints, ask/bid pulls.

Flow state at a HIGH (mirror at a LOW):
  EXHAUST    the extreme minute(s) carry little volume and no net buying: buyers khatam
  DIVERGE    new price high, CVD below the previous swing high's CVD: upar bina kharidari
  ABSORB     buyers hitting hard, price not extending: kharidari pach rahi (resting sellers absorbing)
  INITIATIVE buyers hitting, price extending, futures OI rising: asli buyers (new longs)
  COVERING   buyers hitting, futures OI falling: short covering, no new longs
  STACK      ask side of the 5-level book >= 2x the bid side: upar deewar (resting sellers)
  PULL       ask depth pulled without trading: upar khaali (vacuum -> can run)
  QUIET      nothing to read

    python -X utf8 -I flowdet.py NIFTY 2026-10-22 [pivots]
    python -X utf8 -I flowdet.py study NIFTY           # population over every book day
"""
from __future__ import annotations

import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "proto"))
from collections import defaultdict
from oilab import load_chain, days, hhmm, median, STEP, OPEN_MIN, fut_expiry
from detector import leg_states, running_extreme, THR_PCT, FRESH, TOL_STEPS, fwd, dte
from flowlab import load_book, flow_minutes, book_days, LOT

W3 = 3            # minutes of tape read at the extreme
DR_ON = 0.30      # |delta| / vol over W3 above which one side is "hitting"
STACK_R = 2.0     # 5-level depth ratio for a stack
THIN = 0.5        # extreme-minute volume below this fraction of the leg's peak minute = thin


def feats(fm, m, w=W3):
    """Rolling W3 aggregates ending at m, plus the leg-free parts. None if the minute is missing."""
    if m not in fm:
        return None
    ms = [mm for mm in range(m - w + 1, m + 1) if mm in fm]
    vol = sum(fm[mm]["vol"] for mm in ms)
    delta = sum(fm[mm]["delta"] for mm in ms)
    buy = sum(fm[mm]["buy"] for mm in ms)
    sell = sum(fm[mm]["sell"] for mm in ms)
    hi = max(fm[mm]["h"] for mm in ms)
    lo = min(fm[mm]["l"] for mm in ms)
    f = fm[m]
    return {"vol": vol, "delta": delta, "buy": buy, "sell": sell, "dr": (delta / vol) if vol else 0.0,
            "v1": f["vol"], "d1": f["delta"], "cvd": f["cvd"], "hi": hi, "lo": lo, "c": f["c"],
            "imb5": f["imb5"] or 0.0, "aq5": (f["aq5"] or 0) / 1.0, "bq5": (f["bq5"] or 0) / 1.0,
            "ask_pull": sum(fm[mm]["ask_pull"] for mm in ms), "bid_pull": sum(fm[mm]["bid_pull"] for mm in ms),
            "oi": f["oi"], "big": [b for mm in ms for b in fm[mm]["big"]], "spread": f["spread"]}


def oi_quadrant(fm, m, kind, w=10, roll=False):
    a = fm.get(m - w)
    b = fm.get(m)
    if not a or not b or a["oi"] is None or b["oi"] is None:
        return "?", None
    d = b["oi"] - a["oi"]
    if roll and d < 0:
        return "roll week (OI drift)", d
    if abs(d) < 0.0015 * b["oi"]:
        return "fut OI flat", d
    if kind == "H":
        return ("new longs" if d > 0 else "short covering"), d
    return ("new shorts" if d > 0 else "long liquidation"), d


def typical_vol3(fm, m, w=W3):
    """Causal median of W3-minute volume over the day so far (>= 6 samples), else None."""
    xs = []
    for mm in range(OPEN_MIN + 3, m - w + 1):
        if mm in fm and mm % 3 == 0:
            xs.append(sum(fm[k]["vol"] for k in range(mm - w + 1, mm + 1) if k in fm))
    return median(xs) if len(xs) >= 6 else None


def classify(kind, f, leg_peak_v1, prev_ext_cvd, prev_ext_px, quad, typ, spot, extended):
    """One flow word + Hinglish phrase. `extended` = the extreme was set (or pushed) in THIS minute.
    Hitting + extended = the aggression is working (INITIATIVE / COVERING / LIQUIDATION / plain hitting);
    hitting + not extended = the aggression is being absorbed (ABSORB)."""
    thin = leg_peak_v1 and f["v1"] <= THIN * leg_peak_v1
    typ_ok = (typ is None) or (f["vol"] >= 0.5 * typ)
    real = (typ is None) or (f["v1"] >= typ / 3)          # this minute carried real volume
    if kind == "H":
        hitting = f["dr"] >= DR_ON and typ_ok
        diverge = prev_ext_cvd is not None and spot >= prev_ext_px and f["cvd"] < prev_ext_cvd
        stack = f["bq5"] > 0 and f["aq5"] >= STACK_R * f["bq5"]
        if thin and f["d1"] <= 0:
            return "EXHAUST", "buyers khatam (thin, no net buying at the high)"
        if extended and real and f["d1"] < 0 and not hitting:
            return "SELL-INTO", "upar bech rahe (new high on net selling)"
        if hitting and not extended:
            return "ABSORB", "kharidari pach rahi (buyers hitting, high not extending" + (", ask stacked)" if stack else ")")
        if diverge and not hitting:
            return "DIVERGE", "upar bina kharidari (new high, CVD lower)"
        if hitting and quad == "new longs":
            return "INITIATIVE", "asli buyers (new longs)"
        if hitting and quad == "short covering":
            return "COVERING", "short covering, no new longs"
        if hitting:
            return "BUYING", "buyers hitting, high extending"
        if f["ask_pull"] >= 2:
            return "PULL", "upar khaali (ask pulled, no trade)"
        if stack:
            return "STACK", "upar deewar (ask stacked)"
        if f["dr"] <= -DR_ON and typ_ok:
            return "SELLING", "sellers hitting at the high"
        return "QUIET", "tape chup"
    hitting = f["dr"] <= -DR_ON and typ_ok
    diverge = prev_ext_cvd is not None and spot <= prev_ext_px and f["cvd"] > prev_ext_cvd
    stack = f["aq5"] > 0 and f["bq5"] >= STACK_R * f["aq5"]
    if thin and f["d1"] >= 0:
        return "EXHAUST", "sellers khatam (thin, no net selling at the low)"
    if extended and real and f["d1"] > 0 and not hitting:
        return "BUY-INTO", "neeche kharid rahe (new low on net buying)"
    if hitting and not extended:
        return "ABSORB", "bikwali pach rahi (sellers hitting, low not extending" + (", bid stacked)" if stack else ")")
    if diverge and not hitting:
        return "DIVERGE", "neeche bina bikwali (new low, CVD higher)"
    if hitting and quad == "new shorts":
        return "INITIATIVE", "asli sellers (new shorts)"
    if hitting and quad == "long liquidation":
        return "LIQUIDATION", "long liquidation, no new shorts"
    if hitting:
        return "SELLING", "sellers hitting, low extending"
    if f["bid_pull"] >= 2:
        return "PULL", "neeche khaali (bid pulled, no trade)"
    if stack:
        return "STACK", "neeche deewar (bid stacked)"
    if f["dr"] >= DR_ON and typ_ok:
        return "BUYING", "buyers hitting at the low"
    return "QUIET", "tape chup"


def detect(idx, day, ch=None, fm=None):
    """Minute rows at fresh extremes, same extreme logic as the OI detector, with flow states."""
    ch = ch or load_chain(idx, day)
    if fm is None:
        fm = flow_minutes(idx, load_book(idx, day))
    spot = ch["spot"]
    step = STEP[idx]
    tol = TOL_STEPS * step
    thr = THR_PCT * spot[ch["minutes"][0]]
    legs, piv = leg_states(spot, thr)
    fe = fut_expiry(idx, day)
    roll = bool(fe) and dte(day, fe) <= 3
    out = []
    # per minute: the leg's peak 1-min volume so far (reset at each confirmed pivot), previous same-kind pivot's cvd/px
    leg_peak = 0.0
    last_npiv = 0
    prev_ext = {"H": None, "L": None}         # (price, cvd at that minute)
    for m in ch["minutes"]:
        if m not in fm:
            continue
        dirn, em, ep, lastp, npiv = legs[m]
        if npiv != last_npiv:                 # a pivot was just confirmed: remember its cvd, reset the leg peak
            p = piv[npiv - 1]
            prev_ext[p[2]] = (p[1], fm[p[0]]["cvd"] if p[0] in fm else None)
            leg_peak = 0.0
            last_npiv = npiv
        leg_peak = max(leg_peak, fm[m]["vol"])
        S = spot[m]
        kinds = {}
        if dirn == 1 and S >= ep - tol and m - em <= FRESH and lastp is not None and ep - lastp >= thr:
            kinds["H"] = (ep, em, "leg")
        if dirn == -1 and S <= ep + tol and m - em <= FRESH and lastp is not None and lastp - ep >= thr:
            kinds["L"] = (ep, em, "leg")
        H, mH, L, mL = running_extreme(spot, m)
        if "H" not in kinds and H is not None and S >= H - tol and m - mH <= FRESH:
            kinds["H"] = (H, mH, "30m")
        if "L" not in kinds and L is not None and S <= L + tol and m - mL <= FRESH:
            kinds["L"] = (L, mL, "30m")
        if not kinds:
            continue
        f = feats(fm, m)
        typ = typical_vol3(fm, m)
        for kind, (ext, mext, how) in kinds.items():
            quad, doi = oi_quadrant(fm, m, kind, roll=roll)
            pe = prev_ext[kind]
            extended = (mext == m)                    # the extreme was set in this minute
            state, phrase = classify(kind, f, leg_peak, pe[1] if pe else None, pe[0] if pe else None, quad, typ, S, extended)
            out.append({"m": m, "t": hhmm(m), "kind": kind, "how": how, "spot": S, "fut": f["c"], "ext": ext,
                        "state": state, "phrase": phrase, "quad": quad, "fut_doi": doi,
                        "vol3": f["vol"], "delta3": f["delta"], "dr": f["dr"], "v1": f["v1"], "d1": f["d1"], "cvd": f["cvd"],
                        "imb5": f["imb5"], "aq5": f["aq5"] / LOT[idx], "bq5": f["bq5"] / LOT[idx],
                        "pulls": f["ask_pull"] if kind == "H" else f["bid_pull"], "typ": typ, "leg_peak": leg_peak,
                        "prev_cvd": pe[1] if pe else None, "big": f["big"]})
    return out, ch, fm


def episodes(rows):
    eps, cur = [], None
    for r in rows:
        key = (r["kind"], r["state"])
        if cur and cur["key"] == key and r["m"] - cur["last"] <= 2:
            cur["last"] = r["m"]
            cur["n"] += 1
            continue
        cur = {"key": key, "first": r["m"], "last": r["m"], "n": 1, "row": r}
        eps.append(cur)
    return eps


def q(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return "-"
    n = len(xs)
    return f"n={n:3d} med {xs[n//2]:+6.0f} p25 {xs[n//4]:+6.0f} p75 {xs[3*n//4]:+6.0f} held>0 {sum(1 for x in xs if x > 0)}/{n}"


def study(idx):
    by_state = defaultdict(list)
    by_quad = defaultdict(list)
    by_both = defaultdict(list)
    cover = []
    for day in book_days(idx):
        if day >= "2026-10-23":
            continue
        try:
            rows, ch, fm = detect(idx, day)
        except Exception as e:                     # noqa: BLE001
            print(f"{day}: FAILED {type(e).__name__}: {e}")
            continue
        eps = episodes(rows)
        cover.append((day, len(fm), len(eps)))
        for e in eps:
            r = e["row"]
            f30 = fwd(ch, r["m"], r["kind"], 30)
            f15 = fwd(ch, r["m"], r["kind"], 15)
            by_state[(r["kind"], r["state"])].append((f15, f30))
            by_quad[(r["kind"], r["quad"])].append((f15, f30))
            by_both[(r["kind"], r["state"], r["quad"])].append(f30)
    print("coverage (day, minutes with ticks, episodes):")
    for c in cover:
        print("  ", *c, "  <-- partial" if c[1] < 340 else "")
    print(f"\n{len(cover)} days, {sum(c[2] for c in cover)} episodes\n\nBY FLOW STATE (first minute of episode; + = extreme held)")
    for k in sorted(by_state):
        v = by_state[k]
        print(f"  {k[0]} {k[1]:<11} 15m {q([x[0] for x in v])}")
        print(f"  {'':13} 30m {q([x[1] for x in v])}")
    print("\nBY FUT OI QUADRANT ALONE (30m)")
    for k in sorted(by_quad, key=str):
        print(f"  {k[0]} {str(k[1]):<22} {q([x[1] for x in by_quad[k]])}")
    print("\nSTATE x QUADRANT (30m, n>=12)")
    for k in sorted(by_both, key=str):
        if len(by_both[k]) >= 12:
            print(f"  {k[0]} {k[1]:<11} {str(k[2]):<22} {q(by_both[k])}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["study"]:
        study(sys.argv[2] if len(sys.argv) > 2 else "NIFTY")
        sys.exit()
    idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
    day = sys.argv[2] if len(sys.argv) > 2 else "2026-10-22"
    rows, ch, fm = detect(idx, day)
    print(f"{idx} {day}: {len(rows)} fresh-extreme minutes with tape")
    print(" time  K how  spot     fut     STATE       vol3  delta3   d/v   v1   d1    cvd   imb5  ask/bid5  pulls  fut OI quadrant      fwd15 fwd30  phrase")
    last = None
    for r in rows:
        f15, f30 = fwd(ch, r["m"], r["kind"], 15), fwd(ch, r["m"], r["kind"], 30)
        mark = "*" if (r["kind"], r["state"]) != last else " "
        last = (r["kind"], r["state"])
        print(f"{mark}{r['t']} {r['kind']} {r['how']:>3} {r['spot']:8.1f} {r['fut']:8.1f}  {r['state']:<10} {r['vol3']:5.0f} {r['delta3']:+6.0f} {r['dr']:+5.2f} {r['v1']:4.0f} {r['d1']:+5.0f} {r['cvd']:+6.0f} {r['imb5']:+5.2f} {r['aq5']:4.0f}/{r['bq5']:<4.0f} {r['pulls']:3d}   {r['quad']:<20} "
              f"{'' if f15 is None else round(f15):>5} {'' if f30 is None else round(f30):>5}  {r['phrase']}")
    if "pivots" in sys.argv:
        _, piv = leg_states(ch["spot"], THR_PCT * ch["spot"][ch["minutes"][0]])
        print("\npivots:", ", ".join(f"{hhmm(p[0])} {p[2]} {p[1]:.0f} (conf {hhmm(p[3])})" for p in piv))
