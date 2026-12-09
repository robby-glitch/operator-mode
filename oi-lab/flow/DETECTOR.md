# DETECTOR — the tape at highs and lows, live, and what it would have said

Clean-room, 23 Oct 2026. Code: `proto/flowlab.py` (1-s stream → per-minute features), `proto/flowdet.py` (states,
replay, population). **[M]** measured, **[I]** inferred. Read `RESEARCH.md §0` first: the stream is a 1-second
conflated snapshot, SENSEX futures are too thin to read, and the population is 19 days (22 Sep – 22 Oct).

## 1. What it answers

At minute *m*, after that minute's ticks: is price at a fresh extreme (same definition as the OI detector: the causal
swing-leg extreme set within 5 minutes, or the 30-minute extreme), and **is the aggression in the extreme's direction
working, being absorbed, or gone?** One word, one Hinglish phrase, the numbers.

## 2. Features per minute (causal, lots)

From `flowlab.flow_minutes`: `vol`, `buy`, `sell` (quote rule vs the previous snapshot, bulk split inside the spread),
`delta`, `cvd`, `trades` (seconds with volume), per-price ladder `{price: [buy, sell]}`, `big` (prints ≥ day-so-far p99
of `ltq`), `spread`, `imb5` = (bid5 − ask5)/(bid5 + ask5), `imb_book` from `tbq`/`tsq`, `aq5`/`bq5` (lots), `ask_pull`/
`bid_pull` (best-level size collapsing ≥ 3× with no trade), `oi` (futures OI from the stream).

Validation [M]: summed to 5 minutes, my delta vs Upstox's own buy/sell split on 22 Oct NIFTY — Pearson 0.92, sign
agreement 75 %, volume ratio 1.000.

## 3. States (W3 = 3 minutes; DR_ON = 0.30; STACK_R = 2; THIN = ½ of the leg's peak minute)

`hitting` = |δ_3| / vol_3 ≥ 0.30 in the extreme's direction, with vol_3 ≥ ½ the day-so-far median 3-min volume.
`extended` = the extreme was set in this minute. `real` = this minute's volume ≥ ⅓ of the typical 3-min volume.

| at a HIGH | condition | Hinglish |
|---|---|---|
| EXHAUST | v_1 ≤ ½ leg-peak minute and δ_1 ≤ 0 | buyers khatam |
| SELL-INTO | extended, real volume, δ_1 < 0, not hitting | upar bech rahe |
| ABSORB | hitting and **not** extended (ask stack noted if aq5 ≥ 2·bq5) | kharidari pach rahi |
| DIVERGE | spot ≥ last swing high and CVD below that swing's CVD, not hitting | upar bina kharidari |
| INITIATIVE | hitting, extended, futures OI "new longs" | asli buyers |
| COVERING | hitting, extended, futures OI "short covering" | short covering, no new longs |
| BUYING | hitting, extended, OI flat/unknown | buyers hitting |
| PULL | ≥ 2 ask pulls in 3 min | upar khaali |
| STACK | aq5 ≥ 2·bq5 | upar deewar |
| SELLING | sellers hitting at the high | — |
| QUIET | else | tape chup |

At a LOW the mirror: EXHAUST (sellers khatam), BUY-INTO (neeche kharid rahe), ABSORB (bikwali pach rahi), DIVERGE,
INITIATIVE (asli sellers, new shorts), LIQUIDATION (long liquidation, no new shorts), SELLING, PULL (neeche khaali),
STACK (neeche deewar), BUYING, QUIET. Futures OI quadrant over 10 minutes as in the OI detector, with the roll-week label.

**Latency:** one second of stream + the minute boundary. Everything is visible at the extreme minute itself; the first
non-quiet read came at or one minute after the extreme in every case below. **False alarms:** the volume floor, the
"real" test, the warm-up (no thresholds for the first ~10 minutes), and the rule that a stack is reported as a stack,
never as support.

## 4. Causal replay — NIFTY (`python -X utf8 -I flowdet.py NIFTY 2026-10-22`)

Forward moves in spot points, + = the extreme held.

### 22 Oct (range day)

| time | extreme | tape | 3-min lots / δ | this minute | book ask/bid | fut OI | then 15 / 30 |
|---|---|---|---|---|---|---|---|
| 09:21 | low 22,591 | **ABSORB** | 1,388 / −681 | 463 / −203 | 16/40 (bid stacked) | — | −10 / +69 |
| 09:22–09:24 | low 22,559 | SELLING (low extending) | 1,356 / −459 | 383 / −184 | 22/26 | — | +62 / **+90** |
| 09:34 → 09:35 | low 22,562 | SELLING → **ABSORB** (δ_1 +6, low not extending) | 672 / −287 | 254 / +6 | 12/18 | roll | +101 / +39 |
| 10:02–10:03 | low 22,590 | **INITIATIVE** (asli sellers, new shorts) — 1,000+ lots hit the bid | 1,440 / −1,014 | 661 / −571 | 15/31 | new shorts | +75 / **+162** |
| **10:04** | low 22,596 | **ABSORB** (sellers hitting, low not extending) | 1,456 / −1,041 | 322 / −98 | 11/21 | new shorts | +65 / +166 |
| 10:32 | high 22,750 | BUYING (extending) | 1,063 / +507 | 507 / +272 | 32/15 | roll | +39 / +11 |
| 10:33 | high 22,752 | EXHAUST | 1,181 / +244 | 498 / −50 | 35/15 | roll | +50 / +7 |
| 10:34–10:35 | high 22,763 | DIVERGE (CVD −3,364 vs −1,998 at the 09:50 high; ask stacked 33/13) | 1,186 / +237 | 324 / +98 | 41/22 | roll | +59 / +12 |
| 11:10–11:11 | high 22,770 | **STACK** (ask 56 → **122** lots vs 25) | 562 / +154 | 388 / +85 | 122/25 | flat | +34 / +46 |
| **11:12** | **high 22,780** | **SELL-INTO** (new high on net selling: 604 lots, δ −116) | 1,100 / +50 | 604 / −116 | 24/33 | flat | +28 / +78 |
| 11:13–11:14 | high 22,783 | **EXHAUST** (149 then 102 lots, δ −3 / −30) | 855 / −149 | 102 / −30 | 16/40 | flat | +24 / **+94** |
| 11:32–11:34 | low 22,734 | STACK → ABSORB → SELLING | 557 / −363 | 146 / −60 | 21/35 | flat | −104 / −93 (fell) |
| 12:52–12:54 | high 22,742 | **BUYING** (2,000 lots in 3 min, δ +1,097) | 1,765 / +1,097 | 696 / +495 | 27/19 | roll | +49 / +98 |
| **12:55** | high 22,738 | **ABSORB** (δ +185, high not extending) | 1,957 / +1,139 | 591 / +185 | 17/22 | roll | +51 / **+110** |
| 13:26 | low 22,616 | ABSORB (bid stacked 16/80) | 646 / −363 | 315 / −264 | 16/80 | roll | +6 / +41 |

What the screen said at the six moments: **09:24** "sellers hitting, low extending" (1,356 lots, δ −459) — then at
09:25–09:26 selling continued and price rose (absorbed); **09:34** "sellers hitting" → **09:35 ABSORB**; **10:03**
"asli sellers (new shorts)" — the tape was right that the selling was real and wrong about where it led; **10:04 ABSORB**
one minute later was the read that mattered (+166); **10:35** DIVERGE with the ask stacked 41/22 after EXHAUST at 10:33;
**11:12 SELL-INTO** (new high on net selling) then **11:13–11:14 EXHAUST**; **12:54 BUYING → 12:55 ABSORB**.

### 21 Oct (trend-down day)

| time | extreme | tape | 3-min lots / δ | this minute | book | fut OI | then 15 / 30 |
|---|---|---|---|---|---|---|---|
| 09:33 | high 23,101 | EXHAUST | 1,017 / +366 | 164 / −50 | 25/26 | short covering | +27 / +101 |
| **09:34** | **high 23,117** | **COVERING** (buyers hitting, fut OI falling) | 1,149 / +431 | 813 / +459 | 72/37 | **short covering** | +58 / **+127** |
| 09:35–09:37 | high 23,115 | **EXHAUST** (387 → 214 lots, δ −8 / −136 / −137) | 1,364 / +401 | 387 / −8 | 27/68 | short covering | +65 / **+143** |
| 09:47–09:49 | low 23,070 | LIQUIDATION → ABSORB → LIQUIDATION | 568 / −222 | 244 / −102 | 96/40 | long liquidation | −45 / **−123** |
| 10:12 → 10:13 | low 22,927 | LIQUIDATION → EXHAUST (sellers khatam) | 971 / −398 | 229 / +25 | 18/15 | long liquidation | +29 / +53 |
| 11:08–11:12 | low 22,946 | **PULL → EXHAUST → STACK (bid 344 lots) → PULL → EXHAUST** | 598 / −46 | 470 / −32 | 37/344 | flat | −54 / **−117** |
| 12:20–12:23 | low 22,706 (day's low) | EXHAUST → SELLING → EXHAUST → **BUY-INTO** (new low on net buying) | 731 / +14 | 378 / +85 | 22/25 | flat | +37 / +37 |

The **09:35 top**: *"short covering, no new longs"* at 09:34 (813 lots bought with futures OI falling), then *"buyers
khatam"* at 09:35 — one minute after the high. The 09:47 low: liquidation in the tape, put writers defending in OI
(OI DETECTOR) — the tape was right, the writers were wrong (−123). The 11:09–11:10 **344-lot bid stack** that was pulled
at 11:11 is the cleanest spoof in the recordings.

## 5. Population — 19 NIFTY days, 1,931 episodes (description, not an edge)

Episodes = runs of the same (extreme, state), read at the first minute; 30-minute forward spot move, + = held.

| at a HIGH | n | median | held>0 | | at a LOW | n | median | held>0 |
|---|---|---|---|---|---|---|---|---|
| **ABSORB** | 69 | **+16** | **47 (68 %)** | | ABSORB | 93 | −8 | 42 (45 %) |
| **COVERING** | 19 | **+29** | **16 (84 %)** | | LIQUIDATION | 16 | −7 | 6 |
| STACK | 59 | +8 | 36 (61 %) | | **STACK** | 50 | **−16** | **18 (36 %)** |
| EXHAUST | 228 | +7 | 136 (60 %) | | EXHAUST | 236 | −4 | 107 (45 %) |
| QUIET | 194 | +11 | 116 (60 %) | | QUIET | 242 | −5 | 104 (43 %) |
| BUYING | 92 | +5 | 52 (57 %) | | SELLING | 132 | 0 | 65 (49 %) |
| SELL-INTO | 44 | +5 | 25 (57 %) | | BUY-INTO | 33 | −6 | 15 (45 %) |
| PULL | 31 | 0 | 15 (48 %) | | PULL | 65 | +2 | 35 (54 %) |
| DIVERGE | 35 | −2 | 15 (43 %) | | DIVERGE | 26 | +2 | 13 (50 %) |
| INITIATIVE | 12 | +14 | 6 | | INITIATIVE | 34 | −8 | 14 (41 %) |

State × futures-OI quadrant (highs): ABSORB + fut OI flat 23/34 (+23); **ABSORB + short covering 14/15 (+16)**;
COVERING + short covering 16/19 (+29); EXHAUST + short covering 14/23 (+17). Lows: ABSORB + new shorts 4/14 (−24);
EXHAUST + new shorts 10/26 (−12). Futures OI alone at highs: short covering 66/94 (+16), new longs 45/79 (+10).

BANKNIFTY (19 days, 1,857 episodes), highs: BUYING 65/106 (+37), STACK 13/22 (+34), ABSORB 39/66 (+17), EXHAUST
133/224 (+11); lows: STACK 22/48 (−16), BUY-INTO 14/36 (−22), ABSORB 66/134 (−5).

**Reading.** On these 19 days the tape separated outcomes at **highs** (absorption, and buying on borrowed money), not at
lows — the sample's lows kept breaking regardless (a bearish stretch: QUIET lows held 43 %). CVD divergence is worse
than nothing. A stacked bid is a warning, not support.

**Pass bar (stated now, judged on future days):** a tape state earns a lean on the live screen only when, over ≥ 15
full sessions and ≥ 30 episodes, its 30-minute held-share beats QUIET on the same days by ≥ 15 points *and* its median
forward move beats QUIET's by ≥ 10 spot points, **separately for highs and lows**. ABSORB-at-highs and COVERING-at-highs
are the two candidates; nothing at lows qualifies yet.

## 6. Where I disagree

- With the footprint folklore that **CVD divergence** calls tops: on 19 days it did worse than a coin (15/35 at highs).
- With "**a stacked bid is support**": at lows it was followed by a break 64 % of the time; the 344-lot stack on 21 Oct
  was pulled within two minutes. Show stacks; never call them floors.
- With **"big prints"** as single trades: the largest NIFTY futures print in a month was 38 lots. Her 198K/300K prints are
  volume-at-price over a bar; define them that way or the tool will never see one.
- With **symmetry**: nothing I built reads lows as well as highs on this sample; a tool that prints the same confidence
  at lows is lying about this period.
- With my own OI conclusion that "flow carried the timing": true, but the flow leg's population is *also* close to
  baseline except for ABSORB/COVERING at highs; the 11:14 and 09:35 tops were read correctly by the *sequence*
  (STACK → SELL-INTO → EXHAUST; COVERING → EXHAUST), which no single state captures. The combined screen shows
  sequences; the tables score single states.

## 7. Build first

1. The per-minute classifier (`flowlab`) on the live `full` stream for NIFTY and BANKNIFTY futures, with the Upstox
   5-minute split as a running self-check (r ≥ 0.85 or the tape goes grey).
2. ABSORB / COVERING / STACK→PULL as the three words on the screen; EXHAUST and SELL-INTO as timing tags.
3. Big-volume-at-price (adaptive p99) and λ (lots per point) beside ABSORB.
4. The options aggressor leg (F26) from option ticks — the upgrade the OI side needs most.
5. "Tape too thin" as a first-class state for SENSEX and late-session BANKNIFTY.
