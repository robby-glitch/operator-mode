/* PaperDesk — self-diagnosis (new in 1.18.0).
 *
 * WHY THIS FILE EXISTS
 * --------------------
 * Every serious field bug in this project's history was found by pasting the
 * toolbar popup's diagnostics into a chat: the missing stxx global, the bridge
 * freshness/replay-clock mismatch, the "it stopped working" that was really a
 * second Kite tab holding the engine lock. That workflow is the single most
 * valuable debugging tool the project has, so 1.18.0 promotes it from a raw
 * property dump to a set of NAMED CHECKS that each say:
 *
 *     what is wrong  ·  why it matters  ·  what to do about it
 *
 * The raw dump is still there (nothing was taken away) — this sits on top.
 *
 * DESIGN RULES
 *   - Every check is pure-ish and wrapped: a throwing check reports itself as a
 *     failed check rather than breaking the panel.
 *   - Levels are "ok" | "warn" | "bad". "bad" means something the user believes
 *     is working is NOT working.
 *   - Never invent a verdict. If a check cannot determine the answer it returns
 *     "warn" with "can't tell", never a green tick (HANDOVER §14.6).
 *   - Hinglish in `detail` and `fix` (user-facing), English in `title` (these
 *     are also what gets pasted into a bug report) and in code comments.
 */

PD.DIAG = {
  BEACON_KEY: "pd_chart_beacon",
  _last: null,
  _lastAt: 0,
};

/** Freshness helper: seconds since ts, or null. */
PD.DIAG.ago = function (ts) {
  if (!ts) return null;
  return Math.round((Date.now() - ts) / 1000);
};

PD.DIAG.fmtAgo = function (secs) {
  if (secs == null) return "kabhi nahi";
  if (secs < 90) return secs + "s pehle";
  if (secs < 5400) return Math.round(secs / 60) + "m pehle";
  return Math.round(secs / 3600) + "h pehle";
};

/* ---------- the checks ----------
 * Each returns {id, level, title, detail, fix} — or null to stay silent.
 */

PD.DIAG.CHECKS = [
  /* ---- 1. is this tab even the one doing the work? ----
   * HANDOVER §13.9: "it stopped working" is usually a second Kite tab holding
   * the engine lock. This is the first thing to rule out, so it goes first. */
  function engineLeader() {
    if (!PD.readonly) {
      return { id: "leader", level: "ok", title: "Engine leader",
        detail: "Ye tab engine chala raha hai — orders, alerts aur recording yahin ho rahi hai." };
    }
    return {
      id: "leader", level: "warn", title: "This tab is VIEW ONLY",
      detail: "Koi doosra Kite tab engine chala raha hai. Alerts aur auto-trades WAHAN ho rahe hain, yahan nahi — isiliye lagta hai ki kuch kaam nahi kar raha.",
      fix: "Doosra Kite tab band karo, ya usi tab pe kaam karo. Ek hi tab engine chalata hai (double-fill se bachne ke liye).",
    };
  },

  /* ---- 1b. is this tab still connected to the extension at all? ----
   * After an extension reload the page keeps running the OLD content script:
   * prices still arrive (ws-tap uses postMessage), the panel looks alive, and
   * every chrome.storage call throws. Nothing saves. This must be checked
   * before anything else, because in this state every other check is moot. */
  function liveContext() {
    if (PD.alive && PD.alive()) return null;
    return { id: "dead", level: "bad", title: "This tab is cut off from the extension",
      detail: "Extension reload hua hai (naya build lagaya?) par ye Kite tab purana script chala raha hai. " +
        "Prices dikhte rahenge, panel bhi chalta lagega — par KUCH BHI SAVE NAHI HO RAHA: trades, settings, imports, kuch bhi.",
      fix: "Is Kite tab pe F5 dabao. Bas itna hi." };
  },

  /* ---- 2. price feed ---- */
  function feed() {
    const Q = PD.Q;
    if (!Q) return { id: "feed", level: "bad", title: "Price layer missing", detail: "PD.Q load hi nahi hua.", fix: "Popup se 'Repair chart overlay' / tab reload karo." };
    const ago = PD.DIAG.ago(Q.wsLast);
    if (Q.status === "ws" && ago != null && ago < 90) {
      return { id: "feed", level: "ok", title: "Live tick feed",
        detail: `WebSocket tap chalu — ${Q.wsTicks || 0} ticks, aakhri ${PD.DIAG.fmtAgo(ago)}.` };
    }
    /* RELAY (1.21.0). The multichart page has no ticker socket of its own, so
     * on that tab this used to read "No price feed" in red while the charts on
     * the very same screen were live. It is a real, working feed — just
     * someone else's — and it must be reported as exactly that. */
    if (Q.status === "relay" && Q.relayAlive && Q.relayAlive()) {
      return { id: "feed", level: "ok", title: "Prices doosre Kite tab se (relay)",
        detail: `Is page ka apna tick socket nahi hai (multichart page aisa hi hai). ` +
          `Doosra Kite tab prices bhej raha hai — aakhri ${PD.DIAG.fmtAgo(PD.DIAG.ago(Q.relayAt))}. ` +
          `Bands, verdict aur orders chalte rahenge; CVD / bade prints sirf us tab pe bante hain jahan asli stream hai.`,
        fix: "Wo doosra Kite tab khula rehna chahiye — band kiya to prices ruk jayenge." };
    }
    if (Q.status === "wsidle") {
      return { id: "feed", level: "warn", title: "Ticks flowing, but not yours",
        detail: "Stream chal rahi hai par aapke watchlist instruments ke ticks nahi aa rahe.",
        fix: "Jo instrument chahiye use apne Kite marketwatch me add karo — tap wahi stream padhta hai jo Kite maangta hai." };
    }
    if (Q.status === "wsquiet") {
      return { id: "feed", level: "warn", title: "Stream quiet",
        detail: `Market band hai ya stream ruk gayi. Aakhri tick ${PD.DIAG.fmtAgo(ago)}.`,
        fix: "Market hours me bhi ye dikhe to Kite tab reload karo." };
    }
    if (Q.status === "dom") {
      return { id: "feed", level: "warn", title: "Fallback feed (DOM scrape)",
        detail: "WebSocket tap kaam nahi kar raha, marketwatch se prices padh rahe hain — slow aur adhoora.",
        fix: "Kite tab reload karo taaki tap socket banne se pehle lag jaye." };
    }
    return { id: "feed", level: "bad", title: "No price feed",
      detail: `Feed status "${Q.status}". ${Q.lastError ? String(Q.lastError).slice(0, 140) : "Koi tick nahi aaya."}`,
      fix: "Kite tab reload karo. Tap ko document_start pe chalna hota hai — page pehle se khula tha to reload zaroori hai." };
  },

  /* ---- 3. instrument dumps ----
   * BFO matters specifically: SENSEX F&O lives there and the auto-pilot's third
   * index is unusable without it. Before 1.18.0 a BFO failure was silent. */
  function instruments() {
    if (!PD.Inst) return null;
    const loaded = Object.keys(PD.Inst.loaded || {});
    const want = ["NSE", "NFO", "BFO"];
    const missing = want.filter((s) => !loaded.includes(s));
    const tokens = PD.Q && PD.Q.tokenKey ? Object.keys(PD.Q.tokenKey).length : 0;
    if (!missing.length && tokens > 0) {
      return { id: "instruments", level: "ok", title: "Instrument lists",
        detail: `${loaded.join(", ")} loaded · ${tokens} tokens mapped.` };
    }
    if (missing.includes("BFO")) {
      return { id: "instruments", level: "warn", title: "BFO not loaded — SENSEX will not work",
        detail: `Missing: ${missing.join(", ")}. SENSEX F&O BFO me hota hai, to SENSEX chain, DTE aur auto-pilot teeno adhoore rahenge.`,
        fix: "Thodi der do (background me download ho raha hai). Na aaye to tab reload karo." };
    }
    return { id: "instruments", level: "warn", title: "Instrument lists still loading",
      detail: `Loaded: ${loaded.join(", ") || "none"} · ${tokens} tokens.`,
      fix: "Pehli baar me kuch second lagte hain. 30s baad bhi khaali ho to reload." };
  },

  /* ---- 4. does the auto-pilot actually have the futures it needs? ----
   * HANDOVER §11: signals come from the FUTURE (indices have no volume, so no
   * VWAP σ). If the future isn't streaming, the auto-pilot is silently dead for
   * that index — it just never fires and looks "fine". */
  function autoFutures() {
    if (!PD.A || !PD.state.auto) return null;
    const cfg = PD.state.auto;
    if (!cfg.on) return { id: "auto-fut", level: "ok", title: "Auto-pilot off", detail: "Auto-pilot band hai — koi auto entry nahi hogi." };
    const on = ["NIFTY", "BANKNIFTY", "SENSEX"].filter((n) => cfg.idx && cfg.idx[n]);
    if (!on.length) {
      return { id: "auto-fut", level: "warn", title: "Auto-pilot on but no index selected",
        detail: "Master switch ON hai par koi index tick nahi hai — kuch nahi hoga.",
        fix: "Auto tab me NIFTY / BANKNIFTY / SENSEX me se kam se kam ek chuno." };
    }
    const dead = [];
    for (const n of on) {
      const hit = Array.from(PD.Q.subs || []).some((k) => {
        const sym = (k.split(":")[1] || "").toUpperCase();
        return sym.startsWith(n) && sym.endsWith("FUT");
      });
      const streaming = hit && Array.from(PD.Q.subs || []).some((k) => {
        const sym = (k.split(":")[1] || "").toUpperCase();
        if (!(sym.startsWith(n) && sym.endsWith("FUT"))) return false;
        const q = PD.Q.cache[k];
        return q && q.ltp > 0;
      });
      if (!streaming) dead.push(n);
    }
    if (!dead.length) {
      return { id: "auto-fut", level: "ok", title: "Auto-pilot armed",
        detail: `${on.join(", ")} — futures stream aa rahi hai, signal ban sakta hai.` };
    }
    return {
      id: "auto-fut", level: "bad", title: "Auto-pilot enabled but its futures aren't streaming",
      detail: `${dead.join(", ")} ka FUT price nahi aa raha. Signal FUT ke VWAP bands se banta hai (index me volume nahi hota), to in indices pe auto-pilot chup rahega — kharab nahi lagega, bas kabhi fire nahi karega.`,
      fix: `${dead.join(", ")} ka current-month FUT watchlist me add karo (aur Kite marketwatch me bhi).`,
    };
  },

  /* ---- 5. band warm-up ----
   * The honest limit from bands.js: σ accumulates from page load, not 09:15. */
  function bandsWarm() {
    if (!PD.B) return null;
    const watched = (PD.state.watchlist || []).map((w) => `${w.exchange}:${w.tradingsymbol}`);
    if (!watched.length) return null;
    let ready = 0, warming = 0;
    for (const k of watched) {
      const r = PD.B.read(k);
      if (r.ready) ready++;
      else if (r.reason === "warming up") warming++;
    }
    if (ready && !warming) {
      return { id: "bands", level: "ok", title: "VWAP bands ready", detail: `${ready} instrument(s) pe σ ban chuka hai.` };
    }
    if (warming) {
      return { id: "bands", level: "warn", title: "Bands still warming up",
        detail: `${warming} instrument(s) pe σ abhi ban raha hai (${ready} ready). σ page khulne se count hota hai, 9:15 se nahi — beech session me join kiya to σ tight aayega aur z chhota dikhega.`,
        fix: "Kuch minute do. Poore din ka sahi σ chahiye to subah 9:15 se tab khula rakho." };
    }
    return null;
  },

  /* ---- 5b. SIGMA SOURCE — the 1.19.0 refusal rule made visible ----
   * PaperDesk no longer computes sigma. If the chart is not supplying it, there
   * is no verdict anywhere in the app, so this check has to say why in one
   * line. */
  function sigmaSource() {
    const st = PD.state.settings || {};
    if (st.sigmaSource === "own") {
      return { id: "sigma", level: "warn", title: "Using PaperDesk's OWN sigma, not your chart's",
        detail: "Comparison mode chalu hai. Ye sigma page khulne se banta hai, 9:15 se nahi — aapke chart ke bands se alag hoga.",
        fix: "Funds me sigma source wapas 'chart' karo." };
    }
    const snaps = Object.keys(PD.state.studySnap || {});
    if (!snaps.length) {
      return { id: "sigma", level: "bad", title: "No sigma — the chart isn't supplying it",
        detail: "Koi chart study snapshot nahi aaya, isliye z, pocket, verdict aur auto-pilot sab chup hain. Ye jaan-boojh ke hai: apna sigma nahi banate.",
        fix: "ChartIQ chart wala tab khol ke rakho (TradingView chart se ye nahi milta). Na aaye to popup → 'Repair chart overlay'." };
    }
    const watched = (PD.state.watchlist || []).map((w) => `${w.exchange}:${w.tradingsymbol}`);
    const bad = [];
    for (const k of watched) {
      const r = PD.B.read(k);
      if (!r.ready && r.reason === "multipliers") bad.push(k.split(":")[1] || k);
    }
    if (bad.length) {
      return { id: "sigma", level: "bad", title: "Band multipliers not confirmed",
        detail: `${bad.slice(0, 3).join(", ")} — chart se bands to mil rahe hain, par ye nahi pata ki andar wali line 0.5σ hai ya 1σ. Isse pocket 2x galat jagah bana sakta hai, isliye verdict rok diya hai.`,
        fix: "Funds → band multipliers me apni study ke numbers daalo (probe report me ladder dikh jayega)." };
    }
    return { id: "sigma", level: "ok", title: "Sigma from your chart",
      detail: `${snaps.length} chart(s) apne VWAP study ke numbers bhej rahe hain — 9:15 se anchored, page reload se farak nahi padta.` };
  },

  /* ---- 6. THE POCKET GATE — is the discipline layer actually armed? ---- */
  function pocketGate() {
    const s = PD.state.settings || {};
    if (s.pocketGate === false) {
      return { id: "pocket", level: "warn", title: "Pocket gate is OFF",
        detail: "Depth cap, 13:15 cutoff aur expiry-day refusal — teeno band hain. Ye wahi filters hain jinme aapke backtest ka pura edge tha.",
        fix: "Funds → Pocket gate me wapas ON karo." };
    }
    const lo = PD.num(s.pocketMin, 2), hi = PD.num(s.pocketMax, 2.4);
    if (!(hi > lo)) {
      return { id: "pocket", level: "bad", title: "Pocket range is invalid",
        detail: `pocketMin ${lo} >= pocketMax ${hi} — is range me koi trade kabhi pass nahi hoga.`,
        fix: "Funds me min < max karo (validated: 2.0 – 2.4)." };
    }
    const cut = PD.minutesOf(s.pocketCutoff, null);
    if (cut == null) {
      return { id: "pocket", level: "bad", title: "Pocket cutoff unreadable",
        detail: `"${s.pocketCutoff}" HH:MM format me nahi hai.`, fix: "13:15 jaisa format daalo." };
    }
    return { id: "pocket", level: "ok", title: "Pocket gate armed",
      detail: `${lo.toFixed(1)}–${hi.toFixed(1)}σ · ${s.pocketCutoff} tak · DTE ${PD.num(s.pocketMinDte, 2)}+ — refusals chalu hain.` };
  },

  /* ---- 7. can we even resolve DTE? ----
   * The gate's expiry refusal is the strongest one she has. If DTE is null the
   * gate degrades to depth+time only, and she must be told, not left assuming. */
  function dte() {
    const cfg = PD.state.auto || {};
    const on = ["NIFTY", "BANKNIFTY", "SENSEX"].filter((n) => cfg.idx && cfg.idx[n]);
    const names = on.length ? on : ["NIFTY"];
    const out = names.map((n) => ({ n, d: PD.dteForIndex(n) }));
    const unknown = out.filter((x) => x.d == null).map((x) => x.n);
    if (!unknown.length) {
      const today = out.filter((x) => x.d <= 0).map((x) => x.n);
      return {
        id: "dte",
        level: today.length ? "warn" : "ok",
        title: today.length ? `EXPIRY DAY — ${today.join(", ")}` : "Expiry distance known",
        detail: out.map((x) => `${x.n} DTE ${x.d}`).join(" · ") +
          (today.length ? " — expiry-day fade backtest ka sabse bura bucket tha, rotation aaj block hai." : ""),
      };
    }
    /* SELF-DIAGNOSING (1.20.0). This used to say "instrument list load hone do"
     * unconditionally — which is provably wrong when the lists ARE loaded, as
     * the user saw: 49,719 tokens mapped and still "DTE unknown". A diagnostic
     * that names the wrong cause is worse than none. Report what was actually
     * found so the real cause is in the message itself. */
    const ev = [];
    for (const seg of ["NFO", "BFO"]) {
      const rows = (PD.Inst && PD.Inst.loaded && PD.Inst.loaded[seg]) || null;
      if (!rows) { ev.push(`${seg}: load nahi hui`); continue; }
      const withExp = rows.filter((r) => r && r.expiry).length;
      const names = {};
      for (const n of unknown) names[n] = rows.filter((r) => String(r && r.name || "").toUpperCase() === n).length;
      const sample = rows.find((r) => r && r.name) || rows[0] || {};
      /* JSON.stringify, NOT `name="${...}"`. The first version of this line
       * printed  sample name=""NIFTY""  and it took a second look to tell
       * whether the quotes were in the DATA or in the format string. They were
       * in the data. A diagnostic must not be ambiguous about its own output. */
      ev.push(`${seg}: ${rows.length} rows, ${withExp} me expiry, ` +
        Object.entries(names).map(([n, c]) => `${n}=${c}`).join("/") +
        ` · sample name=${JSON.stringify(sample.name)} expiry=${JSON.stringify(sample.expiry)}`);
      /* The 1.20.2 bug, named on sight: values arrived with their CSV quotes
       * still attached, so every name comparison in the codebase missed. */
      if (/^".*"$/.test(String(sample.name || "")) ||
          rows.some((r) => r && typeof r.name === "string" && r.name.indexOf('"') >= 0)) {
        ev.push(`${seg}: NAAM PE QUOTES LAGE HAIN — CSV parse ka bug (1.20.2 me theek hua)`);
      }
    }
    const loaded = (PD.Inst && PD.Inst.loaded && (PD.Inst.loaded.NFO || []).length) > 0;
    if (loaded) {
      return { id: "dte", level: "bad", title: "DTE unknown even though the lists ARE loaded",
        detail: `Expiry nahi nikal paya: ${unknown.join(", ")}. List load ho chuki hai, to dikkat data me hai, loading me nahi. ` +
          `Jo mila: ${ev.join(" | ")}`,
        fix: "Ye line chat me bhej do — isi se pata chalega. Tab tak depth aur time wale refusal chalu hain, expiry wala nahi." };
    }
    return { id: "dte", level: "warn", title: "DTE unknown — expiry refusal is not running",
      detail: `${unknown.join(", ")} ka expiry resolve nahi hua, to expiry-day wala refusal in pe lag hi nahi raha. Depth aur time filters phir bhi chalu hain.`,
      fix: "Instrument list load hone do (NFO + BFO). Reload se theek ho jata hai." };
  },

  /* ---- 8. chart overlay ----
   * Reads the beacon chart-bridge writes from inside the chart frame. Before
   * 1.18.0 only the popup could see this; now the panel knows too. */
  function chartOverlay() {
    const b = PD.DIAG._beacon;
    if (!b) {
      return { id: "chart", level: "warn", title: "Chart overlay — no beacon yet",
        detail: "Chart frame se koi signal nahi mila. Ho sakta hai chart khula hi na ho.",
        fix: "Chart khol ke 10s ruko. Phir bhi na aaye to popup → 'Repair chart overlay'." };
    }
    const ago = PD.DIAG.ago(b.at);
    if (ago != null && ago > 180) {
      return { id: "chart", level: "bad", title: "Chart overlay went quiet",
        detail: `Aakhri chart update ${PD.DIAG.fmtAgo(ago)}. Overlay ruk gaya hai — bands, markers aur veil purane ho chuke honge.`,
        fix: "Popup → 'Repair chart overlay'. Kite ne chart dobara banaya hoga (layout change / popout)." };
    }
    if (b.engine === false) {
      return { id: "chart", level: "bad", title: "Chart frame found, but no ChartIQ engine",
        detail: "Bridge chal raha hai par us frame me chart engine nahi mila, to canvas pe kuch draw nahi hoga.",
        fix: "Chart tab pe jao (chart khula hona chahiye), phir popup → 'Repair chart overlay'." };
    }
    return { id: "chart", level: "ok", title: "Chart overlay live",
      detail: `${b.frames || 1} frame(s) draw kar rahe hain · aakhri update ${PD.DIAG.fmtAgo(ago)}.` };
  },

  /* ---- 9. option chain + trending OI baseline ---- */
  function chain() {
    if (!PD.C) return null;
    if (!PD.C.a) {
      return { id: "chain", level: "warn", title: "No option chain loaded",
        detail: "Chain ke bina Trending OI, max pain, OI walls aur verdict ka OI factor — kuch nahi chalega.",
        fix: "Chain tab me underlying load karo. Needle ~15 min baad matlab rakhta hai, to jaldi load karo." };
    }
    const tr = PD.C.trendOi();
    if (!tr) {
      return { id: "chain", level: "warn", title: "Trending OI not ready",
        detail: `${PD.C.a.name} chain loaded hai par OI baseline abhi collect ho raha hai.`,
        fix: "~15 min chahiye. Strike window recenter hua to baseline reset hota hai." };
    }
    return { id: "chain", level: "ok", title: "Option chain live",
      detail: `${PD.C.a.name} ${PD.C.a.expiry} · Trending OI ${tr.label} (${tr.spanMin}m).` };
  },

  /* ---- 10. replay clock sanity ----
   * The bug class that cost days (HANDOVER §10.3). If a replay is active, say
   * so loudly: every timestamp on screen is virtual. */
  function replay() {
    if (!PD.R || !PD.R.active) return null;
    const refuse = (PD.state.settings || {}).replaySigma === "refuse";
    return { id: "replay", level: "warn", title: "REPLAY is running",
      detail: "Virtual clock chalu hai — panel ke saare time replay ke hain, wall clock ke nahi. " +
        "Trades sandbox me ja rahe hain, asli paper account ko haath nahi lag raha. " +
        (refuse
          ? "Sigma: REFUSE mode — replay me koi verdict nahi milega."
          : "Sigma: replay ke apne ticks se ban raha hai (own-replay), chart se NAHI — chart aaj ka din dikha raha hai."),
      fix: "Replay strip pe Exit dabao jab practice khatam ho." };
  },

  /* ---- 10b. is the chart parked on a DIFFERENT DAY than we are asking about?
   * Age answers "is the frame alive", NOT "is it showing the right session". A
   * fresh snapshot of the wrong day is the more dangerous failure because
   * nothing looks stale — it is what let a replay read today's ladder before
   * 1.20.0. Two ways in: a replay, or "Chart se" import auto-framing a past day
   * and leaving it framed there. */
  function studyDay() {
    const snaps = Object.entries(PD.state.studySnap || {});
    if (!snaps.length) return null;
    const inReplay = !!(PD.R && PD.R.active);
    const want = inReplay && PD.R.rec && PD.R.rec.day ? PD.R.rec.day : PD.istDay();
    const off = [];
    for (const [sym, s] of snaps) {
      const dt = PD.num(s && s.barDt);
      if (dt > 0 && PD.istDay(dt) !== want) off.push(`${sym} → ${PD.istDay(dt)}`);
    }
    if (!off.length) return null;
    return { id: "study-day", level: inReplay ? "ok" : "warn",
      title: "Chart doosre din pe khada hai",
      detail: `Chahiye ${want}, chart de raha hai: ${off.join(", ")}. ` +
        (inReplay
          ? "Replay ke dauran ye normal hai — sigma replay ke ticks se aa raha hai, is snapshot se nahi."
          : "Ye snapshot verdict ke liye use NAHI hoga."),
      fix: inReplay ? "" : "Chart wapas aaj ke din pe le aao — 'Chart se' import ke baad wo purane din pe framed reh jata hai." };
  },

  /* ---- 10c. the mirror read needs the TWIN strike's chart too ---- */
  function mirror() {
    const pos = Object.values(PD.state.positions || {})
      .filter((p) => p && p.qty && p.segment === PD.SEGMENTS.OPT);
    if (!pos.length) return null;
    const missing = [];
    for (const p of pos) {
      const t = String(p.tradingsymbol || "").toUpperCase();
      if (!/(CE|PE)$/.test(t)) continue;
      const twin = t.slice(0, -2) + (t.endsWith("CE") ? "PE" : "CE");
      if (!(PD.state.studySnap || {})[twin] && missing.indexOf(twin) < 0) missing.push(twin);
    }
    if (!missing.length) return null;
    return { id: "mirror", level: "ok", title: "Mirror read abhi band hai",
      detail: `Ulti side ka chart nahi khula: ${missing.join(", ")}. Verdict me "mirror" wali line nahi aayegi — galat kuch nahi bolega, bas ek factor kam ho jayega.`,
      fix: "Multichart me CE aur PE dono kholo (band study ke saath) — mirror check khud chalu ho jayega." };
  },

  /* ---- 11. paint health (new subsystem, so it gets a check) ---- */
  function paint() {
    const p = PD.paintStats || {};
    if (!p.requested) return null;
    const ratio = p.painted ? Math.round(p.requested / p.painted) : 0;
    if (p.lastMs > 120) {
      return { id: "paint", level: "warn", title: "Panel repaint is slow",
        detail: `Aakhri paint ${p.lastMs}ms laga. Panel laggy lagega.`,
        fix: "Chain tab band karo ya watchlist chhota karo — dono har paint pe redraw hote hain." };
    }
    return { id: "paint", level: "ok", title: "Repaint coalesced",
      detail: `${p.requested} requests → ${p.painted} paints (${ratio}× saved) · aakhri ${p.lastMs}ms.` };
  },

  /* ---- 12. version drift ----
   * The old release checklist asked for a manual bump in three files. This
   * check makes drift impossible to miss. */
  function version() {
    let man = null;
    try { man = chrome.runtime.getManifest().version; } catch (e) { /* not available in page context */ }
    if (!man) return null;
    if (man === PD.VERSION) {
      return { id: "version", level: "ok", title: "Version", detail: `PaperDesk ${PD.VERSION}` };
    }
    return { id: "version", level: "bad", title: "Version mismatch — stale files loaded",
      detail: `manifest ${man} par code ${PD.VERSION}. Matlab Chrome ne purani/nayi files mila di hain.`,
      fix: "chrome://extensions pe reload dabao, phir Kite tab refresh karo." };
  },

  /* ---- 13. storage pressure ---- */
  function storage() {
    const st = PD.DIAG._storageBytes;
    if (st == null) return null;
    const mb = st / 1048576;
    if (mb > 8) {
      return { id: "storage", level: "warn", title: "Storage filling up",
        detail: `${mb.toFixed(1)} MB use ho raha hai — zyadatar recorded replay days.`,
        fix: "Replay tab me purane din delete karo (5 din se zyada apne aap nahi hatte agar import kiye ho)." };
    }
    return { id: "storage", level: "ok", title: "Storage", detail: `${mb.toFixed(1)} MB` };
  },

  /* ---- 14. paused ---- */
  function paused() {
    if (!PD.state.settings.paused) return null;
    return { id: "paused", level: "warn", title: "Trading is PAUSED",
      detail: "Resting orders fill nahi honge aur naya order reject hoga.",
      fix: "Header ka pause button, ya toolbar popup se resume karo." };
  },
];

/**
 * Run every check. Never throws: a check that blows up becomes a "bad" entry
 * naming itself, which is far more useful than a blank diagnostics pane.
 */
PD.DIAG.run = function () {
  const out = [];
  for (const check of PD.DIAG.CHECKS) {
    try {
      const r = check();
      if (r) out.push(r);
    } catch (e) {
      out.push({
        id: "check-error", level: "bad", title: `Check "${check.name}" crashed`,
        detail: String((e && e.message) || e).slice(0, 200),
        fix: "Ye khud ek bug hai — diagnostics copy karke bhej do.",
      });
    }
  }
  PD.DIAG._last = out;
  PD.DIAG._lastAt = Date.now();
  return out;
};

/** Worst level across all checks — drives the footer health chip. */
PD.DIAG.worst = function (list) {
  const l = list || PD.DIAG._last || [];
  if (l.some((c) => c.level === "bad")) return "bad";
  if (l.some((c) => c.level === "warn")) return "warn";
  return "ok";
};

PD.DIAG.counts = function (list) {
  const l = list || PD.DIAG._last || [];
  return {
    ok: l.filter((c) => c.level === "ok").length,
    warn: l.filter((c) => c.level === "warn").length,
    bad: l.filter((c) => c.level === "bad").length,
  };
};

/**
 * Plain-text report — this is the thing that gets pasted into a chat when
 * something is wrong, so it must be self-contained: problems first, then
 * environment. Deliberately not JSON; a human reads it first.
 */
PD.DIAG.text = function () {
  const list = PD.DIAG.run();
  const c = PD.DIAG.counts(list);
  const lines = [];
  lines.push(`PaperDesk ${PD.VERSION} — self-check`);
  lines.push(`${c.bad} problem, ${c.warn} warning, ${c.ok} ok`);
  lines.push("");
  const order = { bad: 0, warn: 1, ok: 2 };
  for (const x of list.slice().sort((a, b) => order[a.level] - order[b.level])) {
    const mark = x.level === "bad" ? "[X]" : x.level === "warn" ? "[!]" : "[ok]";
    lines.push(`${mark} ${x.title}`);
    if (x.detail) lines.push(`     ${x.detail}`);
    if (x.fix) lines.push(`     FIX: ${x.fix}`);
  }
  lines.push("");
  lines.push("--- environment ---");
  try {
    lines.push(`feed        ${PD.Q.status} · ticks ${PD.Q.wsTicks || 0} · last ${PD.DIAG.fmtAgo(PD.DIAG.ago(PD.Q.wsLast))}`);
    lines.push(`instruments ${Object.keys(PD.Inst.loaded || {}).join(",") || "none"}`);
    lines.push(`tokens      ${PD.Q.tokenKey ? Object.keys(PD.Q.tokenKey).length : 0}`);
    lines.push(`watchlist   ${(PD.state.watchlist || []).map((w) => w.tradingsymbol).join(",") || "empty"}`);
    lines.push(`positions   ${Object.values(PD.state.positions || {}).filter((p) => p.qty).length}`);
    lines.push(`readonly    ${PD.readonly}`);
    lines.push(`replay      ${PD.R && PD.R.active ? "ACTIVE" : "off"}`);
    lines.push(`ist         ${PD.istClock()}`);
    lines.push(`paints      ${JSON.stringify(PD.paintStats)}`);
  } catch (e) {
    lines.push("environment dump failed: " + e.message);
  }
  return lines.join("\n");
};

/** Pull the chart beacon + storage size in; called on a slow timer by the UI. */
PD.DIAG.refreshAsync = async function () {
  try {
    const got = await chrome.storage.local.get(PD.DIAG.BEACON_KEY);
    PD.DIAG._beacon = got[PD.DIAG.BEACON_KEY] || null;
  } catch (e) { /* ignore */ }
  try {
    if (chrome.storage.local.getBytesInUse) {
      PD.DIAG._storageBytes = await chrome.storage.local.getBytesInUse(null);
    }
  } catch (e) { /* ignore */ }
};
