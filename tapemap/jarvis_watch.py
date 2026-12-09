"""jarvis_watch.py -- HER WATCHES IN HER WORDS (NOTEPAD A445, her "tell me to keep an eye on something", 19 Nov).
  translate(text)        her words -> (cond id, the echo: exactly what will be watched) or (None, why + what can be watched)
  measure(cid, fr)       the condition on a live jarvis frame -> (state, the now-text); state None = could not read
  fired(cid, prev, now)  a bool condition fires on False -> True; a word condition on any change between two read states
Plain code, once a minute on the new frame (no model call per minute); the analyst explains AFTER it fires. One thing per
watch. The writers / futures OI / CVD definitions are look_turns.py's (A442), the bands are her plan's 3-min bands (exec.b3).
Display only. No order path. Counts and lakh, never a %."""
from __future__ import annotations

import re

M = lambda t: int(t[:2]) * 60 + int(t[3:5])  # noqa: E731
HM = lambda m: f"{m // 60:02d}:{m % 60:02d}"  # noqa: E731
OI_WORD = {(1, 1): "fresh longs", (1, -1): "short covering", (-1, 1): "fresh shorts", (-1, -1): "long unwinding"}

# id -> (kind, the echo). bool: fires when it becomes true; word: fires when the read changes.
CONDS = {
    "calls_stop": ("bool", "call writers stop: calls written in the 15 min before, none added in the last 5 (ladder)"),
    "puts_stop": ("bool", "put writers stop: puts written in the 15 min before, none added in the last 5 (ladder)"),
    "calls_add": ("bool", "call writers start: no calls added in the 15 min before, calls added in the last 5 (ladder)"),
    "puts_add": ("bool", "put writers start: no puts added in the 15 min before, puts added in the last 5 (ladder)"),
    "futoi_turn": ("word", "futures OI turns: the 15-min OI word (fresh longs / shorts, covering, unwinding) changes"),
    "cvd_turn": ("word", "CVD turns: the last 15 min of Dext delta changes side"),
    "vwap_touch": ("bool", "price touches VWAP (fut, a 1-min bar's range on her 3-min VWAP)"),
    "u2": ("bool", "price reaches u2 (fut, VWAP + 2 sd of her 3-min bands)"),
    "u3": ("bool", "price reaches u3 (fut, VWAP + 3 sd of her 3-min bands)"),
    "d2": ("bool", "price reaches d2 (fut, VWAP − 2 sd of her 3-min bands)"),
    "d3": ("bool", "price reaches d3 (fut, VWAP − 3 sd of her 3-min bands)"),
    "lvn_in": ("bool", "price goes inside yesterday's thin zone (the PD PROFILE line says INSIDE)"),
    "signal": ("word", "a new zone signal of her plan"),
}
CAN = ("I can watch: call / put writers stop or start · futures OI turns · CVD turns · VWAP touch · u2 u3 d2 d3 · "
       "yesterday's thin zone · a new zone signal")
_W = lambda *a: re.compile("|".join(a))  # noqa: E731
CALL, PUT = _W(r"\bcalls?\b", r"\bce\b"), _W(r"\bputs?\b", r"\bpe\b")
STOP = _W(r"\bstop", r"\bpause", r"\bno more\b", r"\bnot adding\b", r"\bdone\b", r"\bquit")
START = _W(r"\badd", r"\bstart", r"\bwrit", r"\bcome back\b", r"\bback\b", r"\breturn")


def translate(text):
    """Her words -> (cid, echo) or (None, why). One thing per watch: two matched -> refused, so it never guesses."""
    t = " ".join(str(text or "").lower().split())
    hits = []
    for side, rx in (("calls", CALL), ("puts", PUT)):
        if rx.search(t):
            if STOP.search(t):
                hits.append(f"{side}_stop")
            elif START.search(t):
                hits.append(f"{side}_add")
    if re.search(r"\boi\b|open interest", t) and not hits:
        hits.append("futoi_turn")
    if re.search(r"\bcvd\b|\bdelta\b|order ?flow", t):
        hits.append("cvd_turn")
    if "vwap" in t:
        hits.append("vwap_touch")
    hits += [f"{m[0]}{m[1]}" for m in re.findall(r"\b([ud])\s?([23])\b", t)]
    if re.search(r"\blvn\b|thin zone|low volume", t):
        hits.append("lvn_in")
    if re.search(r"\bsignal|\btrigger", t):
        hits.append("signal")
    hits = list(dict.fromkeys(hits))
    if "effort" in t and not hits:
        return None, "could not watch effort — it is read inside a leg at a signal, not minute by minute yet. " + CAN
    if len(hits) > 1:
        return None, "one thing per watch — say it as " + str(len(hits)) + " watches. " + CAN
    if not hits:
        return None, "I don't know how to measure that. " + CAN
    return hits[0], CONDS[hits[0]][1]


def _bands(fr):
    b = ((fr.get("exec") or {}).get("b3") or [None])[-1]
    return (b[1], b[2]) if b and b[2] else (None, None)


def _writers(fr, side):
    """(15 min before, last 5 min) lakh added by `side` over the ladder's strikes, or None."""
    lad, mins = fr.get("ladder") or {}, fr.get("mins") or []
    if not mins:
        return None
    m = M(mins[-1])
    t, t5, t15, t30 = mins[-1], HM(m - 5), HM(m - 15), HM(m - 30)
    if not all(x in lad for x in (t, t5, t15, t30)):
        return None

    def chg(a, b):
        A, B = lad[a].get(side) or {}, lad[b].get(side) or {}
        return sum(B[k] - A[k] for k in B if B[k] is not None and A.get(k) is not None)
    return chg(t30, t15), chg(t5, t)


def measure(cid, fr):
    """-> (state, now-text). state None: could not read (the text says why)."""
    fr = fr or {}
    fut, mins = fr.get("fut") or [], fr.get("mins") or []
    if not fr.get("ok") or not mins:
        return None, "could not check — no live frame"
    if cid in ("calls_stop", "puts_stop", "calls_add", "puts_add"):
        side = "ce" if cid.startswith("calls") else "pe"
        w = _writers(fr, side)
        if w is None:
            return None, "could not check — the ladder lacks a minute of the last 30"
        a, b = w
        txt = f"{side.upper()} {a:+.0f}L in the 15 min before · {b:+.0f}L last 5 min"
        return ((a > 0 and b <= 0) if cid.endswith("stop") else (a <= 0 and b > 0)), txt
    if cid == "futoi_turn":
        oi = fr.get("oi") or []
        if len(oi) < 16 or len(fut) < 16 or oi[-1] is None or oi[-16] is None or oi[-1] == oi[-16] or fut[-1] == fut[-16]:
            return None, "could not check — futures OI or price flat / missing over 15 min"
        w = OI_WORD[(1 if fut[-1] > fut[-16] else -1, 1 if oi[-1] > oi[-16] else -1)]
        return w, f"futures OI over 15 min: {w}"
    if cid == "cvd_turn":
        d = (fr.get("delta") or [])[-15:]
        if len(d) < 15 or any(x is None for x in d) or not sum(d):
            return None, "could not check — Dext delta missing in the last 15 min"
        s = sum(d)
        return ("buyers" if s > 0 else "sellers"), f"CVD last 15 min {s:+,.0f}: {'buyers' if s > 0 else 'sellers'}"
    if cid in ("vwap_touch", "u2", "u3", "d2", "d3"):
        vw, sd = _bands(fr)
        hi, lo = (fr.get("fhi") or [None])[-1], (fr.get("flo") or [None])[-1]
        if vw is None or hi is None or lo is None:
            return None, "could not check — no 3-min bands on this frame (her plan's bands are NIFTY's)"
        if cid == "vwap_touch":
            return lo <= vw <= hi, f"VWAP {vw:,.0f}f · bar {lo:,.0f}–{hi:,.0f}f"
        n, up = int(cid[1]), cid[0] == "u"
        lv = vw + n * sd if up else vw - n * sd
        return (hi >= lv if up else lo <= lv), f"{cid} {lv:,.0f}f · bar {lo:,.0f}–{hi:,.0f}f"
    if cid == "lvn_in":
        ln = (fr.get("call") or {}).get("pdvp")
        if not ln or "could not check" in ln:
            return None, ln or "could not check — no PD PROFILE line"
        return "INSIDE" in ln, ln
    if cid == "signal":
        mk = (fr.get("exec") or {}).get("marks")
        if mk is None:
            return None, "could not check — no plan on this index (her plan runs on NIFTY)"
        last = mk[-1] if mk else {}
        return len(mk), (f"{len(mk)} signals today · last {last.get('side')} {last.get('t')}" if mk else "no signal yet today")
    return None, f"could not check — unknown watch {cid}"


def fired(cid, prev, now):
    if now is None or prev is None:
        return False
    return (prev is False and now is True) if CONDS[cid][0] == "bool" else now != prev


if __name__ == "__main__":
    assert translate("tell me when the call writers stop")[0] == "calls_stop"
    assert translate("puts add")[0] == "puts_add"
    assert translate("when price touches vwap")[0] == "vwap_touch"
    assert translate("u2")[0] == "u2" and translate("d 3")[0] == "d3"
    assert translate("calls stop and vwap")[0] is None
    assert translate("the moon")[0] is None
    assert fired("calls_stop", False, True) and not fired("calls_stop", True, False)
    assert fired("futoi_turn", "fresh shorts", "fresh longs") and not fired("futoi_turn", None, "fresh longs")
    print("ok")
