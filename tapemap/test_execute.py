"""EXECUTE THE EDGE (execute.py): synthetic days only, no repo data. Spec docs/superpowers/specs/2026-11-13-execute-edge-design.md."""
import execute as X


def day_ones(path):
    """1-min candles 09:15..15:29 from {HH:MM: price} anchors, flat between them (h = l = c, so stops are exact)."""
    out, px = [], None
    for m in range(X.OPEN, 15 * 60 + 30):
        t = X.HM(m)
        px = path.get(t, px)
        out.append({"t": t, "o": px, "h": px, "l": px, "c": px, "v": 100})
    return out


def sig(t, side, px, ext, bad=False, z=1.5, extz=2.5, **kw):
    S = -1 if side == "SELL" else 1
    e = {"t": t, "side": side, "px": px, "ext": ext, "S": S, "risk": abs(ext - px), "z": z, "bad": bad, "n": 1,
         "xb": X.M(t) - 3, "first": t, "level": px, "narm": 1, "fs": None, "vw": 30, "extz": extz, "deep": extz is None or extz >= X.DEEP,
         "grade": "A" if extz is None or extz >= X.DEEP else None, "tail": True, "cover": None,
         "chk": {"GAP": False, "TREND": bad, "FLOW": False}}
    e.update(kw)
    return e


def test_contract_changed_on_the_day_after_a_monthly_expiry():
    assert X.contract_changed("2026-08-26", "2026-08-25")
    assert X.contract_changed("2026-09-30", "2026-09-29")
    assert X.contract_changed("2026-10-28", "2026-10-27")
    assert not X.contract_changed("2026-08-25", "2026-08-24")
    assert not X.contract_changed("2026-11-16", "2026-11-13")


def test_prev_weekday_skips_the_weekend():
    assert X.prev_weekday("2026-11-16") == "2026-11-13"
    assert X.prev_weekday("2026-11-13") == "2026-11-12"


def test_gap_reads_the_open_against_yesterday():
    prev = day_ones({"09:15": 95, "11:00": 99, "13:00": 90})
    assert X.gap(day_ones({"09:15": 100}), prev, False)["ok"] is False
    assert X.gap(day_ones({"09:15": 100}), prev, False)["text"] == "opened above yesterday's high 99f"
    assert X.gap(day_ones({"09:15": 85}), prev, False)["text"] == "opened below yesterday's low 90f"
    assert X.gap(day_ones({"09:15": 95}), prev, False)["ok"] is True
    assert X.gap(day_ones({"09:15": 95}), None, False)["ok"] is None
    assert X.gap(day_ones({"09:15": 95}), prev, True)["text"].startswith("could not check")


def test_flow_sum_from_the_bar_after_the_extreme_to_the_trigger_close():
    e = {"t": "10:03", "xb": X.M("10:00")}
    assert X.flow_sum({"10:03": -5, "10:04": 2, "10:05": None, "10:02": 99}, e) == -3
    assert X.flow_sum({}, e) is None


def test_vwap_untouched_counts_minutes_since_a_bar_held_vwap():
    bl = [{"t": X.HM(X.OPEN + 3 * k), "h": 101, "l": 99, "vwap": 100 if X.HM(X.OPEN + 3 * k) == "09:36" else 50}
          for k in range(12)]
    assert X.vwap_untouched(bl, "09:45") == 9
    assert X.vwap_untouched(bl[:4], "09:24") is None


def walk(ones, s, deep=True, upto=None, stops=None, bars3=None, adr=None):
    return X._walk(ones, s, bars3 or {}, adr, deep, None if upto is None else X.M(upto), stops)


def test_a_shallow_opposite_signal_is_held_all_signals_flips():
    ones = day_ones({"09:15": 100, "10:20": 95, "10:40": 108, "11:00": 111})
    s = [sig("10:00", "SELL", 100, 110), sig("10:30", "BUY", 95, 90, extz=1.8)]
    b = walk(ones, s)
    assert [(x["side"], x["why"], round(x["pts"])) for x in b["trades"]] == [("SELL", "STOP", -10)]
    assert b["acts"][("10:30", "BUY")] == ("HOLD", "shallow 1.80σ")
    a = walk(ones, s, deep=False)                                       # ALL SIGNALS: the shallow BUY is valid there
    assert [(x["side"], x["why"], round(x["pts"])) for x in a["trades"]] == [("SELL", "FLIP", 5), ("BUY", "15:00", 16)]


def test_a_trade_2r_up_holds_through_a_valid_opposite_signal():
    ones = day_ones({"09:15": 100, "10:20": 88, "11:00": 92})
    b = walk(ones, [sig("10:00", "SELL", 100, 105), sig("10:30", "BUY", 88, 83)])
    assert [(x["why"], round(x["pts"])) for x in b["trades"]] == [("15:00", 8)]
    assert b["acts"][("10:30", "BUY")] == ("HOLD", "you are +2.4R")


def test_trail_exits_on_a_3_min_close_through_vwap_then_leg_paid_skips():
    ones = day_ones({"09:15": 1000, "10:20": 800, "10:50": 850, "11:30": 860})
    bars3 = {"10:50": {"c": 850, "vwap": 840}}                          # a 3-min close back above VWAP
    s = [sig("10:00", "SELL", 1000, 1010), sig("11:00", "BUY", 850, 840)]
    b = walk(ones, s, bars3=bars3, adr=150)
    assert [(x["why"], round(x["pts"])) for x in b["trades"]] == [("TRAIL-VWAP", 150)]
    assert b["won"] == "SELL" and b["acts"][("11:00", "BUY")] == ("SKIP", "LEG ✗")
    nt = walk(ones, s, bars3=bars3, adr=None)                           # no ADR: the trail never arms; +15R up, the BUY is held
    assert [x["why"] for x in nt["trades"]] == ["15:00"] and nt["acts"][("11:00", "BUY")] == ("HOLD", "you are +15.0R")


def test_her_rule_a_shallow_signal_is_taken_when_flat_and_held_against_an_open_trade():
    """A404, her 18 Nov word: shallow is a smaller size, never a skip. Flat -> TAKEN; against an open trade -> still held."""
    ones = day_ones({"09:15": 100, "10:20": 95, "10:40": 108, "11:00": 111})
    flat = [sig("10:00", "SELL", 100, 110, extz=1.8)]
    assert walk(ones, flat)["acts"][("10:00", "SELL")] == ("PAPER", "shallow 1.80σ")              # the 15 Nov plan
    w = X._walk(ones, flat, {}, None, True, None, None, True)
    assert w["acts"][("10:00", "SELL")] == ("TAKEN", "") and [(x["why"], round(x["pts"])) for x in w["trades"]] == [("STOP", -10)]
    s = [sig("10:00", "SELL", 100, 110), sig("10:30", "BUY", 95, 90, extz=1.8)]
    w = X._walk(ones, s, {}, None, True, None, None, True)
    assert w["acts"][("10:30", "BUY")] == ("HOLD", "shallow 1.80σ") and [x["why"] for x in w["trades"]] == ["STOP"]
    bad = X._walk(ones, [sig("10:00", "SELL", 100, 110, bad=True, extz=1.8)], {}, None, True, None, None, True)
    assert bad["acts"][("10:00", "SELL")][0] == "SKIP" and not bad["trades"]                       # TREND still skips it


def test_trail_armed_exits_on_any_opposite_signal_even_a_shallow_one():
    ones = day_ones({"09:15": 1000, "10:20": 800, "11:30": 790})
    b = walk(ones, [sig("10:00", "SELL", 1000, 1010), sig("11:00", "BUY", 800, 790, extz=1.5)], adr=150)
    assert [(x["why"], round(x["pts"])) for x in b["trades"]] == [("TRAIL-SIGN", 200)]
    assert b["acts"][("11:00", "BUY")] == ("SKIP", "LEG ✗ · shallow 1.50σ")     # the trail's +200 is a 2R win: LEG PAID


def test_stand_down_after_three_stops():
    path = {"09:15": 100}
    s = []
    for k, (a, b) in enumerate((("10:00", "10:20"), ("11:00", "11:20"), ("12:00", "12:20"))):
        path[b], path[X.HM(X.M(b) + 5)] = 120, 100                    # every SELL at 100 is stopped at 110
        s.append(sig(a, "SELL", 100, 110))
    s.append(sig("13:00", "SELL", 100, 110))
    w = walk(day_ones(path), s, stops=3)
    assert [x["why"] for x in w["trades"]] == ["STOP"] * 3 and w["stops"] == 3
    assert w["acts"][("13:00", "SELL")] == ("DONE", "3 stops today")
    st, line, tk, ins = X._screen(day_ones(path), s, {"B": w, "A": w}, {"ok": True, "text": ""}, {}, X.M("13:30"), None, None, 50)
    assert st == "DAY END" and line.startswith("STAND DOWN · 3 stops today")


def test_upto_keeps_the_trade_open():
    ones = day_ones({"09:15": 100, "10:20": 95, "10:40": 108, "11:00": 111})
    b = walk(ones, [sig("10:00", "SELL", 100, 110)], upto="10:45")
    assert b["trades"] == [] and b["pos"]["side"] == "SELL" and b["pos"]["stop"] == 110


def test_sessions_left_and_the_roll_week():
    assert X.sessions_left("2026-11-17") == 6 and X.sessions_left("2026-11-18") == 5 and X.sessions_left("2026-11-24") == 1
    assert X.sessions_left("2026-11-25") == 25                         # after the November expiry: December's (29 Dec)


def test_path_reads_the_trade_after_entry():
    ones = day_ones({"09:15": 100, "10:03": 101, "10:10": 90, "10:20": 96})
    bars3 = {X.HM(m): {"c": 96, "h": 101, "l": 95, "vwap": 100, "u1": 104, "d1": 96.5, "u2": 108, "d2": 92} for m in range(X.M("10:02"), X.M("10:40"))}
    f = X._path(ones, bars3, {"t": "10:00", "S": 1, "px": 95, "risk": 5}, X.M("10:40"))
    assert f["best"] == 6 and f["worst"] == -5 and f["r1"] == "10:03" and f["hit"] is True
    assert f["in1"] is False and f["slope"] is False and f["state"] == "HOLDING"


def test_day_state_reads_upto_and_names_a_gap_day():
    # A flat synthetic day has zero sigma, so the zone machine arms on every bar (as it would live): the state is not asserted
    # here; the WAIT and GAP DAY lines are asserted on the screen itself below.
    ones = day_ones({"09:15": 100})
    assert X.day_state("2026-11-13", ones)["state"] == "DAY END"
    ex = X.day_state("2026-11-13", ones, upto="10:00")
    assert ex["ok"] and ex["upto"] == "10:00" and ex["gap"]["ok"] is None
    ex = X.day_state("2026-11-13", ones, prev_ones=day_ones({"09:15": 95, "11:00": 99}), upto="10:00")
    assert ex["gap"]["ok"] is False and ex["line"].endswith("GAP (information): opened above yesterday's high 99f")
    assert X.day_state("2026-11-13", [])["ok"] is False


def test_a_half_saved_bar_is_never_judged():
    """A383 (16 Nov): the frame said 09:29 while the saved tape ended at 09:28, so the 09:27 bar was judged on two of its
    three minutes (a phantom TRIGGER SELL at the low). The brain judges only up to its last saved candle."""
    ones = [b for b in day_ones({"09:15": 100}) if b["t"] <= "09:28"]
    assert X.day_state("2026-11-13", ones, upto="09:29")["upto"] == "09:28"
    assert X.day_state("2026-11-13", ones, upto="09:20")["upto"] == "09:20"     # a replay cut earlier is kept


def test_screen_wait_and_gap_day_lines():
    ones = day_ones({"09:15": 100})
    w = {k: walk(ones, [], upto="10:00") for k in "AB"}
    assert X._screen(ones, [], w, {"ok": True, "text": ""}, {}, X.M("10:00"), None, None, 50) == ("WAIT", "WAIT · no zone armed", None, None)
    gp = {"ok": False, "text": "opened above yesterday's high 99f"}
    assert X._screen(ones, [], w, gp, {}, X.M("10:00"), None, None, 50)[1] == "WAIT · no zone armed · GAP (information): opened above yesterday's high 99f"
    armed = {"SELL": {"first": "10:03", "ext": 25261.0, "band": "u2"}}
    assert X._screen(ones, [], w, {"ok": True, "text": ""}, armed, X.M("10:05"), None, None, 50)[1] == "ARMED SELL · u2 touched 10:03 · extreme 25,261f"


def test_screen_trigger_ticket_and_in_trade_line():
    ones = day_ones({"09:15": 100, "10:20": 95, "10:40": 108, "11:00": 111})
    s = [sig("10:00", "SELL", 100, 110, fs=-50),
         sig("10:30", "BUY", 95, 90, extz=1.8, fs=-40, chk={"GAP": False, "TREND": False, "FLOW": True})]
    gp = {"ok": True, "text": "opened inside yesterday's range"}
    w = {k: walk(ones, s, k == "B", "10:32") for k in "AB"}
    st, line, tk, ins = X._screen(ones, s, w, gp, {}, X.M("10:32"), None, None, 50)
    assert st == "TRIGGER" and line == "HOLD SELL · this BUY: shallow 1.80σ" and tk[-1] == line
    assert tk[0].startswith("BUY 10:30 · try 1 · entry 95f · stop 90f (5)") and "FLOW   no buyers since the bottom -40 · shown, not counted" in tk
    assert "DEEP   extreme 1.80σ ✗ shallow (DEEP from 2.33σ)" in tk and "GAP    opened inside yesterday's range · information" in tk
    w = {k: walk(ones, s, k == "B", "10:45") for k in "AB"}
    st, line, tk, (lines, exits) = X._screen(ones, s, w, gp, {}, X.M("10:45"), None, None, 50)
    assert st == "IN TRADE" and line == "HOLD SELL 100f · EXITS HIT 0 of 4 · wrong only at 110f · GRADE A 5 lots" and tk is None
    assert lines[0] == "NOW -8 · BEST +5 · WORST -8 · stop used 80% of 10" and [x["k"] for x in exits] == ["STOP", "OPPOSITE DEEP", "TRAIL", "15:00"]
    assert exits[1]["text"] == "OPPOSITE · held BUY 10:30 (shallow 1.80σ)" and lines[-1] == "TRAIL could not check: no ADR (needs 5 prior sessions)"


def test_screen_day_end_and_the_card():
    ones = day_ones({"09:15": 100, "10:20": 95})
    s = [sig("10:00", "SELL", 100, 110)]
    w = {k: walk(ones, s) for k in "AB"}
    st, line, _, _ = X._screen(ones, s, w, {"ok": True, "text": ""}, {}, X.M("15:10"), None, None, 50)
    assert st == "DAY END" and line == "DAY END · PLAN +5 (1) · ALL SIGNALS +5 (1)"
    c = X.card({"ok": True, "day": "d", "upto": "15:10", "state": st, "line": line, "ticket": None, "signals": [1]})
    assert c == {"ok": True, "day": "d", "upto": "15:10", "state": st, "line": line, "ticket": None, "last": None, "path": None, "exits": None}
    assert X.card({"ok": False, "why": "x"}) == {"ok": False, "why": "x"}


def test_other_side_oi_reads_writers_near_the_money():
    lad = {"10:02": {"pe": {"24900.0": 10.0, "25000.0": 20.0, "25300.0": 5.0}},
           "10:30": {"pe": {"24900.0": 12.0, "25000.0": 25.0, "25300.0": 1.0}}}
    pos = {"t": "10:00", "S": -1}
    assert X._other_side(lad, {"10:02": 25010.0}, pos, "10:30", 50) == 7.0
    assert X._other_side(None, {}, pos, "10:30", 50) is None


def test_sync_reads_banknifty_and_sensex_from_30_minutes_in():
    pos = {"t": "10:00", "S": -1}
    down, up = day_ones({"09:15": 500, "10:20": 480}), day_ones({"09:15": 500, "10:20": 520})
    assert X._sync({"BANKNIFTY": down, "SENSEX": down}, pos, X.M("10:20")) is None           # under 30 min in: not read
    assert X._sync({"BANKNIFTY": down, "SENSEX": down}, pos, X.M("10:40")) == "ALL 3 WITH YOU · hold"
    assert X._sync({"BANKNIFTY": down, "SENSEX": up}, pos, X.M("10:40")) == "1 of 2 with you"
    assert X._sync({"BANKNIFTY": up, "SENSEX": up}, pos, X.M("10:40")) == "NIFTY alone"
    assert X._sync({"BANKNIFTY": down, "SENSEX": []}, pos, X.M("10:40")) == "SYNC could not check: no SENSEX candles"


def test_log_rows_and_append_log_never_write_twice(tmp_path):
    ex = {"signals": [{"t": "10:00", "side": "SELL", "b": "TAKEN"}],
          "plan_b": {"trades": [{"t": "10:00", "side": "SELL", "x": "11:00", "why": "STOP", "pts": -10.0}]}}
    rows = X.log_rows(ex)
    assert [r["key"] for r in rows] == ["S|10:00|SELL", "C|B|10:00|SELL"]
    p = str(tmp_path / "exec" / "2026-11-13.jsonl")
    assert X.append_log(p, rows) == 2 and X.append_log(p, rows) == 0


def test_for_frame_reads_the_tape_and_the_frame(monkeypatch):
    monkeypatch.setattr(X.ruler, "ones_of", lambda day, idx="NIFTY": day_ones({"09:15": 100}) if day == "2026-11-13" else [])
    monkeypatch.setattr(X, "CANDLES", "no such folder")
    X.adr_of.cache_clear()
    ex = X.for_frame({"day": "2026-11-13", "mins": ["09:15", "10:00"], "delta": [None, 5]})
    X.adr_of.cache_clear()
    assert ex["adr"] is None
    assert ex["ok"] and ex["upto"] == "10:00" and ex["gap"]["text"] == "could not check: no candles for the previous weekday"
    assert X.for_frame({"day": "2026-11-13", "mins": []})["ok"] is False


def test_the_jarvis_card_carries_the_block():
    import jarvis_log
    c = jarvis_log.card({"ok": True, "call": {}, "fut": [100.0], "exec": {"ok": True, "line": "WAIT · no zone armed", "marks": [{"t": "10:00"}]}})
    assert c["exec"] == {"ok": True, "line": "WAIT · no zone armed"}          # the per-signal marks ride the frame, not the card
    assert jarvis_log.card({"ok": True, "call": {}, "fut": [100.0]})["exec"] is None


def test_log_rows_stamp_time_and_live_or_backfill():
    ex = {"signals": [{"t": "10:00", "side": "SELL", "b": "TAKEN"}, {"t": "09:30", "side": "BUY", "b": "SKIP"}],
          "plan_b": {"trades": [{"t": "09:30", "side": "BUY", "x": "09:50", "why": "STOP", "pts": -10.0}]},
          "results": [{"t": "10:00", "side": "SELL", "pts": 30.0}]}
    rows = {r["key"]: r for r in X.log_rows(ex, "10:04:10")}
    assert rows["S|10:00|SELL"]["at"] == "10:04:10" and rows["S|10:00|SELL"]["src"] == "live"      # entry 10:02, seen 2 min later
    assert rows["S|09:30|BUY"]["src"] == "backfill"                                                # entry 09:32, first seen 10:04
    assert rows["C|B|09:30|BUY"]["src"] == "backfill" and rows["R|10:00|SELL"]["kind"] == "result"


def test_xbar_her_side_ahead_on_the_extreme_bar_is_size_3_never_a_skip():
    # A422: a SELL whose extreme bar (09:57-09:59) traded 300 lots with delta -60 = sellers 60 % -> absorbed
    e = sig("10:00", "SELL", 100, 110)
    vol = {t: 100 for t in ("09:57", "09:58", "09:59")}
    assert X.xbar_share({t: -20 for t in vol}, vol, e) == 0.6 and X.xbar_share({t: 20 for t in vol}, vol, e) == 0.4
    assert X.xbar_share({"09:57": -20}, {"09:57": 100}, e) == 0.6 and X.xbar_share({}, {}, e) is None     # a blank minute is left out
    hot = sig("10:00", "SELL", 100, 110, xs=0.6, chk={"GAP": False, "TREND": False, "FLOW": False, "XBAR": True})
    ok = sig("10:00", "SELL", 100, 110, xs=0.4, chk={"GAP": False, "TREND": False, "FLOW": False, "XBAR": False})
    ones = day_ones({"09:15": 100})
    next(b for b in ones if b["t"] == "09:57")["h"] = 110                 # a shooting star on the extreme bar: grade A by the tail
    X._facts(ones, [], [hot, ok], None, False, False)
    assert (hot["grade"], hot["xcut"], ok["grade"], ok["xcut"]) == ("B", True, "A", False) and not hot["bad"]
    gp = {"ok": True, "text": ""}
    assert "XBAR   sellers 60% of the top bar's volume ✗ ahead, yet price made the top: absorbed · size 3" in X._ticket(hot, gp, None, [])
    assert "XBAR   sellers 40% of the top bar's volume ✓ the push was ahead" in X._ticket(ok, gp, None, [])
    assert "XBAR   could not check: no Dext volume on the bar that made the top" in X._ticket(sig("10:00", "SELL", 100, 110), gp, None, [])
    assert X._grade_txt(hot, False).endswith("3 lots (XBAR ✗: 3, not 5)")


def test_alone_scores_one_signal_with_her_stop_to_15_00():
    ones = day_ones({"09:15": 100, "10:20": 95, "10:40": 108, "11:00": 111})
    assert X._alone(ones, sig("10:00", "SELL", 100, 110)) == {"pts": -10, "best": 5, "stop": "11:00"}
    assert X._alone(ones, sig("10:30", "BUY", 95, 90)) == {"pts": 16, "best": 16, "stop": None}


def test_card_says_paper_when_the_plan_holds_a_trade_she_has_not_marked():
    ex = {"ok": True, "state": "IN TRADE", "line": "HOLD SELL 100f · wrong only at 110f", "ticket": None, "plan_b": {"open": {"side": "SELL"}}}
    assert X.card(ex, her=[])["line"].startswith("PAPER · HOLD SELL")
    assert X.card(ex, her=["SELL"])["line"].startswith("HOLD SELL")
    assert X.card(ex)["line"].startswith("HOLD SELL")                       # her trades not known (a replay): unchanged
    assert X.her_dirs([{"idx": "NIFTY", "side": "PE", "role": "buy"}, {"idx": "NIFTY", "side": "CE", "role": "sell", "exit_t": "10:00"},
                       {"idx": "SENSEX", "side": "CE", "role": "buy"}, {"idx": "NIFTY", "side": "CE", "role": "short"}]) == ["SELL", "SELL"]
    assert X.card({"ok": True, "state": "IN TRADE", "line": "x", "ticket": None, "last": ["a", "b"]})["last"] == ["a", "b"]


def test_for_frame_reads_gap_from_the_last_session_with_candles(monkeypatch):
    monkeypatch.setattr(X.ruler, "ones_of", lambda day, idx="NIFTY": day_ones({"09:15": 100}) if day in ("2026-11-11", "2026-11-09") else [])
    X.adr_of.cache_clear()
    ex = X.for_frame({"day": "2026-11-11", "mins": ["09:15", "10:00"], "delta": [None, None]})
    X.adr_of.cache_clear()
    assert ex["gap"]["ok"] is True                                           # 10 Nov has no candles (holiday): 9 Nov is read


def test_her_call_is_logged_against_the_last_signal(tmp_path, monkeypatch):
    import json
    import jarvis_cmd
    monkeypatch.setattr(jarvis_cmd, "DIR", str(tmp_path))
    d = jarvis_cmd.Day("2026-11-13")
    r = d.apply("NIFTY", "took entered at the band", frame={"exec": {"marks": [{"t": "10:54", "side": "SELL", "label": "TAKE"}]}})
    assert r["ok"] and "TOOK SELL 10:54" in r["reply"]
    row = json.loads((tmp_path / "cmd_2026-11-13.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["kind"] == "call" and row["word"] == "TOOK" and row["signal"]["t"] == "10:54" and row["why"] == "entered at the band"
    assert d.apply("NIFTY", "skip", frame={"exec": {"marks": []}})["ok"] is False


def test_the_trigger_path_on_a_saved_day():
    import json
    import os
    ones = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "execute_fut_NIFTY_2026-11-13.json"),
                          encoding="utf-8"))["bars"]
    ex = X.day_state("2026-11-13", ones)
    assert [(s["t"], s["side"]) for s in ex["signals"]] == [("10:18", "SELL"), ("10:54", "SELL")]
    # A404 (her 18 Nov rule): the shallow 10:54 SELL is taken at 3 lots, never a skip (it was PAPER on the 15 Nov plan)
    assert [(s["extz"], s["grade"], s["b"]) for s in ex["signals"]] == [(2.54, "B", "TAKEN"), (2.16, "S", "TAKEN")]
    assert [round(x["pts"]) for x in ex["plan_a"]["trades"]] == [-58, 107] and [round(x["pts"]) for x in ex["plan_b"]["trades"]] == [-58, 107]
    assert [r["t"] for r in ex["results"]] == ["10:18", "10:54"]
    mid = X.day_state("2026-11-13", ones, upto="11:30")
    assert mid["state"] == "IN TRADE" and mid["last"][0].startswith("SELL 10:54") and mid["last"][-1].startswith("TAKE SELL · GRADE S · 3 lots")
    assert "GRADE  S · shallow · 3 lots (your rule: smaller, never a skip)" in mid["last"]
    assert "results" not in mid


def test_marks_carry_the_plans_word_for_every_signal():
    take = X._mark(sig("10:00", "SELL", 100, 110), ("TAKEN", ""), None)
    assert (take["word"], take["label"]) == ("TAKE", "TAKE · GRADE A 5 lots")
    assert take["checks"] == ["DEEP 2.50σ ✓", "GRADE A", "TREND ✓", "LEG ✓"]
    hold = X._mark(sig("10:30", "BUY", 95, 90, extz=1.8), ("HOLD", "shallow 1.80σ"), None)
    assert (hold["word"], hold["label"], hold["line"]) == ("HOLD", "HOLD SELL · shallow 1.80σ", "HOLD SELL · this BUY: shallow 1.80σ")
    ex = X._mark(sig("11:00", "BUY", 80, 75), ("SKIP", "LEG ✗"), {"side": "SELL", "pts": 20.0, "why": "TRAIL-SIGN"})
    assert ex["label"] == "EXIT SELL +20 · SKIP · LEG ✗" and ex["checks"][3] == "LEG ✗" and ex["line"].startswith("EXIT SELL +20 (TRAIL) · SKIP")
    paper = X._mark(sig("10:00", "SELL", 100, 110, extz=2.0), ("PAPER", "shallow 2.00σ"), None)
    assert (paper["word"], paper["label"], paper["checks"][:2]) == ("PAPER", "PAPER · shallow 2.00σ", ["DEEP 2.00σ ✗", "GRADE —"])
    q = X._mark(sig("10:00", "SELL", 100, 110, vw=None, extz=None, deep=True), ("TAKEN", ""), None)
    assert q["checks"][0] == "DEEP ?" and q["checks"][2] == "TREND ?"
