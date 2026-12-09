/* PaperDesk toolbar popup — read-only summary, pause switch, and a repair
 * button for the case where Chrome never injected the content script. */

const KEY = "pd_state_v1";
const ALIVE = "pd_alive";
/* MUST match manifest.json's isolated-world list, in the same order — the load
 * order IS the dependency graph (HANDOVER §6).
 *
 * BUG FIXED IN 1.18.0: src/auto.js was missing from this list. "Start panel on
 * this tab" therefore re-injected everything EXCEPT the auto-pilot, leaving
 * PD.A undefined — and because renderAuto() begins `if (!el || !PD.A) return;`
 * the Auto tab rendered silently blank with no error anywhere. A repair
 * injection had been quietly half-breaking the app. tests/regress.js now
 * asserts this list against the manifest so it cannot drift again. */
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
  "src/auto.js",
  "src/diag.js",
  "src/panel-css.js",
  "src/stats.js",
  "src/strategy.js",
  "src/ui.js",
  "src/main.js",
];

const inr = (v, dp = 2) => {
  const n = Number(v) || 0;
  const neg = n < 0;
  const [i, f] = Math.abs(n).toFixed(dp).split(".");
  let head = i.slice(0, -3);
  const tail = i.slice(-3);
  if (head) head = head.replace(/\B(?=(\d{2})+(?!\d))/g, ",") + ",";
  return `${neg ? "-" : ""}${head}${tail}.${f}`;
};

const $ = (id) => document.getElementById(id);
const set = (id, txt, cls) => {
  const el = $(id);
  el.textContent = txt;
  if (cls != null) el.className = "v " + cls;
};

async function currentTab() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  return tab || null;
}

async function paint() {
  const got = await chrome.storage.local.get([KEY, ALIVE]);
  const s = got[KEY];
  const alive = got[ALIVE];
  const tab = await currentTab();
  const onKite = !!(tab && tab.url && tab.url.startsWith("https://kite.zerodha.com/"));

  // --- panel liveness ---
  const fresh = alive && Date.now() - alive.at < 6 * 60 * 60 * 1000;
  if (fresh) set("alive", "running", "v up");
  else if (onKite) set("alive", "not started", "v down");
  else set("alive", "—", "v");

  $("fix").style.display = onKite && !fresh ? "block" : "none";
  $("open").textContent = onKite ? "Reload this Kite tab" : "Open Kite";

  // --- account ---
  if (!s) {
    set("eq", "—");
    $("hint").textContent = onKite
      ? "The panel hasn't started on this tab. Click the button above."
      : "Open kite.zerodha.com — the panel lives on that page.";
    return;
  }

  let margin = 0, real = 0, openPos = 0;
  for (const p of Object.values(s.positions || {})) {
    margin += p.marginBlocked || 0;
    real += p.realized || 0;
    if (p.qty) openPos++;
  }
  const start = (s.settings && s.settings.startingCapital) || 100000;
  const equity = (s.cash || 0) + margin;
  const netPnl = equity - start;
  const openOrders = (s.orders || []).filter((o) => o.status === "OPEN").length;
  const paused = !!(s.settings && s.settings.paused);

  set("eq", "₹" + inr(equity));
  set("pnl", (netPnl >= 0 ? "+" : "") + inr(netPnl), netPnl >= 0 ? "up" : "down");
  set("cash", "₹" + inr(s.cash || 0));
  set("oo", String(openOrders));
  set("op", String(openPos));

  const b = $("pause");
  b.textContent = paused ? "Resume trading" : "Pause trading";
  b.classList.toggle("on", paused);

  $("hint").textContent = paused
    ? "Paused — resting orders will not fill."
    : "Figures here exclude unrealised P&L; the panel shows the live number.";
}

$("pause").addEventListener("click", async () => {
  const got = await chrome.storage.local.get(KEY);
  const s = got[KEY];
  if (!s) return;
  s.settings = s.settings || {};
  s.settings.paused = !s.settings.paused;
  await chrome.storage.local.set({ [KEY]: s });
  paint();
});

/* Runs inside the Kite page and reports what's actually there. This is the
 * whole diagnosis in one call — no DevTools required. */
function probeFn() {
  const host = document.getElementById("paperdesk-host");
  let rect = null;
  if (host && host.shadowRoot) {
    const root = host.shadowRoot.querySelector(".pd-root");
    if (root) {
      const r = root.getBoundingClientRect();
      const cs = getComputedStyle(root);
      rect = {
        x: Math.round(r.left), y: Math.round(r.top),
        w: Math.round(r.width), h: Math.round(r.height),
        display: cs.display, visibility: cs.visibility, opacity: cs.opacity,
      };
    }
  }
  const Q = window.PD && window.PD.Q;
  // 1.18.0: the page now self-diagnoses. Pull the named-check report in so the
  // popup leads with "what is wrong and what to do" instead of raw properties.
  let selfCheck = null;
  try {
    if (window.PD && window.PD.DIAG) selfCheck = window.PD.DIAG.text();
  } catch (e) {
    selfCheck = "self-check failed: " + (e && e.message);
  }
  return {
    selfCheck,
    url: location.href,
    feedStatus: Q ? Q.status : "?",
    feedEndpoint: Q && Q.endpoint ? Q.endpoint.path : "none",
    feedError: Q && Q.lastError ? String(Q.lastError).slice(0, 300) : "",
    // Note: the tap itself lives in the page's world and is invisible from
    // here, so tick counts are the evidence that it's working.
    wsTicks: Q ? Q.wsTicks || 0 : 0,
    wsLastAgo: Q && Q.wsLast ? Math.round((Date.now() - Q.wsLast) / 1000) + "s" : "never",
    tokensMapped: Q && Q.tokenKey ? Object.keys(Q.tokenKey).length : 0,
    watching: Q && Q.subs ? Array.from(Q.subs).slice(0, 8).join(",") : "",
    instruments: window.PD && window.PD.Inst ? Object.keys(window.PD.Inst.loaded).join(",") || "not loaded" : "?",
    scriptRan: !!window.__paperdesk_booted,
    hostInDom: !!host,
    hostConnected: !!(host && host.isConnected),
    shadowRoot: !!(host && host.shadowRoot),
    panelBox: rect,
    panicBar: !!document.getElementById("paperdesk-panic"),
    kiteSession: /(?:^|;\s*)enctoken=/.test(document.cookie),
    viewport: `${window.innerWidth}x${window.innerHeight}`,
    zoom: Math.round((window.outerWidth / window.innerWidth) * 100) / 100,
  };
}

async function probe(tabId) {
  try {
    const [r] = await chrome.scripting.executeScript({
      target: { tabId },
      func: probeFn,
    });
    return r && r.result ? r.result : { error: "no result" };
  } catch (e) {
    return { error: String(e && e.message ? e.message : e) };
  }
}

/* Chart overlay lives in the page's MAIN world across every frame; the bridge
 * lives in the isolated world. Probe both, per frame, so "the veil doesn't
 * show" is diagnosable in one paste. */
function frameProbeMain() {
  const t = window.__pdChartTest;
  return {
    frame: location.pathname.slice(0, 50),
    stxx: !!window.stxx,
    overlayLoaded: !!t,
    overlay: t && t.status ? t.status() : null,
  };
}
function frameProbeIso() {
  return {
    frame: location.pathname.slice(0, 50),
    bridge: !!window.__pd_bridge,
    bridgePushes: window.__pd_bridge ? window.__pd_bridge.pushes : 0,
  };
}

async function probeFrames(tabId) {
  const out = {};
  try {
    const rs = await chrome.scripting.executeScript({
      target: { tabId, allFrames: true },
      world: "MAIN",
      func: frameProbeMain,
    });
    for (const r of rs || []) {
      if (!r || !r.result) continue;
      out[r.frameId] = Object.assign({}, r.result);
    }
  } catch (e) {
    out.mainErr = String(e && e.message ? e.message : e);
  }
  try {
    const rs = await chrome.scripting.executeScript({
      target: { tabId, allFrames: true },
      func: frameProbeIso,
    });
    for (const r of rs || []) {
      if (!r || !r.result) continue;
      out[r.frameId] = Object.assign(out[r.frameId] || {}, r.result);
    }
  } catch (e) {
    out.isoErr = String(e && e.message ? e.message : e);
  }
  return out;
}

async function refreshDiagnostics() {
  const tab = await currentTab();
  if (!tab) return;
  const onKite = tab.url && tab.url.startsWith("https://kite.zerodha.com/");
  if (!onKite) {
    $("diag").textContent = "Not on a Kite tab.\nurl: " + (tab.url || "?");
    return;
  }
  const d = await probe(tab.id);
  const frames = await probeFrames(tab.id);
  const rep = await chrome.storage.local.get("pd_replay");
  const man = chrome.runtime.getManifest();
  $("diag").textContent =
    (d.selfCheck ? d.selfCheck + "\n\n=== raw probe ===\n" : "") +
    `version   ${man.version}\n` +
    Object.entries(d)
      .filter(([k]) => k !== "selfCheck")
      .map(([k, v]) => k.padEnd(10) + (typeof v === "object" ? JSON.stringify(v) : String(v)))
      .join("\n") +
    "\nreplay    " + JSON.stringify(rep.pd_replay || null) +
    "\n--- frames (chart overlay) ---\n" +
    Object.entries(frames)
      .map(([id, v]) => `#${id} ` + (typeof v === "object" ? JSON.stringify(v) : String(v)))
      .join("\n");
  return d;
}

$("fix").addEventListener("click", async () => {
  const tab = await currentTab();
  if (!tab) return;
  $("fix").textContent = "starting…";

  // Don't blindly re-inject: if the script is already there and healthy,
  // injecting again is pointless churn.
  const before = await probe(tab.id);
  if (before.scriptRan && before.hostConnected) {
    $("fix").textContent = "already running";
    await refreshDiagnostics();
    return;
  }

  try {
    await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      files: CONTENT_FILES,
    });
    // The chart layers live in every frame; repair those too.
    try {
      await chrome.scripting.executeScript({
        target: { tabId: tab.id, allFrames: true },
        files: ["src/chart-bridge.js"],
      });
      await chrome.scripting.executeScript({
        target: { tabId: tab.id, allFrames: true },
        world: "MAIN",
        files: ["src/chart-draw.js"],
      });
    } catch (e) { /* chart frames can be mid-load; the panel matters more */ }
    const after = await probe(tab.id);
    $("fix").textContent = after.hostConnected ? "started" : "injected, but no panel";
    await refreshDiagnostics();
    if (after.hostConnected) setTimeout(() => window.close(), 600);
  } catch (e) {
    // Injection can fail if the page is mid-navigation; a reload always works.
    $("diag").textContent = "inject failed: " + e.message + "\nreloading the tab…";
    chrome.tabs.reload(tab.id);
  }
});

$("fixchart").addEventListener("click", async () => {
  const tab = await currentTab();
  if (!tab) return;
  $("fixchart").textContent = "injecting…";
  try {
    await chrome.scripting.executeScript({
      target: { tabId: tab.id, allFrames: true },
      files: ["src/chart-bridge.js"],
    });
    await chrome.scripting.executeScript({
      target: { tabId: tab.id, allFrames: true },
      world: "MAIN",
      files: ["src/chart-draw.js"],
    });
    $("fixchart").textContent = "done — check the chart";
  } catch (e) {
    $("fixchart").textContent = "failed: " + String(e && e.message ? e.message : e).slice(0, 60);
  }
  setTimeout(refreshDiagnostics, 800);
});

/* Read-only study probe, run in every frame's MAIN world.
 *
 * PaperDesk is moving to reading HER VWAP band values off the chart instead of
 * accumulating its own sigma, and the dataSet field names depend on her study
 * settings — they cannot be guessed. This asks. It reads only: no study is
 * added, changed or removed, and nothing is written to the chart.
 *
 * Available here as well as in the panel because this must work even when the
 * panel itself won't start — the same reason the frame probes live here. */
function studyProbeFn() {
  try {
    const t = window.__pdChartTest;
    if (!t || !t.studies) return { frame: location.pathname.slice(0, 40), absent: true };
    return Object.assign({ frame: location.pathname.slice(0, 40) }, t.studies());
  } catch (e) {
    return { frame: location.pathname.slice(0, 40), error: String(e && e.message) };
  }
}

$("probestudies").addEventListener("click", async () => {
  const tab = await currentTab();
  if (!tab) return;
  $("probestudies").textContent = "probing…";
  $("diagwrap").open = true;
  const lines = [];
  try {
    const rs = await chrome.scripting.executeScript({
      target: { tabId: tab.id, allFrames: true },
      world: "MAIN",
      func: studyProbeFn,
    });
    for (const r of rs || []) {
      const v = r && r.result;
      if (!v || v.absent) continue;                 // frame has no overlay/engine
      lines.push(`=== frame ${v.frame} — ${v.symbol || "?"} ===`);
      if (v.error) { lines.push("  error: " + v.error); continue; }
      if (v.periodicity) lines.push(`  periodicity ${v.periodicity.period} x ${v.periodicity.interval} ${v.periodicity.timeUnit || ""}`);
      lines.push(`  bars ${v.barCount}`);
      for (const s of v.studies || []) {
        lines.push(`  [${s.id}]`);
        if (s.inputs) lines.push("    inputs  " + JSON.stringify(s.inputs));
        if (s.outputs) lines.push("    outputs " + JSON.stringify(s.outputs));
        if (s.outputMap) lines.push("    fields  " + JSON.stringify(s.outputMap));
      }
      lines.push("  --- price-scale fields on the last complete bar (value, field, gap above) ---");
      let prev = null;
      for (const f of v.numericFields || []) {
        const gap = prev == null ? "" : "   d " + (prev - f.value).toFixed(2);
        const nm = f.hidden ? `${f.label}   [raw key: ${f.escaped}]` : (f.label || f.field);
        lines.push(`    ${String(f.value).padStart(12)}  ${nm}${gap}`);
        prev = f.value;
      }
      for (const f of v.otherFields || []) {
        const nm = f.hidden ? `${f.label}   [raw key: ${f.escaped}]` : (f.label || f.field);
        lines.push(`    ${String(f.value).padStart(12)}  ${nm}   (off price scale)`);
      }
      if (v.zeroWidthSeen) lines.push("    NOTE: zero-width chars in some field names (shown as \\u200b) — part of the real key");
      if (v.note) lines.push("    note: " + v.note);
      lines.push("");
    }
  } catch (e) {
    lines.push("probe failed: " + String(e && e.message ? e.message : e));
  }
  $("diag").textContent = lines.length
    ? lines.join("\n")
    : "No ChartIQ chart found in any frame of this tab.\nOpen a chart (not TradingView) and try again.";
  $("probestudies").textContent = "Probe chart studies";
});

$("copydiag").addEventListener("click", async () => {
  await navigator.clipboard.writeText($("diag").textContent);
  $("copydiag").textContent = "copied";
  setTimeout(() => ($("copydiag").textContent = "Copy diagnostics"), 1200);
});

$("diagwrap").addEventListener("toggle", () => {
  if ($("diagwrap").open) refreshDiagnostics();
});

$("open").addEventListener("click", async () => {
  const tab = await currentTab();
  if (tab && tab.url && tab.url.startsWith("https://kite.zerodha.com/")) {
    chrome.tabs.reload(tab.id);
    window.close();
  } else {
    chrome.tabs.create({ url: "https://kite.zerodha.com/" });
  }
});

paint();
