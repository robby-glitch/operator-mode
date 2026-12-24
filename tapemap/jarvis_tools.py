"""jarvis_tools.py -- THE ANALYST'S TOOLS (NOTEPAD A451; her "read our whole tape map dext anything and everything … he can
decode like fable would do … able to mark chart level", 19 Nov 2026).
  SPECS                    the function declarations the model sees: name, description, JSON-schema parameters
  run(name, args, ctx)     one tool -> compact text; NEVER raises: an error is "could not check — <its class>"
  turns(fr, S, i)          A442's four pieces read as CHANGES (docs/setup-review/look_turns.py's definitions, word for word)
  partner(fr) / partner_fire(prev, word)   the in-trade partner's read, plain code: the server asks the model only on a change
ctx = {"frame": the jarvis.build frame (the cached live one, or a replay's), "peers": {idx: frame} | None,
       "drawn": jarvis_cmd.Day.state(idx) | None, "act": fn(command text) -> jarvis_cmd's reply | None,
       "trades": fn() -> [{"trade", "voice"}] (her marked trades with THE ONE VOICE) | None,
       "hold": [] | absent -- a list means PROPOSED, NOT DRAWN: an action applies nothing and its command line is put here}
REPLAY-SAFE: every tool reads the frame it is given and nothing later than its last minute (ctx rows the day's logs wrote
later are cut; a Dext file is read only up to that minute). Every level says s (spot) or f (futures); OI is lakh (L), flow
is lots; a missing piece says "could not check — why", never a zero.
THE ACTIONS are four and only four: draw a line, draw a zone, set a watch, remove one -- each a line of jarvis_cmd's own
grammar (so it persists and shows on her page). Nothing here places, sizes or confirms an order; there is no such tool.
Display only. Counts, lakh, lots and points; never a %."""
from __future__ import annotations

import os
import re

import dext_log
import jarvis_cmd
from jarvis_watch import HM, M, OI_WORD, translate

CC = "could not check — "
NOISE_L = 1.0        # [I] lakh: an OI change under this over the window is called small (her "small changes are noise", 9 Oct)
MAX_OUT = 2600       # [I] characters of one tool result: the model reads a terminal, not a dump
TURN_AT = 15         # [M] A442 read the turns 15 minutes after the trigger's close (look_turns.py LATER)
TURN_SAY = 5         # [I] the 15-minute read is said within 5 minutes of that mark, never later (a late start says the now-read)
AGAINST_N = 2        # [I] in a trade: two of CVD / futures OI / writers against her now = TURNING AGAINST
PIECES = ("CVD", "FUT OI", "WRITERS", "EFFORT")
DEXT_LAG = 3                  # [I] A463: minutes Dext may not have written yet at the live edge (it writes after a minute closes)
DEXT_HOLES = 2                # [I] A463: empty Dext minutes skipped (and said) inside a window before it is 'could not check'
WHO = {(1, -1): "writers opening (OI up, sellers hitting)", (1, 1): "buyers opening (OI up, buyers lifting)",
       (-1, 1): "writers covering (OI down, buyers lifting)", (-1, -1): "longs exiting (OI down, sellers hitting)"}
BIG_X = 3            # [I] a big bar: its |delta| is 3x the window's median bar or more (significance, never a small number)
AGG_X = 0.2          # [I] optflow/optladder.py's AGG_X: the option's own delta must be 0.2 of the OI change to name a side


def _p(x, tag="f"):
    return f"{x:,.0f}{tag}" if isinstance(x, (int, float)) else "?"


def _n(x, unit="", d=0):
    return f"{x:+,.{d}f}{unit}" if isinstance(x, (int, float)) else "?"


def _span(fr, a):
    """(s, e): the window's first and last minute index. `frm` / `to` ("HH:MM") win; else the last `minutes` (default 15)."""
    mins = fr["mins"]
    e = len(mins) - 1
    if a.get("to"):
        e = max((j for j, t in enumerate(mins) if t <= str(a["to"])[:5]), default=e)
    if a.get("frm"):
        s = next((j for j, t in enumerate(mins) if t >= str(a["frm"])[:5]), e)
    else:
        try:
            n = max(1, min(400, int(a.get("minutes") or 15)))
        except (TypeError, ValueError):
            n = 15
        s = e - n + 1
    return max(0, min(s, e)), e


def _base(s):
    return s - 1 if s > 0 else 0          # a change over [s, e] is measured from the close before s (the open on bar 0)


def _lad(fr, t):
    """The ladder row at minute t, else the newest one up to 3 minutes before it, with its own minute; (None, None) else."""
    lad = fr.get("ladder") or {}
    for back in range(4):
        k = HM(M(t) - back)
        if k in lad:
            return lad[k], k
    return None, None


def _oi(row, side, k):
    """One strike's OI (lakh) on a ladder row; the strike key may be an int, a float or a string (a JSON round trip)."""
    d = (row or {}).get(side) or {}
    v = next((d[x] for x in (k, float(k), int(k), str(int(k)), str(float(k))) if x in d), None)
    return v if isinstance(v, (int, float)) else None


def _word(chg):
    if chg is None:
        return "could not check"
    if abs(chg) < NOISE_L:
        return "flat (small: noise)"
    return "writers adding" if chg > 0 else "writers covering"


def _dext_file(fr, rx):
    """The day's Dext candle file whose registered name matches rx (the busiest one when several: the near month)."""
    c = []
    for tag, r in dext_log.instruments().items():
        if re.fullmatch(rx, str((r or {}).get("name") or "")):
            p = dext_log.candles_path(tag, fr["day"])
            if os.path.exists(p):
                c.append((os.path.getsize(p), tag))
    return max(c)[1] if c else None


def _dext(fr, rx, s, e):
    """{HH:MM: the Dext candle} of the matching contract inside the frame's minutes s..e (per minute the row with the
    largest total_volume), or None when there is no file."""
    tag = _dext_file(fr, rx)
    if not tag:
        return None
    a, b, out = fr["mins"][s], fr["mins"][e], {}
    for c in dext_log.read_candles(tag, fr["day"]):
        t = str(c.get("time") or "")[11:16]
        if a <= t <= b and (c.get("total_volume") or 0) >= (out.get(t, {}).get("total_volume") or 0):
            out[t] = c
    return out


# ---- the read tools ---------------------------------------------------------------------------------------------------

def option_oi(fr, a, ctx):
    ks = a.get("strikes") or ([a["strike"]] if a.get("strike") else [])
    try:
        ks = [int(float(k)) for k in (ks if isinstance(ks, (list, tuple)) else [ks])][:6]
    except (TypeError, ValueError):
        ks = []
    if not ks:
        return CC + "say which strikes (spot strikes, e.g. 25500)"
    s, e = _span(fr, a)
    mins = fr["mins"]
    now, tn = _lad(fr, mins[e])
    if now is None:
        return CC + f"no option chain row at {mins[e]} or the 3 minutes before it"
    was, tw = _lad(fr, mins[_base(s)])
    five, _ = _lad(fr, HM(M(tn) - 5))
    first = (fr.get("ladder") or {}).get(min(fr["ladder"]))
    have = sorted(int(float(k)) for k in (now.get("ce") or {}))
    sides = [x for x in ("ce", "pe") if str(a.get("side") or "both").lower() in (x, "both", "")] or ["ce", "pe"]
    out = [f"OPTION OI {fr['idx']} · chain {tn} · window {tw or '?'}→{tn} · lakh (L) · strikes are spot (s)"]
    for k in ks:
        if k not in have:
            out.append(f"{k} ({_p(k, 's')}): {CC}not in the recorded ladder ({_p(have[0], 's')}–{_p(have[-1], 's')})"
                       if have else f"{k}: {CC}the ladder is empty")
            continue
        for sd in sides:
            v, v0, v5, vo = _oi(now, sd, k), _oi(was, sd, k), _oi(five, sd, k), _oi(first, sd, k)
            if v is None:
                out.append(f"{k} {sd.upper()} ({_p(k, 's')}): {CC}no OI at {tn}")
                continue
            chg = v - v0 if v0 is not None else None
            pk = _oi({sd: now.get(sd + "_pk") or {}}, sd, k)
            ln = (f"{k} {sd.upper()} ({_p(k, 's')}): {v:.1f}L now · {_n(chg, 'L', 1)} in the window · "
                  f"{_n(v - v5 if v5 is not None else None, 'L', 1)} last 5 min · {_n(v - vo if vo is not None else None, 'L', 1)} "
                  f"since {min(fr['ladder'])}" + (f" · day peak {pk:.1f}L" if pk is not None else "") + f" → {_word(chg)}")
            out.append(ln)
            out.append("   " + _who(fr, k, sd, s, e, chg))
    return "\n".join(out)


def _who(fr, k, sd, s, e, chg):
    """The strike's own order flow (the Dext desktop bridge, docs/optflow/README.md): OI change x the option's delta = WHO."""
    try:
        name = rf"{fr['idx']} \d\d [A-Z]{{3}} {int(k)} {'CALL' if sd == 'ce' else 'PUT'}"
        rows = _dext(fr, name, s, e)
    except Exception as ex:                          # noqa: BLE001 -- the WHO read never takes the OI read down
        return f"who: {CC}the option footprint failed ({type(ex).__name__})"
    if not rows:
        return f"who: {CC}no Dext footprint for this strike in the window (the bridge records ATM ±5)"
    lot = fr.get("lot") or 1
    d = sum(c.get("delta") or 0 for c in rows.values()) / lot
    v = sum(c.get("total_volume") or 0 for c in rows.values()) / lot
    if chg is None or abs(chg) < NOISE_L:
        return f"who: option delta {d:+,.0f} lots on {v:,.0f} lots traded · OI change too small to name a side"
    side = 1 if d >= AGG_X * abs(chg) * 1e5 / lot else -1 if d <= -AGG_X * abs(chg) * 1e5 / lot else 0
    return (f"who: option delta {d:+,.0f} lots on {v:,.0f} lots traded → "
            + (WHO[(1 if chg > 0 else -1, side)] if side else "mixed (the option's own delta is too small to name a side)") + " [I]")


def ladder(fr, a, ctx):
    mins, step = fr["mins"], fr.get("step") or 50
    e = len(mins) - 1
    now, tn = _lad(fr, mins[e])
    if now is None:
        return CC + f"no option chain row at {mins[e]} or the 3 minutes before it"
    try:
        n = max(1, min(7, int(a.get("n") or 5)))
    except (TypeError, ValueError):
        n = 5
    spot = now.get("spot") or (fr.get("spot") or [None])[-1]
    if not isinstance(spot, (int, float)):
        return CC + "no spot to find the ATM strike"
    atm = round(spot / step) * step
    ks = [atm + j * step for j in range(-n, n + 1)]
    win = [5, 15, 30]
    rows = {w: _lad(fr, HM(M(tn) - w))[0] for w in win}
    out = [f"LADDER {fr['idx']} · chain {tn} · spot {_p(spot, 's')} · ATM {_p(atm, 's')} ±{n} · lakh (L) · change over 15 min",
           "strike     CE now  CE chg   PE now  PE chg"]
    for k in reversed(ks):
        c, p = _oi(now, "ce", k), _oi(now, "pe", k)
        c0, p0 = _oi(rows[15], "ce", k), _oi(rows[15], "pe", k)
        if c is None and p is None:
            continue
        out.append(f"{_p(k, 's'):9s} {c if c is not None else '?':>7} {_n(c - c0 if None not in (c, c0) else None, d=1):>7} "
                   f"{p if p is not None else '?':>8} {_n(p - p0 if None not in (p, p0) else None, d=1):>7}"
                   + ("  ← ATM" if k == atm else ""))

    def tot(r0, r1, sd):
        v = [(_oi(r1, sd, k), _oi(r0, sd, k)) for k in ks]
        v = [x - y for x, y in v if x is not None and y is not None]
        return sum(v) if v else None
    for w in win:
        c, p = tot(rows[w], now, "ce"), tot(rows[w], now, "pe")
        out.append(f"last {w} min: CE {_n(c, 'L', 1)} · PE {_n(p, 'L', 1)}"
                   + (f" · PE minus CE {_n(p - c, 'L', 1)}" if None not in (c, p) else f" · {CC}a chain row is missing"))
    b = []                                              # who stopped first: each side's adds per 5 minutes, oldest first
    for j in range(6, 0, -1):
        r0, r1 = _lad(fr, HM(M(tn) - 5 * j))[0], _lad(fr, HM(M(tn) - 5 * (j - 1)))[0]
        b.append((HM(M(tn) - 5 * (j - 1)), tot(r0, r1, "ce"), tot(r0, r1, "pe")))
    out.append("per 5 min to (CE / PE): " + " | ".join(f"{t} {_n(c, d=1)} / {_n(p, d=1)}" for t, c, p in b))
    return "\n".join(out)


def futures(fr, a, ctx):
    s, e = _span(fr, a)
    mins, fut, oi = fr["mins"], fr.get("fut") or [], fr.get("oi") or []
    b = _base(s)
    if len(fut) <= e or fut[e] is None or fut[b] is None:
        return CC + "no futures price in this window"
    hi = max((x, t) for x, t in zip((fr.get("fhi") or fut)[s:e + 1], mins[s:e + 1]) if x is not None)
    lo = min((x, t) for x, t in zip((fr.get("flo") or fut)[s:e + 1], mins[s:e + 1]) if x is not None)
    dp = fut[e] - fut[b]
    out = [f"FUTURES {fr['idx']} · {mins[s]}–{mins[e]} · {_p(fut[b])} → {_p(fut[e])} ({_n(dp)} pts) · "
           f"high {_p(hi[0])} {hi[1]} · low {_p(lo[0])} {lo[1]}"]
    if len(oi) > e and oi[e] is not None and oi[b] is not None:
        do = oi[e] - oi[b]
        w = OI_WORD[(1 if dp > 0 else -1, 1 if do > 0 else -1)] if dp and do else "flat"
        out.append(f"futures OI {oi[e]:,.0f} lots · {_n(do)} lots in the window → {w}")
    else:
        out.append(f"futures OI: {CC}no OI at {mins[b]} or {mins[e]}")
    vw, sd = (fr.get("vwap") or [None])[-1 if e == len(mins) - 1 else e], (fr.get("sd") or [None])[-1 if e == len(mins) - 1 else e]
    if isinstance(vw, (int, float)) and sd:
        out.append(f"session VWAP {_p(vw)} · price {(fut[e] - vw) / sd:+.1f}σ · σ {sd:.0f} pts (1-min)")
    v = [x for x in (fr.get("fvol") or fr.get("vol") or [])[s:e + 1] if x is not None]
    out.append(f"volume {sum(v):,.0f} lots in the window" if v else f"volume: {CC}no volume rows")
    rows = []
    for j in range(s, e + 1, 5):
        k, jb = min(j + 4, e), _base(j)
        if fut[k] is None or fut[jb] is None:
            continue
        do = (oi[k] - oi[jb]) if len(oi) > k and oi[k] is not None and oi[jb] is not None else None
        rows.append(f"{mins[j]} {_n(fut[k] - fut[jb])} pts · OI {_n(do)}")
    out.append("per 5 min: " + " | ".join(rows[-8:]))
    return "\n".join(out)


def flow(fr, a, ctx):
    s, e = _span(fr, a)
    mins, d, fut = fr["mins"], fr.get("delta") or [], fr.get("fut") or []
    if not any(x is not None for x in d[:e + 1]):
        return CC + "no Dext delta in this frame"
    w = d[s:e + 1]
    gap = sum(x is None for x in w)
    cvd, run = 0, []
    for x in d[:e + 1]:
        cvd += x or 0
        run.append(cvd)
    hi = max(range(e + 1), key=lambda j: run[j])
    lo = min(range(e + 1), key=lambda j: run[j])
    vol = (fr.get("fvol") or [])[s:e + 1]
    out = [f"ORDER FLOW (Dext, NIFTY fut, lots) · {mins[s]}–{mins[e]} · delta {_n(sum(x or 0 for x in w))} lots"
           + (f" on {sum(x or 0 for x in vol):,.0f} lots traded" if any(x is not None for x in vol) else "")
           + (f" · {gap} min without Dext (not counted as zero)" if gap else ""),
           f"CVD today {_n(run[e])} at {mins[e]} · day high {_n(run[hi])} at {mins[hi]} · day low {_n(run[lo])} at {mins[lo]}"]
    if fut and fut[e] is not None and fut[_base(s)] is not None:
        dp, dd = fut[e] - fut[_base(s)], sum(x or 0 for x in w)
        out.append(f"price {_n(dp)} pts on delta {_n(dd)}: "
                   + ("delta and price agree" if dp * dd > 0 else "delta and price DISAGREE (the push is not moving price)" if dp * dd < 0
                      else "one of them is flat"))
    rows = []
    for j in range(s, e + 1, 5):
        k = min(j + 4, e)
        seg = d[j:k + 1]
        if all(x is None for x in seg):
            rows.append(f"{mins[j]} ?")
            continue
        dp = fut[k] - fut[_base(j)] if fut and fut[k] is not None and fut[_base(j)] is not None else None
        rows.append(f"{mins[j]} Δ{_n(sum(x or 0 for x in seg))} px {_n(dp)}")
    out.append("per 5 min: " + " | ".join(rows[-10:]))
    fhi, flo = fr.get("fhi") or [], fr.get("flo") or []
    mags = sorted(abs(x) for x in w if x is not None)
    med = mags[len(mags) // 2] if mags else 0
    big = sorted((j for j in range(s, e + 1) if d[j] is not None and abs(d[j]) >= BIG_X * med and d[j]), key=lambda j: -abs(d[j]))[:3]
    if not big:
        out.append(f"no big bar in the window (none at {BIG_X:g}x the window's median bar or more)")
    for j in sorted(big):
        aft = range(j + 1, min(j + 6, e + 1))
        if not aft or not fhi or not flo or flo[j] is None or fhi[j] is None:
            ft = "too new to judge the follow-through"
        elif d[j] < 0:
            m = min(flo[k] for k in aft if flo[k] is not None)
            ft = (f"NO lower low in the next {len(aft)} min (low stayed {_p(m)})" if m >= flo[j] else f"lower low {_p(m)} after it")
        else:
            m = max(fhi[k] for k in aft if fhi[k] is not None)
            ft = (f"NO higher high in the next {len(aft)} min (high stayed {_p(m)})" if m <= fhi[j] else f"higher high {_p(m)} after it")
        v = (fr.get("fvol") or [None] * (j + 1))[j]
        out.append(f"big bar {mins[j]}: delta {_n(d[j])} lots" + (f" of {v:,.0f}" if v else "")
                   + (f" · range {_p(flo[j])}–{_p(fhi[j])}" if flo and fhi and flo[j] is not None else "") + f" · {ft}")
    fo = fr.get("fo") or []
    odd = [mins[j] for j in range(s, e + 1) if d[j] and len(fo) > j and fo[j] is not None and fut[j] is not None
           and (fut[j] - fo[j]) * d[j] < 0]
    if odd:
        out.append(f"candle against its delta ({len(odd)} bars): " + " ".join(odd[-8:]))
    bd = [x for x in (fr.get("ctx") or {}).get("bada") or () if mins[s] <= str(x.get("time") or "") <= mins[e]]
    for x in bd:
        out.append(f"big print {x['time']}: {'buyer' if x.get('side', 0) > 0 else 'seller'} {x.get('lots'):,} lots at {_p(x.get('p'))} (one price)")
    import decoder_log
    late = decoder_log.late_note(fr.get("ctx"), mins[e])           # late-start Task 5
    if late:
        out.append("big prints: " + late)
    return "\n".join(out)


def footprint(fr, a, ctx):
    a = dict(a)
    if not a.get("frm") and not a.get("minutes"):
        a["minutes"] = 5
    s, e = _span(fr, a)
    if e - s > 59:
        s = e - 59
    rows = _dext(fr, rf"{fr['idx']} [A-Z]{{3}} FUT", s, e)
    if not rows:
        return CC + f"no Dext footprint file for {fr['idx']} futures on {fr['day']} (ask `flow` for the per-minute delta)"
    lot, mins, by = fr.get("lot") or 1, fr["mins"], {}
    for c in rows.values():
        for lv in c.get("levels") or ():
            p = round(lv["price"])
            x = by.setdefault(p, [0, 0])
            x[0] += (lv.get("buy_volume") or 0) / lot
            x[1] += (lv.get("sell_volume") or 0) / lot
    if not by:
        return CC + "the Dext rows in this window carry no price levels"
    lo_p, hi_p = min(by), max(by)
    near = a.get("price")
    if isinstance(near, (int, float)):
        by = {p: v for p, v in by.items() if abs(p - near) <= 10}
        if not by:
            return CC + f"no trade within 10 pts of {_p(near)} in {mins[s]}–{mins[e]} (traded {_p(lo_p)}–{_p(hi_p)})"
    tb, ts = sum(v[0] for v in by.values()), sum(v[1] for v in by.values())
    out = [f"FOOTPRINT (Dext, {fr['idx']} fut, lots, prices rounded to 1 pt) · {mins[s]}–{mins[e]} · traded {_p(lo_p)}–{_p(hi_p)}"
           + (f" · within 10 pts of {_p(near)}" if isinstance(near, (int, float)) else ""),
           f"buy {tb:,.0f} · sell {ts:,.0f} · delta {_n(tb - ts)} lots"]
    top = sorted(by, key=lambda p: -(by[p][0] + by[p][1]))[:6]
    for p in sorted(top, reverse=True):
        b, sl = by[p]
        out.append(f"{_p(p)}: buy {b:,.0f} · sell {sl:,.0f} · delta {_n(b - sl)}")
    bot, topp = min(by), max(by)
    for p, name, v in ((bot, "low", by[bot]), (topp, "high", by[topp])):
        out.append(f"at the window's {name} {_p(p)}: buy {v[0]:,.0f} · sell {v[1]:,.0f}")
    pk = max(by, key=lambda p: abs(by[p][0] - by[p][1]))            # the most one-sided price, and whether price accepted it
    dk, last = by[pk][0] - by[pk][1], (fr.get("fut") or [None])[e]
    if isinstance(last, (int, float)) and dk:
        who = "sellers hit" if dk < 0 else "buyers lifted"
        took = (last < pk) if dk < 0 else (last > pk)
        out.append(f"most one-sided price {_p(pk)}: {who} {abs(dk):,.0f} lots more than the other side · the window closed at "
                   f"{_p(last)}, " + ("beyond it: the push was accepted" if took else
                                      "back on the other side of it: the push was ABSORBED there [I]"))
    return "\n".join(out)


def structure(fr, a, ctx):
    mins, fut = fr["mins"], fr.get("fut") or []
    fhi, flo, c = fr.get("fhi") or fut, fr.get("flo") or fut, fr.get("call") or {}
    e = len(mins) - 1
    out = [f"STRUCTURE {fr['idx']} · {mins[e]} · price {_p(fut[e])}"]
    ms = (fr.get("mstate") or [None])[-1]
    out.append(f"market state: {ms['word']} since {ms.get('since')} — {ms.get('why')} · {ms.get('line')}" if ms
               else f"market state: {CC}no state in this frame")
    out += [x for x in (c.get("leg"), c.get("swing"), c.get("day")) if x]
    pv = (fr.get("pivots") or [])[-6:]
    out.append("swings (H / L, HH HL LH LL): " + " → ".join(f"{p.get('lab')} {_p(p.get('px'))} {p.get('t')}" for p in pv) if pv
               else f"swings: {CC}no confirmed pivot yet")
    hi = max((x, t) for x, t in zip(fhi, mins) if x is not None)
    lo = min((x, t) for x, t in zip(flo, mins) if x is not None)
    out.append(f"day range {_p(lo[0])} ({lo[1]}) – {_p(hi[0])} ({hi[1]}) · {hi[0] - lo[0]:,.0f} pts")
    f15 = [j for j, t in enumerate(mins) if t < "09:30"]
    if f15 and mins[0] <= "09:16":
        h, l = max(fhi[j] for j in f15 if fhi[j] is not None), min(flo[j] for j in f15 if flo[j] is not None)
        out.append(f"first 15 min {_p(l)}–{_p(h)} · price is " + ("above it" if fut[e] > h else "below it" if fut[e] < l else "inside it"))
    else:
        out.append(f"first 15 min: {CC}the frame starts at {mins[0]}")
    b3 = ((fr.get("exec") or {}).get("b3") or [None])[-1]
    vw = fr.get("vwap") or []
    if b3 and b3[2]:
        out.append(f"her 3-min bands (bar {b3[0]}): VWAP {_p(b3[1])} · σ {b3[2]:.0f} · price {(fut[e] - b3[1]) / b3[2]:+.1f}σ · "
                   f"u2 {_p(b3[1] + 2 * b3[2])} u3 {_p(b3[1] + 3 * b3[2])} · d2 {_p(b3[1] - 2 * b3[2])} d3 {_p(b3[1] - 3 * b3[2])}")
    elif vw and vw[e] is not None:
        out.append(f"session VWAP {_p(vw[e])} (1-min; her 3-min bands are NIFTY's plan only)")
    if len(vw) > 30 and vw[e] is not None and vw[e - 30] is not None:
        sl = vw[e] - vw[e - 30]
        out.append(f"VWAP slope {_n(sl, d=1)} pts in 30 min → " + ("rising" if sl > 2 else "falling" if sl < -2 else "flat"))
    tch = next((j for j in range(e, -1, -1) if vw and vw[j] is not None and flo[j] is not None and flo[j] <= vw[j] <= fhi[j]), None)
    out.append(f"VWAP last touched {mins[tch]} ({M(mins[e]) - M(mins[tch])} min ago)" if tch is not None
               else "VWAP not touched since the frame's first minute")
    return "\n".join(out)


def effort(fr, a, ctx):
    """Points moved per 100 lots of Dext delta, swing leg by swing leg, and inside the live leg (first half vs second)."""
    mins, fut, d = fr["mins"], fr.get("fut") or [], fr.get("delta") or []
    ix = {m: j for j, m in enumerate(mins)}
    pts = [(p["t"], p["px"]) for p in fr.get("pivots") or () if p.get("t") in ix]
    leg = ((((fr.get("legs") or {}).get("rows") or [{}])[-1]).get("leg")) or {}
    if leg.get("extreme_t") in ix and (not pts or pts[-1][0] < leg["extreme_t"]):
        pts.append((leg["extreme_t"], leg["extreme"]))
    out = ["EFFORT · points per 100 lots of Dext delta (more points per lot = easy; fewer = the pusher is being absorbed) [I]"]
    for (t0, p0), (t1, p1) in list(zip(pts, pts[1:]))[-5:]:
        seg = d[ix[t0] + 1:ix[t1] + 1]
        dd = sum(x or 0 for x in seg)
        if not seg or any(x is None for x in seg) or not dd:
            out.append(f"{t0}→{t1} {_n(p1 - p0)} pts: {CC}Dext delta missing or flat in the leg")
            continue
        out.append(f"{t0}→{t1} {'▲' if p1 > p0 else '▼'} {abs(p1 - p0):,.0f} pts on delta {_n(dd)} lots = "
                   f"{abs(p1 - p0) / abs(dd) * 100:.1f} pts per 100 lots" + ("" if (p1 - p0) * dd > 0 else " (delta AGAINST the move)"))
    if len(out) == 1:
        out.append(f"swing legs: {CC}fewer than two confirmed pivots")
    h = _halves(fr, leg, ix)
    out.append(h[2] if h else f"inside the live leg: {CC}no leg of 6 minutes or more with Dext delta on its side in both halves")
    return "\n".join(out)


def _halves(fr, leg, ix):
    """A442's EFFORT: the leg's first and second half, points per lot -> (e1, e2, text), or None when it cannot be read."""
    fut, d = fr.get("fut") or [], fr.get("delta") or []
    a, b = ix.get(leg.get("origin_t")), ix.get(leg.get("extreme_t"))
    if a is None or b is None or b - a < 6:
        return None
    h = (a + b) // 2
    d1, d2 = [x for x in d[a + 1:h + 1] if x is not None], [x for x in d[h + 1:b + 1] if x is not None]
    S = leg.get("dir") or 0
    if (b - a) - len(d1) - len(d2) > DEXT_HOLES or not d1 or not d2:     # A463: a couple of empty minutes are skipped, not fatal
        return None
    if not sum(d1) or not sum(d2) or S * sum(d1) < 0 or S * sum(d2) < 0:
        return None
    e1, e2 = abs(fut[h] - fut[a]) / abs(sum(d1)), abs(fut[b] - fut[h]) / abs(sum(d2))
    return e1, e2, (f"inside the {'▲' if S > 0 else '▼'} leg {leg['origin_t']}–{leg['extreme_t']}: first half {e1 * 100:.1f}, second half "
                    f"{e2 * 100:.1f} pts per 100 lots → " + ("the pusher is paying MORE per point (absorbed)" if e2 < e1
                                                              else "the pusher is not paying more"))


def plan(fr, a, ctx):
    ex, c = fr.get("exec"), fr.get("call") or {}
    mins, fut = fr["mins"], fr.get("fut") or []
    out = [f"HER PLAN {fr['idx']} · {mins[-1]}"]
    if not isinstance(ex, dict):
        out.append(f"plan: {CC}her zone plan runs on NIFTY only")
    elif not ex.get("ok"):
        out.append(f"plan: {ex.get('why') or CC + 'the plan did not build'}")
    else:
        out.append(f"state {ex.get('state')} · {ex.get('line')}")
        out += [f"  {x}" for x in (ex.get("ticket") or ex.get("last") or [])[:12]]
        out += [f"  path: {x}" for x in (ex.get("path") or [])[:5]]
        out += [f"  exit: {x.get('text')}" for x in ex.get("exits") or () if isinstance(x, dict)]
        mk = ex.get("marks") or []
        out.append("signals today: " + (" | ".join(f"{m.get('t')} {m.get('side')} {m.get('label')} [{' · '.join(m.get('checks') or [])}]"
                                                   for m in mk[-6:]) if mk else "none yet"))
        b3 = (ex.get("b3") or [None])[-1]
        if b3 and b3[2] and fut:
            z = (fut[-1] - b3[1]) / b3[2]
            lo, hi = (fr.get("flo") or fut)[-1], (fr.get("fhi") or fut)[-1]
            zone = ("in the SELL zone (u2–u3)" if hi >= b3[1] + 2 * b3[2] else "in the BUY zone (d2–d3)" if lo <= b3[1] - 2 * b3[2]
                    else "between the bands: no zone touched on this bar")
            out.append(f"zone now: price {_p(fut[-1])} is {z:+.1f}σ from her 3-min VWAP {_p(b3[1])} → {zone} · "
                       f"u2 {_p(b3[1] + 2 * b3[2])} · d2 {_p(b3[1] - 2 * b3[2])} · room to VWAP {abs(fut[-1] - b3[1]):,.0f} pts")
    zc = [z for z in fr.get("zone_cards") or () if isinstance(z, dict)][-2:]
    for z in zc:
        out.append(f"zone card {z.get('t')} {z.get('side')} {z.get('band')}: {z.get('verdict')} — {z.get('why')} · "
                   + " · ".join(("✓ " if s.get("ok") else "✗ " if s.get("ok") is False else "? ") + str(s.get("text"))
                                for s in z.get("signs") or ()))
    hs = c.get("her_setup") or []
    out.append("FADE / FADE-D / RIDE today: " + (" | ".join(map(str, hs)) if hs else "none logged"))
    return "\n".join(out)


def levels(fr, a, ctx):
    mins, fut, cx, c = fr["mins"], fr.get("fut") or [], fr.get("ctx") or {}, fr.get("call") or {}
    px, spot = fut[-1], (fr.get("spot") or [None])[-1]
    out = [f"LEVELS {fr['idx']} · {mins[-1]} · fut {_p(px)} · spot {_p(spot, 's')} (a strike is spot; a futures level is f)"]
    rows = []
    for k, v in (cx.get("levels") or {}).items():
        if isinstance(v, (int, float)):
            rows.append((v, f"{k} {_p(v)}"))
    vp = cx.get("vp") or {}
    for k, name in (("poc", "PD POC"), ("vah", "PD value high"), ("val", "PD value low")):
        if isinstance(vp.get(k), (int, float)):
            rows.append((vp[k], f"{name} {_p(vp[k])}"))
    b3 = ((fr.get("exec") or {}).get("b3") or [None])[-1]
    if b3 and b3[2]:
        rows += [(b3[1] + n * b3[2], f"{'VWAP' if not n else ('u' if n > 0 else 'd') + str(abs(n))} {_p(b3[1] + n * b3[2])}")
                 for n in (-3, -2, 0, 2, 3)]
    hi, lo = max(x for x in (fr.get("fhi") or fut) if x is not None), min(x for x in (fr.get("flo") or fut) if x is not None)
    rows += [(hi, f"day high {_p(hi)}"), (lo, f"day low {_p(lo)}")]
    for v, txt in sorted(rows, reverse=True):
        out.append(f"{txt} · {_n(v - px)} pts from price")
    out.append(c.get("pdvp") or f"PD profile: {cx.get('vp_why') or CC + 'no prior-day profile in this frame'}")
    for sd, name in (("ce", "CE wall above"), ("pe", "PE wall below")):
        w = (c.get("walls") or {}).get(sd) or {}
        out.append(f"{name}: {_p(w.get('k'), 's')} ({_p(w.get('f'))}) {w.get('oi')}L {w.get('state')}" if w.get("k")
                   else f"{name}: none read")
    st = ctx.get("drawn")
    if st is None:
        out.append(f"her drawn lines: {CC}no drawn state in a replay")
    else:
        dr = ([f"line {_p(x['level'], x['frame'])}" for x in st.get("lines") or ()]
              + [f"zone {_p(x['lo'], '')}–{_p(x['hi'], x['frame'])}" for x in st.get("zones") or ()]
              + [f"watch {_p(x['level'], x['frame'])}" + (f" (hit {x['hit']})" if x.get("hit") else "") for x in st.get("watches") or ()]
              + [f"watch {str(x.get('echo')).split(':')[0]}" + (f" (hit {x['hit']})" if x.get("hit") else "") for x in st.get("conds") or ()])
        out.append("drawn on her chart: " + (" · ".join(dr) if dr else "nothing"))
    return "\n".join(out)


def sync(fr, a, ctx):
    s, e = _span(fr, a)
    mins, b = fr["mins"], _base(s)
    out, dirs = [f"CROSS-INDEX · {mins[s]}–{mins[e]} (spot, points) · context, not a vote"], []
    for k, name in (("nf", "NIFTY"), ("sx", "SENSEX"), ("bnf", "BANKNIFTY (witness)")):
        x = fr.get(k) or []
        if len(x) > e and x[e] is not None and x[b] is not None:
            dirs.append(1 if x[e] > x[b] else -1 if x[e] < x[b] else 0)
            out.append(f"{name} {_n(x[e] - x[b], d=0)} pts ({_p(x[b], 's')} → {_p(x[e], 's')})")
        else:
            out.append(f"{name}: {CC}no price in this frame for the window")
    if len(dirs) == 3:
        out.append("all three the same way" if len(set(dirs)) == 1 and dirs[0] else "they are NOT together")
    xs = (fr.get("call") or {}).get("xstate") or {}
    out += [str(x) for x in xs.get("why") or ()][:3]
    for i, p in (ctx.get("peers") or {}).items():
        pc = (p or {}).get("call") or {}
        out.append(f"{i}: {pc.get('word')} since {pc.get('since')} · {pc.get('leg')}" if (p or {}).get("ok") and pc.get("word")
                   else f"{i}: {CC}no live frame")
    return "\n".join(out)


def sheet_tool(fr, a, ctx):
    """A471: daybook.sheet as its lines."""
    import daybook
    return "\n".join(daybook.sheet_lines(daybook.sheet(fr, str(a.get("upto") or "")[:5] or None)))


def story_tool(fr, a, ctx):
    """A469: daybook.story's lines -- the day as chapters, every number TapeMap's."""
    import daybook
    st = daybook.story(fr, str(a.get("upto") or "")[:5] or None)
    return "\n".join(st["lines"]) if st.get("ok") else str(st.get("why"))


def dayread_tool(fr, a, ctx):
    """A502: daybook.dayread's lines -- the whole day READ by code: merged chapters, what they say together, where it stands,
    the three things that would change it, the gaps."""
    import daybook
    dr = daybook.dayread(fr, str(a.get("upto") or "")[:5] or None)
    return "\n".join(dr["lines"]) if dr.get("ok") else str(dr.get("why"))


def day_file(fr, a, ctx):
    """A464: daybook.day as compact JSON text -- the whole day (or up to `upto`), every number TapeMap's own."""
    import json
    import daybook
    up = str(a.get("upto") or "")[:5] or None
    return json.dumps(daybook.day(fr, up, bool(a.get("compact"))), ensure_ascii=False, separators=(",", ":"), default=str)


def day_log(fr, a, ctx):
    mins, out, last = fr["mins"], [f"THE DAY SO FAR {fr['idx']} · to {fr['mins'][-1]}"], None
    for m in fr.get("mstate") or ():
        if m.get("word") != last:
            last = m.get("word")
            out.append(f"{m.get('t')} state → {last} — {m.get('why')}")
    out = out[:1] + out[1:][-10:]
    last, acts = None, []
    for t, x in zip(mins, (fr.get("reads") or {}).get("action") or ()):
        if isinstance(x, dict) and x.get("word") != last:
            last = x.get("word")
            acts.append(f"{t} {last}")
    if acts:
        out.append("action word: " + " → ".join(acts[-10:]))
    for m in ((fr.get("exec") or {}).get("marks") or [])[-6:]:
        out.append(f"signal {m.get('t')} {m.get('side')}: {m.get('label')}")
    for r in (fr.get("runs") or [])[-4:]:
        out.append(f"futures OI run {r.get('start')}–{r.get('khatam') or 'live'}: {r.get('kind')} {r.get('dir')} {r.get('lots'):+,} lots")
    return "\n".join(out)


# ---- A442: the pieces as changes; her trade ------------------------------------------------------------------------------

def turns(fr, S, i=None):
    """A442 (look_turns.py, the same definitions): each piece at minute index i for a trade of side S (+1 BUY, -1 SELL) ->
    {piece: (state, text)}; state "turned" (it was against the trade and has stopped), "against" (against it now), "flat"
    (neither), or None (could not read; the text says why)."""
    mins, fut, d, oi = fr["mins"], fr.get("fut") or [], fr.get("delta") or [], fr.get("oi") or []
    i = len(mins) - 1 if i is None else i
    out = {p: (None, f"{p}: {CC}under 30 minutes of data before {mins[i]}") for p in PIECES}
    if i >= 30:
        k = i                                         # A463: live, Dext writes a minute after it closes -- end the window at the
        while k > i - DEXT_LAG and k > 30 and d[k] is None:   # newest minute that HAS Dext (said), never at an empty one
            k -= 1
        a, b = d[k - 29:k - 14], d[k - 14:k + 1]
        gap = sum(x is None for x in a + b)
        if gap <= DEXT_HOLES and any(x is not None for x in a) and any(x is not None for x in b):
            sa, sb = sum(x for x in a if x is not None), sum(x for x in b if x is not None)
            was, now = S * sa < 0, S * sb < 0
            out["CVD"] = ("against" if now else "turned" if was else "flat",
                          f"CVD {_n(sa)} lots in the 15 min before · {_n(sb)} in the last 15"
                          + (f" (Dext to {mins[k]})" if k < i else "") + (f" · {gap} min without Dext, not counted" if gap else ""))
        else:
            out["CVD"] = (None, f"CVD: {CC}Dext delta missing for {gap} of the last 30 min (Dext app / bridge)")
        o = oi[i - 30:i + 1] if len(oi) > i else []
        if len(o) == 31 and None not in (o[0], o[15], o[30]):
            was = o[15] > o[0] and S * (fut[i - 15] - fut[i - 30]) < 0
            now = o[30] > o[15] and S * (fut[i] - fut[i - 15]) < 0
            w = lambda dp, do: OI_WORD[(1 if dp > 0 else -1, 1 if do > 0 else -1)] if dp and do else "flat"  # noqa: E731
            out["FUT OI"] = ("against" if now else "turned" if was else "flat",
                             f"futures OI {w(fut[i - 15] - fut[i - 30], o[15] - o[0])} in the 15 min before · "
                             f"{w(fut[i] - fut[i - 15], o[30] - o[15])} in the last 15")
        else:
            out["FUT OI"] = (None, f"FUT OI: {CC}futures OI missing in the last 30 min")
    lad, t = fr.get("ladder") or {}, mins[i]
    ts = (t, HM(M(t) - 5), HM(M(t) - 15), HM(M(t) - 30))
    if all(x in lad for x in ts):
        sd = "ce" if S > 0 else "pe"                  # the side written AGAINST the trade: calls against a buy, puts against a sell

        def chg(a, b):
            return sum(lad[b][sd][k] - lad[a][sd][k] for k, v in lad[b][sd].items()
                       if v is not None and lad[a][sd].get(k) is not None)
        t0, t1 = chg(ts[3], ts[2]), chg(ts[1], ts[0])
        out["WRITERS"] = ("against" if t1 > 0 else "turned" if t0 > 0 else "flat",
                          f"{sd.upper()} writers {_n(t0, 'L', 1)} in the 15 min before · {_n(t1, 'L', 1)} in the last 5")
    else:
        out["WRITERS"] = (None, f"WRITERS: {CC}the option ladder lacks a minute of the last 30")
    row = next((r for r in reversed((fr.get("legs") or {}).get("rows") or []) if r.get("t") <= t), None)
    leg = (row or {}).get("leg") or {}
    against = leg.get("dir") == -S
    h = _halves(fr, leg, {m: j for j, m in enumerate(mins)}) if against else None
    out["EFFORT"] = (("turned" if h[1] < h[0] else "flat", h[2]) if h else
                     (None, "EFFORT: nothing to read — no leg is running against the trade (effort reads the side pushing "
                      "against you)") if not against else
                     (None, f"EFFORT: {CC}the leg against the trade is under 6 min, or Dext is missing in it"))
    return out


def open_trade(fr):
    """Her open trade on this frame: the plan's lane (execute + trade_lane; her marked NIFTY trade when the plan holds
    none) -> {t, side, px, stop, m0, her} or None."""
    ln = (fr.get("exec") or {}).get("lane")
    return ln if isinstance(ln, dict) and ln.get("side") in ("BUY", "SELL") and ln.get("m0") and not ln.get("x") else None


def _turn_lines(fr, side, m0, px=None):
    mins, fut = fr["mins"], fr.get("fut") or []
    S = 1 if side == "BUY" else -1
    T = turns(fr, S)
    age = M(mins[-1]) - M(m0)
    j = next((k for k, t in enumerate(mins) if t >= m0), None)
    px = px if isinstance(px, (int, float)) else fut[j] if j is not None else None
    pts = S * (fut[-1] - px) if px is not None and fut[-1] is not None else None
    tn = [p for p in PIECES if T[p][0] == "turned"]
    ag = [p for p in PIECES if T[p][0] == "against"]
    head = (f"{side} from {m0} · {age} min in · " + (f"{_n(pts)} pts (entry {_p(px)}, now {_p(fut[-1])})" if pts is not None
                                                     else CC + "no entry price"))
    return T, age, pts, tn, ag, head


def trade(fr, a, ctx):
    out, tr = [f"HER TRADE {fr['idx']} · {fr['mins'][-1]}"], open_trade(fr)
    side, m0 = str(a.get("side") or "").upper(), str(a.get("entry_time") or "")[:5]
    try:
        marked = ctx["trades"]() if ctx.get("trades") else None
    except Exception as ex:                          # noqa: BLE001
        marked = None
        out.append(f"her marked trades: {CC}the hold record failed ({type(ex).__name__})")
    for m in marked or ():
        t, v = m.get("trade") or {}, m.get("voice") or {}
        out.append(f"marked: {t.get('idx')} {t.get('k'):g} {t.get('side')} {t.get('role')} in at {t.get('t0')} @{t.get('p0')}")
        out.append("  THE ONE VOICE (EXIT > WARN > TIGHTEN > HOLD): " + (
            f"{v.get('state')} since {v.get('since')} · " + " · ".join(str(v[k]) for k in ("l1", "l2", "l3", "l4", "l5", "l6") if v.get(k))
            if v.get("ok") else str(v.get("why") or CC + "no voice yet")))
    if marked == []:
        out.append("her marked trades: none open")
    elif marked is None and not ctx.get("trades"):
        out.append(f"her marked trades: {CC}a replay has no hold record")
    if side in ("BUY", "SELL") and re.fullmatch(r"\d\d:\d\d", m0):
        what = f"a {side} from {m0} (as asked)"
        px = None
    elif tr:
        side, m0, px = tr["side"], tr["m0"], tr.get("px")
        what = ("your marked trade" if tr.get("her") else "the plan's open trade") + (f" · stop {_p(tr['stop'])}" if tr.get("stop") else "")
    else:
        out.append("the plan holds no open trade; say side and entry_time to read a trade as if taken")
        return "\n".join(out)
    if m0 > fr["mins"][-1]:
        return "\n".join(out + [f"{what}: {CC}{m0} is after this frame's last minute {fr['mins'][-1]}"])
    T, age, pts, tn, ag, head = _turn_lines(fr, side, m0, px)
    out.append(f"{what}: {head}")
    out += [f"  {p}: {(T[p][0] or 'could not check').upper()} · {T[p][1]}" for p in PIECES]
    out.append(f"turned toward the trade: {len(tn)} of 4" + (f" ({', '.join(tn)})" if tn else "")
               + f" · against it now: {len(ag)}" + (f" ({', '.join(ag)})" if ag else ""))
    out.append("the record (A442, a weight, not odds): about 15 min in, holding paid when two or more had turned, and lost when none had")
    for ln in ((tr or {}).get("lines") or [])[-5:]:
        out.append(f"  lane {ln.get('t')} {ln.get('dir')} {ln.get('text')}")
    return "\n".join(out)


def partner(fr):
    """THE IN-TRADE PARTNER, plain code (no model call): her open trade read once a minute -> None (no open trade, or under
    15 minutes in) or {"id", "word", "line", "q"}. Inside the 15-minute mark's window the word is A442's own read (BACKED:
    two or more turned · THIN: one · NOT BACKED: none); after it the now-read (AGAINST: two or more of CVD / futures OI /
    writers against her now · WITH otherwise). `line` is what she is told even with no AI key; `q` is what the analyst is asked."""
    tr = open_trade(fr)
    if not tr or not fr.get("mins"):
        return None
    T, age, pts, tn, ag, head = _turn_lines(fr, tr["side"], tr["m0"], tr.get("px"))
    if age < TURN_AT:
        return None
    if age < TURN_AT + TURN_SAY:
        word = "BACKED" if len(tn) >= 2 else "THIN" if tn else "NOT BACKED"
        tail = (f"turned toward you {len(tn)} of 4" + (f": {', '.join(tn)}" if tn else "")
                + " · the record: holding paid when two or more had turned by now, and lost when none had")
    else:
        now = [p for p in ag if p != "EFFORT"]
        word = "AGAINST" if len(now) >= AGAINST_N else "WITH"
        tail = (f"against you now: {', '.join(now)}" if now else "nothing has turned against you") + (
            f" · still turned your way: {', '.join(tn)}" if tn else "")
    mine = bool(tr.get("her"))                       # her marked trade, or the plan's own (paper unless she took it)
    line = f"{'IN TRADE' if mine else 'PLAN TRADE (yours if you took it)'} {head} · {word} · {tail}"
    q = ((f"I am in the {tr['side']} from {tr['m0']}" if mine else f"The plan is in the {tr['side']} from {tr['m0']} (mine if I took it)")
         + f". {line}. Is the trade working or turning against me? Use the trade tool, then "
         "say which pieces changed since the entry and what would change the read. Her exits are the plan's own: never suggest "
         "a cut, a book or a tighter stop.")
    return {"id": f"{fr.get('day')}|{tr.get('t') or tr['m0']}|{tr['side']}", "word": word, "line": line, "q": q}


def partner_fire(prev, word):
    """Speak on: the 15-minute read (once), a turn to AGAINST, and a turn back to WITH after AGAINST. Never on a repeat."""
    if word in ("BACKED", "THIN", "NOT BACKED"):
        return prev is None
    return word != prev and (word == "AGAINST" or prev == "AGAINST")


# ---- the actions: jarvis_cmd's own grammar, nothing else ---------------------------------------------------------------

def _lv(a, key="level"):
    v, fr = a.get(key), str(a.get("frame") or "").lower()[:1]
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not 1000 <= v < 1e6 or fr not in ("s", "f"):
        return None
    return f"{v:.10g}{fr}"                           # never :g -- it keeps 6 digits, and 25312.55 became the line 25312.5


HELD = {"line": "drawn", "zone": "drawn", "watch": "set", "cwatch": "set", "remove": "removed"}   # the grammar's kinds an
# action may propose, and the word for what has NOT happened yet (never a mark, a flat or a note: those are hers alone)


def _act(ctx, text):
    if isinstance(ctx.get("hold"), list):              # PROPOSED, NOT DRAWN (her page asked with `hold`): the line is read by
        p = jarvis_cmd.parse(text)                     # the grammar's own parser (pure: nothing written, nothing drawn) and
        why = p.get("error") or (None if p.get("kind") in HELD else p.get("reply") or "not a line, a zone, a watch or a remove")
        if not why and p["kind"] == "cwatch":          # kept for her; she keeps it by sending the same line herself
            why = None if translate(p["text"])[0] else translate(p["text"])[1]
        if why:
            return "not done: " + str(why)
        if text not in ctx["hold"]:
            ctx["hold"].append(text)
        w = HELD[p["kind"]]
        return (f"PROPOSED to her, NOT {w}: {text}. Nothing changed on her chart. She sees the proposal on her page and it is "
                f"{w} only if she keeps it. Tell her you propose it; never say it is {w}.")
    if not ctx.get("act"):
        return "could not do — this is a replay (or the server gave no command door): nothing was drawn"
    r = ctx["act"](text) or {}
    return (("done: " if r.get("ok") else "not done: ") + str(r.get("reply"))
            + "".join(f"\n{x}" for x in r.get("lines") or ()))


def draw_line(fr, a, ctx):
    lv = _lv(a)
    return _act(ctx, f"line {lv}") if lv else "not done: a line needs level (a price) and frame 's' (spot) or 'f' (futures)"


def draw_zone(fr, a, ctx):
    lo, hi = _lv(a, "low"), _lv(a, "high")
    return (_act(ctx, f"zone {lo[:-1]}-{hi}") if lo and hi
            else "not done: a zone needs low, high (prices) and frame 's' (spot) or 'f' (futures)")


def set_watch(fr, a, ctx):
    lv, words = _lv(a), " ".join(str(a.get("condition") or "").split())[:120]
    if lv:
        return _act(ctx, f"watch {lv}")
    if words and not re.search(r"\d", words):          # her words -> jarvis_watch's fixed list; a digit would be a level
        return _act(ctx, f"watch {words}")
    return ("not done: a watch is a price level (level + frame 's' / 'f') or one condition in words: call / put writers stop "
            "or start · futures OI turns · CVD turns · VWAP touch · u2 u3 d2 d3 · yesterday's thin zone · a new zone signal")


def remove_drawn(fr, a, ctx):
    v = a.get("level")
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        return "not done: say the level to remove (a line, a zone edge or a level watch)"
    return _act(ctx, f"remove {v:.10g}")


_WIN = {"minutes": {"type": "integer", "description": "the last N minutes (default 15)"},
        "frm": {"type": "string", "description": "window start HH:MM (instead of minutes)"},
        "to": {"type": "string", "description": "window end HH:MM (default: now)"}}
_IDX = {"index": {"type": "string", "description": "NIFTY (default), SENSEX or BANKNIFTY: another index's live frame"}}
_FR = {"frame": {"type": "string", "description": "'s' = spot, 'f' = futures"}}


def _spec(name, desc, props=None, req=()):
    return {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": dict(props or {}), "required": list(req)}}


TOOLS = {
    "option_oi": (option_oi, _spec("option_oi", "Option OI at chosen strikes, CE and PE: OI now (lakh), its change over the window, "
                                   "the last 5 min and since the open, the day's peak, writers adding / covering / flat, and WHO "
                                   "(the strike's own Dext order flow: writers opening, covering, buyers opening, longs exiting).",
                                   dict({"strikes": {"type": "array", "items": {"type": "integer"}, "description": "spot strikes, e.g. [25500]"},
                                         "side": {"type": "string", "description": "CE, PE or both (default both)"}}, **_WIN, **_IDX),
                                   ("strikes",))),
    "ladder": (ladder, _spec("ladder", "The option OI ladder ATM ± n strikes: CE / PE OI and 15-min change per strike, each side's "
                             "total change over 5 / 15 / 30 min, and its adds per 5 min for the last 30 (which side stopped first).",
                             dict({"n": {"type": "integer", "description": "strikes each side of ATM, 1-7 (default 5)"}}, **_IDX))),
    "futures": (futures, _spec("futures", "Futures over a window: price change, high / low, futures OI change and its word (fresh "
                               "longs / shorts, short covering, long unwinding), VWAP distance in σ, volume, per-5-min rows.",
                               dict(_WIN, **_IDX))),
    "flow": (flow, _spec("flow", "Dext order flow (NIFTY futures) over a window: delta, CVD today with its high / low, whether delta "
                         "and price agree, per-5-min delta vs price, the three biggest delta bars and whether price followed "
                         "through (a heavy sell bar with no lower low = absorbed), candles against their delta, big prints.",
                         dict(_WIN, **_IDX))),
    "footprint": (footprint, _spec("footprint", "Dext footprint (per price) of the futures over a short window (default last 5 min, "
                                   "at most 60): buy / sell lots at the busiest prices and at the window's high and low; an "
                                   "absorption read. `price` narrows it to within 10 pts of a futures level.",
                                   dict({"price": {"type": "number", "description": "a futures price to look around"}}, **_WIN, **_IDX))),
    "structure": (structure, _spec("structure", "Trend and structure: the market state word and why, the leg and swing lines, the "
                                   "last swings (HH / HL / LH / LL), the day's range, the first-15-minute range, her 3-min VWAP "
                                   "bands and where price is in σ, the VWAP slope, minutes since VWAP was touched.", _IDX)),
    "effort": (effort, _spec("effort", "Effort: points moved per 100 lots of Dext delta, swing leg by swing leg, and inside the "
                             "live leg (first half vs second half: is the pusher paying more per point).", _IDX)),
    "plan": (plan, _spec("plan", "Her zone plan now: state (WAIT / ARMED / TRIGGER / IN TRADE / OUT), the signal's ticket with "
                         "every check (DEEP, GRADE, TREND, LEG, STOPS, FLOW, XBAR), the open trade's path and exits, today's "
                         "signals, whether price is in her buy / sell zone now, the zone cards, FADE / FADE-D / RIDE today.", _IDX)),
    "levels": (levels, _spec("levels", "Every level with its distance from price: PDH / PDL / PDC / PWH / PWL, yesterday's POC and "
                             "value, the thin zones (LVN), her 3-min VWAP and bands, the day's high / low, the CE / PE walls, and "
                             "what is drawn on her chart (lines, zones, watches).", _IDX)),
    "sync": (sync, _spec("sync", "Cross-index: NIFTY, SENSEX and BANKNIFTY (witness) over a window, whether they move together, "
                         "the cross-index read, the other indices' state words. Context, not a vote.", dict(_WIN, **_IDX))),
    "trade": (trade, _spec("trade", "Her open trade: her marked trades with THE ONE VOICE (EXIT > WARN > TIGHTEN > HOLD), the "
                           "plan's open trade, and the four pieces read as changes since the entry (CVD, futures OI, writers, "
                           "effort: turned toward the trade / against it now). Give side + entry_time to read a trade as if taken.",
                           {"side": {"type": "string", "description": "BUY or SELL (optional)"},
                            "entry_time": {"type": "string", "description": "HH:MM (optional)"}})),
    "day_log": (day_log, _spec("day_log", "The day so far: each change of the market state word with its reason, the action word's "
                               "changes, her plan's signals, the futures OI runs.", _IDX)),
    "sheet": (sheet_tool, _spec("sheet", "THE READING SHEET (code): the six pieces each as one clear state with what changed -- price "
                                "vs her bands and VWAP, order flow (who pushed, did price follow), futures OI (who entered / left), "
                                "writers (who is writing, who STOPPED, who is BACK), levels, her setup + TapeMap's leg word -- and a "
                                "VERDICT by her rules (pause / first sign / turning / turn forming / real). Use it for 'what is going "
                                "on now', 'is it a top / bottom'.",
                                dict({"upto": {"type": "string", "description": "HH:MM, inclusive (default: now)"}}, **_IDX))),
    "story": (story_tool, _spec("story", "THE DAY'S STORY as chapters (code): one per leg between confirmed swings, plus any test "
                                "inside a leg; each with price from -> to, Dext delta, futures OI and its word, call / put writers "
                                "and whether they backed the move, levels crossed, VWAP touched, BADA PRINTs and pushes. Call it "
                                "when she asks for the story, what happened today, or the day so far.",
                                dict({"upto": {"type": "string", "description": "HH:MM, inclusive (default: now)"}}, **_IDX))),
    "dayread": (dayread_tool, _spec("dayread", "THE DAY READ (code): the whole day already READ -- the swings merged into chapters "
                                    "(a MOVE sets a new day low / high, everything between two moves is one INSIDE chapter), what "
                                    "the chapters say TOGETHER (futures OI across the day, which writers kept writing, effort, delta "
                                    "against price, big prints under water), where it STANDS (verdict, defenders, walls, a strike "
                                    "that changed role), the three things that would change it, the gaps. Call it when she asks "
                                    "for the day read, the whole day, or a story board.",
                                    dict({"upto": {"type": "string", "description": "HH:MM, inclusive (default: now)"}}, **_IDX))),
    "day": (day_file, _spec("day", "THE DAY FILE (structured JSON): the whole day up to a minute -- now (price, VWAP, bands, state, "
                            "leg, CVD), prior-day levels and profile, 15-minute blocks (price, Dext delta, CVD, futures OI and "
                            "its word, calls / puts added), events (state changes, her signals, pushes, BADA PRINTs, FADE / RIDE), "
                            "writers near ATM, her plan, what is missing. Use it to analyse the day, or the day up to a time she names.",
                            dict({"upto": {"type": "string", "description": "HH:MM, inclusive (default: now)"},
                                  "compact": {"type": "boolean", "description": "30-minute blocks, fewer events (small models)"}}, **_IDX))),
    "draw_line": (draw_line, _spec("draw_line", "ACTION: draw a horizontal line on her chart at a level. It persists and shows on "
                                   "her page. Only when she asks for a mark.", dict({"level": {"type": "number"}}, **_FR), ("level", "frame"))),
    "draw_zone": (draw_zone, _spec("draw_zone", "ACTION: draw a zone (two prices) on her chart. Only when she asks.",
                                   dict({"low": {"type": "number"}, "high": {"type": "number"}}, **_FR), ("low", "high", "frame"))),
    "set_watch": (set_watch, _spec("set_watch", "ACTION: set a watch that fires once and tells her: a price level (level + frame), "
                                   "or ONE condition in words (call / put writers stop or start, futures OI turns, CVD turns, VWAP "
                                   "touch, u2 u3 d2 d3, yesterday's thin zone, a new zone signal). Ten watches a day.",
                                   dict({"level": {"type": "number"}, "condition": {"type": "string"}}, **_FR))),
    "remove_drawn": (remove_drawn, _spec("remove_drawn", "ACTION: remove a line, a zone edge or a level watch at a level.",
                                         {"level": {"type": "number"}}, ("level",))),
}
SPECS = [s for _, s in TOOLS.values()]
ACTIONS = ("draw_line", "draw_zone", "set_watch", "remove_drawn")


def label(name, args):
    """What the page shows she can see he looked at: "option_oi 25500" · "flow 30m" · "draw_line 25300f"."""
    a = args if isinstance(args, dict) else {}
    bits = [",".join(str(int(float(k))) for k in a["strikes"])] if isinstance(a.get("strikes"), list) and a["strikes"] else []
    bits += [f"{a['frm']}–{a.get('to') or 'now'}"] if a.get("frm") else [f"{a['minutes']}m"] if a.get("minutes") else []
    bits += [_lv(a) or ""] if name in ACTIONS and _lv(a) else []
    bits += [str(a["index"]).upper()] if a.get("index") else []
    return " ".join([name.replace("_", " ")] + [b for b in bits if b])[:48]


def run(name, args, ctx):
    """One tool call -> its text (at most MAX_OUT characters). Never raises."""
    t = TOOLS.get(name)
    if not t:
        return f"could not check — no tool named {str(name)[:40]} (tools: {', '.join(TOOLS)})"
    a = args if isinstance(args, dict) else {}
    fr = (ctx or {}).get("frame") or {}
    i = str(a.get("index") or "").upper()
    if i and i != fr.get("idx"):
        fr = ((ctx or {}).get("peers") or {}).get(i) or {}
        if not fr.get("ok"):
            return f"could not check — no live {i} frame here (a replay builds one index)"
    if name not in ACTIONS and (not fr.get("ok") or not fr.get("mins")):
        return fr.get("why") or "could not check — no frame built yet"
    try:
        return str(t[0](fr, a, ctx or {}))[:MAX_OUT * 2 if name == "dayread" else MAX_OUT]   # A502: the day read ends with what would change it: never cut there
    except Exception as e:                           # noqa: BLE001 -- a tool's failure is a line, never the answer's
        return f"could not check — the {name} tool failed ({type(e).__name__})"
