/* PaperDesk — background service worker.
 *
 * Only job: fetch the public Zerodha instrument dumps on behalf of the content
 * script. MV3 content scripts are bound by the page's CORS policy, so a
 * cross-origin fetch to api.kite.trade has to happen here, where the
 * extension's host_permissions apply.
 *
 * These dumps are public CSVs. No authentication, no user data, nothing sent
 * outward to any third party.
 *
 * TWO LOCAL EXCEPTIONS, added 1.22.0 with the tape layer, both to the
 * operator's OWN machine at 127.0.0.1:8765 and nowhere else: a read-only GET
 * of the TapeMap tape, and a fire-and-forget POST mirroring paper fills into
 * that server's own record. Neither touches a broker endpoint. PaperDesk
 * still places no real order and has no code that could.
 */

const DUMP_URL = (seg) => `https://api.kite.trade/instruments/${seg}`;
const TTL_MS = 20 * 60 * 60 * 1000; // refresh roughly daily

async function cacheKey(seg) {
  return `pd_instruments_${seg}`;
}

async function getDump(seg) {
  const key = await cacheKey(seg);
  const store = await chrome.storage.local.get(key);
  const hit = store[key];
  if (hit && Date.now() - hit.at < TTL_MS && hit.csv) {
    return { ok: true, csv: hit.csv, cached: true };
  }
  try {
    const res = await fetch(DUMP_URL(seg), { credentials: "omit" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const csv = await res.text();
    if (!csv || csv.length < 100) throw new Error("empty dump");
    await chrome.storage.local.set({ [key]: { at: Date.now(), csv } });
    return { ok: true, csv, cached: false };
  } catch (e) {
    // Serve stale rather than nothing.
    if (hit && hit.csv) return { ok: true, csv: hit.csv, cached: true, stale: true };
    return { ok: false, error: String(e && e.message ? e.message : e) };
  }
}

/* Chrome only injects content scripts into pages loaded AFTER the extension is
 * installed or updated. Anyone who installs PaperDesk with Kite already open
 * sees nothing and reasonably concludes it's broken. Inject into those tabs
 * explicitly instead of asking the user to know this. */

const CONTENT_FILES = [
  "src/core.js",
  "src/charges.js",
  "src/quotes.js",
  "src/engine.js",
  "src/bands.js",
  "src/flow.js",
  "src/chain.js",
  "src/tape.js",
  "src/replay.js",
  "src/hold.js",
  "src/panel-css.js",
  "src/stats.js",
  "src/strategy.js",
  "src/ui.js",
  "src/main.js",
];

async function injectExistingTabs() {
  let tabs = [];
  try {
    tabs = await chrome.tabs.query({ url: "https://kite.zerodha.com/*" });
  } catch (e) {
    console.warn("[PaperDesk] tab query failed", e);
    return;
  }
  for (const t of tabs) {
    try {
      await chrome.scripting.executeScript({
        target: { tabId: t.id },
        files: CONTENT_FILES,
      });
      await chrome.scripting.executeScript({
        target: { tabId: t.id, allFrames: true },
        files: ["src/chart-bridge.js"],
      });
      await chrome.scripting.executeScript({
        target: { tabId: t.id, allFrames: true },
        world: "MAIN",
        files: ["src/chart-draw.js"],
      });
      console.log("[PaperDesk] injected into existing tab", t.id);
    } catch (e) {
      // Already injected, or the tab is mid-navigation. Harmless.
      console.log("[PaperDesk] skip tab", t.id, e && e.message);
    }
  }
}

chrome.runtime.onInstalled.addListener(injectExistingTabs);
chrome.runtime.onStartup.addListener(() => {});

/* TapeMap bridge: the local analytics server (127.0.0.1:8765). A content
 * script's fetch runs under the page origin and is CORS-blocked; the worker's
 * runs under host_permissions. /api/health rides along on every poll so a
 * server restarted onto a dead broker is caught the cycle it happens. */
const TAPE_ROOT = "http://127.0.0.1:8765/api";

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg && msg.type === "pd:tape") {
    const idx = ["NIFTY", "BANKNIFTY", "SENSEX"].includes(msg.idx) ? msg.idx : "NIFTY";
    Promise.all([
      fetch(TAPE_ROOT + "/data?idx=" + idx + "&interval=3", { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : Promise.reject(new Error("HTTP " + r.status)))),
      fetch(TAPE_ROOT + "/health", { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null),
      // The WHY ribbon's half: squeeze / gamma / pin. Optional -- a tape
      // without a chain still paints the zone.
      fetch(TAPE_ROOT + "/chain?idx=" + idx, { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null),
      // IV day + buyer's tax, both optional -- an older server without them
      // costs exactly those two chips, never the tape.
      fetch(TAPE_ROOT + "/surface?idx=" + idx, { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null),
      fetch(TAPE_ROOT + "/drag?idx=" + idx, { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null),
      // 1.22.6: today's forward-record rows, each stamped with §1d's fade gate
      // AS AT its own bar -- so an arm/entry the gate refuses is drawn as a
      // tap, not a trade. Optional: without it every mark draws as before.
      fetch(TAPE_ROOT + "/signals?rule=all&kind=all&day=today&idx=" + idx, { cache: "no-store" })
        .then((r) => (r.ok ? r.json() : null))
        .catch(() => null),
    ])
      .then(([data, health, chain, surface, drag, gates]) =>
        sendResponse({ ok: true, data, health, chain, surface, drag, gates }))
      .catch((e) => sendResponse({ ok: false, error: String((e && e.message) || e) }));
    return true; // async
  }
  if (msg && msg.type === "pd:paper_fill") {
    // Fire-and-forget: the fill is already recorded locally; this only
    // mirrors it to the server's paper_fills.jsonl for the operator's join.
    try {
      fetch(TAPE_ROOT + "/paper_fill", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(msg.fill || {}),
      }).catch(() => {});
    } catch (e) { /* ignore */ }
    return false;
  }
  if (!msg || msg.type !== "pd:instruments") return false;
  const seg = String(msg.segment || "").toUpperCase();
  if (!["NSE", "NFO", "BSE", "BFO", "MCX", "CDS"].includes(seg)) {
    sendResponse({ ok: false, error: "bad segment" });
    return false;
  }
  getDump(seg).then(sendResponse);
  return true; // async
});
