"""DIN KI KAHANI (kahani.py, jarvis_voice.kahani_read; spec docs/superpowers/specs/2026-12-02-din-ki-kahani-design.md §6),
on the trimmed 2 Dec record: the three frames /api/jarvis served after close and the plan's day rows."""
import copy
import gzip
import json
import os

import pytest

import jarvis_voice as V
import kahani

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "kahani_2026-12-02.json.gz")


@pytest.fixture(scope="module")
def day():
    with gzip.open(FIX, "rt", encoding="utf-8") as f:
        return json.load(f)


def test_the_six_chapters_she_was_shown_are_found_each_within_one_bar(day):
    k = kahani.build(day["frames"], day["rows"], "13:20")
    got = [kahani.M(t) for t in k["chapters"]]
    for want in ("09:15", "10:00", "10:51", "12:17", "13:05", "13:11"):
        assert any(abs(g - kahani.M(want)) <= 3 for g in got), (want, k["chapters"])
    assert k["story"]["since"] == "13:11" and "VWAP 25,753f" in k["story"]["wrong_if"]


def test_nothing_after_upto_is_read(day):
    k = kahani.build(day["frames"], day["rows"], "11:00")
    assert k["upto"] == "11:00"
    assert all(e["t"] <= "11:00" and e["known"] <= "11:00" for e in k["events"])
    assert "10:51" not in k["chapters"]                    # the day low at 10:51 is known only at 11:05
    assert all(b["last"] <= "11:00" for bs in k["bars"].values() for b in bs)
    late = kahani.build(day["frames"], day["rows"], "11:05")
    assert "10:51" in late["chapters"]


def test_a_cut_story_matches_the_same_minutes_of_the_whole_day(day):
    a, b = kahani.build(day["frames"], day["rows"], "12:20"), kahani.build(day["frames"], day["rows"])
    seen = {e["t"]: e for e in b["events"]}
    for e in a["events"]:                                  # a later fact may join an event, never change what was known
        assert e["t"] in seen and set(e["acts"]) <= set(seen[e["t"]]["acts"])


def test_banknifty_starting_late_is_said_not_filled(day):
    k = kahani.build(day["frames"], day["rows"])
    assert any(c.startswith("BANKNIFTY futures recorded from 09:1") for c in k["cant"])
    assert k["bars"]["BANKNIFTY"][0]["t"] >= "09:18"
    assert next(x for x in k["sync"] if x["idx"] == "BANKNIFTY")["from"] >= "09:18"


def test_a_missing_delta_minute_is_cant_see_never_a_zero(day):
    fr = copy.deepcopy(day["frames"])
    i = fr["NIFTY"]["mins"].index("12:17")
    fr["NIFTY"]["delta"][i] = None                         # the day's biggest minute, unread
    k = kahani.build(fr, day["rows"], "13:20")
    assert any("Dext delta not read" in c for c in k["cant"])
    assert not any(e["t"] == "12:17" and "HIT" in e["acts"] for e in k["events"])


def test_no_frame_says_why():
    assert kahani.build({}, ()) == {"ok": False, "why": "can't see · no NIFTY frame"}


def test_the_plan_signals_carry_take_skip_and_their_reasons(day):
    k = kahani.build(day["frames"], day["rows"], "13:20")
    assert [(p["t"], p["plan"]) for p in k["plan"]] == [("09:33", "TAKE"), ("10:24", "SKIP"), ("10:54", "SKIP")]
    assert k["plan"][0]["b_pts"] == pytest.approx(-27.1) and any(w[0] == "x" for w in k["plan"][1]["why"])


def _story(day, monkeypatch):
    monkeypatch.setattr(V, "_KAHANI", {})
    return kahani.build(day["frames"], day["rows"], "13:20")


GOOD = "\n".join(["KAHANI      Buyers own it since 13:11: the 11:42 lower high 25,754f broke and VWAP 25,753f is theirs.",
                  "KYUN 12:17  The day's biggest minute was the buyers' at 25,690f, under VWAP: the floor held.",
                  "GALAT AGAR  a 3-min close back under VWAP 25,753f.",
                  "AGLI LADAI  The 25,700s CE wall ≈25,819f."])


def test_a_kahani_read_inside_the_packet_is_shown_and_cached_for_the_minute(day, monkeypatch):
    k, calls = _story(day, monkeypatch), []
    r = V.kahani_read(k, provider=lambda system, user: calls.append(user) or GOOD)
    assert not r["fell_back"], r["why"]
    assert r["lines"][0].startswith("KAHANI") and len(r["lines"]) == 4 and r["q"] == "kahani NIFTY 2026-12-02 13:20"
    assert "THE STORY NOW (code)" in calls[0] and "CHAPTERS:" in calls[0]
    assert V.kahani_read(k, provider=lambda system, user: 1 / 0) is r and len(calls) == 1   # same minute: no new call


def test_a_number_outside_the_packet_is_rewritten_once_then_withheld(day, monkeypatch):
    k, calls = _story(day, monkeypatch), []
    bad = GOOD.replace("25,690f", "25,612f")
    r = V.kahani_read(k, provider=lambda system, user: calls.append(user) or bad)
    assert len(calls) == 2 and "Code threw your last reply away" in calls[1]
    assert r["fell_back"] and r["lines"] == ["read withheld: " + r["why"]] and "fence" in r["why"]


def test_the_kahani_read_is_never_the_cards_voice(day, monkeypatch):
    V.kahani_read(_story(day, monkeypatch), provider=lambda system, user: GOOD)
    with open(V._path(), encoding="utf-8") as f:
        rows = [json.loads(x) for x in f]
    assert [r["kind"] for r in rows] == ["packet", "kahani"] and rows[1]["idx"] is None
