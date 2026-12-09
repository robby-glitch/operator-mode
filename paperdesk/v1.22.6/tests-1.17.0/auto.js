/* Tests for the Band Rotation Auto-Pilot: index detection, ATM selection,
 * the verdict gate, entry plumbing, the σ-ladder trail (breakeven → rungs →
 * opposite-band target), guardrails, and the replay (backtest) vehicle. */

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
for (const f of ["core.js", "charges.js", "quotes.js", "engine.js", "bands.js", "flow.js", "chain.js", "replay.js", "hold.js", "auto.js", "stats.js"]) {
  vm.runInContext(fs.readFileSync(path.join(root, "src", f), "utf8"), sb, { filename: f });
}
const PD = sb.PD;
PD.save = () => {};
PD.state = PD.blankState();
PD.state.settings.enforceHours = false;
PD.state.settings.realistic = false;
// 1.19.0+: the accumulator, not the chart study — this suite feeds ticks.
PD.state.settings.sigmaSource = "own";
PD.state.settings.startingCapital = 2000000;
PD.state.cash = 2000000;

// Pin the clock at 10:30 IST on a Monday so windows behave.
let istFixed = new Date("2026-08-17T10:30:00Z");
PD.E.istNow = () => istFixed;
/* 1.18.0 moved every session cutoff onto PD.istMinutes(), which reads the WALL
 * clock. Pin that to the same fake clock — otherwise the pocket gate's time
 * refusal depends on what time of day the suite happens to be run. */
PD.istMinutes = () => istFixed.getUTCHours() * 60 + istFixed.getUTCMinutes();
PD.istClock = () => `${String(istFixed.getUTCHours()).padStart(2, "0")}:${String(istFixed.getUTCMinutes()).padStart(2, "0")}`;
/* The fixture instrument dump carries a FIXED expiry (2026-08-18), so the
 * pocket gate's DTE rule would give a different answer depending on the day
 * this suite is run — it refused every entry when run on 2026-08-17. Pin DTE
 * too; the rule itself is covered in tests/regress.js. */
PD.dteForIndex = () => 3;

// Instruments: two expiries so "nearest" matters; three indices; noise rows.
PD.Inst.loaded = {
  NFO: [],
  BFO: [],
};
for (const k of [24300, 24400, 24500, 24600]) {
  for (const [exp, tag] of [["2026-08-18", "18AUG"], ["2026-08-25", "25AUG"]]) {
    PD.Inst.loaded.NFO.push(
      { exchange: "NFO", tradingsymbol: `NIFTY${tag}${k}CE`, name: "NIFTY", instrument_type: "CE", expiry: exp, strike: k, lot_size: 75 },
      { exchange: "NFO", tradingsymbol: `NIFTY${tag}${k}PE`, name: "NIFTY", instrument_type: "PE", expiry: exp, strike: k, lot_size: 75 },
    );
  }
}
for (const k of [55000, 55500, 56000]) {
  PD.Inst.loaded.NFO.push(
    { exchange: "NFO", tradingsymbol: `BANKNIFTY18AUG${k}CE`, name: "BANKNIFTY", instrument_type: "CE", expiry: "2026-08-18", strike: k, lot_size: 35 },
    { exchange: "NFO", tradingsymbol: `BANKNIFTY18AUG${k}PE`, name: "BANKNIFTY", instrument_type: "PE", expiry: "2026-08-18", strike: k, lot_size: 35 },
  );
}
for (const k of [80500, 81000, 81500]) {
  PD.Inst.loaded.BFO.push(
    { exchange: "BFO", tradingsymbol: `SENSEX18AUG${k}CE`, name: "SENSEX", instrument_type: "CE", expiry: "2026-08-18", strike: k, lot_size: 20 },
    { exchange: "BFO", tradingsymbol: `SENSEX18AUG${k}PE`, name: "SENSEX", instrument_type: "PE", expiry: "2026-08-18", strike: k, lot_size: 20 },
  );
}
// An expired option must never be picked.
PD.Inst.loaded.NFO.push({ exchange: "NFO", tradingsymbol: "NIFTYOLD24500CE", name: "NIFTY", instrument_type: "CE", expiry: "2026-08-10", strike: 24500, lot_size: 75 });

PD.Q.requestStream = () => 0; // no real socket in tests

const FUT = "NFO:NIFTY25AUGFUT";
const setQ = (k, ltp, extra) =>
  (PD.Q.cache[k] = Object.assign({ ltp, bid: ltp - 0.1, ask: ltp + 0.1, close: ltp, atp: 24500, vol: 1e6, ts: Date.now(), src: "test" }, extra));

/** Band state: vwap 24500, σ = 10 exactly. */
function primeBands() {
  PD.B.s[FUT] = { prevVol: 1e6, W: 100, S: 100 * 100, ticks: 500, t0: Date.now() - 3600000, zone: "buy", lastAlert: 0, oi: [] };
}
const sweep = () => { PD.A._lastSweep = 0; PD.A.sweep(); };

(async () => {
  console.log("\nindex detection from quote keys");
  {
    ok("NIFTY future maps to NIFTY", PD.A.indexOfKey("NFO:NIFTY25AUGFUT") === "NIFTY");
    ok("BANKNIFTY future does NOT fall into NIFTY", PD.A.indexOfKey("NFO:BANKNIFTY25AUGFUT") === "BANKNIFTY");
    ok("SENSEX future maps via BFO", PD.A.indexOfKey("BFO:SENSEX25AUGFUT") === "SENSEX");
    ok("an option is not a signal source", PD.A.indexOfKey("NFO:NIFTY18AUG24500CE") === null);
    ok("a stock is not an index", PD.A.indexOfKey("NSE:INFY") === null);
  }

  console.log("\nATM option selection");
  {
    const ce = PD.A.pickAtm("NIFTY", "buy", 24462);
    ok("buy zone picks the nearest-strike CE", ce && ce.tradingsymbol === "NIFTY18AUG24500CE", JSON.stringify(ce));
    const pe = PD.A.pickAtm("NIFTY", "sell", 24462);
    ok("sell zone picks the nearest-strike PE", pe && pe.tradingsymbol === "NIFTY18AUG24500PE");
    ok("nearest expiry wins over the monthly", ce.expiry === "2026-08-18");
    const sx = PD.A.pickAtm("SENSEX", "buy", 80980);
    ok("SENSEX resolves from the BFO dump", sx && sx.tradingsymbol === "SENSEX18AUG81000CE", JSON.stringify(sx));
    ok("unknown index → null", PD.A.pickAtm("MIDCPNIFTY", "buy", 12000) === null);
  }

  console.log("\nentry: gate first, then the trade");
  {
    const cfg = PD.A.cfg();
    cfg.on = true;
    primeBands();
    setQ(FUT, 24478);                       // −2.2σ
    setQ("NFO:NIFTY18AUG24500CE", 152.5, { atp: 0, vol: 0 });

    // Verdict says no → no trade, and the skip is explained in the log.
    PD.B.touchVerdict = () => ({ score: -1, label: "KHATRA — band toot sakta hai", tone: "bad", bits: [] });
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    ok("negative verdict blocks the entry", !PD.A.st("NIFTY").pos, JSON.stringify(PD.A.st("NIFTY").pos));
    ok("skip logged with the verdict reason", cfg.log.some((e) => e.kind === "skip" && /verdict ne roka/.test(e.msg)),
      JSON.stringify(cfg.log));

    // Verdict positive → ATM CE bought, 1 lot, through the normal engine.
    PD.B.touchVerdict = () => ({ score: 2, label: "SETUP STRONG — plan ke mutabik", tone: "good", bits: [] });
    PD.A.st("NIFTY").lastEntry = 0;
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    const st = PD.A.st("NIFTY");
    ok("auto position opened", !!st.pos && st.pos.sym === "NIFTY18AUG24500CE", JSON.stringify(st.pos && st.pos.sym));
    const pos = PD.state.positions["NFO:NIFTY18AUG24500CE:NRML"];
    ok("real engine position exists (1 lot long)", pos && pos.qty === 75, JSON.stringify(pos && pos.qty));
    eq("entry premium recorded", st.pos.entryPrem, 152.5, 0.5);
    eq("initial stop sits beyond −3σ (vwap − 3.25σ)", st.pos.sl, 24500 - 32.5);
    eq("risk measured on the underlying", st.pos.risk, 24478 - 24467.5);
    ok("order tagged as the auto setup", PD.state.orders[0].setup === "Band Rotation AUTO", PD.state.orders[0].setup);

    // Second alert while in a trade → one at a time.
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.4 });
    ok("one auto-trade per index at a time", Object.keys(PD.state.positions).filter((k) => /CE|PE/.test(k)).length === 1);
  }

  console.log("\nσ-ladder: breakeven → rungs → opposite band");
  {
    const st = PD.A.st("NIFTY");
    const p = st.pos;

    setQ(FUT, 24487); sweep();
    ok("below +1R the stop stays put", !p.be && near(p.sl, 24467.5), `sl=${p.sl}`);

    setQ(FUT, 24489); sweep();                  // +1R (risk 10.5 → 24488.5)
    ok("+1R moves stop to breakeven", p.be && near(p.sl, 24478), `sl=${p.sl}`);
    ok("breakeven note in the log (Hinglish)", PD.A.cfg().log.some((e) => /FREE hai, saans lo/.test(e.msg)));

    setQ(FUT, 24501); sweep();                  // crossed VWAP
    eq("VWAP claimed → stop trails to vwap−1σ", p.sl, 24490);
    setQ(FUT, 24511); sweep();                  // crossed +1σ
    eq("+1σ claimed → stop trails to VWAP", p.sl, 24500);

    setQ("NFO:NIFTY18AUG24500CE", 171.0, { atp: 0, vol: 0 });
    setQ(FUT, 24521); sweep();                  // touched +2σ — the opposite band
    ok("opposite band exits the trade", !st.pos, JSON.stringify(st.pos));
    ok("no option position left behind", !(PD.state.positions["NFO:NIFTY18AUG24500CE:NRML"] || {}).qty);
    const exit = PD.A.cfg().log.filter((e) => e.kind === "exit").pop();
    ok("exit reason: poori rotation captured", /poori rotation/.test(exit.msg), exit.msg);
    ok("exit log carries the option P&L", exit.pnl > 1000, String(exit.pnl));
  }

  console.log("\ntrail stop actually protects");
  {
    const st = PD.A.st("NIFTY");
    st.lastEntry = 0;
    setQ(FUT, 24478);
    setQ("NFO:NIFTY18AUG24500CE", 150, { atp: 0, vol: 0 });
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    ok("second trade of the day opens", !!st.pos && st.trades === 2, JSON.stringify({ t: st.trades }));

    setQ(FUT, 24505); sweep();                  // be armed + vwap rung claimed
    setQ("NFO:NIFTY18AUG24500CE", 141, { atp: 0, vol: 0 });
    setQ(FUT, 24488); sweep();                  // falls back through the trail
    ok("trail stop closes the trade", !st.pos);
    const exit = PD.A.cfg().log.filter((e) => e.kind === "exit").pop();
    ok("reason says profit lock, not band break", /profit lock/.test(exit.why || exit.msg), exit.msg);
  }

  console.log("\nsell zone mirrors (PE side)");
  {
    const st = PD.A.st("NIFTY");
    st.lastEntry = 0;
    setQ(FUT, 24522);                           // +2.2σ
    setQ("NFO:NIFTY18AUG24500PE", 148, { atp: 0, vol: 0 });
    await PD.A.onZoneAlert({ key: FUT, zone: "sell", z: 2.2 });
    ok("sell zone buys the ATM PE", st.pos && st.pos.sym === "NIFTY18AUG24500PE", JSON.stringify(st.pos && st.pos.sym));
    eq("stop above +3σ for the short thesis", st.pos.sl, 24532.5);
    setQ("NFO:NIFTY18AUG24500PE", 168, { atp: 0, vol: 0 });
    setQ(FUT, 24479); sweep();                  // fell to −2.1σ — opposite band
    ok("opposite band (−2σ) exits the PE trade", !st.pos);
  }

  console.log("\nguardrails");
  {
    const cfg = PD.A.cfg();
    const st = PD.A.st("NIFTY");
    st.lastEntry = 0;

    st.trades = cfg.maxTrades;
    setQ(FUT, 24478);
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    ok("daily trade cap respected", !st.pos && cfg.log.some((e) => /auto-trades ho gaye/.test(e.msg)));
    st.trades = 0;

    /* 1.17.0 asserted a hardcoded 14:45. Since 1.18.0 the rotation cutoff is
     * settings.pocketCutoff (13:15 by default), enforced by the pocket gate,
     * which also stamps a refusal CODE. Assert the behaviour, not the old
     * constant: a fade after the configured cutoff is refused, for the time
     * reason, and the message names the cutoff the user actually set. */
    istFixed = new Date("2026-08-17T14:50:00Z");
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    const late = cfg.log.filter((e) => e.refusal === "late").pop();
    ok("no fresh rotation entries after settings.pocketCutoff",
      !st.pos && !!late && late.msg.includes(PD.state.settings.pocketCutoff),
      JSON.stringify(late || cfg.log.slice(-1)));

    // Square-off: force a position, then let the clock pass 15:15.
    istFixed = new Date("2026-08-17T11:00:00Z");
    st.lastEntry = 0;
    setQ("NFO:NIFTY18AUG24500CE", 150, { atp: 0, vol: 0 });
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    ok("position opened for the square-off test", !!st.pos);
    istFixed = new Date("2026-08-17T15:16:00Z");
    sweep();
    ok("15:15 hard square-off flattens the auto trade", !st.pos);
    ok("square-off reason logged", /square-off/.test(PD.A.cfg().log.filter((e) => e.kind === "exit").pop().msg));
    istFixed = new Date("2026-08-17T11:00:00Z");

    // Manual exit outside the auto-pilot → it accepts reality gracefully.
    st.lastEntry = 0; st.trades = 0;
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    PD.E.exit("NFO:NIFTY18AUG24500CE:NRML");
    sweep();
    ok("externally-flattened position clears auto state", !st.pos);

    // OFF master switch: no entries at all.
    cfg.on = false;
    st.lastEntry = 0;
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    ok("master OFF blocks entries", !st.pos);
    cfg.on = true;
  }

  console.log("\nreplay backtest vehicle");
  {
    const st = PD.A.st("NIFTY");
    st.lastEntry = 0; st.trades = 0;
    PD.state.watchlist = [{ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", lot_size: 75 }];
    PD.R.active = true;                          // pretend a replay is running
    setQ(FUT, 24522);
    await PD.A.onZoneAlert({ key: FUT, zone: "sell", z: 2.2 });
    ok("replay trades the FUTURE, not an option", st.pos && st.pos.sym === "NIFTY25AUGFUT", JSON.stringify(st.pos && st.pos.sym));
    const pos = PD.state.positions["NFO:NIFTY25AUGFUT:NRML"];
    ok("sell zone goes SHORT the future in replay", pos && pos.qty === -75, JSON.stringify(pos && pos.qty));
    setQ(FUT, 24479); sweep();                   // opposite band
    ok("ladder manages the future the same way", !st.pos);
    const exit = PD.A.cfg().log.filter((e) => e.kind === "exit").pop();
    ok("short-future P&L computed with the right sign", exit.pnl > 1000, String(exit.pnl));
    PD.R.active = false;
  }

  console.log("\ncoil & blast: breakout entries that RIDE");
  {
    const cfg = PD.A.cfg();
    const st = PD.A.st("NIFTY");
    st.lastEntry = 0; st.trades = 0; st.blastGuard = null;
    primeBands();                                    // vwap 24500, σ 10

    // Up-blast at +2.4σ → BUY the ATM CE, stop at the pivot (VWAP).
    setQ(FUT, 24524);
    setQ("NFO:NIFTY18AUG24500CE", 155, { atp: 0, vol: 0 });
    // day-type would scream "trending" — the blast entry must NOT be verdict-gated
    PD.B.touchVerdict = () => ({ score: -1, label: "KHATRA", tone: "bad", bits: [] });
    await PD.A.onBlast({ key: FUT, dir: 1, z: 2.4, sigma: 10 });
    ok("blast entry taken despite a trending-day verdict", !!st.pos && st.pos.mode === "blast",
      JSON.stringify(st.pos && { m: st.pos.mode }));
    ok("blast buys the CE in the breakout direction", st.pos.sym === "NIFTY18AUG24500CE");
    eq("blast stop sits at the pivot (VWAP)", st.pos.sl, 24500);
    ok("blast log says coil toota", cfg.log.some((e) => /BLAST/.test(e.msg) && /coil toota/.test(e.msg)));

    // Ride: +2σ par ROTATION exit hota — blast me nahi. Ladder trails instead.
    setQ(FUT, 24521); sweep();
    ok("no opposite-band target on a blast trade", !!st.pos, "exited at +2σ — must ride");
    setQ(FUT, 24532); sweep();                       // hi at +3.2σ → rungs 3 → trail vwap+2σ
    ok("still riding past +3σ", !!st.pos);
    eq("ladder trails one σ behind the extreme", st.pos.sl, 24520);
    setQ("NFO:NIFTY18AUG24500CE", 196, { atp: 0, vol: 0 });
    setQ(FUT, 24519); sweep();                       // falls through the trail
    ok("trail finally banks the blast ride", !st.pos);
    const exit = cfg.log.filter((e) => e.kind === "exit").pop();
    ok("exit says the ride ended with profit locked", /blast ride khatam/.test(exit.msg), exit.msg);
    ok("blast P&L healthy", exit.pnl > 2500, String(exit.pnl));

    // Fade-block: rotation sell-touch during the blast window is refused.
    st.lastEntry = 0;
    PD.B.touchVerdict = () => ({ score: 2, label: "SETUP STRONG", tone: "good", bits: [] });
    setQ(FUT, 24540);
    await PD.A.onZoneAlert({ key: FUT, zone: "sell", z: 2.2 });
    ok("band-fade against a live blast is blocked", !st.pos &&
      cfg.log.some((e) => /khilaaf band-fade nahi/.test(e.msg)), JSON.stringify(cfg.log.slice(-2)));

    // WITH the blast direction rotation is still allowed (buy-zone touch).
    st.blastGuard = { dir: 1, until: Date.now() + 45 * 60000 };
    setQ(FUT, 24478);
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    ok("with-trend rotation still allowed during the window", !!st.pos);
    PD.E.exit(st.pos.posKey); sweep();

    // Setups toggle: blast off → no blast entries.
    cfg.setups.blast = false;
    st.lastEntry = 0; st.blastGuard = null;
    setQ(FUT, 24524);
    await PD.A.onBlast({ key: FUT, dir: 1, z: 2.4, sigma: 10 });
    ok("blast setup can be switched off", !st.pos);
    cfg.setups.blast = true;

    // Setups toggle: rotation off → zone touches ignored.
    cfg.setups.rotation = false;
    setQ(FUT, 24478);
    await PD.A.onZoneAlert({ key: FUT, zone: "buy", z: -2.2 });
    ok("rotation setup can be switched off", !st.pos);
    cfg.setups.rotation = true;
  }

  console.log("\nstate plumbing");
  {
    const fresh = PD.blankState();
    ok("blankState carries auto defaults (off, 3 indices, cap 4)",
      fresh.auto && fresh.auto.on === false && fresh.auto.idx.SENSEX === true && fresh.auto.maxTrades === 4,
      JSON.stringify(fresh.auto));
    ok("blankState carries both setups on", fresh.auto.setups.rotation === true && fresh.auto.setups.blast === true);
    // Old saved states (pre-blast) get setups patched in by cfg().
    PD.state.auto = { on: true, idx: { NIFTY: true }, maxTrades: 4, log: [] };
    ok("pre-1.16 saved state migrated with setups", PD.A.cfg().setups.rotation === true);
  }

  console.log(`\n${pass} passed, ${fail} failed\n`);
  process.exit(fail ? 1 : 0);
})();
