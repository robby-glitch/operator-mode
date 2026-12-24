"""jarvis_cmd.py -- THE COMMAND GRAMMAR every face sends text to (Jarvis v3 Task 2): the pure parser on every row of the
contract's table and the refusals, the day's state rebuilt from its file, the watches that fire once, and the server's
routes (GET /api/jarvis/card, GET / POST /api/jarvis/cmd) with `mark` / `flat` reaching her hold record through the SAME
handler the Float posts to. Every DIR is under tmp_path (conftest); the clock is held; no order path exists to test."""
import io
import json
import os
import time
from datetime import datetime

import pytest

import jarvis_cmd
import jarvis_log
import jarvis_voice
import messages
import server
import telegram_out
from chain_live import IST
from test_jarvis_log import CALL, frame
from test_senses_api import _Cap

DAY = "2026-11-02"                                                       # a Monday
REAL_LATER = jarvis_voice.later                                          # conftest makes later a no-op; the wait test stores a voice
P = jarvis_cmd.parse
NO = "I read, I don't place."


def at(h, m, s=0):
    return datetime(2026, 11, 2, h, m, s, tzinfo=IST).timestamp()


# ---- the parser: pure, every grammar row ------------------------------------------------------------------------------

def test_parse_every_row_of_the_grammar():
    assert P("line 22750f") == {"kind": "line", "level": 22750.0, "frame": "f"}
    assert P("line 22,700s") == {"kind": "line", "level": 22700.0, "frame": "s"}
    assert P("zone 22680-22720f") == {"kind": "zone", "lo": 22680.0, "hi": 22720.0, "frame": "f"}
    assert P("zone 22,720 – 22,680s") == {"kind": "zone", "lo": 22680.0, "hi": 22720.0, "frame": "s"}
    assert P("watch 22800s") == {"kind": "watch", "level": 22800.0, "frame": "s"}
    assert P("Watch 22800F") == {"kind": "watch", "level": 22800.0, "frame": "f"}
    assert P("remove 22750") == {"kind": "remove", "level": 22750.0, "frame": None}
    assert P("clear") == {"kind": "clear"} and P("list") == {"kind": "list"}
    assert P("mark NIFTY 23000 PE buy 325") == {"kind": "mark", "idx": "NIFTY", "k": 23000.0, "side": "PE", "role": "buy",
                                                "p0": 325.0, "qty": None}
    assert P("mark SENSEX 74000 CE sell 98.85 qty 150") == {"kind": "mark", "idx": "SENSEX", "k": 74000.0, "side": "CE",
                                                            "role": "sell", "p0": 98.85, "qty": 150}
    assert P("flat") == {"kind": "flat", "idx": None} and P("flat NIFTY") == {"kind": "flat", "idx": "NIFTY"}
    assert P("note RBI 11:00 today") == {"kind": "note", "text": "RBI 11:00 today"}
    assert P("why") == P("why?") == {"kind": "why"}
    assert P("next") == P("what next") == {"kind": "next"}
    assert P("status") == P("now") == {"kind": "status"}
    assert P("wrong when") == P("wrong when?") == {"kind": "wrong"}
    assert P("what if 22800 breaks") == P("if 22800") == {"kind": "whatif", "level": 22800.0, "frame": None}
    assert P("what if 23,043f breaks?") == {"kind": "whatif", "level": 23043.0, "frame": "f"}
    assert P("ask is the floor holding") == {"kind": "ask", "text": "is the floor holding"}
    assert P("replay 2026-10-21 10:30") == {"kind": "replay", "day": "2026-10-21", "upto": "10:30"}


def test_an_order_word_is_refused_and_anything_else_gets_the_grammar():
    for t in ("buy 5 lots", "sell PE", "place order", "square off now", "exit now", "go long here", "1 lot more",
              "note sell above 23000", "mark NIFTY 23000 PE buy 325 5 lots", "note selling above 23000",
              "selling the CE now", "placing orders", "square my position", "squareoff", "go short", "short it",
              "long it", "buying here", "sells", "buys here", "note sells above 23000", "shorting here", "going long",
              "going short", "places an order"):
        assert P(t) == {"kind": "refused", "reply": NO}, t
    # her OI words are never orders: short covering, long unwinding (the review's ruling)
    assert P("note short covering at 23000") == {"kind": "note", "text": "short covering at 23000"}
    assert P("note long unwinding") == {"kind": "note", "text": "long unwinding"}
    assert P("note fresh shorts at 23000") == {"kind": "note", "text": "fresh shorts at 23000"}     # a noun, not a verb
    # a question is not an order, and "lot" is an order word only after a number (the coordinator's resolution)
    assert P("ask what happens if sellers get trapped") == {"kind": "ask", "text": "what happens if sellers get trapped"}
    assert P("note a lot of writing at 23000") == {"kind": "note", "text": "a lot of writing at 23000"}
    assert P("ask should I buy here")["kind"] == "ask" and P("why buy")["kind"] == "help"
    assert P("mark NIFTY 23000 PE long 325") == P("mark NIFTY 23000 PE buy 325")         # long / short name her side too
    for t in ("hello", "", "   "):
        assert P(t)["kind"] == "help"
    assert P("mark NIFTY 23000 PE 325")["kind"] == "mark" and "error" in P("mark NIFTY 23000 PE 325")   # buy or sell named
    assert "error" in P("line 22750") and "error" in P("watch 22800")                  # every level says s or f
    assert jarvis_cmd.for_telegram("/watch@tapemap_x_bot 22800s") == ("NIFTY", "watch 22800s")
    assert jarvis_cmd.for_telegram("SENSEX status") == ("SENSEX", "status")
    assert jarvis_cmd.for_telegram("flat NIFTY") == ("NIFTY", "flat NIFTY")


# ---- the day: persisted, rebuilt, read-only answers from the frame ----------------------------------------------------

FR = frame(timeline=[{"fronts": [{"k": k, "side": s, "state": "BUILDING", "oi": oi} for k, s, oi in
                                 ((22750, "PE", 60.0), (22850, "PE", 90.0), (22900, "PE", 186.0), (23000, "CE", 147.0),
                                  (23100, "CE", 80.0))]}])


def _disk():
    p = os.path.join(jarvis_cmd.DIR, f"cmd_{DAY}.jsonl")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def test_the_drawing_commands_persist_and_a_restart_rebuilds_the_same_state():
    d = jarvis_cmd.Day(DAY)
    a = lambda t, idx="NIFTY", s=0: d.apply(idx, t, FR, "page", now=at(10, 12, s))   # noqa: E731
    assert a("line 22750f")["reply"] == "line 22,750f drawn"
    assert a("zone 22680-22720f")["reply"] == "zone 22,680–22,720f drawn"
    r = a("watch 22800s")
    assert (r["ok"], r["kind"], r["reply"]) == (True, "watch", "watching 22,800s (1 of 10 today)")
    assert r["state"]["watches"] == [{"id": 1, "level": 22800.0, "frame": "s", "set": "10:12", "hit": None}]
    dup = a("watch 22800s")
    assert dup["reply"] == "already watching 22,800s" and not dup["ok"]
    assert a("watch 74000s", "SENSEX")["reply"] == "watching 74,000s (2 of 10 today)"   # 10 a day, every index
    assert a("note RBI 11:00 today")["reply"] == "noted" and d.notes() == ["note 10:12 RBI 11:00 today"]
    assert a("remove 22750")["reply"] == "removed 22,750"
    gone = a("remove 22750")
    assert not gone["ok"] and gone["reply"] == "nothing at 22,750"
    assert a("buy 5 lots")["reply"] == NO
    st = d.state("NIFTY")
    assert st["lines"] == [] and st["zones"] == [{"id": 1, "lo": 22680.0, "hi": 22720.0, "frame": "f", "set": "10:12"}]
    assert a("line 22700s")["state"]["lines"] == [{"id": 2, "level": 22700.0, "frame": "s", "set": "10:12"}]   # ids per day
    assert a("remove 22700s")["ok"]
    rows = _disk()
    assert [r["kind"] for r in rows] == ["line", "zone", "watch", "watch", "watch", "note", "remove", "remove",
                                         "refused", "line", "remove"]                # a refused or failed one too
    assert set(rows[0]) >= {"at", "t", "idx", "kind", "text", "ok", "reply", "src"} and rows[0]["src"] == "page"
    assert rows[8] == dict(rows[8], kind="refused", text="buy 5 lots", ok=False, reply=NO)
    assert jarvis_cmd.Day(DAY).state("NIFTY") == st and jarvis_cmd.Day(DAY).notes() == d.notes()   # anytime-start
    ls = a("list")
    assert ls["lines"] == ["zone 22,680–22,720f · set 10:12", "watch 22,800s · set 10:12"] and len(_disk()) == 11  # not persisted
    assert a("clear")["reply"] == "cleared 2" and d.state("NIFTY") == {"watches": [], "lines": [], "zones": [], "conds": [], "reads": []}
    assert d.state("SENSEX")["watches"][0]["level"] == 74000.0                       # clear is one index's


def test_a_level_with_decimals_is_answered_with_every_digit_she_gave():
    """The check of the joined pair (17 Dec): the replies were built with messages.px, which rounds to one decimal, so
    line 23104.25f was kept exactly and answered "line 23,104.2f drawn" (23104.05f: "23,104f") -- and the page speaks
    that reply. A level she named is printed exactly; a whole level reads as it always did; px itself is untouched."""
    d = jarvis_cmd.Day(DAY)
    a = lambda t: d.apply("NIFTY", t, FR, "page", now=at(10, 12))   # noqa: E731
    assert a("line 23104.25f")["reply"] == "line 23,104.25f drawn"
    assert a("line 23104.05f")["reply"] == "line 23,104.05f drawn"
    assert a("line 23104.25f")["reply"] == "line 23,104.25f already drawn"
    assert a("zone 23104.05-23110.25f")["reply"] == "zone 23,104.05–23,110.25f drawn"
    assert a("zone 23104.05-23110.25f")["reply"] == "zone 23,104.05–23,110.25f already drawn"
    assert a("watch 23104.25s")["reply"] == "watching 23,104.25s (1 of 10 today)"
    assert a("watch 23104.25s")["reply"] == "already watching 23,104.25s"
    assert a("watch 23104.05f")["reply"] == "watching 23,104.05f (2 of 10 today)"
    st = d.state("NIFTY")                                            # kept exactly, as before
    assert [x["level"] for x in st["lines"]] == [23104.25, 23104.05] and [x["level"] for x in st["watches"]] == [23104.25, 23104.05]
    assert (st["zones"][0]["lo"], st["zones"][0]["hi"]) == (23104.05, 23110.25)
    assert a("list")["lines"] == ["line 23,104.25f · set 10:12", "line 23,104.05f · set 10:12", "zone 23,104.05–23,110.25f · set 10:12",
                                  "watch 23,104.25s · set 10:12", "watch 23,104.05f · set 10:12"]
    assert a("line 23104.25")["reply"] == "say s (spot) or f (futures): line 23,104.25s or line 23,104.25f"
    assert a("zone 23104.05-23110.25")["reply"] == "say s (spot) or f (futures): zone 23,104.05-23,110.25s or …f"
    assert a("what if 23104.25f breaks")["reply"].startswith("I don't have 23,104.25f in today's frame")
    assert a("remove 23104.05f")["reply"] == "removed 23,104.05f" and a("remove 23104.05f")["reply"] == "nothing at 23,104.05f"
    assert a("remove 23104.25")["reply"] == "removed 23,104.25"
    assert a("line 22750f")["reply"] == "line 22,750f drawn" and a("line 22799.6s")["reply"] == "line 22,799.6s drawn"   # as before
    assert a("zone 22680-22720f")["reply"] == "zone 22,680–22,720f drawn" and a("watch 22800s")["reply"] == "watching 22,800s (3 of 10 today)"
    assert [jarvis_cmd.exact(v) for v in (22750, 22750.0, 23104.125, 123456.75, None, True)] == ["22,750", "22,750", "23,104.125", "123,456.75", "?", "?"]
    assert jarvis_cmd.px(23104.25) == "23,104.2" and jarvis_cmd.px is jarvis_cmd.messages.px                # the tape's prices: as they were


def test_ten_watches_a_day_then_the_limit_says_so():
    d = jarvis_cmd.Day(DAY)
    for i in range(10):
        assert d.apply("NIFTY", f"watch {22000 + 50 * i}s", None, "cli", now=at(10, 0))["ok"]
    d.apply("NIFTY", "clear", None, "cli", now=at(10, 1))
    r = d.apply("NIFTY", "watch 23000s", None, "cli", now=at(10, 2))
    assert not r["ok"] and r["reply"] == "10 watches today already — the day's limit"


def test_notes_are_capped_at_200_characters_and_10_a_day():
    d = jarvis_cmd.Day(DAY)
    assert d.apply("NIFTY", "note " + "x" * 300, None, "telegram", now=at(10, 0))["ok"]
    assert d.notes()[0] == "note 10:00 " + "x" * 200
    for i in range(9):
        assert d.apply("NIFTY", f"note n{i}", None, "page", now=at(10, 1))["ok"]
    r = d.apply("NIFTY", "note one too many", None, "telegram", now=at(10, 2))
    assert not r["ok"] and r["reply"] == "10 notes today already — the day's limit" and len(d.notes()) == 10
    assert len(jarvis_cmd.Day(DAY).notes()) == 10


def test_the_read_only_commands_answer_from_the_frame_verbatim():
    d = jarvis_cmd.Day(DAY)
    a = lambda t, f=FR: d.apply("NIFTY", t, f, "page", now=at(10, 43))               # noqa: E731
    assert a("why")["lines"] == CALL["why"]
    assert a("next")["lines"] == [CALL["up"], CALL["dn"]]
    assert a("wrong when?")["reply"] == CALL["wrong_line"]
    assert a("status")["lines"] == ["TREND ▼ · since 09:56", "WITH 4 · AGAINST 1 · N 6 · unread 2",
                                    "leg ▼ TREND 103 pts", "health: " + " · ".join(CALL["missing"])]
    fa = frame(call=dict(CALL, action={"said": "HOLD"}), timeline=FR["timeline"])
    assert d.apply("NIFTY", "status", fa, "page", now=at(10, 43))["lines"][0] == "TREND ▼ · since 09:56 · action HOLD"   # Task 4 fix 1
    assert a("what if 23000 breaks")["lines"] == [CALL["up"], "CE wall 23,000s (23,043f) 147L BUILDING"]
    assert a("if 22943f")["lines"] == [CALL["dn"], "PE wall 22,900s (22,943f) 186L BUILDING"]
    assert a("if 22800")["reply"] == "I don't have 22,800 in today's frame; nearest: 22,850s PE, 22,750s PE"
    assert a("if 23100")["lines"] == ["23,100s CE 80L BUILDING · not the first wall ahead: no scenario"]
    ask = a("ask is the floor holding")
    assert ask["reply"] == "voice not configured — the engine's lines:" and ask["lines"] == CALL["why"]
    assert not a("replay 2026-10-21 10:30")["ok"] and "terminal" in a("replay 2026-10-21 10:30")["reply"]
    h = a("hello")
    assert (h["ok"], h["kind"], h["reply"], h["lines"]) == (True, "help", "commands:", jarvis_cmd.HELP)
    bare = frame({"at": "10:42", "word": "HOLD ▼"})                                  # no count, no missing list
    assert a("status", bare)["lines"] == ["HOLD ▼", "could not check — count absent", "leg: none in this frame",
                                          "health: could not check — no missing list in this frame"]
    assert a("status", frame(dict(CALL, missing=[])))["lines"][3] == "health: every source live"   # only on []
    assert "None" not in json.dumps([a(t, bare) for t in ("status", "why", "next", "wrong when")], ensure_ascii=False)
    none = a("why", None)
    assert not none["ok"] and none["reply"] == "could not check — no frame built yet"
    assert _disk() == []                                                             # nothing read-only is persisted
    assert "%" not in json.dumps([a(t) for t in ("why", "next", "status", "wrong when", "if 22800")], ensure_ascii=False)


def test_a_watch_fires_once_on_the_touch_and_writes_its_hit_with_the_card():
    d = jarvis_cmd.Day(DAY)
    d.apply("NIFTY", "watch 22800s", None, "page", now=at(10, 12))
    d.apply("NIFTY", "watch 22900f", None, "page", now=at(10, 12))
    assert d.armed()
    card = lambda: {"word": "TREND ▼", "count": {"with": 4, "against": 1, "N": 5}, "answer": "last answer 10:38 x"}  # noqa: E731
    assert d.check_watches("NIFTY", 22830.0, 22880.0, "11:40", card, now=at(11, 40)) == []   # the first look: no touch yet
    assert d.check_watches("NIFTY", None, None, "11:41", card) == []                  # a missing price is skipped, never a 0
    hits = d.check_watches("NIFTY", 22799.6, 22880.0, "11:42", card, now=at(11, 42))
    assert [(h["id"], h["frame"], h["px"], h["t"]) for h in hits] == [(1, "s", 22799.6, "11:42")]
    assert hits[0]["card"] == card() and hits[0]["kind"] == "watch_hit"
    assert d.check_watches("NIFTY", 22850.0, 22880.0, "11:43", card) == []           # fires once
    assert [h["id"] for h in d.check_watches("NIFTY", 22850.0, 22901.0, "11:44", card)] == [2]   # f: the future's price
    assert d.state("NIFTY")["watches"][0]["hit"] == "11:42" and not d.armed()
    assert [r["kind"] for r in _disk()][-2:] == ["watch_hit", "watch_hit"]
    assert jarvis_cmd.Day(DAY).state("NIFTY") == d.state("NIFTY")                    # a restart keeps the hits
    m = messages.jarvis([], [hits[0]])
    assert d.apply("NIFTY", "list", None, "page", now=at(11, 45))["lines"][0] == "watch 22,800s · hit 11:42 @22,799.6s"
    assert [x["line"] for x in m] == ["11:42  NIFTY  WATCH 22,800s hit @22,799.6s · TREND ▼ · WITH 4 · AGAINST 1 · "
                                      "last answer 10:38 x"]
    assert telegram_out.wants(m[0])                                                    # the hit reaches her phone


# ---- the server: the routes, the hold record, the senses hook, health -------------------------------------------------

class _Post(_Cap):
    def __init__(self, path, body):
        super().__init__(path)
        raw = json.dumps(body).encode()
        self.headers = {"Content-Length": str(len(raw))}
        self.rfile = io.BytesIO(raw)


@pytest.fixture
def srv(monkeypatch):
    clock = {"now": datetime(2026, 11, 2, 10, 42, 30, tzinfo=IST)}
    monkeypatch.setattr(server, "_ist", lambda now=None: clock["now"])
    monkeypatch.setattr(server, "_JARVIS", {})
    monkeypatch.setattr(server, "_JCMD", {})
    monkeypatch.setattr(server, "_MSG", server._msg_fresh())
    monkeypatch.setattr(server, "_HOLD", {"facts": {}, "locks": {}, "trades": [], "trades_day": None, "sigma": {}, "peaks": {}})
    monkeypatch.setattr(server, "_board_clock", lambda: (DAY, "10:42"))
    return clock


def get(path):
    cap = _Cap(path)
    server.Handler.do_GET(cap)
    return cap.sent


def post(path, body):
    cap = _Post(path, body)
    server.Handler.do_POST(cap)
    return cap.sent


def test_the_card_route_serves_the_cached_live_frame_only(srv):
    assert get("/api/jarvis/card?idx=NIFTY") == {"ok": False, "why": "could not check — no frame built yet"}
    server._JARVIS["NIFTY"] = (("NIFTY", DAY, None, False), time.time(), FR)
    c = get("/api/jarvis/card?idx=nifty")
    assert c["ok"] and c["word"] == "TREND ▼" and c["count"]["with"] == 4 and c["watches"] == []
    want = json.loads(json.dumps(jarvis_log.card(FR, [], {"watches": [], "lines": [], "zones": []}, []), default=str))
    skip = ("voice", "brief")                                                       # the server's own (Task 7's voice)
    assert {k: v for k, v in c.items() if k not in skip} == {k: v for k, v in want.items() if k not in skip}
    assert all(k in c for k in skip)
    assert not get("/api/jarvis/card?idx=FINNIFTY")["ok"]


def test_the_cmd_route_draws_a_watch_and_mark_and_flat_reach_her_hold_record(srv):
    r = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "watch 22800s"})
    assert r["ok"] and r["reply"] == "watching 22,800s (1 of 10 today)"
    assert get("/api/jarvis/cmd?idx=NIFTY")["state"]["watches"][0]["level"] == 22800.0
    assert _disk()[0]["src"] == "page"
    m = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "mark NIFTY 23000 PE buy 325 qty 150", "src": "cli"})
    tr = server._hold_trades()
    assert len(tr) == 1 and (tr[0]["idx"], tr[0]["k"], tr[0]["side"], tr[0]["role"], tr[0]["p0"], tr[0]["qty"]) == \
        ("NIFTY", 23000.0, "PE", "long", 325.0, 150)
    assert tr[0]["t0"] == "10:42:30" and tr[0]["src"] == "marked" and tr[0]["via"] == "cmd"   # a live marked trade, by the cmd
    assert m["ok"] and m["reply"] == f"marked NIFTY 23000 PE buy @325 · the voice is on · id {tr[0]['id']}"
    again = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "mark NIFTY 23000 PE buy 330"})
    assert not again["ok"] and tr[0]["id"] in again["reply"] and len(server._hold_trades()) == 1   # her open mark stands
    empty = {"watches": [], "lines": [], "zones": [], "conds": [], "reads": []}
    unk = post("/api/jarvis/cmd", {"idx": "FINNIFTY", "text": "watch 22800s"})
    assert not unk["ok"] and unk["state"] == empty and unk["why"] == unk["reply"]           # the contract's shape, empty
    assert get("/api/jarvis/cmd?idx=FINNIFTY")["state"] == empty
    bad = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "mark FINNIFTY 23000 PE buy 330"})
    assert bad["kind"] == "mark" and not bad["ok"] and bad["reply"].startswith("mark NIFTY|SENSEX|BANKNIFTY")
    srv["now"] = datetime(2026, 11, 2, 11, 42, 5, tzinfo=IST)
    f = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "flat NIFTY"})
    assert f["ok"] and f["reply"] == "flat · receipt 11:42" and server._hold_trades()[0]["exit_t"] == "11:42:05"
    assert not post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "flat"})["ok"]          # nothing open
    assert [r["kind"] for r in _disk()] == ["watch", "mark", "mark", "mark", "flat", "flat"]
    assert _disk()[1]["src"] == "cli" and _disk()[1]["id"] == tr[0]["id"]
    assert post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "buy 5 lots"})["reply"] == NO
    assert len(server._hold_trades()) == 1                                               # an order word touches nothing


def test_the_hold_door_still_marks_through_the_one_handler(srv):
    """The Float's own POST /api/hold/trades runs the handler jarvis_cmd now calls (moved, not copied)."""
    doc = {"op": "mark", "idx": "NIFTY", "k": 23000, "side": "PE", "role": "long", "t0": "10:40:00", "p0": 300, "qty": 75}
    out = post("/api/hold/trades", doc)
    assert out["ok"] and len(out["trades"]) == 1 and "via" not in out["trades"][0]
    r = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "mark NIFTY 23000 PE buy 325"})
    assert not r["ok"] and "already marked" in r["reply"] and len(server._hold_trades()) == 1   # her Float mark wins


def test_the_senses_hook_fires_a_watch_into_the_stream_and_never_raises(srv, monkeypatch):
    post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "watch 22800s"})
    server._JARVIS["NIFTY"] = (("NIFTY", DAY, None, False), time.time(), FR)
    boxes = {"NIFTY": {"spot": 22830.0}}
    server._jarvis_watch(boxes, {}, {})
    boxes["NIFTY"]["spot"] = 22799.0
    server._jarvis_watch(boxes, {}, {})
    hit = [m for m in server._MSG["items"] if m["kind"] == "JARVIS"]
    assert [m["line"] for m in hit] == ["10:42  NIFTY  WATCH 22,800s hit @22,799s · TREND ▼ · WITH 4 · AGAINST 1 · "
                                        "last answer 10:38 22,950s PE ±2 BROKEN"]
    monkeypatch.setattr(jarvis_cmd.Day, "armed", lambda self: 1 / 0)
    server._jarvis_watch(boxes, {}, {})                                                  # a broken watch never stops the pass


def test_health_names_the_code_changed_since_this_process_started(monkeypatch):
    monkeypatch.setattr(server, "_STARTED", time.time() + 10 ** 9)
    assert get("/api/health")["code_changed_since_start"] == {"n": 0, "files": []}
    monkeypatch.setattr(server, "_STARTED", 0.0)
    got = get("/api/health")["code_changed_since_start"]
    assert "server.py" in got["files"] and got["n"] == len(got["files"])
    assert not any(f.startswith("test_") or f == "conftest.py" for f in got["files"])


class _Hdr(_Cap):
    """A handler whose REQUEST headers are a dict and whose sent headers are kept apart (the CORS reads both)."""
    _cors, ALLOW_ORIGIN = server.Handler._cors, server.Handler.ALLOW_ORIGIN

    def __init__(self, path, origin, site=None, body=None):
        super().__init__(path)
        raw = json.dumps(body or {}).encode()
        self.headers = {"Origin": origin, "Content-Length": str(len(raw)), **({"Sec-Fetch-Site": site} if site else {})}
        self.rfile, self.wfile, self.out = io.BytesIO(raw), io.BytesIO(), []

    def send_header(self, k, v):
        self.out.append((k, v))


def test_her_page_and_the_extension_may_call_the_jarvis_routes_across_origins(srv):
    """The page is served from 8787 (localhost or 127.0.0.1) and polls through Vite on 5173; the Dext extension posts from
    its chrome-extension:// origin. Those origins get the CORS answer on the two Jarvis routes (the preflight too); any
    other site gets none, and its cross-site POST is refused. The hold doors keep their own rule."""
    def opt(path, origin):
        cap = _Hdr(path, origin)
        server.Handler.do_OPTIONS(cap)
        return dict(cap.out).get("Access-Control-Allow-Origin")
    for o in ("http://localhost:8787", "http://127.0.0.1:8787", "http://localhost:5173", "chrome-extension://abcdef"):
        assert opt("/api/jarvis/cmd", o) == o and opt("/api/jarvis/card?idx=NIFTY", o) == o
        assert opt("/api/jarvis/page?idx=NIFTY", o) == o                         # A529: the merged page reads 8765 from 8787
        assert opt("/api/jarvis/tick?idx=NIFTY", o) == o                         # spec 2026-11-25 §1a: the 1-s price
    assert opt("/api/jarvis/page?idx=NIFTY", "https://evil.example") is None
    assert opt("/api/jarvis/cmd", "https://evil.example") is None and opt("/api/hold/trades", "http://localhost:8787") is None
    cap = _Hdr("/api/jarvis/card?idx=NIFTY", "http://127.0.0.1:8787")
    server.Handler._json(cap, b"{}")                                                  # the GET's own reply carries it
    assert ("Access-Control-Allow-Origin", "http://127.0.0.1:8787") in cap.out

    def send(origin):
        cap = _Hdr("/api/jarvis/cmd", origin, "cross-site", {"idx": "NIFTY", "text": "watch 22800s"})
        server.Handler.do_POST(cap)
        return cap.sent
    assert send("https://evil.example") == {"ok": False, "why": "refused — a POST from another site"}
    assert send("http://localhost:8787")["reply"] == "watching 22,800s (1 of 10 today)"   # localhost page -> 127.0.0.1 server
    no = _Hdr("/api/jarvis/cmd", "", None, {"idx": "NIFTY", "text": "sell PE"})
    server.Handler.do_POST(no)
    assert no.sent == dict(no.sent, ok=False, kind="refused", reply=NO, why=NO)          # a refusal is a 200 answer, said


def test_a_watch_crossed_while_the_server_was_down_says_could_not_check_once():
    """A restart cannot know a touch it did not see. A watch set before this process (rebuilt from the file) whose price
    is on the other side of its level at the first look says `could not check — gap <set>–<now>` once, never a hit; a
    watch set in this process only remembers its first look (the set-time price is a frame minute old)."""
    d = jarvis_cmd.Day(DAY)
    d.apply("NIFTY", "watch 22800s", FR, "page", now=at(10, 12))                     # spot 22,967.3 when set: above
    d.apply("NIFTY", "watch 23100f", FR, "page", now=at(10, 12))                     # fut 23,010.5 when set: below
    d2 = jarvis_cmd.Day(DAY)                                                          # a restart
    rows = d2.check_watches("NIFTY", 22750.0, 23050.0, "11:40", now=at(11, 40))
    assert [(r["kind"], r["id"], r["gap"]) for r in rows] == [("watch_gap", 1, "10:12–11:40")]   # 23,100f never crossed
    assert d2.check_watches("NIFTY", 22700.0, 23050.0, "11:41") == []               # said once
    st = jarvis_cmd.Day(DAY).state("NIFTY")["watches"]
    assert st[0]["gap"] == "10:12–11:40" and st[0]["hit"] is None and "gap" not in st[1]
    assert [m["line"] for m in messages.jarvis([], rows)] == ["11:40  NIFTY  WATCH 22,800s · could not check — gap 10:12–11:40"]
    d2.apply("NIFTY", "watch 22600s", FR, "page", now=at(11, 42))                   # set in THIS process
    assert d2.check_watches("NIFTY", 22550.0, None, "11:43") == []                  # the first look only remembers


def test_a_watch_first_look_is_the_live_price_not_the_frames_older_one():
    """I6 revert (final review): the senses pass runs every 0.5 s, so the first look is the live price; the frame's price is
    20 s - 3 min older. Frame spot 22,790, `watch 22800s`, live 22,812 at the first look: NO hit (the frame minute's cross is
    not inferred). The real retest at 22,799 is the one hit; a further look at 22,805 does not fire again. A watch set
    exactly at the live price does not fire on its first look either."""
    d = jarvis_cmd.Day(DAY)
    d.apply("NIFTY", "watch 22800s", dict(FR, spot=[22789.0, 22790.0]), "page", now=at(10, 12))
    card = lambda: {"word": "TREND ▲", "count": None, "answer": None}               # noqa: E731
    assert d.check_watches("NIFTY", 22812.0, None, "10:12", card, now=at(10, 12, 1)) == []   # first look: only remembers
    hits = d.check_watches("NIFTY", 22799.0, None, "10:13", card, now=at(10, 13))
    assert [(h["kind"], h["id"], h["px"]) for h in hits] == [("watch_hit", 1, 22799.0)]
    assert d.check_watches("NIFTY", 22805.0, None, "10:14", card) == []              # fires once
    d.apply("NIFTY", "watch 22900s", dict(FR, spot=[22899.0, 22900.0]), "page", now=at(10, 15))   # set exactly at price
    assert d.check_watches("NIFTY", 22900.0, None, "10:15", card) == []              # first look at the level: no hit


def test_a_watch_set_with_no_frame_takes_its_first_price_and_a_failed_write_is_looked_at_again():
    d = jarvis_cmd.Day(DAY)
    d.apply("NIFTY", "watch 22800s", None, "page", now=at(10, 12))                   # no frame yet: no set-time price
    assert d.check_watches("NIFTY", 22850.0, None, "10:13", now=at(10, 13)) == []    # the first price seen is kept
    assert _disk()[-1] == dict(_disk()[-1], kind="watch_px0", id=1, px0=22850.0)
    gone = jarvis_cmd.Day(DAY)                                                        # a restart, the price now below
    assert [r["kind"] for r in gone.check_watches("NIFTY", 22790.0, None, "11:00", now=at(11, 0))] == ["watch_gap"]

    d = jarvis_cmd.Day("2026-11-03")
    d.apply("NIFTY", "watch 23000s", FR, "page", now=at(10, 12))
    d.check_watches("NIFTY", 23020.0, None, "10:13")
    real = d._write

    def full(r):
        raise OSError("disk full")
    d._write = full
    with pytest.raises(OSError):
        d.check_watches("NIFTY", 22990.0, None, "10:14")                              # the touch could not be written
    d._write = real
    assert [h["id"] for h in d.check_watches("NIFTY", 22990.0, None, "10:15")] == [1]   # so the next pass sees it again


# ---- A445: watches in her words ---------------------------------------------------------------------------------------

def _wfr(upto, ce):
    """A live frame whose ladder has calls at each minute 10:00..upto (ce: minute -> lakh at the one strike)."""
    mins = [f"10:{m:02d}" for m in range(0, int(upto[3:]) + 1)]
    return {"ok": True, "mins": mins, "fut": [23000.0] * len(mins),
            "ladder": {t: {"ce": {23000: ce(int(t[3:]))}, "pe": {23000: 50.0}} for t in mins}}


def test_a_worded_watch_echoes_what_it_measures_fires_once_and_survives_a_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(jarvis_cmd, "DIR", str(tmp_path))
    assert P("tell me when the call writers stop") == {"kind": "cwatch", "text": "the call writers stop"}
    assert P("watch 22800")["kind"] == "watch"                     # a bare level is still the level watch (its s / f error)
    writing = lambda m: 100.0 + 2 * m                              # noqa: E731  calls added every minute
    stopped = lambda m: 100.0 + 2 * min(m, 25)                     # noqa: E731  none added after 10:25
    d = jarvis_cmd.Day(DAY)
    r = d.apply("NIFTY", "tell me when the call writers stop", _wfr("10:30", writing), now=at(10, 30))
    assert r["ok"] and r["reply"].startswith("watching: call writers stop") and r["lines"][0].startswith("now: CE +30L")
    assert not d.apply("NIFTY", "watch the moon", None, now=at(10, 30))["ok"]           # refused, says what it can watch
    assert d.check_conds("NIFTY", _wfr("10:30", writing), "10:30") == []
    d2 = jarvis_cmd.Day(DAY)                                       # a restart: the state when set rides in the row
    hit = d2.check_conds("NIFTY", _wfr("10:31", stopped), "10:31")
    assert [h["cond"] for h in hit] == ["calls_stop"] and hit[0]["now"].startswith("CE +30L")
    assert d2.check_conds("NIFTY", _wfr("10:32", stopped), "10:32") == []             # once
    assert jarvis_cmd.Day(DAY).state("NIFTY")["conds"][0]["hit"] == "10:31"
    m = messages.jarvis([], jarvis_cmd.rows(DAY))
    assert [x["word"] for x in m] == ["WATCH call writers stop"]


def test_story_is_a_read_only_command_with_an_optional_upto():
    assert P("story") == {"kind": "story", "upto": None} and P("what's the story so far") == {"kind": "story", "upto": None}
    assert P("story till 12:30") == {"kind": "story", "upto": "12:30"} and P("story till 9:45")["upto"] == "09:45"
    assert "story" not in jarvis_cmd.PERSIST


def test_sheet_is_a_read_only_command_with_an_optional_upto():
    assert P("sheet") == {"kind": "sheet", "upto": None} and P("pieces till 12:50") == {"kind": "sheet", "upto": "12:50"}
    assert "sheet" not in jarvis_cmd.PERSIST


def test_read_is_a_read_only_command_with_an_optional_side_and_upto():
    """A485 her "Display only": the story read on demand; never a skip word."""
    assert P("read") == {"kind": "read", "side": None, "upto": None}
    assert P("read top till 12:50") == {"kind": "read", "side": "SELL", "upto": "12:50"}
    assert P("story read at the bottom") == {"kind": "read", "side": "BUY", "upto": None}
    assert P("read sell")["kind"] == "refused"          # the order-word guard stays in front of everything
    assert "read" not in jarvis_cmd.PERSIST


def test_day_read_is_a_read_only_command_answered_by_code(monkeypatch):
    """A502: the whole day READ by code (daybook.dayread); no AI, so the fence cannot refuse it."""
    import daybook
    assert P("day read") == {"kind": "dayread", "upto": None} and P("read the day") == {"kind": "dayread", "upto": None}
    assert P("day read till 9:45") == {"kind": "dayread", "upto": "09:45"} and P("dayread till 12:55")["upto"] == "12:55"
    assert "dayread" in jarvis_cmd.PERSIST                                             # A506: the minute of each read is kept
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": upto or "12:55", "lines": ["CHAPTERS", "x"]})
    r = jarvis_cmd.Day(DAY).apply("NIFTY", "day read till 12:55", FR, "page", now=at(13, 0, 0))
    assert (r["ok"], r["kind"], r["reply"], r["lines"]) == (True, "dayread", "DAY READ NIFTY up to 12:55", ["CHAPTERS", "x"])
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": False, "why": "could not check — no frame"})
    bad = jarvis_cmd.Day(DAY).apply("NIFTY", "day read", FR, "page", now=at(13, 0, 0))
    assert not bad["ok"] and bad["reply"] == "could not check — no frame"
    assert any("day read" in h for h in jarvis_cmd.HELP)
    assert P("day read and sell 5 lots")["kind"] == "refused"                      # an order word beside it is still refused


def test_day_read_keeps_the_minutes_of_her_reads_and_says_what_changed(monkeypatch):
    """A506: the second read of the day starts with what changed since the first; a look back neither shows nor counts;
    a restart (a new Day over the same log) still knows the reads."""
    import daybook
    now = ["12:55"]
    got = {}
    one = {"prints": [{"time": "11:45", "side": 1, "lots": 319, "p": 25550.0}]}
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": upto or now[0], "lines": ["CHAPTERS"], "facts": one})
    monkeypatch.setattr(daybook, "dayread_changes",
                        lambda fr, since, new, shown=None: got.update(shown=shown) or [f"CHANGED SINCE {since} (your last read)"])
    day = "2026-11-24"                                                                 # its own day: no row from another test
    d = jarvis_cmd.Day(day)
    a = lambda t: d.apply("NIFTY", t, FR, "page", now=at(13, 0, 0))                    # noqa: E731
    first = a("day read")
    assert first["lines"] == ["CHAPTERS"] and first["state"]["reads"] == [{"t": "12:55"}]          # the first read: no block
    now[0] = "14:18"
    back = a("day read till 12:00")                                                                # a look back
    assert back["lines"] == ["CHAPTERS"] and back["state"]["reads"] == [{"t": "12:55"}]
    second = a("day read")
    assert second["reply"] == "DAY READ NIFTY up to 14:18"
    assert second["lines"] == ["CHANGED SINCE 12:55 (your last read)", "CHAPTERS"]
    assert second["state"]["reads"] == [{"t": "12:55"}, {"t": "14:18"}]
    assert got["shown"] == ["11:45|1|319|25550.0"]                                         # what the first read showed her
    assert a("day read")["state"]["reads"] == [{"t": "12:55"}, {"t": "14:18"}]                     # the same minute: listed once
    assert a("clear")["reply"] == "cleared 0"                                            # her reads are not drawings
    assert d.state("NIFTY")["reads"] == [{"t": "12:55"}, {"t": "14:18"}]                           # clear is for lines and watches
    again = jarvis_cmd.Day(day)                                                                    # a restart: rebuilt from the log
    assert again.state("NIFTY")["reads"] == [{"t": "12:55"}, {"t": "14:18"}] and again.state("SENSEX")["reads"] == []
    got.clear()
    now[0] = "14:30"
    again.apply("NIFTY", "day read", FR, "page", now=at(13, 0, 0))
    assert got["shown"] == ["11:45|1|319|25550.0"]                                                 # the restart kept what she was shown
    monkeypatch.setattr(daybook, "dayread_changes", lambda fr, since, new, shown=None: 1 / 0)
    now[0] = "14:45"
    boom = again.apply("NIFTY", "day read", FR, "page", now=at(13, 0, 0))
    assert boom["ok"] and boom["lines"] == ["CHANGED SINCE 14:30: could not compare — ZeroDivisionError", "CHAPTERS"]
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": False, "why": "could not check — no frame"})
    bad = a("day read")
    assert not bad["ok"] and bad["state"]["reads"] == [{"t": "12:55"}, {"t": "14:18"}]            # a failed read is not a read


# ---- the push (GET /api/jarvis/wait) and `hold` on her asks ----

def test_the_wait_route_is_held_until_the_voice_has_a_newer_number_then_serves_the_card(srv, monkeypatch):
    import threading
    monkeypatch.setattr(server, "_JVOICE", {})
    server._JARVIS["NIFTY"] = (("NIFTY", DAY, None, False), time.time(), FR)
    t0 = time.monotonic()
    threading.Timer(0.1, lambda: REAL_LATER(server._JVOICE, "NIFTY", lambda: {
        "lines": ["TREND ▼ since 09:56"], "fell_back": False, "why": None, "kind": "ask"}, hers=True)).start()
    r = get("/api/jarvis/wait?idx=nifty&s=5")                                 # n defaults to -1: nothing seen yet
    assert time.monotonic() - t0 < 4 and r["ok"] and r["changed"] is True     # woken when the voice landed, not by the clock
    n = r["n"]
    assert r["card"] == get("/api/jarvis/card?idx=NIFTY") and r["card"]["voice"]["n"] == n >= 1
    assert r["card"]["voice"]["say"] == "TREND ▼ since 09:56." and r["card"]["voice"]["kind"] == "ask"
    assert get(f"/api/jarvis/wait?idx=NIFTY&n={n}&s=0") == {"ok": True, "changed": False, "n": n}   # s is held to 1..25
    assert time.monotonic() - t0 >= 1
    assert get(f"/api/jarvis/wait?idx=NIFTY&n={n - 1}&s=25")["card"]["voice"]["n"] == n   # behind: at once
    late = get(f"/api/jarvis/wait?idx=NIFTY&n={n + 1000}&s=25")               # a number of another process (a restart): at once
    assert late["changed"] is True and late["n"] == n
    assert get("/api/jarvis/wait?idx=NIFTY&n=x&s=y&")["changed"] is True      # a bad n is -1, a bad s the default
    assert get("/api/jarvis/wait?idx=FINNIFTY")["ok"] is False
    monkeypatch.setattr(server, "JWAIT_S", 0.2)                               # s=nan walked through min / max untouched and the
    t1 = time.monotonic()                                                     # wait never ended: a time that is no number is the default
    assert get(f"/api/jarvis/wait?idx=NIFTY&n={n}&s=nan") == {"ok": True, "changed": False, "n": n}
    assert get(f"/api/jarvis/wait?idx=NIFTY&n={n}&s=inf") == {"ok": True, "changed": False, "n": n} and time.monotonic() - t1 < 5
    server._JARVIS.clear()                                                    # no frame: no card can carry the voice -- the wait
    gone = get("/api/jarvis/wait?idx=NIFTY&n=-1&s=1")                         # looks for one for its seconds, then answers
    assert gone == {"ok": True, "changed": False, "n": 0}                     # unchanged and does NOT use her number up
    server._JARVIS["NIFTY"] = (("NIFTY", DAY, None, False), time.time(), FR)  # the frame is back: the voice is still owed
    back = get(f"/api/jarvis/wait?idx=NIFTY&n={gone['n']}&s=5")
    assert back["changed"] is True and back["n"] == n and back["card"]["voice"]["say"] == "TREND ▼ since 09:56."

    def opt(origin):
        cap = _Hdr("/api/jarvis/wait?idx=NIFTY", origin)
        server.Handler.do_OPTIONS(cap)
        return dict(cap.out).get("Access-Control-Allow-Origin")
    assert opt("http://127.0.0.1:8787") == "http://127.0.0.1:8787" and opt("chrome-extension://abcdef") == "chrome-extension://abcdef"
    assert opt("https://evil.example") is None                                # the card route's own rule


def test_hold_reaches_only_her_asks_and_only_as_a_true_boolean(srv, monkeypatch):
    server._JARVIS["NIFTY"] = (("NIFTY", DAY, None, False), time.time(), FR)
    seen = []
    monkeypatch.setattr(server, "_jarvis_agent", lambda idx, q, **kw: seen.append(kw) or {"lines": ["ok"], "fell_back": False})
    monkeypatch.setattr(jarvis_voice, "later", lambda store, key, fn, **kw: fn())
    r = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "ask mark the high", "hold": True})
    assert r["ok"] and r["kind"] == "ask" and r["hold"] is True and seen[-1] == {"hold": True, "tag": {"asked": r["asked"]}}
    for h in (False, "true", 1, None):
        r = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "ask mark the high", "hold": h})
        assert "hold" not in r and seen[-1] == {"hold": False, "tag": {"asked": r["asked"]}}, h
    r = post("/api/jarvis/cmd", {"idx": "NIFTY", "text": "line 22750f", "hold": True})   # her own command: drawn as ever
    assert r["reply"] == "line 22,750f drawn" and "hold" not in r and len(seen) == 5
    look = post("/api/jarvis/look", {"idx": "NIFTY", "q": "what do you see", "img": "QUJD" * 40, "hold": True})
    assert look["ok"] and look["hold"] is True
    assert seen[-1] == {"image": "QUJD" * 40, "hold": True, "tag": {"asked": look["asked"], "said": "look"}}   # the row's tag
    look = post("/api/jarvis/look", {"idx": "NIFTY", "q": "what do you see", "img": "QUJD" * 40})
    assert "hold" not in look and seen[-1] == {"image": "QUJD" * 40, "hold": False, "tag": {"asked": look["asked"], "said": "look"}}


def test_a_held_wait_is_not_timed_as_service_time(monkeypatch):
    """/api/health publishes http_ms as p50 / p99: a wait held 20 s by design is not the server being slow."""
    monkeypatch.setattr(server.SimpleHTTPRequestHandler, "handle_one_request", lambda self: None)

    class H(server.Handler):
        def __init__(self, path):
            self.path = path
    before = len(server._LAT["http_ms"])
    H("/api/jarvis/wait?idx=NIFTY&n=3&s=20").handle_one_request()
    assert len(server._LAT["http_ms"]) == before
    H("/api/jarvis/card?idx=NIFTY").handle_one_request()
    assert len(server._LAT["http_ms"]) == min(before + 1, server._LAT["http_ms"].maxlen)
