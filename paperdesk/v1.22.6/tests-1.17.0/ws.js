/* Tests for the Kite binary tick decoder and the tick→cache path.
 * Builds real binary frames in Kite's wire format and checks the numbers
 * come out right, because a silent off-by-four here means wrong prices. */

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const root = path.join(__dirname, "..");

let pass = 0, fail = 0;
const near = (a, b, tol = 0.005) => Math.abs(a - b) <= tol;
function ok(name, cond, extra) {
  if (cond) { pass++; console.log(`  ok   ${name}`); }
  else { fail++; console.log(`  FAIL ${name}${extra ? "  → " + extra : ""}`); }
}
function eq(name, got, want, tol) { ok(name, near(got, want, tol), `got ${got}, want ${want}`); }

/* ---- load the page-world tap in a fake window ---- */
const pageWin = {
  setTimeout, clearTimeout, postMessage: () => {},
  location: { origin: "https://kite.zerodha.com" },
  DataView, ArrayBuffer, Uint8Array, Map, Set, JSON,
  _listeners: {},
};
pageWin.window = pageWin;
pageWin.addEventListener = (t, f) => {
  (pageWin._listeners[t] = pageWin._listeners[t] || []).push(f);
};
pageWin.dispatch = (t, ev) => (pageWin._listeners[t] || []).forEach((f) => f(ev));
pageWin.WebSocket = class {
  constructor(url) {
    this.url = url;
    this.readyState = 1; // OPEN
    this.sent = [];
    this._l = {};
  }
  addEventListener(t, f) { (this._l[t] = this._l[t] || []).push(f); }
  send(d) { this.sent.push(d); }
  fire(t, ev) { (this._l[t] || []).forEach((f) => f(Object.assign({ target: this, currentTarget: this }, ev))); }
};
vm.createContext(pageWin);
vm.runInContext(fs.readFileSync(path.join(root, "src/ws-tap.js"), "utf8"), pageWin, { filename: "ws-tap.js" });
const decode = pageWin.__pdDecodeTicks;
// vm contextify wraps the sandbox: the context's own `window` is a different
// reference from the host's pageWin. postMessage events must carry the
// context's identity for the tap's same-window check, exactly like a browser.
const vmWindow = vm.runInContext("window", pageWin);

/* ---- frame builders ---- */
function frame(packets) {
  let total = 2;
  for (const p of packets) total += 2 + p.byteLength;
  const buf = new ArrayBuffer(total);
  const dv = new DataView(buf);
  dv.setInt16(0, packets.length);
  let pos = 2;
  for (const p of packets) {
    dv.setInt16(pos, p.byteLength); pos += 2;
    new Uint8Array(buf, pos, p.byteLength).set(new Uint8Array(p));
    pos += p.byteLength;
  }
  return buf;
}
function packet(len, ints) {
  const b = new ArrayBuffer(len);
  const dv = new DataView(b);
  ints.forEach((v, i) => { if ((i + 1) * 4 <= len) dv.setInt32(i * 4, v); });
  return b;
}

const INFY = 408065;   // NSE cash: token & 0xff === 1
const NIFTYFUT = 12345678;

console.log("\ntick decoding");
{
  // 8-byte LTP packet
  const ticks = decode(frame([packet(8, [INFY, 150025])]));
  ok("one tick decoded", ticks.length === 1, JSON.stringify(ticks));
  ok("token preserved", ticks[0].token === INFY);
  eq("paise scaled to rupees", ticks[0].ltp, 1500.25);
}
{
  // 44-byte quote packet: token, ltp, lastqty, avg, vol, buyq, sellq, o, h, l, c
  const ticks = decode(frame([
    packet(44, [INFY, 150025, 10, 149900, 100000, 500, 600, 149000, 151000, 148500, 149500]),
  ]));
  eq("ltp from a quote packet", ticks[0].ltp, 1500.25);
  eq("open", ticks[0].open, 1490);
  eq("high", ticks[0].high, 1510);
  eq("low", ticks[0].low, 1485);
  eq("previous close (drives change %)", ticks[0].close, 1495);
  ok("last traded qty decoded", ticks[0].lastQty === 10, String(ticks[0].lastQty));
  eq("ATP (exchange VWAP) decoded", ticks[0].atp, 1499);
  ok("cumulative volume decoded", ticks[0].vol === 100000, String(ticks[0].vol));
}
{
  // 184-byte full packet with market depth
  const ints = new Array(46).fill(0);
  ints[0] = NIFTYFUT; ints[1] = 2400000;      // ltp 24000.00
  ints[7] = 2390000; ints[8] = 2410000; ints[9] = 2385000; ints[10] = 2395000;
  const b = packet(184, ints);
  const dv = new DataView(b);
  dv.setInt32(64, 50);        // bid[0] qty
  dv.setInt32(68, 2399900);   // bid[0] price -> 23999.00
  dv.setInt32(124, 75);       // ask[0] qty
  dv.setInt32(128, 2400100);  // ask[0] price -> 24001.00
  const ticks = decode(frame([b]));
  eq("full packet ltp", ticks[0].ltp, 24000);
  eq("best bid from depth", ticks[0].bid, 23999);
  eq("best ask from depth", ticks[0].ask, 24001);
  ok("bid is below ask", ticks[0].bid < ticks[0].ask);
  {
    // OI sits at offset 48 in the full packet.
    const b2 = packet(184, new Array(46).fill(0));
    const dv2 = new DataView(b2);
    dv2.setInt32(0, NIFTYFUT); dv2.setInt32(4, 2400000); dv2.setInt32(48, 4600000);
    const t2 = decode(frame([b2]));
    ok("open interest decoded from the full packet", t2[0].oi === 4600000, String(t2[0].oi));
  }
}
{
  // 28-byte index packet has a different layout
  const ticks = decode(frame([packet(28, [256265, 2436600, 2450000, 2420000, 2440000, 2439500, -2900])]));
  eq("index ltp", ticks[0].ltp, 24366);
  eq("index high", ticks[0].high, 24500);
  eq("index low", ticks[0].low, 24200);
  eq("index close", ticks[0].close, 24395);
}
{
  const ticks = decode(frame([packet(8, [INFY, 150000]), packet(8, [NIFTYFUT, 2400000])]));
  ok("multiple packets in one frame", ticks.length === 2);
}
{
  // Currency segment uses a different divisor (token & 0xff === 3)
  const usdinr = (1000 << 8) | 3;
  const ticks = decode(frame([packet(8, [usdinr, 878500000])]));
  eq("currency divisor applied", ticks[0].ltp, 87.85, 0.001);
}

console.log("\nmalformed frames must not throw");
{
  const cases = [
    ["empty buffer", new ArrayBuffer(0)],
    ["header only", new ArrayBuffer(2)],
    ["truncated packet", (() => { const b = new ArrayBuffer(6); new DataView(b).setInt16(0, 1); new DataView(b).setInt16(2, 44); return b; })()],
    ["absurd packet count", (() => { const b = new ArrayBuffer(4); new DataView(b).setInt16(0, 30000); return b; })()],
  ];
  for (const [name, buf] of cases) {
    let threw = null, out = null;
    try { out = decode(buf); } catch (e) { threw = e.message; }
    ok(`${name} returns [] rather than throwing`, !threw && Array.isArray(out), threw);
  }
}

/* ---- our own stream subscriptions through the tap ---- */
console.log("\nsubscribing through the tap");
{
  const WS = pageWin.WebSocket; // the wrapped class installed by the tap
  ok("WebSocket was wrapped by the tap", WS.name === "PDWebSocket", WS.name);

  const sock = new WS("wss://ws.kite.trade/?api_key=kitefront");

  // Before any binary frame, we don't know which socket is the ticker —
  // a subscribe request must not blow up, and must not send blindly.
  pageWin.dispatch("message", { source: vmWindow, data: { __paperdesk_subscribe: [408065] } });
  ok("no frames sent before the ticker is identified", sock.sent.length === 0, JSON.stringify(sock.sent));

  // A binary tick frame identifies the ticker socket…
  sock.fire("message", { data: frame([packet(8, [408065, 150000])]) });
  ok("binary frame marks the socket as the ticker AND replays wanted tokens",
    sock.sent.length === 2, String(sock.sent.length));
  const subMsg = JSON.parse(sock.sent[0]);
  const modeMsg = JSON.parse(sock.sent[1]);
  ok("subscribe message has Kite's shape", subMsg.a === "subscribe" && subMsg.v.includes(408065), sock.sent[0]);
  ok("mode message requests full depth", modeMsg.a === "mode" && modeMsg.v[0] === "full", sock.sent[1]);

  // New requests after identification go out immediately.
  pageWin.dispatch("message", { source: vmWindow, data: { __paperdesk_subscribe: [12345678] } });
  ok("later request sent straight away", sock.sent.length === 4, String(sock.sent.length));
  ok("later request carries the new token", JSON.parse(sock.sent[2]).v.includes(12345678));

  // Kite reconnects: a NEW socket delivers ticks → all wanted tokens replayed.
  const sock2 = new WS("wss://ws.kite.trade/?api_key=kitefront");
  sock.fire("close", {});
  sock2.fire("message", { data: frame([packet(8, [408065, 150100])]) });
  ok("reconnect replays every wanted token on the new socket", sock2.sent.length === 2, String(sock2.sent.length));
  const replay = JSON.parse(sock2.sent[0]);
  ok("replay includes both tokens", replay.v.includes(408065) && replay.v.includes(12345678), sock2.sent[0]);

  // Junk must be filtered.
  pageWin.dispatch("message", { source: vmWindow, data: { __paperdesk_subscribe: ["evil", -1, null] } });
  ok("non-numeric tokens are dropped", sock2.sent.length === 2, String(sock2.sent.length));

  // Only subscribe/mode frames were ever sent — nothing else, ever.
  const allSent = sock.sent.concat(sock2.sent).map((s) => JSON.parse(s).a);
  ok("only subscribe/mode frames were sent", allSent.every((a) => a === "subscribe" || a === "mode"), allSent.join(","));
}

/* ---- tick → price cache ---- */
console.log("\nticks reaching the engine");
const sb = {
  console, Date, Math, JSON, Number, Set, Object, Array,
  setTimeout, clearTimeout, setInterval, clearInterval,
  location: { origin: "https://kite.zerodha.com" },
  _posted: [],
  document: { cookie: "", hidden: false, querySelectorAll: () => [] },
  fetch: async () => { throw new Error("offline"); },
  chrome: { storage: { local: { get: async () => ({}), set: async () => {} } }, runtime: { id: "pdtestextensionid0000000000000", sendMessage: async () => ({ ok: false }) } },
};
sb.postMessage = (msg) => sb._posted.push(msg);
sb.window = sb;
vm.createContext(sb);
for (const f of ["core.js", "charges.js", "quotes.js", "engine.js", "bands.js", "flow.js", "chain.js", "replay.js", "hold.js"]) {
  vm.runInContext(fs.readFileSync(path.join(root, "src", f), "utf8"), sb, { filename: f });
}
const PD = sb.PD;
PD.state = PD.blankState();
PD.state.settings.enforceHours = false;
PD.save = () => {};

PD.Inst.loaded.NSE = [{ instrument_token: INFY, tradingsymbol: "INFY", exchange: "NSE", lot_size: 1 }];
PD.Inst.loaded.NFO = [{ instrument_token: NIFTYFUT, tradingsymbol: "NIFTY25AUGFUT", exchange: "NFO", lot_size: 25 }];
const mapped = PD.Q.buildTokenMap();
ok("token map built from the instrument dumps", mapped === 2, String(mapped));

{
  // subscribe() should immediately ask the page tap for the stream.
  sb._posted.length = 0;
  PD.Q.subscribe("NSE:INFY");
  ok("subscribe posts a stream request to the tap",
    sb._posted.length === 1 && sb._posted[0].__paperdesk_subscribe.includes(INFY),
    JSON.stringify(sb._posted));
  ok("unknown keys don't post junk", PD.Q.requestStream(["NSE:NOSUCH"]) === 0);
  const n = PD.Q.onTicks([{ token: INFY, ltp: 1500.25, close: 1495 }]);
  ok("subscribed instrument is priced", n === 1);
  eq("cache holds the tick price", PD.Q.ltp("NSE:INFY"), 1500.25);
  ok("feed marked live from the stream", PD.Q.status === "ws", PD.Q.status);
  ok("source recorded as ws", PD.Q.cache["NSE:INFY"].src === "ws");
}
{
  // Ticks for things we aren't tracking must not accumulate in memory.
  const before = Object.keys(PD.Q.cache).length;
  PD.Q.onTicks([{ token: NIFTYFUT, ltp: 24000 }]);
  ok("unsubscribed instruments are ignored", Object.keys(PD.Q.cache).length === before);
}
{
  // Unknown tokens (dump not loaded yet) shouldn't crash or poison the cache.
  const n = PD.Q.onTicks([{ token: 999999999, ltp: 42 }]);
  ok("unknown token ignored", n === 0);
}
{
  // A tick with no close must not wipe the previous close, or change% breaks.
  PD.Q.onTicks([{ token: INFY, ltp: 1502 }]);
  eq("previous close preserved across ltp-only ticks", PD.Q.cache["NSE:INFY"].close, 1495);
}
{
  // The engine must actually fill against a streamed price.
  PD.state.cash = 1000000;
  PD.state.settings.realistic = false;
  const o = PD.E.place({
    exchange: "NSE", tradingsymbol: "INFY", segment: "EQ",
    product: "MIS", side: "BUY", type: "LIMIT", qty: 10, price: 1501, lotSize: 1,
  });
  ok("limit order rests above a streamed price", o.status === "OPEN", o.message);
  PD.Q.onTicks([{ token: INFY, ltp: 1499 }]);
  PD.E.onTick();
  ok("stream tick triggers the fill", o.status === "COMPLETE", o.status);
  eq("filled at the streamed price", o.avgPrice, 1499);
}
(async () => {
  // While the stream is alive we must not fall back to the REST endpoint.
  PD.Q.wsLast = Date.now();
  let fetched = false;
  PD.Q.fetchQuotes = async () => { fetched = true; return {}; };
  await PD.Q.tick();
  ok("REST polling suppressed while ticks flow", !fetched);

  // The regression that showed "no feed" after market close: stream goes
  // quiet, REST gets polled, 400s, and stomps the status. Once ticks have
  // ever arrived, REST must stay off and the status must say "quiet".
  PD.Q.wsLast = Date.now() - 60000;
  PD.Q.status = "ws";
  await PD.Q.tick();
  ok("REST stays off once the stream has ever delivered", !fetched);
  ok("quiet stream reads as quiet, not down", PD.Q.status === "wsquiet", PD.Q.status);

  // A late tick after the quiet spell brings it straight back.
  PD.Q.onTicks([{ token: INFY, ltp: 1503 }]);
  ok("stream recovers to live on the next tick", PD.Q.status === "ws", PD.Q.status);

  // Only a genuinely tickless session (fresh boot) may try REST at all.
  PD.Q.wsTicks = 0;
  PD.Q.wsLast = 0;
  await PD.Q.tick();
  ok("REST may probe only when no tick has ever arrived", fetched);

  console.log(`\n${pass} passed, ${fail} failed\n`);
  process.exit(fail ? 1 : 0);
})();
