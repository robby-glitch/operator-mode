/* PaperDesk — UI suite (jsdom).
 *
 * Mounts the REAL panel from the real src files into a real DOM and drives it.
 * This is the layer that catches "renders blank", "listener never bound" and
 * "innerHTML nuked the control the user was holding" — none of which the vm
 * suite can see.
 *
 * Run:  node tests/ui.js
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { JSDOM } = require("jsdom");

const ROOT = path.join(__dirname, "..");
const FILES = ["core", "charges", "quotes", "engine", "bands", "flow", "chain",
  "replay", "hold", "auto", "diag", "panel-css", "stats", "strategy", "ui"];

let pass = 0;
const fails = [];
const ok = (c, n) => (c ? pass++ : fails.push(n));
const eq = (a, b, n) =>
  JSON.stringify(a) === JSON.stringify(b) ? pass++ : fails.push(`${n} (got ${JSON.stringify(a)}, want ${JSON.stringify(b)})`);

async function mount() {
  const dom = new JSDOM(`<!doctype html><html><body></body></html>`, {
    url: "https://kite.zerodha.com/dashboard",
    pretendToBeVisual: true,
  });
  const { window } = dom;
  const store = {};
  window.chrome = {
    storage: {
      local: {
        get: async (k) => {
          if (k == null) return { ...store };
          const keys = Array.isArray(k) ? k : [k];
          const out = {};
          for (const key of keys) if (key in store) out[key] = store[key];
          return out;
        },
        set: async (o) => Object.assign(store, JSON.parse(JSON.stringify(o))),
        remove: async () => {},
        getBytesInUse: async () => 1024,
      },
      onChanged: { addListener() {}, removeListener() {} },
    },
    /* runtime.id: without it PD.alive() is false and the whole suite runs as an
     * ORPHANED tab (see regress §34) — nothing persists and the dead-context
     * banner paints over every assertion. */
    runtime: {
      id: "pdtestextensionid0000000000000",
      getManifest: () => JSON.parse(fs.readFileSync(path.join(ROOT, "manifest.json"), "utf8")),
    },
  };
  window.fetch = async () => ({ ok: false, status: 400, text: async () => "" });
  window.console = { log() {}, warn() {}, error() {} };
  // jsdom gaps, not product bugs — these exist in every Chrome the extension
  // runs in. Stubbed so the REAL ui.js can be loaded unmodified.
  if (!window.ResizeObserver) {
    window.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
  }
  if (!window.navigator.clipboard) {
    Object.defineProperty(window.navigator, "clipboard", {
      value: { writeText: async () => {} }, configurable: true,
    });
  }

  const ctx = vm.createContext(window);
  for (const f of FILES) {
    vm.runInContext(fs.readFileSync(path.join(ROOT, "src", f + ".js"), "utf8"), ctx, { filename: f + ".js" });
  }
  const PD = window.PD;
  PD.state = PD.blankState();
  PD.getCharges();
  await PD.UI.mount();
  return { window, PD, dom };
}

(async () => {
  const { window, PD } = await mount();
  const U = PD.UI;
  const $ = (s) => U.sr.querySelector(s);

  /* ---- mounts at all ---- */
  ok(!!U.host && U.host.isConnected, "panel host attached to the page");
  ok(!!U.sr.querySelector(".pd-root"), "panel root rendered inside the shadow root");
  eq(U.sr.querySelectorAll(".pd-tab").length, 9, "9 tabs present");

  /* ---- the state bar exists and leads ---- */
  const state = $("#pd-state");
  ok(!!state, "state bar rendered");
  const head = $(".pd-head");
  ok(state && head && head.compareDocumentPosition(state) & 4,
     "state bar sits directly under the header, above the tabs");
  ok(/NO INSTRUMENT|WAITING|σ|NO SETUP/.test(state.textContent),
     "state bar says something meaningful with an empty account");

  /* ---- money is hidden by default ---- */
  ok($("#pd-eq").textContent.includes("••"), "P&L hidden by default");
  U.toggleMoney();
  ok(!$("#pd-eq").textContent.includes("••"), "clicking equity reveals the money");
  U.toggleMoney();
  ok($("#pd-eq").textContent.includes("••"), "and hides it again");

  /* ---- version is not hardcoded ---- */
  ok($("#pd-ver").textContent.includes(PD.VERSION), "footer shows PD.VERSION");

  /* ---- health chip ---- */
  U.renderHealth();
  const chip = $("#pd-health");
  ok(!!chip && chip.textContent.trim().length > 0, "health chip renders a verdict");
  ok(/problem|warning|all ok/.test(chip.textContent), "health chip states problems, warnings or ok");

  /* ---- diagnostics pane opens and lists checks with fixes ---- */
  await U.openDiag();
  ok($("#pd-modal").classList.contains("open"), "self-check modal opens");
  const checks = U.sr.querySelectorAll(".pd-check");
  ok(checks.length >= 6, "self-check lists its checks");
  ok(Array.from(checks).some((c) => c.querySelector(".f")), "at least one check offers a fix");
  U.closePad();
  ok(!$("#pd-modal").classList.contains("open"), "self-check modal closes");

  /* ---- tab switching ---- */
  U.setTab("auto");
  ok($('[data-pane="auto"]').classList.contains("active"), "auto tab activates");
  ok($("#pd-auto").innerHTML.length > 100, "auto tab renders content (PD.A present)");
  U.setTab("watch");

  /* ---- the uppercase leak is gone from the markup side ---- */
  const readsHead = Array.from(U.sr.querySelectorAll(".pd-sec > h4"))
    .find((h) => /market reads/i.test(h.textContent));
  ok(!!readsHead && !!readsHead.querySelector(".pd-sub"),
     "reads subtitle is a .pd-sub inside the heading (CSS un-uppercases it)");

  /* ---- repaint coalescing at the UI level ---- */
  let painted = 0;
  const realPaint = U.paintPanel;
  U.paintPanel = () => { painted++; };
  for (let i = 0; i < 20; i++) PD.emit("quotes", {});
  eq(painted, 0, "20 tick batches paint nothing synchronously");
  PD.flushPaint();
  eq(painted, 1, "20 tick batches coalesce into ONE paint");
  U.paintPanel = realPaint;

  /* ---- the chain <select> is not destroyed while in use ---- */
  PD.Q.cache["NFO:NIFTY25AUGFUT"] = { ltp: 24500, atp: 24500, vol: 1000, ts: Date.now() };
  U.setTab("chain");
  const chainEl = $("#pd-chain");
  chainEl.innerHTML = '<select id="pd-ch-exp"><option>28AUG</option></select>';
  const sel = $("#pd-ch-exp");
  sel.focus();
  U._chainPaint = 0;                       // allow a repaint attempt
  U.renderChain();                         // live repaint, user is in the control
  ok(U.sr.querySelector("#pd-ch-exp") === sel,
     "a live repaint does not destroy the focused expiry <select>");
  U.setTab("watch");

  /* ---- toasts and reads ---- */
  /* pushRead gates on market hours (1.22.4, the 06:40 OI-noise fix). Pin the
   * clock to 10:00 IST so this suite passes at any wall-clock hour — via
   * Date.now, the same lever the runway tests' setTime uses, so those tests
   * can still move the clock after this. */
  { const t = Date.UTC(2026, 7, 12, 4, 30); Date.now = () => t; }
  U.pushRead("test read", "good");
  ok($("#pd-reads").textContent.includes("test read"), "reads feed records the message");
  ok(U.sr.querySelectorAll(".pd-toast").length >= 1, "toast shown");

  /* ---- depth alert produces a read ---- */
  const before = U.reads.length;
  PD.emit("depth-alert", { key: "NFO:NIFTY25AUGFUT", zone: "buy", z: -3.4, dir: -1 });
  ok(U.reads.length > before, "depth-alert lands in the reads feed");
  ok(/3σ paar|σ/.test(U.reads[U.reads.length - 1].msg), "depth alert explains the break");

  /* ---- journal editor replaces window.prompt ---- */
  let promptCalled = false;
  window.prompt = () => { promptCalled = true; return null; };
  PD.S.openJournal({ exitTradeId: "x1", tradingsymbol: "NIFTY25AUG24500CE", qty: 75,
    net: 1200, exitTs: Date.now(), setup: "", note: "" }, () => {});
  ok($("#pd-modal").classList.contains("open"), "journal editor opens in-panel");
  ok(!promptCalled, "no window.prompt used");
  $("#pd-jr-setup").value = "Band rotation";
  $("#pd-jr-note").value = "pocket ke andar tha";
  $("#pd-jr-save").dispatchEvent(new window.Event("click"));
  eq(PD.state.journal.x1.setup, "Band rotation", "journal setup saved");
  eq(PD.state.journal.x1.note, "pocket ke andar tha", "journal note saved in the same action");

  /* ---- state bar with NO chart: must refuse, not invent ---- */
  PD.state.watchlist = [{ exchange: "NFO", tradingsymbol: "NIFTY25AUGFUT", lot_size: 75 }];
  PD.Q.cache["NFO:NIFTY25AUGFUT"] = { ltp: 24400, atp: 24500, vol: 1000, ts: Date.now() };
  U.renderState();
  ok(/CHART|σ|WAIT/i.test($("#pd-state").textContent),
     "with no chart snapshot the state bar refuses rather than showing a z");
  ok(!/POCKET · BUY|POCKET · SELL/.test($("#pd-state").textContent),
     "no verdict is offered without the chart's sigma");

  /* ---- state bar with the chart supplying sigma ---- */
  const MID = 24500, SIG = 20, MULT = [0.5, 1.5, 2.5, 3.5];
  const seed = (t) => {
    const bands = [];
    for (const m of MULT) {
      bands.push({ field: `U${m}`, value: MID + m * SIG, dev: m * SIG });
      bands.push({ field: `L${m}`, value: MID - m * SIG, dev: -m * SIG });
    }
    bands.sort((a, b) => Math.abs(a.dev) - Math.abs(b.dev));
    PD.state.studySnap = { NIFTY25AUGFUT: {
      symbol: "NIFTY25AUGFUT", at: t, close: MID, hasStudy: true,
      bands: { mid: MID, step: 0.5 * SIG, bands, pivots: [] } } };
  };
  PD.state.settings.bandMultipliersBySymbol = { NIFTY25AUGFUT: MULT };

  const realNow = Date.now;
  const setTime = (h, m) => {
    const t = Date.UTC(2026, 7, 12, h - 5, m - 30);
    Date.now = () => t;
    seed(t);
  };

  setTime(10, 30);
  PD.Q.cache["NFO:NIFTY25AUGFUT"].ltp = MID - 3.5 * SIG;
  U.renderState();
  ok(/SKIP/.test($("#pd-state").textContent), "state bar says SKIP on a 3.5 sigma stretch");
  ok(/3σ|gehra/.test($("#pd-state").textContent), "state bar gives the reason");

  PD.Q.cache["NFO:NIFTY25AUGFUT"].ltp = MID - 2.2 * SIG;
  U.renderState();
  ok(/POCKET/.test($("#pd-state").textContent), "state bar says POCKET for an in-pocket morning touch");

  setTime(14, 15);
  PD.Q.cache["NFO:NIFTY25AUGFUT"].ltp = MID - 2.2 * SIG;
  U.renderState();
  ok(/SKIP/.test($("#pd-state").textContent), "same touch after the cutoff becomes SKIP");

  /* ---- the clock cell must say WHAT it is counting down to (1.20.3) ----
   * It rendered  "left · 09:18 · 3h 57m"  at 09:18. The number was right — it
   * is the runway to the 13:15 ROTATION CUTOFF — but the label said only
   * "left", so it read as time left in the session, which at 09:18 is 6h 12m.
   * A number that needs a footnote is a wrong number. Name the deadline. */
  {
    const cut = PD.state.settings.pocketCutoff;   // "13:15"

    // scope every assertion to the CLOCK CELL — reading the whole strip caught
    // the z-score's minus sign and failed for the wrong reason (my bug, found
    // by the test failing on a build that was correct)
    const cell = () => $("#pd-clockcell").textContent;

    setTime(9, 18);
    U.renderState();
    let txt = cell();
    ok(txt.includes(cut), "the clock cell names the cutoff it counts down to");
    ok(/3h 57m/.test(txt), "…and the runway to it is right at 09:18 (13:15 − 09:18)");
    ok(!/6h 12m/.test(txt), "it does not claim to be counting to the 15:30 close");
    ok(!/\bleft\b/.test(txt), "the bare, unexplained 'left' label is gone");
    ok(/IST/.test(txt), "the big number is labelled as the IST clock");

    setTime(13, 14);
    U.renderState();
    ok(/0h 01m/.test(cell()), "one minute before the cutoff reads 0h 01m");

    setTime(13, 16);
    U.renderState();
    txt = cell();
    ok(txt.includes(cut) && /nikal gaya/.test(txt), "past the cutoff it says so, in words");
    ok(!/-\d|NaN/.test(txt), "and never shows a negative or NaN runway");

    setTime(15, 20);
    U.renderState();
    ok(/nikal gaya/.test(cell()), "after the close it still reads sanely");

    setTime(14, 15);   // leave the clock where the next block expects it
  }

  /* ---- and when the chart goes quiet mid-session, the verdict withdraws ---- */
  PD.state.studySnap.NIFTY25AUGFUT.at = Date.now() - 5 * 60000;
  U.renderState();
  ok(!/POCKET · /.test($("#pd-state").textContent),
     "a stale chart withdraws the verdict instead of leaving the last one up");
  Date.now = realNow;

  /* ---- the pocket gate is HERS to switch off (added 1.20.0) ----
   * It shipped as "a setting, not a constant, so the thresholds stay hers to
   * move" — with no control anywhere in the UI. The one thing that blocks her
   * trades could not be turned off, and nobody noticed until she looked. */
  {
    U.setTab("funds");
    U.renderSettings();
    ok(!!$("[data-s='pocketGate']"), "pocket gate has an on/off control");
    ok(!!$("[data-s='pocketMin']") && !!$("[data-s='pocketMax']"), "pocket sigma range is editable");
    ok(!!$("[data-s='pocketCutoff']"), "rotation cutoff is editable");
    ok(!!$("[data-s='blastCutoff']"), "blast cutoff is editable");
    ok(!!$("[data-s='pocketMinDte']"), "expiry distance is editable");

    const box = $("[data-s='pocketGate']");
    box.checked = false;
    box.dispatchEvent(new window.Event("change", { bubbles: true }));
    eq(PD.state.settings.pocketGate, false, "unchecking it actually turns the gate off");

    const cut = $("[data-s='pocketCutoff']");
    cut.value = "15:30";
    cut.dispatchEvent(new window.Event("change", { bubbles: true }));
    eq(PD.state.settings.pocketCutoff, "15:30", "the time control saves a time string, not a number");

    // and with the gate off, nothing is refused
    PD.state.settings.pocketGate = false;
    const g = PD.B.pocketGate("NFO:NIFTY25AUGFUT", "buy", -3.9, { setup: "rotation", idx: "NIFTY" });
    ok(g.ok === true && (!g.refusals || !g.refusals.length),
       "gate OFF => even a 3.9 sigma touch is allowed");
    PD.state.settings.pocketGate = true;
  }

  if (fails.length) {
    console.log(`\nui: ${pass} passed, ${fails.length} FAILED`);
    fails.forEach((f) => console.log("   ✗ " + f));
    process.exitCode = 1;
  } else {
    console.log(`ui: ${pass} passed, 0 failed`);
  }
  // The panel's 15s state heartbeat (and jsdom's own timers) keep the event
  // loop alive forever. Nothing left to assert — leave deliberately.
  process.exit(process.exitCode || 0);
})().catch((e) => {
  console.error("ui suite crashed:", e);
  process.exitCode = 1;
});