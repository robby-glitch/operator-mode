// tapemap/optflow/dext_face.mjs -- GOCHARTING'S PLACE, FILLED FROM DEXT (NOTEPAD A263, 9 Nov 2026).
//
// Her GoCharting subscription lapsed on 9 Nov. Everything TapeMap knew from GoCharting came through ONE door: the
// orderflow-desk extension read the NIFTY futures footprint, ran its engine (board, ranked marks, THE DECODER E1-E8,
// pushes, taps) and POSTed the tape to /api/frame. This process is that extension without a browser: it boots the SAME
// built bundle (orderflow-desk dist-v2/src/main.js, the way its test/shell.mjs does) in a fake page, feeds it the Dext
// NIFTY futures footprint the bridge already records (data/dext, 1-min candles with per-price buy/sell), and sends what
// it posts to the same door. Nothing in TapeMap changes how it reads: the decoder is GoCharting's decoder, line for line.
//
// What is NOT the same, said where it shows:
//   * Dext has no trade counts. The decoder's BADA PRINT words say "haath ?" instead of inventing one (two patches below,
//     checked at boot: a bundle that no longer matches refuses to start).
//   * Dext reaches TapeMap once a minute, 6 s after each minute closes (the bridge's ask), so a 5-min bar is posted closed
//     the moment its last minute is in (closeNewest, 17 Nov A415: the old wait for two minutes of the next slot put every
//     bar 3:01-3:26 behind the clock; since 4 Nov a minute changed after its first send 3 times in ~3,500).
//   * Dext once sided a 4,800-lot block opposite to Upstox and GoCharting (6 Nov 15:05). TapeMap keeps Upstox as the second
//     source on every flow read; this file decides nothing.
//
//   node optflow/dext_face.mjs                  live: today, POSTs to 127.0.0.1:8765/api/frame (start-v2.bat starts it)
//   node optflow/dext_face.mjs 2026-11-06 --dry  replay one past day, no POST; prints the decoder's events and the marks
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import net from "node:net";
import { fileURLToPath } from "node:url";

const BUNDLE = process.env.OFD_BUNDLE || "C:/Users/kaam/Desktop/Go charting/orderflow-desk/dist-v2/src/main.js";
const DATA = fileURLToPath(new URL("../data/dext", import.meta.url));
const RANK = fileURLToPath(new URL("../data/rank", import.meta.url));
const DOOR = "http://127.0.0.1:8765/api/frame", LOCK = 9231;   // LOCK: one instance, and stop.bat's handle (the bridge's 9230 pattern)
const LOT = 65, IST = 19800000, OPEN = 555, CLOSE = 930, POLL_MS = 1000, PRIORS = 5, PX = 100;   // POLL_MS: a stat call; feeds only on change   // PX: Dext prices carry 2 decimals
const SYM = "NIFTY-DEXT";                    // the session key's symbol: idx "NIFTY" to the server (main.js idxOf)
const ARG_DAY = process.argv.find((a) => /^\d{4}-\d{2}-\d{2}$/.test(a)), DRY = process.argv.includes("--dry");
const today = () => new Date(Date.now() + IST).toISOString().slice(0, 10);
const istMin = (ms) => { const d = new Date(ms + IST); return d.getUTCHours() * 60 + d.getUTCMinutes(); };
const hhmm = (ms) => new Date(ms + IST).toISOString().slice(11, 16);
const log = (...a) => console.log(new Date(Date.now() + IST).toISOString().slice(11, 19), ...a);

// ---- the bundle, with Dext's one known gap made honest (no trade counts in getOrderFlow)
const PATCHES = [
  ["function createPanel(", "function __panel("], ["function createOverlay(", "function __overlay("], ["function createRecorder(", "function __recorder("],
  ["const hands = e.trades === 1 ? 'ek haath' : e.trades + ' haath';", "const hands = !e.trades ? 'haath ?' : e.trades === 1 ? 'ek haath' : e.trades + ' haath';"],
  ["' in ' + (e.trades === 1 ? 'one trade' : e.trades + ' trades')", "(!e.trades ? ' (trade count not in the Dext feed)' : ' in ' + (e.trades === 1 ? 'one trade' : e.trades + ' trades'))"],
];
function bundle() {
  let src = fs.readFileSync(BUNDLE, "utf8");
  for (const [a, b] of PATCHES) {
    if (!src.includes(a)) throw new Error(`the bundle no longer contains: ${a.slice(0, 60)}... (rebuilt? update PATCHES)`);
    src = src.replace(a, b);
  }
  return src;
}

// ---- the Dext record: append-only jsonl, the last copy of a minute wins (dext_log.py); read incrementally
const files = new Map();
function rows(f) {
  let s = files.get(f);
  if (!s) files.set(f, (s = { pos: 0, rest: "", rows: new Map(), mtime: 0 }));
  let st;
  try { st = fs.statSync(f); } catch { return s; }
  if (st.size < s.pos) Object.assign(s, { pos: 0, rest: "", rows: new Map() });   // rewritten: read it again
  if (st.size > s.pos) {
    const fd = fs.openSync(f, "r"), buf = Buffer.alloc(st.size - s.pos);
    fs.readSync(fd, buf, 0, buf.length, s.pos); fs.closeSync(fd); s.pos = st.size;
    const lines = (s.rest + buf.toString("utf8")).split("\n");
    s.rest = lines.pop();                                    // a line still being written waits for the next read
    for (const l of lines) { try { const r = JSON.parse(l); if (Number.isFinite(r.t)) s.rows.set(r.t, r); } catch { /* torn line */ } }
    s.mtime = st.mtimeMs;
  }
  return s;
}
export function rowsAny(f) {                                        // a prior day may be gzipped (data-size job): read once
  if (fs.existsSync(f)) return rows(f).rows;
  const out = new Map();
  try { for (const l of zlib.gunzipSync(fs.readFileSync(f + ".gz")).toString("utf8").split("\n")) { try { const r = JSON.parse(l); if (Number.isFinite(r.t)) out.set(r.t, r); } catch { /* skip */ } } } catch { /* none */ }
  return out;
}

// the NIFTY future on a day: a "NIFTY ... FUT" key whose prices are the index's (> 5,000; an option chart mislabelled by the
// old grid-name bug prices in hundreds), the biggest file of them
function futKey(day) {
  let I = {};
  try { I = JSON.parse(fs.readFileSync(path.join(DATA, "instruments.json"), "utf8")); } catch { /* none yet */ }
  let best = null;
  for (const [k, v] of Object.entries(I)) {
    if (v.EXCH !== "NSE" || !/^NIFTY [A-Z]{3} FUT$/.test(String(v.name || ""))) continue;
    const f = path.join(DATA, `dext_${k}_${day}.jsonl`);
    let sz = 0;
    try { sz = fs.statSync(f).size; } catch { try { sz = fs.statSync(f + ".gz").size; } catch { continue; } }
    const one = [...rowsAny(f).values()].find((r) => r.high > 0);
    if (!one || one.high < 5000) continue;
    if (!best || sz > best.sz) best = { key: k, sz, ik: `NSE_FO|${v.SEC_ID}`, name: v.name };
  }
  return best;
}

// 1-min Dext candles (CONTRACTS) + 1-min getData OHLC -> 5-min bars, 09:15..15:25 (the 15:30 auction minutes are not the tape)
export function bars5(cand, ohlc) {
  const by = new Map();
  for (const c of cand.values()) {
    const m = istMin(c.t * 1000);
    if (m < OPEN || m >= CLOSE) continue;
    const t = (c.t - ((m - OPEN) % 5) * 60) * 1000;
    (by.get(t) || by.set(t, []).get(t)).push(c);
  }
  const out = [];
  for (const [t, mins] of [...by.entries()].sort((a, b) => a[0] - b[0])) {
    mins.sort((a, b) => a.t - b.t);
    let buy = 0, sell = 0, tot = 0, cum = 0, mx = 0, mn = 0, h = -Infinity, l = Infinity;
    const cells = new Map();
    for (const c of mins) {
      buy += c.buy_volume || 0; sell += c.sell_volume || 0; tot += c.total_volume || 0;
      cum += (c.buy_volume || 0) - (c.sell_volume || 0); mx = Math.max(mx, cum); mn = Math.min(mn, cum);   // [I] minute steps
      if (c.high > 0) h = Math.max(h, c.high);
      if (c.low > 0) l = Math.min(l, c.low);
      for (const L of c.levels || []) {
        if (!(L.price > 0)) continue;
        const q = cells.get(L.price) || { b: 0, s: 0 };
        q.b += L.buy_volume || 0; q.s += L.sell_volume || 0; cells.set(L.price, q);
      }
    }
    const ox = mins.map((c) => ohlc.get(c.t)).filter(Boolean);
    for (const r of ox) { if (r.h > 0) h = Math.max(h, r.h); if (r.l > 0) l = Math.min(l, r.l); }
    out.push({ t, n: mins.length, last: mins[mins.length - 1].t * 1000, buy, sell, tot, mx, mn,
      o: ox.length ? ox[0].o : null, c: ox.length ? ox[ox.length - 1].c : null, oi: ox.length ? ox[ox.length - 1].oi ?? null : null,
      h: h > -Infinity ? h : null, l: l < Infinity ? l : null,
      cells: [...cells.entries()].map(([p, q]) => ({ p, ...q })) });
  }
  return out;
}

// LIVE, the bundle takes the newest bar it is fed as the forming one (main.js `closed`). A slot holding its last minute
// (slot + 4 min; the bridge sends closed minutes only) is done, so an empty bar for the next slot follows it and the slot
// is posted closed at once. The empty bar is the page's forming bar only -- tape_log never writes a forming bar -- and the
// next real minute replaces it. A replay is fed as it is.
export function closeNewest(bs, live) {
  const b = bs[bs.length - 1];
  if (!live || !b || b.last !== b.t + 240000) return bs;
  return [...bs, { t: b.t + 300000, n: 0, last: null, buy: 0, sell: 0, tot: 0, mx: 0, mn: 0,
    o: b.c, h: b.c, l: b.c, c: b.c, oi: b.oi, cells: [] }];
}

// GoCharting's own worker messages (adapter.js reads these): the footprint and the OHLC, joined on symbol + time
export const fpMsg = (bs, date) => ({ action: "FOOTPRINT/V2", content: { out: {
  fp_day: { tick_size: 0.05, price_precision: 2, volume_size_incr: LOT }, request: { symbol: SYM, interval: "5m", date },
  candles: bs.map((b) => ({ date: b.t,
    footprint: b.cells.map((r) => ({ level: Math.round(r.p * PX), buy: { trades: 0, volume: r.b }, sell: { trades: 0, volume: r.s } })),
    totals: { overall: { volume: b.tot }, buy: { trades: 0 }, sell: { trades: 0 } },
    ending_summary: { total_buy: b.buy, total_sell: b.sell, close_delta: b.buy - b.sell, max_delta: b.mx, min_delta: b.mn,
      high: b.h != null ? Math.round(b.h * PX) : null, low: b.l != null ? Math.round(b.l * PX) : null } })) } } });
export const ohlcMsg = (bs) => ({ action: "OHLC_DATA", content: { charts: { dext: { symbol: SYM,
  mainChartData: bs.map((b) => ({ date: b.t, open: b.o, high: b.h, low: b.l, close: b.c, volume: b.tot, open_interest: b.oi })) } } } });

// ---- the page main.js runs in (test/shell.mjs's fake page, with real timers)
export function page(onPost) {
  const listeners = {};
  const el = () => { const e = { style: {}, dataset: {}, children: [], className: "", textContent: "", innerHTML: "", hidden: false,
    appendChild(c) { this.children.push(c); return c; }, remove() {}, addEventListener() {},
    querySelector: () => el(), querySelectorAll: () => [], getBoundingClientRect: () => ({ left: 1200, top: 0, width: 300, height: 900 }),
    attachShadow() { this.shadow = { innerHTML: "", getElementById: () => el(), querySelector: () => el(), querySelectorAll: () => [] }; return this.shadow; },
    getContext: () => new Proxy({}, { get: () => () => ({ width: 10 }) }) }; return e; };
  const store = {};
  const win = {
    document: { body: el(), createElement: () => el(), getElementById: () => null, addEventListener() {}, querySelector: () => null,
      fonts: { ready: Promise.resolve() }, visibilityState: "visible" },
    devicePixelRatio: 1, innerWidth: 1500, innerHeight: 900,
    localStorage: { getItem: (k) => store[k] ?? null, setItem: (k, v) => { store[k] = String(v); }, removeItem: (k) => { delete store[k]; } },
    addEventListener(k, f) { (listeners[k] = listeners[k] || []).push(f); }, dispatchEvent() {},
    postMessage(m) { if (m && m.__ofdOut) onPost(m.__ofdOut); },
    fire(data) { (listeners.message || []).forEach((f) => f({ source: win, data })); },
    requestAnimationFrame: () => 0, CanvasRenderingContext2D: function () {}, indexedDB: { open: () => ({}) }, speechSynthesis: null, Worker: function () {},
  };
  win.window = win; win.self = win; win.globalThis = win;
  win.createPanel = (initial) => ({ render: (m) => { win.model = m; }, on() {}, left: () => 1200, host: { getBoundingClientRect: () => ({ left: 1200 }) }, destroy() {},
    settings: () => ({ symbol: SYM, mySide: 0, lotSize: LOT, imbRatio: 3, sound: false, pocket: true, levels: true, nodes: true, marks: true, cells: false, ...initial }) });
  win.createOverlay = () => ({ set() {}, stop() {}, rowAuto: () => ({ rowSize: 5, anchor: 0 }), diag: () => ({ price: null, time: null }) });
  win.createRecorder = () => ({ saveBar() {}, saveEvent() {}, sessions: async () => [], load: async () => ({}), exportJSON: async () => 0 });
  const tap = { stats: { frames: 0, workers: 1, attached: true }, attach(fn) { tap.fn = fn; } };
  win.__ofdTap = tap;
  const timers = { setInterval: DRY ? (f, ms) => { if (ms === 250) win.loop = f; return 1; } : setInterval,   // main.js's loop runs every 250 ms clearInterval: DRY ? () => {} : clearInterval,
    setTimeout: DRY ? (f) => { try { f(); } catch { /* ignore */ } return 1; } : setTimeout };
  new Function("window", "document", "localStorage", "requestAnimationFrame", "setInterval", "clearInterval", "setTimeout", "CanvasRenderingContext2D",
    "createPanel", "createOverlay", "createRecorder", "indexedDB", "speechSynthesis", bundle())(
    win, win.document, win.localStorage, win.requestAnimationFrame, timers.setInterval, timers.clearInterval, timers.setTimeout, win.CanvasRenderingContext2D,
    win.createPanel, win.createOverlay, win.createRecorder, win.indexedDB, null);
  win.feed = (msg, at) => { tap.stats.frames++; tap.fn({ at, msg }); };
  return win;
}

// ---- the wire: what main.js posts goes to TapeMap's frame door with its source and contract; the reply goes back in
let cur = null, lastPost = 0, posts = 0, lastWhy = null, inFlight = false;
const inSession = () => { const m = istMin(Date.now()), d = new Date(Date.now() + IST).getUTCDay(); return d > 0 && d < 6 && m >= 540 && m <= 950; };
async function send(win, doc) {
  // ponytail: outside 09:00-15:50 one post a minute keeps the after-close snapshot fresh without a post a second all night
  if (inFlight || (!inSession() && Date.now() - lastPost < 60000)) return win.fire({ __ofdFrame: { ok: false, why: "waiting" } });
  inFlight = true; lastPost = Date.now();
  const ac = new AbortController(), to = setTimeout(() => ac.abort(), 8000);
  let reply;
  try {
    const r = await fetch(DOOR, { method: "POST", headers: { "Content-Type": "text/plain" }, body: JSON.stringify(doc), signal: ac.signal });
    reply = await r.json();
  } catch (e) { reply = { ok: false, why: "TapeMap did not answer: " + (e && e.message) }; }
  clearTimeout(to); inFlight = false; posts++;
  if (reply.ok) lastWhy = null; else if (reply.why !== lastWhy) log("frame refused:", (lastWhy = reply.why));
  win.fire({ __ofdFrame: reply });
}

function feedDay(win, day, at, live) {
  const fk = futKey(day);
  if (!fk) return null;
  const bs = bars5(rowsAny(path.join(DATA, `dext_${fk.key}_${day}.jsonl`)), rowsAny(path.join(DATA, `dext_ohlc_${fk.key}_${day}.jsonl`)));
  if (!bs.length) return fk;
  const fed = closeNewest(bs, live);                         // A415: a done slot is posted closed at once
  win.feed(ohlcMsg(fed), at);
  win.feed(fpMsg(fed, day), at);
  return { ...fk, bars: bs.length, last: bs[bs.length - 1] };
}

function priorDays(day) {                                      // the last PRIORS recorded days before `day` that have the future
  const days = new Set();
  for (const f of fs.readdirSync(DATA)) { const m = /^dext_NSE-\d+_(\d{4}-\d\d-\d\d)\.jsonl(\.gz)?$/.exec(f); if (m && m[1] < day) days.add(m[1]); }
  return [...days].sort().reverse().filter((d) => futKey(d)).slice(0, PRIORS).reverse();
}

function main() {
  const day0 = ARG_DAY || today();
  let lastDoc = null;
  const win = page((doc) => {
    const out = { ...doc, src: "dext", ik: cur && cur.ik };
    if (DRY) { lastDoc = out; return; }
    send(win, out);
  });
  const prime = (day) => {
    for (const d of priorDays(day)) feedDay(win, d, Date.now(), false);   // PDH / PDL / PDC and the 5-day priors, as GoCharting's history
    cur = { day, ik: null, mtime: 0 };
  };
  if (DRY) {
    prime(day0);
    const fk = feedDay(win, day0, Date.now(), false);
    if (!fk) { console.log(`no Dext NIFTY future recorded on ${day0}`); return; }
    cur.ik = fk.ik;
    try {                                                     // the rank reference TapeMap would hand the page for this day
      const ref = JSON.parse(fs.readFileSync(path.join(RANK, `rank_ref_NIFTY_${day0}.json`), "utf8")); delete ref.read;
      win.fire({ __ofdFrame: { ok: true, idx: "NIFTY", day: day0, rank_ref: ref, rank_ref_id: ref.id } });
    } catch { console.log("(no rank_ref for this day: marks rank '?')"); }
    win.loop(); win.loop();
    if (!lastDoc) { console.log("main.js posted nothing:", win.model && (win.model.waiting || win.model.diag || win.model.status)); return; }
    const ev = (lastDoc && lastDoc.decoder && lastDoc.decoder.events) || [];
    console.log(JSON.stringify({ day: day0, ik: fk.ik, bars: (lastDoc && lastDoc.closed || []).length, events: ev.length, marks2: (lastDoc && lastDoc.marks2 || []).length,
      board_events: (lastDoc && lastDoc.events || []).length, push: lastDoc && lastDoc.push }));
    for (const e of ev) console.log(`${e.time} ${e.kind} ${e.side > 0 ? "▲" : "▼"} ${e.p} ${e.state} | ${e.chip}`);
    if (process.argv.includes("--doc")) fs.writeFileSync(process.argv[process.argv.indexOf("--doc") + 1], JSON.stringify(lastDoc));
    return;
  }
  log(`dext_face: bundle ${BUNDLE}`);
  let said = null;
  const tick = () => {
    try {
      const day = today();
      if (!cur || cur.day !== day) prime(day);
      const fk = futKey(day);
      const say = (s) => { if (s !== said) log((said = s)); };
      if (!fk) return say(`no Dext NIFTY future recorded for ${day} yet (Dext app + bridge running?)`);
      const f = path.join(DATA, `dext_${fk.key}_${day}.jsonl`), mt = rows(f).mtime;
      if (mt === cur.mtime) return;                          // nothing new from the bridge
      cur.mtime = mt; cur.ik = fk.ik;
      const r = feedDay(win, day, mt, true);
      if (r && r.last) say(`${fk.name} ${fk.ik}: ${r.bars} bars, newest ${hhmm(r.last.t)} (${r.last.n} min) · posts ${posts}`);
    } catch (e) { log("tick error:", e && e.stack || e); }
  };
  tick();
  setInterval(tick, POLL_MS);
}

const MAIN = path.resolve(process.argv[1] || "").toLowerCase() === fileURLToPath(import.meta.url).toLowerCase();
if (!MAIN) { /* imported (test_dext_face.py): the functions only, never a second face */ }
else if (DRY) main();
else net.createServer().once("error", () => { log("dext_face is already running (port 9231 taken): this one exits"); process.exit(0); })
  .listen(LOCK, "127.0.0.1", main);
