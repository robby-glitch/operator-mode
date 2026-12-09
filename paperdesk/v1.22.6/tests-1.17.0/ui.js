/* jsdom smoke test: actually mounts the panel, drives every tab and the order
 * pad, and fails on any thrown error or unhandled null. Catches the class of
 * bug a syntax check can't. */

const fs = require("fs");
const path = require("path");
const vm = require("vm");
const { JSDOM } = require("jsdom");

const root = path.join(__dirname, "..");
const dom = new JSDOM(`<!doctype html><html><body><div id="app"></div></body></html>`, {
  url: "https://kite.zerodha.com/dashboard",
  pretendToBeVisual: true,
});
const { window } = dom;

let pass = 0, fail = 0;
const errors = [];
function ok(name, cond, extra) {
  if (cond) { pass++; console.log(`  ok   ${name}`); }
  else { fail++; console.log(`  FAIL ${name}${extra ? "  → " + extra : ""}`); }
}
window.addEventListener("error", (e) => errors.push("window error: " + e.message));

/* ---- stubs jsdom lacks ---- */
window.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
window.confirm = () => true;
window.alert = () => {};
window.URL.createObjectURL = () => "blob:stub";
window.URL.revokeObjectURL = () => {};
window.HTMLAnchorElement.prototype.click = function () {}; // don't try to navigate

window.fetch = async () => {
  throw new Error("quote endpoint offline in test");
};

const store = {};
window.chrome = {
  runtime: {
    id: "pdtestextensionid0000000000000",
    getURL: (p) => "chrome-extension://test/" + p,
    sendMessage: async (msg) => {
      if (msg.type === "pd:instruments") {
        const csv =
          msg.segment === "NSE"
            ? "instrument_token,exchange_token,tradingsymbol,name,last_price,expiry,strike,tick_size,lot_size,instrument_type,segment,exchange\n" +
              "1,1,INFY,Infosys,0,,0,0.05,1,EQ,NSE,NSE\n" +
              "2,2,TCS,TCS,0,,0,0.05,1,EQ,NSE,NSE\n" +
              "3,3,SBIN,State Bank,0,,0,0.05,1,EQ,NSE,NSE\n" +
              "4,4,NIFTYBEES,Nippon Nifty ETF,0,,0,0.05,1,EQ,NSE,NSE\n"
            : "instrument_token,exchange_token,tradingsymbol,name,last_price,expiry,strike,tick_size,lot_size,instrument_type,segment,exchange\n" +
              "9,9,NIFTY25AUG24500CE,NIFTY,0,2026-08-27,24500,0.05,75,CE,NFO-OPT,NFO\n" +
              "8,8,NIFTY25AUGFUT,NIFTY,0,2026-08-27,0,0.05,25,FUT,NFO-FUT,NFO\n";
        return { ok: true, csv };
      }
      return { ok: false };
    },
  },
  storage: {
    local: {
      get: async (k) => (store[k] !== undefined ? { [k]: store[k] } : {}),
      set: async (o) => Object.assign(store, o),
    },
    onChanged: { addListener: () => {} },
  },
};

/* ---- load the content scripts into the jsdom window ---- */
const ctx = vm.createContext(window);
for (const f of ["core.js", "charges.js", "quotes.js", "engine.js", "bands.js", "flow.js", "chain.js", "replay.js", "hold.js", "auto.js", "panel-css.js", "stats.js", "strategy.js", "ui.js"]) {
  vm.runInContext(fs.readFileSync(path.join(root, "src", f), "utf8"), ctx, { filename: f });
}
const PD = window.PD;
const U = PD.UI;

const setQuote = (key, ltp, spread = 0) => {
  PD.Q.cache[key] = {
    ltp, bid: spread ? ltp - spread / 2 : ltp, ask: spread ? ltp + spread / 2 : ltp,
    close: ltp * 0.99, ts: Date.now(), src: "test",
  };
};
const sr = () => U.sr;
const q1 = (s) => sr().querySelector(s);
const txt = () => sr().querySelector(".pd-root").textContent;
const tick = () => new Promise((r) => setTimeout(r, 0));

(async () => {
  console.log("\nmount");
  PD.state = PD.blankState();
  PD.state.settings.enforceHours = false;
  PD.state.cash = 500000;
  PD.state.settings.startingCapital = 500000;

  try {
    await U.mount();
  } catch (e) {
    errors.push("mount threw: " + e.stack);
  }
  ok("panel mounts without throwing", errors.length === 0, errors[0]);
  ok("shadow root attached", !!U.sr);
  ok("stylesheet inlined into the shadow root", sr().querySelector("style").textContent.includes(".pd-root"));
  ok("no fetch needed to style the panel", sr().querySelector("style").textContent.length > 5000);
  ok("host attached to the page", U.host.isConnected);
  ok("host is fixed-position so the panel can't be clipped", /position:\s*fixed/.test(U.host.style.cssText));
  ok("all nine tabs present", sr().querySelectorAll(".pd-tab").length === 9, String(sr().querySelectorAll(".pd-tab").length));
  ok("panel does not leak styles into the page", window.document.querySelectorAll("style").length === 0);
  ok("empty watchlist shows guidance", /Search above to add/.test(q1("#pd-watchlist").textContent));

  console.log("\ninstrument search");
  let rows = await PD.Inst.search("INF");
  ok("equity search finds INFY", rows.some((r) => r.tradingsymbol === "INFY"), JSON.stringify(rows.slice(0, 2)));
  rows = await PD.Inst.search("NIFTY25AUG24500");
  ok("option search finds the CE", rows.some((r) => r.tradingsymbol === "NIFTY25AUG24500CE"));
  const ce = rows.find((r) => r.tradingsymbol === "NIFTY25AUG24500CE");
  ok("option lot size parsed", ce && ce.lot_size === 75, ce && String(ce.lot_size));

  console.log("\nsearch ranking");
  {
    const r = await PD.Inst.search("NIFTY", 40);
    const syms = r.map((x) => x.tradingsymbol);
    ok("F&O contracts surface for NIFTY, not just cash names",
      syms.includes("NIFTY25AUGFUT") && syms.includes("NIFTY25AUG24500CE"), syms.join(","));
    ok("both segments searched, not just the first", syms.includes("NIFTYBEES"));
    const exact = await PD.Inst.search("INFY", 40);
    ok("exact match ranks first", exact[0].tradingsymbol === "INFY", exact[0].tradingsymbol);
    ok("instrument list reports ready after a search", PD.Inst.ready());
  }

  console.log("\nwatchlist");
  U.addToWatchlist({ exchange: "NSE", tradingsymbol: "INFY", lot_size: 1, instrument_type: "EQ" });
  U.addToWatchlist(ce);
  setQuote("NSE:INFY", 1500);
  setQuote("NFO:NIFTY25AUG24500CE", 120, 1);
  U.renderWatchlist();
  ok("both instruments listed", sr().querySelectorAll("#pd-watchlist .pd-row").length === 2);
  ok("LTP rendered", /1,500\.00/.test(q1("#pd-watchlist").textContent));
  ok("lot size shown for the option", /lot 75/.test(q1("#pd-watchlist").textContent));
  U.addToWatchlist({ exchange: "NSE", tradingsymbol: "INFY", lot_size: 1 });
  ok("duplicate add is ignored", PD.state.watchlist.length === 2);

  console.log("\norder pad");
  U.openPad({ exchange: "NSE", tradingsymbol: "INFY", lot_size: 1, instrument_type: "EQ" }, "BUY");
  ok("pad opens", q1("#pd-modal").classList.contains("open"));
  ok("equity pad defaults to MIS", U.pad.product === "MIS", U.pad.product);
  ok("equity pad offers CNC", /CNC/.test(q1("#pd-card").textContent));
  ok("preview shows an estimated fill", /Est\. fill/.test(q1("#pad-note").textContent));
  ok("submit enabled for a valid order", q1("#pad-go").disabled === false);

  q1("[data-f='type'][data-v='LIMIT']").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("switching to LIMIT prefills the price", U.pad.price === 1500, String(U.pad.price));
  ok("trigger disabled for LIMIT", q1("input[data-f='trigger']").disabled === true);
  q1("[data-f='type'][data-v='SL']").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("trigger enabled for SL", q1("input[data-f='trigger']").disabled === false);
  ok("SL without a trigger is blocked", q1("#pad-go").disabled === true);
  ok("error text explains why", /Trigger price required/.test(q1("#pad-err").textContent), q1("#pad-err").textContent);

  q1("[data-f='type'][data-v='MARKET']").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("pad has a setup field for the journal", !!q1("input[data-f='setup']"));
  ok("pad has a note field", !!q1("input[data-f='note']"));
  const su = q1("input[data-f='setup']");
  su.value = "ORB breakout";
  su.dispatchEvent(new window.Event("input", { bubbles: true }));
  ok("setup binds as text, not a number", U.pad.setup === "ORB breakout", String(U.pad.setup));
  const qi = q1("input[data-f='qty']");
  qi.value = "20";
  qi.dispatchEvent(new window.Event("input", { bubbles: true }));
  ok("qty binds", U.pad.qty === 20, String(U.pad.qty));
  ok("submit label tracks qty", /BUY 20/.test(q1("#pad-go").textContent), q1("#pad-go").textContent);

  /* 1.21.0: submitPad() is asynchronous now — an order placed in a tab that is
   * not the engine leader is FORWARDED to the tab that is, so the result comes
   * back as a promise. In this (leader) sandbox it resolves immediately, but
   * still on the microtask queue. Await one turn before asserting. */
  U.submitPad();
  await new Promise((r) => setTimeout(r, 0));
  ok("pad closes after submit", !q1("#pd-modal").classList.contains("open"));
  ok("order recorded", PD.state.orders.length === 1);
  ok("order filled", PD.state.orders[0].status === "COMPLETE", PD.state.orders[0].message);
  ok("setup travelled to the order", PD.state.orders[0].setup === "ORB breakout", PD.state.orders[0].setup);
  ok("setup travelled to the trade log", PD.state.trades[0].setup === "ORB breakout");
  ok("view jumped to positions", U.tab === "positions");
  ok("position row rendered", /INFY/.test(q1("#pd-positions").textContent));

  console.log("\nF&O pad uses lots");
  U.openPad(ce, "SELL");
  ok("F&O pad defaults to NRML", U.pad.product === "NRML", U.pad.product);
  ok("lots field shown, not qty", !!q1("input[data-f='lots']"));
  ok("one lot = 75 qty", U.pad.qty === 75, String(U.pad.qty));
  const li = q1("input[data-f='lots']");
  li.value = "3";
  li.dispatchEvent(new window.Event("input", { bubbles: true }));
  ok("three lots = 225 qty", U.pad.qty === 225, String(U.pad.qty));
  ok("short option margin previewed", /Margin blocked/.test(q1("#pad-note").textContent));
  U.submitPad();
  ok("short option order placed", PD.state.orders[0].status === "COMPLETE", PD.state.orders[0].message);
  ok("short position is negative", PD.state.positions["NFO:NIFTY25AUG24500CE:NRML"].qty === -225);

  console.log("\ntabs render");
  for (const t of ["watch", "orders", "positions", "holdings", "funds"]) {
    let threw = null;
    try { U.setTab(t); } catch (e) { threw = e.message; }
    ok(`${t} tab renders`, !threw, threw);
  }
  ok("settings form built", !!q1("#pd-settings [data-s='realistic']"));
  ok("charge table built", sr().querySelectorAll("#pd-settings tr[data-b]").length === 4);
  ok("funds summary shows equity", /Equity/.test(q1("#pd-funds-sum").textContent));
  ok("orders tab lists both orders", sr().querySelectorAll("#pd-orders .pd-row").length === 2);

  console.log("\nsettings edits apply");
  const slip = q1("#pd-settings [data-s='slippageBps']");
  slip.value = "25";
  slip.dispatchEvent(new window.Event("change", { bubbles: true }));
  ok("slippage setting saved", PD.state.settings.slippageBps === 25, String(PD.state.settings.slippageBps));
  const chk = q1("#pd-settings [data-s='realistic']");
  chk.checked = false;
  chk.dispatchEvent(new window.Event("change", { bubbles: true }));
  ok("checkbox setting saved", PD.state.settings.realistic === false);
  const brk = q1("#pd-settings tr[data-b='OPT'] input[data-c='brokerageFlat']");
  brk.value = "15";
  brk.dispatchEvent(new window.Event("change", { bubbles: true }));
  ok("charge rate edit saved", PD.getCharges().OPT.brokerageFlat === 15);

  console.log("\ncontrols");
  q1("#pd-pause").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("pause toggles state", PD.state.settings.paused === true);
  ok("pause button shows active", q1("#pd-pause").classList.contains("on"));
  q1("#pd-pause").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("pause toggles back", PD.state.settings.paused === false);

  q1("#pd-min").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("collapse works", q1(".pd-root").classList.contains("pd-collapsed"));
  q1("#pd-min").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("expand works", !q1(".pd-root").classList.contains("pd-collapsed"));

  q1("#pd-close").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("hide swaps in a reopen bubble", !!window.document.querySelector(".pd-bubble"));
  window.document.querySelector(".pd-bubble").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("bubble restores the panel", U.host.style.display === "" && !window.document.querySelector(".pd-bubble"));

  console.log("\npanel geometry");
  {
    const r = q1(".pd-root");
    // Simulate a stored size that would swallow the page.
    window.localStorage.setItem("pd_geo", JSON.stringify({
      left: -500, top: -300, w: window.innerWidth * 2, h: window.innerHeight * 2,
    }));
    r.style.width = ""; r.style.height = ""; r.style.left = ""; r.style.top = "";
    U.restoreGeometry();
    ok("absurd stored size is discarded, not applied",
      !r.style.width || parseInt(r.style.width, 10) <= window.innerWidth, r.style.width);
    ok("junk geometry is cleared from storage", !window.localStorage.getItem("pd_geo"));

    // A position the user never chose must be ignored, so the panel can't get
    // stuck at 0,0 on top of Kite's own header.
    r.style.left = ""; r.style.top = ""; r.style.right = "";
    window.localStorage.setItem("pd_geo", JSON.stringify({ left: 0, top: 0, w: 420, h: 560 }));
    U.restoreGeometry();
    ok("un-dragged position is ignored", !r.style.left, `left=${r.style.left}`);

    // A dragged position should be honoured, and clamped if off-screen.
    window.localStorage.setItem("pd_geo", JSON.stringify({ left: 99999, top: 99999, w: 420, h: 560, moved: true }));
    U.restoreGeometry();
    ok("dragged position is restored", !!r.style.left);
    ok("off-screen left is clamped into view", parseInt(r.style.left, 10) <= window.innerWidth, r.style.left);
    ok("off-screen top is clamped into view", parseInt(r.style.top, 10) <= window.innerHeight, r.style.top);

    // A resize must not silently record a position as if it were a drag.
    window.localStorage.removeItem("pd_geo");
    U.saveGeometry({ size: true });
    const saved = JSON.parse(window.localStorage.getItem("pd_geo"));
    ok("resize stores size only, never position", !saved.moved && saved.left == null, JSON.stringify(saved));
    U.saveGeometry({ pos: true });
    const saved2 = JSON.parse(window.localStorage.getItem("pd_geo"));
    ok("drag stores position and flags it", saved2.moved === true && saved2.left != null);
    ok("drag preserves the stored size", saved2.w === saved.w);

    U.resetGeometry();
    ok("reset clears stored geometry entirely", !window.localStorage.getItem("pd_geo"));
    ok("reset restores the default width", r.style.width === "420px", r.style.width);
    ok("reset restores the default corner", r.style.right === "24px" && r.style.top === "80px");
  }

  console.log("\nfeed probes even with an empty watchlist");
  {
    // Earlier sections fired unawaited ticks (openPad/addToWatchlist do that on
    // purpose). Let them settle first or their failures land on this section.
    PD.Q.stop();
    await new Promise((r) => setTimeout(r, 20));

    PD.Q.subs = new Set();
    PD.Q.cache = {};
    PD.Q.status = "init";
    PD.Q.lastError = null;
    let called = null;
    const realFetch = PD.Q.fetchQuotes;
    PD.Q.fetchQuotes = async (keys) => {
      called = keys;
      return { "NSE:INFY": { ltp: 1500, bid: 1500, ask: 1500, close: 1500, ts: Date.now(), src: "api" } };
    };
    await PD.Q.tick();
    ok("probes a symbol rather than idling", Array.isArray(called) && called.length === 1, JSON.stringify(called));
    ok("feed status resolves to live", PD.Q.status === "api", PD.Q.status);
    ok("probe does not pollute the price cache", !PD.Q.cache["NSE:INFY"]);
    U.onQuotes();
    ok("footer stops saying connecting", !/connecting/.test(q1("#pd-feed").textContent), q1("#pd-feed").textContent);
    PD.Q.fetchQuotes = realFetch;
  }

  console.log("\nquote endpoint fallback");
  {
    PD.Q.endpoint = null;
    PD.Q.cache = {};
    const tried = [];
    const realFetch = window.fetch;
    // First endpoint 400s (what Kite actually did), second one answers.
    window.fetch = async (url) => {
      tried.push(String(url).split("?")[0].replace("https://kite.zerodha.com", ""));
      if (String(url).includes("/oms/quote?")) {
        return { ok: false, status: 400, text: async () => '{"status":"error","message":"Invalid request"}' };
      }
      return {
        ok: true, status: 200,
        json: async () => ({ data: { "NSE:INFY": { last_price: 1500, ohlc: { close: 1490 } } } }),
      };
    };

    const got = await PD.Q.fetchQuotes(["NSE:INFY"]);
    ok("falls past a 400 to the next endpoint", tried.length >= 2, tried.join(" -> "));
    ok("still returns a usable price", got["NSE:INFY"] && got["NSE:INFY"].ltp === 1500);
    ok("remembers the endpoint that worked", !!PD.Q.endpoint, String(PD.Q.endpoint && PD.Q.endpoint.path));
    ok("synthesises bid/ask when depth is absent",
      got["NSE:INFY"].bid === 1500 && got["NSE:INFY"].ask === 1500);
    ok("previous close carried through for change %", got["NSE:INFY"].close === 1490);

    tried.length = 0;
    await PD.Q.fetchQuotes(["NSE:INFY"]);
    ok("reuses the known endpoint instead of re-probing", tried.length === 1, tried.join(" -> "));

    // Every endpoint failing must report Kite's own message, not a bare code.
    PD.Q.endpoint = null;
    window.fetch = async () => ({
      ok: false, status: 403, text: async () => '{"message":"Incorrect api_key or access_token"}',
    });
    let msg = "";
    try { await PD.Q.fetchQuotes(["NSE:INFY"]); } catch (e) { msg = e.message; }
    ok("surfaces Kite's error text, not just the status", /Incorrect api_key/.test(msg), msg.slice(0, 120));
    window.fetch = realFetch;
  }

  console.log("\ntyping survives a page that swallows keys");
  {
    U.setTab("watch");
    const si = q1("#pd-search");
    si.value = "";
    // Simulate Kite eating single keys in the capture phase.
    // jsdom doesn't implement native text editing, so an *unprevented* key does
    // nothing here either way. Swallow editing keys too, which is the case that
    // actually matters: the page eats them and we must put them back.
    const eater = (e) => {
      if (e.key.length === 1 || e.key === "Backspace" || e.key === "Delete") e.preventDefault();
    };
    window.document.addEventListener("keydown", eater, true);

    for (const ch of "NIFTY") {
      si.dispatchEvent(new window.KeyboardEvent("keydown", { key: ch, bubbles: true, cancelable: true, composed: true }));
    }
    ok("characters still land in the search box", si.value === "NIFTY", `got "${si.value}"`);

    si.dispatchEvent(new window.KeyboardEvent("keydown", { key: "Backspace", bubbles: true, cancelable: true, composed: true }));
    ok("backspace still works", si.value === "NIFT", `got "${si.value}"`);
    window.document.removeEventListener("keydown", eater, true);

    // And with no interference, we must NOT double-type.
    si.value = "";
    si.dispatchEvent(new window.KeyboardEvent("keydown", { key: "A", bubbles: true, cancelable: true, composed: true }));
    ok("no duplicate insert when the page behaves", si.value === "", `got "${si.value}"`);
  }

  console.log("\nstats tab renders");
  {
    let threw = null;
    try { U.setTab("stats"); } catch (e) { threw = e.message; }
    ok("stats tab renders without throwing", !threw, threw);
    ok("stats show trip metrics or empty-state guidance",
      /Win rate|round trip/i.test(q1("#pd-stats").textContent), q1("#pd-stats").textContent.slice(0,80));
    if (/Win rate/.test(q1("#pd-stats").textContent)) {
      ok("equity curve SVG present", !!q1("#pd-stats svg"));
    }
  }

  console.log("\nstrategy builder opens");
  {
    let threw = null;
    try { PD.ST.open(); } catch (e) { threw = e.message; }
    ok("strategy modal opens", !threw && q1("#pd-modal").classList.contains("open"), threw);
    ok("leg search box present", !!q1("#st-search"));
    setQuote("NFO:NIFTY25AUG24500CE", 120, 1);
    PD.ST.legs.push(PD.ST.legFromInstrument(ce, "BUY"));
    PD.ST.paint();
    ok("added leg listed", /NIFTY25AUG24500CE/.test(q1("#st-legs").textContent));
    ok("payoff SVG renders once priced", !!q1("#pd-card svg"), q1("#pd-card").textContent.slice(0,80));
    PD.ST.close();
    ok("strategy modal closes", !q1("#pd-modal").classList.contains("open"));
  }

  console.log("\nexports");
  let exportErr = null;
  try { U.exportOrders(); U.exportTrades(); U.exportPositions(); U.exportJSON(); }
  catch (e) { exportErr = e.message; }
  ok("all four exports run", !exportErr, exportErr);
  const csv = PD.toCSV(PD.state.trades, [
    { label: "symbol", key: "tradingsymbol" },
    { label: "qty", key: "qty" },
  ]);
  ok("CSV has a header and a row per trade", csv.trim().split("\n").length === PD.state.trades.length + 1);

  console.log("\nfeed status");
  PD.Q.status = "down";
  PD.Q.lastError = "quote HTTP 403";
  U.onQuotes();
  ok("down feed marked red", q1("#pd-dot").classList.contains("bad"));
  ok("down feed explains itself in plain language",
    /keep it open|market open/.test(q1("#pd-feed").textContent), q1("#pd-feed").textContent);
  PD.Q.status = "api";
  U.onQuotes();
  ok("live feed marked green", q1("#pd-dot").classList.contains("ok"));

  PD.Q.status = "ws";
  U.onQuotes();
  ok("streaming feed marked green", q1("#pd-dot").classList.contains("ok"));
  ok("streaming feed labelled as ticks", /live ticks/.test(q1("#pd-feed").textContent), q1("#pd-feed").textContent);

  PD.Q.status = "wsidle";
  U.onQuotes();
  ok("ticks-without-matches marked amber", q1("#pd-dot").classList.contains("warn"));
  ok("idle state tells the user what to do",
    /Kite marketwatch|instrument list/.test(q1("#pd-feed").textContent), q1("#pd-feed").textContent);

  PD.Q.status = "wsquiet";
  U.onQuotes();
  ok("quiet market marked amber, not red", q1("#pd-dot").classList.contains("warn"));
  ok("quiet state mentions the market", /market closed/.test(q1("#pd-feed").textContent), q1("#pd-feed").textContent);

  // Watchlist rows for unstreamed instruments must say how to fix it.
  PD.Q.wsTicks = 30;
  PD.state.watchlist.push({ exchange: "NSE", tradingsymbol: "TCS", lot_size: 1 });
  U.renderWatchlist();
  ok("unstreamed instrument row carries the marketwatch hint",
    /add to Kite marketwatch/.test(q1("#pd-watchlist").textContent));
  PD.state.watchlist.pop();
  PD.Q.wsTicks = 0;

  console.log("\nlive quote loop is resilient");
  PD.Q.subs.add("NSE:INFY");
  let loopErr = null;
  try { await PD.Q.tick(); } catch (e) { loopErr = e.message; }
  ok("tick survives a dead quote endpoint", !loopErr, loopErr);
  ok("falls back rather than crashing", ["dom", "down"].includes(PD.Q.status), PD.Q.status);

  console.log("\nreplay tab: chart import wiring");
  {
    U.setTab("replay");
    await tick(); await tick();
    ok("Chart se button rendered next to Fetch", !!q1("#pd-rp-chartimp"), "button missing");
    ok("helper note explains the chart import in Hinglish", /Chart se/.test(q1("#pd-replay").textContent));
    let called = 0;
    PD.R.importFromChart = async () => { called++; return { ok: false, error: "chart ne jawab nahi diya — test" }; };
    q1("#pd-rp-chartimp").dispatchEvent(new window.Event("click", { bubbles: true }));
    await tick(); await tick();
    ok("button click calls importFromChart", called === 1, String(called));
    ok("error lands in the import error line", /jawab nahi diya/.test(q1("#pd-rp-imperr").textContent), q1("#pd-rp-imperr").textContent);
  }

  console.log("\nmarket reads feed (toast miss-proofing)");
  {
    U.setTab("watch");
    await tick();
    ok("reads feed container lives on the Watch tab", !!q1("#pd-reads"), "missing");
    PD.emit("flow-alert", { kind: "div", dir: "bearish", symbol: "NIFTY25AUGFUT" });
    PD.emit("zone-alert", { key: "NFO:NIFTY25AUGFUT", zone: "buy", z: -2.3 });
    PD.emit("blast-alert", { key: "NFO:NIFTY25AUGFUT", dir: 1, z: 2.4, sigma: 11 });
    await tick();
    const feed = q1("#pd-reads").textContent;
    ok("CVD divergence read lands in the feed", /dum nahi/.test(feed), feed.slice(0, 120));
    ok("zone touch read lands in the feed", /BUY zone me aa gaya/.test(feed));
    ok("blast read lands in the feed (Hinglish)", /COIL TOOTA/.test(feed));
    ok("each read carries a clock time", /\d\d:\d\d:\d\d/.test(feed));
    ok("newest read renders first", q1("#pd-reads .pd-line span").textContent.includes("COIL TOOTA"));
    const n = U.reads.length;
    U.setTab("positions"); await tick();
    U.setTab("watch"); await tick();
    ok("reads survive tab switches", U.reads.length === n && /dum nahi/.test(q1("#pd-reads").textContent));
  }

  console.log("\nauto tab: toggle + log");
  {
    U.setTab("auto");
    await tick();
    ok("auto tab renders the master switch", !!q1("#pd-au-master"), "missing");
    ok("auto starts OFF", /OFF — chalu karo/.test(q1("#pd-au-master").textContent));
    ok("plan explained in Hinglish", /σ-ladder trail|doosre extreme band/.test(q1("#pd-auto").textContent));
    q1("#pd-au-master").dispatchEvent(new window.Event("click", { bubbles: true }));
    await tick();
    ok("master toggle flips state on", PD.state.auto.on === true);
    ok("button now offers to switch off", /ON — band karo/.test(q1("#pd-au-master").textContent));
    ok("three index checkboxes", q1("#pd-auto").querySelectorAll("[data-auidx]").length === 3);
    ok("two setup checkboxes (rotation + blast)", q1("#pd-auto").querySelectorAll("[data-auset]").length === 2);
    ok("blast setup explained in the note", /Coil (&amp;|&) Blast/.test(q1("#pd-auto").innerHTML));
    const blastBox = q1("#pd-auto [data-auset='blast']");
    blastBox.checked = false;
    blastBox.dispatchEvent(new window.Event("change", { bubbles: true }));
    ok("unchecking blast persists to state", PD.state.auto.setups.blast === false);
    blastBox.checked = true;
    blastBox.dispatchEvent(new window.Event("change", { bubbles: true }));
    PD.A.cfg().log.push({ ts: Date.now(), kind: "entry", msg: "NIFTY: ▲ rotation-up — BUY TEST @ 150.00" });
    U.renderAutoLive();
    ok("log entries render with time", /rotation-up/.test(q1("#pd-au-log").textContent));
    q1("#pd-au-master").dispatchEvent(new window.Event("click", { bubbles: true }));
    await tick();
    ok("toggle back off", PD.state.auto.on === false);
  }

  console.log("\nreset");
  U.setTab("funds");
  q1("#pd-settings #pd-cap").value = "250000";
  q1("#pd-settings [data-x='reset']").dispatchEvent(new window.Event("click", { bubbles: true }));
  ok("orders cleared", PD.state.orders.length === 0);
  ok("positions cleared", Object.keys(PD.state.positions).length === 0);
  ok("capital reset", PD.state.cash === 250000, String(PD.state.cash));
  ok("watchlist preserved", PD.state.watchlist.length === 2);

  await tick();
  ok("no uncaught errors during the run", errors.length === 0, errors.join(" | "));

  console.log(`\n${pass} passed, ${fail} failed\n`);
  process.exit(fail ? 1 : 0);
})();
