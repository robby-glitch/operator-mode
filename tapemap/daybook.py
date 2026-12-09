"""daybook.py -- THE DAY FILE (A464, her "our tape map calculates everything right ... cant we ... give it as an api or some
structured data set ... like you analyse the whole day when i ask you to, at a point or till that point").
  day(fr, upto=None, compact=False) -> one JSON-ready dict: the day up to `upto` (HH:MM, inclusive; default the frame's last
  minute) from a jarvis.build frame, for ANY AI to reason over (cloud, local, her phone) and for Jarvis's `day` tool.
Every number is one TapeMap already computed (the frame: fut / delta / oi / ladder / vwap / sd, the market state, the legs,
her PUSH events, BADA PRINTs, FADE / RIDE rows, her plan) -- nothing new is invented, no new threshold. Nothing after `upto`
is read (no look-ahead). A value that could not be read is null with the reason in `missing`, never a zero.
compact: 30-minute blocks, the last 12 events, writers ATM +-2, fewer profile zones -- sized for a 4k-token local model.
Display / analysis only. No order path."""
from __future__ import annotations

import re

import decoder_log

M = lambda t: int(t[:2]) * 60 + int(t[3:5])  # noqa: E731
HM = lambda m: f"{m // 60:02d}:{m % 60:02d}"  # noqa: E731
OI_WORD = {(1, 1): "fresh longs", (1, -1): "short covering", (-1, 1): "fresh shorts", (-1, -1): "long unwinding"}
UNITS = {"f": "NIFTY / SENSEX futures price", "s": "spot price (option strikes are spot)", "lots": "futures lots (Dext delta, "
         "futures OI)", "lakh": "option OI in lakh contracts", "null": "could not be read -- see missing; never zero",
         "writers": "calls added = writers capping above (bearish); puts added = writers defending below (bullish); "
                    "negative = covering", "oi_word": "price and futures OI together: fresh longs / fresh shorts / short "
                                                      "covering / long unwinding"}


def _r(x, n=0):
    return None if x is None else round(x, n) if n else round(x)


def _word(dp, do):
    if not dp or not do:
        return "flat"
    return OI_WORD[(1 if dp > 0 else -1, 1 if do > 0 else -1)]


def _near(lad, t, step, spot, n):
    """{ce: {k: lakh}, pe: {...}} at minute t, strikes within n steps of ATM (the ladder's own spot)."""
    row = lad.get(t) or {}
    sp = row.get("spot") or spot
    if not sp:
        return None
    atm = round(sp / step) * step
    keep = {atm + j * step for j in range(-n, n + 1)}
    return {sd: {k: v for k, v in (row.get(sd) or {}).items() if v is not None and float(k) in keep} for sd in ("ce", "pe")}


def _wchg(lad, a, b, step, spot, n):
    """(calls, puts) lakh added between ladder minutes a and b near ATM at b, or (None, None)."""
    A, B = _near(lad, a, step, spot, n), _near(lad, b, step, spot, n)
    if not A or not B:
        return None, None
    return tuple(_r(sum(B[sd][k] - A[sd][k] for k in B[sd] if k in A[sd]), 1) if B[sd] else None for sd in ("ce", "pe"))


def _lvn_zones(nodes, join=15):
    zs = []
    for p in sorted(x["p"] for x in nodes or () if x.get("kind") == "LVN"):
        if zs and p - zs[-1][1] <= join:
            zs[-1][1] = p
        else:
            zs.append([p, p])
    return [f"{a:,.0f}-{b + 5:,.0f}f" for a, b in zs]


def _changes(fr, i):
    """A468 (her "teach him how to read the story of the market like you do"): the A442 TURNS at minute i, both ways -- for
    each piece (CVD, futures OI, writers, effort), has the side that was pushing STOPPED? This is the "read changes, not
    levels" step a small model cannot do from levels alone. jarvis_tools.turns' tested definitions, nothing new."""
    try:
        import jarvis_tools
        out = {}
        for S, nm in ((1, "toward_up"), (-1, "toward_down")):
            T = jarvis_tools.turns(fr, S, i)
            out[nm] = {"turned": [f"{p}: {T[p][1]}" for p in T if T[p][0] == "turned"],
                       "still_against": [f"{p}: {T[p][1]}" for p in T if T[p][0] == "against"]}
        return out
    except Exception as e:                           # noqa: BLE001 -- said, never a silent hole
        return {"could_not_check": type(e).__name__}


def day(fr, upto=None, compact=False):
    if not (fr or {}).get("ok") or not fr.get("mins"):
        return {"ok": False, "why": (fr or {}).get("why") or "could not check — no frame"}
    mins = fr["mins"]
    upto = upto or mins[-1]
    idx = [j for j, t in enumerate(mins) if t <= upto]
    if not idx:
        return {"ok": False, "why": f"could not check — no minute at or before {upto}"}
    i = idx[-1]
    t = mins[i]
    fut, fhi, flo, d, oi = fr["fut"], fr.get("fhi") or fr["fut"], fr.get("flo") or fr["fut"], fr.get("delta") or [], fr.get("oi") or []
    vw, sd, lad, step = fr.get("vwap") or [], fr.get("sd") or [], fr.get("ladder") or {}, fr.get("step") or 50
    spot = (fr.get("spot") or [None] * (i + 1))[i]
    cx, missing = fr.get("ctx") or {}, []
    # her 3-min bands (the plan's own) when the frame carries them, else the frame's 1-min VWAP / sd, said which
    b3 = [b for b in ((fr.get("exec") or {}).get("b3") or ()) if b[0] <= t]
    if b3 and b3[-1][2]:
        v0, s0, band_src = b3[-1][1], b3[-1][2], "her 3-min bands"
    else:
        v0, s0, band_src = (vw[i] if i < len(vw) else None), (sd[i] if i < len(sd) else None), "1-min VWAP / sd"
    cvd, run, gaps = 0, [], 0
    for x in d[:i + 1]:
        gaps += x is None
        cvd += x or 0
        run.append(cvd)
    if gaps:
        missing.append(f"Dext delta missing on {gaps} of {i + 1} minutes (not counted)")
    hi_j = max(idx, key=lambda j: fhi[j] if fhi[j] is not None else -1e9)
    lo_j = min(idx, key=lambda j: flo[j] if flo[j] is not None else 1e9)
    ch = max(range(len(run)), key=lambda j: run[j]) if run else None
    cl = min(range(len(run)), key=lambda j: run[j]) if run else None
    ms = [x for x in fr.get("mstate") or () if x.get("t", "") <= t]
    legrow = next((r for r in reversed((fr.get("legs") or {}).get("rows") or ()) if r.get("t", "") <= t), None) or {}
    leg = legrow.get("leg") or {}
    now = {"time": t, "price_f": _r(fut[i]), "spot_s": _r(spot), "day_high_f": [_r(fhi[hi_j]), mins[hi_j]],
           "day_low_f": [_r(flo[lo_j]), mins[lo_j]], "vwap_f": _r(v0), "sigma": _r(s0, 1),
           "z_from_vwap": _r((fut[i] - v0) / s0, 2) if v0 and s0 else None, "bands_source": band_src,
           "bands_f": {k: _r(v0 + n * s0) for k, n in (("u3", 3), ("u2", 2), ("d2", -2), ("d3", -3))} if v0 and s0 else None,
           "state_word": ms[-1].get("word") if ms else None, "state_since": ms[-1].get("since") if ms else None,
           "state_why": ms[-1].get("why") if ms else None, "leg_word": legrow.get("word"),
           "leg": {k: leg.get(k) for k in ("dir", "origin", "origin_t", "extreme", "extreme_t", "pts", "sigma_max", "retrace",
                                           "quality")} if leg else None,
           "cvd_lots": _r(run[-1]) if run else None,
           "cvd_day_high": [_r(run[ch]), mins[ch]] if ch is not None else None,
           "cvd_day_low": [_r(run[cl]), mins[cl]] if cl is not None else None,
           "futures_oi_lots": _r(oi[i]) if i < len(oi) else None}
    lv = dict(cx.get("levels") or {})
    vp = cx.get("vp") or {}
    levels = {"prior_day_f": {k: _r(v) for k, v in lv.items()},
              "prior_day_profile_f": {"day": vp.get("day"), "poc": vp.get("poc"), "value_high": vp.get("vah"),
                                      "value_low": vp.get("val"), "thin_zones_lvn": _lvn_zones(vp.get("nodes"))} if vp else None}
    if not lv:
        missing.append("prior-day levels: could not check — " + str(cx.get("vp_why") or "none in this frame"))
    # the day in blocks: what price, flow, futures OI and the writers did in each
    bl = 30 if compact else 15                     # compact or 'tiny'
    blocks, m0 = [], M(mins[0])
    start = m0 - (m0 - 555) % bl
    for s in range(start, M(t) + 1, bl):
        js = [j for j in idx if s <= M(mins[j]) < s + bl]
        if not js:
            continue
        a, b = js[0], js[-1]
        prev = a - 1 if a > 0 else a
        dl = [d[j] for j in js if j < len(d)]
        dp = fut[b] - fut[prev]
        do = (oi[b] - oi[prev]) if b < len(oi) and oi[b] is not None and oi[prev] is not None else None
        ce, pe = _wchg(lad, mins[prev], mins[b], step, spot, 7)
        blocks.append({"t": HM(s), "o": _r(fut[a]), "h": _r(max(fhi[j] for j in js)), "l": _r(min(flo[j] for j in js)),
                       "c": _r(fut[b]),
                       "delta_lots": _r(sum(x for x in dl if x is not None)) if any(x is not None for x in dl) else None,
                       "cvd_end": _r(run[b]) if b < len(run) else None, "fut_oi_chg": _r(do),
                       "oi_word": _word(dp, do) if do is not None else None,
                       "calls_added_lakh": ce, "puts_added_lakh": pe,
                       "z_end": _r((fut[b] - vw[b]) / sd[b], 2) if b < len(vw) and vw[b] and b < len(sd) and sd[b] else None})
    # events: state changes, her plan's signals, her PUSHes (TapeMap's big-bar read), BADA PRINTs, FADE / RIDE
    ev, last = [], None
    for x in ms:
        if x.get("word") != last:
            ev.append({"t": x["t"], "kind": "state", "text": f"{x.get('word')} — {x.get('why') or ''}".strip(" —")})
            last = x.get("word")
    for x in ((fr.get("exec") or {}).get("marks") or ()):
        if str(x.get("t") or "") <= t:
            ev.append({"t": x["t"], "kind": "her plan signal", "text": f"{x.get('side')} · {x.get('label')}"})
    for x in fr.get("pushes") or ():
        if str(x.get("t") or "") <= t and not x.get("artifact"):
            ans = x.get("ans") if str(x.get("am") or "99:99") <= t else "not yet (its answer comes after this minute)"
            ev.append({"t": x["t"], "kind": "push", "text": f"{'buyers' if (x.get('dir') or 0) > 0 else 'sellers'} "
                       f"{abs(x.get('lots') or 0):,} lots (x{x.get('norm')} normal) at the {x.get('k')}s {x.get('side')} · "
                       f"answered: {ans}"})
    for x in cx.get("bada") or ():
        if str(x.get("time") or "") <= t:
            ev.append({"t": x["time"], "kind": "BADA PRINT", "text": f"{'buyer' if (x.get('side') or 0) > 0 else 'seller'} "
                       f"{x.get('lots'):,} lots at {x.get('p'):,.0f}f (one price)"})
    if decoder_log.late_note(cx, t):                 # late-start Task 5
        missing.append("BADA PRINT: " + decoder_log.late_note(cx, t))
    for x in cx.get("conf") or ():
        if str(x.get("t") or "") <= t:
            best = str(x.get("best") or "")
            late = re.search(r"(\d\d:\d\d)\s*$", best)          # its checks were read at a later minute: never shown early
            ev.append({"t": x["t"], "kind": x.get("setup"), "text": f"{x.get('side')} · "
                       + ("checks not complete yet" if late and late.group(1) > t else best or "no entry")})
    ev.sort(key=lambda e: e["t"])
    if compact:
        ev = ev[-12:]
    # the writers now, near the money, with their 15-minute change
    n = 2 if compact else 3
    W, W15 = _near(lad, t, step, spot, n), _near(lad, HM(M(t) - 15), step, spot, n)
    writers = None
    if W:
        def c15(sd_, k):
            return _r(W[sd_][k] - W15[sd_][k], 1) if W15 and k in W15[sd_] and k in W[sd_] else None
        writers = [{"strike_s": k, "calls_lakh": _r(W["ce"].get(k), 1), "calls_chg15": c15("ce", k),
                    "puts_lakh": _r(W["pe"].get(k), 1), "puts_chg15": c15("pe", k)}
                   for k in sorted(set(W["ce"]) | set(W["pe"]), reverse=True)]
    else:
        missing.append(f"option ladder: could not check — no chain row at {t}")
    ex = fr.get("exec") or {}
    plan = {"state": ex.get("state"), "line": ex.get("line")} if ex.get("ok") else None
    if not plan:
        missing.append("her plan: not on this frame (her plan runs on NIFTY's live / replay build)")
    prof = levels.get("prior_day_profile_f")
    if compact and prof:
        prof["thin_zones_lvn"] = prof["thin_zones_lvn"][:4]
    changes = _changes(fr, i)
    if compact == "phone":                       # A466: a 4B model on a phone reads ~400 tokens inside its 60 s first-word limit
        return {"upto": t, "price_f": now["price_f"], "vwap_f": now["vwap_f"], "z": now["z_from_vwap"],
                "state": now["state_word"], "cvd": now["cvd_lots"], "cvd_low": now["cvd_day_low"], "cvd_high": now["cvd_day_high"],
                "day_low_f": now["day_low_f"], "day_high_f": now["day_high_f"],
                "last_blocks_30min": [{k: x[k] for k in ("t", "c", "delta_lots", "oi_word", "calls_added_lakh", "puts_added_lakh")}
                                      for x in blocks[-3:]],
                "last_events": [f"{e['t']} {e['kind']}: {e['text'][:70]}" for e in ev[-3:]],
                "writers_atm": (writers or [None] * 3)[len(writers or []) // 2] if writers else None, "changes": changes}
    if compact == "tiny":                        # A464: her phone's local model -- ~500 tokens, the last 2 hours only
        keep = ("price_f", "vwap_f", "sigma", "z_from_vwap", "bands_f", "day_high_f", "day_low_f", "state_word", "leg_word",
                "cvd_lots", "cvd_day_high", "cvd_day_low")
        return {"ok": True, "idx": fr.get("idx"), "upto": t, "now": {k: now[k] for k in keep},
                "prior_day_f": levels["prior_day_f"], "blocks_30min_last2h": blocks[-4:], "events_last6": ev[-6:],
                "writers_now_atm": (writers or [])[1:-1] or writers, "missing": missing, "changes": changes,
                "note": "null = unknown, never zero; calls added = capping (bearish), puts added = defending (bullish)"}
    return {"ok": True, "idx": fr.get("idx"), "day": fr.get("day"), "upto": t,
            "units": {k: UNITS[k] for k in ("f", "s", "null", "writers")} if compact else UNITS,
            "now": now, "levels": levels, f"blocks_{bl}min": blocks, "events": ev, "writers_now_near_atm": writers,
            "changes": changes,
            "her_plan": plan, "missing": missing}


if __name__ == "__main__":
    import json
    import sys

    import jarvis
    dd, up = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("2026-11-18", "13:20")
    f = jarvis.build(dd, "NIFTY", M(up) + 1)
    full, small = day(f, up), day(f, up, compact=True)
    assert full["ok"] and full["upto"] == up and all(b["t"] <= up for b in full["blocks_15min"])
    assert all(e["t"] <= up for e in full["events"]), "no look-ahead"
    late = [e for e in full["events"] for m_ in re.findall(r"\d\d:\d\d", e["text"]) if m_ > up]
    assert not late, f"look-ahead in an event's text: {late}"
    print(json.dumps(small, ensure_ascii=False, indent=1))
    print(f"\nfull {len(json.dumps(full)):,} chars · compact {len(json.dumps(small)):,} chars (~{len(json.dumps(small)) // 4:,} tokens)")


# ---- A469 THE STORY (her "can jarvis make this story himself when i ask"): the day as chapters, written by code ---------------

def _lv_name(lv, vp):
    out = [(k, float(v)) for k, v in (lv or {}).items() if isinstance(v, (int, float))]
    if vp:
        out += [(n, float(vp[k])) for n, k in (("yesterday's value high", "vah"), ("yesterday's value low", "val"),
                                                ("yesterday's POC", "poc")) if isinstance(vp.get(k), (int, float))]
    return out


def _wr_line(pts, ce, pe):
    """Her writers read for one chapter: who covered, who wrote, and whether that backed the move."""
    if ce is None or pe is None:
        return "writers not read (no chain in this stretch)"
    bits = [f"calls {'covered' if ce < 0 else 'written'} {ce:+.0f}L", f"puts {'covered' if pe < 0 else 'written'} {pe:+.0f}L"]
    lean = pe - ce                                   # puts written minus calls written: >0 = positioned for up
    if not pts or not lean:
        return ", ".join(bits)
    return ", ".join(bits) + (" → writers backed the move" if (lean > 0) == (pts > 0) else " → writers leaned against the move")


def story(fr, upto=None):
    """The day up to `upto` as CHAPTERS: one per leg between TapeMap's confirmed swings (a swing is used only once its `known`
    minute has passed -- no look-ahead), then the leg running now. Each chapter: price from -> to, Dext delta and CVD, futures
    OI and its word, call / put writers near ATM, the levels it crossed or tested, VWAP touched or not, the BADA PRINTs and
    pushes inside it, and one plain sentence by her rules. A header line for the open and the day. Every number TapeMap's;
    the sentence is composition, never a new threshold. -> {ok, upto, header, chapters, lines}."""
    if not (fr or {}).get("ok") or not fr.get("mins"):
        return {"ok": False, "why": (fr or {}).get("why") or "could not check — no frame"}
    mins = fr["mins"]
    upto = upto or mins[-1]
    idx = [j for j, t in enumerate(mins) if t <= upto]
    if not idx:
        return {"ok": False, "why": f"could not check — no minute at or before {upto}"}
    i = idx[-1]
    t = mins[i]
    fut, fhi, flo = fr["fut"], fr.get("fhi") or fr["fut"], fr.get("flo") or fr["fut"]
    d, oi, vw, lad = fr.get("delta") or [], fr.get("oi") or [], fr.get("vwap") or [], fr.get("ladder") or {}
    step, spot = fr.get("step") or 50, (fr.get("spot") or [None] * (i + 1))[i]
    cx = fr.get("ctx") or {}
    levels = _lv_name(cx.get("levels"), cx.get("vp"))
    pos = {m: j for j, m in enumerate(mins)}
    piv = [p for p in fr.get("pivots") or () if str(p.get("known") or "99:99") <= t and p.get("t") in pos]
    cuts = sorted({0} | {pos[p["t"]] for p in piv if pos[p["t"]] <= i} | {i})
    # A469: a pullback INSIDE a leg bigger than the leg's own last confirmed pullback is a chapter of its own (her "is it a
    # top?" moments: 19 Nov 12:37) -- structure, not a clock or a fraction. Peak -> trough inside the leg, said as a test.
    extra, last_pb, xlab = set(), None, {}
    for k in range(len(cuts) - 1):
        a, b = cuts[k], cuts[k + 1]
        up = fut[b] >= fut[a]
        if b - a >= 6 and last_pb:
            best, pk, tr, bp = 0.0, None, None, None
            for j in range(a, b + 1):                 # deepest counter-move inside: from the running extreme to the turn
                if pk is None or (fhi[j] > fhi[pk] if up else flo[j] < flo[pk]):
                    pk = j
                dd = (fhi[pk] - flo[j]) if up else (fhi[j] - flo[pk])
                if dd > best and j > pk:
                    best, tr, bp = dd, j, pk
            if tr is not None and best > last_pb and a < bp < tr < b:
                extra |= {bp, tr}
                xlab[bp], xlab[tr] = ("test of the high", "pullback low") if up else ("test of the low", "bounce high")
        last_pb = abs(fut[b] - fut[a]) if b > a else last_pb
    cuts = sorted(set(cuts) | extra)
    run, c = [], 0
    for x in d[:i + 1]:
        c += x or 0
        run.append(c)
    ev = [(x["time"], f"BADA {'buyer' if (x.get('side') or 0) > 0 else 'seller'} {x.get('lots'):,} lots at {x.get('p'):,.0f}f")
          for x in cx.get("bada") or () if str(x.get("time") or "") <= t]
    ev += [(x["t"], f"{'buy' if (x.get('dir') or 0) > 0 else 'sell'} push {abs(x.get('lots') or 0):,} lots at the {x.get('k')}s "
                    f"{x.get('side')} ({'answered ' + str(x.get('ans')) if str(x.get('am') or '99:99') <= t else 'answer not in yet'})")
           for x in fr.get("pushes") or () if str(x.get("t") or "") <= t and not x.get("artifact") and x.get("k")]
    chapters, lines = [], []
    lab = {**xlab, **{pos[p["t"]]: p.get("lab") for p in piv}}
    for k in range(len(cuts) - 1):
        a, b = cuts[k], cuts[k + 1]
        if b <= a:
            continue
        pts = fut[b] - fut[a]
        dl = [x for x in d[a + 1:b + 1] if x is not None]
        miss = (b - a) - len(dl)
        do = (oi[b] - oi[a]) if b < len(oi) and a < len(oi) and oi[a] is not None and oi[b] is not None else None
        ce, pe = _wchg(lad, mins[a], mins[b], step, spot, 7)
        hi, lo = max(fhi[a:b + 1]), min(flo[a:b + 1])
        crossed = [f"{n} {v:,.0f}f" for n, v in levels if (fut[a] - v) * (fut[b] - v) < 0]
        tested = [f"{n} {v:,.0f}f" for n, v in levels if lo <= v <= hi and f"{n} {v:,.0f}f" not in crossed]
        touched = any(j < len(vw) and vw[j] and flo[j] <= vw[j] <= fhi[j] for j in range(a + 1, b + 1))
        inside = [f"{tm} {txt}" for tm, txt in sorted(ev) if mins[a] < tm <= mins[b]]
        now = b == i and b not in lab
        ch = {"from_t": mins[a], "to_t": mins[b], "now": now, "end_swing": lab.get(b), "from_f": _r(fut[a]), "to_f": _r(fut[b]),
              "pts": _r(pts), "high_f": _r(hi), "low_f": _r(lo), "delta_lots": _r(sum(dl)) if dl else None,
              "dext_missing_min": miss, "cvd_end": _r(run[b]), "fut_oi_chg": _r(do),
              "oi_word": _word(pts, do) if do is not None else None, "calls_added_lakh": ce, "puts_added_lakh": pe,
              "vwap_touched": touched, "crossed": crossed, "tested": tested[:3], "events": inside[-4:]}
        who = "buyers" if pts > 0 else "sellers"
        flow = (f"{who} pushed {ch['delta_lots']:+,} lots" if dl and (sum(dl) > 0) == (pts > 0) else
                f"price {'rose' if pts > 0 else 'fell'} while delta was {ch['delta_lots']:+,} lots (the push was not the flow)" if dl
                else "order flow not read (Dext missing)")
        ln = (f"{mins[a]}–{mins[b]}{' (now)' if now else ' → ' + str(lab.get(b) or '')} · {ch['from_f']:,}f → {ch['to_f']:,}f "
              f"({ch['pts']:+}) · {flow}" + (f" (Dext missing {miss} min)" if dl and miss > 2 else "")
              + (f" · futures OI {ch['oi_word']} ({ch['fut_oi_chg']:+,})" if do is not None else "")
              + f" · {_wr_line(pts, ce, pe)}"
              + (f" · crossed {', '.join(crossed)}" if crossed else "") + (f" · tested {', '.join(tested[:2])}" if tested else "")
              + (" · VWAP touched" if touched else "") + (f" · {'; '.join(inside[-3:])}" if inside else ""))
        ch["line"] = ln
        chapters.append(ch)
        lines.append(ln)
    vt = max((j for j in idx if j < len(vw) and vw[j] and flo[j] <= vw[j] <= fhi[j]), default=None)
    hi_j, lo_j = max(idx, key=lambda j: fhi[j]), min(idx, key=lambda j: flo[j])
    ms = [x for x in fr.get("mstate") or () if x.get("t", "") <= t]
    header = [f"{fr.get('idx')} {fr.get('day')} up to {t} · open {fut[0]:,.0f}f · now {fut[i]:,.0f}f · range "
              f"{flo[lo_j]:,.0f}f ({mins[lo_j]}) – {fhi[hi_j]:,.0f}f ({mins[hi_j]})",
              f"VWAP {vw[i]:,.0f}f, last touched {mins[vt] if vt is not None else 'never'}"
              + (f" ({M(t) - M(mins[vt])} min ago)" if vt is not None else "")
              + f" · CVD {run[i]:+,} (day high {max(run):+,}, low {min(run):+,})"
              + (f" · TapeMap's word now: {ms[-1].get('word')}" if ms else "")]
    return {"ok": True, "idx": fr.get("idx"), "day": fr.get("day"), "upto": t, "header": header, "chapters": chapters,
            "lines": header + lines}


# ---- A471 THE READING SHEET (her "we have 4-5 pieces … who stopped writing who is back … just reading these pieces together
# and telling a story … modify our tape to give info clearly"): each piece ONE clear state + what changed, then the pieces put
# together by her first principles. Every state is read from TapeMap's own fields (Sides ADD / FLAT / COV, the OI word, the
# swings, her bands, her setup rows, the leg word); the composing sentences are display only, [I], never a signal or a gate.

def _sides_seq(fr, t, n=6):
    return [x for x in fr.get("sides") or () if str(x.get("t") or "") <= t][-n:]


def _wstate(seq, k):
    """One writer side over the last slots (Sides' ADD / FLAT / COV) -> (state now, what changed)."""
    s = [x.get(k) for x in seq if x.get(k)]
    if not s:
        return None, "not read"
    now, before = s[-1], s[:-1]
    was_add = "ADD" in before[-3:]
    if now == "ADD" and before and before[-1] != "ADD":
        return "BACK", f"writing again ({' → '.join(s[-4:])})"
    if now != "ADD" and was_add:
        return ("COVERING" if now == "COV" else "STOPPED"), f"{'covering' if now == 'COV' else 'stopped'} after writing ({' → '.join(s[-4:])})"
    return {"ADD": "WRITING", "COV": "COVERING", "FLAT": "QUIET"}.get(now, now), " → ".join(s[-4:])


def sheet(fr, upto=None):
    """-> {ok, upto, pieces: {price, flow, futures_oi, writers, levels, setup}, read: [sentences]} at `upto`."""
    if not (fr or {}).get("ok") or not fr.get("mins"):
        return {"ok": False, "why": (fr or {}).get("why") or "could not check — no frame"}
    mins = fr["mins"]
    idx = [j for j, t in enumerate(mins) if t <= (upto or mins[-1])]
    if len(idx) < 16:
        return {"ok": False, "why": "could not check — under 15 minutes of the day"}
    i = idx[-1]
    t = mins[i]
    fut, fhi, flo = fr["fut"], fr.get("fhi") or fr["fut"], fr.get("flo") or fr["fut"]
    d, oi, vw = fr.get("delta") or [], fr.get("oi") or [], fr.get("vwap") or []
    cx = fr.get("ctx") or {}
    # 1 PRICE vs her bands
    b3 = [b for b in ((fr.get("exec") or {}).get("b3") or ()) if b[0] <= t]
    v0, s0 = (b3[-1][1], b3[-1][2]) if b3 and b3[-1][2] else (vw[i] if i < len(vw) else None, (fr.get("sd") or [None] * (i + 1))[i])
    z = (fut[i] - v0) / s0 if v0 and s0 else None
    zone = (None if z is None else "above u3" if z > 3 else "u2–u3 (her sell zone)" if z >= 2 else "between VWAP and u2" if z > 0
            else "between d2 and VWAP" if z > -2 else "d2–d3 (her buy zone)" if z >= -3 else "below d3")
    j30 = max(0, i - 30)
    slope = None if i >= len(vw) or not vw[j30] else ("rising" if vw[i] > vw[j30] else "falling" if vw[i] < vw[j30] else "flat")
    vt = max((j for j in idx if j < len(vw) and vw[j] and flo[j] <= vw[j] <= fhi[j]), default=None)
    piv = [p for p in fr.get("pivots") or () if str(p.get("known") or "99:99") <= t][-3:]
    price = {"state": f"{fut[i]:,.0f}f · {zone}" + (f" ({z:+.1f}σ)" if z is not None else ""),
             "vwap": f"VWAP {v0:,.0f}f {slope or ''}" + (f" · last touched {mins[vt]} ({int(t[:2]) * 60 + int(t[3:]) - int(mins[vt][:2]) * 60 - int(mins[vt][3:])} min ago)"
                                                          if vt is not None else " · not touched today") if v0 else "VWAP not read",
             "structure": " → ".join(f"{p['lab']} {p['px']:,.0f}f {p['t']}" for p in piv) or "no confirmed swing yet"}
    # 2 ORDER FLOW: who pushed in the last 15 min, did price follow, CVD vs its day extremes
    dl = [x for x in d[i - 14:i + 1] if x is not None]
    run, c = [], 0
    for x in d[:i + 1]:
        c += x or 0
        run.append(c)
    dp = fut[i] - fut[i - 15]
    sums = [sum(x for x in d[k - 14:k + 1] if x is not None) for k in range(14, i + 1, 15)]
    typ = sorted(abs(x) for x in sums)[len(sums) // 2] if sums else 0       # today's median 15-min |delta| so far
    if dl and abs(sum(dl)) < typ:
        dl = []
        quiet = True
    else:
        quiet = False
    # A478: "followed" = moved WITH the push AND paid at least today's typical points per lot (median over today's 15-min
    # windows of |price move| / |delta|); -536 lots for -2 pts (20 Nov 13:04) is absorbed, not followed
    pay = sorted(abs(fut[k] - fut[k - 15]) / abs(s) for k, s in zip(range(14, i + 1, 15), sums) if k >= 15 and s)
    typ_pay = pay[len(pay) // 2] if pay else None
    if dl:
        sd_ = sum(dl)
        follow = bool(dp) and (sd_ > 0) == (dp > 0) and (typ_pay is None or abs(dp) / abs(sd_) >= typ_pay)
        flow = {"state": f"{'buyers' if sd_ > 0 else 'sellers'} pushed {sd_:+,.0f} lots in 15 min · price {dp:+.0f} · "
                         + ("price FOLLOWED" if follow else "price did NOT follow (absorbed)") + f" · today's typical {typ:,.0f}",
                "follow": follow, "side": 1 if sd_ > 0 else -1,
                "cvd": f"CVD {run[i]:+,} · day high {max(run):+,} · day low {min(run):+,}"
                       + (" · at its day high" if run[i] == max(run) else " · at its day low" if run[i] == min(run) else "")}
    else:
        flow = {"state": (f"no real push (15-min flow under today's typical {typ:,.0f} lots)" if quiet
                          else "not read (Dext missing in the last 15 min)"), "follow": None, "side": 0,
                "cvd": f"CVD {run[i]:+,} · day high {max(run):+,} · day low {min(run):+,}" if quiet else None}
    # 3 FUTURES OI: who is entering / leaving, and did it change
    def ow(a, b):
        if b >= len(oi) or oi[a] is None or oi[b] is None or oi[b] == oi[a] or fut[b] == fut[a]:
            return None
        return _word(fut[b] - fut[a], oi[b] - oi[a])
    w0, w1 = ow(i - 30, i - 15), ow(i - 15, i)
    fo = {"state": (f"{w0} → {w1}" if w0 and w1 and w0 != w1 else w1 or "no clear story") + (" (CHANGED)" if w0 and w1 and w0 != w1 else ""),
          "now": w1}
    # 4 WRITERS (Sides): who is writing, who stopped, who is back
    seq = _sides_seq(fr, t)
    cs, cw = _wstate(seq, "c")
    ps, pw = _wstate(seq, "p")
    wr = {"calls": f"{cs or '?'}: {cw}", "puts": f"{ps or '?'}: {pw}", "c": cs, "p": ps,
          "sides_word": (seq[-1].get("word") if seq else None)}
    # 5 LEVELS: what price is at, nearest above / below
    lv = [(n, float(v)) for n, v in _lv_name(cx.get("levels"), cx.get("vp"))]
    zones = []
    for zt in _lvn_zones((cx.get("vp") or {}).get("nodes")):
        a_, b_ = zt.replace("f", "").split("-")
        zones.append((float(a_.replace(",", "")), float(b_.replace(",", ""))))
    inside = [f"{a_:,.0f}–{b_:,.0f}f" for a_, b_ in zones if a_ <= fut[i] <= b_]
    above = min(((v - fut[i], n) for n, v in lv if v > fut[i]), default=None)
    below = min(((fut[i] - v, n) for n, v in lv if v < fut[i]), default=None)
    levels = {"state": ("inside yesterday's thin zone " + inside[0] if inside else "not inside a thin zone")
              + (f" · above: {above[1]} +{above[0]:.0f}" if above else "") + (f" · below: {below[1]} −{below[0]:.0f}" if below else "")}
    # 6 HER SETUP + TapeMap's own signs (top / bottom forming)
    legrow = next((r for r in reversed((fr.get("legs") or {}).get("rows") or ()) if r.get("t", "") <= t), None) or {}
    hs = [x for x in (fr.get("call") or {}).get("her_setup") or () if True][-2:]
    ex = fr.get("exec") or {}
    setup = {"state": f"TapeMap leg word: {legrow.get('word') or '?'}" + (f" · plan: {ex.get('state')}" if ex.get("ok") else "")
             + (f" · zone: {zone}" if zone and ("zone" in zone) else ""), "her_rows": hs}
    # PUT TOGETHER by her first principles (composition, display only): the move is the LEG, the writers decide
    leg = legrow.get("leg") or {}
    D = leg.get("dir") or (1 if piv and piv[-1].get("kind") == "L" else -1 if piv and piv[-1].get("kind") == "H" else 0)
    move = "up" if D > 0 else "down" if D < 0 else "sideways"
    defend, other = ("p", "c") if D > 0 else ("c", "p")      # writers defending this move / capping against it
    dname, oname = ("put", "call") if D > 0 else ("call", "put")
    st = {"c": cs, "p": ps}
    read = [f"The move is the {move}-leg" + (f" from {leg.get('origin_t')} ({leg.get('pts')} pts)" if leg.get("origin_t") else "") + "."]
    against_push = flow["side"] == -D if D else False
    if flow["follow"] is False and against_push:
        read.append("A push against the leg is NOT moving price: it is being absorbed — the leg's side is defending.")
    elif flow["follow"] is False:
        read.append("A push WITH the leg is NOT moving price: someone is absorbing it — the leg is meeting supply / demand.")
    elif flow["follow"] and against_push:
        read.append("A push against the leg IS moving price: the other side is taking control for now.")
    elif flow["follow"]:
        read.append("The leg's side is pushing and price is following.")
    stopped, back = st[defend] in ("STOPPED", "COVERING"), st[other] in ("BACK", "WRITING")
    if D and stopped and back:
        read.append(f"Writers: {dname} writers (defending the {move}-leg) have {'stopped' if st[defend] == 'STOPPED' else 'started covering'} and {oname} writers are "
                    f"{'back' if st[other] == 'BACK' else 'writing'} — the writers are TURNING against the leg.")
    elif D and stopped:
        read.append(f"Writers: {dname} writers (defending the {move}-leg) have {'stopped' if st[defend] == 'STOPPED' else 'started covering'}; {oname} writers are not back "
                    f"yet — FIRST SIGN only.")
    elif D and st[defend] in ("WRITING", "BACK"):
        read.append(f"Writers: {dname} writers still defend the {move}-leg" + (f" and {oname} writers are writing too (box)"
                    if st[other] in ("WRITING", "BACK") else "") + ".")
    unwinding = fo["now"] == ("long unwinding" if D > 0 else "short covering" if D < 0 else None)
    if fo["now"]:
        read.append(f"Futures OI: {fo['now']}" + (" — the leg's positions are closing." if unwinding else
                    " — new positions." if fo["now"] in ("fresh longs", "fresh shorts") else "."))
    absorbed_with = flow["follow"] is False and not against_push and D
    if D and stopped and back and (absorbed_with or unwinding):
        verdict = f"TURN FORMING against the {move}-leg (writers turning + {'push absorbed' if absorbed_with else 'positions closing'})."
    elif D and stopped and back:
        verdict = f"The writers are turning against the {move}-leg — watch price: a turn needs the push to fail too."
    elif D and stopped:
        verdict = f"First sign against the {move}-leg (defending writers stopped) — not a turn yet."
    elif D and st[defend] in ("WRITING", "BACK") and flow["follow"] is False:
        verdict = f"PAUSE, not a turn: absorbed, but the writers still defend the {move}-leg."
    elif D and st[defend] in ("WRITING", "BACK") and flow["follow"] and not against_push:
        verdict = f"The {move}-leg is real: pushing, following, writers defending."
    else:
        verdict = "Mixed: the pieces do not line up — wait."
    read.append("VERDICT: " + verdict)
    cond = {"dir": D,                                # A502: the verdict's three inputs, for dayread (the lines do not change)
            "stopped": None if not D or st[defend] is None else stopped,
            "back": None if not D or st[other] is None else back,
            "against_followed": None if not D or flow["state"].startswith("not read") else bool(against_push and flow["follow"])}
    return {"ok": True, "idx": fr.get("idx"), "day": fr.get("day"), "upto": t,
            "pieces": {"price": price, "flow": flow, "futures_oi": fo, "writers": wr, "levels": levels, "setup": setup},
            "read": read or ["Mixed: the pieces do not line up — wait."], "cond": cond}


def sheet_lines(sh):
    if not sh.get("ok"):
        return [str(sh.get("why"))]
    p = sh["pieces"]
    return ([f"READING SHEET {sh['idx']} {sh['upto']}",
             f"PRICE    {p['price']['state']} · {p['price']['vwap']} · swings {p['price']['structure']}",
             f"FLOW     {p['flow']['state']}" + (f" · {p['flow']['cvd']}" if p['flow'].get('cvd') else ""),
             f"FUT OI   {p['futures_oi']['state']}",
             f"WRITERS  calls {p['writers']['calls']} · puts {p['writers']['puts']}" + (f" · Sides: {p['writers']['sides_word']}" if p['writers'].get('sides_word') else ""),
             f"LEVELS   {p['levels']['state']}",
             f"SETUP    {p['setup']['state']}" + (f" · {p['setup']['her_rows'][-1]}" if p['setup']['her_rows'] else "")]
            + ["READ     " + " ".join(sh["read"])])


# ---- THE STORY READ (spec docs/superpowers/specs/2026-11-20-story-read-design.md, approved 20 Nov) -------------------
# Her order (method doc §3): where is price (the MAP) -> who is pushing (the ENGINE, at the map's levels) -> the CLOCK.
# It says what each signal is FOR and skips only when map, structure, a fed push and no absorption all agree (§3).

def _closes3(fr, i):
    """Her 3-min bar closes up to minute i: [(t, close)] at the minutes where (M - 09:15) % 3 == 2."""
    return [(t, fr["fut"][j]) for j, t in enumerate(fr["mins"][:i + 1])
            if (M(t) - 555) % 3 == 2 and fr["fut"][j] is not None]


def _accept(closes, hi, lo):
    """Her 3-min closes against [lo, hi] -> (status, side, since). ACCEPTED: every close since the break stayed outside on
    `side`; REJECTED: a close came back inside after being outside (`side` = the side it came back from); INSIDE: never out."""
    st, side, since, out = "INSIDE", 0, None, False
    for t, c in closes:
        s = 1 if c > hi else -1 if c < lo else 0
        if s and (not out or s != side):
            out, side, since, st = True, s, t, "ACCEPTED"
        elif not s and out:
            out, since, st = False, t, "REJECTED"
    return st, side, since


def map_at(fr, i):
    """THE MAP at minute i (spec §1): yesterday's value, the open, acceptance on her 3-min closes, the first 15, the next
    level in the move's way and the way there, the day's range vs ADR, the band width -> the expectation. Causal."""
    mins, fut = fr["mins"], fr["fut"]
    fhi, flo = fr.get("fhi") or fut, fr.get("flo") or fut
    cx = fr.get("ctx") or {}
    vp, miss = cx.get("vp") or {}, []
    c3 = _closes3(fr, i)
    vah, val = vp.get("vah"), vp.get("val")
    op = next((x for x in fut[:i + 1] if x is not None), None)
    if isinstance(vah, (int, float)) and isinstance(val, (int, float)):
        st, sd_, since = _accept(c3, vah, val)
        where = None if op is None else "above" if op > vah else "below" if op < val else "inside"
    else:
        st, sd_, since, where = None, 0, None, None
        miss.append("yesterday's value area: could not check — no profile for yesterday")
    j15 = [j for j, x in enumerate(mins[:i + 1]) if x < "09:30"]
    if len(j15) >= 10:
        h15, l15 = [fhi[j] for j in j15 if fhi[j] is not None], [flo[j] for j in j15 if flo[j] is not None]
    else:
        h15 = l15 = []
    if h15 and l15:
        hi15, lo15 = max(h15), min(l15)
        s15 = _accept([c for c in c3 if c[0] >= "09:30"], hi15, lo15)
    else:
        hi15 = lo15 = None
        s15 = (None, 0, None)
        miss.append("first 15: could not check — under 10 minutes of 09:15–09:29 with prices")
    ms = fr.get("mstate") or []
    row = ms[i] if len(ms) == len(mins) else {}
    D = (row.get("dir") if row.get("conf") else 0) or (sd_ if st == "ACCEPTED" else 0) or (s15[1] if s15[0] == "ACCEPTED" else 0)
    hs, ls = [x for x in fhi[:i + 1] if x is not None], [x for x in flo[:i + 1] if x is not None]
    hiD, loD = (max(hs), min(ls)) if hs and ls else (None, None)
    if hiD is None:
        miss.append("day's range, levels reached, next level: could not check — no price yet")
    lv = _lv_name(cx.get("levels"), vp)
    agree = D != 0 and ((st == "ACCEPTED" and sd_ == D) or (s15[0] == "ACCEPTED" and s15[1] == D))
    if hiD is None or not agree:
        ahead = []
    elif D > 0:
        ahead = sorted((v, n) for n, v in lv if v > hiD)
    elif D < 0:
        ahead = sorted(((v, n) for n, v in lv if v < loD), reverse=True)
    else:
        ahead = []
    nxt = ahead[0] if ahead else None
    way = None
    px = next((x for x in reversed(fut[:i + 1]) if x is not None), None)
    if nxt and px is None:
        miss.append("way to the next level: could not check — no price yet")
    elif nxt:
        a_, b_ = sorted((px, nxt[0]))
        hvn = [x["p"] for x in vp.get("nodes") or () if x.get("kind") == "HVN" and a_ < x["p"] < b_]
        thin = any(float(z.split("-")[0].replace(",", "")) < b_ and float(z.split("-")[1].rstrip("f").replace(",", "")) > a_
                   for z in _lvn_zones(vp.get("nodes")))
        way = f"an HVN at {hvn[0]:,.0f}f (slow)" if hvn else "thin air (LVN)" if thin else "no node"
    reached = [] if hiD is None else [n for n, v in lv if loD <= v <= hiD]
    adr = fr.get("adr")
    if adr is None:
        try:
            import execute
            adr = execute.adr_of(fr.get("day"))
            if adr is None:
                miss.append("ADR: could not check — no prior sessions")
        except Exception as e:                       # noqa: BLE001 -- display only; said, never zero
            miss.append(f"ADR: could not check — {type(e).__name__}")
    band = (row.get("vol") or {}).get("word") or None
    if band is None:
        miss.append("band width vs recent days: could not check — no market-state row")
    arrow = {1: "▲", -1: "▼"}.get(D, "")
    if st == "INSIDE" and s15[0] != "ACCEPTED":
        expect = f"rotation inside value {val:,.0f}–{vah:,.0f}f"
    elif agree:
        expect = f"a trend {arrow} to {nxt[1]} {nxt[0]:,.0f}f" if nxt else f"a trend {arrow}, no level left ahead"
    elif st == "REJECTED":
        expect = f"a move to value's other edge {(val if sd_ > 0 else vah):,.0f}f"
    else:
        expect = "no expectation yet"
    return {"open": {"px": op, "where": where}, "value": {"vah": vah, "val": val, "poc": vp.get("poc")},
            "accept": {"status": st, "side": sd_, "since": since},
            "first15": {"hi": hi15, "lo": lo15, "status": s15[0], "side": s15[1], "since": s15[2]},
            "move": D, "next": nxt, "way": way, "reached": reached, "range": None if hiD is None else round(hiD - loD),
            "adr": None if adr is None else round(adr, 1), "band": band, "expect": expect, "missing": miss}

# ---- A472 THE DAY'S MEMORY (her "they should see the market from 09:15, how it behaved, where we are standing … as data
# changes remember what happened and what's happening"): the story (chapters) + a journal (the sheet's verdict every 30
# minutes, each read only with what was known then) + the sheet now. Every line code's; a model only reasons over it.

WARN = ("turning against", "TURN FORMING", "First sign against")


def journal(fr, upto=None, every=30):
    """The sheet's read every `every` minutes up to `upto` (each with only what was known then), and for every WARNING
    against the leg, WHAT HAPPENED AFTER it up to `upto` (the past only -- written by code because a small model will not
    compare prices across lines). -> (lines, note)."""
    mins = (fr or {}).get("mins") or []
    if not mins:
        return [], None
    upto = upto or mins[-1]
    fut, fhi, flo = fr["fut"], fr.get("fhi") or fr["fut"], fr.get("flo") or fr["fut"]
    iu = max(j for j, t in enumerate(mins) if t <= upto)
    rows, last = [], None
    for m in range(9 * 60 + 45, M(upto) + 1, every):
        t = HM(m)
        if t not in mins:
            continue
        sh = sheet(fr, t)
        if not sh.get("ok"):
            continue
        j = mins.index(t)
        v = sh["read"][-1].replace("VERDICT: ", "")
        legd = ((next((r for r in reversed((fr.get("legs") or {}).get("rows") or ()) if r.get("t", "") <= t), None) or {})
                .get("leg") or {}).get("dir") or 0
        w = sh["pieces"]["writers"]
        warn = bool(any(x in v for x in WARN) and legd)
        after, went = None, None
        if warn and j < iu:                       # what the leg did after the warning, up to now (the past only)
            ext = max(fhi[j + 1:iu + 1]) if legd > 0 else min(flo[j + 1:iu + 1])
            went = (ext > fhi[j]) if legd > 0 else (ext < flo[j])
            after = (f"FALSE ALARM: the leg went on to a new {'high' if legd > 0 else 'low'} {ext:,.0f}f" if went else
                     f"CORRECT WARNING: no new {'high' if legd > 0 else 'low'} since")
        rows.append({"t": t, "px": fut[j], "v": v, "same": v == last, "c": w["c"], "p": w["p"],
                     "oi": sh["pieces"]["futures_oi"]["now"], "warn": warn, "after": after, "went": went})
        last = v
    lines = [f"{r['t']} {r['px']:,.0f}f · calls {r['c'] or '?'} / puts {r['p'] or '?'} · fut OI {r['oi'] or '-'} · "
             + ("(same read)" if r["same"] and not r["warn"] else r["v"]) + (f" → {r['after']}" if r["after"] else "") for r in rows]
    past = [r for r in rows if r["warn"] and r["went"] is not None]
    note = None
    if past:
        failed = [r["t"] for r in past if r["went"]]
        held = [r["t"] for r in past if not r["went"]]
        note = (f"MEMORY: {len(past)} earlier warning(s) against today's leg: {len(failed)} FALSE ALARM(S)"
                + (f" ({', '.join(failed)})" if failed else "") + f", {len(held)} CORRECT" + (f" ({', '.join(held)})" if held else "")
                + (" -- so a warning now needs MORE proof than usual (writers staying flipped AND the push failing)."
                   if failed and len(failed) >= len(held) else " -- earlier warnings have been right today: take this one seriously."))
    return lines, note


def memory(fr, upto=None):
    """-> one text: STORY since 09:15, JOURNAL every 30 min (each warning with what happened after it) + the MEMORY note,
    NOW (the sheet). Sized for an 8k model (~1.5-2k tokens)."""
    st, sh = story(fr, upto), sheet(fr, upto)
    if not st.get("ok") or not sh.get("ok"):
        return None
    ch = [ln.split(" · VWAP touched")[0][:230] for ln in st["lines"][2:]]
    jl, note = journal(fr, upto)
    NL = chr(10)
    lines = sheet_lines(sh)[1:]
    if note and "FALSE ALARM" in note and lines and lines[-1].startswith("READ") and any(x in lines[-1] for x in WARN):
        if "needs MORE proof" in note:                # A472: the day's memory said beside the read (information, not a switch:
            lines[-1] += (" · MEMORY: earlier warnings against this leg today were FALSE ALARMS -- this one needs the push to "   # it rescued 19 Nov
                          "fail AND the writers to stay flipped before it is a turn.")                                           # 12:50, misled 18 Nov 13:20)
    return ("STORY SINCE 09:15 (one line per leg)" + NL + NL.join(st["lines"][:2] + ch)
            + NL + NL + "JOURNAL (the reading every 30 min, each with what was known then; a warning shows what happened after it)"
            + NL + NL.join(jl) + (NL + note if note else "")
            + NL + NL + "NOW" + NL + NL.join(lines))


KNOBS = ("structure", "push", "paid", "writers", "fut_oi", "oi_flow", "big_prints", "pushes", "indices")
_UPW = ("fresh longs", "short covering")


def _sg(x):
    return 1 if x > 0 else -1 if x < 0 else 0


def skip_rule(S, D, map_out, next_reached, k):
    """The OBVIOUS SKIP (spec §3): a fade (S = -1 SELL / +1 BUY) against the move D is skipped only when ALL hold -> (skip, legs)."""
    rest = KNOBS[3:]
    legs = {"map": bool(D) and S == -D and map_out and not next_reached,
            "structure": bool(D) and k.get("structure") == D,
            "push": bool(D) and k.get("push") == D,
            "paid": bool(D) and k.get("paid") != -D,
            "rest": bool(D) and sum(k.get(n) == D for n in rest) > sum(k.get(n) == -D for n in rest)}
    return all(legs.values()), legs


def read_at(fr, upto=None, side=None):
    """THE STORY READ at `upto` (spec): the map, the nine knobs (▲ +1 / ▼ -1 / even 0 / None = could not check), the lean
    count, the clock, what the signal `side` ("SELL" / "BUY" / None) is FOR, and the obvious skip. Pure but `execute.adr_of`
    when fr["adr"] is not set; causal: minutes <= upto only."""
    sh = sheet(fr, upto)
    if not sh.get("ok"):
        return {"ok": False, "why": sh.get("why"), "upto": upto}
    mins, t = fr["mins"], sh["upto"]
    i = mins.index(t)
    m, miss = map_at(fr, i), []
    D = m["move"]
    ms = fr.get("mstate") or []
    row = ms[i] if len(ms) == len(mins) else {}
    fl, wr = sh["pieces"]["flow"], sh["pieces"]["writers"]
    k, why = {}, {}
    px = next((x for x in reversed(fr["fut"][:i + 1]) if x is not None), None)   # latest price at or before i
    # 1 structure
    k["structure"] = ((row.get("dir") or 0) if row.get("conf") else 0) if row else None
    why["structure"] = row.get("word") or "no market-state row"
    # 2 push, 3 paid / absorbed (her zone from her 3-min bands, as sheet() reads them)
    read = fl.get("follow") is not None
    quiet = (fl.get("state") or "").startswith("no real push")
    k["push"] = fl["side"] if read else 0 if quiet else None
    why["push"] = fl.get("state")
    b3 = [b for b in ((fr.get("exec") or {}).get("b3") or ()) if b[0] <= t]
    z = (px - b3[-1][1]) / b3[-1][2] if b3 and b3[-1][2] and px is not None else None
    at_zone = z is not None and abs(z) >= 2 and _sg(z) == fl.get("side")
    k["paid"] = (fl["side"] if fl["follow"] else -fl["side"] if at_zone else 0) if read else 0 if quiet else None
    why["paid"] = "paid" if fl.get("follow") else "absorbed at her zone" if read and at_zone else "absorbed" if read else "no push"
    # 4 writers (sheet's states)
    c, p = wr.get("c"), wr.get("p")
    off, on = ("COVERING", "STOPPED"), ("WRITING", "BACK")
    k["writers"] = None if c is None or p is None else 1 if c in off and p in on else -1 if p in off and c in on else 0
    why["writers"] = f"calls {c or '?'} · puts {p or '?'}"
    # 5 futures OI (legs' 30-min quadrant with its floor)
    fo = ((fr.get("legs") or {}).get("day") or {}).get("fut_oi") or []
    q = fo[i] if i < len(fo) else "missing"
    k["fut_oi"] = None if q == "missing" else 0 if q is None else 1 if q["word"] in _UPW else -1
    why["fut_oi"] = "no futures-OI read" if q == "missing" else "under the 30-min floor" if q is None else q["word"]
    # 6 OI Flow -- not in a replay frame (plan clarification)
    k["oi_flow"] = None
    why["oi_flow"] = "not in a replay frame"
    miss.append("OI Flow: could not check — the OI Flow tab reads the live chain; a replay frame has none")
    # 7 big prints in the last 30 min
    now = M(t)
    bada = (fr.get("ctx") or {}).get("bada")
    bp = [x for x in bada or () if x.get("time") and now - 30 < M(x["time"]) <= now]
    k["big_prints"] = None if bada is None else _sg(sum((x.get("side") or 0) * (x.get("lots") or 0) for x in bp))
    why["big_prints"] = "no big-print list in this frame" if bada is None else ", ".join(f"{x['time']} {'buyer' if (x.get('side') or 0) > 0 else 'seller'} {x.get('lots')} at "
                                  f"{x.get('p') or 0:,.0f}f" for x in bp[-3:]) or "none in 30 min"
    late = decoder_log.late_note(fr.get("ctx"), t) if bada is not None else None     # late-start Task 5
    if late and t < fr["ctx"]["bada_from"]:          # before the decoder's first bar: not read, never a zero
        k["big_prints"], why["big_prints"] = None, late
    elif late:
        why["big_prints"] += " · " + late
    # 8 pushes answered (TOOT = went through with the push; TIKI = held against it), known by now
    pushes = fr.get("pushes")

    def _word(x):   # jarvis.final_ans at minute `now`: artifact skipped, answer known by now-1, TOOT/TIKI confirmed by held_m
        if x.get("artifact"):
            return "artifact"
        if x.get("am_m") is None or x["am_m"] > now - 1:
            return None
        if x.get("ans") in ("TOOT", "PHANS", "TIKI"):
            w = "GHUSE" if x["ans"] == "TIKI" and x.get("who") == "KHAREEDAR" else x["ans"]
            if x.get("held_m") is not None and x["held_m"] <= now - 1:
                return w if x.get("held") == x["ans"] else x.get("held")
            return w + "?"
        return x.get("ans") or "?"

    pu = [(x, _word(x)) for x in pushes or () if now - 30 < x.get("m", -99) <= now]
    pu = [(x, w) for x, w in pu if w not in (None, "artifact", "?") and not w.endswith("?")]
    k["pushes"] = None if pushes is None else _sg(sum(x["dir"] if w == "TOOT" else -x["dir"] if w == "TIKI" else 0 for x, w in pu))
    why["pushes"] = "no push list in this frame" if pushes is None else f"{len(pu)} answered pushes in 30 min" if pu else "none in 30 min"

    # 9 three indices: NIFTY and SENSEX over 30 min (BANKNIFTY a witness, named only)
    def ch(key):
        s = fr.get(key) or []
        return None if i >= len(s) or i < 30 or s[i] is None or s[i - 30] is None else _sg(s[i] - s[i - 30])
    a_, b_, w_ = ch("nf"), ch("sx"), ch("bnf")
    k["indices"] = None if a_ is None or b_ is None else a_ if a_ == b_ else 0
    why["indices"] = f"NIFTY {a_} · SENSEX {b_} · BANKNIFTY {w_ if w_ is not None else 'not read'} (witness)"
    for n in KNOBS:
        if k[n] is None and n != "oi_flow":
            miss.append(f"{n}: could not check — {why[n]}")
    lean = {"up": sum(v == 1 for v in k.values()), "down": sum(v == -1 for v in k.values()),
            "even": sum(v == 0 for v in k.values()), "not_read": sum(v is None for v in k.values())}
    # the skip and what the signal is FOR
    S = {"SELL": -1, "BUY": 1}.get(side or "", 0)
    out_ = ((m["accept"]["status"] == "ACCEPTED" and m["accept"]["side"] == D)
            or (m["first15"]["status"] == "ACCEPTED" and m["first15"]["side"] == D))
    skip, legs = skip_rule(S, D, out_, m["next"] is None, k)
    with_ = sum(v == D for v in k.values()) if D else 0
    against = sum(v == -D for v in k.values()) if D else 0
    if not S:
        so = "no signal: the read only"
    elif not D:
        so = "NO MOVE YET — the read only"
    elif D and S == -D and (skip or (k["structure"] == D and with_ > against and k["paid"] != -D)):
        # A485 her "Display only": the skip died on the 14-day replay (A484) -- the read never says SKIP, it says what for
        so = "PULLBACK TRADE — the move is one-sided; target u1 / d1, not the far band"
    elif D and S == D:
        so = "WITH THE MOVE — target the next level"
    else:
        so = "THE TURN — target VWAP, then the far band"
    wrong = (f"the move's structure breaks ({row.get('line')})" if row.get("line") and (skip or so.startswith("PULLBACK"))
             else "a new extreme past the signal's stop")
    op = m["open"]["px"]
    clock = {"t": t, "range": m["range"], "adr": m["adr"],
             "moved": None if op is None or px is None else {1: "up from the open", -1: "down from the open", 0: "flat"}[_sg(px - op)]}
    return {"ok": True, "upto": t, "map": m, "knobs": k, "why": why, "lean": lean,
            "extreme": {"big_prints": why["big_prints"], "absorbed_at_zone": bool(at_zone and read and fl.get("follow") is False)},
            "clock": clock, "so": so, "skip": skip, "legs": legs, "wrong_if": wrong, "missing": m["missing"] + miss}


def read_lines(r):
    """The story read in her words: MAP / ENGINE / CLOCK / SO / WRONG IF (+ MISSING)."""
    if not r.get("ok"):
        return [f"STORY READ: {r.get('why')}"]
    m, k, w, L = r["map"], r["knobs"], r["why"], r["lean"]
    arr = {1: "▲", -1: "▼", 0: "even", None: "not read"}
    q = lambda v: "?" if v is None else v  # noqa: E731 -- a missing value is never a zero
    acc, f15, ck = m["accept"], m["first15"], r["clock"]
    lines = [f"MAP      opened {m['open']['where'] or '?'} yesterday's value · {acc['status'] or '?'}"
             + (f" {arr[acc['side']]} since {acc['since']}" if acc["since"] else "")
             + (f" · first 15 {f15['status'].lower()} {arr[f15['side']]}" if f15["status"] else "")
             + f" · range {q(m['range'])} of ADR {q(m['adr'])} · bands {m['band'] or '?'} · way: {m['way'] or '—'}"
             + f" · EXPECT {m['expect']}",
             f"ENGINE   {L['up']} ▲ · {L['down']} ▼ · {L['even']} even · {L['not_read']} not read: "
             + " · ".join(f"{n} {arr[k[n]]} ({w[n]})" for n in KNOBS if n != "oi_flow"),
             f"CLOCK    {ck['t']} · range {q(ck['range'])} of ADR {q(ck['adr'])} · {ck['moved'] or '?'}",
             f"SO       {r['so']}",
             f"WRONG IF {r['wrong_if']}"]
    return lines + [f"MISSING  {x}" for x in r["missing"]]


# ---- A502 THE DAY READ (spec docs/superpowers/specs/2026-11-23-day-read-design.md, approved 23 Nov) ------------------
# Her "teach them how to read the market like you": the reading steps a model gets wrong (A501) are done by code. Built only
# from story(), sheet() and day(); every composing word is display only, [I]; no threshold, no look-ahead.

def _dr_merge(rows):
    """story()'s rows -> [((kind, dir), rows)]: a row that sets a new day low / high in its own direction is a MOVE; consecutive
    MOVE rows the same way are one chapter; the rows between two moves are one INSIDE chapter. Structure only: no clock, no
    fraction."""
    out, lo, hi = [], None, None
    for r in rows:
        d = 1 if (r.get("pts") or 0) > 0 else -1 if (r.get("pts") or 0) < 0 else 0
        move = lo is None or (d < 0 and r["low_f"] < lo) or (d > 0 and r["high_f"] > hi)
        kind = ("MOVE", d) if move and d else ("INSIDE", 0)
        lo, hi = (r["low_f"], r["high_f"]) if lo is None else (min(lo, r["low_f"]), max(hi, r["high_f"]))
        if out and out[-1][0] == kind:
            out[-1][1].append(r)
        else:
            out.append((kind, [r]))
    return out


def _dr_chapter(kind, rows):
    """One day-read chapter from its story rows: plain sums of the rows' own figures; a row not read makes the sum not read."""
    a, b = rows[0], rows[-1]

    def tot(k, n=0):
        v = [r.get(k) for r in rows]
        return None if any(x is None for x in v) else _r(sum(v), n)
    pts, dl, do = _r(b["to_f"] - a["from_f"]), tot("delta_lots"), tot("fut_oi_chg")
    ce, pe = tot("calls_added_lakh", 1), tot("puts_added_lakh", 1)
    ups, dns = any((r.get("pts") or 0) > 0 for r in rows), any((r.get("pts") or 0) < 0 for r in rows)
    name = (f"MOVE {'UP' if kind[1] > 0 else 'DOWN'}" if kind[0] == "MOVE" else
            "INSIDE (range)" if ups and dns else "INSIDE (bounce)" if ups else "INSIDE (pullback)" if dns else "INSIDE (flat)")
    flow = ("order flow not read (Dext missing)" if dl is None else
            f"{'buyers' if pts > 0 else 'sellers'} pushed {dl:+,} lots" if pts and dl and (dl > 0) == (pts > 0) else
            f"price {'rose' if pts > 0 else 'fell' if pts < 0 else 'was flat'} while delta was {dl:+,} lots")
    note = ("" if dl is None or do is None or do >= 0 else " · short covering, not buying" if pts > 0 > dl else
            " · long unwinding, not fresh selling" if pts < 0 < dl else "")
    crossed = list(dict.fromkeys(x for r in rows for x in r.get("crossed") or ()))
    tested = [x for x in dict.fromkeys(x for r in rows for x in r.get("tested") or ()) if x not in crossed]
    line = (f"{a['from_t']}–{b['to_t']}{' (now)' if b.get('now') else ''} · {name} · {a['from_f']:,}f → {b['to_f']:,}f ({pts:+}) · {flow}"
            + (f" · futures OI {_word(pts, do)} ({do:+,})" if do is not None else " · futures OI not read")
            + f" · {_wr_line(pts, ce, pe)}" + note
            + (f" · crossed {', '.join(crossed[:4])}" if crossed else "") + (f" · tested {', '.join(tested[:2])}" if tested else ""))
    return {"from_t": a["from_t"], "to_t": b["to_t"], "kind": kind[0], "dir": kind[1], "name": name, "from_f": a["from_f"],
            "to_f": b["to_f"], "pts": pts, "delta_lots": dl, "fut_oi_chg": do, "calls_added_lakh": ce, "puts_added_lakh": pe,
            "low_f": min(r["low_f"] for r in rows), "high_f": max(r["high_f"] for r in rows),
            "rows": len(rows), "dext_missing_min": sum(r.get("dext_missing_min") or 0 for r in rows), "line": line}


def _dr_together(chs, D, bada, price, t, expiry=False):
    """What only shows ACROSS chapters; a line whose inputs were not read is left out."""
    out = []
    oi = [c["fut_oi_chg"] for c in chs if c["fut_oi_chg"] is not None]
    if oi:
        f, r_ = sum(x < 0 for x in oi), sum(x > 0 for x in oi)
        out.append(f"FUTURES OI  fell in {f} of {len(oi)} chapters, rose in {r_}"
                   + (f" · {len(chs) - len(oi)} not read" if len(oi) < len(chs) else
                      "" if expiry else
                      ": exits, not fresh positions" if f == len(oi) else ": fresh positions" if r_ == len(oi) else "")
                   + (" · expiry day: a falling OI can be rollover or unwinding, not a view" if expiry else ""))
    w = [c for c in chs if c["calls_added_lakh"] is not None and c["puts_added_lakh"] is not None]
    if w:
        out.append(f"WRITERS     calls written in {sum(c['calls_added_lakh'] > 0 for c in w)} of {len(w)} chapters, puts written in "
                   f"{sum(c['puts_added_lakh'] > 0 for c in w)} of {len(w)}" + (f" · {len(chs) - len(w)} not read" if len(w) < len(chs) else ""))
    mv = [c for c in chs if c["kind"] == "MOVE" and c["dir"] == D and c["pts"] and c["delta_lots"]
          and (c["delta_lots"] > 0) == (c["pts"] > 0)]
    if len(mv) >= 2:                                 # jarvis_tools.effort's figure and words: points per 100 lots of Dext delta
        e1, e2 = (abs(c["pts"]) / abs(c["delta_lots"]) * 100 for c in (mv[0], mv[-1]))
        out.append(f"EFFORT [I]  {mv[0]['from_t']}–{mv[0]['to_t']} {e1:.1f} pts per 100 lots · {mv[-1]['from_t']}–{mv[-1]['to_t']} "
                   f"{e2:.1f} → " + ("the pusher is paying MORE per point (absorbed)" if e2 < e1 else "the pusher is not paying more"))
    ag = [c for c in chs if c["pts"] and c["delta_lots"] and (c["delta_lots"] > 0) != (c["pts"] > 0)]
    if ag:
        out.append("DELTA AGAINST PRICE  " + " · ".join(f"{c['from_t']}–{c['to_t']} price {c['pts']:+} on delta {c['delta_lots']:+,} lots"
                                                       for c in ag))
    pr = sorted((x for x in bada or () if str(x.get("time") or "99:99") <= t and x.get("p") and x.get("side")), key=lambda x: x["time"])
    if pr and price is not None:
        out.append("BIG PRINTS [I]  " + " · ".join(
            f"{x['time']} {'buyer' if x['side'] > 0 else 'seller'} {x.get('lots') or 0:,} lots at {x['p']:,.0f}f "
            + ("under water" if x["p"] != price and (x["side"] > 0) == (x["p"] > price) else "not under water") for x in pr))
    return out


def _dr_walls(dy):
    """The wall above and below spot, as the WALLS line picks them: among the strikes day() lists, the one with the most call
    OI at or above spot and the one with the most put OI at or below. -> (up, lo), each a writers row or None (not read)."""
    ws = (dy.get("writers_now_near_atm") or []) if dy.get("ok") else []
    spot = (dy.get("now") or {}).get("spot_s") if dy.get("ok") else None
    if not ws or not spot:
        return None, None
    up = [w for w in ws if float(w["strike_s"]) >= spot and w.get("calls_lakh") is not None]
    lo = [w for w in ws if float(w["strike_s"]) <= spot and w.get("puts_lakh") is not None]
    return (max(up, key=lambda w: w["calls_lakh"]) if up else None), (max(lo, key=lambda w: w["puts_lakh"]) if lo else None)


def _dr_stands(sh, dy, D):
    """Where it stands: the sheet's own price line and verdict, the defenders, the walls near the money, a strike that changed role."""
    if not sh.get("ok"):
        return [f"reading sheet: {sh.get('why')}"]
    p = sh["pieces"]
    out = [f"PRICE    {p['price']['state']} · {p['price']['vwap']}", "VERDICT  " + sh["read"][-1].replace("VERDICT: ", "")]
    if D:
        dn, on = ("put", "call") if D > 0 else ("call", "put")
        out.append(f"WRITERS  {dn} writers (they defend the {'up' if D > 0 else 'down'}-leg) {p['writers'][dn + 's']} · "
                   f"{on} writers {p['writers'][on + 's']}")
    ws = (dy.get("writers_now_near_atm") or []) if dy.get("ok") else []
    spot = (dy.get("now") or {}).get("spot_s") if dy.get("ok") else None
    if not ws or not spot:
        return out + ["WALLS    not read (no option ladder at this minute)"]
    ch = lambda v: "change not read" if v is None else f"{v:+}L in 15 min"  # noqa: E731 -- a missing value is never a zero
    k = lambda w: f"{float(w['strike_s']):,.0f}s"  # noqa: E731
    up, lo = _dr_walls(dy)
    bits = []
    if up:
        bits.append(f"above {k(up)} calls {up['calls_lakh']}L ({ch(up.get('calls_chg15'))})")
    if lo:
        bits.append(f"below {k(lo)} puts {lo['puts_lakh']}L ({ch(lo.get('puts_chg15'))})")
    if bits:
        out.append("WALLS    " + " · ".join(bits))
    both = [w for w in ws if w.get("calls_chg15") is not None and w.get("puts_chg15") is not None]
    role = [w for w in both if (w["calls_chg15"] > 0 > w["puts_chg15"] if D < 0 else w["puts_chg15"] > 0 > w["calls_chg15"])] if D else []
    if role:
        w = max(role, key=lambda w: abs(w["calls_chg15"] - w["puts_chg15"]))
        out.append(f"ROLE [I] {k(w)}: calls {w['calls_chg15']:+}L, puts {w['puts_chg15']:+}L in 15 min — "
                   + ("calls written where puts are cut" if D < 0 else "puts written where calls are cut"))
    return out


def _dr_read(sh, D):
    """Who the leg belongs to, and the three things that would change it: the sheet's own inputs, each HAPPENED / NOT YET."""
    if not sh.get("ok"):
        return [f"could not read — {sh.get('why')}"]
    if not D:
        return ["no leg to read yet (no confirmed swing)"]
    c = sh.get("cond") or {}
    dn, on, mv = ("put", "call", "up") if D > 0 else ("call", "put", "down")
    w = lambda v: "not read" if v is None else "HAPPENED" if v else "NOT YET"  # noqa: E731
    conds = [(f"{dn} writers stop or cover", c.get("stopped")), (f"{on} writers back or writing", c.get("back")),
             (f"a push against the {mv}-leg that price follows", c.get("against_followed"))]
    known = [v for _, v in conds if v is not None]
    count = ("not read" if not known else f"{sum(known)} of {len(known)} happened"
             + ("" if len(known) == 3 else f" · {3 - len(known)} not read"))
    return ([" ".join(x for x in sh["read"] if x.startswith(("The move is", "Writers:"))), "WHAT WOULD CHANGE IT  " + count]
            + [f"  {n}. {txt}: {w(v)}" for n, (txt, v) in enumerate(conds, 1)])


def _dr_expiry(fr, t):
    """A502, her "add the expiry word to the day read": the card's own expiry word at minute t (jarvis: EXPIRY DAY, then EXPIRY
    UNWIND after 14:00), or None when it is not an expiry day or the days to expiry were not read. No look-ahead: the word is
    taken from t, never from the frame's last minute."""
    dte = ((fr.get("call") or {}).get("expiry") or {}).get("dte")
    dte = (fr.get("ctx") or {}).get("dte") if dte is None else dte
    if dte != 0:
        return None
    import jarvis                                    # lazy, as _changes imports jarvis_tools
    return (f"EXPIRY   {'EXPIRY UNWIND after ' + jarvis.UNWIND_AT if t >= jarvis.UNWIND_AT else 'EXPIRY DAY'} (0 days to expiry): "
            "today's OI and writer lines are expiry flow, never a rule [I]")


def dayread(fr, upto=None):
    """THE DAY READ: the day up to `upto`, READ by code the way Claude read 23 Nov -- story()'s rows merged into chapters by
    structure, what the chapters say together, where it stands, the three things that would change it, the gaps.
    -> {ok, idx, day, upto, expiry, chapters, together, stands, read, gaps, lines, facts}, or {ok: False, why}."""
    st = story(fr, upto)
    if not st.get("ok") or not st.get("chapters"):
        return {"ok": False, "why": st.get("why") or "could not check — the day has no chapter yet"}
    t = st["upto"]
    sh, dy = sheet(fr, t), day(fr, t)
    chs = [_dr_chapter(k, rows) for k, rows in _dr_merge(st["chapters"])]
    net = chs[-1]["to_f"] - chs[0]["from_f"]
    D = ((sh.get("cond") or {}).get("dir") if sh.get("ok") else 0) or (1 if net > 0 else -1 if net < 0 else 0)
    exp = _dr_expiry(fr, t)
    together = _dr_together(chs, D, (fr.get("ctx") or {}).get("bada"), chs[-1]["to_f"], t, expiry=bool(exp))
    stands, read = _dr_stands(sh, dy, D), _dr_read(sh, D)
    gaps = [f"Dext missing {c['dext_missing_min']} min in {c['from_t']}–{c['to_t']}" for c in chs if c["dext_missing_min"]]
    if sh.get("ok"):
        gaps += ["order flow: " + sh["pieces"]["flow"]["state"]] if sh["pieces"]["flow"]["state"].startswith("not read") else []
        gaps += [f"{nm} writers: not read" for nm, kk in (("call", "c"), ("put", "p")) if sh["pieces"]["writers"].get(kk) is None]
    gaps += [str(x) for x in (dy.get("missing") or [])] if dy.get("ok") else []
    wu, wl = _dr_walls(dy)                           # A506: what the lines say, as values, for dayread_changes
    wr = ((sh.get("pieces") or {}).get("writers") or {}) if sh.get("ok") else {}
    dk, ok_ = ("p", "c") if D > 0 else ("c", "p")
    sk = lambda w: None if w is None else f"{float(w['strike_s']):,.0f}s"  # noqa: E731
    bada = (fr.get("ctx") or {}).get("bada")
    facts = {"price_f": chs[-1]["to_f"], "low_f": min(c["low_f"] for c in chs), "high_f": max(c["high_f"] for c in chs),
             "verdict": sh["read"][-1].replace("VERDICT: ", "") if sh.get("ok") else None, "dir": D,
             "defend": wr.get(dk) if D else None, "other": wr.get(ok_) if D else None,
             "cond": {x: ((sh.get("cond") or {}).get(x) if sh.get("ok") else None) for x in ("stopped", "back", "against_followed")},
             "wall_up": sk(wu), "wall_dn": sk(wl),
             "prints": [{"time": x["time"], "side": x["side"], "lots": x.get("lots") or 0, "p": x["p"]}
                        for x in sorted((x for x in bada or () if str(x.get("time") or "99:99") <= t and x.get("p") and x.get("side")),
                                        key=lambda x: x["time"])],
             "expiry": exp.split(" (")[0].replace("EXPIRY   ", "") if exp else None}
    lines = (list(st["header"]) + ([exp] if exp else []) + ["CHAPTERS"] + [c["line"] for c in chs]
             + ["TOGETHER"] + (together or ["nothing could be read across the chapters"])
             + ["STANDS"] + stands + ["READ"] + read + ["GAPS     " + (" · ".join(gaps) if gaps else "nothing missing")])
    return {"ok": True, "idx": fr.get("idx"), "day": fr.get("day"), "upto": t, "expiry": exp, "chapters": chs, "together": together,
            "stands": stands, "read": read, "gaps": gaps, "lines": lines, "facts": facts}


# ---- A506 THE DAY STORY (spec docs/superpowers/specs/2026-11-23-day-story-button-design.md, approved 23 Nov) ---------
# Her "if i already asked it before than with the new stroy it should mention what changed from the last read": the read at
# the minute of her last read is rebuilt by code (the day read never looks ahead) and compared with the read now.

def _dr_short(c):
    return f"{c['from_t']}–{c['to_t']} · {c['name']} · {c['from_f']:,}f → {c['to_f']:,}f ({c['pts']:+})"


def print_key(x):
    """One big print's identity for "was she shown it": its bar label, side, lots and price."""
    return f"{x['time']}|{x['side']}|{x['lots']}|{x['p']}"


def dayread_changes(fr, since, new, shown=None):
    """The day read at `since` (HH:MM, the minute of her last read) against the read `new` -> lines; only what differs is listed.
    shown: the print_key of every big print her last read showed, when the caller kept them (a print's bar label can be hours older
    than the minute it reached the record); None -> a print is new when its bar label is later than since.
    Display only, [I]: every comparison is "a different value", never a threshold; a value not read at either time is written
    "not read". [] when `new` is not ok."""
    if not new.get("ok"):
        return []
    if since >= new["upto"]:
        return [f"nothing changed since {since} (the same minute)"]
    old = dayread(fr, since)
    if not old.get("ok"):
        return [f"CHANGED SINCE {since}: could not rebuild that read — {old.get('why')}"]
    a, b, out = old["facts"], new["facts"], []
    nr = lambda v: "not read" if v is None else str(v)  # noqa: E731
    d = b["price_f"] - a["price_f"]
    if d or b["low_f"] < a["low_f"] or b["high_f"] > a["high_f"]:
        out.append(f"PRICE     {a['price_f']:,}f → {b['price_f']:,}f ({d:+})"
                   + (f" · new day low {b['low_f']:,}f" if b["low_f"] < a["low_f"] else "")
                   + (f" · new day high {b['high_f']:,}f" if b["high_f"] > a["high_f"] else ""))
    oc, nc = old["chapters"][-1], new["chapters"]
    same = next((c for c in nc if c["from_t"] == oc["from_t"] and c["kind"] == oc["kind"] and c["dir"] == oc["dir"]), None)
    if same is not None and same is nc[-1]:          # the chapter that was running then is still the running one
        if same["pts"] != oc["pts"]:
            out.append(f"RUNNING   {same['from_t']} {same['name']}: {oc['pts']:+} → {same['pts']:+}")
    else:
        for c in nc:
            if c is same:                            # she saw it running; it has ended since
                out.append(f"ENDED     {c['from_t']}–{c['to_t']} {c['name']}: {oc['pts']:+} → {c['pts']:+}")
            elif c["to_t"] > since:                  # ends after her read: NEW from her read on, REDRAWN when later swings moved its start back
                out.append(f"{'NEW      ' if c['from_t'] >= since else 'REDRAWN  '} {_dr_short(c)}")
    leg = lambda D: "up-leg" if D > 0 else "down-leg" if D < 0 else "no leg"  # noqa: E731
    if a["dir"] != b["dir"]:                         # the leg changed side: the writers' roles changed with it, so they are not compared
        out.append(f"LEG       was {leg(a['dir'])} → now {leg(b['dir'])}")
    if a["verdict"] != b["verdict"]:
        out.append(f"VERDICT   was {nr(a['verdict'])} → now {nr(b['verdict'])}")
    if a["dir"] == b["dir"] and b["dir"]:
        dn, on, mv = ("put", "call", "up") if b["dir"] > 0 else ("call", "put", "down")
        for nm, k in ((dn, "defend"), (on, "other")):
            if a[k] != b[k]:
                out.append(f"{nm.upper()} WRITERS  {nr(a[k])} → {nr(b[k])}")
        st = lambda v: "not read" if v is None else "HAPPENED" if v else "NOT YET"  # noqa: E731
        labels = (f"{dn} writers stop or cover", f"{on} writers back or writing", f"a push against the {mv}-leg that price follows")
        for n, (k, txt) in enumerate(zip(("stopped", "back", "against_followed"), labels), 1):
            if a["cond"][k] != b["cond"][k]:
                out.append(f"COND {n}    {txt}: {st(a['cond'][k])} → {st(b['cond'][k])}")
    w = [f"{nm} {nr(a[k])} → {nr(b[k])}" for nm, k in (("above", "wall_up"), ("below", "wall_dn")) if a[k] != b[k]]
    if w:                                            # by strike only: a wall's OI moves every minute
        out.append("WALLS     " + " · ".join(w))
    seen = None if shown is None else set(shown)
    out += [f"NEW PRINT {x['time']} {'buyer' if x['side'] > 0 else 'seller'} {x['lots']:,} lots at {x['p']:,.0f}f"
            for x in b["prints"] if (x["time"] > since if seen is None else print_key(x) not in seen)]
    if a["expiry"] != b["expiry"]:
        out.append(f"EXPIRY    {a['expiry'] or 'no expiry word'} → {b['expiry'] or 'no expiry word'}")
    return [f"CHANGED SINCE {since} (your last read)"] + out if out else [f"nothing changed since {since}"]


if __name__ == "__main__":                           # A502: the day read's own check (`f`, `up` come from the block above,
    _dr = dayread(f, up)                             # which runs before story / sheet / dayread are defined)
    assert _dr["ok"] and _dr["upto"] == up, _dr
    assert all(m_ <= up for x in _dr["lines"] for m_ in re.findall(r"\d\d:\d\d", x)), "day read: look-ahead"
    print("\n".join(_dr["lines"]))
