# 1.22.0 -> 1.22.4 — the tape learns to speak in numbers (2026-08-25)

One day, four bumps. Every bump is real (core.js's rule: never two builds
under one version). **Version lives in TWO places: `manifest.json` AND
`src/core.js` PD.VERSION** — bumping one without the other trips the
stale-files self-check on load (1.22.1→1.22.2 shipped that lesson).

## 1.22.1 — VPIN, natively

- `src/flow.js`: VPIN (order-flow toxicity) computed from the same ws-tap
  tick stream CVD uses — bid/ask aggressor classification (better than tick
  rule), 60,000-unit volume buckets (ADV/50, ADV = median of last 30 NIFTY
  FUT sessions, measured 2026-08-25 in the TapeMap repo), |buy−sell|/V,
  rolling 50, percentile-of-session. **NIFTY FUT only** (`PD.F.vpinOn`) — a
  per-strike option tape is too thin for fixed-volume buckets. Session
  rollover resets it with the rest of flow state.
- `src/chart-draw.js` (DRAW_V 8): a VPIN line above the CVD ribbon label —
  percentile + Hinglish state (quiet / elevated / BURST), red ≥ 90%, honest
  warm-up text below MIN_HIST (10 buckets).
- tests: regress block 28b (one-sided bucket reads 1.0, warm-up withholds the
  percentile, options excluded, snapshot ships it only for the FUT).

## 1.22.2 — the tape cell and the server chips

- `src/background.js` pd:tape: also fetches `/surface?idx=` and `/drag?idx=`
  (both optional — an older server costs exactly those chips, never the tape).
- `src/tape.js`: `reduceIv` / `reduceTax` compress them into `tape.iv`
  (ATM-vol day change) and `tape.tax` (buyer's-tax now + worst); publish also
  stamps `PD.T.last` for the panel.
- `src/ui.js`: TAPE cell in the minimized bar — VPIN (local), IV day-change,
  tax now. Every part renders "—" when absent, never a confident zero.
- `src/chart-draw.js` (DRAW_V 9): the VPIN line gains ` · IV +x pts · tax y%`.

## 1.22.3 — trending OI in the tape cell

- `src/ui.js`: `OI ±N%` appended — the SAME number the OI HUD shows
  (`PD.C.trendOi().strength`, (ΔPut−ΔCall)/total, freshness-gated), not a
  second derivation.

## 1.22.4 — MARKET READS precision pass

- Every live read now ends with a context suffix
  `[VPIN x% · IV +y · tax z% · OI ±w%]` (`U.tapeCtx()` inside `U.pushRead`) —
  a read is never a bare claim. REPLAY reads deliberately get NO live
  context: today's tape must not leak into a replayed day's story.
- Pre-open/post-close gate in `pushRead` (09:15–15:30 IST): the 06:40
  "OI −30% in 10m" read was the overnight baseline reset talking. Replay is
  not gated (its clock is virtual).
- New read kind `vpin` (`src/flow.js` → `recordEvent`): fires on the
  **crossing** into the 90th percentile only, 10-min throttle, carrying the
  ~5-min CVD lean — so the sentence has both halves (fuel + side) or the
  honest "direction clear nahi, naya position mat lo". Chart markers do NOT
  draw it (only print/div have marks); the toast + reads feed + the red VPIN
  line are its three surfaces.
- tests/ui.js pins the clock via `Date.now` before the reads section (the
  same lever the runway tests' `setTime` uses). **Never stub
  `PD.istMinutes` directly** — the runway tests move Date.now later and a
  direct stub freezes them.

## 1.22.5 — big-print reads OFF

- `src/flow.js`: `PRINT_ALERTS: false` gates the big-print alert. The 8×-EWMA
  bar fired on ~650–910 qty NIFTY FUT prints (~12 lots, noise at 2.9M ADV) —
  first live day, 2026-08-25. Reads, toasts AND chart dots stop (all three
  consume the same `recordEvent`). EWMA keeps learning; re-enable only with an
  absolute qty floor per instrument class.

## Suites at 1.22.4

regress 302 · ui 54 · probe 44 — all green. The 1.17.0 auto.js failure
predates all of this (verified against pristine flow.js) and is tracked
separately. The Downloads tree has no node_modules: run ui.js with
`NODE_PATH=<operator mode>/paperdesk/v1.21.1/node_modules`.

## 1.22.6 — the fade gate on the Kite chart (2026-09-23)

TapeMap stamps every zone arm and entry with research-findings §1d's fade gate
(the defending near-ATM front still building, and no engine NO FADE). Until now
the chart drew every tap as a trade. Now:

- `background.js` also fetches `/api/signals?rule=all&kind=all&day=today&idx=` (optional;
  an older server ignores `day` and simply sends more rows).
- `tape.js` `PD.T.gateMap` joins each ZONE row's `gate` onto the zone machine's own
  arm/entry mark by kind|side|bar (`reduce` takes an 8th argument). 5c rows never join.
- `chart-draw.js`: an arm the gate refused is a grey caret labelled "no fade"; a refused
  entry is a hollow grey triangle; the ARMED line says "NO FADE: <reason>" (or "gate ?").
  A mark with no stamped row draws exactly as before.
- Nothing is hidden and nothing is ever an order. tests/tape.js phase5 pins the join.
- Version bumped in BOTH manifest.json and src/core.js PD.VERSION.

Pre-existing, unchanged by this version: regress.js 7 FAILED and the 1.17.0 flow/chain/ui
suites crash — identical on the 1.22.5 folder.
