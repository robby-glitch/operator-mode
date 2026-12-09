# Fable's review of the story read — 17 Nov 2026

```
RATINGS      METHOD 6 / 10        EXECUTION 4 / 10

TOP 3 ATTACKS
 1  The "take" evidence was not known at the signal. Of the 4 signals the page / A401 call "story + FADE-D entry",
    0 had a live, un-stopped FADE-D entry at the signal's close (3 came 13-30 min later, 1 was already stopped).
 2  The takes are graded with the PLAN's exit (her stop, else 15:00), not the story loop's own BREAK rule.
    By the page's own BREAK definition the 11 Nov sell (+220) was out near entry at 11:20-11:55.
 3  QUIET, the heart of the 70-30 idea, is not defined. The page's own SHANT flag fired on 0 chapters of 12 Nov
    (the day it calls "the 70") and on 32 of 1,575 chapters in P3. §4 measures WHERE price is, not whether anyone is active.

TOP 3 IMPROVEMENTS
 1  FADE-D and THAKAN move from "why I entered" to CONFIRM-after-entry. Before entry only one read kept its sign
    in the blind replay: ATTACKER STILL FED (front moved + futures building). Put it on the forward log, not in a rule.
 2  CONFIRM / BREAK / NOTHING per trade type, with NOTHING split by PROGRESS (quiet that carries price to value vs
    quiet that stalls) and by EXPRESSION (a bought option has a theta clock, a sold one does not).
 3  A blind-replay tool (cut.py --step, calls file, score.py) + "book at VWAP" measured on two years:
    booking at VWAP COSTS points on DEEP in P1, P2 and P3. It is a variance choice, not an edge.

BLIND REPLAY   15 clean signals (12-21 Oct, endings never seen), calls written before stepping:
               TAKE 4 -> -104 · SKIP 8 -> +230 · WAIT 3 -> -120.  Pass bar NOT met. Every group under 15 = inconclusive.
```

Every number is **[M]** measured or **[I]** inferred. Points = NIFTY futures, 1 lot. No rates anywhere, counts and sums only.
Nothing outside `docs/setup-review/fable-story-review/` and this file was written. No code, data, NOTEPAD or registration touched.

---

## 1. My first principles (written before reading the page's §2–§3)

Full text: `fable-story-review/00_first_principles.md`. Short form, all [I]:

| who | holds | what FORCES them |
|---|---|---|
| option writers | short gamma near ATM | loss on the strike. They defend by writing more; they are forced to cover only when price goes THROUGH. Their cover is fuel. |
| retail option buyers | long premium | time. Quiet is a loss for them. They exit into quiet and chase breaks late. |
| futures positional | inventory | their own average price (VWAP), margin. Trapped inventory is a trend's fuel. |
| stops | resting market orders past swing points | price. They are liquidity for size. |
| market makers | flat | inventory limits: lean on small flow (rotation), step away from one-way flow (trend). |

- **Rotation is the default** because nobody is forced: writers earn only between their strikes and have the size to lean on both.
- **A trend needs a forced player, re-supplied:** losing writers cover AND winners write behind price (the front MOVES), futures inventory builds on the move's side, VWAP itself migrates.
- **A turn:** far from value → the attacker's flow stops producing price → the defender answers → price fails → late chasers become the fuel back.
- **What I said a good method must have** (before reading): cause before effect; only data known at the minute; a killer stated before entry; fade (finite target) kept apart from trend (open target); able to say "nothing today"; not graded on its own days; **quiet means different things to a buyer and a seller.**

The page's chain (location → exhaustion → counterattack → price → positions → labels) is the same physics. That agreement is the main reason METHOD gets 6.

---

## 2. Ratings, with reasons

### METHOD 6 / 10

| | |
|---|---|
| + | The chain of a turn is right, and it says exhaustion is necessary, not sufficient. |
| + | "A read is a forecast with a deadline: story, expectations, killer" is the right object. The tool has no such ledger today (A402). |
| + | Push reads placed correctly as late (A394/A395), writers as effect not cause (A358/A390). |
| − | Stage 2's instrument is FADE-D, and FADE-D needs price to have turned. It is the turn seen through delta, not something before the turn. So stages 2 and 3 are one stage. |
| − | No WHO-IS-FORCED read: a fall on long liquidation (futures OI falling) and a fall on a short build (OI rising) get the same story. |
| − | BREAK is one sentence, for fades only, and "at a location" is undefined. On 11 Nov its own words exit its best trade (§3, attack 2). |
| − | QUIET is undefined in practice (§3, attack 3). |
| − | No expression: quiet pays a seller and bleeds a buyer. She does both. |
| − | Ignores the standing prior: every early exit tested on two years cost points (A385, A321, time stop). The loop is an early-exit machine and says nothing about that. |

### EXECUTION 4 / 10

| | |
|---|---|
| + | Prices, σ, stops, alone points, chapter numbers and the §4 shares all reproduce (§4 below). |
| + | Its SKIP reasons on 11 Nov 12:50 and 13 Nov 10:20 were knowable at the minute. |
| − | Two calls use a fact from after the signal (11 Nov 09:50, 14:02). Marks are counted 5 min earlier than the live tool showed them, everywhere. |
| − | Missed that the live stream posted FADE-D BUY at 13:55 on 11 Nov, before the 13:56 signal it marks WAIT. |
| − | "+327" is hold-to-15:00, not the loop's result. "3/3" counts confirmations that arrived after entry. |
| − | 3 days, read with the endings known, and no out-of-sample check. The blind replay here does not support the TAKE side. |

---

## 3. The attack

### 3a. Re-derived calls, from data cut at the minute

Tool: `fable-story-review/cut.py DAY HH:MM` (bars truncated before bands and triggers are computed; chain to the minute; a footprint mark counts from bar start + 10 min, as the live card showed on 16 Nov: the 09:55 bar's THAKAN was first printed at 10:05).

| signal | page | mine | what was actually known at the close [M] | disagree? |
|---|---|---|---|---|
| 11 Nov 09:50 SELL 25,433 | TAKE: "FADE-D entered 10:10" | TAKE | Lower high 25,459 under 25,467; sellers absorbed 1,784 (rank 100), buyers trapped 645, THAKAN on buyers 749 lots at 25,467 (v2 only). FADE-D: armed, **no entry**. Chain: **no record before 10:00** (OI blind, the page does not say so). Shallow 2.19σ: its own stage 0 says DEEP. | Same call. The stated reason is from 20 min later. |
| 11 Nov 12:50 BUY 25,368 | SKIP | SKIP | 12:10 bar: 4.9× volume, futures OI +1.36 L, BADA seller 2,070, calls written every row, puts cut. Front moved + short build. Note: her live card said **4/4** incl. "Δ −612 → +90" and "PE likh rahe". | Agree. But "no counterattack" depends on which read you ask. |
| 11 Nov 13:56 BUY 25,240 | WAIT: "no counterattack yet" | TAKE by the page's own rule | Message stream: **"13:55 FADE-D BUY · E 25,211f · stop 25,187f"**, written 13:56:39. CLIMAX 2,409 at 13:30. `confluence_log` has no entry for it. | **Yes.** Best +94. |
| 11 Nov 14:02 BUY 25,289 | take small: "ZOR buyers 1,017 at 25,270" | not on that evidence | That mark is the **14:00 bar**. It ended 14:05, was shown live ~14:10. At 14:02 it did not exist. | **Yes: hindsight.** 49 pts worse than 13:56. |
| 13 Nov 10:20 SELL 25,203 | SKIP: room 25 vs risk 58 | SKIP on the same fact | VWAP 25,177, room 26, risk 58. Puts +11 to +36 L a row. | Agree on the day. The RULE fails elsewhere (3d). |
| 13 Nov 10:56 SELL 25,250 | TAKE: THAKAN + BAN SAKTA + FADE-D entry | TAKE, smaller reasons | FADE-D entry 10:45 at 25,260, stop 25,284. High 25,286 at 10:50: **that entry was already stopped.** After THAKAN (10:35 bar) price made a new high. What was real: a 2.2× bar to a new high that failed in 5 min, trapped buyers 114 at 25,285, room 61 vs risk 35. | Same call. "Full story" overstated. |

### 3b. Wrong, circular or hindsight

| # | finding | evidence |
|---|---|---|
| 1 | **FADE-D is a confirmation, not a pre-condition.** | 22 Oct: entry 11:50 at 22,637, 30 min after and 130 pts below the 11:20 signal. 16 Nov: 10:15 vs signal 10:02. 11 Nov: 10:10 vs 09:50. 13 Nov: 10:45, stopped 10:50, signal 10:56. [M] `out_look_fade_thakan_all.txt` + `cut.py` |
| 2 | **The loop would have exited its best trade.** 11 Nov sell from 25,433: at 11:15-11:55 price was back at 25,430-25,439 with THAKAN on sellers (rank 85), buyers absorbing 538 (rank 86), BADA buyer 602. That is "your side tires AND the other side counterattacks". | [M] `cut.py 2026-11-11 14:02 --from 09:50`. Exit ≈ entry; the +220 belongs to her stop, not to the loop. |
| 3 | **"3/3" and "11/11" are found-after-looking counts under 15,** and the 3 are scored at the zone price while the information arrived later. At FADE-D's own entries the same three sum to −20. | [M] the page's own source table |
| 4 | **Circular stage 0.** "DEEP holds on two years" is the location evidence, then both takes are shallow and all five DEEP trades are the losers. The page never says the story read contradicts stage 0. | page §2 vs §5 |
| 5 | **THAKAN is its attacker-tires read and its BREAK read.** On 21 Oct sellers' THAKAN printed at 12:05, 12:10, 12:35 and price made a new low after each. | [M] Arm A, `02_blind_calls_armA.md` |
| 6 | **"Quiet helps a reversion trade" is false as written.** 21 Oct 10:30-11:15: 45 min at −1.2σ on 0.4-0.9× volume after a DEEP buy, no drift to VWAP, then a 609-lot seller push and −40. | [M] Arm A |
| 7 | **Log vs stream disagree.** 11 Nov 13:55 FADE-D BUY is in `msg_2026-11-11.jsonl`, absent from `confluence_log.jsonl`. Any count built on the log (A400, A401) may be missing rows. | [M] both files. Not fixed, only reported. |

### 3c. What is missing

- Who is forced (futures OI: liquidation vs build) as a named part of the story.
- Expression (buy vs sell the option): decides what NOTHING costs.
- The tries count and her TREND check (VWAP untouched 120+ min): 21 Oct's four afternoon buys were all TREND-bad by her own rule.
- A BLIND state per stage. Chain missing before 10:00 on 11 Nov; chain frozen (rows of exactly +0.0) on 13 Oct from 10:05 and 16 Oct from 09:50. A frozen chain reads as "writers flat" = false QUIET.
- The mark lag. 16 Oct 09:41 BUY: the buyers' 657 + 656 lot absorption at the low became known at 09:45, four minutes after the signal. A method that needs the answer BEFORE entry will structurally miss fast turns.

### 3d. Numbers check

| page says | data says | |
|---|---|---|
| §4 P3: 44 / 49 / 4 / 3 | 9,941 / 11,117 / 971 / 651 of 22,680 minutes, 63 days | **matches** [M] `check_numbers.py` |
| §4 is "70-30 measured" | It is distance from VWAP. 12 Nov 12:30-15:00 sits at z −0.9 to −1.4 = "1-2σ", yet the page calls it the 70. Location is not activity. | **does not measure the claim** |
| SHANT = the quiet signature | 32 of 1,575 chapters in P3; 0 on 12 Nov, 0 on 13 Nov, 1 on 11 Nov | **flag almost never fires** [M] |
| "CE / PE oi_chg since the open" | First row 09:16 already carries a reference that is not the open and not the prior 15:29 snapshot either (13 Nov 25,100 PE ref 40.5 L vs prior last row 32.7 L) | **label wrong**; row deltas are fine. Reference = prior final OI [I] |
| DEEP plan 5 trades −191 | −52 −28 −25 −27 −58 = −190 | ok (rounding) |
| two takes +327 | +220 +107 | ok, but see attack 2 |
| 12 Nov "both columns flat ~+165 L, 27-50 pt ranges" | PE flat 174 → 159. CE rose 135 → 172 in the first 90 min. Ranges 27 to 63. | loose |
| "marks counted from the end of their 5-min bar" | live card showed them one bar later (bar start + 10) | 5 min optimistic everywhere |
| 14:02 "≈ flat [I]" | exit 14:15 = +12, 14:20 = −24 | ok |
| P1 / P2 claims in §2, §4 | not re-run here | not checked |

---

## 4. Better it

### 4a. CONFIRM / BREAK / NOTHING per trade type

No clock and no fraction of mine. Every line is an existing piece or her signed rule.

**FADE** (a zone signal; first story = back to VWAP)

| | looks like | action |
|---|---|---|
| CONFIRM | Lower high / higher low against the signal's extreme and a 5-min close nearer VWAP · **a FADE-D entry on her side prints (after entry is normal)** · threatened writers ADD in the row · futures OI falls (the chasers leave) | hold; she may add (her lots) |
| BREAK | **Her stop. Nothing else before VWAP.** | out |
| WARN (not an exit) | ATTACKER STILL FED: threatened writers cover + other side writes behind + futures OI builds, or a BADA initiative against with no answer | no add; if stopped, no re-try on that side until it clears |
| NOTHING, moving | quiet AND each 5-min close nearer VWAP | hold: quiet is doing the work |
| NOTHING, stalled | quiet AND price not nearer VWAP, still beyond 1σ (21 Oct 10:30-11:15) | **bought option: the story is unpaid and theta is running → her call to cut or convert. Sold option / futures: hold with the stop.** |
| PAID | VWAP touched | the first story is over; the trade becomes a TREND trade |

**TREND** (the rest after VWAP, or any with-the-move position)

| | looks like | action |
|---|---|---|
| CONFIRM | the front MOVES with price · futures OI builds the move's way · pullbacks stop at u1 / d1 or VWAP | hold |
| BREAK | **her signed trail only**: TRAIL-VWAP / TRAIL-SIGN once armed (§1m), else her stop | out |
| NOTHING | quiet after a push, front standing still | the 70 has begun: hold what is on; no fresh momentum entry |

**INSIDE THE 70** (no zone signal exists here; the read's job is to say so)

| | looks like | action |
|---|---|---|
| it IS the 70 | QUIET state (4b) · both writer columns adding or flat · VWAP flat · price between the two nearest walls | no trade; name the two walls |
| BREAK of the 70 (the 30 starts) | one bar with volume expansion + BADA initiative + futures OI build + that wall's writers covering (11 Nov 12:10: 4.9×, 2,070 lots, +1.36 L, calls written) | the FIRST zone fade against this event carries the WARN above |
| NOTHING | everything else | wait |

### 4b. One composed QUIET

| part | existing piece | says QUIET when |
|---|---|---|
| levels | `fold.py` ZONE row | "no level born or broken since HH:MM" |
| flow | `fold.py` FLOW row | "no fight in the last N buckets" |
| writers | `fold.py` OI row + `read.py` SHANT | writers stopped adding, both sides |
| toxicity | `fold.py` VPIN row | no one-sided lead |
| location | engine BALANCE | two-sided around VWAP |

- **QUIET** = every READABLE row says QUIET. "Since" = the latest of the rows' own stamps (structure, not a clock of mine).
- **Two kinds:** QUIET-AT-VALUE (BALANCE true) = the 70. QUIET-STRETCHED (beyond 1σ) = a stall; for a fade it is the "NOTHING, stalled" row.
- **Three sentences:** QUIET · ACTIVE (names the row that moved) · **QUIET? (names the row it cannot read)**. A chain whose rows repeat exactly is CAN'T CHECK, never flat.
- **Before it is used:** count it on the record. The page's SHANT marked 32 of 1,575 chapters. If the composed state is as rare it is not her 70 and must be re-cut. Pass bar to state first: it marks the afternoon of 12 Nov and does not mark 11 Nov 12:10-12:40.

### 4c. "Book some at VWAP" and the killer for the rest — measured

`book_vwap.py`, two years, every zone signal alone. Bar stated before the run (`01_PROTOCOL.md`): BOOK ≥ HOLD in P1, P2 and P3.

| period | group | signals | HOLD (her stop / 15:00) | BOOK all at VWAP | half / half | reached VWAP first | rest, her stop | rest, stop at entry |
|---|---|---|---|---|---|---|---|---|
| P1 | DEEP | 422 | +4,331 | +459 | +2,395 | 264 | +3,872 | +5,097 |
| P2 | DEEP | 559 | +386 | −1,053 | −334 | 332 | +1,439 | +2,497 |
| P3 | DEEP | 172 | +362 | −140 | +111 | 100 | +502 | +849 |
| P1 | shallow | 388 | −2,476 | −1,151 | −1,814 | 165 | −1,325 | −26 |
| P2 | shallow | 401 | −1,711 | −1,199 | −1,455 | 171 | −512 | −64 |
| P3 | shallow | 113 | −167 | −86 | −127 | 55 | −82 | −234 |

[M]. HOLD reproduces A390's "at close" figures (+1,855 / −1,325 all signals; DEEP +4,331 / +386).

- **Bar NOT met on DEEP in any period.** All the DEEP money is made AFTER VWAP. Each lot booked at VWAP gives that up. So "book some" is a variance choice: the smallest part she can live with, and it should be shown with its cost.
- **Shallow signals:** booking loses less than holding in all three periods, because holding them loses. Consistent with DEEP sizing, not a new rule.
- **The killer for the rest:** per signal alone, a stop at ENTRY once VWAP has paid kept more than her stop on DEEP in all three periods. **This disagrees in sign with A385** (on the plan's PATH: +4,914 vs +6,530, DEAD). Alone ≠ path: on the path a flat exit frees the slot for the next signal and cuts the trail runners. **Unresolved, not proposed.** Her signed stop stands. Worth one reconciliation run on her word.

### 4d. What goes before entry

| read | status after this review |
|---|---|
| FADE-D entry, THAKAN, BAN SAKTA | CONFIRM after entry. As a gate they arrive late or are already stopped (3b-1). |
| LATE (room to VWAP < her stop distance: the page's 13 Nov 10:20 reason) | **Not a skip.** 14 such signals on the unseen + requested days: alone +297, incl. 21 Oct 09:47 SELL +384, 16 Oct 09:41 BUY +140, 5 Nov 09:38 BUY +175. Near VWAP the trade is a through-value trade; say so, don't skip it. [M] `out_score.txt` |
| **ATTACKER STILL FED** (threatened writers cover + other side writes + futures OI up since the leg began; sign only) | The one read that kept its sign: 6 signals on unseen + requested days, all six negative, −200. On the page's days 2 signals, +94 (12 Nov 10:08 was +126). 8 in all: under 15. It is A392's hypothesis seen from the signal side. **Forward-log line, on her word. Not a rule.** |

---

## 5. Blind replay

### 5a. Protocol (`fable-story-review/01_PROTOCOL.md`, frozen before any cut was opened)

| step | |
|---|---|
| window | `cut.py DAY HH:MM --step` jumps to the next zone signal's close and prints only what was known then |
| call | STORY · CALL (TAKE / SKIP / WAIT) · EXPECT · KILLER, appended to the calls file **in the same shell command, before** the next step runs. No edits after. |
| score | `score.py`: alone (her stop else 15:00), VWAP-before-stop. Counts and sums. Under 15 a group = inconclusive. |
| bars, stated first | B1: TAKE sum > 0 and > the not-taken sum. B2: skips sum < 0. |

**Disclosure.** The brief had me read `out_look_fade_thakan_all.txt` and `out_who_caught.md` first. Those show the ending of every signal from 22 Oct to 16 Nov. A discretionary "blind" read of 2-16 Nov by me would be theatre. So:

- **Arm A, clean:** 12, 13, 16, 19, 21 Oct. Never seen in any file. Read by me, discretionary. No message stream or FADE-D log exists for those days; marks v1 only before 21 Oct.
- **Arm B, the days you named** (2, 3, 4, 5, 6, 9, 16 Nov): a mechanical reader only, rules frozen in the protocol. Its design is still tainted by what I had seen.

### 5b. Arm A — 15 signals, calls written before looking [M]

| day | close | side | px | my call | reason in 5 words | alone | best |
|---|---|---|---|---|---|---|---|
| 12 Oct | 09:29 | BUY | 22,640 | SKIP | late: room 15, risk 64 | −64 | +6 |
| 12 Oct | 10:35 | BUY | 22,518 | SKIP | front moving, short build | −16 | +21 |
| 12 Oct | 11:23 | BUY | 22,436 | SKIP | BADA seller, puts leaving | −26 | +18 |
| 13 Oct | 10:20 | SELL | 22,638 | WAIT | location only, chain frozen | −37 | +74 |
| 16 Oct | 09:41 | BUY | 22,960 | SKIP | late: room 12, risk 52 | **+140** | +194 |
| 16 Oct | 10:38 | SELL | 23,120 | TAKE | climax, sellers absorbed, shelf broke | +20 | +64 |
| 19 Oct | 09:32 | BUY | 23,061 | SKIP | late: room 9, risk 93 | −93 | +104 |
| 19 Oct | 12:26 | BUY | 22,960 | TAKE | climax, THAKAN, absorption twice | −31 | +9 |
| 19 Oct | 13:41 | BUY | 22,915 | SKIP | BADA seller, front moving, TREND | −30 | +6 |
| 21 Oct | 09:47 | SELL | 23,088 | SKIP | late: room 8, risk 47 | **+384** | +426 |
| 21 Oct | 10:29 | BUY | 22,976 | TAKE | liquidation stopped, THAKAN, no answer | −40 | +49 |
| 21 Oct | 12:32 | BUY | 22,774 | SKIP | THAKAN failed twice, TREND | −63 | +26 |
| 21 Oct | 12:56 | BUY | 22,795 | WAIT | no answer, TREND | −53 | +5 |
| 21 Oct | 13:17 | BUY | 22,750 | WAIT | quiet, nothing to read | −30 | +15 |
| 21 Oct | 14:02 | BUY | 22,743 | TAKE | climax, BADA buyer, absorption | −53 | +3 |

| my call | signals | alone sum | |
|---|---|---|---|
| TAKE | 4 | −104 | 3 of the 4 had all three stages on the page |
| SKIP, reason LATE | 4 | +366 | wrong: skipped the two biggest runs |
| SKIP, reason attacker still fed | 4 | −135 | all four negative |
| WAIT | 3 | −120 | all three negative |

**B1 NOT met** (TAKE −104 vs not taken +110). **B2 NOT met** (skips +230, because of LATE). Every group under 15: **inconclusive by rule.**
What it does show, as description: the complete story (location + exhaustion + answer) did not pay on five unseen days; the "attacker still fed" skip and the "nothing to read" wait were on the right side each time; my LATE skip was wrong.

### 5c. Arm B — the mechanical reader on the named days, 25 signals [M]

| call | signals | alone sum |
|---|---|---|
| TAKE | 1 | −24 |
| SKIP-FRONT | 3 | −126 (all three negative) |
| SKIP-LATE | 10 | −69 |
| WAIT | 6 | +143 |
| BLIND (4-5 Nov, no marks) | 5 | +222 |

TAKE fired once: the frozen rule wants a mark KNOWN at the close, and with the bar + 5 lag that is rare. **B1 not met, inconclusive.** Same reader on Arm A's days: TAKE 3 → −63, not taken 12 → +69. On the page's own three days: TAKE 3 → +278, not taken 7 → −97: it fits the days it was thought up on and nowhere else. That gap is the finding.

Full per-signal table with each input: `fable-story-review/out_score.txt`.

### 5d. What a clean blind replay needs next time

1. A reader that has never opened an `out_*` file or NOTEPAD row for the days drawn (a fresh agent, the cut tool only).
2. Days drawn by lot from the recorded days; the list written first.
3. The page's own loop scored as a loop: its exits, not her stop. `cut.py` already steps; it needs a "step N minutes" for managing an open trade.
4. 15 per group before any sentence stronger than "description".

---

## 6. Answers to the page's five open questions

| # | question | answer |
|---|---|---|
| 1 | Real physics or fitted to 17 sessions? | The chain is real physics [I]. The claim that reading it picks the takes is not supported: 4 blind takes −104, and the in-sample takes leaned on late facts. |
| 2 | BREAK of a trend trade, of a trade inside the 70? | §4a. Trend: her signed trail. Inside the 70: there is no trade; the BREAK is the event that ends the 70. |
| 3 | Book-some size at VWAP, killer for the rest? | §4c. Booking costs on DEEP in P1, P2, P3. Smallest part, shown with its cost. Rest: her stop; the entry-stop result conflicts with A385 and is unresolved. |
| 4 | One composed QUIET? | §4b. Five existing rows, "all readable rows quiet", two kinds, three sentences. Count it before use. |
| 5 | How does a reader prove it reads blind? | §5. Tool built and run; result inconclusive and not in the read's favour on the TAKE side. |

## 7. Not proposed (already measured dead)

A385 protecting +1R · A388 structure word as a switch · A390 OI-lead turn as entry · A395 crowd as contrary · A396 BADA trapped as a fade · A398 / A399 cross-index sync. Nothing above re-opens them. The entry-stop column in §4c touches A385 and is flagged as a conflict, not a proposal.

## 8. Files (all under `docs/setup-review/fable-story-review/`)

| file | what |
|---|---|
| `00_first_principles.md` | mine, written before the page's §2-§3 |
| `01_PROTOCOL.md` | the replay protocol, disclosure, frozen mechanical rules, pass bars |
| `cut.py` | the blind window: `cut.py DAY HH:MM [--from HH:MM] [--step]` |
| `02_blind_calls_armA.md` | the 15 calls, each written before the next step |
| `score.py` → `out_score.txt` | mechanical reader + both arms scored |
| `book_vwap.py` → `out_book_vwap.txt` | book at VWAP vs hold, two years |
| `check_numbers.py` | §4 shares, SHANT count, the chain reference |

Run from the tapemap root, one at a time: `python -X utf8 docs/setup-review/fable-story-review/<script>.py`
