"""shadow.py -- the evening shadow. Every complete session recorded after the research window gets three lines replayed
on it, once, after the close:
  demo_sell  the demo, corrected, no filter (RESULTS.md: the forward hypothesis)    replay.py --filters none
  demo_buy   the same triggers, buy the same-side ATM (the demo's K6 comparator)   replay.py --filters none --expr buy
  v2         the quant's v2, one walk-forward fold per forward day (rho learns from every earlier day)
  v3         5 Nov review: v2's risk layer at her 2-5 lots, a fixed expression (buy A, sell B / C), no fly. Scored
             from 6 Nov; its 28 earlier days are IN-SAMPLE (quant/out/v3_insample_trades.jsonl)
  v4         6 Nov: her zone as Jarvis's market state + zone card judge it (v4.py, review/V4.md). Scored from v4.V4_FROM;
             its SKIP cards are counted apart: `no` (a read said no) vs `unread` (could not check)
Since 5 Nov every line fills the nearest quoted strike when the planned one is unquoted (logged as `fallback` on the row)
and v2 / v3 size 2-5 lots (replay.P / replay2.V; DESIGN.md §8).
Writes one line per day to shadow/ledger.jsonl and rewrites shadow/SCOREBOARD.md with the kill rules of RESULTS.md §8
and quant/RESULTS.md §8. NO ORDER PATH, no network: reads tapemap/data, writes only algo-lab/{cache,out,quant/cache,
shadow}. A missed evening is caught up on the next run (every unscored complete day is scored).

    python shadow.py                     score every complete, unscored day (the scheduled run: weekdays 16:10)
    python shadow.py --day 2026-11-02    re-score one forward day (replaces its ledger line)
    python shadow.py --after 2026-10-27 --dir shadow_test    test: treat 28-30 Oct as forward days
"""
import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), "tapemap", "data")
sys.path.insert(0, os.path.join(HERE, "quant"))
IDXS = ("NIFTY", "SENSEX")
LINES = ("demo_sell", "demo_buy", "v2", "v3", "v4", "v5", "v6", "v7")
V3_FROM = "2026-11-06"   # the first forward day of v3; every earlier day is in-sample
from v4 import V4_FROM   # noqa: E402  the first forward day of v4
from v5 import V5_FROM   # noqa: E402  the first forward day of v5 (7 Nov: the anchored-VWAP pullback, NIFTY only)
from v6 import V6_FROM   # noqa: E402  the first forward day of v6 (7 Nov: SIGMA, her VWAP-sigma brainstorm corrected)
from v7 import V7_FROM   # noqa: E402  the first forward day of v7 (17 Nov: ONE, v4's fade + v6's pullback behind gates)
CLOSED_AT = "15:50"     # F&O records to 15:40: a day is complete after this (or any earlier date)
PY = os.path.join(os.path.dirname(sys.executable), "python.exe")    # pythonw (the scheduled run) -> its console twin


def recorded(day, idx):
    return all(glob.glob(os.path.join(DATA, k, f"{k}_{idx}_{day}.jsonl*")) for k in ("book", "chain"))


def complete_days(after):
    now = dt.datetime.now()
    days = {os.path.basename(p).split("_")[2][:10] for p in glob.glob(os.path.join(DATA, "book", "book_*_*.jsonl*"))}
    return sorted(d for d in days if d > after and (d < now.date().isoformat() or f"{now:%H:%M}" >= CLOSED_AT)
                  and any(recorded(d, i) for i in IDXS))


def run(*args):
    p = subprocess.run([PY, *args], cwd=HERE, capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "PYTHONUTF8": "1"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if p.returncode or "FAIL" in p.stdout:
        raise RuntimeError(f"{args[0]}: {(p.stdout + p.stderr)[-600:]}")
    return p.stdout


def build(day):
    """The two caches a day needs (each skips a finished day): the demo's features and v2's chainx."""
    import chainx
    for idx in IDXS:
        if recorded(day, idx):
            run("features.py", "--idx", idx, "--day", day)
            chainx.extract(glob.glob(os.path.join(DATA, "chain", f"chain_{idx}_{day}.jsonl*"))[0], idx, day)


def demo(day, line, *extra):
    run("replay.py", "--day", day, "--filters", "none", "--tag", f"shadow_{line}", *extra)
    with open(os.path.join(HERE, "out", f"trades_shadow_{line}_{day}.jsonl"), encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def v2(fwd, upto, after):
    """v2's own walk-forward, extended: its 5 research folds (cut at `after`), then one fold per forward day."""
    import replay2 as R2
    folds = [[d for d in R2.DAYS[i:i + 5] if d <= after] for i in range(0, 25, 5)]
    R2.FOLDS = [f for f in folds if f] + [[d] for d in fwd if d <= upto]
    return R2.run_all(IDXS, frozenset(), upto_day=upto)[0]


def v3(days):
    """v3 on each day (no learned quantity, so no folds). After v2() in the same process (rv tables, FOLDS)."""
    import replay2 as R2
    if R2.V["on_share"] is None:
        R2.rv_tables()
    out = []
    for d in days:
        objs = {i: o for i in IDXS for o in [R2.D.load(i, d)] if o}
        out += R2.run_pair(d, objs, {}, line="v3")[0]
    return out


def v4day(day):
    """v4 on one day's caches (built by build()) -> (rows, skip rows)."""
    import replay as D
    import v4
    rows, sk = [], []
    for idx in IDXS:
        o = D.load(idx, day) if recorded(day, idx) else None
        r, s = v4.run_day(o) if o else ([], [])
        rows, sk = rows + r, sk + s
    return rows, sk


def v5day(day):
    """v5 on the day's NIFTY cache -> (rows, skip rows). A failure is said in the ledger, never a silent zero."""
    import replay as D
    import v5
    try:
        o = D.load(v5.IDX, day) if recorded(day, v5.IDX) else None
        return v5.run_day(o) if o else ([], [{"idx": v5.IDX, "day": day, "t": None, "setup": "HM", "skip": "unread",
                                             "why": f"could not check — no cache for {v5.IDX}"}])
    except Exception as e:                                       # the other lines score; the reason is on the row
        return [], [{"idx": v5.IDX, "day": day, "t": None, "setup": "HM", "skip": "unread", "why": f"could not check — v5 failed: {type(e).__name__}: {e}"}]


def v6day(day):
    """v6 SIGMA on the day's caches, both indices -> (rows, skip rows). A failure is said, never a silent zero."""
    import replay as D
    import v6
    rows, sk = [], []
    for idx in v6.IDXS:
        try:
            o = D.load(idx, day) if recorded(day, idx) else None
            r, s = v6.run_day(o) if o else ([], [{"idx": idx, "day": day, "t": None, "setup": "FD", "skip": "unread",
                                                 "why": f"could not check — no cache for {idx}"}])
        except Exception as e:
            r, s = [], [{"idx": idx, "day": day, "t": None, "setup": "FD", "skip": "unread", "why": f"could not check — v6 failed: {type(e).__name__}: {e}"}]
        rows, sk = rows + r, sk + s
    return rows, sk


def v7day(day):
    """v7 ONE on the day's NIFTY cache -> (rows, skip rows). A failure is said in the ledger, never a silent zero."""
    import replay as D
    import v7
    try:
        o = D.load(v7.IDX, day) if recorded(day, v7.IDX) else None
        return v7.run_day(o) if o else ([], [{"idx": v7.IDX, "day": day, "t": None, "setup": "Z", "skip": "unread",
                                             "why": f"could not check — no cache for {v7.IDX}"}])
    except Exception as e:
        return [], [{"idx": v7.IDX, "day": day, "t": None, "setup": "Z", "skip": "unread", "why": f"could not check — v7 failed: {type(e).__name__}: {e}"}]


# ---- the scoreboard ----------------------------------------------------------------------------------------------------
def legs(r):
    if r.get("legs"):
        return " ".join(f"{'+' if x['qty'] > 0 else '-'}{x['cp']}{x['k']}" for x in r["legs"])
    return f"{'-' if r['side'] == 'SELL' else '+'}{r['opt']}{r['strike']}"


def per_lot(r):
    return r["rs_per_lot"] if "rs_per_lot" in r else r["rs"] / r["lots"]


def cells(rows, by_setup=True):
    """Per line, per (idx, setup) -- or per idx -- then the line's total: counts and sums only, never a rate."""
    out = []
    for ln, rs in rows.items():
        groups = {}
        for r in rs:
            groups.setdefault((r["idx"], r["setup"] if by_setup else "all"), []).append(r)
        for (idx, setup), g in sorted(groups.items()) + [(("all", "all"), rs)]:
            R = [r["R"] for r in g]
            out.append({"line": ln, "idx": idx, "setup": setup, "n": len(g), "w": sum(x > 0 for x in R),
                        "R": round(sum(R), 2), "R_wo_best": round(sum(R) - max(R, default=0), 2),
                        "pts": None if idx == "all" else round(sum(r["prem_pts"] for r in g), 1),   # never pooled across indices
                        "rs_lot": round(sum(per_lot(r) for r in g))})
    return out


def table(cs):
    out = ["| line | idx | setup | n | W / L | R | R without best | premium pts | ₹ per lot | verdict |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for c in cs:
        pts = "—" if c["pts"] is None else f"{c['pts']:+.1f}"
        out.append(f"| {c['line']} | {c['idx']} | {c['setup']} | {c['n']} | {c['w']} / {c['n'] - c['w']} | {c['R']:+.2f} | "
                   f"{c['R_wo_best']:+.2f} | {pts} | {c['rs_lot']:+,} | {'INCONCLUSIVE' if c['n'] < 15 else 'n ≥ 15'} |")
    return out


def kill_rules(rows):
    s, b, v = rows["demo_sell"], rows["demo_buy"], rows["v2"]

    def pick(rs, setup, idx=None):
        return [r for r in rs if r["setup"] == setup and idx in (None, r["idx"])]

    def wo_best(rs, k):
        return sum(r[k] for r in rs) - max((r[k] for r in rs), default=0)

    out = []

    def rule(rid, what, n, need, hit):
        out.append({"id": rid, "what": what, "n": n, "need": need, "hit": bool(hit)})

    for idx in IDXS:
        for setup, rid in (("A", "K1/K2"), ("B", "K4")):
            g = pick(s, setup, idx)
            rule(rid, f"demo {setup} {idx}: < 10 of 20 premium-positive, or sum without best ≤ 0 → KILL", len(g), 20,
                 len(g) >= 20 and (sum(r["prem_pts"] > 0 for r in g) < 10 or wo_best(g, "prem_pts") <= 0))
    a = pick(s, "A")
    streak = worst = 0
    for r in a:
        streak = streak + 1 if r["exit_why"].startswith("STOP") and r["R"] <= -0.8 else 0
        worst = max(worst, streak)          # once hit it stays flagged: her review clears it, not the next win
    rule("K3", "demo A: 3 STOPs in a row at ≤ −0.8R → pause A 5 sessions", streak, 3, worst >= 3)
    c = pick(s, "C")
    rule("K5", "demo C: R sum ≤ 0 at 15 → KILL C", len(c), 15, len(c) >= 15 and sum(r["R"] for r in c) <= 0)
    gap = sum(r["prem_pts"] for r in pick(b, "A")) - sum(r["prem_pts"] for r in a)
    rule("K6", f"demo A: buy beats sell by ≥ 100 pts at 20 → to her (now {gap:+.0f})", len(a), 20, len(a) >= 20 and gap >= 100)
    bad = [r for r in s if r["side"] == "SELL" and r["dte"] == 0 and r["R"] <= -3]
    rule("K7", "demo: a sold 0-DTE row ≤ −3R → no sold 0 DTE after 11:00", len(bad), 1, bool(bad))
    va = pick(v, "A")
    rule("F-K1", "v2 A: R sum ≤ 0 or < 18 wins at 40 → KILL A", len(va), 40,
         len(va) >= 40 and (sum(r["R"] for r in va) <= 0 or sum(r["R"] > 0 for r in va) < 18))
    for setup in ("B", "C"):
        g = pick(v, setup)
        rule("F-K3", f"v2 {setup}: R sum ≤ 0 at 30 → KILL", len(g), 30, len(g) >= 30 and sum(r["R"] for r in g) <= 0)
    cum = peak = dd3 = 0.0
    for r in rows.get("v3", []):
        cum += r["R"]
        peak = max(peak, cum)
        dd3 = min(dd3, cum - peak)
    rule("V3-K6", f"v3: −6R from peak → stop, her review (now {dd3:+.1f}R)", round(-dd3, 1), 6, dd3 <= -6)
    big = sum(r["R"] < -1.5 for r in v[-20:])
    rule("F-K5", "v2: 3 of the last 20 lose > 1.5× planned → halt, re-price", big, 3, big >= 3)
    cum = peak = dd = 0.0
    for r in v:
        cum += r["R"]
        peak = max(peak, cum)
        dd = min(dd, cum - peak)
    rule("F-K6", f"v2: −6R from peak → stop, her review (now {dd:+.1f}R)", round(-dd, 1), 6, dd <= -6)
    bad = [r for r in v if r["side"] == "SELL" and r["dte"] == 0 and r["R"] <= -2]
    rule("F-K10", "v2: a sold 0-DTE structure ≤ −2R → no short premium on 0 DTE", len(bad), 1, bool(bad))
    h = rows.get("v5", [])                                       # v5.py's docstring: KILL
    rule("V5-K1", "v5: futures points without the best ≤ 0 at 20 rows → KILL", len(h), 20,
         len(h) >= 20 and wo_best([r for r in h if r["fut_pts"] is not None], "fut_pts") <= 0)
    hp, hm = [r for r in h if r["setup"] == "HM+"], [r for r in h if r["setup"] == "HM"]
    per = lambda g: sum(per_lot(r) for r in g) / len(g) if g else 0.0   # noqa: E731
    rule("V5-K2", "v5: HM+ ₹/lot per trade ≤ HM's at 15 each → the card is retired", min(len(hp), len(hm)), 15,
         len(hp) >= 15 and len(hm) >= 15 and per(hp) <= per(hm))
    cum = peak = dd5 = 0.0
    for r in h:
        cum += r["R"]
        peak = max(peak, cum)
        dd5 = min(dd5, cum - peak)
    rule("V5-K3", f"v5: −6R from peak → stop, her review (now {dd5:+.1f}R)", round(-dd5, 1) or 0.0, 6, dd5 <= -6)
    g6 = rows.get("v6", [])                                      # v6.py's docstring: KILL per playbook
    for pb in ("FD", "PB", "GG"):
        g = [r for r in g6 if r.get("pb") == pb and r["fut_pts"] is not None]
        rule("V6-K1", f"v6 {pb}: futures points without the best ≤ 0 at 20 rows → that playbook is switched off", len(g), 20,
             len(g) >= 20 and wo_best(g, "fut_pts") <= 0)
    cum = peak = dd6 = 0.0
    for r in g6:
        cum += r["R"]
        peak = max(peak, cum)
        dd6 = min(dd6, cum - peak)
    rule("V6-K3", f"v6: −6R from peak → stop, her review (now {dd6:+.1f}R)", round(-dd6, 1) or 0.0, 6, dd6 <= -6)
    g7 = rows.get("v7", [])                                      # v7.py's docstring: KILL per gear
    for gear, name in ((1, "fade"), (2, "pullback")):
        g = [r for r in g7 if r.get("gear") == gear]
        rule("V7-K1", f"v7 gear {gear} ({name}): R without the best ≤ 0 at 20 rows → that gear is switched off", len(g), 20,
             len(g) >= 20 and wo_best(g, "R") <= 0)
    cum = peak = dd7 = 0.0
    for r in g7:
        cum += r["R"]
        peak = max(peak, cum)
        dd7 = min(dd7, cum - peak)
    rule("V7-K3", f"v7: −6R from peak → stop, her review (now {dd7:+.1f}R)", round(-dd7, 1) or 0.0, 6, dd7 <= -6)
    return out


def chart(o):
    """7 Nov (her "that day's chart"): the frame's futures as her 3-min bars from 09:15, each with the session VWAP and
    sigma at its last minute -> [[t, o, h, l, c, vwap, sd], ...]. A bar with no futures price is left out."""
    out, cur = [], None
    for p in o.get("per") or ():
        if p.get("fc") is None:
            continue
        m = int(p["t"][:2]) * 60 + int(p["t"][3:5])
        k = (m - 555) // 3
        if cur is None or cur[0] != k:
            if cur:
                out.append(cur[1])
            b0 = 555 + 3 * k
            cur = [k, [f"{b0 // 60:02d}:{b0 % 60:02d}", p.get("fo") or p["fc"], p.get("fh") or p["fc"], p.get("fl") or p["fc"], p["fc"], None, None]]
        b = cur[1]
        b[2], b[3], b[4] = max(b[2], p.get("fh") or p["fc"]), min(b[3], p.get("fl") or p["fc"]), p["fc"]
        b[5], b[6] = p.get("vwap"), p.get("sd")
    if cur:
        out.append(cur[1])
    return [[b[0]] + [round(x, 1) if isinstance(x, (int, float)) else None for x in b[1:]] for b in out]


def trow(ln, r, kind):
    """One trade for the tab's ledger and chart markers: when it fired, where, why it ended. kind forward | seen."""
    return {"line": ln, "kind": kind, "idx": r["idx"], "day": r["day"], "setup": r["setup"], "dir": r.get("dir"),
            "side": r["side"], "legs": legs(r), "entry_t": r["entry_t"], "exit_t": r["exit_t"],
            "entry_fc": r.get("entry_fc"), "exit_fc": r.get("exit_fc"), "stop": r.get("stop_fut"), "stop_last": r.get("stop_last"),
            "target": r.get("target_fut"), "fut_pts": r.get("fut_pts"), "prem_pts": round(r["prem_pts"], 1),
            "rs_lot": round(per_lot(r)), "R": r.get("R"), "exit": r["exit_why"], "steps": r.get("steps"),
            "strength": [r.get("strength0"), r.get("strength_max"), r.get("strength_exit")] if "strength0" in r else None,
            "margin": r.get("margin"), "card": (r.get("reads") or {}).get("card") if isinstance(r.get("reads"), dict) else None}


# v5 / v6 have no research record before their forward days: their in-sample run checks (seen days, IN-SAMPLE) are shown
SEEN = {"v5": "review/out/v5_insample_rows.jsonl", "v6": "review/out/v6_insample_rows.jsonl"}


def trades_and_charts(ledger, research):
    """Every trade row the tab can show (forward from the ledger, seen from the research / in-sample files) and the 3-min
    chart of every index-day they touch, from the lab's cache (built by features.py; a day without a cache has no chart)."""
    import replay as D
    rows = [trow(ln, r, "forward") for d in sorted(ledger) for ln in LINES for r in ledger[d]["lines"].get(ln, [])]
    rows += [trow(ln, r, "seen") for ln, rs in research.items() for r in rs]
    for ln, p in SEEN.items():
        p = os.path.join(HERE, p)
        if os.path.exists(p):
            rows += [trow(ln, json.loads(x), "seen") for x in open(p, encoding="utf-8")]
    charts = {}
    for idx, day in sorted({(r["idx"], r["day"]) for r in rows}):
        o = D.load(idx, day)
        if o:
            charts[f"{idx}|{day}"] = chart(o)
    return rows, charts


# The 25 research days (22 Sep - 30 Oct), every row already looked at: context for the tab, never proof.
RESEARCH = {"demo_sell": ["out/trades_q_sell_itm_in_in.jsonl", "out/trades_q_sell_itm_hold_hold.jsonl"],
            "demo_buy": ["out/trades_q_buy_in_in.jsonl", "out/trades_q_buy_hold_hold.jsonl"],
            "v2": ["quant/out/v2_core_trades.jsonl"],
            "v3": ["quant/out/v3_insample_trades.jsonl"]}          # 28 days, IN-SAMPLE (the split was chosen after looking)


def panel(ledger):
    """Everything the TapeMap Algo tab (GET /api/algo) and SCOREBOARD.md show, as data."""
    days = sorted(ledger)
    rows = {ln: sorted((r for d in days for r in ledger[d]["lines"].get(ln, [])), key=lambda r: (r["day"], r["entry_t"]))
            for ln in LINES}
    research = {}
    for ln, ps in RESEARCH.items():
        ps = [os.path.join(HERE, p) for p in ps]
        if all(os.path.exists(p) for p in ps):
            research[ln] = [json.loads(x) for p in ps for x in open(p, encoding="utf-8")]
    latest = None
    if days:
        e = ledger[days[-1]]
        latest = {"day": days[-1], "idx": e["idx"],
                  "rows": [{"line": ln, "idx": r["idx"], "setup": r["setup"], "side": r["side"], "legs": legs(r),
                            "entry_t": r["entry_t"], "exit_t": r["exit_t"], "prem_pts": round(r["prem_pts"], 1), "R": r["R"],
                            "exit": r["exit_why"]} for ln in LINES for r in e["lines"].get(ln, [])],
                  "no_trade": [ln for ln in LINES if not e["lines"].get(ln)]}
    trades, charts = trades_and_charts(ledger, research)
    return {"ok": True, "built_at": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "sessions": len(days),
            "trades": trades, "charts": charts,
            "first": days[0] if days else None, "last": days[-1] if days else None,
            "why_empty": None if days else "no forward session scored yet: each weekday is scored after the close (16:10)",
            "forward": cells(rows), "kills": kill_rules(rows), "latest": latest,
            "v4_skips": {k: sum(s["skip"] == k for d in days for s in ledger[d].get("v4_skips") or ()) for k in ("no", "unread", "v4")},
            "v5_skips": {k: sum(s["skip"] == k for d in days for s in ledger[d].get("v5_skips") or ()) for k in ("no", "unread", "v5")},
            "v6_skips": {k: sum(s["skip"] == k for d in days for s in ledger[d].get("v6_skips") or ()) for k in ("no", "unread", "v6")},
            "v7_skips": {k: sum(s["skip"] == k for d in days for s in ledger[d].get("v7_skips") or ()) for k in ("no", "unread", "v7")},
            "research": cells(research, by_setup=False), "research_days": "22 Sep – 30 Oct (25 days, all seen) · v3: 22 Sep – 5 Nov, IN-SAMPLE"}


def scoreboard(p):
    out = [f"# Shadow scoreboard: {p['sessions']} forward session(s)" + (f", {p['first']} → {p['last']}" if p["last"] else ""),
           "", f"Rewritten {p['built_at']} by `shadow.py`. A paper replay after the close: nothing was "
           "placed. R is on each line's own risk (demo: delta × stop × 1.25; v2: the loss at the stop priced from the "
           "chain), so compare R within a line. Under 15 trades a cell is INCONCLUSIVE.", "", "## Totals", ""]
    out += table(p["forward"])
    out += ["", "## Kill rules (RESULTS.md §8, quant/RESULTS.md §8)", "", "| rule | what | progress | state |", "|---|---|---|---|"]
    out += [f"| {k['id']} | {k['what']} | {k['n']} of {k['need']} | {'**TRIGGERED**' if k['hit'] else 'watching'} |"
            for k in p["kills"]]
    sk = p.get("v4_skips") or {}
    out += ["", f"v4 cards not traded: SKIP on a read {sk.get('no', 0)} · SKIP could not check {sk.get('unread', 0)} · "
            f"v4's own refusal (in a trade, 15:00, no quote) {sk.get('v4', 0)}. Per row: ledger.jsonl `v4_skips`."]
    sk = p.get("v5_skips") or {}
    out += [f"v5 home-band pokes not traded: a read said no {sk.get('no', 0)} · could not check {sk.get('unread', 0)} · "
            f"v5's own refusal (in a trade, 15:00, no quote) {sk.get('v5', 0)}. Per row: ledger.jsonl `v5_skips`."]
    sk = p.get("v6_skips") or {}
    out += [f"v6 SIGMA arms and triggers not traded: a read said no {sk.get('no', 0)} · could not check {sk.get('unread', 0)} · "
            f"v6's own refusal (in a trade, 15:00, no quote) {sk.get('v6', 0)}. Per row: ledger.jsonl `v6_skips`."]
    sk = p.get("v7_skips") or {}
    out += [f"v7 cards and pullbacks not traded: a read said no {sk.get('no', 0)} · could not check {sk.get('unread', 0)} · "
            f"v7's own refusal (a gate, in a trade, 15:00, no quote) {sk.get('v7', 0)}. Per row: ledger.jsonl `v7_skips`."]
    out += ["", "K8 / F-K8 (live reads vs this replay) and K10 / F-K9 (blind minutes) need the live CARD: check by hand."]
    if p["latest"]:
        out += ["", f"## Latest session: {p['latest']['day']}", "",
                "| line | idx | setup | legs | entry → exit | premium pts | R | exit |", "|---|---|---|---|---|---|---|---|"]
        out += [f"| {r['line']} | {r['idx']} | {r['setup']} | {r['legs']} | {r['entry_t']} → {r['exit_t']} | "
                f"{r['prem_pts']:+.1f} | {r['R']:+.2f} | {r['exit']} |" for r in p["latest"]["rows"]]
        out += [f"| {ln} | | | no trade | | | | |" for ln in p["latest"]["no_trade"]]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day")
    ap.add_argument("--after", default="2026-10-30")          # the last research day (both studies end here)
    ap.add_argument("--dir", default="shadow")
    a = ap.parse_args()
    sd = os.path.join(HERE, a.dir)
    os.makedirs(sd, exist_ok=True)
    if sys.stdout is None:                                      # pythonw (the scheduled run): log to a file
        sys.stdout = sys.stderr = open(os.path.join(sd, "run.log"), "a", encoding="utf-8")
    try:
        led_p = os.path.join(sd, "ledger.jsonl")
        ledger = {}
        if os.path.exists(led_p):
            with open(led_p, encoding="utf-8") as f:
                ledger = {e["day"]: e for e in map(json.loads, f)}
        fwd = complete_days(a.after)
        if a.day and a.day not in fwd:
            raise SystemExit(f"{a.day} is not a complete forward day (after {a.after})")
        todo = [a.day] if a.day else [d for d in fwd if d not in ledger]
        print(f"{dt.datetime.now():%Y-%m-%d %H:%M} shadow: {len(fwd)} forward day(s), to score: {todo or 'none'}", flush=True)
        ok = []
        for d in todo:
            try:
                build(d)
                ok.append(d)
            except Exception as e:                              # not written: the next run retries it
                print(f"  {d}: cache build failed, retried next run: {e}", flush=True)
        if ok:
            v2rows = v2(fwd, max(ok), a.after)
            v3rows = v3([d for d in ok if d >= V3_FROM])
            for d in ok:
                lines = {"demo_sell": demo(d, "sell"), "demo_buy": demo(d, "buy", "--expr", "buy"),
                         "v2": [r for r in v2rows if r["day"] == d]}
                if d >= V3_FROM:                                # v3's forward record starts 6 Nov (her review, 5 Nov)
                    lines["v3"] = [r for r in v3rows if r["day"] == d]
                sk4 = None
                if d >= V4_FROM:                                # v4's forward record (review/V4.md)
                    lines["v4"], sk4 = v4day(d)
                ledger[d] = {"day": d, "scored_at": f"{dt.datetime.now():%Y-%m-%d %H:%M}",
                             "idx": [i for i in IDXS if recorded(d, i)], "lines": lines}
                if sk4 is not None:
                    ledger[d]["v4_skips"] = sk4
                if d >= V5_FROM:                                # v5's forward record (v5.py's docstring)
                    lines["v5"], ledger[d]["v5_skips"] = v5day(d)
                if d >= V6_FROM:                                # v6's forward record (v6.py's docstring)
                    lines["v6"], ledger[d]["v6_skips"] = v6day(d)
                if d >= V7_FROM:                                # v7's forward record (v7.py's docstring)
                    lines["v7"], ledger[d]["v7_skips"] = v7day(d)
                print(f"  {d}: " + " · ".join(f"{ln} {len(rs)} trade(s)" for ln, rs in lines.items()), flush=True)
            with open(led_p + ".tmp", "w", encoding="utf-8") as f:
                f.writelines(json.dumps(ledger[d], ensure_ascii=False) + "\n" for d in sorted(ledger))
            os.replace(led_p + ".tmp", led_p)
        p = panel(ledger)
        with open(os.path.join(sd, "SCOREBOARD.md"), "w", encoding="utf-8") as f:
            f.write(scoreboard(p))
        with open(os.path.join(sd, "panel.json.tmp"), "w", encoding="utf-8") as f:     # the Algo tab reads it (GET /api/algo)
            json.dump(p, f, ensure_ascii=False)
        os.replace(os.path.join(sd, "panel.json.tmp"), os.path.join(sd, "panel.json"))
    except Exception:
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
