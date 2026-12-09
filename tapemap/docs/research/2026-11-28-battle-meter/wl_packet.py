# -*- coding: utf-8 -*-
"""The reader's packet (AGREEMENT-2026-11-28.md section 15): ONE image per plan signal, everything as of its trigger close.
Top: the day on 3-min futures candles with her bands, first-15 range, previous day's high / low / close (fut), earlier
signals numbered. Then the 3-min delta with cumulative delta. Then a zoom of the last 45 minutes on 1-min candles, and
the 1-min delta with volume. A facts box lists what a trader would ask for. No bar after the trigger, no outcome, no label.
Research only, light mode. Run from the tapemap folder:
    python -X utf8 docs/research/2026-11-28-battle-meter/wl_packet.py <day> [<day> ...]   -> blind2/<day>/NN_HHMM_SIDE.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import wl_build as W
ruler, cb, M, HM, B = W.ruler, W.cb, W.M, W.HM, W.B
G, R = "#1e8449", "#c0392b"
OUT = os.environ.get("WL_OUT", "blind4")
AL = dict(x.split("=") for x in os.environ.get("WL_ALIAS", "").split(",") if "=" in x)   # day -> alias: hides the date from the reader


def candles(ax, xs, bars, w=0.7):
    for i, b in zip(xs, bars):
        col = G if b["c"] >= b["o"] else R
        ax.vlines(i, b["l"], b["h"], color=col, lw=0.8)
        ax.bar(i, abs(b["c"] - b["o"]) or 0.3, bottom=min(b["o"], b["c"]), width=w, color=col, edgecolor=col)


def run(day):
    ones = ruler.ones_of(day)
    if ones and "vwap" not in ones[0]:
        ones = [b for b in cb.vwap_bands(ones) if b]
    px = {o["t"]: o for o in ones}
    b3 = [b for b in ruler.bands(ones, 3) if b.get("vwap") is not None and b.get("u1") and b["u1"] > b["vwap"]]
    fl = B.load_flow(day) or {}
    dl, vol = fl.get("delta") or {}, fl.get("vol") or {}
    rows = sorted(W.build_day(day), key=lambda w: w["close"])
    pday, pv, pwhy = W.prev_session(day)
    pd = {}
    if pv:
        p15 = [b for b in pv if b["t"] <= "15:15"]
        pd = {"PDH": max(b["h"] for b in p15), "PDL": min(b["l"] for b in p15), "PDC": p15[-1]["c"]}
    out = os.path.join(HERE, OUT, AL.get(day, day))
    os.makedirs(out, exist_ok=True)
    nbar = (M("15:30") - M("09:15")) // 3
    f15 = [b for b in b3 if b["t"] < "09:30"]
    o0 = ones[0]
    for n, w in enumerate(rows, 1):
        S, k = (1 if w["side"] == "BUY" else -1), M(w["close"])
        bars = [b for b in b3 if b["t"] <= w["t"]]
        xs = [(M(b["t"]) - M("09:15")) // 3 for b in bars]
        P = bars[-1]["c"]
        fig, (ax, ad, az, azd) = plt.subplots(4, 1, figsize=(18, 14), facecolor="white", gridspec_kw={"height_ratios": [4.2, 1.2, 3.2, 1.2]})
        # ---- the day
        for key, col, lw in (("vwap", "#1f5fbf", 1.6), ("u1", "#b0b0b0", 0.6), ("d1", "#b0b0b0", 0.6), ("u2", R, 1.0), ("u3", R, 1.0), ("d2", G, 1.0), ("d3", G, 1.0)):
            ax.plot(xs, [b[key] for b in bars], color=col, lw=lw)
        ax.fill_between(xs, [b["u2"] for b in bars], [b["u3"] for b in bars], color=R, alpha=0.10)
        ax.fill_between(xs, [b["d3"] for b in bars], [b["d2"] for b in bars], color=G, alpha=0.10)
        candles(ax, xs, bars)
        lo, hi = min(b["l"] for b in bars), max(b["h"] for b in bars)
        pad = max((hi - lo) * 0.05, 3)
        lines = ([(max(b["h"] for b in f15), "first-15 high"), (min(b["l"] for b in f15), "first-15 low")] if f15 and w["t"] >= "09:30" else []) + \
                [(v, f"{nm} (fut)") for nm, v in pd.items()]
        for v, lab in lines:
            if lo - pad * 8 <= v <= hi + pad * 8:
                ax.axhline(v, color="#666666" if lab.startswith("first") else "#8e44ad", lw=0.8, ls="--")
                ax.text(nbar, v, lab + " ", va="bottom", ha="right", fontsize=8, color="#444444")
        earlier = []
        for j, e in enumerate(rows[:n], 1):
            eb = next((q for q in bars if q["t"] == e["t"]), None)
            if not eb:
                continue
            i, eS = (M(e["t"]) - M("09:15")) // 3, (1 if e["side"] == "BUY" else -1)
            y = eb["l"] - pad * 1.2 if eS > 0 else eb["h"] + pad * 1.2
            if e is w:
                ax.annotate(f"#{j} {e['side']} NOW", xy=(i, eb["l"] if eS > 0 else eb["h"]), xytext=(i, y - eS * pad * 3), ha="center",
                            va="top" if eS > 0 else "bottom", fontsize=10, fontweight="bold", arrowprops=dict(arrowstyle="-|>", color="black", lw=1.5),
                            bbox=dict(boxstyle="round", fc="#fff3b0", ec="black", lw=0.8))
            else:
                ax.text(i, y, f"#{j}", ha="center", va="top" if eS > 0 else "bottom", fontsize=9, fontweight="bold",
                        bbox=dict(boxstyle="circle", fc="white", ec="#444444", lw=0.8))
                bs = max([eS * ((q["h"] if eS > 0 else q["l"]) - e["px"]) for q in bars if q["t"] > e["t"] and (not e["stop"] or q["t"] < e["stop"])] or [0])
                st = (f"STOPPED {e['stop']}" if e["stop"] and e["stop"] <= w["close"] else f"still open {eS * (P - e['px']):+.0f} pts") + f" (best {bs:+.0f})"
                earlier.append(f"#{j} {e['side']} {e['close']} at {e['px']:.0f}: {st}")
        em = M(w["xbar"]) if isinstance(w.get("xbar"), str) else None
        ax.set_xlim(-1, nbar + 1); ax.set_ylim(min(lo, bars[-1]["d3"]) - pad * 4, max(hi, bars[-1]["u3"]) + pad * 4)
        ticks = list(range(0, nbar + 1, 10))
        for a in (ax, ad):
            a.set_xticks(ticks); a.set_xticklabels([HM(M("09:15") + 3 * t) for t in ticks], fontsize=8); a.set_xlim(-1, nbar + 1)
        ax.grid(axis="y", color="#eeeeee", lw=0.6)
        # ---- 3-min delta + cumulative delta
        cum, cx, cy, any_d = 0.0, [], [], False
        for i, b in zip(xs, bars):
            d = [dl.get(HM(m)) for m in range(M(b["t"]), M(b["t"]) + 3)]
            d = [v for v in d if v is not None]
            if d:
                any_d = True
                ad.bar(i, sum(d), width=0.7, color=G if sum(d) >= 0 else R)
                cum += sum(d); cx.append(i); cy.append(cum)
        ad.axhline(0, color="#888888", lw=0.6); ad.set_ylabel("3-min delta, lots", fontsize=8)
        if any_d:
            a2 = ad.twinx(); a2.plot(cx, cy, color="#1f5fbf", lw=1.2); a2.set_ylabel("cumulative delta", fontsize=8, color="#1f5fbf")
        else:
            ad.text(nbar / 2, 0, "no Dext delta on record for these bars (could not check)", ha="center", va="center", fontsize=9, color="#888888")
        # ---- zoom: the last 45 one-minute bars
        zm = [m for m in range(k - 45, k) if HM(m) in px]
        zb = [px[HM(m)] for m in zm]
        candles(az, zm, zb, 0.6)
        b3t = {M(b["t"]): b for b in bars}
        for key, col, lw in (("vwap", "#1f5fbf", 1.4), ("u2", R, 1.0), ("u3", R, 1.0), ("d2", G, 1.0), ("d3", G, 1.0), ("u1", "#b0b0b0", 0.6), ("d1", "#b0b0b0", 0.6)):
            pts = [(m, b3t[M("09:15") + (m - M("09:15")) // 3 * 3][key]) for m in zm if (M("09:15") + (m - M("09:15")) // 3 * 3) in b3t]
            if pts:
                az.step([p[0] for p in pts], [p[1] for p in pts], where="post", color=col, lw=lw)
        zlo, zhi = min(b["l"] for b in zb), max(b["h"] for b in zb)
        zp = max((zhi - zlo) * 0.08, 2)
        az.set_ylim(zlo - zp, zhi + zp); az.grid(axis="y", color="#eeeeee", lw=0.6)
        zt = [m for m in zm if m % 5 == 0]
        for a in (az, azd):
            a.set_xticks(zt); a.set_xticklabels([HM(m) for m in zt], fontsize=8); a.set_xlim(k - 46, k)
        az.set_title("Zoom: the last 45 minutes on 1-minute candles (bands are the 3-min bands)", fontsize=9, loc="left")
        zany = False
        av = azd.twinx()
        for m in zm:
            if vol.get(HM(m)):
                av.bar(m, vol[HM(m)], width=0.8, color="#dddddd", zorder=1)
            if dl.get(HM(m)) is not None:
                zany = True
                azd.bar(m, dl[HM(m)], width=0.5, color=G if dl[HM(m)] >= 0 else R, zorder=3)
        azd.set_zorder(av.get_zorder() + 1); azd.patch.set_visible(False)
        azd.axhline(0, color="#888888", lw=0.6); azd.set_ylabel("1-min delta, lots", fontsize=8); av.set_ylabel("volume (grey)", fontsize=8, color="#888888")
        if not zany:
            azd.text(k - 23, 0, "no Dext delta on record for these minutes (could not check)", ha="center", va="center", fontsize=9, color="#888888")
        # ---- the facts box
        # ---- what the round-1 reader asked for
        med = sorted(v for t_, v in vol.items() if v and t_ < w["close"])
        med = med[len(med) // 2] if med else None
        big = sorted(((vol.get(HM(m)) or 0, m) for m in zm), reverse=True)[:3]
        bigs = ";  ".join(f"{HM(m)} {v:.0f} lots (net {dl.get(HM(m), 0):+.0f}) at {px[HM(m)]['c']:.0f}" + (f", {v / med:.0f}x a normal minute" if med else "")
                          for v, m in sorted(big, key=lambda q: q[1]) if v) or "could not check (no Dext volume)"
        ll = lp = 0.0
        for m in range(k - 15, k):
            d_, v_, o_ = dl.get(HM(m)), vol.get(HM(m)), px.get(HM(m))
            if d_ is not None and v_ and o_:
                q_ = (v_ - S * d_) / 2.0
                ll += q_; lp += q_ * (o_["h"] + o_["l"] + o_["c"]) / 3.0
        late = (f"The pushers who hit in the last 15 min: {ll:.0f} lots at an average {lp / ll:.0f}; at this price they are "
                f"{'losing' if -S * (P - lp / ll) < 0 else 'in profit by'} {abs(P - lp / ll):.0f} pts per lot.") if ll else "The last 15 minutes' pushers: could not check (no Dext minutes)."
        prev = [e for e in rows[:n - 1] if e["side"] == w["side"] and e["stop"] and e["stop"] <= w["close"]]
        if prev:
            e = prev[-1]
            zs = [-S * (b["c"] - b["vwap"]) / (b["u1"] - b["vwap"]) for b in bars if b["t"] > e["t"]]
            left = f"Since the last stopped {e['side']} (#{rows.index(e) + 1}, {e['close']}), price's closest 3-min close to VWAP was {min(zs):+.1f}σ on the push side." if zs else ""
        else:
            left = "No stopped signal on this side earlier today."
        stopl = f"Stop: {w['risk']:.0f} pts from this close to just beyond the extreme." if isinstance(w.get("risk"), (int, float)) else "Stop distance: could not check."
        oi_now, a_m = px[HM(k - 1)].get("oi"), max(k - int(w.get("push_min") or 0), M("09:15"))
        oi_a = (px.get(HM(a_m)) or {}).get("oi")
        f = [f"Gap: {w.get('gap') or 'could not check'}" + (f" (the open is {o0['o'] - pd['PDC']:+.0f} pts against yesterday's close)" if pd else "") + (".   Previous session: " if day in AL else f".   Previous session {pday or 'n/a'}: ") +
             (", ".join(f"{nm} {v:.0f}" for nm, v in pd.items()) + " (fut)" if pd else f"levels could not be checked ({pwhy or 'no candles'})"),
             f"Zone depth: the extreme reached {w['extz']:.2f}σ.   Room: VWAP is {abs(w['room_pts']):.0f} pts away ({abs(w['room_sd']):.2f}σ), {'in the fade direction' if w['room_pts'] > 0 else 'ALREADY BEHIND: the close is past VWAP'}." if w.get("extz") is not None and w.get("room_sd") is not None else "Zone depth / room: could not check.",
             f"This push: price last closed on the other side of VWAP {int(w['push_min'])} min ago." if w.get("push_min") is not None else "This push: could not check.",
             (f"Futures OI: day {(oi_now - o0['oi']) / 1e3:+.0f}k with price {P - o0['o']:+.0f} pts" +
              (f";  in this push {(oi_now - oi_a) / 1e3:+.0f}k with price {P - px[HM(a_m)]['c']:+.0f} pts." if oi_a else ".")) if oi_now and o0.get("oi") else "Futures OI: could not check.",
             (f"Option writers near the money (OI Flow): the side that pushed price here holds {w['oi_share']:.0f}% of the day's writing" +
              (f"; their last 15 min is {w['oi_push']:.0f}% of their best 15 min today." if w.get("oi_push") is not None else ".")) if w.get("oi_share") is not None
             else "Option writers (OI Flow): not on record for this day (the rebuilt record ends 9 Nov).",
             ((f"Order flow in this push: the pushers were the net aggressors by {w['pdelta']:.0f} lots" if w['pdelta'] >= 0 else f"Order flow in this push: the pushers were NOT the net aggressors (the other side hit {-w['pdelta']:.0f} lots more and price still went the pushers' way)") + (f"; their hitting is {'losing' if w['fuel'] else 'in profit'} at this price by {abs(w['fuel_pts']):.0f} pts per lot." if w.get("fuel") is not None else ".")) if w.get("pdelta") is not None
             else f"Order flow in this push: could not check ({w.get('fuel_why') or 'no Dext minutes'}).",
             stopl + "   " + left, late, "Largest minutes of the last 45: " + bigs,
             "Earlier signals today, as if each had been taken:  " + ((chr(10) + "      ").join("   |   ".join(earlier[i:i + 3]) for i in range(0, len(earlier), 3)) if earlier else "none")]
        fig.suptitle(f"NIFTY fut, {AL.get(day, day)}{'  — EXPIRY DAY' if w['E'] else ''}.  Signal #{n}: {w['side']} at the trigger close {w['close']}, price {P:.0f}.  "
                     f"Everything ends at this minute.  Bar times are bar-open times.\n" + "\n".join(f), fontsize=9.5, x=0.01, ha="left", y=0.995, va="top", linespacing=1.35)
        fig.tight_layout(rect=(0, 0, 1, 0.895))
        fig.savefig(os.path.join(out, f"{n:02d}a.png"), dpi=88, facecolor="white")
        plt.close(fig)
    print(day, len(rows), "packets ->", out)


if __name__ == "__main__":
    for d in sys.argv[1:]:
        run(d)
