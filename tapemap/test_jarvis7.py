"""test_jarvis7.py -- the marked chart (docs/kahani/review/mockup/jarvis7*.js): node runs its own check (jarvis7.check.js) on two
saved days, and on a full frame carrying the plan EXACTLY as the server sends it (server._exec_attach, cut at every tested minute):
what a live frame draws at minute m is what the replay draws there, a signal appears only when its bar has closed, a stopped one is
over, and missing order flow or option chain is said, never read as zero."""
import json
import os
import shutil
import subprocess

import pytest

import execute
import jarvis_log
import server

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "kahani", "review", "mockup")
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(not NODE, reason="node is not on the path")


def run(*files):
    r = subprocess.run([NODE, os.path.join(HERE, "jarvis7.check.js"), *files], capture_output=True, text=True, encoding="utf-8", timeout=170)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-2000:]
    return r.stdout


@pytest.fixture
def plan_frame(monkeypatch):
    """The saved 30 Oct frame with the server's own `exec`, plus `_exec`: the same block as the server would have sent it at each
    minute the check cuts the day at. The plan's tape is this frame's own candles (the saved exchange tape is not in every checkout)."""
    with open(os.path.join(HERE, "data_30oct_fill.json"), encoding="utf-8") as fh:
        fr = json.load(fh)
    ones = [{"t": t, "o": o, "h": h, "l": lo, "c": c, "v": v, "oi": oi} for t, o, h, lo, c, v, oi in
            zip(fr["mins"], fr["fo"], fr["fhi"], fr["flo"], fr["fut"], fr["vol"], fr["oi"])]
    monkeypatch.setattr(execute.ruler, "ones_of", lambda day, idx="NIFTY": ones if idx == "NIFTY" else [])

    def attach(n):
        f = dict(fr, zone_cards=[], call={}, mins=fr["mins"][:n])
        for k in ("delta", "spot", "fvol", "flow"):
            f[k] = (fr.get(k) or [])[:n]
        f["ladder"] = {t: v for t, v in fr["ladder"].items() if t <= f["mins"][-1]}
        return server._exec_attach(f, False)

    fr["exec"] = attach(len(fr["mins"]))
    fr["_exec"] = {t: attach(i + 1) for i, t in enumerate(fr["mins"]) if i % 7 == 1}
    return fr


@needs_node
def test_the_saved_days_draw_the_same_live_and_replayed():
    assert "0 kinds of fault" in run(*(os.path.join(HERE, f"jarvis6-day-2026-11-{d}.json") for d in (20, 25)))


@needs_node
def test_the_plan_as_the_server_sends_it(plan_frame, tmp_path):
    p = tmp_path / "frame.json"
    p.write_text(json.dumps(plan_frame, default=str), encoding="utf-8")
    assert "0 kinds of fault" in run(str(p))


def test_the_server_sends_every_signal_with_its_price_and_the_card_does_not_grow(plan_frame):
    """The page needs each signal's price and stop and how the plan's trades ended; the small card must not carry them."""
    ex = plan_frame["exec"]
    assert ex["ok"] and len(ex["marks"]) >= 3
    assert {(m["t"], m["side"]) for m in ex["marks"]} == {(s["t"], s["side"]) for s in ex["signals"]}
    assert all(s["px"] and s["ext"] for s in ex["signals"]) and all(t["x"] and t["why"] for t in ex["plan_b"]["trades"])
    card = jarvis_log.card(dict(plan_frame, call={}, mstate=None))
    assert "signals" not in card["exec"] and "plan_b" not in card["exec"] and card["exec"]["line"] == ex["line"]
