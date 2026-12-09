/* Study probe test: drive probeStudies() against a mock ChartIQ engine shaped
 * like her chart — a VWAP band study with a 0.5/1.5/2.5/3.5 ladder — and check
 * the probe surfaces the field names and makes the multipliers legible. */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.join(__dirname, "..");
let pass = 0; const fails = [];
const ok = (c, n) => (c ? pass++ : fails.push(n));

// Reproduce her FUT ladder: midline 24459.58, spacing 33.6, first step 16.8.
const MID = 24459.58, STEP = 33.6;
// Kite injects invisible Unicode into study column names — from her own Chart
// Collector research. The mock reproduces it so the probe is tested against the
// real shape, not a tidy one.
const ZW = "\u200b";
const bar = {
  DT: new Date("2026-08-14T08:36:00Z"), Open: 24488.7, High: 24488.7,
  Low: 24472, Close: 24472, Volume: 4100, oi: 12800000,
  ["Pivots" + ZW + " P"]: 24455.2,
  "VWAP (y,y,y) VWAP": MID,
  ["VWAP (y,y,y)" + ZW + " Upper1"]: MID + STEP * 0.5,
  "VWAP (y,y,y) Upper2": MID + STEP * 1.5,
  "VWAP (y,y,y) Upper3": MID + STEP * 2.5,
  "VWAP (y,y,y) Lower1": MID - STEP * 0.5,
  "VWAP (y,y,y) Lower2": MID - STEP * 1.5,
  "VWAP (y,y,y) Lower3": MID - STEP * 2.5,
  "VWAP (y,y,y) Lower4": MID - STEP * 3.5,
  cache: 1, tick: 5,
};

const stx = {
  setPeriodicity() {}, setRange() {},        // duck-typing target for isEngine()
  chart: {
    symbol: "NIFTY AUG FUT",
    dataSet: [{ DT: new Date("2026-08-14T08:30:00Z"), Close: 1 }, bar,
               { DT: new Date("2026-08-14T08:39:00Z"), Volume: 10 },
               { DT: new Date("2026-08-14T08:42:00Z"), Volume: 12 }],
    container: null,
    context: null,
    panel: null,
  },
  layout: {
    period: 3, interval: 1, timeUnit: "minute",
    studies: {
      "VWAP (y,y,y)": {
        type: "vwap", name: "VWAP (y,y,y)", panel: "chart",
        inputs: { Period: "y", "Standard Deviations": 1, Multiplier: 0.5 },
        outputs: { VWAP: "#FF0000", Upper1: "#00FF00" },
        outputMap: {
          "VWAP (y,y,y) VWAP": "VWAP",
          "VWAP (y,y,y) Upper1": "Upper1",
          "VWAP (y,y,y) Lower1": "Lower1",
        },
      },
    },
  },
  append() {}, pixelFromPrice: () => 0, pixelFromDate: () => 0,
};

// Load chart-draw in a sandbox and reach the probe through the test seam.
const win = {
  console: { log() {}, warn() {}, error() {} },
  setInterval: () => 0, clearInterval() {}, setTimeout, clearTimeout,
  addEventListener() {}, postMessage() {},
  location: { pathname: "/chart", origin: "https://kite.zerodha.com" },
  document: { querySelectorAll: () => [], getElementById: () => null, hidden: false },
  Date, Math, JSON, Object, Array, String, Number, isFinite, Set,
  getComputedStyle: () => ({ backgroundColor: "rgb(255,255,255)" }),
  stxx: stx,
};
win.window = win; win.globalThis = win;
const ctx = vm.createContext(win);
vm.runInContext(fs.readFileSync(path.join(ROOT, "src", "chart-draw.js"), "utf8"), ctx, { filename: "chart-draw.js" });

const res = win.__pdChartTest.studies();

ok(res && res.ok, "probe returns a result");
ok(res.symbol === "NIFTY AUG FUT", "probe reports the chart symbol");
ok(res.periodicity && res.periodicity.period === 3, "probe reports periodicity");
ok(res.studies.length === 1, "probe finds the applied study");
ok(res.studies[0].inputs && res.studies[0].inputs.Multiplier === 0.5,
   "probe reports study INPUTS (this is where the multipliers live)");
ok(!!res.studies[0].outputMap, "probe reports the outputMap (field -> output)");

ok(res.numericFields.length > 0, "probe skips the OHLC-less after-hours tail and finds a real bar");
const zw = res.numericFields.find((f) => f.hidden);
ok(!!zw, "zero-width characters in a study key are detected");
ok(zw && zw.field !== zw.label, "raw key and cleaned label are both kept");
ok(zw && /\\u200b/.test(zw.escaped), "invisible chars rendered visible in the report");
ok(res.zeroWidthSeen === true, "probe flags that zero-width keys are present");
ok(res.numericFields.some((f) => /Pivots/.test(f.label)), "Pivot Points study fields captured too");
ok((res.otherFields || []).some((f) => f.label === "oi"), "open interest kept, listed off the price scale");
ok(!res.numericFields.some((f) => f.label === "oi"), "oi does not pollute the price ladder");

const names = res.numericFields.map((f) => f.label);
ok(names.some((n) => /Upper1/.test(n)), "band fields present in the numeric dump");
// The raw key is what code must index by — prove a lookup with it works and the
// cleaned one does NOT, which is the whole reason both are reported.
ok(bar[zw.field] !== undefined, "lookup with the RAW key works");
ok(bar[zw.label] === undefined, "lookup with the CLEANED key silently fails (this is the trap)");
ok(!names.includes("Close") && !names.includes("cache"),
   "OHLC and internal keys excluded from the field dump");

// Values must come back sorted high -> low so the ladder reads off directly.
const vwapVals = res.numericFields.filter((f) => /VWAP/.test(f.label)).map((f) => f.value);
const vals = res.numericFields.map((f) => f.value);
ok(vals.every((v, i) => i === 0 || vals[i - 1] >= v), "fields sorted by value");

// And the gaps must expose the multiplier pattern: even 33.6 steps, with the
// two innermost bands 16.8 either side of the midline.
const gaps = [];
for (let i = 1; i < vwapVals.length; i++) gaps.push(+(vwapVals[i - 1] - vwapVals[i]).toFixed(2));
const outer = gaps.filter((g) => Math.abs(g - 33.6) < 0.05).length;
ok(outer >= 5, `even 33.6 ladder visible in the gaps (${gaps.join(", ")})`);
ok(gaps.filter((g) => Math.abs(g - 16.8) < 0.05).length === 2,
   "the two half-steps around the midline are visible (=> 0.5/1.5/2.5 not 1/2/3)");

// Engine discovery must find it on a cq-* web component with no globals at all,
// which is the actual Kite shape (no window.stxx, no CIQ).
{
  const el = { stx: stx };
  const win3 = Object.assign({}, win, {
    stxx: null, stx: null, CIQ: null,
    document: {
      querySelector: () => null,
      querySelectorAll: (sel) => (sel === "cq-context" ? [el] : []),
      getElementById: () => null, hidden: false,
    },
  });
  win3.window = win3;
  const ctx3 = vm.createContext(win3);
  vm.runInContext("window.__pd_chartdraw_v = 0;", ctx3);
  vm.runInContext(fs.readFileSync(path.join(ROOT, "src", "chart-draw.js"), "utf8"), ctx3, { filename: "chart-draw.js" });
  const st = win3.__pdChartTest.status();
  ok(st.engineFound === true, "engine found via cq-context element.stx (no globals present)");
  ok(/cq-context/.test(st.foundVia || ""), "beacon records which path won: " + st.foundVia);
}

// A frame with no engine must say so rather than pretending.
const win2 = Object.assign({}, win, { stxx: null });
win2.window = win2;
const ctx2 = vm.createContext(win2);
vm.runInContext("window.__pd_chartdraw_v = 0;", ctx2);
vm.runInContext(fs.readFileSync(path.join(ROOT, "src", "chart-draw.js"), "utf8"), ctx2, { filename: "chart-draw.js" });
const r2 = win2.__pdChartTest.studies();
ok(r2 && r2.ok === false, "a frame with no engine reports failure honestly");

// The probe must not mutate the chart.
ok(stx.layout.studies["VWAP (y,y,y)"].inputs.Multiplier === 0.5, "study inputs untouched");
ok(stx.chart.dataSet.length === 4, "dataSet untouched");

/* ---------- chart LAYER SWITCHES (1.20.4) ----------
 * Her words: "bemtlb upar neeche space le rahe, line kheench rahe hain — CVD
 * wali line bhi neeche". Every overlay layer now has a switch. This drives the
 * real draw hook against a recording canvas and checks that OFF means nothing
 * is painted — not merely that a flag was stored somewhere.
 *
 * It also pins the answer to the question she asked alongside it: PaperDesk
 * must NEVER draw a VWAP or a band line. Those are her own study. */
{
  const mkCtx = () => {
    const calls = [];
    const rec = (n) => (...a) => calls.push([n, ...a]);
    return {
      calls,
      save: rec("save"), restore: rec("restore"), beginPath: rec("beginPath"),
      moveTo: rec("moveTo"), lineTo: rec("lineTo"), stroke: rec("stroke"),
      setLineDash: rec("setLineDash"), fillRect: rec("fillRect"), fillText: rec("fillText"),
      arc: rec("arc"), fill: rec("fill"), closePath: rec("closePath"),
      strokeRect: rec("strokeRect"), rect: rec("rect"), clip: rec("clip"),
      measureText: () => ({ width: 60 }),
      set strokeStyle(v) {}, set fillStyle(v) {}, set globalAlpha(v) {},
      set lineWidth(v) {}, set font(v) {}, set textBaseline(v) {}, set textAlign(v) {},
    };
  };

  const w = {
    setTimeout, clearTimeout, setInterval: () => 0, clearInterval: () => {},
    console: { log() {}, warn() {} }, JSON, Array, Object, Math, Date,
    isFinite, String, Number, location: { origin: "https://kite.zerodha.com" },
    addEventListener() {}, document: { querySelector: () => null, querySelectorAll: () => [], hidden: false },
  };
  w.window = w;
  const c = vm.createContext(w);
  vm.runInContext("window.__pd_chartdraw_v = 0;", c);
  vm.runInContext(fs.readFileSync(path.join(ROOT, "src", "chart-draw.js"), "utf8"), c, { filename: "chart-draw.js" });
  const T = w.__pdChartTest;

  const SYM = "NIFTY25AUGFUT";
  const paint = (layers) => {
    const cx = mkCtx();
    w.stxx = {
      chart: { symbol: SYM, panel: { top: 0, bottom: 400, left: 60, right: 700 },
               context: cx, width: 760 },
      pixelFromPrice: (p) => 400 - (p - 24000) * 0.4,
      pixelFromDate: () => 300,
      append: () => {}, draw: () => {},
    };
    T.setLayers(layers);
    T.setLevels([{ symbol: SYM, price: 24450, kind: "long", text: "PAPER +75 @ 24450" }]);
    T.setFlowSnap({ [SYM]: {
      cvd: 12000,
      series: Array.from({ length: 30 }, (_, i) => ({ m: 29500000 + i, c: i * 100 })),
      profile: Array.from({ length: 12 }, (_, i) => ({ p: 24400 + i * 10, v: 100 + i })),
      poc: 24450, val: 24420, vah: 24490,
    } });
    T.draw();
    return cx.calls;
  };
  const texts = (calls) => calls.filter((x) => x[0] === "fillText").map((x) => String(x[1])).join(" | ");

  // everything on (the shipped default) — the control for every case below
  const all = paint({});
  ok(/CVD/.test(texts(all)), "canary: with layers unset (= all on) the CVD ribbon paints");
  ok(/POC/.test(texts(all)), "canary: POC paints");
  ok(/PAPER \+75/.test(texts(all)), "canary: the paper position line paints");

  // CVD off — the line she pointed at
  const noCvd = paint({ cvd: false });
  ok(!/CVD/.test(texts(noCvd)), "cvd:false removes the CVD ribbon completely");
  ok(/POC/.test(texts(noCvd)), "…and removes ONLY that layer");

  /* the 3σ hatch — the layer that fills from ±3σ to the panel edge, i.e. the
   * "bemtlb upar neeche space". Counted, not eyeballed: the hatch is drawn as
   * many diagonal strokes inside a clip, so it dominates the stroke count. */
  const paintBands = (layers) => {
    const cx = mkCtx();
    w.stxx = {
      chart: { symbol: SYM, panel: { top: 0, bottom: 400, left: 60, right: 700 },
               context: cx, width: 760 },
      pixelFromPrice: (p) => 400 - (p - 24450) * 2,   // 3σ (=60 pts) is on-panel
      pixelFromDate: () => 300, append: () => {}, draw: () => {},
    };
    T.setLayers(layers);
    T.setLevels([]); T.setFlowSnap({});
    T.setBandSnap({ [SYM]: { vwap: 24450, sigma: 20, lo: 2, hi: 2.4, z: -2.1,
                             gateOk: true, why: "" } });
    T.draw();
    return cx.calls;
  };
  const strokes = (calls) => calls.filter((x) => x[0] === "stroke").length;
  const fills = (calls) => calls.filter((x) => x[0] === "fillRect").length;

  const bothOn = paintBands({});
  const hatchOff = paintBands({ refuse: false });
  const pocketOff = paintBands({ pocket: false });
  const bandsOff = paintBands({ pocket: false, refuse: false });

  ok(strokes(bothOn) > 20, `canary: the hatch really is many strokes (${strokes(bothOn)})`);
  ok(strokes(hatchOff) < strokes(bothOn) / 3,
     `refuse:false removes the hatching (${strokes(bothOn)} -> ${strokes(hatchOff)} strokes)`);
  ok(fills(hatchOff) < fills(bothOn), "…and its filled area with it");
  ok(strokes(hatchOff) > 0, "…while the pocket's own dashed lines remain");
  ok(strokes(pocketOff) > 0 && fills(pocketOff) > 0,
     "pocket:false keeps the hatch (the two are independent switches)");
  ok(strokes(bandsOff) === 0 && fills(bandsOff) === 0,
     "both off = the band overlay paints nothing at all");

  // levels off
  const noLevels = paint({ levels: false });
  ok(!/PAPER/.test(texts(noLevels)), "levels:false removes the paper order lines");

  // labels off — lines stay, prose goes
  const noLabels = paint({ labels: false });
  ok(!/sabse zyada volume/.test(texts(noLabels)), "labels:false drops the long POC explanation");
  ok(noLabels.some((x) => x[0] === "moveTo"), "…but the POC line itself still draws");

  // everything off = a clean chart
  const off = paint({ pocket: false, refuse: false, profile: false, poc: false, cvd: false,
                      chain: false, hold: false, markers: false, oihud: false,
                      levels: false, labels: false });
  ok(off.filter((x) => x[0] === "fillText").length === 0, "all layers off paints NO text");
  ok(off.filter((x) => x[0] === "moveTo").length === 0, "all layers off paints NO lines");

  // AND THE PROMISE: no VWAP / band line is ever drawn by us, on any setting
  const src = fs.readFileSync(path.join(ROOT, "src", "chart-draw.js"), "utf8");
  ok(!/moveTo\([^)]*yFor\(\s*b\.vwap\s*\)/.test(src),
     "the overlay never strokes a line at the VWAP itself (that is her study's job)");
  ok(!/fillText\(\s*["`']VWAP/.test(src), "and never labels one");
}

if (fails.length) {
  console.log(`\nprobe: ${pass} passed, ${fails.length} FAILED`);
  fails.forEach((f) => console.log("   ✗ " + f));
  process.exitCode = 1;
} else {
  console.log(`probe: ${pass} passed, 0 failed`);
}

// Print the human-facing report so we can eyeball what she'll actually paste.
if (process.argv.includes("--show")) {
  const H = require("./_harness.js");
  const { PD } = H.boot({
    files: ["core","charges","quotes","engine","bands","flow","chain","replay",
            "hold","auto","diag","panel-css","stats","strategy"], quiet: true });
  // formatStudyProbe lives in ui.js (needs a DOM); inline the same formatter
  // shape here by loading ui.js under jsdom would be overkill — call it via the
  // real function if available, else print the raw structure.
  const { JSDOM } = require("jsdom");
  const dom = new JSDOM("<!doctype html><body>", { url: "https://kite.zerodha.com/" });
  console.log("\n" + require("./_fmt.js")(PD, res));
}
