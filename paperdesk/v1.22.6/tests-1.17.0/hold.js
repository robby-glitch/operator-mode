/* Tests for Hold Assist: stop discovery, R-math, live thesis, breakeven
 * nudge + one-click, noise vs real-move classification, and the snapshot. */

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
PD.state.settings.startingCapital = 1000000;
PD.state.cash = 1000000;

const K = "NFO:NIFTY25AUGFUT";
const setQ = (ltp) => { PD.Q.cache[K] = { ltp, bid: ltp - 0.05, ask: ltp + 0.05, close: ltp, ts: Date.now(), src: "test" }; };
const sweep = () => { PD.H._lastSweep = 0; PD.H.sweep(); };

console.log("\nentry plumbing: openedAt + target");
{
  setQ(24400);
  PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75, target: 24450 });
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  ok("openedAt stamped on a fresh position", p && Math.abs(Date.now() - p.openedAt) < 3000, String(p && p.openedAt));
  eq("plan target stored on the position", p.target, 24450);
}

console.log("\nR-math (the calm frame)");
{
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  // No stop yet → no R, honest about it.
  let rm = PD.H.rMath(p, 24410);
  ok("no stop → no R (never fake one)", rm.r === null && rm.stop === 0, JSON.stringify(rm));

  // Place the protective stop 20 pts below entry.
  PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "SELL", type: "SL-M", trigger: p.avgPrice - 20, qty: 75, lotSize: 75 });
  rm = PD.H.rMath(p, p.avgPrice + 10);
  eq("riskPts from entry to stop", rm.riskPts, 20);
  eq("+10 pts on 20-pt risk = +0.5R", rm.r, 0.5);
  eq("R:R from plan target (50pt reward / 20pt risk)", rm.rr, 2.5);
  eq("stop distance from current price", rm.stopDistPts, 30);
  // MFE in R: extremes high was set at entry; simulate a run-up.
  p.extremes.high = p.avgPrice + 30;
  rm = PD.H.rMath(p, p.avgPrice + 10);
  eq("peak move in R", rm.mfeR, 1.5);
}

console.log("\nlive thesis (INTACT / WEAKENING / BROKEN)");
{
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  PD.C.trendOi = () => ({ label: "bullish", strength: 50 });
  PD.F.s[K] = { series: Array.from({ length: 12 }, (_, i) => ({ m: i, cvd: i * 400, p: 100 })) };
  let th = PD.H.thesis(K, p);
  ok("long + bullish OI + rising CVD → INTACT", th && th.label === "INTACT" && th.tone === "good", JSON.stringify(th));

  PD.F.s[K].series = Array.from({ length: 12 }, (_, i) => ({ m: i, cvd: -i * 400, p: 100 }));
  th = PD.H.thesis(K, p);
  ok("one factor flips → WEAKENING", th && th.label === "WEAKENING", JSON.stringify(th));

  PD.C.trendOi = () => ({ label: "bearish", strength: -50 });
  th = PD.H.thesis(K, p);
  ok("both against → BROKEN", th && th.label === "BROKEN" && th.tone === "bad", JSON.stringify(th));
  PD.C.trendOi = () => null;
}

console.log("\nbreakeven nudge + one-click");
{
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  const alerts = [];
  PD.on("hold-alert", (a) => alerts.push(a));

  setQ(p.avgPrice + 10); sweep();
  ok("no nudge below +1R", !alerts.some((a) => a.kind === "breakeven"), JSON.stringify(alerts));

  setQ(p.avgPrice + 25); sweep();
  const nudge = alerts.find((a) => a.kind === "breakeven");
  ok("+1R par breakeven nudge (Hinglish)", !!nudge && /breakeven/.test(nudge.msg) && /FREE/.test(nudge.msg), nudge && nudge.msg);
  setQ(p.avgPrice + 26); sweep();
  ok("nudge fires once per trip, not every sweep", alerts.filter((a) => a.kind === "breakeven").length === 1);

  const r = PD.H.stopToBreakeven(p.key);
  ok("one-click moves the stop to entry", r.ok, JSON.stringify(r));
  const stop = PD.H.stopFor(p);
  eq("stop trigger now at avg", stop.trigger, PD.round2(p.avgPrice));
}

console.log("\nnoise vs real-move");
{
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  const hs = PD.H.st(p.key);
  const alerts = [];
  PD.on("hold-alert", (a) => { if (a.kind === "noise" || a.kind === "real") alerts.push(a); });

  // Noise floor ~1pt/min from the flow series.
  PD.F.s[K] = { series: Array.from({ length: 16 }, (_, i) => ({ m: i, cvd: 0, p: 24400 + (i % 2) })) };

  // Adverse 5-pt drop in a minute, CVD flat → noise, reassure.
  hs.lastPx = 24425; hs.lastPxTs = Date.now() - 60000; hs.lastNoise = 0;
  setQ(24420); sweep();
  ok("flat-CVD dip classified as NOISE (shaant raho)", alerts.length === 1 && alerts[0].kind === "noise" && /noise/i.test(alerts[0].msg), JSON.stringify(alerts));

  // Same drop but CVD falling → real selling, warn.
  PD.F.s[K].series = Array.from({ length: 16 }, (_, i) => ({ m: i, cvd: -i * 2000, p: 24400 + (i % 2) }));
  hs.lastPx = 24420; hs.lastPxTs = Date.now() - 60000; hs.lastNoise = 0;
  setQ(24415); sweep();
  const real = alerts.find((a) => a.kind === "real");
  ok("CVD-confirmed dip classified as REAL move", !!real && /ASLI/.test(real.msg), real && real.msg);
  ok("noise alerts are rate-limited per instrument", alerts.length === 2);
}

console.log("\nsnapshot for panel + chart");
{
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  setQ(p.avgPrice + 12); sweep();
  const snap = PD.state.holdSnap["NIFTY25AUGFUT"];
  ok("snapshot written for the open position", !!snap, JSON.stringify(Object.keys(PD.state.holdSnap || {})));
  // Stop is at breakeven from the earlier section → risk 0 → R is honestly
  // null (the card shows "Trade FREE hai" instead of a fake number).
  ok("snapshot carries side/avg/stop/target/minutes",
    snap.side === "long" && snap.avg === p.avgPrice && snap.stop === PD.round2(p.avgPrice) &&
    snap.target === 24450 && snap.r === null && snap.minutes != null,
    JSON.stringify(snap));

  // Bridge: fresh passes, stale (engine tab dead) is dropped.
  const bridge = require(path.join(root, "src", "chart-bridge.js"));
  ok("bridge ships a fresh hold chip", !!bridge.holdSnapFrom({ holdSnap: PD.state.holdSnap }, Date.now()).NIFTY25AUGFUT);
  ok("bridge drops a dead-tab hold chip", !bridge.holdSnapFrom({ holdSnap: PD.state.holdSnap }, Date.now() + 2 * 60000).NIFTY25AUGFUT);

  // Flat → snapshot entry disappears.
  PD.E.exit(p.key);
  sweep();
  ok("flat position leaves the snapshot", !PD.state.holdSnap["NIFTY25AUGFUT"], JSON.stringify(PD.state.holdSnap));
}

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
