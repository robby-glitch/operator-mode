/* PaperDesk — Hold Assist ("trade pakad ke baithne wala saathi").
 *
 * Trade LENE ke tools alag hain; trade HOLD karne ka dar alag cheez hai. Ye
 * engine har open position ke liye teen sawalon ka live jawab rakhta hai:
 *
 *   1. Meri entry wali wajah abhi bhi zinda hai?  → thesis INTACT/WEAKENING/BROKEN
 *   2. Main kitna aage/peeche hoon PLAN ke hisaab se? → R-multiples (rupaye nahi)
 *   3. Ye pullback noise hai ya asli move?        → volume/CVD se imandaar jawab
 *
 * Sab kuch chart pe position line ke saath chip me, panel me in-trade card me,
 * aur zaroori waqt pe toast me. Koi nayi khidki nahi — jahan aankh hai wahin jawab.
 */

PD.H = {
  SWEEP_MS: 3000,          // re-assess cadence
  NUDGE_R: 1,              // +1R par breakeven ka nudge
  NOISE_MULT: 2,           // 1-min adverse move > 2× normal → classify it
  NOISE_GAP: 5 * 60000,    // per-instrument alert spacing
  _lastSweep: 0,
  _st: {},                 // posKey -> {nudged, lastNoise, lastPx, lastPxTs}
};

PD.H.st = function (key) {
  return PD.H._st[key] || (PD.H._st[key] = { nudged: false, lastNoise: 0, lastPx: 0, lastPxTs: 0 });
};

/** The open protective stop for a position, if any (SL/SL-M on the exit side). */
PD.H.stopFor = function (p) {
  const exitSide = p.qty > 0 ? "SELL" : "BUY";
  for (const o of PD.state.orders || []) {
    if (o.status !== "OPEN") continue;
    if (o.exchange !== p.exchange || o.tradingsymbol !== p.tradingsymbol) continue;
    if (o.side !== exitSide || (o.type !== "SL" && o.type !== "SL-M")) continue;
    if (o.trigger > 0) return o;
  }
  return null;
};

/** R-math: everything in risk units, the frame that keeps a trader calm. */
PD.H.rMath = function (p, ltp) {
  const stop = PD.H.stopFor(p);
  const long = p.qty > 0;
  const riskPts = stop ? Math.abs(p.avgPrice - stop.trigger) : 0;
  const movePts = long ? ltp - p.avgPrice : p.avgPrice - ltp;
  const mfePts = p.extremes
    ? (long ? p.extremes.high - p.avgPrice : p.avgPrice - p.extremes.low)
    : 0;
  const tgt = PD.num(p.target);
  const rewardPts = tgt > 0 ? Math.abs(tgt - p.avgPrice) : 0;
  return {
    stop: stop ? stop.trigger : 0,
    stopOrder: stop,
    riskPts: PD.round2(riskPts),
    movePts: PD.round2(movePts),
    r: riskPts > 0 ? Math.round((movePts / riskPts) * 100) / 100 : null,
    mfeR: riskPts > 0 ? Math.round((mfePts / riskPts) * 100) / 100 : null,
    target: tgt,
    rr: riskPts > 0 && rewardPts > 0 ? Math.round((rewardPts / riskPts) * 10) / 10 : null,
    stopDistPts: stop ? PD.round2(long ? ltp - stop.trigger : stop.trigger - ltp) : null,
  };
};

/* ---------- WHICH INSTRUMENT, AND WHICH WAY (fixed 1.20.0) ----------
 *
 * The thesis was read off the OPTION and its direction taken from the sign of
 * qty. Both were wrong, and together they inverted the feature:
 *
 *   - A thesis is formed on the UNDERLYING. Read on the option, "day type"
 *     measures whether the PREMIUM rotates to its own VWAP (meaningless), and
 *     the mirror factor — designed to confirm an entry from the futures chart —
 *     fires CE-vs-PE and votes against a working CE trade.
 *   - qty > 0 is not "bullish". A long PUT is a bearish position. Long CE and
 *     long PE both resolved to "buy", so a working put read as failing.
 *
 * Predicted symptom, now removed: long a CE that is working, premium pushes its
 * upper band, option chart reads "stretched sell side", thesis asked for "buy"
 * scores WEAKENING/BROKEN exactly when the trade is going right — from the one
 * feature whose entire job is to stop her panicking out of good trades.
 *
 * R-multiples, MFE and the stop all stay on the option, where the money is.
 */

/** The instrument a thesis should be read from: an option's underlying future. */
PD.H.thesisKey = function (p) {
  const key = `${p.exchange}:${p.tradingsymbol}`;
  if (p.segment !== PD.SEGMENTS.OPT) return key;
  try {
    const inst = PD.E.instFor(p.exchange, p.tradingsymbol);
    const name = inst && inst.name;
    const rows = (PD.Inst && PD.Inst.loaded && PD.Inst.loaded[p.exchange]) || null;
    if (!name || !rows) return key;
    const fut = PD.C && PD.C.futureFor ? PD.C.futureFor(rows, name, PD.istDay()) : null;
    if (fut && fut.tradingsymbol) return `${fut.exchange}:${fut.tradingsymbol}`;
  } catch (e) { /* fall through */ }
  return key;   // no future resolvable — read the option rather than nothing
};

/** Direction on the UNDERLYING implied by this position. */
PD.H.thesisSide = function (p) {
  const long = p.qty > 0;
  if (p.segment !== PD.SEGMENTS.OPT) return long ? "buy" : "sell";
  const t = String(p.tradingsymbol || "").toUpperCase();
  const call = /CE$/.test(t) ? true : /PE$/.test(t) ? false : null;
  if (call === null) return long ? "buy" : "sell";
  // long CE / short PE = bullish · long PE / short CE = bearish
  return (call === long) ? "buy" : "sell";
};

/** Thesis = the same multi-factor read as the touch verdict, judged on the
 * UNDERLYING for the direction this position actually wants. */
PD.H.thesis = function (key, p) {
  const k = PD.H.thesisKey(p);
  const v = PD.B.touchVerdict(k, PD.H.thesisSide(p));
  if (!v) return null;
  let label, tone;
  if (v.score >= 1) { label = "INTACT"; tone = "good"; }
  else if (v.score === 0) { label = "WEAKENING"; tone = "warn"; }
  else { label = "BROKEN"; tone = "bad"; }
  return { label, tone, bits: v.bits, score: v.score, on: k.split(":")[1] || k };
};

/** Normal per-minute movement, from the flow engine's minute series. */
PD.H.noiseFloor = function (key) {
  const fs = PD.F && PD.F.s[key];
  if (!fs || !fs.series || fs.series.length < 6) return 0;
  const s = fs.series.slice(-16);
  let sum = 0, n = 0;
  for (let i = 1; i < s.length; i++) { sum += Math.abs(s[i].p - s[i - 1].p); n++; }
  return n ? sum / n : 0;
};

/** CVD slope over the last ~3 minutes, for confirming a move as real. */
PD.H.cvdSlope = function (key) {
  const fs = PD.F && PD.F.s[key];
  if (!fs || !fs.series || fs.series.length < 4) return 0;
  const s = fs.series;
  return s[s.length - 1].cvd - s[Math.max(0, s.length - 4)].cvd;
};

/** One pass over every open position: thesis, R, nudges, noise reads. */
PD.H.sweep = function () {
  const now = Date.now();
  if (now - PD.H._lastSweep < PD.H.SWEEP_MS) return;
  PD.H._lastSweep = now;

  const snap = {};
  for (const p of Object.values(PD.state.positions || {})) {
    if (!p || !p.qty) continue;
    const key = `${p.exchange}:${p.tradingsymbol}`;
    const q = PD.Q.get(key);
    if (!q || !(q.ltp > 0)) continue;
    const hs = PD.H.st(p.key);
    const rm = PD.H.rMath(p, q.ltp);
    const th = PD.H.thesis(key, p);
    const long = p.qty > 0;

    /* --- breakeven nudge: +1R aate hi profit lock karne ka mauka --- */
    if (!hs.nudged && rm.r != null && rm.r >= PD.H.NUDGE_R && rm.stopOrder) {
      const stopBehindEntry = long ? rm.stop < p.avgPrice : rm.stop > p.avgPrice;
      if (stopBehindEntry) {
        hs.nudged = true;
        PD.emit("hold-alert", {
          kind: "breakeven", key, symbol: p.tradingsymbol, r: rm.r,
          msg: `${p.tradingsymbol}: +${rm.r}R chal raha hai — stop ko breakeven (${PD.inr(p.avgPrice)}) pe le aao, trade FREE ho jayega. Positions tab me ek-click button hai.`,
        });
      }
    }

    /* --- noise vs real-move: adverse 1-min move ka imandaar jawab --- */
    if (hs.lastPx > 0 && now - hs.lastPxTs >= 45000 && now - hs.lastPxTs <= 90000) {
      const d = q.ltp - hs.lastPx;
      const adverse = long ? -d : d; // points against the position
      const floor = PD.H.noiseFloor(key);
      if (floor > 0 && adverse > floor * PD.H.NOISE_MULT && now - hs.lastNoise > PD.H.NOISE_GAP) {
        hs.lastNoise = now;
        const slope = PD.H.cvdSlope(key);
        const confirmed = long ? slope < 0 : slope > 0;
        PD.emit("hold-alert", confirmed
          ? {
              kind: "real", key, symbol: p.tradingsymbol,
              msg: `${p.tradingsymbol}: aapke khilaf ASLI move — CVD bhi ${long ? "gir raha" : "badh raha"} hai (${long ? "sellers" : "buyers"} active). Stop ka plan yaad rakho${rm.stopDistPts != null ? ` — stop ${rm.stopDistPts} pts door hai` : ""}.`,
            }
          : {
              kind: "noise", key, symbol: p.tradingsymbol,
              msg: `${p.tradingsymbol}: pullback aaya par CVD flat hai — ye bina conviction ka move lag raha hai (noise). Shaant raho, plan wahi hai${rm.stopDistPts != null ? `; stop abhi ${rm.stopDistPts} pts door` : ""}.`,
            });
      }
    }
    if (now - hs.lastPxTs >= 45000) { hs.lastPx = q.ltp; hs.lastPxTs = now; }

    snap[p.tradingsymbol] = {
      side: long ? "long" : "short",
      qty: p.qty,
      avg: p.avgPrice,
      stop: rm.stop,
      target: rm.target,
      r: rm.r,
      mfeR: rm.mfeR,
      rr: rm.rr,
      stopDistPts: rm.stopDistPts,
      minutes: p.openedAt ? Math.max(0, Math.round((now - p.openedAt) / 60000)) : null,
      thesis: th,
      at: now,
    };
  }

  // Flat positions drop out automatically; only the engine tab writes.
  if (!PD.readonly) {
    const before = JSON.stringify(PD.state.holdSnap || {});
    if (JSON.stringify(snap) !== before) {
      PD.state.holdSnap = snap;
      PD.save();
    }
  }
  PD.emit("hold", snap);
};

/** One-click: move the protective stop to breakeven (entry price). */
PD.H.stopToBreakeven = function (posKey) {
  const p = PD.state.positions[posKey];
  if (!p || !p.qty) return { ok: false, error: "position nahi mili" };
  const stop = PD.H.stopFor(p);
  if (!stop) return { ok: false, error: "koi stop order nahi hai — pehle SL lagao" };
  const okd = PD.E.modify(stop.id, { trigger: PD.round2(p.avgPrice) });
  if (!okd) return { ok: false, error: "stop modify nahi hua (order open nahi?)" };
  PD.emit("notice", `${p.tradingsymbol}: stop breakeven (${PD.inr(p.avgPrice)}) pe aa gaya — ab ye trade free hai`);
  return { ok: true };
};

/* Assess on every quote batch, at the sweep's own pace. */
PD.on("quotes", () => {
  try { PD.H.sweep(); } catch (e) { /* hold assist must never break pricing */ }
});
