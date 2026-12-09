/* PaperDesk — Band Rotation Auto-Pilot.
 *
 * Automates the user's own playbook, paper-only:
 *
 *   SIGNAL  zone-alert on an index FUTURE (bands need volume, so the future
 *           is the chart that "thinks"; indices themselves have no VWAP σ).
 *   GATE    touchVerdict must be positive — the same OI + CVD + day-type
 *           read the storyboard stamps on the chart. No confirmation, no trade.
 *   VEHICLE live: BUY the ATM option of that index (buy zone → CE, sell
 *           zone → PE), nearest expiry, 1 lot. In replay there is no option
 *           data (recordings hold the future only), so the backtest trades
 *           the future itself — labelled clearly.
 *   EXITS   managed on the UNDERLYING's live σ-ladder:
 *             stop starts beyond −3σ (band broke = plan broke),
 *             +1R → breakeven,
 *             each σ rung the price claims drags the stop one rung behind,
 *             opposite ±2σ band = target (full rotation captured).
 *           Bands are recomputed live, so on an expansion day the ladder
 *           widens with the blast instead of choking the runner.
 *   RAILS   one auto-trade per index at a time · max trades/day · no fresh
 *           entries after 14:45 IST · hard square-off 15:15 IST.
 *
 * Everything goes through PD.E.place/exit — the same simulated engine as
 * manual trades. Nothing here can ever touch a real order.
 */

PD.A = {
  SWEEP_MS: 2000,
  ENTRY_GAP_MS: 3 * 60000,     // min gap between auto entries per index
  // LEGACY (pre-1.18.0). Both cutoffs now live in settings and are applied by
  // PD.B.pocketGate — rotation stops at settings.pocketCutoff (13:15, her
  // validated number), blast at settings.blastCutoff (14:45). Kept only as the
  // fallback default so an old saved state without the new settings still has
  // a sane hard stop.
  CUTOFF_MIN: 14 * 60 + 45,
  SQUAREOFF_MIN: 15 * 60 + 15, // force-flat 15:15 IST
  SL_SIGMA: 3.25,              // initial stop: beyond the −3σ band
  TARGET_SIGMA: 2,             // opposite band = rotation complete
  INDICES: {
    BANKNIFTY: { seg: "NFO" },   // checked before NIFTY (prefix collision)
    FINNIFTY: { seg: "NFO", off: true },
    NIFTY: { seg: "NFO" },
    SENSEX: { seg: "BFO" },
  },
  s: {},           // index -> { pos, trades, lastEntry }
  _lastSweep: 0,
};

PD.A.defaults = function () {
  return {
    on: false,
    idx: { NIFTY: true, BANKNIFTY: true, SENSEX: true },
    setups: { rotation: true, blast: true },
    maxTrades: 4,
    log: [],
  };
};

PD.A.st = function (idx) {
  return PD.A.s[idx] || (PD.A.s[idx] = {
    pos: null, trades: 0, day: null, lastEntry: 0,
    refusals: 0, refusalBy: {},
  });
};

/**
 * Count a refusal by reason. The refusal count is the number the whole product
 * is really about: her accounts were gross-profitable and net-negative from
 * overtrading, so "trades I did not take, and why" is the score that matters —
 * not the P&L number the header used to shout.
 */
PD.A.countRefusal = function (st, gate) {
  if (!st || !gate || !gate.refusals.length) return;
  st.refusals = PD.num(st.refusals) + 1;
  st.refusalBy = st.refusalBy || {};
  const code = gate.refusals[0].code;
  st.refusalBy[code] = PD.num(st.refusalBy[code]) + 1;
};

PD.A.cfg = function () {
  if (!PD.state.auto) PD.state.auto = PD.A.defaults();
  if (!PD.state.auto.setups) PD.state.auto.setups = { rotation: true, blast: true }; // pre-1.16 states
  return PD.state.auto;
};

/** Which index does this quote key belong to — and is it that index's FUTURE? */
PD.A.indexOfKey = function (key) {
  const sym = String(key || "").split(":").slice(1).join(":").toUpperCase();
  if (!/FUT$/.test(sym)) return null;
  const names = Object.keys(PD.A.INDICES).sort((a, b) => b.length - a.length);
  for (const n of names) {
    if (PD.A.INDICES[n].off) continue;
    if (sym.startsWith(n) && /^\d{2}[A-Z]{3}FUT$/.test(sym.slice(n.length))) return n;
  }
  return null;
};

/** ATM option row for an index: nearest expiry, strike closest to the future. */
PD.A.pickAtm = function (idx, zone, undLtp) {
  if (!PD.A.INDICES[idx]) return null;
  const seg = PD.A.INDICES[idx].seg;
  const rows = (PD.Inst && PD.Inst.loaded && PD.Inst.loaded[seg]) || [];
  const want = zone === "buy" ? "CE" : "PE";
  const today = PD.E.istNow().toISOString().slice(0, 10);
  let expiry = null;
  for (const r of rows) {
    if (r.name !== idx || r.instrument_type !== want || !r.expiry || r.expiry < today) continue;
    if (!expiry || r.expiry < expiry) expiry = r.expiry;
  }
  if (!expiry) return null;
  let best = null, bestD = Infinity;
  for (const r of rows) {
    if (r.name !== idx || r.instrument_type !== want || r.expiry !== expiry) continue;
    const d = Math.abs(r.strike - undLtp);
    if (d < bestD) { bestD = d; best = r; }
  }
  return best;
};

PD.A.log = function (entry) {
  const cfg = PD.A.cfg();
  const cut = PD.sessionCut();
  cfg.log = (cfg.log || [])
    .filter((e) => e.ts >= cut)
    .concat([Object.assign({ ts: Date.now() }, entry)])
    .slice(-100);
  PD.save();
  PD.emit("auto-event", entry);
};

/* ---------- entry ---------- */

PD.A.onZoneAlert = async function (ev) {
  try {
    const cfg = PD.A.cfg();
    if (!cfg.on || PD.readonly) return;
    const idx = PD.A.indexOfKey(ev.key);
    if (!idx || !cfg.idx[idx]) return;
    const st = PD.A.st(idx);

    // Day rollover resets the trade counter.
    const day = PD.E.istNow().toISOString().slice(0, 10);
    if (st.day !== day) { st.day = day; st.trades = 0; st.refusals = 0; st.refusalBy = {}; }

    if (st.pos) return;                                          // one at a time
    if (st.trades >= PD.num(cfg.maxTrades, 4)) {
      return PD.A.log({ idx, kind: "skip", msg: `${idx}: aaj ke ${st.trades} auto-trades ho gaye — bas` });
    }
    if (Date.now() - st.lastEntry < PD.A.ENTRY_GAP_MS) return;

    if (cfg.setups && cfg.setups.rotation === false) return;

    /* THE POCKET GATE (1.18.0) — depth cap, session cutoff and DTE, all from
     * PD.B.pocketGate so the auto-pilot refuses exactly what the order pad and
     * the chart say it should. Before this, the auto-pilot would fade a 3.8σ
     * stretch on expiry day at 14:40, which is three of her validated refusals
     * in one trade. Every refusal is logged WITH ITS REASON and counted, so the
     * Auto tab shows what discipline actually bought her. */
    const gate = PD.B.pocketGate(ev.key, ev.zone, PD.num(ev.z), { setup: "rotation", idx });
    if (!gate.ok) {
      PD.A.countRefusal(st, gate);
      return PD.A.log({
        idx, kind: "skip", refusal: gate.refusals[0].code, z: PD.num(ev.z),
        msg: `${idx}: ${gate.refusals[0].msg}`,
      });
    }
    for (const w of gate.warnings) {
      PD.A.log({ idx, kind: "note", msg: `${idx}: ${w.msg}` });
    }

    // A recent blast means the day is expanding in one direction — fading
    // into it is the worst trade of a squeeze day. Sit out, say why.
    if (st.blastGuard && Date.now() < st.blastGuard.until) {
      const fade = (st.blastGuard.dir === 1 && ev.zone === "sell") || (st.blastGuard.dir === -1 && ev.zone === "buy");
      if (fade) {
        return PD.A.log({ idx, kind: "skip", msg: `${idx}: BLAST chal raha hai — uske khilaaf band-fade nahi karenge` });
      }
    }

    // THE GATE: the same verdict the storyboard writes on the chart.
    const v = PD.B.touchVerdict(ev.key, ev.zone);
    if (!v || v.score < 1) {
      return PD.A.log({
        idx, kind: "skip",
        msg: `${idx}: ${ev.zone === "buy" ? "buy" : "sell"} zone chhua par verdict ne roka — ${v ? v.label : "abhi padhne ko kuch nahi"}`,
      });
    }

    const und = PD.Q.cache[ev.key];
    const r = PD.B.read(ev.key, und);
    if (!und || !r.ready) return;
    const dir = ev.zone === "buy" ? 1 : -1;
    const sl = dir === 1 ? r.vwap - PD.A.SL_SIGMA * r.sigma : r.vwap + PD.A.SL_SIGMA * r.sigma;
    const pos = await PD.A._openTrade(idx, st, ev.key, ev.zone, dir, sl, "rotation");
    if (!pos) return;
    PD.A.log({
      idx, kind: "entry",
      msg: `${idx}: ${ev.zone === "buy" ? "▲ rotation-up" : "▼ rotation-down"} — BUY ${pos.sym} @ ${PD.num(pos.entryPrem).toFixed(2)} · ${v.label}`,
      sym: pos.sym, prem: pos.entryPrem, und: pos.entryUnd, verdict: v.label,
    });
    if (PD.UI && PD.UI.toast) PD.UI.toast(`AUTO: ${pos.side} ${pos.sym} — zone + verdict dono haan bole`, "good");
  } catch (e) {
    /* the auto-pilot must never break the tick pipeline */
  }
};

/* ---------- blast entry: the squeeze day breakout ---------- */

PD.A.onBlast = async function (ev) {
  try {
    const cfg = PD.A.cfg();
    if (!cfg.on || PD.readonly) return;
    if (cfg.setups && cfg.setups.blast === false) return;
    const idx = PD.A.indexOfKey(ev.key);
    if (!idx || !cfg.idx[idx]) return;
    const st = PD.A.st(idx);

    const day = PD.E.istNow().toISOString().slice(0, 10);
    if (st.day !== day) { st.day = day; st.trades = 0; st.refusals = 0; st.refusalBy = {}; }

    // Whatever happens next, remember the direction: no fading a blast.
    st.blastGuard = { dir: ev.dir, until: Date.now() + 45 * 60000 };

    if (st.pos) return;
    if (st.trades >= PD.num(cfg.maxTrades, 4)) {
      return PD.A.log({ idx, kind: "skip", msg: `${idx}: blast aaya par aaj ke trades ho gaye — dekhte rahenge` });
    }
    /* Blast keeps its own, later cutoff (settings.blastCutoff, default 14:45):
     * riding an expanding move late in the day is not the same trade as fading
     * a band late in the day, and only the fade was shown to lose. The cutoff
     * now comes from settings via the gate rather than a hardcoded constant, so
     * there is one place to change it. */
    const bg = PD.B.pocketGate(ev.key, ev.zone || (ev.dir === 1 ? "sell" : "buy"),
      PD.num(ev.z), { setup: "blast", idx });
    if (!bg.ok) {
      PD.A.countRefusal(st, bg);
      return PD.A.log({
        idx, kind: "skip", refusal: bg.refusals[0].code,
        msg: `${idx}: blast aaya par — ${bg.refusals[0].msg}`,
      });
    }
    if (Date.now() - st.lastEntry < PD.A.ENTRY_GAP_MS) return;

    /* NO verdict gate here: day-type says "trending" on a blast day, which is
     * exactly why the rotation gate would refuse — the blast IS the signal
     * (coil + |z|≥2 + σ expanding already confirmed it in bands.js). */
    const und = PD.Q.cache[ev.key];
    const r = PD.B.read(ev.key, und);
    if (!und || !r.ready) return;
    const zone = ev.dir === 1 ? "buy" : "sell";       // CE on up-blast, PE on down
    const sl = r.vwap;                                // stop at the pivot she rides from
    const pos = await PD.A._openTrade(idx, st, ev.key, zone, ev.dir, sl, "blast");
    if (!pos) return;
    PD.A.log({
      idx, kind: "entry",
      msg: `${idx}: ⚡ BLAST ${ev.dir === 1 ? "▲" : "▼"} — coil toota (${ev.z >= 0 ? "+" : ""}${ev.z}σ, σ phail raha) — BUY ${pos.sym} @ ${PD.num(pos.entryPrem).toFixed(2)} · stop pivot (VWAP) pe, ride on`,
      sym: pos.sym, prem: pos.entryPrem, und: pos.entryUnd,
    });
    if (PD.UI && PD.UI.toast) PD.UI.toast(`AUTO ⚡ BLAST: BUY ${pos.sym} — coil toota, ride pakdi`, "good");
  } catch (e) {
    /* never break the tick pipeline */
  }
};

/** Shared trade opener: vehicle selection (ATM option live / future in
 * replay), the order, and the managed-position record. */
PD.A._openTrade = async function (idx, st, undKey, zone, dir, sl, mode) {
  const und = PD.Q.cache[undKey];
  if (!und) return null;
  const risk = Math.abs(und.ltp - sl);
  if (!(risk > 0)) return null;

  let leg = null;
  if (PD.R && PD.R.active) {
    const [exchange, tradingsymbol] = [undKey.split(":")[0], undKey.split(":").slice(1).join(":")];
    const lot = (PD.state.watchlist.find((w) => `${w.exchange}:${w.tradingsymbol}` === undKey) || {}).lot_size ||
      ((PD.Inst.loaded[exchange] || []).find((x) => x.tradingsymbol === tradingsymbol) || {}).lot_size || 1;
    leg = { exchange, tradingsymbol, segment: "FUT", lot, side: dir === 1 ? "BUY" : "SELL", key: undKey };
  } else {
    const row = PD.A.pickAtm(idx, zone, und.ltp);
    if (!row) {
      PD.A.log({ idx, kind: "skip", msg: `${idx}: ATM option nahi mila (instrument list load hui?)` });
      return null;
    }
    const optKey = `${row.exchange}:${row.tradingsymbol}`;
    // The strike may not be streaming yet — subscribe and give it a moment.
    PD.Q.subscribe(optKey);
    PD.Q.requestStream([optKey]);
    for (let i = 0; i < 6 && !(PD.Q.cache[optKey] && PD.Q.cache[optKey].ltp > 0); i++) {
      await new Promise((res) => setTimeout(res, 500));
    }
    if (!(PD.Q.cache[optKey] && PD.Q.cache[optKey].ltp > 0)) {
      PD.A.log({ idx, kind: "skip", msg: `${idx}: ${row.tradingsymbol} ka bhav hi nahi aaya — trade skip (marketwatch me add karke dekho)` });
      return null;
    }
    leg = { exchange: row.exchange, tradingsymbol: row.tradingsymbol, segment: "OPT", lot: row.lot_size, side: "BUY", key: optKey };
  }

  const o = PD.E.place({
    exchange: leg.exchange, tradingsymbol: leg.tradingsymbol, segment: leg.segment,
    product: "NRML", side: leg.side, type: "MARKET", qty: leg.lot, lotSize: leg.lot,
    setup: mode === "blast" ? "Coil & Blast AUTO" : "Band Rotation AUTO",
  });
  if (!o || o.status !== "COMPLETE") {
    PD.A.log({ idx, kind: "skip", msg: `${idx}: order reject — ${(o && o.message) || "?"}` });
    return null;
  }

  st.trades++;
  st.lastEntry = Date.now();
  st.pos = {
    idx, dir, mode,
    undKey,
    posKey: `${leg.exchange}:${leg.tradingsymbol}:NRML`,
    legKey: leg.key,
    sym: leg.tradingsymbol,
    side: leg.side,
    entryUnd: und.ltp,
    entryPrem: PD.num(o.avgPrice, PD.num(PD.Q.cache[leg.key] && PD.Q.cache[leg.key].ltp)),
    qty: leg.lot,
    sl, sl0: sl, risk, be: false,
    hi: und.ltp, lo: und.ltp,
    openedAt: Date.now(),
  };
  return st.pos;
};

/* ---------- exit management: the σ-ladder ---------- */

PD.A.exitPos = function (st, why, tone) {
  const p = st.pos;
  if (!p) return;
  st.pos = null;
  let pnl = 0;
  try {
    const q = PD.Q.cache[p.legKey];
    const exitPrem = PD.num(q && q.ltp, p.entryPrem);
    const sideMul = PD.R && PD.R.active && p.dir === -1 ? -1 : 1; // replay short-FUT
    pnl = (exitPrem - p.entryPrem) * p.qty * sideMul;
    PD.E.exit(p.posKey);
    PD.A.log({
      idx: p.idx, kind: "exit",
      msg: `${p.idx}: EXIT ${p.sym} @ ${exitPrem.toFixed(2)} — ${why} · P&L ${pnl >= 0 ? "+" : ""}${Math.round(pnl)}`,
      sym: p.sym, prem: exitPrem, pnl: Math.round(pnl), why,
    });
    if (PD.UI && PD.UI.toast) PD.UI.toast(`AUTO exit: ${p.sym} — ${why}`, tone || (pnl >= 0 ? "good" : "err"));
  } catch (e) { /* ignore */ }
};

PD.A.sweep = function () {
  const now = Date.now();
  if (now - PD.A._lastSweep < PD.A.SWEEP_MS) return;
  PD.A._lastSweep = now;
  const cfg = PD.state.auto;
  if (!cfg || PD.readonly) return;

  const nowIst = PD.E.istNow();
  const min = nowIst.getHours() * 60 + nowIst.getMinutes();

  for (const idx of Object.keys(PD.A.s)) {
    const st = PD.A.s[idx];
    const p = st.pos;
    if (!p) continue;

    // The engine may have flattened us (manual exit, expiry) — accept reality.
    const pos = PD.state.positions[p.posKey];
    if (!pos || !pos.qty) {
      st.pos = null;
      PD.A.log({ idx, kind: "exit", msg: `${idx}: ${p.sym} bahar se flat hua (manual exit?) — auto ne haath jod liye` });
      continue;
    }

    if (min >= PD.A.SQUAREOFF_MIN) {
      PD.A.exitPos(st, "15:15 square-off — din band", "warn");
      continue;
    }

    const und = PD.Q.cache[p.undKey];
    if (!und || !(und.ltp > 0)) continue;
    const r = PD.B.read(p.undKey, und);
    const px = und.ltp;

    if (p.dir === 1) p.hi = Math.max(p.hi, px);
    else p.lo = Math.min(p.lo, px);

    // +1R → breakeven, whatever the mode. From here the trade is free.
    const gain = p.dir === 1 ? px - p.entryUnd : p.entryUnd - px;
    if (!p.be && gain >= p.risk) {
      p.sl = p.dir === 1 ? Math.max(p.sl, p.entryUnd) : Math.min(p.sl, p.entryUnd);
      p.be = true;
      PD.A.log({ idx, kind: "note", msg: `${idx}: +1R — stop breakeven pe. Ab ye trade FREE hai, saans lo.` });
    }

    if (r.ready) {
      /* Generalised σ-ladder: however many rungs the extreme has claimed in
       * our direction, the stop trails ONE rung behind — computed off LIVE
       * vwap and σ, so an expanding blast widens the ladder with itself.
       *   rotation: hi≥vwap → sl vwap−1σ · hi≥vwap+1σ → sl vwap · target +2σ
       *   blast:    same rungs but NO target — ride until the trail catches */
      const extreme = p.dir === 1 ? p.hi : p.lo;
      const rungs = Math.floor(((extreme - r.vwap) / r.sigma) * p.dir);
      if (rungs >= 0) {
        const trail = r.vwap + p.dir * (rungs - 1) * r.sigma;
        p.sl = p.dir === 1 ? Math.max(p.sl, trail) : Math.min(p.sl, trail);
      }
      if (p.mode !== "blast") {
        const target = r.vwap + p.dir * PD.A.TARGET_SIGMA * r.sigma;
        if (p.dir === 1 ? px >= target : px <= target) {
          PD.A.exitPos(st, `opposite band (${p.dir === 1 ? "+" : "−"}2σ) — poori rotation capture`);
          continue;
        }
      }
    }

    const stopped = p.dir === 1 ? px <= p.sl : px >= p.sl;
    if (stopped) {
      // Did the trail ever move past where it started? That is the honest
      // line between "the ride ended" and "the idea failed".
      const trailed = p.dir === 1 ? p.sl > p.sl0 : p.sl < p.sl0;
      PD.A.exitPos(st, p.mode === "blast"
        ? (trailed || p.be ? "blast ride khatam — trail ne profit lock kiya" : "blast fail — stop pivot pe laga")
        : (trailed || p.be ? "trail stop (profit lock)" : "stop — band toot gaya"));
    }
  }
};

PD.on("zone-alert", (ev) => { PD.A.onZoneAlert(ev); });
PD.on("blast-alert", (ev) => { PD.A.onBlast(ev); });
PD.on("quotes", () => { try { PD.A.sweep(); } catch (e) { /* never break ticks */ } });
