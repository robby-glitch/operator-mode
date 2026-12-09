# tapemap/test_dext_face.py
"""A263 (9 Nov): Dext took GoCharting's place at the frame door (optflow/dext_face.mjs). The three server-side pieces:
Upstox checks every Dext BADA PRINT, the tape record names Dext and its contract, and feed health names the source."""
import json
import os
import shutil
import subprocess

import pytest

import feed_health
import server
import tape_log

T0 = 1793959200000          # a 5-min bar's open, ms
NODE = shutil.which("node")


@pytest.mark.skipif(NODE is None, reason="node not installed")
def test_a_dext_bar_closes_the_moment_its_last_minute_is_in():
    """A415 (17 Nov, her "fix the delay it has to be realtime"): live, a slot holding its last minute (slot + 4 min) is
    done, so an empty bar for the next slot follows it and the bundle posts it closed at once -- not after two minutes of
    the next slot (Dext's bar landed 3:01-3:26 after every close that morning). A slot short of its last minute is still
    forming; a replay (not live) is fed as it is."""
    js = r'''
import { closeNewest } from "./optflow/dext_face.mjs";
const S = 1794896100000;
const bar = (t, n, last) => ({ t, n, last, buy: 9, sell: 1, tot: 10, mx: 8, mn: 0, o: 1, h: 3, l: 1, c: 2, oi: 7, cells: [{ p: 2, b: 9, s: 1 }] });
console.log(JSON.stringify({
  done: closeNewest([bar(S - 300000, 5, S - 60000), bar(S, 5, S + 240000)], true),
  gap: closeNewest([bar(S, 4, S + 240000)], true),
  part: closeNewest([bar(S, 4, S + 180000)], true),
  replay: closeNewest([bar(S, 5, S + 240000)], false),
  none: closeNewest([], true) }));
'''
    r = subprocess.run([NODE, "--input-type=module", "-e", js], cwd=os.path.dirname(os.path.abspath(__file__)),
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    done = out["done"]
    assert len(done) == 3 and done[1]["t"] == 1794896100000 and done[1]["tot"] == 10    # the real bars, untouched
    nxt = done[2]
    assert nxt["t"] == 1794896100000 + 300000 and nxt["n"] == 0 and nxt["tot"] == 0 and nxt["cells"] == []
    assert (nxt["o"], nxt["h"], nxt["l"], nxt["c"], nxt["oi"]) == (2, 2, 2, 2, 7)    # flat at the last close: no move
    assert len(out["gap"]) == 2                          # a minute Dext never sent does not hold the bar open
    assert len(out["part"]) == 1 and len(out["replay"]) == 1 and out["none"] == []


def _doc(side, lots, src="dext"):
    return {"src": src, "decoder": {"events": [{"kind": "E1", "t": T0, "side": side, "lots": lots, "chip": "BADA BUYER",
                                                 "chips": ["BADA BUYER", "beech mein"], "en": "Big buyer"},
                                                {"kind": "E2", "t": T0, "side": side}]}}


def test_upstox_checks_every_dext_print(monkeypatch):
    monkeypatch.setattr(server, "_ux_bars", lambda idx, day: [{"t": T0, "delta": -3607.0}])
    d = _doc(1, 4439)                                   # 6 Nov 15:05: Dext BUYER 4,439 lots, Upstox -3,607
    server._ux_check_prints(d, "NIFTY", "2026-11-06")
    e1, e2 = d["decoder"]["events"]
    assert e1["ux"] == "ulta" and "UPSTOX ULTA" in e1["chip"] and "UPSTOX ULTA" in e1["chips"][0] and "disagree" in e1["en"]
    assert "ux" not in e2                               # only the prints
    d = _doc(1, 20000)                                  # against, but under half the print: not called a disagreement
    server._ux_check_prints(d, "NIFTY", "2026-11-06")
    assert d["decoder"]["events"][0]["ux"] == "ok"
    d = _doc(-1, 4439)                                  # Upstox agrees with a seller
    server._ux_check_prints(d, "NIFTY", "2026-11-06")
    assert d["decoder"]["events"][0]["ux"] == "ok" and "ULTA" not in d["decoder"]["events"][0]["chip"]
    monkeypatch.setattr(server, "_ux_bars", lambda idx, day: [])
    d = _doc(1, 4439)
    server._ux_check_prints(d, "NIFTY", "2026-11-06")
    assert d["decoder"]["events"][0]["ux"] == "none"   # no Upstox bar: could not check, never "ok"
    d = _doc(1, 4439, src=None)                         # a GoCharting page is left as it was
    server._ux_check_prints(d, "NIFTY", "2026-11-06")
    assert "ux" not in d["decoder"]["events"][0]


def test_the_tape_record_names_dext_and_its_contract(tmp_path, monkeypatch):
    monkeypatch.setattr(tape_log, "DIR", str(tmp_path))
    bar = {"t": T0, "o": 1, "h": 2, "l": 0, "c": 1, "vol": 10, "delta": 1, "buy": 5, "sell": 4, "oi": 1, "ladder": []}
    tape_log.append({"src": "dext", "ik": "NSE_FO|61471", "session": "NIFTY-DEXT|5m|2026-11-09", "closed": [bar]}, "2026-11-09", "NIFTY")
    row = tape_log.read_bars("2026-11-09", "NIFTY")[0]
    assert row["src"] == "dext" and row["ik"] == "NSE_FO|61471" and row["ik_why"] is None
    tape_log.append({"session": "NIFTY-I|5m|2026-11-10", "closed": [bar]}, "2026-11-10", "NIFTY")
    row = tape_log.read_bars("2026-11-10", "NIFTY")[0]
    assert row["ik"] is None and "GoCharting" in row["ik_why"] and "src" not in row   # a GoCharting post as before


def test_feed_health_names_the_source_and_gives_dext_its_lag():
    from datetime import datetime
    from chain_live import IST
    now = datetime(2026, 11, 10, 11, 0, 0, tzinfo=IST).timestamp()
    t = feed_health.Tracker("NIFTY")
    assert t.read(now)["chip"] == "Dext aaj khula nahi"          # before any post: the feed TapeMap expects
    bar = int((now - 600) * 1000)                                 # newest closed bar opened 10:50; 10:55 is due at 11:00
    t.on_post(now - 1, "2026-11-10", {"src": "dext", "closed": [{"t": bar, "vol": 100}], "hb": {"visible": "visible"}})
    r = t.read(now + feed_health.BAR_LAG_S + 30)                 # past GoCharting's 90 s, inside Dext's 180 s
    assert r["state"] != "STALLED"
    t.on_post(now + feed_health.BAR_LAG_DEXT_S + 29, "2026-11-10", {"src": "dext", "closed": [{"t": bar, "vol": 100}]})
    r = t.read(now + feed_health.BAR_LAG_DEXT_S + 30)
    assert r["state"] == "STALLED" and r["chip"].startswith("Dext bars ruke")
