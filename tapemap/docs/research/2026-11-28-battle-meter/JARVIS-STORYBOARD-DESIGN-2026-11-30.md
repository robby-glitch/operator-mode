# Jarvis, seen whole, and the storyboard window

**Date:** 30 Nov 2026 · **Status:** draft for her review, on her word ("why not see jarvis completely and we need to
re design it … a live floating window of story board like readers reading the market … the tool is not puting all the
pieces together"). Nothing is built. No TapeMap module was changed.
**Mockup:** `storyboard-mockup-2026-11-30.html` (same folder, light, the float's real 440 px width, today's real story).
**Sources:** three read-only code surveys (the Jarvis brain, the float window, every other reader) and today's own logs.
**Earlier reviews:** `docs/kahani/review/JARVIS-REVIEW-2026-10-31.md` (senses 8, judgement 4, the word flickers) and
`docs/jarvis-panel/fable-2026-11-15/FABLE-JARVIS-REVIEW-2026-11-15.md`. This note adds the cause and a design.

## 1. What is wrong, in one paragraph

The senses are good and the data is all there. What is missing is one place that puts the pieces together. About twenty
modules each give a verdict, nine of them produce their own "day word", and nothing compares them. The float window
re-writes itself from those verdicts every 10 seconds, so she is shown the pieces arguing, minute by minute, instead of
the story they add up to. The blind reader did well today because it did the one thing the tool does not: it carried a
story forward and changed it only when the story changed.

## 2. The evidence

### 2a. The window changes almost every minute [M] (NIFTY, 30 Nov, 384 Jarvis rows)

| On the box | Changes today |
|---|---|
| The word (TREND ▲ / RANGE) | 3 |
| The state under it (HOLD / WATCH / PALAT? …) | 71 |
| The action line | 25 |
| The with / against count | 223 |
| Anything at all | 307 of 383 minutes |
| Messages written | 143 (NIFTY 52) |
| Leg line "thak raha" / "jaari" | 14 lines, 13 contradict the line before |

The day's real story had about eleven chapters (§5).

### 2b. The noise comes from the "how fast" pieces [M]

| Piece in the count | Flips today | Kind |
|---|---|---|
| speed | 163 | how fast |
| wf7 | 82 | writers, but read per minute |
| all3 | 73 | index sync over 5 minutes |
| trapped · wall ahead · answer · sides · futures OI | 34 · 30 · 28 · 22 · 20 | who is forced |

The count is recomputed from scratch every minute with no smoothing (`jarvis.py:1688`). The pieces that say who is
forced barely move; the fast ones drag the number.

### 2c. Nothing puts the pieces together (code survey)

- **No arbitration.** Apart from `voice.py` inside a trade, no function takes several verdicts and resolves them.
  `messages.py` only puts lines side by side.
- **Nine day words.** `read.py:560` (TREND/LEAN/RANGE/WAIT), `onesided.py:140` (TREND/PIN/CHOP/MIXED), `mstate.py`
  (TREND ▲/▼ / RANGE), `engine.py:321` (AMPLIFIED-UP …), `engine.py:1141` (GO / STAND ASIDE), `regime.py`, `legs.py`,
  `daybook.py:635`, and the raw day type. Different time bases, different inputs. At 13:00 today three of them said
  MIXED, TREND ▲ and AMPLIFIED-UP at the same minute.
- **The plan reads none of it.** `execute.py` decides from 1-min candles alone. Nothing stops it arming a SELL while
  the word is TREND ▲ (`server.py:5049` says the plan sits "beside Jarvis's word, never the word"). It does not use the
  writers, the day type, the first-15 range, the other indices, or how earlier stops came. Its one trend skip is a
  clock: VWAP untouched 120 minutes (`execute.py:179`).
- **Three zone reads for one signal.** The plan's trigger, the decode card (4 pieces, `decode.py:594`) and the
  market-state card (5 different signs, `mstate.py:493`). That is why today's 12:15 sell was "3 of 4" in the message and
  "SKIP 0 of 5" in the state row.
- **Her own reads are computed but never decide.** First-15 acceptance exists (`daybook.py:581`, on 3-min closes, not
  her whole 15-min candle). Yesterday's value area exists (`prints.profile`, `daybook.py:573`). Index sync exists in
  four places. All are shown on some line somewhere; none gates anything.

### 2d. The float window (code survey)

- Every block except the message list is replaced in place on a 10-second poll (`ui-v2/src/pro/Float.tsx`).
- The message list is appended, but shows only the newest 10 lines, has no rate limit, and writes a new line each time
  a reading flips back.
- There is no story in the float. Story code exists elsewhere: `daybook.story` (chapters), `daybook.dayread` and
  `dayread_changes` ("changed since"), `story.chapters`, the AAJ KI KAHANI table on the Record tab, and an LLM voice
  hook on a word change (`jarvis_voice.py`).

## 3. The design: a storyboard, not a dashboard

### 3a. Three rules

1. **Chapters, not candles.** A line is written only when the story changes. A minute passing is never a reason.
2. **One brain, one voice.** The story is computed once on the server and every screen renders it verbatim, the way
   `voice.py` already does inside a trade. The plan's ticket reads the same story.
3. **Code reads, the model only words it.** (Her 23 Nov rule.) Chapters are found by code from measured events. A
   model may word the reasoning, in shadow first.

### 3b. What counts as a chapter (her reading's own vocabulary)

| Event | Measured from | Already in the tool |
|---|---|---|
| Who is forced changes: a key strike's writers flip between building and leaving; the trapped side flips | option OI by strike | `fronts` states, `frame.trapped` |
| A level is decided: the first-15 range held or broken by a whole 15-min candle; VWAP lost or reclaimed on a 3-min close; yesterday's value edge tested and held; the day's extreme taken | candles, bands, profile | partly (`daybook.map_at`; her 15-min rule is not coded) |
| A big push and its answer: effort came, and the wall broke or held | Dext delta, OI within minutes | `handshake` |
| A plan signal, with the story's take or skip | the plan | `execute` (signal only) |
| In a trade: my side or the other side changes; the exit line is met | futures OI, delta, writers | `voice.py`, `trade_lane` |

Everything else (speed, the per-minute count, leg "thak raha / jaari") never writes a line. It only moves a meter.

### 3c. The window, top to bottom (440 px, light)

| Zone | What it holds | When it changes |
|---|---|---|
| **THE STORY NOW** (pinned) | One sentence: who is being paid, who is trapped, since when. Under it: "wrong if …", the line named in advance | Only at a chapter |
| **TWO METERS** | BUYERS / SELLERS before a trade, MY SIDE / OTHER SIDE inside one. Bars, not numbers | Bars move; no text to re-read |
| **CHAPTERS** | Timestamped, newest on top, each one line of what happened and one of what it means, with evidence chips | Appended. Never rewritten. New since her last look is bold |
| **THE SIGNAL / THE TRADE** (only when there is one) | At a signal: TAKE or SKIP with her reasons. In a trade: the voice word, the two meters, and the exit line named in advance | At a signal; in a trade, when a side changes |

Retired from the float: the per-index NOW rows, the leg "thak raha / jaari" lines, the x-of-8 count as a number, and
the state word under the word. They stay in the logs.

### 3e. Real time: the EVENT layer (added on her question, 30 Nov evening)

Her words: "i want something real time or read on every thing significant happens like a huge delta on some side or call
or put writing or closing". The first draft above was too quiet and too tied to her setup's vocabulary. Corrected:

**Two layers, both driven by events, neither by the clock.**
- **EVENT**: written within the minute something significant happens. One line of what happened, one of what it means.
- **CHAPTER**: the headline sentence. It changes only when events have changed who is trapped or who is being paid.
Between events the window is silent. That is how it can be real time and still not change with every candle.

**What an event is, from first principles.** Every significant thing is one of four acts, and each is read with the
same four questions (who did it · who took the other side · did price respond · who is now under water, and where):

| Act | What it is | Data |
|---|---|---|
| EFFORT | Someone hits in size: a huge delta minute, a big single print | Dext delta and footprint |
| COMMITMENT | Someone opens size: calls or puts written, futures OI rising | option OI by strike, option order flow (`optflow`), futures OI |
| SURRENDER | Someone closes size: writers unwinding, futures OI falling with the move | the same |
| RESULT | Price moved for the effort, or did not (absorbed), or moved with no effort (vacuum) | price against the effort, at which level |

**Significant = far from this day's own normal**, never a fixed number and never a clock: a minute's delta or volume
against the day's running normal (`handshake` already says "push ×3.5 its normal"), a strike's OI change against that
strike's own pace, a print against the day's prints.

**Today's events the first draft would have missed [M] (NIFTY fut):**

| Time | Act | What happened | The read |
|---|---|---|---|
| 10:48 | EFFORT, no RESULT | 13,325 sold in one print at 25,916f; low after it 25,909f; futures OI +12K | A fresh seller, absorbed. Now trapped. |
| 11:14 | EFFORT + SURRENDER | +18,980 delta in a minute, futures OI down | Shorts covering under the high |
| 12:02 | EFFORT + SURRENDER | +28,210 delta, a 20,150 print, futures OI −8K | Shorts' stops |
| 12:04–12:05 | COMMITMENT fails | −22K delta, futures OI +14K, price only −10 | Fresh shorts, absorbed |
| 12:09–12:12 | SURRENDER | Calls −85.9L in three minutes | Call writers running |
| 13:15 | EFFORT + RESULT | +36,855 delta, biggest minute since the open, new high | Buyers still paying up, and getting price |

**Data the first draft did not use, to be brought in:**

| Data | First-principles question it answers | In the tool |
|---|---|---|
| Option order flow by strike | Are writers opening or covering, by aggression, not only by OI | `optflow/` |
| Premium: straddle, IV, VIX | Is the move being bought or sold in premium | `mstate.gauges` votes |
| Book depth and effort per point | How much effort each point of price cost | `effort.py`, the book files |
| Big single prints | Who came in size at one price | the decoder (no NIFTY rows on 30 Nov: a gap to fix) |
| Yesterday's profile | Where yesterday's positions sit | `prints.profile` (numbers wrong on Dext rows) |

Already detected today by the tool, only never read together: pushes and the wall's answer (`handshake`, 13 lines
today) and writers leaving at a strike ("likhne wale bhage").

### 3f. On the chart itself (added on her word, 30 Nov evening)

Her words: "cant we lable the chart direct some how highlighting the candle itself and maybe a bubble with the read and
bubble colors … buyers were strong we can give green shade a red for sellers and no action so neutral … when i have to
read i have to match with chart i want it on the chart beautifully labled like people do with diagrams in science class".
This is her standing 27–28 Oct direction (the read lives ON the chart; the Jarvis bubble on the Trade tab chart of her
own tool, `ui-v2` with lightweight-charts, design `docs/kahani/review/mockup/jarvis2.html`). What is new is the content
and the look:

- **The candle is highlighted** where an event happened, in the colour of who won it.
- **A bubble with a leader line** names it, like a labelled diagram: one bold line of what happened, one of the read.
- **Colour = who won that moment:** green buyers, red sellers, grey nothing decided. A plan signal is a dashed white
  bubble with TAKE or SKIP. A chapter has a heavier edge.
- **The same events feed the chart and the float.** One brain: the chart shows where, the float shows the story so far.
- **Clutter:** two views in the mockup (chapters and signals / everything). Live, her 27 Oct rule applies: only the
  newest reads keep a bubble; older ones shrink to a dot on the candle and open on hover.

- **All three indices on ONE canvas. LOOK APPROVED by her, 1 Dec ("Yes, this look").** She rejected stacked panels
  ("quite crammed up plot them together on one canvas"). NIFTY is the candles; SENSEX and BANKNIFTY are two coloured
  lines over them, each drawn by its percent move from its own open, so equal moves sit at equal height. Each line
  carries three dots: its morning top, its pullback low and its first new day high. On 30 Nov [M, bar-open
  times]: tops 09:33 / 09:36 / 09:36, lows all on the 10:06 bar, new highs SENSEX 11:12, NIFTY 12:00, BANKNIFTY 12:48.

Mockup: `chart-read-mockup-2026-11-30.html` (today's real 3-min candles, VWAP and bands to 13:45; labels typed by hand).
It belongs on her own Trade tab chart, where the tool draws every pixel. Drawing on the Dext or broker chart from an
extension has to guess the price scale from the axis labels (the 13 Nov Dext decoder review found that fragile).

### 3d. Her standing rules, kept

Light only · levels tagged fut or spot · Hinglish chips for symbols · no raw lots in the box (meters) · tool, not
essay (a chapter is two short lines, never a paragraph) · no hit rate or confidence number · "could not check" is
said, never hidden · advisory only, no order path.

## 4. How it uses what exists (surgical, not a rewrite)

**The base is her approved 23 Nov day read, made live in the float.** That read is built and committed (`daybook.dayread`,
`dayread_changes`, the DAY STORY button; specs `docs/superpowers/specs/2026-11-23-day-read-design.md` and
`2026-11-23-day-story-button-design.md`). It already gives chapters, what they say together, where it stands and what
would change it, with her merge rule (a story row that sets a new day high or low in its own direction is a MOVE; the
rows between two moves are one INSIDE chapter). Today it lives on the Jarvis page and only when she asks. The storyboard
float shows the same read all the time and adds a chapter only when one is born. What this note ADDS to it, and what
needs her word, is §3b's wider event list (writers flipping, a level decided, a signal's take or skip, the two in-trade
questions) and the signal / trade block. Build from that plan; do not redesign it.

| Need | Reuse |
|---|---|
| Chapters | `daybook.story` and `story.chapters` already build chapters; they need the event list of §3b |
| "Changed since" | `daybook.dayread_changes`; the float's stream already bolds new lines and remembers "seen" |
| Who is forced | `fronts` (BUILDING / STALLED / UNWINDING), `frame.trapped`, `handshake` |
| One voice | `voice.py`'s pattern: computed once in the server, rendered verbatim on every face |
| The model's wording | `jarvis_voice.py` already calls a model on a change, with a daily cap |

New code is small: one server function that turns events into the story state and chapters, her first-15 rule as a
15-minute candle, and a new layout for `Float.tsx`. The senses are not touched.

## 5. Today, as the storyboard would have told it [M] (NIFTY fut)

| Time | Chapter | What it means |
|---|---|---|
| 09:15 | Gap up 91, open on Friday's POC 25,790. +290K delta in 15 min, OI down in minute one | Friday's shorts are covering |
| 09:35 | High 25,968; three tries fail; all three indices top together | The squeeze has stalled |
| 09:48 | SELL signal · TAKE | First signal of the day; first-15 not cleanly broken |
| 10:03 | VWAP lost. 25,800 PE writers cover 36L of 149L. Futures OI flat | A release, not an attack: no fresh shorts |
| 10:06 | Low 25,840 holds on Friday's value top. Biggest effort of the fall, no break | Sellers could not break; weak buyers shaken out |
| 10:18 | VWAP reclaimed | In the trade: my side flat, other side back. Exit line met, about +35 |
| 10:51 | 25,800 PE past its morning peak; 25,800 CE unwinding | The trap has flipped to the call writers |
| 11:30 | A whole 15-min candle above the first-15 high | Buyers hold the first-15 range: no fades from above |
| 12:01 | Break of 25,968 on 60K volume; shorts' stops | Call writers at 25,900 and 26,000 running |
| 12:15 | SELL signal · SKIP | First-15 held · earlier sell stopped slowly · puts building, calls leaving |
| 12:57 | SELL signal · SKIP | Same, and no trapped buyers at the high |

Eleven chapters. The story sentence at the top would have changed five times.

## 6. Order to build, each step useful alone

1. **The story state on the server**, display only, logged every time it changes, so each day's chapters can be read
   back after the close. (Her 23 Nov lesson stands: a read is not scored against what price did next.)
2. **The float in the new layout**, fed by step 1. The old float stays one click away until she says otherwise.
3. **The plan's ticket shows the story's take or skip** beside its own. No rule in the plan changes yet.
4. **The reader in shadow**: at each chapter, a model words the reasoning; logged, shown only on request at first.
5. Only after forward days: decide whether the story's skip replaces the 120-minute clock.

## 7. Open, hers to decide

- The wording of the chips (I used the tool's own Hinglish in the mockup).
- Whether the chapters list shows one index at a time or all three in one stream.
- Whether the old count stays visible anywhere on the float.
- The three plain bugs found on the way are separate from this design: the 12:15 count mismatch explained in §2c, the
  day word disagreement, and the value-area numbers from `prints.profile` on Dext rows (NOTEPAD A477).
