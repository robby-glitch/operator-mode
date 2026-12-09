/* Tests for the chart overlay: level reduction from account state, and the
 * ChartIQ draw hook against a mock engine that records every canvas call. */

const fs = require("fs");
const path = require("path");
const vm = require("vm");
const root = path.join(__dirname, "..");

let pass = 0, fail = 0;
function ok(name, cond, extra) {
  if (cond) { pass++; console.log(`  ok   ${name}`); }
  else { fail++; console.log(`  FAIL ${name}${extra ? "  → " + extra : ""}`); }
}

/* ---------- levelsFrom (pure) ---------- */
console.log("\nlevels from account state");
const { levelsFrom, eventsFrom } = require(path.join(root, "src/chart-bridge.js"));
{
  const state = {
    positions: {
      "NSE:INFY:MIS": { tradingsymbol: "INFY", qty: 100, avgPrice: 1497.35 },
      "NFO:NIFTY25AUG24500CE:NRML": { tradingsymbol: "NIFTY25AUG24500CE", qty: -75, avgPrice: 159.25 },
      "NSE:TCS:MIS": { tradingsymbol: "TCS", qty: 0, avgPrice: 0 }, // flat — must not draw
    },
    orders: [
      { tradingsymbol: "INFY", status: "OPEN", type: "SL-M", side: "SELL", qty: 100, trigger: 1480 },
      { tradingsymbol: "INFY", status: "OPEN", type: "LIMIT", side: "SELL", qty: 100, price: 1520 },
      { tradingsymbol: "INFY", status: "COMPLETE", type: "LIMIT", side: "BUY", qty: 100, price: 1497 }, // done — no line
      { tradingsymbol: "SBIN", status: "CANCELLED", type: "SL", side: "SELL", qty: 50, trigger: 790 },  // dead — no line
      { tradingsymbol: "TCS", status: "OPEN", type: "MARKET", side: "BUY", qty: 10 },                   // no price level
    ],
  };
  const L = levelsFrom(state);
  ok("four levels produced", L.length === 4, JSON.stringify(L.map((x) => x.kind)));
  ok("long position level", L.some((x) => x.kind === "long" && x.symbol === "INFY" && x.price === 1497.35));
  ok("short position level", L.some((x) => x.kind === "short" && x.symbol === "NIFTY25AUG24500CE"));
  ok("stop level at the trigger", L.some((x) => x.kind === "stop" && x.price === 1480));
  ok("limit level at the limit price", L.some((x) => x.kind === "limit" && x.price === 1520));
  ok("labels carry the PAPER prefix", L.every((x) => /^PAPER /.test(x.text)), L[0] && L[0].text);
  ok("flat position produced no level", !L.some((x) => x.symbol === "TCS"));
  ok("empty state is safe", levelsFrom(null).length === 0 && levelsFrom({}).length === 0);
}
{
  // Session-day retention: everything since 09:00 IST of "now"'s day survives
  // (the whole-day review screenshot); previous sessions are pruned.
  const now = Date.parse("2026-08-14T09:00:00Z");        // 14:30 IST
  const open = Date.parse("2026-08-14T03:30:00Z");       // 09:00 IST cut
  const state = { zoneEvents: [
    { symbol: "NIFTY25AUGFUT", ts: now - 60000, price: 24390, zone: "buy", z: -2.3 },
    { symbol: "NIFTY25AUGFUT", ts: open + 20 * 60000, price: 24460, zone: "sell", z: 2.4 },  // 9:20am — 5h old, SAME day
    { symbol: "NIFTY25AUGFUT", ts: open - 3600000, price: 24500, zone: "sell", z: 2.1 },     // yesterday
    { symbol: "NIFTY25AUGFUT", ts: now - 30000, price: 0, zone: "buy", z: -2 },              // junk price
  ]};
  const E = eventsFrom(state, now);
  ok("whole session day passes through", E.length === 2, JSON.stringify(E.map((e) => e.z)));
  ok("morning touch survives for the day-end screenshot", E.some((e) => e.z === 2.4));
  ok("previous-session and junk touches pruned", !E.some((e) => e.price === 0 || e.z === 2.1));
  ok("events safe on empty state", eventsFrom(null).length === 0);
}
{
  const { oiEventsFrom, oiSnapFrom } = require(path.join(root, "src/chart-bridge.js"));
  const now = Date.parse("2026-08-14T09:00:00Z"); // 14:30 IST
  const st = {
    oiEvents: [
      { symbol: "X", ts: now - 60000, price: 100, oiPct: 2 },
      { symbol: "X", ts: now - 8 * 3600000, price: 100, oiPct: 2 }, // yesterday (pre-9am cut)
    ],
    oiSnap: {
      FRESH: { oi: 100, pct: 1, spanMin: 15, at: now - 30000 },
      MORNING: { oi: 100, pct: 1, spanMin: 15, at: now - 5 * 3600000 },   // 9:30am — same session
      YESTERDAY: { oi: 100, pct: 1, spanMin: 15, at: now - 26 * 3600000 },
    },
  };
  ok("previous-session OI events pruned by the bridge", oiEventsFrom(st, now).length === 1);
  const snap = oiSnapFrom(st, now);
  ok("HUD snapshots survive the whole session day", !!snap.FRESH && !!snap.MORNING, JSON.stringify(Object.keys(snap)));
  ok("previous-session HUD snapshots dropped", !snap.YESTERDAY);
}

/* ---------- the draw hook against a mock ChartIQ ---------- */
console.log("\nChartIQ draw hook");

function mkCtx() {
  const calls = [];
  const rec = (n) => (...a) => calls.push([n, ...a]);
  return {
    calls,
    save: rec("save"), restore: rec("restore"),
    beginPath: rec("beginPath"), moveTo: rec("moveTo"), lineTo: rec("lineTo"), stroke: rec("stroke"),
    setLineDash: rec("setLineDash"), fillRect: rec("fillRect"), fillText: rec("fillText"),
    arc: rec("arc"), fill: rec("fill"), closePath: rec("closePath"), strokeRect: rec("strokeRect"),
    rect: rec("rect"), clip: rec("clip"),
    measureText: () => ({ width: 60 }),
    set strokeStyle(v) { calls.push(["strokeStyle", v]); },
    set fillStyle(v) { calls.push(["fillStyle", v]); },
    set globalAlpha(v) {}, set lineWidth(v) {}, set font(v) {}, set textBaseline(v) {}, set textAlign(v) {},
  };
}

const win = {
  setTimeout, clearTimeout, setInterval: () => 0, clearInterval: () => {},
  console, JSON, Array, Object, Math, isFinite, String, Number,
  location: { origin: "https://kite.zerodha.com" },
  _l: {},
};
win.window = win;
win.addEventListener = (t, f) => { (win._l[t] = win._l[t] || []).push(f); };
vm.createContext(win);
vm.runInContext(fs.readFileSync(path.join(root, "src/chart-draw.js"), "utf8"), win, { filename: "chart-draw.js" });
const vmWin = vm.runInContext("window", win);

{
  const ctx = mkCtx();
  // Linear scale: price 1400 → y 400, 1600 → y 0
  win.stxx = {
    chart: { symbol: "INFY", panel: { top: 0, bottom: 400, left: 60, right: 700 }, context: ctx, width: 760 },
    pixelFromPrice: (p) => 400 - (p - 1400) * 2,
    append: () => {},
    draw: () => {},
  };

  win.__pdChartTest.setLevels([
    { symbol: "INFY", price: 1497.35, kind: "long", text: "PAPER +100 @ 1497.35" },
    { symbol: "INFY", price: 1480, kind: "stop", text: "PAPER SELL SL-M 100" },
    { symbol: "TCS", price: 4000, kind: "long", text: "PAPER +50 @ 4000" },   // other symbol
    { symbol: "INFY", price: 1900, kind: "limit", text: "PAPER off-scale" },   // above visible range
  ]);
  win.__pdChartTest.draw();

  const lines = ctx.calls.filter((c) => c[0] === "moveTo");
  ok("two lines drawn (avg + stop), not four", lines.length === 2, String(lines.length));

  const ys = lines.map((c) => c[2]);
  ok("avg line at the correct pixel", ys.some((y) => Math.abs(y - (400 - 97.35 * 2)) < 0.01), ys.join(","));
  ok("stop line at the correct pixel", ys.some((y) => Math.abs(y - (400 - 80 * 2)) < 0.01), ys.join(","));

  const strokes = ctx.calls.filter((c) => c[0] === "strokeStyle").map((c) => c[1]);
  ok("long uses the up color", strokes.includes("#26a69a"), strokes.join(","));
  ok("stop uses the amber color", strokes.includes("#f0a500"));
  ok("other-symbol level not painted", !ctx.calls.some((c) => c[0] === "fillText" && /4000/.test(String(c[1]))));
  ok("off-scale level skipped", !ctx.calls.some((c) => c[0] === "fillText" && /off-scale/.test(String(c[1]))));
  ok("labels painted for the drawn levels",
    ctx.calls.some((c) => c[0] === "fillText" && /PAPER \+100/.test(String(c[1]))));
  ok("lines span the panel width", ctx.calls.some((c) => c[0] === "lineTo" && c[1] === 700));
  const saves = ctx.calls.filter((c) => c[0] === "save").length;
  const restores = ctx.calls.filter((c) => c[0] === "restore").length;
  ok("canvas state balanced (save = restore)", saves === restores && saves === 2, `${saves}/${restores}`);
}
{
  // Symbol normalisation: chart says "NIFTY 50", levels say "NIFTY50".
  const ctx = mkCtx();
  win.stxx.chart.context = ctx;
  win.stxx.chart.symbol = "NIFTY 50";
  win.__pdChartTest.setLevels([{ symbol: "NIFTY50", price: 1500, kind: "long", text: "PAPER idx" }]);
  win.__pdChartTest.draw();
  ok("symbol match survives spacing differences", ctx.calls.some((c) => c[0] === "moveTo"));
}
{
  // A broken engine must never throw out of the hook.
  win.stxx = { chart: { symbol: "INFY", panel: null, context: null } };
  let threw = null;
  try { win.__pdChartTest.draw(); } catch (e) { threw = e.message; }
  ok("hook survives a half-built engine", !threw, threw);
  win.stxx = null;
  try { win.__pdChartTest.draw(); } catch (e) { threw = e.message; }
  ok("hook survives no engine at all", !threw, threw);
}
{
  // Level updates arrive via postMessage and are accepted only from same-window.
  (win._l.message || []).forEach((f) => f({ source: vmWin, data: { __paperdesk_levels: [{ symbol: "X", price: 1, kind: "long", text: "t" }] } }));
  const ctx = mkCtx();
  win.stxx = {
    chart: { symbol: "X", panel: { top: 0, bottom: 400, left: 0, right: 700 }, context: ctx },
    pixelFromPrice: () => 200, append: () => {}, draw: () => {},
  };
  win.__pdChartTest.draw();
  ok("postMessage levels reach the hook", ctx.calls.some((c) => c[0] === "moveTo"));

  (win._l.message || []).forEach((f) => f({ source: { other: true }, data: { __paperdesk_levels: [] } }));
  const ctx2 = mkCtx();
  win.stxx.chart.context = ctx2;
  win.__pdChartTest.draw();
  ok("foreign-window messages are ignored", ctx2.calls.some((c) => c[0] === "moveTo"));
}

console.log("\nzone-touch markers on the chart");
{
  const ctx = mkCtx();
  const T0 = Date.now();
  win.stxx = {
    chart: { symbol: "NIFTY AUG FUT", panel: { top: 0, bottom: 400, left: 60, right: 700 }, context: ctx },
    pixelFromPrice: (p) => 400 - (p - 24300) * 2,
    pixelFromDate: (d) => 60 + (d.getTime() - (T0 - 3600000)) / 3600000 * 600, // 1h window across the panel
    append: () => {}, draw: () => {},
  };
  win.__pdChartTest.setLevels([]);
  win.__pdChartTest.setEvents([
    { symbol: "NIFTYAUGFUT", ts: T0 - 1800000, price: 24390, zone: "buy", z: -2.31 },   // mid-window
    { symbol: "NIFTYAUGFUT", ts: T0 - 1500000, price: 24460, zone: "sell", z: 2.12 },
    { symbol: "BANKNIFTY", ts: T0 - 1200000, price: 24400, zone: "buy", z: -2.5 },      // other symbol
    { symbol: "NIFTYAUGFUT", ts: T0 - 3 * 3600000, price: 24390, zone: "buy", z: -2.9 }, // off-screen (left)
  ]);
  win.__pdChartTest.draw();

  const rings = ctx.calls.filter((c) => c[0] === "arc");
  ok("two touch rings drawn (buy + sell), others filtered", rings.length === 2, String(rings.length));
  ok("ring at the exact touch pixel", rings.some((c) => Math.abs(c[2] - (400 - 90 * 2)) < 0.01), JSON.stringify(rings.map((c) => c[2])));
  ok("ring x pinned to the touch candle", rings.some((c) => Math.abs(c[1] - (60 + 0.5 * 600)) < 0.01), JSON.stringify(rings.map((c) => c[1])));
  const fills = ctx.calls.filter((c) => c[0] === "fill").length;
  ok("arrows filled for both markers", fills === 2, String(fills));
  ok("sigma labels painted", ctx.calls.some((c) => c[0] === "fillText" && /-2\.3σ|−2\.3σ/.test(String(c[1]))),
    JSON.stringify(ctx.calls.filter((c) => c[0] === "fillText").map((c) => c[1])));
  ok("buy arrow sits below the touch (points up)",
    ctx.calls.some((c) => c[0] === "moveTo" && Math.abs(c[2] - (400 - 90 * 2 + 10)) < 0.01));

  // An engine without pixelFromDate (older ChartIQ) must skip markers, not die.
  delete win.stxx.pixelFromDate;
  const ctx2 = mkCtx();
  win.stxx.chart.context = ctx2;
  let threw = null;
  try { win.__pdChartTest.draw(); } catch (e) { threw = e.message; }
  ok("no pixelFromDate → markers skipped gracefully", !threw && !ctx2.calls.some((c) => c[0] === "arc"), threw);
  win.__pdChartTest.setEvents([]);
}

console.log("\nOI diamonds and HUD");
{
  const ctx = mkCtx();
  const T0 = Date.now();
  win.stxx = {
    chart: { symbol: "NIFTY AUG FUT", panel: { top: 0, bottom: 400, left: 60, right: 700 }, context: ctx },
    pixelFromPrice: (p) => 400 - (p - 24300) * 2,
    pixelFromDate: (d) => 60 + ((d.getTime() - (T0 - 3600000)) / 3600000) * 600,
    append: () => {}, draw: () => {},
  };
  win.__pdChartTest.setLevels([]);
  win.__pdChartTest.setEvents([]);
  win.__pdChartTest.setOiEvents([
    { symbol: "NIFTYAUGFUT", ts: T0 - 1800000, price: 24400, oiPct: 2.3, regime: "short buildup" },
    { symbol: "BANKNIFTY", ts: T0 - 1200000, price: 24420, oiPct: 3.0, regime: "" }, // other symbol
  ]);
  win.__pdChartTest.setOiSnap({ "NIFTY AUG FUT": { oi: 12800000, pct: -1.2, spanMin: 15, label: "long unwinding", tone: "down", at: T0 } });
  win.__pdChartTest.draw();

  ok("one OI diamond drawn (other symbol filtered)",
    ctx.calls.filter((c) => c[0] === "fillText" && /^OI [+\-]?\d+\.\d%$/.test(String(c[1]))).length === 1,
    JSON.stringify(ctx.calls.filter((c) => c[0] === "fillText").map((c) => c[1])));
  ok("diamond label carries the % move", ctx.calls.some((c) => c[0] === "fillText" && /OI \+2\.3%/.test(String(c[1]))));
  ok("regime painted under the diamond", ctx.calls.some((c) => c[0] === "fillText" && /short buildup/.test(String(c[1]))));
  ok("HUD shows OI in crores", ctx.calls.some((c) => c[0] === "fillText" && /1\.28cr/.test(String(c[1]))),
    JSON.stringify(ctx.calls.filter((c) => c[0] === "fillText").map((c) => c[1])));
  ok("HUD carries the regime", ctx.calls.some((c) => c[0] === "fillText" && /long unwinding/.test(String(c[1]))));

  // Stale snapshots are the bridge's job to drop; the drawer just needs to not die on junk.
  win.__pdChartTest.setOiSnap({ "NIFTY AUG FUT": null });
  let threw = null;
  try { win.__pdChartTest.draw(); } catch (e) { threw = e.message; }
  ok("junk snapshot survives", !threw, threw);
  win.__pdChartTest.setOiEvents([]);
  win.__pdChartTest.setOiSnap({});
}

console.log("\ntouch verdict storyboard on the marker");
{
  const ctx = mkCtx();
  const T0 = Date.now();
  win.stxx = {
    chart: { symbol: "NIFTY AUG FUT", panel: { top: 0, bottom: 400, left: 60, right: 700 }, context: ctx },
    pixelFromPrice: (p) => 400 - (p - 24300) * 2,
    pixelFromDate: (d) => 60 + ((d.getTime() - (T0 - 3600000)) / 3600000) * 600,
    append: () => {}, draw: () => {},
  };
  win.__pdChartTest.setReplay({ active: false });
  win.__pdChartTest.setEvents([
    { symbol: "NIFTYAUGFUT", ts: T0 - 1800000, price: 24390, zone: "buy", z: -2.31,
      verdict: { label: "SETUP STRONG — plan ke mutabik", tone: "good", bits: ["OI: puts likh rahe \u2713", "CVD: buyers aa rahe \u2713"], score: 2 } },
  ]);
  win.__pdChartTest.draw();
  ok("verdict line painted under the marker",
    ctx.calls.some((c) => c[0] === "fillText" && /SETUP STRONG/.test(String(c[1]))),
    JSON.stringify(ctx.calls.filter((c) => c[0] === "fillText").map((c) => c[1])));
  ok("reason bits painted", ctx.calls.some((c) => c[0] === "fillText" && /puts likh rahe/.test(String(c[1]))));
  ok("readable backing drawn behind the note", ctx.calls.filter((c) => c[0] === "fillRect").length >= 2);

  // A marker without a verdict draws exactly as before — nothing extra.
  const ctx2 = mkCtx();
  win.stxx.chart.context = ctx2;
  win.__pdChartTest.setEvents([{ symbol: "NIFTYAUGFUT", ts: T0 - 1800000, price: 24390, zone: "buy", z: -2.31 }]);
  win.__pdChartTest.draw();
  ok("no verdict → no storyboard", !ctx2.calls.some((c) => c[0] === "fillText" && /STRONG|KHATRA|mixed/.test(String(c[1]))));
  win.__pdChartTest.setEvents([]);
}

console.log("\nsession replay veil");
{
  const ctx = mkCtx();
  const T0 = Date.now();
  // Window spans T0-1h … T0 across x 60..700; replay clock sits mid-window → x 380.
  win.stxx = {
    chart: { symbol: "NIFTY AUG FUT", panel: { top: 0, bottom: 400, left: 60, right: 700 }, context: ctx },
    pixelFromPrice: (p) => 400 - (p - 24300) * 2,
    pixelFromDate: (d) => 60 + ((d.getTime() - (T0 - 3600000)) / 3600000) * 640,
    append: () => {}, draw: () => {},
  };
  win.__pdChartTest.setReplay({ active: true, ts: T0 - 1800000, day: "2026-08-14", playing: true });
  win.__pdChartTest.setLevels([{ symbol: "NIFTYAUGFUT", price: 24390, kind: "long", text: "PAPER +75" }]);
  win.__pdChartTest.draw();

  ok("veil covers the future half of the panel",
    ctx.calls.some((c) => c[0] === "fillRect" && Math.abs(c[1] - 380) < 0.5 && c[3] > 300 && c[4] === 400),
    JSON.stringify(ctx.calls.filter((c) => c[0] === "fillRect").slice(0, 4)));
  ok("future region clipped for the hatch", ctx.calls.some((c) => c[0] === "clip"));
  ok("no-peeking label painted", ctx.calls.some((c) => c[0] === "fillText" && /hidden until replay/.test(String(c[1]))));
  ok("REPLAY time chip painted",
    ctx.calls.some((c) => c[0] === "fillText" && /^REPLAY \d\d:\d\d:\d\d$/.test(String(c[1]))),
    JSON.stringify(ctx.calls.filter((c) => c[0] === "fillText").map((c) => c[1])));
  // The position line must dock at the veil edge, not run under it.
  const levelLine = ctx.calls.filter((c) => c[0] === "lineTo" && c[2] === 400 - 90 * 2);
  ok("position line docks at the veil edge", levelLine.length >= 1 && levelLine.every((c) => c[1] <= 381),
    JSON.stringify(levelLine));

  // Replay off → nothing veiled.
  const ctx2 = mkCtx();
  win.stxx.chart.context = ctx2;
  win.__pdChartTest.setReplay({ active: false });
  win.__pdChartTest.draw();
  ok("no veil when replay is off", !ctx2.calls.some((c) => c[0] === "clip"));
  const line2 = ctx2.calls.filter((c) => c[0] === "lineTo" && c[2] === 400 - 90 * 2);
  ok("levels run full-width again after replay", line2.some((c) => c[1] === 700), JSON.stringify(line2));
  win.__pdChartTest.setLevels([]);
}

/* ---------- blast marker ---------- */
console.log("\nblast marker on the chart");
{
  const ctx = mkCtx();
  const T0 = Date.now();
  win.stxx = {
    chart: { symbol: "NIFTY JUN FUT", panel: { top: 0, bottom: 400, left: 60, right: 700 }, context: ctx },
    pixelFromPrice: (p) => 400 - (p - 23300) * 0.5,
    pixelFromDate: (d) => 60 + ((d.getTime() - (T0 - 3600000)) / 3600000) * 640,
    append: () => {}, draw: () => {},
  };
  win.__pdChartTest.setReplay({ active: false });
  win.__pdChartTest.setEvents([
    { symbol: "NIFTYJUNFUT", ts: T0 - 1800000, price: 23460, zone: "blast", dir: 1, z: 2.4 },
  ]);
  win.__pdChartTest.draw();
  ok("blast marker painted with the coil-toota label",
    ctx.calls.some((c) => c[0] === "fillText" && /BLAST ▲ coil toota/.test(String(c[1]))),
    JSON.stringify(ctx.calls.filter((c) => c[0] === "fillText").map((c) => c[1])));
  ok("bolt drawn in amber", ctx.calls.some((c) => c[0] === "strokeStyle" && c[1] === "#f0a500"));
  win.__pdChartTest.setEvents([]);
}

/* ---------- chart RPC: dataSet collect + auto-frame ---------- */
console.log("\nchart RPC (Chart Collector formula, in-extension)");
win.Date = Date;
{
  // collect: dataSet → [ts,o,h,l,c,v,oi] rows, with the close-only fallback.
  const t0 = Date.parse("2026-08-13T03:45:00Z");
  const stx = {
    chart: {
      symbol: "NIFTY25AUGFUT",
      dataSet: [
        { DT: new Date(t0), Open: 24400, High: 24410, Low: 24395, Close: 24408, Volume: 4000, OI: 500000 },
        { DT: new Date(t0 + 60000), Open: 24408, High: 24412, Low: 24390, Close: 24392, Volume: 6000, oi: 501000 },
        { DT: new Date(t0 + 120000), Close: 24397 },                 // close-only bar (Kite after-hours caveat)
        { DT: new Date(t0 + 180000) },                               // junk — no close
        null,
      ],
    },
    layout: { interval: 1, periodicity: 1, timeUnit: "minute" },
  };
  const r = win.__pdChartTest.collect(stx);
  ok("collect succeeds with symbol + bars", r.ok && r.symbol === "NIFTY25AUGFUT" && r.bars.length === 3, JSON.stringify(r.ok && r.bars.length));
  ok("full bar carried through with OI", JSON.stringify(r.bars[0]) === JSON.stringify([t0, 24400, 24410, 24395, 24408, 4000, 500000]));
  ok("lowercase oi field also read", r.bars[1][6] === 501000);
  ok("close-only bar becomes a flat bar, not a dropped one",
    r.bars[2][1] === 24397 && r.bars[2][2] === 24397 && r.bars[2][3] === 24397 && r.bars[2][4] === 24397,
    JSON.stringify(r.bars[2]));
  ok("empty dataSet is an honest error", win.__pdChartTest.collect({ chart: { dataSet: [], masterData: [] } }).ok === false);
  // ChartIQ sometimes wraps the symbol in an object ({symbol, ...}).
  const r2 = win.__pdChartTest.collect({ chart: { symbol: { symbol: "INFY" }, dataSet: stx.chart.dataSet } });
  ok("object-shaped chart.symbol unwrapped", r2.ok && r2.symbol === "INFY", JSON.stringify(r2.symbol));
}
{
  // frame: t0/t1 → setRange with awaited callback; without → setPeriodicity.
  const calls = [];
  const stx = {
    setRange: (opts, cb) => { calls.push(["range", opts]); cb(); },
    setPeriodicity: (per, cb) => { calls.push(["per", per]); cb(); },
  };
  let reply = null;
  const t0 = Date.parse("2026-08-13T03:45:00Z"), t1 = Date.parse("2026-08-13T10:00:00Z");
  win.__pdChartTest.frame(stx, { t0, t1 }, (r) => { reply = r; });
  ok("range request uses setRange and replies ok", reply && reply.ok && calls[0][0] === "range", JSON.stringify(reply));
  ok("range brackets the replay day at 1-minute",
    +calls[0][1].dtLeft < t0 && +calls[0][1].dtRight > t1 && calls[0][1].periodicity.timeUnit === "minute",
    JSON.stringify(calls[0][1].periodicity));
  ok("user's saved layout range untouched", calls[0][1].dontSaveRangeToLayout === true);
  reply = null;
  win.__pdChartTest.frame(stx, {}, (r) => { reply = r; });
  ok("no-range request just sets 1-minute periodicity", reply && reply.ok && calls[1][0] === "per" && calls[1][1].timeUnit === "minute");
  reply = null;
  win.__pdChartTest.frame({ setRange: () => { throw new Error("boom"); } }, { t0, t1 }, (r) => { reply = r; });
  ok("engine throwing becomes an error reply, not an exception", reply && reply.ok === false, JSON.stringify(reply));
}
{
  // handleChartReq: silent without an engine (another frame will answer),
  // answers via postMessage when this frame owns one.
  const sent = [];
  win.postMessage = (msg) => sent.push(msg);
  win.stxx = null;
  win.__pdChartTest.chartReq({ id: "x1", kind: "collect" });
  ok("no engine in this frame → stays silent", sent.length === 0, JSON.stringify(sent));
  win.stxx = {
    chart: { symbol: "NIFTY25AUGFUT", dataSet: [{ DT: new Date(Date.parse("2026-08-13T03:45:00Z")), Close: 24400 }] },
  };
  win.__pdChartTest.chartReq({ id: "x2", kind: "collect" });
  ok("engine frame answers with the request id",
    sent.length === 1 && sent[0].__paperdesk_chartres && sent[0].__paperdesk_chartres.id === "x2" && sent[0].__paperdesk_chartres.ok,
    JSON.stringify(sent[0]));
  win.stxx = null;
}

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
