/* PaperDesk — session recorder + replayer.
 *
 * RECORDER: while the market is live, the engine-leader tab quietly records
 * every decoded tick (1 sample/sec per instrument) for the instruments you
 * actually track — watchlist, positions, resting orders. Chain strikes are
 * excluded (they'd multiply storage for little replay value). Each session
 * day is stored under its own key and the last few days are kept.
 *
 * REPLAYER: in the evening, load a recorded day and trade it again. The
 * replayed ticks run through the SAME pipeline as live ones — quote cache,
 * band σ, order flow, order fills, charges — under a virtual clock, so the
 * session behaves exactly as it did live. Speeds from 1× (true pace, minute
 * candles form in real minutes) to 20×.
 *
 * ISOLATION GUARANTEE: entering replay swaps in a sandbox account. The real
 * paper account object is set aside untouched, PD.save is redirected to a
 * scratch key, and everything is restored on exit. A crash mid-replay leaves
 * the real account exactly as it was — it lives under its own storage key
 * that replay never writes.
 */

PD.R = {
  /* recorder */
  RECORD_GAP: 1000,          // min ms between stored samples per instrument
  KEEP_DAYS: 5,
  FLUSH_MS: 45000,
  buf: {},                   // key -> [[ts, ltp, bid, ask, atp, vol, oi, lastQty], ...]
  meta: {},                  // key -> {close}
  bookmarks: [],             // [{ts, key, zone, z}]
  bufDay: null,
  lastSample: {},
  _dirty: false,

  /* replayer */
  active: false,
  playing: false,
  speed: 5,
  SPEEDS: [1, 2, 5, 10, 20],
  rec: null,                 // loaded recording {day, syms, bookmarks, t0, t1}
  virtual: 0,
  idx: {},
  timer: null,
  TICK_MS: 80,               // wall-clock driver interval
};

PD.R.STORE_PREFIX = "pd_rec_";
PD.R.RKEY = "pd_replay";           // live replay status (for the chart veil)
PD.R.RLIVE = "pd_replay_live";     // replay sandbox state (for chart overlays)
PD.R.RLOG = "pd_replay_log";       // past replay session summaries

/* ---------- shared helpers ---------- */

PD.R.dayStr = function (ms) {
  const d = new Date((ms || Date.now()) + 5.5 * 3600000);
  return d.toISOString().slice(0, 10);
};

/** Recording window: weekdays, 09:00–15:45 IST (a little slack each side). */
PD.R.inSession = function () {
  const ist = PD.E.istNow();
  const dow = ist.getDay();
  if (dow === 0 || dow === 6) return false;
  const m = ist.getHours() * 60 + ist.getMinutes();
  return m >= 9 * 60 && m <= 15 * 60 + 45;
};

/* ---------- recorder ---------- */

PD.R.onQuotes = function (changed) {
  if (PD.R.active) return;                    // never record while replaying
  if (PD.readonly) return;                    // leader tab records
  if (!PD.R.inSession()) return;
  const now = Date.now();
  const day = PD.R.dayStr(now);
  if (PD.R.bufDay !== day) {
    PD.R.buf = {}; PD.R.meta = {}; PD.R.bookmarks = [];
    PD.R.lastSample = {}; PD.R.bufDay = day;
  }
  for (const [k, q] of Object.entries(changed || {})) {
    if (!q || !(q.ltp > 0)) continue;
    if (PD.C && PD.C.quiet && PD.C.quiet.has(k) && !PD.isWatched(k)) continue; // chain strikes: only watched ones record
    if (now - (PD.R.lastSample[k] || 0) < PD.R.RECORD_GAP) continue;
    PD.R.lastSample[k] = now;
    if (!PD.R.meta[k]) PD.R.meta[k] = { close: PD.num(q.close, q.ltp) };
    (PD.R.buf[k] = PD.R.buf[k] || []).push([
      now,
      q.ltp,
      PD.num(q.bid), PD.num(q.ask),
      PD.num(q.atp), PD.num(q.vol), PD.num(q.oi), PD.num(q.lastQty),
    ]);
    PD.R._dirty = true;
  }
};

PD.R.onZoneAlert = function (ev) {
  if (PD.R.active || PD.readonly || !PD.R.inSession()) return;
  PD.R.bookmarks.push({ ts: Date.now(), key: ev.key, zone: ev.zone, z: ev.z });
  PD.R._dirty = true;
};

PD.R.sampleCount = function () {
  let n = 0;
  for (const s of Object.values(PD.R.buf)) n += s.length;
  return n;
};

PD.R.flush = async function () {
  if (!PD.R._dirty || !PD.R.bufDay || PD.readonly) return;
  PD.R._dirty = false;
  const syms = {};
  for (const [k, s] of Object.entries(PD.R.buf)) {
    if (s.length >= 5) syms[k] = { close: (PD.R.meta[k] || {}).close || 0, s };
  }
  if (!Object.keys(syms).length) return;
  try {
    await chrome.storage.local.set({
      [PD.R.STORE_PREFIX + PD.R.bufDay]: {
        day: PD.R.bufDay, at: Date.now(), syms, bookmarks: PD.R.bookmarks,
      },
    });
  } catch (e) { /* storage full or gone — recording is best-effort */ }
};

PD.R.prune = async function () {
  try {
    const all = await chrome.storage.local.get(null);
    const days = Object.keys(all)
      .filter((k) => k.startsWith(PD.R.STORE_PREFIX))
      .sort();                                  // date-shaped keys sort correctly
    while (days.length > PD.R.KEEP_DAYS) {
      await chrome.storage.local.remove(days.shift());
    }
  } catch (e) { /* ignore */ }
};

PD.R.listRecordings = async function () {
  const all = await chrome.storage.local.get(null);
  const out = [];
  for (const [k, v] of Object.entries(all)) {
    if (!k.startsWith(PD.R.STORE_PREFIX) || !v || !v.syms) continue;
    let n = 0, t0 = Infinity, t1 = 0;
    for (const e of Object.values(v.syms)) {
      n += e.s.length;
      if (e.s.length) { t0 = Math.min(t0, e.s[0][0]); t1 = Math.max(t1, e.s[e.s.length - 1][0]); }
    }
    out.push({
      day: v.day, keys: Object.keys(v.syms), samples: n,
      bookmarks: (v.bookmarks || []).length, t0, t1, coarse: !!v.coarse,
    });
  }
  return out.sort((a, b) => (a.day < b.day ? 1 : -1));
};

PD.R.deleteRecording = async function (day) {
  try { await chrome.storage.local.remove(PD.R.STORE_PREFIX + day); } catch (e) { /* ignore */ }
};

PD.R.init = function () {
  PD.on("quotes", PD.R.onQuotes);
  PD.on("zone-alert", PD.R.onZoneAlert);
  window.__pd_recFlushTimer = setInterval(() => PD.R.flush(), PD.R.FLUSH_MS);
  PD.R.prune();
  // A crash mid-replay can leave a stale veil flag behind. Clear it only if
  // it's actually stale — another tab might be replaying right now.
  (async () => {
    try {
      const got = await chrome.storage.local.get(PD.R.RKEY);
      const st = got[PD.R.RKEY];
      if (st && st.active && Date.now() - st.at > 2 * 60000) {
        await chrome.storage.local.set({ [PD.R.RKEY]: { active: false, at: Date.now() } });
      }
    } catch (e) { /* ignore */ }
  })();
};

/* ---------- coarse import: build a replayable day from chart history ----------
 *
 * Kite keeps 1-minute CANDLES for past days even though the tick stream is
 * gone. A candle can't give back the real tape, but it can give an honest
 * approximation: walk each candle open → far-extreme → near-extreme → close,
 * spread its volume across those steps, and accumulate a running VWAP for the
 * band engine. Fills are approximate (no real bid/ask) and CVD is an estimate
 * — the UI labels these days "coarse" so you always know which kind you're
 * trading. Days recorded live from the tick stream are the real thing. */

/** Turn Kite candle rows [ts, o, h, l, c, vol, oi?] into replay samples. */
PD.R.synthFromCandles = function (candles) {
  const s = [];
  let cumVol = 0;
  let vwapNum = 0, vwapDen = 0;
  for (const c of candles || []) {
    const ts = typeof c[0] === "number" ? c[0] : Date.parse(c[0]);
    if (!Number.isFinite(ts)) continue;
    const [o, h, l, cl] = [PD.num(c[1]), PD.num(c[2]), PD.num(c[3]), PD.num(c[4])];
    const vol = Math.max(0, PD.num(c[5]));
    const oi = PD.num(c[6]);
    if (!(o > 0) || !(cl > 0)) continue;
    // Path heuristic: green candle likely swept the low first, red the high.
    const path = cl >= o ? [o, l, h, cl] : [o, h, l, cl];
    const typ = (h + l + cl) / 3;
    vwapNum += typ * vol;
    vwapDen += vol;
    const atp = vwapDen > 0 ? Math.round((vwapNum / vwapDen) * 100) / 100 : cl;
    const per = Math.floor(vol / 4);
    for (let i = 0; i < 4; i++) {
      const p = Math.round(path[i] * 20) / 20;
      if (!(p > 0)) continue;
      cumVol += i === 3 ? vol - per * 3 : per;
      // Synthetic book: half a tick either side. Honest, but approximate.
      s.push([ts + i * 15000, p, Math.max(0.05, p - 0.05), p + 0.05, atp, cumVol, oi, per || 1]);
    }
  }
  return s;
};

/** Re-run the band math over synthesized samples to find the day's zone
 * touches, so ⏮ ⏭ bookmarks work on imported days too. */
PD.R.bookmarksFrom = function (samples, key) {
  const out = [];
  let W = 0, S = 0, prevVol = null, zone = "neutral", lastMark = 0, ticks = 0;
  for (const smp of samples || []) {
    const [ts, ltp, , , atp, vol] = smp;
    if (!(atp > 0) || !(vol > 0)) continue;
    const dvol = prevVol == null ? 0 : Math.max(0, vol - prevVol);
    prevVol = vol;
    if (dvol > 0) { W += dvol; S += dvol * Math.pow(ltp - atp, 2); ticks++; }
    if (ticks < 80 || !(W > 0)) continue;
    const sigma = Math.sqrt(S / W);
    if (!(sigma > 0)) continue;
    const z = (ltp - atp) / sigma;
    const zn = z <= -2 ? "buy" : z >= 2 ? "sell" : "neutral";
    if (zn !== zone) {
      zone = zn;
      if ((zn === "buy" || zn === "sell") && ts - lastMark > 5 * 60000) {
        lastMark = ts;
        out.push({ ts, key, zone: zn, z: Math.round(z * 100) / 100 });
      }
    }
  }
  return out;
};

/** Fetch one day of minute candles from Kite's own history endpoint. */
PD.R.fetchCandles = async function (token, day) {
  const uid = (document.cookie.match(/(?:^|;\s*)user_id=([^;]+)/) || [])[1] || "";
  const range = `from=${day}+09:00:00&to=${day}+15:45:00`;
  const tries = [
    `/oms/instruments/historical/${token}/minute?user_id=${uid}&oi=1&${range}`,
    `/oms/instruments/historical/${token}/minute?oi=1&${range}`,
    `/oms/instruments/historical/${token}/minute?${range}`,
  ];
  const errors = [];
  for (const path of tries) {
    try {
      const res = await fetch(`https://kite.zerodha.com${path}`, {
        credentials: "include",
        headers: PD.Q.headers(),
      });
      if (!res.ok) {
        let body = "";
        try { body = (await res.text()).slice(0, 160).replace(/\s+/g, " "); } catch (e) { /* ignore */ }
        throw new Error(`HTTP ${res.status}${body ? " — " + body : ""}`);
      }
      const json = await res.json();
      const candles = json && json.data && json.data.candles;
      if (!Array.isArray(candles) || !candles.length) throw new Error("no candles in response");
      return { ok: true, candles };
    } catch (e) {
      errors.push(String(e && e.message ? e.message : e));
    }
  }
  return { ok: false, error: errors[errors.length - 1] || "history unavailable" };
};

/** Store candle rows for one (instrument, day) as a coarse recording.
 * Shared by the network import (importDay) and the chart-dataSet import. */
PD.R.storeCoarseDay = async function (key, day, candles) {
  const samples = PD.R.synthFromCandles(candles);
  if (samples.length < 40) return { ok: false, error: "too little data for that day" };

  const close0 = PD.num(candles[0] && candles[0][4], samples[0][1]);
  const recKey = PD.R.STORE_PREFIX + day;
  let rec = null;
  try {
    const cur = await chrome.storage.local.get(recKey);
    rec = cur[recKey];
  } catch (e) { /* ignore */ }
  // Never overwrite a REAL tick recording with a coarse one.
  if (rec && rec.syms && rec.syms[key] && !rec.coarse) {
    return { ok: false, error: `${day} already has a real tick recording for this instrument` };
  }
  rec = rec && rec.syms ? rec : { day, syms: {}, bookmarks: [], coarse: true };
  rec.at = Date.now();
  rec.coarse = true;
  rec.syms[key] = { close: close0, s: samples };
  rec.bookmarks = (rec.bookmarks || [])
    .filter((b) => b.key !== key)
    .concat(PD.R.bookmarksFrom(samples, key))
    .sort((a, b) => a.ts - b.ts);
  try {
    await chrome.storage.local.set({ [recKey]: rec });
  } catch (e) {
    return { ok: false, error: PD.isDeadContext(e)
      ? PD.DEAD_MSG
      : "din store nahi ho paya — storage bhara hua ho sakta hai (Replay tab me purane din delete karo)" };
  }
  return { ok: true, day, samples: samples.length, bookmarks: rec.bookmarks.length, coarse: true };
};

/** Import a past day as a coarse recording (from candles, not real ticks). */
PD.R.importDay = async function (key, day) {
  if (PD.R.active) return { ok: false, error: "exit the current replay first" };
  if (!/^\d{4}-\d{2}-\d{2}$/.test(String(day))) return { ok: false, error: "pick a date" };
  const dow = new Date(`${day}T12:00:00Z`).getUTCDay();
  if (dow === 0 || dow === 6) return { ok: false, error: `${day} is a weekend — markets were closed` };
  const token = PD.Q.keyToken[key];
  if (!token) return { ok: false, error: "instrument list still loading — try again in a moment" };

  const got = await PD.R.fetchCandles(token, day);
  if (!got.ok) return { ok: false, error: `Kite history said: ${got.error}` };
  return PD.R.storeCoarseDay(key, day, got.candles);
};

/* ---------- chart-dataSet import + auto-frame (the Chart Collector formula,
 * running inside the extension instead of an external browser) ----------
 *
 * The ChartIQ engine in the chart iframe already holds every loaded bar in
 * engine.chart.dataSet — OHLCV plus OI. Reading it needs no network call at
 * all, which also sidesteps deployments where the history endpoint 400s.
 * chart-draw.js (MAIN world) does the reading; a storage mailbox relayed by
 * chart-bridge.js carries request and reply. */

/** One request/response round trip to whichever frame owns the chart engine. */
PD.R._chartRpc = function (payload, timeoutMs) {
  return new Promise((resolve) => {
    // Wall clock on purpose: during replay Date.now is the virtual clock, but
    // the mailbox freshness check in the (unpatched) chart frame is wall time.
    const wall = PD.R._origNow || Date.now;
    const id = "rpc-" + wall() + "-" + Math.floor(Math.random() * 1e9);
    let done = false;
    const finish = (v) => {
      if (done) return;
      done = true;
      try { chrome.storage.onChanged.removeListener(lis); } catch (e) { /* ignore */ }
      resolve(v || { ok: false, error: "chart rpc failed" });
    };
    const lis = (changes, area) => {
      if (area !== "local" || !changes.pd_chart_res) return;
      const r = changes.pd_chart_res.newValue;
      if (r && r.id === id) finish(r);
    };
    try {
      chrome.storage.onChanged.addListener(lis);
      chrome.storage.local.set({ pd_chart_req: Object.assign({ id, at: wall() }, payload) });
    } catch (e) {
      return finish({ ok: false, error: PD.isDeadContext(e) ? PD.DEAD_MSG : "storage available nahi hai" });
    }
    setTimeout(
      () => finish({ ok: false, error: "chart ne jawab nahi diya — ChartIQ chart khula hai? (TradingView charts pe ye feature nahi chalta)" }),
      timeoutMs || 10000
    );
  });
};

/** Median bar spacing in ms — how we verify the chart is really on 1-minute. */
PD.R.barSpacing = function (bars) {
  const d = [];
  for (let i = 1; i < (bars || []).length; i++) {
    const dt = bars[i][0] - bars[i - 1][0];
    if (dt > 0) d.push(dt);
  }
  if (!d.length) return 0;
  d.sort((a, b) => a - b);
  return d[Math.floor(d.length / 2)];
};

/** Map the chart's symbol to our `EXCHANGE:TRADINGSYMBOL` quote key. */
PD.R.resolveChartSymbol = function (sym) {
  let s = String(sym || "").trim().toUpperCase();
  if (!s) return null;
  if (s.includes(":")) s = s.split(":").slice(1).join(":");
  for (const seg of ["NFO", "NSE"]) {
    const rows = (PD.Inst && PD.Inst.loaded && PD.Inst.loaded[seg]) || [];
    const hit = rows.find((r) => String(r.tradingsymbol).toUpperCase() === s);
    if (!hit) continue;
    if (String(hit.segment || "").toUpperCase() === "INDICES") {
      return { error: "ye index ka chart hai — iska future ya stock ka chart kholo, wahi trade hota hai" };
    }
    return { key: `${hit.exchange}:${hit.tradingsymbol}` };
  }
  return null;
};

/** Import whatever the open chart holds: every full session day, no network. */
PD.R.importFromChart = async function () {
  if (PD.R.active) return { ok: false, error: "pehle current replay se exit karo" };

  let res = await PD.R._chartRpc({ kind: "collect" }, 10000);
  if (!res.ok) return res;

  // Not on 1-minute? Ask the chart to switch (awaited callback), then re-read.
  if (Math.abs(PD.R.barSpacing(res.bars) - 60000) > 5000) {
    const fr = await PD.R._chartRpc({ kind: "frame" }, 25000);
    if (fr.ok) res = await PD.R._chartRpc({ kind: "collect" }, 10000);
    if (!res.ok) return res;
    if (Math.abs(PD.R.barSpacing(res.bars) - 60000) > 5000) {
      return { ok: false, error: "chart 1-minute par nahi aa paya — timeframe khud 1m karke dobara try karo" };
    }
  }

  const who = PD.R.resolveChartSymbol(res.symbol);
  if (!who) return { ok: false, error: `chart ka symbol "${res.symbol}" pehchan nahi paya — naam type karke Fetch use karo` };
  if (who.error) return { ok: false, error: who.error };
  const key = who.key;

  // Split the bars into session days (09:00–15:45 IST, weekdays only).
  const byDay = {};
  for (const b of res.bars) {
    const istMin = Math.floor(((b[0] + 5.5 * 3600000) % 86400000) / 60000);
    if (istMin < 9 * 60 || istMin > 15 * 60 + 45) continue;
    const day = PD.R.dayStr(b[0]);
    (byDay[day] = byDay[day] || []).push(b);
  }

  const days = [];
  for (const day of Object.keys(byDay).sort()) {
    const dow = new Date(`${day}T12:00:00Z`).getUTCDay();
    if (dow === 0 || dow === 6) continue;
    if (byDay[day].length < 40) continue; // stray fragment, not a tradeable day
    const r = await PD.R.storeCoarseDay(key, day, byDay[day]);
    days.push(Object.assign({ day }, r));
  }

  const okDays = days.filter((d) => d.ok);
  if (!okDays.length) {
    const conflict = days.find((d) => d.error && /real tick/.test(d.error));
    return {
      ok: false,
      error: conflict
        ? conflict.error
        : "chart me koi poora din nahi mila (kam se kam ~40 minute-candles chahiye) — chart pe purana din load karke dobara try karo",
    };
  }
  return { ok: true, key, symbol: res.symbol, days };
};

/** Ask the chart to frame itself on the replay day at 1-minute. Best-effort:
 * a TradingView chart or closed chart frame just times out quietly. */
PD.R.frameChart = function (t0, t1) {
  PD.R._chartRpc({ kind: "frame", t0, t1 }, 25000).then((r) => {
    if (r && r.ok && PD.UI && PD.UI.toast) {
      PD.UI.toast("Chart ko replay wale din pe 1-minute frame kar diya", "good");
    }
  }).catch(() => { /* best-effort */ });
};

/* ---------- replayer ---------- */

/** Convert one stored sample into the quote shape the whole app expects. */
PD.R.toQuote = function (s, prev, close) {
  const [ts, ltp, bid, ask, atp, vol, oi, lastQty] = s;
  return {
    ltp,
    bid: bid > 0 ? bid : ltp,
    ask: ask > 0 ? ask : ltp,
    close: close > 0 ? close : ltp,
    open: PD.num(prev && prev.open),
    high: Math.max(PD.num(prev && prev.high), ltp),
    low: prev && prev.low > 0 ? Math.min(prev.low, ltp) : ltp,
    atp: atp > 0 ? atp : PD.num(prev && prev.atp),
    vol: vol > 0 ? vol : PD.num(prev && prev.vol),
    oi: oi > 0 ? oi : PD.num(prev && prev.oi),
    lastQty: PD.num(lastQty),
    ts,
    src: "replay",
  };
};

PD.R.start = async function (day, speed) {
  if (PD.R.active) return { ok: false, error: "already replaying" };
  if (PD.readonly) return { ok: false, error: "another tab runs the engine — replay there" };
  let rec;
  try {
    const got = await chrome.storage.local.get(PD.R.STORE_PREFIX + day);
    rec = got[PD.R.STORE_PREFIX + day];
  } catch (e) { rec = null; }
  if (!rec || !rec.syms || !Object.keys(rec.syms).length) {
    return { ok: false, error: "no recording for " + day };
  }
  // Flush any live recording before the world changes under it.
  await PD.R.flush();

  let t0 = Infinity, t1 = 0;
  for (const e of Object.values(rec.syms)) {
    if (e.s.length) { t0 = Math.min(t0, e.s[0][0]); t1 = Math.max(t1, e.s[e.s.length - 1][0]); }
  }
  rec.t0 = t0; rec.t1 = t1;
  PD.R.rec = rec;
  PD.R.speed = PD.R.SPEEDS.includes(speed) ? speed : PD.R.speed;

  /* ---- enter the sandbox ---- */
  PD.R._realState = PD.state;
  PD.R._realCache = PD.Q.cache;
  PD.R._bs = PD.B.s;
  PD.R._fs = PD.F.s;
  PD.R._origSave = PD.save;
  PD.R._origNow = Date.now;

  const fresh = PD.blankState();
  fresh.settings = Object.assign({}, PD.R._realState.settings, { paused: false });
  fresh.charges = PD.R._realState.charges;
  fresh.cash = fresh.settings.startingCapital;
  fresh.watchlist = Object.keys(rec.syms).map((k) => {
    const [exchange, tradingsymbol] = [k.split(":")[0], k.split(":").slice(1).join(":")];
    const w = (PD.R._realState.watchlist || []).find(
      (x) => `${x.exchange}:${x.tradingsymbol}` === k
    );
    return w || { exchange, tradingsymbol, lot_size: 1, instrument_type: "", name: "" };
  });
  PD.state = fresh;
  PD.Q.cache = {};
  PD.B.s = {};
  PD.F.s = {};
  if (PD.C && PD.C.stopTimer) PD.C.stopTimer();

  // Replay writes go to a scratch key; the real account key is never touched.
  PD.save = (() => {
    let t = null;
    return function () {
      clearTimeout(t);
      t = setTimeout(() => {
        try { chrome.storage.local.set({ [PD.R.RLIVE]: PD.state }); } catch (e) { /* ignore */ }
      }, 300);
    };
  })();

  // Virtual clock: the entire content-script world now lives at replay time,
  // so fills, market-hours checks, σ windows and event freshness all agree.
  PD.R.virtual = t0;
  Date.now = () => Math.floor(PD.R.virtual);

  PD.R.idx = {};
  for (const k of Object.keys(rec.syms)) {
    PD.R.idx[k] = 0;
    // Seed the cache so the panel prices immediately.
    const e = rec.syms[k];
    if (e.s.length) PD.Q.cache[k] = PD.R.toQuote(e.s[0], null, e.close);
  }

  PD.R.active = true;
  PD.R.playing = true;
  PD.R._lastWall = PD.R._origNow();
  PD.R._lastStatus = 0;
  PD.R.timer = setInterval(PD.R._drive, PD.R.TICK_MS);
  window.__pd_replayTimer = PD.R.timer;
  PD.R.pushStatus(true);
  PD.emit("replay-start", { day: rec.day, t0, t1 });
  PD.emit("positions");
  // Auto-frame: put the chart on 1-minute + the replay day (her Chart
  // Collector setRange formula), so the veil and the day line up on screen.
  try { PD.R.frameChart(t0, t1); } catch (e) { /* best-effort */ }
  return { ok: true, day: rec.day, t0, t1 };
};

PD.R._drive = function () {
  if (!PD.R.active) return;
  const wall = PD.R._origNow();
  const dt = Math.min(2000, wall - PD.R._lastWall);   // tab was asleep? don't lurch
  PD.R._lastWall = wall;
  // Heartbeat while paused, so the chart veil doesn't expire mid-think.
  if (wall - PD.R._lastStatus > 30000) PD.R.pushStatus(true);
  if (!PD.R.playing) return;
  const next = PD.R.virtual + dt * PD.R.speed;
  PD.R.stepTo(next);
  if (PD.R.virtual >= PD.R.rec.t1) {
    PD.R.playing = false;
    PD.emit("replay-tick", { done: true });
    PD.R.pushStatus(true);
  }
};

/** Advance the virtual clock to `v`, applying every sample on the way in
 * global time order — σ, CVD, OI and fills stay exactly as they were live. */
PD.R.stepTo = function (v) {
  const rec = PD.R.rec;
  if (!rec) return;
  v = Math.min(v, rec.t1);
  const changed = {};
  let guard = 0;
  for (;;) {
    // Find the earliest pending sample across instruments.
    let bestK = null, bestTs = Infinity;
    for (const [k, e] of Object.entries(rec.syms)) {
      const i = PD.R.idx[k];
      if (i < e.s.length && e.s[i][0] <= v && e.s[i][0] < bestTs) {
        bestTs = e.s[i][0]; bestK = k;
      }
    }
    if (!bestK) break;
    const e = rec.syms[bestK];
    const s = e.s[PD.R.idx[bestK]++];
    PD.R.virtual = s[0];
    const q = PD.R.toQuote(s, PD.Q.cache[bestK], e.close);
    PD.Q.cache[bestK] = q;
    changed[bestK] = q;
    try { PD.B.tick(bestK, q); } catch (er) { /* never break the replay */ }
    try { PD.F.tick(bestK, q); } catch (er) { /* ignore */ }
    try { PD.E.onTick(); } catch (er) { /* ignore */ }
    if (++guard > 500000) break;                       // hard stop, just in case
  }
  PD.R.virtual = v;
  if (Object.keys(changed).length) PD.emit("quotes", changed);
  PD.emit("replay-tick", {});
  PD.R.pushStatus(false);
};

/** Jump anywhere on the timeline. Backwards = rebuild from the open. */
PD.R.seek = function (v) {
  const rec = PD.R.rec;
  if (!PD.R.active || !rec) return;
  v = PD.clamp(v, rec.t0, rec.t1);
  if (v < PD.R.virtual) {
    // Rewind: reset the sandbox and replay forward to the target. This keeps
    // every accumulator honest — no σ or CVD from a future the replay hasn't
    // reached again yet.
    const keepCash = PD.state.settings.startingCapital;
    const fresh = PD.blankState();
    fresh.settings = PD.state.settings;
    fresh.charges = PD.state.charges;
    fresh.cash = keepCash;
    fresh.watchlist = PD.state.watchlist;
    PD.state = fresh;
    PD.Q.cache = {};
    PD.B.s = {};
    PD.F.s = {};
    for (const k of Object.keys(rec.syms)) PD.R.idx[k] = 0;
    PD.R.virtual = rec.t0;
  }
  PD.R.stepTo(v);
  PD.R.pushStatus(true);
  PD.emit("positions");
};

PD.R.setSpeed = function (s) {
  if (PD.R.SPEEDS.includes(s)) PD.R.speed = s;
  PD.R.pushStatus(true);
};

PD.R.toggle = function () {
  PD.R.playing = !PD.R.playing;
  PD.R._lastWall = PD.R._origNow();
  PD.R.pushStatus(true);
};

/** Next / previous zone-touch bookmark relative to the replay clock. */
PD.R.jumpBookmark = function (dir) {
  const bms = ((PD.R.rec && PD.R.rec.bookmarks) || []).slice().sort((a, b) => a.ts - b.ts);
  if (!bms.length) return;
  const LEAD = 90 * 1000;   // land a little before the touch, not on it
  let target = null;
  if (dir > 0) target = bms.find((b) => b.ts - LEAD > PD.R.virtual + 1000);
  else {
    for (const b of bms) if (b.ts - LEAD < PD.R.virtual - 2000) target = b;
  }
  if (target) PD.R.seek(target.ts - LEAD);
};

/** Publish replay status for the chart veil (throttled unless forced). */
PD.R.pushStatus = function (force) {
  const wall = PD.R._origNow ? PD.R._origNow() : Date.now();
  if (!force && wall - PD.R._lastStatus < 1000) return;
  PD.R._lastStatus = wall;
  try {
    chrome.storage.local.set({
      [PD.R.RKEY]: {
        active: PD.R.active,
        playing: PD.R.playing,
        ts: PD.R.virtual,
        day: PD.R.rec ? PD.R.rec.day : "",
        t0: PD.R.rec ? PD.R.rec.t0 : 0,
        t1: PD.R.rec ? PD.R.rec.t1 : 0,
        at: wall,
      },
    });
  } catch (e) { /* ignore */ }
};

PD.R.sessionSummary = function () {
  const trades = (PD.state.trades || []).length;
  try {
    // Mark-to-market: closed trips AND open positions, like a real P&L line.
    const pnl = PD.E.summary().netPnl;
    const trips = PD.S ? PD.S.roundTrips().length : 0;
    return { trades, trips, pnl };
  } catch (e) {
    return { trades, trips: 0, pnl: 0 };
  }
};

PD.R.exit = async function () {
  if (!PD.R.active) return;
  const summary = PD.R.sessionSummary();
  const day = PD.R.rec ? PD.R.rec.day : "";

  clearInterval(PD.R.timer);
  PD.R.timer = null;
  window.__pd_replayTimer = null;
  PD.R.active = false;
  PD.R.playing = false;
  PD.R.rec = null;

  /* ---- restore the real world, in reverse order of entry ---- */
  Date.now = PD.R._origNow;
  PD.save = PD.R._origSave;
  PD.state = PD.R._realState;
  PD.Q.cache = PD.R._realCache;
  PD.B.s = PD.R._bs;
  PD.F.s = PD.R._fs;
  if (PD.C && PD.C.a && PD.C.startTimer) PD.C.startTimer();

  try {
    await chrome.storage.local.set({ [PD.R.RKEY]: { active: false, at: Date.now() } });
    await chrome.storage.local.remove(PD.R.RLIVE);
    // Log the practice session so progress is visible over time.
    const got = await chrome.storage.local.get(PD.R.RLOG);
    const log = Array.isArray(got[PD.R.RLOG]) ? got[PD.R.RLOG] : [];
    log.unshift(Object.assign({ day, at: Date.now() }, summary));
    await chrome.storage.local.set({ [PD.R.RLOG]: log.slice(0, 20) });
  } catch (e) { /* ignore */ }

  PD.emit("replay-exit", summary);
  PD.emit("positions");
  PD.emit("quotes", {});
  return summary;
};
