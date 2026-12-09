/* Phase-1 checks: the tape reducer turns /api/data into what the chart
 * paints — IST stamps, zone state, arms and entries. Run: node tests/tape.js */
const fs = require("fs"), path = require("path"), vm = require("vm"), assert = require("assert");
global.chrome = { storage: { local: { set: () => {} } },
                  runtime: { id: "test", sendMessage: () => {} } };
const load = (f) =>
  vm.runInThisContext(fs.readFileSync(path.join(__dirname, "..", "src", f), "utf8"), { filename: f });
load("core.js");
load("tape.js");

// 09:15 IST on 2026-08-14 is 03:45 UTC.
assert.strictEqual(PD.T.istMs("2026-08-14", "09:15"), Date.UTC(2026, 7, 14, 3, 45));
assert.strictEqual(PD.T.istMs(null, "09:15"), 0);

const payload = {
  built_at: 1755150000,
  live_error: null,
  days: [{
    day: "2026-08-14",
    bars: [
      { t: "13:42", fut: { c: 24361.0 } },
      { t: "13:45", fut: { c: 24377.5 } },
    ],
    zone_state: [
      { i: 0, t: "13:42", state: "ARMED", ref_high: 24371.2, level: 24358.0,
        stop: 24338.0, candles_left: 8,
        arm: { rearm: false, band: "d2", extreme: 24356.4, first_i: 0, first_t: "13:42" },
        entry: null },
      { i: 1, t: "13:45", state: "TRIGGERED", ref_high: null, level: 24358.0,
        stop: 24338.0, candles_left: null, arm: null,
        entry: { i: 1, t: "13:45", side: "BUY", band: "d2", stop: 24338.0 } },
    ],
    zone_state_sell: [
      { i: 0, t: "13:42", state: "WAITING", ref_low: null, level: null,
        stop: null, candles_left: null, arm: null, entry: null },
      { i: 1, t: "13:45", state: "WAITING", ref_low: null, level: null,
        stop: null, candles_left: null, arm: null, entry: null },
    ],
  }],
};

const tape = PD.T.reduce("NIFTY", payload, { broker: "upstox" });
assert.strictEqual(tape.src, "tape");
assert.strictEqual(tape.broker, "upstox");
assert.strictEqual(tape.day, "2026-08-14");
assert.strictEqual(tape.last_bar_ts, PD.T.istMs("2026-08-14", "13:45"));
assert.strictEqual(tape.zone.state, "TRIGGERED");
assert.strictEqual(tape.zone.arms.length, 1);
assert.strictEqual(tape.zone.arms[0].band, "d2");
assert.strictEqual(tape.zone.arms[0].ts, PD.T.istMs("2026-08-14", "13:42"));
assert.strictEqual(tape.zone.entries.length, 1);
// The entry line draws at the trigger bar's CLOSE, taken from the bars list.
assert.strictEqual(tape.zone.entries[0].px, 24377.5);
assert.strictEqual(tape.zone.entries[0].stop, 24338.0);
assert.strictEqual(tape.zone_sell.state, "WAITING");
assert.strictEqual(tape.zone_sell.arms.length, 0);

// An empty weekend payload reduces without inventing a zone.
const empty = PD.T.reduce("NIFTY", { built_at: 1, live_error: "no bars yet", days: [] }, null);
assert.strictEqual(empty.zone, null);
assert.strictEqual(empty.live_error, "no bars yet");
assert.strictEqual(empty.last_bar_ts, 0);

console.log("phase1: 17 assertions passed");

/* Phase-2 additions: the WHY reducer and the two mechanics marks. */
const chain = { ok: true, built_at: 1755150000, metrics: {
  squeeze: { score: 0.62, side: "UP", unwound_net: -180000, rebuilt: 40000,
             verdict: "CE writers 24500-24600 underwater ... squeeze fuel ABOVE" },
  gex_regime: "OUT-OF-ZONE", mp_dist: -35, max_pain: 24450, pcr_oi: 1.12,
} };
const barsQ = [
  { t: "13:39", fut: { c: 1, oi_slope: 500, prem_d: -2 } },
  { t: "13:42", fut: { c: 1, oi_slope: -800, prem_d: 3 } },
  { t: "13:45", fut: { c: 1, oi_slope: -600, prem_d: 1 } },
];
const why = PD.T.reduceWhy(chain, barsQ, "2026-08-14");
assert.strictEqual(why.squeeze.score, 0.62);
assert.ok(why.squeeze.verdict.indexOf("underwater") > 0);
assert.strictEqual(why.gex_regime, "OUT-OF-ZONE");
assert.strictEqual(why.quad.label, "short covering");
assert.strictEqual(why.quad.ticks.length, 2); // short buildup -> short covering
assert.strictEqual(why.quad.since, PD.T.istMs("2026-08-14", "13:42"));
// No chain -> no squeeze chip data, quadrant still reads.
const whyNone = PD.T.reduceWhy(null, barsQ, "2026-08-14");
assert.strictEqual(whyNone.squeeze, null);
assert.strictEqual(whyNone.quad.label, "short covering");

const marks = PD.T.reduceMarks([
  { t: "13:30", kind: "ABSORPTION", msg: "FUT vol rank 0.97 but range rank 0.41" },
  { t: "13:33", kind: "TRAP", msg: "scored noise, must not pass" },
  { t: "13:48", kind: "OI-PEAK-LAG", msg: "CE book peaked 9m AFTER the low", data: { side: "DN" } },
], "2026-08-14");
assert.strictEqual(marks.length, 2);
assert.strictEqual(marks[0].kind, "ABSORPTION");
assert.strictEqual(marks[1].side, "DN");

console.log("phase2: 11 assertions passed");
/* Phase-3 additions: zone segs, per-leg quadrants, strike rows. */
const t3 = PD.T.reduce("NIFTY", {
  built_at: 1, days: [{ day: "2026-08-14",
    bars: [
      { t: "13:42", fut: { c: 1, oi_slope: 1, prem_d: 1 },
        ce: { c: 1, oi_slope: -5, prem_d: 2 }, pe: { c: 1, oi_slope: 4, prem_d: 1 } },
      { t: "13:45", fut: { c: 2, oi_slope: 1, prem_d: 1 },
        ce: { c: 1, oi_slope: -5, prem_d: 2 }, pe: { c: 1, oi_slope: 4, prem_d: 1 } },
    ],
    zone_state: [
      { i: 0, t: "13:42", state: "WAITING", arm: null, entry: null },
      { i: 1, t: "13:45", state: "ARMED", ref_high: 2, arm: { rearm: false, band: "d2" }, entry: null },
    ],
    zone_state_sell: [] }],
}, null, { ok: true, built_at: 1, strikes: [
  { k: 24500, ce: { oi: 4200000 }, pe: { oi: 6100000 }, ce_pk: 4800000, pe_pk: 6100000 },
] });
assert.deepStrictEqual(t3.zone.segs.map(s => s.state), ["WAITING", "ARMED"]);
assert.strictEqual(t3.quad_ce.label, "short covering");
assert.strictEqual(t3.quad_pe.label, "long buildup");
assert.strictEqual(t3.strikes.length, 1);
assert.strictEqual(t3.strikes[0].ce_oi, 4200000);
assert.strictEqual(t3.strikes[0].pe_pk, 6100000);

console.log("phase3: 6 assertions passed");
/* ---- phase4: the day label (the 2026-08-24 live-data defect) --------------
 * The live server stamps "Aug 24 LIVE", not an ISO date. Before this was
 * fixed every reduced ts was 0 and the whole layer painted at 1970 -- off
 * chart, no error, just blank. */
{
  const iso = PD.T.dayIso("2026-08-14", 0);
  assert.deepStrictEqual(iso, { iso: "2026-08-14", src: "payload" });

  // 2026-08-24 06:26:07 UTC = 11:56 IST the same day
  const live = PD.T.dayIso("Aug 24 LIVE", 1787555167);
  assert.strictEqual(live.iso, "2026-08-24");
  assert.strictEqual(live.src, "built_at");

  // 18:30 UTC on the 23rd is already the 24th in IST -- the date must follow
  // IST, not UTC, or the whole evening lands on the wrong day.
  assert.strictEqual(PD.T.dayIso("x", Date.UTC(2026, 7, 23, 18, 40) / 1000).iso,
                     "2026-08-24");

  // No label AND no stamp: no date, stated. Never a plausible today.
  assert.deepStrictEqual(PD.T.dayIso(null, 0), { iso: null, src: "none" });

  // end to end: a live-labelled payload must still time-anchor its bars
  const t4 = PD.T.reduce("NIFTY", {
    built_at: 1787555167,
    days: [{ day: "Aug 24 LIVE", bars: [{ t: "09:15", fut: { c: 100 } }],
             zone_state: [{ t: "09:15", state: "ARMED", ref_high: 24205,
                            arm: { band: "d2", rearm: false } }] }],
  }, null, null, null);
  assert.strictEqual(t4.day, "Aug 24 LIVE");   // label preserved for display
  assert.strictEqual(t4.day_iso, "2026-08-24");
  assert.strictEqual(t4.day_src, "built_at");
  assert.strictEqual(t4.last_bar_ts, PD.T.istMs("2026-08-24", "09:15"));
  assert.ok(t4.last_bar_ts > 0, "a live day must produce a real bar stamp");
  assert.strictEqual(t4.zone.arms[0].ts, PD.T.istMs("2026-08-24", "09:15"));
}
console.log("phase4: 10 assertions passed");

// phase5 (1.22.6): §1d's fade gate joins onto the ZONE machine's own marks by
// kind|side|bar; an illegal arm/entry keeps its mark and carries the reason;
// a mark with no stamped row draws as before (gate null).
{
  const sig = { rows: [
    { rule: "zone", kind: "arm", side: "BUY", t: "13:42", day: "2026-08-14", gate: { legal: false, why: "PE 24350 stopped building at 13:30" } },
    { rule: "zone", side: "BUY", t: "13:45", day: "2026-08-14", gate: { legal: true, why: "PE 24350 still building" } },
    // an OLDER day at the same bar AFTER today's (the server sends newest first; last write would win)
    // -- sent by a server that ignores ?day= -- must never join
    { rule: "zone", kind: "arm", side: "BUY", t: "13:42", day: "2026-08-13", gate: { legal: true, why: "old day" } },
    { rule: "5c", kind: "arm", side: "BUY", t: "13:42", gate: { legal: true } },   // another population: never joined
  ] };
  const t5 = PD.T.reduce("NIFTY", payload, null, null, null, null, null, sig);
  assert.strictEqual(t5.zone.arms[0].gate.legal, false);
  assert.ok(/stopped building/.test(t5.zone.arms[0].gate.why));
  assert.strictEqual(t5.zone.entries[0].gate.legal, true);
  const t6 = PD.T.reduce("NIFTY", payload, null, null, null, null, null, null);
  assert.strictEqual(t6.zone.arms[0].gate, null);
  assert.strictEqual(t6.zone.entries[0].gate, null);
}
console.log("phase5: 5 assertions passed");

process.exit(0);
