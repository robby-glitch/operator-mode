# tune · setup C · IN-SAMPLE 2026-09-22 → 2026-10-16 · 32 (idx, day) frames

| variant | n | W/L | prem pts | wo best | fut pts | R sum | R mean | ₹ (lots 2–5) | verdict |
|---|---|---|---|---|---|---|---|---|---|
| stop 0.5U · gate §1d · target VWAP | 11 | 5/6 | -5.7 | -48.8 | -105 | +2.67 | +0.24 | ₹+7,112 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;NIFTY | 6 | 3/3 | +34.1 | +5.4 | +67 | +4.01 | +0.67 | ₹+11,097 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;SENSEX | 5 | 2/3 | -39.9 | -82.9 | -172 | -1.34 | -0.27 | ₹-3,985 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;short_call | 5 | 3/2 | +40.3 | -2.8 | +3 | +3.83 | +0.77 | ₹+12,107 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;short_put | 6 | 2/4 | -46.0 | -56.5 | -108 | -1.16 | -0.19 | ₹-4,995 | INCONCLUSIVE (n < 15) |
| stop 0.5U · gate none · target VWAP | 46 | 12/34 | -473.8 | -594.9 | -531 | -24.59 | -0.53 | ₹-81,832 | n >= 15 |
| &nbsp;&nbsp;NIFTY | 22 | 5/17 | -153.2 | -181.8 | -189 | -13.74 | -0.62 | ₹-49,772 | n >= 15 |
| &nbsp;&nbsp;SENSEX | 24 | 7/17 | -320.6 | -441.8 | -342 | -10.85 | -0.45 | ₹-32,060 | n >= 15 |
| &nbsp;&nbsp;short_call | 19 | 6/13 | -174.1 | -219.7 | -134 | -7.16 | -0.38 | ₹-32,085 | n >= 15 |
| &nbsp;&nbsp;short_put | 27 | 6/21 | -299.7 | -420.9 | -397 | -17.43 | -0.65 | ₹-49,747 | n >= 15 |
| stop 1.0U · gate §1d · target VWAP | 11 | 5/6 | -29.0 | -129.3 | -158 | +0.56 | +0.05 | ₹-2,305 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;NIFTY | 6 | 3/3 | +2.6 | -26.1 | +11 | +0.35 | +0.06 | ₹+860 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;SENSEX | 5 | 2/3 | -31.6 | -131.9 | -169 | +0.21 | +0.04 | ₹-3,165 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;short_call | 5 | 4/1 | +139.9 | +39.6 | +164 | +4.39 | +0.88 | ₹+22,072 | INCONCLUSIVE (n < 15) |
| &nbsp;&nbsp;short_put | 6 | 1/5 | -168.9 | -179.4 | -321 | -3.83 | -0.64 | ₹-24,377 | INCONCLUSIVE (n < 15) |
| stop 1.0U · gate none · target VWAP | 46 | 18/28 | -227.5 | -355.9 | -30 | -6.21 | -0.14 | ₹-56,738 | n >= 15 |
| &nbsp;&nbsp;NIFTY | 22 | 7/15 | -151.1 | -190.9 | -215 | -6.36 | -0.29 | ₹-49,093 | n >= 15 |
| &nbsp;&nbsp;SENSEX | 24 | 11/13 | -76.5 | -204.8 | +185 | +0.15 | +0.01 | ₹-7,645 | n >= 15 |
| &nbsp;&nbsp;short_call | 19 | 10/9 | +13.1 | -87.2 | +122 | +0.72 | +0.04 | ₹-6,876 | n >= 15 |
| &nbsp;&nbsp;short_put | 27 | 8/19 | -240.6 | -369.0 | -152 | -6.93 | -0.26 | ₹-49,862 | n >= 15 |

## every in-sample C row (stop 0.5U · §1d gate)

| idx | day | t | side | strike | front | Sides | writers | lam_x | prem | fut | R | exit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NIFTY | 2026-09-24 | 10:17 | short_put | 23200 | [23200.0, 'BUILDING'] | BACKED | DOWN | None | +10.5 | +27 | +1.17 | TARGET VWAP |
| NIFTY | 2026-09-24 | 11:56 | short_put | 23200 | [23200.0, 'BUILDING'] | CAPPED | PAUSED | None | -3.9 | -7 | -0.50 | STOP |
| SENSEX | 2026-09-29 | 11:30 | short_call | 72500 | [72500.0, 'BUILDING'] | CAPPED | None | None | -24.7 | -105 | -0.57 | STOP |
| NIFTY | 2026-10-01 | 10:01 | short_call | 22600 | [22700.0, 'BUILDING'] | CAPPED | PAUSED | 0.74 | +28.7 | +62 | +3.83 | TARGET VWAP |
| SENSEX | 2026-10-01 | 10:01 | short_call | 72500 | [72400.0, 'BUILDING'] | CAPPED | PAUSED | None | -13.9 | -20 | -0.59 | STOP |
| NIFTY | 2026-10-05 | 11:17 | short_put | 22450 | [22500.0, 'BUILDING'] | BACKED | DOWN | 0.28 | -4.5 | -17 | -0.42 | STOP |
| NIFTY | 2026-10-07 | 13:18 | short_call | 22600 | [22700.0, 'BUILDING'] | FAKE | BACK | None | +7.2 | +21 | +0.47 | TARGET VWAP |
| SENSEX | 2026-10-07 | 13:29 | short_call | 72600 | [73000.0, 'BUILDING'] | CAPPED | PAUSED | None | +43.0 | +45 | +0.69 | TARGET VWAP |
| SENSEX | 2026-10-08 | 10:38 | short_put | 72000 | [72000.0, 'BUILDING'] | REAL | PAUSED | None | +5.0 | -11 | +0.31 | STOP |
| SENSEX | 2026-10-08 | 11:58 | short_put | 71900 | [72000.0, 'BUILDING'] | FLAT | PAUSED | None | -49.2 | -80 | -1.18 | STOP |
| NIFTY | 2026-10-09 | 10:14 | short_put | 22400 | [22400.0, 'BUILDING'] | BACKED | UP | None | -3.8 | -18 | -0.54 | STOP |
