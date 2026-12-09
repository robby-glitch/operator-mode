# -*- coding: utf-8 -*-
"""Her 30 Nov reading, counted on the recorded days (research only; LIVE-DAY-2026-11-30.md H1-H8). DESCRIPTION ONLY:
every day here was already seen, and the pieces were worded on 17 Nov and 30 Nov. Counts and sums, never a rate.
Definitions FROZEN before the first run (30 Nov, after the close). Known at the trigger close = minutes < t + 3. NIFTY fut.

  F15     her first-15 skip: a completed 15-min candle wholly beyond the first-15 range on the push side (wl_trade2.clean15)
  STRUCT  a pullback held, then a new extreme: on the push side, a new day extreme was made after a pullback of >= 1 sigma
          (her 3-min bands, sigma at the pullback's deepest bar) that began at or after 09:30 and did not take out the
          day's other extreme as it stood when the earlier extreme was made
  ALL3    SENSEX and BANKNIFTY futures each made a new day extreme on the push side within their last five 3-min bars
  WRITERS wl_build's one_sided: the push side's writers hold >= 70% of the day's writing (rebuilt minute OI, ends 9 Nov)
  PRIOR   the last earlier same-side signal today was stopped before this close: SLOW if a 3-min bar closed beyond VWAP in
          its favour between its entry and its stop, FAST if none did
  TRAIL   her "VWAP is the first target" (H4): after a 3-min close beyond VWAP in the trade's favour, exit at the first
          3-min close back through VWAP; the plan's stop still applies; otherwise the plan's 15:00 outcome
  INIT    futures OI rose between the entry and that first VWAP close (fresh positions on the trade's side)
  OTHER   between the entry and that close, the other side's writers added (SELL: put OI up; BUY: call OI up; <= 9 Nov)

Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/wl_read.py   -> wl_read_out.txt + tables
Read-only on data/. 30 Nov itself is never counted: it is only the self-check at the end."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wl_build as W        # noqa: E402
import wl_trade2 as T2      # noqa: E402

cb, ruler, M, HM, X, B = W.cb, W.ruler, W.M, W.HM, W.X, W.B
LAST = getattr(X, "LAST", M("15:00"))
FEW = 15


def bars(day, idx="NIFTY"):
    try:
        ones = ruler.ones_of(day) if idx == "NIFTY" else ruler.ones_of(day, idx)
    except Exception:
        return [], []
    ones = [b for b in ones or [] if b]
    if ones and "vwap" not in ones[0]:
        ones = [b for b in cb.vwap_bands(ones) if b]
    ones = [b for b in ones if b.get("c") is not None]
    b3 = [b for b in ruler.bands(ones, 3) if b.get("vwap") is not None and b.get("u1") and b["u1"] > b["vwap"]]
    return ones, b3


def struct(up, P, ones=()):
    """Number of new day extremes on the push side (P = +1 up) made after a held pullback of >= 1 sigma.
    ones = the 1-min candles: the band bars start only once the bands are warm, so the day's extremes before the first
    band bar are seeded from them (without it the opening low is missing and every pullback reads as a new day low)."""
    hi = opp = opp_at_hi = pull = pull_sd = None
    pre = [b for b in ones if up and b["t"] < up[0]["t"]]
    if pre:
        hi = max(b["h"] for b in pre) if P > 0 else min(b["l"] for b in pre)
        opp = opp_at_hi = min(b["l"] for b in pre) if P > 0 else max(b["h"] for b in pre)
    n = 0
    for b in up:
        e, o = (b["h"], b["l"]) if P > 0 else (b["l"], b["h"])
        if hi is None:
            hi, opp, opp_at_hi = e, o, o
            continue
        if P * (e - hi) > 0:                                             # a new day extreme on the push side
            if pull is not None and P * (hi - pull) >= pull_sd and P * (pull - opp_at_hi) > 0:
                n += 1
            hi, opp_at_hi, pull = e, opp, None
        elif b["t"] >= "09:30" and (pull is None or P * (o - pull) < 0):
            pull, pull_sd = o, b["u1"] - b["vwap"]
        opp = o if P * (o - opp) < 0 else opp
    return n


def sync(b3o, t, P):
    up = [b for b in b3o if b["t"] <= t]
    if len(up) < 6:
        return None
    ext = max(b["h"] for b in up) if P > 0 else min(b["l"] for b in up)
    return any((b["h"] >= ext) if P > 0 else (b["l"] <= ext) for b in up[-5:])


def trail(ones, b3m, close, px, risk, S):
    """One pass: the plan's alone outcome (execute._alone's own loop) and the VWAP trail on the same minutes."""
    ext = px - S * risk
    ie = next((i for i, b in enumerate(ones) if b["t"] == HM(M(close) - 1)), None)
    r = {"alone": None, "trail": None, "cross": None, "exit": None, "doi": None}
    if ie is None:
        return r
    oi0, last = ones[ie].get("oi"), None
    for b in ones[ie + 1:]:
        m = M(b["t"])
        if m > LAST:
            break
        if (S < 0 and b["h"] > ext) or (S > 0 and b["l"] < ext):
            r["alone"] = round(-abs(risk), 1)
            if r["trail"] is None:
                r["trail"], r["exit"] = r["alone"], "stop"
            break
        last = b["c"]
        bb = b3m.get(HM(m - 2)) if (m - M("09:15")) % 3 == 2 else None      # a 3-min bar closes on this minute
        if r["trail"] is None and bb and bb["c"] != bb["vwap"]:
            fav = (bb["c"] > bb["vwap"]) if S > 0 else (bb["c"] < bb["vwap"])    # the trade's side of VWAP
            if r["cross"] is None and fav:
                r["cross"] = b["t"]
                r["doi"] = None if None in (b.get("oi"), oi0) else b["oi"] - oi0
            elif r["cross"] and not fav:
                r["trail"], r["exit"] = round(S * (bb["c"] - px), 1), b["t"]
    if r["alone"] is None and last is not None:
        r["alone"] = round(S * (last - px), 1)
    if r["trail"] is None:
        r["trail"], r["exit"] = r["alone"], "15:00"
    return r


def stamp_day(day):
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    if not rows:
        return []
    T2.clean15(day, rows)
    ones, b3 = bars(day)
    b3m = {b["t"]: b for b in b3}
    oth = {i: bars(day, i)[1] for i in ("SENSEX", "BANKNIFTY")}
    oi = B.load_oi(day)
    for n, w in enumerate(rows, 1):
        S = 1 if w["side"] == "BUY" else -1
        up = [b for b in b3 if b["t"] <= w["t"]]
        w["first"] = n == 1
        w["sn"] = struct(up, -S, ones)
        w["struct"] = w["sn"] >= 1
        sy = [sync(oth[i], w["t"], -S) for i in ("SENSEX", "BANKNIFTY")]
        w["all3"] = None if None in sy else all(sy)
        w["prior"] = "none"
        for r in rows[:n - 1]:
            if r["side"] == w["side"] and r["stop"] and r["stop"] <= w["close"]:
                trip = any((b["c"] > b["vwap"]) if S > 0 else (b["c"] < b["vwap"]) for b in b3 if r["close"] <= b["t"] <= r["stop"])
                w["prior"] = "SLOW" if trip else "FAST"
        tr = trail(ones, b3m, w["close"], w["px"], w["risk"], S)
        w["tr"] = tr
        w["init"] = None if tr["doi"] is None else tr["doi"] > 0
        w["other"] = None
        if oi and tr["cross"]:
            fo = B.oi_flow(oi, M(w["close"]) - 1, M(tr["cross"]))
            w["other"] = None if not fo else (fo["dpe"] > 0 if S < 0 else fo["dce"] > 0)
    return rows


def grp(out, title, rows, key, val=lambda w: w["pts"]):
    out.append(f"\n{title}")
    g = {}
    for w in rows:
        g.setdefault(str(key(w)), []).append(val(w))
    for k in sorted(g):
        p = g[k]
        out.append(f"  {k:22} {len(p):3d} signals, {sum(v > 0 for v in p):2d} up / {sum(v <= 0 for v in p):2d} down, sum {sum(p):+8.1f}, "
                   f"biggest {max(p):+7.1f}{'   (too few)' if len(p) < FEW else ''}")


def walk_tot(out, lab, res_by_day):
    took = sorted((o[3] for res in res_by_day for o in res if o[1] == "TAKE"), reverse=True)
    left = [o[0]["pts"] for res in res_by_day for o in res if o[1] == "LEAVE" and "skip" in o[2] and o[0]["pts"] is not None]
    out.append(f"  {lab:34} {sum(took):+8.1f} on {len(took)} trades, {sum(t > 0 for t in took)} up / {sum(t <= 0 for t in took)} down, "
               f"without best 3 {sum(took[3:]):+8.1f} | skip left {len(left)} signals, {sum(v > 0 for v in left)} up / "
               f"{sum(v <= 0 for v in left)} down, alone sum {sum(left):+8.1f}, biggest left {max(left, default=0):+.1f}")


def self_check(out):
    """30 Nov (never counted): STRUCT must read no / yes / yes on the 09:48, 12:15 and 12:57 sells; the 09:48 trail about +35."""
    day = "2026-11-30"
    ones, b3 = bars(day)
    b3m = {b["t"]: b for b in b3}
    got = []
    for ln in open(os.path.join(B.TM, "data", "exec", f"{day}.jsonl"), encoding="utf-8"):
        s = json.loads(ln)
        if s.get("kind") != "signal":
            continue
        S = 1 if s["side"] == "BUY" else -1
        n = struct([b for b in b3 if b["t"] <= s["t"]], -S, ones)
        tr = trail(ones, b3m, HM(M(s["t"]) + 3), s["px"], s["risk"], S)
        got.append(n >= 1)
        out.append(f"  30 Nov {s['t']} {s['side']} STRUCT {'yes' if n else 'no'} ({n}) | alone {tr['alone']} | trail {tr['trail']} "
                   f"(VWAP close {tr['cross']}, out {tr['exit']}, fut OI {tr['doi']})")
    assert got[:3] == [False, True, True], got


def main():
    study, hold = W.split()
    out, rows_all, days = [], [], []
    for d in sorted(study + hold):
        rows = stamp_day(d)
        if rows:
            days.append(rows)
            rows_all += rows
    L = []
    for rows in days:
        L.append(f"\n{rows[0]['day']}{' EXPIRY' if rows[0]['E'] else ''}")
        for w in rows:
            t = w["tr"]
            L.append(f"  {w['close']} {w['side']:4} alone {w['pts'] if w['pts'] is not None else 'n/a':>7} best {w['best']} stop {w['stop'] or '-':5} | "
                     f"F15 {'Y' if w['nt'] else '-'} STRUCT {w['sn']} ALL3 {'n/a' if w['all3'] is None else 'Y' if w['all3'] else '-'} "
                     f"WR {'n/a' if w['one_sided'] is None else 'Y' if w['one_sided'] else '-'} PRIOR {w['prior']:4} | "
                     f"trail {t['trail']} cross {t['cross'] or '-'} out {t['exit']} init {w['init']} other {w['other']}")
    ne = [w for w in rows_all if not w["E"] and w["pts"] is not None]
    ex = [w for w in rows_all if w["E"] and w["pts"] is not None]
    bad = [w for w in ne + ex if w["tr"]["alone"] is not None and abs(w["tr"]["alone"] - w["pts"]) > 0.11]
    out.append(f"days {len(days)} | signals with an outcome: {len(ne)} not expiry, {len(ex)} expiry (apart) | "
               f"my alone differs from the plan's on {len(bad)} signals")
    out.append(f"ALL not-expiry signals alone: {len(ne)}, {sum(w['pts'] > 0 for w in ne)} up / {sum(w['pts'] <= 0 for w in ne)} down, sum {sum(w['pts'] for w in ne):+.1f}")
    yn = lambda v: "n/a" if v is None else "yes" if v else "no"                                   # noqa: E731
    grp(out, "A1  F15: her first-15 skip met?", ne, lambda w: yn(w["nt"]))
    grp(out, "A2  STRUCT: pullback held, then a new extreme?", ne, lambda w: yn(w["struct"]))
    grp(out, "A3  F15 x STRUCT", ne, lambda w: f"F15 {yn(w['nt'])} / STRUCT {yn(w['struct'])}")
    grp(out, "A4  ALL3: all three indices at new extremes?", ne, lambda w: yn(w["all3"]))
    grp(out, "A5  WRITERS one-sided for the push (on record to 9 Nov)?", ne, lambda w: yn(w["one_sided"]))
    grp(out, "A6  PRIOR same-side signal stopped: how?", ne, lambda w: w["prior"])
    grp(out, "A7  pieces met out of F15 / STRUCT / ALL3", ne, lambda w: str(sum(bool(w[k]) for k in ("nt", "struct", "all3"))))
    grp(out, "A8  first signal of the day?", ne, lambda w: yn(w["first"]))
    out.append("\nB   THE WALK, not expiry (first signal taken, hold a winner, flip a loser)")
    nedays = [rows for rows in days if not rows[0]["E"]]
    walk_tot(out, "skip = F15 (the frozen walk)", [T2.walk(rows) for rows in nedays])
    walk_tot(out, "skip = F15 or STRUCT", [T2.walk([dict(w, nt=bool(w["nt"] or w["struct"])) for w in rows]) for rows in nedays])
    walk_tot(out, "skip = STRUCT only", [T2.walk([dict(w, nt=bool(w["struct"])) for w in rows]) for rows in nedays])
    out.append("\nC   THE VWAP TRAIL on every not-expiry signal taken alone (same signals, two exits)")
    cr = [w for w in ne if w["tr"]["cross"]]
    out.append(f"  all {len(ne)} signals: alone {sum(w['pts'] for w in ne):+8.1f} | trail {sum(w['tr']['trail'] for w in ne):+8.1f}")
    out.append(f"  reached a 3-min close beyond VWAP: {len(cr)} signals: alone {sum(w['pts'] for w in cr):+8.1f} | trail {sum(w['tr']['trail'] for w in cr):+8.1f}")
    for lab, key in (("INIT (fut OI rose into the VWAP close)", "init"), ("OTHER side's writers added (to 9 Nov)", "other")):
        for val in (True, False, None):
            p = [w for w in cr if w[key] is val]
            if p:
                top = sorted((w["pts"] for w in p), reverse=True)
                out.append(f"  {lab:40} {yn(val):3}: {len(p):3d} signals | alone {sum(w['pts'] for w in p):+8.1f} ({sum(w['pts'] > 0 for w in p)} up / "
                           f"{sum(w['pts'] <= 0 for w in p)} down, without best 3 {sum(top[3:]):+8.1f}) | trail {sum(w['tr']['trail'] for w in p):+8.1f} "
                           f"({sum(w['tr']['trail'] > 0 for w in p)} up / {sum(w['tr']['trail'] <= 0 for w in p)} down){'   (too few)' if len(p) < FEW else ''}")
    gave = [w for w in cr if w["pts"] <= 0]
    out.append(f"  reached VWAP and still ended at or under zero alone: {len(gave)} signals, alone {sum(w['pts'] for w in gave):+8.1f}, trail {sum(w['tr']['trail'] for w in gave):+8.1f}")
    big = sorted(cr, key=lambda w: -w["pts"])[:5]
    out.append("  the five biggest alone winners that reached VWAP, alone -> trail: " + " ; ".join(f"{w['day'][5:]} {w['close']} {w['pts']:+.0f} -> {w['tr']['trail']:+.0f}" for w in big))
    out.append("\nD   SELF-CHECK on 30 Nov (not counted)")
    self_check(out)
    if ex:
        out.append(f"\nEXPIRY days (apart, used for nothing): {len(ex)} signals, alone sum {sum(w['pts'] for w in ex):+.1f}")
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "wl_read_out.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n\nROWS\n" + "\n".join(L) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
