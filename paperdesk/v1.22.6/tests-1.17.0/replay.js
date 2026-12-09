/* Tests for the session recorder + replayer: recording discipline, storage
 * shape, and the replay sandbox (isolation, virtual clock, fills against
 * recorded ticks, seek semantics, clean exit). */

const fs = require("fs");
const path = require("path");
const vm = require("vm");
const root = path.join(__dirname, "..");

let pass = 0, fail = 0;
const near = (a, b, tol = 0.02) => Math.abs(a - b) <= tol;
function ok(name, cond, extra) {
  if (cond) { pass++; console.log(`  ok   ${name}`); }
  else { fail++; console.log(`  FAIL ${name}${extra ? "  → " + extra : ""}`); }
}
function eq(name, got, want, tol) { ok(name, near(got, want, tol), `got ${got}, want ${want}`); }

/* In-memory chrome.storage.local that behaves like the real one. */
const store = {};
const storage = {
  get: async (k) => {
    if (k == null) return { ...store };
    if (Array.isArray(k)) {
      const o = {};
      for (const key of k) if (key in store) o[key] = store[key];
      return o;
    }
    return k in store ? { [k]: store[k] } : {};
  },
  set: async (o) => { Object.assign(store, JSON.parse(JSON.stringify(o))); },
  remove: async (k) => { delete store[k]; },
};

const sb = {
  console, Date, Math, JSON, Number, Set, Object, Array, Infinity, isFinite, Promise,
  setTimeout, clearTimeout, setInterval, clearInterval, parseFloat, parseInt,
  location: { origin: "https://kite.zerodha.com" },
  document: { cookie: "", hidden: false, querySelectorAll: () => [] },
  fetch: async () => { throw new Error("offline"); },
  chrome: { storage: { local: storage, onChanged: { addListener: () => {} } }, runtime: { id: "pdtestextensionid0000000000000", sendMessage: async () => ({ ok: false }) } },
};
sb.postMessage = () => {};
sb.window = sb;
vm.createContext(sb);
for (const f of ["core.js", "charges.js", "quotes.js", "engine.js", "bands.js", "flow.js", "chain.js", "replay.js", "hold.js", "stats.js"]) {
  vm.runInContext(fs.readFileSync(path.join(root, "src", f), "utf8"), sb, { filename: f });
}
const PD = sb.PD;
const realNow = Date.now.bind(Date);
PD.save = () => {};
PD.state = PD.blankState();
PD.state.settings.enforceHours = false;
PD.state.settings.realistic = false;
PD.state.settings.startingCapital = 1000000; // the replay sandbox starts from this
PD.state.cash = 1000000;

const K = "NFO:NIFTY25AUGFUT";

(async () => {
  console.log("\nrecorder discipline");
  {
    PD.R.inSession = () => true; // pin the market-hours gate open for tests
    PD.readonly = false;
    const q = (ltp, vol) => ({ ltp, bid: ltp - 0.05, ask: ltp + 0.05, close: 24300, atp: 24380, vol, oi: 100000, lastQty: 25 });
    PD.R.onQuotes({ [K]: q(24400, 1000) });
    PD.R.onQuotes({ [K]: q(24401, 1100) });          // < 1s later — throttled away
    ok("one sample per second per instrument", PD.R.buf[K].length === 1, String(PD.R.buf[K] && PD.R.buf[K].length));
    PD.R.lastSample[K] = realNow() - 1500;
    PD.R.onQuotes({ [K]: q(24402, 1200) });
    ok("next sample lands after the gap", PD.R.buf[K].length === 2);
    eq("sample keeps the tick fields", PD.R.buf[K][1][1], 24402);

    // Chain strikes never recorded.
    PD.C.quiet.add("NFO:NIFTY25AUG24400CE");
    PD.R.onQuotes({ "NFO:NIFTY25AUG24400CE": q(120, 500) });
    ok("chain strikes are not recorded", !PD.R.buf["NFO:NIFTY25AUG24400CE"]);
    PD.C.quiet.clear();

    // Read-only tabs never record.
    PD.readonly = true;
    PD.R.lastSample[K] = 0;
    const before = PD.R.buf[K].length;
    PD.R.onQuotes({ [K]: q(24405, 1300) });
    ok("read-only tabs don't record", PD.R.buf[K].length === before);
    PD.readonly = false;

    // Zone alerts become bookmarks.
    PD.R.onZoneAlert({ key: K, zone: "buy", z: -2.2 });
    ok("zone alerts logged as bookmarks", PD.R.bookmarks.length === 1 && PD.R.bookmarks[0].zone === "buy");
  }

  console.log("\nflush + prune");
  {
    // Pad to the 5-sample minimum for a symbol to be persisted.
    while (PD.R.buf[K].length < 6) {
      PD.R.lastSample[K] = 0;
      PD.R.onQuotes({ [K]: { ltp: 24400 + PD.R.buf[K].length, bid: 1, ask: 1, close: 24300, atp: 24380, vol: 2000 + PD.R.buf[K].length, oi: 1, lastQty: 1 } });
    }
    await PD.R.flush();
    const key = PD.R.STORE_PREFIX + PD.R.bufDay;
    ok("flush writes the day under its own key", !!store[key] && !!store[key].syms[K]);
    ok("flush keeps bookmarks", store[key].bookmarks.length === 1);
    ok("close price stored per instrument", store[key].syms[K].close === 24300);

    for (let i = 1; i <= 7; i++) store[`pd_rec_2026-07-0${i}`] = { day: `2026-07-0${i}`, at: 1, syms: { x: { close: 1, s: [[1, 1, 0, 0, 0, 0, 0, 0]] } } };
    await PD.R.prune();
    const days = Object.keys(store).filter((k) => k.startsWith("pd_rec_"));
    ok(`prune keeps only ${PD.R.KEEP_DAYS} days`, days.length === PD.R.KEEP_DAYS, JSON.stringify(days));
    ok("prune drops the oldest first", !days.includes("pd_rec_2026-07-01"));
  }

  console.log("\nreplay: enter the sandbox");
  const DAY = "2026-08-14";
  let T0;
  {
    // Hand-build a recording: one future, price walks 24400 → dips → recovers.
    T0 = Date.parse(`${DAY}T04:00:00Z`); // 09:30 IST
    const s = [];
    let vol = 10000;
    const pricePath = [];
    for (let i = 0; i < 600; i++) {                     // 10 minutes of 1s ticks
      const p = 24400 - Math.min(i, 200) * 0.1 + Math.max(0, i - 200) * 0.08;
      pricePath.push(p);
      vol += 40;
      s.push([T0 + i * 1000, Math.round(p * 20) / 20, Math.round(p * 20) / 20 - 0.1, Math.round(p * 20) / 20 + 0.1, 24390, vol, 500000 + i * 100, 40]);
    }
    store[PD.R.STORE_PREFIX + DAY] = {
      day: DAY, at: realNow(),
      syms: { [K]: { close: 24350, s } },
      bookmarks: [{ ts: T0 + 200 * 1000, key: K, zone: "buy", z: -2.1 }],
    };

    const realState = PD.state;
    realState.cash = 777777;                            // marker to prove isolation
    const r = await PD.R.start(DAY, 10);
    ok("replay starts", r.ok, JSON.stringify(r));
    ok("virtual clock pinned to the session open", Math.abs(Date.now() - T0) < 1500, String(Date.now() - T0));
    ok("sandbox state swapped in", PD.state !== realState);
    ok("real account untouched", realState.cash === 777777);
    ok("watchlist mirrors the recording", PD.state.watchlist.length === 1 && PD.state.watchlist[0].tradingsymbol === "NIFTY25AUGFUT");
    ok("cache seeded from the first sample", PD.Q.cache[K] && near(PD.Q.cache[K].ltp, 24400, 0.2));
    ok("live ticks are ignored during replay", PD.Q.onTicks([{ token: 1, ltp: 99999 }]) === 0);
    PD.R.playing = false; // drive manually from here
  }

  console.log("\nreplay: stepping and trading");
  {
    PD.R.stepTo(T0 + 60 * 1000);                        // one minute in
    eq("virtual clock advanced", Date.now(), T0 + 60000, 10);
    ok("prices came from the recording", near(PD.Q.cache[K].ltp, 24400 - 60 * 0.1, 0.3), String(PD.Q.cache[K].ltp));
    ok("bands accumulated from replayed ticks", PD.B.s[K] && PD.B.s[K].W > 0);
    ok("flow accumulated from replayed ticks", PD.F.s[K] && PD.F.s[K].prevVol > 0);

    // Buy the dip mid-replay; the fill must use the replayed price and time.
    PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75 });
    const pos = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
    ok("order fills against replayed prices", pos && pos.qty === 75 && near(pos.avgPrice, PD.Q.cache[K].ltp, 0.5), JSON.stringify(pos && { q: pos.qty, a: pos.avgPrice }));
    ok("fill timestamped in replay time, not tonight", Math.abs(PD.state.trades[0].ts - Date.now()) < 5000, String(PD.state.trades[0].ts));

    // A resting stop below triggers as the replayed dip deepens.
    PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "SELL", type: "SL-M", trigger: 24384, qty: 75, lotSize: 75 });
    PD.R.stepTo(T0 + 200 * 1000);                       // bottom of the dip (24380)
    const flat = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
    ok("stop-loss triggers off replayed ticks", !flat || flat.qty === 0, JSON.stringify(flat && flat.qty));
    ok("session summary counts the trip", PD.R.sessionSummary().trips === 1, JSON.stringify(PD.R.sessionSummary()));
  }

  console.log("\nreplay: seek");
  {
    const volBefore = PD.Q.cache[K].vol;
    PD.R.seek(T0 + 400 * 1000);                         // forward
    ok("forward seek applies every intermediate sample", PD.Q.cache[K].vol > volBefore && near(PD.Q.cache[K].vol, 10000 + 401 * 40, 45), String(PD.Q.cache[K].vol));

    PD.R.seek(T0 + 100 * 1000);                         // backward → rebuild
    eq("backward seek rewinds the clock", Date.now(), T0 + 100000, 10);
    ok("backward seek resets the session (no trades from the future)", PD.state.trades.length === 0);
    ok("backward seek rebuilds volume from the open", near(PD.Q.cache[K].vol, 10000 + 101 * 40, 45), String(PD.Q.cache[K].vol));
    ok("σ accumulators rebuilt, not stale", PD.B.s[K].prevVol === PD.Q.cache[K].vol);
  }

  console.log("\nreplay: bookmarks");
  {
    PD.R.jumpBookmark(1);
    // bookmark at +200s, landing ~90s before it
    eq("jump lands just before the zone touch", Date.now(), T0 + (200 - 90) * 1000, 15000);
  }

  console.log("\nreplay: status + veil plumbing");
  {
    PD.R.pushStatus(true);
    const st = store[PD.R.RKEY];
    ok("status published for the chart veil", st && st.active === true && st.day === DAY, JSON.stringify(st));
    // NOTE: the bridge runs in the chart frame with the REAL clock; inside this
    // test the sandbox's virtual clock is patched onto the shared Date object,
    // so feed it timestamps relative to Date.now() as the bridge would see it.
    const bridge = require(path.join(root, "src", "chart-bridge.js"));
    const rp = bridge.replayFrom({ active: true, at: Date.now(), ts: 5, day: DAY, playing: true });
    ok("bridge passes a fresh replay status", rp.active === true && rp.day === DAY);
    ok("bridge drops a stale replay status", bridge.replayFrom({ active: true, at: Date.now() - 10 * 60000 }).active === false);
    ok("bridge treats missing status as inactive", bridge.replayFrom(null).active === false);

    // Replay stamps everything with the VIRTUAL clock. The bridge must judge
    // freshness against that clock, or every replay snapshot looks ancient.
    const vNow = Date.now(); // patched → replay time
    const stateLike = {
      flowSnap: { NIFTY25AUGFUT: { series: [{ m: 1, c: 1 }], at: vNow - 10000 } },
      oiSnap: { NIFTY25AUGFUT: { oi: 100, at: vNow - 10000 } },
      zoneEvents: [{ symbol: "NIFTY25AUGFUT", ts: vNow - 30 * 60000, price: 1, zone: "buy", z: -2 }],
      flowEvents: [{ symbol: "NIFTY25AUGFUT", kind: "print", ts: vNow - 30 * 60000, price: 1, side: "buy", qty: 9 }],
    };
    ok("flow snapshot fresh by the replay clock", !!bridge.flowSnapFrom(stateLike, vNow).NIFTY25AUGFUT);
    ok("flow snapshot stale 40h later on the wall clock", !bridge.flowSnapFrom(stateLike, vNow + 40 * 3600000).NIFTY25AUGFUT);
    ok("OI HUD fresh by the replay clock", !!bridge.oiSnapFrom(stateLike, vNow).NIFTY25AUGFUT);
    ok("zone markers pass by the replay clock", bridge.eventsFrom(stateLike, vNow).length === 1);
    ok("zone markers dropped against the wall clock", bridge.eventsFrom(stateLike, vNow + 40 * 3600000).length === 0);
    ok("flow markers pass by the replay clock", bridge.flowEventsFrom(stateLike, vNow).length === 1);
  }

  console.log("\nreplay: exit restores the world");
  {
    // Leave a marker trade in the sandbox, then exit.
    PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75 });
    const summary = await PD.R.exit();
    ok("exit reports the practice session", summary && summary.trades >= 1, JSON.stringify(summary));
    ok("real clock restored", Math.abs(Date.now() - realNow()) < 1500, String(Date.now() - realNow()));
    ok("real account restored", PD.state.cash === 777777);
    ok("replay trades stayed out of the real account", PD.state.trades.length === 0);
    ok("veil flag cleared", store[PD.R.RKEY] && store[PD.R.RKEY].active === false);
    ok("scratch state removed", !(PD.R.RLIVE in store));
    ok("practice log written", Array.isArray(store[PD.R.RLOG]) && store[PD.R.RLOG][0].day === DAY);
    ok("replay flag down — live ticks accepted again", PD.R.active === false);
  }

  console.log("\n1× real-pace math");
  {
    // At speed 1 the virtual clock advances exactly with the wall clock.
    ok("1× is an allowed speed", PD.R.SPEEDS.includes(1), JSON.stringify(PD.R.SPEEDS));
    const r2 = await PD.R.start(DAY, 1);
    ok("restart for pace test", r2.ok);
    PD.R.playing = true;
    const v0 = PD.R.virtual;
    PD.R._lastWall = realNow() - 500;                    // pretend 500ms of wall time passed
    PD.R._drive();
    eq("500ms wall at 1× advances 500ms of session", PD.R.virtual - v0, 500, 60);
    PD.R.playing = true;
    PD.R.speed = 20;
    PD.R._lastWall = realNow() - 500;
    PD.R._drive();
    ok("same wall time at 20× advances 20× further", PD.R.virtual - v0 > 10000, String(PD.R.virtual - v0));
    await PD.R.exit();
  }

  console.log("\ncoarse import: candle → tick synthesis");
  {
    const t0 = Date.parse("2026-08-14T03:45:00Z"); // 09:15 IST
    const candles = [
      [t0, 24400, 24410, 24395, 24408, 4000, 500000],           // green: O L H C
      [t0 + 60000, 24408, 24412, 24390, 24392, 6000, 501000],   // red:   O H L C
      ["2026-08-14T03:47:00+0530", 24392, 24398, 24391, 24397, 2000, 501500], // string ts parses
    ];
    const s = PD.R.synthFromCandles(candles);
    ok("four steps per candle", s.length === 12, String(s.length));
    ok("green candle walks O→L→H→C", s[0][1] === 24400 && s[1][1] === 24395 && s[2][1] === 24410 && s[3][1] === 24408,
      JSON.stringify(s.slice(0, 4).map((x) => x[1])));
    ok("red candle walks O→H→L→C", s[4][1] === 24408 && s[5][1] === 24412 && s[6][1] === 24390 && s[7][1] === 24392,
      JSON.stringify(s.slice(4, 8).map((x) => x[1])));
    ok("steps spaced inside the minute", s[1][0] - s[0][0] === 15000 && s[4][0] - s[0][0] === 60000);
    ok("cumulative volume is monotonic and exact",
      s.every((x, i) => i === 0 || x[5] >= s[i - 1][5]) && s[7][5] === 10000, String(s[7][5]));
    ok("running VWAP lands between the extremes", s[3][4] > 24395 && s[3][4] < 24410, String(s[3][4]));
    ok("OI carried through", s[5][6] === 501000);
    ok("synthetic book straddles the price", s[0][2] < s[0][1] && s[0][3] > s[0][1]);
  }

  console.log("\ncoarse import: bookmarks + storage discipline");
  {
    // A path that grinds far below a flat VWAP must produce a buy-zone bookmark.
    const t0 = Date.parse("2026-08-14T04:00:00Z");
    const s = [];
    let vol = 0;
    for (let i = 0; i < 300; i++) {
      // tight around 24400 first (small σ), then a hard 60-point flush
      const p = i < 220 ? 24400 + (i % 3) - 1 : 24400 - (i - 220) * 0.75;
      vol += 100;
      s.push([t0 + i * 15000, p, p - 0.05, p + 0.05, 24400, vol, 0, 100]);
    }
    const bms = PD.R.bookmarksFrom(s, K);
    ok("flush below VWAP becomes a buy bookmark", bms.length >= 1 && bms[0].zone === "buy" && bms[0].z <= -2,
      JSON.stringify(bms));

    // importDay end-to-end with the fetch mocked.
    PD.Q.keyToken[K] = 13368834;
    PD.R.fetchCandles = async () => ({
      ok: true,
      candles: Array.from({ length: 100 }, (_, i) =>
        [Date.parse("2026-08-13T03:45:00Z") + i * 60000, 24400 + i, 24405 + i, 24395 + i, 24402 + i, 3000, 100000]),
    });
    const imp = await PD.R.importDay(K, "2026-08-13");
    ok("import succeeds", imp.ok && imp.coarse, JSON.stringify(imp));
    const rec = store["pd_rec_2026-08-13"];
    ok("imported day stored and flagged coarse", rec && rec.coarse === true && rec.syms[K].s.length === 400);
    ok("coarse flag surfaces in the list", (await PD.R.listRecordings()).find((x) => x.day === "2026-08-13").coarse === true);

    ok("weekends refused", !(await PD.R.importDay(K, "2026-08-16")).ok);
    ok("bad date refused", !(await PD.R.importDay(K, "yesterday")).ok);

    // A real tick recording must never be clobbered by a coarse import.
    store["pd_rec_2026-08-12"] = { day: "2026-08-12", at: 1, syms: { [K]: { close: 1, s: [[1, 1, 0, 0, 0, 0, 0, 0]] } } };
    const guard = await PD.R.importDay(K, "2026-08-12");
    ok("real recordings protected from coarse overwrite", !guard.ok && /real tick recording/.test(guard.error), guard.error);
    ok("the real recording is intact", store["pd_rec_2026-08-12"].syms[K].s.length === 1);
  }

  console.log("\ncoarse import: replays through the same engine");
  {
    const r = await PD.R.start("2026-08-13", 20);
    ok("imported day replays", r.ok, JSON.stringify(r));
    PD.R.playing = false;
    PD.R.stepTo(r.t0 + 10 * 60000);
    ok("synthetic prices flow through the cache", PD.Q.cache[K] && PD.Q.cache[K].ltp > 24400, String(PD.Q.cache[K] && PD.Q.cache[K].ltp));
    ok("source marked replay", PD.Q.cache[K].src === "replay");

    /* Regression: with market-hours enforcement ON, the hours check must read
     * the REPLAY clock (a Thursday morning), not the machine's clock (which in
     * the field was a Saturday evening — every replay order got rejected). */
    PD.state.settings.enforceHours = true;
    ok("replayed weekday morning counts as market open", PD.E.marketOpen() === true,
      "istNow=" + PD.E.istNow().toISOString());
    const o = PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75 });
    ok("orders fill in replay even with hours enforced", o && o.status === "COMPLETE", JSON.stringify(o && { s: o.status, m: o.message }));
    PD.state.settings.enforceHours = false;

    await PD.R.exit();
    ok("exit clean after coarse replay", PD.R.active === false && Math.abs(Date.now() - realNow()) < 1500);
  }

  console.log("\nchart-dataSet import (her Chart Collector formula, in-extension)");
  {
    // Symbol resolution against the instrument dumps.
    PD.Inst.loaded = {
      NFO: [{ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "NFO-FUT", lot_size: 75 }],
      NSE: [
        { exchange: "NSE", tradingsymbol: "INFY", segment: "NSE", lot_size: 1 },
        { exchange: "NSE", tradingsymbol: "NIFTY 50", segment: "INDICES", lot_size: 1 },
      ],
    };
    ok("chart symbol resolves to our quote key", PD.R.resolveChartSymbol("NIFTY25AUGFUT").key === K);
    ok("lowercase + EXCH: prefix both handled", PD.R.resolveChartSymbol("nse:infy").key === "NSE:INFY");
    const idx = PD.R.resolveChartSymbol("NIFTY 50");
    ok("index chart refused with a helpful Hinglish error", idx && /index ka chart/.test(idx.error), JSON.stringify(idx));
    ok("unknown symbol → null", PD.R.resolveChartSymbol("WHATEVER") === null);

    // Bar spacing sanity.
    const mins = (t, n, step) => Array.from({ length: n }, (_, i) => [t + i * step, 24400, 24410, 24390, 24405, 3000, 0]);
    ok("median spacing of 1-min bars is 60s", PD.R.barSpacing(mins(0, 50, 60000)) === 60000);
    ok("median spacing of 5-min bars is 300s", PD.R.barSpacing(mins(0, 50, 300000)) === 300000);
    ok("spacing of nothing is 0", PD.R.barSpacing([]) === 0);
  }
  {
    /* importFromChart end-to-end with the RPC stubbed: the chart holds
     * Wed 12th (protected: real ticks exist), Thu 13th + Fri 14th (import),
     * Sat 15th (weekend — skip), plus off-hours and fragment bars. */
    const day = (d, n) => {
      const t0 = Date.parse(`2026-08-${d}T03:45:00Z`); // 09:15 IST
      return Array.from({ length: n }, (_, i) => [t0 + i * 60000, 24400 + (i % 9), 24408 + (i % 9), 24396 + (i % 9), 24404 + (i % 9), 3000, 100000 + i]);
    };
    const offHours = [[Date.parse("2026-08-13T02:00:00Z"), 24000, 24001, 23999, 24000, 10, 0]]; // 07:30 IST — filtered
    const bars = [].concat(day("12", 80), offHours, day("13", 120), day("14", 120), day("15", 90));

    const calls = [];
    PD.R._chartRpc = async (payload) => {
      calls.push(payload.kind);
      return { ok: true, kind: "collect", symbol: "NIFTY25AUGFUT", bars };
    };
    delete store["pd_rec_2026-08-13"]; // older test data — start clean
    delete store["pd_rec_2026-08-14"];

    const r = await PD.R.importFromChart();
    ok("import succeeds without any network call", r.ok && r.key === K, JSON.stringify(r.ok ? r.days : r));
    ok("already-1-minute chart needs no frame request", calls.join(",") === "collect", calls.join(","));
    const okDays = (r.days || []).filter((d) => d.ok).map((d) => d.day);
    ok("both full weekdays imported", okDays.join(",") === "2026-08-13,2026-08-14", okDays.join(","));
    ok("weekend bars never become a day", !store["pd_rec_2026-08-15"]);
    ok("real tick recording survives the sweep",
      store["pd_rec_2026-08-12"].syms[K].s.length === 1 &&
        r.days.some((d) => d.day === "2026-08-12" && !d.ok && /real tick/.test(d.error)),
      JSON.stringify(r.days.find((d) => d.day === "2026-08-12")));
    ok("off-hours bar filtered out",
      store["pd_rec_2026-08-13"].syms[K].s.every((s) => s[1] > 24300),
      "pre-open bar leaked into the day");
    ok("imported days flagged coarse", store["pd_rec_2026-08-13"].coarse === true && store["pd_rec_2026-08-14"].coarse === true);
    ok("zone bookmarks re-derived for imported days", Array.isArray(store["pd_rec_2026-08-13"].bookmarks));
  }
  {
    // Chart on 5-minute: one frame request, then a fresh 1-minute collect.
    const fine = Array.from({ length: 120 }, (_, i) =>
      [Date.parse("2026-08-13T03:45:00Z") + i * 60000, 24400, 24410, 24390, 24405, 3000, 0]);
    const coarse5 = Array.from({ length: 60 }, (_, i) =>
      [Date.parse("2026-08-13T03:45:00Z") + i * 300000, 24400, 24420, 24380, 24410, 15000, 0]);
    const calls = [];
    PD.R._chartRpc = async (payload) => {
      calls.push(payload.kind);
      if (payload.kind === "frame") return { ok: true, kind: "frame" };
      return { ok: true, kind: "collect", symbol: "NIFTY25AUGFUT", bars: calls.includes("frame") ? fine : coarse5 };
    };
    const r = await PD.R.importFromChart();
    ok("5-minute chart auto-switched to 1m then re-read", r.ok && calls.join(",") === "collect,frame,collect", calls.join(","));

    // And when the chart refuses to change, the error says what to do.
    PD.R._chartRpc = async (payload) =>
      payload.kind === "frame" ? { ok: false, error: "nope" } : { ok: true, kind: "collect", symbol: "NIFTY25AUGFUT", bars: coarse5 };
    const bad = await PD.R.importFromChart();
    ok("stuck-on-5m chart gets an honest Hinglish error", !bad.ok && /1-minute|1m/.test(bad.error), bad.error);

    // Unknown chart symbol: tell her what we saw.
    PD.R._chartRpc = async () => ({ ok: true, kind: "collect", symbol: "BANKNIFTY-XYZ", bars: fine });
    const unk = await PD.R.importFromChart();
    ok("unknown symbol error carries the symbol seen", !unk.ok && /BANKNIFTY-XYZ/.test(unk.error), unk.error);

    // During a replay, the import waits its turn.
    PD.R.active = true;
    const busy = await PD.R.importFromChart();
    PD.R.active = false;
    ok("import refused while a replay runs", !busy.ok && /exit/.test(busy.error), busy.error);
  }
  {
    /* The imported OI must drive the whole OI read in replay: oiChange,
     * the four-quadrant regime, and the HUD snapshot — on the replay clock.
     * Import a day where price grinds up while OI builds → long buildup. */
    const t0 = Date.parse("2026-08-13T03:45:00Z"); // Thursday 09:15 IST
    const bars = Array.from({ length: 120 }, (_, i) =>
      [t0 + i * 60000, 24400 + i * 2, 24406 + i * 2, 24398 + i * 2, 24404 + i * 2, 3000, 5000000 + i * 25000]);
    PD.R._chartRpc = async (p) => (p.kind === "collect"
      ? { ok: true, kind: "collect", symbol: "NIFTY25AUGFUT", bars }
      : { ok: true, kind: "frame" });
    delete store["pd_rec_2026-08-13"];
    const imp = await PD.R.importFromChart();
    ok("OI-bearing day imports", imp.ok, JSON.stringify(imp));

    const r = await PD.R.start("2026-08-13", 20);
    PD.R.playing = false;
    PD.R.stepTo(r.t0 + 25 * 60000);
    const oc = PD.B.oiChange(K);
    ok("imported OI reaches the band engine in replay", oc && oc.oi > 5000000 && oc.delta > 0, JSON.stringify(oc));
    const reg = PD.B.regime(K);
    ok("price↑ + OI↑ reads as long buildup on the replay clock",
      reg && reg.label === "long buildup" && reg.tone === "up", JSON.stringify(reg));
    ok("OI HUD snapshot written with the regime label",
      PD.state.oiSnap && PD.state.oiSnap["NIFTY25AUGFUT"] && PD.state.oiSnap["NIFTY25AUGFUT"].label === "long buildup",
      JSON.stringify(PD.state.oiSnap));
    await PD.R.exit();
  }

  console.log(`\n${pass} passed, ${fail} failed\n`);
  process.exit(fail ? 1 : 0);
})();
