"""THE MESSAGE STREAM's server half (server._msg_*): the pass writes each message once, a restart rebuilds the same stream,
the voice's turn is one TRADE line even across a restart, a weekend writes nothing, and GET /api/messages serves NOW + the
lines after ?since=. Every writer is under tmp_path (conftest STR_PATHS); the clock is handed in."""
import json
import os
import time
from datetime import datetime

import pytest

import server
from chain_live import IST
from test_senses_api import _Cap

DAY = "2026-10-23"                                             # a Friday
OK = {"ok": True, "missing": [], "text": None}
READ = [{"kind": "mark", "idx": "NIFTY", "t": "09:50", "word": "WAIT", "dir": 0},
        {"kind": "mark", "idx": "NIFTY", "t": "09:55", "word": "LEAN", "dir": -1, "flip": 22800.0, "since": "09:55"},
        {"kind": "event", "idx": "NIFTY", "t": "09:55", "event": "FORM", "dir": -1, "text": "LEAN ▼ bana · FLIP 22,800",
         "en": "the read formed"}]
DECODE = [{"idx": "NIFTY", "T": "09:55", "call": {"text": "▼ leg jaari · 5/7", "kind": "JAARI", "d": 1, "c": 5, "of": 7,
                                                  "signs": ["CVD leg low pe"]},
           "leg": {"d": -1, "ext": {"t": "09:50", "fut": 22790.0, "spot": 22740.0}}, "setups": [],
           "onesided": {"type": "MIXED"}}]


def at(h, m, s=0, day=DAY):
    y, mo, d = (int(x) for x in day.split("-"))
    return datetime(y, mo, d, h, m, s, tzinfo=IST).timestamp()


def _put(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def _disk(day=DAY):
    p = os.path.join(server.MSG_DIR, f"msg_{day}.jsonl")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [json.loads(x) for x in f]


@pytest.fixture(autouse=True)
def _day(tmp_path, monkeypatch):
    monkeypatch.setattr(server, "READ_DIR", str(tmp_path / "read"))
    monkeypatch.setattr(server, "_MSG", server._msg_fresh())
    monkeypatch.setattr(server, "_recording", lambda now=None: OK)
    for day in (DAY, "2026-10-24"):
        _put(os.path.join(server.READ_DIR, f"read_{day}.jsonl"), READ)
        _put(os.path.join(server.DECODE_DIR, f"decode_{day}.jsonl"), DECODE)


def test_the_pass_writes_each_message_once_and_a_restart_rebuilds_the_same_stream(monkeypatch):
    server._msg_pass(at(10, 7))
    rows = _disk()
    assert [r["line"] for r in rows] == ["09:55  NIFTY  WAIT → LEAN ▼ · 5/7 saath · flip 22,800s",
                                         "09:55  NIFTY  ▼ leg jaari · 5/7 saath", "09:55  NIFTY  din MIXED · ▼5/7",
                                         "10:07  HEALTH  TapeMap live · recording ok"]
    assert {r["at"] for r in rows} == {round(at(10, 7), 3)}
    monkeypatch.setattr(server, "_MSG", server._msg_fresh())          # a restart: memory gone, the record stays
    server._msg_pass(at(10, 8))
    assert _disk() == rows
    rep = server._msg_reply(0)
    assert [m["key"] for m in rep["msgs"]] == [r["key"] for r in rows] and rep["asof"] == "10:08:00"
    assert [r["line"] for r in rep["now"]] == ["NIFTY  LEAN ▼ · 5/7 saath · since 09:55", "BANKNIFTY  read abhi nahi",
                                               "SENSEX  read abhi nahi"]
    assert server._msg_reply(at(10, 7))["msgs"] == []


def test_the_route_serves_now_and_the_lines_after_since():
    cap = _Cap("/api/messages?since=0")
    server.Handler.do_GET(cap)
    assert cap.sent["ok"] is False and cap.sent["why"].startswith("could not check")    # before the first pass
    server._msg_pass(at(10, 7))
    for path in ("/api/messages?since=0", "/api/messages?since=abc", "/api/messages"):
        cap = _Cap(path)
        server.Handler.do_GET(cap)
        assert cap.sent["ok"] is True and len(cap.sent["msgs"]) == 4 and len(cap.sent["now"]) == 3
    cap = _Cap(f"/api/messages?since={at(10, 7)}")
    server.Handler.do_GET(cap)
    assert cap.sent["msgs"] == []


def test_a_voice_turn_is_one_trade_line_even_across_a_restart(monkeypatch):
    tr = {"id": "t1", "idx": "NIFTY"}
    v = {"ok": True, "state": "WARN", "d": -1, "trig_t": "11:07", "stop_f": 22780.0,
         "reason": "CE front gave up @ 22,780f · line 22,780f (HOLD v2)"}
    server._msg_voice(tr, v, at(11, 7, 30))
    server._msg_voice(tr, v, at(11, 7, 40))                              # every face's poll: still one line
    monkeypatch.setattr(server, "_MSG", server._msg_fresh())
    server._msg_voice(tr, v, at(11, 8))                                  # a restart while it is still WARN
    server._msg_voice(tr, dict(v, state="HOLD"), at(11, 20))             # HOLD is quiet
    server._msg_voice(tr, dict(v, trig_t="11:30"), at(11, 30, 10))       # a new WARN
    assert [r["line"] for r in _disk()] == ["11:07  TRADE  WARN · CE front gave up @ 22,780f · 5/7 saath · stop 22,780f",
                                            "11:30  TRADE  WARN · CE front gave up @ 22,780f · 5/7 saath · stop 22,780f"]


def test_a_weekend_writes_nothing():
    """24 Oct is a Saturday: a stray DECODE row (the server ran on 25 Oct and logged SAAF_NAHI rows) is not a session."""
    server._msg_pass(at(10, 7, day="2026-10-24"))
    assert _disk("2026-10-24") == []
    rep = server._msg_reply(0)
    assert rep["ok"] is True and rep["msgs"] == [] and rep["now"][0]["line"].startswith("NIFTY  LEAN ▼")


def test_new_lines_reach_the_telegram_queue_once(monkeypatch):
    """server._msg_write hands every NEW message to telegram_out.offer; its subset and freshness gate pick the two that go."""
    import queue
    import telegram_out
    monkeypatch.setattr(telegram_out, "_ON", True)
    monkeypatch.setattr(telegram_out, "_Q", queue.SimpleQueue())
    monkeypatch.setattr(telegram_out, "_SENT", set())
    server._msg_pass(at(10, 0))
    server._msg_pass(at(10, 1))                                          # nothing new: nothing offered
    got = []
    while not telegram_out._Q.empty():
        got.append(telegram_out._Q.get_nowait()["line"])
    assert got == ["09:55  NIFTY  WAIT → LEAN ▼ · 5/7 saath · flip 22,800s", "10:00  HEALTH  TapeMap live · recording ok"]


def test_no_false_recording_nahi_right_after_a_restart(monkeypatch):
    """A103, 26 Oct 09:32 start: no recorder had written its first row yet, so the first pass said RECORDING NAHI · book,
    chain, calls, read, GoCharting, and 09:35 RECORDING OK -- both to her phone. Inside START_GRACE_S of the start a hole is
    not yet knowable: nothing is said, and the warm-up clearing is "TapeMap live", never RECORDING OK."""
    monkeypatch.setattr(server, "_STARTED", time.time())
    rec = lambda *m: (lambda now=None: {"ok": not m, "missing": list(m), "text": None})  # noqa: E731
    monkeypatch.setattr(server, "_recording", rec("book", "chain", "calls", "read", "GoCharting"))
    server._msg_pass(at(9, 32, 40))
    monkeypatch.setattr(server, "_recording", rec("read"))
    server._msg_pass(at(9, 34, 40))                                      # read's first row landed +133 s after the start
    assert [r for r in _disk() if r["kind"] == "HEALTH"] == []
    monkeypatch.setattr(server, "_recording", rec())
    server._msg_pass(at(9, 35))
    assert [r["line"] for r in _disk() if r["kind"] == "HEALTH"] == ["09:35  HEALTH  TapeMap live · recording ok"]


def test_a_hole_still_open_after_the_start_grace_is_said(monkeypatch):
    monkeypatch.setattr(server, "_recording", lambda now=None: {"ok": False, "missing": ["book", "GoCharting"],
                                                                "text": "RECORDING NAHI: book, GoCharting"})
    monkeypatch.setattr(server, "_STARTED", time.time() - server.START_GRACE_S - 1)
    server._msg_pass(at(10, 7))
    assert [(r["word"], r["why"]) for r in _disk() if r["kind"] == "HEALTH"] == [("RECORDING NAHI", "book, GoCharting")]


def test_a_raising_telegram_offer_never_breaks_the_pass(monkeypatch, caplog):
    """offer raising must not skip the pass's HEALTH / NOW update: the lines are already on disk and in memory."""
    import telegram_out

    def boom(*a, **k):
        raise RuntimeError("offer broke")
    monkeypatch.setattr(telegram_out, "offer", boom)
    with caplog.at_level("ERROR", logger="tapemap"):
        server._msg_pass(at(10, 7))
    assert len(_disk()) == 4 and "telegram offer" in caplog.text
    assert server._MSG["health"] == "TapeMap live" and server._msg_reply(0)["asof"] == "10:07:00"


def test_the_pass_computes_todays_read_itself_with_no_screen_and_survives_it_raising(monkeypatch, caplog):
    """Late-start Task 1b: THE READ's marks are written by _read_reply, which only /api/read called; with no screen open no
    mark was written. The pass now calls it as the handler does (today, all enabled indices, live), never for a past day,
    and a failure in it is logged, never the pass's."""
    today = time.strftime("%Y-%m-%d")
    calls = []
    monkeypatch.setattr(server, "_READ_PASS_ERR", None)
    monkeypatch.setattr(server, "_market_hours", lambda d, n, h: d == n and "09:15" <= h < "15:35")   # any weekday
    monkeypatch.setattr(server, "_read_reply", lambda *a: calls.append(a) or {"ok": True})
    server._msg_pass(at(10, 7, day=today))
    assert calls == [(today, None, None)]
    server._msg_pass(at(10, 7))                                          # a past day: no read, no mark
    assert calls == [(today, None, None)]

    def boom(*a):
        raise RuntimeError("read broke")
    monkeypatch.setattr(server, "_read_reply", boom)
    with caplog.at_level("ERROR", logger="tapemap"):
        server._msg_pass(at(10, 8, day=today))
    assert "read pass" in caplog.text and server._msg_reply(0)["asof"] == "10:08:00"
    caplog.clear()
    with caplog.at_level("ERROR", logger="tapemap"):                     # the same failure again: not logged again
        server._msg_pass(at(10, 9, day=today))
    assert "read pass" not in caplog.text and server._msg_reply(0)["asof"] == "10:09:00"


def test_the_pass_does_not_compute_the_read_outside_market_hours(monkeypatch):
    today = time.strftime("%Y-%m-%d")
    calls = []
    monkeypatch.setattr(server, "_read_reply", lambda *a: calls.append(a) or {"ok": True})
    server._msg_pass(at(16, 0, day=today))                               # after the close (the real gate, weekend or not)
    server._msg_pass(at(9, 0, day=today))                                # before the open
    assert calls == []


def test_the_reply_serves_the_stream_in_its_written_order_after_a_late_pass():
    """Late-start Task 1 / final fix M1: a pass that rebuilds the morning (here a 09:32 FLOW line found at 11:44) writes
    after an 11:40 line. The reply serves the stream as written (as before the catch-up work); both clients (the ui-v2
    Float and the Jarvis page) sort by the market minute themselves."""
    import messages
    server._msg_pass(at(11, 40))
    now = messages._msg("11:40", "NIFTY", "FLOW", 1, "◆ PUSH ▲", None, None, None)
    late = messages._bf(messages._msg("09:32", "NIFTY", "FLOW", -1, "◆ PUSH ▼", None, None, None))
    assert len(server._msg_write(DAY, [now], at(11, 41))) == 1
    assert len(server._msg_write(DAY, [late], at(11, 44))) == 1
    ts = [m["t"] for m in server._msg_reply(0)["msgs"]]
    assert ts == [m["t"] for m in server._MSG["items"]] and ts[-2:] == ["11:40", "09:32"]


# ---- late-start Task 6: CATCHING UP, then READY (server._catchup; messages.catchup is tested in test_messages.py) ------

LATE = datetime(2026, 10, 23, 11, 32, 43, tzinfo=IST)                    # the 23 Nov start, on this file's Friday
BLIND = ["Dext footprint missing since 11:34 · newest 1 min blind",
         "speed warm-up: could not check — no rank reference for NIFTY 2026-10-23"]
TAIL = ["Dext footprint missing since 09:16 · newest 141 min blind", BLIND[1],
        "recorded live from 11:32: 09:16–11:32 rebuilt (chain backfill, Dext)"]
WHOLE = [TAIL[2], "NIFTY flow missing 11:43–11:43"]
INERT = {"state": "READY", "waiting": [], "not_rebuilt": [], "ready_at": None, "line": None}


def _late(monkeypatch, since=LATE, **sv):
    """A server that started at `since` whose own flags say `sv` (nothing failed, nothing in but the fut bars)."""
    sv = dict({"fut": True, "jarvis": None, "dext": None, "rank": None}, **sv)
    monkeypatch.setattr(server, "_CATCHUP", server._catchup_fresh(since))
    monkeypatch.setattr(server, "_catchup_sv", lambda idx, d, fr: dict(sv))
    monkeypatch.setattr(server, "_JARVIS", {})
    return sv


def _fr(idx, first, t, word, since, missing):
    return {"ok": True, "day": DAY, "idx": idx, "mins": [first, t] if first != t else [t], "fut": [1.0, 2.0], "spot": [1.0, 2.0],
            "call": {"at": t, "word": word, "since": since, "lean": 0, "count": {"with": 0, "against": 0, "N": 0},
                     "missing": list(missing)}}


def _jarvis_srv(monkeypatch):
    """The Jarvis pass's seams for one index under a handed-in clock: -> (clock, step(h, m, s, frame) = one live build of
    SENSEX then the message pass), with Telegram's queue open."""
    import queue
    import jarvis
    import telegram_out
    clock, box = {"now": LATE}, {}
    monkeypatch.setattr(server, "_ist", lambda now=None: clock["now"])
    for k, v in (("_LAST_LOGGED", {}), ("_JCMD", {}), ("_JVOICE", {}), ("JARVIS_TTL_S", 0)):
        monkeypatch.setattr(server, k, v)
    monkeypatch.setattr(jarvis, "build", lambda day, idx, upto, fill=False: dict(box["fr"], day=day, idx=idx))
    monkeypatch.setattr(telegram_out, "_ON", True)
    monkeypatch.setattr(telegram_out, "_Q", queue.SimpleQueue())
    monkeypatch.setattr(telegram_out, "_SENT", set())

    def step(h, m, s, fr):
        clock["now"], box["fr"] = datetime(2026, 10, 23, h, m, s, tzinfo=IST), fr
        out = server._jarvis_reply({"idx": ["SENSEX"]})
        server._msg_pass(clock["now"].timestamp())
        return out
    return clock, step


def _phone():
    import telegram_out
    got = []
    while not telegram_out._Q.empty():
        got.append(telegram_out._Q.get_nowait()["line"])
    return got


def test_the_23_nov_shape_nothing_of_a_catching_up_index_reaches_her_phone_and_ready_is_said_once(monkeypatch):
    """23 Nov, start 11:32:43: SENSEX's first frame (11:34, blind 8 of 8) said "OPENING" and it went to the stream as a
    live line. Now, until the morning, the flow and the rank reference are in: the frame and the call row carry `catchup`,
    the JARVIS line is written once, quiet, '· catching up' (nothing lost, nothing beeps), a READ line of an index still
    catching up the same; then ONE HEALTH line says READY, the next word is loud, and READY never goes back."""
    import jarvis_log
    _late(monkeypatch)
    _, step = _jarvis_srv(monkeypatch)
    out = step(11, 35, 45, _fr("SENSEX", "11:34", "11:34", "OPENING", "11:34", BLIND))
    assert out["catchup"]["state"] == "CATCHING UP" and out["catchup"]["waiting"] == ["Jarvis subah", "rank ref"]
    assert out["catchup"]["line"] == "CATCHING UP · intezaar: Jarvis subah, rank ref"
    out = step(11, 37, 54, _fr("SENSEX", "09:16", "11:36", "TREND ▼", "11:36", TAIL))
    assert out["catchup"]["waiting"] == ["Dext flow", "rank ref"]
    rows = jarvis_log.read(DAY, "SENSEX")
    assert [r["t"] for r in rows] == ["11:34", "11:36"] and all(r["catchup"]["state"] == "CATCHING UP" for r in rows)
    assert _phone() == ["11:35  HEALTH  TapeMap live · recording ok"]                    # no JARVIS, no READ line
    jv = [r for r in _disk() if r["kind"] == "JARVIS"]
    assert [r["line"] for r in jv] == ["11:34  SENSEX  OPENING · WITH 0 · AGAINST 0 · since 11:34 · catching up",
                                       "11:36  SENSEX  TREND ▼ · WITH 0 · AGAINST 0 · since 11:36 · catching up"]
    assert all(r["quiet"] and r["catchup"] for r in jv)
    rd = [r for r in _disk() if r["kind"] == "READ"]                                     # NIFTY has no frame yet: hushed too
    assert [r["line"] for r in rd] == ["09:55  NIFTY  WAIT → LEAN ▼ · 5/7 saath · flip 22,800s · catching up"] and rd[0]["quiet"]
    assert [r["kind"] for r in _disk() if not r.get("quiet")] == ["LEG", "DIN", "HEALTH"]    # the other lines' rules untouched
    out = step(11, 44, 26, _fr("SENSEX", "09:16", "11:43", "TREND ▼", "11:36", WHOLE))   # every piece in
    assert out["catchup"]["state"] == "READY" and out["catchup"]["ready_at"] == "11:44"
    assert "catchup" not in jarvis_log.read(DAY, "SENSEX")[-1]
    ready = "11:44  HEALTH  SENSEX READY 11:44 · 09:15 se rebuilt · nahi bana: kuch nahi"
    assert _phone() == ["11:43  SENSEX  TREND ▼ · WITH 0 · AGAINST 0 · since 11:36", ready]   # fix wave 1: the standing word
    out = step(11, 45, 27, _fr("SENSEX", "11:44", "11:44", "RANGE", "11:44", BLIND))     # the pieces gone again
    assert out["catchup"]["state"] == "READY" and out["catchup"]["ready_at"] == "11:44"  # READY never goes back
    assert _phone() == ["11:44  SENSEX  RANGE · WITH 0 · AGAINST 0 · since 11:44"]       # the next word is loud
    step(11, 46, 27, _fr("SENSEX", "09:16", "11:45", "RANGE", "11:44", WHOLE))
    assert [r["line"] for r in _disk() if r.get("ev") == "READY"] == [ready] and _phone() == []   # said once this run


def test_a_late_start_with_every_piece_in_is_ready_at_once_and_a_restart_says_ready_again(monkeypatch):
    _late(monkeypatch, since=datetime(2026, 10, 23, 12, 4, 0, tzinfo=IST), jarvis=True, dext=True, rank=True)
    _, step = _jarvis_srv(monkeypatch)
    out = step(12, 5, 30, _fr("SENSEX", "09:15", "12:04", "RANGE", "12:04", WHOLE[:1]))
    assert out["catchup"]["state"] == "READY" and "catchup" not in __import__("jarvis_log").read(DAY, "SENSEX")[0]
    step(12, 6, 30, _fr("SENSEX", "09:15", "12:05", "RANGE", "12:04", WHOLE[:1]))
    one = [r["line"] for r in _disk() if r.get("ev") == "READY" and r["idx"] == "SENSEX"]
    assert one == ["12:05  HEALTH  SENSEX READY 12:05 · 09:15 se rebuilt · nahi bana: kuch nahi"]
    assert [r["line"] for r in _disk() if r["kind"] == "JARVIS"] == ["12:04  SENSEX  RANGE · WITH 0 · AGAINST 0 · since 12:04"]
    _late(monkeypatch, since=datetime(2026, 10, 23, 13, 0, 0, tzinfo=IST), jarvis=True, dext=True, rank=True)   # a restart
    monkeypatch.setattr(server, "_MSG", server._msg_fresh())
    step(13, 1, 30, _fr("SENSEX", "09:15", "13:00", "RANGE", "12:04", WHOLE[:1]))
    assert [r["t"] for r in _disk() if r.get("ev") == "READY" and r["idx"] == "SENSEX"] == ["12:05", "13:01"]


def test_an_on_time_start_changes_nothing(monkeypatch):
    """Decision 2: armed at 09:10 the stream, the frame and the call row are what an unarmed server writes -- no banner,
    no extra message, no hushed line -- whatever the pieces say."""
    import jarvis_log
    rows, real = [], jarvis_log.write
    monkeypatch.setattr(jarvis_log, "write", lambda day, idx, row, kind="call": rows.append((kind, dict(row, at=0)))
                        or real(day, idx, row, kind))
    runs = []
    for since in (None, datetime(2026, 10, 23, 9, 10, 0, tzinfo=IST)):
        del rows[:]
        jarvis_log._SEEN.clear()                                                         # each run writes its own logs
        for p in (jarvis_log._path(DAY), jarvis_log._path(DAY, "state")):
            if os.path.exists(p):
                os.remove(p)
        monkeypatch.setattr(server, "_MSG", server._msg_fresh())
        _late(monkeypatch, since=since)
        _, step = _jarvis_srv(monkeypatch)
        out = step(10, 7, 0, _fr("SENSEX", "10:06", "10:06", "OPENING", "10:06", BLIND))
        assert "catchup" not in out and dict(server._catchup("SENSEX"), since=None) == dict(INERT, since=None)
        runs.append((out, list(rows), [{k: v for k, v in r.items() if k != "at"} for r in server._msg_reply(0)["msgs"]], _phone()))
        os.remove(os.path.join(server.MSG_DIR, f"msg_{DAY}.jsonl"))
    assert runs[0] == runs[1] and len(runs[0][2]) == 5 and not any(m.get("quiet") for m in runs[0][2])
    assert runs[0][3] == ["10:06  SENSEX  OPENING · WITH 0 · AGAINST 0 · since 10:06", "10:07  HEALTH  TapeMap live · recording ok"]


def test_a_status_that_raises_is_ready_and_logged_once(monkeypatch, caplog):
    """Decision 5 (fail-open): the status function raising never hides the tool: the index is READY, nothing is hushed, no
    READY line is said, and the error is logged once, not every pass."""
    import messages
    _late(monkeypatch)

    def boom(*a, **k):
        raise RuntimeError("status broke")
    monkeypatch.setattr(messages, "catchup", boom)
    with caplog.at_level("ERROR", logger="tapemap"):
        server._msg_pass(at(11, 36))
        server._msg_pass(at(11, 37))
    assert caplog.text.count("catch-up NIFTY") == 1 and "status broke" in caplog.text
    assert server._catchup("NIFTY", now=at(11, 38))["state"] == "READY"
    assert not any(r.get("quiet") or r.get("ev") == "READY" for r in _disk()) and len(_disk()) == 4


def test_health_carries_the_status_per_index_and_the_card_says_who_is_catching_up(monkeypatch):
    import instruments
    _late(monkeypatch)
    clock, step = _jarvis_srv(monkeypatch)
    step(11, 37, 54, _fr("SENSEX", "09:16", "11:36", "TREND ▼", "11:36", TAIL))
    cap = _Cap("/api/health")
    server.Handler.do_GET(cap)
    cu = cap.sent["catchup"]
    assert sorted(cu) == sorted(instruments.ENABLED) and cu["SENSEX"]["waiting"] == ["Dext flow", "rank ref"]
    assert cu["NIFTY"] == {"state": "CATCHING UP", "waiting": ["Jarvis subah", "Dext flow", "rank ref"], "not_rebuilt": [],
                           "since": "11:32", "ready_at": None,
                           "line": "CATCHING UP · intezaar: Jarvis subah, Dext flow, rank ref"}
    card = server._jarvis_card("SENSEX")
    assert card["ok"] and card["catchup"]["state"] == "CATCHING UP"
    assert card["catchup"]["line"] == ("CATCHING UP · intezaar: NIFTY Jarvis subah, Dext flow, rank ref · BANKNIFTY Jarvis "
                                       "subah, Dext flow, rank ref · SENSEX Dext flow, rank ref")
    for i in instruments.ENABLED:                                                        # every index READY: no line
        server._CATCHUP["st"][i] = dict(INERT, since="11:32", ready_at="11:45", line="READY 11:45")
    assert "catchup" not in server._jarvis_card("SENSEX")


def test_a_ready_line_is_not_the_recording_checks_last_word_after_a_restart(monkeypatch):
    """HEALTH's own memory (RECORDING NAHI -> RECORDING OK) is seeded from the day's last HEALTH line at a restart: a READY
    line written after RECORDING NAHI must not stand in for it, or the clearing would never be said."""
    import messages
    monkeypatch.setattr(server, "_STARTED", time.time() - server.START_GRACE_S - 1)
    monkeypatch.setattr(server, "_recording", lambda now=None: {"ok": False, "missing": ["Dext"], "text": "RECORDING NAHI: Dext"})
    server._msg_pass(at(11, 38))
    st = messages.catchup("11:32", "11:39", "09:15", [], {"fut": True, "jarvis": True, "dext": "Dext bridge juda nahi", "rank": True})
    assert len(server._msg_write(DAY, [messages.ready("NIFTY", st)], at(11, 39))) == 1
    monkeypatch.setattr(server, "_MSG", server._msg_fresh())                             # a restart
    monkeypatch.setattr(server, "_recording", lambda now=None: OK)
    server._msg_pass(at(11, 45))
    assert [r["word"] for r in _disk() if r["kind"] == "HEALTH"] == ["RECORDING NAHI", "NIFTY READY 11:39", "RECORDING OK"]


def test_the_servers_flags_name_each_piece_in_waited_for_or_failed(monkeypatch):
    """server._catchup_sv: each piece from state the server already has -- True in, None not yet, a str when the code path
    that owns it said failed / not available (so nothing is waited for that cannot come). No fetch, no thread."""
    import feed_health
    import threading
    d = datetime(2026, 10, 23, 11, 40, 0, tzinfo=IST)
    monkeypatch.setattr(server, "_CATCHUP", server._catchup_fresh(LATE))
    monkeypatch.setattr(server, "_PAYLOADS", {"NIFTY": {"session": {"day": {}}}, "SENSEX": {"session": None, "payload": json.dumps(
        {"live_error": "starting up — resolving…"}).encode()}, "BANKNIFTY": {"session": None, "payload": json.dumps(
            {"live_error": "no bars yet for 2026-10-23"}).encode()}})
    monkeypatch.setattr(server, "_JPASS", {"failed": {}})
    monkeypatch.setattr(server, "_POLLER", None)
    monkeypatch.setattr(server, "_V2", dict(server._V2, ref={}))
    monkeypatch.setattr(server, "_HS", {"day": None, "upto": None, "inp": {}, "logged": None})
    monkeypatch.setattr(feed_health, "last_post", lambda day: d.timestamp() - 30)        # the Dext bridge is posting
    sv = server._catchup_sv("NIFTY", d, None)
    assert sv == {"fut": True, "jarvis": None, "dext": None, "rank": None, "plan": None, "hs": None}
    assert server._catchup_sv("SENSEX", d, None) == {"fut": None, "jarvis": None, "dext": None, "rank": None}   # NIFTY's flow
    bn = server._catchup_sv("BANKNIFTY", d, None)                                        # no Dext flow: never waited for
    assert bn == {"fut": "no bars yet for 2026-10-23", "jarvis": None, "dext": "is index ka Dext flow nahi hota",
                  "rank": "flow yardstick nahi"}
    monkeypatch.setattr(feed_health, "last_post", lambda day: None)                      # the bridge is not connected:
    assert server._catchup_sv("NIFTY", d, None)["dext"] is None                          # fix wave 1: still waited for
    server._JPASS["failed"]["NIFTY"] = "could not check — the last build failed at 11:39: KeyError"
    server._V2["ref"][("NIFTY", DAY)] = (None, None, "could not check — the rank_ref build failed: boom")
    server._HS.update(day=DAY, upto=700)                                                 # a pass ran, NIFTY's read did not
    sv = server._catchup_sv("NIFTY", d, {"exec": {"ok": False, "why": "could not check — the plan failed (KeyError)"}})
    assert sv == {"fut": True, "jarvis": "the last build failed at 11:39: KeyError", "dext": None,
                  "rank": "the rank_ref build failed: boom", "plan": "the plan failed (KeyError)",
                  "hs": "pass chala, NIFTY ka read nahi bana"}
    server._HS["inp"]["NIFTY"] = {}
    assert server._catchup_sv("NIFTY", d, {"exec": {"ok": True}})["plan"] is True and server._catchup_sv("NIFTY", d, None)["hs"] is True

    class St:
        minutes = {"11:33": {}}

    class Poller:
        _backfilled, states = {"SENSEX"}, {"SENSEX": St}
    monkeypatch.setattr(server, "_POLLER", Poller)                                       # kicked, its thread gone, no morning
    assert server._catchup_sv("SENSEX", d, None)["jarvis"] == "chain backfill ne subah nahi di"
    St.minutes = {"09:15": {}, "11:33": {}}                                              # the morning is in the grid
    assert server._catchup_sv("SENSEX", d, None)["jarvis"] is None
    St.minutes, go = {"11:33": {}}, threading.Event()
    th = threading.Thread(target=go.wait, args=(5,), name="backfill-SENSEX")             # still fetching: waited for
    th.start()
    try:
        assert server._catchup_sv("SENSEX", d, None)["jarvis"] is None
    finally:
        go.set()
        th.join()


# ---- late-start fix wave 1 ------------------------------------------------------------------------------------------

def test_the_catchup_block_raising_leaves_the_pass_as_before_and_logs_once(monkeypatch, caplog):
    """Fix wave 1 (2): anything in the pass's catch-up block raising -> the pass writes its other lines exactly as before
    Task 6 (nothing hushed, no READY), and the error is logged once per distinct text, not every minute."""
    _late(monkeypatch)

    def boom(now=None):
        raise RuntimeError("wiring broke")
    monkeypatch.setattr(server, "_catchup_all", boom)
    with caplog.at_level("ERROR", logger="tapemap"):
        server._msg_pass(at(11, 36))
        server._msg_pass(at(11, 37))
    assert caplog.text.count("catch-up pass") == 1 and "wiring broke" in caplog.text
    rows = _disk()
    assert [r["kind"] for r in rows] == ["READ", "LEG", "DIN", "HEALTH"] and not any(r.get("quiet") for r in rows)


def test_an_index_whose_piece_never_arrives_is_ready_at_the_backstop(monkeypatch):
    """Fix wave 1 (6): nothing can stay CATCHING UP all day -- no frame, no flow, ever: READY at the backstop, its line said,
    every waited-for piece named."""
    import messages
    _late(monkeypatch)
    server._msg_pass(at(11, 40))
    assert server._catchup("NIFTY", now=at(11, 40))["state"] == "CATCHING UP"
    server._msg_pass(at(11, 52, 30))
    st = server._CATCHUP["st"]["NIFTY"]
    assert st["state"] == "READY" and st["ready_at"] == "11:52" and st["waiting"] == []
    assert st["not_rebuilt"] == ["Jarvis subah: 20 min mein nahi aaya", "Dext flow: 11:52 tak nahi aaya",
                                 f"rank ref: {messages.CATCHUP_MAX_M} min mein nahi aaya"]
    assert [r["word"] for r in _disk() if r.get("ev") == "READY"] == [f"{i} READY 11:52" for i in ("NIFTY", "BANKNIFTY", "SENSEX")]


def test_dext_arriving_after_a_backstop_ready_is_said_once(monkeypatch):
    """Fix wave 1 (3): READY at the backstop with the Dext flow given up, then the flow arrives: ONE HEALTH line for that
    index, to her phone, never twice in the run; it is not the recording check's word after a restart."""
    _late(monkeypatch)
    _, step = _jarvis_srv(monkeypatch)
    blind = ["Dext footprint missing since 09:16 · newest 141 min blind", TAIL[2]]
    step(11, 40, 30, _fr("SENSEX", "09:16", "11:39", "TREND ▼", "11:36", blind))
    step(11, 52, 30, _fr("SENSEX", "09:16", "11:51", "TREND ▼", "11:36", blind))
    assert server._CATCHUP["st"]["SENSEX"]["not_rebuilt"] == ["Dext flow: 11:52 tak nahi aaya"]
    _phone()
    step(11, 53, 30, _fr("SENSEX", "09:16", "11:52", "TREND ▼", "11:36", blind))            # still blind: nothing
    assert not any("aa gaya" in x for x in _phone())
    step(11, 56, 30, _fr("SENSEX", "09:16", "11:55", "TREND ▼", "11:36", WHOLE))
    assert [x for x in _phone() if "aa gaya" in x] == ["11:56  HEALTH  Dext flow aa gaya 11:56 · SENSEX · ab poora"]
    step(11, 57, 30, _fr("SENSEX", "09:16", "11:56", "TREND ▼", "11:36", WHOLE))
    assert not any("aa gaya" in x for x in _phone())
    assert [r["line"] for r in _disk() if r.get("ev") == "DEXT"] == ["11:56  HEALTH  Dext flow aa gaya 11:56 · SENSEX · ab poora"]
    monkeypatch.setattr(server, "_MSG", server._msg_fresh())                               # a restart: the seed skips it
    with server._MSG_LOCK:
        server._msg_load(DAY)
    assert server._MSG["health"] == "TapeMap live"
