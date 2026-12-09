# Trade grade, in-trade strength and day shapes — design (15 Nov 2026)

Her ask (15 Nov): a 1–10 number on every zone signal (good / average / skip), that keeps updating in the trade so she can
hold the good ones longer; what a good trade looks like; and her belief that days on her VWAP-band chart form repeating
shapes an AI could find by looking at every day's chart. Her word on the plan: "Yes, go" (chart study first, 60 days).

## What the data already says (the limits this design respects)

- Before entry, winners and losers form alike (FABLE-WIN-LOSS-FORMATION). Only DEEP (extreme ≥ 2.33σ) and futures-OI
  covering (A359, a candidate) separate them. A pre-entry grade has about three honest levels, not ten.
- The split shows 3–15 min after entry: inside 1σ, at VWAP by 30 min, VWAP flattening (both years, both sides).
- No early exit has beaten her stop. The in-trade read exists to HOLD LONGER, never to exit early.
- STRENGTH v1 and v2 failed by changing every candle (no-raw-numbers memory, A286–A289). The in-trade read measures the
  move and changes only on events.
- Words: GRADE (before entry) and STRENGTH (in the trade). Never "confidence", "chance" or a rate (CLAUDE.md rule 4;
  her 12 Nov "I want a %" is honoured as a strength number, not as odds).

## Part 3 first — day shapes (the pilot)

1. Draw 60 days from P1 only (27 Sep 2024 – 31 Aug 2025; seed fixed), NIFTY futures 3-min candles with her VWAP and
   ±1/2/3σ bands (`ruler.bands`), the 2σ→3σ zones shaded, light background. Two cuts per day: **to 11:00** (what she could
   see live) and **full day**. No date, no signals, no outcome on any chart. Each chart gets a random ID; a second copy of
   the same 60 gets different random IDs and order (set B). The ID → day key is kept apart from the charts.
2. Agent A (fresh, blind) looks at set A's 11:00 charts and names at most 6 shapes, each with a one-line definition a
   trader could apply by eye, then labels every chart.
3. Agent B (fresh, blind, never sees A's labels) labels set B with A's definitions.
4. **Pilot pass bar, fixed now:** A and B agree on at least 48 of the 60 days, and every shape kept has at least 5 days.
   If it fails, the shapes are not stable enough to test and the study stops there, said plainly.
5. If it passes: label all ~500 days the same way (11:00 cut), then test which shapes change her signals' results —
   designed on P1, checked on P2 and P3, each signal alone and on the whole path with a random control. A shape that pays
   in all three periods becomes a tick in the grade. The full-day charts become her picture book: best and worst trades on
   their charts, side by side.

## Part 1 — trade grade (before entry)

A checklist, not a fitted model: each tick is a check that held on two years by itself (DEEP; futures covering; her TREND
and LEG checks; a day shape from Part 3 if one passes). GRADE = the ticks, mapped to 1–10 only if higher grades pay more
in all three periods; otherwise three levels (skip / normal / size up). The ticket shows the ticks behind the number.

## Part 2 — in-trade strength

Read at each 3-min close from the after-entry signs that held in both years (her side of entry at 3/9/15 min, back inside
1σ, VWAP reached by 30 min, VWAP slope flattening, bands not widening; Dext and writers where recorded). Shown as one word
(BUILDING / HOLDING / FADING) with a number; the word changes only on an event. Pass bar: holding longer while it reads
BUILDING beats her current trail on the whole path in all three periods, random control beaten, and the word changes no
more often than the day's confirmed swings.

## Not in scope

No live build, no ticket change and no size change until each part passes and she says so. Nothing is committed without her word.
