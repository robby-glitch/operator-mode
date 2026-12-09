# An AI inside Jarvis: the live reasoner, and "is this the real top" (Fable, Sun 15 Nov 2026)

Her words: "should be incorporte a ai can it able to decode the market live and can reason through it second it can look
at signal can tell us if it can be real top or not".

**[M]** measured (file named) · **[I]** my reading. Counts and points only. Nothing run against the live server, no blind
test run, nothing committed. Companion: `FABLE-JARVIS-REVIEW-2026-11-15.md`, `jarvis-mockup.html` (same folder).

## The answer in five lines

| | Answer |
|---|---|
| A. Live AI | **Yes, as the VOICE. No, as the judge.** It talks from the frame; `execute.py` keeps the word |
| It is already built | `jarvis_voice.py`: fence in code, 80 calls a day, falls back to fixed lines. It has never called a model: every row 6–13 Nov is "engine · no key" [M, `data/jarvis/voice_*.jsonl`] |
| B. Real top or not | **My prior: it fails.** Same numbers the ~50 dead filters read; the split shows after the entry, not at it |
| But it is the money question | 210 trades at the day's extreme +16,018, never stopped; the other 727 −9,489 [M, `out_day_extreme.txt`] |
| So | Test it **once**, blind, staged, bar fixed below. Nothing on the ticket until it passes |

---

## A. The live AI reasoner

### What it can do that the rules engine cannot

| Job | When | Why a model |
|---|---|---|
| **ASK**: answer her typed question from the frame | any time, on her key press | "why no trade", "what is the trail waiting for", "what changed since 11:00". Free-form in, 3 lines out |
| **EVENT LINE**: one sentence at a plan event | ARMED · TRIGGER · opposite signal held · EXIT · DONE | joins the ticket, the grade and the day into words she would say herself |
| **EVENING JOURNAL**: where was the tool wrong | after 15:40, once | reads the day's forward-log row, each voice's changes, her TOOK / SKIPPED. Zero live risk |
| **PRE-OPEN BRIEF** | 09:00–09:15, once | exists (`jarvis_voice.brief`, web items tagged [web]) |
| **WEEKLY REVIEW**: her fills against the plan | weekend | pattern in words: "left 3 of 4 holds before any exit was hit" (counts) |

### What it must never do

| Never | How it is enforced |
|---|---|
| Change, soften or contradict the one word | the word is drawn from `execute.py` by the page; the voice has no path to it |
| Invent, round or compute a number | `jarvis_voice.fence`: numbers only from the card or her question [M, code] |
| Print a %, odds, confidence | `fence` RATE check [M, code] |
| Name an order | `fence` ORDER check [M, code] |
| Speak per candle | today it fires on the ACTION / market word: 32–44 times a day [M, voice logs], and that word changed 17 times in one trade [M, 9 Nov frame]. **Re-hook `changed()` to the plan's state**: about 5 events a trade |
| Give a view while she is IN TRADE | new fence rule: in IN TRADE every reply begins with the plan line verbatim and the exits hit count. Nothing after it may read as a cut |
| Read raw ticks or the tape | it reads the frame only (her 28 Oct split). Latency, cost and invented numbers all start there |
| Block the screen | every call on its own thread; late or failed = the engine's line, said plainly |

### Where it sits in the mockup

| State | Place | What she sees |
|---|---|---|
| WAITING | log panel foot: the ASK box (the `/` command line the live page already has) | silent unless asked |
| ARMED | chart bubble, one line | "ARMED BUY · 2.88σ, DEEP · waits for a 3-min close above 24,875f" |
| TRIGGER | under the ticket, one line, grey | the ticket in a sentence. The ticket is still the thing she reads |
| IN TRADE | **nothing by itself.** ASK only; event line at an opposite signal or an exit | at −18 the only text is the engine's: "stop not hit" |
| DONE | DONE panel, new block JOURNAL, 5 rows | the evening read |

**How much will she read it in a trade: almost never, and that is the design.** Her leak is exiting early. An articulate
voice at the bottom of a pullback is the most dangerous thing I could put on that screen [I]. In a trade she reads the
word, the exit rail and the stop-used bar. The AI earns its place before the trade (ask), at the event (one line) and
in the evening (journal).

### Build, smallest first

| # | Change | Where |
|---|---|---|
| 1 | `changed()` keys on `card.exec.state`, not the ACTION word | `jarvis_voice.py`, ~10 lines |
| 2 | IN TRADE fence rule | `jarvis_voice.fence`, ~8 lines |
| 3 | Evening journal door (reads `data/exec/<day>.jsonl` + the voices' change counts) | `jarvis_voice.py`, one function like `brief` |
| 4 | Her key in `keys/anthropic.txt`, cap in `keys/cap.json` | hers |

The frame must be right first: the voice narrates the card, so it needs the review's items 1–7 (DEEP, grade, hold,
trail) or it will narrate the untested checks.

---

## B. "Can it tell a real top"

### My prior, honestly

| For | Against |
|---|---|
| It can weigh many reads together; the tests took them one or two at a time | 41 facts at the trigger: 11 hold in all periods, about 10 would by luck [M, `grade_tails.txt`]. About 250 reads tried [M, FINAL-CHECK §5] |
| It reads shape (the whole morning), not a threshold | Shapes were tried: two blind AIs agreed on 45 of 60 charts (bar 48), and did not apply their own definitions (25 / 31 of 60 against code) [M, A361–A362] |
| | Winners and losers look the same up to the trigger; they part 3–15 min after [M, `formation.txt`]. Nothing at the band told 13 turns from 31 [M, PLAN §9] |
| | OI speed at extremes does not separate; CVD divergence is inverted [M, oi-lab] |
| | Entry sits a median 34 against 32 points from the extreme on both groups [M, `out_day_extreme.txt`] |

The model gets the same numbers. It has no information the tests lacked; it only has a different way of combining
them. **I expect it to fail.** It is still worth one clean test, because the prize is the whole edge and the test is cheap.

### The blind test (fixed now, before any number is read)

**Population.** Every DEEP signal, 499 sessions: 1,153 signals (422 / 559 / 172) [M, A365]. Not only the 937 taken:
a skip changes which later signal is taken, so the plan is re-walked.

**Inputs, known at the trigger close only, anonymised.** One text block per signal. No date, no weekday, no index
name, no price, no points. Sells are shown as they are; buys are mirrored, so every case reads as "a top".

| Block | Content | Unit |
|---|---|---|
| The morning so far | every 3-min bar from the open to the trigger: open, high, low, close | σ from VWAP at that bar |
| Volume | each bar | × the day's median bar so far |
| Bands | 1σ width per bar | × its width at 09:45 |
| The setup | depth of the extreme, bars from extreme to trigger, try number, tail ✓ / ✗, covering ✓ / ✗ | σ, counts |
| Day context | minutes since open, minutes since VWAP touched, day range so far | minutes; × ADR |
| Yesterday | gap, and yesterday's high / low / close | σ of today's bands at the trigger |
| Futures OI | change since the open, and over the last 30 min | % of the open's OI |
| Options | CE and PE OI change since the open, ATM ± 3 strikes, as relative strikes (−3 … +3) | share of the largest |

Not given: Dext footprint (28 days), anything after the trigger, any outcome.

**Checks on the inputs, before any call:** (1) cutting the day's file at the trigger minute gives the identical block;
(2) 30 random blocks shown to the model with "name the date": it must name none.

**The call.** Exactly one of `REAL TURN` · `NOT A TURN` · `CAN'T SAY`, then one line of reason (logged, never scored).
`CAN'T SAY` counts as take.

**Each signal is called twice**, the two runs independent. A signal counts as NOT A TURN only if both runs say it.

**Pass bar. All of these, or it is dead:**

| # | Bar |
|---|---|
| 1 | The DEEP plan re-walked with NOT-A-TURN signals skipped beats the DEEP line in **P1, P2 and P3**: above +3,582 / +2,114 / +833 [M] |
| 2 | Random skips of the same number per period do as well in **25 or fewer of 500** draws, on all periods together and on P2 + P3 |
| 3 | Drawdown not above 1,034 [M] |
| 4 | At least 15 skipped trades in each period (under that: inconclusive, not a pass) |
| 5 | The two runs give the same call on at least 980 of 1,153 signals |
| 6 | Of the 210 day-extreme trades, it skips fewer than it would by a random skip of the same size (reported as counts) |

**Leak guard.** P3 (13 Aug – 13 Nov 2026) is after the model's training cutoff, if the model is fixed to one whose
cutoff is June 2026 or earlier [I]. So P3 is the period it cannot remember; bar 1 on P3 is not waived for its 132 trades.
The model id is written in the result.

**Stages, to save money.** Stage 1 = P1 only (422 signals, 844 calls). If bars 1–4 fail on P1: stop, dead. Stage 2 = P2 +
P3 (731 signals, 1,462 calls).

**Size and cost [I].** 2,306 calls in full. Each about 3,000 tokens in, 300 out plus thinking: roughly 7 million tokens
in, 1–2 million out. On batch pricing that is tens of dollars, not hundreds; read the exact figure off her rate card
before the run. Stage 1 alone is about a third.

**Who runs it.**

| Step | Who | Sees |
|---|---|---|
| Build the blocks + a separate outcomes file | a script, written and frozen first | everything |
| Make the calls | **a fresh agent**, or a plain API loop, given the blocks only | no repo, no `out_*.txt`, no NOTEPAD, no outcomes |
| Score | the frozen scoring script, run by the coordinator | calls + outcomes |

Not me and not Opus as the caller: both of us have read the outcomes. One run. No prompt tuning after a result; a second
prompt is a second test with its own entry in the ledger.

### If it ever passed: on the screen, under rule 4

| Where | What |
|---|---|
| TRIGGER ticket, one more row under GRADE | `SECOND READ` + a pill: **TURN** · **NOT A TURN** · **CAN'T SAY** · **LATE** |
| Beside it | that call's own record, counts and points: "NOT A TURN · n signals · P1 / P2 / P3 pts [M]" |
| Its effect | NOT A TURN → the ticket turns PAPER, the same grey ticket a shallow signal gets. Never a %, never a score |
| Timing | the call must be back within 20 s of the trigger close [I]; else LATE and the plan's ticket stands |
| First | 60 signals in shadow, logged beside DEEP, before it may grey a ticket. Kill: skipped signals net positive alone after 60 |

---

## C. Recommendation

1. **Build A now, small:** re-hook the existing voice to the plan's states, add the in-trade fence, start with the evening journal and the ASK box. Her key, her cap.
2. **Test B once, after the review's items 1–7 are on the frame,** blind and staged as above. I expect a fail; until a pass, no AI opinion touches the ticket.
3. **Do not let either delay the nine facts** (DEEP, grade, stop, four exits, size) reaching the screen. Those are measured; the AI is not.

## Not checked

- Token and cost figures are estimates [I]; no call was made.
- The model's training cutoff for the run (it decides whether P3 is leak-free).
- The 1,153 count is from A365 (422 / 559 / 172); I did not re-run it today.
- `jarvis_voice.py` read at its header and fence only; never run with a key (the logs say nobody has).
