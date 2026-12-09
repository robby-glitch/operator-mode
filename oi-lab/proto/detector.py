"""detector.py -- OI-AT-EXTREMES, the causal detector (v2).

Every minute, after that minute's OI update: is price at the fresh extreme of the current swing leg (or of the last
30 minutes), and what are option writers doing at the two strikes bracketing price? Per side: dOI over W minutes,
x_norm, share, pct. One OI state word, one futures-flow word, one lean.

Live-safe by construction:
  * nothing uses data after minute m (the zigzag is causal: a pivot exists only once price has moved THR away)
  * normalisers do not need the strike's own history, which does not exist when price first arrives at a strike:
      share  = this band's positive dOI / all positive dOI on that side across the chain, same window
      pct    = dOI / OI at the start of the window
      x      = dOI / "normal ATM pace": today's causal median |dOI_W| at the ATM strike (>=4 samples), before that a
               prior from recent days with the SAME days-to-expiry bucket and the same time-of-day bucket
  * the first W minutes use a partial window (from the first snapshot) and say so

    python -X utf8 -I detector.py NIFTY 2026-10-22          # minute timeline at every fresh extreme
    python -X utf8 -I detector.py NIFTY 2026-10-22 pivots   # plus the ex-post pivots for reference
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I drops the script dir
from datetime import date
from oilab import *

W = 10            # minutes of OI change read (= ~10 exchange OI updates)
N = 30            # running-extreme lookback, minutes
FRESH = 5         # extreme must have been set within this many minutes
TOL_STEPS = 0.25  # "at the extreme" = within this fraction of a strike step
THR_PCT = 0.0018  # zigzag leg threshold as a fraction of spot (NIFTY ~40 pts at 22,600)
X_ON = 1.5        # x above which a side is "adding fast"
X_OFF = -1.0      # x below which a side is "unwinding fast"
TOD = ((OPEN_MIN, 10 * 60, "open"), (10 * 60, 13 * 60, "mid"), (13 * 60, CLOSE_MIN + 1, "late"))


def dte(day, expiry):
    """Trading days from `day` to `expiry` (weekdays only; holidays not known here -> [I])."""
    d, e = date.fromisoformat(day), date.fromisoformat(expiry)
    n = 0
    while d < e:
        d = date.fromordinal(d.toordinal() + 1)
        if d.weekday() < 5:
            n += 1
    return n


def dte_bucket(n):
    return "0" if n == 0 else "1" if n == 1 else "2+"


def tod_bucket(m):
    for lo, hi, name in TOD:
        if lo <= m < hi:
            return name
    return "late"


def doi_partial(ch, k, side, m, w):
    """OI change over (m-w, m]; if the start is before the first snapshot use the first available minute.
    Returns (d, minutes_actually_covered) or (None, 0)."""
    s = ch["legs"].get((k, side))
    if not s or m not in s:
        return None, 0
    start = None
    for mm in range(m - w, m):
        if mm in s:
            start = mm
            break
    if start is None or start == m:
        return None, 0
    return s[m]["oi"] - s[start]["oi"], m - start


def atm_pace_samples(ch, side, w=W, lo=OPEN_MIN + 15, hi=CLOSE_MIN, upto=None):
    xs = []
    for mm in ch["minutes"]:
        if mm % 5 or mm < lo or mm >= hi or (upto is not None and mm > upto):
            continue
        k = ch["atm"].get(mm)
        if k is None:
            continue
        d, cov = doi_partial(ch, k, side, mm, w)
        if d is not None and cov == w:
            xs.append(abs(d))
    return xs


def atm_baseline(ch, m, side, prior, w=W):
    """(normal ATM pace, source). Today's causal median once >= 4 samples exist, else the matched prior."""
    xs = atm_pace_samples(ch, side, w, upto=m - w)
    if len(xs) >= 4:
        return (median(xs) or 1.0), "today"
    p = prior.get((side, tod_bucket(m))) or prior.get((side, "mid"))
    return (p or 1.0), "prior"


_CACHE = {}


def prior_for(idx, day, expiry, n=3):
    """{(side, tod): median ATM pace} from the n most recent earlier days in the same DTE bucket (fallback: any)."""
    want = dte_bucket(dte(day, expiry))
    cands = []
    for d in reversed([d for d in days(idx) if d < day]):
        if d not in _CACHE:
            ch = load_chain(idx, d)
            _CACHE[d] = (dte_bucket(dte(d, ch["expiry"])) if ch["expiry"] else "?",
                         {(s, name): median(atm_pace_samples(ch, s, W, lo, hi))
                          for s in ("ce", "pe") for lo, hi, name in TOD})
        if _CACHE[d][0] == want:
            cands.append(d)
        if len(cands) >= n:
            break
    if not cands:
        cands = [d for d in days(idx) if d < day][-n:]
        for d in cands:
            if d not in _CACHE:
                ch = load_chain(idx, d)
                _CACHE[d] = ("?", {(s, name): median(atm_pace_samples(ch, s, W, lo, hi))
                                   for s in ("ce", "pe") for lo, hi, name in TOD})
    out = {}
    for key in {(s, name) for s in ("ce", "pe") for _, _, name in TOD}:
        out[key] = median([_CACHE[d][1].get(key) for d in cands])
    out["days"] = cands
    out["bucket"] = want
    return out


def leg_states(spot, thr):
    """Causal zigzag: for every minute, the state as known THEN:
    {m: (dirn, ext_m, ext_p, last_pivot_p, pivots_so_far)}; dirn 0 before the first leg confirms."""
    ms = sorted(spot)
    out = {}
    piv = []
    dirn = 0
    hi_m = lo_m = ms[0]
    hi_p = lo_p = spot[ms[0]]
    for m in ms:
        p = spot[m]
        if dirn == 0:
            if p > hi_p:
                hi_m, hi_p = m, p
            if p < lo_p:
                lo_m, lo_p = m, p
            if hi_p - lo_p >= thr:
                dirn = 1 if hi_m > lo_m else -1
                piv.append((lo_m, lo_p, "L", m) if dirn == 1 else (hi_m, hi_p, "H", m))
        elif dirn == 1:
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
        if dirn == 1:
            out[m] = (1, hi_m, hi_p, piv[-1][1] if piv else None, len(piv))
        elif dirn == -1:
            out[m] = (-1, lo_m, lo_p, piv[-1][1] if piv else None, len(piv))
        else:
            out[m] = (0, None, None, None, 0)
    return out, piv


def running_extreme(spot, m, n=N):
    H = L = mH = mL = None
    for mm in range(m - n + 1, m + 1):
        p = spot.get(mm)
        if p is None:
            continue
        if H is None or p > H:
            H, mH = p, mm
        if L is None or p < L:
            L, mL = p, mm
    return H, mH, L, mL


def side_read(ch, band, side, m, w, base):
    tot, oi0, cov_min, ok, per = 0, 0, w, False, {}
    for k in band:
        d, cov = doi_partial(ch, k, side, m, w)
        if d is None:
            continue
        ok = True
        tot += d
        per[k] = d
        cov_min = min(cov_min, cov)
        oi0 += oi_at(ch, k, side, m - cov, back=2) or 0
    if not ok:
        return None
    pos_all = 0
    for k in ch["strikes"]:
        d, _ = doi_partial(ch, k, side, m, w)
        if d and d > 0:
            pos_all += d
    scale = cov_min / w if cov_min else 1.0
    return {"doi": tot, "per": per, "cov": cov_min,
            "share": (max(tot, 0) / pos_all) if pos_all else 0.0,
            "pct": (tot / oi0) if oi0 else 0.0,
            "x": (tot / (base * scale)) if base else 0.0,
            "per_x": {k: (d / (base * scale) if base else 0.0) for k, d in per.items()}}


def rolling(side_read_, side, kind):
    """Writers rolling: on the defending side, the strike nearer the money unwinds fast while a strike further OTM adds
    fast in the same window. The band sum nets to ~0 and hides it (seen on BANKNIFTY 22 Oct 10:37: 55000 CE -59k,
    55200 CE +39k). Returns (from_k, to_k) or None."""
    if not side_read_:
        return None
    px = side_read_["per_x"]
    if len(px) < 2:
        return None
    # defending side rolls AWAY from price: calls roll up at a high, puts roll down at a low
    for k_from in px:
        for k_to in px:
            away = (k_to > k_from) if side == "ce" else (k_to < k_from)     # calls roll up, puts roll down
            if away and px[k_from] <= X_OFF and px[k_to] >= X_ON:
                return k_from, k_to
    return None


def classify(kind, ce, pe):
    cx = ce["x"] if ce else 0.0
    px = pe["x"] if pe else 0.0
    roll = rolling(ce, "ce", kind) if kind == "H" else rolling(pe, "pe", kind)
    if roll:
        return "ROLLING", (f"calls roll ho rahe {roll[0]}->{roll[1]} (writers moving up)" if kind == "H"
                           else f"puts roll ho rahe {roll[0]}->{roll[1]} (writers moving down)")
    if kind == "H":
        if cx >= X_ON and px >= X_ON:
            return "RANGE", "dono likh rahe (straddle)"
        if cx >= X_ON:
            return "DEFENDED", "calls likh rahe"
        if cx <= X_OFF and px >= X_ON:
            return "FRAGILE", "calls bhaag rahe, puts peeche se likh rahe"
        if cx <= X_OFF:
            return "COVERING", "calls bhaag rahe (short covering pop)"
        if px >= X_ON:
            return "CHASING", "puts likh rahe upar (late bulls)"
        return "QUIET", "OI chup -- flow decides"
    if px >= X_ON and cx >= X_ON:
        return "RANGE", "dono likh rahe (straddle)"
    if px >= X_ON:
        return "DEFENDED", "puts likh rahe"
    if px <= X_OFF and cx >= X_ON:
        return "PRESSING", "puts bhaag rahe, calls upar se likh rahe"
    if px <= X_OFF:
        return "CAPITULATE", "puts bhaag rahe (put writers running)"
    if cx <= X_OFF:
        return "FUEL", "calls cover ho rahe (squeeze fuel)"
    if cx >= X_ON:
        return "CHASING", "calls likh rahe neeche (pressing)"
    return "QUIET", "OI chup -- flow decides"


def flow_read(fut, ux, m, kind, w=W, roll=False):
    """Futures leg [M]: fut OI change over w and the Upstox 5-min bar delta of the bar holding m.
    Quadrant words: at a HIGH, OI up = new longs, OI down = short covering; at a LOW, OI up = new shorts,
    OI down = long liquidation. In the monthly roll week fut OI drifts down by construction -> labelled, not read.
    Delta sign = who was aggressive in that bar; `div` = this extreme bar's delta vs the previous bar's."""
    out = {"fut_doi": None, "delta": None, "vol": None, "quad": "?", "delta_word": "?", "div": None, "roll": roll}
    a, b = fut.get(m - w), fut.get(m)
    if a and b:
        d = b["oi"] - a["oi"]
        out["fut_doi"] = d
        thr = 0.0015 * b["oi"]            # 0.15% of fut OI over 10 min: below that call it flat
        if roll and d < 0:
            out["quad"] = "roll week (OI drift)"
        elif abs(d) < thr:
            out["quad"] = "fut OI flat"
        elif kind == "H":
            out["quad"] = "new longs" if d > 0 else "short covering"
        else:
            out["quad"] = "new shorts" if d > 0 else "long liquidation"
    bar = prev = None
    for r in ux:
        if r["m"] <= m:
            prev, bar = bar, r
        else:
            break
    if bar:
        out["delta"], out["vol"] = bar.get("delta"), bar.get("vol")
        if bar.get("vol"):
            r = bar["delta"] / bar["vol"]
            out["delta_word"] = ("buyers hitting" if r > 0.1 else "sellers hitting" if r < -0.1 else "delta thin")
        if prev and prev.get("delta") is not None and bar.get("delta") is not None:
            out["div"] = bar["delta"] - prev["delta"]
    return out


def lean(kind, state, flow):
    """One lean for the extreme: HOLD / BREAK-RISK / NEUTRAL (+BOUNCE / TRAP? at lows), with the reason.
    OI positioning is primary; the futures leg modifies it only where it clearly contradicts:
      at a HIGH  : 'new longs' + buyers hitting = defence being tested (NEUTRAL); covering/thin = fragile rally
      at a LOW   : 'new shorts' + sellers hitting = defence being tested (NEUTRAL); liquidation/thin = fragile fall"""
    q, dw = flow.get("quad"), flow.get("delta_word")
    if state == "ROLLING":
        return "NEUTRAL", "defence moved one strike: a wall that retreats is not a wall yet -- watch the new strike"
    if kind == "H":
        if state in ("DEFENDED", "RANGE"):
            if q == "new longs" and dw == "buyers hitting":
                return "NEUTRAL", "defence under test: new longs + buyers hitting"
            return "TOP HOLDS?", "writers defending" + ("; rally has no new longs" if q != "new longs" else "")
        if state in ("FRAGILE", "COVERING", "CHASING"):
            if q == "new longs" and dw == "buyers hitting":
                return "RALLY ON?", "no call defence + new longs + buyers hitting"
            if dw in ("sellers hitting", "delta thin") and q != "new longs":
                return "TOP HOLDS?", "no defence, but no new longs either: pop is covering / late bulls"
            return "NEUTRAL", "no call defence; flow mixed"
    else:
        if state in ("DEFENDED", "RANGE"):
            if q == "new shorts" and dw == "sellers hitting":
                return "NEUTRAL", "defence under test: new shorts + sellers hitting"
            return "LOW HOLDS?", "writers defending" + ("; fall has no new shorts" if q != "new shorts" else "")
        if state == "FUEL":
            return "BOUNCE?", "calls covering = squeeze fuel"
        if state in ("PRESSING", "CHASING"):
            if dw == "buyers hitting":
                return "TRAP?", "calls pressed into buying: squeeze fuel if the low holds"
            if dw == "sellers hitting" or q == "long liquidation":
                return "FALL ON?", "no put defence; calls pressing; sellers active"
            return "NEUTRAL", "no put defence; flow mixed"
        if state == "CAPITULATE":
            return "NEUTRAL", "put writers running: capitulation or continuation -- flow decides"
    return "NEUTRAL", "flow decides"


def detect(ch, fut, ux, idx, prior, w=W, roll=False):
    out = []
    step = STEP[idx]
    tol = TOL_STEPS * step
    spot = ch["spot"]
    thr = THR_PCT * spot[ch["minutes"][0]]
    legs, _ = leg_states(spot, thr)
    for m in ch["minutes"]:
        if m < OPEN_MIN + 3:
            continue
        S = spot[m]
        kinds = {}
        dirn, em, ep, lastp, _ = legs[m]
        if dirn == 1 and S >= ep - tol and m - em <= FRESH and lastp is not None and ep - lastp >= thr:
            kinds["H"] = (ep, em, "leg")
        if dirn == -1 and S <= ep + tol and m - em <= FRESH and lastp is not None and lastp - ep >= thr:
            kinds["L"] = (ep, em, "leg")
        H, mH, L, mL = running_extreme(spot, m)
        if "H" not in kinds and H is not None and S >= H - tol and m - mH <= FRESH:
            kinds["H"] = (H, mH, "30m")
        if "L" not in kinds and L is not None and S <= L + tol and m - mL <= FRESH:
            kinds["L"] = (L, mL, "30m")
        for kind, (ext, mext, how) in kinds.items():
            lo = int((ext // step) * step)
            # the three strikes nearest the extreme: the bracketing pair plus the nearer outer neighbour
            band = sorted([lo, lo + step, (lo - step) if (ext - lo) < (lo + step - ext) else (lo + 2 * step)])
            base_ce, src_ce = atm_baseline(ch, m, "ce", prior, w)
            base_pe, src_pe = atm_baseline(ch, m, "pe", prior, w)
            ce = side_read(ch, band, "ce", m, w, base_ce)
            pe = side_read(ch, band, "pe", m, w, base_pe)
            state, phrase = classify(kind, ce, pe)
            fl = flow_read(fut, ux, m, kind, w, roll)
            ln, why = lean(kind, state, fl)
            f = fut.get(m, {})
            out.append({"m": m, "t": hhmm(m), "kind": kind, "how": how, "spot": S, "fut": f.get("c"),
                        "ext": ext, "ext_m": mext, "band": band, "ce": ce, "pe": pe,
                        "state": state, "phrase": phrase, "flow": fl, "lean": ln, "why": why,
                        "base": {"ce": base_ce, "pe": base_pe, "src": src_ce if src_ce == src_pe else f"{src_ce}/{src_pe}"}})
    return out


def fwd(ch, m, kind, h):
    """Forward spot move after h minutes, signed so + means the extreme HELD."""
    for mm in (m + h, m + h - 1, m + h + 1):
        if mm in ch["spot"]:
            d = ch["spot"][mm] - ch["spot"][m]
            return -d if kind == "H" else d
    return None


def fmt_side(r):
    if not r:
        return "    ?                   "
    return f"{fmt_l(r['doi']):>7} {r['x']:5.1f}x {100*r['share']:3.0f}% {100*r['pct']:5.1f}%"


def run_day(idx, day):
    ch = load_chain(idx, day)
    fut = load_fut(idx, day)
    ux = load_ux(idx, day)
    prior = prior_for(idx, day, ch["expiry"])
    fe = fut_expiry(idx, day)
    roll = bool(fe) and dte(day, fe) <= 3          # monthly roll week: fut OI drifts down by construction
    return ch, fut, ux, prior, detect(ch, fut, ux, idx, prior, roll=roll)


if __name__ == "__main__":
    idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
    day = sys.argv[2] if len(sys.argv) > 2 else "2026-10-22"
    ch, fut, ux, prior, rows = run_day(idx, day)
    print(f"{idx} {day} expiry {ch['expiry']} DTE {dte(day, ch['expiry'])} (bucket {prior['bucket']}); "
          f"prior ATM pace W={W} from {prior['days']}: " +
          ", ".join(f"{s.upper()} {t} {fmt_l(prior[(s, t)])}" for s in ("ce", "pe") for t in ("open", "mid", "late")))
    print(f"{len(rows)} fresh-extreme minutes\n")
    print(" time  K how  spot     fut    band         CALLS dOI    x  share  pct     PUTS dOI    x  share  pct    STATE      fut dOI  quadrant          delta  who             LEAN        fwd15 fwd30  phrase [base]")
    last = None
    for r in rows:
        fl = r["flow"]
        f15, f30 = fwd(ch, r["m"], r["kind"], 15), fwd(ch, r["m"], r["kind"], 30)
        mark = "*" if (r["state"], r["kind"]) != last else " "
        last = (r["state"], r["kind"])
        print(f"{mark}{r['t']} {r['kind']} {r['how']:>3} {r['spot']:8.1f} {r['fut'] or 0:8.1f} {r['band'][0]}-{r['band'][1]} "
              f"{fmt_side(r['ce'])}  {fmt_side(r['pe'])}  {r['state']:<10} {fmt_l(fl['fut_doi']):>7}  {fl['quad']:<17} "
              f"{str(fl['delta']):>6}  {fl['delta_word']:<15} {r['lean']:<11} "
              f"{'' if f15 is None else round(f15):>5} {'' if f30 is None else round(f30):>5}  {r['phrase']} [{r['base']['src']}]")
    if "pivots" in sys.argv:
        print("\nEx-post pivots (causal zigzag, confirmed at) for reference:")
        _, piv = leg_states(ch["spot"], THR_PCT * ch["spot"][ch["minutes"][0]])
        for m, p, kind, cm in piv:
            print(f"  {hhmm(m)} {kind} {p:.1f} (confirmed {hhmm(cm)}, +{cm-m} min)")
