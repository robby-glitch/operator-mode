"""features.py -- per-minute CAUSAL features for one (idx, day), from jarvis.build(fill=True) + the raw chain quotes.

Writes ONLY algo-lab/cache/feat_<IDX>_<day>.json. Reads tapemap/ read-only (jarvis.build writes nothing: verified by
grep of its call path, 1 Nov). A finished day is skipped on rerun (restart-safe).

Causality: every per-minute field at index i is what jarvis's per-minute series held at minute i (legs rows / action
words / count / speed / writers read minutes <= i; the frame's own test_causal_prefix). Day-level lists (pushes, sides,
signs, zone) carry their own known-at stamps (am / t / at) and are cut by the replay, never here. NOT stored on
purpose (non-causal): legs.pauses[*].after (an outcome), ctx.decode / ctx.read (live logs, back-filled on late days),
ctx.conf, ctx.marked.

Fills: for each minute the FIRST chain snapshot of that minute (ts >= HH:MM:00): {strike: [ce_bid, ce_ask, ce_ltp,
pe_bid, pe_ask, pe_ltp]} plus spot and expiry. A decision at the close of minute m fills at minute m+1's first snapshot.

Usage: python features.py [--idx NIFTY|SENSEX|both] [--day YYYY-MM-DD] [--all]
"""
import argparse
import datetime as dt
import gzip
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
TAPEMAP = os.path.join(os.path.dirname(HERE), "tapemap")
CACHE = os.path.join(HERE, "cache")
os.makedirs(CACHE, exist_ok=True)
sys.path.insert(0, TAPEMAP)
os.chdir(TAPEMAP)

import jarvis  # noqa: E402  (read-only: build() writes nothing)

WEEKDAY_EXPIRY = {"NIFTY": 1, "SENSEX": 3}   # Tue / Thu (calendar rule for the 22-28 Sep rows that carry no expiry)


def feat_path(idx, day):
    return os.path.join(CACHE, f"feat_{idx}_{day}.json")


def _open(p):
    return gzip.open(p, "rt", encoding="utf-8") if p.endswith(".gz") else open(p, encoding="utf-8")


def chain_quotes(idx, day, upto=None):
    """First snapshot per minute -> {"HH:MM": {"spot", "expiry", "q": {k: [cb, ca, cl, pb, pa, pl]}}}; also the last.
    upto "HH:MM": minutes before it only (the live loop's test of a past day)."""
    import glob
    ps = glob.glob(os.path.join("data", "chain", f"chain_{idx}_{day}.jsonl*"))
    if not ps:
        return {}, {}
    first, last = {}, {}
    with _open(ps[0]) as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            ts = r.get("ts") or ""
            if len(ts) < 5 or not r.get("spot"):
                continue
            m = ts[:5]
            if upto and m >= upto:
                continue
            q = {}
            for s in r.get("strikes") or ():
                ce, pe = s.get("ce") or {}, s.get("pe") or {}
                q[int(s["k"])] = [ce.get("bid"), ce.get("ask"), ce.get("ltp"), pe.get("bid"), pe.get("ask"), pe.get("ltp"),
                                  ce.get("oi"), pe.get("oi"), ce.get("iv"), pe.get("iv"), ce.get("delta"), pe.get("delta")]
            row = {"ts": ts, "spot": r["spot"], "expiry": r.get("expiry"), "q": q}
            if m not in first:
                first[m] = row
            last[m] = row
    return first, last


_SENSES = {}     # (path, idx) -> [bytes read, {minute: [ce_buy, ce_sell, pe_buy, pe_sell]}]: the live loop tail-reads a 190 MB file


def _ist_min(ms):
    return int(ms / 1000 + 19800) % 86400 // 60


def micro_rows(idx, day, d, mins, upto=None):
    """7 Nov (her "can we add that"): per minute, the reads that were not on the frame -- the book's top-5 depth imbalance,
    the option sweeps in `senses` (buy / sell swept qty on this index's CE and PE), the surface fit's skew `b` and its
    15-min change, India VIX and its 15-min change, BANKNIFTY's 5-min move. Each is None where the record has nothing.
    Causal: a minute's row uses only rows stamped inside that minute or before it."""
    import glob
    N = len(mins)
    ix = {t: i for i, t in enumerate(mins)}
    book = [None] * N
    for p in glob.glob(os.path.join("data", "book", f"book_{idx}_{day}.jsonl*")):
        with _open(p) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                m = _ist_min(r["t"])
                t = f"{m // 60:02d}:{m % 60:02d}"
                if t not in ix or (upto and t >= upto):
                    continue
                b, a = sum(x[1] for x in r.get("b") or ()), sum(x[1] for x in r.get("a") or ())
                tb, ts = r.get("tbq") or 0, r.get("tsq") or 0
                book[ix[t]] = {"top5": round((b - a) / (b + a), 2) if b + a else None, "all": round((tb - ts) / (tb + ts), 2) if tb + ts else None}
    sw = {}
    for p in glob.glob(os.path.join("data", "senses", f"senses_{day}.jsonl")):      # plain files only: the tail-read needs seek
        st = _SENSES.setdefault((p, idx), [0, {}])                 # one offset per file AND index: NIFTY's pass must not seek SENSEX past its rows
        size = os.path.getsize(p)
        if size < st[0]:
            st[0], st[1] = 0, {}
        with open(p, "rb") as f:
            f.seek(st[0])
            key, kind = f'"inst": "{idx}-'.encode(), b'"kind": "swept"'
            for raw in f:
                if kind not in raw or key not in raw:
                    continue
                try:
                    r = json.loads(raw)
                except ValueError:
                    continue
                t, side, ins = (r.get("t") or "")[:5], r.get("side"), r.get("inst") or ""
                if side not in ("buy", "sell") or ins[-2:] not in ("CE", "PE"):
                    continue
                row = st[1].setdefault(t, [0.0, 0.0, 0.0, 0.0])
                row[(0 if ins[-2:] == "CE" else 2) + (0 if side == "buy" else 1)] += r.get("qty") or 0
            st[0] = f.tell()
        sw = st[1]
    surf = [None] * N
    for p in glob.glob(os.path.join("data", "surface", f"surface_{day}.jsonl*")):
        with _open(p) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                t = (r.get("ts") or "")[11:16]
                if r.get("idx") == idx and t in ix and not (upto and t >= upto):
                    surf[ix[t]] = (r.get("a"), r.get("b"), r.get("c"))
    vix = [None] * N
    for ts, v, _src in (d.get("ctx") or {}).get("vix") or ():
        if ts in ix:
            vix[ix[ts]] = v
    bnf = d.get("bnf") or [None] * N
    out, last_s, last_v = [], None, None
    for i, t in enumerate(mins):
        if surf[i]:
            last_s = surf[i]
        if vix[i] is not None:
            last_v = vix[i]
        s15, v15 = surf[i - 15] if i >= 15 else None, vix[i - 15] if i >= 15 else None
        if s15 is None and i >= 15:
            s15 = next((surf[j] for j in range(i - 15, -1, -1) if surf[j]), None)
        if v15 is None and i >= 15:
            v15 = next((vix[j] for j in range(i - 15, -1, -1) if vix[j] is not None), None)
        x = sw.get(t)
        out.append({"book": book[i], "sweeps": [round(v) for v in x] if x else None,
                    "atm_iv": round(last_s[0], 4) if last_s and last_s[0] is not None else None,
                    "skew": round(last_s[1], 3) if last_s and last_s[1] is not None else None,
                    "skew15": round(last_s[1] - s15[1], 3) if last_s and s15 and None not in (last_s[1], s15[1]) else None,
                    "vix": last_v, "vix15": round(last_v - v15, 2) if last_v is not None and v15 is not None else None,
                    "bnf5": round(bnf[i] - bnf[i - 5], 1) if i >= 5 and bnf[i] is not None and bnf[i - 5] is not None else None})
    return out


def infer_expiry(idx, day, seen):
    if seen:
        return seen
    d = dt.date.fromisoformat(day)
    wd = WEEKDAY_EXPIRY[idx]
    ahead = (wd - d.weekday()) % 7
    return (d + dt.timedelta(days=ahead)).isoformat()


def extract(idx, day, fill=True, upto=None, save=True):
    """The day's features. The live loop calls it with fill=False (what live Jarvis sees), save=False (a partial day
    must never become the cache the evening run skips to) and, in its test, upto "HH:MM"."""
    t0 = time.time()
    d = jarvis.build(day, idx, upto=int(upto[:2]) * 60 + int(upto[3:]) if upto else None, fill=fill)
    mins = d["mins"]
    N = len(mins)
    rows = (d.get("legs") or {}).get("rows") or []
    act = (d.get("reads") or {}).get("action") or []
    spd = (d.get("reads") or {}).get("speed") or []
    wrt = (d.get("reads") or {}).get("writers") or []
    flips = ((d.get("legs") or {}).get("day") or {}).get("flips") or []
    sides = d.get("sides") or []
    tl = d.get("timeline") or []
    opt = (d.get("ctx") or {}).get("opt") or {}
    first_q, last_q = chain_quotes(idx, day, upto)
    exp_seen = next((v["expiry"] for v in first_q.values() if v.get("expiry")), None)
    expiry = infer_expiry(idx, day, exp_seen)
    dte = (dt.date.fromisoformat(expiry) - dt.date.fromisoformat(day)).days

    per = []
    hi = lo = None
    lam5 = []
    try:
        mic = micro_rows(idx, day, d, mins, upto)
    except Exception as e:                                        # the frame still builds; the reads say why they are missing
        mic = [{"why": f"could not check — micro reads failed: {type(e).__name__}: {e}"}] * N
    for i, t in enumerate(mins):
        r = rows[i] if i < len(rows) and rows[i].get("t") == t else {}
        a = act[i] if i < len(act) else {}
        s = spd[i] if i < len(spd) else {}
        w = wrt[i] if i < len(wrt) else {}
        fh, fl, fc, fo = d["fhi"][i], d["flo"][i], d["fut"][i], d["fo"][i]
        if fh is not None:
            hi = fh if hi is None else max(hi, fh)
        if fl is not None:
            lo = fl if lo is None else min(lo, fl)
        # effort per point, last 5 min (lots per point), vs the causal day median of 5-min blocks so far (>= 6 blocks)
        j0 = max(0, i - 4)
        vs = [d["fvol"][j] for j in range(j0, i + 1) if d["fvol"][j] is not None]
        hs = [d["fhi"][j] for j in range(j0, i + 1) if d["fhi"][j] is not None]
        ls = [d["flo"][j] for j in range(j0, i + 1) if d["flo"][j] is not None]
        lam = (sum(vs) / max(1.0, max(hs) - min(ls))) if vs and hs and ls and i - j0 == 4 else None
        if lam is not None and (i - 4) % 5 == 0:
            lam5.append(lam)
        med = statistics.median(lam5) if len(lam5) >= 6 else None
        lam_x = round(lam / med, 2) if lam is not None and med else None
        # latest Sides slot known at t (its own 5-min close t <= minute)
        sd_ = None
        for x in sides:
            if x.get("t") and x["t"] <= t:
                sd_ = x
            else:
                break
        tr = tl[i] if i < len(tl) and isinstance(tl[i], dict) else {}
        g = r.get("leg") or {}
        cnt = a.get("count") or {}
        per.append({
            "t": t, "fo": fo, "fh": fh, "fl": fl, "fc": fc, "spot": d["spot"][i], "vwap": d["vwap"][i], "sd": d["sd"][i],
            "vol": d["fvol"][i], "delta": d["flow"][i], "dsrc": d["flow_src"][i], "oi": d["oi"][i], "fsrc": d["f_src"][i],
            "hi": hi, "lo": lo, "lam": round(lam, 1) if lam is not None else None, "lam_x": lam_x,
            "lean": r.get("lean"), "lword": r.get("word"), "risk": len(r.get("risk") or ()),
            "leg": {k: g.get(k) for k in ("dir", "origin", "origin_t", "extreme", "extreme_t", "pts", "sigma_max", "toot",
                                            "fuelled", "retrace", "since", "quality", "k1")} if g else None,
            "aword": a.get("word"), "alean": a.get("lean"), "asince": a.get("since"),
            "W": cnt.get("with"), "A": cnt.get("against"),
            "pieces": [[p.get("k"), p.get("side"), p.get("text")] for p in (cnt.get("pieces") or ())],
            "spx": s.get("x"), "spw": s.get("word"), "spd": s.get("dir"), "d3": s.get("d3"),
            "wst": w.get("state"), "wdir": w.get("dir"), "wce": w.get("ce"), "wpe": w.get("pe"),
            "sides": sd_ and {"t": sd_.get("t"), "word": sd_.get("word"), "fuel_side": sd_.get("fuel_side"),
                              "uw": sd_.get("uw"), "c": sd_.get("c"), "p": sd_.get("p")},
            "flips": flips[i] if i < len(flips) else None,
            "wall": tr.get("wall"), "wall_side": tr.get("side"), "wall_state": tr.get("wall_state"),
            "fronts": [[f.get("k"), f.get("side"), f.get("state"), f.get("chg"), f.get("peak"), f.get("peak_at")]
                       for f in (tr.get("fronts") or ())][:4],
            "opt": opt.get(t),
            "micro": mic[i] if i < len(mic) else None,
        })
    out = {
        "idx": idx, "day": day, "N": N, "mins": mins, "lot": d.get("lot"), "step": d.get("step"), "bar": d.get("bar"),
        "strikes": d.get("strikes"), "expiry": expiry, "dte": dte, "expiry_src": "chain" if exp_seen else "calendar",
        "em": (d.get("ctx") or {}).get("em"), "levels": (d.get("ctx") or {}).get("levels"),
        "cpr": (d.get("ctx") or {}).get("cpr"), "rv": (d.get("ctx") or {}).get("rv"), "vp": (d.get("ctx") or {}).get("vp"),
        "health": {k: d["health"].get(k) for k in ("notes", "f_src", "holes", "chain_missing", "live_from", "dext")},
        "live_from": d.get("live_from"),
        "pushes": [{k: p.get(k) for k in ("t", "m", "dir", "lots", "k", "side", "ans", "am", "held", "held_at", "who",
                                           "effort", "p15", "p30", "src")} for p in (d.get("pushes") or ())],
        "sides": [{k: s.get(k) for k in ("t", "word", "fuel_side", "uw", "c", "p")} for s in sides],
        "signs": [{k: s.get(k) for k in ("t", "at", "isHigh", "n", "items", "driving", "px")} for s in (d.get("reads") or {}).get("signs") or ()],
        "zone": d.get("zone") or [],
        "notrade": (d.get("reads") or {}).get("notrade") or [],
        # v4 (6 Nov): Jarvis's market state + zone cards, as built (mstate.py). Each card carries its own `known`.
        "mstate": [{"t": r["t"], "word": r.get("word"), "dir": r.get("dir"), "conf": r.get("conf"),
                    "vol": (r.get("vol") or {}).get("word"), "expiry": r.get("expiry")} for r in d.get("mstate") or ()],
        "zone_cards": json.loads(json.dumps(d.get("zone_cards") or [], default=str)),
        "mstate_note": next((n for n in d["health"]["notes"] if "market state failed" in n), None),
        "per": per,
        "q_first": {m: {"ts": v["ts"], "spot": v["spot"], "q": v["q"]} for m, v in first_q.items()},
        "q_last": {m: {"ts": v["ts"], "spot": v["spot"], "q": {k: x[:6] for k, x in v["q"].items()}} for m, v in last_q.items()},
        "built_secs": round(time.time() - t0, 2), "built_at": dt.datetime.now().isoformat(timespec="seconds"),
    }
    if not save:
        return out
    tmp = feat_path(idx, day) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
    os.replace(tmp, feat_path(idx, day))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--idx", default="both")
    ap.add_argument("--day")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    idxs = ["NIFTY", "SENSEX"] if a.idx == "both" else [a.idx]
    days = jarvis.days()
    for idx in idxs:
        for day in ([a.day] if a.day else days[idx]):
            p = feat_path(idx, day)
            if os.path.exists(p) and not a.force:
                print(f"skip {idx} {day} (cached)", flush=True)
                continue
            try:
                o = extract(idx, day)
                print(f"done {idx} {day} N={o['N']} dte={o['dte']} secs={o['built_secs']} notes={len(o['health']['notes'])}", flush=True)
            except Exception as e:
                print(f"FAIL {idx} {day}: {type(e).__name__}: {e}", flush=True)


if __name__ == "__main__":
    main()
