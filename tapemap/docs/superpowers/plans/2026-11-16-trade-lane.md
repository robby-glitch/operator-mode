# The trade lane — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Jarvis's floating window on the chart follows the plan's trade from TAKE to exit and tells its story from events the frame already carries (spec `docs/superpowers/specs/2026-11-16-trade-lane-design.md`, her "Yes, build it").

**Architecture:** One pure module `trade_lane.py`: (frame, trade) → lines E1–E15 + fast-move runs. `server._exec_attach` puts every plan trade's lane on the frame (`exec.lanes`) and the open trade's on the card (`exec.lane`), and logs new lines to `data/exec/<day>.jsonl`. `jarvis2.html` turns the lanes into bubble events, keeps market events out of the bubble while a trade is open, lists the lane in the right panel, and tints fast-move candles.

**Tech Stack:** Python 3 (stdlib only), the static page `docs/kahani/review/mockup/jarvis2.html` (vanilla JS, canvas), pytest.

## Global Constraints

- Display only; never an order path (house rule 10). The lane never changes the plan's word.
- No cut words in a lane line: writers "cover", never "cut"; `jarvis_voice.CUT` must find nothing once "no exit hit" is removed.
- No raw lot number in a line: a size is ×N of its own normal; a big print says "50× a normal cell" (decoder E1's own definition).
- Every level says s (spot strike) or f (futures). English words. Light mode.
- Every ▼ line ends with `stop {stop}f {dist} away · no exit hit` (or `your stop · no exit hit` for her marked trade).
- A closed trade's lane stops the minute before its exit (the exit itself is the plan's EXIT).
- Never start, stop or restart the live server (`stop.bat` → `start-v2.bat` is hers). Nothing is committed without her word.

## Files

| File | Change |
|---|---|
| `trade_lane.py` | new: `lane()`, `for_exec()`, `log_rows()` |
| `test_trade_lane.py` | new |
| `execute.py` | `_summary` trades carry `stop` |
| `server.py` | `_POLLER`, `_her_open()`, `_oiflow_rows()`, `_exec_attach` attaches `lanes` / `lane` and logs |
| `jarvis_log.py` | the card drops `lanes` (keeps `lane`) |
| `docs/kahani/review/mockup/jarvis2.html` | lane events, bubble rule, right-panel lane, fast tint, NAYA CAP fix, MANAGE fix |
| `docs/jarvis-panel/lane_replay.py` → `out_lane_replay.txt` | new: the 9 / 11 / 12 / 13 Nov replays |

---

### Task 1: trade_lane.py — the lane, pure

**Files:** Create `trade_lane.py`, `test_trade_lane.py`. Modify `execute.py` (`_summary`).

**Interfaces:**
- Produces: `trade_lane.lane(fr, trade, upto=None, oiflow=None, b3=None) -> {"lines": [{"t","k","dir","text","why"}], "fast": [[t0, t1, name, dir]]}`;
  `trade_lane.for_exec(fr, ex, her=None, oiflow=None) -> {"open": lane-trade or None, "trades": [{"t","side","px","stop","m0","x","her", "lines", "fast"}]}`;
  `trade_lane.log_rows(lanes, at) -> [row]` with `key = "L|{trade t}|{line t}|{k}|{text}"`.
- Consumes: `execute.day_state` output (`plan_b.trades[]` with `t, side, px, x, why, stop`; `plan_b.open`; `upto`; `b3`).

- [ ] **Step 1: Write the failing tests** (`test_trade_lane.py`, the block below).
- [ ] **Step 2: Run** `python -m pytest -q test_trade_lane.py` — expected: fails, `No module named 'story'`.
- [ ] **Step 3: Write `trade_lane.py`** (the block below) and add `"stop"` to `execute._summary`'s trade keys.
- [ ] **Step 4: Run** `python -m pytest -q test_trade_lane.py test_execute.py` — expected: all pass.

```python
# trade_lane.py
# -*- coding: utf-8 -*-
"""THE TRADE LANE (spec docs/superpowers/specs/2026-11-16-trade-lane-design.md; her "Yes, build it", 15 Nov 2026).

From the plan's TAKE to its exit, Jarvis's floating window tells the story of HER trade from events the Jarvis frame already
carries: pushes and the wall's answers, new floor / ceiling, futures OI runs, speed, top / bottom signs, big prints, the
market state, OI Flow at +30; plus one forward read (AHEAD), said with what makes it wrong. Pure: (frame, trade) -> lines.
Display only: it never changes the plan's word, never says exit / book / cut / tighten, never names an order (house rule 10)
and never prints a raw lot number (her 12 Nov rule: ×N of its own normal)."""
import re

PUSHK = ("E1", "E2", "E3", "E4", "E13")       # the push lines: consecutive ones the same way merge (spec §4.2)
OIF_TURN = 10                                 # the OI Flow tab "turned": 10+ points of its strength (FINAL-CHECK §2) [I: ×100]
OIF_REC = {1: "220 trades · rest +1,012 / +1,847 / +661",          # [M] FINAL-CHECK §2: the DEEP line's rest of the trade
           0: "156 trades · rest −71 / −463 / +278",              # from +30, by the tab's turn 30 min in, P1 / P2 / P3
           -1: "36 trades · rest +706 / −77 / −53"}
RUNS = {("COVER", 1): ("SHORT COVERING", "price up, futures OI down"), ("FRESH", 1): ("NEW LONGS", "price up, futures OI up"),
        ("FRESH", -1): ("NEW SHORTS", "price down, futures OI up"), ("COVER", -1): ("LONGS LEAVING", "price down, futures OI down")}
WALL = {"BUILDING": "adding", "STALLED": "stalled", "UNWINDING": "covering"}


def M(t):
    return int(str(t)[:2]) * 60 + int(str(t)[3:5])


def HM(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def _head(item):
    """A sign's item without its numbers: "absorption: 730 lots / 26 pts" -> "absorption" (no raw lot in the lane)."""
    return re.sub(r"[\s+−-]*[\d,.]+.*$", "", str(item).split(":")[0]).strip()


def _sigma(b3, m):
    """Her 3-min sigma known at minute m: the last 3-min bar closed by then (exec.b3 rows [bar start, vwap, sigma])."""
    rows = [r for r in b3 or () if M(r[0]) + 2 <= m]
    return rows[-1][2] if rows else None


def lane(fr, trade, upto=None, oiflow=None, b3=None):
    """One trade's lane. trade = {side BUY|SELL, stop (futures; None = her own stop), m0 "HH:MM" (the entry minute),
    x "HH:MM" (its exit) or None (open)}; upto = the last minute read (None = the frame's last); oiflow = the OI Flow tab's
    15-min rows [{time, strength}] (None = no rows here); b3 = her 3-min bands [[bar start, vwap, sigma]].
    -> {"lines": [{t, k, dir ▲|▼|·, text, why}], "fast": [[t0, t1, name, dir]]}."""
    mins = fr.get("mins") or []
    if not mins:
        return {"lines": [], "fast": []}
    S = 1 if trade["side"] == "BUY" else -1
    ix = {t: i for i, t in enumerate(mins)}
    m0 = M(trade["m0"])
    end = min(M(upto or mins[-1]), M(trade["x"]) - 1 if trade.get("x") else 10 ** 4)    # a closed trade: up to its exit's minute
    fut, spot = fr.get("fut") or [], fr.get("spot") or []

    def win(t):
        return bool(t) and m0 < M(t) <= end

    def price(t, arr=fut):
        for m in range(M(t), m0 - 1, -1):
            i = ix.get(HM(m))
            if i is not None and i < len(arr) and arr[i] is not None:
                return arr[i]
        return None

    def stop(t):
        if trade.get("stop") is None:
            return "your stop · no exit hit"
        p = price(t)
        return f"stop {trade['stop']:,.0f}f" + ("" if p is None else f" {S * (p - trade['stop']):.0f} away") + " · no exit hit"

    who, ahead, back = ("sellers", "ceiling", "floor") if S > 0 else ("buyers", "floor", "ceiling")
    out = []

    def add(t, k, d, text, why=""):
        out.append({"t": HM(M(t)), "k": k, "dir": d, "text": text, "why": why})

    # E1-E5, E13: a push and its wall's answer (handshake: TOOT = writers covered, TIKI = they added and held, PHANS = trapped)
    for p in fr.get("pushes") or ():
        am, ans, k, sd = p.get("am"), p.get("ans"), p.get("k"), p.get("side")
        if not win(am) or M(p["t"]) < m0 or ans not in ("TOOT", "TIKI", "PHANS") or k is None:
            continue
        x = (p.get("lots") or 0) / p["norm"] if p.get("norm") else None
        why = f"push {p['t']}" + (f" ×{abs(x):.1f} its normal" if x else "") + f" · the wall answered {am}"
        ks = f"{k:,.0f}s {sd}"
        if p.get("dir") == S:
            if ans == "TOOT":
                add(am, "E1", "▲", f"PUSH · {ks} writers covering · fuel for you", why)
            elif ans == "TIKI":
                add(am, "E2", "▲", f"PUSH stopped · {ks} {ahead} holding", why)
            else:
                add(am, "E13", "▲", f"{ks} writers trapped · their cover is fuel for you", why)
            b = p.get("behind") or {}
            if (b.get("add") or 0) > 0 and b.get("side") == ("PE" if S > 0 else "CE") and b.get("k") is not None:
                add(am, "E5", "▲", f"NEW {back.upper()} {b['k']:,.0f}s {b['side']} · writers added under the push", why)
        elif ans == "TIKI":
            add(am, "E3", "▼", f"{who} pushed · {ks} {back} held · {stop(am)}", why)
        elif ans == "TOOT":
            add(am, "E4", "▼", f"{who} broke {ks} {back} · {stop(am)}", why)
        else:
            add(am, "E13", "▼", f"{ks} writers trapped · their cover feeds the {who} · {stop(am)}", why)

    # E6: a fight's flip (NAYA FLOOR / NAYA CAP)
    for f in fr.get("fights") or ():
        for st in f.get("stamps") or ():
            mm, word, note = (list(st) + ["", "", ""])[:3]
            if word not in ("NAYA FLOOR", "NAYA CAP") or not win(mm):
                continue
            g = re.match(r"([\d,]+)s (CE|PE)", str(note))
            ks = f"{g.group(1)}s {g.group(2)}" if g else f"{f.get('k') or 0:,.0f}s {f.get('side') or ''}".strip()
            floor = word == "NAYA FLOOR"
            good = floor == (S > 0)
            add(mm, "E6", "▲" if good else "▼", f"NEW {'FLOOR' if floor else 'CEILING'} {ks}" + ("" if good else f" ahead · {stop(mm)}"),
                "a fight's flip: the old wall's strike now holds the other way")

    # E7 / E8: futures OI runs (each direction step inside the trade) and their end
    live = []
    for r in fr.get("runs") or ():
        steps, last = r.get("dirs") or [[r.get("start"), r.get("dir")]], None
        for t, d in steps:
            nm = RUNS.get((r.get("kind"), 1 if d == "▲" else -1))
            if not nm:
                continue
            if M(t) <= end:
                last = (t, nm, 1 if d == "▲" else -1)
                live.append((M(t), M(r["khatam"]) if r.get("khatam") else 10 ** 4, nm[0], last[2]))
            if win(t):
                good = last[2] == S
                add(t, "E7", "▲" if good else "▼", f"{nm[0]} · {nm[1]}" + ("" if good else f" · {stop(t)}"),
                    f"futures OI run from {r.get('start')} ({r.get('meaning') or ''})")
        if last and win(r.get("khatam")):
            add(r["khatam"], "E8", "·", f"{last[1][0]} spent", "the futures OI run made no new extreme for 3 publishes")

    # E9: speed moves into FAST (the run's length is drawn as the fast-move tint, not spoken again)
    sp, fast, run = (fr.get("reads") or {}).get("speed") or [], [], None
    for t in mins:
        m, i = M(t), ix[t]
        if m <= m0 or m > end:
            continue
        s = sp[i] if i < len(sp) else None
        d = s.get("dir") if s and s.get("word") == "FAST" else None
        if run and d != run[3]:
            fast.append(run)
            run = None
        if d in (1, -1) and run is None:
            nm = next((n for a, b, n, dd in live if dd == d and a <= m < b), "PUSH")
            run = [t, t, nm, d]
            good = d == S
            add(t, "E9", "▲" if good else "▼", f"move FAST ×{s.get('x') or 0:.1f} its normal" + ("" if good else f" against you · {stop(t)}"),
                "3-min delta against its own median (reads.speed)")
        elif run:
            run[1] = t
    if run:
        fast.append(run)

    # E10: top / bottom signs (absorption, exhaustion) at a fresh 30-min extreme
    for s in (fr.get("reads") or {}).get("signs") or ():
        if not win(s.get("at")):
            continue
        top = bool(s.get("isHigh"))
        good = top != (S > 0)
        heads = ", ".join(sorted({_head(x) for x in s.get("items") or () if _head(x)}, key=lambda h: (len(h), h)))
        add(s["at"], "E10", "▲" if good else "▼", f"{'TOP' if top else 'BOTTOM'} SIGNS at {s.get('px') or 0:,.0f}f"
            + (f" · {heads}" if heads else "") + (" · the pullback tiring" if good else f" · push pausing · {stop(s['at'])}"),
            "absorption / exhaustion at a fresh 30-min extreme (reads.signs)")

    # E11: a big single-price print (her chart's BADA PRINT, decoder E1), known when its 5-min bar has closed
    for e in (fr.get("ctx") or {}).get("bada") or ():
        if e.get("kind") != "E1" or not e.get("shown") or not e.get("time") or e.get("p") is None:
            continue
        t = HM(M(e["time"]) + 5)
        if not win(t):
            continue
        buyer = (e.get("side") or 0) > 0
        good = buyer == (S > 0)
        p = price(t)
        where = "" if p is None else (" ahead" if S * (e["p"] - p) > 0 else " behind")
        add(t, "E11", "▲" if good else "▼", f"BIG {'BUYER' if buyer else 'SELLER'} at {e['p']:,.0f}f{where} · one price, 50× a normal cell"
            + ("" if good else f" · {stop(t)}"), "Dext decoder E1, the mark on her footprint")

    # E12: the market state changes during the trade (TREND <-> RANGE); its unconfirmed form is the same state
    ms, last = fr.get("mstate") or [], None
    for t in mins:
        i, m = ix[t], M(t)
        if m > end or i >= len(ms) or not ms[i]:
            continue
        w = str(ms[i].get("word") or "").split(" (")[0]
        if not w or w == "OPENING":
            continue
        if m <= m0 or w == last:
            last = w
            continue
        last = w
        if w == "RANGE":
            add(t, "E12", "·", f"market now RANGE (since {ms[i].get('since') or t})", ms[i].get("why") or "")
        elif w.startswith("TREND"):
            good = ("▲" in w) == (S > 0)
            add(t, "E12", "▲" if good else "▼", f"market {w}" + ("" if good else f" against you · {stop(t)}"), ms[i].get("why") or "")

    # E14: the OI Flow tab 30 min in, against its row at the entry, with that state's record
    t30 = m0 + 30
    if end >= t30:
        rows = sorted((M(r["time"]), r["strength"]) for r in oiflow or () if r.get("time") and r.get("strength") is not None)
        s0 = next((s for mm, s in reversed(rows) if mm <= m0), None)
        mk = next(((mm, s) for mm, s in rows if mm >= t30), None)
        if oiflow is None or s0 is None:
            add(HM(t30), "E14", "·", "+30: OI Flow could not check · no tab rows here", "the OI Flow tab is read from the live chain only")
        elif mk and mk[0] <= end:
            n = round(S * (mk[1] - s0) * 100)
            g = 1 if n >= OIF_TURN else -1 if n <= -OIF_TURN else 0
            add(HM(mk[0]), "E14", {1: "▲", 0: "·", -1: "▼"}[g],
                "+30: OI Flow " + (f"turned {n} your way" if g > 0 else f"turned {-n} against you" if g < 0 else f"flat ({n:+d})")
                + f" · {OIF_REC[g]} [M]" + (f" · {stop(HM(mk[0]))}" if g < 0 else ""),
                "the tab's strength: its 15-min row at the entry against the first row 30+ min after")

    # E15: AHEAD, the one forward read: the nearest wall on her profit side within her 1σ, again when its state changes
    tl, said, side = fr.get("timeline") or [], set(), ("CE" if S > 0 else "PE")
    for t in mins:
        i, m = ix[t], M(t)
        if m <= m0 or m > end or i >= len(tl) or not tl[i] or i >= len(spot) or spot[i] is None:
            continue
        fw = [f for f in tl[i].get("fronts") or () if f.get("side") == side and f.get("k") is not None and S * (f["k"] - spot[i]) > 0]
        sg = _sigma(b3, m)
        if not fw or sg is None:
            continue
        w = min(fw, key=lambda f: abs(f["k"] - spot[i]))
        if abs(w["k"] - spot[i]) > sg or (w["k"], w.get("state")) in said:
            continue
        said.add((w["k"], w.get("state")))
        add(t, "E15", "·", f"AHEAD {w['k']:,.0f}s {side} wall · writers {WALL.get(w.get('state'), 'quiet')} · if {w['k']:,.0f}s is "
            f"taken they must cover · wrong if they keep adding", "the nearest wall on your profit side, within your 1σ (3-min bands)")

    # the quiet rules: in time order; consecutive push lines the same way merge; no line repeats the one before it
    out.sort(key=lambda r: M(r["t"]))
    lines = []
    for r in out:
        prev = lines[-1] if lines else None
        if r["k"] in PUSHK and prev and prev.get("_n") and prev["dir"] == r["dir"]:
            prev["_n"] += 1
            prev["_broke"] += r["k"] in ("E1", "E4")
            prev["t"], prev["why"] = r["t"], r["why"]
            prev["text"] = (f"{prev['_n']} PUSHES your way since {prev['_t0']} · {prev['_broke']} broke the wall" if r["dir"] == "▲" else
                            f"{prev['_n']} pushes against you since {prev['_t0']} · {prev['_broke']} broke your {back} · {stop(r['t'])}")
            continue
        if prev and prev["text"] == r["text"]:
            continue
        if r["k"] in PUSHK:
            r.update(_n=1, _broke=int(r["k"] in ("E1", "E4")), _t0=r["t"])
        lines.append(r)
    return {"lines": [{k: v for k, v in r.items() if not k.startswith("_")} for r in lines], "fast": fast}


def for_exec(fr, ex, her=None, oiflow=None):
    """The day's lanes from execute.day_state (ex): one per PLAN B trade (closed or open), and her marked trade's when no plan
    trade is open (her = {"side": BUY|SELL, "m0": "HH:MM"}). -> {"open": the open trade's lane or None, "trades": [...]}."""
    if not ex or not ex.get("ok"):
        return {"open": None, "trades": []}
    b, mins, fut = ex.get("plan_b") or {}, fr.get("mins") or [], fr.get("fut") or []
    trades = [dict(t, m0=HM(M(t["t"]) + 2)) for t in b.get("trades") or ()]
    if b.get("open"):
        trades.append(dict(b["open"], m0=HM(M(b["open"]["t"]) + 2), x=None))
    elif her and her.get("m0") in mins:
        i = mins.index(her["m0"])
        trades.append({"t": her["m0"], "side": her["side"], "px": fut[i] if i < len(fut) else None, "stop": None, "m0": her["m0"],
                       "x": None, "her": True})
    out = [dict({k: tr.get(k) for k in ("t", "side", "px", "stop", "m0", "x")}, her=bool(tr.get("her")),
                **lane(fr, tr, ex.get("upto"), oiflow, ex.get("b3"))) for tr in trades]
    return {"open": next((o for o in out if o["x"] is None), None), "trades": out}


def log_rows(lanes, at):
    """The lane's journal rows for data/exec/<day>.jsonl: one per line as it was said (a merged line logs each count it showed)."""
    return [dict(ln, kind="lane", trade=tr["t"], side=tr["side"], at=at, key=f"L|{tr['t']}|{ln['t']}|{ln['k']}|{ln['text']}")
            for tr in (lanes or {}).get("trades") or () for ln in tr["lines"]]
```

```python
# test_trade_lane.py
"""THE TRADE LANE (trade_lane.py): synthetic frames only. Spec docs/superpowers/specs/2026-11-16-trade-lane-design.md."""
import jarvis_voice
import trade_lane as S

MINS = [S.HM(m) for m in range(9 * 60 + 15, 15 * 60 + 30)]
BUY = {"side": "BUY", "px": 25000.0, "stop": 24950.0, "m0": "10:02", "x": None}
SELL = dict(BUY, side="SELL", stop=25050.0)


def frame(**kw):
    n = len(MINS)
    f = {"mins": MINS, "fut": [25000.0] * n, "spot": [24960.0] * n, "pushes": [], "fights": [], "runs": [],
         "reads": {"speed": [None] * n, "signs": []}, "mstate": [None] * n, "ctx": {"bada": []}, "timeline": [None] * n}
    f.update(kw)
    return f


def push(t, d, ans, k=25100, side="CE", behind=None):
    return {"t": t, "dir": d, "lots": 400, "norm": 50, "k": k, "side": side, "ans": ans, "am": S.HM(S.M(t) + 4), "behind": behind}


def lines(fr, tr=BUY, **kw):
    return [(x["t"], x["k"], x["dir"], x["text"]) for x in S.lane(fr, tr, **kw)["lines"] if x["k"] != "E14"]


def test_a_push_your_way_and_one_against_for_a_buy():
    assert lines(frame(pushes=[push("10:10", 1, "TOOT")])) == [("10:14", "E1", "▲", "PUSH · 25,100s CE writers covering · fuel for you")]
    assert lines(frame(pushes=[push("10:30", -1, "TIKI", 24900, "PE")])) == [
        ("10:34", "E3", "▼", "sellers pushed · 24,900s PE floor held · stop 24,950f 50 away · no exit hit")]
    assert lines(frame(pushes=[push("10:30", 1, "NAHI")])) == []                      # no answer: nothing said


def test_a_sell_mirrors():
    fr = frame(pushes=[push("10:10", -1, "TIKI", 24900, "PE")])
    assert lines(fr, SELL) == [("10:14", "E2", "▲", "PUSH stopped · 24,900s PE floor holding")]
    fr = frame(pushes=[push("10:10", 1, "TOOT", 25100, "CE")])
    assert lines(fr, SELL) == [("10:14", "E4", "▼", "buyers broke 25,100s CE ceiling · stop 25,050f 50 away · no exit hit")]


def test_consecutive_pushes_the_same_way_merge():
    fr = frame(pushes=[push("10:10", 1, "TOOT"), push("10:15", 1, "TIKI"), push("10:20", 1, "TOOT")])
    assert lines(fr) == [("10:24", "E1", "▲", "3 PUSHES your way since 10:14 · 2 broke the wall")]


def test_new_floor_from_the_push_and_from_a_fight_flip():
    fr = frame(pushes=[push("10:10", 1, "TOOT", behind={"k": 24950, "side": "PE", "add": 12.0})],
               fights=[{"k": 25000, "side": "CE", "stamps": [["10:40", "NAYA FLOOR", "25,000s PE +9.0L (flip)"], ["10:50", "NAYA CAP", "25,200s CE +5.0L (flip)"]]}])
    assert lines(fr) == [("10:14", "E1", "▲", "PUSH · 25,100s CE writers covering · fuel for you"),
                         ("10:14", "E5", "▲", "NEW FLOOR 24,950s PE · writers added under the push"),
                         ("10:40", "E6", "▲", "NEW FLOOR 25,000s PE"),
                         ("10:50", "E6", "▼", "NEW CEILING 25,200s CE ahead · stop 24,950f 50 away · no exit hit")]


def test_futures_oi_runs_and_their_end():
    fr = frame(runs=[{"kind": "COVER", "start": "10:20", "khatam": "11:00", "dir": "▲", "dirs": [["10:20", "▲"]], "meaning": "shorts cover"}])
    assert lines(fr) == [("10:20", "E7", "▲", "SHORT COVERING · price up, futures OI down"), ("11:00", "E8", "·", "SHORT COVERING spent")]
    assert lines(fr, SELL)[0] == ("10:20", "E7", "▼", "SHORT COVERING · price up, futures OI down · stop 25,050f 50 away · no exit hit")


def test_fast_speaks_once_and_draws_its_run_named_by_the_live_oi_run():
    sp = [None] * len(MINS)
    for m in range(S.M("10:20"), S.M("10:30")):
        sp[MINS.index(S.HM(m))] = {"word": "FAST", "dir": 1, "x": 2.3}
    fr = frame(reads={"speed": sp, "signs": []},
               runs=[{"kind": "COVER", "start": "10:10", "khatam": None, "dir": "▲", "dirs": [["10:10", "▲"]]}])
    r = S.lane(fr, BUY)
    assert [(x["t"], x["text"]) for x in r["lines"] if x["k"] == "E9"] == [("10:20", "move FAST ×2.3 its normal")]
    assert r["fast"] == [["10:20", "10:29", "SHORT COVERING", 1]]


def test_signs_and_big_prints_carry_no_raw_lots():
    fr = frame(reads={"speed": [None] * len(MINS), "signs": [{"t": "10:39", "at": "10:40", "isHigh": True, "px": 25040,
                                                                 "items": ["absorption: 730 lots / 26 pts (effort ×2.6)", "exhaustion: delta +37 → +161"]}]},
               ctx={"bada": [{"kind": "E1", "shown": True, "time": "10:45", "p": 25060, "side": -1, "lots": 900}]})
    assert lines(fr) == [("10:40", "E10", "▼", "TOP SIGNS at 25,040f · absorption, exhaustion · push pausing · stop 24,950f 50 away · no exit hit"),
                         ("10:50", "E11", "▼", "BIG SELLER at 25,060f ahead · one price, 50× a normal cell · stop 24,950f 50 away · no exit hit")]


def test_the_market_state_speaks_only_on_a_change():
    ms = [{"word": "TREND ▲", "since": "09:40"}] * len(MINS)
    ms = ms[:MINS.index("10:30")] + [{"word": "TREND ▲ (leg, unconfirmed)", "since": "09:40"}] * 10 + [{"word": "RANGE", "since": "10:40"}] * (len(MINS) - MINS.index("10:40"))
    assert lines(frame(mstate=ms)) == [("10:40", "E12", "·", "market now RANGE (since 10:40)")]


def test_oi_flow_30_minutes_in_with_its_record():
    rows = [{"time": "10:00", "strength": 0.05}, {"time": "10:30", "strength": 0.12}, {"time": "10:45", "strength": 0.20}]
    got = [x for x in S.lane(frame(), BUY, oiflow=rows)["lines"] if x["k"] == "E14"]
    assert [(x["t"], x["dir"], x["text"]) for x in got] == [("10:45", "▲", "+30: OI Flow turned 15 your way · 220 trades · rest +1,012 / +1,847 / +661 [M]")]
    assert S.lane(frame(), BUY)["lines"][0]["text"] == "+30: OI Flow could not check · no tab rows here"


def test_ahead_fires_within_1_sigma_and_again_when_the_wall_changes():
    tl = [None] * len(MINS)
    for m in range(S.M("10:10"), S.M("10:40")):
        tl[MINS.index(S.HM(m))] = {"fronts": [{"k": 24980, "side": "CE", "state": "STALLED" if m < S.M("10:30") else "UNWINDING"}]}
    b3 = [["09:30", 24950.0, 30.0]]
    got = lines(frame(timeline=tl), b3=b3)
    assert got == [("10:10", "E15", "·", "AHEAD 24,980s CE wall · writers stalled · if 24,980s is taken they must cover · wrong if they keep adding"),
                   ("10:30", "E15", "·", "AHEAD 24,980s CE wall · writers covering · if 24,980s is taken they must cover · wrong if they keep adding")]


def test_a_closed_trade_stops_the_minute_before_its_exit():
    fr = frame(pushes=[push("10:10", -1, "TOOT", 24900, "PE")])
    assert lines(fr, dict(BUY, x="10:14")) == [] and lines(fr, dict(BUY, x="10:15"))[0][1] == "E4"


def test_no_cut_word_and_no_raw_lot_in_any_line():
    fr = frame(pushes=[push("10:10", 1, "TOOT"), push("10:30", -1, "TOOT", 24900, "PE")],
               runs=[{"kind": "FRESH", "start": "10:20", "khatam": "10:50", "dir": "▼", "dirs": [["10:20", "▼"]]}],
               ctx={"bada": [{"kind": "E1", "shown": True, "time": "10:45", "p": 25060, "side": 1, "lots": 900}]})
    for tr in (BUY, SELL):
        for x in S.lane(fr, tr)["lines"]:
            assert not jarvis_voice.CUT.search(x["text"].replace("no exit hit", "")), x["text"]
            assert " lots" not in x["text"], x["text"]


def test_for_exec_lanes_every_plan_trade_and_her_marked_trade_when_the_plan_is_flat():
    ex = {"ok": True, "upto": "15:29", "b3": [], "plan_b": {"trades": [{"t": "10:00", "side": "BUY", "px": 25000.0, "stop": 24950.0, "x": "11:00"}], "open": None}}
    got = S.for_exec(frame(pushes=[push("10:10", 1, "TOOT")]), ex)
    assert got["open"] is None and got["trades"][0]["m0"] == "10:02" and got["trades"][0]["lines"][0]["k"] == "E1"
    got = S.for_exec(frame(), dict(ex, plan_b={"trades": [], "open": None}), her={"side": "SELL", "m0": "11:00"})
    assert got["open"]["her"] is True and got["open"]["stop"] is None and got["open"]["side"] == "SELL"
    rows = S.log_rows(S.for_exec(frame(pushes=[push("10:10", 1, "TOOT")]), ex), "15:40:00")
    assert rows[0]["kind"] == "lane" and rows[0]["key"].startswith("L|10:00|10:14|E1|")
```

---

### Task 2: the server attaches the lane and logs it

**Files:** Modify `server.py` (`_exec_attach`, new `_POLLER`, `_her_open`, `_oiflow_rows`, `main()`), `jarvis_log.py` (`card`).

**Interfaces:** Consumes `trade_lane.for_exec`, `trade_lane.log_rows`. Produces the frame's `exec.lanes` (every trade) and the card's `exec.lane` (the open trade, newest 8 lines).

- [ ] **Step 1:** In `server.py` above `_exec_attach` add:

```python
_POLLER = None                                  # main() hands the chain poller over: the trade lane's OI Flow read at +30 (spec E14)


def _her_open():
    """Her newest open marked NIFTY trade for the lane when the plan holds none: {side, m0} or None."""
    import execute
    hs = [t for t in _hold_list() if t.get("idx") == "NIFTY" and not t.get("exit_t") and isinstance(t.get("t0"), str)]
    return {"side": execute.her_dirs([hs[-1]])[0], "m0": hs[-1]["t0"][:5]} if hs else None


def _oiflow_rows():
    """The OI Flow tab's 15-min rows for NIFTY from the live chain (ChainState.oi_flow), or None."""
    st = (getattr(_POLLER, "states", None) or {}).get("NIFTY") if _POLLER else None
    try:
        return [{"time": r["time"], "strength": r["strength"]} for r in st.oi_flow(interval=15)] if st else None
    except Exception:
        log.exception("trade lane: oi flow")
        return None
```

- [ ] **Step 2:** In `_exec_attach`, after `c["b3"] = ...` add:

```python
        try:                                         # THE TRADE LANE (spec 2026-11-16): her trade's story under the plan's word
            import trade_lane as story
            ln = story.for_exec(fr, ex, _her_open() if live else None, _oiflow_rows() if live else None)
            c["lanes"] = ln["trades"]                # the frame: every plan trade's lane (a replay shows the one at the playhead)
            c["lane"] = ln["open"] and dict(ln["open"], lines=ln["open"]["lines"][-8:])   # the card: the open trade's newest 8
            if live:
                execute.append_log(os.path.join(EXEC_DIR, f"{fr['day']}.jsonl"), story.log_rows(ln, _ist().strftime("%H:%M:%S")))
        except Exception:
            log.exception("trade lane")
```

- [ ] **Step 3:** In `main()`, after `late["chains"], late["poller"] = chains, poller` add `global _POLLER` (at the top of `main`) and `_POLLER = poller`.
- [ ] **Step 4:** In `jarvis_log.card`, the exec filter becomes `k not in ("marks", "b3", "lanes")`.
- [ ] **Step 5:** Run `python -m pytest -q test_trade_lane.py test_execute.py test_jarvis_log.py test_frame_api.py` — expected: pass.

---

### Task 3: the Jarvis page

**Files:** Modify `docs/kahani/review/mockup/jarvis2.html`.

- [ ] **Step 1: lane events.** After `if (D.delta) { signs3(E); manage(E); }` add `laneEvents(E);`, and above `function manage(E)` add:

```js
// THE TRADE LANE (spec 2026-11-16, her "Yes, build it"): in a plan trade the bubble tells HER trade's story (trade_lane.py, the
// frame's exec.lanes) under the plan's line; while a trade is open, market events go to the log, not the bubble.
const laneOf = i => ((D.exec && D.exec.lanes) || []).find(L => ix(L.m0) >= 0 && ix(L.m0) <= i && (L.x == null || ix(L.x) < 0 || i < ix(L.x))) || null;
const laneHead = L => LIVE && L.x == null && D.exec && D.exec.state === "IN TRADE" && D.exec.line ? D.exec.line.split(" · ").slice(0, 3).join(" · ")
  : `HOLD ${L.side} ${fmt(L.px)}f · ${L.stop == null ? "your stop" : `wrong only at ${fmt(L.stop)}f`}`;
function laneEvents(E) {
  for (const L of (D.exec && D.exec.lanes) || []) {
    const i0 = ix(L.m0); if (i0 < 0) continue;
    E(i0 + 0.2, {tag: "YOUR TRADE", tagc: "you", lane: true, you: true, major: true,
      text: `**${laneHead(L)}** · the plan's ${L.side} is on · this window follows it to its exit`});
    L.lines.forEach((l, n) => { const i = ix(l.t); if (i < 0) return;
      E(i + 0.25, {tag: `YOUR TRADE ${l.dir}`, tagc: l.dir === "▲" ? "ok" : l.dir === "▼" ? "bad" : "you", lane: true, you: true,
        major: l.k === "E4" || l.k === "E15", text: `**${laneHead(L)}** · ${l.text}`, lines: L.lines.slice(Math.max(0, n - 2), n).reverse()}); });
  }
}
```

- [ ] **Step 2: the bubble rule.** In `fireUpTo` replace `say(e, true);` with `if (e.lane || !laneOf(e.i)) say(e, true);`. In `seek` replace `say(fired >= 0 ? ev[fired] : ev[0], false);` with:

```js
  let k = fired; while (k > 0 && !ev[k].lane && laneOf(ev[k].i)) k--;   // in a trade the bubble keeps the trade's story
  say(k >= 0 ? ev[k] : ev[0], false);
```

In `nextLines(e)` add as the first line:

```js
  if (e.lines) return e.lines.map(l => `<div class="${l.dir === "▲" ? "up" : l.dir === "▼" ? "dn" : "wr"}" title="${esc(l.why || "")}">${esc(`${l.dir} ${l.t} ${l.text}`)}</div>`).join("");
```

- [ ] **Step 3: the right panel.** In `renderCard`, after the `(P.path || [])` rows add:

```js
      + (P.lane && P.lane.lines && P.lane.lines.length ? `<div class="k" style="margin-top:6px">YOUR TRADE · its story <i>newest first</i></div>`
        + P.lane.lines.slice().reverse().map(l => `<div class="s clip" style="color:${l.dir === "▲" ? COL.up : l.dir === "▼" ? COL.dn : COL.mut}" title="${qa(l.why || l.text)}">${esc(`${l.dir} ${l.t} ${l.text}`)}</div>`).join("") : "")
```

- [ ] **Step 4: the fast-move tint.** Call `fastTint(end);` before `zoneFills(end);` and add next to `zoneFills`:

```js
function fastTint(end) {                              // her 12 Nov ask: a fast move's candles, named, while it lasts (the lane's `fast`)
  for (const L of (D.exec && D.exec.lanes) || []) for (const [t0, t1, nm, d] of L.fast || []) {
    const a = ix(t0), b = Math.min(ix(t1), end); if (a < 0 || a > end || b < a) continue;
    ctx.fillStyle = d > 0 ? "rgba(15,157,118,.07)" : "rgba(229,72,77,.07)"; ctx.fillRect(X(a) - cw() / 2, pTop, X(b) - X(a) + cw(), pBot - pTop);
    ctx.font = "700 10px " + MONO; ctx.fillStyle = d > 0 ? COL.up : COL.dn; ctx.fillText(nm, X(a) + 2, pTop + 12);
  }
}
```

- [ ] **Step 5: the NAYA CAP bug.** The `w0 === "NAYA"` line names the stamp by its word (`NAYA CAP` → NEW CEILING, red, `floor.cap`), and the floor drawing uses `COL.ce` and "NEW CEILING" when `e.floor.cap`.
- [ ] **Step 6: the MANAGE bug.** In `manage()` the line `if (!z) continue;` goes; `mz: z` may be null (every reader of `mz` already checks it).
- [ ] **Step 7:** Check on a saved 9 Nov replay in a scratch copy (as on 15 Nov): the bubble at 10:50, 11:50, 13:20; the right panel; no console errors.

---

### Task 4: replays

**Files:** Create `docs/jarvis-panel/lane_replay.py` → `docs/jarvis-panel/out_lane_replay.txt`.

```python
# docs/jarvis-panel/lane_replay.py
# -*- coding: utf-8 -*-
"""The trade lane on recorded days (spec 2026-11-16 §8): every plan trade's lane printed in full, and two fixed checks:
the plan's word never changes inside a trade, and 9 Nov's BUY says fewer lines than its pushes. RUN FROM THE tapemap FOLDER."""
import os
import sys

sys.path.insert(0, os.getcwd())
import execute  # noqa: E402
import jarvis  # noqa: E402
import trade_lane as story  # noqa: E402

DAYS = ("2026-11-09", "2026-11-11", "2026-11-12", "2026-11-13")


def main():
    out = []
    for day in DAYS:
        fr = jarvis.build(day, "NIFTY", None, True)
        ex = execute.for_frame(fr)
        ln = story.for_exec(fr, ex)
        out.append(f"=== {day} · plan {ex['plan_b']['pts']:+.0f} ({ex['plan_b']['n']} trades)")
        ones = execute.ruler.ones_of(day)
        for tr in ln["trades"]:
            pushes = sum(1 for p in fr.get("pushes") or () if p.get("am") and tr["m0"] <= p["t"] and (tr["x"] is None or p["am"] < tr["x"]))
            words = {execute.day_state(day, ones, upto=story.HM(m))["line"].split(" · ")[0]
                     for m in range(story.M(tr["m0"]) + 1, story.M(tr["x"] or "15:00"), 3)}
            out.append(f"  {tr['side']} {tr['t']} entry {tr['m0']} exit {tr['x']} · {len(tr['lines'])} lines from {pushes} pushes · "
                       f"plan words seen inside: {sorted(words)}")
            out += [f"    {x['dir']} {x['t']} {x['k']:<4} {x['text']}" for x in tr["lines"]]
            out += [f"    fast {a}-{b} {n} {'▲' if d > 0 else '▼'}" for a, b, n, d in tr["fast"]]
    txt = "\n".join(out)
    print(txt)
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out_lane_replay.txt"), "w", encoding="utf-8").write(txt + "\n")


if __name__ == "__main__":
    main()
```

- [ ] **Step 1:** Run `python docs/jarvis-panel/lane_replay.py` (from `tapemap`). Expected: each plan trade prints its lines; the plan words seen inside a trade are its own HOLD line (and a TRIGGER line of a held opposite signal), never another trade's word; 9 Nov's BUY lines < its pushes.
- [ ] **Step 2:** Full suite `python -m pytest -q -p no:cacheprovider` — expected: all pass.
- [ ] **Step 3:** NOTEPAD row, memory note. Commit only on her word.
