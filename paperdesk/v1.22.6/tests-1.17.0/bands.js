/* Tests for the Band Rotation engine: σ accumulation, z-scores, zone alerts,
 * OI tracking, discipline warnings, and z-at-entry flowing into the journal. */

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
// 1.19.0+: sigma comes from HER chart study by default. This suite feeds the
// internal accumulator tick by tick, so it must name that as the source.
PD.state.settings.sigmaSource = "own";

const K = "NFO:NIFTY25AUGFUT";
function tick(ltp, vol, atp, oi) {
  const q = { ltp, atp, vol, oi: oi || 0, bid: ltp, ask: ltp, close: atp, ts: Date.now(), src: "ws" };
  PD.Q.cache[K] = q;
  PD.B.tick(K, q);
  return q;
}

console.log("\nσ accumulation and z-score");
{
  PD.B.MIN_TICKS = 2; // shrink the warm-up for tests
  // ATP (exchange VWAP) constant at 100; cumulative volume steps of 100.
  tick(102, 1000, 100);            // baseline — no Δvol yet
  ok("no reading off a single tick", PD.B.read(K).ready === false);
  tick(98, 1100, 100);             // Δ100 · dev² = 4
  tick(103, 1200, 100);            // Δ100 · dev² = 9
  const r = PD.B.read(K);
  ok("ready after enough ticks", r.ready === true, JSON.stringify(r));
  eq("vwap is the exchange ATP", r.vwap, 100);
  eq("σ = √((100·4 + 100·9)/200)", r.sigma, Math.sqrt(6.5), 0.001);
  eq("z of last price", r.z, 3 / Math.sqrt(6.5), 0.001);
  ok("inside ±2σ reads neutral", r.zone === "neutral", r.zone);
}
{
  // Skipped ticks: volume delta covers the gap, no double counting.
  const s = PD.B.s[K];
  const Wbefore = s.W;
  tick(101, 1500, 100);            // Δ300 in one tick
  eq("volume delta absorbed the gap", PD.B.s[K].W, Wbefore + 300);
  // A vendor glitch where day volume goes DOWN must not poison the sums.
  tick(101, 900, 100);
  eq("negative volume delta ignored", PD.B.s[K].W, Wbefore + 300);
}

console.log("\nzone transitions and alerts");
{
  delete PD.B.s[K];
  PD.B.MIN_TICKS = 2;
  const alerts = [];
  PD.on("zone-alert", (a) => alerts.push(a));

  tick(100, 1000, 100);
  tick(102, 1100, 100);   // dev 2
  tick(98, 1200, 100);    // dev 2 → σ = 2
  ok("neutral start, no alert", alerts.length === 0, JSON.stringify(alerts));

  tick(95.5, 1201, 100);  // tiny Δvol: z ≈ -2.2σ without inflating σ
  ok("entering the buy zone fires one alert", alerts.length === 1 && alerts[0].zone === "buy", JSON.stringify(alerts));
  ok("alert carries the z-score", alerts[0].z < -2);

  tick(95.4, 1202, 100);  // still in the zone
  ok("staying in the zone does not re-alert", alerts.length === 1);

  tick(99, 1203, 100);    // back to neutral
  ok("returning to neutral is silent", alerts.length === 1);

  // Re-entry within the 5-minute gap stays quiet (spam guard)…
  tick(94, 1204, 100);
  ok("re-entry inside the alert gap is muted", alerts.length === 1);
  // …but after the gap it alerts again.
  PD.B.s[K].lastAlert = Date.now() - PD.B.ALERT_GAP - 1000;
  tick(99, 1205, 100);
  tick(93.5, 1206, 100);
  ok("re-entry after the gap alerts again", alerts.length === 2, String(alerts.length));

  // Sell side too.
  PD.B.s[K].lastAlert = 0;
  tick(100, 1207, 100);
  tick(106.5, 1208, 100);
  ok("sell zone alert on the upper band", alerts.some((a) => a.zone === "sell"));
}

console.log("\nOI tracking");
{
  delete PD.B.s[K];
  tick(100, 1000, 100, 5000000);
  const s = PD.B.s[K];
  // Backdate a sample to simulate 15 minutes ago.
  s.oi[0].ts = Date.now() - 16 * 60000;
  tick(100.2, 1100, 100, 4600000);
  const oc = PD.B.oiChange(K);
  ok("current OI reported", oc.oi === 4600000);
  eq("OI delta vs 15m ago", oc.delta, -400000);
  eq("OI percent change", oc.pct, -8, 0.05);
  ok("window span reported", oc.spanMin >= 15, String(oc.spanMin));
  ok("formatter: lakh/crore units", PD.B.fmtOi(4600000) === "46.0L" && PD.B.fmtOi(15000000) === "1.50cr",
    PD.B.fmtOi(4600000) + "/" + PD.B.fmtOi(15000000));
  ok("no OI data → null, not a crash", PD.B.oiChange("NSE:NOPE") === null);
}

console.log("\ndiscipline guard");
{
  delete PD.B.s[K];
  PD.B.MIN_TICKS = 2;
  tick(100, 1000, 100);
  tick(102, 1100, 100);
  tick(98, 1200, 100);    // σ=2, z of 98 = -1 → NOT in buy zone

  ok("non-band setups never warn", PD.B.disciplineWarning("ORB breakout", "BUY", K) === null);
  const w = PD.B.disciplineWarning("Band Rotation", "BUY", K);
  ok("band buy outside the zone warns (in Hinglish)", /buy zone −2σ se shuru/.test(String(w)), w);
  tick(95, 1201, 100);    // tiny Δvol, deep enough → in the zone
  ok("band buy inside the zone is clean", PD.B.disciplineWarning("band rotation", "BUY", K) === null);
  const ws = PD.B.disciplineWarning("Band Rotation", "SELL", K);
  ok("band sell at the lower band warns", /sell zone/.test(String(ws)), ws);
  ok("warming instruments warn rather than approve",
    /warming/.test(String(PD.B.disciplineWarning("band", "BUY", "NSE:COLD"))));
}

console.log("\ntouch verdict (the storyboard)");
{
  const KV = "NFO:VERD";
  delete PD.B.s[KV];
  // Mock the three sources.
  PD.C = PD.C || {};
  PD.C.trendOi = () => ({ label: "bullish", strength: 60, dCe: 1, dPe: 5, spanMin: 15 });
  PD.F.s[KV] = { series: Array.from({ length: 12 }, (_, i) => ({ m: i, cvd: i * 500, p: 100 })) };
  const sv = PD.B.st(KV);
  sv.vwapCrosses = 7;
  sv.touchLog = [
    { ts: Date.now() - 30 * 60000, z: -2.1, resolved: true },
    { ts: Date.now() - 60 * 60000, z: 2.2, resolved: true },
    { ts: Date.now() - 90 * 60000, z: -2.4, resolved: true },
  ];
  const v = PD.B.touchVerdict(KV, "buy");
  ok("buy touch with everything aligned → STRONG", v && v.tone === "good" && /STRONG/.test(v.label), JSON.stringify(v));
  ok("verdict bits explain the read", v.bits.length === 2 && /puts likh rahe \u2713|puts likh rahe ✓/.test(v.bits[0]), JSON.stringify(v.bits));

  // Same touch but OI against + CVD against → danger.
  PD.C.trendOi = () => ({ label: "bearish", strength: -55 });
  PD.F.s[KV].series = Array.from({ length: 12 }, (_, i) => ({ m: i, cvd: -i * 500, p: 100 }));
  const vb = PD.B.touchVerdict(KV, "buy");
  ok("buy touch with OI+CVD against → KHATRA", vb && vb.tone === "bad" && /KHATRA/.test(vb.label), JSON.stringify(vb));

  // Sell touch: bearish OI now FAVORS the trade.
  const vs = PD.B.touchVerdict(KV, "sell");
  ok("sell touch me bearish OI favor karta hai", vs && vs.score >= 2, JSON.stringify(vs));

  // Nothing to read → no verdict, never a fake one.
  PD.C.trendOi = () => null;
  delete PD.F.s[KV];
  const s2 = PD.B.st(KV);
  s2.touchLog = []; s2.vwapCrosses = 0;
  ok("no data → no verdict", PD.B.touchVerdict(KV, "buy") === null);
  PD.C.trendOi = undefined;
}

console.log("\nzone touches recorded for the chart");
{
  delete PD.B.s[K];
  PD.B.MIN_TICKS = 2;
  PD.state.zoneEvents = [];
  tick(100, 3000, 100);
  tick(102, 3100, 100);
  tick(98, 3200, 100);
  PD.B.s[K].lastAlert = 0;
  tick(95.5, 3201, 100); // buy-zone touch
  ok("touch recorded as a chart event", PD.state.zoneEvents.length === 1, JSON.stringify(PD.state.zoneEvents));
  const ev = PD.state.zoneEvents[0];
  ok("event carries symbol, price, zone, z",
    ev.symbol === "NIFTY25AUGFUT" && ev.price === 95.5 && ev.zone === "buy" && ev.z < -2, JSON.stringify(ev));

  // Retention is now the WHOLE session day (end-of-day review screenshots):
  // a same-day morning event survives; a previous-session event is pruned.
  PD.state.zoneEvents.unshift({ symbol: "YESTERDAY", ts: PD.sessionCut() - 60000, price: 1, zone: "buy", z: -2 });
  PD.state.zoneEvents.unshift({ symbol: "TODAY_EARLY", ts: PD.sessionCut() + 60000, price: 1, zone: "buy", z: -2 });
  PD.B.s[K].lastAlert = 0;
  tick(99, 3202, 100);
  tick(94.5, 3203, 100);
  ok("previous-session events pruned on record", !PD.state.zoneEvents.some((e) => e.symbol === "YESTERDAY"));
  ok("same-session events survive all day", PD.state.zoneEvents.some((e) => e.symbol === "TODAY_EARLY"));
  ok("all same-day touches kept (3)", PD.state.zoneEvents.length === 3, String(PD.state.zoneEvents.length));

  // A read-only tab must not write events.
  PD.readonly = true;
  const before = PD.state.zoneEvents.length;
  PD.B.recordEvent(K, { ltp: 90 }, "buy", -3);
  ok("read-only tab records nothing", PD.state.zoneEvents.length === before);
  PD.readonly = false;
}

console.log("\nOI regimes and spikes");
{
  delete PD.B.s[K];
  PD.state.oiEvents = [];
  PD.state.oiSnap = {};
  PD.state.settings.oiSpikePct = 1.5;
  const oiAlerts = [];
  PD.on("oi-alert", (a) => oiAlerts.push(a));

  // Long buildup: price up, OI up (base sample backdated 15m).
  tick(100, 5000, 100, 1000000);
  PD.B.s[K].oi[0].ts = Date.now() - 16 * 60000;
  tick(100.5, 5100, 100, 1010000);
  let r = PD.B.regime(K);
  ok("price up + OI up = long buildup", r && r.label === "long buildup" && r.tone === "up", JSON.stringify(r));

  // Short buildup: price down, OI up.
  delete PD.B.s[K];
  tick(100, 6000, 100, 1000000);
  PD.B.s[K].oi[0].ts = Date.now() - 16 * 60000;
  tick(99.4, 6100, 100, 1012000);
  r = PD.B.regime(K);
  ok("price down + OI up = short buildup", r && r.label === "short buildup" && r.tone === "down", JSON.stringify(r));

  // Short covering: price up, OI down.
  delete PD.B.s[K];
  tick(100, 7000, 100, 1000000);
  PD.B.s[K].oi[0].ts = Date.now() - 16 * 60000;
  tick(100.6, 7100, 100, 985000);
  r = PD.B.regime(K);
  ok("price up + OI down = short covering", r && r.label === "short covering" && r.tone === "up", JSON.stringify(r));

  // Long unwinding: price down, OI down.
  delete PD.B.s[K];
  tick(100, 8000, 100, 1000000);
  PD.B.s[K].oi[0].ts = Date.now() - 16 * 60000;
  tick(99.3, 8100, 100, 986000);
  r = PD.B.regime(K);
  ok("price down + OI down = long unwinding", r && r.label === "long unwinding" && r.tone === "down", JSON.stringify(r));

  // Spike: +2% OI in 10 minutes fires an alert and records the event.
  // (earlier regime fixtures may have fired their own alerts — start clean)
  delete PD.B.s[K];
  PD.state.oiEvents = [];
  oiAlerts.length = 0;
  tick(100, 9000, 100, 1000000);
  PD.B.s[K].oi[0].ts = Date.now() - 9 * 60000; // inside the 10m window, >5m span
  tick(99.5, 9100, 100, 1021000);              // +2.1%
  ok("OI spike fires an alert", oiAlerts.length === 1, JSON.stringify(oiAlerts));
  ok("alert carries pct and regime", oiAlerts[0].oiPct > 2 && oiAlerts[0].regime === "short buildup", JSON.stringify(oiAlerts[0]));
  ok("spike recorded as chart event", PD.state.oiEvents.length === 1 && PD.state.oiEvents[0].price === 99.5);

  // Within the 10-minute gap, no re-alert even on another jump.
  tick(99.4, 9200, 100, 1045000);
  ok("spike alerts are rate-limited", oiAlerts.length === 1, String(oiAlerts.length));

  // Below threshold: silence.
  delete PD.B.s[K];
  const before = oiAlerts.length;
  tick(100, 9500, 100, 1000000);
  PD.B.s[K].oi[0].ts = Date.now() - 9 * 60000;
  tick(100.1, 9600, 100, 1008000); // +0.8% < 1.5%
  ok("sub-threshold OI move stays silent", oiAlerts.length === before);

  // Snapshot for the HUD landed in state.
  ok("HUD snapshot written", PD.state.oiSnap.NIFTY25AUGFUT && PD.state.oiSnap.NIFTY25AUGFUT.oi > 0,
    JSON.stringify(PD.state.oiSnap));
}

console.log("\nz-at-entry reaches the journal");
{
  PD.state = PD.blankState();
  PD.state.settings.enforceHours = false;
  PD.state.settings.realistic = false;
  // 1.19.0+: sigma comes from HER chart study by default. This suite feeds the
  // internal accumulator tick by tick, so it must name that as the source.
  PD.state.settings.sigmaSource = "own";
  PD.state.cash = 1000000;

  const o = PD.E.place({
    exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT",
    product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75,
    setup: "Band Rotation", zEntry: -2.31,
  });
  ok("order records entry σ", o.zEntry === -2.31, String(o.zEntry));
  ok("fill carries entry σ", PD.state.trades[0].zEntry === -2.31);

  PD.Q.cache[K].ltp = 96.4;
  PD.E.place({
    exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT",
    product: "NRML", side: "SELL", type: "MARKET", qty: 75, lotSize: 75,
  });
  const trips = PD.S.roundTrips();
  ok("round trip inherits entry σ", trips[0].zEntry === -2.31, String(trips[0].zEntry));
  ok("junk zEntry is nulled, not stored",
    PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75, zEntry: "evil" }).zEntry === null);
}

console.log("\ncoil & blast: the squeeze day");
{
  const CK = "NFO:NIFTY26JUNFUT";
  const now = Date.now();
  const s = PD.B.st(CK);
  // 60 minutes of one-a-minute samples, all inside ±1.25σ — a textbook coil.
  s.zHist = Array.from({ length: 61 }, (_, i) => ({ ts: now - (60 - i) * 60000, z: ((i % 5) - 2) * 0.5 }));
  s.bwHist = Array.from({ length: 61 }, (_, i) => ({ ts: now - (60 - i) * 60000, sig: 8 }));
  const read = PD.B.coilRead(CK);
  ok("hour inside ±1.25σ reads as coiled", read && read.coiled && read.frac >= 0.8, JSON.stringify(read));

  // A short history must not produce a coil verdict at all.
  const s2 = PD.B.st("NFO:X25AUGFUT");
  s2.zHist = Array.from({ length: 20 }, (_, i) => ({ ts: now - (20 - i) * 60000, z: 0.2 }));
  ok("20 minutes of history is not a coil verdict", PD.B.coilRead("NFO:X25AUGFUT") === null);

  // Blast: coil just now + |z|≥2 + σ expanded vs 15 min ago.
  const alerts = [];
  PD.on("blast-alert", (a) => alerts.push(a));
  s.lastCoil = now - 2 * 60000;
  PD.state.zoneEvents = [];
  PD.B.checkBlast(CK, s, { z: 2.4, sigma: 11, vwap: 23400 }, { ltp: 23427 });
  ok("coil + breakout + σ expansion fires the blast alert",
    alerts.length === 1 && alerts[0].dir === 1 && alerts[0].z === 2.4, JSON.stringify(alerts));
  ok("blast pinned to the chart as a marker",
    PD.state.zoneEvents.some((e) => e.zone === "blast" && e.price === 23427 && e.dir === 1),
    JSON.stringify(PD.state.zoneEvents));

  PD.B.checkBlast(CK, s, { z: 2.6, sigma: 12, vwap: 23400 }, { ltp: 23440 });
  ok("same-direction blast rate-limited (30 min gap)", alerts.length === 1);

  // σ NOT expanding → it's a rotation touch, not a blast.
  const s3 = PD.B.st("NFO:Y25AUGFUT");
  s3.zHist = s.zHist;
  s3.bwHist = Array.from({ length: 61 }, (_, i) => ({ ts: now - (60 - i) * 60000, sig: 8 }));
  s3.lastCoil = now - 60000;
  PD.B.checkBlast("NFO:Y25AUGFUT", s3, { z: 2.3, sigma: 8.2, vwap: 100 }, { ltp: 102 });
  ok("touch WITHOUT σ expansion is not a blast", alerts.length === 1);

  // No recent coil → an ordinary trending push, not a blast.
  const s4 = PD.B.st("NFO:Z25AUGFUT");
  s4.zHist = s.zHist; s4.bwHist = s.bwHist; s4.lastCoil = now - 30 * 60000;
  PD.B.checkBlast("NFO:Z25AUGFUT", s4, { z: 2.5, sigma: 12, vwap: 100 }, { ltp: 103 });
  ok("no recent coil → no blast", alerts.length === 1);
}

console.log("\nmultichart: watchlist beats the chain quiet-set");
{
  const OPT = "NFO:NIFTY18AUG24500PE";
  PD.C.quiet.add(OPT);
  const q = { ltp: 150, atp: 149, vol: 50000, bid: 149.9, ask: 150.1, ts: Date.now() };

  PD.state.watchlist = [];
  PD.B.tick(OPT, q);
  ok("chain strike stays quiet when not watchlisted", !PD.B.s[OPT] || !PD.B.s[OPT].ticks, JSON.stringify(PD.B.s[OPT] && PD.B.s[OPT].ticks));

  PD.state.watchlist = [{ exchange: "NFO", tradingsymbol: "NIFTY18AUG24500PE", lot_size: 75 }];
  PD.B.tick(OPT, Object.assign({}, q, { vol: 51000 }));   // first pass seeds prevVol
  PD.B.tick(OPT, Object.assign({}, q, { vol: 52000 }));   // second pass accumulates
  ok("watchlisted strike gets the full band engine", PD.B.s[OPT] && PD.B.s[OPT].ticks >= 1,
    JSON.stringify(PD.B.s[OPT] && PD.B.s[OPT].ticks));
  PD.C.quiet.delete(OPT);
}

console.log("\nmirror read: CE neeche + PE upar = asli rotation");
{
  const CE = "NFO:NIFTY18AUG24500CE", PE = "NFO:NIFTY18AUG24500PE";
  // CE coiled at its lower band; PE stretched at its upper band (+2σ).
  PD.B.s[CE] = { prevVol: 1, W: 100, S: 100 * 4, ticks: 300, t0: Date.now() - 3600000, zone: "buy", lastAlert: 0, oi: [] };
  PD.B.s[PE] = { prevVol: 1, W: 100, S: 100 * 4, ticks: 300, t0: Date.now() - 3600000, zone: "sell", lastAlert: 0, oi: [] };
  PD.Q.cache[CE] = { ltp: 129.8, atp: 134, vol: 1e5, ts: Date.now() };   // z = −2.1
  PD.Q.cache[PE] = { ltp: 154.2, atp: 150, vol: 1e5, ts: Date.now() };   // z = +2.1
  PD.C.trendOi = () => null;
  PD.F.s = {};

  let v = PD.B.touchVerdict(CE, "buy");
  ok("mirror factor read and counted", v && v.bits.some((b) => /mirror PE: \+2\.1σ ✓/.test(b)), JSON.stringify(v));
  ok("mirror confirmation lifts the score", v.score >= 1, String(v.score));

  // Mirror NOT stretched → the mirror check votes against the fade.
  PD.Q.cache[PE].ltp = 152.2;                                            // z = +1.1 — not stretched
  v = PD.B.touchVerdict(CE, "buy");
  ok("flat mirror stays out of the verdict (no fake check)", !v || !v.bits.some((b) => /mirror/.test(b)), JSON.stringify(v));

  PD.Q.cache[PE].ltp = 146.0;                                            // z = −2.0 — WRONG side
  v = PD.B.touchVerdict(CE, "buy");
  ok("wrong-side mirror votes against", v && v.bits.some((b) => /mirror PE: -2\.0σ ✗/.test(b)) && v.score <= 0, JSON.stringify(v));

  // Futures have no mirror — factor silently absent.
  PD.B.s["NFO:NIFTY25AUGFUT"] = PD.B.s[CE];
  PD.Q.cache["NFO:NIFTY25AUGFUT"] = PD.Q.cache[CE];
  v = PD.B.touchVerdict("NFO:NIFTY25AUGFUT", "buy");
  ok("future touch has no mirror bit", !v || !v.bits.some((b) => /mirror/.test(b)), JSON.stringify(v));
}

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
