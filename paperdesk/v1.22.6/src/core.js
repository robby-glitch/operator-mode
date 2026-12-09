/* PaperDesk — core: namespace, utils, persistent state.
 * Content scripts listed in the manifest share one isolated-world global scope,
 * so `PD` declared here is visible to every later file.
 */

var PD = {};

/**
 * SINGLE SOURCE OF TRUTH for the version. Before 1.18.0 this string was
 * duplicated in manifest.json, main.js (twice) and ui.js, and the release
 * checklist told you to bump all three by hand. Everything now reads PD.VERSION;
 * only manifest.json still carries its own copy (Chrome requires it there), and
 * PD.DIAG cross-checks the two and complains if they drift.
 */
PD.VERSION = "1.22.6";

/* WHY 1.20.1 EXISTS: two DIFFERENT builds shipped as "1.20.0" — the second one
 * added the orphaned-tab guard below. Same version string on both meant the
 * user could not tell from chrome://extensions which one was loaded, and the
 * tab she was looking at was still running the older file. Never ship two
 * builds under one version again; bump, even for a one-line fix. */

/** True when another Kite tab holds the engine lock — this tab is view-only. */
PD.readonly = false;

/* ---------- constants ---------- */

PD.STORE_KEY = "pd_state_v1";
PD.SCHEMA = 1;

PD.SEGMENTS = { EQ: "EQ", FUT: "FUT", OPT: "OPT" };
PD.PRODUCTS = ["CNC", "MIS", "NRML"];
PD.ORDER_TYPES = ["MARKET", "LIMIT", "SL", "SL-M"];

PD.DEFAULT_SETTINGS = {
  startingCapital: 100000,
  realistic: true,          // charges + spread + slippage
  slippageBps: 2,           // applied against you on market/SL-M fills
  useDepth: true,           // fill at bid/ask from market depth when available
  pollMs: 2000,
  paused: false,
  autoSquareOff: true,
  squareOffTime: "15:15",
  enforceHours: true,       // no market orders / fills outside 9:15–15:30 IST
  // Margin approximations. Real SPAN+ELM varies per contract and per day;
  // these are deliberately simple and user-editable.
  oiSpikePct: 1.5,          // OI change (%) within ~10 min that counts as a spike
  misLeverage: 5,           // equity intraday: value / 5
  futMarginPct: 12,         // % of contract value
  optShortMarginPct: 15,    // % of underlying contract value for short options

  /* ---- THE POCKET GATE (new in 1.18.0) ----------------------------------
   * Her own five-year placebo-corrected backtest found the edge lives in the
   * REFUSALS, not in the entries: fading on expiry day, after ~13:15, or from
   * deeper than 3σ all showed negative excess return. The surviving rule — the
   * "frozen pocket" — is 2.0–2.4σ, before 13:15, DTE >= 2.
   *
   * Up to 1.17.0 none of this existed in the extension: zone-alert fired on any
   * |z| >= 2 with no upper bound, the auto-pilot's only clock was 14:45, and
   * nothing in the codebase knew what DTE was. The engine was running the
   * UNFILTERED version of a strategy she had already shown doesn't work.
   *
   * These are settings, not constants, so the thresholds stay hers to move. */
  pocketGate: true,         // master switch for the refusals below
  pocketMin: 2.0,           // σ: shallower than this is not a setup
  pocketMax: 2.4,           // σ: deeper than this is a REFUSAL (band is breaking)
  pocketCutoff: "13:15",    // IST: no fresh ROTATION entries after this
  pocketMinDte: 2,          // days to expiry: below this, no rotation fades
  blastCutoff: "14:45",     // IST: coil & blast may run later — it rides, it doesn't fade

  theme: "auto",            // "auto" | "dark" | "light" — chart overlay palette

  /* ---- THE TAPEMAP TAPE (1.22.0) ---------------------------------------
   * Which index the tape follows, and the opt-in narrative event kinds.
   * `tapeEvents` stays EMPTY by default on purpose: that event stream scored
   * risk -0.1 / lean -6.2 against a +4.1 do-nothing control, so every kind is
   * off until she switches it on with that number in front of her. */
  tapeIdx: "NIFTY",         // which index the TapeMap tape follows (tape.js)
  tapeEvents: {},           // opt-in narrative kinds; none by default

  /* ---- WHAT THE OVERLAY MAY DRAW ON HER CHART (1.20.4) ------------------
   * Her words: "bemtlb upar neeche space le rahe, line kheech rahe hain — CVD
   * wali line bhi neeche". Fair. It is HER chart; the overlay is a guest on it.
   *
   * Every layer now has its own switch, all ON by default (nothing disappears
   * without her saying so), all in Funds > "Chart pe kya draw ho".
   *
   * NOTE, because it comes up: PaperDesk NEVER draws the VWAP or the bands
   * themselves. Those are her own study. The overlay only READS them and
   * shades between them. Nothing here duplicates a line she already has. */
  chartLayers: {
    pocket: true,    // the fade zone shaded between pocketMin and pocketMax σ
    refuse: true,    // hatched "no-trade" area beyond ±3σ  <- the big space eater
    profile: true,   // volume-profile histogram down the left edge
    poc: true,       // POC line
    cvd: true,       // CVD ribbon along the bottom      <- the line she meant
    chain: true,     // OI walls / max pain from the chain
    hold: true,      // in-trade stop / target / thesis lines
    markers: true,   // zone touches, OI spikes, big prints, CVD divergences
    oihud: true,     // the Trending-OI box
    levels: true,    // paper order + position price lines
    labels: true,    // the long explanation texts next to each line
    tape: true,      // the TapeMap zone / WHY ribbon / absorption marks
  },

  /* ---- SIGMA SOURCE (1.19.0) ----------------------------------------------
   * "chart"  — read VWAP and the band ladder off HER study (the only source).
   * "own"    — the pre-1.19.0 tick accumulator. Kept so a comparison run is
   *            possible, but it is NOT the default and the UI labels it.
   *
   * With "chart", when the chart frame is quiet PaperDesk gives NO VERDICT.
   * That is deliberate and was her explicit choice: a silent switch between two
   * different sigmas is worse than an honest gap.
   */
  sigmaSource: "chart",
  sigmaMaxAgeMs: 90000,     // older than this = the chart is not live
  /* During a REPLAY the chart shows TODAY while the replay is another day, so
   * the chart cannot answer at all — "own" uses the accumulator built from the
   * replayed ticks themselves (labelled own-replay everywhere). "refuse" makes
   * the replay verdict go quiet instead. Live is unaffected either way. */
  replaySigma: "own",

  /* Her study plots bands at these multiples of sigma, innermost first.
   * A band ladder alone cannot tell you whether the innermost line is 0.5σ or
   * 1σ, and guessing puts the pocket in the wrong place — so this was left null
   * ("not confirmed = no verdict") while it was only a screenshot measurement.
   *
   * SETTLED 1.20.0, from her own Kite table-view export of NIFTY AUG FUT
   * (14 Aug 2026, studies attached). The columns are literally SDVWAP1±,
   * SDVWAP2±, SDVWAP3± and the deviations measure:
   *
   *     12:00   12.00 / 24.00 / 36.00      ratio 1 : 2.000 : 3.000
   *     15:27   28.56 / 57.13 / 85.69      ratio 1 : 2.000 : 3.000
   *     upper-vs-lower symmetry error 0.000–0.027%
   *
   * THREE bands per side at 1σ / 2σ / 3σ. Not four, and not half-steps — so her
   * −2σ..−3σ setup and the 2.0–2.4σ pocket sit on drawn lines. Per-symbol
   * overrides remain for charts configured differently; the ladder-fit check in
   * sigmaFromStudy() refuses (and prints the true ratio) if any chart disagrees.
   */
  bandMultipliers: [1, 2, 3],
  bandMultipliersBySymbol: {},    // {"NIFTY25AUGFUT": [1,2,3]}
};

/* ---------- small utils ---------- */

PD.uid = (() => {
  let n = 0;
  return (p = "id") => `${p}_${Date.now().toString(36)}_${(n++).toString(36)}`;
})();

/* THIS TAB'S IDENTITY. Two Kite tabs share one extension storage area, so
 * anything cross-tab (the quote relay, the engine-leader handover) has to be
 * able to say "not me". Regenerated per page load, which is exactly right —
 * a reloaded tab IS a new participant. */
PD.TAB_ID = PD.uid("tab");

PD.clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
PD.num = (v, d = 0) => {
  const n = typeof v === "number" ? v : parseFloat(v);
  return Number.isFinite(n) ? n : d;
};
PD.round2 = (v) => Math.round((PD.num(v) + Number.EPSILON) * 100) / 100;

/** Indian-format currency, e.g. 1,23,456.78 */
PD.inr = (v, dp = 2) => {
  const n = PD.num(v);
  const neg = n < 0;
  const [i, f] = Math.abs(n).toFixed(dp).split(".");
  let head = i.slice(0, -3);
  const tail = i.slice(-3);
  if (head) head = head.replace(/\B(?=(\d{2})+(?!\d))/g, ",") + ",";
  return `${neg ? "-" : ""}${head}${tail}${dp ? "." + f : ""}`;
};

PD.pct = (v) => `${PD.num(v) >= 0 ? "+" : ""}${PD.num(v).toFixed(2)}%`;

PD.hhmm = (d = new Date()) =>
  `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;

PD.timeStr = (ts) => {
  const d = new Date(ts);
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(
    2,
    "0"
  )}:${String(d.getSeconds()).padStart(2, "0")}`;
};

PD.dateStr = (ts) => new Date(ts).toISOString().slice(0, 10);

/* Strip wrapping double quotes and outer whitespace from a value that came out
 * of a CSV. The parser (PD.Inst.splitCsvLine) already does this for instrument
 * dumps; this exists for values that were SAVED before that fix — a persisted
 * chainSel of {name: "\"NIFTY\""} would otherwise never match again. */
PD.unq = (v) => String(v == null ? "" : v).trim().replace(/^"+|"+$/g, "").trim();

PD.esc = (s) =>
  String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

PD.debounce = (fn, ms) => {
  let t;
  return (...a) => {
    clearTimeout(t);
    t = setTimeout(() => fn(...a), ms);
  };
};

/** Classify an instrument into a charge/margin segment from its symbol. */
PD.segmentOf = (exchange, tradingsymbol, instrumentType) => {
  const ex = String(exchange || "").toUpperCase();
  const it = String(instrumentType || "").toUpperCase();
  if (it === "CE" || it === "PE") return PD.SEGMENTS.OPT;
  if (it === "FUT") return PD.SEGMENTS.FUT;
  if (["NFO", "BFO", "MCX", "CDS"].includes(ex)) {
    if (/(CE|PE)$/.test(String(tradingsymbol || "").toUpperCase())) return PD.SEGMENTS.OPT;
    if (/FUT$/.test(String(tradingsymbol || "").toUpperCase())) return PD.SEGMENTS.FUT;
  }
  return PD.SEGMENTS.EQ;
};

/**
 * Chart markers live for the WHOLE session day, not a rolling window — the
 * user's end-of-day screenshot is their weekly-review artifact. Cut = 09:00
 * IST of the current session day; before 09:00 IST (late-night review) the
 * PREVIOUS day's markers are still shown. Uses Date.now(), so during replay
 * "the current session day" is the replayed day.
 */
PD.sessionCut = function (now) {
  const n = now || Date.now();
  const ist = n + 5.5 * 3600000;
  const dayStartIst = ist - (ist % 86400000);
  let cut = dayStartIst - 5.5 * 3600000 + 9 * 3600000; // 09:00 IST, epoch ms
  if (n < cut) cut -= 86400000; // before 9am → yesterday's session still on show
  return cut;
};

/* ---------- session clock + expiry ----------
 *
 * VIRTUAL-CLOCK RULE (HANDOVER §10.3): everything here is built from Date.now()
 * so replay's monkey-patch is respected. Never `new Date()` — that bypasses the
 * patch and reads wall time, which is exactly the bug that rejected every
 * replay order with "Market closed" in 1.9.5.
 */

/** Current IST wall time as a Date whose LOCAL getters read IST. */
PD.istNow = () => new Date(Date.now() + 5.5 * 3600000);

/** Minutes since IST midnight — the unit every session cutoff is expressed in. */
PD.istMinutes = function (now) {
  const d = new Date((now == null ? Date.now() : now) + 5.5 * 3600000);
  return d.getUTCHours() * 60 + d.getUTCMinutes();
};

/* THE CLOCK ON SCREEN (fixed 1.20.0).
 *
 * PD.istNow() returns a Date shifted forward by 5:30 so its UTC fields read as
 * IST — which is why istMinutes/istDay use getUTC*. But four display sites paired
 * it with PD.hhmm(), and hhmm reads getHours(), so the browser's own IST offset
 * was applied A SECOND TIME: a real 12:51 IST rendered as 18:21. The user spotted
 * it on her own screen. Format the clock from istMinutes, which is already right,
 * and never hand a shifted Date to a local-time formatter.
 */
PD.istClock = function (now) {
  const m = PD.istMinutes(now);
  return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
};

/** "13:15" -> 795. Returns `dflt` for anything unparseable. */
PD.minutesOf = function (hhmm, dflt) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(hhmm || "").trim());
  if (!m) return dflt;
  const mins = parseInt(m[1], 10) * 60 + parseInt(m[2], 10);
  return mins >= 0 && mins < 1440 ? mins : dflt;
};

/** IST calendar date as YYYY-MM-DD, respecting the replay clock. */
PD.istDay = (now) => new Date((now == null ? Date.now() : now) + 5.5 * 3600000)
  .toISOString().slice(0, 10);

/**
 * Days to expiry for an F&O instrument. Returns null when it cannot be known
 * (instrument dumps not loaded yet, or a non-expiring instrument) — callers
 * MUST treat null as "unknown", never as zero. Honesty over completeness
 * (HANDOVER §14.6): a wrong DTE would silently switch the pocket gate off.
 *
 * dte 0 = expires today, 1 = tomorrow, and so on in calendar days.
 */
PD.dteFor = function (exchange, tradingsymbol) {
  if (!PD.E || !PD.E.instFor) return null;
  const inst = PD.E.instFor(exchange, tradingsymbol);
  if (!inst || !inst.expiry) return null;
  const exp = Date.parse(String(inst.expiry) + "T00:00:00Z");
  if (!Number.isFinite(exp)) return null;
  const today = Date.parse(PD.istDay() + "T00:00:00Z");
  return Math.round((exp - today) / 86400000);
};

/**
 * DTE for an INDEX, derived from its nearest live option/future expiry rather
 * than from any one contract. This is what the pocket gate needs: the question
 * is "is today expiry day for this index", not "when does the contract I happen
 * to be looking at expire".
 */
PD.dteForIndex = function (name) {
  if (!PD.Inst || !PD.Inst.loaded) return null;
  const up = PD.unq(name).toUpperCase();
  const today = PD.istDay();
  let best = null;
  for (const seg of ["NFO", "BFO"]) {
    const rows = PD.Inst.loaded[seg];
    if (!rows) continue;
    for (const r of rows) {
      if (!r.expiry || String(r.name || "").toUpperCase() !== up) continue;
      if (r.expiry < today) continue;
      if (best == null || r.expiry < best) best = r.expiry;
    }
  }
  if (!best) return null;
  const exp = Date.parse(best + "T00:00:00Z");
  const t0 = Date.parse(today + "T00:00:00Z");
  return Number.isFinite(exp) ? Math.round((exp - t0) / 86400000) : null;
};

/* ---------- paint scheduler ----------
 *
 * Kite's tick stream fires many batches a second. Before 1.18.0 every batch ran
 * a full innerHTML rebuild of the active tab, which (a) burned CPU during the
 * busiest part of the session and (b) destroyed live DOM under the user's
 * hands — an open <select> closed itself, a half-made text selection vanished.
 * Coalesce to one paint per animation frame instead.
 */
PD._paintQueue = new Map();
PD._paintRaf = null;
PD.paintStats = { requested: 0, painted: 0, lastMs: 0 };

PD.schedulePaint = function (key, fn) {
  PD.paintStats.requested++;
  PD._paintQueue.set(key, fn);
  if (PD._paintRaf != null) return;
  const run = () => {
    PD._paintRaf = null;
    const jobs = Array.from(PD._paintQueue.values());
    PD._paintQueue.clear();
    const t0 = Date.now();
    for (const job of jobs) {
      try { job(); } catch (e) { console.warn("[PaperDesk] paint failed", e); }
    }
    PD.paintStats.painted++;
    PD.paintStats.lastMs = Date.now() - t0;
  };
  // rAF pauses in background tabs, which is what we want for painting — but
  // fall back to a timer where rAF is unavailable (the vm test sandbox).
  PD._paintRaf = typeof requestAnimationFrame === "function"
    ? requestAnimationFrame(run)
    : setTimeout(run, 16);
};

/** Force any queued paints to run now — used by tests and by tab switches. */
PD.flushPaint = function () {
  if (PD._paintRaf == null) return;
  try {
    if (typeof cancelAnimationFrame === "function") cancelAnimationFrame(PD._paintRaf);
    else clearTimeout(PD._paintRaf);
  } catch (e) { /* ignore */ }
  PD._paintRaf = null;
  const jobs = Array.from(PD._paintQueue.values());
  PD._paintQueue.clear();
  for (const job of jobs) {
    try { job(); } catch (e) { console.warn("[PaperDesk] paint failed", e); }
  }
};

PD.posKey = (o) => `${o.exchange}:${o.tradingsymbol}:${o.product}`;
PD.hldKey = (o) => `${o.exchange}:${o.tradingsymbol}`;
PD.instKey = (o) => `${o.exchange}:${o.tradingsymbol}`;

/** Is this instrument on the user's watchlist? A watchlisted instrument is
 * one she is actively READING (e.g. an option chart on the multichart view),
 * so it must never be muted by the chain's quiet set. */
PD.isWatched = (k) =>
  (PD.state.watchlist || []).some((w) => `${w.exchange}:${w.tradingsymbol}` === k);

/* ---------- state ---------- */

PD.blankState = () => ({
  schema: PD.SCHEMA,
  settings: { ...PD.DEFAULT_SETTINGS },
  charges: null,            // filled by charges.js on first load
  cash: PD.DEFAULT_SETTINGS.startingCapital,
  watchlist: [],            // [{exchange, tradingsymbol, lot_size, instrument_type, name}]
  orders: [],               // newest first
  trades: [],
  positions: {},            // key -> position
  holdings: {},             // key -> holding
  journal: {},              // exit-trade-id -> {setup, note} edits made after the fact
  zoneEvents: [],           // band-zone touches, drawn as markers on the chart
  oiEvents: [],             // OI spikes/dumps, drawn as diamonds on the chart
  oiSnap: {},               // symbol -> live OI reading for the chart HUD
  bandSnap: {},             // symbol -> live VWAP/sigma/pocket bounds for the chart
  studySnap: {},            // symbol -> the CHART's own VWAP + band ladder (1.19.0)
  flowEvents: [],           // big prints + CVD divergences for the chart
  flowSnap: {},             // symbol -> CVD series + volume profile for the chart
  chainSel: null,           // {name, expiry} — chain to restore on reload
  chainSnap: {},            // symbol -> OI walls / max pain / PCR for the chart
  chainBase: {},            // option key -> first-seen OI (ΔOI session baseline)
  holdSnap: {},             // symbol -> live in-trade read (thesis, R) for the chart
  auto: {                   // Band Rotation auto-pilot (paper-only — see auto.js)
    on: false,
    idx: { NIFTY: true, BANKNIFTY: true, SENSEX: true },
    setups: { rotation: true, blast: true },
    maxTrades: 4,
    log: [],
  },
  createdAt: Date.now(),
  lastSquareOff: null,
});

PD.state = PD.blankState();

PD._saveTimer = null;
/* ---------- ORPHANED TAB DETECTION (1.20.0) ----------
 *
 * Reload the extension (chrome://extensions, or installing a new build) and
 * every ALREADY-INJECTED content script is orphaned: the page keeps running the
 * old JavaScript, prices keep arriving (ws-tap talks by postMessage, not
 * chrome.*), the panel looks completely alive — but `chrome.runtime.id` is gone
 * and EVERY chrome.storage call throws "Extension context invalidated".
 *
 * PD.save() swallowed that, so in this state paper trades appeared to work and
 * silently persisted NOTHING, and the two import buttons failed with
 * "could not store the imported day" / "extension storage unavailable" — true,
 * but useless: the real answer is "refresh the Kite tab".
 *
 * Cost the user a morning. Now it is detected once and shouted about.
 */
PD.alive = function () {
  try { return !!(chrome && chrome.runtime && chrome.runtime.id); }
  catch (e) { return false; }
};

/** True when the failure IS the orphaned-context one, not some other error. */
PD.isDeadContext = function (e) {
  const m = String((e && e.message) || e || "");
  return /Extension context invalidated|Extension context was invalidated|receiving end does not exist/i.test(m)
    || !PD.alive();
};

PD.DEAD_MSG = "Extension reload hua hai — is Kite tab ka rishta tut gaya. " +
  "Tab tak kuch bhi save nahi hoga (trades bhi nahi). Tab refresh karo (F5).";

PD._deadNotified = false;
PD.noteDead = function () {
  if (PD._deadNotified) return;
  PD._deadNotified = true;
  try { PD.emit("dead-context", PD.DEAD_MSG); } catch (e) { /* ignore */ }
  console.warn("[PaperDesk] " + PD.DEAD_MSG);
};

PD.save = function () {
  clearTimeout(PD._saveTimer);
  PD._saveTimer = setTimeout(() => {
    if (!PD.alive()) return PD.noteDead();
    try {
      /* Stamp the writer so other tabs can tell "someone else changed this"
       * from their own echo (1.21.0). Written as a copy — PD.state itself stays
       * clean, and blankState()/schema checks stay unaffected. */
      chrome.storage.local.set({
        [PD.STORE_KEY]: Object.assign({}, PD.state, { tab: PD.TAB_ID, savedAt: Date.now() }),
      });
    } catch (e) {
      if (PD.isDeadContext(e)) PD.noteDead();
      else console.warn("[PaperDesk] save failed", e);
    }
  }, 250);
};

PD.load = async function () {
  try {
    const got = await chrome.storage.local.get(PD.STORE_KEY);
    const s = got[PD.STORE_KEY];
    if (s && s.schema === PD.SCHEMA) {
      PD.state = Object.assign(PD.blankState(), s);
      PD.state.settings = Object.assign({}, PD.DEFAULT_SETTINGS, s.settings || {});
    }
  } catch (e) {
    console.warn("[PaperDesk] load failed, starting fresh", e);
  }
  return PD.state;
};

/* ---------- ONE ACCOUNT, MANY TABS (1.21.0) ---------------------------------
 *
 * "if i add anything on watchlist from any tab it should auto come in all tab"
 * — right, and it did not: every tab held its own copy of PD.state and the last
 * one to save won, so a watchlist row added in the multichart tab was wiped by
 * the next save from the app tab.
 *
 * Now every tab adopts what another tab wrote:
 *   - the things SHE owns (watchlist, settings, chain selection, journal) sync
 *     into every tab, whoever changed them;
 *   - the things the ENGINE owns (orders, positions, trades, cash, holdings,
 *     auto state) flow one way, from the engine tab into the followers, so a
 *     follower shows a live mirror and can never clobber the account.
 *
 * A replaying tab adopts nothing — its PD.state IS the replay sandbox.
 */
PD.onRemoteState = function (next) {
  if (!next || next.tab === PD.TAB_ID) return false;      // our own echo
  if (PD.R && PD.R.active) return false;                  // replay owns state
  if (next.schema !== PD.SCHEMA) return false;

  PD.state.watchlist = Array.isArray(next.watchlist) ? next.watchlist : PD.state.watchlist;
  PD.state.settings = Object.assign({}, PD.DEFAULT_SETTINGS, next.settings || {});
  PD.state.chainSel = next.chainSel || null;
  PD.state.journal = next.journal || PD.state.journal;

  if (PD.readonly) {
    PD.state.orders = next.orders || [];
    PD.state.trades = next.trades || [];
    PD.state.positions = next.positions || {};
    PD.state.holdings = next.holdings || {};
    PD.state.cash = PD.num(next.cash, PD.state.cash);
    PD.state.auto = next.auto || PD.state.auto;
    PD.state.charges = next.charges || PD.state.charges;
  }

  // Anything newly on the watchlist has to be priced here too.
  try {
    for (const w of PD.state.watchlist || []) {
      PD.Q.subscribe(`${w.exchange}:${w.tradingsymbol}`);
    }
  } catch (e) { /* pricing must never break a sync */ }

  PD.emit("state-sync", next.tab || "");
  return true;
};

/** Called once at boot in every tab. */
PD.watchRemoteState = function () {
  try {
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area !== "local" || !changes[PD.STORE_KEY]) return;
      PD.onRemoteState(changes[PD.STORE_KEY].newValue);
    });
  } catch (e) { /* orphaned tab; the banner already says so */ }
};

PD.reset = function (capital) {
  const keepSettings = { ...PD.state.settings };
  const keepCharges = PD.state.charges;
  const keepWatch = PD.state.watchlist.slice();
  PD.state = PD.blankState();
  PD.state.settings = keepSettings;
  PD.state.charges = keepCharges;
  PD.state.watchlist = keepWatch;
  PD.state.cash = PD.num(capital, keepSettings.startingCapital);
  PD.state.settings.startingCapital = PD.state.cash;
  PD.save();
};

/* ---------- events ---------- */

PD._subs = {};
PD.on = (ev, fn) => {
  (PD._subs[ev] = PD._subs[ev] || []).push(fn);
};
PD.emit = (ev, payload) => {
  (PD._subs[ev] || []).forEach((fn) => {
    try {
      fn(payload);
    } catch (e) {
      console.warn("[PaperDesk] handler error", ev, e);
    }
  });
};

/* ---------- CSV ---------- */

PD.toCSV = (rows, cols) => {
  const head = cols.map((c) => c.label).join(",");
  const body = rows
    .map((r) =>
      cols
        .map((c) => {
          const v = typeof c.get === "function" ? c.get(r) : r[c.key];
          const s = v == null ? "" : String(v);
          return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
        })
        .join(",")
    )
    .join("\n");
  return `${head}\n${body}\n`;
};

PD.downloadCSV = (filename, text) => {
  const blob = new Blob([text], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
};
