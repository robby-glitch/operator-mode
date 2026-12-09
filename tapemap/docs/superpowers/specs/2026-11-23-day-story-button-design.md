# The DAY STORY button, and what changed since her last read (design, 23 Nov 2026)

Approved by Mary in chat on 23 Nov ("on jarvis chat page a button when i push this it gives a storey of the day so far
and if i already asked it before than with the new stroy it should mention what changed from the last read of the
story", then "Approve design"). Display only, [I]: no signal, no gate, no order path. Not committed; live only after
her restart. Builds on the day read (`docs/superpowers/specs/2026-11-23-day-read-design.md`, NOTEPAD A502-A505).

## What she gets

- A button beside the Jarvis command box: `DAY STORY`, with the chip "din ki kahani". One press sends `day read`.
- The answer is the day read, by code: at once, and the fence cannot refuse it.
- When she has pressed it (or typed `day read`) earlier the same day for that index, the answer starts with a block
  `CHANGED SINCE HH:MM (your last read)` and the full read follows.
- Her word while the plan was being written: "i should be able to see those reads ok in that box the past reads". So the
  minutes of the day's earlier reads stay listed under the button (`PAST READS  12:55 · 14:18`); a click on one shows
  that read again in the box, rebuilt by code (`day read till 12:55`). And a read must be legible in the box: one line
  per row, light mode.

## How "what changed" is worked out

Code re-reads the day at the minute of her last read and compares it with the read now. The day read never looks ahead,
so `dayread(fr, since)` rebuilds exactly what she was shown then. Nothing but the minute of each read is saved.

Rejected: saving each read's text and showing a line difference (noisy; OI figures move every minute); asking a model to
compare the two reads (slow, sometimes refused, and A493 / A504 show models slip on exactly this).

## The pieces

### `daybook.dayread` returns its facts

`dayread()` gains one key, `facts`, holding what the lines already say, as values:

| Key | Value |
|---|---|
| `price_f` | the last chapter's `to_f` |
| `low_f`, `high_f` | the day's low and high so far (the chapters' own lows and highs; `_dr_chapter` gains `low_f` / `high_f`) |
| `verdict` | the sheet's verdict text, or None when the sheet could not be read |
| `defend`, `other` | the sheet's state word for the leg's defending writers and for the other side (None = not read) |
| `cond` | `{"stopped", "back", "against_followed"}`, each True / False / None |
| `wall_up`, `wall_dn` | the strike of the wall above and below spot, as the WALLS line picks them (None = not read) |
| `prints` | the big prints so far: `[{"time", "side", "lots", "p"}]` |
| `expiry` | the EXPIRY line's word ("EXPIRY DAY", "EXPIRY UNWIND after 14:00"), or None |

No line of the day read changes. The wall pick is moved into one small helper so the WALLS line and `facts` use the same
two strikes.

### `daybook.dayread_changes(fr, since, new)`

`since` is HH:MM, `new` is the day read now. It builds `old = dayread(fr, since)` and returns lines; only what differs
is listed, in this order:

1. Header: `CHANGED SINCE 12:55 (your last read)`.
2. `PRICE     25,484f → 25,453f (-31)`, with ` · new day low 25,402f` or ` · new day high …` when the day's low or high
   moved.
3. Chapters. When the chapter that was running at `since` is still the running one (same start, same kind):
   `RUNNING   11:15 MOVE DOWN: -140 → -171`. Otherwise each chapter of the new read that ends after `since`, one line:
   `NEW       13:06–13:20 · INSIDE (bounce) · 25,176f → 25,213f (+37)`.
4. `VERDICT   was <old> → now <new>`.
5. The defending writers and the other side, by the sheet's state words: `CALL WRITERS  WRITING → STOPPED`.
6. The three conditions, with the day read's own wording: `COND 1    call writers stop or cover: NOT YET → HAPPENED`.
7. `WALLS     above 25,600s → 25,500s` (and `below …`): only when the strike moved, never because its OI moved.
8. `NEW PRINT 13:05 seller 2,059 lots at 25,158f`, one per big print later than `since`.
9. `EXPIRY    EXPIRY DAY → EXPIRY UNWIND after 14:00`.

Rules:
- A value not read at either time is written "not read", never guessed: `VERDICT   was not read → now Mixed: …`.
- Nothing differs: one line, `nothing changed since 12:55`.
- `since` is the same minute as now: one line, `nothing changed since 12:55 (the same minute)`.
- The earlier read cannot be rebuilt: one line, `CHANGED SINCE 12:55: could not rebuild that read — <why>`, and the full
  read still follows.
- No new threshold: every comparison is "is it a different value".

### `jarvis_cmd`: the minute of her last read

- `dayread` joins `PERSIST`, so each `day read` writes one row to the day's command log (`cmd_<day>.jsonl`) like every
  other persisted command, with `upto` (the read's minute) and `till` (true for a look back).
- `Day`'s per-index state gains `reads`: `[{"t": "12:55"}, {"t": "14:18"}]`, the minutes of her reads today, oldest
  first, in the same list-of-dicts shape as `lines` and `watches` so `state()` hands it to the page unchanged. `_step`
  appends to it from a `dayread` row that is ok and not a look back (the same minute twice is listed once). `_step` is
  the one transition `apply()` and the restart's rebuild both use, so a restart keeps her reads (the anytime-start rule).
  `clear` (lines, zones, watches) does not clear them.
- The handler: `day read till HH:MM` is a look back: no change block, and it does not become a read of hers. A plain
  `day read` puts `dayread_changes`'s lines above the read when `reads` has a minute for that index (its last one).
- The reply line stays `DAY READ <idx> up to <HH:MM>`.

This changes one sentence of the day-read spec: `day read` is still answered by code, but it is no longer "not
persisted": it writes the minute of the read, nothing else.

### The button: `docs/kahani/review/mockup/jarvis3.html`

- One button in the command form's row, after the `→` button: label `DAY STORY`, chip `din ki kahani`, title "the whole
  day read, and what changed since your last press". Light mode, the page's own button style.
- Press = what typing `day read` does: `chatAdd("YOU", "day read")`, then `postCmd("day read")` when the server's
  grammar is on. When it is off (the page offline) the feed says `offline · the day story needs TapeMap running`; the
  page's own grammar is not asked.
- Under the form, one row `PAST READS` with a small button per minute in `state.reads` (drawn whenever the page takes a
  command state from the server). A click sends `day read till HH:MM` like typing it. No reads yet: the row is hidden.
- A day read in the feed shows one line per row with its labels readable (the page's own answer style; if the feed
  collapses the lines, a day-read answer is drawn pre-wrapped). Checked in the browser on the running page.
- The page needs a reload to show the button, not a restart; the change block and the past reads need the restart.

## Changed while building (23 Nov, after the whole-change review)

- **Big prints: "what she was shown", not the print's clock.** The premise above ("`dayread(fr, since)` rebuilds exactly
  what she was shown") is false for big prints: a print's `time` is its 5-minute bar label, and the decoder records it
  later (18 Nov: 10, 16, 126 and 151 minutes later; 20 Nov: 5 to 125; 23 Nov: 6) [M]. So each plain `day read` row also
  keeps `prints`, the keys (`daybook.print_key`: bar label, side, lots, price) of the big prints that read showed, and
  `dayread_changes(fr, since, new, shown=…)` flags any print not among them. With no kept keys it falls back to "bar
  label later than `since`". The existing BIG PRINTS line of the day read is not changed by this, so a replayed read can
  still show a print that live was not yet on record at that minute.
- **Chapters:** `ENDED` for the chapter she saw running that has since closed (`ENDED     09:45–12:17 INSIDE (range):
  +14 → +57`); `REDRAWN` for a later chapter whose start the tool moved back before her read; `NEW` only for a chapter
  that starts at or after her read.
- **The leg changed side:** one line `LEG       was up-leg → now down-leg`, printed before the verdict; the writers and
  the three conditions are then not compared, because their roles swapped with the leg. `facts` carries `dir` for this.
- **A failure inside the comparison** gives one line (`CHANGED SINCE HH:MM: could not compare — <error>`) and the full
  read still follows.
- **`clear`** counts lines, zones and watches only, as before; her reads are not drawings.
- **The page:** the button is not inside the command form (there it squeezed the command box from about 308 px to
  140 px); it is the first item of the row under the form, followed by PAST READS. A `DAY READ` row in the feed draws
  one line per row (`.rx.dr`), because a later rule of the feed removes line breaks.
- **`server.EMPTY_STATE`** carries `reads: []`, so a failed command's state has the same shape as a real one.

## What it does not do

- No alert, no auto-refresh, no prediction, no rate or odds.
- The `ask day read` lanes (the model's words) and the `dayread` tool are unchanged: no change block there.
- Telegram's `day read` goes through the same grammar, so it gets the block too; nothing is built for it.
- An expiry day stays flagged by the day read's own EXPIRY line; the change block adds no conclusion of its own.

## Checks

- `test_daybook.py`: `facts` on the fixture and on the small test frame; `dayread_changes` for each kind of change (price
  with a new day low, running chapter, new chapters after a re-cut, verdict, writers, a condition, a wall strike, a new
  print, the expiry word), for "nothing changed", "the same minute", "not read" at one time, and the earlier read not
  rebuildable; no look-ahead (no time later than `upto` in any change line).
- `test_jarvis_cmd.py`: the first `day read` of the day has no block; the second has it and names the first's minute;
  `day read till` neither shows nor sets it; a new `Day` built from the same log (a restart) still knows the last read;
  an order word beside it is still refused.
- The page: after a reload the button is there, a press shows `YOU day read` and the answer in the feed (checked in the
  browser on the running page).
- After close only: on two recorded non-expiry days, two reads an hour apart, the change block read by hand against the
  two full reads. Never in market hours; never scored against what price did next.

## Order of work

1. `facts` and `dayread_changes` in `daybook.py`, with tests.
2. The persisted minute and the handler in `jarvis_cmd.py`, with tests.
3. The button on the page.
4. The after-close replay, NOTEPAD, her reload and restart.
