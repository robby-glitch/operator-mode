# WEAVE — OI and order flow as one instrument

Clean-room, 23 Oct 2026. Code: `proto/weave.py` (the join, the rules, the population), `proto/combined_export.py`,
`mockup/weave.html` (the page). **[M]** measured on 19 NIFTY / BANKNIFTY days with both legs recorded.

## 1. The weave in one paragraph

The tape says **when**, OI says **who**. The tape reads the extreme minute itself from ticks (one second of latency);
OI reads positioning on a 63-second exchange clock and tells you who is standing at the strikes where price is and who
is trapped. So the tape leads on timing and OI confirms on structure. A read exists only when both legs have spoken at
the same minute and the same extreme; if OI is silent the screen prints a tape-only read with a question mark; if the
legs conflict it prints **TEST** and names the conflict, never an average. Between extremes it refuses to call a direction
at all — it shows the two legs' numbers and says "kuch nahi kehna". One price axis, in spot points: strikes are spot,
the footprint is futures mapped to spot by that minute's basis, and every level carries both numbers.

## 2. The rules (`weave.py`)

Legs: OI state ∈ {DEFENDED, RANGE, ROLLING | FRAGILE, COVERING, CHASING, PRESSING, CAPITULATE, FUEL | QUIET};
tape state ∈ {ABSORB, EXHAUST, SELL-INTO/BUY-INTO, DIVERGE | INITIATIVE, BUYING/SELLING, COVERING/LIQUIDATION, PULL |
STACK | QUIET}. WALL = {DEFENDED, RANGE, ROLLING}; DONE = {ABSORB, EXHAUST, SELL-INTO, BUY-INTO, DIVERGE};
REAL = {INITIATIVE, BUYING/SELLING, PULL}.

| OI \ tape | DONE (buyers/sellers finished) | REAL (aggressors working) | COVERING / LIQUIDATION (borrowed) | STACK | QUIET |
|---|---|---|---|---|---|
| **WALL** | **TOP / BOTTOM** — "absorption at the wall" if ABSORB, else "writers there, buyers done" | **TEST** — "wall under real buying: wait for ABSORB (top) or PULL (run)" | TEST — "covering must stop first" | TOP? / BOTTOM? — wall in OI and in the book | QUIET |
| **FRAGILE / COVERING** (calls were the fuel) | **TOP** — "covering pop ended in both legs" | **RUN** — "trapped call writers + new longs (squeeze)" | TEST — "covering pop with no wall: watch for exhaustion" | QUIET | QUIET |
| **CHASING** (late put writers at a high) | **TOP** — "late bulls, buyers done (trapped)" | RUN — "no wall, real buyers" | TEST | QUIET | QUIET |
| **ROLLING** | TOP — treated as a wall | **RUN** — "wall retreating under initiative" | TEST | TOP? | QUIET |
| **QUIET** | TOP? / BOTTOM? — "tape only, weaker" | RUN — "no wall, real buyers" | TEST | QUIET | QUIET |

Mirror at lows with PRESSING/CAPITULATE/FUEL in the fragile row ("liquidation ended in both legs", "trapped put
writers + new shorts").

What it **refuses** to say: a direction between extremes; a TOP on EXHAUST alone when OI is QUIET (it says TOP?);
anything before the first OI update at a new strike (OI tagged "prior"); anything on SENSEX futures flow; a HOLD lean
anywhere — the words are TOP / BOTTOM / RUN / TEST, and §4 says what they were worth.

## 3. The combinations that matter — what they looked like

- **Absorption at a wall.** OI RANGE/DEFENDED + tape ABSORB. 22 Oct 09:21 (both sides writing at 22550–22600; 1,388 lots
  sold, bid stacked 16/40, low not extending) → **BOTTOM**, +69. 09:35 → BOTTOM, +101/+39. 10:57 (calls +9.8 L 2.7×;
  buyers absorbed 22721) → TOP, −31 after +59… the first push failed, the second (11:14) did not; see §4.
- **Trapped writers + aggressive flow.** OI FRAGILE (calls covering, 22650–22750 CE 22–32 L trapped) + tape BUYING
  (12:52–12:54, 2,000 lots) → **RUN** at 12:49–12:51 ("no wall, real buyers"), then **TOP** at 12:55 when the tape
  turned ABSORB. That is the squeeze and its end, in order.
- **A ROLLING wall + initiative flow.** 22 Oct 10:32: OI ROLLING (calls 22700→22750) + tape BUYING → **TEST**, then
  10:33–10:35 RANGE + EXHAUST/DIVERGE → TOP (held, −85). BANKNIFTY 10:34–10:40 ROLLING + delta thin → the OI page's
  NEUTRAL; the tape said the buyers had stopped; −255 followed.
- **Covering pops seen in both legs.** 21 Oct 09:34–09:37: OI CHASING/RANGE (puts +27 L 7.4× chasing the top) + tape
  COVERING → EXHAUST ("short covering, no new longs" → "buyers khatam") → **TOP** from 09:35, −143. 22 Oct 11:09–11:16:
  OI COVERING/FRAGILE + tape EXHAUST / SELL-INTO / EXHAUST → **TOP** "covering pop ended in both legs", −94 to −163.
- **Range vs trend from both.** 22 Oct: by 10:20 the OI said RANGE/ROLLING at every extreme and the tape kept printing
  ABSORB at lows (09:21, 09:35, 10:04) — selling absorbed = range; the straddle's expected move was 99 % used by 11:14.
  21 Oct: OI DEFENDED at 09:47 while the tape said LIQUIDATION with sellers hitting → **TEST** → the wall broke by 123;
  from then on every low read RUN or TEST. The screen's regime word is the *sequence of READs*, not a separate model.
- **Options flow vs futures flow.** Not measurable from these recordings (option aggressor needs option ticks: flow
  RESEARCH F26). Live, the weave's OI leg gets a third column ("who bought the OI"); until then "writers" is inferred.
- **Cross-index.** 22 Oct 11:12–11:15 all three indices printed no-defence OI with done tape; 10:33–10:40 NIFTY TOP,
  BANKNIFTY ROLLING-then-quiet-tape, SENSEX RANGE + buyers absorbed: all three held. Header pills carry the other two
  indices' READ.

## 4. Population honesty — does the weave separate better than either leg? [M]

19 NIFTY days, 2,833 joint extreme minutes, episodes read at their first minute, 30-minute forward spot move,
+ = the extreme held.

| READ at a HIGH | n | median | held>0 | READ at a LOW | n | median | held>0 |
|---|---|---|---|---|---|---|---|
| TOP | 232 | +5 | 134 (58 %) | BOTTOM | 280 | −4 | 129 (46 %) |
| TOP? | 97 | +5 | 57 (59 %) | BOTTOM? | 86 | −6 | 38 (44 %) |
| TEST | 65 | +10 | 40 (62 %) | TEST | 79 | +1 | 41 (52 %) |
| RUN | 92 | +5 | 50 (54 %) | RUN | 157 | −3 | 75 (48 %) |
| QUIET | 227 | +10 | 142 (63 %) | QUIET | 264 | −5 | 111 (42 %) |

**The broad words do not beat the legs.** TOP (58 %) is below QUIET (63 %) at highs; BOTTOM (46 %) is barely above
QUIET (42 %) at lows. The dilution is EXHAUST: it is in DONE, it is the commonest tape state, and alone it is baseline.

**Specific cells do separate** (n ≥ 10, 30 m):

| at a HIGH | n | median | held>0 |
|---|---|---|---|
| **FRAGILE + tape COVERING** (both legs: pop on borrowed money) | 11 | **+29** | **11/11** |
| **DEFENDED + ABSORB** | 10 | **+30** | 7/10 |
| CHASING + ABSORB | 10 | +21 | 8/10 |
| RANGE + EXHAUST | 23 | +26 | 15/23 |
| wall + ABSORB (grouped) | 16 | +23 | 11/16 |
| wall + EXHAUST/SELL-INTO (grouped) | 64 | +16 | 40/64 (63 %) |
| QUIET OI + QUIET tape | 54 | +16 | 41/54 (76 %) |

| at a LOW | n | median | held>0 |
|---|---|---|---|
| **RANGE + ABSORB** | 12 | **+31** | 8/12 |
| **PRESSING + INITIATIVE** (trapped put writers + new shorts) | 15 | **−28** | 5/15 (67 % broke) |
| PRESSING + STACK | 13 | −16 | 3/13 |
| any + STACK | 50 | −16 | 18/50 |
| RANGE + BUY-INTO | 9 | −44 | 2/9 |

BANKNIFTY: wall + ABSORB at highs 10/13 (+23); wall + INITIATIVE at lows 21/53 (−34); wall + ABSORB at **lows 8/24
(−27)** — on BANKNIFTY absorption at a wall at a low broke two times in three.

**Reading, bluntly.** (1) The weave's value is in four or five *specific* combinations with n ≈ 10–20, not in the
broad words; a screen that prints TOP on every wall + any done-tape is no better than printing nothing. (2) The single
most uncomfortable row is **QUIET + QUIET at highs: 41/54 held, median +16** — on these weeks a high reached with no
flow and no writing simply mean-reverted; most of what any signal "adds" at highs is this base rate. (3) Lows are not
the mirror of highs on this sample: absorption at a low broke (NIFTY 42/93, BANKNIFTY 8/24), and the only separating
low reads are *continuation* reads (trapped put writers + new shorts; stacked bids). The screen keeps the mirror
vocabulary because the mechanism is symmetric; the tables say the period was not.

**Pass bar (stated before any new day):** a combination is promoted from "shown" to "leaned" only when, over ≥ 20 full
sessions with both legs, it has ≥ 30 first-minute episodes, its 30-minute held-share beats the same-side QUIET+QUIET
cell by ≥ 15 points, and its median forward move beats that cell's by ≥ 10 spot points. Candidates now: FRAGILE +
COVERING (highs), wall + ABSORB (highs), PRESSING + INITIATIVE (lows, as a continuation read), any + STACK (lows, as a
warning). The weave logs every READ with both legs' numbers so this can be judged without re-reading the day.

## 5. The screen (`mockup/weave.html`)

- **The one read**: ▲/▼, spot and fut with the basis, the READ pill with its Hinglish ("top tikega", "aur chalega",
  "deewar test ho rahi", "kuch nahi kehna"), the why-line, then the OI leg (state + phrase + CE/PE ΔOI and ×) and the
  tape leg (state + phrase + 3-min lots, δ, this minute, book, futures OI quadrant).
- **The two legs — do they agree?**: AGREE / DISAGREE / TAPE ONLY / NO READ, who, when, trapped.
- **One axis**: ATM ± 3 strikes on a spot axis; calls ΔOI (10 min) to the left with ×normal and the who-word, puts to the
  right; in the centre the last 5 minutes of the futures footprint mapped to spot (2-point buckets), buy|sell lots, ★ big
  volume at price; SPOT · FUT on one label; the extreme band outlined in the READ's colour.
- **Strip**: spot, CVD, 1-minute delta, READ markers (green TOP/BOTTOM, red RUN, amber TEST), scrubber.
- **Transcript**: READ · OI · TAPE pills per episode with the why-line — the forward log.
- Screenshots: `shot_weave_1114.png` (TOP from 11:12), `shot_weave_1035.png`, `shot_weave_1003.png` (the 10:04
  ABSORB after a TEST), `shot_weave_21oct_0935.png` (TOP on a covering pop).

## 6. What to build first (the combined instrument)

1. The join on the live clocks: the tape leg every second, the OI leg on the 63-second OI burst, READ recomputed on
   either update; the OI "prior" tag and the tape "warm-up" tag shown in the READ line.
2. The four candidate combinations as the only coloured READs; everything else grey with its numbers.
3. The options aggressor column (flow F26) so "writers" in the OI leg becomes measured.
4. The forward log with the pass bar as the screen's own scoreboard.
5. Extend recorders to 15:40; read the SENSEX leg from options only.
