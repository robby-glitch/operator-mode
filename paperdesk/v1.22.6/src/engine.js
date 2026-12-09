/* PaperDesk — simulated matching engine.
 *
 * IMPORTANT: nothing in this file ever calls a Kite order endpoint. Orders live
 * only in chrome.storage.local. This is a practice sandbox, not a bridge to a
 * real broker.
 */

PD.E = {};

/* ---------- helpers ---------- */

PD.E.isFno = (seg) => seg === PD.SEGMENTS.FUT || seg === PD.SEGMENTS.OPT;

/* ---------- market hours (IST, independent of the user's clock zone) ---------- */

PD.E.istNow = function () {
  /* Date.now(), never `new Date()`: the session replayer virtualises
   * Date.now, but a bare `new Date()` reads the system clock underneath it —
   * which made 10:43 on a replayed Friday read as "market closed" on a real
   * Saturday evening. Every hours/expiry check flows through here. */
  const now = Date.now();
  const d = new Date(now);
  return new Date(now + (d.getTimezoneOffset() + 330) * 60000);
};

/** NSE cash + F&O session: Mon–Fri 09:15–15:30 IST. Holidays not modelled. */
PD.E.marketOpen = function () {
  if (!PD.state.settings.enforceHours) return true;
  const ist = PD.E.istNow();
  const day = ist.getDay();
  if (day === 0 || day === 6) return false;
  const mins = ist.getHours() * 60 + ist.getMinutes();
  return mins >= 555 && mins <= 930; // 09:15 .. 15:30
};

/* ---------- expiry ---------- */

PD.E._instCache = {};
PD.E.instFor = function (exchange, tradingsymbol) {
  const key = `${exchange}:${tradingsymbol}`;
  if (key in PD.E._instCache) return PD.E._instCache[key];
  let found = null;
  const rows = PD.Inst.loaded[exchange];
  if (rows) {
    const ts = String(tradingsymbol).toUpperCase();
    found = rows.find((r) => r.tradingsymbol.toUpperCase() === ts) || null;
  }
  PD.E._instCache[key] = found;
  return found;
};

/** True once the contract's expiry session is over (>= 15:30 IST on expiry day). */
PD.E.isExpired = function (exchange, tradingsymbol) {
  const inst = PD.E.instFor(exchange, tradingsymbol);
  if (!inst || !inst.expiry) return false;
  const ist = PD.E.istNow();
  const today = ist.toISOString().slice(0, 10);
  if (inst.expiry < today) return true;
  if (inst.expiry > today) return false;
  return ist.getHours() * 60 + ist.getMinutes() >= 930;
};

/**
 * Settle every F&O position whose contract has expired, at its last known
 * price, and cancel resting orders in dead contracts. A sim where expired
 * options live forever teaches nothing.
 */
PD.E.settleExpired = function () {
  let settled = 0;
  for (const p of Object.values(PD.state.positions)) {
    if (!p.qty || !PD.E.isFno(p.segment)) continue;
    if (!PD.E.isExpired(p.exchange, p.tradingsymbol)) continue;

    const q = PD.Q.get(`${p.exchange}:${p.tradingsymbol}`);
    const price = q && q.ltp > 0 ? q.ltp : p.avgPrice;
    const pnl = p.qty > 0 ? (price - p.avgPrice) * p.qty : (p.avgPrice - price) * -p.qty;

    PD.state.cash = PD.round2(PD.state.cash + p.marginBlocked + pnl);
    p.realized = PD.round2(p.realized + pnl);
    PD.state.trades.unshift({
      id: PD.uid("trd"), orderId: "expiry", ts: Date.now(),
      exchange: p.exchange, tradingsymbol: p.tradingsymbol,
      segment: p.segment, product: p.product,
      side: p.qty > 0 ? "SELL" : "BUY", qty: Math.abs(p.qty), price: PD.round2(price),
      charges: 0,
      chargeBreakdown: { brokerage: 0, stt: 0, txn: 0, sebi: 0, stamp: 0, gst: 0, dp: 0, total: 0, turnover: 0 },
      realized: PD.round2(pnl), note: "expiry settlement",
    });
    p.qty = 0; p.avgPrice = 0; p.marginBlocked = 0; p.marginPerUnit = 0;
    p.closedAt = Date.now();
    settled++;
  }

  for (const o of PD.state.orders) {
    if (o.status === "OPEN" && PD.E.isFno(o.segment) && PD.E.isExpired(o.exchange, o.tradingsymbol)) {
      o.status = "CANCELLED";
      o.message = "Contract expired";
    }
  }

  if (settled) {
    PD.save();
    PD.emit("positions");
    PD.emit("orders");
    PD.emit("notice", `${settled} expired position(s) settled at last traded price`);
  }
  return settled;
};

PD.E.slipFactor = function (side) {
  const s = PD.state.settings;
  if (!s.realistic) return 1;
  const bps = PD.num(s.slippageBps, 0) / 10000;
  return side === "BUY" ? 1 + bps : 1 - bps;
};

/** Price a market fill would get, honouring depth + slippage in realistic mode. */
PD.E.marketPrice = function (q, side) {
  if (!q) return 0;
  const s = PD.state.settings;
  let base = q.ltp;
  if (s.realistic && s.useDepth) {
    if (side === "BUY" && q.ask > 0) base = q.ask;
    if (side === "SELL" && q.bid > 0) base = q.bid;
  }
  return PD.round2(base * PD.E.slipFactor(side));
};

PD.E.positions = () => PD.state.positions;

PD.E.getPosition = function (o) {
  const key = PD.posKey(o);
  return PD.state.positions[key] || null;
};

PD.E.netQtyFor = function (exchange, tradingsymbol, product) {
  const p = PD.state.positions[`${exchange}:${tradingsymbol}:${product}`];
  return p ? p.qty : 0;
};

/* ---------- validation ---------- */

/**
 * @returns {string|null} rejection reason, or null if the order is acceptable
 */
PD.E.validate = function (o) {
  /* NOTE (1.21.0): the "another tab owns the engine" check used to live here,
   * which disabled the order pad's own button on any tab but the leader — on
   * her multichart setup, the tab she works from. Placing an order is a
   * DELIBERATE, one-off act; there is no double-fill risk in letting her do it
   * from any window, only in two tabs auto-matching resting orders. So the
   * guard moved into place() (which only the engine tab ever runs) and the
   * panel forwards the request instead — see PD.E.submit below. */
  if (PD.state.settings.paused) return "PaperDesk is paused";
  if (!o.tradingsymbol || !o.exchange) return "Pick an instrument";
  if (o.type === "MARKET" && !PD.E.marketOpen())
    return "Market closed — NSE trades 9:15–15:30 IST, Mon–Fri";
  if (PD.E.isFno(o.segment) && PD.E.isExpired(o.exchange, o.tradingsymbol))
    return "This contract has expired";
  if (!PD.PRODUCTS.includes(o.product)) return "Bad product";
  if (!PD.ORDER_TYPES.includes(o.type)) return "Bad order type";
  if (!(o.qty > 0)) return "Quantity must be positive";

  const lot = Math.max(1, PD.num(o.lotSize, 1));
  if (PD.E.isFno(o.segment) && o.qty % lot !== 0)
    return `Quantity must be a multiple of the lot size (${lot})`;

  if ((o.type === "LIMIT" || o.type === "SL") && !(o.price > 0))
    return "Limit price required";
  if ((o.type === "SL" || o.type === "SL-M") && !(o.trigger > 0))
    return "Trigger price required";

  if (o.type === "SL" || o.type === "SL-M") {
    const q = PD.Q.get(PD.instKey(o));
    const ltp = q ? q.ltp : 0;
    if (ltp > 0) {
      if (o.side === "BUY" && o.trigger <= ltp)
        return "Buy stop trigger must be above LTP";
      if (o.side === "SELL" && o.trigger >= ltp)
        return "Sell stop trigger must be below LTP";
    }
  }

  // No short delivery.
  if (o.product === "CNC" && o.side === "SELL") {
    const held = PD.E.netQtyFor(o.exchange, o.tradingsymbol, "CNC");
    if (held < o.qty)
      return `You hold ${held} — short delivery isn't allowed in CNC`;
  }

  // Funds check only when the order increases exposure.
  const net = PD.E.netQtyFor(o.exchange, o.tradingsymbol, o.product);
  const dir = o.side === "BUY" ? 1 : -1;
  const increasing = net === 0 || Math.sign(net) === dir;
  if (increasing) {
    const q = PD.Q.get(PD.instKey(o));
    const est = o.price > 0 ? o.price : q ? q.ltp : 0;
    if (est > 0) {
      const need = PD.marginFor({
        segment: o.segment,
        product: o.product,
        side: o.side,
        price: est,
        qty: o.qty,
        underlyingPrice: o.underlyingPrice,
      });
      const fees = PD.computeCharges({
        segment: o.segment, product: o.product, side: o.side,
        price: est, qty: o.qty,
      }).total;
      if (need + fees > PD.state.cash + 1e-6)
        return `Insufficient funds — needs ${PD.inr(need + fees)}, you have ${PD.inr(
          PD.state.cash
        )}`;
    }
  }
  return null;
};

/* ---------- placing ---------- */

PD.E.place = function (input) {
  /* Only the engine tab writes account state. A follower must go through
   * PD.E.submit(), which forwards the request to whichever tab holds the lock. */
  if (PD.readonly) {
    return { id: PD.uid("ord"), ts: Date.now(), status: "REJECTED",
             side: input && input.side, qty: input && input.qty,
             tradingsymbol: input && input.tradingsymbol,
             message: "ye tab engine nahi chala raha — request forward karo (PD.E.submit)" };
  }
  const o = {
    id: PD.uid("ord"),
    ts: Date.now(),
    exchange: input.exchange,
    tradingsymbol: input.tradingsymbol,
    segment: input.segment,
    product: input.product,
    side: input.side,
    type: input.type,
    qty: PD.num(input.qty),
    lotSize: Math.max(1, PD.num(input.lotSize, 1)),
    price: PD.num(input.price),
    trigger: PD.num(input.trigger),
    target: PD.num(input.target),      // plan target (optional, for R:R zones)
    underlyingPrice: PD.num(input.underlyingPrice),
    status: "OPEN",
    filledQty: 0,
    avgPrice: 0,
    charges: 0,
    triggered: input.type === "MARKET" || input.type === "LIMIT",
    message: "",
    tag: input.tag || "",          // internal markers: exit / auto-square-off / strategy
    setup: String(input.setup || "").trim().slice(0, 40),  // the user's setup name
    note: String(input.note || "").trim().slice(0, 400),   // why they took it
    zEntry: typeof input.zEntry === "number" && isFinite(input.zEntry) ? input.zEntry : null,
  };

  const bad = PD.E.validate(o);
  if (bad) {
    o.status = "REJECTED";
    o.message = bad;
    PD.state.orders.unshift(o);
    PD.save();
    PD.emit("orders");
    return o;
  }

  PD.Q.subscribe(PD.instKey(o));
  PD.state.orders.unshift(o);
  PD.E.tryFill(o);
  PD.save();
  PD.emit("orders");
  return o;
};

PD.E.cancel = function (id) {
  const o = PD.state.orders.find((x) => x.id === id);
  if (!o || o.status !== "OPEN") return false;
  o.status = "CANCELLED";
  o.message = "Cancelled by you";
  PD.save();
  PD.emit("orders");
  return true;
};

PD.E.modify = function (id, patch) {
  const o = PD.state.orders.find((x) => x.id === id);
  if (!o || o.status !== "OPEN") return false;
  if (patch.qty != null) o.qty = PD.num(patch.qty);
  if (patch.price != null) o.price = PD.num(patch.price);
  if (patch.trigger != null) o.trigger = PD.num(patch.trigger);
  if (patch.type != null) o.type = patch.type;
  o.triggered = o.type === "MARKET" || o.type === "LIMIT";
  o.message = "Modified";
  PD.E.tryFill(o);
  PD.save();
  PD.emit("orders");
  return true;
};

/* ---------- matching ---------- */

/** Evaluate one open order against the current quote. */
PD.E.tryFill = function (o) {
  if (o.status !== "OPEN") return;
  if (PD.state.settings.paused) return;
  // No fills outside market hours: a resting order matched against a stale
  // overnight price is a fantasy fill.
  if (!PD.E.marketOpen()) return;

  const q = PD.Q.get(PD.instKey(o));
  if (!q || !(q.ltp > 0)) return;

  // Stop orders arm first.
  if (!o.triggered) {
    const armed =
      o.side === "BUY" ? q.ltp >= o.trigger : q.ltp <= o.trigger;
    if (!armed) return;
    o.triggered = true;
    o.message = `Triggered at ${PD.inr(q.ltp)}`;
    if (o.type === "SL-M") {
      return PD.E.fill(o, PD.E.marketPrice(q, o.side));
    }
    // SL becomes a limit order from here.
  }

  if (o.type === "MARKET" || (o.type === "SL-M" && o.triggered)) {
    return PD.E.fill(o, PD.E.marketPrice(q, o.side));
  }

  // LIMIT / triggered SL
  const s = PD.state.settings;
  const useDepth = s.realistic && s.useDepth;
  if (o.side === "BUY") {
    const touch = useDepth && q.ask > 0 ? q.ask : q.ltp;
    if (touch <= o.price) return PD.E.fill(o, Math.min(o.price, touch));
  } else {
    const touch = useDepth && q.bid > 0 ? q.bid : q.ltp;
    if (touch >= o.price) return PD.E.fill(o, Math.max(o.price, touch));
  }
};

PD.E.fill = function (o, price) {
  const fillPrice = PD.round2(price);
  if (!(fillPrice > 0)) return;

  const fees = PD.computeCharges({
    segment: o.segment,
    product: o.product,
    side: o.side,
    price: fillPrice,
    qty: o.qty,
  });

  const res = PD.E.applyToPosition(o, fillPrice, fees);
  if (res.error) {
    o.status = "REJECTED";
    o.message = res.error;
    PD.save();
    PD.emit("orders");
    return;
  }

  o.status = "COMPLETE";
  o.filledQty = o.qty;
  o.avgPrice = fillPrice;
  o.charges = fees.total;
  o.fillTs = Date.now();
  o.message = "";

  const pAfter = PD.state.positions[PD.posKey(o)];
  const trip = pAfter && pAfter._closedTrip ? pAfter._closedTrip : null;
  if (pAfter) delete pAfter._closedTrip;

  PD.state.trades.unshift({
    id: PD.uid("trd"),
    orderId: o.id,
    ts: o.fillTs,
    exchange: o.exchange,
    tradingsymbol: o.tradingsymbol,
    segment: o.segment,
    product: o.product,
    side: o.side,
    qty: o.qty,
    price: fillPrice,
    charges: fees.total,
    chargeBreakdown: fees,
    realized: res.realized,
    setup: o.setup || "",
    note: o.note || "",
    zEntry: o.zEntry,
    mfePts: trip ? trip.mfePts : undefined,
    maePts: trip ? trip.maePts : undefined,
    // The tape context this fill was taken IN -- self-describing after the
    // fact. Absent when there is no tape; `src`/`age_s` say how much to
    // trust it. Without this the mirror below would post nulls forever.
    ctx: PD.E.tapeCtx(),
  });

  PD.save();
  PD.emit("orders");
  PD.emit("positions");

  /* The operator's own record: fire-and-forget to the TapeMap server so paper
   * fills land BESIDE (never inside) trigger_log. A dead server or a missing
   * worker must never block a fill -- hence no callback at all. This is the
   * only outbound POST PaperDesk makes, and it goes to 127.0.0.1. */
  try {
    chrome.runtime.sendMessage({ type: "pd:paper_fill", fill: {
      index: trade.ctx ? trade.ctx.idx : null,
      day: trade.ctx ? trade.ctx.day : null,
      ts: trade.ts, tradingsymbol: trade.tradingsymbol,
      side: trade.side, qty: trade.qty, price: trade.price,
      setup: trade.setup, ctx: trade.ctx,
    } });
  } catch (e) { /* no worker (tests, teardown) -- the local record stands */ }

};
/** The compact tape context stamped onto every fill. */
PD.E.tapeCtx = function () {
  const t = PD.T && PD.T.last;
  if (!t) return null;
  const z = t.zone_sell && ["ARMED", "TRIGGERED", "IN_TRADE"].includes(t.zone_sell.state)
    ? t.zone_sell : t.zone;
  return {
    idx: t.idx, day: t.day || null, src: t.src,
    age_s: t.built_at ? Math.round(Date.now() / 1000 - t.built_at) : null,
    state: z ? z.state : null, side: z ? z.side : null,
    band: z && z.arms && z.arms.length ? z.arms[z.arms.length - 1].band : null,
    ref_px: z ? z.ref_px : null, stop: z ? z.stop : null,
    squeeze: t.why && t.why.squeeze
      ? { side: t.why.squeeze.side, score: t.why.squeeze.score } : null,
    gex_regime: t.why ? t.why.gex_regime : null,
    mp_dist: t.why ? t.why.mp_dist : null,
    quad: t.why && t.why.quad ? t.why.quad.label : null,
  };
};


/**
 * Apply a fill to the position book and move cash.
 * Cash model: opening exposure blocks margin + fees; closing releases the
 * proportional margin and credits realised P&L, minus fees.
 */
PD.E.applyToPosition = function (o, price, fees) {
  const key = PD.posKey(o);
  let p = PD.state.positions[key];
  const startQty = p ? p.qty : 0;
  if (!p) {
    p = PD.state.positions[key] = {
      key,
      exchange: o.exchange,
      tradingsymbol: o.tradingsymbol,
      segment: o.segment,
      product: o.product,
      lotSize: o.lotSize,
      qty: 0,
      avgPrice: 0,
      realized: 0,
      charges: 0,
      marginBlocked: 0,
      marginPerUnit: 0,
      buyQty: 0,
      sellQty: 0,
      buyValue: 0,
      sellValue: 0,
      openedAt: Date.now(),
    };
  }

  const dir = o.side === "BUY" ? 1 : -1;
  let remaining = o.qty;
  let realized = 0;
  let cashDelta = 0;

  // 1) Close against an opposite position first.
  if (p.qty !== 0 && Math.sign(p.qty) !== dir) {
    const closable = Math.min(Math.abs(p.qty), remaining);
    const pnl =
      p.qty > 0
        ? (price - p.avgPrice) * closable   // long closed by a sell
        : (p.avgPrice - price) * closable;  // short closed by a buy
    realized += pnl;

    const release = p.marginPerUnit * closable;
    cashDelta += release + pnl;
    p.marginBlocked = Math.max(0, p.marginBlocked - release);
    // MAE/MFE: when this fill takes the position flat, freeze the excursion
    // stats against the average price the trip actually ran at.
    const goesFlat = p.qty + dir * closable === 0;
    if (goesFlat && p.extremes) {
      const wasLong = p.qty > 0;
      const avg = p.avgPrice;
      const mfePts = wasLong ? p.extremes.high - avg : avg - p.extremes.low;
      const maePts = wasLong ? avg - p.extremes.low : p.extremes.high - avg;
      p._closedTrip = {
        mfePts: PD.round2(Math.max(0, mfePts)),
        maePts: PD.round2(Math.max(0, maePts)),
      };
    }
    p.qty += dir * closable;
    remaining -= closable;
    if (p.qty === 0) {
      p.avgPrice = 0;
      p.marginBlocked = 0;
      p.marginPerUnit = 0;
      p.extremes = null;
    }
  }

  // 2) Anything left opens (or extends) exposure.
  if (remaining > 0) {
    const need = PD.marginFor({
      segment: o.segment,
      product: o.product,
      side: o.side,
      price,
      qty: remaining,
      underlyingPrice: o.underlyingPrice,
    });
    if (need + fees.total - cashDelta > PD.state.cash + 1e-6) {
      return { error: `Insufficient funds at fill — needs ${PD.inr(need)}` };
    }
    const prevAbs = Math.abs(p.qty);
    const newAbs = prevAbs + remaining;
    p.avgPrice = (p.avgPrice * prevAbs + price * remaining) / newAbs;
    p.qty += dir * remaining;
    // Fresh excursion starts here (from flat, or after a flip).
    if (prevAbs === 0) {
      p.extremes = { high: price, low: price };
      p.openedAt = Date.now();          // for time-in-trade in Hold Assist
      p.target = PD.num(o.target) || 0; // optional plan target from the pad
    } else if (PD.num(o.target) > 0) {
      p.target = PD.num(o.target);      // adding to a position can update the plan
    }
    p.marginBlocked += need;
    p.marginPerUnit = p.marginBlocked / Math.abs(p.qty);
    cashDelta -= need;
  }

  cashDelta -= fees.total;
  p.charges += fees.total;
  p.realized += realized;

  if (o.side === "BUY") {
    p.buyQty += o.qty;
    p.buyValue += price * o.qty;
  } else {
    p.sellQty += o.qty;
    p.sellValue += price * o.qty;
  }

  PD.state.cash = PD.round2(PD.state.cash + cashDelta);

  if (p.qty === 0 && p.marginBlocked === 0) p.closedAt = Date.now();
  else delete p.closedAt;

  return { realized: PD.round2(realized), cashDelta: PD.round2(cashDelta) };
};

/* ---------- valuation ---------- */

PD.E.unrealized = function (p) {
  const q = PD.Q.get(`${p.exchange}:${p.tradingsymbol}`);
  if (!q || !p.qty) return 0;
  return (q.ltp - p.avgPrice) * p.qty;
};

PD.E.summary = function () {
  let unreal = 0, real = 0, charges = 0, margin = 0;
  for (const p of Object.values(PD.state.positions)) {
    unreal += PD.E.unrealized(p);
    real += p.realized;
    charges += p.charges;
    margin += p.marginBlocked;
  }
  const start = PD.num(PD.state.settings.startingCapital, 100000);
  const equity = PD.state.cash + margin + unreal;
  return {
    cash: PD.round2(PD.state.cash),
    margin: PD.round2(margin),
    unrealized: PD.round2(unreal),
    realized: PD.round2(real),
    charges: PD.round2(charges),
    equity: PD.round2(equity),
    netPnl: PD.round2(equity - start),
    netPnlPct: start > 0 ? ((equity - start) / start) * 100 : 0,
    start,
  };
};

/* ---------- TRADE FROM ANY TAB (1.21.0) -------------------------------------
 *
 * "paper trade to kisi bhi window se kar sakte hain, usme kya hai" — correct,
 * and it was our restriction, not a real one. The reason exactly one tab runs
 * the engine is AUTOMATIC matching: two tabs both filling the same resting
 * order or firing the same stop against a tick = double fill. A manual order is
 * one deliberate click; there is nothing to duplicate.
 *
 * So: any tab may ASK. The tab holding the lock is the only one that WRITES.
 * The request and its answer travel through extension storage, the same way
 * everything else cross-tab does here.
 */
PD.E.REQ = "pd_engine_req";
PD.E.RES = "pd_engine_res";
PD.E.REQ_TIMEOUT = 4000;

/** Execute locally — only ever called in the tab that owns the engine. */
PD.E._run = function (kind, payload) {
  if (kind === "place") return PD.E.place(payload || {});
  if (kind === "exit") {
    return PD.E.exit(payload.key, payload.opts || {}) ||
      { status: "REJECTED", message: "position nahi mili (shayad pehle hi band ho gayi)" };
  }
  if (kind === "cancel") {
    return PD.E.cancel(payload.id)
      ? { status: "CANCELLED", id: payload.id }
      : { status: "REJECTED", message: "ye order ab OPEN nahi hai" };
  }
  return { status: "REJECTED", message: "unknown engine request: " + kind };
};

PD.E._call = function (kind, payload) {
  if (!PD.readonly) {
    let out;
    try { out = PD.E._run(kind, payload); }
    catch (e) { out = { status: "REJECTED", message: String((e && e.message) || e) }; }
    return Promise.resolve(out);
  }
  return new Promise((resolve) => {
    if (!PD.alive || !PD.alive()) {
      return resolve({ status: "REJECTED", message: PD.DEAD_MSG });
    }
    const id = PD.uid("req");
    let done = false;
    const finish = (v) => {
      if (done) return;
      done = true;
      try { chrome.storage.onChanged.removeListener(lis); } catch (e) { /* ignore */ }
      resolve(v);
    };
    const lis = (ch, area) => {
      if (area !== "local" || !ch[PD.E.RES]) return;
      const r = ch[PD.E.RES].newValue;
      if (r && r.id === id) finish(r.order || { status: "REJECTED", message: r.error || "koi jawab nahi" });
    };
    try {
      chrome.storage.onChanged.addListener(lis);
      chrome.storage.local.set({ [PD.E.REQ]: { id, by: PD.TAB_ID, kind, payload, at: Date.now() } });
    } catch (e) {
      return finish({ status: "REJECTED",
        message: PD.isDeadContext && PD.isDeadContext(e) ? PD.DEAD_MSG : "storage available nahi hai" });
    }
    setTimeout(() => finish({ status: "REJECTED",
      message: "engine wale tab ne jawab nahi diya — wo tab khula hai? ya VIEW ONLY pe click karke engine yahan le aao" }),
      PD.E.REQ_TIMEOUT);
  });
};

/** Place from ANY tab. Resolves with the resulting order (or a rejection). */
PD.E.submit = function (input) { return PD.E._call("place", input); };
PD.E.requestExit = function (key, opts) { return PD.E._call("exit", { key, opts }); };
PD.E.requestCancel = function (id) { return PD.E._call("cancel", { id }); };

/** Every tab listens; only the engine tab acts. Called once at boot. */
PD.E.serveRequests = function () {
  try {
    chrome.storage.onChanged.addListener((ch, area) => {
      if (area !== "local" || !ch[PD.E.REQ]) return;
      if (PD.readonly) return;                    // not our job
      const r = ch[PD.E.REQ].newValue;
      if (!r || r.by === PD.TAB_ID || PD.E._served === r.id) return;
      PD.E._served = r.id;                        // never serve one request twice
      let out;
      try { out = PD.E._run(r.kind, r.payload); }
      catch (e) { out = { status: "REJECTED", message: String((e && e.message) || e) }; }
      try {
        chrome.storage.local.set({ [PD.E.RES]: { id: r.id, at: Date.now(), order: out } });
      } catch (e) { if (PD.isDeadContext && PD.isDeadContext(e)) PD.noteDead(); }
      if (PD.UI && PD.UI.toast && out && out.status !== "REJECTED") {
        PD.UI.toast(`Doosre tab se order aaya — ${out.side || ""} ${out.tradingsymbol || ""}`.trim());
      }
    });
  } catch (e) { /* orphaned tab; the banner already says so */ }
};

/* ---------- tick processing ---------- */

PD.E.onTick = function () {
  if (PD.readonly) return; // another tab owns the engine
  if (PD.state.settings.paused) return;
  // Excursion sampling: how far each open position ran for/against you.
  for (const p of Object.values(PD.state.positions)) {
    if (!p.qty || !p.extremes) continue;
    const q = PD.Q.get(`${p.exchange}:${p.tradingsymbol}`);
    if (q && q.ltp > 0) {
      if (q.ltp > p.extremes.high) p.extremes.high = q.ltp;
      if (q.ltp < p.extremes.low) p.extremes.low = q.ltp;
    }
  }
  const open = PD.state.orders.filter((o) => o.status === "OPEN");
  for (const o of open) PD.E.tryFill(o);
  PD.E.maybeSquareOff();
  PD.E.settleExpired();
  PD.emit("positions");
};

PD.E.maybeSquareOff = function () {
  const s = PD.state.settings;
  if (!s.autoSquareOff) return;
  const now = PD.hhmm();
  if (now < s.squareOffTime) return;
  const today = PD.dateStr(Date.now());
  if (PD.state.lastSquareOff === today) return;

  const mis = Object.values(PD.state.positions).filter(
    (p) => p.product === "MIS" && p.qty !== 0
  );
  if (!mis.length) {
    PD.state.lastSquareOff = today;
    return;
  }
  for (const p of mis) {
    PD.E.exit(p.key, { tag: "auto-square-off" });
  }
  PD.state.lastSquareOff = today;
  PD.emit("notice", `Auto square-off ran at ${now} — ${mis.length} MIS position(s) closed`);
};

/** Close a position at market. */
PD.E.exit = function (key, opts = {}) {
  const p = PD.state.positions[key];
  if (!p || !p.qty) return null;
  return PD.E.place({
    exchange: p.exchange,
    tradingsymbol: p.tradingsymbol,
    segment: p.segment,
    product: p.product,
    side: p.qty > 0 ? "SELL" : "BUY",
    type: "MARKET",
    qty: Math.abs(p.qty),
    lotSize: p.lotSize,
    tag: opts.tag || "exit",
  });
};

PD.E.exitAll = function () {
  const keys = Object.keys(PD.state.positions).filter(
    (k) => PD.state.positions[k].qty !== 0
  );
  keys.forEach((k) => PD.E.exit(k, { tag: "exit-all" }));
  return keys.length;
};

/* Node test harness hook — ignored inside the browser. */
if (typeof module !== "undefined" && module.exports) {
  module.exports = { PD };
}
