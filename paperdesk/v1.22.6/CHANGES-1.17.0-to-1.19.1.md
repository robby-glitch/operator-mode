# PaperDesk — change review, 1.17.0 → 1.19.1

**For:** whoever built 1.17.0, or any engineer auditing this work.
**From:** the session that produced 1.18.0 through 1.19.1.
**Scope:** everything changed, why, what was found, and — importantly — which
decisions are judgement calls you should push back on.

This document is written to be *challenged*, not accepted. Section 10 lists the
changes I am least confident about and exactly how to attack them. Section 11
lists what I deliberately did not do.

---

## 1. How to review this quickly

```
unzip paperdesk-extension-1.19.1.zip -d pd && cd pd
npm install            # jsdom, dev-only; the extension has no dependencies
./run-tests.sh         # 173 assertions + the order-endpoint safety audit
```

Everything must be green. Then read, in this order:

1. `HANDOVER.txt` §18 — the same story as this doc, written for the codebase.
2. `src/bands.js` — `pocketGate()` and `read()`. The two biggest behavioural changes.
3. `src/diag.js` — new file, self-diagnosis.
4. Section 10 below — the contestable calls.

**Safety invariants (HANDOVER §14) were not touched.** No order endpoint is
referenced anywhere; `run-tests.sh` runs that audit as its last step and it is
green. The ws-tap still sends only subscribe/mode frames. Nothing leaves the
browser. `PD.readonly` still guards every writer.

---

## 2. Version trail

| Version | Theme |
|---|---|
| 1.17.0 | starting point (what I was given) |
| 1.18.0 | pocket gate, UI hierarchy, self-diagnosis |
| 1.18.1 | read-only chart study probe |
| 1.18.2 | hardening from the user's Chart Collector research doc |
| 1.19.0 | **sigma now comes from her chart; PaperDesk stopped computing its own** |
| 1.19.1 | the reading verifies itself (symmetry + ladder-fit checks) |

---

## 3. File-level diff

| File | 1.17.0 | 1.19.1 | Δ |
|---|---:|---:|---:|
| `src/ui.js` | 2070 | 2671 | +601 |
| `src/chart-draw.js` | 875 | 1353 | +478 |
| `src/diag.js` | — | 451 | **new** |
| `src/bands.js` | 480 | 840 | +360 |
| `src/panel.css` | 328 | 532 | +204 |
| `src/core.js` | 249 | 424 | +175 |
| `popup/popup.js` | 319 | 410 | +91 |
| `src/chart-bridge.js` | 236 | 315 | +79 |
| `src/stats.js` | 326 | 380 | +54 |
| `src/auto.js` | 385 | 429 | +44 |
| `src/main.js` | 222 | 254 | +32 |
| `manifest.json`, `popup.html`, `panel-css.js` | | | +4 |
| unchanged | `engine`, `quotes`, `chain`, `flow`, `hold`, `replay`, `strategy`, `charges`, `ws-tap`, `background` | | 0 |

Plus new dev tooling: `tests/_harness.js`, `tests/regress.js`, `tests/ui.js`,
`tests/probe.js`, `tests/_fmt.js`, `tools/build-css.js`, `run-tests.sh`,
`package.json`.

**No public function was removed.** Verified mechanically:

```
comm -23 <functions in 1.17.0> <functions in 1.19.1>   →  empty
```

Added: `PD.B.pocketGate`, `PD.B.depthOf`, `PD.B.studyFor`, `PD.B.multipliersFor`,
`PD.B.sigmaFromStudy`, `PD.B.snapshotBand`, `PD.A.countRefusal`, `PD.S.openJournal`,
`PD.DIAG.{run,text,worst,counts,ago,fmtAgo,refreshAsync}`, plus core helpers
`PD.istNow/istMinutes/istDay/minutesOf/dteFor/dteForIndex/schedulePaint/flushPaint`.

Two functions were **rewritten in place** with changed behaviour:
`PD.B.read()` (§6) and `PD.H.thesis()`'s call sites (§10.4, *not yet fixed*).

---

## 4. Bugs found in 1.17.0

These are findings, not opinions. Each is reproducible.

### 4.1 The auto-pilot contradicted the user's own backtest — CRITICAL

`bands.js:71` classified the zone as:

```js
const zone = r.z <= -2 ? "buy" : r.z >= 2 ? "sell" : "neutral";
```

**No upper bound.** A 3.8σ stretch fired the same `zone-alert` as a 2.1σ one.
Line 283 already computed `buy-extreme`/`sell-extreme` at 3σ — the alert never
used it. The auto-pilot's only clock was 14:45, and the string "DTE" appeared
nowhere in the codebase.

The user's five-year placebo-corrected backtest found the edge lives in the
refusals: expiry-day fades, post-13:15 fades, and fades deeper than ~3σ all
showed negative excess return. The surviving rule is 2.0–2.4σ, before 13:15,
DTE ≥ 2.

So the engine was running the **unfiltered** version of a strategy she had
already shown does not work. It would fade a 3.8σ stretch on expiry day at
14:40 — three validated refusals in one trade.

### 4.2 `popup.js` CONTENT_FILES was missing `src/auto.js`

"Start panel on this tab" re-injected every content script **except the
auto-pilot**. `PD.A` came back undefined, and `renderAuto()` opens with
`if (!el || !PD.A) return;` — so the Auto tab rendered silently blank, no error
anywhere. Every repair injection had been quietly half-breaking the app.

A test now asserts this list against `manifest.json` so it cannot drift again.

### 4.3 `__pdChartTest.status()` reported a stale `foundVia`

```js
status: () => ({
  ...beacon,                              // read FIRST
  engineFound: !!(engine || findEngine()), // findEngine() sets beacon.foundVia — too late
})
```

On a cold frame this reported `engineFound: true` with an empty `foundVia` —
"it works but I can't tell you how", which is the one question that diagnostic
exists to answer. Engine is now resolved before the spread.

### 4.4 Unthrottled repaint destroyed live DOM

`PD.on("quotes", U.onQuotes)` had no coalescing, so every tick batch ran a full
`innerHTML` rebuild of the active tab. On the Chain tab the expiry `<select>`
was torn out and rebuilt up to once a second — **opening the dropdown closed
it.** Same for a half-made text selection.

### 4.5 `settings.theme` was dead; the chart overlay was light-only

`theme: "dark"` existed in `DEFAULT_SETTINGS` since 1.0 and was never read by
anything. Meanwhile `chart-draw.js` hardcoded a light palette:
`rgb(246,247,249)` veil, `rgba(255,255,255,0.92)` label plates, dark text. The
panel was dark-only and the overlay light-only, and neither knew.

### 4.6 Measured UI defects

- **Tab bar wrapped.** 9 tabs × `flex:1` at 420px = 44.9px each, 36.9px of
  content box. "Positions 2" needs 52.6px. Every count badge wrapped to a
  second line; the bar rendered 41px tall with inconsistent vertical alignment.
- **Contrast failures.** `--fg3 #6b7a8d` = **4.06:1** on `--bg`, **3.69:1** on
  `--bg2`, against a 4.5 minimum — and it carried `.pd-sub`, `.dim` and every
  9px label. White on `--buy #4184f3` = **3.61:1**, on `--sell #ff5b5b` =
  **3.04:1**, making the BUY/SELL captions the least readable text in the panel.
- **Uppercase leak.** `.pd-sec > h4 { text-transform: uppercase }` inherits into
  nested spans, so the Market Reads subtitle rendered as two lines of shouting.
- **Overloaded colour.** Green simultaneously meant price-up, signal-favourable,
  and OI-increased. One row could show a green LTP beside a red "SELL zone"
  beside a green "OI +2.1%".
- **Hover-only actions.** `.pd-actions { display: none }` until hover — invisible
  until already committed to the mouse move, and it shifted row layout.

### 4.7 `window.prompt()` for journal editing

Two chained native dialogs in an otherwise carefully-styled shadow-DOM panel.
They block the page (ticks queue behind them), can't be Hinglish or styled, can
be suppressed by Chrome's "prevent additional dialogs", and **cancelling the
second one silently discarded the first answer.**

---

## 5. The pocket gate (1.18.0)

`PD.B.pocketGate(key, zone, z, {setup, idx})` — one function, called by the
auto-pilot, the order pad, the state bar and the chart, so a refusal cannot mean
two different things in two places.

Refusals: `depth-shallow`, `depth-stretched`, `depth-extreme`, `late`, `dte`.

```
10:30 @2.2σ → ok            10:30 @2.7σ → REFUSED depth-stretched
10:30 @3.6σ → REFUSED       14:00 @2.2σ → REFUSED late
14:00 blast → ok (rides, doesn't fade — exempt by design)
```

Thresholds live in `settings` (`pocketMin` 2.0, `pocketMax` 2.4,
`pocketCutoff` "13:15", `pocketMinDte` 2, `blastCutoff` "14:45"), **not as
constants** — they are the user's to move.

**Honesty rule preserved:** when DTE cannot be resolved, the gate returns
`dte: null` and emits a *warning*, never a silent pass.

Zone alerts still fire for every touch — seeing a 3.5σ stretch is information —
but now carry `depth` and the gate verdict. New `depth-alert` event fires when a
touch deepens past 3σ. Refusals are counted per index in
`PD.A.s[idx].refusalBy` and shown as a ledger in the Auto tab.

Coil & Blast is deliberately exempt from the fade cutoff: it rides an expanding
move rather than fading a band, and only the fade was shown to lose.

---

## 6. Sigma now comes from the chart (1.19.0) — the biggest change

**This one changes behaviour more than anything else here. Read it carefully.**

`bands.js` accumulated volume-weighted deviation from ATP starting at **page
load**. Opening the tab at 11:00 produced a sigma describing only 11:00 onward
— typically much tighter than the study she was actually looking at, which
anchors at 09:15. Two numbers both called "sigma": the panel showed one, the
chart drew the other, and nothing displayed the disagreement.

The user's instruction was unambiguous: *"everything from the chart frame, no
own accumulator."*

**Pipeline:**

```
chart-draw.publishStudySnap()      MAIN world, chart frame, throttled 3s, WALL clock
  → postMessage
    → chart-bridge  →  storage["pd_study_snap"]  KEYED BY SYMBOL
      → main.js mirrors into PD.state.studySnap
        → PD.B.read()
```

Keyed by symbol because the multichart has three frames posting three
instruments; a wholesale overwrite would erase two. Never persisted to
`pd_state_v1` — it is live data, and a stale ladder surviving a reload would
look current.

**The refusal rule (the user's explicit decision):** if the chart cannot supply
sigma, there is **no verdict**. Not a fallback. `PD.B.read()` returns
`ready: false` with a reason, and z / pocket / state bar / auto-pilot all go
quiet together. A test asserts a stale snapshot *withdraws* an existing verdict
rather than leaving the last one on screen.

> **Do not "improve" this by adding a fallback.** A silent switch between two
> different sigmas is the exact confusion this removed.

`settings.sigmaSource = "own"` still reaches the legacy accumulator for
comparison runs. It is labelled in the UI and flagged by `PD.DIAG`. It is never
the silent default.

### 6.1 Why band multipliers must be user-confirmed

A ladder of prices **cannot** tell you whether the innermost line is 0.5σ or 1σ,
and that factor of two puts the pocket in the wrong place. So
`settings.bandMultipliers` / `bandMultipliersBySymbol` must be confirmed, and
until they are, `read()` refuses with `reason: "multipliers"`.

Measured off her screenshots, the FUT ladder looks like 0.5/1.5/2.5/3.5 and the
option charts like 1/2/3/4 — hence per-symbol overrides.

### 6.2 The reading verifies itself (1.19.1)

The user asked the sharp question: *if I set it up and it gives a number, how
does either of us know it's right rather than plausible?* Neither party can see
the other's screen and "the z looks about right" is a weak check. Two machine
checks replace it:

- **Symmetry.** A VWAP band study is symmetric: for every band at +d there is
  one at −d. A wrong midline shifts uppers by −e and lowers by +e and the
  pairing breaks. >5% mismatch = refuse, and report how many points off the
  midline appears to be. Tested by deliberately corrupting the midline by 25
  points and asserting it is caught.
- **Ladder fit.** `|dev_i| / multiplier_i` must be identical for every i. >12%
  spread = refuse, **and state the ladder's actual ratio** (e.g. "1.0 : 3.0 :
  5.0 : 7.0") so the correct multipliers can be read off the error message.

On success the Funds tab shows every band's implied sigma side by side. That
agreement is the verification.

---

## 7. UI changes

| Change | Before | After |
|---|---|---|
| Tab bar height | 41px, badges wrapped | 32px, uniform 31px, `nowrap` + scroll |
| `--fg3` contrast | 4.06 / 3.69 | 5.69 / 5.17 / 4.56 (`#8593a5`) |
| Button caption contrast | 3.61 / 3.04 | 5.32 / 5.33 (`#3068c9`, `#c9302c`) |
| Colour semantics | green = 3 meanings | green/red = P&L only; `--sig-go/wait/no` for signal |
| Hero element | equity (P&L) | state bar (verdict, depth, DTE, runway, trade count) |
| Money | always visible | hidden by default, tap to reveal (`pd_show_money`) |
| Repaint | every tick batch | one per animation frame (`PD.schedulePaint`) |
| Journal edit | 2× `window.prompt` | in-panel editor, both fields saved in one action |
| Row actions | hover-only | always visible at 55% opacity |
| Chart overlay theme | hardcoded light | samples container luminance, falls back to light |

**Rationale for the hero change:** her stated goals are "trade my plan without
fear" and "hold winners calmly". The 1.17.0 header made the fear number the
largest element in the panel while the questions that drive a decision — what
σ, how deep, what DTE, how late, how many trades already — were either in 9px
grey or absent.

New: pocket shading on the chart (validated zone as a band, 3σ+ hatched as
refused, greyed with the reason when the gate refuses), fed by
`state.bandSnap` → `chart-bridge.bandSnapFrom` (drops anything >90s old).

A 15s heartbeat repaints the state bar, because two of the three refusals are
time-based — without it a green POCKET would still be on screen at 14:30 on a
quiet instrument.

---

## 8. Diagnostics — extended, not replaced

The popup dump found every serious field bug in this project's history. It is
untouched. `src/diag.js` sits on top as **14 named checks** that each say what
is wrong, why it matters, and what to do.

New signals nothing could catch before:

- **"Auto-pilot enabled but its futures aren't streaming"** — the silent-dead
  case. Signals come from the FUT, so without it the auto-pilot never fires and
  looks fine.
- **"BFO not loaded — SENSEX will not work"**
- **"DTE unknown — expiry refusal is not running"**
- **"No sigma — the chart isn't supplying it"** / **"Band multipliers not confirmed"**
- **Version drift** between `manifest.json` and `PD.VERSION`

A footer health chip announces problems rather than waiting to be asked.
`chart-bridge` writes `pd_chart_beacon` so the **panel** (not just the popup)
can tell the overlay has gone quiet. `PD.DIAG.text()` produces the
paste-into-chat report, problems sorted first. A check that throws reports
itself as a failed check rather than blanking the pane.

**New read-only study probe** (`chart-draw.probeStudies`, RPC kind `"studies"`,
buttons in both panel and popup). Reports applied studies, their inputs, their
`outputMap`, and every numeric field on the newest valued bar. Reads only —
never adds, changes or removes a study.

---

## 9. Hardening from the user's Chart Collector doc (1.18.2)

She supplied her own research on driving this same ChartIQ build from
Playwright. Three things came straight from it:

- **Zero-width characters.** Kite injects invisible Unicode into study column
  names. Chart Collector strips them for CSV headers; **we cannot**, because we
  use these strings as live lookup keys — strip them and every read silently
  returns `undefined`. The probe reports the raw key, the cleaned label, and an
  escaped form, with a `zeroWidthSeen` flag. There is a test asserting a lookup
  with the raw key works and the cleaned key fails.
- **Engine discovery** now duck-types (`setPeriodicity` + `setRange` + `chart`)
  and checks `cq-context` / `cq-lookup` / `cq-toggle` before the generic
  container scan, then brute-scans. Tested against a mock with no `stxx`, no
  `stx`, no `CIQ`.
- **After-hours bars.** Kite serves today's intraday bars as timestamps+volume
  only, long after close. The probe scans back up to 400 bars for one carrying
  values and says so when the sampled bar has no OHLC.

---

## 10. Judgement calls — attack these first

These are where I could be wrong. I want them challenged.

**10.1 The pocket gate defaults are much stricter than 1.17.0.**
The auto-pilot will now refuse most of what it used to take. I believe that is
correct — it is the user's own validated rule — but I have not seen it run on a
live day. If the refusal ledger shows it skipping trades that clearly worked,
the thresholds are settings and should move.

**10.2 The refusal rule may be too strict in practice.**
"No chart, no verdict" was the user's explicit choice and I think it's right.
But it means: close the chart tab, and the whole analytical half of the app goes
silent. If that turns out to be intolerable in daily use, the fix is a *loud*
fallback, not a silent one.

**10.3 The midline heuristic is a guess.**
`extractBands()` identifies the VWAP midline as "a VWAP-ish field with no
upper/lower/sd qualifier". That is a guess about her study's output naming and
it is the one part I could not test against reality. The symmetry check (§6.2)
catches a wrong midline, but it cannot prove I latched onto her *VWAP* study
rather than some other symmetric band study on the same chart. **The probe
output is still outstanding and would settle this.**

**10.4 `PD.H.thesis()` is still keyed by the OPTION — NOT YET FIXED.**
`hold.js:107` and `ui.js:1876` both pass the option key:

```js
const key = `${p.exchange}:${p.tradingsymbol}`;   // the OPTION
const th  = PD.H.thesis(key, p);
```

So the in-trade thesis (OI, CVD, mirror, day type) is computed on the **option
premium's own bands**, not on NIFTY. She forms the thesis on the futures chart.
Worse, direction comes from `p.qty > 0 ? "buy" : "sell"`, so **long CE and long
PE both resolve to "buy"** — a long put is a bearish position and should read
the sell side of the futures.

Predicted symptom: long a CE that is working → premium pushes its upper band →
option chart reads "sell zone stretched" → thesis engine, asked for a "buy"
verdict, scores WEAKENING or BROKEN exactly when the trade is going right.

Agreed fix (designed, not built): thesis instrument = the underlying future
resolved from the option; direction from option type and side, not qty sign;
R-multiples and MFE stay on the option. **This is the top item in the queue.**

**10.5 `tradesToday()` counts distinct instruments, not entries.**
A rough proxy. Re-entering the same strike twice counts once. Good enough for a
budget indicator, wrong as a trade count.

**10.6 I rebuilt the test suite rather than restoring yours.**
The shipped zip had no `tests/` directory, so the 764 assertions across 11
suites described in HANDOVER §12 were unavailable to me. I wrote a new harness
matching the description (vm sandbox, real src files, no mocking of our own
code) and 173 assertions. **If the original suites still exist, run them** —
they encode field bugs I have no knowledge of, and any regression I caused
would most likely show up there.

---

## 11. What I deliberately did NOT do

- **Did not touch** `engine.js`, `quotes.js`, `chain.js`, `flow.js`, `hold.js`,
  `replay.js`, `strategy.js`, `charges.js`, `ws-tap.js`, `background.js`.
- **Did not remove** any function, tab, setting, or feature.
- **Did not build** the consolidated multichart role headers (designed, agreed,
  waiting on the probe).
- **Did not wire** pivot levels to anything. They ride along in the study
  snapshot but nothing consumes them yet.
- **Did not fix** §10.4, the thesis instrument bug — it was found late and
  deserves its own change.
- **Did not touch** the replay virtual-clock machinery beyond adding
  `PD.istNow`/`istMinutes`/`istDay` built from `Date.now()` (a test asserts no
  bare `new Date()` in the clock helpers).
- **Did not add** any network call, telemetry, or dependency to the extension.

---

## 12. Testing

```
tests/_harness.js   vm sandbox + assertion runner (replaces the missing tests/)
tests/regress.js    110 assertions
tests/ui.js          37 assertions in jsdom against the REAL mounted panel
tests/probe.js       26 assertions against a mock of her actual band ladder
tools/build-css.js   regenerates panel-css.js from panel.css via JSON.stringify
run-tests.sh         all of the above + the order-endpoint safety audit
```

**173 assertions.** Verified by extracting the shipped zip to a clean directory
and running the suite there, not against the working copy.

Notable locks: a wrong midline is caught; a stale snapshot withdraws the
verdict; the popup file list matches the manifest; `panel-css.js` matches
`panel.css`; no `window.prompt` anywhere; raw-key lookup works and cleaned-key
lookup fails; 20 tick batches coalesce to one paint.

### Release checklist changes

- Version now lives in **two** places (`src/core.js` `PD.VERSION`,
  `manifest.json`), not three. A test fails if they drift.
- Changed `panel.css`? Run `node tools/build-css.js`. Never hand-edit
  `panel-css.js` (HANDOVER §5 escaping trap). A test fails if they diverge.
- New src file? `manifest.json` **and** `popup.js` CONTENT_FILES — a test now
  asserts these match.

---

## 13. Open questions for the reviewer

1. Do the original 1.17.0 test suites still exist? If so, run them against this
   build — that is the strongest regression check available and I could not run it.
2. Is the midline heuristic (§10.3) acceptable, or should it be pinned to exact
   field names from the probe before this goes into daily use?
3. Is `PD.H.thesis()` keyed by the option (§10.4) a bug you already knew about,
   or is there a reason it reads the option chart that I've missed?
4. Was `settings.theme` intended to be wired to something that never landed, or
   was it vestigial?
5. Does the "no chart, no verdict" rule (§10.2) conflict with any workflow you
   know about that I don't?
