# The Dext decoder: what it does, why it looks messy, what to change

13 Nov 2026, 15:15–15:50. Read-only: nothing in the extension or the live tool was changed.
Her words: "first see evevrything it does and quite messy … i zoom in or zoom it changes … the right side panel … its
just full of word … check as market start falling from our trigger who is exactly started running its and its speed …
when speed increase it means there can a short covering in options … the effect of the down move . so think it through".

The extension: `C:\Users\kaam\Desktop\dext extension\dext-decoder\dext-decoder\` (Chrome, v0.9.2, last changed 1 Nov).
It reads Dext's own feed in the chart frame, asks TapeMap for the Jarvis card every 15 s, draws on a canvas laid over
the price pane (`lib/overlay.js`), and fills the side panel (`lib/panel-render.js`, `lib/view.js`, `lib/jarvis.js`).

---

## 1. What it does today [M, from the code]

**On the chart: about 20 kinds of mark, 4 switches.**

| Family | Marks | Switch today |
| --- | --- | --- |
| Footprint reads (the decoder) | B big print · I initiative · A pressure / absorbed · S stack · U unfinished · X exhaustion · C CVD ulta · P trap; a coloured ring when live; a word chip | none (only the master switch) |
| The extension's option lines | CE wall · PE wall · flip · move + · move − | `optLevels` |
| Fit check | our VWAP as a dashed line with a chip "fit check · VWAP ours" | `fitCheck` |
| Jarvis layer | PALAT? line (0.35 back) · PALAT line (half back) · wall ahead · wall behind · leg origin / extreme ticks · push arrows · grey NAHI ticks · push chips · the CAN'T SEE banner | `jarvis` |
| Everything | | `overlay` |

**Her own setup is not drawn at all:** no band touch, no trigger, no stop, no try number.

**In the side panel: 30 blocks, 400 to 600 words with the details closed.** In order: header (3 lines) · health lines ·
the big word · WITH / AGAINST count · the leg sentence · the PALAT block with every ✗ / ✓ / note / missing line · how
much · where · buyer · seller · galat agar · no trade · day · record · VOICE · last 5 pushes · the red missing block ·
BRIEF · footnote · the flow strip · tiles · the strike ladder (13 rows) and its legend · the straddle line · alerts ·
details (another 150 to 300 words when open).

**Said twice or more (13 facts):** the PALAT prices (chart and "galat agar") · the walls (chart, ladder tags, count,
"where"; from two different definitions that can disagree) · every push (arrow, chip, panel row, and the answer twice
inside the row: "TOOT" + "toota") · the word (big word, chip, record, how much) · leg origin and extreme · futures OI
(strip, tile, details) · the self-check · the straddle · the flip · the move band · every decoder event (glyph, chip,
flow line, log, alert) · the day type · what is missing.

---

## 2. Why the marks change when you zoom

1. **By design the words move.** Only 6 marks get words, chosen again at every zoom from whatever is on screen (lit,
   at a level, biggest, newest; `overlay.js:216–222`). Each chip is then placed again around the bars (above, below,
   right, left, four deep; `:330–336`), and words from the last 10 minutes jump to the right gutter. The glyph's size
   follows the bar width and its letter disappears under 10 px bars (`:208`). So the same chart reads differently at
   every zoom. [M, code]
2. **The scale is guessed from the axis labels, not taken from the chart.** The extension cannot see Dext's scale. It
   catches the price and time labels as Dext paints them and fits a line through them, ten times a second
   (`feed-hook.js:140–224`, `overlay.js:42–116`). It trails the chart during a zoom, and it blanks when the fit is not
   trusted. The extension's own notes say this was "never watched live" at several zooms. [M, code; not watched live by
   me: I did not drive the broker tab, the chart has one-click BUY / SELL buttons]
3. **A confirmed bug, in her second screenshot.** With the CVD pane filling the chart, the "price" fit accepted the CVD
   axis, because −240,000 … 60,000 contains 25,000 (`overlay.js:64`). Every mark was then drawn at its price on the CVD
   scale: one flat row near +25,000. The times are right, the heights mean nothing. [M]

A possible root fix, unverified: Dext's chart looks like the TradingView charting library. If the page exposes it, the
chart itself can place the marks and they cannot drift. This needs one short probe on the live page.

---

## 3. 13 Nov after the 10:54 SELL: who moved, in order, and how fast [M]

Trigger 25,250.5f (high 25,286f at 10:48; VWAP last touched 09:32, 84 minutes before). OI in lakh from the chain,
words from the option ladder, delta from Dext in lots per 3-min bar.

| When | Price | Who moved | Speed |
| --- | --- | --- | --- |
| 10:48–10:54 the top | 25,279 → 25,250 | Call buyers dump 25,200 / 25,300 CE (10:51); call writers write (10:48, 10:54) | 3 to 5L a bar |
| 11:00–11:09 | 25,238 → 25,206 | **Call writers press first:** WRITE at 25,200 CE (+6L at 11:00), then at three strikes (+13L at 11:09) | her side, 6 to 15 minutes after the trigger |
| 11:12–11:45 | 25,204 → 25,177 | **Put writers defend:** +15L new puts at 25,200 / 25,150 / 25,100 (11:12). A −201 lot sell bar moved price +3 (11:15) | the other side adding against the move |
| 11:48–12:06 | 25,177 → 25,146 | **The floor leaves:** 25,200 PE cut six bars in a row (COVER / DUMP) | about 7L a bar |
| 12:09–12:21 | 25,146 → 25,115 | **The run:** puts 25,200 / 25,150 / 25,100 cut 86L in five bars; 25,200 PE 133L → 93L | 14 to 40L a bar: two to five times faster. Book hole 12:08:55–12:17:38, so who it was is unread there |
| 12:21–14:00 | 25,115–25,180 box | 25,100 PE rebuilt +26L; call writers still adding (25,100 CE 69L → 90L) | slow. First real buying: +167 lots at 12:27 |
| 14:03–14:18 | 25,125 → 25,083 | Futures sellers: −256, then **−762 lots, the biggest sell bar since the open** | the low came 5 pts above the tool's d2: no BUY arm |
| 14:21–14:36 | 25,083 → 25,165 | **Futures shorts cover:** buy delta +158, +79, +360, +260, +245 with futures OI falling every bar; put longs dump; call writers cover (25,200 CE 159L → 122L by 15:15) | fast |

What the order says:

- At the trigger the other side (put writers) had not moved. They **added** for the next 50 minutes. The first to act
  with her were her own side's writers.
- The other side started leaving at +54 minutes with the trade +74. It **ran** at +75 minutes with the trade +104, and
  the run was the last 30 points of that leg. Then a box for 100 minutes, then 32 points more.
- While the fall ran (10:57–12:15), no bounce bar was bought with more than +59 lots. The sell bars were −167 to −379.

---

## 4. The same question on the 31 turns of the record [M, 30 Sep–12 Nov]

The other side = the writers at the five strikes around her entry (put writers under a sell, call writers over a buy).

- **Their fastest 3-min cut** came a median 33 minutes after the entry and 21 minutes before the best point, with 76
  points made and **54 still to come**. It sat in the later part of the run on 20 of 31, in the last 15 minutes on 14,
  in the first 15 minutes on 7. On six turns more than 120 points came after it (1 Oct twice, 21 Oct, 28 Oct, 5 Nov,
  11 Nov).
- **The first speed-up a live screen could show** (a cut at least twice their fastest since the entry, trade in profit):
  16 of 31 turns had one against 6 of 62 other triggers. 64 points were made by then, 59 more came, the best point was
  42 minutes later. Most of the 62 ended before there were enough bars to show one, so this confirms a trade that is
  already working; it does not find one.
- **30 minutes in:** other side still adding against her, 11 turns, 161 points still to come; already cutting, 19 turns,
  91 to come.

So, in her words: the speed-up is the effect of the move, and it does say she is in the right trade. It is not the
end: about as much came after it as before it. The most was left when the other side was still sitting in.

Four stages, in the order they come:

| Stage | What the other side is doing | What it means for the hold |
| --- | --- | --- |
| FUEL IN | still adding against the move | they are trapped; the most is left |
| LEAVING | cutting, steady | the move is being paid for; hold |
| RUNNING | cutting at twice their fastest so far | right trade, confirmed late; trail, do not add |
| RE-LOADING | adding again, or her own side booking | a pause or a box; the stop decides |

**Correction after building the mockup (16:15, NOTEPAD A311).** "Twice their fastest" is too brittle to draw. With the
five strikes around her entry (25,100–25,300) the 13 Nov pace built in steps (14 → 28 → 38 → 50 → 57L per 9 minutes)
and never doubled; the "two to five times faster" in section 3 is single 3-min bars on a set one strike lower. The
mockup therefore uses: FUEL IN until they are 4 % of what they held at her entry (at least 3L, `palat.py`'s cut) under
their peak; LEAVING after; RE-LOADING once the same size back over their low; RUNNING while leaving at a new fastest
9-minute pace. On 13 Nov that reads FUEL IN 10:57 → LEAVING 11:51 → RUNNING 12:06 → LEAVING 12:24 → RE-LOADING 12:45 →
LEAVING 14:09. This rule is **untested on the record**. The mockup: `DEXT-MOCKUP-2026-11-13.html`, built by
`build_dext_mockup.py`.

---

## 5. CVD: what it showed today, and what the record says

- The day's CVD high (+291 lots) was the 10:45 bar, the same bar as the highest close. It did not turn first.
  The record agrees: delta moves with price in the same bar on every one of 21 sessions, and CVD divergence at highs
  read the wrong way round in the 291-variant audit (`oi-lab`).
- Where CVD adds something price does not show: **the size of each bar against what it moved.** Today the bounces were
  thin and the drops were heavy (hold); the first heavy bounce started the box (12:27); the day's biggest sell bar made
  the low and was bought at once with futures OI falling (14:18–14:36).
- Two heavy sell bars moved nothing mid-fall (11:15, 11:54) and price still went 60 to 90 lower. A big bar that does
  not move price is not the bottom by itself. The low had three things together: the biggest bar, a new low, and the
  next bars bought with OI falling.

---

## 6. Proposal (nothing built; each step needs her word)

**The chart**

1. Her setup first: the band touch, the trigger with its try number, her stop beyond the high / low in the band, VWAP
   and the far band as places.
2. A RUNNING band: the bars shaded while the other side runs, named ("PUT WRITERS RUNNING"). A FUEL IN tag while they
   still add. The 2× comes from the convention she already uses for effort (`effort.HI`).
3. Words that stay put: a chip belongs to its mark and sits in the same place at every zoom. Chips only for the swing
   in play; older marks keep their glyph. No "6 words by rank".
4. Placement: probe for the chart's own scale; refuse an axis that is not price; hide the layer while the scale is
   moving and redraw when it settles.
5. On a CVD or delta pane, draw a time lane on purpose: the trigger, the top, the bottom and the running band as thin
   vertical markers. That is what she liked in the second screenshot, without the false heights.
6. One switch per family. No mark is deleted. Off by default: the fit-check line, the PALAT? line, the move lines, the
   grey ticks.

**The panel: one screen, about 70 words, three tabs**

NOW tab, top to bottom:

1. Header, one line, with one health dot.
2. The state word, one line.
3. YOUR ZONE: trigger · her stop · try · minutes since VWAP was touched. The card, the gate and the band read as small
   grey facts, no verdict.
4. WHO IS MOVING: four rows (her side's writers · the other side's writers · the option buyers · futures), each a
   word and a speed bar, and the stage word above them.
5. IN TRADE: points now and best · the hold voice · BOOK / TRAIL TIGHT (kept) · wrong only if.
6. CVD: a small line and four words (bounces thin / bounce bought / biggest bar).
7. The last five events, one line each, the answer said once.
8. Missing: one chip with a count.

LADDER tab: the strike ladder. LOG tab: everything else that is on the panel today.

**Order**

1. A mockup of the panel and the chart marks on 12 and 13 Nov. No live change.
2. Extension only (no server change, no restart): placement, stable words, switches, defaults.
3. TapeMap (after a close, her restart): the WHO block and the zone fields in the Jarvis card; fix the ladder's "OI?"
   holes; log the stage at every trigger and every stage change so it is judged forward.
4. The NOW tab.

---

## 7. Limits

- Zoom causes 1 and 2 are read from the code, not watched live. Cause 3 is confirmed from her screenshot.
- The order of who moved is one day. The stage table rests on 31 turns, with the selection problem named in section 4.
- The fastest piece of today's run fell inside a book hole.
- The option ladder's words trail futures by two to four minutes and its buyer / seller side is not re-checked.
- Today's turn came 84 minutes after VWAP was last touched: between the turns' usual 21 and the others' 60.
