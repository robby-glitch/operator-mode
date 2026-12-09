"""kahani.py -- DIN KI KAHANI (spec docs/superpowers/specs/2026-12-02-din-ki-kahani-design.md, her "Approve, build it" 2 Dec).

The day told as EVENTS and CHAPTERS from the three frames GET /api/jarvis serves (NIFTY, SENSEX, BANKNIFTY) and the plan's day
rows (jarvis_page.exec_rows). Code reads every fact; a model only words them (jarvis_voice.kahani_read). Display only: nothing
here is a rule, nothing colours the plan, nothing is scored against what price did next.

No look-ahead: nothing after `upto` is read, and a swing pivot or a big print counts only from the minute it was KNOWN.
Every price, time and multiple is [M]; the size cut-offs, the result test, the meters and the "means" lines are [I].

An event carries one or more of five ACTS: HIT (effort), OPENED (commitment), CLOSED (surrender), GOT PRICE / ABSORBED (result).
"Significant" = at least K[0] times the day's own running normal up to that minute (the median of the absolute values so far).
"""
import bisect
from datetime import datetime, timedelta, timezone

IDX = ("NIFTY", "SENSEX", "BANKNIFTY")
K = (3, 5, 8)          # [I] size bars 1 / 2 / 3 at >= 3x / 5x / 8x the day's running normal (3x is what she saw on 2 Dec)
WARM = 10              # [I] a running normal needs this many values before anything is called big
WR_N = 6               # strikes each side of ATM the writer read looks at
WR_FLOOR = 1.0         # [I] lakh: a writer move under this is never an event, however quiet the morning was
WR_K = 2               # [I] writers' nets build over minutes (rolls, not spikes): 2x their normal, tuned on 2 Dec
OPEN_SKIP = 3          # the first minutes' auction prints are the open's own chapter, never a HIT
GOT, HELD = 1.5, 0.5   # [I] a hit GOT PRICE when price moved >= 1.5x a normal 3-min move its way; ABSORBED at <= 0.5x
IST = timezone(timedelta(hours=5, minutes=30))
WHO = {1: "Buyers", -1: "Sellers", 0: "Nobody"}


def M(hm):
    h, m = str(hm).split(":")[:2]
    return int(h) * 60 + int(m)


def HM(m):
    return f"{int(m) // 60:02d}:{int(m) % 60:02d}"


def F(x):
    return f"{x:,.0f}"


def _g(fr, k, i):
    v = fr.get(k) or ()
    return v[i] if i < len(v) else None


class _Norm:
    """The day's running normal: the median of |x| over the values added so far (never the current one)."""
    def __init__(self):
        self.v = []

    def get(self):
        return self.v[len(self.v) // 2] if len(self.v) >= WARM else None

    def add(self, x):
        if x is not None:
            bisect.insort(self.v, abs(x))


def _size(mult):
    return 3 if mult >= K[2] else 2 if mult >= K[1] else 1 if mult >= K[0] else 0


def _n(fr, upto):
    """How many of the frame's minutes are at or before `upto` (HH:MM)."""
    mins = fr.get("mins") or []
    if upto is None:
        return len(mins)
    return sum(1 for t in mins if t <= upto)


def bars(fr, n):
    """3-min futures bars over the first n minutes: o from fo, h / l from fhi / flo, c from fut; VWAP and the 2-3 sigma bands
    at the bar's last minute. A minute with a missing price is skipped, never filled."""
    out = []
    for i in range(n):
        t = fr["mins"][i]
        o, h, l, c = (_g(fr, k, i) for k in ("fo", "fhi", "flo", "fut"))
        if None in (o, h, l, c):
            continue
        b = HM(555 + (M(t) - 555) // 3 * 3)
        if not out or out[-1]["t"] != b:
            out.append({"t": b, "o": o, "h": h, "l": l, "c": c, "last": t})
        x = out[-1]
        x["h"], x["l"], x["c"], x["last"] = max(x["h"], h), min(x["l"], l), c, t
        vw, sd = _g(fr, "vwap", i), _g(fr, "sd", i) or 0
        if vw is not None:
            x.update(vw=round(vw, 1), u2=round(vw + 2 * sd, 1), u3=round(vw + 3 * sd, 1), d2=round(vw - 2 * sd, 1),
                     d3=round(vw - 3 * sd, 1))
    return out


class _Book:
    """The day's facts by clock minute; the facts of one minute are one event. Each fact keeps the minute it was KNOWN,
    so a snapshot shows only the facts known by then (a late print never hides, or leaks into, an earlier event)."""
    def __init__(self):
        self.e = {}

    def add(self, m, act, side, size, what, means=None, chips=(), chapter=False, known=None, sig=None, why=None, hit=None):
        self.e.setdefault(m, []).append({"act": act, "side": side, "size": size, "what": what, "means": means, "hit": hit,
                                         "chips": [c for c in chips if c], "chapter": chapter,
                                         "known": m if known is None else known, "sig": sig, "why": list(why or ())})

    def near(self, m, span=2, hit=None):
        """The minute of the nearest HIT within `span` minutes (by that hitter when `hit` is given), else None."""
        ms = [x for x, ps in self.e.items() if abs(x - m) <= span
              and any(p["act"] == "HIT" and (hit is None or p["hit"] == hit) for p in ps)]
        return min(ms, key=lambda x: abs(x - m)) if ms else None

    def out(self, upto_m):
        rows = []
        for m in sorted(self.e):
            ps = [p for p in self.e[m] if p["known"] <= upto_m]
            if not ps:
                continue
            lead = next((p["side"] for p in ps if p["chapter"]), None)     # a chapter's side is the event's side
            w = sum(max(1, p["size"]) * (p["side"] or 0) for p in ps)
            side = lead if lead is not None else (w > 0) - (w < 0)
            sig = next((p for p in ps if p["sig"]), None)
            rows.append({"t": HM(m), "m": m, "acts": list(dict.fromkeys(p["act"] for p in ps if p["act"])),
                         "side": {1: "b", -1: "s", 0: "n"}[side], "size": max(p["size"] for p in ps),
                         "what": " · ".join(p["what"] for p in ps if p["what"]),
                         "means": next((p["means"] for p in ps if p["means"]), ""),
                         "chips": list(dict.fromkeys([c for p in ps if p["chapter"] for c in p["chips"]]       # the chapter's,
                                                     + [c for p in ps for c in p["chips"] if c.startswith("bada")]  # her prints,
                                                     + [c for p in ps for c in p["chips"]]))[:3],                 # then the rest
                         "chapter": any(p["chapter"] for p in ps), "sig": sig and sig["sig"], "why": sig["why"] if sig else [],
                         "known": HM(min(p["known"] for p in ps))})
        return rows


def _hits(fr, n, book):
    """HIT clusters (same side, gaps of <= 2 min) at >= K[0]x the running normal of the Dext delta, each with its result."""
    mins, d, fut = fr["mins"], fr.get("delta") or [], fr.get("fut") or []
    nd, n3, hits, cl = _Norm(), [None] * n, [], []
    norm3 = _Norm()
    for i in range(n):
        n3[i] = norm3.get()
        if i >= 3 and fut[i] is not None and fut[i - 3] is not None:
            norm3.add(fut[i] - fut[i - 3])
        x, nm = (d[i] if i < len(d) else None), nd.get()
        if i >= OPEN_SKIP and x is not None and nm and abs(x) >= K[0] * nm:
            hits.append((i, x, abs(x) / nm))
        nd.add(x)
    for i, x, mult in hits:
        s = 1 if x > 0 else -1
        if cl and cl[-1]["s"] == s and i - cl[-1]["end"] <= 2:
            c = cl[-1]
            c["end"] = i
            if mult > c["mult"]:
                c["peak"], c["mult"] = i, mult
        else:
            cl.append({"s": s, "start": i, "end": i, "peak": i, "mult": mult})
    pushes = fr.get("pushes") or ()
    best = 0.0
    for c in cl:
        s, i0, i1, ip = c["s"], c["start"], c["end"], c["peak"]
        j = i1 + 3
        res, known = None, M(mins[ip])
        a = fut[i0 - 1] if i0 >= 1 else None
        if j < n and a is not None and fut[j] is not None and n3[i0]:
            mv = (fut[j] - a) * s
            res = "GOT PRICE" if mv >= GOT * n3[i0] else "ABSORBED" if mv <= HELD * n3[i0] else None
            known = M(mins[j])
        side = -s if res == "ABSORBED" else s
        span = i1 - i0 + 1
        what = f"{WHO[s]} hit ×{c['mult']:.0f} normal{f' over {span} min' if span > 1 else ''} · {F(fut[ip])}f"
        means = {"GOT PRICE": f"{WHO[s]} pay up and get price", "ABSORBED": f"{WHO[s]}' effort absorbed: the other side holds",
                 None: f"{WHO[s]} press hard"}[res]
        chips = ["dhakka, price mila" if res == "GOT PRICE" else "dhakka, price nahi hila" if res == "ABSORBED" else "dhakka"]
        chips += [p["ans"] for p in pushes if p.get("ans") and i0 - 1 <= _ix(mins, p.get("t")) <= i1 + 1][:1]
        chapter = False
        vw = _g(fr, "vwap", ip)
        if c["mult"] > best:                       # the day's biggest minute so far, hit AGAINST the VWAP side: a fight
            chapter = best > 0 and vw is not None and (fut[ip] - vw) * s < 0      # for the leg, not with it
            best = c["mult"]
            if chapter:
                what = f"The day's biggest minute so far, {'under' if s > 0 else 'over'} VWAP: " + what[0].lower() + what[1:]
        book.add(M(mins[ip]), "HIT", side, _size(c["mult"]), what, means, chips, chapter, known, hit=s)
        if res:
            book.add(M(mins[ip]), res, side, 0, None)


def _ix(mins, t):
    if not t:
        return -99
    try:
        return mins.index(t[:5])
    except ValueError:
        return -99


def _foi(fr, n, book):
    """Futures OI steps at >= K[0]x the running normal of the non-zero minute changes, read with the price change."""
    mins, oi, fut = fr["mins"], fr.get("oi") or [], fr.get("fut") or []
    no = _Norm()
    for i in range(1, min(n, len(oi))):
        if oi[i] is None or oi[i - 1] is None or fut[i] is None or fut[i - 1] is None:
            continue
        dx, nm = oi[i] - oi[i - 1], no.get()
        if dx and i >= OPEN_SKIP and nm and abs(dx) >= K[0] * nm:
            dp = fut[i] - fut[i - 1]
            if dx > 0:
                act, side, w = "OPENED", (-1 if dp < 0 else 1 if dp > 0 else 0), ("fresh shorts" if dp < 0 else "fresh longs" if dp > 0 else "new positions, price flat")
            else:
                act, side, w = "CLOSED", (1 if dp > 0 else -1 if dp < 0 else 0), ("shorts cover" if dp > 0 else "longs out" if dp < 0 else "positions close, price flat")
            m, sz = M(mins[i]), _size(abs(dx) / nm)
            e = book.near(m)
            if e is None and sz < 2:               # [I] a lone futures-OI step under 5x is not a story; with a HIT it is a chip
                no.add(dx)
                continue
            chip = "fut OI ▲ naye " + ("short" if dp < 0 else "long") if dx > 0 else "fut OI ▼ " + ("short cover" if dp > 0 else "longs nikle")
            book.add(m if e is None else e, act, side, sz, f"futures OI {'▲' if dx > 0 else '▼'} ×{abs(dx) / nm:.0f} normal: {w}",
                     None if e is not None else w[0].upper() + w[1:], [chip])
        if dx:
            no.add(dx)


def _rng(ks):
    ks = sorted(ks)
    return f"{F(ks[0])}s" if len(ks) == 1 else f"{F(ks[0])}–{F(ks[-1])}s"


WR = {("ce", 1): ("OPENED", -1, "Call writers write", "A lid is built at", "CE likh rahe"),
      ("ce", -1): ("CLOSED", 1, "Call writers cover", "The lid comes off at", "CE bhage"),
      ("pe", 1): ("OPENED", 1, "Put writers write", "A floor is built at", "PE likh rahe"),
      ("pe", -1): ("CLOSED", -1, "Put writers leave", "The floor walks away at", "PE bhage")}


def _writers(fr, n, book):
    """Writers, every 5 minutes: the NET CE (and PE) OI change over the strikes within WR_N of ATM, at >= K[0]x the running
    normal of those 5-min nets (and >= WR_FLOOR lakh). A roll (write one strike, cover the next) nets out and is no event.
    The strikes named are the ones that moved the net's way by >= WR_FLOOR."""
    mins, lad, step = fr["mins"], fr.get("ladder") or {}, fr.get("step") or 50
    nw = _Norm()
    for i in range(5, n):
        if M(mins[i]) % 5:
            continue
        a, b = lad.get(mins[i - 5]) or {}, lad.get(mins[i]) or {}
        if not a.get("ce") or not b.get("ce") or not b.get("spot"):
            continue
        atm = round(b["spot"] / step) * step
        nm, net = nw.get(), {}
        for sd in ("ce", "pe"):
            ch = {}
            for k in range(int(atm - WR_N * step), int(atm + WR_N * step) + 1, step):
                x, y = (a.get(sd) or {}).get(str(k)), (b.get(sd) or {}).get(str(k))
                if x is not None and y is not None:
                    ch[k] = y - x
            if ch:
                net[sd] = (sum(ch.values()), ch)
        first = mins[i - 5] == mins[0]            # the open's own writers: no normal yet, always told
        for sd, (tot, ch) in sorted(net.items(), key=lambda kv: -abs(kv[1][0])):
            if abs(tot) < WR_FLOOR or not first and (not nm or abs(tot) < WR_K * nm):
                continue
            g = 1 if tot > 0 else -1
            ks = [k for k, c in ch.items() if c * g >= WR_FLOOR] or [max(ch, key=lambda k: ch[k] * g)]
            act, side, verb, means, chip = WR[(sd, g)]
            book.add(M(mins[i]), act, side, 1 if first else _size(abs(tot) / nm * K[0] / WR_K), f"{verb} {_rng(ks)} (net {tot:+.1f}L)", f"{means} {_rng(ks)}",
                     [f"{chip} {_rng(ks)}"])
        for tot, _ in net.values():
            nw.add(tot)


def _first15(fr, n, book):
    """Her first-15 rule (first15-break-her-definition): the first WHOLE 15-min candle beyond the 09:15-09:29 range."""
    mins = fr["mins"]
    f15 = [i for i in range(n) if mins[i] < "09:30"]
    his = [_g(fr, "fhi", i) for i in f15 if _g(fr, "fhi", i) is not None]
    los = [_g(fr, "flo", i) for i in f15 if _g(fr, "flo", i) is not None]
    if len(f15) < 15 or not his or not los:
        return None
    hi, lo = max(his), min(los)
    for s in range(570, 15 * 60 + 30, 15):
        ix = [i for i in range(n) if s <= M(mins[i]) < s + 15]
        if not ix or M(mins[ix[-1]]) != s + 14:
            return {"hi": hi, "lo": lo, "side": 0}
        h = max(_g(fr, "fhi", i) for i in ix if _g(fr, "fhi", i) is not None)
        l = min(_g(fr, "flo", i) for i in ix if _g(fr, "flo", i) is not None)
        if h < lo or l > hi:
            up = l > hi
            book.add(s + 14, "GOT PRICE", 1 if up else -1, 2,
                     f"A whole 15-min candle {'above the first-15 high ' + F(hi) if up else 'under the first-15 low ' + F(lo)}f",
                     f"{'Buyers' if up else 'Sellers'} hold the first-15 range: no {'sells from above' if up else 'buys from below'}",
                     [f"first-15 TOOTA {'▲' if up else '▼'}"], True, s + 14)
            return {"hi": hi, "lo": lo, "side": 1 if up else -1}
    return {"hi": hi, "lo": lo, "side": 0}


def _vwap(bs, book):
    """VWAP won or lost: the first 3-min close on the other side after at least three closes on one side."""
    side, run, start = 0, 0, None
    for b in bs:
        if b.get("vw") is None:
            continue
        s = 1 if b["c"] > b["vw"] else -1 if b["c"] < b["vw"] else 0
        if not s:
            continue
        if s != side:
            if side and run >= 3:
                book.add(M(b["last"]), "GOT PRICE", s, 2,
                         f"First 3-min close {'above' if s > 0 else 'under'} VWAP since {start} ({F(b['c'])}f vs {F(b['vw'])}f)",
                         "VWAP back with buyers" if s > 0 else "VWAP lost to sellers", ["VWAP wapas" if s > 0 else "VWAP gaya"], True)
            side, run, start = s, 0, b["t"]
        run += 1
    return side


def _pivots(fr, upto_m, book):
    """Swings at the minute they were KNOWN: a leg's end (a new day extreme) is a chapter; a lower high / higher low is an
    event (its break is the market state's change, _mstate)."""
    mins, fhi, flo = fr["mins"], fr.get("fhi") or [], fr.get("flo") or []
    for p in fr.get("pivots") or ():
        k, t, px = M(p["known"]), M(p["t"]), p["px"]
        if k > upto_m or t < 570:
            continue
        i = _ix(mins, p["t"])
        lows = [x for x in flo[:i] if x is not None]
        highs = [x for x in fhi[:i] if x is not None]
        low = p["kind"] == "L"
        ext = (not lows or px <= min(lows)) if low else (not highs or px >= max(highs))
        if ext:
            book.add(t, "ABSORBED", 1 if low else -1, 2, f"The leg stops at the day {'low' if low else 'high'} {F(px)}f",
                     f"{'Sellers' if low else 'Buyers'}' leg is over for now", ["din ka low" if low else "din ka high", f"pakka {p['known']}"],
                     True, k)
            continue
        lab = p.get("lab") or ""
        book.add(t, "ABSORBED", 1 if low else -1, 1, f"{'Higher low' if lab == 'HL' else 'Lower high' if lab == 'LH' else lab} {F(px)}f",
                 f"{'Buyers hold above the low' if low else 'Sellers hold under the high'}", [lab, f"pakka {p['known']}"], False, k)


TREND = {1: "TREND ▲", -1: "TREND ▼", 0: "RANGE"}


def _mstate(fr, n, book):
    """The frame's own market state (jarvis mstate): a change of DIRECTION is a chapter (a same-way confirmation is not);
    when the old word had a swing line, that line is what broke."""
    ms, prev = (fr.get("mstate") or [])[:n], None
    for x in ms:
        if not x or x.get("dir") is None:
            continue
        if prev is not None and x["dir"] != prev["dir"]:
            d, pl = x["dir"], prev.get("line") or ""
            lab = pl[pl.find("(") + 1:].split()[0] if "(" in pl else ""
            brk = f" · the {pl[pl.find('(') + 1:].rstrip(')')} line {pl[5:].split(' (')[0]}f breaks" if pl.startswith("line ") else ""
            book.add(M(x["t"]), "GOT PRICE", d or -prev["dir"], 2, f"{prev['word']} → {x['word']}{brk}",  # RANGE: the breaker
                     {1: "Buyers own the leg", -1: "Sellers own the leg", 0: "Nobody owns it: a range"}[d],
                     [TREND[d]] + ([f"{lab} toota"] if lab in ("LH", "HL") else []), True)
        prev = x


def _sync(frames, upto, book):
    """All three indices making a new day extreme on SPOT within 5 min, after at least 15 min without one (a return)."""
    marks = {}
    for idx in IDX:
        fr = frames.get(idx) or {}
        n, mins, sp = _n(fr, upto), fr.get("mins") or [], fr.get("spot") or []
        lo = hi = None
        for i in range(min(n, len(sp))):
            x = sp[i]
            if x is None:
                continue
            m = M(mins[i])
            if lo is not None and x < lo and m >= 570:
                marks.setdefault((idx, -1), []).append((m, x))
            if hi is not None and x > hi and m >= 570:
                marks.setdefault((idx, 1), []).append((m, x))
            lo, hi = x if lo is None else min(lo, x), x if hi is None else max(hi, x)
    nf = frames.get("NIFTY") or {}
    for d in (-1, 1):
        last = None
        for m, x in marks.get(("NIFTY", d), []):
            ret = last is None or m - last >= 15
            last = m
            if not ret or not all(any(abs(m2 - m) <= 5 for m2, _ in marks.get((o, d), [])) for o in IDX[1:]):
                continue
            i = _ix(nf.get("mins") or [], HM(m))
            fx = (nf.get("flo") if d < 0 else nf.get("fhi")) or []
            prior = [v for v in fx[:max(0, i - 2)] if v is not None]
            now = [v for v in fx[max(0, i - 2):i + 1] if v is not None]
            fut_new = bool(prior and now) and (min(now) < min(prior) if d < 0 else max(now) > max(prior))
            word = "low" if d < 0 else "high"
            book.add(m, "GOT PRICE" if fut_new else "ABSORBED", d if fut_new else 0, 1,
                     f"All three make a new day {word} on spot (NIFTY {F(x)}s)" + ("" if fut_new else f" · NIFTY fut holds its {word}"),
                     None if fut_new else f"Spot makes the new {word}; futures do not follow",
                     ["3 index saath naya " + word] + ([] if fut_new else ["fut " + ("HL · spot LL" if d < 0 else "LH · spot HH")]))


def _prints(fr, upto_m, book):
    """Her BADA PRINTS (ctx.bada), from the minute the decoder WROTE them (rec)."""
    for x in (fr.get("ctx") or {}).get("bada") or ():
        if not x.get("time"):
            continue
        m = M(x["time"])
        k = M(datetime.fromtimestamp(x["rec"], IST).strftime("%H:%M")) if x.get("rec") else m
        if k > upto_m:
            continue
        who = "buyer" if (x.get("side") or 0) > 0 else "seller"
        e = book.near(m + 2, 2, 1 if who == "buyer" else -1)   # `time` is the print's 5-min bucket: m..m+4
        if e is not None:
            book.add(e, None, 0, 0, None, None, [f"bada {who} {F(x['p'])}f"], known=k)
        else:
            book.add(m, "HIT", 1 if who == "buyer" else -1, 2, f"Big {who} at {F(x['p'])}f", f"A big {who} steps in", [f"bada {who}"], known=k)


def _plan(fr, rows, upto_m, book):
    """Each plan signal: the plan's TAKE / SKIP and its reasons (the zone card), plan A's result once it has closed."""
    res = {(r.get("t"), r.get("side")): r for r in rows if r.get("kind") == "result"}
    closeA = {(r.get("t"), r.get("side")): r for r in rows if r.get("kind") == "close" and r.get("plan") == "A"}
    out = []
    for z in fr.get("zone_cards") or ():
        m = M(z["t"])
        if m > upto_m:
            continue
        parts = [p.strip() for p in (z.get("why") or "").split("·")]
        why = []
        for p in parts:
            if not p or p.startswith(("PLAN:", "GRADE")) or "lots" in p:
                continue
            p = p.replace("signs shown, not counted: ", "")
            why.append(["x" if "✗" in p or "SKIP" in p else "y" if "✓" in p or "taken" in p else "n", p.replace(" ✗", "").replace(" ✓", "")])
        why = why[:4]
        a = closeA.get((z["t"], z["side"]))
        chips = []
        if a and a.get("x") and M(a["x"]) <= upto_m:
            chips.append(f"Plan A: {a['pts']:+.0f}")
        verdict = "TAKE" if z.get("verdict") == "TAKE" else "SKIP"
        book.add(m, None, 0, 0, f"{z['side']} {F(z['px'])}f", why[0][1] if why else "", chips, sig=verdict, why=why)
        r = res.get((z["t"], z["side"]))
        out.append({"t": z["t"], "side": z["side"], "px": z["px"], "plan": verdict, "why": why,
                    "a_pts": a["pts"] if a and a.get("x") and M(a["x"]) <= upto_m else None,
                    "b_pts": r["pts"] if r and r.get("b") == "TAKEN" and r.get("stop") and M(r["stop"]) <= upto_m else None})
    return out


def _open(fr, book):
    lv = (fr.get("ctx") or {}).get("levels") or {}
    o, pdc, pdh, pdl = _g(fr, "fo", 0), lv.get("PDC"), lv.get("PDH"), lv.get("PDL")
    if o is None:
        return
    d = sum(x for x in (fr.get("delta") or [])[:3] if x is not None)
    side = 1 if d > 0 else -1 if d < 0 else 0
    gap = f"{o - pdc:+,.0f} vs yesterday's close {F(pdc)}f" if pdc else "yesterday's close not read"
    where, chip = ("", "kal ki range mein khula")
    if pdl and o < pdl:
        where, chip = f" · under yesterday's low {F(pdl)}f", "PDL ke neeche khula"
    elif pdh and o > pdh:
        where, chip = f" · over yesterday's high {F(pdh)}f", "PDH ke upar khula"
    book.add(M(fr["mins"][0]), "HIT" if side else None, side, 1, f"Opens {F(o)}f, {gap}{where}",
             f"{WHO[side]} take the open" if side else "A quiet open", [chip], True)


def _story(fr, n, ev, bs):
    """THE STORY NOW: since the last chapter, the wrong-if line, the next wall, the two meters [I]."""
    chs = [e for e in ev if e["chapter"]]
    last = chs[-1] if chs else None
    px = next((fr["fut"][i] for i in range(n - 1, -1, -1) if fr["fut"][i] is not None), None)
    vw = next((fr["vwap"][i] for i in range(n - 1, -1, -1) if _g(fr, "vwap", i) is not None), None)
    pos = f"Price {F(px)}f, {'above' if px >= vw else 'under'} VWAP {F(vw)}f." if px is not None and vw is not None else ""
    now = (f"{WHO[{'b': 1, 's': -1}.get(last['side'], 0)]} since {last['t']}: {last['what']}. " if last else "") + pos
    wrong = None
    ms = fr.get("mstate") or ()
    if n and len(ms) >= n:
        line = ms[n - 1].get("line") or ""
        if line.startswith("line "):
            lv, why = line[5:].split(" (", 1) if " (" in line else (line[5:], "")
            v = float(lv.replace(",", ""))
            wrong = f"price {'under' if px is not None and v <= px else 'over'} {lv}f ({why.rstrip(')')})"
    if wrong is None and px is not None and vw is not None:
        wrong = f"a 3-min close back {'under' if px >= vw else 'over'} VWAP {F(vw)}f"
    fight = None
    lads = fr.get("ladder") or {}
    t = max((k for k in lads if n and k <= fr["mins"][n - 1]), default=None)   # the chain stops at 15:30, futures at 15:40
    lad = lads.get(t)
    if lad and lad.get("spot") and px is not None:
        step, sp = fr.get("step") or 50, lad["spot"]
        up = vw is None or px >= vw
        sd, ks = ("ce", [k for k in range(int(sp // step * step) + step, int(sp) + 4 * step, step)]) if up else \
                 ("pe", [k for k in range(int(sp // step * step), int(sp) - 4 * step, -step)])
        oi = [(k, (lad.get(sd) or {}).get(str(k))) for k in ks]
        oi = [x for x in oi if x[1] is not None]
        if oi:
            k, v = max(oi, key=lambda x: x[1])
            fight = f"{F(k)}s {sd.upper()} wall ≈{F(k + (px - sp))}f · {v:.0f}L"
    cut = (M(fr["mins"][n - 1]) - 30) if n else 0
    B = sum(max(1, e["size"]) for e in ev if e["m"] > cut and e["side"] == "b")
    S = sum(max(1, e["size"]) for e in ev if e["m"] > cut and e["side"] == "s")
    def word(s):                                   # the side's latest telling chip; a bare "dhakka" only when nothing else
        cs = [c for e in reversed(ev) if e["m"] > cut and e["side"] == s for c in e["chips"]]
        return next((c for c in cs if c != "dhakka"), cs[0] if cs else "chup")
    mb = round(5 * B / (B + S)) if B + S else 0
    return {"since": last["t"] if last else None, "chapter": last["what"] if last else None, "now": now.strip(),
            "wrong_if": wrong, "next_fight": fight, "px": px, "vw": vw,
            "meters": {"buyers": [mb, word("b")], "sellers": [(5 - mb) if B + S else 0, word("s")]}}


def _synctab(frames, upto):
    out = []
    for idx in IDX:
        fr = frames.get(idx) or {}
        n = _n(fr, upto)
        if not n:
            out.append({"idx": idx, "why": "can't see · no frame"})
            continue
        mins = fr["mins"]
        lo = min(((x, mins[i]) for i, x in enumerate((fr.get("flo") or [])[:n]) if x is not None), default=None)
        hi = max(((x, mins[i]) for i, x in enumerate((fr.get("fhi") or [])[:n]) if x is not None), default=None)
        sp = [(x, mins[i]) for i, x in enumerate((fr.get("spot") or [])[:n]) if x is not None]
        bs = bars(fr, n)
        side = vws = None
        for b in bs:
            if b.get("vw") is None:
                continue
            s = "above" if b["c"] > b["vw"] else "under"
            if s != side:
                side, vws = s, b["last"]
        out.append({"idx": idx, "low": lo and [lo[0], lo[1]], "high": hi and [hi[0], hi[1]],
                    "spot_low": sp and list(min(sp)), "spot_high": sp and list(max(sp)), "vwap": side and [side, vws],
                    "from": mins[0]})
    return out


def build(frames, rows=(), upto=None):
    """The kahani of frames["NIFTY"] up to `upto` (HH:MM, default: its last minute) -> {bars, events, story, plan, sync, cant}."""
    nf = frames.get("NIFTY") or {}
    if not nf.get("ok") or not nf.get("mins"):
        return {"ok": False, "why": "can't see · no NIFTY frame"}
    n = _n(nf, upto)
    if not n:
        return {"ok": False, "why": f"can't see · nothing before {upto}"}
    upto = nf["mins"][n - 1]
    um, book, bs = M(upto), _Book(), bars(nf, n)
    _open(nf, book)
    _hits(nf, n, book)
    _foi(nf, n, book)
    _writers(nf, n, book)
    f15 = _first15(nf, n, book)
    _vwap(bs, book)
    _pivots(nf, um, book)
    _mstate(nf, n, book)
    _sync(frames, upto, book)
    _prints(nf, um, book)
    plan = _plan(nf, list(rows or ()), um, book)
    ev = book.out(um)
    cant = []
    for idx in IDX:
        fr = frames.get(idx) or {}
        if not fr.get("mins"):
            cant.append(f"{idx}: can't see · no frame")
        elif fr["mins"][0] > "09:15":
            cant.append(f"{idx} futures recorded from {fr['mins'][0]}: its line starts there")
    miss = sum(1 for x in (nf.get("delta") or [])[:n] if x is None)
    if miss:
        cant.append(f"NIFTY Dext delta not read for {miss} min: no HIT can be seen there")
    dte = (nf.get("ctx") or {}).get("dte")
    return {"ok": True, "day": nf.get("day"), "idx": "NIFTY", "upto": upto, "expiry": dte == 0,
            "bars": {idx: bars(frames[idx], _n(frames[idx], upto)) for idx in IDX if (frames.get(idx) or {}).get("mins")},
            "levels": {**((nf.get("ctx") or {}).get("levels") or {}), **({"F15H": f15["hi"], "F15L": f15["lo"]} if f15 else {})},
            "events": ev, "chapters": [e["t"] for e in ev if e["chapter"]], "story": _story(nf, n, ev, bs), "plan": plan,
            "sync": _synctab(frames, upto), "cant": cant}


def packet(k):
    """THE KAHANI READ's packet (jarvis_voice.kahani_read): the story as plain text, every number exactly as the page shows
    it, so the fence can hold the model to it. Nothing after k["upto"] is in it."""
    s, ev = k["story"], k["events"]
    out = [f"{k['idx']} · {k['day']} · as of {k['upto']} (nothing later exists)"] + (["EXPIRY DAY"] if k.get("expiry") else [])
    out += ["HER SETUP: the 3-min VWAP bands, the zone from 2σ to 3σ, the first 15 minutes' range, whole 15-min candles, "
            "no new trades after 15:00.",
            "LEVELS: " + " · ".join(f"{n} {F(v)}f" for n, v in k["levels"].items() if isinstance(v, (int, float))),
            f"THE STORY NOW (code): {s['now']}",
            f"GALAT AGAR (code): {s['wrong_if'] or 'could not check'}",
            f"AGLI LADAI (code): {s['next_fight'] or 'could not check: no wall read in the chain'}",
            "CHAPTERS:"]
    out += [f"{e['t']} · {e['what']}" + (f" · {e['means']}" if e["means"] else "") for e in ev if e["chapter"]] or ["none yet"]
    out.append("LAST EVENTS (oldest first):")
    out += [f"{e['t']} · {'/'.join(e['acts']) or 'SIGNAL ' + str(e['sig'])} · {e['what']}"
            + (f" · {', '.join(e['chips'])}" if e["chips"] else "") for e in ev[-12:]] or ["none yet"]
    out.append("THE PLAN'S SIGNALS:")
    out += [f"{p['t']} {p['side']} {F(p['px'])}f · {p['plan']} · " + "; ".join(w for _, w in p["why"])
            + (f" · plan A {p['a_pts']:+.0f} pts" if p["a_pts"] is not None else "")
            + (f" · plan B {p['b_pts']:+.0f} pts" if p["b_pts"] is not None else "") for p in k["plan"]] or ["none yet"]
    out.append("THE THREE INDICES (futures f, spot s):")
    for x in k["sync"]:
        if x.get("why"):
            out.append(f"{x['idx']}: {x['why']}")
            continue
        lo, hi, sl, sh, vw = x["low"], x["high"], x["spot_low"], x["spot_high"], x["vwap"]
        out.append(f"{x['idx']}: low {F(lo[0])}f at {lo[1]} · high {F(hi[0])}f at {hi[1]} · spot low {F(sl[0])}s at {sl[1]}"
                   f" · spot high {F(sh[0])}s at {sh[1]}" + (f" · {vw[0]} VWAP since {vw[1]}" if vw else ""))
    if k["cant"]:
        out.append("CAN'T SEE: " + " · ".join(k["cant"]))
    return "\n".join(out)
