# The trade lane: Jarvis's floating window follows her trade (design, 16 Nov 2026)

Her ask (16 Nov): "the floating windows that jarvis has on the chart i want it to follow the trade after the signal
gernarated and as trade move sin our favour as buyeror seller pushing making celling our floor etc … future oi oderflow
option oi changes speed our board tab oi flow … big prints like big seller or big buyers … absorption exhaustion a short
covering rally … if it break you know writers will have to cover and cover fast … range … on move … speed or rate of
change". Her word on the approach: "Yes, approach 1" (the trade lane over the reads Jarvis already computes; the better
decode reads of approach 2 join the same lane later).

**[M]** measured · **[I]** inferred. Display only, never an order (house rule 10). Light mode. Counts and points, never a %.

## 1. What it is

From the plan's TAKE to its exit, the floating Jarvis window on the chart stops narrating the market at large and tells
the story of HER TRADE:

```
HOLD BUY 24,888f · EXITS HIT 0 of 4                      ← the plan's line, verbatim (execute.py); changes only at a plan event
▲ 11:33 PUSH · 25,000s CE writers covering · fuel for you
▼ 11:45 sellers broke 24,900s PE floor · stop 24,843f 57 away · no exit hit
AHEAD 25,000s CE wall · if 25,000f is taken its writers must cover · wrong if they keep adding
```

- **Line 1 is the plan's line.** The lane never changes the word, never says exit, book, cut or tighten, and never names
  an order.
- **Under it, the newest 3 story lines,** one per event and never per candle, each tagged ▲ (for her trade) or ▼ (against).
  The full list sits in the right panel under the plan block. Every story line is written to the day's log.
- **Every ▼ line ends with where her stop is and "no exit hit"** while that is true. A pullback reads as a fact with its
  distance, not as an alarm. On 9 Nov the BUY went +192 → −8 → +132 [M]; that −8 is the moment this is built for.
- **Words are English** (her 28 Oct choice). Every chart mark keeps its Hinglish chip. Every level says s or f. There is no
  raw lot number: a size is ×N of its own normal.

## 2. The events (all already computed every minute on the Jarvis frame; inventory 16 Nov)

Written for a BUY; a SELL mirrors (CE ↔ PE, up ↔ down, ceiling ↔ floor). "Ahead" = the wall on her profit side, "behind"
= the wall on her stop side.

| # | Source on the frame | Fires when | Story line |
|---|---|---|---|
| E1 | `pushes[]` with `dir` = her side, `ans` = TOOT | the answer is known (`am`) | ▲ PUSH · {k}s {side} writers covering · fuel for you |
| E2 | `pushes[]` her side, `ans` = TIKI | `am` | ▲ PUSH stopped · {k}s {side} ceiling holding |
| E3 | `pushes[]` against her, `ans` = TIKI | `am` | ▼ sellers pushed · {k}s {side} floor held · {STOP} |
| E4 | `pushes[]` against her, `ans` = TOOT | `am` | ▼ sellers broke {k}s {side} floor · {STOP} |
| E5 | `pushes[].behind` with `add` > 0, her side | `am` | ▲ NEW FLOOR {k}s {side} · writers added under the push |
| E6 | `fights[].stamps` NAYA FLOOR / NAYA CAP | the stamp's minute | ▲ NEW FLOOR {k}s · or ▼ NEW CEILING {k}s ahead |
| E7 | `runs[]` (futures OI run) starting during the trade | `start` | ▲ SHORT COVERING (price up, futures OI down) · or ▲ NEW LONGS (both up) · ▼ for the mirror cases |
| E8 | `runs[].khatam` of a run from E7 | `khatam` | SHORT COVERING spent · or NEW LONGS spent |
| E9 | `reads.speed[]` word moves into FAST (with its direction) | the minute it changes | ▲ move FAST ×{x} its normal · or ▼ against you (a FAST run's length is drawn by §5, not spoken again) |
| E10 | `reads.signs[]` at a high (BUY) or a low (SELL) | its `at` | ▼ TOP SIGNS at {px}f · {items, shortest first} · push pausing · {STOP} |
| E11 | `ctx.bada[]` (Dext E1, a big single-price print) | its closed 5-min bar | ▲ BIG BUYER ×{n} normal at {px}f · or ▼ BIG SELLER ×{n} at {px}f |
| E12 | `mstate[]` word changes (TREND ↔ RANGE) | its minute | market now RANGE (since {since}) · or TREND ▲ again |
| E13 | `pushes[]` her side with `ans` = TRAPPED (the wall's writers added and price went through them) | `am` | ▲ {k}s {side} writers trapped · their cover is fuel for you |
| E14 | OI Flow tab (`ChainState.oi_flow`, 15-min marks) | the first 15-min mark ≥ 30 min after entry | +30: OI Flow turned {n} your way · or flat · or against (its record beside it, FINAL-CHECK §2 [M]) |
| E15 | AHEAD read (below) | as in §3 | AHEAD … (one READ, with what makes it wrong) |

`{STOP}` = `stop {stop}f {dist} away · no exit hit`, from the same minute's price.

**Kept out:** the WRITERS ±7 line (wrong on 8 of 13 events on 11 Nov when price ran the other way [M], NOTEPAD A280),
the ACTION word (17 changes in one trade [M]), and any per-candle number.

## 3. AHEAD: the one read that looks forward

Her "if it break … writers will have to cover and cover fast" is a READ, not a decode, so it is said once with what would
make it wrong (her 26 Oct rule: one call, the line that makes it wrong).

- **The wall ahead:** the nearest `timeline[].fronts` strike on her profit side (CE above a BUY, PE below a SELL) at that minute.
- **It fires** when price comes within her 1σ (3-min bands, `exec.b3`) of that strike, and again when the wall's
  state changes (BUILDING → STALLED → UNWINDING).
- **Line:** `AHEAD {k}s CE wall · writers {adding | stalled | covering} · if {k}f is taken they must cover · wrong if they keep adding`.
- **What follows it:** E1 (TOOT) is the read coming true; E2 (TIKI) is the read failing. Both are logged against it.
- **Its record** is built forward from today in the log, and reviewed each evening. It is never a gate on the word.

## 4. Quiet rules

1. **One line per event.** An event shows once, at the minute it became known (its answer minute, its stamp, its close).
2. **Merge same-kind runs.** Consecutive pushes the same way with no other story line between them become one line,
   rewritten in place: `▲ 3 PUSHES since 11:29 · 2 broke the wall`. No clock window is involved (her 11 Nov rule:
   no clock or fraction rules).
3. **No cut words anywhere:** writers "cover", never "cut" (the voice's CUT fence reads the same lines).
4. **Silence when nothing changes.** No line repeats a state that is already on screen.
5. **The bubble shows the newest 3 lines;** the right panel shows them all. Hovering a line shows its evidence (the strike's
   OI change, the push's ×normal, the answer's minute).

## 5. Fast-move candles on the chart (her 12 Nov idea)

While the speed read stays FAST in her trade's direction, its candles get a light tint and one name chip at the start:
SHORT COVERING if a futures OI run of that kind is live (E7), else PUSH. The tint ends with the FAST run. One mark family,
with its own on / off switch like the others.

## 6. Whose trade

- **The plan's trade** (`exec` PLAN B: TAKE to its exit) drives the lane; that is today's plan.
- **Her marked trade** (`hold_list`, the option she marked) drives it when no plan trade is open. Its side comes from
  `execute.her_dirs`, the entry is the futures price at her entry minute, and the stop line reads "your stop" (the plan
  knows no stop for it).
- **A replay** (a past day): the lane is computed for every plan trade of the day. The page shows the lane of the trade
  open at the playhead, and only the lines known by that minute.

## 7. Where it lives

| Piece | Where | Size [I] |
|---|---|---|
| The lane, pure: (frame, exec day_state) → `[{t, k: E1…E15, dir: ▲/▼/·, text, why}]` per trade | new `trade_lane.py` | ~200 lines |
| Attach it to the frame (`exec.lane`) and to the card (the open trade's lines only) | `server._exec_attach` | ~5 lines |
| Log every new line (`kind: "lane"`, key `L|{trade t}|{line t}|{k}`) beside the plan's rows | `execute.log_rows` / `append_log` | ~5 lines |
| Bubble: in a trade, plan line + newest 3 lane lines; market events go to the log, not the bubble | `jarvis2.html` `say()` / `placeBubble()` | ~40 lines |
| Right panel: the full lane under the plan block | `jarvis2.html` `renderCard` | ~10 lines |
| Fast-move tint and chip | `jarvis2.html`, new mark family | ~30 lines |
| E14 OI Flow on the frame (15-min marks; live only, a replay says "not recorded") | `server`, from `ChainState.oi_flow` | ~15 lines |

**Bugs fixed with it** (found in the 16 Nov inventory):
- A NAYA CAP is drawn as "NEW FLOOR" (`jarvis2.html` :831 matches "NAYA" for both).
- Her marked trade's MANAGE lines are dropped before the log and the bubble (`manage()` :976, `if (!z) continue`).

## 8. Checks before it goes live

- **Unit tests** (`test_trade_lane.py`, synthetic frames): each of E1–E15 fires once at its minute; mirroring holds for a SELL;
  the merge rule; every ▼ line carries the stop; no line contains a cut or order word (`jarvis_voice.CUT` / `ORDER`); no
  raw lot number.
- **Replays** of 9, 11, 12 and 13 Nov, each plan trade's lane printed in full. Two fixed checks: the plan line never
  changes inside a trade, and 9 Nov's BUY gives fewer lines than its 21 pushes. Then it goes to her eye on the page.
- **The live page**, checked on a saved replay frame as on 15 Nov (scratch copy, the live server not touched).
- **Forward:** the lane is logged from the first day it runs, and every evening we write where it was wrong into the
  NOTEPAD. A journal, not a gate (her 26 Oct rule).

## 9. Not in this build (approach 2, later, same lane)

- CVD shape: chapter CVD, PAID / THIN / ABSORBED at swings (decode v5 phase 2).
- Absorption and exhaustion read on her Dext footprint settings (fight.py), replacing E10's signs.
- The Board's "who is pressing": the Board is not on the frame today. It joins as one event when it changes.
- The AI voice narrating the lane: on her question only, in a trade (FABLE-AI-REASONER A).
- The Dext panel showing the lane: it already shows the plan's line; the lane joins when the panel reads `exec.lane`.

Nothing is committed without her word.

## 10. As built (16 Nov), after the 9 Nov replay

The first build said **86 lines** in the 9 Nov BUY (20 pushes) [M, `docs/jarvis-panel/out_lane_replay.txt`]. Two reads
flickered exactly as the Jarvis review measured on that trade, and three repeated themselves. Changed:

| Spec | As built | Why [M, 9 Nov BUY] |
|---|---|---|
| E9 FAST spoken | drawn only (§5 tint), never a line | 22 FAST changes in one trade |
| E12 market state in the lane | left out; it stays on the panel | 23 state changes in one trade |
| E5 a line of its own | said on its push's line, once per strike | the same floor re-said on every push |
| E6 per stamp | once per strike | as E5 |
| E7 every direction step | the run's start and its end (E8) | its direction flipped 3 times in 30 min |
| E15 again on every state change | once per strike, again only when its writers turn to covering | the wall's state wobbled |
| §4.2 merge only adjacent pushes | a push merges into the last push the same way unless a push the other way came between; the merged line moves to the newest place | other lines split one push run into three |

Module name: `trade_lane.py` (an older `story.py` already exists, the decoder's day story).

**§8 checks, results:** the plan's word never changed inside a trade (9, 11, 12, 13 Nov) ✓. 9 Nov's BUY: **21 lines from
20 pushes**, the bar "fewer lines than its pushes" **missed by one**; it was left at that and not tuned further (about one line
every 12 minutes over 253 minutes). Known limit: in a past-day replay a merged push line shows at its LAST push (live, it is
rewritten as each push lands). Page checked on the 9 Nov replay (11:44, 12:03, 12:29, 13:19; no console errors).
