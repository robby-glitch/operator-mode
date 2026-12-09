"""v6.py -- SIGMA: her brainstormed VWAP-sigma engine (Downloads/vwap_sigma_algo.py, 7 Nov) rebuilt to the lab's rules.
Her words: "create a best algo out of this and check it through build it lets test it for couple of days".
A SHADOW line beside demo_sell / demo_buy / v2 / v3 / v4 / v5. NO ORDER PATH. Reads only what features.extract stored.

WHAT THE BRAINSTORM HAD, AND WHAT CHANGED (review of 7 Nov; all defects were shown on synthetic bars):
  kept     the skeleton: regime -> playbook -> ARM at a location -> TRIGGER on confirmation -> HOLD by OI; the three
           playbooks FADE (balance), PULLBACK (trend), GOLDEN GOOSE (coil -> blast); the don'ts (nothing inside 1 sigma,
           no fade on a trend day, no new entry after 15:00); the HOLD extension "at target hold only if writers are
           covering, stop to entry, one more band"; the mirror-leg read (CE and PE premiums on their own bands).
  fixed    1 the pullback could never fire (its regime needed 6 closes beyond 1 sigma while the arm needed a close
             inside): the regime is now Jarvis's market state, which has memory (spec 2026-11-06 §3);
           2 the end-of-day exit never priced on 3-min bars: exits are the lab's (15:00, intrabar, filled next minute);
           3 fixed 25 / 15 index points: every distance is now in sigma of the frame's own bands (A260);
           4 the squeeze compared today's growing session sigma with past closing sigmas: the coil is now Jarvis's
             volatility state (CONTRACTING, time-of-day normalised);
           5 the regime flipped bar to bar, so a one-bar dip armed a fade against a walk: the state has memory;
           6 fades were symmetric: both sides still run, but the top fade and the bottom fade are scored apart (FD▲ / FD▼),
             because this record rejected selling the upper band and kept the buy-side d3 (research-findings §1, §2);
           7 flow_confirms / oi_writers_covering were stubs: now the bar's delta (flow) and the §1d fronts (OI).
  dropped  nothing. The goose is predicted dead here (compression breakouts, ORB: research-findings §2) and runs anyway,
           as its own setup, so the forward record can say so.

REGISTERED BEFORE ANY ROW WAS COMPUTED (7 Nov; the only frame facts seen: 5 Nov NIFTY field shapes and counts):
  BANDS    the frame's session VWAP and volume-weighted sigma (jarvis.py; 1-min, cumulative). z = (close - VWAP) / sigma at
           each 3-min close (her bars, from 09:15). A bar with a hole is not judged. Nothing before 09:45; no new entry at
           or after 15:00; one trade at a time per index. NIFTY and SENSEX (SENSEX on NIFTY's flow, §1q), as v4.
  REGIME   Jarvis's market state at the close: TREND (any "TREND" word, with its direction) · BALANCE (RANGE) · none
           (OPENING / unread). Volatility: its vol word (EXPANDING / NORMAL / CONTRACTING / ?).
  FD  fade BALANCE only, and not when vol is EXPANDING (spec §5: RANGE + EXPANDING -> stand aside). [02:10 text, SUPERSEDED
           by the 7 Nov review block below before any forward row: ARM at a close with |z| >= 2; TRIGGER two consecutive
           closes back inside 2 sigma, the second with the bar's delta on the fade's side; disarm on a close inside 1 sigma.]
           Now: ARM on a bar touching the band, TRIGGER on a close beyond the reference bar's far side (her two-candle
           rule). Disarm: the state turning TREND against the fade ("band walk, do NOT fade"). Stop: the excursion's
           extreme + 0.25 sigma beyond. Target: the VWAP at the trigger.
  PB  pull TREND only, direction d. ARM at a close with d*z in [0, 1] (the home band). TRIGGER: a close with d*z > 1 and
           the bar's delta with the trend. Disarm: a close through VWAP (d*z < 0), the state leaving TREND d, or (7 Nov
           review) a close at or beyond the 2 sigma band (no room). Stop: the pullback's extreme - 0.25 sigma. Target:
           VWAP + d * 2 sigma at the trigger (the outer band).
  GG goose a coil = vol CONTRACTING on >= 12 of the previous 15 closes (45 min), then a close with |z| >= 3: go with it,
           no reclaim. Stop: the trigger bar's opposite extreme - 0.25 sigma. Target: close + d * 1 sigma.
  HOLD     the STRENGTH LADDER (7 Nov 03:00, her "Yes, build it", written before the first forward day; it replaces the
           brainstorm's one-shot extension). At every 3-min close in a trade, five live reads, each with / against:
             bands  the vol state EXPANDING or NORMAL (the bands still widening) · fuel  the trapped side's writers
             covering (the CE front UNWINDING for an up move, PE for a down move) · push  the last handshake answer in
             15 min, for the trade (a push with it answered TOOT / PHANS, or a push against it answered TIKI / NAHI) ·
             flow  the bar's delta with the trade · sync  all three indices with it (the all3 piece).
           strength = the number of reads WITH (0-5), a count, never a rate. At the target's touch:
             strength >= 4 -> EXTEND: the target steps one sigma out (step 1), then no target at all (step 2: ride);
                              the stop trails the last pullback's extreme - 0.25 sigma on every new extreme (HOLD v2's
                              shape; 7 Nov review: the pullback must be >= 1U deep, and the stop goes to entry only once
                              MFE >= 2R -- replay.P.trail_min_u / be_lock_r -- never at the step itself);
             strength <= 3 -> exit at the target.
           While riding (after a step), a 3-min close with strength <= 1 ends the ride at that close. Other exits: the
           stop (intrabar) · the state turning TREND against the trade · 15:00 · 0 DTE 14:30 for a sold option.
           No new entry at or after 14:30 (7 Nov review, P.rzf_to).
           Every row carries strength at entry, its maximum, the ladder's steps and the exit's strength.
  EXPRESS  v4's rule (spec §5): a fade or a range edge SELLS premium one step ITM unless vol is EXPANDING or unread
           (then BUY ATM); with-trend (PB, GG) BUYS ATM. The other expression is priced on the same minutes as `alt`.
  CARD     v5's fourteen reads in five families (the micro family and BANKNIFTY added 7 Nov 03:30, before the first forward
           day), logged on every row, never a gate; "+" on the setup when the margin >= 2.
  MIRROR   logged, never a gate: the ATM CE and PE premiums (the frame's `opt` minute read) each as a z against their
           own time-weighted mean and sd since 09:20 (no premium volume on the record, so time-weighted, and the ATM
           strike hops with spot: both said on the row). sum = z_ce + z_pe: near 0 = the move is delta; > 0 = both legs
           rich (vol bid); < 0 = both crushed.
  PREDICT  P1 PB: futures points > 0 at n >= 20. P2 FD▲ (the lower band, the buy-side fade) > 0 and FD▼ (the upper band,
           the sell-side fade) <= 0 at n >= 15 each (the arrows were swapped in the 02:10 text: ▲ is d = +1 = the fade UP from
           the lower band, as the code and the rows always had it; relabelled 7 Nov review, the prediction itself unchanged).
           P3 GG: <= 0 at n >= 15. P4 the HOLD extension: rows where it fired vs rows where the target closed the trade,
           described only.
  KILL     V6-K1 per playbook at 20 rows: futures points without the best <= 0 -> that playbook is switched off.
           V6-K3 -6R from peak -> stop, her review.
  FORWARD  from V6_FROM in the evening shadow. The in-sample run is a run check, NOT evidence; every day in it was seen.
           Variant ledger 95 -> 98 (three playbooks). New numbers: the coil (12 of 15), the card margin (2) and the ladder's
           4-of-5 / 1-of-5; every other number is the brainstorm's own (2, 3, 1, 2 bars) or the stack's (0.25 sigma, 09:45).
REVIEW 7 Nov (Sat, 03:30; a desk quant's pass, before the first forward day 9 Nov). Disclosed: the 02:38 in-sample txt
  was read before these rules were written (its cells are in HANDOVER §0); the measurements below are on the same seen
  days [M, scratch measure_v6.py over review/out/cache]. No number below is new: each is the stack's own, named.
  FD  her two-candle ZONE rule replaces the brainstorm's two-close reclaim (research-findings §1b / §5c: "reaching d2 IS
      the event"; the reclaim had no reference bar, so the entry's distance from the stop was unbounded -- 25 Sep NIFTY
      armed at z -2.4 and entered at -1.3, risk 1.35σ for a 1.3σ target -- and came 6 min after the first close inside).
      ARM a 3-min bar whose low touches VWAP - 2σ (high touches VWAP + 2σ) on a RANGE close not EXPANDING; that bar is
      the REFERENCE; a later bar with a new extreme replaces it (§1b re-arm). TRIGGER a 3-min close beyond the reference
      bar's far side (its high for a buy, its low for a sell) with the bar's delta on the fade's side and the close still
      short of VWAP (room; a trigger past its own target is no trade). Stop the extreme + 0.25σ beyond (unchanged),
      target VWAP (unchanged). Disarm: the state TREND against (band walk). The 1σ "chop" disarm is dropped (her rule has
      none). Fades open at P.rzf_from 10:00 (the demo's zone fade, atlas §8), pullbacks still at 09:45. Touch arms about
      twice as often as a close beyond [M: RANGE bars touching 2σ 85 NIFTY / 84 SENSEX vs closes beyond 39 / 49].
  PB  a would-be trigger close at or beyond the 2σ band DISARMS ("no room"): its target is already behind it; the old
      code entered and touched the target the same minute (22 Sep SENSEX 10:32, z -2.3, stepped at 10:33) [M: 1 row].
  HOLD the ladder no longer jumps the stop to entry at a step. research-findings §1 measured breakeven at -13 pts per
      trade on NIFTY (the entry zone is re-tested before the move resumes), and HOLD v2 (§1m) registered the lock at
      MFE >= 2R instead: replay.P.be_lock_r (2.0) now applies to every v6 trade, extended or not. The trail's reference
      pullback must be >= replay.P.trail_min_u (1.0) x U deep (U = max(σ, 0.1 % of price), the stack's unit): the demo's
      v0 bug, "a shallow wiggle at the extreme stopped 5 of 6 rides in 7-11 min". [M on the seen days: 20 steps, 13 ended
      on the trailed stop, 9 of those 13 for less than the target would have paid; the stepped rows carry the whole PB
      result on both indices: NIFTY +205 of +141, SENSEX +1,352 of +1,182.] Exit label "LOCK (2R)" when that stop hits.
  TIME no new entry at or after P.rzf_to 14:30 (the stack's "before the last hour" for B and C): a 0.8σ target needs
      more than the 30 min left before her 15:00 flat [M: entries >= 14:30 NIFTY n 2, SENSEX n 3 (0 W / 3 L), INCONCLUSIVE].
  LEFT ALONE, with the measurement: the bands read is "with" on 91 % of closes (NORMAL 2,037 + EXPANDING 744 of 3,053
      NIFTY closes), so the ladder's 4-of-5 is in effect 3-of-4 -- P4 judges it forward, her signed design is not retuned
      here · the goose cannot fire on SENSEX (0 coiled closes in 30 days; NIFTY 56 coiled, 6 closes at |z| >= 3, never
      both) -- predicted dead, left as registered · reward/risk on PB is 0.86 (NIFTY) / 0.80 (SENSEX) at the median
      with 25 of 41 / 26 of 36 rows below 1: a with-trend scalp whose premium pays the spread -- NIFTY PB made +141 fut
      points and -20 Rs/lot while the logged sale (`alt`) made about +6,800 Rs/lot on the same minutes; the expression
      stays BUY (spec §5) and the forward `alt` column decides, as K6 does for the demo · NIFTY + SENSEX the same way is
      one bet at 2 x 5 lots (quant/REVIEW §5): rows are scored per index, the exposure is hers to size · a PB in a state
      that turns RANGE mid-trade keeps its stop and target (only TREND against exits) · the micro book sign stays as
      registered (oi-lab's warning vs the measured order-flow-imbalance sign: forward decides) · session σ at 09:45 is
      0.4 x its 13:30 value (NIFTY median 23.7 vs 54.3 pts, min 7.4) [M]: the 09:45 open and the RANGE gate stand; early
      PB rows (< 10:30) are n 8 / n 4, INCONCLUSIVE.
HER TWO RULES, 7 Nov (Sat, 04:00; her words: "on trending days hold the trades and rides the band safely" and "check
  trades or condition after 10 am ... once these bands are formed ... skip morning wiggles"; written before any forward
  row, before the numbers below were looked at):
  RIDE  PB has NO target on a trend day: it rides. Exits, the first of: the trailed stop (the last pullback's extreme
        - 0.25σ, the pullback >= 1U deep, moved only on a new extreme: HOLD v2's shape) · HOLD v2's lock at MFE >= 2R ·
        a 3-min close through the session VWAP (the trend's home is lost) · the state leaving TREND in the trade's
        direction at a 3-min close (mstate has memory, so this is her structure / writers-flip rule, not a wiggle) ·
        15:00. The strength ladder no longer manages PB (a pullback bar's own delta reads "against" by construction, so
        a strength exit would sell the pullback it is meant to hold through); it still manages FD and GG, which keep a
        target. PB rows log strength at entry / max / exit as before.
  10:00 Nothing arms or triggers before 10:00 on any playbook (the session σ is 0.4x its afternoon value at 09:45 [M,
        review]; her "after 10 am"; the stack's P.rzf_from). v5 takes the same open.
  Variant ledger 99 -> 100 (one combined variant, run once).
  Variant ledger 98 -> 99 (one combined variant, run once). Causality re-checked: every read at the close of minute i
  uses minutes <= i (mstate folds forward per minute; pushes are cut by `am`; the micro rows by their own stamps); the
  strength at a target touch is the last 3-min close's. No leak found.
SKIPs: `no` a read said no (regime, vol, flow, a disarm) · `unread` could not check · `v6` its own refusal (in a trade,
14:30, no quote). Fills as replay.py: the next minute's first chain snapshot, buy at ask, sell at bid.

    python v6.py --insample 2026-09-22 2026-11-06     the run check (after 15:40 only; fresh frames, lab cache untouched)
"""
import argparse
import datetime as dt
import json
import math
import os

import replay as D
import v4 as V4
import v5 as V5

V6_FROM = "2026-11-09"
IDXS = ("NIFTY", "SENSEX")
ARM_Z, EXT_Z, CHOP_Z, POKE = 2.0, 3.0, 1.0, 0.25
COIL_N, COIL_OF = 12, 15
LADDER_GO, LADDER_END, LADDER_STEPS = 4, 1, 2        # strength to extend · strength that ends a ride · steps before "ride"
OPEN_AT = "10:00"          # her 7 Nov rule: nothing before 10:00, the bands are not formed (was 09:45)
STRONG_BY = V5.STRONG_BY


def regime(s):
    """mstate row -> ("TREND", d) | ("BALANCE", 0) | (None, 0)."""
    w = str((s or {}).get("word") or "")
    if w.startswith("TREND") and (s or {}).get("dir") in (1, -1):
        return "TREND", s["dir"]
    return ("BALANCE", 0) if w == "RANGE" else (None, 0)


def mirror(per, i):
    """The ATM CE and PE premiums at minute i, each as a z against its own time-weighted mean and sd since 09:20."""
    ce = [p["opt"]["ce"] for p in per[:i + 1] if p.get("opt") and p["t"] >= "09:20" and p["opt"].get("ce") is not None]
    pe = [p["opt"]["pe"] for p in per[:i + 1] if p.get("opt") and p["t"] >= "09:20" and p["opt"].get("pe") is not None]
    o = per[i].get("opt") or {}
    if len(ce) < 10 or len(pe) < 10 or not o:
        return None

    def z(xs, x):
        m = sum(xs) / len(xs)
        s = math.sqrt(sum((v - m) ** 2 for v in xs) / len(xs))
        return round((x - m) / s, 2) if s > 0 else None
    zc, zp = z(ce, o["ce"]), z(pe, o["pe"])
    return {"k": o.get("k"), "z_ce": zc, "z_pe": zp, "sum": round(zc + zp, 2) if None not in (zc, zp) else None,
            "basis": "time-weighted since 09:20; the ATM strike hops with spot"}


def fuel(p, d):
    """Writers on the trapped side covering: the CE front UNWINDING for an up move, the PE front for a down move."""
    return D.front_state(p, "CE" if d == 1 else "PE")[1] == "UNWINDING"


def strength(o, ms, j, d):
    """The five live reads at the 3-min close ending at minute j, for a trade in direction d -> (count WITH, the reads)."""
    per, p = o["per"], o["per"][j]
    s = ms.get(p["t"]) or {}
    r = {}
    vol = s.get("vol")
    r["bands"] = "unread" if vol in (None, "?") else "with" if vol in ("EXPANDING", "NORMAL") else "against"
    st = D.front_state(p, "CE" if d == 1 else "PE")[1]
    r["fuel"] = "unread" if st is None else "with" if st == "UNWINDING" else "against" if st == "BUILDING" else "none"
    m = D.hm2m(p["t"])
    ans = [x for x in o.get("pushes") or () if x.get("am") and x.get("ans") and D.hm2m(x["am"]) <= m and m - 15 < D.hm2m(x["t"]) <= m]
    if ans:
        x = ans[-1]
        broke = x["ans"] in ("TOOT", "PHANS")
        r["push"] = "with" if (x.get("dir") == d) == broke else "against"
    else:
        r["push"] = "none"
    dl = [x.get("delta") for x in per[max(0, j - 2):j + 1]]
    r["flow"] = "unread" if any(v is None for v in dl) else "with" if d * sum(dl) > 0 else "against"
    a3 = next(((sd, tx) for k, sd, tx in (p.get("pieces") or ()) if k == "all3"), (None, ""))
    lean = p.get("lean")
    r["sync"] = ("unread" if a3[0] is None or lean not in (1, -1) or str(a3[1]).startswith("could not check")
                 else "none" if a3[0] not in V5.FLIP else a3[0] if lean == d else V5.FLIP[a3[0]])
    return sum(v == "with" for v in r.values()), r


def run_day(o, P=None, gate=None):
    """One index-day -> (rows, skipped). Causal: a decision at the close of minute i reads minutes <= i, fills at i + 1.
    gate (v7 only; v6 itself passes none): gate(playbook, d, i) -> (why, skip kind) to refuse an entry."""
    P = P or D.P
    idx, day, mins, per = o["idx"], o["day"], o["mins"], o["per"]
    step, lot, dte = o["step"], o["lot"], o["dte"]
    rows, skipped = [], []

    def skip(t, pb, why, kind):
        skipped.append({"idx": idx, "day": day, "t": t, "setup": pb, "why": why, "skip": kind})

    if not o.get("mstate"):
        skip(mins[0] if mins else None, "FD", "could not check — " + (o.get("mstate_note") or "this cache has no market state (built before v4)"), "unread")
        return rows, skipped
    ms = {r["t"]: r for r in o["mstate"]}
    armed, busy, coil, no_band, goosed = None, -1, [], 0, False
    close_m = D.hm2m(P["close_at"]) - 1

    def enter(i, pb, d, stop0, target0, z, z0):
        nonlocal busy
        p, t = per[i], mins[i]
        s = ms.get(t) or {}
        vol = s.get("vol")
        if t >= P["rzf_to"] or i + 1 >= len(mins):
            return skip(t, pb, f"at or after {P['rzf_to']}: no new trade (the stack's last-hour cut-off; her 15:00 flat)", "v6")
        if i <= busy:
            return skip(t, pb, f"in a trade until {mins[busy]}", "v6")
        no = gate and gate(pb, d, i)
        if no:
            return skip(t, pb, *no)
        if p.get("spot") is None:
            return skip(t, pb, "could not check — no spot at this minute", "unread")
        short = pb == "FD" and vol in ("CONTRACTING", "NORMAL")
        if short and dte == 0 and t >= P["expiry_no_new_after"]:
            return skip(t, pb, f"0 DTE after {P['expiry_no_new_after']}: no sold option", "v6")
        sd0 = p["sd"]
        atm = int(round(p["spot"] / step) * step)
        expr, alt_expr = ("sell_itm", "buy") if short else ("buy", "sell_itm")
        k0, opt, _ = D.pick_strike(expr, d, atm, step)
        k, q = D.nearest_quoted(o, mins[i + 1], k0, opt, "bid" if short else "ask", step, P.get("fallback_steps", 0))
        if q is None:
            return skip(t, pb, f"no quote for {k0} {opt} within 3 min (nor within {P.get('fallback_steps', 0)} strikes)", "v6")
        r_fut = d * (p["fc"] - stop0)
        if r_fut <= 0:
            return skip(t, pb, f"stop {stop0:,.0f}f on the wrong side of {p['fc']:,.0f}f", "v6")
        stop, target, why, je = stop0, target0, None, len(mins) - 1
        s0 = strength(o, ms, i, d)[0]
        steps, s_last, s_max, ladder = 0, s0, s0, []
        peak, pull = p["fc"], None                                   # HOLD v2's shape: the stop trails the last pullback
        u0, lock = D.U_of(p), P["be_lock_r"] * r_fut                 # the stack's unit; breakeven only once MFE >= 2R (HOLD v2)
        for j in range(i + 1, len(mins)):
            x = per[j]
            if x["fc"] is None:
                continue
            edge, far = (x["fl"], x["fh"]) if d == 1 else (x["fh"], x["fl"])
            rj, dj = regime(ms.get(x["t"]) or {})
            if (D.hm2m(x["t"]) - 555) % 3 == 2 and j >= i + 3:
                s_last = strength(o, ms, j, d)[0]
                s_max = max(s_max, s_last)
            if far is not None and d * (far - peak) > 0:
                if (steps or pb == "PB") and pull is not None and d * (peak - pull) >= P["trail_min_u"] * u0 and d * (pull - d * POKE * sd0 - stop) > 0:
                    stop = pull - d * POKE * sd0                      # a new extreme while riding: trail behind a real pullback
                peak, pull = far, None
            elif edge is not None:
                pull = edge if pull is None else (min(pull, edge) if d == 1 else max(pull, edge))
            if edge is not None and d * (edge - stop) <= 0:
                why = "STOP" if stop == stop0 else "LOCK (2R)" if stop == p["fc"] else ("TRAIL (ride)" if pb == "PB" else f"TRAIL (ladder step {steps})")
            elif target is not None and far is not None and d * (far - target) >= 0:
                if s_last >= LADDER_GO:
                    steps += 1
                    target = target + d * sd0 if steps < LADDER_STEPS else None
                    ladder.append([x["t"], s_last, f"step {steps}"])
                else:
                    why = ("TARGET VWAP" if pb == "FD" else "TARGET band") + (f" (step {steps})" if steps else "") + f" · strength {s_last} of 5"
            elif steps and pb != "PB" and (D.hm2m(x["t"]) - 555) % 3 == 2 and j >= i + 3 and s_last <= LADDER_END:
                why = f"RIDE ended: strength {s_last} of 5"
            elif pb == "PB" and (D.hm2m(x["t"]) - 555) % 3 == 2 and x.get("vwap") and d * (x["fc"] - x["vwap"]) < 0:
                why = "VWAP lost (a 3-min close through the home)"
            elif pb == "PB" and (D.hm2m(x["t"]) - 555) % 3 == 2 and j >= i + 3 and (rj != "TREND" or dj != d):
                why = f"state left TREND ({(ms.get(x['t']) or {}).get('word')})"
            elif rj == "TREND" and dj == -d:
                why = "REGIME: state turned TREND against"
            elif D.hm2m(x["t"]) >= close_m:
                why = f"TIME {P['close_at']}"
            elif short and dte == 0 and D.hm2m(x["t"]) >= D.hm2m("14:29"):
                why = "0 DTE 14:30 (sold option, expiry unwind)"
            if why:
                je = j
                break
            if d * (peak - p["fc"]) >= lock and d * (p["fc"] - stop) > 0:
                stop = p["fc"]                                        # HOLD v2's lock, from the next minute on
        ext = steps > 0
        why = why or "END OF RECORD"
        jx = je if why == "END OF RECORD" else je + 1
        qx, tail = V4._quote_after(o, jx, k, opt, "ask" if short else "bid")
        if qx is None:
            return skip(t, pb, f"could not check — no exit quote for {k} {opt}", "v6")
        ka0, aopt, ashort = D.pick_strike(alt_expr, d, atm, step)
        ka, qa = D.nearest_quoted(o, mins[i + 1], ka0, aopt, "bid" if ashort else "ask", step, P.get("fallback_steps", 0))
        qb = V4._quote_after(o, jx, ka, aopt, "ask" if ashort else "bid")[0] if qa else None
        c = V5.card(p, d, per, i)
        fam = V5.families(c)
        margin = sum(v == "with" for v in fam.values()) - sum(v == "against" for v in fam.values())
        delta = abs(q["delta"]) if isinstance(q.get("delta"), (int, float)) and q["delta"] else 0.5
        r_prem = delta * r_fut * (P["gamma_x"] if short else 1.0)
        lots = int(max(P["lots_min"], min(P["lots_max"], math.floor(P["risk_rs"] / max(1e-9, r_prem * lot)))))
        pts = (q["px"] - qx["px"]) if short else (qx["px"] - q["px"])
        apts = None if not qb else (qa["px"] - qb["px"]) if ashort else (qb["px"] - qa["px"])
        fx = per[je]["fc"]
        busy = je
        setup = pb + ("+" if margin >= STRONG_BY else "") + (("▲" if d == 1 else "▼") if pb == "FD" else "")
        rows.append({
            "idx": idx, "day": day, "dte": dte, "setup": setup, "pb": pb, "dir": "▲" if d == 1 else "▼",
            "side": "SELL" if short else "BUY", "structure": ("short_" if short else "long_") + ("put" if opt == "PE" else "call"),
            "opt": opt, "strike": k, "expiry": o.get("expiry"), "lots": lots,
            "entry_t": t, "entry_fill_ts": q["ts"], "entry_px": q["px"], "exit_t": mins[je], "exit_fill_ts": qx["ts"],
            "exit_px": qx["px"], "prem_pts": round(pts, 2), "entry_fc": p["fc"], "exit_fc": fx,
            "fut_pts": round((fx - p["fc"]) * d, 1) if fx is not None else None,
            "stop_fut": round(stop0, 1), "stop_last": round(stop, 1), "target_fut": round(target0, 1) if target0 is not None else None, "r_fut": round(r_fut, 1),
            "r_prem": round(r_prem, 2), "R": round(pts / r_prem, 2), "rs": round(pts * lot * lots),
            "exit_why": why + tail, "extended": ext, "steps": steps, "strength0": s0, "strength_max": s_max, "strength_exit": s_last,
            "ladder": ladder, "z0": round(z0, 2), "z": round(z, 2),
            "state": s.get("word"), "vol": vol, "card": c, "families": fam, "margin": margin, "mirror": mirror(per, i),
            "alt": qb and {"side": "SELL" if ashort else "BUY", "opt": aopt, "strike": ka, "prem_pts": round(apts, 2), "rs_lot": round(apts * lot)},
            "reads": {"card": " · ".join(f"{f} {v}" for f, v in fam.items())},
        })
        if k != k0:
            rows[-1]["fallback"] = {"planned": k0, "used": k}

    for i, t in enumerate(mins):
        m = D.hm2m(t)
        if (m - 555) % 3 != 2 or i < 2:
            continue
        bar = per[i - 2:i + 1]
        if [D.hm2m(x["t"]) for x in bar] != [m - 2, m - 1, m] or any(x[k] is None for x in bar for k in ("fc", "fh", "fl")):
            continue
        p = per[i]
        s = ms.get(t) or {}
        reg, dreg = regime(s)
        vol = s.get("vol")
        coil.append(vol == "CONTRACTING")
        if not p.get("vwap") or not p.get("sd"):
            no_band += 1
            continue
        z = (p["fc"] - p["vwap"]) / p["sd"]
        hi, lo = max(x["fh"] for x in bar), min(x["fl"] for x in bar)
        dl = [x.get("delta") for x in bar]
        flow = None if any(v is None for v in dl) else sum(dl)
        if t < OPEN_AT or i <= busy:                                  # in a trade: nothing arms, nothing triggers
            continue
        if armed:
            a = armed
            if a["pb"] == "FD":
                fd = a["d"]
                x_now = hi if fd == -1 else lo
                if fd * (a["ext"] - x_now) > 0:                       # a new extreme: this bar is the reference now (§1b re-arm)
                    a["ext"], a["ref"] = x_now, (lo if fd == -1 else hi)
                if reg == "TREND" and dreg == -fd:
                    skip(t, "FD", f"band walk: state {s.get('word')}, do NOT fade", "no"); armed = None
                elif fd * (p["fc"] - a["ref"]) > 0:                   # her trigger: a close beyond the reference bar's far side
                    armed = None
                    if fd * (p["vwap"] - p["fc"]) <= 0:
                        skip(t, "FD", "the trigger close is past VWAP: no room to the target", "no")
                    elif flow is None:
                        skip(t, "FD", "could not check — the trigger bar's delta is not on the record", "unread")
                    elif fd * flow <= 0:
                        skip(t, "FD", f"trigger without the fade side's aggression (bar delta {flow:+.0f})", "no")
                    else:
                        enter(i, "FD", fd, a["ext"] - fd * POKE * p["sd"], p["vwap"], z, a["z0"])
                continue
            if a["pb"] == "PB":
                d = a["d"]
                a["ext"] = min(a["ext"], lo) if d == 1 else max(a["ext"], hi)
                if reg != "TREND" or dreg != d:
                    skip(t, "PB", f"disarmed: state {s.get('word')}", "no"); armed = None
                elif d * z < 0:
                    skip(t, "PB", "disarmed: a close through VWAP (the home is lost)", "no"); armed = None
                elif d * z >= ARM_Z:
                    skip(t, "PB", f"the resume ran to the {ARM_Z:.0f}σ band (z {z:+.1f}): no room to the target", "no"); armed = None
                elif d * z > CHOP_Z:
                    if flow is None:
                        skip(t, "PB", "could not check — the resume bar's delta is not on the record", "unread")
                    elif d * flow <= 0:
                        skip(t, "PB", f"resume without the trend's aggression (bar delta {flow:+.0f})", "no")
                    else:
                        armed = None
                        enter(i, "PB", d, a["ext"] - d * POKE * p["sd"], None, z, a["z0"])      # her rule: a trend day is ridden, no target
                continue
        coiled = len(coil) > COIL_OF and sum(coil[-COIL_OF - 1:-1]) >= COIL_N
        goosed = goosed and coiled                                        # one goose per coil: it re-arms when the coil breaks
        if coiled and not goosed and abs(z) >= EXT_Z:
            d = 1 if z > 0 else -1
            goosed, armed = True, None
            enter(i, "GG", d, (lo if d == 1 else hi) - d * POKE * p["sd"], p["fc"] + d * p["sd"], z, z)
            continue
        up, dn = hi >= p["vwap"] + ARM_Z * p["sd"], lo <= p["vwap"] - ARM_Z * p["sd"]      # her zone: the bar TOUCHES the band
        if reg == "BALANCE" and (up or dn) and t >= P["rzf_from"]:
            if vol == "EXPANDING":
                skip(t, "FD", "RANGE + EXPANDING: stand aside (spec §5)", "no")
            else:
                fd = -1 if up and not (dn and z < 0) else 1
                armed = {"pb": "FD", "d": fd, "ext": hi if fd == -1 else lo, "ref": lo if fd == -1 else hi, "z0": z}
        elif reg == "TREND" and 0 <= dreg * z <= CHOP_Z:
            armed = {"pb": "PB", "d": dreg, "ext": lo if dreg == 1 else hi, "z0": z}
    if no_band:
        skip(None, "FD", f"could not check — no VWAP / sigma on {no_band} three-minute closes", "unread")
    return rows, skipped


def counts(skipped):
    out = {"no": 0, "unread": 0, "v6": 0}
    for s in skipped:
        out[s["skip"]] = out.get(s["skip"], 0) + 1
    return out


def insample(first, last):
    """The run check over recorded days on fresh frames (the lab's cache/ is never written). Tunes nothing."""
    now = dt.datetime.now()
    if now.weekday() < 5 and "09:15" <= f"{now:%H:%M}" < "15:40":
        raise SystemExit("never in market hours (09:15-15:40): run after the close")
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(here, "review", "out")
    cache = os.path.join(out_dir, "cache")                        # the fresh-frame copies v5.insample makes (git-ignored)
    os.makedirs(cache, exist_ok=True)
    import features          # noqa: E402
    import jarvis            # noqa: E402
    rows, sk, L = [], [], []
    for idx in IDXS:
        for day in (x for x in jarvis.days()[idx] if first <= x <= last):
            p = os.path.join(cache, f"v5_{idx}_{day}.json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    o = json.load(f)
            else:
                o = json.loads(json.dumps(features.extract(idx, day, save=False), default=str))
                with open(p + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(o, f, separators=(",", ":"))
                os.replace(p + ".tmp", p)
            r, s = run_day(o)
            rows, sk = rows + r, sk + s
            print(f"{idx} {day}: {len(r)} trade(s) · skips {counts(s)}", flush=True)
    L += [f"# v6 SIGMA IN-SAMPLE run check {first} -> {last} · run {now:%Y-%m-%d %H:%M} — NOT evidence; no number moves on it", ""]
    for idx in IDXS:
        for name in ("FD▲", "FD▼", "PB", "GG"):
            g = [r for r in rows if r["idx"] == idx and r["setup"].replace("+", "") == name]
            f = [r["fut_pts"] for r in g]
            L.append(f"{idx:7s} {name:4s} n {len(g)} · W {sum(x > 0 for x in f)} / L {sum(x <= 0 for x in f)} · fut {sum(f):+,.0f} pts"
                     f" (without best {sum(f) - max(f, default=0):+,.0f}) · Rs/lot {sum(r['rs'] / r['lots'] for r in g):+,.0f}"
                     f" · extended {sum(r['extended'] for r in g)}" + (" · INCONCLUSIVE (n < 15)" if len(g) < 15 else ""))
    L += ["", f"SKIPs {counts(sk)}"]
    why = {}
    for s in sk:
        k = f"{s['setup']}: " + s["why"].split(":")[0].split("(")[0].strip()[:60]
        why[k] = why.get(k, 0) + 1
    L += [f"  {n:3d} × {k}" for k, n in sorted(why.items(), key=lambda x: -x[1])] + [""]
    for r in rows:
        mr = r["mirror"] or {}
        L.append(f"  {r['idx']} {r['day']} {r['setup']:5s} {r['side']} {'-' if r['side'] == 'SELL' else '+'}{r['opt']}{r['strike']} {r['entry_t']}→{r['exit_t']} "
                 f"fut {r['fut_pts']:+,.0f} · Rs/lot {r['rs'] / r['lots']:+,.0f} (alt {r['alt']['rs_lot'] if r['alt'] else '—'}) · z {r['z0']:+.1f}→{r['z']:+.1f} · "
                 f"{r['state']} · {r['vol']} · mirror {mr.get('sum')} · margin {r['margin']:+d} · {r['exit_why']}")
    with open(os.path.join(out_dir, "v6_insample_rows.jsonl"), "w", encoding="utf-8") as f:     # the Algo tab's seen rows
        f.writelines(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows)
    with open(os.path.join(out_dir, "v6_insample.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n" + "\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--insample", nargs=2, metavar=("FIRST", "LAST"), required=True)
    insample(*ap.parse_args().insample)
