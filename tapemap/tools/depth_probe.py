"""How deep is the NIFTY futures book, really? A one-off probe -- run it in market hours.

WHY. TapeMap's socket subscribes Upstox `full`: 5 prices a side (data/book/). Two deeper feeds exist:
  - Upstox `full_d30` (Plus): 30 a side, no order counts. On 24 Aug, AFTER CLOSE, it sent 5, not 30,
    with no error -- never counted in market hours (memory upstox-api-facts).
  - Dhan 200-level depth: 200 a side WITH the number of orders at each price. One instrument per
    connection, NSE only. Needs Dhan's Data API plan (lapsed 5 Aug) and a token less than a day old.
Her liquidity-hunt read (stops as liquidity, walls pulled before a sweep) only gains from deeper depth
if the depth is real. This counts it: levels seen, points the book covers, order counts present. All [M].

SAFE WITH THE SERVER LIVE. Opens its OWN connection per feed (Upstox allows 2, 5 on Plus; TapeMap holds
1), reads --secs, closes. Writes one small sample file, data/probe/depth_<day>.json (first and last frame
per feed, the fixture for any later build). No order path. Tokens are never printed -- which is why the
Dhan socket is opened here: the SDK's FullDepth.connect() prints its URL, token included.

NSE's contract number is the same on both brokers (Upstox NSE_FO|61471 = Dext NSE-61471), so one lookup
(upstox_instruments.fut_key) names the future for both.

    python tools/depth_probe.py                       # both feeds, 60 s
    python tools/depth_probe.py --secs 120 --only upstox
    python tools/depth_probe.py --selftest
"""

import argparse
import asyncio
import base64
import datetime
import glob
import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # tapemap/
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.chdir(HERE)                     # the token files are read relative to tapemap/


def norm(bids, asks):
    """One frame -> best-first sides; empty levels dropped. Rows are (price, qty[, orders])."""
    return {"bids": sorted((r for r in bids if r[1]), key=lambda r: -r[0]),
            "asks": sorted((r for r in asks if r[1]), key=lambda r: r[0])}


def upstox_sides(feed):
    q = ((((feed.get("fullFeed") or {}).get("marketFF") or {}).get("marketLevel") or {})
         .get("bidAskQuote") or [])
    return norm([(x.get("bidP"), x.get("bidQ")) for x in q], [(x.get("askP"), x.get("askQ")) for x in q])


def summarize(frames):
    """[M] over the frames seen. None when nothing came -- never a zero."""
    frames = [f for f in frames if f["bids"] or f["asks"]]
    if not frames:
        return None
    nb, na = [len(f["bids"]) for f in frames], [len(f["asks"]) for f in frames]
    span = [f["asks"][-1][0] - f["bids"][-1][0] for f in frames if f["bids"] and f["asks"]]
    rows = [r for f in frames for r in f["bids"] + f["asks"]]
    return {"frames": len(frames),
            "bid_levels": [min(nb), int(statistics.median(nb)), max(nb)],
            "ask_levels": [min(na), int(statistics.median(na)), max(na)],
            "covers_pts": round(statistics.median(span), 2) if span else None,
            "orders": any(len(r) > 2 and r[2] for r in rows)}


def tapemap_now():
    """Today's baseline: the last frame of the newest NIFTY book file TapeMap wrote."""
    files = sorted(glob.glob(os.path.join("data", "book", "book_NIFTY_*.jsonl")))
    if not files:
        return None, None
    with open(files[-1], encoding="utf-8") as f:
        last = json.loads(f.readlines()[-1])
    return summarize([norm([tuple(r) for r in last["b"]], [tuple(r) for r in last["a"]])]), files[-1][-16:-6]


# The proto's RequestMode enum: the mode Upstox says it SERVED. 8 Nov after close: full -> 1, full_d30 -> 3,
# both with 5 levels -- so the account is entitled to d30 and the 5 is the closed-market snapshot, not a downgrade.
SERVED = {0: "ltpc", 1: "full_d5", 2: "option_greeks", 3: "full_d30"}


def run_upstox(key, secs):
    import upstox_feed
    got, modes = [], set()
    feed = upstox_feed.UpstoxFeed([key], mode="full_d30")

    def hook(k, f, cts):
        modes.add(SERVED.get(f.get("requestMode"), f.get("requestMode")))
        got.append(upstox_sides(f))
    feed.on_frame = hook
    feed.start()
    time.sleep(secs)
    feed.stop()
    feed.join(timeout=10)
    return got, feed.status().get("error") or ("served " + "+".join(map(str, sorted(modes, key=str))) if modes else None)


def dhan_token():
    """(token, client_id, None) when usable, else (None, None, why). Reads only the JWT's expiry."""
    try:
        import dhan_fetch
        tok, cid = open(".dhan_token", encoding="utf-8").read().strip(), dhan_fetch._client_id()
        p = tok.split(".")[1]
        exp = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))["exp"]
    except Exception as e:                                       # noqa: BLE001
        return None, None, f"no usable Dhan token ({type(e).__name__})"
    if exp < time.time():
        day = datetime.datetime.fromtimestamp(exp).strftime("%d %b")
        return None, None, (f"token expired {day}: make a new one at web.dhan.co -> My Profile -> "
                            "DhanHQ Trading APIs, paste it into tapemap/.dhan_token")
    return tok, cid, None


def dhan_parser():
    """The SDK's own 200-level packet parser, without __init__ (which builds an event loop)."""
    from dhanhq import FullDepth
    p = FullDepth.__new__(FullDepth)
    p.depth_level = 200
    return p


async def _dhan(sec_id, secs, tok, cid):
    import websockets
    from dhanhq import FullDepth
    parser, got, side = dhan_parser(), [], {}
    url = f"{FullDepth.depth_200_feed_wss}?token={tok}&clientId={cid}&authType=2"
    async with websockets.connect(url, max_size=None) as ws:
        await ws.send(json.dumps({"RequestCode": 23, "ExchangeSegment": "NSE_FNO", "SecurityId": str(sec_id)}))
        end = time.monotonic() + secs
        while time.monotonic() < end:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=end - time.monotonic())
            except asyncio.TimeoutError:
                break
            while isinstance(raw, bytes) and raw:
                u = parser.process_data(raw)                    # prints Dhan's reason on a 805-809 disconnect
                if not u:
                    break
                raw = u.pop("remaining_data", None)
                side[u["type"]] = [(d["price"], d["quantity"], d["orders"]) for d in u["depth"]]
                if len(side) == 2:
                    got.append(norm(side["Bid"], side["Ask"]))
    return got


def run_dhan(sec_id, secs):
    tok, cid, why = dhan_token()
    if why:
        return [], why
    try:
        return asyncio.run(_dhan(sec_id, secs, tok, cid)), None
    except Exception as e:                                       # noqa: BLE001
        return [], f"{type(e).__name__}: {str(e)[:120]}"


def in_session(now):
    hm = now.hour * 100 + now.minute
    return now.weekday() < 5 and 915 <= hm < 1530


def lv(x):
    return "/".join(map(str, x))


def row(name, s, note=""):
    if s is None:
        return f"{name:<17} {'—':>6}   {note or 'nothing came'}"
    pts = "—" if s["covers_pts"] is None else f"{s['covers_pts']:,.1f} pts"
    return (f"{name:<17} {s['frames']:>6}   {lv(s['bid_levels']):<11} {lv(s['ask_levels']):<11} "
            f"{pts:>11}   {'YES' if s['orders'] else 'no':<6} {note}")


def main(secs, only):
    import upstox_instruments
    key = upstox_instruments.fut_key("NIFTY")
    sec_id = key.split("|")[1]
    now = datetime.datetime.now()
    print(f"NIFTY FUT {key} · {secs}s · {now:%a %d %b %H:%M}")
    if not in_session(now):
        print("MARKET CLOSED: a feed may send a stale or cut-down snapshot (24 Aug: 5 levels, not 30). "
              "Only a market-hours count settles it.")
    out = {"at": now.isoformat(timespec="seconds"), "key": key, "secs": secs}
    lines = []
    base, base_day = tapemap_now()
    lines.append(row("TapeMap full", base, f"last frame of {base_day}" if base_day else ""))
    for name, fn, arg in (("Upstox full_d30", run_upstox, key), ("Dhan 200", run_dhan, sec_id)):
        if only and only not in name.lower():
            continue
        frames, note = fn(arg, secs)                             # note: an error, or Upstox's served mode
        s = summarize(frames)
        lines.append(row(name, s, note or ""))
        out[name] = {"summary": s, "note": note, "first": frames[0] if frames else None,
                     "last": frames[-1] if frames else None}
    print(f"{'feed':<17} {'frames':>6}   {'bid min/med/max':<11} {'ask':<11} {'book covers':>11}   orders")
    print("\n".join(lines))
    os.makedirs(os.path.join("data", "probe"), exist_ok=True)
    path = os.path.join("data", "probe", f"depth_{now:%Y-%m-%d}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"sample frames -> {path}")


def selftest():
    import struct
    up = {"fullFeed": {"marketFF": {"marketLevel": {"bidAskQuote": [
        {"bidP": 100.0, "bidQ": 65, "askP": 100.5, "askQ": 130},
        {"bidP": 99.5, "bidQ": 0, "askP": 101.0, "askQ": 65},          # empty bid level dropped
        {"bidP": 99.0, "bidQ": 195, "askP": 102.0, "askQ": 65}]}}}}
    f = upstox_sides(up)
    assert [r[0] for r in f["bids"]] == [100.0, 99.0] and len(f["asks"]) == 3, f
    s = summarize([f, {"bids": [], "asks": []}])
    assert s == {"frames": 1, "bid_levels": [2, 2, 2], "ask_levels": [3, 3, 3],
                 "covers_pts": 3.0, "orders": False}, s
    assert summarize([]) is None
    # The SDK parser on a hand-packed 200-level bid packet: header <hBBiI, rows <dII (price, qty, orders).
    rows = [(24650.0, 650, 4), (24649.5, 130, 1)]
    body = b"".join(struct.pack("<dII", *r) for r in rows)
    pkt = struct.pack("<hBBiI", 12 + len(body), 41, 2, 61471, len(rows)) + body
    u = dhan_parser().process_data(pkt)
    assert u["type"] == "Bid" and u["security_id"] == 61471, u
    assert [(d["price"], d["quantity"], d["orders"]) for d in u["depth"]] == rows, u
    assert summarize([norm([(d["price"], d["quantity"], d["orders"]) for d in u["depth"]],
                           [(24651.0, 65, 2)])])["orders"] is True
    print("selftest ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--secs", type=int, default=60)
    ap.add_argument("--only", choices=("upstox", "dhan"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    selftest() if a.selftest else main(a.secs, a.only)
