THE 1.17.0 SUITES — 11 files, 764 assertions.

These shipped with no zip before 1.20.0 (the package step was
`zip ... manifest.json src popup`), so every later build was developed without
them. They encode field bugs BY NAME and are the strongest regression check
this project has. Keep them in the package.

Run:   sh tests-1.17.0/run.sh          (ui.js needs jsdom: npm install)

STATUS: all 11 green against 1.20.0 — 764 passed, 0 failed.

Getting there needed four changes, all in the TESTS, none in src/. Each one is
commented at the line it touches:

  bands.js   settings.sigmaSource = "own" after BOTH `PD.state = blankState()`
             (there are two; the second silently reset the first). Since 1.19.0
             sigma comes from HER chart study by default, and these tests feed
             the internal accumulator tick by tick.

  auto.js    same sigmaSource pin, plus two clock/date pins:
               - PD.istMinutes / PD.istClock -> the suite's fake clock. 1.18.0
                 moved every session cutoff onto PD.istMinutes(), which reads
                 the WALL clock, so the pocket gate's time refusal otherwise
                 depended on what time of day you ran the suite.
               - PD.dteForIndex -> 3. The fixture dump carries a fixed expiry
                 (2026-08-18), so the DTE rule gave a different answer every
                 calendar day; run on 2026-08-17 it refused every entry.
             And one assertion REWRITTEN, not deleted: "no fresh entries after
             14:45" now reads settings.pocketCutoff (13:15) and checks the
             refusal CODE, because 1.18.0 replaced the hardcoded constant.

  all files  chrome.runtime.id added to the fake chrome. Without it PD.alive()
             is false, so every suite was running as an ORPHANED tab, where
             PD.save() correctly refuses to write. Nothing caught that until
             1.20.0 gave the orphaned state a voice.

  run.sh     it printed `tail -1` of each suite, which is a blank line — so a
             CRASHED suite looked exactly like a passing one. It now prints the
             real summary line and exits non-zero if any suite fails.
