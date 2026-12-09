/* ── ALGO model: the GET /api/algo shapes (algo-lab/shadow.py → panel, algo-lab/live_algo.py → live), the line /
   setup / exit vocab with its Hinglish chips, and the one join the tab needs: every trade, forward / seen / live, as
   one row type. Nothing is scored here — counts and sums only, never a rate. */

export type Cell = { line: string; idx: string; setup: string; n: number; w: number; R: number; R_wo_best: number; pts: number | null; rs_lot: number }
export type Kill = { id: string; what: string; n: number; need: number; hit: boolean }
/** [t "HH:MM" 3-min bar start, open, high, low, close, vwap, sd] — futures; sd can be 0 / null early. */
export type Bar = [string, number, number, number, number, number | null, number | null]
type Common = {
  idx: string; setup: string; dir: string | null; side: string; legs: string; entry_t: string; exit_t: string
  entry_fc: number | null; exit_fc: number | null; target: number | null; fut_pts: number | null; prem_pts: number | null
  rs_lot: number | null; R: number | null; exit: string
}
export type PTrade = Common & {
  line: string; kind: 'forward' | 'seen'; day: string; stop: number | null; stop_last: number | null
  strength: [number, number, number] | null; margin: number | null; card: string | null
}
export type Panel = {
  ok: boolean; why?: string; built_at?: string; sessions?: number; first?: string | null; last?: string | null; why_empty?: string | null
  forward?: Cell[]; kills?: Kill[]; research?: Cell[]; research_days?: string
  v4_skips?: Record<string, number>; v5_skips?: Record<string, number>; v6_skips?: Record<string, number>; v7_skips?: Record<string, number>
  trades?: PTrade[]; charts?: Record<string, Bar[]>
  latest?: { day: string; idx: string[]; no_trade: string[] } | null
}
export type LRow = Common & { entry: number; now: number; stop: number | null; stop0?: number | null; lots: number; fallback?: { planned: number | number[]; used: number | number[] } | null }
export type EvKind = 'ENTRY' | 'EXIT' | 'BADA' | 'REFUSED' | 'FAILED'
export type Ev = { t: string; kind: EvKind; idx: string; setup: string; side: string | null; text: string; num: number | null; why?: string; stop?: number | null; now?: { pts: number; quality: string | null } }
export type LLine = { open: LRow[]; closed: LRow[]; skipped: { idx: string; t: string; setup: string; why: string }[]; events?: Ev[] }
export type Live = {
  ok: boolean; why?: string; day?: string; written?: string; upto?: string | null; stale_why?: string | null
  idx?: Record<string, { asof: string | null; why: string | null }>; lines?: Record<string, LLine>; chart?: Record<string, Bar[]>
}
export type Doc = { panel: Panel; live: Live }

export type Kind = 'forward' | 'seen' | 'live'
/** One trade, whichever record it came from. stop = the initial stop, stop_last = where it ended (live: the current one). */
export type Trade = Common & {
  key: string; line: string; kind: Kind; day: string; stop: number | null; stop_last: number | null
  strength: [number, number, number] | null; margin: number | null; card: string | null; open: boolean; lots: number | null
}

export const IDXS = ['NIFTY', 'SENSEX'] as const
export const LINES = ['demo_sell', 'demo_buy', 'v2', 'v3', 'v4', 'v5', 'v6', 'v7']
/* Line colours are identity only. They keep clear of green / red (direction), brass (structure: the σ bands) and the
   caution amber (staleness), so a marker's hue never reads as a call; the two-letter code on every tag carries it too. */
export const LINE: Record<string, { name: string; chip: string; code: string; col: string }> = {
  demo_sell: { name: 'DEMO · SELL', chip: 'bech', code: 'DS', col: '#64748B' },
  demo_buy: { name: 'DEMO · BUY', chip: 'kharid', code: 'DB', col: '#334155' },
  v2: { name: 'V2 · ENGINE', chip: 'khud chunta', code: 'V2', col: '#2563EB' },
  v3: { name: 'V3 · MIX', chip: 'A kharid, B bech', code: 'V3', col: '#7C3AED' },
  v4: { name: 'V4 · ZONE CARD', chip: 'zone card', code: 'V4', col: '#C026D3' },
  v5: { name: 'V5 · LEG VWAP', chip: 'leg ka VWAP', code: 'V5', col: '#0E7490' },
  v6: { name: 'V6 · SIGMA', chip: 'VWAP bands', code: 'V6', col: '#0F172A' },
  v7: { name: 'V7 · ONE', chip: 'zone fade + pullback', code: 'V7', col: '#9A3412' },
}
export const lineOf = (l: string) => LINE[l] ?? { name: l, chip: '', code: l.slice(0, 2).toUpperCase(), col: '#636C7A' }

const SETUP: Record<string, string> = {
  A: 'pehla ghanta', B: 'dopahar leg', C: 'zone fade', R: 'rotation fly', ZW: 'zone ke saath', ZF: 'zone fade', ZR: 'zone range',
  HM: 'leg VWAP pullback', 'FD▲': 'neeche band se kharid', 'FD▼': 'upar band se bech', PB: 'band pullback ride', GG: 'coil blast', all: 'sab',
}
/** "+" = the confluence card agreed (margin ≥ 2). */
export const setupChip = (s: string) => {
  const plus = s.endsWith('+'), base = plus ? s.slice(0, -1) : s
  return (SETUP[base] ?? '') + (plus ? ' · card haan' : '')
}

export const exitChip = (e: string) =>
  e.startsWith('STOP') ? 'line toot gayi' : e.startsWith('TIME (fly)') ? 'waqt khatam' : e.startsWith('TIME') ? 'teen baje'
  : e.startsWith('PALAT') ? 'palat gaya' : e.startsWith('ZONE') ? 'deewar chhui' : e.startsWith('TREND') ? 'trend aaya'
  : e.startsWith('TARGET') ? 'nishana laga' : e.startsWith('TRAIL') ? 'peechha line' : e.startsWith('LOCK') ? 'munafa taala'
  : e.startsWith('VWAP lost') ? 'VWAP toota' : e.startsWith('state left') ? 'trend gaya' : e.startsWith('REGIME') ? 'mausam palta'
  : e.startsWith('RIDE') ? 'sawari khatam' : e.startsWith('RISK') ? 'risk ki had' : e.startsWith('0 DTE') ? 'expiry unwind'
  : e.startsWith('END OF RECORD') ? 'abhi khula' : ''

export const KIND: Record<Kind, { tag: string; chip: string }> = {
  forward: { tag: 'FORWARD', chip: 'aage ka din' },
  seen: { tag: 'SEEN · not proof', chip: 'dekha hua din' },
  live: { tag: 'LIVE · unscored', chip: 'aaj ka' },
}

export const mins = (t: string) => { const [h, m] = t.split(':').map(Number); return h * 60 + m }
export const hhmm = (m: number) => `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(Math.round(m % 60)).padStart(2, '0')}`
export const signed = (x: number, d: number) => (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x).toLocaleString('en-IN', { minimumFractionDigits: d, maximumFractionDigits: d })
/** a missing value is a dash, never a zero */
export const sg = (x: number | null | undefined, d: number) => (x == null ? '—' : signed(x, d))
/** a futures price, tagged "f" */
export const fp = (x: number | null | undefined) => (x == null ? '—' : x.toLocaleString('en-IN', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + 'f')
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
export const dayLabel = (d: string) => { const x = new Date(d + 'T00:00:00Z'); return { dm: `${String(x.getUTCDate()).padStart(2, '0')} ${MON[x.getUTCMonth()]}`, wd: WD[x.getUTCDay()] } }
/** IST wall clock: read it with the getUTC* methods. */
export const istNow = () => new Date(Date.now() + 330 * 60000)
export const hms = (s: string) => { const [h, m, x] = s.split(':').map(Number); return h * 3600 + m * 60 + (x || 0) }

/** The one join. Panel rows own every day the evening scorer has scored (≤ panel.last); live rows fill only the day it
    has not scored yet, so a day is never counted twice. */
export function toTrades({ panel, live }: Doc): Trade[] {
  const out: Trade[] = []
  const key = (t: Omit<Trade, 'key'>) => [t.kind, t.line, t.idx, t.day, t.setup, t.entry_t, t.legs].join('|')
  for (const t of panel.ok ? panel.trades ?? [] : []) {
    const r = { ...t, open: false, lots: null }
    out.push({ ...r, key: key(r) })
  }
  const scored = panel.ok && !!panel.last && !!live.day && live.day <= panel.last
  if (live.ok && live.day && !scored) {
    for (const [line, L] of Object.entries(live.lines ?? {})) {
      for (const [rows, open] of [[L.open, true], [L.closed, false]] as const) for (const r of rows) {
        const t: Omit<Trade, 'key'> = {
          idx: r.idx, setup: r.setup, dir: r.dir ?? null, side: r.side, legs: r.legs, entry_t: r.entry_t, exit_t: r.exit_t,
          entry_fc: r.entry_fc ?? null, exit_fc: r.exit_fc ?? null, target: r.target ?? null, fut_pts: r.fut_pts ?? null,
          prem_pts: r.prem_pts, rs_lot: r.rs_lot ?? null, R: r.R, exit: r.exit,
          line, kind: 'live', day: live.day, stop: r.stop0 ?? r.stop, stop_last: r.stop, strength: null, margin: null, card: null, open, lots: r.lots,
        }
        out.push({ ...t, key: key(t) })
      }
    }
  }
  return out
}

/** n · W / L · ₹/lot sum · ₹/lot without the best trade. W = premium-positive (the panel's own w). */
export function tally(ts: Trade[]) {
  const rs = ts.map((t) => t.rs_lot).filter((x): x is number => x != null)
  const sum = rs.reduce((a, b) => a + b, 0)
  return { n: ts.length, w: ts.filter((t) => (t.prem_pts ?? 0) > 0).length, rs: rs.length ? sum : null, wo: rs.length ? sum - Math.max(...rs) : null }
}

/** v6 strength: [entry, max, exit] out of 5 → "4/5 → 2/5" */
export const strengthText = (s: [number, number, number] | null) => (s ? `${s[0]}/5 → ${s[2]}/5` : '')

export const tradeTitle = (t: Trade) =>
  `${lineOf(t.line).name} · ${t.idx} ${t.day} · ${t.setup} ${setupChip(t.setup)}\n${t.side} ${t.legs} · ${t.entry_t} → ${t.open ? 'open' : t.exit_t}`
  + `\n${fp(t.entry_fc)} → ${fp(t.exit_fc)} · fut ${sg(t.fut_pts, 1)} · ₹ ${sg(t.rs_lot, 0)}/lot · R ${sg(t.R, 2)}\n${t.exit}`
