/* PaperDesk — live option chain engine.
 *
 * Subscribes its own strip of strikes around ATM (CE + PE + the future + spot)
 * through the same WebSocket tap that powers everything else, then computes
 * per-strike OI change, PCR, max pain, implied volatility and Greeks.
 *
 * HONEST LIMIT: Kite's tick packet carries the CURRENT open interest but not
 * yesterday's close OI, so "ΔOI" here is measured from the first reading of
 * this session (the moment you loaded the chain). Load the chain at 9:15 and
 * it matches the exchange's day change; join at noon and it shows the change
 * since noon. The header says which baseline is in effect.
 *
 * Pricing model: Black-76 on the future (r = 0 over intraday horizons). IV is
 * recovered by bisection from the option LTP; Greeks come from the same model.
 */

PD.C = {
  a: null,             // active chain descriptor
  quiet: new Set(),    // option keys that must NOT feed bands/flow/zone alerts
  SPAN: 5,             // strikes each side of ATM (11 total — keeps the strip light)
  RECENTER_AT: 3,      // re-center subscriptions when ATM drifts this many strikes
  timer: null,
};

/* Index spot symbols on NSE for the common F&O underlyings. Anything not in
 * this map is treated as a stock (spot = NSE:<name>). */
PD.C.SPOT = {
  NIFTY: "NIFTY 50",
  BANKNIFTY: "NIFTY BANK",
  FINNIFTY: "NIFTY FIN SERVICE",
  MIDCPNIFTY: "NIFTY MID SELECT",
};

/* ---------- Black-76 (future-based) pricing, IV, Greeks ---------- */

PD.C.phi = (x) => Math.exp(-0.5 * x * x) / Math.sqrt(2 * Math.PI);

/** Cumulative normal via Abramowitz–Stegun 7.1.26 — plenty for IV work. */
PD.C.cnorm = function (x) {
  const sign = x < 0 ? -1 : 1;
  const a = Math.abs(x) / Math.SQRT2;
  const t = 1 / (1 + 0.3275911 * a);
  const y =
    1 -
    (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) *
      t *
      Math.exp(-a * a);
  return 0.5 * (1 + sign * y);
};

/** Black-76 option price on the future F. iv is annualised (0.14 = 14%). */
PD.C.bsPrice = function (F, K, T, iv, isCall) {
  if (!(F > 0) || !(K > 0)) return 0;
  if (!(T > 0) || !(iv > 0)) return Math.max(0, isCall ? F - K : K - F);
  const sT = iv * Math.sqrt(T);
  const d1 = (Math.log(F / K) + 0.5 * iv * iv * T) / sT;
  const d2 = d1 - sT;
  const N = PD.C.cnorm;
  return isCall ? F * N(d1) - K * N(d2) : K * N(-d2) - F * N(-d1);
};

/** Invert bsPrice for iv by bisection. Returns 0 when no vol explains the price. */
PD.C.bsIv = function (price, F, K, T, isCall) {
  if (!(price > 0) || !(F > 0) || !(K > 0) || !(T > 0)) return 0;
  const intrinsic = Math.max(0, isCall ? F - K : K - F);
  if (price <= intrinsic + 0.01) return 0; // at/inside intrinsic — no time value
  let lo = 0.005, hi = 5;
  if (PD.C.bsPrice(F, K, T, hi, isCall) < price) return 0; // absurd premium
  for (let i = 0; i < 60; i++) {
    const mid = (lo + hi) / 2;
    if (PD.C.bsPrice(F, K, T, mid, isCall) < price) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
};

/** Greeks under Black-76. vega per 1 vol-point, theta per calendar day. */
PD.C.bsGreeks = function (F, K, T, iv, isCall) {
  if (!(F > 0) || !(K > 0) || !(T > 0) || !(iv > 0)) {
    const d = !(T > 0) || !(iv > 0) ? (isCall ? (F > K ? 1 : 0) : F < K ? -1 : 0) : 0;
    return { delta: d, gamma: 0, theta: 0, vega: 0 };
  }
  const sT = iv * Math.sqrt(T);
  const d1 = (Math.log(F / K) + 0.5 * iv * iv * T) / sT;
  const Nd1 = PD.C.cnorm(d1);
  const pdf = PD.C.phi(d1);
  return {
    delta: isCall ? Nd1 : Nd1 - 1,
    gamma: pdf / (F * sT),
    vega: (F * pdf * Math.sqrt(T)) / 100,
    theta: -(F * pdf * iv) / (2 * Math.sqrt(T)) / 365,
  };
};

/** Year fraction from now until 15:30 IST on the expiry date (YYYY-MM-DD). */
PD.C.yearsTo = function (expiry, nowMs) {
  if (!expiry) return 0;
  const end = Date.parse(`${expiry}T15:30:00+05:30`);
  if (!Number.isFinite(end)) return 0;
  const ms = end - (nowMs || Date.now());
  return Math.max(0, ms / (365 * 24 * 3600 * 1000));
};

/* ---------- chain construction ---------- */

/** Distinct option expiries for an underlying, soonest first, past ones dropped. */
PD.C.expiriesFor = function (rows, name, todayStr) {
  const up = PD.unq(name).toUpperCase();
  const today = todayStr || new Date().toISOString().slice(0, 10);
  const set = new Set();
  for (const r of rows || []) {
    if (r.name !== up) continue;
    if (r.instrument_type !== "CE" && r.instrument_type !== "PE") continue;
    if (r.expiry && r.expiry >= today) set.add(r.expiry);
  }
  return Array.from(set).sort();
};

/** All strikes for (name, expiry), sorted, plus the inferred strike step. */
PD.C.strikesFor = function (rows, name, expiry) {
  const up = PD.unq(name).toUpperCase();
  const set = new Set();
  for (const r of rows || []) {
    if (r.name !== up || r.expiry !== expiry) continue;
    if (r.instrument_type !== "CE" && r.instrument_type !== "PE") continue;
    if (r.strike > 0) set.add(r.strike);
  }
  const strikes = Array.from(set).sort((a, b) => a - b);
  let step = 0;
  for (let i = 1; i < strikes.length; i++) {
    const d = strikes[i] - strikes[i - 1];
    if (d > 0 && (!step || d < step)) step = d;
  }
  return { strikes, step };
};

/** Nearest-expiry future row for the underlying (the chain's anchor). */
PD.C.futureFor = function (rows, name, todayStr) {
  const up = PD.unq(name).toUpperCase();
  const today = todayStr || new Date().toISOString().slice(0, 10);
  let best = null;
  for (const r of rows || []) {
    if (r.name !== up || r.instrument_type !== "FUT") continue;
    if (!r.expiry || r.expiry < today) continue;
    if (!best || r.expiry < best.expiry) best = r;
  }
  return best;
};

/** Pick the window of SPAN strikes each side of the anchor price. */
PD.C.windowAround = function (strikes, anchor, span) {
  if (!strikes.length) return [];
  const n = span || PD.C.SPAN;
  let ai = 0, bestD = Infinity;
  const target = anchor > 0 ? anchor : strikes[Math.floor(strikes.length / 2)];
  for (let i = 0; i < strikes.length; i++) {
    const d = Math.abs(strikes[i] - target);
    if (d < bestD) { bestD = d; ai = i; }
  }
  const lo = Math.max(0, ai - n);
  const hi = Math.min(strikes.length - 1, ai + n);
  return strikes.slice(lo, hi + 1);
};

/** The chain's working price: future LTP, else spot LTP, else 0. */
PD.C.anchor = function () {
  const a = PD.C.a;
  if (!a) return 0;
  const f = PD.Q.get(a.futKey);
  if (f && f.ltp > 0) return f.ltp;
  const s = PD.Q.get(a.spotKey);
  if (s && s.ltp > 0) return s.ltp;
  return 0;
};

PD.C.atmStrike = function () {
  const a = PD.C.a;
  if (!a || !a.window.length) return 0;
  const px = PD.C.anchor();
  const target = px > 0 ? px : a.window[Math.floor(a.window.length / 2)];
  let best = a.window[0];
  for (const k of a.window) if (Math.abs(k - target) < Math.abs(best - target)) best = k;
  return best;
};

/** Load a chain: resolve instruments, subscribe the strip, start snapshots. */
PD.C.load = async function (name, expiry) {
  const up = PD.unq(name).toUpperCase();
  if (!up) return { ok: false, error: "no underlying" };
  let rows;
  try {
    rows = await PD.Inst.load("NFO");
  } catch (e) {
    return { ok: false, error: "instrument dump not available" };
  }

  const expiries = PD.C.expiriesFor(rows, up);
  if (!expiries.length) return { ok: false, error: `no options found for ${up}` };
  const exp = expiry && expiries.includes(expiry) ? expiry : expiries[0];

  const { strikes, step } = PD.C.strikesFor(rows, up, exp);
  if (!strikes.length) return { ok: false, error: "no strikes in dump" };

  const fut = PD.C.futureFor(rows, up);
  const spotSym = PD.C.SPOT[up] || up;

  // Index by strike for the two option legs.
  const ce = {}, pe = {}, lotByAny = {};
  for (const r of rows) {
    if (r.name !== up || r.expiry !== exp) continue;
    if (r.instrument_type === "CE") { ce[r.strike] = r; lotByAny.v = r.lot_size; }
    else if (r.instrument_type === "PE") pe[r.strike] = r;
  }

  PD.C.unload(); // drop the previous chain's subscriptions cleanly

  PD.C.a = {
    name: up,
    expiry: exp,
    expiries,
    strikes,
    step,
    lot: lotByAny.v || (fut ? fut.lot_size : 1),
    futKey: fut ? `NFO:${fut.tradingsymbol}` : null,
    futSymbol: fut ? fut.tradingsymbol : "",
    spotKey: `NSE:${spotSym}`,
    spotSymbol: spotSym,
    ce, pe,
    window: [],
    loadedAt: Date.now(),
  };

  // Anchor instruments first so ATM can be found.
  if (PD.C.a.futKey) PD.Q.subscribe(PD.C.a.futKey);
  PD.Q.subscribe(PD.C.a.spotKey);

  // Give the stream a moment to price the anchor, then build the strip. When
  // the market is closed there are no ticks — fall back to the median strike.
  await new Promise((res) => setTimeout(res, PD.C.anchor() > 0 ? 0 : 1500));
  PD.C.buildWindow();

  PD.C.startTimer();
  if (!PD.readonly) {
    PD.state.chainSel = { name: up, expiry: exp };
    PD.save();
  }
  PD.emit("chain", { loaded: true });
  return { ok: true, expiry: exp, strikes: PD.C.a.window.length };
};

/** (Re)subscribe the strikes around the current anchor. Additive on re-center. */
PD.C.buildWindow = function () {
  const a = PD.C.a;
  if (!a) return;
  const before = a.window.join(",");
  a.window = PD.C.windowAround(a.strikes, PD.C.anchor(), PD.C.SPAN);
  // Different strikes = different OI totals; a stale baseline would fake a
  // huge "trend". Start the trending-OI history fresh.
  if (a.window.join(",") !== before) PD.C.oiHist = [];
  const day = PD.C.dayStr();
  PD.state.chainBase = PD.state.chainBase || {};
  if (PD.state.chainBase.__day !== day) PD.state.chainBase = { __day: day };

  for (const k of a.window) {
    for (const leg of ["ce", "pe"]) {
      const r = a[leg][k];
      if (!r) continue;
      const key = `NFO:${r.tradingsymbol}`;
      // Chain strikes stream prices but must not spawn band-zone/flow alerts —
      // 40 extra instruments through those engines is pure toast spam.
      if (!(PD.state.watchlist || []).some((w) => `${w.exchange}:${w.tradingsymbol}` === key)) {
        PD.C.quiet.add(key);
      }
      PD.Q.subscribe(key);
    }
  }
};

PD.C.dayStr = function () {
  const ist = PD.E && PD.E.istNow ? PD.E.istNow() : new Date();
  return ist.toISOString().slice(0, 10);
};

PD.C.unload = function () {
  const a = PD.C.a;
  if (a) {
    for (const k of Object.keys(a.ce).concat(Object.keys(a.pe))) {
      const rc = a.ce[k], rp = a.pe[k];
      if (rc) { PD.Q.unsubscribe(`NFO:${rc.tradingsymbol}`); PD.C.quiet.delete(`NFO:${rc.tradingsymbol}`); }
      if (rp) { PD.Q.unsubscribe(`NFO:${rp.tradingsymbol}`); PD.C.quiet.delete(`NFO:${rp.tradingsymbol}`); }
    }
  }
  PD.C.a = null;
  PD.C.stopTimer();
  if (!PD.readonly && PD.state) {
    PD.state.chainSel = null;
    PD.state.chainSnap = {};
    PD.save();
  }
};

/* ---------- per-strike table ---------- */

/** One computed row per strike in the window. */
PD.C.rowsNow = function (nowMs) {
  const a = PD.C.a;
  if (!a) return [];
  const T = PD.C.yearsTo(a.expiry, nowMs);
  const F = PD.C.anchor();
  const base = PD.state.chainBase || {};
  const out = [];
  for (const k of a.window) {
    const row = { strike: k, ce: null, pe: null };
    for (const leg of ["ce", "pe"]) {
      const r = a[leg][k];
      if (!r) continue;
      const key = `NFO:${r.tradingsymbol}`;
      const q = PD.Q.get(key);
      const oi = q ? PD.num(q.oi) : 0;
      if (oi > 0 && base[key] == null && !PD.readonly) base[key] = oi; // session baseline
      const iv = q && q.ltp > 0 && F > 0 ? PD.C.bsIv(q.ltp, F, k, T, leg === "ce") : 0;
      row[leg] = {
        key,
        tradingsymbol: r.tradingsymbol,
        lot: r.lot_size,
        ltp: q ? q.ltp : 0,
        oi,
        doi: oi > 0 && base[key] > 0 ? oi - base[key] : 0,
        vol: q ? PD.num(q.vol) : 0,
        iv: Math.round(iv * 1000) / 10, // percent, 1dp
      };
    }
    out.push(row);
  }
  PD.state.chainBase = base;
  return out;
};

/** Put/Call OI ratio over the visible strip. */
PD.C.pcr = function (rows) {
  let ceOi = 0, peOi = 0;
  for (const r of rows || []) {
    if (r.ce) ceOi += r.ce.oi;
    if (r.pe) peOi += r.pe.oi;
  }
  return ceOi > 0 ? Math.round((peOi / ceOi) * 100) / 100 : 0;
};

/** Max pain: the expiry price that pays option BUYERS the least. */
PD.C.maxPain = function (rows) {
  let best = 0, bestPain = Infinity;
  for (const s of rows || []) {
    let pain = 0;
    for (const r of rows) {
      if (r.ce && s.strike > r.strike) pain += r.ce.oi * (s.strike - r.strike);
      if (r.pe && s.strike < r.strike) pain += r.pe.oi * (r.strike - s.strike);
    }
    if (pain < bestPain) { bestPain = pain; best = s.strike; }
  }
  return best;
};

/** ATM IV: average of the CE and PE readings at the ATM strike. */
PD.C.atmIv = function (rows) {
  const atm = PD.C.atmStrike();
  const r = (rows || []).find((x) => x.strike === atm);
  if (!r) return 0;
  const ivs = [r.ce, r.pe].filter((l) => l && l.iv > 0).map((l) => l.iv);
  if (!ivs.length) return 0;
  return Math.round((ivs.reduce((a, b) => a + b, 0) / ivs.length) * 10) / 10;
};

/** Support/resistance walls: heaviest PE OI below the anchor, CE OI above. */
PD.C.walls = function (rows) {
  const F = PD.C.anchor();
  let sup = null, res = null;
  for (const r of rows || []) {
    if (r.pe && (F <= 0 || r.strike <= F) && (!sup || r.pe.oi > sup.oi)) sup = { strike: r.strike, oi: r.pe.oi };
    if (r.ce && (F <= 0 || r.strike >= F) && (!res || r.ce.oi > res.oi)) res = { strike: r.strike, oi: r.ce.oi };
  }
  return { support: sup, resistance: res };
};

/* ---------- portfolio Greeks ---------- */

/** Net Greeks across every OPEN option position on the loaded underlying. */
PD.C.portfolioGreeks = function (nowMs) {
  const a = PD.C.a;
  if (!a) return null;
  const F = PD.C.anchor();
  const out = { delta: 0, gamma: 0, theta: 0, vega: 0, legs: 0 };
  for (const p of Object.values(PD.state.positions || {})) {
    if (p.qty === 0 || p.segment !== PD.SEGMENTS.OPT) continue;
    const m = String(p.tradingsymbol).match(/^([A-Z]+?)(\d.*?)(\d+(?:\.\d+)?)(CE|PE)$/);
    if (!m || m[1] !== a.name) continue;
    const strike = parseFloat(m[3]);
    const isCall = m[4] === "CE";
    // Expiry: trust the chain's expiry when the symbol belongs to it, else skip
    // (cross-expiry Greeks with the wrong T are worse than no Greeks).
    const inChain = (isCall ? a.ce : a.pe)[strike];
    if (!inChain || inChain.tradingsymbol !== p.tradingsymbol) continue;
    const T = PD.C.yearsTo(a.expiry, nowMs);
    const q = PD.Q.get(`NFO:${p.tradingsymbol}`);
    const iv = q && q.ltp > 0 && F > 0 ? PD.C.bsIv(q.ltp, F, strike, T, isCall) : 0;
    if (!(iv > 0)) continue;
    const g = PD.C.bsGreeks(F, strike, T, iv, isCall);
    out.delta += g.delta * p.qty;
    out.gamma += g.gamma * p.qty;
    out.theta += g.theta * p.qty;
    out.vega += g.vega * p.qty;
    out.legs++;
  }
  return out;
};

/* ---------- Trending OI: ΔCall vs ΔPut over a rolling window ----------
 *
 * The OI-Pulse-style read: over the last N minutes, how much CALL OI was
 * written vs how much PUT OI. Put writing under the price = bullish support;
 * call writing above = bearish lid. One number (strength %) says who's
 * winning the writing war and by how much. */

PD.C.oiHist = [];              // [{ts, ce, pe}] totals over the visible strip
PD.C.TREND_WINDOW = 15 * 60000;
PD.C.HIST_KEEP = 65 * 60000;

PD.C.recordOiTotals = function (rows) {
  let ce = 0, pe = 0, seen = 0;
  for (const r of rows || []) {
    if (r.ce && r.ce.oi > 0) { ce += r.ce.oi; seen++; }
    if (r.pe && r.pe.oi > 0) { pe += r.pe.oi; seen++; }
  }
  if (!seen) return;
  const now = Date.now();
  const last = PD.C.oiHist[PD.C.oiHist.length - 1];
  if (last && now - last.ts < 8000) return;   // ~one point per snapshot tick
  PD.C.oiHist.push({ ts: now, ce, pe });
  while (PD.C.oiHist.length && now - PD.C.oiHist[0].ts > PD.C.HIST_KEEP) PD.C.oiHist.shift();
};

/** Strength of OI writing over the window. Positive = bullish (puts written). */
PD.C.trendOi = function (windowMs) {
  const w = windowMs || PD.C.TREND_WINDOW;
  const h = PD.C.oiHist;
  if (h.length < 2) return null;
  const now = h[h.length - 1];
  const target = now.ts - w;
  let base = h[0];
  for (const p of h) {
    if (p.ts <= target) base = p;
    else break;
  }
  if (base === now) return null;
  /* Freshness: if the newest point isn't recent, say nothing. |diff| also
   * covers replay (virtual clock ≠ these real-time stamps): the live chain's
   * OI trend must never leak into a replayed day's verdict. */
  if (Math.abs(Date.now() - now.ts) > 3 * 60000) return null;
  const spanMin = Math.max(1, Math.round((now.ts - base.ts) / 60000));
  if (spanMin < 3) return null;               // too little history to judge
  const dCe = now.ce - base.ce;
  const dPe = now.pe - base.pe;
  const total = Math.abs(dCe) + Math.abs(dPe);
  if (!(total > 0)) return null;
  // Bullish force: puts being written (dPe>0) and calls being unwound (dCe<0).
  const strength = Math.round(((dPe - dCe) / total) * 100);
  const label =
    strength >= 15 ? "bullish" : strength <= -15 ? "bearish" : "neutral";
  return { dCe, dPe, diff: dPe - dCe, strength, spanMin, label };
};

/* ---------- chart snapshot ---------- */

PD.C.SNAP_MS = 10000;

PD.C.snapshot = function () {
  const a = PD.C.a;
  if (!a || PD.readonly) return;
  const rows = PD.C.rowsNow();
  if (!rows.length) return;
  PD.C.recordOiTotals(rows);
  const w = PD.C.walls(rows);
  const entry = {
    underlying: a.name,
    expiry: a.expiry,
    spot: PD.C.anchor(),
    step: a.step,
    pcr: PD.C.pcr(rows),
    maxPain: PD.C.maxPain(rows),
    atmIv: PD.C.atmIv(rows),
    support: w.support,
    resistance: w.resistance,
    trend: PD.C.trendOi(),
    walls: rows
      .map((r) => ({ k: r.strike, ce: r.ce ? r.ce.oi : 0, pe: r.pe ? r.pe.oi : 0 }))
      .filter((x) => x.ce > 0 || x.pe > 0),
    at: Date.now(),
  };
  PD.state.chainSnap = {};
  // Key under both the future symbol and the spot symbol so the walls render
  // whether the user is charting NIFTY25AUGFUT or NIFTY 50.
  if (a.futSymbol) PD.state.chainSnap[a.futSymbol] = entry;
  PD.state.chainSnap[a.spotSymbol] = entry;
  PD.save();
};

/** Re-center the strip if price walked away from the middle of the window. */
PD.C.maybeRecenter = function () {
  const a = PD.C.a;
  if (!a || !a.window.length || !a.step) return;
  const F = PD.C.anchor();
  if (!(F > 0)) return;
  const mid = a.window[Math.floor(a.window.length / 2)];
  if (Math.abs(F - mid) >= a.step * PD.C.RECENTER_AT) PD.C.buildWindow();
};

PD.C.startTimer = function () {
  PD.C.stopTimer();
  PD.C.timer = setInterval(() => {
    try {
      PD.C.maybeRecenter();
      PD.C.snapshot();
    } catch (e) { /* the chain must never take the panel down */ }
  }, PD.C.SNAP_MS);
  window.__pd_chainTimer = PD.C.timer;
};

PD.C.stopTimer = function () {
  if (PD.C.timer) clearInterval(PD.C.timer);
  if (window.__pd_chainTimer && window.__pd_chainTimer !== PD.C.timer) {
    clearInterval(window.__pd_chainTimer);
  }
  PD.C.timer = null;
  window.__pd_chainTimer = null;
};

/** Restore the last chain after a reload (called from main once dumps are in). */
PD.C.restore = async function () {
  const sel = PD.state.chainSel;
  if (sel && sel.name) {
    try { await PD.C.load(sel.name, sel.expiry); } catch (e) { /* ignore */ }
  }
};

PD.C.fmtOiLakh = function (v) {
  if (!Number.isFinite(v)) return "—";
  const ab = Math.abs(v);
  if (ab >= 1e7) return (v / 1e7).toFixed(2) + "cr";
  if (ab >= 1e5) return (v / 1e5).toFixed(1) + "L";
  if (ab >= 1e3) return (v / 1e3).toFixed(1) + "k";
  return String(v);
};
