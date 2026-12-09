# Jarvis decode v5: phase 1 report (one ruler, one flow)

Plan: `docs/superpowers/specs/2026-11-11-jarvis-decode-v5-design.md`, signed by Mary on 11 Nov 2026 ("Signed, start phase 1").
Built the same evening, after the close. Nothing is committed. The server was not restarted, so nothing here is live yet.

## 1. What was built

| Piece | File | What it does | Its check |
|---|---|---|---|
| The ruler | `ruler.py` (new) | Her VWAP and ±1, ±2, ±3σ on 3-min futures bars, through the zone machine's own band code. The location word (VALUE, EDGE, ZONE, BEYOND). | `test_ruler.py`. On 11 Nov its upper 2σ equals the zone machine's logged level at 09:33, 09:36, 09:42 and 09:45 to the decimal |
| The one flow | `ruler.py` | Dext's footprint only: delta and CVD per closed bar, in contracts (as Dext prints them) and in lots. A bar with a minute Dext has not sent is BLIND, never a number from our book | `test_ruler.py`. On 11 Nov all 74 bars equal the 5-min bars Dext's face posted |
| D, the flow noise unit | `ruler.py` | For each bar, the median absolute delta of today's earlier bars | `test_ruler.py` |
| Push on Dext's delta | `ruler.py` | HOLD v2's PUSH exactly as signed (§1m), with Dext's delta on the exchange's candle, ranked against Dext's own earlier days | `test_ruler.py`; the list for 11 Nov is in §2 |
| The alert's delta piece waits for Dext | `decode.py`, `_pieces` | For NIFTY (and SENSEX, which reads NIFTY's flow) a bar from our book never counts. While the newest slot is still our book's, the piece reads "? Δ — Dext ka HH:MM bar abhi nahi aaya" | New test in `test_zone_pieces.py` |

Run it by hand:

```bash
python ruler.py 2026-11-11 09:51
```

```bash
python ruler.py 2026-11-11 push
```

With no date it reads today. This is the check for phase 1's "done when": on a live day, hold its band numbers against her chart and its delta and CVD against her Dext bar statistics.

## 2. What the ruler prints for 11 Nov (a day already seen: a demonstration, not proof)

Bands at the 3-min close, futures:

| Bar | Close | VWAP | ±2σ (her zone) | Where |
|---|---|---|---|---|
| 09:36 | 25,442.0 | 25,385.7 | 25,336.9 / 25,434.5 | ZONE, z +2.31 |
| 09:42 | 25,452.9 | 25,391.6 | 25,334.1 / 25,449.1 | ZONE, z +2.13 |
| 09:45 | 25,448.5 | 25,393.5 | 25,333.3 / 25,453.6 | EDGE, z +1.83 |
| 09:48 | 25,432.7 | 25,394.5 | 25,333.6 / 25,455.3 | EDGE, z +1.26 |

Dext's delta, 5-min bars: +2,296, +749, +126, +189, +328, +438, then −250 at 09:45. CVD at 09:40 was +268,190 contracts, the number on her Dext screenshot.

Pushes on Dext's delta (table built from the 23 earlier Dext days):

| Bar | Side | Origin (fut) | Size | Line = origin ∓ 0.25U (fut) |
|---|---|---|---|---|
| 09:15 | ▲ | 25,320.0 | 7.29 | 25,313.7 |
| 09:50 | ▼ | 25,438.4 | 4.04 | 25,444.8 |
| 12:10 | ▼ | 25,414.2 | 10.33 | 25,420.6 |
| 12:25 | ▼ | 25,374.0 | 5.46 | 25,380.3 |
| 13:30 | ▼ | 25,321.3 | 5.78 | 25,330.2 |
| 13:45 | ▼ | 25,275.9 | 6.06 | 25,286.9 |
| 13:50 | ▼ | 25,231.0 | 5.40 | 25,242.9 |
| 14:00 | ▲ | 25,270.0 | 11.76 | 25,257.3 |
| 14:45 | ▼ | 25,279.9 | 4.52 | 25,293.7 |

## 3. What phase 1 found

### 3.1 Dext's raw futures record is already complete

The plan said 11 footprint days were incomplete and should be refilled from Dext's history. That was true of the 5-min tape (`data/tape/tape_NIFTY_*`), not of the raw 1-min record (`data/dext/`).

| | Days |
|---|---|
| Dext near-month futures, every 5-min bar present | 31 (24 Sep to 11 Nov) |
| Half a day | 27 Oct (ends 11:55) |
| Too small to use | 18, 21, 22, 23 Sep |
| Our ladder recorded another contract id that day | 29 Sep |

No refill was run. On 24, 25 and 28 Sep, Dext held the October future while GoCharting's continuous chart was still September: those are different contracts, so they are left out of every comparison below.

### 3.2 Dext against GoCharting (18 days, 30 Sep to 6 Nov, bars before 15:15)

| | Dext | GoCharting |
|---|---|---|
| Median absolute 5-min delta, lots (1,384 bars, 21 days) | 118 | 104 |
| 90th percentile, lots | 452 | 450 |
| Bars of 50 lots or more with the same sign | 753 of 880 | |
| Lowest day / highest day | 34 of 44 (8 Oct) / 44 of 46 (5 Oct) | |
| Days whose total delta has the opposite sign | 4 of 18 (5, 6, 23, 28 Oct) | |

Two things follow.

- **The push table's scale is about right.** The live table was built on GoCharting days and has been ranking Dext bars since 9 Nov. The two feeds have the same 90th percentile, so pushes are not badly over- or under-called.
- **Dext is her reference, not ground truth.** Two exchange-level footprints disagree on the sign of about one larger bar in seven, and on the day's total on 4 days of 18. This is why the plan reads CVD by shape inside a stretch and never by level.

### 3.3 Who reads our book's delta today

| Reader | The delta it uses | Signed? | Tonight |
|---|---|---|---|
| `confluence_log.push_bars` → `hold2.source_bars`. Feeds HOLD v2's PUSH (§1m), FADE-D (§1n), the One-Sided Meter (§1o), DECODE's delta / CVD / leg lines, the trade map, SENSEX (§1q) | Dext's 5-min bar; our book's bar for any slot Dext lacks. The newest slot is ours for a minute or two | Yes, the rule is in §1m's text | Not edited. v5 uses `ruler.push_bars` (Dext only) |
| The four-piece alert's delta piece | The same list | No, display | Fixed: waits for Dext |
| `reader.py` legs | Our book's delta by minute, with Dext's beside it on longer legs | No | Not edited. v5 takes its swing engine only |
| `rank.card_ranks` (THE READ's ranks) | Both sources ranked, shown as agree / disagree; `bar` and `cvd40` from our book only | Part of §1l | Not edited |
| `read.fuel` (READ-2's FUEL) | Our book's 5-min bars | §1l | Not edited |
| `handshake.load_flow` | Dext by minute; our book for a minute Dext lacks | No | Not edited. v5 reads Dext only |
| `daytype.py`, `grounds.py` CVD, `trap.py`, `frame_v2.ux_part` | Our book | No | Not edited; none is a v5 family |
| `vpin.py` | Our book's ticks, classified by price change in bulk, not per trade | Shadow, with a kill clock | Not edited |
| `effort.py` | Volume and range per minute. It reads no buy / sell side | No | Not affected by the wrong delta |

### 3.4 Three corrections to the plan

1. **"Every reader re-pointed" cannot be done by editing.** HOLD v2, FADE-D, the One-Sided Meter and READ-2 are signed registrations and their bar rule is part of the text. v5 reads Dext only through `ruler.py`; the live setups keep their rule until she signs an amendment. The amendment would be one line: "a slot Dext has not sent is no bar".
2. **No refill from Dext's history is needed** (§3.1).
3. **Effort per point never used the buy / sell split.** It is volume per point. The line in the plan that calls it "unproven on tick data" was wrong; its test was not weakened by the delta defect.

### 3.5 The level map

Nothing was built. It already exists: `jarvis._prior` gives the prior day, prior week, CPR and the prior profile's POC / VAH / VAL in futures from the record, and the walls come from the §1d fronts. Phase 2's fight module imports them.

## 4. The definitions, line by line

In `docs/jarvis-v5/DEFINITIONS.md`, each with its file and line. The ones v5 leans on:

| Thing | Definition as it stands in the code |
|---|---|
| PUSH | A closed 5-min bar whose absolute delta ÷ its 15-min slot's median is at or above the table's 90th percentile, and whose result R = sign(delta) × (close − open) ÷ the slot's median range is at least 0.25. The code also refuses a thin bar (volume at or under the slot's 10th percentile); the signed text names only the first two |
| Origin, line | Origin = the push bar's open. Line = origin ∓ 0.25U, moves only toward price, touched inside the bar on 1-min bars |
| U | The larger of σ at the push bar and 0.1% of the origin. σ is the session's volume-weighted σ on the 5-min push bars |
| Swing size (`reader.py`) | 3 × the median 1-min range of up to 5 prior sessions, floored at 2 × the median spread, frozen at the open. A turn needs a later 1-min close that far off the extreme |
| A second swing size | `mstate.py` overwrites it at every 3-min close with the larger of 50 ÷ 22,700 × price and half the IV-priced 30-min σ. v5 does not use this one |
| Her decoder | Imbalance 3:1 diagonal, 3 stacked rows, on a fixed 5-point grid. Big print: one cell at least 50 × the day's median cell, at least 25% of the bar, at least 80% one-sided. Value area 70%. OI confirm within 3 bars. 5-min Dext bars in lots |
| Two VWAP σ's | The zone machine (and the ruler): 3-min bars, each bar's deviation measured against the VWAP of its own moment. Jarvis today: 1-min bars, every bar re-measured against the current VWAP. Same typical price, different σ |
| Effort per point | Book volume ÷ range over 5 minutes against the day's median. No delta in it |

Three numbers in that table are not in the plan's §12 and need her eye before phase 3 leans on them: the thin-bar refusal in PUSH, the swing size's 3 × / 5 sessions / 2 ×, and the decoder's constants (which §12 only names as a group).

## 5. Why our own delta reverses the big bars

Full evidence in `docs/jarvis-v5/UX-REVERSAL.md` (11, 9 and 6 Nov; its replay reproduces our ladder file on every bar). The guess in the plan, a trade judged against the book after it, was wrong. There are three causes:

| Cause | What happens | Can it be fixed? |
|---|---|---|
| A unit error | The ladder is handed its tick in paise (10.0) where it expects rupees (0.10). Its limit for "how far from the quote" becomes 5.5 points instead of 0.055, so quotes pulled and re-posted on the far side are booked as opposite-side volume | Yes. One call site, `server._ux_meta`; `reader.rupee_tick` already does the division. It was written down in `docs/reader/2-data-audit.md` §3f and is still live on 31 of 32 day files |
| One small print decides a whole step | Volume the book cannot explain is booked on the side of the row's last print | In part |
| A block that crosses between two snapshots | It leaves no trace of its resting side. 11 Nov 12:11:19: the feed showed one 18-lot print at 25,408.0; 2,070 lots were booked BUY; Dext has exactly 2,070 lots SELL at 25,408.0 | No. A limit of a 1-second feed |

| Of 97 bars with Dext's delta above 100 lots | Bars with the opposite sign |
|---|---|
| The live ladder | 17 |
| The same code with the right tick | 6 |
| An offline rule based on prints | 2 |

The right tick fixes most bars. The day's total moves with it, but not always toward Dext:

| Day | Dext | Our ladder as recorded | Our ladder with the right tick |
|---|---|---|---|
| 11 Nov | −8,509 | +459 | −6,707 |
| 9 Nov | +126 | −274 | −158 |
| 6 Nov | +4,428 | +1,976 | −394 |

So even a repaired ladder is not Dext, and v5 still reads Dext only. (An earlier version of this section had the 11 Nov pair the wrong way round.)

Not proven: how Dext itself decides a side. On 6 Nov 15:05 (a 4,400-lot block) GoCharting agrees with our ladder (sell) and Dext says buy.

**The tick fix was made the same night on her word ("Yes, fix it"), NOTEPAD A273.** `server._ux_meta` and `tools/gate_report.py` now convert the dump's tick with `reader.rupee_tick`. The gauge `impact.py` gets the same tick, so its "lots per tick" is now per real tick (it was per 10 rupees). Old `ux_` files stay as recorded; every row carries its own `tick` (10.0 before, 0.1 after), so the two eras can be told apart. `fold.LADDER_TICK = 10.0` is pinned on purpose for the hold window's fills and was not touched. Not live until her restart.

## 5A. Her Dext footprint settings (given 11 Nov, late evening)

| Setting | Her Dext screen | Our decoder today | Same? |
|---|---|---|---|
| Row size | Fixed: 2 points on 5-min (1 on 3-min, 5 on 15-min) | Fixed 5-point grid | **No** |
| Imbalance | 300%, 3:1 diagonal | 3:1 diagonal | Yes |
| Minimum volume | About 10 to 15% of a typical row's volume in an active bar | Each row at least the day's median grid cell | Different rule |
| Stacked levels | 3 | 3 | Yes |
| Stacked imbalance zones | On, drawn forward for the retest | DHER event with its price; no zone carried forward | Partly |
| Value area | 70% | 70% | Yes |
| POC, extended POC, previous POC | On | POC per bar only; untested POCs are not tracked | Partly |
| Unfinished auction | On | KHULA | Yes in kind |
| Cumulative delta anchor | Session | From 09:15 | Yes |
| Delta divergence | On, lookback 5 to 10 bars | CVD ulta, swing of 6 bars | Inside her range |
| Session | 09:15 to 15:30 | The futures record runs to 15:40 | Differs after 15:30 |

What follows from it:

- **Her decoder is not changed.** Its 5-point grid has logged events since 5 Oct, and the signed in-context re-check (plan §15, item 6) reads that record.
- **v5's fight (phase 2) reads the footprint with her settings:** 2-point rows on 5-min bars, 300%, 3 stacked, value area 70%, session 09:15 to 15:30, computed from Dext's 0.10-tick ladder. Stacked-imbalance zones and untested POCs are carried forward as levels. That is what will match her screen.
- **One number is still missing:** the minimum-volume value she actually typed. "10 to 15% of a typical row" is a guide, not a number.

## 5B. Her order: every delta and order-flow read comes from the Dext bridge

Her words, 11 Nov: "make sure anything use delta or oderflow data take it from dext bridge in our tape map". This is also her answer on the amendment in §3.4: the signed setups move to Dext only.

Done tonight: the alert's delta piece, v5's ruler, and the tick fix that makes the remaining fallback bars wrong less often.

Not switched tonight, and why: the live DECODE block is computed once per 5-min close and cached (`server._DECODE`), and Dext's bar for that slot arrives after the close. If the shared bar list simply dropped our book's bar, every block would be computed one bar short, cached and logged that way. The switch needs one mechanism built and tested first: a block for a close is not final until Dext's bar for that slot is in; until then it says so; the wait ends at the next close at the latest. No free number is needed. How late Dext's bar arrives is not recorded anywhere today.

The build order, each step with its own replay check:

| Step | What moves to Dext only | Readers it covers |
|---|---|---|
| 1 | The shared 5-min bar list (`confluence_log.push_bars`), with the wait above; the bridge asks for the futures bar right at each close | HOLD v2's PUSH, FADE-D, the One-Sided Meter, DECODE's delta / CVD / leg lines, the trade map, SENSEX  **BUILT 17 Nov on her signature (§1m A4 / §1n A2 / §1o A1), NOTEPAD A408; the bridge's ask-at-close not built (the wait reads the record).** |
| 2 | The minute flow (`handshake.load_flow`, Jarvis's frame) | The handshake, Jarvis's flow and speed reads  **BUILT 17 Nov (NOTEPAD A409), with Jarvis's forming-bar line.** |
| 3 | The leg engine's delta (`reader.py`) | WHO on a leg, the cross-index flow check |
| 4 | THE READ's ranks and FUEL (`rank.py`, `read.fuel`), with reference tables rebuilt on Dext days | READ-2 |
| 5 | `daytype.py`, `grounds.py` CVD, `trap.py`, the extension's "both sources agree" chip, VPIN | The remaining displays; VPIN's kill clock restarts |
| 6 | BANKNIFTY futures: the bridge does not take them today | BANKNIFTY's flow reads; until then they would be BLIND |

Each of steps 1, 4 and 5 changes a signed registration's input, so each is written into `context/research-findings.md` as a new amendment that quotes her order, never as an edit of the old text.

## 6. Still owed in phase 1

| | Whose |
|---|---|
| Her Dext footprint settings | Given (§5A). Still missing: the minimum-volume number she typed |
| The list of rows Dext offers in bar statistics | Hers |
| Every delta read from the Dext bridge (§5B), six steps | Next builds, after a close |
| The live check: bands against her chart, delta and CVD against her Dext screen | A live session |
| The amendment for the signed setups (§3.4, item 1) | Ordered by her (§5B); written into the record when step 1 is built |
| The two BUY lines that showed a stop above the entry (13:45, 14:00 on 11 Nov). Cause found: the zone machine's stop is the band level at the arm − 20 points (`band_rotation._stop_px`), and the entry is a later bar's close. In a waterfall the entry bar closed below that stop, so the line was true to the machine and useless to a trader. It is not a display bug. The fix is a choice: do not alert such an entry, or mark it "entry below its stop". The machine itself is signed (§1r) | Hers to choose |

## 7. Not verified

- Nothing ran live. The alert fix and the ruler load only after a restart, and the ruler is not wired to any screen.
- The 11 Nov numbers are from a day already studied.
- A Dext bar is taken as final when its five minutes are present. If Dext later rewrites a minute, the bar changes; the fullest row per minute wins.
