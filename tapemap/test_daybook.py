"""A464 THE DAY FILE: daybook.day on the 18 Nov 13:20 fixture -- every number TapeMap's own, nothing after `upto`, a missing
value null and said, compact sized for a 4k-token model."""
import copy
import gzip
import json
import os
import re

import daybook

HERE = os.path.dirname(os.path.abspath(__file__))
with gzip.open(os.path.join(HERE, "fixtures", "jarvis_agent_NIFTY_2026-11-18_1320.json.gz"), "rt", encoding="utf-8") as f:
    FR = json.load(f)["frame"]


def test_the_day_file_stops_at_upto_and_never_leaks_a_later_minute():
    d = daybook.day(FR, "12:45")
    assert d["ok"] and d["upto"] == "12:45" and d["now"]["time"] == "12:45"
    assert all(b["t"] <= "12:45" for b in d["blocks_15min"])
    for e in d["events"]:
        assert e["t"] <= "12:45" and all(m <= "12:45" for m in re.findall(r"\d\d:\d\d", e["text"])), e
    assert d["now"]["day_low_f"][1] <= "12:45"


def test_a_missing_dext_minute_is_null_and_said_never_zero():
    fr = copy.deepcopy(FR)
    i = fr["mins"].index("13:10")
    fr["delta"][i] = None
    d = daybook.day(fr)
    assert any("Dext delta missing on 1" in m for m in d["missing"])
    fr["delta"] = [None] * len(fr["delta"])
    d = daybook.day(fr)
    assert all(b["delta_lots"] is None for b in d["blocks_15min"])


def test_compact_fits_a_small_local_model_and_keeps_the_writers_and_flow():
    d = daybook.day(FR, compact=True)
    assert len(json.dumps(d)) < 8000 and "blocks_30min" in d and len(d["events"]) <= 12
    assert d["writers_now_near_atm"] and {"calls_chg15", "puts_chg15"} <= set(d["writers_now_near_atm"][0])
    assert {"delta_lots", "cvd_end", "oi_word", "calls_added_lakh", "puts_added_lakh"} <= set(d["blocks_30min"][-1])
    assert not daybook.day({"ok": False, "why": "x"})["ok"]


def test_the_story_is_chapters_at_known_swings_with_no_look_ahead():
    s = daybook.story(FR, "13:10")
    assert s["ok"] and s["upto"] == "13:10" and s["chapters"]
    assert all(ch["to_t"] <= "13:10" for ch in s["chapters"]) and s["chapters"][-1]["to_t"] == "13:10"
    for ch in s["chapters"]:
        assert all(m <= "13:10" for m in re.findall(r"\d\d:\d\d", ch["line"])), ch["line"]
        assert ("writers" in ch["line"]) and ("→" in ch["line"])
    pv = [p for p in FR["pivots"] if p["known"] > "13:10"]
    assert all(p["t"] not in {ch["to_t"] for ch in s["chapters"][:-1]} or p["known"] <= "13:10" for p in pv)
    assert s["lines"][0].startswith("NIFTY")


def test_the_reading_sheet_states_six_pieces_and_a_verdict_with_no_look_ahead():
    sh = daybook.sheet(FR, "13:10")
    assert sh["ok"] and sh["upto"] == "13:10"
    assert set(sh["pieces"]) == {"price", "flow", "futures_oi", "writers", "levels", "setup"}
    assert sh["read"][-1].startswith("VERDICT: ")
    lines = daybook.sheet_lines(sh)
    assert [x.split()[0] for x in lines[1:]] == ["PRICE", "FLOW", "FUT", "WRITERS", "LEVELS", "SETUP", "READ"]
    for x in lines:
        assert all(m <= "13:10" for m in re.findall(r"\d\d:\d\d", x)), x
    assert not daybook.sheet({"ok": True, "mins": ["09:15"], "fut": [1.0]})["ok"]        # under 15 minutes: said


def test_a_big_push_that_barely_moves_price_is_absorbed_not_followed():
    """A478: 20 Nov 13:04 read -536 lots for -2 pts as FOLLOWED (sign only). Followed must also pay today's typical pts/lot."""
    n = 46
    fr = {"ok": True, "mins": [f"{9 + (15 + k) // 60:02d}:{(15 + k) % 60:02d}" for k in range(n)],
          "fut": [100.0 + k for k in range(31)] + [130.0] * 14 + [129.0], "delta": [10.0] * 30 + [0.0] * 15 + [-600.0]}
    sh = daybook.sheet(fr)
    assert sh["ok"] and sh["pieces"]["flow"]["follow"] is False, sh["pieces"]["flow"]
    fr["fut"][-1] = 60.0                                     # the same push dropping 70 pts (0.12 a lot, typical 0.1): followed
    assert daybook.sheet(fr)["pieces"]["flow"]["follow"] is True


def test_accept_reads_her_3min_closes_against_a_range():
    """Story read, the map: accepted = every 3-min close since the break stayed outside; rejected = one came back."""
    assert daybook._accept([("09:47", 100.0), ("09:50", 101.0)], 105.0, 95.0) == ("INSIDE", 0, None)
    assert daybook._accept([("09:47", 100.0), ("09:50", 106.0), ("09:53", 107.0)], 105.0, 95.0) == ("ACCEPTED", 1, "09:50")
    assert daybook._accept([("09:50", 106.0), ("09:53", 104.0)], 105.0, 95.0) == ("REJECTED", 1, "09:53")
    assert daybook._accept([("09:50", 106.0), ("09:53", 104.0), ("09:56", 94.0)], 105.0, 95.0) == ("ACCEPTED", -1, "09:56")


def test_map_at_states_the_open_acceptance_next_level_and_expectation():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    i = fr["mins"].index("13:10")
    m = daybook.map_at(fr, i)
    assert set(m) >= {"open", "value", "accept", "first15", "move", "next", "way", "reached", "range", "adr", "band", "expect", "missing"}
    assert m["accept"]["status"] in ("INSIDE", "ACCEPTED", "REJECTED")
    assert m["expect"].startswith(("rotation inside value", "a trend", "a move to value's other edge", "no expectation yet"))
    assert m["adr"] == 300.0


def test_map_at_is_causal():
    """Story read: nothing after minute i may change the map at i."""
    a = copy.deepcopy(FR)
    a["adr"] = 300.0
    i = a["mins"].index("13:10")
    b = copy.deepcopy(a)
    for k in ("fut", "fhi", "flo"):
        if b.get(k):
            b[k][i + 1:] = [1.0] * (len(b[k]) - i - 1)
    assert daybook.map_at(a, i) == daybook.map_at(b, i)


def test_map_at_says_what_it_could_not_check_instead_of_raising():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    i = fr["mins"].index("13:10")
    for k in ("fut", "fhi", "flo"):
        if fr.get(k):
            fr[k][i] = None
    del fr["ctx"]["vp"]
    m = daybook.map_at(fr, i)
    assert m["accept"]["status"] is None
    assert any("value area" in x for x in m["missing"])


def test_map_at_trend_needs_acceptance_to_agree_with_the_direction():
    n = 76
    mins = [f"{9 + (15 + k) // 60:02d}:{(15 + k) % 60:02d}" for k in range(n)]
    fut = [100.0 if k < 30 else 110.0 for k in range(n)]
    fr = {"mins": mins, "fut": fut, "fhi": list(fut), "flo": list(fut), "adr": 50.0,
          "ctx": {"vp": {"vah": 105.0, "val": 95.0, "poc": 100.0}, "levels": {"PDH": 120.0}},
          "mstate": [{"conf": True, "dir": 1} for _ in range(n)]}
    m = daybook.map_at(fr, n - 1)
    assert m["accept"]["status"] == "ACCEPTED" and m["accept"]["side"] == 1
    assert m["next"] == (120.0, "PDH")
    assert m["expect"].startswith("a trend ▲ to PDH")
    fr["mstate"] = [{"conf": True, "dir": -1} for _ in range(n)]     # conf says down, acceptance says up: no trend claimed
    m = daybook.map_at(fr, n - 1)
    assert m["next"] is None and not m["expect"].startswith("a trend")


def _k(D, **over):
    k = {n: D for n in daybook.KNOBS}
    k.update(over)
    return k


def test_skip_rule_needs_every_leg_and_any_one_failing_keeps_the_signal():
    """Spec §3: map out + not reached, structure, fed push, not absorbed, the rest leaning with the move -- all, or no skip."""
    assert daybook.skip_rule(-1, 1, True, False, _k(1))[0] is True
    assert daybook.skip_rule(-1, 1, False, False, _k(1))[0] is False          # map: not accepted / not out
    assert daybook.skip_rule(-1, 1, True, True, _k(1))[0] is False            # map: next level already reached
    assert daybook.skip_rule(-1, 1, True, False, _k(1, structure=0))[0] is False
    assert daybook.skip_rule(-1, 1, True, False, _k(1, push=0))[0] is False
    assert daybook.skip_rule(-1, 1, True, False, _k(1, paid=-1))[0] is False  # absorbed at her zone
    rest_even = _k(1, writers=0, fut_oi=0, oi_flow=None, big_prints=0, pushes=0, indices=0)
    assert daybook.skip_rule(-1, 1, True, False, rest_even)[0] is False       # the rest do not lean with the move
    assert daybook.skip_rule(1, 1, True, False, _k(1))[0] is False            # not a fade against the move
    assert daybook.skip_rule(-1, 0, True, False, _k(0))[0] is False           # no move


def test_read_at_never_reads_past_upto():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    a = daybook.read_at(fr, "13:10", "SELL")
    for j, t in enumerate(fr["mins"]):
        if t > "13:10":
            for key in ("fut", "fhi", "flo", "delta", "oi", "nf", "sx"):
                if j < len(fr.get(key) or ()):
                    fr[key][j] = 1.0
    b = daybook.read_at(fr, "13:10", "SELL")
    assert a == b and a["ok"] and a["upto"] == "13:10"


def test_read_lines_says_map_engine_clock_so_and_counts_not_percent():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    r = daybook.read_at(fr, "13:10", "BUY")
    lines = daybook.read_lines(r)
    assert [x.split()[0] for x in lines[:5]] == ["MAP", "ENGINE", "CLOCK", "SO", "WRONG"]
    assert "%" not in " ".join(lines)
    assert r["knobs"]["oi_flow"] is None and any("OI Flow" in m for m in r["missing"])


def _fr_with_sheet(monkeypatch, side, follow, state="push", c="QUIET", p="QUIET", sig=10.0, z=0.0):
    """A frame at 13:10 and a controlled sheet(): flow side/follow, writers c/p, price z sigma from her 3-min VWAP."""
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    i = fr["mins"].index("13:10")
    px = next(x for x in reversed(fr["fut"][:i + 1]) if x is not None)
    fr.setdefault("exec", {})["b3"] = [["09:15", px - z * sig, sig]]
    fl = {"state": state, "follow": follow, "side": side}
    monkeypatch.setattr(daybook, "sheet", lambda f, u=None: {"ok": True, "upto": u or "13:10",
                        "pieces": {"flow": fl, "writers": {"c": c, "p": p}}})
    return fr


def test_knob_signs_push_paid_absorbed_writers(monkeypatch):
    k = lambda fr: daybook.read_at(fr, "13:10", "BUY")["knobs"]  # noqa: E731
    for s in (1, -1):
        assert k(_fr_with_sheet(monkeypatch, s, True))["push"] == s
        assert k(_fr_with_sheet(monkeypatch, s, True))["paid"] == s                  # paid: with the pusher
        assert k(_fr_with_sheet(monkeypatch, s, False, z=3.0 * s))["paid"] == -s     # absorbed at her zone: against
        assert k(_fr_with_sheet(monkeypatch, s, False, z=3.0 * -s))["paid"] == 0     # beaten away from her zone
        assert k(_fr_with_sheet(monkeypatch, s, False, z=0.5 * s))["paid"] == 0      # inside 2 sigma
    q = k(_fr_with_sheet(monkeypatch, 0, None, state="no real push"))
    assert q["push"] == 0 and q["paid"] == 0
    n = k(_fr_with_sheet(monkeypatch, 0, None, state="not read"))
    assert n["push"] is None and n["paid"] is None
    assert k(_fr_with_sheet(monkeypatch, 1, True, c="COVERING", p="WRITING"))["writers"] == 1
    assert k(_fr_with_sheet(monkeypatch, 1, True, c="WRITING", p="COVERING"))["writers"] == -1
    assert k(_fr_with_sheet(monkeypatch, 1, True, c="WRITING", p="WRITING"))["writers"] == 0


def test_read_at_ignores_big_prints_and_pushes_after_upto(monkeypatch):
    fr = _fr_with_sheet(monkeypatch, 1, True)
    fr.setdefault("ctx", {})["bada"] = []
    fr["pushes"] = []
    a = daybook.read_at(fr, "13:10", "SELL")
    fr["ctx"]["bada"].append({"time": "13:11", "side": 1, "lots": 5000, "p": 24000.0})
    fr["pushes"].append({"m": daybook.M("13:11"), "dir": 1, "ans": "TOOT", "held": "TOOT",
                         "held_m": daybook.M("13:11"), "am_m": daybook.M("13:11")})
    b = daybook.read_at(fr, "13:10", "SELL")
    assert a["knobs"] == b["knobs"] and a["lean"] == b["lean"] and a == b
    c = daybook.read_at(fr, "13:12", "SELL")          # the same items count once their minute is reached
    assert c["knobs"]["big_prints"] == 1 and c["knobs"]["pushes"] == 1


def _push_at(now, **kw):
    return {"m": now - 5, "dir": 1, "ans": "TOOT", "held": "TOOT", "held_m": now - 6, "am_m": now - 3, **kw}


def test_read_at_push_counts_only_when_answer_known_by_the_minute_before(monkeypatch):
    fr = _fr_with_sheet(monkeypatch, 1, True)
    fr.setdefault("ctx", {})["bada"] = []
    now = daybook.M("13:10")
    fr["pushes"] = [_push_at(now, am_m=now)]          # answer lands at upto itself: not known yet
    assert daybook.read_at(fr, "13:10", "SELL")["knobs"]["pushes"] == 0
    fr["pushes"] = [_push_at(now, am_m=now - 1)]      # answer known by upto - 1: counts
    assert daybook.read_at(fr, "13:10", "SELL")["knobs"]["pushes"] == 1


def test_read_at_artifact_push_never_counts(monkeypatch):
    fr = _fr_with_sheet(monkeypatch, 1, True)
    fr.setdefault("ctx", {})["bada"] = []
    now = daybook.M("13:10")
    fr["pushes"] = [_push_at(now, artifact=True)]
    assert daybook.read_at(fr, "13:10", "SELL")["knobs"]["pushes"] == 0


def test_read_at_unconfirmed_toot_counts_zero(monkeypatch):
    fr = _fr_with_sheet(monkeypatch, 1, True)
    fr.setdefault("ctx", {})["bada"] = []
    now = daybook.M("13:10")
    fr["pushes"] = [_push_at(now, held_m=now)]        # hold confirmed only at upto: "TOOT?" in final_ans
    assert daybook.read_at(fr, "13:10", "SELL")["knobs"]["pushes"] == 0
    fr["pushes"] = [_push_at(now, held_m=now - 1)]    # confirmed by upto - 1: counts
    assert daybook.read_at(fr, "13:10", "SELL")["knobs"]["pushes"] == 1


def test_big_prints_and_pushes_say_could_not_check_when_the_source_is_absent():
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    fr.pop("pushes", None)
    fr["ctx"] = {k: v for k, v in (fr.get("ctx") or {}).items() if k != "bada"}
    r = daybook.read_at(fr, "13:10", "BUY")
    assert r["knobs"]["big_prints"] is None and r["knobs"]["pushes"] is None
    assert any(x.startswith("big_prints: could not check") for x in r["missing"])
    assert any(x.startswith("pushes: could not check") for x in r["missing"])
    fr["ctx"]["bada"], fr["pushes"] = [], []           # present and empty = checked, none
    r = daybook.read_at(fr, "13:10", "BUY")
    assert r["knobs"]["big_prints"] == 0 and r["knobs"]["pushes"] == 0
    assert r["why"]["big_prints"] == "none in 30 min" and r["why"]["pushes"] == "none in 30 min"


def test_no_move_says_no_move_not_the_turn(monkeypatch):
    fr = _fr_with_sheet(monkeypatch, 1, True)
    real = daybook.map_at
    monkeypatch.setattr(daybook, "map_at", lambda f, i: {**real(f, i), "move": 0})
    r = daybook.read_at(fr, "13:10", "SELL")
    assert r["map"]["move"] == 0 and r["so"].startswith("NO MOVE YET")


def test_the_story_read_never_says_skip(monkeypatch):
    """A485 her "Display only": where the skip rule would fire, the read says PULLBACK TRADE, never SKIP."""
    fr = copy.deepcopy(FR)
    fr["adr"] = 300.0
    monkeypatch.setattr(daybook, "skip_rule", lambda *a, **k: (True, {"map": True}))
    for side in ("SELL", "BUY"):
        r = daybook.read_at(fr, "13:10", side)
        assert "SKIP" not in r["so"] and "SKIP" not in " ".join(daybook.read_lines(r))


# ---- A502 THE DAY READ (spec docs/superpowers/specs/2026-11-23-day-read-design.md) -------------------------------------

def _row(a, b, f0, f1, lo, hi, **kw):
    return dict({"from_t": a, "to_t": b, "from_f": f0, "to_f": f1, "pts": f1 - f0, "low_f": lo, "high_f": hi, "delta_lots": -100,
                 "fut_oi_chg": -50, "calls_added_lakh": 10.0, "puts_added_lakh": 5.0, "crossed": [], "tested": [],
                 "dext_missing_min": 0, "now": False}, **kw)


def test_day_read_merges_rows_into_moves_and_inside_chapters_by_structure():
    rows = [_row("09:15", "09:33", 100, 60, 58, 101),            # the first row: a move, down
            _row("09:33", "09:36", 60, 62, 59, 63), _row("09:36", "09:39", 62, 66, 61, 67), _row("09:39", "09:42", 66, 64, 63, 67),
            _row("09:42", "10:30", 64, 50, 48, 65), _row("10:30", "11:03", 50, 40, 39, 51),   # two new day lows: ONE move
            _row("11:03", "11:15", 40, 49, 40, 50),              # a bounce
            _row("11:15", "12:55", 49, 35, 33, 50, now=True)]    # a new day low again
    got = [(k, [r["from_t"] for r in rs]) for k, rs in daybook._dr_merge(rows)]
    assert got == [(("MOVE", -1), ["09:15"]), (("INSIDE", 0), ["09:33", "09:36", "09:39"]), (("MOVE", -1), ["09:42", "10:30"]),
                   (("INSIDE", 0), ["11:03"]), (("MOVE", -1), ["11:15"])]
    wick = [_row("09:15", "09:33", 100, 60, 58, 101), _row("09:33", "09:40", 60, 70, 57, 71)]   # an UP row with a lower wick
    assert [k for k, _ in daybook._dr_merge(wick)] == [("MOVE", -1), ("INSIDE", 0)]             # is not a move down


def test_day_read_chapter_sums_its_rows_and_a_row_not_read_stays_not_read():
    rows = [_row("09:33", "09:36", 60, 62, 59, 63, delta_lots=-99, fut_oi_chg=-549, calls_added_lakh=74.0, puts_added_lakh=-100.0),
            _row("09:36", "09:39", 62, 66, 61, 67, delta_lots=-35, fut_oi_chg=-703, calls_added_lakh=-30.0, puts_added_lakh=60.0)]
    ch = daybook._dr_chapter(("INSIDE", 0), rows)
    assert (ch["pts"], ch["delta_lots"], ch["fut_oi_chg"], ch["calls_added_lakh"], ch["puts_added_lakh"]) == (6, -134, -1252, 44.0, -40.0)
    assert ch["name"] == "INSIDE (bounce)" and "short covering, not buying" in ch["line"] and "09:33–09:39" in ch["line"]
    rows[1]["delta_lots"] = None
    ch = daybook._dr_chapter(("INSIDE", 0), rows)
    assert ch["delta_lots"] is None and "order flow not read (Dext missing)" in ch["line"] and " 0 lots" not in ch["line"]


def _leg_fr(sides, last_delta=-600.0, last_fut=129.0):
    """46 minutes (09:15-10:00), the last swing a HIGH (a down-leg), a push in the last minute: the sheet's minimal frame."""
    n = 46
    return {"ok": True, "idx": "NIFTY", "day": "2026-11-23",
            "mins": [f"{9 + (15 + k) // 60:02d}:{(15 + k) % 60:02d}" for k in range(n)],
            "fut": [100.0 + k for k in range(31)] + [130.0] * 14 + [last_fut], "delta": [10.0] * 30 + [0.0] * 15 + [last_delta],
            "vwap": [110.0] * n, "pivots": [{"t": "09:45", "known": "09:50", "lab": "H", "px": 130.0, "kind": "H"}], "sides": sides}


STOP_BACK = [{"t": "09:30", "c": "ADD", "p": "FLAT"}, {"t": "09:40", "c": "ADD", "p": "FLAT"}, {"t": "09:50", "c": "FLAT", "p": "ADD"}]


def test_the_sheet_hands_over_the_three_inputs_of_its_verdict():
    sh = daybook.sheet(_leg_fr(STOP_BACK))                                   # sellers push WITH the down-leg, absorbed
    assert sh["read"][-1].startswith("VERDICT: TURN FORMING")
    assert sh["cond"] == {"dir": -1, "stopped": True, "back": True, "against_followed": False}
    sh = daybook.sheet(_leg_fr(STOP_BACK, 600.0, 200.0))                     # buyers push AGAINST it and price follows
    assert sh["read"][-1].startswith("VERDICT: The writers are turning") and sh["cond"]["against_followed"] is True
    still = [{"t": "09:30", "c": "ADD", "p": "FLAT"}, {"t": "09:50", "c": "ADD", "p": "FLAT"}]
    sh = daybook.sheet(_leg_fr(still))
    assert sh["read"][-1].startswith("VERDICT: PAUSE")
    assert sh["cond"] == {"dir": -1, "stopped": False, "back": False, "against_followed": False}
    sh = daybook.sheet(_leg_fr([]))                                          # Sides not recorded: not read, never False
    assert sh["cond"]["stopped"] is None and sh["cond"]["back"] is None
    assert sh["read"][-1].startswith("VERDICT: Mixed")
    first = [{"t": "09:30", "c": "ADD", "p": "FLAT"}, {"t": "09:40", "c": "ADD", "p": "FLAT"}, {"t": "09:50", "c": "FLAT", "p": "FLAT"}]
    sh = daybook.sheet(_leg_fr(first))
    assert sh["read"][-1].startswith("VERDICT: First sign")
    assert sh["cond"]["stopped"] is True and sh["cond"]["back"] is False
    sh = daybook.sheet(_leg_fr(still, -600.0, 60.0))                         # sellers push and price follows
    assert sh["read"][-1].startswith("VERDICT: The down-leg is real")
    assert sh["cond"] == {"dir": -1, "stopped": False, "back": False, "against_followed": False}
    fr = _leg_fr(STOP_BACK)
    fr["delta"][-15:] = [None] * 15                                          # Dext missing in the last 15 minutes
    assert daybook.sheet(fr)["cond"]["against_followed"] is None


def test_day_read_counts_what_would_change_it_from_the_sheets_inputs():
    r = daybook.dayread(_leg_fr(STOP_BACK))
    assert r["ok"] and r["read"][1] == "WHAT WOULD CHANGE IT  2 of 3 happened"
    assert r["read"][2:] == ["  1. call writers stop or cover: HAPPENED", "  2. put writers back or writing: HAPPENED",
                             "  3. a push against the down-leg that price follows: NOT YET"]
    assert any(x.startswith("VERDICT  TURN FORMING") for x in r["stands"])
    r = daybook.dayread(_leg_fr([]))
    assert r["read"][1] == "WHAT WOULD CHANGE IT  0 of 1 happened · 2 not read"
    assert "call writers: not read" in r["lines"][-1] and "put writers: not read" in r["lines"][-1]


def test_together_says_how_many_chapters_were_not_read():
    mk = lambda **kw: daybook._dr_chapter(("MOVE", -1), [_row("09:15", "09:33", 100, 60, 58, 101, **kw)])  # noqa: E731
    chs = [mk(), mk(fut_oi_chg=None), mk()]
    oi = next(x for x in daybook._dr_together(chs, -1, None, 100, "12:00") if x.startswith("FUTURES OI"))
    assert oi.endswith("· 1 not read") and "exits" not in oi and "fresh" not in oi
    oi = next(x for x in daybook._dr_together([mk(), mk(), mk()], -1, None, 100, "12:00") if x.startswith("FUTURES OI"))
    assert "fell in 3 of 3 chapters, rose in 0: exits, not fresh positions" in oi and "not read" not in oi
    oi = next(x for x in daybook._dr_together([mk(), mk(), mk()], -1, None, 100, "12:00", expiry=True) if x.startswith("FUTURES OI"))
    assert oi == "FUTURES OI  fell in 3 of 3 chapters, rose in 0 · expiry day: a falling OI can be rollover or unwinding, not a view"


def test_day_read_on_the_fixture_has_its_parts_and_no_look_ahead():
    r = daybook.dayread(FR, "11:00")
    assert r["ok"] and r["upto"] == "11:00"
    assert [x for x in r["lines"] if x in ("CHAPTERS", "TOGETHER", "STANDS", "READ")] == ["CHAPTERS", "TOGETHER", "STANDS", "READ"]
    assert r["lines"][-1].startswith("GAPS     ")
    assert [c["kind"] for c in r["chapters"]] == ["MOVE", "INSIDE", "MOVE", "INSIDE"] and r["chapters"][-1]["to_t"] == "11:00"
    for x in r["lines"]:
        assert all(m <= "11:00" for m in re.findall(r"\d\d:\d\d", x)), x
    assert not daybook.dayread({"ok": False, "why": "x"})["ok"]


def test_day_read_says_the_expiry_word_and_holds_its_oi_conclusion_on_an_expiry_day():
    """Her 23 Nov "add the expiry word to the day read": the card's own word, taken at the read's minute."""
    assert daybook._dr_expiry({"call": {"expiry": {"dte": 5, "mode": None}}}, "12:55") is None
    assert daybook._dr_expiry({}, "12:55") is None                                    # days to expiry not read: no word, no guess
    early, late = daybook._dr_expiry({"ctx": {"dte": 0}}, "12:55"), daybook._dr_expiry({"call": {"expiry": {"dte": 0}}}, "14:18")
    assert early.startswith("EXPIRY   EXPIRY DAY (0 days to expiry)") and late.startswith("EXPIRY   EXPIRY UNWIND after 14:00 (0 days")
    fr = copy.deepcopy(FR)
    fr["call"]["expiry"] = {"dte": 0, "mode": "EXPIRY UNWIND after 14:00"}            # the frame's LAST minute; the read is at 11:00
    r = daybook.dayread(fr, "11:00")
    assert r["lines"][2].startswith("EXPIRY   EXPIRY DAY") and r["lines"][3] == "CHAPTERS" and r["expiry"] == r["lines"][2]
    oi = next(x for x in r["together"] if x.startswith("FUTURES OI"))
    assert "expiry day" in oi and "exits" not in oi and "fresh positions" not in oi
    plain = daybook.dayread(FR, "11:00")
    assert plain["expiry"] is None and plain["lines"][2] == "CHAPTERS"


# ---- A506 THE DAY STORY: the day read's facts, and what changed since her last read -----------------------------------

def test_day_read_hands_over_its_facts():
    r = daybook.dayread(FR, "11:00")
    f = r["facts"]
    assert set(f) == {"price_f", "low_f", "high_f", "verdict", "dir", "defend", "other", "cond", "wall_up", "wall_dn", "prints", "expiry"}
    assert f["price_f"] == r["chapters"][-1]["to_f"] and f["low_f"] <= f["price_f"] <= f["high_f"]
    assert f["low_f"] == min(c["low_f"] for c in r["chapters"]) and f["high_f"] == max(c["high_f"] for c in r["chapters"])
    assert f["wall_up"].endswith("s") and f["wall_dn"].endswith("s")
    assert any(f["wall_up"] in x and f["wall_dn"] in x for x in r["stands"] if x.startswith("WALLS"))     # the WALLS line's own strikes
    assert all(p["time"] <= "11:00" for p in f["prints"]) and f["expiry"] is None
    g = daybook.dayread(_leg_fr(STOP_BACK))["facts"]
    assert (g["dir"], g["defend"], g["other"]) == (-1, "STOPPED", "BACK") and g["verdict"].startswith("TURN FORMING")
    assert g["cond"] == {"stopped": True, "back": True, "against_followed": False} and g["wall_up"] is None and g["prints"] == []


def _fake_read(upto, pts=-140, **facts):
    base = {"price_f": 25484, "low_f": 25471, "high_f": 26000, "verdict": "Mixed: the pieces do not line up — wait.", "dir": -1,
            "defend": "WRITING", "other": "STOPPED", "cond": {"stopped": False, "back": False, "against_followed": False},
            "wall_up": "25,600s", "wall_dn": "25,400s", "prints": [{"time": "11:45", "side": 1, "lots": 319, "p": 25550.0}],
            "expiry": "EXPIRY DAY"}
    ch = {"from_t": "11:15", "to_t": upto, "kind": "MOVE", "dir": -1, "name": "MOVE DOWN", "from_f": 25624, "to_f": 25624 + pts, "pts": pts}
    return {"ok": True, "upto": upto, "chapters": [ch], "facts": dict(base, **facts)}


def test_day_read_changes_lists_only_what_differs(monkeypatch):
    old = _fake_read("12:55")
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: old)
    new = _fake_read("14:18", pts=-171, price_f=25453, low_f=25402,
                     verdict="TURN FORMING against the down-leg (writers turning + push absorbed).", defend="STOPPED", other="BACK",
                     cond={"stopped": True, "back": True, "against_followed": False}, wall_up="25,500s",
                     prints=[{"time": "11:45", "side": 1, "lots": 319, "p": 25550.0}, {"time": "13:05", "side": -1, "lots": 2059, "p": 25158.0}],
                     expiry="EXPIRY UNWIND after 14:00")
    assert daybook.dayread_changes({}, "12:55", new) == [
        "CHANGED SINCE 12:55 (your last read)",
        "PRICE     25,484f → 25,453f (-31) · new day low 25,402f",
        "RUNNING   11:15 MOVE DOWN: -140 → -171",
        "VERDICT   was Mixed: the pieces do not line up — wait. → now TURN FORMING against the down-leg (writers turning + push absorbed).",
        "CALL WRITERS  WRITING → STOPPED",
        "PUT WRITERS  STOPPED → BACK",
        "COND 1    call writers stop or cover: NOT YET → HAPPENED",
        "COND 2    put writers back or writing: NOT YET → HAPPENED",
        "WALLS     above 25,600s → 25,500s",
        "NEW PRINT 13:05 seller 2,059 lots at 25,158f",
        "EXPIRY    EXPIRY DAY → EXPIRY UNWIND after 14:00"]
    assert daybook.dayread_changes({}, "12:55", _fake_read("14:18")) == ["nothing changed since 12:55"]
    late = _fake_read("14:18", prints=[{"time": "11:45", "side": 1, "lots": 319, "p": 25550.0}, {"time": "12:10", "side": -1, "lots": 504, "p": 25199.0}])
    assert daybook.dayread_changes({}, "12:55", late) == ["nothing changed since 12:55"]             # by bar label, 12:10 is not later
    assert daybook.dayread_changes({}, "12:55", late, shown=["11:45|1|319|25550.0"]) == [
        "CHANGED SINCE 12:55 (your last read)", "NEW PRINT 12:10 seller 504 lots at 25,199f"]         # she was not shown it: it is new
    assert daybook.print_key(late["facts"]["prints"][0]) == "11:45|1|319|25550.0"
    assert daybook.dayread_changes({}, "14:18", _fake_read("14:18")) == ["nothing changed since 14:18 (the same minute)"]
    got = daybook.dayread_changes({}, "12:55", _fake_read("14:18", verdict=None, defend=None, wall_dn=None))
    assert "VERDICT   was Mixed: the pieces do not line up — wait. → now not read" in got            # not read is said, never guessed
    assert "CALL WRITERS  WRITING → not read" in got and "WALLS     below 25,400s → not read" in got
    turned = daybook.dayread_changes({}, "12:55", _fake_read("14:18", dir=1))                        # the leg itself changed side
    assert "LEG       was down-leg → now up-leg" in turned
    assert not any(x.startswith(("COND", "CALL WRITERS", "PUT WRITERS")) for x in turned)
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": False, "why": "could not check — no minute at or before 09:00"})
    assert daybook.dayread_changes({}, "09:00", new) == [
        "CHANGED SINCE 09:00: could not rebuild that read — could not check — no minute at or before 09:00"]
    assert daybook.dayread_changes({}, "12:55", {"ok": False, "why": "x"}) == []


def test_day_read_changes_on_the_fixture_names_new_chapters_and_prints_with_no_look_ahead():
    new = daybook.dayread(FR)
    ch = daybook.dayread_changes(FR, "11:00", new)
    assert ch[0] == "CHANGED SINCE 11:00 (your last read)"
    assert ch[1].startswith("PRICE     ") and "new day low" in ch[1]
    news = [x for x in ch if x.startswith("NEW       ")]
    assert news and news[-1].startswith(f"NEW       {new['chapters'][-1]['from_t']}")
    assert "NEW PRINT 12:40 seller 504 lots at 25,199f" in ch
    assert any(x.startswith("ENDED     09:45–") for x in ch)                    # the range she saw running at 11:00 has ended
    for x in ch:
        assert all(m <= new["upto"] for m in re.findall(r"\d\d:\d\d", x)), x
    late = copy.deepcopy(FR)                                                 # the decoder's late-start note is a gap, never a print
    late.setdefault("ctx", {}).update(bada_from="10:35", bada_why="decoder ko 10:35 se pehle ka koi bar nahi mila")
    assert daybook.dayread_changes(late, "11:00", daybook.dayread(late)) == ch


def test_day_read_changes_says_ended_redrawn_or_new_for_a_chapter(monkeypatch):
    old = _fake_read("12:00")                                    # she saw 11:15 MOVE DOWN running at -140
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: old)
    closed = dict(old["chapters"][0], to_t="12:17", pts=-160, to_f=25464)
    redrawn = {"from_t": "11:50", "to_t": "12:40", "kind": "INSIDE", "dir": 0, "name": "INSIDE (bounce)", "from_f": 25464, "to_f": 25500, "pts": 36}
    fresh = {"from_t": "12:40", "to_t": "13:20", "kind": "MOVE", "dir": -1, "name": "MOVE DOWN", "from_f": 25500, "to_f": 25484, "pts": -16}
    got = daybook.dayread_changes({}, "12:00", dict(_fake_read("13:20"), chapters=[closed, redrawn, fresh]))
    assert got == ["CHANGED SINCE 12:00 (your last read)",
                   "ENDED     11:15–12:17 MOVE DOWN: -140 → -160",
                   "REDRAWN   11:50–12:40 · INSIDE (bounce) · 25,464f → 25,500f (+36)",
                   "NEW       12:40–13:20 · MOVE DOWN · 25,500f → 25,484f (-16)"]
    flip = daybook.dayread_changes({}, "12:00", _fake_read("13:20", dir=1, verdict="PAUSE, not a turn."))
    assert flip.index("LEG       was down-leg → now up-leg") < next(i for i, x in enumerate(flip) if x.startswith("VERDICT"))


def test_late_start_task5_the_decoder_note_reaches_the_day_read_the_day_and_read_at():
    """Late-start Task 5: ctx.bada_from (jarvis._context: the decoder's first bar label, after 09:20) reaches every daybook
    surface that shows the big prints, from that minute on; without it each is as before."""
    fr = copy.deepcopy(FR)
    plain = (daybook.dayread(fr, "11:00")["together"], daybook.day(fr, "11:00")["missing"],
             daybook.read_at(fr, "11:00", "BUY")["why"]["big_prints"])
    fr.setdefault("ctx", {}).update(bada_from="10:35", bada_why="decoder ko 10:35 se pehle ka koi bar nahi mila")
    note = "10:35 se pehle ke prints: could not check — decoder ko 10:35 se pehle ka koi bar nahi mila"
    dr = daybook.dayread(fr, "11:00")
    assert dr["together"] == plain[0]                                       # fix wave 1 item 5: not in BIG PRINTS ...
    assert sum(note in x for x in dr["lines"]) == 1 and "BADA PRINT: " + note in dr["gaps"]       # ... once, under GAPS
    assert "BADA PRINT: " + note in daybook.day(fr, "11:00")["missing"]
    assert daybook.read_at(fr, "11:00", "BUY")["why"]["big_prints"].endswith(" · " + note)
    assert not any("10:35" in x for x in daybook.dayread(fr, "10:30")["lines"])            # never ahead of the minute
    fr["ctx"]["bada_from"] = None
    assert plain == (daybook.dayread(fr, "11:00")["together"], daybook.day(fr, "11:00")["missing"],
                     daybook.read_at(fr, "11:00", "BUY")["why"]["big_prints"])


def test_late_start_task5_the_flow_tool_lists_the_decoder_note_beside_its_prints():
    import jarvis_tools
    fr = copy.deepcopy(FR)
    before = jarvis_tools.flow(fr, {"minutes": 30}, {})
    fr.setdefault("ctx", {}).update(bada_from="10:35", bada_why="decoder ko 10:35 se pehle ka koi bar nahi mila")
    after = jarvis_tools.flow(fr, {"minutes": 30}, {})
    assert after == before + ("\nbig prints: 10:35 se pehle ke prints: could not check — decoder ko 10:35 se pehle ka koi"
                              " bar nahi mila")


def test_late_start_fix1_a_look_back_before_the_decoders_first_bar_says_could_not_check_never_none():
    """Fix wave 1 item 2: at 10:30, before a decoder whose first bar is 10:35, read_at's big prints are not read (None, never
    a zero), and the note names only the minute of the look-back, never the later 10:35."""
    fr = copy.deepcopy(FR)
    fr.setdefault("ctx", {}).update(bada_from="10:35", bada_why="decoder ko 10:35 se pehle ka koi bar nahi mila")
    r = daybook.read_at(fr, "10:30", "BUY")
    assert r["knobs"]["big_prints"] is None
    assert r["why"]["big_prints"] == "10:30 tak ke prints: could not check — decoder ka koi bar 10:30 tak record mein nahi"
