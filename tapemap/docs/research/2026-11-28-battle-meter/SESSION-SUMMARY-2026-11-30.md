# Battle-meter session, 28–30 Nov 2026 — summary

Research only: `data/` read-only, no TapeMap module edited, nothing committed, live server never started. Every number
[M] measured or [I] inferred. Full record: `AGREEMENT-2026-11-28.md` §1–§25 (this folder). Nothing is built or on screen.

## Where it stands

- **A spec is drafted and waits for Mary's word:** `SPEC-forward-walk-log-2026-11-29.md`. Three open points: the pass bar,
  the one line in `eod_capture.bat`, whether flips stay.
- **The frame that came out is hers, not mine:**
  - her skip = a completed 15-MINUTE candle wholly beyond the first-15 range on the push side (never 1 / 3 / 5-min);
  - otherwise take the signal, the day's first signal above all, small stop at the extreme;
  - in a winning trade, leave the opposite signal; once the day's leg is caught, no opposite trade.
- **Open and unsolved:** hold or book when a trade goes band to band on a rotation day (1 Oct, 30 Oct, 7 Oct lost that way).

## What was done, in order

| Step | Result [M] | Where |
|---|---|---|
| Delta flip at the trigger | on 13 of 16 signals: the trigger already carries it | §2–§3 |
| First-principles numbers at the trigger (underwater lots, trapped share, fresh share, paid score) | none sorted winners from losers | §3 |
| Winners vs losers, 12 days | first push + no band walk carried the points; three trades were the whole profit | §7, `WINNERS-VS-LOSERS.md` |
| Registered test, 16 held-out days | PASSED its bar (TURN +426.5, NO TARGET 1 up / 19 down, −719.9) — on labels later superseded | §9–§10 |
| First walk (take / leave per signal) | +1,105.8 on 27 days vs plan B +918.1, alone +444.9 | §11–§12 |
| Charts of three skipped winners | my "band walk" count reached an hour back; she would take all three | §13 |
| Blind chart readers, five rounds, ~120 signals | reproducible, good stories; as deciders below plan B on 9 clean days (+205 vs +449); conviction did not sort | §14–§21 |
| Index sync at the trigger, 7 days | SENSEX turned with NIFTY: 19 signals +467; did not: 16 signals −220 (a lead, days picked knowing outcomes) | §18 |
| Her first-15 definition, 27 days | whole 15-min candle beyond the range: 43 signals −716; not: 71 signals +1,161 | §22 |
| Re-walk with her definitions | **+1,296.7 on 49 trades** (+360.5 without best 3); her skip left no winner above +35 | §23–§24 |

All of the last three rows are descriptions: every recorded day has now been seen, and her definition was fitted to her
words on those same days. The only test left is forward days.

## Observations

1. Her eye beat every label built here; each chart she looked at corrected a measurement.
2. The edge is real and narrow: a few legs pay for many small stops (33 of 49 trades lost in the best walk; the first
   signal of the day carried +922). Three to five days prove nothing.
3. Every clever skip cut winners; the only one that survived is hers.
4. The battle meter did not sort entries. What survived belongs after entry: who gives up, the writers' answer, sync.
5. The AI reader reads well and decides badly: it obeys wording, and each lesson fixed one mistake and made another.
6. Measurement errors made and corrected here: a look-ahead, levels from the wrong contract, a window reaching into an
   old leg, a blind leak through the memory index, a loosely worded lesson.

## Files (this folder)

- `AGREEMENT-2026-11-28.md` — the whole record. `SPEC-forward-walk-log-2026-11-29.md` — the draft spec.
- `blind3/LESSONS.md` — her nine lessons in her words.
- Walks: `wl_build.py`, `wl_trade.py`, `wl_trade2.py` (+ `_out.txt`). Charts: `wl_chart.py`, `chart_*.png`.
- Reader packets: `wl_packet.py`, `wl_context.py`, `wl_sync.py`; `blind/` … `blind5/` (briefs, packets, reads).
- Memory notes: battle-meter-2026-11-28, story-read-not-rule-labels, first15-break-her-definition.

## Next, on her word

1. Her answers to the spec's three open points; then the small build (one after-close script, one eod line, one test)
   in a session that is allowed to edit TapeMap.
2. The hold on a rotation day: collect cases in the forward log; her after-entry read decides, no rule yet.
3. Optional and separate: the AI as narrator at the signal (not decider).
