"""v5.py -- the VWAP line: a pullback to the trend leg's OWN anchored-VWAP band (7 Nov 2026, her "explore all possible
way how trader use vwap its standard deviation ... create a algo ... use confluence from the data to make it stronger").
A SHADOW line only, beside demo_sell / demo_buy / v2 / v3 / v4. NO ORDER PATH. Reads only what features.extract stored.

WHY THIS ONE PLAY. The research (7 Nov, sources in review/V5.md) lists ~16 ways traders use VWAP and its bands. This
stack already trades or logs the classic ones: the outer-band fade is her zone (§1b / §1r, FADE §1i, the demo's C, v4),
the session-VWAP pullback is RIDE (§1j), the first-hour ride is A; the VWAP-side regime filter, the band squeeze, d2
alone, selling any upper band and the ORB are dead here (research-findings §2). What nothing here has is an ANCHORED
VWAP: on a trend day the session VWAP is left far behind (5 Nov 13:15: price 2.4 sigma out), so a pullback never comes
back to it and the lines stay flat on a running leg (ALGO-REVIEW 5 Nov: 3 Nov and 5 Nov, no entry after 10:12). The
leg's own VWAP, anchored at the leg's origin, is the cost basis of everyone who traded the leg; its 1-sigma band sits
about a fifth of the leg back from the high. It is in sigma of the leg itself, so no number is in index points (A260).
The only published measurement in favour of any VWAP rule is trend-side use with VWAP as a trailing stop (Zarattini,
Aziz, Barbon, SPY 2007-2024); the anchored pullback itself is lore with no numbers. So: a hypothesis, judged forward.

REGISTERED BEFORE ANY ROW WAS COMPUTED (7 Nov; the frames seen were one NIFTY day's field shapes, 5 Nov 13:15):
  WHERE    NIFTY only. The anchor is volume-weighted and the frame carries no SENSEX futures volume (5 Nov: vol None on
           377 of 377 minutes [M]); NIFTY + SENSEX the same way is one bet anyway (quant/REVIEW §5).
  ANCHOR   The current leg of legs.py while its quality is TREND: direction d, origin minute t0. Over the 1-min futures
           bars from t0 to now: AVWAP = sum(v*c) / sum(v), sigma = sqrt(sum(v*(c - AVWAP)^2) / sum(v)) -- the frame's own
           band formula (jarvis.py) on the leg's window. At least 9 minutes of leg.
  BARS     3-minute bars counted from 09:15 (her bars), judged at their close. A bar with a hole is not judged.
  ARM      A 3-min close at z >= 1.5, z = d * (close - AVWAP) / sigma: the leg is accepted outside its band.
  TRIGGER  "HOME": while armed, a 3-min bar whose worst price reached the home band (AVWAP + d * 1 sigma) and whose
           close is back outside it, with the bar's delta on the trend's side. A 3-min close on the wrong side of the
           AVWAP disarms. After a trigger the leg must be accepted outside again before another.
           (1.5 = legs.TREND_Z · 1.0 = legs.Z_INSIDE, "the band is the trend's home" · the bar shape is READ-V2 §E's.)
  LEGAL    Jarvis's market state at that minute reads TREND the same way (spec 2026-11-06 §5: a with-trend pullback is
           legal in TREND at any volatility). 10:00 <= t < 15:00 (her 7 Nov 04:00 rule "after 10 am, once the bands are
           formed"; was 09:45 until then, before any forward row). One trade at a time.
  EXPRESS  BUY the trend side at ATM (spec §5: TREND -> buy the pullback). Her with-trend SALE (the other side, one step
           ITM) is priced on the same minutes and logged on the row as `alt`: recorded, never traded (both ways, §1h).
  STOP     On the future, intrabar on 1-min bars: AVWAP - d * 0.25 sigma at entry, sigma frozen (RIDE §2's poke).
  TRAIL    The line follows the anchored VWAP (AVWAP now - d * 0.25 sigma at entry) and only moves toward price.
  EXITS    The line · an opposite TREND leg (the demo's PALAT exit) · 15:00.
  CARD     Fourteen reads at the decision minute (ten on 7 Nov 01:00; four micro reads and BANKNIFTY added 7 Nov 03:30 on
           her "can we add that", before the first forward day), each with / against / none / unread for the trade's
           direction, in five families that vote by the majority of their reads (one family, one vote):
             options OI    Sides · writers +-7 · trapped writers · wall ahead · the §1d fronts (RIDE's OI check)
             futures flow  speed · effort per point (lam_x >= 2, legs.FAST's x2 convention) · the fut-OI story
             handshake     the last answer
             cross-index   all three · BANKNIFTY's 5-min move
             micro         the book's top-5 depth lean · option sweeps (senses, 5 min) · the surface's skew change (15
                           min) · India VIX's change (15 min)   -- signs in BOOK_LEAN's note; features.micro_rows
           The card NEVER gates. A row is "HM+" when (families with) - (families against) >= 2, else "HM".
  PREDICTIONS  P1 all rows (HM and HM+): futures points summed > 0 at n >= 20.
               P2 HM+ rows make more Rs per lot per trade than HM rows, judged at >= 15 rows each.
  KILL     V5-K1 at 20 rows: futures points without the best <= 0 -> KILL the line.
           V5-K2 at 15 HM+ and 15 HM rows: HM+'s Rs per lot per trade <= HM's -> the card is retired (it made nothing
                 stronger); the trigger alone is then judged by K1.
           V5-K3 -6R from peak -> stop, her review.
  FORWARD from V5_FROM in the evening shadow. The in-sample run below is a run check, NOT evidence: every day in it was
  already looked at by the engine's tuning, and no number above may move on it. Variant ledger 94 -> 95.
  New numbers: the HM+ margin (2) and the effort bar (2.0). Every other number is the stack's own.

SKIPs, never pooled (the 5 Nov caution): `no` a read said no · `unread` something could not be checked · `v5` its own
refusal (in a trade, no quote). Fills as replay.py: the first chain snapshot of the next minute, buy at ask, sell at bid.

    python v5.py --insample 2026-09-22 2026-11-06     the run check (after 15:40 only; fresh frames, lab cache untouched)
"""
import argparse
import datetime as dt
import json
import math
import os

import replay as D
import v4 as V4      # _quote_after: the exit fill, the same one v4 uses

V5_FROM = "2026-11-09"
IDX = "NIFTY"
ARM_Z, HOME_Z, POKE, ANCHOR_MIN, OPEN_AT = 1.5, 1.0, 0.25, 9, "10:00"     # 7 Nov 04:00, her "after 10 am": was 09:45
EFFORT_X, STRONG_BY = 2.0, 2
FAMILY = {"options OI": ("sides", "wf7", "trapped", "wall_ahead", "front"), "futures flow": ("speed", "effort", "fut_oi"),
          "handshake": ("answer",), "cross-index": ("all3", "bnf"), "micro": ("book", "sweeps", "skew", "vix")}
FLIP = {"with": "against", "against": "with"}
BOOK_LEAN, SWEEP_WIN = 0.2, 5     # 7 Nov (her "can we add that"): the fifth family, from features.micro_rows. Signs, registered
                                  # before any forward row: book  top-5 depth leaning the trade's way by >= 0.2 of itself (oi-lab's
                                  # "a stacked bid at a low is a warning" says the sign may be the other way: forward decides) ·
                                  # sweeps  net option sweeps over 5 min, buyers of the trade-side option minus the other side ·
                                  # skew  the surface's b over 15 min: puts richer (b falling) is with a down trade ·
                                  # vix  over 15 min: falling is with an up trade · bnf  BANKNIFTY's 5-min move with the trade.


def _sign(v, d, dead=0.0):
    if v is None:
        return "unread"
    return "with" if d * v > dead else "against" if d * v < -dead else "none"


def anchored(per, i0, i):
    """(AVWAP, sigma) of the 1-min futures closes from index i0 to i, volume-weighted; None with no volume there."""
    sv = svp = svpp = 0.0
    for p in per[i0:i + 1]:
        c, v = p.get("fc"), p.get("vol")
        if c is None or not v:
            continue
        sv, svp, svpp = sv + v, svp + v * c, svpp + v * c * c
    if not sv:
        return None
    av = svp / sv
    return av, math.sqrt(max(0.0, svpp / sv - av * av))


def card(p, d, per=None, i=None):
    """The reads at minute row p for a trade in direction d (fourteen, in five families; per + i give the sweeps their
    5-min window). Jarvis's count is signed for the leg's lean (jarvis.count)."""
    lean, out = p.get("lean"), {}
    mc = p.get("micro") or {}
    out["book"] = _sign((mc.get("book") or {}).get("top5"), d, BOOK_LEAN)
    win = [x.get("micro") or {} for x in (per[max(0, i - SWEEP_WIN + 1):i + 1] if per is not None and i is not None else [p])]
    sw = [m["sweeps"] for m in win if m.get("sweeps")]
    out["sweeps"] = "unread" if not sw else _sign(sum((s[0] - s[1]) - (s[2] - s[3]) for s in sw), d)
    out["skew"] = _sign(mc.get("skew15"), d)          # b falling = puts richer = with a down trade (d = -1)
    out["vix"] = _sign(mc.get("vix15"), -d)
    out["bnf"] = _sign(mc.get("bnf5"), d)
    got = {k: (s, tx) for k, s, tx in (p.get("pieces") or ())}
    for k in ("sides", "wf7", "trapped", "wall_ahead", "speed", "fut_oi", "answer", "all3"):
        s, tx = got.get(k, (None, ""))
        if lean not in (1, -1) or s is None or str(tx).startswith("could not check"):
            out[k] = "unread"
        else:
            out[k] = "none" if s not in FLIP else s if lean == d else FLIP[s]
    a, b = D.front_state(p, "PE" if d == 1 else "CE")[1], D.front_state(p, "CE" if d == 1 else "PE")[1]
    out["front"] = "unread" if a is None else "with" if a == "BUILDING" and b != "BUILDING" else "against" if a == "UNWINDING" else "none"
    lx = p.get("lam_x")
    out["effort"] = "unread" if lx is None else "with" if lx >= EFFORT_X else "none"
    return out


def families(c):
    """One vote per family: the majority of its reads."""
    out = {}
    for f, ks in FAMILY.items():
        w, a = sum(c[k] == "with" for k in ks), sum(c[k] == "against" for k in ks)
        out[f] = "with" if w > a else "against" if a > w else "unread" if all(c[k] == "unread" for k in ks) else "none"
    return out


def run_day(o, P=None):
    """One index-day -> (rows, skipped). Causal: a decision at the close of minute i reads minutes <= i, fills at i + 1."""
    P = P or D.P
    idx, day, mins, per = o["idx"], o["day"], o["mins"], o["per"]
    step, lot, dte = o["step"], o["lot"], o["dte"]
    rows, skipped = [], []

    def skip(t, why, kind):
        skipped.append({"idx": idx, "day": day, "t": t, "setup": "HM", "why": why, "skip": kind})

    t0 = mins[0] if mins else None
    if not o.get("mstate"):
        skip(t0, "could not check — " + (o.get("mstate_note") or "this cache has no market state (built before v4)"), "unread")
        return rows, skipped
    if not any(p.get("vol") for p in per):
        skip(t0, "could not check — no futures volume on this frame (the anchor is volume-weighted)", "unread")
        return rows, skipped
    ms = {r["t"]: r for r in o["mstate"]}
    ix = {t: i for i, t in enumerate(mins)}
    armed, busy = {}, -1
    close_m = D.hm2m(P["close_at"]) - 1
    for i, t in enumerate(mins):
        m = D.hm2m(t)
        if (m - 555) % 3 != 2 or i < 2:
            continue
        bar = per[i - 2:i + 1]
        if [D.hm2m(x["t"]) for x in bar] != [m - 2, m - 1, m] or any(x[k] is None for x in bar for k in ("fc", "fh", "fl")):
            continue                                              # a hole in the bar: not judged
        p, g = per[i], per[i].get("leg") or {}
        if g.get("quality") != "TREND" or g.get("dir") not in (1, -1) or g.get("origin_t") not in ix:
            continue
        d, i0, key = g["dir"], ix[g["origin_t"]], (g["dir"], g["origin_t"])
        a = anchored(per, i0, i)
        if i - i0 < ANCHOR_MIN or not a or a[1] <= 0:
            continue
        av, sg = a
        z = d * (p["fc"] - av) / sg
        if not armed.get(key):
            armed[key] = z >= ARM_Z
            continue
        if z < 0:                                                 # closed on the wrong side of its own VWAP
            armed[key] = False
            continue
        band = av + d * HOME_Z * sg
        worst = min(x["fl"] for x in bar) if d == 1 else max(x["fh"] for x in bar)
        if d * (worst - band) > 0 or d * (p["fc"] - band) <= 0:   # never reached home, or still inside it
            continue
        armed[key] = False                                        # a trigger: the next one needs a new acceptance
        dl = [x.get("delta") for x in bar]
        s = ms.get(t) or {}
        if any(v is None for v in dl):
            skip(t, "could not check — the bar's delta is not on the record", "unread")
        elif d * sum(dl) <= 0:
            skip(t, f"closed back out without the trend side's aggression (bar delta {sum(dl):+.0f})", "no")
        elif not s.get("word"):
            skip(t, "could not check — no market state at this minute", "unread")
        elif not str(s["word"]).startswith("TREND") or s.get("dir") != d:
            skip(t, f"state {s['word']}: a with-trend pullback is not legal", "no")
        elif t < OPEN_AT:
            skip(t, f"before {OPEN_AT}: no trade", "no")
        elif t >= P["no_new_after"] or i + 1 >= len(mins):
            skip(t, f"at or after {P['no_new_after']}: no new trade (her practice)", "v5")
        elif i <= busy:
            skip(t, f"in a trade until {mins[busy]}", "v5")
        elif p.get("spot") is None:
            skip(t, "could not check — no spot at this minute", "unread")
        else:
            atm = int(round(p["spot"] / step) * step)
            k0, opt, _ = D.pick_strike("buy", d, atm, step)
            k, q = D.nearest_quoted(o, mins[i + 1], k0, opt, "ask", step, P.get("fallback_steps", 0))
            if q is None:
                skip(t, f"no quote for {k0} {opt} within 3 min (nor within {P.get('fallback_steps', 0)} strikes)", "v5")
                continue
            stop0 = av - d * POKE * sg
            stop, why, je = stop0, None, len(mins) - 1
            for j in range(i + 1, len(mins)):
                x = per[j]
                if x["fc"] is None:
                    continue                                      # a blind minute decides nothing (the demo's rule)
                edge = x["fl"] if d == 1 else x["fh"]
                if edge is not None and d * (edge - stop) <= 0:
                    why = "STOP" if stop == stop0 else "TRAIL (anchored VWAP)"
                elif x.get("lean") == -d and (x.get("leg") or {}).get("quality") == "TREND":
                    why = "PALAT (opposite TREND leg)"
                elif D.hm2m(x["t"]) >= close_m:
                    why = f"TIME {P['close_at']}"
                if why:
                    je = j
                    break
                aj = anchored(per, i0, j)
                if aj and d * (aj[0] - d * POKE * sg - stop) > 0:
                    stop = aj[0] - d * POKE * sg                  # the line follows the leg's VWAP, toward price only
            why = why or "END OF RECORD"
            jx = je if why == "END OF RECORD" else je + 1
            qx, tail = V4._quote_after(o, jx, k, opt, "bid")
            if qx is None:
                skip(t, f"could not check — no exit quote for {k} {opt}", "v5")
                continue
            ka0, aopt, _ = D.pick_strike("sell_itm", d, atm, step)
            ka, qa = D.nearest_quoted(o, mins[i + 1], ka0, aopt, "bid", step, P.get("fallback_steps", 0))
            qb = V4._quote_after(o, jx, ka, aopt, "ask")[0] if qa else None
            c = card(p, d, per, i)
            fam = families(c)
            margin = sum(v == "with" for v in fam.values()) - sum(v == "against" for v in fam.values())
            r_fut = d * (p["fc"] - stop0)
            delta = abs(q["delta"]) if isinstance(q.get("delta"), (int, float)) and q["delta"] else 0.5
            r_prem = delta * r_fut
            lots = int(max(P["lots_min"], min(P["lots_max"], math.floor(P["risk_rs"] / max(1e-9, r_prem * lot)))))
            pts, fx = qx["px"] - q["px"], per[je]["fc"]
            busy = je
            rows.append({
                "idx": idx, "day": day, "dte": dte, "setup": "HM+" if margin >= STRONG_BY else "HM",
                "dir": "▲" if d == 1 else "▼", "side": "BUY", "structure": "long_" + ("put" if opt == "PE" else "call"),
                "opt": opt, "strike": k, "expiry": o.get("expiry"), "lots": lots,
                "entry_t": t, "entry_fill_ts": q["ts"], "entry_px": q["px"], "exit_t": mins[je], "exit_fill_ts": qx["ts"],
                "exit_px": qx["px"], "prem_pts": round(pts, 2), "entry_fc": p["fc"], "exit_fc": fx,
                "fut_pts": round((fx - p["fc"]) * d, 1) if fx is not None else None,
                "stop_fut": round(stop0, 1), "stop_last": round(stop, 1), "r_fut": round(r_fut, 1),
                "r_prem": round(r_prem, 2), "R": round(pts / r_prem, 2), "rs": round(pts * lot * lots),
                "exit_why": why + tail,
                "anchor": {"t0": g["origin_t"], "avwap": round(av, 1), "sigma": round(sg, 1), "z": round(z, 2),
                           "leg_pts": g.get("pts"), "session_z": round((p["fc"] - p["vwap"]) / p["sd"], 2) if p.get("vwap") and p.get("sd") else None},
                "state": s["word"], "vol": s.get("vol"), "card": c, "families": fam, "margin": margin,
                "alt": qb and {"side": "SELL", "opt": aopt, "strike": ka, "prem_pts": round(qa["px"] - qb["px"], 2),
                               "rs_lot": round((qa["px"] - qb["px"]) * lot)},
                "reads": {"card": " · ".join(f"{f} {v}" for f, v in fam.items())},
            })
            if k != k0:
                rows[-1]["fallback"] = {"planned": k0, "used": k}
    return rows, skipped


def counts(skipped):
    out = {"no": 0, "unread": 0, "v5": 0}
    for s in skipped:
        out[s["skip"]] = out.get(s["skip"], 0) + 1
    return out


def insample(first, last):
    """The run check: v5 over recorded NIFTY days on fresh frames (the lab's cache/ is never written). Tunes nothing."""
    now = dt.datetime.now()
    if now.weekday() < 5 and "09:15" <= f"{now:%H:%M}" < "15:40":
        raise SystemExit("never in market hours (09:15-15:40): run after the close")
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "review", "out")
    cache = os.path.join(out_dir, "cache")                       # git-ignored; restart-safe copies of the fresh frames
    os.makedirs(cache, exist_ok=True)
    import features          # noqa: E402  chdir to tapemap (jarvis reads data/ by relative path)
    import jarvis            # noqa: E402
    rows, sk, L = [], [], []
    for day in (x for x in jarvis.days()[IDX] if first <= x <= last):
        p = os.path.join(cache, f"v5_{IDX}_{day}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                o = json.load(f)
        else:
            o = json.loads(json.dumps(features.extract(IDX, day, save=False), default=str))   # = the cache's shape
            with open(p + ".tmp", "w", encoding="utf-8") as f:
                json.dump(o, f, separators=(",", ":"))
            os.replace(p + ".tmp", p)
        r, s = run_day(o)
        rows, sk = rows + r, sk + s
        print(f"{day}: N {o['N']} · {len(r)} trade(s) · skips {counts(s)}", flush=True)
    L += [f"# v5 IN-SAMPLE run check {first} -> {last} ({IDX}) · run {now:%Y-%m-%d %H:%M} — NOT evidence; no number moves on it", ""]
    for name, g in (("all (the control)", rows), ("HM+", [r for r in rows if r["setup"] == "HM+"]), ("HM", [r for r in rows if r["setup"] == "HM"])):
        f = [r["fut_pts"] for r in g]
        alt = [r["alt"]["rs_lot"] for r in g if r["alt"]]
        L.append(f"{name:18s} n {len(g)} · W {sum(x > 0 for x in f)} / L {sum(x <= 0 for x in f)} · fut {sum(f):+,.0f} pts"
                 f" (without best {sum(f) - max(f, default=0):+,.0f}) · bought Rs/lot {sum(r['rs'] / r['lots'] for r in g):+,.0f}"
                 f" · sold alt Rs/lot {sum(alt):+,.0f} (n {len(alt)})" + (" · INCONCLUSIVE (n < 15)" if len(g) < 15 else ""))
    L += ["", f"SKIPs {counts(sk)}  (unread = something could not be checked)"]
    why = {}
    for s in sk:
        k = s["why"].split(":")[0].split("(")[0].strip()[:70]
        why[k] = why.get(k, 0) + 1
    L += [f"  {n:3d} × {k}" for k, n in sorted(why.items(), key=lambda x: -x[1])] + [""]
    for r in rows:
        L.append(f"  {r['day']} {r['setup']:3s} {r['dir']} +{r['opt']}{r['strike']} {r['entry_t']}→{r['exit_t']} fut {r['fut_pts']:+,.0f} · "
                 f"Rs/lot {r['rs'] / r['lots']:+,.0f} (sold alt {r['alt']['rs_lot'] if r['alt'] else '—'}) · leg from {r['anchor']['t0']} "
                 f"{r['anchor']['leg_pts']} pts · session z {r['anchor']['session_z']} · {r['state']} · margin {r['margin']:+d} · {r['exit_why']}")
    with open(os.path.join(out_dir, "v5_insample_rows.jsonl"), "w", encoding="utf-8") as f:     # the Algo tab's seen rows
        f.writelines(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows)
    with open(os.path.join(out_dir, "v5_insample.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n" + "\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--insample", nargs=2, metavar=("FIRST", "LAST"), required=True)
    insample(*ap.parse_args().insample)
