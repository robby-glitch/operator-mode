"""Spec 2026-11-25 §1a: the newest futures tick and the forming minute, for the page's 1-s price."""
import datetime as dt
import json

import jarvis_tick


def _ms(hms, day="2026-11-25"):
    return int(dt.datetime.fromisoformat(f"{day}T{hms}+05:30").timestamp() * 1000)


def test_tick_folds_the_forming_minute():
    jarvis_tick._S.clear()
    jarvis_tick.push([("NIFTY", {"t": _ms("10:00:58"), "ltp": 100.0, "vtt": 1000, "oi": 6500}),
                      ("NIFTY", {"t": _ms("10:01:02"), "ltp": 101.0, "vtt": 1130, "oi": 6500}),
                      ("NIFTY", {"t": _ms("10:01:30"), "ltp": 99.5, "vtt": 1260, "oi": 13000}),
                      ("NIFTY", {"t": _ms("10:01:40"), "ltp": 100.5, "vtt": 1325, "oi": 13000})])
    r = jarvis_tick.reply("NIFTY", 65, ("10:01:35", 99.0), now_ms=_ms("10:01:41"))
    assert r["ok"] and (r["m"], r["o"], r["h"], r["l"], r["c"], r["ltp"]) == ("10:01", 101.0, 101.0, 99.5, 100.5, 100.5)
    assert (r["vol"], r["oi"], r["age_s"], r["basis"], r["spot_t"]) == (5, 200, 1.0, 1.5, "10:01:35")


def test_tick_says_why_when_there_is_none_today():
    jarvis_tick._S.clear()
    assert jarvis_tick.reply("NIFTY", 65, None)["ok"] is False
    jarvis_tick.push([("NIFTY", {"t": _ms("15:29:00", "2026-11-24"), "ltp": 1.0, "vtt": 1, "oi": 1})])
    r = jarvis_tick.reply("NIFTY", 65, None, now_ms=_ms("09:10:00"))
    assert r["ok"] is False and "today" in r["why"]


def test_spot_tail_reads_the_last_chain_row(tmp_path):
    p = tmp_path / "chain.jsonl"
    big = {"strikes": [{"k": i, "ce": {"oi": i}} for i in range(3000)]}
    p.write_text(json.dumps({"ts": "10:00:05", "sec": 1, "spot": 25600.5, **big}) + "\n"
                 + json.dumps({"ts": "10:00:15", "sec": 2, "spot": 25601.25, **big}) + "\n", encoding="utf-8")
    assert jarvis_tick.spot_tail(str(p)) == ("10:00:15", 25601.25)
    assert jarvis_tick.spot_tail(str(tmp_path / "none.jsonl")) is None


def test_first_minute_after_a_start_is_partial_and_a_vtt_reset_never_gives_negative_volume():
    jarvis_tick._S.clear()
    jarvis_tick.push([("NIFTY", {"t": _ms("10:01:10"), "ltp": 100.0, "vtt": 5000, "oi": 6500})])
    r = jarvis_tick.reply("NIFTY", 65, None, now_ms=_ms("10:01:11"))
    assert r["partial"] is True and r["vol"] is None
    jarvis_tick.push([("NIFTY", {"t": _ms("10:02:01"), "ltp": 101.0, "vtt": 40, "oi": 6500})])   # vtt reset (feed reconnect)
    r = jarvis_tick.reply("NIFTY", 65, None, now_ms=_ms("10:02:02"))
    assert r["partial"] is False and r["vol"] is None
    jarvis_tick._S.clear()
    jarvis_tick.push([("NIFTY", {"t": _ms("15:39:50", "2026-11-24"), "ltp": 1.0, "vtt": 9000, "oi": 1}),
                      ("NIFTY", {"t": _ms("09:15:01"), "ltp": 2.0, "vtt": 65, "oi": 1})])               # day roll
    r = jarvis_tick.reply("NIFTY", 65, None, now_ms=_ms("09:15:02"))
    assert r["partial"] is True and r["vol"] is None


def test_spot_tail_ignores_a_half_written_last_row(tmp_path):
    p = tmp_path / "chain.jsonl"
    p.write_bytes(json.dumps({"ts": "10:00:05", "sec": 1, "spot": 25600.5}).encode() + b"\n" + b'{"ts": "10:00:15", "sec": 2, "spot": 256')
    assert jarvis_tick.spot_tail(str(p)) == ("10:00:05", 25600.5)


def test_a_new_minute_has_its_row_the_moment_it_starts():
    jarvis_tick._S.clear()
    jarvis_tick.push([("NIFTY", {"t": _ms("10:01:10"), "ltp": 100.0, "vtt": 5000, "oi": 6500})])
    assert jarvis_tick._S["NIFTY"]["row"]["ltp"] == 100.0
