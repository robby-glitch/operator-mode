# STRENGTH meter — definition v2 (shadow)

Written 12 Nov 2026, 06:15, **before v2 was run on any day**. Her word: "Yes, write v2" (NOTEPAD A286). v1
(`STRENGTH-METER-DEFINITION.md`) failed its own test: it read the last candle, so it moved at 118 of 125 closes. v2 is a
new definition, not an edit of v1.

Status: **shadow, display only, mockup only.** It never says buy, sell, hold or exit. It is not a hit rate, a win rate
or a confidence score (rule 4).

## 1. The one change from v1

**Every family that read one bar now reads THE WINDOW: the last 8 closed 5-minute bars = 40 minutes**, the window her
READ ranks use (`rank.WIN`). Before 09:55 the window is the bars since the open (1 to 7 bars), ranked against the same
first bars of her past days, so the read starts at 09:20 and says how many bars it holds.

Rank tables are built from the Dext days on disk only (her standing order of 11 Nov: every delta read takes Dext). A
rank is the share of past windows, in the same part of the day (`rank.PARTS`), whose value was no larger. A table with
fewer than 15 past windows is "not read" (the §5e floor).

## 2. The number

`STRENGTH(side)`, 0–100, for buyers (▲) and for sellers (▼): the **plain average** of the families read, equal say, no
weight to tune. An unread family is left out and named. Shown rounded to the nearest 10. Read at each 3-minute close,
shown from the next minute.

## 3. The five families

| # | Family | Read over the window | Score for a side |
|---|---|---|---|
| F1 | **Futures flow** [M] | Net Dext delta of the window, in lots, and the futures price change over the window. | The side of the net delta gets the **rank of the abs net delta**, **only if price moved the same way over the window** (effort that got a result). Otherwise 0. The other side gets 0. A window with a Dext minute missing is not read. |
| F2 | **Futures positions** [M] | Futures OI change over the window, in lots, and the price change over the window. | OI **rose** and price went to a side: that side gets the **rank of the abs OI change**. OI fell (exit or covering): 0 for both. |
| F3 | **Writers** [G] | Unchanged from v1: the §1d front on each side and its signed state at the close. | For ▼: call front BUILDING 100, STALLED 50, UNWINDING 0; put front UNWINDING 100, STALLED 50, BUILDING 0; the average. For ▲ the mirror. |
| F4 | **Option flow** [G] | The option-flow closes inside the window (`optladder`): its settled word and lean (its own two-closes rule) at the last close, and its cover rule at any close of the window. | 100 if writers ran on that side at any close of the window (put writers covering = ▼, call writers covering = ▲), or the settled word is UP FUEL / DOWN FUEL for that side; 50 if the settled lean is that side; else 0. A last close of "OI?" = not read. |
| F5 | **All three indices** [G] | The price change over the window on NIFTY futures, BANKNIFTY spot, SENSEX spot. | The share of the indices read that moved to that side, × 100. |

New numbers in v2: none beyond v1's grade scales, the rounding (now 10), and the 15-window floor (from §5e).

## 4. The word

The word is **sticky**: it comes from the last time each side's shown number changed, not from this close against the
last. For the side in play (her trade's side in HOLD mode; otherwise the side with the larger number; a tie keeps the
side it had):

- **TURNING**: the other side's number is larger than hers.
- **CONTESTED**: the other side's number rose at its most recent change, and that rise came after her side's most
  recent rise.
- **BUILDING**: her number rose at its most recent change.
- **RESTING**: her number fell at its most recent change.
- **STEADY**: her number has not changed since the first read.

The first that applies, in that order.

## 5. The pass bar, stated before the run

For each day run:

1. **The word changes no more often than that day's count of PUSH bars plus confirmed swings** (the events the tool
   itself recognises: `hold2` pushes and the frame's pivots). A word that changes more often than the market's own
   events is noise.
2. **The v1 failure case:** on the 09:48 SELL of 11 Nov at 11:50, the worst minute of a pullback where nothing was
   broken, the word for the sellers is not TURNING. (One case; passing it proves little, failing it disqualifies.)

Also reported, with no bar: how many times the shown number moved, and how many closes had a family unread.

Days to be run: the sessions that have option flow and a frame the server can replay (5, 6, 9 and 11 Nov, as many as
load). Nothing about profit, entries or exits is measured.

## 6. Known limits, stated before the run

1. A 40-minute window is slow: it will be late at a sharp turn. That is the price of not twitching.
2. The rank tables hold about 26 Dext days; the first-bars tables (before 09:55) hold one window per past day.
3. F4 has under 10 days of history and is graded, not ranked. F5 has no size, only direction.
4. Strength is usually highest near the end of a move. The meter describes; it does not call a top.
5. BANKNIFTY and SENSEX are spot in the replay frame.
6. A change to this definition is v3 with its own date, not an edit.

## 7. Result of the shadow run (12 Nov 2026, 10:40) — v2 FAILS its pass bar

Run exactly as written (`build_jarvis3.py` `meter2_layer` / `meter_words` / `meter2_stats`), at low priority in market
hours, on the two sessions whose frames were on disk. 5 and 6 Nov need a replay from the live server and wait for a close.

| Day | The word changed | The day's events (pushes + swings) | Bar 1 | The shown numbers moved | v1, for scale |
|---|---|---|---|---|---|
| 11 Nov | 28 times | 19 (9 + 10) | FAIL | 45 times | word 85, numbers 118 |
| 9 Nov | 39 times | 18 (6 + 12) | FAIL | 68 times | word 79, numbers 118 |

**Bar 2 FAILS:** on the 09:48 SELL of 11 Nov the sellers' word at 11:50 is TURNING (sellers 10, buyers 30). It read
TURNING at 31 of the trade's 82 closes.

What the numbers did show on that SELL [M] (her side / other side at each change of the word): 09:59 60/10 · 10:11
60/10 · 10:41 20/30 · 10:50 10/30 · 11:35 10/30 · 11:50 10/30 · 12:14 60/10 · 12:53 80/10 · 13:26 60/10 · 13:53 80/10.
In the pushes the sellers read 60–80 against 10–20. In the two-hour drift between them BOTH sides read 30 or less.

**Reading of the failure, not a fix:** the window made the numbers three times calmer than v1 and they separate the
pushes from the drift. The WORD fails: "the other side's number is larger" calls a 30-against-10 drift a turn, when
neither side is doing anything. v2 is not to be tuned. It stays behind the "Strength %" switch on the mockup so she can
see it. A v3 would need its own definition and her word.
