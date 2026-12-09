"""test_v5.py -- the one runnable check for v5 (python test_v5.py): on a synthetic NIFTY day the leg arms, the home-band
poke triggers at the bar's close, the trade fills next minute, the anchored line trails, and every SKIP kind is said.
The card's re-signing and the family vote are checked on their own."""
import v5

BASE, STEP, LOT = 22000.0, 50, 65


def quotes(t, spot):
    q = {}
    atm = round(spot / STEP) * STEP
    for k in range(atm - 4 * STEP, atm + 5 * STEP, STEP):
        ce, pe = max(2.0, 100 + (spot - k) * 0.5), max(2.0, 100 - (spot - k) * 0.5)
        q[str(k)] = [ce - 0.5, ce + 0.5, ce, pe - 0.5, pe + 0.5, pe, 1e6, 1e6, 0.12, 0.12, 0.5, -0.5]
    return {"ts": t + ":00", "spot": spot, "q": q}


def day(state="TREND ▲", crash_at=None, blind_delta=False, mstate=True):
    mins = [f"{m // 60:02d}:{m % 60:02d}" for m in range(555, 931)]          # 09:15 .. 15:30
    per = []
    for i, t in enumerate(mins):
        c = BASE + 2 * i if i <= 59 else None                                 # the leg: 09:15 -> 10:14, +118
        per.append({"t": t, "fc": c, "fh": None, "fl": None, "vol": 100, "delta": None if blind_delta and i in (60, 61, 62) else 10,
                    "lean": 1, "leg": {"dir": 1, "origin_t": "09:15", "quality": "TREND", "pts": 118}, "spot": None, "vwap": BASE + 50, "sd": 30,
                    "pieces": [["sides", "with", "Sides REAL"], ["wf7", "against", "writers DOWN"], ["trapped", "with", "under water"],
                               ["wall_ahead", "?", "could not check — no chain"], ["speed", "with", "FAST"], ["fut_oi", "?", "no 30-min story"],
                               ["answer", "with", "TOOT"], ["all3", "?", "3 indices mixed"]],
                    "fronts": [[22150.0, "PE", "BUILDING", 1.0, 10.0, "09:30"], [22200.0, "CE", "STALLED", 1.0, 5.0, "09:40"]], "lam_x": 2.5})
    av, sg = v5.anchored(per, 0, 59)
    home = av + sg
    for i in range(60, len(mins)):                                            # the poke into the home band, then a drift up
        per[i]["fc"] = home + 8 if i <= 62 else home + 8 + (i - 62) * 0.5
    for i, p in enumerate(per):
        p["fh"], p["fl"] = p["fc"] + 1, p["fc"] - 1
    per[61]["fl"] = home - 10                                                 # the worst price of the trigger bar
    if crash_at is not None:
        for i in range(crash_at, len(mins)):
            per[i]["fc"], per[i]["fh"], per[i]["fl"] = BASE + 20, BASE + 21, BASE + 19
    for p in per:
        p["spot"] = p["fc"] - 20
    return {"idx": "NIFTY", "day": "2026-01-01", "N": len(mins), "mins": mins, "per": per, "step": STEP, "lot": LOT, "dte": 3,
            "expiry": "2026-01-04", "q_first": {p["t"]: quotes(p["t"], p["spot"]) for p in per},
            "mstate": [{"t": t, "word": state, "dir": 1 if state.startswith("TREND") else 0, "conf": False, "vol": "NORMAL", "expiry": None}
                       for t in mins] if mstate else []}


o = day()
rows, sk = v5.run_day(o)
assert len(rows) == 1 and not sk, (rows, sk)
r = rows[0]
av, sg = v5.anchored(o["per"], 0, 62)
assert r["entry_t"] == "10:17" and r["side"] == "BUY" and r["opt"] == "CE" and r["setup"] == "HM+", r
assert r["stop_fut"] == round(av - 0.25 * sg, 1) and r["anchor"]["t0"] == "09:15", r["anchor"]
assert r["exit_t"] == "14:59" and r["exit_why"] == "TIME 15:00" and r["fut_pts"] > 0 and r["prem_pts"] > 0, r
assert r["alt"]["side"] == "SELL" and r["alt"]["opt"] == "PE" and r["entry_fill_ts"] == "10:18:00", r["alt"]
assert r["families"] == {"options OI": "with", "futures flow": "with", "handshake": "with", "cross-index": "none", "micro": "unread"} and r["margin"] == 3

rows, sk = v5.run_day(day(crash_at=70))
assert len(rows) == 1 and rows[0]["exit_t"] == "10:25" and rows[0]["exit_why"].startswith(("STOP", "TRAIL")), rows[0]["exit_why"]

rows, sk = v5.run_day(day(state="RANGE"))
assert not rows and [s["skip"] for s in sk] == ["no"] and sk[0]["why"].startswith("state RANGE"), sk
rows, sk = v5.run_day(day(mstate=False))
assert not rows and [s["skip"] for s in sk] == ["unread"], sk
rows, sk = v5.run_day(day(blind_delta=True))
assert not rows and [s["skip"] for s in sk] == ["unread"] and "delta" in sk[0]["why"], sk
assert v5.counts(sk) == {"no": 0, "unread": 1, "v5": 0}

p = dict(o["per"][62], lean=-1)                                               # the count is signed for the lean: re-sign it
c = v5.card(p, 1)
assert c["sides"] == "against" and c["wf7"] == "with" and c["wall_ahead"] == "unread" and c["fut_oi"] == "none" and c["front"] == "with" and c["effort"] == "with", c
assert v5.families(dict.fromkeys(c, "unread")) == dict.fromkeys(v5.FAMILY, "unread")
# the micro family (7 Nov): book lean, 5-min net sweeps, skew and VIX changes, BANKNIFTY's move, signed for the trade
m = {"book": {"top5": 0.35, "all": 0.1}, "sweeps": [500, 100, 100, 300], "skew15": -0.1, "vix15": -0.3, "bnf5": 12.0}
c = v5.card(dict(o["per"][62], micro=m), 1)
assert (c["book"], c["sweeps"], c["skew"], c["vix"], c["bnf"]) == ("with", "with", "against", "with", "with"), c
assert v5.families(c)["micro"] == "with" and v5.families(c)["cross-index"] == "with", v5.families(c)
c = v5.card(dict(o["per"][62], micro=m), -1)                                       # the same reads against a down trade
assert (c["book"], c["sweeps"], c["skew"], c["vix"], c["bnf"]) == ("against", "against", "with", "against", "against"), c
assert v5.card(dict(o["per"][62], micro={"book": {"top5": 0.1}}), 1)["book"] == "none"   # inside the dead zone
print("test_v5 ok")
