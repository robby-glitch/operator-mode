/* PaperDesk — order-flow engine ("Tape Map" layer).
 *
 * Every quote tick carries the last traded quantity plus the top of book.
 * From that, per instrument:
 *
 *   CVD          — classify each trade's aggressor (at/above ask = buyer,
 *                  at/below bid = seller, else tick rule) and accumulate
 *                  signed volume. Who is actually in control.
 *   Big prints   — trades many times the running average size, pinned to
 *                  their candle.
 *   Divergence   — price pushing one way while CVD leans the other.
 *   Volume profile — volume by price bucket, with POC and the 70% value area.
 *
 * Same honest limit as the bands: everything accumulates from page load, so
 * the picture is the session SINCE the tab opened.
 */

PD.F = {
  s: {},
  SERIES_MAX: 420,       // minute buckets kept (a full session)
  PRINT_ALERTS: false,   // OFF 2026-08-25: 8× EWMA fired on ~900 qty NIFTY FUT
                         // prints (~12 lots, noise at 2.9M ADV). Re-enable only
                         // with an absolute qty floor per instrument class.
  PRINT_MULT: 8,         // a print this × the average size is "big"
  PRINT_MIN_TRADES: 30,  // learn the average first
  PRINT_GAP: 60000,      // per-instrument alert spacing
  DIV_LOOKBACK: 15,      // minutes for divergence comparison
  DIV_GAP: 10 * 60000,
  MAX_BUCKETS: 140,      // beyond this the profile is merged one step coarser

  /* VPIN (order-flow toxicity), NIFTY FUTURE ONLY. Volume-time buckets of
   * |buy - sell| / V, averaged over the last VPIN_WIN buckets, read as a
   * PERCENTILE of this session's own readings (raw VPIN is not comparable
   * across days). Expansion-risk gauge, never a direction. The bucket size
   * is ADV/50, ADV = median of the last 30 NIFTY FUT sessions (measured
   * 2026-08-25, tapemap/vpin.py has the full story); options and other
   * instruments are excluded because a per-strike tape is too thin for
   * fixed-volume buckets to mean anything. */
  VPIN_V: 60000,
  VPIN_WIN: 50,
  VPIN_MINH: 10,         // percentile withheld below this many buckets
};

/** The one instrument VPIN's bucket size was calibrated on. */
PD.F.vpinOn = function (k) {
  const sym = k.split(":")[1] || k;
  return /^NIFTY\d/.test(sym) && sym.endsWith("FUT");
};

/** Halve the resolution: double the bucket and fold neighbours together.
 * Keeps the profile readable on any instrument without ever needing to know
 * the day's range in advance. */
PD.F.coarsen = function (s) {
  const next = s.bucketSize * 2;
  const merged = {};
  for (const [p, v] of Object.entries(s.buckets)) {
    const key = (Math.round(parseFloat(p) / next) * next).toFixed(2);
    merged[key] = (merged[key] || 0) + v;
  }
  s.bucketSize = next;
  s.buckets = merged;
};

PD.F.st = function (k) {
  return (
    PD.F.s[k] ||
    (PD.F.s[k] = {
      cvd: 0, lastLtp: 0, lastBid: 0, lastAsk: 0, lastSide: 0, prevVol: 0,
      series: [],            // [{m, cvd, p}] one per minute
      buckets: {},           // price -> traded volume
      bucketSize: 0,
      totalVol: 0,
      qtyEwma: 0, trades: 0,
      lastPrintAlert: 0, lastDivAlert: 0, lastSnap: 0,
      // VPIN (NIFTY FUT only, see PD.F.vpinOn)
      vpB: 0, vpS: 0, vpImbs: [], vpHist: [], vpin: null, vpPct: null,
    })
  );
};

PD.F.onTicks = function (changed) {
  for (const [k, q] of Object.entries(changed || {})) {
    try { PD.F.tick(k, q); } catch (e) { /* flow must never break pricing */ }
  }
};

PD.F.tick = function (k, q) {
  // Chain strikes are priced but not tape-mapped (see PD.C.quiet) — unless
  // the user has watchlisted one (she's reading its chart; give it a tape).
  if (PD.C && PD.C.quiet && PD.C.quiet.has(k) && !PD.isWatched(k)) return;
  const s = PD.F.st(k);

  /* ---- NEW SESSION? START A NEW PROFILE (fixed 1.20.0) ------------------
   *
   * This state is in memory and was only ever cleared by a page reload. Leave
   * the Kite tab open overnight — or over a weekend — and Monday's volume
   * profile still carried Friday's buckets, so the POC on screen was a BLEND
   * of two sessions. Worse than a stale number, because it looks live and it
   * does move; it just moves around the wrong centre of gravity.
   *
   * Two independent detectors, because either alone can miss:
   *   day    — the IST session day changed (the honest, direct test)
   *   volume — the exchange's CUMULATIVE day volume HALVED, which only happens
   *            when its counter restarts. The HALF is deliberate: a single
   *            out-of-order or stale packet can nudge the counter backwards by
   *            a hair, and wiping a whole session's profile over that would be
   *            far worse than the drift it prevents. A new session starts near
   *            zero against a full day's total, so it clears this easily while
   *            a glitch never does (it stays clamped to 0 as before). This also fixes a second
   *            bug: with Friday's prevVol (~1.4M) still held, Monday's
   *            `Math.max(0, vol - prevVol)` stayed pinned at 0 until the new
   *            day's cumulative volume exceeded the whole previous day, so CVD
   *            and the profile silently fell back to the coalesced (and
   *            therefore under-counted) last-trade size all morning.
   */
  const today = PD.istDay();
  const rollover = (s.day && s.day !== today) ||
                   (q.vol > 0 && s.prevVol > 0 && q.vol < s.prevVol * 0.5);
  if (rollover) {
    s.cvd = 0; s.series = []; s.buckets = {}; s.totalVol = 0;
    s.bucketSize = 0; s.prevVol = 0; s.qtyEwma = 0; s.trades = 0;
    s.lastLtp = 0; s.lastBid = 0; s.lastAsk = 0; s.lastSide = 0;
    s.vpB = 0; s.vpS = 0; s.vpImbs = []; s.vpHist = [];
    s.vpin = null; s.vpPct = null;
  }
  s.day = today;

  /* The tap coalesces ticks within its flush window, so single-trade
   * quantities under-count. Cumulative day volume doesn't: its delta captures
   * every share traded between two snapshots. Use the delta for CVD/profile
   * magnitude, and the (possibly coalesced) last-trade size for print
   * detection only. */
  const dvol = q.vol > 0 && s.prevVol > 0 ? Math.max(0, q.vol - s.prevVol) : 0;
  if (q.vol > 0) s.prevVol = q.vol;
  const printQty = PD.num(q.lastQty);
  const qty = dvol > 0 ? dvol : printQty;

  if (qty > 0 && q.ltp > 0) {
    // Aggressor: against the book seen BEFORE this trade.
    let side = 0;
    if (s.lastAsk > 0 && q.ltp >= s.lastAsk) side = 1;
    else if (s.lastBid > 0 && q.ltp <= s.lastBid) side = -1;
    else if (s.lastLtp > 0) side = q.ltp > s.lastLtp ? 1 : q.ltp < s.lastLtp ? -1 : s.lastSide;
    s.lastSide = side;

    s.cvd += side * qty;

    /* ---- VPIN bucket fill (NIFTY FUT only) ----------------------------
     * Same signed volume the CVD just consumed, poured into fixed-volume
     * buckets. side 0 (no book, no tick direction yet) splits half/half —
     * volume counted, imbalance zero, direction never invented. A heavy
     * delta can close several buckets in one tick (a flush does exactly
     * that), hence the loop. */
    if (PD.F.vpinOn(k)) {
      let dv = qty;
      while (dv > 0) {
        const room = PD.F.VPIN_V - (s.vpB + s.vpS);
        const take = Math.min(dv, room);
        if (side > 0) s.vpB += take;
        else if (side < 0) s.vpS += take;
        else { s.vpB += take / 2; s.vpS += take / 2; }
        dv -= take;
        if (s.vpB + s.vpS >= PD.F.VPIN_V) {
          const imb = Math.abs(s.vpB - s.vpS) / PD.F.VPIN_V;
          s.vpImbs.push(imb);
          if (s.vpImbs.length > PD.F.VPIN_WIN) s.vpImbs.shift();
          s.vpin = s.vpImbs.reduce((a, b) => a + b, 0) / s.vpImbs.length;
          const prevPct = s.vpPct;
          let below = 0;
          for (const h of s.vpHist) if (h <= s.vpin) below++;
          s.vpPct = s.vpHist.length + 1 >= PD.F.VPIN_MINH
            ? Math.round(100 * below / Math.max(s.vpHist.length, 1)) : null;
          s.vpHist.push(s.vpin);
          s.vpB = 0; s.vpS = 0;
          /* THE BURST READ. Fires on the CROSSING into the 90th percentile,
           * not on every bucket that stays there, throttled like the print
           * alert. It carries the CVD lean of the last ~5 minutes because
           * VPIN alone is direction-blind — the reader needs both halves in
           * one sentence: fuel (VPIN) and side (CVD), or the honest
           * admission that the side is not known. */
          if (s.vpPct != null && s.vpPct >= 90 &&
              (prevPct == null || prevPct < 90) &&
              Date.now() - (s.vpAlertAt || 0) > PD.F.PRINT_GAP * 10) {
            s.vpAlertAt = Date.now();
            const n = s.series.length;
            const back = s.series[Math.max(0, n - 6)];
            const lean = n >= 2 && back
              ? Math.sign(s.cvd - back.cvd) : 0;
            PD.F.recordEvent({
              kind: "vpin",
              symbol: k.split(":")[1] || k,
              ts: Date.now(), price: q.ltp,
              pct: s.vpPct, lean,
            });
          }
        }
      }
    }

    // minute series
    const m = Math.floor(Date.now() / 60000);
    const last = s.series[s.series.length - 1];
    if (last && last.m === m) { last.cvd = s.cvd; last.p = q.ltp; }
    else {
      s.series.push({ m, cvd: s.cvd, p: q.ltp });
      if (s.series.length > PD.F.SERIES_MAX) s.series.shift();
      PD.F.checkDivergence(k, q);
    }

    /* ---- volume profile bucketing (recalibrated 1.20.0) ----------------
     *
     * The original rule was a flat ~5bps of price. Run against a real NIFTY
     * FUT session for the first time, that gave a 12.25-POINT bucket and TEN
     * buckets for the whole day — coarser than one sigma, so the POC could not
     * resolve anything finer than the bands themselves and sat frozen on one
     * value all session. On a 150-rupee option the same rule collapses to the
     * 0.05 minimum and produces over a thousand buckets.
     *
     * A price-percentage cannot serve both, because what matters is the day's
     * RANGE, not the price level — and the range is not known at the first
     * tick. So: START FINE (0.5bps, floor of one tick) and MERGE upward once
     * the profile gets too granular. Merging adjacent buckets is lossless
     * except at the new boundaries; splitting would be impossible, which is
     * why the cheap direction is the one we take. */
    if (!s.bucketSize) {
      s.bucketSize = Math.max(0.05, Math.round((q.ltp * 0.00005) / 0.05) * 0.05);
    }
    const bp = (Math.round(q.ltp / s.bucketSize) * s.bucketSize).toFixed(2);
    s.buckets[bp] = (s.buckets[bp] || 0) + qty;
    s.totalVol += qty;
    if (Object.keys(s.buckets).length > PD.F.MAX_BUCKETS) PD.F.coarsen(s);

    // big prints — judged on single-trade size, not the coalesced delta
    if (printQty > 0) {
      if (PD.F.PRINT_ALERTS &&
          s.trades >= PD.F.PRINT_MIN_TRADES && s.qtyEwma > 0 &&
          printQty >= s.qtyEwma * PD.F.PRINT_MULT &&
          Date.now() - s.lastPrintAlert > PD.F.PRINT_GAP) {
        s.lastPrintAlert = Date.now();
        PD.F.recordEvent({
          kind: "print",
          symbol: k.split(":")[1] || k,
          ts: Date.now(), price: q.ltp, qty: printQty,
          side: side > 0 ? "buy" : side < 0 ? "sell" : "",
        });
      }
      s.qtyEwma = s.qtyEwma ? s.qtyEwma * 0.95 + printQty * 0.05 : printQty;
      s.trades++;
    }

    PD.F.snapshot(k, q);
  }

  // remember the book for the NEXT trade's classification
  if (q.bid > 0) s.lastBid = q.bid;
  if (q.ask > 0) s.lastAsk = q.ask;
  if (q.ltp > 0) s.lastLtp = q.ltp;
};

PD.F.checkDivergence = function (k, q) {
  const s = PD.F.st(k);
  const n = s.series.length;
  if (n < PD.F.DIV_LOOKBACK + 2) return;
  const now = s.series[n - 1];
  const then = s.series[n - 1 - PD.F.DIV_LOOKBACK];
  const dp = now.p - then.p;
  const dc = now.cvd - then.cvd;
  // typical per-minute CVD movement, for significance
  let sum = 0;
  for (let i = n - PD.F.DIV_LOOKBACK; i < n; i++)
    sum += Math.abs(s.series[i].cvd - s.series[i - 1].cvd);
  const typical = sum / PD.F.DIV_LOOKBACK;
  if (!(typical > 0)) return;
  const priceMoved = Math.abs(dp) / then.p >= 0.0008;
  const cvdMeaningful = Math.abs(dc) >= 3 * typical;
  if (priceMoved && cvdMeaningful && Math.sign(dp) !== Math.sign(dc)) {
    if (Date.now() - s.lastDivAlert < PD.F.DIV_GAP) return;
    s.lastDivAlert = Date.now();
    PD.F.recordEvent({
      kind: "div",
      symbol: k.split(":")[1] || k,
      ts: Date.now(), price: q.ltp,
      dir: dp > 0 ? "bearish" : "bullish", // price up on selling = bearish div
    });
  }
};

PD.F.recordEvent = function (ev) {
  PD.emit("flow-alert", ev);
  if (PD.readonly) return;
  const cut = PD.sessionCut(); // whole-day retention for the review screenshot
  PD.state.flowEvents = (PD.state.flowEvents || [])
    .filter((e) => e.ts >= cut)
    .concat([ev])
    .slice(-400);
  PD.save();
};

/** POC + 70% value area from the profile buckets. */
PD.F.profileStats = function (k) {
  const s = PD.F.s[k];
  if (!s || !s.totalVol) return null;
  const rows = Object.entries(s.buckets)
    .map(([p, v]) => ({ p: parseFloat(p), v }))
    .sort((a, b) => a.p - b.p);
  if (!rows.length) return null;
  let pocIdx = 0;
  rows.forEach((r, i) => { if (r.v > rows[pocIdx].v) pocIdx = i; });
  // expand from POC toward the bigger neighbour until 70% of volume covered
  let lo = pocIdx, hi = pocIdx, acc = rows[pocIdx].v;
  const target = s.totalVol * 0.7;
  while (acc < target && (lo > 0 || hi < rows.length - 1)) {
    const below = lo > 0 ? rows[lo - 1].v : -1;
    const above = hi < rows.length - 1 ? rows[hi + 1].v : -1;
    if (above >= below) { hi++; acc += rows[hi].v; }
    else { lo--; acc += rows[lo].v; }
  }
  return { rows, poc: rows[pocIdx].p, vah: rows[hi].p, val: rows[lo].p, total: s.totalVol };
};

/** Compact snapshot for the chart frame (throttled). */
PD.F.snapshot = function (k, q) {
  if (PD.readonly) return;
  const s = PD.F.st(k);
  if (Date.now() - s.lastSnap < 5000) return;
  s.lastSnap = Date.now();
  const ps = PD.F.profileStats(k);
  if (!ps) return;
  // cap profile rows shipped to the chart
  let rows = ps.rows;
  if (rows.length > 60) {
    const g = Math.ceil(rows.length / 60);
    const merged = [];
    for (let i = 0; i < rows.length; i += g) {
      const chunk = rows.slice(i, i + g);
      merged.push({
        p: chunk.reduce((a, r) => a + r.p, 0) / chunk.length,
        v: chunk.reduce((a, r) => a + r.v, 0),
      });
    }
    rows = merged;
  }
  PD.state.flowSnap = PD.state.flowSnap || {};
  PD.state.flowSnap[k.split(":")[1] || k] = {
    cvd: Math.round(s.cvd),
    series: s.series.slice(-90).map((b) => ({ m: b.m, c: Math.round(b.cvd) })),
    profile: rows.map((r) => ({ p: Math.round(r.p * 100) / 100, v: r.v })),
    poc: ps.poc, vah: ps.vah, val: ps.val,
    // toxicity ships only where it is computed (NIFTY FUT); absent elsewhere
    vpin: s.vpin != null
      ? { v: Math.round(s.vpin * 1000) / 1000, pct: s.vpPct, n: s.vpHist.length }
      : undefined,
    at: Date.now(),
  };
  PD.save();
};
