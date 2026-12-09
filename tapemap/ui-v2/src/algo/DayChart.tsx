import { useEffect, useMemo, useRef, useState } from 'react'
import type { MouseEvent as RMouseEvent } from 'react'
import { usePalette, CHART_UP, CHART_DOWN, MONO } from '../theme'
import { LINES, lineOf, mins, hhmm, fp, sg, tradeTitle } from './algoModel'
import type { Bar, Trade } from './algoModel'

/* ── The day chart + "play the day". Hand-drawn SVG, not candl / lightweight-charts: one day is ≤ 130 bars, and the
   motion (a marker popping in on the bar it fired, a pulsing open trade, the playhead) needs DOM nodes CSS can
   animate, which a canvas engine only gives through an overlay synced to its scales. The 2σ→3σ shading (her trade
   zone) is a filled path here; neither engine fills between two lines natively. Futures prices throughout ("f"). */

type Props = {
  bars: Bar[] | null
  /** why there is no chart (the reason is drawn, never an empty box) */
  why: string | null
  /** this day + index + the selected lines */
  trades: Trade[]
  sel: string | null
  onSel: (k: string | null) => void
  /** today's live chart: the session runs on to 15:30 and the open trades breathe */
  live: boolean
}

const H = 440, PL = 8, PR = 88, PT = 18, PB = 24, BAR = 3, OPEN = 555, TW = 27, TH = 13
const SPEEDS = [1, 2, 4, 8]
const BAR_MS = 380 // one 3-minute bar per 380 ms at 1×

function niceStep(span: number) {
  const raw = span / 6, p = 10 ** Math.floor(Math.log10(raw)), f = raw / p
  return (f < 1.5 ? 1 : f < 3 ? 2 : f < 7 ? 5 : 10) * p
}
const path = (segs: [number, number][][]) => segs.map((s) => s.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)}`).join('')).join('')

export default function DayChart({ bars, why, trades, sel, onSel, live }: Props) {
  const pal = usePalette()
  const ref = useRef<HTMLDivElement>(null)
  const [W, setW] = useState(900)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const ro = new ResizeObserver((es) => setW(Math.max(380, Math.round(es[0].contentRect.width))))
    ro.observe(el)
    return () => ro.disconnect()
  }, [])
  const n = bars?.length ?? 0
  const [cur, setCur] = useState<number | null>(null) // null = the whole record; else the last revealed bar
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(2)
  const [hover, setHover] = useState<number | null>(null)
  useEffect(() => {
    if (!playing) return
    const id = window.setInterval(() => setCur((c) => Math.min(n - 1, (c ?? -1) + 1)), BAR_MS / speed)
    return () => window.clearInterval(id)
  }, [playing, speed, n])
  useEffect(() => { if (playing && cur != null && cur >= n - 1) setPlaying(false) }, [playing, cur, n])

  const g = useMemo(() => {
    if (!bars || !n) return null
    const bm = bars.map((b) => mins(b[0]))
    const lastM = bm[n - 1] + BAR, m1 = Math.max(933, lastM)
    let lo = Infinity, hi = -Infinity
    const take = (v: number | null | undefined) => { if (v != null && Number.isFinite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v) } }
    // ±2σ joins the scale only from 09:45: the first bars' sd is a handful of prints and would squash the candles
    bars.forEach((b, i) => { take(b[3]); take(b[2]); if (bm[i] >= 585 && b[5] != null && b[6]) { take(b[5] - 2 * b[6]); take(b[5] + 2 * b[6]) } })
    for (const t of trades) [t.entry_fc, t.exit_fc, t.stop, t.stop_last, t.target].forEach(take)
    const pad = (hi - lo) * 0.06 || 10
    lo -= pad; hi += pad
    const X = (m: number) => PL + ((m - OPEN) / (m1 - OPEN)) * (W - PL - PR)
    const Y = (p: number) => PT + ((hi - p) / (hi - lo)) * (H - PT - PB)
    return { bm, lastM, m1, lo, hi, X, Y }
  }, [bars, n, trades, W])

  const upto = cur ?? n - 1
  const asOf = g ? g.bm[Math.max(0, upto)] + BAR : 0
  const vis = bars ? bars.slice(0, upto + 1) : []
  const last = vis[vis.length - 1]

  // each trade's state at the cursor: fired yet, ended yet
  const tm = useMemo(() => trades.map((t) => {
    const em = mins(t.entry_t), xm = mins(t.exit_t)
    return { t, em, xm, inAt: cur == null || em <= asOf, outAt: !t.open && (cur == null || xm <= asOf) }
  }).filter((s) => s.inAt).sort((a, b) => LINES.indexOf(a.t.line) - LINES.indexOf(b.t.line)), [trades, cur, asOf])
  const nIn = tm.length, nOut = tm.filter((s) => s.outAt).length
  const selT = trades.find((t) => t.key === sel) ?? null
  const selS = tm.find((s) => s.t.key === sel) ?? null

  const legend = (
    <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', alignItems: 'center', fontSize: 10.5, color: pal.textSecondary, padding: '0 2px 6px' }}>
      <span className="al-lt"><svg width="10" height="10"><circle cx="5" cy="5" r="3.6" fill={pal.textPrimary} /></svg> GHUSA <b className="mono">{nIn}</b><span className="al-chip">entry</span></span>
      <span className="al-lt"><svg width="10" height="10"><circle cx="5" cy="5" r="3.4" fill="#fff" stroke={pal.textPrimary} strokeWidth="1.5" /></svg> NIKLA <b className="mono">{nOut}</b><span className="al-chip">exit</span></span>
      <span>▲ <b className="mono">{tm.filter((s) => s.t.dir === '▲').length}</b><span className="al-chip">upar ka view</span></span>
      <span>▼ <b className="mono">{tm.filter((s) => s.t.dir === '▼').length}</b><span className="al-chip">neeche ka view</span></span>
      {tm.some((s) => s.t.dir === '◆') && <span>◆ <b className="mono">{tm.filter((s) => s.t.dir === '◆').length}</b><span className="al-chip">fly · dono taraf</span></span>}
      <span className="al-lt"><svg width="16" height="10"><rect width="16" height="10" fill={pal.accent} opacity=".16" /><line x1="0" x2="16" y1="0.5" y2="0.5" stroke={pal.accent} /></svg> 2σ→3σ<span className="al-chip">trade zone</span></span>
      <span className="al-lt"><svg width="16" height="10"><line x1="0" x2="16" y1="5" y2="5" stroke={pal.accent} strokeWidth="2" /></svg> VWAP<span className="al-chip">ghar</span></span>
      <span>SL · TG<span className="al-chip">stop line · nishana</span></span>
      <span>f<span className="al-chip">futures daam</span></span>
    </div>)

  if (!bars || !n || !g) return (
    <div ref={ref}>
      {legend}
      <div style={{ height: H, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 6, border: `1px dashed ${pal.border}`, borderRadius: 6, background: pal.inset, color: pal.textSecondary }}>
        <b style={{ letterSpacing: 0.5, color: pal.textPrimary }}>NO CHART</b>
        <span>{why ?? 'could not check — no record for that day'}</span>
        {trades.length > 0 && <span className="mono" style={{ fontSize: 11 }}>{trades.length} trade{trades.length > 1 ? 's' : ''} on record for it · see the ledger</span>}
      </div>
    </div>)

  const { bm, lastM, m1, lo, hi, X, Y } = g
  const step = niceStep(hi - lo)
  const ticks: number[] = []
  for (let p = Math.ceil(lo / step) * step; p <= hi; p += step) ticks.push(p)
  const pf = (p: number) => p.toLocaleString('en-IN', { maximumFractionDigits: step < 1 ? 1 : 0 })
  const tticks = Array.from({ length: Math.floor((m1 - 570) / 30) + 1 }, (_, i) => 570 + i * 30)
  const plotR = W - PR

  // the bands, broken wherever sd is missing (early bars): no line is drawn through a gap
  const segs: number[][] = []
  vis.forEach((b, i) => {
    if (b[5] == null || !b[6]) return
    const s = segs[segs.length - 1]
    if (s && s[s.length - 1] === i - 1) s.push(i); else segs.push([i])
  })
  const cx = (i: number) => X(bm[i] + BAR / 2)
  const band = (k: number) => path(segs.map((s) => s.map((i) => [cx(i), Y((vis[i][5] as number) + k * (vis[i][6] as number))] as [number, number])))
  const zone = (a: number, b: number) => segs.map((s) => {
    const up = s.map((i) => [cx(i), Y((vis[i][5] as number) + a * (vis[i][6] as number))] as [number, number])
    const dn = s.slice().reverse().map((i) => [cx(i), Y((vis[i][5] as number) + b * (vis[i][6] as number))] as [number, number])
    return path([[...up, ...dn]]) + 'Z'
  }).join('')
  const vwapSegs: number[][] = []
  vis.forEach((b, i) => {
    if (b[5] == null) return
    const s = vwapSegs[vwapSegs.length - 1]
    if (s && s[s.length - 1] === i - 1) s.push(i); else vwapSegs.push([i])
  })
  const vwap = path(vwapSegs.map((s) => s.map((i) => [cx(i), Y(vis[i][5] as number)] as [number, number])))

  // marker stacks: lines that fired at the same minute and price stack their tags outward instead of hiding each other
  type S = (typeof tm)[number]
  const stacks = (list: S[], k: (s: S) => string) => {
    const m = new Map<string, S[]>()
    for (const s of list) m.set(k(s), [...(m.get(k(s)) ?? []), s])
    return [...m.values()]
  }
  const head = (s: S): [number, number] | null => {
    if (s.outAt) return s.t.exit_fc == null ? null : [X(s.xm), Y(s.t.exit_fc)]
    if (cur == null && s.t.exit_fc != null) return [X(s.xm), Y(s.t.exit_fc)] // live open: its last seen mark
    return last ? [X(asOf), Y(last[4])] : null
  }
  const dim = (k: string) => (selS && selS.t.key !== k ? 'al-dim' : 'al-lit')
  const hb = hover != null && hover <= upto ? vis[hover] : last
  const sig = hb && hb[5] != null && hb[6] ? (hb[4] - hb[5]) / hb[6] : null

  const onMove = (e: RMouseEvent<SVGSVGElement>) => {
    const r = e.currentTarget.getBoundingClientRect()
    const m = OPEN + ((e.clientX - r.left - PL) / (W - PL - PR)) * (m1 - OPEN)
    let best = 0
    for (let i = 0; i <= upto; i++) if (Math.abs(bm[i] + 1.5 - m) < Math.abs(bm[best] + 1.5 - m)) best = i
    setHover(best)
  }
  const tag = (s: S, i: number, up: boolean, py: number, px: number, exit: boolean) => {
    const L = lineOf(s.t.line)
    const y = up ? py + 8 + i * (TH + 2) : py - 8 - TH - i * (TH + 2)
    const on = s.t.key === sel
    return (
      <g key={(exit ? 'x' : 'e') + s.t.key} transform={`translate(${(px - TW / 2).toFixed(1)},${y.toFixed(1)})`} className={`al-tag ${dim(s.t.key)}`}
        onClick={(ev) => { ev.stopPropagation(); onSel(on ? null : s.t.key) }}>
        <title>{(exit ? 'NIKLA · exit\n' : 'GHUSA · entry\n') + tradeTitle(s.t)}</title>
        <g className="al-pop">
          <rect width={TW} height={TH} rx={3} fill={exit ? '#fff' : L.col} stroke={on ? pal.textPrimary : L.col} strokeWidth={on ? 1.8 : 1.2} />
          <text x={TW / 2} y={9.4} fontSize={8.5} fontWeight={800} fill={exit ? L.col : '#fff'} textAnchor="middle" fontFamily={MONO}>{L.code}{exit ? '' : s.t.dir ?? ''}</text>
        </g>
      </g>)
  }
  const lv: [string, number | null, string][] = selS ? [['SL', selS.t.stop, pal.textPrimary], ['SL·L', selS.t.stop_last !== selS.t.stop ? selS.t.stop_last : null, pal.textSecondary], ['TG', selS.t.target, pal.textSecondary]] : []
  const levels = lv.filter((l): l is [string, number, string] => l[1] != null)
  const selHead = selS ? head(selS) : null

  return (
    <div ref={ref}>
      {legend}
      <div style={{ display: 'flex', gap: 12, fontSize: 11, color: pal.textSecondary, padding: '0 2px 4px', minHeight: 17 }} className="mono">
        {hb && <>
          <b style={{ color: pal.textPrimary }}>{hb[0]}</b>
          <span>O {pf(hb[1])}</span><span>H {pf(hb[2])}</span><span>L {pf(hb[3])}</span><span>C {pf(hb[4])}</span>
          <span>VWAP {hb[5] == null ? '—' : fp(hb[5])}</span>
          <span>{sig == null ? 'σ — (sd not yet)' : `${sig >= 0 ? '+' : '−'}${Math.abs(sig).toFixed(1)}σ`}{sig != null && <span className="al-chip">{sig >= 0 ? 'VWAP se upar' : 'VWAP se neeche'}</span>}</span>
        </>}
      </div>
      <svg width={W} height={H} style={{ display: 'block', userSelect: 'none' }} onMouseMove={onMove} onMouseLeave={() => setHover(null)} onClick={() => onSel(null)}>
        <defs>
          <pattern id="al-hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
            <line x1="0" y1="0" x2="0" y2="6" stroke={pal.border} strokeWidth="2" />
          </pattern>
          <clipPath id="al-plot"><rect x={PL} y={PT} width={plotR - PL} height={H - PT - PB} /></clipPath>
        </defs>
        <rect x={0} y={0} width={W} height={H} fill={pal.card} />
        {ticks.map((p) => <line key={'g' + p} x1={PL} x2={plotR} y1={Y(p)} y2={Y(p)} stroke={pal.border} strokeWidth={1} opacity={0.7} />)}
        {tticks.map((m) => <line key={'v' + m} x1={X(m)} x2={X(m)} y1={PT} y2={H - PB} stroke={pal.border} strokeWidth={1} opacity={0.55} />)}
        {bm[0] > OPEN + 1 && <g>
          <rect x={X(OPEN)} y={PT} width={X(bm[0]) - X(OPEN)} height={H - PT - PB} fill="url(#al-hatch)" />
          <text x={(X(OPEN) + X(bm[0])) / 2} y={PT + 14} fontSize={10} textAnchor="middle" fill={pal.textMuted}>{X(bm[0]) - X(OPEN) > 130 ? `no record before ${hhmm(bm[0])}` : `from ${hhmm(bm[0])}`}</text>
        </g>}
        {live && cur == null && lastM < m1 && <g>
          <rect x={X(lastM)} y={PT} width={X(m1) - X(lastM)} height={H - PT - PB} fill={pal.inset} />
          {X(m1) - X(lastM) > 90 && <text x={(X(lastM) + X(m1)) / 2} y={PT + 14} fontSize={10} textAnchor="middle" fill={pal.textMuted}>aage · abhi baaki</text>}
        </g>}

        <g clipPath="url(#al-plot)">
          <path d={zone(2, 3)} fill={pal.accent} opacity={0.13} />
          <path d={zone(-2, -3)} fill={pal.accent} opacity={0.13} />
          {[1, -1].map((k) => <path key={'b1' + k} d={band(k)} fill="none" stroke={pal.accent} strokeWidth={0.9} strokeDasharray="2 3" opacity={0.75} />)}
          {[2, -2, 3, -3].map((k) => <path key={'b' + k} d={band(k)} fill="none" stroke={pal.accent} strokeWidth={1} opacity={0.8} />)}
          <path d={vwap} fill="none" stroke={pal.accent} strokeWidth={2} />

          {selS && <rect className="al-fade" x={X(selS.em)} y={PT} width={Math.max(2, (selHead ? selHead[0] : X(asOf)) - X(selS.em))} height={H - PT - PB} fill={pal.textPrimary} fillOpacity={0.05} />}

          {vis.map((b, i) => {
            const x = cx(i), bw = Math.max(1.5, (X(bm[i] + BAR) - X(bm[i])) * 0.64), col = b[4] >= b[1] ? CHART_UP.light : CHART_DOWN.light
            const yo = Y(b[1]), yc = Y(b[4])
            return (
              <g key={b[0]} className="al-candle">
                <line x1={x} x2={x} y1={Y(b[2])} y2={Y(b[3])} stroke={col} strokeWidth={1} />
                <rect x={x - bw / 2} y={Math.min(yo, yc)} width={bw} height={Math.max(1, Math.abs(yc - yo))} fill={col} />
              </g>)
          })}

          {levels.map(([k, v, c]) => (
            <line key={'lv' + k} className="al-fade" x1={X(selS!.em)} x2={plotR} y1={Y(v)} y2={Y(v)} stroke={c} strokeWidth={1.2} strokeDasharray={k === 'TG' ? '6 3' : '3 3'} />))}

          {tm.map((s) => {
            const h = head(s)
            if (s.t.entry_fc == null || !h) return null
            const L = lineOf(s.t.line), on = s.t.key === sel
            // the fade animates opacity, so the dimming sits on a wrapper (an animation would override it)
            return <g key={'sp' + s.t.key} className={dim(s.t.key)}><line className="al-fade" x1={X(s.em)} y1={Y(s.t.entry_fc)} x2={h[0]} y2={h[1]}
              stroke={L.col} strokeWidth={on ? 2.2 : 1.3} strokeDasharray={on ? undefined : '4 3'} /></g>
          })}

          {stacks(tm.filter((s) => s.t.entry_fc != null), (s) => `${s.t.entry_t}|${s.t.entry_fc}|${s.t.dir}`).map((st) => {
            const s0 = st[0], px = X(s0.em), py = Y(s0.t.entry_fc as number), up = s0.t.dir !== '▼'
            return (
              <g key={'E' + s0.t.key}>
                <line x1={px} x2={px} y1={py} y2={up ? py + 8 : py - 8} stroke={lineOf(s0.t.line).col} strokeWidth={1} />
                {st.map((s) => <g key={'r' + s.t.key}>
                  <circle className={s.t.open && !s.outAt ? 'al-pulse' : 'al-ripple'} cx={px} cy={py} r={4} fill="none" stroke={lineOf(s.t.line).col} strokeWidth={1.4} />
                </g>)}
                <circle className="al-pop" cx={px} cy={py} r={3.8} fill={lineOf(s0.t.line).col} stroke="#fff" strokeWidth={1.5} />
                {st.map((s, i) => tag(s, i, up, py, px, false))}
              </g>)
          })}

          {stacks(tm.filter((s) => s.outAt && s.t.exit_fc != null), (s) => `${s.t.exit_t}|${s.t.exit_fc}|${s.t.dir}`).map((st) => {
            const s0 = st[0], px = X(s0.xm), py = Y(s0.t.exit_fc as number), up = s0.t.dir === '▼'
            return (
              <g key={'X' + s0.t.key}>
                <circle className="al-ripple" cx={px} cy={py} r={4} fill="none" stroke={lineOf(s0.t.line).col} strokeWidth={1.2} />
                <circle className="al-pop" cx={px} cy={py} r={3.6} fill="#fff" stroke={lineOf(s0.t.line).col} strokeWidth={1.8} />
                {st.map((s, i) => tag(s, i, up, py, px, true))}
              </g>)
          })}

          {tm.filter((s) => !s.outAt).map((s) => {
            const h = head(s)
            return h && <g key={'h' + s.t.key} className={dim(s.t.key)}>
              <circle className="al-pulse" cx={h[0]} cy={h[1]} r={4} fill="none" stroke={lineOf(s.t.line).col} strokeWidth={1.6} />
              <circle cx={h[0]} cy={h[1]} r={3} fill={lineOf(s.t.line).col} />
            </g>
          })}

          {selS && selHead && (() => {
            const t = selS.t, txt = `₹ ${sg(t.rs_lot, 0)}/lot · R ${sg(t.R, 2)}${selS.outAt ? '' : ' · khula'}`
            const w = txt.length * 6.1 + 12, x = Math.min(selHead[0] + 10, plotR - w - 4), y = Math.max(PT + 4, selHead[1] - 26)
            return <g key={'res' + t.key + selS.outAt} className="al-fade" transform={`translate(${x.toFixed(1)},${y.toFixed(1)})`}>
              <rect width={w} height={17} rx={4} fill={pal.textPrimary} />
              <text x={6} y={12} fontSize={10.5} fontWeight={700} fill={pal.card} fontFamily={MONO}>{txt}</text>
            </g>
          })()}
        </g>

        {live && cur == null && <g>
          <line x1={X(lastM)} x2={X(lastM)} y1={PT} y2={H - PB} stroke={pal.textPrimary} strokeDasharray="2 3" strokeWidth={1} />
          <text x={X(lastM) + 4} y={PT - 5} fontSize={10} fontWeight={700} fill={pal.textPrimary}>NOW · {hhmm(bm[n - 1])} bar</text>
        </g>}
        {cur != null && <g className="al-head" style={{ transform: `translateX(${X(asOf).toFixed(1)}px)` }}>
          <line x1={0} x2={0} y1={PT} y2={H - PB} stroke={pal.textPrimary} strokeWidth={1.2} />
          <rect x={-22} y={1} width={44} height={15} rx={3} fill={pal.textPrimary} />
          <text x={0} y={12} fontSize={10} fontWeight={700} fill={pal.card} textAnchor="middle" fontFamily={MONO}>{hhmm(asOf)}</text>
        </g>}
        {hover != null && hover <= upto && <line x1={cx(hover)} x2={cx(hover)} y1={PT} y2={H - PB} stroke={pal.textMuted} strokeWidth={1} opacity={0.6} pointerEvents="none" />}

        {ticks.map((p) => <text key={'t' + p} x={plotR + 6} y={Y(p) + 3.5} fontSize={10} fill={pal.textMuted} fontFamily={MONO}>{pf(p)}</text>)}
        {tticks.map((m) => <text key={'tt' + m} x={X(m)} y={H - 8} fontSize={10} fill={pal.textMuted} textAnchor="middle" fontFamily={MONO}>{hhmm(m)}</text>)}
        {last && <g>
          <rect x={plotR + 1} y={Y(last[4]) - 8} width={PR - 3} height={16} rx={3} fill={pal.textPrimary} />
          <text x={plotR + 6} y={Y(last[4]) + 4} fontSize={10} fontWeight={700} fill={pal.card} fontFamily={MONO}>{fp(last[4])}</text>
        </g>}
        {levels.map(([k, v, c]) => (
          <g key={'lt' + k} className="al-fade">
            <rect x={plotR + 1} y={Y(v) - 8} width={PR - 3} height={16} rx={3} fill="#fff" stroke={c} strokeWidth={1.2} />
            <text x={plotR + 5} y={Y(v) + 4} fontSize={9.5} fontWeight={700} fill={c} fontFamily={MONO}>{k} {fp(v)}</text>
          </g>))}
      </svg>

      <div style={{ display: 'flex', gap: 8, alignItems: 'center', padding: '8px 2px 2px', flexWrap: 'wrap' }}>
        <button className="al-btn" title="shuru se · from 09:15" onClick={() => { setCur(0); setPlaying(false) }}>⏮</button>
        <button className="al-btn primary" onClick={() => { if (playing) { setPlaying(false); return } if (cur == null || cur >= n - 1) setCur(0); setPlaying(true) }}>
          {playing ? '❚❚ ROKO' : '▶ PLAY'}
        </button>
        <span className="al-chip" style={{ marginLeft: 0 }}>{playing ? 'ruk jao' : 'din chalao'}</span>
        <span className="al-seg">{SPEEDS.map((s) => <button key={s} className={s === speed ? 'on' : ''} onClick={() => setSpeed(s)}>{s}×</button>)}</span>
        <input type="range" min={0} max={n - 1} value={upto} aria-label="replay bar"
          onChange={(e) => { setPlaying(false); setCur(Number(e.target.value)) }} style={{ flex: 1, minWidth: 140, accentColor: pal.textPrimary }} />
        <span className="mono" style={{ fontWeight: 700, minWidth: 44 }}>{hhmm(asOf)}</span>
        <span className="mono" style={{ color: pal.textMuted, fontSize: 11 }}>bar {upto + 1}/{n}</span>
        <span className="mono" style={{ color: pal.textSecondary, fontSize: 11 }}>{nIn} ghusa · {nOut} nikla</span>
        <button className={`al-btn ${cur == null ? 'on' : ''}`} onClick={() => { setPlaying(false); setCur(null) }}>{live ? '■ LIVE · abhi' : '■ POORA DIN'}</button>
      </div>
      {selT && !selS && <div style={{ fontSize: 11, color: pal.textMuted, padding: '2px' }}>the selected trade fires at {selT.entry_t} — the replay has not reached it yet</div>}
    </div>)
}
