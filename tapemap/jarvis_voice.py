"""jarvis_voice.py -- THE VOICE: the model behind one seam, fenced to the card (Jarvis v3 Task 7; plan
docs/superpowers/plans/2026-10-31-jarvis-v3-weekend.md, the CARD contract; why: docs/kahani/review/JARVIS-VISION-2026-10-31.md §5).
  speak(card, question=None, provider=None)   narrate an ACTION-word change (effort low) or answer her question (medium)
  on_change(card) / answer(card, question)    the server hook's two doors (a daemon thread per change; the cmd kind `ask`)
  brief(levels, last_call_rows, notes)        the pre-open brief: one call with web search, <= 6 lines, every web item [web]
  fence(text, card, ...)                      THE FENCE, in code: numbers only from the card (or her question), no %, no
                                              order word, <= 3 lines of <= 140 chars -> None, or the failed check
  changed / later / preopen                   the server's hook: the ACTION-word test, one daemon thread per call, and the
                                              brief's door on the Jarvis loop (weekday 09:00–09:15, once a day)
THE SEAM: `provider` is a callable (system_text, user_text) -> str (tests inject one, reported as "injected"); None -> the
key files decide at call time: keys/anthropic.txt -> Claude (the `anthropic` SDK, imported lazily), else keys/gemini.txt ->
Gemini (urllib), else the engine. A key is read per call, held only in that call's closure, never cached, logged or printed.
A451 (19 Nov): agent(card, question, ctx) is the analyst WITH TOOLS (jarvis_tools.py): he looks things up himself, may draw
a line / zone or set a watch through jarvis_cmd's grammar, and the fence also allows the numbers of this turn's tool results.
PROFILES (keys/profiles.json, the page's 🔑 AI manager: profile_op / key_status / test_profile) choose who reasons: Gemini,
Claude, any OpenAI-compatible endpoint (OpenRouter, DeepSeek, Groq, Ollama, LM Studio, llama.cpp, vLLM ...), with native tool
calls or the text protocol (one JSON object), vision on / off, a context budget, capped or not; today's three key files
stay as implicit profiles. quiet_due is the quiet-market read's clock; the in-trade partner's read is jarvis_tools.partner.
later(..., hers=True) is HER ask: his own talk started meanwhile never takes its answer away (only a newer ask of hers does).
Every result stored for the card carries n (a number that only rises, per process: wait() blocks on it, the page's push)
and say (spoken(): the short form to say aloud, built by code from the fenced lines, never by a model); the server adds kind.
The rules engine owns every fact and verdict; the voice only narrates the card. ANY failure -- no key, no SDK, the cap, a
refusal, an error, the fence -- gives the engine's own lines with fell_back true and a why, so the face never goes blank.
`provider` names who was ASKED ("engine" when nobody was): the budget counts every other row in data/jarvis/voice_<day>.jsonl.
Display only. No order path. Counts, never a %."""
from __future__ import annotations

import json
import logging
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

import jarvis_log
from chain_live import IST

DIR = os.path.join("data", "jarvis")
KEYS = "keys"                 # anthropic.txt / gemini.txt / gemini_model.txt / cap.json (git-ignored; keys/README.md)
CAP = 2000                    # model calls a day when keys/cap.json is absent [I] -- 19 Nov, her "why i want to talk like trading
                              # partner": no conversational limit; only a backstop against a runaway loop (was 80)
MODEL = "claude-opus-5-5"
GEMINI_MODEL = "gemini-flash-latest"
CLAUDE_URL = "https://api.anthropic.com"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models"
MAX_TOKENS = 4000             # [I] adaptive thinking counts against max_tokens on Opus 5.5; 600 cut the brief off
TIMEOUT_S = 60                # [I] one call, non-streaming: a 4000-token answer with thinking needs the room; every call runs
                              #     on its own daemon thread (later), none blocks a pass or a request
BRIEF_TIMEOUT_S = 90          # [I] the brief's call: up to 3 web searches before it writes
ASK_RESERVE = 10              # [I] the day's last 10 calls are hers: narrations stop at cap - 10, an `ask` may use them all
MAX_LINES, MAX_CHARS, BRIEF_LINES = 3, 140, 6
ANALYST = os.path.join("docs", "her-method", "ANALYST-PROMPT.md")   # A445: her asks are answered by her analyst prompt
ASK_LINES, ASK_CHARS, HISTORY = 8, 320, 6     # [I] the analyst's shape (Read · Story · Pieces · Expectation · Flips · Signal);
                                              # the day's last 6 questions ride along as the conversation
_NW = (r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|"
       r"eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|lakhs?|crores?)")
SIZE = (r"(?<![\d,.+\-−])\d{1,2}\s*lots?\b|(?<=\d[+\-−])\d{1,2}\s*lots?\b"   # A497: "3 lots", and a range "2-3 lots"; a SIGNED
        r"|\b(?:" + _NW + r"|couple\s+of)\s+lots?\b")   # number is flow ("delta was -99 lots" is in the day's own chapters), never a
                                              # size; a size in WORDS is a size too ("two lots", "one lot"; "a lot of" is prose)
ASK_ORDER = re.compile(r"\b(?:buy|sell)\s+(?:it\s+)?now\b|\borders?\b(?!\s+(?:flow|book))|\bplac(?:e|es|ed|ing)\b|\bsquare[\s-]*off\b|"
                       r"\bexit\s+now\b|" + SIZE + r"|\bgo(?:ing)?\s+(?:long|short)\b", re.I)   # a signal's BUY / SELL may be named; a SIZE is 1-2 digits of lots (A475: flow is "-1,310 lots")
ASK_FENCE = ("\n\nCode checks your reply (THE FENCE): at most 8 lines of at most 320 characters, plain text, no markdown; "
             "only numbers that appear in the BOARD JSON, her question or EARLIER TODAY; every price level with s or f exactly "
             "as the board writes it; a number is digits, never spelled out in words; no %; never 'buy now', 'sell now', 'place', "
             "'order', 'square off', 'exit now' or a number of lots. A failed check throws the whole reply away and the "
             "engine's lines are shown instead.")
WEB_SEARCH = {"type": "web_search_20260209", "name": "web_search", "max_uses": 3}
THINKING = "thinking — the card's voice fills in a moment"      # the cmd reply to `ask` while the voice answers
NUM = re.compile(r"\d{1,2}:\d{2}(?::\d{2})?|\d+(?:,\d+)*(?:\.\d+)?")     # a time HH:MM[:SS], or digits with , and .
RATE = re.compile(r"[%％٪]|\bper\s?cent\w*|\bprobab\w*|\bodds\b|\bchances?\b|\bconfiden\w*|\blikelihood\b|"
                  r"\b(?:hit|win)\s+rate|\b(?:\d+|" + _NW + r")\s+(?:times\s+)?out\s+of\s+(?:\d+|every|" + _NW + r")\b|"
                  r"\b(?:\d+|" + _NW + r")\s+times\s+in\s+(?:\d+|" + _NW + r")\b(?![\s-]*(?:min|sec|hour|hr|bar|candle|row|day|session|week))|"
                  r"\b(?:half|two[\s-]thirds|three[\s-]quarters)\s+(?:of\s+)?the\s+time\b", re.I)
# percent, percentage (point), the fullwidth and Arabic signs; and a rate in WORDS: "nine times out of ten", "3 out of 4",
# "4 times in 6", "half the time" (the card's own counts are "0 of 4", "WITH 4 · AGAINST 1": never "out of"; a count over
# a stretch of time -- "flipped 3 times in 20 minutes" -- is a count and stays)
ORDER = re.compile(r"\b(buy(?:s|ing)?|sell(?:s|ing)?|lots?|orders?|plac(?:e|es|ed|ing)|square[\s-]*off|squar(?:e|ing)|"
                   r"short(?:ing|ed)?|long|exit\s+now)\b", re.I)     # `shorts` (fresh shorts, an OI noun) stays out
COUNT = re.compile(r"\b(with|against)\s+(\d+)\b(?![,.]\d)", re.I)   # WITH 4 · AGAINST 1, any case; never a level (22,900s)
_NWX = _NW + rf"(?!-(?!{_NW}\b)[a-z])"         # a number word that does not head a compound with another kind of word
NUMWORDS = re.compile(rf"\b(?:(?:hundred|thousand|lakh|crore)\s+and\s+|{_NWX}[\s-]+)+{_NWX}\b"
                      rf"|\b{_NWX}(?:\s*,\s*{_NWX}){{2,}}\b", re.I)
# a NUMBER WRITTEN IN WORDS: two or more number words in a row, joined by a space or a hyphen, or by "and" after hundred /
# thousand / lakh / crore ("twenty-two thousand eight hundred", "two two seven five zero", "two hundred and fifty"), or
# three or more joined by commas ("two, two, nine, three, eight"). Every other check reads digits, so a level in words
# walked past all of them [I: one number word alone is prose -- "one thing", "two sides", "one or two things" -- and stays;
# so does a count before a bar length or another compound -- "two five-minute candles", "one zero-delta bar": the word
# that heads "five-minute" is not counted; "of the three, two turned" is two with a comma, prose]
log = logging.getLogger("jarvis_voice")
_LOCK = threading.Lock()
REST_S = 300                  # [I] A452: after a 429 (her free Gemini key's rate limit) his own talk rests 5 min; her asks still try
_REST = {"until": 0.0}
_WORD = {}                    # idx -> (day, the ACTION word the call log said last): changed()'s memory
_PREOPEN = set()              # days the pre-open brief was tried by this process (brief() keeps the once across a restart)

PREFIX = """You are the voice of Jarvis, a read-only market reader for one Indian index-options trader (NIFTY, SENSEX).
The rules engine owns every fact and every verdict. You narrate its card. You never change its word, its count or its lines.

Rules:
- At most 3 lines, each at most 140 characters, plain English. No greeting, no preamble, no markdown.
- Quote only numbers that appear in the card JSON or in her question, as the card writes them. Never compute, round or invent one.
- Every price level keeps its s (spot) or f (futures) suffix exactly as the card writes it.
- Never write %, a probability, odds, a hit rate or a win rate. Agreement is a count: WITH 4 · AGAINST 1.
- Never write buy, sell, lots, order, place, square off, short, long or exit now, except inside an exact quote of one
  " · " clause of the card's expression.buyer or expression.seller line. You read; you never place or suggest an order.
- A missing value is never a zero: say "could not check" and why, as the card says it.
- Writers first: writers, then futures OI, then flow and speed, then cross-index, then her setup.

The state words, verbatim: WALL, PUSH, TESTED ×n · broke n, HELD, DEFENDED, BROKEN, TRAPPED, BREAK FAILED, FUEL, FUEL SPENT,
NEW FLOOR, NEW CEILING, CONTINUES, PINNED, REVERSAL, ROTATE, CONTINUE, UNCLEAR, NO TRADE: quiet / can't see / shock.
The leg's words, verbatim: TREND, HOLD, WATCH, PALAT?, PALAT, ROTATION, OPENING, NO LEG, CAN'T SEE, RANGE (the
lean flipped inside the writers' box: no side).

The fence: code reads your reply after you write it. A number not in the card, a level without the s / f the card gives it,
a sign the card does not write, a number spelled out in words, a %, an order word, a fourth line or a line over 140 characters
throws the whole reply away and the engine's own lines are shown instead."""

CHANGE_TASK = ("The market state word just changed to the card's `word` (TREND or RANGE, with its direction; since the card's `since`); "
               "the ACTION word is a chip beside it. In at most 3 lines: what it reads now, writers first, and the card's wrong-line.")
PLAN_TASK = ("Her plan's state just changed to the card's exec.state (execute.py, 16 Nov: one event, never a candle). In at most 3 "
             "lines: line 1 quotes the plan's word, one ' · ' clause of exec.line verbatim; then what it waits for, from the "
             "ticket or exec.path; then one shown fact from the card. In IN TRADE line 1 begins with exec.line's first clause and "
             "nothing may read as a cut, a book or a tighter stop: her exits are the four on the card and nothing else.")
CUT = re.compile(r"\b(book(?:ing)?|cut(?:ting)?|tighten\w*|tight|get\s+out|take\s+profits?|protect\w*|trim\w*|reduce\w*|"
                 r"exit\w*)\b", re.I)                               # FABLE-AI-REASONER A: in IN TRADE no line may read as a cut
BRIEF_TASK = ("The pre-open brief, before 09:15 IST. Search the web for: today's scheduled events for Indian markets, the "
              "global cues overnight, and the NIFTY / SENSEX expiry. At most 6 lines (this replaces the 3-line rule). Start "
              "every line taken from the web with [web]; numbers from the web may appear only on [web] lines; any other line "
              "quotes only the CONTEXT above.")


class _Fallback(Exception):
    """A named reason to fall back, used verbatim as the why (no key, cap reached, refused, max_tokens, key file unreadable)."""


def _now():
    return datetime.now(IST)


def _today():
    return _now().strftime("%Y-%m-%d")


def _path(day=None):
    return os.path.join(DIR, f"voice_{day or _today()}.jsonl")


def _rows(day=None):
    """The day's voice rows in order; [] when there is no file. Read leniently: a torn character or line costs itself,
    never the card, the brief or the day."""
    try:
        with open(_path(day), encoding="utf-8", errors="replace") as f:
            out = []
            for ln in f:
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    out.append(r)
            return out
    except OSError:
        return []


def _calls_today():
    """Today's model calls: every logged row whose provider was asked (not the engine). FAILS CLOSED: the log is opened for
    append (made when absent) before any call, so a log that cannot open or read is "log cannot open" and no call is made --
    the cap can never go blind."""
    try:
        os.makedirs(DIR, exist_ok=True)
        with open(_path(), "a+", encoding="utf-8", errors="replace") as f:     # one torn character never stops the day
            f.seek(0)
            n = 0
            for ln in f:
                try:
                    r = json.loads(ln)
                    n += r.get("provider") not in (None, "engine") and not r.get("free")   # A451: a local profile is free
                except (ValueError, AttributeError):       # a torn or foreign line costs itself
                    continue
            return n
    except (OSError, UnicodeError):
        raise _Fallback("log cannot open") from None


def _write(row):
    """Append one row -> None, or "log unwritable" (fail-soft: the lines still reach her)."""
    try:
        with _LOCK:
            os.makedirs(DIR, exist_ok=True)
            with open(_path(), "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    except OSError:
        return "log unwritable"
    return None


def _read(name):
    """A file under KEYS, stripped, or None when absent. Read at call time; the caller never keeps it past the call. UTF-8
    (Notepad's BOM or not) or UTF-16 by its BOM (PowerShell 5.1's `echo key > keys\\anthropic.txt`); anything else raises
    _Fallback("key file unreadable") -- never the bytes, which a UnicodeDecodeError's repr would carry."""
    p = os.path.join(KEYS, name)
    if not os.path.exists(p):
        return None
    try:
        with open(p, "rb") as f:
            b = f.read()
        return b.decode("utf-16" if b[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig").strip() or None
    except (OSError, UnicodeError):
        raise _Fallback("key file unreadable") from None


KEY_FILES = {"gemini": "gemini.txt", "claude": "anthropic.txt"}
KEY_RX = re.compile(r"[\x21-\x7e]{20,300}")         # one printable token: no spaces, no line breaks
MODEL_RX = re.compile(r"[A-Za-z0-9._\-]{1,80}")


def key_status():
    """Which AI the voice would ask now (the _pick order) and which key files exist -- never a key's text. ai.json ->
    claude -> gemini -> the engine's own lines."""
    has = {p: os.path.exists(os.path.join(KEYS, f)) for p, f in KEY_FILES.items()}
    has["ai"] = os.path.exists(os.path.join(KEYS, "ai.json"))
    try:
        model = _read("gemini_model.txt") or GEMINI_MODEL
    except _Fallback:
        model = GEMINI_MODEL
    out = {"ok": True, "active": next((p for p in ("ai", "claude", "gemini") if has[p]), "engine"), "has": has,
           "gemini_model": model, "profiles": [], "vision": True, "tools": None, "voice": has["gemini"]}
    try:                                             # A451: the profiles (never a key: has_key says only that one is stored)
        act, saved = _saved()
        imp = _implicit()
        a = _active()
        out.update(profiles=[_public(p) for p in saved + imp], chosen=act, active=a["name"] if a else "engine",
                   vision=bool(a.get("vision", True)) if a else True, tools=a.get("tools") if a else None,
                   voice=has["gemini"] or any(p["kind"] == "gemini" and p.get("key") for p in saved))
    except _Fallback as e:
        out["note"] = str(e)
    return out


def set_key(provider, key=None, model=None):
    """Her key from the Jarvis page into KEYS (A447): key None or "" removes that provider's file. The key is checked for
    shape only, written once and never returned, logged or echoed; the reply is key_status()."""
    if provider not in KEY_FILES:
        return {"ok": False, "why": "provider is gemini or claude"}
    p = os.path.join(KEYS, KEY_FILES[provider])
    key = str(key or "").strip()
    if key and not KEY_RX.fullmatch(key):
        return {"ok": False, "why": "that does not look like a key: one line, 20-300 characters, no spaces"}
    model = str(model or "").strip()
    if model and not MODEL_RX.fullmatch(model):
        return {"ok": False, "why": "model name: letters, digits, . _ - only"}
    os.makedirs(KEYS, exist_ok=True)
    if key:
        with open(p, "w", encoding="utf-8") as f:
            f.write(key + "\n")
    elif os.path.exists(p):
        os.remove(p)
    if provider == "gemini" and model:
        with open(os.path.join(KEYS, "gemini_model.txt"), "w", encoding="utf-8") as f:
            f.write(model + "\n")
    return key_status()


TTS_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
TTS_MODEL = "gemini-3.8-flash-tts"            # Google's docs, 19 Nov: the Interactions API's speech model (WAV, 24 kHz mono)
TTS_VOICES = ("Charon", "Sadaltager", "Iapetus", "Orus", "Algieba", "Kore", "Sulafat", "Achird")   # prebuilt; Charon = informative
TTS_STYLE = "calm, confident and natural, like a sharp trading-desk colleague speaking to her; a steady, unhurried pace"
TTS_CHARS = 1500


def tts(text, voice=None):
    """A448: Jarvis's spoken words in a human voice -> WAV bytes (Gemini's speech model, her keys/gemini.txt, read per call).
    Raises _Fallback(why) when it cannot: no Gemini key, empty text, or the call failed (its class only, never its text);
    the page then speaks with the browser's own voice."""
    text = " ".join(str(text or "").split())[:TTS_CHARS]
    if not text:
        raise _Fallback("nothing to say")
    key = _read("gemini.txt") or next((p["key"] for p in _saved()[1] if p["kind"] == "gemini" and p.get("key")), None)
    if not key:                                      # A451: his voice is Gemini's whatever profile reasons; else the browser's
        raise _Fallback("no Gemini key (🔑 AI on the Jarvis page)")
    body = {"model": TTS_MODEL, "response_format": {"type": "audio"},
            "input": [{"type": "user_input", "content": [{"type": "text", "text": text,
                                                          "annotations": [{"type": "speech_metadata", "style": TTS_STYLE}]}]}],
            "generation_config": {"speech_config": [{"voice": voice if voice in TTS_VOICES else TTS_VOICES[0]}]}}
    req = urllib.request.Request(TTS_URL, data=json.dumps(body).encode(),
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
            d = json.loads(r.read())
        audio = [c for s in d.get("steps") or () if s.get("type") == "model_output"
                 for c in s.get("content") or () if c.get("type") == "audio"]
        import base64
        return base64.b64decode(audio[-1]["data"])
    except Exception as e:                           # noqa: BLE001 -- its class names it, never its text (the key)
        raise _Fallback(_why(e, "gemini speech")) from None


def _cap():
    try:
        return int(json.loads(_read("cap.json") or "")["calls_per_day"])
    except (ValueError, KeyError, TypeError, _Fallback):
        return CAP


def engine_lines(card):
    """The engine's own lines: the plan's line (and its block) whenever the card's exec is ok (A384); else the card's `why`
    (first three) when it carries one -- THE CARD contract has no `why` key, so a contract card gives [word, leg,
    wrong_line] with the absent ones dropped. Never blank, never raises."""
    c = card if isinstance(card, dict) else {}
    w = c.get("why")
    w = [w] if isinstance(w, str) else list(w) if isinstance(w, (list, tuple)) else []
    pl = c.get("exec") if isinstance(c.get("exec"), dict) else {}
    if pl.get("ok") and pl.get("line"):        # 16 Nov: the plan's card speaks the plan, then its block (A384: even with a why)
        return [str(pl["line"])] + [str(x) for x in (pl.get("path") or (pl.get("ticket") or [])[-1:] or []) if x][:2]
    out = [str(x) for x in w if x][:3] or [str(x) for x in (c.get("word"), c.get("leg"), c.get("wrong_line")) if x]
    return out or ["could not check — the card has no word yet"]


def _norm(t):
    if ":" in t:                                     # a time: one token, the hour zero-padded
        h, rest = t.split(":", 1)
        return f"{int(h):02d}:{rest}"
    t = t.replace(",", "")                           # Indian 23,05,100 and Western 2,305,100 alike
    if "." in t:
        t = t.rstrip("0").rstrip(".")                # 186.0 == 186, 13.40 == 13.4
    return t.lstrip("0") or "0"


def _tokens(text):
    return [_norm(t) for t in NUM.findall(text)]


def _marks(text):
    """Each non-time number of `text` -> (sign, token, suffix). sign: "+" / "−" when one stands right before it (a hyphen
    after a letter or digit is a dash: 2026-11-02, 22,900s-23,000s); suffix: the letters glued right after it, lower-cased
    -- "s" / "f" for a level (S / F are the same suffix), a unit otherwise (186L -> "l", 2.5σ, 23000CE -> "ce") -- or ""
    when bare."""
    out = []
    for m in NUM.finditer(text):
        if ":" in m.group(0):
            continue
        a, b = m.start(), m.end()
        pre, pre2 = text[a - 1] if a else "", text[a - 2] if a > 1 else ""
        sign = "" if pre2.isalnum() else {"+": "+", "-": "−", "−": "−"}.get(pre, "")
        u = re.match(r"[^\W\d_]+", text[b:])
        out.append((sign, _norm(m.group(0)), u.group(0).lower() if u else ""))
    return out


def _leaves(x, strs, nums):
    """The card's text (every string) and its raw numbers apart: a strike held as a number is not the card WRITING it bare."""
    if isinstance(x, str):
        strs.append(x)
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        nums.append(x)
    elif isinstance(x, dict):
        for v in x.values():
            _leaves(v, strs, nums)
    elif isinstance(x, (list, tuple)):
        for v in x:
            _leaves(v, strs, nums)


def _is_level(t):
    return 4 <= len(t.split(".")[0]) <= 6          # 1,000 to 9,99,999: a NIFTY / SENSEX / BANKNIFTY price


def _lines(text):
    return [ln.strip() for ln in str(text or "").splitlines() if ln.strip()]


def _quotable(src):
    """The expression lines, the plan's line and its word line (exec), and each of their ` · ` clauses: the only text an
    order word may stand in, quoted verbatim."""
    ex = src.get("expression") if isinstance(src, dict) else None
    pl = src.get("exec") if isinstance(src, dict) else None
    pl = pl if isinstance(pl, dict) else {}
    out = set()
    for s in [ex.get(k) if isinstance(ex, dict) else None for k in ("buyer", "seller")] + [pl.get("line"), (pl.get("ticket") or [None])[-1]]:
        if isinstance(s, str) and s.strip():
            out |= {s.strip(), *(c.strip() for c in s.split(" · ") if c.strip())}
    return sorted(out, key=len, reverse=True)


def fence(text, card, question=None, max_lines=MAX_LINES, web=False, max_chars=MAX_CHARS, order=ORDER, tag="[web]"):
    """THE FENCE (code, never prompt) -> None when the reply may be shown, else the failed check. The allowed numbers are the
    card's JSON (its old `voice` left out) plus her own question's; with `web` (the brief) a line starting [web] may carry the
    web's numbers. I5: a level (4-6 digits) keeps the s / f the card's text gives it, a bare level passes only where the
    card's text (or her question) has it bare, and a signed number needs that sign in the card (its text, or a raw negative)."""
    lines = _lines(text)
    if not any(re.sub(r"\b[A-Za-z]{2,12}:", "", ln).strip(" /|·-—") for ln in lines):   # A480: labels only = empty
        return "fence: empty reply"
    if len(lines) > max_lines:
        return f"fence: {len(lines)} lines (at most {max_lines})"
    src = {k: v for k, v in card.items() if k != "voice"} if isinstance(card, dict) else card
    allowed = set(_tokens(json.dumps(src, ensure_ascii=False, default=str) + " " + str(question or "")))
    allowed |= {t[:5] for t in allowed if t.count(":") == 2}        # 10:42:51 in the card holds 10:42
    quotable = _quotable(src)
    pl = src.get("exec") if isinstance(src, dict) and isinstance(src.get("exec"), dict) else {}
    if pl.get("state") == "IN TRADE" and not question:              # FABLE-AI-REASONER A: the plan line first, then nothing that cuts
        head = str(pl.get("line") or "").split(" · ")[0]
        if not head or not lines[0].startswith(head):
            return "fence: in a trade line 1 begins with the plan's line"
        for ln in lines:                                            # the plan's own clauses (EXITS HIT 0 of 4) are quotes, not a cut
            for q in quotable:
                ln = ln.replace(q, " ")
            if CUT.search(ln):
                return "fence: in a trade nothing may read as a cut"
    cnt = src.get("count") if isinstance(src, dict) else None
    strs, nums = [], []
    _leaves(src, strs, nums)
    marks = [mk for s in strs + [str(question or "")] for mk in _marks(s)]
    pairs, bare = {(t, f) for _, t, f in marks if f}, {t for _, t, f in marks if f == ""}
    signed = {(g, t) for g, t, _ in marks if g} | {("−", _norm(str(-v))) for v in nums if v < 0}
    # each why NAMES the check and never echoes what it kept out: the why lands on the card's voice and in the log
    for ln in lines:
        if len(ln) > max_chars:
            return f"fence: a line of {len(ln)} chars (at most {max_chars})"
        if RATE.search(ln):
            return "fence: rate sign"
        rest = ln
        for q in quotable:
            rest = rest.replace(q, " ")
        if order.search(rest):
            return "fence: order word"
        if web and ln.startswith(tag):                        # the web's own item: the card's count and numbers do not bind it
            continue
        if NUMWORDS.search(ln):                               # a level in words has no digit for the checks below to read
            return "fence: a number written in words"
        for k, n in COUNT.findall(ln):                              # WITH 1 · AGAINST 4 uses card numbers, swapped
            if not isinstance(cnt, dict) or str(cnt.get(k.lower())) != n:
                return "fence: count mismatch"
        if any(t not in allowed for t in _tokens(ln)):
            return "fence: number not in the card"
        for g, t, f in _marks(ln):
            if g and (g, t) not in signed:
                return "fence: a sign not in the card"
            if _is_level(t) and f and (t, f) not in pairs:
                return ("fence: a level's s / f not as the card writes it" if f in ("s", "f") else
                        "fence: a level's unit not as the card writes it")
            if _is_level(t) and f == "" and t not in bare:
                return "fence: a level without s or f"
    return None


def _tx(user):
    """user -> (text, jpeg base64 or None): an ask with her screen (A449) is {"text", "image"}."""
    return (user.get("text"), user.get("image")) if isinstance(user, dict) else (user, None)


def _claude(anthropic, key, system, user, effort, web, p=None):
    text, img = _tx(user)
    p = p or {}
    content = ([{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": img}}, {"type": "text", "text": text}]
               if img else text)
    kw = {"model": p.get("model") or MODEL, "max_tokens": p.get("max_tokens") or MAX_TOKENS, "output_config": {"effort": effort},
          "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
          "messages": [{"role": "user", "content": content}]}
    if web:
        kw["tools"] = [WEB_SEARCH]
    # base_url pinned: the SDK otherwise sends her key to $ANTHROPIC_BASE_URL when a shell has it set (Claude Code's does)
    with anthropic.Anthropic(api_key=key, base_url=CLAUDE_URL, timeout=BRIEF_TIMEOUT_S if web else p.get("timeout_s") or TIMEOUT_S,
                             max_retries=1) as client:
        r = client.messages.create(**kw)
    if r.stop_reason == "refusal":
        raise _Fallback("refused")
    if r.stop_reason not in ("end_turn", "stop_sequence"):
        raise _Fallback(str(r.stop_reason))                   # max_tokens (cut off), pause_turn (web search unfinished)
    u = r.usage
    tin = sum(getattr(u, k, None) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    blocks = list(r.content)
    last = max((i for i, b in enumerate(blocks) if str(b.type).endswith("_tool_result")), default=-1)
    # the answer is what follows the last search result: "let me search…" before it is not a line for her
    return _join(b.text for b in blocks[last + 1:] if b.type == "text"), tin, getattr(u, "output_tokens", None)


def _join(parts):
    """Text blocks -> one text. Joined with "" because web search splits ONE cited sentence into several blocks; a [web]
    item a block starts without a line break before it still gets its own line."""
    return re.sub(r"(?<!\n)\[web\]", "\n[web]", "".join(parts)).lstrip("\n")


UA = "Mozilla/5.0 (compatible; TapeMap-Jarvis/1.0)"   # A458: bot walls (crowllm 403) refuse the default "Python-urllib"
GEMINI_BACKUP = ("gemini-3.8-flash", "gemini-3.5-flash-lite")   # A454: Google's stable flash + flash-lite (models page, 19 Nov)
BUSY = (500, 502, 503, 504)   # Google's side: overloaded / unavailable / gateway -> the next model, never her fault


def _gemini_post(key, model, body, timeout):
    """One generateContent, made sturdy (A454, 19 Nov: her free key got 503 'busy' and timeouts all morning): on a busy answer
    or a timeout it waits a moment and tries the backup models in turn; anything else (her key, 429 her limit) raises at once.
    The last error raises when every model was busy."""
    last = None
    for i, m in enumerate(dict.fromkeys([model, *GEMINI_BACKUP])):
        if i:
            time.sleep(1.5)
        req = urllib.request.Request(f"{GEMINI_URL}/{urllib.parse.quote(m)}:generateContent", data=json.dumps(body).encode(),
                                     headers={"x-goog-api-key": key, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code not in BUSY:
                raise
            last = e
        except (TimeoutError, urllib.error.URLError) as e:
            last = e
    raise last


def _gemini(key, system, user, web, p=None):
    """algo_ai's ai_sentiment._call_gemini shape, on urllib; the search tool for the brief only."""
    p = p or {}
    model = p.get("model") or _read("gemini_model.txt") or GEMINI_MODEL
    text, img = _tx(user)
    body = {"contents": [{"parts": [{"text": system + "\n\n" + text}]
                          + ([{"inline_data": {"mime_type": "image/jpeg", "data": img}}] if img else [])}]}
    if web:
        body["tools"] = [{"google_search": {}}]
    d = _gemini_post(key, model, body, BRIEF_TIMEOUT_S if web else p.get("timeout_s") or TIMEOUT_S)
    um = d.get("usageMetadata") or {}
    text = _join(x.get("text", "") for x in d["candidates"][0]["content"]["parts"])
    return text, um.get("promptTokenCount"), um.get("candidatesTokenCount")


def _compat(cfg, system, user, web):
    """Any OpenAI-compatible chat API (16 Nov, her "connect with any ai": OpenRouter, DeepSeek, Qwen, Groq, Ollama, Gemini's
    /openai endpoint ...). keys/ai.json = {"base_url": ".../v1", "model": "...", "key": "..."}; no web search."""
    text, img = _tx(user)
    content = ([{"type": "text", "text": text}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + img}}]
               if img else text)
    body = {"model": cfg["model"], "max_tokens": cfg.get("max_tokens") or MAX_TOKENS,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": content}]}
    req = urllib.request.Request(cfg["base_url"].rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {cfg.get('key') or 'none'}", "User-Agent": UA,
                                          "Content-Type": "application/json"})
    if cfg.get("phone"):                             # A466: stream -- the phone app gives up after 60 s with no word sent
        body["stream"] = True
        req = urllib.request.Request(req.full_url, data=json.dumps(body).encode(), headers=dict(req.header_items()))
        out, rc = [], []
        with urllib.request.urlopen(req, timeout=cfg.get("timeout_s") or PHONE_TIMEOUT_S) as r:
            for raw in r:
                ln = raw.decode("utf-8", "replace").strip()
                if not ln.startswith("data:") or ln == "data: [DONE]":
                    continue
                try:
                    ch = json.loads(ln[5:])
                except ValueError:
                    continue
                if isinstance(ch, dict) and ch.get("error"):
                    raise _Fallback(f"{cfg.get('name')}: the phone said {str(ch['error'])[:80]}")
                dlt = (ch.get("choices") or [{}])[0].get("delta") or {}
                out.append(dlt.get("content") or "")
                rc.append(dlt.get("reasoning_content") or "")
        text = _unthink(("<think>" + "".join(rc) + "</think>" if "".join(rc) else "") + "".join(out))
        if text.startswith("ERROR:"):                # the phone app's own failure text is not an answer
            raise _Fallback(f"{cfg.get('name')}: {text[:100]}")
        return text, None, None
    with urllib.request.urlopen(req, timeout=BRIEF_TIMEOUT_S if web else cfg.get("timeout_s") or TIMEOUT_S) as r:
        d = json.loads(r.read())
    u = d.get("usage") or {}
    msg = d["choices"][0]["message"]
    rcs = msg.get("reasoning_content") or ""         # A472: servers that hand the thinking back separately (llama.cpp)
    return (_unthink(("<think>" + rcs + "</think>" if rcs else "") + (msg.get("content") or "")),
            u.get("prompt_tokens"), u.get("completion_tokens"))


_RAW = {}                     # A472: thread -> the last raw model text (its thinking included), read once by _run
_TAG = {}                     # thread -> {"asked", "said"}: the server's words for this call (ctx["tag"]), read once by _run


def _unthink(text):
    """A local reasoning model's <think>…</think> block is not a line for her (and never a tool call). The raw text is kept
    for this thread so _run can log the model's thinking (A472)."""
    _RAW[threading.get_ident()] = str(text or "")
    return re.sub(r"<think>.*?</think>", "", str(text or ""), flags=re.S).strip()


def _thinking(raw, answer):
    """The model's reasoning from its raw text: the <think> block, else whatever came before its answer -- or None."""
    m = re.search(r"<think>(.*?)</think>", raw or "", re.S)
    if m:
        return m.group(1).strip()[-THINK_CHARS:] or None
    head = (raw or "")[:max(0, len(raw or "") - len(answer or ""))].strip() if answer and answer in (raw or "") else ""
    return head[-THINK_CHARS:] or None


THINK_CHARS = 6000            # [I] how much of a model's thinking the voice log keeps per answer


def _pick(effort, web, chat=False):
    """-> (provider, fn(system, user)) or ("engine", why). The key lives in the closure for this one call. keys/ai.json (any
    OpenAI-compatible AI, her pick) first when present, then Claude, then Gemini. chat (A451, the agent's loop): the fn is
    (system, messages, tool specs) -> {"text", "calls", "raw", "in", "out"}, one round of a tool-using conversation.
    The ACTIVE PROFILE decides (A451): keys/profiles.json's `active`, else the old order over today's key files. The fn
    carries its profile as fn.prof (the cap, the tool mode, vision and the context budget are per profile)."""
    p = _active()
    if p is None:
        return "engine", "no key"
    if p.get("bad"):
        return "engine", p["bad"]
    return p["name"], _fn(p, effort, web, chat)


def _fn(p, effort="medium", web=False, chat=False):
    """A profile -> its call: fn(system, user) -> (text, in, out), or with chat fn(system, messages, specs) -> one round.
    Raises _Fallback when the profile cannot be asked (no key, no SDK)."""
    k = p["kind"]
    if k == "claude":
        if not p.get("key"):
            raise _Fallback(f"profile {p['name']} has no key")
        try:
            import anthropic                         # lazy: the server runs without the SDK
        except ImportError:
            raise _Fallback("anthropic SDK not installed") from None
        fn = ((lambda system, msgs, specs: _claude_chat(anthropic, p["key"], system, msgs, specs, effort, p)) if chat else
              (lambda system, user: _claude(anthropic, p["key"], system, user, effort, web, p)))
    elif k == "gemini":
        if not p.get("key"):
            raise _Fallback(f"profile {p['name']} has no key")
        fn = ((lambda system, msgs, specs: _gemini_chat(p["key"], system, msgs, specs, p)) if chat else
              (lambda system, user: _gemini(p["key"], system, user, web, p)))
    else:                                            # any OpenAI-compatible endpoint, cloud or local (a local one needs no key)
        fn = ((lambda system, msgs, specs: _compat_chat(p, system, msgs, specs)) if chat else
              (lambda system, user: _compat(p, system, user, web)))
    fn.prof = p
    return fn


# ---- A451: PROFILES -- any AI she has a key for, and a local model, switched from the Jarvis page ---------------------
# keys/profiles.json (git-ignored like every key file; read per call, never cached, logged or returned):
#   {"active": "<name>" | null,
#    "profiles": [{"name": "ollama qwen", "kind": "openai_compat", "base_url": "http://localhost:11434/v1",
#                  "model": "qwen3:14b", "key": null, "tools": "auto", "vision": false, "timeout_s": 180,
#                  "max_tokens": 4000, "budget": 8000, "capped": false}, ...]}
#   kind     gemini (native function calling) · claude (native tool use) · openai_compat (base_url + model + optional key:
#            OpenRouter, DeepSeek, Groq, Together, Mistral, xAI, Gemini's /openai, Ollama, LM Studio, llama.cpp, vLLM)
#   tools    native (the provider's own tool calls) · text (the model asks with ONE JSON object {"tool", "args"}: any model
#            that can write JSON) · auto (openai_compat: native first; an endpoint that refuses `tools` is asked in text)
#   vision   may it be sent her screen; off -> the ask goes without the snapshot and says so
#   budget   characters of board + conversation per turn (a small local context: the board is trimmed, the tools fetch detail)
#   capped   does keys/cap.json's daily cap count it (default: yes, except a local base_url)
# Today's key files stay as implicit profiles named ai / claude / gemini, in that old order when `active` names nothing.
PROFILES = "profiles.json"
KINDS = ("gemini", "claude", "openai_compat")
RESERVED = ("ai", "claude", "gemini", "engine", "injected")
LOCAL_RX = re.compile(r"^https?://(localhost|127\.\d+\.\d+\.\d+|\[::1\]|0\.0\.0\.0|host\.docker\.internal)([:/]|$)", re.I)
NAME_RX = re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._\-]{0,39}")
URL_RX = re.compile(r"https?://[A-Za-z0-9.\-\[\]:]+(/[A-Za-z0-9._\-/]*)?")
PMODEL_RX = re.compile(r"[A-Za-z0-9._\-/:@]{1,120}")          # OpenRouter's vendor/model:tag, Ollama's model:size
BUDGET, LOCAL_BUDGET = 24000, 8000    # [I] characters of board + conversation per turn (about 6k / 2k tokens)
LOCAL_TIMEOUT_S = 180                 # [I] a local model on her laptop needs the room
_TOOLMODE = {}                        # (profile name, model) -> "text" once an `auto` endpoint refused native tools (this process)


def _int(v, lo, hi, default):
    try:
        return max(lo, min(hi, int(v)))
    except (TypeError, ValueError):
        return default


def _prof(p):
    """A stored profile -> the full one, every default filled."""
    kind = p.get("kind")
    local = kind == "openai_compat" and bool(LOCAL_RX.match(str(p.get("base_url") or "")))
    tools = "text" if p.get("tools") is False else p.get("tools")
    return {"name": str(p.get("name")), "kind": kind, "base_url": p.get("base_url") or None,
            "model": p.get("model") or {"gemini": GEMINI_MODEL, "claude": MODEL}.get(kind), "key": p.get("key") or None,
            "tools": tools if tools in ("native", "text", "auto") else "auto" if kind == "openai_compat" else "native",
            "vision": bool(p["vision"]) if p.get("vision") is not None else not local,
            "timeout_s": _int(p.get("timeout_s"), 5, 1200, PHONE_TIMEOUT_S if p.get("phone") else LOCAL_TIMEOUT_S if local else TIMEOUT_S),
            "max_tokens": _int(p.get("max_tokens"), 200, 32000, PHONE_MAX_TOKENS if p.get("phone") else MAX_TOKENS),
            "budget": _int(p.get("budget"), 2000, 200000, LOCAL_BUDGET if local else BUDGET),
            "capped": bool(p["capped"]) if p.get("capped") is not None else not (local or p.get("phone")), "local": local,
            "phone": bool(p.get("phone"))}


def _saved():
    """keys/profiles.json -> (active name or None, [profiles]); no file -> (None, [])."""
    raw = _read(PROFILES)
    if not raw:
        return None, []
    try:
        d = json.loads(raw)
        return d.get("active") or None, [_prof(p) for p in d.get("profiles") or ()
                                         if isinstance(p, dict) and p.get("kind") in KINDS and p.get("name")]
    except (ValueError, AttributeError, TypeError):
        raise _Fallback("keys/profiles.json unreadable") from None


def _implicit():
    """Today's key files as profiles, in their old order: keys/ai.json, keys/anthropic.txt, keys/gemini.txt."""
    out = []
    raw = _read("ai.json")
    if raw:
        try:
            cfg = json.loads(raw)
            assert cfg.get("base_url") and cfg.get("model")
            out.append(dict(_prof(dict(cfg, name="ai", kind="openai_compat")), implicit=True))
        except (ValueError, AssertionError, AttributeError):
            out.append({"name": "ai", "bad": "keys/ai.json unreadable", "implicit": True})
    key = _read("anthropic.txt")
    if key:
        out.append(dict(_prof({"name": "claude", "kind": "claude", "key": key}), implicit=True))
    key = _read("gemini.txt")
    if key:
        out.append(dict(_prof({"name": "gemini", "kind": "gemini", "key": key, "model": _read("gemini_model.txt")}), implicit=True))
    return out


def _active():
    """The profile the voice asks now, or None (the engine's own lines)."""
    act, saved = _saved()
    imp = _implicit()
    return (next((x for x in saved + imp if x["name"] == act), None) if act else None) or (imp[0] if imp else saved[0] if saved else None)


def _public(p):
    return {k: p.get(k) for k in ("name", "kind", "base_url", "model", "tools", "vision", "timeout_s", "max_tokens", "budget",
                                  "capped", "local", "phone")} | {"has_key": bool(p.get("key")), "implicit": bool(p.get("implicit")),
                                                         "bad": p.get("bad")}


def _store(active, profiles):
    os.makedirs(KEYS, exist_ok=True)
    keep = ("name", "kind", "base_url", "model", "key", "tools", "vision", "timeout_s", "max_tokens", "budget", "capped", "phone")
    with open(os.path.join(KEYS, PROFILES), "w", encoding="utf-8") as f:
        json.dump({"active": active, "profiles": [{k: p.get(k) for k in keep} for p in profiles]}, f, indent=1)


def profile_op(doc, provider=None):
    """POST /api/jarvis/key with an `op` (A451, the page's profile manager) -> key_status() (+ `test`), or {ok: false, why}.
      save      {"profile": {name, kind, base_url, model, key, tools, vision, timeout_s, max_tokens, budget, capped}, "use": bool}
                an edit that sends no key keeps the stored one; a local base_url needs none
      remove    {"name"}        activate  {"name"} ("" = the old order over the key files)        test  {"name"} (default: active)
    A key is shape-checked, written once and never returned, logged or echoed."""
    try:
        op = doc.get("op")
        act, saved = _saved()
        if op == "save":
            p = doc.get("profile") if isinstance(doc.get("profile"), dict) else {}
            name, kind = " ".join(str(p.get("name") or "").split()), p.get("kind")
            url, model, key = str(p.get("base_url") or "").strip(), str(p.get("model") or "").strip(), str(p.get("key") or "").strip()
            old = next((x for x in saved if x["name"] == name), None)
            if not NAME_RX.fullmatch(name) or name.lower() in RESERVED:
                return {"ok": False, "why": "name: 1-40 letters, digits, space . _ - (not ai / claude / gemini: those are the key files)"}
            if kind not in KINDS:
                return {"ok": False, "why": "kind is gemini, claude or openai_compat"}
            if kind == "openai_compat" and not URL_RX.fullmatch(url):
                return {"ok": False, "why": "base_url: http(s)://host[:port]/v1 (Ollama: http://localhost:11434/v1)"}
            if model and not PMODEL_RX.fullmatch(model) or (kind == "openai_compat" and not model):
                return {"ok": False, "why": "model: the provider's model name (letters, digits, . _ - / : @)"}
            if key and not KEY_RX.fullmatch(key):
                return {"ok": False, "why": "that does not look like a key: one line, 20-300 characters, no spaces"}
            key = key or (old or {}).get("key")
            if kind != "openai_compat" and not key:
                return {"ok": False, "why": f"{kind} needs a key"}
            new = _prof(dict(p, name=name, kind=kind, base_url=url or None, model=model or None, key=key))
            saved = [x for x in saved if x["name"] != name] + [new]
            _store(name if doc.get("use") or act == name else act, saved)
        elif op == "remove":
            name = str(doc.get("name") or "")
            if not any(x["name"] == name for x in saved):
                return {"ok": False, "why": f"no saved profile named {name[:40]} (a key file is removed with its own remove)"}
            _store(None if act == name else act, [x for x in saved if x["name"] != name])
        elif op == "activate":
            name = str(doc.get("name") or "")
            if name and not any(x["name"] == name for x in saved + _implicit()):
                return {"ok": False, "why": f"no profile named {name[:40]}"}
            _store(name or None, saved)
        elif op == "test":
            return dict(key_status(), test=test_profile(doc.get("name"), provider))
        elif op == "models":                         # A456: FIND MODELS -- the provider's own list, so she never types a model name
            url = str(doc.get("base_url") or "").strip().rstrip("/")
            key = str(doc.get("key") or "").strip()
            if url and not url.endswith("/v1") and "/v1" not in url and "/openai" not in url:
                url += "/v1"                         # most providers: https://host/v1 -- she may paste the bare host
            if not URL_RX.fullmatch(url):
                return {"ok": False, "why": "paste the provider's address first (it looks like https://something/v1)"}
            if key and not KEY_RX.fullmatch(key):
                return {"ok": False, "why": "that does not look like a key: one line, 20-300 characters, no spaces"}
            try:
                ids = _list_models(url, key)
            except Exception as e:                   # noqa: BLE001 -- its class and status, never its text (never the key)
                return {"ok": False, "why": f"the provider did not give a model list — {_why(e)} (check the address and key)"}
            return {"ok": True, "base_url": url, "models": ids}
        elif op == "auto":                           # A460: paste a key -> provider, best model, tested, saved, in use
            ex = doc.get("extra") if isinstance(doc.get("extra"), dict) else {}
            return auto_connect(doc.get("key"), doc.get("base_url"), doc.get("name"), provider,
                                {k: bool(v) for k, v in ex.items() if k in ("phone",)})
        else:
            return {"ok": False, "why": "op is save, remove, activate, test, models or auto"}
        return key_status()
    except _Fallback as e:
        return {"ok": False, "why": str(e)}


def _list_models(url, key):
    """GET <url>/models -> the model ids (sorted, <= 300). Raises on any failure."""
    req = urllib.request.Request(url.rstrip("/") + "/models", headers={"Authorization": f"Bearer {key or 'none'}",
                                                                      "Accept": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.loads(r.read())
    ids = [m.get("id") for m in (d.get("data") if isinstance(d, dict) else d) or () if isinstance(m, dict) and m.get("id")]
    return sorted(set(map(str, ids)))[:300]


# A460 (her "why can't the UI find the model himself, or the best available for free"): a key's own prefix names its provider.
# A key with no known prefix is NEVER tried on other providers (that would hand her key to companies it does not belong to):
# she taps the provider's tile instead, and the model is still found for her.
KEY_PREFIX = (("AIza", "gemini auto", "gemini", None), ("sk-ant-", "claude auto", "claude", None),
              ("sk-or-", "openrouter", "openai_compat", "https://openrouter.ai/api/v1"),
              ("gsk_", "groq", "openai_compat", "https://api.groq.com/openai/v1"),
              ("rc_", "runcrate", "openai_compat", "https://api.runcrate.ai/v1"),
              ("xai-", "xai", "openai_compat", "https://api.x.ai/v1"),
              ("nvapi-", "nvidia", "openai_compat", "https://integrate.api.nvidia.com/v1"))   # A498
NOT_CHAT = re.compile(r"embed|whisper|tts|speech|audio|transcri|image|dall|flux|diffusion|sdxl|guard|moderat|rerank|ocr|"
                      r"clip\b|-vision-only", re.I)
AUTO_TRIES = 3                # [I] models tested before giving up


def _rank(mid):
    """The best-first key for a model id: free-tagged first, then the biggest (the largest NNb in its name), then a chat /
    instruct build. ponytail: names only; a provider's own catalogue (context, tool support) would rank better."""
    m = mid.lower()
    size = max([float(x) for x in re.findall(r"(\d+(?:\.\d+)?)b(?![a-z])", m)] or [0.0])
    return (":free" in m or m.endswith("-free"), size, bool(re.search(r"instruct|chat|-it\b", m)))


def auto_connect(key, base_url=None, name=None, provider=None, extra=None):
    """Paste a key (and, for a key with no known prefix, the tile's address) -> the provider's model list, the best few
    tried in turn until one answers with tool calls, saved and made active -> key_status() + auto {provider, model, test,
    tried}. Gemini / Claude keys need no list: their default model, tested. The key is never returned or logged."""
    key = str(key or "").strip()
    if not KEY_RX.fullmatch(key):
        return {"ok": False, "why": "paste the whole key: one line, 20-300 characters, no spaces"}
    hit = next((x for x in KEY_PREFIX if key.startswith(x[0])), None)
    if hit:
        _, nm, kind, url = hit
    elif base_url:
        nm, kind, url = (str(name or "").strip().lower() or "my ai"), "openai_compat", str(base_url).strip().rstrip("/")
    else:
        return {"ok": False, "why": "I can't tell which company this key is from, and I won't try it on others (that would give "
                                    "your key away). Tap your provider's tile below, or Other with its address."}
    if kind != "openai_compat":
        r = profile_op({"op": "save", "use": True, "profile": {"name": nm, "kind": kind, "key": key}})
        if not r.get("ok"):
            return r
        t = test_profile(nm, provider)
        return dict(key_status(), auto={"provider": nm, "model": None, "test": t, "tried": []})
    try:
        ids = _list_models(url, key)
    except Exception as e:                           # noqa: BLE001
        return {"ok": False, "why": f"{nm} did not accept the key or gave no model list — {_why(e)}"}
    best = sorted((m for m in ids if not NOT_CHAT.search(m)), key=_rank, reverse=True)[:AUTO_TRIES]
    if not best:
        return {"ok": False, "why": f"{nm} listed no chat model for this key"}
    tried, t = [], None
    for m in best:
        r = profile_op({"op": "save", "use": True, "profile": dict({"name": nm, "kind": "openai_compat", "base_url": url, "model": m,
                                                                    "key": key, "tools": "auto"}, **(extra or {}))})
        if not r.get("ok"):
            return r
        t = test_profile(nm, provider)
        tried.append(m)
        if t.get("ok") and t.get("tools") in ("native", "text"):
            break
    if t and t.get("vision") is False:               # it cannot see: 👁 then says so instead of failing every look
        profile_op({"op": "save", "use": True, "profile": dict({"name": nm, "kind": "openai_compat", "base_url": url,
                                                                "model": tried[-1], "tools": "auto", "vision": False}, **(extra or {}))})
    return dict(key_status(), auto={"provider": nm, "model": tried[-1], "test": t, "tried": tried})


TEST_SPEC = [{"name": "echo", "description": "Echo one word back.",
              "parameters": {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"]}}]
TINY_JPEG = ("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDACgcHiMeGSgjISMtKygwPGRBPDc3PHtYXUlkkYCZlo+AjIqgtObDoKrarYqMyP/L2u71////m8H///"
             "/6/+b9//j/2wBDASstLTw1PHZBQXb4pYyl+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj4+Pj/wAARCAAQ"
             "ABADASIAAhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhBy"
             "JxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKT"
             "lJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEAAwEBAQEBAQEBAQAAAA"
             "AAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSExBhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRom"
             "JygpKjU2Nzg5OkNERUZHSElKU1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3uLm6wsPExc"
             "bHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwDZooooA//Z")      # a 16x16 white jpeg: the vision check's snapshot


def test_profile(name=None, provider=None):
    """TEST CONNECTION: at most three tiny calls to a profile (default: the active one) -> {ok, profile, tools: native | text
    | none, vision: true | false | "off", why}. A failure is its class and HTTP status, never its text (never the key).
    Not counted against the daily cap. `provider` (tests) is a chat fn used in place of the profile's."""
    out = {"ok": False, "profile": None, "tools": None, "vision": None, "why": None}
    try:
        p = _active() if not name else next((x for x in _saved()[1] + _implicit() if x["name"] == name), None)
        if p is None or p.get("bad"):
            return dict(out, why=(p or {}).get("bad") or (f"no saved profile named {str(name)[:40]}: save it first" if name
                                                          else "no profile to test (add one, or set a key)"))
        out["profile"] = p["name"]
        chat = provider or _fn(p, chat=True)
        sysm, ask = "You are a connection test. Do exactly what is asked.", "Call the echo tool with the word OK."
        if p["tools"] != "text":
            try:
                r = chat(sysm, [{"role": "user", "text": ask}], TEST_SPEC)
                out.update(ok=True, tools="native" if r.get("calls") else None)
            except Exception as e:                   # noqa: BLE001
                out["why"] = _why(e, p["name"])
                if not _no_tools(e):
                    return out
        if out["tools"] is None:                     # the text protocol: any model that can write one JSON object
            try:
                r = chat(sysm + _text_note(TEST_SPEC), [{"role": "user", "text": ask}], [])
                out.update(ok=True, why=None, tools="text" if _text_call(r.get("text")) else "none")
            except Exception as e:                   # noqa: BLE001
                return dict(out, why=_why(e, p["name"]))
        if not p["vision"]:
            out["vision"] = "off"
        else:
            try:
                chat(sysm, [{"role": "user", "text": "Reply with the single word OK.", "image": TINY_JPEG}], [])
                out["vision"] = True
            except Exception as e:                   # noqa: BLE001
                out.update(vision=False, why=f"vision: {_why(e, p['name'])}")
        return out
    except _Fallback as e:
        return dict(out, why=str(e))
    except Exception as e:                           # noqa: BLE001
        return dict(out, why=_why(e))


def _no_tools(e):
    """An endpoint that refuses the `tools` field answers 4xx (not auth / rate) or 501: the text protocol can still work."""
    return getattr(e, "code", None) in (400, 404, 415, 422, 501) or getattr(e, "status_code", None) in (400, 404, 415, 422, 501)


def _text_note(specs):
    """THE TEXT PROTOCOL's instructions for a model with no native tool calling: the catalogue, and how to ask."""
    rows = []
    for s in specs:
        pr = (s.get("parameters") or {}).get("properties") or {}
        req = (s.get("parameters") or {}).get("required") or []
        rows.append(f"- {s['name']}({', '.join(k if k in req else k + '?' for k in pr)}): {s['description']}")
    return ("\n\nTOOLS (text protocol). To look something up or act, reply with ONLY one JSON object and nothing else:\n"
            '{"tool": "<name>", "args": {...}}\nYou get the result back as TOOL RESULT, then ask for another tool the same way '
            "or write your final answer as plain text (never JSON). One tool per reply.\n" + "\n".join(rows))


def _text_call(text):
    """A text-protocol reply -> {"id": None, "name", "args"} when it IS one JSON object naming a tool (bare, in a ``` fence, or
    after a line of prose), else None (it is the answer)."""
    t = _unthink(text)
    m = re.search(r"\{.*\}", t, re.S)
    if not m or '"tool"' not in m[0] or len(t) - len(m[0]) > 200:
        return None
    try:
        d = json.loads(m[0])
    except ValueError:
        return None
    if not isinstance(d, dict) or not isinstance(d.get("tool"), str):
        return None
    return {"id": None, "name": d["tool"], "args": d["args"] if isinstance(d.get("args"), dict) else {}}


# ---- A451: one ROUND of a tool-using conversation, per provider. The messages are neutral:
#   {"role": "user", "text", "image"?} · {"role": "assistant", "text", "calls", "raw"} · {"role": "tool", "results": [{id, name, text}]}
# `raw` is the provider's own assistant turn, sent back verbatim (Gemini's thought signatures, Claude's thinking blocks).

def _gemini_chat(key, system, msgs, specs, p=None):
    p = p or {}
    model = p.get("model") or _read("gemini_model.txt") or GEMINI_MODEL
    contents = []
    for m in msgs:
        if m["role"] == "user":
            contents.append({"role": "user", "parts": [{"text": m["text"]}]
                             + ([{"inline_data": {"mime_type": "image/jpeg", "data": m["image"]}}] if m.get("image") else [])})
        elif m["role"] == "assistant":
            contents.append(m.get("raw") or {"role": "model", "parts": [{"text": m.get("text") or ""}]})
        else:
            contents.append({"role": "user", "parts": [{"functionResponse": dict(
                {"name": r["name"], "response": {"result": r["text"]}}, **({"id": r["id"]} if r.get("id") else {}))}
                for r in m["results"]]})
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents}
    if specs:
        body["tools"] = [{"functionDeclarations": specs}]
    d = _gemini_post(key, model, body, p.get("timeout_s") or TIMEOUT_S)
    um = d.get("usageMetadata") or {}
    parts = ((d["candidates"][0].get("content") or {}).get("parts")) or []
    calls = [{"id": x["functionCall"].get("id"), "name": x["functionCall"].get("name"), "args": x["functionCall"].get("args") or {}}
             for x in parts if isinstance(x.get("functionCall"), dict)]
    return {"text": _join(x.get("text", "") for x in parts if not x.get("thought")), "calls": calls,
            "raw": {"role": "model", "parts": parts}, "in": um.get("promptTokenCount"), "out": um.get("candidatesTokenCount")}


def _claude_chat(anthropic, key, system, msgs, specs, effort, p=None):
    p = p or {}
    conv = []
    for m in msgs:
        if m["role"] == "user":
            conv.append({"role": "user", "content": ([{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                                                                   "data": m["image"]}},
                                                      {"type": "text", "text": m["text"]}] if m.get("image") else m["text"])})
        elif m["role"] == "assistant":
            conv.append({"role": "assistant", "content": m.get("raw") or m.get("text") or ""})
        else:
            conv.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": r["id"], "content": r["text"]}
                                                     for r in m["results"]]})
    kw = {"model": p.get("model") or MODEL, "max_tokens": p.get("max_tokens") or MAX_TOKENS, "output_config": {"effort": effort},
          "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}], "messages": conv}
    if specs:
        kw["tools"] = [{"name": s["name"], "description": s["description"], "input_schema": s["parameters"]} for s in specs]
    with anthropic.Anthropic(api_key=key, base_url=CLAUDE_URL, timeout=p.get("timeout_s") or TIMEOUT_S, max_retries=1) as client:
        r = client.messages.create(**kw)
    if r.stop_reason == "refusal":
        raise _Fallback("refused")
    if r.stop_reason not in ("end_turn", "stop_sequence", "tool_use"):
        raise _Fallback(str(r.stop_reason))
    u = r.usage
    tin = sum(getattr(u, k, None) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    blocks = list(r.content)
    return {"text": _join(b.text for b in blocks if b.type == "text"),
            "calls": [{"id": b.id, "name": b.name, "args": b.input or {}} for b in blocks if b.type == "tool_use"],
            "raw": blocks, "in": tin, "out": getattr(u, "output_tokens", None)}


def _compat_chat(cfg, system, msgs, specs):
    """An OpenAI-compatible chat API (cloud or local: OpenRouter, DeepSeek, Groq, Ollama, LM Studio, llama.cpp, vLLM ...) with
    the standard `tools` / `tool_calls` function calling; with no specs it is a plain chat round (the text protocol)."""
    conv = [{"role": "system", "content": system}]
    for m in msgs:
        if m["role"] == "user":
            conv.append({"role": "user", "content": ([{"type": "text", "text": m["text"]}, {"type": "image_url", "image_url": {
                "url": "data:image/jpeg;base64," + m["image"]}}] if m.get("image") else m["text"])})
        elif m["role"] == "assistant":
            conv.append(m.get("raw") or {"role": "assistant", "content": m.get("text") or ""})
        else:
            conv += [{"role": "tool", "tool_call_id": r["id"], "content": r["text"]} for r in m["results"]]
    body = {"model": cfg["model"], "max_tokens": cfg.get("max_tokens") or MAX_TOKENS, "messages": conv}
    if specs:
        body["tools"] = [{"type": "function", "function": s} for s in specs]
    req = urllib.request.Request(cfg["base_url"].rstrip("/") + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {cfg.get('key') or 'none'}", "User-Agent": UA,
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=cfg.get("timeout_s") or TIMEOUT_S) as r:
        d = json.loads(r.read())
    u, msg = d.get("usage") or {}, d["choices"][0]["message"]
    calls = []
    for c in msg.get("tool_calls") or ():
        f = c.get("function") or {}
        try:
            args = json.loads(f.get("arguments") or "{}")
        except ValueError:
            args = {}
        calls.append({"id": c.get("id"), "name": f.get("name"), "args": args if isinstance(args, dict) else {}})
    return {"text": _unthink(msg.get("content")), "calls": calls, "raw": msg if calls else None, "in": u.get("prompt_tokens"),
            "out": u.get("completion_tokens")}


def _why(e, name=None):
    """An exception -> its class name (and HTTP status), NEVER its text: a message or repr can carry the key or its bytes."""
    code = getattr(e, "status_code", None) or getattr(e, "code", None)
    cls = type(e).__name__ + (f" {code}" if isinstance(code, int) else "")
    return f"{name} call failed — {cls}" if name else cls


def _run(kind, idx, src, q, user, fall, effort, provider, max_lines, web=False, blocked=None, system=None, allow=None,
         loop=None, tools=None, no_digits=False, tail=None, pick=None, cut=None):
    """Pick, cap, call, fence, log -> the result dict. Every failure on the way (the key file, the pick, the cap read, the
    call, the fence) is a why inside the one try; nothing raises out of here. `system` (the analyst's, A445) replaces PREFIX
    with its own fence (ASK_CHARS, ASK_ORDER); `allow` is extra text whose numbers may be quoted (the day's conversation;
    a callable is read AFTER the call: the tool results of this turn, A451). `loop` (A451, the agent): called with the
    provider's chat function in place of the one call; `tools` is the list it fills with what it looked at (the row and
    the result carry it). One row per ask, however many rounds the loop took.
    `no_digits` (A491, the phone): a reply that passed the fence but writes any digit is thrown away; `tail` is code's own
    lines, appended to a reply that passed (never to a fallback). `cut` (an ask): None = she is in a trade when the card
    says so (_in_trade); False = the caller knows she is in none; a callable = she is in one, and it gives what may be
    quoted beside the plan's own lines (the agent: her marked trades' one voice, this turn's tool results)."""
    name, tin, tout, text, free, hop = "engine", None, None, "", False, []
    tag = _TAG.pop(threading.get_ident(), None)      # what the server knows of this call (asked, its kind on the card)
    try:
        if blocked:
            raise _Fallback(blocked)
        who, fn = ("injected", provider) if provider else _pick(effort, web, chat=True) if loop else (pick or _pick)(effort, web)
        if who == "engine":
            raise _Fallback(fn)
        free = not getattr(fn, "prof", {}).get("capped", True)      # A451: a local profile is not counted (its flag)
        if kind != "ask" and getattr(fn, "prof", {}).get("phone"):   # A477: speak()'s change talk skipped _phone's guard
            raise _Fallback("phone mode answers your questions only (his own talk would block the phone)")
        if kind != "ask" and time.time() < _REST["until"]:          # A452: after a 429 his own talk rests; her asks still try
            raise _Fallback("resting — the AI's rate limit was hit, back shortly")
        if _calls_today() >= _cap() - (0 if kind == "ask" else ASK_RESERVE) and not free:   # ponytail: two threads can pass together
            raise _Fallback("cap reached" if kind == "ask" else f"cap reached ({ASK_RESERVE} kept for her asks)")
        name = who                                   # from here on the provider was asked: the row counts against the cap
        chain = [(who, fn)] + ([] if provider else _backups(who, effort, web, bool(loop)))
        for j, (nm, f) in enumerate(chain):          # A462: a failing AI hands the ask to her next saved AI, never silence
            name = nm
            try:
                out = loop(f) if loop else f(system or PREFIX, user)
                break
            except Exception as e:                   # noqa: BLE001
                if j == len(chain) - 1 or not _hop(e):
                    raise
                hop.append(f"{nm} failed ({_why(e)})")
        if hop:
            hop.append(f"{name} answered")
        text, tin, tout = out if isinstance(out, tuple) else (out, None, None)
        look = bool(_tx(user)[1])                    # A449: her screen rode along -> its readings stand on [chart] lines
        extra = allow() if callable(allow) else allow
        why = (fence(text, src, f"{q or ''}\n{extra or ''}", max_lines, look, ASK_CHARS, AGENT_ORDER if loop else ASK_ORDER, "[chart]")
               if system
               else fence(text, src, q, max_lines, web))
        if not why and kind == "partner":
            why = _cut_why(text, None if callable(fall) else fall)
        if not why and kind == "ask" and (callable(cut) or cut is None and _in_trade(src)):   # her own ask in a trade:
            why = CUT_WHY if _cut(text, _own_words(src, cut() if callable(cut) else ()), ASK_CUT) else None   # held in code too
        if not why and no_digits and re.search(r"\d", text):        # A491: the phone garbles digits -- code prints the numbers
            why = "fence: the phone wrote a number"
    except _Fallback as e:
        why = str(e)
    except Exception as e:                           # noqa: BLE001 -- any error is a fallback; its class names it, never its text
        why = _why(e, None if name == "engine" else name)
        if (getattr(e, "status_code", None) or getattr(e, "code", None)) == 429:   # A452: her free key's limit
            _REST["until"] = time.time() + REST_S
            why = (f"{name}: rate limit reached (429) — a free key allows only so many calls a minute / day; wait a minute, "
                   "or switch AI in 🔑")
    lines = (fall(why) if callable(fall) else fall) if why else _lines(text) + list(tail or [])   # A491: code's lines under his
    res = {"lines": lines, "provider": name, "fell_back": bool(why), "why": why}
    if hop:
        res["note"] = " → ".join(hop)
    raw = _RAW.pop(threading.get_ident(), None)
    row = {"at": int(time.time()), "t": _now().strftime("%H:%M:%S"), "idx": idx, "kind": kind, "provider": name,
           "in_tokens": tin, "out_tokens": tout, "lines": lines, "fell_back": bool(why), "why": why, "q": q}
    th = _thinking(raw, text) if raw else None
    if th:                                           # A472: his thinking, kept for her and for review
        row["thinking"] = res["thinking"] = th
    if tools is not None:                            # A451: what he looked at, for the page and the evening review
        res["tools"] = row["tools"] = list(tools)
    for k in ("asked", "said"):                      # for the restore after a restart (for_card): when it was asked, and
        if isinstance(tag, dict) and tag.get(k):     # whose talk it is on the card (a watch read is row kind "ask")
            row[k] = str(tag[k])
    if name != "engine" and free:
        row["free"] = True                          # an uncapped (local) profile's row: never counted by _calls_today
    bad = _write(row)
    if bad:
        res["why"] = f"{why} · {bad}" if why else bad
    return res


BACKUP_N = 2                  # [I] A462: saved AIs tried after the active one fails (busy, error, limit, unreachable)


def _hop(e):
    """A failure worth handing to the next AI: any network / HTTP error, a timeout, an SDK error with a status. Not a fence
    or a refusal (those are answers, not outages)."""
    code = getattr(e, "status_code", None) or getattr(e, "code", None)
    return isinstance(e, (urllib.error.URLError, TimeoutError, ConnectionError)) or isinstance(code, int)


def _backups(active, effort, web, chat):
    """Her other saved AIs (then the key files), in her order, after the active one: [(name, fn)], at most BACKUP_N."""
    try:
        pool = _saved()[1] + _implicit()
    except _Fallback:
        return []
    out = []
    for p in pool:
        if len(out) >= BACKUP_N or p.get("bad") or p["name"] == active or p["name"] in (n for n, _ in out):
            continue
        try:
            out.append((p["name"], _fn(p, effort, web, chat)))
        except _Fallback:
            continue
    return out


def _analyst():
    """Her analyst prompt: the text between the two --- lines of ANALYST-PROMPT.md, read per ask (her edits land without a
    restart); None when the file or its lines are missing (the old 3-line voice answers then)."""
    try:
        with open(ANALYST, encoding="utf-8") as f:
            parts = f.read().split("\n---\n")
    except OSError:
        return None
    return parts[1].strip() or None if len(parts) >= 3 else None


def _history(day=None):
    """The day's last HISTORY asks the voice answered (her question, its lines): the conversation the analyst continues."""
    rows = [r for r in _rows(day) if r.get("kind") in ("ask",) + OWN and not r.get("fell_back") and r.get("q")][-HISTORY:]
    return "\n".join((f"{str(r.get('t') or '')[:5]} YOU SPOKE UP ({r['kind']})" if r["kind"] in OWN else
                      f"{str(r.get('t') or '')[:5]} SHE: {r['q']}") + "\nYOU: " + " / ".join((r.get("lines") or [])[:AGENT_LINES]) for r in rows)   # A502: a day read's tail does not ride into later asks


def _guard(card, e):
    """The last door: an error outside _run still answers with the engine's lines."""
    return {"lines": engine_lines(card), "provider": "engine", "fell_back": True, "why": _why(e)}


LOOK_NOTE = ("\n\nHER SCREEN: a snapshot of the chart window she is looking at is attached. Read it together with the BOARD: "
             "what the chart shows (structure, where price is against her bands / VWAP / levels drawn, the latest candles), and "
             "whether it agrees with the board. A number you read off the screenshot goes only on a line that starts with [chart]; "
             "every other line keeps to the board's numbers. If the screenshot is not a chart or is unreadable, say so.")


# ---- A451: THE AGENT -- the analyst with tools (her "he can read our whole tape map dext anything and everything") --------
AGENT_LINES = 14              # [I] a tool-backed answer: Read · Looked at · Story · Pieces · Expectation · Flips · Signal, short cells
PREFETCH = (("plan", {}), ("trade", {}), ("structure", {}), ("futures", {"minutes": 15}), ("flow", {"minutes": 15}),
            ("ladder", {"n": 4}))   # A455 (19 Nov, her free Gemini key hit 429 mid-ask): read in code before the AI is asked
AGENT_ROUNDS = 6              # [I] tool rounds per ask; after them he must answer with what he has
AGENT_CALLS = 4               # [I] tool calls honoured in one round
AGENT_RETRY = 1               # [I] one rewrite when the fence throws a reply away (the check's name is handed back, never a number)
OWN = ("partner", "signal", "quiet")          # the kinds he speaks up with on his own (the day's conversation carries them)
QUIET_EVERY = 30              # [I] minutes of him saying nothing before a quiet-market read
QUIET_MAX = 6                 # [I] quiet reads a day
QUIET_FROM, QUIET_TO = "09:45", "15:00"       # [I] not in the opening wiggle, and her no-new-trade rule after 15:00
PARTNER_GAP = 10              # [I] minutes between two in-trade reads
AGENT_ORDER = re.compile(r"\b(?:buy|sell)\s+(?:it\s+)?now\b|\borders?\b(?!\s+(?:flow|book))|\bplac(?:e|es|ed|ing)\b|\bsquare[\s-]*off\b|\bexit\s+now\b|"
                         + SIZE + r"|\bgo(?:ing)?\s+(?:long|short)\b", re.I)
# ASK_ORDER, but a SIZE is one or two digits of lots ("3 lots", "5 lots"): the tools speak order flow in lots ("delta -1,954
# lots"), which he must be able to quote; a flow under 100 lots is noise she does not want named anyway [I]
AGENT_FENCE = ("\n\nCode checks your reply (THE FENCE): at most 14 lines of at most 320 characters, plain text, no markdown; "
               "only numbers that appear in the BOARD JSON, her question, EARLIER TODAY or a TOOL RESULT of this turn, written "
               "as they are written there; a number is digits, never spelled out in words; every price level with s or f; no %, "
               "probability, odds, hit rate or confidence; never 'buy now', 'sell now', 'place', 'order', 'square off', "
               "'exit now' or a number of lots. A failed check throws the whole reply away.")
SIGNAL_Q = ("Her plan's state just changed to {state}: a zone signal is {what}. Use the plan tool, then check what stands "
            "behind it right now: effort inside the leg, the flow at the extreme (a big bar that did not follow through), "
            "call and put writers over the last 5 and 15 minutes, futures OI, room to VWAP. Say what is with it, what is "
            "against it and what could not be checked, as counts. Shallow is a size, never a skip. She decides.")
QUIET_Q = ("Nothing has changed for a while. In at most 4 lines: what is building (which side is writing, futures OI, CVD), "
           "where the fight is (the strikes and levels, s or f), and the one or two things that would end the quiet. If it "
           "is passive (OI flat, no real buying or selling) say so: a range, not a breakout.")
TRIM = ("pushes", "lines", "chips", "self", "watches", "how_much", "where", "cross", "expression", "pause", "mstate", "action",
        "zone", "xstate", "health", "count", "walls", "her_setup", "flow", "signals", "why")   # dropped in this order to fit a budget


def _fit(c, hist, budget):
    """The board and the day's conversation inside a profile's context budget (characters): the board loses its bulkiest
    keys first (the tools fetch that detail), then the conversation its oldest exchange. -> (board json, hist, trimmed keys)."""
    c, cut = dict(c), []
    js = lambda: json.dumps(c, ensure_ascii=False, default=str)  # noqa: E731
    for k in TRIM:
        if len(js()) + len(hist) <= budget:
            break
        if k in c:
            c.pop(k)
            cut.append(k)
    while hist and len(js()) + len(hist) > budget:
        hist = hist.split("\n", 2)[2] if hist.count("\n") >= 2 else ""
    return js(), hist, cut


PHONE_TIMEOUT_S, PHONE_MAX_TOKENS = 900, 2000   # [I] A466: a 4B model on a phone thinks ~4-6 min; max_tokens also sets its app's
                                                 # per-answer limit (max(max_tokens, 180) s)
PHONE_LINES = 8
PHONE_SYSTEM = 'You read the Indian index market\'s story for one options trader, the way an experienced desk reader does.\n\nRULES (hers, tested):\n- Read CHANGES, not levels. "Price is below VWAP" or a trend label is a LEVEL: it never decides by itself.\n- The `changes` section is already computed for you: for each piece (FUT OI, WRITERS, CVD, EFFORT) it says whether the side that was pushing has STOPPED (turned) or is still pushing (still_against).\n- WRITERS decide. A move is ENDING only when the writers have turned too. Other pieces turning without the writers = "turning signs, not confirmed yet".\n- Two or more pieces turned INCLUDING the writers = the move is ending. None turned = the move continues.\n- Signs: calls added = capping above (bearish). Calls STOPPING after adding = bearish pressure fading. Puts added = defending below (bullish). Short covering = bullish. Fresh shorts = bearish. Heavy selling with no lower low = sellers absorbed (bullish).\n- The DIRECTION comes from the DATA, never from the examples: `changes.toward_up` is about a DOWN move (sellers, call writers) that may be ending; `changes.toward_down` is about an UP move (buyers, put writers) that may be ending. Write every line, the Cancel line too, for the DATA\'s direction.\n\nRECIPE (follow it in order, one short line each, starting with these labels, no numbering):\nBefore: who pushed in the earlier blocks?\nNow: what changed in the LAST block and in `changes`?\nWriters: did they turn?\nStory: one sentence.\nRead: CONTINUING, TURNING (not confirmed), or ENDING.\nCancel: what would cancel it.\n\nEXAMPLE A (continuation): earlier blocks fresh shorts, calls added +40L, delta -1,500. Last block: fresh shorts again, calls +12L. changes.toward_up: turned [], still_against [WRITERS, FUT OI, CVD].\nBefore: sellers pushed, call writers capped.\nNow: same again, nothing turned. \nWriters: still adding calls, no turn. \nStory: sellers still in charge and writers still capping. \nRead: CONTINUING. \nCancel: call writing stops and futures OI turns to short covering.\n\nEXAMPLE B (turn): earlier blocks fresh shorts, calls +45L, a heavy sell bar with no lower low. Last block: short covering, calls +0.3L, puts +2L. changes.toward_up: turned [WRITERS, FUT OI, EFFORT], still_against [CVD].\nBefore: sellers pushed, writers capped.\nNow: shorts covering, call writing stopped, sellers absorbed. \nWriters: turned. \nStory: the push down was absorbed and the writers stopped capping; shorts are leaving. \nRead: ENDING. \nCancel: calls are written again and a new low prints.\n\nEXAMPLE C (an UP move, turning but not confirmed): earlier blocks fresh longs, puts +35L, delta +1,600. Last block: long unwinding, puts +8L. changes.toward_down: turned [FUT OI, CVD], still_against [WRITERS].\nBefore: buyers pushed, put writers defended below.\nNow: longs are leaving and the buying faded, but puts are still being written. \nWriters: still adding puts, no turn. \nStory: the push up is losing its buyers, but the put writers have not stepped back. \nRead: TURNING (not confirmed). \nCancel: fresh longs come back and a new high prints.\n\nUse the DATA only; null = unknown. No percentages, never \'buy now\'/\'sell now\'. f = futures, s = spot.'   # A468: the STORY RECIPE (her rules, writers decide, worked examples); A487: the direction rule + EXAMPLE C (an up move, TURNING)


MEMORY_SYSTEM = ("You read the Indian index market for one options trader, holding the WHOLE DAY in mind like an experienced "
                 "desk reader. You get: the STORY since 09:15 (one line per leg), a JOURNAL (the tool's reading every 30 minutes, "
                 "each made with only what was known then), and NOW (six pieces + the tool's verdict). Her principles: the move is "
                 "the leg; writers decide; a push that does not move price is absorbed; the side that stops first becomes fuel. "
                 "USE THE MEMORY: if the journal shows the same warning before and the leg went on anyway, say so and weigh the "
                 "warning now less; if a read has held all day, weigh it more. You may disagree with the tool's verdict -- say why. "
                 "No percentages or odds, never 'buy now' / 'sell now'; every number exactly as written; f = futures, s = spot. "
                 "Answer in short lines (under 250 characters each), starting with these labels: Day: / Memory: / Now: / Read: / "
                 "Confirm: / Cancel:")
NARRATE_LINES = 14
NARRATE_SYSTEM = ("You narrate an Indian index market day for one options trader from CHAPTERS written by her own tool. Keep every "
                  "number and every reading exactly as the chapters say; add nothing, judge nothing new. Plain words, short lines, "
                  "one line per chapter, EACH LINE UNDER 250 CHARACTERS (split a long chapter into two lines), speak to her as 'you'. No percentages, never 'buy now' / 'sell now'. f = futures, s = spot.")


PHONE_LOOK = (chr(10) * 2 + "HER SCREEN: a chart screenshot is attached. Read its shape (trend, consolidation, where price sits against the "
              "lines drawn). A number you read off the picture goes ONLY on a line that starts with [chart]; every other line keeps "
              "to the DATA's numbers. If the picture and the DATA disagree, trust the DATA and say so. Every line under 250 characters.")

PHONE_WORDS_LINES = 3         # A491: the phone's own lines; code's three lines follow them
PHONE_WORDS_SYSTEM = ("You explain the Indian index market to one options trader, using ONLY the DATA (her tool's story, journal "
                      "and NOW). Answer her QUESTION first: where it is a yes/no question, begin with YES, NO or NOT YET. Then say "
                      "why in plain words: who pushed, what the writers did, whether price followed. At most 3 short lines. Write "
                      "NO digits at all, and no number spelled out in words either: no prices, lots, times or dates. Her screen "
                      "prints the numbers under your words. Never "
                      "write a band name such as u2 or d2: say 'the upper band' or 'the lower band'. Your words "
                      "must agree with the READ line. If it says first sign, the writers stopped, the writers are turning, or a turn "
                      "is forming: begin with NOT YET, say plainly that the writers stopped or are turning against the move, and "
                      "never say they are defending. No percentages, never 'buy now' / 'sell now'.")
# A491 (21 Nov, her "explain in plain words"): on 16 recorded minutes Gemma 4 E4B was clean on words (16 of 16) and put an
# extra digit into numbers ("24,8889f"); so the model writes words and code prints the numbers (NOTEPAD A488-A490) [M]
# A502 (23 Nov, her "teach them how to read the market like you"): code reads the whole day (daybook.dayread); the model only
# words it. A recipe alone taught the big model and not the small one (NOTEPAD A501) [M].
DAYREAD_RX = re.compile(r"\bday\s*read\b|\bwhole\s+day\b|\bstory\s*board\b|\bread\s+the\s+day\b", re.I)
DAYREAD_WORDS_LINES = 4
DAYREAD_EXPIRY = ("\n\nThe DAY READ has an EXPIRY line. Begin your answer with the words EXPIRY DAY, and say plainly that today's "
                  "flow is expiry flow and nothing from it is a rule.")   # A504: given the line, the PS4 never said it (0 of 3) [M]
DAYREAD_WORDS_SYSTEM = ("You are given THE DAY READ her tool wrote: the day's chapters, what they say together, where it stands "
                        "and what would change it. Say it to her in plain words, at most 4 short lines: first what kind of day "
                        "it is and what is driving it, then who controls the move now and whether its own writers still defend "
                        "it, then which of the three things that would change it have happened. Write NO digits at all, and no "
                        "number spelled out in words either: no prices, lots, times or counts. Her screen prints the day read "
                        "under your words. Never write a band "
                        "name such as u2 or d2. Your words must agree with the VERDICT line. No percentages, never 'buy now' / "
                        "'sell now'.")


def _dayread_lines(question, ctx):
    """A502: the code-built day read's lines when her question asks for the day read, else None."""
    if not DAYREAD_RX.search(str(question or "")):
        return None
    import daybook
    dr = daybook.dayread((ctx or {}).get("frame") or {})
    return list(dr["lines"]) if dr.get("ok") else None


def _phone_tail(sh):
    """A491: code's three lines under the phone's words -- the reading sheet's own text, character for character. A piece the
    sheet does not carry says so (absence gets a reason, never a blank)."""
    p = sh.get("pieces") or {}
    pr, fl, rd, gap = p.get("price") or {}, p.get("flow") or {}, sh.get("read") or [], "not on the sheet for this minute"
    return ["PRICE  " + (" · ".join(x for x in (pr.get("state"), pr.get("vwap")) if x) or gap),
            "FLOW   " + (fl.get("state") or gap),
            "TOOL'S READ  " + (rd[-1].replace("VERDICT: ", "") if rd else gap)]


PHONE_BETWEEN = ("First sign", "The writers are turning", "TURN FORMING")     # A491: the sheet's in-between verdicts
PHONE_DEFEND = ("PAUSE", "The up-leg is real", "The down-leg is real")        # A491: verdicts that say the writers still defend
PHONE_NOT_YET = "\n\nBegin your answer with the words NOT YET A TURN."
PHONE_STILL = ("\n\nThe READ says the writers still defend the move: say so, and do not say they are turning, leaning against "
               "it or have stopped.")
PHONE_UNCLEAR = "\n\nBegin your answer with the words NOT CLEAR. The READ is mixed: the pieces do not line up."


def _phone_hint(sh):
    """A491: CODE names the key words for this minute, at the end of her question. On the bench (21 Nov) the phone opened
    'NO.' on every in-between minute whatever the prompt's rule said, and under a 'writers still defend' verdict it twice
    wrote that they were turning; told there, it follows [M]. A mixed verdict opens NOT CLEAR."""
    rd = sh.get("read") or []
    v = rd[-1].replace("VERDICT: ", "") if rd else ""
    return (PHONE_NOT_YET if v.startswith(PHONE_BETWEEN) else PHONE_STILL if v.startswith(PHONE_DEFEND)
            else PHONE_UNCLEAR if v.startswith("Mixed") else "")


def _phone(c, question, ctx, kind, fall, image=None, cut=None):
    """A466 PHONE MODE (her "make phone mode in jarvis with streaming"): a small local model on her phone (Qwen3-4B, 4k
    context, one request at a time) answers HER questions from the tiny day file (daybook compact='tiny', ~570 tokens) and
    a short method prompt, thinking first, streamed; no tool loop. His own talk (narrations, partner, quiet) never goes to
    the phone: it would block her questions -- those get the engine's lines (or her backup AI, which _run tries on failure).
    A491: with the day's memory and no picture the phone writes at most three lines of WORDS (no digits) and code prints
    the sheet's price, flow and read under them. `cut`: _run's own (her ask in a trade), handed through."""
    import daybook
    fall = fall or engine_lines(c)
    if kind != "ask":
        return _run(kind, c.get("idx"), c, question, "", fall, "low", None, ASK_LINES,
                    blocked="phone mode answers your questions only (his own talk would block the phone)")
    dr = _dayread_lines(question, ctx)               # A502: the day read -- his words (no digits), code's lines under them
    if dr:                                           # a refused reply still shows the code's lines: she always gets the read
        data = "\n".join(dr).replace("▼", "DOWN").replace("▲", "UP")
        user = ("QUESTION: " + str(question) + "\n\nDAY READ (written by her tool)\n" + data
                + (DAYREAD_EXPIRY if any(x.startswith("EXPIRY") for x in dr) else ""))   # A504: code names the opening, as A491
        return _run("ask", c.get("idx"), c, question, user, dr, "medium", None, DAYREAD_WORDS_LINES,
                    system=DAYREAD_WORDS_SYSTEM, allow=data, no_digits=True, tail=dr, cut=cut)
    if re.search(r"\bstory\b|what happened|day so far", str(question), re.I):   # A469: the small model NARRATES code's chapters
        st = daybook.story(ctx.get("frame") or {})
        if st.get("ok"):
            data = "\n".join(st["lines"]).replace("▼", "DOWN").replace("▲", "UP")
            user = ("/no_think Tell this day as a short story for her, chapter by chapter, in plain words: who pushed, what the "
                    "writers and futures OI did, which levels broke or held, the big prints. Do NOT change any reading or number. End "
                    "with one line on what the last chapter means now.\n\nCHAPTERS\n" + data)
            return _run("ask", c.get("idx"), c, question, user, fall, "medium", None, NARRATE_LINES, system=NARRATE_SYSTEM, allow=data, cut=cut)
    mem = daybook.memory(ctx.get("frame") or {})        # A472: the day's memory -- story since 09:15, journal, now
    if mem:
        data = mem.replace("▼", "DOWN").replace("▲", "UP")
        try:                                              # A474: "/think" is Qwen's switch; Gemma and others read it as text
            qwen = "qwen" in str((_active() or {}).get("model") or "").lower()
        except _Fallback:
            qwen = False
        user = (("/think " if qwen else "") + "QUESTION: " + str(question) + "\n\n" + data)
        try:                                              # A476: her 👁 screenshot goes to a phone model that can see
            sees = bool((_active() or {}).get("vision", True))
        except _Fallback:
            sees = False
        if image and sees:                               # a small model with a picture AND the whole day garbles its numbers
            short = "\n".join(daybook.sheet_lines(daybook.sheet(ctx.get("frame") or {}))[1:-1]).replace("▼", "DOWN").replace("▲", "UP")
            data = short                                 # (A476 [M]: Gemma E2B wrote '253030f' for 25,303f) -> the sheet only
            user = {"text": ("/think " if qwen else "") + "QUESTION: " + str(question) + "\n\nNOW\n" + short + PHONE_LOOK,
                    "image": image}
            return _run("ask", c.get("idx"), c, question, user, fall, "medium", None, NARRATE_LINES, system=MEMORY_SYSTEM, allow=data, cut=cut)
        sh = daybook.sheet(ctx.get("frame") or {})
        return _run("ask", c.get("idx"), c, question, user + _phone_hint(sh), fall, "medium", None, PHONE_WORDS_LINES,
                    system=PHONE_WORDS_SYSTEM, allow=data, no_digits=True, tail=_phone_tail(sh), cut=cut)   # A491: words; code's numbers
    d = daybook.day(ctx.get("frame") or {}, compact="phone")
    d.pop("state", None)                             # A468: a label is a level -- the small model reads the changes instead
    data = json.dumps(d, ensure_ascii=False, separators=(",", ":"), default=str).replace("▼", "DOWN").replace("▲", "UP")
    user = f"/think {question} Follow the RECIPE.\n\nDATA {data}"
    return _run("ask", c.get("idx"), c, question, user, fall, "medium", None, PHONE_LINES, system=PHONE_SYSTEM, allow=data, cut=cut)


def agent(card, question, ctx, provider=None, image=None, kind="ask", fall=None):
    """THE AGENT: her question (or his own: kind partner / signal / quiet) answered by her analyst prompt WITH TOOLS -> the
    same result dict as speak(), plus `tools` (what he looked at) and `note` (said beside the answer). He looks things up
    himself (jarvis_tools over ctx["frame"]), may draw a line / zone or set a watch through jarvis_cmd's grammar
    (ctx["act"]), and never anything else. The loop: up to AGENT_ROUNDS tool rounds, then the answer; the fence (code) holds
    every number to the board, her question, the day's conversation or a tool result of THIS turn, and hands a thrown-away
    reply back once to be rewritten. The active profile decides how tools are asked for: natively (Gemini, Claude, an
    OpenAI-compatible `tools` endpoint) or by the text protocol (one JSON object), and whether her screen may be sent.
    `provider` (tests, the offline harness) is a chat fn (system, messages, specs) -> {"text", "calls"}. NEVER raises; any
    failure gives `fall` (default: the engine's own lines) with fell_back and a why. No analyst prompt file -> speak()."""
    try:
        import jarvis_tools
        _TAG[threading.get_ident()] = ctx.get("tag") if isinstance(ctx, dict) else None   # _run reads it once, for the row
        c = {k: v for k, v in card.items() if k not in ("voice", "brief")} if isinstance(card, dict) else {}
        an = _analyst()
        if not an:
            return speak(card, question, image=image)
        try:
            ph = None if provider else _active()
        except _Fallback:
            ph = None
        ctx, seen = ctx if isinstance(ctx, dict) else {}, []
        mk, intr = [], kind == "ask" and _in_trade(c)
        if kind == "ask" and callable(ctx.get("trades")):   # HER ASK IN A TRADE: the plan's (the card), or a trade she marked
            ctx = dict(ctx, trades=_once(ctx["trades"]))     # (read once: the trade tool below gets the same list)
            try:
                mk = [m for m in ctx["trades"]() or () if isinstance(m, dict)]
            except Exception:                        # noqa: BLE001 -- the hold record failed (the trade tool says so): not
                intr = True                          # knowing she is flat is not being flat, so the check stands
            intr = intr or bool(mk)
        own = lambda: _voice_words(mk) + [ln for t in seen for ln in str(t).splitlines()]   # noqa: E731 -- quotable in a trade
        if ph and ph.get("phone"):                   # (the phone has no tools: her trade's one voice and the same check)
            return _phone(c, question, ctx, kind, fall or _voice_lines(mk) or None, image, cut=own if intr else False)
        hist, used, note = _history(), [], []
        dr = _dayread_lines(question, ctx) if kind == "ask" else None     # A502: code's day read rides under his words
        sent = {"text": "", "image": image}

        def loop(chat):
            p = getattr(chat, "prof", None) or {}
            mode = _TOOLMODE.get((p.get("name"), p.get("model"))) or p.get("tools") or "native"
            img = image
            if img and not p.get("vision", True):
                img = sent["image"] = None           # the final fence then allows no [chart] line either
                note.append(f"{p.get('name')} can't see: answered without your screen")
            board, h, cut = _fit(c, hist, p.get("budget") or BUDGET)
            text = ("BOARD " + board + ("\n(board trimmed to fit this model: " + ", ".join(cut) + " left out — use the tools)" if cut else "")
                    + "\n\nEARLIER TODAY\n" + (h or "nothing yet") + f"\n\nHER QUESTION: {question}" + (LOOK_NOTE if img else ""))
            done, told = {}, False
            if PREFETCH and ctx.get("frame"):         # A455: the core reads in code first (free): most asks then cost ONE AI call
                pre = []
                for nm, a in PREFETCH:
                    key = json.dumps([nm, a], sort_keys=True, default=str)
                    try:
                        done[key] = jarvis_tools.run(nm, a, ctx)
                    except Exception as e:           # noqa: BLE001 -- a read that fails is said, never a silent hole
                        done[key] = f"{nm}: could not check — {type(e).__name__}"
                    seen.append(done[key])              # 'looked at' stays what HE asked for; these are every ask's
                    pre.append(f"TOOL RESULT {nm}:\n{done[key]}")
                text += ("\n\nALREADY LOOKED UP FOR YOU THIS MINUTE (answer from these when they cover her question; call a tool "
                         "only for something they do not have, e.g. a particular strike, another window, Dext footprint at a price):\n\n"
                         + "\n\n".join(pre))
            msgs = [{"role": "user", "text": text, "image": img}]
            tin = tout = retries = rnd = 0
            while True:
                last = rnd >= AGENT_ROUNDS
                native = mode != "text"
                if last and not told:                # the rounds are spent: he answers with what he has
                    told = True
                    msgs.append({"role": "user", "text": "No more tools this turn: write your final answer now, as plain text."})
                system = an + AGENT_FENCE + ("" if native else _text_note(jarvis_tools.SPECS))
                try:
                    out = chat(system, msgs, jarvis_tools.SPECS if native else [])
                except Exception as e:               # noqa: BLE001 -- an endpoint with no `tools`: the text protocol, once
                    if mode == "auto" and rnd == 0 and _no_tools(e):
                        mode = _TOOLMODE[(p.get("name"), p.get("model"))] = "text"
                        continue
                    raise
                out = out if isinstance(out, dict) else {"text": out}
                tin, tout = tin + (out.get("in") or 0), tout + (out.get("out") or 0)
                reply = _unthink(out.get("text"))
                calls = [] if last else (out.get("calls") or []) if native else [x for x in [_text_call(reply)] if x]
                if calls:
                    rnd += 1
                    res = []
                    for cl in calls[:AGENT_CALLS]:
                        key = json.dumps([cl.get("name"), cl.get("args")], sort_keys=True, default=str)
                        if key not in done:          # the same call twice is answered once (an action is never done twice)
                            done[key] = (_made_up(cl, ctx, json.dumps(c, ensure_ascii=False, default=str)
                                                  + f"\n{question}\n{hist}\n" + "\n".join(seen))
                                         or jarvis_tools.run(cl.get("name"), cl.get("args"), ctx))
                            seen.append(done[key])
                        lab = jarvis_tools.label(cl.get("name"), cl.get("args"))
                        if str(done[key]).startswith("PROPOSED"):
                            lab = "proposed " + lab  # held (jarvis_tools._act): nothing was drawn, and the row says so
                        if lab not in used:          # what HE asked for, even when the up-front read already had it
                            used.append(lab)
                        res.append({"id": cl.get("id"), "name": cl.get("name"), "text": done[key]})
                    if native:
                        msgs += [{"role": "assistant", "text": reply, "calls": calls, "raw": out.get("raw")},
                                 {"role": "tool", "results": res}]
                    else:
                        msgs += [{"role": "assistant", "text": reply},
                                 {"role": "user", "text": "\n\n".join(f"TOOL RESULT {r['name']}:\n{r['text']}" for r in res)
                                  + "\n\nNow ask for another tool with one JSON object, or write your final answer as plain text."}]
                    continue
                why = fence(reply, c, f"{question}\n{hist}\n" + "\n".join(seen), AGENT_LINES, bool(img), ASK_CHARS, AGENT_ORDER, "[chart]")
                bad = [] if why else _cut(reply, fall) if kind == "partner" else _cut(reply, _own_words(c, own()), ASK_CUT) if intr else []
                if bad:                              # in a trade: his own partner read (CUT), and her own ask too (ASK_CUT) --
                    why = CUT_WHY                    # held in code, not by the prompt alone
                if why and retries < AGENT_RETRY:
                    retries += 1
                    msgs += [{"role": "assistant", "text": reply},
                             {"role": "user", "text": f"Code threw that reply away ({why}). Write it again, shorter, quoting only "
                              "numbers exactly as the BOARD or a TOOL RESULT writes them (a level keeps its s or f), no %, no order words."
                              + (CUT_NOTE + _cut_said(bad) if bad else "")}]
                    continue
                return reply, tin or None, tout or None

        res = _run(kind, c.get("idx"), c, question, sent, fall or dr or _voice_lines(mk) or engine_lines(c), "medium", provider,
                   AGENT_LINES, blocked=None if c.get("ok") else "no card", system=an, loop=loop, tools=used,
                   allow=lambda: hist + "\n" + "\n".join(seen), tail=dr, cut=own if intr else False)
        if note:
            res["note"] = " · ".join([x for x in (res.get("note"), *note) if x])
        return res
    except Exception as e:                           # noqa: BLE001
        return _guard(card, e)
    finally:
        _TAG.pop(threading.get_ident(), None)        # never left for the next call on a thread with this number


def _made_up(call, ctx, known):
    """PROPOSED, NOT DRAWN (ctx["hold"]): a level he proposes to her must be a number the BOARD, her question, EARLIER
    TODAY or a TOOL RESULT of this turn already writes -- the fence's own rule for his words, held for the line she is one
    key away from keeping (the proposal's own tool result would otherwise make any level a quotable one) -> the tool's
    answer when it is none of them, else None. Without hold nothing is checked here: his draws are as they were."""
    import jarvis_tools
    a = call.get("args") if isinstance(call.get("args"), dict) else {}
    if not isinstance(ctx.get("hold"), list) or call.get("name") not in jarvis_tools.ACTIONS:
        return None
    lv = [a[k] for k in ("level", "low", "high") if isinstance(a.get(k), (int, float)) and not isinstance(a.get(k), bool)]
    ok = set(_tokens(known + "\n" + json.dumps(ctx.get("drawn"), default=str)))   # (what is on her chart may be removed)
    if all(_norm(f"{v:.10g}") in ok for v in lv):
        return None
    return ("not done: nothing is proposed. A level you propose must be one the BOARD, her question or a TOOL RESULT of this "
            "turn writes, exactly; that level is in none of them. Tell her so, or look the level up first.")


CUT_WHY = "fence: in a trade nothing may read as a cut"
CUT_NOTE = (" She is in a trade and her exits are the plan's own, already on her card: write nothing that tells her to leave "
            "the trade, to take money off or to change her stop. The trade's own line on the BOARD or in a TOOL RESULT may be "
            "quoted exactly as it is written there.")
_CB = r"(?:book|cut|trim|tighten|reduce|exit|protect|get\s+out|take\s+(?:some\s+|part\s+|partial\s+)?profits?)"
_CG = (r"(?:booking|cutting|trimming|tightening|reducing|exiting|protecting|getting\s+out|"
       r"taking\s+(?:some\s+|part\s+|partial\s+)?profits?)")
_CA, _CW = rf"(?:{_CB}|{_CG})", r"(?:[\w'’]+\s+)"
ASK_CUT = re.compile(
    rf"\b(?:you|you'd|i'd|let'?s|(?:i|we|one)\s+(?:would|should|could|might|may|can|will|must))\s+{_CW}{{0,3}}?{_CA}\b"
    rf"|\b(?:ought\s+to|better|best|safer|wiser?|prudent|worth|consider\w*|suggest\w*|recommend\w*|advis\w*|"
    rf"(?:time|want|need|have|try|look|reason|sense|free|call|choice|option|whether|when|where|how)\s+to)\s+{_CW}{{0,2}}?{_CA}\b"
    rf"|(?:^|[.!?;:,—–]\s*|\b(?:and|or|then|but|so|now|just|please|not|never)\s+){_CB}"
    rf"(?=\s+(?:your|the|it|this|that|half|some|part|a|an|out|here|now|at|on|if|when|before|once|early|yet|soon|first|size|"
    rf"profits?|partial\w*|everything|all|more|\d)\b|\s*(?:[.!?;:,—–]|$))"
    rf"|(?:^|[.!?;:,—–]\s*){_CG}\b"
    rf"|\b{_CA}\s+(?:(?:some|half|part|all|most)\s+(?:of\s+)?)?(?:your|my|our|the\s+(?:stop|position|trade|size|rest|half|"
    rf"profits?|gains?|lots?))\b"
    rf"|\btight(?:er|en\w*)?\s+{_CW}{{0,2}}?stop\b|\bstop\s+{_CW}{{0,2}}?tight(?:er|en\w*)?\b"
    rf"|\b(?:mov|rais|lower|trail|pull|bring|shift)(?:e|ing)?\s+{_CW}{{0,2}}?stop\b"
    rf"|\b(?:partial|early|quick)\s+(?:exit|book\w*)\b|\bexit\s+(?:here|now|early)\b", re.I | re.M)
# HER OWN ASK in a trade: CUT's words, but only where they are said TO HER -- after you / I would / let's, after better /
# consider / time to, as an instruction ("Book half.", "and trim the rest", "Booking here ..."), with her position as the
# object ("your", "the stop"), or a stop made tighter or moved. The partner's CUT (any such word at all) threw away the
# market's own description in an answer to her: "call writers reduced their adds", "put writers are protecting 25,200s",
# "the range is tight", "longs exiting", "the order book", "none of the four exits is hit" [I: a net under the prompt's
# rule, not a parser; a sentence that names her and a cut word together is thrown away even when it declines]


def _in_trade(c):
    """She is in a trade as this card knows it: her plan's state is IN TRADE (execute.py's word, exec.state; a PAPER one
    too -- "yours if you took it", as the partner reads it), or the plan's lane is a trade she marked herself."""
    pl = c.get("exec") if isinstance(c, dict) else None
    pl = pl if isinstance(pl, dict) else {}
    ln = pl.get("lane") if isinstance(pl.get("lane"), dict) else {}
    return pl.get("state") == "IN TRADE" or bool(ln.get("her") and ln.get("side") in ("BUY", "SELL") and not ln.get("x"))


def _plan_words(c):
    """What an answer to HER ask in a trade may quote word for word: the fence's own quotable lines (_quotable) and every
    line the plan writes on the card (exec: its line, ticket, path, exits), so "EXITS HIT 0 of 4" stays hers to hear."""
    strs = []
    _leaves(c.get("exec"), strs, [])
    return _quotable(c) + strs


def _once(fn):
    """fn, called once: every later call gets the same answer (or the same failure)."""
    box = []

    def get():
        if not box:
            try:
                box.append((fn(), None))
            except Exception as e:                   # noqa: BLE001
                box.append((None, e))
        if box[0][1] is not None:
            raise box[0][1]
        return box[0][0]
    return get


def _voice_words(mk):
    """THE ONE VOICE of her open marked trades, as text that may be quoted: its word (EXIT, TIGHTEN ... in its own
    capitals), the word with its since, and its lines."""
    out = []
    for m in mk or ():
        v = m.get("voice") if isinstance(m.get("voice"), dict) else {}
        st = str(v.get("state") or "")
        out += [st, f"{st} since {v.get('since')}"] if st else []
        out += [str(v[k]) for k in ("l1", "l2", "l3", "l4", "l5", "l6", "why") if isinstance(v.get(k), str)]
    return out


def _voice_lines(mk):
    """What HER ASK falls back to while a trade she marked is open: THE ONE VOICE of each (the trade tool's own words for
    it), never the plan's line -- one voice in a trade, and the plan's HOLD must not be said over her trade's EXIT. A
    voice that could not build says its why. [] when she has marked none: the engine's lines, as ever."""
    out = []
    for m in mk or ():
        t = m.get("trade") if isinstance(m.get("trade"), dict) else {}
        v = m.get("voice") if isinstance(m.get("voice"), dict) else {}
        k = t.get("k")
        who = " ".join(str(x) for x in (t.get("idx"), f"{k:.10g}" if isinstance(k, (int, float)) else k, t.get("side"), t.get("role")) if x)
        out.append(f"THE ONE VOICE on your marked {who}: " + (
            " · ".join([str(v.get("state")) + (f" since {v['since']}" if v.get("since") else "")]
                       + [str(v[x]) for x in ("l1", "l2", "l3", "l4", "l5", "l6") if v.get(x)])
            if v.get("ok") else str(v.get("why") or "could not check — no voice yet")))
    return out


def _own_words(c, more=()):
    """Everything an answer to HER ask in a trade may quote exactly as written: the plan's lines (_plan_words) and `more`
    (the agent: the one voice of her marked trades, the lines of this turn's tool results), each whole, each ' · ' clause,
    and a clause's label and its text apart ("READ  EXIT READ" -> "EXIT READ"; "EXITS  stop .." -> "EXITS"; a tool's
    "THE ONE VOICE (..): EXIT since 13:15" -> "EXIT since 13:15"). One lower-case word alone is never a quote: a tool line
    that reads "exit" must not make "you should exit" pass. Only text the check would stop is kept: a quote is taken out
    of his reply wherever it stands, and a label such as "S" or "VWAP" taken out of "So cut it." hid the advice."""
    out = set()
    for s in list(_plan_words(c)) + [str(x) for x in more or ()]:
        for cl in [s, *s.split(" · ")]:
            m = re.match(r"(.{1,60}?)(?::\s+|\s{2,})(\S.*)$", cl.strip())
            out |= {x.strip() for x in ([cl] + list(m.groups()) if m else [cl])}
    return [x for x in out if x and (" " in x or not x.islower()) and (CUT.search(x) or ASK_CUT.search(x))]


def _cut(text, quotes, rx=CUT):
    """The words of `text` that read as a cut (rx) once every quote is taken out -> [] when none. `quotes`: lines that may
    be said verbatim, each whole and each of its ' · ' clauses."""
    rest = str(text or "")
    for q in sorted({s.strip() for ln in (quotes or ()) for s in [str(ln), *str(ln).split(" · ")] if s.strip()}, key=len, reverse=True):
        rest = rest.replace(q, " ")
    return [" ".join(m.group(0).split()).strip(" .!?;:,—–") for m in rx.finditer(rest)]


def _cut_said(bad):
    """The rewrite's hint: the words that read as a cut, named (they are his own words; a level among them is left out)."""
    w = [x for x in dict.fromkeys(bad) if x and not re.search(r"\d", x)][:4]
    return (" These words of yours read as that: " + "; ".join(f"'{x}'" for x in w) + ".") if w else ""


def _cut_why(text, fall):
    """FABLE-AI-REASONER A, in code for the partner: in a trade nothing he says may read as a cut (her exits are the four on
    the card). The code's own trade line and its ' · ' clauses (the one voice's word) may be quoted verbatim. HER OWN ASK
    in a trade is held by the same check's narrower form (ASK_CUT over _own_words)."""
    return CUT_WHY if _cut(text, fall) else None


def quiet_due(idx, hm, rows=None):
    """THE QUIET-MARKET READ's clock: True when he has said nothing on idx for QUIET_EVERY minutes (any kind: a narration, an
    answer, a watch), inside QUIET_FROM-QUIET_TO, and under QUIET_MAX quiet reads today. The day's voice log is the memory
    (a restart keeps it). The daily cap still stands in _run: a quiet read never touches the calls kept for her asks."""
    if not QUIET_FROM <= hm < QUIET_TO:
        return False
    mine = [r for r in (_rows() if rows is None else rows) if r.get("idx") == idx]
    if sum(r.get("kind") == "quiet" for r in mine) >= QUIET_MAX:
        return False
    last = max((str(r.get("t") or "")[:5] for r in mine), default="09:15")
    m = lambda t: int(t[:2]) * 60 + int(t[3:5])  # noqa: E731
    return m(hm) - m(max(last, "09:15")) >= QUIET_EVERY


def speak(card, question=None, provider=None, image=None):
    """The voice over one card -> {"lines", "provider", "fell_back", "why"}; one log row; NEVER raises. Her notes ride in the
    card's health.notes (the server builds it with jarvis_cmd's notes); the card's old `voice` and its `brief` (the web's
    numbers) are never sent or quoted."""
    try:
        c = {k: v for k, v in card.items() if k not in ("voice", "brief")} if isinstance(card, dict) else {}
        plan = isinstance(c.get("exec"), dict) and c["exec"].get("ok")
        blocked = None if c.get("ok") else "no card"
        an = _analyst() if question else None
        if an:                                       # A445: her analyst, the day's conversation, its own fence
            hist = _history()
            user = ("BOARD " + json.dumps(c, ensure_ascii=False, default=str) + "\n\nEARLIER TODAY\n" + (hist or "nothing yet")
                    + f"\n\nHER QUESTION: {question}")
            if image:
                user = {"text": user + LOOK_NOTE, "image": image}
            return _run("ask", c.get("idx"), c, question, user, engine_lines(c), "medium", provider, ASK_LINES,
                        blocked=blocked, system=an + ASK_FENCE, allow=hist)
        task = f"HER QUESTION: {question}" if question else PLAN_TASK if plan else CHANGE_TASK
        user = "CARD " + json.dumps(c, ensure_ascii=False, default=str) + "\n\n" + task
        return _run("ask" if question else "change", c.get("idx"), c, question, user, engine_lines(c),
                    "medium" if question else "low", provider, MAX_LINES, blocked=blocked)
    except Exception as e:                           # noqa: BLE001
        return _guard(card, e)


def on_change(card, provider=None):
    """The server hook when the logged ACTION word changes (run it in a daemon thread)."""
    return speak(card, provider=provider)


def answer(card, question, provider=None, image=None):
    """The cmd kind `ask`; with `image` (A449, her chart screen as jpeg base64) the analyst reads it too."""
    return speak(card, question, provider, image)


# ---- A548 (1 Dec, her "i want these reads from cloud model"): THE SIGNAL READ -------------------------------------------
# One cloud call at each zone signal. The prompt is hers to edit (the fenced blocks of SIGNAL_PROMPT, read per call); the
# packet is code's own reads of the frame at the signal's close (jarvis_tools, nothing after it exists in a live frame);
# the fence holds every number to the packet. A reply that fails is WITHHELD with its why, never repaired. Advice only.
SIGNAL_PROMPT = os.path.join("docs", "jarvis-panel", "SIGNAL-READ-PROMPT-2026-12-01.md")
SIGNAL_Q0 = "signal read"
SIGNAL_LINES = 10
SIGNAL_AI = "signal_ai.txt"   # keys/signal_ai.txt: one line, the saved AI's name that writes the signal read (else the active cloud AI)
SIGNAL_TIMEOUT_S = 120        # [I] it runs on its own thread; a 10 KB packet took a reasoning model past 60 s (1 Dec replay)
SIGNAL_TOKENS = 8000          # [I] room for a model that thinks before it writes
SIGNAL_TAIL = "\n\nWrite the 10 lines now. Think silently: your reply is ONLY the 10 lines, beginning with READ."
SIGNAL_PACKET = (("plan", {}), ("levels", {}), ("structure", {}), ("futures", {"minutes": 30}), ("flow", {"minutes": 30}),
                 ("ladder", {"n": 3}), ("sync", {"minutes": 15}), ("effort", {}), ("dayread", {}), ("day_log", {}))
SIGNAL_SETUP = ("HER SETUP: the 3-min VWAP bands, the zone from 2σ to 3σ, the first 15 minutes' range, whole 15-min candles, "
                "no new trades after 15:00.")
SIGNAL_FENCE = ("\n\nCode checks your reply (THE FENCE): the 10 lines above and nothing else, each at most 320 characters, plain "
                "text; only numbers that appear in the PACKET, written exactly as it writes them, in digits (never spelled out in "
                "words); every price level with its own s or f (both ends of a range); no %; never the words 'place', 'order', "
                "'buy now', 'sell now', 'exit now', "
                "'square off', and never a number of lots. A reply that fails a check is withheld from her, never repaired.")


def _signal_prompt(path=SIGNAL_PROMPT, of="other signals"):
    """A prompt file's fenced blocks -> the system prompt with its worked reads under it; None when the file has none."""
    try:
        with open(path, encoding="utf-8") as f:
            b = re.findall(r"```\n(.*?)```", f.read(), re.S)
    except OSError:
        return None
    if not b:
        return None
    return b[0].strip() + (f"\n\nWORKED READS from {of} (the SHAPE only: never copy a verdict, a direction or a number "
                           "from them):\n\n" + "\n\n".join(x.strip() for x in b[1:4]) if b[1:] else "")


def _pick_cloud(effort, web):
    """The signal read's AI: the active profile when it is a cloud one, else her first saved cloud AI. Never the phone or a
    local model (her word: "the cloud model")."""
    act, want = _active(), (_read(SIGNAL_AI) or "").lower()
    pool = [x for x in ([act] if act else []) + _saved()[1] + _implicit()
            if not x.get("bad") and not x.get("local") and not x.get("phone")]
    p = next((x for x in pool if x["name"].lower() == want), None) or (pool[0] if pool else None)
    if p is None:
        return "engine", "no cloud AI saved — add one in 🔑"
    p = dict(p, timeout_s=max(p["timeout_s"], SIGNAL_TIMEOUT_S), max_tokens=max(p["max_tokens"], SIGNAL_TOKENS))
    return p["name"], _fn(p, effort, web)      # ponytail: an outage still hops to her next saved AI in her order (_backups), a phone included


def signal_read(idx, sig, ctx, provider=None):
    """THE SIGNAL READ for one signal ({"t", "side", "label"}: the plan's mark) over ctx["frame"] -> speak()'s result dict
    (`lines` = the ten lines, or one "read withheld: <why>" line) plus `q`. Two log rows: the packet (kind "packet", no idx:
    never the card's voice, never counted) and the read (kind "signal"). NEVER raises. Not scored against what price did."""
    q = f"{SIGNAL_Q0} {sig.get('side')} {sig.get('t')}"
    fall = lambda why: [f"read withheld: {why}"]  # noqa: E731
    try:
        import jarvis_tools
        fr = (ctx or {}).get("frame") or {}
        system, packet = _signal_prompt(), ""
        if fr.get("ok") and fr.get("mins"):
            head = [f"{idx} · {fr.get('day')} · as of {fr['mins'][-1]} (the signal's 3-min bar has just closed; nothing later exists)"]
            if (fr.get("ctx") or {}).get("dte") == 0:
                head.append("EXPIRY DAY")
            head += [f"THE SIGNAL: {sig.get('side')} · its 3-min bar began {sig.get('t')} · the plan's mark: {sig.get('label')}",
                     SIGNAL_SETUP]
            packet = "\n".join(head) + "\n\n" + "\n\n".join(jarvis_tools.run(nm, a, ctx) for nm, a in SIGNAL_PACKET)
            _write({"at": int(time.time()), "t": _now().strftime("%H:%M:%S"), "for": idx, "kind": "packet", "provider": "engine",
                    "q": q, "packet": packet})
        ask = lambda more="": _run("signal", idx, {"idx": idx}, q, "PACKET\n" + packet + SIGNAL_TAIL + more, fall, "medium",  # noqa: E731
                                   provider, SIGNAL_LINES, system=(system or "") + SIGNAL_FENCE, allow=packet, pick=_pick_cloud,
                                   blocked=None if system and packet else "no prompt file" if packet else "no frame at the signal")
        res = ask()
        if res["fell_back"] and str(res.get("why") or "").startswith("fence"):   # one rewrite, told the check's name only
            res = ask(f"\n\nCode threw your last reply away ({res['why']}). Write the 10 lines again: copy every number and its "
                      "s or f exactly as the PACKET writes it, and leave out any number you cannot find there.")
        return dict(res, q=q)
    except Exception as e:                           # noqa: BLE001
        return {"lines": fall(_why(e)), "provider": "engine", "fell_back": True, "why": _why(e), "q": q}


# ---- 2 Dec (her "i want this with ai reasoning"): THE KAHANI READ -------------------------------------------------------
# One cloud call when she opens DIN KI KAHANI (abhi only). kahani.py finds the events and chapters; the model only words
# them and reasons why each turn mattered (spec docs/superpowers/specs/2026-12-02-din-ki-kahani-design.md §3). Shadow:
# never the card's voice (its row has no idx), never counted, never scored against what price did next.
KAHANI_PROMPT = os.path.join("docs", "jarvis-panel", "KAHANI-PROMPT-2026-12-02.md")
KAHANI_LINES = 8
KAHANI_TAIL = "\n\nWrite the lines now (at most 8). Think silently: your reply is ONLY the lines, beginning with KAHANI."
KAHANI_FENCE = SIGNAL_FENCE.replace("the 10 lines above", "the lines above")
_KAHANI = {}                  # (idx, day, minute) -> the read: re-opening in the same minute never calls again
                              # ponytail: one small dict per minute opened, never pruned (a few hundred a day at most)


def kahani_read(k, provider=None):
    """THE KAHANI READ over kahani.build()'s story `k` -> speak()'s result dict plus `q` (`lines` = at most 8, or one
    "read withheld: <why>" line). Two log rows: the packet (kind "packet") and the read (kind "kahani"). NEVER raises."""
    key = (k.get("idx"), k.get("day"), k.get("upto"))
    if key in _KAHANI:
        return _KAHANI[key]
    q = f"kahani {k.get('idx')} {k.get('day')} {k.get('upto')}"
    fall = lambda why: [f"read withheld: {why}"]  # noqa: E731
    try:
        import kahani
        system, packet = _signal_prompt(KAHANI_PROMPT, "other days"), kahani.packet(k) if k.get("ok") else ""
        if packet:
            _write({"at": int(time.time()), "t": _now().strftime("%H:%M:%S"), "for": k["idx"], "kind": "packet",
                    "provider": "engine", "q": q, "packet": packet})
        ask = lambda more="": _run("kahani", None, {"idx": k.get("idx")}, q, "PACKET\n" + packet + KAHANI_TAIL + more,  # noqa: E731
                                   fall, "medium", provider, KAHANI_LINES, system=(system or "") + KAHANI_FENCE, allow=packet,
                                   pick=_pick_cloud, blocked=None if system and packet else "no prompt file" if packet else
                                   "no story to read")
        res = ask()
        if res["fell_back"] and str(res.get("why") or "").startswith("fence"):   # one rewrite, told the check's name only
            res = ask(f"\n\nCode threw your last reply away ({res['why']}). Write the lines again: copy every number and its "
                      "s or f exactly as the PACKET writes it, and leave out any number you cannot find there.")
        res = dict(res, q=q)
    except Exception as e:                           # noqa: BLE001
        res = {"lines": fall(_why(e)), "provider": "engine", "fell_back": True, "why": _why(e), "q": q}
    if not res["fell_back"] or str(res.get("why") or "").startswith("fence"):   # a busy AI or a cap retries on the next click
        _KAHANI[key] = res
    return res


def signal_for_card(store, idx, day=None):
    """The card's `signal_read`: the day's last signal read for idx (pinned: a later narration never takes it away), or None.
    Call after for_card (its restore fills this slot after a restart). Without the voice's own n / say / kind: this block
    rides on the BOARD the analyst reads, and a counter there would be a number "on the card" for the fence."""
    x = _of(store.get("sigread:" + idx), day or _today())
    return x and {k: v for k, v in x.items() if k not in ("n", "say", "kind", "restored")}


def brief(levels, last_call_rows, notes, provider=None):
    """THE PRE-OPEN BRIEF: one call with web search, <= 6 lines, every web item [web]; once a day (a brief already said
    today is returned from the log, no call). The fence holds every non-[web] line to the levels, rows and notes given.
    NEVER raises."""
    try:
        said = [r for r in _rows() if r.get("kind") == "brief" and not r.get("fell_back")]
        if said:
            return {"lines": said[-1]["lines"], "provider": said[-1]["provider"], "fell_back": False, "why": None,
                    "at": str(said[-1].get("t") or "")[:5] or None}      # re-served: the time it was SAID
        src = {"levels": levels, "last_calls": last_call_rows, "notes": notes}
        user = "CONTEXT " + json.dumps(src, ensure_ascii=False, default=str) + "\n\n" + BRIEF_TASK
        return _run("brief", None, src, None, user, _brief_fall, "medium", provider, BRIEF_LINES, web=True)
    except Exception as e:                           # noqa: BLE001
        return {"lines": _brief_fall(_why(e)), "provider": "engine", "fell_back": True, "why": _why(e)}


def _brief_fall(why):
    return [f"pre-open brief: could not check — {why}"]


# ---- the server's hook (server.py: _jarvis_log, _jarvis_cmd, _jarvis_loop) ----------------------------------------------

def changed(day, idx, word, key="word"):
    """The hook's test, once per new call-log row: True when idx's word moved (one call per change, never per pass);
    the word is the market state's from 6 Nov (call()'s `word`), the ACTION word in older rows; from 16 Nov on NIFTY her
    plan's state (key "plan": execute.py's WAIT / ARMED / TRIGGER / IN TRADE / OUT / DAY END, FABLE-AI-REASONER A item 1).
    A day's first look compares with the log's row before this one (anytime-start: a restart is not a change; the day's
    first word is)."""
    last = _WORD.get(idx)
    if last and last[0] == day:
        old = last[1]
    else:
        rows = jarvis_log.read(day, idx)
        old = rows[-2].get(key) if len(rows) > 1 else None
    _WORD[idx] = (day, word)
    return bool(word) and word != old


_SEQ = {}                     # store key -> the newest call started: an older answer never overwrites a newer one
_ASKED = {}                   # store key -> HER newest ask started: only a newer ask of hers takes an ask's answer away
_VN = {"n": 0}                # the last number given to a stored result (per process, only rises): wait()'s clock
ASK_KEEP_S = 6                # [I] seconds HER answer stays the card's voice when his own talk lands right behind it: the slot
                              # holds one voice, so his talk a moment later took her answer away before a page that polls
                              # (every 1.5 s) or a wait that was still building its card had read it; his talk waits its turn
_KEPT = {}                    # store key -> (the n of HER answer in the slot, when it was stored): ASK_KEEP_S runs from there
_AFTER = {}                   # store key -> (store, his result waiting behind her answer): _turn() lets it through
_NEW = threading.Condition(_LOCK)   # told whenever a result is stored (later, for_card's restore): wait() sleeps on it
HERS = ("ask", "look")        # the kinds that are HER own question; every other kind is him speaking up
SAY_CHARS = 260               # [I] the spoken form's length: about 15 seconds aloud; the full answer stays on her screen
SAY_MORE = "The rest is on screen."
SAY_GAP = ("One thing I could not check; it is on screen.", "Some things I could not check; they are on screen.")
SAY_LABEL = re.compile(r"^[A-Z][a-z]{1,11}:\s+")     # a leading label of her analyst's shape ("Read:", "Story:"), one word


def _whole(text, room):
    """The whole sentences `text` begins with that fit in `room` characters; when not even its first sentence fits, the
    whole ' · ' clauses it begins with (the card's own unit) -> (what is said, what was left out). Never a cut inside a
    sentence, so never inside a number."""
    if len(text) <= room:
        return text, ""
    for sep, rx in ((" ", r"(?<=[.!?])\s+"), (" · ", r"\s+·\s+")):
        parts, k = re.split(rx, text), 0
        while k < len(parts) and len(sep.join(parts[:k + 1])) <= room:
            k += 1
        if k:
            return sep.join(parts[:k]), sep.join(parts[k:])
    return "", text


def spoken(v):
    """THE SPOKEN FORM of one voice result (its `say`): built here, by code, from the lines the fence already passed --
    never by a model, never a new number, never a rounded level; whole sentences, about SAY_CHARS characters. The first
    content line (its leading "Read:" label off; a "Looked at:" line is not content), then one sentence when a line not
    said holds a "could not check" (rule 6: said, never dropped), then one when anything else stays unsaid. HER own ask
    that fell back begins "I could not reason on that" and its why, then the engine's first line; his own talk that fell
    back is the engine's first line and nothing more (A449)."""
    lines = [str(x).strip() for x in (v.get("lines") or []) if str(x).strip()]
    hers, fell = v.get("kind") in HERS, bool(v.get("fell_back"))
    head = f"I could not reason on that — {v.get('why')}." if hers and fell else ""
    i = next((j for j, ln in enumerate(lines) if not ln.startswith("Looked at:") and SAY_LABEL.sub("", ln).strip()), None)
    first = SAY_LABEL.sub("", lines[i]).strip() if i is not None else ""
    if fell and not hers:
        return _whole(first, SAY_CHARS)[0]
    said, left = _whole(first, max(0, SAY_CHARS - len(head) - len(SAY_GAP[1]) - len(SAY_MORE) - 3))
    rest = [ln for j, ln in enumerate(lines) if j != i] + ([left] if left else [])
    gaps = sum("could not check" in ln.lower() for ln in rest)
    parts = [head, said] + ([SAY_GAP[gaps > 1]] if gaps else []) + ([SAY_MORE] if len(rest) > gaps else [])
    return " ".join(x if x[-1] in ".!?" else x + "." for x in parts if x)


def later(store, key, fn, hers=False):
    """fn() on a daemon thread, its result into store[key]: no voice call blocks a pass or a request. fn is speak / answer /
    on_change / preopen, which never raise; a crash anyway is logged and stored as the engine's fallback. -> the thread.
    `hers`: this call is HER own ask. His own talk (a narration, the partner, a quiet read) started while her ask is still
    being answered no longer takes her answer away -- before, the newest call won whoever it was, her answer was dropped and
    the page waited out its three minutes for nothing; only a NEWER ask of hers replaces an ask. His own talk keeps the old
    rule (the newest call started wins), so it still lands, before her answer or after it, each with its own number;
    landing within ASK_KEEP_S behind her answer it waits that long (_turn), so every reader gets her answer first.
    Every result stored gets `n` (the next number of this process) and `say` (spoken()), and wakes wait(). Its `kind` is
    the caller's word for whose talk it is (the server names it; an ask of hers with none is "ask")."""
    with _LOCK:
        mine = _SEQ[key] = _SEQ.get(key, 0) + 1
        if hers:
            _ASKED[key] = mine

    def run():
        try:
            res = fn()
        except Exception as e:                       # noqa: BLE001
            log.exception("jarvis voice")
            res = {"lines": [], "provider": "engine", "fell_back": True, "why": _why(e)}
        n = _now()
        with _LOCK:
            if isinstance(res, dict) and mine == (_ASKED if hers else _SEQ).get(key):
                x = {"at": n.strftime("%H:%M")}        # when it spoke, unless the result knows better (a brief
                x.update(res)                            # re-served after a restart keeps the time it was said)
                x["day"] = n.strftime("%Y-%m-%d")
                if hers:
                    x.setdefault("kind", "ask")
                if not hers and _keeping(store, key) > 0:
                    _AFTER[key] = (store, x)             # her answer landed a moment ago: his talk waits behind it (_turn)
                else:
                    if not hers:
                        _AFTER.pop(key, None)            # (an older talk of his still waiting is passed by this newer one)
                    _number(x)
                    store[key] = x
                    if hers:
                        _KEPT[key] = (x["n"], time.monotonic())
                _NEW.notify_all()

    t = threading.Thread(target=run, daemon=True, name="jarvis-voice")
    t.start()
    return t


def _keeping(store, key):
    """Seconds HER answer in store[key] is still kept as the card's voice (ASK_KEEP_S from when it landed); <= 0 when the
    slot holds no answer of hers or its time is up. The caller holds _LOCK."""
    k, cur = _KEPT.get(key), store.get(key)
    return k[1] + ASK_KEEP_S - time.monotonic() if k and isinstance(cur, dict) and cur.get("n") == k[0] else 0


def _turn(store, key):
    """His talk that waited behind her answer (_AFTER) takes the slot once her answer has had its ASK_KEEP_S, numbered
    then (so the numbers on the card only rise) -> the seconds it still waits, 0 when nothing waits. Called by every
    reader (for_card, wait); the caller holds _LOCK."""
    h = _AFTER.get(key)
    if not h or h[0] is not store:
        return 0
    left = _keeping(store, key)
    if left > 0:
        return left
    del _AFTER[key]
    if h[1].get("day") == _today():
        _number(h[1])
        store[key] = h[1]
        _NEW.notify_all()
    return 0


def _number(x):
    """One result about to be stored (the caller holds _LOCK): its `n`, the next number of this process, and its `say`."""
    _VN["n"] += 1
    try:
        say = spoken(x)
    except Exception:                                # noqa: BLE001 -- no say is no say: the lines still land on the card
        log.exception("jarvis voice say")
        say = ""
    x["n"], x["say"] = _VN["n"], say


def wait(store, key, n, s):
    """THE PUSH's wait (GET /api/jarvis/wait): block until today's store[key] carries a number above `n`, or `s` seconds
    pass -> (its number now -- 0 when there is no voice today --, changed). A page's number above every number this process
    has given is another process's (a restart): changed at once, so the page takes this process's numbers. Sleeps on _NEW
    with the lock released: it holds up no build, no pass, no voice call and no other request."""
    end = time.monotonic() + s
    with _NEW:
        while True:
            due = _turn(store, key)                  # his talk waiting behind her answer: its turn comes inside this wait
            cur = (_of(store.get(key), _today()) or {}).get("n") or 0
            new = cur > max(n, 0) or n > _VN["n"]    # numbers start at 1: no voice (0) is never news, whatever n she sent
            left = end - time.monotonic()
            if new or left <= 0:
                return cur, new
            _NEW.wait(min(left, due) if due > 0 else left)


def _last_calls(day):
    """The newest call log before `day`: its final row per index (word, leg, wrong-line, prices); [] when there is none."""
    try:
        days = sorted(f[5:15] for f in os.listdir(jarvis_log.DIR) if f.startswith("call_") and f[5:15] < day)
    except OSError:
        return []
    last = {}
    for r in jarvis_log.read(days[-1]) if days else ():
        last[r.get("idx")] = {k: r.get(k) for k in ("day", "idx", "t", "word", "state", "fut", "spot", "leg", "wrong_line")}
    return list(last.values())


def preopen(store, card_fn, notes_fn, now=None):
    """THE PRE-OPEN BRIEF's door for the server's Jarvis loop: the first tick of a weekday's 09:00–09:15 IST, once a day per
    process, starts brief() on its own thread (later, store["brief"]; its own BRIEF_TIMEOUT_S) over the NIFTY card's levels
    (where / walls / lines, when it has them), the last call log's final row per index and her notes -> the thread; None
    on every other tick. The card and notes are fetched on that thread, never on the loop's."""
    n = now or _now()
    day = n.strftime("%Y-%m-%d")
    if n.weekday() >= 5 or not "09:00" <= n.strftime("%H:%M") < "09:15" or day in _PREOPEN:
        return None
    _PREOPEN.add(day)

    def run():
        try:
            c = card_fn()
            levels = {k: c.get(k) for k in ("where", "walls", "lines")} if isinstance(c, dict) and c.get("ok") else None
            return brief(levels, _last_calls(day), notes_fn())
        except Exception as e:                       # noqa: BLE001
            return {"lines": _brief_fall(_why(e)), "provider": "engine", "fell_back": True, "why": _why(e)}

    return later(store, "brief", run)


def _of(x, day):
    return x if isinstance(x, dict) and x.get("day") == day else None


def for_card(store, idx, day=None):
    """The card's `voice` (idx's newest result today: <= 3 lines) and `brief` (today's pre-open brief, all day:
    {"lines", "at"}, <= 6 lines). After a restart the store is empty: the day's voice log fills it once (anytime-start),
    a newer result in memory always wins."""
    day = day or _today()
    if store.get("_restored") != day:
        newest = {}
        for r in _rows(day):
            newest["brief" if r.get("kind") == "brief" else r.get("idx")] = r
            if r.get("kind") == "signal" and str(r.get("q") or "").startswith(SIGNAL_Q0) and r.get("idx"):
                newest["sigread:" + r["idx"]] = r    # A548: the last signal read stays pinned across a restart
        with _LOCK:                                  # later() stores under the same lock: a live answer is never undone
            store["_restored"] = day
            for k, r in newest.items():
                if k and not _of(store.get(k), day):
                    store[k] = {"lines": list(r.get("lines") or []), "provider": r.get("provider"),
                                "fell_back": r.get("fell_back"), "why": r.get("why"), "q": r.get("q"), "day": day,
                                **({"tools": r["tools"]} if r.get("tools") else {}),
                                **({"asked": r["asked"]} if r.get("asked") else {}),   # the row keeps the server's words for
                                "at": str(r.get("t") or "")[:5], "kind": r.get("said") or r.get("kind"),   # it (_run's tag)
                                "restored": True}    # said BEFORE this process started: a page shows it and stays quiet
                    _number(store[k])                # a restored voice is numbered and has its say like any other
            _NEW.notify_all()
    with _LOCK:
        _turn(store, idx)
    b = _of(store.get("brief"), day)
    return _of(store.get(idx), day), ({"lines": list(b.get("lines") or [])[:BRIEF_LINES], "at": b.get("at")} if b else None)
