# PS4 blind read: can the 9B form its own read from the facts? (design, 22 Nov 2026)

Approved by Mary in chat on 22 Nov ("Its own market read", "Approve design"). An experiment, not a feature: nothing in TapeMap
changes, nothing goes live, no order path.

## Why

The PS4's Qwen3.5-9B (Garlic LLM 1.20, `http://192.168.29.5:8080/v1`, 16K context) explained the tool's read about as well as
the phone and better on Mixed minutes (`data/phone_bench_2026-11-22_ps4.txt`). Mary wants to know whether it can JUDGE: read
the market from the facts itself, and where its reasoning breaks.

Two measured facts shape the test [M, 22 Nov]:
- The API has no thinking (tried `enable_thinking`, `chat_template_kwargs`, `/think`, `thinking`; also after she switched
  thinking on in the app). Asked plainly it answers first and reasons after: a sum whose answer is 12 came back 17, 16, 21, 14.
  Told to write WORKING first and the answer last, it gave 12 on 3 of 3.
- A recorded minute's day memory is about 3,500 characters (about 1,200 tokens), so the window is mostly empty.

## What is tested

Whether the model can APPLY her reading method to the measured facts of a minute and reach a read, without seeing the tool's
read. It is told the method's vocabulary (below); it is not asked to invent a method. The reference is the tool's verdict for
the same minute. Agreement with the tool is not proof of being right: where they differ, Mary judges.

## Input: the day memory with the tool's judgement removed

Source: the 47 recorded minutes already used by the bench (3–20 Nov × 10:15 / 11:45 / 13:15 / 14:30, those with a day memory),
from the session's `mem_cache.json` (copied next to the script).

Removed (every place the tool's judgement appears):
1. the header's `TapeMap's word now: …`;
2. each story leg's ending `→ writers backed the move` / `→ writers leaned against the move`;
3. in each JOURNAL line, the verdict text and any `→ FALSE ALARM: …` / `→ CORRECT WARNING: …` note (time, price, calls / puts
   state and futures OI stay);
4. `· Sides: REAL` / `· Sides: FAKE` on the WRITERS line;
5. the whole SETUP line (leg word, plan state, her trade);
6. the whole READ line, except its first sentence, kept as `THE MOVE  the up-leg from 10:44 (257 pts)`: which leg is being
   judged is structure, not judgement.

Kept: price, VWAP, swings, who pushed and how many lots, whether price followed, CVD, futures OI, call and put writer states,
levels.

Guard: after stripping, the script stops if any of these remain in the text: `VERDICT`, `TapeMap`, `backed the move`,
`leaned against the move`, `FALSE ALARM`, `CORRECT WARNING`, `Sides:`, `PAUSE`, `First sign`, `TURN FORMING`, `Mixed:`,
`is real`.

## Output asked of the model

System prompt: the method's basics in plain words (put writers defend an up-leg, call writers defend a down-leg; a push that
price does not follow is being absorbed), then the format. The format is repeated at the END of the user message, because
small models follow what comes last (17 of 17) and ignore system-prompt rules (0 of 15).

WORKING, four numbered checks in this order:
1. who pushed in the last minutes, and did price follow;
2. what the writers defending the move did;
3. what the writers on the other side did;
4. what futures OI did.

Then one last line `READ: ` + exactly one of:

| Label | Meaning given to the model | Tool verdicts it stands for | Minutes |
|---|---|---|---|
| DEFENDED | the move's own writers still defend it; not ending | PAUSE · the leg is real | 15 |
| WARNING | the defending writers stopped, or the other side's writers started; price has not failed | First sign · the writers are turning | 15 |
| TURN FORMING | the writers turned AND the push with the move is failing | TURN FORMING | 2 |
| NOT CLEAR | the pieces contradict each other | Mixed | 15 |

Only 2 minutes are TURN FORMING: too few to say anything about that label.

## Run

- One scratch script, `.superpowers/sdd/scratch-2026-11-22/ps4_read.py`; it goes into `tools/` only if the result earns it.
- Refuses to run in market hours (weekdays 09:00–15:45), like the bench.
- Each minute asked TWICE (sampling is on: the same sum gave four different first answers), `max_tokens` 500. 94 calls, one
  at a time (Garlic serves one request at a time), stop after 3 calls in a row with no answer.
- A reply with no `READ:` line, or a label outside the four, counts as "no clear read"; it is never guessed.

## What comes out: `data/ps4_read_2026-11-22.txt`

- Counts only, never a rate: a table of the model's read against the tool's read (4 × 4, plus "no clear read"), for each of
  the two tries; and how many minutes changed read between the tries.
- For every minute where either try differs from the tool: the stripped facts' NOW block, the model's WORKING, its read and
  the tool's verdict, one after another, for Mary to judge.

## What it does not do

- It does not look at what price did afterwards. Scoring a read against the later move is a backtest with a hit rate, which
  the stop rule and "never print a hit rate" forbid.
- No TapeMap code, profile or prompt changes. No commit.

## After the first run (not designed here)

Read the disagreements. If the working shows a missing input, add that input to the stripped memory (there is room for about
ten times more) and run again; add data because a failure calls for it, not because the window has room.
