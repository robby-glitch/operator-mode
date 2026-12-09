# DETECTOR — OI at the extremes, live, and what it would have said

Clean-room, 22 Oct 2026. Code: `proto/detector.py` (the detector), `proto/study.py` (the 38-day population),
`replay_*.txt` (full minute-by-minute transcripts). **[M]** = measured from the recordings, **[I]** = inferred.

## 1. The question, restated as something a machine can answer live

Mary: *"aren't you looking at OI and its change and speed by which they are performing at the high or lows?"*

Live, at minute *m*, the only things known are: price is at a fresh extreme (not that it is a turn), and the OI updates
received so far. So the detector answers, every minute, after that minute's OI update:

> **Is price at a fresh high or low? At the strikes right there, which side is adding OI and which is unwinding, how fast
> against a baseline that exists live, and what is the futures tape doing at the same moment?**

It emits one OI state word, one futures word, the numbers, a Hinglish phrase, and a lean marked "?".

## 2. Facts that shape it [M]

- OI changes in **bursts every ~63 s** (p10 52 s, p90 64 s) in which 85–91 % of legs update together. A "speed" finer
  than one minute does not exist. A 10-minute window = ~10 updates.
- Chain snapshots every ~11 s; strike window ATM ± 8; options have **no aggressor side** (snapshots).
- The normal ATM OI pace per 10 minutes is **2–3 L on DTE 2+ days and 10–70 L on DTE 0–1 days** (NIFTY, Oct 2026).
  A multiple must be computed against a DTE-matched baseline or it is a calendar artefact.
- A strike's **own** history does not exist when price first reaches it (that is exactly when "at the extreme" happens).
  Own-history normalisers produced 56× and 142× on 21 Oct at strikes that simply had no past; they are unusable live.
- Futures OI drifts down in the monthly roll week (22 Oct: −4.9 % with no trend); the quadrant must be labelled.
- Recorders start 09:17 and stop 15:30 (market now closes 15:40).

## 3. Specification

**Inputs per minute m:** spot S_m; per-leg OI_k,s(m) (last snapshot of the minute); futures 1-min close and OI; the 5-min
Upstox bar containing m (buy/sell volume, delta).

**Extreme (causal):** a zigzag on spot with threshold THR = 0.18 % of spot (NIFTY ≈ 40 pts, BANKNIFTY ≈ 100, SENSEX ≈ 130).
The current leg's extreme is known live; a pivot is only *confirmed* once price has moved THR away (that took 2–33 min,
median 8, on 22 Oct — which is why the detector reads the *leg extreme*, never the confirmed pivot).
"At the high" if S_m ≥ legHigh − ¼ step, the high was set within the last 5 minutes, and the leg already spans ≥ THR;
mirror for lows. Fallback: the 30-minute running extreme (catches long trends).

**Band:** the three strikes nearest the extreme price (the bracketing pair plus the nearer outer neighbour). Read per
strike and as a sum. (The defence at 10:02 on 22 Oct sat one strike *above* the low — 22600/22650 PE — and a two-strike
band lost it when the band shifted.)

**Window:** W = 10 minutes (≈ 10 OI updates). During the first 10 minutes of recording the window starts at the first
snapshot and the baseline is scaled by the covered minutes; the read says so.

**Per side (CE, PE):**
- ΔOI = Σ_band OI(m) − OI(m−W)
- **share** = Σ_band ΔOI⁺ / Σ_all strikes ΔOI⁺ (same side, same window) — concentration of the side's new OI at price
- **pct** = ΔOI / Σ_band OI(m−W)
- **x** = ΔOI / normal-ATM-pace, where normal-ATM-pace = today's causal median |ΔOI_W| at whichever strike was ATM, sampled
  every 5 min from 09:30, once ≥ 4 samples exist (≈ 09:50); before that, a prior = median of the same statistic over the
  last 3 recorded days **in the same DTE bucket** (0 / 1 / 2+) and the same time-of-day bucket (open / mid / late). The
  read carries the tag "today" or "prior".
- per-strike x_k, for the rolling test.

**States** (X_ON = 1.5, X_OFF = −1.0; cx, px = the two sides' x):

| at a HIGH | condition | Hinglish |
|---|---|---|
| ROLLING | one CE strike in the band ≤ X_OFF and a higher CE strike ≥ X_ON | calls roll ho rahe k1→k2 |
| RANGE | cx ≥ 1.5 and px ≥ 1.5 | dono likh rahe (straddle) |
| DEFENDED | cx ≥ 1.5 | calls likh rahe |
| FRAGILE | cx ≤ −1.0 and px ≥ 1.5 | calls bhaag rahe, puts peeche se likh rahe |
| COVERING | cx ≤ −1.0 | calls bhaag rahe (short-covering pop) |
| CHASING | px ≥ 1.5 | puts likh rahe upar (late bulls) |
| QUIET | else | OI chup — flow decides |

| at a LOW | condition | Hinglish |
|---|---|---|
| ROLLING | one PE strike ≤ X_OFF and a lower PE strike ≥ X_ON | puts roll ho rahe k1→k2 |
| RANGE | px ≥ 1.5 and cx ≥ 1.5 | dono likh rahe |
| DEFENDED | px ≥ 1.5 | puts likh rahe |
| PRESSING | px ≤ −1.0 and cx ≥ 1.5 | puts bhaag rahe, calls upar se likh rahe |
| CAPITULATE | px ≤ −1.0 | puts bhaag rahe (put writers running) |
| FUEL | cx ≤ −1.0 | calls cover ho rahe (squeeze fuel) |
| CHASING | cx ≥ 1.5 | calls likh rahe neeche (pressing) |
| QUIET | else | OI chup — flow decides |

**Futures leg [M]:** fut ΔOI over W → at a high: "new longs" / "short covering"; at a low: "new shorts" / "long liquidation";
|ΔOI| < 0.15 % → "fut OI flat"; in the monthly roll week a negative ΔOI is labelled "roll week (OI drift)" and not read.
Bar delta / volume of the 5-min bar holding m → "buyers hitting" (> +10 %), "sellers hitting" (< −10 %), "delta thin".

**Lean (hypothesis, always with "?"):** DEFENDED/RANGE → TOP HOLDS? / LOW HOLDS? unless the futures show new positions
*and* aggression in the extreme's direction (then NEUTRAL, "defence under test"); FRAGILE/COVERING/CHASING at a high →
TOP HOLDS? when there are no new longs and the delta is thin or negative, RALLY ON? when new longs + buyers hitting;
PRESSING/CHASING at a low → FALL ON? with sellers active, TRAP? when buyers are hitting into the pressing; FUEL → BOUNCE?;
CAPITULATE and ROLLING → NEUTRAL. The population tables (§5) say these leans are not an edge; they are kept because they
are falsifiable and logged.

**Latency.** Snapshot ≤ 11 s + exchange OI cycle ≈ 63 s → a state is visible at most ~75 s after the OI that caused it.
Relative to the price extreme: on the two days the first non-quiet read came **1–2 minutes before** the extreme minute
(11:12 for the 11:14 top; 12:53 for the 12:54 top; 10:33 for the 10:35 top; 10:02 for the 10:03 low) or **at** it, and
**5–30 minutes before** the zigzag would have confirmed a pivot.

**False-alarm control.** (1) dead zone |x| < 0.3 → "kuch nahi", no bar, grey number; (2) one minute is provisional — the
transcript merges consecutive minutes into an episode and the time strip labels only episodes; (3) DTE- and
time-matched baseline, tagged "prior" until today's exists; (4) roll-week label on fut OI; (5) "outside recorded window"
is printed, never a zero; (6) leans carry "?" and their population numbers live in this file.

**What it says, in one line:** `▲ AT THE HIGH 22,783 spot · 22,802 fut (+19) · FRAGILE — calls bhaag rahe −5.3L (−1.4×) ·
puts peeche se likh rahe +10.1L (2.2×, 42 % share) · fut OI flat, sellers hitting (δ −251) · TOP HOLDS? top tikega?`

## 4. Causal replay (final detector; `replay_NIFTY_2026-10-22.txt` holds every minute)

Forward moves are spot points, signed so **+ means the extreme held**.

### 22 Oct 2026 — NIFTY, range day, DTE 3, prior from 21/09/08 Oct

| time | extreme | OI state | calls (band) | puts (band) | futures | lean | then (15 / 30 min) |
|---|---|---|---|---|---|---|---|
| 09:18–09:24 | low 22,559 (band 22500/22550/22600) | **RANGE** | +22.5 L, 4.6× [prior], 35 % share | +33.4 L, 4.9×, 57 % share | no fut OI yet; sellers hitting (δ −1,207) | LOW HOLDS? | +62 / +90 |
| 09:34 | low 22,562 | **RANGE** | +13.7 L, 2.0× | +22.2 L, 2.3×, 66 % | roll week; sellers hitting | LOW HOLDS? | +92 / +34 |
| 09:39 | high 22,621 | DEFENDED | +11.5 L, 1.7×, 63 % | +10.2 L, 1.0× | sellers hitting | TOP HOLDS? | −28 / +3 |
| 10:02 | low 22,612 (band 22550/22600/22650) | **DEFENDED** | −1.9 L | +14.7 L, 2.3× [today], 55 % | new shorts, sellers hitting (δ −2,305) | NEUTRAL (defence under test) | +72 / +138 |
| 10:03 | low 22,590 | QUIET | −1.7 L | +8.6 L, 1.3× | new shorts, sellers hitting | NEUTRAL | +75 / **+162** |
| 10:30–10:32 | high 22,750 | **ROLLING** 22700→22750 | mixed | +18–20 L, 3.4–3.8×, 67–80 % | roll week; buyers hitting | NEUTRAL | +5…+39 / −6…+11 |
| 10:33–10:35 | high 22,763 (band 22700/22750/22800) | **RANGE** | +9.3 → **+14.9 L, 5.7×, 58 %** | +20.3 → +13.3 L, 2.5–3.8× | roll week; buyers hitting (δ +270) | TOP HOLDS? | +59 / +12 (−85 by 10:49) |
| 10:37–10:40 | high 22,758 | ROLLING | | +13–14.5 L, 2.4–2.7× | fut OI flat | NEUTRAL | +33…+60 / −8…+11 |
| 10:44–10:48 | low 22,702 | DEFENDED | −7.5 L (covering) | +11.5 L, 2.1× | new shorts, sellers hitting | NEUTRAL | +21…+42 / +65 |
| 11:07–11:10 | high 22,760 | COVERING → FRAGILE | −4.2 → −4.8 L | +4.4 → +7.3 L | fut OI flat, sellers hitting | TOP HOLDS? | +13 / +40 |
| **11:12–11:14** | **high 22,783** (band 22750/22800/22850) | **FRAGILE** | **−6.3 → −5.3 L (−1.4×), 0 % share** | **+7.4 → +10.1 L (2.2×), 42 %** | **fut OI flat (+1 k), sellers hitting (δ −251 of 1,351)** | **TOP HOLDS?** | +24 / **+94** |
| 11:32 | low 22,734 | CHASING | +6.0 L, 1.7× | +2.2 L | sellers hitting | FALL ON? | −120 / −106 |
| 11:47–11:48 | low 22,614 | CAPITULATE → PRESSING | +6.8 L | −7.4 L | sellers hitting | FALL ON? | +4 / −38 |
| 11:53 | low 22,624 | CHASING | +13.6 L, 4.9× | | buyers hitting | TRAP? | +5 / −28 |
| 12:10–12:22 | low 22,595 | DEFENDED → CHASING/PRESSING | +3.5 → +10.4 L (3.8×) | +6.6 → −4.5 L | buyers hitting (δ +177) | TRAP? | +29 / **+64…+92** |
| 12:27 | high 22,647 | DEFENDED | +7.1 L, 2.6× | −10.0 L | buyers hitting | TOP HOLDS? | +14 / −62 |
| **12:53–12:55** | **high 22,742** (band 22700/22750/22800) | **COVERING** | **−4.7 → −10.8 → −16.8 L (−6.3×)** | −2.3 → +2.7 L | buyers hitting (δ +1,006) then sellers (δ −627) | NEUTRAL → TOP HOLDS? | +49 / **+98 … +110** |
| 13:02 | low 22,697 | DEFENDED | −19.5 L | +18.7 L, 5.6× | new shorts, delta thin | LOW HOLDS? | +1 / −64 |
| 13:28–13:42 | low 22,610 | PRESSING / CHASING / RANGE | +6.6…+9.7 L, 3–4.6× | mixed | mixed | TRAP? / LOW HOLDS? | +15…+44 / +2…+26 |
| 14:35–14:43 | high 22,683 | COVERING → FRAGILE | −7.6 L, −3.9× | +4.4 L, 1.7× | sellers hitting | TOP HOLDS? | +36 / +23 |
| 14:50–14:58 | low 22,642 | FUEL → CAPITULATE | −10.0 L (−5.1×) | −3.4 L | sellers / thin | BOUNCE? / NEUTRAL | +14 / +25 |

What the screen would have printed at the six moments asked for:

- **09:24** — `▼ AT THE LOW 22,559 spot / 22,565 fut · RANGE — dono likh rahe · CE +22.5L 4.6× · PE +33.4L 4.9× 57% ·
  sellers hitting · LOW HOLDS?` — *both* sides wrote at the open; the put side was not alone (the original measurement
  looked at puts only).
- **09:34** — `▼ LOW 22,562 · RANGE · CE +13.7L 2.0× · PE +22.2L 2.3% 66% · LOW HOLDS?` — same shape, half the pace.
- **10:35** — `▲ HIGH 22,763 spot / 22,785 fut · RANGE — dono likh rahe · CE +14.9L 5.7× 58% · PE +13.3L 2.5% 56% · roll week,
  buyers hitting · TOP HOLDS?` — from 10:33; calls were the faster side (5.7×) but puts were writing too, and 10:30–10:32 /
  10:37–10:40 read ROLLING (calls moving 22700→22750). The top held (−85 by 10:49, +12 at 30 min, chop).
- **11:14** — `▲ HIGH 22,783 spot / 22,802 fut · FRAGILE — calls bhaag rahe −5.3L (−1.4×), puts peeche se likh rahe +10.1L
  (2.2×, 42%) · fut OI flat, sellers hitting (δ −251) · TOP HOLDS?` — **first printed at 11:12**, two minutes before the
  top, twelve before the zigzag would have confirmed it. Then −94.
- **12:54** — `▲ HIGH 22,742 · COVERING — calls bhaag rahe −10.8L (−3.9×) · puts −2.1L · buyers hitting (δ +1,006), roll week ·
  NEUTRAL` — first printed at **12:53** (−4.7 L); at 12:55 −16.8 L (−6.3×) with sellers now hitting → TOP HOLDS?. Then −98 / −110.
- **10:03** (the day's biggest move, +162, not in the list) — `DEFENDED` at 10:02 one strike above the low (puts +14.7 L,
  2.3×, 55 %) with **calls covering**, into a −2,305 delta bar that failed to make price (absorption). The lean said
  NEUTRAL ("defence under test"), which is honest and useless; the futures read (sellers hitting, price not falling) was
  the information.

### 21 Oct 2026 — NIFTY, trend-down day, DTE 4, prior from 09/08/07 Oct

| time | extreme | OI state | calls | puts | futures | lean | then (15 / 30) |
|---|---|---|---|---|---|---|---|
| 09:18–09:34 | high 23,117 (band 23050/23100/23150) | **RANGE** | +20…+47 L, 2–8× [prior] | +28…+41 L, 7–12× | **short covering** (fut OI −0.4 to −0.7 L), delta thin | TOP HOLDS? | +58 / **+127** |
| **09:35–09:39** | **high 23,115** | **CHASING** | +14.2 → +5.2 L (1.4× → 0.5×) | **+26.8 L, 7.4×, 45 %** | **short covering, sellers hitting (δ −358)** | **TOP HOLDS?** | +65 / **+143** |
| 09:47–09:51 | low 23,070 | **DEFENDED** | +5.7 L, 0.6× | +26.8 → +9.1 L, 7.4× → 2.5×, 62 % | **long liquidation, sellers hitting (δ −523)** | LOW HOLDS? | −45 / **−123** |
| 09:53–09:56 | low 23,030 | CAPITULATE → CHASING | +12 → +11.4 L | **−7.2 → −11.4 L** (puts running) | long liquidation, sellers | NEUTRAL → FALL ON? | −63 / −81 |
| 10:12–10:13 | low 22,927 | CHASING → PRESSING | +19 → +21.9 L, 4.9×, 80 % | −5 → **−19.3 L** | long liquidation, sellers | FALL ON? | +32 / +64 (bounce, then lower) |
| 10:16 | high 22,969 | DEFENDED | +21.2 L, 5.4×, 69 % | −1.3 L | short covering, sellers | TOP HOLDS? | +13 / −15 |
| 12:15–12:20 | low 22,738 | PRESSING | +11.6 → +22.6 L, 2.8–5.3× | −8.7 → −6.3 L | fut OI flat, buyers hitting | TRAP? | +5…+38 / −7…+19 |
| 12:21–12:23 | low 22,706 (day's low) | **RANGE** | +18.1 L, 4.1× | +7.6 L, 2.7×, 79 % | fut OI flat, delta thin | LOW HOLDS? | +37 / +37 |
| 12:30–12:33 | high 22,776 | DEFENDED | +18.9 → +10.8 L, 4.3× | −3.3 → −6.8 L | buyers hitting | TOP HOLDS? | +6…+36 / 0…+45 |
| 14:46–14:48 | low 22,656 | CAPITULATE | +1.8 L | −2.5 → −3.7 L | sellers hitting | NEUTRAL | +32 / +82 |

The **09:35 top**: the screen would have said *"puts likh rahe upar (late bulls) +26.8 L 7.4× · calls 1.4× · fut: short
covering, sellers hitting · TOP HOLDS?"* one minute after the high — the top was **not** a wall of call writers; it was a
rally on short covering that put writers chased, and those put writers (23050–23150, +41 L by 09:27) were the trapped
inventory the fall ran on. The 09:47 **DEFENDED low (puts 7.4×, 62 % share) broke by 123 points** — on a liquidation
tape, fast put writing at the low is the trap, not the floor.

### Cross-index, 22 Oct

- **BANKNIFTY 10:34–10:40, high 55,130 spot / 55,274 fut:** **ROLLING** — 55000 CE −59 k while 55200 CE +39 k (2.7×);
  puts +22 k (1.7×); fut OI flat, delta thin. The band sum had netted the calls to −4 k ("CHASING"); per strike it was
  writers moving their wall up one strike. Then −255 in 15 min. (The original measurement read "55200 CE 8.6×" — that is
  the one strike that was being rolled *into*.)
- **SENSEX (expiry day) 10:30–10:35, high 73,643:** RANGE, puts 5–6× with 64–74 % share, calls 3–5× — then −189 / +30.
  **11:10–11:15:** CHASING → FRAGILE (puts +13.7 L, 3.2×; calls covering −3 L) → −84 / −383: the three indices fell
  together from 11:14. **12:50–12:51, high 73,250–73,283:** DEFENDED (calls +6.1 L, 2.1×) → **broke by 141–148 points
  within 15 minutes**, and 12:55 printed FRAGILE with calls **−26.6 L (−9.6×)**: on expiry day the defence was the fuel.

## 5. Population — all 38 recorded NIFTY days (description, not an edge)

Episodes = consecutive minutes with the same (extreme, state), read at their **first** minute; forward move after 30 min
in spot points, + = the extreme held. 1,982 episodes; 15 of 38 days are partial recordings (listed in `study_NIFTY.txt`).
`held>0` is a count, not a win rate: moves of ±5 points count the same as ±100.

| at a HIGH | n | median | p25 | p75 | held>0 |
|---|---|---|---|---|---|
| DEFENDED | 91 | +3 | −20 | +27 | 48 (53 %) |
| RANGE | 105 | +1 | −22 | +21 | 57 (54 %) |
| ROLLING | 9 | +2 | −11 | +11 | 5 |
| FRAGILE | 123 | +3 | −16 | +20 | 67 (54 %) |
| COVERING | 100 | +2 | −11 | +23 | 55 (55 %) |
| CHASING | 125 | +9 | −9 | +29 | 75 (60 %) |
| QUIET | 210 | +6 | −11 | +26 | 124 (59 %) |

| at a LOW | n | median | p25 | p75 | held>0 |
|---|---|---|---|---|---|
| DEFENDED | 105 | −4 | −23 | +16 | 50 (48 %) |
| RANGE | 125 | +2 | −23 | +26 | 65 (52 %) |
| ROLLING | 23 | −2 | −16 | +12 | 11 |
| PRESSING | 186 | −5 | −22 | +11 | 75 (40 %) |
| CAPITULATE | 111 | −4 | −22 | +11 | 45 (41 %) |
| CHASING | 207 | −5 | −24 | +12 | 90 (43 %) |
| FUEL | 27 | −3 | −22 | +16 | 12 |
| QUIET | 220 | −6 | −28 | +12 | 89 (40 %) |

**Strong readings only** (x ≥ 3 and share ≥ 50 % on the defending side): highs 34/66 held (median 0); lows 36/88 (median −9).
BANKNIFTY: highs 19/46 (median −19), lows 24/53 (−15). SENSEX: highs 21/39 (+9), lows 18/43 (−57).
**Episodes that persisted ≥ 3 minutes:** DEFENDED highs 10/26 (median −1), DEFENDED lows 13/34 (−5).
**By DTE:** DEFENDED highs held 14/23 on DTE 0 (median +16) and 7/10 on DTE 1 (+24) but 27/58 on DTE 2+ (−1); DEFENDED
lows: 12/21, 4/19, 34/65. The one pattern with a mechanism behind it: near expiry, high gamma makes writers defend and
pin; far from expiry, "writing at the new strike" is writers rolling, not defending. It is a hypothesis at these counts.

**The futures leg alone** (where the futures records exist; ~300 episodes have none):

| at a HIGH, fut quadrant + who is hitting | n | median | held>0 |
|---|---|---|---|
| fut OI flat + buyers hitting | 93 | **+17** | **66 (71 %)** |
| fut OI flat + sellers hitting | 35 | +24 | 25 (71 %) |
| fut OI flat + delta thin | 21 | −8 | 8 (38 %) |
| **new longs + buyers hitting** | 24 | **−30** | **9 (38 %)** |
| short covering | 15 | −11 | 4 |

| at a LOW | n | median | held>0 |
|---|---|---|---|
| fut OI flat + sellers hitting | 111 | −14 | 44 (40 %) |
| fut OI flat + buyers hitting | 42 | −12 | 13 (31 %) |
| new shorts + sellers hitting | 41 | +5 | 23 (56 %) |
| long liquidation | 29 | −8 | 12 |

**The original measurement, replicated** (15-minute ΔOI on the defending side at the bracketing pair, into each
*ex-post* zigzag pivot, normalised by the live ATM baseline): fast ≥ 3× — highs 9/9 held (median +45), lows 10/10 (+43);
**slow < 1× — highs 40/40 (+39), lows 42/43 (+37)**. A confirmed pivot is followed by a ≥ 40-point move away *by
definition*; measured there, every speed "works".

**Pass bar for forward judgement** (stated before any new day is read): a state earns a place on the live screen as a
*lean* only if, over ≥ 15 full sessions and ≥ 30 first-minute episodes per state, its 30-minute "held" share exceeds
QUIET's on the same days by ≥ 15 points **and** its median forward move exceeds QUIET's by ≥ 10 spot points. Until then
states are descriptions (what the writers are doing) and leans stay "?". The futures-leg split above is the first
candidate to be judged.

## 6. Where I disagree — bluntly

**With the premise ("OI speed at the extreme tells you the extreme will hold").**
1. On 38 days, 1,982 live-extreme readings, no OI state — including strong (≥ 3×, ≥ 50 % share) and persistent (≥ 3 min)
   defence — separated holds from breaks at 15 or 30 minutes. DEFENDED highs: 53 %; QUIET highs: 59 %. DEFENDED lows: 48 %;
   QUIET lows: 40 %. The same is true on BANKNIFTY and SENSEX.
2. Fast writing at the strike where price is, is the *normal* behaviour of a new strike: ATM straddle writers and
   rollers arrive at every new strike. That is why own-history multiples explode (142×) and why "defended" highs on
   DTE 2+ days broke more often than not (27/58): the writing was a roll, not a stand. ROLLING now names it.
3. OI up at a strike has **no side**. The delta-stripped residual called the 22750 CE at 10:35 "buyers"; a tick feed with
   quotes (Upstox `full`) can settle it; snapshots cannot. "Writers defending" is an inference every time.
4. The two tops that mattered (22 Oct 11:14, 21 Oct 09:35) and the day's biggest low (22 Oct 10:03) were read by the
   **futures** leg — no new longs / short covering, sellers hitting into the high; a −2,305 delta bar that could not make
   a lower low — not by option OI. OI told you who was trapped (M7), which explains the *size* of the move, not its timing.
5. Where OI does carry information it is **composition, not speed**: both sides writing (RANGE) vs one side running
   (FRAGILE / PRESSING) vs a wall retreating (ROLLING), plus trapped inventory. Those are the words on the screen.

**With the measurement.**
1. Measured at ex-post pivots: selection guarantees the hold (40/40 at *slow* pivots). The live object is the running
   extreme, where the picture is flat.
2. One-sided: at 09:24 puts wrote 10× — and calls wrote nearly as much (CE +22.5 L vs PE +33.4 L). Opening straddle
   writing preceded a range day (22 Oct) and a trend day (21 Oct: CE +47 L / PE +41 L) identically.
3. Hindsight normaliser (whole-day median) and the open effect: the first 30 minutes are always the fastest; a
   whole-day median makes every open look like 10×.
4. No DTE control: 1× is 2 L on 22 Oct and 70 L on 13 Oct. "10×" on a DTE-3 day is 20 L — an ordinary expiry-day minute.
5. Nearest-strike bracket: the 10:02 defence sat one strike above the low; BANKNIFTY's 10:37 "8.6×" at 55200 was the
   strike being rolled into while 55000 unwound.
6. 15-minute window into the turn: includes the turn minute's update, and on a 63-second cycle the last update lands
   ~1 minute after the extreme — fine for description, but live the first flag is 1–2 minutes before or at the extreme,
   and the honest claim is "the read exists at the extreme", not "the read predicts the extreme".

## 7. Build first

1. The **ladder + the read** exactly as the mockup shows them, fed by Upstox `full` on ± 8 strikes × 2 expiries × 3
   indices (≈ 210 keys), with the OI-burst clock driving the states and ticks driving the futures/quote legs.
2. **Trapped inventory** and **ROLLING** as first-class rows — the two OI reads that explained the recorded moves.
3. The **futures leg** with quote-rule aggressor classification for options (the upgrade snapshots cannot give).
4. The **transcript as a forward log** with the pass bar above; no lean is promoted until it passes.
5. Extend the recorders to 15:40.
