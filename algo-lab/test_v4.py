"""v4's logic that can silently lie: SKIP-for-unread vs SKIP-for-a-no (the 5 Nov caution), the expression from the
state, cards used only once known, one trade at a time, and the fills.    python test_v4.py"""
import v4


def sign(k, ok):
    return {"k": k, "ok": ok, "text": ""}


def card(**kw):
    c = {"t": "10:00", "close": "10:02", "known": "10:03", "late": False, "side": "SELL", "band": "u2", "level": 24400.0,
         "px": 24398.0, "kind": "range", "state": "RANGE", "vol": "CONTRACTING", "verdict": "TAKE", "why": "",
         "signs": [sign(k, True) for k in ("band", "wall", "effort", "sync", "mature")], "n": 5, "N": 5,
         "stop": 24420.0, "targets": [["VWAP", 24350.0]], "u3": 24440.0, "d3": None, "in_trade": None, "trade": []}
    c.update(kw)
    return c


# ---- SKIP: a read's no vs could not check -------------------------------------------------------------------------
assert v4.skip_kind(card(kind=None, signs=[], why="close 10:02 not on the record")) == "unread"
assert v4.skip_kind(card(kind=None, why="before 09:45: no zone trade")) == "no"
assert v4.skip_kind(card(kind=None, why="RANGE + ?: vol: could not check — RANGE trades ...")) == "unread"
assert v4.skip_kind(card(kind=None, why="RANGE + EXPANDING: stand aside")) == "no"
five_nov = card(kind="fade", vol="EXPANDING", n=0, N=2, why="TREND ▲ (leg, unconfirmed) + EXPANDING ... · 0 of 2 read · "
                "3 not read (needs 2) · band: could not check — x · wall: could not check — y",
                signs=[sign("band", None), sign("wall", None), sign("effort", False), sign("sync", None), sign("mature", False)])
assert v4.skip_kind(five_nov) == "unread"               # 5 Nov: the top sells were SKIP because signs were unread
assert v4.skip_kind(dict(five_nov, signs=[sign("band", False)] + five_nov["signs"][1:])) == "no"   # band read: no
assert v4.skip_kind(card(kind="fade", vol="NORMAL", n=0, N=5, why="... · 0 of 5 read (needs 2)")) == "no"
assert v4.skip_kind(card(kind="fade", vol="NORMAL", n=1, N=4, why="... · 1 of 4 read · 1 not read (needs 2)")) == "unread"

# ---- the expression from the state (spec §5) ------------------------------------------------------------------------
assert v4.expression(card(kind="with", vol="CONTRACTING")) == "BUY"
assert v4.expression(card(kind="range", vol="CONTRACTING")) == "SELL"
assert v4.expression(card(kind="fade", vol="NORMAL")) == "SELL"
assert v4.expression(card(kind="fade", vol="EXPANDING")) == "BUY"
assert v4.expression(card(kind="fade", vol="?")) == "BUY"


# ---- run_day on a tiny day --------------------------------------------------------------------------------------------
def q(ce, pe):          # cb ca cl pb pa pl oi oi iv iv delta_ce delta_pe
    return [ce[0], ce[1], ce[0], pe[0], pe[1], pe[0], 0, 0, 0, 0, 0.6, -0.4]


mins = [f"10:{m:02d}" for m in range(0, 11)]
o = {"idx": "NIFTY", "day": "2026-11-09", "mins": mins, "step": 50, "lot": 75, "dte": 1, "expiry": "2026-11-10",
     "per": [{"t": t, "fc": 24400.0 - 5 * n, "spot": 24390.0 - 5 * n} for n, t in enumerate(mins)],
     "q_first": {t: {"ts": t + ":05", "spot": 0, "q": {"24350": q((100.0 - n, 101.0 - n), (40.0, 41.0))}}
                 for n, t in enumerate(mins)},
     "mstate": [{"t": t, "word": "RANGE", "dir": 0, "conf": False, "vol": "CONTRACTING", "expiry": None} for t in mins]}
take = card(trade=[{"t": "10:03", "open": True, "chips": []}, {"t": "10:04", "open": True, "chips": []},
                   {"t": "10:05", "open": False, "chips": ["target VWAP 24,350f ✓ — trade poora"]}])
o["zone_cards"] = [take,
                   card(t="10:01", close="10:03", known="10:04", trade=take["trade"]),             # while in a trade
                   card(t="10:03", close="10:05", known="10:06", verdict="SKIP", kind=None, signs=[], why="x"),
                   card(t="10:09", close="10:11", known="10:12")]                                  # not known yet
rows, sk = v4.run_day(o)
assert len(rows) == 1, rows
r = rows[0]
# range + CONTRACTING -> SELL one step ITM: spot at 10:02 = 24,380 -> ATM 24,400 -> CE 24,350; sold at 10:03's bid (97),
# the walk ends at 10:05 -> bought back at 10:06's ask (95): +2 pts on 1.25 x 0.6 x (24,390 - 24,420) risk
assert (r["side"], r["opt"], r["strike"], r["entry_t"], r["entry_px"], r["exit_t"], r["exit_px"]) == \
       ("SELL", "CE", 24350, "10:03", 97.0, "10:05", 95.0), r
assert r["prem_pts"] == 2.0 and r["setup"] == "ZR" and r["R"] == round(2 / (0.6 * 30 * 1.25), 2)
assert r["exit_why"].startswith("target VWAP") and r["reads"]["card"].startswith("u2 24,400f · RANGE")
assert [(s["t"], s["skip"]) for s in sk] == [("10:04", "v4"), ("10:06", "unread")], sk   # 10:12 is never read
assert v4.counts(sk) == {"no": 0, "unread": 1, "v4": 1}

# a still-open walk at the last recorded minute is OPEN (END OF RECORD), marked at that minute's quote
o2 = dict(o, zone_cards=[card(trade=[{"t": t, "open": True, "chips": []} for t in mins[3:]])])
r2 = v4.run_day(o2)[0][0]
assert r2["exit_why"] == "END OF RECORD" and r2["exit_t"] == "10:10" and r2["exit_px"] == 91.0, r2

# a row written 2 min after its close: entered at `known` when the stop came only then (the fast loser is kept) ...
for p in o["per"]:
    p.update(fh=p["fc"] + 2, fl=p["fc"] - 2, vwap=24300.0, sd=20.0)
walk = [{"t": "10:05", "open": False, "chips": ["stop hua — yeh trade nahi tha · 24,420f · fast — straight through"]}]
late = card(close="10:02", known="10:05", stop=24395.0 + 2.5, trade=walk)     # 10:03-10:04 highs 24,387 / 24,382
r4 = v4.run_day(dict(o, zone_cards=[late]))[0]
assert len(r4) == 1 and r4[0]["entry_t"] == "10:05" and r4[0]["exit_why"].startswith("stop hua"), r4
# ... and skipped when the record shows the stop crossed before it was known
r5, sk5 = v4.run_day(dict(o, zone_cards=[dict(late, stop=24386.0)]))
assert not r5 and "10:03: stop 24,386f crossed" in sk5[0]["why"], sk5

# a cache from before v4: could not check, never a zero-trade "no"
_, sk3 = v4.run_day({k: x for k, x in o.items() if k not in ("zone_cards", "mstate")})
assert len(sk3) == 1 and sk3[0]["skip"] == "unread" and "could not check" in sk3[0]["why"]
print("test_v4 ok")
