"""v6.py -- SIGMA: her brainstormed VWAP-sigma engine (Downloads/vwap_sigma_algo.py, 7 Nov) rebuilt to the lab's rules.
Her words: "create a best algo out of this and check it through build it lets test it for couple of days".
A SHADOW line beside demo_sell / demo_buy / v2 / v3 / v4 / v5. NO ORDER PATH. Reads only what features.extract stored.

WHAT THE BRAINSTORM HAD, AND WHAT CHANGED (review of 7 Nov; all defects were shown on synthetic bars):
  kept     the skeleton: regime -> playbook -> ARM at a location -> TRIGGER on confirmation -> HOLD by OI; the three
           playbooks FADE (balance), PULLBACK (trend), GOLDEN GOOSE (coil -> blast); the don'ts (nothing inside 1 sigma,
           no fade on a trend day, no new entry after 15:00); the HOLD extension "at target hold only if writers are
           covering, stop to entry, one more band"; the mirror-leg read (CE and PE premiums on their own bands).
  fixed    1 the pullback could never fire (its regime needed 6 closes beyond 1 sigma while the arm needed a close
             inside): the regime is now Jarvis's market state, which has memory (spec 2026-11-06 §3);
           2 the end-of-day exit never priced on 3-min bars: exits are the lab's (15:00, intrabar, filled next minute);
           3 fixed 25 / 15 index points: every distance is now in sigma of the frame's own bands (A260);
           4 the squeeze compared today's growing session sigma with past closing sigmas: the coil is now Jarvis's
             volatility state (CONTRACTING, time-of-day normalised);
           5 the regime flipped bar to bar, so a one-bar dip armed a fade against a walk: the state has memory;
           6 fades were symmetric: both sides still run, but the top fade and the bottom fade are scored apart (FD▲ / FD▼),
             because this record rejected selling the upper band and kept the buy-side d3 (research-findings §1, §2);
           7 flow_confirms / oi_writers_covering were stubs: now the bar's delta (flow) and the §1d fronts (OI).
  dropped  nothing. The goose is predicted dead here (compression breakouts, ORB: research-findings §2) and runs anyway,
           as its own setup, so the forward record can say so.

REGISTERED BEFORE ANY ROW WAS COMPUTED (7 Nov; the only frame facts seen: 5 Nov NIFTY field shapes and counts):
  BANDS    the frame's session VWAP and volume-weighted sigma (jarvis.py; 1-min, cumulative). z = (close - VWAP) / sigma at
           each 3-min close (her bars, from 09:15). A bar with a hole is not judged. Nothing before 09:45; no new entry at
           or after 15:00; one trade at a time per index. NIFTY and SENSEX (SENSEX on NIFTY's flow, §1q), as v4.
  REGIME   Jarvis's market state at the close: TREND (any "TREND" word, with its direction) · BALANCE (RANGE) · none
           (OPENING / unread). Volatility: its vol word (EXPANDING / NORMAL / CONTRACTING / ?).
  FD  fade BALANCE only, and not when vol is EXPANDING (spec §5: RANGE + EXPANDING -> stand aside). ARM at a close with
           |z| >= 2 (quality "3s" at |z| >= 3); the excursion's extreme is tracked while armed. TRIGGER: two consecutive
           closes back inside 2 sigma (the brainstorm's reclaim_bars), the second with the bar's delta on the fade's side.
           Disarm: a close back inside 1 sigma (chop), or the state turning TREND against the fade ("band walk, do NOT
           fade"). Stop: the excursion's extreme + 0.25 sigma beyond. Target: the VWAP at the trigger.
  PB  pull TREND only, direction d. ARM at a close with d*z in [0, 1] (the home band). TRIGGER: a close with d*z > 1 and
           the bar's delta with the trend. Disarm: a close through VWAP (d*z < 0) or the state leaving TREND d.
           Stop: the pullback's extreme - 0.25 sigma. Target: VWAP + d * 2 sigma at the trigger (the outer band).
  GG goose a coil = vol CONTRACTING on >= 12 of the previous 15 closes (45 min), then a close with |z| >= 3: go with it,
           no reclaim. Stop: the trigger bar's opposite extreme - 0.25 sigma. Target: close + d * 1 sigma.
  HOLD     at the target's first touch: if the writers on the trapped side are covering (the CE front UNWINDING for an
           up move, the PE front for a down move: the handshake's own fuel read) -> stop to the entry price, target one
           more sigma, once; else exit at the target. Also exits: the stop (intrabar) · the state turning TREND against
           the trade · 15:00 · 0 DTE 14:30 for a sold option.
  EXPRESS  v4's rule (spec §5): a fade or a range edge SELLS premium one step ITM unless vol is EXPANDING or unread
           (then BUY ATM); with-trend (PB, GG) BUYS ATM. The other expression is priced on the same minutes as `alt`.
  CARD     v5's ten reads in four families, logged on every row, never a gate; "+" on the setup when the margin >= 2.
  MIRROR   logged, never a gate: the ATM CE and PE premiums (the frame's `opt` minute read) each as a z against their
           own time-weighted mean and sd since 09:20 (no premium volume on the record, so time-weighted, and the ATM
           strike hops with spot: both said on the row). sum = z_ce + z_pe: near 0 = the move is delta; > 0 = both legs
           rich (vol bid); < 0 = both crushed.
  PREDICT  P1 PB: futures points > 0 at n >= 20. P2 FD▼ (buy the lower band) > 0 and FD▲ (sell the upper band) <= 0 at
           n >= 15 each. P3 GG: <= 0 at n >= 15. P4 the HOLD extension: rows where it fired vs rows where the target closed
           the trade, described only.
  KILL     V6-K1 per playbook at 20 rows: futures points without the best <= 0 -> that playbook is switched off.
           V6-K3 -6R from peak -> stop, her review.
  FORWARD  from V6_FROM in the evening shadow. The in-sample run is a run check, NOT evidence; every day in it was seen.
           Variant ledger 95 -> 98 (three playbooks). New numbers: the coil (12 of 15) and the card margin (2); every other
           number is the brainstorm's own (2, 3, 1, 2 bars) or the stack's (0.25 sigma, 09:45, 15:00).
SKIPs: `no` a read said no (regime, vol, flow, a disarm) · `unread` could not check · `v6` its own refusal (in a trade,
15:00, no quote). Fills as replay.py: the next minute's first chain snapshot, buy at ask, sell at bid.

    python v6.py --insample 2026-09-22 2026-11-06     the run check (after 15:40 only; fresh frames, lab cache untouched)
"""
import argparse
import datetime as dt
import json
import math
import os

import replay as D
import v4 as V4
import v5 as V5

V6_FROM = "2026-11-09"
IDXS = ("NIFTY", "SENSEX")
ARM_Z, EXT_Z, CHOP_Z, RECLAIM, POKE = 2.0, 3.0, 1.0, 2, 0.25
COIL_N, COIL_OF = 12, 15
OPEN_AT = "09:45"
STRONG_BY = V5.STRONG_BY


def regime(s):
    """mstate row -> ("TREND", d) | ("BALANCE", 0) | (None, 0)."""
    w = str((s or {}).get("word") or "")
    if w.startswith("TREND") and (s or {}).get("dir") in (1, -1):
        return "TREND", s["dir"]
    return ("BALANCE", 0) if w == "RANGE" else (None, 0)


def mirror(per, i):
    """The ATM CE and PE premiums at minute i, each as a z against its own time-weighted mean and sd since 09:20."""
    ce = [p["opt"]["ce"] for p in per[:i + 1] if p.get("opt") and p["t"] >= "09:20" and p["opt"].get("ce") is not None]
    pe = [p["opt"]["pe"] for p in per[:i + 1] if p.get("opt") and p["t"] >= "09:20" and p["opt"].get("pe") is not None]
    o = per[i].get("opt") or {}
    if len(ce) < 10 or len(pe) < 10 or not o:
        return None

    def z(xs, x):
        m = sum(xs) / len(xs)
        s = math.sqrt(sum((v - m) ** 2 for v in xs) / len(xs))
        return round((x - m) / s, 2) if s > 0 else None
    zc, zp = z(ce, o["ce"]), z(pe, o["pe"])
    return {"k": o.get("k"), "z_ce": zc, "z_pe": zp, "sum": round(zc + zp, 2) if None not in (zc, zp) else None,
            "basis": "time-weighted since 09:20; the ATM strike hops with spot"}


def fuel(p, d):
    """Writers on the trapped side covering: the CE front UNWINDING for an up move, the PE front for a down move."""
    return D.front_state(p, "CE" if d == 1 else "PE")[1] == "UNWINDING"


def run_day(o, P=None):
    """One index-day -> (rows, skipped). Causal: a decision at the close of minute i reads minutes <= i, fills at i + 1."""
    P = P or D.P
    idx, day, mins, per = o["idx"], o["day"], o["mins"], o["per"]
    step, lot, dte = o["step"], o["lot"], o["dte"]
    rows, skipped = [], []

    def skip(t, pb, why, kind):
        skipped.append({"idx": idx, "day": day, "t": t, "setup": pb, "why": why, "skip": kind})

    if not o.get("mstate"):
        skip(mins[0] if mins else None, "FD", "could not check — " + (o.get("mstate_note") or "this cache has no market state (built before v4)"), "unread")
        return rows, skipped
    ms = {r["t"]: r for r in o["mstate"]}
    armed, busy, coil, no_band, goosed = None, -1, [], 0, False
    close_m = D.hm2m(P["close_at"]) - 1

    def enter(i, pb, d, stop0, target0, z, z0):
        nonlocal busy
        p, t = per[i], mins[i]
        s = ms.get(t) or {}
        vol = s.get("vol")
        if t >= P["no_new_after"] or i + 1 >= len(mins):
            return skip(t, pb, f"at or after {P['no_new_after']}: no new trade (her practice)", "v6")
        if i <= busy:
            return skip(t, pb, f"in a trade until {mins[busy]}", "v6")
        if p.get("spot") is None:
            return skip(t, pb, "could not check — no spot at this minute", "unread")
        short = pb == "FD" and vol in ("CONTRACTING", "NORMAL")
        if short and dte == 0 and t >= P["expiry_no_new_after"]:
            return skip(t, pb, f"0 DTE after {P['expiry_no_new_after']}: no sold option", "v6")
        sd0 = p["sd"]
        atm = int(round(p["spot"] / step) * step)
        expr, alt_expr = ("sell_itm", "buy") if short else ("buy", "sell_itm")
        k0, opt, _ = D.pick_strike(expr, d, atm, step)
        k, q = D.nearest_quoted(o, mins[i + 1], k0, opt, "bid" if short else "ask", step, P.get("fallback_steps", 0))
        if q is None:
            return skip(t, pb, f"no quote for {k0} {opt} within 3 min (nor within {P.get('fallback_steps', 0)} strikes)", "v6")
        r_fut = d * (p["fc"] - stop0)
        if r_fut <= 0:
            return skip(t, pb, f"stop {stop0:,.0f}f on the wrong side of {p['fc']:,.0f}f", "v6")
        stop, target, ext, why, je = stop0, target0, False, None, len(mins) - 1
        for j in range(i + 1, len(mins)):
            x = per[j]
            if x["fc"] is None:
                continue
            edge, far = (x["fl"], x["fh"]) if d == 1 else (x["fh"], x["fl"])
            rj, dj = regime(ms.get(x["t"]) or {})
            if edge is not None and d * (edge - stop) <= 0:
                why = "STOP" if stop == stop0 else "STOP at entry (after the extension)"
            elif far is not None and d * (far - target) >= 0:
                if not ext and fuel(x, d):
                    ext, stop, target = True, p["fc"], target + d * sd0     # the HOLD extension, once
                else:
                    why = ("TARGET VWAP" if pb == "FD" else "TARGET band") + (" +1σ (extended)" if ext else "")
            elif rj == "TREND" and dj == -d:
                why = "REGIME: state turned TREND against"
            elif D.hm2m(x["t"]) >= close_m:
                why = f"TIME {P['close_at']}"
            elif short and dte == 0 and D.hm2m(x["t"]) >= D.hm2m("14:29"):
                why = "0 DTE 14:30 (sold option, expiry unwind)"
            if why:
                je = j
                break
        why = why or "END OF RECORD"
        jx = je if why == "END OF RECORD" else je + 1
        qx, tail = V4._quote_after(o, jx, k, opt, "ask" if short else "bid")
        if qx is None:
            return skip(t, pb, f"could not check — no exit quote for {k} {opt}", "v6")
        ka0, aopt, ashort = D.pick_strike(alt_expr, d, atm, step)
        ka, qa = D.nearest_quoted(o, mins[i + 1], ka0, aopt, "bid" if ashort else "ask", step, P.get("fallback_steps", 0))
        qb = V4._quote_after(o, jx, ka, aopt, "ask" if ashort else "bid")[0] if qa else None
        c = V5.card(p, d)
        fam = V5.families(c)
        margin = sum(v == "with" for v in fam.values()) - sum(v == "against" for v in fam.values())
        delta = abs(q["delta"]) if isinstance(q.get("delta"), (int, float)) and q["delta"] else 0.5
        r_prem = delta * r_fut * (P["gamma_x"] if short else 1.0)
        lots = int(max(P["lots_min"], min(P["lots_max"], math.floor(P["risk_rs"] / max(1e-9, r_prem * lot)))))
        pts = (q["px"] - qx["px"]) if short else (qx["px"] - q["px"])
        apts = None if not qb else (qa["px"] - qb["px"]) if ashort else (qb["px"] - qa["px"])
        fx = per[je]["fc"]
        busy = je
        setup = pb + ("+" if margin >= STRONG_BY else "") + (("▲" if d == 1 else "▼") if pb == "FD" else "")
        rows.append({
            "idx": idx, "day": day, "dte": dte, "setup": setup, "pb": pb, "dir": "▲" if d == 1 else "▼",
            "side": "SELL" if short else "BUY", "structure": ("short_" if short else "long_") + ("put" if opt == "PE" else "call"),
            "opt": opt, "strike": k, "expiry": o.get("expiry"), "lots": lots,
            "entry_t": t, "entry_fill_ts": q["ts"], "entry_px": q["px"], "exit_t": mins[je], "exit_fill_ts": qx["ts"],
            "exit_px": qx["px"], "prem_pts": round(pts, 2), "entry_fc": p["fc"], "exit_fc": fx,
            "fut_pts": round((fx - p["fc"]) * d, 1) if fx is not None else None,
            "stop_fut": round(stop0, 1), "stop_last": round(stop, 1), "target_fut": round(target0, 1), "r_fut": round(r_fut, 1),
            "r_prem": round(r_prem, 2), "R": round(pts / r_prem, 2), "rs": round(pts * lot * lots),
            "exit_why": why + tail, "extended": ext, "z0": round(z0, 2), "z": round(z, 2),
            "state": s.get("word"), "vol": vol, "card": c, "families": fam, "margin": margin, "mirror": mirror(per, i),
            "alt": qb and {"side": "SELL" if ashort else "BUY", "opt": aopt, "strike": ka, "prem_pts": round(apts, 2), "rs_lot": round(apts * lot)},
            "reads": {"card": " · ".join(f"{f} {v}" for f, v in fam.items())},
        })
        if k != k0:
            rows[-1]["fallback"] = {"planned": k0, "used": k}

    for i, t in enumerate(mins):
        m = D.hm2m(t)
        if (m - 555) % 3 != 2 or i < 2:
            continue
        bar = per[i - 2:i + 1]
        if [D.hm2m(x["t"]) for x in bar] != [m - 2, m - 1, m] or any(x[k] is None for x in bar for k in ("fc", "fh", "fl")):
            continue
        p = per[i]
        s = ms.get(t) or {}
        reg, dreg = regime(s)
        vol = s.get("vol")
        coil.append(vol == "CONTRACTING")
        if not p.get("vwap") or not p.get("sd"):
            no_band += 1
            continue
        z = (p["fc"] - p["vwap"]) / p["sd"]
        hi, lo = max(x["fh"] for x in bar), min(x["fl"] for x in bar)
        dl = [x.get("delta") for x in bar]
        flow = None if any(v is None for v in dl) else sum(dl)
        if t < OPEN_AT or i <= busy:                                  # in a trade: nothing arms, nothing triggers
            continue
        if armed:
            a = armed
            if a["pb"] == "FD":
                fd = a["d"]
                a["ext"] = max(a["ext"], hi) if fd == -1 else min(a["ext"], lo)
                if reg == "TREND" and dreg == -fd:
                    skip(t, "FD", f"band walk: state {s.get('word')}, do NOT fade", "no"); armed = None
                elif abs(z) < CHOP_Z:
                    skip(t, "FD", "disarmed: back inside 1σ before the reclaim", "no"); armed = None
                elif abs(z) < ARM_Z:
                    a["n_in"] += 1
                    if a["n_in"] >= RECLAIM:
                        armed = None
                        if flow is None:
                            skip(t, "FD", "could not check — the reclaim bar's delta is not on the record", "unread")
                        elif fd * flow <= 0:
                            skip(t, "FD", f"reclaim without the fade side's aggression (bar delta {flow:+.0f})", "no")
                        else:
                            enter(i, "FD", fd, a["ext"] - fd * POKE * p["sd"], p["vwap"], z, a["z0"])
                else:
                    a["n_in"] = 0
                continue
            if a["pb"] == "PB":
                d = a["d"]
                a["ext"] = min(a["ext"], lo) if d == 1 else max(a["ext"], hi)
                if reg != "TREND" or dreg != d:
                    skip(t, "PB", f"disarmed: state {s.get('word')}", "no"); armed = None
                elif d * z < 0:
                    skip(t, "PB", "disarmed: a close through VWAP (the home is lost)", "no"); armed = None
                elif d * z > CHOP_Z:
                    if flow is None:
                        skip(t, "PB", "could not check — the resume bar's delta is not on the record", "unread")
                    elif d * flow <= 0:
                        skip(t, "PB", f"resume without the trend's aggression (bar delta {flow:+.0f})", "no")
                    else:
                        armed = None
                        enter(i, "PB", d, a["ext"] - d * POKE * p["sd"], p["vwap"] + d * 2 * p["sd"], z, a["z0"])
                continue
        coiled = len(coil) > COIL_OF and sum(coil[-COIL_OF - 1:-1]) >= COIL_N
        goosed = goosed and coiled                                        # one goose per coil: it re-arms when the coil breaks
        if coiled and not goosed and abs(z) >= EXT_Z:
            d = 1 if z > 0 else -1
            goosed, armed = True, None
            enter(i, "GG", d, (lo if d == 1 else hi) - d * POKE * p["sd"], p["fc"] + d * p["sd"], z, z)
            continue
        if reg == "BALANCE" and abs(z) >= ARM_Z:
            if vol == "EXPANDING":
                skip(t, "FD", "RANGE + EXPANDING: stand aside (spec §5)", "no")
            else:
                armed = {"pb": "FD", "d": -1 if z > 0 else 1, "ext": hi if z > 0 else lo, "n_in": 0, "z0": z}
        elif reg == "TREND" and 0 <= dreg * z <= CHOP_Z:
            armed = {"pb": "PB", "d": dreg, "ext": lo if dreg == 1 else hi, "n_in": 0, "z0": z}
    if no_band:
        skip(None, "FD", f"could not check — no VWAP / sigma on {no_band} three-minute closes", "unread")
    return rows, skipped


def counts(skipped):
    out = {"no": 0, "unread": 0, "v6": 0}
    for s in skipped:
        out[s["skip"]] = out.get(s["skip"], 0) + 1
    return out


def insample(first, last):
    """The run check over recorded days on fresh frames (the lab's cache/ is never written). Tunes nothing."""
    now = dt.datetime.now()
    if now.weekday() < 5 and "09:15" <= f"{now:%H:%M}" < "15:40":
        raise SystemExit("never in market hours (09:15-15:40): run after the close")
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "review", "out")
    cache = os.path.join(out_dir, "cache")                        # the fresh-frame copies v5.insample makes (git-ignored)
    os.makedirs(cache, exist_ok=True)
    import features          # noqa: E402
    import jarvis            # noqa: E402
    rows, sk, L = [], [], []
    for idx in IDXS:
        for day in (x for x in jarvis.days()[idx] if first <= x <= last):
            p = os.path.join(cache, f"v5_{idx}_{day}.json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    o = json.load(f)
            else:
                o = json.loads(json.dumps(features.extract(idx, day, save=False), default=str))
                with open(p + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(o, f, separators=(",", ":"))
                os.replace(p + ".tmp", p)
            r, s = run_day(o)
            rows, sk = rows + r, sk + s
            print(f"{idx} {day}: {len(r)} trade(s) · skips {counts(s)}", flush=True)
    L += [f"# v6 SIGMA IN-SAMPLE run check {first} -> {last} · run {now:%Y-%m-%d %H:%M} — NOT evidence; no number moves on it", ""]
    for idx in IDXS:
        for name in ("FD▲", "FD▼", "PB", "GG"):
            g = [r for r in rows if r["idx"] == idx and r["setup"].replace("+", "") == name]
            f = [r["fut_pts"] for r in g]
            L.append(f"{idx:7s} {name:4s} n {len(g)} · W {sum(x > 0 for x in f)} / L {sum(x <= 0 for x in f)} · fut {sum(f):+,.0f} pts"
                     f" (without best {sum(f) - max(f, default=0):+,.0f}) · Rs/lot {sum(r['rs'] / r['lots'] for r in g):+,.0f}"
                     f" · extended {sum(r['extended'] for r in g)}" + (" · INCONCLUSIVE (n < 15)" if len(g) < 15 else ""))
    L += ["", f"SKIPs {counts(sk)}"]
    why = {}
    for s in sk:
        k = f"{s['setup']}: " + s["why"].split(":")[0].split("(")[0].strip()[:60]
        why[k] = why.get(k, 0) + 1
    L += [f"  {n:3d} × {k}" for k, n in sorted(why.items(), key=lambda x: -x[1])] + [""]
    for r in rows:
        mr = r["mirror"] or {}
        L.append(f"  {r['idx']} {r['day']} {r['setup']:5s} {r['side']} {'-' if r['side'] == 'SELL' else '+'}{r['opt']}{r['strike']} {r['entry_t']}→{r['exit_t']} "
                 f"fut {r['fut_pts']:+,.0f} · Rs/lot {r['rs'] / r['lots']:+,.0f} (alt {r['alt']['rs_lot'] if r['alt'] else '—'}) · z {r['z0']:+.1f}→{r['z']:+.1f} · "
                 f"{r['state']} · {r['vol']} · mirror {mr.get('sum')} · margin {r['margin']:+d} · {r['exit_why']}")
    with open(os.path.join(out_dir, "v6_insample.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n" + "\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--insample", nargs=2, metavar=("FIRST", "LAST"), required=True)
    insample(*ap.parse_args().insample)
