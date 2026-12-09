# THE FIGHT — continuation tests at VWAP and ±1σ, NIFTY, 28 Oct to 9 Nov

Research replay, 10 Nov 2026 (NOTEPAD A265, her "Yes, add them"). This is the continuation half of the fight. **Not a
backtest score:** no win rate is printed (CLAUDE.md rule 4). These are NOT her zone signals. It is a separate population,
never pooled with [STORIES-2026-11-09.md](STORIES-2026-11-09.md).

**How a test is found** (causal, minute by minute):
- **The bands:** VWAP and σ are Dext's own session VWAP and volume-weighted spread of the typical price, from the open. From 28 Oct they sit within a median 6.5 points of the engine's zone levels, 15 at most [M].
- **A trend leg** is price on one side of VWAP since its last cross. Once the leg has cleared its 1σ band by a band B, the first touch back of u1 (in an uptrend) or d1 (in a downtrend) opens a fight.
- **The zone** is u1 → VWAP (or d1 → VWAP), frozen at the touch. The trend side defends it.
- **One test per leg:** a new leg extreme re-arms it.
- **The window:** from 28 Oct only. Earlier October price files are 5-min bars, too coarse to place 1σ. No new tests after 15:15.

Everything else is the zone fight's machinery and thresholds, unchanged:
- **effort per point:** 2× or 0.5× of the median 5-bar block;
- **B:** 2× the median bar move;
- **fading:** under ½ of the peak;
- **the OI step guard.**

| Word | Meaning here |
|---|---|
| AAYA | the trend pulls back to u1 / d1; the counter-trend side attacks |
| DABAAV | the counter-trend side hits hard, price barely moves: **absorbed by the trend side** |
| PEHAL | the counter-trend side hits and price travels easily |
| THAKAAN | the pullback's push falls under half its peak: **the pullback is tiring** |
| TIKA | closes back out past u1 / d1 by B: **the trend side held, continuation** |
| retest → TIKA² | the pullback comes back and is held again; THAKE HUE = its push faded to ≤ ½ of the first |
| TOOTA | 3 closes through VWAP by B: **the trend is broken** |
| PALAT | after TOOTA, back inside: **the break failed**; the counter-trend side past VWAP is trapped |
| MAZBOOT / DHEELI | the winner's grip, as in the zone fight |
| HIGH / LOW | continuation reached the leg's extreme; the story ends there |
| (no HIGH / LOW at the end) | the 60 minutes ran out with the story still open |

**Limits:**
- Dext and Upstox agree on a bar's delta sign about 81–86 % of the time, so single-bar delta is [I].
- "Trapped" counts lots on the wrong side; whether those traders are still holding is [I].
- Early in the session σ is small, so u1 sits close to price and trend days show many tests in a row.
- The "then" line is description, not a score.

## Index (one row per story; its path)

| Day | Time | Side | Level | Path |
|---|---|---|---|---|
| 28/10 | 09:55 | BUY | 22,687f | PEHAL → TOOTA → MAZBOOT → DHEELI |
| 28/10 | 10:07 | SELL | 22,632f | PEHAL → TIKA → LOW |
| 28/10 | 10:16 | SELL | 22,625f | TIKA → LOW |
| 28/10 | 10:38 | SELL | 22,609f | PEHAL → THAKAAN → TOOTA → MAZBOOT → DHEELI → MAZBOOT |
| 28/10 | 11:28 | BUY | 22,681f | PEHAL → TIKA → retest → PEHAL → TIKA² → HIGH |
| 28/10 | 12:17 | BUY | 22,690f | PEHAL → TIKA → MAZBOOT → HIGH |
| 28/10 | 13:25 | BUY | 22,760f | TIKA → MAZBOOT → DHEELI → retest → PEHAL → TIKA² |
| 29/10 | 09:35 | BUY | 22,809f | TIKA → HIGH |
| 29/10 | 09:38 | BUY | 22,813f | TIKA → HIGH |
| 29/10 | 09:42 | BUY | 22,821f | PEHAL → THAKAAN → TIKA → HIGH |
| 29/10 | 09:57 | BUY | 22,825f | PEHAL → TIKA → HIGH |
| 29/10 | 10:04 | BUY | 22,829f | TIKA → HIGH |
| 29/10 | 10:51 | BUY | 22,937f | PEHAL → DABAAV → THAKAAN |
| 29/10 | 13:37 | BUY | 22,950f | THAKAAN → TIKA → HIGH |
| 30/10 | 09:32 | BUY | 23,023f | PEHAL → TIKA → HIGH |
| 30/10 | 09:39 | BUY | 23,032f | PEHAL → TIKA → retest → PEHAL → THAKAAN → TIKA² → HIGH |
| 30/10 | 09:54 | BUY | 23,042f | PEHAL → THAKAAN → TOOTA → MAZBOOT → DHEELI |
| 30/10 | 10:14 | SELL | 22,998f | TIKA → LOW |
| 30/10 | 10:21 | SELL | 22,989f | THAKAAN → TIKA → MAZBOOT → retest → THAKAAN → TIKA² → retest → PEHAL → THAKAAN → TIKA² → retest → PEHAL → THAKAAN → TOOTA → MAZBOOT |
| 30/10 | 13:06 | BUY | 23,121f | TIKA → MAZBOOT → retest → THAKAAN → DABAAV → PEHAL |
| 30/10 | 14:36 | BUY | 23,123f | PEHAL → THAKAAN |
| 02/11 | 09:32 | BUY | 23,338f | THAKAAN → TIKA → HIGH |
| 02/11 | 10:00 | BUY | 23,386f | DABAAV → THAKAAN → TIKA → MAZBOOT → retest → THAKAAN → DABAAV → TIKA² → retest → TIKA² → retest → TIKA² → MAZBOOT → HIGH |
| 02/11 | 10:57 | BUY | 23,399f | TIKA → retest → THAKAAN → PEHAL |
| 02/11 | 12:13 | BUY | 23,402f | PEHAL → TIKA → HIGH |
| 02/11 | 12:22 | BUY | 23,405f | PEHAL → TIKA → retest → PEHAL → THAKAAN → TOOTA → MAZBOOT → DHEELI |
| 02/11 | 14:05 | SELL | 23,309f | THAKAAN → TOOTA → MAZBOOT → DHEELI |
| 03/11 | 09:39 | BUY | 23,651f | THAKAAN → TIKA → HIGH |
| 03/11 | 09:53 | BUY | 23,659f | PEHAL → TIKA → MAZBOOT → retest → THAKAAN → TIKA² → MAZBOOT → HIGH |
| 03/11 | 11:04 | BUY | 23,686f | PEHAL → THAKAAN → TIKA → retest → TIKA² → MAZBOOT → HIGH |
| 03/11 | 12:10 | BUY | 23,707f | PEHAL → THAKAAN → TIKA → retest → TIKA² → retest → TIKA² → retest → TIKA² → MAZBOOT → HIGH |
| 03/11 | 14:17 | BUY | 23,746f | PEHAL → THAKAAN → TIKA → retest → PEHAL → THAKAAN → TIKA² → MAZBOOT → retest → PEHAL → THAKAAN → TIKA² |
| 04/11 | 09:31 | BUY | 23,945f | THAKAAN → TIKA → retest → THAKAAN → TIKA² → MAZBOOT → retest → TIKA² → HIGH |
| 04/11 | 10:24 | SELL | 23,861f | TIKA → LOW |
| 04/11 | 10:27 | SELL | 23,859f | TIKA → LOW |
| 04/11 | 10:32 | SELL | 23,854f | PEHAL → THAKAAN → TIKA → retest → TIKA² → retest → THAKAAN → TIKA² → LOW |
| 04/11 | 11:10 | SELL | 23,841f | THAKAAN → TIKA → MAZBOOT → LOW |
| 04/11 | 12:25 | SELL | 23,814f | PEHAL → THAKAAN → TIKA → retest → PEHAL → THAKAAN → TOOTA → MAZBOOT |
| 04/11 | 13:48 | BUY | 23,934f | TIKA → retest → THAKAAN → TIKA² → retest → TIKA² → retest → TIKA² → MAZBOOT → retest → PEHAL → TIKA² → MAZBOOT |
| 05/11 | 09:34 | SELL | 24,347f | DABAAV → TOOTA → MAZBOOT → DHEELI |
| 05/11 | 09:59 | BUY | 24,424f | TIKA → retest → THAKAAN → DABAAV |
| 06/11 | 09:32 | BUY | 24,510f | TIKA → HIGH |
| 06/11 | 09:38 | BUY | 24,527f | PEHAL → TIKA → MAZBOOT → HIGH |
| 06/11 | 10:44 | BUY | 24,638f | PEHAL → THAKAAN → TIKA → MAZBOOT → retest → PEHAL → THAKAAN → TIKA² → retest → TIKA² → retest → TIKA² → MAZBOOT → retest → PEHAL → TIKA² → retest → PEHAL → THAKAAN → TIKA² → retest → PEHAL → TIKA² → retest → PEHAL → TIKA² → retest → PEHAL → TIKA² → MAZBOOT |
| 06/11 | 13:01 | BUY | 24,681f | PEHAL → TIKA → retest → PEHAL → TIKA² → MAZBOOT → HIGH |
| 09/11 | 09:42 | SELL | 24,922f | PEHAL → THAKAAN → TOOTA → MAZBOOT → PALAT → PEHAL → TIKA → LOW |
| 09/11 | 10:48 | SELL | 24,897f | PEHAL → THAKAAN → TIKA → MAZBOOT → retest → PEHAL → THAKAAN → TOOTA → MAZBOOT |
| 09/11 | 11:43 | BUY | 24,999f | PEHAL → THAKAAN → TIKA → retest → PEHAL → THAKAAN → TOOTA → MAZBOOT → DHEELI → MAZBOOT → DHEELI |
| 09/11 | 13:19 | SELL | 24,899f | PEHAL → THAKAAN → TOOTA → MAZBOOT → DHEELI → MAZBOOT |
| 09/11 | 14:15 | BUY | 24,995f | DABAAV → TIKA → HIGH |
| 09/11 | 14:30 | BUY | 25,002f | PEHAL → TIKA → MAZBOOT → retest → TIKA² → MAZBOOT → retest → THAKAAN → TIKA² → MAZBOOT |

## The stories

**28/10 09:55 BUY pullback 22,687→22,661f** · VWAP 22,661f · leg extreme 22,730f · B 23 pts · 1-min bars · effort median 66 lots/pt
- `09:55` AAYA · sellers push into the zone at 22,687f
- `09:56` PEHAL · sellers +60 lots, effort 0.1× — price travels
- `10:06` **TOOTA** · accepted past 22,661f, 3 closes — the trend is broken — accepted under VWAP
- &nbsp;&nbsp;PHANSE · buyers 1,054 lots traded inside the zone, now wrong side · fut OI +900 lots since AAYA
- `10:07` PAKAD MAZBOOT · sellers 3-bar -103 (peak +0) · +36 from 22,661f, best +61
- `10:31` PAKAD DHEELI · sellers 3-bar -3 (peak +1,210) · +60 from 22,661f, best +94
- `10:55` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -45, +30m -71, +60m -31

**28/10 10:07 SELL pullback 22,632→22,659f** · VWAP 22,659f · leg extreme 22,600f · B 25 pts · 1-min bars · effort median 57 lots/pt
- `10:07` AAYA · buyers push into the zone at 22,632f
- `10:07` PEHAL · buyers +82 lots, effort 0.1× — price travels
- `10:15` **TIKA** · back below 22,632f by 52 (deepest 2 in)
- &nbsp;&nbsp;PHANSE · buyers 24 lots traded inside the zone, now wrong side · fut OI +844 lots since AAYA
- `10:16` **TREND LOW PAHUNCHA** · sellers reached 22,600f, the next reaction point (best +57)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +46, +30m +26, +60m -50

**28/10 10:16 SELL pullback 22,625→22,655f** · VWAP 22,655f · leg extreme 22,572f · B 21 pts · 1-min bars · effort median 52 lots/pt
- `10:16` AAYA · buyers push into the zone at 22,625f
- `10:16` **TIKA** · back below 22,625f by 48 (deepest 0 in)
- &nbsp;&nbsp;PHANSE · buyers 10 lots traded inside the zone, now wrong side · fut OI +0 lots since AAYA
- `10:19` **TREND LOW PAHUNCHA** · sellers reached 22,572f, the next reaction point (best +53)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -18, +30m -29, +60m -98

**28/10 10:38 SELL pullback 22,609→22,646f** · VWAP 22,646f · leg extreme 22,567f · B 18 pts · 1-min bars · effort median 46 lots/pt
- `10:38` AAYA · buyers push into the zone at 22,609f
- `10:38` PEHAL · buyers +90 lots, effort 0.4× — price travels
- `10:41` THAKAAN · buyers 3-bar +4 vs peak +152
- `11:03` **TOOTA** · accepted past 22,646f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 943 lots traded inside the zone, now wrong side · fut OI +610 lots since AAYA
- `11:04` PAKAD MAZBOOT · buyers 3-bar -49 (peak +0) · +20 from 22,646f, best +34
- `11:12` PAKAD DHEELI · buyers 3-bar +42 (peak +155) · +5 from 22,646f, best +34
- `11:16` PAKAD MAZBOOT · buyers 3-bar +90 (peak +155) · +30 from 22,646f, best +38
- `11:38` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -19, +30m -61, +60m -70

**28/10 11:28 BUY pullback 22,681→22,646f** · VWAP 22,646f · leg extreme 22,699f · B 15 pts · 1-min bars · effort median 34 lots/pt
- `11:28` AAYA · sellers push into the zone at 22,681f
- `11:28` PEHAL · sellers +5 lots, effort 0.2× — price travels
- `11:36` **TIKA** · back above 22,681f by 16 (deepest 7 in)
- &nbsp;&nbsp;PHANSE · sellers 192 lots traded inside the zone, now wrong side · fut OI -170 lots since AAYA
- `11:38` PHIR AAYA · retest of 22,681f (best was +17)
- `11:40` PEHAL · sellers +1 lots, effort 0.3× — price travels
- `11:57` **TIKA again** · retest 1: sellers 145 lots vs 152 first — as strong, still held
- `11:58` **TREND HIGH PAHUNCHA** · buyers reached 22,699f, the next reaction point (best +31)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +5, +30m +32, +60m +35

**28/10 12:17 BUY pullback 22,690→22,652f** · VWAP 22,652f · leg extreme 22,746f · B 14 pts · 1-min bars · effort median 28 lots/pt
- `12:17` AAYA · sellers push into the zone at 22,690f
- `12:17` PEHAL · sellers +21 lots, effort 0.3× — price travels
- `12:17` **TIKA** · back above 22,690f by 17 (deepest 0 in)
- &nbsp;&nbsp;PHANSE · sellers 3 lots traded inside the zone, now wrong side · fut OI +0 lots since AAYA
- `12:18` PAKAD MAZBOOT · buyers 3-bar +40 (peak +40) · +27 from 22,690f, best +32
- `12:39` **TREND HIGH PAHUNCHA** · buyers reached 22,746f, the next reaction point (best +58)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +9, +30m +74, +60m +95

**28/10 13:25 BUY pullback 22,760→22,688f** · VWAP 22,688f · leg extreme 22,876f · B 13 pts · 1-min bars · effort median 27 lots/pt
- `13:25` AAYA · sellers push into the zone at 22,760f
- `13:26` **TIKA** · back above 22,760f by 20 (deepest 5 in)
- &nbsp;&nbsp;PHANSE · sellers 60 lots traded inside the zone, now wrong side · fut OI +34 lots since AAYA
- `13:27` PAKAD MAZBOOT · buyers 3-bar +251 (peak +251) · +57 from 22,760f, best +57
- `13:52` PAKAD DHEELI · buyers 3-bar +20 (peak +251) · +50 from 22,760f, best +80
- `14:24` PHIR AAYA · retest of 22,760f (best was +80)
- `14:25` PEHAL · sellers +17 lots, effort 0.2× — price travels
- `14:25` **TIKA again** · retest 1: sellers 59 lots vs 0 first — a BIGGER attack, still held — absorbed
- `14:25` 60 min · story still open (HELD)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +53, +30m +54, +60m +26

**29/10 09:35 BUY pullback 22,809→22,785f** · VWAP 22,785f · leg extreme 22,820f · B 12 pts · 1-min bars · effort median 20 lots/pt
- `09:35` AAYA · sellers push into the zone at 22,809f
- `09:37` **TIKA** · back above 22,809f by 15 (deepest 8 in)
- &nbsp;&nbsp;PHANSE · sellers 34 lots traded inside the zone, now wrong side · fut OI +292 lots since AAYA
- `09:38` **TREND HIGH PAHUNCHA** · buyers reached 22,820f, the next reaction point (best +15)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -3, +30m +33, +60m +130

**29/10 09:38 BUY pullback 22,813→22,789f** · VWAP 22,789f · leg extreme 22,824f · B 12 pts · 1-min bars · effort median 20 lots/pt
- `09:38` AAYA · sellers push into the zone at 22,813f
- `09:39` **TIKA** · back above 22,813f by 26 (deepest 2 in)
- &nbsp;&nbsp;PHANSE · sellers 1 lots traded inside the zone, now wrong side · fut OI +63 lots since AAYA
- `09:40` **TREND HIGH PAHUNCHA** · buyers reached 22,824f, the next reaction point (best +25)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +18, +30m +56, +60m +116

**29/10 09:42 BUY pullback 22,821→22,795f** · VWAP 22,795f · leg extreme 22,842f · B 12 pts · 1-min bars · effort median 19 lots/pt
- `09:42` AAYA · sellers push into the zone at 22,821f
- `09:42` PEHAL · sellers +55 lots, effort 0.3× — price travels
- `09:48` THAKAAN · sellers 3-bar +36 vs peak +142
- `09:53` **TIKA** · back above 22,821f by 21 (deepest 33 in)
- &nbsp;&nbsp;PHANSE · sellers 601 lots traded inside the zone, now wrong side · fut OI +26 lots since AAYA
- `09:54` **TREND HIGH PAHUNCHA** · buyers reached 22,842f, the next reaction point (best +28)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +20, +30m +69, +60m +150

**29/10 09:57 BUY pullback 22,825→22,799f** · VWAP 22,799f · leg extreme 22,850f · B 12 pts · 1-min bars · effort median 19 lots/pt
- `09:57` AAYA · sellers push into the zone at 22,825f
- `09:57` PEHAL · sellers +43 lots, effort 0.2× — price travels
- `10:00` **TIKA** · back above 22,825f by 18 (deepest 13 in)
- &nbsp;&nbsp;PHANSE · sellers 64 lots traded inside the zone, now wrong side · fut OI -9 lots since AAYA
- `10:03` **TREND HIGH PAHUNCHA** · buyers reached 22,850f, the next reaction point (best +25)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +49, +30m +105, +60m +96

**29/10 10:04 BUY pullback 22,829→22,802f** · VWAP 22,802f · leg extreme 22,850f · B 11 pts · 1-min bars · effort median 19 lots/pt
- `10:04` AAYA · sellers push into the zone at 22,829f
- `10:05` **TIKA** · back above 22,829f by 22 (deepest 4 in)
- &nbsp;&nbsp;PHANSE · sellers 17 lots traded inside the zone, now wrong side · fut OI -34 lots since AAYA
- `10:06` **TREND HIGH PAHUNCHA** · buyers reached 22,850f, the next reaction point (best +26)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +54, +30m +123, +60m +74

**29/10 10:51 BUY pullback 22,937→22,871f** · VWAP 22,871f · leg extreme 22,965f · B 11 pts · 1-min bars · effort median 19 lots/pt
- `10:51` AAYA · sellers push into the zone at 22,937f
- `10:51` PEHAL · sellers +132 lots, effort 0.5× — price travels
- `10:56` DABAAV · sellers +371 lots, effort 2.6× for 16 pts — absorbed
- `11:00` THAKAAN · sellers 3-bar +167 vs peak +382
- &nbsp;&nbsp;… 2 more absorbed / fading waves in this visit
- `11:51` 60 min · story still open (FIGHT)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -16, +30m -12, +60m +3

**29/10 13:37 BUY pullback 22,950→22,893f** · VWAP 22,893f · leg extreme 22,965f · B 12 pts · 1-min bars · effort median 16 lots/pt
- `13:37` AAYA · sellers push into the zone at 22,950f
- `13:47` THAKAAN · sellers 3-bar +29 vs peak +69
- `13:52` **TIKA** · back above 22,950f by 12 (deepest 13 in)
- &nbsp;&nbsp;PHANSE · sellers 331 lots traded inside the zone, now wrong side · fut OI -202 lots since AAYA
- `13:53` **TREND HIGH PAHUNCHA** · buyers reached 22,965f, the next reaction point (best +19)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +15, +30m +34, +60m +101

**30/10 09:32 BUY pullback 23,023→23,010f** · VWAP 23,010f · leg extreme 23,048f · B 10 pts · 1-min bars · effort median 22 lots/pt
- `09:32` AAYA · sellers push into the zone at 23,023f
- `09:32` PEHAL · sellers +63 lots, effort 0.3× — price travels
- `09:33` **TIKA** · back above 23,023f by 15 (deepest 3 in)
- &nbsp;&nbsp;PHANSE · sellers 25 lots traded inside the zone, now wrong side · fut OI +19 lots since AAYA
- `09:34` **TREND HIGH PAHUNCHA** · buyers reached 23,048f, the next reaction point (best +27)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -7, +30m -7, +60m -67

**30/10 09:39 BUY pullback 23,032→23,015f** · VWAP 23,015f · leg extreme 23,064f · B 10 pts · 1-min bars · effort median 23 lots/pt
- `09:39` AAYA · sellers push into the zone at 23,032f
- `09:39` PEHAL · sellers +34 lots, effort 0.3× — price travels
- `09:40` **TIKA** · back above 23,032f by 13 (deepest 2 in)
- &nbsp;&nbsp;PHANSE · sellers 29 lots traded inside the zone, now wrong side · fut OI +55 lots since AAYA
- `09:43` PHIR AAYA · retest of 23,032f (best was +22)
- `09:44` PEHAL · sellers +100 lots, effort 0.4× — price travels
- `09:46` THAKAAN · sellers 3-bar +19 vs peak +100
- `09:50` **TIKA again** · retest 1: sellers 155 lots vs 34 first — a BIGGER attack, still held — absorbed
- `09:51` **TREND HIGH PAHUNCHA** · buyers reached 23,064f, the next reaction point (best +45)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +2, +30m -32, +60m -53

**30/10 09:54 BUY pullback 23,042→23,021f** · VWAP 23,021f · leg extreme 23,080f · B 10 pts · 1-min bars · effort median 23 lots/pt
- `09:54` AAYA · sellers push into the zone at 23,042f
- `09:54` PEHAL · sellers +27 lots, effort 0.2× — price travels
- `09:59` THAKAAN · sellers 3-bar -10 vs peak +149
- `10:07` **TOOTA** · accepted past 23,021f, 3 closes — the trend is broken — accepted under VWAP
- &nbsp;&nbsp;PHANSE · buyers 524 lots traded inside the zone, now wrong side · fut OI +276 lots since AAYA
- `10:08` PAKAD MAZBOOT · sellers 3-bar +174 (peak +174) · +31 from 23,021f, best +41
- `10:27` PAKAD DHEELI · sellers 3-bar -63 (peak +402) · +45 from 23,021f, best +66
- `10:54` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -34, +30m -67, +60m -18

**30/10 10:14 SELL pullback 22,998→23,019f** · VWAP 23,019f · leg extreme 22,980f · B 11 pts · 1-min bars · effort median 22 lots/pt
- `10:14` AAYA · buyers push into the zone at 22,998f
- `10:14` **TIKA** · back below 22,998f by 14 (deepest 0 in)
- &nbsp;&nbsp;PHANSE · buyers 28 lots traded inside the zone, now wrong side · fut OI +0 lots since AAYA
- `10:15` **TREND LOW PAHUNCHA** · sellers reached 22,980f, the next reaction point (best +27)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +8, +30m -21, +60m -66

**30/10 10:21 SELL pullback 22,989→23,014f** · VWAP 23,014f · leg extreme 22,955f · B 10 pts · 1-min bars · effort median 21 lots/pt
- `10:21` AAYA · buyers push into the zone at 22,989f
- `10:22` THAKAAN · buyers 3-bar +40 vs peak +85
- `10:24` **TIKA** · back below 22,989f by 24 (deepest 9 in)
- &nbsp;&nbsp;PHANSE · buyers 132 lots traded inside the zone, now wrong side · fut OI -6 lots since AAYA
- `10:25` PAKAD MAZBOOT · sellers 3-bar +64 (peak +64) · +24 from 22,989f, best +29
- `10:36` PHIR AAYA · retest of 22,989f (best was +29)
- `10:39` THAKAAN · buyers 3-bar -25 vs peak +134
- `10:39` **TIKA again** · retest 1: buyers 134 lots vs 150 first — as strong, still held
- `10:40` PHIR AAYA · retest of 22,989f (best was +12)
- `10:42` PEHAL · buyers +3 lots, effort 0.3× — price travels
- `10:46` THAKAAN · buyers 3-bar -8 vs peak +119
- `10:49` **TIKA again** · retest 2: buyers 131 lots vs 150 first — as strong, still held
- `10:51` PHIR AAYA · retest of 22,989f (best was +17)
- `10:52` PEHAL · buyers +54 lots, effort 0.2× — price travels
- `10:59` THAKAAN · buyers 3-bar -5 vs peak +153
- `11:06` **TOOTA** · accepted past 23,014f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 633 lots traded inside the zone, now wrong side · fut OI -437 lots since AAYA
- `11:07` PAKAD MAZBOOT · buyers 3-bar +301 (peak +315) · +37 from 23,014f, best +41
- `11:21` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +4, +30m -1, +60m -86

**30/10 13:06 BUY pullback 23,121→23,060f** · VWAP 23,060f · leg extreme 23,173f · B 9 pts · 1-min bars · effort median 20 lots/pt
- `13:06` AAYA · sellers push into the zone at 23,121f
- `13:08` **TIKA** · back above 23,121f by 10 (deepest 7 in)
- &nbsp;&nbsp;PHANSE · sellers 150 lots traded inside the zone, now wrong side · fut OI -38 lots since AAYA
- `13:09` PAKAD MAZBOOT · buyers 3-bar +6 (peak +6) · +11 from 23,121f, best +20
- `13:16` PHIR AAYA · retest of 23,121f (best was +20)
- `13:19` THAKAAN · sellers 3-bar -14 vs peak +107
- `13:42` DABAAV · sellers +2,240 lots, effort 3.8× for 36 pts — absorbed
- `13:56` PEHAL · sellers +126 lots, effort 0.5× — price travels
- &nbsp;&nbsp;… 2 more absorbed / fading waves in this visit
- `14:06` 60 min · story still open (FIGHT)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +9, +30m -29, +60m -57

**30/10 14:36 BUY pullback 23,123→23,066f** · VWAP 23,066f · leg extreme 23,133f · B 10 pts · 1-min bars · effort median 20 lots/pt
- `14:36` AAYA · sellers push into the zone at 23,123f
- `14:36` PEHAL · sellers +13 lots, effort 0.2× — price travels
- `14:50` THAKAAN · sellers 3-bar +17 vs peak +69
- &nbsp;&nbsp;… 2 more absorbed / fading waves in this visit
- `15:36` 60 min · story still open (FIGHT)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -30, +30m -18, +60m -18

**02/11 09:32 BUY pullback 23,338→23,320f** · VWAP 23,320f · leg extreme 23,351f · B 9 pts · 1-min bars · effort median 18 lots/pt
- `09:32` AAYA · sellers push into the zone at 23,338f
- `09:34` THAKAAN · sellers 3-bar -87 vs peak +62
- `09:34` **TIKA** · back above 23,338f by 16 (deepest 5 in)
- &nbsp;&nbsp;PHANSE · sellers 122 lots traded inside the zone, now wrong side · fut OI -254 lots since AAYA
- `09:35` **TREND HIGH PAHUNCHA** · buyers reached 23,351f, the next reaction point (best +23)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +66, +30m +37, +60m +60

**02/11 10:00 BUY pullback 23,386→23,349f** · VWAP 23,349f · leg extreme 23,416f · B 9 pts · 1-min bars · effort median 19 lots/pt
- `10:00` AAYA · sellers push into the zone at 23,386f
- `10:00` DABAAV · sellers +143 lots, effort 2.1× for 13 pts — absorbed
- `10:06` THAKAAN · sellers 3-bar -53 vs peak +364
- `10:10` **TIKA** · back above 23,386f by 9 (deepest 20 in)
- &nbsp;&nbsp;PHANSE · sellers 771 lots traded inside the zone, now wrong side · fut OI -592 lots since AAYA
- `10:11` PAKAD MAZBOOT · buyers 3-bar +35 (peak +35) · +9 from 23,386f, best +14
- `10:17` PHIR AAYA · retest of 23,386f (best was +14)
- `10:22` THAKAAN · sellers 3-bar +74 vs peak +157
- `10:23` DABAAV · sellers +68 lots, effort 2.0× for 13 pts — absorbed
- &nbsp;&nbsp;… 1 more absorbed / fading waves in this visit
- `10:24` **TIKA again** · retest 1: sellers 237 lots vs 384 first — as strong, still held
- `10:25` PHIR AAYA · retest of 23,386f (best was +13)
- `10:26` **TIKA again** · retest 2: sellers 0 lots vs 384 first — THAKE HUE — the retest attack faded
- `10:28` PHIR AAYA · retest of 23,386f (best was +24)
- `10:30` **TIKA again** · retest 3: sellers 21 lots vs 384 first — THAKE HUE — the retest attack faded
- `10:31` PAKAD MAZBOOT · buyers 3-bar +92 (peak +92) · +15 from 23,386f, best +24
- `10:54` **TREND HIGH PAHUNCHA** · buyers reached 23,416f, the next reaction point (best +40)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +10, +30m +12, +60m +9

**02/11 10:57 BUY pullback 23,399→23,360f** · VWAP 23,360f · leg extreme 23,426f · B 9 pts · 1-min bars · effort median 24 lots/pt
- `10:57` AAYA · sellers push into the zone at 23,399f
- `10:57` **TIKA** · back above 23,399f by 9 (deepest 2 in)
- &nbsp;&nbsp;PHANSE · sellers 54 lots traded inside the zone, now wrong side · fut OI +0 lots since AAYA
- `10:58` PHIR AAYA · retest of 23,399f (best was +10)
- `11:11` THAKAAN · sellers 3-bar -11 vs peak +56
- `11:14` PEHAL · sellers +9 lots, effort 0.5× — price travels
- &nbsp;&nbsp;… 7 more absorbed / fading waves in this visit
- `11:57` 60 min · story still open (FIGHT)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -1, +30m -23, +60m -47

**02/11 12:13 BUY pullback 23,402→23,365f** · VWAP 23,365f · leg extreme 23,419f · B 9 pts · 1-min bars · effort median 21 lots/pt
- `12:13` AAYA · sellers push into the zone at 23,402f
- `12:13` PEHAL · sellers +27 lots, effort 0.2× — price travels
- `12:16` **TIKA** · back above 23,402f by 17 (deepest 10 in)
- &nbsp;&nbsp;PHANSE · sellers 62 lots traded inside the zone, now wrong side · fut OI +146 lots since AAYA
- `12:18` **TREND HIGH PAHUNCHA** · buyers reached 23,419f, the next reaction point (best +23)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +12, +30m -42, +60m -120

**02/11 12:22 BUY pullback 23,405→23,367f** · VWAP 23,367f · leg extreme 23,425f · B 9 pts · 1-min bars · effort median 20 lots/pt
- `12:22` AAYA · sellers push into the zone at 23,405f
- `12:22` PEHAL · sellers +5 lots, effort 0.1× — price travels
- `12:22` **TIKA** · back above 23,405f by 9 (deepest 1 in)
- &nbsp;&nbsp;PHANSE · sellers 5 lots traded inside the zone, now wrong side · fut OI +0 lots since AAYA
- `12:23` PHIR AAYA · retest of 23,405f (best was +3)
- `12:24` PEHAL · sellers +7 lots, effort 0.2× — price travels
- `12:36` THAKAAN · sellers 3-bar -4 vs peak +241
- `12:54` **TOOTA** · accepted past 23,367f, 3 closes — the trend is broken — accepted under VWAP
- &nbsp;&nbsp;PHANSE · buyers 358 lots traded inside the zone, now wrong side · fut OI +35 lots since AAYA
- `12:55` PAKAD MAZBOOT · sellers 3-bar +310 (peak +357) · +7 from 23,367f, best +40
- `13:19` PAKAD DHEELI · sellers 3-bar -83 (peak +458) · +65 from 23,367f, best +107
- `13:22` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -34, +30m -57, +60m -114

**02/11 14:05 SELL pullback 23,309→23,354f** · VWAP 23,354f · leg extreme 23,251f · B 10 pts · 1-min bars · effort median 20 lots/pt
- `14:05` AAYA · buyers push into the zone at 23,309f
- `14:19` THAKAAN · buyers 3-bar +1 vs peak +137
- `14:44` **TOOTA** · accepted past 23,354f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 1,007 lots traded inside the zone, now wrong side · fut OI -73 lots since AAYA
- `14:45` PAKAD MAZBOOT · buyers 3-bar +120 (peak +124) · +26 from 23,354f, best +36
- `15:01` PAKAD DHEELI · buyers 3-bar +93 (peak +234) · +3 from 23,354f, best +36
- `15:05` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -26, +30m -45, +60m -47

**03/11 09:39 BUY pullback 23,651→23,612f** · VWAP 23,612f · leg extreme 23,675f · B 10 pts · 1-min bars · effort median 23 lots/pt
- `09:39` AAYA · sellers push into the zone at 23,651f
- `09:45` THAKAAN · sellers 3-bar +50 vs peak +168
- `09:46` **TIKA** · back above 23,651f by 16 (deepest 15 in)
- &nbsp;&nbsp;PHANSE · sellers 681 lots traded inside the zone, now wrong side · fut OI -276 lots since AAYA
- `09:48` **TREND HIGH PAHUNCHA** · buyers reached 23,675f, the next reaction point (best +28)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +14, +30m -11, +60m +46

**03/11 09:53 BUY pullback 23,659→23,619f** · VWAP 23,619f · leg extreme 23,680f · B 10 pts · 1-min bars · effort median 23 lots/pt
- `09:53` AAYA · sellers push into the zone at 23,659f
- `09:53` PEHAL · sellers +38 lots, effort 0.2× — price travels
- `09:57` **TIKA** · back above 23,659f by 10 (deepest 6 in)
- &nbsp;&nbsp;PHANSE · sellers 86 lots traded inside the zone, now wrong side · fut OI -297 lots since AAYA
- `09:58` PAKAD MAZBOOT · buyers 3-bar -53 (peak +19) · +13 from 23,659f, best +16
- `10:01` PHIR AAYA · retest of 23,659f (best was +16)
- `10:05` THAKAAN · sellers 3-bar +134 vs peak +272
- `10:15` **TIKA again** · retest 1: sellers 403 lots vs 45 first — a BIGGER attack, still held — absorbed
- `10:16` PAKAD MAZBOOT · buyers 3-bar +178 (peak +178) · +5 from 23,659f, best +20
- `10:26` **TREND HIGH PAHUNCHA** · buyers reached 23,680f, the next reaction point (best +21)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -12, +30m +8, +60m +34

**03/11 11:04 BUY pullback 23,686→23,641f** · VWAP 23,641f · leg extreme 23,715f · B 10 pts · 1-min bars · effort median 24 lots/pt
- `11:04` AAYA · sellers push into the zone at 23,686f
- `11:04` PEHAL · sellers +80 lots, effort 0.3× — price travels
- `11:07` THAKAAN · sellers 3-bar +47 vs peak +162
- `11:25` **TIKA** · back above 23,686f by 14 (deepest 25 in)
- &nbsp;&nbsp;PHANSE · sellers 949 lots traded inside the zone, now wrong side · fut OI -316 lots since AAYA
- `11:28` PHIR AAYA · retest of 23,686f (best was +14)
- `11:36` **TIKA again** · retest 1: sellers 20 lots vs 576 first — THAKE HUE — the retest attack faded
- `11:37` PAKAD MAZBOOT · buyers 3-bar +93 (peak +93) · +14 from 23,686f, best +19
- `11:46` **TREND HIGH PAHUNCHA** · buyers reached 23,715f, the next reaction point (best +36)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +8, +30m +1, +60m +63

**03/11 12:10 BUY pullback 23,707→23,657f** · VWAP 23,657f · leg extreme 23,747f · B 10 pts · 1-min bars · effort median 24 lots/pt
- `12:10` AAYA · sellers push into the zone at 23,707f
- `12:10` PEHAL · sellers +257 lots, effort 0.4× — price travels
- `12:13` THAKAAN · sellers 3-bar -51 vs peak +284
- `12:27` **TIKA** · back above 23,707f by 11 (deepest 27 in)
- &nbsp;&nbsp;PHANSE · sellers 1,005 lots traded inside the zone, now wrong side · fut OI -840 lots since AAYA
- `12:28` PHIR AAYA · retest of 23,707f (best was +11)
- `12:31` **TIKA again** · retest 1: sellers 4 lots vs 469 first — THAKE HUE — the retest attack faded
- `12:32` PHIR AAYA · retest of 23,707f (best was +15)
- `12:33` **TIKA again** · retest 2: sellers 0 lots vs 469 first — THAKE HUE — the retest attack faded
- `12:34` PHIR AAYA · retest of 23,707f (best was +12)
- `12:53` **TIKA again** · retest 3: sellers 31 lots vs 469 first — THAKE HUE — the retest attack faded
- `12:54` PAKAD MAZBOOT · buyers 3-bar +132 (peak +135) · +20 from 23,707f, best +21
- `13:08` **TREND HIGH PAHUNCHA** · buyers reached 23,747f, the next reaction point (best +42)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +1, +30m +6, +60m +49

**03/11 14:17 BUY pullback 23,746→23,684f** · VWAP 23,684f · leg extreme 23,800f · B 10 pts · 1-min bars · effort median 32 lots/pt
- `14:17` AAYA · sellers push into the zone at 23,746f
- `14:17` PEHAL · sellers +75 lots, effort 0.3× — price travels
- `14:21` THAKAAN · sellers 3-bar -42 vs peak +143
- `14:22` **TIKA** · back above 23,746f by 10 (deepest 16 in)
- &nbsp;&nbsp;PHANSE · sellers 329 lots traded inside the zone, now wrong side · fut OI -29 lots since AAYA
- `14:23` PHIR AAYA · retest of 23,746f (best was +9)
- `14:24` PEHAL · sellers +102 lots, effort 0.4× — price travels
- `14:30` THAKAAN · sellers 3-bar +8 vs peak +178
- `14:36` **TIKA again** · retest 1: sellers 337 lots vs 191 first — a BIGGER attack, still held — absorbed
- `14:37` PAKAD MAZBOOT · buyers 3-bar +200 (peak +200) · +24 from 23,746f, best +31
- `14:47` PHIR AAYA · retest of 23,746f (best was +31)
- `14:48` PEHAL · sellers +41 lots, effort 0.3× — price travels
- `14:56` THAKAAN · sellers 3-bar +96 vs peak +198
- `15:17` **TIKA again** · retest 2: sellers 418 lots vs 191 first — a BIGGER attack, still held — absorbed
- `15:17` 60 min · story still open (HELD)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -2, +30m -1, +60m +19

**04/11 09:31 BUY pullback 23,945→23,891f** · VWAP 23,891f · leg extreme 23,970f · B 9 pts · 1-min bars · effort median 32 lots/pt
- `09:31` AAYA · sellers push into the zone at 23,945f
- `09:32` THAKAAN · sellers 3-bar +5 vs peak +111
- `09:33` **TIKA** · back above 23,945f by 13 (deepest 13 in)
- &nbsp;&nbsp;PHANSE · sellers 299 lots traded inside the zone, now wrong side · fut OI +41 lots since AAYA
- `09:35` PHIR AAYA · retest of 23,945f (best was +20)
- `09:41` THAKAAN · sellers 3-bar +94 vs peak +216
- `09:48` **TIKA again** · retest 1: sellers 474 lots vs 111 first — a BIGGER attack, still held — absorbed
- `09:49` PAKAD MAZBOOT · buyers 3-bar -101 (peak +0) · +12 from 23,945f, best +21
- `09:52` PHIR AAYA · retest of 23,945f (best was +21)
- `09:53` **TIKA again** · retest 2: sellers 2 lots vs 111 first — THAKE HUE — the retest attack faded
- `09:54` **TREND HIGH PAHUNCHA** · buyers reached 23,970f, the next reaction point (best +25)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +0, +30m -22, +60m -103

**04/11 10:24 SELL pullback 23,861→23,908f** · VWAP 23,908f · leg extreme 23,845f · B 10 pts · 1-min bars · effort median 31 lots/pt
- `10:24` AAYA · buyers push into the zone at 23,861f
- `10:25` **TIKA** · back below 23,861f by 19 (deepest 5 in)
- &nbsp;&nbsp;PHANSE · buyers 90 lots traded inside the zone, now wrong side · fut OI +100 lots since AAYA
- `10:26` **TREND LOW PAHUNCHA** · sellers reached 23,845f, the next reaction point (best +26)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -12, +30m -13, +60m -14

**04/11 10:27 SELL pullback 23,859→23,906f** · VWAP 23,906f · leg extreme 23,836f · B 10 pts · 1-min bars · effort median 30 lots/pt
- `10:27` AAYA · buyers push into the zone at 23,859f
- `10:28` **TIKA** · back below 23,859f by 19 (deepest 11 in)
- &nbsp;&nbsp;PHANSE · buyers 59 lots traded inside the zone, now wrong side · fut OI +97 lots since AAYA
- `10:29` **TREND LOW PAHUNCHA** · sellers reached 23,836f, the next reaction point (best +38)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +17, +30m +15, +60m +5

**04/11 10:32 SELL pullback 23,854→23,902f** · VWAP 23,902f · leg extreme 23,818f · B 10 pts · 1-min bars · effort median 29 lots/pt
- `10:32` AAYA · buyers push into the zone at 23,854f
- `10:32` PEHAL · buyers +65 lots, effort 0.3× — price travels
- `10:35` THAKAAN · buyers 3-bar -36 vs peak +76
- `10:36` **TIKA** · back below 23,854f by 14 (deepest 26 in)
- &nbsp;&nbsp;PHANSE · buyers 324 lots traded inside the zone, now wrong side · fut OI jump bigger than volume since AAYA (a publication step, not positioning)
- `10:38` PHIR AAYA · retest of 23,854f (best was +14)
- `10:43` **TIKA again** · retest 1: buyers 25 lots vs 76 first — THAKE HUE — the retest attack faded
- `10:45` PHIR AAYA · retest of 23,854f (best was +28)
- `10:52` THAKAAN · buyers 3-bar -92 vs peak +198
- `10:58` **TIKA again** · retest 2: buyers 267 lots vs 76 first — a BIGGER attack, still held — absorbed
- `11:01` **TREND LOW PAHUNCHA** · sellers reached 23,818f, the next reaction point (best +45)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -17, +30m +52, +60m +25

**04/11 11:10 SELL pullback 23,841→23,892f** · VWAP 23,892f · leg extreme 23,790f · B 10 pts · 1-min bars · effort median 29 lots/pt
- `11:10` AAYA · buyers push into the zone at 23,841f
- `11:15` THAKAAN · buyers 3-bar -78 vs peak +189
- `11:34` **TIKA** · back below 23,841f by 25 (deepest 48 in)
- &nbsp;&nbsp;PHANSE · buyers 1,276 lots traded inside the zone, now wrong side · fut OI +1,250 lots since AAYA
- `11:35` PAKAD MAZBOOT · sellers 3-bar +250 (peak +262) · +24 from 23,841f, best +47
- `11:50` **TREND LOW PAHUNCHA** · sellers reached 23,790f, the next reaction point (best +51)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -16, +30m +22, +60m +53

**04/11 12:25 SELL pullback 23,814→23,872f** · VWAP 23,872f · leg extreme 23,751f · B 10 pts · 1-min bars · effort median 29 lots/pt
- `12:25` AAYA · buyers push into the zone at 23,814f
- `12:25` PEHAL · buyers +61 lots, effort 0.2× — price travels
- `12:29` THAKAAN · buyers 3-bar -122 vs peak +213
- `12:33` **TIKA** · back below 23,814f by 12 (deepest 43 in)
- &nbsp;&nbsp;PHANSE · buyers 622 lots traded inside the zone, now wrong side · fut OI -137 lots since AAYA
- `12:34` PHIR AAYA · retest of 23,814f (best was +12)
- `12:35` PEHAL · buyers +50 lots, effort 0.1× — price travels
- `12:45` THAKAAN · buyers 3-bar +1 vs peak +180
- `13:19` **TOOTA** · accepted past 23,872f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 1,819 lots traded inside the zone, now wrong side · fut OI +165 lots since AAYA
- `13:20` PAKAD MAZBOOT · buyers 3-bar +51 (peak +51) · +25 from 23,872f, best +26
- `13:25` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -32, +30m -21, +60m -80

**04/11 13:48 BUY pullback 23,934→23,877f** · VWAP 23,877f · leg extreme 23,974f · B 11 pts · 1-min bars · effort median 26 lots/pt
- `13:48` AAYA · sellers push into the zone at 23,934f
- `13:58` **TIKA** · back above 23,934f by 16 (deepest 10 in)
- &nbsp;&nbsp;PHANSE · sellers 382 lots traded inside the zone, now wrong side · fut OI -173 lots since AAYA
- `14:00` PHIR AAYA · retest of 23,934f (best was +16)
- `14:06` THAKAAN · sellers 3-bar +132 vs peak +568
- `14:17` **TIKA again** · retest 1: sellers 978 lots vs 157 first — a BIGGER attack, still held — absorbed
- `14:20` PHIR AAYA · retest of 23,934f (best was +18)
- `14:21` **TIKA again** · retest 2: sellers 4 lots vs 157 first — THAKE HUE — the retest attack faded
- `14:22` PHIR AAYA · retest of 23,934f (best was +15)
- `14:24` **TIKA again** · retest 3: sellers 0 lots vs 157 first — THAKE HUE — the retest attack faded
- `14:25` PAKAD MAZBOOT · buyers 3-bar +153 (peak +153) · +30 from 23,934f, best +31
- `14:32` PHIR AAYA · retest of 23,934f (best was +31)
- `14:33` PEHAL · sellers +13 lots, effort 0.3× — price travels
- `14:35` **TIKA again** · retest 4: sellers 15 lots vs 157 first — THAKE HUE — the retest attack faded
- `14:36` PAKAD MAZBOOT · buyers 3-bar +52 (peak +52) · +25 from 23,934f, best +26
- `14:48` 60 min · story still open (HELD)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -21, +30m +16, +60m +46

**05/11 09:34 SELL pullback 24,347→24,362f** · VWAP 24,362f · leg extreme 24,330f · B 11 pts · 1-min bars · effort median 26 lots/pt
- `09:34` AAYA · buyers push into the zone at 24,347f
- `09:39` DABAAV · buyers +562 lots, effort 2.1× for 50 pts — absorbed
- `09:39` **TOOTA** · accepted past 24,362f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 1,212 lots traded inside the zone, now wrong side · fut OI -454 lots since AAYA
- `09:40` PAKAD MAZBOOT · buyers 3-bar +1,147 (peak +1,147) · +50 from 24,362f, best +52
- `10:01` PAKAD DHEELI · buyers 3-bar -306 (peak +1,147) · +56 from 24,362f, best +108
- `10:34` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -102, +30m -78, +60m -64

**05/11 09:59 BUY pullback 24,424→24,387f** · VWAP 24,387f · leg extreme 24,470f · B 12 pts · 1-min bars · effort median 27 lots/pt
- `09:59` AAYA · sellers push into the zone at 24,424f
- `10:00` **TIKA** · back above 24,424f by 12 (deepest 1 in)
- &nbsp;&nbsp;PHANSE · sellers 74 lots traded inside the zone, now wrong side · fut OI +122 lots since AAYA
- `10:02` PHIR AAYA · retest of 24,424f (best was +13)
- `10:04` THAKAAN · sellers 3-bar +22 vs peak +218
- `10:05` DABAAV · sellers +74 lots, effort 2.2× for 22 pts — absorbed
- &nbsp;&nbsp;… 5 more absorbed / fading waves in this visit
- `10:59` 60 min · story still open (FIGHT)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -36, +30m -5, +60m -15

**06/11 09:32 BUY pullback 24,510→24,469f** · VWAP 24,469f · leg extreme 24,530f · B 9 pts · 1-min bars · effort median 41 lots/pt
- `09:32` AAYA · sellers push into the zone at 24,510f
- `09:32` **TIKA** · back above 24,510f by 17 (deepest 11 in)
- &nbsp;&nbsp;PHANSE · sellers 658 lots traded inside the zone, now wrong side · fut OI +0 lots since AAYA
- `09:33` **TREND HIGH PAHUNCHA** · buyers reached 24,530f, the next reaction point (best +40)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +96, +30m +103, +60m +173

**06/11 09:38 BUY pullback 24,527→24,480f** · VWAP 24,480f · leg extreme 24,588f · B 9 pts · 1-min bars · effort median 39 lots/pt
- `09:38` AAYA · sellers push into the zone at 24,527f
- `09:38` PEHAL · sellers +89 lots, effort 0.2× — price travels
- `09:39` **TIKA** · back above 24,527f by 21 (deepest 6 in)
- &nbsp;&nbsp;PHANSE · sellers 104 lots traded inside the zone, now wrong side · fut OI +35 lots since AAYA
- `09:40` PAKAD MAZBOOT · buyers 3-bar +99 (peak +99) · +46 from 24,527f, best +48
- `09:44` **TREND HIGH PAHUNCHA** · buyers reached 24,588f, the next reaction point (best +61)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +148, +30m +119, +60m +145

**06/11 10:44 BUY pullback 24,638→24,544f** · VWAP 24,544f · leg extreme 24,731f · B 9 pts · 1-min bars · effort median 35 lots/pt
- `10:44` AAYA · sellers push into the zone at 24,638f
- `10:44` PEHAL · sellers +197 lots, effort 0.5× — price travels
- `10:47` THAKAAN · sellers 3-bar +190 vs peak +438
- `10:47` **TIKA** · back above 24,638f by 27 (deepest 22 in)
- &nbsp;&nbsp;PHANSE · sellers 389 lots traded inside the zone, now wrong side · fut OI -26 lots since AAYA
- `10:48` PAKAD MAZBOOT · buyers 3-bar -42 (peak +25) · +5 from 24,638f, best +33
- `10:51` PHIR AAYA · retest of 24,638f (best was +33)
- `10:52` PEHAL · sellers +41 lots, effort 0.3× — price travels
- `10:57` THAKAAN · sellers 3-bar +32 vs peak +190
- &nbsp;&nbsp;… 1 more absorbed / fading waves in this visit
- `11:04` **TIKA again** · retest 1: sellers 635 lots vs 438 first — a BIGGER attack, still held — absorbed
- `11:05` PHIR AAYA · retest of 24,638f (best was +17)
- `11:06` **TIKA again** · retest 2: sellers 9 lots vs 438 first — THAKE HUE — the retest attack faded
- `11:07` PHIR AAYA · retest of 24,638f (best was +17)
- `11:08` **TIKA again** · retest 3: sellers 12 lots vs 438 first — THAKE HUE — the retest attack faded
- `11:09` PAKAD MAZBOOT · buyers 3-bar +114 (peak +114) · +33 from 24,638f, best +33
- `11:14` PHIR AAYA · retest of 24,638f (best was +33)
- `11:15` PEHAL · sellers +73 lots, effort 0.3× — price travels
- `11:15` **TIKA again** · retest 4: sellers 73 lots vs 438 first — THAKE HUE — the retest attack faded
- `11:18` PHIR AAYA · retest of 24,638f (best was +18)
- `11:19` PEHAL · sellers +23 lots, effort 0.1× — price travels
- `11:26` THAKAAN · sellers 3-bar -42 vs peak +75
- `11:26` **TIKA again** · retest 5: sellers 114 lots vs 438 first — THAKE HUE — the retest attack faded
- `11:28` PHIR AAYA · retest of 24,638f (best was +22)
- `11:29` PEHAL · sellers +37 lots, effort 0.1× — price travels
- `11:33` **TIKA again** · retest 6: sellers 188 lots vs 438 first — THAKE HUE — the retest attack faded
- `11:34` PHIR AAYA · retest of 24,638f (best was +12)
- `11:35` PEHAL · sellers +13 lots, effort 0.1× — price travels
- `11:36` **TIKA again** · retest 7: sellers 15 lots vs 438 first — THAKE HUE — the retest attack faded
- `11:38` PHIR AAYA · retest of 24,638f (best was +23)
- `11:39` PEHAL · sellers +26 lots, effort 0.1× — price travels
- `11:41` **TIKA again** · retest 8: sellers 38 lots vs 438 first — THAKE HUE — the retest attack faded
- `11:42` PAKAD MAZBOOT · buyers 3-bar +8 (peak +8) · +11 from 24,638f, best +20
- `11:44` 60 min · story still open (HELD)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -30, +30m +5, +60m +14

**06/11 13:01 BUY pullback 24,681→24,579f** · VWAP 24,579f · leg extreme 24,745f · B 11 pts · 1-min bars · effort median 29 lots/pt
- `13:01` AAYA · sellers push into the zone at 24,681f
- `13:01` PEHAL · sellers +122 lots, effort 0.3× — price travels
- `13:02` **TIKA** · back above 24,681f by 29 (deepest 2 in)
- &nbsp;&nbsp;PHANSE · sellers 54 lots traded inside the zone, now wrong side · fut OI -16 lots since AAYA
- `13:05` PHIR AAYA · retest of 24,681f (best was +29)
- `13:06` PEHAL · sellers +69 lots, effort 0.2× — price travels
- `13:08` **TIKA again** · retest 1: sellers 124 lots vs 148 first — as strong, still held
- `13:09` PAKAD MAZBOOT · buyers 3-bar -21 (peak +0) · +57 from 24,681f, best +58
- `13:12` **TREND HIGH PAHUNCHA** · buyers reached 24,745f, the next reaction point (best +84)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +98, +30m +84, +60m +198

**09/11 09:42 SELL pullback 24,922→24,946f** · VWAP 24,946f · leg extreme 24,886f · B 14 pts · 1-min bars · effort median 26 lots/pt
- `09:42` AAYA · buyers push into the zone at 24,922f
- `09:44` PEHAL · buyers +11 lots, effort 0.4× — price travels
- `09:49` THAKAAN · buyers 3-bar -29 vs peak +239
- `10:22` **TOOTA** · accepted past 24,946f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 1,629 lots traded inside the zone, now wrong side · fut OI +533 lots since AAYA
- `10:23` PAKAD MAZBOOT · buyers 3-bar -39 (peak +0) · +1 from 24,946f, best +34
- `10:26` **PALAT · sweep failed** · buyers 1,567 lots traded past 24,946f now trapped · fut OI +158 lots since the break
- `10:33` PEHAL · buyers +80 lots, effort 0.5× — price travels
- &nbsp;&nbsp;… 7 more absorbed / fading waves in this visit
- `10:39` **TIKA** · back below 24,922f by 16 (deepest 70 in)
- &nbsp;&nbsp;PHANSE · buyers 3,004 lots traded inside the zone, now wrong side · fut OI +751 lots since AAYA
- `10:40` **TREND LOW PAHUNCHA** · sellers reached 24,886f, the next reaction point (best +46)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +1, +30m -17, +60m +72

**09/11 10:48 SELL pullback 24,897→24,932f** · VWAP 24,932f · leg extreme 24,843f · B 14 pts · 1-min bars · effort median 22 lots/pt
- `10:48` AAYA · buyers push into the zone at 24,897f
- `10:48` PEHAL · buyers +67 lots, effort 0.4× — price travels
- `10:55` THAKAAN · buyers 3-bar -47 vs peak +236
- &nbsp;&nbsp;… 2 more absorbed / fading waves in this visit
- `11:02` **TIKA** · back below 24,897f by 17 (deepest 27 in)
- &nbsp;&nbsp;PHANSE · buyers 862 lots traded inside the zone, now wrong side · fut OI -178 lots since AAYA
- `11:03` PAKAD MAZBOOT · sellers 3-bar +74 (peak +74) · +19 from 24,897f, best +26
- `11:13` PHIR AAYA · retest of 24,897f (best was +40)
- `11:14` PEHAL · buyers +90 lots, effort 0.5× — price travels
- `11:17` THAKAAN · buyers 3-bar +50 vs peak +238
- `11:31` **TOOTA** · accepted past 24,932f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 1,421 lots traded inside the zone, now wrong side · fut OI +158 lots since AAYA
- `11:32` PAKAD MAZBOOT · buyers 3-bar +672 (peak +672) · +63 from 24,932f, best +88
- `11:48` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +28, +30m -8, +60m -103

**09/11 11:43 BUY pullback 24,999→24,947f** · VWAP 24,947f · leg extreme 25,080f · B 14 pts · 1-min bars · effort median 25 lots/pt
- `11:43` AAYA · sellers push into the zone at 24,999f
- `11:43` PEHAL · sellers +266 lots, effort 0.4× — price travels
- `11:44` THAKAAN · sellers 3-bar -377 vs peak +266
- `11:45` **TIKA** · back above 24,999f by 25 (deepest 19 in)
- &nbsp;&nbsp;PHANSE · sellers 166 lots traded inside the zone, now wrong side · fut OI +588 lots since AAYA
- `11:48` PHIR AAYA · retest of 24,999f (best was +31)
- `11:49` PEHAL · sellers +177 lots, effort 0.4× — price travels
- `11:54` THAKAAN · sellers 3-bar +3 vs peak +228
- `12:03` **TOOTA** · accepted past 24,947f, 3 closes — the trend is broken — accepted under VWAP
- &nbsp;&nbsp;PHANSE · buyers 978 lots traded inside the zone, now wrong side · fut OI +1,081 lots since AAYA
- `12:04` PAKAD MAZBOOT · sellers 3-bar -126 (peak +0) · -6 from 24,947f, best +24
- `12:10` PAKAD DHEELI · sellers 3-bar -871 (peak +0) · -13 from 24,947f, best +24
- `12:15` PAKAD MAZBOOT · sellers 3-bar -206 (peak +0) · +8 from 24,947f, best +26
- `12:38` PAKAD DHEELI · sellers 3-bar -45 (peak +630) · +14 from 24,947f, best +53
- `12:43` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -2, +30m -36, +60m -70

**09/11 13:19 SELL pullback 24,899→24,947f** · VWAP 24,947f · leg extreme 24,872f · B 15 pts · 1-min bars · effort median 22 lots/pt
- `13:19` AAYA · buyers push into the zone at 24,899f
- `13:32` PEHAL · buyers +13 lots, effort 0.3× — price travels
- `13:37` THAKAAN · buyers 3-bar +42 vs peak +110
- `13:53` **TOOTA** · accepted past 24,947f, 3 closes — the trend is broken — accepted over VWAP
- &nbsp;&nbsp;PHANSE · sellers 922 lots traded inside the zone, now wrong side · fut OI +470 lots since AAYA
- `13:54` PAKAD MAZBOOT · buyers 3-bar +51 (peak +68) · +18 from 24,947f, best +33
- `14:01` PAKAD DHEELI · buyers 3-bar -81 (peak +68) · +15 from 24,947f, best +33
- `14:04` PAKAD MAZBOOT · buyers 3-bar -7 (peak +68) · +25 from 24,947f, best +33
- `14:19` 60 min · story still open (BROKE)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m -9, +30m -45, +60m -110

**09/11 14:15 BUY pullback 24,995→24,948f** · VWAP 24,948f · leg extreme 25,015f · B 15 pts · 1-min bars · effort median 19 lots/pt
- `14:15` AAYA · sellers push into the zone at 24,995f
- `14:15` DABAAV · sellers +188 lots, effort 2.2× for 18 pts — absorbed
- `14:16` **TIKA** · back above 24,995f by 27 (deepest 3 in)
- &nbsp;&nbsp;PHANSE · sellers 5 lots traded inside the zone, now wrong side · fut OI +341 lots since AAYA
- `14:17` **TREND HIGH PAHUNCHA** · buyers reached 25,015f, the next reaction point (best +52)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +9, +30m +40, +60m +34

**09/11 14:30 BUY pullback 25,002→24,954f** · VWAP 24,954f · leg extreme 25,047f · B 16 pts · 1-min bars · effort median 19 lots/pt
- `14:30` AAYA · sellers push into the zone at 25,002f
- `14:30` PEHAL · sellers +109 lots, effort 0.4× — price travels
- `14:35` **TIKA** · back above 25,002f by 17 (deepest 12 in)
- &nbsp;&nbsp;PHANSE · sellers 191 lots traded inside the zone, now wrong side · fut OI +391 lots since AAYA
- `14:36` PAKAD MAZBOOT · buyers 3-bar -14 (peak +5) · +17 from 25,002f, best +26
- `14:39` PHIR AAYA · retest of 25,002f (best was +26)
- `14:41` **TIKA again** · retest 1: sellers 20 lots vs 351 first — THAKE HUE — the retest attack faded
- `14:42` PAKAD MAZBOOT · buyers 3-bar +4 (peak +50) · +24 from 25,002f, best +28
- `14:55` PHIR AAYA · retest of 25,002f (best was +38)
- `14:58` THAKAAN · sellers 3-bar +116 vs peak +300
- `15:00` **TIKA again** · retest 2: sellers 300 lots vs 351 first — as strong, still held
- `15:01` PAKAD MAZBOOT · buyers 3-bar +94 (peak +94) · +30 from 25,002f, best +32
- `15:30` 60 min · story still open (HELD)
- &nbsp;&nbsp;*then, pts in the signal's direction from its bar's close:* +15m +31, +30m +20, +60m +33

51 stories; skipped 0: 
