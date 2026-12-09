"""fetch_missing_fut.py -- 13 Nov 2026 (NOTEPAD A318), on her "yes fetch them".

The trigger log holds NIFTY days whose 1-min futures candles were never saved (no data/backtest file). This fetches
them once from Upstox's expired-instruments history: the NIFTY future expiring on or after the day (the cache's own
convention: on an expiry day, that day's contract). Saved apart, in docs/setup-review/candles/, so nothing the live
tool reads changes. Read-only towards Upstox; never prints the token.

    python -X utf8 docs/setup-review/fetch_missing_fut.py 2026-08-04 2026-08-05 ...
    python -X utf8 docs/setup-review/fetch_missing_fut.py SENSEX 2024-09-27 ...      (16 Nov, A397: BANKNIFTY / SENSEX too)
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
import upstox_feed  # noqa: E402
import upstox_rest as U  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "candles")
INDEX = {"NIFTY": "NSE_INDEX|Nifty 50", "BANKNIFTY": "NSE_INDEX|Nifty Bank", "SENSEX": "BSE_INDEX|SENSEX"}


def _get(url, tok):
    for a in range(8):                                         # Upstox caps calls per 30 min: wait it out (rebuild_oiflow's)
        try:
            return U._get(url, tok)
        except urllib.error.HTTPError as e:
            if e.code != 429 or a == 7:
                raise
            time.sleep(min(120, 15 * (a + 1)))


def main(days, name="NIFTY"):
    IDX = urllib.parse.quote(INDEX[name], safe="")
    tok = upstox_feed.read_token()
    os.makedirs(OUT, exist_ok=True)
    try:
        exps = sorted(_get(f"{U.BASE}/expired-instruments/expiries?instrument_key={IDX}", tok).get("data") or [])
    except urllib.error.HTTPError as e:
        print(f"expiries: HTTP {e.code} {e.read()[:300]!r}")
        return 2
    keys = {}
    for day in days:
        if os.path.exists(os.path.join(OUT, f"fut_{name}_{day}.json")):
            continue                                         # resumable
        exp = key = None
        bars, tried = [], 0
        for x in (x for x in exps if x >= day):              # the list holds the weekly option expiries too; futures are monthly
            if x not in keys:
                rows = _get(f"{U.BASE}/expired-instruments/future/contract?instrument_key={IDX}&expiry_date={x}", tok).get("data") or []
                keys[x] = (rows[0] or {}).get("instrument_key") if rows else None
            if not keys[x]:
                continue
            exp, key, tried = x, keys[x], tried + 1             # the near month; Upstox has none for a few (BANKNIFTY Mar 2025):
            url = f"{U.BASE}/expired-instruments/historical-candle/{urllib.parse.quote(key, safe='')}/1minute/{day}/{day}"
            try:                                             # then the next month's future, which traded the same day
                c = (_get(url, tok).get("data") or {}).get("candles") or []
            except urllib.error.HTTPError as e:
                print(f"{day}: HTTP {e.code}")
                c = []
            bars = sorted({r[0][11:16]: {"t": r[0][11:16], "o": r[1], "h": r[2], "l": r[3], "c": r[4], "v": r[5], "oi": r[6] if len(r) > 6 else None}
                           for r in c if "09:15" <= r[0][11:16] <= "15:29"}.values(), key=lambda b: b["t"])
            if bars or tried == 2:
                break
        if not key:
            print(f"{day}: no expired future on or after it")
            continue
        if bars:
            with open(os.path.join(OUT, f"fut_{name}_{day}.json"), "w", encoding="utf-8") as fh:
                json.dump({"day": day, "expiry": exp, "key": key, "source": "upstox expired-instruments 1minute", "bars": bars}, fh)
        print(f"{day}: expiry {exp} · {len(bars)} minutes · volume on {sum(1 for b in bars if b['v'])}")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(a[1:], a[0]) if a and a[0] in INDEX else main(a))
