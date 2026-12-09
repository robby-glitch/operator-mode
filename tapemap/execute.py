# -*- coding: utf-8 -*-
"""EXECUTE THE EDGE — her zone, executed (spec docs/superpowers/specs/2026-11-13-execute-edge-design.md, approved 14 Nov 2026).
From 16 Nov: Monday's plan (docs/setup-review/fable/FABLE-FINAL-CHECK-2026-11-15.md) and the Jarvis review's items 1-7
(docs/jarvis-panel/fable-2026-11-15/FABLE-JARVIS-REVIEW-2026-11-15.md §5), built on her 15 Nov word (NOTEPAD A381).

day_state() is pure: the day's exchange 1-min futures candles (+ Dext delta, yesterday's candles, the ADR) -> the six-state
line, the trigger ticket, the in-trade block and two plan lines over the same zone triggers:
  PLAN B  HER PLAN. DEEP signals only (the extreme reached 2.33σ of her 3-min bands; a shallow one is PAPER), stop at the
          extreme. TREND and LEG PAID skip. A weak opposite signal (shallow, TREND, LEG, or her trade 2R up) is held through;
          a valid opposite DEEP signal ends the trade and is taken. The trail arms at a best of 150 with the day's range at its
          ADR, then any opposite zone signal or a 3-min close back through VWAP ends it. Flat at 15:00. Stand down after 3
          stops. Two years without the stand-down: 937 trades, +6,530 (docs/setup-review/check_deep_parity.py ties it to
          fable/lab.walk).
  PLAN A  ALL SIGNALS: the same rules without DEEP and without the stand-down (lab.walk BASE, 1,499 trades, +2,829): the DEEP
          kill condition's comparator, logged only. Until 15 Nov PLAN A flipped on any trigger and PLAN C was the careful flip;
          both retired (CAREFUL FLIP is dead, FINAL-CHECK §2).
GAP and FLOW are shown on the ticket, never a skip (her 14 Nov word, A349; FLOW is a 28-day forward read). GRADE A (DEEP + a
tail on the 3-min extreme candle, or futures covering outside the roll week) = 5 lots, GRADE B = 3 (Fable's numbers; the
size is her call). for_frame() and append_log() are the I/O adapters at the bottom. Display only; never an order (rule 10).
"""
import datetime as dt
import functools
import json
import os

import band_rotation as br
import ruler
import valuearea

OPEN, LAST = 9 * 60 + 15, 15 * 60   # flat by 15:00 (her practice)
LOCK_R = 2.0                         # LEG PAID: a close at 2x its own stop (hold2.LOCK_R, §1m); also the 2R hold (A345)
TREND_MIN = 120                      # TREND: VWAP untouched this many minutes (A313 / A320; dropping it deepens the drawdown, A371)
LIVE_LAG = 5                         # a log row first written within 5 min of its own minute is "live", later "backfill" (one pass a minute)
NEAR = 2                             # OI: the other side's writers at ATM +- 2 strikes (A332)
DEEP = 2 + 1 / 3                     # DEEP: the extreme reached 2.33σ (A365 / A371, fable/grade_defs.TH); under it = PAPER
TRAIL_PTS = 150                      # the trail arms at a best of 150 pts AND the day's range >= ADR (her words, A346)
ADR_DAYS = 14                        # ADR = the mean range of the 14 prior sessions (her "average daily move", A346)
DAY_STOPS = 3                        # stand down after 3 stops in the day (Monday's plan 5; 0 of 29 later trades became big, A367)
SIZE = {"A": 5, "B": 3, "S": 3}      # lots by GRADE (Monday's plan 2; Fable's numbers, the size is her call). S = shallow
TAKE_SHALLOW = True                  # HER RULE 18 Nov (A404): "it can be a reason to go 3 if not 5 but to skip plz dont use
                                     # that". A shallow signal is TAKEN at SIZE["S"] when no trade is open; against an open
                                     # trade it is still held through. [M] two years, lot-points: skipped +29,493 (dd 3,164) ·
                                     # this +26,075 (dd 3,865; last 3 months +6,882 against +4,776) · as a full signal that
                                     # also flips an open trade +18,160 (dd 4,399). False = the 15 Nov plan (shallow = PAPER).
F15_SKIP = True                      # A547 (her 1 Dec "Approve, build it"): PLAN B skips a signal whose push holds beyond the
                                     # first 15 (F15 ✗), and takes the day's first signal through TREND and F15. False = before
ROLL = 5                             # the roll week: 5 sessions or fewer to the monthly expiry, only the tail makes an A
STATE_REC = {"BUILDING": "245 trades · rest +706 / +417 / +162",          # [M] FINAL-CHECK §2: the rest of the trade from
             "HOLDING": "112 trades · rest +1,321 / +983 / +261",         # +30, P1 / P2 / P3, DEEP line. A description with its
             "FADING": "119 trades · rest −42 / −37 / +442 · 69 stopped"}  # record, never a cut (every cut tested lost, §6)


def M(t):
    return int(t[:2]) * 60 + int(t[3:5])


def HM(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def prev_weekday(day):
    d = dt.date.fromisoformat(day) - dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d.isoformat()


def last_tuesday(y, m):
    d = (dt.date(y, m, 28) + dt.timedelta(days=4)).replace(day=1) - dt.timedelta(days=1)
    while d.weekday() != 1:
        d -= dt.timedelta(days=1)
    return d


def contract_changed(day, prev_day):
    """True when a monthly NIFTY futures expiry (the month's last Tuesday: 25 Aug, 29 Sep, 27 Oct 2026, A318) fell on prev_day
    or after it and before day: yesterday's candles are another contract."""
    p, d = dt.date.fromisoformat(prev_day), dt.date.fromisoformat(day)
    return p <= last_tuesday(p.year, p.month) < d


def sessions_left(day):
    """Weekdays from day to the monthly expiry (the month's last Tuesday on or after day), both counted [I: no holiday list]."""
    d = dt.date.fromisoformat(day)
    x = last_tuesday(d.year, d.month)
    if x < d:
        n = d.replace(day=28) + dt.timedelta(days=4)
        x = last_tuesday(n.year, n.month)
    return sum(1 for k in range((x - d).days + 1) if (d + dt.timedelta(days=k)).weekday() < 5)


def gap(ones, prev_ones, changed):
    """GAP (A331), information only since 14 Nov (A349): ok True = opened inside yesterday's futures high-low, False = outside,
    None = could not check."""
    if not prev_ones:
        return {"ok": None, "text": "could not check: no candles for the previous weekday"}
    if changed:
        return {"ok": None, "text": "could not check: a new futures contract since yesterday"}
    o = next((b["o"] for b in ones if b["t"] == "09:15"), None)
    if o is None:
        return {"ok": None, "text": "could not check: no 09:15 bar"}
    pv = [b for b in prev_ones if b["t"] <= "15:29"]
    hi, lo = max(b["h"] for b in pv), min(b["l"] for b in pv)
    base = {"open": o, "hi": hi, "lo": lo}
    if o > hi:
        return dict(base, ok=False, text=f"opened above yesterday's high {hi:,.0f}f")
    if o < lo:
        return dict(base, ok=False, text=f"opened below yesterday's low {lo:,.0f}f")
    return dict(base, ok=True, text="opened inside yesterday's range")


def triggers(blist):
    """Her zone on her 3-min bands by the machine's own loop (look_cause_effect.replay, lifted): (signals, armed).
    armed = {side: {first, ext, xt, band}} for an arm still open at the last bar (xt = the bar of its newest extreme)."""
    out, armed = [], {}
    for side, band in (("BUY", "d2"), ("SELL", "u2")):
        cur, rows = [], br.run_states(blist, stop_pts=br.OPERATOR_STOP_PTS, side=side, band=band, span=3)
        for s in rows:
            a = s.get("arm")
            if a:
                if not a["rearm"]:
                    cur = []
                cur.append((s["t"], a["extreme"], s["level"]))
            if s.get("entry") and cur:
                ref = cur[-1]                                   # the reference bar: the setup's last new extreme
                out.append({"t": s["t"], "side": side, "px": blist[s["i"]]["c"], "level": ref[2], "ext": ref[1],
                            "xb": M(ref[0]), "first": cur[0][0], "narm": len(cur)})
                cur = []
        if cur and rows and rows[-1].get("state") == "ARMED":
            armed[side] = {"first": cur[0][0], "ext": cur[-1][1], "xt": cur[-1][0], "band": band}
    return sorted(out, key=lambda r: r["t"]), armed


def vwap_untouched(blist, t0):
    """TREND: minutes since a 3-min bar from 09:30 on last held VWAP, up to the trigger bar (look_cause_effect.so_far 'vw')."""
    first = [b for b in blist if b["t"] < "09:30"]
    upto = [b for b in blist if "09:30" <= b["t"] <= t0]
    if len(first) < 5 or not upto:
        return None
    return next((3 * k for k, b in enumerate(reversed(upto)) if b.get("vwap") is not None and b["l"] <= b["vwap"] <= b["h"]),
                3 * len(upto))


def flow_sum(delta, e):
    """FLOW: Dext delta summed from the bar after the extreme to the trigger close; None = no minute readable."""
    mins = [HM(m) for m in range(e["xb"] + 3, M(e["t"]) + 3) if delta.get(HM(m)) is not None]
    return sum(delta[t] for t in mins) if mins else None


XBAR_CUT = 0.5   # A422 (her "Yes, add it", 18 Nov): her side over half of the extreme bar's volume = absorbed. SIZE, never a skip


def xbar_share(delta, vol, e):
    """XBAR (A422): her side's share of Dext's traded volume on the 3-min bar that made the extreme (a SELL: the sellers').
    None = Dext has no volume on that bar."""
    ms = [HM(m) for m in range(e["xb"], e["xb"] + 3)]
    ms = [t for t in ms if delta.get(t) is not None and vol.get(t)]
    V = sum(vol[t] for t in ms)
    # ponytail: buy = (volume + delta) / 2 assumes no neutral volume (Dext's NIFTY futures rows carry 0); read
    # buy_volume / sell_volume into the frame if that ever stops holding.
    return (V + (-1 if e["side"] == "SELL" else 1) * sum(delta[t] for t in ms)) / (2 * V) if V else None


def depth(bar, ext, S):
    """How far the extreme went past VWAP, in that 3-min bar's sigma (fable/lab.py extz); None = no bands on the bar."""
    xs = (bar["u1"] - bar["vwap"]) if bar and bar.get("u1") else None
    return (-S * (ext - bar["vwap"]) / xs) if xs else None


def _first15(ones):
    """The first-15 candle's (low, high): the 1-min bars 09:15-09:29; None unless all 15 are there."""
    f = [b for b in ones or () if "09:15" <= b["t"] <= "09:29"]
    return (min(b["l"] for b in f), max(b["h"] for b in f)) if len(f) == 15 else None


def f15(ones, e):
    """F15, her first-15 skip (A547; counted in docs/research/2026-11-28-battle-meter/wl_trade2.clean15): True = a 15-min
    candle after the first, complete at the trigger's close, lies wholly beyond the first-15 range on the push side (a SELL
    fades an up push: its low above the first-15 high; a BUY: its high below the first-15 low). None = no first 15."""
    r = _first15(ones)
    if r is None:
        return None
    k, c15 = M(e["t"]) + 3, {}                      # known at the trigger close = minutes < k (clean15's `close`)
    for b in ones:
        s = OPEN + (M(b["t"]) - OPEN) // 15 * 15
        if OPEN < s and s + 15 <= k:
            lo, hi = c15.get(s, (b["l"], b["h"]))
            c15[s] = (min(lo, b["l"]), max(hi, b["h"]))
    return any((lo > r[1]) if e["side"] == "SELL" else (hi < r[0]) for lo, hi in c15.values())


def sync_at(peers, e):
    """SYNC at the trigger (A547; wl_read.sync): BANKNIFTY and SENSEX futures on their own 3-min bars up to the trigger bar;
    pushing = one of its last 5 bars reaches its own day extreme so far on the push side. -> (word, None) or (None, why)."""
    if not peers:
        return None, "no peer candles"
    up_push, last, n = e["side"] == "SELL", HM(M(e["t"]) + 2), 0
    for name in ("BANKNIFTY", "SENSEX"):
        up = [b for b in ruler.bands([x for x in peers.get(name) or () if x.get("c") is not None and x["t"] <= last], 3)
              if b.get("vwap") is not None]
        if len(up) < 6:
            return None, f"under 6 {name} 3-min bars" if up else f"no {name} candles"
        ext = max(b["h"] for b in up) if up_push else min(b["l"] for b in up)
        n += any((b["h"] >= ext) if up_push else (b["l"] <= ext) for b in up[-5:])
    return {2: "ALL 3 pushing", 1: "1 of 2 pushing"}.get(n, "NIFTY alone"), None


def writers_at(ladder, spot, e, step=50):
    """WRITERS at the trigger (A547): OI change from the setup's first arm to the trigger close at ATM +- NEAR strikes (as
    _other_side). one-sided = the push side's writers added (a SELL fades an up push: the put writers) and the fade side's
    cut; else two-sided. -> (word, None) or (None, why)."""
    t0, t1 = e["first"], HM(M(e["t"]) + 2)
    if not ladder:
        return None, "no OI ladder"
    sp = (spot or {}).get(t1)
    if sp is None:
        return None, f"no spot at {t1}"
    A, B = ladder.get(t0), ladder.get(t1)
    if not A or not B:
        return None, f"no OI ladder at {t1 if A else t0}"
    atm = round(sp / step) * step
    ks = {atm + k * step for k in range(-NEAR, NEAR + 1)}

    def chg(side):
        a_, b_ = A.get(side) or {}, B.get(side) or {}
        ch = [b_[k] - a for k, a in a_.items() if a is not None and b_.get(k) is not None and int(float(k)) in ks]
        return sum(ch) if ch else None
    push, fade = (chg("pe"), chg("ce")) if e["side"] == "SELL" else (chg("ce"), chg("pe"))
    if push is None or fade is None:
        return None, "no strikes near ATM on the ladder"
    return ("one-sided" if push > 0 and fade < 0 else "two-sided"), None


def prior_stop(trades, bars3, e):
    """PRIOR (A547; wl_read.stamp_day): the plan's latest same-side trade stopped by this trigger's close. SLOW = a 3-min bar
    from the one after its trigger bar to the one holding its stop closed on the trade's side of VWAP; else FAST."""
    st = [x for x in trades if x["why"] == "STOP" and x["side"] == e["side"] and M(x["x"]) <= M(e["t"]) + 2]
    if not st:
        return "none"
    x, S = max(st, key=lambda x: M(x["x"])), (-1 if e["side"] == "SELL" else 1)
    return "SLOW" if any(S * (b["c"] - b["vwap"]) > 0 for t, b in bars3.items() if M(x["t"]) + 5 <= M(t) <= M(x["x"]) + 2) else "FAST"


def _signals(blist, T, delta, gp, vol=None, ones=None, peers=None, ladder=None, spot=None, step=50):
    """Each trigger with what was known at its close: try number, risk, room (σ), the extreme's depth (σ, DEEP), FLOW, TREND,
    GAP. Only TREND marks it bad; GAP and FLOW are shown, never a skip (A349, review item 3). Depth unknown = DEEP (as lab).
    A547: the read (is_first, f15, sync, writers); chk F15 = her first-15 skip met (the walk skips on it only with f15=True)."""
    bars, n, out = {b["t"]: b for b in blist}, {"BUY": 0, "SELL": 0}, []
    f15r = _first15(ones)
    for e in T:
        S = -1 if e["side"] == "SELL" else 1
        n[e["side"]] += 1
        tb = bars.get(e["t"]) or {}
        sg = (tb["u1"] - tb["vwap"]) if tb.get("u1") and tb.get("vwap") is not None else None
        fs = flow_sum(delta, e) if delta else None
        vw = vwap_untouched(blist, e["t"])
        xs = xbar_share(delta, vol, e) if delta and vol else None
        chk = {"GAP": gp["ok"] is False, "TREND": vw is not None and vw >= TREND_MIN, "FLOW": fs is not None and S * fs <= 0,
               "XBAR": xs is not None and xs > XBAR_CUT}
        extz = depth(bars.get(HM(e["xb"])) or tb, e["ext"], S)
        (sy, sy_why), (wr, wr_why) = sync_at(peers, e), writers_at(ladder, spot, e, step)
        e = dict(e, is_first=not out, f15=f15(ones, e), f15r=f15r, sync=sy, sync_why=sy_why, writers=wr, writers_why=wr_why)
        chk["F15"] = e["f15"] is True
        out.append(dict(e, S=S, n=n[e["side"]], risk=abs(e["ext"] - e["px"]), z=(S * (tb["vwap"] - e["px"]) / sg) if sg else None,
                        fs=fs, xs=xs, vw=vw, chk=chk, bad=chk["TREND"], extz=extz, deep=extz is None or extz >= DEEP))
    return out


def _tail(ones, e, kb=2.0, kr=0.5):
    """A hammer / shooting star on the 3-min candle that made the extreme (fable/grade_defs.tail, unchanged)."""
    bs = [b for b in ones if e["xb"] <= M(b["t"]) < e["xb"] + 3]
    if not bs:
        return False
    o, h, lo, c = bs[0]["o"], max(b["h"] for b in bs), min(b["l"] for b in bs), bs[-1]["c"]
    R, B = h - lo, abs(c - o)
    if R <= 0:
        return False
    U, D = h - max(o, c), min(o, c) - lo
    if B <= 0.10 * R and U >= 0.25 * R and D >= 0.25 * R:
        return False
    tip = D if e["S"] > 0 else U
    return tip >= kb * B and tip >= kr * R


def _facts(ones, blist, sig, prev_ones, changed, roll):
    """Per signal at its close: GRADE (review item 2; fable/grade_defs tail + cover, the roll week the tail only), and two
    forward-log leans (FINAL-CHECK Monday item 7): yesterday closed the move's way, two-sided yet (lab opp1)."""
    oi = {b["t"]: b.get("oi") for b in ones}
    O, o0 = ones[0]["o"], ones[0].get("oi")
    pv = [] if changed else [b for b in prev_ones or () if b["t"] <= "15:29"]
    for e in sig:
        S, o1 = e["S"], oi.get(HM(M(e["t"]) + 2))
        e["tail"] = _tail(ones, e)
        e["cover"] = None if not (o0 and o1) else (o1 - o0 <= 0 and -S * (e["px"] - O) > 0)
        e["grade"] = ("S" if TAKE_SHALLOW else None) if not e["deep"] else "A" if e["tail"] or (e["cover"] and not roll) else "B"
        e["xcut"] = e["grade"] == "A" and bool(e["chk"].get("XBAR"))          # A422: her side absorbed at the extreme -> 3, not 5
        if e["xcut"]:
            e["grade"] = "B"
        e["pd_with"] = None if not pv else -S * (pv[-1]["c"] - pv[0]["o"]) > 0
        e["two_sided"] = any((b["c"] < b["d1"]) if S < 0 else (b["c"] > b["u1"])
                             for b in blist if "09:30" <= b["t"] <= e["t"] and b.get("vwap") is not None and b.get("u1"))


def _walk(ones, sig, bars3, adr, deep=True, upto_m=None, day_stops=None, take_shallow=False, f15=False):
    """Her plan on the 1-min candles up to upto_m (None = the whole day): fable/lab.walk with no options, plus the stand-down
    (lab opt daystop). deep=False = ALL SIGNALS. acts[(t, side)] = (TAKEN | PAPER | SKIP | HOLD | IN TRADE | DONE, why).
    take_shallow (her 18 Nov rule, A404): a shallow signal is TAKEN when no trade is open (smaller size, never a skip);
    against an open trade it stays weak and is held through. False = the 15 Nov plan the two-year parity is tied to.
    f15 (A547): chk F15 makes a signal weak (F15 ✗) exactly as TREND does, and the day's first signal (is_first) is made weak
    by neither. False = nothing changes."""
    ix = {b["t"]: i for i, b in enumerate(ones)}
    ent = {}
    for e in sig:
        ie = ix.get(HM(M(e["t"]) + 2))
        if ie is not None and M(e["t"]) + 2 < LAST:
            ent.setdefault(ie, []).append(e)
    s = {"pos": None, "won": None, "trades": [], "stops": 0, "acts": {}}
    lastj = dh = dl = None

    def close(j, px, why):
        p = s["pos"]
        x = {"t": p["t"], "side": p["side"], "px": p["px"], "x": ones[j]["t"], "why": why, "pts": p["S"] * (px - p["px"]),
             "risk": p["risk"], "mfe": p["mfe"], "stop": p["stop"], "e": p["e"]}
        s["trades"].append(x)
        s["stops"] += why == "STOP"
        if s["won"] is None and x["pts"] >= LOCK_R * p["risk"]:
            s["won"] = p["side"]
        s["pos"] = None

    def armed(p):
        return adr is not None and p["mfe"] >= TRAIL_PTS and dh - dl >= adr

    for j, b in enumerate(ones):
        m = M(b["t"])
        if m > LAST or (upto_m is not None and m > upto_m):
            break
        hi, lo, c = b["h"], b["l"], b["c"]
        lastj = j
        dh, dl = (hi if dh is None else max(dh, hi)), (lo if dl is None else min(dl, lo))
        p = s["pos"]
        if p:
            if (p["S"] < 0 and hi > p["stop"]) or (p["S"] > 0 and lo < p["stop"]):
                close(j, p["stop"], "STOP")
            elif m >= LAST:
                close(j, c, "15:00")
            else:
                p["mfe"] = max(p["mfe"], p["S"] * ((lo if p["S"] < 0 else hi) - p["px"]))
                bar = bars3.get(b["t"])
                if bar and armed(p) and p["S"] * (bar["c"] - bar["vwap"]) < 0:
                    close(j, c, "TRAIL-VWAP")
        for e in ent.get(j, []):
            S, p, key = e["S"], s["pos"], (e["t"], e["side"])
            shallow = deep and not e["deep"]
            done = day_stops is not None and s["stops"] >= day_stops
            leg = s["won"] is not None and e["side"] != s["won"]
            up = p is not None and p["S"] == -S and p["S"] * (c - p["px"]) >= LOCK_R * p["risk"]
            first = f15 and bool(e.get("is_first"))               # her rule: the day's first signal is taken
            bad, nf = e["bad"] and not first, f15 and bool(e["chk"].get("F15")) and not first
            weak = bad or nf or leg or up or shallow or done
            why = " · ".join(w for w, on in ((f"shallow {e['extz']:.2f}σ" if shallow else "", shallow), ("TREND ✗", bad),
                                              ("F15 ✗", nf), ("LEG ✗", leg), (f"you are +{p['S'] * (c - p['px']) / p['risk']:.1f}R" if up else "", up),
                                              (f"{s['stops']} stops today", done)) if on)
            if p and p["S"] == -S:
                if armed(p):
                    close(j, c, "TRAIL-SIGN")
                    why = " · ".join(w for w in why.split(" · ") if not w.startswith("you are"))   # out: its 2R holds nothing now
                elif weak:
                    s["acts"][key] = ("HOLD", why)
                    continue
                else:
                    close(j, c, "FLIP")
            leg = s["won"] is not None and e["side"] != s["won"]
            if s["pos"] is None and not leg and (not weak or (take_shallow and shallow and not bad and not nf and not done)):
                s["pos"] = {"t": e["t"], "side": e["side"], "S": S, "px": e["px"], "stop": e["ext"], "risk": abs(e["ext"] - e["px"]),
                            "mfe": 0.0, "e": e}
                s["acts"][key] = ("TAKEN", "")
            elif s["pos"] is not None:
                s["acts"][key] = ("IN TRADE", "")
            elif done:
                s["acts"][key] = ("DONE", why)
            elif shallow and not bad and not nf and not leg:
                s["acts"][key] = ("PAPER", why)
            else:
                s["acts"][key] = ("SKIP", why if ("LEG ✗" in why or not leg) else " · ".join(filter(None, ("LEG ✗", why))))
    if s["pos"] and lastj is not None and (upto_m is None or upto_m >= LAST):
        close(lastj, ones[lastj]["c"], "15:00")
    s["day"] = (dh, dl)
    return s


def _path(now, bars3, pos, upto_m):
    """A trade's path after its entry, facts only (review item 6, FINAL-CHECK §2 / Monday item 7), up to upto_m: now, best,
    worst dip, +1R, the paper add (T4a: the first 3-min close after +1R, inside 1σ), +15 (inside 1σ, VWAP flat, the six bad
    signs), VWAP touched by +30, the STATE at +30. Never a cut: every early cut tested lost (§6)."""
    S, px, risk, m0 = pos["S"], pos["px"], pos["risk"], M(pos["t"]) + 2
    oi = {b["t"]: b.get("oi") for b in now}
    b0 = bars3.get(HM(m0))
    sg0, vw0 = ((b0["u1"] - b0["vwap"]), b0["vwap"]) if b0 and b0.get("u1") else (None, None)
    f = {"now": None, "best": 0.0, "worst": 0.0, "r1": None, "add": None, "hit": False, "in1": None, "slope": None, "nbad": None,
         "state": None}
    bad = {}
    for b in now:
        m = M(b["t"])
        if m <= m0 or m > upto_m:
            continue
        f["now"] = S * (b["c"] - px)
        f["best"] = max(f["best"], S * ((b["h"] if S > 0 else b["l"]) - px))
        f["worst"] = min(f["worst"], S * ((b["l"] if S > 0 else b["h"]) - px))
        if f["r1"] is None and f["best"] >= risk:
            f["r1"] = b["t"]
        bar, k = bars3.get(b["t"]), m - m0
        if not bar or bar.get("u1") is None:
            continue
        if f["r1"] is not None and f["add"] is None:
            f["add"] = {"t": b["t"], "px": bar["c"], "in1": bar["d1"] < bar["c"] < bar["u1"]}
        if k <= 30 and S * ((bar["h"] if S > 0 else bar["l"]) - bar["vwap"]) >= 0:
            f["hit"] = True
        if k in (9, 15):
            bad[f"w{k}"] = S * (bar["c"] - px) < 0
            bad["b2"] = bad.get("b2", False) or ((bar["c"] < bar["d2"]) if S > 0 else (bar["c"] > bar["u2"]))
        if k == 15 and sg0:
            sg, o1, oe = bar["u1"] - bar["vwap"], oi.get(b["t"]), oi.get(HM(m0))
            f["in1"] = -S * (bar["c"] - bar["vwap"]) < sg
            f["slope"] = -S * (bar["vwap"] - vw0) >= 0.10 * sg0
            bad.update(wide=sg >= 1.10 * sg0, slope=f["slope"], oiup=bool(o1 and oe and o1 > oe))
            f["nbad"] = sum(bool(bad.get(x)) for x in ("w9", "w15", "b2", "wide", "slope", "oiup"))
        if k == 30 and f["in1"] is not None:
            f["state"] = ("BUILDING" if f["in1"] and f["hit"] and not f["slope"] else
                          "FADING" if not f["in1"] and not f["hit"] else "HOLDING")
    return f


def _inside(now, bars3, pos, upto_m, adr, dayhl, held):
    """IN TRADE, the block under the word (review §3-§4): (lines, the four exits). The word does not change with any of it."""
    f, S, e = _path(now, bars3, pos, upto_m), pos["S"], pos["e"]
    m0, used = M(pos["t"]) + 2, (max(0.0, -f["worst"]) / pos["risk"]) if pos["risk"] else 0.0
    nw = f["now"] if f["now"] is not None else 0.0
    lines = [f"NOW {nw:+.0f} · BEST {f['best']:+.0f} · WORST {f['worst']:+.0f} · stop used {min(used, 1):.0%} of {pos['risk']:.0f}"]
    if f["r1"] is None:
        lines.append(f"+1R ({pos['risk']:.0f}) not reached · the paper add waits for it")
    else:
        a = f["add"]
        lines.append(f"+1R at {f['r1']} · " + ("paper add: the next 3-min close" if not a else
                     f"paper add {a['t']} {a['px']:,.0f}f · now {S * (now[-1]['c'] - a['px']):+.0f}" if a["in1"] and e.get("grade") == "A" else
                     "paper add: none · " + ("grade B" if e.get("grade") != "A" else "the close was outside 1σ")))
    t15, t30 = HM(m0 + 15), HM(m0 + 30)
    lines.append(f"+15 at {t15}: waits" if f["in1"] is None else
                 f"+15 at {t15}: inside 1σ {'✓' if f['in1'] else '✗'} · VWAP flat {'✗' if f['slope'] else '✓'}")
    lines.append(f"+30 at {t30}: VWAP touched so far {'✓' if f['hit'] else '✗'}" if f["state"] is None else
                 f"+30: VWAP touched {'✓' if f['hit'] else '✗'} · STATE {f['state']} · {STATE_REC[f['state']]} [M] · sit, no exit hit")
    dh, dl = dayhl
    rng = (dh - dl) if dh is not None else 0.0
    trail = adr is not None and f["best"] >= TRAIL_PTS and rng >= adr
    lines.append("TRAIL could not check: no ADR (needs 5 prior sessions)" if adr is None else
                 f"TRAIL {'ARMED' if trail else 'not armed'} · best {f['best']:+.0f} of {TRAIL_PTS} {'✓' if f['best'] >= TRAIL_PTS else '✗'}"
                 f" · range {rng:.0f} of ADR {adr:.0f} {'✓' if rng >= adr else '✗'}")
    if nw >= LOCK_R * pos["risk"]:
        lines.append(f"2R UP ({nw:+.0f} ≥ {LOCK_R * pos['risk']:.0f}): an opposite signal is held")
    stop_d, left = S * (now[-1]["c"] - pos["stop"]), LAST - upto_m
    vw = next((bars3[HM(m)]["vwap"] for m in range(upto_m, m0 - 1, -1) if HM(m) in bars3), None)
    exits = [{"k": "STOP", "hot": used >= 0.75, "text": f"STOP {pos['stop']:,.0f}f · {stop_d:.0f} away"},
             {"k": "OPPOSITE DEEP", "hot": False, "text": "OPPOSITE DEEP · none" if not held else "OPPOSITE · held " + " · ".join(held)},
             {"k": "TRAIL", "hot": trail, "text": (f"TRAIL ARMED · VWAP {vw:,.0f}f or an opposite signal" if vw else "TRAIL ARMED")
              if trail else "TRAIL · not armed"},
             {"k": "15:00", "hot": left <= 30, "text": f"15:00 · {left // 60}h {left % 60:02d}m"}]
    return lines, exits


def _live_leg(ones, ix, sig, e):
    """LIVE LEG (A328, information only): earlier opposite signals whose stop is not hit by e's entry minute, points then."""
    ie, out = ix.get(HM(M(e["t"]) + 2)), []
    if ie is None:
        return out
    for o in sig:
        if M(o["t"]) >= M(e["t"]):
            break
        io = ix.get(HM(M(o["t"]) + 2))
        if o["side"] == e["side"] or io is None:
            continue
        hit = any((o["S"] < 0 and ones[j]["h"] > o["ext"]) or (o["S"] > 0 and ones[j]["l"] < o["ext"]) for j in range(io + 1, ie + 1))
        if not hit:
            out.append(f"{o['side']} {o['t']} alive {o['S'] * (ones[ie]['c'] - o['px']):+.0f}")
    return out


def _other_side(ladder, spot, pos, now_t, step=50):
    """OI in a trade (A332, information only): the other side's writers at ATM +- NEAR strikes, entry minute -> now."""
    if not ladder or not spot:
        return None
    t0 = HM(M(pos["t"]) + 2)
    sp, A, B = spot.get(t0), ladder.get(t0), ladder.get(now_t)
    if sp is None or not A or not B:
        return None
    side, atm = ("pe" if pos["S"] < 0 else "ce"), round(sp / step) * step
    ks, a_, b_ = {atm + k * step for k in range(-NEAR, NEAR + 1)}, A.get(side) or {}, B.get(side) or {}
    ch = [b_[k] - a for k, a in a_.items() if a is not None and b_.get(k) is not None and int(float(k)) in ks]
    return sum(ch) if ch else None


def _other_why(ladder, spot, pos, t):
    """Why _other_side has no number at t (it answers a bare None)."""
    t0 = HM(M(pos["t"]) + 2)
    return ("no OI ladder" if not ladder else "no spot" if not spot else f"no spot at {t0}" if spot.get(t0) is None else
            f"no OI ladder at {t0}" if not ladder.get(t0) else f"no OI ladder at {t}" if not ladder.get(t) else
            "no strikes near ATM on the ladder")


def trade_read(bars3, pos, upto_m, ladder, spot, step=50, signs=None):
    """THE IN-TRADE READ (A547, spec 2026-12-01 part E; shadow, advice only: it never books or exits anything). At the last
    3-min bar closed after the entry, over the bars closed since it: MY SIDE pushing (this bar made the best price her way) /
    flattening (its close is 1σ or more off the best, or it closed across VWAP after an earlier close on her side) / resting;
    OTHER SIDE (their writers' change since the entry, _other_side) leaving (at its lowest, below the entry) / building (off
    the low and up on this bar) / holding. EXIT READ = flattening and building, WATCH = one of the two, else HOLD. A part
    that could not be read is named and the word comes from the rest. None before the first 3-min close after the entry."""
    S, m0 = pos["S"], M(pos["t"]) + 2
    ts = sorted(t for t in bars3 if m0 < M(t) <= upto_m)
    if not ts:
        return None
    bs = [bars3[t] for t in ts]
    bar, best = bs[-1], (max(b["h"] for b in bs) if S > 0 else min(b["l"] for b in bs))
    mine = other = why_m = why_o = None
    if (bar["h"] if S > 0 else bar["l"]) == best:
        mine = "pushing"
    elif S * (bar["c"] - bar["vwap"]) < 0 and any(S * (b["c"] - b["vwap"]) > 0 for b in bs[:-1]):
        mine = "flattening"
    elif bar.get("u1") is None:
        why_m = "no bands on this bar"
    else:
        mine = "flattening" if S * (best - bar["c"]) >= bar["u1"] - bar["vwap"] else "resting"
    xs = [_other_side(ladder, spot, pos, t, step) for t in ts]
    x = xs[-1]
    if x is None:
        why_o = _other_why(ladder, spot, pos, ts[-1])
    elif x == min(v for v in xs if v is not None):          # the low of the bars that could be read
        other = "leaving" if x < 0 else "holding"
    elif xs[-2] is None:
        why_o = _other_why(ladder, spot, pos, ts[-2])
    else:
        other = "building" if x > xs[-2] else "holding"
    # ABSORBED (her "fix the open ones too", 1 Dec): the frame's own top / bottom signs (reads.signs, the lane's E10) against
    # her side, from the bar that made the best on. signs=None = not passed: "not read here", never a "no".
    absorbed = hit = None
    if signs is not None:
        tb = M(ts[next(i for i, b in enumerate(bs) if (b["h"] if S > 0 else b["l"]) == best)]) - 2
        hit = next((s for s in signs if s.get("at") and tb <= M(s["at"]) <= upto_m and bool(s.get("isHigh")) == (S > 0)), None)
        absorbed = hit is not None
    flat, build = mine == "flattening", other == "building"
    word = "EXIT READ" if build and (flat or absorbed) else "WATCH" if flat or build or absorbed else "HOLD"
    ab = ("absorbed: not read here" if absorbed is None else "absorbed: no" if not absorbed else
          f"absorbed: {'TOP' if S > 0 else 'BOTTOM'} SIGNS {hit['at']}")
    line = " · ".join([f"READ  {word}", f"my side {mine}" if mine else f"my side: could not check — {why_m}",
                       f"other side {other}" if other else f"other side: could not check — {why_o}", ab, "advice only"])
    if word == "WATCH":
        line += f" · exit read if the {'put' if S < 0 else 'call'} writers keep building and price loses VWAP {bar['vwap']:,.0f}f"
    return dict({"word": word, "mine": mine, "other": other, "line": line}, **({} if signs is None else {"absorbed": absorbed}))


_RANK = {"HOLD": 0, "WATCH": 1, "EXIT READ": 2}


def _steady(ws):
    """Her "Yes, steady it" (1 Dec, A547): the raw read flapped (15 and 25 word changes on two trades). The word only steps UP
    (HOLD -> WATCH -> EXIT READ) until her side makes a new best (mine == "pushing"); that bar is read fresh. Structure, not a
    clock: only her own side's initiative clears a warning. A held word says so and drops the raw bar's WATCH tail."""
    out, prev = [], None
    for w in ws:
        if prev is not None and w["mine"] != "pushing" and _RANK[prev] > _RANK[w["word"]]:
            w = dict(w, word=prev, line=w["line"].split(" · exit read if")[0].replace(f"READ  {w['word']}", f"READ  {prev}", 1)
                     + " · held until a new best")
        out.append(w)
        prev = w["word"]
    return out


def _sync(peers, pos, upto_m):
    """SYNC (A334, information only, a hold reason): from 30 min after the entry, have BANKNIFTY and SENSEX futures moved her
    way since the entry? None before 30 minutes."""
    t0 = M(pos["t"]) + 2
    if peers is None or upto_m < t0 + 30:
        return None
    with_ = 0
    for name in ("BANKNIFTY", "SENSEX"):
        c = [(b["t"], b["c"]) for b in peers.get(name) or () if b.get("c") is not None]
        a = next((px for t, px in reversed(c) if M(t) <= t0), None)
        b = next((px for t, px in reversed(c) if M(t) <= upto_m), None)
        if a is None or b is None:
            return f"SYNC could not check: no {name} candles"
        with_ += pos["S"] * (b - a) > 0
    return {2: "ALL 3 WITH YOU · hold", 1: "1 of 2 with you"}.get(with_, "NIFTY alone")


def _grade_txt(e, roll):
    if not e["deep"]:
        return f"GRADE  S · shallow · {SIZE['S']} lots (your rule: smaller, never a skip)" if TAKE_SHALLOW else "GRADE  none · shallow: PAPER"
    q = lambda v: "?" if v is None else ("✓" if v else "✗")                                       # noqa: E731
    return (f"GRADE  {e['grade']} · tail {q(e['tail'])} · cover {q(e['cover'])}" + (" (roll week: the tail only)" if roll else "")
            + f" · {SIZE[e['grade']]} lots" + (" (XBAR ✗: 3, not 5)" if e.get("xcut") else ""))


def _word(e, act, held, closed):
    """The ticket's last line: the plan's word on this signal, led by EXIT <side> <pts> when it ended the open trade."""
    word, why = act or ("?", "")
    opp = "BUY" if e["S"] < 0 else "SELL"
    w = {"TAKEN": f"TAKE {e['side']} · GRADE {e.get('grade')} · {SIZE.get(e.get('grade'), '?')} lots · hold till the stop, a valid "
                  f"{opp} DEEP, the trail or 15:00",
         "PAPER": f"PAPER · {why} · not taken",
         "HOLD": f"HOLD {held} · this {e['side']}: {why}",
         "SKIP": f"SKIP ({why}) · wait",
         "DONE": f"STAND DOWN · {why} · not taken",
         "IN TRADE": f"IN A {e['side']} ALREADY · HOLD"}.get(word, word)
    return (f"EXIT {closed['side']} {closed['pts']:+.0f}{' (TRAIL)' if closed['why'] == 'TRAIL-SIGN' else ''} · " if closed else "") + w


def _read_lines(e):
    """The ticket's read under TREND (A547): FIRST, F15, SYNC, WRITERS, PRIOR, and STRONG when all three are with the push.
    Only F15 and FIRST move the plan; the rest are shown, not counted. A line that could not be read says why."""
    who, where = ("buyers", "above") if e["S"] < 0 else ("sellers", "below")
    f, r, pr = e.get("f15"), e.get("f15r"), e.get("prior") or "none"
    return ["FIRST  the day's first signal ✓ taken (your rule)" if e.get("is_first") else "FIRST  no",
            "F15    could not check: no first-15 candles" if f is None or not r else
            f"F15    {who} holding {where} the first 15 ({r[0]:,.0f}–{r[1]:,.0f}f) ✗" if f else "F15    not held beyond the first 15 ✓",
            f"SYNC   {e['sync']} · shown, not counted" if e.get("sync") else
            "SYNC   could not check: " + (e.get("sync_why") or "no peer candles"),
            "WRITERS could not check: " + (e.get("writers_why") or "no OI ladder") if not e.get("writers") else
            f"WRITERS {e['writers']}{' for the push' if e['writers'] == 'one-sided' else ''} · shown, not counted",
            "PRIOR  none" if pr == "none" else f"PRIOR  last same-side stop {pr} · shown, not counted"] + (
                ["STRONG SKIP · all three with the push"] if e.get("strong") else [])


def _ticket(e, gp, act, live, stops=0, adr=None, roll=False, va=None, va_why=None, open_px=None):
    """The trigger ticket's body: the head, DEEP, GRADE + size, the skips (TREND, the read, LEG, stops today), the shown lines (GAP,
    VALUE, FLOW, LIVE LEG), the four exits. The word line (_word) goes under it. VALUE (A547): where the open sits in
    yesterday's binned value area (valuearea.py); information, never a skip."""
    S = e["S"]
    who, ex = ("sellers", "top") if S < 0 else ("buyers", "bottom")
    legbad = "LEG ✗" in (act or ("", ""))[1]
    return [f"{e['side']} {e['t']} · try {e['n']} · entry {e['px']:,.0f}f · stop {e['ext']:,.0f}f ({e['risk']:.0f})"
            + (f" · room {e['z']:.1f}σ" if e["z"] is not None else ""),
            "DEEP   could not check: no bands at the extreme · taken as DEEP" if e["extz"] is None else
            f"DEEP   extreme {e['extz']:.2f}σ {'✓' if e['deep'] else '✗ shallow'} (DEEP from {DEEP:.2f}σ)",
            _grade_txt(e, roll),
            "TREND  could not check: bands forming" if e["vw"] is None else
            f"TREND  VWAP untouched {e['vw']} min ✗" if e["chk"]["TREND"] else f"TREND  VWAP touched {e['vw']} min ago ✓",
            *_read_lines(e),
            "LEG    a 2R win today on the other side ✗" if legbad else "LEG    ✓",
            f"STOPS  {stops} of {DAY_STOPS} today " + ("✗ stand down" if DAY_STOPS is not None and stops >= DAY_STOPS else "✓"),
            "GAP    " + gp["text"] + " · information",
            "VALUE  could not check: " + (va_why or "no value area") if not va else
            "VALUE  could not check: no open price" if open_px is None else
            f"VALUE  opened {valuearea.where(open_px, va)} yesterday's value {va['val']:,.0f}–{va['vah']:,.0f}f · busiest {va['poc']:,.0f}f · information",
            "FLOW   could not check: no Dext delta" if e["fs"] is None else
            f"FLOW   {'no ' if e['chk']['FLOW'] else ''}{who} since the {ex} {e['fs']:+,.0f} · shown, not counted",
            "XBAR   could not check: no Dext volume on the bar that made the " + ex if e.get("xs") is None else
            f"XBAR   {who} {e['xs']:.0%} of the {ex} bar's volume "
            + ("✗ ahead, yet price made the " + ex + ": absorbed · size 3" if e["chk"].get("XBAR") else "✓ the push was ahead"),
            "LIVE LEG  " + ("; ".join(live) if live else "none"),
            f"EXITS  stop {e['ext']:,.0f}f · a valid opposite DEEP · trail (best {TRAIL_PTS} and range ≥ ADR"
            + (f" {adr:.0f})" if adr is not None else ": could not check)") + " · 15:00"]


def _mark(e, act, closed):
    """The plan's word on one signal, for the Jarvis page's zone mark (her one voice, 14 Nov): word, a short label, the
    ticket's word line, the checks (DEEP, GRADE, TREND, LEG)."""
    word, why = act or ("—", "")
    held = "SELL" if e["side"] == "BUY" else "BUY"
    w = {"TAKEN": "TAKE", "SKIP": "SKIP", "HOLD": "HOLD", "IN TRADE": "IN TRADE", "PAPER": "PAPER", "DONE": "DONE"}.get(word, "PLAN ?")
    checks = ["DEEP ?" if e["extz"] is None else f"DEEP {e['extz']:.2f}σ {'✓' if e['deep'] else '✗'}", f"GRADE {e.get('grade') or '—'}",
              "TREND ?" if e["vw"] is None else f"TREND {'✗' if e['chk']['TREND'] else '✓'}", f"LEG {'✗' if 'LEG ✗' in why else '✓'}"]
    if "f15" in e:                                   # A547: every signal _signals builds carries the read
        checks.append("F15 ?" if e["f15"] is None else f"F15 {'✗' if e['f15'] else '✓'}")
    label = {"TAKE": f"TAKE · GRADE {e.get('grade')} {SIZE.get(e.get('grade'), '?')} lots", "PAPER": f"PAPER · {why}",
             "SKIP": f"SKIP · {why}", "HOLD": f"HOLD {held} · {why}", "IN TRADE": f"IN A {e['side']} ALREADY",
             "DONE": f"STAND DOWN · {why}"}.get(w, w)
    if closed:
        label = f"EXIT {closed['side']} {closed['pts']:+.0f} · {label}"
    return {"t": e["t"], "side": e["side"], "word": w, "label": label, "line": _word(e, act, held, closed), "checks": checks}


def _screen(ones, sig, walks, gp, armed, upto_m, ladder, spot, step, peers=None, bars3=None, adr=None, roll=False, blist=(),
            va=None, va_why=None, read=None):
    """PLAN B speaks: DAY END (15:00, or STAND DOWN after 3 stops) > TRIGGER (a signal on the last closed 3-min bar) > IN TRADE
    > ARMED > OUT > WAIT. -> (state, line, ticket, (in-trade lines, exits) or None). read = trade_read's dict: its line goes
    under the in-trade lines (A547, advice only)."""
    ix = {b["t"]: i for i, b in enumerate(ones)}
    B, pos = walks["B"], walks["B"]["pos"]
    if upto_m >= LAST:
        a = walks["A"]["trades"]
        return ("DAY END", f"DAY END · PLAN {sum(x['pts'] for x in B['trades']):+.0f} ({len(B['trades'])}) · ALL SIGNALS "
                           f"{sum(x['pts'] for x in a):+.0f} ({len(a)})", None, None)
    bar_end, last = OPEN + ((upto_m - OPEN + 1) // 3) * 3 - 1, (sig[-1] if sig else None)
    held = [f"{e['side']} {e['t']} ({w[1]})" for e in sig if pos and M(e["t"]) >= M(pos["t"])
            for w in [B["acts"].get((e["t"], e["side"]))] if w and w[0] == "HOLD"]
    inside = _inside(ones, bars3 or {}, pos, upto_m, adr, B["day"], held) if pos else None
    if last and M(last["t"]) + 2 == bar_end:
        closed = next((x for x in B["trades"] if x["why"] in ("FLIP", "TRAIL-SIGN") and x["x"] == HM(bar_end)), None)
        act = B["acts"].get((last["t"], last["side"]))
        stops = sum(1 for x in B["trades"] if x["why"] == "STOP" and M(x["x"]) <= bar_end)
        tk = _ticket(last, gp, act, _live_leg(ones, ix, sig, last), stops, adr, roll, va, va_why, ones[0].get("o"))
        tk.append(_word(last, act, pos and pos["side"], closed))
        return "TRIGGER", tk[-1], tk, inside
    if pos:
        oi = _other_side(ladder, spot, pos, HM(upto_m), step)
        tail = "" if oi is None else f" · OTHER SIDE {'adding (fuel)' if oi > 0 else 'cutting (being paid)'}"
        sync = _sync(peers, pos, upto_m)
        tail += f" · {sync}" if sync else ""
        g = pos["e"].get("grade")
        if read:
            inside[0].append(read["line"])
        return "IN TRADE", (f"HOLD {pos['side']} {pos['px']:,.0f}f · EXITS HIT 0 of 4 · wrong only at {pos['stop']:,.0f}f · GRADE {g} "
                            f"{SIZE.get(g, '?')} lots{tail}"), None, inside
    k = B["stops"]
    if DAY_STOPS is not None and k >= DAY_STOPS:
        return "DAY END", f"STAND DOWN · {k} stops today · PLAN {sum(x['pts'] for x in B['trades']):+.0f} · nothing more today", None, None
    info = f" · GAP (information): {gp['text']}" if gp["ok"] is False else ""
    if armed:
        bars = {b["t"]: b for b in blist}
        arm = []
        for sd, a in sorted(armed.items()):
            z = depth(bars.get(a.get("xt")), a["ext"], -1 if sd == "SELL" else 1)
            arm.append(f"ARMED {sd} · {a['band']} touched {a['first']} · extreme {a['ext']:,.0f}f"
                       + ("" if z is None else f" · {z:.2f}σ {'DEEP' if z >= DEEP else 'shallow so far'}"))
        return "ARMED", " · ".join(arm) + (f" · stops {k} of {DAY_STOPS}" if k else "") + info, None, None
    if B["trades"] and B["trades"][-1]["why"] == "STOP":
        return "OUT", f"STOPPED {B['trades'][-1]['pts']:+.0f} · stops {k} of {DAY_STOPS} · look again" + info, None, None
    return "WAIT", "WAIT · no zone armed" + info, None, None


def _summary(w, facts=None):
    tr, facts = w["trades"], facts or {}
    return {"pts": round(sum(x["pts"] for x in tr), 1), "n": len(tr), "won": sum(1 for x in tr if x["pts"] > 0), "stops": w["stops"],
            "open": None if not w["pos"] else dict({k: w["pos"][k] for k in ("t", "side", "px", "stop")}, grade=w["pos"]["e"].get("grade")),
            "trades": [dict({k: x[k] for k in ("t", "side", "px", "x", "why", "stop")}, pts=round(x["pts"], 1), grade=x["e"].get("grade"),
                            **facts.get((x["t"], x["side"]), {})) for x in tr]}


def _log_facts(now, bars3, x):
    """A closed plan trade's forward-log fields (Monday item 7), up to the minute before its exit [I: the exit minute itself
    is not read]: +15 / +30 reads, the six bad signs at +15, +1R and the paper add with its result."""
    S = 1 if x["side"] == "BUY" else -1
    f = _path(now, bars3, dict(x, S=S), M(x["x"]) - 1)
    a, xpx = f["add"], x["px"] + S * x["pts"]
    return {"best": round(f["best"], 1), "worst": round(f["worst"], 1), "r1": f["r1"], "in1_15": f["in1"],
            "flat_15": None if f["slope"] is None else not f["slope"], "hit_30": f["hit"], "state_30": f["state"], "nbad_15": f["nbad"],
            "add": None if not a else {"t": a["t"], "px": a["px"], "in1": a["in1"], "t4a": a["in1"] and x["e"].get("grade") == "A",
                                       "pts": round(S * (xpx - a["px"]), 1)}}


def day_state(day, ones, delta=None, prev_ones=None, changed=False, upto=None, ladder=None, spot=None, step=50, peers=None, adr=None,
              vol=None, va=None, va_why=None, signs=None, expiry=None):
    """THE BRAIN, pure. expiry True = a NIFTY expiry day: flagged on the ticket's head and on every log row, kept apart (A547). ones = the day's exchange 1-min futures candles; delta = Dext delta {HH:MM: lots}; prev_ones = the
    previous weekday's candles or None; changed = a new contract since then; upto = the last minute to use (None = all);
    peers = {"BANKNIFTY": candles, "SENSEX": candles} for the SYNC line (None = not shown); adr = the 14-session mean range
    (None = the trail cannot arm, said on screen); vol = Dext traded volume {HH:MM: lots} for the XBAR line (None = not read);
    va = yesterday's value area (valuearea.profile's dict) for the VALUE line, va_why = why there is none (A547)."""
    ones = [b for b in ones or () if b.get("c") is not None and b["t"] >= "09:15"]
    if not ones:
        return {"ok": False, "day": day, "why": f"could not check — no futures candles for {day}"}
    upto_m = min(M(upto), M(ones[-1]["t"])) if upto else M(ones[-1]["t"])     # A383: never past the last saved candle
    bar_end = OPEN + ((upto_m - OPEN + 1) // 3) * 3 - 1
    now = [b for b in ones if M(b["t"]) <= upto_m]
    blist = ruler.bands([b for b in ones if M(b["t"]) <= bar_end], 3)
    bars3 = {HM(M(b["t"]) + 2): b for b in blist if b.get("vwap") is not None}
    T, armed = triggers(blist)
    gp = gap(ones, prev_ones, changed)
    sig = _signals(blist, [e for e in T if M(e["t"]) + 2 < LAST], delta or {}, gp, vol, ones=now, peers=peers, ladder=ladder,
                   spot=spot, step=step)
    left = sessions_left(day)
    roll = left <= ROLL
    _facts(now, blist, sig, prev_ones, changed, roll)
    up = None if upto is None else upto_m
    walks = {"B": _walk(now, sig, bars3, adr, True, up, DAY_STOPS, TAKE_SHALLOW, f15=F15_SKIP), "A": _walk(now, sig, bars3, adr, False, up)}
    for e in sig:                                    # A547: PRIOR reads PLAN B's walk; it never feeds it
        e["prior"] = prior_stop(walks["B"]["trades"], bars3, e)
        e["strong"] = e["f15"] is True and e["sync"] == "ALL 3 pushing" and e["writers"] == "one-sided"
    read, pos = None, walks["B"]["pos"]
    if pos:                                          # A547 shadow: the in-trade read at every 3-min close since the entry; n = its
        ts = [t for t in sorted(bars3) if M(t) > M(pos["t"]) + 2]   # word changes so far (the log key: no file read, restart-safe)
        # ponytail: the whole trade is re-read each pass (bars² _other_side calls, ~6,000 on a 5-hour trade); carry the series if it bites
        ws = _steady([trade_read(bars3, pos, M(t), ladder, spot, step, signs) for t in ts])
        ch = [i for i in range(1, len(ws)) if ws[i]["word"] != ws[i - 1]["word"]]
        if ws:
            read = dict(ws[-1], n=len(ch), since=ts[ch[-1] if ch else 0], trade=pos["t"], side=pos["side"])
    state, line, ticket, inside = _screen(now, sig, walks, gp, armed, upto_m, ladder, spot, step, peers, bars3, adr, roll, blist,
                                          va, va_why, read)
    ix = {b["t"]: i for i, b in enumerate(now)}
    rows = [{"t": e["t"], "side": e["side"], "px": e["px"], "ext": e["ext"], "risk": round(e["risk"], 1),
             "z": None if e["z"] is None else round(e["z"], 2), "extz": None if e["extz"] is None else round(e["extz"], 2),
             "grade": e["grade"], "tail": e["tail"], "cover": e["cover"], "left": left, "pd_with": e["pd_with"],
             "two_sided": e["two_sided"], "vw": e["vw"], "fs": e["fs"], "xs": None if e["xs"] is None else round(e["xs"], 3), "chk": e["chk"], "live": _live_leg(now, ix, sig, e),
             **{k: e[k] for k in ("is_first", "f15", "sync", "writers", "prior", "strong")},
             **{k.lower(): (walks[k]["acts"].get((e["t"], e["side"])) or ("—", ""))[0] for k in "AB"}} for e in sig]
    B = walks["B"]
    closed = lambda e: next((x for x in B["trades"] if x["why"] in ("FLIP", "TRAIL-SIGN") and x["x"] == HM(M(e["t"]) + 2)), None)  # noqa: E731
    marks = [_mark(e, B["acts"].get((e["t"], e["side"])), closed(e)) for e in sig]
    facts = {(x["t"], x["side"]): _log_facts(now, bars3, x) for x in B["trades"]}
    out = {"ok": True, "day": day, "upto": HM(upto_m), "state": state, "line": line, "ticket": ticket, "signals": rows,
           "marks": marks, "plan_a": _summary(walks["A"]), "plan_b": _summary(B, facts), "gap": gp,
           "adr": None if adr is None else round(adr), "roll": roll, "path": inside and inside[0], "exits": inside and inside[1],
           "va": va, "read": read, "why": [], "b3": [[b["t"], round(b["vwap"], 1), round(b["u1"] - b["vwap"], 2)] for b in blist
                              if b.get("vwap") is not None and b.get("u1")]}
    if sig and state != "TRIGGER":                   # Fable A337 #9: the last ticket stays on screen (the faces grey it) until the next one
        e = sig[-1]
        act = B["acts"].get((e["t"], e["side"]))
        stops = sum(1 for x in B["trades"] if x["why"] == "STOP" and M(x["x"]) <= M(e["t"]) + 2)
        out["last"] = _ticket(e, gp, act, _live_leg(now, ix, sig, e), stops, adr, roll, va, va_why, ones[0].get("o")) + [
            _word(e, act, "SELL" if e["side"] == "BUY" else "BUY", closed(e))]
    if upto_m >= LAST:                               # Fable A337 #3: after the close, every signal scored alone (a SKIP too)
        out["results"] = [dict({"t": e["t"], "side": e["side"], "b": (B["acts"].get((e["t"], e["side"])) or ("—",))[0]}, **_alone(now, e))
                          for e in sig]
    if expiry:                                       # A547: an expiry day is flagged, never pooled (her 23 Nov rule)
        out["expiry"] = True
        for tk in (ticket, out.get("last")):
            if tk:
                tk[0] += " · EXPIRY · kept apart"
    return out


def _alone(ones, e):
    """One signal taken alone with her stop, held to 15:00: its points, its best move her way, the minute it was stopped (None = held)."""
    ie = next((i for i, b in enumerate(ones) if b["t"] == HM(M(e["t"]) + 2)), None)
    if ie is None:
        return {"pts": None, "best": None, "stop": None}
    S, best, last = e["S"], 0.0, None
    for b in ones[ie + 1:]:
        if M(b["t"]) > LAST:
            break
        if (S < 0 and b["h"] > e["ext"]) or (S > 0 and b["l"] < e["ext"]):
            return {"pts": round(-abs(e["ext"] - e["px"]), 1), "best": round(best, 1), "stop": b["t"]}
        best, last = max(best, (e["px"] - b["l"]) if S < 0 else (b["h"] - e["px"])), b["c"]
    return {"pts": None if last is None else round(S * (last - e["px"]), 1), "best": round(best, 1), "stop": None}


def her_dirs(trades, idx="NIFTY"):
    """Her open marked trades on idx -> their directions: a CE bought or a PE sold is a BUY view; a PE bought or a CE sold a SELL view."""
    return ["BUY" if (str(t.get("side")).upper() == "CE") == (str(t.get("role")).lower() in ("buy", "long")) else "SELL"
            for t in trades or () if t.get("idx") == idx and not t.get("exit_t")]


def card(ex, her=None):
    """The card's compact block (the ≤10 KB contract): the line, at a trigger the ticket, after it the last ticket (the faces grey
    it), in a trade the block under the word and the four exits. her = the directions of her open marked trades (None = not
    known, as in a replay): a plan trade she is not in says PAPER."""
    if not ex.get("ok"):
        return {"ok": False, "why": ex.get("why")}
    c = {k: ex.get(k) for k in ("ok", "day", "upto", "state", "line", "ticket", "last", "path", "exits")}
    op = (ex.get("plan_b") or {}).get("open")
    if her is not None and ex.get("state") == "IN TRADE" and op and op.get("side") not in her:   # Fable A337 #5
        c["line"] = "PAPER · " + (c["line"] or "")
    return c


def log_rows(ex, at=None):
    """The forward log's rows: one per signal (depth, grade, tail, cover, sessions left, the two leans), one per closed plan
    trade (PLAN B's with the path fields), and after the close one result per signal (her stop or 15:00, taken alone); each with
    a key that never repeats, the clock time it was first written (`at`) and live / backfill. Her option's premium is not
    here: the hold window logs it when she marks the trade (data/hold/map_<day>.jsonl)."""
    src = lambda minute: None if at is None else ("live" if M(at) - minute <= LIVE_LAG else "backfill")   # noqa: E731
    rows = [dict(s, kind="signal", key=f"S|{s['t']}|{s['side']}", at=at, src=src(M(s["t"]) + 2)) for s in ex.get("signals") or ()]
    for p in "ab":
        rows += [dict(x, kind="close", plan=p.upper(), key=f"C|{p.upper()}|{x['t']}|{x['side']}", at=at, src=src(M(x["x"])))
                 for x in (ex.get("plan_" + p) or {}).get("trades") or ()]
    rows += [dict(r, kind="result", key=f"R|{r['t']}|{r['side']}", at=at, src="final") for r in ex.get("results") or ()]
    rd = ex.get("read")
    if rd:                                           # A547 shadow: n counts the trade's word changes, so the same word repeats its
        rows.append({"kind": "read", "key": f"T|{rd['trade']}|{rd['n']}|{rd['word']}", "t": ex.get("upto"), "trade": rd["trade"],   # key and append_log writes it once
                     "side": rd["side"], "word": rd["word"], "mine": rd["mine"], "other": rd["other"], "absorbed": rd.get("absorbed"), "since": rd["since"],
                     "at": at, "src": src(M(rd["since"]))})
    return [dict(r, expiry=True) for r in rows] if ex.get("expiry") else rows


# ---------------------------------------------------------------- the I/O adapters

def append_log(path, rows):
    """Append the rows whose key is not in the file yet (a restart re-reads it: never twice). Returns how many were written."""
    seen = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    seen.add(json.loads(line).get("key"))
                except ValueError:
                    continue
    new = [r for r in rows if r["key"] not in seen]
    if new:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in new)
    return len(new)


def last_session(day, back=10):
    """GAP's yesterday (Fable A337 #6): the last weekday before `day` with candles, at most `back` weekdays back (a holiday has
    none) -> (that day, its candles); (the previous weekday, None) when none is found."""
    d = day
    for _ in range(back):
        d = prev_weekday(d)
        c = [b for b in ruler.ones_of(d) if b.get("c") is not None]
        if len(c) >= 300:
            return d, c
    return prev_weekday(day), None


CANDLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "setup-review", "candles")   # the 2-year fetch (A341)


@functools.lru_cache(maxsize=4)
def adr_of(day, back=40):
    """ADR (her "average daily move", A346): the mean high-low of the ADR_DAYS sessions before `day` with 300+ candles with
    volume (check_execute_parity.candles: the saved tape, else the 2-year fetch); None with fewer than 5 (as fable/lab.load)."""
    rs, d = [], day
    for _ in range(back):
        d = prev_weekday(d)
        c = [b for b in ruler.ones_of(d) if b.get("c") is not None]
        p = os.path.join(CANDLES, f"fut_NIFTY_{d}.json")
        if len(c) < 300 and os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                c = json.load(fh)["bars"]
        if len(c) >= 300 and sum(1 for b in c if b.get("v")) >= 300:
            rs.append(max(b["h"] for b in c) - min(b["l"] for b in c))
        if len(rs) == ADR_DAYS:
            break
    return sum(rs) / len(rs) if len(rs) >= 5 else None


def for_frame(fr):
    """A Jarvis frame (live or replay) -> day_state: the saved exchange tape (ruler.ones_of) up to the frame's last minute,
    the frame's Dext delta (no fallback: all order flow from Dext), its ladder and spot for the OI line, the day's ADR."""
    day, mins = fr.get("day"), fr.get("mins") or []
    if not day or not mins:
        return {"ok": False, "why": "could not check — the frame has no minutes"}
    pday, prev = last_session(day)
    changed = contract_changed(day, pday)
    va, va_why = (None, f"new contract since {pday}") if changed else valuearea.of_day(pday)   # A547: never across a roll
    dte = (fr.get("ctx") or {}).get("dte")           # the chain's own days-to-expiry: 0 = expiry day; absent = not known
    return day_state(day, ruler.ones_of(day), {t: v for t, v in zip(mins, fr.get("delta") or ()) if v is not None},
                     prev, changed, upto=mins[-1], ladder=fr.get("ladder"), va=va, va_why=va_why,
                     spot={t: v for t, v in zip(mins, fr.get("spot") or ()) if v is not None}, step=fr.get("step") or 50,
                     peers={i: ruler.ones_of(day, i) for i in ("BANKNIFTY", "SENSEX")}, adr=adr_of(day),
                     vol={t: v for t, v in zip(mins, fr.get("fvol") or ()) if v is not None},
                     expiry=None if dte is None else dte == 0,
                     signs=(fr.get("reads") or {}).get("signs") if isinstance(fr.get("reads"), dict) else None)   # A547: the absorbed part of the in-trade read
