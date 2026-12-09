/* PaperDesk — multi-leg options strategy builder.
 * Build a basket of option/future legs, see the expiry payoff and margin
 * before placing, then place all legs as one action. For defined-risk
 * structures (max loss bounded), margin is the max loss — the same benefit a
 * real basket gets, approximated.
 */

PD.ST = { legs: [] };

/* ---------- payoff math ---------- */

/** Value of one leg at underlying S on expiry, per unit. */
PD.ST.legPayoffAt = function (leg, S) {
  const dir = leg.side === "BUY" ? 1 : -1;
  let intrinsic;
  if (leg.kind === "CE") intrinsic = Math.max(0, S - leg.strike);
  else if (leg.kind === "PE") intrinsic = Math.max(0, leg.strike - S);
  else intrinsic = S; // future: value moves 1:1
  const basis = leg.kind === "FUT" ? leg.price : leg.price; // entry premium / entry price
  return dir * (intrinsic - basis);
};

/** Net P&L of the whole basket at underlying S on expiry. */
PD.ST.payoffAt = function (legs, S) {
  return legs.reduce((a, l) => a + PD.ST.legPayoffAt(l, S) * l.qty, 0);
};

/** Scan the payoff over a range: min, max, breakevens. */
PD.ST.analyse = function (legs) {
  const strikes = legs.filter((l) => l.strike > 0).map((l) => l.strike);
  const prices = legs.map((l) => l.price).filter((p) => p > 0);
  const center = strikes.length
    ? strikes.reduce((a, b) => a + b, 0) / strikes.length
    : prices.length ? prices[0] : 100;
  // Window the chart to the structure: a 100-point spread on a 24,500 index
  // compressed into a ±15% range reads as a vertical cliff.
  let lo, hi;
  if (strikes.length) {
    const minK = Math.min(...strikes), maxK = Math.max(...strikes);
    const span = Math.max(maxK - minK, center * 0.02);
    lo = Math.max(0, minK - 2.5 * span);
    hi = maxK + 2.5 * span;
  } else {
    lo = Math.max(0, center * 0.9);
    hi = center * 1.1;
  }
  const steps = 240;

  let minP = Infinity, maxP = -Infinity;
  const pts = [];
  let prev = null;
  const breakevens = [];
  for (let i = 0; i <= steps; i++) {
    const S = lo + ((hi - lo) * i) / steps;
    const p = PD.ST.payoffAt(legs, S);
    pts.push({ S, p });
    minP = Math.min(minP, p);
    maxP = Math.max(maxP, p);
    if (prev && Math.sign(prev.p) !== Math.sign(p) && prev.p !== p) {
      breakevens.push(prev.S + ((0 - prev.p) * (S - prev.S)) / (p - prev.p));
    }
    prev = { S, p };
  }

  // Check the tails: if payoff keeps falling at either edge, risk is unbounded.
  const leftSlope = pts[1].p - pts[0].p;
  const rightSlope = pts[steps].p - pts[steps - 1].p;
  const unboundedLoss =
    (leftSlope > 0 && pts[0].p === minP && minP < 0 && Math.abs(leftSlope) > 1e-9 && pts[0].p < pts[2].p - 1e-9) ||
    (rightSlope < 0 && pts[steps].p === minP);
  // Simpler, robust test: loss still decreasing at the edges.
  const fallingLeft = pts[0].p < pts[1].p - 1e-9 && pts[0].p < 0;
  const fallingRight = pts[steps].p < pts[steps - 1].p - 1e-9 && pts[steps].p < 0;
  const bounded = !(fallingLeft || fallingRight) && legs.every((l) => l.kind !== "FUT");

  const netPremium = legs.reduce(
    (a, l) => a + (l.side === "BUY" ? -1 : 1) * (l.kind === "FUT" ? 0 : l.price) * l.qty,
    0
  );

  return {
    pts, lo, hi,
    minP: PD.round2(minP), maxP: PD.round2(maxP),
    breakevens: breakevens.map((b) => PD.round2(b)),
    bounded,
    netPremium: PD.round2(netPremium),
  };
};

/** Margin for the basket: max loss for defined-risk, else sum of leg margins. */
PD.ST.margin = function (legs, analysis) {
  const perLeg = legs.reduce((a, l) => {
    return a + PD.marginFor({
      segment: l.kind === "FUT" ? PD.SEGMENTS.FUT : PD.SEGMENTS.OPT,
      product: "NRML",
      side: l.side,
      price: l.price,
      qty: l.qty,
      underlyingPrice: l.strike || 0,
    });
  }, 0);
  if (analysis.bounded && analysis.minP < 0) {
    // Defined risk: block max loss (plus a small buffer), like a real basket.
    return { margin: PD.round2(Math.min(perLeg, -analysis.minP * 1.05)), perLeg: PD.round2(perLeg), benefit: true };
  }
  if (analysis.bounded && analysis.minP >= 0) {
    // Theoretically riskless (e.g. box) — block a token amount.
    return { margin: PD.round2(Math.min(perLeg, 0.02 * legs.reduce((a, l) => a + l.strike * l.qty, 0))), perLeg: PD.round2(perLeg), benefit: true };
  }
  return { margin: PD.round2(perLeg), perLeg: PD.round2(perLeg), benefit: false };
};

/* ---------- payoff SVG ---------- */

PD.ST.payoffSVG = function (analysis) {
  const W = 380, H = 150, L = 10, R = 10, T = 12, B = 18;
  const { pts, lo, hi, minP, maxP, breakevens } = analysis;
  const span = maxP - minP || 1;
  const x = (S) => L + ((S - lo) / (hi - lo)) * (W - L - R);
  const y = (p) => T + (1 - (p - minP) / span) * (H - T - B);
  const zeroY = y(0);

  // Split the polyline into profit (above zero) and loss segments for polarity
  // color, with the zero line as the visual baseline.
  const path = pts.map((pt, i) => `${i ? "L" : "M"}${x(pt.S).toFixed(1)},${y(pt.p).toFixed(1)}`).join("");
  const beMarks = breakevens
    .map(
      (b) => `<line x1="${x(b).toFixed(1)}" y1="${T}" x2="${x(b).toFixed(1)}" y2="${H - B}" stroke="#6b7a8d" stroke-dasharray="2 3" stroke-width="1"/>
      <text x="${x(b).toFixed(1)}" y="${H - 5}" text-anchor="middle" fill="#9aa8ba" font-size="8" font-family="inherit">${PD.inr(b, 0)}</text>`
    )
    .join("");

  // Fill above/below zero with translucent polarity color.
  const areaTop = `M${L},${zeroY.toFixed(1)} ` + pts.map((pt) => `L${x(pt.S).toFixed(1)},${Math.min(zeroY, y(pt.p)).toFixed(1)}`).join(" ") + ` L${W - R},${zeroY.toFixed(1)} Z`;
  const areaBot = `M${L},${zeroY.toFixed(1)} ` + pts.map((pt) => `L${x(pt.S).toFixed(1)},${Math.max(zeroY, y(pt.p)).toFixed(1)}`).join(" ") + ` L${W - R},${zeroY.toFixed(1)} Z`;

  return `<svg viewBox="0 0 ${W} ${H}" style="width:100%;display:block" role="img" aria-label="Payoff at expiry">
    <path d="${areaTop}" fill="#26a69a" opacity="0.12"/>
    <path d="${areaBot}" fill="#ef5350" opacity="0.12"/>
    <line x1="${L}" y1="${zeroY.toFixed(1)}" x2="${W - R}" y2="${zeroY.toFixed(1)}" stroke="#2e3846" stroke-width="1"/>
    ${beMarks}
    <path d="${path}" fill="none" stroke="#4184f3" stroke-width="2" stroke-linejoin="round"/>
    <text x="${L + 2}" y="${T + 2}" fill="#26a69a" font-size="8.5" font-family="inherit" dominant-baseline="hanging">max +${PD.inr(maxP, 0)}</text>
    <text x="${L + 2}" y="${H - B - 4}" fill="#ef5350" font-size="8.5" font-family="inherit">${analysis.bounded ? "max −" + PD.inr(Math.abs(minP), 0) : "UNLIMITED RISK"}</text>
  </svg>`;
};

/* ---------- UI ---------- */

var UST = PD.ST;

UST.open = function () {
  UST.legs = [];
  UST.paint();
  PD.UI.$("#pd-modal").classList.add("open");
};

UST.legFromInstrument = function (inst, side) {
  const kind =
    inst.instrument_type === "CE" || /CE$/.test(inst.tradingsymbol) ? "CE"
    : inst.instrument_type === "PE" || /PE$/.test(inst.tradingsymbol) ? "PE"
    : "FUT";
  const q = PD.Q.get(`${inst.exchange}:${inst.tradingsymbol}`);
  return {
    exchange: inst.exchange,
    tradingsymbol: inst.tradingsymbol,
    kind,
    strike: PD.num(inst.strike),
    lotSize: Math.max(1, PD.num(inst.lot_size, 1)),
    lots: 1,
    qty: Math.max(1, PD.num(inst.lot_size, 1)),
    side: side || "BUY",
    price: q ? q.ltp : 0,
    expiry: inst.expiry || "",
  };
};

UST.paint = function () {
  const U = PD.UI;
  const card = U.$("#pd-card");
  const legs = UST.legs;

  let analysisBlock = `<div class="pd-empty">Add legs to see the payoff.</div>`;
  let footBtn = "";
  if (legs.length) {
    const priced = legs.every((l) => l.price > 0);
    if (!priced) {
      analysisBlock = `<div class="pd-empty">Waiting for prices on all legs…</div>`;
    } else {
      const a = PD.ST.analyse(legs);
      const m = PD.ST.margin(legs, a);
      const fees = legs.reduce((acc, l) => acc + PD.computeCharges({
        segment: l.kind === "FUT" ? PD.SEGMENTS.FUT : PD.SEGMENTS.OPT,
        product: "NRML", side: l.side, price: l.price, qty: l.qty,
      }).total, 0);
      analysisBlock = `
        ${PD.ST.payoffSVG(a)}
        <div class="pd-note" style="margin-top:8px">
          <div>Net premium <span class="r ${a.netPremium >= 0 ? "up" : "down"}">${a.netPremium >= 0 ? "+" : ""}${PD.inr(a.netPremium)} ${a.netPremium >= 0 ? "credit" : "debit"}</span></div>
          <div>Margin ${m.benefit ? "(basket benefit)" : ""} <span class="r">${PD.inr(m.margin)}</span></div>
          ${m.benefit ? `<div class="dim">vs ${PD.inr(m.perLeg)} leg-by-leg</div>` : ""}
          <div>Est. charges <span class="r down">${PD.inr(fees)}</span></div>
          ${a.breakevens.length ? `<div class="dim">Breakeven ${a.breakevens.map((b) => PD.inr(b, 0)).join(" · ")}</div>` : ""}
          ${!a.bounded ? `<div style="color:#f0c674">Risk is unbounded — margin blocked leg-by-leg.</div>` : ""}
        </div>`;
      footBtn = `<button class="pd-btn buy" id="st-go">Place ${legs.length} leg${legs.length > 1 ? "s" : ""}</button>`;
    }
  }

  card.innerHTML = `
    <div class="pd-card-head">
      <div style="flex:1">
        <div class="pd-sym" style="font-size:12px">Strategy builder</div>
        <div class="pd-sub">Multi-leg basket · sell legs are placed first, like a real basket</div>
      </div>
      <button class="pd-iconbtn" id="st-x">&times;</button>
    </div>
    <div class="pd-card-body">
      <div class="pd-searchwrap">
        <input class="pd-input" id="st-search" placeholder="Add a leg — e.g. NIFTY25AUG24500CE" autocomplete="off" spellcheck="false">
        <div class="pd-results" id="st-results"></div>
      </div>
      <div id="st-legs">${legs
        .map(
          (l, i) => `<div class="pd-row" data-i="${i}">
          <div class="col grow">
            <div class="pd-sym"><span class="pd-tag ${l.side}">${l.side}</span> ${PD.esc(l.tradingsymbol)}</div>
            <div class="pd-sub">${l.kind}${l.strike ? " " + PD.inr(l.strike, 0) : ""} · ltp ${l.price ? PD.inr(l.price) : "—"} · lot ${l.lotSize}</div>
          </div>
          <div class="col" style="display:flex;gap:4px;align-items:center">
            <button class="pd-btn ghost" data-a="side">${l.side === "BUY" ? "→SELL" : "→BUY"}</button>
            <input class="pd-input" style="width:44px;padding:3px 5px" type="number" min="1" step="1" value="${l.lots}" data-a="lots" title="lots">
            <button class="pd-btn ghost" data-a="del">&times;</button>
          </div>
        </div>`
        )
        .join("")}</div>
      <div class="pd-sec" style="margin-top:10px">${analysisBlock}</div>
      <div class="pd-err" id="st-err"></div>
    </div>
    <div class="pd-card-foot">
      <button class="pd-btn ghost" id="st-cancel" style="flex:0 0 auto">Close</button>
      ${footBtn}
    </div>`;

  U.$("#st-x").addEventListener("click", UST.close);
  U.$("#st-cancel").addEventListener("click", UST.close);
  const go = U.$("#st-go");
  if (go) go.addEventListener("click", UST.place);

  const si = U.$("#st-search");
  si.addEventListener("input", PD.debounce(async () => {
    const box = U.$("#st-results");
    const q = si.value.trim();
    if (q.length < 2) { box.innerHTML = ""; return; }
    const rows = (await PD.Inst.search(q, 20)).filter((r) => r.exchange === "NFO");
    box.innerHTML = rows.length
      ? rows.map((r, i) => `<div class="pd-res" data-i="${i}">
          <span class="sym">${PD.esc(r.tradingsymbol)}</span>
          <span class="meta">lot ${r.lot_size}</span></div>`).join("")
      : `<div class="pd-res dim">No NFO match</div>`;
    box.querySelectorAll(".pd-res[data-i]").forEach((el2) =>
      el2.addEventListener("click", () => {
        const inst = rows[+el2.dataset.i];
        PD.Q.subscribe(`${inst.exchange}:${inst.tradingsymbol}`);
        UST.legs.push(UST.legFromInstrument(inst));
        UST.paint();
      })
    );
  }, 200));

  card.querySelectorAll("#st-legs [data-a]").forEach((el2) => {
    const i = +el2.closest(".pd-row").dataset.i;
    const l = legs[i];
    if (el2.dataset.a === "side")
      el2.addEventListener("click", () => { l.side = l.side === "BUY" ? "SELL" : "BUY"; UST.paint(); });
    if (el2.dataset.a === "del")
      el2.addEventListener("click", () => { legs.splice(i, 1); UST.paint(); });
    if (el2.dataset.a === "lots")
      el2.addEventListener("change", () => {
        l.lots = Math.max(1, Math.round(PD.num(el2.value, 1)));
        l.qty = l.lots * l.lotSize;
        UST.paint();
      });
  });
};

UST.refreshPrices = function () {
  if (!PD.UI.$("#st-legs")) return;
  let changed = false;
  for (const l of UST.legs) {
    const q = PD.Q.get(`${l.exchange}:${l.tradingsymbol}`);
    if (q && Math.abs(q.ltp - l.price) > 1e-9) { l.price = q.ltp; changed = true; }
  }
  if (changed) UST.paint();
};

UST.close = function () {
  PD.UI.$("#pd-modal").classList.remove("open");
  UST.legs = [];
};

UST.place = function () {
  const legs = UST.legs.slice();
  if (!legs.length) return;
  // Sells first: real baskets do this so credit legs fund the margin.
  legs.sort((a, b) => (a.side === "SELL" ? -1 : 1) - (b.side === "SELL" ? -1 : 1));

  const a = PD.ST.analyse(legs);
  const m = PD.ST.margin(legs, a);
  const placed = [];
  for (const l of legs) {
    const o = PD.E.place({
      exchange: l.exchange, tradingsymbol: l.tradingsymbol,
      segment: l.kind === "FUT" ? PD.SEGMENTS.FUT : PD.SEGMENTS.OPT,
      product: "NRML", side: l.side, type: "MARKET",
      qty: l.qty, lotSize: l.lotSize,
      underlyingPrice: l.strike || 0,
      tag: "strategy",
    });
    if (o.status !== "COMPLETE") {
      PD.UI.$("#st-err").textContent = `${l.tradingsymbol}: ${o.message || o.status} — remaining legs not placed`;
      placed.forEach((k) => PD.E.exit(k, { tag: "strategy-rollback" }));
      if (placed.length) PD.UI.toast("Basket failed — filled legs were exited", "err");
      return;
    }
    placed.push(PD.posKey(o));
  }

  // Apply the basket margin benefit: release the excess the per-leg fills blocked.
  if (m.benefit && m.perLeg > m.margin) {
    let blocked = 0;
    const ps = placed.map((k) => PD.state.positions[k]).filter(Boolean);
    ps.forEach((p) => (blocked += p.marginBlocked));
    if (blocked > m.margin) {
      const scale = m.margin / blocked;
      ps.forEach((p) => {
        const release = p.marginBlocked * (1 - scale);
        p.marginBlocked = PD.round2(p.marginBlocked - release);
        p.marginPerUnit = p.qty ? p.marginBlocked / Math.abs(p.qty) : 0;
        PD.state.cash = PD.round2(PD.state.cash + release);
      });
      PD.save();
      PD.emit("positions");
    }
  }

  UST.close();
  PD.UI.toast(`Strategy placed — ${legs.length} legs filled`, "good");
  PD.UI.setTab("positions");
};
