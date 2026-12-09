"""v7.py -- ONE: the single line drawn from the seven (17 Nov, her "if you take all create 1 algo out of this", then
"Build v7"). A SHADOW line beside the others. NO ORDER PATH. It adds no new engine: gear 1 is v4's engine and gear 2 is
v6's, each behind a gate, so v4 and v6 themselves are untouched (their run_day takes an optional gate v7 alone passes).

REGISTERED 17 Nov, AFTER reading all 86 forward rows of 2-17 Nov. Every rule below was chosen with those rows in view,
so those 12 sessions are IN-SAMPLE for v7 and say nothing about it. Its record starts at V7_FROM.
  WHERE   NIFTY only (SENSEX futures are too thin for flow reads; forward v4 SENSEX 1 W / 4 L, v6 SENSEX 1 W / 7 L).
  GEAR 1  the fade at her zone: v4's Jarvis zone cards of kind fade / range (ZF / ZR), v4's own take, expression, fills
          and §6a walk. With-trend cards (ZW) are not taken: the trend is gear 2's. Two gates on top:
            MIN STOP  the stop must be >= MIN_STOP_U x U away at the decision (U = the stack's unit, max(sigma, 0.1 % of
                      price)), else no trade: a card known 3 min after its close left stops 3.5-25 pts away (4 of v4's 7
                      losses, out in 0-3 min).
            ONE LOSS PER LEVEL  after a losing v7 trade on a band + side, no second trade there that day (17 Nov: the
                      same SENSEX level re-sold 9 min after its stop).
  GEAR 2  the pullback with the trend: v6's PB (its arm, trigger, ride and exits) only when
            the state at the trigger is a CONFIRMED trend (the word carries no "unconfirmed": forward v6 took 15 of 17
            on "leg, unconfirmed", 2 W / 13 L) · the card margin is >= v6.STRONG_BY (PB+; plain PB was 0 W / 7 L) ·
            it is not 0 DTE (a bought option on expiry day lost 2.2R on a 40-pt futures move).
          v6's fade and goose are off here (gear 1 is the fade).
  BOTH    one position at a time across the gears, the earlier entry keeps the slot.
          PREMIUM STOP: a minute whose first quote shows the option 1R (the row's r_prem) against the trade closes it
          at the next minute's quote, whatever the futures stop says (v6 forward: three rows at -1.9R to -2.2R on a 1R
          plan, decay and slipped stops). After a premium stop that gear stays shut until its engine's own exit minute
          (the engine's walk is not re-run; this only ever removes a trade, it never adds one).
          Her 15:00 flat and every other rule of v4 / v6 as they stand.
  NOT IN  setup A at the leg's extreme (0 W / 5 L forward), the iron fly (0 W / 4 L), the touch entry of setup C.
  KILL    V7-K1 per gear at 20 rows: R without the best <= 0 -> that gear is switched off.
          V7-K3 -6R from peak -> stop, her review.
  CAUTION gear 1 rests on 12 forward rows of v4, gear 2 on 2. This is a hindsight pick: judged forward only, tuned on
          nothing. New numbers: none (1U, the margin 2 and 1R are the stack's own).
SKIPs: `no` a read said no · `unread` could not check · `v7` its own refusal (a gate, in a trade, 15:00, no quote).

    python v7.py --seen 2026-11-09 2026-11-17     a RUN CHECK on the lab's cache (seen days, NOT evidence; after 15:40)
"""
import argparse
import datetime as dt

import replay as D
import v4 as V4
import v5 as V5
import v6 as V6

V7_FROM = "2026-11-18"
IDX = "NIFTY"
MIN_STOP_U = 1.0


def _blocked(t, blocks):
    return next((f"in a v7 trade until {b}" for a, b in blocks if a <= t <= b), None)


def gear1(o, blocks, dead):
    """v4's zone cards behind v7's gates -> (rows, skipped). dead = {(band, dir): the minute a v7 trade lost there}."""
    def gate(c, p, r_fut):
        key = (c.get("band"), "▼" if c["side"] == "SELL" else "▲")
        u = D.U_of(p)
        why = ("a with-trend zone card: the trend is gear 2's" if c["kind"] not in ("fade", "range") else
               _blocked(c["known"], blocks) or
               (f"{key[0]} {key[1]} already lost at {dead[key]}: one loss per level per day" if dead.get(key, "99:99") < c["known"] else
                f"stop {r_fut:.1f} pts away, under {MIN_STOP_U:g}U ({u:.1f} pts): inside the noise" if r_fut < MIN_STOP_U * u else None))
        return why and (why, "v7")
    rows, sk = V4.run_day(o, gate=gate)
    return [dict(r, gear=1) for r in rows], sk


def gear2(o, blocks):
    """v6's pullback behind v7's gates -> (rows, skipped)."""
    per, mins = o["per"], o["mins"]
    ms = {r["t"]: r for r in o.get("mstate") or ()}

    def gate(pb, d, i):
        if pb != "PB":
            return "v6's fade / goose: not a v7 playbook", "v7"
        word = str((ms.get(mins[i]) or {}).get("word") or "")
        if "unconfirmed" in word:
            return f"state {word}: the trend is not confirmed", "no"
        if o["dte"] == 0:
            return "0 DTE: no bought option on expiry day", "v7"
        fam = V5.families(V5.card(per[i], d, per, i))
        margin = sum(v == "with" for v in fam.values()) - sum(v == "against" for v in fam.values())
        if margin < V6.STRONG_BY:
            return f"card margin {margin:+d}, needs {V6.STRONG_BY:+d}", "no"
        why = _blocked(mins[i], blocks)
        return why and (why, "v7")
    rows, sk = V6.run_day(o, gate=gate)
    return [dict(r, gear=2) for r in rows], [s for s in sk if s["setup"] == "PB" or s["skip"] == "unread"]


def prem_stop(o, r):
    """The row, closed early if a minute's first quote showed the option 1R (r_prem) against it; else unchanged."""
    mins, short = o["mins"], r["side"] == "SELL"
    for j in range(mins.index(r["entry_t"]) + 1, mins.index(r["exit_t"]) + 1):
        q = D.quote(o, mins[j], r["strike"], r["opt"], "ask" if short else "bid", 0)
        if not q or q["ts"] <= r["entry_fill_ts"] or (q["px"] - r["entry_px"]) * (1 if short else -1) < r["r_prem"]:
            continue
        qx, tail = V4._quote_after(o, j + 1, r["strike"], r["opt"], "ask" if short else "bid")
        if qx is None:
            return r
        pts = (r["entry_px"] - qx["px"]) if short else (qx["px"] - r["entry_px"])
        fx, d = o["per"][j]["fc"], (1 if r["dir"] == "▲" else -1)
        return dict(r, exit_t=mins[j], exit_fill_ts=qx["ts"], exit_px=qx["px"], prem_pts=round(pts, 2), exit_fc=fx,
                    fut_pts=round((fx - r["entry_fc"]) * d, 1) if fx is not None else None,
                    R=round(pts / r["r_prem"], 2), rs=round(pts * o["lot"] * r["lots"]),
                    exit_why="PREMIUM STOP (1R)" + tail, engine_exit={"t": r["exit_t"], "why": r["exit_why"]})
    return r


def run_day(o, P=None):
    """One index-day -> (rows, skipped). Both gears run, then re-run with what the other gear (or an earlier loss on the
    level) rules out, until nothing changes: every refusal uses only minutes before the refused entry."""
    if o["idx"] != IDX:
        return [], []
    blocks, dead = {1: [], 2: []}, {}
    for _ in range(50):                                           # each pass adds one block or one dead level
        r1, s1 = gear1(o, blocks[1], dead)
        r2, s2 = gear2(o, blocks[2])
        r1, r2 = [prem_stop(o, r) for r in r1], [prem_stop(o, r) for r in r2]
        rows = sorted(r1 + r2, key=lambda r: r["entry_t"])
        clash = next(((a, b) for a, b in zip(rows, rows[1:]) if b["entry_t"] <= a["exit_t"]), None)
        if clash:                                                 # only ever across gears: each engine is one-at-a-time
            blocks[clash[1]["gear"]].append((clash[0]["entry_t"], clash[0]["exit_t"]))
            continue
        again = False
        for i, r in enumerate(r1):
            key = (r["card"]["band"], r["dir"])
            if r["R"] < 0 and key not in dead:
                dead[key] = r["exit_t"]
                again = again or any((x["card"]["band"], x["dir"]) == key for x in r1[i + 1:])
        if not again:
            break
    sk = [dict(s, skip="v7" if s["skip"] in ("v4", "v6") else s["skip"]) for s in s1 + s2]
    return rows, sorted(sk, key=lambda s: s["t"] or "")


def counts(skipped):
    out = {"no": 0, "unread": 0, "v7": 0}
    for s in skipped:
        out[s["skip"]] = out.get(s["skip"], 0) + 1
    return out


def seen(first, last):
    """A RUN CHECK over the lab's cache: does v7 run, and what do its gates refuse. Every day here was seen: not evidence."""
    now = dt.datetime.now()
    if now.weekday() < 5 and "09:15" <= f"{now:%H:%M}" < "15:40":
        raise SystemExit("never in market hours (09:15-15:40): run after the close")
    import glob
    import os
    days = sorted(os.path.basename(p)[len(f"feat_{IDX}_"):-5] for p in glob.glob(os.path.join(D.CACHE, f"feat_{IDX}_*.json")))
    print(f"# v7 RUN CHECK {first} -> {last} on seen days — NOT evidence; no number moves on it\n")
    for day in (d for d in days if first <= d <= last):
        rows, sk = run_day(D.load(IDX, day))
        print(f"{day}: {len(rows)} trade(s) · skips {counts(sk)}")
        for r in rows:
            print(f"    gear {r['gear']} {r['setup']} {r['side']} {r['opt']}{r['strike']} {r['entry_t']}→{r['exit_t']} "
                  f"fut {r['fut_pts']:+,.1f} · prem {r['prem_pts']:+.1f} · R {r['R']:+.2f} · stop {r['r_fut']} pts · {r['exit_why']}")
        for s in sk:
            if s["skip"] == "v7":
                print(f"    not taken {s['t']} {s['setup']}: {s['why']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seen", nargs=2, metavar=("FIRST", "LAST"), required=True)
    seen(*ap.parse_args().seen)
