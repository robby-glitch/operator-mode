import sys, statistics, collections
sys.path.insert(0, ".")
import jarvis, importlib.util as _u
_s = _u.spec_from_file_location("rt", __import__("os").path.dirname(__import__("os").path.abspath(__file__)) + "/jarvis_turns_lib.py"); _m = _u.module_from_spec(_s); _s.loader.exec_module(_m); zig, M, DAYS, REV = _m.zig, _m.M, _m.DAYS, _m.REV
def score(d, cs_fn):
    cs = cs_fn(); fut = d["fut"]
    rows = [(c["at"], fut[i], int(c.get("lean") or 0), ((c.get("action") or {}).get("said") or c["word"]).split()[0]) for i, c in enumerate(cs)]
    rows = [r for r in rows if r[0] >= "10:00"]
    piv = zig([(t, f) for t, f, _, _ in rows])
    ep = fa = 0; prev = None
    for k, (t, f, ln, w) in enumerate(rows):
        if w == "PALAT?" and prev != "PALAT?":
            ep += 1; w60 = [x[1] for x in rows[k + 1:] if M(x[0]) <= M(t) + 60]
            if ln and w60 and max(-ln * (v - f) for v in w60) < REV / 2: fa += 1
        prev = w
    wl, wp, never = [], [], 0; held_p = 0
    for a, tp, p in piv:
        new = -1 if a == "H" else 1
        at = [r for r in rows if r[0] <= tp]
        if not at: continue
        ln = at[-1][2]
        if ln == -new:      # a real turn against the lean: first PALAT? / PALAT word or lean flip at or after it (within 10 min before counts as 0)
            w = next((r for r in rows if M(tp) - 10 <= M(r[0]) and (r[3] in ("PALAT?", "PALAT") or r[2] == new)), None)
            if w: wl.append(max(0, M(w[0]) - M(tp))); wp.append(abs(w[1] - p) if M(w[0]) >= M(tp) else 0)
            else: never += 1
        elif ln == new and any(r[3] == "PALAT?" for r in rows if M(tp) - 10 <= M(r[0]) <= M(tp)): held_p += 1
    ch = sum(1 for a, b in zip(rows, rows[1:]) if a[3] != b[3])
    return dict(ep=ep, fa=fa, wl=wl, wp=wp, never=never, held_p=held_p, ch=ch)
T = {"OLD": collections.defaultdict(list), "NEW": collections.defaultdict(list)}
for day in DAYS:
    d = jarvis.build(day, "NIFTY", None, fill=True)
    new_act = d["reads"]["action"]
    ms = d["mstate"]; d["mstate"] = []; old_act = jarvis.action_words(d); d["mstate"] = ms
    for lab, act in (("OLD", old_act), ("NEW", new_act)):
        d["reads"]["action"] = act
        s = score(d, lambda: jarvis.calls(d))
        for k, v in s.items(): T[lab][k] += (v if isinstance(v, list) else [v])
        print(day, lab, f"PALAT? {s['ep']} (false {s['fa']}) · word lag at real turns {s['wl']} · PALAT? at held pullback lows {s['held_p']} · changes {s['ch']}")
for lab in ("OLD", "NEW"):
    t = T[lab]
    print(lab, f"TOTAL PALAT? {sum(t['ep'])} (false {sum(t['fa'])}) · real turns warned {len(t['wl'])} (never {sum(t['never'])}), word lag median "
          f"{statistics.median(t['wl'])} min / {round(statistics.median(t['wp']))} pts · PALAT? at held pullback lows {sum(t['held_p'])} · changes {sum(t['ch'])}")
