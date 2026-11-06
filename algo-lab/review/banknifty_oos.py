"""banknifty_oos.py -- the lab's triggers on the third index, ONCE (Fri 6 Nov 2026, her "Yes, run it").

Read-only on tapemap/ (jarvis.build writes nothing) and on every frozen file. Writes only review/out/. NO ORDER PATH.
BANKNIFTY's book + chain are on the record for the same 30 days as NIFTY / SENSEX (22 Sep -> 6 Nov) and no line, atlas
or tuning run ever read them for setups A / B / C.

REGISTERED BEFORE THE RUN (written 6 Nov ~22:40, before any BANKNIFTY trade row existed; the only BANKNIFTY facts seen
were two probe days' health notes and counts, 29 Oct and 5 Nov: every push answered NAHI, 332 of 375 minutes read TREND
on the raw thresholds, and the opening price ratio below):

  UNITS  Every number that is in NIFTY points is multiplied by R = 2.4: the BANKNIFTY / NIFTY futures price ratio at the
         open (median 2.417, min 2.339, max 2.458 over the 24 replay days that have both files in data/backtest) [M].
         A unit conversion, the same kind as replay.P["sensex_ratio"] = 3.2; not a tune.
           legs.LEG_MIN 40 -> 96 · legs.TREND_PTS 80 -> 192 · legs.OPEN_PTS 100 -> 240 · legs.FUT_PTS 15 -> 36
           replay.P["afl_pts"] (80, 120) -> (192, 288)
         Set in THIS process only; legs.py, jarvis_thresholds.json and replay.py are not edited. Nothing in lots or in OI
         lakhs is changed: the handshake has its own BANKNIFTY bars (MIN_PUSH 45, FUT_LOTS 200).
  B, C   The demo's rules exactly (replay.run_day, filters none): B the afternoon fresh leg, C the zone fade behind the
         §1d front. B's "writers not PAUSED" gate is UNREAD on BANKNIFTY (the frame has no writers state there): it
         passes because nothing was read, and the output says so.
  A      CANNOT RUN AS WRITTEN: before 10:00 a leg is TREND only with a TOOT (a push the chain answered by breaking the
         wall), and the handshake's answer bar is NIFTY's 3L -- BANKNIFTY's monthly chain never moves that much, so every
         push reads NAHI (jarvis: "BANKNIFTY chain OI too small to answer pushes"). Converting that bar is a new
         registration on a chain the handshake was never validated on, so it is NOT done here. What runs instead is
         "A-price": the same window (09:27-09:59), the same first-TREND-of-the-day rule, the same stop and clock, with
         the wall-break requirement REMOVED -- a leg >= 240 pts before 10:00 counts as TREND. It is a different trigger
         (first-hour momentum with no OI confirmation) and is reported under its own name, never as the lab's A.
  SCORE  Futures points first (the direction), in BANKNIFTY's own points; then Rs per lot (premium pts x 30) for the
         sold and the bought expression. BANKNIFTY options are monthly (18-25 DTE on most days), so the option rupees
         are a different instrument from the weekly lines: never compared with NIFTY's or SENSEX's Rs per lot.
         Counts, never a rate. Under 15 rows a cell is INCONCLUSIVE whatever its sign.
         A market moment = day + setup + direction; a BANKNIFTY row whose moment NIFTY's demo line also traded is
         marked "shared" (the same market move, not a new one).
  PREDICTIONS
    P1  A-price: futures points summed over all its rows > 0, and wins >= losses. (The stack's own research says
        BANKNIFTY trends; if first-hour momentum pays anywhere without the OI answer, it is here.)
    P2  C: futures points summed over all its rows <= 0. (A fade on the index that trends.)
    P3  B: no prediction (no direction evidence on the record, quant/REVIEW §6: p 0.15). Described only.
  ONE RUN. No number above moves after the rows are read; any re-run with a changed number is a new counted variant.
  Variant ledger: +2 (the B / C port, and A-price).

    python review/banknifty_oos.py              the run (after the close only; ~4 min the first time, cached after)
    python review/banknifty_oos.py --selfcheck  the harness reproduces the lab's documented NIFTY row; unit checks
"""
import argparse
import copy
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
CACHE = os.path.join(OUT, "cache")          # git-ignored (algo-lab/.gitignore: cache/); rebuildable
sys.path.insert(0, LAB)

import replay as D  # noqa: E402  (before features, which chdirs to tapemap: HANDOVER §6.5)

IDX, LOT, R = "BANKNIFTY", 30, 2.4
LEGS = {"LEG_MIN": 40, "TREND_PTS": 80, "OPEN_PTS": 100, "FUT_PTS": 15}      # legs.py's point thresholds, NIFTY units
A_PTS = LEGS["OPEN_PTS"] * R
P = dict(D.P, filters="none", afl_pts=(80 * R, 120 * R))                     # the demo, unit-converted; nothing else


def a_price(o):
    """A copy of the day where a leg >= A_PTS before 10:00 reads TREND (the engine's own rule minus the TOOT)."""
    o = copy.deepcopy(o)
    for p in o["per"]:
        g = p.get("leg")
        if g and p["t"] < "10:00" and g.get("quality") == "OPENING" and (g.get("pts") or 0) >= A_PTS:
            g["quality"] = "TREND"
    return o


def build(day):
    """The day's features on the converted thresholds (in this process only) -> the cache's shape. Restart-safe."""
    p = os.path.join(CACHE, f"bnf_r{R}_{day}.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    import features          # chdir to tapemap (jarvis reads data/ by relative path); read-only
    import legs
    for k, v in LEGS.items():
        setattr(legs, k, v * R)
    # the 22-28 Sep chain rows carry no expiry; BANKNIFTY is monthly (features' weekly calendar rule does not apply)
    features.infer_expiry = lambda idx, d, seen: seen or ("2026-09-29" if d <= "2026-09-29" else None)
    o = json.loads(json.dumps(features.extract(IDX, day, save=False), default=str))
    assert legs.OPEN_PTS == A_PTS, "the thresholds file changed mid-run: legs re-applied its own numbers"
    os.makedirs(CACHE, exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(o, f, separators=(",", ":"))
    os.replace(p + ".tmp", p)
    return o


def nifty_moments(day):
    """{(setup, dir)} NIFTY's demo line (filters none) traded that day, from the lab's own cache; None = no cache."""
    o = D.load("NIFTY", day)
    if o is None:
        return None
    rows, _ = D.run_day(o, dict(D.P, filters="none"))
    return {(r["setup"], r["dir"]) for r in rows}


def cell(rs):
    f = [r["fut_pts"] for r in rs if r["fut_pts"] is not None]
    if not f:
        return "n 0"
    return (f"n {len(f)} · W {sum(x > 0 for x in f)} / L {sum(x <= 0 for x in f)} · fut {sum(f):+,.0f} pts "
            f"(without best {sum(f) - max(f):+,.0f}) · shared with NIFTY {sum(bool(r.get('shared')) for r in rs)} of {len(rs)}"
            + (" · INCONCLUSIVE (n < 15)" if len(f) < 15 else ""))


def run():
    now = dt.datetime.now()
    if now.weekday() < 5 and "09:15" <= f"{now:%H:%M}" < "15:40":
        raise SystemExit("never in market hours (09:15-15:40): run after the close")
    import features          # noqa: F401  chdir to tapemap before jarvis reads data/
    import jarvis
    days = jarvis.days()[IDX]
    L = [f"# BANKNIFTY once: {len(days)} days {days[0]} -> {days[-1]} · R {R} · run {now:%Y-%m-%d %H:%M}",
         "# registered in the docstring before the run; futures points are BANKNIFTY's own; counts, never a rate", ""]
    by, sk_all, unread = {"sell": [], "buy": []}, [], 0
    for day in days:
        try:
            o = a_price(build(day))
        except Exception as e:                                   # a day that cannot be built is said, not skipped
            L.append(f"{day}: could not check — {type(e).__name__}: {e}")
            print(L[-1], flush=True)
            continue
        nm = nifty_moments(day)
        unread += all(p.get("wst") is None for p in o["per"])
        for ex, key in (("sell_itm", "sell"), ("buy", "buy")):
            rows, sk = D.run_day(o, dict(P, expr=ex), f"bnf_{key}")
            for r in rows:
                r["setup"] = "A-price" if r["setup"] == "A" else r["setup"]
                r["shared"] = None if nm is None else (("A" if r["setup"] == "A-price" else r["setup"]), r["dir"]) in nm
                r["leg"] = (r.pop("reads").get("leg") or {})
            by[key] += rows
            if key == "buy":
                sk_all += sk
        print(f"{day}: N {o['N']} dte {o['dte']} · sold {len([r for r in by['sell'] if r['day'] == day])} · "
              f"bought {len([r for r in by['buy'] if r['day'] == day])} trade(s)", flush=True)
    L.append(f"writers state unread on {unread} of {len(days)} days (B's 'writers not PAUSED' gate passed unread there)")
    for key, word in (("buy", "BOUGHT (same-side ATM) — the direction rows"), ("sell", "SOLD (other side, 1 step ITM)")):
        L += ["", f"## {word}"]
        for s in ("A-price", "B", "C"):
            rs = [r for r in by[key] if r["setup"] == s]
            L.append(f"  {s:8s} {cell(rs)} · Rs/lot {sum(r['prem_pts'] for r in rs) * LOT:+,.0f}")
        for r in by[key]:
            L.append(f"    {r['day']} {r['setup']:8s} {r['dir']} {r['side']} {r['opt']}{r['strike']} {r['entry_t']}→{r['exit_t']} "
                     f"fut {r['fut_pts']:+,.0f} · prem {r['prem_pts']:+.1f} (Rs/lot {r['prem_pts'] * LOT:+,.0f}) · leg {r['leg'].get('pts')} pts "
                     f"· dte {r['dte']} · {r['exit_why']}" + (" · shared" if r["shared"] else ""))
    a = [r["fut_pts"] for r in by["buy"] if r["setup"] == "A-price"]
    c = [r["fut_pts"] for r in by["buy"] if r["setup"] == "C"] or [r["fut_pts"] for r in by["sell"] if r["setup"] == "C"]
    L += ["", "## the predictions (direction rows; C always sells, so its rows are the same in both blocks)",
          f"  P1 A-price fut > 0 and W >= L: fut {sum(a):+,.0f}, W {sum(x > 0 for x in a)} / L {sum(x <= 0 for x in a)}, n {len(a)} -> "
          + ("could not check (no row)" if not a else ("HELD" if sum(a) > 0 and sum(x > 0 for x in a) >= sum(x <= 0 for x in a) else "FAILED")
             + (" · INCONCLUSIVE (n < 15)" if len(a) < 15 else "")),
          f"  P2 C fut <= 0: fut {sum(c):+,.0f}, n {len(c)} -> "
          + ("could not check (no row)" if not c else ("HELD" if sum(c) <= 0 else "FAILED") + (" · INCONCLUSIVE (n < 15)" if len(c) < 15 else "")),
          "", f"## refusals (the bought run): {len(sk_all)}"]
    why = {}
    for s in sk_all:
        k = f"{s['setup']}: {s['why'].split(':')[0][:60]}"
        why[k] = why.get(k, 0) + 1
    L += [f"  {n:3d} × {k}" for k, n in sorted(why.items(), key=lambda x: -x[1])]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "banknifty_oos.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(OUT, "banknifty_oos_rows.jsonl"), "w", encoding="utf-8") as f:
        for key in by:
            for r in by[key]:
                f.write(json.dumps(dict(r, expr=key), ensure_ascii=False, default=str) + "\n")
    print("\n" + "\n".join(L))


def selfcheck():
    """The harness is the lab's: its documented NIFTY row comes out (HANDOVER §5), and the A-price patch is narrow."""
    rows, _ = D.run_day(D.load("NIFTY", "2026-10-29"), dict(D.P, filters="none"))
    a = next(r for r in rows if r["setup"] == "A")
    assert (a["opt"], a["strike"], a["entry_px"]) == ("PE", 22800, 173.0) and round(a["prem_pts"]) == 97, a
    o = {"per": [{"t": "09:40", "leg": {"quality": "OPENING", "pts": A_PTS}}, {"t": "09:41", "leg": {"quality": "OPENING", "pts": A_PTS - 1}},
                 {"t": "10:05", "leg": {"quality": "ROTATION", "pts": 999}}, {"t": "09:30", "leg": None}]}
    assert [(p["leg"] or {}).get("quality") for p in a_price(o)["per"]] == ["TREND", "OPENING", "ROTATION", None]
    assert o["per"][0]["leg"]["quality"] == "OPENING", "a_price must not touch its input"
    assert P["afl_pts"] == (192.0, 288.0) and A_PTS == 240.0
    print("banknifty_oos selfcheck ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selfcheck", action="store_true")
    selfcheck() if ap.parse_args().selfcheck else run()
