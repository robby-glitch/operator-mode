# 1.21.1 -> 1.22.0 — the TapeMap tape layer

The port that had been "decision pending" since 2026-08-15. The hybrid built
in `paperdeskextension (2)` carried the tape but not this line's work
(auto-pilot, hold assist, replay, diag, studySnap); this line carried the work
but could not talk to the server. The tape moved HERE, which was always the
right direction — (2) is a 1.8.1 base and would have cost everything since.

## What is new

`src/tape.js` (new, from the hybrid, unchanged except the day fix below) polls
the operator's own TapeMap server every 15s through the service worker,
reduces ~200KB of `/api/data` + `/api/health` + `/api/chain` into a ~4KB tape,
and publishes it under its OWN storage key (`pd_tape_v1`) — never inside the
account key, which is rewritten on every fill and must stay small. Only the
leader tab polls, on the same Web Locks election the engine already uses.

On the chart (`src/chart-draw.js`, +386 lines):

- the ZONE (§1b) from the server's own state machine — arm carets and entry
  triangles in the gutter (time-anchored), the ARMED reference line with its
  countdown and the zone stop (price-anchored, FUT chart only, because the
  tape runs on the monthly future and spot sits ~80 points away)
- the WHY ribbon — squeeze / OI quadrant / GEX+pin chips, max three
- ABSORPTION brackets and OI-PEAK-LAG fuel arrows; the other 17 narrative
  kinds are OFF by default and each says why on its switch
- on CE/PE premium charts: the index zone strip, that leg's own quadrant
  ticks, and the strike's wall chip (OI vs session peak)

Everything is behind the existing layer switch (`Funds > Chart pe kya draw
ho > TapeMap zone / WHY chips / absorption marks`), on by default like the
rest, and it dims to 40% with the countdown blanked to "—" once the tape is
older than 150s. A dead server prints the reason on the chart, never silence.

Paper fills now mirror to the server (`POST /api/paper_fill`,
fire-and-forget) with the tape context they were taken in, so the operator's
two records can be joined after the fact.

## Adapted, not copied

- **plates take the sampled chart theme.** The hybrid hardcoded `#ffffff`
  chips — invisible on a dark Kite chart, which is the exact bug this line's
  `theme()`/`PALETTE` sampling was written to kill. The three plate fills and
  the HUD text now read `th.plate` / `th.hudText`.
- **the day is a LABEL, not a date** — found against the live server on
  2026-08-24, and it would have shipped silently. `/api/data` stamps a live
  session `"Aug 24 LIVE"`; `istMs` parses only `YYYY-MM-DD`, so every arm,
  entry, tick and mark reduced to ts 0, landed on 1970-01-01, and fell off
  the chart. Nothing errored — the layer was simply blank. `PD.T.dayIso` now
  resolves it without inventing anything: an ISO label is used as-is,
  otherwise the IST date is derived from `built_at` (the server's own
  measured stamp), and with neither there is NO date and `day_src` says
  `"none"`. `tests/tape.js` phase4 is that morning, written down.

## Touch points (9, all isolated — no key collisions with this line)

`manifest.json` · `src/background.js` · `popup/popup.js` · `src/core.js` ·
`src/chart-bridge.js` · `src/chart-draw.js` · `src/ui.js` · `src/engine.js` ·
`src/tape.js` (new). `run-tests.sh` gained `tests/tape.js`.

## Unchanged, deliberately

- **PaperDesk still places no real order and has no code that could.** The
  safety audit passes; the only outbound hosts in the tree are
  `127.0.0.1:8765` (the operator's own machine), `api.kite.trade` (the public
  instrument dump, pre-existing) and the Kite page itself.
- **This line's five known bugs are NOT fixed here** — blast entries having no
  time cutoff, `background.js`'s inject list still omitting `auto.js`/`diag.js`,
  pad short-option margin falling back to 10x premium, MIS square-off reading
  the machine clock instead of IST, and `instFor` caching `null` forever. One
  change at a time; they are their own piece of work.
- The zone this paints is UNSCORED and labelled so on the chart, in the panel
  and in Settings. It is the pre-registered §1b rule, not the measured d3 one,
  and nothing here may borrow d3's number.

## Tests

1003 assertions green: regress 291, probe 44, tape 44 (17/11/6/10), and the
1.17.0 net 624. The two jsdom suites (`tests/ui.js`, `tests-1.17.0/ui.js`) do
not run on this machine — `jsdom` is not installed, and they fail identically
on pristine 1.21.1, so that gap is pre-existing and not from this port. The
1.17.0 suites need `TZ=UTC` on an IST machine, as before.
