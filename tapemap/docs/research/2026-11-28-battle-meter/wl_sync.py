# -*- coding: utf-8 -*-
"""Index sync at each NIFTY plan signal (research only, descriptive; AGREEMENT-2026-11-28.md section 18).
Her read: a real move shows in all three indices at once; their tops / bottoms match. As of the NIFTY trigger close only.
For SENSEX and BANKNIFTY futures (their own 3-min VWAP bands, same code as NIFTY):
  z      = where the index closes in its own bands at that minute, on the PUSH side (+2 = at its own 2 sd band)
  zext   = the furthest it got on the push side in the last 30 min
  turned = points of its own sd it has come back from that extreme (rejection) by the NIFTY trigger close
  sig    = did the plan's own trigger fire the same side on that index within 9 min before the NIFTY trigger close
Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/wl_sync.py <day> [<day> ...]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wl_build as W
ruler, cb, M, HM, X = W.ruler, W.cb, W.M, W.HM, W.X


def bars3(day, idx):
    ones = ruler.ones_of(day, idx)
    if ones and "vwap" not in ones[0]:
        ones = [b for b in cb.vwap_bands(ones) if b]
    b3 = [b for b in ruler.bands(ones, 3) if b.get("vwap") is not None and b.get("u1") and b["u1"] > b["vwap"]]
    try:
        sigs = [(s["t"], s["side"]) for s in X.day_state(day, ones)["signals"]]
    except Exception as e:                      # the plan engine could not run on this index: said, not hidden
        sigs = None
    return b3, sigs


def read(b3, sigs, t, S):
    """t = NIFTY trigger bar's open time; S = fader's sign. -> dict or None."""
    up = [b for b in b3 if b["t"] <= t]
    if len(up) < 3:
        return None
    z = lambda b, k: -S * (b[k] - b["vwap"]) / (b["u1"] - b["vwap"])
    zc = z(up[-1], "c")
    zext = max(z(b, "l" if S > 0 else "h") for b in up[-10:])
    sig = None if sigs is None else any(sd == ("BUY" if S > 0 else "SELL") and 0 <= M(t) - M(st) <= 9 for st, sd in sigs)
    return {"z": zc, "zext": zext, "turned": zext - zc, "sig": sig}


def run(day):
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    oth = {i: bars3(day, i) for i in ("NIFTY", "SENSEX", "BANKNIFTY")}
    for w in rows:
        S = 1 if w["side"] == "BUY" else -1
        parts = []
        for i in ("NIFTY", "SENSEX", "BANKNIFTY"):
            r = read(oth[i][0], oth[i][1], w["t"], S)
            parts.append(f"{i[:4]} " + ("n/a" if not r else f"z {r['z']:+.1f} ext {r['zext']:+.1f} back {r['turned']:.1f} sig {'n/a' if r['sig'] is None else 'Y' if r['sig'] else '-'}"))
        print(f"{day[5:]} {w['close']} {w['side']:4} alone {w['pts'] if w['pts'] is not None else 'n/a':>7} best {w['best']} | " + " | ".join(parts))


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
