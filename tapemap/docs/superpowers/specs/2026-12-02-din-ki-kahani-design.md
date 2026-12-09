# DIN KI KAHANI on the Jarvis page — design

**Her words, 2 Dec 2026, after close.** She saw the hand-built storyboard (`storyboard-2026-12-02.html`) and the story on the chart (`chart-read-2026-12-02.html`) in `docs/research/2026-11-28-battle-meter/`. She said: "this is how want my din ki khani when ever i ask for this". Then: "i want similar in the jarvis page in bottom [button] where i click din ki khani i want this with ai reasoning".

**Decided under her standing rule** ("trader decides UI questions": presentation and method are decided as a trader would, then told to her). What is still hers:
- approving this spec;
- "commit";
- restarting the server.

## 1. What she sees

**The button.** It is the existing **din ki kahani** button on the Jarvis page (`docs/kahani/review/mockup/jarvis6-merged.html`, served on 8787). One click opens the kahani full-screen, in the page's existing modal, with three parts:

1. **The chart, across the top.** It uses the 1 Dec approved look:
   - NIFTY fut 3-min candles, VWAP and the 2σ–3σ bands;
   - SENSEX and BANKNIFTY as percent-from-open lines on the same canvas, with their low / second low / VWAP-back dots;
   - highlighted candles and leader-line bubbles coloured by who won (green buyers, red sellers, grey nothing decided);
   - a dashed white bubble with TAKE / SKIP for each plan signal, and a thick edge for a chapter;
   - a Hinglish chip on every bubble;
   - two views, CHAPTERS AND SIGNALS / EVERYTHING.

   The chart scales to her width (1245 px) with no sideways scroll. Bubbles may not overlap; the page checks this itself and drops to a dot-on-candle when a lane is full.
2. **The storyboard, under the chart, left column.**
   - THE STORY NOW, with "since", GALAT AGAR (wrong if) and AGLI LADAI (next fight);
   - BUYERS / SELLERS meters with a Hinglish word;
   - AAPKA PLAN: each signal's TAKE / SKIP with its ✓ / ✗ reasons;
   - the "Did they move together?" table.
3. **WHAT HAPPENED and AI KA READ, right column.**
   - WHAT HAPPENED: the event lines, newest first, each with act pills (HIT / OPENED / CLOSED / GOT PRICE / ABSORBED), size bars, chips and CHAPTER marks.
   - Above them, **AI KA READ**: the cloud model's reasoning over the same facts. It shows "AI soch raha…" until it lands (about 10–20 s), and "read withheld: <why>" if the fence throws it away.

**Time.** A row of chapter chips sits above the chart. Clicking one shows the kahani **as of that chapter**: chart, storyboard and events cut at that minute, with no look-ahead. **abhi** is the default. The AI reads only "abhi", so a chapter chip shows code facts only.

**The old legs card** (25 Nov) stays one click away inside the kahani, as **purani kahani (legs)**, until she says to drop it.

**After the story's time** (a chapter chip in the past, or a past day replayed at a minute), later candles are drawn faded and marked "not read yet". No bubble is drawn there.

## 2. What the code reads: `kahani.py`, new, one module

`kahani.build(frames, rows, upto=None) -> dict`
- `frames`: the NIFTY, SENSEX and BANKNIFTY frames, exactly as `/api/jarvis` serves them.
- `rows`: the plan's day rows, the same ones AAPKA PLAN shows (`jarvis_page.exec_rows`).

Nothing after `upto` is read. The same function makes every chapter snapshot.

**Bars:** 3-min fut bars per index (`o` from `fo`, `h`/`l` from `fhi`/`flo`, `c` from `fut`, VWAP and bands at the bar's last minute). This is the same rule as `kahani_bars.py`, which made the 2 Dec chart. A missing index or minute is reported as "can't see · why", never filled. BANKNIFTY's 2 Dec record starts at 09:18, and the page says so.

**Events.** Every event is one of five acts. "Significant" means far from **the day's own running normal up to that minute** (median of the absolute values so far), the same yardstick as the hand-built storyboard. Size is 1 / 2 / 3 at ≥3× / ≥5× / ≥8× that normal [I: the bar cut-offs; the 3× floor is what she saw on 2 Dec].

| Act | From | Side |
|---|---|---|
| HIT | a 1-min Dext delta ≥3× normal | sign of delta |
| OPENED / CLOSED | futures OI change in the minute ≥3× normal (with price: fresh longs / fresh shorts / covering / longs out) · writers: CE or PE OI at a strike within ±6 of ATM changing ≥3× its 5-min normal | who gains |
| GOT PRICE | a HIT whose push the frame answers TOOT (the level broke its way) | the hitter |
| ABSORBED | a HIT answered TIKI / NAHI (no result), or the day's biggest minute with under 1/3 of a normal minute's move [I] | the side that held |

**Structure events.** They come from the frame's own pieces:
- a whole 15-min candle beyond the first-15 range (her definition, `clean15`);
- the first 3-min close across VWAP after at least three 3-min closes on the other side;
- a new day high or low on fut;
- a lower high or higher low broken (the frame's `pivots`);
- a wall broken: a strike's CE or PE OI falling from its day peak as price goes through it. This is the rule the page's `OBREAK` uses; it is ported to the server, because today it lives only in the page's JS.
- a big print (`ctx` bada), as a chip on the event it falls in;
- all three indices making a new spot extreme within 5 min ("3 index saath").

**Plan signals:** each signal with its plan A / plan B TAKE or SKIP and the reason words the plan already writes.

**Chapters.** A chapter is a change in the story, never a clock or a count:
- the open;
- the first-15 decided;
- a leg ending, meaning a new day extreme followed by a structure break against it;
- VWAP won or lost (the 3-min close rule above);
- a lower high or higher low broken;
- the day's biggest minute ABSORBED at a day extreme.

**The check:** on 2 Dec, the code must find the six chapters she was shown (09:15, 10:00, 10:51, 12:17, 13:05, 13:11), each within one 3-min bar.

**The story state at `upto`.** Facts are [M]; anything inferred is tagged [I].
- **since:** the last chapter.
- **story_now (code version):** "<who> <act> since <chapter time>: <the chapter's fact line>". The AI rewrites it in words; the code version shows when the AI is withheld.
- **wrong_if:** the frame's own wrong line (the WORD card's `wrong`). If there is none, the opposite VWAP condition: "a 3-min close back over/under VWAP <x>f".
- **next_fight:** the biggest writer wall ahead of price within ±3 strikes, as strike plus its fut equivalent at today's basis (≈ f).
- **meters [I]:** BUYERS and SELLERS 0–5, from who won the events in the last 30 minutes, weighted by size. Each gets a word from a short Hinglish list ("VWAP wapas", "phanse", "khade", "bhaag rahe"). It is never shown as a number.
- **sync table:** per index, the leg low or high, the second extreme (fut, and spot), and the first 3-min close back over its own VWAP.

## 3. The AI reasoning: `jarvis_voice.kahani_read`, new, in the `signal_read` pattern

- **Which AI:** the one named in `keys/signal_ai.txt` (gemini today), else her active cloud AI. Never the phone or a local model. I never handle a key.
- **Prompt:** the fenced blocks of `docs/jarvis-panel/KAHANI-PROMPT-2026-12-02.md`, read per call, so her edits need no restart. It carries her setup, her first-15 and VWAP rules, and two worked kahanis (2 Dec at 13:20 and 30 Nov) for SHAPE only.
- **Packet:** the story state, the chapter lines, the last 12 event lines, levels, and the plan signals, all as code wrote them.
- **Reply: at most 8 lines.**
  - KAHANI: the story now, in 1–2 sentences.
  - One KYUN line per chapter, at most 5 (why it mattered, in her language).
  - GALAT AGAR.
  - AGLI LADAI.
- **THE FENCE** (the existing `fence`):
  - only numbers from the packet;
  - every level with its f or s;
  - no %, no lots;
  - none of the order words.

  One rewrite, then "read withheld: <check>".
- **Calls:** on click only, with "abhi" as the minute. It is cached per (idx, minute), so re-opening in the same minute does not call again. It counts toward the voice's daily call limit, if one is set; that is checked at build.
- **Logs:** one packet row and one read row in the voice log (`kind` "kahani"). It is never counted and never colours the plan or the card (shadow, like the signal read). Never scored against what price did next.

## 4. The route

`GET /api/jarvis/kahani?idx=NIFTY[&day=YYYY-MM-DD][&upto=HH:MM][&ai=1]`:
- Takes the three frames through `_jarvis_reply`, so a past day follows its existing rule: never rebuilt in market hours.
- Returns `kahani.build(...)`, and with `ai=1` adds `ai` (the read dict).
- A bad read returns `{"ok": false, "why": "could not check — …"}`, never a 500.

The page calls `ai=0` first and draws at once, then `ai=1` for the AI box.

## 5. Her standing rules, kept

- Light only.
- Every level is f or s.
- Hinglish chips on symbols.
- No raw lots in the box (meters).
- No hit rate or confidence.
- [M] / [I] tags.
- "can't see" is said with its reason.
- EXPIRY chip on an expiry day; nothing from an expiry day becomes a rule.
- No trades after 15:00 in the plan block.
- Advisory only: no order path.

## 6. Tests and checks

1. `tests/test_kahani.py`, on a trimmed 2 Dec fixture (three indices, needed fields only):
   - the six chapters, each within one bar;
   - no event after `upto`;
   - BANKNIFTY's 09:18 start reported, not filled;
   - a missing delta minute is "can't see", not 0.
2. `kahani_read` with a stub model:
   - a reply with a number outside the packet is rewritten once, then withheld;
   - a clean reply passes.
3. In the browser, after close, on the 2 Dec replay (`?day=2026-12-02`):
   - both views, with no bubble overlaps and no text running past a bubble (the same JS check as today);
   - a chapter chip cuts the story at its minute;
   - the AI box fills or says withheld.
4. Live only after her restart; the page needs Ctrl+F5 (8787 caches). The first market day she uses it gets a head-of-day check (the 26 Nov lesson: a live day shows what after-close cannot).

## 7. Not in this build

- The live float (design note §6 step 2).
- Bubbles on the main chart.
- The plan reading the story's skip (§6 step 5).

Each waits for its own word.
