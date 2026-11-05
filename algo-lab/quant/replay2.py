"""replay2.py -- v2: the day-type machine with an EXPRESSION ENGINE, priced risk, and a portfolio layer. Shadow only.

NO ORDER PATH. No network. Reads the demo's causal cache (algo-lab/cache, read-only) and quant/cache/chainx_*.json.
Writes only algo-lab/quant/out/. Rules: DESIGN.md §4 (frozen before the first scored run; see its stamp).

    python replay2.py --day 2026-10-21 --idx NIFTY     one day, one index (rho learned from the earlier folds)
    python replay2.py --all                            25 days x both indices, 5 walk-forward folds -> out/v2_*
    python replay2.py --all --ablate F3                a counted diagnostic variant (see RESULTS.md, variant ledger)

Every decision at minute i reads only per[0..i] and the chain snapshot of minute i (first snapshot, ts i:00-i:10);
every fill is the first snapshot of minute i+1 (buy ask / sell bid, all legs from ONE snapshot, <= 3 min late).
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import random
import statistics
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
QC = os.path.join(HERE, "cache")
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, DEMO)
import replay as D  # noqa: E402  the demo, imported read-only (load, U_of, front_state, the day lists)

DAYS = D.IN_DAYS + D.HOLD_DAYS
FOLDS = [DAYS[i:i + 5] for i in range(0, 25, 5)]
HOLIDAYS = {"2026-10-02", "2026-10-20"}
YEAR_MIN = 375 * 252                      # trading minutes per year (09:15-15:30 x 252)

# ---- frozen v2 parameters (DESIGN.md §4). [I] = inferred, [M] = measured (source named) -------------------------------
V = dict(
    risk_rs=20000.0,          # [I] one bet's planned loss in rupees (the demo's number, so the two compare)
    k_prior=5,                # [I] rho shrinks to 1.0 with 5 pseudo-trades
    vol_bump=1.10,            # [I] IV x1.1 on the adverse move when pricing a short-gamma stop
    risk_cap_x=1.5,           # [I] desk risk cap: mark loss >= 1.5 x planned -> out (not a trading exit)
    day_stop_r=2.0,           # [I] portfolio: realised + open <= -2 bets' risk -> flat for the day
    part=0.10,                # [I] capacity: <= 10 % of the strike's traded lots in the last 5 minutes
    wing=4,                   # [I] spread / fly wing in strike steps
    fly_at="10:30",           # [I] R: the rotation-day fly is sold at the first readable minute >= 10:30
    fly_cap=0.5,              # [I] R: risk cap at 50 % of the fly's max loss
    fly_exit="14:30", fly_exit_0dte="14:00",
    zero_dte_naked_until="11:00",   # [I] 0 DTE: a naked short only before 11:00, a credit spread after
    on_share=None,            # [M] intraday share of daily variance, from 20 Aug-19 Sep only (set in rv_tables)
    # ---- 5 Nov fixes (her word via the review; DESIGN.md §8). Frozen v2 = fallback_steps 0, lots_max None ------------
    fallback_steps=2,         # an unquoted leg -> the whole structure moves to the nearest quoted strikes, <= 2 steps
    lots_min=2, lots_max=5,   # her test size (v2 sized 5-34); with the clamp the day stop counts bets in R, not rupees
    v3_0dte_buy=False,        # v3: B on 0 DTE buys instead of selling? decided on the 28 in-sample days (review §8)
)
ABL = set()                   # --ablate: F1, F2, F3, R, DEDUP, CAP (diagnostics; each one is a counted variant)


def hm2m(s):
    return int(s[:2]) * 60 + int(s[3:5])


# ---- option maths (Black-76 on the parity forward; trading-time T) ---------------------------------------------------
def N(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def n(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def b76(F, K, T, s, cp):
    if T <= 0 or s <= 0:
        return max(0.0, F - K) if cp == "CE" else max(0.0, K - F)
    v = s * math.sqrt(T)
    d1 = (math.log(F / K) + 0.5 * v * v) / v
    d2 = d1 - v
    return F * N(d1) - K * N(d2) if cp == "CE" else K * N(-d2) - F * N(-d1)


def iv_of(px, F, K, T, cp):
    intr = max(0.0, F - K) if cp == "CE" else max(0.0, K - F)
    if px is None or T <= 0 or px <= intr + 1e-6:
        return None
    lo, hi = 0.005, 3.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if b76(F, K, T, mid, cp) > px:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def greeks(F, K, T, s, cp):
    """delta, gamma (per point), theta (points per trading day), vega (points per vol point)."""
    if not s or T <= 0:
        return None
    v = s * math.sqrt(T)
    d1 = (math.log(F / K) + 0.5 * v * v) / v
    dl = N(d1) if cp == "CE" else N(d1) - 1.0
    g = n(d1) / (F * v)
    th = -(F * n(d1) * s) / (2 * math.sqrt(T)) / 252.0
    vg = F * n(d1) * math.sqrt(T) / 100.0
    return {"delta": round(dl, 3), "gamma": round(g, 6), "theta": round(th, 2), "vega": round(vg, 2)}


def tdays_after(day, expiry):
    """Full trading sessions after `day` up to and including `expiry`."""
    d, e, k = dt.date.fromisoformat(day) + dt.timedelta(days=1), dt.date.fromisoformat(expiry), 0
    while d <= e:
        if d.weekday() < 5 and d.isoformat() not in HOLIDAYS:
            k += 1
        d += dt.timedelta(days=1)
    return k


def T_of(day, expiry, t):
    left = max(5, hm2m("15:30") - hm2m(t))
    return (left + (0 if day == expiry else 375 * tdays_after(day, expiry))) / YEAR_MIN


# ---- quotes on the demo cache (q_first rows: [cb, ca, cl, pb, pa, pl, coi, poi, civ, piv, cdelta, pdelta]) ------------
def bidask(q, k, cp):
    row = q["q"].get(str(k)) if q else None
    if not row:
        return None
    b, a = (row[0], row[1]) if cp == "CE" else (row[3], row[4])
    return (b, a) if b and a and b > 0 and a > 0 and a >= b else None


def forward(q, spot, step):
    """Put-call parity forward at the strike nearest spot that has both quotes."""
    for k in sorted((int(x) for x in q["q"]), key=lambda x: abs(x - spot)):
        c, p = bidask(q, k, "CE"), bidask(q, k, "PE")
        if c and p:
            return k + 0.5 * (c[0] + c[1]) - 0.5 * (p[0] + p[1]), k
    return None, None


def atm_iv(q, F, K, T):
    ivs = []
    for cp in ("CE", "PE"):
        ba = bidask(q, K, cp)
        if ba:
            x = iv_of(0.5 * (ba[0] + ba[1]), F, K, T, cp)
            if x:
                ivs.append(x)
    return sum(ivs) / len(ivs) if ivs else None


def snap_at(o, i, ahead=0):
    """The first snapshot of minute i (or up to `ahead` minutes later)."""
    for j in range(i, min(len(o["mins"]), i + ahead + 1)):
        q = o["q_first"].get(o["mins"][j])
        if q and q.get("q"):
            return j, q
    return None, None


def price_legs(q, legs, opening):
    """legs [(k, cp, sign)]: sign +1 long, -1 short. Opening: buy ask / sell bid; closing: the reverse. -> per-leg px."""
    px = []
    for k, cp, sg in legs:
        ba = bidask(q, k, cp)
        if ba is None:
            return None
        b, a = ba
        px.append(a if (sg > 0) == opening else b)
    return px


def shift_legs(q, legs, step, steps):
    """The planned legs if ONE snapshot quotes them all, else the whole structure moved to the nearest strikes that it
    does quote: 1 step, then 2, OTM of the first leg first (a spread keeps its width). -> (legs, px, shift_pts)."""
    px = price_legs(q, legs, opening=True)
    otm = 1 if legs[0][1] == "CE" else -1
    for j in range(1, steps + 1):
        if px is not None:
            break
        for sh in (otm * j * step, -otm * j * step):
            moved = [(k + sh, cp, sg) for k, cp, sg in legs]
            px = price_legs(q, moved, opening=True)
            if px is not None:
                return moved, px, sh
    return legs, px, 0


def clamp_lots(lots):
    """Her test size: 2-5 lots (5 Nov). lots_max None = the frozen v2 (1 lot up, no ceiling)."""
    return lots if not V["lots_max"] else max(V["lots_min"], min(V["lots_max"], lots))


def v3_choice(setup, dte):
    """v3's fixed expression (review 5 Nov §8, in-sample): BUY the first-hour ride, SELL the afternoon leg (C always sells)."""
    return "BUY" if setup == "A" or (setup == "B" and dte == 0 and V["v3_0dte_buy"]) else "SELL"


def net(legs, px):
    return sum(sg * p for (k, cp, sg), p in zip(legs, px))   # cash: + paid, - received


# ---- realised vol (causal) ---------------------------------------------------------------------------------------------
_RV = {}


def rv_tables():
    """Prior-day 1-min RV of spot per (idx, day) from the raw chain (chainx), and the intraday variance share measured
    ONLY on 20 Aug - 19 Sep (before the first replay day): (mean intraday 1-min var) / (close-to-close var incl. overnight)."""
    if _RV:
        return _RV
    import glob
    for idx in ("NIFTY", "SENSEX"):
        rows = []
        for p in sorted(glob.glob(os.path.join(QC, f"chainx_{idx}_*.json"))):
            with open(p, encoding="utf-8") as f:
                x = json.load(f)
            ms = sorted(m for m in x["spot"] if "09:20" <= m <= "15:29")
            if len(ms) < 200:
                continue
            ms = ms[::5]                                                  # 5-min sampling: 1-min index returns run ~10 % hot (noise)
            r = [math.log(x["spot"][b] / x["spot"][a]) for a, b in zip(ms, ms[1:]) if x["spot"][a] and x["spot"][b]]
            var_day = sum(v * v for v in r)                              # intraday variance, 09:20-15:29
            close = x["spot"][max(m for m in x["spot"] if m <= "15:30")]
            rows.append((x["day"], var_day, close, len(r)))
        _RV[idx] = rows
    # the intraday share, from days before the first replay day only (a structural constant, causal for every fold)
    shares = []
    for idx in ("NIFTY", "SENSEX"):
        pre = [r for r in _RV[idx] if r[0] < DAYS[0]]
        pairs = [(a, b) for a, b in zip(pre, pre[1:]) if tdays_after(a[0], b[0]) == 1]   # adjacent sessions only
        if pairs:
            shares.append(statistics.mean(b[1] for a, b in pairs) / statistics.mean(math.log(b[2] / a[2]) ** 2 for a, b in pairs))
    V["on_share_measured"] = round(statistics.mean(shares), 3) if shares else None
    V["on_share"] = 1.0       # [I] frozen: 11 adjacent pairs measured 0.95 (NIFTY) / 1.28 (SENSEX) at 5 min, too noisy to use
    return _RV


def rv_prior(idx, day):
    """Annualised 1-min RV of the last full recorded day before `day`."""
    prev = [r for r in rv_tables()[idx] if r[0] < day]
    if not prev:
        return None
    d, var_day, _, nret = prev[-1]
    return math.sqrt(var_day / nret * YEAR_MIN / 5)


def rv_blend(o, i, prior):
    sp = [p["spot"] for p in o["per"][:i + 1] if p["t"] >= "09:20" and p.get("spot")][::5]     # 5-min sampling
    r = [math.log(b / a) for a, b in zip(sp, sp[1:])]
    if len(r) < 6:                                              # < 30 min of today: the prior alone (no self-rank)
        return prior
    intra = sum(x * x for x in r) / len(r) * YEAR_MIN / 5
    if prior is None:
        return math.sqrt(intra)
    return math.sqrt((len(r) * intra + 12 * prior * prior) / (len(r) + 12))   # prior = one hour of 5-min returns


# ---- capacity ----------------------------------------------------------------------------------------------------------
_CX = {}


def cap_lots(idx, day, t, legs, lot):
    """Lots tradable at V['part'] of the strike's traded volume over the 5 minutes before t (min over legs)."""
    key = (idx, day)
    if key not in _CX:
        p = os.path.join(QC, f"chainx_{idx}_{day}.json")
        _CX[key] = json.load(open(p, encoding="utf-8"))["vol"] if os.path.exists(p) else {}
    vol = _CX[key]
    ms = sorted(m for m in vol if m <= t)
    if len(ms) < 6:
        return None
    a, b = vol[ms[-6]], vol[ms[-1]]
    out = []
    for k, cp, sg in legs:
        j = 0 if cp == "CE" else 1
        va, vb = (a.get(str(k)) or [None, None])[j], (b.get(str(k)) or [None, None])[j]
        if va is None or vb is None:
            return None
        out.append(max(0.0, vb - va) / lot * V["part"])
    return int(min(out))


# ---- the expression engine ---------------------------------------------------------------------------------------------
def expression(o, i, setup, d, rhod, prior_rv):
    """-> (choice BUY|SELL, facts dict). Facts are counted, never weighted: buyer votes vs seller votes, tie = SELL."""
    rho, rho_n = rhod.get(setup, 1.0), rhod.get(setup + "_n", 0)
    p = o["per"][i]
    _, q = snap_at(o, i, 0)
    facts = {"rho": None, "rv": None, "iv": None, "F1": None, "F2": None, "F3": None}
    if q is None:
        return None, dict(facts, why="no chain snapshot at the decision minute")
    F, K = forward(q, p["spot"], o["step"])
    if F is None:
        return None, dict(facts, why="no parity forward")
    T = T_of(o["day"], o["expiry"], p["t"])
    iv = atm_iv(q, F, K, T)
    rv = rv_blend(o, i, prior_rv)
    s_on = math.sqrt(V["on_share"])
    facts.update(rho=round(rho, 2), rv=round(rv, 4) if rv else None, iv=round(iv, 4) if iv else None, F=round(F, 1), K=K)
    votes = []
    facts["rho_n"] = rho_n
    if "F1" not in ABL and rho_n > 0:                            # no past trade of this setup -> F1 abstains
        facts["F1"] = "BUY" if rho > 1.0 else "SELL"
        votes.append(facts["F1"])
    if "F2" not in ABL and iv and rv:
        facts["F2"] = "BUY" if rv >= iv * s_on else "SELL"
        votes.append(facts["F2"])
    if "F3" not in ABL:
        m = hm2m(p["t"])
        if o["dte"] == 0 or m >= hm2m("13:00"):
            facts["F3"] = "SELL"
        elif m <= hm2m("11:00"):
            facts["F3"] = "BUY"
        if facts["F3"]:
            votes.append(facts["F3"])
    b, s = votes.count("BUY"), votes.count("SELL")
    facts["count"] = f"BUY {b} · SELL {s}"
    return ("BUY" if b > s else "SELL"), facts


def structure(choice, setup, d, atm, step, dte, t, front_k=None):
    """-> (name, legs). legs [(k, cp, sign)]."""
    w = V["wing"] * step
    if setup == "R":
        return "iron_fly", [(atm, "CE", -1), (atm, "PE", -1), (atm + w, "CE", 1), (atm - w, "PE", 1)]
    if setup == "C":
        side = "CE" if d == -1 else "PE"
        k = front_k or atm
        if dte == 0 and hm2m(t) >= hm2m(V["zero_dte_naked_until"]):
            return "credit_spread", [(k, side, -1), (k + w if side == "CE" else k - w, side, 1)]
        return "short_" + ("call" if side == "CE" else "put"), [(k, side, -1)]
    if choice == "BUY":
        side = "CE" if d == 1 else "PE"
        return "long_" + ("call" if side == "CE" else "put"), [(atm, side, 1)]
    side = "PE" if d == 1 else "CE"
    k = atm + step if d == 1 else atm - step                     # one step ITM, the other side (the demo's sale)
    if dte == 0 and hm2m(t) >= hm2m(V["zero_dte_naked_until"]):
        return "credit_spread", [(k, side, -1), (k - w if side == "PE" else k + w, side, 1)]
    return "short_" + ("put" if side == "PE" else "call"), [(k, side, -1)]


def plan_risk(legs, px, F, fc, stop_fut, T, q, short_gamma):
    """Points per lot lost if the underlying stop fires now: each leg repriced at the stop (its own entry IV, x vol_bump
    when the structure is short gamma) + the exit spread. Capped at the structure's max loss when it has one."""
    Fs = F + (stop_fut - fc)
    val_stop, spr = 0.0, 0.0
    for (k, cp, sg), p0 in zip(legs, px):
        ba = bidask(q, k, cp)
        mid = 0.5 * (ba[0] + ba[1]) if ba else p0
        s = iv_of(mid, F, k, T, cp) or 0.15
        s *= V["vol_bump"] if short_gamma else 1.0
        val_stop += sg * b76(Fs, k, T, s, cp)
        spr += (ba[1] - ba[0]) if ba else 0.0
    debit = net(legs, px)
    loss = debit - val_stop + spr
    return max(loss, 0.5), max_loss(legs, px)


def max_loss(legs, px):
    debit = net(legs, px)
    shorts = [l for l in legs if l[2] < 0]
    longs = [l for l in legs if l[2] > 0]
    if not shorts:
        return debit                                             # long premium: the debit
    if all(any(lo[1] == sh[1] for lo in longs) for sh in shorts):  # every short has a same-side wing
        width = max(abs(sh[0] - lo[0]) for sh in shorts for lo in longs if lo[1] == sh[1])
        return width + debit                                     # debit is negative for a credit
    return None                                                  # naked short: unbounded


# ---- one day, both indices, minute by minute ---------------------------------------------------------------------------
class Book:
    def __init__(self, idx, o, rho):
        self.idx, self.o, self.rho = idx, o, rho
        self.pos = None
        self.fht_done = self.afl_done = self.fly_done = False
        self.fht_fired = False
        self.first_trend_i = None
        self.last_rzf_m = -999
        self.prior_rv = rv_prior(idx, o["day"])


def run_pair(day, objs, rho, abl=frozenset(), line="v2"):
    """objs {idx: cache dict}. Returns (rows, skipped). line "v3": v3_choice() instead of the vote, no fly (R)."""
    global ABL
    ABL = set(abl)
    books = {idx: Book(idx, o, rho) for idx, o in objs.items()}
    rows, skipped = [], []
    day_pnl_closed = 0.0
    day_r_closed = 0.0                                           # the day stop in bets (R) when lots are clamped
    day_halt = False
    labels = sorted(set(m for o in objs.values() for m in o["mins"]))
    pos_i = {idx: {m: i for i, m in enumerate(o["mins"])} for idx, o in objs.items()}

    def mark(bk, i):
        """Liquidation value now (closing prices on minute i's snapshot), points per lot; None if unpriced."""
        _, q = snap_at(bk.o, i, 0)
        px = price_legs(q, bk.pos["legs"], opening=False) if q else None
        return None if px is None else net(bk.pos["legs"], px) - bk.pos["debit"]

    def open_risk_rs():
        tot = 0.0
        for bk in books.values():
            if bk.pos and bk.pos.get("last_mark") is not None:
                tot += bk.pos["last_mark"] * bk.o["lot"] * bk.pos["lots"]
        return tot

    def day_stopped():
        """Realised + open <= -2 bets. Frozen: in rupees against 2 x Rs 20,000. Clamped lots: in R (each bet's own risk)."""
        if not V["lots_max"]:
            return (day_pnl_closed + open_risk_rs()) <= -V["day_stop_r"] * V["risk_rs"]
        open_r = sum(bk.pos["last_mark"] * bk.o["lot"] * bk.pos["lots"] / bk.pos["risk_rs"] for bk in books.values()
                     if bk.pos and bk.pos.get("last_mark") is not None and bk.pos["risk_rs"])
        return day_r_closed + open_r <= -V["day_stop_r"]

    def close(bk, i, why):
        nonlocal day_pnl_closed, day_r_closed
        o, P = bk.o, bk.pos
        j, q = snap_at(o, i + 1, 3)
        px = price_legs(q, P["legs"], opening=False) if q else None
        if px is None:
            if i + 1 < len(o["mins"]) - 1:
                return False
            for jj in range(len(o["mins"]) - 1, -1, -1):           # end of record: last seen quote
                _, q = snap_at(o, jj, 0)
                px = price_legs(q, P["legs"], opening=False) if q else None
                if px:
                    j, why = jj, why + " · last seen quote"
                    break
            if px is None:
                return False
        pts = net(P["legs"], px) - P["debit"]
        p = o["per"][min(i, len(o["per"]) - 1)]
        fut_pts = (p["fc"] - P["entry_fc"]) * P["dir"] if (p["fc"] is not None and P["dir"]) else (
            (p["fc"] - P["entry_fc"]) if p["fc"] is not None else None)
        rs = pts * o["lot"] * P["lots"]
        day_pnl_closed += rs
        day_r_closed += rs / P["risk_rs"] if P["risk_rs"] else 0.0
        held = hm2m(o["mins"][i]) - hm2m(P["entry_t"])
        r = {
            "idx": bk.idx, "day": o["day"], "fold": next((k + 1 for k, f in enumerate(FOLDS) if o["day"] in f), None),
            "dte": o["dte"], "tdte": tdays_after(o["day"], o["expiry"]) if o["day"] != o["expiry"] else 0,
            "roll": o["day"] in D.ROLL_DAYS, "setup": P["setup"], "dir": {1: "▲", -1: "▼", 0: "◆"}[P["dir"]],
            "side": "BUY" if P["debit"] > 0 else "SELL", "structure": P["name"], "expiry": o["expiry"],
            "legs": [{"k": k, "cp": cp, "qty": sg, "entry": e, "exit": x} for (k, cp, sg), e, x in zip(P["legs"], P["px"], px)],
            "entry_t": P["entry_t"], "entry_fill": P["fill_ts"], "exit_t": o["mins"][i], "exit_fill": q["ts"] if q else None,
            "debit_pts": round(P["debit"], 2), "prem_pts": round(pts, 2), "fut_pts": round(fut_pts, 1) if fut_pts is not None else None,
            "entry_fc": P["entry_fc"], "exit_fc": p["fc"], "stop_fut": P["stop_fut"],
            "risk_pts": round(P["risk_pts"], 2), "max_loss_pts": P["max_loss"], "lots": P["lots"], "lot": o["lot"],
            "cap_lots": P["cap_lots"], "rs": round(rs), "rs_per_lot": round(pts * o["lot"]),
            "R": round(rs / P["risk_rs"], 2), "risk_rs": round(P["risk_rs"]), "alloc": P["alloc"],
            "mfe_pts": P["mfe"], "mae_pts": P["mae"], "held_min": held,
            "move_ratio": round(abs(fut_pts) / P["m_impl_per_rt"] / math.sqrt(max(held, 1)), 2) if (
                fut_pts is not None and P.get("m_impl_per_rt")) else None,
            "exit_why": why, "greeks": P["greeks"], "expr": P["expr"], "reads": P["reads"], "flags": P["flags"],
        }
        if P.get("planned") and P["planned"] != P["legs"]:          # the strikes that traded, not the planned (5 Nov fix)
            r["fallback"] = {"planned": [k for k, _, _ in P["planned"]], "used": [k for k, _, _ in P["legs"]]}
        rows.append(r)
        bk.pos = None
        return True

    def open_(bk, i, setup, d, name, legs, stop_fut, reads, expr, alloc, fly=False):
        o = bk.o
        p = o["per"][i]
        j, q = snap_at(o, i + 1, 3)
        planned = legs
        legs, px, _ = shift_legs(q, legs, o["step"], V["fallback_steps"]) if q else (legs, None, 0)
        if px is None:
            skipped.append({"idx": bk.idx, "day": o["day"], "t": p["t"], "setup": setup, "why": f"not filled: {name} legs unquoted"
                            + (f" (nor within {V['fallback_steps']} strikes)" if V["fallback_steps"] else "")})
            return
        debit = net(legs, px)
        _, q0 = snap_at(o, i, 0)
        F, K = forward(q, p["spot"], o["step"])
        if F is None:
            skipped.append({"idx": bk.idx, "day": o["day"], "t": p["t"], "setup": setup, "why": "no parity forward at fill"})
            return
        T = T_of(o["day"], o["expiry"], o["mins"][j])
        short_gamma = sum(sg for _, _, sg in legs) < 0 or name == "iron_fly"
        ml = max_loss(legs, px)
        if fly:
            risk_pts = V["fly_cap"] * ml
        else:
            risk_pts, _ = plan_risk(legs, px, F, p["fc"], stop_fut, T, q, short_gamma)
            if ml is not None:
                risk_pts = min(risk_pts, ml)
        risk_rs_bet = V["risk_rs"] * alloc
        lots = clamp_lots(max(1, int(risk_rs_bet // (risk_pts * o["lot"]))))
        cap = cap_lots(bk.idx, o["day"], o["mins"][j], legs, o["lot"])
        if cap is not None and cap >= 1:
            lots = min(lots, cap)                                # never more than 10 % of what the strike traded
        flags = [f for f, ok in (("roll", o["day"] in D.ROLL_DAYS), ("0dte", o["dte"] == 0),
                                 ("late_start", (o.get("live_from") or "09:15") > "09:17"), ("partial_day", o["N"] < 300),
                                 ("over_risk_1lot", risk_pts * o["lot"] > risk_rs_bet),
                                 ("thin_capacity", cap is not None and cap < lots)) if ok]
        gk = []
        for (k, cp, sg), pp in zip(legs, px):
            ba = bidask(q, k, cp)
            s = iv_of(0.5 * (ba[0] + ba[1]), F, k, T, cp) if ba else None
            g = greeks(F, k, T, s, cp) if s else None
            gk.append(dict(g or {}, k=k, cp=cp, qty=sg, iv=round(s, 4) if s else None))
        net_g = {x: round(sum((g.get(x) or 0) * g["qty"] for g in gk), 4) for x in ("delta", "gamma", "theta", "vega")}
        ivA = atm_iv(q, F, K, T)
        bk.pos = dict(setup=setup, dir=d, name=name, legs=legs, planned=planned, px=px, debit=debit, entry_t=p["t"], fill_ts=q["ts"],
                      entry_fc=p["fc"], stop_fut=round(stop_fut, 1) if stop_fut is not None else None, risk_pts=risk_pts,
                      max_loss=round(ml, 2) if ml is not None else None, lots=lots, cap_lots=cap,
                      risk_rs=risk_pts * o["lot"] * lots, alloc=alloc, mfe=0.0, mae=0.0, last_mark=0.0,
                      greeks={"legs": gk, "net_per_lot": net_g, "T_days": round(T * 252, 2), "F": round(F, 1)},
                      expr=expr, reads=reads, flags=flags, family=(setup if setup in ("R",) else ("AB" if setup in "AB" else "C")) + str(d),
                      m_impl_per_rt=(F * ivA * math.sqrt(V["on_share"]) * math.sqrt(1.0 / YEAR_MIN) * math.sqrt(2 / math.pi)) if ivA else None)

    def same_bet(bk, family):
        if "DEDUP" in ABL:
            return None
        for other in books.values():
            if other is not bk and other.pos and other.pos["family"] == family:
                return other.idx
        return None

    for t in labels:
        m = hm2m(t)
        # ---- portfolio day stop ------------------------------------------------------------------------------------
        if not day_halt and day_stopped():
            day_halt = True
            for bk in books.values():
                if bk.pos and t in pos_i[bk.idx]:
                    close(bk, pos_i[bk.idx][t], "DAY STOP (portfolio −2 bets)")
        for idx in sorted(books):
            bk = books[idx]
            o = bk.o
            if t not in pos_i[idx]:
                continue
            i = pos_i[idx][t]
            p = o["per"][i]
            blind = p["fc"] is None
            N_ = len(o["mins"])
            # ---- manage ----------------------------------------------------------------------------------------------
            if bk.pos is not None and not blind:
                P = bk.pos
                d = P["dir"]
                if d and p["fh"] is not None and p["fl"] is not None:
                    P["mfe"] = round(max(P["mfe"], ((p["fh"] if d == 1 else p["fl"]) - P["entry_fc"]) * d), 1)
                    P["mae"] = round(min(P["mae"], ((p["fl"] if d == 1 else p["fh"]) - P["entry_fc"]) * d), 1)
                mk = mark(bk, i)
                if mk is not None:
                    P["last_mark"] = mk
                why = None
                x = (p["fl"] if d == 1 else p["fh"]) if d else None
                if P["setup"] == "R":
                    u3 = p["vwap"] + 3 * p["sd"] if p.get("vwap") and p.get("sd") else None
                    d3 = p["vwap"] - 3 * p["sd"] if p.get("vwap") and p.get("sd") else None
                    leg = p.get("leg") or {}
                    if mk is not None and "CAP" not in ABL and mk <= -P["risk_pts"]:
                        why = "RISK CAP (fly at 50 % of max loss)"
                    elif u3 and p["fh"] is not None and p["fh"] >= u3:
                        why = "ZONE u3 touched (outer wall)"
                    elif d3 and p["fl"] is not None and p["fl"] <= d3:
                        why = "ZONE d3 touched (outer wall)"
                    elif leg.get("quality") == "TREND":
                        why = "TREND leg (rotation gear broke)"
                    elif m >= hm2m(V["fly_exit_0dte"] if o["dte"] == 0 else V["fly_exit"]) - 1:
                        why = "TIME (fly)"
                else:
                    if x is not None and (x - P["stop_fut"]) * d <= 0:
                        why = "STOP (PALAT line)" if P["setup"] in "AB" else "STOP (0.5U beyond the touch)"
                    elif mk is not None and "CAP" not in ABL and mk * o["lot"] * P["lots"] <= -V["risk_cap_x"] * P["risk_rs"]:
                        why = "RISK CAP (mark ≤ −1.5 × planned)"
                    elif P["setup"] == "C" and P["reads"].get("target") is not None and x is not None and (x - P["reads"]["target"]) * d >= 0:
                        why = "TARGET VWAP"
                    elif P["setup"] in "AB" and p.get("lean") not in (None, 0) and p.get("lean") != d and (p.get("leg") or {}).get("quality") == "TREND":
                        why = "PALAT (opposite TREND leg)"
                    elif m >= hm2m("15:00") - 1:
                        why = "TIME 15:00"
                    elif o["dte"] == 0 and P["debit"] < 0 and m >= hm2m("14:29"):
                        why = "0 DTE 14:30 (short premium)"
                if why:
                    close(bk, i, why)
            if blind or day_halt:
                continue
            if m >= hm2m("15:00") or i + 1 >= N_ or (o["dte"] == 0 and m >= hm2m("14:00")):
                continue
            leg = p.get("leg") or {}
            if leg.get("quality") == "TREND" and bk.first_trend_i is None:
                bk.first_trend_i = i
            fc, spot = p["fc"], p["spot"]
            if fc is None or spot is None:
                continue
            step = o["step"]
            atm = int(round(spot / step) * step)
            U = D.U_of(p)
            base_reads = {"t": t, "leg": leg or None, "lean": p.get("lean"), "flips": p.get("flips"), "W": p.get("W"),
                          "A": p.get("A"), "writers": p.get("wst"), "sides": (p.get("sides") or {}).get("word"),
                          "speed": [p.get("spw"), p.get("spd")], "lam_x": p.get("lam_x"), "dsrc": p.get("dsrc"),
                          "z": round((fc - p["vwap"]) / p["sd"], 2) if p.get("vwap") and p.get("sd") else None,
                          "spot": spot, "fut": fc, "vwap": p.get("vwap"), "sd": p.get("sd")}

            def directional(setup):
                d = leg["dir"]
                stop = leg["extreme"] - d * max(1.0 * U, 0.5 * (leg.get("pts") or 0))
                if (fc - stop) * d <= 0:
                    skipped.append({"idx": idx, "day": o["day"], "t": t, "setup": setup, "why": "stop on the wrong side"})
                    return
                fam = "AB" + str(d)
                other = same_bet(bk, fam)
                if other:
                    skipped.append({"idx": idx, "day": o["day"], "t": t, "setup": setup, "why": f"same bet already on {other} (one market, one bet)"})
                    return
                if line == "v3":
                    choice = v3_choice(setup, o["dte"])
                    facts = {"choice": choice, "count": f"v3 fixed: {choice} {setup}", "why": "v3: buy A, sell B (review 5 Nov)"}
                else:
                    choice, facts = expression(o, i, setup, d, bk.rho, bk.prior_rv)
                if choice is None:
                    skipped.append({"idx": idx, "day": o["day"], "t": t, "setup": setup, "why": "expression: " + facts.get("why", "?")})
                    return
                name, legs = structure(choice, setup, d, atm, step, o["dte"], t)
                if bk.pos is not None and bk.pos["setup"] == "R":
                    close(bk, i, f"fresh {setup} leg: fly closed first")
                    if bk.pos is not None:
                        return
                open_(bk, i, setup, d, name, legs, stop, dict(base_reads), dict(facts, choice=choice), 1.0)

            # ---- A: first-hour TREND (the demo's trigger, no flips filter) -------------------------------------------
            if not bk.fht_done and hm2m("09:27") <= m <= hm2m("09:59") and leg.get("quality") == "TREND" and bk.first_trend_i == i:
                bk.fht_done = bk.fht_fired = True
                if bk.pos is None:
                    directional("A")
                continue
            # ---- B: fresh afternoon leg (the demo's trigger, SENSEX cap x3.2) ----------------------------------------
            prev_q = (o["per"][i - 1].get("leg") or {}).get("quality") if i else None
            young_max = 120 * (3.2 if idx == "SENSEX" else 1)
            if (bk.pos is None or bk.pos["setup"] == "R") and not bk.afl_done and hm2m("11:00") <= m <= hm2m("14:30") \
                    and leg.get("quality") == "TREND" and prev_q != "TREND" and (leg.get("pts") or 0) <= young_max:
                d = leg["dir"]
                fast_with = p.get("spw") == "FAST" and p.get("spd") == d
                against = [x for x in o["pushes"] if x.get("dir") == -d and m - 15 < hm2m(x["t"]) <= m]
                sq = (p.get("sides") or {}).get("word") == "SQUEEZE"
                paused = p.get("wst") == "PAUSED"
                if fast_with and not against and not sq and not paused:
                    bk.afl_done = True
                    directional("B")
                    continue
                skipped.append({"idx": idx, "day": o["day"], "t": t, "setup": "B", "why": "afl gate"})
            if bk.pos is not None:
                continue
            # ---- C: §1d-gated zone fade (the demo's trigger), only on a day without A ---------------------------------
            if hm2m("10:00") <= m <= hm2m("14:30") and not bk.fht_fired and m - bk.last_rzf_m >= 60 and i:
                pv = o["per"][i - 1]
                trig = None
                if p.get("vwap") and p.get("sd") and pv.get("vwap") and pv.get("sd") and p["fh"] is not None and p["fl"] is not None:
                    if p["fh"] >= p["vwap"] + 2 * p["sd"] and (pv["fh"] is None or pv["fh"] < pv["vwap"] + 2 * pv["sd"]):
                        trig = -1
                    if p["fl"] <= p["vwap"] - 2 * p["sd"] and (pv["fl"] is None or pv["fl"] > pv["vwap"] - 2 * pv["sd"]):
                        trig = 1
                if trig is not None:
                    fd = trig
                    if leg.get("quality") == "TREND" and leg.get("dir") == -fd and (p.get("flips") or 0) == 0:
                        pass
                    else:
                        fk, fstate = D.front_state(p, "CE" if fd == -1 else "PE")
                        if fstate == "BUILDING":
                            other = same_bet(bk, "C" + str(fd))
                            if other:
                                skipped.append({"idx": idx, "day": o["day"], "t": t, "setup": "C", "why": f"same bet already on {other}"})
                            else:
                                bk.last_rzf_m = m
                                win = [x for x in o["per"][max(0, i - 2):i + 1]]
                                ext = max(x["fh"] for x in win if x["fh"] is not None) if fd == -1 else min(x["fl"] for x in win if x["fl"] is not None)
                                stop = ext - fd * 0.5 * U
                                k = int(fk) if fk is not None and 0 < (fk - spot) * (-fd) <= 2 * step else atm
                                name, legs = structure("SELL", "C", fd, atm, step, o["dte"], t, front_k=k)
                                rd = dict(base_reads, target=p.get("vwap"), front=[fk, fstate])
                                open_(bk, i, "C", fd, name, legs, stop, rd, {"choice": "SELL", "why": "C sells the defended side"}, 1.0)
                                continue
            # ---- R: the rotation-day iron fly (new; DESIGN.md §4.4) -----------------------------------------------------
            if line != "v3" and "R" not in ABL and not bk.fly_done and not bk.fht_fired and m >= hm2m(V["fly_at"]) and m <= hm2m("13:00") \
                    and (o.get("live_from") or "09:15") <= "09:20" and leg.get("quality") != "TREND":
                bk.fly_done = True
                _, q = snap_at(o, i, 0)
                F, K = forward(q, spot, step) if q else (None, None)
                T = T_of(o["day"], o["expiry"], t)
                iv = atm_iv(q, F, K, T) if F else None
                rv = rv_blend(o, i, bk.prior_rv)
                s_on = math.sqrt(V["on_share"])
                facts = {"iv": round(iv, 4) if iv else None, "rv": round(rv, 4) if rv else None, "gate": "IV×√share ≥ RV"}
                if not (iv and rv and iv * s_on >= rv):
                    skipped.append({"idx": idx, "day": o["day"], "t": t, "setup": "R", "why": f"fly gate: premium not rich (iv {facts['iv']} rv {facts['rv']})"})
                    continue
                other = same_bet(bk, "R0")
                if other:
                    skipped.append({"idx": idx, "day": o["day"], "t": t, "setup": "R", "why": f"same bet already on {other}"})
                    continue
                name, legs = structure("SELL", "R", 0, atm, step, o["dte"], t)
                open_(bk, i, "R", 0, name, legs, None, dict(base_reads), dict(facts, choice="SELL"), 1.0, fly=True)
    for bk in books.values():
        if bk.pos is not None:
            close(bk, len(bk.o["mins"]) - 1, "END OF RECORD")
    return rows, skipped


# ---- walk-forward ------------------------------------------------------------------------------------------------------
def learn_rho(train_rows):
    """rho per directional setup = shrunk mean of realised |move| / implied move over each past trade's own hold."""
    out = {}
    for s in ("A", "B"):
        xs = [r["move_ratio"] for r in train_rows if r["setup"] == s and r["move_ratio"] is not None]
        out[s] = round((sum(xs) + V["k_prior"] * 1.0) / (len(xs) + V["k_prior"]), 3)
        out[s + "_n"] = len(xs)
    return out


def run_all(idxs=("NIFTY", "SENSEX"), abl=frozenset(), upto_day=None):
    rv_tables()
    rows, skipped, rhos = [], [], []
    for k, fold in enumerate(FOLDS):
        rho = learn_rho(rows)                                    # only folds < k
        rhos.append(dict(rho, fold=k + 1))
        for day in fold:
            objs = {idx: D.load(idx, day) for idx in idxs}
            objs = {i_: o for i_, o in objs.items() if o}
            r, s = run_pair(day, objs, rho, abl)
            rows += r
            skipped += s
            if upto_day and day == upto_day:
                return rows, skipped, rhos
    return rows, skipped, rhos


# ---- stats -------------------------------------------------------------------------------------------------------------
def cell(rs, key="R"):
    xs = [r[key] for r in rs if r.get(key) is not None]
    if not xs:
        return {"n": 0}
    best = max(xs)
    return {"n": len(xs), "W": sum(1 for x in xs if x > 0), "L": sum(1 for x in xs if x <= 0), "sum": round(sum(xs), 2),
            "mean": round(sum(xs) / len(xs), 3), "wo_best": round(sum(xs) - best, 2),
            "verdict": "INCONCLUSIVE (n<15)" if len(xs) < 15 else "n>=15"}


def boot_days(rs, key="R", B=10000, seed=7):
    """Day-block bootstrap of the total: resample DAYS with replacement (trades on one day share the market)."""
    by = defaultdict(float)
    for r in rs:
        by[r["day"]] += r[key] or 0.0
    days = sorted(set(DAYS))
    vals = [by.get(d, 0.0) for d in days]
    rnd = random.Random(seed)
    tots = sorted(sum(rnd.choice(vals) for _ in vals) for _ in range(B))
    return {"total": round(sum(vals), 2), "lo95": round(tots[int(0.025 * B)], 2), "hi95": round(tots[int(0.975 * B)], 2),
            "p_le0": round(sum(1 for x in tots if x <= 0) / B, 4), "days": len(vals),
            "t_day": round(statistics.mean(vals) / (statistics.stdev(vals) / math.sqrt(len(vals))), 2) if statistics.stdev(vals) else None}


def summarize(rows, title, key="R"):
    lines = [f"\n== {title}: {len(rows)} trades · unit {key}"]
    groups = [("all", lambda r: "all"), ("fold", lambda r: f"F{r['fold']}"), ("idx", lambda r: r["idx"]),
              ("side", lambda r: r["side"]), ("structure", lambda r: r["structure"]), ("setup", lambda r: r["setup"]),
              ("dte", lambda r: "0DTE" if r["dte"] == 0 else ("1-2" if r["tdte"] <= 2 else "3+")),
              ("setup·side", lambda r: f"{r['setup']}·{r['side']}")]
    for name, f in groups:
        g = defaultdict(list)
        for r in rows:
            g[f(r)].append(r)
        for k in sorted(g):
            c = cell(g[k], key)
            lines.append(f"  {name:10s} {k:16s} n {c['n']:3d}  W/L {c.get('W')}/{c.get('L')}  sum {c.get('sum')}  mean {c.get('mean')}  wo_best {c.get('wo_best')}  {c.get('verdict')}")
    return "\n".join(lines)


def day_print(rows, skipped, day, idx):
    rs = [r for r in rows if r["day"] == day and (idx is None or r["idx"] == idx)]
    sk = [s for s in skipped if s["day"] == day and (idx is None or s["idx"] == idx)]
    out = [f"\n{idx or 'BOTH'} {day}: {len(rs)} trades, {len(sk)} refusals"]
    for r in rs:
        legs = " ".join(f"{'+' if l['qty'] > 0 else '−'}{l['cp']}{l['k']} {l['entry']}→{l['exit']}" for l in r["legs"])
        e = r["expr"]
        out.append(f"  {r['idx']} {r['setup']} {r['structure']} {r['dir']} {r['entry_t']}→{r['exit_t']} [{legs}] = {r['prem_pts']:+.1f} pts/lot "
                   f"(fut {r['fut_pts']}) · {r['lots']} lots · ₹{r['rs']:+,} · R {r['R']:+.2f} · {r['exit_why']} · "
                   f"expr {e.get('choice')} ({e.get('count', e.get('gate', ''))}; rho {e.get('rho')} iv {e.get('iv')} rv {e.get('rv')})")
    for s in sk:
        out.append(f"  refuse {s['idx']} {s['setup']} {s['t']}: {s['why']}")
    return "\n".join(out)


def write_rows(rows, skipped, tag):
    base = os.path.join(OUT, f"v2_{tag}")
    with open(base + "_trades.jsonl", "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    cols = ["idx", "day", "fold", "dte", "tdte", "setup", "dir", "side", "structure", "entry_t", "exit_t", "debit_pts", "prem_pts",
            "fut_pts", "risk_pts", "max_loss_pts", "lots", "cap_lots", "rs", "rs_per_lot", "R", "held_min", "move_ratio", "exit_why"]
    with open(base + "_trades.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols + ["legs", "expr", "greeks_net_per_lot", "flags"])
        for r in rows:
            w.writerow([r[c] for c in cols] + [
                " ".join(f"{'+' if l['qty'] > 0 else '-'}{l['cp']}{l['k']} {l['entry']}>{l['exit']}" for l in r["legs"]),
                r["expr"].get("count") or r["expr"].get("gate"), json.dumps(r["greeks"]["net_per_lot"]), "|".join(r["flags"])])
    with open(base + "_skipped.jsonl", "w", encoding="utf-8") as f:
        for s in skipped:
            f.write(json.dumps(s, ensure_ascii=False, default=str) + "\n")
    return base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day")
    ap.add_argument("--idx", default="both")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--ablate", default="", help="comma list of F1,F2,F3,R,DEDUP,CAP (counted diagnostic variants)")
    a = ap.parse_args()
    abl = frozenset(x for x in a.ablate.split(",") if x)
    idxs = ("NIFTY", "SENSEX") if a.idx == "both" else (a.idx,)
    if a.day:
        rows, skipped, rhos = run_all(idxs, abl, upto_day=a.day)
        print(f"rho used on {a.day} (learned from earlier folds only): {rhos[-1]} · intraday var share {V['on_share']}")
        if len(idxs) == 1:
            print("note: one index -> no cross-index dedup (portfolio layer sees one book)")
        print(day_print(rows, skipped, a.day, None if len(idxs) > 1 else idxs[0]))
        return
    rows, skipped, rhos = run_all(idxs, abl)
    tag = "core" + ("_abl_" + "_".join(sorted(abl)) if abl else "") + ("" if len(idxs) == 2 else "_" + idxs[0])
    base = write_rows(rows, skipped, tag)
    txt = [f"v2 {tag} · intraday variance share {V['on_share']} [M, 20 Aug-19 Sep] · rho per fold {json.dumps(rhos)}"]
    for day in DAYS:
        txt.append(day_print(rows, skipped, day, None))
    txt.append(summarize(rows, f"v2 {tag}", "R"))
    txt.append(summarize(rows, f"v2 {tag}", "rs_per_lot"))
    txt.append(f"\nday-block bootstrap of total R: {json.dumps(boot_days(rows))}")
    s = "\n".join(txt)
    with open(base + "_run.log", "w", encoding="utf-8") as f:
        f.write(s + "\n")
    print(s)
    print(f"\nrows -> {base}_trades.jsonl / .csv · refusals -> {base}_skipped.jsonl")


if __name__ == "__main__":
    main()
