/* PaperDesk — regression suite.
 *
 * Locks the behaviour that must survive the 1.18.0 UI/correctness work.
 * Run:  node tests/regress.js
 */
const H = require("./_harness.js");
const { ok, eq, near, report } = H;

const FILES_BASE = ["core", "charges", "quotes", "engine", "bands", "flow",
  "chain", "replay", "hold", "auto", "panel-css", "stats", "strategy"];

// diag.js is added in 1.18.0; include it when present.
const fs = require("fs");
const path = require("path");
const FILES = fs.existsSync(path.join(H.ROOT, "src", "diag.js"))
  ? ["core", "charges", "quotes", "engine", "bands", "flow", "chain", "replay",
     "hold", "auto", "diag", "panel-css", "stats", "strategy"]
  : FILES_BASE;

/* Seed the study snapshot the way chart-draw -> chart-bridge -> main would.
 * Since 1.19.0 sigma comes from the CHART, so any band test must supply one.
 * Ladder: bands at mult x sigma either side of mid, matching her FUT chart. */
function seedStudy(PD, sym, mid, sigma, mult) {
  const bands = [];
  for (const m of mult) {
    bands.push({ field: `VWAP Upper${m}`, value: mid + m * sigma, dev: +(m * sigma).toFixed(4) });
    bands.push({ field: `VWAP Lower${m}`, value: mid - m * sigma, dev: -+(m * sigma).toFixed(4) });
  }
  bands.sort((a, b) => Math.abs(a.dev) - Math.abs(b.dev));
  PD.state.studySnap = PD.state.studySnap || {};
  PD.state.studySnap[sym] = {
    symbol: sym, at: Date.now(), close: mid, hasStudy: true,
    bands: { mid, midField: "VWAP", step: Math.abs(bands[0].dev), bands, pivots: [] },
  };
  PD.state.settings.bandMultipliersBySymbol[sym] = mult;
}

function fresh() {
  const { PD, ctx } = H.boot({ files: FILES, quiet: true });
  PD.state = PD.blankState();
  PD.getCharges();
  return { PD, ctx };
}

/* ---------- 1. namespace + safety ---------- */
{
  const { PD } = fresh();
  ok(typeof PD.B.read === "function", "bands.read exists");
  ok(typeof PD.E.place === "function", "engine.place exists");
  ok(typeof PD.A.onZoneAlert === "function", "auto.onZoneAlert exists");
  ok(typeof PD.H.rMath === "function", "hold.rMath exists");
  ok(typeof PD.C.bsPrice === "function", "chain.bsPrice exists");
  ok(typeof PD.R.start === "function", "replay.start exists");
  ok(typeof PD.S.roundTrips === "function", "stats.roundTrips exists");
}

/* ---------- 2. no real-order endpoints anywhere ---------- */
{
  const src = fs.readdirSync(path.join(H.ROOT, "src"))
    .map((f) => fs.readFileSync(path.join(H.ROOT, "src", f), "utf8")).join("\n");
  const popup = fs.readdirSync(path.join(H.ROOT, "popup"))
    .map((f) => fs.readFileSync(path.join(H.ROOT, "popup", f), "utf8")).join("\n");
  ok(!/oms\/orders|place_order/.test(src + popup), "SAFETY: no real order endpoint in src/ or popup/");
}

/* ---------- 3. engine: place, fill, charges, P&L ---------- */
{
  const { PD } = fresh();
  PD.state.cash = 500000;
  PD.state.settings.enforceHours = false;
  PD.Q.cache["NSE:INFY"] = { ltp: 1500, bid: 1499.5, ask: 1500.5, close: 1490, vol: 1, ts: Date.now() };

  const r = PD.E.place({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ", product: "MIS",
    side: "BUY", type: "MARKET", qty: 10, lotSize: 1,
  });
  ok(r && r.status !== "REJECTED", "market buy accepted (" + (r && r.message) + ")");
  const pos = PD.state.positions["NSE:INFY:MIS"];
  ok(!!pos && pos.qty === 10, "position created with qty 10");
  ok(pos.avgPrice >= 1500, "buy filled at ask or worse (slippage applied against us)");

  const before = PD.state.cash;
  PD.E.exitAll();
  ok(PD.state.positions["NSE:INFY:MIS"].qty === 0, "exitAll flattens");
  ok(PD.state.cash !== before, "cash moved on exit");

  const c = PD.computeCharges({ segment: "OPT", product: "NRML", side: "BUY", price: 100, qty: 75 });
  ok(c.total > 0 && c.brokerage >= 0 && c.gst >= 0, "option charges computed");
}

/* ---------- 4. engine: validation rejections ---------- */
{
  const { PD } = fresh();
  PD.state.settings.enforceHours = false;
  PD.Q.cache["NFO:NIFTY25AUGFUT"] = { ltp: 24500, bid: 24499, ask: 24501, vol: 1, ts: Date.now() };
  const bad = PD.E.validate({
    exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT", product: "NRML",
    side: "BUY", type: "MARKET", qty: 30, lotSize: 75,
  });
  ok(/multiple of the lot size/.test(bad || ""), "rejects non-lot-multiple qty");

  const bad2 = PD.E.validate({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ", product: "MIS",
    side: "BUY", type: "LIMIT", qty: 1, lotSize: 1, price: 0,
  });
  ok(/Limit price required/.test(bad2 || ""), "rejects LIMIT with no price");
}

/* ---------- 5. bands: sigma and zones now come FROM THE CHART ---------- */
{
  const { PD } = fresh();
  const k = "NFO:NIFTY25AUGFUT";

  // No chart snapshot at all -> refuse, do not fall back.
  let r = PD.B.read(k, { atp: 24500, ltp: 24500, vol: 1 });
  eq(r.ready, false, "no chart snapshot => not ready");
  eq(r.reason, "chart-quiet", "refusal reason names the quiet chart");
  ok(/verdict/i.test(r.detail || ""), "refusal explains that there is no verdict");

  // Snapshot present but multipliers unconfirmed -> still refuse. A ladder
  // alone cannot say whether the inner line is 0.5 or 1 sigma.
  seedStudy(PD, "NIFTY25AUGFUT", 24459.58, 33.6, [0.5, 1.5, 2.5, 3.5]);
  delete PD.state.settings.bandMultipliersBySymbol["NIFTY25AUGFUT"];
  // 1.20.0 ships a PROVEN default ([1,2,3], measured from her own Kite
  // table-view export), so the "unconfirmed" path is now reached by clearing
  // it explicitly rather than by it being null out of the box.
  const savedMult = PD.state.settings.bandMultipliers;
  PD.state.settings.bandMultipliers = null;
  r = PD.B.read(k, { ltp: 24459.58 });
  eq(r.ready, false, "snapshot without confirmed multipliers => not ready");
  eq(r.reason, "multipliers", "refusal names the missing multipliers");
  PD.state.settings.bandMultipliers = savedMult;

  // Confirmed -> sigma is HERS, recovered exactly from the ladder.
  PD.state.settings.bandMultipliersBySymbol["NIFTY25AUGFUT"] = [0.5, 1.5, 2.5, 3.5];
  r = PD.B.read(k, { ltp: 24459.58 });
  ok(r.ready, "confirmed multipliers => ready");
  eq(r.source, "chart", "reading is sourced from the chart");
  near(r.sigma, 33.6, 0.001, "sigma recovered exactly from her band ladder");
  near(r.vwap, 24459.58, 0.001, "vwap is the study midline, not ATP");
  near(r.z, 0, 0.001, "at the midline z is zero");

  const at = (mult) => PD.B.read(k, { ltp: 24459.58 + mult * 33.6 });
  near(at(2).z, 2, 0.001, "z is exact at 2 sigma");
  eq(at(2.5).zone, "sell", "2.5 sigma = sell zone");
  eq(at(3.5).zone, "sell-extreme", "3.5 sigma = sell-extreme");
  eq(at(-2.5).zone, "buy", "-2.5 sigma = buy zone");
  eq(at(-3.5).zone, "buy-extreme", "-3.5 sigma = buy-extreme");
  eq(at(0).zone, "neutral", "at vwap = neutral");

  // Wrong multipliers must be REFUSED, not averaged into a plausible number.
  PD.state.settings.bandMultipliersBySymbol["NIFTY25AUGFUT"] = [1, 2, 3, 4];
  r = PD.B.read(k, { ltp: 24459.58 });
  eq(r.ready, false, "multipliers that don't fit the ladder are refused");
  ok(/multiplier/i.test(r.detail || ""), "and the refusal says so");
  PD.state.settings.bandMultipliersBySymbol["NIFTY25AUGFUT"] = [0.5, 1.5, 2.5, 3.5];

  // A stale snapshot is a dead chart: refuse.
  PD.state.studySnap["NIFTY25AUGFUT"].at = Date.now() - 5 * 60000;
  eq(PD.B.read(k, { ltp: 24459.58 }).reason, "chart-quiet", "a stale snapshot is treated as no chart");
  PD.state.studySnap["NIFTY25AUGFUT"].at = Date.now();

  // The legacy accumulator is reachable, but only on purpose.
  PD.state.settings.sigmaSource = "own";
  let vol = 0;
  for (let i = 0; i < 200; i++) {
    vol += 1000;
    PD.B.tick(k, { atp: 100, ltp: 100 + (i % 2 ? 1 : -1), vol });
  }
  const own = PD.B.read(k, { atp: 100, ltp: 102, vol });
  ok(own.ready && own.source === "own", "comparison mode still works when explicitly chosen");
  near(own.sigma, 1, 0.2, "own accumulator still computes sigma ~1");
  PD.state.settings.sigmaSource = "chart";
}

/* ---------- 5c. NEW: the reading self-verifies ---------- */
{
  const { PD } = fresh();
  const k = "NFO:NIFTY25AUGFUT";
  const MULT = [0.5, 1.5, 2.5, 3.5];

  // A WRONG MIDLINE must be caught automatically. This is the case the user
  // could not check by eye and neither could I: every number stays plausible.
  seedStudy(PD, "NIFTY25AUGFUT", 24459.58, 33.6, MULT);
  const snap = PD.state.studySnap["NIFTY25AUGFUT"];
  const trueMid = snap.bands.mid;
  snap.bands.mid = trueMid + 25;                       // heuristic grabbed the wrong field
  snap.bands.bands = snap.bands.bands.map((b) => ({ ...b, dev: b.value - snap.bands.mid }));
  let r = PD.B.read(k, { ltp: trueMid });
  eq(r.ready, false, "a wrong midline is REFUSED, not silently used");
  ok(/midline/i.test(r.detail || ""), "the refusal names the midline as the problem");
  ok(/off/.test(r.detail || ""), "and quantifies how far off it is");

  // Restore -> symmetric ladder -> accepted.
  seedStudy(PD, "NIFTY25AUGFUT", 24459.58, 33.6, MULT);
  r = PD.B.read(k, { ltp: 24459.58 });
  ok(r.ready, "a symmetric ladder passes the midline check");

  // WRONG MULTIPLIERS: the error message must tell her the right answer.
  PD.state.settings.bandMultipliersBySymbol["NIFTY25AUGFUT"] = [1, 2, 3, 4];
  r = PD.B.read(k, { ltp: 24459.58 });
  eq(r.ready, false, "multipliers that don't fit are refused");
  ok(/1\.0 : 3\.0 : 5\.0 : 7\.0/.test(r.detail || ""),
     "the refusal states the ladder's actual ratio so she can read off the answer");

  // The accepted reading exposes its own per-band working.
  PD.state.settings.bandMultipliersBySymbol["NIFTY25AUGFUT"] = MULT;
  const sg = PD.B.sigmaFromStudy(k, PD.state.studySnap["NIFTY25AUGFUT"], MULT);
  ok(sg.ok && sg.check.length === 4, "every band reports its own implied sigma");
  ok(sg.check.every((c) => Math.abs(c.sigma - 33.6) < 0.01),
     "all four bands agree on sigma — that agreement IS the verification");
  ok(sg.symmetric === true, "symmetry confirmed on an accepted reading");
}

/* ---------- 6. bands: OI four-quadrant regime ---------- */
{
  const { PD } = fresh();
  ok(typeof PD.B.regime === "function", "regime fn exists");
  const now = Date.now();
  const quad = (dPrice, dOi) => {
    const k = `T:${dPrice}${dOi}`;
    PD.B.s[k] = {
      prevVol: null, W: 0, S: 0, ticks: 0, t0: now, zone: "na", lastAlert: 0,
      oi: [
        { ts: now - 16 * 60000, v: 1000000, p: 100 },
        { ts: now, v: 1000000 * (1 + dOi * 0.05), p: 100 * (1 + dPrice * 0.01) },
      ],
    };
    const r = PD.B.regime(k);
    return r && r.label;
  };
  eq(quad(1, 1), "long buildup", "price up + OI up = long buildup");
  eq(quad(-1, 1), "short buildup", "price down + OI up = short buildup");
  eq(quad(1, -1), "short covering", "price up + OI down = short covering");
  eq(quad(-1, -1), "long unwinding", "price down + OI down = long unwinding");
}

/* ---------- 7. hold: R math never invents a number ---------- */
{
  const { PD } = fresh();
  const p = { exchange: "NFO", tradingsymbol: "NIFTY25AUG24500CE", product: "NRML",
    key: "NFO:NIFTY25AUG24500CE:NRML", qty: 75, avgPrice: 100, openedAt: Date.now() - 600000,
    extremes: { high: 130, low: 95 } };
  PD.state.positions[p.key] = p;
  const noStop = PD.H.rMath(p, 110);
  eq(noStop.r, null, "no stop order => r is null, not a guess");

  PD.state.orders.unshift({
    id: "o1", status: "OPEN", type: "SL-M", side: "SELL", exchange: "NFO",
    tradingsymbol: "NIFTY25AUG24500CE", product: "NRML", qty: 75, trigger: 90,
  });
  const withStop = PD.H.rMath(p, 110);
  near(withStop.r, 1, 0.01, "r = +1 at 110 with stop at 90 from entry 100");

  PD.state.orders[0].trigger = 100; // breakeven
  eq(PD.H.rMath(p, 110).r, null, "stop at breakeven => risk 0 => r null (shows 'trade FREE')");
}

/* ---------- 8. chain: Black-76 sanity ---------- */
{
  const { PD } = fresh();
  const call = PD.C.bsPrice(24500, 24500, 30 / 365, 0.15, "CE");
  const put = PD.C.bsPrice(24500, 24500, 30 / 365, 0.15, "PE");
  ok(call > 0 && put > 0, "ATM CE and PE both priced above zero");
  near(call, put, 1, "ATM call ~= put under Black-76");
  const itm = PD.C.bsPrice(24500, 24000, 0, 0.15, "CE");
  near(itm, 500, 0.01, "expiry CE returns intrinsic, not zero");
}

/* ---------- 9. replay sandbox never writes the real key ---------- */
{
  const { PD, ctx } = fresh();
  PD.state.cash = 123456;
  ok(PD.STORE_KEY === "pd_state_v1", "real state key unchanged");
  ok(typeof PD.R.exit === "function", "replay exit exists");
  ok(String(PD.R.start).includes("pd_replay_live") || String(PD.R.save || "").includes("pd_replay_live")
     || fs.readFileSync(path.join(H.ROOT, "src", "replay.js"), "utf8").includes("pd_replay_live"),
     "replay writes to its own sandbox key");
}

/* ---------- 10. sessionCut retention boundary ---------- */
{
  const { PD } = fresh();
  const noonIst = Date.parse("2026-08-14T06:30:00Z"); // 12:00 IST
  const cut = PD.sessionCut(noonIst);
  eq(new Date(cut).toISOString(), "2026-08-14T03:30:00.000Z", "cut is 09:00 IST of the same day");
  const earlyIst = Date.parse("2026-08-14T01:00:00Z"); // 06:30 IST
  ok(PD.sessionCut(earlyIst) < cut, "before 09:00 IST the previous session is still on show");
}

/* ---------- 11. auto-pilot config + guardrails ---------- */
{
  const { PD } = fresh();
  const cfg = PD.A.cfg();
  ok(cfg && cfg.idx && "NIFTY" in cfg.idx, "auto cfg has index toggles");
  eq(PD.A.indexOfKey("NFO:BANKNIFTY25AUGFUT"), "BANKNIFTY", "longest-name match: BANKNIFTY not NIFTY");
  eq(PD.A.indexOfKey("NFO:NIFTY25AUGFUT"), "NIFTY", "NIFTY future detected");
  eq(PD.A.indexOfKey("BFO:SENSEX25AUGFUT"), "SENSEX", "SENSEX future detected");
  ok(PD.A.CUTOFF_MIN > 0, "auto has a fresh-entry cutoff");
}

/* ---------- 12. stats round trips ---------- */
{
  const { PD } = fresh();
  const t = Date.now();
  PD.state.trades = [
    { id: "t2", ts: t, exchange: "NFO", tradingsymbol: "X", segment: "OPT", product: "NRML",
      side: "SELL", qty: 75, price: 120, charges: 20, realized: 1480 },
    { id: "t1", ts: t - 60000, exchange: "NFO", tradingsymbol: "X", segment: "OPT", product: "NRML",
      side: "BUY", qty: 75, price: 100, charges: 20, realized: 0 },
  ];
  const trips = PD.S.roundTrips();
  ok(trips.length === 1, "one round trip reconstructed from two fills");
  ok(trips[0].net > 0, "winning trip is net positive");
}

/* ---------- 13. NEW 1.18.0: pocket gate ---------- */
{
  const { PD } = fresh();
  const realNow = Date.now;
  const at = (hhmm) => {
    const [h, m] = hhmm.split(":").map(Number);
    Date.now = () => Date.UTC(2026, 7, 12, h - 5, m - 30);
  };

  eq(PD.B.depthOf(1.8, PD.state.settings), "shallow", "1.8 sigma = shallow");
  eq(PD.B.depthOf(2.1, PD.state.settings), "pocket", "2.1 sigma = pocket");
  eq(PD.B.depthOf(2.4, PD.state.settings), "pocket", "2.4 sigma = pocket (inclusive)");
  eq(PD.B.depthOf(2.7, PD.state.settings), "stretched", "2.7 sigma = stretched");
  eq(PD.B.depthOf(3.6, PD.state.settings), "extreme", "3.6 sigma = extreme");

  at("10:30");
  ok(PD.B.pocketGate("NFO:NIFTY25AUGFUT", "buy", -2.2).ok, "in-pocket morning fade passes");
  eq(PD.B.pocketGate("NFO:NIFTY25AUGFUT", "buy", -3.4).refusals[0].code, "depth-extreme",
     "3.4 sigma refused as extreme");
  eq(PD.B.pocketGate("NFO:NIFTY25AUGFUT", "buy", -2.7).refusals[0].code, "depth-stretched",
     "2.7 sigma refused as outside pocket");
  at("14:00");
  eq(PD.B.pocketGate("NFO:NIFTY25AUGFUT", "buy", -2.2).refusals[0].code, "late",
     "14:00 fade refused (past 13:15)");
  ok(PD.B.pocketGate("NFO:NIFTY25AUGFUT", "sell", 2.2, { setup: "blast" }).ok,
     "blast is exempt from the fade cutoff — it rides, it doesn't fade");
  at("10:30");
  ok(PD.B.pocketGate("NFO:X", "buy", -2.2).warnings.some((w) => w.code === "dte-unknown"),
     "unknown DTE reported as a warning, never silently passed");
  PD.state.settings.pocketGate = false;
  ok(PD.B.pocketGate("NFO:NIFTY25AUGFUT", "buy", -3.9).ok, "gate off = no refusals (user override respected)");
  PD.state.settings.pocketGate = true;
  Date.now = realNow;
}

/* ---------- 14. NEW: clock + DTE helpers respect the replay clock ---------- */
{
  const { PD } = fresh();
  eq(PD.minutesOf("13:15", 0), 795, "13:15 parses to 795 minutes");
  eq(PD.minutesOf("garbage", 42), 42, "unparseable time falls back");
  eq(PD.minutesOf("25:00", 42), 42, "out-of-range time falls back");
  const realNow = Date.now;
  Date.now = () => Date.UTC(2026, 7, 12, 5, 0);      // 10:30 IST
  eq(PD.istMinutes(), 630, "istMinutes built from Date.now (replay-safe)");
  eq(PD.istDay(), "2026-08-12", "istDay built from Date.now");
  Date.now = realNow;
  const src = fs.readFileSync(path.join(H.ROOT, "src", "core.js"), "utf8");
  const clockFns = src.slice(src.indexOf("PD.istNow"), src.indexOf("PD.posKey"));
  ok(!/new Date\(\)/.test(clockFns), "no bare new Date() in clock helpers (bypasses the replay patch)");
}

/* ---------- 15. NEW: auto-pilot obeys the gate ---------- */
{
  const { PD } = fresh();
  PD.state.auto.on = true;
  seedStudy(PD, "NIFTY25AUGFUT", 24500, 20, [0.5, 1.5, 2.5, 3.5]);
  const realNow = Date.now;
  const at = (hhmm) => {
    const [h, m] = hhmm.split(":").map(Number);
    const t = Date.UTC(2026, 7, 12, h - 5, m - 30);
    PD.state.studySnap["NIFTY25AUGFUT"].at = t;   // keep the chart "live"
    Date.now = () => t;
  };
  const skips = [];
  PD.on("auto-event", (e) => { if (e.kind === "skip") skips.push(e.refusal); });
  at("10:30");
  PD.A.onZoneAlert({ key: "NFO:NIFTY25AUGFUT", zone: "buy", z: -3.6 });
  PD.A.onZoneAlert({ key: "NFO:NIFTY25AUGFUT", zone: "buy", z: -2.7 });
  at("14:00");
  PD.A.onZoneAlert({ key: "NFO:NIFTY25AUGFUT", zone: "buy", z: -2.2 });
  eq(skips, ["depth-extreme", "depth-stretched", "late"], "auto-pilot refuses deep, stretched and late fades");
  eq(PD.A.st("NIFTY").refusals, 3, "refusals counted");
  eq(PD.A.st("NIFTY").refusalBy["depth-extreme"], 1, "refusals counted by reason");
  Date.now = realNow;
}

/* ---------- 16. NEW: band snapshot ships pocket bounds to the chart ---------- */
{
  const { PD } = fresh();
  seedStudy(PD, "NIFTY25AUGFUT", 24500, 20, [0.5, 1.5, 2.5, 3.5]);
  let vol = 0;
  for (let i = 0; i < 200; i++) {
    vol += 1000;
    PD.B.tick("NFO:NIFTY25AUGFUT", { atp: 24500, ltp: 24500 + (i % 2 ? 5 : -5), vol });
  }
  const snap = PD.state.bandSnap["NIFTY25AUGFUT"];
  ok(!!snap, "bandSnap written for the chart");
  ok(snap && snap.sigma > 0 && snap.lo === 2 && snap.hi === 2.4, "snapshot carries sigma and pocket bounds");

  const bridge = require(path.join(H.ROOT, "src", "chart-bridge.js"));
  const now = Date.now();
  ok(Object.keys(bridge.bandSnapFrom({ bandSnap: { X: { sigma: 5, at: now } } }, now)).length === 1,
     "bridge passes a fresh band snapshot");
  ok(Object.keys(bridge.bandSnapFrom({ bandSnap: { X: { sigma: 5, at: now - 200000 } } }, now)).length === 0,
     "bridge drops a stale band snapshot (a stale pocket is worse than none)");
}

/* ---------- 17. NEW: no drift between manifest, popup and PD.VERSION ---------- */
{
  const { PD } = fresh();
  const man = JSON.parse(fs.readFileSync(path.join(H.ROOT, "manifest.json"), "utf8"));
  eq(man.version, PD.VERSION, "manifest version matches PD.VERSION");

  const manFiles = man.content_scripts
    .find((c) => (c.js || []).includes("src/core.js")).js;
  const popup = fs.readFileSync(path.join(H.ROOT, "popup", "popup.js"), "utf8");
  const listed = (/const CONTENT_FILES = \[([\s\S]*?)\];/.exec(popup) || [])[1] || "";
  const popupFiles = (listed.match(/"([^"]+)"/g) || []).map((x) => x.replace(/"/g, ""));
  eq(popupFiles, manFiles, "popup CONTENT_FILES matches the manifest exactly (auto.js bug)");

  const main = fs.readFileSync(path.join(H.ROOT, "src", "main.js"), "utf8");
  ok(!/["'`]v?1\.\d+\.\d+["'`]/.test(main), "main.js has no hardcoded version literal");
  const ui = fs.readFileSync(path.join(H.ROOT, "src", "ui.js"), "utf8");
  ok(!/["'`]v1\.\d+\.\d+/.test(ui), "ui.js has no hardcoded version literal");
}

/* ---------- 18. NEW: no window.prompt anywhere ---------- */
{
  const srcAll = fs.readdirSync(path.join(H.ROOT, "src"))
    .map((f) => fs.readFileSync(path.join(H.ROOT, "src", f), "utf8")).join("\n");
  ok(!/(^|[^.\w])prompt\s*\(/.test(srcAll), "no window.prompt() — the panel owns its own dialogs");
}

/* ---------- 19. NEW: CSS is in sync with its generated copy ---------- */
{
  const css = fs.readFileSync(path.join(H.ROOT, "src", "panel.css"), "utf8");
  const gen = fs.readFileSync(path.join(H.ROOT, "src", "panel-css.js"), "utf8");
  const vm2 = require("vm");
  const ctx2 = vm2.createContext({});
  vm2.runInContext(gen, ctx2);
  ok(ctx2.PD_CSS === css, "panel-css.js matches panel.css (run tools/build-css.js)");
  ok(!/--fg3:\s*#6b7a8d/.test(css), "the failing-contrast fg3 is gone");
  ok(/white-space:\s*nowrap/.test(css.slice(css.indexOf(".pd-tab {"), css.indexOf(".pd-tab:hover"))),
     "tab labels cannot wrap");
}

/* ---------- 20. NEW: diagnostics ---------- */
{
  const { PD } = fresh();
  const list = PD.DIAG.run();
  ok(list.length >= 6, "self-check produces a meaningful number of checks");
  ok(list.every((c) => c.id && c.title && ["ok", "warn", "bad"].includes(c.level)),
     "every check is well-formed");
  ok(list.filter((c) => c.level !== "ok").every((c) => c.detail),
     "every problem explains itself");
  const txt = PD.DIAG.text();
  ok(txt.includes("self-check") && txt.includes("environment"),
     "report has both the verdict and the raw environment");
  // A crashing check must not take the panel down with it.
  PD.DIAG.CHECKS.push(function boom() { throw new Error("kaboom"); });
  const after = PD.DIAG.run();
  ok(after.some((c) => c.id === "check-error"), "a crashing check reports itself instead of killing the pane");
  PD.DIAG.CHECKS.pop();
}

/* ---------- 21. NEW: paint coalescing ---------- */
{
  const { PD } = fresh();
  let n = 0;
  PD.schedulePaint("a", () => n++);
  PD.schedulePaint("a", () => n++);   // same key replaces
  PD.schedulePaint("b", () => n++);
  eq(n, 0, "nothing painted synchronously");
  PD.flushPaint();
  eq(n, 2, "three requests across two keys coalesce to two paints");
  PD.schedulePaint("c", () => { throw new Error("bad paint"); });
  PD.flushPaint();
  ok(true, "a throwing paint job does not propagate");
}

/* ---------- 22. 1.20.0: study-snapshot PROVENANCE ----------
 * Age says "is the chart frame alive". It does NOT say "is the chart showing
 * the day we are asking about". A FRESH snapshot of the WRONG DAY was reaching
 * read() and producing confident, plausible, wrong numbers. */
{
  const { PD } = fresh();
  const k = "NFO:NIFTY25AUGFUT";
  seedStudy(PD, "NIFTY25AUGFUT", 24400, 12, [1, 2, 3]);

  // Today's bar -> accepted.
  PD.state.studySnap.NIFTY25AUGFUT.barDt = Date.now();
  ok(!!PD.B.studyFor(k), "snapshot from TODAY is accepted");
  ok(PD.B.read(k, { ltp: 24424 }).ready, "and produces a verdict");

  // Same freshness, but the bar belongs to another session (the chart is
  // parked on a past day — exactly what 'Chart se' import leaves behind).
  PD.state.studySnap.NIFTY25AUGFUT.barDt = Date.now() - 4 * 86400000;
  eq(PD.B.studyFor(k), null, "fresh snapshot of ANOTHER DAY is refused");
  const r = PD.B.read(k, { ltp: 24424 });
  eq(r.ready, false, "no verdict off a foreign-day ladder");
  eq(r.reason, "chart-quiet", "and it refuses rather than inventing one");
}

/* ---------- 23. 1.20.0: sigma during a REPLAY ----------
 * The chart shows TODAY; the replay is another day. Chart sigma cannot answer
 * that question at all, so the accumulator built from the REPLAYED ticks is
 * used and labelled own-replay. Refusing outright would silently kill the
 * auto-pilot backtest, which is the reason replay exists. */
{
  const { PD } = fresh();
  const k = "NFO:NIFTY25AUGFUT";
  seedStudy(PD, "NIFTY25AUGFUT", 26000, 40, [1, 2, 3]);   // TODAY's live ladder
  PD.state.studySnap.NIFTY25AUGFUT.barDt = Date.now();

  // Pretend a replay of an older day is running.
  PD.R.active = true;
  PD.R.rec = { day: "2026-08-04" };
  // Accumulator primed from the replayed ticks: vwap 24400, sigma 10.
  PD.B.s[k] = { prevVol: 1, W: 100, S: 100 * 100, ticks: 500, t0: Date.now() - 3600000,
                zone: "na", lastAlert: 0, oi: [] };

  const rep = PD.B.read(k, { ltp: 24380, atp: 24400, vol: 1e6 });
  ok(rep.ready, "replay still gets a verdict");
  eq(rep.source, "own-replay", "and it is LABELLED as the replay accumulator");
  near(rep.vwap, 24400, 0.01, "vwap comes from the replayed session, not the live chart");
  near(rep.sigma, 10, 0.01, "sigma likewise");
  near(rep.z, -2, 0.01, "so z is a real number for THAT day (not -40 off today's ladder)");

  // The live ladder must never leak in.
  ok(rep.vwap !== 26000 && rep.sigma !== 40, "today's VWAP/sigma did not reach the replay");

  // Opt-out: refuse instead.
  PD.state.settings.replaySigma = "refuse";
  const q = PD.B.read(k, { ltp: 24380, atp: 24400, vol: 1e6 });
  eq(q.ready, false, "replaySigma=refuse makes the replay verdict go quiet");
  eq(q.reason, "replay-chart", "with a reason that names the day mismatch");

  PD.R.active = false; PD.R.rec = null;
}

/* ---------- 24. 1.20.0: band multipliers default to the PROVEN ladder ----------
 * Settled from her own Kite table-view export: SDVWAP1/2/3, ratio 1:2:3. */
{
  const { PD } = fresh();
  eq(JSON.stringify(PD.state.settings.bandMultipliers), "[1,2,3]",
     "default ladder is 1:2:3 (three bands, not four, no half-steps)");
  const k = "NFO:NIFTY25AUGFUT";
  // Real numbers off the CSV: 14 Aug 12:00 bar.
  seedStudy(PD, "NIFTY25AUGFUT", 24394.93, 12.00, [1, 2, 3]);
  PD.state.studySnap.NIFTY25AUGFUT.barDt = Date.now();
  delete PD.state.settings.bandMultipliersBySymbol["NIFTY25AUGFUT"];
  const r = PD.B.read(k, { ltp: 24385.10 });
  ok(r.ready, "her real ladder reads cleanly with the shipped default");
  near(r.sigma, 12.00, 0.01, "sigma recovered exactly from the CSV bar");
  near(r.z, -0.82, 0.01, "and z matches the hand-computed value");
}

/* ---------- 25. 1.20.0: thesis reads the UNDERLYING, in the right direction ----
 * Keyed on the option with direction from qty sign, a long PUT that was working
 * read as BROKEN — from the one feature meant to stop her panicking out. */
{
  const { PD } = fresh();
  PD.Inst.loaded.NFO = [
    { exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", name: "NIFTY", instrument_type: "FUT", expiry: "2026-08-27", lot_size: 75 },
    { exchange: "NFO", tradingsymbol: "NIFTY18AUG24500CE", name: "NIFTY", instrument_type: "CE", expiry: "2026-08-18", strike: 24500, lot_size: 75 },
    { exchange: "NFO", tradingsymbol: "NIFTY18AUG24500PE", name: "NIFTY", instrument_type: "PE", expiry: "2026-08-18", strike: 24500, lot_size: 75 },
  ];
  const mk = (sym, qty) => ({ exchange: "NFO", tradingsymbol: sym, segment: PD.SEGMENTS.OPT, qty,
    avgPrice: 150, key: `NFO:${sym}:NRML` });

  eq(PD.H.thesisKey(mk("NIFTY18AUG24500CE", 75)), "NFO:NIFTY25AUGFUT",
     "an option's thesis is read from its FUTURE, not its own premium chart");
  eq(PD.H.thesisSide(mk("NIFTY18AUG24500CE", 75)), "buy",  "long CE = bullish");
  eq(PD.H.thesisSide(mk("NIFTY18AUG24500PE", 75)), "sell", "long PE = BEARISH (was 'buy' before 1.20.0)");
  eq(PD.H.thesisSide(mk("NIFTY18AUG24500CE", -75)), "sell", "short CE = bearish");
  eq(PD.H.thesisSide(mk("NIFTY18AUG24500PE", -75)), "buy",  "short PE = bullish");

  const fut = { exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: PD.SEGMENTS.FUT, qty: -75, avgPrice: 24400 };
  eq(PD.H.thesisKey(fut), "NFO:NIFTY25AUGFUT", "a future is its own thesis instrument");
  eq(PD.H.thesisSide(fut), "sell", "short future = bearish");

  // The inversion, end to end: futures confirming a DOWN move, holding a PUT.
  let askedFor = null;
  PD.B.touchVerdict = (key, zone) => { askedFor = { key, zone }; return zone === "sell"
    ? { score: 2, bits: ["OI ✓", "CVD ✓"] } : { score: -2, bits: ["✗"] }; };
  const th = PD.H.thesis("NFO:NIFTY18AUG24500PE", mk("NIFTY18AUG24500PE", 75));
  eq(askedFor.key, "NFO:NIFTY25AUGFUT", "verdict asked on the future");
  eq(askedFor.zone, "sell", "for the bearish side");
  eq(th.label, "INTACT", "a working long PUT reads INTACT (it read BROKEN before 1.20.0)");
  eq(th.on, "NIFTY25AUGFUT", "and the card says which instrument it was read from");
}

/* ---------- 26. 1.20.0: a PARTIAL chart engine is still usable ----------
 * The 1.19.x duck-type required setPeriodicity+setRange, which drawing,
 * collecting and the study probe never use — so a partial engine lost the
 * overlay, the import AND the probe, all reported as "no engine here". */
{
  const vm = require("vm");
  const win = {
    setTimeout, clearTimeout, setInterval: () => 0, clearInterval: () => {},
    console: { log() {}, warn() {}, error() {} }, JSON, Array, Object, Math, isFinite, String, Number, Date,
    location: { origin: "https://kite.zerodha.com" }, _l: {},
  };
  win.window = win;
  win.addEventListener = (t, f) => { (win._l[t] = win._l[t] || []).push(f); };
  win.document = { querySelectorAll: () => [], getElementById: () => null };
  vm.createContext(win);
  vm.runInContext(fs.readFileSync(path.join(H.ROOT, "src", "chart-draw.js"), "utf8"), win, { filename: "chart-draw.js" });

  const sent = [];
  win.postMessage = (m) => sent.push(m);
  // A chart that can be COLLECTED from but cannot change its own timeframe.
  win.stxx = { chart: { symbol: "NIFTY25AUGFUT",
    dataSet: [{ DT: new Date("2026-08-13T03:45:00Z"), Open: 24400, High: 24410, Low: 24390, Close: 24405, Volume: 100 }] } };
  win.__pdChartTest.chartReq({ id: "p1", kind: "collect" });
  ok(sent.length === 1 && sent[0].__paperdesk_chartres.ok,
     "a partial engine still answers collect (replay import keeps working)");
  eq(sent[0].__paperdesk_chartres.id, "p1", "with the right request id");

  // frame is the only thing that genuinely needs those methods -> honest refusal.
  sent.length = 0;
  win.__pdChartTest.chartReq({ id: "p2", kind: "frame", t0: 1, t1: 2 });
  const fr = sent[0] && sent[0].__paperdesk_chartres;
  ok(fr && fr.ok === false, "frame refuses on a partial engine");
  ok(/timeframe|1m/i.test(fr.error || ""), "and the refusal is about the timeframe API, not 'no engine'");

  // A full engine is still preferred and unlabelled.
  win.stxx.setRange = (o, cb) => cb();
  win.stxx.setPeriodicity = (p, cb) => cb();
  win.stxx.pixelFromPrice = () => 0;
  ok(!/partial/.test(win.__pdChartTest.status().foundVia || ""), "a full engine is not labelled partial");
}

/* ---------- 27. 1.20.0: COLD START must not deadlock ----------
 * publishStudySnap() used to sit AFTER the "nothing to draw" early return, so
 * on a fresh session (no levels, no events, no snaps) the chart never published
 * its study -> bands.js had no sigma -> read() refused -> no zone alert, no
 * marker, nothing to draw -> still never published. The chart could only start
 * supplying sigma once something was already on it. */
{
  const vm2 = require("vm");
  const noop = () => {};
  const mkCtx = () => ({ save: noop, restore: noop, beginPath: noop, moveTo: noop, lineTo: noop,
    stroke: noop, setLineDash: noop, fillRect: noop, fillText: noop, arc: noop, fill: noop,
    closePath: noop, strokeRect: noop, rect: noop, clip: noop, measureText: () => ({ width: 40 }),
    set strokeStyle(v) {}, set fillStyle(v) {}, set globalAlpha(v) {}, set lineWidth(v) {},
    set font(v) {}, set textBaseline(v) {}, set textAlign(v) {} });
  const w = { setTimeout, clearTimeout, setInterval: () => 0, clearInterval: noop,
    console: { log: noop, warn: noop, error: noop }, JSON, Array, Object, Math, isFinite, String, Number, Date,
    location: { origin: "https://kite.zerodha.com" }, _l: {} };
  w.window = w; w.addEventListener = (t, f) => { (w._l[t] = w._l[t] || []).push(f); };
  w.document = { querySelectorAll: () => [], getElementById: () => null };
  vm2.createContext(w);
  vm2.runInContext(fs.readFileSync(path.join(H.ROOT, "src", "chart-draw.js"), "utf8"), w, { filename: "chart-draw.js" });

  // HER REAL FIELD NAMES, verbatim from the Kite table-view export (U+200C).
  const Z = "\u200c";
  const bar = { DT: new Date("2026-08-14T05:00:00Z"), Open: 24400.1, High: 24403.9, Low: 24376.1,
    Close: 24377.9, Volume: 3400,
    [`Pivot ${Z}Pivot Points${Z} (standard,n)`]: 24455.57,
    [`Support 1 ${Z}Pivot Points${Z} (standard,n)`]: 24397.13,
    [`VWAP ${Z}VWAP${Z} (y,y,y)`]: 24401.54,
    [`SDVWAP1+ ${Z}VWAP${Z} (y,y,y)`]: 24412.32, [`SDVWAP1- ${Z}VWAP${Z} (y,y,y)`]: 24390.76,
    [`SDVWAP2+ ${Z}VWAP${Z} (y,y,y)`]: 24423.10, [`SDVWAP2- ${Z}VWAP${Z} (y,y,y)`]: 24379.98,
    [`SDVWAP3+ ${Z}VWAP${Z} (y,y,y)`]: 24433.88, [`SDVWAP3- ${Z}VWAP${Z} (y,y,y)`]: 24369.20 };

  let snap = null;
  w.postMessage = (m) => { if (m && m.__paperdesk_studysnap) snap = m.__paperdesk_studysnap; };
  w.stxx = { chart: { symbol: "NIFTY25AUGFUT", dataSet: [bar], context: mkCtx(),
      panel: { top: 0, bottom: 400, left: 0, right: 800 }, width: 800 },
    pixelFromPrice: () => 100, pixelFromDate: () => 100,
    setRange: (o, c) => c && c(), setPeriodicity: (p2, c) => c && c(), layout: {} };

  // NOTHING seeded — the cold-start case.
  w.__pdChartTest.draw();
  ok(!!snap, "COLD START: the study publishes with nothing else on the chart");
  ok(snap && snap.hasStudy && snap.bands, "and it carries a parsed ladder");

  // Her real names must parse into the right midline and ladder.
  eq(snap.bands.mid, 24401.54, "midline picked from her VWAP field");
  const devs = snap.bands.bands.map((b) => Math.abs(b.dev)).filter((v, i, a) => a.indexOf(v) === i).sort((x, y) => x - y);
  eq(devs.map((d) => +d.toFixed(2)), [10.78, 21.56, 32.34], "ladder = 1 : 2 : 3 off her real fields");
  ok(snap.bands.pivots.length >= 2, "pivots survive the (case-insensitive) match");
  ok(snap.barDt > 0, "and the bar's day is stamped for the provenance check");

  // End to end: her fields -> the shipped default -> the CSV's own numbers.
  const { PD } = fresh();
  PD.state.studySnap = { NIFTY25AUGFUT: Object.assign({}, snap, { at: Date.now(), barDt: Date.now() }) };
  const r = PD.B.read("NFO:NIFTY25AUGFUT", { ltp: 24377.90 });
  ok(r.ready, "read() is ready straight off her chart with no configuration");
  near(r.vwap, 24401.54, 0.01, "vwap matches the CSV");
  near(r.sigma, 10.78, 0.01, "sigma matches the CSV");
  near(r.z, -2.193, 0.01, "z matches the hand-computed value");
  eq(r.zone, "buy", "and it lands in her buy zone");
}

/* ---------- 28. 1.20.0: the volume profile / POC ----------
 * Three bugs, all first visible only when the engine met a real session. */
{
  const { PD } = fresh();
  const K = "NFO:NIFTY25AUGFUT";
  const feed = (k, px, vol, lq) => PD.F.tick(k, { ltp: px, bid: px - 0.05, ask: px + 0.05,
    vol, lastQty: lq == null ? 25 : lq, ts: Date.now() });

  // (a) BUCKET RESOLUTION. The old flat ~5bps rule gave a 12.25-POINT bucket on
  // NIFTY — coarser than one sigma — so the POC could not resolve anything the
  // bands could not, and sat frozen all day.
  let cum = 0;
  for (let i = 0; i < 400; i++) { cum += 60; feed(K, 24400 + Math.sin(i / 20) * 50, cum); }
  const st = PD.F.s[K];
  ok(st.bucketSize <= 2, "NIFTY bucket is finer than 2 points (was 12.25)");
  const ps = PD.F.profileStats(K);
  ok(ps.rows.length >= 30, "a real range produces a usable number of buckets");

  // …and the same rule must not explode on a cheap option.
  const OPT = "NFO:NIFTY18AUG24800CE";
  let c2 = 0;
  for (let i = 0; i < 600; i++) { c2 += 20; feed(OPT, 12 + Math.sin(i / 15) * 7, c2); }
  const os = PD.F.profileStats(OPT);
  ok(os.rows.length <= PD.F.MAX_BUCKETS, "a Rs 12 option stays under the bucket cap");
  ok(os.rows.length >= 20, "and still has enough resolution to mean something");

  // (b) COARSEN keeps every unit of volume — merging must not lose any.
  const before = PD.F.s[OPT].totalVol;
  const sumBefore = Object.values(PD.F.s[OPT].buckets).reduce((a, b) => a + b, 0);
  PD.F.coarsen(PD.F.s[OPT]);
  const sumAfter = Object.values(PD.F.s[OPT].buckets).reduce((a, b) => a + b, 0);
  eq(sumAfter, sumBefore, "coarsen conserves volume");
  eq(PD.F.s[OPT].totalVol, before, "and leaves the running total alone");

  // (c) POC MIGRATES. Pile volume at a new price and the POC must move to it —
  // she asked this directly: is it live, or printed once in the morning?
  const poc0 = PD.F.profileStats(K).poc;
  for (let i = 0; i < 300; i++) { cum += 900; feed(K, 24447.5, cum); }
  const poc1 = PD.F.profileStats(K).poc;
  ok(poc1 !== poc0, "POC moved when volume piled up elsewhere");
  near(poc1, 24447.5, 2, "POC sits on the new high-volume price");
  const vaStats = PD.F.profileStats(K);
  // The value area CONTAINS the POC. It can be one-sided when the POC sits at
  // an extreme of the day's range, so this is <= / >=, not < / >.
  ok(vaStats.val <= poc1 && vaStats.vah >= poc1, "value area contains the POC");
  const inVa = vaStats.rows.filter((r) => r.p >= vaStats.val && r.p <= vaStats.vah)
    .reduce((a, r) => a + r.v, 0);
  ok(inVa >= vaStats.total * 0.7 - 1, "value area really does cover 70% of the volume");
}

/* ---------- 28b. 1.21.2: VPIN toxicity, NIFTY FUT only ----------
 * Volume buckets of |buy-sell|/V; percentile of the session's own readings;
 * withheld below VPIN_MINH buckets; never computed on an option's thin tape. */
{
  const { PD } = fresh();
  const K = "NFO:NIFTY25AUGFUT";
  const feed = (k, px, vol) => PD.F.tick(k, { ltp: px, bid: px - .05, ask: px + .05, vol, lastQty: 25, ts: Date.now() });
  const vpinAlerts = [];
  PD.on("flow-alert", (e) => { if (e.kind === "vpin") vpinAlerts.push(e); });

  // one-sided flow: every trade lifts the ask -> each bucket is pure buy
  let cum = 0;
  const V = PD.F.VPIN_V;
  for (let i = 0; i < 12; i++) { cum += V; feed(K, 24400.05 + i, cum); }
  const st = PD.F.s[K];
  // the FIRST tick is baseline (prevVol 0 -> delta unknowable, only the
  // coalesced lastQty counts), so 12 feeds close 11 buckets, not 12
  eq(st.vpHist.length, 11, "12 feeds = 1 baseline + 11 full buckets");
  near(st.vpin, 1, 0.01, "perfectly one-sided flow reads VPIN ~1");
  ok(st.vpPct != null, "past VPIN_MINH the percentile is spoken");

  // percentile was withheld during warm-up (fresh instrument, few buckets)
  const K2 = "NFO:NIFTY25SEPFUT";
  let c2 = 0;
  for (let i = 0; i < 3; i++) { c2 += V; feed(K2, 24500.05 + i, c2); }
  eq(PD.F.s[K2].vpPct, null, "below VPIN_MINH the percentile stays null");
  ok(PD.F.s[K2].vpin > 0, "…but the raw reading itself exists");

  // an option never grows a VPIN, no matter how much it trades
  const OPT = "NFO:NIFTY18AUG24800CE";
  let c3 = 0;
  for (let i = 0; i < 5; i++) { c3 += V; feed(OPT, 120 + i, c3); }
  eq(PD.F.s[OPT].vpHist.length, 0, "options are excluded from VPIN");

  // the burst read fired ONCE, on the crossing — not on every bucket after
  eq(vpinAlerts.length, 1, "vpin alert fires once on the 90th-pct crossing");
  eq(vpinAlerts[0].pct, 100, "…carrying the percentile it crossed at");
  eq(vpinAlerts[0].lean, 0, "…and an honest 0 lean when the CVD series is too short");

  // the snapshot ships it for the future and omits it for the option
  PD.F.s[K].lastSnap = 0; PD.F.snapshot(K, { ltp: 24412 });
  ok(PD.state.flowSnap["NIFTY25AUGFUT"].vpin, "flowSnap carries vpin for the FUT");
  PD.F.s[OPT].lastSnap = 0; PD.F.snapshot(OPT, { ltp: 125 });
  eq(PD.state.flowSnap["NIFTY18AUG24800CE"].vpin, undefined, "and omits it for the option");
}

/* ---------- 29. 1.20.0: a new session starts a NEW profile ----------
 * PD.F.s is in memory and was only cleared by a page reload. A Kite tab left
 * open over a weekend carried Friday's buckets into Monday, so the POC was a
 * BLEND of two sessions — and Friday's prevVol pinned the volume delta at 0
 * until Monday's cumulative volume passed the whole previous day. */
{
  const { PD } = fresh();
  const K = "NFO:NIFTY25AUGFUT";
  const feed = (px, vol) => PD.F.tick(K, { ltp: px, bid: px - .05, ask: px + .05, vol, lastQty: 25, ts: Date.now() });

  let cum = 0;
  for (let i = 0; i < 300; i++) { cum += 500; feed(24400 + (i % 30), cum); }
  const friday = PD.F.profileStats(K);
  ok(friday.rows.length > 10, "Friday built a profile");
  const fridayVol = PD.F.s[K].totalVol;

  // (a) the day changed under a tab that was never reloaded
  PD.F.s[K].day = "2026-08-14";
  const realIstDay = PD.istDay;
  PD.istDay = () => "2026-08-17";
  feed(24460, 900);
  const monday = PD.F.profileStats(K);
  eq(monday.rows.length, 1, "Monday starts from ONE bucket, not Friday's profile");
  ok(PD.F.s[K].totalVol < fridayVol / 100, "and Friday's volume is gone");
  ok(PD.F.s[K].cvd === 0 || Math.abs(PD.F.s[K].cvd) < 1000, "CVD restarted too");
  PD.istDay = realIstDay;

  // (b) the same day, but the exchange's cumulative counter restarts
  const { PD: PD2 } = fresh();
  const f2 = (px, vol) => PD2.F.tick(K, { ltp: px, bid: px - .05, ask: px + .05, vol, lastQty: 25, ts: Date.now() });
  let c = 0;
  for (let i = 0; i < 200; i++) { c += 700; f2(24400 + (i % 20), c); }
  const big = PD2.F.s[K].totalVol;
  f2(24455, 400);                       // volume went BACKWARDS
  ok(PD2.F.s[K].totalVol < big / 50, "a backwards volume counter also resets the profile");
  // and the delta is usable immediately afterwards, not pinned at zero
  f2(24456, 1200);
  ok(PD2.F.s[K].totalVol > 0, "volume delta works from the first bar of the new session");
}

/* ---------- 30. 1.20.0: the clock on screen ----------
 * PD.istNow() returns a Date shifted +5:30 so its UTC fields read as IST. Four
 * display sites handed it to PD.hhmm(), which reads getHours() — so a browser
 * already in IST applied the offset a SECOND time and a real 12:51 rendered as
 * 18:21. Spotted by the user on her own screen, not by any test. */
{
  const { PD } = fresh();
  const cases = [
    ["2026-08-17T03:45:00Z", "09:15"],   // market open
    ["2026-08-17T07:21:00Z", "12:51"],   // the reading she questioned
    ["2026-08-17T10:00:00Z", "15:30"],   // close
    ["2026-08-16T20:00:00Z", "01:30"],   // past IST midnight — must not wrap wrong
  ];
  for (const [iso, want] of cases) {
    eq(PD.istClock(Date.parse(iso)), want, `istClock ${iso} -> ${want} IST`);
  }
  // istClock must agree with istMinutes, which the cutoffs are judged on —
  // a clock that disagrees with the rule it displays is worse than no clock.
  for (const [iso] of cases) {
    const t = Date.parse(iso);
    const [h, m] = PD.istClock(t).split(":").map(Number);
    eq(h * 60 + m, PD.istMinutes(t), `clock matches istMinutes at ${iso}`);
  }
  // and the old double-shift must not come back anywhere
  const src = ["bands", "diag", "ui", "auto", "engine", "replay", "flow", "chain"]
    .map((f) => fs.readFileSync(path.join(H.ROOT, "src", f + ".js"), "utf8")).join("\n");
  ok(!/hhmm\(\s*PD\.istNow\(\)\s*\)/.test(src),
     "no display site hands a shifted Date to a local-time formatter");
}

/* ---------- 31. 1.20.0: EVERY setting must be reachable from the UI ----------
 * The pocket gate shipped as "a setting, not a constant, so the thresholds stay
 * hers to move" — with no control anywhere. The one thing that blocked her
 * trades could not be switched off, and nobody noticed until she looked at the
 * Funds tab and said so. This test is the permanent version of that look. */
{
  const { PD } = fresh();
  const ui = fs.readFileSync(path.join(H.ROOT, "src", "ui.js"), "utf8");
  const controls = new Set();
  for (const m of ui.matchAll(/data-s="([a-zA-Z][a-zA-Z0-9]*)"/g)) controls.add(m[1]);
  for (const m of ui.matchAll(/\b(?:chkLine|numLine)\(\s*"([a-zA-Z][a-zA-Z0-9]*)"/g)) controls.add(m[1]);

  // canary: the audit itself must work before its verdict means anything
  ok(controls.has("realistic"), "control scan works (finds a known control)");

  /* chartLayers is an OBJECT setting: one checkbox per layer, marked data-layer.
   * Rather than exempt it, require every sub-key to have its own control. */
  const layerControls = new Set([
    // the attribute is emitted by a helper, so scan the CALLS as well as any
    // literal attributes — scanning only the literal form found zero and would
    // have "passed" the moment the exempt list was used instead
    ...[...ui.matchAll(/data-layer="([a-zA-Z]+)"/g)].map((m) => m[1]),
    ...[...ui.matchAll(/\blayerLine\(\s*"([a-zA-Z]+)"/g)].map((m) => m[1]),
  ]);
  ok(layerControls.has("cvd"), "chart-layer control scan works (finds a known switch)");
  const missingLayers = Object.keys(PD.DEFAULT_SETTINGS.chartLayers || {})
    .filter((k) => !layerControls.has(k));
  ok(missingLayers.length === 0,
     "every chart layer has its own switch — missing: " + missingLayers.join(", "));
  const orphanLayers = [...layerControls].filter((k) => !(k in (PD.DEFAULT_SETTINGS.chartLayers || {})));
  ok(orphanLayers.length === 0,
     "no chart-layer switch writes a layer that does not exist: " + orphanLayers.join(", "));

  const exempt = {
    chartLayers: "Funds > chart layers, one data-layer checkbox per key (asserted above)",
    paused: "toolbar switch, not a Funds row",
    startingCapital: "Funds > capital reset box",
    bandMultipliers: "Funds > band multipliers ladder",
    bandMultipliersBySymbol: "Funds > band multipliers, per symbol",
    sigmaMaxAgeMs: "Funds > shown in seconds as sigmaMaxAgeSec",
    tapeEvents: "Funds > TapeMap tape, one data-ev checkbox per kind",
  };
  const missing = Object.keys(PD.DEFAULT_SETTINGS)
    .filter((k) => !controls.has(k) && !exempt[k]);
  ok(missing.length === 0, "every setting is reachable from the UI — missing: " + missing.join(", "));

  const orphan = [...controls].filter((c) => !(c in PD.DEFAULT_SETTINGS) && c !== "sigmaMaxAgeSec");
  ok(orphan.length === 0, "no control writes a setting that does not exist: " + orphan.join(", "));
}

/* ---------- 32. 1.20.0: no display site double-shifts the clock ----------
 * PD.istNow() is +5:30 already; handing it to a getHours() formatter applies
 * the browser's IST offset a second time (12:51 rendered as 18:21). */
{
  const src = fs.readdirSync(path.join(H.ROOT, "src"))
    .filter((f) => f.endsWith(".js"))
    .map((f) => fs.readFileSync(path.join(H.ROOT, "src", f), "utf8")).join("\n");
  ok(!/(?:hhmm|timeStr)\(\s*PD\.(?:E\.)?istNow\(\)/.test(src),
     "no shifted Date is handed to a local-time formatter");
  ok(!/PD\.istNow\(\)[^;\n]*\.get(?:Hours|Minutes)\b/.test(src),
     "PD.istNow() is never read with local getHours/getMinutes");
}

/* ---------- 33. 1.20.0: every class the UI emits must HAVE a style ----------
 * When panel-css.js was extracted into panel.css in 1.18.0, thirteen classes
 * were dropped. Nothing referenced them in CSS, so nothing failed at build
 * time — the markup just rendered unstyled. The replay control strip stacked
 * vertically down the left edge of Kite, the Trending OI needle vanished and
 * the option-chain table lost its grid. It shipped that way through 1.19.1 and
 * 1.20.0 and was only found when the user ran a replay and looked. */
{
  const css = fs.readFileSync(path.join(H.ROOT, "src", "panel.css"), "utf8");
  const ui = fs.readFileSync(path.join(H.ROOT, "src", "ui.js"), "utf8");

  // classes the UI actually puts in the DOM
  const used = new Set();
  for (const m of ui.matchAll(/class="([^"]*)"/g))
    for (const c of m[1].split(/\s+/)) if (/^pd-[a-z0-9-]+$/.test(c)) used.add(c);
  for (const m of ui.matchAll(/classList\.(?:add|toggle|remove)\(\s*"(pd-[a-z0-9-]+)"/g)) used.add(m[1]);
  for (const m of ui.matchAll(/className\s*=\s*"([^"]*)"/g))
    for (const c of m[1].split(/\s+/)) if (/^pd-[a-z0-9-]+$/.test(c)) used.add(c);

  // canary — the audit must find classes we know are used and styled
  ok(used.has("pd-row") || used.has("pd-sec"), "class scan works (found a known class)");

  const styled = new Set([...css.matchAll(/\.(pd-[a-z0-9-]+)/g)].map((m) => m[1]));
  const unstyled = [...used].filter((c) => !styled.has(c)).sort();
  ok(unstyled.length === 0, "every pd- class the UI emits has a rule in panel.css — unstyled: " + unstyled.join(", "));

  // the thirteen that were lost, named so they can never quietly go again
  for (const c of ["pd-rstrip", "pd-rs-play", "pd-rs-speeds", "pd-rs-bm", "pd-rs-clock",
                   "pd-rs-exit", "pd-oimeter", "pd-oimeter-mid", "pd-oimeter-needle",
                   "pd-ch-tbl", "pd-ch-k", "pd-ch-px", "pd-ch-atm"]) {
    ok(styled.has(c), `panel.css still styles ${c}`);
  }
  // and the strip must lay out horizontally, which is the actual symptom
  // find the RULE, not the mention of it in a comment
  const at = css.search(/\.pd-rstrip\s*\{/);
  const strip = at >= 0 ? css.slice(at, at + 400) : "";
  ok(at >= 0, ".pd-rstrip has an actual rule block");
  ok(/display:\s*flex/.test(strip), ".pd-rstrip is a flex row (it stacked vertically without this)");
  ok(/position:\s*fixed/.test(strip), ".pd-rstrip is positioned, not in normal flow");
}

/* ---------- 34. 1.20.0: the ORPHANED TAB must be loud, never silent ----------
 * Reloading the extension while a Kite tab is open cuts that tab's link to it.
 * The page keeps running the OLD content script: ws-tap talks by postMessage so
 * prices keep arriving, the panel keeps rendering, everything LOOKS alive — but
 * chrome.runtime.id is gone and every chrome.storage call throws "Extension
 * context invalidated".
 *
 * Before this fix PD.save() swallowed that, so paper trades appeared to work
 * and persisted nothing, and the two import buttons said "could not store the
 * imported day" / "extension storage unavailable" — both true, both useless.
 * The real answer is one keypress: F5. It cost the user a morning.
 *
 * Every assertion below is that morning, written down.
 *
 * 34c also guards the harness itself: chrome.runtime.id was MISSING from the
 * fake chrome, which meant every suite here had been quietly running in the
 * orphaned state, where PD.save() correctly refuses to write. */
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  /* -- 34a. save: writes when alive, shouts when dead -- */
  {
    const { PD, ctx } = H.boot({ files: FILES, quiet: true });
    PD.state = PD.blankState();

    ok(PD.alive() === true, "a live content script reports alive");
    ok(PD.isDeadContext(new Error("disk quota exceeded")) === false,
       "an unrelated error while alive is NOT read as a dead context");

    // control: saving must genuinely work before we can claim it stopped
    PD.state.cash = 123456;
    PD.save();
    await sleep(400);
    ok(ctx.__store[PD.STORE_KEY] && ctx.__store[PD.STORE_KEY].cash === 123456,
       "canary: save DOES write while the context is alive");

    // now orphan the tab exactly as Chrome does — runtime.id disappears
    delete ctx.chrome.runtime.id;
    ok(PD.alive() === false, "with runtime.id gone the context reads as dead");
    ok(PD.isDeadContext(new Error("Extension context invalidated.")) === true,
       "Chrome's own wording is recognised");
    ok(PD.isDeadContext(new Error("Could not establish connection. Receiving end does not exist.")) === true,
       "the sendMessage variant of the same failure is recognised");

    const heard = [];
    PD.on("dead-context", (m) => heard.push(m));
    PD._deadNotified = false;
    delete ctx.__store[PD.STORE_KEY];

    PD.state.cash = 999;
    PD.save();
    await sleep(400);
    ok(heard.length === 1, "save on a dead context RAISES dead-context (it used to swallow)");
    ok(heard[0] === PD.DEAD_MSG, "and raises the one message we maintain");
    ok(ctx.__store[PD.STORE_KEY] === undefined, "and does not pretend to have saved");

    PD.save(); await sleep(300); PD.save(); await sleep(400);
    ok(heard.length === 1, "repeat saves do not spam the banner (notified once)");

    // the message must tell her WHAT to do, in one keypress
    ok(/F5|refresh/i.test(PD.DEAD_MSG), "the message names the fix (F5 / refresh)");
    ok(/save|trade/i.test(PD.DEAD_MSG),
       "the message says what is being lost, not just that something broke");

    // diagnostics must call it out, and BEFORE the price feed — in this state
    // every other check is describing a corpse
    const list = PD.DIAG.run();
    const dead = list.find((c) => c.id === "dead");
    ok(!!dead, "self-check reports the dead context");
    ok(dead && dead.level === "bad", "and reports it as a problem, not a warning");
    ok(dead && /F5/i.test(dead.fix || ""), "the check's fix is the keypress, nothing else");
    const ids = list.map((c) => c.id);
    ok(ids.indexOf("dead") >= 0 &&
       (ids.indexOf("feed") < 0 || ids.indexOf("dead") < ids.indexOf("feed")),
       "the dead-context check is ordered ahead of the price feed");

    // refresh (id back) and the check must go quiet again
    ctx.chrome.runtime.id = "pdtestextensionid0000000000000";
    ok(!PD.DIAG.run().some((c) => c.id === "dead"),
       "with the tab refreshed the check disappears");
  }

  /* -- 34b. both import paths must NAME the real cause -- */
  {
    const { PD, ctx } = H.boot({ files: FILES, quiet: true });
    PD.state = PD.blankState();
    const realSet = ctx.chrome.storage.local.set;
    const boom = () => { throw new Error("Extension context invalidated."); };

    // enough candles to clear the "too little data" guard
    const t0 = Date.UTC(2026, 7, 14, 3, 45);
    const candles = [];
    for (let i = 0; i < 90; i++) {
      const p = 24000 + Math.sin(i / 7) * 20;
      candles.push([new Date(t0 + i * 60000).toISOString(), p, p + 6, p - 6, p + 2, 1000 + i]);
    }

    // control first: with storage working, the same call must succeed —
    // otherwise the two assertions below would pass for the wrong reason
    const good = await PD.R.storeCoarseDay("NSE:NIFTY 50", "2026-08-14", candles);
    ok(good.ok === true, "canary: a day import succeeds on a healthy context");

    // (1) the "could not store the imported day" message she saw
    ctx.chrome.storage.local.set = boom;
    const r1 = await PD.R.storeCoarseDay("NSE:NIFTY BANK", "2026-08-14", candles);
    ctx.chrome.storage.local.set = realSet;
    ok(r1.ok === false, "a failed day import reports failure");
    ok(r1.error === PD.DEAD_MSG,
       "import failure blames the extension reload, not 'storage bhara hua hai'");

    // (2) the "extension storage unavailable" message she saw
    ctx.chrome.storage.local.set = boom;
    const r2 = await PD.R._chartRpc({ op: "bars" }, 50);
    ctx.chrome.storage.local.set = realSet;
    ok(r2.ok === false, "a chart RPC on a dead context fails");
    ok(r2.error === PD.DEAD_MSG, "chart-import failure blames the extension reload too");
  }

  /* -- 34c. EVERY harness must model a LIVE tab by default --
   * Not just _harness.js: tests/ui.js and all eleven 1.17.0 suites build their
   * own fake chrome, and every one of them was missing runtime.id. */
  {
    const dirs = [__dirname, path.join(H.ROOT, "tests-1.17.0")];
    const bad = [];
    for (const d of dirs) {
      if (!fs.existsSync(d)) continue;
      for (const f of fs.readdirSync(d).filter((x) => x.endsWith(".js"))) {
        const src = fs.readFileSync(path.join(d, f), "utf8");
        if (!/runtime\s*:\s*\{/.test(src)) continue;          // no fake chrome here
        if (!/runtime\s*:\s*\{[\s\S]{0,400}?\bid\s*:/.test(src)) bad.push(path.basename(d) + "/" + f);
      }
    }
    ok(bad.length === 0,
       "every harness's fake chrome has runtime.id (else the suite runs orphaned) — missing: " + bad.join(", "));
  }

  /* -- 34d. the banner exists in the UI and says what to press -- */
  {
    const ui = fs.readFileSync(path.join(H.ROOT, "src", "ui.js"), "utf8");
    const at = ui.indexOf('PD.on("dead-context"');
    ok(at >= 0, "ui.js listens for dead-context");
    const blk = ui.slice(at, at + 1400);
    ok(/position:fixed/.test(blk), "the banner is fixed — visible whichever tab the panel is on");
    ok(/location\.reload\(\)/.test(blk), "the banner's button actually reloads the tab");
    ok(/#pd-dead/.test(blk), "the banner is idempotent (checks for itself first)");
  }

  /* ---------- 35. 1.20.2: the instrument CSV must be parsed, not split ------
   *
   * Her self-check, live, on a loaded dump:
   *
   *   NFO: 35264 rows, 35264 me expiry, NIFTY=0/BANKNIFTY=0/SENSEX=0
   *        · sample name=""NIFTY"" expiry="2026-08-25"
   *
   * The name column arrives QUOTED and `line.split(",")` kept the quotes in the
   * value, so `r.name === "NIFTY"` matched nothing. Consequences: DTE resolved
   * to null for every index, which switched the pocket gate's EXPIRY refusal
   * off silently — the refusal her backtest rated highest, gone on the day it
   * matters most — and the option chain could not be built either, since
   * expiriesFor/strikesFor/futureFor compare names the same way.
   *
   * split(",") is also wrong on principle: a quoted field may CONTAIN a comma
   * and shift every later column on that row. */
  {
    const { PD } = H.boot({ files: FILES, quiet: true });
    PD.state = PD.blankState();

    const HEAD = "instrument_token,exchange_token,tradingsymbol,name,last_price," +
                 "expiry,strike,tick_size,lot_size,instrument_type,segment,exchange";

    // (a) HER shape — quoted name column
    const quoted = [HEAD,
      '12508674,48862,NIFTY25AUG24500CE,"NIFTY",0,2026-08-25,24500,0.05,75,CE,NFO-OPT,NFO',
      '12508675,48863,NIFTY25AUG24500PE,"NIFTY",0,2026-08-25,24500,0.05,75,PE,NFO-OPT,NFO',
      '12508676,48864,NIFTY25AUGFUT,"NIFTY",0,2026-08-28,0,0.05,75,FUT,NFO-FUT,NFO',
      '13508676,49864,BANKNIFTY25AUG55000CE,"BANKNIFTY",0,2026-08-25,55000,0.05,35,CE,NFO-OPT,NFO',
    ].join("\n");
    const rq = PD.Inst.parseCSV(quoted);
    eq(rq.length, 4, "every quoted row parses");
    eq(rq[0].name, "NIFTY", "the name comes out WITHOUT its CSV quotes");
    ok(rq[0].name.indexOf('"') < 0, "no stray quote survives anywhere in the name");
    eq(rq[0].tradingsymbol, "NIFTY25AUG24500CE", "tradingsymbol unaffected");
    eq(rq[0].expiry, "2026-08-25", "expiry unaffected");
    eq(rq[0].lot_size, 75, "lot size still parses");
    eq(rq[0].instrument_token, 12508674, "token still parses");

    // (b) canary — an UNQUOTED dump must parse exactly as before
    const plain = [HEAD,
      "12508674,48862,NIFTY25AUG24500CE,NIFTY,0,2026-08-25,24500,0.05,75,CE,NFO-OPT,NFO",
    ].join("\n");
    const rp = PD.Inst.parseCSV(plain);
    eq(rp.length, 1, "canary: an unquoted dump still parses");
    eq(rp[0].name, "NIFTY", "canary: an unquoted name is unchanged");

    // (c) a comma INSIDE a quoted field must not shift the columns
    const comma = [HEAD,
      '111,22,ABC26AUGFUT,"SOME CO, LTD",0,2026-08-28,0,0.05,50,FUT,NFO-FUT,NFO',
    ].join("\n");
    const rc = PD.Inst.parseCSV(comma);
    eq(rc[0].name, "SOME CO, LTD", "a comma inside quotes stays inside the field");
    eq(rc[0].expiry, "2026-08-28", "and the columns after it do NOT shift");
    eq(rc[0].instrument_type, "FUT", "…all the way to the end of the row");

    // (d) doubled quotes, and CRLF line endings
    eq(PD.Inst.splitCsvLine('a,"b""c",d')[1], 'b"c', '"" inside a quoted field is one quote');
    const crlf = PD.Inst.parseCSV(HEAD + "\r\n" + '111,22,XFUT,"X",0,2026-08-28,0,0.05,50,FUT,NFO-FUT,NFO\r\n');
    eq(crlf.length, 1, "a CRLF dump parses");
    eq(crlf[0].exchange, "NFO", "and the last column has no trailing \\r");

    // (e) THE ACTUAL SYMPTOM: DTE resolves again
    PD.Inst.loaded = { NFO: rq, BFO: [] };
    const today = PD.istDay();
    ok(PD.dteForIndex("NIFTY") != null, "DTE for NIFTY is resolvable (it was null — the whole bug)");
    ok(PD.dteForIndex("BANKNIFTY") != null, "DTE for BANKNIFTY is resolvable");
    eq(PD.dteForIndex("NIFTY"),
       Math.round((Date.parse("2026-08-25T00:00:00Z") - Date.parse(today + "T00:00:00Z")) / 86400000),
       "and it is the NEAREST expiry, in calendar days");
    eq(PD.dteForIndex("NOSUCHINDEX"), null, "an unknown index is still honestly null");

    // (f) the chain can be built from the same rows
    eq(PD.C.expiriesFor(rq, "NIFTY", "2026-08-01"), ["2026-08-25"], "chain finds the expiry");
    ok(!!PD.C.futureFor(rq, "NIFTY", "2026-08-01"), "chain finds the anchor future");
    eq(PD.C.strikesFor(rq, "NIFTY", "2026-08-25").strikes, [24500], "chain finds the strikes");

    // (g) a name SAVED with its quotes (pre-fix state) must still match
    eq(PD.unq('"NIFTY"'), "NIFTY", "PD.unq strips saved-in quotes");
    eq(PD.unq("  NIFTY  "), "NIFTY", "PD.unq trims");
    eq(PD.unq(null), "", "PD.unq is null-safe");
    eq(PD.C.expiriesFor(rq, '"NIFTY"', "2026-08-01"), ["2026-08-25"],
       "a chain restored from a quoted saved name still loads");
    ok(PD.dteForIndex('"NIFTY"') != null, "…and DTE too");

    // (h) nothing else may go back to split(",") on a dump line
    const q = fs.readFileSync(path.join(H.ROOT, "src", "quotes.js"), "utf8");
    ok(/PD\.Inst\.splitCsvLine/.test(q) && !/const p = l\.split\(","\)/.test(q),
       "parseCSV uses the real field parser, not split(\",\")");
  }

  /* ---------- 36. 1.21.0: TWO TABS — the multichart page must work ---------
   *
   * Her actual desk, from the screenshots: the Kite app in one tab and
   * kite.zerodha.com/multiplechart/ext/ciq?multiple=2 in another, CE and PE
   * side by side. That multichart page never opens the ticker socket ws-tap
   * wraps, so on the tab she WORKS from the panel showed "no feed yet", every
   * band went quiet, and the badge said VIEW ONLY with no way to change it.
   *
   * Two sandboxes, one shared chrome.storage — the only honest way to test it. */
  {
    const store = {}, listeners = [];
    const boot = () => {
      const ctx = H.makeContext({ quiet: true, store, listeners });
      const PD = H.load(ctx, FILES);
      PD.state = PD.blankState();
      PD.Q.startRelay();          // main.js does this at boot; the harness has no main.js
      PD.Q.stopRelay();           // …but keep the listener, drop the 1 Hz timer
      return { PD, ctx };
    };
    const app = boot();        // the tab with the socket
    const multi = boot();      // the multichart tab, no socket of its own
    ok(app.PD.TAB_ID !== multi.PD.TAB_ID, "two tabs get different ids");

    const KEY = "NFO:NIFTY26AUGFUT";
    for (const t of [app, multi]) {
      t.PD.Q.subs.add(KEY);
      t.PD.Q.keyToken[KEY] = 111;
      t.PD.Q.tokenKey[111] = KEY;
    }

    // the app tab receives a real tick
    app.PD.Q.onTicks([{ token: 111, ltp: 24450, bid: 24449, ask: 24451, close: 24400,
                        open: 24400, high: 24500, low: 24380, vol: 1000, atp: 24430, oi: 5 }]);
    eq(app.PD.Q.status, "ws", "the app tab has a live tick feed");
    ok(multi.PD.Q.ltp(KEY) === 0, "canary: before the relay the multichart tab has NO price");

    // publish -> the other tab's onChanged fires -> it consumes
    ok(app.PD.Q.relayPublish() === true, "a tab with a live feed publishes its cache");
    ok(multi.PD.Q.ltp(KEY) === 24450, "the multichart tab now has the price");
    eq(multi.PD.Q.get(KEY).src, "relay", "and it is LABELLED relay, not passed off as a tick");
    eq(multi.PD.Q.status, "relay", "the feed status says relay");
    ok(multi.PD.Q.relayAlive(), "relay freshness is tracked");
    ok(multi.PD.Q.get(KEY).atp === 24430 && multi.PD.Q.get(KEY).vol === 1000,
       "atp and volume survive the trip (bands and flow both need them)");

    // a tab with its own live feed must IGNORE the relay
    const before = app.PD.Q.get(KEY).ltp;
    multi.PD.Q.cache[KEY] = Object.assign({}, multi.PD.Q.cache[KEY], { ltp: 99999, src: "ws" });
    multi.PD.Q.wsLast = Date.now();
    multi.PD.Q.relayPublish();
    eq(app.PD.Q.get(KEY).ltp, before, "a tab with its own stream never accepts relayed prices");

    // a replay must never leak out of the tab replaying it
    app.PD.R.active = true;
    ok(app.PD.Q.relayPublish() === false, "a replaying tab does not publish (no leaking yesterday)");
    app.PD.R.active = false;

    // want-list: the multichart tab asks for something the app tab isn't watching
    const CE = "NFO:NIFTY2681824200CE";
    multi.PD.Q.subs.add(CE);
    multi.PD.Q.wsLast = 0;
    multi.PD.Q.relayWant();
    ok(app.PD.Q.subs.has(CE) || app.PD.Q.relayServeWants() > 0,
       "the tab with the socket subscribes to what the other tab needs");

    // a dead (orphaned) tab must not pretend to publish
    delete app.ctx.chrome.runtime.id;
    ok(app.PD.Q.relayPublish() === false, "an orphaned tab publishes nothing");
    app.ctx.chrome.runtime.id = "pdtestextensionid0000000000000";

    // and the settings/diag surfaces must name it
    const ui = fs.readFileSync(path.join(H.ROOT, "src", "ui.js"), "utf8");
    ok(/relay/.test(ui), "the footer has a relay state");
    ok(/claimEngine/.test(ui), "the VIEW ONLY badge can hand the engine over");
    const mainSrc = fs.readFileSync(path.join(H.ROOT, "src", "main.js"), "utf8");
    ok(/PD\.claimEngine\s*=/.test(mainSrc), "claimEngine exists");
    ok(/navigator\.locks\.request\("paperdesk_engine"/.test(mainSrc),
       "leadership is still ONE lock — never two engines on one account");
    ok(/pd_leader_claim|LEADER_KEY/.test(mainSrc), "the handover goes through a storage claim");

    multi.PD.Q.subs.delete(CE);
  }

  /* ---------- 37. 1.21.0: ONE ACCOUNT ACROSS TABS -------------------------
   *
   * "if i add anything on watchlist from any tab it should auto come in all
   *  tab — aur paper trade to kisi bhi window se kar sakte hain, usme kya hai"
   *
   * Both were our restrictions, not real ones. Watchlist rows added in one tab
   * were wiped by the next save from another (every tab held its own copy of
   * PD.state, last writer won). And the order pad refused outright in any tab
   * but the engine leader — which on her setup is the tab she does NOT work in.
   *
   * The one thing that must survive: exactly one tab AUTO-matches orders. */
  {
    const store = {}, listeners = [];
    const boot = () => {
      const ctx = H.makeContext({ quiet: true, store, listeners });
      const PD = H.load(ctx, FILES);
      PD.state = PD.blankState();
      PD.state.cash = 500000;
      PD.getCharges();
      PD.watchRemoteState();
      PD.E.serveRequests();
      return { PD, ctx };
    };
    const app = boot();          // engine leader
    const multi = boot();        // multichart tab
    multi.PD.readonly = true;

    const flush = () => new Promise((r) => setTimeout(r, 350));  // PD.save debounce

    // ---- watchlist added in the MULTICHART tab reaches the app tab ----
    multi.PD.state.watchlist.push({ exchange: "NFO", tradingsymbol: "NIFTY2681824200CE",
                                    lot_size: 65, instrument_type: "CE", name: "NIFTY" });
    multi.PD.save();
    await flush();
    ok(app.PD.state.watchlist.some((w) => w.tradingsymbol === "NIFTY2681824200CE"),
       "a watchlist row added in the multichart tab appears in the app tab");
    ok(app.PD.Q.subs.has("NFO:NIFTY2681824200CE"),
       "…and that tab starts pricing it, without a reload");

    // ---- and the reverse, from the engine tab to the follower ----
    app.PD.state.watchlist.push({ exchange: "NFO", tradingsymbol: "NIFTY26AUGFUT",
                                  lot_size: 65, instrument_type: "FUT", name: "NIFTY" });
    app.PD.save();
    await flush();
    eq(multi.PD.state.watchlist.length, 2, "the follower sees the app tab's row too");

    // ---- THE OLD BUG: the next save from the other tab must not wipe it ----
    app.PD.save();
    await flush();
    ok(app.PD.state.watchlist.length === 2 && multi.PD.state.watchlist.length === 2,
       "a later save from either tab does NOT wipe the other's row (the clobber)");

    // ---- settings follow too ----
    multi.PD.state.settings.pocketMinDte = 1;
    multi.PD.save();
    await flush();
    eq(app.PD.state.settings.pocketMinDte, 1, "a settings change syncs across tabs");

    // ---- trade from the NON-engine tab ----
    const KEY = "NFO:NIFTY26AUGFUT";
    for (const t of [app, multi]) {
      t.PD.Q.cache[KEY] = { ltp: 24450, bid: 24449, ask: 24451, close: 24400,
                            vol: 1, atp: 24450, ts: Date.now(), src: "ws" };
      t.PD.Q.subs.add(KEY);
    }
    app.PD.state.settings.enforceHours = false;
    multi.PD.state.settings.enforceHours = false;

    ok(!multi.PD.E.validate({ exchange: "NFO", tradingsymbol: "NIFTY26AUGFUT", segment: "FUT",
        product: "NRML", side: "BUY", type: "MARKET", qty: 65, lotSize: 65 }),
       "the pad no longer refuses just because this tab is not the leader");

    const res = await multi.PD.E.submit({
      exchange: "NFO", tradingsymbol: "NIFTY26AUGFUT", segment: "FUT", product: "NRML",
      side: "BUY", type: "MARKET", qty: 65, lotSize: 65, setup: "from the multichart tab",
    });
    ok(res && res.status === "COMPLETE", "an order placed from the multichart tab fills: " + JSON.stringify(res && res.status));
    ok(!!app.PD.state.positions["NFO:NIFTY26AUGFUT:NRML"],
       "the position lands in the ENGINE tab's account, not a second copy");
    await flush();
    ok(!!multi.PD.state.positions["NFO:NIFTY26AUGFUT:NRML"],
       "and the multichart tab sees it too (one account, mirrored)");

    // ---- but a follower still never writes the account itself ----
    const direct = multi.PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY26AUGFUT",
      segment: "FUT", product: "NRML", side: "BUY", type: "MARKET", qty: 65, lotSize: 65 });
    eq(direct.status, "REJECTED", "a direct place() in a follower is still refused");
    eq(Object.keys(multi.PD.state.orders.filter((o) => o.status === "COMPLETE")).length,
       Object.keys(app.PD.state.orders.filter((o) => o.status === "COMPLETE")).length,
       "…so the two tabs' order books cannot diverge");

    // ---- and only ONE tab auto-matches ticks ----
    let filled = 0;
    const realFill = app.PD.E.tryFill;
    app.PD.E.tryFill = (o) => { filled++; return realFill.call(app.PD.E, o); };
    const realFill2 = multi.PD.E.tryFill;
    multi.PD.E.tryFill = (o) => { filled += 100; return realFill2.call(multi.PD.E, o); };
    const resting = { id: "o1", status: "OPEN", type: "LIMIT", side: "BUY",
      exchange: "NFO", tradingsymbol: "NIFTY26AUGFUT", segment: "FUT", product: "NRML",
      qty: 65, lotSize: 65, price: 24460, ts: Date.now() };
    app.PD.state.orders.push(resting);
    // The follower MIRRORS the same open order (that is what sync does), so if
    // the readonly guard in onTick ever went away, it would try to fill it too.
    // Without this line the test passes for the wrong reason — the follower
    // simply had no orders. It did, at first, and the mutation run proved it.
    multi.PD.state.orders.push(Object.assign({}, resting));
    app.PD.E.onTick();
    multi.PD.E.onTick();
    ok(filled >= 1 && filled < 100,
       "only the engine tab auto-fills resting orders — the follower never does");
    app.PD.E.tryFill = realFill;
    multi.PD.E.tryFill = realFill2;

    // ---- exit forwards as well ----
    const ex = await multi.PD.E.requestExit("NFO:NIFTY26AUGFUT:NRML");
    ok(ex && (ex.status === "COMPLETE" || ex.status === "REJECTED"),
       "exit from the multichart tab is answered by the engine tab");
  }

  report("regress");
})();
