# How TapeMap connects to Upstox: a brief for another tool

Written 21 Nov 2026 for an agent building a separate intraday **stock** tool. Everything below comes from TapeMap's own code (`tapemap/upstox_*.py`), whose docstrings record when each fact was measured. Copy the patterns; do not copy any key or token.

**Secrets rule:** the app keys live in `.upstox_app.json` and the daily token in `.upstox_token`. Never print, log, commit or paste either. Read the token only inside the code that uses it.

---

## 1. The pieces

| File | Job | Network? |
|---|---|---|
| `upstox_auth.py` | the morning login: opens Upstox's login page, catches the redirect on localhost, exchanges the code, writes `.upstox_token` | yes, once a day |
| `upstox_instruments.py` | which **instrument keys** to use, from Upstox's daily instrument dump; caches a *filtered slice* | yes, once a day |
| `upstox_feed.py` | **one WebSocket** held open in a daemon thread, keeping only the newest tick per key (a "mailbox") | yes, all day |
| `upstox_proto.py` | decodes the feed's protobuf by hand (no `protoc`, no `protobuf` package); unknown fields are skipped | no |
| `upstox_adapter.py` | turns Upstox shapes into the app's own shapes; pure functions, testable offline | no |
| `upstox_rest.py` | throttled REST for candles (intraday, one past day, daily range) | yes, sparingly |
| `upstox_chain.py` | glue: start once, poll cheaply every cycle, raise if the socket goes stale | via the above |

## 2. Login and token (once a day)

1. Register an app at Upstox with a **localhost redirect URI**, e.g. `http://localhost:5000/`. It must match **exactly**, including the trailing slash.
2. Put `{"api_key", "api_secret", "redirect_uri"}` in `.upstox_app.json` (git-ignored).
3. Run `python upstox_auth.py`. It opens `https://api.upstox.com/v2/login/authorization/dialog?...`, the user logs in **by hand** (their password, never the agent's), the script catches `?code=` on the local port, then POSTs to the token URL with `grant_type=authorization_code`, and writes the access token.
4. **The OAuth token expires 03:30 IST every day.** The login is repeated each morning.

**Token classes (each one measured):**
- An **Analytics token** opens historical candles **only**. Feed, option chain and quotes return `401 UDAPI100050`. That looks like an expiry, but it's the wrong token class.
- A regular **OAuth token** opens the whole market-data surface, the feed included.
- An **extended token** (about 1 year) opens market data (LTP, quotes, OHLC, candles, option chain). Account and order endpoints return `401 UDAPI1221` (static IP required).
  - For an **advisory** tool that's a safety feature: it *cannot* place orders. TapeMap's house rule is **no order path, ever**.

## 3. Instrument keys

- Keys look like `NSE_EQ|INE002A01018` (a stock, by ISIN), `NSE_INDEX|Nifty 50`, and `NSE_FO|61647` (a derivative).
- Source: `https://assets.upstox.com/market-quote/instruments/exchange/{NSE|BSE}.json.gz`, one gzipped dump per exchange.
- **Cache the filtered slice** you need (for example your stock watchlist), refreshed about once a day (`MAX_AGE_H = 20`).
  - Never download the dump inside a loop.
  - On 27 Jul 2026 a per-cycle 37 MB fetch froze TapeMap's live tape for a whole session. The fetch was the outage, not the logic.
- For stocks: the NSE dump's `NSE_EQ` segment rows carry `instrument_key`, `trading_symbol`, `lot_size` and `tick_size`. Look up by trading symbol once, then keep the key.
- **Expiries are read from the data, never computed from a weekday** (NIFTY and SENSEX weeklies fall on different days, and both have moved before).

## 4. The live feed (WebSocket)

- URL: `wss://api.upstox.com/v3/feed/market-data-feed`. Connect with the headers `Authorization: Bearer <token>` and a **browser User-Agent**.
- Subscribe message, sent as a **BINARY frame**:
  ```json
  {"guid": "<uuid4>", "method": "sub", "data": {"mode": "full", "instrumentKeys": ["NSE_EQ|...", "..."]}}
  ```
  **Trap:** send it as a *text* frame and the socket stays open but never delivers anything. That's silent, and looks exactly like a quiet market.
- **Modes and key limits per connection:**

| mode | carries | keys |
|---|---|---|
| `ltpc` | last price, time, qty, prev close | 5000 |
| `option_greeks` | + 1st-level depth + greeks | 3000 |
| `full` | + **5-level bid/ask**, `vtt` (volume), `oi`, `atp` (avg price), `tbq`/`tsq` (total buy/sell qty), intraday OHLC | 2000 |
| `full_d30` (Upstox Plus) | 30-level depth, NSE only | 50 |

- **2 connections per user** (5 on Plus). TapeMap runs **one socket for everything** and keeps the second free for testing.
- Frames are protobuf `FeedResponse`: `type` (initial / live / market_info), `feeds{key → Feed}`, `currentTs`, and `marketInfo.segmentStatus` (e.g. `NSE_EQ: NORMAL_OPEN`). `upstox_proto.py` has the field-number tables. **Field numbers are the contract**: renaming is free, but changing a number decodes the wrong field.
- Update rate: roughly 2–3 snapshots a second per instrument in `full` mode. **This is not tick-by-tick**; no retail API in India gives true TBT.
- Depth: 5 levels a side, best first. There are **no per-level order counts** (`bidQ, bidP, askQ, askP` only).
- `iv` is already a fraction (0.115 means 11.5%).

**How TapeMap holds the socket (copy this):**
- A daemon thread with reconnect back-off `(1, 2, 5, 10, 30)` s and a receive timeout of 5 s.
- It keeps **only the newest frame per key**. The app reads a `snapshot()` on its own poll cadence, so the engine works on consistent snapshots instead of a raw stream.
- **Connected is not receiving.** Health is "seconds since the last *decoded* frame" (`age()`), stale after 30 s, and `healthy()` needs both connected and fresh.
  - A green dot sourced from "connected" once showed a frozen tape all session.
  - Show staleness on screen.

## 5. REST (candles)

- Base `https://api.upstox.com/v2`. Intraday: `/historical-candle/intraday/{url-encoded key}/1minute`. Past sessions: `/historical-candle/{key}/{interval}/{to}/{from}`. Candles come **newest first**, as `[ts, o, h, l, c, volume, oi]`.
- Send a **browser User-Agent**. Cloudflare returns 403 (Error 1010) for Python's default one, which reads like an auth failure and isn't.
- **Throttle:** TapeMap spaces calls 0.25 s apart (4/s), far inside Upstox's limits of **50/s, 500/min, 2000 per 30 min**. A startup burst once drew 429s that looked like a bad token.
- REST is for **startup and backfill only**. Nothing per-poll calls it.
- An instrument with no bars returns `[]`. A transport or auth error **raises**, because "no data" and "failed" must never look the same.

## 6. For an intraday stock tool: what to reuse

1. **Copy `upstox_auth.py` as is** for the daily token, or use the extended token if the tool only needs market data and must never trade.
2. **Copy `upstox_proto.py` and `upstox_feed.py` as is.** They're broker-generic: give `UpstoxFeed` your `NSE_EQ|…` keys and a mode.
   - `ltpc` covers up to 5000 stocks: a scanner over a whole universe.
   - `full` covers up to 2000: depth, volume and total buy/sell for a watchlist.
3. **Write your own small `instruments` module**: load the NSE dump once a day, keep only `NSE_EQ` rows for your list, and cache that slice.
4. **Copy `upstox_rest.py`** for the opening backfill (today's 1-minute candles per stock when the tool starts late) and for previous-day levels (daily candles).
5. Keep the adapter idea: one pure function maps Upstox's `Feed` to *your* row shape, so the rest of the tool never knows the broker and the mapping can be tested offline.

**Rules TapeMap learned the hard way:**
- one socket, not one per symbol;
- never fetch big things per cycle;
- the subscribe frame is binary;
- show feed age, not "connected";
- read expiries and lot sizes from the data;
- the token is never logged.
