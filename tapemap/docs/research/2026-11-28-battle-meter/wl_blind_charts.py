# -*- coding: utf-8 -*-
"""Blind charts for a story read (AGREEMENT-2026-11-28.md section 14): one chart per plan signal, CUT AT ITS TRIGGER CLOSE.
Nothing after the trigger bar is drawn and no outcome is written anywhere. 3-min futures candles, her VWAP bands, the
first-15 range, the 3-min Dext delta below, earlier signals with their state at that moment (stopped / open, marked at
this trigger's price). Research only, light mode. Run from the tapemap folder:
    python -X utf8 docs/research/2026-11-28-battle-meter/wl_blind_charts.py <day> [<day> ...]   -> blind/<day>/NN_HHMM_SIDE.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import wl_build as W
ruler, cb, M, HM, B = W.ruler, W.cb, W.M, W.HM, W.B


def run(day):
    ones = ruler.ones_of(day)
    if ones and "vwap" not in ones[0]:
        ones = [b for b in cb.vwap_bands(ones) if b]
    b3 = [b for b in ruler.bands(ones, 3) if b.get("vwap") is not None and b.get("u1") and b["u1"] > b["vwap"]]
    fl = B.load_flow(day)
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    out = os.path.join(HERE, "blind", day)
    os.makedirs(out, exist_ok=True)
    nbar = (M("15:30") - M("09:15")) // 3
    f15 = [b for b in b3 if b["t"] < "09:30"]
    for n, w in enumerate(rows, 1):
        bars = [b for b in b3 if b["t"] <= w["t"]]                     # up to and including the trigger bar: nothing later
        x0 = {b["t"]: (M(b["t"]) - M("09:15")) // 3 for b in bars}
        xs = [x0[b["t"]] for b in bars]
        fig, (ax, ad) = plt.subplots(2, 1, figsize=(17, 9.5), facecolor="white", sharex=True, gridspec_kw={"height_ratios": [4, 1]})
        for k, col, lw in (("vwap", "#1f5fbf", 1.6), ("u1", "#b0b0b0", 0.6), ("d1", "#b0b0b0", 0.6), ("u2", "#c0392b", 1.0),
                           ("u3", "#c0392b", 1.0), ("d2", "#1e8449", 1.0), ("d3", "#1e8449", 1.0)):
            ax.plot(xs, [b[k] for b in bars], color=col, lw=lw)
        ax.fill_between(xs, [b["u2"] for b in bars], [b["u3"] for b in bars], color="#c0392b", alpha=0.10)
        ax.fill_between(xs, [b["d3"] for b in bars], [b["d2"] for b in bars], color="#1e8449", alpha=0.10)
        for b in bars:
            i, col = x0[b["t"]], ("#1e8449" if b["c"] >= b["o"] else "#c0392b")
            ax.vlines(i, b["l"], b["h"], color=col, lw=0.8)
            ax.bar(i, abs(b["c"] - b["o"]) or 0.3, bottom=min(b["o"], b["c"]), width=0.7, color=col, edgecolor=col)
            d = [fl["delta"].get(HM(m)) for m in range(M(b["t"]), M(b["t"]) + 3)] if fl and fl.get("delta") else []
            d = [v for v in d if v is not None]
            if d:
                ad.bar(i, sum(d), width=0.7, color="#1e8449" if sum(d) >= 0 else "#c0392b")
        if f15 and w["t"] >= "09:30":
            for v, lab in ((max(b["h"] for b in f15), "first-15 high"), (min(b["l"] for b in f15), "first-15 low")):
                ax.axhline(v, color="#666666", lw=0.8, ls="--")
                ax.text(nbar, v, lab + " ", va="bottom", ha="right", fontsize=8, color="#444444")
        lo, hi = min(b["l"] for b in bars), max(b["h"] for b in bars)
        pad = max((hi - lo) * 0.05, 3)
        P = bars[-1]["c"]
        for e in rows[:n]:
            if e["t"] not in x0:
                continue
            i, S, b, me = x0[e["t"]], (1 if e["side"] == "BUY" else -1), next(q for q in bars if q["t"] == e["t"]), e is w
            if me:
                txt = f"{e['side']} {e['close']}  NOW\nstop beyond the extreme"
            elif e["stop"] and e["stop"] <= w["close"]:
                txt = f"{e['side']} {e['close']}\nSTOPPED {e['stop']}"
            else:
                txt = f"{e['side']} {e['close']}\nstill open {S * (P - e['px']):+.0f}"
            ax.annotate(txt, xy=(i, b["l"] if S > 0 else b["h"]), xytext=(i, (b["l"] if S > 0 else b["h"]) - S * pad * (3.5 if me else 2.0)),
                        ha="center", va="top" if S > 0 else "bottom", fontsize=10 if me else 8, fontweight="bold" if me else "normal",
                        arrowprops=dict(arrowstyle="-|>", color="#000000" if me else "#888888", lw=1.5 if me else 0.8),
                        bbox=dict(boxstyle="round", fc="#fff3b0" if me else "white", ec="#000000" if me else "#bbbbbb", lw=0.8))
        ticks = list(range(0, nbar + 1, 10))
        ad.set_xticks(ticks)
        ad.set_xticklabels([HM(M("09:15") + 3 * t) for t in ticks], fontsize=9)
        ax.set_xlim(-1, nbar + 1)
        ax.set_ylim(lo - pad * 7, hi + pad * 7)
        ax.grid(axis="y", color="#eeeeee", lw=0.6)
        ad.axhline(0, color="#888888", lw=0.6)
        if not ad.patches:
            ad.text(nbar / 2, 0.5, "no Dext delta on record for these bars (could not check)", ha="center", va="center", fontsize=9, color="#888888")
        ad.set_ylabel("3-min delta (lots)", fontsize=8)
        ad.set_facecolor("white"); ax.set_facecolor("white")
        ax.set_title(f"NIFTY fut 3-min, {day}{'  — EXPIRY DAY' if w['E'] else ''}: signal {n}, {w['side']} at the trigger close {w['close']} "
                     f"(price {P:.0f}). Chart ends here. Red band = SELL zone +2σ..+3σ, green = BUY zone −2σ..−3σ, blue = VWAP.", fontsize=10, loc="left")
        fig.tight_layout()
        fig.savefig(os.path.join(out, f"{n:02d}_{w['close'].replace(':', '')}_{w['side']}.png"), dpi=100, facecolor="white")
        plt.close(fig)
    print(day, len(rows), "charts ->", out)


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
