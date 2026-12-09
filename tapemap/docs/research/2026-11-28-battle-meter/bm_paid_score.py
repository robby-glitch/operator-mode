# -*- coding: utf-8 -*-
"""The 'are the hitters getting paid' score (research only; definitions in AGREEMENT-2026-11-28.md, same folder).
At each plan signal's trigger close, minutes strictly before it only. Dext aggressive lots; futures prices (fut).
  FUEL  +1: the pushers' hitting in THIS PUSH (since price last closed on the fader's side of VWAP) is losing at the
            trigger close price P (their lots x points, summed, below zero) -> they are the target.
  OWNER +1: the pushers do NOT own the day: not (pushers' day hitting is paid AND the faders' day hitting is losing).
  LEVEL +1: between the extreme and the trigger close, price touched a level known before the open (PDH, PDL, PDC of the
            previous recorded session, bars up to 15:15, fut).
Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/bm_paid_score.py <day> [<day> ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_measure as B
X, ruler, M, HM = B.X, B.ruler, B.M, B.HM


def pnl(fl, px, side, m0, k, P):
    """Mark-to-market at P of one side's aggressive lots in minutes m0..k-1 (side +1 buyers, -1 sellers): lots x points."""
    t = 0.0
    for m in range(m0, k):
        d, v, o = fl["delta"].get(HM(m)), (fl["vol"] or {}).get(HM(m)), px.get(HM(m))
        if d is None or not v or not o:
            continue
        t += (v + side * d) / 2.0 * side * (P - (o["h"] + o["l"] + o["c"]) / 3.0)
    return t


def prev_levels(day, days):
    i = days.index(day)
    if i == 0:
        return None
    b = [o for o in ruler.ones_of(days[i - 1]) if o["t"] <= "15:15"]
    return {"PDH": max(o["h"] for o in b), "PDL": min(o["l"] for o in b), "PDC": b[-1]["c"]} if b else None


def score_day(day, days):
    ones = ruler.ones_of(day)
    st = X.day_state(day, ones)
    res = {(r["t"], r["side"]): r for r in st["results"]}
    px = {o["t"]: o for o in ones}
    fl = B.load_flow(day)
    lv = prev_levels(day, days)
    rows = []
    for s in st["signals"]:
        sg = 1 if s["side"] == "BUY" else -1          # the fader's sign; the pushers are -sg
        k = M(s["t"]) + 3
        r = res.get((s["t"], s["side"]), {})
        if HM(k - 1) not in px or not fl or not fl.get("delta"):
            continue
        P = px[HM(k - 1)]["c"]
        a = M("09:15")
        for m in range(k - 1, M("09:15"), -1):
            o = px.get(HM(m))
            if o and o.get("vwap") is not None and sg * (o["c"] - o["vwap"]) > 0:
                a = m + 1
                break
        push = pnl(fl, px, -sg, a, k, P)
        dpush, dfade = pnl(fl, px, -sg, M("09:15"), k, P), pnl(fl, px, sg, M("09:15"), k, P)
        fuel = push < 0
        owner = not (dpush > 0 and dfade < 0)
        cand = [(px[HM(m)]["l"] if sg > 0 else -px[HM(m)]["h"], m) for m in range(max(M("09:15"), k - 45), k) if HM(m) in px]
        ext_m = min(cand)[1]
        hi = max(px[HM(m)]["h"] for m in range(ext_m, k) if HM(m) in px)
        lo = min(px[HM(m)]["l"] for m in range(ext_m, k) if HM(m) in px)
        at = [n for n, v in (lv or {}).items() if lo <= v <= hi]
        rows.append({"day": day, "side": s["side"], "close": HM(k), "push": push, "dpush": dpush, "dfade": dfade, "fuel": fuel,
                     "owner": owner, "level": at if lv else None, "score": int(fuel) + int(owner) + int(bool(at)),
                     "pts": r.get("pts"), "best": r.get("best")})
    return rows


if __name__ == "__main__":
    days = sorted(l.split('"day": "')[1][:10] for l in open(os.path.join(
        B.TM, "docs", "research", "2026-11-28-fuel-regime-test", "flow_cache.jsonl"), encoding="utf-8") if '"day": "' in l)
    for d in sys.argv[1:]:
        for w in score_day(d, days):
            print(f"{w['day']} {w['side']:4} {w['close']} | push {w['push']/1e3:+7.1f}k {'FUEL' if w['fuel'] else 'paid'} | day: pushers "
                  f"{w['dpush']/1e3:+8.1f}k faders {w['dfade']/1e3:+8.1f}k {'open' if w['owner'] else 'OWNED'} | level "
                  f"{'n/a' if w['level'] is None else (','.join(w['level']) or '-'):8} | score {w['score']} -> alone {w['pts']}, best {w['best']}")
