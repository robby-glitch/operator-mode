# BOOK / TRAIL line v2 — definition (shadow)

Written 12 Nov 2026, 10:50, **before it was run on any day**. Her words (NOTEPAD A288): "i like book or trail tight so
keep it as well and see how they work . and can we make it better", then "fix evevrything and build it".

Status: **shadow, display only, mockup only.** It places nothing. The old line is not changed or removed.

## 1. Three voices, side by side

| Voice | What it is for | Source |
|---|---|---|
| **HOLD voice** | Is anything broken? HOLD · TIGHTEN · WARN · EXIT | the one voice; its stop is HOLD v2's line |
| **BOOK / TRAIL, old** | as today: BOOK / TRAIL TIGHT at +15 pts with any one read against; the trail it names is the nearest band | `jarvis.py` `judge`, unchanged |
| **BOOK / TRAIL, new** | Where to take some off, and where the stop can move to | this definition |

## 2. The new line

For an open trade (her marked trade when live; the DEMO trade on the mockup), from the minute after entry to the exit.

**BOOK · a place.** Said once per place, at the minute price first trades at it. A place must be on the profit side of
her entry.

- **B1, her bands:** VWAP first, then each band beyond it (d1, d2, d3 for a sale; u1, u2, u3 for a buy). This is her
  zone machine's own path: "VWAP is the first milestone, then band to band". The level is the band at that minute.
- **B2, a wall ahead:** a §1d front on the far side (put fronts below a sale, call fronts above a buy), at its strike
  carried to futures by that minute's basis.
- **B3, her side's CLIMAX:** a 5-minute bar on her side closes with size at or above the table's p90 and R under 0.25
  (`hold2.state`): her side's effort stopped getting a result.

**TRAIL · a line.** Said when a PUSH bar on her side closes after entry. It gives two choices and lets her pick:

- the **structure line**: that push's HOLD v2 line, with its distance from price;
- the **tight choice**: the nearest band beyond price (the old line's trail), with its distance;
- and the count so far in this trade: how many times a tight trail of her zone machine's stop distance
  (`band_rotation.OPERATOR_STOP_PTS`) from the best price would already have been hit. The structure line's count is
  0 while the trade is open.

It says nothing else. It never says HOLD or EXIT, and a read turning for a few minutes does not move it.

No new number: the bands, the fronts, the p90 table, the 0.25, the push line and the stop distance all exist already.

## 3. The record

For each trade the build writes `docs/jarvis-panel/voices_<day>.md`: every line each of the three voices said, in time
order, with the futures price and the trade's points at that minute. Rows only. No rate, no score, no verdict.

## 4. Known limits, stated before the run

1. The bands on the page are Jarvis's 1-minute σ bands, not her 3-minute bands (NOTEPAD A275).
2. On the mockup the trade is the DEMO trade: the day's first zone trigger, entered at its bar's close.
3. One day shows the design. It proves nothing about which voice is better.
4. A change to this definition is v3 with its own date.

## 5. First run, 12 Nov 2026 10:42, and one correction to the code (not to the definition)

Run on 11 Nov's DEMO trade (the 09:48 SELL, 25,432.7f, exit 13:57 at +189.8 pts on the HOLD v2 line). The record is
`voices_2026-11-11.md`.

**One false row, corrected in the code:** at 11:34 the first build said "BOOK · at the wall 25,400s PE" at +12.7 pts.
That front only appeared at 11:34, at a level price had already been below since 09:55; it was behind the trade, not
ahead. §2 says "a wall ahead". The code now requires a place to lie beyond the trade's best price before that minute
(a place it has not been to). This applies to walls only, as §2 words it. (For a few minutes I had also put it on the
bands, which dropped the true "d1 reached 12:13" row, because a band is a moving level; that was reverted.) The same
rule also drops the 10:21 wall 25,350 PE row: price had already traded below that level at 10:12. Nothing else was
changed after seeing the rows.

What each voice said on that trade [M], as rows (no verdict):

- **Old line:** HOLD 09:54 (+18.9) · BOOK / TRAIL TIGHT 10:06 (+25.8, trail u1 25,429.4f, against: fuel fresh longs) ·
  HOLD 10:12 (+51.7) · BOOK / TRAIL TIGHT 10:18 (+27.4, trail u1 25,426.7f). Nothing after its 45-minute window.
- **New line, BOOK (after the correction):** VWAP 09:55 (+32.7) · her side's CLIMAX bar 11:15 (+13.7) · d1 12:13
  (+62.7) · wall 25,300 PE 12:27 (+84.7) · d2 12:31 (+93.1) · her side's CLIMAX bar 13:10 (+94.5) · d3 13:31 (+156.3).
- **New line, TRAIL:** six lines, at each push on her side. The tight choice was 4 to 62 pts from price; a 20-pt trail
  from the best price had been hit 1 time by 09:55, 4 by 12:15, 12 by 13:35 and 16 by 13:55. The structure line: 0.
- **HOLD voice:** WARN 09:54 · TIGHTEN ×6 · WARN 12:51 and 13:45 (option flow UP BUYERS) · EXIT 13:57.
