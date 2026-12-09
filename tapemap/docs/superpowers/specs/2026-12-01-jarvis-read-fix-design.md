# Jarvis read fix: design

**Date:** 1 Dec 2026 (after close). **Status:** DRAFT, awaits her approval. Nothing here is built except A1.
**Her words:** "lets fix jarvis read" · "i think thry all are important and as well the sync of index because today
also they followed eachother almost" · "create a detail plan how to fix all this and than using subagent fix them".

**Evidence:** `docs/live/NOTEPAD.md` (day entries 30 Nov and 1 Dec, gap row A547),
`docs/research/2026-11-28-battle-meter/LIVE-DAY-2026-11-30.md`, `RESULT-read-count-2026-11-30.md`,
`JARVIS-STORYBOARD-DESIGN-2026-11-30.md`. 1 Dec was an EXPIRY day: its rows are examples only, never a reason.

## 0. The one idea

The data is there; nothing puts it together. So: **one read per signal, computed once in the plan
(`execute.day_state`), shown the same on the ticket, the Jarvis card and the box.** Then one read per open trade, the
same way. Everything follows the house pattern already in `execute.py`: a line is either a SKIP reason or
"shown, not counted", and every signal is still walked alone (PLAN A) so the cost of each skip stays visible.

House rules kept: counts and sums only, never a rate · under 15 = too few · expiry kept apart · levels tagged f / s ·
"could not check" never reads as a zero or a ✓ · no order path · display and advice only · no clock or fraction rule
is added (one existing clock rule stays, see B2).

## 1. The parts

| Part | What | Changes what she sees | Changes TAKE / SKIP |
|---|---|---|---|
| A | Context defects | Yes | No |
| B | One signal read | Yes | Yes, by her two own rules only |
| C | The in-trade read | Yes, one line | No (shadow) |
| D | One voice | Yes | No |
| E | Storyboard float and chart labels | Later, own spec | No |

## 2. Part A: context defects

**A1. First signal on the Jarvis card: TAKE.** BUILT 1 Dec (`mstate.cards`, test in `test_mstate.py`). Part D
replaces it with the plan's own word; until then it stands.

**A2. Value area.** `prints.profile` takes the single busiest raw price as the POC, so one fat print decides it
(30 Nov: 25,790f; 10-point bins say 26,150f, value 25,910–26,170f [M]). Fix: a binned profile (10-point bins for
NIFTY, the index's own tick-scaled bin otherwise), POC = the busiest bin, value area = 70% grown one bin at a time
from the POC. Built from the Dext rows (her standing rule: all order flow from Dext). `prints.profile` itself is not
changed (it is a port with other callers); the new function sits beside it and `jarvis.py`'s yesterday-context
(`ctx.vp`) uses it. The ticket and the day read gain one line: `VALUE  opened inside / above / below yesterday's
value 25,910–26,170f · busiest 26,150f`. No Dext rows for yesterday = "VALUE could not check: no Dext rows for <day>".

**A3. Expiry flag.** One source (`execute.sessions_left(day) == 0` for the index's own expiry) drives one chip,
`EXPIRY · kept apart`, on the ticket's head line, the Jarvis card and the day read. Log rows gain `expiry: true`.

**A4. Frame log from the open.** 1 Dec's `data/frame/frame_<day>.jsonl` starts at 13:10. The plan step first finds
why (a restart, or the file is rewritten); if a restart, the missing minutes are not rebuilt and the reader is told
"frame log from HH:MM" (anytime-start rule). No backfill is invented. The chain record already holds the writers'
full day and is what parts B and C read.

## 3. Part B: one signal read

A new pure function in `execute.py`, `signal_read(e, ...)`, called from `_signals`, gives each signal five lines.
Definitions are the ones already counted in `wl_read.py` / `wl_trade2.py`, moved into the module unchanged.

| Line | Definition | Effect |
|---|---|---|
| **FIRST** | The day's first signal, either side | **TAKE.** Overrides every skip below (her rule, 29 Nov) |
| **F15** | Her definition: a whole 15-min candle, closed before the trigger, cleanly beyond the first-15 range (09:15–09:29 high / low) on the side the fade is against (as counted: any such candle so far today) | **SKIP** "F15 ✗ <side> holding beyond the first 15" |
| **SYNC** | At the trigger: has each of BANKNIFTY and SENSEX made its own day extreme on the push side within the last five 3-min bars? → `ALL 3 pushing` / `1 of 2` / `NIFTY alone` | Shown, not counted |
| **WRITERS** | The chain at ATM ± 2 strikes, from the setup's first arm to the trigger: push side's writers adding AND fade side's writers cutting = `one-sided` ; else `two-sided` | Shown, not counted |
| **PRIOR** | The last same-side trade today that was stopped: `FAST` (never a 3-min close across VWAP its way) / `SLOW` (crossed, then came back) / none | Shown, not counted |

**STRONG SKIP** is a label, not a rule: F15 ✗ and `ALL 3 pushing` and `one-sided` together.

**B2. The existing TREND skip stays** (VWAP untouched ≥ 120 min). It is a clock rule and her F15 is the structural
one, but A371 measured that dropping TREND deepens the drawdown, so removing it is a separate decision for her, with
its own replay. F15 is added beside it.

**Counts behind the two rules** [M], 34 seen days, non-expiry, each signal alone: first signals 25, +986.3; later
89, −541.4 · F15 met 43, −716.3 · all three pieces 19, 2 up / 17 down, −621.2 · after a FAST same-side stop 45,
−710.1. Description only.

**What it does on the two days:**

| Signal | Plan today | With part B | Result alone |
|---|---|---|---|
| 30 Nov SELL 09:48 | TAKEN | TAKE (first) | −38, best +90 |
| 30 Nov SELL 12:15 | TAKEN | SKIP (F15) | −24.7 |
| 30 Nov SELL 12:57 | SKIP (TREND) | SKIP (F15, TREND) | — |
| 1 Dec SELL 09:42 | TAKEN | TAKE (first) | +88 |
| 1 Dec BUY 10:36 | TAKEN | TAKEN (no whole candle below yet) | −34 |
| 1 Dec BUY 11:12 | TAKEN | SKIP (F15) | −35.1 |
| 1 Dec BUY 11:36 | TAKEN | SKIP (F15) | open, about +56 at the close, best +122 |

Said plainly: on 1 Dec (expiry) the rule would also have skipped the day's second winner. The table is the
design's expectation; the build's replay test confirms or corrects each row.

**Acceptance for B, before she restarts:** PLAN B is replayed on all seen days with and without F15, non-expiry and
expiry apart, and both sums and trade counts are put in front of her. If the walk is worse with F15, it ships as
"shown, not counted" and the decision is hers.

## 4. Part C: the in-trade read (shadow)

While PLAN B holds a trade, one line under the IN TRADE line answers her two questions, at each closed 3-min bar:

| Question | States | From |
|---|---|---|
| **MY SIDE** | `pushing` (a new best her way on this bar) · `resting` (off the best by under 1σ of the 3-min bands) · `flattening` (off the best by 1σ or more, or back through VWAP after crossing it) | 3-min bars, bands |
| **OTHER SIDE** | `leaving` · `holding` · `building`: the other side's writers at ATM ± 2 against the trade's own peak of their leaving (down from that peak = building) | the chain (`_other_side`, widened) |
| **ABSORBED** | the trade lane's own TOP / BOTTOM SIGNS or the frame's "effort without result" against her side since the last new best | already detected; only read here |

The word: `HOLD` (pushing or resting, other side leaving or holding) · `WATCH` (one of: flattening, building,
absorbed) · `EXIT READ` (flattening AND building; or absorbed AND building). With `WATCH` the line names the exit
in advance: "exit read if <other side> keeps building and price loses <level>f".

It is advice on screen and a row in `data/exec/<day>.jsonl` (`kind: "read"`), nothing else. PLAN B's exits and the
VOICE ladder do not change. It is never a rule to book at VWAP (her correction, 30 Nov). Per her standing rule the
row is not scored against what price did next; it is logged so she can look later.

**Acceptance for C:** replayed on 30 Nov SELL 09:48 and 1 Dec BUY 11:36, the line is printed bar by bar and she reads
whether it says what she said.

## 5. Part D: one voice

The plan's word already reaches the Jarvis page (`execute._mark`). Jarvis's own card (`mstate.card`) then judges the
same signal a second time. Fix: where the plan has a mark for a card's signal, the card's verdict IS the plan's word
(TAKE / SKIP / HOLD / PAPER) with the plan's reason first; the card's five signs stay below as detail, labelled
"signs · shown, not counted". No plan mark (plan could not run) = the card's own verdict, labelled "card only". A1's
override is then removed.

The box's state word (PALAT? and the rest) is not changed in this spec.

## 6. Part E: later

The storyboard float (chapters, not candles), the event layer and the on-chart bubbles she approved keep their own
spec. They are the face for parts B to D and need C's rows first.

## 7. Build and test

- Order: A2, A3, A4 → B → D → C. Each part is one subagent task with its own tests, reviewed before the next.
- Tests: pytest per function with synthetic frames, plus one replay test per part on the recorded 30 Nov and 1 Dec
  files asserting the table in §3.
- Full suite (`python -m pytest -q`) run once at the end; the known flaky test (A49) is named if it fails.
- Nothing is committed and nothing is restarted by the agents. The server restart is hers.
- Files touched: `execute.py`, `mstate.py`, `jarvis.py` (ctx.vp only), `daybook.py` (two lines in the day read), a
  new `valuearea.py`, their tests, and the two faces that print ticket lines verbatim (no layout change expected;
  the plan step confirms).

## 8. Hers to decide

1. Approve part B changing TAKE / SKIP by F15 (subject to the replay in §3), or keep F15 as "shown" first.
2. TREND's future (B2), after B's replay.
