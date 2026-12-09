"""A529: jarvis_page.page turns a Jarvis frame into the merged Jarvis page's day. The suite's data dirs are temp dirs
(conftest), so these tests use a small synthetic frame; the 20 Nov equivalence with the offline file the page was designed on
was checked by hand on 25 Nov (NOTEPAD A529)."""
import json

import jarvis_page


def _frame():
    mins = ["09:15", "09:16", "09:17"]
    lad = {"09:15": {"ce": {25600: 100.04}, "pe": {25600: 50.0}}, "09:16": {}, "09:17": {"ce": {25600: 98.0}, "pe": {25600: 55.0}}}
    return {"ok": True, "day": "2026-11-20", "idx": "NIFTY", "step": 50, "lot": 75, "mins": mins,
            "fo": [25600.0] * 3, "fhi": [25610.0] * 3, "flo": [25590.0] * 3, "fut": [25605.0] * 3, "spot": [25600.0] * 3,
            "delta": [1, -2, 3], "vwap": [25600.0] * 3, "sd": [0.0, 1.0, 2.0], "oi": [1, 2, 3], "ladder": lad,
            "ctx": {"bada": [{"time": "09:16", "p": 25601.0, "side": 1, "lots": 300, "rec": 1795148400.0},   # 09:50:00 IST
                             {"time": "09:17", "p": 25602.0, "side": -1, "lots": 250}]},
            "exec": {"marks": [{"t": "09:16", "label": "SELL", "checks": []}]}}


def test_page_draws_the_chain_with_gaps_and_the_written_minutes():
    rows = [{"kind": "signal", "t": "09:16", "side": "SELL", "px": 25605.0, "ext": 25630.0, "risk": 25.0, "grade": "S",
             "b": "TAKEN", "at": "09:20:30", "src": "live"},
            {"kind": "lane", "t": "09:17", "k": "E11", "dir": "·", "text": "big buyer behind", "at": "09:18:00"}]
    p = jarvis_page.page(_frame(), rows)
    assert p["ok"] and p["chain"]["ks"] == [25600] and p["chain"]["gaps"] == [[1, 1]]
    assert p["chain"]["ce"]["25600"] == [100.0, None, 98.0]          # a minute with no chain row is null, never held
    assert p["bada"] == [[1, 25601.0, 1, 300, 35.0], [2, 25602.0, -1, 250, None]]   # written 09:50 = minute 35; unknown = None
    s = p["signals"][0]
    assert (s["t"], s["word"], s["at_m"], s["src"], s["label"]) == ("09:16", "TAKEN", 5.5, "live", "SELL")
    assert p["lanes"] == [{"m": 2, "dir": "·", "text": "big buyer behind", "why": None, "trade": None, "at_m": 3.0}]
    assert "k" not in p["lanes"][0]                                   # the plan's lane codes never reach the page
    json.dumps(p)                                                     # the server sends it as JSON


def test_page_says_why_when_the_frame_has_no_minute():
    assert jarvis_page.page({"ok": False, "why": "could not check — x"}) == {"ok": False, "why": "could not check — x"}
    assert jarvis_page.page({"ok": True, "mins": []})["ok"] is False


def test_read_events_carries_when_the_row_was_written(tmp_path, monkeypatch):
    import decoder_log
    monkeypatch.setattr(decoder_log, "DIR", str(tmp_path))
    ev = {"id": "E1@1@1", "kind": "E1", "time": "10:00", "p": 25500.0, "side": 1, "lots": 300, "shown": True, "at": {"kind": "band"}}
    with open(decoder_log.path("2026-11-20"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"day": "2026-11-20", "idx": "NIFTY", "at": 1795156507.7, "id": "E1@1@1", "row": "event", "event": ev}) + "\n")
    e = decoder_log.read_events("2026-11-20", "NIFTY")[0]
    assert e["rec"] == 1795156507.7 and e["at"] == {"kind": "band"}       # when written; the event's own `at` untouched


def test_lvn_cells_merge_into_bands():
    cells = [25340, 25345, 25355, 25365, 25370, 25380, 25385, 25395, 25570, 25575, 25580, 25585, 25590, 25595,
             25650, 25655, 25660, 25665, 25670, 25675, 25680, 25805, 25810]          # 23 Nov's prior-day LVN cells (A537)
    assert jarvis_page.bands(cells) == [[25340, 25395], [25570, 25595], [25650, 25680], [25805, 25810]]
    fr = _frame()
    fr["ctx"]["vp"] = {"poc": 25600.0, "vah": 25610.0, "val": 25590.0,
                       "nodes": [{"p": 25580, "kind": "LVN"}, {"p": 25585, "kind": "LVN"}, {"p": 25600, "kind": "HVN"}]}
    fr["ctx"]["vp_src"] = "1-min candles [I]"
    lv = jarvis_page.page(fr, [])["levels"]
    assert lv["LVN"] == [[25580, 25585]] and lv["HVN"] == [[25600, 25600]] and lv["profile_src"] == "1-min candles [I]"


def test_the_wrong_line_side_comes_from_price_not_the_word():
    """A536: RANGE (dir 0) printed 'galat agar upar 25,769f' on an up-leg from 25,769f, price 25,936f."""
    fr = _frame()                                                     # fut 25,605 every minute
    fr["mstate"] = [{"t": "09:15", "word": "RANGE", "dir": 0, "line": "line 25,590 (origin 09:15)"},
                    {"t": "09:16", "word": "RANGE", "dir": 0, "line": "line 25,590 (origin 09:15)"},
                    {"t": "09:17", "word": "TREND ▼", "dir": -1, "line": "line 25,700 (LH 09:16)"}]
    assert jarvis_page.page(fr, [])["wrong"] == [[0, "below 25,590f", "origin 09:15"], [2, "above 25,700f", "LH 09:16"]]


def _legs_frame():
    """10 minutes: up 100 -> 110 (09:15-09:19), then down to 102 (known from 09:22)."""
    mins = [f"09:{15 + i}" for i in range(10)]
    fut = [100.0, 102.0, 104.0, 106.0, 110.0, 108.0, 106.0, 104.0, 103.0, 102.0]
    up = {"dir": 1, "origin": 100.0, "origin_t": "09:15", "extreme": 110.0, "extreme_t": "09:19"}
    dn = {"dir": -1, "origin": 110.0, "origin_t": "09:19", "extreme": 102.0, "extreme_t": "09:24"}
    lad = {"09:15": {"ce": {200: 10.0}, "pe": {100: 20.0}}, "09:19": {"ce": {200: 9.0}, "pe": {100: 30.0}},
           "09:24": {"ce": {200: 15.0}, "pe": {100: 22.0}}}
    return {"ok": True, "day": "2026-11-25", "idx": "NIFTY", "mins": mins, "fut": fut,
            "fhi": [x + 1 for x in fut], "flo": [x - 1 for x in fut], "vwap": [104.0] * 10,
            "delta": [0, 50, 50, 50, 50, -40, -40, -40, None, -40],
            "oi": [1000, 1010, 1020, 1030, 1040, 1030, 1020, 1010, 1000, 990], "ladder": lad,
            "legs": {"rows": [{"leg": up}] * 7 + [{"leg": dn}] * 3, "pauses": [{"t": "09:18", "word": "HOLD", "alive": ["shallow"]}]},
            "ctx": {"bada": [{"time": "09:21", "p": 106.0, "side": -1, "lots": 300}]}}


def test_chapters_are_the_legs_known_at_the_minute():
    """A536: the old story hid a −345 leg in one INSIDE chapter; chapters now follow the leg engine, causally."""
    fr = _legs_frame()
    c = jarvis_page._chapters(fr, 9)
    assert [(x["t0"], x["t1"], x["dir"], x["pts"], x["done"]) for x in c] == [("09:15", "09:19", 1, 10, True), ("09:19", "09:24", -1, -8, False)]
    up, dn = c
    assert (up["delta"], up["delta_miss"], up["foi"], up["foi_word"]) == (200, 0, 40, "naye long")
    assert up["wr_up"] == [["pe", 100, 10.0]] and up["wr_dn"] == [["ce", 200, -1.0]]
    assert up["head"] == "Chadhai +10 · put writers ne floor banaya" and up["beats"] == [[3, "ruka · shallow", 106.0]]
    assert (dn["delta"], dn["delta_miss"], dn["foi_word"], dn["clause"]) == (-160, 1, "longs nikle", "floor bhaaga")
    assert dn["beats"] == [[6, "bada seller 300 lots @ 106f", 106.0]] and dn["ant"] == "abhi chal raha · 102f (09:24)"
    assert (up["vw_touch"], dn["vw_touch"]) == (1, 2)
    early = jarvis_page._chapters(fr, 5)                              # the down-leg is not known yet at 09:20
    assert [(x["t0"], x["t1"], x["done"]) for x in early] == [("09:15", "09:20", False)]
    assert all(x["b"] <= 5 and all(bt[0] <= 5 for bt in x["beats"]) for x in early)    # never a time after the minute
    ls = jarvis_page._lstory(fr)
    assert [m for m, _ in ls["lsnaps"]] == [5, 9] and [len(ids) for _, ids in ls["lsnaps"]] == [1, 2]
    json.dumps(ls)


def test_a_missing_chain_at_a_chapter_edge_says_so_and_short_arrays_do_not_break_it():
    fr = _legs_frame()
    del fr["ladder"]["09:24"]                                       # no chain snapshot at the down-leg's last minute
    fr["vwap"] = fr["vwap"][:7]                                      # a short array must not raise
    fr["ctx"]["bada"].append({"time": "09:22", "p": None, "side": 1, "lots": 100})
    up, dn = jarvis_page._chapters(fr, 9)
    assert (dn["clause"], dn["wr_up"], dn["wr_dn"], dn["wr_why"]) == ("writers can't see", [], [], "chain sirf 09:19")
    assert dn["head"] == "Girawat -8 · writers can't see" and up["wr_why"] is None
    assert [b[1] for b in dn["beats"]] == ["bada seller 300 lots @ 106f"]   # the None-price print is skipped


def test_writers_are_read_between_the_first_and_last_chain_rows_inside_the_chapter():
    fr = _legs_frame()
    fr["ladder"]["09:23"] = fr["ladder"].pop("09:24")               # the newest minute has no chain row yet (it lands late)
    up, dn = jarvis_page._chapters(fr, 9)
    assert dn["wr_t"] == ["09:19", "09:23"] and dn["wr_why"] is None and dn["clause"] == "floor bhaaga"
    assert up["wr_t"] == ["09:15", "09:19"]


def test_a_finished_leg_with_no_span_is_not_a_chapter():
    fr = _legs_frame()
    flash = {"dir": 1, "origin": 100.0, "origin_t": "09:15", "extreme": 101.0, "extreme_t": "09:15"}
    first = {"dir": -1, "origin": 101.0, "origin_t": "09:15", "extreme": 99.0, "extreme_t": "09:16"}
    fr["legs"]["rows"] = [{"leg": flash}, {"leg": first}] + fr["legs"]["rows"][2:]
    heads = [(c["t0"], c["t1"], c["dir"]) for c in jarvis_page._chapters(fr, 9)]
    assert ("09:15", "09:15", 1) not in heads and heads[0][:2] == ("09:15", "09:19") or heads[0][0] == "09:15"
    assert all(c["b"] > c["a"] or not c["done"] for c in jarvis_page._chapters(fr, 9))
