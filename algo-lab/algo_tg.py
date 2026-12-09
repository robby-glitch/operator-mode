"""algo_tg.py -- the algo's trades to her Telegram, with the reason (her "i want a telegram notification of algo trade and
reason", 5 Nov). NOTEPAD A254.

live_algo.py calls tick() after each minute's snapshot. One message per event, every line that shares it grouped under it
(same minute, kind, index and setup): GHUSA (entry: each line's trade, WHY from the reads at entry, the stop), NIKLA (exit:
Rs/lot and why), BADA MOVE, CHHODA · LEG CHAL RAHA (a refused leg past the day's EM), FILL NAHI. The same words as the Algo
tab. Sent once: the keys sent today live in shadow/tg_<day>.json, so a restart never re-sends; an event first seen more
than FRESH_MIN after its minute is marked, not sent (a mid-day start never floods her phone with the morning). Its own cap,
DAY_CAP a day, apart from Jarvis's 20 a day per index (tapemap messages.JARVIS_TG_DAY).
Sender: tapemap telegram_out (token and chat id from tapemap/telegr, never printed). OUTBOUND ONLY; advisory, no order path.
"""
import datetime as dt
import json
import os
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FRESH_MIN, DAY_CAP, GAP_S = 15, 30, 1.1      # [I]; GAP_S: Telegram asks for about one message a second to one chat
TG_LINES = ("demo_sell", "demo_buy", "v2", "v3", "v4")     # 7 Nov: the lines Telegram speaks for (v5 / v6: the tab only)
CHIP = {"ENTRY": "GHUSA", "EXIT": "NIKLA", "BADA": "BADA MOVE", "REFUSED": "CHHODA · LEG CHAL RAHA", "FAILED": "FILL NAHI"}
SETUP = {"A": "first-hour trend ride", "B": "afternoon fresh leg", "C": "zone fade", "R": "premium fly",
         "ZW": "v4 zone with-trend", "ZF": "v4 zone fade", "ZR": "v4 zone band to band"}


def _m(t):
    return int(t[:2]) * 60 + int(t[3:5])


def why_of(r):
    """The entry's reason in her words, from the reads stored at the entry minute. Never raises: it runs inside the
    live snapshot, and a bad field must cost the reason, not the Algo tab (5 Nov: v2 / v3 rows carry `sides` as a word)."""
    try:
        return _why(r)
    except Exception:                                # noqa: BLE001
        return "?"


def _why(r):
    rd, out = r.get("reads") or {}, []
    if rd.get("card"):                               # v4: Jarvis's zone card is the whole reason
        return rd["card"]
    leg = rd.get("leg") if isinstance(rd.get("leg"), dict) else {}
    arrow = "▲" if (leg.get("dir") or 0) > 0 else "▼" if leg.get("dir") else ""
    if r.get("setup") == "C" and rd.get("zone"):
        z = rd["zone"]
        out.append(f"{z.get('band')} {z.get('level') or 0:,.0f}f touched")
        if rd.get("front"):
            out.append(f"front {rd['front'][0]} {rd['front'][1]}")
    elif leg:
        out.append(f"leg {arrow} {leg.get('pts') or 0:.0f} pts {leg.get('quality') or ''}".strip())
    if rd.get("aword"):
        out.append(f"Jarvis {rd['aword']}" + (f" W{rd['W']}/A{rd['A']}" if rd.get("W") is not None else ""))
    sp = rd.get("speed") or []
    if sp and sp[0]:
        out.append(f"speed {sp[0]}")
    sides = rd.get("sides")
    sides = sides.get("word") if isinstance(sides, dict) else sides
    if sides:
        out.append(f"Sides {sides}")
    w = rd.get("writers") or []
    if w and w[0]:
        out.append(f"writers {w[0]}")
    return " · ".join(out) or "?"


def _row(kind, ln, e):
    if kind == "ENTRY":
        return f"{ln}: {'bech' if e.get('side') == 'SELL' else 'kharid'} {e['text']}"
    if kind == "EXIT":
        return f"{ln}: ₹{e['num']:+,}/lot · {e['text']}" if e.get("num") is not None else f"{ln}: {e['text']}"
    if kind == "BADA":
        return f"{ln}: open ₹{e['num']:+,}/lot · {e['text']}"
    return f"{ln}: {e['text']}"


def notes(snap, seen=frozenset()):
    """[(keys, minute, text)]: one message per (minute, kind, index, setup), from the events not yet in `seen`."""
    g = {}
    for ln, s in (snap.get("lines") or {}).items():
        if ln not in TG_LINES:
            continue                                  # 7 Nov: v5 / v6 show on the Algo tab only; Telegram unchanged (her call)
        for e in s.get("events") or []:
            key = f"{ln}|{e['kind']}|{e['idx']}|{e['setup']}|{e['t']}"
            if key not in seen and e["kind"] in CHIP:
                g.setdefault((e["t"], e["kind"], e["idx"], e["setup"]), []).append((ln, e, key))
    out = []
    for (t, kind, idx, setup), es in sorted(g.items()):
        e0 = es[0][1]
        lines = [f"ALGO · {CHIP[kind]} · {t} · {idx} {setup} ({SETUP.get(setup, setup)})"]
        lines += [_row(kind, ln, e) for ln, e, _ in es]
        if kind == "ENTRY":
            lines.append("why: " + (e0.get("why") or "?"))
            if e0.get("stop") is not None:
                lines.append(f"stop {e0['stop']:,.0f}f")
        if kind == "REFUSED" and e0.get("now"):
            lines.append(f"leg now {e0['now'].get('pts')} pts {e0['now'].get('quality') or ''}".rstrip())
        lines.append("advisory only · no order placed")
        out.append(([k for _, _, k in es], t, "\n".join(lines)))
    return out


def tick(snap, day, now=None, send=None, path=None):
    """Send this minute's new events -> the texts sent. Marks every event it saw, sent or not."""
    now = now or dt.datetime.now()
    path = path or os.path.join(HERE, "shadow", f"tg_{day}.json")
    try:
        with open(path, encoding="utf-8") as f:
            st = json.load(f)
    except (OSError, ValueError):
        st = {"sent": [], "n": 0}
    seen, out = set(st["sent"]), []
    todo = notes(snap, seen)
    if not todo:
        return out
    if send is None:
        import telegram_out as T                 # tapemap's sender; features.py put tapemap on sys.path
        tok, chat = T.token(), T.chat()
        if not tok or not chat:                  # Telegram OFF: the Algo tab still shows every row
            return out
        send = lambda text: T.send(tok, chat, text)          # noqa: E731
    nm = now.hour * 60 + now.minute
    for keys, t, text in todo:
        seen |= set(keys)
        if nm - _m(t) > FRESH_MIN or st["n"] >= DAY_CAP:     # first seen late, or over the day's cap: marked, not sent
            continue
        st["n"] += 1
        if st["n"] == DAY_CAP:
            text += f"\n(algo: {DAY_CAP} today, the rest on the Algo tab only)"
        if send(text):
            out.append(text)
        time.sleep(GAP_S)
    st["sent"] = sorted(seen)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, path)
    return out
