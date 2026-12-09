/* PaperDesk — chart bridge (isolated world, ALL frames).
 *
 * Kite renders its ChartIQ chart inside a same-origin iframe (and as a
 * standalone popout page). This script runs in every kite.zerodha.com frame,
 * reads the paper account from extension storage, reduces it to price LEVELS
 * (position averages, stop triggers, limit prices), and posts them into the
 * frame's MAIN world where chart-draw.js paints them onto the chart canvas.
 *
 * Read-only with respect to the page; nothing here touches the chart's own
 * data or Kite's UI.
 */

(function () {
  const KEY = "pd_state_v1";
  const TKEY = "pd_tape_v1";       // the TapeMap tape rides its OWN key (tape.js):
                                   // the account key is written on every fill and
                                   // must stay small, so the tape never rides in it
  const RKEY = "pd_replay";        // replay status (drives the chart veil)
  const RLIVE = "pd_replay_live";  // replay sandbox state (overlays during replay)

  /* Every overlay layer is switchable from Funds > "Chart pe kya draw ho".
   * Defaults are ALL ON, and an old saved state (no chartLayers key) must keep
   * behaving exactly as before — so a missing flag reads as true, never false.
   * Getting that backwards would silently blank her chart on upgrade. */
  const LAYERS = ["pocket", "refuse", "profile", "poc", "cvd", "chain", "hold",
                  "markers", "oihud", "levels", "labels", "tape"];

  function layersFrom(state) {
    const src = (state && state.settings && state.settings.chartLayers) || {};
    const out = {};
    for (const k of LAYERS) out[k] = src[k] !== false;
    return out;
  }

  /** Reduce account state to drawable price levels. Pure — tested in Node. */
  function levelsFrom(state) {
    const out = [];
    if (!state) return out;

    for (const p of Object.values(state.positions || {})) {
      if (!p || !p.qty) continue;
      out.push({
        symbol: p.tradingsymbol,
        price: p.avgPrice,
        kind: p.qty > 0 ? "long" : "short",
        text: `PAPER ${p.qty > 0 ? "+" : ""}${p.qty} @ ${Number(p.avgPrice).toFixed(2)}`,
      });
    }

    for (const o of state.orders || []) {
      if (!o || o.status !== "OPEN") continue;
      if (o.type === "LIMIT" && o.price > 0) {
        out.push({
          symbol: o.tradingsymbol,
          price: o.price,
          kind: "limit",
          text: `PAPER ${o.side} LIMIT ${o.qty}`,
        });
      } else if ((o.type === "SL" || o.type === "SL-M") && o.trigger > 0) {
        out.push({
          symbol: o.tradingsymbol,
          price: o.trigger,
          kind: "stop",
          text: `PAPER ${o.side} ${o.type} ${o.qty}`,
        });
      }
    }
    return out;
  }

  /* FRESHNESS AND THE REPLAY CLOCK: everything below prunes by recency, but
   * during a session replay the state is stamped with REPLAY time (yesterday),
   * not wall time. Judged against the wall clock, all of it looks ancient and
   * vanishes — so every filter takes `now`, and the caller passes the replay
   * clock while a replay runs. */

  /* Session-day cut, mirrored from PD.sessionCut (this file runs standalone in
   * the chart frame). Markers survive the WHOLE session day for the user's
   * end-of-day review screenshot; `now` is the replay clock during replay. */
  function sessionCut(now) {
    const n = now || Date.now();
    const ist = n + 5.5 * 3600000;
    const dayStartIst = ist - (ist % 86400000);
    let cut = dayStartIst - 5.5 * 3600000 + 9 * 3600000; // 09:00 IST, epoch ms
    if (n < cut) cut -= 86400000;
    return cut;
  }

  /** Zone-touch markers — kept for the whole session day. Pure — tested in Node. */
  function eventsFrom(state, now) {
    const cut = sessionCut(now);
    return ((state && state.zoneEvents) || []).filter(
      (e) => e && e.ts >= cut && e.price > 0 && e.symbol
    );
  }

  /** OI spike markers, same freshness rules as zone touches. */
  function oiEventsFrom(state, now) {
    const cut = sessionCut(now);
    return ((state && state.oiEvents) || []).filter(
      (e) => e && e.ts >= cut && e.price > 0 && e.symbol
    );
  }

  /** OI HUD snapshot. Kept for the whole session day — after the close the
   * LAST reading stays on the chart for the end-of-day review screenshot. */
  function bandSnapFrom(state, now) {
    const out = {};
    const snap = (state && state.bandSnap) || {};
    // Bands are a LIVE read, not a session artifact: a stale pocket drawn on a
    // moving chart is worse than no pocket at all. 90s, same reasoning as
    // holdSnap (HANDOVER section 8, retention rule).
    for (const [sym, v] of Object.entries(snap)) {
      if (v && v.sigma > 0 && now - v.at < 90000) out[sym] = v;
    }
    return out;
  }

  function oiSnapFrom(state, now) {
    const out = {};
    const snap = (state && state.oiSnap) || {};
    const cut = sessionCut(now);
    for (const [sym, v] of Object.entries(snap)) {
      if (v && v.oi > 0 && v.at >= cut) out[sym] = v;
    }
    return out;
  }

  /** Order-flow events (big prints, divergences), same freshness rules. */
  function flowEventsFrom(state, now) {
    const cut = sessionCut(now);
    return ((state && state.flowEvents) || []).filter(
      (e) => e && e.ts >= cut && e.price > 0 && e.symbol
    );
  }

  /** CVD + profile snapshot — the session's final picture stays up all day. */
  function flowSnapFrom(state, now) {
    const out = {};
    const snap = (state && state.flowSnap) || {};
    const cut = sessionCut(now);
    for (const [sym, v] of Object.entries(snap)) {
      if (v && Array.isArray(v.series) && v.at >= cut) out[sym] = v;
    }
    return out;
  }

  /** Option-chain snapshot (OI walls, max pain, PCR) — fresh entries only.
   * The chain snapshots every 10s, so allow a little more staleness. */
  function chainSnapFrom(state, now) {
    const out = {};
    const snap = (state && state.chainSnap) || {};
    const cut = sessionCut(now);
    for (const [sym, v] of Object.entries(snap)) {
      if (v && Array.isArray(v.walls) && v.walls.length && v.at >= cut) out[sym] = v;
    }
    return out;
  }

  /** In-trade Hold Assist chip — truly live (60s): a stale in-trade read is
   * worse than none, so if the engine tab goes quiet the chip disappears. */
  function holdSnapFrom(state, now) {
    const out = {};
    const snap = (state && state.holdSnap) || {};
    for (const [sym, v] of Object.entries(snap)) {
      if (v && v.avg > 0 && (now || Date.now()) - v.at < 60000) out[sym] = v;
    }
    return out;
  }

  /** Replay status — the veil only draws while a replay is actually running
   * (fresh heartbeat), so a crashed tab can never leave the chart covered. */
  function replayFrom(st) {
    if (!st || !st.active) return { active: false };
    if (Date.now() - st.at > 2 * 60000) return { active: false };
    return {
      active: true, playing: !!st.playing,
      ts: st.ts, day: st.day || "", t0: st.t0 || 0, t1: st.t1 || 0,
    };
  }

  // Node test harness hook — the browser ignores this.
  if (typeof module !== "undefined" && module.exports) {
    module.exports = { layersFrom, levelsFrom, eventsFrom, oiEventsFrom, oiSnapFrom, bandSnapFrom, flowEventsFrom, flowSnapFrom, chainSnapFrom, replayFrom, holdSnapFrom };
    return;
  }

  // Diagnostic marker: lets the popup confirm the bridge runs in this frame.
  try { window.__pd_bridge = { at: Date.now(), pushes: 0 }; } catch (e) { /* ignore */ }

  /* BEACON (1.18.0). The popup could always probe every frame, but the PANEL
   * could not — it lives in the top frame and cannot see whether the chart
   * frame is drawing. So the frame that owns the engine writes a small beacon
   * to storage and PD.DIAG reads it. Only the engine-owning frame writes, so
   * the multichart view doesn't produce four fighting beacons.
   *
   * Wall clock deliberately (not the replay clock): this measures whether the
   * overlay is ALIVE, which is a real-time question. Same reasoning as
   * PD.R._origNow in the chart RPC. */
  const BEACON = "pd_chart_beacon";
  let beaconAt = 0;
  function beacon() {
    const now = Date.now();
    if (now - beaconAt < 15000) return;   // at most one write per 15s per frame
    beaconAt = now;
    let engine = null;
    try {
      const t = window.__pdChartTest;     // present only in the MAIN world
      if (t && t.status) engine = !!t.status().attached;
    } catch (e) { /* cross-world, expected */ }
    try {
      chrome.storage.local.get(BEACON, (got) => {
        const prev = (got && got[BEACON]) || {};
        // Another frame reported an engine more recently — don't overwrite a
        // healthy report with this frame's "no engine here".
        if (prev.engine === true && engine !== true && now - (prev.at || 0) < 60000) return;
        chrome.storage.local.set({
          [BEACON]: {
            at: now,
            frames: (prev.at && now - prev.at < 60000 ? prev.frames || 1 : 1),
            engine: engine === null ? prev.engine : engine,
            path: location.pathname.slice(0, 40),
          },
        });
      });
    } catch (e) { /* ignore */ }
  }

  function push(state, replay) {
    try {
      if (window.__pd_bridge) { window.__pd_bridge.pushes++; window.__pd_bridge.at = Date.now(); }
      beacon();
      // While replaying, "now" is the replay clock — otherwise nothing the
      // replay produces would ever count as fresh.
      const now = replay && replay.active && replay.ts ? replay.ts : Date.now();
      window.postMessage(
        {
          __paperdesk_levels: levelsFrom(state),
          __paperdesk_events: eventsFrom(state, now),
          __paperdesk_oiEvents: oiEventsFrom(state, now),
          __paperdesk_oiSnap: oiSnapFrom(state, now),
          __paperdesk_bandSnap: bandSnapFrom(state, now),
          __paperdesk_flowEvents: flowEventsFrom(state, now),
          __paperdesk_flowSnap: flowSnapFrom(state, now),
          __paperdesk_chainSnap: chainSnapFrom(state, now),
          __paperdesk_holdSnap: holdSnapFrom(state, now),
          __paperdesk_layers: layersFrom(state),
          __paperdesk_replay: replay || { active: false },
        },
        window.location.origin
      );
    } catch (e) {
      /* ignore */
    }
  }

  /* The tape is pushed SEPARATELY from the account push, and unconditionally:
   * `null` is a real value here (it blanks a stale overlay), which is why
   * chart-draw tests `"__paperdesk_tape" in d` rather than truthiness. */
  function pushTape(tape) {
    try {
      window.postMessage({ __paperdesk_tape: tape || null }, window.location.origin);
    } catch (e) { /* ignore */ }
  }

  async function refresh() {
    try {
      const got = await chrome.storage.local.get([KEY, RKEY, RLIVE, TKEY]);
      const replay = replayFrom(got[RKEY]);
      pushTape(got[TKEY]);
      // During a replay the chart shows the REPLAY session's positions and
      // markers, not the live account's — that's the session being retraded.
      push(replay.active ? got[RLIVE] || {} : got[KEY], replay);
    } catch (e) {
      /* extension context can vanish on update; harmless */
    }
  }

  /* Chart RPC mailbox: the panel writes pd_chart_req, we relay it into this
   * frame's MAIN world; if this frame owns the ChartIQ engine, chart-draw.js
   * answers and we write pd_chart_res back. Frames without an engine relay
   * the request but never hear an answer — so exactly one frame responds. */
  const REQ = "pd_chart_req";
  const RES = "pd_chart_res";
  let lastReqId = null;

  const STUDY = "pd_study_snap";

  window.addEventListener("message", (ev) => {
    if (ev.source !== window) return;
    const d = ev.data;
    if (!d) return;
    if (d.__paperdesk_chartres) {
      try { chrome.storage.local.set({ [RES]: d.__paperdesk_chartres }); } catch (e) { /* ignore */ }
      return;
    }
    /* LIVE STUDY SNAPSHOT (1.19.0) — the chart's own VWAP + band ladder on its
     * way to bands.js, which no longer computes sigma itself.
     *
     * Keyed BY SYMBOL, not overwritten wholesale: the multichart view has three
     * frames posting three different instruments, and the last writer must not
     * erase the other two. Entries older than 3 minutes are dropped on write so
     * a closed chart's numbers cannot linger and be mistaken for live. */
    if (d.__paperdesk_studysnap) {
      const snap = d.__paperdesk_studysnap;
      if (!snap || !snap.symbol) return;
      try {
        chrome.storage.local.get(STUDY, (got) => {
          const all = (got && got[STUDY]) || {};
          const now = Date.now();
          for (const [k, v] of Object.entries(all)) {
            if (!v || now - (v.at || 0) > 180000) delete all[k];
          }
          all[snap.symbol] = snap;
          try { chrome.storage.local.set({ [STUDY]: all }); } catch (e) { /* ignore */ }
        });
      } catch (e) { /* ignore */ }
    }
  });

  try {
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area !== "local") return;
      if (changes[KEY] || changes[RKEY] || changes[RLIVE]) refresh();
      if (changes[TKEY]) pushTape(changes[TKEY].newValue);
      if (changes[REQ]) {
        const req = changes[REQ].newValue;
        if (req && req.id && req.id !== lastReqId && Date.now() - (req.at || 0) < 15000) {
          lastReqId = req.id;
          try { window.postMessage({ __paperdesk_chartreq: req }, window.location.origin); } catch (e) { /* ignore */ }
        }
      }
    });
  } catch (e) {
    /* ignore */
  }

  refresh();
  // The chart frame can load before the first save lands; a slow heartbeat
  // keeps it converged without being chatty.
  setInterval(() => {
    if (!document.hidden) refresh();
  }, 20000);
})();
