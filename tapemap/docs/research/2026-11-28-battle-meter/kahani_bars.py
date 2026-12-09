import json, sys
def M(t): return int(t[:2])*60+int(t[3:5])
def HM(m): return f"{m//60:02d}:{m%60:02d}"
def bars(idx):
    f = json.load(open(f"fr_{idx}.json"))
    mins, fo, fhi, flo, fut, vw, sd, spot = (f[k] for k in ("mins","fo","fhi","flo","fut","vwap","sd","spot"))
    nulls = sum(1 for i in range(len(mins)) if None in (fo[i], fhi[i], flo[i], fut[i]))
    out, cur = [], None
    for i, t in enumerate(mins):
        if None in (fo[i], fhi[i], flo[i], fut[i]): continue
        b = 555 + (M(t) - 555)//3*3
        if cur is None or cur["t"] != HM(b):
            cur = {"t": HM(b), "o": fo[i], "h": fhi[i], "l": flo[i]}; out.append(cur)
        cur["h"] = max(cur["h"], fhi[i]); cur["l"] = min(cur["l"], flo[i]); cur["c"] = fut[i]
        if vw[i] is not None:
            s = sd[i] or 0
            cur.update(vw=round(vw[i],1), u2=round(vw[i]+2*s,1), u3=round(vw[i]+3*s,1), d2=round(vw[i]-2*s,1), d3=round(vw[i]-3*s,1))
    return f, out, nulls
for idx in ("NIFTY","SENSEX","BANKNIFTY"):
    f, b, nulls = bars(idx)
    json.dump(b, open(f"bars_{idx}.json","w"))
    mins, spot = f["mins"], f["spot"]
    f15 = [x for x in b if x["t"] < "09:30"]
    am = [x for x in b if x["t"] < "11:30"]; low1 = min(am, key=lambda x: x["l"])
    mid = [x for x in b if "11:30" <= x["t"] < "12:30"]; low2 = min(mid, key=lambda x: x["l"])
    rec = next((x for x in b if x["t"] > low2["t"] and x["c"] > x["vw"]), None)
    sp = [(t, s) for t, s in zip(mins, spot) if s is not None]
    s1 = min((s, t) for t, s in sp if t < "11:30"); s2 = min((s, t) for t, s in sp if "11:30" <= t < "12:30")
    after = [x for x in b if x["t"] > "13:20"]
    print(idx, "bars", len(b), "nulls", nulls, "first", b[0], "last", b[-1]["t"], b[-1]["c"], "vw", b[-1].get("vw"))
    print("  f15 hi/lo", max(x["h"] for x in f15), min(x["l"] for x in f15), "day hi/lo", max(x["h"] for x in b), min(x["l"] for x in b))
    print("  fut low1", low1["t"], low1["l"], "low2", low2["t"], low2["l"], "LL" if low2["l"] < low1["l"] else "HL", "| spot low1", s1, "low2", s2, "LL" if s2[0] < s1[0] else "HL", "| first close>VWAP after low2", rec and (rec["t"], rec["c"], rec["vw"]))
    if after:
        hi = max(after, key=lambda x: x["h"]); lo = min(after, key=lambda x: x["l"])
        under = next((x for x in after if x["c"] < x["vw"]), None)
        print("  after 13:20: hi", hi["t"], hi["h"], "lo", lo["t"], lo["l"], "first 3m close<VWAP", under and (under["t"], under["c"], under["vw"]))
