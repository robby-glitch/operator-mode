import { useEffect, useMemo, useState } from 'react'
import type { CSSProperties, ReactNode } from 'react'
import { usePalette, MONO } from '../theme'
import DayChart from './DayChart'
import { IDXS, LINES, KIND, lineOf, setupChip, exitChip, sg, fp, dayLabel, istNow, hms, toTrades, tally, strengthText } from './algoModel'
import type { Doc, Ev, Trade } from './algoModel'
import './algo.css'

/* ── ALGO — the paper lines, one screen (Mary, 7 Nov 2026: "track and see for my self these test when they were
   trigged … if it would be thats day chart would be awesome"). Draws GET /api/algo verbatim: `panel` (shadow.py, the
   evening score, 16:10) and `live` (live_algo.py, every minute in market hours). Top to bottom: status · lines + index
   · day strip · the day chart with "play the day" beside the live FIRED feed · the ledger · the scoreboard, kill rules,
   skips. LIGHT; counts, never a rate; green/red stay direction-only, so ₹ is ink; SEEN rows are context, never proof;
   display only — no order path. */

const POLL_MS = 20000

export default function AlgoTab() {
  const pal = usePalette()
  const [doc, setDoc] = useState<Doc | null>(null)
  const [why, setWhy] = useState<string | null>('reading…')
  useEffect(() => {
    let alive = true
    const load = async () => {
      try {
        const res = await fetch('/api/algo')
        if (!res.ok) throw new Error(res.status === 404 ? 'the server has no /api/algo yet — restart TapeMap after the close to load it' : `HTTP ${res.status}`)
        const j = (await res.json()) as Doc
        if (alive) { setDoc(j); setWhy(null) }
      } catch (e) {
        if (alive) setWhy(`could not check — ${e instanceof Error ? e.message : String(e)}`)
      }
    }
    load()
    const id = window.setInterval(() => { if (!document.hidden) load() }, POLL_MS)
    return () => { alive = false; window.clearInterval(id) }
  }, [])

  const [idx, setIdx] = useState<string>('NIFTY')
  const [on, setOn] = useState<Set<string>>(() => new Set(LINES))
  const [day, setDay] = useState<string | null>(null)
  const [allDays, setAllDays] = useState(false)
  const [showSeen, setShowSeen] = useState(true)
  const [sel, setSel] = useState<string | null>(null)
  const [openLines, setOpenLines] = useState<Set<string>>(() => new Set())

  const trades = useMemo(() => (doc ? toTrades(doc) : []), [doc])
  const shown = useMemo(() => trades.filter((t) => on.has(t.line)), [trades, on])
  const liveDay = doc?.live.ok ? doc.live.day : undefined
  const days = useMemo(() => {
    const m = new Map<string, Trade[]>()
    for (const t of shown) m.set(t.day, [...(m.get(t.day) ?? []), t])
    if (liveDay && !m.has(liveDay)) m.set(liveDay, [])
    return [...m.entries()].sort((a, b) => (a[0] < b[0] ? 1 : -1))
  }, [shown, liveDay])
  useEffect(() => {
    if (day || !days.length) return
    const [d, ts] = days[0]
    setDay(d)
    if (!ts.some((t) => t.idx === 'NIFTY') && ts.some((t) => t.idx === 'SENSEX')) setIdx('SENSEX')
  }, [day, days])
  const dayTrades = useMemo(() => shown.filter((t) => t.day === day).sort((a, b) => (a.entry_t < b.entry_t ? -1 : 1)), [shown, day])
  const chartTrades = useMemo(() => dayTrades.filter((t) => t.idx === idx), [dayTrades, idx])

  const vars = { '--al-card': pal.card, '--al-border': pal.border, '--al-inset': pal.inset, '--al-text': pal.textPrimary, '--al-sec': pal.textSecondary, '--al-muted': pal.textMuted, '--al-caution': pal.caution, '--al-mono': MONO } as CSSProperties
  if (!doc) return <div className="al-root al-card" style={{ ...vars, margin: 12, padding: '12px 14px', color: pal.textSecondary }}><b style={{ color: pal.textPrimary }}>ALGO</b> — {why ?? 'reading…'}</div>

  const { panel, live } = doc
  const chip = (t: string) => (t ? <span className="al-chip">{t}</span> : null)
  const ltag = (l: string, name = true) => {
    const L = lineOf(l)
    return <span className="al-lt"><i className="al-sw" style={{ background: L.col }}>{L.code}</i>{name && <span style={{ fontFamily: 'inherit', fontWeight: 600 }}>{L.name}</span>}</span>
  }
  const kindPill = (t: Trade) => t.kind === 'seen' ? <span className="al-pill seen">SEEN · not proof</span>
    : t.kind === 'live' ? <span className="al-pill ink">{t.open ? <><i className="al-dot" style={{ width: 6, height: 6 }} />OPEN</> : 'LIVE'}</span>
    : <span className="al-pill solid">FORWARD</span>
  const short = (s: string, n = 26) => (s.length > n ? s.slice(0, n - 1) + '…' : s)

  // ── status: live file and evening score
  const now = istNow(), today = now.toISOString().slice(0, 10)
  const nowS = now.getUTCHours() * 3600 + now.getUTCMinutes() * 60 + now.getUTCSeconds()
  const market = now.getUTCDay() > 0 && now.getUTCDay() < 6 && nowS >= 9 * 3600 + 15 * 60 && nowS <= 15 * 3600 + 45 * 60
  const w5 = live.written ? live.written.slice(0, 5) : '—'
  const lag = live.ok && live.written && live.day === today ? nowS - hms(live.written) : null
  const stale = live.ok && market && (live.day !== today || (lag != null && lag > 180))
  const ld = live.day ? dayLabel(live.day).dm : '—'
  const status: ReactNode = !live.ok ? <span className="al-pill warn">LIVE FILE · could not check</span>
    : stale ? <span className="al-pill alarm">STALE</span>
    : live.day === today && market ? <span className="al-pill ink"><i className="al-dot" style={{ width: 7, height: 7 }} />LIVE · written {live.written}</span>
    : live.day === today ? <span className="al-pill">MARKET BAND · last file {w5}</span>
    : <span className="al-pill">LAST SESSION {ld} · last file {w5}</span>
  const hits = (panel.kills ?? []).filter((k) => k.hit).length

  // ── the chart's record for (idx, day)
  const liveBars = day && day === liveDay ? live.chart?.[idx] : undefined
  const bars = liveBars?.length ? liveBars : day ? panel.charts?.[`${idx}|${day}`] ?? null : null
  const chartWhy = bars ? null : !day ? 'no day on record yet'
    : day === liveDay && !live.chart && !panel.charts?.[`${idx}|${day}`] ? 'could not check — this live file has no chart yet (it comes from the next live run)'
    : 'could not check — no record for that day'
  const isLive = !!liveBars?.length && liveDay === today
  const selT = trades.find((t) => t.key === sel) ?? null
  const pick = (t: Trade) => { setSel(t.key); setDay(t.day); setIdx(t.idx) }
  const pickDay = (d: string, ts: Trade[]) => {
    setDay(d); setSel(null); setAllDays(false)
    const other = IDXS.find((x) => x !== idx)!
    if (!ts.some((t) => t.idx === idx) && ts.some((t) => t.idx === other)) setIdx(other)
  }

  // ── live FIRED feed: every line's events, newest first; a refused leg is the market's fact, shown once
  const liveLines = Object.keys(live.lines ?? {}).sort((a, b) => (LINES.indexOf(a) + 1 || 99) - (LINES.indexOf(b) + 1 || 99))
  const refSeen = new Set<string>()
  const evs = (live.ok ? liveLines.flatMap((ln) => (live.lines?.[ln]?.events ?? []).map((e) => ({ ...e, line: ln }))) : [])
    .filter((e) => e.kind !== 'REFUSED' || (!refSeen.has(e.idx + e.t) && !!refSeen.add(e.idx + e.t)))
    .sort((a, b) => (a.t < b.t ? 1 : a.t > b.t ? -1 : 0))
  const count = (k: Ev['kind']) => evs.filter((e) => e.kind === k).length
  const evPill = (e: Ev) => e.kind === 'BADA' ? <span className="al-pill solid">BADA MOVE</span>
    : e.kind === 'FAILED' ? <span className="al-pill alarm">FILL NAHI</span>
    : e.kind === 'REFUSED' ? <span className="al-pill warn">{e.now && e.now.quality !== 'TREND' ? 'CHHODA · LEG RUKA' : 'CHHODA · LEG CHAL RAHA'}</span>
    : e.kind === 'ENTRY' ? <span className="al-pill ink">GHUSA</span> : <span className="al-pill">NIKLA</span>
  const evNum = (e: Ev) => e.kind === 'ENTRY' ? (e.side === 'SELL' ? 'bech kar ghusa' : 'kharid kar ghusa')
    : e.kind === 'EXIT' ? `₹ ${sg(e.num, 0)}/lot` : e.kind === 'BADA' ? `khula ₹ ${sg(e.num, 0)}/lot`
    : e.kind === 'REFUSED' ? `leg ${e.now?.pts ?? e.num ?? '—'} pts` : 'strike nahi mila'
  const evPick = (e: Ev & { line: string }) => {
    const t = trades.find((x) => x.day === liveDay && x.line === e.line && x.idx === e.idx && x.setup === e.setup && x.entry_t <= e.t && x.exit_t >= e.t)
    if (t) { if (!on.has(t.line)) setOn(new Set([...on, t.line])); pick(t) } else if (liveDay) { setDay(liveDay); setIdx(e.idx) }
  }
  const openRows = live.ok ? liveLines.flatMap((ln) => (live.lines?.[ln]?.open ?? []).map((r) => ({ ...r, line: ln }))) : []

  // ── ledger
  const ledger = (allDays ? shown : dayTrades).filter((t) => showSeen || t.kind !== 'seen')
    .sort((a, b) => (a.day !== b.day ? (a.day < b.day ? 1 : -1) : a.entry_t < b.entry_t ? -1 : 1))
  const noRow = day && !allDays ? LINES.filter((l) => on.has(l) && !dayTrades.some((t) => t.line === l)) : []
  const noRowWhy = (l: string) => {
    if (day === liveDay && live.lines?.[l]) {
      const s = live.lines[l].skipped[live.lines[l].skipped.length - 1]
      return s ? `no trade · last refusal ${s.idx} ${s.setup} ${s.t}: ${short(s.why, 44)}` : 'no trade · no signal yet'
    }
    if (day === liveDay && live.ok) return 'not in the live file (line not running live)'
    if (panel.latest?.day === day && panel.latest.no_trade.includes(l)) return 'no trade · refusals in the replay log'
    return 'no row on record'
  }

  // ── scoreboard
  const fwd = panel.forward ?? []
  const sumCells = (cs: typeof fwd) => cs.length ? { n: cs.reduce((a, c) => a + c.n, 0), w: cs.reduce((a, c) => a + c.w, 0), rs: cs.reduce((a, c) => a + c.rs_lot, 0) } : null
  type Score = { n: number; w: number; rs: number | null; wo: number | null }
  const fScore = (cs: typeof fwd, ts: Trade[]): Score | null => {
    const s = sumCells(cs)
    if (!s) return null
    const t = tally(ts)
    return { n: s.n, w: s.w, rs: s.n ? s.rs : null, wo: t.n === s.n && s.n ? t.wo : null }
  }
  const sScore = (ts: Trade[]): Score | null => (ts.length ? tally(ts) : null)
  const scoreCells = (s: Score | null, kind: 'f' | 's') => {
    if (!s) return <><td className="r" colSpan={4} style={{ color: pal.textMuted, fontFamily: 'inherit' }}>{kind === 'f' ? 'no forward cell' : 'no seen row'}</td><td /></>
    const state = kind === 's' ? <span className="al-pill seen">not proof{s.n < 15 ? ' · kam data' : ''}</span>
      : s.n === 0 ? <span className="al-pill">abhi koi nahi</span>
      : s.n < 15 ? <span className="al-pill">INCONCLUSIVE · kam data</span> : <span className="al-pill ink">n ≥ 15</span>
    // SEEN stays secondary: muted ink, no weight; FORWARD carries the bold
    const mute = kind === 's' ? { color: pal.textSecondary } : undefined
    return <>
      <td className="r" style={mute}>{s.n}</td><td className="r" style={mute}>{s.n ? `W ${s.w} / L ${s.n - s.w}` : '—'}</td>
      <td className={kind === 'f' ? 'r big' : 'r'} style={mute}>{sg(s.rs, 0)}</td><td className="r" style={mute}>{sg(s.wo, 0)}</td><td>{state}</td>
    </>
  }
  const scoreRows: ReactNode[] = []
  for (const ln of LINES) {
    const fT = trades.filter((t) => t.line === ln && t.kind === 'forward'), sT = trades.filter((t) => t.line === ln && t.kind === 'seen')
    const allC = fwd.filter((c) => c.line === ln && c.idx === 'all' && c.setup === 'all')
    const isOpen = openLines.has(ln)
    scoreRows.push(
      <tr key={ln} className="click" onClick={() => { const s = new Set(openLines); if (isOpen) s.delete(ln); else s.add(ln); setOpenLines(s) }}>
        <td className="t"><span style={{ display: 'inline-block', width: 12, color: pal.textMuted, transition: 'transform 140ms', transform: isOpen ? 'rotate(90deg)' : 'none' }}>▸</span>{ltag(ln)}{chip(lineOf(ln).chip)}</td>
        {scoreCells(fScore(allC, fT), 'f')}{scoreCells(sScore(sT), 's')}
      </tr>)
    if (!isOpen) continue
    for (const ix of IDXS) {
      const cs = fwd.filter((c) => c.line === ln && c.idx === ix)
      const fi = fT.filter((t) => t.idx === ix), si = sT.filter((t) => t.idx === ix)
      if (!cs.length && !si.length) continue
      scoreRows.push(<tr key={ln + ix} className="tot sub"><td className="t" style={{ paddingLeft: 30 }}>{ix} · all setups</td>{scoreCells(fScore(cs, fi), 'f')}{scoreCells(sScore(si), 's')}</tr>)
      const setups = [...new Set([...cs.map((c) => c.setup), ...si.map((t) => t.setup)])].sort()
      for (const st of setups) scoreRows.push(
        <tr key={ln + ix + st} className="sub">
          <td className="t" style={{ paddingLeft: 42 }}>{st}{chip(setupChip(st))}</td>
          {scoreCells(fScore(cs.filter((c) => c.setup === st), fi.filter((t) => t.setup === st)), 'f')}
          {scoreCells(sScore(si.filter((t) => t.setup === st)), 's')}
        </tr>)
    }
  }

  const dl = day ? dayLabel(day) : null
  const kinds = new Set(chartTrades.map((t) => t.kind))
  const skipsOf = (k: 'v4' | 'v5' | 'v6' | 'v7') => panel[`${k}_skips`]

  return (
    <div className="al-root" style={{ ...vars, padding: 12 }}>
      {/* ── status bar */}
      <div className="al-card" style={{ padding: '9px 14px', display: 'flex', gap: 16, alignItems: 'center', flexWrap: 'wrap', marginBottom: 8 }}>
        <b style={{ fontSize: 15, letterSpacing: 2 }}>ALGO</b>
        <span className="al-pill">PAPER · no orders</span>
        <span style={{ width: 1, height: 18, background: pal.border }} />
        {status}
        {live.ok && Object.entries(live.idx ?? {}).map(([k, v]) => <span key={k} className="mono" style={{ fontSize: 11, color: pal.textSecondary }}>{k} {v.asof ? `as of ${v.asof}` : <span style={{ color: pal.caution }}>{v.why ?? 'could not check'}</span>}</span>)}
        {why && <span className="al-pill warn">{short(why, 60)}</span>}
        <span style={{ flex: 1 }} />
        <span className="al-lab">evening score</span>
        {panel.ok ? <>
          <span className="mono" style={{ fontSize: 11 }}>forward <b>{panel.sessions}</b> sessions{panel.first ? ` · ${dayLabel(panel.first).dm} → ${dayLabel(panel.last ?? panel.first).dm}` : ''}</span>
          <span className="mono" style={{ fontSize: 11, color: pal.textMuted }}>built {panel.built_at} · next 16:10</span>
          <span className={`al-pill ${hits ? 'alarm' : ''}`}>{hits ? `${hits} KILL RUKO` : 'kills · sab dekh rahe'}</span>
        </> : <span className="al-pill warn">could not check — {panel.why ?? 'no panel'}</span>}
      </div>
      {!live.ok && <div className="al-banner warn" style={{ marginBottom: 8 }}>LIVE FILE · could not check — {live.why ?? 'no live file'}</div>}
      {stale && <div className={`al-banner ${live.day !== today || (lag ?? 0) > 600 ? 'alarm' : 'warn'}`} style={{ marginBottom: 8 }}>
        STALE · {live.day !== today ? `no live file for today · last file ${ld} ${w5}` : `last file ${w5} · ${Math.round((lag ?? 0) / 60)} min old`}
        <span style={{ fontWeight: 500 }}>purana · is live_algo.py running?</span>
      </div>}
      {live.ok && live.stale_why && <div className="al-banner warn" style={{ marginBottom: 8 }}>{live.stale_why}</div>}
      {panel.ok && panel.why_empty && <div className="al-banner warn" style={{ marginBottom: 8 }}>{panel.why_empty}</div>}

      {/* ── index + lines */}
      <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap', marginBottom: 6 }}>
        <span className="al-seg">{IDXS.map((x) => <button key={x} className={x === idx ? 'on' : ''} onClick={() => { setIdx(x); setSel(null) }}>{x}</button>)}</span>
        {LINES.map((l) => {
          const L = lineOf(l), n = dayTrades.filter((t) => t.line === l).length
          return (
            <button key={l} className={`al-linechip ${on.has(l) ? '' : 'off'}`} title={`${L.name} · ${L.chip}`}
              onClick={() => { const s = new Set(on); if (s.has(l)) s.delete(l); else s.add(l); setOn(s) }}>
              <i className="al-sw" style={{ background: L.col }}>{L.code}</i>{L.name}<span className="al-chip" style={{ marginLeft: 0 }}>{L.chip}</span>
              {on.has(l) && n > 0 && <b className="mono" style={{ fontSize: 10.5 }}>{n}</b>}
            </button>)
        })}
        <button className="al-btn" onClick={() => setOn(new Set(on.size === LINES.length ? [] : LINES))}>{on.size === LINES.length ? 'none' : 'sab · all'}</button>
      </div>

      {/* ── day strip */}
      <div className="al-strip">
        <button className={`al-day ${allDays ? 'on' : ''}`} onClick={() => setAllDays(!allDays)}>
          <div className="dm">ALL DAYS</div>
          <div className="meta"><span className="mono">{shown.length}</span><span style={{ color: pal.textMuted }}>sab din</span></div>
          <div className="meta" style={{ color: pal.textMuted }}>ledger</div>
        </button>
        {days.map(([d, ts], i) => {
          const here = ts.filter((t) => t.idx === idx), other = ts.length - here.length
          const real = here.filter((t) => t.kind !== 'seen'), seenOnly = !real.length && here.length > 0
          const net = tally(real.length ? real : here).rs
          const mark = d === liveDay && ts.some((t) => t.kind === 'live') ? 'LIVE' : d === liveDay && !ts.length ? 'LIVE' : real.length && here.length > real.length ? 'F+S' : real.length ? 'F' : here.length ? 'S' : '—'
          const lab = dayLabel(d)
          return (
            <button key={d} className={`al-day ${!allDays && d === day ? 'on' : ''} ${seenOnly ? 'seen' : ''}`} style={{ animationDelay: `${Math.min(i, 20) * 18}ms` }}
              title={`${d} · ${here.length} trades on ${idx}${other ? ` · ${other} on the other index` : ''}${seenOnly ? ' · SEEN, not proof' : ''}`} onClick={() => pickDay(d, ts)}>
              <div><span className="dm">{lab.dm}</span><span className="wd">{lab.wd}</span></div>
              <div className="meta">
                <span className="mono" style={{ fontWeight: 700 }}>{here.length || (other ? '—' : 0)}</span>
                <span style={{ fontWeight: 800, fontSize: 9.5, letterSpacing: 0.5, color: mark === 'LIVE' ? pal.textPrimary : seenOnly ? pal.textMuted : pal.textPrimary }}>
                  {mark === 'LIVE' && <i className="al-dot" style={{ width: 6, height: 6, marginRight: 3 }} />}{mark}</span>
              </div>
              <div className="meta mono" style={{ color: seenOnly ? pal.textMuted : pal.textPrimary }}>
                {here.length ? `₹ ${sg(net, 0)}` : other ? `other idx ${other}` : 'no trade yet'}
              </div>
            </button>)
        })}
      </div>

      {/* ── chart + live feed */}
      <div className="al-grid">
        <div className="al-card" style={{ padding: '10px 12px' }}>
          <div style={{ display: 'flex', gap: 10, alignItems: 'baseline', flexWrap: 'wrap', marginBottom: 6 }}>
            <b style={{ letterSpacing: 0.6 }}>DAY CHART</b>
            <span className="mono" style={{ fontWeight: 700 }}>{idx} FUT · 3-min</span>
            {dl && <span className="mono">{dl.dm} {dl.wd}</span>}
            {kinds.has('forward') && <span className="al-pill solid">FORWARD</span>}
            {kinds.has('live') && <span className="al-pill ink">LIVE · unscored</span>}
            {kinds.has('seen') && <span className="al-pill seen">SEEN · not proof<span className="al-chip">dekha hua din</span></span>}
            <span className="mono" style={{ color: pal.textSecondary }}>{chartTrades.length} trade{chartTrades.length === 1 ? '' : 's'}{chartTrades.length ? '' : ' · koi trade nahi'}</span>
            <span style={{ flex: 1 }} />
            <span className="al-lab">{liveBars?.length ? '[M] live file · every minute' : bars ? '[M] evening record' : ''}</span>
          </div>
          <DayChart key={`${idx}|${day}`} bars={bars} why={chartWhy} trades={chartTrades} sel={sel} onSel={setSel} live={isLive} />
          {/* the selected trade, in full */}
          <div style={{ borderTop: `1px solid ${pal.border}`, marginTop: 8, paddingTop: 8, minHeight: 46 }}>
            {selT ? <div key={selT.key} className="al-fade" style={{ display: 'flex', gap: '6px 18px', flexWrap: 'wrap', alignItems: 'baseline' }}>
              {ltag(selT.line)}{kindPill(selT)}
              {([
                ['setup', <>{selT.setup}{chip(setupChip(selT.setup))}</>],
                ['legs', <>{selT.side} {selT.legs}{selT.lots ? ` × ${selT.lots}` : ''}{chip(selT.side === 'SELL' ? 'bech' : 'kharid')}</>],
                ['time', `${selT.entry_t} → ${selT.open ? 'khula' : selT.exit_t}`],
                [selT.open ? 'in → now' : 'in → out', `${fp(selT.entry_fc)} → ${fp(selT.exit_fc)}`],
                ['SL', <>{fp(selT.stop)}{selT.stop_last != null && selT.stop_last !== selT.stop ? ` → ${fp(selT.stop_last)}` : ''}{chip('stop line')}</>],
                ['TG', selT.target == null ? <>ride{chip('nishana nahi')}</> : fp(selT.target)],
                ['fut pts', sg(selT.fut_pts, 1)], ['prem pts', sg(selT.prem_pts, 1)],
                ['₹ / lot', <b style={{ fontSize: 14 }}>{sg(selT.rs_lot, 0)}</b>], ['R', sg(selT.R, 2)],
                ['exit', <>{short(selT.exit, 40)}{chip(exitChip(selT.exit))}</>],
                ...(selT.strength ? [['strength', <>{strengthText(selT.strength)} · max {selT.strength[1]}/5{chip('taakat')}</>] as [string, ReactNode]] : []),
                ...(selT.margin != null ? [['card', <>{signed0(selT.margin)}{chip(selT.margin >= 2 ? 'card haan' : 'card ka jod')}</>] as [string, ReactNode]] : []),
              ] as [string, ReactNode][]).map(([k, v]) => <span key={k}><span className="al-lab" style={{ marginRight: 5 }}>{k}</span><span className="mono">{v}</span></span>)}
              {selT.card && <div style={{ flexBasis: '100%', display: 'flex', gap: 5, flexWrap: 'wrap' }}>
                {selT.card.split(' · ').map((v) => <span key={v} className={`al-pill ${/ with$/.test(v) ? 'ink' : / against$/.test(v) ? 'warn' : ''}`}>{v}</span>)}
              </div>}
            </div> : <span style={{ color: pal.textMuted, fontSize: 11.5 }}>click a marker or a ledger row<span className="al-chip">trade kholo</span></span>}
          </div>
        </div>

        <div className="al-card" style={{ overflow: 'hidden' }}>
          <div style={{ padding: '10px 12px 8px', borderBottom: `1px solid ${pal.border}` }}>
            <div style={{ display: 'flex', gap: 8, alignItems: 'baseline' }}>
              <b style={{ letterSpacing: 0.6 }}>FIRED</b><span className="al-chip" style={{ marginLeft: 0 }}>aaj kya hua</span>
              <span style={{ flex: 1 }} />
              <span className="mono" style={{ fontSize: 11, color: pal.textSecondary }}>{live.ok ? `${ld} · ${live.day === today ? 'aaj' : 'last session'}` : '—'}</span>
            </div>
            {live.ok && <div className="mono" style={{ display: 'flex', gap: 10, flexWrap: 'wrap', fontSize: 10.5, color: pal.textSecondary, marginTop: 5 }}>
              <span><b>{count('ENTRY')}</b> ghusa</span><span><b>{count('EXIT')}</b> nikla</span>
              <span style={count('BADA') ? { color: pal.textPrimary, fontWeight: 700 } : undefined}><b>{count('BADA')}</b> bada move</span>
              <span style={count('REFUSED') ? { color: pal.caution, fontWeight: 700 } : undefined}><b>{count('REFUSED')}</b> chhoda</span>
              <span style={count('FAILED') ? { color: pal.caution, fontWeight: 700 } : undefined}><b>{count('FAILED')}</b> fill nahi</span>
            </div>}
          </div>
          {!live.ok ? <div style={{ padding: 12, color: pal.textSecondary }}>could not check — {live.why ?? 'no live file'}</div> : <>
            {openRows.length > 0 && <div style={{ background: pal.inset }}>
              <div className="al-lab" style={{ padding: '6px 10px 0' }}>open now · khule saude</div>
              {openRows.map((r) => (
                <div key={r.line + r.idx + r.entry_t} className="al-open">
                  <i className="al-dot" style={{ background: lineOf(r.line).col }} />
                  <span>{ltag(r.line, false)} <b className="mono">{r.idx}</b> {r.setup}{chip(setupChip(r.setup))}</span>
                  <b className="mono" style={{ fontSize: 14 }}><span key={r.rs_lot ?? 'x'} className="al-tick">₹ {sg(r.rs_lot, 0)}</span></b>
                  <span />
                  <span className="mono" style={{ fontSize: 10.5, color: pal.textSecondary }}>{r.legs} × {r.lots} · since {r.entry_t} · SL {fp(r.stop)}</span>
                  <span className="mono" style={{ fontSize: 10.5, color: pal.textSecondary }}>R {sg(r.R, 2)}</span>
                </div>))}
            </div>}
            <div className="al-feed">
              {evs.length === 0 && <div style={{ padding: 12, color: pal.textMuted }}>no event yet · {live.day === today ? 'nothing fired today' : `nothing fired on ${ld}`}</div>}
              {evs.map((e, i) => {
                const loud = e.kind === 'FAILED' || e.kind === 'REFUSED'
                return (
                  <div key={`${e.line}|${e.kind}|${e.idx}|${e.t}|${e.setup}`} className={`al-ev ${e.kind === 'BADA' ? 'bada' : loud ? 'loud' : ''}`}
                    style={{ animationDelay: `${Math.min(i, 16) * 28}ms` }} onClick={() => evPick(e)} title={e.why ?? e.text}>
                    <b className="mono">{e.t}</b>
                    <span style={{ display: 'flex', gap: 5, alignItems: 'center', flexWrap: 'wrap' }}>{evPill(e)}{ltag(e.line, false)}<b className="mono" style={{ fontSize: 11 }}>{e.idx}</b><span className="mono" style={{ fontSize: 11 }}>{e.setup}</span></span>
                    <span className="mono" style={{ fontSize: 10.5, fontWeight: 700, textAlign: 'right' }}>{evNum(e)}</span>
                    <span />
                    <span className="mono" style={{ fontSize: 10.5, color: pal.textSecondary, gridColumn: '2 / 4', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{e.text}{e.why ? ` · ${e.why}` : ''}</span>
                  </div>)
              })}
            </div>
            <div style={{ borderTop: `1px solid ${pal.border}`, padding: '6px 10px 8px' }}>
              <div className="al-lab" style={{ marginBottom: 3 }}>khali · no trade</div>
              {LINES.filter((l) => !(live.lines?.[l]?.open.length || live.lines?.[l]?.closed.length)).map((l) => {
                const L = live.lines?.[l], s = L?.skipped[L.skipped.length - 1]
                return <div key={l} style={{ display: 'flex', gap: 6, fontSize: 10.5, color: pal.textSecondary, padding: '1px 0' }} title={s?.why}>
                  {ltag(l, false)}<span className="mono">{!L ? 'not in the live file' : s ? `last refusal ${s.idx} ${s.setup} ${s.t} · ${short(s.why, 30)}` : 'no signal yet'}</span>
                </div>
              })}
            </div>
          </>}
        </div>
      </div>

      {/* ── ledger */}
      <div className="al-card" style={{ marginTop: 10, padding: '10px 12px' }}>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap', marginBottom: 6 }}>
          <b style={{ letterSpacing: 0.6 }}>LEDGER</b>
          <span className="al-seg">
            <button className={!allDays ? 'on' : ''} onClick={() => setAllDays(false)}>{dl ? `${dl.dm} · is din` : 'this day'}</button>
            <button className={allDays ? 'on' : ''} onClick={() => setAllDays(true)}>ALL DAYS · sab din</button>
          </span>
          <label style={{ display: 'inline-flex', gap: 5, alignItems: 'center', fontSize: 11, color: pal.textSecondary, cursor: 'pointer' }}>
            <input type="checkbox" checked={showSeen} onChange={(e) => setShowSeen(e.target.checked)} style={{ accentColor: pal.textPrimary }} />SEEN rows<span className="al-chip">dekha hua din</span>
          </label>
          <span style={{ flex: 1 }} />
          <span className="mono" style={{ fontSize: 11, color: pal.textMuted }}>{ledger.length} rows · fut pts per index, never summed across · ₹/lot is the cross-line unit</span>
        </div>
        <div style={{ maxHeight: allDays ? 460 : undefined, overflowY: allDays ? 'auto' : undefined }}>
          <table className="al-tbl">
            <thead><tr>
              {allDays && <th>day</th>}<th>in → out</th><th>line</th><th>idx</th><th>setup</th><th>side · legs</th>
              <th className="r">entry → exit</th><th className="r">fut pts</th><th className="r">₹ / lot</th><th className="r">R</th><th>exit</th><th>strength</th><th>record</th>
            </tr></thead>
            <tbody>
              {ledger.map((t) => (
                <tr key={t.key} className={`click ${t.kind === 'seen' ? 'seen' : ''} ${t.key === sel ? 'sel' : ''}`} onClick={() => pick(t)} title={t.exit}
                  style={t.idx !== idx && !allDays ? { opacity: 0.75 } : undefined}>
                  {allDays && <td>{dayLabel(t.day).dm}</td>}
                  <td>{t.entry_t} → {t.open ? <b>khula</b> : t.exit_t}</td>
                  <td className="t">{ltag(t.line, false)}</td>
                  <td>{t.idx}</td>
                  <td>{t.setup}{t.dir ? ` ${t.dir}` : ''}{chip(setupChip(t.setup))}</td>
                  <td>{t.legs}{chip(t.side === 'SELL' ? 'bech' : 'kharid')}</td>
                  <td className="r">{fp(t.entry_fc)} → {fp(t.exit_fc)}</td>
                  <td className="r">{sg(t.fut_pts, 1)}</td>
                  <td className="r big">{sg(t.rs_lot, 0)}</td>
                  <td className="r">{sg(t.R, 2)}</td>
                  <td className="t">{short(t.exit, 24)}{chip(exitChip(t.exit))}</td>
                  <td>{t.strength ? <>{strengthText(t.strength)}{chip('taakat')}</> : ''}</td>
                  <td className="t">{kindPill(t)}{t.kind !== 'forward' && chip(KIND[t.kind].chip)}</td>
                </tr>))}
              {!ledger.length && <tr><td colSpan={13} className="t" style={{ color: pal.textMuted }}>{!on.size ? 'no line selected' : allDays ? 'no trade on record for these lines' : 'no trade on record for these lines this day'}</td></tr>}
            </tbody>
          </table>
        </div>
        {noRow.length > 0 && <div style={{ marginTop: 6, display: 'flex', gap: 14, flexWrap: 'wrap', fontSize: 10.5, color: pal.textMuted }}>
          {noRow.map((l) => <span key={l} title={noRowWhy(l)}>{ltag(l, false)} <span className="mono">{short(noRowWhy(l), 60)}</span></span>)}
        </div>}
      </div>

      {/* ── scoreboard */}
      <div className="al-card" style={{ marginTop: 10, padding: '10px 12px' }}>
        <div style={{ display: 'flex', gap: 10, alignItems: 'baseline', flexWrap: 'wrap', marginBottom: 6 }}>
          <b style={{ letterSpacing: 0.6 }}>SCOREBOARD</b>
          <span className="mono" style={{ fontSize: 11, color: pal.textMuted }}>counts only · ₹ per lot · under 15 rows = INCONCLUSIVE · click a line for index + setup</span>
        </div>
        <table className="al-tbl">
          <thead>
            <tr><th /><th colSpan={5} style={{ color: pal.textPrimary }}>FORWARD · scored day by day{panel.first ? ` · from ${dayLabel(panel.first).dm}` : ''}</th>
              <th colSpan={5}>SEEN · not proof <span className="al-chip">dekha hua din</span></th></tr>
            <tr><th>line</th><th className="r">n</th><th className="r">W / L</th><th className="r">₹ / lot</th><th className="r">w/o best</th><th>state</th>
              <th className="r">n</th><th className="r">W / L</th><th className="r">₹ / lot</th><th className="r">w/o best</th><th>state</th></tr>
          </thead>
          <tbody>{scoreRows}</tbody>
        </table>
        {panel.research_days && <div style={{ marginTop: 6, fontSize: 10.5, color: pal.textMuted }} className="mono">seen days: {panel.research_days}</div>}
      </div>

      {/* ── kill rules + skips */}
      <div style={{ display: 'grid', gridTemplateColumns: 'minmax(0, 1fr) 300px', gap: 10, marginTop: 10, alignItems: 'start' }}>
        <div className="al-card" style={{ padding: '10px 12px' }}>
          <div style={{ display: 'flex', gap: 10, alignItems: 'baseline', marginBottom: 8 }}>
            <b style={{ letterSpacing: 0.6 }}>KILL RULES</b><span className="mono" style={{ fontSize: 11, color: pal.textMuted }}>n of need · {hits} triggered</span>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(250px, 1fr))', gap: '8px 14px' }}>
            {(panel.kills ?? []).map((k, i) => (
              <div key={k.id + i} title={k.what}>
                <div style={{ display: 'flex', gap: 6, alignItems: 'baseline' }}>
                  <b className="mono" style={{ fontSize: 11 }}>{k.id}</b>
                  <span style={{ fontSize: 10.5, color: pal.textSecondary, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', flex: 1 }}>{k.what}</span>
                </div>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginTop: 3 }}>
                  <div className={`al-meter ${k.hit ? 'hit' : ''}`} style={{ flex: 1 }}><i style={{ width: `${Math.min(100, (Math.abs(k.n) / (k.need || 1)) * 100)}%`, animationDelay: `${i * 25}ms` }} /></div>
                  <span className="mono" style={{ fontSize: 10.5, minWidth: 54, textAlign: 'right' }}>{k.n} of {k.need}</span>
                  {k.hit ? <span className="al-pill alarm">RUKO · TRIGGERED</span> : <span className="al-pill">dekh rahe</span>}
                </div>
              </div>))}
            {!(panel.kills ?? []).length && <span style={{ color: pal.textMuted }}>{panel.ok ? 'no kill rule in the panel' : 'could not check — no panel'}</span>}
          </div>
          <div style={{ marginTop: 8, fontSize: 10.5, color: pal.textMuted }}>K8 / F-K8 and K10 / F-K9 need the live CARD: check by hand.</div>
        </div>
        <div className="al-card" style={{ padding: '10px 12px' }}>
          <b style={{ letterSpacing: 0.6 }}>SKIPS</b>
          <table className="al-tbl" style={{ marginTop: 6 }}>
            <thead><tr><th>line</th><th className="r">said no</th><th className="r">no check</th><th className="r">own</th></tr></thead>
            <tbody>
              {(['v4', 'v5', 'v6', 'v7'] as const).map((k) => {
                const s = skipsOf(k)
                return <tr key={k}><td className="t">{ltag(k, false)}</td>
                  <td className="r">{s?.no ?? '—'}</td><td className="r">{s?.unread ?? '—'}</td><td className="r">{s?.[k] ?? '—'}</td></tr>
              })}
            </tbody>
          </table>
          <div style={{ marginTop: 5, fontSize: 10, color: pal.textMuted }}>read said no · could not check · own refusal<br />read ne mana · dekh nahi paaye · khud chhoda</div>
        </div>
      </div>
    </div>)
}

const signed0 = (x: number) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x)
