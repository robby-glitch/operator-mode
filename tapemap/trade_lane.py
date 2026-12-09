# -*- coding: utf-8 -*-
"""THE TRADE LANE (spec docs/superpowers/specs/2026-11-16-trade-lane-design.md; her "Yes, build it", 15 Nov 2026).

From the plan's TAKE to its exit, Jarvis's floating window tells the story of HER trade from events the Jarvis frame already
carries: pushes and the wall's answers, new floor / ceiling, futures OI runs, speed, top / bottom signs, big prints, the
market state, OI Flow at +30; plus one forward read (AHEAD), said with what makes it wrong. Pure: (frame, trade) -> lines.
Display only: it never changes the plan's word, never says exit / book / cut / tighten, never names an order (house rule 10)
and never prints a raw lot number (her 12 Nov rule: ×N of its own normal)."""
import re

PUSHK = ("E1", "E2", "E3", "E4", "E13")       # the push lines: consecutive ones the same way merge (spec §4.2)
OIF_TURN = 10                                 # the OI Flow tab "turned": 10+ points of its strength (FINAL-CHECK §2) [I: ×100]
OIF_REC = {1: "220 trades · rest +1,012 / +1,847 / +661",          # [M] FINAL-CHECK §2: the DEEP line's rest of the trade
           0: "156 trades · rest −71 / −463 / +278",              # from +30, by the tab's turn 30 min in, P1 / P2 / P3
           -1: "36 trades · rest +706 / −77 / −53"}
RUNS = {("COVER", 1): ("SHORT COVERING", "price up, futures OI down"), ("FRESH", 1): ("NEW LONGS", "price up, futures OI up"),
        ("FRESH", -1): ("NEW SHORTS", "price down, futures OI up"), ("COVER", -1): ("LONGS LEAVING", "price down, futures OI down")}
WALL = {"BUILDING": "adding", "STALLED": "stalled", "UNWINDING": "covering"}


def M(t):
    return int(str(t)[:2]) * 60 + int(str(t)[3:5])


def HM(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def _head(item):
    """A sign's item without its numbers: "absorption: 730 lots / 26 pts" -> "absorption" (no raw lot in the lane)."""
    return re.sub(r"[\s+−-]*[\d,.]+.*$", "", str(item).split(":")[0]).strip()


def _sigma(b3, m):
    """Her 3-min sigma known at minute m: the last 3-min bar closed by then (exec.b3 rows [bar start, vwap, sigma])."""
    rows = [r for r in b3 or () if M(r[0]) + 2 <= m]
    return rows[-1][2] if rows else None


def lane(fr, trade, upto=None, oiflow=None, b3=None):
    """One trade's lane. trade = {side BUY|SELL, stop (futures; None = her own stop), m0 "HH:MM" (the entry minute),
    x "HH:MM" (its exit) or None (open)}; upto = the last minute read (None = the frame's last); oiflow = the OI Flow tab's
    15-min rows [{time, strength}] (None = no rows here); b3 = her 3-min bands [[bar start, vwap, sigma]].
    -> {"lines": [{t, k, dir ▲|▼|·, text, why}], "fast": [[t0, t1, name, dir]]}."""
    mins = fr.get("mins") or []
    if not mins:
        return {"lines": [], "fast": []}
    S = 1 if trade["side"] == "BUY" else -1
    ix = {t: i for i, t in enumerate(mins)}
    m0 = M(trade["m0"])
    end = min(M(upto or mins[-1]), M(trade["x"]) - 1 if trade.get("x") else 10 ** 4)    # a closed trade: up to its exit's minute
    fut, spot = fr.get("fut") or [], fr.get("spot") or []

    def win(t):
        return bool(t) and m0 < M(t) <= end

    def price(t, arr=fut):
        for m in range(M(t), m0 - 1, -1):
            i = ix.get(HM(m))
            if i is not None and i < len(arr) and arr[i] is not None:
                return arr[i]
        return None

    def stop(t):
        if trade.get("stop") is None:
            return "your stop · no exit hit"
        p = price(t)
        return f"stop {trade['stop']:,.0f}f" + ("" if p is None else f" {S * (p - trade['stop']):.0f} away") + " · no exit hit"

    who, ahead, back = ("sellers", "ceiling", "floor") if S > 0 else ("buyers", "floor", "ceiling")
    out, walls = [], set()                                      # walls: (floor | ceiling, strike) already said in this trade

    def add(t, k, d, text, why=""):
        out.append({"t": HM(M(t)), "k": k, "dir": d, "text": text, "why": why})

    # E1-E5, E13: a push and its wall's answer (handshake: TOOT = writers covered, TIKI = they added and held, PHANS = trapped)
    for p in fr.get("pushes") or ():
        am, ans, k, sd = p.get("am"), p.get("ans"), p.get("k"), p.get("side")
        if not win(am) or M(p["t"]) < m0 or ans not in ("TOOT", "TIKI", "PHANS") or k is None:
            continue
        x = (p.get("lots") or 0) / p["norm"] if p.get("norm") else None
        why = f"push {p['t']}" + (f" ×{abs(x):.1f} its normal" if x else "") + f" · the wall answered {am}"
        ks = f"{k:,.0f}s {sd}"
        if p.get("dir") == S:
            if ans == "TOOT":
                add(am, "E1", "▲", f"PUSH · {ks} writers covering · fuel for you", why)
            elif ans == "TIKI":
                add(am, "E2", "▲", f"PUSH stopped · {ks} {ahead} holding", why)
            else:
                add(am, "E13", "▲", f"{ks} writers trapped · their cover is fuel for you", why)
            b = p.get("behind") or {}
            new_floor = (b.get("add") or 0) > 0 and b.get("side") == ("PE" if S > 0 else "CE") and b.get("k") is not None
            if new_floor and (back, b["k"]) not in walls:   # once per strike, said on the push's own line (E5)
                walls.add((back, b["k"]))
                out[-1]["floor"] = f"NEW {back.upper()} {b['k']:,.0f}s {b['side']}"
                out[-1]["text"] += f" · {out[-1]['floor']}"
        elif ans == "TIKI":
            add(am, "E3", "▼", f"{who} pushed · {ks} {back} held · {stop(am)}", why)
        elif ans == "TOOT":
            add(am, "E4", "▼", f"{who} broke {ks} {back} · {stop(am)}", why)
        else:
            add(am, "E13", "▼", f"{ks} writers trapped · their cover feeds the {who} · {stop(am)}", why)

    # E6: a fight's flip (NAYA FLOOR / NAYA CAP)
    for f in fr.get("fights") or ():
        for st in f.get("stamps") or ():
            mm, word, note = (list(st) + ["", "", ""])[:3]
            if word not in ("NAYA FLOOR", "NAYA CAP") or not win(mm):
                continue
            g = re.match(r"([\d,]+)s (CE|PE)", str(note))
            ks = f"{g.group(1)}s {g.group(2)}" if g else f"{f.get('k') or 0:,.0f}s {f.get('side') or ''}".strip()
            floor = word == "NAYA FLOOR"
            good = floor == (S > 0)
            kk = ("floor" if floor else "ceiling", int(re.sub(r"\D", "", ks.split("s ")[0]) or 0))
            if kk in walls:
                continue
            walls.add(kk)
            add(mm, "E6", "▲" if good else "▼", f"NEW {'FLOOR' if floor else 'CEILING'} {ks}" + ("" if good else f" ahead · {stop(mm)}"),
                "a fight's flip: the old wall's strike now holds the other way")

    # E7 / E8: futures OI runs (each direction step inside the trade) and their end
    live = []
    for r in fr.get("runs") or ():
        steps, last = r.get("dirs") or [[r.get("start"), r.get("dir")]], None
        for n, (t, d) in enumerate(steps):
            nm = RUNS.get((r.get("kind"), 1 if d == "▲" else -1))
            if not nm:
                continue
            if M(t) <= end:
                last = (t, nm, 1 if d == "▲" else -1)
                live.append((M(t), M(r["khatam"]) if r.get("khatam") else 10 ** 4, nm[0], last[2]))
            if win(t) and n == 0:                               # 9 Nov replay: its direction steps flip; the start and end speak
                good = last[2] == S
                add(t, "E7", "▲" if good else "▼", f"{nm[0]} · {nm[1]}" + ("" if good else f" · {stop(t)}"),
                    f"futures OI run from {r.get('start')} ({r.get('meaning') or ''})")
        if last and win(r.get("khatam")):
            add(r["khatam"], "E8", "·", f"{last[1][0]} spent", "the futures OI run made no new extreme for 3 publishes")

    # E9: speed moves into FAST (the run's length is drawn as the fast-move tint, not spoken again)
    sp, fast, run = (fr.get("reads") or {}).get("speed") or [], [], None
    for t in mins:
        m, i = M(t), ix[t]
        if m <= m0 or m > end:
            continue
        s = sp[i] if i < len(sp) else None
        d = s.get("dir") if s and s.get("word") == "FAST" else None
        if run and d != run[3]:
            fast.append(run)
            run = None
        if d in (1, -1) and run is None:
            nm = next((n for a, b, n, dd in live if dd == d and a <= m < b), "PUSH")
            run = [t, t, nm, d]                                 # 9 Nov replay: FAST changed 22 times in one trade, so it is drawn only
        elif run:
            run[1] = t
    if run:
        fast.append(run)

    # E10: top / bottom signs (absorption, exhaustion) at a fresh 30-min extreme
    for s in (fr.get("reads") or {}).get("signs") or ():
        if not win(s.get("at")):
            continue
        top = bool(s.get("isHigh"))
        good = top != (S > 0)
        heads = ", ".join(sorted({_head(x) for x in s.get("items") or () if _head(x)}, key=lambda h: (len(h), h)))
        add(s["at"], "E10", "▲" if good else "▼", f"{'TOP' if top else 'BOTTOM'} SIGNS at {s.get('px') or 0:,.0f}f"
            + (f" · {heads}" if heads else "") + (" · the pullback tiring" if good else f" · push pausing · {stop(s['at'])}"),
            "absorption / exhaustion at a fresh 30-min extreme (reads.signs)")

    # E11: a big single-price print (her chart's BADA PRINT, decoder E1), known when its 5-min bar has closed
    for e in (fr.get("ctx") or {}).get("bada") or ():
        if e.get("kind") != "E1" or not e.get("shown") or not e.get("time") or e.get("p") is None:
            continue
        t = HM(M(e["time"]) + 5)
        if not win(t):
            continue
        buyer = (e.get("side") or 0) > 0
        good = buyer == (S > 0)
        p = price(t)
        where = "" if p is None else (" ahead" if S * (e["p"] - p) > 0 else " behind")
        add(t, "E11", "▲" if good else "▼", f"BIG {'BUYER' if buyer else 'SELLER'} at {e['p']:,.0f}f{where} · one price, 50× a normal cell"
            + ("" if good else f" · {stop(t)}"), "Dext decoder E1, the mark on her footprint")

    # E12 (the market state) is not in the lane: on 9 Nov it changed 23 times inside one trade [M]; it stays on the panel

    # E14: the OI Flow tab 30 min in, against its row at the entry, with that state's record
    t30 = m0 + 30
    if end >= t30:
        rows = sorted((M(r["time"]), r["strength"]) for r in oiflow or () if r.get("time") and r.get("strength") is not None)
        s0 = next((s for mm, s in reversed(rows) if mm <= m0), None)
        mk = next(((mm, s) for mm, s in rows if mm >= t30), None)
        if oiflow is None or s0 is None:
            add(HM(t30), "E14", "·", "+30: OI Flow could not check · no tab rows here", "the OI Flow tab is read from the live chain only")
        elif mk and mk[0] <= end:
            n = round(S * (mk[1] - s0) * 100)
            g = 1 if n >= OIF_TURN else -1 if n <= -OIF_TURN else 0
            add(HM(mk[0]), "E14", {1: "▲", 0: "·", -1: "▼"}[g],
                "+30: OI Flow " + (f"turned {n} your way" if g > 0 else f"turned {-n} against you" if g < 0 else f"flat ({n:+d})")
                + f" · {OIF_REC[g]} [M]" + (f" · {stop(HM(mk[0]))}" if g < 0 else ""),
                "the tab's strength: its 15-min row at the entry against the first row 30+ min after")

    # E15: AHEAD, the one forward read: the nearest wall on her profit side within her 1σ, again when its state changes
    tl, said, side = fr.get("timeline") or [], set(), ("CE" if S > 0 else "PE")
    for t in mins:
        i, m = ix[t], M(t)
        if m <= m0 or m > end or i >= len(tl) or not tl[i] or i >= len(spot) or spot[i] is None:
            continue
        fw = [f for f in tl[i].get("fronts") or () if f.get("side") == side and f.get("k") is not None and S * (f["k"] - spot[i]) > 0]
        sg = _sigma(b3, m)
        if not fw or sg is None:
            continue
        w = min(fw, key=lambda f: abs(f["k"] - spot[i]))
        key = (w["k"], w.get("state") == "UNWINDING")           # once per strike, again only when its writers turn to covering
        if abs(w["k"] - spot[i]) > sg or key in said or (w["k"], True) in said:
            continue
        said.add(key)
        add(t, "E15", "·", f"AHEAD {w['k']:,.0f}s {side} wall · writers {WALL.get(w.get('state'), 'quiet')} · if {w['k']:,.0f}s is "
            f"taken they must cover · wrong if they keep adding", "the nearest wall on your profit side, within your 1σ (3-min bands)")

    # the quiet rules: in time order; a push line merges into the last push line the same way when no push the other way came
    # between (the merged line moves to the newest place); no line repeats the one before it
    out.sort(key=lambda r: M(r["t"]))
    lines = []
    for r in out:
        prev = next((x for x in reversed(lines) if x.get("_n")), None) if r["k"] in PUSHK else None
        if prev and prev["dir"] == r["dir"]:
            lines.remove(prev)
            prev["_n"] += 1
            prev["_broke"] += r["k"] in ("E1", "E4")
            prev["_floor"] = r.get("floor") or prev.get("_floor")
            prev["t"], prev["why"] = r["t"], r["why"]
            prev["text"] = (f"{prev['_n']} PUSHES your way since {prev['_t0']} · {prev['_broke']} broke the wall" if r["dir"] == "▲" else
                            f"{prev['_n']} pushes against you since {prev['_t0']} · {prev['_broke']} broke your {back} · {stop(r['t'])}")                 + (f" · {prev['_floor']}" if prev.get("_floor") else "")
            lines.append(prev)
            continue
        if lines and lines[-1]["text"] == r["text"]:
            continue
        if r["k"] in PUSHK:
            r.update(_n=1, _broke=int(r["k"] in ("E1", "E4")), _t0=r["t"], _floor=r.get("floor"))
        lines.append(r)
    return {"lines": [{k: v for k, v in r.items() if not k.startswith("_") and k != "floor"} for r in lines], "fast": fast}


def for_exec(fr, ex, her=None, oiflow=None):
    """The day's lanes from execute.day_state (ex): one per PLAN B trade (closed or open), and her marked trade's when no plan
    trade is open (her = {"side": BUY|SELL, "m0": "HH:MM"}). -> {"open": the open trade's lane or None, "trades": [...]}."""
    if not ex or not ex.get("ok"):
        return {"open": None, "trades": []}
    b, mins, fut = ex.get("plan_b") or {}, fr.get("mins") or [], fr.get("fut") or []
    trades = [dict(t, m0=HM(M(t["t"]) + 2)) for t in b.get("trades") or ()]
    if b.get("open"):
        trades.append(dict(b["open"], m0=HM(M(b["open"]["t"]) + 2), x=None))
    elif her and her.get("m0") in mins:
        i = mins.index(her["m0"])
        trades.append({"t": her["m0"], "side": her["side"], "px": fut[i] if i < len(fut) else None, "stop": None, "m0": her["m0"],
                       "x": None, "her": True})
    out = [dict({k: tr.get(k) for k in ("t", "side", "px", "stop", "m0", "x")}, her=bool(tr.get("her")),
                **lane(fr, tr, ex.get("upto"), oiflow, ex.get("b3"))) for tr in trades]
    return {"open": next((o for o in out if o["x"] is None), None), "trades": out}


def log_rows(lanes, at):
    """The lane's journal rows for data/exec/<day>.jsonl: one per line as it was said (a merged line logs each count it showed)."""
    return [dict(ln, kind="lane", trade=tr["t"], side=tr["side"], at=at, key=f"L|{tr['t']}|{ln['t']}|{ln['k']}|{ln['text']}")
            for tr in (lanes or {}).get("trades") or () for ln in tr["lines"]]
