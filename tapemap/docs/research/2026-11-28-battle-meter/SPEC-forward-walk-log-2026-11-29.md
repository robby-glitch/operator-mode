# The walk, forward: a display-only log on new days — design

**Date:** 29 Nov 2026 · **Status:** draft for her review, on her word ("Yes, write spec", 29 Nov). Nothing is built.
**Evidence:** `AGREEMENT-2026-11-28.md` §22–§24 (same folder), `wl_trade2.py`, `wl_trade2_out.txt`, `blind3/LESSONS.md`.
**Kept in the research folder on purpose** (this session may only add files here). On her word it moves to
`docs/superpowers/specs/` and gets a NOTEPAD row.

## 1. Why

On 27 recorded non-expiry days the walk with her own definitions made +1,296.7 on 49 trades, against +1,105.8 for the
first walk, +918.1 for plan B's taken signals and +444.9 for every signal alone [M]. Her first-15 skip left 21 signals,
3 up / 18 down, −559.5, and no winner bigger than +34.7 [M]. But every one of those days had been seen, and her
definition was fitted to her words on the same days. That is a description. The only honest test left is new days.

So: log the walk's decision at every plan signal on every new session, change nothing she trades, show nothing live,
and let the forward days speak.

## 2. What is frozen (a change to any line is a new registration, never an edit)

Known at the trigger close = minutes strictly before trigger time + 3. NIFTY futures. One trade in hand at a time.

| Piece | Definition |
|---|---|
| First-15 range | high and low of the 09:15–09:30 15-minute candle (fut) |
| HER SKIP | before the trigger close, a completed 15-MINUTE candle lies wholly beyond the first-15 range on the push side (its low above the range high for a SELL fade, its high below the range low for a BUY fade). No 1 / 3 / 5-minute candle is used |
| In hand | a signal the walk took and whose stop has not been hit yet |
| Winning | the trade in hand marked at the new signal's trigger price is above zero |
| Outcome of a taken trade | the plan's own "alone" outcome: stop at the extreme, held to 15:00 (`execute._alone`), unless flipped out, then the points at the flip price |

The walk, signal by signal in time order:

| Situation | Decision |
|---|---|
| In hand, same side | LEAVE: already in |
| In hand and winning, opposite signal | LEAVE: holding the leg |
| In hand and losing, opposite signal under HER SKIP | LEAVE: her first-15 skip |
| In hand and losing, any other opposite signal | FLIP |
| Flat, signal under HER SKIP | LEAVE: her first-15 skip |
| Flat, anything else (first signal of the day or any later one) | TAKE |

No band-walk label, no 3-minute "discovery", no stand-down count, no score, no conviction. Exactly `wl_trade2.walk` and
`wl_trade2.clean15` as they stand on 29 Nov.

## 3. What gets built (the smallest thing that can run every day)

- **One script, run after the close**, not a live module: `tools/walk_log.py <day>` (default: today). It reads the day's
  saved tape and the plan's signals the same way `wl_build.build_day` does, applies §2, and writes
  `data/walk/walk_<day>.jsonl`, one row per plan signal. Idempotent: a re-run rewrites the same day's file.
- **One line in `eod_capture.bat`**, after the trigger_log scorer, in the same pattern as `tools\mark_grade.py`
  (the capture's return code stays the capture's). This is the only edit to an existing TapeMap file and needs her word.
- **One test**: the script run on 2026-11-12 must reproduce that day's rows in `wl_trade2_out.txt` (SELL 10:09 TAKE
  +126.0; BUY 12:21 LEAVE, holding the leg).
- **Reading it**: `python tools/walk_log.py --table` prints the forward days as one light table (§5). No screen, no
  panel, no alert, no Telegram. A live strip is a later decision, after the bar in §6.

Why after the close and not live: the anytime-start rule is satisfied for free (the whole day is on the tape), no live
path is touched, and a forward test only needs the rule frozen BEFORE the day, which it is.

## 4. One row per signal

| Field | Meaning |
|---|---|
| `day`, `t`, `close`, `side`, `px`, `n_day` | the signal; its number in the day |
| `expiry`, `expiry_why` | expiry-day flag; such days are logged and reported apart, used for nothing |
| `skip15` | HER SKIP true / false, with the 15-minute candle that made it |
| `in_hand`, `open_pts` | the trade in hand before this signal and its points at this price, or null |
| `decision`, `why` | TAKE / LEAVE / FLIP and the row of §2 that decided it |
| `pts_alone`, `best`, `stop_t`, `plan_b` | joined from the plan after the close [M] |
| `counted` | the points the walk books for this signal (null when left) |
| context, shown and never used by the walk | `sync` (did the same trigger fire on SENSEX and on BANKNIFTY futures within 9 minutes; each index's new day high / low in the last 15 minutes), `fuel` (are the push's hitters losing at the trigger price, where Dext minutes exist), `level` (first-15 high / low or previous-day high / low / close touched, tagged fut) |

A field that cannot be computed carries its reason ("no Dext minutes in the push", "new futures contract since the
previous session"), never a zero and never a blank.

## 5. The table she reads

One row per forward day, counts and sums only, expiry days in their own block:

```
day     signals  took  left(skip)  left(hold)  walk   plan B   alone   the day's best signal: taken / left (why)
11-30      4       2       1           1       +64     -31     +12     SELL 10:21 taken
...
30 days  ...                                   sum     sum     sum     taken on N days, left on M
```

(The row above is a made-up example of the layout, not a result.) No hit rate, no expectancy, no percent. Under 15
signals in a group it says "too few".

## 6. The question and the bar (hers to confirm before the first forward day is read)

After 30 forward non-expiry sessions with at least one plan signal:

- (a) the signals left by HER SKIP sum below zero, each taken alone;
- (b) the walk's sum is above plan B's taken signals and above every signal alone;
- (c) the first signal of the day, where taken, sums above zero with and without its best signal;
- (d) HER SKIP left the day's best signal on fewer than one day in five (a count out of the days that had a winner).

PASS = all four. A group under 15 signals = INCONCLUSIVE: keep logging to 45 sessions, then stop either way.
FAIL on (a) or (d) = her skip in this exact form gets no place on screen. FAIL on (b) only = the walk adds nothing to
plan B; the log is closed. Nothing is tuned between day 1 and the verdict.

## 7. Logged as an observation, decided by nothing here

- **The hold on a rotation day.** For every opposite signal left while holding: the trade's points at that moment, its
  best so far, and what both did by 15:00. On the 27 seen days three days lost this way (1 Oct, 30 Oct, 7 Oct) and no rule
  separated them [M]. The log collects cases for her eye; it does not book early.
- **The second signal of the day** (25 seen: 4 up / 21 down, −390.4 [M]) and a re-take after a stop: counted as their
  own groups in the table.
- **Index sync during a trade**: are all three still extending at each later signal. Her hold read; never measured yet.

## 8. Not in this spec

- No skip, size change, alert or display on the live plan. No order path, ever.
- No AI reader. The blind readers were reproducible and wrote good stories, but as deciders they were below plan B on
  nine clean days and their conviction words did not sort (`AGREEMENT` §21). A narrator at the signal is a separate
  design, if she wants it.
- No doji / absorption / speed-of-move read at the top (lesson 9): hers, not defined as a measure yet.
- SENSEX and BANKNIFTY signals of their own. Two-year data: the tape for this walk starts with the recorded days.

## 9. Open for her word

1. The bar in §6, as written or in her words.
2. The one line in `eod_capture.bat` (the only edit to an existing file).
3. Whether the rule in §2 keeps "flip a losing trade on a valid opposite signal" (8 flips on the seen days, +116.7 [M]).
