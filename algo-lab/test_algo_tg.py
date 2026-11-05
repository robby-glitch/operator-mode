"""algo_tg: one grouped message per event, the reason on entries, sent once, never the stale morning, its own day cap.
Fake sender and a temp state file: nothing reaches Telegram. Run: python test_algo_tg.py"""
import datetime as dt
import os
import tempfile

import algo_tg as G

G.GAP_S = 0
row = {"setup": "B", "reads": {"leg": {"dir": 1, "pts": 118.4, "quality": "TREND"}, "aword": "HOLD ▲", "W": 3, "A": 0,
                               "speed": ["FAST", 1.4, 1], "sides": {"word": "BACKED"}, "writers": ["RUNNING", "", ""]}}
why = G.why_of(row)
assert why == "leg ▲ 118 pts TREND · Jarvis HOLD ▲ W3/A0 · speed FAST · Sides BACKED · writers RUNNING", why
assert G.why_of({"setup": "C", "reads": {"zone": {"band": "u2", "level": 24616.2}, "front": [24600, "BUILDING"]}}) \
    == "u2 24,616f touched · front 24600 BUILDING"
assert G.why_of({"setup": "B", "reads": {"sides": "SQUEEZE"}}) == "Sides SQUEEZE"    # v2 / v3 rows: a word, not a dict
assert G.why_of({"setup": "A", "reads": {"speed": 5}}) == "?"                       # never raises inside the snapshot


def ev(t, kind, side="SELL", text="-PE78900 × 5", num=None, setup="B"):
    return {"t": t, "kind": kind, "idx": "SENSEX", "setup": setup, "side": side, "text": text, "num": num,
            "why": why if kind == "ENTRY" else None, "stop": 78888.0 if kind == "ENTRY" else None}


snap = {"lines": {"demo_sell": {"events": [ev("11:35", "ENTRY"), ev("09:30", "ENTRY", setup="A")]},
                  "demo_buy": {"events": [ev("11:35", "ENTRY", "BUY", "+CE78900 × 5")]}}}
path = os.path.join(tempfile.mkdtemp(), "tg.json")
sent = []
at = dt.datetime(2026, 11, 5, 11, 36)
G.tick(snap, "x", now=at, send=lambda s: sent.append(s) or True, path=path)
assert len(sent) == 1, sent                                   # 09:30 is 126 min old: marked, not sent
m = sent[0]
assert m.startswith("ALGO · GHUSA · 11:35 · SENSEX B (afternoon fresh leg)") and "demo_sell: bech -PE78900 × 5" in m \
    and "demo_buy: kharid +CE78900 × 5" in m and "why: leg ▲ 118 pts" in m and "stop 78,888f" in m \
    and m.endswith("advisory only · no order placed"), m
G.tick(snap, "x", now=at, send=lambda s: sent.append(s) or True, path=path)
assert len(sent) == 1                                          # sent once, across ticks and restarts (the file)
snap["lines"]["v3"] = {"events": [ev("11:35", "ENTRY", text="-PE78900 +PE78500 × 5")]}
G.tick(snap, "x", now=at, send=lambda s: sent.append(s) or True, path=path)
assert len(sent) == 2 and "v3: bech -PE78900 +PE78500 × 5" in sent[1] and "demo_sell" not in sent[1]   # a late line alone
snap["lines"]["demo_sell"]["events"].append(ev("14:29", "EXIT", text="0 DTE 14:30", num=3062))
G.tick(snap, "x", now=dt.datetime(2026, 11, 5, 14, 30), send=lambda s: sent.append(s) or True, path=path)
assert "ALGO · NIKLA · 14:29" in sent[2] and "demo_sell: ₹+3,062/lot · 0 DTE 14:30" in sent[2], sent[2]

G.DAY_CAP, cap = 2, []
path2 = os.path.join(tempfile.mkdtemp(), "tg.json")
many = {"lines": {"v3": {"events": [ev(f"13:{k:02d}", "BADA", num=2500, text="open") for k in range(5)]}}}
G.tick(many, "x", now=dt.datetime(2026, 11, 5, 13, 5), send=lambda s: cap.append(s) or True, path=path2)
assert len(cap) == 2 and "(algo: 2 today" in cap[1]          # the day's cap, said once, then quiet
print("test_algo_tg ok")
