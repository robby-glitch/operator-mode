"""tools/jarvis_agent_replay.py -- THE AGENT ON A REPLAY MINUTE, offline (NOTEPAD A451).

    python tools/jarvis_agent_replay.py 2026-11-18 13:20 "signal is generating, check oi flow on 25200 CE and PE"
    python tools/jarvis_agent_replay.py 2026-11-18 13:20 "is the down move ending?" --real      (HER key: the active profile)
    python tools/jarvis_agent_replay.py 2026-11-18 13:20 --tools                                (every read tool's output, no model)
    python tools/jarvis_agent_replay.py 2026-11-18 13:20 --dump fixtures/x.json.gz              (the trimmed frame the tests use)

Run from the tapemap root. Builds the frame as it stood at that minute (jarvis.build + her plan), then runs jarvis_voice.agent
over it. WITHOUT --real the provider is INJECTED and scripted: it asks for the tools the question's words point at and then
writes a reply with no numbers, so the loop, the tools and the fence run with no key and no network. WITH --real the active
profile answers (🔑 AI on the Jarvis page: Gemini, Claude, any OpenAI-compatible endpoint, a local model).
Nothing live is touched: the voice log and the command log go to a temp folder (today's conversation and daily cap are not
used), a replay has no command door (draw / watch say "could not do"), and data/ is only read. Never an order."""
import argparse
import gzip
import json
import os
import re
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

KEEP = ("ok", "day", "idx", "lot", "step", "mins", "spot", "fut", "fhi", "flo", "fo", "oi", "vol", "fvol", "delta", "vwap", "sd",
        "nf", "sx", "bnf", "ladder", "runs", "pivots", "zone_cards", "call", "exec")


def frame(day, hm, idx="NIFTY"):
    """The frame at `hm` (exclusive, as the live frame at that clock minute) with her plan attached, and the voice's card."""
    import jarvis
    import jarvis_log
    import server
    fr = jarvis.build(day, idx, int(hm[:2]) * 60 + int(hm[3:5]))
    if fr.get("ok") and fr.get("mins") and idx == "NIFTY":
        fr["exec"] = server._exec_attach(fr, False)                 # live False: no forward log is written
    card = jarvis_log.card(fr, [], dict(server.EMPTY_STATE), [])
    if card.get("ok"):
        card = dict(card, why=list((fr.get("call") or {}).get("why") or []), flow=server._day_flow(fr),
                    signals=[{k: m.get(k) for k in ("t", "side", "label")} for m in (fr.get("exec") or {}).get("marks") or ()])
    return fr, card


def trimmed(fr):
    """The frame cut to what jarvis_tools reads (a test fixture): the series, the ladder, the call, the plan."""
    out = {k: fr[k] for k in KEEP if k in fr}
    out["legs"] = {"rows": ((fr.get("legs") or {}).get("rows") or [])[-3:]}
    out["mstate"] = [{k: m.get(k) for k in ("t", "word", "since", "why", "line")} for m in fr.get("mstate") or ()]
    out["reads"] = {"action": [{"word": (a or {}).get("word")} for a in (fr.get("reads") or {}).get("action") or ()]}
    cx = fr.get("ctx") or {}
    out["ctx"] = {k: cx.get(k) for k in ("levels", "vp", "vp_why", "bada")}
    return out


def scripted(question):
    """An INJECTED chat provider: round 1 asks for the tools the question's words point at, round 2 answers with no number."""
    q, state = question.lower(), {"n": 0}
    ks = [int(x.replace(",", "")) for x in re.findall(r"\b\d{2},?\d{3}\b", question)]
    calls = [{"name": "option_oi", "args": {"strikes": ks}}] if ks else []
    for words, name, args in ((("oi", "writer", "ladder", "call", "put"), "ladder", {"n": 4}), (("flow", "delta", "cvd", "dext"), "flow", {"minutes": 20}),
                              (("future", "fut "), "futures", {}), (("trend", "structure", "swing"), "structure", {}),
                              (("signal", "plan", "zone", "fade", "ride"), "plan", {}), (("level", "pdh", "lvn", "wall"), "levels", {}),
                              (("trade", "hold", "turn"), "trade", {}), (("effort", "absor"), "effort", {})):
        if any(w in q for w in words) and not any(c["name"] == name for c in calls):
            calls.append({"name": name, "args": args})
    calls = (calls or [{"name": "structure", "args": {}}, {"name": "flow", "args": {}}])[:4]

    def chat(system, msgs, specs):
        state["n"] += 1
        if state["n"] == 1:
            return {"text": "", "calls": [dict(c, id=f"c{i}") for i, c in enumerate(calls)]}
        return {"text": "Looked at: " + ", ".join(c["name"] for c in calls)
                + "\nRead: the scripted provider does not reason; the tool results above are what a model would read.\n"
                  "Run again with --real to hear the active AI profile's own read."}
    return chat


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("day")
    ap.add_argument("hm")
    ap.add_argument("question", nargs="?", default="what is the read right now?")
    ap.add_argument("--idx", default="NIFTY")
    ap.add_argument("--real", action="store_true", help="ask the active AI profile (her key) instead of the scripted provider")
    ap.add_argument("--tools", action="store_true", help="print every read tool's output and stop (no model)")
    ap.add_argument("--dump", help="write the trimmed frame + card (json.gz) and stop")
    ap.add_argument("--force", action="store_true", help="run in market hours (a replay build takes CPU from the live server)")
    a = ap.parse_args()
    lt = time.localtime()
    if not a.force and lt.tm_wday < 5 and "09:15" <= time.strftime("%H:%M", lt) < "15:40":
        sys.exit("could not run — a replay builds after 15:40, never in market hours (--force overrides)")
    import jarvis_cmd
    import jarvis_tools
    import jarvis_voice
    tmp = tempfile.mkdtemp(prefix="jarvis_replay_")
    jarvis_voice.DIR = jarvis_cmd.DIR = tmp                          # never today's voice / command log
    fr, card = frame(a.day, a.hm, a.idx.upper())
    if not fr.get("ok") or not fr.get("mins"):
        sys.exit(f"could not build {a.idx} {a.day} {a.hm}: {fr.get('why') or 'no minutes'}")
    print(f"FRAME {fr['idx']} {fr['day']} to {fr['mins'][-1]} · {len(fr['mins'])} minutes · card {'ok' if card.get('ok') else card.get('why')}")
    if a.dump:
        with gzip.open(a.dump, "wt", encoding="utf-8") as f:
            json.dump({"frame": trimmed(fr), "card": card}, f, ensure_ascii=False, default=str)
        print(f"wrote {a.dump} ({os.path.getsize(a.dump):,} bytes)")
        return
    ctx = {"frame": fr}                                              # a replay: no command door, no hold record, no peers
    if a.tools:
        for name in jarvis_tools.TOOLS:
            if name not in jarvis_tools.ACTIONS:
                print(f"\n===== {name}\n{jarvis_tools.run(name, {}, ctx)}")
        return
    seen = []
    real_run = jarvis_tools.run
    jarvis_tools.run = lambda n, g, c: (seen.append((n, g)), real_run(n, g, c))[1]
    res = jarvis_voice.agent(card, a.question, ctx, provider=None if a.real else scripted(a.question))
    jarvis_tools.run = real_run
    print(f"\nSHE: {a.question}")
    for n, g in seen:
        print(f"\n--- tool {n} {json.dumps(g, ensure_ascii=False)}\n{real_run(n, g, ctx)}")
    print(f"\nJARVIS ({res.get('provider')}{' · fell back: ' + str(res.get('why')) if res.get('fell_back') else ''})")
    for ln in res.get("lines") or ():
        print("  " + ln)
    print("looked at: " + (" · ".join(res.get("tools") or []) or "nothing") + (f"\nnote: {res['note']}" if res.get("note") else ""))


if __name__ == "__main__":
    main()
