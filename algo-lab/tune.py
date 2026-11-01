"""tune.py -- the IN-SAMPLE comparison of the algo's variants (exits x expression x filters x close), per setup.

Loads every cached day once, runs replay.run_day in-process per variant, prints one compact table. IN-SAMPLE ONLY by
construction (replay.IN_DAYS); the hold-out is never read here. Counts and sums; a cell under 15 is INCONCLUSIVE.

    python tune.py [--setup A|B|C] [--idx both|NIFTY|SENSEX] [--out out/tune_<setup>.md]
"""
import argparse
import itertools
import json
import os
import statistics

import replay

HERE = os.path.dirname(os.path.abspath(__file__))


def load_all(idxs, days):
    data = {}
    for idx in idxs:
        for day in days:
            o = replay.load(idx, day)
            if o:
                data[(idx, day)] = o
    return data


def run(data, P, setups):
    P = dict(P, setups=setups)
    rows, skipped = [], []
    for (idx, day), o in data.items():
        r, s = replay.run_day(o, P, "tune")
        rows += r
        skipped += s
    return rows, skipped


def line(rows, label):
    c = replay.cell(rows)
    if c["n"] == 0:
        return f"| {label} | 0 | – | – | – | – | – | – | no rows |"
    return (f"| {label} | {c['n']} | {c['wins']}/{c['losses']} | {c['prem_sum']:+.1f} | {c['sum_wo_best']:+.1f} | "
            f"{c['fut_sum']:+.0f} | {c['R_sum']:+.2f} | {c['R_mean']:+.2f} | ₹{c['rs_sum']:+,} | {c['verdict']} |")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--setup", default="A")
    ap.add_argument("--idx", default="both")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    idxs = ["NIFTY", "SENSEX"] if a.idx == "both" else [a.idx]
    data = load_all(idxs, replay.IN_DAYS)
    base = dict(replay.P)
    out = [f"# tune · setup {a.setup} · IN-SAMPLE {replay.IN_DAYS[0]} → {replay.IN_DAYS[-1]} · {len(data)} (idx, day) frames",
           "", "| variant | n | W/L | prem pts | wo best | fut pts | R sum | R mean | ₹ (lots 2–5) | verdict |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    if a.setup in ("A", "B"):
        grid = list(itertools.product(["palat", "stop", "trail"], ["sell", "buy", "sell_itm"], ["15:00", "15:20"]))
        for ex, expr, close in grid:
            P = dict(base, exit=ex, expr=expr, close_at=close, filters="none")
            rows, _ = run(data, P, a.setup)
            out.append(line(rows, f"{ex} · {expr} · close {close} · no filter"))
            for idx in idxs:
                out.append(line([r for r in rows if r["idx"] == idx], f"&nbsp;&nbsp;{idx}"))
        out += ["", "## the atlas tells as filters (on the exit/expression chosen above: trail · sell · 15:00)", "",
                "| filter | n | W/L | prem pts | wo best | fut pts | R sum | R mean | ₹ | verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
        for flt in ["none", "flips0", "writers", "capped", "wall", "flips0,writers", "writers,wall", "flips0,writers,wall"]:
            P = dict(base, exit="trail", expr="sell", close_at="15:00", filters=flt)
            rows, sk = run(data, P, a.setup)
            out.append(line(rows, f"{flt} (skipped {len([s for s in sk if s['setup']==a.setup and s['why'].startswith('filter')])})"))
        out += ["", "## every in-sample row of setup " + a.setup + " (trail · sell · 15:00 · no filter), with the atlas tells", "",
                "| idx | day | t | dir | leg | z | flips | writers | Sides | wall ahead | W/A | prem | fut | R | exit |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        P = dict(base, exit="trail", expr="sell", close_at="15:00", filters="none")
        rows, _ = run(data, P, a.setup)
        for r in sorted(rows, key=lambda r: (r["day"], r["idx"])):
            rd = r["reads"]
            out.append(f"| {r['idx']} | {r['day']} | {r['entry_t']} | {r['dir']} | {(rd.get('leg') or {}).get('pts')} | {rd.get('z')} | {rd.get('flips')} | "
                       f"{rd['writers'][0]} | {(rd.get('sides') or {}).get('word')} | {(rd.get('wall_ahead') or [None])[0]} | {rd.get('W')}/{rd.get('A')} | "
                       f"{r['prem_pts']:+.1f} | {r['fut_pts']:+.0f} | {r['R']:+.2f} | {r['exit_why']} |")
    else:  # C: the zone fade
        for stop_u in (0.5, 1.0):
            for gate in ("§1d", "none"):
                P = dict(base, rzf_stop_u=stop_u, close_at="15:00")
                if gate == "none":
                    P["rzf_gate"] = "none"
                rows, sk = run(data, P, "C")
                out.append(line(rows, f"stop {stop_u}U · gate {gate} · target VWAP"))
                for idx in idxs:
                    out.append(line([r for r in rows if r["idx"] == idx], f"&nbsp;&nbsp;{idx}"))
                for side in ("short_call", "short_put"):
                    out.append(line([r for r in rows if r["structure"] == side], f"&nbsp;&nbsp;{side}"))
        out += ["", "## every in-sample C row (stop 0.5U · §1d gate)", "", "| idx | day | t | side | strike | front | Sides | writers | lam_x | prem | fut | R | exit |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        rows, _ = run(data, dict(base, rzf_stop_u=0.5), "C")
        for r in sorted(rows, key=lambda r: (r["day"], r["idx"])):
            rd = r["reads"]
            out.append(f"| {r['idx']} | {r['day']} | {r['entry_t']} | {r['structure']} | {r['strike']} | {rd.get('front')} | {(rd.get('sides') or {}).get('word')} | {rd['writers'][0]} | {rd.get('lam_x')} | {r['prem_pts']:+.1f} | {r['fut_pts']:+.0f} | {r['R']:+.2f} | {r['exit_why']} |")
    text = "\n".join(out)
    print(text)
    path = a.out or os.path.join(HERE, "out", f"tune_{a.setup}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    print(f"\n-> {path}")


if __name__ == "__main__":
    main()
