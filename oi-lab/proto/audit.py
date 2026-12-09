"""audit.py -- every OI / option read x variant, tested causally on the cached minute features (features.py).

Tune on the earlier days, report on the held-out later days. Nothing here looks forward except the outcome.

    python -X utf8 -I audit.py NIFTY                 # all cached days of the index -> audit_NIFTY.json + audit_NIFTY.md
    python -X utf8 -I audit.py NIFTY 2026-10-08      # smoke test on one cached day (both splits = that day)

Read kinds
  dir    : at minute m the read says UP (+1) / DOWN (-1) / nothing (0). Outcome = dir x (S[m+h] - S[m]).
           Base = the same direction mix applied at random minutes of the same days (so a read that fires UP
           on up-days is not credited for the day's drift).
  ext    : at a fresh high/low the read names a state. Outcome signed so + = the extreme HELD. Base = all fresh-extreme
           minutes of the same kind on the same days (QUIET included).
  state  : a regime label. Outcome = |S[m+h] - S[m]| (how much price moves) and continuation (sign(fwd) == sign(last 30 min)).
  level  : price touches a level from one side. Outcome signed so + = REJECTED (bounced). Base = touches of plain strike lines.
  day    : one read per day from the first hour -> afternoon direction (12:00 -> close) and VWAP crosses after 12:00.
  eod    : participant-wise OI (daily) -> next day's open-to-close direction.

Episodes: a read is sampled at the first minute it turns on and then every RESAMPLE minutes while it stays on.
"""
from __future__ import annotations

import csv
import glob
import json
import os
import statistics
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oilab import DATA, STEP, hhmm

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SPLIT = "2026-10-01"          # train: days < SPLIT ; holdout: days >= SPLIT
HORIZONS = (15, 30, 60)
RESAMPLE = 15
MIN_N = 30                    # episodes needed on the holdout before a verdict is more than "insufficient n"
PASS_HIT = 0.10               # hit-rate lift over base (30 min) needed to "earn a place"
PASS_MED = 0.00045            # median lift over base as a fraction of spot (NIFTY ~10 pts at 22,500)


# ---------------------------------------------------------------- load

def load_days(idx, only=None):
    docs = []
    for p in sorted(glob.glob(os.path.join(CACHE, f"feat_{idx}_*.json"))):
        day = os.path.basename(p)[len(f"feat_{idx}_"):-5]
        if day >= "2026-10-23":
            continue
        if only and day != only:
            continue
        with open(p, encoding="utf-8") as fh:
            d = json.load(fh)
        rows = d["rows"]
        by_m = {r["m"]: i for i, r in enumerate(rows)}
        d["by_m"] = by_m
        # outcomes
        for i, r in enumerate(rows):
            for h in HORIZONS:
                j = by_m.get(r["m"] + h) or by_m.get(r["m"] + h - 1) or by_m.get(r["m"] + h + 1)
                r[f"f{h}"] = (rows[j]["S"] - r["S"]) if j is not None else None
            j = by_m.get(r["m"] - 30) or by_m.get(r["m"] - 29) or by_m.get(r["m"] - 31)
            r["b30"] = (r["S"] - rows[j]["S"]) if j is not None else None
            j = by_m.get(r["m"] - 10) or by_m.get(r["m"] - 9)
            r["b10"] = (r["S"] - rows[j]["S"]) if j is not None else None
        docs.append(d)
    # prior-day levels (previous cached day of the same index)
    for a, b in zip(docs, docs[1:]):
        b["pdh"], b["pdl"], b["pdc"] = a["high"], a["low"], a["close"]
    return docs


def split(docs):
    return [d for d in docs if d["day"] < SPLIT], [d for d in docs if d["day"] >= SPLIT]


# ---------------------------------------------------------------- stats

def q(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0}
    xs.sort()
    n = len(xs)
    return {"n": n, "med": statistics.median(xs), "hit": sum(1 for x in xs if x > 0) / n,
            "p25": xs[n // 4], "p75": xs[(3 * n) // 4], "mean": sum(xs) / n}


def fmt(st, base=None):
    if not st or st.get("n", 0) == 0:
        return "n=0"
    s = f"n={st['n']} med {st['med']:+.0f} hit {100*st['hit']:.0f}%"
    if base and base.get("n"):
        s += f" (base {100*base['hit']:.0f}%, {base['med']:+.0f})"
    return s


# ---------------------------------------------------------------- helpers on rows

def cov_ok(r, k=3):
    return r.get("n_below", 0) >= k and r.get("n_above", 0) >= k


def sgn(x, thr=0.0):
    if x is None:
        return 0
    return 1 if x > thr else (-1 if x < -thr else 0)


def ratio_dir(x, lo, hi, contrarian):
    """x above hi / below lo -> a direction. Direct: high put mass = bullish (+1). Contrarian flips."""
    if x is None:
        return 0
    d = 1 if x > hi else (-1 if x < lo else 0)
    return -d if contrarian else d


def mins(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


# ---------------------------------------------------------------- the reads (declarative)
# each variant: (variant_name, fn(row, doc, ctx) -> value). Value semantics depend on kind.

def gen_dir_reads():
    R = []

    def add(rid, fam, name, hin, variants, note=""):
        R.append({"id": rid, "fam": fam, "name": name, "hin": hin, "kind": "dir", "variants": variants, "note": note})

    # --- PCR family ------------------------------------------------------------------------------------------------
    for field, lab in (("pcr", "window"), ("pcr2", "ATM+/-2"), ("pcr4", "ATM+/-4"), ("vpcr", "volume cum"), ("vpcr10", "volume 10m")):
        vs = []
        for lo, hi in ((0.7, 1.2), (0.8, 1.0), (0.5, 1.3)):
            for contra in (False, True):
                vs.append((f"{lab} {lo}/{hi} {'contrarian' if contra else 'direct'}",
                           (lambda f, lo, hi, contra: lambda r, d, c: ratio_dir(r.get(f), lo, hi, contra) if cov_ok(r) else 0)(field, lo, hi, contra)))
        add(f"PCR-{field}", "PCR", f"PCR level ({lab})", "put-call anupaat", vs,
            "direct: PCR high = puts written = support = bullish; contrarian: PCR high = crowded = bearish")
    # dPCR
    vs = []
    for w in (10, 30):
        for thr in (0.03, 0.06):
            for contra in (False, True):
                def f(r, d, c, w=w, thr=thr, contra=contra):
                    rows = d["rows"]
                    j = d["by_m"].get(r["m"] - w)
                    if j is None or r.get("pcr") is None or rows[j].get("pcr") is None or not cov_ok(r):
                        return 0
                    x = sgn(r["pcr"] - rows[j]["pcr"], thr)
                    return -x if contra else x
                vs.append((f"dPCR {w}m thr {thr} {'contrarian' if contra else 'direct'}", f))
    add("PCR-change", "PCR", "PCR change", "PCR badh/ghat raha", vs, "rising PCR = fresh put writing (direct bullish) / fresh put buying (contrarian)")

    # --- writer lead (dOI PE - dOI CE) ------------------------------------------------------------------------------
    vs = []
    for w in (5, 10, 15, 30):
        for thr in (0.2, 0.4, 0.6):
            for contra in (False, True):
                def f(r, d, c, w=w, thr=thr, contra=contra):
                    a, b = r.get(f"doi{w}_pe"), r.get(f"doi{w}_ce")
                    if a is None or b is None or (abs(a) + abs(b)) == 0:
                        return 0
                    x = (a - b) / (abs(a) + abs(b))
                    s = 1 if x > thr else (-1 if x < -thr else 0)
                    return -s if contra else s
                vs.append((f"W{w} thr {thr} {'contrarian' if contra else 'direct'}", f))
    for thr in (0.3, 0.5):
        for contra in (False, True):
            def f(r, d, c, thr=thr, contra=contra):
                a, b = r.get("doi30_pe"), r.get("doi30_ce")
                j = d["by_m"].get(r["m"] - 30)
                if a is None or b is None or j is None or (abs(a) + abs(b)) == 0:
                    return 0
                if abs(r["S"] - d["rows"][j]["S"]) > 0.0015 * r["S"]:        # price must be flat for a divergence
                    return 0
                x = (a - b) / (abs(a) + abs(b))
                s_ = 1 if x > thr else (-1 if x < -thr else 0)
                return -s_ if contra else s_
            vs.append((f"DIVERGENCE: W30 lead thr {thr} while price flat (<0.15%) {'contrarian' if contra else 'direct'}", f))
    add("WRITER-LEAD", "Flow", "Writer lead: which side adds more OI", "kaun likh raha", vs,
        "direct: puts adding faster than calls = put writers confident = bullish; contrarian: the adding side is the trapped side")

    # --- buildup classes at ATM+/-1 (premium x OI) -------------------------------------------------------------------
    vs = []
    for mn in (1, 2):
        for contra in (False, True):
            def f(r, d, c, mn=mn, contra=contra):
                bc, bp = r.get("bu_ce"), r.get("bu_pe")
                if not bc or not bp:
                    return 0
                bull = bp["SB"] + bc["LB"] + bp["LU"] + bc["SC"]      # put short buildup, call long buildup, put unwinding, call short covering
                bear = bc["SB"] + bp["LB"] + bc["LU"] + bp["SC"]
                s = 1 if bull - bear >= mn else (-1 if bear - bull >= mn else 0)
                return -s if contra else s
            vs.append((f"net classes >= {mn} {'contrarian' if contra else 'direct'}", f))
    for cls, side, dirn in (("SB", "ce", -1), ("SB", "pe", 1), ("LB", "ce", 1), ("LB", "pe", -1), ("SC", "ce", 1), ("SC", "pe", -1), ("LU", "ce", -1), ("LU", "pe", 1)):
        def f(r, d, c, cls=cls, side=side, dirn=dirn):
            b = r.get(f"bu_{side}")
            return dirn if (b and b[cls] >= 2) else 0
        vs.append((f"{side.upper()} {cls} >=2 of 3 (folklore direction)", f))
    add("BUILDUP", "Flow", "Four-class buildup on options (premium x OI)", "long/short buildup, covering, unwinding", vs,
        "folklore: CE short buildup = resistance = bearish, PE short buildup = support = bullish, LB = buyers aggressive")

    # --- delta-stripped residual: writers vs buyers ------------------------------------------------------------------
    vs = []
    for thr in (0.0, 2.0):
        for contra in (False, True):
            def f(r, d, c, thr=thr, contra=contra):
                s = 0
                for side, bull_if_writers in (("ce", -1), ("pe", 1)):
                    res, doi = r.get(f"resid10_{side}"), r.get(f"doi10_{side}")
                    if res is None or doi is None or doi <= 0:
                        continue
                    writers = res <= -thr
                    buyers = res >= thr
                    if writers:
                        s += bull_if_writers
                    elif buyers:
                        s -= bull_if_writers
                s = 1 if s > 0 else (-1 if s < 0 else 0)
                return -s if contra else s
            vs.append((f"resid thr {thr} {'contrarian' if contra else 'direct'}", f))
    add("RESIDUAL", "Flow", "OI up + premium residual (writers vs buyers)", "likh rahe ya kharid rahe", vs,
        "OI up and premium below its delta-implied path = writers initiated (calls: bearish, puts: bullish)")

    # --- OI spurt at a strike near price ----------------------------------------------------------------------------
    vs = []
    for share in (0.4, 0.6):
        for steps in (1, 2):
            for contra in (False, True):
                def f(r, d, c, share=share, steps=steps, contra=contra):
                    st = d["step"]
                    s = 0
                    k, sh = r.get("max10_ce"), r.get("share10_ce")
                    if k is not None and sh is not None and sh >= share and 0 <= k - r["S"] <= steps * st:
                        s -= 1
                    k, sh = r.get("max10_pe"), r.get("share10_pe")
                    if k is not None and sh is not None and sh >= share and 0 <= r["S"] - k <= steps * st:
                        s += 1
                    return -s if contra else s
                vs.append((f"share>={share} within {steps} step {'contrarian' if contra else 'direct'}", f))
    add("SPURT", "Flow", "OI spurt: one strike takes most of a side's new OI, near price", "ek strike pe bheed", vs,
        "direct: call spurt just above = fresh resistance; put spurt just below = fresh support")

    # --- fresh / new strike OI ---------------------------------------------------------------------------------------
    vs = []
    for steps in (1, 2):
        for contra in (False, True):
            def f(r, d, c, steps=steps, contra=contra):
                st = d["step"]
                s = 0
                k = r.get("fresh_ce")
                if k is not None and 0 <= k - r["S"] <= steps * st:
                    s -= 1
                k = r.get("fresh_pe")
                if k is not None and 0 <= r["S"] - k <= steps * st:
                    s += 1
                return -s if contra else s
            vs.append((f"fresh strike within {steps} step {'contrarian' if contra else 'direct'}", f))
    add("FRESH", "Positioning", "Fresh OI at a strike that was nearly empty at 09:15", "naya strike", vs,
        "the day's writers chose this strike: call side above = cap, put side below = floor")

    # --- walls: position inside [PutWall, CallWall]; migration; wall unwinding -----------------------------------------
    vs = []
    for edge in (0.15, 0.3):
        for contra in (False, True):
            def f(r, d, c, edge=edge, contra=contra):
                a, b = r.get("wall_pe"), r.get("wall_ce")
                if a is None or b is None or b <= a or not cov_ok(r):
                    return 0
                x = (r["S"] - a) / (b - a)
                s = 1 if x <= edge else (-1 if x >= 1 - edge else 0)
                return -s if contra else s
            vs.append((f"near wall edge {edge} {'bounce' if not contra else 'break'}", f))
    add("WALL-RANGE", "Walls", "Position inside the OI range [put wall, call wall]", "deewar ke paas", vs,
        "bounce: near the put wall = support = up; break: walls fail")
    vs = []
    for w in (15, 30):
        for contra in (False, True):
            def f(r, d, c, w=w, contra=contra):
                j = d["by_m"].get(r["m"] - w)
                if j is None or not cov_ok(r):
                    return 0
                p = d["rows"][j]
                s = 0
                if r.get("wall_ce") and p.get("wall_ce") and r["wall_ce"] > p["wall_ce"]:
                    s += 1
                if r.get("wall_ce") and p.get("wall_ce") and r["wall_ce"] < p["wall_ce"]:
                    s -= 1
                if r.get("wall_pe") and p.get("wall_pe") and r["wall_pe"] > p["wall_pe"]:
                    s += 1
                if r.get("wall_pe") and p.get("wall_pe") and r["wall_pe"] < p["wall_pe"]:
                    s -= 1
                s = 1 if s > 0 else (-1 if s < 0 else 0)
                return -s if contra else s
            vs.append((f"wall moved in last {w}m {'direct' if not contra else 'contrarian'}", f))
    add("WALL-SHIFT", "Walls", "Wall migration (call wall up / put wall up = bullish)", "deewar khisak rahi", vs,
        "MenthorQ shift rule; Indian 'OI shift'")
    vs = []
    for steps in (1, 2):
        for contra in (False, True):
            def f(r, d, c, steps=steps, contra=contra):
                st = d["step"]
                s = 0
                k, dd = r.get("wall_ce"), r.get("wall_ce_d10")
                if k is not None and dd is not None and 0 <= k - r["S"] <= steps * st:
                    s += (1 if dd < 0 else -1)          # wall unwinding near price = breakout up; building = cap
                k, dd = r.get("wall_pe"), r.get("wall_pe_d10")
                if k is not None and dd is not None and 0 <= r["S"] - k <= steps * st:
                    s += (-1 if dd < 0 else 1)
                s = 1 if s > 0 else (-1 if s < 0 else 0)
                return -s if contra else s
            vs.append((f"wall dOI10 near price ({steps} step) {'direct' if not contra else 'contrarian'}", f))
    add("WALL-UNWIND", "Walls", "Wall unwinding near price = breakout (Quantsapp); building = holds", "deewar toot rahi / ban rahi", vs)

    # --- OI-weighted strikes (Bhuyan-Chaudhury) --------------------------------------------------------------------------
    vs = []
    for contra in (False, True):
        def f(r, d, c, contra=contra):
            a, b = r.get("pws"), r.get("cws")
            if a is None or b is None or not cov_ok(r):
                return 0
            s = 1 if r["S"] < a else (-1 if r["S"] > b else 0)
            return -s if contra else s
        vs.append((f"outside [PWS,CWS] {'direct' if not contra else 'contrarian'}", f))
        def g(r, d, c, contra=contra):
            a, b = r.get("pws"), r.get("cws")
            if a is None or b is None or not cov_ok(r):
                return 0
            s = sgn((a + b) / 2 - r["S"], 0.002 * r["S"])
            return -s if contra else s
        vs.append((f"toward OI midpoint (>0.2%) {'direct' if not contra else 'contrarian'}", g))
    add("OI-WEIGHTED", "Positioning", "OI-weighted strikes / OI-implied range", "OI ka centre", vs)

    # --- max pain ----------------------------------------------------------------------------------------------------------
    vs = []
    for when in ("any", "expiry pm"):
        for thr in (0.002, 0.005):
            for contra in (False, True):
                def f(r, d, c, when=when, thr=thr, contra=contra):
                    if r.get("maxpain") is None or not cov_ok(r):
                        return 0
                    if when == "expiry pm" and not (d["dte"] == 0 and r["m"] >= 13 * 60):
                        return 0
                    s = sgn(r["maxpain"] - r["S"], thr * r["S"])
                    return -s if contra else s
                vs.append((f"{when} dist>{thr*100:.1f}% {'toward' if not contra else 'away'}", f))
    add("MAXPAIN", "Pinning", "Max pain pull", "max pain ki taraf", vs, "toward: price drifts to max pain; away: contrarian")

    # --- trapped inventory --------------------------------------------------------------------------------------------------
    vs = []
    for ratio in (2.0, 4.0):
        for contra in (False, True):
            def f(r, d, c, ratio=ratio, contra=contra):
                a, b = r.get("trap_ce") or 0, r.get("trap_pe") or 0
                if a + b < 2e5:
                    return 0
                s = 1 if a >= ratio * max(b, 1) else (-1 if b >= ratio * max(a, 1) else 0)
                return -s if contra else s
            vs.append((f"trapped ratio>={ratio} {'continuation' if not contra else 'reversal'}", f))
    add("TRAPPED", "Trapped", "Trapped inventory: OI written OTM now ITM", "fansa hua maal", vs,
        "continuation: trapped call writers cover = fuel upward; reversal: they are the ones who defend")

    # --- GEX / flip / DEX / vanna / charm (dealer vs writer conventions) -------------------------------------------------------
    vs = []
    for conv in ("dealer", "writer"):
        for thr in (0.002, 0.005):
            def f(r, d, c, conv=conv, thr=thr):
                fl = r.get("gflip")
                if fl is None or not cov_ok(r):
                    return 0
                s = sgn(r["S"] - fl, thr * r["S"])
                return s if conv == "dealer" else -s
            vs.append((f"{conv} conv, dist>{thr*100:.1f}%", f))
    add("GFLIP", "Dealer", "Gamma flip: above = positive gamma (dealer conv.)", "gamma palat level", vs,
        "dealer: above flip = supportive hedging = up-drift; writer: Indian writers are short gamma either side, so sign flips")
    vs = []
    for conv in ("dealer", "writer"):
        for thr in (0.05, 0.15):
            def f(r, d, c, conv=conv, thr=thr):
                vc, vp, div = r.get("vanna_ce"), r.get("vanna_pe"), None
                dc, dp = r.get("div10_ce"), r.get("div10_pe")
                if vc is None or vp is None or dc is None or dp is None:
                    return 0
                div = (dc + dp) / 2
                if abs(div) < thr:
                    return 0
                book = (vc - vp) if conv == "dealer" else -(vc + vp)       # dealer long calls short puts; writer short both
                # hedger delta change = book_vanna * dIV ; hedge flow = -that
                return -sgn(book * div)
            vs.append((f"{conv} conv, |dIV10|>{thr}", f))
    add("VANNA", "Dealer", "Vanna flow: IV change x vanna book -> hedge flow", "IV girne pe kharid", vs)
    vs = []
    for conv in ("dealer", "writer"):
        for when in ("any", "pm dte<=1"):
            def f(r, d, c, conv=conv, when=when):
                cc, cp = r.get("charm_ce"), r.get("charm_pe")
                if cc is None or cp is None:
                    return 0
                if when == "pm dte<=1" and not (d["dte"] <= 1 and r["m"] >= 13 * 60):
                    return 0
                book = (cc - cp) if conv == "dealer" else -(cc + cp)
                return -sgn(book)          # hedge flow = -(book delta drift)
            vs.append((f"{conv} conv, {when}", f))
    add("CHARM", "Dealer", "Charm flow: delta decay of the book -> hedge flow into close", "time decay ka hedge", vs)
    vs = []
    for conv in ("writer long = bullish", "writer long = sell futures"):
        for thr in (0.1, 0.3):
            def f(r, d, c, conv=conv, thr=thr):
                a, b = r.get("dex_ce"), r.get("dex_pe")
                if a is None or b is None or not cov_ok(r):
                    return 0
                writer = abs(b) - a                     # writer book delta: short puts (+), short calls (-)
                x = writer / (abs(b) + abs(a)) if (abs(b) + abs(a)) else 0
                s = sgn(x, thr)
                return s if conv.startswith("writer long = bullish") else -s
            vs.append((f"{conv}, |x|>{thr}", f))
    add("DEX", "Dealer", "Delta-weighted OI (writer book delta)", "writer ka delta", vs)
    vs = []
    for thr in (1.5, 3.0):
        for contra in (False, True):
            def f(r, d, c, thr=thr, contra=contra):
                # gamma tilt proxy: call gamma mass vs put gamma mass via dex? use oi_ce/oi_pe weighted by closeness: use pcr2 inverse
                x = r.get("pcr2")
                if x is None or x <= 0 or not cov_ok(r):
                    return 0
                tilt = 1 / x
                s = -1 if tilt > thr else (1 if tilt < 1 / thr else 0)
                return -s if contra else s
            vs.append((f"tilt thr {thr} {'contrarian' if contra else 'direct'}", f))
    add("TILT", "Dealer", "Call/put tilt near the money (SpotGamma tilt, contrarian at extremes)", "call-put jhukav", vs)

    # --- IV family --------------------------------------------------------------------------------------------------------------
    vs = []
    for w in (10, 30):
        for thr in (0.1, 0.3):
            for contra in (False, True):
                def f(r, d, c, w=w, thr=thr, contra=contra):
                    j = d["by_m"].get(r["m"] - w)
                    if j is None or r.get("iv") is None or d["rows"][j].get("iv") is None:
                        return 0
                    div = r["iv"] - d["rows"][j]["iv"]
                    dS = r["S"] - d["rows"][j]["S"]
                    if abs(div) < thr or abs(dS) < 0.001 * r["S"]:
                        return 0
                    # IV up with price up = buyers chasing (fade); IV down with price up = sellers confident (continue)
                    s = sgn(dS) * (-1 if div > 0 else 1)
                    return -s if contra else s
                vs.append((f"dIV{w} thr {thr} {'chase=fade' if not contra else 'chase=continue'}", f))
    add("IV-PRICE", "Vol", "IV change against the price move", "IV aur price saath ya ulta", vs)
    vs = []
    for fld_ in ("skew2", "skew25"):
        for thr in (0.3, 0.8):
            for contra in (False, True):
                def f(r, d, c, fld_=fld_, thr=thr, contra=contra):
                    j = d["by_m"].get(r["m"] - 30)
                    if j is None or r.get(fld_) is None or d["rows"][j].get(fld_) is None or not cov_ok(r):
                        return 0
                    s = -sgn(r[fld_] - d["rows"][j][fld_], thr)      # skew rising (puts richer) = bearish direct
                    return -s if contra else s
                vs.append((f"{fld_} 30m change thr {thr} {'direct' if not contra else 'contrarian (Chordia)'}", f))
    add("SKEW", "Vol", "Skew change (puts richer = bearish; Chordia: paid put buying = bullish)", "put mehenge ho rahe", vs)
    vs = []
    for contra in (False, True):
        def f(r, d, c, contra=contra):
            s = 0
            for side, bull_if_supply in (("pe", 1), ("ce", -1)):
                doi, div = r.get(f"doi10_{side}"), r.get(f"div10_{side}")
                if doi is None or div is None or doi <= 0 or abs(div) < 0.05:
                    continue
                s += bull_if_supply if div < 0 else -bull_if_supply     # OI up & IV down = supply (writers); OI up & IV up = demand
            s = 1 if s > 0 else (-1 if s < 0 else 0)
            return -s if contra else s
        vs.append((f"OI up x IV {'direct' if not contra else 'contrarian'}", f))
    add("IV-OI", "Vol", "IV vs OI per side: supply (writing) vs demand (buying)", "supply ya demand", vs)
    vs = []
    for mult in (0.8, 1.0, 1.25):
        for used in (0.8, 1.0):
            def f(r, d, c, mult=mult, used=used):
                st = r.get("straddle")
                if not st or r["m"] < 10 * 60 + 30:
                    return 0
                em = st / mult
                if (r["hi"] - r["lo"]) < used * em:
                    return 0
                # range used up: fade the day's direction
                return -sgn(r["S"] - d["open"], 0.001 * r["S"])
            vs.append((f"EM=straddle/{mult}, used>={used:.0%} -> fade", f))
    add("EM-USED", "Vol", "Expected move (straddle) used up -> fade", "range khatam", vs)
    vs = []
    for thr in (0.9, 0.8):
        def f(r, d, c, thr=thr):
            st, so = r.get("straddle"), r.get("strad_open")
            if not st or not so or r["m"] < 11 * 60:
                return 0
            if st / so < thr:                       # straddle decaying: sellers winning -> fade moves away from open
                return -sgn(r["S"] - d["open"], 0.002 * r["S"])
            if st / so > 1.1:                       # straddle expanding: trend -> continue
                return sgn(r["S"] - d["open"], 0.002 * r["S"])
            return 0
        vs.append((f"decay<{thr} fade / expand>1.1 continue", f))
    add("STRADDLE-DECAY", "Vol", "ATM straddle vs its open value", "straddle gal raha ya badh raha", vs)
    vs = []
    for thr in (5, 15):
        for contra in (False, True):
            def f(r, d, c, thr=thr, contra=contra):
                sy, fu = r.get("synth"), r.get("fut")
                if sy is None or fu is None:
                    return 0
                s = sgn(sy - fu, thr)              # options pricing richer than futures = calls rich / puts cheap = bullish direct
                return -s if contra else s
            vs.append((f"synth-fut > {thr} pts {'direct' if not contra else 'contrarian'}", f))
    add("PARITY", "Vol", "Synthetic future (K+C-P) vs futures", "option ka bhav vs future", vs,
        "Cremers-Weinbaum direct: calls rich = up; Muravyev: a parity gap is option mispricing, not a forecast")

    # --- futures quadrant & basis -----------------------------------------------------------------------------------------------
    vs = []
    for thr in (0.001, 0.002):
        for contra in (False, True):
            def f(r, d, c, thr=thr, contra=contra):
                doi, dpx, oi = r.get("fut_d10"), r.get("fut_dpx10"), r.get("fut_oi")
                if doi is None or dpx is None or not oi or (d["roll_week"] and doi < 0):
                    return 0
                if abs(doi) < thr * oi or abs(dpx) < 0.0005 * r["S"]:
                    return 0
                s = sgn(dpx) if doi > 0 else -sgn(dpx) * 0   # buildup continues; covering/unwinding: no call (0)
                return -s if contra else s
            vs.append((f"buildup thr {thr*100:.1f}% {'continuation' if not contra else 'contrarian'}", f))
        def g(r, d, c, thr=thr):
            doi, dpx, oi = r.get("fut_d10"), r.get("fut_dpx10"), r.get("fut_oi")
            if doi is None or dpx is None or not oi or (d["roll_week"] and doi < 0):
                return 0
            if abs(doi) < thr * oi or abs(dpx) < 0.0005 * r["S"]:
                return 0
            return -sgn(dpx) if doi < 0 else 0        # covering/unwinding = move without conviction -> fade
        vs.append((f"covering/unwinding thr {thr*100:.1f}% -> fade", g))
    add("FUT-QUAD", "Futures", "Futures price x OI quadrant (10 min)", "future mein naya maal ya bhaagna", vs)
    vs = []
    for w in (10, 30):
        for thr in (3, 8):
            for contra in (False, True):
                def f(r, d, c, w=w, thr=thr, contra=contra):
                    j = d["by_m"].get(r["m"] - w)
                    if j is None or r.get("fut") is None or d["rows"][j].get("fut") is None:
                        return 0
                    b1 = r["fut"] - r["S"]
                    b0 = d["rows"][j]["fut"] - d["rows"][j]["S"]
                    s = sgn(b1 - b0, thr * r["S"] / 22500)
                    return -s if contra else s
                vs.append((f"basis change {w}m > {thr} pts {'widen=bullish' if not contra else 'widen=bearish'}", f))
    add("BASIS", "Futures", "Basis (fut - spot) change", "future ka premium", vs)

    # --- key gamma strike as magnet / pin ----------------------------------------------------------------------------------------
    vs = []
    for steps in (2, 4):
        for contra in (False, True):
            def f(r, d, c, steps=steps, contra=contra):
                k = r.get("key_gamma_k")
                if k is None or not cov_ok(r):
                    return 0
                st = d["step"]
                dist = k - r["S"]
                if abs(dist) < 0.5 * st or abs(dist) > steps * st:
                    return 0
                s = sgn(dist)
                return -s if contra else s
            vs.append((f"within {steps} steps {'magnet' if not contra else 'repel'}", f))
    add("KEY-GAMMA", "Dealer", "Key gamma strike as magnet", "gamma ka chumbak", vs)

    # --- OI acceleration (both sides at ATM) ---------------------------------------------------------------------------------------
    vs = []
    for contra in (False, True):
        def f(r, d, c, contra=contra):
            j = d["by_m"].get(r["m"] - 10)
            if j is None:
                return 0
            p = d["rows"][j]
            a = (r.get("atm_d10_ce") or 0) + (r.get("atm_d10_pe") or 0)
            b = (p.get("atm_d10_ce") or 0) + (p.get("atm_d10_pe") or 0)
            if a <= 0 or a < 1.5 * max(b, 1):
                return 0
            s = sgn(r.get("b10"), 0.001 * r["S"])         # OI accelerating with the move: continuation
            return -s if contra else s
        vs.append((f"ATM OI accelerating x1.5 {'continuation' if not contra else 'reversal'}", f))
    add("OI-ACCEL", "Velocity", "OI acceleration at ATM with the move", "OI tez ho raha", vs)
    return R


def gen_state_reads():
    R = []

    def add(rid, fam, name, hin, fn, note=""):
        R.append({"id": rid, "fam": fam, "name": name, "hin": hin, "kind": "state", "fn": fn, "note": note})

    add("GEX-SIGN", "Dealer", "Signed GEX sign (dealer conv.)", "gamma + ya -",
        lambda r, d, c: ("pos" if r["gex"] > 0 else "neg") if r.get("gex") is not None and cov_ok(r) else None,
        "positive = pinning (smaller |move|, less continuation); negative = trend")
    add("GEX-ABS", "Dealer", "Absolute gamma concentration vs the day so far", "gamma kitna bhaari",
        lambda r, d, c: _rel_state(r, d, "gex_abs"), "high absolute gamma = pin candidate")
    add("GAMMA-HHI", "Positioning", "Gamma concentration (HHI)", "gamma ek jagah",
        lambda r, d, c: _rel_state(r, d, "gamma_hhi"))
    add("OI-HHI", "Positioning", "OI concentration (HHI, both sides)", "OI ek jagah",
        lambda r, d, c: _rel_state(r, d, "hhi_ce", "hhi_pe"))
    add("IV-REGIME", "Vol", "ATM IV vs its open (expanding / compressing)", "IV khul rahi / dab rahi",
        lambda r, d, c: (("expand" if r["iv"] / r["iv_open"] > 1.08 else "compress" if r["iv"] / r["iv_open"] < 0.93 else "flat")
                         if r.get("iv") and r.get("iv_open") else None))
    add("STRADDLE-REGIME", "Vol", "Straddle vs open (decay / expand)", "straddle gal raha / badh raha",
        lambda r, d, c: (("expand" if r["straddle"] / r["strad_open"] > 1.08 else "decay" if r["straddle"] / r["strad_open"] < 0.9 else "flat")
                         if r.get("straddle") and r.get("strad_open") and r["m"] >= 11 * 60 else None))
    add("EM-USED-STATE", "Vol", "Expected move used (straddle/0.8)", "range kitna use hua",
        lambda r, d, c: (("used>100%" if (r["hi"] - r["lo"]) > r["straddle"] / 0.8 else "used<50%" if (r["hi"] - r["lo"]) < 0.5 * r["straddle"] / 0.8 else "mid")
                         if r.get("straddle") and r["m"] >= 11 * 60 else None))
    add("CHURN", "Flow", "Volume/OI churn at the chain (both sides)", "ghoom-phir",
        lambda r, d, c: _rel_state(r, d, "churn_ce", "churn_pe"))
    add("VRP", "Vol", "ATM IV vs realised 30-min vol", "IV vs asli halchal",
        lambda r, d, c: _vrp_state(r, d))
    add("NEAR-KEY-GAMMA", "Dealer", "Within half a step of the key gamma strike", "gamma strike ke upar",
        lambda r, d, c: ("near" if r.get("key_gamma_k") is not None and abs(r["key_gamma_k"] - r["S"]) <= 0.5 * d["step"] else "far") if cov_ok(r) else None)
    add("NEAR-MAXPAIN-EXP", "Pinning", "Expiry afternoon, within one step of max pain", "max pain ke paas, expiry",
        lambda r, d, c: (("near" if abs(r["maxpain"] - r["S"]) <= d["step"] else "far") if (d["dte"] == 0 and r["m"] >= 13 * 60 and r.get("maxpain") is not None and cov_ok(r)) else None))
    add("OI-ACCEL-STATE", "Velocity", "ATM OI pace vs 10 min earlier", "OI tez ya dheemi",
        lambda r, d, c: _accel_state(r, d))
    add("ROLL-WEEK", "Futures", "Monthly roll week (futures OI drifting)", "roll ka hafta",
        lambda r, d, c: "roll" if d["roll_week"] else "normal")
    return R


def _rel_state(r, d, *fields):
    """high / low / mid relative to the day's own causal distribution (p75/p25 of the values seen so far)."""
    vals = []
    for f in fields:
        if r.get(f) is None:
            return None
    key = "_rel_" + "_".join(fields)
    hist = d.setdefault(key, [])
    x = sum(r[f] for f in fields)
    hist.append(x)
    if len(hist) < 30:
        return None
    s = sorted(hist[:-1])
    n = len(s)
    if x >= s[(3 * n) // 4]:
        return "high"
    if x <= s[n // 4]:
        return "low"
    return "mid"


def _vrp_state(r, d):
    if not r.get("iv"):
        return None
    rows, by_m = d["rows"], d["by_m"]
    rets = []
    for mm in range(r["m"] - 30, r["m"]):
        i, j = by_m.get(mm), by_m.get(mm + 1)
        if i is not None and j is not None and rows[i]["S"] > 0:
            rets.append((rows[j]["S"] - rows[i]["S"]) / rows[i]["S"])
    if len(rets) < 20:
        return None
    rv = statistics.pstdev(rets) * (375 * 252) ** 0.5 * 100
    ratio = r["iv"] / rv if rv > 0 else None
    if ratio is None:
        return None
    return "IV>>RV" if ratio > 1.5 else "IV<<RV" if ratio < 0.75 else "IV~RV"


def _accel_state(r, d):
    j = d["by_m"].get(r["m"] - 10)
    if j is None:
        return None
    p = d["rows"][j]
    a = abs(r.get("atm_d10_ce") or 0) + abs(r.get("atm_d10_pe") or 0)
    b = abs(p.get("atm_d10_ce") or 0) + abs(p.get("atm_d10_pe") or 0)
    if a == 0 and b == 0:
        return None
    return "accel" if a >= 1.5 * max(b, 1) else "decel" if b >= 1.5 * max(a, 1) else "steady"


# ---------------------------------------------------------------- extremes (the detector, re-run from the cache)

X_ON, X_OFF = 1.5, -1.0


def _dte_bucket(n):
    return "0" if n == 0 else "1" if n == 1 else "2+"


def _tod(m):
    return "open" if m < 10 * 60 else "mid" if m < 13 * 60 else "late"


def atm_prior(docs):
    """{(bucket, side, tod): median |atm_d10|} over all given docs (used as the prior for days without their own samples)."""
    acc = defaultdict(list)
    for d in docs:
        for r in d["rows"]:
            if r["m"] % 5:
                continue
            for sd in ("ce", "pe"):
                v = r.get(f"atm_d10_{sd}")
                if v is not None:
                    acc[(_dte_bucket(d["dte"]), sd, _tod(r["m"]))].append(abs(v))
    return {k: statistics.median(v) for k, v in acc.items() if v}


def ext_state(r, d, prior):
    """Returns (kind, state, cx, px, base_src) at a fresh extreme, else None. Baseline = today's causal median of
    |atm_d10| (>= 4 samples at 5-min grid, 10 min stale) else the matched prior."""
    if not r.get("ext"):
        return None
    kind = r["ext"]
    hist = d.setdefault("_atm_hist", {"ce": [], "pe": []})
    out = {}
    for sd in ("ce", "pe"):
        xs = [abs(v) for (mm, v) in hist[sd] if mm <= r["m"] - 10]
        if len(xs) >= 4:
            base, src = statistics.median(xs) or 1.0, "today"
        else:
            base, src = prior.get((_dte_bucket(d["dte"]), sd, _tod(r["m"]))) or prior.get((_dte_bucket(d["dte"]), sd, "mid")) or 1.0, "prior"
        bd = r.get(f"band_d10_{sd}")
        out[sd] = (bd / base) if bd is not None else 0.0
        out[sd + "_per"] = {int(k): v / base for k, v in (r.get(f"band_per_{sd}") or {}).items()}
        out[sd + "_src"] = src
    cx, px = out["ce"], out["pe"]
    roll = None
    per = out["ce_per"] if kind == "H" else out["pe_per"]
    for k1, x1 in per.items():
        for k2, x2 in per.items():
            away = (k2 > k1) if kind == "H" else (k2 < k1)
            if away and x1 <= X_OFF and x2 >= X_ON:
                roll = (k1, k2)
    if roll:
        state = "ROLLING"
    elif kind == "H":
        state = ("RANGE" if cx >= X_ON and px >= X_ON else "DEFENDED" if cx >= X_ON else "FRAGILE" if cx <= X_OFF and px >= X_ON
                 else "COVERING" if cx <= X_OFF else "CHASING" if px >= X_ON else "QUIET")
    else:
        state = ("RANGE" if px >= X_ON and cx >= X_ON else "DEFENDED" if px >= X_ON else "PRESSING" if px <= X_OFF and cx >= X_ON
                 else "CAPITULATE" if px <= X_OFF else "FUEL" if cx <= X_OFF else "CHASING" if cx >= X_ON else "QUIET")
    return kind, state, cx, px, out["ce_src"]


def record_atm(r, d):
    hist = d.setdefault("_atm_hist", {"ce": [], "pe": []})
    if r["m"] % 5 == 0:
        for sd in ("ce", "pe"):
            v = r.get(f"atm_d10_{sd}")
            if v is not None:
                hist[sd].append((r["m"], v))


def fut_word(r, d, kind):
    doi, oi = r.get("fut_d10"), r.get("fut_oi")
    if doi is None or not oi:
        q_ = "?"
    elif d["roll_week"] and doi < 0:
        q_ = "roll"
    elif abs(doi) < 0.0015 * oi:
        q_ = "flat"
    elif kind == "H":
        q_ = "new longs" if doi > 0 else "short covering"
    else:
        q_ = "new shorts" if doi > 0 else "long liquidation"
    bd, bv = r.get("bar_delta"), r.get("bar_vol")
    dw = "?" if (bd is None or not bv) else ("buyers" if bd / bv > 0.1 else "sellers" if bd / bv < -0.1 else "thin")
    return q_, dw


# ---------------------------------------------------------------- levels

def level_touches(d, tol_frac=0.0008, gap=15):
    """Events: price comes to a level from one side. Returns list of (m, level_name, side, rejected_sign_fn)."""
    rows, by_m = d["rows"], d["by_m"]
    st = d["step"]
    last = {}
    out = []
    for r in rows:
        S = r["S"]
        tol = tol_frac * S
        j = by_m.get(r["m"] - 5)
        if j is None:
            continue
        S5 = rows[j]["S"]
        levels = {"CE wall": r.get("wall_ce"), "PE wall": r.get("wall_pe"), "max pain": r.get("maxpain"), "gamma flip": r.get("gflip"),
                  "key gamma": r.get("key_gamma_k"), "CWS": r.get("cws"), "PWS": r.get("pws"), "fut VWAP(spot-adj)": None,
                  "PDH": d.get("pdh"), "PDL": d.get("pdl"), "PDC": d.get("pdc"), "day open": d["open"],
                  "fresh CE": r.get("fresh_ce"), "fresh PE": r.get("fresh_pe"), "strike line": round(S / st) * st}
        if r.get("vwap") is not None and r.get("fut") is not None:
            levels["fut VWAP(spot-adj)"] = r["vwap"] - (r["fut"] - S)
        for name, L in levels.items():
            if L is None:
                continue
            if abs(S - L) <= tol and abs(S5 - L) > 2 * tol:
                if r["m"] - last.get(name, -999) < gap:
                    continue
                last[name] = r["m"]
                side = "from below" if S5 < L else "from above"
                out.append((r, name, side))
    return out


# ---------------------------------------------------------------- day-type reads

def day_reads(d):
    """Features from the first hour -> predictions; outcomes from the afternoon. Returns dict or None (partial day)."""
    rows, by_m = d["rows"], d["by_m"]
    i10 = by_m.get(10 * 60 + 15) or by_m.get(10 * 60 + 16)
    i12 = by_m.get(12 * 60) or by_m.get(12 * 60 + 1)
    if i10 is None or i12 is None or mins(d["last"]) < 15 * 60 + 20:
        return None
    r10, r12, rl = rows[i10], rows[i12], rows[-1]
    morn = r12["S"] - d["open"]
    aft = rl["S"] - r12["S"]
    # VWAP crosses after 12:00 (futures vs futures VWAP where available, else spot vs running spot mean)
    crosses, prev = 0, None
    for r in rows[i12:]:
        if r.get("vwap") is not None and r.get("fut") is not None:
            s = sgn(r["fut"] - r["vwap"])
        else:
            s = None
        if s is None or s == 0:
            continue
        if prev is not None and s != prev:
            crosses += 1
        prev = s
    first_hour = rows[:i10 + 1]
    ce_add = sum((r.get("doi5_ce") or 0) for r in first_hour[::5])
    pe_add = sum((r.get("doi5_pe") or 0) for r in first_hour[::5])
    both = min(ce_add, pe_add) / max(max(ce_add, pe_add), 1) if max(ce_add, pe_add) > 0 else 0
    em = (r10["straddle"] / 0.8) if r10.get("straddle") else None
    out = {"day": d["day"], "dte": d["dte"], "morn": morn, "aft": aft, "cont": (sgn(morn) == sgn(aft)) if morn and aft else None,
           "crosses": crosses if prev is not None else None,
           "preds": {
               "writer-lead first hour (puts add more = up)": sgn(pe_add - ce_add, 0.2 * (abs(pe_add) + abs(ce_add) + 1)),
               "PCR window at 10:15 (>1 = up)": sgn((r10.get("pcr") or 1) - 1, 0.1) if cov_ok(r10) else 0,
               "fut quadrant 09:15-10:15 (buildup = continue)": (sgn(r10["fut"] - rows[0]["fut"]) if (r10.get("fut_oi") and rows[0].get("fut_oi") and r10["fut_oi"] > rows[0]["fut_oi"]) else 0) if (r10.get("fut") and rows[0].get("fut")) else 0,
               "morning direction (10:15) continues": sgn(r10["S"] - d["open"], 0.002 * d["open"]),
               "GEX sign at 10:15 (dealer: pos = fade morning)": (-sgn(r10["S"] - d["open"]) if r10.get("gex", 0) > 0 else sgn(r10["S"] - d["open"])) if r10.get("gex") is not None else 0,
               "EM used by 10:15 >60% (fade)": -sgn(r10["S"] - d["open"]) if (em and (r10["hi"] - r10["lo"]) > 0.6 * em) else 0,
           },
           "regime": {
               "both sides writing at open (RANGE open)": "range" if both >= 0.6 and max(ce_add, pe_add) > 0 else "one-sided",
               "GEX sign 10:15": ("pos" if r10["gex"] > 0 else "neg") if r10.get("gex") is not None else None,
               "EM used by 10:15": ("<30%" if (r10["hi"] - r10["lo"]) < 0.3 * em else ">60%" if (r10["hi"] - r10["lo"]) > 0.6 * em else "mid") if em else None,
               "IV 10:15 vs open": ("up" if r10["iv"] > 1.03 * r10["iv_open"] else "down" if r10["iv"] < 0.97 * r10["iv_open"] else "flat") if (r10.get("iv") and r10.get("iv_open")) else None,
               "DTE": _dte_bucket(d["dte"]),
           }}
    return out


# ---------------------------------------------------------------- participant (EOD)

def participant_reads(idx_docs):
    """NSE participant-wise OI (file dated D) -> next trading day's open-to-close spot direction (from the cache).
    Files: tapemap/data/participant (23 days on disk) + cache/participant (22 more fetched from nsearchives.nseindia.com
    on 23 Oct 2026; 14 Sep, 2 Oct, 20 Oct were 404 = holidays)."""
    files = sorted(set(glob.glob(os.path.join(DATA, "participant", "fao_participant_oi_*.csv")) +
                       glob.glob(os.path.join(CACHE, "participant", "fao_participant_oi_*.csv"))),
                   key=lambda p: os.path.basename(p)[-8:-4] + os.path.basename(p)[-10:-8] + os.path.basename(p)[-12:-10])
    seen = set()
    files = [p for p in files if not (os.path.basename(p) in seen or seen.add(os.path.basename(p)))]
    by_day = {d["day"]: d for d in idx_docs}
    days_sorted = sorted(by_day)
    rows = []
    prev = None
    for p in files:
        dd = os.path.basename(p)[len("fao_participant_oi_"):-4]
        day = f"{dd[4:8]}-{dd[2:4]}-{dd[0:2]}"
        rec = {}
        with open(p, encoding="utf-8", errors="replace") as fh:
            for line in csv.reader(fh):
                if line and line[0].strip() in ("Client", "DII", "FII", "Pro"):
                    try:
                        v = [int(x.replace(",", "").strip() or 0) for x in line[1:13]]
                    except ValueError:
                        continue
                    rec[line[0].strip()] = {"fl": v[0], "fs": v[1], "cl": v[4], "pl": v[5], "cs": v[6], "ps": v[7]}
        if not rec:
            continue
        nxt = next((x for x in days_sorted if x > day), None)
        if nxt is None or nxt not in by_day or (date.fromisoformat(nxt) - date.fromisoformat(day)).days > 4:
            continue
        nd = by_day[nxt]
        outcome = nd["close"] - nd["open"]
        f = {}
        for who in ("FII", "Client", "Pro", "DII"):
            if who in rec:
                r_ = rec[who]
                f[f"{who} fut net"] = r_["fl"] - r_["fs"]
                f[f"{who} opt stance"] = (r_["cl"] - r_["cs"]) - (r_["pl"] - r_["ps"])   # long-call-ish minus long-put-ish
        if prev:
            for k in list(f):
                if k in prev:
                    f["d " + k] = f[k] - prev[k]
        rows.append({"day": day, "next": nxt, "outcome": outcome, "f": f})
        prev = dict(f)
    return rows


# ---------------------------------------------------------------- run

def run(idx, only=None):
    docs = load_days(idx, only)
    if not docs:
        print("no cached days; run features.py first")
        return
    train, test = split(docs) if not only else (docs, docs)
    def cov_share(d):
        rows = d["rows"]
        return round(sum(1 for r in rows if cov_ok(r)) / len(rows), 2) if rows else 0
    report = {"idx": idx, "days": [(d["day"], d["dte"], d["n_min"], d["fut_src"], cov_share(d), d["rows"][0]["k_min"], d["rows"][0]["k_max"],
                                    min(r["n_below"] for r in d["rows"]), min(r["n_above"] for r in d["rows"])) for d in docs],
              "train_days": [d["day"] for d in train], "test_days": [d["day"] for d in test], "reads": []}
    spot_med = statistics.median(d["open"] for d in docs)
    pass_med_pts = PASS_MED * spot_med

    # ---------- base rates per day: direction-neutral sampled minutes ----------
    def sample_minutes(d):
        return [r for r in d["rows"] if r["m"] % 5 == 0 and r.get("f30") is not None]

    def base_for(dsets, dir_mix):
        """dir_mix: {day: {+1: n, -1: n}} -> base hit/median at 30 min for the same direction mix at random minutes."""
        per_h = {h: [] for h in HORIZONS}
        for d in dsets:
            mix = dir_mix.get(d["day"])
            if not mix:
                continue
            sm = sample_minutes(d)
            if not sm:
                continue
            for h in HORIZONS:
                vals = [r.get(f"f{h}") for r in sm if r.get(f"f{h}") is not None]
                if not vals:
                    continue
                for dirn, n in mix.items():
                    # expected contribution: each sampled minute weighted by n/len(vals)
                    w = n / len(vals)
                    per_h[h].extend([(dirn * v, w) for v in vals])
        out = {}
        for h, pairs in per_h.items():
            if not pairs:
                out[h] = {"n": 0}
                continue
            tot = sum(w for _, w in pairs)
            hit = sum(w for v, w in pairs if v > 0) / tot
            # weighted median
            pairs.sort()
            acc, med = 0.0, pairs[-1][0]
            for v, w in pairs:
                acc += w
                if acc >= tot / 2:
                    med = v
                    break
            out[h] = {"n": round(tot), "hit": hit, "med": med}
        return out

    # ---------- directional reads ----------
    for rd in gen_dir_reads():
        entry = {"id": rd["id"], "fam": rd["fam"], "name": rd["name"], "hin": rd["hin"], "kind": "dir", "note": rd.get("note", ""),
                 "n_variants": len(rd["variants"]), "variants": []}
        for vname, fn in rd["variants"]:
            res = {"variant": vname}
            for label, dset in (("train", train), ("test", test)):
                vals = {h: [] for h in HORIZONS}
                mix = defaultdict(lambda: defaultdict(int))
                for d in dset:
                    on_since = None
                    for r in d["rows"]:
                        v = fn(r, d, None)
                        if v == 0:
                            on_since = None
                            continue
                        if on_since is not None and on_since[0] == v and r["m"] - on_since[1] < RESAMPLE:
                            continue
                        on_since = (v, r["m"])
                        if r.get("f30") is None:
                            continue
                        mix[d["day"]][v] += 1
                        for h in HORIZONS:
                            if r.get(f"f{h}") is not None:
                                vals[h].append(v * r[f"f{h}"])
                base = base_for(dset, mix)
                res[label] = {h: q(vals[h]) for h in HORIZONS}
                res[label + "_base"] = base
            entry["variants"].append(res)
        _verdict(entry, pass_med_pts)
        report["reads"].append(entry)

    # ---------- state reads ----------
    for rd in gen_state_reads():
        entry = {"id": rd["id"], "fam": rd["fam"], "name": rd["name"], "hin": rd["hin"], "kind": "state", "note": rd.get("note", ""),
                 "n_variants": 1, "states": {}}
        for label, dset in (("train", train), ("test", test)):
            acc = defaultdict(lambda: {"abs30": [], "cont30": [], "abs60": []})
            base = {"abs30": [], "cont30": [], "abs60": []}
            for d in dset:
                for k in list(d):
                    if k.startswith("_rel_"):
                        del d[k]
                last_state, last_m = None, -999
                for r in d["rows"]:
                    s = rd["fn"](r, d, None)
                    if r["m"] % 5 == 0 and r.get("f30") is not None:
                        base["abs30"].append(abs(r["f30"]))
                        if r.get("b30"):
                            base["cont30"].append(1 if sgn(r["f30"]) == sgn(r["b30"]) else 0)
                        if r.get("f60") is not None:
                            base["abs60"].append(abs(r["f60"]))
                    if s is None:
                        last_state = None
                        continue
                    if s == last_state and r["m"] - last_m < RESAMPLE:
                        continue
                    last_state, last_m = s, r["m"]
                    if r.get("f30") is None:
                        continue
                    acc[s]["abs30"].append(abs(r["f30"]))
                    if r.get("b30"):
                        acc[s]["cont30"].append(1 if sgn(r["f30"]) == sgn(r["b30"]) else 0)
                    if r.get("f60") is not None:
                        acc[s]["abs60"].append(abs(r["f60"]))
            entry["states"][label] = {s: {"n": len(v["abs30"]), "abs30": statistics.median(v["abs30"]) if v["abs30"] else None,
                                          "abs60": statistics.median(v["abs60"]) if v["abs60"] else None,
                                          "cont30": (sum(v["cont30"]) / len(v["cont30"])) if v["cont30"] else None}
                                      for s, v in acc.items()}
            entry["states"][label + "_base"] = {"n": len(base["abs30"]), "abs30": statistics.median(base["abs30"]) if base["abs30"] else None,
                                                "abs60": statistics.median(base["abs60"]) if base["abs60"] else None,
                                                "cont30": (sum(base["cont30"]) / len(base["cont30"])) if base["cont30"] else None}
        report["reads"].append(entry)

    # ---------- extremes: detector states, strong, persistent, by DTE, futures leg ----------
    prior_train = atm_prior(train)
    ext_entry = {"id": "EXT-STATES", "fam": "Extremes", "name": "OI state at the fresh extreme (detector v2, re-run from cache)",
                 "hin": "high/low pe OI kya kar raha", "kind": "ext", "n_variants": 1, "tables": {}}
    fut_entry = {"id": "EXT-FUT", "fam": "Extremes", "name": "Futures leg at the fresh extreme (quadrant x who is hitting)",
                 "hin": "future kya kar raha high/low pe", "kind": "ext", "n_variants": 1, "tables": {}}
    combo_entry = {"id": "EXT-COMBO", "fam": "Extremes", "name": "OI state x futures leg at the extreme",
                   "hin": "OI aur future milke", "kind": "ext", "n_variants": 1, "tables": {}}
    strong_entry = {"id": "EXT-STRONG", "fam": "Extremes", "name": "Strong defence (x>=3, share>=50%) / strong unwind (x<=-2)",
                    "hin": "zor se likh rahe / zor se bhaag rahe", "kind": "ext", "n_variants": 1, "tables": {}}
    dte_entry = {"id": "EXT-DTE", "fam": "Extremes", "name": "DEFENDED at the extreme by days to expiry",
                 "hin": "expiry ke paas defence", "kind": "ext", "n_variants": 1, "tables": {}}
    for label, dset in (("train", train), ("test", test)):
        prior = prior_train
        t_state = defaultdict(list)
        t_fut = defaultdict(list)
        t_combo = defaultdict(list)
        t_strong = defaultdict(list)
        t_dte = defaultdict(list)
        base = defaultdict(list)
        for d in dset:
            d.pop("_atm_hist", None)
            last_key, last_m = None, -999
            for r in d["rows"]:
                record_atm(r, d)
                es = ext_state(r, d, prior)
                if es is None:
                    last_key = None
                    continue
                kind, state, cx, px, src = es
                key = (kind, state)
                if key == last_key and r["m"] - last_m <= 2:
                    last_m = r["m"]
                    continue
                last_key, last_m = key, r["m"]
                f30 = r.get("f30")
                if f30 is None:
                    continue
                held = -f30 if kind == "H" else f30
                base[kind].append(held)
                t_state[key].append(held)
                qw, dw = fut_word(r, d, kind)
                t_fut[(kind, qw, dw)].append(held)
                t_combo[(kind, state, qw, dw)].append(held)
                side_x = cx if kind == "H" else px
                side_share = r.get("band_share_ce" if kind == "H" else "band_share_pe") or 0
                if side_x >= 3 and side_share >= 0.5 and state in ("DEFENDED", "RANGE"):
                    t_strong[(kind, "strong defence")].append(held)
                if side_x <= -2 and state in ("COVERING", "FRAGILE", "CAPITULATE", "PRESSING"):
                    t_strong[(kind, "strong unwind")].append(held)
                if state == "DEFENDED":
                    t_dte[(kind, _dte_bucket(d["dte"]))].append(held)
        def tab(tbl, min_n=10):
            return {" | ".join(map(str, k)): q(v) for k, v in sorted(tbl.items(), key=str) if len(v) >= min_n}
        ext_entry["tables"][label] = tab(t_state, 5)
        ext_entry["tables"][label + "_base"] = {k: q(v) for k, v in base.items()}
        fut_entry["tables"][label] = tab(t_fut, 10)
        fut_entry["tables"][label + "_base"] = {k: q(v) for k, v in base.items()}
        combo_entry["tables"][label] = tab(t_combo, 12)
        combo_entry["tables"][label + "_base"] = {k: q(v) for k, v in base.items()}
        strong_entry["tables"][label] = tab(t_strong, 5)
        strong_entry["tables"][label + "_base"] = {k: q(v) for k, v in base.items()}
        dte_entry["tables"][label] = tab(t_dte, 5)
        dte_entry["tables"][label + "_base"] = {k: q(v) for k, v in base.items()}
    report["reads"] += [ext_entry, fut_entry, combo_entry, strong_entry, dte_entry]

    # ---------- levels ----------
    lv_entry = {"id": "LEVELS", "fam": "Levels", "name": "Touch of a level -> rejected (+) or broken (-), 30 min",
                "hin": "level pe aake palta ya toda", "kind": "level", "n_variants": 1, "tables": {}}
    for label, dset in (("train", train), ("test", test)):
        acc = defaultdict(list)
        for d in dset:
            for r, name, side in level_touches(d):
                f30 = r.get("f30")
                if f30 is None:
                    continue
                rej = -f30 if side == "from below" else f30
                acc[(name, side)].append(rej)
                acc[(name, "both")].append(rej)
        lv_entry["tables"][label] = {" | ".join(k): q(v) for k, v in sorted(acc.items()) if len(v) >= 8}
    report["reads"].append(lv_entry)

    # ---------- day type ----------
    dy_entry = {"id": "DAY-TYPE", "fam": "Day type", "name": "First hour -> afternoon (12:00 -> close) direction and VWAP crosses",
                "hin": "subah se dopahar ka andaza", "kind": "day", "n_variants": 1, "tables": {}}
    for label, dset in (("train", train), ("test", test)):
        drs = [x for x in (day_reads(d) for d in dset) if x]
        preds = defaultdict(list)
        regs = defaultdict(lambda: {"cont": [], "crosses": [], "aft_abs": []})
        for x in drs:
            for name, p in x["preds"].items():
                if p and x["aft"]:
                    preds[name].append(p * x["aft"])
            for name, s in x["regime"].items():
                if s is None:
                    continue
                key = f"{name} = {s}"
                if x["cont"] is not None:
                    regs[key]["cont"].append(1 if x["cont"] else 0)
                if x["crosses"] is not None:
                    regs[key]["crosses"].append(x["crosses"])
                regs[key]["aft_abs"].append(abs(x["aft"]))
        base_cont = [1 if x["cont"] else 0 for x in drs if x["cont"] is not None]
        base_cross = [x["crosses"] for x in drs if x["crosses"] is not None]
        dy_entry["tables"][label] = {
            "n_days": len(drs),
            "base": {"cont": (sum(base_cont) / len(base_cont)) if base_cont else None,
                     "crosses_med": statistics.median(base_cross) if base_cross else None,
                     "aft_abs_med": statistics.median([abs(x["aft"]) for x in drs]) if drs else None},
            "preds": {k: q(v) for k, v in preds.items()},
            "regimes": {k: {"n": len(v["aft_abs"]), "cont": (sum(v["cont"]) / len(v["cont"])) if v["cont"] else None,
                            "crosses_med": statistics.median(v["crosses"]) if v["crosses"] else None,
                            "aft_abs_med": statistics.median(v["aft_abs"])} for k, v in regs.items()},
        }
    report["reads"].append(dy_entry)

    # ---------- participant EOD ----------
    pr = participant_reads(docs)
    pe_entry = {"id": "PARTICIPANT", "fam": "Participant", "name": "NSE participant-wise OI (EOD) -> next day open-to-close",
                "hin": "FII/Client/Pro kal kya karenge", "kind": "eod", "n_variants": 1, "tables": {}}
    acc = defaultdict(list)
    for x in pr:
        for k, v in x["f"].items():
            s = sgn(v)
            if s:
                acc[k + " (sign -> next day direct)"].append(s * x["outcome"])
                acc[k + " (sign -> next day contrarian)"].append(-s * x["outcome"])
    pe_entry["tables"]["all (no split: n too small)"] = {k: q(v) for k, v in sorted(acc.items())}
    pe_entry["tables"]["n_files"] = len(pr)
    report["reads"].append(pe_entry)

    # ---------- special tables: straddle decay curve, expiry last-30, Baltussen, IV percentile, sticky strike ----------
    sp_entry = {"id": "SPECIAL", "fam": "Special", "name": "Straddle decay curve by DTE; realised range 15:00-15:29 by DTE; "
                "last-30-min hedging momentum by GEX sign; IV-open percentile; sticky-strike slope", "hin": "expiry ki ghadi, aakhri 30 min",
                "kind": "special", "n_variants": 1, "tables": {}}
    for label, dset in (("train", train), ("test", test)):
        decay = defaultdict(lambda: defaultdict(list))        # dte bucket -> hhmm -> straddle/open
        last30 = defaultdict(list)                            # dte bucket -> range 15:00-15:29
        balt = defaultdict(list)                              # gex sign -> sign(day so far at 14:45) x (15:25-14:45)
        sticky = []                                           # per day slope of dIV_atm (pts) per 1% spot move
        for d in dset:
            rows, by_m = d["rows"], d["by_m"]
            b = _dte_bucket(d["dte"])
            for r in rows:
                if r.get("straddle") and r.get("strad_open") and r["m"] % 30 == 0:
                    decay[b][r["t"]].append(r["straddle"] / r["strad_open"])
            seg = [r["S"] for r in rows if r["m"] >= 15 * 60]
            if len(seg) >= 20:
                last30[b].append(max(seg) - min(seg))
            i1, i2 = by_m.get(14 * 60 + 45), by_m.get(15 * 60 + 25) or by_m.get(15 * 60 + 24)
            if i1 is not None and i2 is not None and rows[i1].get("gex") is not None:
                sofar = rows[i1]["S"] - d["open"]
                if abs(sofar) > 0.001 * d["open"]:
                    balt["gex " + ("pos" if rows[i1]["gex"] > 0 else "neg")].append(sgn(sofar) * (rows[i2]["S"] - rows[i1]["S"]))
                    balt["all"].append(sgn(sofar) * (rows[i2]["S"] - rows[i1]["S"]))
            xs, ys = [], []
            for r in rows[::10]:
                j = by_m.get(r["m"] - 10)
                if j is None or not r.get("iv") or not rows[j].get("iv"):
                    continue
                xs.append(100 * (r["S"] - rows[j]["S"]) / rows[j]["S"])
                ys.append(r["iv"] - rows[j]["iv"])
            if len(xs) >= 10:
                mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
                vx = sum((x - mx) ** 2 for x in xs)
                if vx > 0:
                    sticky.append(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vx)
        sp_entry["tables"][label] = {
            "straddle/open by DTE and time (median)": {b: {t: round(statistics.median(v), 3) for t, v in sorted(tv.items())} for b, tv in decay.items()},
            "realised range 15:00-15:29 by DTE (median pts, n)": {b: (round(statistics.median(v)), len(v)) for b, v in last30.items()},
            "Baltussen: sign(day so far @14:45) x move 14:45->15:25 by GEX sign": {k: q(v) for k, v in balt.items()},
            "sticky-strike slope: dIV_atm (vol pts) per +1% spot, per day": q(sticky),
        }
    # IV-open percentile vs earlier cached days -> afternoon |move| (day regime)
    ivp = defaultdict(list)
    hist = []
    for d in docs:
        r3 = d["rows"][3] if len(d["rows"]) > 3 else None
        x = day_reads(d)
        if r3 and r3.get("iv_open"):
            if len(hist) >= 5 and x:
                pct = sum(1 for h in hist if h < r3["iv_open"]) / len(hist)
                ivp[("holdout" if d["day"] >= SPLIT else "train", "IV open pct>=0.8" if pct >= 0.8 else "IV open pct<=0.2" if pct <= 0.2 else "mid")].append(abs(x["aft"]))
            hist.append(r3["iv_open"])
    sp_entry["tables"]["IV-open percentile (vs earlier days) -> median |afternoon move|"] = {" | ".join(k): (round(statistics.median(v)), len(v)) for k, v in sorted(ivp.items())}
    report["reads"].append(sp_entry)

    # ---------- write ----------
    with open(os.path.join(OUT, f"audit_{idx}.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=0, default=str)
    md = render_md(report, pass_med_pts)
    with open(os.path.join(OUT, f"audit_{idx}.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md[:6000])
    print(f"... written audit_{idx}.md / .json ({len(report['reads'])} reads)")
    return report


def _verdict(entry, pass_med_pts):
    """Pick the best variant on TRAIN (hit lift at 30 min with n>=MIN_N), judge it on TEST. Also record how many variants."""
    best, best_lift = None, None
    for v in entry["variants"]:
        tr, tb = v["train"][30], v["train_base"][30]
        if tr.get("n", 0) < MIN_N or not tb.get("n"):
            continue
        lift = (tr["hit"] - tb["hit"]) + (tr["med"] - tb["med"]) / max(pass_med_pts * 20, 1)
        if best_lift is None or lift > best_lift:
            best, best_lift = v, lift
    entry["best_train_variant"] = best["variant"] if best else None
    if not best:
        entry["verdict"] = "insufficient n (train)"
        return
    te, tb = best["test"][30], best["test_base"][30]
    if te.get("n", 0) < MIN_N or not tb.get("n"):
        entry["verdict"] = "insufficient n (holdout)"
        return
    hit_lift, med_lift = te["hit"] - tb["hit"], te["med"] - tb["med"]
    trl = best["train"][30]["hit"] - best["train_base"][30]["hit"]
    entry["holdout"] = {"n": te["n"], "hit": te["hit"], "base_hit": tb["hit"], "med": te["med"], "base_med": tb["med"],
                        "hit_lift": hit_lift, "med_lift": med_lift, "train_hit_lift": trl}
    if hit_lift >= PASS_HIT and med_lift >= pass_med_pts and trl > 0:
        entry["verdict"] = "EARNS A PLACE (hypothesis; forward pass bar applies)"
    elif hit_lift >= PASS_HIT / 2 and med_lift > 0 and trl > 0:
        entry["verdict"] = "weak lead (watch forward)"
    elif hit_lift <= -PASS_HIT / 2 and trl > 0:
        entry["verdict"] = "inverts on holdout (noise)"
    else:
        entry["verdict"] = "noise"


def render_md(rep, pass_med_pts):
    L = [f"# audit_{rep['idx']} -- reads x variants, train (< {SPLIT}) / holdout (>= {SPLIT})", ""]
    L.append(f"days: {len(rep['days'])} (train {len(rep['train_days'])}, holdout {len(rep['test_days'])}); "
             f"pass bar on holdout: n>={MIN_N}, hit lift >= {PASS_HIT:.0%}, median lift >= {pass_med_pts:.0f} pts at 30 min, same sign on train.")
    L.append("")
    L.append("| day | DTE | minutes | fut source | minutes with >=3 strikes each side | window at open | min strikes below / above spot |")
    L.append("|---|---|---|---|---|---|---|")
    for d in rep["days"]:
        L.append(f"| {d[0]} | {d[1]} | {d[2]}{' (partial)' if d[2] < 340 else ''} | {d[3]} | {100*d[4]:.0f}% | {d[5]}-{d[6]} | {d[7]} / {d[8]} |")
    L.append("")
    L.append("## Directional reads (dir x forward spot move; base = same direction mix at random minutes of the same days)")
    for e in rep["reads"]:
        if e["kind"] != "dir":
            continue
        L.append(f"\n### {e['id']} -- {e['name']} ({e['fam']}) · {e['hin']}")
        if e.get("note"):
            L.append(f"_{e['note']}_  ")
        L.append(f"variants tried: {e['n_variants']}; best on train: **{e.get('best_train_variant')}**; verdict: **{e.get('verdict')}**")
        if e.get("holdout"):
            h = e["holdout"]
            L.append(f"holdout 30 min: n={h['n']} hit {100*h['hit']:.0f}% vs base {100*h['base_hit']:.0f}% ({100*h['hit_lift']:+.0f} pts), "
                     f"median {h['med']:+.0f} vs {h['base_med']:+.0f} ({h['med_lift']:+.0f} pts); train hit lift {100*h['train_hit_lift']:+.0f} pts")
        L.append("")
        L.append("| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |")
        L.append("|---|---|---|---|---|---|---|")
        for v in e["variants"]:
            cells = []
            for lab in ("train", "test"):
                for h in HORIZONS:
                    cells.append(fmt(v[lab][h], v[lab + "_base"][h]))
            L.append(f"| {v['variant']} | " + " | ".join(cells) + " |")
    L.append("\n## State reads (median |move| 30/60 min and continuation rate vs all minutes)")
    for e in rep["reads"]:
        if e["kind"] != "state":
            continue
        L.append(f"\n### {e['id']} -- {e['name']} ({e['fam']}) · {e['hin']}")
        if e.get("note"):
            L.append(f"_{e['note']}_  ")
        L.append("| split | state | n | med abs 30 | med abs 60 | continuation 30 |")
        L.append("|---|---|---|---|---|---|")
        for lab in ("train", "test"):
            b = e["states"].get(lab + "_base", {})
            L.append(f"| {lab} | ALL (base) | {b.get('n')} | {_f(b.get('abs30'))} | {_f(b.get('abs60'))} | {_p(b.get('cont30'))} |")
            for s, v in sorted(e["states"].get(lab, {}).items(), key=str):
                L.append(f"| {lab} | {s} | {v['n']} | {_f(v['abs30'])} | {_f(v['abs60'])} | {_p(v['cont30'])} |")
    L.append("\n## Extremes (fresh high/low; + = the extreme held at 30 min)")
    for e in rep["reads"]:
        if e["kind"] != "ext":
            continue
        L.append(f"\n### {e['id']} -- {e['name']} · {e['hin']}")
        L.append("| split | key | n | median | p25 | p75 | held>0 |")
        L.append("|---|---|---|---|---|---|---|")
        for lab in ("train", "test"):
            for k, v in e["tables"].get(lab + "_base", {}).items():
                L.append(f"| {lab} | BASE {k} | {v['n']} | {_f(v.get('med'))} | {_f(v.get('p25'))} | {_f(v.get('p75'))} | {_p(v.get('hit'))} |")
            for k, v in e["tables"].get(lab, {}).items():
                L.append(f"| {lab} | {k} | {v['n']} | {_f(v.get('med'))} | {_f(v.get('p25'))} | {_f(v.get('p75'))} | {_p(v.get('hit'))} |")
    L.append("\n## Levels (touch -> + = rejected, 30 min; compare with 'strike line')")
    for e in rep["reads"]:
        if e["kind"] != "level":
            continue
        L.append("| split | level | side | n | median | rejected>0 |")
        L.append("|---|---|---|---|---|---|")
        for lab in ("train", "test"):
            for k, v in e["tables"].get(lab, {}).items():
                name, side = k.split(" | ")
                L.append(f"| {lab} | {name} | {side} | {v['n']} | {_f(v.get('med'))} | {_p(v.get('hit'))} |")
    L.append("\n## Day type (first hour -> afternoon)")
    for e in rep["reads"]:
        if e["kind"] != "day":
            continue
        for lab in ("train", "test"):
            t = e["tables"].get(lab, {})
            b = t.get("base", {})
            L.append(f"\n**{lab}**: n_days={t.get('n_days')}, base continuation {_p(b.get('cont'))}, median VWAP crosses after 12:00 {b.get('crosses_med')}, median |afternoon| {_f(b.get('aft_abs_med'))}")
            L.append("| prediction | n | median (pred x afternoon) | hit |")
            L.append("|---|---|---|---|")
            for k, v in t.get("preds", {}).items():
                L.append(f"| {k} | {v.get('n')} | {_f(v.get('med'))} | {_p(v.get('hit'))} |")
            L.append("| regime | n | continuation | VWAP crosses (med) | med abs afternoon |")
            L.append("|---|---|---|---|---|")
            for k, v in t.get("regimes", {}).items():
                L.append(f"| {k} | {v['n']} | {_p(v['cont'])} | {v['crosses_med']} | {_f(v['aft_abs_med'])} |")
    L.append("\n## Special tables")
    for e in rep["reads"]:
        if e["kind"] != "special":
            continue
        for lab, t in e["tables"].items():
            L.append(f"\n**{lab}**")
            L.append("```")
            L.append(json.dumps(t, indent=1, default=str))
            L.append("```")
    L.append("\n## Participant-wise OI (EOD -> next day open-to-close spot)")
    for e in rep["reads"]:
        if e["kind"] != "eod":
            continue
        L.append(f"files with a following cached day: {e['tables'].get('n_files')}")
        L.append("| read | n | median | hit |")
        L.append("|---|---|---|---|")
        for k, v in e["tables"].get("all (no split: n too small)", {}).items():
            L.append(f"| {k} | {v.get('n')} | {_f(v.get('med'))} | {_p(v.get('hit'))} |")
    return "\n".join(L) + "\n"


def _f(x):
    return "-" if x is None else f"{x:+.0f}"


def _p(x):
    return "-" if x is None else f"{100*x:.0f}%"


# ---------------------------------------------------------------- cross-index agreement (run after the per-index audits)

def cross(idxs=("NIFTY", "BANKNIFTY", "SENSEX")):
    """Does agreement of a directional read across indices sharpen it? Outcome on NIFTY spot at 30 min; base = NIFTY alone."""
    all_docs = {ix: {d["day"]: d for d in load_days(ix)} for ix in idxs}
    reads = {r["id"]: r for r in gen_dir_reads()}
    picks = {"WRITER-LEAD": "W10 thr 0.4 direct", "FUT-QUAD": "buildup thr 0.1% continuation", "IV-PRICE": "dIV10 thr 0.1 chase=fade",
             "RESIDUAL": "resid thr 0.0 direct", "BUILDUP": "net classes >= 1 direct"}
    out = {}
    for rid, vname in picks.items():
        fn = dict(reads[rid]["variants"])[vname]
        for label, pred in (("train", lambda d: d < SPLIT), ("test", lambda d: d >= SPLIT)):
            alone, agree2, agree3, disagree = [], [], [], []
            for day, dn in all_docs["NIFTY"].items():
                if not pred(day):
                    continue
                others = [all_docs[ix].get(day) for ix in idxs if ix != "NIFTY"]
                others = [o for o in others if o]
                last_v, last_m = 0, -999
                for r in dn["rows"]:
                    v = fn(r, dn, None)
                    if v == 0 or r.get("f30") is None:
                        last_v = 0
                        continue
                    if v == last_v and r["m"] - last_m < RESAMPLE:
                        continue
                    last_v, last_m = v, r["m"]
                    alone.append(v * r["f30"])
                    votes = []
                    for o in others:
                        j = o["by_m"].get(r["m"])
                        if j is not None:
                            votes.append(fn(o["rows"][j], o, None))
                    same = sum(1 for x in votes if x == v)
                    opp = sum(1 for x in votes if x == -v)
                    if opp:
                        disagree.append(v * r["f30"])
                    elif same >= 2:
                        agree3.append(v * r["f30"])
                    elif same == 1:
                        agree2.append(v * r["f30"])
            out[f"{rid} [{vname}] {label}"] = {"NIFTY alone": q(alone), "+1 index agrees": q(agree2), "both agree": q(agree3),
                                                "an index disagrees": q(disagree)}
    with open(os.path.join(OUT, "audit_CROSS.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    L = ["# audit_CROSS -- cross-index agreement (outcome: NIFTY spot, 30 min)", "",
         "| read | split | NIFTY alone | +1 agrees | both agree | one disagrees |", "|---|---|---|---|---|---|"]
    for k, v in out.items():
        rid, lab = k.rsplit(" ", 1)
        L.append(f"| {rid} | {lab} | {fmt(v['NIFTY alone'])} | {fmt(v['+1 index agrees'])} | {fmt(v['both agree'])} | {fmt(v['an index disagrees'])} |")
    md = "\n".join(L) + "\n"
    with open(os.path.join(OUT, "audit_CROSS.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "CROSS":
        cross()
    else:
        idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
        only = sys.argv[2] if len(sys.argv) > 2 else None
        run(idx, only)
