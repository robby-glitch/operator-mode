# The story read — 16 Nov 2026 (Opus), for review

Written for Fable's review on Mary's word (17 Nov 00:10): "ask him look from first principle how market works … first rate
this, attack it, and then better it". Every number is [M] measured or [I] inferred. Points are NIFTY futures, 1 lot.

## 1. The method in one paragraph (Mary's words, 16 Nov night)

"When we are doing it real time we will know: if things are with us we hold, otherwise exit … any info in the whole TapeMap,
when you decode it, gives an idea, an expectation as a trader: what can happen, what is happening, what happened earlier.
When order flow and different things start aligning with the story, you know you read it right. When things don't go as per
the plan, passive activity is happening: the market can stay in range, or the other side is doing that … the market stays in
range most of the period and then moves (70-30) … we can see when nothing is happening: OI flat, no major buying or selling."

## 2. First principles (Opus's framing)

- Price moves when aggression (market orders) eats resting liquidity faster than it refills. A move lives while fresh
  aggression keeps arriving; it ends by EXHAUSTION (the attacker runs out) or ABSORPTION (a bigger defender fills it).
  Exhaustion is necessary for a turn, not sufficient: after it, price can rest and continue, or the other side attacks.
- The chain of a turn, and the read that sees each stage:

| stage | what happens | read | evidence so far |
|---|---|---|---|
| 0 location | price stretched from value (VWAP) | her zone, DEEP ≥ 2.33σ | DEEP holds on two years (P1, P2) [M] |
| 1 attack weakens | aggressors slow | THAKAN (footprint exhaustion) | catches turns, but alone at a zone lost 11/11 (A401) [M] |
| 2 counterattack | other side starts hitting | FADE-D (delta flip + absorption at the zone) | zone + THAKAN + FADE-D entry 3/3 (A401, small) [M] |
| 3 price turns | — | — | — |
| 4 positions adjust | writers / futures OI react | OI Flow, writers, §1d gate | move WITH price, same minutes (A358, A390) [M] |
| 5 labels catch up | trend words flip | THE READ, Jarvis TREND | ~100 pts after the turn (A394) [M] |

- Push reads (PUSH, ZOR, leg jaari) are loudest at the climax, but a crowd of them is not contrary (A395): momentum runs about
  one more band first. BADA (≥ 495 lots) "trapped" prints usually win (rescued 12 vs worked 5, A396): a big print is a defender.
  Cross-index sync died on two years both ways (A398, A399).

## 3. The loop: a read is a forecast with a deadline

At entry write: the story (who is in control, where), 2-3 expectations, and the killer. Then every minute is one of:

| outcome | looks like | action |
|---|---|---|
| CONFIRM | flow pays, opposite writers cover, follow-through, shallow pullbacks | hold |
| BREAK | at a location, your side tires (THAKAN) AND the other side counterattacks (FADE-D / ZOR against) | exit (maybe reverse) |
| NOTHING | small delta, OI flat both sides, overlapping candles | depends on the trade type (below) |

- Quiet helps a reversion trade (a fade drifts back to VWAP) and kills a momentum trade (a break needs follow-through).
- Quiet after a push = the 70 begins; quiet that keeps shrinking = coiling (volatility clusters; direction unknown).
- Quiet is never BLIND: a missing feed is named, not read as zero.
- **Correction after reading 11 Nov (A403):** quiet past VWAP is NOT a break. Book some at VWAP (the first story is paid), hold
  the rest until a real BREAK.

## 4. 70-30 measured [M]

Share of session minutes (09:30-15:29) by distance from the running VWAP, in her σ (`lab.py` days, NIFTY futures):

| | inside 1σ | 1-2σ | 2-2.33σ | DEEP ≥ 2.33σ |
|---|---|---|---|---|
| P1 Sep24-Aug25 (208 d) | 49% | 45% | 4% | 1% |
| P2 Sep25-Aug26 (228 d) | 44% | 48% | 5% | 3% |
| P3 Aug-Nov26 (63 d) | 44% | 49% | 4% | 3% |

## 5. The three days read (A403)

Source: `look_story_days.py` → `out_look_story_days.txt` (15-min chapters: close, VWAP, z, volume vs the day's median minute,
range, futures OI Δ, her CE / PE oi_chg since the open at ATM ±400 from `data/chain`, footprint marks, Jarvis's last word,
SHANT flag). Per-signal THAKAN / FADE-D from `out_look_fade_thakan_all.txt`; turns from `out_who_caught.md`.
Marks counted only from the end of their 5-min bar. Take / skip calls are Opus's reading [I]; "alone" = her stop, else 15:00 [M].

| signal | DEEP plan | story call | why (known at the signal) | alone |
|---|---|---|---|---|
| 11 Nov 09:50 SELL 2.19σ | skip | TAKE | 2nd push made a lower high under 09:20's top where sellers absorbed 1,784 lots and 645 lots of buyers were trapped; FADE-D entered 10:10 | +220 |
| 11 Nov 12:50 BUY 2.86σ | took | SKIP | BADA sellers 2,070 / ZOR 1,684, futures OI up with price down, calls written + puts cut; THAKAN on sellers 12:30 but no counterattack | −52 |
| 11 Nov 13:17 BUY | took | SKIP | same attack, quiet at the low, no buyers | −28 |
| 11 Nov 13:44 BUY 3.29σ | took | WAIT | CLIMAX both sides 2,409 lots at 13:30, no counterattack yet | −25 |
| 11 Nov 13:56 BUY 3.54σ | took | WAIT | same; the buyers' ZOR came 14:00-14:05 | −27 |
| 11 Nov 14:02 BUY | (in trade) | take small | ZOR buyers 1,017 at 25,270; broke inside 15 min (THAKAN on buyers 25,333, Jarvis TREND ▼ 14:15) → ≈ flat [I] | −50 |
| 12 Nov 10:08 SELL 1.71σ | skip | WAIT (missed) | fuel fading (volume 4.2× → 1.1× per 15 min) but no THAKAN, FADE-D no entry, put writers adding, Jarvis TREND ▲; 2nd chance 10:45 (quiet retest, THAKAN on buyers 25,408) | +126 |
| 12 Nov 12:20 BUY 2.29σ | skip | SKIP | sellers attacking, writers flip bearish (calls +42 L, puts −27 / −19 L) | −32 |
| 13 Nov 10:20 SELL 2.54σ | took | SKIP | zone price 58 pts past the extreme, 25 pts from VWAP (room 25 vs risk 58); put writers adding 40-90 L per 15 min | −58 |
| 13 Nov 10:56 SELL 2.16σ | skip | TAKE | THAKAN on buyers 10:40, BAN SAKTA 10:43, FADE-D entry 10:45; VWAP 11:15, writers flipped 12:15 (calls +104 L, puts −134 L) | +107 |

DEEP plan: 5 trades, all lost, −191 [M]. The two full-story takes: +327 [M]. 12 Nov 12:30-15:00 = the 70: both writer
columns flat at ~+165 L for 2.5 h, volume ~1×, 27-50 pt ranges.

## 6. Open questions Opus could not settle

1. Is "location + exhaustion + counterattack" the real physics, or a story fitted to 17 sessions (3 vs 11)?
2. BREAK is defined only for a fade. What is the BREAK of a trend trade, and of a trade inside the 70?
3. What is the right "book some" size at VWAP, and what decides the rest's killer level?
4. Can QUIET be one composed state from the scattered pieces (read.py SHANT writers, fold.py QUIET rows, hold.py's 15-min
   "nothing has paid" clock, engine BALANCE) without a clock or a fraction rule (her standing rule, 11 Nov)?
5. How does a reader prove it reads well without knowing the ending (blind replay)?
