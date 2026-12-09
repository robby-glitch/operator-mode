"""explore.py -- first descriptive pass: OI update cadence, swings, and OI pace at the swings under
several normalisers (hindsight vs live-safe). Prints tables; writes nothing.

    python -X utf8 -I explore.py NIFTY 2026-10-22 40
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I drops the script dir
from oilab import *


def cadence(ch):
    """How often does a leg's OI actually change between consecutive ~10 s snapshots?"""
    steps = ch["oi_steps"][1:]
    frac = [c / p for _, c, p in steps if p]
    print(f"OI update cadence: {len(steps)} snapshot pairs; share of legs whose OI changed per snapshot: "
          f"median {median(frac):.2f}, p10 {sorted(frac)[len(frac)//10]:.2f}, p90 {sorted(frac)[9*len(frac)//10]:.2f}")
    # per-leg: gaps (in snapshots) between OI changes for the ATM-ish legs
    gaps = []
    for (k, side), s in ch["legs"].items():
        ms = sorted(s)
        last = None
        for m in ms:
            if last is not None and s[m]["oi"] != s[last]["oi"]:
                gaps.append(s[m]["sec"] - s[last]["sec"])
                last = m
            elif last is None:
                last = m
            else:
                pass
    print(f"seconds between OI changes of a leg (minute-sampled): median {median(gaps):.0f}s")
    # burst snapshots: when >50% of legs change at once -> the exchange OI dissemination tick
    bursts = [sec for sec, c, p in steps if p and c / p > 0.5]
    gaps = [b - a for a, b in zip(bursts, bursts[1:])]
    if gaps:
        print(f"OI burst snapshots: {len(bursts)}; seconds between bursts: median {median(gaps):.0f}s, "
              f"p10 {sorted(gaps)[len(gaps)//10]}s, p90 {sorted(gaps)[9*len(gaps)//10]}s; "
              f"first bursts at {[hhmm(b//60)+':'+str(b%60).zfill(2) for b in bursts[:6]]}")


def swings(ch, fut, thr):
    piv = zigzag(ch["spot"], thr)
    print(f"\nSPOT zigzag thr={thr}: {len(piv)} pivots (confirmation minute in brackets)")
    for m, p, kind, cm in piv:
        f = fut.get(m, {})
        print(f"  {hhmm(m)} {kind} spot {p:.1f}  fut c {f.get('c','?')}  confirmed {hhmm(cm)} (+{cm-m} min)")
    return piv


def pace_table(ch, piv, idx, W=15):
    """At each pivot: OI change over the W minutes INTO the pivot at the nearest strike(s), both sides,
    with three normalisers:
      hind  = whole-day median |dOI| per W-min window for that leg (hindsight, the original measurement)
      live  = median |dOI| per W-min window for that leg over the day SO FAR (causal)
      pct   = dOI / OI at window start (percent growth, needs no history)
      share = this leg's dOI / sum of positive dOI on the same side across all strikes in the window (concentration)
    """
    print(f"\nOI pace into each pivot, W={W} min (nearest strike to pivot price; +1 strike beyond on the defending side)")
    print("  time  kind  strike side   dOI       hind x   live x   pct   share   next30(pts)")
    allm = ch["minutes"]
    for m, p, kind, cm in piv:
        ks = nearest_strikes(idx, p, 2)
        # the defending leg: PE at/below a low, CE at/above a high
        sides = ("pe", "ce")
        for side in sides:
            for k in ks:
                d = doi(ch, k, side, m, W)
                if d is None:
                    continue
                # hindsight normaliser
                hist_all = [abs(doi(ch, k, side, mm, W)) for mm in allm if mm % 5 == 0 and doi(ch, k, side, mm, W) is not None]
                hist_live = [abs(doi(ch, k, side, mm, W)) for mm in allm if mm % 5 == 0 and mm <= m - W and doi(ch, k, side, mm, W) is not None]
                h = median(hist_all) or 1
                lv = median(hist_live)
                oi0 = oi_at(ch, k, side, m - W, back=2) or 1
                pos = [doi(ch, kk, side, m, W) for kk in ch["strikes"]]
                pos = sum(x for x in pos if x and x > 0) or 1
                nxt = None
                for mm in (m + 30, m + 29, m + 31):
                    if mm in ch["spot"]:
                        nxt = ch["spot"][mm] - p
                        break
                print(f"  {hhmm(m)} {kind:>4}  {k:>6} {side.upper()}  {fmt_l(d):>8}  {d/h:7.1f}x  "
                      f"{(d/lv if lv else float('nan')):7.1f}x  {100*d/oi0:5.1f}%  {100*max(d,0)/pos:5.0f}%   "
                      f"{nxt if nxt is None else round(nxt)}")


def unconditional(ch, idx, W=15, mult=5.0):
    """How often does a 'fast' event (|dOI| >= mult x live median) happen at the ATM strikes at ANY minute?
    Base rate matters: a 10x event that fires 40 times a day is not a turn detector."""
    allm = [m for m in ch["minutes"] if m >= OPEN_MIN + 30]
    n = 0
    fires = []
    for m in allm:
        spot = ch["spot"][m]
        for side in ("ce", "pe"):
            for k in nearest_strikes(idx, spot, 2):
                d = doi(ch, k, side, m, W)
                if d is None:
                    continue
                hist = [doi(ch, k, side, mm, W) for mm in ch["minutes"] if mm % 5 == 0 and mm <= m - W]
                hist = [abs(x) for x in hist if x is not None]
                lv = median(hist)
                if not lv:
                    continue
                n += 1
                if d >= mult * lv:
                    fires.append((m, k, side, d / lv))
    # collapse fires into episodes (same side, within 5 min)
    eps = []
    for f in fires:
        if eps and f[2] == eps[-1][-1][2] and f[0] - eps[-1][-1][0] <= 5:
            eps[-1].append(f)
        else:
            eps.append([f])
    print(f"\nUnconditional base rate: {n} (minute,strike,side) tests after 09:45; {len(fires)} fire at >= {mult}x live median; "
          f"{len(eps)} distinct episodes")
    for e in eps:
        m0, m1 = e[0][0], e[-1][0]
        print(f"   {hhmm(m0)}-{hhmm(m1)} {e[0][2].upper()} strikes {sorted({x[1] for x in e})} peak {max(x[3] for x in e):.1f}x")


if __name__ == "__main__":
    idx = sys.argv[1] if len(sys.argv) > 1 else "NIFTY"
    day = sys.argv[2] if len(sys.argv) > 2 else "2026-10-22"
    thr = float(sys.argv[3]) if len(sys.argv) > 3 else 40
    ch = load_chain(idx, day)
    fut = load_fut(idx, day)
    print(f"{idx} {day} expiry {ch['expiry']}  minutes {hhmm(ch['minutes'][0])}-{hhmm(ch['minutes'][-1])}  "
          f"strikes seen {ch['strikes'][0]}-{ch['strikes'][-1]}")
    cadence(ch)
    piv = swings(ch, fut, thr)
    pace_table(ch, piv, idx)
    unconditional(ch, idx)
