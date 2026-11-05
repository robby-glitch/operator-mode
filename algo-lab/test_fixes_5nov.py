"""The 5 Nov fixes that can silently lie: the strike fallback (both replays), the 2-5 lot clamp, v3's fixed expression,
and the live events' BADA stamp.    python test_fixes_5nov.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "quant"))
import replay as D      # noqa: E402
import replay2 as R2    # noqa: E402


def row(ce=None, pe=None):          # a chain row: cb ca cl pb pa pl ... delta_ce delta_pe
    cb, ca = ce or (None, None)
    pb, pa = pe or (None, None)
    return [cb, ca, cb, pb, pa, pb, 0, 0, 0, 0, 0.5, -0.5]


# 5 Nov 11:36, SENSEX: the planned 79,000 PE was not on the record; 78,900 PE was (bid 181.2 / ask 181.45)
o = {"mins": ["11:35", "11:36"], "q_first": {"11:36": {"ts": "11:36:10", "spot": 78881, "q": {
    "78900": row(ce=(186.2, 186.7), pe=(181.2, 181.45)), "79100": row(pe=(240.0, 241.0))}}}}
k, q = D.nearest_quoted(o, "11:36", 79000, "PE", "bid", 100, 2)
assert (k, q["px"]) == (78900, 181.2), (k, q)                  # equal distance: the OTM put (78,900) wins over 79,100
k, q = D.nearest_quoted(o, "11:36", 79000, "PE", "bid", 100, 0)
assert q is None and k == 79000                                # fallback off = the frozen rule: not filled
k, q = D.nearest_quoted(o, "11:36", 78900, "CE", "ask", 100, 2)
assert (k, q["px"]) == (78900, 186.7)                          # the planned strike when it is quoted
k, q = D.nearest_quoted(o, "11:36", 79300, "PE", "bid", 100, 1)
assert q is None                                               # never further than `steps`
k, q = D.nearest_quoted(o, "11:36", 79200, "PE", "bid", 100, 2)
assert k == 79100                                              # 1 step ITM beats 2 steps OTM: nearest first

# v2 / v3: a credit spread whose short leg is unquoted moves whole, keeping its 4-step width
qq = {"q": {"78900": row(pe=(181.2, 181.45)), "78500": row(pe=(60.0, 60.5))}}
legs, px, sh = R2.shift_legs(qq, [(79000, "PE", -1), (78600, "PE", 1)], 100, 2)
assert legs == [(78900, "PE", -1), (78500, "PE", 1)] and px == [181.2, 60.5] and sh == -100, (legs, px, sh)
legs, px, sh = R2.shift_legs(qq, [(79000, "PE", -1), (78600, "PE", 1)], 100, 0)
assert px is None and sh == 0

# her test size: 2-5 lots; lots_max None = the frozen v2
R2.V.update(lots_min=2, lots_max=5)
assert [R2.clamp_lots(x) for x in (1, 2, 3, 5, 11, 34)] == [2, 2, 3, 5, 5, 5]
R2.V["lots_max"] = None
assert R2.clamp_lots(34) == 34 and R2.clamp_lots(1) == 1
R2.V["lots_max"] = 5

# v3: buy A, sell B, C never asks; the 0-DTE switch only moves B on 0 DTE
R2.V["v3_0dte_buy"] = False
assert [R2.v3_choice(s, d) for s, d in (("A", 0), ("A", 3), ("B", 0), ("B", 3))] == ["BUY", "BUY", "SELL", "SELL"]
R2.V["v3_0dte_buy"] = True
assert [R2.v3_choice(s, d) for s, d in (("B", 0), ("B", 3))] == ["BUY", "SELL"]
R2.V["v3_0dte_buy"] = False

# live events: BADA is the FIRST minute the mark crosses min(Rs 5,000 a lot, 2R), never earlier, never the exit minute
import live_algo  # noqa: E402  (imports features, which chdirs to tapemap/: keep this last)
r = {"idx": "SENSEX", "setup": "B", "side": "BUY", "opt": "CE", "strike": 78900, "entry_px": 186.7, "entry_t": "11:35",
     "exit_t": "15:00", "exit_why": "TIME 15:00", "prem_pts": 364.3, "R": 5.86, "lots": 5, "rs": 36430}
mk = lambda b: {"q": {"78900": row(ce=(b, b + 0.5))}}
ob = {"lot": 20, "mins": ["11:35", "12:00", "12:20", "12:21", "15:00"], "per": [], "em": None,
      "q_first": {"12:00": mk(300.0), "12:20": mk(436.8), "12:21": mk(500.0), "15:00": mk(551.0)}}
ev = live_algo.events([r], [], {"SENSEX": ob})
bada = [e for e in ev if e["kind"] == "BADA"]
# one R = 364.3 / 5.86 = 62.2 pts -> 2R = 124.3; Rs 5,000 / 20 = 250 pts -> the threshold is 124.3 pts: 12:00 (+113.3) no, 12:20 yes
assert [e["t"] for e in bada] == ["12:20"], ev
assert [e["kind"] for e in ev] == ["ENTRY", "BADA", "EXIT"] and ev[-1]["num"] == 7286, ev
print("test_fixes_5nov ok")
