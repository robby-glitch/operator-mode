"""chainx.py -- per-minute extras from the RAW chain record that the demo's cache does not hold (read-only on tapemap/data).

For every recorded (idx, day): the minute's LAST spot (for realised vol) and, at the minute's FIRST snapshot, the
cumulative traded volume per strike (for capacity: lots traded per minute at the strike we would fill).
Writes only algo-lab/quant/cache/chainx_<IDX>_<day>.json; a finished day is skipped on rerun (restart-safe).

    python chainx.py            all NIFTY + SENSEX chain days (20 Aug -> 30 Oct)
"""
import glob
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHAIN = os.path.join(os.path.dirname(os.path.dirname(HERE)), "tapemap", "data", "chain")
CACHE = os.path.join(HERE, "cache")
os.makedirs(CACHE, exist_ok=True)


def extract(path, idx, day):
    out_p = os.path.join(CACHE, f"chainx_{idx}_{day}.json")
    if os.path.exists(out_p):
        return "cached"
    spot, vol = read(path)
    tmp = out_p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"idx": idx, "day": day, "spot": spot, "vol": vol}, f, separators=(",", ":"))
    os.replace(tmp, out_p)
    return f"{len(spot)} min"


def read(path, upto=None):
    """(spot, vol) per minute from one raw chain file, minutes before `upto` "HH:MM" only. Writes nothing: the live loop
    reads today with it (a partial day must never become the cache extract() skips to)."""
    spot, vol = {}, {}
    op = gzip.open if path.endswith(".gz") else open
    with op(path, "rt", encoding="utf-8") as f:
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
            spot[m] = r["spot"]                       # last snapshot of the minute wins
            if m not in vol:                          # first snapshot of the minute
                vol[m] = {int(s["k"]): [(s.get("ce") or {}).get("vol"), (s.get("pe") or {}).get("vol")]
                          for s in r.get("strikes") or ()}
    return spot, vol


if __name__ == "__main__":
    for idx in ("NIFTY", "SENSEX"):
        for p in sorted(glob.glob(os.path.join(CHAIN, f"chain_{idx}_*.jsonl*"))):
            day = os.path.basename(p).split("_")[2][:10]
            print(idx, day, extract(p, idx, day), flush=True)
    sys.exit(0)
