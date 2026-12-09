# The story read: the map, the engine, the clock, and the obvious skip

**Approved section by section on 20 Nov 2026** (her "Map looks right", "Engine looks right", "Section 3 is right", approach A, "replay first").

**Status.** This is a design. Nothing in it is built, live or registered. Step 1 is an offline replay; anything live waits for her word on the replay's result.

## Why

Every skip tried so far was broad, meaning one piece against the trade was enough, and each cut her best trades:
- the card skipped 8 of 15 turns, and the gate refused 9 of 16 (PLAYBOOK §4);
- on 20 Nov, the story-board verdict used as a skip would have removed +241 points of winners (NOTEPAD A483).

Her ask:
- "put every thing together and read all each parts and have a combine story to reason about";
- "remove the obvious skips … where there are no obvious signs … we can target the other side";
- read the knobs as "how much is the lean".

The story is read in her own order (method doc §3): **where is price first** (the map), **then who is pushing** (the engine), **then the clock**. It answers what each signal is for. It skips only when the story is clearly against the fade from every side at once.

## 1. The map: where we are, which sets the expectation

Read at any minute from what was known by then (causal):

| Line | Says | From | Decided by |
|---|---|---|---|
| Yesterday | POC, VAH, VAL, PDH, PDL, PDC, last week's high and low; LVN zones (thin) and HVN zones (stall) | `ctx.vp`, `ctx.levels` | as recorded |
| The open | inside / above / below yesterday's value | first 1-min open vs VAH, VAL | comparison |
| Acceptance | **INSIDE VALUE** → rotation, VAH↔VAL. **ACCEPTED ABOVE / BELOW since HH:MM** → trend to the next level. **REJECTED** → the other edge of value | her 3-min closes vs VAH, VAL | accepted = every 3-min close since the break stayed outside; rejected = a 3-min close back inside after being outside |
| First 15 | the 09:15–09:30 range; out on which side, since when | 1-min futures | her 17 Nov rule |
| Next level | the nearest reference beyond price in the move's way, and whether the way there is LVN (fast) or HVN (slow) | the level list + profile nodes | nearest beyond price |
| Distance | today's range vs ADR ("310 of ADR 280") | `execute.adr_of` | comparison |
| Band width | today vs recent sessions: wide = trend day, narrow = rotation | mstate volatility state | its EXPANDING / CONTRACTING / NORMAL |

**Map line (EXPECT):** for example, "opened inside value, accepted above VAH 25,436f since 09:49, out of the first 15 since 09:49, next PDH 25,535f through thin air, 225 of ADR 280, bands wide → expect a trend to PDH".

## 2. The engine: who is pushing, who is paid, read at the map's levels

Each knob leans ▲, ▼ or even. Every size is measured against **today's own typical**; under typical is even, never a vote. The ▼ case mirrors each row.

| # | Knob | Leans ▲ when | Even when | From |
|---|---|---|---|---|
| 1 | Structure | confirmed TREND ▲ | RANGE / unconfirmed | mstate |
| 2 | Push | last complete 15-min Dext bar ▲ above today's median abs Δ | under it (dry) | Dext 15-min bars |
| 3 | Paid / absorbed | a ▲ push paid at least today's typical points per lot. **At her zone (price at or beyond u2 / d2 on her 3-min bands at the signal), an absorbed ▲ push leans ▼** (the top forming) | no push to judge | the A478 yardstick |
| 4 | Writers by strike | the sheet's own writer states (`daybook.sheet`): calls COVERING or STOPPED **and** puts WRITING or BACK. Named beside it: the strikes ATM at the open and now ITM, how far out calls cover, and the **wall** (the first CE strike still adding or holding) | both sides writing (a box) or both quiet | ladder via the sheet |
| 5 | Futures OI | fresh longs / short covering over 30 min | under legs' FUT_LOTS / FUT_PTS floor | legs fut-OI quadrant |
| 6 | OI Flow % | the CE/PE OI-change difference moved with the move over the last 15 min | unchanged within the day's median 15-min change | chain minutes (`server._oiflow_rows`'s source) |
| 7 | Big prints | big ▲ prints in the last 30 min, not answered against | none | `ctx.bada` |
| 8 | Pushes answered | ▲ pushes answered TOOT; ▼ pushes answered TIKI | none recent | `pushes` |
| 9 | Three indices | NIFTY and SENSEX both ▲ over 30 min (BANKNIFTY as witness) | split | the frame's index series |

- **At the extreme** (her zone or a map level), the engine also **names** the footprint flags there (exhaustion, absorption, stacked imbalance, big print, the wall), with no vote. They show on 199 of 214 LVN touches (Fable, 15 Nov), so they describe and do not separate.
- **Engine line (EVIDENCE):** for example, "7 ▲ · 1 ▼ · 1 even: TREND, push +889 (2.3× typical) paid, calls covering 25,600–25,700, wall 25,800 CE, fresh longs, OI Flow rising, all three ▲. At u2: no absorption".
- **Missing input:** a knob that cannot be read says "could not check — why" and counts as neither side (rule 6, never a zero).

## 3. The clock, the lean, the story, the obvious skip

- **The clock is information only:** time, ADR used, which side has already been paid. The only time rule stays hers: nothing new after 15:00. No time-of-day skip, because clock rules were thrown out on 11 Nov.
- **The lean** is the engine count ("7 ▲ · 1 ▼ · 1 even"), never a percentage.

**Obvious skip: all must hold** (the fade is against the move):
1. **Map:** accepted outside value, or out of the first 15, on the side the fade is against, **and the next level in the move's way not yet reached** (reached = a 1-min futures high, or low, has traded at or beyond it today, up to the signal's close).
2. Knob 1 (structure) leans with the move.
3. Knob 2 (push) leans with the move: fed, above typical.
4. Knob 3 is not against the move: the push was paid, not absorbed at her zone.
5. Of knobs 4–9, more lean with the move than against it.

**Not skipped → the story says what the signal is for:**
- one-sided but not obvious (for example, the next level already reached) → **pullback trade, target u1 / d1**;
- balanced lean, or absorption at the zone → **the turn, target VWAP then the far band**.

**Story sentence:** EXPECT (the map) · EVIDENCE (the lean + the knobs that matter) · AT THE EXTREME (named flags) · SO (obvious skip / pullback to u1 / the turn to VWAP → far band) · WRONG IF (the level whose break flips it).

## 4. Build and test

- **Unit:** `daybook.read_at(fr, upto) -> {ok, upto, map, engine, clock, lean, story, so, skip, wrong_if, missing}` plus `read_lines()`. Pure; reads only the frame (and `execute.adr_of`); causal (minutes ≤ upto only).
- **Replay:** `tools/review/story_read_replay.py`. On the 14 replayed NIFTY days (2–20 Nov), `jarvis.build(..., fill=True)` and `execute.for_frame`; at each plan signal's 3-min close, `read_at`; each signal scored alone by `execute`'s own result (her stop at the extreme, else held to 15:00). Same harness as `tools/review/story_skip.py`.
- **Pass bar, stated before the run:**
  - (a) the skipped signals' points sum below zero;
  - (b) no skipped signal had a best move of 150 points or more;
  - (c) under 15 skipped rows = **inconclusive**: shown, logged forward, not live.
  - Fail (a) or (b) and the skip is dead as written.
- **Tests:** `test_daybook.py` gains a no-look-ahead test (`read_at` at 13:10 on the 18 Nov fixture never reads a later minute), plus one test per skip leg (each of the five, failing alone, keeps the signal).
- **Nothing live changes.** Jarvis, the sheet, the plan and the extension use it only after the replay, on her word.

## 5. Known limits

- Yesterday's value area and LVN as a turn read are **untested** (method doc §12).
- 14 days, NIFTY only, a mostly rising month; SENSEX reads NIFTY's flow (§1q) and is not in this replay.
- OI Flow % and the ladder need the chain; days with chain holes say "could not check" on knobs 4 and 6.
- The engine's thresholds are today's own typical and existing named constants (legs' fut-OI floor). No new fixed number is introduced.
