# -*- coding: utf-8 -*-
"""The coordinator's three debate points, on the same plan signals (research only, descriptive):
 (1) AT the trigger close, what differs among fades that all fire into a push: the day lead's history, the order-flow
     divergence, the push's size.
 (2) AFTER the trigger close (this part is deliberately after entry: it is a hold read, not an entry read): what the
     fader's side did in the first 5/10/15/20 minutes, in amounts, against the push that came before.
 (3) The ORDER the cameras turned in, counted in minutes from the price extreme.
Everything in the FADER's terms: + = going the fade's way. Run from the tapemap folder with days as arguments."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bm_measure as B
X, ruler, M, HM = B.X, B.ruler, B.M, B.HM


def run(day):
    ones = ruler.ones_of(day)
    st = X.day_state(day, ones)
    res = {(r["t"], r["side"]): r for r in st["results"]}
    px = {o["t"]: o for o in ones}
    oi, fl, frames = B.load_oi(day), B.load_flow(day), B.load_frames(day)
    seen = {"BUY": 0, "SELL": 0}
    for s in st["signals"]:
        sg = 1 if s["side"] == "BUY" else -1      # fader's sign; pushers are -sg
        k = M(s["t"]) + 3
        last = k - 1
        r = res.get((s["t"], s["side"]), {})
        seen[s["side"]] += 1
        # the extreme's minute (the last 45 minutes before the trigger close)
        cand = [(px[HM(m)]["l"] if sg > 0 else -px[HM(m)]["h"], m) for m in range(max(M("09:15"), k - 45), k) if HM(m) in px]
        ext_m = min(cand)[1]
        print(f"\n--- {day} {s['side']} {s['t']} (close {HM(k)}; extreme at {HM(ext_m)}) -> alone {r.get('pts')}, best {r.get('best')}, stop {r.get('stop')}")
        # (1a,d) the day lead's history, in the pushers' terms
        hist = [(m, B.oi_flow(oi, M("09:15"), m)) for m in range(M("09:25"), last + 1, 5)] + [(last, B.oi_flow(oi, M("09:15"), last))]
        pb = [(-sg) * h["bal"] for _, h in hist if h and h["bal"] is not None]
        led = 0
        for v in reversed(pb):
            if v <= 0:
                break
            led += 1
        other = sum(1 for v in pb if v < -20)
        print(f"  AT TRIGGER  day lead of the pushers {pb[-1]:+.0f} (its high so far today {max(pb):+.0f}; they have led for the last ~{5 * led} min; "
              f"5-min marks today with the OTHER side leading by 20+: {other} of {len(pb)}) | this is fade no. {seen[s['side']]} from this side today")
        # (1b) order-flow divergence at the trigger
        d5 = B.flow_win(fl, last - 4, last) if fl else None
        d15 = B.flow_win(fl, last - 14, last) if fl else None
        mins = [fl["delta"].get(HM(m)) for m in range(last - 7, last + 1)] if fl else []
        ag = sum(1 for x in mins if x is not None and x * sg > 0)
        cp = [B.cvd_pos(fl, last - i) for i in range(0, 16)] if fl else []
        cpv = [c[1] for c in cp if c]
        rng = None
        if fl and cpv:
            run_, lo, hi = 0.0, 0.0, 0.0
            for m in range(M("09:15"), last + 1):
                dd = fl["delta"].get(HM(m))
                if dd is not None:
                    run_ += dd; lo, hi = min(lo, run_), max(hi, run_)
            rng = hi - lo
        giveback = None if not rng else 100 * sg * (cpv[0] - (min(cpv) if sg > 0 else max(cpv))) / rng
        # (1c) the push's size
        w = B.oi_flow(oi, last - 15, last)
        push_oi = (-sg) * w["net"] / 1e5 if w else None
        o15 = px.get(HM(last - 15)); o0 = px.get(HM(last))
        print(f"              order flow going the FADER's way: last-5 delta {B.f(d5 and sg * d5['delta'], 0, True)} lots, last-15 {B.f(d15 and sg * d15['delta'], 0, True)} lots; "
              f"{ag} of the last 8 minutes; CVD already given back {B.f(giveback)}% of the day's CVD range from its 15-min extreme")
        print(f"              the push: OI Flow net last-15 {B.f(push_oi, 1, True)} lakh for the pushers; price moved {B.f((-sg) * (o0['c'] - o15['c']) if o0 and o15 else None, 0, True)} pts their way in 15 min; "
              f"futures OI {B.f((o0['oi'] - o15['oi']) / 1e3 if o0 and o15 else None, 0, True)}k")
        # (2) after the trigger close, anchored at the trigger close
        print("  AFTER (hold read; + = the fade's way)   min | price vs entry | OI Flow net since trigger (lakh) / as % of the push | delta since trigger (lots) | write-unwind share (fader %)")
        for n in (5, 10, 15, 20, 30):
            m = last + n
            o_ = px.get(HM(m))
            if not o_:
                continue
            a = B.oi_flow(oi, last, m)
            fd = B.flow_win(fl, last + 1, m) if fl else None
            fc = B.frame_cams(B.frame_at(frames, m + 1))
            ws = None if not fc or fc["wr_share"] is None else (fc["wr_share"] if sg > 0 else 100 - fc["wr_share"])
            oin = sg * a["net"] / 1e5 if a else None
            stopped = r.get("stop") and M(r["stop"]) <= m
            print(f"                                          +{n:<3}| {sg * (o_['c'] - s['px']):+7.1f}{' (stopped)' if stopped else '':10} | {B.f(oin, 1, True):>7} / "
                  f"{B.f(100 * oin / push_oi if oin is not None and push_oi and push_oi > 0 else None):>4}%                         | {B.f(fd and sg * fd['delta'], 0, True):>7}                    | {B.f(ws)}")
        # (3) the order the cameras turned in, from the extreme
        thr_oi = abs(push_oi or 0) * 1e5 / 3 * 0.2
        def first(fn):
            for m in range(ext_m - 10, min(ext_m + 61, M("15:29"))):
                v = fn(m)
                if v is not None and v > 0:
                    return m - ext_m
            return None
        def oi5(m):
            a = B.oi_flow(oi, m - 5, m)
            return None if not a else (sg * a["net"] if abs(a["net"]) >= thr_oi else -1)
        def oi15(m):
            a = B.oi_flow(oi, m - 15, m)
            return None if not a else sg * a["net"]
        def fl5(m):
            a = B.flow_win(fl, m - 4, m) if fl else None
            return None if not a else sg * a["delta"]
        def fl15(m):
            a = B.flow_win(fl, m - 14, m) if fl else None
            return None if not a else sg * a["delta"]
        def wr(m):
            fc = B.frame_cams(frames.get(HM(m)))
            return None if not fc or fc["wr_share"] is None else sg * (fc["wr_share"] - 50)
        print(f"  ORDER OF THE TURN (minutes from the extreme; the trigger closed at +{k - ext_m}; 'none' = not within 60 min): "
              f"order flow 5-min {first(fl5)} | order flow 15-min {first(fl15)} | OI Flow 5-min {first(oi5)} | OI Flow 15-min {first(oi15)} | write-unwind 15-min {first(wr)}")


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
