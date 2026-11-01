"""teardown.py -- every number in REVIEW.md and the head-to-head in RESULTS.md, from the caches (read-only). Shadow only.

    python teardown.py        -> out/teardown.json + out/teardown.txt (printed)
"""
import json
import math
import os
import random
import statistics as st
import sys
from collections import Counter, defaultdict

import replay2 as Q

D = Q.D
OUT = Q.OUT
rnd = random.Random(11)
res = {}
Q.rv_tables()


def demo_rows(expr, setups="A,B,C", filters="none"):
    rows = []
    for idx in ("NIFTY", "SENSEX"):
        for day in Q.DAYS:
            o = D.load(idx, day)
            r, _ = D.run_day(o, dict(D.P, expr=expr, filters=filters, setups=setups), "q")
            rows += r
    for r in rows:
        r["fold"] = next(k + 1 for k, f in enumerate(Q.FOLDS) if r["day"] in f)
        r["rs_per_lot"] = r["prem_pts"] * (65 if r["idx"] == "NIFTY" else 20)
    return rows


def tstat(xs):
    return round(st.mean(xs) / (st.stdev(xs) / math.sqrt(len(xs))), 2) if len(xs) > 2 and st.stdev(xs) else None


sell, buy = demo_rows("sell_itm"), demo_rows("buy")
cache = {}


def obj(idx, day):
    if (idx, day) not in cache:
        cache[(idx, day)] = D.load(idx, day)
    return cache[(idx, day)]


# ---- 1. units: premium points pooled across indices ---------------------------------------------------------------------
u = {}
for idx in ("NIFTY", "SENSEX"):
    rs = [r for r in sell if r["idx"] == idx]
    u[idx] = {"n": len(rs), "mean_abs_prem": round(st.mean(abs(r["prem_pts"]) for r in rs), 1), "sum_prem": round(sum(r["prem_pts"] for r in rs), 1),
              "sum_R": round(sum(r["R"] for r in rs), 2), "rs_per_lot": round(sum(r["rs_per_lot"] for r in rs))}
u["sensex_over_nifty_abs"] = round(u["SENSEX"]["mean_abs_prem"] / u["NIFTY"]["mean_abs_prem"], 2)
res["units"] = u

# ---- 2. sizing: the 2-5 lot clamp ----------------------------------------------------------------------------------------
risk_rs = [r["r_prem"] * (65 if r["idx"] == "NIFTY" else 20) * r["lots"] for r in sell]
res["sizing"] = {"lots": dict(Counter(r["lots"] for r in sell)), "n": len(sell),
                 "declared_risk_rs_min": round(min(risk_rs)), "median": round(st.median(risk_rs)), "max": round(max(risk_rs)),
                 "worst_trade_rs": round(min(r["rs"] for r in sell)), "best_trade_rs": round(max(r["rs"] for r in sell)),
                 "rs_as_run": round(sum(r["rs"] for r in sell)), "rs_at_declared_R": round(sum(r["R"] for r in sell) * 20000)}

# ---- 3. the stop and the risk model: realised R on stops; delta x 1.25 vs Black-76 repricing ------------------------------
def entry_ctx(r):
    o = obj(r["idx"], r["day"])
    i = o["mins"].index(r["entry_t"])
    j, q = Q.snap_at(o, i + 1, 3)
    p = o["per"][i]
    F, K = Q.forward(q, p["spot"], o["step"])
    T = Q.T_of(o["day"], o["expiry"], o["mins"][j])
    return o, i, j, q, p, F, K, T


stops, ratio_model = [], []
for r in sell:
    o, i, j, q, p, F, K, T = entry_ctx(r)
    legs = [(r["strike"], r["opt"], -1 if r["side"] == "SELL" else 1)]
    px = [r["entry_px"]]
    bs_loss, _ = Q.plan_risk(legs, px, F, p["fc"], r["stop_fut"], T, q, r["side"] == "SELL")
    ratio_model.append(bs_loss / r["r_prem"])
    r["_bs_loss"] = bs_loss
    if r["exit_why"].startswith("STOP"):
        stops.append(r["R"])
res["stop"] = {"stop_exits": len(stops), "R_on_stops": sorted(stops), "mean_R_on_stops": round(st.mean(stops), 2) if stops else None,
               "bs_loss_over_demo_rprem_median": round(st.median(ratio_model), 2), "min": round(min(ratio_model), 2), "max": round(max(ratio_model), 2),
               "R_worst": round(min(r["R"] for r in sell), 2)}

# ---- 4. greeks at entry and what decided buy vs sell -------------------------------------------------------------------
pair = {(r["idx"], r["day"], r["entry_t"]): r for r in buy}
gk_rows, diff_by_bucket = [], defaultdict(list)
for r in sell:
    b = pair.get((r["idx"], r["day"], r["entry_t"]))
    o, i, j, q, p, F, K, T = entry_ctx(r)
    iv = Q.atm_iv(q, F, K, T)
    s_leg = None
    ba = Q.bidask(q, r["strike"], r["opt"])
    if ba:
        s_leg = Q.iv_of(0.5 * (ba[0] + ba[1]), F, r["strike"], T, r["opt"])
    g = Q.greeks(F, r["strike"], T, s_leg, r["opt"]) if s_leg else None
    held = max(1, r["held_min"])
    m_impl = F * iv * math.sqrt(held / Q.YEAR_MIN) * math.sqrt(2 / math.pi) if iv else None
    ratio = abs(r["fut_pts"]) / m_impl if (m_impl and r["fut_pts"] is not None) else None
    lot = o["lot"]
    row = {"idx": r["idx"], "day": r["day"], "setup": r["setup"], "dte": r["dte"], "iv_atm": round(iv, 4) if iv else None,
           "short_delta": round(-g["delta"], 3) if g else None, "short_gamma_rs_per_1pct": round(-g["gamma"] * (0.01 * F) ** 2 / 2 * lot * r["lots"]) if g else None,
           "short_theta_rs_day": round(-g["theta"] * lot * r["lots"]) if g else None, "short_vega_rs_volpt": round(-g["vega"] * lot * r["lots"]) if g else None,
           "move_ratio": round(ratio, 2) if ratio else None, "sell_R": r["R"], "buy_R": b["R"] if b else None,
           "sell_rs_lot": round(r["rs_per_lot"]), "buy_rs_lot": round(b["rs_per_lot"]) if b else None}
    gk_rows.append(row)
    if ratio is not None and b:
        k = "<0.7" if ratio < 0.7 else ("0.7-1.3" if ratio <= 1.3 else ">1.3")
        diff_by_bucket[k].append(b["rs_per_lot"] - r["rs_per_lot"])
res["greeks_rows"] = gk_rows
res["buy_minus_sell_by_move_ratio"] = {k: {"n": len(v), "sum_rs_lot": round(sum(v)), "buy_better": sum(1 for x in v if x > 0)} for k, v in sorted(diff_by_bucket.items())}
res["dte0_short_gamma"] = [x for x in gk_rows if x["dte"] == 0]

# ---- 5. IV vs RV and the straddle null (sell ATM straddle 10:00 -> 15:00, 0 DTE 14:30) ----------------------------------
vrp, strad = [], []
a_days = {(r["idx"], r["day"]) for r in sell if r["setup"] == "A"}
for idx in ("NIFTY", "SENSEX"):
    for day in Q.DAYS:
        o = obj(idx, day)
        if "10:00" not in o["mins"]:
            continue
        i = o["mins"].index("10:00")
        _, q = Q.snap_at(o, i, 0)
        p = o["per"][i]
        F, K = Q.forward(q, p["spot"], o["step"]) if q else (None, None)
        if F is None:
            continue
        T = Q.T_of(day, o["expiry"], "10:00")
        iv = Q.atm_iv(q, F, K, T)
        rvp = Q.rv_prior(idx, day)
        end = "14:30" if o["dte"] == 0 else "15:00"
        if end not in o["mins"]:
            continue
        e = o["mins"].index(end)
        sp = [x["spot"] for x in o["per"][i:e + 1] if x.get("spot")][::5]
        rv_fwd = math.sqrt(sum(math.log(b / a) ** 2 for a, b in zip(sp, sp[1:])) / max(1, len(sp) - 1) * Q.YEAR_MIN / 5) if len(sp) > 6 else None
        vrp.append({"idx": idx, "day": day, "iv": round(iv, 4) if iv else None, "rv_prior": round(rvp, 4) if rvp else None, "rv_next": round(rv_fwd, 4) if rv_fwd else None})
        jq, q1 = Q.snap_at(o, i + 1, 3)
        je, q2 = Q.snap_at(o, e + 1, 3)
        legs = [(K, "CE", -1), (K, "PE", -1)]
        p1 = Q.price_legs(q1, legs, True) if q1 else None
        p2 = Q.price_legs(q2, legs, False) if q2 else None
        if p1 and p2:
            pts = Q.net(legs, p2) - Q.net(legs, p1)
            strad.append({"idx": idx, "day": day, "gear": "TREND" if (idx, day) in a_days else "ROTATION", "pts": round(pts, 1), "rs_lot": round(pts * o["lot"])})
ok = [x for x in vrp if x["iv"] and x["rv_next"]]
res["vrp"] = {"n": len(ok), "mean_iv": round(st.mean(x["iv"] for x in ok), 4), "mean_rv_next": round(st.mean(x["rv_next"] for x in ok), 4),
              "iv_above_rv_next": sum(1 for x in ok if x["iv"] > x["rv_next"]),
              "mean_rv_prior": round(st.mean(x["rv_prior"] for x in ok if x["rv_prior"]), 4)}
res["straddle_null"] = {g: {"n": len(v), "sum_rs_lot": sum(x["rs_lot"] for x in v), "W": sum(1 for x in v if x["pts"] > 0),
                            "wo_best": sum(x["rs_lot"] for x in v) - max(x["rs_lot"] for x in v)}
                        for g, v in (("ALL", strad), ("TREND", [x for x in strad if x["gear"] == "TREND"]), ("ROTATION", [x for x in strad if x["gear"] == "ROTATION"]))}

# ---- 6. one market, two indices ----------------------------------------------------------------------------------------
byday = defaultdict(dict)
for r in sell:
    byday[r["day"]].setdefault(r["idx"], []).append(r)
both = [d for d, v in byday.items() if len(v) == 2]
same_dir = sum(1 for d in both if any(a["dir"] == b["dir"] and a["setup"] == b["setup"] for a in byday[d]["NIFTY"] for b in byday[d]["SENSEX"]))
xs = [sum(r["R"] for r in byday[d]["NIFTY"]) for d in both]
ys = [sum(r["R"] for r in byday[d]["SENSEX"]) for d in both]
rets = []
for day in Q.DAYS:
    a, b = obj("NIFTY", day), obj("SENSEX", day)
    sa = {p["t"]: p["spot"] for p in a["per"] if p.get("spot")}
    sb = {p["t"]: p["spot"] for p in b["per"] if p.get("spot")}
    ms = sorted(set(sa) & set(sb))[::5]
    rets += [(math.log(sa[y] / sa[x]), math.log(sb[y] / sb[x])) for x, y in zip(ms, ms[1:])]
res["correlation"] = {"days_both_traded": len(both), "same_setup_same_dir_days": same_dir,
                      "daily_R_corr": round(st.correlation(xs, ys), 2) if len(xs) > 2 else None,
                      "spot_5min_return_corr": round(st.correlation([a for a, b in rets], [b for a, b in rets]), 3), "n_returns": len(rets)}

# ---- 7. the regime ---------------------------------------------------------------------------------------------------
reg = {}
for idx in ("NIFTY", "SENSEX"):
    oc = []
    for day in Q.DAYS:
        o = obj(idx, day)
        sp = [p["spot"] for p in o["per"] if p.get("spot")]
        if len(sp) > 200:
            oc.append(sp[-1] - sp[0])
    f, l = obj(idx, Q.DAYS[0])["per"][0]["spot"], [p["spot"] for p in obj(idx, Q.DAYS[-1])["per"] if p.get("spot")][-1]
    reg[idx] = {"first": f, "last": l, "change_pct": round((l / f - 1) * 100, 2), "full_days": len(oc), "down_days": sum(1 for x in oc if x < 0)}
reg["demo_by_dir"] = {d: {"n": len(v), "R": round(sum(r["R"] for r in v), 2)} for d, v in (("▼ short call", [r for r in sell if r["dir"] == "▼"]), ("▲ short put", [r for r in sell if r["dir"] == "▲"]))}
res["regime"] = reg

# ---- 8. nulls ----------------------------------------------------------------------------------------------------------
def null_short(side):
    out = []
    for idx in ("NIFTY", "SENSEX"):
        for day in Q.DAYS:
            o = obj(idx, day)
            if "09:30" not in o["mins"]:
                continue
            i = o["mins"].index("09:30")
            p = o["per"][i]
            atm = int(round(p["spot"] / o["step"]) * o["step"])
            k = atm - o["step"] if side == "CE" else atm + o["step"]
            end = "14:29" if o["dte"] == 0 else "14:59"
            e = o["mins"].index(end) if end in o["mins"] else len(o["mins"]) - 2
            _, q1 = Q.snap_at(o, i + 1, 3)
            _, q2 = Q.snap_at(o, e + 1, 3)
            p1 = Q.price_legs(q1, [(k, side, -1)], True) if q1 else None
            p2 = Q.price_legs(q2, [(k, side, -1)], False) if q2 else None
            if p1 and p2:
                out.append(round((p1[0] - p2[0]) * o["lot"]))
    return {"n": len(out), "sum_rs_lot": sum(out), "W": sum(1 for x in out if x > 0)}


res["null_short_call_daily"] = null_short("CE")
res["null_short_put_daily"] = null_short("PE")
obs = sum(r["fut_pts"] for r in sell if r["fut_pts"] is not None)
mags = [abs(r["fut_pts"]) for r in sell if r["fut_pts"] is not None]
perm = [sum(m if rnd.random() < 0.5 else -m for m in mags) for _ in range(20000)]
res["signflip_fut_pts"] = {"observed": round(obs), "p_null_ge_obs": round(sum(1 for x in perm if x >= obs) / len(perm), 4), "n": len(mags)}
for s in ("A", "B", "C"):
    ms_ = [r["fut_pts"] for r in sell if r["setup"] == s and r["fut_pts"] is not None]
    pm = [sum(abs(m) if rnd.random() < 0.5 else -abs(m) for m in ms_) for _ in range(20000)]
    res["signflip_" + s] = {"observed": round(sum(ms_)), "n": len(ms_), "p": round(sum(1 for x in pm if x >= sum(ms_)) / len(pm), 4)}

# ---- 9. fills, spread, delay, capacity ---------------------------------------------------------------------------------
spr = defaultdict(lambda: [0.0, 0.0])
late = 0
caps = []
for r in sell:
    spr[r["idx"]][0] += r["entry_spread"] + r["exit_spread"]
    spr[r["idx"]][1] += r["prem_pts"]
    if Q.hm2m(r["entry_fill_ts"][:5]) - Q.hm2m(r["entry_t"]) > 1:
        late += 1
    o = obj(r["idx"], r["day"])
    c = Q.cap_lots(r["idx"], r["day"], r["entry_fill_ts"][:5], [(r["strike"], r["opt"], -1)], o["lot"])
    if c is not None:
        caps.append((r["idx"], c, round(c * r["_bs_loss"] * o["lot"])))
res["fills"] = {idx: {"spread_paid_pts": round(v[0], 1), "net_prem_pts": round(v[1], 1), "spread_share_of_gross": round(v[0] / (v[1] + v[0]), 3)} for idx, v in spr.items()}
res["fills"]["entries_filled_late_gt1min"] = late
for idx in ("NIFTY", "SENSEX"):
    cs = [c for i_, c, _ in caps if i_ == idx]
    rk = [x for i_, _, x in caps if i_ == idx]
    res["capacity_" + idx] = {"n": len(cs), "lots_at_10pct_min": min(cs), "median": st.median(cs), "risk_rs_at_cap_median": round(st.median(rk))} if cs else None

# ---- 10. multiple testing ----------------------------------------------------------------------------------------------
house = {"tune_A grid (3 exits x 3 expr x 2 close)": 18, "tune_A filters": 8, "tune_B grid": 18, "tune_B filters": 8, "tune_C (stop x gate)": 4,
         "v0 0.35 stop + B v0": 2, "frozen run": 1, "post-hoc hold-out alternatives (RESULTS §4 + setups A)": 7,
         "corrected unit, frozen filter": 1, "corrected + no filter": 1, "buy vs sell_itm q runs": 2}
mine = {"v2 core": 1, "v2 ablations F1 F2 F3 R DEDUP CAP": 6, "nulls (2 daily shorts, straddle, sign-flip x4, first-hour naive)": 8}
Nh, Nm = sum(house.values()), sum(mine.values())
xs_s = [r["R"] for r in sell]
by_day_s = defaultdict(float)
for r in sell:
    by_day_s[r["day"]] += r["R"]
res["multiple_testing"] = {"house_variants": house, "house_N": Nh, "mine": mine, "total_N": Nh + Nm,
                           "deflated_t_bar_house": round(math.sqrt(2 * math.log(Nh)), 2), "deflated_t_bar_total": round(math.sqrt(2 * math.log(Nh + Nm)), 2),
                           "demo_corrected_t_trade": tstat(xs_s), "demo_corrected_t_day": tstat([by_day_s.get(d, 0.0) for d in Q.DAYS]),
                           "demo_corrected_R_sd": round(st.stdev(xs_s), 2), "demo_boot": Q.boot_days(sell)}

# ---- 11. the kill clock ------------------------------------------------------------------------------------------------
a_rate = {idx: sum(1 for r in sell if r["setup"] == "A" and r["idx"] == idx) / 25 for idx in ("NIFTY", "SENSEX")}
res["kill_clock"] = {idx: {"A_per_day": round(v, 2), "days_to_n20": round(20 / v) if v else None} for idx, v in a_rate.items()}

# ---- 12. head-to-head per fold (same 25 days) --------------------------------------------------------------------------
v2 = [json.loads(x) for x in open(os.path.join(OUT, "v2_core_trades.jsonl"), encoding="utf-8")]


def fold_line(rows, rs_key):
    out = {}
    for k in range(1, 6):
        rs = [r for r in rows if r["fold"] == k]
        out[f"F{k}"] = {"n": len(rs), "R": round(sum(r["R"] for r in rs), 2), "rs_lot": round(sum(r["rs_per_lot"] for r in rs)),
                        "rs_budget": round(sum(r[rs_key] for r in rs)) if rs_key else round(sum(r["R"] for r in rs) * 20000)}
    out["ALL"] = {"n": len(rows), "R": round(sum(r["R"] for r in rows), 2), "rs_lot": round(sum(r["rs_per_lot"] for r in rows)),
                  "rs_budget": round(sum(r[rs_key] for r in rows)) if rs_key else round(sum(r["R"] for r in rows) * 20000),
                  "boot": Q.boot_days(rows), "t_trade": tstat([r["R"] for r in rows])}
    return out


res["h2h"] = {"demo_sell_itm": fold_line(sell, None), "demo_buy_atm": fold_line(buy, None), "v2_core": fold_line(v2, "rs")}
abl = {}
for a in ("F1", "F2", "F3", "R", "DEDUP", "CAP"):
    rows, sk, rh = Q.run_all(abl=frozenset([a]))
    abl[a] = {"n": len(rows), "R": round(sum(r["R"] for r in rows), 2), "rs_lot": round(sum(r["rs_per_lot"] for r in rows)),
              "rs": round(sum(r["rs"] for r in rows)), "boot": Q.boot_days(rows),
              "A_buy": sum(1 for r in rows if r["setup"] == "A" and r["side"] == "BUY"), "B_buy": sum(1 for r in rows if r["setup"] == "B" and r["side"] == "BUY")}
    Q.write_rows(rows, sk, "abl_" + a)
res["ablations"] = abl
res["v2_cells"] = {}
for name, f in (("setup·side", lambda r: f"{r['setup']}·{r['side']}"), ("idx", lambda r: r["idx"]), ("dte", lambda r: "0" if r["dte"] == 0 else ("1-2" if r["tdte"] <= 2 else "3+")),
                ("exit", lambda r: r["exit_why"].split(" (")[0])):
    g = defaultdict(list)
    for r in v2:
        g[f(r)].append(r)
    res["v2_cells"][name] = {k: dict(Q.cell(v), rs_lot=round(sum(x["rs_per_lot"] for x in v))) for k, v in sorted(g.items())}

with open(os.path.join(OUT, "teardown.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1, default=str)
for k, v in res.items():
    if k in ("greeks_rows",):
        continue
    print(f"\n## {k}\n{json.dumps(v, ensure_ascii=False, default=str)[:1800]}")
