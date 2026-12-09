"""The plan's read (A547 / spec 2026-12-01): the ticket's VALUE line. Synthetic inputs and the saved 13 Nov fixture day."""
import json
import os

import pytest

import execute as X
from test_execute import day_ones, sig

VA ={"poc": 26000.0, "val": 25900.0, "vah": 26100.0, "total": 1000}


def _ones():
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "execute_fut_NIFTY_2026-11-13.json"),
              encoding="utf-8") as fh:
        return json.load(fh)["bars"]


def _value(lines):
    got = [x for x in lines if x.startswith("VALUE  ")]
    assert len(got) == 1 and lines.index(got[0]) == next(i for i, x in enumerate(lines) if x.startswith("GAP    ")) + 1
    return got[0]


def test_the_ticket_says_where_the_open_sits_in_yesterdays_value():
    ones = _ones()
    o = ones[0]["o"]
    for va, side in ((dict(VA, val=o - 50, vah=o + 50), "inside"), (dict(VA, val=o - 90, vah=o - 40), "above"),
                     (dict(VA, val=o + 40, vah=o + 90), "below")):
        want = (f"VALUE  opened {side} yesterday's value {va['val']:,.0f}–{va['vah']:,.0f}f · busiest 26,000f · information")
        trig = X.day_state("2026-11-13", ones, upto="10:20", va=va)                 # the 10:18 SELL closes at 10:20: the ticket
        assert trig["state"] == "TRIGGER" and _value(trig["ticket"]) == want
        mid = X.day_state("2026-11-13", ones, upto="11:30", va=va)                  # later: the last ticket stays on screen
        assert _value(mid["last"]) == want and mid["va"] == va


def test_a_missing_value_area_is_could_not_check_with_its_reason():
    ones = _ones()
    mid = X.day_state("2026-11-13", ones, upto="11:30", va_why="no Dext rows for 2026-11-12")
    assert _value(mid["last"]) == "VALUE  could not check: no Dext rows for 2026-11-12" and mid["va"] is None
    trig = X.day_state("2026-11-13", ones, upto="10:20", va_why="new contract since 2026-11-12")
    assert _value(trig["ticket"]) == "VALUE  could not check: new contract since 2026-11-12"
    assert _value(X.day_state("2026-11-13", ones, upto="11:30")["last"]) == "VALUE  could not check: no value area"


def test_for_frame_reads_yesterdays_value_and_never_across_a_contract_change(monkeypatch):
    seen = {}
    monkeypatch.setattr(X.ruler, "ones_of", lambda day, idx="NIFTY": _ones() if idx == "NIFTY" else [])
    monkeypatch.setattr(X, "adr_of", lambda day: None)
    monkeypatch.setattr(X.valuearea, "of_day", lambda d: (VA, None))
    monkeypatch.setattr(X, "day_state", lambda *a, **k: seen.update(k) or {"ok": True})
    X.for_frame({"day": "2026-11-13", "mins": ["09:15", "09:16"]})
    assert seen["va"] == VA and seen["va_why"] is None                           # the last session with candles: its value
    monkeypatch.setattr(X, "last_session", lambda day: ("2026-10-27", _ones()))  # 27 Oct = the monthly expiry
    X.for_frame({"day": "2026-10-28", "mins": ["09:15", "09:16"]})
    assert seen["va"] is None and seen["va_why"] == "new contract since 2026-10-27"


# ---------------------------------------------------------------- Task 2: the signal read (FIRST, F15, SYNC, WRITERS, PRIOR)

def test_f15_is_met_by_a_completed_15_min_candle_wholly_beyond_the_first_15():
    up = day_ones({"09:15": 100, "09:20": 110, "09:25": 100, "09:30": 120})      # first 15 = 100–110; 09:30–09:44 sits at 120
    assert X.f15(up, sig("09:45", "SELL", 120, 125)) is True
    assert X.f15(up, sig("09:42", "SELL", 120, 125)) is True                     # the candle and the trigger bar close together
    assert X.f15(up, sig("09:39", "SELL", 120, 125)) is False                    # 09:30–09:44 is not complete at 09:41
    assert X.f15(up, sig("09:45", "BUY", 120, 115)) is False                     # a BUY needs a candle wholly BELOW the first 15
    touch = day_ones({"09:15": 100, "09:20": 110, "09:25": 100, "09:30": 120, "09:40": 110, "09:41": 120})
    assert X.f15(touch, sig("09:45", "SELL", 120, 125)) is False                 # its low only touches the first-15 high
    dn = day_ones({"09:15": 100, "09:20": 110, "09:25": 100, "09:30": 90})
    assert X.f15(dn, sig("09:45", "BUY", 90, 85)) is True and X.f15(dn, sig("09:45", "SELL", 90, 95)) is False
    assert X.f15([b for b in up if b["t"] >= "09:30"], sig("09:45", "SELL", 120, 125)) is None    # no first-15 candles
    assert X.f15([b for b in up if b["t"] != "09:20"], sig("09:45", "SELL", 120, 125)) is None    # a first-15 minute missing
    assert X.f15(None, sig("09:45", "SELL", 120, 125)) is None


def _climb(sign=1):
    return day_ones({X.HM(m): 100 + sign * (m - X.OPEN) for m in range(X.OPEN, X.OPEN + 60)})


def test_sync_counts_the_peers_at_their_own_day_extreme_in_their_last_five_bars():
    peak = day_ones({"09:15": 100, "09:18": 120, "09:21": 100})                 # its high was 40 minutes ago
    e = sig("10:00", "SELL", 100, 110)
    assert X.sync_at({"BANKNIFTY": _climb(), "SENSEX": _climb()}, e) == ("ALL 3 pushing", None)
    assert X.sync_at({"BANKNIFTY": _climb(), "SENSEX": peak}, e) == ("1 of 2 pushing", None)
    assert X.sync_at({"BANKNIFTY": peak, "SENSEX": peak}, e) == ("NIFTY alone", None)
    assert X.sync_at({"BANKNIFTY": _climb(-1), "SENSEX": _climb(-1)}, sig("10:00", "BUY", 100, 90)) == ("ALL 3 pushing", None)
    assert X.sync_at({"BANKNIFTY": _climb(), "SENSEX": _climb()}, sig("09:27", "SELL", 100, 110)) == (None, "under 6 BANKNIFTY 3-min bars")
    assert X.sync_at({"BANKNIFTY": _climb(), "SENSEX": []}, e) == (None, "no SENSEX candles")
    assert X.sync_at(None, e) == (None, "no peer candles")
    late = day_ones({"09:15": 100, "10:03": 500})                               # a high AFTER the trigger bar is not known yet
    assert X.sync_at({"BANKNIFTY": late, "SENSEX": late}, e) == ("ALL 3 pushing", None)


def _lad(pe0, pe1, ce0, ce1):
    row = lambda pe, ce: {"pe": {"100": pe, "150": pe, "500": 0 if pe == pe0 else 99}, "ce": {"100": ce, "150": ce, "500": 0 if ce == ce0 else 99}}  # noqa: E731
    return {"09:57": row(pe0, ce0), "10:02": row(pe1, ce1)}


def test_writers_one_sided_is_the_push_side_adding_while_the_fade_side_cuts():
    e, spot = sig("10:00", "SELL", 100, 110, first="09:57"), {"10:02": 101}
    assert X.writers_at(_lad(10, 12, 10, 8), spot, e) == ("one-sided", None)     # put writers add, call writers cut: with the push up
    assert X.writers_at(_lad(10, 12, 10, 11), spot, e) == ("two-sided", None)
    assert X.writers_at(_lad(10, 8, 10, 12), spot, e) == ("two-sided", None)     # one-sided the OTHER way is not the push's
    assert X.writers_at(_lad(10, 8, 10, 12), spot, sig("10:00", "BUY", 100, 90, first="09:57")) == ("one-sided", None)
    assert X.writers_at(None, spot, e) == (None, "no OI ladder")
    assert X.writers_at(_lad(10, 12, 10, 8), {}, e) == (None, "no spot at 10:02")
    assert X.writers_at({"10:02": _lad(1, 2, 1, 0)["10:02"]}, spot, e) == (None, "no OI ladder at 09:57")
    assert X.writers_at(_lad(10, 12, 10, 8), {"10:02": 2000}, e) == (None, "no strikes near ATM on the ladder")


def test_prior_reads_the_last_same_side_stop_fast_or_slow():
    tr = [{"t": "10:00", "side": "SELL", "x": "10:20", "why": "STOP"}]
    e = sig("10:30", "SELL", 100, 110)
    assert X.prior_stop(tr, {"10:11": {"c": 95, "vwap": 100}}, e) == "SLOW"      # a 3-min close below VWAP while the SELL was open
    assert X.prior_stop(tr, {"10:11": {"c": 105, "vwap": 100}}, e) == "FAST"
    assert X.prior_stop(tr, {"10:02": {"c": 95, "vwap": 100}, "10:26": {"c": 95, "vwap": 100}}, e) == "FAST"   # its own trigger bar; a bar after the stop
    assert X.prior_stop(tr, {}, sig("10:30", "BUY", 100, 90)) == "none"         # the other side's stop
    assert X.prior_stop(tr, {}, sig("10:15", "SELL", 100, 110)) == "none"       # not stopped yet at this trigger's close
    assert X.prior_stop([dict(tr[0], why="FLIP")], {}, e) == "none" and X.prior_stop([], {}, e) == "none"
    two = [{"t": "09:45", "side": "SELL", "x": "09:50", "why": "STOP"}] + tr
    assert X.prior_stop(two, {"09:50": {"c": 95, "vwap": 100}}, e) == "FAST"     # the LATEST stop is the one read


F15_ON = {"GAP": False, "TREND": False, "FLOW": False, "F15": True}


def test_walk_without_f15_is_unchanged_and_with_it_skips_as_trend_does():
    ones = day_ones({"09:15": 100, "10:20": 95, "10:40": 108, "11:00": 111})
    old = X._walk(ones, [sig("10:00", "SELL", 100, 110)], {}, None, True, None, None, True)
    same = X._walk(ones, [sig("10:00", "SELL", 100, 110, chk=F15_ON)], {}, None, True, None, None, True)
    assert same["acts"] == old["acts"] == {("10:00", "SELL"): ("TAKEN", "")}
    assert [(x["why"], x["pts"]) for x in same["trades"]] == [(x["why"], x["pts"]) for x in old["trades"]] == [("STOP", -10)]
    w = X._walk(ones, [sig("10:00", "SELL", 100, 110, chk=F15_ON)], {}, None, True, None, None, True, f15=True)
    assert w["acts"] == {("10:00", "SELL"): ("SKIP", "F15 ✗")} and not w["trades"]
    s = [sig("10:00", "SELL", 100, 110), sig("10:30", "BUY", 95, 90, chk=F15_ON)]
    assert X._walk(ones, s, {}, None, True, None, None, True, f15=True)["acts"][("10:30", "BUY")] == ("HOLD", "F15 ✗")
    assert X._walk(ones, s, {}, None, True, None, None, True)["trades"][0]["why"] == "FLIP"       # without it the BUY is valid


def test_the_days_first_signal_is_taken_through_trend_and_f15():
    ones = day_ones({"09:15": 100, "10:20": 95, "10:40": 108, "11:00": 111})
    first = [sig("10:00", "SELL", 100, 110, bad=True, chk=dict(F15_ON, TREND=True), is_first=True)]
    assert X._walk(ones, first, {}, None, True, None, None, True, f15=True)["acts"] == {("10:00", "SELL"): ("TAKEN", "")}
    assert X._walk(ones, first, {}, None, True, None, None, True)["acts"] == {("10:00", "SELL"): ("SKIP", "TREND ✗")}   # f15 off: as before
    later = [sig("10:00", "SELL", 100, 110, bad=True, chk=dict(F15_ON, TREND=True))]
    assert X._walk(ones, later, {}, None, True, None, None, True, f15=True)["acts"] == {("10:00", "SELL"): ("SKIP", "TREND ✗ · F15 ✗")}


def test_the_ticket_the_mark_and_the_rows_carry_the_read():
    ones = _ones()
    trig = X.day_state("2026-11-13", ones, upto="10:20")                         # the 10:18 SELL, the day's first signal
    tk, row = trig["ticket"], trig["signals"][0]
    i = next(k for k, x in enumerate(tk) if x.startswith("TREND  "))
    assert [x[:7] for x in tk[i + 1:i + 6]] == ["FIRST  ", "F15    ", "SYNC   ", "WRITERS", "PRIOR  "] and tk[i + 6].startswith("LEG    ")
    assert tk[i + 1] == "FIRST  the day's first signal ✓ taken (your rule)" and tk[i + 5] == "PRIOR  none"
    assert tk[i + 3] == "SYNC   could not check: no peer candles" and tk[i + 4] == "WRITERS could not check: no OI ladder"
    assert (row["is_first"], row["sync"], row["writers"], row["prior"], row["strong"]) == (True, None, None, "none", False)
    assert row["f15"] in (True, False) and row["chk"]["F15"] is (row["f15"] is True)
    assert tk[i + 2] == ("F15    not held beyond the first 15 ✓" if not row["f15"] else tk[i + 2]) and tk[i + 2].endswith("✗" if row["f15"] else "✓")
    assert trig["marks"][0]["checks"][4] == ("F15 ✗" if row["f15"] else "F15 ✓")
    mid = X.day_state("2026-11-13", ones, upto="11:30")                          # the 10:54 SELL, after the 10:18 SELL was stopped
    assert "FIRST  no" in mid["last"] and mid["signals"][1]["is_first"] is False and mid["signals"][1]["prior"] in ("FAST", "SLOW")
    assert f"PRIOR  last same-side stop {mid['signals'][1]['prior']} · shown, not counted" in mid["last"]
    assert {"is_first", "f15", "sync", "writers", "prior", "strong"} <= set(next(r for r in X.log_rows(mid) if r["kind"] == "signal"))


def test_the_ticket_words_for_a_met_f15_and_a_strong_skip():
    gp = {"ok": True, "text": ""}
    e = sig("10:00", "SELL", 100, 110, f15=True, f15r=(26058.2, 26155.6), sync="ALL 3 pushing", writers="one-sided", prior="FAST", strong=True)
    tk = X._ticket(e, gp, None, [])
    for want in ("FIRST  no", "F15    buyers holding above the first 15 (26,058–26,156f) ✗", "SYNC   ALL 3 pushing · shown, not counted",
                 "WRITERS one-sided for the push · shown, not counted", "PRIOR  last same-side stop FAST · shown, not counted",
                 "STRONG SKIP · all three with the push"):
        assert want in tk
    b = X._ticket(sig("10:00", "BUY", 100, 90, f15=True, f15r=(26058.2, 26155.6), writers="two-sided", sync_why="no SENSEX candles"), gp, None, [])
    assert "F15    sellers holding below the first 15 (26,058–26,156f) ✗" in b and "WRITERS two-sided · shown, not counted" in b
    assert "SYNC   could not check: no SENSEX candles" in b and not any(x.startswith("STRONG") for x in b)
    q = X._ticket(sig("10:00", "SELL", 100, 110), gp, None, [])                    # nothing read: every line says so, never a ✓
    assert "F15    could not check: no first-15 candles" in q
    assert [X._mark(sig("10:00", "SELL", 100, 110, f15=v), ("TAKEN", ""), None)["checks"][4] for v in (True, False, None)] == ["F15 ✗", "F15 ✓", "F15 ?"]


# the spec's table (plan Task 2 Step 4): PLAN B's word per signal on the record. Every row came out as the table has it.
RECORD = [("2026-11-30", [("09:48", "SELL", "TAKEN", ""), ("12:15", "SELL", "SKIP", "F15 ✗"), ("12:57", "SELL", "SKIP", "F15 ✗")]),
          ("2026-12-01", [("09:42", "SELL", "TAKEN", ""), ("10:36", "BUY", "TAKEN", ""), ("11:12", "BUY", "SKIP", "F15 ✗"),
                          ("11:36", "BUY", "SKIP", "F15 ✗")])]


@pytest.mark.parametrize("day,want", RECORD)
def test_the_plans_word_on_the_recorded_days(day, want, monkeypatch):
    """The saved 1-min futures tape, read-only (conftest points it at a temp dir), through day_state as for_frame feeds it
    but for Dext and the chain: the word needs neither. Skips where the day's tape is absent."""
    monkeypatch.setattr("jarvis.TAPE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "tape"))
    ones = X.ruler.ones_of(day)
    if len(ones) < 300:
        pytest.skip(f"no saved futures tape for {day}")
    X.adr_of.cache_clear()
    pday, prev = X.last_session(day)
    ex = X.day_state(day, ones, prev_ones=prev, changed=X.contract_changed(day, pday), adr=X.adr_of(day),
                     peers={i: X.ruler.ones_of(day, i) for i in ("BANKNIFTY", "SENSEX")})
    X.adr_of.cache_clear()                           # nothing read from the real record outlives this test
    got = {(s["t"], s["side"]): (s["b"], m["label"]) for s, m in zip(ex["signals"], ex["marks"])}
    for t, side, b, why in want:
        assert got[(t, side)][0] == b and why in got[(t, side)][1], (day, t, side, got[(t, side)])
    assert ex["signals"][0]["is_first"] and ex["signals"][0]["f15"] is False


# ---------------------------------------------------------------- Task 3: the expiry chip

def test_an_expiry_day_is_flagged_on_the_ticket_the_state_and_every_row():
    ones = _ones()
    plain, exp = X.day_state("2026-11-13", ones, upto="10:20"), X.day_state("2026-11-13", ones, upto="10:20", expiry=True)
    assert exp["ticket"][0] == plain["ticket"][0] + " · EXPIRY · kept apart" and exp["ticket"][1:] == plain["ticket"][1:]
    assert exp["expiry"] is True and "expiry" not in plain
    assert X.day_state("2026-11-13", ones, upto="10:20", expiry=False) == plain            # None / False: nothing changes
    mid, mid0 = X.day_state("2026-11-13", ones, upto="11:30", expiry=True), X.day_state("2026-11-13", ones, upto="11:30")
    assert mid["last"][0] == mid0["last"][0] + " · EXPIRY · kept apart" and mid["last"][1:] == mid0["last"][1:]
    full = X.log_rows(X.day_state("2026-11-13", ones, expiry=True), "15:31:00")           # the whole day: signal, close and result rows
    assert {r["kind"] for r in full} >= {"signal", "close", "result"} and all(r["expiry"] is True for r in full)
    assert not any("expiry" in r for r in X.log_rows(X.day_state("2026-11-13", ones), "15:31:00"))


def test_for_frame_reads_the_expiry_day_from_the_frames_dte(monkeypatch):
    seen = {}
    monkeypatch.setattr(X.ruler, "ones_of", lambda day, idx="NIFTY": _ones() if idx == "NIFTY" else [])
    monkeypatch.setattr(X, "adr_of", lambda day: None)
    monkeypatch.setattr(X.valuearea, "of_day", lambda d: (VA, None))
    monkeypatch.setattr(X, "day_state", lambda *a, **k: seen.update(k) or {"ok": True})
    fr = {"day": "2026-11-13", "mins": ["09:15", "09:16"]}
    for ctx, want in (({"dte": 0}, True), ({"dte": 2}, False), ({}, None), (None, None)):
        X.for_frame(dict(fr, ctx=ctx))
        assert seen["expiry"] is want, ctx
    X.for_frame(fr)
    assert seen["expiry"] is None                                                         # no ctx at all: not known, never False


# ---------------------------------------------------------------- Task 5: the in-trade read (shadow)

def _b(h, l, c, vwap=100, u1=110):
    return {"h": h, "l": l, "c": c, "vwap": vwap, "u1": u1}


BUYP = {"t": "10:00", "side": "BUY", "S": 1, "px": 100}                                   # entered at the 10:02 close
SELLP = {"t": "10:00", "side": "SELL", "S": -1, "px": 100}
R = lambda bars, pos=BUYP, upto="10:30", lad=None, spot=None: X.trade_read(bars, pos, X.M(upto), lad, spot)   # noqa: E731


def test_my_side_is_pushing_resting_or_flattening():
    assert R({"10:02": _b(101, 99, 100)}) is None and R({"10:05": _b(105, 99, 104)}, upto="10:04") is None   # no 3-min close after the entry yet
    assert R({"10:05": _b(105, 99, 104)})["mine"] == "pushing"
    assert R({"10:02": _b(999, 99, 100), "10:05": _b(105, 99, 104), "10:08": _b(107, 103, 106)})["mine"] == "pushing"   # the entry bar's high is not hers
    assert R({"10:05": _b(107, 99, 106), "10:08": _b(106, 103, 104)})["mine"] == "resting"       # 3 off the best, sigma 10, above VWAP
    assert R({"10:05": _b(107, 99, 106), "10:08": _b(106, 103, 104), "10:11": _b(999, 0, 0)}, upto="10:10")["mine"] == "resting"   # nothing after upto
    assert R({"10:05": _b(107, 99, 106, 90, 100), "10:08": _b(106, 96, 97, 90, 100)})["mine"] == "flattening"    # 10 off = 1 sigma, never crossed VWAP
    assert R({"10:05": _b(107, 99, 106, 90, 100), "10:08": _b(106, 96, 97.5, 90, 100)})["mine"] == "resting"     # 9.5 off: under 1 sigma
    far = lambda c1, c2: {"10:05": _b(107, 99, c1, 100, 150), "10:08": _b(106, 97, c2, 100, 150)}                # noqa: E731  sigma 50
    assert R(far(106, 99))["mine"] == "flattening"                                             # closed above VWAP, now below it
    assert R(far(99, 98))["mine"] == "resting"                                                 # never closed on her side: no re-cross
    assert R({"10:05": _b(101, 93, 94), "10:08": _b(98, 92, 93)}, SELLP)["mine"] == "pushing"   # a SELL: the low
    assert R({"10:05": _b(101, 93, 94, 100, 150), "10:08": _b(102, 95, 101, 100, 150)}, SELLP)["mine"] == "flattening"
    assert R({"10:05": _b(101, 93, 94, 100, 150), "10:08": _b(99, 95, 98, 100, 150)}, SELLP)["mine"] == "resting"


def _oi(side, *vals):
    """A ladder whose `side` writers at the money hold vals[0] at the entry close (10:02), then vals[1:] at 10:05, 10:08, ..."""
    return {X.HM(X.M("10:02") + 3 * k): {side: {"100": v, "500": 7 * k}} for k, v in enumerate(vals) if v is not None}


def _flat(n):
    return {X.HM(X.M("10:05") + 3 * k): _b(107 - k, 99, 104) for k in range(n)}            # after the first bar: resting


def test_the_other_side_is_leaving_holding_or_building():
    spot = {"10:02": 101}
    o = lambda *v, pos=BUYP: X.trade_read(_flat(len(v) - 1), pos, X.M("11:00"), _oi("pe" if pos["S"] < 0 else "ce", *v), spot)["other"]   # noqa: E731
    assert o(10, 8) == "leaving" and o(10, 8, 7) == "leaving" and o(10, 8, 8) == "leaving"      # at their lowest since the entry, below it
    assert o(10, 12) == "holding" and o(10, 10) == "holding"                                    # the lowest, but not a cut
    assert o(10, 8, 9) == "building" and o(10, 12, 15) == "building"                           # off the low and up on the last bar
    assert o(10, 12, 15, 14) == "holding" and o(10, 8, 7, 9, 8.5) == "holding"                  # off the low, down on the last bar
    assert o(10, 8, 9, pos=SELLP) == "building" and o(10, 8, 7, pos=SELLP) == "leaving"         # a SELL reads the put writers
    r = X.trade_read(_flat(2), BUYP, X.M("11:00"), _oi("pe", 10, 8, 9), spot)                   # a BUY never reads the puts
    assert r["other"] is None and "other side: could not check — no strikes near ATM on the ladder" in r["line"]


def test_the_read_word_and_its_line():
    spot = {"10:02": 101}
    rest = {"10:05": _b(107, 99, 106), "10:08": _b(106, 103, 104)}
    flat = {"10:05": _b(107, 99, 106), "10:08": _b(106, 95, 96, 98, 108)}
    r = X.trade_read(rest, BUYP, X.M("10:10"), _oi("ce", 10, 8, 7), spot)
    assert r == {"word": "HOLD", "mine": "resting", "other": "leaving",
                 "line": "READ  HOLD · my side resting · other side leaving · absorbed: not read here · advice only"}
    r = X.trade_read(rest, BUYP, X.M("10:10"), _oi("ce", 10, 8, 9), spot)
    assert (r["word"], r["mine"], r["other"]) == ("WATCH", "resting", "building")
    assert r["line"] == ("READ  WATCH · my side resting · other side building · absorbed: not read here · advice only"
                         " · exit read if the call writers keep building and price loses VWAP 100f")
    r = X.trade_read(flat, BUYP, X.M("10:10"), _oi("ce", 10, 8, 7), spot)
    assert (r["word"], r["mine"], r["other"]) == ("WATCH", "flattening", "leaving") and r["line"].endswith("price loses VWAP 98f")
    r = X.trade_read(flat, BUYP, X.M("10:10"), _oi("ce", 10, 8, 9), spot)
    assert r["line"] == "READ  EXIT READ · my side flattening · other side building · absorbed: not read here · advice only"
    s = X.trade_read({"10:05": _b(101, 93, 94), "10:08": _b(99, 95, 98)}, SELLP, X.M("10:10"), _oi("pe", 10, 8, 9), spot)
    assert s["word"] == "WATCH" and "the put writers keep building" in s["line"]


def test_a_part_that_could_not_be_read_is_named_and_the_word_comes_from_the_rest():
    rest = {"10:05": _b(107, 99, 106), "10:08": _b(106, 103, 104)}
    flat = {"10:05": _b(107, 99, 106), "10:08": _b(106, 95, 96, 98, 108)}
    r = X.trade_read(rest, BUYP, X.M("10:10"), None, None)
    assert r["other"] is None and r["word"] == "HOLD"
    assert r["line"] == "READ  HOLD · my side resting · other side: could not check — no OI ladder · absorbed: not read here · advice only"
    r = X.trade_read(flat, BUYP, X.M("10:10"), None, None)
    assert r["word"] == "WATCH" and "other side: could not check — no OI ladder" in r["line"] and "exit read if the call writers" in r["line"]
    lad = _oi("ce", 10, 8, 9)
    why = lambda lad, spot: X.trade_read(rest, BUYP, X.M("10:10"), lad, spot)["line"].split(" · ")[2]   # noqa: E731
    assert why(lad, {}) == "other side: could not check — no spot" and why(lad, {"10:08": 101}) == "other side: could not check — no spot at 10:02"
    assert why({t: v for t, v in lad.items() if t != "10:08"}, {"10:02": 101}) == "other side: could not check — no OI ladder at 10:08"
    assert why({t: v for t, v in lad.items() if t != "10:02"}, {"10:02": 101}) == "other side: could not check — no OI ladder at 10:02"
    three = X.trade_read(_flat(3), BUYP, X.M("10:13"), _oi("ce", 10, 7, None, 9), {"10:02": 101})   # off the 10:05 low; the bar before is unread
    assert three["other"] is None and "other side: could not check — no OI ladder at 10:08" in three["line"]
    assert X.trade_read(_flat(3), BUYP, X.M("10:13"), _oi("ce", 10, 8, None, 7), {"10:02": 101})["other"] == "leaving"   # the low of the bars read
    nb = X.trade_read({"10:05": _b(107, 99, 106), "10:08": dict(_b(106, 103, 104), u1=None)}, BUYP, X.M("10:10"), _oi("ce", 10, 8, 9), {"10:02": 101})
    assert nb["mine"] is None and nb["word"] == "WATCH" and "my side: could not check — no bands on this bar" in nb["line"]


def test_the_read_rides_the_in_trade_lines_and_logs_one_row_per_word_change(tmp_path):
    ones = _ones()
    seen, p = [], str(tmp_path / "exec" / "d.jsonl")
    assert X.day_state("2026-11-13", ones, upto="10:22")["read"] is None                     # in the 10:18 SELL, no 3-min close after it yet
    for m in range(X.M("10:23"), X.M("15:00")):
        ex = X.day_state("2026-11-13", ones, upto=X.HM(m))
        rd, rows = ex["read"], [r for r in X.log_rows(ex, X.HM(m) + ":30") if r["kind"] == "read"]
        if not ex["plan_b"]["open"]:
            assert rd is None and not rows and not any(str(x).startswith("READ  ") for x in ex["path"] or ())
            continue
        op = ex["plan_b"]["open"]
        if m < X.M(op["t"]) + 5:                                                             # no 3-min close after this entry yet
            assert rd is None and not rows
            continue
        assert rd and len(rows) == 1 and rows[0]["key"] == f"T|{op['t']}|{rd['n']}|{rd['word']}" and rows[0]["trade"] == op["t"]
        assert (rows[0]["side"], rows[0]["word"], rows[0]["mine"], rows[0]["other"], rows[0]["t"]) == (op["side"], rd["word"], rd["mine"], rd["other"], X.HM(m))
        assert "other side: could not check — no OI ladder" in rd["line"]                    # this fixture has no chain
        assert (ex["path"][-1] == rd["line"]) is (ex["state"] == "IN TRADE")                 # under the in-trade lines, not on a trigger's
        seen.append((op["t"], rd["word"], X.append_log(p, rows)))
    assert seen, "the fixture day has no open plan trade to read"
    changes = 1 + sum(1 for a, b in zip(seen, seen[1:]) if a[:2] != b[:2])
    assert sum(w for _, _, w in seen) == changes                                             # written only when the word differs from the last
    assert all(w == (i == 0 or seen[i - 1][:2] != s[:2]) for i, s in enumerate(seen) for w in [s[2]])


def test_the_read_word_only_steps_up_until_a_new_best():
    r = lambda word, mine: {"word": word, "mine": mine, "other": None, "line": f"READ  {word} · my side {mine} · advice only" + (" · exit read if the put writers keep building and price loses VWAP 100f" if word == "WATCH" else "")}   # noqa: E731
    raw = [r("HOLD", "resting"), r("WATCH", "resting"), r("HOLD", "resting"), r("EXIT READ", "flattening"), r("WATCH", "flattening"),
           r("HOLD", "pushing"), r("WATCH", "pushing"), r("HOLD", "resting")]
    got = X._steady(raw)
    assert [w["word"] for w in got] == ["HOLD", "WATCH", "WATCH", "EXIT READ", "EXIT READ", "HOLD", "WATCH", "WATCH"]
    assert got[4]["line"] == "READ  EXIT READ · my side flattening · advice only · held until a new best"   # the raw WATCH tail is dropped
    assert got[5]["line"] == raw[5]["line"] and got[1]["line"] == raw[1]["line"]                           # a fresh word keeps its own line


def test_the_absorbed_part_reads_the_frames_signs_against_her_side_from_the_best_bar_on():
    b = lambda h, l, c: {"h": h, "l": l, "c": c, "vwap": 90.0, "u1": 100.0}                           # noqa: E731
    bars3 = {"10:05": b(101, 99, 100), "10:08": b(110, 100, 109), "10:11": b(109, 104, 105)}           # a BUY: best 110 on the 10:08 bar
    pos = {"t": "10:00", "S": 1, "px": 100.0, "side": "BUY"}
    rd = lambda signs: X.trade_read(bars3, pos, X.M("10:11"), None, None, 50, signs)                   # noqa: E731
    assert "absorbed" not in rd(None) and "absorbed: not read here" in rd(None)["line"]              # not passed: never a "no"
    assert rd([])["absorbed"] is False and "absorbed: no" in rd([])["line"] and rd([])["word"] == "HOLD"
    top = rd([{"at": "10:07", "isHigh": True, "px": 110}])
    assert top["absorbed"] is True and top["word"] == "WATCH" and "absorbed: TOP SIGNS 10:07" in top["line"]
    assert rd([{"at": "10:07", "isHigh": False}])["absorbed"] is False                                 # a bottom sign is with a BUY
    assert rd([{"at": "10:04", "isHigh": True}])["absorbed"] is False                                  # before the bar that made the best
