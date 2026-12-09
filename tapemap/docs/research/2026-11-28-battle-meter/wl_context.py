# -*- coding: utf-8 -*-
"""The context image for the reader (AGREEMENT-2026-11-28.md section 18.4): one image per NIFTY plan signal, everything as
of its trigger close. Top: the last three sessions and today so far on 15-min NIFTY futures candles (the continuous
chart). Below: SENSEX and BANKNIFTY futures today on 3-min candles with their own bands. Text: the three-index sync
facts and the tool's own reads logged live at that minute. No bar after the trigger, no outcome.
Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/wl_context.py <day> [...]  -> blind4/<day>/NNb.png"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import wl_build as W
import wl_sync as SY
from wl_packet import candles, G, R, OUT, AL
ruler, cb, M, HM, X = W.ruler, W.cb, W.M, W.HM, W.X


def last_row(path, close, idx="NIFTY"):
    """The last logged row strictly before the trigger close minute (logged live, so causal)."""
    try:
        rows = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    except (OSError, ValueError):
        return None
    rows = [r for r in rows if r.get("idx", idx) == idx and isinstance(r.get("t"), str) and r["t"][:5] < close]
    return rows[-1] if rows else None


def run(day):
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    idxs = {i: SY.bars3(day, i) for i in ("NIFTY", "SENSEX", "BANKNIFTY")}
    today = ruler.ones_of(day)
    prev, d = [], day
    for _ in range(8):
        d = X.prev_weekday(d)
        c = [b for b in ruler.ones_of(d) if b.get("c") is not None]
        if len(c) >= 300:
            prev.append((d, c, X.contract_changed(day, d)))
        if len(prev) == 3:
            break
    prev.reverse()
    out = os.path.join(HERE, OUT, AL.get(day, day))
    os.makedirs(out, exist_ok=True)
    data = os.path.join(W.B.TM, "data")
    for n, w in enumerate(rows, 1):
        S = 1 if w["side"] == "BUY" else -1
        fig = plt.figure(figsize=(18, 12.5), facecolor="white")
        gs = fig.add_gridspec(2, 2, height_ratios=[1.15, 1])
        am, a1, a2 = fig.add_subplot(gs[0, :]), fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
        # ---- the continuous chart: three sessions + today so far, 15-min
        x, ticks, labs = 0, [], []
        for dd, c, chg in prev + [(day, [b for b in today if b["t"] < w["close"]], False)]:
            b15 = cb.resample([q for q in c if q], 15)
            xs = list(range(x, x + len(b15)))
            candles(am, xs, b15, 0.7)
            ticks.append(x + len(b15) / 2); labs.append(("earlier session" if day in AL and dd != day else "" if day in AL else dd[5:]) + (" (old contract: prices shifted)" if chg else "") + (" TODAY so far" if dd == day else ""))
            x += len(b15) + 2
            am.axvline(x - 1, color="#bbbbbb", lw=0.8)
        am.set_xticks(ticks); am.set_xticklabels(labs, fontsize=9)
        am.grid(axis="y", color="#eeeeee", lw=0.6); am.set_facecolor("white")
        am.set_title("NIFTY fut, the last three sessions and today so far, 15-minute candles (continuous)", fontsize=10, loc="left")
        # ---- the other two indices today, cut at the same minute
        facts = []
        for ax, i in ((a1, "SENSEX"), (a2, "BANKNIFTY")):
            b3 = [b for b in idxs[i][0] if b["t"] <= w["t"]]
            ax.set_facecolor("white")
            if len(b3) < 2:
                ax.text(0.5, 0.5, f"{i}: no candles on record (could not check)", ha="center", transform=ax.transAxes); continue
            xs = [(M(b["t"]) - M("09:15")) // 3 for b in b3]
            for key, col, lw in (("vwap", "#1f5fbf", 1.5), ("u1", "#b0b0b0", 0.6), ("d1", "#b0b0b0", 0.6), ("u2", R, 1.0), ("u3", R, 1.0), ("d2", G, 1.0), ("d3", G, 1.0)):
                ax.plot(xs, [b[key] for b in b3], color=col, lw=lw)
            ax.fill_between(xs, [b["u2"] for b in b3], [b["u3"] for b in b3], color=R, alpha=0.10)
            ax.fill_between(xs, [b["d3"] for b in b3], [b["d2"] for b in b3], color=G, alpha=0.10)
            candles(ax, xs, b3)
            lo, hi = min(b["l"] for b in b3), max(b["h"] for b in b3)
            pad = (hi - lo) * 0.08 or 1
            ax.set_ylim(min(lo, b3[-1]["d3"]) - pad, max(hi, b3[-1]["u3"]) + pad)
            nb = (M("15:30") - M("09:15")) // 3
            tk = list(range(0, nb + 1, 20))
            ax.set_xticks(tk); ax.set_xticklabels([HM(M("09:15") + 3 * t) for t in tk], fontsize=8); ax.set_xlim(-1, nb + 1)
            ax.grid(axis="y", color="#eeeeee", lw=0.6)
            ax.set_title(f"{i} fut today, 3-min, its own bands, cut at {w['close']}", fontsize=10, loc="left")
        for i in ("NIFTY", "SENSEX", "BANKNIFTY"):
            b3 = [b for b in idxs[i][0] if b["t"] <= w["t"]]
            if len(b3) < 6:
                facts.append(f"{i}: could not check"); continue
            r = SY.read(idxs[i][0], idxs[i][1], w["t"], S)
            zc = (b3[-1]["c"] - b3[-1]["vwap"]) / (b3[-1]["u1"] - b3[-1]["vwap"])
            hi_new = max(b["h"] for b in b3[-5:]) >= max(b["h"] for b in b3)
            lo_new = min(b["l"] for b in b3[-5:]) <= min(b["l"] for b in b3)
            facts.append(f"{i}: now {zc:+.1f}σ from its VWAP; new day high in the last 15 min: {'YES' if hi_new else 'no'}; new day low: {'YES' if lo_new else 'no'}; "
                         f"its own {w['side']} trigger in the last 9 min: {'could not check' if r['sig'] is None else 'YES' if r['sig'] else 'no'}")
        rd = last_row(os.path.join(data, "read", f"read_{day}.jsonl"), w["close"])
        jv = last_row(os.path.join(data, "jarvis", f"call_{day}.jsonl"), w["close"])
        tool = ["THE TOOL'S OWN READS, logged live at that minute (her TapeMap; the words are the tool's):",
                ("  READ " + rd["t"][:5] + f": word {rd.get('word')}, direction {rd.get('dir')}, since {rd.get('since')}, writers {(rd.get('writers') or {}).get('cls')}, flow {rd.get('flow')}") if rd else "  READ: not logged before this minute (could not check)",
                ("  JARVIS " + jv["t"][:5] + f": {jv.get('word')} / {jv.get('state')}, lean {jv.get('lean')} since {jv.get('since')}; pieces with {(jv.get('count') or {}).get('with')} against {(jv.get('count') or {}).get('against')}; "
                 + str(jv.get('leg') or '')[:150]) if jv else "  JARVIS: not logged before this minute (could not check)",
                ("  JARVIS wrong-line: " + str(jv.get("wrong_line"))[:170]) if jv and jv.get("wrong_line") else ""]
        fig.suptitle(f"CONTEXT for NIFTY signal #{n} ({w['side']} at the trigger close {w['close']}), {AL.get(day, day)}.  Everything ends at this minute.\n"
                     "THREE-INDEX SYNC (each index against its own VWAP bands):\n  " + "\n  ".join(facts) + "\n" + "\n".join(t for t in tool if t),
                     fontsize=9.5, x=0.01, ha="left", y=0.995, va="top", linespacing=1.35)
        fig.tight_layout(rect=(0, 0, 1, 0.865))
        fig.savefig(os.path.join(out, f"{n:02d}b.png"), dpi=88, facecolor="white")
        plt.close(fig)
    print(day, len(rows), "context images ->", out)


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
