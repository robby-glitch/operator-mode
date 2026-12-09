"""v4.py -- the market-state line (6 Nov, her "can it improve our algo as well"). A SHADOW line only: it trades HER zone
(§1b, zone3 triggers) as Jarvis's zone card judges it (tapemap mstate.py, spec 2026-11-06 §5-§6a), on paper, beside
demo_sell / demo_buy / v2 / v3. Its forward record starts at V4_FROM; review/V4.md says what it reads and reports.

Reads ONLY what features.extract stored from jarvis.build: `zone_cards` (verdict, kind, state, vol, signs, stop, targets,
known, the §6a `trade` walk) and the slim `mstate` rows. Nothing is re-judged here: Jarvis's card is the rule.
  take       STRONG / TAKE / TAKE · smaller target, from the minute the card was `known` (never earlier); one trade per
             index at a time; no new trade at or after 15:00 (her practice, replay.P); no sold option on 0 DTE after 14:00.
  expression BUY the trade's side (ATM; SELL card -> long PE) on a with-trend band, or whenever vol is EXPANDING / could
             not check (spec §5: TREND + EXPANDING buys the trend side); SELL premium (one step ITM, replay's sell_itm)
             on a fade or a range edge when vol is CONTRACTING / NORMAL (spec §5: RANGE + CONTRACTING sells the edges).
  exit       the card's own §6a walk, minute by minute: stop beyond the trigger candle (or u3 after WIDEN), the hard line
             at a 3-min close beyond u3, VWAP then the next band (VWAP only on a smaller target). Plus 15:00 (her
             practice) and the 0 DTE 14:30 rule for a sold option. The walk ends 46 min after `known`
             (jarvis.MANAGE_WIN): a trade still open then is closed there, "TIME: §6a window over".
  skips      every SKIP card is logged and counted as `no` (a read said no) or `unread` (it was SKIP only because something
             could not be checked: the 5 Nov caution); v4's own refusals (in a trade, 15:00, no quote) are `v4`.
Fills as replay.py: the first chain snapshot of the minute after the decision, buy at ask, sell at bid. R on the
trigger-candle stop: |delta| x stop distance (x 1.25 sold), as the demo. Lots 2-5 on replay.P's risk. NO ORDER PATH.

    python v4.py --insample 2026-10-28 2026-11-06     IN-SAMPLE sanity: does v4 run (after 15:40 only; tune nothing on it)
"""
import argparse
import bisect
import datetime as dt
import json
import math
import re

import replay as D

V4_FROM = "2026-11-09"      # the first forward day (the market-state build is committed + live from her next restart)
TAKE = ("STRONG", "TAKE", "TAKE · smaller target")
SETUP = {"with": "ZW", "fade": "ZF", "range": "ZR"}      # zone with-trend / zone fade / zone band to band


def skip_kind(c):
    """A SKIP card -> "no" (a read said no) or "unread" (SKIP only because an input could not be checked)."""
    if c["kind"] is None:
        return "unread" if not c.get("signs") or "could not check" in (c.get("why") or "") else "no"
    if c["kind"] == "fade":
        ok = {s["k"]: s["ok"] for s in c["signs"]}
        if c.get("vol") == "EXPANDING" and False in (ok.get("band"), ok.get("wall")):
            return "no"                                   # her 6 Nov rule failed on a read, not on a blank
        need = re.search(r"\(needs (\d+)\)", c.get("why") or "")
        if need and c["n"] + (5 - c["N"]) < int(need.group(1)):
            return "no"                                   # even every unread sign as a yes would not reach it
    return "unread"                                       # vol "?", an unread sign, or a hole in the trigger candle


def expression(c):
    """'BUY' or 'SELL' from the card's kind and the volatility state (spec §5)."""
    return "BUY" if c["kind"] == "with" or c.get("vol") not in ("CONTRACTING", "NORMAL") else "SELL"


def card_text(c):
    return (f"{c.get('band') or c['side']} {c.get('level') or c.get('px') or 0:,.0f}f · {c.get('state')} · "
            f"{c.get('vol') or '?'} · {c['verdict']}" + (f" ({c['n']} of {c['N']} signs read)" if c.get("N") else ""))


def _quote_after(o, j, k, side, want):
    """The first quote from minute index j on (replay.quote looks 3 ahead); none left -> the last seen quote."""
    mins = o["mins"]
    for jj in range(j, len(mins)):
        q = D.quote(o, mins[jj], k, side, want)
        if q:
            return q, ""
    for m in reversed(mins):
        row = (o["q_first"].get(m) or {}).get("q", {}).get(str(k))
        if row:
            b, a = (row[0], row[1]) if side == "CE" else (row[3], row[4])
            if b and a:
                return {"px": a if want == "ask" else b, "ts": o["q_first"][m]["ts"]}, " · last seen quote"
    return None, ""


def _exit(o, c, tr, short, dte, P):
    """(minute, why) the card's walk (or 15:00 / 0 DTE / its window end) closes the trade; why END OF RECORD = still open."""
    close_m, last = D.hm2m(P["close_at"]) - 1, o["mins"][-1]
    for e in tr:
        if not e["open"]:
            return e["t"], (e["chips"] or ["walk ended"])[-1]
        if D.hm2m(e["t"]) >= close_m:
            return e["t"], f"TIME {P['close_at']}"
        if short and dte == 0 and D.hm2m(e["t"]) >= D.hm2m("14:29"):
            return e["t"], "0 DTE 14:30 (sold option, expiry unwind)"
    t = tr[-1]["t"]
    return t, "END OF RECORD" if t == last else "TIME: §6a window over (46 min)"


def over_before(o, c):
    """Was the card's trade already over before it was `known` (a row written after its close)? mstate.trade walks from
    the close but shows rows from `known`, so an end in between reads as an end AT `known`. Re-read those minutes from
    the record: the stop crossed, or the last target (VWAP on a smaller target, else the next band) reached -> the
    minute and what; else None (the trade is entered at `known`, even when it ends in that same minute)."""
    top = c["side"] == "SELL"
    D = 1 if top else -1
    for p in o["per"]:
        if not c["close"] < p["t"] < c["known"] or None in (p.get("fh"), p.get("fl"), p.get("vwap"), p.get("sd")):
            continue
        ax, fx = (p["fh"], p["fl"]) if top else (p["fl"], p["fh"])
        if D * (ax - c["stop"]) > 0:
            return f"{p['t']}: stop {c['stop']:,.0f}f crossed"
        tg = p["vwap"] - (0 if len(c.get("targets") or ()) == 1 else D * p["sd"])
        if D * (tg - fx) >= 0:
            return f"{p['t']}: target {tg:,.0f}f reached"
    return None


def run_day(o, P=None, gate=None):
    """One index-day -> (rows, skipped). Causal: a card is used from its `known` minute, which is <= the last minute.
    gate (v7 only; v4 itself passes none): gate(card, decision row, r_fut) -> (why, skip kind) to refuse an entry."""
    P = P or D.P
    idx, day, mins, per = o["idx"], o["day"], o["mins"], o["per"]
    step, lot, dte = o["step"], o["lot"], o["dte"]
    rows, skipped = [], []

    def skip(c, why, kind):
        skipped.append({"idx": idx, "day": day, "t": c["known"] if c else (mins[0] if mins else None),
                        "setup": SETUP.get(c and c["kind"], "Z"), "why": why, "skip": kind,
                        "card": c and card_text(c), "close": c and c["close"]})

    if "zone_cards" not in o or (not o.get("mstate") and o.get("mstate_note")):
        skip(None, "could not check — " + (o.get("mstate_note") or "this cache has no market state (built before v4)"), "unread")
        return rows, skipped
    ms = {r["t"]: r for r in o["mstate"]}
    busy = None                                                  # the minute the open trade exits
    for c in sorted((c for c in o["zone_cards"] if mins and c["known"] <= mins[-1]), key=lambda c: c["known"]):
        if c["verdict"] not in TAKE:
            skip(c, c["why"], skip_kind(c))
            continue
        if c.get("in_trade"):
            skip(c, f"same-side touch inside the {c['in_trade']} trade (an ADD candidate, not taken)", "v4")
            continue
        if busy and c["known"] <= busy:
            skip(c, f"in a trade until {busy}", "v4")
            continue
        if c["known"] >= P["no_new_after"]:
            skip(c, f"at or after {P['no_new_after']}: no new trade (her practice)", "v4")
            continue
        side_word, d = expression(c), (-1 if c["side"] == "SELL" else 1)
        short = side_word == "SELL"
        if short and dte == 0 and c["known"] >= P["expiry_no_new_after"]:
            skip(c, f"0 DTE after {P['expiry_no_new_after']}: no sold option", "v4")
            continue
        tr = c.get("trade") or []
        gone = None if not tr or tr[0]["open"] else over_before(o, c)
        if not tr or gone:
            skip(c, f"row known {c['known']}, the trade was over before it ({gone})" if tr else "no §6a walk for this card",
                 "v4")
            continue
        j = bisect.bisect_left(mins, c["known"])
        p = per[j - 1] if j else None                             # the decision minute: the last one before `known`
        if j >= len(mins) or not p or p["fc"] is None or p["spot"] is None:
            skip(c, f"could not check — no fut / spot before {c['known']}", "v4")
            continue
        atm = int(round(p["spot"] / step) * step)
        k0, opt, _ = D.pick_strike("sell_itm" if short else "buy", d, atm, step)
        k, q = D.nearest_quoted(o, mins[j], k0, opt, "bid" if short else "ask", step, P.get("fallback_steps", 0))
        if q is None:
            skip(c, f"no quote for {k0} {opt} within 3 min (nor within {P.get('fallback_steps', 0)} strikes)", "v4")
            continue
        r_fut = (p["fc"] - c["stop"]) * d
        if r_fut <= 0:
            skip(c, f"stop {c['stop']:,.0f}f on the wrong side of {p['fc']:,.0f}f at {c['known']}", "v4")
            continue
        no = gate and gate(c, p, r_fut)
        if no:
            skip(c, *no)
            continue
        delta = abs(q["delta"]) if isinstance(q.get("delta"), (int, float)) and q["delta"] else 0.5
        r_prem = delta * r_fut * (P["gamma_x"] if short else 1.0)
        lots = int(max(P["lots_min"], min(P["lots_max"], math.floor(P["risk_rs"] / max(1e-9, r_prem * lot)))))
        et, why = _exit(o, c, tr, short, dte, P)
        je = mins.index(et)
        qx, tail = _quote_after(o, je if why == "END OF RECORD" else je + 1, k, opt, "ask" if short else "bid")
        if qx is None:
            skip(c, f"could not check — no exit quote for {k} {opt}", "v4")
            continue
        busy = et
        pts = (q["px"] - qx["px"]) if short else (qx["px"] - q["px"])
        fx = per[je]["fc"]
        widen = any(ch.startswith("WIDEN ·") for e in tr if e["t"] <= et for ch in e["chips"])
        u3 = c.get("u3" if d == -1 else "d3")
        rows.append({
            "idx": idx, "day": day, "dte": dte, "setup": SETUP[c["kind"]], "dir": "▲" if d == 1 else "▼",
            "side": side_word, "structure": ("short_" if short else "long_") + ("put" if opt == "PE" else "call"),
            "opt": opt, "strike": k, "expiry": o.get("expiry"), "lots": lots,
            "entry_t": c["known"], "entry_fill_ts": q["ts"], "entry_px": q["px"], "exit_t": et, "exit_fill_ts": qx["ts"],
            "exit_px": qx["px"], "prem_pts": round(pts, 2), "entry_fc": p["fc"], "exit_fc": fx,
            "fut_pts": round((fx - p["fc"]) * d, 1) if fx is not None else None,
            "stop_fut": c["stop"], "stop_last": u3 if widen and u3 is not None else c["stop"],
            "r_fut": round(r_fut, 1), "r_prem": round(r_prem, 2), "R": round(pts / r_prem, 2), "rs": round(pts * lot * lots),
            "exit_why": why + tail, "widen": widen,
            "card": {x: c.get(x) for x in ("t", "close", "known", "late", "band", "level", "px", "verdict", "kind",
                                            "state", "vol", "n", "N", "targets", "gate")},
            "state_at_exit": (ms.get(et) or {}).get("word"),
            "reads": {"card": card_text(c)},
        })
        if k != k0:
            rows[-1]["fallback"] = {"planned": k0, "used": k}
    return rows, skipped


def counts(skipped):
    """{kind: n} over the skip rows -- the 5 Nov caution: unread SKIPs are never pooled with a read's no."""
    out = {"no": 0, "unread": 0, "v4": 0}
    for s in skipped:
        out[s["skip"]] = out.get(s["skip"], 0) + 1
    return out


def insample(first, last):
    """IN-SAMPLE sanity only: v4 over recorded days (fresh frames, save=False, no cache written). Tunes nothing."""
    now = dt.datetime.now()
    if now.weekday() < 5 and "09:15" <= f"{now:%H:%M}" < "15:40":
        raise SystemExit("never in market hours (09:15-15:40): run after the close")
    import features          # noqa: E402  chdir to tapemap (jarvis reads data/ by relative path)
    import jarvis            # noqa: E402
    import shadow            # noqa: E402
    rows, sk = [], []
    for idx in shadow.IDXS:
        for day in (x for x in jarvis.days()[idx] if first <= x <= last):
            o = json.loads(json.dumps(features.extract(idx, day, save=False), default=str))   # = the cache's shape
            r, s = run_day(o)
            rows += r
            sk += s
            print(f"{idx} {day}: {len(o['zone_cards'])} cards · {len(r)} trade(s) · skips {counts(s)}", flush=True)
    print(f"\n# v4 IN-SAMPLE {first} → {last} — a run check, NOT evidence; no threshold moves on it\n")
    print("\n".join(shadow.table(shadow.cells({"v4": rows}))))
    print(f"\nSKIPs: {counts(sk)}  (unread = SKIP only because something could not be checked)")
    for r in rows:
        print(f"  {r['idx']} {r['day']} {r['setup']} {r['side']} {r['opt']}{r['strike']} {r['entry_t']}→{r['exit_t']} "
              f"₹{r['rs'] / r['lots']:+,.0f}/lot · {r['reads']['card']} · {r['exit_why']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--insample", nargs=2, metavar=("FIRST", "LAST"), required=True)
    insample(*ap.parse_args().insample)
