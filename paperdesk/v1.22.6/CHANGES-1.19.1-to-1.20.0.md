# PaperDesk 1.20.0 — four correctness fixes

Not a feature release. 1.19.1 plus four fixes, found by reviewing that build
against the recovered 1.17.0 test suites and against a CSV of the user's own
chart data. Full detail in `HANDOVER.txt` §19.

```
./run-tests.sh          # 206 assertions + order-endpoint audit
sh tests-1.17.0/run.sh  # the recovered 764 (see that folder's README)
```

---

## 1. BLOCKING — a replay was reading today's band ladder

`PD.B.studyFor()` checked the snapshot's **age** and nothing else. Two seconds
old is fresh; during a replay of another day it is also completely foreign.

Proven against unmodified 1.19.1 source:

```
REPLAY running, day 2026-08-04 | price 24390
before listener : {"ready":false,"reason":"chart-quiet", ...}
after  listener : {"ready":true,"source":"chart","vwap":26000,"sigma":40,
                   "z":-40.25,"zone":"buy-extreme"}
```

The flip is `main.js:224` firing while the replay sandbox is installed:
`PD.state.studySnap = changes.pd_study_snap.newValue`. Symptom: *"it was quiet
for a moment, then started working."* Either an absurd z that the pocket gate
refuses with a confident **wrong** reason, or — when today's price happens to
sit near the replayed day's — a plausible z on a foreign ladder, which makes the
**auto-pilot backtest return fiction**.

**Fix (a) — provenance, not just age.** The snapshot already carried `barDt`, so
the day it describes is knowable. `studyFor()` refuses when that day disagrees
with the day being asked about. This also closes a live case nobody had noticed:
*Chart se* import auto-frames the chart onto a **past** session and leaves it
there.

**Fix (b) — replay uses the accumulator, labelled.** The "no chart, no verdict"
rule was written for **live**, where a second sigma competes with the one on
screen. In a replay there is nothing to compete with — the chart is showing
today. Refusing outright silently kills the replay verdict, coil/blast and the
backtest. So a replay falls to the accumulator, which is honest there (built
from the replayed ticks, anchored at the replayed open) and labelled
**`own-replay`** everywhere. `settings.replaySigma = "refuse"` restores silence.

After the fix, same script:

```
source "own-replay"  vwap 24398  sigma 5.96  z -1.34  zone "neutral"
```

> Live still refuses. Do not collapse this into a general fallback — the
> distinction is that in a replay the chart cannot answer the question at all.

## 2. Band multipliers settled: `[1, 2, 3]`

1.19.x defaulted to `null` and guessed `[0.5,1.5,2.5,3.5]` for the FUT from
screenshots. The user exported her own chart from Kite's table view (NIFTY AUG
FUT, 14 Aug 2026, studies attached). The columns are literally **SDVWAP1±,
SDVWAP2±, SDVWAP3±**:

| bar | dev1 | dev2 | dev3 | ratio | symmetry err |
|---|---:|---:|---:|---|---:|
| 12:00 | 12.00 | 24.00 | 36.00 | 1 : 2.000 : 3.000 | 0.000% |
| 15:27 | 28.56 | 57.13 | 85.69 | 1 : 2.000 : 3.000 | 0.012% |

**Three** bands per side at 1σ/2σ/3σ. Her −2σ..−3σ setup and the 2.0–2.4σ pocket
sit on lines that are actually drawn. Per-symbol overrides stay; the ladder-fit
check still refuses (printing the true ratio) on any chart that disagrees — and
it would have caught the wrong guess, which is the design working.

Same CSV confirmed from the field: **U+200C zero-width chars in every study
header**, and the **VWAP is daily-anchored** (09:15 bar has VWAP = SD1+ = SD1−,
sigma 0).

## 3. A partial chart engine is usable again

`isEngine()` required `setPeriodicity` **and** `setRange`. Drawing uses neither
(`chart.panel`, `chart.context`, `pixelFromPrice`, `pixelFromDate`); nor does
`collect` or the study probe. So an engine missing either method lost the
overlay, the replay import **and the probe** — reported as `engineFound:false`,
indistinguishable from a frame with no chart (the same misdiagnosis 1.18.0 fixed
in the beacon).

`findEngine()` now runs two passes — prefer full, accept drawable — and tags the
beacon `(partial — no setRange/setPeriodicity)`. `frameChart()` checks the
capability itself and refuses with a true reason.

## 4. The in-trade thesis reads the underlying, in the right direction

Documented as unfixed in the 1.19.1 notes. Two bugs in one line:

```js
PD.B.touchVerdict(optionKey, p.qty > 0 ? "buy" : "sell")
```

**Wrong instrument** — read on the option, `dayType` measures whether the
*premium* rotates to its own VWAP, and the mirror factor (built to confirm from
the futures chart) fires CE-vs-PE and votes **against** a working call.
**Wrong direction** — `qty > 0` is not "bullish"; a long **put** is bearish, yet
long CE and long PE both resolved to `"buy"`.

Symptom: hold a CE that is working, premium pushes its own upper band, thesis
scores WEAKENING/BROKEN exactly when the trade is going right — from the one
feature whose job is to stop her panicking out.

Added `PD.H.thesisKey()` (option → its future) and `PD.H.thesisSide()`
(long CE / short PE = bullish; long PE / short CE = bearish; futures by qty
sign). R-multiples, MFE and the stop stay on the option. The thesis now carries
`on` so the card can name the instrument it read.

## 4b. BLOCKING — the orphaned tab: nothing saved, and nothing said so

Reported from her screen: **"jab fetch karo tab ye dikhata hai *could not store
the imported day*, aur fetch tap karo to *extension storage unavailable*."**

Neither message was the real problem. Reloading the extension (any new build,
any visit to `chrome://extensions`) cuts every already-open Kite tab loose from
it. The page keeps running the OLD content script: ws-tap talks over
`postMessage`, so **prices keep arriving and the panel looks completely alive** —
but `chrome.runtime.id` is gone and every single `chrome.storage` call throws
`Extension context invalidated`.

`PD.save()` swallowed that exception. So in that state paper trades appeared to
fill, positions appeared on screen, settings appeared to change — and **nothing
persisted at all**. The two import buttons were simply the first place the
failure was loud enough to see.

Now:

- `PD.alive()` / `PD.isDeadContext(e)` — one place that knows what this failure
  looks like, including the `receiving end does not exist` variant.
- `PD.save()` checks before writing and raises `dead-context` instead of
  swallowing. Raised **once**, so the banner does not stack.
- A red fixed banner across the top of Kite with a **Refresh karo** button —
  visible whichever panel tab is open.
- Both import paths (`storeCoarseDay`, `_chartRpc`) now name the real cause
  instead of blaming full storage.
- Self-check gets a **dead-context** check, ordered **before the price feed** —
  in this state every other check is describing a corpse.

The fix on her side is one keypress: **F5 on the Kite tab.**

## 4c. BLOCKING (1.20.2) — the expiry refusal was not running

Her self-check, on live data:

```
NFO: 35264 rows, 35264 me expiry, NIFTY=0/BANKNIFTY=0/SENSEX=0
     · sample name=""NIFTY"" expiry="2026-08-25"
```

The `name` column arrives **quoted**, and `parseCSV` used `line.split(",")`,
which keeps the quotes in the value. Every row said `"NIFTY"`; every comparison
asks for `NIFTY`. So `PD.dteForIndex()` returned null for all three indices —
and null means *unknown*, which correctly degrades the pocket gate to a warning.
**The expiry refusal — the strongest one in her backtest — was silently not
running.** The option chain matches names the same way, so it could not be built
from that dump either.

`PD.Inst.splitCsvLine()` now parses fields properly (quoted fields, `""`
escapes, CRLF). `PD.unq()` normalises query-side names so a chain saved before
the fix still matches. Locked by `regress` §35 against her exact row shape:
revert the parser and 14 assertions go red, including the literal symptom.

## 4d. 1.20.3 — the clock cell never said what it was counting down to

At 09:18 the strip read **`left · 09:18 · 3h 57m`**. The number was correct —
it is the runway to the **13:15 rotation cutoff** — but the label said only
"left", so it read as time left in the session, which at 09:18 is 6h 12m.

A number that needs a footnote is a wrong number. The cell now reads
**`IST · 09:18 · 13:15 tak 3h 57m`**, and past the cutoff
**`13:15 nikal gaya`**. The market close (15:30) is a different thing and is
not claimed anywhere.

Checked by rendering the real panel at pinned clocks (`tools/time-probe.js`,
new) and locked in the jsdom suite at 09:18 / 13:14 / 13:16 / 15:20.

## 5. Diagnostics

- **study-day** — the chart is parked on a different session than the one being
  asked about (warn when live, informational during a replay).
- **mirror** — the twin strike's chart is not open, so the mirror factor is
  silently absent from verdicts. Says so instead of just vanishing.
- The replay check now states which sigma source the replay is using.

## 6. Tests

`./run-tests.sh` — one command, everything, all green:

```
regress: 229 passed, 0 failed
ui:       45 passed, 0 failed
probe:    26 passed, 0 failed
1.17.0 suites: all green   (764 across 11 files)
SAFETY audit: clean
```

**1064 assertions.** New locks in `regress`: a fresh snapshot of another day is
refused; a replay reads `own-replay` and today's ladder never leaks in;
`replaySigma="refuse"` goes quiet with a named reason; her real CSV numbers read
back exactly through the shipped default ladder; long PUT + confirming futures =
**INTACT**; a partial engine still answers `collect` while `frame` refuses
honestly; every `pd-` class the UI emits has a rule in `panel.css`; no display
site double-shifts the clock; and (§34) **the orphaned tab is loud** — save
raises instead of swallowing, both import errors name the reload, the self-check
reports it ahead of the price feed.

Each of those was mutation-tested: the fix was reverted in a scratch copy and
the suite was confirmed to go red. A test that cannot fail proves nothing.

**The 1.17.0 suites now ship AND run** — `tests-1.17.0/`, 11 files, 764
assertions, wired into `run-tests.sh`. They were omitted from every zip before
this because the package step was `zip … manifest.json src popup`. All 11 are
green against 1.20.0; the four test-side changes that got them there are listed
in that folder's README. Two were real holes in the net:

- the fake `chrome` had **no `runtime.id`**, so every one of those suites was
  quietly running as an orphaned tab;
- `run.sh` printed `tail -1` of each suite, which is a blank line — a **crashed
  suite looked exactly like a passing one**.

## 7. Deliberately not done

**Coil & blast thresholds are untuned, by the user's decision** — gather live
auto paper trades first, backtest those, then design. For the record, the 14 Aug
CSV through current rules:

- not a coil day (54% of bars inside ±1.25σ against an 80% requirement — the
  detector was right to stay silent)
- but sigma expanded **+40% in one bar** at 13:45 and price ran 24430 → 24475
- PaperDesk takes none of it: rotation refuses (late, and 2.56σ > pocketMax),
  blast cannot fire without a prior coil
- whole day: **one** allowed trade (10:30 @ −2.19σ), simulated on the real bars
  at **+0.97R, ~₹831** on one futures lot

The open question — must a blast follow a coil, or is a sharp sigma expansion
past ±2σ enough on its own? — stays open on purpose. Tune it against recorded
days, not by argument.

Also still open: pivots ride along unconsumed (per-session constants, per the
CSV); `tradesToday()` counts distinct instruments rather than entries.
