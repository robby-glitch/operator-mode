# -*- coding: utf-8 -*-
"""One blind case for her VWAP read (research only; LIVE-DAY-2026-11-30.md H4 as she corrected it). A plan signal has just
made its first 3-min close beyond VWAP in its favour: the packet holds only what was known at that minute, with prices as
points from the day's open and strikes as steps from the money, so the day cannot be recognised. A reader says HOLD or
EXIT; what happened next goes to a SEPARATE file. Cases = the not-expiry signals in wl_read_out.txt that reached VWAP and
have the option writers on record; the order is a seeded shuffle, so no case is picked by its outcome.
Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/wl_vwap_case.py [n]   (default 1)
-> vwap_cases/case_NN.txt (brief + packet) and vwap_cases/case_NN_after.txt. Read-only on data/."""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wl_build as W        # noqa: E402
import wl_trade2 as T2      # noqa: E402
import wl_read as R         # noqa: E402

M, HM, B = W.M, W.HM, W.B
SEED = 20261130

BRIEF = """You are reading ONE moment inside an intraday trade on NIFTY futures. Use no tools and open no files: everything
you may know is below. You do not know the date and you know nothing after the last row.

The trader fades the VWAP band zones: she sells a rejection in the +2 to +3 sigma zone and buys one in the -2 to -3 sigma
zone, with a small stop just beyond the extreme. Most fades lose small; the money is in HOLDING the few that run from the
zone through VWAP to the other band and beyond.

This trade has just made its first 3-minute close beyond VWAP in its favour. Her read at this point, in her words:
- VWAP is the first target, but booking every trade at VWAP wipes out the edge. It is a place to LOOK, not a rule.
- "Once our signal is triggered, is our side getting aggressive, or flattening out? What is the other side doing?"
- "If the break is going to come, it might come from the VWAP. But if it didn't come, then we can exit. If it is going
  further, we will just hold, let it go on, till the data doesn't point out that."
- Her side showing no initiative (no fresh futures positions with the move, small delta) and the other side "holding
  their ground, still building" is her signal to book or trail tight.
- The other side, for a SELL trade, is the put writers: puts being written or held means they defend; puts being
  unwound means they are giving up; call writing overhead helps the sell. For a BUY trade it is the reverse.
- She also weighs: whether delta has been one-sided all day (weak hands get shaken out before any real turn), whether
  the first-15 range is being held, and whether all three indices are moving together.

Answer in under 200 words, in exactly this form:
STORY: 2-3 sentences on the day so far and this trade.
MY SIDE: aggressive or flattening, with the evidence.
OTHER SIDE: leaving, holding or building, with the evidence.
DECISION: HOLD or EXIT (one word).
CONVICTION: HIGH, MEDIUM, LOW or TORN.
WOULD CHANGE MY MIND: one line.
"""


def cases():
    out, day, exp = [], None, False
    for ln in open(os.path.join(HERE, "wl_read_out.txt"), encoding="utf-8"):
        m = re.match(r"^(\d{4}-\d\d-\d\d)( EXPIRY)?$", ln.strip())
        if m:
            day, exp = m.group(1), bool(m.group(2))
            continue
        m = re.match(r"^\s+(\d\d:\d\d) (BUY|SELL)\s.*cross (\d\d:\d\d) out .* other (True|False)$", ln.rstrip())
        if m and day and not exp:
            out.append((day, m.group(1), m.group(2)))
    return sorted(out)


def num(x, d=0):
    return "n/a" if x is None else f"{x:+,.{d}f}"


def build(day, close, side):
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    T2.clean15(day, rows)
    w = next(r for r in rows if r["close"] == close and r["side"] == side)
    S = 1 if side == "BUY" else -1
    ones, b3 = R.bars(day)
    px = {b["t"]: b for b in ones}
    tr = R.trail(ones, {b["t"]: b for b in b3}, close, w["px"], w["risk"], S)
    now, ent = M(tr["cross"]), M(close) - 1
    o0 = ones[0]["o"]
    rel = lambda p: f"{p - o0:+7.1f}"                                                     # noqa: E731
    fl = B.load_flow(day)
    dl = lambda a, b: (lambda v: sum(v) if v else None)([fl["delta"][HM(m)] for m in range(a, b + 1) if fl["delta"].get(HM(m)) is not None])   # noqa: E731
    vl = lambda a, b: sum((fl["vol"] or {}).get(HM(m)) or 0 for m in range(a, b + 1))      # noqa: E731  (Dext lots, as delta)
    oi_ = lambda m: (px.get(HM(m)) or {}).get("oi")                                        # noqa: E731
    doi = lambda a, b: None if None in (oi_(a), oi_(b)) else oi_(b) - oi_(a)               # noqa: E731
    known = [b for b in ones if M(b["t"]) <= now]
    P = [f"THE TRADE: {side} taken at {close} at {rel(w['px']).strip()} (points from the day's open), stop {w['risk']:.1f} points away "
         f"beyond the extreme. The extreme was {w['extz']:.2f} sigma from VWAP." if w["extz"] is not None else f"THE TRADE: {side} at {close}"]
    pnow = px[HM(now)]["c"]
    after_e = [b for b in known if M(b["t"]) > ent]
    best = max(S * ((b["h"] if S > 0 else b["l"]) - w["px"]) for b in after_e)
    P.append(f"NOW: {HM(now)}, {now - ent} minutes in. Price {rel(pnow).strip()}. The trade is {S * (pnow - w['px']):+.1f} points; best so far {best:+.1f}.")
    f15 = [b for b in ones if b["t"] < "09:30"]
    P.append(f"FIRST-15 RANGE: high {rel(max(b['h'] for b in f15)).strip()}, low {rel(min(b['l'] for b in f15)).strip()}. "
             f"Day so far: high {rel(max(b['h'] for b in known)).strip()}, low {rel(min(b['l'] for b in known)).strip()}.")
    pday, pv, pwhy = W.prev_session(day)
    if pv:
        p15 = [b for b in pv if b["t"] <= "15:15"]
        P.append(f"PREVIOUS DAY: high {rel(max(b['h'] for b in p15)).strip()}, low {rel(min(b['l'] for b in p15)).strip()}, close {rel(p15[-1]['c']).strip()}.")
    else:
        P.append(f"PREVIOUS DAY: could not check ({pwhy}).")
    cv = [dl(M("09:15"), m) for m in range(M("09:15"), now + 1)]
    cv = [c for c in cv if c is not None]
    P.append(f"DELTA (Dext, futures): day total now {num(dl(M('09:15'), now))}, at the entry {num(dl(M('09:15'), ent))}, since the entry {num(dl(ent + 1, now))}; "
             f"day's highest running total {num(max(cv) if cv else None)}, lowest {num(min(cv) if cv else None)}.")
    P.append(f"FUTURES OI: from the open to the entry {num(doi(M('09:15'), ent))}, from the entry to now {num(doi(ent, now))}.")
    P.append("\n15-MIN CANDLES SO FAR (points from the open; the last may be part-formed)\n time    open    high     low   close   volume    delta   fut OI chg")
    for a in range(M("09:15"), now + 1, 15):
        bs = [b for b in known if a <= M(b["t"]) < a + 15]
        if bs:
            P.append(f" {HM(a)} {rel(bs[0]['o'])} {rel(max(b['h'] for b in bs))} {rel(min(b['l'] for b in bs))} {rel(bs[-1]['c'])} "
                     f"{vl(a, min(a + 14, now)):8,.0f} {num(dl(a, min(a + 14, now))):>8} {num(doi(a, min(a + 14, now))):>10}")
    P.append("\n3-MIN BARS FROM 45 MIN BEFORE THE ENTRY (z = close in sigmas from VWAP; OI = futures OI since the entry)\n"
             "Volume and delta are both in lots. The bands are tiny before about 09:30: z values there mean nothing.\n"
             " time    open    high     low   close    vwap     z   volume    delta   OI since entry")
    for b in b3:
        a = M(b["t"])
        if a >= ent - 47 and a + 2 <= now:
            P.append(f" {b['t']} {rel(b['o'])} {rel(b['h'])} {rel(b['l'])} {rel(b['c'])} {rel(b['vwap'])} {(b['c'] - b['vwap']) / (b['u1'] - b['vwap']):+5.2f} "
                     f"{vl(a, a + 2):8,.0f} {num(dl(a, a + 2)):>8} {num(doi(ent, a + 2)) if a + 2 > ent else '':>10}"
                     + ("   <- entry bar" if a + 2 == ent else ""))
    oi = B.load_oi(day)
    P.append("\nOPTION WRITERS (strikes near the money; OI change, + = written, - = unwound)")
    for lab, a, b in (("open -> entry", M("09:15"), ent), ("entry -> now", ent, now), ("last 15 min", now - 15, now)):
        fo = B.oi_flow(oi, a, b)
        P.append(f" {lab:14} calls {num(fo and fo['dce']):>12}   puts {num(fo and fo['dpe']):>12}")
    spot = next((oi["spot"].get(HM(m)) for m in range(now, M("09:14"), -1) if oi["spot"].get(HM(m))), None)
    atm = round(spot / 50) * 50
    P.append(" by strike (steps of points from the money now):   calls since open / since entry      puts since open / since entry")
    for k in sorted(oi["oi"], key=float):
        if abs(float(k) - atm) <= 150:
            c = [B.oi_at(oi, k, "ce", m) for m in (M("09:15"), ent, now)]
            p = [B.oi_at(oi, k, "pe", m) for m in (M("09:15"), ent, now)]
            if None not in c + p:
                P.append(f"   money {float(k) - atm:+5.0f}:   {num(c[2] - c[0]):>12} / {num(c[2] - c[1]):>12}      {num(p[2] - p[0]):>12} / {num(p[2] - p[1]):>12}")
    P.append("\nTHE OTHER INDICES (their own 3-min VWAP bands, at the same minute)")
    for idx in ("SENSEX", "BANKNIFTY"):
        bi = [b for b in R.bars(day, idx)[1] if M(b["t"]) + 2 <= now]
        be = [b for b in bi if M(b["t"]) + 2 <= ent]
        if len(bi) < 3 or not be:
            P.append(f" {idx}: could not check")
            continue
        z = lambda b: (b["c"] - b["vwap"]) / (b["u1"] - b["vwap"])                         # noqa: E731
        since = [b for b in bi if M(b["t"]) + 2 > ent]
        hi_new = since and max(b["h"] for b in since) >= max(b["h"] for b in bi)
        lo_new = since and min(b["l"] for b in since) <= min(b["l"] for b in bi)
        P.append(f" {idx}: at the entry {z(be[-1]):+.2f} sigma, now {z(bi[-1]):+.2f} sigma; since the entry a new day high: {'yes' if hi_new else 'no'}, "
                 f"a new day low: {'yes' if lo_new else 'no'}")
    P.append("\nEARLIER SIGNALS TODAY")
    prior = [r for r in rows if r["close"] < close]
    for r in prior:
        st = f"stopped {r['stop']}" if r["stop"] and M(r["stop"]) <= now else f"still open {(1 if r['side'] == 'BUY' else -1) * (pnow - r['px']):+.1f}"
        P.append(f" {r['close']} {r['side']} at {rel(r['px']).strip()}: {st}")
    if not prior:
        P.append(" none: this is the first signal of the day")
    later = [b for b in ones if now < M(b["t"]) <= R.LAST]
    A = [f"{day} {side} {close} | VWAP close {HM(now)} | alone {w['pts']} | best {w['best']} | stopped {w['stop'] or 'no'} | mechanical trail {tr['trail']} out {tr['exit']}",
         f"at the VWAP close the trade was {S * (pnow - w['px']):+.1f}; exit there = that number",
         "after that minute: best for the trade %+.1f, worst %+.1f (points from the entry)" % (
             max(S * ((b["h"] if S > 0 else b["l"]) - w["px"]) for b in later), min(S * ((b["l"] if S > 0 else b["h"]) - w["px"]) for b in later)) if later else "no later bars"]
    return "\n".join(P), "\n".join(A)


def update(day, close, side, prev, now):
    """The walk forward: only what is NEW between two checkpoints (minutes prev < m <= now), for the same reader.
    Strikes keep the first packet's money line. Returns None once the stop has been hit."""
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    w = next(r for r in rows if r["close"] == close and r["side"] == side)
    S = 1 if side == "BUY" else -1
    ones, b3 = R.bars(day)
    px = {b["t"]: b for b in ones}
    tr = R.trail(ones, {b["t"]: b for b in b3}, close, w["px"], w["risk"], S)
    first, ent, ext = M(tr["cross"]), M(close) - 1, w["px"] - S * w["risk"]
    o0 = ones[0]["o"]
    rel = lambda p: f"{p - o0:+7.1f}"                                                     # noqa: E731
    fl = B.load_flow(day)
    dl = lambda a, b: (lambda v: sum(v) if v else None)([fl["delta"][HM(m)] for m in range(a, b + 1) if fl["delta"].get(HM(m)) is not None])   # noqa: E731
    vl = lambda a, b: sum((fl["vol"] or {}).get(HM(m)) or 0 for m in range(a, b + 1))      # noqa: E731
    oi_ = lambda m: (px.get(HM(m)) or {}).get("oi")                                        # noqa: E731
    doi = lambda a, b: None if None in (oi_(a), oi_(b)) else oi_(b) - oi_(a)               # noqa: E731
    held = [b for b in ones if ent < M(b["t"]) <= now]
    if any((b["h"] > ext) if S < 0 else (b["l"] < ext) for b in held):
        return None
    pnow = px[HM(now)]["c"]
    known = [b for b in ones if M(b["t"]) <= now]
    best = max(S * ((b["h"] if S > 0 else b["l"]) - w["px"]) for b in held)
    bn = [b for b in b3 if M(b["t"]) + 2 <= now][-1]
    P = [f"CHECKPOINT {HM(now)}, {now - ent} minutes in. Price {rel(pnow).strip()}. The trade is {S * (pnow - w['px']):+.1f} points; best so far {best:+.1f}. "
         f"The stop is {abs(ext - pnow):.1f} points away.",
         f"VWAP {rel(bn['vwap']).strip()}; price is {(bn['c'] - bn['vwap']) / (bn['u1'] - bn['vwap']):+.2f} sigma from it. "
         f"Day so far: high {rel(max(b['h'] for b in known)).strip()}, low {rel(min(b['l'] for b in known)).strip()}.",
         f"DELTA: since the entry {num(dl(ent + 1, now))}, since the last checkpoint {num(dl(prev + 1, now))}, day total {num(dl(M('09:15'), now))}.",
         f"FUTURES OI: since the entry {num(doi(ent, now))}, since the last checkpoint {num(doi(prev, now))}.",
         "\n15-MIN CANDLES COMPLETED SINCE THE LAST CHECKPOINT\n time    open    high     low   close   volume    delta   fut OI chg"]
    for a in range(M("09:15"), now + 1, 15):
        bs = [b for b in known if a <= M(b["t"]) < a + 15]
        if bs and prev < a + 14 <= now:
            P.append(f" {HM(a)} {rel(bs[0]['o'])} {rel(max(b['h'] for b in bs))} {rel(min(b['l'] for b in bs))} {rel(bs[-1]['c'])} "
                     f"{vl(a, a + 14):8,.0f} {num(dl(a, a + 14)):>8} {num(doi(a, a + 14)):>10}")
    P.append("\n3-MIN BARS SINCE THE LAST CHECKPOINT (volume and delta in lots)\n time    open    high     low   close    vwap     z   volume    delta   OI since entry")
    for b in b3:
        a = M(b["t"])
        if prev < a + 2 <= now:
            P.append(f" {b['t']} {rel(b['o'])} {rel(b['h'])} {rel(b['l'])} {rel(b['c'])} {rel(b['vwap'])} {(b['c'] - b['vwap']) / (b['u1'] - b['vwap']):+5.2f} "
                     f"{vl(a, a + 2):8,.0f} {num(dl(a, a + 2)):>8} {num(doi(ent, a + 2)):>10}")
    oi = B.load_oi(day)
    P.append("\nOPTION WRITERS (+ = written, - = unwound)")
    for lab, a in (("entry -> now", ent), ("since the last checkpoint", prev)):
        fo = B.oi_flow(oi, a, now)
        P.append(f" {lab:26} calls {num(fo and fo['dce']):>12}   puts {num(fo and fo['dpe']):>12}")
    spot = next((oi["spot"].get(HM(m)) for m in range(first, M("09:14"), -1) if oi["spot"].get(HM(m))), None)
    atm = round(spot / 50) * 50
    P.append(" by strike (the same strikes as the first packet):   calls since entry / since last checkpoint      puts since entry / since last checkpoint")
    for k in sorted(oi["oi"], key=float):
        if abs(float(k) - atm) <= 150:
            c = [B.oi_at(oi, k, "ce", m) for m in (ent, prev, now)]
            p = [B.oi_at(oi, k, "pe", m) for m in (ent, prev, now)]
            if None not in c + p:
                P.append(f"   money {float(k) - atm:+5.0f}:   {num(c[2] - c[0]):>12} / {num(c[2] - c[1]):>12}      {num(p[2] - p[0]):>12} / {num(p[2] - p[1]):>12}")
    P.append("\nTHE OTHER INDICES")
    for idx in ("SENSEX", "BANKNIFTY"):
        bi = [b for b in R.bars(day, idx)[1] if M(b["t"]) + 2 <= now]
        since = [b for b in bi if M(b["t"]) + 2 > prev]
        if len(bi) < 3 or not since:
            P.append(f" {idx}: could not check")
            continue
        z = (bi[-1]["c"] - bi[-1]["vwap"]) / (bi[-1]["u1"] - bi[-1]["vwap"])
        P.append(f" {idx}: now {z:+.2f} sigma from its VWAP; since the last checkpoint a new day high: "
                 f"{'yes' if max(b['h'] for b in since) >= max(b['h'] for b in bi) else 'no'}, a new day low: "
                 f"{'yes' if min(b['l'] for b in since) <= min(b['l'] for b in bi) else 'no'}")
    new = [r for r in rows if prev < M(r["close"]) <= now and r is not w]
    P.append("\nNEW PLAN SIGNALS SINCE THE LAST CHECKPOINT: " + ("; ".join(f"{r['close']} {r['side']} at {rel(r['px']).strip()}" for r in new) or "none"))
    return "\n".join(P)


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    cs = cases()
    random.Random(SEED).shuffle(cs)
    day, close, side = cs[n - 1]
    if len(sys.argv) > 3:                                   # the walk forward:  <n> <prev HH:MM> <now HH:MM>
        txt = update(day, close, side, M(sys.argv[2]), M(sys.argv[3]))
        txt = txt or f"STOPPED: the stop was hit at or before {sys.argv[3]}."
        with open(os.path.join(HERE, "vwap_cases", f"case_{n:02d}_{sys.argv[3].replace(':', '')}.txt"), "w", encoding="utf-8") as f:
            f.write(txt + "\n")
        print(txt)
        return
    packet, after = build(day, close, side)
    out = os.path.join(HERE, "vwap_cases")
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, f"case_{n:02d}.txt"), "w", encoding="utf-8") as f:
        f.write(BRIEF + "\n" + "=" * 100 + "\n" + packet + "\n")
    with open(os.path.join(out, f"case_{n:02d}_after.txt"), "w", encoding="utf-8") as f:
        f.write(after + "\n")
    print(f"{len(cs)} cases with writers on record; wrote case {n:02d} ({len(packet.splitlines())} packet lines)")


if __name__ == "__main__":
    main()
