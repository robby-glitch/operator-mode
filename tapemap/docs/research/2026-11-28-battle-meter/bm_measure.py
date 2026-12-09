# -*- coding: utf-8 -*-
"""Battle-meter look (research only, read-only on data/): every camera's three readings at each plan signal's trigger
close, nothing after it. Run from the tapemap folder:
    python -X utf8 docs/research/2026-11-28-battle-meter/bm_measure.py 2026-10-21 2026-10-28 2026-11-06
"All data up to the trigger close" = minutes strictly before `known` (the 3-min trigger bar's close = t + 3)."""
import gzip
import json
import os
import sys

TM = os.getcwd()
sys.path.insert(0, TM)
import execute as X  # noqa: E402
import ruler  # noqa: E402

NEAR = 400  # main's camera-1 width: strikes within 400 of spot


def M(hm):
    return int(hm[:2]) * 60 + int(hm[3:5])


def HM(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def share(bull, bear):
    """A balance: the bulls' part of everything both sides did. None when nobody did anything."""
    return None if bull + bear <= 0 else 100.0 * bull / (bull + bear)


# ---------- camera 1: OI Flow (rebuilt minute OI, 2 years) ----------
def load_oi(day):
    p = os.path.join(TM, "docs", "setup-review", "oi_rebuilt", f"oi_NIFTY_{day}.json.gz")
    if not os.path.exists(p):
        return None
    with gzip.open(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def oi_at(o, k, side, m):
    """Last OI at or before minute m (carry forward)."""
    s = o["oi"][k].get(side) or {}
    for mm in range(m, M("09:14"), -1):
        v = s.get(HM(mm))
        if v is not None:
            return v
    return None


def oi_flow(o, m0, m1):
    """Between minutes m0 and m1, strikes within NEAR of spot at m1: main's balance, and the gross bull share
    (put writing + call covering against call writing + put covering, strike by strike), and the two net amounts."""
    spot = None
    for mm in range(m1, M("09:14"), -1):
        spot = o["spot"].get(HM(mm))
        if spot:
            break
    if not spot:
        return None
    dce = dpe = bull = bear = 0.0
    for k in o["oi"]:
        if abs(float(k) - spot) > NEAR:
            continue
        c0, c1, p0, p1 = oi_at(o, k, "ce", m0), oi_at(o, k, "ce", m1), oi_at(o, k, "pe", m0), oi_at(o, k, "pe", m1)
        if None in (c0, c1, p0, p1):
            continue
        c, p = c1 - c0, p1 - p0
        dce += c
        dpe += p
        bull += max(p, 0) + max(-c, 0)
        bear += max(c, 0) + max(-p, 0)
    den = max(abs(dce), abs(dpe))
    return {"bal": None if not den else 100.0 * (dpe - dce) / den, "share": share(bull, bear), "dce": dce, "dpe": dpe,
            "net": dpe - dce}


# ---------- camera 2/3: order flow (Dext delta per minute, the fuel-regime flow cache) ----------
def load_flow(day):
    p = os.path.join(TM, "docs", "research", "2026-11-28-fuel-regime-test", "flow_cache.jsonl")
    for line in open(p, encoding="utf-8"):
        r = json.loads(line)
        if r["day"] == day:
            return r
    return None


def flow_win(fl, m0, m1):
    """Minutes m0..m1 inclusive: buyers' share of traded lots, the net delta, the lots."""
    d = v = 0.0
    n = 0
    for mm in range(m0, m1 + 1):
        k = HM(mm)
        if k in fl["delta"] and fl["delta"][k] is not None and (fl["vol"] or {}).get(k):
            d += fl["delta"][k]
            v += fl["vol"][k]
            n += 1
    return None if not v else {"share": 50.0 + 50.0 * d / v, "delta": d, "vol": v, "n": n}


def cvd_pos(fl, m1):
    """Where the running delta sits in its own range so far today (0 = day low, 100 = day high)."""
    run, lo, hi = 0.0, 0.0, 0.0
    for mm in range(M("09:15"), m1 + 1):
        d = fl["delta"].get(HM(mm))
        if d is not None:
            run += d
            lo, hi = min(lo, run), max(hi, run)
    return None if hi == lo else (100.0 * (run - lo) / (hi - lo), run)


# ---------- recorded frame cameras ----------
def load_frames(day):
    p = os.path.join(TM, "data", "frame", f"frame_{day}.jsonl")
    f = gzip.open(p + ".gz", "rt", encoding="utf-8") if os.path.exists(p + ".gz") else open(p, encoding="utf-8")
    out = {}
    for line in f:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("idx") == "NIFTY" and r.get("ts"):
            out[r["ts"][:5]] = r  # the last frame of each clock minute
    return out


def frame_at(frames, m):
    """The last recorded frame of a clock minute strictly before m (so nothing after the trigger close)."""
    for mm in range(m - 1, m - 6, -1):
        if HM(mm) in frames:
            return frames[HM(mm)]
    return None


def frame_cams(fr):
    if not fr:
        return None
    b, tr, wh, tp = fr.get("breadth") or {}, fr.get("trapped") or {}, fr.get("where") or {}, fr.get("tape") or {}
    g = lambda k: b.get(k)  # noqa: E731
    wb = None
    if None not in (g("written_pe"), g("unwound_ce"), g("written_ce"), g("unwound_pe")):
        wb = share(g("written_pe") + g("unwound_ce"), g("written_ce") + g("unwound_pe"))
    fronts = fr.get("fronts") or []
    fs = {}
    for f in fronts:
        fs.setdefault(f.get("side"), []).append(f"{int(f['k'])}{f.get('state', '?')[:3]}")
    slope_pe = sum((f.get("slope") or 0) for f in fronts if f.get("side") == "PE")
    slope_ce = sum((f.get("slope") or 0) for f in fronts if f.get("side") == "CE")
    w = tr.get("writers") or {}
    ag = tp.get("aggressor") or {}
    return {"ts": fr.get("ts"), "wr_share": wb, "w": (g("written_ce"), g("unwound_ce"), g("written_pe"), g("unwound_pe")),
            "adv": g("advancing"), "ret": g("retreating"), "pressed": g("pressed"), "bought": g("bought"),
            "top1": g("concentration_top1"), "top3": g("concentration_top3"),
            "fut_day": (g("fut_oi_day"), g("fut_px_day")), "fut_win": (g("fut_oi_window"), g("fut_px_window")),
            "regime": g("regime"), "aggr": (ag.get("side"), ag.get("rank")), "z": wh.get("z"),
            "trap": (w.get("side"), w.get("ce_chg"), w.get("pe_chg")), "pace": tr.get("pace"),
            "fronts": fs, "front_slope_share": share(max(slope_pe, 0) + max(-slope_ce, 0), max(slope_ce, 0) + max(-slope_pe, 0)),
            "events": [(e.get("t"), e.get("kind"), e.get("side")) for e in (tp.get("events") or [])[:3]]}


# ---------- VPIN (shadow log) ----------
def load_vpin(day):
    p = os.path.join(TM, "data", "vpin_log.jsonl")
    out = []
    for line in open(p, encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("day") == day and r.get("inst") == "NIFTY-FUT":
            out.append(r)
    return out


def vpin_at(vp, m):
    rows = [r for r in vp if M(r["at"][:5]) < m]
    if not rows:
        return None
    last3 = rows[-3:]
    return {"vpin": rows[-1].get("vpin"), "pct": rows[-1].get("pct"),
            "buy3": share(sum(r["buy"] for r in last3), sum(r["sell"] for r in last3)),
            "buy_day": share(sum(r["buy"] for r in rows), sum(r["sell"] for r in rows)), "n": len(rows)}


def f(x, n=0, plus=False):
    if x is None:
        return "  n/a"
    return f"{x:+.{n}f}" if plus else f"{x:.{n}f}"


def three(fn, m):
    """day (open -> m), last 15, and the day reading 5 / 10 / 15 minutes earlier (for the speed)."""
    return fn(M("09:15"), m), fn(m - 15, m), [fn(M("09:15"), m - 5 * i) for i in (1, 2, 3)]


def run(day):
    ones = ruler.ones_of(day)
    st = X.day_state(day, ones)
    res = {(r["t"], r["side"]): r for r in st["results"]}
    px = {o["t"]: o for o in ones}
    oi, fl, frames, vp = load_oi(day), load_flow(day), load_frames(day), load_vpin(day)
    if fl and not fl.get("delta"):
        fl = None
    ftimes = sorted(frames)
    print(f"\n{'=' * 110}\n{day}  expiry {oi['expiry'] if oi else 'n/a'}  open {ones[0]['o']}  close {ones[-1]['c']}  "
          f"frames {ftimes[0] if ftimes else 'none'}-{ftimes[-1] if ftimes else ''}  delta {'yes' if fl else 'no'}  vpin rows {len(vp)}")

    # the day in 5-minute steps (for the 'what happened after' description)
    print("\n time    fut    z   | OI day bal / share | OI 15m bal / share | OI 15m net (lakh) | buyers% day / 15m | CVD pos  | futOI chg(k)")
    for m in range(M("09:25"), M("15:26"), 5):
        o_ = px.get(HM(m - 1))
        if not o_:
            continue
        sd = ((o_["u1"] - o_["vwap"]) or None) if o_.get("u1") is not None and o_.get("vwap") is not None else None
        z = (o_["c"] - o_["vwap"]) / sd if sd else None
        d, w = (oi_flow(oi, M("09:15"), m - 1), oi_flow(oi, m - 16, m - 1)) if oi else (None, None)
        fd, fw = (flow_win(fl, M("09:15"), m - 1), flow_win(fl, m - 15, m - 1)) if fl else (None, None)
        cp = cvd_pos(fl, m - 1) if fl else None
        print(f" {HM(m)} {o_['c']:8.1f} {f(z, 2, True):>6} | {f(d and d['bal'], 0, True):>5} / {f(d and d['share']):>4}       | "
              f"{f(w and w['bal'], 0, True):>5} / {f(w and w['share']):>4}       | {f(w and w['net'] / 1e5, 1, True):>8}          | "
              f"{f(fd and fd['share'], 1):>5} / {f(fw and fw['share'], 1):>5}     | {f(cp and cp[0]):>4}     | "
              f"{f((o_['oi'] - ones[0]['oi']) / 1e3, 0, True)}")

    for s in st["signals"]:
        k = M(s["t"]) + 3  # known = the trigger bar's close
        r = res.get((s["t"], s["side"]), {})
        sign = 1 if s["side"] == "BUY" else -1
        print(f"\n--- {day} {s['side']} trigger {s['t']} (close {HM(k)})  px {s['px']}  extreme {s['ext']} ({s['extz']} sd)  "
              f"grade {s['grade']}  plan B: {s.get('b')}  -> alone {r.get('pts')} pts, best {r.get('best')}, stop {r.get('stop')}")
        print(f"    (the PUSHERS are the {'bears' if sign > 0 else 'bulls'}: a fade {s['side']} bets they are done)")
        last = k - 1
        if oi:
            d, w, prev = three(lambda a, b: oi_flow(oi, a, b), last)
            sp = [None if (d["bal"] is None or p is None or p["bal"] is None) else None for p in prev]
            bals = [d["bal"]] + [p and p["bal"] for p in prev]
            sp = [None if None in (bals[i], bals[i + 1]) else bals[i] - bals[i + 1] for i in range(3)]
            w_prev = [oi_flow(oi, last - 15 - 5 * i, last - 5 * i) for i in (1, 2, 3)]
            # the pushers' own rate now against their best 15-minute rate so far today
            rates = [oi_flow(oi, mm - 15, mm) for mm in range(M("09:30"), last + 1, 5)]
            push = [(-sign) * x["net"] for x in rates if x]
            peak = max(push) if push else None
            now_push = (-sign) * w["net"]
            print(f"  1 OI FLOW       day {f(d['bal'], 0, True)} (bull share {f(d['share'])}%) | last-15 {f(w['bal'], 0, True)} (share {f(w['share'])}%), "
                  f"15/10/5 min earlier {[f(x and x['bal'], 0, True) for x in reversed(w_prev)]} | speed per 5 min (oldest first) "
                  f"{[f(x, 0, True) for x in reversed(sp)]}")
            print(f"                  pushers' net writing last 15 = {f(now_push / 1e5, 1, True)} lakh; their best 15 min today = "
                  f"{f(peak and peak / 1e5, 1, True)} lakh -> now at {f(100 * now_push / peak if peak and peak > 0 else None)}% of peak")
        else:
            print("  1 OI FLOW       could not check: no rebuilt minute OI for this day")
        if fl:
            d, w, prev = three(lambda a, b: flow_win(fl, a, b), last)
            if d and w:
                sp = [None if not prev[i] else (d["share"] if i == 0 else prev[i - 1]["share"]) - prev[i]["share"] for i in range(3)]
                w_prev = [flow_win(fl, last - 15 - 5 * i, last - 5 * i) for i in (1, 2, 3)]
                cp = cvd_pos(fl, last)
                cps = [cvd_pos(fl, last - 5 * i) for i in (1, 2, 3)]
                print(f"  2 ORDER FLOW    buyers' share: day {f(d['share'], 1)}% (delta {f(d['delta'], 0, True)}) | last-15 {f(w['share'], 1)}% "
                      f"(delta {f(w['delta'], 0, True)}), 15/10/5 earlier {[f(x and x['share'], 1) for x in reversed(w_prev)]} | speed per 5 min "
                      f"{[f(x, 2, True) for x in reversed(sp)]}")
                last3 = [fl['delta'].get(HM(mm)) for mm in range(last - 8, last + 1)]
                print(f"  3 CVD           position in day range {f(cp and cp[0])} (0 = day low, 100 = high), 15/10/5 earlier "
                      f"{[f(x and x[0]) for x in reversed(cps)]} | last 9 one-minute deltas {last3}")
            else:
                print("  2-3 ORDER FLOW  could not check: no Dext delta on the record before this trigger")
        else:
            print("  2-3 ORDER FLOW  could not check: no Dext delta for this day")
        o_ = px.get(HM(last))
        oi15 = px.get(HM(last - 15))
        if o_ and oi15:
            print(f"  7 FUT OI/PRICE  day: OI {f((o_['oi'] - ones[0]['oi']) / 1e3, 0, True)}k with price {f(o_['c'] - ones[0]['o'], 0, True)} | "
                  f"last-15: OI {f((o_['oi'] - oi15['oi']) / 1e3, 0, True)}k with price {f(o_['c'] - oi15['c'], 0, True)}")
        cams = [frame_cams(frame_at(frames, k - d_)) for d_ in (0, 15, 30)]
        if cams[0]:
            for lab, c in zip(("now", "-15", "-30"), cams):
                if not c:
                    print(f"  frame {lab:>3}: could not check: no recorded frame (the server was started later)")
                    continue
                print(f"  frame {lab:>3} ({c['ts']}): 5 WRITE/UNWIND bull share {f(c['wr_share'])}% (wCE,uCE,wPE,uPE {c['w']}) | "
                      f"4 WALLS adv {c['adv']} ret {c['ret']}, front-slope bull share {f(c['front_slope_share'])}% | "
                      f"8 PREMIUM pressed {c['pressed']} bought {c['bought']} | 9 CONC top1 {c['top1']} top3 {c['top3']}")
                print(f"              6 AGGRESSOR {c['aggr']} | 10 STRETCH z {c['z']} | 11 TRAPPED writers {c['trap']} pace {c['pace']} | "
                      f"regime {c['regime']} | fut(day) {c['fut_day']} fut(win) {c['fut_win']}")
                if lab == "now":
                    print(f"              fronts {c['fronts']} | tape events {c['events']}")
        else:
            print("  4-6, 8-11 FRAME CAMERAS  could not check: no recorded frame at this trigger (the server was started later that day)")
        v = vpin_at(vp, k)
        print(f"  13 VPIN         {('vpin %s (pct %s), buy share last 3 buckets %s%%, day %s%% (%d buckets)' % (v['vpin'], v['pct'], f(v['buy3'], 1), f(v['buy_day'], 1), v['n'])) if v else 'could not check: no bucket before the trigger'}")


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
