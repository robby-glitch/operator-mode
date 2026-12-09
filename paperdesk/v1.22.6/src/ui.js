/* PaperDesk — panel UI (shadow DOM, fully isolated from Kite's styles). */

PD.UI = {
  host: null,
  sr: null,
  root: null,
  tab: "watch",
  pad: null,          // current order-pad draft
  searchSel: 0,
  searchRows: [],
  settingsRendered: false,
};

// `var`, not `const`: these files can legitimately be injected twice (manifest
// injection plus a manual repair injection). A top-level `const` throws
// "Identifier already declared" on the second run, which kills this whole file
// silently and leaves PD.UI as an empty object.
var U = PD.UI;
U.$ = (sel) => U.sr && U.sr.querySelector(sel);
U.$$ = (sel) => (U.sr ? Array.from(U.sr.querySelectorAll(sel)) : []);

/* ================= mount ================= */

U.mount = async function () {
  if (U.host && U.host.isConnected) return;

  // A previous injection may have left a host behind that this (fresh) PD no
  // longer has handles for. Clear it out so re-injection rebuilds cleanly
  // instead of stacking dead panels.
  document.querySelectorAll("#paperdesk-host").forEach((n) => n.remove());

  U.host = document.createElement("div");
  U.host.id = "paperdesk-host";
  U.host.style.cssText =
    "position:fixed;top:0;left:0;width:0;height:0;margin:0;padding:0;border:0;z-index:2147483000;";
  (document.body || document.documentElement).appendChild(U.host);
  U.sr = U.host.attachShadow({ mode: "open" });

  // CSS is inlined at build time (src/panel-css.js). It used to be fetched from
  // a web-accessible resource, but a page Content-Security-Policy can block a
  // content-script fetch, which left the panel invisible with no error.
  const style = document.createElement("style");
  style.textContent =
    typeof PD_CSS === "string" && PD_CSS.length
      ? PD_CSS
      : ".pd-root{position:fixed;top:80px;right:24px;width:420px;height:560px;background:#14181f;color:#e6edf5;border:1px solid #2e3846;border-radius:10px;font-family:sans-serif;font-size:12px;overflow:auto;z-index:2147483000;padding:10px}";
  U.sr.appendChild(style);

  const root = document.createElement("div");
  root.className = "pd-root";
  root.innerHTML = U.skeleton();
  U.sr.appendChild(root);
  U.root = root;

  U.restoreGeometry();
  U.wire();

  const ver = U.$("#pd-ver");
  if (ver) ver.textContent = `v${PD.VERSION} · simulated only`;

  U.renderAll();

  /* HEARTBEAT. Two of the three pocket refusals are TIME-based (the 13:15
   * cutoff and expiry day), so the state bar must go stale-red on its own even
   * if not a single tick arrives — e.g. a quiet instrument, or a paused feed.
   * Tick-driven repaints alone would leave a green "POCKET" on screen at 14:30.
   * Cheap: two small renders every 15s. */
  if (window.__pd_stateTimer) clearInterval(window.__pd_stateTimer);
  window.__pd_stateTimer = setInterval(() => {
    try {
      if (document.hidden) return;
      U.renderState();
      U.renderHealth();
    } catch (e) { /* never let the heartbeat break the panel */ }
  }, 15000);

  if (PD.DIAG) PD.DIAG.refreshAsync().then(() => U.renderHealth()).catch(() => {});
};

U.skeleton = () => `
  <div class="pd-head" data-drag>
    <span class="pd-brand">PaperDesk</span>
    <span class="pd-badge">PAPER</span>
    <span class="pd-spacer"></span>
    <div class="pd-equity" id="pd-equity" title="Click to show / hide the money. Hidden by default: watching P&amp;L tick is what makes you close winners early.">
      <b id="pd-eq">—</b>
      <span id="pd-eqp">simulated</span>
    </div>
    <span class="pd-dot" id="pd-dot" title="feed status"></span>
    <button class="pd-iconbtn" id="pd-pause" title="Pause / resume trading">&#9208;</button>
    <button class="pd-iconbtn" id="pd-min" title="Collapse">&#8722;</button>
    <button class="pd-iconbtn" id="pd-close" title="Hide panel">&times;</button>
  </div>

  <!-- STATE BAR: always visible, survives collapse. Answers "can I trade right
       now" before it answers "how much money do I have". -->
  <div class="pd-state" id="pd-state"></div>

  <div class="pd-tabs">
    <button class="pd-tab active" data-tab="watch">Watch</button>
    <button class="pd-tab" data-tab="orders">Orders <span class="n zero" id="pd-n-orders">0</span></button>
    <button class="pd-tab" data-tab="positions">Positions <span class="n zero" id="pd-n-pos">0</span></button>
    <button class="pd-tab" data-tab="holdings">Holdings <span class="n zero" id="pd-n-hld">0</span></button>
    <button class="pd-tab" data-tab="chain">Chain</button>
    <button class="pd-tab" data-tab="auto">Auto</button>
    <button class="pd-tab" data-tab="replay">Replay</button>
    <button class="pd-tab" data-tab="stats">Stats</button>
    <button class="pd-tab" data-tab="funds">Funds</button>
  </div>

  <div class="pd-body">
    <div class="pd-pane active" data-pane="watch">
      <div style="display:flex;gap:6px;margin-bottom:8px">
        <div class="pd-searchwrap" style="flex:1;margin-bottom:0">
          <input class="pd-input" id="pd-search" placeholder="Search NSE / NFO — e.g. INFY, NIFTY25AUG24500CE" autocomplete="off" spellcheck="false">
          <div class="pd-results" id="pd-results"></div>
        </div>
        <button class="pd-btn ghost" id="pd-strategy" title="Multi-leg options basket with payoff preview" style="flex:0 0 auto;padding:0 10px">Strategy</button>
      </div>
      <div id="pd-watchlist"></div>
      <div class="pd-sec" style="margin-top:10px">
        <h4>Market reads <span class="pd-sub">toast miss ho jaye to yahan dekho</span></h4>
        <div id="pd-reads" class="pd-empty">Abhi koi read nahi aaya. Zone touch, CVD divergence, OI shift, blast — sab yahan time ke saath likhe milenge.</div>
      </div>
    </div>
    <div class="pd-pane" data-pane="orders"><div id="pd-orders"></div></div>
    <div class="pd-pane" data-pane="positions"><div id="pd-positions"></div></div>
    <div class="pd-pane" data-pane="holdings"><div id="pd-holdings"></div></div>
    <div class="pd-pane" data-pane="chain"><div id="pd-chain"></div></div>
    <div class="pd-pane" data-pane="auto"><div id="pd-auto"></div></div>
    <div class="pd-pane" data-pane="replay"><div id="pd-replay"></div></div>
    <div class="pd-pane" data-pane="stats"><div id="pd-stats"></div></div>
    <div class="pd-pane" data-pane="funds">
      <div id="pd-funds-sum"></div>
      <div id="pd-settings"></div>
    </div>
  </div>

  <div class="pd-foot">
    <span id="pd-feed">connecting…</span>
    <span class="pd-spacer" style="flex:1"></span>
    <button class="pd-health" id="pd-health" title="Self-check — kya sach me sab chal raha hai">
      <span class="dot"></span><span id="pd-health-txt">check</span>
    </button>
    <span title="Every order here is simulated. PaperDesk cannot place real trades." id="pd-ver">simulated only</span>
  </div>

  <div class="pd-toasts" id="pd-toasts"></div>

  <div class="pd-modal" id="pd-modal">
    <div class="pd-card" id="pd-card"></div>
  </div>
`;

/* ================= geometry ================= */

U.DEFAULT_W = 420;
U.DEFAULT_H = 560;

U.restoreGeometry = function () {
  try {
    const g = JSON.parse(localStorage.getItem("pd_geo") || "null");
    if (!g) return;
    const r = U.root;

    // Clamp to the current viewport. A stored size from a bigger monitor (or a
    // stray drag of the resize corner) must never leave the panel covering the
    // whole Kite page or hanging off-screen.
    const maxW = Math.max(340, window.innerWidth - 40);
    const maxH = Math.max(320, window.innerHeight - 40);
    const w = g.w ? Math.min(g.w, maxW) : U.DEFAULT_W;
    const h = g.h ? Math.min(g.h, maxH) : U.DEFAULT_H;

    // If a stored size swallows most of the screen, treat it as junk.
    const absurd =
      w > window.innerWidth * 0.8 || (g.h && g.h > window.innerHeight * 0.92);
    if (absurd) {
      localStorage.removeItem("pd_geo");
      return;
    }

    r.style.width = w + "px";
    if (!g.collapsed) r.style.height = h + "px";

    // Only honour a position the user actually chose by dragging. Anything
    // else falls through to the CSS default (top right), which is always sane.
    if (g.moved && g.left != null && g.top != null) {
      r.style.left = PD.clamp(g.left, 0, Math.max(0, window.innerWidth - w)) + "px";
      r.style.right = "auto";
      r.style.top = PD.clamp(g.top, 0, Math.max(0, window.innerHeight - 60)) + "px";
    }
    if (g.collapsed) r.classList.add("pd-collapsed");
  } catch (e) {
    /* ignore */
  }
};

/** Put the panel back to its default size and corner. */
U.resetGeometry = function () {
  try {
    localStorage.removeItem("pd_geo");
  } catch (e) { /* ignore */ }
  const r = U.root;
  r.classList.remove("pd-collapsed");
  r.style.width = U.DEFAULT_W + "px";
  r.style.height = U.DEFAULT_H + "px";
  r.style.left = "auto";
  r.style.right = "24px";
  r.style.top = "80px";
  // Note: no saveGeometry here — leaving the key absent is what makes the
  // panel fall back to the CSS default corner on the next page load.
  U.toast("Panel size and position reset");
};

/**
 * Persist geometry. Position and size are saved separately and deliberately:
 * the ResizeObserver fires once on observe, and if it recorded position too it
 * would bake in whatever rect the browser reported before layout settled —
 * which is how the panel ended up pinned at 0,0 on top of Kite's own header.
 * Position is only ever stored after a real drag.
 *
 * @param {{pos?:boolean, size?:boolean}} parts
 */
U.saveGeometry = function (parts) {
  const r = U.root;
  if (!r) return;
  const rect = r.getBoundingClientRect();
  const want = parts || { pos: true, size: true };

  let g = {};
  try {
    g = JSON.parse(localStorage.getItem("pd_geo") || "{}") || {};
  } catch (e) {
    g = {};
  }

  if (want.pos) {
    g.left = Math.round(rect.left);
    g.top = Math.round(rect.top);
    g.moved = true; // only a drag sets this
  }
  if (want.size && rect.width > 0) {
    g.w = Math.round(rect.width);
    g.h = r.classList.contains("pd-collapsed") ? null : Math.round(rect.height);
  }
  g.collapsed = r.classList.contains("pd-collapsed");

  try {
    localStorage.setItem("pd_geo", JSON.stringify(g));
  } catch (e) { /* ignore */ }
};

/* ================= wiring ================= */

U.wire = function () {
  // drag
  const head = U.$("[data-drag]");
  let drag = null;
  head.addEventListener("mousedown", (e) => {
    if (e.target.closest("button")) return;
    const rect = U.root.getBoundingClientRect();
    drag = { dx: e.clientX - rect.left, dy: e.clientY - rect.top };
    e.preventDefault();
  });
  window.addEventListener("mousemove", (e) => {
    if (!drag) return;
    const w = U.root.offsetWidth, h = U.root.offsetHeight;
    const left = PD.clamp(e.clientX - drag.dx, 4, window.innerWidth - w - 4);
    const top = PD.clamp(e.clientY - drag.dy, 4, window.innerHeight - Math.min(h, 80) - 4);
    U.root.style.left = left + "px";
    U.root.style.right = "auto";
    U.root.style.top = top + "px";
  });
  window.addEventListener("mouseup", () => {
    if (drag) { drag = null; U.saveGeometry({ pos: true }); }
  });
  head.addEventListener("dblclick", (e) => {
    if (e.target.closest("button")) return;
    U.resetGeometry();
  });
  new ResizeObserver(PD.debounce(() => U.saveGeometry({ size: true }), 400)).observe(U.root);

  // header buttons
  U.$("#pd-min").addEventListener("click", () => {
    U.root.classList.toggle("pd-collapsed");
    U.saveGeometry({ size: true });
  });
  // Tap the equity block to reveal / hide the money (see U.showMoney).
  const eqBox = U.$("#pd-equity");
  if (eqBox) eqBox.addEventListener("click", U.toggleMoney);
  // Footer health chip → full self-check.
  const health = U.$("#pd-health");
  if (health) health.addEventListener("click", U.openDiag);
  U.$("#pd-close").addEventListener("click", () => U.hide());
  U.$("#pd-pause").addEventListener("click", () => {
    PD.state.settings.paused = !PD.state.settings.paused;
    PD.save();
    U.syncPause();
    U.toast(PD.state.settings.paused ? "Paused — no new fills" : "Resumed", PD.state.settings.paused ? "" : "good");
  });

  /* ---- keyboard isolation ----
   * Kite binds single-key shortcuts at the document level. Two defences:
   * 1. Keep our keystrokes inside the panel so its shortcuts never fire.
   * 2. If a capture-phase handler on the page has already swallowed the key
   *    (defaultPrevented before it even reaches our input), put the character
   *    in ourselves. Without this, typing into the panel silently does nothing.
   */
  ["keydown", "keypress", "keyup"].forEach((t) =>
    U.root.addEventListener(t, (e) => e.stopPropagation())
  );

  U.root.addEventListener(
    "keydown",
    (e) => {
      const el = e.target;
      if (!el || (el.tagName !== "INPUT" && el.tagName !== "TEXTAREA")) return;
      if (el.type === "checkbox" || el.disabled || el.readOnly) return;
      if (!e.defaultPrevented) return; // normal path — the browser will handle it
      if (e.ctrlKey || e.metaKey || e.altKey) return;

      const s = el.selectionStart == null ? el.value.length : el.selectionStart;
      const en = el.selectionEnd == null ? s : el.selectionEnd;
      let caret = s;

      if (e.key.length === 1) {
        el.value = el.value.slice(0, s) + e.key + el.value.slice(en);
        caret = s + 1;
      } else if (e.key === "Backspace") {
        if (en > s) el.value = el.value.slice(0, s) + el.value.slice(en);
        else if (s > 0) { el.value = el.value.slice(0, s - 1) + el.value.slice(s); caret = s - 1; }
      } else if (e.key === "Delete") {
        if (en > s) el.value = el.value.slice(0, s) + el.value.slice(en);
        else el.value = el.value.slice(0, s) + el.value.slice(s + 1);
      } else {
        return;
      }

      try { el.selectionStart = el.selectionEnd = caret; } catch (err) { /* number inputs */ }
      el.dispatchEvent(new Event("input", { bubbles: true }));
    },
    true
  );

  // tabs
  U.$$(".pd-tab").forEach((b) =>
    b.addEventListener("click", () => U.setTab(b.dataset.tab))
  );

  // search
  const si = U.$("#pd-search");
  si.addEventListener("input", PD.debounce(() => U.doSearch(si.value), 220));
  si.addEventListener("keydown", (e) => {
    const n = U.searchRows.length;
    if (e.key === "ArrowDown" && n) { U.searchSel = (U.searchSel + 1) % n; U.paintResults(); e.preventDefault(); }
    else if (e.key === "ArrowUp" && n) { U.searchSel = (U.searchSel - 1 + n) % n; U.paintResults(); e.preventDefault(); }
    else if (e.key === "Enter" && n) { U.pickResult(U.searchRows[U.searchSel]); e.preventDefault(); }
    else if (e.key === "Escape") { U.clearResults(); si.blur(); }
  });
  document.addEventListener("click", (e) => {
    if (!U.host.contains(e.target)) U.clearResults();
  });

  // modal backdrop
  U.$("#pd-modal").addEventListener("click", (e) => {
    if (e.target.id === "pd-modal") U.closePad();
  });
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && U.$("#pd-modal").classList.contains("open")) U.closePad();
  });

  const stratBtn = U.$("#pd-strategy");
  if (stratBtn) stratBtn.addEventListener("click", () => PD.ST && PD.ST.open());

  PD.on("quotes", () => {
    U.onQuotes();
  });
  PD.on("orders", () => { U.renderOrders(); U.renderHeader(); U.renderState(); });
  PD.on("positions", () => {
    U.renderPositions(); U.renderHoldings(); U.renderHeader();
    U.renderFundsSummary(); U.renderState();
  });
  PD.on("notice", (m) => U.toast(m));
  PD.on("tape", () => U.renderTapeStatus());
  /* Another tab changed the shared account (1.21.0) — repaint, and say so once
   * for the watchlist, because that is the change she will be looking for. */
  PD.on("state-sync", () => {
    U.renderAll();
    U.renderState();
    U.renderHealth();
  });
  /* ORPHANED TAB (1.20.0). Reloading the extension cuts this tab's link to it:
   * the panel keeps running and prices keep arriving, but NOTHING SAVES — not
   * settings, not imports, not paper trades. Silent before; loud now. */
  PD.on("dead-context", (msg) => {
    if (U.sr.querySelector("#pd-dead")) return;
    const bar = document.createElement("div");
    bar.id = "pd-dead";
    bar.style.cssText =
      "position:fixed;top:0;left:0;right:0;z-index:2147483647;background:#7f1d1d;color:#fff;" +
      "font:12px/1.45 Inter,system-ui,sans-serif;padding:9px 14px;display:flex;gap:12px;align-items:center";
    bar.innerHTML = '<b>PaperDesk</b><span style="flex:1">' + PD.esc(msg) + "</span>";
    const btn = document.createElement("button");
    btn.textContent = "Refresh karo";
    btn.style.cssText = "background:#fff;color:#7f1d1d;border:0;border-radius:4px;padding:4px 12px;font:inherit;font-weight:700;cursor:pointer";
    btn.onclick = () => location.reload();
    bar.appendChild(btn);
    (document.body || document.documentElement).appendChild(bar);
    U.toast(msg, "err");
  });

  PD.on("chain", () => { if (U.tab === "chain") U.renderChain(true); });
  PD.on("auto-event", () => { if (U.tab === "auto") U.renderAutoLive(); U.renderState(); });
  /* A touch that deepens past 3σ is a band BREAKING, not stretching — the
   * single condition her backtest punished hardest. It gets its own read. */
  PD.on("depth-alert", (a) => {
    const sym = (a.key.split(":")[1] || a.key);
    U.pushRead(
      `${sym}: ${Math.abs(a.z).toFixed(1)}σ — 3σ paar. Band hold nahi kar raha. Jo fade me ho, wo plan dekho; naya fade nahi.`,
      "err"
    );
  });
  PD.on("hold-alert", (a) => {
    U.pushRead(a.msg, a.kind === "real" ? "err" : a.kind === "noise" ? "good" : "");
  });
  PD.on("hold", () => { if (U.tab === "positions") U.renderPositions(); });
  PD.on("replay-start", ({ day }) => {
    U.showReplayStrip();
    U.syncReplayBadge();
    U.toast(`${day} ka replay chalu — aapka asli paper account side me safe hai, exit karte hi wapas mil jayega`, "good");
    if (U.tab === "replay") U.renderReplay();
    U.renderAll();
  });
  PD.on("replay-tick", (e) => {
    U.updateReplayStrip();
    if (e && e.done) U.toast("Replay market close tak pahunch gaya — exit karke session save karo, ya peeche scrub karke dobara practice karo", "good");
  });
  PD.on("replay-exit", (s) => {
    U.hideReplayStrip();
    U.syncReplayBadge();
    U.toast(`Replay khatam: ${s.trades} trade(s), P&L ${PD.inr(s.pnl)}`, s.pnl >= 0 ? "good" : "err");
    if (U.tab === "replay") U.renderReplay();
    U.renderAll();
  });
  /* Signal alerts in Hinglish — har alert ka MATLAB bhi batate hain, sirf
   * jargon nahi. (User request: alerts should make sense at a glance.) */
  PD.on("flow-alert", (ev) => {
    if (ev.kind === "print") {
      const buy = ev.side === "buy";
      U.pushRead(
        `${ev.symbol}: bada ${buy ? "BUY" : "SELL"} order laga — ${ev.qty.toLocaleString("en-IN")} qty @ ${PD.inr(ev.price)}. ` +
          `Matlab: koi bada player aggressively ${buy ? "khareed" : "bech"} raha hai.`,
        buy ? "good" : "err"
      );
    } else if (ev.kind === "vpin") {
      /* The combination read, exactly as designed: VPIN says WHEN (fuel),
       * CVD says WHICH WAY — and when the side is not known, the read says
       * that instead of guessing. Direction kabhi invent nahi hoti. */
      const base = `${ev.symbol}: VPIN ${ev.pct}% — flow ekdum one-sided, market makers bleed ho rahe hain, liquidity patli hogi. `;
      U.pushRead(
        ev.lean > 0
          ? base + `CVD bhi UPAR lean kar raha — expansion ka fuel + direction dono hain. Fade mat karo; upar wale move ke saath raho, stops ki izzat.`
          : ev.lean < 0
            ? base + `CVD bhi NEECHE lean kar raha — expansion ka fuel + direction dono hain. Bounce mat pakdo; neeche wale move ke saath raho, stops ki izzat.`
            : base + `PAR direction abhi clear nahi (CVD flat) — bada move aa sakta hai kisi bhi taraf. Naya position mat lo, spread chauda hoga.`,
        ev.lean > 0 ? "good" : "err"
      );
    } else if (ev.kind === "div") {
      const bear = ev.dir === "bearish";
      U.pushRead(
        bear
          ? `${ev.symbol}: price upar ja raha hai PAR buying pressure (CVD) gir raha hai — buyers me dum nahi. Ye rally kamzor hai; upar bechne ka setup ban sakta hai.`
          : `${ev.symbol}: price gir raha hai PAR selling pressure sookh raha hai (CVD badh raha) — sellers thak rahe hain. Neeche se bounce aa sakta hai.`,
        bear ? "err" : "good"
      );
    }
  });
  PD.on("regime-alert", ({ key, fails }) => {
    U.pushRead(
      `${key.split(":")[1] || key}: ${fails} baar band touch hua par price VWAP pe wapas NAHI aaya — aaj trend day lag raha hai. Band-fade (rotation) trade mat lo, ya size chhota rakho.`,
      "err"
    );
  });
  PD.on("blast-alert", (ev) => {
    const sym = ev.key.split(":")[1] || ev.key;
    U.pushRead(
      `⚡ ${sym}: COIL TOOTA (${ev.z >= 0 ? "+" : ""}${ev.z}σ, σ phail raha) — din bhar ka sikudna ${ev.dir === 1 ? "UPAR" : "NEECHE"} phata. Ab band-fade mat karna; move ke saath raho.`,
      "good"
    );
  });
  /* OI regime → seedha Hinglish matlab */
  U.OI_HINGLISH = {
    "long buildup": "naye LONGS ban rahe hain (price↑ OI↑) — tezi me dum hai",
    "short buildup": "naye SHORTS aa rahe hain (price↓ OI↑) — mandi me dum hai",
    "short covering": "shorts COVER ho rahe hain (price↑ OI↓) — rally me fresh khareed nahi, sirf covering",
    "long unwinding": "longs NIKAL rahe hain (price↓ OI↓) — tezi thandi pad rahi hai",
  };
  PD.on("oi-alert", (ev) => {
    const hing = U.OI_HINGLISH[ev.regime] || ev.regime || "";
    U.pushRead(
      `${ev.symbol}: OI ${ev.oiPct >= 0 ? "+" : ""}${ev.oiPct}% in 10m${hing ? " — " + hing : ""}`,
      ev.oiPct >= 0 ? "" : "err"
    );
  });
  PD.on("zone-alert", ({ key, zone, z }) => {
    const sym = key.split(":")[1] || key;
    U.pushRead(
      zone === "buy"
        ? `${sym} aapke BUY zone me aa gaya (${z.toFixed(1)}σ) — price VWAP se kaafi neeche stretch ho chuka hai. Band Rotation ka buy setup ready; pehle OI se confirm karo, phir entry.`
        : `${sym} aapke SELL zone me aa gaya (+${z.toFixed(1)}σ) — price VWAP se kaafi upar stretch ho chuka hai. Fade/sell ka mauka; pehle OI se confirm karo.`,
      zone === "buy" ? "good" : "err"
    );
  });
};

U.hide = function () {
  U.host.style.display = "none";
  const b = document.createElement("button");
  b.className = "pd-bubble";
  b.textContent = "PaperDesk";
  b.style.cssText =
    "position:fixed;right:18px;bottom:18px;z-index:2147483000;background:#f0a500;color:#1a1200;border:none;border-radius:20px;padding:8px 14px;font:700 11px/1 Inter,system-ui,sans-serif;letter-spacing:.3px;cursor:pointer;box-shadow:0 6px 20px rgba(0,0,0,.4)";
  b.addEventListener("click", () => {
    U.host.style.display = "";
    b.remove();
  });
  document.documentElement.appendChild(b);
};

U.setTab = function (t) {
  U.tab = t;
  U.$$(".pd-tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === t));
  U.$$(".pd-pane").forEach((p) => p.classList.toggle("active", p.dataset.pane === t));
  if (t === "funds" && !U.settingsRendered) U.renderSettings();
  if (t === "stats" && PD.S) PD.S.render(U.$("#pd-stats"));
  if (t === "chain") U.renderChain(true);
  if (t === "auto") U.renderAuto();
  if (t === "replay") U.renderReplay();
  U.renderAll();
};

U.syncPause = function () {
  const b = U.$("#pd-pause");
  b.classList.toggle("on", !!PD.state.settings.paused);
  b.title = PD.state.settings.paused ? "Paused — click to resume" : "Pause trading";
};

U.syncReplayBadge = function () {
  const badge = U.$(".pd-badge");
  if (!badge) return;
  if (PD.R && PD.R.active) {
    badge.textContent = "REPLAY";
    badge.title = "Session replay — trades here are practice against recorded ticks";
  } else {
    U.syncReadonly();
  }
};

U.syncReadonly = function () {
  const badge = U.$(".pd-badge");
  if (!badge) return;
  if (PD.R && PD.R.active) return; // replay badge wins while replaying
  if (PD.readonly) {
    /* CLICK TO MOVE THE ENGINE HERE (1.21.0). Before this the badge only
     * explained the problem — "trade in the other tab, or close it" — which on
     * her multichart setup meant closing the tab that HAS the price feed. Now
     * the badge is the fix: one click hands the engine to the tab she is
     * actually looking at. */
    badge.textContent = "VIEW ONLY";
    badge.classList.add("claim");
    badge.title = "Doosra Kite tab engine chala raha hai. CLICK karo — engine is tab pe aa jayega.";
    if (!badge.dataset.claimBound) {
      badge.dataset.claimBound = "1";
      badge.addEventListener("click", () => {
        if (!PD.readonly) return;
        if (!PD.claimEngine || !PD.claimEngine()) {
          U.toast("Ye browser tab-lock support nahi karta — doosra Kite tab band karo", "err");
        }
      });
    }
  } else {
    badge.textContent = "PAPER";
    badge.classList.remove("claim");
    badge.title = "";
  }
};

/* ================= toasts ================= */

/** Distinct setup names already used, newest first, for the pad's datalist. */
U.knownSetups = function () {
  const seen = new Set();
  for (const t of PD.state.trades) if (t.setup) seen.add(t.setup);
  for (const j of Object.values(PD.state.journal || {})) if (j.setup) seen.add(j.setup);
  return Array.from(seen).slice(0, 20);
};

/** A quote that hasn't ticked in a while shouldn't masquerade as live. */
U.STALE_MS = 30000;
U.isStale = (q) => !!q && q.ts > 0 && Date.now() - q.ts > U.STALE_MS;
U.staleFor = (q) => {
  const s = Math.round((Date.now() - q.ts) / 1000);
  return s < 90 ? `${s}s` : s < 5400 ? `${Math.round(s / 60)}m` : `${Math.round(s / 3600)}h`;
};

U.toast = function (msg, kind = "") {
  const wrap = U.$("#pd-toasts");
  if (!wrap) return;
  const t = document.createElement("div");
  t.className = `pd-toast ${kind}`;
  t.textContent = msg;
  wrap.appendChild(t);
  // Replay pe events fast-forward me aate hain — toasts ko zyada der tikao.
  const replaying = PD.R && PD.R.active;
  setTimeout(() => t.remove(), replaying ? 9000 : 4200);
  while (wrap.children.length > (replaying ? 5 : 3)) wrap.firstChild.remove();
};

/* ---------- market reads feed: toasts vanish, this list doesn't ----------
 *
 * Field report: in replay at 10–20× the read-toasts flash past in seconds.
 * Every market read now ALSO lands here with its clock time — the replay
 * clock during a replay (Date.now is virtual then), wall time live — and
 * stays reviewable even after the replay exits. In-memory, session-only. */

U.reads = [];

/** The tape's state RIGHT NOW, as a compact suffix every read carries —
 * so a read is never a bare claim, it arrives with the numbers it must be
 * judged against. Parts that do not exist are simply not said. */
U.tapeCtx = function () {
  const bits = [];
  try {
    const key = U.primaryKey();
    const fs = key && PD.F && PD.F.s ? PD.F.s[key] : null;
    if (fs && fs.vpHist && fs.vpHist.length)
      bits.push("VPIN " + (fs.vpPct == null ? "~" + fs.vpHist.length + "bkt" : fs.vpPct + "%"));
    const tp = PD.T && PD.T.last;
    if (tp && tp.iv) {
      const d = (tp.iv.n - tp.iv.o) * 100;
      bits.push("IV " + (d >= 0 ? "+" : "") + d.toFixed(1));
    }
    if (tp && tp.tax && tp.tax.now != null) bits.push("tax " + Math.round(tp.tax.now * 100) + "%");
    const tr = PD.C && PD.C.trendOi ? PD.C.trendOi() : null;
    if (tr) bits.push("OI " + (tr.strength >= 0 ? "+" : "") + tr.strength + "%");
  } catch (e) { /* context must never cost the read */ }
  return bits.length ? "  [" + bits.join(" · ") + "]" : "";
};

U.pushRead = function (msg, kind) {
  const inReplay = !!(PD.R && PD.R.active);
  /* PRE-OPEN GATE (1.22.4). The 06:40 "OI -30.11% in 10m" read was the
   * overnight baseline reset talking, not the market — OI deltas and CVD
   * before 09:15 are bookkeeping, and a read feed that speaks garbage at
   * dawn teaches the reader to ignore it at noon. Replay keeps its own
   * (virtual) clock and is not gated here. */
  if (!inReplay) {
    const m = PD.istMinutes();
    if (m < 9 * 60 + 15 || m > 15 * 60 + 30) return;
    /* Live reads carry the live tape context. A REPLAY read must NOT —
     * PD.T/PD.C are today's live state and would leak into a replayed
     * day's story (same rule trendOi's freshness check enforces). */
    msg += U.tapeCtx();
  }
  U.reads.push({ ts: Date.now(), msg, kind: kind || "", replay: inReplay });
  if (U.reads.length > 80) U.reads.shift();
  U.toast(msg, kind);
  U.renderReads();
};

U.renderReads = function () {
  const el = U.$("#pd-reads");
  if (!el) return;
  if (!U.reads.length) return;
  el.className = "";
  el.innerHTML = U.reads
    .slice()
    .reverse()
    .slice(0, 40)
    .map((r) => {
      const t = new Date(r.ts + 5.5 * 3600000).toISOString().slice(11, 19);
      const cls = r.kind === "good" ? "up" : r.kind === "err" ? "down" : "";
      return `<div class="pd-line" style="align-items:flex-start">
        <label style="flex:0 0 78px;font-variant-numeric:tabular-nums">${t}${r.replay ? ' <span class="pd-tag NRML" style="font-size:8px">RPLY</span>' : ""}</label>
        <span class="${cls}" style="flex:1">${PD.esc(r.msg)}</span></div>`;
    })
    .join("");
};

/* ================= search ================= */

U.doSearch = async function (q) {
  const box = U.$("#pd-results");
  if (String(q).trim().length < 2) return U.clearResults();

  // The NSE + NFO dumps are several MB. The first search downloads and parses
  // them, which is a few seconds of apparent nothing unless we say so.
  box.innerHTML = PD.Inst.ready()
    ? `<div class="pd-res dim">searching…</div>`
    : `<div class="pd-res dim">Loading the instrument list — the first search takes a few seconds. Later ones are instant.</div>`;

  try {
    U.searchRows = await PD.Inst.search(q, 40);
    U.searchSel = 0;
    U.paintResults();
  } catch (e) {
    box.innerHTML = `<div class="pd-res dim">Couldn't load the instrument list (${PD.esc(
      e.message
    )}). Check your connection and try again.</div>`;
    U.searchRows = [];
  }
};

U.paintResults = function () {
  const box = U.$("#pd-results");
  if (!U.searchRows.length) {
    box.innerHTML = `<div class="pd-res dim">No match</div>`;
    return;
  }
  box.innerHTML = U.searchRows
    .map((r, i) => {
      const meta = r.lot_size > 1 ? `${r.exchange} · lot ${r.lot_size}` : r.exchange;
      return `<div class="pd-res ${i === U.searchSel ? "sel" : ""}" data-i="${i}">
        <span class="sym">${PD.esc(r.tradingsymbol)}</span>
        <span class="meta">${PD.esc(meta)}</span>
      </div>`;
    })
    .join("");
  box.querySelectorAll(".pd-res[data-i]").forEach((el) =>
    el.addEventListener("click", () => U.pickResult(U.searchRows[+el.dataset.i]))
  );
};

U.clearResults = function () {
  const box = U.$("#pd-results");
  if (box) box.innerHTML = "";
  U.searchRows = [];
};

U.pickResult = function (r) {
  if (!r) return;
  U.addToWatchlist(r);
  U.$("#pd-search").value = "";
  U.clearResults();
};

U.addToWatchlist = function (r) {
  const key = `${r.exchange}:${r.tradingsymbol}`;
  if (PD.state.watchlist.some((w) => `${w.exchange}:${w.tradingsymbol}` === key)) {
    U.toast(`${r.tradingsymbol} is already on the watchlist`);
    return;
  }
  PD.state.watchlist.push({
    exchange: r.exchange,
    tradingsymbol: r.tradingsymbol,
    lot_size: r.lot_size || 1,
    instrument_type: r.instrument_type || "",
    name: r.name || "",
  });
  PD.Q.subscribe(key);
  PD.save();
  U.renderWatchlist();
  PD.Q.tick();
};

U.removeFromWatchlist = function (key) {
  PD.state.watchlist = PD.state.watchlist.filter(
    (w) => `${w.exchange}:${w.tradingsymbol}` !== key
  );
  PD.save();
  U.renderWatchlist();
};

/* ================= option chain ================= */

U.CHAIN_UNDERLYINGS = ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"];

U.renderChain = function (force) {
  const el = U.$("#pd-chain");
  if (!el || !PD.C) return;
  const now = Date.now();
  if (!force && now - (U._chainPaint || 0) < 1000) return; // 1s repaint cap
  U._chainPaint = now;

  /* DON'T DESTROY LIVE DOM (1.18.0).
   *
   * This function replaces el.innerHTML wholesale. With the chain tab open and
   * ticks arriving, that ran up to once a second — so the expiry <select> was
   * torn out and rebuilt while the user was using it, and opening the dropdown
   * closed it immediately. Same for a half-made text selection over the OI
   * numbers.
   *
   * A live repaint now defers whenever the user is actually interacting with
   * this pane. A `force` repaint (chain loaded / expiry changed) still goes
   * through, because that is a deliberate user action, not a tick. */
  if (!force) {
    const active = U.sr && U.sr.activeElement;
    if (active && el.contains(active)) return;          // typing or dropdown open
    try {
      const sel = U.sr.getSelection && U.sr.getSelection();
      if (sel && !sel.isCollapsed && sel.anchorNode && el.contains(sel.anchorNode)) return;
    } catch (e) { /* getSelection is not available in every shadow-root impl */ }
  }

  const a = PD.C.a;

  if (!a) {
    if (el.dataset.mode !== "form") {
      el.dataset.mode = "form";
      el.innerHTML = `
        <div class="pd-sec">
          <h4>Load an option chain</h4>
          <div style="display:flex;gap:6px">
            <input class="pd-input" id="pd-ch-und" list="pd-ch-list" placeholder="Underlying — NIFTY, BANKNIFTY, RELIANCE…"
                   autocomplete="off" spellcheck="false" style="flex:1">
            <datalist id="pd-ch-list">${U.CHAIN_UNDERLYINGS.map((u) => `<option value="${u}">`).join("")}</datalist>
            <button class="pd-btn buy" id="pd-ch-load" style="flex:0 0 auto;padding:0 14px">Load</button>
          </div>
          <div class="pd-note" style="margin-top:8px">
            ATM ke aas-paas ${PD.C.SPAN * 2 + 1} strikes (CE + PE) aapke apne Kite feed se live aayenge.
            ΔOI chain load karne ke time se count hota hai — subah jaldi load karoge to pura din ka change dikhega.
            OI walls aur max pain chart par bhi dikhenge.
          </div>
          <div class="pd-err" id="pd-ch-err"></div>
        </div>`;
      const go = async () => {
        const name = (U.$("#pd-ch-und").value || "").trim().toUpperCase();
        if (!name) return;
        U.$("#pd-ch-load").disabled = true;
        U.$("#pd-ch-err").textContent = "loading…";
        const r = await PD.C.load(name);
        if (!r.ok) {
          U.$("#pd-ch-load").disabled = false;
          U.$("#pd-ch-err").textContent = r.error || "failed";
        } else {
          el.dataset.mode = "";
          U.renderChain(true);
        }
      };
      U.$("#pd-ch-load").addEventListener("click", go);
      U.$("#pd-ch-und").addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
    }
    return;
  }

  el.dataset.mode = "chain";
  const rows = PD.C.rowsNow();
  const pcr = PD.C.pcr(rows);
  const maxPain = PD.C.maxPain(rows);
  const atmIv = PD.C.atmIv(rows);
  const atm = PD.C.atmStrike();
  const F = PD.C.anchor();
  const g = PD.C.portfolioGreeks();
  let maxOi = 1;
  for (const r of rows) maxOi = Math.max(maxOi, r.ce ? r.ce.oi : 0, r.pe ? r.pe.oi : 0);

  const oiTd = (leg, side) => {
    if (!leg) return "<td></td>";
    const pctW = Math.round((leg.oi / maxOi) * 100);
    const color = side === "ce" ? "rgba(239,83,80,.22)" : "rgba(38,166,154,.22)";
    const dir = side === "ce" ? "right" : "left";
    return `<td style="background:linear-gradient(to ${dir}, ${color} ${pctW}%, transparent ${pctW}%)">${PD.C.fmtOiLakh(leg.oi)}</td>`;
  };
  const doiTd = (leg) => {
    if (!leg) return "<td></td>";
    if (!leg.doi) return '<td class="dim">·</td>';
    return `<td><span class="${leg.doi > 0 ? "up" : "down"}">${leg.doi > 0 ? "+" : ""}${PD.C.fmtOiLakh(leg.doi)}</span></td>`;
  };
  const fmtPx = (v) => (v >= 1000 ? v.toFixed(1) : v.toFixed(2));
  const pxTd = (leg) =>
    leg
      ? `<td class="pd-ch-px" data-ts="${PD.esc(leg.tradingsymbol)}" data-lot="${leg.lot}" title="Click to trade (paper)">${leg.ltp > 0 ? fmtPx(leg.ltp) : "—"}</td>`
      : "<td></td>";
  const ivTd = (leg) => `<td class="dim">${leg && leg.iv > 0 ? leg.iv.toFixed(1) : "·"}</td>`;

  const trs = rows
    .map((r) => {
      const isAtm = r.strike === atm;
      return `<tr class="${isAtm ? "pd-ch-atm" : ""}">
        ${oiTd(r.ce, "ce")}${doiTd(r.ce)}${pxTd(r.ce)}${ivTd(r.ce)}
        <td class="pd-ch-k">${r.strike}</td>
        ${pxTd(r.pe)}${ivTd(r.pe)}${doiTd(r.pe)}${oiTd(r.pe, "pe")}
      </tr>`;
    })
    .join("");

  el.innerHTML = `
    <div style="display:flex;align-items:center;gap:6px;margin-bottom:7px">
      <span class="pd-sym" style="font-size:12px">${PD.esc(a.name)}</span>
      <select class="pd-select" id="pd-ch-exp" style="width:auto;flex:0 0 auto;padding:3px 6px;font-size:10.5px">
        ${a.expiries.slice(0, 8).map((e) => `<option value="${e}" ${e === a.expiry ? "selected" : ""}>${e}</option>`).join("")}
      </select>
      <span class="pd-sub">lot ${a.lot}</span>
      <span class="pd-spacer" style="flex:1"></span>
      <button class="pd-iconbtn" id="pd-ch-x" title="Unload chain">&times;</button>
    </div>
    <div class="pd-strip" style="grid-template-columns:repeat(4,1fr)">
      <div class="pd-cell"><div class="k">${a.futSymbol ? "Fut" : "Spot"}</div><div class="v">${F > 0 ? PD.inr(F) : "—"}</div></div>
      <div class="pd-cell"><div class="k">PCR</div><div class="v ${pcr >= 1 ? "up" : pcr > 0 ? "down" : ""}">${pcr || "—"}</div></div>
      <div class="pd-cell"><div class="k">Max pain</div><div class="v">${maxPain || "—"}</div></div>
      <div class="pd-cell"><div class="k">ATM IV</div><div class="v">${atmIv ? atmIv + "%" : "—"}</div></div>
    </div>
    ${(() => {
      const tr = PD.C.trendOi();
      if (!tr) return '<div class="pd-sub" style="margin-bottom:7px">Trending OI: thodi der me — CE/PE OI ka change abhi collect ho raha hai…</div>';
      const pos = PD.clamp(tr.strength, -100, 100);
      const tone = tr.label === "bullish" ? "up" : tr.label === "bearish" ? "down" : "dim";
      const kya =
        tr.label === "bullish"
          ? "PUTS zyada likhe ja rahe hain — neeche support ban raha hai (bullish)"
          : tr.label === "bearish"
            ? "CALLS zyada likhe ja rahe hain — upar dhakkan lag raha hai (bearish)"
            : "CE/PE writing barabar hai — koi clear zor nahi";
      return `
      <div class="pd-sec" style="margin-bottom:8px">
        <h4>Trending OI (${tr.spanMin}m)</h4>
        <div class="pd-oimeter"><div class="pd-oimeter-mid"></div>
          <div class="pd-oimeter-needle" style="left:calc(50% + ${pos / 2}% - 2px)"></div>
        </div>
        <div style="display:flex;justify-content:space-between;font-size:9px" class="dim">
          <span>&#8592; bearish (call writing)</span><span>bullish (put writing) &#8594;</span>
        </div>
        <div class="pd-sub" style="margin-top:4px">
          <span class="${tone}" style="font-weight:700">${tr.label.toUpperCase()} ${tr.strength > 0 ? "+" : ""}${tr.strength}%</span>
          · CE OI ${tr.dCe >= 0 ? "+" : ""}${PD.C.fmtOiLakh(tr.dCe)} vs PE OI ${tr.dPe >= 0 ? "+" : ""}${PD.C.fmtOiLakh(tr.dPe)} — ${kya}
        </div>
      </div>`;
    })()}
    ${g && g.legs
      ? `<div class="pd-note" style="margin-bottom:7px">Portfolio Greeks (${g.legs} leg${g.legs > 1 ? "s" : ""}):
           <b>Δ ${g.delta.toFixed(1)}</b> · Γ ${g.gamma.toFixed(4)} · θ ${PD.inr(g.theta)}/day · vega ${PD.inr(g.vega)}</div>`
      : ""}
    <table class="pd-tbl pd-ch-tbl">
      <thead><tr>
        <th>OI</th><th>ΔOI</th><th>CE</th><th>IV</th>
        <th style="text-align:center">Strike</th>
        <th>PE</th><th>IV</th><th>ΔOI</th><th>OI</th>
      </tr></thead>
      <tbody>${trs}</tbody>
    </table>
    <div class="pd-sub" style="margin-top:6px;text-align:center">ΔOI since ${new Date(a.loadedAt).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" })} · click a premium to trade it</div>`;

  U.$("#pd-ch-x").addEventListener("click", () => {
    PD.C.unload();
    el.dataset.mode = "";
    U.renderChain(true);
  });
  U.$("#pd-ch-exp").addEventListener("change", async (e) => {
    await PD.C.load(a.name, e.target.value);
    U.renderChain(true);
  });
  el.querySelectorAll(".pd-ch-px").forEach((td) => {
    td.addEventListener("click", () => {
      const ts = td.dataset.ts;
      if (!ts) return;
      U.openPad(
        {
          exchange: "NFO",
          tradingsymbol: ts,
          lot_size: PD.num(td.dataset.lot, a.lot),
          instrument_type: /CE$/.test(ts) ? "CE" : "PE",
        },
        "BUY"
      );
    });
  });
};

/* ================= session replay ================= */

U.fmtReplayClock = function (ms) {
  const d = new Date(ms + 5.5 * 3600000);
  const p = (n) => String(n).padStart(2, "0");
  return `${p(d.getUTCHours())}:${p(d.getUTCMinutes())}:${p(d.getUTCSeconds())}`;
};

/* ---------- Band Rotation Auto-Pilot ---------- */

U.renderAuto = function () {
  const el = U.$("#pd-auto");
  if (!el || !PD.A) return;
  const cfg = PD.A.cfg();

  el.innerHTML = `
    <div class="pd-sec">
      <div style="display:flex;align-items:center;gap:8px">
        <h4 style="margin:0;flex:1">Band Rotation Auto-Pilot</h4>
        <button class="pd-btn ${cfg.on ? "sell" : "buy"}" id="pd-au-master" style="padding:4px 14px">${cfg.on ? "ON — band karo" : "OFF — chalu karo"}</button>
      </div>
      <div class="pd-note" style="margin-top:6px">
        <b>Rotation:</b> index FUT ke <b>−2σ/+2σ zone touch</b> + <b>verdict positive</b> (OI + CVD + day-type)
        → ATM CE/PE <b>1 lot</b> buy. Stop −3σ ke bahar, +1R pe breakeven, fir <b>σ-ladder trail</b> —
        exit doosre extreme band pe ya trail lage.<br>
        <b>⚡ Coil &amp; Blast:</b> price ghanto tak ±1σ ke andar sikuda rahe, fir σ phailte hue ±2σ tod de →
        entry <b>breakout ki direction</b> me, stop pivot (VWAP) pe, <b>koi target nahi</b> — ladder ke saath ride
        jab tak trail na pakde. Blast ke baad 45 min tak uske khilaaf band-fade block.
        14:45 ke baad fresh entry nahi; 15:15 pe sab square-off. Sab <b>paper trades</b> — asli order kabhi nahi.
      </div>
    </div>
    <div class="pd-sec">
      <h4>Setups</h4>
      <div style="display:flex;gap:14px;flex-wrap:wrap">
        <label class="pd-line" style="gap:6px;cursor:pointer"><input type="checkbox" data-auset="rotation" ${cfg.setups.rotation !== false ? "checked" : ""}> Rotation (band se wapsi)</label>
        <label class="pd-line" style="gap:6px;cursor:pointer"><input type="checkbox" data-auset="blast" ${cfg.setups.blast !== false ? "checked" : ""}> ⚡ Coil &amp; Blast (sikud ke phatna)</label>
      </div>
    </div>
    <div class="pd-sec">
      <h4>Indices</h4>
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        ${["NIFTY", "BANKNIFTY", "SENSEX"].map((n) => `
          <label class="pd-line" style="gap:6px;cursor:pointer"><input type="checkbox" data-auidx="${n}" ${cfg.idx[n] ? "checked" : ""}> ${n}</label>`).join("")}
        <span class="pd-spacer" style="flex:1"></span>
        <label class="pd-line" style="gap:6px">max trades/din/index
          <input class="pd-input" id="pd-au-max" type="number" min="1" max="10" value="${PD.num(cfg.maxTrades, 4)}" style="width:52px;text-align:center"></label>
      </div>
      <div class="pd-sub" style="margin-top:5px">Signal FUT ke bands se aata hai — <b>teeno FUT marketwatch me rakho</b> taaki stream milti rahe. Replay me auto-pilot FUT hi trade karta hai (option ka data recording me nahi hota) — wahi aapka backtest hai.</div>
    </div>
    <div class="pd-sec"><h4>Abhi kya chal raha hai</h4><div id="pd-au-live"></div></div>
    <div class="pd-sec"><h4>Aaj ka auto log</h4><div id="pd-au-log"></div></div>`;

  U.$("#pd-au-master").addEventListener("click", () => {
    cfg.on = !cfg.on;
    PD.save();
    U.toast(cfg.on
      ? "Auto-pilot ON — ab zone + verdict milte hi paper trade khud lagega"
      : "Auto-pilot OFF — koi nayi auto entry nahi (khuli position manage hoti rahegi)", cfg.on ? "good" : "warn");
    U.renderAuto();
  });
  el.querySelectorAll("[data-auidx]").forEach((c) =>
    c.addEventListener("change", () => { cfg.idx[c.dataset.auidx] = c.checked; PD.save(); })
  );
  el.querySelectorAll("[data-auset]").forEach((c) =>
    c.addEventListener("change", () => { cfg.setups[c.dataset.auset] = c.checked; PD.save(); })
  );
  U.$("#pd-au-max").addEventListener("change", () => {
    cfg.maxTrades = PD.clamp(PD.num(U.$("#pd-au-max").value, 4), 1, 10);
    PD.save();
  });
  U.renderAutoLive();
};

/** The live half of the Auto tab — cheap enough to run on every quote batch. */
U.renderAutoLive = function () {
  const live = U.$("#pd-au-live"), logEl = U.$("#pd-au-log");
  if (!live || !PD.A) return;
  const cfg = PD.A.cfg();

  const rows = [];
  for (const n of ["NIFTY", "BANKNIFTY", "SENSEX"]) {
    if (!cfg.idx[n]) continue;
    const st = PD.A.s[n];
    const p = st && st.pos;
    if (p) {
      const q = PD.Q.cache[p.legKey];
      const prem = PD.num(q && q.ltp, p.entryPrem);
      const pnl = (prem - p.entryPrem) * p.qty * (PD.R && PD.R.active && p.dir === -1 ? -1 : 1);
      const und = PD.Q.cache[p.undKey];
      rows.push(`
        <div class="pd-row">
          <div class="col grow">
            <div class="pd-sym">${PD.esc(p.sym)} <span class="pd-tag ${p.dir === 1 ? "MIS" : "NRML"}">${p.mode === "blast" ? "⚡ BLAST" : "ROTATION"} ${p.dir === 1 ? "▲" : "▼"}</span>${p.be ? ' <span class="pd-tag CNC">FREE</span>' : ""}</div>
            <div class="pd-sub">entry ${p.entryPrem.toFixed(2)} → ab ${prem.toFixed(2)} · und ${und ? und.ltp.toFixed(1) : "—"} · trail-stop ${p.sl.toFixed(1)} (und)</div>
          </div>
          <div class="col" style="text-align:right">
            <div class="${pnl >= 0 ? "up" : "down"}" style="font-variant-numeric:tabular-nums;font-weight:600">${PD.inr(pnl)}</div>
            <div class="pd-sub">${st.trades}/${PD.num(cfg.maxTrades, 4)} trades</div>
          </div>
        </div>`);
    } else {
      rows.push(`
        <div class="pd-line"><label>${n}</label>
          <span class="pd-sub">${cfg.on ? "zone touch ka intezaar…" : "auto OFF"} · ${st ? st.trades : 0}/${PD.num(cfg.maxTrades, 4)} trades</span></div>`);
    }
  }
  live.innerHTML = rows.join("") || '<div class="pd-empty">koi index chuna nahi</div>';

  /* REFUSAL LEDGER (1.18.0). The trades NOT taken are where the validated edge
   * actually lives, so they get a scoreboard rather than a buried log line. */
  const totals = {};
  let total = 0;
  for (const n of ["NIFTY", "BANKNIFTY", "SENSEX"]) {
    const st = PD.A.s[n];
    if (!st || !st.refusalBy) continue;
    for (const [code, n2] of Object.entries(st.refusalBy)) {
      totals[code] = PD.num(totals[code]) + n2;
      total += n2;
    }
  }
  const NAMES = {
    "depth-extreme": "3σ+ (band toota)",
    "depth-stretched": "pocket se gehra",
    "depth-shallow": "pocket tak nahi aaya",
    late: "cutoff ke baad",
    dte: "expiry paas",
  };
  const ledger = Object.entries(totals)
    .sort((a, b) => b[1] - a[1])
    .map(([c, n]) => `<span class="pd-refusal">${PD.esc(NAMES[c] || c)} × ${n}</span>`)
    .join("");
  live.insertAdjacentHTML("beforeend", total
    ? `<div class="pd-sec" style="margin:8px 0 0">
         <h4>Aaj mana kiya <span class="pd-sub">${total} trade — yahi discipline hai, yahi edge hai</span></h4>
         <div class="pd-ledger">${ledger}</div>
       </div>`
    : `<div class="pd-sub dim" style="margin-top:8px">Abhi koi refusal nahi. Pocket ke bahar touch aayega to yahan wajah ke saath ginti dikhegi.</div>`);

  if (logEl) {
    const log = (cfg.log || []).slice().reverse().slice(0, 30);
    logEl.innerHTML = log.length
      ? log.map((e) => {
          const t = new Date(e.ts + 5.5 * 3600000).toISOString().slice(11, 16);
          const cls = e.kind === "entry" ? "up" : e.kind === "exit" ? (e.pnl >= 0 ? "up" : "down") : "";
          return `<div class="pd-line"><label style="flex:0 0 34px">${t}</label><span class="${cls}" style="flex:1">${PD.esc(e.msg)}</span></div>`;
        }).join("")
      : '<div class="pd-empty">Abhi koi auto activity nahi. ON karo aur zone touch hone do — har entry/skip yahan wajah ke saath likha milega.</div>';
  }
};

U.renderReplay = async function () {
  const el = U.$("#pd-replay");
  if (!el || !PD.R) return;

  if (PD.R.active) {
    const s = PD.R.sessionSummary();
    el.innerHTML = `
      <div class="pd-warn" style="margin-bottom:8px">
        <b>${PD.esc(PD.R.rec ? PD.R.rec.day : "")} ka replay chal raha hai</b> — upar wali floating bar se control karo.
        Aapka asli paper account side me safe hai; exit karte hi wapas mil jayega.
      </div>
      <div class="pd-strip" style="grid-template-columns:repeat(3,1fr)">
        <div class="pd-cell"><div class="k">Clock</div><div class="v" id="pd-rpa-clock">${U.fmtReplayClock(PD.R.virtual)}</div></div>
        <div class="pd-cell"><div class="k">Trades</div><div class="v" id="pd-rpa-trades">${s.trades}</div></div>
        <div class="pd-cell"><div class="k">Session P&L</div><div class="v ${s.pnl >= 0 ? "up" : "down"}" id="pd-rpa-pnl">${PD.inr(s.pnl)}</div></div>
      </div>
      <button class="pd-btn sell" id="pd-rp-exit" style="width:100%;padding:8px">Exit replay</button>`;
    U.$("#pd-rp-exit").addEventListener("click", () => PD.R.exit());
    return;
  }

  // Recorder status + recordings list.
  const recToday = PD.R.bufDay
    ? `recording <b>${Object.keys(PD.R.buf).length}</b> instrument(s) · ${PD.R.sampleCount().toLocaleString("en-IN")} samples · ${PD.R.bookmarks.length} zone bookmark(s)`
    : PD.readonly
      ? "recorder engine-leader tab pe chalta hai"
      : "recorder abhi idle hai — market hours me apne aap record shuru ho jayega";
  el.innerHTML = `
    <div class="pd-sec">
      <h4>Recorder</h4>
      <div class="pd-note">${recToday}. Neeche ke recorded din 1×–20× speed pe dobara trade kar sakte ho; 1× pe session asli raftar se chalta hai — 1-minute candle poora ek minute leti hai.</div>
    </div>
    <div class="pd-sec">
      <h4>Import a past day from chart history</h4>
      <div style="display:flex;gap:6px">
        <input class="pd-input" id="pd-rp-sym" list="pd-rp-symlist" placeholder="Instrument" autocomplete="off" spellcheck="false" style="flex:1.4">
        <datalist id="pd-rp-symlist">${(PD.state.watchlist || [])
          .map((w) => `<option value="${PD.esc(w.exchange + ":" + w.tradingsymbol)}">`)
          .join("")}</datalist>
        <input class="pd-input" id="pd-rp-date" type="date" style="flex:1">
        <button class="pd-btn buy" id="pd-rp-import" style="flex:0 0 auto;padding:0 12px">Fetch</button>
        <button class="pd-btn ghost" id="pd-rp-chartimp" style="flex:0 0 auto;padding:0 10px" title="Jo ChartIQ chart abhi khula hai, usi ke loaded data se din import karo — koi network call nahi">Chart se</button>
      </div>
      <div class="pd-sub" style="margin-top:5px">Ye 1-minute candles se banta hai isliye <b>COARSE</b> mark hota hai: fills aur order-flow andaaza hain, exact nahi. Live-record hue din bilkul exact hote hain.
      <b>Chart se</b> = jo chart khula hai uske andar ka data seedha padh leta hai (network hi nahi lagta) — chart pe jo din dikh rahe hain, sab import ho jate hain. Chart 1m pe na ho to khud 1m kar leta hai.</div>
      <div class="pd-err" id="pd-rp-imperr"></div>
    </div>
    <div class="pd-sec"><h4>Recorded sessions</h4><div id="pd-rp-list" class="pd-empty">loading…</div></div>
    <div class="pd-sec"><h4>Past practice runs</h4><div id="pd-rp-log" class="pd-empty">—</div></div>`;

  // Sensible defaults: first F&O watchlist row + the last weekday.
  const symIn = U.$("#pd-rp-sym"), dateIn = U.$("#pd-rp-date");
  const wl = PD.state.watchlist || [];
  const fav = wl.find((w) => w.exchange === "NFO") || wl[0];
  if (fav) symIn.value = `${fav.exchange}:${fav.tradingsymbol}`;
  {
    const d = new Date();
    do { d.setDate(d.getDate() - 1); } while (d.getDay() === 0 || d.getDay() === 6);
    dateIn.value = d.toISOString().slice(0, 10);
    dateIn.max = new Date().toISOString().slice(0, 10);
  }
  U.$("#pd-rp-import").addEventListener("click", async () => {
    const btn = U.$("#pd-rp-import"), err = U.$("#pd-rp-imperr");
    btn.disabled = true;
    err.textContent = "fetching candles…";
    const r = await PD.R.importDay((symIn.value || "").trim().toUpperCase(), dateIn.value);
    btn.disabled = false;
    if (!r.ok) { err.textContent = r.error; return; }
    err.textContent = "";
    U.toast(`${r.day} imported — ${r.samples.toLocaleString("en-IN")} steps, ${r.bookmarks} zone bookmark(s)`, "good");
    U.renderReplay();
  });
  U.$("#pd-rp-chartimp").addEventListener("click", async () => {
    const btn = U.$("#pd-rp-chartimp"), err = U.$("#pd-rp-imperr");
    btn.disabled = true;
    err.textContent = "chart se padh raha hu… (1m pe na ho to pehle timeframe badlega)";
    const r = await PD.R.importFromChart();
    btn.disabled = false;
    if (!r.ok) { err.textContent = r.error; return; }
    err.textContent = "";
    const okDays = r.days.filter((d) => d.ok);
    U.toast(
      `${r.key.split(":")[1] || r.key}: ${okDays.length} din chart se import — ${okDays.map((d) => d.day).join(", ")}`,
      "good"
    );
    U.renderReplay();
  });

  let recs = [];
  try { recs = await PD.R.listRecordings(); } catch (e) { /* ignore */ }
  const list = U.$("#pd-rp-list");
  if (!list) return;
  if (!recs.length) {
    list.textContent = "Abhi kuch record nahi hua. Market session ke dauran ek Kite tab khula chhodo — din yahan apne aap aa jayega.";
  } else {
    list.className = "";
    list.innerHTML = recs
      .map(
        (r) => `
      <div class="pd-row">
        <div class="col grow">
          <div class="pd-sym">${PD.esc(r.day)}${r.coarse ? ' <span class="pd-tag NRML" title="Built from 1-minute candles — fills and flow are approximate">COARSE</span>' : ""}</div>
          <div class="pd-sub">${r.keys.map((k) => PD.esc(k.split(":")[1] || k)).join(", ")} · ${r.samples.toLocaleString("en-IN")} samples · ${r.bookmarks} bookmark(s)</div>
        </div>
        <button class="pd-btn buy" data-play="${PD.esc(r.day)}">Replay</button>
        <button class="pd-iconbtn" data-del="${PD.esc(r.day)}" title="Delete recording">&times;</button>
      </div>`
      )
      .join("");
    list.querySelectorAll("[data-play]").forEach((b) =>
      b.addEventListener("click", async () => {
        b.disabled = true;
        const r = await PD.R.start(b.dataset.play);
        if (!r.ok) { U.toast(r.error, "err"); b.disabled = false; }
      })
    );
    list.querySelectorAll("[data-del]").forEach((b) =>
      b.addEventListener("click", async () => {
        await PD.R.deleteRecording(b.dataset.del);
        U.renderReplay();
      })
    );
  }

  try {
    const got = await chrome.storage.local.get(PD.R.RLOG);
    const log = Array.isArray(got[PD.R.RLOG]) ? got[PD.R.RLOG].slice(0, 5) : [];
    const lg = U.$("#pd-rp-log");
    if (lg && log.length) {
      lg.className = "";
      lg.innerHTML = log
        .map(
          (x) => `<div class="pd-line"><label>${PD.esc(x.day)} — ${x.trades} trade(s)</label>
            <span class="${x.pnl >= 0 ? "up" : "down"}" style="font-variant-numeric:tabular-nums">${PD.inr(x.pnl)}</span></div>`
        )
        .join("");
    }
  } catch (e) { /* ignore */ }
};

/* ---------- floating control strip ---------- */

U.showReplayStrip = function () {
  U.hideReplayStrip();
  const rec = PD.R.rec;
  if (!rec) return;
  const strip = document.createElement("div");
  strip.className = "pd-rstrip";
  strip.innerHTML = `
    <button class="pd-rs-play" id="pd-rs-play" title="Play / pause">&#10074;&#10074;</button>
    <div class="pd-rs-speeds">${PD.R.SPEEDS.map((s) => `<button data-speed="${s}" class="${s === PD.R.speed ? "on" : ""}">${s}×</button>`).join("")}</div>
    <button class="pd-rs-bm" id="pd-rs-prev" title="Previous zone touch">&#9198;</button>
    <input type="range" id="pd-rs-seek" min="${rec.t0}" max="${rec.t1}" value="${PD.R.virtual}" step="1000">
    <button class="pd-rs-bm" id="pd-rs-next" title="Next zone touch">&#9197;</button>
    <div class="pd-rs-clock"><b id="pd-rs-time">${U.fmtReplayClock(PD.R.virtual)}</b><span id="pd-rs-pnl">₹0</span></div>
    <button class="pd-rs-exit" id="pd-rs-exit" title="Exit replay">exit &times;</button>`;
  U.sr.appendChild(strip);
  U.rstrip = strip;

  /* Draggable, panel ki tarah — grab kahin bhi karo jahan button/slider nahi
   * hai. Position yaad rehti hai; double-click se wapas center. */
  U._restoreStripPos(strip);
  let drag = null;
  const onMove = (e) => {
    if (!drag) return;
    const x = PD.clamp(e.clientX - drag.dx, 4, window.innerWidth - strip.offsetWidth - 4);
    const y = PD.clamp(e.clientY - drag.dy, 4, window.innerHeight - strip.offsetHeight - 4);
    strip.style.left = x + "px";
    strip.style.top = y + "px";
    strip.style.transform = "none";
  };
  const onUp = () => {
    if (!drag) return;
    drag = null;
    strip.style.cursor = "grab";
    try {
      localStorage.setItem("pd_rstrip_geo", JSON.stringify({
        x: parseInt(strip.style.left, 10), y: parseInt(strip.style.top, 10),
      }));
    } catch (e) { /* ignore */ }
  };
  strip.addEventListener("mousedown", (e) => {
    if (e.target.closest("button, input")) return; // controls stay controls
    const r = strip.getBoundingClientRect();
    drag = { dx: e.clientX - r.left, dy: e.clientY - r.top };
    strip.style.cursor = "grabbing";
    e.preventDefault();
  });
  strip.addEventListener("dblclick", (e) => {
    if (e.target.closest("button, input")) return;
    strip.style.left = "50%";
    strip.style.top = "60px";
    strip.style.transform = "translateX(-50%)";
    try { localStorage.removeItem("pd_rstrip_geo"); } catch (e2) { /* ignore */ }
  });
  document.addEventListener("mousemove", onMove);
  document.addEventListener("mouseup", onUp);
  U._stripCleanup = () => {
    document.removeEventListener("mousemove", onMove);
    document.removeEventListener("mouseup", onUp);
  };

  const q = (s) => strip.querySelector(s);
  q("#pd-rs-play").addEventListener("click", () => {
    PD.R.toggle();
    q("#pd-rs-play").innerHTML = PD.R.playing ? "&#10074;&#10074;" : "&#9654;";
  });
  strip.querySelectorAll("[data-speed]").forEach((b) =>
    b.addEventListener("click", () => {
      PD.R.setSpeed(parseInt(b.dataset.speed, 10));
      strip.querySelectorAll("[data-speed]").forEach((x) => x.classList.toggle("on", x === b));
    })
  );
  q("#pd-rs-seek").addEventListener("input", (e) => PD.R.seek(parseInt(e.target.value, 10)));
  q("#pd-rs-prev").addEventListener("click", () => PD.R.jumpBookmark(-1));
  q("#pd-rs-next").addEventListener("click", () => PD.R.jumpBookmark(1));
  q("#pd-rs-exit").addEventListener("click", () => PD.R.exit());
};

U.hideReplayStrip = function () {
  if (U._stripCleanup) { U._stripCleanup(); U._stripCleanup = null; }
  if (U.rstrip) { U.rstrip.remove(); U.rstrip = null; }
};

/** Saved strip position, clamped so a stored spot from a bigger screen can't
 * park the bar off-screen. */
U._restoreStripPos = function (strip) {
  try {
    const g = JSON.parse(localStorage.getItem("pd_rstrip_geo") || "null");
    if (!g || !Number.isFinite(g.x) || !Number.isFinite(g.y)) return;
    strip.style.left = PD.clamp(g.x, 4, Math.max(4, window.innerWidth - 320)) + "px";
    strip.style.top = PD.clamp(g.y, 4, Math.max(4, window.innerHeight - 60)) + "px";
    strip.style.transform = "none";
  } catch (e) { /* ignore */ }
};

U.updateReplayStrip = function () {
  if (!U.rstrip || !PD.R.active) return;
  const now = Date.now();
  if (now - (U._rsPaint || 0) < 200 && PD.R.playing) return;
  U._rsPaint = now;
  const t = U.rstrip.querySelector("#pd-rs-time");
  if (t) t.textContent = U.fmtReplayClock(PD.R.virtual);
  const sk = U.rstrip.querySelector("#pd-rs-seek");
  if (sk && document.activeElement !== sk) sk.value = String(Math.floor(PD.R.virtual));
  const pnl = U.rstrip.querySelector("#pd-rs-pnl");
  if (pnl) {
    const s = PD.R.sessionSummary();
    pnl.textContent = PD.inr(s.pnl);
    pnl.className = s.pnl >= 0 ? "up" : "down";
    // The Replay tab shows the same numbers — keep them moving too.
    const c = U.$("#pd-rpa-clock"), tr = U.$("#pd-rpa-trades"), pp = U.$("#pd-rpa-pnl");
    if (c) c.textContent = U.fmtReplayClock(PD.R.virtual);
    if (tr) tr.textContent = String(s.trades);
    if (pp) { pp.textContent = PD.inr(s.pnl); pp.className = "v " + (s.pnl >= 0 ? "up" : "down"); }
  }
};

/* ================= render ================= */

/* ================= self-check UI =================
 *
 * The popup's diagnostics have found every serious field bug in this project,
 * but they were only reachable from the toolbar — outside the page, inside a
 * <details> nobody opens until something is already wrong. 1.18.0 puts a live
 * health chip in the panel footer so a problem ANNOUNCES itself, and the full
 * report is one click away with the same copy-to-clipboard text the popup
 * produces.
 */

U.renderHealth = function () {
  const chip = U.$("#pd-health"), txt = U.$("#pd-health-txt");
  if (!chip || !PD.DIAG) return;
  let list;
  try { list = PD.DIAG.run(); } catch (e) { return; }
  const c = PD.DIAG.counts(list);
  const worst = PD.DIAG.worst(list);
  chip.className = "pd-health " + (worst === "ok" ? "" : worst);
  txt.textContent = c.bad ? `${c.bad} problem` : c.warn ? `${c.warn} warning` : "all ok";
  chip.title = (c.bad || c.warn)
    ? list.filter((x) => x.level !== "ok").map((x) => x.title).join(" · ")
    : "Sab theek — click for the full self-check";
};

U.openDiag = async function () {
  if (!PD.DIAG) return;
  await PD.DIAG.refreshAsync();
  const paint = () => {
    const list = PD.DIAG.run();
    const c = PD.DIAG.counts(list);
    const order = { bad: 0, warn: 1, ok: 2 };
    const rows = list
      .slice()
      .sort((a, b) => order[a.level] - order[b.level])
      .map((x) => `
        <div class="pd-check ${x.level}">
          <div class="body">
            <div class="t">${PD.esc(x.title)}</div>
            ${x.detail ? `<div class="d">${PD.esc(x.detail)}</div>` : ""}
            ${x.fix ? `<div class="f"><b>Karo:</b> ${PD.esc(x.fix)}</div>` : ""}
          </div>
        </div>`)
      .join("");

    U.$("#pd-card").innerHTML = `
      <div class="pd-card-head">
        <div style="flex:1">
          <div class="pd-sym" style="font-size:12px">Self-check</div>
          <div class="pd-sub">PaperDesk ${PD.VERSION} · ${PD.istClock()} IST</div>
        </div>
        <button class="pd-iconbtn" id="pd-dg-x">&times;</button>
      </div>
      <div class="pd-card-body">
        <div class="pd-diagsum">
          <span class="${c.bad ? "down" : "dim"}">${c.bad} problem</span>
          <span class="${c.warn ? "muted" : "dim"}">${c.warn} warning</span>
          <span class="dim">${c.ok} ok</span>
        </div>
        <div class="pd-diag">${rows}</div>
      </div>
      <div class="pd-card-foot">
        <button class="pd-btn ghost" id="pd-dg-copy" style="flex:1">Copy report</button>
        <button class="pd-btn ghost" id="pd-dg-probe" style="flex:0 0 auto" title="Read-only: poochta hai ki chart pe kaunse studies lage hain aur wo kaunse fields likhte hain">Probe studies</button>
        <button class="pd-btn ghost" id="pd-dg-again" style="flex:0 0 auto">Re-run</button>
        <button class="pd-btn buy" id="pd-dg-close" style="flex:0 0 auto">Band karo</button>
      </div>`;

    const bind = (id, fn) => {
      const b = U.$(id);
      if (b) b.addEventListener("click", fn);
    };
    bind("#pd-dg-x", U.closePad);
    bind("#pd-dg-close", U.closePad);
    bind("#pd-dg-again", async () => { await PD.DIAG.refreshAsync(); paint(); });
    bind("#pd-dg-probe", () => U.probeStudies());
    bind("#pd-dg-copy", async () => {
      const text = PD.DIAG.text();
      try {
        await navigator.clipboard.writeText(text);
        U.toast("Self-check copy ho gaya — chat me paste kar do", "good");
      } catch (e) {
        // Clipboard can be blocked in a content script; never lose the report,
        // show it in a selectable box instead of failing silently.
        U.$("#pd-card").innerHTML =
          `<div class="pd-card-head"><div class="pd-sym" style="flex:1">Self-check (select &amp; copy)</div>
             <button class="pd-iconbtn" id="pd-dg-x2">&times;</button></div>
           <div class="pd-card-body"><div class="pd-jrnl">
             <textarea readonly style="min-height:220px">${PD.esc(text)}</textarea></div></div>`;
        const x2 = U.$("#pd-dg-x2");
        if (x2) x2.addEventListener("click", U.closePad);
      }
    });
  };
  paint();
  U.$("#pd-modal").classList.add("open");
};

/* ---------- study probe ----------
 *
 * Asks the chart frame what studies are applied and what numeric fields they
 * write onto each bar. Read-only. This is the prerequisite for PaperDesk using
 * HER bands instead of its own accumulator: the dataSet field names are built
 * from the study's display name and output names, so they depend on her
 * settings and cannot be guessed.
 *
 * The formatter deliberately sorts the numeric fields by VALUE and prints the
 * gap between neighbours, because that is what makes the σ multipliers visible
 * at a glance — an evenly-spaced ladder with a half-sized first step means
 * 0.5/1.5/2.5, an even ladder from zero means 1/2/3.
 */
U.probeStudies = async function () {
  const card = U.$("#pd-card");
  if (!card) return;
  const body = card.querySelector(".pd-card-body");
  if (body) body.innerHTML = '<div class="pd-empty">Chart se pooch rahe hain… (chart tab khula hona chahiye)</div>';

  const res = await PD.R._chartRpc({ kind: "studies" }, 12000);
  const text = U.formatStudyProbe(res);

  card.innerHTML = `
    <div class="pd-card-head">
      <div style="flex:1;min-width:0">
        <div class="pd-sym" style="font-size:12px">Chart study probe</div>
        <div class="pd-sub">read-only · ye poora text copy karke chat me paste kar do</div>
      </div>
      <button class="pd-iconbtn" id="pd-sp-x">&times;</button>
    </div>
    <div class="pd-card-body pd-jrnl">
      <textarea id="pd-sp-out" readonly style="min-height:260px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:10.5px">${PD.esc(text)}</textarea>
    </div>
    <div class="pd-card-foot">
      <button class="pd-btn buy" id="pd-sp-copy" style="flex:1">Copy</button>
      <button class="pd-btn ghost" id="pd-sp-back" style="flex:0 0 auto">Back</button>
    </div>`;

  U.$("#pd-sp-x").addEventListener("click", U.closePad);
  U.$("#pd-sp-back").addEventListener("click", U.openDiag);
  U.$("#pd-sp-copy").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(text);
      U.toast("Probe copy ho gaya", "good");
    } catch (e) {
      // Clipboard blocked — the textarea above already holds it, so just say so.
      const ta = U.$("#pd-sp-out");
      if (ta && ta.select) { ta.select(); }
      U.toast("Clipboard band hai — upar se select karke copy karo", "err");
    }
  });
};

U.formatStudyProbe = function (res) {
  if (!res || res.ok === false) {
    return "PROBE FAILED\n" + ((res && res.error) || "no reply from the chart frame") +
      "\n\nCheck: is a ChartIQ chart open in this tab? (Kite's TradingView charts don't expose this.)";
  }
  const L = [];
  L.push(`PaperDesk ${PD.VERSION} — chart study probe`);
  L.push(`symbol       ${res.symbol || "?"}`);
  if (res.periodicity) {
    L.push(`periodicity  ${res.periodicity.period} × ${res.periodicity.interval} ${res.periodicity.timeUnit || ""}`.trim());
  }
  L.push(`bars loaded  ${res.barCount == null ? "?" : res.barCount}`);
  if (res.note) L.push(`notes        ${res.note}`);
  L.push("");

  L.push(`--- studies applied (${res.studies.length}) ---`);
  if (!res.studies.length) L.push("(none reported by stx.layout.studies)");
  for (const s of res.studies) {
    L.push(`\n[${s.id}]`);
    if (s.type) L.push(`  type    ${s.type}`);
    if (s.panel) L.push(`  panel   ${s.panel}`);
    if (s.inputs) L.push(`  inputs  ${JSON.stringify(s.inputs)}`);
    if (s.outputs) L.push(`  outputs ${JSON.stringify(s.outputs)}`);
    if (s.outputMap) L.push(`  fields  ${JSON.stringify(s.outputMap)}`);
  }

  L.push("");
  L.push(`--- price-scale fields on the last complete bar (${res.numericFields.length}) ---`);
  if (res.sampleBar) {
    L.push(`bar ${res.sampleBar.dt || "?"}  O ${res.sampleBar.Open} H ${res.sampleBar.High} L ${res.sampleBar.Low} C ${res.sampleBar.Close}`);
    L.push("");
  }
  // Sorted high -> low with the gap to the next line: a band ladder becomes
  // obvious, and so do its multipliers.
  let prev = null;
  for (const f of res.numericFields) {
    const gap = prev == null ? "" : `   Δ ${(prev - f.value).toFixed(2)}`;
    // Show the cleaned name; append the escaped form when the real key hides
    // zero-width characters, because THAT is the string the code must index by.
    const nm = f.hidden ? `${f.label}   [raw key: ${f.escaped}]` : (f.label || f.field);
    L.push(`  ${String(f.value).padStart(12)}  ${nm}${gap}`);
    prev = f.value;
  }
  if ((res.otherFields || []).length) {
    L.push("");
    L.push(`--- other numeric fields (${res.otherFields.length}) ---`);
    for (const f of res.otherFields) {
      const nm = f.hidden ? `${f.label}   [raw key: ${f.escaped}]` : (f.label || f.field);
      L.push(`  ${String(f.value).padStart(12)}  ${nm}`);
    }
  }
  if (res.zeroWidthSeen) {
    L.push("");
    L.push("NOTE: some field names contain zero-width characters (shown as \\u200b).");
    L.push("They are part of the real key — code must index with them, not without.");
  }
  L.push("");
  L.push("(sorted by value; Δ is the gap to the line above — even gaps with a");
  L.push(" half-size first step means 0.5/1.5/2.5σ, even from zero means 1/2/3σ)");
  return L.join("\n");
};

/* ================= state bar =================
 *
 * Answers, in reading order: what is the market doing, may I act, how much of
 * my budget is spent, how much day is left. Money comes last and is optional.
 *
 * PRIMARY INSTRUMENT: whichever index future the panel should be speaking
 * about. Priority is (1) an open position's underlying, (2) the first index
 * future on the watchlist, (3) the first watchlist row. Without this the bar
 * would have to pick arbitrarily and would contradict itself as rows change.
 */

U.primaryKey = function () {
  const live = Object.values(PD.state.positions || {}).filter((p) => p.qty !== 0);
  for (const p of live) {
    const k = `${p.exchange}:${p.tradingsymbol}`;
    if (PD.A && PD.A.indexOfKey && PD.A.indexOfKey(k)) return k;
  }
  const wl = PD.state.watchlist || [];
  const fut = wl.find((w) => /FUT$/.test(String(w.tradingsymbol).toUpperCase()));
  if (fut) return `${fut.exchange}:${fut.tradingsymbol}`;
  if (live.length) return `${live[0].exchange}:${live[0].tradingsymbol}`;
  return wl.length ? `${wl[0].exchange}:${wl[0].tradingsymbol}` : null;
};

/** Trades taken today across the auto-pilot AND manual entries. */
U.tradesToday = function () {
  const cut = PD.sessionCut();
  const seen = new Set();
  let n = 0;
  for (const t of PD.state.trades || []) {
    if (t.ts < cut) continue;
    // Count entries, not fills: an exit is not a new decision.
    const key = `${t.exchange}:${t.tradingsymbol}`;
    if (String(t.note || "").includes("expiry")) continue;
    if (!seen.has(key)) { seen.add(key); n++; }
  }
  return n;
};

U.renderState = function () {
  const el = U.$("#pd-state");
  if (!el) return;

  const key = U.primaryKey();
  const s = PD.state.settings || {};
  const mins = PD.istMinutes();
  const clock = PD.istClock();

  let z = null, r = null, gate = null, depth = "—", idx = null, dte = null;
  if (key && PD.B) {
    r = PD.B.read(key);
    idx = PD.A && PD.A.indexOfKey ? PD.A.indexOfKey(key) : null;
    if (r.ready) {
      z = r.z;
      gate = PD.B.pocketGate(key, z <= 0 ? "buy" : "sell", z, { setup: "rotation", idx });
      depth = gate.depth;
      dte = gate.dte;
    }
  }
  if (dte == null && idx) dte = PD.dteForIndex(idx);

  // ---- verdict: the largest text in the panel ----
  let tone = "wait", label = "WAITING", why = "";
  if (!key) {
    label = "NO INSTRUMENT"; why = "Watchlist me index FUT add karo — signal wahin se banta hai";
  } else if (!r || !r.ready) {
    label = "σ WARMING UP";
    why = r && r.reason === "warming up"
      ? `bands ban rahe hain (${r.ticks || 0} ticks) — tab tak koi verdict nahi`
      : "VWAP abhi nahi aaya";
  } else if (Math.abs(z) < PD.num(s.pocketMin, 2)) {
    label = "NO SETUP"; tone = "wait";
    why = `${z >= 0 ? "+" : ""}${z.toFixed(2)}σ — band tak aaya hi nahi, baith jao`;
  } else if (gate && gate.ok) {
    label = z <= 0 ? "POCKET · BUY side" : "POCKET · SELL side";
    tone = "go";
    why = `${z >= 0 ? "+" : ""}${z.toFixed(2)}σ · plan ke andar · ${clock} · DTE ${dte == null ? "?" : dte}`;
  } else if (gate) {
    label = "SKIP";
    tone = "no";
    why = gate.refusals[0].msg;
  }

  // ---- trade budget ----
  const cap = PD.num((PD.state.auto || {}).maxTrades, 4);
  const taken = U.tradesToday();
  const pips = [];
  for (let i = 0; i < Math.max(cap, taken); i++) {
    pips.push(`<span class="pd-pip ${i < taken ? (i >= cap ? "over" : "used") : ""}"></span>`);
  }

  // ---- refusals earned today ----
  let refusals = 0;
  if (PD.A && PD.A.s) for (const st of Object.values(PD.A.s)) refusals += PD.num(st.refusals);

  /* ---- session runway ----
   * IT IS THE RUNWAY TO THE ROTATION CUTOFF, NOT TO THE CLOSE. At 09:18 this
   * read "left · 3h 57m" while the market still had 6h 12m to run, so it looked
   * simply wrong — the number was right, the label never said what it counted
   * down to. Name the deadline in the label (1.20.3). The market close is a
   * different thing and is not claimed here. */
  const cutoff = PD.minutesOf(s.pocketCutoff, 795);
  const left = cutoff - mins;
  const runway = left > 0
    ? `${s.pocketCutoff} tak ${Math.floor(left / 60)}h ${String(left % 60).padStart(2, "0")}m`
    : `${s.pocketCutoff} nikal gaya`;

  const expiryToday = dte != null && dte <= 0;
  const past = left <= 0;
  el.className = "pd-state " + tone + (expiryToday || past ? " danger" : "");

  const zTxt = r && r.ready
    ? `${z >= 0 ? "+" : ""}${z.toFixed(2)}σ`
    : "—";
  const depthTxt = { pocket: "POCKET", stretched: "DEEP", extreme: "3σ+", shallow: "inside" }[depth] || "—";

  const money = U.showMoney();
  const sum = PD.E.summary();

  el.innerHTML = `
    <div class="cell verdict">
      <div class="k">${key ? PD.esc((key.split(":")[1] || "").slice(0, 22)) : "verdict"}</div>
      <div class="v sig-${tone === "go" ? "go" : tone === "no" ? "no" : "wait"}">${PD.esc(label)}</div>
      ${why ? `<div class="why">${PD.esc(why)}</div>` : ""}
    </div>
    <div class="cell" title="Z-score aur depth — pocket ${PD.num(s.pocketMin, 2).toFixed(1)}–${PD.num(s.pocketMax, 2.4).toFixed(1)}σ">
      <div class="k">depth</div>
      <div class="v sm ${depth === "pocket" ? "sig-go" : depth === "extreme" || depth === "stretched" ? "sig-no" : ""}">${zTxt}</div>
      <div class="k">${depthTxt}</div>
    </div>
    <div class="cell" title="Days to expiry — expiry-day fade backtest ka sabse bura bucket tha">
      <div class="k">dte</div>
      <div class="v sm ${expiryToday ? "sig-no" : ""}">${dte == null ? "?" : dte}</div>
      <div class="k">${expiryToday ? "EXPIRY" : idx ? PD.esc(idx.slice(0, 6).toLowerCase()) : ""}</div>
    </div>
    <div class="cell" id="pd-clockcell" title="Bada number = abhi ka IST time. Neeche = rotation cutoff (${s.pocketCutoff}) me kitna bacha. Market 15:30 pe band hota hai — wo alag baat hai.">
      <div class="k">IST</div>
      <div class="v sm ${past ? "sig-no" : ""}">${clock}</div>
      <div class="k">${PD.esc(runway)}</div>
    </div>
    <div class="cell" title="Aaj kitne trades liye — aur kitne mana kiye. Refusals wahi hain jahan edge hai.">
      <div class="k">trades</div>
      <div class="pd-count">${pips.join("")}</div>
      <div class="k">${taken}/${cap}${refusals ? ` · ${refusals} skip` : ""}</div>
    </div>
    ${(() => {
      /* THE TAPE CELL -- toxicity (local, off the ws-tap), IV day and the
       * buyer's tax (both off the TapeMap server via tape.js). Every part
       * may be absent and says "—" rather than a confident zero. */
      const fs = key && PD.F && PD.F.s ? PD.F.s[key] : null;
      const vpTxt = fs && fs.vpHist && fs.vpHist.length
        ? (fs.vpPct == null ? `~${fs.vpHist.length}bkt` : `${fs.vpPct}%`)
        : "—";
      const vpBad = fs && fs.vpPct != null && fs.vpPct >= 90;
      const tp = PD.T && PD.T.last;
      const iv = tp && tp.iv;
      const ivTxt = iv ? `${((iv.n - iv.o) * 100) >= 0 ? "+" : ""}${((iv.n - iv.o) * 100).toFixed(1)}` : "—";
      const tax = tp && tp.tax;
      const taxTxt = tax && tax.now != null ? `${Math.round(tax.now * 100)}%` : "—";
      const taxBad = tax && tax.now != null && tax.now >= 0.5;
      /* Trending OI, the SAME number the OI HUD shows -- PD.C.trendOi(), not
       * a second derivation. Freshness-gated inside: stale chain -> null -> "—". */
      const tr = PD.C && PD.C.trendOi ? PD.C.trendOi() : null;
      const oiTxt = tr ? `${tr.strength >= 0 ? "+" : ""}${tr.strength}%` : "—";
      return `
    <div class="cell" title="VPIN = flow kitna one-sided (percentile, session ka). IV = ATM vol subah se kitni badli (vol pts). tax = move ka jo hissa buyer tak nahi pahucha. OI = trending OI ka difference % (ΔPut−ΔCall, + = bullish force). Sab shadow — koi gate nahi.">
      <div class="k">tape</div>
      <div class="v sm ${vpBad ? "sig-no" : ""}">VPIN ${PD.esc(vpTxt)}</div>
      <div class="k">IV ${PD.esc(ivTxt)} · tax <span class="${taxBad ? "sig-no" : ""}">${PD.esc(taxTxt)}</span> · OI ${PD.esc(oiTxt)}</div>
    </div>`;
    })()}
    ${money ? `
    <div class="cell" title="Click the header equity to hide">
      <div class="k">p&amp;l</div>
      <div class="v sm ${sum.netPnl >= 0 ? "up" : "down"}">${sum.netPnl >= 0 ? "+" : ""}${PD.inr(sum.netPnl, 0)}</div>
    </div>` : ""}
  `;
};

/* Money is HIDDEN by default. Watching an unrealised number tick is what makes
 * a trader close a winner early — the exact behaviour Hold Assist exists to
 * prevent. She can always click the header to see it. */
U.showMoney = function () {
  try { return localStorage.getItem("pd_show_money") === "1"; } catch (e) { return false; }
};
U.toggleMoney = function () {
  const next = U.showMoney() ? "0" : "1";
  try { localStorage.setItem("pd_show_money", next); } catch (e) { /* ignore */ }
  U.renderHeader();
  U.renderState();
};

U.renderAll = function () {
  U.syncPause();
  U.renderHeader();
  U.renderState();
  U.renderWatchlist();
  U.renderOrders();
  U.renderPositions();
  U.renderHoldings();
  U.renderFundsSummary();
  U.renderHealth();
};

/* REPAINT (rewritten 1.18.0).
 *
 * Before: PD.on("quotes", U.onQuotes) ran a full innerHTML rebuild of the
 * active tab on EVERY tick batch — several times a second during the busy part
 * of the session. Two costs, one invisible and one very visible:
 *   - CPU burned redrawing tables nobody asked to change;
 *   - live DOM destroyed under the user's hands. The Chain tab's expiry
 *     <select> was rebuilt up to once a second, so opening the dropdown closed
 *     it; a half-made text selection vanished mid-drag.
 *
 * Now every tick only marks work as needed and PD.schedulePaint coalesces it to
 * one paint per animation frame. The feed dot still updates immediately — it is
 * a single textContent write and it is the one thing that must never lag.
 */
U.onQuotes = function () {
  U.paintFeedStatus();
  PD.schedulePaint("panel", U.paintPanel);
};

U.paintPanel = function () {
  U.renderHeader();
  U.renderState();
  if (U.tab === "watch") U.renderWatchlist();
  if (U.tab === "chain") U.renderChain();
  if (U.tab === "positions") U.renderPositions();
  if (U.tab === "holdings") U.renderHoldings();
  if (U.tab === "funds") U.renderFundsSummary();
  if (U.tab === "auto") U.renderAutoLive();
  U.updatePadPreview();
  if (PD.ST && PD.ST.refreshPrices) PD.ST.refreshPrices();
};

U.paintFeedStatus = function () {
  const dot = U.$("#pd-dot"), foot = U.$("#pd-feed");
  if (!dot) return;
  const s = PD.Q.status;
  const good = s === "ws" || s === "api";
  dot.className =
    "pd-dot " +
    (good ? "ok" : s === "dom" || s === "wsidle" || s === "wsquiet" ? "warn" : "bad");

  if (s === "ws") {
    foot.textContent = "live ticks · streaming from your Kite session";
  } else if (s === "api") {
    foot.textContent = "live feed · your Kite session";
  } else if (s === "wsidle") {
    foot.textContent = PD.Inst.ready()
      ? "ticks flowing, but not for your watchlist — add these instruments to your Kite marketwatch"
      : "ticks flowing · still loading the instrument list…";
  } else if (s === "relay") {
    foot.textContent = `prices doosre Kite tab se aa rahe hain (relay${
      PD.Q.relayFrom ? " · " + PD.Q.relayFrom.slice(0, 8) : ""}) — is page ka apna stream nahi hai`;
  } else if (s === "wsquiet") {
    foot.textContent = "stream quiet — market closed? prices resume with the next tick";
  } else if (s === "dom") {
    foot.textContent = "fallback feed · reading the marketwatch";
  } else {
    foot.textContent = PD.Q.wsLast
      ? "waiting for ticks — is the market open?"
      : "no feed yet — prices stream from your Kite page, keep it open";
  }
  dot.title = PD.Q.lastError || foot.textContent;
};

U.renderHeader = function () {
  const s = PD.E.summary();
  const eq = U.$("#pd-eq"), eqp = U.$("#pd-eqp");
  if (!eq) return;

  // Money is de-emphasised and hidden by default (see U.showMoney). In 1.17.0
  // equity was the largest element in the panel; the state bar now holds that
  // position and this is a quiet, optional readout.
  if (U.showMoney()) {
    eq.textContent = "₹" + PD.inr(s.equity, 0);
    eqp.textContent = `${s.netPnl >= 0 ? "+" : ""}${PD.inr(s.netPnl, 0)} (${PD.pct(s.netPnlPct)})`;
    eqp.className = s.netPnl >= 0 ? "up" : "down";
  } else {
    eq.textContent = "₹ ••••";
    eqp.textContent = "tap to show";
    eqp.className = "dim";
  }

  const openOrders = PD.state.orders.filter((o) => o.status === "OPEN").length;
  const pos = Object.values(PD.state.positions).filter((p) => p.product !== "CNC" && p.qty !== 0).length;
  const hld = Object.values(PD.state.positions).filter((p) => p.product === "CNC" && p.qty !== 0).length;
  const setN = (id, n) => {
    const el = U.$(id);
    if (!el) return;
    el.textContent = n;
    el.classList.toggle("zero", !n);
  };
  setN("#pd-n-orders", openOrders);
  setN("#pd-n-pos", pos);
  setN("#pd-n-hld", hld);
};

U.renderWatchlist = function () {
  const el = U.$("#pd-watchlist");
  if (!el) return;
  const wl = PD.state.watchlist;
  if (!wl.length) {
    el.innerHTML = `<div class="pd-empty">Search above to add instruments.<br><br>Equity, futures and options all work.<br>Prices come from your own logged-in Kite session.</div>`;
    return;
  }
  el.innerHTML = wl
    .map((w) => {
      const key = `${w.exchange}:${w.tradingsymbol}`;
      const q = PD.Q.get(key);
      const ltp = q ? q.ltp : 0;
      const chg = q && q.close ? ((q.ltp - q.close) / q.close) * 100 : 0;
      const cls = chg > 0 ? "up" : chg < 0 ? "down" : "muted";
      // Band reading + OI, for the Band Rotation setup.
      let bandSub = "";
      if (PD.B) {
        const r = PD.B.read(key);
        if (r.ready) {
          const zCls = r.z <= -2 ? "up" : r.z >= 2 ? "down" : "dim";
          const zoneTxt = r.zone.startsWith("buy") ? " BUY zone" : r.zone.startsWith("sell") ? " SELL zone" : "";
          bandSub = ` · <span class="${zCls}">${r.z >= 0 ? "+" : ""}${r.z.toFixed(1)}σ${zoneTxt}</span>`;
        } else if (r.reason === "warming up") {
          bandSub = ` · <span class="dim">σ warming up</span>`;
        }
        const oc = PD.B.oiChange(key);
        if (oc && oc.oi > 0) {
          const oCls = Math.abs(oc.pct) < 0.5 ? "dim" : oc.pct > 0 ? "up" : "down";
          bandSub += ` · OI ${PD.B.fmtOi(oc.oi)} <span class="${oCls}">${oc.pct >= 0 ? "+" : ""}${oc.pct.toFixed(1)}% ${oc.spanMin}m</span>`;
        }
      }
      return `<div class="pd-row" data-key="${PD.esc(key)}">
        <div class="col grow">
          <div class="pd-sym">${PD.esc(w.tradingsymbol)}</div>
          <div class="pd-sub">${PD.esc(w.exchange)}${w.lot_size > 1 ? " · lot " + w.lot_size : ""}${bandSub}</div>
        </div>
        <div class="col pd-right">
          <div class="pd-ltp ${q && U.isStale(q) ? "dim" : cls}">${ltp ? PD.inr(ltp) : "—"}</div>
          <div class="pd-sub ${cls}">${
            q && U.isStale(q)
              ? "stale · " + U.staleFor(q)
              : q && q.close
              ? PD.pct(chg)
              : !q && PD.Q.wsTicks > 0
              ? "add to Kite marketwatch"
              : ""
          }</div>
        </div>
        <div class="pd-actions">
          <button class="pd-btn buy" data-act="buy">B</button>
          <button class="pd-btn sell" data-act="sell">S</button>
          <button class="pd-btn ghost" data-act="del" title="Remove">&times;</button>
        </div>
      </div>`;
    })
    .join("");

  el.querySelectorAll(".pd-row").forEach((row) => {
    const key = row.dataset.key;
    row.querySelectorAll("[data-act]").forEach((b) =>
      b.addEventListener("click", (e) => {
        e.stopPropagation();
        const a = b.dataset.act;
        if (a === "del") return U.removeFromWatchlist(key);
        const w = PD.state.watchlist.find((x) => `${x.exchange}:${x.tradingsymbol}` === key);
        U.openPad(w, a === "buy" ? "BUY" : "SELL");
      })
    );
  });
};

U.renderOrders = function () {
  const el = U.$("#pd-orders");
  if (!el) return;
  const list = PD.state.orders.slice(0, 200);
  if (!list.length) {
    el.innerHTML = `<div class="pd-empty">No orders yet.</div>`;
    return;
  }
  el.innerHTML =
    `<div style="display:flex;gap:6px;margin-bottom:8px">
      <button class="pd-btn ghost" data-x="csv-orders">Export orders CSV</button>
      <button class="pd-btn ghost" data-x="csv-trades">Export trades CSV</button>
      <button class="pd-btn ghost" data-x="cancel-all">Cancel all open</button>
    </div>` +
    list
      .map((o) => {
        const qtyTxt = o.lotSize > 1 ? `${o.qty} (${o.qty / o.lotSize} lot)` : o.qty;
        const px =
          o.status === "COMPLETE"
            ? PD.inr(o.avgPrice)
            : o.type === "MARKET"
            ? "mkt"
            : PD.inr(o.price);
        return `<div class="pd-row" data-id="${o.id}">
        <div class="col grow">
          <div class="pd-sym">
            <span class="pd-tag ${o.side}">${o.side}</span>
            ${PD.esc(o.tradingsymbol)}
          </div>
          <div class="pd-sub">${PD.timeStr(o.ts)} · ${o.product} · ${o.type} · qty ${qtyTxt}${
          o.trigger ? " · trig " + PD.inr(o.trigger) : ""
        }${o.message ? " · " + PD.esc(o.message) : ""}</div>
        </div>
        <div class="col pd-right">
          <div class="pd-ltp">${px}</div>
          <div class="pd-sub"><span class="pd-tag ${o.status}">${o.status}</span></div>
        </div>
        ${
          o.status === "OPEN"
            ? `<div class="pd-actions"><button class="pd-btn ghost" data-act="cancel">Cancel</button></div>`
            : ""
        }
      </div>`;
      })
      .join("");

  el.querySelectorAll("[data-act='cancel']").forEach((b) =>
    b.addEventListener("click", (e) => {
      e.stopPropagation();
      PD.E.requestCancel(b.closest(".pd-row").dataset.id).then(() => U.renderAll());
    })
  );
  const bind = (x, fn) => {
    const b = el.querySelector(`[data-x="${x}"]`);
    if (b) b.addEventListener("click", fn);
  };
  bind("csv-orders", U.exportOrders);
  bind("csv-trades", U.exportTrades);
  bind("cancel-all", () => {
    const n = PD.state.orders.filter((o) => o.status === "OPEN").length;
    PD.state.orders.filter((o) => o.status === "OPEN").forEach((o) => PD.E.requestCancel(o.id));
    U.toast(`Cancelled ${n} open order(s)`);
  });
};

U.positionRows = function (filterFn, emptyMsg, elId) {
  const el = U.$(elId);
  if (!el) return;
  const rows = Object.values(PD.state.positions).filter(filterFn);
  const live = rows.filter((p) => p.qty !== 0);
  const closed = rows.filter((p) => p.qty === 0 && (p.realized || p.charges));

  if (!rows.length) {
    el.innerHTML = `<div class="pd-empty">${emptyMsg}</div>`;
    return;
  }

  const s = PD.E.summary();
  const strip = `<div class="pd-strip">
    <div class="pd-cell"><div class="k">Unrealised</div><div class="v ${s.unrealized >= 0 ? "up" : "down"}">${PD.inr(s.unrealized)}</div></div>
    <div class="pd-cell"><div class="k">Realised</div><div class="v ${s.realized >= 0 ? "up" : "down"}">${PD.inr(s.realized)}</div></div>
    <div class="pd-cell"><div class="k">Charges</div><div class="v down">${PD.inr(s.charges)}</div></div>
    <div class="pd-cell"><div class="k">Net P&amp;L</div><div class="v ${s.netPnl >= 0 ? "up" : "down"}">${PD.inr(s.netPnl)}</div></div>
  </div>`;

  const render = (p) => {
    const un = PD.E.unrealized(p);
    const tot = un + p.realized - p.charges;
    const q = PD.Q.get(`${p.exchange}:${p.tradingsymbol}`);
    const lots = p.lotSize > 1 ? ` (${Math.abs(p.qty) / p.lotSize} lot)` : "";
    return `<div class="pd-row" data-key="${PD.esc(p.key)}">
      <div class="col grow">
        <div class="pd-sym">
          <span class="pd-tag ${p.product}">${p.product}</span>
          ${PD.esc(p.tradingsymbol)}
        </div>
        <div class="pd-sub">${p.qty > 0 ? "+" : ""}${p.qty}${lots} @ ${PD.inr(p.avgPrice)}${
      q ? " · ltp " + PD.inr(q.ltp) + (U.isStale(q) ? " (stale " + U.staleFor(q) + ")" : "") : ""
    }${p.marginBlocked ? " · margin " + PD.inr(p.marginBlocked) : ""}</div>
      </div>
      <div class="col pd-right">
        <div class="pd-ltp ${tot >= 0 ? "up" : "down"}">${PD.inr(tot)}</div>
        <div class="pd-sub dim">${p.charges ? "chg " + PD.inr(p.charges) : ""}</div>
      </div>
      ${p.qty !== 0 ? `<div class="pd-actions">
        <button class="pd-btn ghost" data-act="add">+</button>
        <button class="pd-btn sell" data-act="exit">Exit</button>
      </div>` : ""}
    </div>`;
  };

  el.innerHTML =
    strip +
    (live.length
      ? live.map(render).join("")
      : `<div class="pd-empty">Nothing open.</div>`) +
    (closed.length
      ? `<div class="pd-sub dim" style="padding:8px 8px 4px">Closed today</div>` +
        closed.map(render).join("")
      : "") +
    (live.length
      ? `<div style="padding:10px 8px"><button class="pd-btn ghost" data-x="exit-all" style="width:100%;padding:7px;color:#ff9b9b">Exit everything at market</button></div>`
      : "");

  el.querySelectorAll(".pd-row").forEach((row) => {
    const key = row.dataset.key;
    const p = PD.state.positions[key];
    row.querySelectorAll("[data-act]").forEach((b) =>
      b.addEventListener("click", (e) => {
        e.stopPropagation();
        if (b.dataset.act === "exit") {
          PD.E.requestExit(key).then((o) => {
            U.toast(
              o && o.status === "COMPLETE"
                ? `Exited ${p.tradingsymbol}`
                : `Exit nahi hua — ${(o && o.message) || (o && o.status) || "failed"}`,
              o && o.status === "COMPLETE" ? "good" : "err");
            U.renderAll();
          });
        } else {
          U.openPad(
            { exchange: p.exchange, tradingsymbol: p.tradingsymbol, lot_size: p.lotSize },
            p.qty >= 0 ? "BUY" : "SELL",
            p.product
          );
        }
      })
    );
  });
  const ea = el.querySelector("[data-x='exit-all']");
  if (ea)
    ea.addEventListener("click", () => {
      const n = PD.E.exitAll();
      U.toast(`Exiting ${n} position(s) at market`);
    });
};

/** In-trade card: R, thesis, time — aur ek-click "stop → breakeven". */
U.holdCardHtml = function (p) {
  const key = `${p.exchange}:${p.tradingsymbol}`;
  const q = PD.Q.get(key);
  if (!q || !(q.ltp > 0) || !PD.H) return "";
  const rm = PD.H.rMath(p, q.ltp);
  const th = PD.H.thesis(key, p);
  const long = p.qty > 0;
  const mins = p.openedAt ? Math.max(0, Math.round((Date.now() - p.openedAt) / 60000)) : null;
  const tone = th ? th.tone : "warn";
  const tcol = tone === "good" ? "up" : tone === "bad" ? "down" : "";
  const beOk = rm.stopOrder && (long ? rm.stop < p.avgPrice : rm.stop > p.avgPrice);
  return `
    <div class="pd-note" style="margin-bottom:7px">
      <b>${PD.esc(p.tradingsymbol)}</b> ${long ? "LONG" : "SHORT"} ${Math.abs(p.qty)}
      ${th ? `· <b class="${tcol}">Thesis: ${th.label}</b> <span class="dim">(${th.bits.map(PD.esc).join(" · ")})</span>` : ""}
      <div style="margin-top:3px">
        ${rm.r != null
          ? `R: <b class="${rm.r >= 0 ? "up" : "down"}">${rm.r >= 0 ? "+" : ""}${rm.r}R</b>
             ${rm.mfeR != null ? `<span class="dim">(peak +${rm.mfeR}R)</span>` : ""}
             ${rm.rr != null ? ` · plan 1:${rm.rr}` : ""}
             · stop ${rm.stopDistPts} pts door`
          : rm.stopOrder
            ? `<b class="up">Trade FREE hai</b> — stop breakeven pe, ab jo bhi mile bonus hai`
            : `<span class="dim">Stop lagao to R-multiples dikhenge — bina stop ke trade = bina plan ke trade</span>`}
        ${mins != null ? ` · ${mins}m` : ""}
      </div>
      ${beOk && rm.r != null && rm.r >= PD.H.NUDGE_R
        ? `<button class="pd-btn buy" data-be="${PD.esc(p.key)}" style="margin-top:6px;padding:4px 10px">Stop → breakeven (trade free karo)</button>`
        : ""}
    </div>`;
};

U.renderPositions = function () {
  U.positionRows(
    (p) => p.product !== "CNC",
    "No intraday or F&O positions yet.",
    "#pd-positions"
  );
  // Hold Assist cards on top: the live answer to "kya main aaram se hold kar sakta hoon?"
  const el = U.$("#pd-positions");
  if (el && PD.H) {
    const live = Object.values(PD.state.positions).filter((p) => p.qty !== 0 && p.product !== "CNC");
    if (live.length) {
      const cards = live.map((p) => U.holdCardHtml(p)).join("");
      if (cards) el.insertAdjacentHTML("afterbegin", cards);
      el.querySelectorAll("[data-be]").forEach((b) =>
        b.addEventListener("click", () => {
          const r = PD.H.stopToBreakeven(b.dataset.be);
          if (!r.ok) U.toast(r.error, "err");
          U.renderPositions();
        })
      );
    }
  }
};

U.renderHoldings = function () {
  U.positionRows(
    (p) => p.product === "CNC",
    "No delivery holdings yet. Buy with product CNC to build one.",
    "#pd-holdings"
  );
};

U.renderFundsSummary = function () {
  const el = U.$("#pd-funds-sum");
  if (!el) return;
  const s = PD.E.summary();
  el.innerHTML = `
    <div class="pd-strip">
      <div class="pd-cell"><div class="k">Equity</div><div class="v">${PD.inr(s.equity)}</div></div>
      <div class="pd-cell"><div class="k">Free cash</div><div class="v">${PD.inr(s.cash)}</div></div>
      <div class="pd-cell"><div class="k">Margin used</div><div class="v">${PD.inr(s.margin)}</div></div>
      <div class="pd-cell"><div class="k">Net P&amp;L</div><div class="v ${s.netPnl >= 0 ? "up" : "down"}">${PD.inr(s.netPnl)}</div></div>
    </div>
    <div class="pd-note" style="margin-bottom:10px">
      Started with <b>₹${PD.inr(s.start)}</b> · realised <b class="${s.realized >= 0 ? "up" : "down"}">${PD.inr(s.realized)}</b>
      · unrealised <b class="${s.unrealized >= 0 ? "up" : "down"}">${PD.inr(s.unrealized)}</b>
      · charges paid <b class="down">${PD.inr(s.charges)}</b>
    </div>`;
};

/* ================= settings ================= */


/** The tape status line in Settings: source, broker, age -- or the reason
 * there is no tape, quoted from the server rather than guessed. */
U.renderTapeStatus = function () {
  const el = U.$("#pd-tape-status");
  if (!el) return;
  const t = PD.T && PD.T.last;
  if (!t) { el.textContent = "pehle poll ka intezaar..."; return; }
  if (t.src !== "tape") {
    el.textContent = `tape nahi mili -- ${t.err || "unreachable"}`;
    return;
  }
  const age = t.built_at ? Math.round(Date.now() / 1000 - t.built_at) : null;
  const zs = (z) => (z ? z.state : "--");
  let line =
    `${t.idx} · ${t.broker || "?"} · built ${age == null ? "?" : age + "s"} ago` +
    (t.live_error ? ` · ${t.live_error}` : ` · zone ${zs(t.zone)} / sell ${zs(t.zone_sell)}`);
  // The receipts, VERBATIM -- the chart chips compress, this line does not.
  if (t.why && t.why.squeeze && t.why.squeeze.verdict) {
    line += `\n${t.why.squeeze.verdict}`;
  }
  const mk = t.marks && t.marks[t.marks.length - 1];
  if (mk && mk.msg) line += `\n${mk.kind}: ${mk.msg}`;
  el.textContent = line;
  el.style.whiteSpace = "pre-line";
};

U.renderSettings = function () {
  const el = U.$("#pd-settings");
  if (!el) return;
  const s = PD.state.settings;
  const c = PD.getCharges();

  const numLine = (key, label, step = "1", min = "0") =>
    `<div class="pd-line"><label>${label}</label>
      <input type="number" data-s="${key}" value="${s[key]}" step="${step}" min="${min}"></div>`;
  const chkLine = (key, label) =>
    `<div class="pd-line"><label>${label}</label>
      <input type="checkbox" data-s="${key}" ${s[key] ? "checked" : ""}></div>`;

  /* One switch per chart-overlay layer. Missing = ON, same rule as the bridge,
   * so an upgrade never blanks a layer she never turned off. */
  const L = s.chartLayers || {};
  const layerLine = (key, label) =>
    `<div class="pd-line"><label>${label}</label>
      <input type="checkbox" data-layer="${key}" ${L[key] !== false ? "checked" : ""}></div>`;

  const chargeRows = Object.entries(c)
    .map(
      ([k, v]) => `<tr data-b="${k}">
        <td title="${PD.esc(v.label)}">${PD.esc(v.label)}</td>
        <td><input data-c="brokeragePct" value="${v.brokeragePct}"></td>
        <td><input data-c="brokerageMax" value="${v.brokerageMax}"></td>
        <td><input data-c="brokerageFlat" value="${v.brokerageFlat}"></td>
        <td><input data-c="sttBuyPct" value="${v.sttBuyPct}"></td>
        <td><input data-c="sttSellPct" value="${v.sttSellPct}"></td>
        <td><input data-c="txnPct" value="${v.txnPct}"></td>
        <td><input data-c="stampBuyPct" value="${v.stampBuyPct}"></td>
        <td><input data-c="dpSell" value="${v.dpSell}"></td>
      </tr>`
    )
    .join("");

  /* Live ladder read off the chart, so the multiplier form can show her what
   * her own study is currently drawing instead of asking her to remember. */
  const ladderHtml = (() => {
    const snaps = Object.entries(PD.state.studySnap || {});
    if (!snaps.length) {
      return `<div class="pd-sub dim">Chart se abhi koi band ladder nahi aaya — ChartIQ chart wala tab khol ke rakho.</div>`;
    }
    return snaps.slice(0, 3).map(([sym, sn]) => {
      const b = sn.bands;
      if (!b) return `<div class="pd-sub dim">${PD.esc(sym)} — is chart pe VWAP study nahi mili</div>`;
      const seen = new Set();
      const levels = [];
      for (const x of b.bands) {
        const a = Math.abs(x.dev), key = a.toFixed(2);
        if (seen.has(key)) continue;
        seen.add(key); levels.push(a);
      }
      levels.sort((x, y) => x - y);
      const cur = (s.bandMultipliersBySymbol || {})[sym] || s.bandMultipliers || [];
      /* THE VERIFICATION. Once multipliers are entered, show what each of her
       * own band lines implies for sigma. If they all agree, the reading is
       * right — that agreement is the proof, not "the z looks about right".
       * If they disagree, or the midline was mis-detected, this says so. */
      let verify = "";
      if (cur.length) {
        const sg = PD.B.sigmaFromStudy(`X:${sym}`, sn, cur.slice().sort((a, b) => a - b));
        verify = sg.ok
          ? `<div class="pd-note" style="margin-top:5px;border-color:#1e3a34">
               <b class="up">✓ checks out</b> — aapki har band line se sigma nikala, sab same aaya:
               <span class="dim">${sg.check.map((c) => `${c.mult}σ→${c.sigma}`).join(" · ")}</span><br>
               <b>sigma = ${PD.round2(sg.sigma)}</b> ${sg.symmetric ? "· ladder symmetric hai (midline sahi pakdi gayi)" : ""}
             </div>`
          : `<div class="pd-warn" style="margin-top:5px">&#9888; ${PD.esc(sg.reason)}</div>`;
      }
      const step = levels[0] || 0;
      // Ratio of each band to the innermost: 1,3,5,7 means 0.5/1.5/2.5/3.5.
      const ratios = levels.map((x) => (step > 0 ? (x / step).toFixed(1) : "?")).join(" : ");
      return `<div class="pd-note" style="margin-bottom:6px">
        <b>${PD.esc(sym)}</b> — VWAP ${PD.inr(b.mid)}<br>
        <span class="dim">band offsets: ${levels.map((x) => x.toFixed(1)).join(" · ")}</span><br>
        <span class="dim">ratio to the innermost: ${ratios}</span>
        <div class="pd-line" style="margin-top:5px">
          <label>multipliers</label>
          <input class="pd-input" data-mult="${PD.esc(sym)}" style="width:150px;text-align:left"
                 placeholder="0.5, 1.5, 2.5, 3.5" value="${PD.esc(cur.join(", "))}">
        </div>
        ${verify}
      </div>`;
    }).join("");
  })();

  el.innerHTML = `
    <div class="pd-sec">
      <h4>Sigma source <span class="pd-sub">z, pocket aur verdict — sab isi se bante hain</span></h4>
      <div class="pd-line"><label>Sigma kahan se aaye</label>
        <select data-s="sigmaSource" style="width:auto">
          <option value="chart" ${s.sigmaSource !== "own" ? "selected" : ""}>Mere chart ki study se</option>
          <option value="own" ${s.sigmaSource === "own" ? "selected" : ""}>PaperDesk khud banaye (comparison)</option>
        </select></div>
      <div class="pd-note" style="margin-bottom:7px">
        Chart wali study 9:15 se anchored hai aur reload se nahi tootti. PaperDesk ka apna
        sigma page khulne se banta tha — isliye do alag numbers ban jate the. Ab ek hi source hai.
        <b>Chart chup ho gaya to koi verdict nahi milega</b> — chupchap doosra sigma use karne se
        behtar hai saaf-saaf khaali dikhana.
      </div>
      <h4 style="margin-top:9px">Band multipliers <span class="pd-sub">aapki study kis multiple pe line kheenchti hai</span></h4>
      <div class="pd-note" style="margin-bottom:6px">
        Sirf band ki keemat dekh ke ye nahi pata chalta ki andar wali line <b>0.5σ</b> hai ya <b>1σ</b> —
        aur ye farak pocket ko dugni door bana deta hai. Neeche apni study ke numbers daalo.
        Ratio <b>1 : 3 : 5 : 7</b> ka matlab hai 0.5 / 1.5 / 2.5 / 3.5 — ratio <b>1 : 2 : 3 : 4</b> ka matlab 1 / 2 / 3 / 4.
      </div>
      ${ladderHtml}
    </div>

    <div class="pd-sec">
      <h4>Pocket gate <span class="pd-sub">kaunsi trade rokni hai — aapke rules, aapke numbers</span></h4>
      <div class="pd-note" style="margin-bottom:7px">
        Ye <b>aapke</b> rules hain, tool ke nahi. Band karo to PaperDesk kuch nahi rokega —
        bands, zone alerts, CVD, OI, markers, Hold Assist sab waise ke waise chalenge, bas
        "mana" karna band ho jayega. Auto-pilot ko bhi yahi rules chalate hain.
      </div>
      ${chkLine("pocketGate", "Gate chalu — inke bahar wali trades pe roko")}
      <div class="pd-line"><label>Pocket (σ)</label>
        <span style="display:flex;gap:6px;align-items:center">
          <input type="number" data-s="pocketMin" value="${PD.num(s.pocketMin, 2)}" step="0.1" min="0" style="width:64px">
          <span class="pd-sub">se</span>
          <input type="number" data-s="pocketMax" value="${PD.num(s.pocketMax, 2.4)}" step="0.1" min="0" style="width:64px">
          <span class="pd-sub">tak</span>
        </span></div>
      <div class="pd-line"><label>Rotation cutoff (IST)</label>
        <input type="time" data-s="pocketCutoff" value="${s.pocketCutoff || "13:15"}"></div>
      <div class="pd-line"><label>Blast cutoff (IST)</label>
        <input type="time" data-s="blastCutoff" value="${s.blastCutoff || "14:45"}"></div>
      ${numLine("pocketMinDte", "Expiry se kam se kam itne din door", "1")}
      <div class="pd-line"><label>Replay me sigma</label>
        <select data-s="replaySigma" style="width:auto">
          <option value="own" ${s.replaySigma !== "refuse" ? "selected" : ""}>Replay ke apne ticks se (backtest chalega)</option>
          <option value="refuse" ${s.replaySigma === "refuse" ? "selected" : ""}>Kuch nahi — replay me verdict band</option>
        </select></div>
      <div class="pd-line"><label>Chart kitna purana chale (sec)</label>
        <input type="number" data-s="sigmaMaxAgeSec" value="${Math.round(PD.num(s.sigmaMaxAgeMs, 90000) / 1000)}" step="15" min="15"></div>
      <div class="pd-line"><label>Chart overlay ka rang</label>
        <select data-s="theme" style="width:auto">
          <option value="auto" ${s.theme !== "dark" && s.theme !== "light" ? "selected" : ""}>Chart se khud pehchano</option>
          <option value="light" ${s.theme === "light" ? "selected" : ""}>Halka</option>
          <option value="dark" ${s.theme === "dark" ? "selected" : ""}>Gehra</option>
        </select></div>
      <div class="pd-sub" style="margin-top:6px">
        0 karo to expiry-day wala refusal band. Cutoff 15:30 karo to time wala refusal band.
        Pocket 0 se 99 karo to depth wala refusal band. Har rule alag-alag hataya ja sakta hai.
      </div>
    </div>

    <div class="pd-sec">
      <h4>Chart pe kya draw ho <span class="pd-sub">ye aapka chart hai — jo nahi chahiye, band kar do</span></h4>
      <div class="pd-note" style="margin-bottom:7px">
        PaperDesk aapki <b>VWAP ya bands kabhi dubara draw nahi karta</b> — wo aapki apni study hai.
        Ye overlay sirf unhe <i>padh</i>ta hai aur unke beech shading karta hai. Neeche jo band karoge
        wo sirf chart se hatega; panel me sab kaam waise ka waisa chalta rahega.
      </div>
      ${layerLine("pocket", "Pocket zone (2σ–2.4σ ke beech shading)")}
      ${layerLine("refuse", "3σ ke baad wali hatching — sabse zyada jagah yahi leti hai")}
      ${layerLine("profile", "Volume profile (side histogram)")}
      ${layerLine("poc", "POC line")}
      ${layerLine("cvd", "CVD ribbon (neeche wali line)")}
      ${layerLine("chain", "OI walls / max pain")}
      ${layerLine("hold", "Trade ke stop / target / thesis lines")}
      ${layerLine("markers", "Markers — zone touch, OI spike, bade prints")}
      ${layerLine("oihud", "Trending OI ka box")}
      ${layerLine("levels", "Paper orders aur positions ki price lines")}
      ${layerLine("labels", "Lambe explanation texts (line rahegi, text hatega)")}
      ${layerLine("tape", "TapeMap zone / WHY chips / absorption marks")}
    </div>

    <div class="pd-sec">
      <h4>Simulation</h4>
      ${chkLine("realistic", "Realistic mode (charges, spread, slippage)")}
      ${chkLine("useDepth", "Fill at bid / ask from market depth")}
      ${numLine("slippageBps", "Slippage on market orders (bps)", "0.5")}
      ${numLine("oiSpikePct", "OI spike alert threshold (% in 10 min)", "0.25")}
      ${numLine("pollMs", "Price refresh (ms)", "500", "1000")}
      ${chkLine("enforceHours", "Enforce market hours (9:15–15:30 IST)")}
      ${chkLine("autoSquareOff", "Auto square-off MIS positions")}
      <div class="pd-line"><label>Square-off time</label>
        <input type="time" data-s="squareOffTime" value="${s.squareOffTime}"></div>
    </div>

    <div class="pd-sec">
      <h4>Margin approximations</h4>
      ${numLine("misLeverage", "Equity intraday leverage (x)", "0.5", "1")}
      ${numLine("futMarginPct", "Futures margin (% of contract value)", "0.5")}
      ${numLine("optShortMarginPct", "Short option margin (% of underlying)", "0.5")}
      <div class="pd-warn" style="margin-top:6px">
        Real SPAN + exposure margin is computed per contract per day and moves with volatility.
        These flat percentages are close enough to teach position sizing, but they are not
        the numbers your broker will block.
      </div>
    </div>

    <div class="pd-sec">
      <h4>Charges — percent of turnover</h4>
      <table class="pd-tbl">
        <thead><tr>
          <th>Bucket</th><th>Brok%</th><th>Cap</th><th>Flat</th>
          <th>STT buy</th><th>STT sell</th><th>Txn</th><th>Stamp</th><th>DP</th>
        </tr></thead>
        <tbody>${chargeRows}</tbody>
      </table>
      <div class="pd-warn" style="margin-top:6px">
        Defaults follow Zerodha's published discount structure. Statutory rates change —
        verify against zerodha.com/brokerage-calculator and edit here if they've moved.
        GST is 18% of (brokerage + transaction + SEBI) and SEBI is ₹10 per crore.
      </div>
    </div>

    <div class="pd-sec">
      <h4>Account</h4>
      <div class="pd-line"><label>Reset capital to</label>
        <input type="number" id="pd-cap" value="${s.startingCapital}" step="10000" min="1000"></div>
      <div style="display:flex;gap:6px;margin-top:8px;flex-wrap:wrap">
        <button class="pd-btn ghost" data-x="geo">Reset panel size &amp; position</button>
        <button class="pd-btn ghost" data-x="export-pos">Export positions CSV</button>
        <button class="pd-btn ghost" data-x="export-all">Export everything (JSON)</button>
        <button class="pd-btn ghost" data-x="import">Import backup</button>
        <button class="pd-btn sell" data-x="reset">Reset account</button>
        <input type="file" id="pd-import-file" accept="application/json,.json" style="display:none">
      </div>
    </div>

    <div class="pd-sec">
      <h4>TapeMap tape <span class="pd-sub">aapke apne server se, 127.0.0.1:8765</span></h4>
      <div class="pd-line"><label>Tape kis index ko follow kare</label>
        <select data-s="tapeIdx">${["NIFTY", "BANKNIFTY", "SENSEX"]
          .map((n) => `<option ${s.tapeIdx === n ? "selected" : ""}>${n}</option>`).join("")}</select></div>
      <div class="pd-warn" style="margin-top:6px" id="pd-tape-status">pehle poll ka intezaar...</div>
      <div class="pd-warn" style="margin-top:6px">
        Is tape se jo zone chart pe aata hai wo pre-registered §1b rule hai aur
        <b>UNSCORED</b> hai — uska koi forward record abhi nahi hai. Ye wo measured
        d3 rule NAHI hai.
      </div>
      <div class="pd-warn" style="margin-top:10px">
        Neeche wala narrative event stream SCORED <b>risk −0.1 / lean −6.2</b>,
        jabki kuch na karne ka control <b>+4.1</b> tha (research-findings §2).
        Ye padhne ke liye context hain, trade karne ka signal nahi — isi liye
        har ek default OFF hai.
      </div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:2px 10px;margin-top:6px">
        ${(PD.T ? PD.T.OPT_KINDS : []).map((k) =>
          `<label style="font-size:11px;display:flex;gap:5px;align-items:center">
            <input type="checkbox" data-ev="${k}" ${s.tapeEvents && s.tapeEvents[k] ? "checked" : ""}>${k}</label>`
        ).join("")}
      </div>
    </div>

    <div class="pd-sec">
      <div class="pd-warn">
        PaperDesk never calls a Kite order endpoint. It reads prices from your session and
        keeps every simulated order in this browser only. Nothing leaves your machine.
        The one local exception: it polls your own TapeMap server on 127.0.0.1:8765,
        read-only, and mirrors paper fills to it.
      </div>
    </div>
  `;
  U.renderTapeStatus();

  // settings inputs
  el.querySelectorAll("[data-s]").forEach((inp) => {
    inp.addEventListener("change", () => {
      const k = inp.dataset.s;
      if (k === "sigmaMaxAgeSec") {         // shown in seconds, stored in ms
        PD.state.settings.sigmaMaxAgeMs = Math.max(15000, PD.num(inp.value, 90) * 1000);
        PD.save(); U.renderAll(); return;
      }
      PD.state.settings[k] =
        inp.type === "checkbox" ? inp.checked
        : inp.type === "time" ? inp.value
        : PD.num(inp.value, PD.DEFAULT_SETTINGS[k]);
      PD.save();
      if (k === "pollMs") PD.Q.start();
      if (k === "tapeIdx" && PD.T) PD.T.tick(); // switch index without the 15s wait
      U.renderAll();
    });
  });

  /* chart-overlay layer switches — the chart repaints on the next bridge push
   * (500ms), so there is nothing to force here beyond saving. */
  el.querySelectorAll("[data-layer]").forEach((inp) => {
    inp.addEventListener("change", () => {
      const k = inp.dataset.layer;
      PD.state.settings.chartLayers = Object.assign(
        {}, PD.DEFAULT_SETTINGS.chartLayers, PD.state.settings.chartLayers || {});
      PD.state.settings.chartLayers[k] = inp.checked;
      PD.save();
      U.toast(`Chart: ${k} ${inp.checked ? "wapas on" : "off"} — chart pe abhi dikhega`);
    });
  });

  /* opt-in narrative event kinds (nested object, so not data-s) */
  el.querySelectorAll("input[data-ev]").forEach((inp) => {
    inp.addEventListener("change", () => {
      const ev = (PD.state.settings.tapeEvents =
        PD.state.settings.tapeEvents || {});
      if (inp.checked) ev[inp.dataset.ev] = true;
      else delete ev[inp.dataset.ev];
      PD.save();
      if (PD.T) PD.T.tick(); // repaint with the new set without the 15s wait
    });
  });

  // charge table
  el.querySelectorAll("tr[data-b] input[data-c]").forEach((inp) => {
    inp.addEventListener("change", () => {
      const bucket = inp.closest("tr").dataset.b;
      PD.getCharges()[bucket][inp.dataset.c] = PD.num(inp.value, 0);
      PD.save();
      U.toast("Charge rate updated");
    });

  // Band multipliers: "0.5, 1.5, 2.5, 3.5" -> [0.5,1.5,2.5,3.5], per symbol.
  el.querySelectorAll("[data-mult]").forEach((inp) =>
    inp.addEventListener("change", () => {
      const sym = inp.dataset.mult;
      const nums = String(inp.value || "")
        .split(/[,\s]+/).map((x) => parseFloat(x))
        .filter((x) => Number.isFinite(x) && x > 0)
        .sort((a, b) => a - b);
      PD.state.settings.bandMultipliersBySymbol = PD.state.settings.bandMultipliersBySymbol || {};
      if (nums.length) PD.state.settings.bandMultipliersBySymbol[sym] = nums;
      else delete PD.state.settings.bandMultipliersBySymbol[sym];
      PD.save();
      U.renderState();
      U.renderHealth();
      U.toast(nums.length
        ? `${sym}: multipliers ${nums.join(" / ")} set — ab chart ka sigma use hoga`
        : `${sym}: multipliers hata diye — verdict rukega`, nums.length ? "good" : "err");
    })
  );
  });

  const bind = (x, fn) => {
    const b = el.querySelector(`[data-x="${x}"]`);
    if (b) b.addEventListener("click", fn);
  };
  bind("geo", U.resetGeometry);
  bind("export-pos", U.exportPositions);
  bind("export-all", U.exportJSON);
  bind("import", () => el.querySelector("#pd-import-file").click());
  el.querySelector("#pd-import-file").addEventListener("change", (ev) => {
    const file = ev.target.files && ev.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(reader.result);
        if (!data || data.schema !== PD.SCHEMA)
          throw new Error("not a PaperDesk backup (schema mismatch)");
        if (!confirm("Replace the current paper account with this backup?\n\nEverything here now will be overwritten.")) return;
        PD.state = Object.assign(PD.blankState(), data);
        PD.state.settings = Object.assign({}, PD.DEFAULT_SETTINGS, data.settings || {});
        PD.save();
        PD.state.watchlist.forEach((w) => PD.Q.subscribe(`${w.exchange}:${w.tradingsymbol}`));
        U.settingsRendered = false;
        U.renderAll();
        U.renderSettings();
        U.toast("Backup imported", "good");
      } catch (e) {
        U.toast(`Import failed — ${e.message}`, "err");
      }
      ev.target.value = "";
    };
    reader.readAsText(file);
  });
  bind("reset", () => {
    const cap = PD.num(el.querySelector("#pd-cap").value, 100000);
    if (!confirm(`Reset the paper account to ₹${PD.inr(cap)}?\n\nAll orders, trades and positions will be cleared. Your watchlist and settings stay.`))
      return;
    PD.reset(cap);
    U.settingsRendered = false;
    U.renderAll();
    U.renderSettings();
    U.toast("Account reset", "good");
  });

  U.settingsRendered = true;
};

/* ================= order pad ================= */

U.openPad = function (inst, side, product) {
  if (!inst) return;
  const segment = PD.segmentOf(inst.exchange, inst.tradingsymbol, inst.instrument_type);
  const lot = Math.max(1, PD.num(inst.lot_size, 1));
  const isFno = PD.E.isFno(segment);
  U.pad = {
    exchange: inst.exchange,
    tradingsymbol: inst.tradingsymbol,
    segment,
    lotSize: lot,
    side: side || "BUY",
    product: product || (isFno ? "NRML" : "MIS"),
    type: "MARKET",
    lots: 1,
    qty: isFno ? lot : 1,
    price: 0,
    trigger: 0,
    target: 0,
    setup: "",
    note: "",
  };
  PD.Q.subscribe(`${inst.exchange}:${inst.tradingsymbol}`);
  PD.Q.tick();
  U.paintPad();
  U.$("#pd-modal").classList.add("open");
};

U.closePad = function () {
  U.$("#pd-modal").classList.remove("open");
  U.pad = null;
};

U.paintPad = function () {
  const p = U.pad;
  if (!p) return;
  const isFno = PD.E.isFno(p.segment);
  const q = PD.Q.get(`${p.exchange}:${p.tradingsymbol}`);
  const products = isFno ? ["NRML", "MIS"] : ["CNC", "MIS"];

  U.$("#pd-card").innerHTML = `
    <div class="pd-card-head">
      <div style="flex:1;min-width:0">
        <div class="pd-sym" style="font-size:12px">${PD.esc(p.tradingsymbol)}</div>
        <div class="pd-sub">${PD.esc(p.exchange)} · <span id="pad-ltp">${q ? PD.inr(q.ltp) : "—"}</span>${
    isFno ? " · lot " + p.lotSize : ""
  }</div>
      </div>
      <button class="pd-iconbtn" id="pad-x">&times;</button>
    </div>

    <div class="pd-card-body">
      <div class="pd-seg side" style="margin-bottom:10px">
        <button data-f="side" data-v="BUY" class="${p.side === "BUY" ? "active" : ""}">BUY</button>
        <button data-f="side" data-v="SELL" class="${p.side === "SELL" ? "active" : ""}">SELL</button>
      </div>

      <div class="pd-field">
        <label>Product</label>
        <div class="pd-seg">
          ${products.map((x) => `<button data-f="product" data-v="${x}" class="${p.product === x ? "active" : ""}">${x}</button>`).join("")}
        </div>
      </div>

      <div class="pd-field">
        <label>Order type</label>
        <div class="pd-seg">
          ${PD.ORDER_TYPES.map((x) => `<button data-f="type" data-v="${x}" class="${p.type === x ? "active" : ""}">${x}</button>`).join("")}
        </div>
      </div>

      <div class="pd-grid3">
        <div class="pd-field">
          <label>${isFno ? "Lots" : "Qty"}</label>
          <input class="pd-input" type="number" min="1" step="1" data-f="${isFno ? "lots" : "qty"}" value="${isFno ? p.lots : p.qty}">
        </div>
        <div class="pd-field">
          <label>Price</label>
          <input class="pd-input" type="number" step="0.05" min="0" data-f="price" value="${p.price || ""}"
            ${p.type === "MARKET" || p.type === "SL-M" ? "disabled" : ""} placeholder="${p.type === "MARKET" || p.type === "SL-M" ? "market" : ""}">
        </div>
        <div class="pd-field">
          <label>Trigger</label>
          <input class="pd-input" type="number" step="0.05" min="0" data-f="trigger" value="${p.trigger || ""}"
            ${p.type === "SL" || p.type === "SL-M" ? "" : "disabled"}>
        </div>
      </div>

      <div class="pd-field">
        <label>Target (optional — R:R zones chart pe dikhenge)</label>
        <input class="pd-input" type="number" step="0.05" min="0" data-f="target" value="${p.target || ""}"
          placeholder="plan ka target price">
      </div>

      <div class="pd-grid2" style="margin-bottom:9px">
        <div class="pd-field" style="margin-bottom:0">
          <label>Setup (for the journal)</label>
          <input class="pd-input" data-f="setup" list="pad-setups" value="${PD.esc(p.setup)}"
            placeholder="e.g. ORB breakout" maxlength="40" autocomplete="off">
          <datalist id="pad-setups">${U.knownSetups().map((s) => `<option value="${PD.esc(s)}">`).join("")}</datalist>
        </div>
        <div class="pd-field" style="margin-bottom:0">
          <label>Why this trade?</label>
          <input class="pd-input" data-f="note" value="${PD.esc(p.note)}"
            placeholder="plan / reason (optional)" maxlength="400" autocomplete="off">
        </div>
      </div>

      <div class="pd-note" id="pad-note"></div>
      <div class="pd-err" id="pad-err"></div>
    </div>

    <div class="pd-card-foot">
      <button class="pd-btn ghost" id="pad-cancel" style="flex:0 0 auto">Cancel</button>
      <button class="pd-btn ${p.side === "BUY" ? "buy" : "sell"}" id="pad-go">${p.side} ${
    isFno ? p.lots * p.lotSize : p.qty
  }</button>
    </div>`;

  const card = U.$("#pd-card");
  card.querySelectorAll("[data-f][data-v]").forEach((b) =>
    b.addEventListener("click", () => {
      p[b.dataset.f] = b.dataset.v;
      if (b.dataset.f === "type") {
        if (p.type === "MARKET" || p.type === "SL-M") p.price = 0;
        if (p.type !== "SL" && p.type !== "SL-M") p.trigger = 0;
        if ((p.type === "LIMIT" || p.type === "SL") && !p.price) {
          const qq = PD.Q.get(`${p.exchange}:${p.tradingsymbol}`);
          p.price = qq ? PD.round2(qq.ltp) : 0;
        }
      }
      U.paintPad();
    })
  );
  card.querySelectorAll("input[data-f]").forEach((inp) =>
    inp.addEventListener("input", () => {
      const f = inp.dataset.f;
      if (f === "setup" || f === "note") {
        p[f] = inp.value;
        // The Band Rotation discipline check reads the setup text — refresh it.
        if (f === "setup") U.updatePadPreview();
        return;
      }
      p[f] = PD.num(inp.value, 0);
      if (f === "lots") p.qty = Math.max(1, Math.round(p.lots)) * p.lotSize;
      if (f === "qty") p.qty = Math.max(1, Math.round(p.qty));
      U.updatePadPreview();
      const go = U.$("#pad-go");
      if (go) go.textContent = `${p.side} ${p.qty}`;
    })
  );
  U.$("#pad-x").addEventListener("click", U.closePad);
  U.$("#pad-cancel").addEventListener("click", U.closePad);
  U.$("#pad-go").addEventListener("click", U.submitPad);

  U.updatePadPreview();
};

U.updatePadPreview = function () {
  const p = U.pad;
  if (!p) return;
  const note = U.$("#pad-note");
  const err = U.$("#pad-err");
  if (!note) return;

  const q = PD.Q.get(`${p.exchange}:${p.tradingsymbol}`);
  const ltpEl = U.$("#pad-ltp");
  if (ltpEl && q) ltpEl.textContent = PD.inr(q.ltp);

  const est =
    p.type === "LIMIT" || p.type === "SL"
      ? p.price
      : q
      ? PD.E.marketPrice(q, p.side)
      : 0;

  const fees = PD.computeCharges({
    segment: p.segment, product: p.product, side: p.side, price: est, qty: p.qty,
  });
  const margin = PD.marginFor({
    segment: p.segment, product: p.product, side: p.side, price: est, qty: p.qty,
  });

  // Band reading + Band Rotation discipline check at the moment of entry.
  let bandLine = "";
  let disciplineLine = "";
  if (PD.B) {
    const key = `${p.exchange}:${p.tradingsymbol}`;
    const r = PD.B.read(key);
    if (r.ready) {
      const zCls = r.z <= -2 ? "up" : r.z >= 2 ? "down" : "dim";
      bandLine = `<div>VWAP ${PD.inr(r.vwap)} <span class="r ${zCls}">${r.z >= 0 ? "+" : ""}${r.z.toFixed(2)}σ${
        r.zone.startsWith("buy") ? " · BUY zone" : r.zone.startsWith("sell") ? " · SELL zone" : ""
      }</span></div>`;
    } else if (r.reason === "warming up") {
      bandLine = `<div class="dim">VWAP bands warming up (${r.ticks || 0} ticks)</div>`;
    }
    const oc = PD.B.oiChange(key);
    if (oc && oc.oi > 0)
      bandLine += `<div class="dim">OI ${PD.B.fmtOi(oc.oi)} · ${oc.pct >= 0 ? "+" : ""}${oc.pct.toFixed(1)}% in ${oc.spanMin}m</div>`;

    const warn = PD.B.disciplineWarning(p.setup, p.side, key);
    if (warn) disciplineLine = `<div style="color:#f0c674;margin-top:4px">&#9888; ${PD.esc(warn)}</div>`;
  }

  const spread = q && q.ask > q.bid ? q.ask - q.bid : 0;
  note.innerHTML = `
    ${bandLine}
    ${disciplineLine}
    <div>Est. fill <span class="r">${est ? PD.inr(est) : "—"}</span></div>
    <div>Value <span class="r">${PD.inr(est * p.qty)}</span></div>
    <div>Margin blocked <span class="r">${PD.inr(margin)}</span></div>
    <div>Charges <span class="r ${fees.total ? "down" : "dim"}">${
    PD.state.settings.realistic ? PD.inr(fees.total) : "off"
  }</span></div>
    ${spread ? `<div class="dim">Spread ${PD.inr(spread)} · bid ${PD.inr(q.bid)} / ask ${PD.inr(q.ask)}</div>` : ""}
    <div class="dim">Free cash ${PD.inr(PD.state.cash)}</div>`;

  const bad = PD.E.validate({
    exchange: p.exchange, tradingsymbol: p.tradingsymbol, segment: p.segment,
    product: p.product, side: p.side, type: p.type, qty: p.qty,
    lotSize: p.lotSize, price: p.price, trigger: p.trigger,
  });
  err.textContent = bad || "";
  const go = U.$("#pad-go");
  if (go) go.disabled = !!bad;
};

U.submitPad = function () {
  const p = U.pad;
  if (!p) return;
  /* submit(), not place(): in a tab that is not the engine leader this forwards
   * the order to whichever tab is, instead of refusing (1.21.0). */
  PD.E.submit({
    exchange: p.exchange,
    tradingsymbol: p.tradingsymbol,
    segment: p.segment,
    product: p.product,
    side: p.side,
    type: p.type,
    qty: p.qty,
    lotSize: p.lotSize,
    price: p.price,
    trigger: p.trigger,
    target: p.target,
    setup: p.setup,
    note: p.note,
    zEntry: (() => {
      if (!PD.B) return null;
      const r = PD.B.read(`${p.exchange}:${p.tradingsymbol}`);
      return r.ready ? Math.round(r.z * 100) / 100 : null;
    })(),
  }).then((o) => {
    if (!o || o.status === "REJECTED") {
      U.toast(`Order reject ho gaya — ${(o && o.message) || "pata nahi kyun"}`, "err");
      U.updatePadPreview();
      return;
    }
    U.closePad();
    U.toast(
      o.status === "COMPLETE"
        ? `${o.side} ${o.qty} ${o.tradingsymbol} — ${PD.inr(o.avgPrice)} pe fill ho gaya`
        : `${o.side} ${o.qty} ${o.tradingsymbol} — order lag gaya, fill ka wait hai`,
      o.status === "COMPLETE" ? "good" : ""
    );
    U.setTab(o.status === "COMPLETE" ? "positions" : "orders");
    U.renderAll();
  });
  return;
};

/* ================= exports ================= */

U.exportOrders = function () {
  const cols = [
    { label: "time", get: (o) => new Date(o.ts).toISOString() },
    { label: "exchange", key: "exchange" },
    { label: "symbol", key: "tradingsymbol" },
    { label: "product", key: "product" },
    { label: "side", key: "side" },
    { label: "type", key: "type" },
    { label: "qty", key: "qty" },
    { label: "price", key: "price" },
    { label: "trigger", key: "trigger" },
    { label: "status", key: "status" },
    { label: "fill_price", key: "avgPrice" },
    { label: "charges", key: "charges" },
    { label: "message", key: "message" },
  ];
  PD.downloadCSV(`paperdesk-orders-${PD.dateStr(Date.now())}.csv`, PD.toCSV(PD.state.orders, cols));
};

U.exportTrades = function () {
  const cols = [
    { label: "time", get: (t) => new Date(t.ts).toISOString() },
    { label: "exchange", key: "exchange" },
    { label: "symbol", key: "tradingsymbol" },
    { label: "product", key: "product" },
    { label: "side", key: "side" },
    { label: "qty", key: "qty" },
    { label: "price", key: "price" },
    { label: "realised", key: "realized" },
    { label: "brokerage", get: (t) => t.chargeBreakdown.brokerage },
    { label: "stt", get: (t) => t.chargeBreakdown.stt },
    { label: "txn", get: (t) => t.chargeBreakdown.txn },
    { label: "sebi", get: (t) => t.chargeBreakdown.sebi },
    { label: "stamp", get: (t) => t.chargeBreakdown.stamp },
    { label: "gst", get: (t) => t.chargeBreakdown.gst },
    { label: "dp", get: (t) => t.chargeBreakdown.dp },
    { label: "total_charges", key: "charges" },
    { label: "setup", key: "setup" },
    { label: "note", key: "note" },
    { label: "entry_sigma", get: (t) => (t.zEntry == null ? "" : t.zEntry) },
  ];
  PD.downloadCSV(`paperdesk-trades-${PD.dateStr(Date.now())}.csv`, PD.toCSV(PD.state.trades, cols));
};

U.exportPositions = function () {
  const rows = Object.values(PD.state.positions);
  const cols = [
    { label: "exchange", key: "exchange" },
    { label: "symbol", key: "tradingsymbol" },
    { label: "product", key: "product" },
    { label: "net_qty", key: "qty" },
    { label: "avg_price", get: (p) => PD.round2(p.avgPrice) },
    { label: "ltp", get: (p) => PD.Q.ltp(`${p.exchange}:${p.tradingsymbol}`) },
    { label: "unrealised", get: (p) => PD.round2(PD.E.unrealized(p)) },
    { label: "realised", get: (p) => PD.round2(p.realized) },
    { label: "charges", get: (p) => PD.round2(p.charges) },
    { label: "margin", get: (p) => PD.round2(p.marginBlocked) },
    { label: "buy_qty", key: "buyQty" },
    { label: "sell_qty", key: "sellQty" },
  ];
  PD.downloadCSV(`paperdesk-positions-${PD.dateStr(Date.now())}.csv`, PD.toCSV(rows, cols));
};

U.exportJSON = function () {
  const blob = new Blob([JSON.stringify(PD.state, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `paperdesk-backup-${PD.dateStr(Date.now())}.json`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
};
