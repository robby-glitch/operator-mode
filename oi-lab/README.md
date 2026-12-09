# oi-lab — OI at the Edge · Tape at the Edge · Edge Reader

Three clean-room designs built against the recorded days under `tapemap/data` (read-only; nothing in `tapemap/` was
modified, no server was touched):

1. **OI at the Edge** — option open interest at the strikes where price is, at highs and lows. (`/`)
2. **Tape at the Edge** — order flow from the 1-second futures book stream, at the same extremes. (`flow/`)
3. **Edge Reader** — the two woven into one read on one spot axis. (`combined/`)

## Open first

- **`combined/mockup/weave.html`** — the combined instrument. Starts on 22 Oct 2026 at 11:14 (NIFTY). Play, scrub,
  switch index (NIFTY / BANKNIFTY) and day (22 Oct range day / 21 Oct trend-down day). URL hash jumps to a moment:
  `weave.html#day=2026-10-21&idx=NIFTY&t=09:35`. Screenshots beside it.
- **`combined/WEAVE.md`** — how the legs are woven, which read leads, what a disagreement means, what it refuses to say,
  the combinations that matter, and the population test (combined vs each leg) with the pass bar.
- Then the legs: `mockup/oi_edge.html` + `DETECTOR.md` + `RESEARCH.md` (OI); `flow/mockup/flow_tape.html` +
  `flow/DETECTOR.md` + `flow/RESEARCH.md` (order flow).
- **`flow/AUDIT.md`** — the systematic order-flow audit: 291 read × variant × side rows (every read the platforms,
  schools and the microstructure literature use, several definitions each), scored causally on 19 days against
  direction-matched base rates with two independent holdouts. Two reads survived (effort-per-point at highs and at
  lows), three are inverted, a dozen are near-survivors, the footprint-cell folklore is noise on NSE 1-second data.
  `flow/RESEARCH.md` is the world map those rows come from (families A–L, with sources).

All pages are single self-contained HTML files (data embedded, light mode, fonts from Google Fonts only, no scripts
from anywhere). Headless-Chrome screenshots at 1600×1000 sit next to each page.

## What each page shows in two seconds

- **OI at the Edge**: the OI state at the extreme (DEFENDED / RANGE / ROLLING / FRAGILE / COVERING / CHASING / PRESSING /
  CAPITULATE / FUEL / QUIET) with Hinglish, the two sides' ΔOI (10 min), × normal ATM pace, share, %; the strike ladder
  with walls, trapped inventory and gamma shade; expected move, basis, walls cards; transcript; strip.
- **Tape at the Edge**: the tape state (ABSORB / EXHAUST / SELL-INTO / INITIATIVE / COVERING / STACK / PULL …), 3-minute
  lots and delta, this minute, CVD vs the last swing, book 5-level ask/bid, futures OI quadrant; the footprint of the
  last 8 bars with ★ big volume at price; book & prints card; transcript; strip with CVD and 1-minute delta.
- **Edge Reader**: one READ (TOP / BOTTOM / RUN / TEST / QUIET) with both legs' phrases and numbers, the agree card,
  one axis with calls OI left, puts OI right and the futures footprint mapped to spot in the centre, transcript, strip.

## Folder map

```
oi-lab/
  README.md  RESEARCH.md  DETECTOR.md            OI: RESEARCH = the world map (62 reads, 11 families, sources; 23 Oct rewrite),
  AUDIT_OI.md                                   DETECTOR = detector spec + replays + 38-day population, AUDIT_OI = every read's
                                                test status (taxonomy, measured, queued run -- the holdout run was cut short on 23 Oct)
  mockup/    oi_edge.html (+template, data_*.json, shot_*.png)
  proto/     oilab.py detector.py engine.py study.py explore.py build_mockup.py
             features.py (every read per minute, causal -> cache/feat_<IDX>_<day>.json)  audit.py (reads x variants, train/holdout)
             cache/participant/ (22 NSE participant-wise OI files fetched 23 Oct; 23 more are in tapemap/data/participant)
  replay_*.txt  study_*.txt                      full OI transcripts and population tables
  flow/
    RESEARCH.md  DETECTOR.md                     order flow: catalogue (34 methods, ranked), detector + replays + 19-day population
    mockup/  flow_tape.html (+template, flow_*.json, shot_flow_*.png)
    proto/   flowlab.py (1-s stream -> minute features) flowdet.py (states, replay, study) flow_export.py build_flow.py
    study_flow_*.txt
  combined/
    WEAVE.md                                     the weave, the combinations, the population test, the pass bar
    mockup/  weave.html (+template, combined_*.json, shot_weave_*.png)
    proto/   weave.py (join + rules + study) combined_export.py build_weave.py
    study_combined_*.txt
```

Rebuild: in each `proto/`, run the export(s) then the build script (see each file's docstring); `python -X utf8 -I`,
pure stdlib (numpy is not installed on this machine).

## Honesty labels

Every number is **[M]** measured from the recordings or **[I]** inferred. States are causal — computed from data up to
that minute only. No page prints a lean as a fact: the population tables in the three documents show that the broad
words are close to baseline, name the handful of specific combinations that separated on the recorded days, and state
the pass bar they must clear on future days before they may colour the screen.

Data limits worth knowing before reading anything: OI steps every ~63 s; the book stream is a 1-second conflated
snapshot (61 % of volume never belongs to a specific print); SENSEX futures are too thin to read; the recorders stop at
15:30 while F&O now trades to 15:40; 15 of 38 OI days and some book days are partial.
