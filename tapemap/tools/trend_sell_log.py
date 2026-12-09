"""tools/trend_sell_log.py -- HER TREND-SELL PATTERN, logged piece by piece (NOTEPAD A420; her "Yes, log it", 17 Nov 2026).

Her words: "first after a big move its made a pin bar ... and 15 min high was not broken plus - negative delta almost at the
top and as per our rules this is our sell zone ... it doesnt mean if we skip 2 earlier sell we will not take the next ... we
get a better price to sell ... small stoploss target maybe vwap or band beyond that". Mirrored for a buy against a down move.

At every zone signal of the plan lane (data/exec/<day>.jsonl: execute.triggers, her zone), one row in
data/trendsell/trendsell_<day>.jsonl:
  at_signal -- each piece as known at the signal's 3-min close, causal (Dext 5-min bars and 1-min futures closed by then):
      the trend context (beyond the first-15 range on the move's side since when; VWAP's 30-min slope with the move; the
      lane's VWAP-untouched minutes and depth); BIG = the day's record 15-min Dext bar with the move so far (its Δ, volume,
      x the median |Δ| of the earlier 15-min bars, minutes ago); PIN = a 5-min bar at the extreme whose wick is >= 60% of
      its range and >= 2x its body; HELD = complete 15-min bars since the top's first 15-min bar (no new extreme past TOL);
      D15 = the last complete 15-min bar's Δ; OI = futures OI from the BIG bar's end (Dext's tape, lakh shares).
  pattern -- the first close (the signal's own, then each 15-min close up to 30 min after it) where every piece holds: her
      entry there (the 1-min futures close), her stop (the extreme + TOL), and what it did to 15:00 on the 1-min futures:
      best, worst, stop hit, VWAP touched, the band beyond touched (the 1-min VWAP -/+ its SD). Else the pieces missing.
  after -- the signal's own outcome (first 1-min open after the post, its own stop = the extreme): the comparison group.
`pattern`'s outcome and `after` are written after the close and feed no causal field. No rate is computed: rows, judged by
her at 15 per group. Forward from 2026-11-18 (17 Nov is the day the pattern was described: in-sample). All numbers [M].

    python tools/trend_sell_log.py [YYYY-MM-DD]        (eod_capture.bat runs it after the close; re-runnable, rewrites the day)
"""
import datetime
import json
import math
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(DATA, "trendsell")
OPEN, LAST = 9 * 60 + 15, 15 * 60          # the 09:15 grid; outcomes to 15:00 (her practice)
TOL = 2.0                                  # pts: a top within this of the extreme is the same top; her stop sits this far past it
PIN_WICK, PIN_BODY = 0.6, 2.0              # a pin: wick >= 60% of the bar's range and >= 2x its body
WINDOW = 30                                # minutes after the signal in which the pattern may complete
FORWARD_FROM = "2026-11-18"


def M(t):
    return int(t[:2]) * 60 + int(t[3:5])


def HM(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def _jsonl(path):
    out = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue                        # a torn line
    except OSError:
        pass
    return out


def fives(rows):
    """Dext 5-min bars (tape_log rows, t in ms; or rows already keyed by `s`, minute of day) -> sorted, last copy wins."""
    by = {}
    for r in rows:
        s = r.get("s")
        if s is None and isinstance(r.get("t"), (int, float)):
            s = int(r["t"] / 1000 + 19800) % 86400 // 60
        if s is None or r.get("h") is None or r.get("l") is None:
            continue
        by[s] = {"s": s, "o": r.get("o"), "h": r["h"], "l": r["l"], "c": r.get("c"), "vol": r.get("vol") or 0,
                 "delta": r.get("delta") or 0, "oi": r.get("oi")}
    return [by[s] for s in sorted(by)]


def fifteens(f5):
    """Complete 15-min bars on the 09:15 grid (all three 5-min bars present)."""
    slots = {}
    for b in f5:
        slots.setdefault(OPEN + (b["s"] - OPEN) // 15 * 15, []).append(b)
    out = []
    for k in sorted(slots):
        bs = slots[k]
        if len(bs) == 3:
            out.append({"s": k, "h": max(b["h"] for b in bs), "l": min(b["l"] for b in bs), "c": bs[-1]["c"],
                        "vol": sum(b["vol"] for b in bs), "delta": sum(b["delta"] for b in bs), "oi": bs[-1]["oi"]})
    return out


def vwap(ones, upto):
    """(VWAP, SD) of the 1-min futures closed by minute `upto`, typical price weighted by volume; (None, None) if none."""
    pv = v = p2v = 0.0
    for k, x in ones.items():
        if OPEN <= M(k) and M(k) + 1 <= upto and x[4]:
            tp = (x[1] + x[2] + x[3]) / 3
            pv, v, p2v = pv + tp * x[4], v + x[4], p2v + tp * tp * x[4]
    if not v:
        return None, None
    w = pv / v
    return w, math.sqrt(max(p2v / v - w * w, 0.0))


def pieces(side, ones, five, C):
    """Each piece of her pattern as known at minute C (bars closed by C only)."""
    mv = 1 if side == "SELL" else -1                     # the move being faded: up for a sell
    f5 = [b for b in five if b["s"] + 5 <= C]
    f15 = [b for b in fifteens(f5) if b["s"] + 15 <= C]
    first = [ones[k] for k in ones if OPEN <= M(k) < OPEN + 15]
    hi15 = max(x[1] for x in first) if first else None
    lo15 = min(x[2] for x in first) if first else None
    since = None
    if first:
        for m in range(OPEN + 15, C):
            x = ones.get(HM(m))
            if x is None:
                continue
            if (x[3] > hi15) if mv > 0 else (x[3] < lo15):
                since = since if since is not None else m
            else:
                since = None
    w_now, _ = vwap(ones, C)
    w_then, _ = vwap(ones, C - 30)
    big, best = None, 0.0
    for i, b in enumerate(f15):
        if b["delta"] * mv > best:
            best, big = b["delta"] * mv, (i, b)
    big_out, oi_since = None, None
    if big:
        i, b = big
        earlier = [abs(x["delta"]) for x in f15[:i]]
        med = statistics.median(earlier) if len(earlier) >= 2 else None
        big_out = {"t": HM(b["s"]), "delta": b["delta"], "vol": b["vol"],
                   "x": round(abs(b["delta"]) / med, 1) if med else None, "ago": C - (b["s"] + 15)}
        if f5 and b["oi"] is not None and f5[-1]["oi"] is not None:
            oi_since = round((f5[-1]["oi"] - b["oi"]) / 1e5, 2)
    ext = ext_t = top_slot = None
    if f5:
        top = max(f5, key=(lambda b: b["h"]) if mv > 0 else (lambda b: -b["l"]))
        ext, ext_t = (top["h"] if mv > 0 else top["l"]), top["s"]
        near = [b for b in f5 if (b["h"] >= ext - TOL if mv > 0 else b["l"] <= ext + TOL)]
        top_slot = OPEN + (near[0]["s"] - OPEN) // 15 * 15
    pin = None
    for b in f5:
        if (big and b["s"] < big[1]["s"]) or b["o"] is None or b["c"] is None:   # A479: no open/close = not judged
            continue
        rng, body = b["h"] - b["l"], abs((b["c"] or 0) - (b["o"] or 0))
        wick = (b["h"] - max(b["o"], b["c"])) if mv > 0 else (min(b["o"], b["c"]) - b["l"])
        at_top = b["h"] >= ext - TOL if mv > 0 else b["l"] <= ext + TOL
        if at_top and rng > 0 and wick >= PIN_WICK * rng and wick >= PIN_BODY * max(body, 0.5):
            pin = {"t": HM(b["s"]), "wick": round(wick / rng, 2)}
    held_n = sum(1 for b in f15 if top_slot is not None and b["s"] > top_slot)
    d15 = f15[-1]["delta"] if f15 else None
    missing = []
    if not big_out:
        missing.append("no big move with the trend")
    elif ext_t is not None and ext_t < big[1]["s"]:
        missing.append("the top came before the big move")
    if not pin:
        missing.append("no pin at the top")
    if held_n < 1:
        missing.append("15-min high not held yet")
    if d15 is None or d15 * mv >= 0:
        missing.append("last 15-min Δ not against the move")
    return {"known": HM(C), "first15": {"hi": hi15, "lo": lo15}, "beyond_first15_since": HM(since) if since is not None else None,
            "vwap_slope30": round((w_now - w_then) * mv, 1) if w_now is not None and w_then is not None else None,
            "big": big_out, "ext": ext, "pin": pin, "held_n": held_n, "d15": d15, "oi_since_big": oi_since,
            "missing": missing}


def walk(ones, start, side, entry, stop):
    """From minute `start` to 15:00 on the 1-min futures: best / worst pts, the stop, VWAP and the band beyond touched."""
    S = 1 if side == "BUY" else -1
    pv = v = p2v = 0.0
    best = worst = 0.0
    stop_t = vwap_t = band_t = last = None
    for m in range(OPEN, LAST):
        x = ones.get(HM(m))
        if x is None:
            continue
        o, h, l, c, vol = x[:5]
        if vol:
            tp = (h + l + c) / 3
            pv, v, p2v = pv + tp * vol, v + vol, p2v + tp * tp * vol
        if m < start or not v:
            continue
        w = pv / v
        sd = math.sqrt(max(p2v / v - w * w, 0.0))
        band = w - sd if S < 0 else w + sd              # the band beyond VWAP on the trade's side
        if (S < 0 and h >= stop) or (S > 0 and l <= stop):
            stop_t = HM(m)
            worst = min(worst, -abs(stop - entry))
            break
        best = max(best, (entry - l) if S < 0 else (h - entry))
        worst = min(worst, -((h - entry) if S < 0 else (entry - l)))
        if vwap_t is None and ((S < 0 and l <= w) or (S > 0 and h >= w)):
            vwap_t = HM(m)
        if band_t is None and ((S < 0 and l <= band) or (S > 0 and h >= band)):
            band_t = HM(m)
        last = c
    end = (stop - entry) * S if stop_t else ((last - entry) * S if last is not None else None)
    r = lambda x: None if x is None else round(x, 1)       # noqa: E731
    return {"best": r(best), "worst": r(worst), "stop_t": stop_t, "vwap_t": vwap_t, "band_t": band_t, "end": r(end)}


def row(day, sig, ones, five):
    side, C0 = sig["side"], M(sig["t"]) + 3
    mv = 1 if side == "SELL" else -1
    at = pieces(side, ones, five, C0)
    pattern = {"complete": False, "why": " · ".join(at["missing"])}
    for C in [C0] + [OPEN + 15 * k for k in range(1, 30) if C0 < OPEN + 15 * k <= min(C0 + WINDOW, LAST)]:
        p = at if C == C0 else pieces(side, ones, five, C)
        if not p["missing"] and ones.get(HM(C - 1)):
            entry, stop = ones[HM(C - 1)][3], p["ext"] + mv * TOL
            pattern = dict({"complete": True, "at": HM(C), "entry": entry, "stop": stop, "d15": p["d15"],
                            "pin": p["pin"], "big": p["big"], "held_n": p["held_n"]}, **walk(ones, C, side, entry, stop))
            break
        pattern["why"] = " · ".join(p["missing"])
    after = None
    if sig.get("at") and sig.get("ext") is not None:
        s = M(sig["at"][:5]) + 1
        x = ones.get(HM(s))
        if x:
            after = dict({"entry": x[0], "from": HM(s), "stop": sig["ext"]}, **walk(ones, s, side, x[0], sig["ext"]))
    return {"day": day, "forward": day >= FORWARD_FROM, "t": sig["t"], "side": side, "at": sig.get("at"), "E": sig.get("px"),
            "ext": sig.get("ext"), "extz": sig.get("extz"), "vw": sig.get("vw"), "plan": {"a": sig.get("a"), "b": sig.get("b")},
            "at_signal": at, "pattern": pattern, "after": after, "tag": "M"}


def run(day, out_dir=OUT):
    sigs = sorted({r["key"]: r for r in _jsonl(os.path.join(DATA, "exec", f"{day}.jsonl"))
                   if r.get("kind") == "signal" and r.get("key")}.values(), key=lambda r: r["t"])
    try:
        with open(os.path.join(DATA, "tape", f"fut1m_NIFTY_{day}.json"), encoding="utf-8") as f:
            ones = json.load(f)
    except (OSError, ValueError):
        ones = {}
    five = fives(_jsonl(os.path.join(DATA, "tape", f"tape_NIFTY_{day}.jsonl")))
    if not sigs or not ones or not five:
        why = "no zone signal today" if not sigs else "no 1-min futures saved" if not ones else "no Dext 5-min bars"
        rows = [{"day": day, "why": why}]
    else:
        rows = [row(day, s, ones, five) for s in sigs]
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"trendsell_{day}.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    for r in rows:
        if "why" in r:
            print(day, r["why"])
            continue
        p, a = r["pattern"], r["after"] or {}
        print(f"{r['t']} {r['side']:4} · signal: best {a.get('best')} worst {a.get('worst')} stop {a.get('stop_t')} · pattern: "
              + (f"{p['at']} {p['entry']:,.1f} stop {p['stop']:,.1f} · best {p['best']} stop {p['stop_t']} VWAP {p['vwap_t']} "
                 f"band {p['band_t']} end {p['end']}" if p["complete"] else f"no ({p['why']})"))
    print(f"{len(rows)} row(s) -> {path}")
    return rows


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat())
