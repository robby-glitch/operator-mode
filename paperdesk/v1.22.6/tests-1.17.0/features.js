/* Tests for v1.3.0: market-hours guard, expiry settlement, round-trip stats,
 * and the strategy builder's payoff / basket-margin math. */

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
  console, Date, Math, JSON, Number, Set, Object, Array, Infinity,
  setTimeout, clearTimeout, setInterval, clearInterval,
  location: { origin: "https://kite.zerodha.com" },
  document: { cookie: "", hidden: false, querySelectorAll: () => [] },
  fetch: async () => { throw new Error("offline"); },
  chrome: { storage: { local: { get: async () => ({}), set: async () => {} } }, runtime: { id: "pdtestextensionid0000000000000", sendMessage: async () => ({ ok: false }) } },
};
sb.postMessage = () => {};
sb.window = sb;
vm.createContext(sb);
for (const f of ["core.js", "charges.js", "quotes.js", "engine.js", "bands.js", "flow.js", "chain.js", "replay.js", "hold.js", "stats.js", "strategy.js"]) {
  vm.runInContext(fs.readFileSync(path.join(root, "src", f), "utf8"), sb, { filename: f });
}
const PD = sb.PD;
PD.save = () => {};

const setQ = (k, ltp) => {
  PD.Q.cache[k] = { ltp, bid: ltp, ask: ltp, close: ltp, ts: Date.now(), src: "test" };
};
function fresh(cash = 1000000, settings = {}) {
  PD.state = PD.blankState();
  PD.state.cash = cash;
  PD.state.settings.startingCapital = cash;
  Object.assign(PD.state.settings, { realistic: false, slippageBps: 0 }, settings);
  PD.Q.cache = {};
  PD.Q.subs = new Set();
  PD.E._instCache = {};
  PD.readonly = false;
}

/* ================= market hours ================= */
console.log("\nmarket hours");
{
  fresh(1000000, { enforceHours: true });
  setQ("NSE:INFY", 1500);
  const realIst = PD.E.istNow;

  // Tuesday 14:00 IST — open
  PD.E.istNow = () => new Date("2026-08-18T14:00:00");
  ok("weekday afternoon is open", PD.E.marketOpen() === true);
  // Tuesday 09:14 — not yet
  PD.E.istNow = () => new Date("2026-08-18T09:14:00");
  ok("09:14 is closed", PD.E.marketOpen() === false);
  // Tuesday 09:15 — open
  PD.E.istNow = () => new Date("2026-08-18T09:15:00");
  ok("09:15 opens", PD.E.marketOpen() === true);
  // Tuesday 15:31 — closed
  PD.E.istNow = () => new Date("2026-08-18T15:31:00");
  ok("15:31 is closed", PD.E.marketOpen() === false);
  // Saturday noon — closed
  PD.E.istNow = () => new Date("2026-08-22T12:00:00");
  ok("Saturday is closed", PD.E.marketOpen() === false);

  // Market order at 2am rejected with a sane message
  PD.E.istNow = () => new Date("2026-08-18T02:00:00");
  const o = PD.E.place({ exchange: "NSE", tradingsymbol: "INFY", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 10, lotSize: 1 });
  ok("2am market order rejected", o.status === "REJECTED" && /Market closed/.test(o.message), o.message);

  // Limit order may REST overnight but must not fill until open
  const lo = PD.E.place({ exchange: "NSE", tradingsymbol: "INFY", segment: "EQ", product: "MIS", side: "BUY", type: "LIMIT", qty: 10, price: 1600, lotSize: 1 });
  ok("overnight limit rests", lo.status === "OPEN", lo.message);
  PD.E.onTick();
  ok("no fill while closed even though price qualifies", lo.status === "OPEN");
  PD.E.istNow = () => new Date("2026-08-18T09:20:00");
  PD.E.onTick();
  ok("fills once the market opens", lo.status === "COMPLETE");

  // Setting off disables the guard
  fresh(1000000, { enforceHours: false });
  setQ("NSE:INFY", 1500);
  PD.E.istNow = () => new Date("2026-08-18T02:00:00");
  const o2 = PD.E.place({ exchange: "NSE", tradingsymbol: "INFY", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 10, lotSize: 1 });
  ok("guard off → order fills anytime", o2.status === "COMPLETE", o2.message);
  PD.E.istNow = realIst;
}

/* ================= read-only tab ================= */
console.log("\nread-only (second tab)");
{
  fresh();
  setQ("NSE:INFY", 1500);
  PD.readonly = true;
  const before = PD.state.orders.length;
  const o = PD.E.place({ exchange: "NSE", tradingsymbol: "INFY", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 10, lotSize: 1 });
  /* 1.21.0 changed the WORDING, not the rule: a follower tab still may not
   * write the account directly. What is new is that it no longer has to give
   * up — PD.E.submit() forwards the order to the tab that owns the engine.
   * Assert the behaviour (refused, nothing written), not the old sentence. */
  ok("read-only tab cannot place directly", o.status === "REJECTED", o.message);
  ok("read-only place writes nothing to the account", PD.state.orders.length === before, String(PD.state.orders.length));
  ok("and there IS a forwarding path for it", typeof PD.E.submit === "function");
  PD.readonly = false;
}

/* ================= expiry settlement ================= */
console.log("\nexpiry settlement");
{
  fresh(1000000, { enforceHours: false });
  PD.Inst.loaded.NFO = [
    { instrument_token: 1, tradingsymbol: "NIFTY25AUG24500CE", exchange: "NFO", lot_size: 75, instrument_type: "CE", expiry: "2026-08-27", strike: 24500 },
  ];
  setQ("NFO:NIFTY25AUG24500CE", 120);
  const realIst = PD.E.istNow;
  PD.E.istNow = () => new Date("2026-08-20T11:00:00"); // a week before expiry

  const o = PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUG24500CE", segment: "OPT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75 });
  ok("option bought before expiry", o.status === "COMPLETE", o.message);
  const cashAfterBuy = PD.state.cash;

  // Expiry afternoon, pre-close: nothing settles yet.
  PD.E.istNow = () => new Date("2026-08-27T15:00:00");
  PD.E.settleExpired();
  eq("still open before 15:30 on expiry day", PD.state.positions["NFO:NIFTY25AUG24500CE:NRML"].qty, 75);

  // After close on expiry day: settles at last price.
  setQ("NFO:NIFTY25AUG24500CE", 180);
  PD.E.istNow = () => new Date("2026-08-27T15:35:00");
  const n = PD.E.settleExpired();
  ok("one position settled", n === 1);
  const p = PD.state.positions["NFO:NIFTY25AUG24500CE:NRML"];
  eq("position flat after settlement", p.qty, 0);
  eq("realised the move to the settlement price", p.realized, (180 - 120) * 75);
  eq("premium + profit back in cash", PD.state.cash, cashAfterBuy + 120 * 75 + 60 * 75);
  ok("settlement recorded in the trade log", PD.state.trades[0].note === "expiry settlement");

  // New orders in a dead contract are rejected.
  const dead = PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUG24500CE", segment: "OPT", product: "NRML", side: "BUY", type: "MARKET", qty: 75, lotSize: 75 });
  ok("expired contract rejects new orders", dead.status === "REJECTED" && /expired/.test(dead.message), dead.message);

  // Resting orders in expired contracts get cancelled.
  fresh(1000000, { enforceHours: false });
  PD.E.istNow = () => new Date("2026-08-20T11:00:00");
  setQ("NFO:NIFTY25AUG24500CE", 120);
  const rest = PD.E.place({ exchange: "NFO", tradingsymbol: "NIFTY25AUG24500CE", segment: "OPT", product: "NRML", side: "BUY", type: "LIMIT", qty: 75, price: 100, lotSize: 75 });
  ok("limit rests before expiry", rest.status === "OPEN");
  PD.E.istNow = () => new Date("2026-08-28T10:00:00"); // day after expiry
  PD.E.settleExpired();
  ok("resting order cancelled after expiry", rest.status === "CANCELLED" && /expired/i.test(rest.message), rest.message);
  PD.E.istNow = realIst;
}

/* ================= round-trip stats ================= */
console.log("\nround trips + summary");
{
  fresh(100000, { enforceHours: false, realistic: true, useDepth: false });
  setQ("NSE:ITC", 400);
  // Trip 1: win
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 100, lotSize: 1 });
  setQ("NSE:ITC", 410);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "SELL", type: "MARKET", qty: 100, lotSize: 1 });
  // Trip 2: loss
  setQ("NSE:ITC", 410);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 100, lotSize: 1 });
  setQ("NSE:ITC", 404);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "SELL", type: "MARKET", qty: 100, lotSize: 1 });
  // An open (incomplete) position must NOT appear in trips
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 50, lotSize: 1 });

  const trips = PD.S.roundTrips();
  ok("two closed round trips found", trips.length === 2, String(trips.length));
  ok("open position excluded", trips.every((t) => t.qty === 100));
  ok("trip 1 net is gross minus charges", trips[0].net < 1000 && trips[0].net > 900, String(trips[0].net));
  ok("trip 2 is a loss after charges", trips[1].net < -600, String(trips[1].net));

  const s = PD.S.summary(trips);
  eq("win rate 50%", s.winRate, 50);
  ok("expectancy = mean net", near(s.expectancy, (trips[0].net + trips[1].net) / 2, 0.01));
  ok("equity curve has start + 2 points", s.curve.length === 3);
  eq("curve ends at start + total net", s.curve[2].eq, 100000 + s.totalNet, 0.05);
  ok("max drawdown equals the losing trip", near(s.maxDD, -trips[1].net, 0.05), `${s.maxDD} vs ${-trips[1].net}`);
  ok("per-symbol rollup exists", s.bySymbol.ITC && s.bySymbol.ITC.trips === 2);
  ok("hour bucket sums to total", near(Object.values(s.byHour).reduce((a, b) => a + b, 0), s.totalNet, 0.05));
}

/* ================= strategy payoff + margin ================= */
console.log("\nstrategy payoff");
{
  // Bull call spread 24500/24600, both lots of 75: defined risk.
  const legs = [
    { tradingsymbol: "A", kind: "CE", strike: 24500, side: "BUY", price: 150, qty: 75, lotSize: 75 },
    { tradingsymbol: "B", kind: "CE", strike: 24600, side: "SELL", price: 100, qty: 75, lotSize: 75 },
  ];
  eq("payoff far below both strikes = net debit", PD.ST.payoffAt(legs, 24000), -50 * 75);
  eq("payoff far above both strikes = width - debit", PD.ST.payoffAt(legs, 25200), (100 - 50) * 75);
  eq("payoff at breakeven is zero", PD.ST.payoffAt(legs, 24550), 0);

  const a = PD.ST.analyse(legs);
  ok("spread detected as bounded", a.bounded === true);
  eq("max loss is the debit", a.minP, -50 * 75, 5);
  eq("max profit is width minus debit", a.maxP, 50 * 75, 5);
  ok("breakeven near 24550", a.breakevens.some((b) => Math.abs(b - 24550) < 3), a.breakevens.join(","));
  eq("net premium is a 50-point debit", a.netPremium, -50 * 75);

  fresh();
  const m = PD.ST.margin(legs, a);
  ok("defined-risk margin ≈ max loss (basket benefit)", m.benefit && m.margin <= -a.minP * 1.05 + 1, `${m.margin}`);
  ok("basket margin below leg-by-leg", m.margin < m.perLeg, `${m.margin} vs ${m.perLeg}`);
}
{
  // Naked short call: unbounded risk — no margin benefit allowed.
  const legs = [{ tradingsymbol: "C", kind: "CE", strike: 24500, side: "SELL", price: 150, qty: 75, lotSize: 75 }];
  const a = PD.ST.analyse(legs);
  ok("naked short detected as unbounded", a.bounded === false);
  fresh();
  const m = PD.ST.margin(legs, a);
  ok("unbounded risk gets full per-leg margin", !m.benefit && near(m.margin, m.perLeg, 0.01));
}
{
  // Short straddle: unbounded both sides.
  const legs = [
    { tradingsymbol: "D", kind: "CE", strike: 24500, side: "SELL", price: 150, qty: 75, lotSize: 75 },
    { tradingsymbol: "E", kind: "PE", strike: 24500, side: "SELL", price: 140, qty: 75, lotSize: 75 },
  ];
  const a = PD.ST.analyse(legs);
  ok("short straddle flagged unbounded", a.bounded === false);
  eq("straddle max profit = total credit", a.maxP, 290 * 75, 10);
  ok("two breakevens", a.breakevens.length === 2, a.breakevens.join(","));
}
{
  // Iron condor: bounded.
  const legs = [
    { tradingsymbol: "F", kind: "PE", strike: 24000, side: "BUY", price: 40, qty: 75, lotSize: 75 },
    { tradingsymbol: "G", kind: "PE", strike: 24200, side: "SELL", price: 80, qty: 75, lotSize: 75 },
    { tradingsymbol: "H", kind: "CE", strike: 24800, side: "SELL", price: 85, qty: 75, lotSize: 75 },
    { tradingsymbol: "I", kind: "CE", strike: 25000, side: "BUY", price: 45, qty: 75, lotSize: 75 },
  ];
  const a = PD.ST.analyse(legs);
  ok("iron condor bounded", a.bounded === true);
  eq("condor credit", a.netPremium, 80 * 75, 5);
  eq("condor max loss = width - credit", a.minP, -(200 - 80) * 75, 10);
}

/* ================= journal: setups + notes ================= */
console.log("\njournal");
{
  fresh(100000, { enforceHours: false, realistic: false });
  setQ("NSE:ITC", 400);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 100, lotSize: 1, setup: "ORB breakout", note: "clean 5m break of range high" });
  setQ("NSE:ITC", 408);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "SELL", type: "MARKET", qty: 100, lotSize: 1 });
  setQ("NSE:ITC", 408);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 100, lotSize: 1, setup: "revenge", note: "chased it" });
  setQ("NSE:ITC", 400);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "SELL", type: "MARKET", qty: 100, lotSize: 1 });

  ok("fill records carry the setup", PD.state.trades.some((t) => t.setup === "ORB breakout"));
  const trips = PD.S.roundTrips();
  ok("trip inherits the entry setup", trips[0].setup === "ORB breakout", trips[0].setup);
  ok("trip inherits the entry note", /range high/.test(trips[0].note));
  ok("second trip tagged separately", trips[1].setup === "revenge");

  const s = PD.S.summary(trips);
  ok("per-setup rollup built", !!s.bySetup["ORB breakout"] && !!s.bySetup.revenge);
  ok("winning setup positive, losing negative",
    s.bySetup["ORB breakout"].net > 0 && s.bySetup.revenge.net < 0,
    JSON.stringify(s.bySetup));
  eq("setup expectancy = net / trips", s.bySetup.revenge.expectancy, s.bySetup.revenge.net, 0.01);

  // Post-trade edit overrides the recorded tag.
  const exitId = trips[1].exitTradeId;
  PD.state.journal[exitId] = { setup: "FOMO", note: "renamed honestly" };
  const trips2 = PD.S.roundTrips();
  ok("journal edit overrides setup", trips2[1].setup === "FOMO", trips2[1].setup);
  ok("journal edit overrides note", trips2[1].note === "renamed honestly");
  const s2 = PD.S.summary(trips2);
  ok("rollup follows the edit", !!s2.bySetup.FOMO && !s2.bySetup.revenge);

  // Untagged trades group under (untagged)
  setQ("NSE:ITC", 400);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 10, lotSize: 1 });
  setQ("NSE:ITC", 401);
  PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "SELL", type: "MARKET", qty: 10, lotSize: 1 });
  const s3 = PD.S.summary(PD.S.roundTrips());
  ok("untagged bucket exists", !!s3.bySetup["(untagged)"]);

  // Oversized input is clamped, not stored raw.
  const big = PD.E.place({ exchange: "NSE", tradingsymbol: "ITC", segment: "EQ", product: "MIS", side: "BUY", type: "MARKET", qty: 10, lotSize: 1, setup: "x".repeat(300), note: "y".repeat(2000) });
  ok("setup clamped to 40 chars", big.setup.length === 40, String(big.setup.length));
  ok("note clamped to 400 chars", big.note.length === 400, String(big.note.length));
}

console.log(`\n${pass} passed, ${fail} failed\n`);
process.exit(fail ? 1 : 0);
