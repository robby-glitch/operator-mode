/* PaperDesk — Stats tab: turns the trade log into feedback.
 * Round trips are reconstructed from fills; every figure is net of charges.
 * Charts are plain inline SVG on the panel's dark surface. Single-series
 * marks use the panel's accent; profit/loss polarity uses the up/down pair
 * (validated for CVD separation against this surface).
 */

PD.S = {};

/**
 * Rebuild closed round trips from the fill log.
 * A round trip = one excursion of a position away from flat and back.
 * Net = realised P&L minus ALL charges paid during the excursion (both legs).
 */
PD.S.roundTrips = function () {
  const fills = PD.state.trades.slice().reverse(); // oldest first
  const open = {};  // key -> {qty, entryTs, side, charges, realized, symbol...}
  const trips = [];

  for (const t of fills) {
    const key = `${t.exchange}:${t.tradingsymbol}:${t.product}`;
    let s = open[key];
    if (!s) {
      s = open[key] = {
        key, exchange: t.exchange, tradingsymbol: t.tradingsymbol,
        segment: t.segment, product: t.product,
        qty: 0, entryTs: t.ts, entrySide: t.side,
        charges: 0, realized: 0, fills: 0, maxQty: 0,
      };
    }
    s.qty += (t.side === "BUY" ? 1 : -1) * t.qty;
    s.charges += t.charges || 0;
    s.realized += t.realized || 0;
    s.fills++;
    s.maxQty = Math.max(s.maxQty, Math.abs(s.qty));
    // Journal fields: first fill that carries them wins (usually the entry).
    if (!s.setup && t.setup) s.setup = t.setup;
    if (!s.note && t.note) s.note = t.note;
    if (s.zEntry == null && typeof t.zEntry === "number") s.zEntry = t.zEntry;
    if (typeof t.mfePts === "number") s.mfePts = t.mfePts;
    if (typeof t.maePts === "number") s.maePts = t.maePts;
    if (s.qty === 0) {
      // Post-trade edits from the Stats tab override whatever the pad recorded.
      const edit = (PD.state.journal || {})[t.id] || {};
      trips.push({
        exitTradeId: t.id,
        exchange: s.exchange, tradingsymbol: s.tradingsymbol,
        segment: s.segment, product: s.product,
        side: s.entrySide, qty: s.maxQty,
        entryTs: s.entryTs, exitTs: t.ts,
        holdMs: t.ts - s.entryTs,
        gross: PD.round2(s.realized),
        charges: PD.round2(s.charges),
        net: PD.round2(s.realized - s.charges),
        fills: s.fills,
        setup: edit.setup !== undefined ? edit.setup : s.setup || "",
        note: edit.note !== undefined ? edit.note : s.note || "",
        zEntry: s.zEntry == null ? null : s.zEntry,
        mfePts: typeof s.mfePts === "number" ? s.mfePts : null,
        maePts: typeof s.maePts === "number" ? s.maePts : null,
      });
      delete open[key];
    }
  }
  return trips;
};

PD.S.summary = function (trips) {
  const start = PD.num(PD.state.settings.startingCapital, 100000);
  const wins = trips.filter((t) => t.net > 0);
  const losses = trips.filter((t) => t.net <= 0);
  const grossWin = wins.reduce((a, t) => a + t.net, 0);
  const grossLoss = -losses.reduce((a, t) => a + t.net, 0);

  // Equity curve over closed trips + max drawdown.
  let eq = start, peak = start, maxDD = 0;
  const curve = [{ i: 0, eq: start, ts: PD.state.createdAt }];
  trips.forEach((t, i) => {
    eq += t.net;
    peak = Math.max(peak, eq);
    maxDD = Math.max(maxDD, peak - eq);
    curve.push({ i: i + 1, eq: PD.round2(eq), ts: t.exitTs, trip: t });
  });

  // Net P&L by hour of exit (IST-relative to the user's clock is fine here —
  // exits happen on this machine's clock).
  const byHour = {};
  for (const t of trips) {
    const h = new Date(t.exitTs).getHours();
    byHour[h] = PD.round2((byHour[h] || 0) + t.net);
  }

  const bySymbol = {};
  for (const t of trips) {
    const k = t.tradingsymbol;
    const b = (bySymbol[k] = bySymbol[k] || { symbol: k, trips: 0, wins: 0, net: 0, charges: 0 });
    b.trips++;
    if (t.net > 0) b.wins++;
    b.net = PD.round2(b.net + t.net);
    b.charges = PD.round2(b.charges + t.charges);
  }

  // The journal payoff: performance by setup, so "which of my setups actually
  // makes money" is a table, not a feeling.
  const bySetup = {};
  for (const t of trips) {
    const k = t.setup || "(untagged)";
    const b = (bySetup[k] = bySetup[k] || { setup: k, trips: 0, wins: 0, net: 0 });
    b.trips++;
    if (t.net > 0) b.wins++;
    b.net = PD.round2(b.net + t.net);
  }
  for (const b of Object.values(bySetup)) b.expectancy = PD.round2(b.net / b.trips);

  return {
    n: trips.length,
    winRate: trips.length ? (wins.length / trips.length) * 100 : 0,
    avgWin: wins.length ? grossWin / wins.length : 0,
    avgLoss: losses.length ? grossLoss / losses.length : 0,
    expectancy: trips.length ? trips.reduce((a, t) => a + t.net, 0) / trips.length : 0,
    profitFactor: grossLoss > 0 ? grossWin / grossLoss : wins.length ? Infinity : 0,
    totalNet: PD.round2(trips.reduce((a, t) => a + t.net, 0)),
    totalCharges: PD.round2(trips.reduce((a, t) => a + t.charges, 0)),
    maxDD: PD.round2(maxDD),
    curve, byHour, bySymbol, bySetup,
    avgHoldMin: trips.length ? trips.reduce((a, t) => a + t.holdMs, 0) / trips.length / 60000 : 0,
  };
};

/* ---------- SVG helpers ---------- */

const SVG_W = 380, SVG_H = 120, PAD_L = 8, PAD_R = 8, PAD_T = 10, PAD_B = 14;

PD.S.equityCurveSVG = function (curve) {
  if (curve.length < 2) return `<div class="pd-empty">Complete a round trip to start the curve.</div>`;
  const eqs = curve.map((c) => c.eq);
  const lo = Math.min(...eqs), hi = Math.max(...eqs);
  const span = hi - lo || 1;
  const x = (i) => PAD_L + (i / (curve.length - 1)) * (SVG_W - PAD_L - PAD_R);
  const y = (v) => PAD_T + (1 - (v - lo) / span) * (SVG_H - PAD_T - PAD_B);
  const pts = curve.map((c, i) => `${x(i).toFixed(1)},${y(c.eq).toFixed(1)}`).join(" ");
  const start = curve[0].eq;
  const startY = y(PD.clamp(start, lo, hi));
  const last = curve[curve.length - 1];
  const lastUp = last.eq >= start;

  // Hover targets: one invisible fat circle per point with a tooltip.
  const dots = curve
    .map((c, i) => {
      const label = i === 0
        ? `Start · ₹${PD.inr(c.eq)}`
        : `Trade ${i} · ${PD.esc(c.trip.tradingsymbol)} · ${c.trip.net >= 0 ? "+" : ""}${PD.inr(c.trip.net)} → ₹${PD.inr(c.eq)}`;
      return `<circle cx="${x(i).toFixed(1)}" cy="${y(c.eq).toFixed(1)}" r="7" fill="transparent">
        <title>${label}</title></circle>`;
    })
    .join("");

  return `<svg viewBox="0 0 ${SVG_W} ${SVG_H}" style="width:100%;display:block" role="img" aria-label="Equity curve over ${curve.length - 1} closed trades">
    <line x1="${PAD_L}" y1="${startY.toFixed(1)}" x2="${SVG_W - PAD_R}" y2="${startY.toFixed(1)}" stroke="#2e3846" stroke-dasharray="3 3" stroke-width="1"/>
    <polyline points="${pts}" fill="none" stroke="${lastUp ? "#26a69a" : "#ef5350"}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>
    <circle cx="${x(curve.length - 1).toFixed(1)}" cy="${y(last.eq).toFixed(1)}" r="3" fill="${lastUp ? "#26a69a" : "#ef5350"}" stroke="#14181f" stroke-width="2"/>
    <text x="${SVG_W - PAD_R}" y="${(y(last.eq) - 6).toFixed(1)}" text-anchor="end" fill="#9aa8ba" font-size="9" font-family="inherit">₹${PD.inr(last.eq, 0)}</text>
    ${dots}
  </svg>`;
};

PD.S.hourBarsSVG = function (byHour) {
  const hours = Object.keys(byHour).map(Number).sort((a, b) => a - b);
  if (!hours.length) return "";
  const vals = hours.map((h) => byHour[h]);
  const maxAbs = Math.max(...vals.map(Math.abs)) || 1;
  const zero = SVG_H / 2;
  const bw = Math.min(26, (SVG_W - PAD_L - PAD_R) / hours.length - 2);
  const bars = hours
    .map((h, i) => {
      const v = byHour[h];
      const bh = (Math.abs(v) / maxAbs) * (SVG_H / 2 - PAD_T);
      const bx = PAD_L + i * ((SVG_W - PAD_L - PAD_R) / hours.length) + 1;
      const by = v >= 0 ? zero - bh : zero;
      return `<g>
        <rect x="${bx.toFixed(1)}" y="${by.toFixed(1)}" width="${bw.toFixed(1)}" height="${Math.max(1, bh).toFixed(1)}"
          rx="2" fill="${v >= 0 ? "#26a69a" : "#ef5350"}">
          <title>${String(h).padStart(2, "0")}:00 · ${v >= 0 ? "+" : ""}${PD.inr(v)}</title>
        </rect>
        <text x="${(bx + bw / 2).toFixed(1)}" y="${SVG_H - 3}" text-anchor="middle" fill="#6b7a8d" font-size="8" font-family="inherit">${h}</text>
      </g>`;
    })
    .join("");
  return `<svg viewBox="0 0 ${SVG_W} ${SVG_H}" style="width:100%;display:block" role="img" aria-label="Net P&L by hour of day">
    <line x1="${PAD_L}" y1="${zero}" x2="${SVG_W - PAD_R}" y2="${zero}" stroke="#2e3846" stroke-width="1"/>
    ${bars}
  </svg>`;
};

/* ---------- render ---------- */

PD.S.render = function (el) {
  const trips = PD.S.roundTrips();
  if (!trips.length) {
    el.innerHTML = `<div class="pd-empty">No completed round trips yet.<br><br>
      Stats appear once you've opened and fully closed a position.<br>
      Every figure here is net of charges.</div>`;
    return;
  }
  const s = PD.S.summary(trips);
  const pf = s.profitFactor === Infinity ? "∞" : s.profitFactor.toFixed(2);

  const symRows = Object.values(s.bySymbol)
    .sort((a, b) => b.net - a.net)
    .map(
      (b) => `<tr>
        <td>${PD.esc(b.symbol)}</td>
        <td>${b.trips}</td>
        <td>${((b.wins / b.trips) * 100).toFixed(0)}%</td>
        <td class="down">${PD.inr(b.charges)}</td>
        <td class="${b.net >= 0 ? "up" : "down"}">${b.net >= 0 ? "+" : ""}${PD.inr(b.net)}</td>
      </tr>`
    )
    .join("");

  const recent = trips.slice(-8).reverse()
    .map(
      (t) => `<div class="pd-row" data-jid="${PD.esc(t.exitTradeId)}" style="cursor:pointer" title="Click to edit the setup / note for this trade">
      <div class="col grow">
        <div class="pd-sym"><span class="pd-tag ${t.side}">${t.side}</span> ${PD.esc(t.tradingsymbol)}${
        t.setup ? ` <span class="pd-tag" style="background:#2b3a2e;color:#9ed3a0">${PD.esc(t.setup)}</span>` : ""
      }</div>
        <div class="pd-sub">${PD.dateStr(t.exitTs)} · qty ${t.qty} · held ${
        t.holdMs < 3600000 ? Math.max(1, Math.round(t.holdMs / 60000)) + "m" : (t.holdMs / 3600000).toFixed(1) + "h"
      } · chg ${PD.inr(t.charges)}${
        t.mfePts != null ? ` · peak +${t.mfePts} / worst −${t.maePts}` : ""
      }${
        t.zEntry != null ? ` · entered ${t.zEntry >= 0 ? "+" : ""}${t.zEntry.toFixed(1)}σ` : ""
      }${t.note ? " · " + PD.esc(t.note.slice(0, 60)) : ""}</div>
      </div>
      <div class="col pd-right">
        <div class="pd-ltp ${t.net >= 0 ? "up" : "down"}">${t.net >= 0 ? "+" : ""}${PD.inr(t.net)}</div>
      </div>
    </div>`
    )
    .join("");

  const setupRows = Object.values(s.bySetup)
    .sort((a, b) => b.net - a.net)
    .map(
      (b) => `<tr>
        <td>${PD.esc(b.setup)}</td>
        <td>${b.trips}</td>
        <td>${((b.wins / b.trips) * 100).toFixed(0)}%</td>
        <td class="${b.expectancy >= 0 ? "up" : "down"}">${PD.inr(b.expectancy)}</td>
        <td class="${b.net >= 0 ? "up" : "down"}">${b.net >= 0 ? "+" : ""}${PD.inr(b.net)}</td>
      </tr>`
    )
    .join("");

  el.innerHTML = `
    <div class="pd-strip">
      <div class="pd-cell"><div class="k">Trades</div><div class="v">${s.n}</div></div>
      <div class="pd-cell"><div class="k">Win rate</div><div class="v">${s.winRate.toFixed(0)}%</div></div>
      <div class="pd-cell"><div class="k">Expectancy</div><div class="v ${s.expectancy >= 0 ? "up" : "down"}">${PD.inr(s.expectancy)}</div></div>
      <div class="pd-cell"><div class="k">Net P&amp;L</div><div class="v ${s.totalNet >= 0 ? "up" : "down"}">${PD.inr(s.totalNet)}</div></div>
    </div>
    <div class="pd-strip">
      <div class="pd-cell"><div class="k">Avg win</div><div class="v up">${PD.inr(s.avgWin)}</div></div>
      <div class="pd-cell"><div class="k">Avg loss</div><div class="v down">${PD.inr(s.avgLoss)}</div></div>
      <div class="pd-cell"><div class="k">Profit factor</div><div class="v">${pf}</div></div>
      <div class="pd-cell"><div class="k">Max drawdown</div><div class="v down">${PD.inr(s.maxDD)}</div></div>
    </div>

    <div class="pd-sec"><h4>Equity curve — closed trades</h4>${PD.S.equityCurveSVG(s.curve)}</div>
    <div class="pd-sec"><h4>Net P&amp;L by hour of exit</h4>${PD.S.hourBarsSVG(s.byHour)}</div>

    <div class="pd-sec">
      <h4>By setup — your journal, scored</h4>
      <table class="pd-tbl">
        <thead><tr><th>Setup</th><th>Trips</th><th>Win%</th><th>Expectancy</th><th>Net</th></tr></thead>
        <tbody>${setupRows}</tbody>
      </table>
      ${Object.keys(s.bySetup).length === 1 && s.bySetup["(untagged)"]
        ? `<div class="pd-sub dim" style="padding:6px 2px">Tag your entries in the order pad ("Setup" field) and this table starts telling you which setups earn and which ones cost you.</div>`
        : ""}
    </div>

    <div class="pd-sec">
      <h4>By instrument</h4>
      <table class="pd-tbl">
        <thead><tr><th>Symbol</th><th>Trips</th><th>Win%</th><th>Charges</th><th>Net</th></tr></thead>
        <tbody>${symRows}</tbody>
      </table>
    </div>

    <div class="pd-sec"><h4>Recent round trips</h4>${recent}</div>

    <div class="pd-note dim">
      Charges have cost you <b class="down">${PD.inr(s.totalCharges)}</b> across ${s.n} round trips
      (avg hold ${s.avgHoldMin < 90 ? s.avgHoldMin.toFixed(0) + "m" : (s.avgHoldMin / 60).toFixed(1) + "h"}).
      A strategy that only wins before costs isn't winning.${(() => {
        const withMfe = trips.filter((t) => t.mfePts > 0 && t.qty > 0);
        if (withMfe.length < 2) return "";
        const cap = withMfe.reduce((a, t) => a + Math.min(1, Math.max(-1, (t.gross / t.qty) / t.mfePts)), 0) / withMfe.length;
        return ` Har trade ke best point (peak move) ka average sirf <b>${(cap * 100).toFixed(0)}%</b> hi aapne banked kiya — baaki profit exit se pehle wapas chala gaya. Trailing pe kaam karo.`;
      })()}
    </div>`;

  // Click a recent trip to add or fix its setup / note after the fact —
  // half of good journaling happens once the trade is over.
  //
  // 1.18.0: this used two chained window.prompt() dialogs. Native prompts are a
  // jarring break in an otherwise carefully-styled shadow-DOM panel, they can't
  // be styled or made Hinglish-consistent, they block the whole page (so ticks
  // queue up behind them), a page CSP or Chrome's "prevent additional dialogs"
  // can suppress them outright, and cancelling the SECOND one silently threw
  // away the first answer. Replaced with a real in-panel editor.
  el.querySelectorAll("[data-jid]").forEach((row) => {
    row.addEventListener("click", () => {
      const id = row.dataset.jid;
      const trip = trips.find((t) => t.exitTradeId === id);
      if (trip) PD.S.openJournal(trip, () => PD.S.render(el));
    });
  });
};

/** In-panel journal editor for a completed round trip. */
PD.S.openJournal = function (trip, onSaved) {
  const U = PD.UI;
  if (!U || !U.$) return;
  const card = U.$("#pd-card");
  if (!card) return;

  const known = U.knownSetups ? U.knownSetups() : [];
  card.innerHTML = `
    <div class="pd-card-head">
      <div style="flex:1;min-width:0">
        <div class="pd-sym" style="font-size:12px">${PD.esc(trip.tradingsymbol)}</div>
        <div class="pd-sub">${PD.dateStr(trip.exitTs)} · qty ${trip.qty} ·
          <span class="${trip.net >= 0 ? "up" : "down"}">${trip.net >= 0 ? "+" : ""}${PD.inr(trip.net)}</span>
          ${trip.zEntry != null ? ` · entered ${trip.zEntry >= 0 ? "+" : ""}${trip.zEntry.toFixed(1)}σ` : ""}</div>
      </div>
      <button class="pd-iconbtn" id="pd-jr-x">&times;</button>
    </div>
    <div class="pd-card-body pd-jrnl">
      <div class="pd-field">
        <label>Setup</label>
        <input class="pd-input" id="pd-jr-setup" list="pd-jr-list" maxlength="40"
               value="${PD.esc(trip.setup || "")}" placeholder="e.g. Band rotation, Coil &amp; blast" autocomplete="off">
        <datalist id="pd-jr-list">${known.map((s) => `<option value="${PD.esc(s)}">`).join("")}</datalist>
      </div>
      <div class="pd-field">
        <label>Kya hua / kya seekha?</label>
        <textarea id="pd-jr-note" maxlength="400"
          placeholder="Plan follow kiya? Zone ke andar the? Jaldi nikal gaye?">${PD.esc(trip.note || "")}</textarea>
      </div>
      <div class="pd-note dim">Ye note Stats ke "By setup" table me jaata hai — wahi batata hai kaunsa setup kama raha hai aur kaunsa kha raha hai.</div>
    </div>
    <div class="pd-card-foot">
      <button class="pd-btn ghost" id="pd-jr-cancel" style="flex:0 0 auto">Cancel</button>
      <button class="pd-btn buy" id="pd-jr-save">Save</button>
    </div>`;

  const close = () => U.closePad();
  U.$("#pd-jr-x").addEventListener("click", close);
  U.$("#pd-jr-cancel").addEventListener("click", close);
  U.$("#pd-jr-save").addEventListener("click", () => {
    // Both fields are read together, so cancelling can no longer discard a
    // half-finished entry the way the chained prompts did.
    PD.state.journal = PD.state.journal || {};
    PD.state.journal[trip.exitTradeId] = {
      setup: String(U.$("#pd-jr-setup").value || "").trim().slice(0, 40),
      note: String(U.$("#pd-jr-note").value || "").trim().slice(0, 400),
    };
    PD.save();
    close();
    if (typeof onSaved === "function") onSaved();
    U.toast("Journal update ho gaya", "good");
  });

  U.$("#pd-modal").classList.add("open");
  const f = U.$("#pd-jr-setup");
  if (f && f.focus) f.focus();
};
