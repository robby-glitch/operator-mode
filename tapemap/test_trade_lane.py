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
    assert lines(fr) == [("10:14", "E1", "▲", "PUSH · 25,100s CE writers covering · fuel for you · NEW FLOOR 24,950s PE"),
                         ("10:40", "E6", "▲", "NEW FLOOR 25,000s PE"),
                         ("10:50", "E6", "▼", "NEW CEILING 25,200s CE ahead · stop 24,950f 50 away · no exit hit")]


def test_futures_oi_runs_and_their_end():
    fr = frame(runs=[{"kind": "COVER", "start": "10:20", "khatam": "11:00", "dir": "▲", "dirs": [["10:20", "▲"]], "meaning": "shorts cover"}])
    assert lines(fr) == [("10:20", "E7", "▲", "SHORT COVERING · price up, futures OI down"), ("11:00", "E8", "·", "SHORT COVERING spent")]
    assert lines(fr, SELL)[0] == ("10:20", "E7", "▼", "SHORT COVERING · price up, futures OI down · stop 25,050f 50 away · no exit hit")


def test_fast_is_drawn_as_a_run_named_by_the_live_oi_run():
    sp = [None] * len(MINS)
    for m in range(S.M("10:20"), S.M("10:30")):
        sp[MINS.index(S.HM(m))] = {"word": "FAST", "dir": 1, "x": 2.3}
    fr = frame(reads={"speed": sp, "signs": []},
               runs=[{"kind": "COVER", "start": "10:10", "khatam": None, "dir": "▲", "dirs": [["10:10", "▲"]]}])
    r = S.lane(fr, BUY)
    assert [x for x in r["lines"] if x["k"] == "E9"] == []                         # drawn, never spoken (9 Nov: 22 changes)
    assert r["fast"] == [["10:20", "10:29", "SHORT COVERING", 1]]


def test_signs_and_big_prints_carry_no_raw_lots():
    fr = frame(reads={"speed": [None] * len(MINS), "signs": [{"t": "10:39", "at": "10:40", "isHigh": True, "px": 25040,
                                                                 "items": ["absorption: 730 lots / 26 pts (effort ×2.6)", "exhaustion: delta +37 → +161"]}]},
               ctx={"bada": [{"kind": "E1", "shown": True, "time": "10:45", "p": 25060, "side": -1, "lots": 900}]})
    assert lines(fr) == [("10:40", "E10", "▼", "TOP SIGNS at 25,040f · absorption, exhaustion · push pausing · stop 24,950f 50 away · no exit hit"),
                         ("10:50", "E11", "▼", "BIG SELLER at 25,060f ahead · one price, 50× a normal cell · stop 24,950f 50 away · no exit hit")]


def test_the_market_state_is_not_in_the_lane():
    ms = [{"word": "TREND ▲", "since": "09:40"}] * len(MINS)
    ms = ms[:MINS.index("10:30")] + [{"word": "TREND ▲ (leg, unconfirmed)", "since": "09:40"}] * 10 + [{"word": "RANGE", "since": "10:40"}] * (len(MINS) - MINS.index("10:40"))
    assert lines(frame(mstate=ms)) == []                                          # not in the lane (9 Nov: 23 changes in one trade)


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


def test_a_floor_is_said_once_per_strike_and_an_oi_run_at_its_start_and_end():
    fr = frame(pushes=[push("10:10", 1, "TOOT", behind={"k": 24950, "side": "PE", "add": 12.0}),
                       push("10:20", 1, "TOOT", behind={"k": 24950, "side": "PE", "add": 5.0}),
                       push("10:25", 1, "TIKI", behind={"k": 25000, "side": "PE", "add": 5.0})],
               runs=[{"kind": "FRESH", "start": "10:40", "khatam": "11:20", "dir": "▼", "dirs": [["10:40", "▼"], ["10:50", "▲"], ["11:00", "▼"]]}])
    got = [(x["k"], x["text"]) for x in S.lane(fr, BUY)["lines"] if x["k"] != "E14"]
    assert got[0] == ("E1", "3 PUSHES your way since 10:14 · 2 broke the wall · NEW FLOOR 25,000s PE")   # 24,950 said, then 25,000
    assert [k for k, _ in got[1:]] == ["E7", "E8"] and got[1][1].startswith("NEW SHORTS")


def test_pushes_the_same_way_merge_across_other_lines_until_a_push_the_other_way():
    fr = frame(pushes=[push("10:10", -1, "TOOT", 24900, "PE"), push("10:20", -1, "TOOT", 24850, "PE"), push("10:30", 1, "TOOT"),
                       push("10:40", -1, "TIKI", 24900, "PE")],
               reads={"speed": [None] * len(MINS), "signs": [{"t": "10:15", "at": "10:16", "isHigh": False, "px": 24910, "items": ["exhaustion"]}]})
    assert [(t, k, d, x.split(" · ")[0]) for t, k, d, x in lines(fr)] == [
        ("10:16", "E10", "▲", "BOTTOM SIGNS at 24,910f"), ("10:24", "E4", "▼", "2 pushes against you since 10:14"),
        ("10:34", "E1", "▲", "PUSH"), ("10:44", "E3", "▼", "sellers pushed")]
