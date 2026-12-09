# Late-start catch-up: design and plan (23 Nov 2026)

Her words: "first of all i want this to be able to catch up whenever i start because i cant tutn it on at 09 or 09:15
everyday so keep that in mind", then, on the fix order: "actually for trade let it be because i want to know weather i
was there or not if my signals are there so jarvis take it as taken thats fine leave that part . rest you can do as you
suggested". Evidence: the read-only audit of 18, 19, 20, 23 Nov (starts 10:50 / 10:03 / 12:04 / 11:34), NOTEPAD A511.

**Goal:** whenever she starts TapeMap, it shows the day as if it had run since 09:15, marks what it rebuilt, and says
"since HH:MM" for what it cannot rebuild.

## Global constraints (every task)

- **LEAVE THE TRADES ALONE.** Do not change `execute.py`, `trade_lane.py`, the exec result rows, the lane rows, the plan
  card or its TOOK / SKIPPED buttons. A rebuilt plan signal stays TAKEN: she reads the plan as "were my signals there".
- Advisory only: no order path. Display and logs only; no new signal, gate or trading rule.
- Locked registrations (`context/research-findings.md` §1i–§1r: FADE, RIDE, READ-2, HOLD v2, FADE-D, the meter, VALIDATE,
  §1q) are never changed. A tag on a row or a note beside a value is allowed; a change to what a registered read computes
  is NOT. If a task seems to need one, stop and report.
- Anytime-start rule: a rebuilt row is tagged (`src: "backfill"`) and never blended with observed rows; what cannot be
  rebuilt says so with the reason and the time ("could not check — …", "since HH:MM"). A missing value is never a zero.
- Three sentences, never one: "checked, none" / "could not check" / "not shown" stay distinct (`board.NONE`, `board.CC`).
- Every level says s (spot) or f (futures). No hit rate, win rate, expectancy or confidence score anywhere.
- No clock or fraction rules in any decode; a system wait may name the piece it waits for, never a trading rule.
- Surgical: the smallest root-cause diff; no refactors, no renames, no new dependencies. Reuse what the file already has.
- The agent never starts, stops or restarts the live server and never kills a process. No POST to the running server.
  Nothing under `keys/` or the `telegr` file is opened. No network calls from tests.
- No commits. TDD: a failing test first, then the fix; run the covering test files and report the command and output.
- Light mode only on any screen; any new chip carries a short Hinglish label.
- Expiry day (23 Nov) may be used to check code, never to make a rule.

## Tasks

### Task 1: tag what THE READ and the logs rebuild
Files: `server.py` (`_read_log`, about line 1691, and `_READ_LOG_GRACE`), `messages.py`, the writers of
`data/confluence_log.jsonl`, `data/raftaar/handshake_<day>.jsonl`, `data/hold/expr_<day>.jsonl`; their tests.
- A READ mark written more than `_READ_LOG_GRACE` + 5 min after its own minute gets `src: "backfill"`; a mark written in
  time gets `src: "live"`. The existing `src` key of the mark (today "writers" etc., the word's source) must not be
  lost: if `src` already means something else there, use a new key `log_src` and say so in the report.
- A READ / JARVIS message built from a rebuilt mark carries `backfilled: true` and `quiet: true`, exactly as the FLOW
  messages already do, and the day's message list stays in time order of the market minute.
- confluence, handshake and expr rows get `src` ("live" / "backfill") from the gap between the row's write time and its
  market minute, using each file's existing write-time field; add the field where a row has none.
- Tests: one late-written and one in-time row per writer.

### Task 2: the day type from 09:15 on a late start
Files: `server.py` (`_daytype_reply`, `_ux_bars`), `daytype.py`, `test_daytype.py`.
- When the ux tape's first bar starts after 09:15, the 5-minute bars before it are built from the REST futures 1-minute
  bars the server already fetches (`live.build_session`; the day's `tape/fut1m_*` file has o/h/l/c/vol/oi from 09:15)
  and passed to `daytype.read` ahead of the ux bars. `daytype._bars` already takes a bar with no ladder (typical price ×
  volume).
- `daytype.read` gains no new maths. The late note (A510) changes: when the early bars were supplied it says the first
  hour is from REST bars (no ladder), tagged; when they could not be supplied it stays "could not check".
- Test: on the fixture, a 12:00 start WITH the early bars supplied gives the same word at each 5-minute close from 12:05
  as the full run (or the test names each minute where it differs and why).

### Task 3: the expected move from 09:20 on a late start
Files: `jarvis.py` (EM / range used, about line 2547), `chain_backfill.py`, their tests.
- EM reads the chain recorder's 09:20–09:30 row; on a late start there is none. Fall back to the backfilled chain's
  price and spot for the same window, tagged as backfill in the EM's own text; "could not check" only when both are
  absent.
- Test: recorder row absent + backfill present → EM read and tagged; both absent → the existing could-not-check line.

### Task 4: rebuild the chain across the day's whole range
Files: `chain_live.py` (`_kick_backfill`, about line 441), `chain_backfill.py`, tests.
- Today the backfill keeps 17 strikes around the ATM of the FIRST poll. Make the window cover the strikes from the day's
  low to the day's high so far (from the futures 1-minute bars, adjusted to spot by the existing basis if the code has
  one, else the futures range itself) plus the existing margin each side. Respect the existing rate limits and any cap
  the code has; if the range needs more strikes than the cap, keep the cap and say which strikes were left out.
- Test: a day whose 09:15 price is 10 strikes above the start-time ATM gets its 09:15 ATM strike backfilled.

### Task 5: "since HH:MM" where a session number is not the session's
Files: `server.py` (`_read_gc_pre`), `confluence_log.py` (`push_bars`), the decoder's reader, tests.
- SENSEX and BANKNIFTY CVD in THE READ and in `push_bars` start at the server's start. Do NOT feed another index's flow
  into a registered read. Add the honest note beside the value: "CVD HH:MM se" (a `since` field in the data and the
  text), where HH:MM is the first bar of that index's tape today.
- The decoder's big prints: when its first row today is later than 09:20, the BADA PRINT read carries "morning prints
  not read before HH:MM" for the whole day (today the note clears once any row exists).
- Tests for both.

### Task 6: CATCHING UP, then READY
Files: `server.py` (the Jarvis pass and `/api/health`), `messages.py` / `telegram_out.py`, `jarvis3.html`, tests.
- A per-index catch-up status built from pieces that are either IN or named as waited-for: futures 1-min bars fetched;
  the index's Jarvis backfill (`live_from`) present; the Dext footprint covering 09:15 to now (NIFTY; for an index with
  no Dext flow the piece is "not available", not waited-for); the rank reference; the exec and handshake backfill
  passes done.
- While an index is CATCHING UP: its Jarvis frame is not published as a read (the page shows `CATCHING UP · waiting
  for: <pieces>`), no call row with a blind first frame is written, and no JARVIS / READ line for it goes to the phone.
- When every piece is in or declared not available: one HEALTH line `READY HH:MM · rebuilt from 09:15 · not rebuilt:
  <list>` (phone and message stream), and `/api/health` carries the same status.
- It must never hang: a piece that fails is declared "not available — <reason>" by the code path that failed, and the
  index becomes READY with that gap named.
- Tests: a blind first frame is not published; READY is said once; a failed piece does not block.

### Task 7: health coverage and the screens
Files: `server.py` (`/api/health` coverage), `ui-v2/src/read/ReadTab.tsx` (and its data type), `jarvis3.html`, tests.
- `/api/health.coverage` names, for today: Jarvis, THE READ, decode, daytype, the decoder and BANKNIFTY flow, each as
  rebuilt-from-09:15 / since HH:MM / not reconstructable with the reason.
- The Read tab shows a small "rebuilt" mark (Hinglish chip: "baad mein bana") on a mark whose row is tagged backfill,
  and "CVD HH:MM se" where Task 5 supplies it. The Jarvis page shows the CATCHING UP / READY line. Not the plan card.
- Checked in the browser after her restart only; in this task, a build of ui-v2 must pass (`npm run build` if the repo
  has it) and the page must load.

### Task 8: whole-change review, full suite, notepad
- One reviewer on the most capable model over the whole diff since the base snapshot; one fix wave; `python -m pytest -q`.
- After her restart (after the close only): the restart-equivalence check on the live server.
