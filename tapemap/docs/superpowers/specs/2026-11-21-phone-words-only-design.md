# Phone answer: the model writes words, code prints the numbers

**Date:** 21 Nov 2026 (Saturday, market closed) · **Status:** design approved by Mary in session ("Approve"); nothing built.
**NOTEPAD:** A487–A490 hold the measurements this rests on.

## 1. The problem, in what was measured

The phone profile ("my phone", Gemma 4 E4B on the Fold 4's GPU, 4,096-token context, about 11 tokens a second) answers
her questions through `jarvis_voice._phone`. On a normal day that is the MEMORY branch: `MEMORY_SYSTEM` + `daybook.memory`
(story, journal, NOW), and the model is asked for six labelled lines (Day / Memory / Now / Read / Confirm / Cancel).

On 16 recorded NIFTY minutes across 11 days (3–18 Nov), one run each [M]:

| Job given to the model | Right |
|---|---|
| Explain now in 3 lines, NO digits (English) | 16 of 16 clean |
| Explain now in 3 lines, NO digits (Hinglish) | 16 of 16 clean |
| Count the false alarms | 16 of 16 |
| Copy the tool's verdict exactly | 14 of 16 |
| Explain now in 3 lines, with numbers | 14 of 16 |
| Today's six-label answer | 11 of 16 |
| Find the FLOW lots | 5 of 8 |

- Every failure with numbers was an extra digit ("24,8889f", "1,5642", "2026-11113"). The same number broke the same way
  in three jobs on one minute.
- The six-label Cancel line named no condition on any of the 16 ("No.", "None.").
- On the six-label answer its Read repeated the tool's own READ on every minute tried; it never disagreed (A488).
- "Clean" is a code check (no digit, no wrong leg named). Read by eye [I]: the English words-only answers were wrong on 1
  of 16 ("writers are defending" under a "defending writers stopped" verdict) and doubtful on 1; the Hinglish ones wrong
  on 1 and too vague on 3. The slips sat on the in-between verdicts (first sign / writers turning).

So this model is dependable for words and counts, and not for typing numbers or copying a sentence.

## 2. Goal

Mary chose the phone model's job: **explain in plain words**. The phone answer becomes:

```
NOT YET. Sellers pushed but the move was absorbed.          <- the model: at most 3 lines, no digits
Put writers are still defending the up move.
Futures positions have started to close.
PRICE  25,379f · VWAP 25,291f rising                         <- code, from the sheet, character for character
FLOW   sellers pushed -1,317 lots in 15 min · price -8 · price did NOT follow (absorbed)
TOOL'S READ  PAUSE, not a turn: absorbed, but the writers still defend the up-leg.
```

The sample is illustrative: the three code lines carry the sheet's own text, which is longer than shown here.

## 3. Not in this design

- No training, no new model, no order path.
- Profiles not marked `phone` never reach `_phone` (`agent` sends only a phone profile there), so Claude, Gemini and
  the others are untouched. `MEMORY_SYSTEM` and its six labels stay for the screenshot branch.
- The fallback branch (`PHONE_SYSTEM`, fixed in A487), the story narration (A469), the screenshot path (A476,
  `PHONE_LOOK`) and the tool-using agent are untouched.
- **The Cancel line** is dropped from the phone answer. The model never produced one, and no code states it today. It is
  not invented.
- **Hinglish** is left out of this version: it reads well but its content was weaker than the English.

## 4. The parts

### 4.1 A new prompt, `PHONE_WORDS_SYSTEM` (jarvis_voice.py)

Used only when the active profile has `phone` set, in the MEMORY branch, with no screenshot attached. Draft text (the
bench in 4.4 may revise the wording; the rules stay):

> You explain the Indian index market to one options trader, using ONLY the DATA (her tool's story, journal and NOW).
> Answer her QUESTION first: where it is a yes/no question, begin with YES, NO or NOT YET.
> Then say why in plain words: who pushed, what the writers did, whether price followed.
> At most 3 short lines. Write NO digits at all: no prices, lots, times or dates. Her screen prints the numbers under
> your words.
> Your words must agree with the READ line. If it says the writers stopped, are turning, or a turn is forming, say that;
> never say they are defending when the READ says they stopped.
> No percentages, never 'buy now' / 'sell now'.

The user message stays as it is today: `"QUESTION: " + question + "\n\n" + daybook.memory(...)`. The short brief proposed
earlier is dropped: the words-only run used the full memory text and was clean.

### 4.2 Code prints three lines under the model's words

Built from `daybook.sheet(frame)` (the same sheet `memory` already calls), not from the model:

- `PRICE  {pieces.price.state} · {pieces.price.vwap}`
- `FLOW   {pieces.flow.state}`
- `TOOL'S READ  {the sentence of sheet["read"] that starts "VERDICT:", without that word}`

If the sheet is not ok or a piece is missing, that line says so with the reason (rule 6: absence gets a reason, never a
blank). These lines are appended only when the model's reply passed its checks.

### 4.3 One new check: no digits

A phone words-only reply that contains any digit is rejected with the why `fence: the phone wrote a number`. It runs in
`_run`, right after the existing fence, so the voice log row and her screen show the same thing. A rejected reply falls
back exactly as a fence failure does today: the engine's own lines, with the why. (Her next saved AI is tried only when
the phone fails to answer at all, A462; a reply that fails a check does not hop.)

`_run` gets two optional arguments, both off by default so every other caller is unchanged:

- `no_digits` — apply the check above;
- `tail` — code's own lines to append to a reply that passed.

`_phone`'s MEMORY branch passes `system=PHONE_WORDS_SYSTEM, no_digits=True, tail=<the three lines>, max_lines=3`.

### 4.4 A bench in the repo: `tools/phone_bench.py`

Today's scratch scripts made into one tool. It builds recorded minutes with `tools/jarvis_agent_replay.frame`, sends the
phone path's prompt and data straight to the active profile (no voice log, no cap, key never printed), and prints:

- counts: replies with a digit, replies naming the wrong leg, replies over 3 lines;
- every reply on an in-between verdict (first sign / writers turning / turn forming) beside the tool's verdict, for
  reading by eye.

Never in market hours (it loads recorded days and ties up the phone). It is a check on a model's wording, not a backtest:
it reads no outcome and searches for no edge.

## 5. Errors

| What happens | What she gets |
|---|---|
| The model writes a digit | the reply is dropped; the engine's own lines, with the why |
| The model writes more than 3 lines | the existing fence rejects it (max_lines); the engine's own lines, with the why |
| The phone is unreachable or slow | unchanged: `_run`'s hop to her next AI (A462) |
| The sheet is not ok | unchanged: `daybook.memory` returns nothing and `_phone` takes the fallback branch |
| A piece of the sheet is missing | that printed line says what is missing and why |

## 6. Tests

- `test_jarvis_voice.py`, with the injected provider (the existing seam): a reply with a digit is rejected with the new
  why; a clean reply comes back followed by the three code lines; a missing sheet piece prints its reason; the
  screenshot branch still gets `MEMORY_SYSTEM` and no tail.
- The bench is the check on the model itself; pytest cannot say whether a model's words are right (rule 9).

## 7. Pass bar (stated 21 Nov, before any run with the new prompt)

On every recorded minute of the bench's grid with `PHONE_WORDS_SYSTEM` (47 minutes on 13 days as of 21 Nov, 17 of them
on an in-between verdict):

1. zero replies with a digit;
2. zero replies naming the wrong leg;
3. on the in-between verdicts, every reply read by eye agrees with the tool's read.

If any fails, it does not go live; the failures are reported and the prompt is revised and re-run. Under 15 in-between
minutes is too few to call point 3 either way and is reported as such.

## 8. Size

One prompt constant, two optional arguments on `_run`, a few lines in `_phone`'s MEMORY branch, one tool file, four
tests. Live after her restart, on a phone profile only.
