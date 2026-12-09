/* Node harness: loads the content-script files into one shared scope,
 * stubs chrome.* and the quote feed, and exercises the engine. */

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");
const sandbox = {
  console,
  Date,
  Math,
  JSON,
  Number,
  setTimeout,
  clearTimeout,
  setInterval,
  clearInterval,
  document: { cookie: "", hidden: false, querySelectorAll: () => [] },
  fetch: async () => {
    throw new Error("no network in tests");
  },
  chrome: {
    storage: { local: { get: async () => ({}), set: async () => {} } },
    runtime: { id: "pdtestextensionid0000000000000", sendMessage: async () => ({ ok: false }) },
  },
};
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);

for (const f of ["core.js", "charges.js", "quotes.js", "engine.js", "bands.js", "flow.js", "chain.js", "replay.js", "hold.js"]) {
  const code = fs.readFileSync(path.join(root, "src", f), "utf8");
  vm.runInContext(code, sandbox, { filename: f });
}

const PD = sandbox.PD;

/* ---------- tiny assert ---------- */
let pass = 0,
  fail = 0;
const near = (a, b, tol = 0.02) => Math.abs(a - b) <= tol;
function ok(name, cond, extra) {
  if (cond) {
    pass++;
    console.log(`  ok   ${name}`);
  } else {
    fail++;
    console.log(`  FAIL ${name}${extra ? "  → " + extra : ""}`);
  }
}
function eq(name, got, want, tol) {
  ok(name, near(got, want, tol), `got ${got}, want ${want}`);
}

/* ---------- fixtures ---------- */
function setQuote(key, ltp, spread = 0) {
  PD.Q.cache[key] = {
    ltp,
    bid: spread ? ltp - spread / 2 : ltp,
    ask: spread ? ltp + spread / 2 : ltp,
    close: ltp,
    ts: Date.now(),
    src: "test",
  };
}
function fresh(capital = 100000, settings = {}) {
  PD.state = PD.blankState();
  PD.state.settings.enforceHours = false;
  PD.state.cash = capital;
  PD.state.settings.startingCapital = capital;
  Object.assign(PD.state.settings, settings);
  PD.Q.cache = {};
  PD.Q.subs = new Set();
}
PD.save = () => {}; // no persistence in tests

/* ================= charges ================= */
console.log("\ncharges");
fresh();
{
  // Equity delivery buy: 100 sh @ 1000 = 1,00,000 turnover
  const c = PD.computeCharges({
    segment: "EQ", product: "CNC", side: "BUY", price: 1000, qty: 100,
  });
  eq("CNC buy brokerage is zero", c.brokerage, 0);
  eq("CNC buy STT 0.1%", c.stt, 100);
  eq("CNC buy stamp 0.015%", c.stamp, 15);
  eq("CNC buy txn 0.00297%", c.txn, 2.97);
  eq("CNC buy GST 18% of (brok+txn+sebi)", c.gst, (0 + 2.97 + 0.1) * 0.18, 0.02);
  ok("CNC buy has no DP charge", c.dp === 0);

  const s = PD.computeCharges({
    segment: "EQ", product: "CNC", side: "SELL", price: 1000, qty: 100,
  });
  eq("CNC sell carries DP charge", s.dp, 15.34);
  eq("CNC sell has no stamp duty", s.stamp, 0);
}
{
  // Intraday: brokerage capped at Rs 20
  const c = PD.computeCharges({
    segment: "EQ", product: "MIS", side: "BUY", price: 1000, qty: 100,
  });
  eq("MIS brokerage capped at 20", c.brokerage, 20);
  eq("MIS buy STT is nil", c.stt, 0);
  const small = PD.computeCharges({
    segment: "EQ", product: "MIS", side: "BUY", price: 100, qty: 10,
  });
  eq("MIS brokerage 0.03% when under the cap", small.brokerage, 0.3);
}
{
  // Options: flat Rs 20, STT 0.1% on sell premium
  const b = PD.computeCharges({
    segment: "OPT", product: "NRML", side: "BUY", price: 100, qty: 75,
  });
  eq("option brokerage flat 20", b.brokerage, 20);
  eq("option buy STT nil", b.stt, 0);
  const s = PD.computeCharges({
    segment: "OPT", product: "NRML", side: "SELL", price: 100, qty: 75,
  });
  eq("option sell STT 0.1% of premium", s.stt, 7.5);
  eq("option txn 0.03503% of premium", s.txn, 7500 * 0.0003503, 0.02);
}
{
  const f = PD.computeCharges({
    segment: "FUT", product: "NRML", side: "SELL", price: 24000, qty: 25,
  });
  eq("futures sell STT 0.02%", f.stt, 600000 * 0.0002, 0.02);
  eq("futures brokerage capped at 20", f.brokerage, 20);
}
{
  fresh(100000, { realistic: false });
  const c = PD.computeCharges({
    segment: "EQ", product: "CNC", side: "BUY", price: 1000, qty: 100,
  });
  eq("simple mode charges nothing", c.total, 0);
}

/* ================= market orders ================= */
console.log("\nmarket fills");
fresh(100000, { realistic: false, slippageBps: 0 });
setQuote("NSE:INFY", 1500);
{
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ",
    product: "CNC", side: "BUY", type: "MARKET", qty: 10, lotSize: 1,
  });
  ok("market buy fills immediately", o.status === "COMPLETE", o.message);
  eq("fills at LTP with no slippage", o.avgPrice, 1500);
  const p = PD.state.positions["NSE:INFY:CNC"];
  eq("position qty", p.qty, 10);
  eq("avg price", p.avgPrice, 1500);
  eq("cash reduced by full CNC value", PD.state.cash, 100000 - 15000);
}
{
  setQuote("NSE:INFY", 1600);
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ",
    product: "CNC", side: "SELL", type: "MARKET", qty: 10, lotSize: 1,
  });
  ok("market sell fills", o.status === "COMPLETE", o.message);
  const p = PD.state.positions["NSE:INFY:CNC"];
  eq("position flat", p.qty, 0);
  eq("realised 100 x 10", p.realized, 1000);
  eq("cash back to start plus profit", PD.state.cash, 101000);
}

/* ================= slippage and spread ================= */
console.log("\nslippage + spread");
fresh(1000000, { realistic: true, slippageBps: 10, useDepth: true });
setQuote("NSE:TCS", 4000, 4); // bid 3998 / ask 4002
{
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "TCS", segment: "EQ",
    product: "MIS", side: "BUY", type: "MARKET", qty: 10, lotSize: 1,
  });
  eq("market buy lifts the ask plus 10bps", o.avgPrice, 4002 * 1.001, 0.02);
  ok("buy fill is worse than LTP", o.avgPrice > 4000);
}
{
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "TCS", segment: "EQ",
    product: "MIS", side: "SELL", type: "MARKET", qty: 10, lotSize: 1,
  });
  eq("market sell hits the bid minus 10bps", o.avgPrice, 3998 * 0.999, 0.02);
  ok("sell fill is worse than LTP", o.avgPrice < 4000);
}

/* ================= limit orders ================= */
console.log("\nlimit orders");
fresh(1000000, { realistic: false, slippageBps: 0 });
setQuote("NSE:SBIN", 800);
{
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "SBIN", segment: "EQ",
    product: "MIS", side: "BUY", type: "LIMIT", qty: 100, price: 790, lotSize: 1,
  });
  ok("buy limit below market stays open", o.status === "OPEN", o.status);
  setQuote("NSE:SBIN", 795);
  PD.E.onTick();
  ok("still open at 795", o.status === "OPEN");
  setQuote("NSE:SBIN", 789);
  PD.E.onTick();
  ok("fills once price trades through", o.status === "COMPLETE");
  eq("filled at the limit, not worse", o.avgPrice, 789);
}
{
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "SBIN", segment: "EQ",
    product: "MIS", side: "SELL", type: "LIMIT", qty: 100, price: 810, lotSize: 1,
  });
  ok("sell limit above market stays open", o.status === "OPEN");
  setQuote("NSE:SBIN", 815);
  PD.E.onTick();
  ok("fills when price rises through", o.status === "COMPLETE");
  eq("sell limit fills at the better touch", o.avgPrice, 815);
}

/* ================= stop orders ================= */
console.log("\nstop orders");
fresh(1000000, { realistic: false, slippageBps: 0 });
setQuote("NSE:RELIANCE", 1400);
{
  const bad = PD.E.place({
    exchange: "NSE", tradingsymbol: "RELIANCE", segment: "EQ",
    product: "MIS", side: "BUY", type: "SL-M", qty: 10, trigger: 1390, lotSize: 1,
  });
  ok("buy stop below LTP is rejected", bad.status === "REJECTED", bad.message);

  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "RELIANCE", segment: "EQ",
    product: "MIS", side: "BUY", type: "SL-M", qty: 10, trigger: 1420, lotSize: 1,
  });
  ok("valid buy stop rests", o.status === "OPEN", o.message);
  setQuote("NSE:RELIANCE", 1419);
  PD.E.onTick();
  ok("not armed below trigger", o.status === "OPEN");
  setQuote("NSE:RELIANCE", 1425);
  PD.E.onTick();
  ok("SL-M fires through the trigger", o.status === "COMPLETE");
  eq("SL-M fills at market", o.avgPrice, 1425);
}
{
  // SL (stop-limit): arms at trigger, then works as a limit
  setQuote("NSE:RELIANCE", 1425);
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "RELIANCE", segment: "EQ",
    product: "MIS", side: "SELL", type: "SL", qty: 10, trigger: 1400, price: 1395, lotSize: 1,
  });
  ok("sell stop-limit rests", o.status === "OPEN", o.message);
  setQuote("NSE:RELIANCE", 1410);
  PD.E.onTick();
  ok("not armed above trigger", o.status === "OPEN" && !o.triggered);
  setQuote("NSE:RELIANCE", 1399);
  PD.E.onTick();
  ok("arms and fills inside the limit", o.status === "COMPLETE", o.message);
  eq("fills at the touch, better than the limit", o.avgPrice, 1399);
}
{
  // The classic stop-limit failure: price gaps straight through the limit,
  // the order arms but never fills. A paper sim that silently fills here
  // would teach the wrong lesson.
  setQuote("NSE:RELIANCE", 1425);
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "RELIANCE", segment: "EQ",
    product: "MIS", side: "SELL", type: "SL", qty: 10, trigger: 1400, price: 1395, lotSize: 1,
  });
  setQuote("NSE:RELIANCE", 1370); // gap below the limit
  PD.E.onTick();
  ok("armed but unfilled after a gap through", o.status === "OPEN" && o.triggered === true, o.status);
  setQuote("NSE:RELIANCE", 1396); // price comes back
  PD.E.onTick();
  ok("fills when price returns above the limit", o.status === "COMPLETE");
  eq("fill price on the return", o.avgPrice, 1396);
}

/* ================= shorting and flipping ================= */
console.log("\nshort + reversal");
fresh(1000000, { realistic: false, slippageBps: 0, futMarginPct: 12 });
setQuote("NFO:NIFTY25AUGFUT", 24000);
{
  const o = PD.E.place({
    exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT",
    product: "NRML", side: "SELL", type: "MARKET", qty: 25, lotSize: 25,
  });
  ok("futures short fills", o.status === "COMPLETE", o.message);
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  eq("short qty is negative", p.qty, -25);
  eq("margin is 12% of contract value", p.marginBlocked, 24000 * 25 * 0.12);
  eq("cash reduced by margin only", PD.state.cash, 1000000 - 72000);

  setQuote("NFO:NIFTY25AUGFUT", 23900);
  eq("short gains when price falls", PD.E.unrealized(p), 2500);
}
{
  // Buy 50 against a 25 short: closes the short and opens a 25 long
  setQuote("NFO:NIFTY25AUGFUT", 23900);
  const o = PD.E.place({
    exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", segment: "FUT",
    product: "NRML", side: "BUY", type: "MARKET", qty: 50, lotSize: 25,
  });
  ok("reversing order fills", o.status === "COMPLETE", o.message);
  const p = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
  eq("position flipped to long 25", p.qty, 25);
  eq("realised the short profit", p.realized, 2500);
  eq("new long avg is the fill price", p.avgPrice, 23900);
}

/* ================= lot size + funds guards ================= */
console.log("\nvalidation");
fresh(50000, { realistic: false });
setQuote("NFO:NIFTY25AUG24500CE", 120);
{
  const o = PD.E.place({
    exchange: "NFO", tradingsymbol: "NIFTY25AUG24500CE", segment: "OPT",
    product: "NRML", side: "BUY", type: "MARKET", qty: 30, lotSize: 75,
  });
  ok("odd lot rejected", o.status === "REJECTED" && /lot size/.test(o.message), o.message);
}
{
  const o = PD.E.place({
    exchange: "NFO", tradingsymbol: "NIFTY25AUG24500CE", segment: "OPT",
    product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75,
  });
  ok("long option fills", o.status === "COMPLETE", o.message);
  eq("premium fully debited", PD.state.cash, 50000 - 9000);
}
{
  const o = PD.E.place({
    exchange: "NFO", tradingsymbol: "NIFTY25AUG24500CE", segment: "OPT",
    product: "NRML", side: "BUY", type: "MARKET", qty: 750, lotSize: 75,
  });
  ok("oversized order rejected on funds", o.status === "REJECTED" && /Insufficient/.test(o.message), o.message);
}
{
  fresh(100000, { realistic: false });
  setQuote("NSE:INFY", 1500);
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ",
    product: "CNC", side: "SELL", type: "MARKET", qty: 10, lotSize: 1,
  });
  ok("CNC short delivery blocked", o.status === "REJECTED" && /short delivery/.test(o.message), o.message);
}

/* ================= MIS leverage ================= */
console.log("\nMIS leverage");
fresh(100000, { realistic: false, misLeverage: 5 });
setQuote("NSE:HDFCBANK", 1000);
{
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "HDFCBANK", segment: "EQ",
    product: "MIS", side: "BUY", type: "MARKET", qty: 300, lotSize: 1,
  });
  ok("3,00,000 exposure allowed on 1,00,000 at 5x", o.status === "COMPLETE", o.message);
  eq("margin blocked is value/5", PD.state.positions["NSE:HDFCBANK:MIS"].marginBlocked, 60000);
  eq("cash left", PD.state.cash, 40000);
}

/* ================= round trip with charges ================= */
console.log("\nround trip with charges");
fresh(1000000, { realistic: true, slippageBps: 0, useDepth: false });
setQuote("NSE:ITC", 400);
{
  const b = PD.E.place({
    exchange: "NSE", tradingsymbol: "ITC", segment: "EQ",
    product: "MIS", side: "BUY", type: "MARKET", qty: 500, lotSize: 1,
  });
  setQuote("NSE:ITC", 404);
  const s = PD.E.place({
    exchange: "NSE", tradingsymbol: "ITC", segment: "EQ",
    product: "MIS", side: "SELL", type: "MARKET", qty: 500, lotSize: 1,
  });
  ok("both legs filled", b.status === "COMPLETE" && s.status === "COMPLETE");
  const p = PD.state.positions["NSE:ITC:MIS"];
  eq("gross realised", p.realized, 2000);
  ok("charges were applied", p.charges > 0, `charges=${p.charges}`);
  const sum = PD.E.summary();
  eq("net P&L is gross minus charges", sum.netPnl, 2000 - p.charges, 0.05);
  ok("net is less than gross", sum.netPnl < 2000);
}

/* ================= summary + square-off ================= */
console.log("\nsummary + square off");
fresh(100000, { realistic: false, autoSquareOff: true, squareOffTime: "00:00" });
setQuote("NSE:WIPRO", 250);
{
  PD.E.place({
    exchange: "NSE", tradingsymbol: "WIPRO", segment: "EQ",
    product: "MIS", side: "BUY", type: "MARKET", qty: 100, lotSize: 1,
  });
  setQuote("NSE:WIPRO", 255);
  const before = PD.E.summary();
  eq("unrealised marks to market", before.unrealized, 500);
  eq("equity = cash + margin + unrealised", before.equity, 100500, 0.05);
  PD.E.onTick();
  eq("MIS auto-squared off", PD.state.positions["NSE:WIPRO:MIS"].qty, 0);
  const after = PD.E.summary();
  eq("realised after square-off", after.realized, 500);
}
{
  // CNC must survive square-off
  fresh(100000, { realistic: false, autoSquareOff: true, squareOffTime: "00:00" });
  setQuote("NSE:WIPRO", 250);
  PD.E.place({
    exchange: "NSE", tradingsymbol: "WIPRO", segment: "EQ",
    product: "CNC", side: "BUY", type: "MARKET", qty: 100, lotSize: 1,
  });
  PD.E.onTick();
  eq("CNC holding untouched by square-off", PD.state.positions["NSE:WIPRO:CNC"].qty, 100);
}

/* ================= cancel + pause ================= */
console.log("\ncancel + pause");
fresh(100000, { realistic: false });
setQuote("NSE:INFY", 1500);
{
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ",
    product: "MIS", side: "BUY", type: "LIMIT", qty: 10, price: 1400, lotSize: 1,
  });
  ok("cancel works on an open order", PD.E.cancel(o.id) === true);
  ok("status is cancelled", o.status === "CANCELLED");
  setQuote("NSE:INFY", 1350);
  PD.E.onTick();
  ok("cancelled order never fills", o.status === "CANCELLED");

  PD.state.settings.paused = true;
  const p = PD.E.place({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ",
    product: "MIS", side: "BUY", type: "MARKET", qty: 10, lotSize: 1,
  });
  ok("paused blocks new orders", p.status === "REJECTED" && /paused/.test(p.message), p.message);
}

/* ================= formatting ================= */
console.log("\nformatting");
ok("indian grouping", PD.inr(1234567.891) === "12,34,567.89", PD.inr(1234567.891));
ok("small numbers", PD.inr(999) === "999.00", PD.inr(999));
ok("negatives", PD.inr(-123456) === "-1,23,456.00", PD.inr(-123456));
ok("lakh boundary", PD.inr(100000) === "1,00,000.00", PD.inr(100000));

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
