# Futures OI with the volume profile, aspect by aspect (Sat 14 Nov 2026)

Her ask: "future oi with volume profile study we did and see what comes out of it … 1. entry after entry 2. holding
reading the market movement 3 target or exit 5.6 if data is lining up add to the position and 7 adding anything to skip
rule . and if we are any loosing trade so understand it early and cut our losses early".

Script `docs/setup-review/fable/futoi_profile.py`, full output `out/futoi_profile.txt`. Read-only. Futures points, fills
at the level, no slippage. **[M]** measured, **[I]** my reading. Counts and points only.

**The short answer.** Together, futures OI and the profile give her **one size read and one add rule**. They give
**no better entry, no target, no skip and no early cut**. Every early cut costs points, and the trades that look worst
15 minutes in (under water, OI building against her) are the ones that still pay.

---

## How it was tested

- 499 sessions, 2,055 zone signals, 27 Sep 2024 – 13 Nov 2026. P1 = design (Sep 24 – Aug 25), P2 = holdout (Sep 25 – 12 Aug 26), P3 = 13 Aug – 13 Nov 26.
- Two lines. **PLAN** = her hold + trail 150, GAP off: 1,499 trades, +2,829 (P1 +1,196 / P2 +521 / P3 +1,111), drawdown 1,462. **DEEP** = PLAN taking only extremes ≥ 2.33σ: 937 trades, +6,530 (+3,582 / +2,114 / +833), drawdown 1,034. Both reproduced exactly before any test ran.
- **Every definition was written in the script's header before any outcome was read.** OI cuts come from P1 values only (−0.05% / +0.53%). Nothing was re-tuned after looking. One bug was found and fixed after the first run: the resting-order entry (E2) filled on the wrong side; the numbers below are from the corrected run.
- Every rule runs on the **whole path** (one position at a time, later signals react to the change), not on a split of trades.
- Controls: random skips 200 draws, random sizes / adds 500 draws.

**The reads, in her words**

| Read | Meaning | Known when |
|---|---|---|
| COVERING | The push into her zone was made by positions closing: futures OI fell over the 30 min in, or the day's OI is down with price on the move's side (A359) | trigger close |
| RISE | Futures OI rose into the push (new positions made it) | trigger close |
| AGAINST value | SELL above yesterday's VAH, or BUY below yesterday's VAL (futures) | trigger close |
| INSIDE / WITH value | Entry inside yesterday's value / BUY above VAH, SELL below VAL | trigger close |
| dPOC FOLLOWED | Today's developing POC has moved beyond VWAP on the push's side | trigger close |
| OI-UP / OI-DOWN | Futures OI now against its value at her entry minute | any minute after |

---

## 1. Entry after the trigger

| Test | PLAN, change P1 / P2 / P3 | DEEP, change P1 / P2 / P3 | Verdict |
|---|---|---|---|
| Enter at the trigger close (today) | base | base | **KEEP** |
| E1 wait for a 3-min close on her side of the entry | +652 / −1,145 / −786 | −195 / −1,705 / −54 | **NO** |
| E2 resting order half-way back to her stop (15 min) | −78 / +1,253 / +466 (881 trades, drawdown 1,091) | −1,528 / +299 / +6 (507 trades, drawdown 527) | **NO on DEEP** · note for the 1-lot shallow line |
| E3 wait for futures OI to drop below its trigger value | −412 / −674 / −523 | −840 / −1,709 / −38 | **NO** |
| E4 wait (E1) unless COVERING | −738 / −1,008 / −30 | −583 / −1,246 / +473 | **NO** |
| E5 wait (E1) only when AGAINST value | +284 / −995 / −1,065 | −577 / −1,322 / −775 | **NO** |

- Waiting for confirmation gives up the entry price and drops the fast winners. It lost in the holdout on both lines. [M]
- The resting order gets a better price and halves the drawdown, but on DEEP it misses 430 trades. The ones that never come back to it are the clean winners. It failed its design period on DEEP. [M]
- OI and the profile do not say which signals deserve a wait (E4, E5). [M]

## 2. Holding: what during the trade says keep holding

Trades still open 30 min after the entry. "Rest" = points from that minute to the trade's end. [M]

| State at +30 min | PLAN trades · rest (P1 / P2 / P3) | DEEP trades · rest (P1 / P2 / P3) |
|---|---|---|
| Her side of entry, OI-UP | 287 · +1,049 / −175 / +369 | 202 · +1,710 / +725 / +161 |
| Her side of entry, OI-DOWN | 217 · −738 / +318 / +175 | 143 · −409 / +124 / +514 |
| Wrong side, OI-UP | 128 · +307 / +417 / +347 | 73 · +461 / +463 / +88 |
| Wrong side, OI-DOWN | 75 · −124 / −123 / −38 | 50 · +224 / −90 / +103 |

| Hold rule (whole path) | PLAN, change P1 / P2 / P3 | DEEP, change P1 / P2 / P3 | Verdict |
|---|---|---|---|
| Her hold + trail as it is | base | base | **KEEP** |
| Read: OI-UP after her entry = more left in the trade | see table | see table | **CANDIDATE as a hold text** (not a rule) |
| H1 no flip on an opposite signal while in profit and OI-UP | +974 / +661 / +73, drawdown 1,462 → 2,484 | −337 / −154 / −165 | **NO** |
| H1p the same on price only | +679 / −41 / −604 | −198 / −1,251 / −981 | **NO** |
| H2 the trail's VWAP exit waits while OI-UP | +147 / −14 / 0 | +81 / −14 / 0 | **NO** (nothing in it) |
| AGAINST-value trade back inside yesterday's value at +15 | 26 trades, rest +115 | 18 trades, rest +93 | too few to say |

- **OI-UP after her entry is the hold read.** New positions are opening while the trade is on. With price on her side, the rest of the trade paid in 5 of 6 period cells; with price still against her it paid in **all 6**. OI-DOWN (positions closing) left little: the move was running out of people. [M]
- It does not survive as a mechanical rule: H1 adds on PLAN but nearly doubles the drawdown, and costs on DEEP in all three periods. Use it as a line of text beside her hold voice, not as a change to the exits. [I]

## 3. Exit / target: profile levels against her trail

| Target (first touch) | PLAN, change P1 / P2 / P3 | DEEP, change P1 / P2 / P3 | Verdict |
|---|---|---|---|
| Her trail (150 + range used, VWAP close) | base | base | **KEEP** |
| T1 VWAP at the trigger, all out (touched on 363 of 727 DEEP trades) | −689 / −1,044 / −1,078 | −1,459 / −2,160 / −924 | **NO** |
| T1 half out | −296 / −593 / −536 | −847 / −1,134 / −495 | **NO** |
| T2 yesterday's POC / VAH / VAL, all out (touched on 107 of 557) | −889 / +571 / +199 | −753 / −214 / −99 | **NO** |
| T2 half out | −458 / +277 / −42 | −442 / −55 / −83 | **NO** |
| T3 today's developing POC, all out | −1,349 / −1,098 / −438 | −1,362 / −1,407 / −188 | **NO** |
| T3 half out | −558 / −530 / −297 | −691 / −652 / −122 | **NO** |

- Every profile target costs points on DEEP in every period. VWAP is the worst: half of her trades touch it and then keep going. [M]
- Yesterday's levels are only reached on about 1 trade in 5 that has one ahead. They are the "wall ahead" she already shows, not an exit. [I]

## 5–6. Add to the position / size when the data lines up

**Size at the entry** (x2; the trades do not change; "extra" = the extra units' points) [M]

| Size rule | PLAN extra P1 / P2 / P3 · random as good | DEEP extra P1 / P2 / P3 · random as good | DEEP drawdown | Verdict |
|---|---|---|---|---|
| x2 COVERING (A359) | +1,296 / +550 / +754 · 40/500 | +1,955 / +261 / +1,272 · 57/500 | 1,034 → 1,291 | **KEEP as candidate** |
| x2 COVERING **and not AGAINST value** | +1,678 / +314 / +367 · 13/500 | +2,322 / +209 / +532 · 18/500 | 1,034 → 1,305 | **CANDIDATE, the better form** |
| x2 COVERING and AGAINST value | −373 / +3 / +203 · 372/500 | −367 / −51 / +556 · 428/500 | — | **NO** |
| x2 not AGAINST value (profile alone) | +1,795 / +516 / +927 · 31/500 | +3,333 / +1,070 / +282 · 103/500 | 1,034 → 2,073 | **NO** (drawdown doubles) |
| Tier 1 + COVERING + not AGAINST | +3,091 / +1,066 / +1,681 · 5/500 | +5,288 / +1,331 / +1,554 · 48/500 | 1,034 → 2,321 | **NO** (drawdown more than doubles) |

- **The profile sharpens the OI size read.** A covering push pays double only when her fade is not fighting yesterday's value. Covering pushes AGAINST value add nothing. On DEEP: 205 extra units for +3,063 (about 15 points per extra unit, against 7 per trade on the line). [M]
- Honest limit: the holdout is thin (+209 on DEEP, +314 on PLAN). Positive in all three periods on both lines, but P1 carries it.

**Adding after the entry** (+1 unit at the bar's close; the stop for everything stays at the extreme) [M]

| Add rule | PLAN extra P1 / P2 / P3 | DEEP extra P1 / P2 / P3 | DEEP drawdown | Against random trades doubled at entry (DEEP) | Verdict |
|---|---|---|---|---|---|
| A1 first 3-min close beyond VWAP her way | +811 / +879 / +697 (818 adds) | +2,957 / +1,734 / +791 (560 adds) | 1,034 → 1,457 | 25/500 | **CANDIDATE** |
| A2 +15 min, back inside 1σ, her side of entry | +884 / −208 / +448 (350) | +1,614 / +876 / +59 (185) | 1,034 → 1,202 | 33/500 | CANDIDATE, weaker |
| A0 +15 min, always (control) | +1,363 / +7 / +901 (1,050) | +3,190 / +1,417 / +653 (662) | 1,034 → 1,876 | 134/500 | **NO** |
| A6 at +1R | +93 / −255 / +935 (678) | +1,597 / +1,379 / +996 (437) | 1,034 → 1,792 | 76/500 | **NO** |
| A3 = A2 only when COVERING | +1,529 / +780 / −332 (134) | +1,445 / +523 / −98 (71) | — | 21/500 of the A2 adds | NO (P3 negative) |
| A4 = A2 only when OI-UP then | +1,386 / +67 / +281 (196) | +860 / +1,250 / +32 (110) | — | 59/500 of the A2 adds | NO (no better than A2) |
| A5 = A2 only when not AGAINST value | +1,014 / +48 / +716 (185) | +1,686 / +408 / +159 (116) | — | 51/500 of the A2 adds | NO (no better than A2) |

- **The add that holds up is price, not OI or profile: add one unit on the first 3-min close back through VWAP.** Positive in all three periods on both lines, and on DEEP it beats doubling the same number of random trades from the start (25 of 500 random draws as good). [M]
- OI and the profile do not pick the better adds (A3–A5). [M]
- The add carries a wide stop (VWAP back to the extreme). Drawdown goes 1,034 → 1,457 on DEEP. It is extra size on a paying plan, placed where the trade has already proved itself. [I]

## 7. Skip additions

| Skip (whole path) | PLAN, change P1 / P2 / P3 · random as good (all) | DEEP, change P1 / P2 / P3 · random as good (all) | Verdict |
|---|---|---|---|
| K1 RISE and AGAINST value | +999 / −377 / −116 · 42/200, drawdown 1,462 → 2,056 | −501 / −984 / +187 · 139/200 | **NO** |
| K2 AGAINST value unless COVERING | −444 / −303 / −73 · 107/200 | −984 / −1,641 / +58 · 157/200 | **NO** |
| K3 RISE and dPOC FOLLOWED | −177 / +241 / +257 · 63/200 | −1,030 / −738 / +211 · 150/200 | **NO** |

- No OI × profile skip survives. On DEEP every one costs points and is worse than skipping at random. This repeats A350 and A359: these reads sort trades on paper and fail on the path. [M]
- **DEEP stays the only skip.**

## Early loss-cutting

| Cut (exit at that bar's close) | PLAN change (all) | DEEP change P1 / P2 / P3 | The DEEP trades it cut, left alone | Verdict |
|---|---|---|---|---|
| C9 +9 min wrong side and OI-UP | −1,409 | −674 / −1,045 / +85 | 205 trades made −965; cut at −2,811 | **NO** |
| C9p +9 min wrong side (price only) | −2,559 | −1,064 / −1,559 / −128 | 334 made −1,892; cut at −4,616 | **NO** |
| C15 +15 min wrong side and OI-UP | −1,074 | −1,052 / −1,188 / +106 | 150 made **+116**; cut at −2,244 | **NO** |
| C2 +15 min still beyond 1σ and OI-UP | −507 | −1,292 / −400 / −284 | 153 made **+342**; cut at −1,452 | **NO** |
| C3 3-min close beyond a yesterday level between entry and stop | −82 | −404 / −818 / −14 | 114 made −1,343; cut at −2,563 | **NO** |
| C4 AGAINST value, +15 min still outside value | −512 | −297 / −1,245 / −89 | 216 made **+2,828**; cut at +1,254 | **NO** |

- **OI and the profile do not flag a loser earlier than her stop.** Every cut pays more to get out than the stop would have cost, and each one throws away 6 to 23 trades that went on to make 100+ points. [M]
- The reason is the same as in the win/loss report: a trade under water at 9–15 minutes is already near its stop, so little is left to lose, and some of them turn. Adding "OI is building against me" does not change that; those trades left alone made money on DEEP.
- **The stop is the early exit. Keep it at the extreme.**

---

## What comes out of it

| Aspect | Result | Number |
|---|---|---|
| 1 Entry | **KEEP** the trigger-close entry. No wait, no OI or profile confirmation. | Every wait lost in the holdout |
| 2 Hold | **KEEP** hold + trail. **CANDIDATE text:** "futures OI above entry = more left". | OI-UP rest positive in 11 of 12 cells at +30 min |
| 3 Exit | **KEEP** her trail. Profile levels and VWAP are **NO** as targets. | VWAP target −4,542 on DEEP |
| 5–6 Size | **CANDIDATE:** x2 when COVERING and not AGAINST yesterday's value. | DEEP +2,322 / +209 / +532, random 18/500 |
| 5–6 Add | **CANDIDATE:** +1 unit on the first 3-min close back through VWAP. | DEEP +2,957 / +1,734 / +791, random 25/500 |
| 7 Skip | **NO** new skip. DEEP stays alone. | All three cost on DEEP |
| Early cut | **NO.** Her stop is the cut. | Best cut still −82; most −1,000 to −2,500 |

**What I would do [I].** Nothing changes in the plan's entries, stop or exits. Put two shadow lines on the ticket and
count them forward for 60 DEEP signals before any real size: (a) "COVERING + not against value" as a x2 mark, (b) the
VWAP-reclaim add. Show "futures OI vs entry: up / down" beside the hold voice as information.

**Limits.** Old days have no footprint, so the profile is built from 1-min candles (volume spread evenly over each bar).
Futures OI is the near-month contract; roll week is not removed here (A359 showed the size read holds without it).
P3 is 3 months. The size and add candidates were all listed before the run, but five size rules and seven add rules
were tried, so two that pass is not strong proof; the forward count decides.

**Seen in the map, not tested as a rule (chosen after looking, so description only):** a turn within 10 pts of
yesterday's LVN on a COVERING push paid in all three periods taken alone (102 signals, +954 / +218 / +140).
