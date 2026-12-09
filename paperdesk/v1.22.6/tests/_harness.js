/* PaperDesk — minimal vm harness.
 *
 * The shipped zip has no tests/ directory, so this rebuilds the sandbox the
 * HANDOVER describes: a vm context with a fake window/document/chrome, into
 * which the REAL src/*.js files are loaded in manifest order. No mocking of
 * our own code.
 */
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const ROOT = path.join(__dirname, "..");

const ISOLATED = [
  "core", "charges", "quotes", "engine", "bands", "flow", "chain",
  "replay", "hold", "auto", "diag", "panel-css", "stats", "strategy",
];

/* Two Kite tabs share ONE extension storage area and both get onChanged.
 * Pass the same `store` and `listeners` into two makeContext() calls to model
 * that — which is the only way to test anything cross-tab (the quote relay,
 * the engine-leader handover). */
function makeContext(opts = {}) {
  const store = opts.store || {};
  const listeners = opts.listeners || [];

  const el = () => {
    const node = {
      style: {}, dataset: {}, classList: {
        _s: new Set(),
        add(...c) { c.forEach((x) => this._s.add(x)); },
        remove(...c) { c.forEach((x) => this._s.delete(x)); },
        toggle(c, on) { on ? this._s.add(c) : this._s.delete(c); },
        contains(c) { return this._s.has(c); },
      },
      children: [], textContent: "", innerHTML: "", value: "",
      appendChild(c) { this.children.push(c); return c; },
      remove() {}, addEventListener() {}, removeEventListener() {},
      querySelector() { return null; }, querySelectorAll() { return []; },
      getBoundingClientRect() { return { left: 0, top: 0, width: 420, height: 560 }; },
      attachShadow() { return el(); }, insertAdjacentHTML() {}, focus() {},
      setAttribute() {}, getAttribute() { return null; }, contains() { return false; },
    };
    return node;
  };

  const document = {
    body: el(), documentElement: el(),
    createElement: () => el(),
    getElementById: () => null,
    querySelector: () => null,
    querySelectorAll: () => [],
    addEventListener() {}, cookie: "",
    hidden: false,
  };

  /* Chrome does not politely return an error on an orphaned context — every
   * chrome.storage call THROWS. Model that, so a test can orphan the tab by
   * deleting runtime.id and get the real failure shape back. */
  /* Real chrome delivers onChanged to EVERY context, including the one that
   * wrote. Model that, or a relay test would pass for the wrong reason. */
  const fire = (changes) => {
    for (const f of listeners.slice()) {
      try { f(changes, "local"); } catch (e) { /* a listener must not break the write */ }
    }
  };

  const liveCheck = () => {
    if (!chrome.runtime.id) throw new Error("Extension context invalidated.");
  };

  const chrome = {
    storage: {
      local: {
        /* NOT async functions: Chrome throws these SYNCHRONOUSLY on a dead
         * context. An async function would hand back a rejected promise
         * instead, which a plain try/catch around the call cannot see — the
         * exact difference between our catch working and an unhandled
         * rejection. So the shape has to match. */
        get(k) {
          liveCheck();
          if (k == null) return Promise.resolve({ ...store });
          const keys = Array.isArray(k) ? k : [k];
          const out = {};
          for (const key of keys) if (key in store) out[key] = store[key];
          return Promise.resolve(out);
        },
        set(o) {
          liveCheck();
          const changes = {};
          for (const [k, v] of Object.entries(JSON.parse(JSON.stringify(o)))) {
            changes[k] = { oldValue: store[k], newValue: v };
            store[k] = v;
          }
          fire(changes);
          return Promise.resolve();
        },
        remove(k) {
          liveCheck();
          const changes = {};
          (Array.isArray(k) ? k : [k]).forEach((x) => {
            changes[x] = { oldValue: store[x], newValue: undefined };
            delete store[x];
          });
          fire(changes);
          return Promise.resolve();
        },
      },
      onChanged: {
        addListener(f) { listeners.push(f); },
        removeListener(f) { const i = listeners.indexOf(f); if (i >= 0) listeners.splice(i, 1); },
      },
    },
    /* runtime.id is what PD.alive() reads. A real, LIVING content script always
     * has one; it vanishes only when the extension is reloaded under a page
     * still running the old script. So the sandbox must start ALIVE — without
     * this id every suite was quietly exercising the ORPHANED state, in which
     * PD.save() correctly refuses to write and nothing would have caught it. */
    runtime: {
      id: "pdtestextensionid0000000000000",
      sendMessage: async () => ({ ok: false }),
      getManifest: () => ({ version: "x" }),
    },
  };

  const sandbox = {
    console: opts.quiet ? { log() {}, warn() {}, error() {} } : console,
    setTimeout, clearTimeout, setInterval, clearInterval,
    Date, Math, JSON, Promise, Object, Array, String, Number, Boolean,
    Error, RegExp, Map, Set, isNaN, parseFloat, parseInt, Infinity, NaN,
    URL: { createObjectURL: () => "blob:x", revokeObjectURL() {} },
    Blob: function () {},
    TextDecoder: function () { return { decode: () => "" }; },
    fetch: async () => ({ ok: false, status: 400, text: async () => "", json: async () => ({}) }),
    document, chrome,
    location: { href: "https://kite.zerodha.com/dashboard", pathname: "/dashboard" },
    navigator: { locks: null, clipboard: { writeText: async () => {} } },
    requestAnimationFrame: (fn) => setTimeout(() => fn(Date.now()), 0),
    cancelAnimationFrame: (id) => clearTimeout(id),
    performance: { now: () => Date.now() },
    innerWidth: 1536, innerHeight: 695,
    outerWidth: 1536, outerHeight: 800,
    addEventListener() {}, postMessage() {}, getComputedStyle: () => ({}),
    localStorage: {
      _m: {},
      getItem(k) { return this._m[k] == null ? null : this._m[k]; },
      setItem(k, v) { this._m[k] = String(v); },
      removeItem(k) { delete this._m[k]; },
    },
  };
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  const ctx = vm.createContext(sandbox);
  ctx.__store = store;
  return ctx;
}

function load(ctx, files) {
  for (const f of files) {
    const p = path.join(ROOT, "src", f + ".js");
    if (!fs.existsSync(p)) throw new Error("missing src file: " + f);
    vm.runInContext(fs.readFileSync(p, "utf8"), ctx, { filename: f + ".js" });
  }
  return ctx.PD;
}

function boot(opts = {}) {
  const ctx = makeContext(opts);
  const PD = load(ctx, opts.files || ISOLATED);
  return { ctx, PD };
}

/* ---------- tiny assertion runner ---------- */

let pass = 0;
const fails = [];

function ok(cond, name) {
  if (cond) pass++;
  else fails.push(name);
}
function eq(a, b, name) {
  const same = JSON.stringify(a) === JSON.stringify(b);
  if (same) pass++;
  else fails.push(`${name}  (got ${JSON.stringify(a)}, want ${JSON.stringify(b)})`);
}
function near(a, b, tol, name) {
  if (Math.abs(a - b) <= tol) pass++;
  else fails.push(`${name}  (got ${a}, want ~${b})`);
}
function report(suite) {
  if (fails.length) {
    console.log(`\n${suite}: ${pass} passed, ${fails.length} FAILED`);
    fails.forEach((f) => console.log("   ✗ " + f));
    process.exitCode = 1;
  } else {
    console.log(`${suite}: ${pass} passed, 0 failed`);
  }
}

module.exports = { makeContext, load, boot, ok, eq, near, report, ISOLATED, ROOT };
