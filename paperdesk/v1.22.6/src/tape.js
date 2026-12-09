/* PaperDesk — TapeMap tape (isolated world, top frame).
 *
 * Polls the local TapeMap server through the service worker every 15s (the
 * server's own refresh cadence — faster buys nothing, the zone arms on a
 * 3-minute close), reduces the payload to a ~4KB tape, and publishes it under
 * its OWN storage key. The paper account's key is written on every fill and
 * must stay small; the tape never rides inside it.
 *
 * Only the leader tab polls (the same Web Locks election that owns the
 * engine), so two Kite tabs never double-poll. Chart frames — including
 * popped-out windows — read the storage key via chart-bridge.js.
 *
 * THE ZONE it carries is §1b's pre-registered rule, armed at d2/u2, and it is
 * UNSCORED. Nothing rendered from this tape may quote the d3 rule's 68.4%.
 */

PD.T = {
  KEY: "pd_tape_v1",
  POLL_MS: 15000,
  IDXS: ["NIFTY", "BANKNIFTY", "SENSEX"],
  last: null,
};

/** "YYYY-MM-DD" + "HH:MM" IST -> epoch ms. IST is UTC+5:30, no DST. */
PD.T.istMs = function (day, hhmm) {
  const d = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(day || ""));
  const t = /^(\d{2}):(\d{2})/.exec(String(hhmm || ""));
  if (!d || !t) return 0;
  return Date.UTC(+d[1], +d[2] - 1, +d[3], +t[1] - 5, +t[2] - 30);
};

/** One side's zone machine -> what the chart needs: latest state + the arm
 * and entry marks, each stamped with real epoch ms. */
/** 1.22.6: the zone rows' fade gate (research-findings §1d), keyed so each
 * arm/entry mark can find its own row: kind|side|bar. Only the ZONE rule --
 * that is the machine zone_state runs. A mark with no row draws as before. */
PD.T.gateMap = function (sig, dayIso) {
  const m = {};
  const rows = sig && Array.isArray(sig.rows) ? sig.rows : [];
  rows.forEach(function (r) {
    // THE DAY IS PART OF THE KEY: a server without the ?day= filter sends every
    // day, and an older day's 11:15 SELL must never colour today's 11:15 mark.
    // No date to check against -> no join at all, never a guess.
    if (!r || r.rule !== "zone" || !r.gate || !dayIso || r.day !== dayIso) return;
    m[(r.kind === "arm" ? "arm" : "entry") + "|" + r.side + "|" + r.t] = r.gate;
  });
  return m;
};

PD.T.reduceZone = function (states, bars, day, side, gates) {
  if (!Array.isArray(states) || !states.length) return null;
  const arms = [];
  const entries = [];
  states.forEach(function (s, i) {
    if (!s) return;
    if (s.arm) {
      arms.push({ ts: PD.T.istMs(day, s.t), rearm: !!s.arm.rearm, band: s.arm.band,
                  gate: (gates && gates["arm|" + side + "|" + s.t]) || null });
    }
    if (s.entry) {
      const bar = Array.isArray(bars) ? bars[i] : null;
      entries.push({
        ts: PD.T.istMs(day, s.t),
        px: bar && bar.fut ? bar.fut.c : null,
        stop: s.entry.stop,
        band: s.entry.band,
        gate: (gates && gates["entry|" + side + "|" + s.t]) || null,
      });
    }
  });
  const last = states[states.length - 1] || {};
  // State TRANSITIONS as [{ts, state}] — the premium charts' zone strip
  // stretches each one to the next. Far smaller than a per-bar series.
  const segs = [];
  let prev = null;
  states.forEach(function (s) {
    if (!s || s.state === prev) return;
    prev = s.state;
    segs.push({ ts: PD.T.istMs(day, s.t), state: s.state });
  });
  return {
    side: side,
    state: last.state || "WAITING",
    ref_px: side === "SELL" ? last.ref_low : last.ref_high,
    level: last.level,
    stop: last.stop,
    candles_left: last.candles_left,
    arms: arms.slice(-12),
    entries: entries.slice(-6),
    segs: segs.slice(-20),
  };
};

/** The OI quadrant off the FUTURES leg: oi_slope x prem_d sign, transitions
 * only. The label vocabulary matches bands.js' in-browser read on purpose —
 * one feature, two sources, never two vocabularies. */
PD.T.reduceQuad = function (bars, day, leg) {
  let label = null, since = 0;
  const ticks = [];
  for (const b of bars || []) {
    const f = b && b[leg || "fut"];
    if (!f || f.oi_slope == null || f.prem_d == null) continue;
    if (!f.oi_slope && !f.prem_d) continue;
    const l = f.oi_slope > 0
      ? (f.prem_d >= 0 ? "long buildup" : "short buildup")
      : (f.prem_d >= 0 ? "short covering" : "long unwinding");
    if (l !== label) {
      label = l;
      since = PD.T.istMs(day, b.t);
      ticks.push({ ts: since, label: l });
    }
  }
  return label ? { label: label, since: since, ticks: ticks.slice(-6) } : null;
};

/** The WHY ribbon's data: squeeze + gamma/pin off /api/chain, quadrant off
 * the bars. The chain half is optional and carries its own build stamp so the
 * chart can drop it independently (3-minute gate). */
PD.T.reduceWhy = function (chain, bars, day) {
  const m = (chain && chain.ok !== false && chain.metrics) || {};
  const sq = m.squeeze || null;
  return {
    chain_at: (chain && chain.built_at) || 0,
    squeeze: sq && sq.side ? {
      score: sq.score, side: sq.side,
      net: sq.unwound_net, rebuilt: sq.rebuilt,
      verdict: sq.verdict, // VERBATIM — rendered as the receipt, never reworded
    } : null,
    gex_regime: m.gex_regime || null,
    mp_dist: m.mp_dist != null ? m.mp_dist : null,
    max_pain: m.max_pain != null ? m.max_pain : null,
    pcr: m.pcr_oi != null ? m.pcr_oi : null,
    quad: PD.T.reduceQuad(bars, day),
  };
};

/** The two mechanics marks that earned chart paint: ABSORPTION (effort vs
 * result) and OI-PEAK-LAG (reversal fuel). Everything else in the event
 * stream is scored noise and stays off the chart. */
PD.T.MARK_KINDS = { "ABSORPTION": 1, "OI-PEAK-LAG": 1 };
/* The 17 narrative kinds. SCORED DEAD as a signal (research-findings §2:
 * risk −0.1 / lean −6.2 vs a +4.1 unconditional control) — every one is
 * OFF unless the operator switches it on with that score in front of them. */
PD.T.OPT_KINDS = ["ARMED", "BAND-BREAK", "BAND-REVERSAL", "BREAK",
  "BUYER-BUILD", "CAMPAIGN", "CHOP", "CLIMAX", "DIVERGENCE", "FLIP-TEST",
  "IGNITION", "PRESS", "SPRING", "SPRING-FAIL", "TRAP", "TRAP-SETTING",
  "TRAP-SPRUNG"];
PD.T.reduceMarks = function (events, day, extra) {
  const out = [];
  for (const ev of events || []) {
    if (!ev) continue;
    if (!PD.T.MARK_KINDS[ev.kind] && !(extra && extra[ev.kind])) continue;
    out.push({
      ts: PD.T.istMs(day, ev.t),
      kind: ev.kind,
      msg: ev.msg || "", // verbatim receipt, surfaced in the panel
      side: (ev.data && ev.data.side) || null,
    });
  }
  return out.slice(-10);
};


/** THE DAY IS A LABEL, NOT A DATE (found 2026-08-24, against the live server).
 * `/api/data` stamps a live session "Aug 24 LIVE" -- a human display string.
 * `istMs` only parses YYYY-MM-DD, so it returned 0 for every row, every arm,
 * entry, quadrant tick and mark landed on 1970-01-01, and `pixelFromDate` put
 * them off-chart. Nothing errored; the layer was simply blank, which is the
 * worst way for this to fail.
 *
 * Resolved WITHOUT inventing a date: an ISO label is used as-is (historical
 * days carry one), otherwise the IST calendar date is derived from `built_at`,
 * the server's own measured build stamp. With neither, there is no date and
 * the tape says so -- timestamps stay 0 and `day_src` reads "none", rather
 * than a plausible-looking today. */
PD.T.dayIso = function (day, builtAt) {
  const s = String(day || "");
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return { iso: s, src: "payload" };
  if (builtAt > 0) {
    const ist = new Date(builtAt * 1000 + 5.5 * 3600000);
    return { iso: ist.toISOString().slice(0, 10), src: "built_at" };
  }
  return { iso: null, src: "none" };
};

/** /api/surface's per-index `day` -> the IV chip, or null. Absent day (no
 * log yet, old server) is a stated null, never a flat story. */
PD.T.reduceIv = function (surface, idx) {
  const d = surface && surface.indices && surface.indices[idx] &&
            surface.indices[idx].day;
  if (!d || !d.open || !d.now) return null;
  return { o: d.open.a, n: d.now.a,
           hi: d.hi ? d.hi.a : null, ht: d.hi ? d.hi.t : null,
           b_o: d.open.b, b_n: d.now.b };
};

/** /api/drag's per-index board -> the tax chip, or null. `frac` is allowed
 * to be null (drag.py refuses to invent a rate) and stays null here. */
PD.T.reduceTax = function (drag, idx) {
  const d = drag && drag.indices && drag.indices[idx];
  if (!d) return null;
  const hi = d.day && d.day.hi;
  return { now: (d.frac === undefined ? null : d.frac),
           side: d.right_side || null,
           hi: hi ? hi.frac : null, ht: hi ? hi.t : null };
};

/** Full /api/data payload + /api/health -> the published tape. `extraKinds`
 * is the operator's opt-in set for the narrative events, none by default. */
PD.T.reduce = function (idx, data, health, chain, extraKinds, surface, drag, sig) {
  const days = (data && data.days) || [];
  const dayJs = days[days.length - 1] || null;
  const bars = (dayJs && dayJs.bars) || [];
  const dayLabel = (dayJs && dayJs.day) || null;
  const dres = PD.T.dayIso(dayLabel, (data && data.built_at) || 0);
  const day = dres.iso;                 // what every ts below is stamped from
  const gates = PD.T.gateMap(sig, day);
  const lastBar = bars[bars.length - 1] || null;
  return {
    idx: idx,
    src: "tape",
    broker: (health && health.broker) || null,
    built_at: (data && data.built_at) || 0,
    fetched_at: Date.now(),
    day: dayLabel,                      // the server's own label, for display
    day_iso: day,                       // the parsed date every ts comes from
    day_src: dres.src,                  // "payload" | "built_at" | "none"
    last_bar_ts: lastBar ? PD.T.istMs(day, lastBar.t) : 0,
    live_error: (data && data.live_error) || null,
    zone: PD.T.reduceZone(dayJs && dayJs.zone_state, bars, day, "BUY", gates),
    zone_sell: PD.T.reduceZone(dayJs && dayJs.zone_state_sell, bars, day, "SELL", gates),
    why: PD.T.reduceWhy(chain, bars, day),
    iv: PD.T.reduceIv(surface, idx),
    tax: PD.T.reduceTax(drag, idx),
    marks: PD.T.reduceMarks(dayJs && dayJs.events, day, extraKinds),
    // Per-leg quadrants for the CE/PE premium charts (their own books).
    quad_ce: PD.T.reduceQuad(bars, day, "ce"),
    quad_pe: PD.T.reduceQuad(bars, day, "pe"),
    // Per-strike OI + session peaks off the chain — the wall chip's row is
    // looked up by the strike parsed from the chart's own symbol.
    strikes: (chain && chain.ok !== false && Array.isArray(chain.strikes)
      ? chain.strikes.map(function (s) {
          return { k: s.k,
                   ce_oi: s.ce && s.ce.oi, pe_oi: s.pe && s.pe.oi,
                   ce_pk: s.ce_pk, pe_pk: s.pe_pk };
        })
      : []),
  };
};

PD.T.publish = function (tape) {
  PD.T.last = tape;
  PD.T.last = tape;   // the panel's own read, no storage round-trip
  try {
    chrome.storage.local.set({ [PD.T.KEY]: tape });
  } catch (e) {
    /* extension context can vanish on update; harmless */
  }
  try {
    if (PD.emit) PD.emit("tape", tape);
  } catch (e) { /* ignore */ }
};

PD.T.tick = function () {
  if (PD.readonly) return; // the leader tab owns the poll, like the engine
  const st = (PD.state && PD.state.settings) || {}; // state loads async at boot
  const idx = PD.T.IDXS.includes(st.tapeIdx) ? st.tapeIdx : "NIFTY";
  try {
    chrome.runtime.sendMessage({ type: "pd:tape", idx: idx }, function (res) {
      if (chrome.runtime.lastError || !res) {
        return PD.T.publish({ idx: idx, src: "none", fetched_at: Date.now(),
          err: "extension worker unreachable" });
      }
      if (!res.ok) {
        // Name the real cause: nine times in ten the server is not running.
        return PD.T.publish({ idx: idx, src: "none", fetched_at: Date.now(),
          err: res.error + " — is the TapeMap server up on 127.0.0.1:8765?" });
      }
      try {
        PD.T.publish(PD.T.reduce(idx, res.data, res.health, res.chain,
                                 st.tapeEvents || null,
                                 res.surface, res.drag, res.gates));
      } catch (e) {
        PD.T.publish({ idx: idx, src: "none", fetched_at: Date.now(),
          err: "bad payload: " + String((e && e.message) || e) });
      }
    });
  } catch (e) {
    /* context gone mid-call; the next tick retries */
  }
};

setTimeout(PD.T.tick, 3000);
setInterval(PD.T.tick, PD.T.POLL_MS);
