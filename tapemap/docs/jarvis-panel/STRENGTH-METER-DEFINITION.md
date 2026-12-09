# STRENGTH meter — definition v1 (shadow)

Written 12 Nov 2026, 05:20, **before the meter was run on any day**. Her order: "strength meter or percentage … that can
tell me that market is actually getting strong on that side till the time is not stalling or any change on the other
side", then "I want a %", then "Yes, go ahead" (NOTEPAD A286).

Status: **shadow, display only, mockup only.** It never says buy, sell, hold or exit. The exit stays a trade through
her line. It is not a hit rate, a win rate or a confidence score (rule 4): it describes the evidence now.

## 1. What the number is

`STRENGTH(side)`, 0–100, one number for the buyers (▲) and one for the sellers (▼): how hard the evidence is pushing on
that side at the last 3-minute close, each kind of evidence measured against its own normal.

It is the **plain average** of the families that could be read. Every family has an equal say; there is no weight to
tune. A family that could not be read is left out of the average and named ("of 4 read"). It is never counted as zero.

The number is shown rounded to the nearest 5.

## 2. When it is read

At every 3-minute close from 09:17 (her 3-minute bars). A read made at a close is shown from the next minute. Nothing
inside an open bar moves it.

## 3. The five families

Each gives a score for ▲ and a score for ▼. [M] = from a rank against her recorded days. [G] = three grades from a
signed state, because no rank table exists for it.

| # | Family | Read | Score for a side |
|---|---|---|---|
| F1 | **Futures flow** [M] | The last closed 5-minute Dext bar: its SIZE (`hold2.state`: abs delta ÷ the slot's median) and R (price move in the delta's direction ÷ the slot's range). | The bar's side gets the **percentile of its SIZE** in the flow table (`rank_build.flow_ref`, the table whose p90 defines a PUSH), **only if R ≥ 0.25** (the PUSH's own R gate: effort that got a result). Otherwise 0. The other side gets 0. A CLIMAX bar (big size, R under 0.25) therefore scores 0: absorbed effort is not strength. |
| F2 | **Futures positions** [M] | The futures OI change over that same 5-minute bar, in lots, and which way price went in it. | OI **rose** and price went to a side: that side gets the **percentile of the abs OI change** among her earlier Dext days' 5-minute bars in the same part of the day (`rank.PARTS`: 09:15–10:00, 10:00–12:00, 12:00–13:30, 13:30 on). OI fell (exit or covering) or price flat: 0 for both. New money is strength; old money leaving is not. |
| F3 | **Writers** [G] | The §1d front on each side (the strike with the largest session-peak OI among the fronts read that minute) and its signed state: BUILDING, STALLED, UNWINDING. | For ▼: the call front (the lid) BUILDING 100, STALLED 50, UNWINDING 0; the put front (the floor) UNWINDING 100, STALLED 50, BUILDING 0; the average of the two. For ▲ the mirror. A front that was not read is left out. |
| F4 | **Option flow** [G] | The option-flow close of the same 3 minutes (`optladder`): its own lean, its word, and its cover rule (writers covering on 3 or more strikes). | 100 if writers are running on that side (put writers covering = ▼, call writers covering = ▲) or the word is UP FUEL / DOWN FUEL for that side; 50 if the close leans that side; else 0. "OI?" = not read. |
| F5 | **All three indices** [G] | The 3-minute bar just closed on NIFTY futures, BANKNIFTY spot, SENSEX spot. | Each index that moved to the side counts 1 if the move is at least its own median 3-minute move so far today, ½ if smaller; the side's score is the sum ÷ the indices read × 100. |

No number above is new except the two [G] grade scales (0 / 50 / 100) and the display rounding. The 0.25, the p90
table, the fronts' states, the cover count and the day parts are existing signed or shipped definitions.

## 4. The word beside the number

For the side in play (her trade's side in HOLD mode; otherwise the side with the larger number), from the shown numbers
at this close and the one before:

- **TURNING**: the other side's number is larger than hers.
- **CONTESTED**: the other side's number rose.
- **BUILDING**: her number rose.
- **RESTING**: her number fell (and the other side's did not rise).
- **STEADY**: neither moved.

The first that applies, in that order.

## 5. What is shown

- The number for her side, an arrow against the previous close, the other side's number, the word.
- The **high** her side's number has reached since the trade began (HOLD mode) or since the last confirmed swing.
- The five family scores underneath, so a drop names the family that dropped.
- Jarvis speaks only when the word changes.

## 6. What the shadow run counts (and nothing else)

Per day: how many times the shown number changes, how many times the word changes, how many closes had a family
unread. Nothing about profit, entries or exits is measured. The count answers one question: does it move so often that
it would shake her, as the old Jarvis word did (52–79 changes a day, 31 Oct review)?

## 7. Known limits, stated before the run

1. F1 and F2 read one 5-minute bar, so they can swing bar to bar; the average of five is what steadies the number.
2. F2's rank table is built from the Dext days on disk (about 23), F4 has under 10 days of history, F5's yardstick is
   today's own median so far (thin in the first half hour).
3. Strength is usually highest near the end of a move. The meter describes; it does not call a top.
4. BANKNIFTY and SENSEX are spot in the replay frame.
5. One definition, written once. A change to it is v2 with its own date, not an edit.

## 8. Result of the shadow run (12 Nov 2026, 05:40) — v1 FAILS its own test

Run exactly as written above (`build_jarvis3.py`, `meter_layer` / `meter_stats`), on the two sessions with option flow
and a saved frame. 10 Nov has no session on the record.

| Day | Closes | The shown numbers moved | The word changed | All five read |
|---|---|---|---|---|
| 11 Nov | 125 | 118 times | 85 times | 108 closes (option flow unread at 17) |
| 9 Nov | 125 | 118 times | 79 times | 71 closes (option flow unread at 54) |

The old Jarvis word changed 52–79 times a day and was judged too many. v1 is worse.

What it did on the 09:48 SELL of 11 Nov [M]: at 11:50, the pullback's worst minute, where the HOLD strip reads "nothing
broken", v1 read **SELLERS 15% · buyers 35% · TURNING**. At 13:35 it read SELLERS 70% ▲ from 35% · BUILDING. It would
have told her the market had turned at the top of a pullback.

**Why (limit 1 of §7, confirmed):** F1, F2 and F5 read one 5-minute or 3-minute bar, and bars alternate. v1 measures the
last candle, not the move, which is the same fault as the raw numbers it was meant to replace.

**Decision:** v1 is not shown by default (the "Strength %" switch on the mockup shows it). It is not to be tuned. A meter
measured over the MOVE is a new definition, v2, to be written and run the same way, on her word.
