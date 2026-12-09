# DRAFT, awaiting her signature — AMENDMENT 2 to FADE-D (§1n): NIFTY flow from Dext only

Not in force. Nothing in `faded.py`, `confluence_log.py` or the forward log changes until she signs. On her signature it is
written into `context/research-findings.md` §1n as AMENDMENT 2, quoting her words; `FADE-D-PREREG.md` and its sha256 stay.

## Her words

- 11 Nov: "make sure anything use delta or oderflow data take it from dext bridge in our tape map" (PHASE1.md §5B: her
  answer on the signed setups' bar rule).
- 17 Nov: "yes draft the fade-d amendment".

## Why (all [M], NOTEPAD A406)

- **The live post was wrong, the log was right.** 11 Nov 13:55: Dext's 13:50 bar had not landed, so FADE-D filled the slot
  with our book's (Upstox) bar. That bar turned check 2b (CVD turned) to ok and the screen posted "FADE-D BUY". With
  Dext's bar, the same close reads 2b ✗: no entry. Reproduced both ways; the log reads the same cut at 14:01 as at the
  day's end, so the log does not look ahead.
- **Our book's bar is the weaker one.** Its delta had the opposite sign to Dext's on 15 of 45 larger bars (11 Nov check).
- **How often a book bar was inside the record.** In FADE-D's NIFTY windows: 269 of 878 five-minute bars before 9 Nov
  (GoCharting gaps), 3 of 375 since Dext (9 Nov). 17 of the 53 NIFTY FADE-D rows since 22 Oct had a book bar inside their
  window; 3 of those carry an entry.
- **Live vs log, every day since 22 Oct:** after the 5-minute label offset, 3 disagreements (11 Nov NIFTY BUY live only;
  13 Nov NIFTY SELL live 10:55 vs log 10:45; 13 Nov SENSEX SELL live 10:05 vs log 09:40).

## The change (one line of §4, plus what a missing bar does)

| | registered text (§4 "Flow source") | amended |
|---|---|---|
| NIFTY | GoCharting 5-min bars, with Upstox filling only missing bars | **Dext's 5-min futures bars** (the `tape_` record; GoCharting's before 9 Nov). **A slot Dext has not sent is no bar**: never filled from Upstox. |
| BANKNIFTY, SENSEX | Upstox | unchanged (Dext sends no futures bars for them today; §5B step 6) |

**A slot Dext has not sent yet:**
- Live: the reading at that close is "Dext ka HH:MM bar abhi nahi aaya" — could not check, never ok, never false.
  The close is read when Dext's bar lands; the wait ends at the next close at the latest (PHASE1 §5B, no new number).
- An entry fires only on a close whose bars are all Dext's. Its price stays the registered one (that bar's close, `E`);
  the live post also says when Dext's bar landed ("known 13:57:40"), so the cost of the wait is on record.
- Log: a close whose Dext bar never came is written as blind for that close; no entry can fire on it.

**Unchanged:** every number and condition (2a's 25%, 2b, the 10-point lead drop in 15 min, the 30-min window, no entry
after 15:00, the stop, HOLD v2's exit), the control, the cells and the pass bar (§1i §4, n ≥ 20 per cell).

## The record

- Rows written before the signature stay exactly as written (write-once). The verdict counts every row as written.
- The dry scorer (`tools/faded_score.py`) adds one description column per cell: rows whose window held a book bar
  (17 NIFTY rows today). Description only; never a verdict input.
- Display only: the live post names a bar by its start, like the log (the 5-min label offset in A406).

## The same line for the other readers of the shared bar list

`confluence_log.push_bars` also feeds HOLD v2's PUSH (§1m) and the One-Sided Meter (§1o) — §5B step 1 moves them together.
Her one signature can cover all three ("a slot Dext has not sent is no bar", same wait), or FADE-D alone.

## What it costs

The live FADE-D post comes when Dext's bar lands, not at the close: Fable measured the live card printing a bar's mark
about one bar after it began (bar start + 10 min) on 16 Nov. It is never decided on our book's bar again.

## After her signature: the build (§5B step 1), after a close, never in market hours

1. `confluence_log.push_bars`: NIFTY slots from Dext only; a missing slot is absent and named, never `ux`.
2. The wait: a 5-min block is not final until Dext's bar for that slot is in (server `_DECODE`'s cache), said on screen.
3. Replay checks before it counts: 11 Nov 13:55 must NOT post; 13 Nov must post the SELL at the 10:40 bar like the log;
   every NIFTY FADE-D row since 9 Nov must replay identically (Dext had the bars by the window's end).
4. Full test suite; she restarts the server.
