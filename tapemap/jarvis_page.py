"""THE JARVIS PAGE'S DAY (A529): one Jarvis frame -> the JSON the merged Jarvis page (docs/kahani/review/mockup/
jarvis6-merged.html) draws, so the page can read the live server instead of a file built offline. The transform is the
offline extractor the page was designed on (scratch extract5.py + add_written_at.py, 24 Nov), moved here unchanged in
meaning: candles, the word and its wrong-if line, swings at the minute they were KNOWN, the per-strike option OI minute by
minute (a minute with no chain row is a GAP: null, never held), pushes with the minute OI answered, fights, big prints with
the minute the decoder WROTE them, her plan's signals / results / lane notes with the minute the plan log WROTE them, the
day read's chapters and the three things that would change the leg at every 5-minute mark, and the frame's other reads.
Display only; reads the frame, data/exec/<day>.jsonl and nothing else; never an order. Minutes are market minutes since
09:15 (floats for written-at times)."""
import datetime as dt
import json
import os
import re

import daybook

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
EXEC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "exec")
STORY_EVERY = 5                                   # the story is snapped every 5 minutes, and at the last minute
_SNAPS = {}                                       # (day, idx, minute) -> the day read at that 5-min mark (a past mark never
                                                  # changes: dayread never looks ahead). ponytail: grows by ~75 per day per
                                                  # index, cleared when the day changes


def M(hm):
    """'HH:MM' or 'HH:MM:SS' -> market minutes since 09:15 (float when seconds are given)."""
    p = [int(x) for x in str(hm).split(":")]
    return (p[0] - 9) * 60 + p[1] - 15 + (p[2] / 60 if len(p) > 2 else 0)


def _r1(x):
    return None if x is None else round(x, 1)


def exec_rows(day):
    """Her plan's forward log for the day (data/exec/<day>.jsonl); a missing file is an empty list."""
    p = os.path.join(EXEC_DIR, f"{day}.jsonl")
    if not os.path.exists(p):
        return []
    out = []
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def _chap(c, last):
    s = c["line"].split(" · ")
    who = next((x for x in s if re.match(r"(buyers|sellers) pushed|price (rose|fell) while", x)), "")
    oi = next((x.replace("futures OI ", "") for x in s if x.startswith("futures OI")), "")
    wr = next((x.split("→")[-1].strip() for x in s if "→" in x), "")
    extra = " · ".join(x for x in s if x.startswith(("crossed", "tested", "long unwinding, not", "short covering, not")))
    return [M(c["from_t"]), M(c["to_t"]) if not last else None, c["name"], c["dir"], c["pts"], c["delta_lots"], who, oi, wr, extra]


def _story(fr):
    mins, day, idx = fr["mins"], fr.get("day"), fr.get("idx")
    for k in [k for k in _SNAPS if k[0] != day]:
        del _SNAPS[k]
    n = len(mins)
    table, keyix, snaps = [], {}, []
    for m in list(range(STORY_EVERY, n, STORY_EVERY)) + [n - 1]:
        key = (day, idx, mins[m])
        dr = _SNAPS.get(key) if m != n - 1 else None        # the newest minute is read fresh: it is still moving
        if dr is None:
            dr = daybook.dayread(fr, mins[m])
            if m != n - 1:
                _SNAPS[key] = dr
        if not dr.get("ok"):
            snaps.append([m, None, dr.get("why")])
            continue
        ids = []
        for j, c in enumerate(dr["chapters"]):
            row = _chap(c, j == len(dr["chapters"]) - 1)
            k = json.dumps(row)
            if k not in keyix:
                keyix[k] = len(table)
                table.append(row)
            ids.append(keyix[k])
        verdict = next((x.split("VERDICT", 1)[1].strip() for x in dr.get("stands") or () if x.startswith("VERDICT")), None)
        conds = [[re.sub(r"^\s*\d\.\s*", "", x).rsplit(":", 1)[0], x.strip().endswith("HAPPENED")]
                 for x in dr.get("read") or () if re.match(r"\s+\d\.", x)]
        snaps.append([m, ids, verdict, conds, dr.get("together") or []])
    return {"chapters": table, "snaps": snaps}


WRITE_L = 1.0          # a strike's OI moved 1.0 L or more counts as written / covered (the page's own RULE.writeL)


def _foi_word(dp, doi):
    if dp is None or doi is None or not dp or not doi:
        return None
    return ("naye long" if doi > 0 else "shorts cover") if dp > 0 else ("naye short" if doi > 0 else "longs nikle")


def _chapter(fr, a, b, d, p0, p1, done, m, prev, lg):
    """One chapter of the story (spec 2026-11-25 §1d): minutes a..b of one leg, every figure from the frame [M]."""
    mins, fut, oi = fr["mins"], fr["fut"], fr.get("oi") or []
    flo, fhi, vw = fr.get("flo") or [], fr.get("fhi") or [], fr.get("vwap") or []
    dl = fr.get("delta") or []
    dv = [dl[i] if i < len(dl) else None for i in range(a + 1, b + 1)]
    delta, miss = sum(x for x in dv if x is not None), sum(x is None for x in dv)
    doi = oi[b] - oi[a] if b < len(oi) and a < len(oi) and oi[a] is not None and oi[b] is not None else None
    lad = fr.get("ladder") or {}
    chain = [i for i in range(a, b + 1) if i < len(mins)
             and ((lad.get(mins[i]) or {}).get("ce") or (lad.get(mins[i]) or {}).get("pe"))]   # minutes in the span with a chain row
    seen = len(chain) >= 2                                   # first and last chain minute are different minutes
    L0, L1 = (lad.get(mins[chain[0]]) or {}, lad.get(mins[chain[-1]]) or {}) if seen else ({}, {})
    wr_t = [mins[chain[0]], mins[chain[-1]]] if seen else None
    mv = []
    if seen:
        for sd in ("ce", "pe"):
            for k, v1 in (L1.get(sd) or {}).items():
                v0 = (L0.get(sd) or {}).get(k)
                if v0 is not None and v1 is not None and abs(v1 - v0) >= WRITE_L:
                    mv.append([sd, int(float(k)), round(v1 - v0, 1)])
    if seen:
        wr_why = None
    elif not chain:
        wr_why = f"chain nahi tha {mins[a]}–{mins[b]}"
    else:
        wr_why = f"chain sirf {mins[chain[0]]}"
    s = lambda sd, pos: sum(x[2] for x in mv if x[0] == sd and (x[2] > 0) == pos)    # noqa: E731
    ce_w, ce_c, pe_w, pe_c = s("ce", True), s("ce", False), s("pe", True), s("pe", False)
    if not seen:
        clause = "writers can't see"
    elif ce_w + ce_c < 0 and pe_w + pe_c < 0:
        clause = "koi defend nahi"
    elif d > 0:
        clause = "put writers ne floor banaya" if pe_w > -ce_c else "chhat bhaagi" if ce_c < 0 else "writers chup"
    else:
        clause = "call writers ne chhat banayi" if ce_w > -pe_c else "floor bhaaga" if pe_c < 0 else "writers chup"
    name = ("Wapsi" if prev < 0 else "Chadhai") if d > 0 else "Girawat"
    pts = round(p1 - p0)
    ix = {t: i for i, t in enumerate(mins)}
    beats = [[ix[p["t"]], "ruka · " + ((p.get("alive") or [p.get("word") or ""])[0]),
              fut[ix[p["t"]]] if ix[p["t"]] < len(fut) else None]
             for p in (fr.get("legs") or {}).get("pauses") or () if p.get("t") in ix and a < ix[p["t"]] <= b]
    beats += [[ix[x["time"]], f"bada {'buyer' if x['side'] > 0 else 'seller'} {x['lots']:,} lots @ {x['p']:,.0f}f", x["p"]]
              for x in (fr.get("ctx") or {}).get("bada") or ()
              if x.get("time") in ix and a < ix[x["time"]] <= b
              and x.get("p") is not None and x.get("lots") is not None and x.get("side") is not None]
    n = min(len(flo), len(fhi), len(vw))
    touch = sum(1 for i in range(a, min(b + 1, n)) if flo[i] is not None and fhi[i] is not None
                and vw[i] is not None and flo[i] <= vw[i] <= fhi[i])
    ant = (f"{mins[b]} par {p1:,.0f}f {'high' if d > 0 else 'low'}" if done
           else f"abhi chal raha · {lg.get('extreme', p1):,.0f}f ({lg.get('extreme_t') or mins[b]})")
    return {"a": a, "b": b, "t0": mins[a], "t1": mins[b], "dir": d, "p0": p0, "p1": p1, "pts": pts, "done": done,
            "name": name, "clause": clause, "head": f"{name} {pts:+,} · {clause}", "delta": delta, "delta_miss": miss,
            "foi": doi, "foi_word": _foi_word(p1 - p0, doi), "wr_up": sorted([x for x in mv if x[2] > 0], key=lambda x: -x[2])[:3],
            "wr_dn": sorted([x for x in mv if x[2] < 0], key=lambda x: x[2])[:3], "wr_why": wr_why, "wr_t": wr_t,
            "beats": sorted(beats, key=lambda x: x[0]), "vw_touch": touch, "ant": ant}


def _chapters(fr, m):
    """THE STORY'S CHAPTERS at minute index m (A536): one per leg the leg engine's rows <= m show; a finished leg ends
    where the next one starts. Causal: nothing after m is read."""
    mins, rows = fr["mins"], (fr.get("legs") or {}).get("rows") or []
    ix = {t: i for i, t in enumerate(mins)}
    legs = []
    for r in rows[:m + 1]:
        lg = (r or {}).get("leg") or {}
        if not lg.get("dir") or lg.get("origin_t") not in ix or ix[lg["origin_t"]] > m:
            continue
        key = (lg["dir"], lg["origin_t"])
        if legs and legs[-1]["key"] == key:
            legs[-1]["lg"] = lg
        else:
            legs.append({"key": key, "lg": lg})
    out = []
    for j, L in enumerate(legs):
        lg, nx = L["lg"], legs[j + 1]["lg"] if j + 1 < len(legs) else None
        a = ix[lg["origin_t"]]
        b = max(a, ix[nx["origin_t"]]) if nx else m
        p1 = nx["origin"] if nx else lg.get("extreme", lg["origin"])
        if nx and b <= a:                                   # a finished leg with no span is noise (23 Nov, 09:15)
            continue
        out.append(_chapter(fr, a, b, lg["dir"], lg["origin"], p1, nx is not None, m, out[-1]["dir"] if out else 0, lg))
    return out


def _lstory(fr):
    """The legs' chapters snapped at the story's own marks: {"ltab": [chapter], "lsnaps": [[m, [ids]]]}."""
    n = len(fr["mins"])
    tab, keyix, snaps = [], {}, []
    for m in sorted(set(range(STORY_EVERY, n, STORY_EVERY)) | {n - 1}):
        ids = []
        for c in _chapters(fr, m):
            k = json.dumps(c, sort_keys=True)
            if k not in keyix:
                keyix[k] = len(tab)
                tab.append(c)
            ids.append(keyix[k])
        snaps.append([m, ids])
    return {"ltab": tab, "lsnaps": snaps}



def bands(ps, step=5):
    """Profile node prices -> [[lo, hi], ...] (spec 2026-11-25 §1c): nodes no more than 2 steps apart are one band, so a
    one-cell hole does not split it. 23 Nov's 23 LVN cells -> 4 bands."""
    out = []
    for p in sorted(ps):
        if out and p - out[-1][1] <= 2 * step:
            out[-1][1] = p
        else:
            out.append([p, p])
    return out


def page(fr, rows=None):
    """-> the page's day dict for frame `fr` (ok frames with minutes only), or {ok: False, why}. `rows`: her plan log
    (default: read from data/exec/<day>.jsonl)."""
    if not fr.get("ok") or not fr.get("mins"):
        return {"ok": False, "why": fr.get("why") or "could not check — the frame has no minute yet"}
    rows = exec_rows(fr["day"]) if rows is None else rows
    mins, fut, spot = fr["mins"], fr["fut"], fr["spot"]
    n = len(mins)
    cx = fr.get("ctx") or {}
    lv, vp = cx.get("levels") or {}, cx.get("vp") or {}
    out = {"ok": True, "day": fr["day"], "idx": fr["idx"], "step": fr["step"], "lot": fr.get("lot"),
           "live_from": fr.get("live_from"), "dte": ((fr.get("call") or {}).get("expiry") or {}).get("dte"),
           "src": "jarvis_page.page(frame) on the server", "asof": fr.get("asof"), "live": bool(fr.get("live")),
           "catchup": fr.get("catchup")}
    out["o"], out["h"], out["l"], out["c"] = ([_r1(x) for x in fr["fo"]], [_r1(x) for x in fr["fhi"]],
                                              [_r1(x) for x in fr["flo"]], [_r1(x) for x in fut])
    out["spot"], out["delta"] = [_r1(x) for x in spot], fr["delta"]
    out["vwap"], out["sd"], out["oi"] = [_r1(x) for x in fr["vwap"]], [_r1(x) for x in fr["sd"]], fr["oi"]
    out["missing"] = {"bnf": "BANKNIFTY not in this frame", "sx": "SENSEX not in this frame",
                      "toi": "OI Flow rows are not in the Jarvis frame", "opt": "Dext option flow is not in the Jarvis frame"}
    out["health"] = (fr.get("health") or {}).get("notes") or []
    los, his = [x for x in fr["flo"] if x], [x for x in fr["fhi"] if x]
    lo, hi = (min(los), max(his)) if los and his else (0, 0)
    near = lambda b: b[1] > lo - 150 and b[0] < hi + 150                     # noqa: E731
    nodes = vp.get("nodes") or ()
    out["levels"] = {"PDH": lv.get("PDH"), "PDC": lv.get("PDC"), "PDL": lv.get("PDL"), "PWH": lv.get("PWH"), "PWL": lv.get("PWL"),
                     "VAH": vp.get("vah"), "VAL": vp.get("val"), "POC": vp.get("poc"),
                     "LVN": [b for b in bands(x["p"] for x in nodes if x.get("kind") == "LVN") if near(b)],
                     "HVN": [b for b in bands(x["p"] for x in nodes if x.get("kind") == "HVN") if near(b)],
                     "profile_src": cx.get("vp_src") or ("footprint (Dext)" if vp else None)}
    words, wrong, ref = [], [], None                        # the word, and its wrong-if line (mstate)
    for i, m in enumerate(fr.get("mstate") or ()):
        if i < n and fut[i] is not None:
            ref = fut[i]
        if not words or (m["word"], m.get("dir")) != (words[-1][1], words[-1][3]):
            words.append([i, m["word"], m.get("since"), m.get("dir")])
        g = re.match(r"line ([\d,]+) \((.*)\)", m.get("line") or "")
        if g:                                               # A536: the side from where the line sits against price
            px = float(g.group(1).replace(",", ""))
            under = px <= ref if ref is not None else (m.get("dir") or 0) > 0
            w = [("below " if under else "above ") + g.group(1) + "f", g.group(2)]
        else:
            w = ["—", "no line yet"]
        if not wrong or wrong[-1][1:] != w:
            wrong.append([i] + w)
    out["words"], out["wrong"] = words, wrong
    out["pa"] = [[M(p["known"]), f'{p["lab"]} {p["px"]:,.0f}f', M(p["t"]), p["px"]] for p in fr.get("pivots") or ()]
    out["walls"] = []                                       # the OI lines are drawn from the per-strike chain below
    lad = fr.get("ladder") or {}
    gapm = [i for i, t in enumerate(mins) if not (lad.get(t) or {}).get("ce")]
    gaps, g0 = [], None
    for i in range(n + 1):
        if i < n and i in gapm and g0 is None:
            g0 = i
        if (i == n or i not in gapm) and g0 is not None:
            gaps.append([g0, i - 1])
            g0 = None
    ks = sorted({int(k) for t in mins for k in ((lad.get(t) or {}).get("ce") or {})})
    ks = [k for k in ks if lo - 1000 <= k <= hi + 1000]
    ch = {"src": "frame ladder = chain_backfill (morning) + chain (live) recordings", "ks": ks, "gaps": gaps, "ce": {}, "pe": {}}
    for side in ("ce", "pe"):
        for k in ks:
            ch[side][str(k)] = [None if ((lad.get(t) or {}).get(side) or {}).get(k) is None else round(lad[t][side][k], 1) for t in mins]
    out["chain"] = ch
    out["pushes"] = [{"m": p["m"] - 555, "am": M(p["am"]) if p.get("am") else None, "dir": p["dir"], "lots": p["lots"], "k": p["k"],
                      "side": p["side"], "ans": p.get("held") or p.get("ans")}
                     for p in fr.get("pushes") or () if p.get("held") in ("TIKI", "TOOT", "PHANS")]
    out["fights"] = [[M(s[0]), s[1], s[2], f.get("k"), f["side"]] for f in fr.get("fights") or () for s in f["stamps"]]

    def rec_m(b):                                           # the minute the decoder WROTE the print (A529), None if unknown
        if not b.get("rec"):
            return None
        t = dt.datetime.fromtimestamp(b["rec"], IST)
        return round(M(t.strftime("%H:%M:%S")), 2)
    out["bada"] = [[M(b["time"]), b["p"], b["side"], b["lots"], rec_m(b)] for b in cx.get("bada") or () if b.get("time")]
    res = {r["t"]: r for r in rows if r.get("kind") == "result"}
    marks = {m["t"]: m for m in (fr.get("exec") or {}).get("marks") or ()}
    at_m = lambda r: round(M(r["at"]), 2) if r.get("at") else None   # noqa: E731
    out["signals"] = [{"m": M(r["t"]), "t": r["t"], "side": r["side"], "px": r["px"], "stop": r["ext"], "risk": r["risk"],
                       "grade": r["grade"], "tail": r.get("tail"), "word": res.get(r["t"], {}).get("b") or r.get("b"),
                       "x": res.get(r["t"], {}).get("stop"), "pts": res.get(r["t"], {}).get("pts"), "best": res.get(r["t"], {}).get("best"),
                       "label": (marks.get(r["t"]) or {}).get("label"), "checks": (marks.get(r["t"]) or {}).get("checks"),
                       "at_m": at_m(r), "src": r.get("src")}
                      for r in rows if r.get("kind") == "signal"]
    out["lanes"] = [{"m": M(r["t"]), "dir": r.get("dir"), "text": r.get("text"), "why": r.get("why"), "trade": r.get("trade"),
                     "at_m": at_m(r)} for r in rows if r.get("kind") == "lane"]   # the plan's lane codes never reach the page
    out["story"] = dict(_story(fr), **_lstory(fr))          # A536: chapters from the legs; verdict + checks from the day read
    R = fr.get("reads") or {}
    out["b3"] = [[M(t), v, s_] for t, v, s_ in (fr.get("exec") or {}).get("b3") or ()]
    out["wf"] = {"ce": fr.get("wf_ce"), "pe": fr.get("wf_pe")}
    out["bnf"], out["sx"] = [_r1(x) for x in fr.get("bnf") or ()], [_r1(x) for x in fr.get("sx") or ()]
    out["speed"] = [[x.get("x"), x.get("word"), x.get("dir")] if x else None for x in R.get("speed") or ()]
    out["sides"] = [[M(x["t"]), x["c"], x["p"], x["word"]] for x in fr.get("sides") or ()]
    out["runs"] = [{"a": M(x["start"]), "b": M(x["khatam"]) if x.get("khatam") else None, "kind": x["kind"], "lots": x["lots"],
                    "dir": x["dir"], "meaning": x["meaning"]} for x in fr.get("runs") or ()]
    out["signs"] = [{"m": M(x["at"]), "bm": M(x["t"]), "hi": x["isHigh"], "items": x["items"], "px": x["px"]} for x in R.get("signs") or ()]
    out["trade"] = [None if not x else [x["t"], x.get("st"), x.get("pts"), x.get("trail")] for x in R.get("trade") or ()]
    out["notrade"] = [[M(x["from"]), M(x["to"]), x["why"], x["ends"]] for x in R.get("notrade") or ()]
    out["zarm"] = [[M(z["t"]), z["side"], _r1(z["level"])] for z in fr.get("zone") or () if z.get("kind") == "arm"]
    out["zcards"] = [{"t": z["t"], "side": z["side"], "verdict": z["verdict"], "why": z["why"],
                      "signs": [[s_["ok"], s_["text"]] for s_ in z.get("signs") or ()], "targets": z.get("targets")}
                     for z in fr.get("zone_cards") or ()]
    ms = []
    for i, m in enumerate(fr.get("mstate") or ()):
        row = [i, m.get("why"), (m.get("vol") or {}).get("word")]
        if not ms or ms[-1][1:] != row[1:]:
            ms.append(row)
    out["mwhy"] = ms
    ag = []
    for i, a in enumerate(R.get("action") or ()):
        a = a or {}
        pcs = [[p.get("k"), p.get("text"), p.get("state")] for p in (a.get("count") or {}).get("pieces") or ()]
        if not ag or ag[-1][2] != pcs or ag[-1][1] != a.get("word"):
            ag.append([i, a.get("word"), pcs])
    out["agree"] = ag
    out["em"], out["vix"] = cx.get("em"), [v[1] for v in cx.get("vix") or ()]
    out["opt"] = [[M(t), o.get("k"), o.get("ce"), o.get("pe"), o.get("iv")] for t, o in sorted((cx.get("opt") or {}).items())][::3]
    out["decode"] = [[M(d["T"]), d["call"], d["lines"]] for d in cx.get("decode") or ()]
    out["setups"] = (fr.get("call") or {}).get("her_setup") or []
    out["not_read"] = (fr.get("health") or {}).get("not_read") or []
    out["written_src"] = "big prints: the decoder log's write time; signals and lanes: the plan log's `at`"
    return out
