/* PaperDesk — ChartIQ overlay (MAIN world, ALL frames).
 *
 * Two ChartIQ facilities make a price-accurate overlay possible without
 * touching the chart's internals:
 *
 *   engine.append("draw", fn)          — run fn after every chart repaint
 *   engine.pixelFromPrice(price,panel) — the y pixel for a price, current scale
 *
 * ENGINE DISCOVERY: textbook ChartIQ exposes the engine as window.stxx, but
 * Kite builds don't always put it there (field-verified: a user's chart frame
 * had no stxx global at all). ChartIQ itself, however, always records every
 * engine it creates in CIQ.ChartEngine.registeredContainers, and stamps the
 * chart container element with `.stx`. We try all of those, in order.
 *
 * Levels arrive from chart-bridge.js via postMessage. Everything is drawn on
 * the chart's own canvas AFTER ChartIQ has painted, so we can never corrupt
 * its render — the worst failure mode is our lines simply not appearing.
 * On Kite's TradingView charts none of this exists and the file idles.
 */

(function () {
  // Versioned takeover: a newer injection replaces an older one instead of
  // silently no-oping behind it (MAIN-world globals survive extension updates).
  const DRAW_V = 10;  // 1.22.6: fade-gate greys on zone marks. 1.22.2: IV/tax chips on the VPIN line. 1.22.1: VPIN line. 1.20.4: per-layer switches.
                      // 1.18.0: theme + pocket. See §9.2 —
                      // a material change to this file MUST bump DRAW_V, or an
                      // older copy keeps running behind the new one.
  if (window.__pd_chartdraw_v && window.__pd_chartdraw_v >= DRAW_V) return;
  window.__pd_chartdraw_v = DRAW_V;
  if (window.__pd_chartdraw_timer) { try { clearInterval(window.__pd_chartdraw_timer); } catch (e) { /* ignore */ } }

  let levels = [];
  let events = [];
  let oiEvents = [];
  let oiSnap = {};
  let bandSnap = {};
  let flowEvents = [];
  let flowSnap = {};
  let chainSnap = {};
  let holdSnap = {};
  let tape = null;          // the TapeMap tape (zone / why / marks) -- tape.js
  let replay = { active: false };

  /* WHICH LAYERS MAY PAINT (1.20.4). Sent by chart-bridge from her settings.
   * A missing key means ON — an old saved state must not blank the chart. */
  let layers = {};
  const on = (k) => layers[k] !== false;

  const COLORS = {
    long: "#26a69a",
    short: "#ef5350",
    stop: "#f0a500",
    limit: "#4184f3",
  };
  const DASH = { long: [], short: [], stop: [6, 4], limit: [6, 4] };

  /* ---------- THEME (new in 1.18.0) ----------
   *
   * settings.theme existed since 1.0 and was never read by anything, while this
   * file hardcoded a LIGHT palette: an rgb(246,247,249) replay veil, white
   * label plates, dark label text. On a light Kite chart that is correct and on
   * a dark one the veil is a white slab and the text disappears. The panel was
   * dark-only and the overlay was light-only, and neither knew.
   *
   * Rather than trust a setting the user has to maintain, sample what the chart
   * is ACTUALLY painted on: read the computed background of the chart container
   * and measure its luminance. Falls back to light — the old behaviour — if the
   * background can't be read, so the worst case is exactly what shipped before.
   */
  let THEME = null;         // resolved lazily, re-checked when the engine changes
  let THEME_AT = 0;

  function luminanceOf(css) {
    const m = /rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)/.exec(String(css || ""));
    if (!m) return null;
    const [r, g, b] = [+m[1] / 255, +m[2] / 255, +m[3] / 255];
    const f = (c) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  }

  const PALETTE = {
    light: {
      veil: "rgb(246,247,249)",
      veilEdge: "rgba(190,197,208,0.35)",
      veilText: "#8b95a4",
      plate: "rgba(255,255,255,0.92)",
      plateText: "#22262e",
      hudText: "rgba(40,46,56,0.92)",
      pocket: "rgba(38,166,154,0.10)",
      pocketLine: "rgba(38,166,154,0.55)",
      refuse: "rgba(176,106,214,0.10)",
      refuseLine: "rgba(176,106,214,0.45)",
    },
    dark: {
      veil: "rgb(18,21,27)",
      veilEdge: "rgba(120,132,148,0.35)",
      veilText: "#9aa8ba",
      plate: "rgba(20,24,31,0.92)",
      plateText: "#e6edf5",
      hudText: "rgba(230,237,245,0.92)",
      pocket: "rgba(38,166,154,0.14)",
      pocketLine: "rgba(38,166,154,0.65)",
      refuse: "rgba(176,106,214,0.14)",
      refuseLine: "rgba(176,106,214,0.55)",
    },
  };

  function theme(stx) {
    const now = Date.now();
    if (THEME && now - THEME_AT < 5000) return THEME;
    THEME_AT = now;
    let mode = "light";
    try {
      const el = (stx && stx.chart && stx.chart.container) || (stx && stx.container);
      if (el && typeof getComputedStyle === "function") {
        let node = el, lum = null;
        // Walk up until a non-transparent background is found.
        for (let i = 0; i < 5 && node; i++, node = node.parentElement) {
          const bg = getComputedStyle(node).backgroundColor;
          if (bg && !/rgba\(0,\s*0,\s*0,\s*0\)|transparent/.test(bg)) {
            lum = luminanceOf(bg);
            if (lum != null) break;
          }
        }
        if (lum != null && lum < 0.4) mode = "dark";
      }
    } catch (e) { /* fall back to light — the pre-1.18.0 behaviour */ }
    THEME = PALETTE[mode];
    THEME.mode = mode;
    return THEME;
  }

  const norm = (s) => String(s || "").toUpperCase().replace(/[\s-]+/g, "");

  /* A zone touch, pinned to its exact candle and price: halo ring at the touch,
   * an arrow pointing into the expected rotation, and the σ-reading beside it.
   * Precise where a hand-drawn circle is approximate — and it survives scroll,
   * zoom and timeframe changes because it re-projects on every repaint. */
  function drawEventMarker(stx, ctx, panel, left, right, ev) {
    let x, y;
    try {
      x = stx.pixelFromDate(new Date(ev.ts), stx.chart);
      y = stx.pixelFromPrice(ev.price, panel);
    } catch (e) {
      return;
    }
    if (!isFinite(x) || !isFinite(y)) return;
    if (x <= left + 6 || x >= right - 6) return;
    if (y <= panel.top + 6 || y >= panel.bottom - 6) return;

    /* Blast marker: the coil broke here. A bolt + label in amber, offset on
     * the side price came FROM so it never sits on the breakout candle. */
    if (ev.zone === "blast") {
      const up = ev.dir === 1;
      ctx.save();
      ctx.strokeStyle = "#f0a500";
      ctx.fillStyle = "#f0a500";
      ctx.lineWidth = 2;
      ctx.beginPath();               // lightning bolt
      ctx.moveTo(x - 3, up ? y + 22 : y - 22);
      ctx.lineTo(x + 2, up ? y + 13 : y - 13);
      ctx.lineTo(x - 1, up ? y + 12 : y - 12);
      ctx.lineTo(x + 3, up ? y + 4 : y - 4);
      ctx.stroke();
      ctx.font = "700 9px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = up ? "top" : "alphabetic";
      const label = `BLAST ${up ? "▲" : "▼"} coil toota (${ev.z >= 0 ? "+" : ""}${Number(ev.z).toFixed(1)}σ)`;
      const w = ctx.measureText(label).width + 8;
      const ly = up ? y + 26 : y - 26;
      ctx.fillStyle = "rgba(255,255,255,0.85)";
      ctx.fillRect(x - w / 2, up ? ly - 1 : ly - 9, w, 11);
      ctx.fillStyle = "#b47b00";
      ctx.fillText(label, x, ly);
      ctx.restore();
      return;
    }

    const buy = ev.zone === "buy";
    const color = buy ? "#26a69a" : "#ef5350";
    const dir = buy ? 1 : -1; // buy: marker sits below the touch, arrow points up

    ctx.save();
    // halo ring at the exact touch price
    ctx.beginPath();
    ctx.arc(x, y, 6, 0, Math.PI * 2);
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.globalAlpha = 0.9;
    ctx.stroke();
    // arrow pointing into the rotation
    ctx.beginPath();
    ctx.moveTo(x, y + dir * 10);
    ctx.lineTo(x - 5, y + dir * 21);
    ctx.lineTo(x + 5, y + dir * 21);
    ctx.closePath();
    ctx.globalAlpha = 1;
    ctx.fillStyle = color;
    ctx.fill();
    // σ label
    ctx.font = "9.5px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.fillStyle = color;
    ctx.textAlign = "center";
    ctx.textBaseline = buy ? "top" : "alphabetic";
    ctx.fillText(
      `${ev.z >= 0 ? "+" : ""}${Number(ev.z).toFixed(1)}σ`,
      x,
      y + dir * 24 + (buy ? 0 : 0)
    );

    /* The storyboard: what the tool read at THIS touch, written right under
     * (buy) or above (sell) the marker — the mentor's note on the chart. */
    if (ev.verdict && ev.verdict.label) {
      const v = ev.verdict;
      const vcol = v.tone === "good" ? "#1e8e7e" : v.tone === "bad" ? "#d43f3c" : "#b8860b";
      ctx.font = "8.5px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = buy ? "top" : "alphabetic";
      const lines = [];
      if (v.bits && v.bits.length) lines.push(v.bits.join(" · "));
      lines.push(v.label);
      for (let i = 0; i < lines.length; i++) {
        const ly = buy ? y + 36 + i * 11 : y - 36 - (lines.length - 1 - i) * 11;
        // Soft backing so the note stays readable over candles.
        const w = ctx.measureText(lines[i]).width + 8;
        ctx.fillStyle = "rgba(255,255,255,0.82)";
        ctx.fillRect(x - w / 2, buy ? ly - 1 : ly - 9, w, 11);
        ctx.fillStyle = i === lines.length - 1 ? vcol : "#5a6779";
        if (i === lines.length - 1) ctx.font = "700 8.5px -apple-system, Segoe UI, Roboto, sans-serif";
        ctx.fillText(lines[i], x, ly);
      }
    }
    ctx.restore();
  }

  /* Attach/draw beacon so the toolbar popup can diagnose "overlay not
   * drawing" without DevTools — the #1 hardest bug class to see from outside. */
  const beacon = { attached: false, draws: 0, lastDraw: 0, replayActive: false, lastSkip: "", foundVia: "" };

  let engine = null; // the ChartIQ engine we've attached to

  /** Find the ChartIQ engine wherever this Kite build put it. */
  /* ENGINE DISCOVERY.
   *
   * Hardened in 1.18.2 against the user's own Chart Collector research, which
   * drives the same ChartIQ build from Playwright and had already solved this:
   *
   *   - DUCK-TYPE the engine instead of trusting a name. An object with
   *     setPeriodicity + setRange + chart IS the engine, wherever it was found.
   *     Checking `.chart` alone can match a half-built object.
   *   - Kite runs the WEB-COMPONENTS build, so the engine hangs off the <cq-*>
   *     custom elements as element.stx. Those selectors go BEFORE the generic
   *     .chartContainer scan because they are what actually exist here.
   *   - Brute-scan every element as the last resort. Slow, but it runs once on a
   *     cache miss and it is the difference between working and not on a build
   *     whose DOM has been renamed.
   */
  /* TWO TIERS (1.20.0). A full engine has setPeriodicity + setRange — that is
   * what `frame` needs. But DRAWING needs neither: it uses chart.panel,
   * chart.context, pixelFromPrice, pixelFromDate. So do `collect`
   * (chart.dataSet) and the study probe. Rejecting a partial engine outright
   * therefore trades a rare problem for a total one — no overlay, no import,
   * no probe — and reports it as "no engine in this frame", which is
   * indistinguishable from a frame that genuinely has no chart (the same
   * misdiagnosis 1.18.0 fixed in the beacon). PREFER full, ACCEPT drawable,
   * and record which, so the popup can say so. */
  function isDrawable(o) {
    try {
      return !!o && typeof o === "object" && !!o.chart &&
        typeof o.pixelFromPrice === "function";
    } catch (e) { return false; }
  }

  function isFullEngine(o) {
    try {
      return isDrawable(o) &&
        typeof o.setPeriodicity === "function" &&
        typeof o.setRange === "function";
    } catch (e) { return false; }
  }

  /* Discovery predicate: `.chart` PLUS at least one thing only a real chart
   * engine carries. Loose enough that a partial engine is still found (and can
   * still draw / be collected from), strict enough that a half-built object
   * with a bare `.chart` property is not mistaken for one. Each consumer then
   * checks what IT actually needs and refuses with a precise reason. */
  function isEngine(o) {
    try {
      if (!o || typeof o !== "object" || !o.chart) return false;
      return typeof o.pixelFromPrice === "function" ||
             typeof o.setRange === "function" ||
             typeof o.append === "function" ||
             !!o.chart.dataSet || !!o.chart.masterData;
    } catch (e) { return false; }
  }

  function findEngine() {
    // Two passes: a full engine wins outright; a partial one is still better
    // than nothing and is labelled as such.
    const full = scanFor(isFullEngine, "");
    if (full) return full;
    const any = scanFor(isEngine, " (partial — no setRange/setPeriodicity)");
    return any;
  }

  function scanFor(pred, tag) {
    try {
      // 1. legacy globals — free when present, absent on her build
      if (pred(window.stxx)) { beacon.foundVia = "window.stxx" + tag; return window.stxx; }
      if (pred(window.stx)) { beacon.foundVia = "window.stx" + tag; return window.stx; }

      // 2. ChartIQ's own registry
      const CIQ = window.CIQ;
      if (CIQ && CIQ.ChartEngine && Array.isArray(CIQ.ChartEngine.registeredContainers)) {
        for (const c of CIQ.ChartEngine.registeredContainers) {
          if (pred(c && c.stx)) { beacon.foundVia = "CIQ.registeredContainers" + tag; return c.stx; }
        }
      }

      // 3. the web-component elements — the path that wins on Kite
      for (const sel of ["cq-context", "cq-lookup", "cq-toggle", ".chartContainer",
                         "[class*=chartContainer]", "[class*=chart-container]"]) {
        let els;
        try { els = document.querySelectorAll(sel); } catch (e) { continue; }
        for (const el of els) {
          if (pred(el && el.stx)) { beacon.foundVia = "element.stx (" + sel + ")" + tag; return el.stx; }
        }
      }

      // 4. brute scan — last resort, survives a renamed DOM
      for (const el of document.querySelectorAll("*")) {
        if (pred(el && el.stx)) { beacon.foundVia = "brute-scan element.stx" + tag; return el.stx; }
      }
    } catch (e) { /* keep looking on the next tick */ }
    return null;
  }

  /* ------------------------- TapeMap zone layer -------------------------
   * THE ZONE (§1b) painted from the server's own state machine. Rules that
   * shape every stroke here:
   *   - price-anchored lines (REF / entry / stop) draw ONLY on the FUT chart:
   *     the tape runs on the monthly future, and the spot sits ~80 pts away.
   *   - arm carets live in the GUTTER, time-anchored: the server's lows can
   *     differ from Kite's candle by up to a few points (known band-source
   *     mismatch), so we never pin a mark to a price we are unsure of.
   *   - a stale tape dims to 40% and the countdown renders "—", never a
   *     silently-decrementing number.
   *   - the label says "unscored". The zone rule has an n of zero; nothing
   *     here may borrow the d3 rule's 68.4%.
   */
  const ZONE_STALE_S = 150;
  /* The tape's text furniture lives in ONE right-aligned column so it cannot
   * fight the two corners 1.21.1 already uses: the volume-profile legend
   * (two lines, right-aligned, panel.top+12 and +23) and -- on the left --
   * Kite's own symbol and OHLC readout. Both collisions were visible on the
   * first live chart, 2026-08-24: the HUD printed through "volume profile"
   * and the GEX chip sat under Kite's C/L figures. Tune these two if her
   * layout moves; nothing else depends on them. */
  const TAPE_HUD_DY = 36;       // clears the profile legend when it is on
  const TAPE_CHIP_DY = 15;      // chip row sits directly under the HUD

  function tapeIdxOf(sym) {
    if (sym.indexOf("BANKNIFTY") === 0 || sym.indexOf("NIFTYBANK") === 0) return "BANKNIFTY";
    if (sym.indexOf("SENSEX") === 0) return "SENSEX";
    if (sym.indexOf("NIFTY") === 0) return "NIFTY";
    return null;
  }

  /** Only the index/future charts get the zone; option charts are phase 3. */
  function isIndexChart(sym) {
    return !/\d(CE|PE)$/.test(sym);
  }

  function drawTape(stx, ctx, panel, left, right, sym) {
    if (!tape) return;
    if (tapeIdxOf(sym) !== tape.idx) return;
    // 1.22.0: plates take the sampled chart theme, never a hardcoded
    // white -- a light chip on a dark chart is invisible.
    const th = theme(stx);

    const ageS = tape.built_at
      ? Math.round(Date.now() / 1000 - tape.built_at)
      : Math.round((Date.now() - (tape.fetched_at || 0)) / 1000);
    const bad = tape.src !== "tape";
    const stale = !bad && ageS > ZONE_STALE_S;

    // HUD tag, top-right: which tape, from which broker, how old.
    ctx.save();
    ctx.font = "10px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "top";
    ctx.fillStyle = bad || stale ? "#ef5350" : th.hudText;
    const hud = bad
      ? `no tape — ${tape.err || "unreachable"}`
      : `TAPE ${tape.idx} · ${tape.broker || "?"} · ${ageS}s${stale ? " STALE" : ""}`;
    const hudY = panel.top + (on("profile") ? TAPE_HUD_DY : 4);
    ctx.fillText(hud, right - 6, hudY);
    ctx.restore();
    if (bad) return;
    const chipY = hudY + TAPE_CHIP_DY;

    // The countdown is honest only while bars still arrive: two missing
    // 3-minute candles and the number would be a lie.
    const barsFresh = tape.last_bar_ts && Date.now() - tape.last_bar_ts < 6 * 60000;
    const alpha = stale ? 0.4 : 1;
    if (isIndexChart(sym)) {
      const fut = sym.indexOf("FUT") >= 0;
      drawZoneSide(stx, ctx, panel, left, right, tape.zone, fut, alpha, barsFresh);
      drawZoneSide(stx, ctx, panel, left, right, tape.zone_sell, fut, alpha, barsFresh);
      drawWhy(ctx, panel, right, alpha, th, chipY);
      drawMarks(stx, ctx, panel, left, right, alpha);
    } else {
      drawOptionTape(stx, ctx, panel, left, right, sym, alpha, th, chipY);
    }
  }

  /* The CE/PE premium charts get a different read: the INDEX zone strip along
   * the time axis (armed/in-trade state cross-chart, purely time-anchored, so
   * the band-source mismatch is structurally irrelevant), that leg's own OI
   * quadrant ticks, and the strike's wall chip. No zone on premium bands —
   * per-leg sigma has never been scored, and painting one would manufacture
   * setups. */
  const STRIP = {
    WAITING: null,
    ARMED: 0.35,
    TRIGGERED: 0.85,
    IN_TRADE: 0.85,
  };

  function drawZoneStrip(stx, ctx, panel, left, right, z, y) {
    if (!z || !Array.isArray(z.segs) || !z.segs.length) return;
    const color = z.side === "SELL" ? "#ef5350" : "#26a69a";
    for (let i = 0; i < z.segs.length; i++) {
      const a = STRIP[z.segs[i].state];
      if (a == null) continue;
      let x0, x1;
      try {
        x0 = stx.pixelFromDate(new Date(z.segs[i].ts), stx.chart);
        x1 = i + 1 < z.segs.length
          ? stx.pixelFromDate(new Date(z.segs[i + 1].ts), stx.chart)
          : right - 2;
      } catch (e) { continue; }
      if (!isFinite(x0) || !isFinite(x1)) continue;
      x0 = Math.max(x0, left + 2);
      x1 = Math.min(x1, right - 2);
      if (x1 <= x0) continue;
      ctx.fillStyle = color;
      ctx.globalAlpha = a;
      ctx.fillRect(x0, y, x1 - x0, 4);
    }
  }

  function drawOptionTape(stx, ctx, panel, left, right, sym, alpha, th, chipY) {
    if (typeof stx.pixelFromDate !== "function") return;
    ctx.save();
    ctx.globalAlpha = alpha;
    // Index zone strips: BUY along the bottom, SELL along the top.
    drawZoneStrip(stx, ctx, panel, left, right, tape.zone, panel.bottom - 8);
    drawZoneStrip(stx, ctx, panel, left, right, tape.zone_sell, panel.top + 4);
    ctx.globalAlpha = alpha;

    // This leg's own OI quadrant transition ticks, above the strip.
    const m = /(\d+(?:\.\d+)?)(CE|PE)$/.exec(sym);
    const isCall = m && m[2] === "CE";
    const quad = m ? (isCall ? tape.quad_ce : tape.quad_pe) : null;
    if (quad && Array.isArray(quad.ticks)) {
      ctx.font = "9px -apple-system, Segoe UI, Roboto, sans-serif";
      for (const tk of quad.ticks) {
        let x;
        try { x = stx.pixelFromDate(new Date(tk.ts), stx.chart); } catch (e) { continue; }
        if (!isFinite(x) || x <= left + 6 || x >= right - 6) continue;
        const up = tk.label === "long buildup" || tk.label === "short covering";
        ctx.strokeStyle = up ? "#26a69a" : "#ef5350";
        ctx.lineWidth = 1.4;
        ctx.beginPath();
        ctx.moveTo(x, panel.bottom - 12);
        ctx.lineTo(x, panel.bottom - 22);
        ctx.stroke();
      }
      if (quad.label) {
        ctx.fillStyle = quad.label === "long buildup" || quad.label === "short covering"
          ? "#26a69a" : "#ef5350";
        ctx.textAlign = "left";
        ctx.textBaseline = "alphabetic";
        ctx.fillText(`${isCall ? "CE" : "PE"} ${quad.label}`, left + 6, panel.bottom - 14);
      }
    }

    // The strike's wall chip: OI now vs the session peak — a wall losing its
    // defenders is the cheapest tell there is.
    if (m && Array.isArray(tape.strikes)) {
      const k = parseFloat(m[1]);
      const row = tape.strikes.find((s) => s && s.k === k);
      const oi = row && (isCall ? row.ce_oi : row.pe_oi);
      const pk = row && (isCall ? row.ce_pk : row.pe_pk);
      if (oi > 0) {
        const fmtOi = (v) =>
          v >= 1e7 ? (v / 1e7).toFixed(2) + "cr" : v >= 1e5 ? (v / 1e5).toFixed(1) + "L" : String(v);
        const off = pk > 0 ? Math.round((1 - oi / pk) * 100) : null;
        const text = `${isCall ? "CE" : "PE"} ${k} · OI ${fmtOi(oi)}` +
          (off != null && off > 0 ? ` · ${off}% off peak` : " · at peak");
        ctx.font = "10px -apple-system, Segoe UI, Roboto, sans-serif";
        const w = ctx.measureText(text).width + 16;
        const x = right - 6 - w, y = chipY, h = 18;
        ctx.globalAlpha = alpha * 0.92;
        ctx.fillStyle = th.plate;
        ctx.strokeStyle = "#8b5cf6";
        ctx.lineWidth = 1.2;
        if (ctx.roundRect) {
          ctx.beginPath(); ctx.roundRect(x, y, w, h, 4); ctx.fill(); ctx.stroke();
        } else {
          ctx.fillRect(x, y, w, h); ctx.strokeRect(x, y, w, h);
        }
        ctx.globalAlpha = alpha;
        ctx.fillStyle = "#8b5cf6";
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(text, x + 8, y + h / 2 + 0.5);
      }
    }
    ctx.restore();
  }

  /** The WHY ribbon: max three chips, top-left, under the OI HUD. Compressed
   * labels only — the verbatim receipts live in the panel's tape status. */
  function drawWhy(ctx, panel, right, alpha, th, chipY) {
    const w = tape.why;
    if (!w) return;
    const chips = [];
    // 3-minute gate on the chain half: a dead chain drops its chips entirely.
    const chainFresh = w.chain_at && Date.now() / 1000 - w.chain_at < 180;
    const fmtK = (v) => (Math.abs(v) >= 1000 ? (v / 1000).toFixed(0) + "k" : String(v));
    if (chainFresh && w.squeeze && w.squeeze.score >= 0.25) {
      chips.push({
        text: `SQUEEZE ${w.squeeze.side === "UP" ? "↑" : "↓"} ${w.squeeze.score.toFixed(2)}` +
          ` · net ${fmtK(w.squeeze.net || 0)}` +
          (w.squeeze.rebuilt >= 1000 ? ` (${fmtK(w.squeeze.rebuilt)} rolled)` : ""),
        color: "#8b5cf6",
      });
    }
    if (w.quad) {
      const up = w.quad.label === "long buildup" || w.quad.label === "short covering";
      chips.push({ text: w.quad.label.toUpperCase(), color: up ? "#26a69a" : "#ef5350" });
    }
    if (chainFresh && w.gex_regime) {
      chips.push({
        text: `GEX ${w.gex_regime}` +
          (w.mp_dist != null ? ` · pin ${w.mp_dist >= 0 ? "+" : ""}${w.mp_dist}` : "") +
          (w.pcr != null ? ` · PCR ${w.pcr}` : ""),
        color: "#6b7a8d",
      });
    }
    if (!chips.length) return;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.font = "10px -apple-system, Segoe UI, Roboto, sans-serif";
    // Measure the whole row first: it is right-aligned under the HUD, so the
    // start depends on the total, not the other way round.
    const shown = chips.slice(0, 3);
    const widths = shown.map((c) => ctx.measureText(c.text).width + 14);
    const total = widths.reduce((a, b) => a + b, 0) + 6 * (shown.length - 1);
    let x = right - 6 - total;
    const y = chipY, h = 18;
    for (const c of shown) {
      const w2 = widths[shown.indexOf(c)];
      ctx.fillStyle = th.plate;
      ctx.strokeStyle = c.color;
      ctx.lineWidth = 1.2;
      ctx.globalAlpha = alpha * 0.92;
      if (ctx.roundRect) {
        ctx.beginPath(); ctx.roundRect(x, y, w2, h, 4); ctx.fill(); ctx.stroke();
      } else {
        ctx.fillRect(x, y, w2, h); ctx.strokeRect(x, y, w2, h);
      }
      ctx.globalAlpha = alpha;
      ctx.fillStyle = c.color;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(c.text, x + 7, y + h / 2 + 0.5);
      x += w2 + 6;
    }
    ctx.restore();
  }

  /** ABSORPTION brackets and OI-PEAK-LAG fuel arrows, time-anchored in the
   * gutter, faded out after 90 minutes. */
  function drawMarks(stx, ctx, panel, left, right, alpha) {
    if (!Array.isArray(tape.marks) || !tape.marks.length) return;
    if (typeof stx.pixelFromDate !== "function") return;
    const cut = Date.now() - 90 * 60000;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.font = "9px -apple-system, Segoe UI, Roboto, sans-serif";
    /* LABELS COLLIDE, GLYPHS DO NOT. Marks minutes apart land within a few
     * pixels of each other on an intraday chart, and three centred labels on
     * the same spot render as one unreadable smear (seen live 2026-08-24:
     * "divergtraptsegtitng"). Keep every glyph -- the position is the
     * information -- and drop only a label that would overwrite its
     * neighbour. Right edge of the last label drawn: */
    let labelRight = -Infinity;
    const roomFor = (text, x) => {
      const half = ctx.measureText(text).width / 2;
      if (x - half < labelRight + 3) return false;
      labelRight = x + half;
      return true;
    };
    for (const mk of tape.marks) {
      if (!mk.ts || mk.ts < cut) continue;
      let x;
      try { x = stx.pixelFromDate(new Date(mk.ts), stx.chart); } catch (e) { continue; }
      if (!isFinite(x) || x <= left + 8 || x >= right - 8) continue;
      const gy = panel.bottom - 30;
      ctx.strokeStyle = "#8b5cf6";
      ctx.fillStyle = "#8b5cf6";
      if (mk.kind === "ABSORPTION") {
        ctx.beginPath();
        ctx.moveTo(x - 8, gy); ctx.lineTo(x - 8, gy + 5);
        ctx.lineTo(x + 8, gy + 5); ctx.lineTo(x + 8, gy);
        ctx.lineWidth = 1.5;
        ctx.stroke();
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        if (roomFor("absorb", x)) ctx.fillText("absorb", x, gy + 7);
      } else if (mk.kind === "OI-PEAK-LAG") { // fuel points where the unwind pushes
        const upFuel = mk.side !== "UP"; // side DN = losing CE book -> fuel UP
        ctx.beginPath();
        if (upFuel) {
          ctx.moveTo(x, gy - 4); ctx.lineTo(x - 4, gy + 4); ctx.lineTo(x + 4, gy + 4);
        } else {
          ctx.moveTo(x, gy + 4); ctx.lineTo(x - 4, gy - 4); ctx.lineTo(x + 4, gy - 4);
        }
        ctx.closePath();
        ctx.fill();
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        if (roomFor("fuel", x)) ctx.fillText("fuel", x, gy + 7);
      } else {
        // An opt-in narrative kind: deliberately quiet — a hollow dot and the
        // kind's name, nothing more. These are context, not signals.
        ctx.beginPath();
        ctx.arc(x, gy, 3.5, 0, Math.PI * 2);
        ctx.strokeStyle = "#9aa8ba";
        ctx.lineWidth = 1.2;
        ctx.stroke();
        ctx.fillStyle = "#9aa8ba";
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        if (roomFor(mk.kind.toLowerCase(), x)) ctx.fillText(mk.kind.toLowerCase(), x, gy + 7);
      }
    }
    ctx.restore();
  }

  function drawZoneSide(stx, ctx, panel, left, right, z, fut, alpha, barsFresh) {
    if (!z || typeof stx.pixelFromDate !== "function") return;
    const sell = z.side === "SELL";
    const color = sell ? "#ef5350" : "#26a69a";
    ctx.save();
    ctx.globalAlpha = alpha;

    // Arm carets in the gutter: filled = fresh arm, hollow = re-arm.
    const gy = sell ? panel.top + 14 : panel.bottom - 14;
    // 1.22.6 (§1d): an arm/entry the fade gate refused is a TAP, not a trade --
    // drawn grey and labelled "no fade". An unstamped mark draws as before.
    const NOFADE = "#9e9e9e";
    for (const a of z.arms || []) {
      let x;
      try { x = stx.pixelFromDate(new Date(a.ts), stx.chart); } catch (e) { continue; }
      if (!isFinite(x) || x <= left + 6 || x >= right - 6) continue;
      const aCol = a.gate && a.gate.legal === false ? NOFADE : color;
      ctx.beginPath();
      if (sell) {
        ctx.moveTo(x, gy + 6); ctx.lineTo(x - 5, gy - 2); ctx.lineTo(x + 5, gy - 2);
      } else {
        ctx.moveTo(x, gy - 6); ctx.lineTo(x - 5, gy + 2); ctx.lineTo(x + 5, gy + 2);
      }
      ctx.closePath();
      if (a.rearm) {
        ctx.strokeStyle = aCol; ctx.lineWidth = 1.4; ctx.stroke();
      } else {
        ctx.fillStyle = aCol; ctx.fill();
        ctx.font = "9px -apple-system, Segoe UI, Roboto, sans-serif";
        ctx.fillStyle = aCol;
        ctx.textAlign = "center";
        ctx.textBaseline = sell ? "bottom" : "top";
        // a stamped row whose gate could not be read is "?", never drawn as a clean legal arm
        const unk = a.gate && a.gate.legal == null ? " ?" : "";
        ctx.fillText(aCol === NOFADE ? "no fade" : (a.band || "") + unk, x, sell ? gy - 6 : gy + 4);
      }
    }

    // Entry triangles at the trigger bars (gutter, bigger).
    for (const e of z.entries || []) {
      let x;
      try { x = stx.pixelFromDate(new Date(e.ts), stx.chart); } catch (err) { continue; }
      if (!isFinite(x) || x <= left + 6 || x >= right - 6) continue;
      ctx.beginPath();
      if (sell) {
        ctx.moveTo(x, gy + 10); ctx.lineTo(x - 7, gy - 2); ctx.lineTo(x + 7, gy - 2);
      } else {
        ctx.moveTo(x, gy - 10); ctx.lineTo(x - 7, gy + 2); ctx.lineTo(x + 7, gy + 2);
      }
      ctx.closePath();
      if (e.gate && e.gate.legal === false) {
        ctx.strokeStyle = NOFADE; ctx.lineWidth = 1.6; ctx.stroke();   // hollow: a tap, not a trade
      } else {
        ctx.fillStyle = color;
        ctx.fill();
      }
    }

    // Price-anchored lines: FUT chart only.
    if (fut && z.state === "ARMED" && z.ref_px > 0) {
      let y;
      try { y = stx.pixelFromPrice(z.ref_px, panel); } catch (e) { y = NaN; }
      if (isFinite(y) && y > panel.top + 4 && y < panel.bottom - 4) {
        ctx.beginPath();
        ctx.setLineDash([6, 4]);
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.4;
        ctx.moveTo(left, y);
        ctx.lineTo(right, y);
        ctx.stroke();
        ctx.setLineDash([]);
        const nLeft = barsFresh && z.candles_left != null ? z.candles_left : "—";
        const lastArm = (z.arms || [])[(z.arms || []).length - 1];
        const lg = lastArm && lastArm.gate;
        const gateTxt = lg && lg.legal === false ? ` · NO FADE: ${lg.why || "defender not building"}`
          : lg && lg.legal == null ? " · gate ?" : "";
        const label = `ZONE ${z.side} · close ${sell ? "<" : ">"} ${Number(z.ref_px).toFixed(1)} · ${nLeft} left${gateTxt} · unscored`;
        ctx.font = "10px -apple-system, Segoe UI, Roboto, sans-serif";
        const w = ctx.measureText(label).width + 12;
        const x0 = right - w - 4;
        ctx.fillStyle = lg && lg.legal === false ? NOFADE : color;
        if (ctx.roundRect) {
          ctx.beginPath(); ctx.roundRect(x0, y - 19, w, 15, 3); ctx.fill();
        } else {
          ctx.fillRect(x0, y - 19, w, 15);
        }
        ctx.fillStyle = "#ffffff";
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(label, x0 + 6, y - 11);
      }
    }
    if (fut && (z.state === "IN_TRADE" || z.state === "TRIGGERED") && z.stop > 0) {
      let y;
      try { y = stx.pixelFromPrice(z.stop, panel); } catch (e) { y = NaN; }
      if (isFinite(y) && y > panel.top + 4 && y < panel.bottom - 4) {
        ctx.beginPath();
        ctx.setLineDash([3, 4]);
        ctx.strokeStyle = "#f0a500";
        ctx.lineWidth = 1.2;
        ctx.moveTo(left, y);
        ctx.lineTo(right, y);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.font = "9.5px -apple-system, Segoe UI, Roboto, sans-serif";
        ctx.fillStyle = "#f0a500";
        ctx.textAlign = "left";
        ctx.textBaseline = "alphabetic";
        ctx.fillText(`zone stop ${Number(z.stop).toFixed(0)}`, left + 4, y - 3);
      }
    }
    ctx.restore();
  }

  function drawHook() {
    const stx = engine || window.stxx;
    beacon.draws++;
    beacon.lastDraw = Date.now();
    beacon.replayActive = !!replay.active;
    try {
      if (!stx || !stx.chart || !stx.chart.panel || !stx.chart.context) { beacon.lastSkip = "no engine/panel"; return; }
      beacon.lastSkip = "";

      /* PUBLISH FIRST (fixed 1.20.0). This used to sit AFTER the "nothing to
       * draw" early return below, which deadlocked a cold start:
       *
       *   fresh session -> no levels/events/snaps -> drawHook returns early
       *   -> study never published -> bands.js has no sigma -> read() refuses
       *   -> no zone alert, no bandSnap, no marker -> still nothing to draw...
       *
       * i.e. the chart could only start supplying sigma once something was
       * ALREADY on it, and nothing could get there without sigma. It only
       * unstuck itself if some other subsystem (OI or flow snapshots) happened
       * to populate first. Publishing is read-only and unrelated to whether we
       * have anything to paint, so it belongs above the guard. */
      publishStudySnap(stx);

      if (!replay.active &&
          !levels.length && !events.length && !oiEvents.length && !flowEvents.length &&
          !Object.keys(oiSnap).length && !Object.keys(bandSnap).length && !Object.keys(flowSnap).length &&
          !Object.keys(chainSnap).length && !Object.keys(holdSnap).length &&
          !tape) return;
      const sym = norm(stx.chart.symbol);
      if (!sym) return;
      const ctx = stx.chart.context;
      const panel = stx.chart.panel;
      const left = panel.left != null ? panel.left : 0;
      const fullRight = panel.right != null ? panel.right : stx.chart.width || 800;

      // During replay the future is sealed off: the veil hides Kite's own
      // candles past the replay clock, and every overlay docks against it.
      let right = fullRight;
      if (replay.active) {
        right = drawReplayVeil(stx, ctx, panel, left, fullRight, replay);
      }

      // Layer 0: the pocket is background — everything else paints on top.
      if (on("pocket") || on("refuse")) {
        for (const [sy, v] of Object.entries(bandSnap)) {
          if (norm(sy) === sym) { drawPocket(stx, ctx, panel, left, right, v); break; }
        }
      }

      const flowEntry = flowEntryFor(sym);
      if (on("profile") || on("poc")) drawProfile(stx, ctx, panel, left, right, flowEntry);
      if (on("cvd")) drawCvd(stx, ctx, panel, left, right, flowEntry);
      if (on("chain")) drawChain(stx, ctx, panel, left, right, chainEntryFor(sym));
      if (on("hold")) {
        for (const [s, v] of Object.entries(holdSnap)) {
          if (norm(s) === sym) { drawHold(stx, ctx, panel, left, right, v); break; }
        }
      }

      if (on("tape")) drawTape(stx, ctx, panel, left, right, sym);

      if (on("markers") && typeof stx.pixelFromDate === "function") {
        for (const ev of flowEvents) {
          if (norm(ev.symbol) !== sym) continue;
          drawFlowMarker(stx, ctx, panel, left, right, ev);
        }
        for (const ev of events) {
          if (norm(ev.symbol) !== sym) continue;
          drawEventMarker(stx, ctx, panel, left, right, ev);
        }
        for (const ev of oiEvents) {
          if (norm(ev.symbol) !== sym) continue;
          drawOiMarker(stx, ctx, panel, left, right, ev);
        }
      }
      if (on("oihud")) drawOiHud(stx, ctx, panel, sym);

      for (const L of (on("levels") ? levels : [])) {
        if (norm(L.symbol) !== sym) continue;
        let y;
        try {
          y = stx.pixelFromPrice(L.price, panel);
        } catch (e) {
          continue;
        }
        if (!isFinite(y) || y <= panel.top + 4 || y >= panel.bottom - 4) continue;

        const color = COLORS[L.kind] || "#9aa8ba";
        ctx.save();
        ctx.beginPath();
        ctx.setLineDash(DASH[L.kind] || [6, 4]);
        ctx.strokeStyle = color;
        ctx.lineWidth = 1;
        ctx.moveTo(left, y);
        ctx.lineTo(right, y);
        ctx.stroke();
        ctx.setLineDash([]);

        // Right-edge chip so the line is identifiable at a glance.
        const label = L.text || "PAPER";
        ctx.font = "10px -apple-system, Segoe UI, Roboto, sans-serif";
        const w = ctx.measureText(label).width + 12;
        const h = 15;
        const x = right - w - 4;
        ctx.globalAlpha = 0.92;
        ctx.fillStyle = color;
        if (ctx.roundRect) {
          ctx.beginPath();
          ctx.roundRect(x, y - h / 2, w, h, 3);
          ctx.fill();
        } else {
          ctx.fillRect(x, y - h / 2, w, h);
        }
        ctx.globalAlpha = 1;
        ctx.fillStyle = "#0d1117";
        ctx.textBaseline = "middle";
        ctx.fillText(label, x + 6, y + 0.5);
        ctx.restore();
      }
    } catch (e) {
      /* never break the chart's own draw cycle */
    }
  }

  const OI_COLOR = "#8b5cf6"; // violet — distinct from zone teal/red and level amber/blue
  const TONE = { up: "#26a69a", down: "#ef5350", flat: "#6b7a8d" };

  /** OI spike: violet diamond pinned to the candle, with the % move. */
  function drawOiMarker(stx, ctx, panel, left, right, ev) {
    let x, y;
    try {
      x = stx.pixelFromDate(new Date(ev.ts), stx.chart);
      y = stx.pixelFromPrice(ev.price, panel);
    } catch (e) {
      return;
    }
    if (!isFinite(x) || !isFinite(y)) return;
    if (x <= left + 6 || x >= right - 6) return;
    if (y <= panel.top + 6 || y >= panel.bottom - 6) return;

    ctx.save();
    ctx.beginPath();
    ctx.moveTo(x, y - 7);
    ctx.lineTo(x + 6, y);
    ctx.lineTo(x, y + 7);
    ctx.lineTo(x - 6, y);
    ctx.closePath();
    ctx.fillStyle = OI_COLOR;
    ctx.globalAlpha = 0.95;
    ctx.fill();
    ctx.font = "9.5px -apple-system, Segoe UI, Roboto, sans-serif";
    ctx.fillStyle = OI_COLOR;
    ctx.textAlign = "center";
    ctx.textBaseline = "alphabetic";
    const tag = `OI ${ev.oiPct >= 0 ? "+" : ""}${Number(ev.oiPct).toFixed(1)}%`;
    ctx.fillText(tag, x, y - 11);
    if (ev.regime) {
      ctx.fillStyle = "#7c6f9f";
      ctx.textBaseline = "top";
      ctx.fillText(ev.regime, x, y + 11);
    }
    ctx.restore();
  }

  /** Live OI HUD in the chart's top-left: current OI, drift, and the regime. */
  function drawOiHud(stx, ctx, panel, sym) {
    let entry = null;
    for (const [s, v] of Object.entries(oiSnap)) {
      if (norm(s) === sym) { entry = v; break; }
    }
    if (!entry) return;
    const fmt = (v) =>
      v >= 1e7 ? (v / 1e7).toFixed(2) + "cr" : v >= 1e5 ? (v / 1e5).toFixed(1) + "L" : String(v);
    const text = `OI ${fmt(entry.oi)}  ${entry.pct >= 0 ? "+" : ""}${entry.pct}% ${entry.spanMin}m${
      entry.label ? "  ·  " + entry.label : ""
    }${entry.day ? "  ·  day: " + entry.day : ""}`;
    ctx.save();
    ctx.font = "10.5px -apple-system, Segoe UI, Roboto, sans-serif";
    const w = ctx.measureText(text).width + 18;
    const x = (panel.left || 0) + 8, y = panel.top + 8, h = 20;
    ctx.globalAlpha = 0.92;
    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = TONE[entry.tone] || TONE.flat;
    ctx.lineWidth = 1.2;
    if (ctx.roundRect) {
      ctx.beginPath(); ctx.roundRect(x, y, w, h, 4); ctx.fill(); ctx.stroke();
    } else {
      ctx.fillRect(x, y, w, h); ctx.strokeRect(x, y, w, h);
    }
    ctx.globalAlpha = 1;
    ctx.fillStyle = TONE[entry.tone] || TONE.flat;
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.fillText(text, x + 9, y + h / 2 + 0.5);
    ctx.restore();
  }

  function flowEntryFor(sym) {
    for (const [s, v] of Object.entries(flowSnap)) if (norm(s) === sym) return v;
    return null;
  }

  /** Session volume profile: right-edge histogram + POC / value-area lines. */
  function drawProfile(stx, ctx, panel, left, right, entry) {
    if (!entry || !Array.isArray(entry.profile) || !entry.profile.length) return;
    if (!on("profile") && !on("poc")) return;
    let maxV = 0;
    for (const r of entry.profile) maxV = Math.max(maxV, r.v);
    if (!(maxV > 0)) return;
    const maxW = (right - left) * 0.1;
    ctx.save();
    /* Intensity coloring so the important zones jump out:
     *   POC bar        — amber (sabse zyada kaam yahan hua)
     *   HVN (≥70% max) — deep slate: mazboot support/resistance zones
     *   Value Area     — medium slate: normal accepted prices
     *   LVN (<25% max) — bahut faint: "hawa" — price yahan rukta nahi */
    let pocY = null;
    for (const r of (on("profile") ? entry.profile : [])) {
      let y;
      try { y = stx.pixelFromPrice(r.p, panel); } catch (e) { continue; }
      if (!isFinite(y) || y <= panel.top + 2 || y >= panel.bottom - 2) continue;
      const ratio = r.v / maxV;
      const w = Math.max(1, ratio * maxW);
      const inVA = r.p >= entry.val && r.p <= entry.vah;
      const isPoc = Math.abs(r.p - entry.poc) < 1e-9 ||
        (pocY === null && entry.profile.every((x) => x.v <= r.v)); // exact or the max row
      if (isPoc) {
        ctx.fillStyle = "rgba(240,165,0,0.85)";        // POC: amber, unmissable
        pocY = y;
      } else if (ratio >= 0.7) {
        ctx.fillStyle = "rgba(45,72,105,0.60)";        // HVN: deep slate
      } else if (inVA) {
        ctx.fillStyle = "rgba(90,110,135,0.38)";       // value area: medium
      } else if (ratio < 0.25) {
        ctx.fillStyle = "rgba(140,150,165,0.10)";      // LVN: barely there
      } else {
        ctx.fillStyle = "rgba(120,132,150,0.20)";      // in-between
      }
      ctx.fillRect(right - w, y - 1.5, w, 3);
    }
    // Caption so the side bars explain themselves.
    if (on("profile") && on("labels")) {
      ctx.font = "9px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillStyle = "rgba(107,122,141,0.85)";
      ctx.textAlign = "right";
      ctx.textBaseline = "alphabetic";
      ctx.fillText("volume profile — kis price pe kitna volume", right - 4, panel.top + 12);
      ctx.font = "8px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillStyle = "rgba(120,132,150,0.8)";
      ctx.fillText("amber = POC · gehra = zyada volume (mazboot zone) · halka = hawa", right - 4, panel.top + 23);
    }
    // POC line across the panel
    let py;
    if (!on("poc")) { ctx.restore(); return; }
    try { py = stx.pixelFromPrice(entry.poc, panel); } catch (e) { py = NaN; }
    if (isFinite(py) && py > panel.top + 2 && py < panel.bottom - 2) {
      ctx.beginPath();
      ctx.setLineDash([2, 3]);
      ctx.strokeStyle = "rgba(200,135,0,0.75)";
      ctx.lineWidth = 1;
      ctx.moveTo(left, py);
      ctx.lineTo(right, py);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.font = "9px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillStyle = "rgba(180,120,0,0.95)";
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      if (on("labels")) {
        ctx.fillText(`POC ${entry.poc} — sabse zyada volume is price pe (live, din bhar shift hota hai)`, left + 4, py - 3);
      }
    }
    ctx.restore();
  }

  /** CVD ribbon along the bottom of the price panel. */
  function drawCvd(stx, ctx, panel, left, right, entry) {
    if (!entry || !Array.isArray(entry.series) || entry.series.length < 2) return;
    if (typeof stx.pixelFromDate !== "function") return;
    const h = (panel.bottom - panel.top) * 0.12;
    const y0 = panel.bottom - 4, y1 = panel.bottom - 4 - h;
    let lo = Infinity, hi = -Infinity;
    for (const b of entry.series) { lo = Math.min(lo, b.c); hi = Math.max(hi, b.c); }
    const span = hi - lo || 1;
    const rising = entry.series[entry.series.length - 1].c >= entry.series[0].c;
    const color = rising ? "#26a69a" : "#ef5350";
    ctx.save();
    ctx.beginPath();
    let started = false;
    for (const b of entry.series) {
      let x;
      try { x = stx.pixelFromDate(new Date(b.m * 60000), stx.chart); } catch (e) { continue; }
      if (!isFinite(x) || x < left + 2 || x > right - 2) continue;
      const y = y0 - ((b.c - lo) / span) * h;
      started ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      started = true;
    }
    if (started) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.globalAlpha = 0.85;
      ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.font = "9px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillStyle = color;
      ctx.textAlign = "left";
      ctx.textBaseline = "alphabetic";
      const fmtQ = (v) => Math.abs(v) >= 1e5 ? (v / 1e5).toFixed(1) + "L" : Math.abs(v) >= 1e3 ? (v / 1e3).toFixed(1) + "k" : String(v);
      if (on("labels")) {
        ctx.fillText(
          `CVD ${entry.cvd >= 0 ? "+" : ""}${fmtQ(entry.cvd)} — ${entry.cvd >= 0 ? "buyers ka zor" : "sellers ka zor"} (khareed − bikwali ka meter)`,
          left + 4, y1 - 3
        );
        /* VPIN toxicity, NIFTY FUT only (flow.js ships it only there).
         * Percentile of this session; direction-blind by construction —
         * a warning about RANGE, never about side. SHADOW: paints, gates
         * nothing. pct null = warming up, say so instead of a fake 0. */
        const vp = entry.vpin;
        if (vp) {
          const warm = vp.pct == null;
          const word = warm ? `${vp.n} bkt ~ warm-up`
            : vp.pct >= 90 ? "BURST — books ko dard, bada move aa sakta hai (direction nahi batata)"
            : vp.pct >= 75 ? "elevated — flow one-sided ho raha hai"
            : "quiet — flow dono taraf se";
          ctx.fillStyle = warm ? "#9e9e9e"
            : vp.pct >= 90 ? "#ef5350" : vp.pct >= 75 ? "#ff9800" : "#78909c";
          /* IV day + buyer's tax ride the same line, off the tape (absent
           * tape or absent field -> the chip is simply not said). */
          let extra = "";
          try {
            const iv = tape && tape.iv;
            if (iv) {
              const d = (iv.n - iv.o) * 100;
              extra += ` · IV ${d >= 0 ? "+" : ""}${d.toFixed(1)} pts`;
            }
            const tax = tape && tape.tax;
            if (tax && tax.now != null) extra += ` · tax ${Math.round(tax.now * 100)}%`;
          } catch (e) { /* chips must never cost the label */ }
          ctx.fillText(
            `VPIN ${warm ? "~" : vp.pct + "%"} — ${word}${extra}`,
            left + 4, y1 - 14
          );
        }
      }
    }
    ctx.restore();
  }

  /* ---------- LIVE STUDY SNAPSHOT (1.19.0) ----------
   *
   * THE DECISION THIS IMPLEMENTS: PaperDesk stops computing its own sigma. Her
   * chart's VWAP study is anchored from 09:15 and survives a page reload;
   * PaperDesk's accumulator started at page load and did not. Two numbers both
   * called "sigma" is the confusion we are removing, so there is now exactly
   * one source — the chart — and when the chart cannot supply it, PaperDesk
   * REFUSES TO GIVE A VERDICT rather than silently falling back. Her call,
   * and the right one: a silent switch between two sigmas is worse than a gap.
   *
   * Runs off the draw hook (throttled), reads the newest bar that carries
   * values, and posts the ladder out to chart-bridge, which puts it in storage
   * where bands.js can reach it.
   *
   * Note we publish the RAW deviations, not a sigma. Converting a band ladder
   * into sigma needs the study's multipliers, and those are the user's to
   * confirm — see settings.bandMultipliers in core.js. Publishing raw keeps
   * this layer honest: it reports what the chart draws, nothing inferred.
   */
  const ZWRE = /[\u200B-\u200F\u202A-\u202E\u2060-\u2064\uFEFF]/g;
  const cleanKey = (k) => String(k).replace(ZWRE, "").replace(/\s+/g, " ").trim();

  let lastStudyPost = 0;

  function newestValuedBar(ds) {
    for (let i = ds.length - 1; i >= Math.max(0, ds.length - 400); i--) {
      const row = ds[i];
      if (!row) continue;
      let n = 0;
      for (const k in row) if (typeof row[k] === "number" && isFinite(row[k])) n++;
      if (n > 6) return row;
    }
    return null;
  }

  /**
   * Pull the VWAP midline and its band ladder off a bar.
   * Returns null when the chart has no VWAP study — which is a refusal, not a
   * failure: bands.js will report "chart se sigma nahi mil raha".
   */
  function extractBands(bar, refPrice) {
    if (!bar) return null;
    const onScale = (v) => refPrice > 0 && v > refPrice * 0.5 && v < refPrice * 1.5;

    let mid = null, midField = null;
    const bands = [];
    for (const k in bar) {
      const v = bar[k];
      if (typeof v !== "number" || !isFinite(v) || !onScale(v)) continue;
      const label = cleanKey(k).toLowerCase();
      if (!/vwap/.test(label)) continue;
      // The midline is the VWAP output with no band qualifier on it.
      if (!/upper|lower|\bsd\b|dev|\+|\-|[0-9]\s*$/.test(label.replace(/vwap\s*\([^)]*\)/, ""))) {
        if (mid == null) { mid = v; midField = cleanKey(k); continue; }
      }
      bands.push({ field: cleanKey(k), value: v });
    }
    if (mid == null || !bands.length) return null;

    // Deviations from the midline, ordered by distance. This IS the ladder.
    const devs = bands
      .map((b) => ({ field: b.field, value: b.value, dev: +(b.value - mid).toFixed(4) }))
      .filter((b) => Math.abs(b.dev) > 1e-9)
      .sort((a, b) => Math.abs(a.dev) - Math.abs(b.dev));
    if (!devs.length) return null;

    // Pivot levels ride along — same study pass, and her stops are structural.
    const pivots = [];
    for (const k in bar) {
      const v = bar[k];
      if (typeof v !== "number" || !isFinite(v) || !onScale(v)) continue;
      const label = cleanKey(k);
      // Case-insensitive: Kite writes "Pivot ...Pivot Points... (standard,n)"
      // with a capital P, so the old case-sensitive /pivot/ silently dropped
      // every pivot level (found 1.20.0 against her real CSV field names).
      if (/pivot|^P$|^[RS][1-5]$|\bP\b/i.test(label) && !/vwap/i.test(label)) {
        pivots.push({ field: label, value: v });
      }
    }

    return {
      mid, midField,
      step: Math.abs(devs[0].dev),          // the smallest band offset
      bands: devs.slice(0, 12),
      pivots: pivots.slice(0, 12),
    };
  }

  function publishStudySnap(stx) {
    const now = Date.now();
    if (now - lastStudyPost < 3000) return;       // 3s is plenty; draw fires constantly
    lastStudyPost = now;
    try {
      const ds = (stx.chart && stx.chart.dataSet) || [];
      const bar = newestValuedBar(ds);
      if (!bar) return;
      const close = Number(bar.Close) || Number(bar.Open) || 0;
      const ex = extractBands(bar, close);
      window.postMessage({
        __paperdesk_studysnap: {
          symbol: (stx.chart && stx.chart.symbol) || null,
          at: now,                                 // WALL clock — liveness, not replay
          close,
          oi: typeof bar.oi === "number" ? bar.oi : null,
          barDt: bar.DT ? +new Date(bar.DT) : null,
          bands: ex,
          hasStudy: !!ex,
        },
      }, window.location.origin);
    } catch (e) { /* never break the draw hook */ }
  }

  /* ---------- STUDY PROBE (read-only, 1.18.1) ----------
   *
   * PaperDesk is going to stop computing its own σ and read HERS instead — the
   * bands she actually looks at, anchored properly from 09:15, with whatever
   * multipliers her study is configured with. To do that we need the real field
   * names ChartIQ writes into chart.dataSet, and those cannot be guessed: they
   * are built from the study's display name and output names, both of which
   * depend on her settings. Her build already surprised us once by having no
   * window.stxx, so guessing is exactly the wrong move here.
   *
   * This reports what is actually there. It reads; it never writes to the
   * chart, never touches study settings, never places anything. The output is
   * meant to be pasted back into chat.
   */
  function probeStudies(stx) {
    const out = {
      ok: true,
      symbol: (stx.chart && stx.chart.symbol) || null,
      periodicity: null,
      studies: [],
      numericFields: [],
      sampleBar: null,
      note: "",
    };

    try {
      const lay = stx.layout || {};
      out.periodicity = {
        period: lay.period, interval: lay.interval, timeUnit: lay.timeUnit,
      };
    } catch (e) { /* ignore */ }

    // 1. The studies ChartIQ believes are applied, with their inputs (the
    //    multipliers live here) and their declared outputs.
    try {
      const sd = (stx.layout && stx.layout.studies) || {};
      for (const [name, s] of Object.entries(sd)) {
        out.studies.push({
          id: name,
          type: s && s.type,
          name: s && s.name,
          inputs: s && s.inputs ? JSON.parse(JSON.stringify(s.inputs)) : null,
          outputs: s && s.outputs ? JSON.parse(JSON.stringify(s.outputs)) : null,
          panel: s && s.panel,
          // outputMap is the authoritative field-name -> output-name mapping;
          // this is the thing we actually need.
          outputMap: s && s.outputMap ? JSON.parse(JSON.stringify(s.outputMap)) : null,
        });
      }
    } catch (e) {
      out.note += "studies read failed: " + (e && e.message) + "; ";
    }

    // 2. What the most recent COMPLETE bar actually carries. Study outputs are
    //    written straight onto the dataSet row, so this is ground truth even if
    //    layout.studies is shaped differently in her build.
    //
    //    *** ZERO-WIDTH CHARACTERS — from her own Chart Collector research:
    //    "Kite injects invisible Unicode into study column names. Strip them or
    //    your CSV headers look duplicated/garbled."
    //
    //    This matters more here than it did there. Chart Collector strips them
    //    for DISPLAY. We are going to use these strings as LOOKUP KEYS to read
    //    her sigma every tick — and the real key on the bar object contains the
    //    invisible characters. Strip them and every lookup silently returns
    //    undefined; keep them and the report looks like it has duplicate rows.
    //    So we carry BOTH: `field` is the raw key (what code must use) and
    //    `label` is the cleaned one (what a human reads), plus a flag when they
    //    differ so nobody wastes a session on an invisible character. ***
    try {
      const ds = (stx.chart && stx.chart.dataSet) || [];
      // Walk back further than the last few bars. Her Chart Collector notes that
      // Kite can serve today's intraday bars with only timestamps and volume
      // once the session is well over — so after hours the tail of the dataSet
      // may carry no OHLC at all. Scan back until we find a bar that actually
      // has values rather than reporting an empty result.
      let best = null, bestCount = -1;
      for (let i = ds.length - 1; i >= Math.max(0, ds.length - 400); i--) {
        const row = ds[i];
        if (!row) continue;
        const n = Object.keys(row).filter((k) => typeof row[k] === "number" && isFinite(row[k])).length;
        if (n > bestCount) { bestCount = n; best = row; }
        if (bestCount > 8 && i < ds.length - 3) break;   // good enough, stop early
      }
      if (best) {
        // Internal keys, taken from Chart Collector's list. `oi` is deliberately
        // NOT skipped here — open interest is a reading she wants.
        const INTERNAL = new Set(["DT", "Date", "cache", "tick", "candleWidth",
          "displayDate", "ratio", "transform", "futureTick", "projection",
          "fakeData", "secondsToNextBar", "hidden", "lineColor", "colorFunction",
          "_internalDate", "Adj_Close", "hl/2", "hlc/3", "hlcc/4", "ohlc/4",
          "iqPrevClose", "Open", "High", "Low", "Close", "Volume"]);
        const ZW = /[\u200B-\u200F\u202A-\u202E\u2060-\u2064\uFEFF]/g;
        const clean = (k) => String(k).replace(ZW, "").replace(/\s+/g, " ").trim();
        // Make invisible characters visible in the report as \u200b etc.
        const escape = (k) => String(k).replace(ZW, (c) =>
          "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"));

        const fields = [];
        for (const [k, v] of Object.entries(best)) {
          if (typeof v !== "number" || !isFinite(v)) continue;
          if (INTERNAL.has(k) || k.startsWith("_")) continue;
          const label = clean(k);
          fields.push({
            field: k,                    // RAW — this is what code must index with
            label,                       // cleaned, for humans
            escaped: escape(k),          // invisible chars made visible
            hidden: label !== k,         // true = this key contains zero-width chars
            value: Math.round(v * 100) / 100,
          });
        }
        fields.sort((a, b) => b.value - a.value);
        /* Split price-scale fields (bands, pivots, VWAP) from everything else
         * (oi, volume, oscillators). Mixed together, open interest at 12.8m
         * sorts above the bands and produces a meaningless 12-million gap in
         * the middle of what is supposed to be a readable band ladder. */
        const ref = Number(best.Close) || Number(best.Open) || 0;
        const onScale = (v) => ref > 0 && v > ref * 0.5 && v < ref * 1.5;
        out.numericFields = fields.filter((f) => onScale(f.value));
        out.otherFields = fields.filter((f) => !onScale(f.value));
        out.zeroWidthSeen = fields.some((f) => f.hidden);
        out.sampleBar = {
          dt: best.DT ? new Date(best.DT).toISOString() : null,
          Open: best.Open, High: best.High, Low: best.Low, Close: best.Close,
          Volume: best.Volume, oi: best.oi,
        };
        out.barCount = ds.length;
        if (best.Close == null) {
          out.note += "the sampled bar has no OHLC — Kite serves timestamps+volume " +
            "only for today's bars long after the close; probe during market hours; ";
        }
      } else {
        out.note += "no dataSet rows; ";
      }
    } catch (e) {
      out.note += "dataSet read failed: " + (e && e.message) + "; ";
    }

    return out;
  }

  /* ---------- THE POCKET (new in 1.18.0) ----------
   *
   * Shades the validated fade zone on both sides of VWAP and hatches the 3σ+
   * region as refused. The bands themselves were already visible on her chart;
   * what was never visible is WHICH PART OF THEM IS TRADEABLE. Her backtest
   * says 2.0–2.4σ before 13:15 with DTE>=2, and everything deeper lost money —
   * so the pocket is drawn as a solid band and the deep zone as hatch.
   *
   * Drawn first, under everything else: this is background, not a marker. When
   * the gate currently refuses (late in the day, expiry), the pocket is drawn
   * greyed with the reason, so a green band never contradicts a SKIP verdict
   * in the panel.
   */
  function drawPocket(stx, ctx, panel, left, right, b) {
    if (!b || !(b.sigma > 0)) return;
    const T = theme(stx);
    const yFor = (price) => {
      try {
        const y = stx.pixelFromPrice(price, panel);
        return isFinite(y) ? y : null;
      } catch (e) { return null; }
    };

    const live = b.gateOk;
    ctx.save();
    ctx.beginPath();
    ctx.rect(left, panel.top, right - left, panel.bottom - panel.top);
    ctx.clip();

    for (const dir of (on("pocket") ? [1, -1] : [])) {
      const yIn = yFor(b.vwap + dir * b.lo * b.sigma);
      const yOut = yFor(b.vwap + dir * b.hi * b.sigma);
      if (yIn == null || yOut == null) continue;
      const top = Math.min(yIn, yOut), h = Math.abs(yOut - yIn);
      if (h < 0.5) continue;
      ctx.fillStyle = live ? T.pocket : "rgba(130,140,155,0.10)";
      ctx.fillRect(left, top, right - left, h);
      ctx.strokeStyle = live ? T.pocketLine : "rgba(130,140,155,0.35)";
      ctx.lineWidth = 1;
      ctx.setLineDash([4, 3]);
      ctx.beginPath(); ctx.moveTo(left, yIn); ctx.lineTo(right, yIn); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(left, yOut); ctx.lineTo(right, yOut); ctx.stroke();
      ctx.setLineDash([]);
    }

    /* 3σ+ = refused territory, hatched so it reads as "not for trading".
     * THIS is the layer that fills from ±3σ all the way to the panel edge, i.e.
     * the "bemtlb upar neeche space" she reported. Switchable: Funds > chart
     * layers > "3σ ke baad wali hatching". Off leaves the ±3σ level itself
     * still marked by her own study's line. */
    for (const dir of (on("refuse") ? [1, -1] : [])) {
      const y3 = yFor(b.vwap + dir * 3 * b.sigma);
      if (y3 == null) continue;
      const edge = dir === 1 ? panel.top : panel.bottom;
      const top = Math.min(y3, edge), h = Math.abs(edge - y3);
      if (h < 2) continue;
      ctx.fillStyle = T.refuse;
      ctx.fillRect(left, top, right - left, h);
      ctx.save();
      ctx.beginPath(); ctx.rect(left, top, right - left, h); ctx.clip();
      ctx.strokeStyle = T.refuseLine;
      ctx.lineWidth = 1;
      for (let x = left - h; x < right; x += 14) {
        ctx.beginPath(); ctx.moveTo(x, top + h); ctx.lineTo(x + h, top); ctx.stroke();
      }
      ctx.restore();
    }

    // Label the pocket once, on the side price is currently nearer.
    const near = b.z <= 0 ? -1 : 1;
    const yLab = on("pocket") && on("labels")
      ? yFor(b.vwap + near * ((b.lo + b.hi) / 2) * b.sigma) : null;
    if (yLab != null && yLab > panel.top + 8 && yLab < panel.bottom - 8) {
      const txt = live
        ? `POCKET ${b.lo.toFixed(1)}–${b.hi.toFixed(1)}\u03c3 \u00b7 yahan fade karo`
        : `POCKET band \u2014 ${String(b.why || "abhi nahi").slice(0, 46)}`;
      ctx.font = "600 9px -apple-system, Segoe UI, Roboto, sans-serif";
      const w = ctx.measureText(txt).width + 12;
      ctx.fillStyle = T.plate;
      ctx.fillRect(left + 4, yLab - 7, w, 14);
      ctx.fillStyle = live ? (T.mode === "dark" ? "#5fd0bd" : "#1e8e7e") : T.veilText;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(txt, left + 10, yLab);
    }
    ctx.restore();
  }

  /** Session replay: seal off everything after the replay clock. Returns the
   * x to treat as the panel's right edge (the veil edge) for other layers. */
  function drawReplayVeil(stx, ctx, panel, left, right, rp) {
    const T = theme(stx);
    let cx;
    try { cx = stx.pixelFromDate(new Date(rp.ts), stx.chart); } catch (e) { cx = NaN; }
    if (!isFinite(cx)) return right;            // cursor not projectable — draw nothing
    if (cx >= right - 2) return right;          // future is off-screen anyway
    const vx = Math.max(left, cx);

    ctx.save();
    // The cover. Fully opaque — a translucent veil would let the close ghost
    // through, and the entire point is that you cannot peek.
    ctx.fillStyle = T.veil;
    ctx.fillRect(vx, panel.top, right - vx, panel.bottom - panel.top);
    // Diagonal hatch so it reads sealed, not empty.
    ctx.beginPath();
    ctx.rect(vx, panel.top, right - vx, panel.bottom - panel.top);
    ctx.clip();
    ctx.strokeStyle = T.veilEdge;
    ctx.lineWidth = 1;
    const H = panel.bottom - panel.top;
    for (let x = vx - H; x < right; x += 26) {
      ctx.beginPath();
      ctx.moveTo(x, panel.bottom);
      ctx.lineTo(x + H, panel.top);
      ctx.stroke();
    }
    ctx.restore();

    if (right - vx > 180) {
      ctx.save();
      ctx.fillStyle = T.veilText;
      ctx.font = "600 12px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "alphabetic";
      const mx = (vx + right) / 2, my = (panel.top + panel.bottom) / 2;
      ctx.fillText("rest of the session — hidden until replay gets there", mx, my - 6);
      ctx.font = "10.5px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillText("no peeking at the close: trade it like it's live", mx, my + 12);
      ctx.restore();
    }

    // The replay cursor + REPLAY time chip.
    if (cx > left) {
      ctx.save();
      ctx.strokeStyle = "#f0a500";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(cx, panel.top);
      ctx.lineTo(cx, panel.bottom);
      ctx.stroke();
      const d = new Date(rp.ts + 5.5 * 3600000);
      const pad2 = (n) => String(n).padStart(2, "0");
      const label = `REPLAY ${pad2(d.getUTCHours())}:${pad2(d.getUTCMinutes())}:${pad2(d.getUTCSeconds())}`;
      ctx.font = "700 10px -apple-system, Segoe UI, Roboto, sans-serif";
      const w = ctx.measureText(label).width + 14;
      const bx = Math.min(Math.max(cx - w / 2, left + 2), right - w - 2);
      ctx.fillStyle = "#f0a500";
      ctx.fillRect(bx, panel.top + 4, w, 17);
      ctx.fillStyle = "#1a1200";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, bx + w / 2, panel.top + 12.5);
      ctx.restore();
    }
    return Math.max(left + 30, vx);
  }

  /** Hold Assist: R/R zones ke shading + live thesis chip, position line ke saath.
   * Trade hold karte waqt jo teen sawal daraate hain, unka jawab wahin jahan
   * aankh already hai. */
  function drawHold(stx, ctx, panel, left, right, h) {
    let yAvg;
    try { yAvg = stx.pixelFromPrice(h.avg, panel); } catch (e) { return; }
    if (!isFinite(yAvg)) return;
    const clampY = (y) => Math.max(panel.top + 2, Math.min(panel.bottom - 2, y));

    ctx.save();
    // Risk zone (entry → stop): halka red. Reward zone (entry → target): halka green.
    if (h.stop > 0) {
      let yS;
      try { yS = clampY(stx.pixelFromPrice(h.stop, panel)); } catch (e) { yS = NaN; }
      if (isFinite(yS) && Math.abs(yS - yAvg) > 2) {
        ctx.fillStyle = "rgba(239,83,80,0.07)";
        ctx.fillRect(left, Math.min(yAvg, yS), right - left, Math.abs(yS - yAvg));
      }
    }
    if (h.target > 0) {
      let yT;
      try { yT = clampY(stx.pixelFromPrice(h.target, panel)); } catch (e) { yT = NaN; }
      if (isFinite(yT) && Math.abs(yT - yAvg) > 2) {
        ctx.fillStyle = "rgba(38,166,154,0.07)";
        ctx.fillRect(left, Math.min(yAvg, yT), right - left, Math.abs(yT - yAvg));
        // Target line
        ctx.beginPath();
        ctx.setLineDash([2, 4]);
        ctx.strokeStyle = "rgba(38,166,154,0.8)";
        ctx.lineWidth = 1;
        ctx.moveTo(left, yT);
        ctx.lineTo(right, yT);
        ctx.stroke();
        ctx.setLineDash([]);
      }
    }

    // Thesis chip: left edge, position line ke paas.
    const parts = [];
    if (h.thesis && h.thesis.label) parts.push(`Thesis: ${h.thesis.label}`);
    if (h.r != null) parts.push(`${h.r >= 0 ? "+" : ""}${h.r}R`);
    if (h.rr != null) parts.push(`plan 1:${h.rr}`);
    if (h.stopDistPts != null) parts.push(`stop ${h.stopDistPts}pt door`);
    if (h.minutes != null) parts.push(`${h.minutes}m`);
    if (parts.length) {
      const tone = h.thesis ? h.thesis.tone : "warn";
      const col = tone === "good" ? "#1e8e7e" : tone === "bad" ? "#d43f3c" : "#b8860b";
      const label = parts.join(" \u00b7 ");
      ctx.font = "600 10px -apple-system, Segoe UI, Roboto, sans-serif";
      const w = ctx.measureText(label).width + 14;
      const cy = clampY(yAvg - 12) - 8;
      ctx.fillStyle = theme(stx).plate;
      ctx.fillRect(left + 4, cy, w, 17);
      ctx.strokeStyle = col;
      ctx.lineWidth = 1;
      ctx.strokeRect(left + 4, cy, w, 17);
      ctx.fillStyle = col;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(label, left + 11, cy + 9);
    }
    ctx.restore();
  }

  function chainEntryFor(sym) {
    for (const [s, v] of Object.entries(chainSnap)) if (norm(s) === sym) return v;
    return null;
  }

  /** Option-chain layer: OI walls as left-edge bars per strike (PE teal =
   * support below, CE red = resistance above), the heaviest wall on each side
   * labelled, and a dashed max-pain line. */
  function drawChain(stx, ctx, panel, left, right, entry) {
    if (!entry || !Array.isArray(entry.walls) || !entry.walls.length) return;
    let maxOi = 0;
    for (const w of entry.walls) maxOi = Math.max(maxOi, w.ce, w.pe);
    if (!(maxOi > 0)) return;
    const maxW = (right - left) * 0.09;
    const supK = entry.support ? entry.support.strike : -1;
    const resK = entry.resistance ? entry.resistance.strike : -1;
    const fmtOi = (v) =>
      v >= 1e7 ? (v / 1e7).toFixed(1) + "cr" : v >= 1e5 ? (v / 1e5).toFixed(1) + "L" : v >= 1e3 ? (v / 1e3).toFixed(0) + "k" : String(v);

    ctx.save();
    ctx.font = "9px -apple-system, Segoe UI, Roboto, sans-serif";
    for (const w of entry.walls) {
      let y;
      try { y = stx.pixelFromPrice(w.k, panel); } catch (e) { continue; }
      if (!isFinite(y) || y <= panel.top + 4 || y >= panel.bottom - 4) continue;
      // PE bar above the strike line, CE bar below — both growing from the left.
      if (w.pe > 0) {
        const bw = Math.max(1, (w.pe / maxOi) * maxW);
        ctx.fillStyle = w.k === supK ? "rgba(38,166,154,0.65)" : "rgba(38,166,154,0.28)";
        ctx.fillRect(left, y - 4, bw, 3.5);
      }
      if (w.ce > 0) {
        const bw = Math.max(1, (w.ce / maxOi) * maxW);
        ctx.fillStyle = w.k === resK ? "rgba(239,83,80,0.65)" : "rgba(239,83,80,0.28)";
        ctx.fillRect(left, y + 0.5, bw, 3.5);
      }
      if (w.k === supK && entry.support.oi > 0) {
        ctx.fillStyle = "#26a69a";
        ctx.textAlign = "left";
        ctx.textBaseline = "alphabetic";
        ctx.fillText(`PE wall ${fmtOi(entry.support.oi)}`, left + maxW + 6, y - 2);
      }
      if (w.k === resK && entry.resistance.oi > 0) {
        ctx.fillStyle = "#ef5350";
        ctx.textAlign = "left";
        ctx.textBaseline = "top";
        ctx.fillText(`CE wall ${fmtOi(entry.resistance.oi)}`, left + maxW + 6, y + 2);
      }
    }

    // Max pain line — where the option sellers' book hurts least at expiry.
    if (entry.maxPain > 0) {
      let py;
      try { py = stx.pixelFromPrice(entry.maxPain, panel); } catch (e) { py = NaN; }
      if (isFinite(py) && py > panel.top + 4 && py < panel.bottom - 4) {
        ctx.beginPath();
        ctx.setLineDash([3, 4]);
        ctx.strokeStyle = "rgba(139,92,246,0.75)";
        ctx.lineWidth = 1;
        ctx.moveTo(left, py);
        ctx.lineTo(right, py);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = "#8b5cf6";
        ctx.textAlign = "right";
        ctx.textBaseline = "alphabetic";
        ctx.fillText(`max pain ${entry.maxPain}${entry.pcr ? " · PCR " + entry.pcr.toFixed(2) : ""}`, right - 6, py - 3);
        if (entry.trend && entry.trend.label) {
          const tr = entry.trend;
          ctx.fillStyle = tr.label === "bullish" ? "#26a69a" : tr.label === "bearish" ? "#ef5350" : "#6b7a8d";
          ctx.fillText(
            `OI zor: ${tr.label.toUpperCase()} ${tr.strength > 0 ? "+" : ""}${tr.strength}% (${tr.spanMin}m)`,
            right - 6, py + 11
          );
        }
      }
    }
    ctx.restore();
  }

  /** Big prints (dots sized by log-qty) and CVD divergences (flag text). */
  function drawFlowMarker(stx, ctx, panel, left, right, ev) {
    let x, y;
    try {
      x = stx.pixelFromDate(new Date(ev.ts), stx.chart);
      y = stx.pixelFromPrice(ev.price, panel);
    } catch (e) { return; }
    if (!isFinite(x) || !isFinite(y)) return;
    if (x <= left + 6 || x >= right - 6) return;
    if (y <= panel.top + 6 || y >= panel.bottom - 6) return;

    ctx.save();
    if (ev.kind === "print") {
      const r = Math.min(9, 3.5 + Math.log10(Math.max(10, ev.qty)));
      const color = ev.side === "buy" ? "#26a69a" : ev.side === "sell" ? "#ef5350" : "#6b7a8d";
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.globalAlpha = 0.55;
      ctx.fill();
      ctx.globalAlpha = 1;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.2;
      ctx.stroke();
    } else if (ev.kind === "div") {
      const bear = ev.dir === "bearish";
      const color = bear ? "#ef5350" : "#26a69a";
      ctx.font = "9.5px -apple-system, Segoe UI, Roboto, sans-serif";
      ctx.fillStyle = color;
      ctx.textAlign = "center";
      ctx.textBaseline = bear ? "alphabetic" : "top";
      ctx.fillText(`CVD div ${bear ? "▼" : "▲"}`, x, bear ? y - 10 : y + 10);
    }
    ctx.restore();
  }

  /* ---------- chart RPC (her Chart Collector formula, in-extension) ----------
   *
   * The panel (top frame) can ask the chart frame two things via a storage
   * mailbox relayed by chart-bridge.js:
   *
   *   collect — read engine.chart.dataSet (OHLCV + OI) so a past day can be
   *             imported into replay WITHOUT any network call: whatever the
   *             chart already loaded is the data.
   *   frame   — setPeriodicity/setRange with awaited callbacks, to put the
   *             chart on 1-minute + the replay day automatically.
   *
   * Only the frame that actually owns a ChartIQ engine answers; every other
   * frame stays silent, so the panel hears exactly one reply (or times out
   * with an honest error on TradingView charts). Read-only apart from the
   * user-visible timeframe/range change that `frame` exists to make. */

  function pdNum(x) { const v = Number(x); return Number.isFinite(v) ? v : 0; }

  function collectBars(stx) {
    try {
      const chart = stx.chart || {};
      const ds = (chart.dataSet && chart.dataSet.length ? chart.dataSet : chart.masterData) || [];
      const bars = [];
      for (let i = Math.max(0, ds.length - 12000); i < ds.length; i++) {
        const b = ds[i];
        if (!b) continue;
        const dt = b.DT ? +new Date(b.DT) : b.Date ? Date.parse(b.Date) : NaN;
        if (!Number.isFinite(dt)) continue;
        const c = pdNum(b.Close);
        if (!(c > 0)) continue;
        // Kite's own caveat (field-verified): some bars carry only Close.
        // Fall back to a flat bar rather than dropping the minute.
        const o = pdNum(b.Open) > 0 ? pdNum(b.Open) : c;
        const h = pdNum(b.High) > 0 ? pdNum(b.High) : Math.max(o, c);
        const l = pdNum(b.Low) > 0 ? pdNum(b.Low) : Math.min(o, c);
        const oi = b.OI != null ? pdNum(b.OI) : b.oi != null ? pdNum(b.oi) : pdNum(b.openInterest);
        bars.push([dt, o, h, l, c, Math.max(0, pdNum(b.Volume)), oi]);
      }
      if (!bars.length) return { ok: false, error: "chart ke paas abhi koi data nahi hai (dataSet khali)" };
      beacon.collected = bars.length;
      return {
        ok: true,
        kind: "collect",
        symbol: String((chart.symbol && chart.symbol.symbol) || chart.symbol || ""),
        layout: stx.layout
          ? { interval: stx.layout.interval, period: stx.layout.periodicity, timeUnit: stx.layout.timeUnit }
          : null,
        bars,
      };
    } catch (e) {
      return { ok: false, error: "dataSet read failed: " + (e && e.message ? e.message : e) };
    }
  }

  function frameChart(stx, req, reply) {
    let sent = false;
    let guard = null;
    const send = (ok, error) => {
      if (sent) return;
      sent = true;
      if (guard) clearTimeout(guard);
      reply({ ok, kind: "frame", error });
    };
    // Only `frame` needs these. Drawing, collecting and probing do not — so the
    // capability is checked HERE, where the refusal is true, instead of making
    // the whole engine undiscoverable for everyone (1.20.0).
    if (typeof stx.setRange !== "function" && typeof stx.setPeriodicity !== "function") {
      return send(false, "is chart pe timeframe/range badalne ka API nahi hai — khud 1m kar do");
    }
    try {
      const per = { period: 1, interval: 1, timeUnit: "minute" };
      // Kite's quotefeed loads the range asynchronously; the callback fires
      // only once data has landed (the "await the callback" rule).
      guard = setTimeout(() => send(false, "chart ne time par jawab nahi diya"), 20000);
      const done = () => { beacon.framed = Date.now(); send(true); };
      if (req.t0 && req.t1) {
        stx.setRange(
          {
            dtLeft: new Date(req.t0 - 10 * 60000),
            dtRight: new Date(req.t1 + 10 * 60000),
            periodicity: per,
            dontSaveRangeToLayout: true,
          },
          done
        );
      } else {
        stx.setPeriodicity(per, done);
      }
    } catch (e) {
      send(false, String(e && e.message ? e.message : e));
    }
  }

  function handleChartReq(req) {
    if (!req || !req.id) return;
    const stx = engine || findEngine();
    if (!stx || !stx.chart) return; // not our frame — whoever has the engine answers
    const reply = (body) => {
      try {
        window.postMessage({ __paperdesk_chartres: Object.assign({ id: req.id }, body) }, window.location.origin);
      } catch (e) { /* ignore */ }
    };
    if (req.kind === "collect") reply(collectBars(stx));
    else if (req.kind === "frame") frameChart(stx, req, reply);
    else if (req.kind === "studies") reply(probeStudies(stx));
  }

  window.addEventListener("message", (ev) => {
    if (ev.source !== window) return;
    const d = ev.data;
    if (d && d.__paperdesk_chartreq) { handleChartReq(d.__paperdesk_chartreq); return; }
    if (!d || (!d.__paperdesk_levels && !d.__paperdesk_events && !d.__paperdesk_oiEvents && !d.__paperdesk_oiSnap &&
               !d.__paperdesk_bandSnap && !d.__paperdesk_flowEvents && !d.__paperdesk_flowSnap &&
               !d.__paperdesk_layers && !("__paperdesk_tape" in d))) return;
    if (d.__paperdesk_levels) levels = Array.isArray(d.__paperdesk_levels) ? d.__paperdesk_levels : [];
    if (d.__paperdesk_events) events = Array.isArray(d.__paperdesk_events) ? d.__paperdesk_events : [];
    if (d.__paperdesk_oiEvents) oiEvents = Array.isArray(d.__paperdesk_oiEvents) ? d.__paperdesk_oiEvents : [];
    if (d.__paperdesk_oiSnap) oiSnap = d.__paperdesk_oiSnap && typeof d.__paperdesk_oiSnap === "object" ? d.__paperdesk_oiSnap : {};
    if (d.__paperdesk_bandSnap) bandSnap = d.__paperdesk_bandSnap && typeof d.__paperdesk_bandSnap === "object" ? d.__paperdesk_bandSnap : {};
    if (d.__paperdesk_flowEvents) flowEvents = Array.isArray(d.__paperdesk_flowEvents) ? d.__paperdesk_flowEvents : [];
    if (d.__paperdesk_flowSnap) flowSnap = d.__paperdesk_flowSnap && typeof d.__paperdesk_flowSnap === "object" ? d.__paperdesk_flowSnap : {};
    if (d.__paperdesk_chainSnap) chainSnap = d.__paperdesk_chainSnap && typeof d.__paperdesk_chainSnap === "object" ? d.__paperdesk_chainSnap : {};
    if (d.__paperdesk_holdSnap) holdSnap = d.__paperdesk_holdSnap && typeof d.__paperdesk_holdSnap === "object" ? d.__paperdesk_holdSnap : {};
    if (d.__paperdesk_layers && typeof d.__paperdesk_layers === "object") layers = d.__paperdesk_layers;
    if (d.__paperdesk_replay) replay = d.__paperdesk_replay && typeof d.__paperdesk_replay === "object" ? d.__paperdesk_replay : { active: false };
    if ("__paperdesk_tape" in d) tape = d.__paperdesk_tape && typeof d.__paperdesk_tape === "object" ? d.__paperdesk_tape : null;
    try {
      const e2 = engine || window.stxx;
      if (e2 && typeof e2.draw === "function") e2.draw();
    } catch (e) {
      /* ignore */
    }
  });

  /* ChartIQ loads late, and Kite can rebuild the engine (layout changes,
   * popouts). Re-discover + re-hook whenever a new engine instance shows up. */
  let hooked = null;
  window.__pd_chartdraw_timer = setInterval(() => {
    try {
      const stx = findEngine();
      if (stx && typeof stx.append === "function" && hooked !== stx) {
        stx.append("draw", drawHook);
        hooked = stx;
        engine = stx;
        beacon.attached = true;
        if (typeof stx.draw === "function") stx.draw();
        console.log("[PaperDesk] chart overlay attached (ChartIQ via " + beacon.foundVia + ")");
      }
    } catch (e) {
      /* ignore */
    }
  }, 1200);

  // Test seam: lets the harness drive the hook without timers or messages.
  window.__pdChartTest = {
    setTape: (t) => { tape = t || null; },
    setLevels: (l) => { levels = l || []; },
    setEvents: (e) => { events = e || []; },
    setOiEvents: (e) => { oiEvents = e || []; },
    setOiSnap: (s) => { oiSnap = s || {}; },
    setFlowEvents: (e) => { flowEvents = e || []; },
    setFlowSnap: (s) => { flowSnap = s || {}; },
    setChainSnap: (s) => { chainSnap = s || {}; },
    setHoldSnap: (s) => { holdSnap = s || {}; },
    setReplay: (r) => { replay = r || { active: false }; },
    setLayers: (l) => { layers = l || {}; },
    setBandSnap: (b) => { bandSnap = b || {}; },
    draw: () => drawHook(),
    status: () => {
      /* Resolve the engine BEFORE spreading the beacon. The old version spread
       * `...beacon` first and called findEngine() inside the object literal, so
       * beacon.foundVia was read at its PREVIOUS value — on a cold frame that
       * meant the popup reported engineFound:true with an empty foundVia, i.e.
       * "it works but I can't tell you how", which is the one thing this
       * diagnostic exists to answer. */
      const found = !!(engine || findEngine());
      return {
        ...beacon,
        hasStxx: !!window.stxx,
        hasCIQ: !!window.CIQ,
        containers: !!(window.CIQ && window.CIQ.ChartEngine && (window.CIQ.ChartEngine.registeredContainers || []).length),
        engineFound: found,
        levels: levels.length,
        events: events.length,
      };
    },
    collect: (stx) => collectBars(stx),
    frame: (stx, req, reply) => frameChart(stx, req, reply),
    chartReq: (req) => handleChartReq(req),
    // Read-only study probe — see probeStudies(). The popup calls this
    // directly in every frame; the panel reaches it via the RPC mailbox.
    extractBands: (bar, ref) => extractBands(bar, ref),
    publishStudySnap: (stx) => { lastStudyPost = 0; return publishStudySnap(stx); },
    studies: () => {
      const stx = engine || findEngine();
      return stx && stx.chart ? probeStudies(stx) : { ok: false, error: "no ChartIQ engine in this frame" };
    },
  };
})();
