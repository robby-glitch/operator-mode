# STITCH — wiring the operator objects into TapeMap + PaperDesk

Built and green as of 2026-08-19 evening. Files in this drop:

    aug19_fixture.json          the session, measured fields only, nulls elsewhere
    trapped_inventory.py        object #1 — fuel gauge (Ledger, FlowEvent, drain_rate)
    forcing.py                  object #2 — fuel→ignition arms, drain confirms, FIRE
    test_operator_objects.py    6 birth tests, all passing against the fixture

## What the fixture proved (and what it exposed)

- Morning futures build 09:15–09:44 → ledger basis lands 24125–24160; by 10:41
  the long side reads trapped, pain > 20. ✅
- The 10:15–10:44 OI decline classifies as `forced_exit` on the long side —
  the aggregate-OI "short buildup" lie, caught by the module. ✅
- The 11:06 flush never fires (no drain, volume not extreme). ✅
- 24100CE 14:25→14:38: −1.85M OI with rising premium → `forced_exit`, short
  side. ✅
- **Sequence, not state:** the covering that prints DRAIN also relieves the
  FUEL, so the 3 conditions never co-occur on one bar. The detector now arms
  on fuel+ignition (ARM_BARS window) and fires when drain confirms inside it.
  This was discovered by the failing test, not designed in advance.
- **Granularity honesty:** on 3-min bars the fixture FIRE lands at 14:36 —
  after the 14:33–14:35 burst. The logic is right; the latency is the data's.
  This is the quantified argument for Phase 2's tick bridge: at PaperDesk
  tick/depth resolution the drain confirm arrives minutes earlier. Until the
  bridge exists, treat 3-min FIREs as confirmation for the *next* leg, not
  entry into the finished one.

## Wiring into TapeMap (brain)

1. Drop both modules beside `chain_metrics.py` — same isolation contract:
   pure, stdlib, never imported by `engine.py`.
2. Feed: one `Ledger(side="both")` on futures from the existing bar stream;
   one `Ledger(side="short")` per tracked strike from `chain_live` snapshots
   (5s cadence is finer than the fixture — strictly better).
3. `ForcingDetector` verdicts → `trigger_log.py` as a new kind
   (`FORCING-FIRE`), forward-logged from day one, outcome fields filled only
   by `score` — the existing discipline, unchanged.
4. `/api/fuel` endpoint: `ledger.snapshot(price)` per instrument, for the
   console's ladder pain bars. Tag stays `[I]` in the payload.

## Wiring into PaperDesk (senses) — Phase 2

1. ws-tap: decode the 10 depth entries (qty/price/orders) + buy_qty/sell_qty
   currently skipped. (~30 lines in the existing decoder.)
2. POST depth events to TapeMap (`/api/senses`), snapshot-mailbox pattern per
   the Upstox migration doctrine; staleness from decoded-frame age —
   CONNECTED IS NOT RECEIVING.
3. The detector's IGNITION condition then upgrades from bar-volume percentile
   to sweep+aggression at tick resolution, and DRAIN from 3-min ΔOI to
   chain-snapshot cadence.

## Kill conditions (declared, standing)

- Ledger: retired if, after ~30 scored sessions, high-pain readings do not
  precede forced-flow events at better than base rate.
- Detector: percentile cutoffs (FUEL_P .80 / IGN_P .97 / DRAIN_P .90 /
  ARM_BARS 4) are the [I] layer; forward scoring judges them. No gating of
  real money until the trigger_log line earns it at n ≥ 20.

## Next in the plan (unchanged order)

Phase 0a  score the 283 when tomorrow's eod_capture lands  ← still the gate
Phase 2   the bridge + tick-resolution conditions
Phase 2.5 greeks_decode.py (GEX profile, zero-gamma level, honest drag meter)
Phase 3   regime gate, shadow mode only
Phase 4   pool map
