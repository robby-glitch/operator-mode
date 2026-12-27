/* jarvis7.check.js: node jarvis7.check.js [file.json ...]   the marked chart's own test, no page and no server. For each saved day:
     1 LIVE = REPLAY  the day cut at minute m (what a live frame holds then) draws the same screen as the whole day scrubbed to m
     2 FORMING        a minute still forming shows nothing of its own close, lots, OI or answers
     3 WORDS          no NaN, undefined, null or minus zero in anything printed; a number and its words never disagree
     5 MISSING        with order flow and the chain cut out for half an hour, nothing reads as zero, steady or level
     4 SIGNALS        a signal is not on the chart before its 3-minute bar has closed; once its stop trades it is over, points frozen
   test_jarvis7.py runs it. Exit code 1 and the first cases when something differs. */
"use strict";
const fs = require("fs"), path = require("path"), J = require("./jarvis7-read.js");
const DIR = __dirname, files = process.argv.slice(2).length ? process.argv.slice(2) : ["jarvis6-day-2026-11-25.json", "jarvis6-day-2026-11-20.json", "data_30oct_fill.json"].map(f => path.join(DIR, f));
const LAY = {money: true, writers: true, story: true, zones: true, walls: true, index: true}, box = {w: 752, h: 352, mw: 905};
const st = o => Object.assign({f: 1, v: 0, sel: null, chap: null, ask: null, trade: null, lay: LAY}, o);
const bad = {}, hit = (k, w) => { (bad[k] = bad[k] || []).push(w); };
const clone = x => JSON.parse(JSON.stringify(x)), hm = m => J.T(m);
// the day as a live frame would hold it when minute m has just closed
function cut(raw, m) {
  const d = clone(raw), last = hm(m);
  if (!d.mins) { const n = d.o.length; for (const k in d) if (Array.isArray(d[k]) && d[k].length >= n - 1 && d[k].length <= n + 1 && k !== "speed") d[k] = d[k].slice(0, m + 1);
    for (const s of ["ce", "pe"]) for (const k in d.chain[s]) d.chain[s][k] = d.chain[s][k].slice(0, m + 1);
    const kn = {bada: x => Math.floor(x[4]) <= m, pushes: x => (x.am - x.m < 4 ? x.am + 1 : x.am) <= m, signals: x => x.m + 2 <= m, zcards: () => true, sides: x => x[0] <= m, decode: x => x[0] <= m, zarm: x => x[0] + 2 <= m, words: x => x[0] <= m};
    for (const k in kn) d[k] = (d[k] || []).filter(kn[k]); return d; }
  const n = d.mins.filter(t => t <= last).length; for (const k in d) if (Array.isArray(d[k]) && d[k].length === d.mins.length && k !== "mins") d[k] = d[k].slice(0, n); d.mins = d.mins.slice(0, n);
  for (const t in d.ladder) if (t > last) delete d.ladder[t]; const ok = t => t != null && String(t).slice(0, 5) <= last;
  d.pushes = d.pushes.filter(p => p.t <= last).map(p => ok(p.held_at || p.am) ? p : Object.assign(p, {ans: null, held: null, held_m: null, am: null, chg: null})); d.sides = d.sides.filter(s => s.t <= last); d.zone = d.zone.filter(z => J.M(z.t) + 2 <= m); if (d._exec) d.exec = d._exec[last] || d.exec; delete d._exec; return d; }
const show = V => JSON.stringify([V.P, V.say, V.strip, V.labs, V.small, V.lane, V.chapters, V.money, V.sigl, V.mk, V.tri, V.lines, V.cts, V.G, V.vw, V.zUp, V.zDn, V.WP, V.IX, V.lad, V.ceP, V.fu, V.fd, V.mp, V.qt, V.a3, V.cks], (k, v) => typeof v === "function" || k === "f" && typeof v === "object" ? undefined : v);
const BROKEN = /NaN|undefined|Infinity|"null|null"|[+−-]0(?![\d.,:×])/;
let screens = 0;
for (const f of files) {
  const raw = JSON.parse(fs.readFileSync(f, "utf8")), D = J.dayOf(raw), name = path.basename(f), n = D.c.length; J.boot(D);
  const trades = [[1, 40], [-1, 90], [1, 170], [-1, 196]].filter(x => x[1] < n).map(([side, m]) => { const b = J.boot(D).B[m], px = D.c[m]; return {m, f: 1, side, px, line: J.firstLine(D, m, side, px, b, {lo: D.l[m], hi: D.h[m]}), moves: [], own: side === b.side}; });
  for (let m = 1; m < n; m += 7) {
    const C = J.dayOf(cut(raw, m)); J.boot(C);
    for (const o of [{}, {v: 1}, {v: 2}, {ask: "money"}, {ask: "who"}, {ask: "wrong"}, {trade: trades.filter(t => t.m <= m).pop() || null}]) {
      const V = J.model(D, st(Object.assign({m}, o)), box), W = J.model(C, st(Object.assign({m}, o)), box), a = show(V), b = show(W); screens++;
      if (a !== b) { let i = 0; while (a[i] === b[i]) i++; hit("live is not the replay", `${name} ${hm(m)} ${JSON.stringify(o).slice(0, 60)}\n     replay …${a.slice(Math.max(0, i - 70), i + 50)}\n     live   …${b.slice(Math.max(0, i - 20), i + 50)}`); }
      if (BROKEN.test(a)) hit("broken text", `${name} ${hm(m)} ${(/.{0,40}(?:NaN|undefined|Infinity|"null|null"|[+−-]0(?![\d.,:×])).{0,15}/.exec(a) || [""])[0]}`);
      if (V.labs.length > 3) hit("more than three labels", `${name} ${hm(m)}`);
      for (const l of V.labs) if (!l.sig && l.nw && /went (with|against) it/.test(l.sub) && /went with it/.test(l.sub) !== ((l.nw[0] === "+") === l.s > 0)) hit("a number and its words disagree", `${name} ${hm(m)} ${l.head} ${l.nw} ${l.sub}`);
      if (V.P.hit && /away/.test(V.say.t)) hit("a distance after the line traded", `${name} ${hm(m)}`);
      if (V.tr && !V.P.hit && V.P.v === "TURNING" && V.P.pts <= 0) hit("TURNING on a trade in loss", `${name} ${hm(m)} ${V.P.s}`);
      if (V.tr && /^(Your side has it|It is against you)/.test(V.say.lead)) { const a = V.cks.filter(c => c.i === "✓").length, b = V.cks.filter(c => c.i === "✕").length; if (/^Your/.test(V.say.lead) ? a <= b : b <= a) hit("a verdict nothing on screen supports", `${name} ${hm(m)} ${V.say.lead} ${a}/${b}`); }
      if (V.lane.some((c, i) => i && c.x < V.lane[i - 1].x + V.lane[i - 1].w - 1)) hit("story boxes on top of each other", `${name} ${hm(m)}`);
      for (let i = 1; i < V.chapters.length; i++) if (V.chapters[i].h === V.chapters[i - 1].h) hit("two chapters in a row with one name", `${name} ${hm(m)} ${V.chapters[i].h}`);
    }
    if (m > 1) { const F = clone(raw), Z = J.dayOf(F); J.boot(Z); Z.d[m] = 9999; Z.dr[m] = 9999; Z.oi[m] = 1; Z.s[m] = 1; if (Z.vw[m] != null) Z.vw[m] = 1; Z.bn[m] = 1; Z.sx[m] = 1; Z.oif[m] = [9, -9, 9, -9]; Z.spd[m] = [9, 1, -9, 1]; for (const a of [...Z.ce, ...Z.pe]) a[m] = 777;
      const a = show(J.model(D, st({m, f: .5}), box)), b = show(J.model(Z, st({m, f: .5}), box)); screens++; if (a !== b) { let i = 0; while (a[i] === b[i]) i++; hit("a forming minute shows its own close", `${name} ${hm(m)} …${a.slice(Math.max(0, i - 60), i + 40)}`); } }
  }
  for (const g of D.sig) {
    const at = m => J.model(D, st({m}), box).sgs.find(x => x.id === g.id), before = at(g.k - 1), on = at(g.k); if (before) hit("a signal before its bar closed", `${name} ${hm(g.m)}`); if (!on) hit("a signal missing at its close", `${name} ${hm(g.m)}`);
    const e = g.end ? Math.min(g.end.m, g.xm) : g.xm;
    if (g.word === "TAKE" && e < n && e <= J.FLAT) { const was = at(e - 1), now = at(e), later = at(Math.min(n - 1, e + 60)); if (e - 1 >= g.k && (!was || !was.on)) hit("an open trade that looks over", `${name} ${hm(g.m)}`); if (!now || now.on || !now.z.end) hit("a finished trade that looks open", `${name} ${hm(g.m)}`); if (later && later.fix !== now.fix) hit("points that move after the exit", `${name} ${hm(g.m)} ${now.fix} ${later.fix}`); }
  }
}
// 5 MISSING  order flow and the option chain cut out for half an hour: nothing may read as zero, steady or level, and nothing is made up
for (const f of new Set(files.slice(0, 1).concat(files.filter(f => /data_|frame/.test(f))))) {
  const raw = JSON.parse(fs.readFileSync(f, "utf8")), name = path.basename(f), a = 200, b = 230, G = clone(raw), n = (raw.mins || raw.o).length; if (n < 240) continue;
  for (let i = a; i < b; i++) { if (G.delta) G.delta[i] = null; if (G.flow) G.flow[i] = null; if (G.mins) delete G.ladder[G.mins[i]]; else for (const s of ["ce", "pe"]) for (const k in G.chain[s]) G.chain[s][k][i] = null; }
  const Z = J.dayOf(G); J.boot(Z); for (const m of [a + 6, a + 15, b - 1]) for (const o of [{}, {ask: "who"}, {ask: "wrong"}, {trade: {m: a - 20, f: 1, side: 1, px: Z.c[a - 20], line: null, moves: [], own: true}}]) { const V = J.model(Z, st(Object.assign({m}, o)), box), t = [V.P.s, V.P.rs, V.say.lead, V.say.t].concat(V.strip.flatMap(g => g.c.filter(c => /^(Flow|OI Flow|Speed)$/.test(c.n)).map(c => c.a + " " + c.b)), V.cks.filter(c => c.k !== "All three" && c.k !== "Price").map(c => c.t)).join(" | "); screens++;
    if (/buyers 0|sellers 0|about level|steady|adding|closing|unchanged|[+−]?\b0 L\b/.test(t)) hit("missing data that reads as a number", `${name} ${hm(m)} ${JSON.stringify(o).slice(0, 20)} ${t.slice(0, 260)}`); if (!/not read|no chain/.test(t)) hit("missing data that is not said", `${name} ${hm(m)} ${t.slice(0, 200)}`); }
}
const k = Object.keys(bad); console.log(`${screens} screens, ${files.length} days, ${k.length} kinds of fault`); for (const x of k) console.log(`  ${bad[x].length} x ${x}\n    ${bad[x].slice(0, 2).join("\n    ")}`);
process.exit(k.length ? 1 : 0);
