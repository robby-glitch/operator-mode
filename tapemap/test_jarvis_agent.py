"""A451: the analyst with tools -- jarvis_tools on a replay frame, the agent loop behind fake providers, the profiles
(Gemini, Claude, any OpenAI-compatible endpoint, a local model, the text protocol), the fence over tool results, the partner.
No network, no real key: DIR and KEYS are tmp, every provider is a fake (an injected chat fn, a fake urlopen, a fake SDK).
The frame is 18 Nov 2026 at 13:20 as jarvis.build + her plan gave it (tools/jarvis_agent_replay.py --dump): sells worked all
morning, the 12:54 buy was stopped, the heavy sell bar printed at 13:07 on Dext with no lower low after it."""
import copy
import gzip
import io
import json
import os
import sys
import types
import urllib.error

import pytest

import jarvis_cmd
import jarvis_tools as T
import jarvis_voice as jv

HERE = os.path.dirname(os.path.abspath(__file__))
with gzip.open(os.path.join(HERE, "fixtures", "jarvis_agent_NIFTY_2026-11-18_1320.json.gz"), "rt", encoding="utf-8") as _f:
    _FX = json.load(_f)
FR, CARD = _FX["frame"], _FX["card"]
CTX = {"frame": FR}
READS = [n for n in T.TOOLS if n not in T.ACTIONS]


@pytest.fixture(autouse=True)
def _tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(jv, "DIR", str(tmp_path / "jarvis"))
    monkeypatch.setattr(jv, "KEYS", str(tmp_path / "keys"))
    p = tmp_path / "analyst.md"
    p.write_text("x\n---\nYou are the market reader. Look things up with your tools.\n---\n", encoding="utf-8")
    monkeypatch.setattr(jv, "ANALYST", str(p))
    monkeypatch.setattr(jv, "_TOOLMODE", {})
    (tmp_path / "keys").mkdir()
    return tmp_path


def _log(tmp_path):
    p = tmp_path / "jarvis" / f"voice_{jv._today()}.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def script(*rounds):
    """An injected chat provider: each round is a list of (tool, args) calls, or the reply text. It records what it was sent."""
    seen = {"n": 0, "msgs": [], "system": [], "specs": []}

    def chat(system, msgs, specs):
        r = rounds[min(seen["n"], len(rounds) - 1)]
        seen["n"] += 1
        seen["msgs"].append(copy.deepcopy(msgs))
        seen["system"].append(system)
        seen["specs"].append(specs)
        if isinstance(r, str):
            return {"text": r, "in": 100, "out": 10}
        return {"text": "", "calls": [{"id": f"c{i}", "name": n, "args": a} for i, (n, a) in enumerate(r)], "in": 100, "out": 5}
    chat.seen = seen
    return chat


# ---- the tools on the replay frame ----------------------------------------------------------------------------------

def test_option_oi_reads_the_asked_strikes_both_sides_and_says_what_it_cannot():
    out = T.run("option_oi", {"strikes": [25500, 25200, 26500]}, CTX)
    assert "25500 CE (25,500s): 140.5L now · +3.4L in the window · +2.8L last 5 min · +53.6L since 09:15" in out
    assert "day peak 140.6L → writers adding" in out and "25200 PE (25,200s): 72.9L now · +0.0L in the window" in out
    assert "→ flat (small: noise)" in out                                     # her "small changes are noise": never a side
    assert "26500 (26,500s): could not check — not in the recorded ladder (24,850s–25,550s)" in out
    assert "who: could not check — no Dext footprint for this strike" in out  # no option file here: said, never guessed
    assert "window 13:04→13:19" in out and "window 12:49→13:19" in T.run("option_oi", {"strikes": [25500], "minutes": 30}, CTX)
    assert T.run("option_oi", {}, CTX).startswith("could not check — say which strikes")
    assert "CE" in T.run("option_oi", {"strikes": [25500], "side": "CE"}, CTX) and "25500 PE" not in T.run(
        "option_oi", {"strikes": [25500], "side": "CE"}, CTX)


def test_the_ladder_shows_each_sides_adds_per_5_minutes_who_stopped_first():
    out = T.run("ladder", {"n": 4}, CTX)
    assert "ATM 25,200s ±4" in out and "← ATM" in out
    assert "last 15 min: CE +14.4L · PE -14.3L · PE minus CE -28.7L" in out
    assert "13:14 +9.8 / +7.7 | 13:19 -2.3 / -1.5" in out                     # the calls stopped in the last 5 minutes


def test_flow_finds_the_heavy_sell_bar_that_made_no_lower_low():
    out = T.run("flow", {"minutes": 20}, CTX)
    assert "13:00–13:19 · delta -1,571 lots" in out and "day low -4,215 at 13:08" in out
    assert "delta and price DISAGREE" in out
    assert "big bar 13:07: delta -1,954 lots of 2,472 · range 25,148f–25,175f · NO lower low in the next 5 min" in out
    assert "big print 13:05: seller 2,059 lots at 25,158f" in out
    assert "13:45" not in out                                                 # the day's log holds a 13:45 print: after this frame


def test_futures_structure_effort_plan_levels_sync_and_the_day_log():
    f = T.run("futures", {}, CTX)
    assert "25,198f → 25,211f (+13 pts)" in f and "+652 lots in the window → fresh longs" in f and "price -0.8σ" in f
    s = T.run("structure", {}, CTX)
    assert "market state: TREND ▼ (leg, unconfirmed) since 13:01" in s and "LH 25,298f 11:21" in s
    assert "first 15 min 25,276f–25,376f · price is below it" in s and "VWAP last touched 12:18 (61 min ago)" in s
    assert "d2 25,155f d3 25,106f" in s and "VWAP slope -14.8 pts in 30 min → falling" in s
    e = T.run("effort", {}, CTX)
    assert "first half 6.8, second half 1.6 pts per 100 lots → the pusher is paying MORE per point (absorbed)" in e
    p = T.run("plan", {}, CTX)
    assert "state DAY END · STAND DOWN · 3 stops today" in p and "12:54 BUY TAKE · GRADE S 3 lots" in p
    assert "between the bands: no zone touched on this bar" in p and "FADE-D SELL 09:25–09:55 · no entry" in p
    lv = T.run("levels", {}, CTX)
    assert "PDH 25,551f · +340 pts from price" in lv and "CE wall above: 25,300s (25,317f) 112.5L STALLED" in lv
    assert "LVN 25,275–25,355f" in lv and "her drawn lines: could not check — no drawn state in a replay" in lv
    assert "they are NOT together" in T.run("sync", {}, CTX)
    d = T.run("day_log", {}, CTX)
    assert "10:23 state → TREND ▼" in d and "signal 12:54 BUY: TAKE · GRADE S 3 lots" in d


@pytest.mark.parametrize("name", READS)
def test_every_read_tool_answers_on_the_frame_and_never_reads_past_its_last_minute(name):
    out = T.run(name, {}, CTX)
    assert out and "tool failed" not in out and "None" not in out and len(out) <= (T.MAX_OUT * 2 if name == "dayread" else T.MAX_OUT)
    cut = {k: (v[:200] if isinstance(v, list) and len(v) == len(FR["mins"]) else v) for k, v in FR.items()}
    last = cut["mins"][-1]                                                    # 12:34: the same frame, ended earlier
    early = T.run(name, {}, {"frame": cut})
    assert "tool failed" not in early
    if name in ("futures", "flow", "sync"):                                   # a window tool names its own window: it ends at 12:34
        assert f"–{last}" in early.splitlines()[0] and "13:0" not in early


def test_a_tool_never_raises_and_a_missing_frame_says_why():
    assert T.run("nope", {}, CTX).startswith("could not check — no tool named nope")
    assert T.run("flow", {}, {"frame": {"ok": False, "why": "could not check — last frame is from 2026-11-17"}}) == \
        "could not check — last frame is from 2026-11-17"
    assert T.run("flow", None, None) == "could not check — no frame built yet"
    assert T.run("flow", {"minutes": "lots"}, CTX).startswith("ORDER FLOW")   # a junk argument falls to the default window
    assert T.run("structure", {}, {"frame": {"ok": True, "mins": ["09:15"], "fut": [None]}}).startswith("could not check — the structure tool failed")
    assert T.run("futures", {"index": "SENSEX"}, CTX) == "could not check — no live SENSEX frame here (a replay builds one index)"
    no_dext = dict(FR, delta=[None] * len(FR["mins"]))
    assert T.run("flow", {}, {"frame": no_dext}) == "could not check — no Dext delta in this frame"   # missing is never zero


def test_the_footprint_reads_dext_per_price_only_inside_the_frame(tmp_path):
    import dext_log
    assert T.run("footprint", {}, CTX).startswith("could not check — no Dext footprint file for NIFTY futures on 2026-11-18")
    os.makedirs(dext_log.DIR, exist_ok=True)
    with open(os.path.join(dext_log.DIR, "instruments.json"), "w", encoding="utf-8") as f:
        json.dump({"NSE-1": {"name": "NIFTY NOV FUT"}, "NSE-2": {"name": "NIFTY 24 NOV 25200 CALL"}}, f)

    def row(t, hm, lv):
        return {"t": t, "time": f"2026-11-18 {hm}:00", "total_volume": sum(x[1] + x[2] for x in lv),
                "delta": sum(x[1] - x[2] for x in lv),
                "levels": [{"price": p, "buy_volume": b, "sell_volume": s} for p, b, s in lv]}
    rows = [row(1794987420, "13:07", [(25158.2, 65, 134745), (25150, 0, 1950), (25170, 6500, 650)]),
            row(1794988200, "13:20", [(25300, 650000, 0)])]                   # 13:20 is AFTER the frame's last minute
    with open(dext_log.candles_path("NSE-1", "2026-11-18"), "w", encoding="utf-8") as f:
        f.write("\n".join(json.dumps(r) for r in rows))
    out = T.run("footprint", {"frm": "13:05", "to": "13:19"}, CTX)
    assert "25,158f: buy 1 · sell 2,073 · delta -2,072" in out and "25,300f" not in out
    assert "the push was ABSORBED there [I]" in out                           # sold hard at 25,158f, the window closed above it
    with open(dext_log.candles_path("NSE-2", "2026-11-18"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"t": 1794987420, "time": "2026-11-18 13:10:00", "total_volume": 650000, "delta": -260000}))
    who = T.run("option_oi", {"strikes": [25200], "side": "CE"}, CTX)
    assert "who: option delta -4,000 lots on 10,000 lots traded → writers opening (OI up, sellers hitting) [I]" in who


# ---- A442's turns, her trade, the partner --------------------------------------------------------------------------------

def _in_trade(m0, side="BUY", px=25180.0, her=True):
    return dict(FR, exec=dict(FR["exec"], state="IN TRADE", lane={"t": m0, "side": side, "px": px, "stop": 25148.0, "m0": m0,
                                                                  "x": None, "her": her, "lines": []}))


def test_the_turns_are_look_turns_definitions_read_at_the_frames_last_minute():
    t = T.turns(FR, 1)
    assert t["CVD"][0] == "against" and t["FUT OI"][0] == "flat" and t["WRITERS"][0] == "against" and t["EFFORT"][0] == "turned"
    assert "CE writers +14.8L in the 15 min before · +0.1L in the last 5" in t["WRITERS"][1]
    assert T.turns(FR, -1)["EFFORT"][0] is None                               # no leg against a sell: could not read, said
    assert all(v[0] is None and ("could not check" in v[1] or "nothing to read" in v[1])   # rule 6: two sentences
               for v in T.turns(dict(FR, ladder={}), 1, 10).values())
    out = T.run("trade", {"side": "BUY", "entry_time": "13:18"}, CTX)
    assert "a BUY from 13:18 (as asked): BUY from 13:18 · 1 min in · +4 pts (entry 25,207f, now 25,211f)" in out
    assert "turned toward the trade: 1 of 4 (EFFORT) · against it now: 2 (CVD, WRITERS)" in out
    assert "her marked trades: could not check — a replay has no hold record" in out
    assert "the plan holds no open trade" in T.run("trade", {}, CTX)
    live = dict(CTX, trades=lambda: [{"trade": {"idx": "NIFTY", "k": 25200.0, "side": "PE", "role": "short", "t0": "13:18:05", "p0": 96.0},
                                      "voice": {"ok": True, "state": "HOLD", "since": "13:19", "l1": "HOLD · the stop 25,148f stands"}}])
    assert "THE ONE VOICE (EXIT > WARN > TIGHTEN > HOLD): HOLD since 13:19 · HOLD · the stop 25,148f stands" in T.run("trade", {}, live)


def test_the_partner_speaks_at_15_minutes_then_only_on_a_turn():
    assert T.partner(FR) is None                                              # no open trade
    assert T.partner(_in_trade("13:10")) is None                              # 9 minutes in: too early to read
    p = T.partner(_in_trade("13:02"))                                         # 17 minutes in: A442's own read, once
    assert p["word"] == "THIN" and p["id"] == "2026-11-18|13:02|BUY"
    assert p["line"].startswith("IN TRADE BUY from 13:02 · 17 min in · +31 pts (entry 25,180f, now 25,211f) · THIN · "
                                "turned toward you 1 of 4: EFFORT")
    assert "never suggest a cut" in p["q"]
    paper = T.partner(_in_trade("13:02", her=False))                          # the plan's own trade: never called hers
    assert paper["line"].startswith("PLAN TRADE (yours if you took it) BUY from 13:02") and paper["q"].startswith("The plan is in the BUY")
    late = T.partner(_in_trade("12:20"))                                      # an hour in: the now-read
    assert late["word"] == "AGAINST" and "against you now: CVD, WRITERS" in late["line"]
    assert T.partner(_in_trade("12:20", "SELL", 25280.0))["word"] == "WITH"
    f = T.partner_fire
    assert f(None, "BACKED") and f(None, "NOT BACKED") and not f("THIN", "THIN")      # the 15-minute read: once
    assert f("THIN", "AGAINST") and not f("AGAINST", "AGAINST") and f("AGAINST", "WITH")
    assert not f("BACKED", "WITH") and not f(None, "WITH")                    # still with her: nothing to say


# ---- the actions: jarvis_cmd's grammar, and nothing that orders -----------------------------------------------------------

def _day(tmp_path, monkeypatch):
    monkeypatch.setattr(jarvis_cmd, "DIR", str(tmp_path / "jarvis"))
    day = jarvis_cmd.Day("2026-11-18")
    return day, dict(CTX, act=lambda text: day.apply("NIFTY", text, FR, "jarvis"), drawn=None)


def test_he_can_draw_and_watch_through_the_command_grammar_and_nothing_else(tmp_path, monkeypatch):
    day, ctx = _day(tmp_path, monkeypatch)
    assert T.run("draw_line", {"level": 25300, "frame": "f"}, ctx) == "done: line 25,300f drawn"
    assert T.run("draw_zone", {"low": 25275, "high": 25355, "frame": "f"}, ctx) == "done: zone 25,275–25,355f drawn"
    assert T.run("set_watch", {"level": 25150, "frame": "s"}, ctx).startswith("done: watching 25,150s (1 of 10 today)")
    w = T.run("set_watch", {"condition": "call writers stop"}, ctx)
    assert w.startswith("done: watching: call writers stop") and "now: CE" in w
    st = day.state("NIFTY")
    assert [x["level"] for x in st["lines"]] == [25300.0] and st["zones"][0]["hi"] == 25355.0
    assert st["watches"][0]["frame"] == "s" and st["conds"][0]["cond"] == "calls_stop"
    assert T.run("remove_drawn", {"level": 25300}, ctx) == "done: removed 25,300" and day.state("NIFTY")["lines"] == []
    assert "drawn on her chart: zone 25,275–25,355f" in T.run("levels", {}, dict(ctx, drawn=day.state("NIFTY")))
    for name, args in (("draw_line", {"level": 25300}), ("draw_line", {"level": "25300f", "frame": "f"}), ("draw_zone", {"low": 1, "high": 2, "frame": "f"}),
                       ("set_watch", {"condition": "mark NIFTY 25200 PE sell 96"}), ("set_watch", {}), ("remove_drawn", {})):
        assert T.run(name, args, ctx).startswith("not done:"), (name, args)
    assert T.run("set_watch", {"condition": "the moon"}, ctx).startswith("not done: I don't know how to measure that")
    assert T.run("draw_line", {"level": 25300, "frame": "f"}, CTX).startswith("could not do — this is a replay")
    rows = [r for r in jarvis_cmd.rows("2026-11-18")]
    assert {r["kind"] for r in rows} <= {"line", "zone", "watch", "cwatch", "remove"} and all(r["src"] == "jarvis" for r in rows)
    names = {s["name"] for s in T.SPECS}
    assert set(T.ACTIONS) == {"draw_line", "draw_zone", "set_watch", "remove_drawn"}
    assert not any(w in n for n in names for w in ("order", "buy", "sell", "mark", "flat", "place", "exit"))   # no order path


# ---- the fence over tool results -------------------------------------------------------------------------------------

def test_the_fence_allows_a_tool_results_numbers_and_still_wants_s_or_f():
    tool = T.run("option_oi", {"strikes": [25500]}, CTX)
    q = "check oi flow on 25500 ce and pe\n" + tool
    ok = "Looked at: option OI 25500\nPieces: 25500 CE 140.5L, +3.4L in 15 min, writers adding · PE 44.4L, flat"
    f = lambda text, extra=q: jv.fence(text, CARD, extra, jv.AGENT_LINES, False, jv.ASK_CHARS, jv.AGENT_ORDER, "[chart]")   # noqa: E731
    assert f(ok) is None
    assert f(ok, "check oi flow on 25500 ce and pe") == "fence: number not in the card"       # without the tool result: thrown away
    assert f("25500 CE 141L now") == "fence: number not in the card"                          # rounded by himself
    assert f("25,500f CE is the wall") == "fence: a level's s / f not as the card writes it"  # the tool wrote 25,500s
    assert f("CE 140.5L: a 70% chance it holds") == "fence: rate sign"
    assert f("CE 140.5L, win rate is high") == "fence: rate sign" and f("CE 140.5L: sell now") == "fence: order word"
    assert f("CE -3.4L in 15 min") == "fence: a sign not in the card"                         # the tool said +3.4L


# ---- the agent loop (an injected provider) ---------------------------------------------------------------------------------

GOOD = ("Looked at: option OI 25500, flow\nRead: range, down move tiring\n"
        "Pieces: 25500 CE 140.5L, +3.4L in the window, writers adding · big bar 13:07 delta -1,954 lots, no lower low after it\n"
        "What flips it: a lower low under 25,148f")


def test_she_asks_he_looks_it_up_and_answers_with_the_tools_numbers(_tmp):
    chat = script([("option_oi", {"strikes": [25500]}), ("flow", {"minutes": 20})], GOOD)
    r = jv.agent(CARD, "signal is generating, check oi flow on 25500 CE and PE", CTX, provider=chat)
    assert not r["fell_back"] and r["lines"] == GOOD.splitlines() and r["provider"] == "injected"
    assert r["tools"] == ["option oi 25500", "flow 20m"]
    first, second = chat.seen["msgs"][0], chat.seen["msgs"][1]
    assert first[0]["text"].startswith("BOARD {") and "HER QUESTION: signal is generating" in first[0]["text"]
    assert "THE FENCE" in chat.seen["system"][0] and {s["name"] for s in chat.seen["specs"][0]} == set(T.TOOLS)
    assert second[1]["calls"][0]["name"] == "option_oi" and second[2]["role"] == "tool"
    assert "25500 CE (25,500s): 140.5L now" in second[2]["results"][0]["text"] and second[2]["results"][0]["id"] == "c0"
    row = _log(_tmp)[-1]
    assert row["kind"] == "ask" and row["tools"] == r["tools"] and row["in_tokens"] == 200 and len(_log(_tmp)) == 1   # one row an ask
    jv.agent(CARD, "and the puts?", CTX, provider=chat)                       # the day's conversation rides along
    assert "SHE: signal is generating, check oi flow on 25500 CE and PE" in chat.seen["msgs"][-1][0]["text"]


def test_a_reply_the_fence_throws_away_is_rewritten_once_then_the_engine_speaks(_tmp):
    chat = script([("option_oi", {"strikes": [25500]})], "25500 CE 141L and rising", GOOD.replace(" · big bar 13:07 delta -1,954 lots, no lower low after it", ""))
    r = jv.agent(CARD, "check 25500", CTX, provider=chat)
    assert not r["fell_back"] and chat.seen["n"] == 3
    assert "Code threw that reply away (fence: number not in the card)" in chat.seen["msgs"][2][-1]["text"]
    assert "141" not in chat.seen["msgs"][2][-1]["text"]                      # the check is named, the number never echoed
    bad = jv.agent(CARD, "check 25500", CTX, provider=script([("option_oi", {"strikes": [25500]})], "CE 99,999s", "CE 88,888s"))
    assert bad["fell_back"] and bad["why"] == "fence: number not in the card" and bad["lines"] == jv.engine_lines(CARD)
    assert bad["tools"] == ["option oi 25500"]                                # what he looked at is still shown
    own = jv.agent(CARD, "q", CTX, provider=script("CE 77,777s"), kind="partner", fall=["IN TRADE BUY · WITH"])
    assert own["lines"] == ["IN TRADE BUY · WITH"] and _log(_tmp)[-1]["kind"] == "partner"


def test_the_tool_rounds_are_capped_and_a_repeated_call_runs_once(_tmp, tmp_path, monkeypatch):
    day, ctx = _day(tmp_path, monkeypatch)
    chat = script([("draw_line", {"level": 25300, "frame": "f"}), ("draw_line", {"level": 25300, "frame": "f"})],
                  [("draw_line", {"level": 25300, "frame": "f"})], "Drew the line at 25,300f.")
    r = jv.agent(CARD, "mark 25300 fut", ctx, provider=chat)
    assert r["lines"] == ["Drew the line at 25,300f."] and r["tools"] == ["draw line 25300f"]
    assert len(day.state("NIFTY")["lines"]) == 1 and len(jarvis_cmd.rows("2026-11-18")) == 1    # drawn once, never twice
    forever = script([("flow", {"minutes": 5})])                              # a model that never stops asking
    out = jv.agent(CARD, "q", CTX, provider=forever)
    assert out["fell_back"] and out["why"] == "fence: empty reply"
    assert forever.seen["n"] == jv.AGENT_ROUNDS + 1 + jv.AGENT_RETRY
    assert forever.seen["msgs"][jv.AGENT_ROUNDS][-1]["text"].startswith("No more tools this turn")
    many = script([("flow", {"minutes": m}) for m in range(1, 9)], "Flow read.")
    assert len(jv.agent(CARD, "q", CTX, provider=many)["tools"]) == jv.AGENT_CALLS


def test_the_agent_never_raises_and_no_card_makes_no_call(_tmp, monkeypatch):
    chat = script(GOOD)
    r = jv.agent({"ok": False, "why": "could not check — no frame built yet"}, "q", CTX, provider=chat)
    assert r["fell_back"] and r["why"] == "no card" and chat.seen["n"] == 0
    assert jv.agent(None, "q", None, provider=chat)["fell_back"]

    def boom(system, msgs, specs):
        raise OSError("sk-SECRET in the message")
    out = jv.agent(CARD, "q", CTX, provider=boom)
    assert out["why"] == "injected call failed — OSError" and "SECRET" not in json.dumps(_log(_tmp))
    monkeypatch.setattr(jv, "ANALYST", str(_tmp / "gone.md"))                 # no analyst prompt: the old voice answers
    assert jv.agent(CARD, "q", CTX)["why"] == "no key"


# ---- the profiles: any AI, cloud or local --------------------------------------------------------------------------------

class _Resp:
    def __init__(self, doc):
        self.b = json.dumps(doc).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.b


def _net(monkeypatch, answer):
    """A fake urlopen: answer(body, req) -> the JSON to return, or raises. Records every request."""
    reqs = []

    def urlopen(req, timeout=None):
        body = json.loads(req.data)
        reqs.append({"url": req.full_url, "auth": req.get_header("Authorization"), "gkey": req.get_header("X-goog-api-key"),
                     "body": body, "timeout": timeout})
        return _Resp(answer(body, len(reqs)))
    monkeypatch.setattr(jv.urllib.request, "urlopen", urlopen)
    return reqs


def _oa(text=None, calls=()):
    msg = {"role": "assistant", "content": text}
    if calls:
        msg["tool_calls"] = [{"id": f"call_{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
                             for i, (n, a) in enumerate(calls)]
    return {"choices": [{"message": msg}], "usage": {"prompt_tokens": 50, "completion_tokens": 5}}


OLLAMA = {"name": "ollama qwen", "kind": "openai_compat", "base_url": "http://localhost:11434/v1", "model": "qwen3:14b"}
ROUTER = {"name": "openrouter", "kind": "openai_compat", "base_url": "https://openrouter.ai/api/v1", "model": "deepseek/deepseek-chat",
          "key": "sk-or-TESTKEY-0123456789abcdef"}


def test_profiles_are_saved_switched_and_never_show_a_key(_tmp):
    assert jv.key_status()["active"] == "engine" and jv.key_status()["profiles"] == []
    s = jv.profile_op({"op": "save", "profile": OLLAMA, "use": True})
    assert s["ok"] and s["active"] == "ollama qwen"
    p = s["profiles"][0]
    assert p == {"name": "ollama qwen", "kind": "openai_compat", "base_url": "http://localhost:11434/v1", "model": "qwen3:14b",
                 "tools": "auto", "vision": False, "timeout_s": 180, "max_tokens": 4000, "budget": 8000, "capped": False,
                 "local": True, "phone": False, "has_key": False, "implicit": False, "bad": None}   # a local model: no key, longer, uncapped
    s = jv.profile_op({"op": "save", "profile": ROUTER})                      # saved, not switched to
    assert s["active"] == "ollama qwen" and "TESTKEY" not in json.dumps(s)
    r = next(x for x in s["profiles"] if x["name"] == "openrouter")
    assert r["has_key"] and r["capped"] and r["vision"] and r["timeout_s"] == 60 and r["budget"] == 24000 and not r["local"]
    assert jv.profile_op({"op": "activate", "name": "openrouter"})["active"] == "openrouter"
    jv.profile_op({"op": "save", "profile": dict(ROUTER, key="", model="qwen/qwen3-max:free", tools="text")})   # an edit keeps the key
    assert jv._active()["key"] == ROUTER["key"] and jv._active()["model"] == "qwen/qwen3-max:free" and jv._active()["tools"] == "text"
    jv.set_key("gemini", "AIza-test-key-0123456789abcdef")                    # today's key files are profiles too
    s = jv.key_status()
    assert [x["name"] for x in s["profiles"]] == ["ollama qwen", "openrouter", "gemini"] and s["profiles"][2]["implicit"]
    assert s["active"] == "openrouter" and s["voice"] is True                 # his VOICE is Gemini's whoever reasons
    assert jv.profile_op({"op": "activate", "name": "gemini"})["active"] == "gemini"
    assert jv.profile_op({"op": "activate", "name": ""})["active"] == "gemini"          # no pick: the old order over the key files
    assert jv.profile_op({"op": "remove", "name": "openrouter"})["ok"] and len(jv.key_status()["profiles"]) == 2
    assert "AIza" not in json.dumps(jv.key_status()) and "TESTKEY" not in json.dumps(jv.key_status())
    for bad in ({"op": "save", "profile": dict(OLLAMA, name="gemini")}, {"op": "save", "profile": dict(OLLAMA, base_url="ftp://x")},
                {"op": "save", "profile": dict(OLLAMA, model="")}, {"op": "save", "profile": {"name": "g2", "kind": "gemini"}},
                {"op": "save", "profile": dict(ROUTER, key="has a space in it 0123456789")}, {"op": "save", "profile": dict(OLLAMA, kind="x")},
                {"op": "remove", "name": "nobody"}, {"op": "activate", "name": "nobody"}, {"op": "nope"}):
        assert jv.profile_op(bad)["ok"] is False, bad
    (_tmp / "keys" / "profiles.json").write_text("{not json")
    assert jv.key_status()["note"] == "keys/profiles.json unreadable" and jv.profile_op({"op": "activate", "name": ""})["ok"] is False
    assert jv.agent(CARD, "q", CTX)["why"] == "keys/profiles.json unreadable"


def test_a_local_model_with_no_tool_calling_uses_the_text_protocol(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "profile": dict(OLLAMA, tools="text"), "use": True})
    reqs = _net(monkeypatch, lambda body, n: _oa('<think>which tool?</think>```json\n{"tool": "ladder", "args": {"n": 3}}\n```') if n == 1
                else _oa("Looked at: ladder\nPieces: last 15 min CE +12.3L, PE -10.5L: calls written, puts covered"))
    r = jv.agent(CARD, "who is writing?", CTX)
    assert not r["fell_back"] and r["provider"] == "ollama qwen" and r["tools"] == ["ladder"]
    a, b = reqs
    assert a["url"] == "http://localhost:11434/v1/chat/completions" and a["auth"] == "Bearer none" and a["timeout"] == 180
    assert "tools" not in a["body"] and a["body"]["model"] == "qwen3:14b"     # no native tools: the catalogue is in the system text
    assert 'reply with ONLY one JSON object' in a["body"]["messages"][0]["content"] and "- ladder(n?, index?)" in a["body"]["messages"][0]["content"]
    assert b["body"]["messages"][-1]["content"].startswith("TOOL RESULT ladder:\nLADDER NIFTY") and b["body"]["messages"][-2]["role"] == "assistant"
    assert _log(_tmp)[-1]["free"] is True                                     # a local profile: not counted by the daily cap
    (_tmp / "keys" / "cap.json").write_text('{"calls_per_day": 0}')
    assert not jv.agent(CARD, "again?", CTX)["fell_back"]                     # ...and never stopped by it
    jv.profile_op({"op": "save", "profile": dict(ROUTER, tools="text"), "use": True})
    assert jv.agent(CARD, "again?", CTX)["why"] == "cap reached"              # a paid profile is


def test_an_openai_compatible_endpoint_uses_native_tool_calls(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "profile": dict(ROUTER, tools="native"), "use": True})
    reqs = _net(monkeypatch, lambda body, n: _oa(None, [("futures", {"minutes": 30})]) if n == 1 else _oa("Looked at: futures\nRead: range"))
    r = jv.agent(CARD, "are futures ok?", CTX)
    assert not r["fell_back"] and r["provider"] == "openrouter" and r["tools"] == ["futures 30m"]
    a, b = reqs
    assert a["url"] == "https://openrouter.ai/api/v1/chat/completions" and a["auth"] == "Bearer " + ROUTER["key"]
    assert a["body"]["tools"][0]["type"] == "function" and {t["function"]["name"] for t in a["body"]["tools"]} == set(T.TOOLS)
    m = b["body"]["messages"]
    assert m[-2]["tool_calls"][0]["function"]["name"] == "futures" and m[-1]["role"] == "tool" and m[-1]["tool_call_id"] == "call_0"
    assert m[-1]["content"].startswith("FUTURES NIFTY") and "TESTKEY" not in json.dumps(_log(_tmp)) and "free" not in _log(_tmp)[-1]


def test_auto_falls_to_the_text_protocol_when_the_endpoint_refuses_tools(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "profile": OLLAMA, "use": True})             # tools: auto

    def answer(body, n):
        if "tools" in body:
            raise urllib.error.HTTPError("http://localhost:11434/v1/chat/completions", 400, "does not support tools", {}, io.BytesIO(b""))
        return _oa('{"tool": "flow", "args": {}}') if "Now ask for another tool" not in body["messages"][-1]["content"] else _oa("Looked at: flow\nRead: sellers absorbed")
    reqs = _net(monkeypatch, answer)
    r = jv.agent(CARD, "what is dext showing?", CTX)
    assert not r["fell_back"] and r["tools"] == ["flow"] and len(reqs) == 3   # refused once, then asked in text
    assert jv._TOOLMODE == {("ollama qwen", "qwen3:14b"): "text"}
    jv.agent(CARD, "and now?", CTX)
    assert len(reqs) == 5 and "tools" not in reqs[3]["body"]                  # remembered: no refused call the second time

    def down(body, n):
        raise urllib.error.URLError("connection refused")
    _net(monkeypatch, down)
    assert jv.agent(CARD, "q", CTX)["why"] == "ollama qwen call failed — URLError"     # Ollama not running: said, engine lines


def test_gemini_uses_native_function_calling(_tmp, monkeypatch):
    jv.set_key("gemini", "AIza-test-key-0123456789abcdef", "gemini-2.5-pro")
    call = {"functionCall": {"name": "option_oi", "args": {"strikes": [25500]}, "id": "fc1"}, "thoughtSignature": "SIG"}
    reqs = _net(monkeypatch, lambda body, n: {"candidates": [{"content": {"role": "model", "parts": [call] if n == 1 else [
        {"text": "thinking", "thought": True}, {"text": "Looked at: option OI 25500\nPieces: 25500 CE 140.5L, writers adding"}]}}],
        "usageMetadata": {"promptTokenCount": 900, "candidatesTokenCount": 30}})
    r = jv.agent(CARD, "check oi flow on 25500 CE and PE", CTX)
    assert not r["fell_back"] and r["provider"] == "gemini" and r["tools"] == ["option oi 25500"]
    assert r["lines"] == ["Looked at: option OI 25500", "Pieces: 25500 CE 140.5L, writers adding"]     # the thought part is not a line
    a, b = reqs
    assert a["url"].endswith("/models/gemini-2.5-pro:generateContent") and a["gkey"] == "AIza-test-key-0123456789abcdef"
    assert {d["name"] for d in a["body"]["tools"][0]["functionDeclarations"]} == set(T.TOOLS)
    assert a["body"]["systemInstruction"]["parts"][0]["text"].startswith("You are the market reader.")
    c = b["body"]["contents"]
    assert c[1] == {"role": "model", "parts": [call]}                         # his own turn goes back verbatim (the signature)
    fr = c[2]["parts"][0]["functionResponse"]
    assert fr["name"] == "option_oi" and fr["id"] == "fc1" and "140.5L now" in fr["response"]["result"]
    assert "AIza" not in json.dumps(_log(_tmp))


def test_claude_uses_native_tool_use(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("sk-ant-test-0123456789abcdef")
    seen = []

    class Messages:
        def create(self, **kw):
            seen.append(kw)
            use = types.SimpleNamespace(type="tool_use", id="tu1", name="flow", input={"minutes": 20})
            txt = types.SimpleNamespace(type="text", text="Looked at: flow\nRead: sellers absorbed at the low")
            first = len(seen) == 1
            return types.SimpleNamespace(stop_reason="tool_use" if first else "end_turn", content=[use] if first else [txt],
                                         usage=types.SimpleNamespace(input_tokens=900, output_tokens=40))

    class Anthropic:
        def __init__(self, **kw):
            self.messages = Messages()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False
    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=Anthropic))
    r = jv.agent(CARD, "what is dext showing?", CTX)
    assert not r["fell_back"] and r["provider"] == "claude" and r["tools"] == ["flow 20m"]
    assert {t["name"] for t in seen[0]["tools"]} == set(T.TOOLS) and "input_schema" in seen[0]["tools"][0]
    m = seen[1]["messages"]
    assert m[1]["role"] == "assistant" and m[1]["content"][0].type == "tool_use"
    assert m[2]["content"][0]["type"] == "tool_result" and m[2]["content"][0]["tool_use_id"] == "tu1"
    assert m[2]["content"][0]["content"].startswith("ORDER FLOW")


def test_test_connection_says_what_works_and_never_the_key(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "profile": ROUTER, "use": True})
    _net(monkeypatch, lambda body, n: _oa(None, [("echo", {"word": "OK"})]) if "tools" in body else _oa("OK"))
    t = jv.profile_op({"op": "test"})["test"]
    assert t == {"ok": True, "profile": "openrouter", "tools": "native", "vision": True, "why": None}
    jv.profile_op({"op": "save", "profile": OLLAMA})

    def local(body, n):
        if "tools" in body:
            raise urllib.error.HTTPError("u", 400, "no tools", {}, io.BytesIO(b""))
        return _oa('{"tool": "echo", "args": {"word": "OK"}}')
    reqs = _net(monkeypatch, local)
    t = jv.profile_op({"op": "test", "name": "ollama qwen"})["test"]
    assert t == {"ok": True, "profile": "ollama qwen", "tools": "text", "vision": "off", "why": None} and len(reqs) == 2
    _net(monkeypatch, lambda body, n: _oa("I cannot use tools."))
    assert jv.test_profile("ollama qwen")["tools"] == "none"

    def denied(body, n):
        raise urllib.error.HTTPError("u", 401, "bad key sk-or-TESTKEY", {}, io.BytesIO(b""))
    _net(monkeypatch, denied)
    t = jv.test_profile("openrouter")
    assert t["ok"] is False and t["why"] == "openrouter call failed — HTTPError 401" and "TESTKEY" not in json.dumps(t)
    assert jv.test_profile("nobody")["why"] == "no saved profile named nobody: save it first"
    assert _log(_tmp) == []                                                   # a test is not a voice row and not on the cap


def test_a_profile_without_vision_is_not_sent_her_screen(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "profile": dict(OLLAMA, tools="text"), "use": True})
    reqs = _net(monkeypatch, lambda body, n: _oa("Read: range"))
    r = jv.agent(CARD, "what do you see?", CTX, image="QUJD" * 40)
    assert not r["fell_back"] and r["note"] == "ollama qwen can't see: answered without your screen"
    assert "QUJD" not in json.dumps(reqs) and "HER SCREEN" not in json.dumps(reqs)
    assert jv.agent(CARD, "and?", CTX, image="QUJD" * 40, provider=script("[chart] 22,777"))["fell_back"] is False   # a seeing AI: [chart] lines
    _net(monkeypatch, lambda body, n: _oa("[chart] 22,778"))
    assert jv.agent(CARD, "and?", CTX, image="QUJD" * 40)["why"] == "fence: number not in the card"     # it saw nothing: no [chart] line
    assert jv.key_status()["vision"] is False


def test_the_board_and_the_conversation_fit_a_small_models_budget(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "profile": dict(OLLAMA, tools="text", budget=2000), "use": True})
    reqs = _net(monkeypatch, lambda body, n: _oa("Read: range"))
    for i in range(4):
        jv.agent(CARD, f"question {i} " + "x" * 300, CTX)
    user = reqs[-1]["body"]["messages"][1]["content"]
    assert "(board trimmed to fit this model: pushes, lines," in user and "use the tools)" in user
    assert "question 3" in user and "question 0" not in user                  # the oldest exchange goes first
    board = user.split("\n(board trimmed")[0]
    assert len(board) < len(json.dumps(CARD, ensure_ascii=False)) and '"word"' in board and '"exec"' in board
    js, h, cut = jv._fit(CARD, "", 24000)
    assert cut == [] and json.loads(js) == CARD                               # a cloud budget: the whole board


def test_his_voice_is_gemini_whoever_reasons(_tmp, monkeypatch):
    with pytest.raises(jv._Fallback, match="no Gemini key"):
        jv.tts("hello")
    jv.profile_op({"op": "save", "profile": {"name": "g flash", "kind": "gemini", "key": "AIza-test-key-0123456789abcdef"}})
    jv.profile_op({"op": "save", "profile": OLLAMA, "use": True})
    sent = {}

    def fake(req, timeout=None):
        sent["key"] = req.get_header("X-goog-api-key")
        return io.BytesIO(json.dumps({"steps": [{"type": "model_output", "content": [{"type": "audio", "data": "UklGRg=="}]}]}).encode())
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    assert jv.tts("Trend down") == b"RIFF" and sent["key"].startswith("AIza") and jv.key_status()["active"] == "ollama qwen"


# ---- the partner's clock, and the server's wiring ----------------------------------------------------------------------

def test_a_quiet_read_is_rate_limited_by_the_days_own_log():
    row = lambda t, kind="change", idx="NIFTY": {"t": t + ":00", "kind": kind, "idx": idx}   # noqa: E731
    assert jv.quiet_due("NIFTY", "10:30", []) and not jv.quiet_due("NIFTY", "09:40", [])     # 09:45 on, never the opening
    assert not jv.quiet_due("NIFTY", "15:00", []) and not jv.quiet_due("NIFTY", "10:30", [row("10:05")])
    assert jv.quiet_due("NIFTY", "10:35", [row("10:05")]) and jv.quiet_due("NIFTY", "10:35", [row("10:20", idx="SENSEX")])
    assert not jv.quiet_due("NIFTY", "10:35", [row("10:10", "ask")])          # she asked 25 minutes ago: he has spoken
    six = [row(f"1{h}:00", "quiet") for h in range(0, 3)] + [row(f"1{h}:30", "quiet") for h in range(0, 3)]
    assert not jv.quiet_due("NIFTY", "14:30", six)                            # QUIET_MAX a day


@pytest.fixture
def srv(monkeypatch):
    import time
    from datetime import datetime

    import server
    from chain_live import IST
    def later(store, key, fn, **kw):             # the hook's thread, run in line: its dict lands on the card's voice
        r = fn()
        if isinstance(r, dict):
            store[key] = dict(r, day="2026-11-18", at="13:20")
    monkeypatch.setattr(jv, "later", later)
    for k, v in (("_JVOICE", {}), ("_LAST_LOGGED", {}), ("_JCMD", {}), ("_JPART", {})):
        monkeypatch.setattr(server, k, v)
    fr = dict(FR, live=True, asof="13:19:40")
    monkeypatch.setattr(server, "_JARVIS", {"NIFTY": (None, time.time(), fr)})
    monkeypatch.setattr(server, "_ist", lambda now=None: datetime(2026, 11, 18, 13, 20, 5, tzinfo=IST))
    monkeypatch.setattr(server, "_hold_list", lambda: [])
    monkeypatch.setattr(jv, "_today", lambda: "2026-11-18")
    return server


def test_the_server_gives_the_agent_the_live_frame_and_a_command_door(srv, monkeypatch):
    got = {}

    def agent(card, q, ctx, provider=None, image=None, kind="ask", fall=None):
        got.update(card=card, q=q, ctx=ctx, kind=kind, fall=fall, image=image)
        return {"lines": ["ok"], "provider": "injected", "fell_back": False, "why": None, "tools": ["flow"]}
    monkeypatch.setattr(jv, "agent", agent)
    r = srv._jarvis_cmd("NIFTY", "ask signal is generating check oi flow on 25500 CE and PE", "page")
    assert r["reply"] == jv.THINKING and got["q"] == "signal is generating check oi flow on 25500 CE and PE" and got["kind"] == "ask"
    assert got["card"]["ok"] and got["card"]["flow"].startswith("CVD today") and got["ctx"]["frame"]["mins"][-1] == "13:19"
    assert got["ctx"]["drawn"] == srv.EMPTY_STATE and got["ctx"]["trades"]() == []
    assert T.run("draw_line", {"level": 25300, "frame": "f"}, got["ctx"]) == "done: line 25,300f drawn"
    assert srv._jcmd().state("NIFTY")["lines"][0]["level"] == 25300.0         # on her page's drawn state
    assert srv._jarvis_card("NIFTY")["voice"]["tools"] == ["flow"]            # the page shows what he looked at
    srv._jarvis_look("NIFTY", "what do you see", "QUJD" * 40)
    assert got["image"] == "QUJD" * 40


def test_the_partner_speaks_on_a_turn_a_forming_signal_and_a_quiet_market(srv, monkeypatch):
    said = []

    def agent(card, q, ctx, provider=None, image=None, kind="ask", fall=None):
        said.append((kind, q, fall))
        return {"lines": ["ok"], "provider": "injected", "fell_back": False, "why": None}
    monkeypatch.setattr(jv, "agent", agent)
    live = lambda fr: dict(fr, live=True)                                     # noqa: E731
    srv._jarvis_partner(live(_in_trade("13:02")), "13:19")                    # 17 min in: the 15-minute read
    assert said[-1][0] == "partner" and said[-1][2][0].startswith("IN TRADE BUY from 13:02 · 17 min in") and len(said) == 1
    srv._jarvis_partner(live(_in_trade("13:02")), "13:20")
    assert len(said) == 1                                                     # the same read a minute on: not again
    srv._JPART.clear()
    srv._JPART["2026-11-18|12:20|BUY"] = ("WITH", 13 * 60 + 15)
    srv._jarvis_partner(live(_in_trade("12:20")), "13:19")                    # turned AGAINST, but he spoke 4 minutes ago
    assert len(said) == 1
    srv._jarvis_partner(live(_in_trade("12:20")), "13:26")
    assert len(said) == 2 and "AGAINST" in said[-1][2][0]
    srv._jarvis_partner(live(dict(_in_trade("12:20"), idx="SENSEX")), "13:40")
    assert len(said) == 2                                                     # her plan and her order flow are NIFTY's
    srv._jarvis_partner(live(FR), "13:19")                                    # flat, quiet for hours -- but no AI: silence
    assert len(said) == 2
    monkeypatch.setattr(jv, "key_status", lambda: {"active": "gemini"})
    srv._jarvis_partner(live(FR), "13:19")
    assert said[-1][0] == "quiet" and said[-1][1] == jv.QUIET_Q
    monkeypatch.setattr(jv, "agent", lambda *a, **k: {"lines": ["engine"], "fell_back": True, "why": "cap reached"})
    srv._JVOICE.clear()
    srv._jarvis_partner(live(FR), "13:19")
    assert "NIFTY" not in srv._JVOICE                                         # a quiet read that fell back is not said
    monkeypatch.setattr(jv, "agent", agent)
    armed = live(dict(FR, mins=FR["mins"] + ["13:20"], exec=dict(FR["exec"], state="ARMED")))
    monkeypatch.setattr(jv, "changed", lambda *a: True)
    srv._jarvis_log(armed)
    assert said[-1][0] == "signal" and "ARMED" in said[-1][1] and "forming" in said[-1][1]


def test_in_a_trade_the_partner_may_not_say_a_cut_but_may_quote_the_trade_line():
    """Her signed rule (FABLE-AI-REASONER A): in a trade her exits are the four on the card -- the partner's words never cut."""
    fall = ["IN TRADE BUY · TIGHTEN · the pieces turned against you"]
    r = jv.agent(CARD, "how is my trade?", CTX, provider=script("You could book now, the move is tired."), kind="partner", fall=fall)
    assert r["fell_back"] and r["lines"] == fall and "cut" in str(r["why"])
    ok = jv.agent(CARD, "how is my trade?", CTX, provider=script("TIGHTEN · the pieces turned against you"), kind="partner", fall=fall)
    assert not ok["fell_back"]
    mine = jv.agent(CARD, "should I book?", CTX, provider=script("Booking is your call; the pieces are mixed."))
    assert not mine["fell_back"]                                   # her own question is not the partner speaking


def test_find_models_asks_the_provider_for_its_list_and_adds_v1(_tmp, monkeypatch):
    seen = {}

    def fake(req, timeout=None):
        seen["url"], seen["auth"] = req.full_url, req.get_header("Authorization")
        return io.BytesIO(json.dumps({"data": [{"id": "crow-large"}, {"id": "crow-mini"}]}).encode())
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    r = jv.profile_op({"op": "models", "base_url": "https://api.example.com", "key": "sk-test-0123456789abcdefghij"})
    assert r == {"ok": True, "base_url": "https://api.example.com/v1", "models": ["crow-large", "crow-mini"]}
    assert seen["url"] == "https://api.example.com/v1/models" and seen["auth"] == "Bearer sk-test-0123456789abcdefghij"
    assert "sk-test" not in json.dumps(r)
    assert not jv.profile_op({"op": "models", "base_url": "not a url"})["ok"]


def test_auto_connect_knows_the_provider_by_the_key_picks_the_best_model_and_never_sprays_an_unknown_key(_tmp, monkeypatch):
    sent = []

    def fake(req, timeout=None):
        sent.append(req.full_url)
        if req.full_url.endswith("/models"):
            return io.BytesIO(json.dumps({"data": [{"id": x} for x in ("nomic-embed-text", "llama-3.1-8b-instant",
                                                                          "llama-3.3-70b-instruct:free")]}).encode())
        raise AssertionError("no chat call: the test is injected")
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    monkeypatch.setattr(jv, "test_profile", lambda name=None, provider=None: {"ok": True, "profile": name, "tools": "native", "vision": False})
    r = jv.profile_op({"op": "auto", "key": "rc_live_0123456789abcdef0123456789"})
    assert r["ok"] and r["active"] == "runcrate" and r["auto"]["model"] == "llama-3.3-70b-instruct:free"
    assert sent == ["https://api.runcrate.ai/v1/models"] and "rc_live" not in json.dumps(r)
    sent.clear()
    nv = jv.profile_op({"op": "auto", "key": "nvapi-0123456789abcdef0123456789"})            # A498: an NVIDIA key names NVIDIA
    assert nv["ok"] and nv["active"] == "nvidia" and sent == ["https://integrate.api.nvidia.com/v1/models"]
    sent.clear()
    bad = jv.profile_op({"op": "auto", "key": "sk-0123456789abcdefghijklmnop"})              # sk-: OpenAI? DeepSeek? crowllm?
    assert not bad["ok"] and "won't try it on others" in bad["why"] and sent == []         # never sent anywhere
    ok = jv.profile_op({"op": "auto", "key": "sk-0123456789abcdefghijklmnop", "base_url": "https://crowllm.com/v1", "name": "crowllm"})
    assert ok["ok"] and ok["active"] == "crowllm" and sent == ["https://crowllm.com/v1/models"]


def test_a_failing_ai_hands_the_ask_to_her_next_saved_ai(_tmp, monkeypatch):
    for nm, url in (("crowllm", "https://crowllm.com/v1"), ("groq", "https://api.groq.com/openai/v1")):
        jv.profile_op({"op": "save", "use": nm == "crowllm", "profile": {"name": nm, "kind": "openai_compat", "base_url": url,
                                                                         "model": "m", "key": "sk-test-0123456789abcdefghij"}})
    hit = []

    def fake(req, timeout=None):
        hit.append(req.full_url.split("/")[2])
        if "crowllm" in req.full_url:
            raise urllib.error.HTTPError(req.full_url, 500, "boom", {}, io.BytesIO(b""))
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": "Read: trend up, writers backing it"}}], "usage": {}}).encode())
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    r = jv.agent(CARD, "what's going on?", CTX)
    assert not r["fell_back"] and r["provider"] == "groq" and "crowllm failed" in r["note"] and "groq answered" in r["note"]
    assert hit[0] == "crowllm.com" and "api.groq.com" in hit


def test_a_bada_print_against_her_trade_is_said_once_at_once_and_old_or_her_side_prints_are_not(monkeypatch):
    import server
    said = []
    monkeypatch.setattr(server, "_JBADA", set())
    monkeypatch.setattr(server.jarvis_tools, "open_trade", lambda fr: {"side": "BUY", "m0": "09:35"})
    monkeypatch.setattr(server.jarvis_voice, "later", lambda store, key, fn: said.append(fn))
    monkeypatch.setattr(server, "_jarvis_agent", lambda idx, q, **kw: {"lines": kw["fall"], "q": q})
    out = {"day": "2026-11-19", "ctx": {"bada": [
        {"kind": "E1", "t": 1, "time": "12:35", "p": 25418.1, "side": 1, "lots": 561, "shown": True},     # her side: no
        {"kind": "E1", "t": 2, "time": "12:40", "p": 25410, "side": -1, "lots": 1317, "shown": True},     # against: yes
        {"kind": "E1", "t": 3, "time": "11:00", "p": 25300, "side": -1, "lots": 900, "shown": True}]}}    # old: no
    server._jarvis_bada(out, "12:42", 12 * 60 + 42)
    server._jarvis_bada(out, "12:43", 12 * 60 + 43)
    assert len(said) == 1
    r = said[0]()
    assert r["lines"] == ["BADA PRINT against your BUY: seller 1,317 lots at 25,410f at 12:40"] and r["asked"] == "12:42"
    assert "never suggest a cut" in r["q"]


def test_the_cvd_turn_reads_up_to_the_newest_dext_minute_at_the_live_edge():
    """A463, 19 Nov LIVE: Dext writes a minute after it closes, so the frame's newest minute is empty -- the read must end at
    the last minute WITH Dext (and say so), never call the whole window missing."""
    fr = copy.deepcopy(FR)
    i = len(fr["mins"]) - 1
    full = T.turns(fr, 1)["CVD"]
    fr["delta"][i] = None                                          # the live edge
    fr["delta"][i - 9] = None                                      # and one hole inside
    edge = T.turns(fr, 1)["CVD"]
    assert full[0] is not None and edge[0] is not None and "Dext to" in edge[1] and "1 min without Dext" in edge[1]
    for j in range(i - 20, i + 1):
        fr["delta"][j] = None                                      # Dext really gone: said, never zero
    assert T.turns(fr, 1)["CVD"][0] is None


def test_phone_mode_streams_the_tiny_day_file_and_keeps_his_own_talk_off_the_phone(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "use": True, "profile": {"name": "my phone", "kind": "openai_compat", "phone": True,
                                                          "base_url": "http://192.168.29.23:8080/v1", "model": "Qwen3-4B-Q4_K_M.gguf",
                                                          "key": "pk-test-0123456789abcdefghij"}})
    p = jv._active()
    assert p["phone"] and not p["capped"] and p["timeout_s"] == jv.PHONE_TIMEOUT_S and p["max_tokens"] == jv.PHONE_MAX_TOKENS
    sent = []

    def fake(req, timeout=None):
        body = json.loads(req.data)
        sent.append(body)
        assert body.get("stream") is True
        chunks = ["<think>the last block: calls stopped</think>", "Read: the down-move is ending\n", "For up: short covering"]
        return io.BytesIO("".join("data: " + json.dumps({"choices": [{"delta": {"content": c}}]}) + "\n\n" for c in chunks).encode()
                          + b"data: [DONE]\n\n")
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    r = jv.agent(CARD, "is the down-move ending?", CTX)
    import daybook
    assert not r["fell_back"] and r["lines"][:2] == ["Read: the down-move is ending", "For up: short covering"]
    assert r["lines"][2:] == jv._phone_tail(daybook.sheet(CTX["frame"]))    # A491: code's price / flow / read follow his words
    u = sent[0]["messages"][1]["content"]
    assert u.startswith("/think QUESTION: is the down-move ending?") and "JOURNAL" in u and "STORY SINCE 09:15" in u and "VERDICT: " in u
    assert r["thinking"] == "the last block: calls stopped"                  # A472: his thinking is kept with the answer
    assert "tools" not in sent[0]                                            # no tool loop on a phone
    quiet = jv.agent(CARD, jv.QUIET_Q, CTX, kind="quiet")
    assert quiet["fell_back"] and "phone mode answers your questions only" in quiet["why"] and len(sent) == 1

    def err(req, timeout=None):
        return io.BytesIO(b'data: {"choices":[{"delta":{"content":"ERROR: Model did not respond."}}]}\n\ndata: [DONE]\n\n')
    monkeypatch.setattr(jv.urllib.request, "urlopen", err)
    bad = jv.agent(CARD, "and now?", CTX)
    assert bad["fell_back"] and "Model did not respond" in bad["why"]       # the app's error text is never shown as an answer


def test_phone_mode_sends_think_only_to_qwen_not_to_gemma(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "use": True, "profile": {"name": "my phone", "kind": "openai_compat", "phone": True,
                                                          "base_url": "http://192.168.29.23:8080/v1", "model": "gemma-4-E2B-it.litertlm",
                                                          "key": "pk-test-0123456789abcdefghij"}})
    sent = []

    def fake(req, timeout=None):
        sent.append(json.loads(req.data))
        return io.BytesIO(b'data: {"choices":[{"delta":{"content":"Read: a pause in the leg"}}]}\n\ndata: [DONE]\n\n')
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    r = jv.agent(CARD, "top or pause?", CTX)
    assert not r["fell_back"] and sent[0]["messages"][1]["content"].startswith("QUESTION: top or pause?")


def test_phone_mode_sends_her_screenshot_to_a_phone_model_that_can_see(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "use": True, "profile": {"name": "my phone", "kind": "openai_compat", "phone": True, "vision": True,
                                                          "base_url": "http://192.168.29.23:8080/v1", "model": "gemma-4-E2B-it.litertlm",
                                                          "key": "pk-test-0123456789abcdefghij"}})
    sent = []

    def fake(req, timeout=None):
        sent.append(json.loads(req.data))
        return io.BytesIO(b'data: {"choices":[{"delta":{"content":"[chart] trend up, consolidating under the high"}}]}\n\ndata: [DONE]\n\n')
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    r = jv.agent(CARD, "what do you see?", CTX, image="QUJD" * 40)
    content = sent[0]["messages"][1]["content"]
    assert isinstance(content, list) and content[1]["image_url"]["url"].endswith("QUJD" * 40) and "HER SCREEN" in content[0]["text"]
    assert not r["fell_back"]


def test_the_day_read_is_a_tool_he_can_call(monkeypatch):
    import re
    import daybook
    out = T.run("dayread", {"upto": "11:00"}, CTX).splitlines()
    assert out[2] == "CHAPTERS" and out[-1].startswith("GAPS     ") and "dayread" in T.TOOLS
    assert all(m <= "11:00" for x in out for m in re.findall(r"\d\d:\d\d", x))            # no look-ahead through the tool either
    full = T.run("dayread", {}, CTX).splitlines()                                         # the full day: its tail is never cut
    assert full[-1].startswith("GAPS     ") and any(x.startswith("WHAT WOULD CHANGE IT") for x in full)
    long = ["CHAPTERS"] + ["x" * 100] * 34 + ["WHAT WOULD CHANGE IT  2 of 3 happened", "GAPS     nothing missing"]   # ~3,500 characters
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": "13:20", "lines": long})
    whole = T.run("dayread", {}, CTX)
    assert len(whole) > T.MAX_OUT and whole.splitlines()[-1] == "GAPS     nothing missing"      # the day read is not cut before its end
    assert len(T.run("story", {}, CTX)) <= T.MAX_OUT                                             # every other tool keeps the old cap


def test_a_day_read_ask_prints_the_codes_day_read_under_his_words(_tmp):
    import daybook
    dr = daybook.dayread(FR)["lines"]
    r = jv.agent(CARD, "day read", CTX, provider=script("Read: trend down.\nStory: sellers ran the day."))
    assert not r["fell_back"] and r["lines"] == ["Read: trend down.", "Story: sellers ran the day."] + dr
    bad = jv.agent(CARD, "day read", CTX, provider=script("CE 99,999s", "CE 88,888s"))     # two refused replies
    assert bad["fell_back"] and bad["lines"] == dr                                         # she still gets the read
    plain = jv.agent(CARD, "and now?", CTX, provider=script("Read: trend down."))          # any other ask: no tail
    assert plain["lines"] == ["Read: trend down."]


# ---- her asks in a trade, a number in words, proposed not drawn, her ask first --------------------------------------------

TRADE_CARD = dict(CARD, exec=dict(CARD["exec"], state="IN TRADE", line="HOLD BUY 25,210f · EXITS HIT 0 of 4 · wrong only at 25,181f"))


def test_her_own_ask_in_a_trade_is_held_to_no_cut_in_code_and_the_rewrite_is_told_the_checks_name(_tmp):
    chat = script("You could book half here, the move is tired.", "The pieces are mixed; EXITS HIT 0 of 4 and nothing has turned.")
    r = jv.agent(TRADE_CARD, "should I book?", CTX, provider=chat)
    assert not r["fell_back"] and chat.seen["n"] == 2                 # thrown away once, rewritten, then shown
    told = chat.seen["msgs"][1][-1]["text"]
    assert "Code threw that reply away (fence: in a trade nothing may read as a cut)" in told and "plan's own" in told
    bad = jv.agent(TRADE_CARD, "should I book?", CTX, provider=script("Booking is your call."))
    assert bad["fell_back"] and bad["why"] == jv.CUT_WHY and bad["lines"] == jv.engine_lines(TRADE_CARD)
    assert bad["lines"][0].startswith("HOLD BUY 25,210f")             # she is told the plan's own line instead
    flat = jv.agent(CARD, "should I book?", CTX, provider=script("Booking is your call; the pieces are mixed."))
    assert not flat["fell_back"]                                      # not in a trade: her question is answered freely


def test_a_number_in_words_is_thrown_away_and_the_rewrite_is_told_the_checks_name(_tmp):
    chat = script("The wall is at twenty-five thousand five hundred.", "The wall is the 25500 CE.")
    r = jv.agent(CARD, "where is the wall, 25500 CE?", CTX, provider=chat)
    assert not r["fell_back"] and r["lines"] == ["The wall is the 25500 CE."]
    assert "Code threw that reply away (fence: a number written in words)" in chat.seen["msgs"][1][-1]["text"]
    assert "a number is digits, never spelled out in words" in chat.seen["system"][0]


def test_with_hold_an_action_is_proposed_to_her_and_nothing_is_drawn(_tmp, tmp_path, monkeypatch):
    day, ctx = _day(tmp_path, monkeypatch)
    held = dict(ctx, hold=[])
    out = T.run("draw_line", {"level": 25300, "frame": "f"}, held)
    assert out.startswith("PROPOSED to her, NOT drawn: line 25300f.") and "only if she keeps it" in out
    assert T.run("draw_zone", {"low": 25275, "high": 25355, "frame": "f"}, held).startswith("PROPOSED to her, NOT drawn: zone 25275-25355f.")
    assert T.run("set_watch", {"level": 25150, "frame": "s"}, held).startswith("PROPOSED to her, NOT set: watch 25150s.")
    assert T.run("set_watch", {"condition": "call writers stop"}, held).startswith("PROPOSED to her, NOT set: watch call writers stop.")
    assert T.run("remove_drawn", {"level": 25300}, held).startswith("PROPOSED to her, NOT removed: remove 25300.")
    T.run("draw_line", {"level": 25300, "frame": "f"}, held)                  # the same proposal twice is kept once
    assert held["hold"] == ["line 25300f", "zone 25275-25355f", "watch 25150s", "watch call writers stop", "remove 25300"]
    for line in held["hold"]:                                                 # each is a line of the grammar, as she would type it
        p = jarvis_cmd.parse(line)
        assert p["kind"] in T.HELD and not p.get("error"), line
    assert T.run("set_watch", {"condition": "the moon"}, held).startswith("not done: I don't know how to measure that")
    assert T.run("draw_line", {"level": 25300}, held).startswith("not done:") and len(held["hold"]) == 5
    assert day.state("NIFTY") == {k: [] for k in ("watches", "lines", "zones", "conds", "reads")}   # nothing drawn, nothing set
    assert jarvis_cmd.rows("2026-11-18") == []                                # and nothing written
    for line in held["hold"][:4]:                                             # she keeps them: her page sends the lines
        assert day.apply("NIFTY", line, FR, "page")["ok"], line
    held = dict(ctx, hold=[])
    chat = script([("draw_line", {"level": 25310, "frame": "f"})], "I propose a line at 25,310f: keep it if you want it.")
    r = jv.agent(CARD, "mark 25310 fut", held, provider=chat)
    assert not r["fell_back"] and r["tools"] == ["proposed draw line 25310f"] and held["hold"] == ["line 25310f"]
    assert "PROPOSED to her, NOT drawn" in chat.seen["msgs"][1][2]["results"][0]["text"]
    assert [x["level"] for x in day.state("NIFTY")["lines"]] == [25300.0]     # only the line she kept herself
    assert _log(_tmp)[-1]["tools"] == ["proposed draw line 25310f"]           # the day's log never says he drew it


def test_the_server_holds_his_actions_for_her_page_and_gives_her_ask_the_right_of_way(srv, monkeypatch):
    got = {}

    def agent(card, q, ctx, provider=None, image=None, kind="ask", fall=None):
        got.update(ctx=ctx)
        got["tool"] = T.run("draw_line", {"level": 25300, "frame": "f"}, ctx)
        return {"lines": ["A line at 25,300f."], "provider": "injected", "fell_back": False, "why": None}
    monkeypatch.setattr(jv, "agent", agent)
    r = srv._jarvis_cmd("NIFTY", "ask mark 25300 fut", "page", hold=True)
    v = srv._JVOICE["NIFTY"]
    assert r["hold"] is True and r["reply"] == jv.THINKING and v["pending"] == ["line 25300f"] and v["kind"] == "ask"
    assert got["ctx"]["act"] is None and got["tool"].startswith("PROPOSED to her, NOT drawn")
    assert srv._jcmd().state("NIFTY")["lines"] == []                          # proposed: nothing is on her chart
    kept = srv._jarvis_cmd("NIFTY", v["pending"][0], "page")                  # she keeps it: an ordinary command of hers
    assert kept["reply"] == "line 25,300f drawn" and srv._jcmd().state("NIFTY")["lines"][0]["level"] == 25300.0
    srv._jarvis_look("NIFTY", "what do you see", "QUJD" * 40, hold=True)
    assert srv._JVOICE["NIFTY"]["pending"] == ["line 25300f"] and srv._JVOICE["NIFTY"]["kind"] == "look"
    monkeypatch.setattr(jv, "agent", lambda *a, **k: {"lines": ["ok"], "provider": "injected", "fell_back": False, "why": None})
    srv._jarvis_cmd("NIFTY", "ask anything", "page", hold=True)
    assert srv._JVOICE["NIFTY"]["pending"] == []                              # held, and he proposed nothing
    r = srv._jarvis_cmd("NIFTY", "ask anything", "page")                      # without hold: exactly as before
    assert "hold" not in r and "pending" not in srv._JVOICE["NIFTY"]
    monkeypatch.setattr(jv, "agent", agent)
    srv._jarvis_cmd("NIFTY", "ask mark 25300 fut again", "page")
    assert callable(got["ctx"]["act"]) and "hold" not in got["ctx"] and got["tool"] == "not done: line 25,300f already drawn"
    calls = []
    monkeypatch.setattr(jv, "later", lambda store, key, fn, **kw: calls.append(kw))
    srv._jarvis_cmd("NIFTY", "ask why", "page")
    srv._jarvis_look("NIFTY", "what do you see", "QUJD" * 40)
    srv._jarvis_cmd("NIFTY", "ask why", "telegram")
    assert calls == [{"hers": True}] * 3                                      # her asks: his own talk never takes their answer
    del calls[:]
    srv._jarvis_partner(dict(_in_trade("13:02"), live=True), "13:19")
    assert calls == [{}]                                                      # his own talk keeps the old rule


# ---- after the review: her ask in a trade (the one voice, a marked trade, honest answers), a level never rounded or made up ----

def _marked(state="EXIT", **v):
    """ctx["trades"]: one open marked trade with THE ONE VOICE, as the server's _jarvis_trades gives it."""
    return lambda: [{"trade": {"idx": "NIFTY", "k": 25200.0, "side": "CE", "role": "buy", "t0": "13:02", "p0": 120},
                     "voice": dict({"ok": True, "state": state, "since": "13:15", "l1": "the trend broke",
                                    "l3": "the leg turned against you"}, **v)}]


VOICE_LINE = "THE ONE VOICE on your marked NIFTY 25200 CE buy: EXIT since 13:15 · the trend broke · the leg turned against you"


def test_her_ask_in_a_trade_may_quote_her_marked_trades_one_voice_and_falls_back_to_it_never_to_the_plans_hold(_tmp):
    """The plan's line said HOLD while her marked trade's one voice said EXIT: the answer that quoted the voice was thrown
    away and the plan's HOLD was spoken in its place -- two voices in a trade."""
    ctx = dict(CTX, trades=_marked())
    chat = script([("trade", {})], "Your marked trade's one voice says EXIT since 13:15: the trend broke.")
    r = jv.agent(TRADE_CARD, "what does my trade say, should I get out?", ctx, provider=chat)
    assert not r["fell_back"] and r["lines"] == ["Your marked trade's one voice says EXIT since 13:15: the trend broke."]
    assert "THE ONE VOICE (EXIT > WARN > TIGHTEN > HOLD): EXIT since 13:15" in chat.seen["msgs"][1][2]["results"][0]["text"]
    assert not jv.agent(TRADE_CARD, "and now?", ctx, provider=script("The one voice on your marked trade is EXIT."))["fell_back"]
    chat = script("You should get out now.", "Book half and trail your stop.")
    bad = jv.agent(TRADE_CARD, "should I get out?", ctx, provider=chat)
    assert bad["fell_back"] and bad["why"] == jv.CUT_WHY and bad["lines"] == [VOICE_LINE]   # her trade's own voice, not the plan's
    said = jv.spoken(dict(bad, kind="ask"))
    assert said == "I could not reason on that — fence: in a trade nothing may read as a cut. " + VOICE_LINE + "."
    assert "HOLD" not in said and "HOLD" not in " ".join(bad["lines"])
    told = chat.seen["msgs"][1][-1]["text"]                           # the one rewrite is told the check AND his own words
    assert "(fence: in a trade nothing may read as a cut)" in told and "These words of yours read as that: 'You should get out'." in told
    assert not jv.ASK_CUT.search(jv.CUT_NOTE)                          # (the hint itself passes the check it explains)
    no = jv.agent(TRADE_CARD, "and?", dict(CTX, trades=_marked(ok=False, why="could not check — no fold yet")), provider=script("Trim half."))
    assert no["lines"] == ["THE ONE VOICE on your marked NIFTY 25200 CE buy: could not check — no fold yet"]
    tight = dict(CTX, trades=_marked("TIGHTEN", l1="trail the stop under VWAP"))   # the voice's own line, word for word: quotable
    assert not jv.agent(TRADE_CARD, "and?", tight, provider=script("The one voice says TIGHTEN: trail the stop under VWAP."))["fell_back"]
    assert jv.agent(TRADE_CARD, "and?", tight, provider=script("I would trail your stop up from here."))["fell_back"]
    plan = jv.agent(TRADE_CARD, "should I book?", dict(CTX, trades=lambda: []), provider=script("Book half."))
    assert plan["fell_back"] and plan["lines"] == jv.engine_lines(TRADE_CARD)   # no marked trade: the plan's own line, as before


def test_a_trade_she_marked_outside_the_plan_holds_her_ask_to_no_cut_too(_tmp):
    """The check keyed on the plan's IN TRADE alone: with her own marked trade and the plan flat, "tighten your stop and
    book half" was shown as his answer."""
    adv = "Tighten your stop and book half here; trim the rest."
    assert CARD["exec"]["state"] != "IN TRADE"
    r = jv.agent(CARD, "should I get out?", dict(CTX, trades=_marked("HOLD")), provider=script(adv))
    assert r["fell_back"] and r["why"] == jv.CUT_WHY and r["lines"][0].startswith("THE ONE VOICE on your marked NIFTY 25200 CE buy: HOLD")
    assert not jv.agent(CARD, "should I get out?", dict(CTX, trades=lambda: []), provider=script(adv))["fell_back"]   # flat: free
    assert not jv.agent(CARD, "should I get out?", CTX, provider=script(adv))["fell_back"]                            # (a replay)

    def torn():
        raise OSError("hold record")
    r = jv.agent(CARD, "should I get out?", dict(CTX, trades=torn), provider=script(adv))
    assert r["fell_back"] and r["why"] == jv.CUT_WHY                   # not knowing she is flat is not being flat
    lane = dict(CARD, exec=dict(CARD["exec"], lane={"t": "13:02", "side": "BUY", "m0": "13:02", "x": None, "her": True}))
    assert jv._in_trade(lane) and not jv._in_trade(CARD) and jv._in_trade(TRADE_CARD)       # the card's own lane, when it is hers
    assert not jv._in_trade(dict(CARD, exec=dict(CARD["exec"], lane=dict(lane["exec"]["lane"], x="13:30"))))   # closed: flat
    assert jv.answer(lane, "should I get out?", provider=script_text(adv))["fell_back"]     # the voice without tools reads it too


def script_text(reply):
    """An injected one-call provider (speak / answer): (system, user) -> the reply."""
    return lambda system, user: reply


HONEST = ("Your exits are the plan's own: EXITS HIT 0 of 4.", "None of the four exits on the card has been hit.",
          "I cannot tell which way it breaks; the plan is wrong only at 25,181f.", "Put writers are protecting 25,200s.",
          "The pieces are mixed: call writers reduced their adds in the last 5 min.", "The range is tight and delta and price disagree.",
          "Longs exiting at the 25500 CE is what the strike's flow shows.", "Nothing in the order book reads against the trade.",
          "Call writers cut nothing; put writers stood still.", "I do not call exits. The read: trend down, unconfirmed.",
          "The plan's own in-trade read says EXIT READ: your side is flattening and the other side is building. Advice only.",
          "The other side is cutting, which the plan reads as being paid.", "Nothing has hit: none of the four exits is touched.",
          "The 09:30 BUY signal was the one that exited the earlier SELL.", "calls written where puts are cut",
          "Shorts are getting out above VWAP.", "The book is thin above 25,300f.", "The sellers failed to protect 25,300s.",
          "What would change the read: call writers return and the longs exit.", "The stop is the plan's own at 25,148f.")
ADVICE = ("Tighten your stop and book half here; trim the rest.", "You could book now, the move is tired.", "Booking is your call.",
          "I would tighten here.", "Consider booking partial profits.", "It may be time to exit.", "Best to cut the position.",
          "Take profits at 25,300f.", "Trim half.", "Book.", "Exit the trade if 25,181f breaks.", "Protect your gains with a tighter stop.",
          "Trail your stop to 25,200f.", "Move the stop up.", "You should get out.", "Reduce size here.", "Let's book half.",
          "A partial exit is fine here.", "If the writers turn, exit.", "Do not book yet.", "So cut it.", "Now is when to exit.")


def test_an_honest_answer_to_her_in_a_trade_is_shown_and_only_advice_to_her_is_thrown_away(_tmp):
    """The partner's check (any cut word at all) threw away the market's own description in an answer to HER -- "call
    writers reduced their adds", "the range is tight", "none of the four exits is hit" -- and she heard "I could not reason
    on that". Her asks are held by the same words only where they are said to her."""
    card = dict(CARD, exec=dict(CARD["exec"], state="IN TRADE", line="HOLD BUY 25,210f · EXITS HIT 0 of 4 · wrong only at 25,181f · "
                                "GRADE B 3 lots · OTHER SIDE cutting (being paid)",
                                path=["READ  EXIT READ · my side flattening · other side building", "EXITS  stop 25,181f · VWAP · u2 · 15:10"]))
    own = jv._own_words(card, ["  ROLE: calls written where puts are cut"])
    assert {"EXIT READ", "EXITS", "EXITS HIT 0 of 4", "calls written where puts are cut"} <= set(own)   # a clause without its label
    assert not {"S", "READ", "VWAP", "exit", "cut"} & set(own)        # never a bare label or one lower-case word
    for s in HONEST:
        assert jv._cut(s, own, jv.ASK_CUT) == [], s
    for s in ADVICE:
        assert jv._cut(s, own, jv.ASK_CUT), s
    for s in HONEST[:6]:                                              # through the loop: shown, in one call
        chat = script(s)
        assert not jv.agent(card, "should I get out?", CTX, provider=chat)["fell_back"] and chat.seen["n"] == 1, s
    r = jv.agent(card, "should I get out?", CTX, provider=script("Trim half.", "Consider booking partial profits."))
    assert r["fell_back"] and r["why"] == jv.CUT_WHY and r["lines"][0].startswith("HOLD BUY 25,210f")


def test_phone_mode_holds_her_ask_in_a_trade_and_falls_back_to_the_one_voice(_tmp, monkeypatch):
    jv.profile_op({"op": "save", "use": True, "profile": {"name": "my phone", "kind": "openai_compat", "phone": True,
                                                          "base_url": "http://192.168.29.23:8080/v1", "model": "small-local.gguf",
                                                          "key": "pk-test-0123456789abcdefghij"}})
    say = {"text": "You should get out of this one."}
    monkeypatch.setattr(jv.urllib.request, "urlopen", lambda req, timeout=None: io.BytesIO(
        ("data: " + json.dumps({"choices": [{"delta": {"content": say["text"]}}]}) + "\n\ndata: [DONE]\n\n").encode()))
    r = jv.agent(CARD, "should I get out?", dict(CTX, trades=_marked()))
    assert r["fell_back"] and r["why"] == jv.CUT_WHY and r["lines"] == [VOICE_LINE]
    assert not jv.agent(CARD, "should I get out?", dict(CTX, trades=lambda: []))["fell_back"]   # flat: her question is answered
    say["text"] = "The writers stopped adding and price did not follow."
    assert not jv.agent(CARD, "is it turning?", dict(CTX, trades=_marked()))["fell_back"]


def test_a_level_he_draws_or_proposes_keeps_every_digit(_tmp, tmp_path, monkeypatch):
    """`:g` keeps six digits: 25312.55 was proposed, read back and drawn as 25312.5 -- a level nobody measured."""
    day, ctx = _day(tmp_path, monkeypatch)
    held = dict(ctx, hold=[])
    T.run("draw_line", {"level": 25312.55, "frame": "f"}, held)
    T.run("draw_zone", {"low": 25275.25, "high": 25355.75, "frame": "f"}, held)
    T.run("set_watch", {"level": 25196.65, "frame": "s"}, held)
    T.run("remove_drawn", {"level": 25312.55}, held)
    T.run("draw_line", {"level": 25300.0, "frame": "f"}, held)
    assert held["hold"] == ["line 25312.55f", "zone 25275.25-25355.75f", "watch 25196.65s", "remove 25312.55", "line 25300f"]
    p = [jarvis_cmd.parse(x) for x in held["hold"]]
    assert p[0]["level"] == 25312.55 and (p[1]["lo"], p[1]["hi"]) == (25275.25, 25355.75) and p[2]["level"] == 25196.65
    T.run("draw_line", {"level": 25312.55, "frame": "f"}, ctx)                # without hold: the level on her chart is the level
    assert [x["level"] for x in day.state("NIFTY")["lines"]] == [25312.55]


def test_with_hold_a_level_that_is_written_nowhere_is_not_proposed_and_a_thrown_away_reply_proposes_nothing(srv, _tmp, tmp_path, monkeypatch):
    """Only the grammar read the proposal: a level he made up reached her as voice.pending, one Enter from her chart, even
    under a reply the fence had thrown away."""
    day, ctx = _day(tmp_path, monkeypatch)
    held = dict(ctx, hold=[], drawn={"lines": [{"id": 1, "level": 25441.0, "frame": "f"}], "zones": [], "watches": []})
    chat = script([("draw_line", {"level": 25333, "frame": "f"})], "I could not find that level on the board.")
    r = jv.agent(CARD, "mark the level that matters", held, provider=chat)
    assert "25333" not in json.dumps(CARD) and held["hold"] == [] and r["tools"] == ["draw line 25333f"]
    assert chat.seen["msgs"][1][2]["results"][0]["text"].startswith("not done: nothing is proposed. A level you propose must be one")
    for q, call, line in (("mark 25333 fut", ("draw_line", {"level": 25333, "frame": "f"}), "line 25333f"),        # her question's
                          ("mark the wall", ("draw_line", {"level": 25300, "frame": "s"}), "line 25300s"),         # the board's
                          ("take that line off", ("remove_drawn", {"level": 25441}), "remove 25441"),             # her chart's
                          ("watch the writers", ("set_watch", {"condition": "call writers stop"}), "watch call writers stop")):
        held["hold"].clear()
        jv.agent(CARD, q, held, provider=script([call], "I propose it: keep it if you want it."))
        assert held["hold"] == [line], q
    held["hold"].clear()
    seen = script([("levels", {})], [("draw_zone", {"low": 25275, "high": 25355, "frame": "f"})], "I propose the zone.")
    jv.agent(CARD, "mark the zone", held, provider=seen)
    assert "LVN 25,275–25,355f" in seen.seen["msgs"][1][2]["results"][0]["text"] and held["hold"] == ["zone 25275-25355f"]   # a tool result's
    free = dict(ctx)                                                          # without hold: his draws are exactly as before
    jv.agent(CARD, "mark the level that matters", free, provider=script([("draw_line", {"level": 25333, "frame": "f"})], "Done."))
    assert [x["level"] for x in day.state("NIFTY")["lines"]] == [25333.0]

    def agent(card, q, ctx, provider=None, image=None, kind="ask", fall=None):
        ctx["hold"].append("line 25300f")
        return {"lines": ["HOLD"], "provider": "injected", "fell_back": q == "thrown", "why": "fence: number not in the card" if q == "thrown" else None}
    monkeypatch.setattr(jv, "agent", agent)
    assert srv._jarvis_agent("NIFTY", "kept", hold=True)["pending"] == ["line 25300f"]
    assert srv._jarvis_agent("NIFTY", "thrown", hold=True)["pending"] == []   # an answer she never got proposes nothing


def test_the_log_row_keeps_when_it_was_asked_and_whose_talk_it_is_for_the_restore(_tmp):
    """After a restart his read of her fired watch (row kind "ask") came back as her own ask, with no `asked`."""
    jv.agent(CARD, "My watch fired at 10:20: x. What does it mean?", dict(CTX, tag={"asked": "10:20", "said": "watch"}),
             provider=script("Read: the writers stood still."))
    row = _log(_tmp)[-1]
    assert row["kind"] == "ask" and row["asked"] == "10:20" and row["said"] == "watch"     # the cap still counts it as before
    v = jv.for_card({}, "NIFTY")[0]
    assert v["kind"] == "watch" and v["asked"] == "10:20" and v["restored"] is True and v["say"] == "the writers stood still."
    jv.agent(CARD, "why?", CTX, provider=script("Read: no tag."))             # no tag: nothing of the last call's is left over
    assert "asked" not in _log(_tmp)[-1] and "said" not in _log(_tmp)[-1] and jv._TAG == {}
