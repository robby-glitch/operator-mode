# algo-lab — HANDOVER (1 Nov 2026, Sunday night)

Everything a new agent needs to take over the algo work completely: what exists, why it is shaped this way, how to run
and check it, what is proven and what is not, what was overlooked, what is waiting on Mary, and the traps in this
environment. Read this whole file first, then the docs it points to. Conventions used everywhere in this folder:
**[M]** measured (with the command) · **[I]** inferred · *s* spot · *f* futures · agreement is a COUNT, never a % ·
no hit rate shown as a fact · under 15 trades in a cell = INCONCLUSIVE.

---

## 0. State in ten lines

> **17 Nov 2026 (Tue evening), v7 — ONE** (`v7.py`, `test_v7.py`; her "if you take all create 1 algo out of this", then
> "Build v7"). One line drawn from the seven after all 86 forward rows of 2–17 Nov were read, so **those 12 sessions are
> IN-SAMPLE for v7**; its record starts **`V7_FROM = 2026-11-18`**. No new engine: **gear 1** = v4's zone cards (fade /
> range only) behind a minimum stop (≥ 1U at the decision) and one loss per level per day; **gear 2** = v6's pullback only
> on a CONFIRMED trend, card margin ≥ 2, never 0 DTE. NIFTY only, one position across the gears, and a premium stop at 1R
> on both. v4 / v6 are unchanged: their `run_day` takes an optional `gate` that only v7 passes. Wired into `shadow.py`
> (LINES, `v7day`, V7-K1 per gear at 20 rows on R, V7-K3 −6R, `v7_skips`), `live_algo.py` and the Algo tab (line list
> only); Telegram unchanged (tab only, as v5 / v6). The registration is `v7.py`'s docstring.
> **OPEN, hers to decide before it means anything:** the run check on the seen days 9–17 Nov (`python v7.py --seen …`, 3
> trades) showed the 1U minimum stop refusing 5 NIFTY zone cards with stops 3.5–30 pts away, U being 33–49 pts; three of
> those five were v4 wins. 1U is the stack's unit and was written before that run; it was NOT moved after it.
>

> **5 Nov 2026 evening:** a fourth line **v3** (buy A, sell B / C, v2's risk at 2–5 lots, forward from 6 Nov), the strike
> fallback on every line, v2 clamped to 2–5 lots, and time-stamped `events` on live.json / the Algo tab. Read
> `review/ALGO-REVIEW-2026-11-05.md` §8 first; proofs `review/prove_5nov.py`, tests `test_fixes_5nov.py`.
>
> **6 Nov 2026 evening:** a fifth line **v4** (`v4.py`): her §1b zone traded the way Jarvis's new market state + zone
> card judge it (tapemap `mstate.py`, spec `tapemap/docs/superpowers/specs/2026-11-06-jarvis-market-state-design.md`
> §5–§6a). Forward from **`V4_FROM = 2026-11-09`** in `shadow.py` and `live_algo.py`; demo_sell / demo_buy / v2 / v3
> untouched. Read **`review/V4.md`** first (what it reads, how it maps to her rules, the SKIP kinds no / unread / v4,
> the IN-SAMPLE run check: 13 trades, all SELL, −₹3,281/lot, not evidence). Test `test_v4.py`. Explainer for her:
> `review/v4-explainer.html` (12 animated slides + a signal simulator). **Committed `f0188cf`** (§10). The tapemap market-state build is
> committed too (`e0bac87` `6fc50a1` `6048d0f` `df60638`, feature/operator-objects); v4 goes live at her server restart
> before 9 Nov's open, else it logs "could not check" (never zero trades).
>
> **6 Nov 2026, 22:25, BANKNIFTY once** (`review/banknifty_oos.py`; the rule and two predictions are in its docstring,
> written before the run; her "Yes, run it"). The lab's triggers on the 30 recorded BANKNIFTY days, point thresholds
> × 2.4 in that process only (`legs.py`, the thresholds file and `replay.py` untouched). **The lab's A cannot fire there**:
> it needs a TOOT and every BANKNIFTY push answers NAHI, so a price-only "A-price" ran under its own name. Futures points
> [M]: A-price n 11, 5 W / 6 L, +1,013 (without best +219) · B n 8, 1 W / 7 L, −500 · C n 8, 2 W / 6 L, −103. P1 (A-price
> > 0 and W ≥ L) FAILED · P2 (C ≤ 0) HELD · every cell INCONCLUSIVE (n < 15). Not a clean port: 6 partial days, B's writers
> gate unread on 28 of 30 days, monthly options. Seen after the run (a description, not a rule): A-price on days NIFTY's
> own A fired the same way 4 W / 1 L (+1,324 pts), the other six 1 W / 5 L (−311). Rows: `review/out/banknifty_oos.txt`,
> `_rows.jsonl`. **Variant ledger 92 → 94; do not re-run with changed numbers.** The same review logged tapemap NOTEPAD
> **A260** (`legs.py`'s point thresholds are not scaled per index). Uncommitted.
>
> **7 Nov 2026 (Sat), v5 — the VWAP line** (`v5.py`, `test_v5.py`, `review/V5.md`; her "explore all possible way how
> trader use vwap its standard deviation … create a algo … use confluence from the data"). The research map of ~15 VWAP
> uses vs what is built or dead here is `review/V5.md` §1. v5 trades the one play nothing here had: a pullback to the
> trend leg's OWN anchored-VWAP band (AVWAP from the leg's origin, its 1σ band; ARM at z ≥ 1.5, HOME trigger on a 3-min
> bar back out with the trend's delta; legal only when Jarvis's state reads TREND the same way; BUY the trend side, her
> sale logged as `alt`; stop AVWAP − 0.25σ trailing the anchored VWAP; exits line / opposite TREND leg / 15:00), NIFTY
> only (no SENSEX futures volume on the frame). A ten-read card in four families is logged on every row and NEVER gates:
> rows are `HM+` (margin ≥ 2) or `HM`. Registered in `v5.py`'s docstring before any row (P1, P2, V5-K1/K2/K3). Wired
> into `shadow.py` (LINES, `v5day`, kill rules, `v5_skips`) from **`V5_FROM = 2026-11-09`**; NOT in `live_algo.py`,
> Telegram or the Algo tab (hers). Run check (IN-SAMPLE, not evidence, `review/out/v5_insample.txt`): 22 rows, 12 W / 10 L,
> +388 fut pts (without best +140); it entered 3 Nov 10:47 and 5 Nov 11:38, the trend days the lab sat out. Variant
> ledger 94 → 95. Checks: `test_v5`, `test_v4`, `test_shadow` ok. Uncommitted.
>
> **7 Nov 2026 (Sat, 02:10), v6 — SIGMA** (`v6.py`, `test_v6.py`; her "create a best algo out of this and check it through
> build it lets test it for couple of days", "this" = her brainstormed `Downloads/vwap_sigma_algo.py`). The brainstorm's
> three playbooks (FADE at ±2σ on a balance day with a two-close reclaim · PULLBACK to VWAP…1σ on a trend day · GOLDEN
> GOOSE: a coil then a close beyond ±3σ) and its HOLD extension (at the target, hold only if the trapped writers are
> covering: stop to entry, one more σ) rebuilt to the lab's rules: regime = Jarvis's market state, coil = its vol state,
> every distance in σ, flow = the bar's delta, OI = the §1d fronts, fades scored apart as FD▲ / FD▼, v5's card logged,
> a mirror read (ATM CE / PE z) logged. The brainstorm's defects it fixes are listed in the docstring (its pullback could
> never fire; its end-of-day exit never priced; fixed 25 / 15 points; a squeeze artefact; a memoryless regime). NIFTY +
> SENSEX. Wired into `shadow.py` (LINES, `v6day`, V6-K1 per playbook, V6-K3, `v6_skips`) from **`V6_FROM = 2026-11-09`**;
> NOT live / Telegram / the Algo tab. Run check (IN-SAMPLE, not evidence, `review/out/v6_insample.txt`): NIFTY PB 41 rows
> 23 W / 18 L +213 fut (without best +123) · SENSEX PB 36 rows 18 / 18 +560 (+291) · FD 6 rows · GG 0 rows (no coil met a
> 3σ close). Variant ledger 95 → 98. Checks: `test_v6`, `test_v5`, `test_v4`, `test_shadow` ok.
> **03:00, the STRENGTH LADDER** (her "Yes, build it", before v6's first forward day; it replaces the one-shot extension):
> five live reads at every 3-min close in a trade (bands widening · trapped writers covering · the last handshake answer
> · the bar's delta · all-three sync), strength = the count WITH. At the target's touch strength ≥ 4 steps the target one
> σ out, then rides with no target; the stop goes to entry and trails the last pullback − 0.25σ; a ride ends at a close
> with strength ≤ 1. Every row carries strength at entry / max / exit and the steps. Run check re-run with the ladder
> (IN-SAMPLE, not evidence): NIFTY PB 24 W / 17 L +141 fut (without best +50) · SENSEX PB 22 / 14 +1,182 (+518); 20 steps
> taken, 13 rides ended on the trailed stop, 3 on strength.
> **03:30, the MICRO family** (her "can we add that"): `features.micro_rows` adds one per-minute key `per[].micro` to the
> cache — the book's top-5 depth lean (`data/book`), option sweeps on this index's CE / PE from `data/senses` (buy / sell
> swept qty, tail-read per (file, index) so the live loop never re-parses the 190 MB file), the surface fit's skew `b`
> and its 15-min change (`data/surface`), India VIX and its 15-min change (the frame's ctx), BANKNIFTY's 5-min move (the
> frame's peer spot). v5's card is now fourteen reads in five families (`micro`: book · sweeps · skew · vix; `bnf` joins
> cross-index), signs registered in `v5.BOOK_LEAN`'s note; v6 reads the same card. A fresh NIFTY frame builds in ~6 s with
> all of it, the second pass in ~1 s. Caches built before this lack `micro` (the reads say unread); the in-sample txt files
> in `review/out` predate the family and were not re-run. Checks: `test_v5` (sign cases), `test_v6`, `test_v4`,
> `test_shadow` ok. Uncommitted.
>
> **7 Nov 2026 (Sat, 03:30), v6 reviewed by a desk-quant agent** (her "improve the algo find weekness and improve it
> overall"). Disclosed: the 02:38 in-sample txt was read before the rules below were written. Weaknesses, ranked by
> forward cost [M = `measure_v6.py` over `review/out/cache`, seen days]: (1) the ladder jumped the stop to entry at the
> target's touch -- the breakeven leak research-findings §1 measured at -13 pts/trade; 13 of 20 steps ended on that stop,
> 9 of them for less than the target would have paid, and the stepped rows carried the whole PB result (NIFTY +205 of
> +141, SENSEX +1,352 of +1,182); (2) PB's geometry is a scalp: entry at |z| 1.17 / 1.21 (median), target 2σ, stop at
> the pullback's extreme - 0.25σ -> reward/risk 0.86 / 0.80, below 1 on 25 of 41 / 26 of 36 rows; NIFTY PB made +141 fut
> and -20 Rs/lot bought while the logged sale made about +6,800 Rs/lot on the same minutes; (3) FD's two-close reclaim
> had no reference bar (entry distance from the stop unbounded, 6 min late); (4) the bands read is "with" on 91 % of
> closes (NORMAL 2,037 + EXPANDING 744 of 3,053), so 4-of-5 is in effect 3-of-4; (5) GG cannot fire on SENSEX (0 coiled
> closes in 30 days; NIFTY 56 coiled, 6 closes at |z| >= 3, never both); (6) session σ at 09:45 is 0.4x its 13:30 value
> (NIFTY 23.7 vs 54.3 pts, min 7.4); (7) entries >= 14:30 have no time for a 0.8σ target (SENSEX 0 W / 3 L, n 5 total);
> (8) NIFTY + SENSEX the same way is one bet at 2 x 5 lots; (9) the docstring's P2 had FD▲ / FD▼ swapped (▲ = the lower
> band, buy-side, as the code always had it). No causality leak found (mstate folds forward per minute; pushes cut by
> `am`; micro rows by their own stamps; the strength at a touch is the last 3-min close's).
> **Changed in `v6.py`** (registered in its docstring under "REVIEW 7 Nov", every number the stack's own): FD = her
> two-candle zone rule (§1b / §5c: arm on a bar TOUCHING ±2σ, the touch bar is the reference, re-armed on a new extreme;
> trigger on a close beyond the reference bar's far side with the fade's delta and room to VWAP; band walk disarms; the
> 1σ chop disarm dropped; fades from `P.rzf_from` 10:00) · PB disarms on a trigger close at or beyond 2σ (no room) · the
> ladder moves no stop at a step: HOLD v2's lock `P.be_lock_r` (MFE >= 2R -> entry, exit label "LOCK (2R)") on every
> trade, and the trail's reference pullback must be >= `P.trail_min_u` x U deep (the demo's v0 bug) · no new entry at
> or after `P.rzf_to` 14:30 · the P2 labels fixed. `RECLAIM` removed. Variant ledger 98 -> 99. Left alone, with the
> reason in the docstring: the five ladder reads (her signed design; P4 judges them), the goose, the expression (BUY;
> `alt` decides, as K6), the micro book sign (forward decides), the 09:45 open and the one-bet exposure.
> **Same-basis run check, revised code on the 02:38 frames (`review/out/cache_premicro`), IN-SAMPLE, not evidence:**
> NIFTY PB 41 rows 24 W / 17 L +141 fut (without best +50) Rs/lot -20 -> **37 rows 23 / 14 +304 (+214) Rs/lot +5,698**;
> SENSEX PB 36 rows 22 / 14 +1,182 (+518) Rs/lot +18,938 -> **31 rows 21 / 10 +1,378 (+714) Rs/lot +19,088**; FD 6 rows
> -> 14 (NIFTY ▲ 3 ▼ 4, SENSEX ▲ 4 ▼ 3, every cell INCONCLUSIVE); GG 0 -> 0. Exits: TRAIL 13 -> 0, RIDE ended 3 -> 10,
> LOCK 2, STOP 24, TARGET 35. The fresh-frame txt (`review/out/v6_insample.txt`, run 03:22, 60 frames rebuilt with the
> micro family: 6 Nov NIFTY has sweeps on 314 and book on 316 of 377 minutes) gives the identical cells (the card never
> gates); the pre-micro copies are kept in `review/out/cache_premicro/` (delete when done).
> Checks: `test_v6` (FD at 10:23, the 2R lock, the 1U trail, the no-room disarm), `test_v5`, `test_shadow` ok.
> **Unverified:** everything above is seen days; the first forward row is 9 Nov. `shadow.py` line ~305 still says v6's
> own refusal is "15:00" (now 14:30) -- cosmetic, not edited (not a kill rule). Uncommitted, hers to review.
>
> **7 Nov 2026 (Sat, 04:00), her two rules** ("on trending days hold the trades and rides the band safely" · "check trades
> or condition after 10 am … once these bands are formed … skip morning wiggles"), registered in `v6.py`'s docstring
> ("HER TWO RULES") before the numbers were read. **RIDE:** PB has no target; it exits on the trailed stop (last pullback
> − 0.25σ, ≥ 1U deep, moved on a new extreme), HOLD v2's 2R lock, a 3-min close through VWAP ("VWAP lost"), the state
> leaving TREND in its direction at a 3-min close ("state left TREND"), or 15:00. The strength ladder manages FD and GG
> only (a pullback bar's own delta reads against by construction). **10:00:** nothing arms or triggers before 10:00 on
> any playbook, in v6 and v5 (`OPEN_AT`; was 09:45). Variant ledger 99 → 100. Run check re-run (IN-SAMPLE, not evidence,
> `review/out/v6_insample.txt` 04:02): NIFTY PB n 26, 13 W / 13 L, +473 fut (without best +206), +₹13,485/lot (was 37
> rows, +304, +₹5,698) · **SENSEX PB n 26, 13 / 13, −19 fut (without best −817), +₹1,461/lot (was 31 rows, +1,378,
> +₹19,088)** — the ride paid on NIFTY and gave back on SENSEX on these seen days (SENSEX rides on NIFTY's flow, §1q; its
> exits: 14 TIME, 18 STOP, 5 TRAIL, 4 LOCK, 6 state, 2 VWAP lost across both indices). Entries before 10:00: 0.
> Checks: `test_v6` (ride, trail, state-left scenarios), `test_v5`, `test_v4`, `test_shadow` ok. Uncommitted.
>
> **7 Nov 2026 (Sat, 04:15), the Algo tab's data** (her "make sure i m able to see all the result in algo tab … see when
> they get fired … that day's chart"): `shadow.panel()` now also carries `trades` (every row: forward from the ledger,
> seen from `RESEARCH` + `SEEN` = the v5 / v6 in-sample rows files, each with entry/exit time and futures price, stop,
> target, ₹/lot, exit, v6 strength; `shadow.trow`) and `charts` (`"IDX|day"` → her 3-min futures bars with the session
> VWAP and σ, `shadow.chart`, from the lab cache). `panel.json` ≈ 540 KB (273 rows, 56 index-days); her running server
> serves it with no restart (`/api/algo` reads the file as written). `live_algo.snapshot` runs v5 (NIFTY) and v6 from
> their `_FROM` days and writes `live.chart` (today's 3-min bars so far, same shape); its rows carry `dir`, `entry_fc`,
> `exit_fc`, `stop0`, `target`, `fut_pts`. `algo_tg.TG_LINES` keeps Telegram to the five old lines (v5 / v6 are the tab's
> only). `v5.insample` / `v6.insample` also write `review/out/v{5,6}_insample_rows.jsonl`; both were re-run (v5 now 20
> rows under the 10:00 open). Proven: `live_algo.py --day 2026-11-05 --upto 13:30` → all seven lines + a 85-bar chart per
> index; `test_shadow`, `test_v6`, `test_algo_tg` ok. The tab's redesign itself is in `tapemap/ui-v2/src/algo/`.

1. Two algos exist for NIFTY + SENSEX weekly options, both **paper only** (no order path anywhere):
   the **demo** (Fable agent, `algo-lab/`) and **v2** (an Opus agent briefed as a 20-year quant, `algo-lab/quant/`).
2. Three "lines" are tracked forward: **demo_sell** (demo, corrected, no filter), **demo_buy** (same triggers, buy the
   same-side ATM), **v2** (the engine picks buy / sell / spread).
3. On the 25 recorded days (22 Sep → 30 Oct, all already seen): demo_sell +29.2R, **demo_buy +49.3R**, v2 +31.5R
   (each on its own R definition) [M]. Plain buying beat both clever lines. **Nothing is proven** (§4).
4. **Evening shadow** — `shadow.py`, Windows task **"algo-lab shadow"**, weekdays 16:10: scores every new complete
   session after 30 Oct → `shadow/ledger.jsonl`, `shadow/SCOREBOARD.md`, `shadow/panel.json`.
5. **Live** — `live_algo.py`, Windows task **"algo-lab live"**, weekdays 09:14 → 15:45, its own process: today so far,
   every minute → `shadow/live.json`.
6. **TapeMap Algo tab** — `tapemap/ui-v2/src/algo/AlgoTab.tsx` (last tab), reads `GET /api/algo` = `{panel, live}`
   served verbatim by `tapemap/server.py`. **The route exists only after Mary restarts the server.**
7. First forward day: **Monday 2 Nov 2026**. Live from 09:16, evening score at 16:10.
8. Verified tonight: shadow = research rows 6/6 on all three lines (28–30 Oct as fake forward days); live at 11:00 shows
   the 09:54 trades open; live whole-day = evening rows 5/5; both tasks ran with result 0; nothing written to `data/`.
9. TapeMap notepad rows: **A212** (the tab), **A213** (live). Memory note: `algo-lab-shadow-2026-11-01`.
10. The job now is **forward collection**. Proving an edge of +0.3R/bet at this noise needs ~127 independent bets ≈
    160–250 sessions [M, quant/RESULTS.md]. Do not tune on forward days; judge them against the kill rules.

---

## 1. How this came about (her words, verbatim, in order)

| when (1 Nov) | Mary | what was done |
|---|---|---|
| morning | "so you remember we sent a fable agent to shows what we can do with tool and after which we made all the changes can you give him one taskl and ask him to try an create a algo out of it the best he can do . no restriction ask him to go to his limit think 3d evevrything is possible buying selling and evevrything there is to do ." | One Fable agent → the demo (`ALGO.md`, `replay.py`, `RESULTS.md`, `mockup/algo.html`). The house rules "no new backtests / never a hit rate" were LIFTED for this exercise on her word; safety rules kept. |
| 12:55 | (the session process exited while the agent's request was in flight) | Agent resumed with context; nothing lost. Lesson: background agents die with the session (§9). |
| afternoon | "it was stopped for reason plz check" | Diagnosed: session exit, not an error. |
| | "why only selling not buying" | Re-ran buy vs sell on the corrected rules: buying won the morning ride (A), selling won the afternoon leg (B). |
| evening | "send this to opus 5.5 ask him to show his magic tell him this is just a demo algo and tell as we have hired him as a experienced quant and algo designer who have 20 years of experience and ask him to build upon and show us whant actually can be built what we left . flow in this and how it should have been done by real algo designers and quant designers" | One Opus agent → `quant/REVIEW.md` (teardown), `quant/DESIGN.md`, `quant/replay2.py` (v2), `quant/RESULTS.md`, `quant/mockup/algo2.html`. |
| | "Yes, set it up" (to: shadow both algos each evening from Monday) | `shadow.py` + task "algo-lab shadow". |
| | "put it as a tab in tape map as algo panel" | The Algo tab + `/api/algo` (A212). |
| | "Yes, add live" | `live_algo.py` + task "algo-lab live" + the tab's LIVE block (A213). |
| | "after this make commit and make sure make it ready for next agent to take over … its kind of final handover" | This file + the commits (§10). |

---

## 2. Map: what talks to what

```
tapemap/data/  (her recorders write it; READ ONLY for everything here)
   book/book_<IDX>_<day>.jsonl[.gz]     1-second futures book with depth
   chain/chain_<IDX>_<day>.jsonl[.gz]   option chain snapshots (~10 s), bid/ask/ltp/oi/iv/delta per strike
        │
        ├── jarvis.build(day, idx, upto, fill)   (tapemap/jarvis.py, imported read-only; writes nothing)
        │        │
        │   algo-lab/features.py ── extract(idx, day, fill=True, upto=None, save=True)
        │        │       save=True  → algo-lab/cache/feat_<IDX>_<day>.json   (evening / research; skip-if-cached)
        │        │       save=False → in memory only                          (live; NEVER cached)
        │   algo-lab/quant/chainx.py ── extract() → quant/cache/chainx_<IDX>_<day>.json (skip-if-cached)
        │                               read(path, upto) → in memory (live)
        │
        ├── algo-lab/replay.py    run_day(o, P)          the demo's machine (setups A/B/C)
        ├── algo-lab/quant/replay2.py run_pair(day, objs, rho) / run_all()   v2 (expression engine, priced risk, portfolio)
        │
        ├── algo-lab/shadow.py      (task "algo-lab shadow", weekdays 16:10; catches up missed days)
        │        → shadow/ledger.jsonl (one line per forward day: all three lines' full trade rows)
        │        → shadow/SCOREBOARD.md, shadow/panel.json (totals, kill rules, latest session, research record)
        │
        └── algo-lab/live_algo.py   (task "algo-lab live", weekdays 09:14→15:45, every minute at :25 s)
                 → shadow/live.json (today so far: open / closed / last refusals per line)

tapemap/server.py  GET /api/algo → {"panel": panel.json, "live": live.json}   (bytes as written; computes nothing)
tapemap/ui-v2/src/algo/AlgoTab.tsx  polls /api/algo every 20 s → LIVE block + EVENING SHADOW blocks
```

---

## 3. The three lines (exact definitions)

| line | engine | params | notes |
|---|---|---|---|
| **demo_sell** | `replay.run_day(o, dict(replay.P, filters="none"))` | frozen demo rules, `flips0` filter removed (killed post-hoc), SENSEX B cap unit fixed (`sensex_ratio` 3.2) | Fable's own named forward hypothesis. Sells one step ITM on the other side. |
| **demo_buy** | same, `expr="buy"` | identical triggers and stops, buys the same-side ATM | The demo's K6 comparator; it beat both other lines on the record. |
| **v2** | `replay2.run_pair(day, objs, rho)` | frozen at 2026-11-01 19:23:34 IST (`replay2.py` sha256 prefix `7d150fbd2d5deae2`); `rho` learned from every earlier day | One walk-forward fold per forward day: `shadow.v2()` / `live_algo.rho_for()` set `replay2.FOLDS` = the 5 research folds + one single-day fold per forward day. |

**Setups** (demo, kept by v2): **A** first-hour TREND ride (a `legs.py` TREND leg 09:27–09:59; hold to 15:00; stop at the
PALAT line = half the leg ≥ 1U on the futures); **B** afternoon fresh leg (11:00–14:30, young FAST leg, writers not
PAUSED, Sides not SQUEEZE); **C** rotation-day zone fade gated by the §1d defending front BUILDING. v2 adds **R** (rotation
iron fly, sold only when IV ≥ RV) — it failed as registered (1 win in 10, −0.8R) and stays in shadow only.
**Common:** no new trade after 15:00 (her practice), none on 0 DTE after 14:00, fills at the recorded bid/ask of the
next minute's first chain snapshot, zero brokerage, spread paid. SENSEX trades on NIFTY's flow + SENSEX's own OI (§1q).
**v2 extras:** expression from three counted facts (F1 past move ÷ implied for the setup, learned only from earlier days;
F2 RV vs IV; F3 time / DTE), 0-DTE after 11:00 defined-risk only; lots = ₹20,000 ÷ the loss at the stop priced from the
chain, capped at 10% of the strike's 5-min volume; one bet per market (NIFTY + SENSEX same way = one bet); −2 bets/day stop.

Sizing caveat: v2 sizes 5–34 lots (median ~11) to risk ₹20k [M, v2_core_trades]; her test size is 2–5 lots. The ₹
figures assume that sizing. The demo caps 2–5 lots, so 39 of 40 demo trades sat at 5 lots (its R target is fictional,
quant/REVIEW §2).

---

## 4. What the research found (all 25 days were seen — context, not proof)

| line (each on its own R) | n | W / L | R | ₹ per lot | source |
|---|---|---|---|---|---|
| demo_sell | 40 | 23 / 17 | +29.2 | +47,937 | `out/trades_q_sell_itm_{in_in,hold_hold}.jsonl` |
| demo_buy | 40 | 22 / 18 | **+49.3** | **+54,043** | `out/trades_q_buy_{in_in,hold_hold}.jsonl` |
| v2 | 45 | 22 / 23 | +31.5 | +47,612 | `quant/out/v2_core_trades.jsonl` |

- **Demo frozen-as-stamped** (13:31:44 IST, `ALGO.md` sha prefix `8c133ceb71205ff4`): in-sample +560.5 premium pts
  (n 21) → hold-out **−103.6** (n 16). Two named causes, both found AFTER the hold-out: `flips0` blocked 3 hold-out
  winners (killed); a SENSEX unit bug (×10 not ×3.2) let 536/672-pt legs through (fixed). Corrected, no filter:
  in +493 / hold +599 — a forward hypothesis only.
- **quant teardown, top 5** (`quant/REVIEW.md`): (1) nothing tests the edge — 70→85 variants run, deflated bar t ≥ 2.98,
  best is 2.84; `legs.py` TREND thresholds were set on 19–30 Oct = the hold-out; (2) demo sizing fictional and risk
  mis-priced (understates stop loss by median 1.29×, up to 4.68×); (3) one fixed expression though realised ÷ implied
  move decides buy vs sell (>1.3×: buy won 10/15; <0.7×: sell won 13/15); (4) premium points pooled across indices
  (SENSEX premiums 1.58× NIFTY's); (5) NIFTY and SENSEX are one bet (5-min corr 0.97) inside a down-drifting record —
  "sell a call every morning" made +₹62,983/lot, more than the demo.
- **The finding the quant's summary under-stated:** always-buy (+47.4R on priced risk, REVIEW §3) beat v2 (+31.5R). The
  agent called it "an upper bound, since nobody knew in advance which days would move" — wrong: it is a fixed rule
  needing no foresight. v2's expression engine has NOT shown it adds value; its only edge here is steadier days
  (t/day 2.84 vs 2.45). Treat "does the engine beat plain buying?" as the first forward question.
- One trade carries v2: NIFTY 21 Oct +9.0R ≈ a third of its total; that day SENSEX's A fired ▲ while NIFTY's fired ▼
  and v2 traded both (a "no second A on opposite signals" rule is a registered candidate, not applied).
- Direction skill (random-sign permutation, quant): A p = 0.016, B p = 0.15, C p = 0.44.
- Registered candidates NOT applied (judge forward only): selling the 10:00 straddle on rotation-gear days (+₹19,762/lot
  over 24 days, seen after looking); no second A on opposite NIFTY/SENSEX signals; the first-HOLD add (atlas §2).

---

## 5. Forward machinery — how to run, check, stop

| what | command (from `algo-lab/`) | notes |
|---|---|---|
| evening score, catch-up | `C:\Python313\python shadow.py` | scores every complete unscored day after 30 Oct; a day is complete if earlier than today, or after 15:50 today |
| re-score one day | `python shadow.py --day 2026-11-02` | replaces its ledger line |
| shadow self-test (fake forward days) | `python shadow.py --after 2026-10-27 --dir shadow_test` | must match the research rows 6/6 per line; delete `shadow_test/` and `out/trades_shadow_*` after |
| live, one past moment | `python live_algo.py --day 2026-10-29 --upto 11:00 --out <scratch>.json` | 29 Oct 11:00 → demo_sell NIFTY −PE22800 open 173.00 → 135.00 (+38.0) |
| demo, one day | `python replay.py --day 2026-10-29 --idx NIFTY --filters none` | 29 Oct NIFTY A: PE 22800 sold 173.0 → 76.05, +97.0, R 2.33 |
| v2, one day | `python quant/replay2.py --day 2026-10-21` | NIFTY A long put +9.03R, SENSEX A long call −1.10R |
| unit check | `python test_shadow.py` | K3 streak + never-pool-points |
| scheduled tasks | `Get-ScheduledTask 'algo-lab*'` · `Start-ScheduledTask 'algo-lab live'` | logs: `shadow/run.log`, `shadow/live.log` |
| remove the tasks | `Unregister-ScheduledTask -TaskName 'algo-lab shadow'` / `'algo-lab live'` (PowerShell) | the tab then shows the last files |

**Kill rules** are evaluated in `shadow.kill_rules()` and shown on the tab and SCOREBOARD: demo K1/K2 (A per index: <10
of 20 premium-positive or sum w/o best ≤ 0), K3 (3 A STOPs in a row ≤ −0.8R → pause 5 sessions; stays flagged once hit),
K4 (B per index), K5 (C R sum ≤ 0 at 15), K6 (buy beats sell by ≥ 100 pts at 20 A rows → to her), K7 (sold 0-DTE ≤ −3R);
v2 F-K1 (A at 40: R ≤ 0 or < 18 wins), F-K3 (B, C at 30), F-K5 (3 of last 20 lose > 1.5× planned), F-K6 (−6R from
peak), F-K10 (sold 0-DTE ≤ −2R). **Not automated:** K8/F-K8 (live reads vs evening replay — compare `live.json`'s final
read with the ledger), K10/F-K9 (> 30 blind minutes 09:27–10:00), F-K2 (v2's unpicked expression is not logged per row).

---

## 6. Design decisions (and why) — do not undo without reading this

1. **Separate processes, never inside her server.** Her server holds the GIL for 4–10 s Jarvis builds and once
   wedged; a live algo inside it would slow her desk. `server.py` only serves bytes.
2. **Live never writes a cache.** `features.extract` and `chainx.extract` skip a day whose cache exists; a partial
   live day cached at 11:00 would silently become the evening's input. Live uses `save=False` / `chainx.read`.
3. **Live = fill=False, evening = fill=True.** Live sees what live Jarvis saw; the evening fills book holes from the
   saved tape. On 29 Oct both gave identical trades; a difference on a forward day is the K8 signal, not a bug.
4. **JSON round-trip in live.** The replays index strikes by string keys (the cache files' shape); live does
   `json.loads(json.dumps(...))` so memory matches disk exactly. Removing it breaks every quote lookup silently.
5. **Import order in live_algo.py:** algo-lab modules before `features` (which inserts `tapemap/` at the front of
   `sys.path` and `chdir`s there). No name clashes exist today (checked); keep it that way.
6. **One walk-forward fold per forward day for v2**, so its F1 learns from every earlier day — the same rule as its
   research folds, no peeking.
7. **Premium points are never summed across indices** (SENSEX ≈ 1.58× NIFTY); compare R within a line only — the
   demo's R and v2's priced R are different definitions.
8. **Counts, not rates** on every screen (TapeMap CLAUDE.md rule 4): W / L as counts with n, KAM DATA under 15.
9. **Absence has a reason** (rule 6): "no trade" vs "could not check — not recorded" vs a stale file are different words.
10. **Catch-up instead of exact timing:** both tasks use StartWhenAvailable; shadow scores every unscored complete day,
    live replays the day so far from 09:15 each minute — a late start (anytime-start rule) loses nothing.

---

## 7. Known issues, ceilings and overlooks (precise)

1. **The Algo tab needs a server restart** to get `/api/algo` (until then it says so). Mary restarts: `.\stop.bat;
   .\start-v2.bat` outside market hours. Agents never start/stop her servers (8765 / 5173 / 8787).
2. **legs.py TREND thresholds were tuned on 19–30 Oct**, the demo's hold-out — no recorded day is out-of-sample for A.
3. **v2 `HOLIDAYS`** (`quant/replay2.py`) lists only 2 Oct and 20 Oct; trading-days-to-expiry (theta, T) is off by a day
   near later exchange holidays. Add them as they come.
4. **`replay.ROLL_DAYS`** is hard-coded {29 Sep, 27 Oct}; the November roll (monthly expiry, last Tuesday) is not
   flagged. The flag is cosmetic in both replays, but the flow on a dying contract is a known blind spot (atlas, A60).
5. **v2's rho is learned once at live start** (09:14); it does not change intraday (correct) but a task started before
   the previous evening's catch-up uses fewer days.
6. **The live loop re-reads the whole raw chain file each minute** (≈10 MB at the close, ~0.3 s). Fine now; tail-read
   if the chain grows. `ponytail:` ceiling.
7. **Memory:** live ≈ 470–490 MB working set [M]; the laptop has 7.3 GB with her server, Vite, Chrome, GoCharting.
   If the machine struggles, disable "algo-lab live" first.
8. **v2 lots** go up to 34 (to risk ₹20k at priced risk) — above her 2–5 lot test size; capacity (10% of 5-min strike
   volume) is the only cap. No bid/ask SIZE is recorded, so impact above ~100 lots is unknown.
9. **Stops on the underlying only** (her rule: never a strike or candle stop) — a sold 0-DTE option can lose 3R in
   ~30 min (SENSEX 22 Oct −175 pts in 28 min). K7 / F-K10 watch it.
10. **The research record files are named `trades_q_*`** (ad-hoc names from the buy-vs-sell rerun); `shadow.RESEARCH`
    points at them. Rename both together or not at all.
11. **`probe_frame.py`, `probe2.py`** are the Fable agent's exploratory probes (read-only); `.marker` files are the
    agents' data-write checks. Harmless.
12. **India VIX** is not an input yet (no rows existed during research; `vix_log.py` is new, NOTEPAD A211).
13. **BANKNIFTY** is recorded but not traded by any line.
14. **The ledger is the forward record.** It can be rebuilt from `data/` by re-running `shadow.py --day` while the raw
    files exist; `daylog.py` gzips week-old days (fine, both readers open `.gz`). Commit `shadow/ledger.jsonl`
    periodically.
15. **No intraday alert.** The tab updates every 20 s, but nothing pings Telegram on a live entry; deliberately not
    built (her Telegram token lives in `tapemap/telegr/`, never to be read by agents).

---

## 8. Waiting on Mary (decisions, not tasks)

- Restart TapeMap so the Algo tab's route loads (before Monday's open, or after the close).
- Commit the other sessions' uncommitted TapeMap work (§10) — not this session's to commit.
- After ~20 forward A rows: K6 — if buying keeps beating selling by ≥ 100 pts, the expression goes to her signature.
- Whether to keep v2's R (fly) in shadow, and whether to register the 10:00 rotation straddle as its replacement
  (judged on 60 rotation days).
- Whether any line ever graduates from paper — not before the kill-rule counts are reached (20 / 30 / 40 bets).
- **v4 (6 Nov):** the algo-lab v4 work (`f0188cf`) and the tapemap market-state build (`df60638`) are committed; restart the server
  before Monday 9 Nov's open. Whether v4 should take §6a's ADD (second lot) — not taken now. Whether v4 gets a kill rule — none is
  set; if she wants one it must be written before the forward record is looked at.

---

## 9. Environment traps (this machine, this harness)

- **Background agents die with the session.** At 12:55 the app's process exited and killed the Fable agent mid-request;
  it was resumed with `SendMessage` and its transcript intact. Build long work restart-safe (per-day caches, docs
  written as you go).
- **The ECC "Fact-Forcing Gate" hook** blocks the first Bash, the first edit of each file, file creation and any `rm`
  until you state: the request, importers/callers, affected API, data schema, a rollback, and Mary's verbatim words —
  in the message right before the call. A blocked Edit in a parallel batch leaves the others applied: re-check the file
  (twice tonight it left a half-applied refactor that would have crashed until re-applied).
- **Windows:** `pythonw.exe` for scheduled runs (no console window; both scripts redirect stdout to their log when
  `sys.stdout is None`); subprocesses use `python.exe` + `CREATE_NO_WINDOW` + `PYTHONUTF8=1` (▲▼ in output).
  `os.replace` can fail while another process reads the file — `live_algo.write` retries.
- **Bash vs PowerShell:** Bash is Git Bash (POSIX); scheduled tasks and memory checks use PowerShell.
- **CRLF warnings** on `git diff` in tapemap are normal (`core.autocrlf true`).
- **Her rules for any screen:** light mode only; a terminal grid, cells of ≤ 6 words; every symbol carries a short
  Hinglish chip; levels tagged s / f; no redrawn price chart; no %; "I read, I don't place."
- **TapeMap house rules** (`tapemap/CLAUDE.md`): surgical changes; every app change gets a NOTEPAD row in the same turn;
  commit only on her word; never touch `.upstox_token`, `telegr/*`, `keys/*`; `data/` read-only for analysis.

---

## 10. Git state after this handover

- **TapeMap repo** (`tapemap/`, branch `feature/operator-objects`, local, not pushed): commit **`eb9dd21`**, this session's
  work only (staged hunk by hunk from shared files) — `ui-v2/src/algo/AlgoTab.tsx` (new), `ui-v2/src/App.tsx`, the `/api/algo` hunk of `server.py`, and NOTEPAD
  rows A212 + A213. **Left uncommitted on purpose (other sessions' work, awaiting her word):** the India VIX set
  (`vix_log.py`, `test_vix_log.py`, `jarvis.py`, `jarvis_thresholds.json`, `conftest.py`, `test_jarvis.py`, the VIX
  hunks of `server.py`, NOTEPAD A211) and the prior-day LVN/HVN chart marks (`prints.py`, `ui-v2/src/trade/{tape.ts,
  TradeTab.tsx,LevelsOverlay.ts}`). `git diff` shows them.
- **Outer repo** (`operator mode/`, branch `master`, had no commits): root commit **`c92cde3`** = `algo-lab/` (code,
  docs, mockups, trade rows, logs of the research runs; 143 files, 2.7 MB). This repo stores no git identity: commits
  use tapemap's (`git -c user.name="$(git -C tapemap config user.name)" -c user.email="$(git -C tapemap config
  user.email)" commit …`); its config was not changed. Ignored by `algo-lab/.gitignore`: `cache/`, `quant/cache/` (79 MB, rebuildable with
  `features.py --all` / `quant/chainx.py`), `__pycache__/`, runtime files (`shadow/live.json`, `shadow/panel.json`,
  `shadow/SCOREBOARD.md`, `shadow/*.log`, `*.tmp`), `shadow_test/`. `shadow/ledger.jsonl` IS tracked (the forward record).
- `oi-lab/`, `paperdesk/`, `research/`, `stitch/` etc. in the outer folder stay untracked (not this session's).
- **6 Nov, v4 — committed on her word as `f0188cf`** (local, not pushed; review notes of 5 Nov as `ea1a917`; `shadow/ledger.jsonl` now really tracked, `shadow/tg_*.json` ignored): new `v4.py`, `test_v4.py`, `review/V4.md`, `review/v4-explainer.html`;
  modified `features.py` (3 cache keys: `mstate`, `zone_cards`, `mstate_note`), `shadow.py` (LINES + v4, `v4day`,
  `v4_skips` in the ledger, the SCOREBOARD skip line), `live_algo.py` (v4 from `V4_FROM`), `algo_tg.py` (ZW / ZF / ZR
  names; the card line as the reason), and this `HANDOVER.md`. 

---

## 11. File inventory (`algo-lab/`)

| file | what |
|---|---|
| `HANDOVER.md` | this file |
| `ALGO.md` / `RESULTS.md` | the demo in full (split, inputs, regime machine, fills, failure modes, traps, frozen rules, §10 post-freeze) and its results + kill rules K1–K10 |
| `features.py` | per-minute causal features from `jarvis.build` + raw chain quotes; `extract(idx, day, fill, upto, save)` |
| `replay.py` | the demo machine; `P` = its frozen params; `--filters none`, `--expr buy`, `--set in\|hold` |
| `tune.py`, `causal_check.py` | the demo's in-sample grids and its full-vs-truncated causal check |
| `shadow.py` | evening shadow, ledger, scoreboard, panel.json, kill rules, research record |
| `live_algo.py` | live loop / one past moment |
| `test_shadow.py` | the one runnable check for the shadow's logic |
| `v4.py` | v4 (6 Nov): her zone as Jarvis's zone card judges it; `run_day(o)`, `skip_kind`, `expression`, `over_before`; `--insample FIRST LAST` (after 15:40 only) |
| `test_v4.py` | v4's check: no vs unread SKIPs (the 5 Nov case), the expression, known-only cards, late rows, fills |
| `review/V4.md` / `review/v4-explainer.html` | v4's design note + in-sample run check / her animated explainer and signal simulator |
| `v5.py` / `test_v5.py` / `review/V5.md` | v5 (7 Nov): the anchored-VWAP pullback line, NIFTY only; its registration is the docstring; `--insample FIRST LAST` (after 15:40 only). The research map of VWAP uses vs this stack is V5.md §1 |
| `review/banknifty_oos.py` / `review/out/banknifty_oos.txt` | 6 Nov: the lab's triggers on the 30 recorded BANKNIFTY days, once (A cannot fire there; A-price, B, C all INCONCLUSIVE) |
| `v7.py` / `test_v7.py` | v7 ONE (17 Nov): v4's fade and v6's pullback behind gates, NIFTY only; its registration is the docstring; `--seen FIRST LAST` is a run check on the lab's cache (after 15:40 only) |
| `v6.py` / `test_v6.py` / `review/out/v6_insample.txt` | v6 SIGMA (7 Nov): her VWAP-sigma brainstorm rebuilt to the lab's rules (FD / PB / GG playbooks, the HOLD extension, the mirror read); its registration is the docstring; `--insample FIRST LAST` (after 15:40 only) |
| `review/VWAP-SD-RESEARCH.md` | 7 Nov: how traders use intraday VWAP and its σ bands — the seven uses, regime and time rules, what is measured vs claimed, where our record agrees |
| `mockup/algo.html` | the demo's light-mode panel mockup (29 Oct NIFTY A) |
| `out/` | every research trade row (`trades_*.jsonl/csv`), refusals (`*_skipped.jsonl`), run logs |
| `quant/REVIEW.md` / `DESIGN.md` / `RESULTS.md` | the teardown, how a desk would build it + v2 frozen rules, v2 vs demo with kill rules F-K1–F-K10 |
| `quant/replay2.py` | v2; `--all`, `--day`, `--ablate F1,F2,F3,R,DEDUP,CAP` |
| `quant/teardown.py` | every number in REVIEW.md |
| `quant/chainx.py` | per-minute spot + strike volume from the raw chain; `extract()` (cached) / `read()` (memory) |
| `quant/causal_check2.py`, `quant/causal_v2.py` | the quant's causal checks (14/14 and 18/18 identical) |
| `quant/mockup/algo2.html` | v2's light-mode card mockup (NIFTY 21 Oct 09:56) |
| `quant/out/` | v2 core + ablation trade rows, teardown.json/txt, logs |
| `shadow/` | ledger.jsonl (tracked), SCOREBOARD.md, panel.json, live.json, run.log, live.log |
