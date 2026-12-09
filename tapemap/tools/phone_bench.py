"""tools/phone_bench.py -- THE PHONE'S WORDS ON RECORDED MINUTES (NOTEPAD A491).

    python tools/phone_bench.py 2026-11-03 2026-11-20        (first day, last day; NIFTY; the ACTIVE profile answers)

Run from the tapemap root, NEVER in market hours (it loads recorded days and ties up the phone). For every weekday in the
range at 10:15 / 11:45 / 13:15 / 14:30 it builds the frame as it stood, takes the day memory and the reading sheet, and asks
the active profile "is the move ending?" with jarvis_voice.PHONE_WORDS_SYSTEM, exactly as _phone does (code's opening words on an in-between verdict included).
It prints what the spec's pass bar needs (docs/superpowers/specs/2026-11-21-phone-words-only-design.md, section 7): replies with a digit,
replies naming the wrong leg, replies over the line limit, and every reply on an in-between verdict beside the tool's
verdict, for reading by eye. It reads no outcome and searches for no edge: a check on a model's wording, not a backtest.
Nothing live is touched: no voice log, no cap, the tool only reads data/, the key is never printed.
Exit 0 = every count is 0 on a complete run; 1 = a reply wrote a digit, named the wrong leg, ran over the line limit, an
in-between reply did not start NOT YET, or a reply under a defending verdict said the writers are turning, or a reply under a
mixed verdict did not start NOT CLEAR; 2 = the run is incomplete (a minute got no answer, a day could not be built, or none was answered)."""
import datetime
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)

TIMES = ("10:15", "11:45", "13:15", "14:30")
QUESTION = "is the move ending?"
STOP_AFTER = 3                # no answer this many times in a row: the phone's server is down, stop asking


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
    BETWEEN = jarvis_voice.PHONE_BETWEEN                 # the same in-between verdicts _phone uses
    p = jarvis_voice._active()
    if not p or p.get("kind") != "openai_compat":
        sys.exit("phone_bench: the active AI profile must be the phone's (an OpenAI-compatible profile); set it on the Jarvis page")
    d, last = datetime.date.fromisoformat(sys.argv[1]), datetime.date.fromisoformat(sys.argv[2])
    n, answered, miss = 0, 0, 0
    digit, wrong, long_, first, still, unclear, failed, eye, skipped, nomem = [], [], [], [], [], [], [], [], [], []
    print(f"profile {p.get('name')} · model {p.get('model')} · question: {QUESTION}", flush=True)
    while d <= last and miss < STOP_AFTER:
        day, d = d.isoformat(), d + datetime.timedelta(days=1)
        if datetime.date.fromisoformat(day).weekday() >= 5:
            continue
        for hm in TIMES:
            if miss >= STOP_AFTER:
                break
            try:
                fr, _ = frame(day, hm, "NIFTY")
            except Exception as e:                       # noqa: BLE001 -- a day that is not recorded: said, never a silent hole
                skipped.append(f"{day}: could not build ({type(e).__name__})")
                print(skipped[-1] + " -- skipped", flush=True)
                break
            mem, sh = daybook.memory(fr), daybook.sheet(fr)
            if not mem or not sh.get("ok") or not sh.get("read"):
                nomem.append(f"{day} {hm}")
                print(f"{day} {hm}: no day memory for this minute -- the phone would take the fallback branch", flush=True)
                continue
            leg = re.search(r"The move is the (up|down)-leg", " ".join(sh["read"]))
            verdict = sh["read"][-1].replace("VERDICT: ", "")
            data = mem.replace("▼", "DOWN").replace("▲", "UP")
            n += 1
            try:
                text = jarvis_voice._compat(p, jarvis_voice.PHONE_WORDS_SYSTEM, "QUESTION: " + QUESTION + "\n\n" + data
                                            + jarvis_voice._phone_hint(sh), False)[0]
            except Exception as e:                       # noqa: BLE001
                miss += 1
                failed.append(f"{day} {hm}: no answer ({type(e).__name__})")
                print(failed[-1], flush=True)
                continue
            miss, answered = 0, answered + 1
            lines = [x.strip() for x in text.splitlines() if x.strip()]
            one = " / ".join(lines)[:300]
            if re.search(r"\d", text):
                digit.append(f"{day} {hm}: {one}")
            opp = "down" if leg and leg.group(1) == "up" else "up"
            if leg and re.search(rf"\b{opp}(?:ward)?[- ]?(?:leg|move|movement|trend)", text, re.I):
                wrong.append(f"{day} {hm} ({leg.group(1)}-leg): {one}")
            if len(lines) > jarvis_voice.PHONE_WORDS_LINES:
                long_.append(f"{day} {hm}: {len(lines)} lines")
            if verdict.startswith(BETWEEN):
                if not re.match(r"\s*NOT YET\b", text, re.I):
                    first.append(f"{day} {hm}: {one[:90]}")
                eye.append(f"{day} {hm}\n   TOOL:  {verdict[:160]}\n   PHONE: {one}")
            if verdict.startswith(jarvis_voice.PHONE_DEFEND) and re.search(
                    r"turning against|lean\w* against|writers (?:have |has )?stopped|stopped defending", text, re.I):
                still.append(f"{day} {hm} ({verdict[:28]}): {one[:200]}")
            if verdict.startswith("Mixed") and not re.match(r"\s*NOT CLEAR\b", text, re.I):
                unclear.append(f"{day} {hm}: {one[:90]}")
            print(f"{day} {hm} · {(leg.group(1) if leg else '?')}-leg · {verdict[:60]} · PHONE: {one[:200]}", flush=True)
    if miss >= STOP_AFTER:
        print(f"\nSTOPPED: the phone did not answer {STOP_AFTER} times in a row -- its server is down; the rest was not asked", flush=True)
    print(f"\n===== IN-BETWEEN VERDICTS, READ BY EYE ({len(eye)}) =====")
    print("\n".join(eye) or "none on this range")
    print(f"\n===== COUNTS: answered {answered} of {n} minutes asked; {len(nomem)} more grid minutes had no day memory "
          f"(the fallback branch, not asked) =====")
    for name, rows in (("wrote a digit", digit), ("named the wrong leg", wrong), ("over the line limit", long_),
                       ("in-between reply not starting NOT YET", first),
                       ("defending verdict but the reply says turning / leaning against / stopped", still),
                       ("mixed verdict but the reply does not start NOT CLEAR", unclear),("no answer", failed), ("days not built", skipped)):
        print(f"{name}: {len(rows)}")
        for r in rows:
            print("   " + r)
    if len(eye) < 15:
        print(f"only {len(eye)} in-between minutes: too few to call the by-eye point either way (spec section 7)")
    incomplete = bool(failed) or bool(skipped) or answered == 0
    if incomplete:
        print("RUN INCOMPLETE: the pass bar cannot be called on this run")
    sys.exit(2 if incomplete else 1 if digit or wrong or long_ or first or still or unclear else 0)


if __name__ == "__main__":
    main()
