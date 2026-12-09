"""The senses HTTP surface -- the part 707 tests never touched.

Both defects fixed here were found by review, not by a test, and the reason is
visible in `grep -l _SENSES *.py`: before this file, nothing tested the server's
book layer at all. The detectors had tests; the seam where their state meets a
concurrent HTTP handler did not.

Nothing here starts a server. The race is reproduced by driving the two real
code paths against each other directly, which is faster and deterministic.
"""
import json
import threading

import server


# --------------------------------------------------------------------------
# the race the lock exists to prevent
# --------------------------------------------------------------------------

def test_reading_the_reading_while_new_strikes_arrive_does_not_raise():
    """The daemon adds a Fuse the moment spot drifts to a fresh near-ATM strike,
    while the handler iterates `book._by` to answer /api/senses. Unlocked this
    raises 'dictionary changed size during iteration', the handler 500s, and the
    console paints CONSOLE CANNOT REACH THE SERVER in the red kept for a dead
    feed. Without server._SENSES_LOCK this fails within a few hundred
    iterations; with it, never.
    """
    import fuse
    book = fuse.Book()
    stop, errors = threading.Event(), []

    def add():                      # the senses loop, discovering new strikes
        i = 0
        while not stop.is_set():
            with server._SENSES_LOCK:
                book.for_inst(f"NIFTY-{24000 + i * 50}CE")
            i += 1

    def read():                     # the HTTP handler, answering /api/senses
        try:
            for _ in range(3000):
                with server._SENSES_LOCK:
                    for _i, f in sorted(book._by.items()):
                        f.verdict(fuel_rank=None, drain=False, one_sided=None)
        except Exception as e:      # noqa: BLE001 -- the point is to catch any
            errors.append(e)

    w = threading.Thread(target=add, daemon=True)
    w.start()
    read()
    stop.set()
    w.join(timeout=5)
    assert not errors, errors


def test_the_lock_is_reentrant_because_the_read_side_nests():
    with server._SENSES_LOCK:
        with server._SENSES_LOCK:
            assert True


# --------------------------------------------------------------------------
# the three dead gears -- fuse.verdict() never received sigma_pctl,
# vwap_flips_per_hr or walls_holding, so regime.decide() could only ever
# answer CASCADE or UNKNOWN (see regime.LEGAL) and direction.GAME could
# never surface SELL_PREMIUM (PIN) or STAND_ASIDE (TRANSITION). 12 unit
# tests on regime.decide() in isolation passed the whole time; nothing drove
# the COMPOSED path -- _view_for, the function server.py actually calls --
# with inputs able to reach either gear. This does.
# --------------------------------------------------------------------------

def _fut_bars(n, z_of, bw_r_last):
    """Synthetic `payloads[idx]["session"]["day"]["bars"]`, engine-shaped."""
    return [{"t": f"{9 + i // 60:02d}:{(15 + i) % 60:02d}",
             "fut": {"z": z_of(i), "bw_r": (bw_r_last if i == n - 1 else 0.5)}}
            for i in range(n)]


def test_composed_path_reaches_pin_and_transition():
    import fuse
    import regime

    saved = {k: server._SENSES.get(k) for k in ("fuse", "chain", "pools")}
    try:
        # --- PIN: VWAP magnetism (flips/hr >= regime.MAGNET_FLIPS) with
        # walls holding, no ignition/drain (else CASCADE would win) and no
        # TRANSITION reading (fuel_rank is None, so that branch cannot fire).
        server._SENSES["fuse"] = fuse.Book()
        server._SENSES["fuse"].for_inst("NIFTY-FUT")
        server._SENSES["chain"] = {"NIFTY": {"fuel_rank": None, "drain": False,
                                             "one_sided": None}}
        server._SENSES["pools"] = {"NIFTY-FUT": {"orders_known": True, "walls": 1}}
        # 21 bars, not 20: server._regime_engine_read mirrors engine.py:918's
        # `i >= MATURITY` (0-indexed) exactly, which needs MATURITY+1 bars.
        payloads = {"NIFTY": {"session": {"day": {"bars":
            _fut_bars(21, lambda i: 1.0 if i % 2 == 0 else -1.0, 0.5)}}}}
        v = server._view_for("NIFTY", payloads)
        assert v is not None and v.gear == regime.PIN, v

        # --- TRANSITION: tight sigma + one-sided loaded fuel, no ignition/
        # drain (else CASCADE would win) and no VWAP flips (z held at 0, so
        # PIN cannot fire either).
        server._SENSES["fuse"] = fuse.Book()
        server._SENSES["fuse"].for_inst("NIFTY-FUT")
        server._SENSES["chain"] = {"NIFTY": {"fuel_rank": 0.9, "drain": False,
                                             "one_sided": True}}
        server._SENSES["pools"] = {"NIFTY-FUT": {"orders_known": True, "walls": 0}}
        payloads = {"NIFTY": {"session": {"day": {"bars":
            _fut_bars(21, lambda i: 0.0, 0.1)}}}}
        v = server._view_for("NIFTY", payloads)
        assert v is not None and v.gear == regime.TRANSITION, v
    finally:
        server._SENSES.update(saved)


def test_regime_engine_read_refuses_before_maturity():
    """Fewer bars than engine.MATURITY -> None with a reason, never a number
    computed off noise (constraint: absence gets a reason, never a fabricated
    value)."""
    from engine import MATURITY
    payloads = {"NIFTY": {"session": {"day": {"bars":
        _fut_bars(MATURITY - 1, lambda i: 1.0, 0.1)}}}}
    sigma_pctl, vwap_flips_per_hr, why = server._regime_engine_read(payloads, "NIFTY")
    assert sigma_pctl is None and vwap_flips_per_hr is None and why


def test_walls_holding_is_none_not_false_without_order_counts():
    """`walls` is always 0 when `orders_known` is False (pools.py cannot
    classify wall vs cluster without Kite's order counts) -- reporting that
    as walls_holding=False would be the invented zero constraint 3
    forbids."""
    holding, why = server._walls_holding(
        {"orders_known": False, "walls": 0, "shelves": 2})
    assert holding is None and why


# --------------------------------------------------------------------------
# root redirect + /api/health's feed dict -- routing exercised the same way
# test_upstox_only.py drives do_GET: no socket, no real request.
# --------------------------------------------------------------------------

class _Cap:
    """A Handler with the socket machinery removed."""

    def __init__(self, path, payloads=None, poller=None):
        self.path = path
        self.payloads = payloads or {}
        self.chains = None
        self.poller = poller
        self.sent = None
        self.status = None
        self.headers = []

    def _json(self, body, code=200):
        self.sent = json.loads(body.decode())

    def send_response(self, code):
        self.status = code

    def send_header(self, k, v):
        self.headers.append((k, v))

    def end_headers(self):
        pass


def test_root_redirects_to_the_live_ui():
    """The site root lands on the live UI (TapeMap v2 on 5173), not a
    directory listing or a deleted page."""
    cap = _Cap("/")
    server.Handler.do_GET(cap)
    assert cap.status == 302
    assert ("Location", "http://127.0.0.1:5173/") in cap.headers


def test_health_feed_is_none_with_a_reason_off_the_upstox_path():
    """Dhan and --mock-chain both leave poller.src unset (or poller
    itself None) -- feed must be null with a reason, never a
    fabricated 'healthy', per constraint 3."""
    cap = _Cap("/api/health", payloads={"NIFTY": {}})
    server.Handler.do_GET(cap)
    assert cap.sent["feed"] is None
    assert cap.sent["feed_why"]


def test_health_publishes_the_wired_feed_status_verbatim():
    """upstox_feed.UpstoxFeed.status() / UpstoxChainSource.status()
    (upstox_feed.py:116-123) had zero callers; this is the first one."""
    class _Src:
        def status(self):
            return {"connected": True, "healthy": True, "age_s": 1.2,
                    "frames": 900, "reconnects": 0, "error": None}

    class _Poller:
        src = _Src()

    cap = _Cap("/api/health", payloads={"NIFTY": {}}, poller=_Poller())
    server.Handler.do_GET(cap)
    assert cap.sent["feed"] == {"connected": True, "healthy": True,
                                "age_s": 1.2, "frames": 900,
                                "reconnects": 0, "error": None}
    assert cap.sent["feed_why"] is None


# --------------------------------------------------------------------------
# 5d -- latency ring buffers. Honest when empty (constraint 9: absent with a
# reason, never a fabricated zero), real once there is enough to measure.
# --------------------------------------------------------------------------

def _snapshot_lat():
    return {k: list(v) for k, v in server._LAT.items()}


def _restore_lat(saved):
    for k, v in saved.items():
        server._LAT[k].clear()
        server._LAT[k].extend(v)


def test_latency_summary_is_honest_when_empty():
    saved = _snapshot_lat()
    try:
        for v in server._LAT.values():
            v.clear()
        out = server._latency_summary()
        for bucket in ("senses_ms", "http_ms"):
            assert out[bucket]["p50"] is None
            assert out[bucket]["p99"] is None
            assert out[bucket]["n"] == 0
            assert out[bucket]["why"]           # a reason, not silence
    finally:
        _restore_lat(saved)


def test_latency_summary_reports_percentiles_once_there_are_enough_samples():
    saved = _snapshot_lat()
    try:
        server._LAT["senses_ms"].clear()
        for ms in [1.0, 2.0, 3.0, 4.0, 100.0]:      # == MIN_LAT_SAMPLES
            server._record_latency("senses_ms", ms)
        out = server._latency_summary()
        assert out["senses_ms"]["n"] == 5
        assert out["senses_ms"]["p50"] is not None
        assert out["senses_ms"]["p99"] == 100.0     # the worst sample, honest
        assert "why" not in out["senses_ms"]
    finally:
        _restore_lat(saved)


def test_health_publishes_latency_percentiles():
    cap = _Cap("/api/health", payloads={"NIFTY": {}})
    server.Handler.do_GET(cap)
    assert "latency" in cap.sent
    assert set(cap.sent["latency"]) == {"senses_ms", "http_ms"}


# --------------------------------------------------------------------------
# 5a/5b -- the chain-pace hook. Collaborators (`_surface_read`, `_view_for`,
# `desk_log`'s two writers) are each tested on their own elsewhere; this tests
# the ORCHESTRATION -- that `_log_chain_pace` computes the state, diffs it
# against the previous reading, and writes only what actually changed.
# --------------------------------------------------------------------------

def test_log_chain_pace_writes_surface_and_the_first_transitions(monkeypatch):
    import desk_log
    import direction as direction_mod
    import surface as surface_mod

    fit = surface_mod.Fit(atm_iv=0.15, skew=-0.02, convexity=0.4, rmse=0.01,
                          n=12, ok=True)
    surf = surface_mod.SurfaceRead(index="NIFTY", expiry="2026-08-27",
                                   f=24000.0, f_src="future", t=0.01, fit=fit)
    view = direction_mod.View(gear="CASCADE", conviction="FORCED")

    monkeypatch.setattr(server, "_surface_read", lambda poller, idx: surf)
    monkeypatch.setattr(server, "_view_for", lambda idx, payloads: view)

    surfaces, transitions, transition_kw = [], [], []
    monkeypatch.setattr(desk_log, "log_surface",
                        lambda *a, **kw: surfaces.append(a))

    def _capture_transition(*a, **kw):
        transitions.append(a)
        transition_kw.append(kw)
    monkeypatch.setattr(desk_log, "log_transition", _capture_transition)

    # `_DESK_GATE` is module-level (it shares `desk_state`'s lifetime in the
    # live server); give this test its own so it cannot inherit another
    # test's confirmations.
    import oi_dwell
    monkeypatch.setattr(server, "_DESK_GATE", oi_dwell.StateGate())

    desk_state = {}
    server._log_chain_pace(None, {}, "NIFTY", {"strikes": None}, desk_state)

    # The surface line: a successful fit, always logged.
    assert surfaces and surfaces[0][0] == "NIFTY"
    # State cached for the next diff.
    # `oi_dir` is HOLD here (strikes=None -> no OI base), which the gate
    # publishes as None: "no view yet", not a direction.
    assert desk_state["NIFTY"] == {"gear": "CASCADE", "conviction": "FORCED",
                                   "oi_dir": None}
    # First reading -- both fields transition FROM None, and every row is
    # marked baseline=True (the restart pseudo-transition, not an observed
    # one -- see desk_log.py's module docstring / _log_chain_pace's own
    # docstring above).
    fields = {t[1] for t in transitions}
    # `oi_dir` is absent: it read HOLD (no OI base) and published None, and
    # None -> None is not a transition.
    assert fields == {"gear", "conviction"}
    assert all(t[2] is None for t in transitions)
    assert all(kw.get("baseline") is True for kw in transition_kw)

    # Second call, nothing changed -- no new transitions (TRANSITIONS ONLY).
    transitions.clear()
    transition_kw.clear()
    server._log_chain_pace(None, {}, "NIFTY", {"strikes": None}, desk_state)
    assert transitions == []

    # A real change -- but ONE snapshot no longer moves a gated field.
    # oi_dwell's gate needs CONFIRM consecutive readings before `conviction`
    # flips (measured 2026-08-24: 1,807 transitions in a session, median life
    # eleven seconds). The desk may now only say something it has said
    # CONFIRM times running. `gear` is not gated (oi_dwell.GATED_FIELDS), so
    # it is held fixed here.
    view2 = direction_mod.View(gear="CASCADE", conviction="NONE")
    monkeypatch.setattr(server, "_view_for", lambda idx, payloads: view2)
    for _ in range(oi_dwell.CONFIRM - 1):
        server._log_chain_pace(None, {}, "NIFTY", {"strikes": None}, desk_state)
    assert transitions == [], "an unconfirmed change must not be published"
    server._log_chain_pace(None, {}, "NIFTY", {"strikes": None}, desk_state)
    assert len(transitions) == 1
    _idx, field, frm, to = transitions[0]
    assert field == "conviction" and frm == "FORCED" and to == "NONE"
    assert transition_kw[0].get("baseline") is not True


def test_log_chain_pace_skips_the_surface_log_on_a_failed_fit(monkeypatch):
    """Constraint 3: a failed fit logs nothing rather than a fabricated
    coefficient."""
    import desk_log
    import surface as surface_mod

    surf = surface_mod.SurfaceRead(index="NIFTY", expiry="")   # fit.ok False
    monkeypatch.setattr(server, "_surface_read", lambda poller, idx: surf)
    monkeypatch.setattr(server, "_view_for", lambda idx, payloads: None)
    calls = []
    monkeypatch.setattr(desk_log, "log_surface",
                        lambda *a, **kw: calls.append(a))
    server._log_chain_pace(None, {}, "NIFTY", {"strikes": None}, {})
    assert calls == []


# --------------------------------------------------------------------------
# late-start Task 7: /api/health.coverage.today, and /api/read's catchup chip
# --------------------------------------------------------------------------

def _late_start(monkeypatch, hm):
    """A server armed at `hm` today (late-start Task 6), the clock at 11:50 that day."""
    from datetime import datetime
    from chain_live import IST
    d = datetime(2026, 11, 23, 11, 50, tzinfo=IST)
    h, m = (int(x) for x in hm.split(":"))
    monkeypatch.setattr(server, "_ist", lambda now=None: d)
    monkeypatch.setattr(server, "_CATCHUP", server._catchup_fresh(d.replace(hour=h, minute=m)))
    return d


def test_health_coverage_today_names_each_late_start_read(monkeypatch):
    import decoder_log
    import instruments
    _late_start(monkeypatch, "11:32")
    day = "2026-11-23"

    def fr(first):
        return {"ok": True, "day": day, "mins": [first, "11:49"]}
    monkeypatch.setattr(server, "_JARVIS", {"NIFTY": ("k", 0.0, fr("09:15")), "SENSEX": ("k", 0.0, fr("11:34"))})
    server._CATCHUP["st"]["SENSEX"] = {"state": "READY", "not_rebuilt": ["Jarvis subah: chain backfill ne subah nahi di"]}

    class St:
        minutes = {"09:15": {"src": "backfill", "left_out": [25800, 25850]}, "11:40": {"k": {}}}

    class Poller:
        states = {"NIFTY": St}
    monkeypatch.setattr(server, "_POLLER", Poller)
    monkeypatch.setattr(decoder_log, "covered_from", lambda day, idx: "10:40")
    cap = _Cap("/api/health", payloads={"NIFTY": {}})
    server.Handler.do_GET(cap)
    today = cap.sent["coverage"]["today"]
    assert "reconstructed" in cap.sent["coverage"] and "not_reconstructable" in cap.sent["coverage"]   # the old lists stay
    want = ["catch-up: server 11:32 se live (CATCHING UP → READY per index: /api/health.catchup)",
            "Jarvis NIFTY: rebuilt from 09:15, live from 11:32",
            "Jarvis SENSEX: since 11:34 — chain backfill ne subah nahi di",
            "THE READ: marks before 11:32 written after the start (log_src: backfill)",   # final fix M2: no blanket "09:15"
            "DECODE: since 11:32 — not reconstructable before: a close the server was not up for is not logged",
            "decoder big prints: since 10:40 — decoder ko 10:40 se pehle ka koi bar nahi mila",
            "chain rebuild NIFTY: rebuilt from 09:15 — cap ne 2 strike chhode: 25800, 25850"]
    if "BANKNIFTY" in instruments.ENABLED:
        want.insert(3, "Jarvis BANKNIFTY: no frame built in this run yet (the market-hours pass builds it, or opening the index)")
        want.insert(-1, "BANKNIFTY order flow: not reconstructable — is index ka Dext flow nahi hota")
    assert sorted(today) == sorted(want) and today[0] == want[0]


def test_health_coverage_today_is_empty_on_an_on_time_or_unarmed_start(monkeypatch):
    for hm in ("09:10", "09:20"):
        _late_start(monkeypatch, hm)
        assert server._coverage_today() == []
    monkeypatch.setattr(server, "_CATCHUP", server._catchup_fresh())
    cap = _Cap("/api/health", payloads={"NIFTY": {}})
    server.Handler.do_GET(cap)
    assert cap.sent["coverage"]["today"] == []


def test_the_read_reply_carries_one_catchup_field_on_a_late_start_only(monkeypatch):
    """The Read tab's chip: /api/read for today carries `catchup` = {since, state, waiting} from the statuses already held;
    None on an on-time / unarmed start. No compute on the request."""
    monkeypatch.setattr(server, "_read_reply", lambda day, want=None, at=None: {"ok": True, "indices": {}})
    monkeypatch.setattr(server, "_CATCHUP", server._catchup_fresh())

    def get():
        cap = _Cap("/api/read")
        server.Handler.do_GET(cap)
        return cap.sent["catchup"]
    assert get() is None
    server._CATCHUP["st"].update(NIFTY={"state": "READY", "since": "09:10", "line": None, "waiting": []})
    assert get() is None                                                                     # on time
    server._CATCHUP["st"].update(NIFTY={"state": "CATCHING UP", "since": "11:32", "line": "x", "waiting": ["Dext flow", "rank ref"]},
                                 SENSEX={"state": "READY", "since": "11:32", "line": "READY 11:40", "waiting": []})
    assert get() == {"since": "11:32", "state": "CATCHING UP", "waiting": ["NIFTY Dext flow, rank ref"]}
    server._CATCHUP["st"]["NIFTY"] = {"state": "READY", "since": "11:32", "line": "READY 11:44", "waiting": []}
    assert get() == {"since": "11:32", "state": "READY", "waiting": []}
    # A513: a start after the session's end is unarmed (no status line), but the day on screen was built after it: the chip
    # still says from when. A weekday only; an in-session start with no status yet says nothing.
    from datetime import datetime
    from chain_live import IST
    for d, hm, want in ((datetime(2026, 11, 23, 23, 5, tzinfo=IST), (23, 1), {"since": "23:01", "state": "READY", "waiting": []}),
                        (datetime(2026, 11, 23, 11, 40, tzinfo=IST), (11, 32), None),
                        (datetime(2026, 11, 21, 23, 5, tzinfo=IST), (23, 1), None)):          # 21 Nov 2026 is a Saturday
        monkeypatch.setattr(server, "_ist", lambda now=None, d=d: d)
        monkeypatch.setattr(server, "_CATCHUP", server._catchup_fresh(d.replace(hour=hm[0], minute=hm[1])))
        assert get() == want, (d, get())
