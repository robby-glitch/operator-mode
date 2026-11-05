# ALGO-REVIEW, Thu 5 Nov 2026 (written 15:43 IST, after the close)

Her words: "check algo as well and see how we can improve on them rate them and improve design".
Test case: today. Her read of today: "good day in second half, most of thing was kind of sleeping in the ui".

Conventions: **[M]** measured (the command is named), **[I]** inferred. ₹/lot = premium pts × lot (NIFTY 65, SENSEX 20). Points are never pooled across indices. Counts only, no rates. Under 15 rows a cell is INCONCLUSIVE. Nothing frozen was edited: `replay.py`, `quant/replay2.py`, `live_algo.py`, `shadow.py`, the tasks and `shadow/` are untouched. The prototype is `quant/v3_rearm.py`, a new file.

---

## 0. Six lines

1. **Today the algos did not miss the second half because they misread it. They missed it because of a data hole.** The SENSEX chain recorder kept one fixed strike list all day, **77,300–78,900** [M]. SENSEX traded at 79,100–79,650 from 13:00. The seller lines' afternoon trade needed the **79,000 PE**, and that strike was never recorded, so the trade was "not filled". The buyer line's strike (78,900 CE) was inside the list, so it filled and made **+₹7,286/lot** [M].
2. On NIFTY, the B gate refused the 11:31 turn (speed not FAST, Sides SQUEEZE). That leg ran **80 → 257 pts** (24,385f → ~24,642f). Re-reading the gate for 10 more minutes would have caught today, but across the 28 cached days it **lost −₹6,298/lot (sell) and −₹5,821/lot (buy)** [M]. The gate is right on the record. What is missing is a setup for a leg that is already running.
3. The morning A was the usual false start. It entered at the top of the first push (09:46), was stopped at 10:12, and switched the zone fade off for the rest of the day. Turning the fade back on after an A stop **lost −₹1,460/lot** [M]. Keep the frozen rule.
4. Ratings (out of 10): **demo_sell 5, demo_buy 5, v2 4.5.** All three share one direction engine. It has one real edge: the first-hour TREND ride on a trend day.
5. Top 3 improvements: (1) fix the strike window and add a strike fallback (a sure defect; +₹3,062/lot today); (2) choose buy or sell by setup (buy A, sell B and C): +₹61,461/lot over 28 days vs +₹54,530 buy-all, +₹49,432 sell-all, +₹48,592 v2 [M, chosen after looking]; (3) make the algo loud, because today's one big trade sat on the last tab, 20+ minutes stale.
6. Two more defects found on the way: a **stale live loop** (live.json was written at 14:56 and had not been rewritten by 15:43, under memory paging) [M], and a **10:00–10:59 hole** with no setup at all. On 3 Nov, a +180-pt NIFTY trend day, all three lines took zero trades [M].

---

## 1. What each algo does, in trader terms

All three read the same per-minute frame (`jarvis.build` → `features.py`): the futures leg from `legs.py` (TREND / PALAT / ROTATION, pts, σ, TOOT, fuel), writers ±7, Sides 2×2, the §1d fronts, speed, pushes, VWAP ±σ, and the chain's bid/ask/delta.
- SENSEX uses NIFTY's flow plus its own OI (§1q).
- Fills come from the next minute's first chain snapshot (sell at the bid, buy at the ask). There is no brokerage and the spread is paid.
- No new trade after 15:00. Flat at 15:00. On 0 DTE: no new trade after 14:00, and a sold option is bought back at 14:30.

| | **demo_sell** (Fable, frozen, filters off) | **demo_buy** | **v2** (Opus quant) |
|---|---|---|---|
| **A: first-hour ride** | First minute 09:27–09:59 that the leg reads TREND (≥ 100 pts + TOOT). Sell the other side 1 step ITM. | Same trigger. Buy the same-side ATM. | Same trigger. Buy or sell is chosen by 3 counted facts: F1 (past move ÷ implied), F2 (RV vs IV), F3 (clock / DTE). |
| **B: afternoon fresh leg** | 11:00–14:30, **the one minute** the leg turns TREND. Leg ≤ 120 NIFTY pts (SENSEX × 3.2). Speed FAST with it, no push against in 15 min, Sides ≠ SQUEEZE, writers ≠ PAUSED. One per day per index. | Same, bought. | Same. 0 DTE after 11:00 → **credit spread** (needs 2 strikes quoted). |
| **C: zone fade** | Only if A did not fire. 10:00–14:30, a fresh touch of VWAP ± 2σ, the defending §1d front BUILDING (one-minute read), not inside an unflipped TREND leg. Sell the defended side. Target VWAP. | C always sells. | Same. Plus **R**: iron fly on rotation days (registered dead: 1 win, 9 losses). |
| **Stop** | The PALAT line on the futures: extreme − ½ leg (≥ 1U). C: 0.5U past the touch. | Same | Same + a risk cap at 1.5× the planned loss + a −2-bet day stop |
| **Exit** | Stop → opposite TREND leg → 15:00 → 0-DTE 14:30 (sold) | Same | Same |
| **Size** | ₹20k ÷ (delta × stop × 1.25), clamped to 2–5 lots (39 of 40 trades sat at 5) | Same (× 1.0) | ₹20k ÷ Black-76 priced loss, 1 to ~34 lots, capped at 10% of strike volume. NIFTY + SENSEX the same way = **one bet** |
| **Doesn't read** | VIX, depth pulls, CVD divergence, VPIN, fut-OI quadrant (killed or not recorded) | Same | Same |

In one line each:
- **demo_sell** is "sell the trend's other side ITM, hold to 3 PM, stop where the leg turns".
- **demo_buy** is the same calls held as a long option.
- **v2** is the same calls with a desk's risk layer (priced stops, one bet per market, a day stop) and an expression vote that has not yet beaten a fixed rule.

---

## 2. Today, 5 Nov: what each did, minute by minute

**The day [M, `data/tape/fut1m_*`, `data/jarvis/call_2026-11-05.jsonl`].**
- NIFTY fut: open 24,320 → first push to 24,470 (09:55) → rotation 24,381–24,440 (10:00–11:15).
- Then one leg from 24,385f (10:44 origin) to ~24,642f (13:50): **257 pts**, TOOT 13:12. It pulled back to 24,551 at 14:15 and closed near 24,600.
- SENSEX: 78,775 (10:45) → 79,652 (13:50), **+877 pts on expiry day** (0 DTE).
- By the hindsight label, a TREND day.

**The live replay of record** is `shadow/live.json`: the same code as the 16:10 shadow, with fill=False. Its last write was 14:56 [M]. Every position was closed by 15:00 except the SENSEX B, and that exit is priced below from the chain [M]. The 16:10 shadow will be the official score. I did not run a second full replay: the live loop was still running and the laptop was paging, so a second ~480 MB process was not safe. The SENSEX B exit and the counterfactual fills below are read straight from `data/chain/chain_SENSEX_2026-11-05.jsonl` (streamed, a few MB of RAM).

| line | idx | setup | legs | entry → exit | pts | **₹/lot** | why in, why out (minute-level) |
|---|---|---|---|---|---|---|---|
| demo_sell | NIFTY | A ▲ | −PE 24450 | 09:46 → 10:12 | −20.4 | **−1,326** | In: 09:46 leg ▲ TREND 111 pts (origin 24,330f 09:33, TOOT 09:42), count W 8 / A 0 = first TREND of the hour. Out: top 24,470f at 09:55; PALAT? 10:02, PALAT 10:08; 10:12 leg ▼ TREND 86 pts hits the stop at 24,385.7f. |
| demo_sell | SENSEX | A ▲ | −PE 78900 | 09:43 → 10:07 | −17.6 | **−352** | In: SENSEX's frame turned TREND first (NIFTY flow). Out: PALAT (opposite TREND leg) at 10:07. |
| demo_sell | NIFTY | B | — | refused 11:31 | — | 0 | 11:31 leg ▲ TREND 80 pts (fuelled 11:30, W 5 / A 0). Gate: **speed not FAST with, Sides SQUEEZE**. Never re-read; the leg ran to 257 pts. |
| demo_sell | SENSEX | B ▲ | — | refused 11:35 | — | 0 | Gate passed. Then **"no quote for 79000 PE within 3 min"**: 79,000 was outside the recorded strike list (77,300–78,900, all day) [M]. |
| **demo_sell total** | | | | | | **−1,678** | |
| demo_buy | NIFTY | A ▲ | +CE 24400 | 09:46 → 10:12 | −15.9 | **−1,034** | Same call, same stop. |
| demo_buy | SENSEX | A ▲ | +CE 78800 | 09:43 → 10:07 | −14.7 | **−294** | Same. |
| demo_buy | SENSEX | B ▲ | +CE 78900 | 11:35 → 15:00 | **+364.3** | **+7,286** | In: bought at 186.7 ask (11:36:10 snapshot). Stop 78,888.2f was never touched (SENSEX fut low after entry 78,940). Out: TIME 15:00 at 551.0 bid (15:00:07) [M]. Peak open profit was near 13:50. |
| **demo_buy total** | | | | | | **+5,958** | |
| v2 | SENSEX | A ▲ | −PE 78900 (9 lots) | 09:43 → 10:07 | −17.6 | **−352** | Took SENSEX, so NIFTY's A was refused ("same bet already on SENSEX"). |
| v2 | NIFTY | B | — | refused 11:31 | — | 0 | Same gate as the demo. |
| v2 | SENSEX | B ▲ | — | refused 11:35 | — | 0 | Vote: F3 SELL (0 DTE), F1 SELL (ρ_B 0.752). On 0 DTE after 11:00 that means a credit spread (−79000 PE / +78600 PE). **"Not filled: legs unquoted"**: the same missing strike. |
| **v2 total** | | | | | | **−352** | |

**Did they catch the second half?**
- Only demo_buy did, through SENSEX.
- The two seller lines **did not sit out by choice**. They decided to trade at 11:35 and were refused by a strike the recorder never wrote.
- If the trade had been sold at the strike that was recorded (ATM 78,900 PE): sold 181.2 bid at 11:36:10, bought back 28.1 ask at 14:30:03 under the 0-DTE rule. That is **+153.1 pts = +₹3,062/lot** [M quotes; I that the fallback takes exactly this path]. With a correct window, the frozen 79,000 PE would have made about **+₹3,400/lot** [I, ~60 pts richer at both ends].
- On NIFTY no line had any entry after 10:12. Every afternoon point of the 257-pt leg was missed.
- NIFTY A and SENSEX A at 09:43–09:46 are **one market moment**, not two.

**The recorder defect** [M]:
- `chain_SENSEX_2026-11-05.jsonl` has strikes 77,300…78,900 from 09:17 to 15:29, and its `atm` field stops at 78,900 while spot was 79,330.
- NIFTY's list was also fixed at 23,950…24,750 all day. Price stayed inside it, so NIFTY lost nothing.
- On 4 Nov the window re-centred (lowest strike 76,300 → 76,400 → 76,200 → 75,900 …). Today it did not. I did not check the cause.
- Anything built on the SENSEX chain was blind above 78,900 for the whole afternoon. That includes writers ±7, the §1d fronts, OI walls and the OI Flow side. This is the same "sleeping" she saw.

**Not a defect.** The NIFTY B refusal. The gate refused SQUEEZE / not-FAST turns, and across the record those turns lose (§4.2).

---

## 3. The record by day type (28 cached days + today)

The label is from hindsight and is a description only, never a rule:
- **TREND**: |fut 15:00 − open| ≥ ½ of the day's range.
- **RANGE**: not TREND, and the range is below the 09:20 EM.
- **ROTATION**: the rest.

SENSEX takes NIFTY's label. 12 TREND, 10 ROTATION, 2 RANGE, 4 PARTIAL (late-start days) [M, scratch `tally.py` over `out/trades_q_*`, `quant/out/v2_core_trades.jsonl`, `shadow/ledger.jsonl`, `cache/feat_NIFTY_*`].

| line | TREND n · W/L · ₹/lot | ROTATION | RANGE | PARTIAL | **all (28 days)** | + today |
|---|---|---|---|---|---|---|
| demo_sell | 21 · 13/8 · **+39,025** | 12 · 6/6 · +3,940 | 5 · 1/4 · −55 | 5 · 4/1 · +6,522 | 43 · **+49,433** | −1,678 |
| demo_buy | 21 · 13/8 · **+47,618** | 12 · 5/7 · +1,382 | 5 · 1/4 · −432 | 5 · 4/1 · +5,963 | 43 · **+54,530** | +5,958 |
| v2 | 20 · 11/9 · **+35,990** | 19 · 7/12 · +5,759 | 6 · 1/5 · +258 | 5 · 4/1 · +6,584 | 50 · **+48,592** | −352 |

By setup on TREND days:
- A: sell +27,613 / buy +39,745 / v2 +29,954.
- B: sell +11,230 / buy +7,691 / v2 +6,246.

By setup on ROTATION days:
- A: −3,146 / −2,748 / −2,772 (both rows lost).
- C: +2,564 / +2,564 / +5,542.
- v2's fly R: 1 win, 6 losses, −679.

**What the table says, as a trader:**
- All the money is made on trend days, by the first-hour ride.
- Rotation and range days roughly pay for themselves.
- The trend days the engine **misses** are the ones whose trend starts after 10:00: 3 Nov (+180 pts, 0 trades) and today (257-pt leg, 0 NIFTY trades after 10:12). Every cell except the TREND totals is under 15 rows: INCONCLUSIVE.

**0 DTE splits it** [M, research + ledger]:
- A on 0 DTE: sold +850 (without the best −4,079) vs bought **+8,674** (n 7 each).
- A on DTE > 0: sold +28,112 vs bought +32,316 (n 10).
- B on 0 DTE: n 1 each on the record. Today adds one more where buying made +7,286 against the sold ATM's +3,062.

---

## 4. Ratings (out of 10), as a trader would score them

| | edge logic | entries | exits | risk | regime awareness | feel to trade | **overall** |
|---|---|---|---|---|---|---|---|
| **demo_sell** | 6 | 4 | 5 | 4 | 4 | 5 | **5** |
| **demo_buy** | 6 | 4 | 5 | 6 | 4 | 6 | **5** |
| **v2** | 5 | 4 | 5 | 7 | 3 | 4 | **4.5** |

**Edge logic.**
- The day-type idea is her own atlas (the first-hour TREND call decides the day). It is the only part with direction evidence (sign-flip p 0.016, not deflated), and the `legs.py` thresholds were set in-sample.
- v2 loses a point because its expression vote has not beaten the fixed rule (demo_mix §5.2), and F3 encodes in-sample knowledge.

**Entries.** Every trigger is **one minute**: A's first TREND minute, B's turn minute, C's fresh-touch minute with a one-minute front read.
- A buys the extension. Today it filled at the top of the first push (z ≈ +2.3 on 2 Nov too).
- The seller lines can lose a decided trade to a quote lookup (today).
- v2's spreads need two strikes quoted, so they fail more often.

**Exits.** The PALAT-line stop is her object and the right one. It leaks: 3,779 pts across 57 calls in the atlas, and today the ride was stopped 26 min after entry. The 15:00 TIME exit on today's SENSEX B gave back about 130 pts from the 13:50 high. No tested trail beat it (ALGO §7), so leave it.

**Risk.**
- The demo's ₹20k "R" is fictional: the 2–5 lot clamp means nearly every trade is 5 lots.
- A sold option stopped only on the underlying can lose 3R on 0 DTE in 30 min.
- demo_buy's worst case is the premium.
- v2 is the only one with a real book: priced loss, one bet per market, a day stop. Its 5–34 lots sit above her 2–5 lot test size.

**Regime awareness.**
- The gear is set once, by 10:00, and never re-read.
- 10:00–10:59 has no setup.
- A trend leg older than 120 pts is never joined.
- v2's rotation fly is dead.

**Feel.** Sitting through these would feel like this:
- Two small losses at 10:00, then silence for the rest of a 257-pt day: demo_sell today; v2 the same plus a size that changes 5–34 lots.
- demo_buy is the one that would have felt right today, and it was the only line that showed a live open profit.

---

## 5. Improvements, ranked by expected ₹ × how sure

| # | change | ₹ evidence | how sure | where |
|---|---|---|---|---|
| **1** | **Strike window + fallback.** (a) Recorder: re-centre the chain strike list on spot every snapshot, as it did on 4 Nov. (b) Algo: if the chosen strike has no two-sided quote in 3 min, take the next strike further OTM (1, then 2 steps). Log the strike actually used. | Today: **+₹3,062/lot** demo_sell (+₹15.3k at 5 lots); v2's SENSEX B the same bet. On the 28 cached days the fallback changes **0 of 43** trades (`v3_rearm.py --v fallback` = frozen to the rupee) [M]. It costs nothing when the data is clean. | **High.** (a) is a data defect, not a strategy. | (a) the tapemap chain recorder; not mine to touch, cause unchecked. (b) `open_pos()` in `replay.py` / `structure()` + `open_()` in `replay2.py`. Prototyped in `quant/v3_rearm.py` (`fallback`). A frozen-line change, so her word. |
| **2** | **Choose buy or sell by setup** (demo_mix: **buy A, sell B, sell C**) as the default line. v2's vote then has to beat it forward. Note: on 0 DTE the buy side has been better on A (n 7) and on today's B. | 28 days: **demo_mix +₹61,461/lot** (A buy +40,991, B sell +14,793, C +5,677) vs buy-all +54,530, sell-all +49,432, v2 +48,592 [M, `v3_rearm.py --v ""` both expressions]. Today: mix −1,328 (B not filled), or +1,734 with fallback; buy-all +5,958. | **Medium.** The split was chosen after looking and holds in both halves (IMPROVE §2.2); every cell is under 15 rows. | Already derived each evening in `review/derived_lines.py` (demo_mix). Make it the headline line on the Algo tab. No new replay. |
| **3** | **Make the algo loud.** See §6. | Indirect. Today's one big trade (+₹7,286/lot, ~₹36k at 5 lots) was visible only as a grey "TRADE MEIN" pill on the last tab, from a file 45+ min stale. | **High** that she would have seen it; ₹ unmeasurable. | A reader of `shadow/live.json` that writes events into the message stream (`data/messages/`, the Float + Telegram path built 25 Oct). `live_algo.py` stays as it is. |
| 4 | **Live-loop staleness.** A snapshot took 20+ min under paging. live.json was written 14:56 and not rewritten by 15:43. | Today the tab showed "purana … 20 min ago" in muted text while a +5.9R trade was open. | High | Show staleness in red on the Float, not only on the tab. Long run: tail-read the chain (HANDOVER §7.6). Her RAM (A246) is the root. |
| 5 | **Fill the 10:00–10:59 hole / join a running leg.** Register as a *forward comparison line only*: e.g. "the first HOLD after a mid-session TOOT on a leg ≥ 0.5 EM". | Two days in 4 forward sessions where the engine was flat on a trend (3 Nov, 5 Nov). The atlas says late calls lose (first call ≥ 10:00: 1 positive of 9), and the pullback trade is no better (without the best −22 pts). | **Low.** The record is against it. | `review/`, as a comparison line like C3T. Never in the frozen lines. |

**Tested today and rejected (do not build)** [M, `quant/v3_rearm.py`, 28 cached days, causal per-minute reads only]:
- **rearm**: re-read B's gate for 10 min after the turn while the leg stays young. +4 B trades: **−₹6,298/lot** sold, **−₹5,821/lot** bought. On today alone it would have caught NIFTY's 11:3x leg. That is the flips0 trap again: a rule that fixes the day you are looking at.
- **regear**: after an A STOP or opposite-leg exit, allow C again. +4 C trades: **−₹1,460/lot**.

**Traps checked.**
- Every v3 switch reads `per[i]` only. The young-leg cap is the leg's points at that minute (a growing number, but causal).
- Day-type labels are hindsight and are used only to describe, never as a rule.
- No window reaches before the entry.
- NIFTY + SENSEX on the same move are one moment (today's A).
- ₹/lot is never pooled from points.
- Self-check: `v3_rearm.py --v ""` reproduces demo_sell's 43 rows, **+₹49,432 vs ledger + research +₹49,433** (rounding).

**Variant count.** 89 (IMPROVE §5) + rearm + regear + fallback = **92**. Nothing on the record clears the deflated bar.

---

## 6. Making the algo loud (the design side of her complaint)

Today's facts [M]:
- The Algo tab is the last tab.
- An open +364-pt trade showed as a grey pill in a 12 px mono table.
- Staleness was muted grey text.
- Nothing went to the Float, the message window or Telegram (HANDOVER §7.15: deliberately not built).
- The refused NIFTY B (11:31) was one muted line of text: "last refusal …".

**Rules for what gets loud**, all causal and all from live.json:
1. **ENTRY / EXIT** of any line → one row in the message stream and a Telegram line. Example: `ALGO 11:35 SENSEX B ▲ BUY 78900 CE @186.7 · stop 78,888f · 5 lots`.
2. **BIG**: an open algo trade's open profit reaches ≥ 2R, or ≥ ₹5,000/lot. Then the Float row and the tab header turn green-bordered, with a Hinglish chip "BADA MOVE".
   - Today: from about 12:20 (SENSEX 79,100) [I].
3. **REFUSED, LEG STILL RUNNING**: a B refused by the gate whose leg later grows past 1× EM. This is a live number, not a verdict. Example: `NIFTY B refused 11:31 (SQUEEZE) · leg now 200 pts · algo flat`.
   - Amber. It tells her the algo is sitting out a big move, so she decides; the algo never re-enters on it (rearm loses, §5).
   - Today: 13:38, when the leg read 200 pts [M].
4. **COULD NOT FILL**: red, every time, naming the strike and the reason. Today 11:35: `79000 PE not on the record (chain 77,300–78,900)`. This would have surfaced the recorder defect at 11:35 instead of at the review.
5. **STALE > 3 min** in market hours: a red header on the Float as well as the tab.

The tab itself (light mode, a terminal grid, cells ≤ 6 words, chips):
- **Header**: lead with ₹/lot today per line, with demo_mix first.
- **Open trades**: a bigger row with open ₹/lot and the R bar.
- **Refusals**: an amber row while the refused leg is still running.

Not built: it touches `live_algo.py` / the message stream, which belongs to other sessions. It is her call.

---

## 7. What to run tonight / owed

- The 16:10 shadow scores today with fill=True. It will log the same SENSEX B "no quote" refusals (the chain file is the same). Compare its rows to §2 (K8).
- **Owed, not mine:**
  - Why the chain strike list froze on 5 Nov. Re-centring worked on 4 Nov.
  - If the recorder is still frozen tomorrow, SENSEX OI reads are blind on any rally above the first ATM + 2.
- Files:
  - `algo-lab/quant/v3_rearm.py` (prototype; frozen run_day with three switches, default off = frozen).
  - Scratch outputs in the session scratchpad: `tally.py`, `callpeek.py`, `chainpeek.py`, `v3_*.jsonl`.
  - (Later the same evening: the cause was found and fixed by the TapeMap session, A247 / f351830. See §8.6.)

---

## 8. Built 5 Nov evening (on her word: "improve the algo"; market closed, nothing running was touched)

**Status.** Nothing is committed. Nothing was started, stopped or restarted. Both algo tasks were idle (*Ready*) the whole time.

**Who starts what, and when:**
- Windows task **"algo-lab live"** runs `pythonw live_algo.py` on weekdays at 09:14. Its next run is **Fri 6 Nov 09:14**. It imports the new code then, and from that minute writes v3 + `events` into `shadow/live.json`.
- Windows task **"algo-lab shadow"** runs `pythonw shadow.py` on weekdays at 16:10. Its next run is **6 Nov 16:10**. It scores 6 Nov with all four lines, v3's first forward day.
- **The Algo tab:** Vite's hot reload has already loaded the new `AlgoTab.tsx` into the open UI. The rows fill from tomorrow's live.json. The server needs no restart (`/api/algo` serves the file as written).

### 8.1 What changed (files)

| file | change |
|---|---|
| `replay.py` | `P["fallback_steps"]=2` + `nearest_quoted()`. An unquoted strike takes the nearest quoted strike on the same side (1, then 2 steps, OTM first). The row carries `fallback: {planned, used}`. `--fallback_steps 0` = frozen. |
| `quant/replay2.py` | `shift_legs()`: the same fallback for structures, which move whole so a spread keeps its width. `clamp_lots()` → 2–5 lots. The day stop counts bets in R when lots are clamped. `run_pair(..., line="v3")` + `v3_choice()`. v3 has no fly. A row with no fold no longer raises. |
| `shadow.py` | `LINES` + v3. `v3()` scores days from `V3_FROM = 2026-11-06`. Old ledger days are read with `.get`. Kill rule `V3-K6` (−6R from peak → her review). Research block: `quant/out/v3_insample_trades.jsonl`, labelled IN-SAMPLE. |
| `live_algo.py` | v3 in each snapshot. Per line `events`: ENTRY / EXIT / BADA / REFUSED / FAILED, each at the minute it happened. `rs_lot` and `fallback` added to each row. |
| `tapemap/ui-v2/src/algo/AlgoTab.tsx` | v3 line. An **AAJ KYA HUA** block of time-stamped event rows, newest first, with counts. A ₹/lot column. A "79000 nahi mila" chip on a fallback fill. The file had no uncommitted edits by anyone else (checked). |
| `test_fixes_5nov.py` (new) | Fallback (both replays, equal-distance and max-steps cases), the clamp, `v3_choice`, and the BADA first-cross minute. |
| `review/prove_5nov.py` (new) | The proofs and the table below → `review/out/prove_5nov.txt`. |
| `quant/DESIGN.md` §8, `ALGO.md` §10.5, `HANDOVER.md` §0 | The change notes the stamps require. |
| `quant/out/v3_insample_trades.jsonl` (new) | v3's 39 + 2 in-sample rows (22 Sep – 5 Nov). |

### 8.2 Proof [M, `python review/prove_5nov.py`; `python test_fixes_5nov.py`; `python test_shadow.py`; tsc --noEmit clean]

| check | result |
|---|---|
| Fixes OFF, demo_sell vs research + ledger (22 Sep – 5 Nov) | **45 of 45 rows identical**, +₹47,752 = +₹47,752 |
| Fixes OFF, demo_buy | **46 of 46 identical**, +₹60,489 = +₹60,489 |
| Fixes OFF, v2 | **51 of 51 identical**, +₹48,240 = +₹48,240 |
| Fixes ON, demo_sell / demo_buy on the 28 days before today | 0 of 43 rows change (each line) |
| Fixes ON, today | demo_sell gains the SENSEX B sale: −PE78900 for the unrecorded 79000, 11:35 → 14:29, **+153.1 pts = +₹3,062/lot**. v2 gains −PE78900 +PE78500 for 79000/78600: **+107.9 pts = +₹2,158/lot**. demo_buy has no change. |
| v2 lots | Frozen 5–36, now 5 on every row. ₹/lot is identical on all 51 rows. The R-based day stop changed no row. |
| tests | `test_fixes_5nov ok`, `test_shadow ok` |
| live end-to-end | `live_algo.snapshot` on 5 Nov from the evening caches (the scratch `live_check.py`; jarvis.build was not run). Every line and its events came out as expected (§8.5). At 13:40 there is no REFUSED row (the leg was 200 < EM 222). At the close it appears at **13:42** (leg 224 ≥ EM 222, now 257, TREND). |
| the tab | The tab was loaded with the scratch snapshot injected into the page's fetch (nothing on disk changed). Rows rendered: BADA MOVE as solid ink; CHHODA · LEG CHAL RAHA as amber outline; FILL NAHI as solid amber (one labelled sample row); no console errors. The page was reloaded clean after. |

### 8.3 v3: what it is, and its in-sample numbers

**What v3 is:**
- The demo's three triggers (A, B, C), unchanged.
- **BUY the first-hour ride (A); SELL the afternoon leg (B)**, 1 step ITM, or a credit spread on 0 DTE after 11:00.
- C sells the defended side, as in v2.
- **No fly.**
- v2's risk layer: priced stop, 1.5× risk cap, one bet per market, a −2-bet day stop.
- **2–5 lots**, and the strike fallback.

**The expiry-day exception** (B on 0 DTE buys instead) was decided on the 28 days before today. With it the 28 days make +₹44,543/lot; without it +₹45,128. That is one row each way, so it stays **OFF** (`V["v3_0dte_buy"] = False`). Today alone would have said ON (+₹6,992 vs +₹1,864). Choosing it on today's evidence is the trap §5 names.

**In-sample (22 Sep – 4 Nov, 28 days)** [M]: **+₹45,128/lot, 39 trades**, against v2's +₹48,591 (50), demo_buy +₹54,530 (43) and demo_sell +₹49,433 (43). Where the gap comes from [M]:
- **One bet per market** costs **₹8,861**. Without it: +₹53,989, 43 trades. The demo lines take NIFTY and SENSEX on the same move, which is double exposure, not double edge. v3 drops 5 doubled SENSEX rows (8 Oct A −322, 19 Oct B +4,103, 27 Oct C −718, 29 Oct A +7,922, 30 Oct B +853) and gains one (30 Oct SENSEX C +2,977).
- **The 1.5× risk cap** costs **₹6,590 on one row**. Without it: +₹51,718. 24 Sep SENSEX 0-DTE long put: v3 was capped at −₹668; held, it made +₹5,922. On a bought option the loss is already capped by the premium. Not changed: one row is no evidence.
- Without either: +₹60,579 (43), within ₹900 of demo_mix's +₹61,462.
- **v3 vs v2:**
  - B is identical (both sell B): +₹8,956 on 12 trades.
  - C: ₹9,371 vs ₹9,627.
  - v2's fly lost ₹1,417 on 12.
  - A: +₹26,801 vs +₹31,427. Most of the gap is the 24 Sep row (v2 sold it for +₹3,621).
  - The two are within one trade of each other. INCONCLUSIVE; its score starts 6 Nov.

**Today, v3** [M]:
- The A trade went to SENSEX (it fired first; NIFTY's was "same bet"): +CE78800, 09:43 → 10:07, **−₹294/lot**.
- B: SENSEX −PE78900 +PE78500 (fallback from 79000/78600), 11:35 → 14:29, **+₹2,158/lot**, BADA at 13:19.
- Total **+₹1,864/lot**.

### 8.4 The table: 28 days + today, ₹/lot (trades), fixes ON [M]; v3 IN-SAMPLE

Day type is a hindsight label, a description only:
- **TREND**: |close − open| ≥ ½ the range.
- **RANGE**: under EM.
- **ROTATION**: the rest.

The 28 days hold 12 TREND, 10 ROTATION, 2 RANGE and 4 PARTIAL; today is TREND. Every cell except TREND has fewer than 15 trades: INCONCLUSIVE.

| line | 28 days | TREND | ROTATION | RANGE | PARTIAL | today 5 Nov | frozen, 28 days |
|---|---|---|---|---|---|---|---|
| demo_sell | +49,433 (43) | +39,025 (21) | +3,940 (12) | −55 (5) | +6,522 (5) | +1,382 (3) | +49,433 (43) |
| demo_buy | +54,530 (43) | +47,618 (21) | +1,382 (12) | −432 (5) | +5,963 (5) | +5,958 (3) | +54,530 (43) |
| v2 | +48,591 (50) | +35,990 (20) | +5,759 (19) | +258 (6) | +6,584 (5) | +1,807 (2) | +48,591 (50) |
| **v3 (IN-SAMPLE)** | +45,128 (39) | +31,981 (18) | +6,462 (12) | +351 (4) | +6,334 (5) | +1,864 (2) | — |

Today with the fixes: demo_sell +₹1,382 (was −₹1,680 in the 16:10 ledger); v2 +₹1,807 (was −₹351).

### 8.5 What the Algo tab now shows (5 Nov from the caches, demo_buy's events)

| time | what | Hinglish chip + number |
|---|---|---|
| 09:43 / 09:46 | GHUSA (A, SENSEX / NIFTY) | kharid kar ghusa |
| 10:07 / 10:12 | NIKLA (PALAT / STOP) | ₹−294/lot · ₹−1,034/lot |
| 11:35 | GHUSA (B, +CE78900 × 5) | kharid kar ghusa |
| **13:25** | **BADA MOVE** (open +127.2 pts = 2R) | khula ₹+2,543/lot |
| **13:42** | **CHHODA · LEG CHAL RAHA** (NIFTY B refused 11:31: speed not FAST, SQUEEZE; leg 224 ≥ EM 222) | leg 257 pts |
| 14:59 | NIKLA (TIME 15:00) | ₹+7,286/lot |

The seller lines show "79000 unquoted" on the 11:35 entry. A trade the chain cannot fill even with the fallback shows **FILL NAHI**.

**Colours:**
- `theme.ts` keeps green and red for direction only, so loudness is weight, solid ink and the caution amber, never a P&L colour.
- FILL NAHI is **solid amber, not red**. The brief asked for red, but red here means "down" on her screens. Her call if she wants it red anyway.
- A refused leg shows **once**, not once per line.

### 8.6 Jarvis A251 and the chain fix A247: what they change for the lines

**A251** (PALAT? holds until a new extreme) changes **no trade**.
- No line decides on a Jarvis word. The lines read the `legs.py` leg (quality, lean, flips), writers, Sides, speed, fronts and pushes.
- `aword` (the ACTION word) is only stamped on each row's `reads`, and from 6 Nov that stamp may read PALAT? longer.
- f351830 did not touch `legs.py`. The cached days were built before it, so the in-sample numbers stand.

**A247** (the chain window follows spot), from her next server restart:
- Fewer fallback fills.
- SENSEX fronts and writers above the opening ATM are recorded on rally days. That changes C's §1d gate inputs (more complete), forward only.

### 8.7 Telegram and the message stream: design + diff, NOT applied (A251 cap is open)

**What it does:**
- A new kind `ALGO` in `tapemap/messages.py`, built purely from `shadow/live.json` (the server already serves that file).
- **To Telegram:** only BADA / REFUSED / FAILED, with their own cap (6 a day), outside JARVIS's 20.
- **Window only:** ENTRY / EXIT.
- **Freshness:** telegram_out's 10-min gate (`FRESH_S` 600) drops events that are already old. A live loop stalled by paging stays quiet instead of buzzing late, and the window still shows them.

```diff
--- tapemap/messages.py
-KINDS = ("HEALTH", "READ", "SETUP", "LEG", "DIN", "JARVIS", "TRADE")    # the order of one close's lines
+KINDS = ("HEALTH", "READ", "SETUP", "LEG", "DIN", "JARVIS", "TRADE", "ALGO")
+ALGO_WORD = {"ENTRY": "ALGO GHUSA", "EXIT": "ALGO NIKLA", "BADA": "ALGO BADA MOVE",
+             "REFUSED": "ALGO CHHODA · LEG CHAL RAHA", "FAILED": "ALGO FILL NAHI"}
+
+
+def algo(live, day):
+    """algo-lab/shadow/live.json's `events` (live_algo.py, 5 Nov) as messages, write-once by idx|ALGO|t|word|line:setup.
+    A refused leg is one market fact: said once, not once per line. Pure; [] for another day or a not-ok file."""
+    if not (live or {}).get("ok") or live.get("day") != day:
+        return []
+    out, said = [], set()
+    for ln, L in (live.get("lines") or {}).items():
+        for e in L.get("events") or ():
+            if e["kind"] == "REFUSED" and (e["idx"], e["t"]) in said:
+                continue
+            said.add((e["idx"], e["t"]))
+            n = e.get("num")
+            lvl = (f"₹{n:+,}/lot" if e["kind"] in ("EXIT", "BADA") else f"leg {n} pts" if e["kind"] == "REFUSED" else None) \
+                if n is not None else None
+            out.append(_msg(e["t"], e["idx"], "ALGO", 0, ALGO_WORD[e["kind"]], ln, lvl, e.get("text"), id=f"{ln}:{e['setup']}"))
+    return out
--- tapemap/server.py  (_msg_pass, after the Jarvis block)
+    try:                                                                    # A253: the paper algo's events (5 Nov)
+        al = messages.algo(json.loads((ROOT.parent / "algo-lab" / "shadow" / "live.json").read_text("utf-8")), day)
+    except Exception:
+        al = []                                                             # no file / mid-write: the next pass reads it
-    _msg_write(day, messages.build(rr, dr) + pal + hs + jv + ([h] if h else []), now)
+    _msg_write(day, messages.build(rr, dr) + pal + hs + jv + al + ([h] if h else []), now)
--- tapemap/telegram_out.py  (wants)
+    if k == "ALGO":
+        return w in ("ALGO BADA MOVE", "ALGO CHHODA · LEG CHAL RAHA", "ALGO FILL NAHI")   # ENTRY / EXIT: the window only
```

Plus a per-day ALGO cap of 6 in `telegram_out.plan`, the same shape as JARVIS_TG_DAY, written when the A251 cap is settled. The server change needs her restart.

### 8.8 Not done / owed

- **The Float.** The loud rows are on the Algo tab only. Showing BADA / REFUSED / FAILED on the Float, and a red-on-stale header, waits on §8.7 (the Float reads the message stream).
- **v3's risk cap on bought options.** It cost ₹6,590 on one row. A reason exists (a long's loss is bounded by its premium), but one row is not evidence. Watch it forward.
- **The 10-minute B re-check and the zone-fade re-arm** were not built, as instructed: −₹6,298 and −₹1,460 on the record (§5).
- **`quant/v3_rearm.py`** stays a prototype; v3 lives in `replay2.py`.
- **The ledger.** Rows before 6 Nov carry no v3, and v2's forward rows of 2–5 Nov were scored at 5–36 lots. Compare v2 in ₹/lot, which the clamp does not change.
