"""THE TICK (spec 2026-11-25 jarvis6 rev 1, §1a): the newest futures tick and the forming minute, folded from the book
rows the senses loop drains every 0.5 s, for the merged Jarvis page's 1-s price. Every field [M]; display only; a
minute with no tick today says so, never a zero."""
import json
import re
import time

_S = {}   # idx -> {"m": "HH:MM", "o", "h", "l", "c", "v0": vtt at the end of the minute before, "row": the newest book row}
_HEAD = re.compile(r'"ts":\s*"([\d:]+)".{0,80}?"spot":\s*([\d.]+)')


def _day(ms):
    return time.strftime("%Y-%m-%d", time.localtime(ms / 1000))


def push(rows):
    """rows: book_log.Book.flush's [(idx, row)], in time order. A minute with no earlier row before it (first after a
    start, or after a day roll) is partial with no volume base: v0 None, never a guessed zero."""
    for idx, r in rows:
        p, t = r.get("ltp"), r.get("t")
        if p is None or t is None:
            continue
        m = time.strftime("%H:%M", time.localtime(t / 1000))
        s = _S.get(idx)
        if s is None or s["m"] != m or _day(s["row"]["t"]) != _day(t):
            prev = s["row"] if s and _day(s["row"]["t"]) == _day(t) else None
            partial = prev is None
            v0 = None if partial else prev.get("vtt")
            s = _S[idx] = {"m": m, "o": p, "h": p, "l": p, "c": p, "v0": v0, "partial": partial, "row": r}
        s["h"], s["l"], s["c"], s["row"] = max(s["h"], p), min(s["l"], p), p, r


def reply(idx, lot, spot=None, now_ms=None):
    """-> {ok, idx, t, age_s, ltp, m, o, h, l, c, vol (lots this minute), oi (lots), spot, spot_t, basis} or {ok: False, why}."""
    now_ms = now_ms if now_ms is not None else time.time() * 1000
    s = _S.get(idx)
    today = time.strftime("%Y-%m-%d", time.localtime(now_ms / 1000))
    if s is None or time.strftime("%Y-%m-%d", time.localtime(s["row"]["t"] / 1000)) != today:
        return {"ok": False, "why": f"could not check — no {idx} futures tick yet today"}
    r = s["row"]
    out = {"ok": True, "idx": idx, "t": r["t"], "age_s": round((now_ms - r["t"]) / 1000, 1), "ltp": r["ltp"], "m": s["m"],
           "o": s["o"], "h": s["h"], "l": s["l"], "c": s["c"],
           "vol": None if r.get("vtt") is None or s["v0"] is None or r["vtt"] < s["v0"] else round((r["vtt"] - s["v0"]) / lot),
           "oi": None if r.get("oi") is None else round(r["oi"] / lot), "spot": None, "spot_t": None, "basis": None,
           "partial": s["partial"]}
    if spot:
        out.update(spot_t=spot[0], spot=spot[1], basis=round(r["ltp"] - spot[1], 1))
    return out


def spot_tail(path, size=262144):
    """(ts, spot) from the chain record's newest row that carries a spot, read from the file's tail; None if none."""
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            n = f.tell()
            f.seek(max(0, n - size))
            raw = f.read()
    except OSError:
        return None
    lines = raw.split(b"\n")
    if not raw.endswith(b"\n"):
        lines.pop()          # the last line is still being written: drop it
    for ln in reversed(lines):
        g = _HEAD.search(ln[:300].decode("utf-8", "replace"))
        if g:
            return g.group(1), float(g.group(2))
    return None
