import json
"""Rebuilding a morning must not invent one.

Every case injects `fetch`, so nothing here touches the network or a token.
The rules being pinned are the ones that would fail SILENTLY if broken: a
wrong baseline shifts every row without raising, a missing side written as 0.0
reads as "flat" rather than "not observed", and a reconstruction that
overwrote a recorded mark would replace an observation with a guess.

Live agreement is measured against the socket's own recording rather than
asserted here: 2026-08-07, 122 overlapping marks, per-strike oi_chg exact on
82% of values, and the AGGREGATE the table actually shows within a median
1.45% -- the same order as the 1-2% `oi_flow` already documents against the
reference tool it was reverse-engineered from.
"""

import chain_backfill as cb


def _candles(rows, day="2026-08-07"):
    """What `upstox_rest.intraday` actually returns: a bare list of
    `[iso_ts, o, h, l, c, volume, open_interest]`, NEWEST FIRST. `rows` is
    given oldest-first for readability and reversed here, so a test reads in
    session order while the fixture stays wire-accurate."""
    return [[f"{day}T{t}:00+05:30", c, c, c, c, 0, oi]
            for t, c, oi in reversed(rows)]


def _fetch_of(by_key):
    def fetch(key, _tok):
        return by_key.get(key, [])
    return fetch


# ---- baseline ---------------------------------------------------------------

def test_the_baseline_is_the_days_first_candle():
    """`oi_chg` means "since the open" on the live path too, so this anchor is
    the whole comparison. Off by one candle shifts every row and raises
    nothing."""
    fetch = _fetch_of({"K": _candles([("09:15", 100.0, 1000),
                                      ("09:16", 101.0, 1500),
                                      ("09:17", 102.0, 1200)])})
    hist, base, _px = cb._minute_leg("K", "tok", fetch)
    assert base == 1000
    assert hist == {"09:15": 1000.0, "09:16": 1500.0, "09:17": 1200.0}


def test_premium_rides_off_the_same_candle_as_the_oi():
    """The UI's OI x premium paint needs both axes, and the candle already
    carries both -- so the premium half costs no extra request and no extra
    rate-limit budget. A LEVEL, not a change from the open: `k` is a change
    because the live chain publishes `oi_chg`, and there is no such convention
    for premium."""
    fetch = _fetch_of({"K": _candles([("09:15", 41.25, 1000),
                                      ("09:16", 55.80, 1500)])})
    _hist, _base, px = cb._minute_leg("K", "tok", fetch)
    assert px == {"09:15": 41.25, "09:16": 55.80}


def test_an_instrument_that_served_nothing_is_not_an_error():
    """A strike that never traded is a real answer, not a failure."""
    assert cb._minute_leg("K", "tok", _fetch_of({})) == ({}, None, {})


# ---- the grid ---------------------------------------------------------------

def _keys_of(_k):
    return {"CE": "24000CE", "PE": "24000PE"}


def _grid(monkeypatch, fetch, strikes=(24000,)):
    monkeypatch.setattr(cb, "_spot_series",
                        lambda i, t, f=None: {"09:15": 24000.0, "09:16": 24010.0})
    return cb.minute_grid("NIFTY", list(strikes), "tok", gap_s=0,
                          fetch=fetch, keys_of=_keys_of)


def _both_sides():
    return _fetch_of({
        "24000CE": _candles([("09:15", 10.0, 1000), ("09:16", 11.0, 1600)]),
        "24000PE": _candles([("09:15", 20.0, 2000), ("09:16", 21.0, 1700)]),
    })


def test_change_is_measured_from_the_open_not_the_previous_mark(monkeypatch):
    g = _grid(monkeypatch, _both_sides())
    assert g["09:15"]["k"][24000] == (0.0, 0.0)        # the open is its own zero
    assert g["09:16"]["k"][24000] == (600.0, -300.0)


def test_spot_rides_along(monkeypatch):
    assert _grid(monkeypatch, _both_sides())["09:16"]["spot"] == 24010.0


def test_the_rebuilt_grid_carries_premium_per_strike(monkeypatch):
    """The point of the whole follow-up: after a late start the UI can compute
    OI-change AND premium-change per window for the morning, so the 4-state
    paint fills instead of staying half-blind."""
    g = _grid(monkeypatch, _both_sides())
    assert g["09:15"]["px"][24000] == (10.0, 20.0)
    assert g["09:16"]["px"][24000] == (11.0, 21.0)


def test_premium_and_oi_always_cover_the_same_marks(monkeypatch):
    """They come off the SAME candle, and `candles_to_arrays` drops any row
    whose OHLC will not parse -- so a row cannot contribute OI without also
    contributing a close. That is why premium does not gate the mark: it
    cannot be the thing that is missing.

    Pinned because the alternative was believed and tested for on the way
    here: a fixture with a null close looks like "OI but no premium" and is
    actually a row that never reaches either series. The `.get(m)` in
    `minute_grid` stays as the honest shape if that ever changes -- a None
    there would mean "not observed", never a zero premium.
    """
    g = _grid(monkeypatch, _both_sides())
    for m, rec in g.items():
        assert set(rec["px"]) == set(rec["k"]), m
        assert all(None not in pair for pair in rec["px"].values()), m


def test_a_leg_that_serves_nothing_still_drops_the_whole_mark(monkeypatch):
    """The OI rule is unchanged by premium riding along: `oi_flow` SUMS the
    row, so a mark missing one strike shows a dip that never happened."""
    fetch = _fetch_of({
        "24000CE": _candles([("09:15", 10.0, 1000), ("09:16", 11.0, 1600)]),
        "24000PE": _candles([("09:15", 20.0, 2000)]),          # no 09:16
    })
    g = _grid(monkeypatch, fetch)
    assert "09:16" not in g


def test_every_rebuilt_mark_says_it_was_rebuilt(monkeypatch):
    """The non-negotiable: backfilled data stays distinguishable from
    live-observed data end to end. `src` travels WITH the mark rather than in
    a parallel structure, because a parallel structure is somewhere for two
    truths to drift apart."""
    g = _grid(monkeypatch, _both_sides())
    assert all(rec["src"] == "backfill" for rec in g.values())


def test_the_live_writer_sets_no_src_so_absent_means_observed():
    """`ChainState.update` is the socket's own path. If it ever started
    writing a `src`, "absent means observed" would quietly stop being true and
    every backfilled row would read as live."""
    import inspect

    from chain_metrics import ChainState
    body = inspect.getsource(ChainState.update)
    assert '"src"' not in body and "'src'" not in body


def test_a_mark_missing_one_side_is_dropped_not_zero_filled(monkeypatch):
    """The bug this caught against live data on 2026-08-07. A side with no
    candle written as 0.0 claims "no change"; the truth is "not observed" --
    and `oi_flow` SUMS the row, so a partial mark shows a dip that never
    happened."""
    fetch = _fetch_of({
        "24000CE": _candles([("09:15", 10.0, 1000), ("09:16", 11.0, 1600)]),
        "24000PE": _candles([("09:15", 20.0, 2000)]),          # no 09:16
    })
    g = _grid(monkeypatch, fetch)
    assert "09:15" in g and "09:16" not in g


def test_a_strike_with_no_baseline_drops_the_mark(monkeypatch):
    fetch = _fetch_of({
        "24000CE": _candles([("09:15", 10.0, 1000)]),
        "24000PE": {"data": {"candles": []}},
    })
    assert _grid(monkeypatch, fetch) == {}


# ---- merging into a live state ---------------------------------------------

class _State:
    def __init__(self, minutes=None):
        self.minutes = dict(minutes or {})


def test_a_recorded_mark_is_never_overwritten(monkeypatch):
    """An observation always beats a reconstruction. The socket saw what it
    saw; this is rebuilt from candles and yields to it."""
    monkeypatch.setattr(cb, "minute_grid",
                        lambda *a, **k: {"09:15": {"spot": 1.0, "k": {1: (9, 9)}}})
    st = _State({"09:15": {"spot": 999.0, "k": {1: (1, 1)}}})
    assert cb.backfill_minutes(st, "NIFTY", [1], "tok", before=None) == 0
    assert st.minutes["09:15"]["spot"] == 999.0


def test_nothing_at_or_after_the_first_recorded_mark_is_written(monkeypatch):
    monkeypatch.setattr(cb, "minute_grid", lambda *a, **k: {
        "09:15": {"spot": 1.0, "k": {1: (1, 1)}},
        "12:38": {"spot": 2.0, "k": {1: (2, 2)}},
        "12:39": {"spot": 3.0, "k": {1: (3, 3)}},
    })
    st = _State()
    assert cb.backfill_minutes(st, "NIFTY", [1], "tok", before="12:38") == 1
    assert sorted(st.minutes) == ["09:15"]


def test_with_no_recorded_marks_everything_is_fair_game(monkeypatch):
    monkeypatch.setattr(cb, "minute_grid", lambda *a, **k: {
        "09:15": {"spot": 1.0, "k": {1: (1, 1)}},
        "09:16": {"spot": 2.0, "k": {1: (2, 2)}},
    })
    assert cb.backfill_minutes(_State(), "NIFTY", [1], "tok", before=None) == 2


def test_the_backfill_is_on_disk_and_a_restart_reads_the_same_morning(monkeypatch):
    """P2-06: the rebuilt marks are written once, tagged backfilled; a second process (REST down) holds the
    same morning from the file, and a file mark wins over a fresh fetch so two processes never differ."""
    import json as _json
    import os
    monkeypatch.setattr(cb, "minute_grid", lambda *a, **k: {
        "09:15": {"spot": 1.0, "k": {23000: (1, 1)}, "px": {23000: (41.25, 55.8)}, "src": "backfill"},
        "09:16": {"spot": 2.0, "k": {23000: (2, 2)}, "px": {23000: (42.0, 55.0)}, "src": "backfill"},
        "15:35": {"spot": 3.0, "k": {23000: (3, 3)}, "px": {23000: (None, None)}, "src": "backfill"},
    })
    st = _State()
    assert cb.backfill_minutes(st, "NIFTY", [23000], "tok", before=None, day="2026-09-29") == 2
    rows = [_json.loads(x) for x in open(cb.path("2026-09-29", "NIFTY"), encoding="utf-8")]
    assert [r["t"] for r in rows] == ["09:15", "09:16"] and all(r["backfilled"] is True and r["src"] == "backfill" for r in rows)
    assert os.sep + "data" + os.sep not in os.path.abspath(cb.DIR)[len(os.path.abspath(os.sep)):] or "tmp" in cb.DIR.lower()
    # the restart: REST raises, the file serves; the same marks, the same values, int strikes and (ce, pe) pairs back
    monkeypatch.setattr(cb, "minute_grid", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("401")))
    st2 = _State()
    assert cb.backfill_minutes(st2, "NIFTY", [23000], "tok", before=None, day="2026-09-29") == 2
    assert st2.minutes == st.minutes and st2.minutes["09:15"]["k"] == {23000: (1, 1)} and st2.minutes["09:15"]["px"][23000] == (41.25, 55.8)
    # a fresh fetch that disagrees with the file does not change what an earlier process held; nothing is re-written
    monkeypatch.setattr(cb, "minute_grid", lambda *a, **k: {"09:15": {"spot": 9.0, "k": {23000: (9, 9)}, "px": {}, "src": "backfill"}})
    st3 = _State()
    cb.backfill_minutes(st3, "NIFTY", [23000], "tok", before=None, day="2026-09-29")
    assert st3.minutes["09:15"]["spot"] == 1.0 and len(open(cb.path("2026-09-29", "NIFTY"), encoding="utf-8").readlines()) == 2


# ---- the poller's side of the hook -----------------------------------------

def test_the_poller_does_not_backfill_on_dhan(monkeypatch):
    """Dhan's REST does not serve per-strike option OI history in this shape.
    Half a morning is worse than none, so that path declines outright."""
    import chain_live
    monkeypatch.setattr(chain_live, "_broker", lambda: "dhan")
    called = []
    monkeypatch.setattr(cb, "start_backfill", lambda *a, **k: called.append(a))
    p = chain_live.ChainPoller.__new__(chain_live.ChainPoller)
    p.states = {"NIFTY": _State()}
    p._kick_backfill("NIFTY", {"strikes": [{"k": 1}]})
    assert called == []


def test_the_flag_reaches_the_trending_oi_rows(monkeypatch):
    """End to end: a mark rebuilt from candles must be readable AS rebuilt on
    the row a screen renders. The morning of a server started at 11:00 is
    worth having and is not the same evidence as an observation -- REST
    candles carry no IV, no greeks and nothing gamma-weighted."""
    from chain_metrics import ChainState
    st = ChainState()
    st.minutes = {
        "09:15": {"spot": 24000.0, "k": {24000: (0.0, 0.0)}, "src": "backfill"},
        "09:30": {"spot": 24050.0, "k": {24000: (500.0, -200.0)},
                  "src": "backfill"},
        "11:00": {"spot": 24100.0, "k": {24000: (900.0, -100.0)}},
    }
    rows = {r["time"]: r for r in st.oi_flow(interval=15)}
    assert rows["09:30"]["backfill"] is True
    assert rows["11:00"]["backfill"] is False


def test_premium_reaches_the_rows_for_the_selected_strikes():
    """What the UI joins on: `row.time` + `row.px[strike]`, differenced across
    rows for premium change per window -- the same rows that already carry
    `backfill`, so both axes of a mark are always one population."""
    from chain_metrics import ChainState
    st = ChainState()
    st.minutes = {
        "09:15": {"spot": 24000.0, "k": {24000: (0.0, 0.0), 24200: (0.0, 0.0)},
                  "px": {24000: (41.25, 88.6), 24200: (12.0, 150.0)},
                  "src": "backfill"},
        "09:30": {"spot": 24050.0, "k": {24000: (500.0, -200.0),
                                         24200: (900.0, -50.0)},
                  "px": {24000: (55.8, 70.1), 24200: (18.4, 132.0)},
                  "src": "backfill"},
    }
    rows = {r["time"]: r for r in st.oi_flow(interval=15, strikes=[24000])}
    assert rows["09:30"]["px"] == {24000: (55.8, 70.1)}   # selection only
    assert rows["09:30"]["backfill"] is True
    # premium CHANGE is the caller's subtraction over its own window
    assert round(rows["09:30"]["px"][24000][0]
                 - rows["09:15"]["px"][24000][0], 2) == 14.55


def test_a_book_wide_call_ships_no_per_strike_premium():
    """A premium sum across strikes is not a quantity, and the whole chain
    would be ~180KB per poll. Empty, and the endpoint says why."""
    from chain_metrics import ChainState
    st = ChainState()
    st.minutes = {"09:15": {"spot": 24000.0, "k": {24000: (0.0, 0.0)},
                            "px": {24000: (41.25, 88.6)}},
                  "09:30": {"spot": 24050.0, "k": {24000: (500.0, -200.0)},
                            "px": {24000: (55.8, 70.1)}}}
    assert all(r["px"] == {} for r in st.oi_flow(interval=15))


def test_a_mark_written_before_premium_existed_does_not_raise():
    """`_warm_start` replays this tool's own persisted snapshots, and a
    restart mid-upgrade can hand `oi_flow` a mark with no `px` key at all.
    Absent must read as empty, never as a KeyError that takes the table
    down."""
    from chain_metrics import ChainState
    st = ChainState()
    st.minutes = {"09:15": {"spot": 24000.0, "k": {24000: (0.0, 0.0)}},
                  "09:30": {"spot": 24050.0, "k": {24000: (500.0, -200.0)}}}
    assert [r["px"] for r in st.oi_flow(interval=15, strikes=[24000])] == [{}, {}]


def test_a_broken_backfill_never_takes_the_poller_down(monkeypatch):
    """A missing morning is worse than no morning; both are far better than a
    chain poller that will not start."""
    import chain_live
    monkeypatch.setattr(chain_live, "_broker", lambda: "upstox")
    monkeypatch.setattr(cb, "start_backfill",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    p = chain_live.ChainPoller.__new__(chain_live.ChainPoller)
    p.states = {"NIFTY": _State()}
    p._kick_backfill("NIFTY", {"strikes": [{"k": 1}]})   # must not raise


def test_a_hole_in_the_middle_of_the_day_is_filled(monkeypatch):
    """2026-09-18: the server was down 10:59-13:13, so the poller recorded
    09:50 and 13:13 with nothing between. The caller passed the FIRST recorded
    mark as the cutoff, so every REST minute at or after 09:50 was skipped and
    the hole stayed empty. With the cutoff at NOW instead, the hole fills and
    the two observations are still not clobbered."""
    monkeypatch.setattr(cb, "minute_grid", lambda *a, **k: {
        "09:50": {"spot": 1.0, "k": {1: (9, 9)}},     # observed - must not move
        "11:00": {"spot": 2.0, "k": {1: (2, 2)}},     # the hole
        "12:00": {"spot": 3.0, "k": {1: (3, 3)}},     # the hole
        "13:13": {"spot": 4.0, "k": {1: (9, 9)}},     # observed - must not move
        "14:30": {"spot": 5.0, "k": {1: (5, 5)}},     # at/after now - left alone
    })
    st = _State()
    st.minutes["09:50"] = {"spot": 1.5, "k": {1: (1, 1)}}
    st.minutes["13:13"] = {"spot": 4.5, "k": {1: (4, 4)}}
    assert cb.backfill_minutes(st, "NIFTY", [1], "tok", before="14:30") == 2
    assert sorted(st.minutes) == ["09:50", "11:00", "12:00", "13:13"]
    assert st.minutes["09:50"]["spot"] == 1.5      # observation untouched
    assert st.minutes["13:13"]["spot"] == 4.5


def test_a_restart_after_the_close_rebuilds_the_session_and_nothing_after_it(monkeypatch):
    """2026-09-23, restarted 16:46: REST served option candles to 15:39, the
    cutoff was NOW, so the grid gained 15:30-15:39 -- after-close OI with no
    index spot. fronts.read takes spot off the last mark, found None, and the
    fade gate and the grounding went blind. A 16:46 start must hold exactly
    what a 09:15 start holds: the session, up to 15:29."""
    monkeypatch.setattr(cb, "minute_grid", lambda *a, **k: {
        "15:28": {"spot": 1.0, "k": {1: (1, 1)}},
        "15:29": {"spot": 2.0, "k": {1: (2, 2)}},
        "15:30": {"spot": None, "k": {1: (3, 3)}},     # after the close
        "15:39": {"spot": None, "k": {1: (4, 4)}},     # after the close
    })
    st = _State()
    assert cb.backfill_minutes(st, "NIFTY", [1], "tok", before="16:46") == 2
    assert sorted(st.minutes) == ["15:28", "15:29"]
    assert st.minutes["15:29"]["spot"] == 2.0


def test_a_restart_backfills_without_waiting_for_a_poll(tmp_path, monkeypatch):
    """The poller does not poll outside market hours, so a restart after the
    close never reached the post-poll backfill trigger and the day's holes
    stayed empty (2026-09-18). The warm start has the strike window already —
    it is in the snapshot it just replayed — so it fires the backfill itself."""
    import chain_live
    day = tmp_path / "chain_NIFTY_2026-09-18.jsonl"
    snap = {"ts": "10:30:00", "strikes": [{"k": 23000}, {"k": 23100}]}
    day.write_text(json.dumps(snap) + "\n", encoding="utf-8")

    called = []

    class Poller:
        states, prevs = {}, {}
        _backfilled = set()
        _kick_backfill = lambda self, idx, s: called.append((idx, s))

    p = Poller()
    monkeypatch.setattr(chain_live, "t_years", lambda *a, **k: 0.01)
    monkeypatch.setattr(chain_live.ChainState, "update", lambda *a, **k: None)
    chain_live.ChainPoller._warm_start(p, "NIFTY", day, "2026-09-25")

    assert called and called[0][0] == "NIFTY"
    assert called[0][1]["strikes"][0]["k"] == 23000   # the replayed snapshot
    assert "NIFTY" in p._backfilled                   # post-poll path won't repeat


# ---- late-start catch-up Task 4: the strikes cover the day's spot range so far -------------------------------------

_OLD = list(range(25200, 26001, 50))                     # 23 Nov: 17 strikes around the 11:32 ATM 25,600


def test_a_morning_ten_strikes_above_the_start_atm_is_walked():
    """23 Nov: started 11:32 near 25,600s, the 09:15 spot was ~26,100s (10 strikes up) -- its ATM must be in the walk,
    with the window's own margin (8 strikes) past it."""
    ks, left = cb.cover(_OLD, {"09:15": 26101.0, "10:30": 25810.0, "11:31": 25596.0})
    assert 26100 in ks and ks[-1] == 26100 + 8 * 50 and ks[0] == 25200 and left == []
    assert set(_OLD) <= set(ks) and ks == sorted(set(ks))


def test_a_day_inside_the_old_window_walks_exactly_the_old_set():
    assert cb.cover(_OLD, {"09:15": 25610.0, "11:31": 25590.0}) == (_OLD, [])
    assert cb.cover(_OLD, {}) == (_OLD, [])              # no spot series: unchanged
    assert cb.cover([25600], {"09:15": 26100.0}) == ([25600], [])   # no step known: unchanged


def test_the_cap_holds_and_names_the_strikes_left_out():
    """A day wider than the cap: the cap holds, every minute's ATM is kept first, the far margin goes and is named."""
    ks, left = cb.cover(_OLD, {"09:15": 26400.0, "11:31": 25600.0}, cap=25)
    assert len(ks) == 25 and set(range(25600, 26401, 50)) <= set(ks)
    assert left and not set(left) & set(ks) and len(ks) + len(left) == len(set(ks) | set(left))
    assert all(k < 25600 - 4 * 50 or k > 26400 + 4 * 50 for k in left)


def test_minute_grid_walks_the_covered_strikes_and_logs_what_it_left_out(monkeypatch):
    monkeypatch.setattr(cb, "_spot_series", lambda i, t, f=None: {"09:15": 26101.0, "11:31": 25596.0})
    asked, said = [], []
    cb.minute_grid("NIFTY", _OLD, "tok", gap_s=0, fetch=_fetch_of({}),
                   keys_of=lambda k: asked.append(k) or {}, log=said.append)
    assert 26100.0 in asked and len(asked) == 27
    assert any("17 -> 27 strikes" in s for s in said), said
    monkeypatch.setattr(cb, "MAX_STRIKES", 20)
    asked.clear(), said.clear()
    cb.minute_grid("NIFTY", _OLD, "tok", gap_s=0, fetch=_fetch_of({}),
                   keys_of=lambda k: asked.append(k) or {}, log=said.append)
    assert len(asked) == 20 and any("left out (cap 20)" in s for s in said), said


# ---- fix wave 1: a rebuilt minute is the live window around ITS spot ------------------------------------------------

def _kk(k):
    return {"CE": f"{int(k)}CE", "PE": f"{int(k)}PE"}


def _legs_fetch(strikes, marks, drop=()):
    """Every leg has a candle at every mark (OI 1000 + k-offset + minute, close = k/100), except the (key, mark) in drop."""
    by = {}
    for k in strikes:
        for s in ("CE", "PE"):
            key = f"{k}{s}"
            by[key] = _candles([(m, k / 100 + i, 1000 + (k % 1000) + 7 * i)
                                for i, m in enumerate(marks) if (key, m) not in drop])
    return _fetch_of(by)


def _wide(monkeypatch, spots, drop=(), marks=("09:15", "09:16")):
    monkeypatch.setattr(cb, "_spot_series", lambda i, t, f=None: dict(spots))
    walk, _ = cb.cover(_OLD, spots)
    return cb.minute_grid("NIFTY", _OLD, "tok", gap_s=0, fetch=_legs_fetch(walk, marks, drop), keys_of=_kk)


_WIDE = {"09:15": 26101.0, "09:16": 25596.0}         # 09:15 ten strikes above the 17-strike start window


def test_a_far_leg_missing_a_minute_no_longer_drops_it(monkeypatch):
    """26,500 PE is deep ITM at 09:16 (spot 25,596) and outside that minute's window: its missing candle cannot cost the
    mark the old 17-strike walk kept."""
    g = _wide(monkeypatch, _WIDE, drop={("26500PE", "09:16")})
    assert "09:16" in g and 26500 not in g["09:16"]["k"]


def test_a_near_leg_missing_a_minute_still_drops_it(monkeypatch):
    g = _wide(monkeypatch, _WIDE, drop={("25600CE", "09:16")})
    assert "09:16" not in g and "09:15" in g


def test_every_rebuilt_minute_is_the_live_window_around_its_own_spot(monkeypatch):
    import upstox_instruments
    n = upstox_instruments.STRIKES_EACH_SIDE
    g = _wide(monkeypatch, _WIDE)
    assert set(g) == {"09:15", "09:16"}
    for m, rec in g.items():
        atm = round(rec["spot"] / 50) * 50
        assert sorted(rec["k"]) == list(range(atm - n * 50, atm + n * 50 + 1, 50)), m
    assert 26500 in g["09:16"]["px"] and 26500 not in g["09:16"]["k"]     # far premium stays for the lookups


def test_a_day_inside_the_old_window_publishes_exactly_the_old_grid(monkeypatch):
    """The old rule: every given strike gates the mark and joins its row; spot None where the index had no candle."""
    marks = ("09:15", "09:16", "09:17")
    spots = {"09:15": 25610.0, "09:16": 25590.0}            # no 09:17 spot
    g = _wide(monkeypatch, spots, marks=marks)
    want = {}
    for i, m in enumerate(marks):
        k = {kk: (7.0 * i, 7.0 * i) for kk in _OLD}
        px = {kk: (kk / 100 + i, kk / 100 + i) for kk in _OLD}
        want[m] = {"spot": spots.get(m), "k": k, "px": px, "src": "backfill"}
    assert g == want


def test_the_strikes_left_out_by_the_cap_ride_on_the_rows_and_survive_disk(monkeypatch, tmp_path):
    monkeypatch.setattr(cb, "MAX_STRIKES", 20)
    monkeypatch.setattr(cb, "DIR", str(tmp_path))
    g = _wide(monkeypatch, _WIDE)
    left = cb.cover(_OLD, _WIDE, 20)[1]
    assert left and all(rec["left_out"] == left for rec in g.values())
    cb.write_grid("2026-11-20", "NIFTY", g)
    assert all(rec["left_out"] == left for rec in cb.read_grid("2026-11-20", "NIFTY").values())
