# Jarvis at the turns: 13 days of NIFTY (2–20 Nov 2026)

Her ask (20 Nov, after the close): check other days where we have Jarvis's read, read the data at those points, find where Jarvis falls short as a trader and from first principles, how he reaches his conclusion versus how I reach mine, and how to make his read better.

Everything here is [M] from `data/jarvis/call_<day>.jsonl` (his word, his action, his pieces each minute), `data/tape/fut1m_NIFTY_<day>.json` (1-minute futures) and `data/tape/tape_NIFTY_<day>.jsonl` (Dext 15-minute bars).
- A **turn** is a reversal of 60 points or more on 1-minute closes. That size was chosen for this review only, not as a rule.
- Counts only, never a rate. Under 15 rows in a group means inconclusive.
- The scripts are in the session scratchpad: `jarvis_turns.py`, `exhaust.py`.

## 1. What he gets right

- **The day word (structure: TREND ▲ / ▼, RANGE) is his strongest read.** On 20 Nov it said TREND ▲ from 10:38 to the close and never flipped, and it was right. The line under it rose with each higher low (25,454 → 25,484 → 25,736f).
- **He held his lean through 10 pullbacks** that ended where his lean already pointed.

## 2. Where he falls short

| Shortfall | The rows |
|---|---|
| **He cries turn at the pullback low.** | On all 10 pullbacks he held through, his action word said WATCH or PALAT? in the 10 minutes before the low. Examples: 2 Nov 11:51; 3 Nov 12:19 and 14:26; 4 Nov 14:08; 6 Nov 11:00 and 14:08; 13 Nov 13:26; 20 Nov 12:57 and 14:38. Across 13 days, 72 of 129 PALAT? episodes saw no 30-point move against his lean in the next 60 minutes. |
| **He is late at the real turns.** | On 28 turns against his lean, the lean flipped a median of 30 minutes and 74 points after the turn (range 5–125 minutes). Worst: 12 Nov 10:00 (125 min, 129 pts), 2 Nov 10:54 (121 min, 90), 9 Nov 12:31 (94 min, 75), 16 Nov 10:46 (83 min, 72). |
| **His warning is noise.** | On 17 of those 28 turns a WATCH or PALAT? came in the 10 minutes before. But he says those words all day: the action word changed **35–74 times a day**. A warning that is always on warns of nothing. |
| **At real tops his pieces still said "with".** | At 17 Nov 12:00, all 7 readable pieces said "with" (speed blind). At 16 Nov 12:11, all 8 said "with", and 12 Nov 10:00 was mostly "with". The pieces read who is positioned and who pushed in the last minutes. That is the fuel already spent, not whether it is running out. |
| **The plan ignores his word.** | 20 Nov 10:57: the plan sold 19 minutes after he said TREND ▲ and was stopped (−40.2). The plan's trend check is a 120-minute VWAP clock, not his structure. |

## 3. How he reaches a conclusion, and why it fails

- **Votes, not weights.** He counts up to 8 pieces as with / against / flat: sides, writers ±7, wall ahead, answer, trapped, futures OI, speed, all three indices. A piece that moved 36 lots votes the same as one that moved 1,000.
- **Short windows.** Most pieces read the last few minutes. So in a pullback they turn "against", the count tips, and PALAT? fires at the pullback's end. That is the worst place for it, because it is the best re-entry.
- **Fraction lines.** "PALAT? if back past X (0.35 of the leg)" and "PALAT at Y: the lean ends there" are fractions of the leg. A healthy trend pullback often retraces about a third, so the 0.35 line sits where pullbacks end. A real turn has to go deeper before the lean flips, which is why he is late. This also breaks her standing rule: no clock or fraction rules.
- **Nothing reads the end of the push.** No piece asks whether the last push at the extreme was big, small or failing.

## 4. How I read it (the same data, in this order)

1. **Structure first.** The trend stands until the last higher low (or lower high) breaks. A pullback that holds it is a pullback.
2. **Location.** Where price is against her bands and VWAP.
3. **The push at the extreme, sized against today's typical.** Is it being fed, drying up, or absorbed? Effort means points per lot.
4. **Who is committed.** Writers and futures OI, read as confirmation, never as the trigger.

On 20 Nov this order got 12:53 and 14:35 right. I broke it at 13:22: I took fresh shorts plus quiet put writers as a turn while the structure still held, and price made a new high. That is the same mistake Jarvis makes.

## 5. The push at a new extreme: what the 13 days show

At every 15-minute Dext bar that made a new day high or low, did price turn 60 points before going 20 points past the extreme?

| The bar that made the new extreme | Turned | Went on |
|---|---|---|
| A **strong push** (above today's typical, not the day's record) | 4 | **18** |
| **Climax** (the day's record push with the move) | 3 | 7 |
| **Dry-up** (push under today's typical) | 15 | 16 |
| … dry-up, then the next bar pushes **against** with typical size and the extreme holds | **3** | 1 |
| … dry-up, then the next bar is quiet or with the move and the extreme holds | 7 | 6 |
| … dry-up, then a new extreme anyway | 3 | 9 |

- **A strong push at a new high means fed, don't fade (18 to 4).** This is the clearest read in the data, and Jarvis does not say it.
- **A climax alone is not a top (3 to 7).**
- **A dry-up is a coin toss on its own.** With an against-bar after it and the high held, it went 3 to 1. That is her 17 Nov pattern (A420), but 4 rows is far too few.

## 6. Proposals (each needs her word; none is built)

1. **Anchor the action word on structure.** While the last higher low (lower high) holds, say PULLBACK with its points and the line, never PALAT?. PALAT? only when that line breaks, or after a dry-up plus an against-bar with the extreme held. This replaces the 0.35 and "PALAT at" fraction lines. It targets the 72 false PALAT? episodes and the 10 alarms at pullback lows.
2. **Flip the lean when the structure breaks**, not at a fraction line. This targets the 30-minute / 74-point lag.
3. **Size every piece against today's typical** (as the sheet now does, A478). Under typical is "quiet", not a vote.
4. **Add a PUSH piece at the extreme:** FED (strong push at a new extreme), DRY (under typical), AGAINST (the next bar pushes back, extreme held). Log it forward. A turn call from it waits for 15 rows.
5. **Hold the action word until the structure or the push changes.** Today it changes 35–74 times a day.
6. **Let the plan's TREND skip read his structural word**, not the 120-minute VWAP clock. That is a signed rule (A313 / A371), so changing it is a new registration. Her first-15 rows (A479) belong in the same question.
