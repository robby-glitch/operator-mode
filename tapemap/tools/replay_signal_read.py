"""A548: THE SIGNAL READ on a past signal, after the close only. Description, never a score.

    python tools/replay_signal_read.py 2026-12-01 11:36 OUTDIR          # the packet the model would be sent
    python tools/replay_signal_read.py 2026-12-01 11:36 OUTDIR --ask    # and ONE call to her cloud AI

The frame is built as of the signal's close (its 3-min bar began HH:MM; minutes after it do not exist). The voice log goes
to OUTDIR, never data/."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(sys.path[0])

import jarvis          # noqa: E402
import jarvis_voice    # noqa: E402
import server          # noqa: E402


def main(day, t, out, ask=False):
    upto = int(t[:2]) * 60 + int(t[3:5]) + 3            # the bar's last minute (t + 2) is complete at t + 3
    fr = dict(jarvis.build(day, "NIFTY", upto, False), live=False)
    fr["exec"] = server._exec_attach(fr, False)
    mk = next((m for m in (fr["exec"].get("marks") or []) if m.get("t") == t), None)
    assert mk, f"no signal at {t} on {day}: {[m.get('t') for m in fr['exec'].get('marks') or []]}"
    ctx = {"frame": fr, "peers": {i: jarvis.build(day, i, upto, False) for i in ("SENSEX", "BANKNIFTY")}}
    os.makedirs(out, exist_ok=True)
    jarvis_voice.DIR = out
    r = jarvis_voice.signal_read("NIFTY", mk, ctx, provider=None if ask else (lambda system, user: "(not asked)"))
    pk = [x for x in jarvis_voice._rows() if x.get("kind") == "packet"][-1]["packet"]
    with open(os.path.join(out, f"packet_{day}_{t.replace(':', '')}.txt"), "w", encoding="utf-8") as f:
        f.write(pk)
    print(f"packet {len(pk):,} chars · state {fr['exec'].get('state')} · provider {r['provider']} · why {r.get('why')}")
    print("\n".join(r["lines"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], "--ask" in sys.argv)
