# -*- coding: utf-8 -*-
"""Charts of the three real winners the walk left (AGREEMENT-2026-11-28.md section 12): 3-min futures candles, her VWAP
bands, every plan signal of the day with the walk's label, and the bars the label counted as a band walk.
Research only, light mode. Run from the tapemap folder:  python -X utf8 docs/research/2026-11-28-battle-meter/wl_chart.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import wl_build as W
from wl_test import name
ruler, cb, M = W.ruler, W.cb, W.M

PICK = [("2026-11-11", "09:51"), ("2026-10-28", "10:27"), ("2026-10-07", "12:12")]   # day, trigger CLOSE of the left winner


def chart(day, close):
    ones = ruler.ones_of(day)
    if ones and "vwap" not in ones[0]:
        ones = [b for b in cb.vwap_bands(ones) if b]
    b3 = [b for b in ruler.bands(ones, 3) if b.get("vwap") is not None and b.get("u1") and b["u1"] > b["vwap"]]
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    x = {b["t"]: i for i, b in enumerate(b3)}
    fig, ax = plt.subplots(figsize=(17, 8), facecolor="white")
    ax.set_facecolor("white")
    xs = range(len(b3))
    for k, col, lw in (("vwap", "#1f5fbf", 1.6), ("u1", "#b0b0b0", 0.6), ("d1", "#b0b0b0", 0.6), ("u2", "#c0392b", 1.0), ("u3", "#c0392b", 1.0),
                       ("d2", "#1e8449", 1.0), ("d3", "#1e8449", 1.0)):
        ax.plot(xs, [b[k] for b in b3], color=col, lw=lw)
    ax.fill_between(xs, [b["u2"] for b in b3], [b["u3"] for b in b3], color="#c0392b", alpha=0.10, label="SELL zone  +2σ to +3σ")
    ax.fill_between(xs, [b["d3"] for b in b3], [b["d2"] for b in b3], color="#1e8449", alpha=0.10, label="BUY zone  −2σ to −3σ")
    for i, b in enumerate(b3):
        up = b["c"] >= b["o"]
        col = "#1e8449" if up else "#c0392b"
        ax.vlines(i, b["l"], b["h"], color=col, lw=0.8)
        ax.bar(i, abs(b["c"] - b["o"]) or 0.3, bottom=min(b["o"], b["c"]), width=0.7, color=col, edgecolor=col)
    f15 = [b for b in b3 if b["t"] < "09:30"]
    if f15:
        for v, lab in ((max(b["h"] for b in f15), "first-15 high"), (min(b["l"] for b in f15), "first-15 low")):
            ax.axhline(v, color="#666666", lw=0.8, ls="--")
            ax.text(len(b3) - 1, v, " " + lab, va="bottom", ha="right", fontsize=8, color="#444444")
    lo, hi = min(b["l"] for b in b3), max(b["h"] for b in b3)
    pad = (hi - lo) * 0.04
    note = ""
    for w in rows:
        if w["t"] not in x:
            continue
        i, S = x[w["t"]], (1 if w["side"] == "BUY" else -1)
        b = b3[i]
        me = w["close"] == close
        y = b["l"] - pad if S > 0 else b["h"] + pad
        ax.annotate(f"{w['side']} {w['close']}\n{name(w)}\nalone {w['pts']:+.0f}" if w["pts"] is not None else f"{w['side']} {w['close']}\nno outcome",
                    xy=(i, b["l"] if S > 0 else b["h"]), xytext=(i, y - S * pad * (4.5 if me else 2.2)), ha="center",
                    va="top" if S > 0 else "bottom", fontsize=10 if me else 8, fontweight="bold" if me else "normal",
                    color="#000000" if me else "#555555", arrowprops=dict(arrowstyle="-|>", color="#000000" if me else "#888888", lw=1.6 if me else 0.8),
                    bbox=dict(boxstyle="round", fc="#fff3b0" if me else "white", ec="#000000" if me else "#bbbbbb", lw=0.8))
        if me:
            # the bars the label counted: the 20 bars before the bar holding the extreme, closes beyond 2 sd on the push side
            em = M(w["ext_at"]) if w.get("ext_at") else M(w["t"])
            eb = M("09:15") + (em - M("09:15")) // 3 * 3
            pre = [q for q in b3 if q["t"] <= w["t"] and M(q["t"]) < eb][-20:]
            wk = [q for q in pre if -S * (q["c"] - q["vwap"]) / (q["u1"] - q["vwap"]) > 2]
            ax.scatter([x[q["t"]] for q in wk], [q["c"] for q in wk], s=70, facecolors="none", edgecolors="#7d3c98", lw=1.8, zorder=5,
                       label="close beyond 2σ, counted as band walk")
            exb = next((q for q in b3 if M(q["t"]) == eb), None)
            if exb:
                ax.scatter([x[exb["t"]]], [exb["l"] if S > 0 else exb["h"]], marker="*", s=220, color="#000000", zorder=6, label="the extreme")
            note = (f"Label saw: longest run of closes beyond 2σ = {w['walk2']} (3 or more = band walk) · day type {w['type']} · "
                    f"other zone visited: {'yes' if w['other_zone'] else 'no'} · first-15 range: {w['f15']}")
    ticks = [i for i, b in enumerate(b3) if b["t"][3:] in ("00", "30") or i == 0]
    ax.set_xticks(ticks)
    ax.set_xticklabels([b3[i]["t"] for i in ticks], fontsize=9)
    ax.set_xlim(-1, len(b3) + 1)
    ax.set_ylim(lo - pad * 9, hi + pad * 9)
    ax.grid(axis="y", color="#eeeeee", lw=0.6)
    ax.set_title(f"NIFTY fut, 3-min, {day}: the winner the walk LEFT is the yellow box\n{note}", fontsize=11, loc="left")
    ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white")
    out = os.path.join(HERE, f"chart_{day}.png")
    fig.tight_layout()
    fig.savefig(out, dpi=110, facecolor="white")
    plt.close(fig)
    me = next(w for w in rows if w["close"] == close)
    print(f"{day} {me['side']} {close}: walk2 {me['walk2']} walk1 {me['walk1']} type {me['type']} other_zone {me['other_zone']} f15 {me['f15']} "
          f"fade_vw {me['fade_vw']} trend {me['trend']} ext_at {me.get('ext_at')} bars_ext {me.get('bars_ext')} extz {me['extz']} -> {out}")


if __name__ == "__main__":
    for d, c in PICK:
        chart(d, c)
