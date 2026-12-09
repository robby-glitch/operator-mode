# -*- coding: utf-8 -*-
"""tools/replay_trade_read.py -- the in-trade read (execute.trade_read, A547; plan 2026-12-01 Task 5) on two seen trades.

    python -X utf8 tools/replay_trade_read.py   -> docs/research/2026-11-28-battle-meter/trade_read_out.txt

One line per 3-min close from the entry to the exit: time, the close (futures), the word, my side, the other side. The day's
Jarvis frame is built once; each close is execute.for_frame on that frame cut to the minute (the inputs live had then).
1 Dec runs with execute.F15_SKIP False so PLAN B takes the BUY 11:36 (restored after). DESCRIPTION ONLY: both days were
already seen. Advice text, nothing is booked. Refused 09:15-15:40 IST on a weekday. Read-only: nothing under data/ is written."""
import datetime as dt
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, ROOT)
OUT = os.path.join(ROOT, "docs", "research", "2026-11-28-battle-meter", "trade_read_out.txt")
TRADES = [("2026-11-30", "09:48", "SELL", True), ("2026-12-01", "11:36", "BUY", False)]      # day, trigger bar, side, F15_SKIP


def run(day, t, side, f15):
    import execute as X
    import jarvis
    fr = jarvis.build(day, "NIFTY")
    if not (fr.get("ok") and fr.get("mins")):
        return [f"{day} {side} {t}: could not check — the frame did not build ({fr.get('why')})"]
    px = {b["t"]: b["c"] for b in X.ruler.ones_of(day) if b.get("c") is not None}
    keep, X.F15_SKIP = X.F15_SKIP, f15
    try:
        L, ws, m0 = [], [], X.M(t) + 2
        for m in range(m0 + 3, X.LAST + 1, 3):
            k = sum(1 for x in fr["mins"] if X.M(x) <= m)
            ex = X.for_frame(dict(fr, mins=fr["mins"][:k]))
            op, rd = (ex.get("plan_b") or {}).get("open"), ex.get("read")
            if not L:
                L.append(f"{day} {side} {t} · entry {X.HM(m0)}" + (f" {op['px']:,.0f}f · stop {op['stop']:,.0f}f" if op else "")
                         + f" · F15_SKIP {f15}" + (" · EXPIRY day · kept apart" if ex.get("expiry") else ""))
            if not op or (op["t"], op["side"]) != (t, side):
                x = next((x for x in ex["plan_b"]["trades"] if (x["t"], x["side"]) == (t, side)), None)
                L.append(f"{X.HM(m)}  " + (f"closed {x['x']} {x['why']} {x['pts']:+.0f}" if x else
                                           f"PLAN B is not in this trade (its word: {next((s['b'] for s in ex['signals'] if (s['t'], s['side']) == (t, side)), 'no such signal')})"))
                break
            part = rd["line"].split(" · ")[1:3] if rd else ["no read", ""]
            L.append(f"{X.HM(m)}  {px.get(X.HM(m), float('nan')):>9,.1f}f  {rd['word'] if rd else '-':9}  {part[0]:22}  {part[1]}")
            ws += [rd["word"]] if rd else []
        else:                                               # still open at the last 3-min close: how PLAN B ended it
            x = next((x for x in X.for_frame(fr)["plan_b"]["trades"] if (x["t"], x["side"]) == (t, side)), None)
            L.append("still open at the record's end" if not x else f"{x['x']}  closed {x['x']} {x['why']} {x['pts']:+.0f}")
        L.append(f"{len(ws)} reads · " + " · ".join(f"{w} {ws.count(w)}" for w in ("HOLD", "WATCH", "EXIT READ"))
                 + f" · word changes {sum(a != b for a, b in zip(ws, ws[1:]))}")
        return L
    finally:
        X.F15_SKIP = keep


def main():
    import fold
    now = dt.datetime.now(fold.IST)
    if now.weekday() < 5 and "09:15" <= now.strftime("%H:%M") < "15:40":
        print("refused: market hours (a replay never runs beside the live server's builds)")
        return 1
    os.chdir(ROOT)                                          # jarvis.TAPE_DIR and the record's dirs are relative
    L = ["THE IN-TRADE READ (shadow, advice only) at every 3-min close of two seen trades. A description, not a test; nothing is booked.",
         "time   close       word       my side                 other side (their writers at ATM ± 2 since the entry)", ""]
    for tr in TRADES:
        L += run(*tr) + [""]
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
