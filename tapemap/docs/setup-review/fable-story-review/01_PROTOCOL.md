# Blind-replay protocol — frozen 17 Nov 2026 BEFORE any replay cut was opened

## Honest disclosure (what the reader had already seen)
Before this file was written the reader (Fable) had read, as the brief required:
`out_look_story_days.txt` (11–13 Nov chapters), `out_look_fade_thakan_all.txt` (every zone signal 22 Oct–16 Nov WITH its
"alone" points), `out_who_caught.md` (the turns of 2–16 Nov), NOTEPAD A383–A403.
So for **22 Oct–16 Nov the reader knows the endings**. A discretionary "blind" call there would be theatre.

Therefore two arms:

| arm | days | reader | why it is honest |
|---|---|---|---|
| A. CLEAN | 12, 13, 16, 19, 21 Oct 2026 (the five latest days with footprint marks that appear in NONE of the files above) | Fable, discretionary, from `cut.py --step` only | endings never seen; list fixed here before opening any of them |
| B. REQUESTED (2, 3, 4, 5, 6, 9, 16 Nov) | the days the brief names | a MECHANICAL reader (`mech.py`), rules frozen below, no discretion | endings seen, so no human judgement is allowed; the rules were written from `00_first_principles.md` + the page, before the run. Still tainted in DESIGN (the reader knew "THAKAN alone lost 11", "FADE-D beside = won 3") — said plainly |

Arm B is also run on the Arm A days and on 11–13 Nov (in-sample, shown apart).

## What the window shows (cut.py)
Only data known at the END of the signal's closing minute: 1-min futures bars (bands and triggers recomputed on the
truncated day), chain rows to that minute, footprint marks from bar start + 10 min (bar end + 5), v2 marks first row
only, messages with t <= cut, FADE-D log bars with close <= cut. Oct days have no message stream and no FADE-D log.

## Arm A — what is written at each signal, BEFORE stepping
```
DAY HH:MM SIDE px | CALL: TAKE / SKIP / WAIT
STORY: attacker, defender, where (one line)
EXPECT: 2-3 things, each with a structural deadline (before VWAP / before a new extreme)
KILLER: the one fact that says the story is wrong (besides her stop)
OPEN TRADE (if any earlier TAKE is still open and not stopped as far as the window shows): HOLD / BOOK / EXIT + why
```
The step command for signal k+1 is issued in the same shell command AFTER the call for k is appended to `02_blind_calls_armA.md`.
Nothing is edited after stepping (mistakes stay).

## Arm B — the mechanical reader, frozen
For a zone signal, S = +1 BUY (fading a fall), −1 SELL (fading a rise). All inputs at the cut.

| name | definition | source |
|---|---|---|
| ROOM | S × (VWAP − entry), points to value | 1-min bars |
| LATE | ROOM < her stop distance (risk) | — |
| FRONT MOVED | over the last 15 min, ATM±400: the threatened writers' OI fell (SELL fade: CE; BUY fade: PE) AND the other side's OI rose AND futures OI rose since the leg's start (last VWAP touch). Sign only, no size. Chain missing = UNKNOWN, never false | chain, futures OI |
| THAKAN | a v1 `exhaustion` mark with side == S, within 1σ of the signal's extreme, bar start >= the leg's start, known (bar start + 10 <= cut) | ofd_marks |
| ANSWER | a v1 `absorption` or `initiative` mark with side == S, bar start >= the extreme's 5-min bar − 5, known; OR the FADE-D log's same-side episode: an entry known and not yet stopped, or its last known bar `b.ok` (delta turn) | ofd_marks, confluence_log |
| ATTACK ALIVE | a v1 `initiative` mark with side == −S, size >= 495 lots (her BADA), in the last two KNOWN 5-min bars | ofd_marks |

Call, first match wins:
1. LATE → SKIP-LATE
2. FRONT MOVED → SKIP-FRONT
3. ATTACK ALIVE and not ANSWER → WAIT
4. THAKAN or ANSWER → TAKE
5. else → WAIT (location only)

No marks record that day → rules 3–4 cannot run: call = TAKE? NO: call = BLIND (never a zero).

## Scoring — stated before reading any outcome
Per signal [M]: `alone` = her stop (the signal's extreme) else the 15:00 close, 1 lot, futures points (execute._alone, the
page's own yardstick) · VWAP-FIRST = did VWAP print before the stop.
Report: counts and point sums per call group, per arm. **No rate of any kind.**

Pass bars (before the numbers):
- B1 (reader adds something): TAKE group's alone sum > 0 AND greater than the (SKIP + WAIT) group's sum, on Arm A and on Arm B separately.
- B2 (skips are right): SKIP-LATE + SKIP-FRONT group's alone sum < 0.
- **Any group under 15 signals = INCONCLUSIVE whatever the sums say.** With ~5–7 days per arm this is the likely result;
  the replay's job here is to show the PROTOCOL working and to leave a ledger a forward record can extend.

## Separate measurement — "book some at VWAP" (open question 3), pass bar stated first
`book_vwap.py`, two years (lab.load), per zone signal alone: HOLD = her stop else 15:00; BOOK = exit at the first VWAP
touch, else as HOLD. Half-and-half = the mean of the two.
Bar: BOOK >= HOLD in point sum in EACH of P1, P2, P3, for DEEP signals and for all signals. If not met: booking at VWAP
COSTS points and is a variance choice (her lots, her call), not an edge; the note must say what it costs.
