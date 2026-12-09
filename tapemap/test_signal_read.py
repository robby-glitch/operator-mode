"""A548 THE SIGNAL READ: one cloud call at a signal, her prompt, fenced to the packet (jarvis_voice.signal_read)."""
import json

import jarvis_tools
import jarvis_voice as V

SIG = {"t": "09:42", "side": "SELL", "label": "TAKE"}
FR = {"ok": True, "idx": "NIFTY", "day": "2026-12-01", "mins": ["09:44"], "ctx": {"dte": 0}}
GOOD = "\n".join(["READ      TAKE · EXPIRY day. Buyers broke the high 26,169f and could not hold it.",
                  "DAY       Opened 26,099f.", "PUSH      Effort without result.", "STRUCTURE Inside the first 15 minutes' range.",
                  "WRITERS   Two-sided at 26,000s.", "INDICES   could not check", "AGAINST   The morning's delta.",
                  "IN TRADE  Do the 26,000s writers leave?", "PLAN      agrees: TAKE.", "MISSING   nothing"])


def _ctx(monkeypatch):
    monkeypatch.setattr(jarvis_tools, "run", lambda nm, a, ctx: f"{nm}: day high 26,193f · PDH 26,169f · open 26,099f · strike 26,000s")
    return {"frame": FR}


def _rows():
    with open(V._path(), encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def test_a_read_inside_the_packet_is_shown_and_logged_with_its_packet(monkeypatch):
    seen = {}
    r = V.signal_read("NIFTY", SIG, _ctx(monkeypatch), provider=lambda system, user: seen.update(s=system, u=user) or GOOD)
    assert not r["fell_back"], r["why"]
    assert len(r["lines"]) == 10 and r["lines"][0].startswith("READ") and r["q"] == "signal read SELL 09:42"
    assert "You are the reader at Mary's signal." in seen["s"] and "WORKED READS" in seen["s"] and "THE FENCE" in seen["s"]
    assert "EXPIRY DAY" in seen["u"] and "THE SIGNAL: SELL" in seen["u"] and "plan: day high" in seen["u"]
    pk, rd = _rows()
    assert pk["kind"] == "packet" and "idx" not in pk and pk["provider"] == "engine" and "26,193f" in pk["packet"]
    assert rd["kind"] == "signal" and rd["idx"] == "NIFTY" and rd["lines"] == r["lines"]


def test_a_number_not_in_the_packet_withholds_the_read(monkeypatch):
    bad = GOOD.replace("26,099f", "26,111f")
    r = V.signal_read("NIFTY", SIG, _ctx(monkeypatch), provider=lambda system, user: bad)
    assert r["fell_back"] and r["lines"] == ["read withheld: " + r["why"]] and "fence" in r["why"] and "26,111" not in r["why"]


def test_no_frame_is_said_and_no_model_is_asked():
    r = V.signal_read("NIFTY", SIG, {"frame": {}}, provider=lambda system, user: 1 / 0)
    assert r["lines"] == ["read withheld: no frame at the signal"]


def test_the_cloud_pick_never_takes_the_phone_or_a_local_model(monkeypatch):
    phone = V._prof({"name": "my phone", "kind": "openai_compat", "base_url": "http://192.168.1.2:8080/v1", "phone": True})
    local = V._prof({"name": "ollama", "kind": "openai_compat", "base_url": "http://localhost:11434/v1", "model": "q"})
    cloud = V._prof({"name": "freellm", "kind": "openai_compat", "base_url": "https://example.test/v1", "model": "m", "key": "k" * 24})
    monkeypatch.setattr(V, "_active", lambda: phone)
    monkeypatch.setattr(V, "_saved", lambda: ("my phone", [phone, local, cloud]))
    assert V._pick_cloud("medium", False)[0] == "freellm"
    monkeypatch.setattr(V, "_saved", lambda: ("my phone", [phone, local]))
    assert V._pick_cloud("medium", False)[0] == "engine"


def test_the_last_signal_read_is_pinned_and_comes_back_after_a_restart(monkeypatch):
    r = V.signal_read("NIFTY", SIG, _ctx(monkeypatch), provider=lambda system, user: GOOD)
    V._write({"t": "09:50:00", "idx": "NIFTY", "kind": "change", "provider": "engine", "lines": ["later talk"]})
    store = {}
    voice, _ = V.for_card(store, "NIFTY")
    assert voice["lines"] == ["later talk"]
    assert V.signal_for_card(store, "NIFTY")["lines"] == r["lines"]
