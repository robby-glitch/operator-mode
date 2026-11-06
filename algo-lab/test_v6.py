"""test_v6.py -- the one runnable check for v6 SIGMA (python test_v6.py): on synthetic days each playbook arms and
triggers where its rule says, the HOLD extension fires only when the trapped writers cover, a band walk disarms the
fade, and every SKIP kind is said. The bands are given (the engine reads the frame's VWAP / sigma, it does not compute them)."""
import v6

VW, SD, STEP, LOT = 24000.0, 20.0, 50, 65


def quotes(t, spot):
    q = {}
    atm = round(spot / STEP) * STEP
    for k in range(atm - 4 * STEP, atm + 5 * STEP, STEP):
        ce, pe = max(2.0, 100 + (spot - k) * 0.5), max(2.0, 100 - (spot - k) * 0.5)
        q[str(k)] = [ce - 0.5, ce + 0.5, ce, pe - 0.5, pe + 0.5, pe, 1e6, 1e6, 0.12, 0.12, 0.5, -0.5]
    return {"ts": t + ":00", "spot": spot, "q": q}


def day(fc, state, delta, ce_state="STALLED", pe_state="STALLED", mstate=True):
    """fc(i) -> close; state(i) -> (word, dir, vol); delta(i) -> the minute's delta."""
    mins = [f"{m // 60:02d}:{m % 60:02d}" for m in range(555, 931)]
    per = []
    for i, t in enumerate(mins):
        c = fc(i)
        per.append({"t": t, "fc": c, "fh": c + 2, "fl": c - 2, "vol": 100, "delta": delta(i), "vwap": VW, "sd": SD, "spot": c - 20,
                    "lean": 1, "leg": None, "lam_x": 1.0, "opt": {"k": 24000, "ce": 100 + (c - VW) * 0.5 + i * 0.01, "pe": 100 - (c - VW) * 0.5 + i * 0.01},
                    "pieces": [["sides", "with", "x"], ["wf7", "with", "x"], ["trapped", "?", "x"], ["wall_ahead", "?", "could not check"],
                               ["speed", "with", "x"], ["fut_oi", "?", "x"], ["answer", "?", "x"], ["all3", "?", "x"]],
                    "fronts": [[24100.0, "CE", ce_state, 1.0, 10.0, "09:30"], [23900.0, "PE", pe_state, 1.0, 10.0, "09:30"]]})
    return {"idx": "NIFTY", "day": "2026-01-01", "N": len(mins), "mins": mins, "per": per, "step": STEP, "lot": LOT, "dte": 3,
            "expiry": "2026-01-04", "q_first": {p["t"]: quotes(p["t"], p["spot"]) for p in per},
            "mstate": [dict(zip(("word", "dir", "vol"), state(i)), t=t, conf=False, expiry=None) for i, t in enumerate(mins)] if mstate else []}


RANGE = lambda i: ("RANGE", 0, "NORMAL")          # noqa: E731
TREND = lambda i: ("TREND ▲", 1, "NORMAL")        # noqa: E731

# A. the fade at the top on a RANGE day: arm at z 2.5, two closes back inside, the second with selling -> SELL, target VWAP
fade = lambda i: VW if i < 60 else VW + 50 if i < 66 else VW + 30 if i < 91 else VW - 2        # noqa: E731
sell = lambda i: 10 if i < 66 else -10                                                           # noqa: E731
rows, sk = v6.run_day(day(fade, RANGE, sell))
assert len(rows) == 1, (rows, sk)
r = rows[0]
assert (r["pb"], r["setup"], r["side"], r["opt"], r["entry_t"]) == ("FD", "FD▼", "SELL", "CE", "10:26"), r
assert r["stop_fut"] == 24057.0 and r["target_fut"] == VW and r["z0"] == 2.5 and r["z"] == 1.5, r
assert r["exit_t"] == "10:46" and r["exit_why"] == "TARGET VWAP" and not r["extended"] and r["alt"]["side"] == "BUY", r
# the synthetic reads are "with" the up-lean, so for a downward fade they re-sign to against (jarvis.count signs for the lean)
assert r["mirror"] and r["mirror"]["k"] == 24000 and r["families"]["options OI"] == "against" and r["margin"] == -2, r
assert abs(r["mirror"]["sum"]) < 0.2, r["mirror"]                                               # a pure delta move: the legs mirror

# A2. the same, but the put writers are covering at the target: the HOLD extension -> stop to entry, one more sigma
rows, sk = v6.run_day(day(fade, RANGE, sell, pe_state="UNWINDING"))
assert rows[0]["extended"] and rows[0]["exit_why"] == "TIME 15:00" and rows[0]["stop_last"] == VW + 30, rows[0]["exit_why"]
deeper = lambda i: fade(i) if i < 100 else VW - 25                                               # noqa: E731
rows, sk = v6.run_day(day(deeper, RANGE, sell, pe_state="UNWINDING"))
assert rows[0]["extended"] and rows[0]["exit_why"] == "TARGET VWAP +1σ (extended)" and rows[0]["exit_t"] == "10:55", rows[0]

# B. the pullback on a TREND day: arm in the home band (z 0.5), the resume close beyond 1 sigma with buying -> BUY
pull = lambda i: VW + 30 if i < 60 else VW + 10 if i < 66 else VW + 35 if i < 72 else VW + 45    # noqa: E731
buy = lambda i: 10                                                                               # noqa: E731
rows, sk = v6.run_day(day(pull, TREND, buy))
assert len(rows) == 1 and (rows[0]["pb"], rows[0]["side"], rows[0]["opt"], rows[0]["entry_t"]) == ("PB", "BUY", "CE", "10:23"), (rows, sk)
assert rows[0]["stop_fut"] == 24003.0 and rows[0]["target_fut"] == VW + 40 and rows[0]["exit_why"] == "TARGET band" and rows[0]["exit_t"] == "10:27", rows[0]
assert rows[0]["setup"] == "PB+" and rows[0]["margin"] == 2, rows[0]["setup"]                      # with the up-lean: the card agrees

# C. the goose: a 45-minute coil (vol CONTRACTING), then a close beyond 3 sigma -> go with it, no reclaim
COIL = lambda i: ("RANGE", 0, "CONTRACTING")                                                     # noqa: E731
blast = lambda i: VW if i < 60 else VW + 70 if i < 72 else VW + 95                               # noqa: E731
rows, sk = v6.run_day(day(blast, COIL, buy))
assert len(rows) == 1 and rows[0]["pb"] == "GG" and rows[0]["entry_t"] == "10:17" and rows[0]["side"] == "BUY", (len(rows), sk[:3])
assert rows[0]["stop_fut"] == 24063.0 and rows[0]["target_fut"] == VW + 90 and rows[0]["exit_why"] == "TARGET band", rows[0]
assert not sk, sk[:3]                                                                           # one goose per coil, and no noise while in a trade

# D. no fade on a TREND day; E. a band walk while armed disarms the fade; F. no market state -> unread
rows, sk = v6.run_day(day(fade, TREND, sell))
assert not [r for r in rows if r["pb"] == "FD"], rows
walk = lambda i: RANGE(i) if i < 66 else TREND(i)                                                # noqa: E731
rows, sk = v6.run_day(day(fade, walk, sell))
assert not rows and any(s["skip"] == "no" and s["why"].startswith("band walk") for s in sk), sk
rows, sk = v6.run_day(day(fade, RANGE, sell, mstate=False))
assert not rows and [s["skip"] for s in sk] == ["unread"], sk
assert v6.counts(sk) == {"no": 0, "unread": 1, "v6": 0}
print("test_v6 ok")
