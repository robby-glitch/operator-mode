# operator mode — working copy

**Made 2026-08-20.** This folder is a **sandbox copy** of the live tools, taken so
work can happen without touching the running system. Nothing here is the source
of truth. Read `tapemap/START-HERE.md` before touching the engine.

```
operator mode/
  tapemap/                      copy of C:\Users\kaam\Desktop\new tool nifty
  paperdesk/
    v1.21.1/                    THE ONLY LINE. Load THIS unpacked in Chrome.
    paperdesk.bundle            git history (320K)
    paperdeskrepo.zip           full repo snapshot (952K)
  stitch/                       the operator objects, extracted from files.zip
  files.zip                     original drop, kept
```

## Verified at copy time

- `tapemap` on `feature/dashboard-v2`, working tree clean, **581 tests pass** (7.7s).
- `tapemap/data/trigger_log.jsonl` row counts identical to the original:
  256 legacy · 19 `5c` entries + 39 arms · 27 `zone` entries + 61 arms.
- `stitch/test_operator_objects.py` — **6/6 pass** against the Aug-19 fixture.
- PaperDesk manifests confirm the two lines: 1.8.1 (hybrid) and 1.21.1.

## What was deliberately NOT copied

| skipped | size | why |
|---|---|---|
| `data/chain/` | **1.9 GB** | 200MB+/day of chain snapshots, gitignored, regenerated live. Originals stay in `new tool nifty\data\chain`. |
| `ui-v2/node_modules` | 129 MB | reinstallable — `npm install` in `tapemap/ui-v2` if the React UI is needed |
| `__pycache__`, `*.pyc`, `.pytest_cache` | ~2 MB | build noise |

Result: 126 MB instead of 2.1 GB, with git history intact.

## The four things that will bite

1. **The EOD scheduled task points at the ORIGINAL.** Verified: `TapeMap EOD capture`
   runs `C:\Users\kaam\Desktop\new tool nifty\eod_capture.bat`. So from 15:35 IST
   today onward, the original's `trigger_log.jsonl` keeps growing and **this copy's
   does not**. Treat `tapemap/data/trigger_log.jsonl` here as a frozen 2026-08-20
   snapshot. Never merge it back over the live one — re-copy the live file forward
   instead. The forward record is the one irreplaceable artefact in this project.

2. **Broker credentials came along**: `.upstox_token` (expires daily 03:30 IST),
   `.upstox_token.bak`, `.upstox_app.json`, `.dhan_token`, `.dhan_client`. They are
   covered by the copied `.gitignore`, so there is no commit risk — but they now
   exist in two places on disk. Delete them here if this folder ever moves or is
   shared.

3. **This is now a third diverged line**, and divergence has already cost this
   project once — PaperDesk has ~15 copies in `Downloads\` and an unresolved port
   decision. Decide up front whether changes here get merged back or thrown away.
   Committing on a named branch inside `tapemap/` is the cheap way to keep that
   answer available.

4. **`data/chain/` absence is silent.** Anything that reads historical chain
   snapshots will find nothing and may report an empty market rather than an error
   — the exact failure mode `/api/health` exists to prevent. Point it at the
   original if chain history is needed.

## Standing rules that still apply here

They are project rules, not folder rules — copying the files did not copy an
exemption. In short: no new backtests, no cache-slicing for edges, no printing a
hit rate or win rate (the §5e pass bar is owed by the operator and is stated
*before* the numbers are read), keep the `5c` / `zone` / legacy populations apart,
and never score a forming bar. The full list is in `tapemap/START-HERE.md` §0 and
§8, and every strategy verdict is in `tapemap/context/research-findings.md`.


## The extension: one line only, on purpose

`paperdesk/v1.21.1/` is the operator's own latest (auto, hold, replay, diag,
studySnap) and **the only copy kept here**. The 1.8.1 hybrid copy was deleted
on 2026-08-20 because having two loadable folders is how the wrong one gets
loaded — the order-count bridge was first built into 1.8.1 by mistake. Its
source is untouched at `Downloads\paperdeskextension (2)` if the `tape.js`
hybrid is ever needed for the pending port.

**It carries the TapeMap order-count bridge:**

- `src/ws-tap.js` decodes all ten depth entries including `orders` (int16 at
  +8 of each 12-byte entry) plus `buyQty`/`sellQty` at +20/+24.
- `src/orderbook-bridge.js` POSTs the newest book per token every second to
  `POST /api/orderbook`.
- `manifest.json` gained `http://127.0.0.1:8765/*`. **1.21.1 never had this**
  — it had no reason to talk to TapeMap — and without it Chrome blocks the
  POST *silently*: no error, no counts, `orders_known:false` forever, looking
  exactly like an extension that was never loaded.

That bridge is the only source of per-level order counts. Upstox does not send
them, and they are the sole thing separating one algorithm's defended wall
from eighty retail limits on a round number.

**After any edit to these files: reload the extension at `chrome://extensions`
AND reload the Kite tab.** Chrome caches extension code, and content scripts
inject only at page load, so skipping either leaves the old code running while
the files on disk look correct.

## 2026-08-22 — ui-v2 archived, PaperDesk fixes (Task 6)

- **`tapemap/ui-v2` is abandoned / harvest-only.** `start-v2.bat` already opens
  `http://127.0.0.1:8765/desk.html` directly — the desk is plain HTML served by
  the Python backend, no build step, no Vite dev server. `ui-v2/dist/` (the
  stale ~1.1 MB React build nothing served) has been deleted from disk. It was
  never tracked by git (`ui-v2/.gitignore` covers `dist`), so there is no
  commit for that deletion — `git log --all -- ui-v2/dist` is empty both
  before and after. `ui-v2/` source itself was left in place, for parts only.

- **PaperDesk `v1.21.1` got five bug fixes plus a race fix today** (`src/bands.js`,
  `src/background.js`, `src/engine.js`, `src/charges.js`, `src/ui.js`,
  `popup/popup.js`): the Coil & Blast auto-entry time cutoff, the background
  worker's re-inject file list (was missing `auto.js`, `diag.js`, and
  `orderbook-bridge.js` — same fix applied to the popup's copy of that list),
  the short-option margin fallback (was silently guessing "premium × 10";
  now prices off the real strike or refuses honestly), MIS auto square-off
  reading the machine clock instead of the replay-safe IST clock, and
  `instFor` permanently caching a `null` lookup miss instead of retrying once
  the instrument list finishes loading. Full detail:
  `tapemap/.superpowers/sdd/task-6-report.md`.
  **Reload the unpacked extension at `chrome://extensions` AND reload the Kite
  tab** before trusting any of this — none of it takes effect otherwise.
