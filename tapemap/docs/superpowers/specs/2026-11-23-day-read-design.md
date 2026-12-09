# The day read: Jarvis reads the whole day the way Claude did on 23 Nov (design, 23 Nov 2026)

Approved by Mary in chat on 23 Nov ("teach them how to read the market like you i like that", then "Approve design").
Display only, [I]: no signal, no gate, no order path, no change to any registered setup. Not committed; live only after her restart.

## Why

On 23 Nov she asked for "the whole day read like the story board from the open" and liked Claude's answer (12:55): five
chapters, what the chapters say together, where it stands, and what would change it. The same question to her models [M]:

- On the Jarvis page it got no answer three times, for three reasons: `fence: order word` (A496, A497), `16 lines (at most
  14)` (A499), `a line of 1349 chars (at most 320)` (A500). The ask lane's shape does not fit a day.
- Asked directly, the models retold the tool's nine swing rows one for one (A496, A500): no grouping, no levels, nothing
  that only shows across rows.
- Given the method as a written recipe (A501): NVIDIA's Nemotron 3 Ultra then read the day in her liked form, but took
  192 s and came back empty twice at its normal token room; the PS4's Qwen3.5-9B kept the shape and got the facts wrong
  (a bounce of +145 for +94, "sellers pushed" where delta was positive, effort "0.007", the wrong strike).

So the reading steps are done by code, which is instant and never wrong on a number, and a model only adds words on top.
This is the same split that already works for the phone (A491) and that the blind read test pointed to (A493).

## Caution: 23 Nov was a monthly expiry day (her word, 23 Nov 15:30)

"keep in mind today was monthly expiry so nothing can be made a rule because of today."

- Nothing in this design may rest on 23 Nov's numbers. The merge rule is structure only and was also run on 18 Nov; the
  replay of 23 Nov checks that code reproduces Claude's chapters, and is not evidence that the rule is right.
- The evidence days for the after-close reading are non-expiry days; any expiry day read is labelled as one.
- Known gap, NOT built, her word: on the expiring contract's last day futures OI falls by rollover and expiry unwinding,
  so TOGETHER's "fell in N of N chapters: exits, not fresh positions" would mislead. The card already knows the day
  (`expiry: {dte: 0, mode: "EXPIRY UNWIND after 14:00"}`); `daybook.py` does not carry it.

## What she gets

1. A command on the Jarvis page and the terminal: `day read`, and `day read till 12:55`. Code answers at once, no AI,
   so the fence cannot refuse it.
2. When she ASKS for it in her own words (`ask` + "day read", "whole day", "story board" / "storyboard"), the active
   model adds a HEADLINE and a READ in plain words above the same code-built lines.

## The day read, built by code: `daybook.dayread(fr, upto=None)`

One function beside `story()` and `sheet()`, built only from what they already return (`story()["chapters"]`,
`sheet()`'s pieces and read, `day()["writers_now_near_atm"]`, the frame's BADA prints). No look-ahead: everything is cut
at `upto`, like `story()`. Returns `{ok, upto, chapters, together, stands, read, gaps, lines}`; `lines` is the text shown.

### CHAPTERS: the story's rows, merged by structure

`story()` writes one row per confirmed swing. The day read merges them with one rule, taken from structure (no clock, no
fraction):

- A row that sets a NEW DAY LOW or a NEW DAY HIGH in its own direction is a MOVE: a falling row whose `low_f` is under the
  lowest `low_f` of every earlier row, or a rising row whose `high_f` is above the highest `high_f`. (A rising row with one
  stray lower wick is not a move down.) The first row is a MOVE in the direction of its points. Consecutive MOVE rows in
  the same direction are one chapter.
- The rows between two MOVES are one INSIDE chapter: a bounce, a pullback, or a range when it holds rows both ways.

On 23 Nov up to 12:55 this should give the five chapters she liked: 09:15–09:33 (move down) · 09:33–09:54 (inside) ·
09:54–11:03 (move down) · 11:03–11:15 (inside, bounce) · 11:15–now (move down). Worked out by hand from the day's rows,
not yet run by code: it is the first thing the after-close replay checks.

Each chapter is one line: time · price from → to (points) · levels crossed and tested · who was behind it (delta, futures
OI word and lots, calls and puts written). Sums over merged rows are plain sums of the rows' own figures; a row with a
figure not read makes the chapter's figure "not read", never a zero. A rise on negative delta with futures OI falling is
written as "short covering, not buying"; the mirror for a fall.

### TOGETHER: what only shows across chapters

Up to five lines, each left out when its inputs are not read:

1. Futures OI: in how many chapters it fell and in how many it rose ("fell in 5 of 5: exits, not fresh positions").
2. Writers: in how many chapters calls were written, and puts.
3. Effort [I]: points moved per 100 lots of Dext delta (|points| ÷ |delta| × 100, the figure `jarvis_tools.effort` already
   prints and her analyst prompt already uses) for the first MOVE chapter and the last MOVE chapter in the leg's
   direction, with "paying more per point (absorbed)" or "paying less", the tool's own words. No new definition. A MOVE
   chapter whose delta is against its price has no effort figure; line 4 names it instead.
4. Delta against price: the chapters where price went against the delta (story's "the push was not the flow").
5. Big prints [I]: each BADA print with its side and price, and "under water" when a buyer's print is above the price now
   or a seller's below it.

### STANDS

- The sheet's PRICE line and its verdict, word for word.
- The writers who defend the leg (call writers a down-leg, put writers an up-leg) and the other side: the sheet's states.
- The nearest wall above and below spot from `writers_now_near_atm`: among the strikes it lists, the one with the most
  call OI above spot and the one with the most put OI below, each with its 15-minute change ("change not read" when the
  tool has none).
- A strike that changed role [I], for a down-leg: among the listed strikes where calls were written AND puts were cut in
  the last 15 minutes, the one where the two changes are furthest apart ("25,450s: calls +28.3L, puts −43.8L"). Mirror
  for an up-leg. None listed: the line is left out.

### READ

- One line: who the leg belongs to and whether its own writers still defend it (the sheet's read, shortened by code).
- WHAT WOULD CHANGE IT, three conditions, each marked HAPPENED or NOT YET, with a count ("2 of 3"): (1) the defending
  writers STOPPED or COVERING, (2) the other side BACK or WRITING, (3) a push against the leg that price followed.
  These are inputs `daybook.sheet` already computes for its verdict (`stopped`, `back`, and the flow piece's side and
  follow). `sheet()` returns them in its result for this, with no change to its lines, so the day read and the sheet can
  never disagree.

### GAPS

What the tool itself could not read: Dext minutes missing inside a chapter, a sheet piece "not read", `day()["missing"]`.
Never a wish list. No gaps: the line says "nothing missing".

## The command: `jarvis_cmd`

A new kind `dayread`, parsed beside `story` and `sheet`: `day read`, `dayread`, `read the day`, each with an optional
`till HH:MM`. It calls `daybook.dayread` and returns its lines like `sheet` does. One line is added to the help list.

## The words on top: `jarvis_voice`

An `ask` whose text holds "day read", "whole day", "story board" or "storyboard" goes to the day-read lane instead of the
normal ask. (Today any question with the word "story" on a phone profile goes to the chapter retelling; "story board" no
longer does.)

- **Phone profiles (the PS4, her phone):** the existing words-only path. The model gets the code-built lines and writes a
  HEADLINE and a READ in at most four lines of words, no digits; code prints the day read's own lines under them
  (`_run(..., no_digits=True, tail=...)`). A refused reply still shows the code's lines, so she always gets the read.
- **Other profiles (NVIDIA, crowllm, Gemini, Claude):** the agent gets a new tool `dayread` (in `jarvis_tools.py`) and a
  short section in `docs/her-method/ANALYST-PROMPT.md`, "When she asks for the day read": call the tool, write the
  HEADLINE and the READ in your own words, add at most two lines of your own if you see something the lines do not say,
  and keep every number as the tool writes it. Code prints the day read's lines under the model's words here too, so the
  model's part stays inside the ask lane's limits (14 lines of 320 characters) and no limit needs to change.

Because code has done the reading, the model's job is small. The 192-second answer of the recipe trial is not expected
here; the plain retelling took 19 s on the same model [M]. Whether it holds is checked in the after-close replay.

## What it does not do

- It does not predict, give odds or a rate, or name a trade or a size.
- It adds no threshold and no rule: every state comes from `story()`, `sheet()`, `day()` or the effort figure above.
- It does not touch THE READ, the sheet's verdict or lines, the plan, the voice, or any registration in §1.
- It is not scored against what price did next (the stop rule; never a hit rate).

## Checks

- `test_daybook.py`: the merge rule on a small made-up frame (a move, an inside range, a move, a bounce, a move); a figure
  not read stays "not read"; no look-ahead (nothing later than `upto` in any line); the three conditions agree with the
  sheet's verdict on each of its six verdict branches.
- `daybook.py`'s own `__main__` check gains one assert for `dayread`.
- `test_jarvis_cmd.py`: `day read` and `day read till 12:55` parse; an order word is still refused.
- `test_jarvis_voice.py`: "story board" takes the day-read lane; a phone reply with a digit is thrown away and the code's
  lines are still shown.
- After close only: replay 23 Nov at 12:55 and compare the code's chapters with Claude's five (times and points), and at
  14:18 with the sheet's verdict; then the same command on three other recorded days, read by hand; then one `ask` on
  each of the PS4 and NVIDIA profiles, timed. Never in market hours.
- Before saying it works: would she read this at 12:55 and learn what Claude's read told her?

## Order of work

1. `daybook.dayread` and its tests.
2. The `day read` command.
3. The words on top: the phone path first (PS4), then the tool and the analyst-prompt section (NVIDIA).
4. The after-close replay, NOTEPAD, and her restart.
