"""Binned volume profile (A547 / spec 2026-12-01 A2). prints.profile takes the single busiest raw price as the POC, so one
fat print decides it; this bins first. Display only."""
import functools


def profile(levels, bin_pts=10):
    bins = {}
    for p, v in levels:
        if v:
            k = (p // bin_pts) * bin_pts
            bins[k] = bins.get(k, 0) + v
    if not bins:
        return None
    ks, tot = sorted(bins), sum(bins.values())
    i = max(range(len(ks)), key=lambda j: bins[ks[j]])
    lo = hi = i
    acc = bins[ks[i]]
    while acc < 0.7 * tot and (lo > 0 or hi < len(ks) - 1):
        up = bins[ks[hi + 1]] if hi < len(ks) - 1 else -1
        dn = bins[ks[lo - 1]] if lo > 0 else -1
        if up >= dn:                                   # ties go up, as prints.profile
            hi += 1
            acc += up
        else:
            lo -= 1
            acc += dn
    return {"poc": float(ks[i]), "val": float(ks[lo]), "vah": float(ks[hi] + bin_pts), "total": tot}


def where(px, va):
    if not va or px is None:
        return None
    return "below" if px < va["val"] else "above" if px > va["vah"] else "inside"


@functools.lru_cache(maxsize=4)
def of_day(day, idx="NIFTY"):
    """That day's value area from Dext's futures footprint, read-only -> (va, None) | (None, why). The contract is the one
    our own record traded that day (ruler.dext_tag); dext_log.read_candles keeps the last row per t."""
    import dext_log
    import ruler
    tag = ruler.dext_tag(day, idx)
    rows = dext_log.read_candles(tag, day) if tag else []
    if not rows:
        return None, f"no Dext rows for {day}"
    va = profile((lv["price"], lv.get("total_volume")) for r in rows for lv in r.get("levels") or ()
                 if lv.get("price") is not None)
    return (va, None) if va else (None, f"no Dext volume by price for {day}")
