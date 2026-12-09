# Phone Words-Only Answer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On the phone profile, the model writes at most three lines of plain words with no digits, and code prints the price, the flow and the tool's read under them.

**Architecture:** `jarvis_voice._run` gains two optional arguments (`no_digits`, `tail`), both off by default. `jarvis_voice._phone`'s day-memory branch (no screenshot) switches to a new prompt `PHONE_WORDS_SYSTEM` and passes `no_digits=True` plus three lines built from `daybook.sheet`. A small tool, `tools/phone_bench.py`, runs recorded minutes against the active profile and applies the pass bar.

**Tech Stack:** Python 3.13, pytest, stdlib only (`re`, `urllib`). No new dependency.

**Spec:** `docs/superpowers/specs/2026-11-21-phone-words-only-design.md` · **NOTEPAD:** A487–A490 (the measurements), A491 (this build).

## Global Constraints

- Run every command from the tapemap root: `C:\Users\kaam\Desktop\operator mode\tapemap`.
- Only a profile with `phone` set reaches `_phone` (`agent`, jarvis_voice.py line ~1304). Nothing else may change behaviour: every other `_run` caller must work unchanged.
- The model's reply: at most 3 lines, no digit anywhere. A reply with a digit is rejected with the why `fence: the phone wrote a number`.
- Code's three lines carry the sheet's own text, character for character. A missing piece prints `not on the sheet for this minute`, never a blank.
- No order path. No hit rate, win rate or confidence anywhere.
- **No commits in this plan.** `jarvis_voice.py` and `test_jarvis_voice.py` already hold weeks of uncommitted work and `daybook.py` is untracked; a per-task commit would sweep all of that in. Committing is Mary's word, once, at the end.
- **Never start or restart the live server.** It goes live after Mary's own restart (`.\stop.bat; .\start-v2.bat`).
- `tools/phone_bench.py` never runs in market hours (weekdays 09:00–15:45).
- Surgical changes only: no refactor, no renames, no reformatting of lines this plan does not name.

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `jarvis_voice.py` | modify `_run` (line ~1040), add constants + `_phone_tail` after `PHONE_LOOK` (line ~1238), modify `_phone` (line ~1276) | the reply check, the prompt, the three code lines |
| `test_jarvis_voice.py` | append eight tests at the end | the checks on the code parts |
| `tools/phone_bench.py` | create | the check on the model's words, on recorded minutes |
| `docs/live/NOTEPAD.md` | append entry A491 | the live backlog |

---

### Task 1: `_run` can reject digits and append code's lines

**Files:**
- Modify: `jarvis_voice.py` (`_run`, line ~1040–1092)
- Test: `test_jarvis_voice.py` (append at the end)

**Interfaces:**
- Consumes: the existing `_run(kind, idx, src, q, user, fall, effort, provider, max_lines, web=False, blocked=None, system=None, allow=None, loop=None, tools=None)` and the test file's existing `CARD`, `ENGINE`, `say(text)`, `_log(tmp_path)` and the autouse `_tmp` fixture.
- Produces: `_run(..., no_digits=False, tail=None)`. `no_digits=True` rejects a reply that passed the fence but contains a digit, with `why == "fence: the phone wrote a number"`. `tail` (a list of strings) is appended to the lines of a reply that passed, and is in the logged row. Task 2 relies on both names.

- [ ] **Step 1: Write the failing tests**

Append to the end of `test_jarvis_voice.py`:

```python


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
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest -q test_jarvis_voice.py -k "no_digits or test_tail"`
Expected: `test_without_no_digits_a_card_number_still_passes` PASSES (it pins today's behaviour); the other three FAIL with `TypeError: _run() got an unexpected keyword argument 'no_digits'`.

- [ ] **Step 3: Implement**

In `jarvis_voice.py`, change the signature of `_run` from

```python
def _run(kind, idx, src, q, user, fall, effort, provider, max_lines, web=False, blocked=None, system=None, allow=None,
         loop=None, tools=None):
```

to

```python
def _run(kind, idx, src, q, user, fall, effort, provider, max_lines, web=False, blocked=None, system=None, allow=None,
         loop=None, tools=None, no_digits=False, tail=None):
```

Add this sentence at the end of its docstring, before the closing `"""`:

```
    `no_digits` (A491, the phone): a reply that passed the fence but writes any digit is thrown away; `tail` is code's own
    lines, appended to a reply that passed (never to a fallback).
```

Directly after these two existing lines inside the `try`:

```python
        if not why and kind == "partner":
            why = _cut_why(text, None if callable(fall) else fall)
```

add:

```python
        if not why and no_digits and re.search(r"\d", text):        # A491: the phone garbles digits -- code prints the numbers
            why = "fence: the phone wrote a number"
```

Replace the existing line

```python
    lines = (fall(why) if callable(fall) else fall) if why else _lines(text)
```

with

```python
    lines = (fall(why) if callable(fall) else fall) if why else _lines(text) + list(tail or [])   # A491: code's lines under his
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `python -m pytest -q test_jarvis_voice.py -k "no_digits or test_tail"`
Expected: `4 passed`.

- [ ] **Step 5: Run the three files that import this module**

Run: `python -m pytest -q test_jarvis_voice.py test_jarvis_agent.py test_trade_lane.py`
Expected: `159 passed` (155 before this task + 4).

---

### Task 2: the phone's day-memory branch uses the words-only prompt and prints code's three lines

**Files:**
- Modify: `jarvis_voice.py` (after `PHONE_LOOK`, line ~1238; `_phone`, line ~1259–1276)
- Test: `test_jarvis_voice.py` (append at the end)

**Interfaces:**
- Consumes: `_run(..., no_digits=False, tail=None)` from Task 1; `daybook.memory(fr, upto=None) -> str | None`; `daybook.sheet(fr, upto=None) -> {"ok": bool, "pieces": {"price": {"state": str, "vwap": str}, "flow": {"state": str}, ...}, "read": [str, ...]}` whose last `read` entry is the verdict sentence beginning `VERDICT: `.
- Produces: `PHONE_WORDS_LINES = 3`, `PHONE_WORDS_SYSTEM` (str), `_phone_tail(sh) -> list[str]` of exactly three lines starting `PRICE  `, `FLOW   `, `TOOL'S READ  `. Task 3 imports `PHONE_WORDS_SYSTEM` and `PHONE_WORDS_LINES`.

- [ ] **Step 1: Write the failing tests**

Append to the end of `test_jarvis_voice.py`:

```python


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
    assert seen["user"] == "QUESTION: is the up move ending?\n\n" + MEM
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
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `python -m pytest -q test_jarvis_voice.py -k "phone_words or phone_reply or phone_tail or phone_screenshot"`
Expected: `test_phone_words_reply_is_followed_by_codes_three_lines` and `test_phone_tail_says_what_the_sheet_lacks` FAIL with `AttributeError` (no `PHONE_WORDS_SYSTEM` / `_phone_tail`); `test_phone_reply_with_a_digit_is_dropped_for_the_engines_lines` FAILS with `AssertionError` (today the reply is shown); `test_phone_screenshot_branch_keeps_the_six_label_prompt_and_no_tail` PASSES (it pins today's behaviour).

- [ ] **Step 3: Add the prompt, the line count and `_phone_tail`**

In `jarvis_voice.py`, directly after the `PHONE_LOOK = (...)` assignment (it ends with `Every line under 250 characters.")`) and before `def _phone(`, add:

```python

PHONE_WORDS_LINES = 3         # A491: the phone's own lines; code's three lines follow them
PHONE_WORDS_SYSTEM = ("You explain the Indian index market to one options trader, using ONLY the DATA (her tool's story, journal "
                      "and NOW). Answer her QUESTION first: where it is a yes/no question, begin with YES, NO or NOT YET. Then say "
                      "why in plain words: who pushed, what the writers did, whether price followed. At most 3 short lines. Write "
                      "NO digits at all: no prices, lots, times or dates. Her screen prints the numbers under your words. Your words "
                      "must agree with the READ line. If it says the writers stopped, are turning, or a turn is forming, say that; "
                      "never say they are defending when the READ says they stopped. No percentages, never 'buy now' / 'sell now'.")
# A491 (21 Nov, her "explain in plain words"): on 16 recorded minutes Gemma 4 E4B was clean on words (16 of 16) and put an
# extra digit into numbers ("24,8889f"); so the model writes words and code prints the numbers (NOTEPAD A488-A490) [M]


def _phone_tail(sh):
    """A491: code's three lines under the phone's words -- the reading sheet's own text, character for character. A piece the
    sheet does not carry says so (absence gets a reason, never a blank)."""
    p = sh.get("pieces") or {}
    pr, fl, rd, gap = p.get("price") or {}, p.get("flow") or {}, sh.get("read") or [], "not on the sheet for this minute"
    return ["PRICE  " + (" · ".join(x for x in (pr.get("state"), pr.get("vwap")) if x) or gap),
            "FLOW   " + (fl.get("state") or gap),
            "TOOL'S READ  " + (rd[-1].replace("VERDICT: ", "") if rd else gap)]
```

- [ ] **Step 4: Switch `_phone`'s day-memory branch**

In `_phone`, the day-memory branch currently ends like this:

```python
        if image and sees:                               # a small model with a picture AND the whole day garbles its numbers
            short = "\n".join(daybook.sheet_lines(daybook.sheet(ctx.get("frame") or {}))[1:-1]).replace("▼", "DOWN").replace("▲", "UP")
            data = short                                 # (A476 [M]: Gemma E2B wrote '253030f' for 25,303f) -> the sheet only
            user = {"text": ("/think " if qwen else "") + "QUESTION: " + str(question) + "\n\nNOW\n" + short + PHONE_LOOK,
                    "image": image}
        return _run("ask", c.get("idx"), c, question, user, fall, "medium", None, NARRATE_LINES, system=MEMORY_SYSTEM, allow=data)
```

Change only its last line into two returns (the first indented inside the `if`):

```python
        if image and sees:                               # a small model with a picture AND the whole day garbles its numbers
            short = "\n".join(daybook.sheet_lines(daybook.sheet(ctx.get("frame") or {}))[1:-1]).replace("▼", "DOWN").replace("▲", "UP")
            data = short                                 # (A476 [M]: Gemma E2B wrote '253030f' for 25,303f) -> the sheet only
            user = {"text": ("/think " if qwen else "") + "QUESTION: " + str(question) + "\n\nNOW\n" + short + PHONE_LOOK,
                    "image": image}
            return _run("ask", c.get("idx"), c, question, user, fall, "medium", None, NARRATE_LINES, system=MEMORY_SYSTEM, allow=data)
        return _run("ask", c.get("idx"), c, question, user, fall, "medium", None, PHONE_WORDS_LINES, system=PHONE_WORDS_SYSTEM,
                    allow=data, no_digits=True, tail=_phone_tail(daybook.sheet(ctx.get("frame") or {})))   # A491: words; code's numbers
```

In `_phone`'s docstring, add this sentence before the closing `"""`:

```
    A491: with the day's memory and no picture the phone writes at most three lines of WORDS (no digits) and code prints
    the sheet's price, flow and read under them.
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `python -m pytest -q test_jarvis_voice.py -k "phone_words or phone_reply or phone_tail or phone_screenshot"`
Expected: `4 passed`.

- [ ] **Step 6: Run the three files that import this module**

Run: `python -m pytest -q test_jarvis_voice.py test_jarvis_agent.py test_trade_lane.py`
Expected: `163 passed` (159 after Task 1 + 4).

---

### Task 3: the bench, and the pass bar on the phone

**Files:**
- Create: `tools/phone_bench.py`

**Interfaces:**
- Consumes: `jarvis_voice.PHONE_WORDS_SYSTEM`, `jarvis_voice.PHONE_WORDS_LINES`, `jarvis_voice._active() -> dict`, `jarvis_voice._compat(cfg, system, user, web) -> (text, in_tokens, out_tokens)`; `tools/jarvis_agent_replay.frame(day, hm, idx) -> (frame, card)`; `daybook.memory`, `daybook.sheet`.
- Produces: a command-line tool; exit code 0 when no reply wrote a digit, named the wrong leg or ran over three lines, else 1.

- [ ] **Step 1: Create the tool**

Create `tools/phone_bench.py`:

```python
"""tools/phone_bench.py -- THE PHONE'S WORDS ON RECORDED MINUTES (NOTEPAD A491).

    python tools/phone_bench.py 2026-11-03 2026-11-20        (first day, last day; NIFTY; the ACTIVE profile answers)

Run from the tapemap root, NEVER in market hours (it loads recorded days and ties up the phone). For every weekday in the
range at 10:15 / 11:45 / 13:15 / 14:30 it builds the frame as it stood, takes the day memory and the reading sheet, and asks
the active profile "is the move ending?" with jarvis_voice.PHONE_WORDS_SYSTEM, exactly as _phone does. It prints what
the spec's pass bar needs (docs/superpowers/specs/2026-11-21-phone-words-only-design.md, section 7): replies with a digit,
replies naming the wrong leg, replies over the line limit, and every reply on an in-between verdict beside the tool's
verdict, for reading by eye. It reads no outcome and searches for no edge: a check on a model's wording, not a backtest.
Nothing live is touched: no voice log, no cap, the tool only reads data/, the key is never printed. Exit 1 if any of the
three counts is not 0."""
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)

TIMES = ("10:15", "11:45", "13:15", "14:30")
BETWEEN = ("First sign", "The writers are turning", "TURN FORMING")      # the in-between verdicts (A490: where it slipped)
QUESTION = "is the move ending?"


def main():
    sys.stdout.reconfigure(encoding="utf-8")             # the sheet's text has σ, · and arrows; a redirected cp1252 would crash
    now = datetime.datetime.now()
    if now.weekday() < 5 and datetime.time(9, 0) <= now.time() <= datetime.time(15, 45):
        sys.exit("phone_bench: not in market hours (it loads recorded days and ties up the phone)")
    if len(sys.argv) != 3:
        sys.exit("usage: python tools/phone_bench.py FIRST_DAY LAST_DAY   (YYYY-MM-DD)")
    import daybook
    import jarvis_voice
    from jarvis_agent_replay import frame
    p = jarvis_voice._active()
    if not p or p.get("kind") != "openai_compat":
        sys.exit("phone_bench: the active AI profile must be the phone's (an OpenAI-compatible profile); set it on the Jarvis page")
    d, last = datetime.date.fromisoformat(sys.argv[1]), datetime.date.fromisoformat(sys.argv[2])
    n, digit, wrong, long_, failed, eye = 0, [], [], [], [], []
    print(f"profile {p.get('name')} · model {p.get('model')} · question: {QUESTION}", flush=True)
    while d <= last:
        day, d = d.isoformat(), d + datetime.timedelta(days=1)
        if datetime.date.fromisoformat(day).weekday() >= 5:
            continue
        for hm in TIMES:
            try:
                fr, _ = frame(day, hm, "NIFTY")
            except Exception as e:                       # noqa: BLE001 -- a day that is not recorded: said, never a silent hole
                print(f"{day}: could not build ({type(e).__name__}) -- skipped", flush=True)
                break
            mem, sh = daybook.memory(fr), daybook.sheet(fr)
            if not mem or not sh.get("ok"):
                print(f"{day} {hm}: no day memory for this minute -- the phone would take the fallback branch", flush=True)
                continue
            leg = re.search(r"The move is the (up|down)-leg", " ".join(sh["read"]))
            verdict = sh["read"][-1].replace("VERDICT: ", "")
            data = mem.replace("▼", "DOWN").replace("▲", "UP")
            n += 1
            try:
                text = jarvis_voice._compat(p, jarvis_voice.PHONE_WORDS_SYSTEM, "QUESTION: " + QUESTION + "\n\n" + data, False)[0]
            except Exception as e:                       # noqa: BLE001
                failed.append(f"{day} {hm}: no answer ({type(e).__name__})")
                print(failed[-1], flush=True)
                continue
            lines = [x.strip() for x in text.splitlines() if x.strip()]
            one = " / ".join(lines)[:300]
            if re.search(r"\d", text):
                digit.append(f"{day} {hm}: {one}")
            if leg and re.search(rf"\b{'down' if leg.group(1) == 'up' else 'up'}[- ]?(?:leg|move|trend)", text, re.I):
                wrong.append(f"{day} {hm} ({leg.group(1)}-leg): {one}")
            if len(lines) > jarvis_voice.PHONE_WORDS_LINES:
                long_.append(f"{day} {hm}: {len(lines)} lines")
            if verdict.startswith(BETWEEN):
                eye.append(f"{day} {hm}\n   TOOL:  {verdict[:160]}\n   PHONE: {one}")
            print(f"{day} {hm} · {(leg.group(1) if leg else '?')}-leg · {verdict[:60]} · {len(lines)} lines", flush=True)
    print(f"\n===== IN-BETWEEN VERDICTS, READ BY EYE ({len(eye)}) =====")
    print("\n".join(eye) or "none on this range")
    print(f"\n===== COUNTS over {n} minutes =====")
    for name, rows in (("wrote a digit", digit), ("named the wrong leg", wrong), ("over the line limit", long_), ("no answer", failed)):
        print(f"{name}: {len(rows)}")
        for r in rows:
            print("   " + r)
    if len(eye) < 15:
        print(f"only {len(eye)} in-between minutes: too few to call the by-eye point either way (spec section 7)")
    sys.exit(1 if digit or wrong or long_ else 0)


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Check it refuses bad arguments without touching the phone**

Run: `python tools/phone_bench.py`
Expected (outside market hours): `usage: python tools/phone_bench.py FIRST_DAY LAST_DAY   (YYYY-MM-DD)` and exit code 1. In market hours it prints the market-hours refusal instead; stop and wait for the close.

- [ ] **Step 3: Run the bench on the phone**

Before running: PrivateLM is open on the Fold 4 with Gemma 4 E4B loaded and Server on, and the active profile is the phone's. Check with:

Run: `python -c "import jarvis_voice as j; p = j._active(); print(p['name'], p['model'])"`
Expected: `my phone gemma-4-E4B-it.litertlm`

Then run: `python tools/phone_bench.py 2026-11-03 2026-11-20 > data/phone_bench_2026-11-21.txt`
Expected: it takes roughly 10–15 minutes (building 13 recorded days, then about 47 answers at 5–10 seconds each). Read `data/phone_bench_2026-11-21.txt`: about 47 minute lines, the in-between block (about 17 minutes), then the counts.

- [ ] **Step 4: Apply the pass bar (spec section 7) and report it**

1. `wrote a digit: 0`
2. `named the wrong leg: 0`
3. Read every entry in the in-between block: the PHONE line must agree with the TOOL line (if the tool says the writers stopped or are turning, the phone says so and does not say they are defending).

If all three hold, the bar is met. If any fails: do NOT declare it live. Report each failing minute with its text, revise the wording of `PHONE_WORDS_SYSTEM` only (the rules in the spec stay), re-run Step 3, and report again. Stop after three rounds without improvement and report that the bar was not met.

---

### Task 4: the record

**Files:**
- Modify: `docs/live/NOTEPAD.md` (append one entry at the end)

**Interfaces:**
- Consumes: the bench output of Task 3.
- Produces: NOTEPAD entry A491.

- [ ] **Step 1: Run the whole suite**

Run: `python -m pytest -q`
Expected: everything passes except the one known flaky test (`test_v2feed` serve-cache, NOTEPAD A49) and one skip; the passed count is 8 higher than before this plan.

- [ ] **Step 2: Append the NOTEPAD entry**

Append this one line to the end of `docs/live/NOTEPAD.md`. The five values in square brackets are measurements: copy each from the bench output of Task 3 (`data/phone_bench_2026-11-21.txt`), never from memory.

```
- **A491 · 21 Nov (Sat) · her "explain in plain words" + "Approve" + "Spec approved": THE PHONE WRITES WORDS, CODE PRINTS THE NUMBERS** (spec `docs/superpowers/specs/2026-11-21-phone-words-only-design.md`, plan `docs/superpowers/plans/2026-11-21-phone-words-only.md`). Built: `jarvis_voice._run` takes `no_digits` (a reply that passed the fence but writes a digit is thrown away, why "fence: the phone wrote a number") and `tail` (code's lines under a reply that passed, in the log row too); `_phone`'s day-memory branch with no picture uses `PHONE_WORDS_SYSTEM` (answer her question first, at most 3 lines, no digits, agree with the READ) and prints `_phone_tail`: PRICE, FLOW and TOOL'S READ from `daybook.sheet`, character for character; a missing piece says "not on the sheet for this minute". The picture branch, the fallback recipe (A487), the story narration and every non-phone profile are unchanged. `tools/phone_bench.py FIRST LAST` runs recorded minutes against the active profile (never in market hours). **Pass bar, stated before the run (spec section 7):** 0 digits, 0 wrong legs, every in-between reply agrees with the tool by eye. **Bench, Gemma 4 E4B, 3–20 Nov [M]:** [minutes] minutes · wrote a digit [count] · named the wrong leg [count] · in-between read by eye [agree] of [in-between minutes] agree → bar MET or NOT MET (name the failing minutes). 8 new tests in test_jarvis_voice.py. Dropped on purpose: the Cancel line (the model never wrote one, no code states it), Hinglish (weaker content). Uncommitted; live after her restart, phone profile only.
```

- [ ] **Step 3: Hand over**

Report to Mary: the bench counts, every failing minute if any, that nothing is committed, and that it goes live only after her own restart (`.\stop.bat; .\start-v2.bat`). Do not start or restart the server.
