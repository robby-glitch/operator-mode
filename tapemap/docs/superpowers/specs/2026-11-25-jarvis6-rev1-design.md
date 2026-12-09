# Jarvis 6 · revision 1 — live price, prior-day levels, the story card, a quieter tape

Date: 2026-11-25 (after close). Brainstormed with Mary live; each section approved in turn ("Yes, show design",
"Yes, next section" ×3, "Yes, write the spec"). Mockups she approved:
`.superpowers/brainstorm/2429-1795603409/content/layout.html` (the screen) and `story.html` (the story card).
Findings behind it: NOTEPAD A532–A537 (`docs/live/NOTEPAD.md`).

Display only. Nothing here touches a registered rule (§1i–§1r), the call engine, the zone, or any order path.

## Why

Reviewed live on 25 Nov (A536, A537):

1. **The kahani tells the wrong story.** Its last chapter was `11:45–abhi · INSIDE (range) · −162`: the
   26,114f → 25,769f drop (−345) and the bounce to ~25,936f were hidden in one 4-hour chapter.
   `daybook._dr_merge` opens a MOVE only on a new DAY high or low, and the real 09:15 opening print (25,730f, A535)
   meant the drop never made one. The card is a 7-column English table, not a story.
2. **The candles get half the chart.** At 1366 px the canvas is ~1,069 px. The axis (52) plus the writers
   ladder (178) take 230 px, and the live view's label margin takes another ~300 px. The candles keep ~530 px. The OI
   picker is 588×369 px when open, on top of the candles.
3. **The price is 20 s stale.** The server records the futures tick ~1/s (book, median gap 0.69 s), but the page
   only sees the 20-s `/api/jarvis/page` poll and draws a candle only when its minute closes.
4. **No prior-day levels on a contract's first day; LVN never drawn on any day.**
   - `jarvis._prior` refuses another contract's sessions. Today everything was None: PD, CPR, VA, POC and LVN, and PW
     stays None all week.
   - The page draws only numeric levels, so the LVN list is skipped.
   - The server sends LVN as 5-pt cells: 23 cells on 23 Nov.
5. **Tape noise and small read bugs.**
   - The same strike re-fires TOOTA, "price X ke upar / neeche band hua" fired 9×, "badlav hua" fired 9×, and both
     sides leaving one strike showed as two TOOTAs.
   - The wrong line is inverted ("galat agar upar 25,769f" on an ▲ leg from 25,769f).
   - The plan card shows "IN TRADE" next to "stop hua 10:18".
   - The first open was blank for up to 53 s with no message.

Correction kept on record: the review also said the kya-badlega card talks about another leg. It does not. The day
read's leg comes from the leg engine ("The move is the up-leg from 13:18" at 15:36); only its chapters merge by new
day high or low.

## Decisions (taken as a trader, under her standing rule; she approved each section)

| Question | Decision | Rejected and why |
|---|---|---|
| How live can price be | **~1 s**: a tiny tick reply polled every second | SSE push: more moving parts for no gain on a 1-min chart. Browser straight to Upstox: her token in the page. |
| Live order flow on the forming candle | **Wait for Dext** (~1 min); the newest flow bar is hatched "Dext ~1 min peeche" | Our book's tick-rule delta: her rule, all order flow from Dext (it had the opposite sign to Dext). |
| Prior-day levels on a new contract | **Record the next contract on expiry day** (5 sessions, Upstox 1-min); profile from 1-min candles tagged [I] | Old contract shifted by the roll spread: a guess. Spot levels: changes the base her setup uses (`f`). |
| LVN | **Bands** (merged cells) + VA box + POC line, under "Kal ke levels" | 23 single lines. |
| Story chapters | **The legs** the word card reads (`legs.read` rows) | New day high / low merging: hid today's main leg. |
| OI on the chart | **66-px strip + tags on the price edge**; full ladder on click, over the strip | 178-px ladder + 300-px label margin. |
| Tape repeats | **Structure, not a clock** (see Section 4) | A 5-min hold: her no-clock rule. |

## Section 1 · underneath (server)

### 1a. The tick reply — `GET /api/jarvis/tick?idx=NIFTY`

- Built from the futures book the server already holds: the newest book row, plus the forming minute folded from
  this minute's rows. No frame build, no file scan of the day.
- Reply, a few hundred bytes:
  `{ok, idx, t (epoch ms of the tick), age_s, ltp, m "HH:MM", o, h, l, c (forming minute, from ticks), vol (lots
  this minute), oi (lots), spot, spot_t, basis}`.
- No tick today, or the feed down → `{ok:false, why}`. Never a zero, never an invented price.
- Same CORS list as the other Jarvis routes (8787 / 5173 / the extension).
- [M] for every field; `basis` = ltp − spot at their own times, and the reply carries both times.

### 1b. The roll capture

- **`eod_capture`, on the day the front future expires:** also fetch the NEXT contract's 1-min candles for its last
  5 sessions through the Upstox REST history the tool already uses. Store them beside the backtest sessions, keyed
  by that contract, so they never mix with the front contract's files.
- **`jarvis._prior`:** when the newest session is another contract, read the live contract's captured sessions for
  PD, PW and CPR.
  - The profile (POC / VAH / VAL / nodes) comes from those 1-min candles: `profile_src: "1-min candles [I]"`.
  - Normal days keep the Dext footprint profile.
- **One-off now:** capture the December contract for 16–23 Nov, so PW reads this week (PD on 26 Nov is 25 Nov,
  already recorded on December).
- If the capture fails (no token, REST error), the after-close log says so. `_prior` keeps today's "could not check"
  sentence and adds the reason.

### 1c. Levels in the page reply (`jarvis_page.py`)

- `levels.LVN` becomes bands `[[lo, hi], …]`: cells whose gap is ≤ 2 profile steps join one band.
  23 Nov: 23 cells → 4 bands (25,340–25,395 · 25,570–25,595 · 25,650–25,680 · 25,805–25,810).
- `levels.HVN` comes the same way.
- `profile_src` is passed through.

### 1d. Chapters from legs (`jarvis_page.py`, `story`)

- Chapters at minute m = the leg changes in the leg engine's per-minute rows ≤ m (causal; a past minute never
  changes).
- Each chapter carries:
  - span and points;
  - Dext delta sum ("not read" if a minute is missing; the count is said);
  - futures OI change and its word (naye long / longs nikle / naye short / shorts cover);
  - the top writer moves from the ladder at the chapter's start vs end (up to 3 written, 3 covered);
  - beats: the leg engine's pauses, big prints in the span with their written-at minute, wall breaks from the
    de-noised tape, VWAP touches;
  - how it ended.
- **Headline:** code picks Hinglish words from the facts — `Chadhai / Girawat / Wapsi` + points + one clause chosen
  by rule from the writers' facts. Examples: "put writers ne floor banaya" (puts written > calls), "floor bhaaga"
  (puts covered at the leg's floor strikes), "koi defend nahi" (both sides covered). "Kyun" lines are tagged [I].
  No model writes them.
- **The "abhi" card** reuses the day read's current-leg pieces unchanged (verdict, the three change-conditions,
  CHANGED SINCE). They already follow the leg engine.
- `daybook.dayread` itself is not changed: the `day read` command and the models keep it.

### 1e. Server fixes

- **The wrong line:** `jarvis_page.py:121` takes "below / above" from the line's side against the futures price at
  that minute, not from the word's dir.
- **Plan card "IN TRADE" with "stop hua":** traced. "IN TRADE" is the plan's word for "already in a SELL, this signal
  is not a new trade" (`execute.py`); the result row is what the idea WOULD have done. The card says "pehle se SELL
  mein · naya nahi" and "agar liya hota: stop 10:18 · −28.8 pts". Wording only; the data is right.
- **The first open:** find why the first `/api/jarvis/page` after close took 53 s (likely the day-read snaps built
  in one go). The page shows "din ban raha hai…" until the first reply lands.
- **Grammar (seen while checking):** daybook's "have covering" becomes "are covering".

## Section 2 · the screen (`jarvis6-merged.html`; today's file kept as `jarvis6-merged-v3.html`)

As in `layout.html`:

- **Width at 1366 px:** axis ~56 + OI strip 66 = ~122 px (was 230). The label margin goes: labels become tags on the
  price edge, with the full sentence on hover. Only 2 minutes of space ahead of the forming candle.
  Target: **candles ≥ 80% of the canvas width.**
- **Live candle:**
  - moves on every tick reply, dashed outline while forming, "0:23" to the close;
  - on close it stays tick-built until the 20-s poll brings the Dext bar, which replaces it;
  - header shows "price 0.6 s purana"; past 5 s the price tag turns grey: "price ruka HH:MM:SS".
- **OI lines:** the existing strike-line rule (her rule: ceiling + floor + crossed strikes + biggest wall) is
  unchanged. Only the label changes, to a tag: `25,600s CE 145L ↑15`. Thickness = OI.
- **OI strip:** per strike at its price, calls left (orange) and puts right (teal); solid = writers adding,
  faded = covering. Hover gives the numbers. A click opens the full ladder (390 px, the existing OI picker with its tick
  boxes) at the chart's LEFT edge, over the oldest candles, never over the newest.
- **Kal ke levels:**
  - LVN bands with the chip "khaali jagah · LVN", the VA soft box, the POC line, kal ka high / low / close, PWH / PWL;
  - off-view ones become edge chips with the distance ("▲ POC 25,780 · 194 upar");
  - [I] on a roll-day profile.
- **Lanes:** order flow (Dext) with the newest minute hatched "Dext ~1 min peeche"; futures OI lane words unchanged.
- **Unchanged:** light mode only, every layer a toggle in "chart par kya", the right panel.

## Section 3 · the story card

As in `story.html`:

- Opens with the same pop-in. A strip of chapters across the top, coloured by direction, plus "ABHI".
- Each chapter:
  - its span lights up on the chart and the move is drawn as an arrow (1.4 s);
  - numbered beats pop on the chart and in the text together;
  - one headline (≤ 8 words), one line, three facts (kisne dhakela · futures OI · writers), the beats, how it ended.
- Plays itself (6 s a chapter); ◀ ▶, arrow keys, space, or click a chapter. "band karo" closes it.
- **The last card, ABHI:**
  - price, word and galat-agar line;
  - the three kya-badlega checks with ticks;
  - "pichhli baar se kya badla": price, word, leg and each check, compared with what the card showed the last time she
    opened it (kept per day in the browser; the page has no record of her command reads);
  - "kal ke levels: can't see" with the reason, when that is so.
- Past minutes: the card opened at a scrubbed minute uses the chapters known at that minute.

## Section 4 · the tape, fixes, testing

**The tape: one row when something changes.** Structure only, no clock (her rule):

- **TOOTA:** once per strike-side. It may fire again only after that side's writers have built back what they cut.
- **"Price X ke upar / neeche band hua":** only when the next close holds the same side (her 2-closes rule).
- **"Badlav hua: <condition>":** only the first time it comes true in a leg. Flipping back only changes the tick on
  the card.
- **Both sides of one strike meeting the TOOTA rule in the same minute** → one row: "25,800s dono taraf chhod rahe ·
  squaring", never two TOOTAs.
- Filters unchanged.
- Expected on 25 Nov's data:
  - TOOTA 11 → ≤ 5;
  - upar / neeche 9 → ≤ 3;
  - badlav 9 → ≤ 4.

The ≤ numbers are what the test checks; the exact counts come from the build.

**Testing.**

- **Server, each test written first and seen failing (house rule):**
  - tick reply: shape, a stale tick says its age, no tick → why;
  - roll capture: next contract saved on an expiry day; `_prior` uses it; profile tagged [I];
  - LVN bands: 23 Nov → 4 bands;
  - wrong-line side;
  - chapters from legs: 25 Nov → ▲ ▼ ▲, no chapter mentions a time after its minute;
  - tape dedupe counts on 25 Nov;
  - plan-card stopped state.
- **Page, in the browser at 1366×860 on 25 Nov and 23 Nov:**
  - candles ≥ 80% of the canvas width;
  - LVN and VA drawn on 23 Nov;
  - the story card plays all chapters;
  - no console errors;
  - a stopped tick turns the price tag grey.
- **Next market day, live:**
  - the price tag's age stays ≤ 2 s;
  - the 20-s poll holds;
  - the tab's memory measured (the 3 Nov out-of-memory).
- The full suite before "done".

## Out of scope

- No change to `daybook.dayread` chapters for the `day read` command, the models, or the after-close replay.
- No change to the call engine, the legs engine, the zone, or any registered rule.
- No incremental ("changed since last poll") page reply; the 20-s full reply stays (455 KB on localhost).
- SENSEX / BANKNIFTY pages.

## Still hers

Restarting the server (the tick route and the server fixes go live only after `stop.bat` + `start-v2.bat`), and any
commit. This spec is written and left uncommitted until she says so.
