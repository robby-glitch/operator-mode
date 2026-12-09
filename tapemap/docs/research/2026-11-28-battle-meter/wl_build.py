# -*- coding: utf-8 -*-
"""Winners against losers (research only; AGREEMENT-2026-11-28.md section 7). One row per plan signal on the STUDY days,
every piece read at the trigger close from minutes strictly before it; pts / best / stop are the only after-the-fact fields.
Writes HOLDOUT-DAYS.txt (dates only, never read), wl_rows.txt and wl_tables.txt beside this file.
Run from the tapemap folder:   python -X utf8 docs/research/2026-11-28-battle-meter/wl_build.py
Read-only on data/. Counts and sums only. Prices are futures (fut)."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bm_measure as B          # noqa: E402  (loaders: OI Flow, Dext flow)
import bm_paid_score as P       # noqa: E402  (pnl = the hitters' mark-to-market)
import contract_bars as cb      # noqa: E402
import prints                   # noqa: E402  (the tool's own HVN / LVN rule)

X, ruler, M, HM = B.X, B.ruler, B.M, B.HM
SEEN = ["2026-10-21", "2026-10-28", "2026-11-06"]
ROOM_CUT = 1.0     # the research's own cut (out_crossed_band.txt / NOTEPAD A429): room under 1 sigma = "little room"
WALK_RUN = 3       # the research's K7: 3 closes in a row beyond the band = a walk (20 bars back)
ONE_SIDED = 70     # her own 70-30
LVN_JOIN = 15      # jarvis.LVN_JOIN: thin bins within 15 pts read as one zone


def split():
    p = os.path.join(B.TM, "docs", "research", "2026-11-28-fuel-regime-test", "flow_cache.jsonl")
    days = sorted(r["day"] for r in map(json.loads, open(p, encoding="utf-8")) if r.get("delta"))
    rest = [d for d in days if d not in SEEN]
    return sorted(rest[0::2] + SEEN), rest[1::2]


def expiry_of(day, oi):
    """(is expiry day, why). The rebuilt OI's own expiry field; after 9 Nov the day atlas's frame read (dte on the record)."""
    if oi:
        return oi["expiry"] == day, f"rebuilt OI expiry {oi['expiry']}"
    for line in open(os.path.join(B.TM, "docs", "research", "2026-11-28-day-atlas", "days.jsonl"), encoding="utf-8"):
        if f'"day": "{day}"' in line:
            r = json.loads(line)
            return bool(r.get("expiry")), f"atlas: {r.get('expiry_why')}"
    return None, "could not check"


def prev_session(day):
    """(prev day, its candles or None, why not). The weekday before; a weekday with no candle at all is read as a holiday
    [I] and stepped over; a part-recorded one cannot give levels."""
    d = day
    for _ in range(6):
        d = X.prev_weekday(d)
        c = [b for b in ruler.ones_of(d) if b.get("c") is not None]
        if len(c) >= 300:
            return (d, None, "new futures contract since") if X.contract_changed(day, d) else (d, c, "")
        if c:
            return d, None, f"previous session part-recorded ({len(c)} candles)"
    return None, None, "no previous session on the record"


def pd_nodes(pv):
    """Yesterday's volume at price from its 1-min candles [I: a candle's volume spread evenly over the 5-pt cells of its
    range; not the footprint], through the tool's own rule (prints.nodes: top 3 cells HVN, a cell <= 0.35 x median LVN)."""
    m = {}
    for b in pv:
        if not b.get("v"):
            continue
        lo, hi = round(b["l"] / 5), round(b["h"] / 5)
        for c in range(lo, hi + 1):
            m[c * 5.0] = m.get(c * 5.0, 0) + b["v"] / (hi - lo + 1)
    nd = prints.nodes({"rows": [{"p": p, "v": v} for p, v in sorted(m.items())]}) if m else []
    out, z = [], None
    for n in nd:
        if n["kind"] == "HVN":
            out.append(("HVN", n["p"] - 2.5, n["p"] + 2.5))
            z = None
        elif z and n["p"] - z[2] <= LVN_JOIN + 2.5:
            z[2] = n["p"] + 2.5
        else:
            z = ["LVN", n["p"] - 2.5, n["p"] + 2.5]
            out.append(z)
    return [tuple(x) for x in out]


def build_day(day):
    ones = ruler.ones_of(day)
    if ones and "vwap" not in ones[0]:
        ones = [b for b in cb.vwap_bands(ones) if b]     # the saved tape (30 Oct on) has no VWAP: the same recurrence
    fl = B.load_flow(day)
    pday, pv, pwhy = prev_session(day)
    st = X.day_state(day, ones, delta=fl["delta"], prev_ones=pv, changed=bool(pwhy.startswith("new")), vol=fl["vol"])
    res = {(r["t"], r["side"]): r for r in st.get("results") or []}
    px = {o["t"]: o for o in ones}
    b3 = [b for b in ruler.bands(ones, 3) if b.get("vwap") is not None and b.get("u1") and b["u1"] > b["vwap"]]
    oi = B.load_oi(day)
    exp, exp_why = expiry_of(day, oi)
    lv = []
    if pv:
        p15 = [b for b in pv if b["t"] <= "15:15"]
        lv = [(n, v, v) for n, v in (("PDH", max(b["h"] for b in p15)), ("PDL", min(b["l"] for b in p15)), ("PDC", p15[-1]["c"]))]
        lv += pd_nodes([b for b in pv if b["t"] <= "15:29"])
    f15 = [b for b in ones if b["t"] < "09:30"]
    orh, orl = max(b["h"] for b in f15), min(b["l"] for b in f15)
    rows, cnt = [], {"BUY": 0, "SELL": 0}
    for s in st["signals"]:
        S = 1 if s["side"] == "BUY" else -1                     # the fader's sign; the pushers are -S
        cnt[s["side"]] += 1
        k = M(s["t"]) + 3                                        # known = the trigger bar's close; minutes < k only
        r = res.get((s["t"], s["side"]), {})
        if HM(k - 1) not in px:
            continue
        Pc = px[HM(k - 1)]["c"]
        mins = [m for m in range(M("09:15"), k) if HM(m) in px]
        tb = next(b for b in b3 if b["t"] == s["t"])
        sd = tb["u1"] - tb["vwap"]
        upto = [b for b in b3 if b["t"] <= s["t"]]
        # the extreme minute: the last minute that traded the setup's extreme
        em = next((m for m in reversed(mins) if (px[HM(m)]["l"] <= s["ext"] if S > 0 else px[HM(m)]["h"] >= s["ext"])), None)
        w = {"day": day, "E": exp, "E_why": exp_why, "t": s["t"], "close": HM(k), "side": s["side"], "px": s["px"],
             "pts": r.get("pts"), "best": r.get("best"), "stop": r.get("stop"), "b": r.get("b"), "grade": s["grade"],
             "n": cnt[s["side"]], "risk": s["risk"], "ext_at": em and HM(em),
             "bars_ext": None if em is None else (M(s["t"]) - (M("09:15") + (em - M("09:15")) // 3 * 3)) // 3}
        # ---- the push: from the minute after the last 1-min close on the fader's side of VWAP (bm_paid_score's loop)
        a = M("09:15")
        for m in range(k - 1, M("09:15"), -1):
            o = px.get(HM(m))
            if o and o.get("vwap") is not None and S * (o["c"] - o["vwap"]) > 0:
                a = m + 1
                break
        w["push_min"] = k - a
        got = [m for m in range(a, k) if fl["delta"].get(HM(m)) is not None and (fl["vol"] or {}).get(HM(m)) and HM(m) in px]
        w["cov"] = f"{len(got)}/{k - a}"
        miss = [m for m in range(a, k) if m not in got]
        w["fuel_why"] = "no push: the close is already past VWAP" if k - a <= 0 else "no Dext minute in the push" if not got else             "Dext covers only part of the push" if any(m >= M("09:17") for m in miss) else ""   # Dext's 09:15-09:16 are often absent
        if got and not w["fuel_why"]:
            push = P.pnl(fl, px, -S, a, k, Pc)
            lots = sum((fl["vol"][HM(m)] - S * fl["delta"][HM(m)]) / 2.0 for m in got)
            w["fuel_k"], w["fuel_pts"], w["fuel"] = push / 1e3, (push / lots if lots else None), push < 0
            w["pdelta"] = -S * sum(fl["delta"][HM(m)] for m in got)          # > 0: the pushers were the net aggressors
        else:
            w["fuel_k"] = w["fuel_pts"] = w["fuel"] = w["pdelta"] = None
        td = [fl["delta"].get(HM(m)) for m in range(k - 3, k)]
        w["tdelta"] = None if None in td else S * sum(td)                    # > 0: the trigger bar's delta went the fade's way
        w["fs"], w["flow_x"], w["xbar"] = s["fs"], (s["chk"]["FLOW"] if s["fs"] is not None else None), \
            (s["chk"]["XBAR"] if s["xs"] is not None else None)
        # ---- LEVEL: touched between the extreme and the trigger close, known before the extreme
        if em is None:
            w["lvl"], w["lvl_why"] = None, "extreme minute not found"
        else:
            rng = [px[HM(m)] for m in range(em, k) if HM(m) in px]
            lo, hi = min(b["l"] for b in rng), max(b["h"] for b in rng)
            cand = list(lv) + ([("F15H", orh, orh), ("F15L", orl, orl)] if em >= M("09:30") else [])
            hit = []
            for n, a0, a1 in cand:
                if lo <= a1 and hi >= a0 and n not in hit:
                    hit.append(n)
            w["lvl"], w["lvl_why"] = hit, ("" if pv else f"PD levels could not check: {pwhy}")
            w["r100"] = int(hi // 100) > int(lo // 100) or lo % 100 == 0
            # K6: the extreme ran through PDH / PDL and the trigger closed back inside (failed break) or not (held)
            w["k6"] = None
            for n, a0, _ in lv[:2]:
                if (n == "PDH" and S < 0 and s["ext"] > a0) or (n == "PDL" and S > 0 and s["ext"] < a0):
                    w["k6"] = "failed break" if S * (Pc - a0) > 0 else "held break"
            if pv and w["k6"] is None:
                w["k6"] = "no PD break"
        w["pd"] = pday if pv else None
        # ---- the VWAP research's pieces
        w["extz"], w["deep"] = s["extz"], (s["extz"] is None or s["extz"] >= X.DEEP)
        w["room_pts"], w["room_sd"] = S * (tb["vwap"] - Pc), s["z"]
        w["room"] = None if s["z"] is None else "past VWAP" if s["z"] < 0 else "little <1sd" if s["z"] < ROOM_CUT else "room >=1sd"
        w["vw"], w["trend"] = s["vw"], s["chk"]["TREND"]
        b_a = next((b for b in reversed(upto) if M(b["t"]) <= max(a, ruler.ANCHOR)), upto[-1])
        w["sd"], w["sd_push"] = sd, sd / (b_a["u1"] - b_a["vwap"])
        w["sd_5"] = (sd / (upto[-6]["u1"] - upto[-6]["vwap"])) if len(upto) >= 6 else None       # K8 raw: sigma now / 5 bars ago
        w["f15"] = "forming" if k <= M("09:30") else "out, push side" if -S * (Pc - (orh if S < 0 else orl)) > 0 else \
            "out, fade side" if S * (Pc - (orl if S < 0 else orh)) > 0 else "inside"
        pre = [b for b in upto if M(b["t"]) < (M("09:15") + (em - M("09:15")) // 3 * 3 if em else M(s["t"]))][-20:]
        run1 = run2 = b1 = b2 = 0
        for b in pre:
            z = -S * (b["c"] - b["vwap"]) / (b["u1"] - b["vwap"])
            b1, b2 = (b1 + 1 if z > 1 else 0), (b2 + 1 if z > 2 else 0)
            run1, run2 = max(run1, b1), max(run2, b2)
        w["walk1"], w["walk2"] = run1, run2
        w["gap"] = st["gap"].get("text")
        w["tail"], w["cover"], w["pd_with"] = s["tail"], s["cover"], s["pd_with"]
        # ---- the day so far (known at the trigger close)
        sg = [1 if b["c"] > b["vwap"] else -1 for b in upto]
        w["crosses"] = sum(1 for i in range(1, len(sg)) if sg[i] != sg[i - 1])
        late = [b for b in upto if b["t"] >= "09:30"]
        w["other_zone"] = any((b["h"] >= b["u2"]) if S > 0 else (b["l"] <= b["d2"]) for b in late)
        w["two_sided"] = s["two_sided"]
        w["fade_vw"] = any(S * (b["c"] - b["vwap"]) > 0 for b in late)       # a 3-min close on the fader's side of VWAP since 09:30
        dh, dl = max(px[HM(m)]["h"] for m in mins), min(px[HM(m)]["l"] for m in mins)
        w["range_sd"] = (dh - dl) / sd
        w["new_ext"] = s["ext"] <= dl if S > 0 else s["ext"] >= dh
        # DAY TYPE at the trigger (fixed before any outcome was read; her words: trend = "price stay above or below the
        # first 15 mins bars", range = VWAP crossed):
        w["type"] = "OPENING" if w["f15"] == "forming" else \
            "DISCOVERY" if w["f15"] == "out, push side" and (not w["fade_vw"] or w["trend"]) else "ROTATION"
        # ---- OI Flow (rebuilt minute OI; ends 9 Nov)
        if oi:
            last = k - 1
            d, q = B.oi_flow(oi, M("09:15"), last), B.oi_flow(oi, last - 15, last)
            sh = d and d["share"]
            w["oi_share"] = None if sh is None else (sh if S < 0 else 100 - sh)
            grid = [B.oi_flow(oi, mm - 15, mm) for mm in range(M("09:30"), last + 1, 5)] + [q]
            pk = max([-S * x["net"] for x in grid if x] or [0])
            w["oi_push"] = None if not q or pk <= 0 else 100.0 * (-S * q["net"]) / pk
            w["one_sided"] = None if w["oi_share"] is None else w["oi_share"] >= ONE_SIDED
        else:
            w["oi_share"] = w["oi_push"] = w["one_sided"] = None
        rows.append(w)
    return rows


# ------------------------------------------------------------------ printing
def n_(x, d=0, plus=True):
    return "n/a" if x is None else (f"{x:+.{d}f}" if plus else f"{x:.{d}f}")


def yn(x, y="Y", n="-"):
    return "?" if x is None else (y if x else n)


def line(w):
    return (f"{w['day'][5:]}{'E' if w['E'] else ' '} {w['side']:4} {w['close']} | {n_(w['pts'], 1):>7} best {n_(w['best'], 0, False):>4} "
            f"{('stop ' + w['stop']) if w['stop'] else 'held      ':10} | {w['type'][:4]} f15 {w['f15'][:9]:9} x{w['crosses']:<2} oz {yn(w['other_zone'])} "
            f"rng {w['range_sd']:4.1f}sd | {w['extz']:.2f}{'D' if w['deep'] else 's'} room {w['room_pts']:+5.0f} ({n_(w['room_sd'], 2)}sd) "
            f"push {w['push_min']:3}m vw {n_(w['vw'], 0, False):>3} sd x{w['sd_push']:.2f} | FUEL {yn(w['fuel'], 'Y', 'paid')} "
            f"{n_(w['fuel_pts'], 1):>6}pt/lot cov {w['cov']:>7} | LVL {'?' if w['lvl'] is None else (','.join(w['lvl']) or '-'):14} "
            f"| OI sh {n_(w['oi_share'], 0, False):>3} push {'<0' if (w['oi_push'] or 0) < 0 else n_(w['oi_push'], 0, False):>4}% | pushΔ {n_(w['pdelta'], 0):>6} trigΔ "
            f"{n_(w['tdelta'], 0):>5} | risk {w['risk']:5.1f} bars {n_(w['bars_ext'], 0, False)} #{w['n']} g{w['grade']} {w['b']}")


def tab(out, title, rows, key, order=None):
    """Counts and summed points by one piece. Under 15 signals in a group = too few."""
    out.append(f"\n-- {title}")
    g = {}
    for w in rows:
        g.setdefault(key(w), []).append(w)
    for v in (order or sorted(g, key=str)):
        ws = [w for w in g.get(v, []) if w["pts"] is not None]
        if not g.get(v):
            continue
        out.append(f"   {str(v):34} {len(ws):3} signals · up {sum(w['pts'] > 0 for w in ws):2} down {sum(w['pts'] <= 0 for w in ws):2} · "
                   f"pts {sum(w['pts'] for w in ws):+8.1f} · without its best 3 {sum(sorted(w['pts'] for w in ws)[:-3]):+8.1f} · "
                   f"best runs {sum(w['best'] for w in ws):7.0f}{'   (too few)' if len(ws) < 15 else ''}")


def thirds(out, title, rows, key):
    ws = sorted((w for w in rows if key(w) is not None and w["pts"] is not None), key=key)
    out.append(f"\n-- {title}: sorted, cut in thirds ({len(ws)} signals with a reading)")
    n = len(ws)
    for i, nm in enumerate(("low third", "mid third", "high third")):
        t = ws[i * n // 3:(i + 1) * n // 3]
        if t:
            out.append(f"   {nm:10} {key(t[0]):+9.1f} .. {key(t[-1]):+9.1f}  {len(t):3} signals · up {sum(w['pts'] > 0 for w in t):2} down "
                       f"{sum(w['pts'] <= 0 for w in t):2} · pts {sum(w['pts'] for w in t):+8.1f} · without its best 3 {sum(sorted(w['pts'] for w in t)[:-3]):+8.1f} · best runs {sum(w['best'] for w in t):7.0f}"
                       f"{'   (too few)' if len(t) < 15 else ''}")


PIECES = [
    ("FUEL (push hitters losing at the trigger close)", lambda w: {True: "FUEL", False: "paid", None: "could not check: " + w["fuel_why"]}[w["fuel"]]),
    ("LEVEL touched (any of PDH PDL PDC F15H F15L LVN HVN)", lambda w: "could not check" if w["lvl"] is None else "level" if w["lvl"] else "no level"),
    ("LEVEL, the named ones only (PDH PDL PDC F15H F15L)", lambda w: "could not check" if w["lvl"] is None else
     "named level" if [x for x in w["lvl"] if x not in ("LVN", "HVN")] else "none (PD not checkable)" if w["lvl_why"] else "none"),
    ("LEVEL: previous-day LVN", lambda w: "could not check" if not w["pd"] or w["lvl"] is None else "LVN" if "LVN" in w["lvl"] else "no"),
    ("LEVEL: previous-day HVN", lambda w: "could not check" if not w["pd"] or w["lvl"] is None else "HVN" if "HVN" in w["lvl"] else "no"),
    ("Round 100 (fut) inside the extreme-to-trigger range", lambda w: yn(w.get("r100"), "round 100", "no")),
    ("K6: PDH / PDL run through", lambda w: w.get("k6") or "could not check"),
    ("DEPTH (deep = extreme >= 2.33 sd)", lambda w: "deep" if w["deep"] else "shallow"),
    ("ROOM to VWAP at the trigger close", lambda w: w["room"]),
    ("TREND (VWAP untouched >= 120 min, the plan's skip)", lambda w: yn(w["trend"], "TREND", "no")),
    ("First-15-minute range at the trigger close", lambda w: w["f15"]),
    ("Bands wider than 5 bars ago (K8 raw)", lambda w: "n/a (under 6 bars)" if w["sd_5"] is None else "wider" if w["sd_5"] > 1 else "not wider"),
    ("Bands wider than at the push's start", lambda w: "wider" if w["sd_push"] > 1 else "not wider"),
    ("Walk before the extreme: 3+ closes in a row beyond 1 sd (K7)", lambda w: "walk" if w["walk1"] >= WALK_RUN else "no"),
    ("Walk before the extreme: 3+ closes in a row beyond 2 sd (K7)", lambda w: "walk" if w["walk2"] >= WALK_RUN else "no"),
    ("VWAP crossed at least once today (the NexusFi rule)", lambda w: "crossed" if w["crosses"] else "never"),
    ("The other 2 sd zone already visited today", lambda w: yn(w["other_zone"], "visited", "no")),
    ("Two-sided (a close beyond 1 sd on the fader's side since 09:30)", lambda w: yn(w["two_sided"], "two-sided", "no")),
    ("The extreme is the day's high / low so far", lambda w: yn(w["new_ext"], "new day extreme", "inside the day's range")),
    ("Open against yesterday's range (K2)", lambda w: w["gap"]),
    ("Yesterday closed the push's way", lambda w: yn(w["pd_with"], "with the push", "against")),
    ("ONE-SIDED: pushers' OI Flow day share >= 70", lambda w: yn(w["one_sided"], "one-sided", "no").replace("?", "could not check")),
    ("Pushers were the net aggressors in the push (Dext)", lambda w: "could not check" if w["pdelta"] is None else "yes" if w["pdelta"] > 0 else "no"),
    ("Trigger bar's delta went the fade's way", lambda w: "could not check" if w["tdelta"] is None else "yes" if w["tdelta"] > 0 else "no"),
    ("FLOW (delta extreme -> trigger close on the fade's side)", lambda w: "could not check" if w["flow_x"] is None else "against" if w["flow_x"] else "with the fade"),
    ("XBAR (fader's side over half the extreme bar)", lambda w: "could not check" if w["xbar"] is None else "absorbed" if w["xbar"] else "no"),
    ("Tail on the extreme candle", lambda w: yn(w["tail"], "tail", "no")),
    ("Grade", lambda w: w["grade"]),
    ("Which fade of the day from that side", lambda w: f"#{min(w['n'], 3)}{'+' if w['n'] >= 3 else ''}"),
    ("3-min bars from the extreme bar to the trigger bar", lambda w: "?" if w["bars_ext"] is None else f"{min(w['bars_ext'], 3)}{'+' if w['bars_ext'] >= 3 else ''}"),
    ("Plan B's act", lambda w: w["b"]),
    ("Side", lambda w: w["side"]),
]
TWO = [("DAY TYPE", lambda w: w["type"]), ("FUEL", PIECES[0][1]), ("LEVEL named", PIECES[2][1]), ("DEPTH", PIECES[7][1]),
       ("ROOM", PIECES[8][1]), ("ONE-SIDED", PIECES[21][1]), ("NEW EXTREME", PIECES[18][1]), ("F15", PIECES[10][1]),
       ("TRIG DELTA", PIECES[23][1]), ("FLOW", PIECES[24][1])]


def main():
    study, hold = split()
    with open(os.path.join(HERE, "HOLDOUT-DAYS.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(hold) + "\n")
    rows = [w for d in study for w in build_day(d)]
    # the check: the three seen winners come out as the AGREEMENT has them (same loaders, nothing drifted)
    got = {(w["day"], w["pts"]) for w in rows}
    assert {("2026-10-21", 383.8), ("2026-10-28", 178.7), ("2026-10-28", 40.3)} <= got, "the seen winners drifted"
    with open(os.path.join(HERE, "wl_rows.txt"), "w", encoding="utf-8") as f:
        f.write(f"# {len(rows)} plan signals on {len(study)} study days ({', '.join(d[5:] for d in study)}). E = expiry day. All [M] unless said.\n"
                "# day side trigger-close | pts alone, best run, stop | day type, first-15 range, VWAP crosses, other zone, day range in sd | depth (D deep / s shallow), "
                "room to VWAP pts (sd), push minutes, VWAP untouched min, sd now / sd at push start | FUEL (pushers' pts per lot, Dext cover) | levels touched | "
                "OI Flow pushers' day share, last-15 as % of their best 15 | pushers' net delta in the push, trigger bar delta (+ = fade's way) | risk, bars, fade #, grade, plan B\n")
        for w in rows:
            f.write(line(w) + "\n")
        f.write("\n# every field, one JSON per signal\n")
        for w in rows:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
    out = []
    for name, rs in (("NOT EXPIRY", [w for w in rows if not w["E"]]), ("EXPIRY DAYS (apart; nothing here is a rule)", [w for w in rows if w["E"]])):
        sc = [w for w in rs if w["pts"] is not None]
        out.append(f"\n{'=' * 100}\n{name}: {len(rs)} signals on {len({w['day'] for w in rs})} days · scored {len(sc)} · up {sum(w['pts'] > 0 for w in sc)} "
                   f"down {sum(w['pts'] <= 0 for w in sc)} · pts {sum(w['pts'] for w in sc):+.1f} · best runs {sum(w['best'] for w in sc):.0f}")
        out.append("\nWINNERS, biggest first")
        out += ["  " + line(w) for w in sorted(sc, key=lambda w: -w["pts"]) if w["pts"] > 0]
        out.append("\nLOSERS, biggest first")
        out += ["  " + line(w) for w in sorted(sc, key=lambda w: w["pts"]) if w["pts"] <= 0]
        tab(out, "DAY TYPE at the trigger", rs, lambda w: w["type"])
        for t, fn in PIECES:
            tab(out, t, rs, fn)
        for t, fn in (("FUEL size: pushers' points per lot (below 0 = losing)", lambda w: w["fuel_pts"]),
                      ("Push length, minutes", lambda w: float(w["push_min"])), ("Day range so far, in sd", lambda w: w["range_sd"]),
                      ("Room to VWAP, sd", lambda w: w["room_sd"]), ("Depth of the extreme, sd", lambda w: w["extz"]),
                      ("OI Flow: pushers' day share", lambda w: w["oi_share"]),
                      ("OI Flow: pushers' last 15 as % of their best 15", lambda w: w["oi_push"]),
                      ("Risk: points from the extreme to the trigger close", lambda w: w["risk"]),
                      ("VWAP crosses so far", lambda w: float(w["crosses"])), ("Sigma now / sigma at the push's start", lambda w: w["sd_push"]),
                      ("Time of day (minutes from 09:15; information only)", lambda w: float(M(w["t"]) - M("09:15")))):
            thirds(out, t, rs, fn)
        out.append(f"\n{'-' * 60}\nBY DAY TYPE")
        for ty in ("OPENING", "ROTATION", "DISCOVERY"):
            sub = [w for w in rs if w["type"] == ty]
            out.append(f"\n##### {ty}: {len(sub)} signals")
            for t, fn in PIECES:
                tab(out, f"{ty} · {t}", sub, fn)
        out.append(f"\n{'-' * 60}\nTWO-WAY")
        for i, (ta, fa) in enumerate(TWO):
            for tb_, fb in TWO[i + 1:]:
                tab(out, f"{ta} x {tb_}", rs, lambda w, fa=fa, fb=fb: f"{fa(w)} | {fb(w)}")
        tab(out, "ROOM x OI push size (thirds of the readable ones are too few; sign only: pushers still writing in the last 15?)", rs,
            lambda w: f"{w['room']} | " + ("could not check" if w["oi_push"] is None else "still pushing" if w["oi_push"] > 0 else "stopped / unwinding"))
        tab(out, "by day", rs, lambda w: w["day"])
    with open(os.path.join(HERE, "wl_tables.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"{len(rows)} signals on {len(study)} study days; holdout {len(hold)} days written, not read. wl_rows.txt, wl_tables.txt")


if __name__ == "__main__":
    main()
