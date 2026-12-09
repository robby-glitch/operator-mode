/* TIME PROBE — every clock/countdown the panel shows, at a pinned IST time.
 *
 * Written because the user reported "time left is also wrong" on 1.20.1 and I
 * am not going to answer that from reading code. This mounts the REAL panel in
 * jsdom with Date.now() pinned, then prints what the panel actually displays
 * next to what the value should be, computed independently.
 *
 * Run:  node tools/time-probe.js [HH:MM]      (default 09:18, her clock)
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { JSDOM } = require("jsdom");

const ROOT = path.join(__dirname, "..");
const FILES = ["core", "charges", "quotes", "engine", "bands", "flow", "chain",
  "replay", "hold", "auto", "diag", "panel-css", "stats", "strategy", "ui"];

const want = process.argv[2] || "09:18";
const [wh, wm] = want.split(":").map(Number);

// A Monday. Pin Date.now() so every clock in the product is deterministic.
const DAY = "2026-08-17";
const pinned = Date.parse(`${DAY}T${String(wh).padStart(2, "0")}:${String(wm).padStart(2, "0")}:00+05:30`);

(async () => {
  const dom = new JSDOM("<!doctype html><html><body></body></html>", {
    url: "https://kite.zerodha.com/dashboard", pretendToBeVisual: true,
  });
  const { window } = dom;
  const store = {};
  window.chrome = {
    storage: {
      local: {
        get: async (k) => (k == null ? { ...store } : (Array.isArray(k) ? k : [k])
          .reduce((o, key) => (key in store ? ((o[key] = store[key]), o) : o), {})),
        set: async (o) => Object.assign(store, JSON.parse(JSON.stringify(o))),
        remove: async () => {}, getBytesInUse: async () => 1024,
      },
      onChanged: { addListener() {}, removeListener() {} },
    },
    runtime: {
      id: "pdtestextensionid0000000000000",
      getManifest: () => JSON.parse(fs.readFileSync(path.join(ROOT, "manifest.json"), "utf8")),
    },
  };
  window.fetch = async () => ({ ok: false, status: 400, text: async () => "" });
  window.console = { log() {}, warn() {}, error() {} };
  if (!window.ResizeObserver) window.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };

  // THE PIN. Everything in src builds its clock from Date.now() (HANDOVER §10.3),
  // so this is the only lever needed.
  window.Date.now = () => pinned;
  setTimeout(() => { console.error("PROBE HUNG"); process.exit(2); }, 20000).unref?.();

  const ctx = vm.createContext(window);
  for (const f of FILES) {
    vm.runInContext(fs.readFileSync(path.join(ROOT, "src", f + ".js"), "utf8"), ctx, { filename: f + ".js" });
  }
  const PD = window.PD;
  PD.state = PD.blankState();
  PD.getCharges();
  await PD.UI.mount();

  // Her setup: an index future on the watchlist so the strip has a subject.
  PD.state.watchlist = [{ exchange: "NFO", tradingsymbol: "NIFTY26AUGFUT", lot_size: 75,
                          instrument_type: "FUT", name: "NIFTY" }];
  PD.UI.renderState();

  const sr = PD.UI.sr;
  const strip = sr.querySelector("#pd-state");
  const cells = Array.from(strip.querySelectorAll(".cell")).map((c) => {
    const bits = Array.from(c.querySelectorAll(".k, .v")).map((x) => x.textContent.trim());
    return bits.join(" | ");
  });

  const s = PD.state.settings;
  const mins = wh * 60 + wm;
  const cutoff = PD.minutesOf(s.pocketCutoff, 795);
  const expLeft = cutoff - mins;
  const expRunway = expLeft > 0
    ? `${Math.floor(expLeft / 60)}h ${String(expLeft % 60).padStart(2, "0")}m` : "closed";
  const closeLeft = 930 - mins;   // 15:30 IST

  console.log(`\n=== PaperDesk ${PD.VERSION} — clocks at ${want} IST on ${DAY} (Monday) ===\n`);
  console.log("PD.istClock()            ", PD.istClock(), "   want", want);
  console.log("PD.istMinutes()          ", PD.istMinutes(), "   want", mins);
  console.log("PD.istDay()              ", PD.istDay(), "   want", DAY);
  console.log("PD.hhmm(new Date())      ", PD.hhmm(new window.Date(pinned)), "  (host-local — not IST unless TZ=IST)");
  console.log("engine: market open?     ", PD.E.marketOpen ? PD.E.marketOpen() : "n/a", "   want true (09:15–15:30)");
  console.log("");
  console.log("settings.pocketCutoff    ", s.pocketCutoff, `(= ${cutoff} min)`);
  console.log("settings.blastCutoff     ", s.blastCutoff);
  console.log("settings.squareOffTime   ", s.squareOffTime);
  console.log("");
  console.log("STRIP CELLS as rendered:");
  cells.forEach((c, i) => console.log("  " + i + ".  " + c));
  console.log("");
  console.log("rotation cutoff runway   ", expRunway, "  <- this is what the 'left' cell shows");
  console.log("time to 15:30 close      ", `${Math.floor(closeLeft / 60)}h ${String(closeLeft % 60).padStart(2, "0")}m`,
              "  <- NOT shown anywhere");
  console.log("");
  process.exit(0);
})();
