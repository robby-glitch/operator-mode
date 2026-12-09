# Battle-meter brainstorm — handoff for a new session with Fable 5.2

**Written 28 Nov 2026 (night), on Mary's word:** "summarize everything and put all our brainstorm as well as Fable's and I'll
take it into a new session". Still brainstorming: **no standing rules** — every idea below, including anything that looks
like a rule, is open and to be judged from first principles and the data. Only the research mechanics are fixed: read-only
on `data/`, new files only under `docs/research/`, no edits to TapeMap modules, no commits, never start the live server,
every number [M] measured or [I] inferred.

Read in this order: this file → `FABLE-BATTLE-METER.md` (same folder) → her method `docs/her-method/HOW-I-READ-THE-MARKET-2026-11-18.md`.

---

## 1. Her edge, from first principles (agreed 28 Nov)

- **The place:** her VWAP ±2σ to ±3σ bands on 3-minute bars — where the day's volume says price is furthest from fair.
  Whoever trades out there is the latest, most emotional, worst-priced trader (the breakout buyer at the high, the panic
  seller at the low). The other side of their trade is the option writer / passive seller.
- **The fuel:** when that push stops getting price to follow, the late traders are trapped; their stops and writers'
  covering are forced flow that carries price back toward VWAP ("trapped inventory is the fuel"; "who gives up first
  becomes the fuel"; short covering = the fastest moves).
- **Why it pays:** the payoff shape. One month, 87 signals each alone [M]: 26 won, average win +102 vs average loss −41,
  top 5 winners = 42 % of winning points. Small stop beyond the extreme, big target at fair value.
- **When it fails:** cascade / trend days — each new extreme brings fresh forced flow, the extreme isn't the end.

## 2. What happened (27–28 Nov) — the record of tests

| Step | What we found [M] | Where |
|---|---|---|
| 27 Nov replay | PLAN B took 3 fade BUYs (−90, stand-down); missed the with-trend 10:15 SELL (+199.8 alone) because a losing BUY was open and the SELL was shallow. Its only trend skip (VWAP untouched 120 min) never fired before the signals ended. | NOTEPAD A545 |
| Blind judges | 4 fresh Claude judges with her method, outcomes hidden, 87 signals: skipped 80 (skipped +275.5, taken −101.4); confidence ran backwards. A judge that skips on "trend / no room" cuts the fat-tailed winners. | `docs/research/2026-11-28-signal-judge-replay/` |
| Data at the trigger | Fresh positions against the signal in the last chapter (34, +636.7) and writers backing the move (61, +539.9) went with winners; day already 100+ pts against (32, −283.1) and a weak push — covering/unwinding (30, −172.4) — with losers. | `signal_features.txt` |
| Skipped signals | Holding a WINNING trade through opposite signals: 16 such signals skipped, −28.0 together (right). Holding a LOSING trade cost 27 Nov's +199.8. | `skipped_signals.txt` |
| Day atlas (41 sessions, 141 signals) | Morning fades that caught the day's turn on trend days: 10, +1,442 (8 won); morning fades against the trend: 22, −928 (0 won). A trend readable at 10:30 held to the close 14/18 days. Pullback signs: trend-side writers kept adding 55/58; no VWAP reclaim 48/54; bounce < ⅓ of the move 15/15. Only 1 of 141 plan signals went with the trend. | `docs/research/2026-11-28-day-atlas/ATLAS.md` |
| Phase-1 test (spec + 6 tasks, 34 tests, parity with the live plan on 499 two-year sessions) | Full hold rule (hold winners, flip a losing trade on a with-day high-score opposite) PASSED on 33 recorded days (+1,946 → +3,327 lot-pts, drawdown 1,524 → 1,367); on two years only "hold, never flip" could be tested and it halved lot-points. RIDE: 1 trade, too few. A static checklist size score: INCONCLUSIVE, and it sized 6 of 10 morning turn winners down. | `docs/research/2026-11-28-fuel-regime-test/RESULTS.md`, NOTEPAD A546 |

## 3. The battle meter — her idea (28 Nov)

Her words, condensed: every data point is a camera on the fight between buyers/writers and sellers/writers. Show each as a
**ratio** (50-50, 60-40, 70-30) and its **trend every 5 minutes** (growing, shrinking, staying) at the signal, and how it
behaves after. "If the market is 50-50 at multiple levels, we can expect rotation — my buy and sell zones can act. If the
difference is too much, 70-30, the market becomes one-sided, so signals from the opposite side might not work — score them
less." She knows the two-year backtest lacks most cameras; the live market has them all ("6 data points = 6 ways to look at
the market").

**Three readings per camera (her choice: "C both, day and recent window"; "same three ways" for every camera):**
1. who leads the **day** (since the open);
2. who leads the **last 15 minutes**;
3. the **speed** — how fast the day's lead is changing. Her words: "when the move is happening the difference grows, and
   when it comes to an end the speed by which one side was winning slows down — that's also exhaustion for me."

**Four states I proposed:** BALANCED (fade fine) · PUSHING (stretched and widening → opposite fade low) · EXHAUSTING
(stretched, speed stalled, recent turning → the turn, fade high) · ALREADY TURNED (late to join the old side).

**Cameras on record** (OI Flow for 2 years via `docs/setup-review/oi_rebuilt/` — per-strike OI minute by minute, 522 days,
27 Sep 2024 – 9 Nov 2026; the rest only on the 46 recorded days in `data/frame/`): OI Flow % (put vs call writing ±400 of
ATM) · writers at the walls · writing vs unwinding · order flow buyers vs sellers (Dext) · CVD · tape aggressor · futures OI vs
price · option premium pressed vs bought · concentration · trapped/pace/gear · price stretch · index sync · VPIN · big
prints. No saved history for option order flow from the Dext app bridge.

## 4. My 3-day read, and the correction

I measured OI Flow (day %, speed, last-15 %) on 21 Oct, 6 Nov, 28 Oct and read "winners fired when the lead was stretched
and its speed stalled while the last 15 minutes turned". **That read looked ahead:** my 5-minute rows were sampled after the
trigger close; the "slowing" and "turning" came 7–18 minutes after the signal. Fable caught it.

## 5. Fable 5.2's findings (3 days, 16 plan signals, every camera, no look-ahead — a description, not a rule)

- **States read backwards as an entry score.** At the trigger close: pushers still pushing hard (≥ 50 % of their best
  15-min rate) → 8 signals, +331.5, all 3 winners (21 Oct 09:45 SELL +383.8 at 88 %; 28 Oct 10:24 BUY +178.7 at 74 %;
  28 Oct 13:03 SELL +40 at 94 %). Weak/tired push (< 50 %) → 7 signals, −298.4, none won. Her "exhausting" label → 5, −207.5.
- **Why:** price is at the band because one side just pushed, so the last-15 sat with the pushers at 16 of 16 triggers; a
  hard push is what MAKES the trapped traders; a slow drift traps nobody. OI Flow turned a median 19 min after the price
  extreme; the trigger closes ~6 min after it → **exhaustion on OI Flow is a confirmation seen after entry, not an entry
  score.**
- **Among pushing fades:** strong push AND the pushers have owned the day for < ~95 minutes → +342.7, all 3 winners; the
  rest −330.3, none (cuts chosen after seeing outcomes — to be tested fresh). 6 Nov (bulls owned the day; every SELL lost)
  fits; nothing at the trigger separated 6 Nov 09:57 (−55.9) from the winners.
- **No vote works (A, B or C):** the cameras should disagree at a turn — 6 Nov order flow said 41–46 % buyers all day (two
  opening minutes of −2,793 / −2,523 lots poisoned the since-open sum) while OI Flow said bulls 68–77 %. Proposed instead: a
  **relay**, one job per camera — OI Flow: who owns the day and was fuel just made; order flow: turns first at the trigger
  (led OI Flow in 10 of 11 turns, on losers too); then the writers / OI Flow answer after entry; futures OI: what the push
  was made of (covering vs fresh — the only camera that told 21 Oct 09:45 from 6 Nov 09:57, two cases).
- **Missing in the design:** size beside every ratio (a +191 last-15 sat on a quarter-size amount; 54 % of last-15 readings
  fall outside ±100 over 522 days); speed measured against the pushers' own best rate (the since-open speed shrinks by
  arithmetic — median 6.1 per 5 min in the first hour vs 1.9 at midday); a day anchor that drops the opening prints; a fifth
  state for "pushers behind on the day"; the frame's tape aggressor is wrong (said sellers all 28 Oct vs 60–70 % Dext buyers).
- **Repeat cameras:** write/unwind, premium, trapped side repeat OI Flow (same chain); concentration and walls flat on these
  days; index sync, big prints and pre-server frame cameras: could not check.
- **"Flip within 15 minutes = hold, else cut"** would have cut 2 of the 3 winners (incl. 28 Oct 10:24 +178.7).
- **Fable's next step:** one pre-registered question on the two-year OI Flow record (499 sessions, halves, these 3 days left
  out), bar written before any number is read: do weak-push fades and fades against a side that has owned the day lose in
  both halves? Until then no score, no size change, no skip. (She chose to brainstorm more first.)

## 6. Her latest answer (the open thread)

Asked "which slows first at your zone when a move ends?", Mary: **"A — delta flips first, then OI Flow slows, or a
combination of all, and maybe location also — where it is happening."**

This matches her 17 Nov description of a top ("the first time in 15 min delta turned negative right at the top … fomo
entry for the buyer") and Fable's relay (order flow turns first, OI Flow 10–20 minutes later). The working picture:
1. **Fuel just made** — a fresh, hard push into her zone (OI Flow lead widening; the side not owning the day for hours).
2. **The pushers' aggression fails at the extreme** — delta flips, or heavy delta with price not following (order flow
   turns first) — **at a meaningful location** (her zone, a level: PDH/PDL, value area, LVN/HVN, OI floor, a relative equal
   high).
3. **After entry the writers' lead slows and flips** — OI Flow speed drops: the confirmation to hold.
Bad fades: a tired drift (no fresh fuel), or pushing into a side that has owned the day for hours and keeps adding.

## 7. Open questions to take up with Fable

1. Location: which locations carry the delta-flip read (her band only, or levels too), and how to measure "at a level"
   causally?
2. Delta flip: what exactly counts — sign change of the 5-min / 15-min delta, delta against price on the trigger bar,
   absorption (heavy delta, price stuck), CVD turning from its extreme? Which is visible at the trigger close?
3. "Owned the day": the right measure (minutes since the lead last changed side? share of the day the lead has held?) and
   why it matters from first principles.
4. How to show it live: a relay strip (fuel → aggression → answer) per signal, with size beside each ratio.
5. Whether the after-entry OI Flow answer can become a hold / add / exit read that keeps the winners (the 15-minute flip
   rule failed).
6. The test: what one pre-registered question to ask first (two years for OI Flow; 46 recorded days for the rest), and the
   bar.

## 8. Files

- `docs/research/2026-11-28-battle-meter/FABLE-BATTLE-METER.md` — Fable's write-up and tables (same folder: its scripts).
- `docs/research/2026-11-28-fuel-regime-test/` — phase-1 test code, `RESULTS.md`, `results_tables.txt`.
- `docs/research/2026-11-28-day-atlas/ATLAS.md` — 41-session day atlas.
- `docs/research/2026-11-28-signal-judge-replay/` — blind judges, features at the trigger, skipped signals.
- `docs/superpowers/specs/2026-11-28-fuel-regime-score-and-hold-design.md` — spec rev 2 (phase 1 done).
- `docs/her-method/HOW-I-READ-THE-MARKET-2026-11-18.md` — her method in her own words.
- `docs/live/NOTEPAD.md` rows A544–A546.
