/* PaperDesk — transaction cost model.
 *
 * Every rate below is EDITABLE from the Settings tab, because Indian
 * statutory charges change (STT was revised in Oct 2024, exchange transaction
 * charges the same month). Defaults reflect Zerodha's published discount-broker
 * structure. Cross-check against zerodha.com/brokerage-calculator before you
 * trust a P&L number to the rupee.
 *
 * All *Pct fields are PERCENT of turnover (not bps).
 * For options, turnover = premium (price x qty), not contract value.
 */

PD.DEFAULT_CHARGES = {
  EQ_CNC: {
    label: "Equity delivery (CNC)",
    brokeragePct: 0, brokerageMax: 0, brokerageFlat: 0,
    sttBuyPct: 0.1, sttSellPct: 0.1,
    txnPct: 0.00297,
    sebiPct: 0.0001,
    stampBuyPct: 0.015,
    gstPct: 18,
    dpSell: 15.34,
  },
  EQ_MIS: {
    label: "Equity intraday (MIS)",
    brokeragePct: 0.03, brokerageMax: 20, brokerageFlat: 0,
    sttBuyPct: 0, sttSellPct: 0.025,
    txnPct: 0.00297,
    sebiPct: 0.0001,
    stampBuyPct: 0.003,
    gstPct: 18,
    dpSell: 0,
  },
  FUT: {
    label: "Futures",
    brokeragePct: 0.03, brokerageMax: 20, brokerageFlat: 0,
    sttBuyPct: 0, sttSellPct: 0.02,
    txnPct: 0.00173,
    sebiPct: 0.0001,
    stampBuyPct: 0.002,
    gstPct: 18,
    dpSell: 0,
  },
  OPT: {
    label: "Options",
    brokeragePct: 0, brokerageMax: 0, brokerageFlat: 20,
    sttBuyPct: 0, sttSellPct: 0.1,
    txnPct: 0.03503,
    sebiPct: 0.0001,
    stampBuyPct: 0.003,
    gstPct: 18,
    dpSell: 0,
  },
};

/** Which charge bucket applies to a fill. */
PD.chargeBucket = (segment, product) => {
  if (segment === PD.SEGMENTS.OPT) return "OPT";
  if (segment === PD.SEGMENTS.FUT) return "FUT";
  return product === "CNC" ? "EQ_CNC" : "EQ_MIS";
};

PD.getCharges = () => {
  if (!PD.state.charges) {
    PD.state.charges = JSON.parse(JSON.stringify(PD.DEFAULT_CHARGES));
  }
  // Backfill any bucket a stored older state is missing.
  for (const k of Object.keys(PD.DEFAULT_CHARGES)) {
    PD.state.charges[k] = Object.assign(
      {},
      PD.DEFAULT_CHARGES[k],
      PD.state.charges[k] || {}
    );
  }
  return PD.state.charges;
};

/**
 * Cost of one fill.
 * @param {{segment:string, product:string, side:"BUY"|"SELL", price:number, qty:number}} f
 * @returns {{brokerage,stt,txn,sebi,stamp,gst,dp,total,turnover}}
 */
PD.computeCharges = function (f) {
  const zero = {
    brokerage: 0, stt: 0, txn: 0, sebi: 0, stamp: 0, gst: 0, dp: 0,
    total: 0, turnover: 0,
  };
  if (!PD.state.settings.realistic) return zero;

  const c = PD.getCharges()[PD.chargeBucket(f.segment, f.product)];
  if (!c) return zero;

  const turnover = PD.num(f.price) * PD.num(f.qty);
  if (turnover <= 0) return zero;

  const isBuy = f.side === "BUY";

  let brokerage;
  if (c.brokerageFlat > 0) {
    brokerage = c.brokerageFlat;
  } else if (c.brokeragePct > 0) {
    brokerage = (turnover * c.brokeragePct) / 100;
    if (c.brokerageMax > 0) brokerage = Math.min(brokerage, c.brokerageMax);
  } else {
    brokerage = 0;
  }

  const stt = (turnover * (isBuy ? c.sttBuyPct : c.sttSellPct)) / 100;
  const txn = (turnover * c.txnPct) / 100;
  const sebi = (turnover * c.sebiPct) / 100;
  const stamp = isBuy ? (turnover * c.stampBuyPct) / 100 : 0;
  const gst = ((brokerage + txn + sebi) * c.gstPct) / 100;
  const dp = !isBuy ? PD.num(c.dpSell) : 0;

  const total = brokerage + stt + txn + sebi + stamp + gst + dp;
  return {
    brokerage: PD.round2(brokerage),
    stt: PD.round2(stt),
    txn: PD.round2(txn),
    sebi: PD.round2(sebi),
    stamp: PD.round2(stamp),
    gst: PD.round2(gst),
    dp: PD.round2(dp),
    total: PD.round2(total),
    turnover: PD.round2(turnover),
  };
};

/** Margin blocked when a position is opened. Approximate — see settings. */
PD.marginFor = function (o) {
  const s = PD.state.settings;
  const value = PD.num(o.price) * PD.num(o.qty);
  if (o.segment === PD.SEGMENTS.OPT) {
    if (o.side === "BUY") return value; // long option: full premium
    // Short option: premium received doesn't fund it; block % of underlying value.
    const underlying = PD.num(o.underlyingPrice) * PD.num(o.qty);
    const base = underlying > 0 ? underlying : value * 10;
    return (base * PD.num(s.optShortMarginPct, 15)) / 100;
  }
  if (o.segment === PD.SEGMENTS.FUT) {
    return (value * PD.num(s.futMarginPct, 12)) / 100;
  }
  if (o.product === "MIS") {
    return value / Math.max(1, PD.num(s.misLeverage, 5));
  }
  return value; // CNC delivery: full value
};
