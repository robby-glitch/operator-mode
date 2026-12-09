"""test_v7.py -- the one runnable check for v7 ONE (python test_v7.py): each gate refuses what it says and nothing else,
on the synthetic days of test_v4 / test_v6 (importing them runs their own checks first)."""
import test_v4 as T4
import test_v6 as T6
import v7

# ---- gear 2: v6's pullback, only on a confirmed trend, never on 0 DTE, NIFTY only ---------------------------------------
trend_day = T6.day(T6.pull, T6.TREND, T6.buy)
rows, sk = v7.run_day(trend_day)
assert len(rows) == 1 and (rows[0]["gear"], rows[0]["setup"], rows[0]["side"], rows[0]["entry_t"]) == (2, "PB+", "BUY", "10:23"), (rows, sk)
assert [s["skip"] for s in sk] == ["unread"], sk                     # no zone cards on this cache: said, not a zero

rows, sk = v7.run_day(T6.day(T6.pull, lambda i: ("TREND ▲ (leg, unconfirmed)", 1, "NORMAL"), T6.buy))
assert not rows and any(s["skip"] == "no" and "not confirmed" in s["why"] for s in sk), sk

rows, sk = v7.run_day(dict(trend_day, dte=0))
assert not rows and any(s["skip"] == "v7" and "0 DTE" in s["why"] for s in sk), sk
assert v7.run_day(dict(trend_day, idx="SENSEX")) == ([], [])

# ---- gear 1: v4's zone card behind the minimum stop --------------------------------------------------------------------
o = dict(T4.o, zone_cards=[T4.take])                                 # stop 30 pts away, U = max(sd 20, 0.1 % = 24.4)
rows, sk = v7.run_day(o)
assert len(rows) == 1 and (rows[0]["gear"], rows[0]["setup"], rows[0]["exit_t"]) == (1, "ZR", "10:05"), (rows, sk)
rows, sk = v7.run_day(dict(o, zone_cards=[dict(T4.take, stop=24400.0)]))   # 10 pts away
assert not rows and sk[0]["skip"] == "v7" and "inside the noise" in sk[0]["why"], sk
rows, sk = v7.run_day(dict(o, zone_cards=[dict(T4.take, kind="with")]))
assert not rows and "gear 2" in sk[0]["why"], sk

# ---- one loss per level per day: the option rises 1 pt a minute, so the first sale loses; the same band is not re-sold --
up = {t: {"ts": t + ":05", "spot": 0, "q": {"24350": T4.q((100.0 + n, 101.0 + n), (40.0, 41.0))}} for n, t in enumerate(T4.mins)}
again = T4.card(t="10:04", close="10:06", known="10:07",
                trade=[{"t": "10:07", "open": True, "chips": []}, {"t": "10:08", "open": False, "chips": ["x"]}])
rows, sk = v7.run_day(dict(o, q_first=up, zone_cards=[T4.take, again]))
assert len(rows) == 1 and rows[0]["R"] < 0 and "one loss per level" in sk[-1]["why"], (rows, sk)
rows, _ = v7.run_day(dict(o, q_first=up, zone_cards=[T4.take, dict(again, band="u3")]))     # another level: taken
assert len(rows) == 2, rows

# ---- the premium stop: the ask jumps 30 pts (r_prem 22.5) at 10:04 -> out at 10:05's quote, the engine's exit is kept ---
jump = {t: {"ts": t + ":05", "spot": 0, "q": {"24350": T4.q((97.0 + (30 if n >= 4 else 0), 98.0 + (30 if n >= 4 else 0)), (40.0, 41.0))}}
        for n, t in enumerate(T4.mins)}
r = v7.run_day(dict(o, q_first=jump))[0][0]
assert r["exit_why"] == "PREMIUM STOP (1R)" and r["exit_t"] == "10:04" and r["exit_px"] == 128.0 and r["engine_exit"]["t"] == "10:05", r
assert v7.counts([{"skip": "v7"}, {"skip": "no"}]) == {"no": 1, "unread": 0, "v7": 1}
print("test_v7 ok")
