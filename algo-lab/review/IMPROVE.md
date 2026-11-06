# IMPROVE.md — a second quant's read of the algo-lab lines (Tue 3 Nov 2026, 04:30 IST, before forward day 2)

Written against `HANDOVER.md`, `ALGO.md`, `RESULTS.md`, `quant/{REVIEW,DESIGN,RESULTS}.md`, `shadow/ledger.jsonl` (one forward day) and
the code. Nothing in `algo-lab/` outside `review/` was edited; the three forward lines stay frozen. Conventions: **[M]** measured
(script + command named) · **[I]** inferred · counts never rates · a cell under 15 trades is INCONCLUSIVE · premium points never pooled
across indices (₹ per lot is the cross-index unit: NIFTY 65 × pts, SENSEX 20 × pts) · a **market moment** = day + setup + direction,
so NIFTY and SENSEX on the same move count once.

Scripts (all read-only on the record, outputs in `review/out/`):
`review/paired_expr.py` (sell vs buy on the same 40 triggers) · `review/derived_lines.py` (the evening report: ₹/lot + moments,
demo_mix, K8, C3/C3T, the straddle null) · `review/straddle_oos.py` (the 10:00 straddle on every chain day, out-of-sample days apart).

---

## 0. The five changes I would make first

1. **Change what she is told, not what is traded:** ₹ per lot and market moments become the headline; R stays line-internal. The
   "always-buy beat both" claim is mostly an R-denominator effect (sell's R_prem is 1.34× buy's on the same trade); in ₹/lot buy
   leads by ₹6,105 on 40 pairs, was level in-sample, and the sell line has the steadier per-day record (t 2.96 vs 2.44) [M, §2.1].
2. **Add `demo_mix` (buy A · sell B · sell C) as a derived fourth line**, computed each evening from the two frozen demo rows — zero
   compute, no new replay — so "does v2's expression engine beat a fixed rule?" (HANDOVER's first forward question) is measurable [§2.2].
3. **Add `C3T` as a comparison line for the zone fade:** the §1d gate read over 3 minutes (BUILDING in ≥ 2 of t−2..t) and every TREND
   leg running into the band refused. The forward day's entire gain (SENSEX C +₹3,406/lot) passed through a front that read BUILDING for
   exactly one minute, inside a 526-pt down leg; 4 of 12 C entries (2 Nov included) did the same [M, §2.3]. A comparison line, not an edit.
4. **Kill the 10:00 rotation straddle as the fly's replacement.** Out of sample (35 chain-only index-days before 22 Sep, never seen by
   either author) it made −₹1,598/lot, 24 W / 11 L — wins small, loses big [M, §2.4]. Keep it only as a benchmark row in the review report.
5. **Plumbing:** the forward ledger is NOT in git (HANDOVER §10 says it is); automate K8 in `review/` (done: 7 of 7 rows identical live vs
   evening on 2 Nov); the `--out` relative-path trap in `live_algo.py`; November `HOLIDAYS` / `ROLL_DAYS`; "R without best +0.00" on a
   single losing row; K6's pooled premium points [§1].

Nothing here beats the frozen lines on evidence. Everything is a better yardstick or a comparison line for the forward record.

---

## 1. Bugs and plumbing (separate from strategy; none changed a forward number)

| # | where | what | severity | fix (where it may live) |
|---|---|---|---|---|
| P1 | `live_algo.py` `--out` | `features` chdirs to `tapemap/`, so a **relative** `--out` resolves inside `tapemap/`. `python live_algo.py --day 2026-11-02 --upto 09:41 --out review/out/x.json` raised `FileNotFoundError: review/out/x.json.tmp` [M]; had `tapemap/review/out` existed it would have **written into tapemap/**. The scheduled run uses the absolute default `OUT`, so the live loop is unaffected. | trap, not live | always pass an absolute path (HANDOVER §5's test command should say so); the one-line fix `a.out = os.path.abspath(a.out)` before the `features` import is a frozen-file edit, so it waits for her word |
| P2 | §1d gate, `replay.py:372` / `replay2.py:614` | the gate reads ONE minute's front state. The strongest front per minute changes state 1,311 times in 12,258 NIFTY minutes (10:00–14:30, 25 days) and 117 of its 3,464 BUILDING minutes are one-minute islands [M]; the touch minute is exactly when writers answer, so **4 of 12 C entries** fired on a strike that was BUILDING for the entry minute only (22 Oct NIFTY +₹91; 27 Oct NIFTY −₹1,086 and 27 Oct SENSEX −₹718, both fronts not in the top-4 two minutes earlier; **2 Nov SENSEX +₹3,406**) | design, not crash | comparison line C3 / C3T (§2.3); never an edit of the frozen lines |
| P3 | C's "not inside an unflipped TREND leg" guard, `replay.py:369` | implemented as `flips == 0`, the object ALGO §10.1 itself calls dead ("counts opening PALATs"); after the open it is a near no-op. 3 of 12 C entries sat inside a TREND leg running into the band (22 Oct NIFTY +₹91, 22 Oct SENSEX −₹190, 2 Nov SENSEX +₹3,406); 10 touches were refused by it [M] | design | C3T refuses all of them (§2.3) |
| P4 | `shadow.kill_rules` K6 | the "buy beats sell by ≥ 100 pts" gap **pools premium points across NIFTY and SENSEX** (SENSEX pts ≈ 1.58× NIFTY's, REVIEW §4). K6 is registered as written; it can stay, but the review report shows the gap in ₹/lot per index beside it | reporting | `review/derived_lines.py` (done) |
| P5 | `shadow.cells` | "R without best" on a single losing row prints **+0.00** (SCOREBOARD 2 Nov: NIFTY A −0.43 → "+0.00"). Under 2 rows the cell should read "—" | cosmetic | review report prints the same cell honestly; the frozen scoreboard waits |
| P6 | `quant/replay2.py` `HOLIDAYS`, `replay.py` `ROLL_DAYS` | Oct only. November's exchange holidays and the monthly roll (last Tuesday of Nov) are missing: v2's T (theta, IV) is off by a day near a holiday; the `roll` flag is cosmetic on both lines | known (HANDOVER §7.3–4) | add on her word before they arrive; until then the review report flags the day |
| P7 | K8 / F-K8 | "check by hand" in HANDOVER §5. Now a script: `review/derived_lines.py` compares `shadow/live.json`'s final rows to the ledger line. **2 Nov: demo_sell 2/2, demo_buy 2/2, v2 3/3 identical** [M] | done | run it at every evening review |
| P8 | live startup, 09:14 | `rho_for` + one snapshot = 7 s on 2 Nov at 09:41, 4 s on the 3 Nov path (the first run with a forward day in the ledger, exercised tonight: FOLDS tail `[[26–30 Oct], [2 Nov]]`, rho A 1.341 n 15 · B 0.769 n 11, no crash) [M] | fine | nothing |
| P9 | `replay2.T_of` | counts trading time to 15:30; F&O now trades to 15:40 (tapemap CLAUDE.md). 10 min/day of T, negligible | cosmetic | nothing |
| P10 | v2 sizing on the tab | 2 Nov: 36 lots on the fly, 10 on the A, 11 on the C — her test size is 2–5. The ₹ column is at those lots; ₹/lot is the honest cross-line number (already on SCOREBOARD) | display | headline ₹/lot (§2.1) |
| P11 | `shadow/ledger.jsonl` | HANDOVER §10 says the ledger "IS tracked (the forward record)"; `git ls-files algo-lab/shadow` is **empty** and `git status` shows `?? algo-lab/shadow/ledger.jsonl` [M]. The forward record lives in one uncommitted file; it is rebuildable from `data/` only while the raw days exist (HANDOVER §7.14) | record safety | `git add algo-lab/shadow/ledger.jsonl` on her word (no commit was made by this review) |

**Not a bug, checked:** live `fill=False` vs evening `fill=True` gave identical trades on 2 Nov; `chainx` int→str key round-trip is handled
(HANDOVER §6.4); a holiday or a late task start degrades to "could not check" (read in `live_algo.snapshot`); memory ~480 MB [HANDOVER].

---

## 2. Strategy proposals (ranked)

### 2.1 Report ₹ per lot and market moments first; R is line-internal and the buy-vs-sell R gap is a denominator effect

**What changes.** The review's evening report (`review/derived_lines.py`) leads with ₹/lot, W/L counts, sum without the best, and
market moments; R is shown after, and never compared across expressions. The frozen SCOREBOARD is untouched.

**Evidence** [M, `python review/paired_expr.py`, 40 pairs = the same triggers, sold 1-step ITM vs bought ATM]:

| cut | n | sell ₹/lot (W · wo best) | buy ₹/lot (W · wo best) | buy > sell | sell R | buy R |
|---|---|---|---|---|---|---|
| all | 40 | **+47,938** (23 · +38,890) | **+54,043** (22 · +40,724) | 15 of 40 | +29.2 | +49.3 |
| in-sample | 21 | +24,231 (12 · +17,878) | +24,102 (12 · +15,048) | 8 of 21 | +17.0 | +26.2 |
| hold-out | 19 | +23,706 (11 · +14,658) | +29,941 (10 · +16,622) | 7 of 19 | +12.2 | +23.1 |

- The R gap (+49.3 vs +29.2) comes from the denominator: `R_prem = |Δ| × R_fut × 1.25` for a sale, × 1.0 for a buy, so **sell's R_prem is
  1.34× buy's on the same trade** (median; min 0.98, max 2.20, n 29 A/B pairs). The quant's priced-risk version (+47.4 vs +22.2 R) has the
  same shape: the vol bump and convexity make a short's planned loss larger. Both are *legitimate* per-unit-of-stop-loss views — realised
  STOP exits on A did cost more sold (−₹11,999 vs −₹8,444 on 5) — but neither is "buying made twice the money". In ₹/lot buying made 13% more.
- Per-day t in ₹/lot (25 days, no-trade days = 0): **demo_sell 2.96, demo_mix 2.77, demo_buy 2.44**; the deflated bar at 89 variants is 3.00.
  Nothing clears it; the sell line is the steadiest, the reverse of the R headline.
- Market moments: the demo's 40 trades are **32 moments** (6 days doubled across indices: 8 Oct A▼, 29 Oct A▲, 19 Oct B▼, 30 Oct B▲, 22 Oct C▼,
  27 Oct C▼); v2's 45 trades are 43 moments. Effective n is smaller than every table says.

**Expected effect.** None on P&L; it changes which line she believes. Zero free choices. **Forward:** the report runs on the ledger.
**Effort:** done (`review/derived_lines.py`, `review/out/derived_2026-11-02.md`).

### 2.2 `demo_mix` — buy A, sell B, sell C — as a derived fourth line

**What changes.** A fourth line that takes, trade by trade, demo_buy's row for setup A and demo_sell's row for B and C. Same triggers,
stops and clock by construction; no new replay, no new code in the frozen files; computed from the ledger each evening.

**Evidence** [M, `review/paired_expr.py`]:

| setup | n | sell ₹/lot (wo best) | buy ₹/lot (wo best) | buy > sell | in-sample buy−sell | hold-out buy−sell |
|---|---|---|---|---|---|---|
| A | 16 | +30,216 (+21,168) | **+42,557** (+29,239) | **12 of 16** | +1,932 (6 of 9) | +10,408 (6 of 7) |
| B | 13 | **+15,449** (+9,446) | +9,214 (+4,072) | 3 of 13 | −2,062 (2 of 6) | −4,174 (1 of 7) |
| C | 11 | +2,272 (+406) | same (C always sells) | — | — | — |

- The split holds in both halves and in both indices (NIFTY A buy>sell 8 of 11, SENSEX A 4 of 5; SENSEX B sell>buy 7 of 9). It is also
  exactly what v2's F1 learned walk-forward (ρ̂ A 1.06 → 1.46, B 0.79–0.86, quant RESULTS §1) and what its contaminated F3 encodes.
- Record: demo_mix **+₹60,278/lot** (wo best +46,960; in +26,163 / hold +34,115) vs demo_buy +54,043 vs demo_sell +47,938 — the best of
  three, chosen after looking, so it is the 89th variant in the ledger, not a result. Per-day t 2.77 (bar 3.00).
- Why it matters: v2 (+₹47,612/lot) traded the same split with sizing, dedup and a fly on top and ended **below** demo_mix in ₹/lot. If the
  engine cannot beat the fixed rule forward, the engine is the thing to retire, not the rule.
- 2 Nov: demo_mix = demo_buy (+₹1,840/lot: A −1,566, C +3,406).

**Overfitting risk.** One free choice (the per-setup split), seen on all 25 days (F3's contamination applies). Survives the in/hold split
in sign on A and B; every cell n < 15. Would not pass the deflated bar today.
**Forward judging.** Derived from the two frozen demo lines; judged at K6's n = 20 A rows beside demo_sell / demo_buy, and against v2 at
F-K2's 20 A bets. Never edits the ledger. **Effort:** done (`derived_lines.demo_mix`).

### 2.3 `C3T` — the zone fade with a 3-minute §1d gate and the TREND-into-band guard as ALGO §3.3 wrote it

**What changes.** Two rules, both in the ALGO's own words, applied as a comparison line (`derived_lines.c_variants`, which runs the
untouched `replay.run_day` on an in-memory copy of the cache with (a) each front's state replaced by its 2-of-3 consensus over t−2..t and
(b) `flips` forced to 0 so the existing guard refuses every TREND leg running into the band):
- **C3**: the defending front must read BUILDING in ≥ 2 of the last 3 minutes (P2);
- **C3T**: C3 + no fade inside a TREND leg running into the band, flipped or not (P3; atlas §2/§9: on a trend day the band is not a top).

**Evidence** [M, `review/derived_lines.py`; the research days via the one-off in this review]:

| line | n (moments) | W / L | ₹/lot | wo best | in-sample | hold-out | 2 Nov |
|---|---|---|---|---|---|---|---|
| frozen C (demo_sell) | 11 (7) | 6 / 5 | +2,272 | +406 | +3,376 | −1,104 | **+3,406** |
| C3 | 13 (9) | 7 / 6 | +4,386 | +1,422 | +2,615 | +1,772 | no trade |
| C3T | 10 (7) | **7 / 3** | **+7,002** | +4,038 | +3,240 | +3,762 | no trade |

- C3 refuses the 4 island entries (research: +91, −1,086, −718; forward: +3,406) and accepts 5 touches the frozen gate had refused on a
  one-minute lapse of the same strike or had blocked inside the hour (+2,964, +1,456, −1,592, −1,800, −625) — the consensus cuts both ways.
- C3T further refuses the 3 TREND-into-band touches C3 kept (−1,800, −625, −190). Across both lines the TREND-into-band entries are
  5 moments: 2 won (+91, and the forward day's +3,406), 3 lost (−1,800, −625, −190).
- The 2 Nov SENSEX fade in a trader's words: a 526-pt FAST ▼ leg (NIFTY flow), 22 minutes sitting at the low, d2 walked down to it, then a
  44-pt poke; the 75,000 PE front read UNWINDING → STALLED → **BUILDING (13:38 only)** → STALLED [M, cache]. It bounced 345 pts to VWAP.
  Her method (§1b zone + §1d defending OI + order flow) says the OI must be defending, not flickering; the code read one minute.

**Expected effect.** Fewer, cleaner fades; on the record +₹4,730/lot more than frozen C over 25 days, and −₹3,406 on the one forward day.
**Overfitting risk.** Two free choices (3 minutes, 2 of 3), both post-hoc, 2 more variants (89 in the ledger). n 10 → INCONCLUSIVE; a 3-trade
difference decides it. **Forward judging.** As a comparison line in the review report, judged with K5's clock (15 gated fades); it never
replaces the frozen C. **Effort:** done; ~1 s per day.

### 2.4 Kill the 10:00 rotation straddle as R's replacement; keep the fly in shadow; log the straddle as a benchmark only

**What changes.** F-K4 named "the 10:00 straddle on the ROTATION gear with defined wings" as the only allowed replacement for the dead
iron fly (1 W / 9 L, −0.8 R; 2 Nov −0.04 R). DESIGN §7 named the chain-only days 20 Aug – 19 Sep as the cheapest out-of-sample check.
I ran it [M, `python review/straddle_oos.py`, rule declared in the file's docstring before the run: sell ATM CE+PE at bid at the first
snapshot ≥ 10:00, buy back at ask at 15:00 (0 DTE 14:30), one gear proxy |spot 10:00 − spot 09:20| ≥ 100 NIFTY / 320 SENSEX]:

| set | gear | n | W / L | ₹/lot | wo best |
|---|---|---|---|---|---|
| **OUT-OF-SAMPLE, 20 Aug – 18 Sep** | all | 35 | 24 / 11 | **−1,598** | −3,570 |
| OOS | rotation-proxy | 34 | 23 / 11 | −3,553 | −5,525 |
| OOS · NIFTY / SENSEX | all | 17 / 18 | 11-6 / 13-5 | −2,253 / +655 | −4,063 / −1,317 |
| seen, 22 Sep – 30 Oct, **gear = A fired** (the quant's split, my fills) | rotation | 28 | 23 / 5 | +31,839 | +26,644 |
| seen, gear = A fired | trend | 13 | 5 / 8 | −33,414 | −36,368 |
| seen, 0 DTE / DTE > 0 | all | 10 / 33 | 4-6 / 26-7 | −19,830 / +21,487 | |

- My fills reproduce the quant's shape on the seen days (theirs: rotation +19,762 on 24, trend −35,536 on 14; mine use the 10:00 snapshot,
  not 10:01, and four more days), so the gear split is real **there**. But the split needs the leg engine, which needs the futures book,
  which the OOS days do not have; the unconditional premium that should underlie it is **absent** OOS (24 wins of ~₹1,000 against 11 losses
  up to −₹4,882, the classic short-vol shape), and the proxy does not find it either.
- The seen-days money is DTE > 0 (+21,487 on 33); 0-DTE straddles lost −19,830 on 10 (24 Sep, 1 Oct, 8 Oct, 29 Oct SENSEX Thursdays = the
  trend days). "Variance premium on rotation days" may be "no big move on days without a first-hour leg" restated.

**Verdict.** Not a registration candidate on this evidence. The fly stays in shadow under F-K4; the straddle appears in the review report
as a benchmark row per day (0 parameters), judged only when ≥ 60 forward rotation days exist with the live gear. **Effort:** done.

### 2.5 Measured and NOT proposed (downgraded with numbers)

| idea | numbers [M] | why not |
|---|---|---|
| **A's exit leak** (atlas: PALAT gave back 3,779 pts) | the 4 A exits by "PALAT (opposite TREND leg)" had MFE +607 fut pts and realised +77 (23 Oct +245 → +32, 26 Oct +173 → +32, 8 Oct SENSEX +142 → +44, 2 Nov +46 → −32); TIME exits kept 837 of 936 | the tested fix (trail + BE lock) was worse in-sample (+153 vs +332, ALGO §7): it cut 24 Sep SENSEX at 0 before +537. No untested exit is better than a known leak; count the leak forward |
| **Sides CAPPED + wall-ahead against at the A call** | 4 of 4 A rows with both lost (5 Oct, 1 Oct, 19 Oct −₹6,380, 2 Nov); CAPPED alone 3 W / 4 L; wall-against alone 3 W / 4 L | the flips0 lesson exactly: a tell that removes losers on 4 rows. Counted (`reads.sides`, `reads.wall_ahead` on every row), never a gate |
| **WITH ≥ AGAINST at the A call** | 16 of 17 A rows had it (10 won); the one row with W < A (2 Nov, 1/2) lost | cannot separate; n 1 on the other side |
| **Index pick** (both A within 3 min: larger σ_max, more DTE) | 8 Oct → NIFTY (+6,354 vs −92) ✓; 29 Oct → NIFTY (+6,302, drops SENSEX +4,929) | n 2 |
| **"No second A on opposite signals"** (quant's candidate) | its one instance, 21 Oct: SENSEX ▲ 09:35 first (−₹1,271), NIFTY ▼ 09:56 second (**+₹9,048**, v2's best trade +9.0 R) | the rule keeps the loser and drops the winner on its only row |
| **Sold 0-DTE A** | 7 rows: sold +850 (wo best −4,079; 19 Oct −6,380), bought +8,674 (wo best +752) | K7 / F-K10 already watch it; demo_mix buys A anyway |
| **SENSEX A** | 5 + 1 rows: 2 W (both 0-DTE Thursdays +3,621, +4,929), 4 L | n 6 |
| **B's ▲ side** | B▲ 9 rows: sell +1,333 / buy −4,076; B▼ 4 rows: +14,116 / +13,290 | the record is bearish (RESULTS §1.2); wait for ▲ days |
| **First-HOLD add** (atlas §2) | not replayed: needs the HOLD word per minute and a second-unit stop; adds 2 free choices on 16 A rows | after A clears K1/K2, not before |
| **15:20 close**, **sell ATM vs 1-step ITM**, **flips0** | RESULTS §4, §3a | already measured; no change |

---

## 3. Do not change (and why)

- **The three frozen lines, their parameters, their ledger.** Every proposal above is a derived or comparison line in `review/`.
- **A's trigger, stop and clock** (first TREND 09:27–09:59, PALAT-line stop, 15:00): the only direction evidence on the record (sign-flip p 0.016,
  undeflated) and nothing out-of-sample yet; `legs.py` thresholds are in-sample on 19–30 Oct, so forward days are the first test.
- **No trail, no breakeven lock, no PALAT exit:** each was measured worse (ALGO §7). The leak is real (§2.5) and no tested exit fixes it.
- **No atlas tell as a gate** (flips0 died on 3 hold-out winners; CAPPED+wall is the same shape on 4 rows).
- **v2's one-bet-per-market and priced risk:** correct for a book; the ₹/lot column already removes the sizing from comparisons.
- **The fly stays in shadow** (F-K4); the straddle does not replace it (§2.4).
- **Her 15:00 practice** (costs nothing: RESULTS §9) and the 0-DTE 14:00 / 14:30 clocks.
- **Fills at the next snapshot's bid/ask with the spread paid:** conservative for a desk that posts (CLAUDE.md rule 8); 2.0% / 5.3% of gross.
- **The kill rules and their counts** — they are the contract; the review report only adds yardsticks beside them.

---

## 4. What one forward day can and cannot tell

**Can** [M, 2 Nov]: the plumbing works end to end — live at 09:14, every minute to 15:46, evening score at 16:10, K8 identical on 7 of 7
rows, both tasks exit 0, nothing written to `data/`; the live path with a forward day in the ledger (today's 09:14) runs. The day had
**3 market moments** (NIFTY A ▲ 09:39, SENSEX R 10:59, SENSEX C 13:38), not 7 trades. The NIFTY A lost on every line because the trigger was
wrong, not the expression (sell −₹1,254/lot, buy −₹1,566). The whole gain of all three lines is one SENSEX fade that passed on a one-minute
front flicker (§2.3). Today's rho moved from 1.395 to 1.341 on that one A.

**Cannot**: anything about edge. K1/K2 need 20 A rows per index (~45 NIFTY sessions, ~100 SENSEX at the record's firing rate); the
expression question (K6 / F-K2) needs 20 A rows; C's K5 needs 15 gated fades (0.44 a day on both indices together). At sd 1.69 R a true
+0.3 R/bet needs ~127 independent bets (DESIGN §7). One day is one draw; a 3-trade swing changes every cell in §2 — including which of
frozen C / C3 / C3T is "best". Do not tune on it; add lines beside it.

---

## 5. Variant ledger

85 (quant RESULTS §6) + straddle OOS (1, a null) + C3 (1) + C3T (1) + demo_mix (1, derived) = **89**; expected best-of-N noise t = √(2 ln 89) =
3.00. Cuts of the existing 40 pairs by setup / DTE / direction / exit (§2.1–2.2) are descriptions of rows already in the ledger, not new
strategies. Nothing on the record clears 3.00 (per-day t in ₹/lot: demo_sell 2.96, demo_mix 2.77, demo_buy 2.44, v2 2.84 in R).

---

## 6. How to run the review report after each evening shadow (read-only on the record)

```
cd "C:\Users\kaam\Desktop\operator mode\algo-lab"
set PYTHONUTF8=1
python review\straddle_oos.py          # ~16 s; every chain day, OOS apart (rerun when a new day is recorded)
python review\derived_lines.py         # ₹/lot + moments per line, demo_mix, C3/C3T on scored days, K8, the straddle row
python review\paired_expr.py           # the 40-pair expression table and per-day t (research record only)
```
Outputs: `review/out/derived_<day>.md`, `review/out/straddle_oos.jsonl`, `review/out/paired_rows.json`. None of these is scheduled; the
scheduled tasks and the frozen files are untouched. Making `derived_lines.py` part of the 16:10 task is her call (one line in `shadow.py`).
