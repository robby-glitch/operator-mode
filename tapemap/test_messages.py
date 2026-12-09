"""THE MESSAGE STREAM's builder (messages.py): one line per CHANGE in a read the server already logs, with DECODE's count
at that close. Fixture READ / DECODE / setup / DIN / voice / recording rows; pure, so no file and no clock."""
import messages


def mark(t, word, d=0, idx="NIFTY", **kw):
    return dict(kind="mark", idx=idx, t=t, word=word, dir=d, **kw)


def ev(t, event, d, text, idx="NIFTY", en="", **kw):
    return dict(kind="event", idx=idx, t=t, event=event, dir=d, text=text, en=en, **kw)


def dec(T, kind="JAARI", ld=-1, d=0, c=5, idx="NIFTY", setups=(), ty=None):
    return {"idx": idx, "T": T, "call": {"text": "x", "kind": kind, "d": d, "c": c, "of": 7,
                                         "signs": ["CVD leg low pe", "Δ leg ke saath"]},
            "leg": None if ld is None else {"d": ld, "ext": {"t": T, "fut": 22790.0, "spot": 22740.0}},
            "setups": list(setups), "onesided": {"type": ty}}


def lines(ms, kind):
    return [m["line"] for m in ms if m["kind"] == kind]


def test_read_word_changes_once_from_the_marks():
    """One line per change of THE READ's held word or arrow. BAN RAHA is never named, a repeat says nothing,
    and the line carries DECODE's count at that close and the READ's own level (spot)."""
    rr = [mark("09:40", "BAN RAHA"), mark("09:45", "WAIT"), mark("09:55", "LEAN", -1, flip=22800.0, since="09:55"),
          ev("09:55", "FORM", -1, "LEAN ▼ bana · FLIP 22,800", en="the read formed"),
          mark("10:00", "LEAN", -1, flip=22800.0), mark("10:05", "TREND", -1, src="flow+fuel", flip=22780.0),
          mark("10:10", "RANGE", 0, box={"top": {"k": 22900}, "bottom": {"k": 22700}}),
          ev("10:10", "BREAK", 1, "TREND ▼ · flow+fuel khatam · price ulta TREND")]
    dr = [dec("09:55", c=5), dec("10:05", "THAK", d=4, c=1), dec("10:10", "MILA", d=2, c=3)]
    ms = messages.build(rr, dr)
    assert lines(ms, "READ") == ["09:55  NIFTY  WAIT → LEAN ▼ · 5/7 saath · flip 22,800s",
                                 "10:05  NIFTY  LEAN ▼ → TREND ▼ · flow+fuel · 4/7 khilaaf · flip 22,780s",
                                 "10:10  NIFTY  TREND ▼ · flow+fuel → RANGE · mila 2 thak · 3 jaari · box 22,700–22,900s"]
    read = [m for m in ms if m["kind"] == "READ"]
    assert read[0]["why"] == "the read formed" and read[0]["dir"] == -1 and read[0]["ev"] == "WORD"
    assert read[0]["key"] == "NIFTY|READ|09:55|WAIT → LEAN ▼"
    assert read[-1]["why"] == "TREND ▼ · flow+fuel khatam · price ulta TREND"          # a BREAK's own words win


def test_read_line_means_the_word_or_the_arrow_changed():
    """flow+fuel arriving or leaving on the SAME word and arrow is churn, not a message; LEAN ▼ → TREND ▼ is one. The held
    state still follows the skipped mark, so the next line starts from what the READ was actually saying."""
    rr = [mark("09:55", "LEAN", -1, flip=22800.0), mark("10:00", "TREND", -1, src="flow+fuel", flip=22780.0),
          mark("10:05", "TREND", -1, flip=22760.0), mark("10:10", "TREND", -1, src="flow+fuel", flip=22750.0),
          mark("10:15", "RANGE", 0, box={"top": {"k": 22900}, "bottom": {"k": 22700}})]
    dr = [dec(t, c=5) for t in ("09:55", "10:00", "10:05", "10:10", "10:15")]
    assert lines(messages.build(rr, dr), "READ") == [
        "09:55  NIFTY  WAIT → LEAN ▼ · 5/7 saath · flip 22,800s",
        "10:00  NIFTY  LEAN ▼ → TREND ▼ · flow+fuel · 5/7 saath · flip 22,780s",
        "10:15  NIFTY  TREND ▼ · flow+fuel → RANGE · ▼5/7 · box 22,700–22,900s"]


def test_agree_reads_decodes_count_and_its_way():
    """JAARI reads its leg's way (c/7), THAK against it (d/7); saath / khilaaf against the message, DECODE's arrow when the
    message has no way. mila, saaf nahi and ? stay three different sentences (CLAUDE.md rule 6)."""
    up = dec("10:00", "JAARI", ld=1, c=5)
    assert messages.agree(up, 1) == "5/7 saath" and messages.agree(up, -1) == "5/7 khilaaf"
    assert messages.agree(up, 0) == "▲5/7"
    assert messages.agree(dec("10:00", "THAK", ld=1, d=4), -1) == "4/7 saath"
    assert messages.agree(dec("10:00", "MILA", d=2, c=3), 1) == "mila 2 thak · 3 jaari"
    assert messages.agree(dec("10:00", "SAAF_NAHI", ld=None), 1) == "saaf nahi"
    assert messages.agree(None, 1) == "?"
    assert messages.agree(dict(dec("10:00"), call={"text": "?", "kind": "SAAF_NAHI"}), 1) == "?"


def test_leg_moves_only_on_jaari_thak_or_a_flip():
    """MILA, saaf nahi and an unread close keep the last leg read: 23 Oct had 30-37 kind changes an index [M], 14-17 of
    them JAARI / THAK turns."""
    dr = [dec("09:35", "JAARI"), dec("09:40", "MILA", d=2, c=3), dec("09:45", "JAARI"), dec("09:50", "THAK", d=4, c=2),
          dec("09:55", "SAAF_NAHI", ld=None), dec("10:00", "JAARI", ld=1, c=6)]
    assert lines(messages.build([], dr), "LEG") == ["09:35  NIFTY  ▼ leg jaari · 5/7 saath",
                                                    "09:50  NIFTY  ▼ leg thak raha · 4/7 khilaaf",
                                                    "10:00  NIFTY  ▲ leg jaari · 6/7 saath"]


def test_setup_fires_on_match_and_again_only_after_it_clears():
    """A FADE / RIDE / FADE-D chip turning MATCH (or an entry's HOLD v2 state) is one SETUP line with the leg's extreme
    (fut). The chip staying live says nothing; it fires again only after it went back to ARMED or —."""
    def s(state, nm="FADE-D", side="BUY"):
        return [{"name": nm, "side": side, "checks": {}, "state": state}]
    dr = [dec("13:05", "THAK", d=4, setups=s("ARMED")), dec("13:10", "THAK", d=4, setups=s("MATCH")),
          dec("13:15", "THAK", d=4, setups=s("line 22,700 · +0.2R")), dec("13:20", "THAK", d=4, setups=s("—")),
          dec("13:25", "THAK", d=4, setups=s("MATCH")), dec("13:30", "THAK", d=4, setups=s("MATCH", "RIDE", "SELL"))]
    ms = messages.build([], dr)
    assert lines(ms, "SETUP") == ["13:10  NIFTY  FADE-D BUY · 4/7 saath · 22,790f",
                                  "13:25  NIFTY  FADE-D BUY · 4/7 saath · 22,790f",
                                  "13:30  NIFTY  RIDE SELL · 4/7 khilaaf · 22,790f"]
    assert [m["why"] for m in ms if m["kind"] == "SETUP"] == ["MATCH", "MATCH", "MATCH"]


def test_a_setup_line_says_when_dexts_bar_landed():
    """§1n Amendment 2 (17 Nov): a close that waited for Dext's NIFTY bar posts its setup with the time the bar landed."""
    s = [{"name": "FADE-D", "side": "SELL", "checks": {}, "state": "MATCH", "plan": "E 25,325f · stop 25,370f"}]
    row = dict(dec("10:05", "THAK", d=4, setups=s), dext_at="10:07:42")
    assert lines(messages.build([], [row]), "SETUP") == ["10:05  NIFTY  FADE-D SELL · 4/7 khilaaf · E 25,325f · stop 25,370f · "
                                                         "Dext bar 10:07:42"]


def test_a_setup_line_shows_the_setups_own_entry_and_stop():
    """A108, 26 Oct 09:35: the FADE-D BUY's line showed 22,546f -- the DECODE leg's extreme, the bounce's high so far --
    for an entry at 22,500f with its stop at 22,434f. The chip's plan is the line's price; a chip without one (a row
    logged before it) keeps the leg's extreme."""
    s = [{"name": "FADE-D", "side": "BUY", "checks": {}, "state": "MATCH", "plan": "E 22,422s|22,500f · stop 22,356s|22,434f"}]
    ms = messages.build([], [dec("09:35", "JAARI", ld=1, c=4, setups=s)])
    assert lines(ms, "SETUP") == ["09:35  NIFTY  FADE-D BUY · 4/7 saath · E 22,422s|22,500f · stop 22,356s|22,434f"]


def test_din_changes_and_a_quit_is_its_own_read_line():
    """The day type speaks on a change only (an unread type keeps the last); a QUIT is a READ line of its own."""
    dr = [dec("09:20", "SAAF_NAHI", ld=None, ty="MIXED"), dec("09:25", ty="MIXED"), dec("11:00", c=7, ty="TREND ▼"),
          dec("11:05", ty=None), dec("11:10", ty="TREND ▼"), dec("14:40", ty="CHOP")]
    rr = [ev("10:10", "QUIT", -1, "22,600 PE likhne wale bhage · +37.2L → +15.1L · paar +78", k=22600.0, side="PE")]
    ms = messages.build(rr, dr)
    assert lines(ms, "DIN") == ["09:20  NIFTY  din MIXED · saaf nahi", "11:00  NIFTY  din TREND ▼ · 7/7 saath",
                                "14:40  NIFTY  din CHOP · ▼5/7"]
    q = [m for m in ms if m.get("ev") == "QUIT"]
    assert [m["line"] for m in q] == ["10:10  NIFTY  22,600 PE likhne wale bhage · ?"]
    assert q[0]["why"].startswith("22,600 PE likhne wale bhage · +37.2L")


def test_now_rows_one_per_index_with_a_reason_when_missing():
    rr = [mark("10:00", "LEAN", -1, since="09:55"), mark("10:05", "TREND", -1, src="flow+fuel", since="09:55"),
          mark("10:05", "RANGE", idx="SENSEX", since="10:05")]
    dr = [dec("10:05", c=6), dec("10:05", "THAK", d=4, idx="SENSEX")]
    assert [r["line"] for r in messages.now_rows(rr, dr, ["NIFTY", "BANKNIFTY", "SENSEX"])] == [
        "NIFTY  TREND ▼ · flow+fuel · 6/7 saath · since 09:55", "BANKNIFTY  read abhi nahi",
        "SENSEX  RANGE · ▲4/7 · since 10:05"]


def test_trade_and_health_are_changes_only():
    tr = {"id": "t1", "idx": "NIFTY"}
    v = {"ok": True, "state": "WARN", "d": -1, "trig_t": "11:07", "stop_f": 22780.0,
         "reason": "CE front gave up @ 22,780f · line 22,780f (HOLD v2)"}
    m = messages.trade(tr, v, "HOLD", dec("11:05", "THAK", d=4), "11:08")
    assert m["line"] == "11:07  TRADE  WARN · CE front gave up @ 22,780f · 4/7 khilaaf · stop 22,780f"
    assert m["key"] == "NIFTY|TRADE|11:07|WARN|t1" and m["id"] == "t1"
    assert messages.trade(tr, v, "WARN", None, "11:08") is None                        # the same state: said already
    assert messages.trade(tr, dict(v, state="HOLD"), "WARN", None, "11:08") is None     # HOLD is the quiet state
    assert messages.trade(tr, {"ok": False, "why": "x"}, None, None, "11:08") is None
    ok = {"ok": True, "missing": [], "text": None}
    nahi = {"ok": False, "missing": ["book", "GoCharting"], "text": "RECORDING NAHI: book, GoCharting"}
    assert messages.health(None, None, "09:16") is None
    assert messages.health(ok, None, "09:20")["line"] == "09:20  HEALTH  TapeMap live · recording ok"
    assert messages.health(ok, "TapeMap live", "09:21") is None
    assert messages.health(nahi, "TapeMap live", "11:02")["line"] == "11:02  HEALTH  RECORDING NAHI · book, GoCharting"
    assert messages.health(nahi, "RECORDING NAHI", "11:03") is None
    assert messages.health(ok, "RECORDING NAHI", "11:09")["line"] == "11:09  HEALTH  RECORDING OK"


def test_build_is_the_same_whatever_the_row_order():
    """Anytime-start: the same rows give the same stream, however the logs were appended."""
    rr = [mark("09:55", "LEAN", -1, flip=22800.0), ev("10:10", "QUIT", -1, "a", k=22600.0, side="PE"),
          ev("10:10", "QUIT", -1, "b", k=22550.0, side="PE"), mark("10:10", "WAIT")]
    dr = [dec("09:55"), dec("10:10", "THAK", d=4, ty="MIXED")]
    assert messages.build(rr, dr) == messages.build(rr[::-1], dr[::-1])


def test_one_malformed_row_is_skipped_and_counted_never_raised():
    """A bad dir, a text number or a non-text close in ONE row must not freeze the stream (the pass would raise on every
    pass): the row is skipped, counted in messages.SKIPPED, and the held state is not poisoned by it."""
    rr = [mark("09:55", "LEAN", -1, flip=22800.0),
          mark("10:00", "TREND", "up"),                                   # dir that is not -1 / 0 / 1
          mark("10:05", "TREND", -1, flip="22780"),                       # a number as text
          mark(1007, "RANGE", 0),                                         # a close that is not text: not a row at all
          mark("10:10", "TREND", -1, flip=22780.0),
          ev("10:12", "QUIT", -1, "gave back", k="abc", side="PE")]       # a strike as text
    bad = dec("10:15", "JAARI", ld=-1, c=5)
    bad["call"]["signs"] = 5                                              # not a list
    dr = [bad, dec("10:20", "JAARI", ld=-1, c=5)]
    ms = messages.build(rr, dr)
    assert lines(ms, "READ") == ["09:55  NIFTY  WAIT → LEAN ▼ · ? · flip 22,800s",
                                 "10:10  NIFTY  LEAN ▼ → TREND ▼ · ? · flip 22,780s"]
    assert lines(ms, "LEG") == ["10:20  NIFTY  ▼ leg jaari · 5/7 saath"]
    assert messages.SKIPPED["n"] == 4
    assert messages.build([], []) == [] and messages.SKIPPED["n"] == 0


def test_jarvis_lines_say_a_word_change_once_blind_once_and_a_watch_hit():
    """Jarvis v3 Task 2: kind JARVIS from the call log (jarvis_log rows) -- one line per ACTION word change keyed at its
    `since`, CAN'T SEE once per blind stretch, the word said again (at its own minute) once she can see, and a watch hit
    from the command log with the card's word, count and last answer. Other command rows say nothing."""
    def crow(t, word, since=None, w=4, a=1, lean=-1, blind=False, idx="NIFTY"):
        return {"idx": idx, "t": t, "word": word, "lean": lean, "since": since, "blind": blind,
                "count": {"with": w, "against": a, "N": w + a}}
    rows = [crow("09:56", "TREND ▼", "09:56"), crow("09:57", "TREND ▼", "09:56"), crow("10:10", "HOLD ▼", "10:10", 2, 2),
            crow("12:41", "CAN'T SEE", lean=0, blind=True), crow("12:42", "CAN'T SEE", lean=0, blind=True),
            crow("12:50", "HOLD ▼", "10:10"), crow("12:51", "HOLD ▼", "10:10"),
            crow("10:00", "HOLD ▲", "10:00", lean=1, idx="SENSEX"), crow("10:01", "HOLD ▲", lean=1, idx="SENSEX")]
    hits = [{"kind": "watch_hit", "id": 3, "idx": "NIFTY", "t": "11:42", "level": 22800.0, "frame": "s", "px": 22800.4,
             "card": {"word": "TREND ▼", "count": {"with": 4, "against": 1, "N": 5},
                      "answer": "last answer 10:38 22,950s PE ±2 BROKEN"}},
            {"kind": "watch", "idx": "NIFTY", "t": "10:12:00", "text": "watch 22800s", "ok": True}]
    ms = messages.jarvis(rows, hits)
    assert [m["line"] for m in ms] == [
        "09:56  NIFTY  TREND ▼ · WITH 4 · AGAINST 1 · since 09:56",
        "10:00  SENSEX  HOLD ▲ · WITH 4 · AGAINST 1 · since 10:00",
        "10:10  NIFTY  HOLD ▼ · WITH 2 · AGAINST 2 · since 10:10",
        "11:42  NIFTY  WATCH 22,800s hit @22,800.4s · TREND ▼ · WITH 4 · AGAINST 1 · last answer 10:38 22,950s PE ±2 BROKEN",
        "12:41  NIFTY  CAN'T SEE · blind since 12:41",
        "12:50  NIFTY  HOLD ▼ · WITH 4 · AGAINST 1 · since 10:10"]
    assert {m["kind"] for m in ms} == {"JARVIS"} and len({m["key"] for m in ms}) == len(ms)
    assert messages.KINDS.index("DIN") < messages.KINDS.index("JARVIS") < messages.KINDS.index("TRADE")
    assert messages.jarvis([{"idx": "NIFTY", "t": "10:00", "word": "TREND ▼", "lean": 7}], []) == []   # a bad row: skipped



def test_jarvis_word_lines_go_quiet_on_telegram_past_20_a_day_per_index():
    """The review's ruling: past 20 ACTION-word lines a day for an index, the rest stay in the window (`quiet`), with one
    line saying so; CAN'T SEE and watch hits are never capped, and another index keeps its own 20. Her word 5 Nov (A255):
    TREND / PALAT? / PALAT are never quiet and never counted (the 20 had muted her 14:44 and 15:00 calls)."""
    import telegram_out
    rows = [{"idx": "NIFTY", "t": f"{10 + i // 60:02d}:{i % 60:02d}", "word": ("HOLD ▼", "RANGE")[i % 2], "lean": -1,
             "since": f"{10 + i // 60:02d}:{i % 60:02d}", "count": {"with": 3, "against": 1}} for i in range(22)]
    rows += [{"idx": "NIFTY", "t": "11:00", "word": "CAN'T SEE", "lean": 0, "blind": True},
             {"idx": "SENSEX", "t": "10:05", "word": "HOLD ▲", "lean": 1, "since": "10:05"}]
    rows += [{"idx": "NIFTY", "t": t, "word": w, "lean": ln, "since": t}
             for t, w, ln in (("11:10", "TREND ▼", -1), ("11:20", "PALAT? ▼", -1), ("11:30", "PALAT ▲", 1))]
    ms = messages.jarvis(rows, [{"kind": "watch_hit", "id": 1, "idx": "NIFTY", "t": "11:30", "level": 22800.0,
                                 "frame": "s", "px": 22799.0, "card": {}}])
    words = [m for m in ms if m["idx"] == "NIFTY" and m["word"] in ("HOLD ▼", "RANGE")]
    assert len(words) == 22 and [bool(m.get("quiet")) for m in words] == [False] * 20 + [True] * 2
    q = [m for m in ms if m["word"].startswith("JARVIS quiet")]
    assert [m["line"] for m in q] == ["10:20  NIFTY  JARVIS quiet on Telegram: 20 today (TREND / PALAT still sent)"] \
        and telegram_out.wants(q[0])
    assert all(telegram_out.wants(m) for m in ms if m["word"] in ("CAN'T SEE", "HOLD ▲") or m["word"].startswith("WATCH"))
    assert not telegram_out.wants(words[-1])
    loud = [m for m in ms if m["idx"] == "NIFTY" and m["word"] in ("TREND ▼", "PALAT? ▼", "PALAT ▲")]
    assert len(loud) == 3 and not any(m.get("quiet") for m in loud) and all(telegram_out.wants(m) for m in loud)


def test_jarvis_palat_in_the_action_word_is_sent_under_an_unchanged_state_word():
    """6 Nov: `word` is the market state now, so her PALAT? / PALAT (A255) ride the ACTION word: one always-sent line when
    the action turns INTO PALAT?/PALAT, even though the state word (TREND) did not change. A row with no `action` (a log
    from before this build) behaves exactly as before."""
    import telegram_out

    def r(t, action, word="TREND ▲", since="10:40"):
        return {"idx": "NIFTY", "t": t, "word": word, "lean": 1, "since": since, "action": action,
                "count": {"with": 3, "against": 1, "N": 4}}
    ms = messages.jarvis([r("10:40", "HOLD ▲"), r("10:41", "HOLD ▲"), r("10:42", "PALAT? ▲"), r("10:43", "PALAT? ▲"),
                          r("10:44", "HOLD ▲"), r("10:45", "PALAT ▼")], [])
    assert [m["line"] for m in ms] == [
        "10:40  NIFTY  TREND ▲ · WITH 3 · AGAINST 1 · since 10:40",
        "10:42  NIFTY  PALAT? ▲ · WITH 3 · AGAINST 1 · TREND ▲ since 10:40",
        "10:45  NIFTY  PALAT ▼ · WITH 3 · AGAINST 1 · TREND ▲ since 10:40"]
    assert all(not m.get("quiet") and telegram_out.wants(m) for m in ms)
    old = [{"idx": "NIFTY", "t": "10:40", "word": "TREND ▲", "lean": 1, "since": "10:40"},
           {"idx": "NIFTY", "t": "10:41", "word": "TREND ▲", "lean": 1, "since": "10:40"}]
    assert [m["word"] for m in messages.jarvis(old, [])] == ["TREND ▲"]


def test_jarvis_palat_flicker_sends_once_per_state_run():
    """F3 (A255, 6 Nov market-state build): PALAT? once per state run, PALAT once per direction; a new `since` re-arms."""
    def r(t, a, since="10:40"):
        return {"idx": "NIFTY", "t": t, "word": "TREND ▲", "lean": 1, "since": since, "action": a, "count": None}
    def n(rows):
        return sum(m["word"].startswith("PALAT") for m in messages.jarvis(rows, []))
    flick = [r("10:41", "PALAT? ▲"), r("10:42", "HOLD ▲"), r("10:43", "PALAT? ▲"), r("10:44", "HOLD ▲"), r("10:45", "PALAT? ▲")]
    assert n(flick) == 1
    assert n(flick + [r("11:00", "HOLD ▲", "11:00"), r("11:01", "PALAT? ▲", "11:00")]) == 2
    assert n([r("10:41", "PALAT ▲"), r("10:42", "HOLD ▲"), r("10:43", "PALAT ▼")]) == 2


def test_jarvis_state_line_carries_the_fuel_grade_not_the_legs_lean():
    """I2: TREND ▼ on a ▲ pullback leg. Her phone reads the state's fuel, the word's own arrow colours it; the PALAT
    action line keeps the lean's count; an old row with no grade reads as before."""
    ms = messages.jarvis([{"idx": "NIFTY", "t": "10:30", "word": "TREND ▼", "lean": 1, "since": "10:30",   # the log ran
                           "grade": "tired", "count": {"with": 6, "against": 2, "N": 8}},             # (late-start T1)
                          {"idx": "NIFTY", "t": "10:40", "word": "TREND ▼", "lean": 1, "since": "10:30",
                           "action": "PALAT? ▲", "grade": "tired", "count": {"with": 6, "against": 2, "N": 8}},
                          {"idx": "SENSEX", "t": "10:30", "word": "TREND ▲", "lean": 1, "since": "10:30",
                           "grade": "fuel blind", "count": {"with": 0, "against": 0, "N": 0}},
                          {"idx": "SENSEX", "t": "10:50", "word": "RANGE", "lean": 1, "since": "10:50",
                           "count": {"with": 3, "against": 1, "N": 4}}], [])
    assert [m["line"] for m in ms] == [
        "10:30  NIFTY  TREND ▼ · fuel tired · since 10:30",
        "10:30  SENSEX  TREND ▲ · fuel blind · since 10:30",
        "10:40  NIFTY  PALAT? ▲ · WITH 6 · AGAINST 2 · TREND ▼ since 10:30",
        "10:50  SENSEX  RANGE · WITH 3 · AGAINST 1 · since 10:50"]
    assert [m["dir"] for m in ms] == [-1, 1, 1, 1]


def test_jarvis_banknifty_lines_stay_in_the_window():
    """I3 ruling (6 Nov): she trades NIFTY and SENSEX; BANKNIFTY's JARVIS lines are rows and window only, never Telegram."""
    import telegram_out
    ms = messages.jarvis([{"idx": "BANKNIFTY", "t": "10:40", "word": "TREND ▲", "lean": 1, "since": "10:40",
                           "action": "PALAT ▼"},
                          {"idx": "BANKNIFTY", "t": "10:41", "word": "CAN'T SEE", "lean": 0, "blind": True},
                          {"idx": "NIFTY", "t": "10:40", "word": "TREND ▲", "lean": 1, "since": "10:40"}], [])
    bn = [m for m in ms if m["idx"] == "BANKNIFTY"]
    assert len(bn) == 3 and all(m.get("quiet") and not telegram_out.wants(m) for m in bn)
    assert [telegram_out.wants(m) for m in ms if m["idx"] == "NIFTY"] == [True]


def test_jarvis_palat_is_said_once_when_the_state_failed_and_the_word_is_the_action():
    """M9: the market state failed, so `word` IS the ACTION word; the PALAT line goes once (the word line), not twice."""
    ms = messages.jarvis([{"idx": "NIFTY", "t": "10:40", "word": "HOLD ▲", "action": "HOLD ▲", "lean": 1, "since": "10:30"},
                          {"idx": "NIFTY", "t": "10:42", "word": "PALAT ▼", "action": "PALAT ▼", "lean": -1,
                           "since": "10:42"}], [])
    assert [m["word"] for m in ms] == ["HOLD ▲", "PALAT ▼"]


def test_a_read_line_built_from_a_rebuilt_mark_is_quiet_and_says_backfilled():
    """Late-start Task 1: a READ word / QUIT line from a mark or event the log wrote late (`log_src` "backfill") is said
    once, quiet (the window only) and its line ends '· backfilled', as the FLOW lines do (A175); a live one is not."""
    import telegram_out
    rr = [mark("09:55", "LEAN", -1, flip=22800.0, log_src="backfill"),
          ev("09:55", "QUIT", -1, "22,800 PE likhne wale bhage", k=22800, side="PE", log_src="backfill"),
          mark("11:40", "RANGE", 0, box={"top": {"k": 22900}, "bottom": {"k": 22700}}, log_src="live"),
          ev("11:40", "QUIT", 1, "22,900 CE likhne wale bhage", k=22900, side="CE", log_src="live")]
    ms = messages.build(rr, [])
    old, new = [m for m in ms if m["t"] == "09:55"], [m for m in ms if m["t"] == "11:40"]
    assert len(old) == 2 and all(m["quiet"] and m["backfilled"] and m["line"].endswith(" · backfilled")
                                 and not telegram_out.wants(m) for m in old)
    assert len(new) == 2 and not any(m.get("quiet") or m.get("backfilled") or "backfilled" in m["line"] for m in new)
    assert "NIFTY|READ|09:55|WAIT → LEAN ▼" in {m["key"] for m in old}       # the write-once key is unchanged


def test_a_jarvis_word_set_before_its_call_log_ran_is_quiet_and_says_backfilled():
    """Late-start Task 1: Jarvis keys a word line at its `since`. A since more than 5 min before the first call row of its
    run (a late start, or back after a hole) was rebuilt, not seen live: quiet, '· backfilled', and not counted in the
    20. A since inside the run is live (a word confirmed a few minutes after it began stays loud)."""
    import telegram_out

    def r(t, word, since, idx="NIFTY"):
        return {"idx": idx, "t": t, "word": word, "lean": -1, "since": since, "count": {"with": 3, "against": 1, "N": 4}}
    ms = messages.jarvis([r("11:34", "TREND ▼", "11:20"), r("11:35", "TREND ▼", "11:20"), r("11:36", "RANGE", "11:35"),
                          r("11:34", "HOLD ▼", "11:31", idx="SENSEX"),
                          r("13:00", "HOLD ▼", "12:40"), r("13:01", "HOLD ▼", "12:40")], [])
    by = {(m["idx"], m["t"]): m for m in ms}
    bf = by[("NIFTY", "11:20")]
    assert bf["quiet"] and bf["backfilled"] and bf["line"].endswith(" · backfilled") and not telegram_out.wants(bf)
    assert by[("NIFTY", "12:40")]["backfilled"]                              # back after a hole (11:36 -> 13:00)
    for k in (("NIFTY", "11:35"), ("SENSEX", "11:31")):                      # inside the run; 3 min before it: live
        assert not by[k].get("backfilled") and not by[k].get("quiet") and telegram_out.wants(by[k])
    assert [m["t"] for m in ms] == sorted(m["t"] for m in ms)


def test_a_jarvis_word_with_a_malformed_or_missing_since_is_emitted_untagged():
    """Fix wave 1: a `since` that is not HH:MM (or absent) means not backfilled: the line is kept, as before Task 1."""
    def r(t, since):
        return {"idx": "NIFTY", "t": t, "word": "TREND ▼", "lean": -1, "since": since, "count": {"with": 3, "against": 1, "N": 4}}
    for since in ("soon", None):
        ms = messages.jarvis([r("11:34", since), r("11:35", since)], [])
        assert len(ms) == 1 and not ms[0].get("backfilled") and not ms[0].get("quiet")


# ---- late-start Task 6: CATCHING UP, then READY (messages.catchup / ready / hush) ------------------------------------

BLIND = ["Dext footprint missing since 11:34 · newest 1 min blind",                     # 23 Nov, SENSEX's first frame
         "fut 1-min bars from the book for 1 min (Dext has no 1-minute bars there)",
         "EM: could not check — no chain row 09:20–09:30",
         "speed warm-up: could not check — no rank reference for NIFTY 2026-11-23"]
WHOLE = ["recorded live from 11:32: 09:16–11:32 rebuilt (chain backfill, Dext)", "NIFTY flow missing 11:45–11:45",
         "EM: could not check — no chain row 09:20–09:30"]
NO_DEXT = ["Dext footprint missing since 09:15 · newest 140 min from the book 3, blind 137",    # BANKNIFTY, all day
           "recorded live from 11:32: 09:15–11:32 rebuilt (chain backfill, Dext)",
           "speed warm-up: could not check — no rank reference for BANKNIFTY 2026-11-23"]
IN = {"fut": True, "jarvis": None, "dext": None, "rank": None}                           # the server's flags: nothing failed


def test_catchup_an_on_time_start_is_ready_from_the_first_pass_and_says_nothing():
    """Decision 2: a start at or before 09:20 (or no session start at all) is READY whatever the pieces say: no line, no
    ready_at, nothing waited for -- the feature is inert on an on-time day."""
    for since in ("09:05", "09:20", None):
        st = messages.catchup(since, "09:21", None, BLIND, {"fut": None, "jarvis": None, "dext": None, "rank": None})
        assert st == {"state": "READY", "waiting": [], "not_rebuilt": [], "since": since, "ready_at": None, "line": None}
        assert messages.ready("NIFTY", st) is None


def test_catchup_a_late_start_with_every_piece_in_is_ready_at_once_with_one_line():
    import telegram_out
    st = messages.catchup("12:04", "12:05", "09:15", WHOLE[:1], dict(IN, plan=True, hs=True))
    assert st == {"state": "READY", "waiting": [], "not_rebuilt": [], "since": "12:04", "ready_at": "12:05",
                  "line": "READY 12:05 · 09:15 se rebuilt · nahi bana: kuch nahi"}
    m = messages.ready("NIFTY", st)
    assert m["line"] == "12:05  HEALTH  NIFTY READY 12:05 · 09:15 se rebuilt · nahi bana: kuch nahi"
    assert m["kind"] == "HEALTH" and m["ev"] == "READY" and telegram_out.wants(m)
    bn = messages.ready("BANKNIFTY", st)                                    # I3: BANKNIFTY is rows, never her phone
    assert bn["quiet"] and not telegram_out.wants(bn) and bn["key"] != m["key"]


def test_catchup_the_23_nov_shape_waits_for_the_named_pieces_then_is_ready_and_never_goes_back():
    """SENSEX 23 Nov: no frame yet, then a first frame of one minute (blind 8 of 8), then the morning two passes later.
    Each waited-for piece is named; READY is latched: a later pass with the pieces gone again returns the same status."""
    st = messages.catchup("11:32", "11:33", None, (), IN)                                # no frame built yet
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["Jarvis subah", "Dext flow", "rank ref"]
    st = messages.catchup("11:32", "11:35", "11:34", BLIND, IN, st)                      # the blind first frame
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["Jarvis subah", "rank ref"] and st["ready_at"] is None
    assert st["line"] == "CATCHING UP · intezaar: Jarvis subah, rank ref" and messages.ready("SENSEX", st) is None
    tail = ["Dext footprint missing since 09:16 · newest 141 min blind"] + WHOLE[:1] + BLIND[3:]
    st = messages.catchup("11:32", "11:37", "09:16", tail, IN, st)                       # the morning, no flow yet
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["Dext flow", "rank ref"]
    st = messages.catchup("11:32", "11:45", "09:16", WHOLE, IN, st)                      # the flow whole (a 1-min lag is not a hole)
    assert st["state"] == "READY" and st["ready_at"] == "11:45" and st["not_rebuilt"] == []
    assert messages.catchup("11:32", "11:50", None, BLIND, {"fut": None, "jarvis": None, "dext": None, "rank": None}, st) is st


def test_catchup_an_index_with_no_dext_flow_never_waits_for_it():
    """BANKNIFTY has no Dext flow at all ("blind 137" the whole day): the piece is named under not_rebuilt, never waited."""
    sv = dict(IN, dext="is index ka Dext flow nahi hota", rank="flow yardstick nahi")
    st = messages.catchup("11:32", "11:36", "09:15", NO_DEXT, sv)
    assert st["state"] == "READY" and st["waiting"] == [] and st["ready_at"] == "11:36"
    assert st["not_rebuilt"] == ["Dext flow: is index ka Dext flow nahi hota", "rank ref: flow yardstick nahi"]
    assert st["line"].endswith("nahi bana: Dext flow: is index ka Dext flow nahi hota, rank ref: flow yardstick nahi")


def test_catchup_a_piece_its_owner_reported_failed_is_named_and_never_blocks():
    """Decision 5: each piece stops being waited for when it arrives or when the code path that owns it says failed / not
    available (a str in `sv`); then it is under not_rebuilt with that reason and the index is READY."""
    tail = ["Dext footprint missing since 09:15 · newest 140 min blind", WHOLE[0]]
    st = messages.catchup("11:32", "11:38", "09:15", tail, dict(IN, dext="Dext bridge juda nahi", plan=True, hs=True))
    assert st["state"] == "READY" and st["not_rebuilt"] == ["Dext flow: Dext bridge juda nahi"]      # NIFTY, bridge down
    for k, name in (("fut", "fut 1-min"), ("rank", "rank ref"), ("plan", "plan"), ("hs", "handshake")):
        notes = WHOLE + BLIND[3:] * (k == "rank")                       # the rank note is in the frame only for its own case
        st = messages.catchup("11:32", "11:38", "09:15", notes, {**IN, "plan": True, "hs": True, k: "fail hua"})
        assert (st["state"], st["waiting"], st["not_rebuilt"]) == ("READY", [], [f"{name}: fail hua"])
    st = messages.catchup("11:32", "11:38", "11:34", [], dict(IN, jarvis="chain backfill ne subah nahi di"))
    assert st["state"] == "READY" and st["not_rebuilt"] == ["Jarvis subah: chain backfill ne subah nahi di"]
    st = messages.catchup("11:32", "11:38", "09:15", WHOLE, dict(IN, plan=None, hs=None))            # NIFTY's two passes
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["plan", "handshake"]


def test_catchup_a_hole_behind_a_live_flow_tail_is_named_and_the_backstop_gives_up_a_piece_nobody_reported():
    """A morning hole behind a live tail is not coming (Dext is posting and did not carry it): named, not waited for. A
    piece nobody reported on is given up CATCHUP_MAX_M after the start, by name: the status can never hang."""
    hole = ["Dext footprint missing 09:15–10:02", "Dext footprint missing 11:40–11:41", WHOLE[0]]
    st = messages.catchup("11:32", "11:36", "09:15", hole, IN)
    assert st["state"] == "READY" and st["not_rebuilt"] == ["Dext flow: 09:15–10:02 nahi mila"]     # 11:40: after the start
    st = messages.catchup("11:32", "11:36", "09:15", ["NIFTY flow missing 09:16–09:40", "NIFTY flow missing 10:01–10:01",
                                                      "NIFTY flow missing 10:30–10:31"], IN)
    assert st["not_rebuilt"] == ["Dext flow: 09:16–09:40 +2 aur nahi mila"]                         # the first, the rest counted
    tail = ["Dext footprint missing since 09:15 · newest 150 min blind", WHOLE[0]]
    st = messages.catchup("11:32", "11:51", "09:15", tail, IN)
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["Dext flow"]
    st = messages.catchup("11:32", "11:52", "09:15", tail, IN, st)
    assert st["state"] == "READY" and st["ready_at"] == "11:52"
    assert st["not_rebuilt"] == ["Dext flow: 11:52 tak nahi aaya"]                                  # fix wave 1: named by time


def test_a_jarvis_line_of_a_catching_up_row_is_quiet_says_so_and_is_not_counted():
    """Decision 3: a call row written while its index was CATCHING UP carries `catchup`; its word, PALAT and CAN'T SEE
    lines are written once, quiet (the window only), end '· catching up' and are not in the 20; her watch stays hers; the
    next word, on a row after READY, is loud. A READ line is hushed the same way (messages.hush)."""
    import telegram_out
    cu = {"state": "CATCHING UP", "waiting": ["Jarvis subah"]}

    def r(t, word, since, idx="SENSEX", **kw):
        return dict({"idx": idx, "t": t, "word": word, "lean": 0, "since": since, "count": {"with": 0, "against": 0, "N": 0}}, **kw)
    rows = [r("11:34", "OPENING", "11:34", catchup=cu), r("11:36", "TREND ▼", "11:36", catchup=cu, action="PALAT? ▼"),
            r("11:37", "CAN'T SEE", None, catchup=cu, blind=True), r("11:38", "TREND ▼", "11:36"),
            r("11:45", "RANGE", "11:45")]
    hit = {"kind": "watch_hit", "id": 1, "idx": "SENSEX", "t": "11:35", "level": 83300.0, "frame": "s", "px": 83301.0, "card": {}}
    ms = messages.jarvis(rows, [hit])
    hushed = [m for m in ms if m.get("catchup")]
    assert [m["line"] for m in hushed] == [
        "11:34  SENSEX  OPENING · WITH 0 · AGAINST 0 · since 11:34 · catching up",
        "11:36  SENSEX  PALAT? ▼ · WITH 0 · AGAINST 0 · TREND ▼ since 11:36 · catching up",
        "11:36  SENSEX  TREND ▼ · WITH 0 · AGAINST 0 · since 11:36 · catching up",
        "11:37  SENSEX  CAN'T SEE · blind since 11:37 · catching up"]
    assert all(m["quiet"] and not telegram_out.wants(m) for m in hushed)
    loud = [m for m in ms if not m.get("catchup")]
    assert [m["word"] for m in loud] == ["WATCH 83,300s hit @83,301s", "TREND ▼", "RANGE"]      # 11:38: she can see again
    assert all(telegram_out.wants(m) for m in loud)
    many = [r(f"10:{i:02d}", ("HOLD ▼", "RANGE")[i % 2], f"10:{i:02d}", idx="NIFTY", catchup=cu) for i in range(30)]
    assert not any(m["word"].startswith("JARVIS quiet") for m in messages.jarvis(many, []))     # never counted in the 20
    rd = messages.build([mark("11:35", "RANGE", 0, box={"top": {"k": 25800}, "bottom": {"k": 25500}})], [])[0]
    h = messages.hush(rd)
    assert h["quiet"] and h["catchup"] and h["line"] == rd["line"] + " · catching up" and h["key"] == rd["key"]
    assert not telegram_out.wants(h)


# ---- late-start fix wave 1 ------------------------------------------------------------------------------------------

def test_the_word_standing_at_ready_is_said_again_loud_once():
    """Fix wave 1 (1): 23 Nov -- TREND ▼ hushed while catching up, the same word standing at READY. The first row after
    READY says it again, loud, at its own minute (a new key); later rows say nothing more."""
    import telegram_out
    cu = {"state": "CATCHING UP"}

    def r(t, **kw):
        return dict({"idx": "NIFTY", "t": t, "word": "TREND ▼", "lean": -1, "since": "11:20",
                     "count": {"with": 3, "against": 1, "N": 4}}, **kw)
    rows = [r("11:35", catchup=cu), r("11:36", catchup=cu), r("11:44"), r("11:45"), r("11:46")]
    ms = messages.jarvis(rows, [])
    loud = [m for m in ms if not m.get("quiet")]
    assert [m["t"] for m in loud] == ["11:44"] and telegram_out.wants(loud[0])
    assert [m["t"] for m in ms if m.get("catchup")] == ["11:20"]
    assert len({m["key"] for m in ms}) == len(ms) == 2


# ---- late-start final fix wave (whole-change review) ----------------------------------------------------------------

def _jr(t, word="TREND ▼", since="11:30", **kw):
    return dict({"idx": "NIFTY", "t": t, "word": word, "lean": -1, "since": since, "count": {"with": 3, "against": 1, "N": 4}}, **kw)


def test_a_palat_or_cant_see_hushed_while_catching_up_is_said_once_loud_after_ready_if_it_still_stands():
    """Final fix I2: a PALAT? / CAN'T SEE hushed during catch-up is said again, loud, once, on the first row after READY at
    that row's own minute (a new key) -- only if it still stands there."""
    import telegram_out
    cu = {"state": "CATCHING UP"}
    pa = dict(action="PALAT? ▲")
    ms = messages.jarvis([_jr("11:34", catchup=cu, **pa), _jr("11:35", catchup=cu, **pa), _jr("11:44", **pa), _jr("11:45", **pa)])
    loud = [m for m in ms if not m.get("quiet")]
    assert [(m["t"], m["word"]) for m in loud] == [("11:44", "PALAT? ▲"), ("11:44", "TREND ▼")]
    assert all(telegram_out.wants(m) for m in loud) and len({m["key"] for m in ms}) == len(ms)
    gone = messages.jarvis([_jr("11:34", catchup=cu, **pa), _jr("11:44"), _jr("11:45", **pa)])   # no longer stands at 11:44
    assert [(m["t"], m["word"]) for m in gone if not m.get("quiet")] == [("11:44", "TREND ▼")]  # 11:45: same run, said once
    bl = dict(blind=True)
    ms = messages.jarvis([_jr("11:34", catchup=cu, **bl), _jr("11:44", **bl), _jr("11:45", **bl)])
    assert [(m["t"], m["word"]) for m in ms if not m.get("quiet")] == [("11:44", "CAN'T SEE")]
    ms = messages.jarvis([_jr("11:34", catchup=cu), _jr("11:35", catchup=cu, **bl), _jr("11:44"), _jr("11:45")])
    assert [(m["t"], m["word"]) for m in ms if not m.get("quiet")] == [("11:44", "TREND ▼")]    # she sees again: the word only


def _head_messages(tmp_path):
    """messages.py as committed at git HEAD (read-only `git show`), loaded as its own module from the test's tmp dir."""
    import importlib.util
    import os
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    src = subprocess.run(["git", "show", "HEAD:messages.py"], cwd=here, capture_output=True, check=True).stdout
    p = tmp_path / "messages_head.py"
    p.write_bytes(src)
    spec = importlib.util.spec_from_file_location("messages_head", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _phone(mod, rows):
    """What reaches her phone, minute by minute as the pass runs: each minute the lines from the rows so far, through
    telegram_out's own wants + FRESH_S gate, once per key -> [(idx, word, agree, level)] in send order."""
    import telegram_out
    sent, keys = [], set()
    for n in range(1, len(rows) + 1):
        now = messages._mm(rows[n - 1]["t"])
        for m in mod.jarvis(rows[:n]):
            age = (now - messages._mm(m["t"])) * 60
            if telegram_out.wants(m) and -60 <= age <= telegram_out.FRESH_S and m["key"] not in keys:
                keys.add(m["key"])
                sent.append((m["idx"], m["word"], m["agree"], m["level"]))
    return sent


def test_a_6_to_10_minute_hole_on_an_on_time_day_sends_the_same_words_as_head(tmp_path):
    """Final fix I3: a hole of 6-10 min in the call log on an on-time day (no catch-up). The word set during the hole was
    sent to her phone at HEAD (under FRESH_S old); after the catch-up work it was marked late and stayed quiet for good.
    Now the late line stays in the window and the word is said, loud, on the next row -- the same words reach the phone."""
    head = _head_messages(tmp_path)
    for hole in range(6, 11):
        rows = [_jr(f"10:0{i}", "RANGE", "10:00") for i in range(3)]                  # 10:00-10:02, then the hole
        back = 3 + hole                                                                # the log resumes here
        rows += [_jr(f"10:{back + i:02d}", "TREND ▼", "10:03") for i in range(4)]       # set at 10:03, inside the hole
        assert messages._mm(rows[3]["t"]) - messages._mm("10:03") > 5                  # confluence_log.LATE_M: "late"
        want = _phone(head, rows)
        assert [w[1] for w in want] == ["RANGE", "TREND ▼"], (hole, want)              # HEAD sent the hole's word
        assert _phone(messages, rows) == want, hole


def test_catchup_a_nifty_flow_gap_still_open_now_is_waited_for_not_an_old_hole():
    """Final fix M3: SENSEX reads NIFTY's flow; its gaps come as "NIFTY flow missing a–b" with no "since" tail form. A gap
    from the morning that reaches the current minute is the flow still blind now: waited for (the backstop bounds it),
    never named as an old morning hole. A closed morning hole is still named; a 1-min lag at now is still not a hole."""
    st = messages.catchup("11:32", "11:40", "09:15", ["NIFTY flow missing 09:16–11:40", WHOLE[0]], IN)
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["Dext flow"], st
    st = messages.catchup("11:32", "11:41", "09:15", ["NIFTY flow missing 09:16–11:40", WHOLE[0]], IN, st)   # newest bar landing
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["Dext flow"], st
    st = messages.catchup("11:32", "11:44", "09:15", ["NIFTY flow missing 09:16–10:40", WHOLE[0]], IN, st)
    assert st["state"] == "READY" and st["not_rebuilt"] == ["Dext flow: 09:16–10:40 nahi mila"]
    st = messages.catchup("11:32", "11:52", "09:15", ["NIFTY flow missing 09:16–11:52", WHOLE[0]], IN)
    assert st["state"] == "READY" and st["not_rebuilt"] == ["Dext flow: 11:52 tak nahi aaya"]       # the backstop
    blind = messages.catchup("11:32", "11:52", "09:15", ["NIFTY flow missing 09:16–11:52"], IN)
    assert messages.dext_back("SENSEX", blind, "11:55", "09:15", ["NIFTY flow missing 09:16–11:55"]) is None


def test_catchup_dext_is_waited_for_until_it_arrives_and_named_by_time_at_the_backstop():
    """Fix wave 1 (3): no bridge grace -- the flow arriving at minute 12 is READY then with nothing missing; never arriving
    is READY at the backstop with the piece named 'HH:MM tak nahi aaya'."""
    tail = ["Dext footprint missing since 09:15 · newest 140 min blind", WHOLE[0]]
    st = messages.catchup("11:32", "11:43", "09:15", tail, IN)
    assert st["state"] == "CATCHING UP" and st["waiting"] == ["Dext flow"]
    st = messages.catchup("11:32", "11:44", "09:15", WHOLE[:1], IN, st)
    assert st["state"] == "READY" and st["ready_at"] == "11:44" and st["line"].endswith("nahi bana: kuch nahi")
    st = None
    for m in range(33, 53):
        st = messages.catchup("11:32", f"11:{m:02d}", "09:15", tail, IN, st)
    assert st["ready_at"] == "11:52" and st["not_rebuilt"] == ["Dext flow: 11:52 tak nahi aaya"]


def test_dext_back_says_the_flow_arrived_after_a_backstop_ready():
    """Fix wave 1 (3): READY at the backstop with Dext given up, then the frame has the flow -> one HEALTH line (the server
    says it once per run); nothing while the tail is still blind, nothing for a READY that had Dext in."""
    import telegram_out
    tail = ["Dext footprint missing since 09:15 · newest 150 min blind", WHOLE[0]]
    st = messages.catchup("11:32", "11:52", "09:15", tail, IN)
    assert messages.dext_back("NIFTY", st, "11:55", "09:15", tail) is None
    m = messages.dext_back("NIFTY", st, "11:58", "09:15", WHOLE[:1])
    assert m["line"] == "11:58  HEALTH  Dext flow aa gaya 11:58 · NIFTY · ab poora" and m["kind"] == "HEALTH"
    assert telegram_out.wants(m)
    ok = messages.catchup("11:32", "11:44", "09:15", WHOLE[:1], IN)
    assert messages.dext_back("NIFTY", ok, "11:58", "09:15", WHOLE[:1]) is None
    assert messages.dext_back("NIFTY", st, "11:58", "09:15", None) is None


def test_catchup_an_absent_missing_list_is_not_known_yet():
    """Fix wave 1 (4): a frame with no `missing` list (it failed) does not count the flow and rank pieces as in."""
    for notes in (None, "x", {}):
        st = messages.catchup("11:32", "11:36", "09:15", notes, IN)
        assert st["state"] == "CATCHING UP" and st["waiting"] == ["Dext flow", "rank ref"], notes
    st = messages.catchup("11:32", "11:52", "09:15", None, IN)                             # the backstop still bounds it
    assert st["state"] == "READY" and st["not_rebuilt"] == ["Dext flow: 11:52 tak nahi aaya", "rank ref: 20 min mein nahi aaya"]
