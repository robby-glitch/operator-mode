/* PaperDesk — WebSocket tap. Runs in the PAGE's world at document_start.
 *
 * Why this exists: Kite's web OMS rejects REST quote calls with
 * InputException, so there is no dependable request/response price source from
 * an extension. But the Kite page itself is already streaming live prices over
 * its own WebSocket — that is what makes the numbers on screen move. This wraps
 * WebSocket so we can read those frames as they arrive.
 *
 * It also sends market-data SUBSCRIBE messages on that same stream — the exact
 * JSON Kite's own page sends when you open a chart ({"a":"subscribe"} /
 * {"a":"mode"}). This is what frees PaperDesk from caring which Kite watchlist
 * tab is active: it asks for its own instruments. These are the ONLY frames it
 * ever sends. Nothing order-related exists here, and decoded prices go to the
 * extension via postMessage; nothing leaves the browser.
 */

(function () {
  if (window.__paperdesk_ws_tapped) return;
  window.__paperdesk_ws_tapped = true;

  const Orig = window.WebSocket;
  if (!Orig) return;

  /* Kite's binary tick format:
   *   int16  number of packets
   *   per packet: int16 length, then the payload
   * Payload layout by length:
   *    8  ltp mode:    token, ltp
   *   28  index quote: token, ltp, high, low, open, close, change
   *   32  index full:  as 28 + exchange timestamp
   *   44  quote:       token, ltp, last_qty, avg, volume, buy_qty, sell_qty,
   *                    open, high, low, close
   *  184  full:        as 44 + oi fields + timestamps + 10 depth entries
   * Prices are integers scaled by a per-segment divisor.
   */
  function divisorFor(token) {
    const segment = token & 0xff;
    if (segment === 3) return 10000000; // NSE currency
    if (segment === 6) return 10000; // BSE currency
    return 100;
  }

  function decode(buf) {
    const ticks = [];
    if (!buf || buf.byteLength < 2) return ticks;
    const dv = new DataView(buf);
    const count = dv.getInt16(0);
    if (count <= 0 || count > 5000) return ticks;

    let pos = 2;
    for (let i = 0; i < count; i++) {
      if (pos + 2 > buf.byteLength) break;
      const len = dv.getInt16(pos);
      pos += 2;
      if (len < 8 || pos + len > buf.byteLength) break;

      const token = dv.getInt32(pos);
      const d = divisorFor(token);
      const t = { token: token, ltp: dv.getInt32(pos + 4) / d };

      if (len === 28 || len === 32) {
        t.high = dv.getInt32(pos + 8) / d;
        t.low = dv.getInt32(pos + 12) / d;
        t.open = dv.getInt32(pos + 16) / d;
        t.close = dv.getInt32(pos + 20) / d;
      } else if (len >= 44) {
        t.lastQty = dv.getInt32(pos + 8);
        t.atp = dv.getInt32(pos + 12) / d;   // exchange's own day-VWAP
        t.vol = dv.getInt32(pos + 16);       // cumulative day volume
        t.open = dv.getInt32(pos + 28) / d;
        t.high = dv.getInt32(pos + 32) / d;
        t.low = dv.getInt32(pos + 36) / d;
        t.close = dv.getInt32(pos + 40) / d;
        if (len >= 184) {
          t.oi = dv.getInt32(pos + 48);      // open interest (F&O)
          // Depth: 10 entries of 12 bytes from offset 64 — 5 bid then 5 ask.
          // Each entry is qty(4), price(4), orders(2), padding(2).
          t.bid = dv.getInt32(pos + 68) / d;
          t.ask = dv.getInt32(pos + 128) / d;
        }
      }

      if (t.ltp > 0) ticks.push(t);
      pos += len;
    }
    return ticks;
  }

  // Exposed so the extension's test suite and diagnostics can exercise it.
  window.__pdDecodeTicks = decode;

  /* Kite streams hard. Batch by symbol and flush on a timer rather than
   * posting a message per frame. */
  let pending = new Map();
  let flushTimer = null;

  function flush() {
    flushTimer = null;
    if (!pending.size) return;
    const ticks = Array.from(pending.values());
    pending = new Map();
    try {
      window.postMessage({ __paperdesk_ticks: ticks }, window.location.origin);
    } catch (e) {
      /* ignore */
    }
  }

  function push(ticks) {
    for (const t of ticks) pending.set(t.token, t);
    if (!flushTimer) flushTimer = setTimeout(flush, 300);
  }

  /* ---- our own market-data subscriptions ----
   * `ticker` is whichever socket has actually delivered binary ticks — that is
   * Kite's market stream by definition, no URL guessing needed. `wanted` is
   * every token the extension has asked for; it is replayed whenever a new
   * ticker socket appears (Kite reconnects the stream routinely).
   */
  let ticker = null;
  const wanted = new Set();

  function sendOn(sock, obj) {
    try {
      if (sock && sock.readyState === 1) {
        sock.send(JSON.stringify(obj));
        return true;
      }
    } catch (e) {
      /* ignore */
    }
    return false;
  }

  function subscribeTokens(tokens) {
    const t = (tokens || []).filter((n) => typeof n === "number" && n > 0);
    if (!t.length || !ticker) return false;
    // "full" mode = 184-byte packets with market depth, for real bid/ask fills.
    sendOn(ticker, { a: "subscribe", v: t });
    return sendOn(ticker, { a: "mode", v: ["full", t] });
  }

  // Exposed for the extension's test harness.
  window.__pdSubscribeTokens = function (tokens) {
    (tokens || []).forEach((t) => {
      if (typeof t === "number" && t > 0) wanted.add(t);
    });
    return subscribeTokens(tokens);
  };

  window.addEventListener("message", (ev) => {
    if (ev.source !== window) return;
    const d = ev.data;
    if (!d || !d.__paperdesk_subscribe) return;
    window.__pdSubscribeTokens(d.__paperdesk_subscribe);
  });

  function markTicker(sock) {
    if (ticker === sock) return;
    ticker = sock;
    // New stream connection: re-request everything we care about.
    if (wanted.size) subscribeTokens(Array.from(wanted));
  }

  function onMessage(ev) {
    const data = ev.data;
    try {
      if (data instanceof ArrayBuffer) {
        markTicker(ev.target || ev.currentTarget);
        push(decode(data));
      } else if (typeof Blob !== "undefined" && data instanceof Blob) {
        markTicker(ev.target || ev.currentTarget);
        data.arrayBuffer().then((b) => push(decode(b))).catch(() => {});
      }
    } catch (e) {
      /* a malformed frame must never break Kite's own handler */
    }
  }

  class PDWebSocket extends Orig {
    constructor(url, protocols) {
      if (protocols === undefined) super(url);
      else super(url, protocols);
      try {
        this.addEventListener("message", onMessage);
        this.addEventListener("close", () => {
          if (ticker === this) ticker = null;
        });
      } catch (e) {
        /* ignore */
      }
    }
  }
  ["CONNECTING", "OPEN", "CLOSING", "CLOSED"].forEach((k) => {
    try {
      PDWebSocket[k] = Orig[k];
    } catch (e) { /* ignore */ }
  });

  try {
    window.WebSocket = PDWebSocket;
  } catch (e) {
    /* if this fails Kite still works; we just get no ticks */
  }
})();
