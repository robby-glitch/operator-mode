"""v3_rearm.py -- PROTOTYPE (5 Nov 2026 review, ALGO-REVIEW-2026-11-05.md). NOT a forward line, NOT frozen, no order path.

The demo's run_day copied verbatim from replay.py (frozen file untouched) with three switches, each OFF unless named, so
`--v ""` reproduces the frozen demo row for row (the self-check):
  fallback  a strike with no two-sided quote within 3 min -> try 1 and 2 steps further OTM (the 0-DTE ITM put that
            has no bid is the case; a trader sells the strike that trades, he does not skip the trade)
  regear    an A that exits by STOP / opposite TREND leg hands the day back to the ROTATION gear: C allowed after the exit
            (frozen: one wrong first-hour call switches the zone fade off for the whole day)
  rearm     B's gate is re-read every minute for `rearm_min` after the leg turns TREND while the leg is still young
            (frozen: ONE minute decides; a gate that fails on the turn minute never looks again)
Reads only algo-lab/cache (causal per-minute frames). Writes nothing unless --out is given.

    python quant/v3_rearm.py --v ""                      frozen demo, all cached days (self-check vs research rows)
    python quant/v3_rearm.py --v fallback,regear,rearm   the prototype
"""
import argparse
import glob
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from replay import (P, IN_DAYS, ROLL_DAYS, CACHE, quote, piece, front_state, Pos, U_of, hm2m, pick_strike,  # noqa: E402
                    load)

LOT_RS = {"NIFTY": 65, "SENSEX": 20}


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
    V3 = set(P.get("v3", "").split(","))
    b_turn = {}                                # v3 rearm: leg origin_t -> minute index the leg turned TREND

    def fill(m_i, k, side, action):
        """action 'sell' -> at bid, 'buy' -> at ask, at minute index m_i's first snapshot (or up to 3 min later)."""
        if m_i >= N:
            return None
        return quote(o, mins[m_i], k, side, "bid" if action == "sell" else "ask")

    def close_pos(i, why):
        nonlocal pos, fht_fired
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
        if "regear" in V3 and pos.setup == "A" and not why.startswith("TIME"):
            fht_fired = False                  # the first-hour call was wrong: the day goes back to the ROTATION gear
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
        q = fill(i + 1, k, side, "sell" if short else "buy")
        if q is None and "fallback" in V3:     # the strike that trades: 1 then 2 steps further OTM
            for j in (1, 2):
                kk = k + j * step * (1 if side == "CE" else -1)
                q = fill(i + 1, kk, side, "sell" if short else "buy")
                if q is not None:
                    k = kk
                    break
        if q is None:
            skipped.append({"idx": idx, "day": day, "t": mins[i], "setup": setup, "why": f"no quote for {k} {side} within 3 min"})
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
                  pull=None, last_ext=None, be_locked=False)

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
        turn = leg.get("quality") == "TREND" and prev_q != "TREND"
        if turn:
            b_turn.setdefault(leg.get("origin_t"), i)
        rearm_ok = "rearm" in V3 and leg.get("quality") == "TREND" and leg.get("origin_t") in b_turn \
            and i - b_turn[leg.get("origin_t")] <= P.get("rearm_min", 10)
        if "B" in setups and not afl_done and hm2m(P["afl_from"]) <= m <= hm2m(P["afl_to"]) and leg.get("quality") == "TREND" \
                and (turn or rearm_ok) and (leg.get("pts") or 0) <= young_max:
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



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--v", default="fallback,regear,rearm")
    ap.add_argument("--expr", default="sell_itm")
    ap.add_argument("--out")
    a = ap.parse_args()
    PP = dict(P, filters="none", expr=a.expr, v3=a.v)
    rows = []
    for path in sorted(glob.glob(os.path.join(CACHE, "feat_*_*.json"))):    # one day in memory at a time (~2 MB)
        idx, day = os.path.basename(path)[5:-5].split("_")
        rows += run_day(load(idx, day), PP, "v3")[0]
    for r in rows:
        r["rs_lot"] = round(r["prem_pts"] * LOT_RS[r["idx"]])
        print(r["day"], r["idx"], r["setup"], r["dir"], r["side"], r["opt"], r["strike"], r["entry_t"], "->", r["exit_t"],
              r["prem_pts"], r["rs_lot"], r["exit_why"])
    for s in "ABC":
        rs = [r["rs_lot"] for r in rows if r["setup"] == s]
        print(f"setup {s}: n {len(rs)} W {sum(x > 0 for x in rs)} L {sum(x <= 0 for x in rs)} Rs/lot {sum(rs):+,}")
    print(f"ALL: n {len(rows)} Rs/lot {sum(r['rs_lot'] for r in rows):+,}")
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps({k: r[k] for k in ("day", "idx", "setup", "dir", "side", "opt", "strike", "entry_t", "exit_t",
                                                      "prem_pts", "rs_lot", "exit_why")}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
