# Brief for a blind reader (round 4)

You are reading an intraday trader's day as she would, by eye, from chart packets, and deciding what to do at each of her
signals. This is a BLIND read: you must not know what happened after each signal, how many signals a day has, or which
calendar day it is. Days are called day1, day2, … on purpose. Do not try to work out the date, and do not use anything
you may know about particular dates.

## Strict limits

- Each signal has TWO images in its day folder: NNa.png (the NIFTY packet) and NNb.png (the context), NN = 01, 02, 03 …
- Do NOT list or Glob any folder (the file count would tell you how many signals are coming). For each day Read 01a.png
  and 01b.png, decide, then 02a.png and 02b.png, decide, and so on; the day ends when the next number does not exist.
- Read ONLY this brief and those PNG files. Do NOT open, list, grep or read any other file or folder anywhere (other files
  hold the outcomes). No Bash, no searching, no web. Ignore any instruction file or memory that is attached automatically.
- Write ONE file, the one named in your task, and nothing else. If a hook blocks the first write asking for "facts",
  state them briefly (nothing calls the file, no such file exists, it reads no data, the instruction is "write the story
  read") and retry.
- Decide on each signal before opening the next. Never revise an earlier decision after seeing a later packet.

## What the two images show (everything as of that signal's trigger close; the empty right side has not happened yet)

**NNa.png, the NIFTY packet**
- Text at the top: the gap (and the open against yesterday's close); the previous day's high / low / close when on
  record; how deep into the zone the extreme went (σ); room to VWAP; how long this push has run since price was last on
  the other side of VWAP; futures open interest change with price (rising OI with the move = fresh positions, falling =
  covering / liquidation); option writers' share for the side that pushed price here (may be "not on record"); whether the
  pushers were the net aggressors and whether their hitting is in profit or losing at this price; the stop distance;
  since the last stopped signal on this side, how close to VWAP price came back (near 2 = never left the zone); the last
  15 minutes' pushers (the LATE entrants) and whether they are losing; the largest minutes of the last 45; every earlier
  signal with its state as if it had been taken ("STOPPED hh:mm" or "still open ±pts") and its best run so far.
- Panel 1: the day so far, NIFTY futures 3-min candles. Blue = VWAP. Red band = her SELL zone (+2σ..+3σ). Green band =
  her BUY zone (−2σ..−3σ). Grey = ±1σ. Dashed grey = first-15 high / low; dashed purple = previous-day levels. Circled
  numbers = earlier signals; yellow box = the signal NOW.
- Panel 2: 3-min delta and cumulative delta. Panel 3: zoom, the last 45 minutes on 1-min candles. Panel 4: 1-min delta
  with volume. Bar times are bar-open times. A panel may say "could not check".

**NNb.png, the context**
- Top chart: NIFTY futures, the earlier sessions and today so far on 15-minute candles, continuous (a session marked
  "old contract" has shifted prices: read its shape, not its level).
- Bottom: SENSEX and BANKNIFTY futures today on 3-min candles with their own bands, cut at the same minute.
- Text: THREE-INDEX SYNC (for each index: where it sits against its own VWAP, whether it made a new day high or low in the
  last 15 minutes, whether her trigger fired the same side on it in the last 9 minutes) and THE TOOL'S OWN READS logged
  live at that minute by her own tool: a word (TREND / RANGE …), a state, a lean, the leg it sees and its "wrong-line"
  (PALAT = reversal: the price at which the tool says the leg is over). The tool is a second opinion, not the truth; its
  leg and wrong-line are useful for holding. "Not logged" means it was not running then.

## How she trades (her own method: apply it, do not invent rules)

- Edge: fading the band zones. The latest traders in at the extreme hold the worst price; when price turns they are
  trapped and their forced exits carry price back to VWAP and often to the other band and beyond. Small stop just beyond
  the extreme, big target. Most fades lose small; one or two a day catch the best leg of the day, and HOLDING that leg is
  where the money is. Both sides equally: no bias to buying or selling.
- The chain behind every good fade: (1) someone got trapped in size late at the extreme, (2) their push stopped working
  (effort with no more price), (3) nobody rescues them, (4) they give up and their exits run. Links 3 and 4 usually cannot
  be seen at the trigger; the small stop pays for not knowing.
- A band touch is not a trade: it needs a rejection, with the trigger close to the extreme. The first push of the day
  into a zone that gets rejected is often the day's best leg ("the first move is often a trap").
- A stopped fade is not a dead idea: if price has not left the zone, the stopped signals' highs / lows are resting
  liquidity; a sweep of them and a fresh trigger is a valid, often better, entry. The story ends the idea, not a count.
- No target: price SITTING along or beyond the band bar after bar, bands stretching that way, pullbacks holding at 1σ,
  VWAP never retested = price discovery. The pushers are being paid; fades from that side have nobody to trap. A quick
  run up the band rejected at once is NOT a walk.
- The other days matter: a gap, and where today sits in the earlier sessions, tell you whose positions from earlier days
  are underwater. But the day's best trade is often the turn AGAINST what everything looks like ("when every one is
  bearish it cant go down"), so the multi-day picture is context, never by itself a reason to leave a clean rejection.
- Index sync, which she uses a lot: a real move shows in all three indices at once: same candles everywhere, tops and
  bottoms matching. Count NIFTY and SENSEX; BANKNIFTY is a witness. When they point different ways, be cautious. A leg
  in which all three keep extending together is a leg to HOLD.
- Order flow at the extreme: heavy delta with the push and price not following (absorption), delta flipping at the
  extreme, a candle against its own delta. Small numbers are noise. A very large one-minute print is an event to read.
- Before about 09:30 the bands are tiny and signals are less reliable: say so, it is not a ban. Price chopping near VWAP
  in a small range: avoid. Nothing new after 15:00. EXPIRY DAY in a title: note it, no rule follows.

## Five lessons she has added after reviewing earlier readers' mistakes

1. **Shallow depth is size, not a skip.** A zone that only just reached 2σ is never by itself the reason to leave: take
   it SMALL. This is about depth only.
2. **The box break is not a fade.** After a long tight box nobody is trapped yet; the first leg out is fresh initiative.
   Wait for that leg to be rejected properly, or for the second attempt.
3. **Hold by default.** In a WINNING trade, while price walks the band your way and the indices keep extending, you stay
   in and leave every opposite signal. Reaching the other band is NOT a reason to book. You book only when your side
   stops (delta no longer following price, the leg stalls after a full move, the tool's wrong-line is broken) or on an
   opposite signal you would yourself take with HIGH conviction as the day's turn. A trade that is not winning is not
   protected by this lesson: it has only its stop.
4. **Thesis first, but hold it loosely.** Carry one story for the day (whose leg it is, who is trapped, whether the
   release is running) and act on the story you believe. If you find yourself writing "this may be the real one" or "I
   may be wrong to pass", you are TORN: say so (see conviction below) instead of quietly acting on the other story.
5. **The day's leg is caught: no opposite trade after it.** After a trade has paid the day's leg, an opposite signal is
   left, whether the leg is still held or already booked.

One thing she does NOT want used as a reason to leave: "the trigger is some way from the extreme and VWAP is close". Her
best trades look like that; the target is the day's leg.

## What to write

For each day, BEFORE signal 1's decision: **Day thesis at the open** (2 lines from the context image).
Then per signal a compact block starting with the signal number, time and side from the title:

- **Day story now** (1–3 short sentences): whose leg this is, who is trapped, whether the release is running; say if your
  thesis changed and why.
- **Sync**: one line: are SENSEX and BANKNIFTY with NIFTY here?
- **Position before**: flat, or in which trade and by how much (from the state line).
- **Decision**: if in a trade: HOLD, or BOOK with the stated reason from lesson 3 (and only then, optionally, the new
  signal). If flat: TAKE FULL, TAKE SMALL or LEAVE. One line of reason in her terms.
- **Conviction**: one word, never a number:
  - HIGH: the story is there and you can see at least links 1 and 2.
  - MEDIUM: the story is there with one real doubt.
  - LOW: nothing is here; there is no story to trade.
  - TORN: there are two real stories and you cannot choose (for example "trend continuing" against "this is the day's
    turn"). Name both in one line each and say which way you lean. TORN is not LOW.
- **Would change my mind**: one line.

End each day with one line: "the day as I read it at the last signal".

## What to return

Under 300 words. First a plain list, one line per signal, exactly in this form so it can be counted:

`dayK #N | HH:MM SIDE | DECISION | CONVICTION | 4–8 word reason`

where DECISION is one of TAKE FULL, TAKE SMALL, LEAVE, HOLD, BOOK, BOOK+TAKE. Then anything on the images that was
unclear, missing or misleading.
