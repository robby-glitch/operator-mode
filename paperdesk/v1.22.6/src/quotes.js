/* PaperDesk — price feed + instrument master.
 *
 * Prices come from YOUR OWN already-authenticated Kite session, same-origin,
 * read-only. Nothing is sent off your machine and no order endpoint is ever
 * touched. If the quote endpoint is unavailable the feed falls back to reading
 * prices off the Kite marketwatch DOM, and finally reports "no feed" rather
 * than inventing numbers.
 */

PD.Q = {
  cache: {},        // "NSE:INFY" -> {ltp, bid, ask, close, ts, src}
  subs: new Set(),  // instrument keys we poll
  status: "init",   // init | api | dom | down
  lastError: null,
  timer: null,
};

/* ---------- auth token from your own session cookie ---------- */

PD.Q.enctoken = function () {
  const m = document.cookie.match(/(?:^|;\s*)enctoken=([^;]+)/);
  return m ? decodeURIComponent(m[1]) : null;
};

PD.Q.headers = function () {
  const t = PD.Q.enctoken();
  const h = { "X-Kite-Version": "3" };
  if (t) h["Authorization"] = `enctoken ${t}`;
  return h;
};

/* ---------- primary: Kite quote endpoint ---------- */

/* Kite's internal OMS exposes several quote shapes and they have not been
 * stable over time. Rather than hard-code one and fail with a bare "HTTP 400",
 * try them in order of richness, remember whichever answers, and surface Kite's
 * own error text when none do. */

PD.Q.ENDPOINTS = [
  { path: "/oms/quote", depth: true, label: "quote (with depth)" },
  { path: "/oms/quote/ohlc", depth: false, label: "ohlc" },
  { path: "/oms/quote/ltp", depth: false, label: "ltp" },
];
PD.Q.endpoint = null; // the one that worked

PD.Q.normalise = function (data) {
  const out = {};
  for (const [k, v] of Object.entries(data || {})) {
    if (!v) continue;
    const ltp = PD.num(v.last_price);
    if (!(ltp > 0)) continue;
    const depth = v.depth || {};
    const bid = depth.buy && depth.buy[0] ? PD.num(depth.buy[0].price) : 0;
    const ask = depth.sell && depth.sell[0] ? PD.num(depth.sell[0].price) : 0;
    const ohlc = v.ohlc || {};
    out[k] = {
      ltp,
      bid: bid || ltp,
      ask: ask || ltp,
      close: PD.num(ohlc.close, ltp),
      open: PD.num(ohlc.open),
      high: PD.num(ohlc.high),
      low: PD.num(ohlc.low),
      ts: Date.now(),
      src: "api",
    };
  }
  return out;
};

/* Kite's OMS returned InputException for percent-encoded colons, so try the
 * raw-colon form too before giving up on a path. */
PD.Q.ENCODERS = [
  (k) => encodeURIComponent(k).replace(/%3A/gi, ":"), // NSE:INFY
  (k) => encodeURIComponent(k),                        // NSE%3AINFY
];

PD.Q.callEndpoint = async function (ep, keys, enc) {
  const encode = enc || PD.Q.ENCODERS[0];
  const qs = keys.map((k) => `i=${encode(k)}`).join("&");
  const res = await fetch(`https://kite.zerodha.com${ep.path}?${qs}`, {
    credentials: "include",
    headers: PD.Q.headers(),
  });
  if (!res.ok) {
    // Kite puts a useful message in the body. Without it all we ever learn is
    // the status code, which is not enough to fix anything.
    let body = "";
    try {
      body = (await res.text()).slice(0, 240).replace(/\s+/g, " ").trim();
    } catch (e) { /* ignore */ }
    const err = new Error(`HTTP ${res.status}${body ? " — " + body : ""}`);
    err.status = res.status;
    throw err;
  }
  const json = await res.json();
  if (!json || !json.data) throw new Error("response had no data field");
  const norm = PD.Q.normalise(json.data);
  if (!Object.keys(norm).length) throw new Error("response had no usable prices");
  return norm;
};

PD.Q.fetchQuotes = async function (keys) {
  if (!keys.length) return {};

  if (PD.Q.endpoint) {
    try {
      return await PD.Q.callEndpoint(PD.Q.endpoint, keys, PD.Q.encoder);
    } catch (e) {
      // The endpoint that used to work stopped. Fall through and re-detect.
      PD.Q.endpoint = null;
    }
  }

  const errors = [];
  for (const ep of PD.Q.ENDPOINTS) {
    for (let i = 0; i < PD.Q.ENCODERS.length; i++) {
      try {
        const out = await PD.Q.callEndpoint(ep, keys, PD.Q.ENCODERS[i]);
        PD.Q.endpoint = ep;
        PD.Q.encoder = PD.Q.ENCODERS[i];
        PD.Q.hasDepth = ep.depth;
        console.log(`[PaperDesk] price feed using ${ep.path} (${ep.label})`);
        return out;
      } catch (e) {
        errors.push(`${ep.path}[${i}]: ${e.message}`);
      }
    }
  }
  throw new Error(errors.join(" | "));
};

/* ---------- fallback: scrape the marketwatch sidebar ---------- */

PD.Q.scrapeDOM = function () {
  const out = {};
  const num = (t) => {
    const n = parseFloat(String(t).replace(/[^0-9.\-]/g, ""));
    return Number.isFinite(n) ? n : 0;
  };

  const rows = document.querySelectorAll(
    'li.instrument, li[data-uid], .marketwatch li, .instrument, tr.instrument'
  );

  rows.forEach((row) => {
    const symEl = row.querySelector(
      '.tradingsymbol, .symbol, .nice-name, span.tradingsymbol, [data-tradingsymbol]'
    );
    if (!symEl) return;
    const sym = (symEl.getAttribute("data-tradingsymbol") || symEl.textContent)
      .trim()
      .toUpperCase();
    if (!sym) return;

    const exEl = row.querySelector('.exchange, .exchange-name, .exch');
    let ex = exEl ? exEl.textContent.trim().toUpperCase() : "";
    if (!/^(NSE|BSE|NFO|BFO|MCX|CDS)$/.test(ex)) {
      // Kite labels index rows "INDEX"; infer F&O from the symbol shape.
      ex = /(\d{2}[A-Z]{3}|FUT$|CE$|PE$)/.test(sym) ? "NFO" : "NSE";
    }

    let ltpEl = row.querySelector('.last-price, .ltp, .price');
    let ltp = ltpEl ? num(ltpEl.textContent) : 0;

    if (!ltp) {
      // No known class matched — take the last number on the row that isn't a
      // percentage, which is where Kite puts LTP.
      const cells = Array.from(row.querySelectorAll("span, td, div"))
        .map((c) => c.textContent.trim())
        .filter((t) => t && !t.includes("%") && /^[\d,]+\.?\d*$/.test(t));
      if (cells.length) ltp = num(cells[cells.length - 1]);
    }
    if (!ltp) return;

    out[`${ex}:${sym}`] = {
      ltp, bid: ltp, ask: ltp, close: ltp, ts: Date.now(), src: "dom",
    };
  });
  return out;
};

/* ---------- live ticks from Kite's own WebSocket ---------- */

PD.Q.tokenKey = {};   // instrument_token -> "NSE:INFY"
PD.Q.keyToken = {};   // "NSE:INFY" -> instrument_token
PD.Q.wsTicks = 0;
PD.Q.wsLast = 0;

/** Build the token ↔ symbol indexes from whichever dumps are loaded. */
PD.Q.buildTokenMap = function () {
  let n = 0;
  for (const seg of Object.keys(PD.Inst.loaded)) {
    for (const r of PD.Inst.loaded[seg]) {
      if (r.instrument_token) {
        const key = `${r.exchange}:${r.tradingsymbol}`;
        PD.Q.tokenKey[r.instrument_token] = key;
        PD.Q.keyToken[key] = r.instrument_token;
        n++;
      }
    }
  }
  return n;
};

/**
 * Ask Kite's stream (via the page tap) to start ticking these instruments.
 * This is what makes PaperDesk independent of which Kite marketwatch tab is
 * open: we request our own data, exactly like the page does for a chart.
 */
PD.Q.requestStream = function (keys) {
  const tokens = (keys || [])
    .map((k) => PD.Q.keyToken[k])
    .filter((t) => typeof t === "number" && t > 0);
  if (!tokens.length) return 0;
  try {
    window.postMessage({ __paperdesk_subscribe: tokens }, window.location.origin);
  } catch (e) {
    return 0;
  }
  return tokens.length;
};

/** Apply a batch of decoded ticks from the page tap. */
PD.Q.onTicks = function (ticks) {
  if (!Array.isArray(ticks) || !ticks.length) return 0;
  // During a session replay the recorded stream owns the cache; live ticks
  // would tear the illusion (and leak tomorrow's prices into yesterday).
  if (PD.R && PD.R.active) return 0;
  let applied = 0;
  const changed = {};

  for (const t of ticks) {
    const key = PD.Q.tokenKey[t.token];
    if (!key) continue;                 // not an instrument we can name
    if (!PD.Q.subs.has(key)) continue;  // not something we're tracking
    const prev = PD.Q.cache[key] || {};
    const q = {
      ltp: t.ltp,
      bid: t.bid > 0 ? t.bid : t.ltp,
      ask: t.ask > 0 ? t.ask : t.ltp,
      close: t.close > 0 ? t.close : PD.num(prev.close, t.ltp),
      open: t.open > 0 ? t.open : PD.num(prev.open),
      high: t.high > 0 ? t.high : PD.num(prev.high),
      low: t.low > 0 ? t.low : PD.num(prev.low),
      lastQty: PD.num(t.lastQty),
      atp: t.atp > 0 ? t.atp : PD.num(prev.atp),   // day VWAP from the exchange
      vol: t.vol > 0 ? t.vol : PD.num(prev.vol),
      oi: t.oi > 0 ? t.oi : PD.num(prev.oi),
      ts: Date.now(),
      src: "ws",
    };
    PD.Q.cache[key] = q;
    changed[key] = q;
    applied++;
  }

  PD.Q.wsTicks += ticks.length;
  PD.Q.wsLast = Date.now();
  if (applied && PD.B) {
    try { PD.B.onTicks(changed); } catch (e) { /* bands must never break pricing */ }
  }
  if (applied && PD.F) {
    try { PD.F.onTicks(changed); } catch (e) { /* flow must never break pricing */ }
  }
  if (applied) {
    PD.Q.status = "ws";
    PD.Q.lastError = null;
    PD.emit("quotes", changed);
  } else if (PD.Q.status !== "ws") {
    // Ticks are flowing but none matched — usually the instrument map isn't
    // built yet, or the user is watching something Kite isn't streaming.
    PD.Q.status = "wsidle";
    PD.Q.lastError = null;
    PD.emit("quotes", {});
  }
  return applied;
};

/** True if the page tap has delivered anything recently. */
PD.Q.wsAlive = () => PD.Q.wsLast > 0 && Date.now() - PD.Q.wsLast < 15000;

/* ---------- polling loop ---------- */

PD.Q.subscribe = function (key) {
  if (!key) return;
  PD.Q.subs.add(key);
  // If the instrument dumps are already in, request the stream right away.
  // If not, main.js replays every sub once they load.
  PD.Q.requestStream([key]);
};
PD.Q.unsubscribe = function (key) {
  PD.Q.subs.delete(key);
};

PD.Q.get = function (key) {
  return PD.Q.cache[key] || null;
};

PD.Q.ltp = function (key) {
  const q = PD.Q.cache[key];
  return q ? q.ltp : 0;
};

/* ---------- CROSS-TAB QUOTE RELAY (1.21.0) ---------------------------------
 *
 * HER SETUP, which the extension did not survive: two Kite tabs — the app, and
 * the MULTICHART page (kite.zerodha.com/multiplechart/ext/ciq?multiple=2) where
 * she watches the CE and the PE side by side. That multichart page never opens
 * the ticker socket ws-tap wraps, so on the tab she actually WORKS from, the
 * panel sat on "no feed yet" and every band, verdict and read went silent.
 *
 * The prices exist — in the other tab. So: a tab whose own feed is live
 * PUBLISHES its cache to extension storage once a second; a tab whose feed is
 * dead CONSUMES it. Relayed quotes are labelled src:"relay" and the status
 * becomes "relay", because a 1 Hz snapshot is NOT a tick stream and nothing
 * downstream should think it is.
 *
 * WHAT RELAY DELIBERATELY DOES NOT FEED: order flow. CVD and big prints are
 * built from per-tick lastQty; reconstructing them from 1 Hz snapshots would
 * produce a plausible, wrong CVD. Bands/verdict only need price, so they run.
 */
PD.Q.RELAY_KEY = "pd_quote_relay";
PD.Q.WANT_KEY = "pd_quote_want";
PD.Q.RELAY_MS = 1000;
PD.Q.relayAt = 0;        // when we last CONSUMED a relayed batch
PD.Q.relayFrom = "";     // which tab published it
PD.Q.relayOut = 0;       // how many batches WE have published

/** Compact a quote for the wire — everything the engine and bands actually read. */
PD.Q.relayPack = function (q) {
  return { ltp: q.ltp, bid: q.bid, ask: q.ask, close: q.close, open: q.open,
           high: q.high, low: q.low, atp: q.atp, vol: q.vol, oi: q.oi, ts: q.ts };
};

/** Publish our cache for other tabs. No-op unless our own feed is live. */
PD.Q.relayPublish = function () {
  if (PD.R && PD.R.active) return false;       // a replay must never leak out
  if (!PD.Q.wsAlive()) return false;           // nothing of our own to share
  if (!PD.alive || !PD.alive()) return false;  // orphaned tab
  const q = {};
  let n = 0;
  for (const key of PD.Q.subs) {
    const c = PD.Q.cache[key];
    if (c && c.src === "ws") { q[key] = PD.Q.relayPack(c); n++; }
  }
  if (!n) return false;
  try {
    chrome.storage.local.set({ [PD.Q.RELAY_KEY]: { at: Date.now(), tab: PD.TAB_ID, q } });
    PD.Q.relayOut++;
    return true;
  } catch (e) {
    if (PD.isDeadContext && PD.isDeadContext(e)) PD.noteDead();
    return false;
  }
};

/** Tell whichever tab has the socket which instruments THIS tab needs. */
PD.Q.relayWant = function () {
  if (!PD.alive || !PD.alive()) return;
  if (!PD.Q.subs.size) return;
  try {
    chrome.storage.local.set({
      [PD.Q.WANT_KEY]: { at: Date.now(), tab: PD.TAB_ID, keys: Array.from(PD.Q.subs) },
    });
  } catch (e) { /* not worth a banner */ }
};

/** Accept a published batch. Ignored while our own stream is alive. */
PD.Q.relayConsume = function (rec) {
  if (!rec || !rec.q || rec.tab === PD.TAB_ID) return 0;
  if (PD.R && PD.R.active) return 0;
  if (PD.Q.wsAlive()) return 0;                 // our own feed wins, always
  const changed = {};
  let n = 0;
  for (const [key, v] of Object.entries(rec.q)) {
    if (!PD.Q.subs.has(key)) continue;
    const prev = PD.Q.cache[key] || {};
    const q = Object.assign({}, prev, v, { src: "relay", ts: PD.num(v.ts, Date.now()) });
    PD.Q.cache[key] = q;
    changed[key] = q;
    n++;
  }
  if (!n) return 0;
  PD.Q.relayAt = Date.now();
  PD.Q.relayFrom = String(rec.tab || "").slice(0, 24);
  PD.Q.status = "relay";
  PD.Q.lastError = null;
  if (PD.B) { try { PD.B.onTicks(changed); } catch (e) { /* bands must not break pricing */ } }
  PD.emit("quotes", changed);
  return n;
};

/** True when this tab is living off another tab's feed. */
PD.Q.relayAlive = () => PD.Q.relayAt > 0 && Date.now() - PD.Q.relayAt < 15000;

/** Stop only the publish timer; the consume listener stays (tests, teardown). */
PD.Q.stopRelay = function () {
  if (PD.Q.relayTimer) clearInterval(PD.Q.relayTimer);
  PD.Q.relayTimer = null;
};

PD.Q.startRelay = function () {
  if (PD.Q.relayTimer) clearInterval(PD.Q.relayTimer);
  PD.Q.relayTimer = setInterval(() => {
    if (PD.Q.wsAlive()) { PD.Q.relayPublish(); PD.Q.relayServeWants(); }
    else PD.Q.relayWant();
  }, PD.Q.RELAY_MS);
  try {
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area !== "local") return;
      if (changes[PD.Q.RELAY_KEY]) PD.Q.relayConsume(changes[PD.Q.RELAY_KEY].newValue);
      if (changes[PD.Q.WANT_KEY] && PD.Q.wsAlive()) PD.Q.relayServeWants(changes[PD.Q.WANT_KEY].newValue);
    });
  } catch (e) { /* orphaned tab — the banner already says so */ }
};

/** Subscribe to whatever another tab asked for, so we can relay it. */
PD.Q.relayServeWants = function (rec) {
  const want = rec && Array.isArray(rec.keys) ? rec : PD.Q._lastWant;
  if (!want || want.tab === PD.TAB_ID) return 0;
  PD.Q._lastWant = want;
  const fresh = want.keys.filter((k) => !PD.Q.subs.has(k));
  if (!fresh.length) return 0;
  for (const k of fresh) PD.Q.subs.add(k);
  PD.Q.requestStream(fresh);
  return fresh.length;
};

PD.Q.tick = async function () {
  if (PD.R && PD.R.active) return; // replay owns the feed
  // Another tab is feeding us — that is a working feed, not a reason to poll.
  if (PD.Q.relayAlive()) return;
  // The WebSocket tap is the primary feed. If it's delivering, don't hammer a
  // REST endpoint that has already told us it won't serve us.
  if (PD.Q.wsAlive()) return;

  /* Once the stream has EVER delivered, REST is off the table for good — on
   * this deployment it 400s every time, and letting those failures overwrite
   * the status turned "market is quiet" into a scary red "no feed". A quiet
   * stream is just a quiet market. */
  if (PD.Q.wsTicks > 0) {
    if (PD.Q.status === "ws") {
      PD.Q.status = "wsquiet";
      PD.emit("quotes", {});
    }
    return;
  }

  let keys = Array.from(PD.Q.subs);

  // With an empty watchlist there is nothing to price, but the user still
  // deserves to know whether the feed works. Probe one liquid symbol so the
  // status light resolves instead of sitting on "connecting…" forever.
  const probeOnly = keys.length === 0;
  if (probeOnly) keys = ["NSE:INFY"];

  try {
    // Kite's quote endpoint is happy with batches; chunk to stay polite.
    const chunks = [];
    for (let i = 0; i < keys.length; i += 40) chunks.push(keys.slice(i, i + 40));
    let merged = {};
    for (const c of chunks) {
      Object.assign(merged, await PD.Q.fetchQuotes(c));
    }
    if (Object.keys(merged).length) {
      PD.Q.status = "api";
      PD.Q.lastError = null;
      if (probeOnly) {
        // Don't let the probe leak into the price cache or wake the engine.
        PD.emit("quotes", {});
        return;
      }
      Object.assign(PD.Q.cache, merged);
      PD.emit("quotes", merged);
      return;
    }
    throw new Error("empty quote response");
  } catch (e) {
    PD.Q.lastError = String(e && e.message ? e.message : e);
    const dom = PD.Q.scrapeDOM();
    if (Object.keys(dom).length) {
      Object.assign(PD.Q.cache, dom);
      PD.Q.status = "dom";
      PD.emit("quotes", dom);
    } else {
      PD.Q.status = "down";
      PD.emit("quotes", {});
    }
  }
};

PD.Q.start = function () {
  PD.Q.stop();
  const ms = PD.clamp(PD.num(PD.state.settings.pollMs, 2000), 1000, 30000);
  PD.Q.timer = setInterval(() => {
    if (document.hidden) return;
    PD.Q.tick();
  }, ms);
  // Parked on window so a re-injection can kill the previous script's loop,
  // which would otherwise keep ticking against orphaned state.
  window.__pd_quoteTimer = PD.Q.timer;
  PD.Q.tick();
};

PD.Q.stop = function () {
  if (PD.Q.timer) clearInterval(PD.Q.timer);
  if (window.__pd_quoteTimer) clearInterval(window.__pd_quoteTimer);
  PD.Q.timer = null;
  window.__pd_quoteTimer = null;
};

/* ---------- instrument master ---------- */

PD.Inst = {
  loaded: {},   // segment -> array of instrument objects
  loading: {},
};

/* ONE CSV FIELD, PARSED PROPERLY (fixed 1.20.2).
 *
 * The old code was `line.split(",")` + `.trim()`. That leaves QUOTES IN THE
 * VALUE. Her Kite dump returns the name column quoted, so every row carried
 *   name = "NIFTY"   (7 characters, quotes included)
 * and every comparison in the codebase asks for  name === "NIFTY"  (5). So:
 *
 *   - PD.dteForIndex() found ZERO rows for NIFTY / BANKNIFTY / SENSEX and
 *     returned null, which switched the pocket gate's EXPIRY refusal off —
 *     silently, on the day that refusal matters most. Her self-check caught it:
 *     "NFO: 35264 rows, 35264 me expiry, NIFTY=0 · sample name=""NIFTY""".
 *   - PD.C.expiriesFor / strikesFor / futureFor compare the same way, so the
 *     option chain could not be built for a quoted-name dump either.
 *
 * split(",") is also wrong in principle: a quoted field may CONTAIN a comma,
 * which shifts every later column on that row. Parse it properly, once, here.
 */
PD.Inst.splitCsvLine = function (line) {
  const out = [];
  let cur = "";
  let q = false;
  const s = String(line == null ? "" : line);
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (q) {
      if (c === '"') {
        if (s[i + 1] === '"') { cur += '"'; i++; }   // "" inside quotes = one "
        else q = false;
      } else cur += c;
    } else if (c === '"') {
      q = true;
    } else if (c === ",") {
      out.push(cur); cur = "";
    } else if (c !== "\r") {                          // CRLF dumps
      cur += c;
    }
  }
  out.push(cur);
  return out;
};

PD.Inst.parseCSV = function (csv) {
  const lines = String(csv || "").split("\n");
  if (!lines.length) return [];
  const head = PD.Inst.splitCsvLine(lines[0]).map((h) => h.trim());
  const ix = {
    instrument_token: head.indexOf("instrument_token"),
    tradingsymbol: head.indexOf("tradingsymbol"),
    name: head.indexOf("name"),
    exchange: head.indexOf("exchange"),
    lot_size: head.indexOf("lot_size"),
    instrument_type: head.indexOf("instrument_type"),
    expiry: head.indexOf("expiry"),
    strike: head.indexOf("strike"),
    segment: head.indexOf("segment"),
    tick_size: head.indexOf("tick_size"),
  };
  const out = [];
  for (let i = 1; i < lines.length; i++) {
    const l = lines[i];
    if (!l) continue;
    const p = PD.Inst.splitCsvLine(l);
    const ts = p[ix.tradingsymbol];
    if (!ts) continue;
    out.push({
      // Needed to match live WebSocket ticks, which identify instruments by
      // token rather than by symbol.
      instrument_token:
        ix.instrument_token >= 0 ? parseInt(p[ix.instrument_token], 10) || 0 : 0,
      tradingsymbol: ts.trim(),
      name: ix.name >= 0 ? (p[ix.name] || "").trim() : "",
      exchange: (p[ix.exchange] || "").trim(),
      lot_size: Math.max(1, parseInt(p[ix.lot_size], 10) || 1),
      instrument_type: (p[ix.instrument_type] || "").trim(),
      expiry: ix.expiry >= 0 ? (p[ix.expiry] || "").trim() : "",
      strike: ix.strike >= 0 ? parseFloat(p[ix.strike]) || 0 : 0,
      tick_size: ix.tick_size >= 0 ? parseFloat(p[ix.tick_size]) || 0.05 : 0.05,
    });
  }
  return out;
};

PD.Inst.load = async function (segment) {
  const seg = segment.toUpperCase();
  if (PD.Inst.loaded[seg]) return PD.Inst.loaded[seg];
  if (PD.Inst.loading[seg]) return PD.Inst.loading[seg];

  PD.Inst.loading[seg] = (async () => {
    const res = await chrome.runtime.sendMessage({
      type: "pd:instruments",
      segment: seg,
    });
    if (!res || !res.ok) throw new Error(res && res.error ? res.error : "dump failed");
    const rows = PD.Inst.parseCSV(res.csv);
    // NSE dump includes indices and non-EQ series; keep tradables.
    const filtered =
      seg === "NSE"
        ? rows.filter((r) => r.instrument_type === "EQ" || r.instrument_type === "")
        : rows;
    PD.Inst.loaded[seg] = filtered;
    delete PD.Inst.loading[seg];
    return filtered;
  })();

  return PD.Inst.loading[seg];
};

/** True once both dumps are in memory — used to warn about the first-search wait. */
PD.Inst.ready = () => !!(PD.Inst.loaded.NSE && PD.Inst.loaded.NFO);

PD.Inst.search = async function (q, limit = 40) {
  const query = String(q || "").trim().toUpperCase();
  if (query.length < 2) return [];

  // Search both segments and rank, rather than short-circuiting on the first.
  // Typing "NIFTY" used to fill up on NSE cash names and never reach the
  // options, which is the opposite of what an F&O trader wants.
  const scored = [];
  for (const seg of ["NSE", "NFO"]) {
    let rows;
    try {
      rows = await PD.Inst.load(seg);
    } catch (e) {
      continue;
    }
    for (const r of rows) {
      const ts = r.tradingsymbol.toUpperCase();
      let score;
      if (ts === query) score = 0;
      else if (ts.startsWith(query)) score = 1;
      else if (ts.includes(query)) score = 2;
      else if (r.name && r.name.toUpperCase().startsWith(query)) score = 3;
      else continue;
      scored.push({ r, score, len: ts.length });
    }
  }

  scored.sort(
    (a, b) =>
      a.score - b.score ||
      a.len - b.len ||
      (a.r.tradingsymbol < b.r.tradingsymbol ? -1 : 1)
  );
  return scored.slice(0, limit).map((x) => x.r);
};

/** Look up one instrument by exchange:tradingsymbol (for lot size etc). */
PD.Inst.find = async function (exchange, tradingsymbol) {
  const seg = exchange === "NSE" || exchange === "BSE" ? exchange : exchange;
  try {
    const rows = await PD.Inst.load(seg);
    const ts = tradingsymbol.toUpperCase();
    return rows.find((r) => r.tradingsymbol.toUpperCase() === ts) || null;
  } catch (e) {
    return null;
  }
};
