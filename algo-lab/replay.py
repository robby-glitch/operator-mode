"""replay.py -- the algo's shadow replay over algo-lab/cache/feat_<IDX>_<day>.json (built by features.py).

NO ORDER PATH, no network, nothing read from tapemap/ here. Writes only algo-lab/out/.

One day = one index's minutes 09:15..15:31. At the CLOSE of minute i the machine reads per[i] (everything jarvis knew by
then) and decides; every fill is the FIRST chain snapshot of minute i+1 (buy at ask, sell at bid; the spread is paid,
no further slippage). Exits are decided the same way. A quote the record does not show is never used: a missing
strike / minute within 3 minutes -> NOT FILLED, the row is logged as `skipped` with its reason.

    python replay.py --day 2026-10-21 --idx NIFTY            one day, the frozen rules, rows printed
    python replay.py --set in|hold|all [--idx both]           a set; summary per index / side / structure / setup
    python replay.py --set in --exit palat --expr buy ...     a variant (the in-sample comparison)

Rows: algo-lab/out/trades_<tag>.jsonl and .csv. Summary: counts, points (premium AND underlying), R, n; a cell with
under 15 rows says INCONCLUSIVE. Counts, never a probability.
"""
import argparse
import csv
import json
import math
import os
import statistics
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

# ---- the split, declared before any tuning run (ALGO.md §0) --------------------------------------------------------
IN_DAYS = ["2026-09-22", "2026-09-23", "2026-09-24", "2026-09-25", "2026-09-28", "2026-09-29", "2026-09-30", "2026-10-01",
           "2026-10-05", "2026-10-06", "2026-10-07", "2026-10-08", "2026-10-09", "2026-10-12", "2026-10-13", "2026-10-16"]
HOLD_DAYS = ["2026-10-19", "2026-10-21", "2026-10-22", "2026-10-23", "2026-10-26", "2026-10-27", "2026-10-28", "2026-10-29",
             "2026-10-30"]
ROLL_DAYS = {"2026-09-29", "2026-10-27"}          # the book recorded the EXPIRING future that day (flow on a dying contract)

# ---- the parameters: every number [I] unless its source is named; FROZEN values are set in freeze() -----------------
P = dict(
    fht_from="09:27", fht_to="09:59",      # atlas §2: the first-hour TREND window (7 of 12 winners, 2 of 37 losers)
    afl_from="11:00", afl_to="14:30",      # atlas §3: the fresh afternoon leg
    afl_pts=(80, 120),                     # atlas §3: winners' legs were 85-113 at the call; losers 120-213
    rzf_from="10:00", rzf_to="14:30",      # the zone fade: after the open's noise (atlas §8), before the last hour
    no_new_after="15:00",                  # her practice (not a rule): no new trade after 15:00
    close_at="15:00",                      # her practice: flat before 15:00; variant 15:20 (HOLD v2's clock)
    exit="stop",                           # FROZEN 1 Nov (ALGO.md §7): hard stop at the PALAT line + 15:00 + an opposite TREND
                                           #   leg; palat | trail are the measured alternatives (tune_A.md)
    expr="sell_itm",                       # FROZEN: sell the other side ONE STEP ITM with the trend (her "ATM or even ITM");
                                           #   sell (ATM) | buy (same side ATM) are the measured alternatives
    filters="flips0",                      # FROZEN: no PALAT before the first-hour call (atlas §2 tell, in both halves);
                                           #   writers · capped · wall are counted, not used (tune_A.md)
    setups="A,B,C",                        # A first-hour trend ride · B afternoon fresh leg · C rotation-day zone fade
    stop_frac=0.5, stop_u=1.0,             # legs.REV_FRAC / legs.REV_U: the hard stop IS the PALAT line, half the leg back
                                           #     from the extreme (>= 1U). v0 used legs.DEEP 0.35 (PALAT?, a warning): it
                                           #     stopped 4 of 6 NIFTY first-hour rides in-sample on pullbacks that never
                                           #     flipped the lean (tune_A v0) -- the atlas's 30-75 pt pullback shape
    pause_u=0.25,                          # legs.PAUSE_U / HOLD v2: the trail sits 0.25U under the last pullback low
    trail_min_u=1.0,                       # [I] a pullback counts as the trail's reference only when >= 1U deep (a shallow
                                           #     wiggle at the extreme stopped 5 of 6 first-hour rides in 7-11 min: v0 bug)
    be_lock_r=2.0,                         # HOLD v2: breakeven lock once MFE >= 2R
    risk_rs=20000.0,                       # [I] test-scale rupee risk per trade -> lots (2..5)
    lots_min=2, lots_max=5,                # her test sizing
    gamma_x=1.25,                          # [I] a sold option loses delta x R plus gamma: R_prem = |delta| x R_fut x 1.25
    expiry_no_new_after="14:00",           # jarvis.UNWIND_AT: 0 DTE after 14:00 = the expiry unwind, no new trade
    rzf_stop_u=0.5,                        # [I] the fade's stop: 0.5U beyond the touch's extreme (u3 is ~1U past u2)
    rzf_hour_gap=60,                       # [I] at most one fade an hour per index
    sensex_ratio=3.2,                      # [I] SENSEX / NIFTY price ratio on this record (B's young-leg cap in SENSEX points)
    fallback_steps=2,                      # 5 Nov fix (her word via review): the planned strike unquoted -> the nearest quoted
                                           #   strike on the same side, <= 2 steps, logged on the row; 0 = the frozen rule
)


def hm2m(s):
    return int(s[:2]) * 60 + int(s[3:5])


def U_of(p):
    """The stack's unit: max(sigma, 0.1 % of price) (legs.py, HOLD v2)."""
    fc = p.get("fc") or 0
    return max(p.get("sd") or 0.0, 0.001 * fc)


def load(idx, day):
    p = os.path.join(CACHE, f"feat_{idx}_{day}.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def quote(o, m, k, side, want, ahead=3):
    """The first snapshot at or after minute m holding strike k: (price, ts, spread). want = 'bid' | 'ask'."""
    mins = o["mins"]
    try:
        j = mins.index(m)
    except ValueError:
        return None
    for jj in range(j, min(len(mins), j + ahead + 1)):
        q = o["q_first"].get(mins[jj])
        if not q:
            continue
        row = q["q"].get(str(k))
        if not row:
            continue
        cb, ca, cl, pb, pa, pl = row[:6]
        b, a, l = (cb, ca, cl) if side == "CE" else (pb, pa, pl)
        if b is None or a is None or b <= 0 or a <= 0:
            continue
        px = a if want == "ask" else b
        return {"px": px, "ts": q["ts"], "spread": round(a - b, 2), "ltp": l, "spot": q["spot"], "min": mins[jj],
                "delta": row[10] if side == "CE" else row[11]}
    return None


def nearest_quoted(o, m, k, side, want, step, steps):
    """The planned strike if minute m (<= 3 min late) quotes it, else the nearest strike on the SAME side (CE / PE) that is
    quoted: 1 step away, then 2, the OTM one first at equal distance (on 0 DTE the ITM strike is the one that goes thin).
    5 Nov: SENSEX's 79,000 PE was outside the recorded strike window, so a decided B went unfilled. -> (strike, quote)."""
    q = quote(o, m, k, side, want)
    otm = 1 if side == "CE" else -1
    for j in range(1, steps + 1):
        if q is not None:
            break
        for kk in (k + otm * j * step, k - otm * j * step):
            q = quote(o, m, kk, side, want)
            if q is not None:
                return kk, q
    return k, q


def piece(p, k):
    for kk, side, text in p.get("pieces") or ():
        if kk == k:
            return side, text
    return None, None


def front_state(p, side):
    """The strongest front (by session peak) on `side` among the minute's top-4 fronts -> (strike, state)."""
    fs = [f for f in (p.get("fronts") or ()) if f[1] == side]
    if not fs:
        return None, None
    f = max(fs, key=lambda x: x[4] or 0)
    return f[0], f[2]


class Pos:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def run_day(o, P, tag=""):
    idx, day, mins, per = o["idx"], o["day"], o["mins"], o["per"]
    step, lot, dte = o["step"], o["lot"], o["dte"]
    N = len(mins)
    rows, skipped = [], []
    pos = None
    fht_done = afl_done = False
    first_trend_i = None
    last_rzf_m = -999
    fht_fired = False
    setups = set(P["setups"].split(","))

    def fill(m_i, k, side, action):
        """action 'sell' -> at bid, 'buy' -> at ask, at minute index m_i's first snapshot (or up to 3 min later)."""
        if m_i >= N:
            return None
        return quote(o, mins[m_i], k, side, "bid" if action == "sell" else "ask")

    def close_pos(i, why):
        nonlocal pos
        q = fill(i + 1, pos.k, pos.side, "buy" if pos.short else "sell")
        if q is None:
            # no quote within 3 min: hold on; a position still open at the end is closed at the last seen quote
            if i + 1 >= N - 1:
                q = last_quote(pos.k, pos.side, "buy" if pos.short else "sell")
                why += " · last seen quote"
            else:
                return False
        pts = (pos.entry_px - q["px"]) if pos.short else (q["px"] - pos.entry_px)
        fut_exit = per[i]["fc"]
        fut_pts = (fut_exit - pos.entry_fc) * pos.dir if fut_exit is not None else None
        r_mult = pts / pos.r_prem if pos.r_prem else None
        rows.append({
            "set": "IN" if day in IN_DAYS else "HOLD", "idx": idx, "day": day, "dte": dte, "roll": day in ROLL_DAYS,
            "setup": pos.setup, "dir": "▲" if pos.dir == 1 else "▼", "side": "SELL" if pos.short else "BUY",
            "structure": ("short_" if pos.short else "long_") + ("put" if pos.side == "PE" else "call"),
            "opt": pos.side, "strike": pos.k, "expiry": o["expiry"], "lots": pos.lots,
            "entry_t": pos.entry_t, "entry_fill_ts": pos.entry_ts, "entry_px": pos.entry_px, "entry_spread": pos.entry_spread,
            "exit_t": mins[i], "exit_fill_ts": q["ts"], "exit_px": q["px"], "exit_spread": q["spread"],
            "prem_pts": round(pts, 2), "fut_pts": round(fut_pts, 1) if fut_pts is not None else None,
            "entry_fc": pos.entry_fc, "exit_fc": fut_exit, "stop_fut": round(pos.stop0, 1), "stop_last": round(pos.stop, 1),
            "r_fut": round(pos.r_fut, 1), "r_prem": round(pos.r_prem, 2), "R": round(r_mult, 2) if r_mult is not None else None,
            "rs": round(pts * lot * pos.lots, 0), "mfe_fut": round(pos.mfe, 1), "mae_fut": round(pos.mae, 1),
            "mfe_prem": round(pos.pmfe, 2) if pos.pmfe is not None else None, "mae_prem": round(pos.pmae, 2) if pos.pmae is not None else None,
            "held_min": hm2m(mins[i]) - hm2m(pos.entry_t), "exit_why": why, "reads": pos.reads, "flags": pos.flags,
            "variant": tag,
        })
        if pos.k != pos.k0:                    # the strike that traded, not the one planned (5 Nov fix)
            rows[-1]["fallback"] = {"planned": pos.k0, "used": pos.k}
        pos = None
        return True

    def last_quote(k, side, action):
        for m in reversed(mins):
            q = o["q_first"].get(m)
            if q and q["q"].get(str(k)):
                row = q["q"][str(k)]
                b, a, l = (row[0], row[1], row[2]) if side == "CE" else (row[3], row[4], row[5])
                if b and a:
                    return {"px": a if action == "buy" else b, "ts": q["ts"], "spread": round(a - b, 2), "ltp": l, "spot": q["spot"], "min": m}
        return None

    def open_pos(i, setup, d, k, side, short, stop, reads, flags, target=None):
        nonlocal pos
        p = per[i]
        k0 = k
        k, q = nearest_quoted(o, mins[i + 1], k, side, "bid" if short else "ask", step, P.get("fallback_steps", 0)) \
            if i + 1 < N else (k, None)
        if q is None:
            skipped.append({"idx": idx, "day": day, "t": mins[i], "setup": setup, "why": f"no quote for {k} {side} within 3 min"
                            + (f" (nor within {P['fallback_steps']} strikes)" if P.get("fallback_steps") else "")})
            return
        fc = p["fc"]
        r_fut = (fc - stop) * d
        if r_fut <= 0:
            skipped.append({"idx": idx, "day": day, "t": mins[i], "setup": setup, "why": f"stop {stop:.0f} on the wrong side of {fc:.0f}"})
            return
        delta = abs(q["delta"]) if isinstance(q.get("delta"), (int, float)) and q["delta"] else 0.5
        r_prem = delta * r_fut * (P["gamma_x"] if short else 1.0)
        lots = int(max(P["lots_min"], min(P["lots_max"], math.floor(P["risk_rs"] / max(1e-9, r_prem * lot)))))
        pos = Pos(setup=setup, dir=d, k=k, side=side, short=short, entry_i=i, entry_t=mins[i], entry_ts=q["ts"],
                  entry_px=q["px"], entry_spread=q["spread"], entry_fc=fc, stop=stop, stop0=stop, r_fut=r_fut, r_prem=r_prem,
                  lots=lots, mfe=0.0, mae=0.0, pmfe=None, pmae=None, reads=reads, flags=flags, target=target,
                  pull=None, last_ext=None, be_locked=False, k0=k0)

    for i in range(N):
        p = per[i]
        t = p["t"]
        m = hm2m(t)
        blind = p["fc"] is None
        # ---- manage an open position first (an exit decided at this close fills at i+1) ---------------------------------
        if pos is not None and not blind:
            d = pos.dir
            # excursions in the underlying (signed in the trade's direction)
            if p["fh"] is not None and p["fl"] is not None:
                pos.mfe = max(pos.mfe, ((p["fh"] if d == 1 else p["fl"]) - pos.entry_fc) * d)
                pos.mae = min(pos.mae, ((p["fl"] if d == 1 else p["fh"]) - pos.entry_fc) * d)
            qm = o["q_first"].get(t)
            if qm and qm["q"].get(str(pos.k)):
                row = qm["q"][str(pos.k)]
                b, a = (row[0], row[1]) if pos.side == "CE" else (row[3], row[4])
                mark = (pos.entry_px - a) if pos.short else (b - pos.entry_px) if (a and b) else None
                if mark is not None:
                    pos.pmfe = mark if pos.pmfe is None else max(pos.pmfe, mark)
                    pos.pmae = mark if pos.pmae is None else min(pos.pmae, mark)
            U = U_of(p)
            why = None
            # the trail (HOLD v2 shape): a new leg extreme after a pullback moves the stop to that pullback's low - 0.25U
            if P["exit"] == "trail" and pos.setup in ("A", "B") and p.get("leg"):
                ext = p["leg"].get("extreme")
                if pos.last_ext is None:
                    pos.last_ext = ext
                    pos.pull = (p["fl"] if d == 1 else p["fh"])
                elif (ext - pos.last_ext) * d > 0:          # a new extreme: a REAL pullback before it (>= trail_min_u)
                    if pos.pull is not None and (pos.last_ext - pos.pull) * d >= P["trail_min_u"] * U:   # becomes the trail
                        new_stop = pos.pull - P["pause_u"] * U * d
                        if (new_stop - pos.stop) * d > 0:
                            pos.stop = new_stop
                    pos.last_ext = ext
                    pos.pull = (p["fl"] if d == 1 else p["fh"])
                else:
                    x = p["fl"] if d == 1 else p["fh"]
                    if x is not None and pos.pull is not None:
                        pos.pull = min(pos.pull, x) if d == 1 else max(pos.pull, x)
                if not pos.be_locked and pos.mfe >= P["be_lock_r"] * pos.r_fut:
                    pos.stop = pos.entry_fc if (pos.entry_fc - pos.stop) * d > 0 else pos.stop
                    pos.be_locked = True
            # exits, in priority: stop (intrabar) > target (fade) > PALAT > time
            x = p["fl"] if d == 1 else p["fh"]
            if x is not None and (x - pos.stop) * d <= 0:
                why = "STOP" if pos.stop == pos.stop0 else ("TRAIL" if not pos.be_locked or pos.stop != pos.entry_fc else "BE LOCK")
            elif pos.setup == "C" and pos.target is not None and x is not None and (x - pos.target) * d >= 0:
                why = "TARGET VWAP"
            elif P["exit"] == "palat" and pos.setup in ("A", "B") and p.get("lean") not in (None, d) and p.get("lean") != 0:
                why = "PALAT"
            elif pos.setup in ("A", "B") and p.get("lean") not in (None, 0) and p.get("lean") != d and P["exit"] != "palat" and (p.get("leg") or {}).get("quality") == "TREND":
                why = "PALAT (opposite TREND leg)"
            elif m >= hm2m(P["close_at"]) - 1:
                why = f"TIME {P['close_at']}"
            elif dte == 0 and pos.short and m >= hm2m("14:29"):
                why = "0 DTE 14:30 (sold option, expiry unwind)"
            if why:
                close_pos(i, why)
        if pos is not None or blind:
            continue
        # ---- no new trade conditions ----------------------------------------------------------------------------------
        if m >= hm2m(P["no_new_after"]) or i + 1 >= N:
            continue
        if dte == 0 and m >= hm2m(P["expiry_no_new_after"]):
            continue
        leg = p.get("leg") or {}
        if leg.get("quality") == "TREND" and first_trend_i is None:
            first_trend_i = i
        U = U_of(p)
        fc, spot = p["fc"], p["spot"]
        if fc is None or spot is None:
            continue
        atm = int(round(spot / step) * step)
        reads = {
            "t": t, "leg": leg or None, "lean": p.get("lean"), "lword": p.get("lword"), "aword": p.get("aword"),
            "W": p.get("W"), "A": p.get("A"), "writers": [p.get("wst"), p.get("wce"), p.get("wpe")],
            "sides": p.get("sides"), "speed": [p.get("spw"), p.get("spx"), p.get("spd")], "lam_x": p.get("lam_x"),
            "z": round((fc - p["vwap"]) / p["sd"], 2) if p.get("vwap") and p.get("sd") else None,
            "flips": p.get("flips"), "at_extreme": (p["hi"] is not None and fc >= p["hi"] - U * 0.25) or (p["lo"] is not None and fc <= p["lo"] + U * 0.25),
            "wall_ahead": piece(p, "wall_ahead"), "wall_behind": [p.get("wall"), p.get("wall_side"), p.get("wall_state")],
            "fut_oi": piece(p, "fut_oi"), "all3": piece(p, "all3"), "pieces": p.get("pieces"), "dsrc": p.get("dsrc"),
            "fsrc": p.get("fsrc"), "em": o.get("em"), "spot": spot, "fut": fc, "vwap": p.get("vwap"), "sd": p.get("sd"),
        }
        flags = [f for f, ok in (("roll", day in ROLL_DAYS), ("0dte", dte == 0), ("late_start", (o.get("live_from") or "09:15") > "09:17"),
                                 ("book_only_flow", p.get("dsrc") == "B"), ("nifty_flow", p.get("dsrc") == "N"), ("partial_day", N < 300)) if ok]

        def atlas_ok():
            """Each atlas tell is its own filter (atlas §2 / §4; all 25 days saw them, so they are counted, not trusted)."""
            want = set(x for x in P["filters"].split(",") if x and x != "none")
            bad = []
            if "flips0" in want and (p.get("flips") or 0) != 0:
                bad.append(f"flips {p.get('flips')}")
            if "writers" in want and p.get("wst") == "PAUSED":
                bad.append("writers PAUSED")
            if "capped" in want and (p.get("sides") or {}).get("word") == "CAPPED":
                bad.append("Sides CAPPED")
            if "wall" in want and piece(p, "wall_ahead")[0] == "against":
                bad.append("wall ahead against")
            return not bad, bad

        # ---- A: the first-hour trend ride -------------------------------------------------------------------------------
        if "A" in setups and not fht_done and hm2m(P["fht_from"]) <= m <= hm2m(P["fht_to"]) and leg.get("quality") == "TREND" \
                and first_trend_i == i:
            fht_done = True
            d = leg["dir"]
            ok, bad = atlas_ok()
            if not ok:
                skipped.append({"idx": idx, "day": day, "t": t, "setup": "A", "why": "filter: " + ", ".join(bad), "reads": reads})
            else:
                fht_fired = True
                stop = leg["extreme"] - d * max(P["stop_u"] * U, P["stop_frac"] * (leg.get("pts") or 0))
                k, side, short = pick_strike(P["expr"], d, atm, step)
                open_pos(i, "A", d, k, side, short, stop, reads, flags)
            continue
        # ---- B: the afternoon fresh leg ---------------------------------------------------------------------------------
        # atlas §3: the minute the leg's quality TURNS TREND in the window, young (NIFTY <= 120 pts; SENSEX scaled by the
        # price ratio), speed FAST with it, no push against in 15 min, Sides not SQUEEZE, writers not PAUSED
        prev_q = ((per[i - 1].get("leg") or {}).get("quality") if i else None)
        # [I] SENSEX/NIFTY price ratio ~3.2 (73,000 / 22,800 on this record): a unit conversion, not a tune.
        # FROZEN-RUN BUG (RESULTS.md §3): the stamped run used round(spot / 7000) = x10 for SENSEX, so 536- and 672-pt
        # SENSEX legs passed as "young". The frozen numbers are reported as run; this line is the corrected unit.
        young_max = P["afl_pts"][1] * (P["sensex_ratio"] if idx == "SENSEX" else 1)
        if "B" in setups and not afl_done and hm2m(P["afl_from"]) <= m <= hm2m(P["afl_to"]) and leg.get("quality") == "TREND" \
                and prev_q != "TREND" and (leg.get("pts") or 0) <= young_max:
            d = leg["dir"]
            fast_with = p.get("spw") == "FAST" and p.get("spd") == d
            against = [x for x in o["pushes"] if x.get("dir") == -d and m - 15 < hm2m(x["t"]) <= m]
            sq = (p.get("sides") or {}).get("word") == "SQUEEZE"
            paused = p.get("wst") == "PAUSED"
            reads["afl"] = {"fast_with": fast_with, "against_15": len(against), "squeeze": sq, "paused": paused, "young_max": young_max}
            if not fast_with or against or sq or paused:
                skipped.append({"idx": idx, "day": day, "t": t, "setup": "B", "why": "afl gate: " + ", ".join(
                    x for x, b in (("speed not FAST with", not fast_with), ("push against in 15 min", bool(against)), ("Sides SQUEEZE", sq), ("writers PAUSED", paused)) if b)})
            else:
                afl_done = True
                stop = leg["extreme"] - d * max(P["stop_u"] * U, P["stop_frac"] * (leg.get("pts") or 0))
                k, side, short = pick_strike(P["expr"], d, atm, step)
                open_pos(i, "B", d, k, side, short, stop, reads, flags)
                continue
        # ---- C: the rotation-day zone fade ------------------------------------------------------------------------------
        if "C" in setups and hm2m(P["rzf_from"]) <= m <= hm2m(P["rzf_to"]) and not fht_fired and m - last_rzf_m >= P["rzf_hour_gap"]:
            # her zone (§1b): reaching u2 / d2 IS the event. Own detector on the frame's session VWAP +/- 2 sigma (1-min;
            # the atlas §8 found it within ~1 pt of her u2), a FRESH arrival (the previous minute was inside), after 09:45
            trig = []
            pv = per[i - 1] if i else None
            if p.get("vwap") and p.get("sd") and pv and pv.get("vwap") and pv.get("sd") and p["fh"] is not None and p["fl"] is not None:
                u2, d2 = p["vwap"] + 2 * p["sd"], p["vwap"] - 2 * p["sd"]
                pu2, pd2 = pv["vwap"] + 2 * pv["sd"], pv["vwap"] - 2 * pv["sd"]
                if p["fh"] >= u2 and (pv["fh"] is None or pv["fh"] < pu2):
                    trig.append({"t": t, "side": "SELL", "px": p["fc"], "level": round(u2, 1), "band": "u2", "src": "frame vwap+2sd"})
                if p["fl"] <= d2 and (pv["fl"] is None or pv["fl"] > pd2):
                    trig.append({"t": t, "side": "BUY", "px": p["fc"], "level": round(d2, 1), "band": "d2", "src": "frame vwap-2sd"})
            if trig:
                z = trig[-1]
                fade_d = -1 if z["side"] == "SELL" else 1
                # a TREND leg running INTO the band with no flip yet is a trend, not a top (atlas §2 / §9)
                if leg.get("quality") == "TREND" and leg.get("dir") == -fade_d and (p.get("flips") or 0) == 0:
                    skipped.append({"idx": idx, "day": day, "t": t, "setup": "C", "why": "zone touch inside an unflipped TREND leg"})
                else:
                    fk, fstate = front_state(p, "CE" if fade_d == -1 else "PE")
                    if fstate != "BUILDING" and P.get("rzf_gate", "§1d") != "none":
                        skipped.append({"idx": idx, "day": day, "t": t, "setup": "C", "why": f"§1d gate: defending front {fstate}"})
                    else:
                        last_rzf_m = m
                        ext = max(x["fh"] for x in per[max(0, i - 2):i + 1] if x["fh"] is not None) if fade_d == -1 \
                            else min(x["fl"] for x in per[max(0, i - 2):i + 1] if x["fl"] is not None)
                        stop = ext - fade_d * P["rzf_stop_u"] * U
                        side = "CE" if fade_d == -1 else "PE"
                        k = int(fk) if fk is not None and 0 < (fk - spot) * (-fade_d) <= 2 * step else atm
                        reads["zone"] = z
                        reads["front"] = [fk, fstate]
                        open_pos(i, "C", fade_d, k, side, True, stop, reads, flags, target=p.get("vwap"))
                        continue
    if pos is not None:
        close_pos(N - 1, "END OF RECORD")
    return rows, skipped


def pick_strike(expr, d, atm, step):
    """expr 'sell': the other side ATM (▲ -> short PE) · 'buy': the same side ATM (▲ -> long CE) · 'sell_itm': one step ITM."""
    if expr == "buy":
        return atm, ("CE" if d == 1 else "PE"), False
    if expr == "sell_itm":
        return (atm + step if d == 1 else atm - step), ("PE" if d == 1 else "CE"), True
    return atm, ("PE" if d == 1 else "CE"), True


# ---- summaries --------------------------------------------------------------------------------------------------------
def cell(rows):
    n = len(rows)
    if n == 0:
        return {"n": 0}
    pts = [r["prem_pts"] for r in rows]
    fut = [r["fut_pts"] for r in rows if r["fut_pts"] is not None]
    R = [r["R"] for r in rows if r["R"] is not None]
    rs = [r["rs"] for r in rows]
    best = max(pts)
    return {"n": n, "wins": sum(1 for x in pts if x > 0), "losses": sum(1 for x in pts if x <= 0),
            "prem_sum": round(sum(pts), 1), "prem_med": round(statistics.median(pts), 1), "best": round(best, 1), "worst": round(min(pts), 1),
            "sum_wo_best": round(sum(pts) - best, 1), "fut_sum": round(sum(fut), 1) if fut else None,
            "R_sum": round(sum(R), 2) if R else None, "R_mean": round(sum(R) / len(R), 2) if R else None,
            "rs_sum": int(sum(rs)), "verdict": "INCONCLUSIVE (n < 15)" if n < 15 else "n >= 15"}


def summarize(rows, title):
    print(f"\n== {title}: {len(rows)} rows")
    groups = [("set", lambda r: r["set"]), ("set·idx", lambda r: f"{r['set']}·{r['idx']}"), ("set·side", lambda r: f"{r['set']}·{r['side']}"),
              ("set·structure", lambda r: f"{r['set']}·{r['structure']}"), ("set·setup", lambda r: f"{r['set']}·{r['setup']}"),
              ("set·idx·setup", lambda r: f"{r['set']}·{r['idx']}·{r['setup']}"), ("set·dte0", lambda r: f"{r['set']}·{'0DTE' if r['dte']==0 else 'DTE>0'}")]
    for name, key in groups:
        g = defaultdict(list)
        for r in rows:
            g[key(r)].append(r)
        for k in sorted(g):
            c = cell(g[k])
            print(f"  {name:14s} {k:26s} n {c['n']:3d}  W/L {c.get('wins', 0)}/{c.get('losses', 0)}  prem {c.get('prem_sum')}  (wo best {c.get('sum_wo_best')})  fut {c.get('fut_sum')}  R {c.get('R_sum')} (mean {c.get('R_mean')})  ₹{c.get('rs_sum')}  {c.get('verdict')}")


def day_summary(rows, skipped, day, idx):
    rs = [r for r in rows if r["day"] == day and r["idx"] == idx]
    sk = [s for s in skipped if s["day"] == day and s["idx"] == idx]
    print(f"\n{idx} {day}: {len(rs)} trades, {len(sk)} skipped")
    for r in rs:
        print(f"  {r['setup']} {r['side']} {r['opt']} {r['strike']} {r['dir']} {r['entry_t']}→{r['exit_t']} prem {r['entry_px']}→{r['exit_px']} "
              f"= {r['prem_pts']:+.1f} pts (fut {r['fut_pts']:+.0f}) R {r['R']} lots {r['lots']} ₹{r['rs']:+.0f} · {r['exit_why']} · "
              f"leg {(r['reads'].get('leg') or {}).get('pts')} z {r['reads'].get('z')} W{r['reads'].get('W')}A{r['reads'].get('A')} "
              f"writers {r['reads']['writers'][0]} sides {(r['reads'].get('sides') or {}).get('word')} speed {r['reads']['speed'][0]} flags {r['flags']}")
    for s in sk:
        print(f"  skip {s['setup']} {s['t']}: {s['why']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day")
    ap.add_argument("--idx", default="both")
    ap.add_argument("--set", default=None, help="in | hold | all")
    ap.add_argument("--tag", default="")
    for k, v in P.items():
        ap.add_argument(f"--{k}", default=None)
    a = ap.parse_args()
    for k in P:
        v = getattr(a, k)
        if v is not None:
            if isinstance(P[k], tuple):
                P[k] = tuple(float(x) for x in v.split(","))
            elif isinstance(P[k], float):
                P[k] = float(v)
            elif isinstance(P[k], int) and not isinstance(P[k], bool):
                P[k] = int(v)
            else:
                P[k] = v
    idxs = ["NIFTY", "SENSEX"] if a.idx == "both" else [a.idx]
    if a.day:
        days = [a.day]
    elif a.set == "in":
        days = IN_DAYS
    elif a.set == "hold":
        days = HOLD_DAYS
    else:
        days = IN_DAYS + HOLD_DAYS
    tag = a.tag or f"{P['exit']}_{P['expr']}_{P['filters']}_{P['close_at'].replace(':', '')}_{P['setups'].replace(',', '')}"
    rows, skipped = [], []
    for idx in idxs:
        for day in days:
            o = load(idx, day)
            if o is None:
                print(f"no cache for {idx} {day} (run features.py)")
                continue
            r, s = run_day(o, P, tag)
            rows += r
            skipped += s
            day_summary(r, s, day, idx)
    base = os.path.join(OUT, f"trades_{tag}" + (f"_{a.day}" if a.day else f"_{a.set or 'all'}"))
    with open(base + ".jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    cols = [k for k in (rows[0].keys() if rows else []) if k not in ("reads",)]
    with open(base + ".csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v) for k, v in r.items() if k in cols})
    with open(base + "_skipped.jsonl", "w", encoding="utf-8") as f:
        for s in skipped:
            f.write(json.dumps(s, ensure_ascii=False, default=str) + "\n")
    summarize(rows, f"{tag} · {a.set or a.day}")
    print(f"\nrows -> {base}.jsonl / .csv · skipped -> {base}_skipped.jsonl · params {json.dumps(P)}")


if __name__ == "__main__":
    main()
