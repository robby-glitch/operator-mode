# Clean blind test, first slice — frozen 17 Nov 2026 before the reader was started

Reader: a FRESH agent. It is given only `cut.py` and the method card below. It is told not to open any other file.
Days: by lot from the recorded days before 22 Oct that Fable had not opened and that no memory note describes
(pool: 22, 23, 24, 25, 28, 29 Sep, 1, 5, 6, 7, 9 Oct; `random.seed(20261117)`, 3 days) -> **22 Sep, 24 Sep, 25 Sep 2026**.
These days have v1 marks + chain + futures only (no message stream, no FADE-D log, no v2 marks).

The reader may only move FORWARD in time on a day. At each zone signal: call. While a trade is open it may look
again at any later minute and say HOLD or EXIT (the loop's own exit). Ledger: `clean/ledger.jsonl`, one JSON per line,
appended before the next look.

Score (`score_loop.py`), 1 lot, futures points [M]:
  LOOP   = the reader's own path: entry at the signal close; out at her stop if it breaks first, else at the reader's
           EXIT minute's close, else 15:00.
  HOLD   = the same entries with her stop / 15:00 only.
  ALL    = every zone signal alone (her stop / 15:00), taken or not.

Pass bars, stated before the run:
  C1  LOOP sum of the taken trades > 0.
  C2  LOOP sum > the alone sum of the signals NOT taken.
  C3  LOOP sum >= HOLD sum on the same entries (the loop's exits must not cost points).
  Any group under 15 = INCONCLUSIVE whatever the sums say. Three days cannot pass; they can only fail or stay open.
