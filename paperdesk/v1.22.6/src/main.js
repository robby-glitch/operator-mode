/* PaperDesk — boot.
 *
 * Deliberately noisy on failure: if anything here throws, the user gets a
 * visible red bar explaining what broke instead of a silently absent panel.
 */

(async function () {
  // Re-injection is a supported path, not an error: the repair button in the
  // toolbar popup injects these same files. Tear down the previous run's timers
  // and listeners rather than bailing out and leaving a half-dead panel.
  const REBOOT = !!window.__paperdesk_booted;
  window.__paperdesk_booted = true;

  const log = (...a) => console.log("[PaperDesk]", ...a);

  if (REBOOT) {
    log("re-injected — restarting cleanly");
    try {
      if (window.__pd_quoteTimer) clearInterval(window.__pd_quoteTimer);
      if (window.__pd_guardTimer) clearInterval(window.__pd_guardTimer);
      if (window.__pd_streamTimer) clearInterval(window.__pd_streamTimer);
      if (window.__pd_chainTimer) clearInterval(window.__pd_chainTimer);
      if (window.__pd_recFlushTimer) clearInterval(window.__pd_recFlushTimer);
      if (window.__pd_replayTimer) clearInterval(window.__pd_replayTimer);
      if (window.__pd_storageListener)
        chrome.storage.onChanged.removeListener(window.__pd_storageListener);
      if (window.__pd_studyListener)
        chrome.storage.onChanged.removeListener(window.__pd_studyListener);
      if (window.__pd_stateTimer) clearInterval(window.__pd_stateTimer);
    } catch (e) {
      /* ignore */
    }
  }

  /** Last-resort visible error, so a broken boot is never silent. */
  function panic(stage, err) {
    console.error("[PaperDesk] boot failed at", stage, err);
    try {
      const bar = document.createElement("div");
      bar.id = "paperdesk-panic";
      bar.style.cssText =
        "position:fixed;top:0;left:0;right:0;z-index:2147483647;background:#7f1d1d;color:#fff;" +
        "font:12px/1.5 system-ui,sans-serif;padding:8px 12px;display:flex;gap:10px;align-items:center;";
      bar.textContent = `PaperDesk failed to start (${stage}): ${
        err && err.message ? err.message : err
      }`;
      const x = document.createElement("button");
      x.textContent = "dismiss";
      x.style.cssText =
        "margin-left:auto;background:#fff;color:#7f1d1d;border:0;border-radius:3px;padding:3px 9px;cursor:pointer;font:inherit;font-weight:700";
      x.onclick = () => bar.remove();
      bar.appendChild(x);
      (document.body || document.documentElement).appendChild(bar);
    } catch (e) {
      /* nothing left to try */
    }
  }

  try {
    await PD.load();
    PD.getCharges();
  } catch (e) {
    return panic("loading saved state", e);
  }

  // Heartbeat: proves to the toolbar popup that the content script is alive on
  // this page. Without it a fresh install looks identical to a dead one.
  try {
    await chrome.storage.local.set({
      pd_alive: { at: Date.now(), url: location.href, version: PD.VERSION },
    });
    PD.save();
  } catch (e) {
    log("heartbeat failed (not fatal)", e);
  }

  try {
    PD.state.watchlist.forEach((w) => PD.Q.subscribe(`${w.exchange}:${w.tradingsymbol}`));
    Object.values(PD.state.positions).forEach((p) => {
      if (p.qty !== 0) PD.Q.subscribe(`${p.exchange}:${p.tradingsymbol}`);
    });
    PD.state.orders.forEach((o) => {
      if (o.status === "OPEN") PD.Q.subscribe(`${o.exchange}:${o.tradingsymbol}`);
    });
    PD.on("quotes", () => PD.E.onTick());
  } catch (e) {
    return panic("restoring subscriptions", e);
  }

  try {
    await PD.UI.mount();
  } catch (e) {
    return panic("mounting the panel", e);
  }

  if (!PD.UI.host || !PD.UI.host.isConnected) {
    return panic("mounting the panel", new Error("panel host was not attached to the page"));
  }

  /* Live prices arrive from the page tap (src/ws-tap.js) as postMessage
   * batches. Ticks identify instruments by numeric token, so the instrument
   * dumps must be in memory before any of it means anything — load them at
   * boot rather than waiting for the user's first search. */
  window.addEventListener("message", (ev) => {
    if (ev.source !== window) return;
    const d = ev.data;
    if (!d || !d.__paperdesk_ticks) return;
    try {
      PD.Q.onTicks(d.__paperdesk_ticks);
    } catch (e) {
      log("tick handling failed", e);
    }
  });

  (async () => {
    // BFO carries SENSEX F&O — the auto-pilot's third index lives there.
    for (const seg of ["NSE", "NFO", "BFO"]) {
      try {
        await PD.Inst.load(seg);
        const n = PD.Q.buildTokenMap();
        log(`instrument list ready: ${seg} (${n} tokens mapped)`);
        PD.emit("instruments", seg);
      } catch (e) {
        log(`could not load the ${seg} instrument list`, e);
        PD.emit("instruments-error", String(e && e.message ? e.message : e));
      }
    }
    // Now that tokens are known, ask the stream for everything we track —
    // watchlist, open positions, resting orders. This keeps stop-losses live
    // even when the user is on a different Kite watchlist tab.
    const n = PD.Q.requestStream(Array.from(PD.Q.subs));
    if (n) log(`requested live stream for ${n} instrument(s)`);
    // Bring back the option chain the user had loaded before the reload.
    if (PD.C && PD.state.chainSel) {
      PD.C.restore().catch((e) => log("chain restore failed", e));
    }
    // The stream may reconnect at any time; re-request periodically so a
    // Kite reconnect can't silently drop our subscriptions.
    window.__pd_streamTimer = setInterval(() => {
      if (!document.hidden) PD.Q.requestStream(Array.from(PD.Q.subs));
    }, 30000);
  })();

  /* Leader election. Two Kite tabs both running the matching engine against
   * one shared account is a double-fill machine. The Web Locks API gives us a
   * free cross-tab mutex: whoever holds "paperdesk_engine" runs the engine;
   * everyone else is a read-only viewer until the leader tab closes, at which
   * point the browser hands the lock (and the engine) to the next tab. */
  /* MOVING THE ENGINE (1.21.0). The lock alone decided this, first-come, and
   * she could not change it — so on the MULTICHART tab, which is where she
   * actually works, the panel was stuck on VIEW ONLY while the engine sat in a
   * tab she wasn't looking at. Now a follower can ASK, and the leader hands
   * over: the request goes through storage, the leader releases its lock, and
   * the asker (already queued) is granted it by the browser.
   *
   * Still exactly one engine at a time — that guarantee is the reason the lock
   * exists (two tabs matching orders against one account = double fills). */
  PD.LEADER_KEY = "pd_leader_claim";
  PD._releaseLeader = null;

  function holdLeadership() {
    return new Promise((resolve) => { PD._releaseLeader = resolve; });
  }

  function becomeLeader(reason) {
    PD.readonly = false;
    if (PD.UI.syncReadonly) PD.UI.syncReadonly();
    try { PD.UI.renderAll(); } catch (e) { /* ignore */ }
    log("this tab is the engine leader" + (reason ? " — " + reason : ""));
    return holdLeadership();
  }

  function queueForLeadership() {
    try {
      navigator.locks.request("paperdesk_engine", async () => {
        await PD.load();                 // adopt whatever the old leader saved
        becomeLeader("handover");
        PD.UI.toast("Ab paper engine IS tab pe chal raha hai", "good");
        return holdLeadership();
      });
    } catch (e) { log("could not queue for leadership", e); }
  }

  /** Called from the panel: "run the engine in THIS tab". */
  PD.claimEngine = function () {
    if (!PD.readonly) return false;
    if (!(navigator.locks && navigator.locks.request)) return false;
    queueForLeadership();                                  // get in line first
    try {
      chrome.storage.local.set({
        [PD.LEADER_KEY]: { by: PD.TAB_ID, at: Date.now() },  // then ask them to step down
      });
    } catch (e) {
      if (PD.isDeadContext && PD.isDeadContext(e)) return PD.noteDead(), false;
    }
    PD.UI.toast("Doosre tab se engine maanga hai — ek pal me aa jayega");
    return true;
  };

  try {
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area !== "local" || !changes[PD.LEADER_KEY]) return;
      const c = changes[PD.LEADER_KEY].newValue;
      if (!c || c.by === PD.TAB_ID || PD.readonly) return;
      // We are the leader and another tab wants it. Step down, then get back
      // in line so this tab can take over again later.
      log("another tab claimed the engine — stepping down");
      PD.readonly = true;
      if (PD.UI.syncReadonly) PD.UI.syncReadonly();
      PD.UI.toast("Engine doosre tab pe chala gaya — ye tab ab VIEW ONLY hai");
      const release = PD._releaseLeader;
      PD._releaseLeader = null;
      if (release) release();
      setTimeout(queueForLeadership, 1500);   // let the asker win the queue
    });
  } catch (e) { /* orphaned tab; the banner already says so */ }

  try {
    if (navigator.locks && navigator.locks.request) {
      // NOT awaited: the winner's callback intentionally never resolves while it
      // holds the lock, so awaiting here would hang the whole boot.
      navigator.locks.request("paperdesk_engine", { ifAvailable: true }, async (lock) => {
        if (lock) return becomeLeader("");
        PD.readonly = true;
        log("another tab owns the engine — read-only here");
        if (PD.UI.syncReadonly) PD.UI.syncReadonly();
        queueForLeadership();   // takes over when the leader closes or hands off
      });
    }
  } catch (e) {
    log("leader election unavailable — assuming sole tab", e);
  }

  try {
    PD.Q.start();
  } catch (e) {
    log("price feed failed to start", e);
  }

  /* The multichart page has no ticker socket of its own — see the relay note in
   * quotes.js. Whichever tab HAS the feed shares it; whichever tab lacks one
   * lives off the share. Cheap either way: one small write per second, and only
   * while a feed is actually alive. */
  /* One account across every tab: adopt what other tabs write, and serve
   * order requests when this tab is the one holding the engine lock. */
  try {
    PD.watchRemoteState();
    PD.E.serveRequests();
  } catch (e) {
    log("cross-tab state sync failed to start", e);
  }

  try {
    PD.Q.startRelay();
  } catch (e) {
    log("cross-tab quote relay failed to start (not fatal)", e);
  }

  // Session recorder: capture the day's ticks so evenings can replay them.
  try {
    if (PD.R) PD.R.init();
  } catch (e) {
    log("session recorder failed to start (not fatal)", e);
  }

  // Kite is a single-page app. If a re-render ever detaches our host, put it back.
  window.__pd_guardTimer = setInterval(() => {
    try {
      if (PD.UI.host && !PD.UI.host.isConnected) {
        (document.body || document.documentElement).appendChild(PD.UI.host);
        log("panel re-attached after a page re-render");
      }
    } catch (e) {
      /* ignore */
    }
  }, 5000);

  /* THE STUDY SNAPSHOT FEED (1.19.0).
   *
   * chart-draw (chart frame, MAIN world) posts her VWAP + band ladder;
   * chart-bridge writes it to storage under pd_study_snap; this mirrors it into
   * PD.state.studySnap where bands.js reads it. Storage is the hop because the
   * chart lives in another frame and another world — same reason the overlay is
   * split in two halves.
   *
   * NOT written back to pd_state_v1: it is live chart data, re-supplied every
   * few seconds, and persisting it would let a stale ladder survive a reload
   * and look current. Held in memory only, exactly like the refusal rule wants.
   */
  try {
    const pullStudy = async () => {
      try {
        const got = await chrome.storage.local.get("pd_study_snap");
        PD.state.studySnap = got.pd_study_snap || {};
      } catch (e) { /* ignore */ }
    };
    await pullStudy();
    window.__pd_studyListener = (changes, area) => {
      if (area !== "local" || !changes.pd_study_snap) return;
      PD.state.studySnap = changes.pd_study_snap.newValue || {};
    };
    chrome.storage.onChanged.addListener(window.__pd_studyListener);
  } catch (e) {
    log("study snapshot feed unavailable (not fatal)", e);
  }

  // React to the pause switch being flipped from the toolbar popup.
  try {
    window.__pd_storageListener = (changes, area) => {
      if (area !== "local" || !changes[PD.STORE_KEY]) return;
      const next = changes[PD.STORE_KEY].newValue;
      if (!next || !next.settings) return;
      const paused = !!next.settings.paused;
      if (paused !== PD.state.settings.paused) {
        PD.state.settings.paused = paused;
        PD.UI.syncPause();
        PD.UI.toast(paused ? "Paused from the toolbar" : "Resumed from the toolbar");
      }
    };
    chrome.storage.onChanged.addListener(window.__pd_storageListener);
  } catch (e) {
    log("storage listener failed (not fatal)", e);
  }

  console.log(
    `%c PaperDesk ${PD.VERSION} %c running — simulated orders only, no real trades `,
    "background:#f0a500;color:#1a1200;font-weight:700;border-radius:3px 0 0 3px;padding:2px 6px",
    "background:#232b37;color:#e6edf5;border-radius:0 3px 3px 0;padding:2px 6px"
  );
})();
