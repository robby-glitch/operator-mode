/* PaperDesk — VWAP band engine for the Band Rotation setup.
 *
 * The idea: buy when price sits between −2σ and −3σ below VWAP, sell between
 * +2σ and +3σ above, confirm with open interest.
 *
 * VWAP itself comes free and exact: every Kite quote packet carries the
 * exchange's own average traded price (ATP) — the true session VWAP.
 *
 * σ has to be accumulated: per tick, weight the squared deviation of LTP from
 * VWAP by the traded volume since the previous tick (day volume is cumulative,
 * so the delta is robust even across missed ticks):
 *
 *   W += Δvol;  S += Δvol · (ltp − vwap)²;  σ = √(S / W)
 *
 * HONEST LIMIT: accumulation starts when the page loads, not at 9:15. Join
 * mid-session and σ describes the market since you joined, which usually runs
 * tighter than the full session — bands read "warming up" until there's enough
 * data, and early readings lean conservative (a −2σ print may really be −1.7σ
 * on the chart's session-long bands). It converges as the day goes on.
 */

PD.B = {
  s: {},                 // key -> accumulator state
  MIN_TICKS: 80,         // ready when this many volume-bearing ticks…
  MIN_MS: 5 * 60000,     // …or this much elapsed time (with some ticks)
  ALERT_GAP: 5 * 60000,  // min gap between alerts per instrument
};

PD.B.st = function (k) {
  return (
    PD.B.s[k] ||
    (PD.B.s[k] = {
      prevVol: null, W: 0, S: 0, ticks: 0, t0: Date.now(),
      zone: "na", lastAlert: 0, oi: [],
    })
  );
};

PD.B.onTicks = function (changed) {
  for (const [k, q] of Object.entries(changed || {})) PD.B.tick(k, q);
};

PD.B.tick = function (k, q) {
  // Option-chain strikes stream through the same feed but must not run the
  // band engine — 40 instruments' worth of zone alerts is noise, not signal.
  if (PD.C && PD.C.quiet && PD.C.quiet.has(k) && !PD.isWatched(k)) return;
  const s = PD.B.st(k);

  /* New session -> new accumulator (fixed 1.20.0, same class as flow.js).
   * Only reachable with sigmaSource="own" or in a replay, since live sigma now
   * comes from the chart — but a tab left open over a weekend would otherwise
   * carry Friday's W/S and Friday's coil history into Monday. The volume test
   * also unpins dvol, which would sit at 0 until the new day's cumulative
   * volume passed the whole previous day. */
  const today = PD.istDay();
  if ((s.day && s.day !== today) ||
      (q.vol > 0 && s.prevVol > 0 && q.vol < s.prevVol * 0.5)) {
    s.prevVol = null; s.W = 0; s.S = 0; s.ticks = 0; s.t0 = Date.now();
    s.zone = "na"; s.oi = []; s.zHist = []; s.bwHist = [];
    s.lastCoil = 0; s.lastBlast = null;
  }
  s.day = today;

  if (q.oi > 0) {
    const last = s.oi[s.oi.length - 1];
    if (!last || last.v !== q.oi) s.oi.push({ ts: Date.now(), v: q.oi, p: q.ltp });
    while (s.oi.length && Date.now() - s.oi[0].ts > 25 * 60000) s.oi.shift();
    PD.B.checkOiSpike(k, q);
    PD.B.snapshotOi(k, q);
  }

  if (!(q.atp > 0) || !(q.vol > 0)) return;
  const dvol = s.prevVol == null ? 0 : Math.max(0, q.vol - s.prevVol);
  s.prevVol = q.vol;
  if (dvol > 0) {
    s.W += dvol;
    s.S += dvol * Math.pow(q.ltp - q.atp, 2);
    s.ticks++;
  }

  const r = PD.B.read(k, q);
  if (!r.ready) return;
  PD.B.snapshotBand(k, r);
  PD.B.trackCoil(k, s, r, q);
  PD.B.noteCross(s, q);
  PD.B.resolveTouches(k, s, r.z);
  const zone = r.z <= -2 ? "buy" : r.z >= 2 ? "sell" : "neutral";
  if (zone !== s.zone) {
    s.zone = zone;
    if ((zone === "buy" || zone === "sell") && Date.now() - s.lastAlert > PD.B.ALERT_GAP) {
      s.lastAlert = Date.now();
      // The alert still FIRES for every touch — seeing a 3.5σ stretch is
      // information she wants on the chart and in the reads feed. What changed
      // in 1.18.0 is that it carries its depth and gate verdict, so a refusal
      // looks different from a setup instead of identical to it.
      const gate = PD.B.pocketGate(k, zone, r.z, { setup: "rotation" });
      PD.emit("zone-alert", { key: k, zone, z: r.z, depth: gate.depth, gate });
      PD.B.recordEvent(k, q, zone, r.z, gate);
      PD.B.noteTouch(k, s, r.z);
    }
  }

  // A touch that DEEPENS out of the pocket into 3σ+ is its own event: the fade
  // she may already be in is now a broken band, not a stretched one. Fire once
  // per direction per alert-gap so it can't chatter.
  if (zone !== "neutral" && Math.abs(r.z) >= 3) {
    const dir = r.z > 0 ? 1 : -1;
    if (s.lastDeep !== dir || Date.now() - (s.lastDeepAt || 0) > PD.B.ALERT_GAP) {
      s.lastDeep = dir;
      s.lastDeepAt = Date.now();
      PD.emit("depth-alert", { key: k, zone, z: r.z, dir });
    }
  } else if (Math.abs(r.z) < 2) {
    s.lastDeep = 0;
  }
};

/* ---------- coil & blast: the squeeze day ----------
 *
 * Field pattern (user-verified on 15/06 NIFTY FUT): price grinds inside ±1σ
 * for hours — the bands COIL — and then rips through ±2σ as σ itself starts
 * expanding. On such a day a band-fade is the worst trade and the breakout is
 * the best one. So we track two things per instrument, one sample a minute:
 *
 *   zHist — where price sat relative to the bands (coil detection)
 *   bwHist — σ itself (expansion detection)
 *
 * COIL: ≥45 min of history in the last hour with ~80% of samples inside
 * ±1.25σ. BLAST: |z| ≥ 2 shortly after a coil, WITH σ at least 10% wider
 * than ~15 minutes ago — a zone touch without expansion is just a rotation
 * touch, not a blast. Fires "blast-alert" and pins a marker to the candle. */

PD.B.COIL_WINDOW = 60 * 60000;    // look-back for the coil read
PD.B.COIL_MIN_SPAN = 45;          // minutes of history before "coiled" means anything
PD.B.COIL_FRAC = 0.8;             // fraction of samples that must sit inside…
PD.B.COIL_Z = 1.25;               // …this |z|
PD.B.COIL_RECENT = 10 * 60000;    // blast must follow a coil within this window
PD.B.BLAST_Z = 2;                 // breakout threshold
PD.B.BLAST_EXPAND = 1.1;          // σ now vs σ ~15 min ago
PD.B.BLAST_GAP = 30 * 60000;      // one blast alert per direction per this gap

PD.B.trackCoil = function (k, s, r, q) {
  const now = Date.now();
  if (!s.zHist) { s.zHist = []; s.bwHist = []; }
  const last = s.zHist[s.zHist.length - 1];
  if (!last || now - last.ts >= 60000) {
    s.zHist.push({ ts: now, z: r.z });
    s.bwHist.push({ ts: now, sig: r.sigma });
    while (s.zHist.length && now - s.zHist[0].ts > 2 * 3600000) s.zHist.shift();
    while (s.bwHist.length && now - s.bwHist[0].ts > 2 * 3600000) s.bwHist.shift();
    const read = PD.B.coilRead(k);
    if (read && read.coiled) s.lastCoil = now;
  }
  PD.B.checkBlast(k, s, r, q);
};

/** Is this instrument coiled — price living inside ±1.25σ for a long time? */
PD.B.coilRead = function (k) {
  const s = PD.B.s[k];
  if (!s || !s.zHist || s.zHist.length < 2) return null;
  const now = Date.now();
  const win = s.zHist.filter((e) => now - e.ts <= PD.B.COIL_WINDOW);
  if (win.length < 30) return null;
  const span = (now - win[0].ts) / 60000;
  if (span < PD.B.COIL_MIN_SPAN) return null;
  const inside = win.filter((e) => Math.abs(e.z) < PD.B.COIL_Z).length;
  const frac = inside / win.length;
  return { coiled: frac >= PD.B.COIL_FRAC, frac: Math.round(frac * 100) / 100, spanMin: Math.round(span) };
};

PD.B.checkBlast = function (k, s, r, q) {
  if (Math.abs(r.z) < PD.B.BLAST_Z) return;
  const now = Date.now();
  if (!s.lastCoil || now - s.lastCoil > PD.B.COIL_RECENT) return;    // no coil → just a touch
  let past = null;
  for (const b of s.bwHist || []) {
    if (now - b.ts >= 12 * 60000) past = b;
    else break;
  }
  if (!past || !(past.sig > 0) || r.sigma < past.sig * PD.B.BLAST_EXPAND) return; // σ not expanding
  const dir = r.z > 0 ? 1 : -1;
  if (s.lastBlast && s.lastBlast.dir === dir && now - s.lastBlast.ts < PD.B.BLAST_GAP) return;
  s.lastBlast = { ts: now, dir };
  const ev = { key: k, dir, z: Math.round(r.z * 100) / 100, sigma: r.sigma };
  PD.emit("blast-alert", ev);
  if (!PD.readonly) {
    const cut = PD.sessionCut();
    PD.state.zoneEvents = (PD.state.zoneEvents || [])
      .filter((e) => e.ts >= cut)
      .concat([{ symbol: k.split(":")[1] || k, ts: now, price: q.ltp, zone: "blast", dir, z: ev.z }])
      .slice(-PD.B.MAX_EVENTS);
    PD.save();
  }
};

/* Zone touches become chart markers: the bridge ships them into the chart
 * frame, where they're pinned to the exact candle and price of the touch. */
PD.B.MAX_EVENTS = 300;                 // a full session of touches, with room
/* Markers are kept for the WHOLE session day (see PD.sessionCut) so the
 * end-of-day chart screenshot carries every touch + verdict of the day. */

/* ---------- touch verdict: the storyboard under each zone marker ----------
 *
 * At the MOMENT price touches a zone, read everything the tool knows — OI
 * writing trend (chain), CVD slope (tape), day-type — and stamp a Hinglish
 * verdict onto the marker. The chart then tells the story at the exact candle
 * where it happened, the way a mentor would annotate your chart. */

PD.B.touchVerdict = function (k, zone) {
  const bits = [];
  let score = 0, checks = 0;
  try {
    // 1. Option writers ka rukh (Trending OI, chain load ho to)
    const tr = PD.C && PD.C.trendOi ? PD.C.trendOi() : null;
    if (tr && tr.label !== "neutral") {
      checks++;
      const favor = zone === "buy" ? tr.label === "bullish" : tr.label === "bearish";
      score += favor ? 1 : -1;
      bits.push(`OI: ${tr.label === "bullish" ? "puts likh rahe" : "calls likh rahe"} ${favor ? "\u2713" : "\u2717"}`);
    }
  } catch (e) { /* ignore */ }
  try {
    // 2. Tape ka rukh: pichhle ~10 min ka CVD slope
    const fs = PD.F && PD.F.s[k];
    if (fs && fs.series && fs.series.length >= 3) {
      const s = fs.series;
      const last = s[s.length - 1].cvd;
      const base = s[Math.max(0, s.length - 11)].cvd;
      const d = last - base;
      if (d !== 0) {
        checks++;
        const favor = zone === "buy" ? d > 0 : d < 0;
        score += favor ? 1 : -1;
        bits.push(`CVD: ${d > 0 ? "buyers aa rahe" : "sellers haavi"} ${favor ? "\u2713" : "\u2717"}`);
      }
    }
  } catch (e) { /* ignore */ }
  try {
    /* 2b. MIRROR SIDE (options only) — the user's own two-screen habit:
     * buying the CE at the lower band means the PE should be getting SOLD
     * from its upper band. If the twin strike streams (watchlisted or in
     * the chain), read its bands and confirm the mirror image. */
    const sym = k.split(":").slice(1).join(":");
    const m = sym.match(/^(.*)(CE|PE)$/);
    if (m) {
      const mk = k.slice(0, k.length - 2) + (m[2] === "CE" ? "PE" : "CE");
      const mq = PD.Q.cache && PD.Q.cache[mk];
      if (mq) {
        const mr = PD.B.read(mk, mq);
        // buy zone here → mirror should be stretched HIGH; sell zone → LOW.
        if (mr.ready && Math.abs(mr.z) >= 1.5) {
          checks++;
          const favor = zone === "buy" ? mr.z >= 1.5 : mr.z <= -1.5;
          score += favor ? 1 : -1;
          bits.push(`mirror ${m[2] === "CE" ? "PE" : "CE"}: ${mr.z >= 0 ? "+" : ""}${mr.z.toFixed(1)}σ ${favor ? "✓" : "✗"}`);
        }
      }
    }
  } catch (e) { /* ignore */ }
  try {
    // 3. Din ka mizaaj
    const day = PD.B.dayType(k);
    if (day && day.label === "trending") {
      checks++;
      score -= 1;
      bits.push("din trending hai \u2717");
    } else if (day && day.label === "rotation-friendly") {
      checks++;
      score += 1;
      bits.push("din rotation-friendly \u2713");
    }
  } catch (e) { /* ignore */ }

  if (!checks) return null; // kuch padhne ko hi nahi — koi verdict nahi
  let label, tone;
  if (score >= 2) { label = "SETUP STRONG — plan ke mutabik"; tone = "good"; }
  else if (score >= 1) { label = "theek hai — confirm karke jao"; tone = "good"; }
  else if (score === 0) { label = "mixed — signals aapas me lad rahe"; tone = "warn"; }
  else { label = "KHATRA — band toot sakta hai, skip ya chhota size"; tone = "bad"; }
  return { label, tone, bits: bits.slice(0, 2), score };
};

PD.B.recordEvent = function (k, q, zone, z, gate) {
  if (PD.readonly) return; // only the engine tab writes state
  const g = gate || PD.B.pocketGate(k, zone, z, { setup: "rotation" });
  const ev = {
    symbol: (k.split(":")[1] || k),
    ts: Date.now(),
    price: q.ltp,
    zone,
    z: Math.round(z * 100) / 100,
    verdict: PD.B.touchVerdict(k, zone),
    // 1.18.0: the marker carries whether the pocket gate would have allowed
    // this touch, so the end-of-day screenshot shows refusals as refusals.
    depth: g.depth,
    gateOk: g.ok,
    gateWhy: g.ok ? "" : g.refusals[0].msg,
  };
  const cut = PD.sessionCut();
  PD.state.zoneEvents = (PD.state.zoneEvents || [])
    .filter((e) => e.ts >= cut)
    .concat([ev])
    .slice(-PD.B.MAX_EVENTS);
  PD.save();
};

/* ---------- THE POCKET GATE ----------
 *
 * ONE function answers "should this fade be taken at all". The auto-pilot, the
 * order pad, the market-reads feed and the chart storyboard all call it, so a
 * refusal can never mean two different things in two places.
 *
 * Backed by the five-year placebo-corrected backtest, whose finding was that
 * the edge is concentrated in what you DON'T take:
 *
 *   depth  > pocketMax   the band is breaking, not holding — deep fades lost
 *   time   > pocketCutoff late-session fades lost
 *   dte    < pocketMinDte expiry-day fades lost worst of all
 *
 * The surviving rule is the frozen pocket: 2.0–2.4σ, before 13:15, DTE >= 2.
 *
 * HONESTY (HANDOVER §14.6): when DTE cannot be resolved — instrument dumps
 * still loading — we return dte:null and say "DTE pata nahi" rather than
 * assuming it's safe. Unknown is reported as a warning, not silently passed.
 */

PD.B.depthOf = function (z, st) {
  const s = st || (PD.state && PD.state.settings) || PD.DEFAULT_SETTINGS;
  const a = Math.abs(PD.num(z));
  const lo = PD.num(s.pocketMin, 2.0);
  const hi = PD.num(s.pocketMax, 2.4);
  if (a < lo) return "shallow";
  if (a <= hi) return "pocket";
  if (a < 3) return "stretched";
  return "extreme";
};

/**
 * @param {string} k        instrument key
 * @param {string} zone     "buy" | "sell"
 * @param {number} z        current z-score
 * @param {object} [opts]   {setup:"rotation"|"blast", idx:"NIFTY"}
 * @returns {{ok:boolean, depth:string, dte:(number|null), mins:number,
 *            refusals:Array, warnings:Array, label:string, tone:string}}
 */
PD.B.pocketGate = function (k, zone, z, opts) {
  const o = opts || {};
  const s = (PD.state && PD.state.settings) || PD.DEFAULT_SETTINGS;
  const depth = PD.B.depthOf(z, s);
  const mins = PD.istMinutes();
  const refusals = [];
  const warnings = [];

  // Resolve DTE from the index if we can name one, else from the contract.
  let dte = null;
  const idx = o.idx || (PD.A && PD.A.indexOfKey ? PD.A.indexOfKey(k) : null);
  if (idx) dte = PD.dteForIndex(idx);
  if (dte == null) {
    const parts = String(k).split(":");
    if (parts.length === 2) dte = PD.dteFor(parts[0], parts[1]);
  }

  const isBlast = o.setup === "blast";
  const gateOn = s.pocketGate !== false;
  const cutoff = PD.minutesOf(isBlast ? s.blastCutoff : s.pocketCutoff, isBlast ? 885 : 795);

  if (gateOn && !isBlast) {
    // 1. DEPTH — a fade deeper than the pocket is a band that is breaking.
    if (depth === "extreme") {
      refusals.push({
        code: "depth-extreme",
        msg: `${Math.abs(z).toFixed(1)}σ — 3σ se gehra. Band hold nahi kar raha, toot raha hai. Ye fade nahi hai.`,
      });
    } else if (depth === "stretched") {
      refusals.push({
        code: "depth-stretched",
        msg: `${Math.abs(z).toFixed(1)}σ — pocket (${PD.num(s.pocketMin, 2).toFixed(1)}–${PD.num(s.pocketMax, 2.4).toFixed(1)}σ) se bahar. Backtest me itni gehri fade ne paisa khoya.`,
      });
    } else if (depth === "shallow") {
      refusals.push({
        code: "depth-shallow",
        msg: `sirf ${Math.abs(z).toFixed(1)}σ — abhi pocket tak aaya hi nahi.`,
      });
    }

    // 2. TIME — late-session fades lost.
    if (mins >= cutoff) {
      refusals.push({
        code: "late",
        msg: `${PD.istClock()} — ${isBlast ? s.blastCutoff : s.pocketCutoff} ke baad fade nahi. Din ka rotation khatam.`,
      });
    }

    // 3. DTE — expiry-day fades were the worst bucket in five years of data.
    const minDte = PD.num(s.pocketMinDte, 2);
    if (dte == null) {
      warnings.push({
        code: "dte-unknown",
        msg: "DTE pata nahi (instrument list abhi load ho rahi hai) — expiry check nahi kar paya.",
      });
    } else if (dte < minDte) {
      refusals.push({
        code: "dte",
        msg: dte <= 0
          ? "AAJ EXPIRY hai — expiry-day fade backtest ka sabse bura bucket tha. Skip."
          : `DTE ${dte} — expiry ke ${dte} din pehle fade nahi (chahiye ${minDte}+).`,
      });
    }
  }

  const okNow = refusals.length === 0;
  return {
    ok: okNow,
    gateOn,
    depth,
    dte,
    mins,
    cutoff,
    refusals,
    warnings,
    label: okNow
      ? (isBlast ? "BLAST — ride" : "POCKET — plan ke andar")
      : refusals[0].msg,
    tone: okNow ? "good" : "bad",
  };
};

/**
 * Publish VWAP + the POCKET BOUNDS for the chart overlay (new in 1.18.0).
 *
 * Until now the chart drew markers AFTER a touch happened. Nothing showed her
 * where the tradeable zone actually IS, so "2.0-2.4 sigma" lived only as a
 * number in a settings screen. Shipping the bounds lets chart-draw shade the
 * pocket as a band and hatch the 3-sigma+ region as refused territory, which is
 * how the rule gets learned by eye instead of by arithmetic.
 *
 * Throttled to one write every 5s, same as snapshotOi — this rides the tick
 * path and must not turn every tick into a storage write.
 */
PD.B.snapshotBand = function (k, r) {
  if (PD.readonly) return;
  const s = PD.B.st(k);
  if (Date.now() - (s.lastBandSnap || 0) < 5000) return;
  s.lastBandSnap = Date.now();
  if (!r || !r.ready || !(r.sigma > 0)) return;
  const set = (PD.state && PD.state.settings) || PD.DEFAULT_SETTINGS;
  const gate = PD.B.pocketGate(k, r.z <= 0 ? "buy" : "sell", r.z, { setup: "rotation" });
  PD.state.bandSnap = PD.state.bandSnap || {};
  PD.state.bandSnap[k.split(":")[1] || k] = {
    vwap: r.vwap,
    sigma: r.sigma,
    z: Math.round(r.z * 100) / 100,
    lo: PD.num(set.pocketMin, 2),
    hi: PD.num(set.pocketMax, 2.4),
    depth: gate.depth,
    gateOk: gate.ok,
    why: gate.ok ? "" : gate.refusals[0].msg,
    dte: gate.dte,
    at: Date.now(),
  };
  PD.save();
};

/* ---------- WHERE SIGMA COMES FROM (rewritten 1.19.0) ----------
 *
 * It comes from HER CHART. Not from here.
 *
 * Until 1.18.x this file accumulated its own volume-weighted deviation from ATP
 * starting at PAGE LOAD — so opening the tab at 11:00 produced a sigma
 * describing only 11:00 onward, typically much tighter than the study she was
 * actually looking at, which is anchored at 09:15. Both were called "sigma".
 * The panel showed one; the chart drew the other; nothing displayed the
 * disagreement. Her instruction: read the chart, no own accumulator.
 *
 * THE REFUSAL RULE (her explicit choice): if the chart cannot supply it, there
 * is NO VERDICT. Not a fallback, not a guess. PD.B.read returns ready:false
 * with a reason the UI shows. A silent switch between two sigmas is worse than
 * a visible gap.
 *
 * Two things must both be true for a reading:
 *   1. a fresh study snapshot for this symbol (chart frame alive)
 *   2. confirmed band MULTIPLIERS — a ladder of prices cannot tell you whether
 *      the innermost line is 0.5σ or 1σ, and that factor of two moves the
 *      pocket to the wrong place. The user confirms it once.
 *
 * The old accumulator still runs (tick() keeps feeding it) and is reachable via
 * settings.sigmaSource = "own", purely so a comparison run is possible. It is
 * never the silent fallback.
 */

PD.B.studyFor = function (k) {
  const sym = k.split(":")[1] || k;
  const snap = (PD.state.studySnap || {})[sym];
  if (!snap) return null;
  const maxAge = PD.num((PD.state.settings || {}).sigmaMaxAgeMs, 90000);
  // Wall clock on both sides: this measures whether the CHART FRAME is alive,
  // which is a real-time question even during replay (§10.3 — which clock,
  // which world). The snapshot is stamped by chart-draw with wall time.
  const wall = (PD.R && PD.R._origNow) ? PD.R._origNow() : Date.now();
  if (Math.abs(wall - PD.num(snap.at)) > maxAge) return null;

  /* PROVENANCE (1.20.0). Age answers "is the chart frame alive?" — it does NOT
   * answer "is the chart showing the day we are asking about?". A FRESH
   * snapshot of the WRONG DAY is the more dangerous failure, because nothing
   * looks stale. Two ways the chart ends up on another day:
   *   1. a replay is running (the chart still shows today), and
   *   2. "Chart se" import auto-frames the chart onto a PAST session.
   * The snapshot carries barDt — the newest valued bar's timestamp — so the day
   * it describes is knowable. Refuse when it disagrees with the day we mean. */
  const barDt = PD.num(snap.barDt);
  if (barDt > 0) {
    const want = PD.R && PD.R.active && PD.R.rec && PD.R.rec.day
      ? PD.R.rec.day
      : PD.istDay(wall);
    if (PD.istDay(barDt) !== want) return null;
  }
  return snap;
};

/** Multipliers for this symbol, or null if the user hasn't confirmed them. */
PD.B.multipliersFor = function (k) {
  const st = PD.state.settings || {};
  const sym = k.split(":")[1] || k;
  const bySym = (st.bandMultipliersBySymbol || {})[sym];
  const m = Array.isArray(bySym) && bySym.length ? bySym
    : (Array.isArray(st.bandMultipliers) && st.bandMultipliers.length ? st.bandMultipliers : null);
  if (!m) return null;
  return m.map((x) => PD.num(x)).filter((x) => x > 0).sort((a, b) => a - b);
};

/**
 * Sigma from the chart's own band ladder.
 * Averages sigma across every band we can pair with a multiplier, which is more
 * robust than trusting one line: |dev_i| / multiplier_i should be the same
 * number for every i, and if it isn't, the multipliers are wrong and we say so.
 */
PD.B.sigmaFromStudy = function (k, snap, mult) {
  const b = snap && snap.bands;
  if (!b || !b.bands || !b.bands.length) return { ok: false, reason: "chart pe VWAP study nahi mili" };

  /* SELF-CHECK 1 — IS THE MIDLINE ACTUALLY THE MIDLINE?
   *
   * The midline is picked by a heuristic (a VWAP-ish field with no upper/lower
   * qualifier), and a heuristic can pick the wrong field. If it does, every
   * number downstream is wrong but still looks plausible — the exact failure
   * this project exists to avoid.
   *
   * There is a free test. A VWAP band study is SYMMETRIC: for every band at
   * +d there is one at −d. If the chosen midline is wrong by e, every upper
   * deviation shifts by −e and every lower by +e, and the pairing breaks. So:
   * pair the bands by magnitude and require the two sides to match. A wrong
   * midline cannot survive this, which turns "does the z look right to you"
   * into something the machine decides.
   */
  const ups = b.bands.filter((x) => x.dev > 0).map((x) => x.dev).sort((a, c) => a - c);
  const dns = b.bands.filter((x) => x.dev < 0).map((x) => -x.dev).sort((a, c) => a - c);

  if (ups.length && dns.length) {
    const n = Math.min(ups.length, dns.length);
    const scale = Math.max(ups[n - 1], dns[n - 1]) || 1;
    let worst = 0;
    for (let i = 0; i < n; i++) worst = Math.max(worst, Math.abs(ups[i] - dns[i]) / scale);
    if (worst > 0.05) {
      // Recoverable: the offset that would make it symmetric IS the error, so
      // name it rather than just failing.
      const shift = (ups[0] - dns[0]) / 2;
      return {
        ok: false,
        reason: `midline galat lag rahi hai — upar/neeche ke bands ${(worst * 100).toFixed(0)}% mismatch hain ` +
          `(VWAP ~${PD.round2(shift)} point off). Probe report bhejo, main sahi field pin kar dunga.`,
      };
    }
  }

  // One side of the ladder, innermost first.
  const levels = [];
  const seen = new Set();
  for (const band of b.bands) {
    const a = Math.abs(band.dev);
    const key = a.toFixed(2);
    if (seen.has(key)) continue;
    seen.add(key);
    levels.push(a);
  }
  levels.sort((x, y) => x - y);
  const n = Math.min(levels.length, mult.length);
  if (!n) return { ok: false, reason: "band ladder padha nahi ja saka" };

  /* SELF-CHECK 2 — DO THE MULTIPLIERS FIT THE LADDER?
   * |dev_i| / multiplier_i must be the same number for every i. If it isn't,
   * the multipliers are wrong — refuse rather than average a wrong answer into
   * something that looks fine. */
  const est = [];
  for (let i = 0; i < n; i++) est.push(levels[i] / mult[i]);
  const sigma = est.reduce((a, x) => a + x, 0) / est.length;
  if (!(sigma > 0)) return { ok: false, reason: "sigma zero aaya" };

  const spread = (Math.max(...est) - Math.min(...est)) / sigma;
  if (spread > 0.12) {
    // The ratio of the ladder to its innermost band tells her the right answer
    // outright, so say it instead of only reporting failure.
    const ratio = levels.slice(0, n).map((x) => (x / levels[0]).toFixed(1)).join(" : ");
    const guess = levels.slice(0, n).map((x, i) => (x / levels[0]) * (ratio.startsWith("1.0 : 3.0") ? 0.5 : 1));
    return {
      ok: false,
      reason: `multipliers ladder se match nahi kar rahe. Aapka ladder ${ratio} hai — ` +
        `iska matlab ${guess.map((g) => g.toFixed(1)).join(", ")} hona chahiye.`,
    };
  }

  // Per-band agreement, for display: "your line at X = Nσ".
  const check = [];
  for (let i = 0; i < n; i++) {
    check.push({ offset: PD.round2(levels[i]), mult: mult[i], sigma: PD.round2(est[i]) });
  }
  return { ok: true, sigma, levels: n, check, symmetric: !!(ups.length && dns.length) };
};

/** Current band reading for an instrument. */
PD.B.read = function (k, q) {
  q = q || PD.Q.get(k);
  const st = (PD.state.settings || {});
  let src = st.sigmaSource === "own" ? "own" : "chart";

  /* REPLAY (1.20.0). The refusal rule — "no chart, no verdict" — was written
   * for LIVE, where a second sigma would compete with the one she is looking
   * at. In a replay there is nothing to compete with: the chart is showing
   * today, the replay is another day entirely, so the chart cannot answer the
   * question at all. Refusing outright would silently kill the replay verdict,
   * the coil/blast read and the auto-pilot BACKTEST — the reason replay exists.
   *
   * So during a replay we use the accumulator, which is honest there: it is
   * built from the replayed ticks themselves, anchored at the replayed open.
   * It is labelled `own-replay` everywhere it surfaces, so it can never be
   * mistaken for her chart's ladder. Set settings.replaySigma = "refuse" to
   * have the replay go quiet instead. */
  let replaySub = false;
  if (src === "chart" && PD.R && PD.R.active) {
    if (st.replaySigma === "refuse") {
      return { ready: false, reason: "replay-chart", source: "chart",
        detail: "Replay chal raha hai — chart aaj ka din dikha raha hai, replay kisi aur din ka. Us din ka sigma chart de hi nahi sakta." };
    }
    src = "own";
    replaySub = true;
  }

  let vwap = null, sigma = null, ltp = q ? q.ltp : 0;

  if (src === "chart") {
    const snap = PD.B.studyFor(k);
    if (!snap) {
      return { ready: false, reason: "chart-quiet", source: "chart",
        detail: "Chart se numbers nahi aa rahe — chart tab khula rakho. Apna sigma nahi banate, isliye abhi koi verdict nahi." };
    }
    if (!snap.hasStudy || !snap.bands) {
      return { ready: false, reason: "no-study", source: "chart",
        detail: "Is chart pe VWAP band study nahi lagi — laga do, tab verdict milega." };
    }
    const mult = PD.B.multipliersFor(k);
    if (!mult) {
      return { ready: false, reason: "multipliers", source: "chart",
        detail: "Aapki study ke band multipliers confirm nahi hue (0.5/1.5/2.5 ya 1/2/3?). Funds me set karo — bina iske pocket galat jagah bane ga." };
    }
    const sg = PD.B.sigmaFromStudy(k, snap, mult);
    if (!sg.ok) return { ready: false, reason: "study-unreadable", source: "chart", detail: sg.reason };
    vwap = snap.bands.mid;
    sigma = sg.sigma;
    // The chart's own last price is more consistent with its bands than a tick
    // that arrived between bars; fall back to the tick when absent.
    if (!(ltp > 0)) ltp = PD.num(snap.close);
  } else {
    // Legacy accumulator — comparison runs only, never a silent fallback.
    const s = PD.B.st(k);
    if (!q || !(q.atp > 0)) return { ready: false, reason: "no VWAP yet", source: replaySub ? "own-replay" : "own" };
    sigma = s.W > 0 ? Math.sqrt(s.S / s.W) : 0;
    const timeOk = s.ticks >= PD.B.MIN_TICKS || (s.ticks >= 20 && Date.now() - s.t0 >= PD.B.MIN_MS);
    if (!(sigma > 0) || !timeOk) {
      return { ready: false, reason: "warming up", vwap: q.atp, ticks: s.ticks, source: replaySub ? "own-replay" : "own" };
    }
    vwap = q.atp;
  }

  if (!(sigma > 0) || !(ltp > 0)) {
    return { ready: false, reason: "no-price", source: replaySub ? "own-replay" : src,
      detail: "Price nahi mil raha — instrument stream me hai?" };
  }

  const z = (ltp - vwap) / sigma;
  return {
    ready: true,
    source: replaySub ? "own-replay" : src,
    vwap,
    sigma,
    z,
    zone:
      z <= -3 ? "buy-extreme" : z <= -2 ? "buy"
      : z >= 3 ? "sell-extreme" : z >= 2 ? "sell"
      : "neutral",
  };
};

/** OI now + change over a window (default 15 min). */
PD.B.oiChange = function (k, windowMs) {
  const s = PD.B.s[k];
  if (!s || !s.oi.length) return null;
  const now = s.oi[s.oi.length - 1];
  const target = Date.now() - (windowMs || 15 * 60000);
  let base = s.oi[0];
  for (const o of s.oi) {
    if (o.ts <= target) base = o;
    else break;
  }
  const spanMin = Math.max(1, Math.round((now.ts - base.ts) / 60000));
  return {
    oi: now.v,
    delta: now.v - base.v,
    pct: base.v > 0 ? ((now.v - base.v) / base.v) * 100 : 0,
    spanMin,
  };
};

/* ---------- OI interpretation: the four-quadrant read ---------- */

/**
 * Price direction × OI direction over the window → the classic regime labels.
 * price↑ OI↑ long buildup · price↓ OI↑ short buildup ·
 * price↓ OI↓ long unwinding · price↑ OI↓ short covering
 */
PD.B.regime = function (k, windowMs) {
  const s = PD.B.s[k];
  if (!s || s.oi.length < 2) return null;
  const now = s.oi[s.oi.length - 1];
  const target = Date.now() - (windowMs || 15 * 60000);
  let base = s.oi[0];
  for (const o of s.oi) {
    if (o.ts <= target) base = o;
    else break;
  }
  if (base === now || !(base.v > 0) || !(base.p > 0)) return null;
  const oiPct = ((now.v - base.v) / base.v) * 100;
  const prPct = ((now.p - base.p) / base.p) * 100;
  const dO = oiPct > 0.25 ? 1 : oiPct < -0.25 ? -1 : 0;
  const dP = prPct > 0.05 ? 1 : prPct < -0.05 ? -1 : 0;
  let label = "steady", tone = "flat";
  if (dO === 1 && dP === 1) { label = "long buildup"; tone = "up"; }
  else if (dO === 1 && dP === -1) { label = "short buildup"; tone = "down"; }
  else if (dO === -1 && dP === -1) { label = "long unwinding"; tone = "down"; }
  else if (dO === -1 && dP === 1) { label = "short covering"; tone = "up"; }
  return {
    label, tone,
    oiPct: Math.round(oiPct * 100) / 100,
    prPct: Math.round(prPct * 100) / 100,
    spanMin: Math.max(1, Math.round((now.ts - base.ts) / 60000)),
  };
};

/* ---------- OI spikes: pinned to the candle where they happened ---------- */

PD.B.OI_SPIKE_WINDOW = 10 * 60000;
PD.B.OI_SPIKE_GAP = 10 * 60000;

PD.B.checkOiSpike = function (k, q) {
  const s = PD.B.st(k);
  if (s.oi.length < 2) return;
  const now = s.oi[s.oi.length - 1];
  const target = Date.now() - PD.B.OI_SPIKE_WINDOW;
  let base = s.oi[0];
  for (const o of s.oi) {
    if (o.ts <= target) base = o;
    else break;
  }
  // Need a few minutes of history before a spike is judgeable at all.
  if (now.ts - base.ts < 5 * 60000 || !(base.v > 0)) return;
  const pct = ((now.v - base.v) / base.v) * 100;
  const threshold = PD.num(PD.state.settings.oiSpikePct, 1.5);
  if (Math.abs(pct) < threshold) return;
  if (Date.now() - (s.lastOiAlert || 0) < PD.B.OI_SPIKE_GAP) return;
  s.lastOiAlert = Date.now();

  const reg = PD.B.regime(k, PD.B.OI_SPIKE_WINDOW);
  const ev = {
    symbol: k.split(":")[1] || k,
    ts: Date.now(),
    price: q.ltp,
    oiPct: Math.round(pct * 100) / 100,
    regime: reg ? reg.label : "",
  };
  PD.emit("oi-alert", ev);
  if (!PD.readonly) {
    const cut = PD.sessionCut();
    PD.state.oiEvents = (PD.state.oiEvents || [])
      .filter((e) => e.ts >= cut)
      .concat([ev])
      .slice(-PD.B.MAX_EVENTS);
    PD.save();
  }
};

/* ---------- OI snapshot for the chart HUD ---------- */

PD.B.snapshotOi = function (k, q) {
  if (PD.readonly) return;
  const s = PD.B.st(k);
  if (Date.now() - (s.lastSnap || 0) < 5000) return; // throttle writes
  s.lastSnap = Date.now();
  const oc = PD.B.oiChange(k);
  const reg = PD.B.regime(k);
  if (!oc) return;
  PD.state.oiSnap = PD.state.oiSnap || {};
  const day = PD.B.dayType(k);
  PD.state.oiSnap[k.split(":")[1] || k] = {
    day: day ? day.label : "",
    oi: oc.oi,
    pct: Math.round(oc.pct * 100) / 100,
    spanMin: oc.spanMin,
    label: reg ? reg.label : "",
    tone: reg ? reg.tone : "flat",
    at: Date.now(),
  };
  PD.save();
};

/* ---------- day-type: is today rotation-friendly or trending? ---------- */

/* Track VWAP crosses and how band touches resolve. A touch "rotates" if z
 * comes back inside ±0.5 within 25 minutes; if it doesn't, the band broke —
 * the day is telling you rotations are failing. */
PD.B.TOUCH_RESOLVE_MS = 25 * 60000;

PD.B.noteCross = function (s, q) {
  const side = q.ltp >= q.atp ? 1 : -1;
  if (s.vwapSide && side !== s.vwapSide) s.vwapCrosses = (s.vwapCrosses || 0) + 1;
  s.vwapSide = side;
};

PD.B.noteTouch = function (k, s, z) {
  (s.touchLog = s.touchLog || []).push({ ts: Date.now(), z, resolved: null });
};

PD.B.resolveTouches = function (k, s, z) {
  if (!s.touchLog) return;
  for (const t of s.touchLog) {
    if (t.resolved !== null) continue;
    if (Math.abs(z) <= 0.5) t.resolved = true;            // rotated back
    else if (Date.now() - t.ts > PD.B.TOUCH_RESOLVE_MS) {
      t.resolved = false;                                  // band broke
      const fails = s.touchLog.filter((x) => x.resolved === false).length;
      const recent = s.touchLog.slice(-2);
      if (recent.length === 2 && recent.every((x) => x.resolved === false)) {
        PD.emit("regime-alert", { key: k, fails });
      }
    }
  }
};

/** "rotation-friendly" | "mixed" | "trending" for the session so far. */
PD.B.dayType = function (k) {
  const s = PD.B.s[k];
  if (!s) return null;
  const crosses = s.vwapCrosses || 0;
  const log = s.touchLog || [];
  const judged = log.filter((t) => t.resolved !== null);
  const fails = judged.filter((t) => t.resolved === false).length;
  const failRate = judged.length ? fails / judged.length : 0;
  if (judged.length >= 2 && failRate >= 0.5) return { label: "trending", tone: "down" };
  if (crosses >= 5 && failRate <= 0.34) return { label: "rotation-friendly", tone: "up" };
  if (crosses >= 2 || judged.length) return { label: "mixed", tone: "flat" };
  return null;
};

/** Short human strings for row / pad display. */
PD.B.fmtOi = function (v) {
  if (v >= 1e7) return (v / 1e7).toFixed(2) + "cr";
  if (v >= 1e5) return (v / 1e5).toFixed(1) + "L";
  if (v >= 1e3) return (v / 1e3).toFixed(1) + "k";
  return String(v);
};

/**
 * Discipline check for the Band Rotation setup: a tagged band trade should be
 * entered inside its zone. Returns a warning string, or null when clean.
 */
PD.B.disciplineWarning = function (setup, side, key) {
  if (!/band/i.test(String(setup || ""))) return null;
  const r = PD.B.read(key);
  if (!r.ready)
    return "Bands abhi warming up me hain — zone reading ready nahi, is Band Rotation entry ko confirm nahi kar sakte";
  if (side === "BUY" && !(r.z <= -2))
    return `Band Rotation buy likha hai, par price abhi ${r.z.toFixed(1)}σ pe hai — aapka buy zone −2σ se shuru hota hai. Zone ke bahar entry = plan se bahar.`;
  if (side === "SELL" && !(r.z >= 2))
    return `Band Rotation sell likha hai, par price abhi ${r.z >= 0 ? "+" : ""}${r.z.toFixed(1)}σ pe hai — aapka sell zone +2σ se shuru hota hai. Zone ke bahar entry = plan se bahar.`;
  return null;
};
