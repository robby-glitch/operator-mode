"""tools/trend_sell_log.py -- her trend-sell pattern logged piece by piece (NOTEPAD A420). A synthetic day: a slow rise, a
record 15-min bar at 11:45, a pin at the top at 12:00, the 15-min high held, a negative 15-min bar, then the fall."""
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("trend_sell_log", os.path.join(HERE, "tools", "trend_sell_log.py"))
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)

M = lambda t: int(t[:2]) * 60 + int(t[3:5])        # noqa: E731


def _day():
    """1-min futures {"HH:MM": [o, h, l, c, v, oi, seen]} and Dext 5-min bars [{s, o, h, l, c, vol, delta, oi}]."""
    path = {}
    for m in range(M("09:15"), M("15:30")):
        if m < M("09:30"):
            c = 25000.0
        elif m < M("11:45"):
            c = 25000 + 100 * (m - M("09:30")) / (M("11:45") - M("09:30"))
        elif m < M("12:00"):
            c = 25100 + 50 * (m - M("11:45") + 1) / 15
        elif m < M("12:05"):
            c = [25158, 25153, 25152, 25151.5, 25151][m - M("12:00")]
        elif m < M("12:30"):
            c = 25151 - 6 * (m - M("12:05")) / 25
        elif m < M("13:30"):
            c = 25145 - 155 * (m - M("12:30")) / 60
        else:
            c = 24990.0
        path[m] = c
    ones, prev = {}, 25000.0
    for m, c in sorted(path.items()):
        o = prev
        h, l = max(o, c) + 0.5, min(o, c) - 0.5
        if m == M("12:00"):
            h, l = 25160.0, 25150.0
        ones[T.HM(m)] = [o, h, l, c, 1000.0 if M("11:45") <= m < M("12:00") else 100.0, 11500000 + m, 0]
        prev = c
    five = []
    for s in range(M("09:15"), M("15:30"), 5):
        ms = [ones[T.HM(m)] for m in range(s, s + 5)]
        d = 50
        if M("11:45") <= s < M("12:00"):
            d = 700
        elif M("12:00") <= s < M("12:15"):
            d = 10
        elif M("12:15") <= s < M("12:30"):
            d = -100
        elif s >= M("12:30"):
            d = -80
        five.append({"s": s, "o": ms[0][0], "h": max(x[1] for x in ms), "l": min(x[2] for x in ms), "c": ms[-1][3],
                     "vol": sum(x[4] for x in ms), "delta": d, "oi": 11500000 + (90000 if s == M("11:45") else 0) + s})
    return ones, five


SELL = {"t": "12:03", "side": "SELL", "px": 25150.0, "ext": 25160.0, "extz": 2.14, "vw": 144, "a": "SKIP", "b": "SKIP",
        "kind": "signal", "key": "S|12:03|SELL", "at": "12:06:30"}


def test_her_pattern_completes_at_the_first_15_min_close_with_every_piece_and_is_measured_to_vwap_and_the_band():
    ones, five = _day()
    row = T.row("2026-11-18", SELL, ones, T.fives(five))
    at = row["at_signal"]                                    # causal: only bars closed by 12:06
    assert at["big"]["t"] == "11:45" and at["big"]["delta"] == 2100 and at["pin"]["t"] == "12:00"
    assert at["held_n"] == 0 and at["d15"] == 2100           # the 12:00 15-min bar had not closed: no peek
    assert at["beyond_first15_since"] == "09:31" and at["vwap_slope30"] > 0
    p = row["pattern"]
    assert p["complete"] and p["at"] == "12:30" and p["d15"] == -300 and p["stop"] == 25162.0
    assert p["entry"] == five[[b["s"] for b in five].index(M("12:25"))]["c"]
    assert p["stop_t"] is None and p["vwap_t"] and p["band_t"] and p["best"] > 100
    assert row["after"]["stop_t"] is None and row["after"]["best"] > 100 and row["forward"] is True


def test_no_pin_at_the_top_is_said_and_17_nov_is_in_sample():
    ones, five = _day()
    early = dict(SELL, t="10:30", at="10:33:30", key="S|10:30|SELL", ext=25041.0)
    row = T.row("2026-11-17", early, ones, T.fives(five))
    assert row["pattern"]["complete"] is False and "pin" in row["pattern"]["why"]
    assert row["at_signal"]["pin"] is None and row["forward"] is False
