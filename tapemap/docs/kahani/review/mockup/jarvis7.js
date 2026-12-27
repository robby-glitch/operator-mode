/* jarvis7.js: the marked chart's screen, on top of jarvis3's live copy (jarvis7.html, made from jarvis3-live.html). jarvis3 keeps the clock (t, seek, setPlay), the
   live frame (D, swapped every 20 s), the card, the commands and the voice; this file draws D through jarvis7-read.js instead of the
   old canvas, and adds the feeds the tabs use. One button (Old view) puts jarvis3's own screen back, unchanged.
   Read only: it GETs, and the ask box sends her words to the same command door jarvis3 uses. Nothing here is an order. */
(() => {
"use strict";
const J = window.J7R, C = J.COL, doc = document, el = id => doc.getElementById(id);
const LS7 = {get: k => { try { return JSON.parse(localStorage.getItem("jarvis7." + k)); } catch (e) { return null; } },
  set: (k, v) => { try { v == null ? localStorage.removeItem("jarvis7." + k) : localStorage.setItem("jarvis7." + k, JSON.stringify(v)); } catch (e) { /* no storage: it lasts this page */ } }};
const LAYS = ["money", "writers", "story", "zones", "walls", "index"];
const S = {on: LS7.get("on") !== false, v: 0, v0: 0, sel: null, chap: null, ask: null, list: "story", trade: null, srv: null, reply: null,
  lay: Object.assign(Object.fromEntries(LAYS.map(k => [k, true])), LS7.get("lay") || {}), n: 0};
const X = {why: {}};                                      // the other tabs' feeds, and why one is missing
let RUN = null, DAY = null, FR = null, TK = null, V = null, key = "", box = {w: 0, h: 0, mw: 0}, tradeKey = "";
const bump = () => { S.n++; };
const set = o => { Object.assign(S, o); bump(); };
const CLR = {sel: null, chap: null, ask: null};

/* ------------------------------------------------------------ the page's bones -- */
const mc = doc.createElement("div"); mc.id = "mc";
mc.innerHTML = `<div class="mc-strip" id="mcStrip"></div><div class="mc-body"><div class="mc-left">
  <div class="mc-card" id="mcCard"><div class="mc-marks" id="mcMarks"></div><div class="mc-say" id="mcSay"></div><div class="mc-lane" id="mcLane"></div><div id="mcTalk"></div>
    <div class="mc-ladh" id="mcLadh"></div>
    <div class="mc-plot" id="mcPlot"><svg id="mcSvg" aria-hidden="true"></svg><div id="mcOver"></div></div><div class="mc-axis" id="mcAxis"></div><div class="mc-lad" id="mcLad"></div>
    <div class="mc-lots" id="mcLots"></div><div class="mc-lott" id="mcLott"></div><div class="mc-ticks" id="mcTicks"></div></div>
  <div class="mc-mapw"><div class="mc-play" id="mcPlay"></div><div class="mc-map" id="mcMap"><div id="mcMapIn"></div><input type="range" id="mcScrub" min="0" max="${J.LAST}" step="1" aria-label="Move to a minute of the day"></div></div></div>
  <aside class="mc-side"><div id="mcHead" class="mc-head"></div><div id="mcTwo" class="mc-two"></div><div id="mcTr"></div><div id="mcLt" class="mc-lt"></div><div id="mcList" class="mc-list"></div>
    <div class="mc-foot"><div class="mc-rep" id="mcRep" hidden></div><div class="mc-as" id="mcAs"></div><form class="mc-cmd" id="mcCmd" autocomplete="off"><input id="mcIn" placeholder="Ask, or: line 25900f, watch 25800s" aria-label="Ask Jarvis, or give a command"></form></div></aside></div>`;
doc.querySelector("main").after(mc);
const bar = doc.querySelector("header.bar"), mk = (h, before) => { const t = doc.createElement("template"); t.innerHTML = h.trim(); const n = t.content.firstChild; before ? bar.insertBefore(n, before) : bar.appendChild(n); return n; };
mk(`<span id="mcBadge"></span>`, el("clock"));
mk(`<button id="mcOld" title="the marked chart">New view</button>`);
mk(`<details id="mcMore"><summary>More</summary><div id="mcMoreIn"></div></details>`, doc.querySelector(".quotes"));
mk(`<div id="mcQ"></div>`);
// jarvis3's own buttons, moved where this view needs them and put back for the old one
const spd = doc.querySelector("[data-sp]").parentNode, MOVED = [[el("play"), "mcPlay"], [spd, "mcPlay"], [el("voice"), "mcMoreIn"], [el("walk"), "mcMoreIn"], [el("aikey"), "mcMoreIn"], [el("mcOld"), "mcMoreIn"], [el("jvstrip"), "mcTalk"]].filter(x => x[0])
  .map(([n, to]) => { const hold = doc.createComment("jarvis7"); n.before(hold); return {n, to, hold}; });
function view(on) {
  S.on = on; LS7.set("on", on); doc.body.classList.toggle("mc", on);
  for (const x of MOVED) on ? el(x.to).append(x.n) : x.hold.after(x.n);
  if (LIVE) for (const n of [el("play"), spd, el("mcPlay")]) n.style.display = on ? "none" : "";     // live has no replay to play
  el("mcOld").textContent = on ? "Old view" : "New view"; el("mcOld").title = on ? "jarvis3's own screen: the event log, the full call card, the walk" : "the marked chart";
  el("mcMore").open = false; key = ""; if (!on && D) { el("intro").hidden = true; fit(); renderMinute(cur(), true); }
}

/* ------------------------------------------------------------ small html -- */
const h = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;"}[c]));
const put = (id, html) => { const n = el(id); if (n._h !== html) { n._h = html; n.innerHTML = html; } return n; };
const path = (d, a) => d ? `<path d="${d}" ${a}/>` : "";
const line = (d, c, w, dash, o) => path(d, `fill="none" stroke="${c}" stroke-width="${w}"${dash ? ` stroke-dasharray="${dash}"` : ""}${o ? ` stroke-opacity="${o}"` : ""}`);

/* ------------------------------------------------------------ draw one minute -- */
function draw7(V) {
  const L = S.lay, up = C.CU, dn = C.CD, W = box.w, H = box.h;
  put("mcQ", `<span class="q"><span class="n" style="color:#6b7280">${h(DAY.idx)}</span><span class="big" style="color:${V.pxC}">${V.px}</span><span class="p" style="color:${V.pxC}" title="${h(V.pdT)}">${V.pd}</span><span class="v" style="color:#6b7280;font-weight:500" title="${h(V.spT)}">${V.spot}</span>${V.tickNote ? `<span class="tn">${V.tickNote}</span>` : ""}</span>`
    + V.qt.map(q => `<span class="q"><span class="n" style="color:${q.c}">${q.n}</span><span class="v" style="color:${q.vc}">${q.v}</span><span class="p" style="color:${q.dc}">${q.d}</span></span>`).join("")
    + (V.hasA3 ? `<span class="a3" title="the three indices over the last 10 minutes" style="border-color:${V.a3.bd};background:${V.a3.bg};color:${V.a3.fg}">${V.a3.t}</span>` : ""));
  el("mcStrip").classList.toggle("past", V.past);
  put("mcStrip", V.strip.map(g => `<div class="mc-g" style="flex:${g.fx} 1 0"><i>${h(g.g)}</i><div>${g.c.map(c => `<div class="mc-c" title="${h(c.title)}" style="border-color:${c.bd};border-style:${c.st};background:${c.bg}"><em><u class="${c.src ? "w" : ""}">${c.n}</u> <i style="color:${c.fg}">${c.ar}</i>${c.tag ? ` <s>${c.tag}</s>` : ""}</em><b style="color:${c.fg}">${h(c.a)}</b><span>${h(c.b)}</span></div>`).join("")}</div></div>`).join(""));
  const LN = [["money", "Big money", "●"], ["writers", "Option OI", "■"], ["story", "Story", "①"], ["zones", "Zones and signals", "▲"], ["walls", "Walls", "━"], ["index", DAY.pn.join(", "), "╱"]];
  put("mcMarks", `<span>Marks</span>` + LN.map(([k, t, g]) => `<button class="mc-t${L[k] ? " on" : ""}" aria-pressed="${L[k]}" data-a="lay:${k}"><i>${g}</i> ${t}</button>`).join("")
    + `<div class="mc-v">${["Day", "90 min", "45 min"].map((t, i) => `<button class="mc-t${S.v === i ? " on" : ""}" aria-pressed="${S.v === i}" data-a="v:${i}">${t}</button>`).join("")}</div>`);
  const behind = LIVE && !follow();
  put("mcSay", `<span class="mc-orb"></span><p><b>${h(V.say.lead)}</b> ${h(V.say.t)}</p>` + (V.past ? `<button class="mc-back" data-a="back">Back to now</button>` : behind ? `<button class="mc-back" data-a="live">Back to live</button>` : ""));
  el("mcSay").classList.toggle("blind", !!V.blind);
  put("mcLane", V.lane.map(c => `<button data-a="chap:${c.n}" title="${h(c.title)}" style="left:${c.x}px;width:${c.w}px;border-color:${c.bd};background:${c.bg}"><span class="mc-n">${c.n}</span><span>${h(c.t)}</span></button>`).join(""));
  const z = L.zones, svg = (V.hasShade ? `<rect x="${V.shx}" y="0" width="${V.shw}" height="${H}" fill="#fbeee8"/>` : "")
    + V.holes.map(x => `<rect x="${x.x}" y="0" width="${x.w}" height="${H}" fill="url(#mcH)"/>`).join("") + V.myZ.map(x => `<rect x="0" y="${x.y}" width="${W}" height="${x.h}" fill="#7c3aed" fill-opacity=".08"/>`).join("")
    + line(V.grid, "#eeebe4", 1) + (z ? path(V.zUp, `fill="${dn}" fill-opacity=".09"`) + path(V.zDn, `fill="${up}" fill-opacity=".09"`) + line(V.za, dn, 1, "3 3", .45) + line(V.zc, up, 1, "3 3", .5) + line(V.vw, "#8a8f99", 1.6) + line(V.lvP, "#b9b3a0", 1, "1 4") : "")
    + line(V.sepP, C.ORB, 1, "2 4", .55) + line(V.WP.u, dn, 2.4, "", .8) + line(V.WP.ul, dn, 1.6, "4 3") + line(V.WP.d, up, 2.4, "", .8) + line(V.WP.dl, up, 1.6, "4 3")
    + (L.index ? V.IX.map(x => line(x.p, x.c, 1.3, "", V.ixo)).join("") : "") + V.lines.map(x => line(x.p, x.c, 1.8, "7 4")).join("")
    + V.mk.map(x => x.ho ? `<rect x="${x.hx}" y="${x.hy}" width="${x.hw}" height="${x.hh}" rx="3" fill="${x.col}" fill-opacity="${x.ho}"/>` : "").join("")
    + line(V.G.wu, up, 1) + line(V.G.wd, dn, 1) + path(V.G.cu, `fill="${up}"`) + path(V.G.cd, `fill="${dn}"`)
    + line(V.myP, "#6d28d9", 1.3, "5 3") + line(V.stP, "#b57a12", 1.2, "3 3") + line(V.lnP, C.INK, V.lnW, V.lnD) + line(V.offP, C.INK, 1.2, "2 4") + line(V.lead, C.INK, 1, "", .55) + line(V.tl, "#b57a12", 1)
    + V.tri.map(x => path(x.p, `fill="${x.f}" stroke="${x.c}" stroke-width="1.3"`)).join("")
    + V.mk.map(x => { const a = `fill="${x.col}" fill-opacity="${x.fo}" stroke="${x.col}" stroke-width="${x.sw}"`; return x.ci ? `<circle cx="${x.x}" cy="${x.y}" r="${x.r}" ${a}/>` : x.sq ? `<rect x="${x.sx}" y="${x.sy}" width="${x.sd}" height="${x.sd}" rx="2" ${a}/>` : `<path d="${x.dp}" ${a}/>`; }).join("")
    + path(V.enP, `fill="#7c3aed"`) + `<circle class="mc-dot" cx="${V.lx}" cy="${V.lyy}" r="4" fill="${C.ORB}"/><circle cx="${V.lx}" cy="${V.lyy}" r="3.6" fill="${C.ORB}" stroke="#fff" stroke-width="1.2"/>`;
  put("mcSvg", `<defs><pattern id="mcH" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="#f6f4ef"/><path d="M0 0V6" stroke="#ddd8cb" stroke-width="2"/></pattern></defs>${svg}`);
  put("mcOver", V.small.map(t => `<div class="mc-s" style="left:${t.x}px;top:${t.y}px;font-weight:${t.b};color:${t.c};background:${t.bg};border:${t.bd}">${h(t.t)}</div>`).join("")
    + V.holes.filter(x => x.t && +x.w > 90).map(x => `<div class="mc-s" style="left:${x.x}px;top:4px;color:#6b7280">${x.t}</div>`).join("")
    + V.mkb.map(x => `<button class="mc-m" data-a="pick:${x.id}" title="${h(x.title)}" aria-label="${h(x.title)}" style="left:${x.x}px;top:${x.y}px;width:${x.bs}px;height:${x.bs}px;margin:${x.bm}px 0 0 ${x.bm}px"></button>`).join("")
    + V.tri.map(x => `<button class="mc-m" data-a="pick:${x.id}" title="${h(x.t)}" aria-label="${h(x.t)}" style="left:${x.x - 10}px;top:${x.y - 10}px;width:20px;height:20px"></button>`).join("")
    + V.labs.map(l => `<button class="mc-l" data-a="pick:${l.id}" style="left:${l.x}px;top:${l.y}px;width:${l.w}px;height:${l.h}px;z-index:${l.zi};border-color:${l.bd};border-left-color:${l.col};background:${l.bg}"><span class="h" style="color:${l.hc}"><i>${l.t}</i><span>${h(l.head)}</span><u style="color:${l.nc}">${l.nw}</u></span><span class="b">${h(l.sub)}</span>${l.pills.length ? `<span class="p">${l.pills.map(p => `<i>${p.t}</i>`).join("")}</span>` : ""}${l.rows.map(r => `<span class="r"><b>${h(r.k)}</b><span>${h(r.t)}</span></span>`).join("")}</button>`).join(""));
  put("mcLadh", V.ladNo ? V.ladT : `${V.ladT} <span style="color:${C.DNT}">calls</span>, <span style="color:${C.UPT}">puts</span>`);
  put("mcAxis", V.axis.map(a => `<span style="top:${a.y}px">${a.t}</span>`).join("") + `<b style="top:${V.py}px;background:${V.ptC}">${V.pt}</b>`);
  put("mcLad", `<svg aria-hidden="true">${path(V.ceP, `fill="${dn}" fill-opacity=".75"`)}${path(V.peP, `fill="${up}" fill-opacity=".75"`)}${line(V.gh, C.INK, 1.2, "", .45)}</svg>` + V.lad.map(a => `<span class="k" style="top:${a.y}px;font-weight:${a.w}">${a.k}</span><span style="left:${a.cx}px;top:${a.cy}px;color:${C.DNT}">${a.c}</span><span style="left:${a.px}px;top:${a.py}px;color:${C.UPT}">${a.p}</span>`).join(""));
  put("mcLots", `<svg aria-hidden="true">${line(`M0 ${V.mid}H${W}`, "#d8d4c8", 1)}${path(V.fu, `fill="${up}"`)}${path(V.fd, `fill="${dn}"`)}</svg>` + V.cts.map(t => `<span style="left:${t.x}px;color:${t.c}">${t.t}</span>`).join(""));
  put("mcLott", `${V.dayT}<br>tall bars are cut`);
  put("mcTicks", V.tks.map(t => `<span style="left:${t.x}px">${t.t}</span>`).join(""));
  put("mcMapIn", `<svg width="${box.mw}" height="34" aria-hidden="true">${line(V.mp, "#6b7280", 1.3)}${V.mdots.map(d => `<circle cx="${d.x}" cy="${d.y}" r="${d.r}" fill="${d.c}" fill-opacity=".8"/>`).join("")}${line(`M${V.mx} -11V46`, C.ORB, 2)}</svg>`
    + V.mch.map(c => `<span class="mc-n" style="left:${c.x}px">${c.n}</span>`).join("") + V.mt.map(t => `<span style="left:${t.x}px">${t.t}</span>`).join(""));
  if (doc.activeElement !== el("mcScrub")) el("mcScrub").value = V.m;
  side(V);
}
function side(V) {
  const P = V.P, hd = el("mcHead"); hd.style.background = P.bg; hd.style.color = P.fg; hd.title = P.tt;
  put("mcHead", `<i style="color:${P.sub}">${h(P.k)}</i><b>${h(P.v)}</b><span style="color:${P.sub}">${h(P.s)}</span>`);
  put("mcTwo", `<div><i>${P.wk}</i><b>${P.wv}</b><span${P.wbad ? ` style="color:${C.DNT};font-weight:700"` : ""}>${h(P.ws)}</span></div><div><i>NEXT WALL</i><b>${P.rv}</b><span>${h(P.rs)}</span></div>`);
  const srv = V.srv;
  put("mcTr", !V.tr ? `<div class="mc-tr ask"><span>Took a trade? Mark it here.</span><button class="mc-b up" data-a="buy">I bought</button><button class="mc-b dn" data-a="sell">I sold</button></div>`
    : `<div class="mc-tr">${V.cks.map(c => `<div class="mc-ck"><i style="color:${c.c}">${c.i}</i><b>${c.k}</b><span style="color:${c.c}">${h(c.t)}</span></div>`).join("")}<div class="mc-tf"><span title="${h(srv ? P.voice : "")}">${h(srv ? (S.trade ? "Your own mark on this page is set aside. " : "") + J.cap1(P.voice || "Marked in TapeMap") : V.mkt)}</span>${srv ? "" : `<button class="mc-b" data-a="out">I am out</button>`}</div>${V.offer != null && !srv ? `<button class="mc-b go" data-a="move">${h(V.moveT)}</button>` : ""}</div>`);
  put("mcLt", [["story", "Story"], ["money", "Big money"], ["sig", `Signals${V.sigl.length ? " " + V.sigl.length : ""}`]].map(([k, t]) => `<button class="mc-t${S.list === k ? " on" : ""}" aria-pressed="${S.list === k}" data-a="list:${k}">${t}</button>`).join(""));
  put("mcList", S.list === "story" ? V.chapters.map(c => `<button class="mc-i" data-a="chap:${c.n}" style="background:${c.bg}"><span class="no" style="background:${c.nb};color:${c.nf}">${c.n}</span><span><span class="t"><b>${h(c.h)}</b><i>${c.t}</i></span><span class="a">${h(c.l1)}</span><span class="c">${h(c.l2)}</span></span></button>`).join("")
    : S.list === "money" ? `<div class="mc-lh"><span>What came in or closed</span>price since then</div>` + (V.money.map(c => `<button class="mc-i" data-a="pick:${c.id}" style="background:${c.bg}"><span class="sw" style="border-radius:${c.rd};background:${c.col}"></span><span><span class="t"><b>${h(c.head)}</b></span><span class="c">${c.t}, ${h(c.px)}</span></span><span class="num" style="color:${c.dc}">${c.d}<i>${c.w}</i></span></button>`).join("") || `<div class="mc-ln">Nothing has stood out yet.</div>`) + (V.smT ? `<div class="mc-ln">${h(V.smT)}</div>` : "")
    : (V.planWhy ? `<div class="mc-ln">Your plan could not be read: ${h(V.planWhy)}.</div>` : "") + (V.planLine ? `<div class="mc-pl"><i>Your plan now</i>${h(V.planLine)}</div>` : "") + V.sigl.map(c => `<button class="mc-i" data-a="pick:${c.id}" style="background:${c.bg}"><svg width="14" height="14" style="flex:none;align-self:center" aria-hidden="true"><path d="${c.up ? "M7 2L13 12H1z" : "M7 12L1 2H13z"}" fill="${c.take ? (c.over ? "#c9c4b6" : "#d9a441") : "#fff"}" stroke="${c.over ? "#8a8f99" : "#b57a12"}" stroke-width="1.3"/></svg><span><span class="t"><b>${c.t} ${h(c.head)}</b></span><span class="c">${h(c.sub)}</span></span><span class="num" style="color:${c.dc}">${c.d}<i>${h(c.end)}</i></span></button>`).join("")
      + `<div class="mc-ln">${V.sigl.length || V.planWhy ? "" : "Your plan has given no signal so far. "}The word on each signal is your plan's. Points are the plan's own, on paper, only where it said take.${!LIVE && DAY.day < "2026-12-02" && !DAY.page ? " This day is read with today's rules, and the plan's rules changed on 1 Dec: on the day it may have said something else." : ""}</div>`);
  put("mcAs", [["money", "Big money?"], ["who", "Who is winning?"], ["wrong", "What breaks it?"]].map(([k, t]) => `<button data-a="ask:${k}" class="${S.ask === k ? "on" : ""}" aria-pressed="${S.ask === k}">${t}</button>`).join(""));
}

/* ------------------------------------------------------------ the clock, the frame, the forming minute -- */
const gi = i => J.M(D.mins[i]);                            // jarvis3's minute index -> minutes since 09:15 (a frame can miss a minute)
const follow = () => t >= N - 1.001;
const nowS = () => { const d = new Date(Date.now() + 330 * 60e3); return d.getUTCHours() * 3600 + d.getUTCMinutes() * 60 + d.getUTCSeconds(); };
function frame() {
  if (typeof D === "undefined" || !D) return false;
  if (FR !== D) { FR = D; const d = J.dayOf(D._page || D, X); if (d) { d.n = d.c.length; J.boot(d); DAY = d; } bump();
    const k = `${D.day}|${D.idx}`; if (k !== tradeKey) { tradeKey = k; S.trade = (LS7.get("trades") || {})[k] || null; said = null; } }
  return !!DAY;
}
// the price beside the clock is the tick's; when there is none, or it has stopped, that is said next to it (jarvis3's own words)
function tickNote() { if (!LIVE || !follow() || !DAY || DAY.day !== istDay() || nowS() < 33300 || nowS() >= 56400) return ""; const a = tickAge(); return !TICK || !TK ? `no tick, ${J.T(DAY.n - 1)} close` : a > 5 ? `tick stopped ${new Date(TICK.t + 330 * 60e3).toISOString().slice(11, 19)}` : ""; }
// live: the minute after the last closed one, from the 1-second tick. A frame that is a minute late keeps one candle for both
function forming() {
  if (!LIVE || !follow() || !TK || !DAY) return null;
  const n = DAY.n, q = J.M(TK.m), rk = `${DAY.day}|${DAY.idx}|${n}`; if (q < n || n > J.LAST || nowS() - TK.at > 15 || DAY.day !== istDay()) return null;
  if (!RUN || RUN.k !== rk) RUN = {k: rk, m: q, o: TK.o, h: TK.h, l: TK.l, ph: TK.h, pl: TK.l};
  const r = RUN; if (q !== r.m) { r.h = Math.max(r.h, r.ph); r.l = Math.min(r.l, r.pl); r.m = q; } r.ph = TK.h; r.pl = TK.l;
  const hi = Math.max(r.h, TK.h), lo = Math.min(r.l, TK.l); DAY.o[n] = r.o; DAY.h[n] = hi; DAY.l[n] = lo; DAY.c[n] = TK.c; DAY.d[n] = 0; DAY.dr[n] = null; DAY.hole[n] = false;
  return {m: n, f: .5, pp: {x: TK.c, hi, lo}};
}
function when() {
  const live = forming(); if (live) return live;
  const i = cur(), m = Math.min(DAY.n - 1, gi(i)), fr = t - i, f = follow() || fr >= .985 ? 1 : Math.max(.06, Math.floor(fr * 8) / 8);
  return {m, f};
}
// a spoken line, zone or watch that still waits for her Enter (the talk block holds it)
const held = () => window.J3PEND ? window.J3PEND().map(p => p.pv).filter(Boolean) : [];
const mine = m => { const b = DAY.c[m] - DAY.s[m], y = (v, g) => g === "s" ? v + b : v; return {
  lines: userLines.map(u => ({v: y(u.lvl, u.tag), t: `your ${lvl(u.lvl)}${u.tag}`})).concat(watches.map(u => ({v: y(u.lvl, u.tag), t: `watch ${lvl(u.lvl)}${u.tag}${u.hit ? ", hit " + u.hit : ""}`})), held().filter(q => q.k !== "zone").map(q => ({v: y(q.v, q.tag), t: `not drawn yet: ${q.k === "watch" ? "watch " : ""}${lvl(q.v)}${q.tag}, Enter keeps it`}))),
  zones: userZones.map(u => ({a: y(u.a, u.tag), b: y(u.b, u.tag), t: `your zone ${lvl(u.a)} to ${lvl(u.b)}${u.tag}`})).concat(held().filter(q => q.k === "zone").map(q => ({a: y(Math.min(q.a, q.b), q.tag), b: y(Math.max(q.a, q.b), q.tag), t: `not drawn yet: zone ${lvl(Math.min(q.a, q.b))} to ${lvl(Math.max(q.a, q.b))}${q.tag}, Enter keeps it`})))}; };
const istDay = () => new Date(Date.now() + 330 * 60e3).toISOString().slice(0, 10), dayName = d => `${+d.slice(8)} ${"Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ")[+d.slice(5, 7) - 1]}`;
function blindWhy() {                                     // rule 6: a live page that has stopped seeing says so, before anything else
  if (!LIVE) return null; const last = DAY.n - 1; if (DAY.day && DAY.day !== istDay()) return `This is ${dayName(DAY.day)}, up to ${J.T(last)}. Today's first minute is not in yet.`;
  const old = oldLine(CARD || D.call); if (!old) return null; const mins = Math.floor(nowS() / 60) - 555 - last; return `The last minute I have is ${J.T(last)}${mins > 0 ? `, ${mins} min ago` : ""}. Nothing below is newer than that. Check the "TapeMap server" window.`;
}
function render() {
  const w = when(), bi0 = w.m, mv = MT && S.srv && MT.id === S.srv.id && MT.v && MT.v.ok ? MT.v : null, srv = S.srv && follow() ? Object.assign({}, S.srv, {srv: true, unread: !mv, line: mv ? mv.stop_f ?? null : null}) : null, cap = v => Math.min(v, w.m), h0 = S.trade && S.trade.hit0, mk = S.trade && LIVE && follow() ? Object.assign({}, S.trade, {at: S.trade.m, m: cap(S.trade.m), hitAt: h0 ? h0[0] : null, hit0: h0 ? [Math.min(cap(h0[0]), bi0), h0[1]] : null, moves: S.trade.moves.map(v => [cap(v[0])].concat(v.slice(1)))}) : S.trade,
    tr = LIVE && DAY.day && DAY.day !== istDay() ? null : srv || mk, blind = follow() ? blindWhy() : null;
  const bi = w.f < 1 ? Math.max(0, w.m - 1) : w.m;
  V = J.model(DAY, {m: w.m, f: w.f, pp: w.pp, v: S.v, sel: S.sel, chap: S.chap, ask: S.ask, lay: S.lay, now: LIVE && follow(), trade: tr, mine: mine(bi), blind}, box);
  V.blind = blind; V.tickNote = tickNote(); V.newSig = V.srv && V.lastS ? `New ${V.lastS.side} signal at ${J.T(V.lastS.m)}, the plan: ${J.sigSt(V.lastS, V.bi).tag}.` : ""; V.moveT = V.offer != null ? `${V.wT ? "Set line at" : "Move line to"} ${J.f0(V.offer)}f` : "";
  if (tr && tr === srv && V.tr) voiceOver(V);
  draw7(V); speak7(V);
}
// the voice, live: a new signal, a plan trade that ended, her own line traded, a very big hit, and losing sight of the market. Each is
// said once, in its own words, whatever is open on the screen. In a trade marked in TapeMap only its one voice speaks (the talk block says its changes)
let said = null, blindSaid = false;
function speak7(V) {
  if (!LIVE || !follow()) return; const ev = V.evs || [], first = !said; if (first) said = new Set();
  const fresh = ev.filter(e => !said.has(e.id)); for (const e of ev) said.add(e.id);
  const lost = V.blind && !blindSaid; blindSaid = !!V.blind; if (first) return;
  const text = lost ? `${V.say.lead} ${V.say.t}` : S.srv || !fresh.length ? "" : fresh.map(e => e.t).join(" "); if (!text) return;
  const go = n => { if (!voiceOn || WALK) return; const busy = el("jvo") && el("jvo").className; if (busy && n) setTimeout(go, 1500, n - 1); else if (!busy) speak(text.replace(/(\d)R\b/g, "$1 R")); }; go(20); }   // never over Jarvis's own answer or her open microphone
// a trade marked in TapeMap has ONE voice already (voice.py: HOLD, TIGHTEN, WARN, EXIT, and one stop): it is the headline, my checks stay facts
function voiceOver(V) {
  const v0 = MT && MT.id === S.srv.id ? MT.v : null, v = v0 && v0.ok && !/^(HOLD|TIGHTEN|WARN|EXIT)$/.test(v0.state) ? {ok: false, why: "its answer had no word this page knows"} : v0, P = V.P, open = V.past || S.ask; P.k = `YOUR TRADE, ${S.srv.name}, FROM ${J.T(S.srv.at)}`; P.wk = "TAPEMAP'S STOP";
  if (!v || !v.ok) { const why = v ? (Array.isArray(v.why) ? v.why.join(", ") : v.why) || "no reason given" : "waiting for its first answer";
    P.v = "NOT READ"; P.bg = "#fff"; P.fg = C.INK; P.sub = C.INK; P.s = why; P.wv = "not read"; P.ws = ""; P.voice = "Marked in TapeMap"; if (!V.blind && !open) V.say = {lead: "TapeMap's voice is not read.", t: `${J.cap1(why)}. ${V.newSig || ""}`}; return; }
  const n = {HOLD: 1, TIGHTEN: 2, WARN: 2, EXIT: -1}[v.state] ?? 0, k = J.TONE[n], why = [].concat(v.why || []).join(", "), thru = P.away != null && P.away <= 0; P.v = v.state; P.bg = k.bg; P.fg = k.fg; P.sub = C.INK;
  P.s = `${v.pts == null ? "points not read" : J.sn(v.pts) + " points"}${v.since ? `, since ${v.since}` : ""}`; P.wv = v.stop_f == null ? "none yet" : `${lvl(v.stop_f)}f`; P.ws = v.stop_f == null || P.away == null ? "" : thru ? `price is through it by ${J.nf(P.away)}` : `${J.nf(P.away)} away`; P.wbad = thru; P.voice = why || "Marked in TapeMap";
  if (!V.blind && !open) V.say = {lead: `${J.cap1(String(v.state).toLowerCase())}.`, t: `${J.cap1(why)}${why ? ". " : ""}${v.stop_f == null ? "TapeMap has no stop for it yet." : thru ? `Price is through TapeMap's stop ${P.wv} by ${J.nf(P.away)}.` : `TapeMap's stop is ${P.wv}.`} ${V.newSig || ""}`};
}
// a level she drew, or a stop: every digit, as jarvis3 prints it
const lvl = x => typeof lvExact === "function" ? lvExact(x) : J.f0(x);
function badge() {
  const m = el("mode"), b = el("mcBadge"), old = LIVE && DAY && DAY.day && DAY.day !== istDay(), none = LIVE && !DAY, cls = none ? "" : old || /stale/.test(m.className) ? "stale" : LIVE ? "live" : "", g = DAY && DAY.gaps.length;
  const s = (none ? "Waiting" : old ? `${dayName(DAY.day)}, not today` : cls === "stale" ? "Not updating" : LIVE ? (DAY && DAY.catchup ? "Catching up" : "Live") : MODE === "DEMO" ? "Sample day" : "Replay") + (LIVE && g && !old ? `, ${g} gap${g > 1 ? "s" : ""}` : "");
  if (b.textContent !== s || b.dataset.c !== cls) { b.textContent = s; b.className = cls; b.dataset.c = cls; } b.title = m.textContent + (DAY && DAY.catchup ? "\n" + DAY.catchup : "") + (g ? "\n" + DAY.gaps.join("\n") : "");
}
function tick7() {
  if (!frame()) { const s = el("btext").textContent; el("mcCard").style.display = "none"; let w = el("mcWait"); if (!w) { w = doc.createElement("div"); w.id = "mcWait"; w.className = "mc-card mc-wait"; el("mcCard").after(w); } if (w.textContent !== s) w.textContent = s; badge(); return; }
  if (el("mcWait")) { el("mcWait").remove(); el("mcCard").style.display = ""; }
  const p = el("mcPlot").getBoundingClientRect(), q = el("mcMap").getBoundingClientRect(), b = {w: Math.max(320, Math.floor(p.width)), h: Math.max(160, Math.floor(p.height)), mw: Math.max(200, Math.floor(q.width))};
  if (b.w !== box.w || b.h !== box.h || b.mw !== box.mw) { box = b; bump(); }
  const w = when(), k = [S.n, w.m, w.f, w.pp ? w.pp.x + "/" + w.pp.hi + "/" + w.pp.lo : "", JSON.stringify([userLines, userZones, held()]) + "|" + watches.map(u => u.hit || "").join(), LIVE ? Math.floor(nowS() / 15) : 0, MT && MT.v ? MT.v.state + MT.v.pts : ""].join("~");
  if (k !== key) { key = k; render(); }
  if (!LIVE && w.f === 1) el("clock").textContent = `${J.T(w.m)}:59`;                  // live, jarvis3's own clock runs
  badge();
}
// jarvis3's own drawing sleeps while this view is on; everything it computes (events, watches, the card) goes on as before
const _say = say; say = (e, animate) => _say(e, animate && !S.on);                                     // this view speaks for itself (speak7): the old page's lines are not on it
// a new frame redraws the old page with a seek, and a seek stops the voice: not for a frame, only for her own hand
const _swap = swapFrame; swapFrame = d => { const ss = typeof speechSynthesis !== "undefined" && S.on ? speechSynthesis : null, own = ss && Object.getOwnPropertyDescriptor(ss, "cancel"); if (ss) ss.cancel = () => {}; try { _swap(d); } finally { if (own) Object.defineProperty(ss, "cancel", own); else if (ss) delete ss.cancel; } };
const _draw = draw, _tl = tlDraw, _pb = placeBubble, _tick = j3Tick, _end = showEnd, _chat = chatAdd;
draw = now => { if (S.on) { try { tick7(); } catch (e) { fail7(e); } } else _draw(now); };
tlDraw = () => { if (!S.on) _tl(); }; placeBubble = f => { if (!S.on) _pb(f); }; j3Tick = () => { if (!S.on) _tick(); }; showEnd = () => { if (!S.on) _end(); };
chatAdd = (who, text, chips, tagc) => { _chat(who, text, chips, tagc); if (S.on && who !== "YOU") reply(String(text).replace(/\*\*/g, "")); };
let failed = "";
function fail7(e) { const s = String(e && e.message); if (failed === s) return; failed = s; console.error("jarvis7", e); el("mcSay").classList.add("blind"); el("mcSay")._h = ""; el("mcSay").innerHTML = `<span class="mc-orb"></span><p><b>This view could not draw this minute.</b> ${h(s)}. The old view (More, Old view) still works.</p>`; }
const reply = s => { const r = el("mcRep"); r.hidden = false; r.textContent = s; const x = doc.createElement("button"); x.textContent = "✕"; x.setAttribute("aria-label", "close"); x.onclick = () => { r.hidden = true; }; r.append(x); };
if (typeof requestAnimationFrame !== "undefined") { const wait = () => { if (S.on && (typeof D === "undefined" || !D)) tick7(); if (typeof D === "undefined" || !D) setTimeout(wait, 400); }; setTimeout(wait, 0); }

/* ------------------------------------------------------------ her hands on it -- */
const to = m => { let i = 0; for (let k = 0; k < N; k++) if (gi(k) <= m) i = k; setPlay(false); seek(i >= N - 1 ? N - 1 : i + .999); };
const saveTrade = () => { const keep = [tradeKey.split("|")[0], istDay()], o = Object.fromEntries(Object.entries(LS7.get("trades") || {}).filter(([k]) => keep.includes(k.split("|")[0]))); /* today's live trades survive a practice trade on an old day */ if (S.trade) o[tradeKey] = S.trade; else delete o[tradeKey]; LS7.set("trades", o); };
function openAt(at, o) { return S.v && at < V.i0 ? Object.assign(o, {v: 0, v0: S.v}) : o; }          // opened from a list: the chart goes to where it is
const ACT = {
  lay: k => { set({lay: Object.assign({}, S.lay, {[k]: !S.lay[k]})}); LS7.set("lay", S.lay); },
  v: i => { const n = +i ? Math.max(0, V.m - (+i === 1 ? 90 : 45) + 1) : 0, far = (V.selAt != null && V.selAt < n) || (V.chE != null && V.chE < n); set(Object.assign({v: +i, v0: 0}, far ? CLR : {})); },
  pick: id => { const x = V.all.find(y => y.id === id) || V.sgs.find(y => y.id === id), on = S.sel !== id; if (!LIVE) setPlay(false); set(openAt(on && x ? x.at : 1e9, {sel: on ? id : null, chap: null, ask: null})); },
  chap: n => { const c = V.chapters.find(y => y.n === +n), on = S.chap !== +n; if (!LIVE) setPlay(false); set(openAt(on && c ? c.e : 1e9, {chap: on ? +n : null, sel: null, ask: null})); },
  back: () => set(Object.assign({}, CLR, S.v0 ? {v: S.v0, v0: 0} : {})), live: () => { set(CLR); seek(N - 1); }, list: k => set({list: k}), ask: k => set({ask: S.ask === k ? null : k, sel: null, chap: null}),
  buy: () => enter(1), sell: () => enter(-1), out: () => { set(Object.assign({trade: null}, CLR)); saveTrade(); },
  move: () => { const s = S.trade, w = when(); if (!s || V.offer == null) return; const mv = w.f < 1 ? [w.pp ? Math.max(w.m, J.M(TK.m)) : w.m, V.offer, w.f].concat(w.pp ? ["tick"] : []) : [V.bi, V.offer]; set({trade: Object.assign({}, s, {moves: s.moves.filter(x => x[0] < mv[0] || x[2] != null).concat([mv])})}); saveTrade(); }};
function enter(side) {                                     // at the price on the tag and the time on the clock; its line is the nearest low or high that traded and leaves room
  const w = when(), {px, b, pp} = V.raw, live = !!w.pp;                       // live, the minute is the tick's own: the frame can be one behind it
  set(Object.assign({trade: {m: live ? Math.max(w.m, J.M(TK.m)) : w.m, f: live ? 1 : w.f, tick: live, side, px, line: J.firstLine(DAY, V.bi, side, px, b, pp), moves: [], own: side === b.side}}, CLR)); saveTrade();
}
mc.addEventListener("click", e => { const b = e.target.closest("[data-a]"); if (!b || !V) return; const [k, ...r] = b.dataset.a.split(":"); if (ACT[k]) ACT[k](r.join(":")); });
el("mcScrub").addEventListener("input", e => { if (!D) return; const m = +e.target.value; set(CLR); if (!LIVE && S.trade && S.trade.m > m) { S.trade = null; saveTrade(); } to(m); });
el("mcScrub").addEventListener("change", e => e.target.blur());
el("mcOld").addEventListener("click", () => view(!S.on));
el("walk").addEventListener("click", () => { if (S.on) view(false); }, true);                          // the walk plays on jarvis3's own chart
el("play").addEventListener("click", () => { if (S.on && !playing && t >= N - 1.001) { ended = false; seek(0); } }, true);
doc.addEventListener("click", e => { if (!e.target.closest("#mcMore")) el("mcMore").open = false; });
addEventListener("keydown", e => { if (!S.on) return; const typing = /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName) && e.target.type !== "range";
  if (LIVE && e.code === "Space" && !typing) { e.stopImmediatePropagation(); return; }                 // live has nothing to play: Space only presses the button it is on
  if (e.key === "/" && !typing) { e.preventDefault(); e.stopImmediatePropagation(); el("mcIn").focus(); } else if (e.key === "Escape") { set(CLR); el("mcRep").hidden = true; } else if (e.key === "w" && !typing) view(false); }, true);
// the ask box: live, to the voice's own box (a command as said, anything else a question); a replay, to the page's own commands
el("mcCmd").addEventListener("submit", e => { e.preventDefault(); const s = el("mcIn").value.trim(); if (!s) return; el("mcIn").value = "";
  if (LIVE) { el("jvi").value = s; el("jvf").requestSubmit(); } else { el("cin").value = s; el("cmd").requestSubmit(); } });

/* ------------------------------------------------------------ the feeds behind the other tabs -- */
const ORG = API ? new URL(API, location.href).origin : null, get = u => fetch(u, {cache: "no-store"}).then(r => r.ok ? r.json() : Promise.reject(new Error(`HTTP ${r.status}`)));
const every = (f, s) => { f(); if (LIVE) setInterval(() => { if (!doc.hidden && S.on) f(); }, s * 1000); }, pday = () => (DAY && DAY.day) || DAYQ || TODAY, DAYQ = QS.get("day");
const got = o => { Object.assign(X, o); if (DAY) DAY.x = X; bump(); }, no = (k, why, short) => { X.why[k] = why; X.why[k + "S"] = short || "could not check"; X[k] = null; bump(); };
const cant = e => `could not check (${e.message})`;
function vpin() { if (!LIVE) return no("vpin", "TapeMap keeps the live day only", "live only");
  get(`${ORG}/api/vpin?idx=${pageIdx()}`).then(r => { const a = r.fast_series && r.fast_series.some(p => p.pct != null) ? r.fast_series : r.series; if (!a) return no("vpin", r.why || "its log could not be read", pageIdx() === "NIFTY" ? "could not check" : "NIFTY only");
    X.why.vpin = "no bucket has closed yet"; X.why.vpinS = "too early"; got({vpin: a.filter(p => p.pct != null && /^\d\d:\d\d/.test(p.t || "")).map(p => ({m: J.M(p.t), pct: p.pct})).sort((p, q) => p.m - q.m)}); }).catch(e => no("vpin", cant(e))); }
function algo() { get(`${ORG}/api/algo`).then(r => { const day = pday(), o = [], add = (x, ln, end) => { if (x.dir === "▲" || x.dir === "▼") o.push([J.M(x.entry_t), end, x.dir === "▲" ? 1 : -1, x.idx, ln.toUpperCase(), x.entry_fc]); }, lv = r.live || {};
    let ok = false; if (lv.ok && lv.day === day) { ok = true; for (const ln in lv.lines || {}) if (/^v/.test(ln)) { for (const x of lv.lines[ln].open || []) add(x, ln, Infinity); for (const x of lv.lines[ln].closed || []) add(x, ln, J.M(x.exit_t)); } }
    else for (const x of (r.panel || {}).trades || []) if (x.day === day) { ok = true; if (/^v/.test(x.line)) add(x, x.line, J.M(x.exit_t)); }
    const wt = String(lv.written || "").slice(0, 5); X.why.algoOld = ok && lv.ok && lv.day === day && lv.stale_why ? `Last good read ${wt || "earlier"}; since then ${lv.stale_why}` : null; X.why.algoOldB = wt ? `read to ${wt}` : "old read";
    ok ? got({algo: o}) : LIVE && lv.ok === false ? no("algo", lv.why || "could not check, no reason given", "could not check") : LIVE && lv.day && lv.day !== day ? no("algo", `the live reader last wrote on ${dayName(lv.day)}, not today`, "not read today") : no("algo", lv.why || "no paper rows for this day", "no rows today"); }).catch(e => no("algo", cant(e))); }
function flow() { get(`${ORG}/api/day/record?idx=${pageIdx()}&day=${pday()}`).then(r => { if (!r.ok) return no("flow", r.error || "could not check"); if (!(r.events || []).length && !(r.rows || []).length) return no("flow", r.events_why || "no record for that day"); got({flow: (r.events || []).filter(e => /^\d\d?:\d\d/.test(e.t || "")).map(e => ({m: J.M(String(e.t).padStart(5, "0")), kind: String(e.kind || "").toLowerCase(), px: e.p ?? null})).sort((a, b) => a.m - b.m)}); }).catch(e => no("flow", cant(e))); }
// the option ladder (127.0.0.1:8790, optflow.py): its word at each 3-minute close, and who is at the strikes near price
const OW = {SQUEEZE: "squeeze", PIN: "pinned", "BUYERS OUT": "buyers leaving", QUIET: "quiet"};
function opt() { const idx = pageIdx(); if (idx === "BANKNIFTY") return no("opt", "the option order flow reads NIFTY and SENSEX only", "not for this index");
  get(`http://127.0.0.1:8790/ladder.json?idx=${idx}&day=${pday()}`).then(r => { if (!r.ok) return no("opt", String(r.why || "the option ladder has no day").replace(/: dekh nahi paaye/, ""), "no option flow");
    const a = Object.values(r.closes || {}).filter(c => c.t).map(c => { const w = String(c.said || c.word || "QUIET"), l = c.lean_said ?? c.lean ?? 0; return {m: J.M(c.t), word: OW[w] || w.toLowerCase(), lean: Math.sign(l) || 0, near: l > 0 ? "leans up" : l < 0 ? "leans down" : "no lean", long: (OW[w] || w.toLowerCase()) + (l ? `, leaning ${l > 0 ? "up" : "down"}` : "")}; }).sort((p, q) => p.m - q.m);
    X.why.opt = "the first read comes at 09:23"; X.why.optS = "too early"; got({opt: a}); }).catch(() => no("opt", "the option order-flow page (127.0.0.1:8790) did not answer", "not running")); }
// the last close of the other two indices, from their own cached frames (nothing is built for this): only then is a percent shown
function closes() { if (!LIVE || !D) return; for (const k of ["NIFTY", "BANKNIFTY", "SENSEX"]) if (k !== pageIdx()) get(`${ORG}/api/jarvis/day?idx=${k}&compact=1`).then(r => { const p = ((r.levels || {}).prior_day_f || {}).PDC, n = r.now || {}; if (r.ok === false || !p || !n.price_f || !n.spot_s || Math.abs(n.price_f / p - 1) > .1) return;
    got({prev: Object.assign({}, X.prev, {[k]: n.spot_s * p / n.price_f})}); if (DAY) DAY.setPrev(X.prev); }).catch(() => {}); }
// jarvis3's own 1-second tick (TICK, its age): read here, not asked for twice
function tickPoll() { Promise.resolve(TICK ? Object.assign({}, TICK, {age_s: tickAge()}) : {ok: false}).then(r => { if (!r.ok || r.age_s > 15 || !/^\d\d:\d\d/.test(r.m || "") || ![r.o, r.h, r.l, r.c, r.t].every(Number.isFinite)) { TK = null; return; } const d = new Date(r.t + 330 * 60e3), z = v => String(v).padStart(2, "0"); TK = Object.assign(r, {at: nowS(), clock: `${z(d.getUTCHours())}:${z(d.getUTCMinutes())}:${z(d.getUTCSeconds())}`});
    const s = S.trade; if (s && s.tick && !s.hit0) { const mvs = s.moves || [], ln = mvs.length ? mvs[mvs.length - 1][1] : s.line; if (ln != null && s.side * (r.c - ln) <= 0) { s.hit0 = [J.M(r.m), ln]; saveTrade(); bump(); } } }).catch(() => { TK = null; }); }
function marked() { get(`${ORG}/api/hold/trades`).then(r => { const a = ((r && r.trades) || []).filter(x => !x.exit_t && String(x.idx || "").toUpperCase() === pageIdx()).sort((p, q) => String(q.t0 || "").localeCompare(String(p.t0 || "")))[0];
    if (!a || !DAY) { if (S.srv) set({srv: null}); return; } if (S.srv && S.srv.id === a.id) return;
    const m = Math.max(0, Math.min(DAY.n - 1, J.M(a.t0))), side = (String(a.side).toUpperCase() === "CE") === /^(buy|long)$/i.test(a.role) ? 1 : -1, b = J.boot(DAY).B[m], px = DAY.c[m], at = Math.max(0, J.M(a.t0));
    set({srv: {id: a.id, at, name: `${J.nf(a.k)} ${a.side} ${/^(buy|long)$/i.test(a.role) ? "BOUGHT" : "SOLD"}`, m, f: 1, side, px, line: J.firstLine(DAY, m, side, px, b, {lo: DAY.l[m], hi: DAY.h[m]}), moves: [], own: side === b.side}}); }).catch(() => {}); }
if (ORG) { every(vpin, 30); every(algo, 60); every(opt, 60); setTimeout(() => every(flow, 60), 1500);
  if (LIVE) { tickPoll(); setTimeout(() => every(closes, 600), 4000); setTimeout(() => { marked(); setInterval(marked, 20000); }, 3000); setInterval(tickPoll, 500);
    setInterval(() => { if (doc.hidden && S.on) try { tick7(); } catch (e) { fail7(e); } }, 1000);                                     // a hidden tab draws no frames: the voice still has to hear
    // opened before today's first frame: asked again every 20 s until there is one
    const wake = setInterval(() => { if (typeof D !== "undefined" && D) return clearInterval(wake); fetchFrame(API).then(d => { if (d && d.mins && !D) init(d); }).catch(() => {}); }, 20000); } }
else for (const [k, s] of [["vpin", "this saved day does not carry it"], ["algo", "this saved day does not carry it"], ["opt", "this saved day does not carry it"], ["flow", "not in this file"]]) no(k, s, "not in this file");
view(S.on);
window.J7 = {S, X, get day() { return DAY; }, get V() { return V; }, view, set, to};
})();
