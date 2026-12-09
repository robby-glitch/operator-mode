/* Tests for the order-flow engine (CVD, big prints, divergence, profile),
 * MAE/MFE excursion tracking, and the day-type classifier. */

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
  console, Date, Math, JSON, Number, Set, Object, Array, Infinity, isFinite,
  setTimeout, clearTimeout, setInterval, clearInterval,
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

const K = "NFO:NIFTY25AUGFUT";

/* helper: one flow tick with explicit book + cumulative volume */
let VOL = 0;
function ftick(ltp, bid, ask, dvol, lastQty) {
  VOL += dvol;
  PD.F.tick(K, { ltp, bid, ask, vol: VOL, lastQty: lastQty || dvol, ts: Date.now() });
}

console.log("\nCVD aggressor classification");
{
  VOL = 1000;
  PD.F.tick(K, { ltp: 100, bid: 99.95, ask: 100.05, vol: VOL, lastQty: 10 }); // seeds book+vol
  ftick(100.05, 99.95, 100.05, 50);  // trades AT the ask → buyer
  eq("trade at the ask counts as buying", PD.F.s[K].cvd, 50);
  ftick(99.95, 99.95, 100.05, 30);   // at the bid → seller
  eq("trade at the bid subtracts", PD.F.s[K].cvd, 20);
  ftick(100.0, 99.95, 100.05, 20);   // inside the spread, price UP from 99.95 → tick rule buy
  eq("tick rule: uptick inside spread buys", PD.F.s[K].cvd, 40);
  ftick(100.0, 99.95, 100.05, 15);   // unchanged price → inherits last side (buy)
  eq("unchanged price inherits the last side", PD.F.s[K].cvd, 55);
}

console.log("\nvolume delta vs coalesced prints");
{
  // A gap in ticks: volume jumped 500 but lastQty only shows the final 20.
  const cvdBefore = PD.F.s[K].cvd;
  ftick(100.1, 100.0, 100.1, 500, 20); // at ask → all 500 credited as buying
  eq("cumulative-volume delta drives CVD, not the coalesced print", PD.F.s[K].cvd, cvdBefore + 500);
  // Vendor glitch: day volume goes down — must be ignored.
  const v = PD.F.s[K].prevVol;
  PD.F.tick(K, { ltp: 100.1, bid: 100, ask: 100.1, vol: v - 300, lastQty: 5 });
  ok("negative volume delta doesn't poison CVD", PD.F.s[K].cvd >= cvdBefore + 500);
}

console.log("\nvolume profile: POC and value area");
{
  delete PD.F.s[K];
  PD.state.flowSnap = {};
  VOL = 10000;
  PD.F.tick(K, { ltp: 100, bid: 99.95, ask: 100.05, vol: VOL, lastQty: 10 });
  // Build a distribution: heavy at 100, lighter at wings.
  ftick(100.0, 99.95, 100.05, 600);
  ftick(100.5, 100.45, 100.55, 200);
  ftick(99.5, 99.45, 99.55, 200);
  ftick(100.0, 99.95, 100.05, 400);
  const ps = PD.F.profileStats(K);
  ok("profile exists", !!ps, JSON.stringify(ps));
  eq("POC is the heaviest price", ps.poc, 100, 0.06);
  ok("value area spans around POC", ps.val <= 100 && ps.vah >= 100, `${ps.val}..${ps.vah}`);
  ok("value area holds ≥70% of volume",
    ps.rows.filter((r) => r.p >= ps.val && r.p <= ps.vah).reduce((a, r) => a + r.v, 0) >= ps.total * 0.7);

  // POC is LIVE, not a morning print: when the afternoon builds more volume
  // at a new price, the POC must migrate there on the next read.
  ftick(101.5, 101.45, 101.55, 900);
  ftick(101.5, 101.45, 101.55, 800);
  const ps2 = PD.F.profileStats(K);
  eq("POC migrates to the new high-volume price as the day progresses", ps2.poc, 101.5, 0.06);
  ok("old POC price is no longer the POC", Math.abs(ps2.poc - 100) > 0.5);
}

console.log("\nbig prints");
{
  delete PD.F.s[K];
  PD.state.flowEvents = [];
  const alerts = [];
  PD.on("flow-alert", (a) => { if (a.kind === "print") alerts.push(a); });
  VOL = 20000;
  PD.F.tick(K, { ltp: 100, bid: 99.95, ask: 100.05, vol: VOL, lastQty: 10 });
  // learn the average size first (need PRINT_MIN_TRADES normal trades)
  for (let i = 0; i < PD.F.PRINT_MIN_TRADES + 2; i++) ftick(100 + (i % 2 ? 0.05 : -0.05), 99.95, 100.05, 10, 10);
  ok("no false prints while learning", alerts.length === 0, String(alerts.length));
  ftick(100.05, 99.95, 100.05, 500, 500); // ~50× average
  ok("a 50× print fires", alerts.length === 1, String(alerts.length));
  ok("print records side and qty", alerts[0].side === "buy" && alerts[0].qty === 500, JSON.stringify(alerts[0]));
  ok("print stored for the chart", PD.state.flowEvents.some((e) => e.kind === "print"));
  ftick(100.05, 99.95, 100.05, 400, 400);
  ok("prints are rate-limited", alerts.length === 1);
}

console.log("\nCVD divergence");
{
  delete PD.F.s[K];
  PD.state.flowEvents = [];
  const divs = [];
  PD.on("flow-alert", (a) => { if (a.kind === "div") divs.push(a); });
  const s = PD.F.st(K);
  // Hand-build 20 minutes of series: price grinds UP, CVD grinds DOWN.
  const m0 = Math.floor(Date.now() / 60000) - 25;
  s.series = [];
  for (let i = 0; i < 20; i++) {
    s.series.push({ m: m0 + i, cvd: -i * 1000, p: 24400 + i * 3 });
  }
  s.cvd = -20000;
  PD.F.checkDivergence(K, { ltp: 24460 });
  ok("price up + CVD down flags a bearish divergence", divs.length === 1 && divs[0].dir === "bearish", JSON.stringify(divs));
  ok("divergence stored for the chart", PD.state.flowEvents.some((e) => e.kind === "div"));
  PD.F.checkDivergence(K, { ltp: 24460 });
  ok("divergence alerts are rate-limited", divs.length === 1);
}

console.log("\nMAE / MFE excursion tracking");
{
  PD.state = PD.blankState();
  PD.state.settings.enforceHours = false;
  PD.state.settings.realistic = false;
  PD.state.cash = 1000000;
  const setQ = (ltp) => { PD.Q.cache[K] = { ltp, bid: ltp, ask: ltp, close: ltp, ts: Date.now(), src: "test" }; };

  setQ(24400);
  PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75 });
  const p = PD.state.positions[`${K}:NRML`] || PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  ok("excursion tracking armed at entry", p && p.extremes && p.extremes.high === 24400, JSON.stringify(p && p.extremes));

  setQ(24450); PD.E.onTick();   // ran +50 in your favour
  setQ(24380); PD.E.onTick();   // then -20 against
  setQ(24410); PD.E.onTick();
  eq("high water tracked", p.extremes.high, 24450);
  eq("low water tracked", p.extremes.low, 24380);

  PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "SELL", type: "MARKET", qty: 75, lotSize: 75 });
  const t = PD.state.trades[0];
  eq("MFE = peak favourable move (long)", t.mfePts, 50);
  eq("MAE = worst adverse move (long)", t.maePts, 20);
  ok("extremes cleared once flat", !p.extremes);

  const trips = PD.S.roundTrips();
  eq("round trip carries MFE", trips[0].mfePts, 50);
  eq("round trip carries MAE", trips[0].maePts, 20);

  // Short side: MFE is the drop, MAE the rally.
  setQ(24400);
  PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "SELL", type: "MARKET", qty: 75, lotSize: 75 });
  setQ(24350); PD.E.onTick();
  setQ(24430); PD.E.onTick();
  PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75 });
  const t2 = PD.state.trades[0];
  eq("MFE for a short is the downside run", t2.mfePts, 50);
  eq("MAE for a short is the squeeze", t2.maePts, 30);
}

console.log("\nday-type classifier");
{
  delete PD.B.s[K];
  const s = PD.B.st(K);
  ok("no data → no verdict", PD.B.dayType(K) === null);

  // Choppy day: many VWAP crosses, touches that resolved.
  s.vwapCrosses = 7;
  s.touchLog = [
    { ts: Date.now() - 30 * 60000, z: -2.1, resolved: true },
    { ts: Date.now() - 60 * 60000, z: 2.2, resolved: true },
    { ts: Date.now() - 90 * 60000, z: -2.4, resolved: true },
  ];
  let d = PD.B.dayType(K);
  ok("rotating day detected", d && d.label === "rotation-friendly", JSON.stringify(d));

  // Trend day: touches keep failing.
  s.vwapCrosses = 2;
  s.touchLog = [
    { ts: Date.now() - 40 * 60000, z: -2.1, resolved: false },
    { ts: Date.now() - 20 * 60000, z: -2.6, resolved: false },
  ];
  d = PD.B.dayType(K);
  ok("trend day detected from failed rotations", d && d.label === "trending", JSON.stringify(d));

  // Two consecutive failures fire the regime warning.
  const warns = [];
  PD.on("regime-alert", (w) => warns.push(w));
  s.touchLog = [
    { ts: Date.now() - 40 * 60000, z: -2.1, resolved: false },
    { ts: Date.now() - 30 * 60000, z: -2.3, resolved: null },
  ];
  PD.B.resolveTouches(K, s, -2.8); // still stretched past the resolve window
  ok("two failed rotations raise the warning", warns.length === 1, JSON.stringify(warns));

  // VWAP cross counting.
  const s2 = PD.B.st("NFO:X");
  PD.B.noteCross(s2, { ltp: 101, atp: 100 });
  PD.B.noteCross(s2, { ltp: 99, atp: 100 });
  PD.B.noteCross(s2, { ltp: 101, atp: 100 });
  eq("crosses counted on side changes", s2.vwapCrosses, 2);
}

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
