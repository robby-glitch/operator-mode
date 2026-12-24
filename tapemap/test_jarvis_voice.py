"""jarvis_voice: the model behind one seam, fenced to the card (Jarvis v3 Task 7). No network, no real key: every test
points DIR and KEYS at tmp, and the providers are fakes (an injected callable, a fake `anthropic` module, a fake urlopen)."""
import json
import sys
import types

import pytest

import jarvis_voice as jv

CARD = {"ok": True, "idx": "NIFTY", "day": "2026-11-02", "at": "10:42", "asof": "10:42:51", "live": True,
        "word": "TREND ▼", "state": "HOLD", "lean": -1, "since": "09:56",
        "count": {"with": 4, "against": 1, "N": 6, "unread": 2,
                  "pieces": [{"k": "wf7", "side": "with", "text": "writers ±7 DOWN (CE +12.1L · PE −14.0L / 3 min)"},
                             {"k": "wall_ahead", "side": "against", "text": "wall ahead 22,900s PE 186L BUILDING"},
                             {"k": "fut_oi", "side": "with", "text": "fut OI fresh shorts +612 lots / 30 min"}]},
        "leg": "leg ▼ TREND 103 pts · 2.5σ · TOOT 09:51 · origin 23,135f 09:35 · extreme 23,002f 10:04",
        "expression": {"buyer": "buy the PE on a pullback to d1 22,990f, not chased · needs +62 pts today",
                       "seller": "sell the CE at / above 23,000s (23,043f): call writers are writing it · IV 13.4 vs RV 9.8 → rich",
                       "pick": "seller"},
        "wrong_line": "PALAT? if back past 22,938f (0.35 of the leg) · PALAT at 22,886f",
        "walls": {"ce": {"k": 23000, "f": 23043.0, "oi": 147.0, "state": "BUILDING"},
                  "pe": {"k": 22900, "f": 22943.0, "oi": 186.0, "state": "BUILDING"}},
        "health": {"missing": [], "notes": ["note 09:02 RBI 11:00 today"]},
        "voice": {"lines": ["old voice 77,777"], "provider": "claude", "fell_back": False, "why": None}}
ENGINE = [CARD["word"], CARD["leg"], CARD["wrong_line"]]
GOOD = "TREND ▼ since 09:56 · WITH 4 · AGAINST 1 · wrong if back past 22,938f"


REAL_LATER = jv.later        # conftest makes later a no-op in every test (no thread outlives one); the hook tests restore it


@pytest.fixture(autouse=True)
def _tmp(tmp_path, monkeypatch):
    monkeypatch.setattr(jv, "DIR", str(tmp_path / "jarvis"))
    monkeypatch.setattr(jv, "KEYS", str(tmp_path / "keys"))
    monkeypatch.setattr(jv, "ANALYST", str(tmp_path / "no-analyst.md"))   # the old 3-line voice unless a test gives one
    for k, v in (("_WORD", {}), ("_PREOPEN", set()), ("_SEQ", {}), ("_ASKED", {}), ("_VN", {"n": 0}), ("_KEPT", {}), ("_AFTER", {})):
        monkeypatch.setattr(jv, k, v)
    (tmp_path / "keys").mkdir()
    return tmp_path


def _log(tmp_path):
    p = tmp_path / "jarvis" / f"voice_{jv._today()}.jsonl"
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def say(text):
    return lambda system, user: text


# ---- the fence (code, never prompt) ----

def test_the_fence_rejects_a_made_up_number():
    assert jv.fence("TREND ▼ holds while the wall at 22,751s stands", CARD) == "fence: number not in the card"
    assert jv.fence("2192", CARD)            # ensure_ascii=False: the card's "→ rich" is not "→ rich", so no 2192


def test_the_fence_rejects_a_percent_or_a_rate_word():
    assert jv.fence("WITH 4 · writers 4% stronger", CARD) == "fence: rate sign"
    for ln in ("writers 4％ down", "a good chance of 22,900s", "odds favour TREND ▼", "confidence high", "likelihood low",
               "probably TREND ▼"):
        assert jv.fence(ln, CARD) == "fence: rate sign", ln


def test_the_fence_rejects_an_order_word():
    for ln in ("buy 5 lots now", "square off at 22,938f", "square-off at 22,938f", "squareoff at 22,938f",
               "go short below 22,886f", "consider shorting the CE", "shorted at 22,938f", "place it at 22,938f"):
        assert jv.fence(ln, CARD) == "fence: order word", ln
    assert jv.fence("fut OI fresh shorts", CARD) is None            # shorts: the card's OI noun


def test_the_fence_holds_the_count_to_the_card():
    assert jv.fence("WITH 4 · AGAINST 1", CARD) is None
    assert jv.fence("WITH 1 · AGAINST 4", CARD) == "fence: count mismatch"
    assert jv.fence("WITH 4", {"ok": True, "count": None, "x": 4}) == "fence: count mismatch"


def test_the_fence_rejects_four_lines_and_a_long_line():
    assert "4 lines" in jv.fence("\n".join([GOOD] * 4), CARD)
    assert "140" in jv.fence("TREND ▼ " + "x" * 140, CARD)


def test_the_fence_rejects_an_empty_reply():
    assert jv.fence("  \n ", CARD)


def test_the_fence_accepts_a_good_reply():
    assert jv.fence(GOOD + "\nwall ahead 22,900s PE 186L BUILDING · TOOT 09:51", CARD) is None


def test_numbers_normalise_indian_and_western_grouping_and_decimals():
    card = dict(CARD, extra={"oi": 2305100, "iv": 13.40})
    assert jv.fence("OI 23,05,100 · IV 13.4 · 186.0", card) is None
    assert jv.fence("OI 2,305,100", card) is None
    assert jv.fence("OI 23,05,101", card)


def test_times_count_as_numbers():
    assert jv.fence("TREND ▼ since 09:56", CARD) is None
    assert jv.fence("TREND ▼ since 10:42", dict(CARD, at="10:41")) is None     # asof 10:42:51 holds 10:42
    assert jv.fence("TREND ▼ since 9:56", CARD) is None           # the hour zero-padded
    assert jv.fence("TREND ▼ since 09:57", CARD) == "fence: number not in the card"


def test_the_old_voice_is_not_a_source_of_numbers():
    assert jv.fence("77,777", CARD)


def test_a_verbatim_clause_of_the_expression_may_carry_its_order_word():
    assert jv.fence('seller: "sell the CE at / above 23,000s (23,043f): call writers are writing it"', CARD) is None
    assert jv.fence("sell the CE at 23,000s", CARD)                 # not a verbatim clause


def test_the_fence_holds_a_levels_s_or_f_to_the_card():
    """I5 (final review): a spot strike printed as f is ~43 pts off and passed every check. A level (4-6 digits) with an s
    or f must stand in the card's text with that suffix."""
    assert jv.fence("PE wall 22,900s BUILDING · wrong past 22,938f", CARD) is None
    assert jv.fence("PE wall 22,900f BUILDING", CARD) == "fence: a level's s / f not as the card writes it"
    assert jv.fence("wrong past 22,938s", CARD) == "fence: a level's s / f not as the card writes it"
    assert jv.fence("CE 23,000s (23,043f)", CARD) is None and jv.fence("CE 23,043s", CARD)
    # fixes B: an upper-case S / F was read as a unit and skipped every level check; a glued unit on a level too
    assert jv.fence("wrong past 22,938S", CARD) == "fence: a level's s / f not as the card writes it"
    assert jv.fence("PE wall 22,900F", CARD) == "fence: a level's s / f not as the card writes it"
    assert jv.fence("PE wall 22,900S · wrong past 22,938F", CARD) is None          # the card's own suffixes, any case
    assert jv.fence("23000CE is the wall", CARD) == "fence: a level's unit not as the card writes it"
    assert jv.fence("23000CE is the wall", dict(CARD, leg=CARD["leg"] + " · 23000CE")) is None   # the card's own pair


def test_the_fence_holds_a_sign_to_the_card():
    """I5: `+200 so far` on a card that says `−200 so far` passed (the sign was not compared)."""
    card = dict(CARD, self="TREND ▼ since 09:56 · −200 so far · PALAT? said 0× · came true 0× · blind 0 min")
    assert jv.fence("TREND ▼ · −200 so far", card) is None
    assert jv.fence("TREND ▼ · +200 so far", card) == "fence: a sign not in the card"
    assert jv.fence("TREND ▼ · -200 so far", card) is None                       # the ASCII minus is the card's −
    assert jv.fence("writers CE +12.1L · PE −14.0L", card) is None
    assert jv.fence("writers CE −12.1L", card) == "fence: a sign not in the card"
    assert jv.fence("lean −1", card) is None and jv.fence("lean +1", card)        # the card's own value, its own sign
    assert jv.fence("22,900s–23,000s · 09:35–10:04 · 22,900s-23,000s", card) is None   # a range dash is never a sign


def test_the_fence_rejects_a_bare_level():
    """I5: `PE wall 22900` passed because the card's JSON holds the strike as a raw number. A level-sized number with no s /
    f passes only where the card's text (or her question) carries it bare."""
    assert jv.fence("PE wall 22900", CARD) == "fence: a level without s or f"
    assert jv.fence("PE wall 22,900", CARD) == "fence: a level without s or f"
    assert jv.fence("22,800 is not in today's frame", CARD, "what if 22800 breaks") is None   # her own number, bare
    assert jv.fence("OI 186L · RBI 2026", dict(CARD, day="2026-11-02")) is None   # a unit (L) is not a level; the day's year


def test_her_question_numbers_are_hers_to_quote():
    assert jv.fence("22,800 is not in today's frame · nearest wall 22,900s PE", CARD, "what if 22800 breaks") is None
    assert jv.fence("22,800 is not in today's frame", CARD)


# ---- speak ----

def test_no_key_gives_the_engine_lines_and_says_so():
    out = jv.speak(CARD)
    assert out == {"lines": ENGINE, "provider": "engine", "fell_back": True, "why": "no key"}


def test_the_engine_lines_are_the_cards_why_when_it_has_them():
    assert jv.speak(dict(CARD, why=["a", "b", "c", "d"]))["lines"] == ["a", "b", "c"]
    assert jv.engine_lines({"ok": False, "why": "could not check — no frame built yet"}) == ["could not check — no frame built yet"]
    assert jv.engine_lines({"ok": True})                          # never blank


def test_a_card_that_could_not_build_is_never_sent():
    calls = []
    out = jv.speak({"ok": False, "why": "could not check — no frame"}, provider=lambda s, u: calls.append(1) or GOOD)
    assert out["fell_back"] and not calls and out["lines"] == ["could not check — no frame"]


def test_an_injected_provider_that_passes_the_fence_speaks():
    seen = {}

    def fake(system, user):
        seen.update(system=system, user=user)
        return GOOD + "\n"

    out = jv.speak(CARD, provider=fake)
    assert out == {"lines": [GOOD], "provider": "injected", "fell_back": False, "why": None}
    assert "never" in seen["system"].lower() and "TREND ▼" in seen["user"] and "77,777" not in seen["user"]


@pytest.mark.parametrize("reply, check", [("TREND ▼ · wall 22,751s", "number not in the card"), ("writers 4% down", "rate sign"),
                                          ("buy 5 lots", "order word"), ("\n".join([GOOD] * 4), "4 lines")])
def test_a_reply_that_fails_the_fence_falls_back_and_names_the_check(reply, check):
    out = jv.speak(CARD, provider=say(reply))
    assert out["fell_back"] and out["lines"] == ENGINE and out["provider"] == "injected" and check in out["why"]


@pytest.mark.parametrize("reply, kept_out", [("TREND ▼ · wall 22,751s", "22,751"), ("writers 4% down", "%"),
                                             ("writers 4％ down", "％"), ("buy 5 lots", "buy"), ("buy 5 lots", "lots"),
                                             ("a good chance of TREND ▼", "chance")])
def test_what_the_fence_keeps_out_never_reaches_the_why_or_the_log(_tmp, reply, kept_out):
    out = jv.speak(CARD, provider=say(reply))
    row = json.dumps(_log(_tmp), ensure_ascii=False)
    assert out["fell_back"] and kept_out not in json.dumps(out, ensure_ascii=False) and kept_out not in row
    assert "%" not in row and "%" not in json.dumps(out, ensure_ascii=False)


def test_a_provider_error_falls_back_by_its_class_name_only(_tmp):
    def boom(system, user):
        raise RuntimeError("sk-ant-SECRET in a message")

    out = jv.speak(CARD, provider=boom)
    assert out["fell_back"] and out["why"] == "injected call failed — RuntimeError"
    assert "SECRET" not in json.dumps(_log(_tmp))


def test_the_log_row_shape(_tmp):
    jv.on_change(CARD, provider=say(GOOD))
    jv.answer(CARD, "why?", provider=say(GOOD))
    rows = _log(_tmp)
    assert [r["kind"] for r in rows] == ["change", "ask"]
    for r in rows:
        assert {"at", "t", "idx", "kind", "provider", "in_tokens", "out_tokens", "lines", "fell_back", "why"} <= set(r)
        assert r["idx"] == "NIFTY" and r["lines"] == [GOOD] and r["fell_back"] is False and len(r["t"]) == 8
    assert rows[1]["q"] == "why?"
    assert "%" not in json.dumps(rows)


def test_the_budget_cap_keeps_the_last_10_calls_for_her_asks(_tmp):
    (_tmp / "keys" / "cap.json").write_text('{"calls_per_day": 12}')
    calls = []

    def count(system, user):
        calls.append(1)
        return GOOD

    outs = [jv.speak(CARD, provider=count) for _ in range(3)]       # narrations stop at 12 - 10
    assert len(calls) == 2 and outs[2]["why"] == "cap reached (10 kept for her asks)" and outs[2]["provider"] == "engine"
    asks = [jv.answer(CARD, "why?", provider=count) for _ in range(11)]
    assert len(calls) == 12 and asks[-1]["why"] == "cap reached" and not asks[-2]["fell_back"]
    jv.speak(CARD)                                                  # no-key rows are not calls
    assert jv._calls_today() == 12


def test_one_torn_character_never_stops_the_budget(_tmp):
    jv.speak(CARD, provider=say(GOOD))
    with open(jv._path(), "ab") as f:
        f.write(b'{"provider": "claude", "x": "\xff\xfe"}\n\x80\x81 torn\n')
    jv.speak(CARD, provider=say(GOOD))
    assert jv._calls_today() == 3 and not jv.speak(CARD, provider=say(GOOD))["fell_back"]


def test_the_cap_defaults_to_a_backstop_not_a_conversation_limit(_tmp):
    assert jv._cap() == 2000
    (_tmp / "keys" / "cap.json").write_text("not json")
    assert jv._cap() == 2000


# ---- the providers (fakes; no network) ----

class _Block:
    def __init__(self, type, text=""):
        self.type, self.text = type, text


def _fake_sdk(monkeypatch, text=GOOD, stop="end_turn", blocks=None):
    seen = {}

    class Messages:
        def create(self, **kw):
            seen["kw"] = kw
            usage = types.SimpleNamespace(input_tokens=900, cache_read_input_tokens=4000, cache_creation_input_tokens=None,
                                          output_tokens=120)
            texts = [text] if isinstance(text, str) else text
            content = blocks or [_Block("thinking")] + [_Block("text", t) for t in texts]
            return types.SimpleNamespace(stop_reason=stop, content=content, usage=usage)

    class Anthropic:
        def __init__(self, **kw):
            seen["client"], seen["closed"] = kw, False
            self.messages = Messages()

        def __enter__(self):
            return self

        def __exit__(self, *a):
            seen["closed"] = True
            return False

    monkeypatch.setitem(sys.modules, "anthropic", types.SimpleNamespace(Anthropic=Anthropic))
    return seen


def test_a_utf16_key_file_reads_by_its_bom(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_bytes("sk-ant-SECRET\r\n".encode("utf-16"))   # PowerShell 5.1's `echo k > f`
    seen = _fake_sdk(monkeypatch)
    assert jv.speak(CARD)["provider"] == "claude" and seen["client"]["api_key"] == "sk-ant-SECRET"


@pytest.mark.parametrize("raw", [b"\xff\xfeA", b"\x80sk-ant-SECRET"])          # torn UTF-16; not UTF-8 and no BOM
def test_an_unreadable_key_file_is_a_named_fallback_never_a_raise(_tmp, monkeypatch, raw):
    (_tmp / "keys" / "anthropic.txt").write_bytes(raw)
    _fake_sdk(monkeypatch)
    for out in (jv.speak(CARD), jv.answer(CARD, "why?"), jv.on_change(CARD)):
        assert out == {"lines": ENGINE, "provider": "engine", "fell_back": True, "why": "key file unreadable"}
    assert "SECRET" not in json.dumps(_log(_tmp)) and jv._calls_today() == 0


def test_a_utf8_bom_key_file_reads_the_bare_key(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_bytes("﻿sk-ant-SECRET \r\n".encode("utf-8"))   # Notepad's UTF-8 with BOM
    seen = _fake_sdk(monkeypatch)
    assert jv.speak(CARD)["provider"] == "claude" and seen["client"]["api_key"] == "sk-ant-SECRET"


@pytest.mark.parametrize("card", [None, "TREND ▼", ["TREND ▼"], 7, {"ok": True, "why": 5}, {"ok": True, "why": {"a": 1}}])
def test_speak_never_raises_on_a_bad_card(card):
    out = jv.speak(card, provider=say(GOOD))
    assert set(out) == {"lines", "provider", "fell_back", "why"} and out["lines"] and all(isinstance(x, str) for x in out["lines"])


def test_any_error_is_a_fallback_named_by_its_class_only(monkeypatch):
    def boom(effort, web):
        raise ValueError("sk-ant-SECRET")

    monkeypatch.setattr(jv, "_pick", boom)
    out = jv.speak(CARD)
    assert out == {"lines": ENGINE, "provider": "engine", "fell_back": True, "why": "ValueError"}
    assert jv.answer(CARD, "q")["why"] == "ValueError" and jv.brief(LEVELS, [], [])["why"] == "ValueError"


def test_a_log_that_cannot_open_makes_no_call_the_budget_fails_closed(_tmp, monkeypatch):
    calls = []
    (_tmp / "jarvis" / f"voice_{jv._today()}.jsonl").mkdir(parents=True)   # the day's log is a folder: it cannot open
    out = jv.speak(CARD, provider=lambda s, u: calls.append(1) or GOOD)
    assert not calls and out["fell_back"] and out["lines"] == ENGINE and out["why"] == "log cannot open · log unwritable"


def test_an_unwritable_log_still_returns_the_lines(_tmp, monkeypatch):
    (_tmp / "a_file").write_text("x")
    monkeypatch.setattr(jv, "DIR", str(_tmp / "a_file"))          # makedirs on a file -> OSError
    monkeypatch.setattr(jv, "_calls_today", lambda: 0)            # past the budget's open, the write itself fails
    out = jv.speak(CARD, provider=say(GOOD))
    assert out == {"lines": [GOOD], "provider": "injected", "fell_back": False, "why": "log unwritable"}
    assert jv.speak(CARD)["why"] == "no key · log unwritable"


def test_cited_blocks_join_into_lines_and_each_web_item_starts_one(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    seen = _fake_sdk(monkeypatch, text=["[web] RBI policy at ", "10:00", " today", "[web] US CPI 18:00 IST\n", "PDH 23,155s"])
    out = jv.brief(LEVELS, [], [])
    assert out["lines"] == ["[web] RBI policy at 10:00 today", "[web] US CPI 18:00 IST", "PDH 23,155s"] and seen["closed"]


def test_claude_call_shape_and_key_handling(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("sk-ant-SECRET\n")
    seen = _fake_sdk(monkeypatch)
    out = jv.speak(CARD)
    assert out == {"lines": [GOOD], "provider": "claude", "fell_back": False, "why": None}
    kw = seen["kw"]
    assert seen["client"]["api_key"] == "sk-ant-SECRET" and seen["client"]["base_url"] == "https://api.anthropic.com"
    assert kw["model"] == "claude-opus-5-5" and kw["max_tokens"] == jv.MAX_TOKENS == 4000 and kw["output_config"] == {"effort": "low"}
    assert kw["system"][0]["cache_control"] == {"type": "ephemeral"} and "thinking" not in kw and "temperature" not in kw
    assert "tools" not in kw
    jv.answer(CARD, "what next?")
    assert seen["kw"]["output_config"] == {"effort": "medium"} and "what next?" in seen["kw"]["messages"][0]["content"]
    rows = _log(_tmp)
    assert rows[0]["in_tokens"] == 4900 and rows[0]["out_tokens"] == 120
    assert "SECRET" not in (_tmp / "jarvis" / f"voice_{jv._today()}.jsonl").read_text(encoding="utf-8")
    assert "SECRET" not in json.dumps(out)


def test_claude_refusal_falls_back(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    _fake_sdk(monkeypatch, stop="refusal")
    out = jv.speak(CARD)
    assert out["fell_back"] and out["why"] == "refused" and out["lines"] == ENGINE


def test_a_cut_off_reply_falls_back(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    _fake_sdk(monkeypatch, stop="max_tokens")
    assert jv.speak(CARD)["why"] == "max_tokens"


def test_an_unfinished_web_search_falls_back(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    _fake_sdk(monkeypatch, text=WEB, stop="pause_turn")
    out = jv.brief(LEVELS, [], [])
    assert out["fell_back"] and out["why"] == "pause_turn"


def test_no_sdk_is_a_named_fallback_not_an_error(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    monkeypatch.setitem(sys.modules, "anthropic", None)            # import anthropic -> ImportError
    out = jv.speak(CARD)
    assert out == {"lines": ENGINE, "provider": "engine", "fell_back": True, "why": "anthropic SDK not installed"}
    assert jv._calls_today() == 0


def test_gemini_via_urllib(_tmp, monkeypatch):
    (_tmp / "keys" / "gemini.txt").write_text("g-SECRET")
    seen = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"candidates": [{"content": {"parts": [{"text": GOOD}]}}],
                               "usageMetadata": {"promptTokenCount": 3000, "candidatesTokenCount": 40}}).encode()

    def urlopen(req, timeout=None):
        seen.update(url=req.full_url, key=req.get_header("X-goog-api-key"), body=json.loads(req.data))
        return Resp()

    monkeypatch.setattr(jv.urllib.request, "urlopen", urlopen)
    out = jv.speak(CARD)
    assert out == {"lines": [GOOD], "provider": "gemini", "fell_back": False, "why": None}
    assert seen["url"].endswith("/models/gemini-flash-latest:generateContent") and seen["key"] == "g-SECRET"
    assert list(seen["body"]) == ["contents"] and "TREND ▼" in seen["body"]["contents"][0]["parts"][0]["text"]
    (_tmp / "keys" / "gemini_model.txt").write_text("gemini-2.5-pro\n")
    jv.speak(CARD)
    assert "/models/gemini-2.5-pro:" in seen["url"]
    assert "SECRET" not in json.dumps(_log(_tmp)) and _log(_tmp)[0]["in_tokens"] == 3000


def test_any_openai_compatible_ai_via_ai_json(_tmp, monkeypatch):
    (_tmp / "keys" / "ai.json").write_text(json.dumps({"base_url": "https://x.example/v1/", "model": "qwen-3.5-4b",
                                                        "key": "o-SECRET"}))
    (_tmp / "keys" / "anthropic.txt").write_text("k")                # ai.json is her pick: it wins
    seen = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"choices": [{"message": {"content": GOOD}}],
                               "usage": {"prompt_tokens": 900, "completion_tokens": 30}}).encode()

    def urlopen(req, timeout=None):
        seen.update(url=req.full_url, auth=req.get_header("Authorization"), body=json.loads(req.data))
        return Resp()

    monkeypatch.setattr(jv.urllib.request, "urlopen", urlopen)
    out = jv.speak(CARD)
    assert out == {"lines": [GOOD], "provider": "ai", "fell_back": False, "why": None}
    assert seen["url"] == "https://x.example/v1/chat/completions" and seen["auth"] == "Bearer o-SECRET"
    assert seen["body"]["model"] == "qwen-3.5-4b" and [m["role"] for m in seen["body"]["messages"]] == ["system", "user"]
    assert "SECRET" not in json.dumps(_log(_tmp)) and _log(_tmp)[0]["in_tokens"] == 900
    (_tmp / "keys" / "ai.json").write_text("{not json")
    assert jv.speak(CARD) == {"lines": ENGINE, "provider": "engine", "fell_back": True, "why": "keys/ai.json unreadable"}


def test_anthropic_key_wins_over_gemini(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    (_tmp / "keys" / "gemini.txt").write_text("g")
    _fake_sdk(monkeypatch)
    assert jv.speak(CARD)["provider"] == "claude"


# ---- the pre-open brief ----

LEVELS = {"PDH": "23,155s", "PDL": "22,870s", "PDC": "23,010s"}
WEB = ("[web] RBI policy 10:00 today\n[web] US CPI 18:00 IST · Dow −180 overnight\n[web] NIFTY weekly expiry Tue 4 Nov\n"
       "PDH 23,155s · PDL 22,870s")


def test_the_brief_with_web_search(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    seen = _fake_sdk(monkeypatch, text=WEB)
    out = jv.brief(LEVELS, [{"t": "15:29", "word": "TREND ▼"}], ["note 08:50 RBI 10:00"])
    assert out["fell_back"] is False and len(out["lines"]) == 4
    assert seen["kw"]["tools"] == [{"type": "web_search_20260209", "name": "web_search", "max_uses": 3}]
    assert _log(_tmp)[-1]["kind"] == "brief"
    again = jv.brief(LEVELS, [], [])                                # once a day
    assert again["lines"] == out["lines"] and len(_log(_tmp)) == 1


def test_the_brief_is_fenced():
    out = jv.brief(LEVELS, [], [], provider=say("PDH 23,999s"))     # a made-up number off a [web] line
    assert out["fell_back"] and out["why"] == "fence: number not in the card"
    out = jv.brief(LEVELS, [], [], provider=say("[web] Dow −0.4%"))
    assert out["fell_back"] and out["why"] == "fence: rate sign"
    assert jv.brief(LEVELS, [], [], provider=say("\n".join(["[web] x"] * 7)))["fell_back"]
    assert jv.brief(LEVELS, [], [])["why"] == "no key"


def test_the_count_check_reads_any_case_and_never_a_level():
    assert jv.fence("with 1 · against 4", CARD) == "fence: count mismatch"
    assert jv.fence("With 4 · Against 1", CARD) is None
    assert jv.fence("price sits with 22,900s PE at 186L", CARD) is None
    assert jv.brief(LEVELS, [], [], provider=say("[web] RBI with 25 bps")) ["fell_back"] is False   # a web item: not the count


def test_the_rate_check_catches_percentage_points_and_the_arabic_sign():
    assert jv.fence("a 0.5 percentage point move", CARD) == "fence: rate sign"
    assert jv.fence("writers 4٪ down", CARD) == "fence: rate sign"


def test_the_brief_keeps_only_the_text_after_the_last_search_result(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    blocks = [_Block("text", "Let me search for 99 things."), _Block("server_tool_use"), _Block("web_search_tool_result"),
              _Block("text", "Searching again."), _Block("server_tool_use"), _Block("web_search_tool_result"),
              _Block("text", "[web] RBI policy 10:00 today")]
    _fake_sdk(monkeypatch, blocks=blocks)
    assert jv.brief(LEVELS, [], [])["lines"] == ["[web] RBI policy 10:00 today"]


# ---- the server's hook (Phase B) ----

import jarvis_log                                                    # noqa: E402

DAY = "2026-11-02"
TODAY = jv._today()
FRAME = {"ok": True, "day": DAY, "idx": "NIFTY", "asof": "10:41:30", "live": True, "mins": ["10:41"],
         "fut": [23010.5], "spot": [22967.3],
         "call": {"at": "10:41", "word": "TREND ▼", "state": "HOLD", "lean": -1, "since": "09:56", "leg": "leg ▼ TREND 103 pts",
                  "why": ["writers ±7 DOWN", "wall ahead 22,900s PE 186L BUILDING"], "wrong_line": "PALAT? if back past 22,938f"}}


def _at(t, **call):
    return dict(FRAME, mins=[t], call=dict(FRAME["call"], at=t, **call))


def test_changed_is_a_word_move_never_a_pass_or_a_restart():
    jarvis_log.write(DAY, "NIFTY", {"t": "10:40", "word": "TREND ▼"})
    jarvis_log.write(DAY, "NIFTY", {"t": "10:41", "word": "TREND ▼"})
    assert jv.changed(DAY, "NIFTY", "TREND ▼") is False            # a restart: the log's row before says the same word
    assert jv.changed(DAY, "NIFTY", "TREND ▼") is False            # the next pass
    assert jv.changed(DAY, "NIFTY", "PALAT? ▼") is True
    assert jv.changed(DAY, "NIFTY", None) is False
    assert jv.changed("2026-11-03", "SENSEX", "OPENING") is True   # a day's first word


def test_later_runs_on_a_daemon_thread_and_the_newest_call_wins():
    import threading
    store, go = {}, threading.Event()
    slow = REAL_LATER(store, "k", lambda: go.wait(5) and {"lines": ["old"]})
    REAL_LATER(store, "k", lambda: {"lines": ["new"]}).join(5)
    go.set()
    slow.join(5)
    assert store["k"]["lines"] == ["new"] and slow.daemon
    assert store["k"]["day"] == jv._today() and len(store["k"]["at"]) == 5            # stamped when it spoke
    REAL_LATER(store, "x", lambda: 1 / 0).join(5)
    assert {k: store["x"][k] for k in ("lines", "provider", "fell_back", "why")} == \
        {"lines": [], "provider": "engine", "fell_back": True, "why": "ZeroDivisionError"}


def test_preopen_once_on_a_weekday_between_9_and_915(monkeypatch):
    from datetime import datetime
    from chain_live import IST
    jarvis_log.write("2026-10-30", "NIFTY", {"t": "15:29", "word": "TREND ▼", "fut": 23010.5})
    jarvis_log.write("2026-10-30", "NIFTY", {"t": "15:30", "word": "HOLD ▼", "fut": 23011.0})
    jarvis_log.write("2026-10-30", "SENSEX", {"t": "15:30", "word": "TREND ▲"})
    seen, asked, store = {}, [], {}
    monkeypatch.setattr(jv, "later", REAL_LATER)
    monkeypatch.setattr(jv, "brief", lambda levels, rows, notes: seen.update(levels=levels, rows=rows, notes=notes) or {"b": 1})
    card = lambda: asked.append(1) or {"ok": True, "where": {"stop": "23,136f (zone)"}, "walls": None, "lines": None}  # noqa
    notes = lambda: ["note 08:50 RBI 10:00"]                       # noqa: E731
    mon = lambda h, m: datetime(2026, 11, 2, h, m, tzinfo=IST)      # noqa: E731
    assert jv.preopen(store, card, notes, mon(8, 59)) is None and jv.preopen(store, card, notes, mon(9, 15)) is None
    assert jv.preopen(store, card, notes, datetime(2026, 11, 1, 9, 5, tzinfo=IST)) is None and not asked   # a Sunday
    t = jv.preopen(store, card, notes, mon(9, 5))                   # on its own thread: the loop never waits on it
    t.join(5)
    assert t.daemon and store["brief"]["b"] == 1 and jv.preopen(store, card, notes, mon(9, 6)) is None   # once a day
    assert seen["levels"] == {"where": {"stop": "23,136f (zone)"}, "walls": None, "lines": None}
    assert [(r["idx"], r["word"]) for r in seen["rows"]] == [("NIFTY", "HOLD ▼"), ("SENSEX", "TREND ▲")]
    assert seen["notes"] == ["note 08:50 RBI 10:00"] and asked == [1]


@pytest.fixture
def srv(monkeypatch):
    import time
    import server
    monkeypatch.setattr(jv, "later", lambda store, key, fn, **kw: REAL_LATER(store, key, fn, **kw).join(5))   # the real thread, joined
    for k, v in (("_JVOICE", {}), ("_LAST_LOGGED", {}), ("_JCMD", {})):
        monkeypatch.setattr(server, k, v)
    monkeypatch.setattr(server, "_JARVIS", {"NIFTY": (None, time.time(), FRAME)})
    from datetime import datetime
    from chain_live import IST
    monkeypatch.setattr(server, "_ist", lambda now=None: datetime(2026, 11, 2, 10, 42, 30, tzinfo=IST))   # FRAME's day: the
    return server                                                   # card serves no other day's frame as live (final review I1)


def test_the_hook_narrates_a_word_change_with_the_frames_why(srv):
    srv._jarvis_log(FRAME)
    v = srv._JVOICE["NIFTY"]
    assert v["lines"] == FRAME["call"]["why"] and v["why"] == "no key"        # the engine's own lines, from call.why
    assert srv._jarvis_card("NIFTY")["voice"] == v
    srv._JVOICE.clear()
    srv._jarvis_log(_at("10:42"))                                   # the same word a minute on: no call
    assert srv._JVOICE == {}
    srv._jarvis_log(_at("10:43", word="PALAT? ▼"))
    assert srv._JVOICE["NIFTY"]["fell_back"] is True
    assert srv._VOICE is not srv._JVOICE                            # the trade ladder's memory is not the card's voice


def test_ask_answers_on_the_card_and_telegram_waits_for_it(srv):
    r = srv._jarvis_cmd("NIFTY", "ask is the floor holding", "page")
    assert r["kind"] == "ask" and r["reply"] == jv.THINKING and r["lines"] == []
    v = srv._JVOICE["NIFTY"]
    assert v["q"] == "is the floor holding" and v["lines"] == FRAME["call"]["why"]
    t = srv._jarvis_cmd("NIFTY", "ask why", "telegram")
    assert t["reply"] == "voice fell back — no key" and t["lines"] == FRAME["call"]["why"]
    srv._JARVIS.clear()
    assert srv._jarvis_cmd("NIFTY", "ask anything", "page")["ok"] is False      # no frame: jarvis_cmd says why, no call


class _Resp:
    def __init__(self, doc):
        self.b = json.dumps(doc, ensure_ascii=False).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.b




def _cli():
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
    import jarvis_cli
    return jarvis_cli


def test_the_terminal_ask_waits_for_a_slow_answer(monkeypatch):
    jarvis_cli = _cli()
    cards = []                                                      # the card's voice, look by look

    def fake(req, timeout=None):
        if req.full_url.endswith("/api/jarvis/cmd"):
            return _Resp({"ok": True, "kind": "ask", "reply": jv.THINKING, "lines": []})
        return _Resp({"ok": True, "voice": cards.pop(0) if len(cards) > 1 else cards[0]})

    monkeypatch.setattr(jarvis_cli.urllib.request, "urlopen", fake)
    s = jarvis_cli.Session("http://127.0.0.1:8765", "NIFTY")
    waits = []
    s.sleep = waits.append
    old = {"lines": ["an older narration"], "fell_back": False, "q": None}
    ans = {"lines": ["A1", "A2"], "provider": "claude", "fell_back": False, "why": None, "q": "is the floor holding"}
    cards[:] = [None, old, old, old, ans]                           # four looks without her answer, the fifth has it
    assert s.handle("ask is the floor holding") == "\n".join([jv.THINKING, "A1", "A2"])
    assert waits == [jarvis_cli.ASK_POLL_S] * 5
    waits.clear()
    cards[:] = [old]                                                # never answers: the wait ends at 2 x the model's call
    assert s.handle("ask is the floor holding").endswith(
        "the voice has not answered in 60 s — `now` shows the card's voice when it does")
    assert sum(waits) >= jarvis_cli.ASK_WAIT_MAX_S and len(waits) == 40
    cards[:] = [dict(ans, fell_back=True, why="no key")]
    assert s.handle("ask is the floor holding").endswith("A2\nvoice fell back — no key")
    import jarvis_cmd
    s.voice = lambda q, asked=None: [q]                             # the question the terminal waits for == the server's q
    for t in ("ask is the floor holding", "ask  is   the floor holding?", "ASK Why now"):
        assert s.handle(t).splitlines()[-1] == jarvis_cmd.parse(t)["text"]


def test_now_renders_the_voice_and_the_days_brief():
    jarvis_cli = _cli()
    base = {"idx": "NIFTY", "day": TODAY, "at": "10:42", "word": "TREND ▼"}
    out = jarvis_cli.render_card(dict(base, voice={"lines": ["TREND ▼ since 09:56 · WITH 4", "wrong past 22,938f"],
                                                    "fell_back": False}, brief={"lines": ["[web] RBI 10:00", "PDH 23,155s"],
                                                                                "at": "09:05"})).splitlines()
    i = out.index("VOICE     TREND ▼ since 09:56")
    assert out[i + 1:i + 3] == ["          WITH 4", "          wrong past 22,938f"]
    i = out.index("BRIEF     at 09:05")
    assert out[i + 1:i + 3] == ["          [web] RBI 10:00", "          PDH 23,155s"]
    out = jarvis_cli.render_card(dict(base, voice={"lines": ["x"], "fell_back": True, "why": "no key"}))
    assert "VOICE     fell back — no key" in out.splitlines() and "BRIEF" not in out
    assert "voice" not in jarvis_cli.render_card(base).split("NOT IN CARD")[-1]      # optional: never named absent


# ---- Phase B fixes: the brief's timeout and line, the card's brief, the restore, Telegram ----

def test_the_brief_has_its_own_longer_timeout_and_says_why_it_fell_back(_tmp, monkeypatch):
    (_tmp / "keys" / "anthropic.txt").write_text("k")
    seen = _fake_sdk(monkeypatch, text=WEB)
    jv.brief(LEVELS, [], [])
    assert seen["client"]["timeout"] == jv.BRIEF_TIMEOUT_S == 90
    jv.speak(CARD)
    assert seen["client"]["timeout"] == jv.TIMEOUT_S == 60
    (_tmp / "keys" / "anthropic.txt").unlink()
    monkeypatch.setattr(jv, "_today", lambda: "2026-11-03")       # a fresh day: today's brief is not reused
    assert jv.brief(LEVELS, [], [])["lines"] == ["pre-open brief: could not check — no key"]


def test_the_card_restores_the_days_voice_and_brief_after_a_restart(_tmp):
    jv.on_change(CARD, provider=say(GOOD))
    jv.answer(CARD, "is the floor holding", provider=say("wall ahead 22,900s PE 186L BUILDING"))
    jv.on_change(dict(CARD, idx="SENSEX"))                          # no key: SENSEX's newest is a fallback row
    jv.brief(LEVELS, [], [], provider=say(WEB))
    store = {}                                                      # a restart: memory is empty
    v, b = jv.for_card(store, "NIFTY")
    assert v["lines"] == ["wall ahead 22,900s PE 186L BUILDING"] and v["q"] == "is the floor holding" and v["day"] == TODAY
    assert b == {"lines": WEB.splitlines(), "at": b["at"]} and len(b["at"]) == 5
    assert jv.for_card(store, "SENSEX")[0]["fell_back"] is True and jv.for_card(store, "BANKNIFTY")[0] is None
    store["NIFTY"] = {"lines": ["newer, in memory"], "day": TODAY}
    assert jv.for_card(store, "NIFTY")[0]["lines"] == ["newer, in memory"]           # memory wins after the restore
    assert jv.for_card({}, "NIFTY", day="2026-10-30") == (None, None)               # another day: nothing invented


def test_the_brief_stays_on_the_card_all_day_beside_the_narration(srv, monkeypatch):
    from datetime import datetime
    from chain_live import IST
    monkeypatch.setattr(jv, "brief", lambda levels, rows, notes: {"lines": ["[web] RBI 10:00"], "provider": "injected",
                                                                   "fell_back": False, "why": None})
    jv.preopen(srv._JVOICE, lambda: srv._jarvis_card("NIFTY"), lambda: [], datetime(2026, 11, 2, 9, 5, tzinfo=IST))
    c = srv._jarvis_card("NIFTY")
    assert c["brief"]["lines"] == ["[web] RBI 10:00"] and c["voice"] is None          # the brief is not NIFTY's voice
    srv._jarvis_log(FRAME)                                          # the first change narrates; the brief stays
    c = srv._jarvis_card("NIFTY")
    assert c["voice"]["lines"] == FRAME["call"]["why"] and c["brief"]["lines"] == ["[web] RBI 10:00"]
    sent = {}
    monkeypatch.setattr(jv, "_run", lambda kind, idx, src, *a, **k: sent.update(src=src) or
                        {"lines": ["x"], "provider": "engine", "fell_back": True, "why": "no key"})
    jv.speak(dict(c, why=["w"]))
    assert "brief" not in sent["src"] and "voice" not in sent["src"]   # the web's numbers never feed the narration


def test_telegram_ask_survives_a_broken_card_and_keeps_its_q(srv, monkeypatch):
    def boom(idx):
        raise RuntimeError("card")

    monkeypatch.setattr(srv, "_jarvis_card", boom)
    t = srv._jarvis_cmd("NIFTY", "ask why", "telegram")
    assert t["reply"] == "voice fell back — no card" and t["lines"] == ["could not check — the card failed (RuntimeError)"]
    assert srv._JVOICE["NIFTY"]["q"] == "why"


# ---- Phase B fix 2: (q, asked), the card never failed by the voice, the brief's own time ----

def test_a_repeated_question_waits_for_its_own_answer(monkeypatch):
    jarvis_cli = _cli()
    q = "is the floor holding"
    before = {"lines": ["the 10:40 answer"], "fell_back": False, "q": q, "asked": "10:40:00", "at": "10:40"}
    new = {"lines": ["the 10:42 answer"], "fell_back": False, "q": q, "asked": "10:42:01", "at": "10:42"}
    looks = [before, before, new]                                    # the card holds the same words' older answer first

    def fake(req, timeout=None):
        if req.full_url.endswith("/api/jarvis/cmd"):
            return _Resp({"ok": True, "kind": "ask", "reply": jv.THINKING, "lines": [], "asked": "10:42:01"})
        return _Resp({"ok": True, "voice": looks.pop(0) if len(looks) > 1 else looks[0]})

    monkeypatch.setattr(jarvis_cli.urllib.request, "urlopen", fake)
    s = jarvis_cli.Session("http://127.0.0.1:8765", "NIFTY")
    waits = []
    s.sleep = waits.append
    assert s.handle("ask " + q) == "\n".join([jv.THINKING, "the 10:42 answer"]) and len(waits) == 3


def test_the_terminal_stops_waiting_on_a_card_that_cannot_build(monkeypatch):
    jarvis_cli = _cli()

    def fake(req, timeout=None):
        if req.full_url.endswith("/api/jarvis/cmd"):
            return _Resp({"ok": True, "kind": "ask", "reply": jv.THINKING, "lines": [], "asked": "10:42:01"})
        return _Resp({"ok": False, "why": "could not check — no frame built yet"})

    monkeypatch.setattr(jarvis_cli.urllib.request, "urlopen", fake)
    s = jarvis_cli.Session("http://127.0.0.1:8765", "NIFTY")
    waits = []
    s.sleep = waits.append
    assert s.handle("ask why").endswith("could not check — no frame built yet") and len(waits) == 1


def test_the_voice_block_says_when_it_spoke():
    out = _cli().render_card({"idx": "NIFTY", "word": "TREND ▼", "voice": {"lines": ["TREND ▼ since 09:56 · WITH 4"],
                                                                         "fell_back": False, "at": "10:43"}}).splitlines()
    i = out.index("VOICE     at 10:43")
    assert out[i + 1:i + 3] == ["          TREND ▼ since 09:56", "          WITH 4"]


def test_each_ask_carries_its_asked_time_on_the_reply_and_the_answer(srv, monkeypatch):
    from datetime import datetime
    from chain_live import IST
    monkeypatch.setattr(srv, "_ist", lambda now=None: datetime(2026, 11, 2, 10, 42, 1, tzinfo=IST))
    r = srv._jarvis_cmd("NIFTY", "ask is the floor holding", "page")
    assert r["asked"] == "10:42:01" and srv._JVOICE["NIFTY"]["asked"] == "10:42:01"
    t = srv._jarvis_cmd("NIFTY", "ask why", "telegram")
    assert t["asked"] == "10:42:01" and srv._JVOICE["NIFTY"]["q"] == "why"


def test_a_torn_voice_log_never_fails_the_card(srv, monkeypatch):
    jv.on_change(CARD, provider=say(GOOD))
    with open(jv._path(), "ab") as f:
        f.write(b'\x80\x81 torn {"kind":\n')
    c = srv._jarvis_card("NIFTY")                                    # restored from the good row, the torn one skipped
    assert c["ok"] and c["voice"]["lines"] == [GOOD]

    def boom(store, idx, day=None):
        raise RuntimeError("voice")

    monkeypatch.setattr(jv, "for_card", boom)
    c = srv._jarvis_card("NIFTY")
    assert c["ok"] and c["voice"] is None and c["brief"] is None and c["word"] == FRAME["call"]["word"]


def test_a_brief_re_served_after_a_restart_keeps_the_time_it_was_said(monkeypatch):
    from datetime import datetime
    from chain_live import IST
    jv._write({"at": 0, "t": "09:01:30", "idx": None, "kind": "brief", "provider": "claude", "in_tokens": 1,
               "out_tokens": 1, "lines": ["[web] RBI 10:00"], "fell_back": False, "why": None, "q": None})
    monkeypatch.setattr(jv, "later", REAL_LATER)
    store = {}
    jv.preopen(store, lambda: {"ok": False}, lambda: [], datetime(2026, 11, 2, 9, 10, tzinfo=IST)).join(5)
    assert store["brief"]["lines"] == ["[web] RBI 10:00"] and store["brief"]["at"] == "09:01"
    assert jv.for_card(store, "NIFTY")[1] == {"lines": ["[web] RBI 10:00"], "at": "09:01"}


def test_in_trade_the_voice_starts_with_the_plan_and_never_cuts():
    """FABLE-AI-REASONER-2026-11-15 A: in IN TRADE line 1 is the plan's line, and nothing may read as a cut (16 Nov)."""
    card = {"ok": True, "exec": {"ok": True, "state": "IN TRADE",
                                 "line": "HOLD BUY 24,888f · EXITS HIT 0 of 4 · wrong only at 24,843f · GRADE B 3 lots"}}
    assert jv.fence("HOLD BUY 24,888f · EXITS HIT 0 of 4\nthe stop 24,843f is not hit", card) is None
    assert jv.fence("HOLD BUY 24,888f\nbook some here", card) == "fence: in a trade nothing may read as a cut"
    assert jv.fence("Writers adding", card) == "fence: in a trade line 1 begins with the plan's line"
    assert jv.fence("Writers adding", card, question="what are writers doing") is None     # her question: answered freely
    assert jv.engine_lines(card) == [card["exec"]["line"]]


def test_the_plan_is_spoken_even_when_the_card_has_a_why():
    """A384 (16 Nov): the live card always carries `why`, so with no model key the plan's line was never spoken."""
    card = {"ok": True, "why": ["writers adding", "leg ▲"],
            "exec": {"ok": True, "state": "IN TRADE", "line": "HOLD BUY 25,290f · wrong only at 25,234f"}}
    assert jv.engine_lines(card)[0] == card["exec"]["line"]
    assert jv.engine_lines(dict(card, exec={"ok": False}))[:2] == ["writers adding", "leg ▲"]   # no plan: the why, as before


# ---- A445: the analyst answers her asks from her own prompt, with the day's conversation ----

def test_the_analyst_answers_with_her_prompt_the_days_conversation_and_its_own_fence(_tmp, monkeypatch):
    p = _tmp / "analyst.md"
    p.write_text("# head\n\n---\n\nYou are the market reader. Read like her.\n\n---\n", encoding="utf-8")
    monkeypatch.setattr(jv, "ANALYST", str(p))
    seen = {}

    def model(system, user):
        seen["system"], seen["user"] = system, user
        return ("Read: trend down, since 09:56\nStory: writers lean down; WITH 4 · AGAINST 1\nPieces: fut OI fresh shorts\n"
                "Expectation: a bounce to 22,938f is still the down read\nWhat flips it: back past 22,938f\n"
                "Signal: the BUY is a skip, every piece is against it")
    r = jv.answer(CARD, "is this bounce a buy?", provider=model)
    assert not r["fell_back"] and len(r["lines"]) == 6                # 6 lines: past the old 3, inside ASK_LINES
    assert seen["system"].startswith("You are the market reader.") and "THE FENCE" in seen["system"]
    assert "EARLIER TODAY\nnothing yet" in seen["user"] and "HER QUESTION: is this bounce a buy?" in seen["user"]
    jv.answer(CARD, "and now?", provider=model)                       # the second ask carries the first
    assert "SHE: is this bounce a buy?" in seen["user"] and "YOU: Read: trend down" in seen["user"]
    assert jv.answer(CARD, "and now?", provider=say("buy now at 22,938f"))["why"] == "fence: order word"
    assert jv.answer(CARD, "and now?", provider=say("trend down · 22,751f"))["why"] == "fence: number not in the card"


def test_the_key_is_set_from_the_page_and_never_shown_back(_tmp):
    assert jv.key_status()["active"] == "engine"
    s = jv.set_key("gemini", "AIza-test-key-0123456789abcdef", "gemini-2.5-pro")
    assert s["active"] == "gemini" and s["gemini_model"] == "gemini-2.5-pro"
    assert "AIza" not in json.dumps(s)                                 # the status never carries the key
    assert jv._read("gemini.txt") == "AIza-test-key-0123456789abcdef"
    assert not jv.set_key("gemini", "has a space in it 0123456789")["ok"]
    assert not jv.set_key("openai", "x" * 30)["ok"]
    assert jv.set_key("claude", "sk-ant-test-0123456789abcdef")["active"] == "claude"   # Claude's key wins (the _pick order)
    assert jv.set_key("claude", "")["active"] == "gemini"              # removed: back to Gemini


def test_tts_asks_gemini_speech_for_her_voice_and_returns_the_wav(_tmp, monkeypatch):
    import base64
    import io
    with pytest.raises(jv._Fallback, match="no Gemini key"):
        jv.tts("hello")
    jv.set_key("gemini", "AIza-test-key-0123456789abcdef")
    sent = {}

    def fake(req, timeout=None):
        sent["url"], sent["body"], sent["key"] = req.full_url, json.loads(req.data), req.get_header("X-goog-api-key")
        return io.BytesIO(json.dumps({"steps": [{"type": "model_output", "content": [
            {"type": "audio", "data": base64.b64encode(b"RIFFwav").decode()}]}]}).encode())
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    assert jv.tts("Trend down since 12:18", "Iapetus") == b"RIFFwav"
    assert sent["url"] == jv.TTS_URL and sent["key"] == "AIza-test-key-0123456789abcdef"
    assert sent["body"]["generation_config"]["speech_config"][0]["voice"] == "Iapetus"
    assert jv.tts("x", "NotAVoice") and sent["body"]["generation_config"]["speech_config"][0]["voice"] == "Charon"
    monkeypatch.setattr(jv.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("AIza leaked?")))
    with pytest.raises(jv._Fallback) as e:
        jv.tts("hello")
    assert "AIza" not in str(e.value) and "OSError" in str(e.value)


def test_an_ask_with_her_screen_sends_the_snapshot_and_chart_numbers_stand_only_on_chart_lines(_tmp, monkeypatch):
    import io
    p = _tmp / "analyst.md"
    p.write_text("x\n---\nYou are the market reader.\n---\n", encoding="utf-8")
    monkeypatch.setattr(jv, "ANALYST", str(p))
    seen = {}

    def model(system, user):
        seen["user"] = user
        return "[chart] last candle closed 22,751 under the drawn line\nRead: trend down since 09:56"
    r = jv.answer(CARD, "what do you see?", provider=model, image="QUJD" * 40)
    assert not r["fell_back"] and seen["user"]["image"] == "QUJD" * 40 and "HER SCREEN" in seen["user"]["text"]
    bad = jv.answer(CARD, "what do you see?", provider=say("price 22,751f under the line"), image="QUJD" * 40)
    assert bad["fell_back"] and bad["why"].startswith("fence:")     # a screen number off a [chart] line is still fenced
    assert jv.answer(CARD, "and?", provider=say("[chart] 22,777"))["why"] == "fence: number not in the card"   # no screen: no [chart]
    jv.set_key("gemini", "AIza-test-key-0123456789abcdef")         # Gemini gets the jpeg as inline_data
    sent = {}

    def fake(req, timeout=None):
        sent["body"] = json.loads(req.data)
        return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": "Read: trend down since 09:56"}]}}]}).encode())
    monkeypatch.setattr(jv.urllib.request, "urlopen", fake)
    assert not jv.answer(CARD, "what do you see?", image="QUJD" * 40)["fell_back"]
    assert sent["body"]["contents"][0]["parts"][1] == {"inline_data": {"mime_type": "image/jpeg", "data": "QUJD" * 40}}


def test_a_rate_limit_says_so_plainly_and_rests_his_own_talk_not_her_asks(_tmp, monkeypatch):
    import urllib.error
    monkeypatch.setattr(jv, "_REST", {"until": 0.0})

    def limited(system, user):
        raise urllib.error.HTTPError("u", 429, "Too Many Requests", {}, None)
    r = jv.answer(CARD, "is the floor holding?", provider=limited)
    assert r["fell_back"] and "rate limit reached (429)" in r["why"]
    assert jv.on_change(CARD, provider=say(GOOD))["why"].startswith("resting")      # his narration rests
    assert not jv.answer(CARD, "and now?", provider=say(GOOD))["fell_back"]          # her ask still goes through


def test_a_busy_gemini_tries_the_backup_models_and_her_limit_does_not(_tmp, monkeypatch):
    import io
    import urllib.error
    monkeypatch.setattr(jv.time, "sleep", lambda s: None)
    jv.set_key("gemini", "AIza-test-key-0123456789abcdef")
    tried = []

    def busy_then_ok(req, timeout=None):
        tried.append(req.full_url.split("/models/")[1].split(":")[0])
        if len(tried) < 3:
            raise urllib.error.HTTPError(req.full_url, 503, "busy", {}, None)
        return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": [{"text": GOOD}]}}]}).encode())
    monkeypatch.setattr(jv.urllib.request, "urlopen", busy_then_ok)
    assert not jv.on_change(CARD)["fell_back"]
    assert tried == ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
    tried.clear()

    def limit(req, timeout=None):
        tried.append(1)
        raise urllib.error.HTTPError(req.full_url, 429, "limit", {}, None)
    monkeypatch.setattr(jv.urllib.request, "urlopen", limit)
    monkeypatch.setattr(jv, "_REST", {"until": 0.0})
    assert "429" in jv.answer(CARD, "and now?")["why"] and tried == [1]       # her limit: no hammering other models


def test_the_fence_lets_order_flow_through_but_not_an_order():
    for t in ("the order flow shows sellers", "order book is thin"):
        assert not jv.ASK_ORDER.search(t) and not jv.AGENT_ORDER.search(t)
    for t in ("place an order", "buy now", "send the order"):
        assert jv.ASK_ORDER.search(t) and jv.AGENT_ORDER.search(t)


def test_flow_in_lots_is_not_a_position_size():
    assert not jv.ASK_ORDER.search("sellers pushed -1,310 lots, price followed")
    assert jv.ASK_ORDER.search("take 5 lots here")
    for t in ("despite a delta of -99 lots", "price rose while delta was −35 lots", "buyers lifted +44 lots"):   # A497: the day's own small deltas
        assert not jv.ASK_ORDER.search(t) and not jv.AGENT_ORDER.search(t), t
    for t in ("take 5 lots here", "2-3 lots is enough", "add 10 lots"):       # a size, and a range of sizes, are still refused
        assert jv.ASK_ORDER.search(t) and jv.AGENT_ORDER.search(t), t


def test_a_reply_of_labels_only_is_empty():
    """A480: 20 Nov 14:00 the phone sent 'Day: / Memory: / Now: / Read: / Confirm: / Cancel:' x4 and it reached her."""
    import jarvis_voice
    assert jarvis_voice.fence("Day: / Memory: / Now: / Read: / Confirm: / Cancel:\nDay:\nNow:", {"ok": True}) == "fence: empty reply"
    assert jarvis_voice.fence("Read: wait", {"ok": True}) is None


# ---- A491: the phone writes words, code prints the numbers ----

WORDS = "NOT YET. Sellers pushed but the move was absorbed.\nPut writers are still defending the up move."


def _ask_run(reply, **kw):
    return jv._run("ask", "NIFTY", CARD, "is the up move ending?", "QUESTION: is the up move ending?", ENGINE, "medium",
                   say(reply), 3, system="S", allow="", **kw)


def test_without_no_digits_a_card_number_still_passes(_tmp):
    out = _ask_run("NOT YET. Wrong if back past 22,938f.")
    assert not out["fell_back"] and out["lines"] == ["NOT YET. Wrong if back past 22,938f."]


def test_no_digits_rejects_a_reply_that_writes_a_number(_tmp):
    out = _ask_run("NOT YET. Wrong if back past 22,938f.", no_digits=True)       # a number the old fence allows
    assert out["fell_back"] and out["why"] == "fence: the phone wrote a number"
    assert out["lines"] == ENGINE


def test_tail_follows_a_reply_that_passed_and_is_logged(_tmp):
    out = _ask_run(WORDS, no_digits=True, tail=["PRICE  25,379f", "TOOL'S READ  PAUSE"])
    assert not out["fell_back"]
    assert out["lines"] == WORDS.splitlines() + ["PRICE  25,379f", "TOOL'S READ  PAUSE"]
    assert _log(_tmp)[-1]["lines"] == out["lines"]


def test_tail_is_not_shown_on_a_fallback(_tmp):
    out = _ask_run("one\ntwo\nthree\nfour", no_digits=True, tail=["PRICE  25,379f"])     # 4 lines: the old fence rejects
    assert out["fell_back"] and out["lines"] == ENGINE



SHEET = {"ok": True,
         "pieces": {"price": {"state": "25,379f · between VWAP and u2 (+1.0σ)", "vwap": "VWAP 25,291f rising"},
                    "flow": {"state": "sellers pushed -1,317 lots in 15 min · price -8 · price did NOT follow (absorbed)"}},
         "read": ["The move is the up-leg from 09:30 (324 pts).",
                  "VERDICT: PAUSE, not a turn: absorbed, but the writers still defend the up-leg."]}
MEM = "STORY SINCE 09:15 (one line per leg)\nNOW\nREAD     The move is the up-leg. VERDICT: PAUSE, not a turn."
TAIL = ["PRICE  25,379f · between VWAP and u2 (+1.0σ) · VWAP 25,291f rising",
        "FLOW   sellers pushed -1,317 lots in 15 min · price -8 · price did NOT follow (absorbed)",
        "TOOL'S READ  PAUSE, not a turn: absorbed, but the writers still defend the up-leg."]


def _phone_fakes(monkeypatch, reply, sheet=SHEET):
    """A phone profile with no network: _pick hands back a fake model; the day memory and the sheet are fixtures."""
    import daybook
    seen = {}

    def fn(system, user):
        seen["system"], seen["user"] = system, user
        return reply
    fn.prof = {"phone": True, "capped": False}
    monkeypatch.setattr(jv, "_pick", lambda effort, web, chat=False: ("my phone", fn))
    monkeypatch.setattr(jv, "_backups", lambda active, effort, web, chat: [])
    monkeypatch.setattr(jv, "_active", lambda: {"name": "my phone", "model": "gemma-4-E4B-it.litertlm", "phone": True,
                                                "vision": True})
    monkeypatch.setattr(daybook, "memory", lambda fr, upto=None: MEM)
    monkeypatch.setattr(daybook, "sheet", lambda fr, upto=None: sheet)
    return seen


def test_phone_words_reply_is_followed_by_codes_three_lines(_tmp, monkeypatch):
    seen = _phone_fakes(monkeypatch, WORDS)
    out = jv._phone(CARD, "is the up move ending?", {"frame": {}}, "ask", ENGINE)
    assert seen["system"] is jv.PHONE_WORDS_SYSTEM
    assert seen["user"] == "QUESTION: is the up move ending?\n\n" + MEM + jv.PHONE_STILL      # a PAUSE: code says the writers still defend
    assert not out["fell_back"]
    assert out["lines"] == WORDS.splitlines() + TAIL


def test_phone_reply_with_a_digit_is_dropped_for_the_engines_lines(_tmp, monkeypatch):
    _phone_fakes(monkeypatch, "NOT YET. Wrong if back past 22,938f.")
    out = jv._phone(CARD, "is the up move ending?", {"frame": {}}, "ask", ENGINE)
    assert out["fell_back"] and out["why"] == "fence: the phone wrote a number" and out["lines"] == ENGINE


def test_phone_tail_says_what_the_sheet_lacks():
    assert jv._phone_tail({"ok": True, "pieces": {"price": SHEET["pieces"]["price"]}, "read": []}) == [
        TAIL[0], "FLOW   not on the sheet for this minute", "TOOL'S READ  not on the sheet for this minute"]
    assert jv._phone_tail({"ok": False, "why": "no frame"}) == [
        "PRICE  not on the sheet for this minute", "FLOW   not on the sheet for this minute",
        "TOOL'S READ  not on the sheet for this minute"]


def test_phone_screenshot_branch_keeps_the_six_label_prompt_and_no_tail(_tmp, monkeypatch):
    import daybook
    seen = _phone_fakes(monkeypatch, "Read: wait")
    monkeypatch.setattr(daybook, "sheet_lines", lambda sh: ["READING SHEET", "PRICE x", "READ y"])
    out = jv._phone(CARD, "is the up move ending?", {"frame": {}}, "ask", ENGINE, image="aGVsbG8=")
    assert seen["system"] is jv.MEMORY_SYSTEM
    assert out["lines"] == ["Read: wait"]


def test_phone_in_between_verdict_gets_the_opening_words_from_code(_tmp, monkeypatch):
    sheet = dict(SHEET, read=["The move is the up-leg.",
                              "VERDICT: First sign against the up-leg (defending writers stopped) — not a turn yet."])
    seen = _phone_fakes(monkeypatch, "NOT YET A TURN. Writers stopped defending the up move.", sheet)
    out = jv._phone(CARD, "is the up move ending?", {"frame": {}}, "ask", ENGINE)
    assert seen["user"] == "QUESTION: is the up move ending?\n\n" + MEM + "\n\nBegin your answer with the words NOT YET A TURN."
    assert not out["fell_back"] and out["lines"][0] == "NOT YET A TURN. Writers stopped defending the up move."
    assert jv._phone_hint(SHEET) == jv.PHONE_STILL                              # a PAUSE: the writers still defend
    assert jv._phone_hint({"read": ["VERDICT: The down-leg is real: pushing, following, writers defending."]}) == jv.PHONE_STILL
    assert jv._phone_hint({"read": ["VERDICT: Mixed: the pieces do not line up — wait."]}) == jv.PHONE_UNCLEAR
    assert jv._phone_hint({"read": ["VERDICT: some verdict the code does not know"]}) == "" and jv._phone_hint({}) == ""


# ---- A502 THE DAY READ: code reads the day, the model only words it -------------------------------------------------

DR_LINES = ["NIFTY 2026-11-23 up to 12:55 · open 25,985f · now 25,484f", "CHAPTERS",
            "09:15–09:33 · MOVE DOWN · 25,985f → 25,629f (-356)", "READ", "WHAT WOULD CHANGE IT  1 of 3 happened"]


def test_the_day_read_words_are_only_for_a_day_question():
    for q in ("day read", "the whole day please", "story board from the open", "storyboard", "dayread till now", "read the day"):
        assert jv.DAYREAD_RX.search(q), q
    for q in ("what's the story", "is the up move ending?", "read the sheet", "today's high"):
        assert not jv.DAYREAD_RX.search(q), q


def test_a_day_reads_tail_does_not_ride_into_later_asks(monkeypatch):
    lines = [f"line {i}" for i in range(jv.AGENT_LINES + 5)]
    monkeypatch.setattr(jv, "_rows", lambda day=None: [{"kind": "ask", "q": "day read", "lines": lines}])
    h = jv._history()
    assert "line 0" in h and lines[-1] not in h


def test_story_board_takes_the_day_read_lane_on_the_phone(_tmp, monkeypatch):
    import daybook
    seen = _phone_fakes(monkeypatch, "A down day driven by longs leaving.\nCall writers still hold the fall.")
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": "12:55", "lines": DR_LINES})
    out = jv._phone(CARD, "give me the whole day read like a story board from the open", {"frame": {}}, "ask", ENGINE)
    assert seen["system"] is jv.DAYREAD_WORDS_SYSTEM and "DAY READ (written by her tool)" in seen["user"]
    assert not out["fell_back"]
    assert out["lines"] == ["A down day driven by longs leaving.", "Call writers still hold the fall."] + DR_LINES


def test_a_refused_day_read_reply_still_shows_the_codes_lines(_tmp, monkeypatch):
    import daybook
    _phone_fakes(monkeypatch, "Down 356 points from the open.")
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": "12:55", "lines": DR_LINES})
    out = jv._phone(CARD, "day read", {"frame": {}}, "ask", ENGINE)
    assert out["fell_back"] and out["why"] == "fence: the phone wrote a number" and out["lines"] == DR_LINES


def test_the_phone_is_told_to_open_with_expiry_day_on_an_expiry_day(_tmp, monkeypatch):
    """A504: on 23 Nov (monthly expiry) the PS4 was given the EXPIRY line and never said it, 0 of 3: code names the opening."""
    import daybook
    exp = DR_LINES[:1] + ["EXPIRY   EXPIRY DAY (0 days to expiry): today's OI and writer lines are expiry flow, never a rule [I]"] + DR_LINES[1:]
    seen = _phone_fakes(monkeypatch, "EXPIRY DAY. A down day, and nothing from it is a rule.")
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": "12:55", "lines": exp})
    out = jv._phone(CARD, "day read", {"frame": {}}, "ask", ENGINE)
    assert seen["user"].endswith(jv.DAYREAD_EXPIRY) and not out["fell_back"]
    assert out["lines"] == ["EXPIRY DAY. A down day, and nothing from it is a rule."] + exp
    monkeypatch.setattr(daybook, "dayread", lambda fr, upto=None: {"ok": True, "upto": "12:55", "lines": DR_LINES})
    jv._phone(CARD, "day read", {"frame": {}}, "ask", ENGINE)
    assert jv.DAYREAD_EXPIRY not in seen["user"]                                       # an ordinary day: no hint


# ---- a number written in words, her asks in a trade, the spoken form, the push, her ask is never lost ----

def test_the_fence_rejects_a_number_written_in_words_and_leaves_one_number_word_alone():
    words = "fence: a number written in words"
    for bad in ("the floor is twenty-two thousand eight hundred", "back past two two nine three eight",
                "Twenty Two Thousand is the wall", "writers added two hundred and fifty", "about one lakh fifty thousand"):
        assert jv.fence(bad, CARD) == words, bad                   # every other check reads digits: these walked past them
    for ok in ("one thing decides it: the two sides are both writing", "one or two things would end it",
               "a ONE-SIDED day; the three-minute bars agree", "no one is defending; hundreds of thousands changed hands"):
        assert jv.fence(ok, CARD) is None, ok
    assert jv.fence(GOOD + "\nfour with, one against", CARD) is None  # a comma is not a join
    r = jv.answer(CARD, "where is the floor", provider=say("the floor is twenty two thousand nine hundred"))
    assert r["fell_back"] and r["why"] == words and r["lines"] == ENGINE


IN_TRADE = {"ok": True, "idx": "NIFTY",
            "exec": {"ok": True, "state": "IN TRADE", "exits": ["EXITS  stop 24,843f · a valid opposite DEEP · 15:00"],
                     "line": "HOLD BUY 24,888f · EXITS HIT 0 of 4 · wrong only at 24,843f · GRADE B 3 lots"}}


def test_her_own_ask_in_a_trade_may_not_read_as_a_cut_either():
    """Her signed rule A (no cut in a trade) was held in code for his own talk only; her question in a trade by the prompt alone."""
    cut = jv.answer(IN_TRADE, "how is my trade", provider=say("Writers are with you; you could book some here"))
    assert cut["fell_back"] and cut["why"] == jv.CUT_WHY == "fence: in a trade nothing may read as a cut"
    assert cut["lines"] == jv.engine_lines(IN_TRADE)
    assert jv.answer(IN_TRADE, "how is my trade", provider=say("tighten it under the low"))["why"] == jv.CUT_WHY
    quote = jv.answer(IN_TRADE, "where do I stand", provider=say("EXITS HIT 0 of 4 · wrong only at 24,843f"))
    assert not quote["fell_back"]                                   # the plan's own clauses stay hers to hear
    assert not jv.answer(IN_TRADE, "what are my exits", provider=say("EXITS  stop 24,843f"))["fell_back"]   # the plan's own line
    flat = dict(IN_TRADE, exec=dict(IN_TRADE["exec"], state="WAIT"))
    assert not jv.answer(flat, "should I book", provider=say("Booking is your call; the writers are mixed"))["fell_back"]


def test_the_spoken_form_is_built_by_code_from_the_fenced_lines():
    ask = {"kind": "ask", "fell_back": False, "why": None,
           "lines": ["Read: trend down, since 09:56.", "Looked at: flow, option OI", "Story: sellers started every move.",
                     "Pieces: CVD could not check — no Dext delta in this frame"]}
    assert jv.spoken(ask) == "trend down, since 09:56. One thing I could not check; it is on screen. The rest is on screen."
    two = dict(ask, lines=ask["lines"] + ["Sync: could not check — no SENSEX frame"])
    assert "Some things I could not check; they are on screen." in jv.spoken(two)      # never "one" for two
    assert jv.spoken(dict(ask, lines=["Looked at: flow", "Read: range."])) == "range. The rest is on screen."
    assert jv.spoken(dict(ask, lines=["Read: range."])) == "range."                    # nothing unsaid: nothing added
    assert jv.spoken(dict(ask, lines=[GOOD])) == GOOD + "."                             # no label: the line as it is
    fell = {"kind": "ask", "fell_back": True, "why": "fence: number not in the card", "lines": ENGINE}
    assert jv.spoken(fell) == "I could not reason on that — fence: number not in the card. TREND ▼. The rest is on screen."
    assert jv.spoken(dict(fell, kind="look")).startswith("I could not reason on that — ")
    for his in ("change", "partner", "signal", "quiet", "watch", None):
        assert jv.spoken(dict(fell, kind=his)) == "TREND ▼"                            # A449: his own talk that fell back
    assert jv.spoken({"kind": "partner", "lines": ["IN TRADE BUY · WITH", "CVD with you"]}) == \
        "IN TRADE BUY · WITH. The rest is on screen."
    assert jv.spoken({"kind": "ask", "lines": []}) == "" and jv.spoken({}) == ""
    long = ("Read: " + "Sellers pushed to 22,938f and nobody followed. " * 4 + "Writers are at 22,900s. " * 6).strip()
    said = jv.spoken({"kind": "ask", "lines": [long, "Story: could not check — no Dext"]})
    assert len(said) <= jv.SAY_CHARS and said.endswith("One thing I could not check; it is on screen. The rest is on screen.")
    assert said.startswith("Sellers pushed to 22,938f and nobody followed. Sellers pushed")
    body = said.split(" One thing")[0]
    assert body.endswith(".") and set(jv.NUM.findall(body)) == {"22,938"}              # whole sentences: never half a number
    clauses = " · ".join(f"piece {i} is against at 22,938f" for i in range(12))        # no sentence fits: whole clauses
    assert jv.spoken({"kind": "ask", "lines": [clauses]}).endswith("is against at 22,938f. The rest is on screen.")
    assert jv.spoken({"kind": "ask", "lines": ["x" * 400]}) == "The rest is on screen."  # nothing whole fits: it is not cut


def test_every_stored_voice_is_numbered_and_carries_its_say():
    store = {}
    REAL_LATER(store, "NIFTY", lambda: {"lines": ["Read: range."], "fell_back": False, "kind": "partner"}).join(5)
    REAL_LATER(store, "NIFTY", lambda: {"lines": ENGINE, "fell_back": True, "why": "no key"}, hers=True).join(5)
    v = store["NIFTY"]
    assert v["n"] == 2 and v["kind"] == "ask" and v["say"] == "I could not reason on that — no key. TREND ▼. The rest is on screen."
    REAL_LATER(store, "SENSEX", lambda: {"lines": ["Read: range."], "kind": "change"}).join(5)
    assert store["SENSEX"]["n"] == 3 and store["SENSEX"]["say"] == "range."            # one count for the process, only rising


def test_a_restored_voice_is_numbered_too(_tmp):
    jv.answer(CARD, "is the floor holding", provider=say("wall ahead 22,900s PE 186L BUILDING"))
    v = jv.for_card({}, "NIFTY")[0]
    assert v["n"] == 1 and v["kind"] == "ask" and v["say"] == "wall ahead 22,900s PE 186L BUILDING."


def test_wait_blocks_until_a_newer_voice_or_the_seconds_pass():
    import threading
    import time
    store = {}
    assert jv.wait(store, "NIFTY", -1, 0.05) == (0, False)         # no voice today: number 0, the seconds passed
    REAL_LATER(store, "NIFTY", lambda: {"lines": ["a"]}).join(5)
    assert jv.wait(store, "NIFTY", -1, 5) == (1, True)             # already newer: at once
    t0 = time.monotonic()
    threading.Timer(0.1, lambda: REAL_LATER(store, "NIFTY", lambda: {"lines": ["b"]})).start()
    assert jv.wait(store, "NIFTY", 1, 5) == (2, True) and time.monotonic() - t0 < 4    # woken by the store, not by the clock
    assert jv.wait(store, "NIFTY", 2, 0.05) == (2, False)
    assert jv.wait(store, "SENSEX", 0, 0.05) == (0, False)         # another index's voice does not wake this one
    assert jv.wait(store, "NIFTY", 99, 5) == (2, True)             # a number this process never gave (a restart): at once
    store["NIFTY"]["day"] = "2026-01-01"
    assert jv.wait(store, "NIFTY", 0, 0.05) == (0, False)          # another day's voice is not today's


def test_her_ask_is_never_lost_to_his_own_talk_and_only_her_newer_ask_replaces_it():
    """Before: later() kept a result only when no newer call had started for the key, so a partner read started while her
    ask was being answered dropped her answer and the page waited out its three minutes."""
    import threading
    store, go = {}, threading.Event()
    hers = REAL_LATER(store, "k", lambda: go.wait(5) and {"lines": ["her answer"], "q": "q"}, hers=True)
    REAL_LATER(store, "k", lambda: {"lines": ["his read"], "kind": "partner"}).join(5)
    assert store["k"]["lines"] == ["his read"]                      # his own talk still lands, with its own number
    go.set()
    hers.join(5)
    assert store["k"]["lines"] == ["her answer"] and store["k"]["kind"] == "ask" and store["k"]["n"] == 2
    go = threading.Event()
    old = REAL_LATER(store, "k", lambda: go.wait(5) and {"lines": ["her older ask"]}, hers=True)
    REAL_LATER(store, "k", lambda: {"lines": ["her newer ask"]}, hers=True).join(5)
    go.set()
    old.join(5)
    assert store["k"]["lines"] == ["her newer ask"]                 # a newer ask of hers does replace an older one
    go = threading.Event()
    slow = REAL_LATER(store, "k", lambda: go.wait(5) and {"lines": ["his older narration"]})
    REAL_LATER(store, "k", lambda: {"lines": ["her answer 2"]}, hers=True).join(5)
    go.set()
    slow.join(5)
    assert store["k"]["lines"] == ["her answer 2"]                  # as before: an older narration never overwrites her answer


def test_the_cards_voice_says_whose_talk_it_is(srv):
    srv._jarvis_log(FRAME)                                          # his own narration, no key: the engine's first line
    v = srv._jarvis_card("NIFTY")["voice"]
    assert v["kind"] == "change" and v["say"] == "writers ±7 DOWN" and v["n"] == 1
    r = srv._jarvis_cmd("NIFTY", "ask is the floor holding", "page")
    v = srv._jarvis_card("NIFTY")["voice"]
    assert "hold" not in r and "pending" not in v and v["kind"] == "ask" and v["n"] == 2
    assert v["say"] == "I could not reason on that — no key. writers ±7 DOWN. The rest is on screen."
    srv._jarvis_cmd("NIFTY", "ask why", "telegram")
    assert srv._JVOICE["NIFTY"]["kind"] == "ask" and srv._JVOICE["NIFTY"]["n"] == 3


# ---- after the review: words that are numbers, her answer first, the restore, the pinned read ----

def test_a_count_before_a_bar_length_is_prose_and_a_level_spelled_with_commas_is_not():
    words = "fence: a number written in words"
    for ok in ("the first of two five-minute candles closed inside the zone", "one fifteen-minute candle has closed above the range",
               "three five-minute rows in a row show call writers adding", "the last three one-minute bars made no lower low",
               "the day has had two one-sided legs", "only one zero-delta bar printed", "three three-minute bars closed below VWAP",
               "of the three, two turned", "a twenty-minute stall"):
        assert jv.fence(ok, CARD) is None, ok                      # the word that heads "five-minute" is not counted
    for bad in ("two, two, nine, three, eight is the line", "twenty-two-nine-thirty-eight", "back past twenty two-nine-three-eight",
                "at nine fifteen the sellers pushed", "between nine fifteen and nine thirty"):
        assert jv.fence(bad, CARD) == words, bad                   # a time in words is a number in words too
    for told in (jv.PHONE_WORDS_SYSTEM, jv.DAYREAD_WORDS_SYSTEM):  # the phone writes no digits: it is told words are refused too
        assert "NO digits at all, and no number spelled out in words either" in " ".join(told.split())


def test_a_size_or_a_rate_written_in_words_is_thrown_away_like_its_digits(_tmp):
    (_tmp / "an.md").write_text("x\n---\nYou are the market reader.\n---\n", encoding="utf-8")
    jv.ANALYST = str(_tmp / "an.md")                               # (the fixture's monkeypatch puts the old path back)
    for size in ("Take two lots here.", "One lot is enough.", "a couple of lots at most", "twenty lots"):
        r = jv.answer(CARD, "what now", provider=say(size))
        assert r["fell_back"] and r["why"] == "fence: order word", size
    assert not jv.answer(CARD, "what now", provider=say("There is a lot of call writing above."))["fell_back"]
    for rate in ("It holds nine times out of ten.", "Three out of four such signals worked.", "4 out of 6 worked",
                 "it fails half the time", "two-thirds of the time it holds", "it works 4 times in 6"):
        assert jv.fence(rate, CARD) == "fence: rate sign", rate
    for ok in (GOOD, "WITH 4 · AGAINST 1", "two of the three pieces turned", "sellers ran out of room at 22,900s"):
        assert jv.fence(ok, CARD) is None, ok                      # the card's own counts are never "out of"
    for count in ("the word flipped 4 times in 22 minutes", "it turned three times in ten min", "8 times in 3 bars"):
        assert not jv.RATE.search(count), count                    # a count over a stretch of time is a count


def test_his_talk_landing_right_behind_her_answer_waits_its_turn(monkeypatch):
    """One slot, one voice: his partner read stored a moment after her answer took it away before a page that polls -- or a
    wait still building its card -- had read it. Her answer is kept ASK_KEEP_S; then his talk comes, with a higher number."""
    import threading
    import time
    monkeypatch.setattr(jv, "ASK_KEEP_S", 0.4)
    store, go = {}, threading.Event()
    hers = REAL_LATER(store, "NIFTY", lambda: go.wait(5) and {"lines": ["her answer"], "asked": "10:42:30"}, hers=True)
    his = REAL_LATER(store, "NIFTY", lambda: hers.join(5) or {"lines": ["his read"], "kind": "partner"})   # started in her ask
    go.set()
    his.join(5)
    n = store["NIFTY"]["n"]
    assert jv.for_card(store, "NIFTY")[0]["lines"] == ["her answer"]          # a reader that only polls the card still gets hers
    assert jv.wait(store, "NIFTY", n - 1, 5) == (n, True)                     # and so does the page's wait
    t0 = time.monotonic()
    assert jv.wait(store, "NIFTY", n, 5) == (n + 1, True) and time.monotonic() - t0 < 3   # his turn comes INSIDE the next wait
    v = jv.for_card(store, "NIFTY")[0]
    assert v["lines"] == ["his read"] and v["kind"] == "partner" and v["n"] == n + 1 and v["say"] == "his read."
    REAL_LATER(store, "NIFTY", lambda: {"lines": ["her second answer"]}, hers=True).join(5)
    REAL_LATER(store, "NIFTY", lambda: {"lines": ["his older read"], "kind": "partner"}).join(5)
    REAL_LATER(store, "NIFTY", lambda: {"lines": ["his newer read"], "kind": "partner"}).join(5)
    assert store["NIFTY"]["lines"] == ["her second answer"]
    time.sleep(0.45)
    assert jv.for_card(store, "NIFTY")[0]["lines"] == ["his newer read"]      # with no wait open: the next look at the card
    assert store["NIFTY"]["n"] == n + 3                                       # (the older of his two never took a number)
    REAL_LATER(store, "NIFTY", lambda: {"lines": ["his read, later"], "kind": "quiet"}).join(5)
    assert store["NIFTY"]["lines"] == ["his read, later"]                     # nothing of hers in the slot: straight in


def test_a_restored_voice_says_it_was_said_before_this_process(_tmp):
    """After a restart the day's last voice came back as a fresh one: a page had no way to know it was already said."""
    jv.answer(CARD, "is the floor holding", provider=say("wall ahead 22,900s PE 186L BUILDING"))
    store = {}
    v = jv.for_card(store, "NIFTY")[0]
    assert v["restored"] is True and v["kind"] == "ask" and "asked" not in v  # a row with no tag: nothing is made up for it
    REAL_LATER(store, "NIFTY", lambda: {"lines": ["a"]}).join(5)
    assert "restored" not in store["NIFTY"]                                   # said by this process: not restored


def test_the_pinned_signal_read_carries_no_voice_number_onto_the_board():
    """signal_read rides on the card the analyst reads: a process counter there was a number "on the card" for the fence."""
    store = {}
    REAL_LATER(store, "sigread:NIFTY", lambda: {"lines": ["Signal: SELL 09:45"], "kind": "signal", "asked": "09:45"}).join(5)
    assert store["sigread:NIFTY"]["n"] == 1 and store["sigread:NIFTY"]["say"]
    sr = jv.signal_for_card(store, "NIFTY")
    assert sr["lines"] == ["Signal: SELL 09:45"] and sr["asked"] == "09:45" and not {"n", "say", "kind"} & set(sr)
    assert jv.signal_for_card({}, "NIFTY") is None


def test_a_telegram_ask_takes_its_place_when_it_is_asked_not_when_it_is_answered(srv, monkeypatch):
    """It was answered in line and only then went through the sequence: an OLDER Telegram ask that finished late took the
    card from a newer ask of the page."""
    import threading
    import time
    monkeypatch.setattr(jv, "later", REAL_LATER)
    go, started, out = threading.Event(), threading.Event(), {}

    def agent(idx, q, **kw):
        if q == "from my phone":
            started.set()
            go.wait(5)
        return {"lines": [q], "provider": "engine", "fell_back": False, "why": None}
    monkeypatch.setattr(srv, "_jarvis_agent", agent)
    tg = threading.Thread(target=lambda: out.update(r=srv._jarvis_cmd("NIFTY", "ask from my phone", "telegram")))
    tg.start()
    assert started.wait(5)
    assert srv._jarvis_cmd("NIFTY", "ask from my page", "page")["reply"] == jv.THINKING    # the newer ask
    for _ in range(250):
        if "NIFTY" in srv._JVOICE:
            break
        time.sleep(0.02)
    go.set()
    tg.join(5)
    assert out["r"]["lines"] == ["from my phone"] and out["r"]["reply"] == "voice"         # her chat still gets its answer
    assert srv._JVOICE["NIFTY"]["lines"] == ["from my page"] and srv._JVOICE["NIFTY"]["n"] == 1   # the card keeps the newer ask's
