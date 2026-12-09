# Jarvis, reviewed as the trader who has to sit in front of it (Fable, Sun 15 Nov 2026)

Her ask: "look at the jarvis whats missing whats it has already … what need to add or remove … as trader who is building
this jarvis to help him in his trading … it has to screen worthy. a professional tool. ask for a mock up."

**[M]** = measured (file named) · **[I]** = my reading. Counts and points only. Read-only: no server touched, nothing
outside this folder changed, nothing committed. The mockup is `jarvis-mockup.html` in this folder.

---

## 0. The verdict in eight lines

1. **The setup is now small and fixed. The screen is still large and undecided.** Two years of tests left one entry
   (DEEP at the trigger close), one stop (the extreme), four exits (stop · valid opposite DEEP · trail · 15:00), one size
   choice (A / B). Jarvis shows about 31 reads; almost none of them is one of those nine facts.
2. **The right brain already exists and already leads the card: `execute.py`.** It speaks six states (WAIT · ARMED ·
   TRIGGER · IN TRADE · OUT · DAY END), prints the ticket with her stop at the extreme, and holds one word through a
   trade. On 9 Nov its word did not change once in 253 minutes [M, `data_9nov.json`].
3. **But its checks are not the tested ones.** It has no DEEP test and no grade. It still skips on GAP (dead, A347)
   and FLOW (28 days, forward log only). Its hold has no 2R rule and no trail (those live only in the test patch).
4. **Three other voices talk over it, and they flicker.** During that one 9 Nov trade the Jarvis ACTION word changed 17
   times, the MARKET word 23 times, and the old BOOK / TRAIL line said AGAINST YOU at −26 and BOOK / TRAIL TIGHT at +37.
   The trade ran to +192 and closed +132 [M, saved frame].
5. **The in-trade voice (`voice.py`) shows rules the tests killed:** a breakeven lock at 2R and a trailing line. Stop to
   entry made +4,914 against +6,530 [M, `fable/out/final.txt`]. It also needs a marked trade; a plan trade gets nothing.
6. **The page draws the wrong bands.** `jarvis2.html` `band()` uses Jarvis's 1-min σ. Her zone, her DEEP line and her
   1σ read are on 3-min bands.
7. **The example in the brief does not fit the plan.** The 12 Nov 10:06 SELL reached 1.71σ: SHALLOW, so paper under DEEP
   [M, `fable/out/recorded.txt` line 295]. So were 11 Nov 09:48 (+220) and 13 Nov 10:54 (+107). The mockup uses a real
   DEEP trade instead: 9 Nov 10:45 BUY. The shallow winners are why the paper ticket must stay on screen (§4, TRIGGER).
8. **Score: Jarvis today 5 / 10 for this setup. The mockup, if built as drawn, 7.5 / 10.** (§6.)

---

## 1. (a) What Jarvis shows today, region by region, and what it is worth to this setup

Source: `docs/kahani/review/mockup/jarvis2.html` (read, not opened: her server was not touched), the saved frames,
`jarvis3-*.png`, PLAN-2026-11-13 §1.

| Region | What it shows | Worth to the DEEP setup | Why |
|---|---|---|---|
| Top bar | clock, day picker, index, fut / spot / basis, BANKNIFTY, SENSEX, day range | **Keep** | Basics. Spot and fut both shown: her rule |
| Strip: FIGHT | wall story chapter | Low | Writers are an effect, 1–2 bars late on 17 of 17 days [M, PLAN §9b] |
| Strip: FUEL | "bar 500 lots / 5 min" | **None** | The 500-lot cut has no origin; a raw lot number is what she banned (12 Nov) |
| Strip: SPEED | 3-min delta vs median, ×2 = FAST | Low | No origin for ×2; a per-bar read (strength v1 failed for the same reason) |
| Strip: ALL 3 | index sync | Low | In sync is the normal state, not a second vote [M, PLAN §9]; dead as a skip (A333) |
| Strip: ZONE · your rules | last trigger: old read · card · gate, or SPLIT | **Replace** | Card and gate skipped the best trade on 12 Nov; both are dead as skips (A360, FINAL-CHECK §5) |
| Strip: ROOM | room to the next wall | Low | Every target tested lost (FINAL-CHECK §3); the wall is not the target |
| Strip: HEALTH / NO TRADE | data holes; quiet market | **Keep** health; NO TRADE folds into WAIT | She must know when Jarvis is blind |
| Chart | 1-min candles, Jarvis's own bands, marks, pivots, zone marks | **Keep, redraw** | She likes it. But the bands must be HER 3-min bands and the marks must be the setup's |
| Jarvis bubble on the chart | the newest line | **Keep, quieter** | "it look it reading live". Feed it state changes only |
| OI ladder | CE / PE by strike, WHO chips | **Keep as context** | She likes it; OI is her method. Never a vote on the ticket |
| Delta pane | Dext delta per minute | **Keep, small** | Flow is the cause in the same bar; no lead [M] |
| Day map + stage row | timeline of marks; WALL → TESTED → … | Timeline **keep**; stage row **cut** | The stage row narrates walls, not her setup |
| Right panel: YOUR PLAN | `execute.py` line + ticket + TOOK / SKIPPED | **The product. Promote** | The only region that speaks her plan |
| Right panel: THE CALL, ACTION, chips | market word, PALAT? / WATCH / HOLD | **Demote to context** | 17 and 23 changes in one trade [M] |
| Right panel: LAST TRIGGER, manage | BOOK / TRAIL TIGHT, AGAINST YOU | **Keep beside** (her word, 12 Nov) | Shown as "other voice", never as the word on her trade |
| Event log, click to jump | timestamped lines | **Keep** | She likes it. Filter to setup events by default |

**What it is missing for this setup** (none of these is on the page today):

| Missing | Evidence it matters |
|---|---|
| DEEP: depth of the extreme, 2.33σ line on the chart | +6,530 vs +2,829 [M, `fable/out/final.txt`] |
| Grade A / B and the size | A +2,198 / +1,615 / +1,139 · B +1,384 / +500 / −306 [M, `grade_audit.txt`] |
| Her 3-min bands on the chart | the whole setup is measured on them |
| The four exits, always visible, with "hit / not hit" | the only exits that pay (FINAL-CHECK §2, §3, §6) |
| Stop used (worst dip against the stop) | winners' median dip about −10 [M, `out_losers_path.txt`] |
| Trail: both conditions (best ≥ 150 AND day range ≥ ADR) | 9 Nov: best +192, range 243 of 330 → not armed [M / I] |
| The 2R hold on an opposite signal | A345; 9 Nov 11:42 SELL held, trade closed +132 |
| Stops today, stand-down at 3 | 0 of 29 trades after 3 stops became big [M] |
| +15 / +30 path reads | FINAL-CHECK §2 (text only) |
| Paper add line | T4a, paper only |
| Her option's premium at entry, +30, exit | FINAL-CHECK Monday item 7; unmeasured, the first thing to log |
| A paper ticket for shallow signals | kill condition: 60 shallow signals on paper |

---

## 2. (b) KEEP / REMOVE / ADD

Evidence class: **2Y** = tested on 499 sessions · **FWD** = under ~60 sessions, forward log only · **DEAD** = tested and
failed · **HER** = her stated word.

### KEEP

| Item | Class | Note |
|---|---|---|
| `execute.py` six-state line and ticket as THE word | 2Y (structure) | 0 word changes in a 253-min trade [M] |
| Stop at the extreme, never moved | 2Y | beats every other stop in every period (A375) |
| TREND (VWAP untouched 120+ min) and LEG PAID | 2Y | dropping them: same points, drawdown 1,034 → 1,323 (A371) |
| Chart with marks, OI ladder, delta pane, event log, click to jump | HER | 12 Nov mark-up |
| BOOK / TRAIL TIGHT line | HER | kept beside, labelled "other voice" |
| HEALTH / CAN'T SEE | house rule 6 | absence gets a reason |
| TOOK / SKIPPED buttons | — | the forward log needs her call |
| Spot + fut on every level | HER | |

### REMOVE from the face (stays in the log or one click away)

| Item | Class | Evidence |
|---|---|---|
| GAP as a skip check on the ticket | DEAD | skipped the days that pay (A347) |
| FLOW as a skip check on the ticket | FWD | 28–37 Dext days; show as a logged line, not ✗ |
| Zone card TAKE / SKIP, §1d gate, SPLIT, old band read as the zone verdict | DEAD | 12 Nov; wall sign points the wrong way (PLAN §9b); OI Flow at the trigger fails (A360) |
| FUEL 500 lots, SPEED ×2, sync 10 / 25 / 35 cuts | no origin | her 12 Nov "numbers in the box don't make sense" |
| ROOM as a target | DEAD | every target negative (FINAL-CHECK §3) |
| WALL STORY stage row | context | not her setup's story |
| Strength % meter (v1, v2) | DEAD | failed their shadow tests (A286–A289) |
| ACTION word (PALAT? / WATCH / HOLD) and MARKET word as headlines | — | 17 and 23 changes in one trade [M]; move to "other voices" |
| Footprint marks at the band as a count | DEAD as a filter | on winners and losers alike (FINAL-CHECK §1) |
| In-trade BE lock / TIGHTEN shown as an instruction | DEAD | stop to entry +4,914 vs +6,530 |

Nothing here is deleted from the server. It leaves the headline. Her word decides each one (PLAN §7).

### ADD

| Item | Class | On screen as |
|---|---|---|
| DEEP depth gauge at ARMED; 2.33σ line on the chart | 2Y | gauge + dashed line + "DEEP ✓ 2.88σ" |
| Grade A / B, size 5 / 3 | 2Y candidate, size unsigned | ticket cell, "unsigned" printed |
| Exit rail: 4 pills, always in view in a trade | 2Y | STOP n pts away · OPPOSITE DEEP · TRAIL · 15:00 in h m |
| "EXITS HIT 0 of 4" under the word | lesson of 12 Nov | count what is broken |
| Stop-used bar (worst dip of risk) | 2Y description | bar + "winners' median dip −10" |
| Path reads at +15 / +30 | 2Y description | table, state pill + that state's record |
| Trail with both conditions | 2Y | "best +192 ✓ · range 243 of 330 ✗" |
| 2R hold on an opposite signal | 2Y | banner: "OPPOSITE SELL · you are +2.6R → HELD" |
| Stops today 0 of 3 | 2Y discipline | day strip |
| Paper add (+1R, inside 1σ, A) | 2Y candidate, paper | one row, never a prompt |
| Shallow signal = PAPER ticket, greyed | kill condition | same ticket, grey, "PAPER · 1.71σ" |
| Premium at entry / +30 / exit for her marked option | FWD | cell + log row; "not marked" when absent |
| Dext flow at the extreme bar, THIN top rows | FWD | "shown, not counted · 28 days" |
| "What each voice did" on the DONE sheet | — | changes per voice, daily |

---

## 3. (c) The in-trade script: what I agree with, what I change

**Agree:** the exit voice is separate and has four exits only. The confirmations follow price, so they are text.
The stop is the only place she is wrong.

**Change, row by row:**

| Opus's row | Problem | What I do |
|---|---|---|
| "By 15 min: 20+ pts her way" | It is the BEST so far, not where price is. 131 of 476 stopped trades had it too [M]. On 9 Nov the trade had best +36 at +15 while standing at −8, and −18 at +23 [M]. A green tick beside a red P&L is a lie she will feel | Label it "best so far". Show it next to NOW and the stop-used bar |
| "Not up 5 by 15: 148 losers vs 19 winners. Expect the stop" | 203 of the 476 stopped trades were already closed by +15 [M, `out_losers_path.txt`]. The 148 is not split into open and closed, so for a trade still open the count is unknown | Row removed until `look_losers_path.py` prints it for open trades only. **Not checked** |
| "15–30: inside 1σ, VWAP touched" | BUILDING has three parts (inside 1σ at +15, VWAP touched by +30, VWAP flat). The in-between group had more left than BUILDING: 112 trades +1,321 / +983 / +261 against 245 trades +706 / +417 / +162 [M, `final_check.txt`]. More ticks is not better | Two pills with their times. No tick count |
| "30 min: OI Flow tab 10+ her way" | True and the best read. But there are three groups, not two: 10+ against, 36 trades, +706 / −77 / −53. Read on 15-min marks. On 9 Nov it was FLAT (+8) and the trade ran +192 | Keep. Read once at +30, then frozen. Show the record of the state it is in |
| "30 min: futures OI rising, 11 of 12 cells positive" | "Rest positive" is true of nearly every group, even "wrong side of entry at +15" (+1,255 / +1,075 / +309). And the same read is counted as a BAD sign in the T6a test (165 of 405 later stopped). P3 is +69 | **Off the strip.** Forward log only |
| "+1R, inside 1σ, A: paper add" | Fine | One quiet row. Says "none · grade B" on a B |
| "+150 and range used: trail arms" | Two conditions. If she sees +192 and no trail exit, she will not trust it | Show both parts with ✓ / ✗ |
| Display: `… · ON SCRIPT` | A word that can turn to OFF SCRIPT is a cut signal. Every cut tested lost; the best "bad signs together" cut was matched by 487 of 500 random cuts [M] | **No such word.** The word is the plan's HOLD. Under it: "EXITS HIT 0 of 4" |

**What the script left out:**

- The opposite DEEP signal while she is 2R up (held by rule). This is the moment she is most likely to exit by hand.
- The give-back. On 9 Nov the trade went +192 → −8 → +132 [M]. The screen has to say "no exit hit" at −8, flatly.
- Stop used. "Dipped 31 of 45" answers "every red shakes me" better than any confirmation.
- 15:00 as a countdown, and stops today.
- Premium. Her P&L is premium; a slow trade costs a buyer and pays a seller (FINAL-CHECK §6 [I]).

**The principle:** in a trade the screen answers three things in this order: *has an exit been hit* (no → HOLD), *how
much of my stop has been used*, *where is this trade on the path*. The third is a description with its record beside it.
Nothing in it changes the word.

---

## 4. (d) The screen, state by state

One layout in every state: state bar · chart (her 3-min bands) · state panel · OI ladder + log · day strip. Only the
panel and the right end of the state bar change. Words are English (her 28 Oct choice for Jarvis); every chart mark has
a chip with its number; every level says f or s.

| State | Word | State bar, right end | Panel | Chart adds |
|---|---|---|---|---|
| **WAITING** | WAIT (grey) | distance to each DEEP line · time left to 15:00 | where price is in σ · next zones (2σ and 2.33σ, f and s) · standing checks: TREND, LEG PAID, stops 0 of 3, clock · earlier touches | bands, DEEP lines |
| **ARMED** | ARMED BUY / SELL (amber) | depth · trigger level · stop it would have | extreme (f, s) · trigger = 3-min close beyond the extreme candle's far end · depth gauge 2.0 → 3.5σ with the 2.33 mark · risk if it fires · grade so far (tail, covering) · "shown, not counted" rows | EXTREME chip, ARMED event |
| **TRIGGER** | TAKE BUY / SELL (solid) — or PAPER (grey) for shallow, SKIP for TREND / LEG ✗ | grade · size · risk | entry / stop / risk big · grade + size ("unsigned") · checks · the four exits · the grade's 2-year record · her option (mark it) · TOOK / SKIPPED | entry, stop, wrong-side shading |
| **IN TRADE** | HOLD BUY / SELL; "EXITS HIT 0 of 4" | the exit rail: 4 pills | NOW / BEST / WORST DIP · stop-used bar · the path table · trail (both parts) and paper add · other voices | +150 line, events lane |
| **EXIT** (not drawn) | EXIT · which of the four | the pill that fired, red | result, then back to WAIT or DONE | exit mark |
| **DONE** | DAY DONE (15:00, or 3 stops) | exit rule · stops · next session | day points, trades, stops · signals table · the trade · the forward-log row as written · what each voice did | 15:00 mark |

Rules that hold in every state:

- **One word, and it changes only on a setup event** (arm, trigger, exit, 15:00). No per-candle text.
- **Silent in WAIT.** The bubble speaks at ARMED.
- **An exit pill turns amber when near, red when hit.** Nothing else on the screen may be red and large.
- **Every record number sits beside the read it belongs to**, tagged [M], in P1 / P2 / P3 points.
- **Forward-log reads carry their depth** ("28 days · not a rule").
- **SENSEX:** same screen; flow and the plan state from NIFTY, ladder from SENSEX (§1q). Not designed in detail here.

---

## 5. (e) What the server already computes, and what must be built (smallest first)

**Already there:**

| Need | Where |
|---|---|
| Six states, the line, the ticket, plan trades | `execute.day_state`, `_screen`, `_ticket`, `_walk`; on the frame via `server._exec_attach` → `card.exec` |
| Her 3-min bands | `ruler.bands` (`contract_bars.bands_on`); `live.py` publishes `bands3` |
| Arm, extreme, stop at the extreme, risk, try number | `execute.triggers` (`e["ext"]`, `e["risk"]`, `e["n"]`) |
| TREND, LEG PAID | `execute.vwap_untouched`, `LOCK_R` in `_walk` |
| Forward log per signal | `execute.log_rows` → `data/exec/<day>.jsonl` |
| TOOK / SKIPPED | `jarvis_cmd` (`postCmd`) |
| OI ladder, futures OI, Dext delta | the frame: `ladder`, `oi`, `delta` |
| OI Flow tab strength | `/api/oiflow`; rebuilt rows match within a median 1.6 points (A360) |
| Other voices | `jarvis.reads` (`manage`, `judge`), `jarvis.action_words`, `mstate` |
| Her marked option, premium, P&L | `voice.ladder` (`prem_now`, `pnl`), `server._in_trade`, `trademap.read` |
| Index sync line | `execute._sync` |

**To build:**

| # | Change | Where | Size |
|---|---|---|---|
| 1 | DEEP: depth of the extreme per signal; shallow → PAPER | `execute._signals` / `_ticket` (formula in `fable/lab.py` `extz`) | ~10 lines |
| 2 | Grade: tail, covering → A / B, size line | copy `fable/grade_defs.py` `tail`, `cover` into `execute` | ~30 lines |
| 3 | GAP and FLOW leave the skip set; stay as shown lines | `execute._signals`, `_ticket` | ~5 lines |
| 4 | The 2R hold and the trail (150 + ADR) in the live walk | `execute._walk`; today only in `hold_trail_test.py`'s patch and `lab.walk` | ~25 lines + ADR from 14 prior days |
| 5 | Stops today; stand-down word at 3 | `execute._screen` | ~5 lines |
| 6 | In-trade block: now, best, worst dip, inside-1σ time, VWAP-touch time, +1R time, trail parts, tab change at +30 | new `execute._path` | ~40 lines |
| 7 | Forward-log fields (FINAL-CHECK Monday item 7), premium when marked | `execute.log_rows` | ~15 lines |
| 8 | Frame carries the 3-min band arrays; page draws them | `jarvis._build`, `jarvis2.html` `band()` | one field + one function |
| 9 | Page: state bar, exit rail, panel per state; CALL / ACTION / manage into "other voices" | `jarvis2.html` | the large one |
| 10 | Plan trade and marked trade joined: `voice.py`'s TIGHTEN / BE lock / 15:20 shown as an other voice | page; **her word needed** (HOLD v2 is signed §1m; display change only) | small |
| 11 | SENSEX state | design first | — |

Items 1–7 are one file and need one restart. Each needs her word; none changes a signed registration.
Check for item 4: the live walk must reproduce 937 trades / +6,530 on the history before it goes on screen.

---

## 6. (f) Scores

| | Jarvis today | The mockup, if built |
|---|---|---|
| Speaks her setup (entry, stop, exits, size) | 5 | 9 |
| One voice, no flicker | 4 | 9 |
| Helps her hold | 4 | 8 |
| Reads the right data (her bands, tested reads only) | 4 | 8 |
| Screen-worthy (glance, density, polish) | 5 | 7 |
| Honest about what is not known | 8 | 8 |
| Premium / her real option | 5 | 4 |
| **Overall** | **5 / 10** | **7.5 / 10** |

Why not higher for the mockup: no premium (her real P&L); one day, one winning trade (no stopped trade, no EXIT state,
no 3-stop day, no paper ticket drawn); SENSEX not designed; the chart is still plain; not checked on a live session.

---

## 7. The mockup

`jarvis-mockup.html`: one file, no network, light. Tabs: WAITING · ARMED · TRIGGER · IN TRADE (five replay points) · DONE.
Arrow keys step through. `#trade@11:10` in the address opens a state.

Real, from 9 Nov 2026 [M]: candles and her 3-min bands (`ruler.bands`), the plan's state line and ticket
(`execute.day_state`), entry 24,888f, stop 24,843f (the day's low), depth 2.88σ, grade B (no tail, OI not covering), path
times, OI ladder, OI Flow tab values (rebuilt rows), the other voices' words and change counts (saved frame).

| Replay point | What the trade looked like | Plan word |
|---|---|---|
| 11:02 (+15) | best +36, now −8 | HOLD |
| 11:10 (+23) | now −18, dipped 31 of 45; old line said AGAINST YOU at 11:09 | HOLD |
| 11:17 (+30) | inside 1σ ✓, VWAP ✓, tab flat; old line said BOOK / TRAIL TIGHT at +37 | HOLD |
| 11:44 | +116, best +192; opposite DEEP SELL 3.0σ; trade ≥ 2R → held | HOLD |
| 13:17 | back to −8; no exit hit | HOLD |
| 15:00 | flat +132 | DAY DONE |

Illustrative or inferred, and labelled so: size "3 lots · unsigned"; ADR 330 [I] (mean range of the 14 prior saved
frames, not the test's candle files); "PAPER (not marked)" because no option was marked; at 11:44 the live `execute.py`
says "SKIP (FLOW ✗) · HOLD BUY", the mockup shows the tested reason (2R hold).

Rebuild: `python -X utf8 docs/jarvis-panel/fable-2026-11-15/extract_9nov.py > …/data_9nov.json` from the tapemap folder
(never in market hours), then put that JSON in place of `/*DATA*/` in `jarvis-mockup.tpl.html`.

---

## 8. What I could not check

- The live page in a browser (server not touched). Region review is from source, saved frames and the 12 Nov screenshots.
- "Never up 5 by +15" for trades still open (§3). Needs one more line in `look_losers_path.py`.
- ADR on 9 Nov from the test's own candles; mine is [I]. The trade's 15:00 exit at +132 agrees with "not armed".
- BUILDING's third part (VWAP flat) on 9 Nov: not computed, so the mockup shows the two pills only.
- Her bands against her own chart for 9 Nov. They match the zone log at 10:45 (VWAP 24,938.9, 1σ 35.4) [M].
- The 9 Nov frame is a FILL replay: live Jarvis started at 11:54 that day, 09:15–11:54 is rebuilt.
- Premium on 9 Nov (an expiry day): not in the frame.
- Her 1229 px screen: the mockup is built for 1440–1920 and scrolls sideways under 1280. Checked at 1440×860,
  1600×900, 1920×1000 in headless Edge.
- OI Flow rows for 10–13 Nov are not rebuilt (A360), so the tab read cannot be shown for those days.
