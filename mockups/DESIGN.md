# Jarvis Live Desk — mockup notes

`jarvis-live-2026-12-07.html` is a single self-contained file (all of today's per-minute
data is embedded). Open it in a browser; drag the tape to scrub the session.

## What it is

A redesign of the Jarvis surface for use **during** the session, not after it. Every
number on screen is from 2026-12-07: `data/jarvis/call_2026-12-07.jsonl`,
`data/jarvis/state_2026-12-07.jsonl`, `data/jarvis/pause_2026-12-07.jsonl`,
`data/tape/fut1m_*.json`, `data/vix/`.

## The five decisions

1. **The lean leads, the word follows.** The incumbent sheet leads with the day-type word,
   which is a *lagging* classification — it needs a pullback to hold before it will name a
   trend. The durable thing you actually hold is the `lean`. Today it went long at 12:28 and
   never flipped; the word never confirmed it. So `lean` is the 46px object, the action label
   (`HOLD` / `PALAT?` / `TREND`) is a chip beside it, and the word is a caption at the bottom
   of the right column ("the word it prints tonight").
2. **Blindness is an object, not a footnote.** The evening sheet prints `blind 1 min`; the
   real hole is 46 min (13:54:53–14:40:32). The tape draws every unread minute as an amber
   hatch band **scaled to its real length**, twice: the rebuilt 09:15–10:17 morning and the
   46-min book hole. The ribbon under the tape repeats the same information at one pixel per
   minute, so the hole is impossible to miss while scrubbing.
3. **Levels have state.** The dashed line the read rests on is amber when price is on the
   wrong side of it (reclaimed) and grey when not. A level with no state is a number.
4. **The `wrong_line` field is promoted to a first-class box** — "what kills it · its own
   line" — instead of sitting in a log line.
5. **Cost of waiting is measured, not scored.** The leg's own numbers (`174 pts · 2.9σ ·
   0.83 × EM`, origin 25,807f at 12:20 → now 25,970f) show what confirmation would cost.
   No hit rate, no win rate, no confidence.

## What it deliberately omits

Candles, indicator toggles, a persistent TREND/RANGE badge, sparkline thumbnails, a
watchlist with no ranking, and any accuracy metric. Direction carries green/rose; damage
carries amber; everything else is neutral. One sans for labels, mono for every number.
Numbers taken from the futures tape keep the `f` suffix; the word's structural levels stay
in spot, and the two are never mixed in one column.

## Regenerating

`data_today.json` is the extracted pack; `jarvis-live.template.html` is the source with
`__DATA__` as the injection point. Replace `__DATA__` with the pack to rebuild. The pack
holds, per instrument: `[t, word, action, lean, spot, fut, with, against, N, pieces,
leg, wrong_line, grade, plan, since, line, why, n_missing, i]` plus 1-min futures OHLCV.
