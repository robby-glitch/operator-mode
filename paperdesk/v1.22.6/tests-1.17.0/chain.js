/* Tests for the option-chain engine: Black-76 pricing / IV round-trips,
 * Greeks sanity, chain construction from the instrument dump, PCR, max pain,
 * OI walls, ΔOI baselines, portfolio Greeks and the chart snapshot. */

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

const sb = {
  console, Date, Math, JSON, Number, Set, Object, Array, Infinity, isFinite, Promise,
  setTimeout, clearTimeout, setInterval, clearInterval, parseFloat, parseInt,
  location: { origin: "https://kite.zerodha.com" },
  document: { cookie: "", hidden: false, querySelectorAll: () => [] },
  fetch: async () => { throw new Error("offline"); },
  chrome: { storage: { local: { get: async () => ({}), set: async () => {} } }, runtime: { id: "pdtestextensionid0000000000000", sendMessage: async () => ({ ok: false }) } },
};
sb.postMessage = () => {};
sb.window = sb;
vm.createContext(sb);
for (const f of ["core.js", "charges.js", "quotes.js", "engine.js", "bands.js", "flow.js", "chain.js", "replay.js", "hold.js", "stats.js"]) {
  vm.runInContext(fs.readFileSync(path.join(root, "src", f), "utf8"), sb, { filename: f });
}
const PD = sb.PD;
PD.save = () => {};
PD.state = PD.blankState();
PD.state.settings.enforceHours = false;
PD.state.settings.realistic = false;

console.log("\nBlack-76 pricing");
{
  // ATM call, F=K=24000, iv 14%, 10 trading days ≈ 0.0384y: ≈ F·σ·√T·0.3989
  const T = 14 / 365;
  const c = PD.C.bsPrice(24000, 24000, T, 0.14, true);
  const p = PD.C.bsPrice(24000, 24000, T, 0.14, false);
  eq("ATM call ≈ 0.3989·F·σ·√T", c, 0.3989 * 24000 * 0.14 * Math.sqrt(T), 3);
  eq("ATM put = ATM call (r=0)", p, c, 0.01);
  // Put-call parity: C − P = F − K
  const c2 = PD.C.bsPrice(24200, 24000, T, 0.14, true);
  const p2 = PD.C.bsPrice(24200, 24000, T, 0.14, false);
  eq("put-call parity holds", c2 - p2, 200, 0.05);
  ok("deep ITM call ≥ intrinsic", PD.C.bsPrice(24000, 20000, T, 0.14, true) >= 3999.9);
  eq("zero time → intrinsic", PD.C.bsPrice(24000, 23500, 0, 0.14, true), 500, 0.001);
}

console.log("\nIV round-trip");
{
  const T = 7 / 365;
  for (const [K, iv, isCall] of [[24000, 0.12, true], [24500, 0.18, true], [23500, 0.22, false], [24000, 0.35, false]]) {
    const price = PD.C.bsPrice(24100, K, T, iv, isCall);
    const got = PD.C.bsIv(price, 24100, K, T, isCall);
    eq(`iv(${(iv * 100).toFixed(0)}%) recovered for K=${K} ${isCall ? "CE" : "PE"}`, got, iv, 0.002);
  }
  ok("premium below intrinsic → iv 0", PD.C.bsIv(50, 24100, 23500, 7 / 365, true) === 0);
  ok("no price → iv 0", PD.C.bsIv(0, 24100, 24000, 7 / 365, true) === 0);
}

console.log("\nGreeks sanity");
{
  const T = 7 / 365;
  const g = PD.C.bsGreeks(24000, 24000, T, 0.14, true);
  eq("ATM call delta ≈ 0.5", g.delta, 0.5, 0.02);
  ok("gamma positive", g.gamma > 0);
  ok("theta negative", g.theta < 0);
  ok("vega positive", g.vega > 0);
  const gp = PD.C.bsGreeks(24000, 24000, T, 0.14, false);
  eq("ATM put delta ≈ −0.5", gp.delta, -0.5, 0.02);
  eq("put gamma = call gamma", gp.gamma, g.gamma, 1e-9);
  const itm = PD.C.bsGreeks(24000, 22000, T, 0.14, true);
  ok("deep ITM call delta → 1", itm.delta > 0.95, String(itm.delta));
}

console.log("\nchain construction from the dump");
const mkRows = () => {
  const rows = [];
  for (let k = 23000; k <= 25000; k += 100) {
    for (const t of ["CE", "PE"]) {
      rows.push({ instrument_token: k * 10 + (t === "CE" ? 1 : 2), tradingsymbol: `NIFTY25AUG${k}${t}`, name: "NIFTY", exchange: "NFO", lot_size: 75, instrument_type: t, expiry: "2026-08-27", strike: k });
      rows.push({ instrument_token: k * 10 + (t === "CE" ? 3 : 4), tradingsymbol: `NIFTY25SEP${k}${t}`, name: "NIFTY", exchange: "NFO", lot_size: 75, instrument_type: t, expiry: "2026-09-24", strike: k });
    }
  }
  rows.push({ instrument_token: 999, tradingsymbol: "NIFTY25AUGFUT", name: "NIFTY", exchange: "NFO", lot_size: 75, instrument_type: "FUT", expiry: "2026-08-27", strike: 0 });
  rows.push({ instrument_token: 998, tradingsymbol: "NIFTY25SEPFUT", name: "NIFTY", exchange: "NFO", lot_size: 75, instrument_type: "FUT", expiry: "2026-09-24", strike: 0 });
  rows.push({ instrument_token: 42, tradingsymbol: "RELIANCE25AUGFUT", name: "RELIANCE", exchange: "NFO", lot_size: 250, instrument_type: "FUT", expiry: "2026-08-27", strike: 0 });
  return rows;
};
{
  const rows = mkRows();
  const exps = PD.C.expiriesFor(rows, "NIFTY", "2026-08-14");
  ok("expiries sorted soonest first", exps.length === 2 && exps[0] === "2026-08-27", JSON.stringify(exps));
  ok("past expiries dropped", PD.C.expiriesFor(rows, "NIFTY", "2026-12-01").length === 0);
  const { strikes, step } = PD.C.strikesFor(rows, "NIFTY", "2026-08-27");
  ok("strikes collected", strikes.length === 21);
  eq("strike step inferred", step, 100);
  const fut = PD.C.futureFor(rows, "NIFTY", "2026-08-14");
  ok("nearest future chosen", fut && fut.tradingsymbol === "NIFTY25AUGFUT", JSON.stringify(fut));
  const win = PD.C.windowAround(strikes, 24010, 3);
  ok("window centred on ATM", win.length === 7 && win[3] === 24000, JSON.stringify(win));
  const winEdge = PD.C.windowAround(strikes, 22000, 3);
  ok("window clamps at the edge", winEdge[0] === 23000 && winEdge.length === 4, JSON.stringify(winEdge));
}

console.log("\nlive chain: load, rows, PCR, max pain, walls");
{
  PD.Inst.loaded.NFO = mkRows();
  // Price the future so ATM lands at 24000.
  PD.Q.cache["NFO:NIFTY25AUGFUT"] = { ltp: 24010, ts: Date.now(), src: "test" };
  let loaded = null;
  PD.C.load("NIFTY", "2026-08-27").then((r) => { loaded = r; });
}
// drain the sandbox microtask queue via a host-side wait
setTimeout(() => {}, 0);
const drain = () => new Promise((r) => setTimeout(r, 50));
(async () => {
  await drain();
  const a = PD.C.a;
  ok("chain loaded", !!a && a.expiry === "2026-08-27", JSON.stringify(a && { e: a.expiry }));
  ok("window spans SPAN each side", a.window.length === PD.C.SPAN * 2 + 1, String(a.window.length));
  ok("strikes subscribed on the quiet list", PD.C.quiet.has("NFO:NIFTY25AUG24000CE"), JSON.stringify(Array.from(PD.C.quiet).slice(0, 3)));
  ok("chainSel persisted for reload", PD.state.chainSel && PD.state.chainSel.name === "NIFTY");

  // Feed OI + prices: put wall at 23800, call wall at 24200, heavier PE overall.
  const T = PD.C.yearsTo("2026-08-27");
  for (const k of a.window) {
    const ce = a.ce[k], pe = a.pe[k];
    const civ = 0.14, piv = 0.15;
    PD.Q.cache[`NFO:${ce.tradingsymbol}`] = {
      ltp: Math.round(PD.C.bsPrice(24010, k, T, civ, true) * 20) / 20 || 0.05,
      oi: k === 24200 ? 5000000 : 1000000 + (24000 - Math.abs(k - 24000)) * 10,
      ts: Date.now(), src: "test",
    };
    PD.Q.cache[`NFO:${pe.tradingsymbol}`] = {
      ltp: Math.round(PD.C.bsPrice(24010, k, T, piv, false) * 20) / 20 || 0.05,
      oi: k === 23800 ? 6000000 : 1200000 + (24000 - Math.abs(k - 24000)) * 10,
      ts: Date.now(), src: "test",
    };
  }

  const rows = PD.C.rowsNow();
  ok("a row per strike", rows.length === a.window.length);
  const atm = rows.find((r) => r.strike === 24000);
  ok("ATM strike found", !!atm && !!atm.ce && !!atm.pe);
  eq("CE IV recovered from premium", atm.ce.iv, 14, 0.6);
  eq("PE IV recovered from premium", atm.pe.iv, 15, 0.6);

  const pcr = PD.C.pcr(rows);
  ok("PCR reflects heavier put book", pcr > 1, String(pcr));

  const walls = PD.C.walls(rows);
  ok("support = heaviest PE strike below spot", walls.support && walls.support.strike === 23800, JSON.stringify(walls.support));
  ok("resistance = heaviest CE strike above spot", walls.resistance && walls.resistance.strike === 24200, JSON.stringify(walls.resistance));

  const mp = PD.C.maxPain(rows);
  ok("max pain lands between the walls", mp >= 23800 && mp <= 24200, String(mp));

  eq("ATM IV averages CE and PE", PD.C.atmIv(rows), 14.5, 0.7);

  // ΔOI baseline: first reading becomes the base, later growth shows as +Δ.
  const key = `NFO:${a.ce[24000].tradingsymbol}`;
  PD.Q.cache[key].oi += 250000;
  const rows2 = PD.C.rowsNow();
  const atm2 = rows2.find((r) => r.strike === 24000);
  eq("ΔOI measured from first sight", atm2.ce.doi, 250000, 1);

  // Snapshot for the chart, keyed under fut + spot symbols.
  PD.C.snapshot();
  ok("snapshot keyed by future symbol", !!PD.state.chainSnap["NIFTY25AUGFUT"]);
  ok("snapshot keyed by spot symbol", !!PD.state.chainSnap["NIFTY 50"]);
  const snap = PD.state.chainSnap["NIFTY25AUGFUT"];
  // The snapshot recomputes from the live cache, which now includes the ΔOI
  // bump above — compare against a matching recomputation, not stale rows.
  ok("snapshot carries walls + max pain + pcr",
    Array.isArray(snap.walls) && snap.walls.length > 0 &&
    snap.maxPain === PD.C.maxPain(rows2) && snap.pcr === PD.C.pcr(rows2),
    JSON.stringify({ mp: snap.maxPain, pcr: snap.pcr }));

  console.log("\nportfolio Greeks");
  {
    PD.state.cash = 10000000;
    const setQ = (k2, ltp) => { PD.Q.cache[k2] = Object.assign({}, PD.Q.cache[k2], { ltp, bid: ltp, ask: ltp, close: ltp, ts: Date.now(), src: "test" }); };
    const ceSym = a.ce[24000].tradingsymbol;
    setQ(`NFO:${ceSym}`, PD.Q.cache[`NFO:${ceSym}`].ltp);
    PD.E.place({ exchange: "NFO", tradingsymbol: ceSym, segment: "OPT", product: "NRML", side: "BUY", type: "MARKET", qty: 150, lotSize: 75 });
    const g = PD.C.portfolioGreeks();
    ok("one option leg picked up", g && g.legs === 1, JSON.stringify(g));
    ok("long ATM call: positive delta ≈ +75", g.delta > 60 && g.delta < 90, String(g.delta));
    ok("long option: negative theta", g.theta < 0);
    ok("long option: positive vega", g.vega > 0);
  }

  console.log("\nre-centering");
  {
    const before = a.window.slice();
    PD.Q.cache["NFO:NIFTY25AUGFUT"].ltp = 24010 + a.step * PD.C.RECENTER_AT + 10;
    PD.C.maybeRecenter();
    ok("window re-centres when price walks away", PD.C.a.window[Math.floor(PD.C.a.window.length / 2)] > before[Math.floor(before.length / 2)],
      `mid ${PD.C.a.window[Math.floor(PD.C.a.window.length / 2)]}`);
  }

  console.log("\nquiet list keeps chain strikes out of bands/flow");
  {
    const k = "NFO:NIFTY25AUG24000CE";
    delete PD.B.s[k];
    delete PD.F.s[k];
    PD.B.tick(k, { ltp: 100, atp: 99, vol: 1000, oi: 5000 });
    PD.F.tick(k, { ltp: 100, bid: 99, ask: 101, vol: 1000, lastQty: 50 });
    ok("bands engine skips chain strikes", !PD.B.s[k]);
    ok("flow engine skips chain strikes", !PD.F.s[k]);
    // …but a watchlisted instrument still gets both.
    const wk = "NFO:NIFTY25AUGFUT";
    PD.B.tick(wk, { ltp: 24000, atp: 23990, vol: 1000 });
    ok("non-chain instruments still run the band engine", !!PD.B.s[wk]);
  }

  console.log("\nTrending OI strength");
  {
    const now = Date.now();
    // Puts written hard, calls flat → bullish strength.
    PD.C.oiHist = [
      { ts: now - 16 * 60000, ce: 10000000, pe: 10000000 },
      { ts: now - 8 * 60000, ce: 10050000, pe: 10600000 },
      { ts: now, ce: 10100000, pe: 11200000 },
    ];
    const tr = PD.C.trendOi();
    ok("trend computed over the window", !!tr, JSON.stringify(tr));
    ok("put writing reads bullish", tr.label === "bullish" && tr.strength > 15, JSON.stringify(tr));
    eq("delta CE measured", tr.dCe, 100000, 1);
    eq("delta PE measured", tr.dPe, 1200000, 1);

    // Calls written hard → bearish.
    PD.C.oiHist = [
      { ts: now - 15 * 60000, ce: 10000000, pe: 10000000 },
      { ts: now, ce: 11500000, pe: 10100000 },
    ];
    const tb = PD.C.trendOi();
    ok("call writing reads bearish", tb.label === "bearish" && tb.strength < -15, JSON.stringify(tb));

    // Balanced writing → neutral.
    PD.C.oiHist = [
      { ts: now - 15 * 60000, ce: 10000000, pe: 10000000 },
      { ts: now, ce: 10500000, pe: 10520000 },
    ];
    ok("balanced writing reads neutral", PD.C.trendOi().label === "neutral");

    // Too little history → no verdict, not a fake one.
    PD.C.oiHist = [{ ts: now - 60000, ce: 1, pe: 1 }, { ts: now, ce: 2, pe: 2 }];
    ok("under 3 minutes of history → no verdict", PD.C.trendOi() === null);

    // Stale history (chain paused / replay running) → no verdict either.
    PD.C.oiHist = [
      { ts: now - 25 * 60000, ce: 10000000, pe: 10000000 },
      { ts: now - 10 * 60000, ce: 10100000, pe: 11200000 },
    ];
    ok("stale newest point → no verdict (never leaks into replay)", PD.C.trendOi() === null);

    // Snapshot ships the trend to the chart.
    PD.C.oiHist = [
      { ts: now - 15 * 60000, ce: 10000000, pe: 10000000 },
      { ts: now, ce: 10100000, pe: 11200000 },
    ];
    PD.C.snapshot();
    const snap2 = PD.state.chainSnap["NIFTY25AUGFUT"];
    ok("chart snapshot carries the trend", snap2 && snap2.trend && snap2.trend.label,
      JSON.stringify(snap2 && snap2.trend));

    // Recenter resets the baseline (different strikes = different totals).
    PD.C.oiHist = [{ ts: now - 15 * 60000, ce: 1, pe: 1 }];
    PD.Q.cache["NFO:NIFTY25AUGFUT"].ltp = 24010 + PD.C.a.step * 10;
    PD.C.buildWindow();
    ok("recenter clears the trend baseline", PD.C.oiHist.length === 0);
  }

  console.log("\nunload");
  {
    PD.C.unload();
    ok("chain cleared", PD.C.a === null);
    ok("quiet list cleared", !PD.C.quiet.has("NFO:NIFTY25AUG24000CE"));
    ok("chainSel cleared", PD.state.chainSel === null);
    ok("chart snapshot cleared", Object.keys(PD.state.chainSnap).length === 0);
  }

  console.log(`\n${pass} passed, ${fail} failed\n`);
  process.exit(fail ? 1 : 0);
})();
