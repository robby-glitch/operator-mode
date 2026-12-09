# audit_NIFTY -- reads x variants, train (< 2026-10-01) / holdout (>= 2026-10-01)

days: 1 (train 1, holdout 1); pass bar on holdout: n>=30, hit lift >= 10%, median lift >= 10 pts at 30 min, same sign on train.

| day | DTE | minutes | fut source |
|---|---|---|---|
| 2026-10-08 | 3 | 373 | 1min |

## Directional reads (dir x forward spot move; base = same direction mix at random minutes of the same days)

### PCR-pcr -- PCR level (window) (PCR) · put-call anupaat
_direct: PCR high = puts written = support = bullish; contrarian: PCR high = crowded = bearish_  
variants tried: 6; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| window 0.7/1.2 direct | n=14 med +13 hit 64% (base 67%, +14) | n=14 med +26 hit 71% (base 81%, +24) | n=14 med +66 hit 93% (base 95%, +48) | n=14 med +13 hit 64% (base 67%, +14) | n=14 med +26 hit 71% (base 81%, +24) | n=14 med +66 hit 93% (base 95%, +48) |
| window 0.7/1.2 contrarian | n=14 med -13 hit 36% (base 33%, -14) | n=14 med -26 hit 29% (base 19%, -24) | n=14 med -66 hit 7% (base 5%, -48) | n=14 med -13 hit 36% (base 33%, -14) | n=14 med -26 hit 29% (base 19%, -24) | n=14 med -66 hit 7% (base 5%, -48) |
| window 0.8/1.0 direct | n=19 med +12 hit 58% (base 63%, +12) | n=19 med +29 hit 74% (base 75%, +19) | n=19 med +54 hit 89% (base 86%, +40) | n=19 med +12 hit 58% (base 63%, +12) | n=19 med +29 hit 74% (base 75%, +19) | n=19 med +54 hit 89% (base 86%, +40) |
| window 0.8/1.0 contrarian | n=19 med -12 hit 42% (base 37%, -12) | n=19 med -29 hit 26% (base 25%, -19) | n=19 med -54 hit 11% (base 14%, -40) | n=19 med -12 hit 42% (base 37%, -12) | n=19 med -29 hit 26% (base 25%, -19) | n=19 med -54 hit 11% (base 14%, -40) |
| window 0.5/1.3 direct | n=10 med +13 hit 70% (base 67%, +14) | n=10 med +30 hit 90% (base 81%, +24) | n=10 med +55 hit 100% (base 95%, +48) | n=10 med +13 hit 70% (base 67%, +14) | n=10 med +30 hit 90% (base 81%, +24) | n=10 med +55 hit 100% (base 95%, +48) |
| window 0.5/1.3 contrarian | n=10 med -13 hit 30% (base 33%, -14) | n=10 med -30 hit 10% (base 19%, -24) | n=10 med -55 hit 0% (base 5%, -48) | n=10 med -13 hit 30% (base 33%, -14) | n=10 med -30 hit 10% (base 19%, -24) | n=10 med -55 hit 0% (base 5%, -48) |

### PCR-pcr2 -- PCR level (ATM+/-2) (PCR) · put-call anupaat
_direct: PCR high = puts written = support = bullish; contrarian: PCR high = crowded = bearish_  
variants tried: 6; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| ATM+/-2 0.7/1.2 direct | n=20 med -17 hit 40% (base 33%, -14) | n=20 med -23 hit 15% (base 19%, -24) | n=20 med -44 hit 0% (base 5%, -48) | n=20 med -17 hit 40% (base 33%, -14) | n=20 med -23 hit 15% (base 19%, -24) | n=20 med -44 hit 0% (base 5%, -48) |
| ATM+/-2 0.7/1.2 contrarian | n=20 med +17 hit 60% (base 67%, +14) | n=20 med +23 hit 85% (base 81%, +24) | n=20 med +44 hit 100% (base 95%, +48) | n=20 med +17 hit 60% (base 67%, +14) | n=20 med +23 hit 85% (base 81%, +24) | n=20 med +44 hit 100% (base 95%, +48) |
| ATM+/-2 0.8/1.0 direct | n=25 med -13 hit 40% (base 36%, -14) | n=25 med -25 hit 12% (base 24%, -20) | n=25 med -49 hit 12% (base 12%, -45) | n=25 med -13 hit 40% (base 36%, -14) | n=25 med -25 hit 12% (base 24%, -20) | n=25 med -49 hit 12% (base 12%, -45) |
| ATM+/-2 0.8/1.0 contrarian | n=25 med +13 hit 60% (base 64%, +14) | n=25 med +25 hit 88% (base 76%, +20) | n=25 med +49 hit 88% (base 88%, +45) | n=25 med +13 hit 60% (base 64%, +14) | n=25 med +25 hit 88% (base 76%, +20) | n=25 med +49 hit 88% (base 88%, +45) |
| ATM+/-2 0.5/1.3 direct | n=13 med -16 hit 38% (base 33%, -14) | n=13 med -23 hit 23% (base 19%, -24) | n=13 med -50 hit 0% (base 5%, -48) | n=13 med -16 hit 38% (base 33%, -14) | n=13 med -23 hit 23% (base 19%, -24) | n=13 med -50 hit 0% (base 5%, -48) |
| ATM+/-2 0.5/1.3 contrarian | n=13 med +16 hit 62% (base 67%, +14) | n=13 med +23 hit 77% (base 81%, +24) | n=13 med +50 hit 100% (base 95%, +48) | n=13 med +16 hit 62% (base 67%, +14) | n=13 med +23 hit 77% (base 81%, +24) | n=13 med +50 hit 100% (base 95%, +48) |

### PCR-pcr4 -- PCR level (ATM+/-4) (PCR) · put-call anupaat
_direct: PCR high = puts written = support = bullish; contrarian: PCR high = crowded = bearish_  
variants tried: 6; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| ATM+/-4 0.7/1.2 direct | n=3 med +2 hit 67% (base 33%, -14) | n=3 med +10 hit 67% (base 19%, -24) | n=3 med -50 hit 0% (base 5%, -48) | n=3 med +2 hit 67% (base 33%, -14) | n=3 med +10 hit 67% (base 19%, -24) | n=3 med -50 hit 0% (base 5%, -48) |
| ATM+/-4 0.7/1.2 contrarian | n=3 med -2 hit 33% (base 67%, +14) | n=3 med -10 hit 33% (base 81%, +24) | n=3 med +50 hit 100% (base 95%, +48) | n=3 med -2 hit 33% (base 67%, +14) | n=3 med -10 hit 33% (base 81%, +24) | n=3 med +50 hit 100% (base 95%, +48) |
| ATM+/-4 0.8/1.0 direct | n=19 med +13 hit 63% (base 42%, -8) | n=19 med -5 hit 42% (base 35%, -13) | n=19 med -25 hit 26% (base 29%, -34) | n=19 med +13 hit 63% (base 42%, -8) | n=19 med -5 hit 42% (base 35%, -13) | n=19 med -25 hit 26% (base 29%, -34) |
| ATM+/-4 0.8/1.0 contrarian | n=19 med -13 hit 37% (base 58%, +8) | n=19 med +5 hit 58% (base 65%, +13) | n=19 med +25 hit 74% (base 71%, +34) | n=19 med -13 hit 37% (base 58%, +8) | n=19 med +5 hit 58% (base 65%, +13) | n=19 med +25 hit 74% (base 71%, +34) |
| ATM+/-4 0.5/1.3 direct | n=1 med +13 hit 100% (base 33%, -14) | n=1 med +26 hit 100% (base 19%, -24) | n=1 med -24 hit 0% (base 5%, -48) | n=1 med +13 hit 100% (base 33%, -14) | n=1 med +26 hit 100% (base 19%, -24) | n=1 med -24 hit 0% (base 5%, -48) |
| ATM+/-4 0.5/1.3 contrarian | n=1 med -13 hit 0% (base 67%, +14) | n=1 med -26 hit 0% (base 81%, +24) | n=1 med +24 hit 100% (base 95%, +48) | n=1 med -13 hit 0% (base 67%, +14) | n=1 med -26 hit 0% (base 81%, +24) | n=1 med +24 hit 100% (base 95%, +48) |

### PCR-vpcr -- PCR level (volume cum) (PCR) · put-call anupaat
_direct: PCR high = puts written = support = bullish; contrarian: PCR high = crowded = bearish_  
variants tried: 6; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| volume cum 0.7/1.2 direct | n=9 med -10 hit 44% (base 33%, -14) | n=9 med -27 hit 22% (base 19%, -24) | n=9 med -58 hit 0% (base 5%, -48) | n=9 med -10 hit 44% (base 33%, -14) | n=9 med -27 hit 22% (base 19%, -24) | n=9 med -58 hit 0% (base 5%, -48) |
| volume cum 0.7/1.2 contrarian | n=9 med +10 hit 56% (base 67%, +14) | n=9 med +27 hit 78% (base 81%, +24) | n=9 med +58 hit 100% (base 95%, +48) | n=9 med +10 hit 56% (base 67%, +14) | n=9 med +27 hit 78% (base 81%, +24) | n=9 med +58 hit 100% (base 95%, +48) |
| volume cum 0.8/1.0 direct | n=19 med -15 hit 32% (base 33%, -14) | n=19 med -30 hit 5% (base 19%, -24) | n=19 med -58 hit 5% (base 5%, -48) | n=19 med -15 hit 32% (base 33%, -14) | n=19 med -30 hit 5% (base 19%, -24) | n=19 med -58 hit 5% (base 5%, -48) |
| volume cum 0.8/1.0 contrarian | n=19 med +15 hit 68% (base 67%, +14) | n=19 med +30 hit 95% (base 81%, +24) | n=19 med +58 hit 95% (base 95%, +48) | n=19 med +15 hit 68% (base 67%, +14) | n=19 med +30 hit 95% (base 81%, +24) | n=19 med +58 hit 95% (base 95%, +48) |
| volume cum 0.5/1.3 direct | n=3 med +0 hit 67% (base 33%, -14) | n=3 med -10 hit 0% (base 19%, -24) | n=3 med -39 hit 0% (base 5%, -48) | n=3 med +0 hit 67% (base 33%, -14) | n=3 med -10 hit 0% (base 19%, -24) | n=3 med -39 hit 0% (base 5%, -48) |
| volume cum 0.5/1.3 contrarian | n=3 med -0 hit 33% (base 67%, +14) | n=3 med +10 hit 100% (base 81%, +24) | n=3 med +39 hit 100% (base 95%, +48) | n=3 med -0 hit 33% (base 67%, +14) | n=3 med +10 hit 100% (base 81%, +24) | n=3 med +39 hit 100% (base 95%, +48) |

### PCR-vpcr10 -- PCR level (volume 10m) (PCR) · put-call anupaat
_direct: PCR high = puts written = support = bullish; contrarian: PCR high = crowded = bearish_  
variants tried: 6; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| volume 10m 0.7/1.2 direct | n=9 med +2 hit 56% (base 37%, -12) | n=9 med +1 hit 56% (base 26%, -19) | n=9 med -49 hit 11% (base 15%, -40) | n=9 med +2 hit 56% (base 37%, -12) | n=9 med +1 hit 56% (base 26%, -19) | n=9 med -49 hit 11% (base 15%, -40) |
| volume 10m 0.7/1.2 contrarian | n=9 med -2 hit 44% (base 63%, +12) | n=9 med -1 hit 44% (base 74%, +19) | n=9 med +49 hit 89% (base 85%, +40) | n=9 med -2 hit 44% (base 63%, +12) | n=9 med -1 hit 44% (base 74%, +19) | n=9 med +49 hit 89% (base 85%, +40) |
| volume 10m 0.8/1.0 direct | n=17 med -2 hit 47% (base 39%, -12) | n=17 med -8 hit 35% (base 30%, -17) | n=17 med -47 hit 18% (base 21%, -38) | n=17 med -2 hit 47% (base 39%, -12) | n=17 med -8 hit 35% (base 30%, -17) | n=17 med -47 hit 18% (base 21%, -38) |
| volume 10m 0.8/1.0 contrarian | n=17 med +2 hit 53% (base 61%, +12) | n=17 med +8 hit 65% (base 70%, +17) | n=17 med +47 hit 82% (base 79%, +38) | n=17 med +2 hit 53% (base 61%, +12) | n=17 med +8 hit 65% (base 70%, +17) | n=17 med +47 hit 82% (base 79%, +38) |
| volume 10m 0.5/1.3 direct | n=4 med +7 hit 75% (base 33%, -14) | n=4 med -11 hit 25% (base 19%, -24) | n=4 med -74 hit 0% (base 5%, -48) | n=4 med +7 hit 75% (base 33%, -14) | n=4 med -11 hit 25% (base 19%, -24) | n=4 med -74 hit 0% (base 5%, -48) |
| volume 10m 0.5/1.3 contrarian | n=4 med -7 hit 25% (base 67%, +14) | n=4 med +11 hit 75% (base 81%, +24) | n=4 med +74 hit 100% (base 95%, +48) | n=4 med -7 hit 25% (base 67%, +14) | n=4 med +11 hit 75% (base 81%, +24) | n=4 med +74 hit 100% (base 95%, +48) |

### PCR-change -- PCR change (PCR) · PCR badh/ghat raha
_rising PCR = fresh put writing (direct bullish) / fresh put buying (contrarian)_  
variants tried: 8; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| dPCR 10m thr 0.03 direct | n=10 med -7 hit 20% (base 57%, +5) | n=10 med -5 hit 50% (base 62%, +10) | n=10 med +46 hit 70% (base 68%, +31) | n=10 med -7 hit 20% (base 57%, +5) | n=10 med -5 hit 50% (base 62%, +10) | n=10 med +46 hit 70% (base 68%, +31) |
| dPCR 10m thr 0.03 contrarian | n=10 med +7 hit 80% (base 43%, -5) | n=10 med +5 hit 50% (base 38%, -10) | n=10 med -46 hit 30% (base 32%, -31) | n=10 med +7 hit 80% (base 43%, -5) | n=10 med +5 hit 50% (base 38%, -10) | n=10 med -46 hit 30% (base 32%, -31) |
| dPCR 10m thr 0.06 direct | n=3 med -5 hit 0% (base 67%, +14) | n=3 med -10 hit 33% (base 81%, +24) | n=3 med +35 hit 100% (base 95%, +48) | n=3 med -5 hit 0% (base 67%, +14) | n=3 med -10 hit 33% (base 81%, +24) | n=3 med +35 hit 100% (base 95%, +48) |
| dPCR 10m thr 0.06 contrarian | n=3 med +5 hit 100% (base 33%, -14) | n=3 med +10 hit 67% (base 19%, -24) | n=3 med -35 hit 0% (base 5%, -48) | n=3 med +5 hit 100% (base 33%, -14) | n=3 med +10 hit 67% (base 19%, -24) | n=3 med -35 hit 0% (base 5%, -48) |
| dPCR 30m thr 0.03 direct | n=14 med -1 hit 50% (base 64%, +14) | n=14 med +25 hit 79% (base 77%, +20) | n=14 med +59 hit 86% (base 89%, +48) | n=14 med -1 hit 50% (base 64%, +14) | n=14 med +25 hit 79% (base 77%, +20) | n=14 med +59 hit 86% (base 89%, +48) |
| dPCR 30m thr 0.03 contrarian | n=14 med +1 hit 50% (base 36%, -14) | n=14 med -25 hit 21% (base 23%, -20) | n=14 med -59 hit 14% (base 11%, -48) | n=14 med +1 hit 50% (base 36%, -14) | n=14 med -25 hit 21% (base 23%, -20) | n=14 med -59 hit 14% (base 11%, -48) |
| dPCR 30m thr 0.06 direct | n=7 med -14 hit 29% (base 67%, +14) | n=7 med +27 hit 71% (base 81%, +24) | n=7 med +72 hit 86% (base 95%, +48) | n=7 med -14 hit 29% (base 67%, +14) | n=7 med +27 hit 71% (base 81%, +24) | n=7 med +72 hit 86% (base 95%, +48) |
| dPCR 30m thr 0.06 contrarian | n=7 med +14 hit 71% (base 33%, -14) | n=7 med -27 hit 29% (base 19%, -24) | n=7 med -72 hit 14% (base 5%, -48) | n=7 med +14 hit 71% (base 33%, -14) | n=7 med -27 hit 29% (base 19%, -24) | n=7 med -72 hit 14% (base 5%, -48) |

### WRITER-LEAD -- Writer lead: which side adds more OI (Flow) · kaun likh raha
_direct: puts adding faster than calls = put writers confident = bullish; contrarian: the adding side is the trapped side_  
variants tried: 28; best on train: **W10 thr 0.4 contrarian**; verdict: **weak lead (watch forward)**
holdout 30 min: n=33 hit 45% vs base 38% (+8 pts), median -2 vs -10 (+8 pts); train hit lift +8 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| W5 thr 0.2 direct | n=48 med +1 hit 52% (base 51%, +0) | n=48 med +1 hit 52% (base 51%, +1) | n=41 med +14 hit 54% (base 52%, +11) | n=48 med +1 hit 52% (base 51%, +0) | n=48 med +1 hit 52% (base 51%, +1) | n=41 med +14 hit 54% (base 52%, +11) |
| W5 thr 0.2 contrarian | n=48 med -1 hit 48% (base 49%, -0) | n=48 med -1 hit 48% (base 49%, -1) | n=41 med -14 hit 46% (base 48%, -11) | n=48 med -1 hit 48% (base 49%, -0) | n=48 med -1 hit 48% (base 49%, -1) | n=41 med -14 hit 46% (base 48%, -11) |
| W5 thr 0.4 direct | n=42 med +0 hit 50% (base 53%, +2) | n=42 med +2 hit 52% (base 56%, +6) | n=37 med +22 hit 62% (base 59%, +19) | n=42 med +0 hit 50% (base 53%, +2) | n=42 med +2 hit 52% (base 56%, +6) | n=37 med +22 hit 62% (base 59%, +19) |
| W5 thr 0.4 contrarian | n=42 med -0 hit 50% (base 47%, -2) | n=42 med -2 hit 48% (base 44%, -6) | n=37 med -22 hit 38% (base 41%, -19) | n=42 med -0 hit 50% (base 47%, -2) | n=42 med -2 hit 48% (base 44%, -6) | n=37 med -22 hit 38% (base 41%, -19) |
| W5 thr 0.6 direct | n=38 med -7 hit 42% (base 54%, +3) | n=38 med +1 hit 53% (base 58%, +7) | n=32 med +21 hit 66% (base 62%, +21) | n=38 med -7 hit 42% (base 54%, +3) | n=38 med +1 hit 53% (base 58%, +7) | n=32 med +21 hit 66% (base 62%, +21) |
| W5 thr 0.6 contrarian | n=38 med +7 hit 58% (base 46%, -3) | n=38 med -1 hit 47% (base 42%, -7) | n=32 med -21 hit 34% (base 38%, -21) | n=38 med +7 hit 58% (base 46%, -3) | n=38 med -1 hit 47% (base 42%, -7) | n=32 med -21 hit 34% (base 38%, -21) |
| W10 thr 0.2 direct | n=35 med -2 hit 49% (base 57%, +5) | n=35 med +3 hit 57% (base 63%, +11) | n=29 med +24 hit 72% (base 69%, +31) | n=35 med -2 hit 49% (base 57%, +5) | n=35 med +3 hit 57% (base 63%, +11) | n=29 med +24 hit 72% (base 69%, +31) |
| W10 thr 0.2 contrarian | n=35 med +2 hit 51% (base 43%, -5) | n=35 med -3 hit 43% (base 37%, -11) | n=29 med -24 hit 28% (base 31%, -31) | n=35 med +2 hit 51% (base 43%, -5) | n=35 med -3 hit 43% (base 37%, -11) | n=29 med -24 hit 28% (base 31%, -31) |
| W10 thr 0.4 direct | n=33 med -5 hit 45% (base 57%, +5) | n=33 med +2 hit 55% (base 62%, +10) | n=28 med +20 hit 68% (base 68%, +31) | n=33 med -5 hit 45% (base 57%, +5) | n=33 med +2 hit 55% (base 62%, +10) | n=28 med +20 hit 68% (base 68%, +31) |
| W10 thr 0.4 contrarian | n=33 med +5 hit 55% (base 43%, -5) | n=33 med -2 hit 45% (base 38%, -10) | n=28 med -20 hit 32% (base 32%, -31) | n=33 med +5 hit 55% (base 43%, -5) | n=33 med -2 hit 45% (base 38%, -10) | n=28 med -20 hit 32% (base 32%, -31) |
| W10 thr 0.6 direct | n=28 med -2 hit 46% (base 58%, +8) | n=28 med +5 hit 54% (base 66%, +14) | n=25 med +22 hit 68% (base 73%, +34) | n=28 med -2 hit 46% (base 58%, +8) | n=28 med +5 hit 54% (base 66%, +14) | n=25 med +22 hit 68% (base 73%, +34) |
| W10 thr 0.6 contrarian | n=28 med +2 hit 54% (base 42%, -8) | n=28 med -5 hit 46% (base 34%, -14) | n=25 med -22 hit 32% (base 27%, -36) | n=28 med +2 hit 54% (base 42%, -8) | n=28 med -5 hit 46% (base 34%, -14) | n=25 med -22 hit 32% (base 27%, -36) |
| W15 thr 0.2 direct | n=34 med +3 hit 53% (base 59%, +10) | n=34 med +14 hit 71% (base 66%, +14) | n=28 med +37 hit 82% (base 74%, +36) | n=34 med +3 hit 53% (base 59%, +10) | n=34 med +14 hit 71% (base 66%, +14) | n=28 med +37 hit 82% (base 74%, +36) |
| W15 thr 0.2 contrarian | n=34 med -3 hit 47% (base 41%, -10) | n=34 med -14 hit 29% (base 34%, -14) | n=28 med -37 hit 18% (base 26%, -36) | n=34 med -3 hit 47% (base 41%, -10) | n=34 med -14 hit 29% (base 34%, -14) | n=28 med -37 hit 18% (base 26%, -36) |
| W15 thr 0.4 direct | n=32 med +6 hit 53% (base 58%, +8) | n=32 med +15 hit 62% (base 66%, +14) | n=26 med +41 hit 81% (base 73%, +36) | n=32 med +6 hit 53% (base 58%, +8) | n=32 med +15 hit 62% (base 66%, +14) | n=26 med +41 hit 81% (base 73%, +36) |
| W15 thr 0.4 contrarian | n=32 med -6 hit 47% (base 42%, -8) | n=32 med -15 hit 38% (base 34%, -13) | n=26 med -41 hit 19% (base 27%, -36) | n=32 med -6 hit 47% (base 42%, -8) | n=32 med -15 hit 38% (base 34%, -13) | n=26 med -41 hit 19% (base 27%, -36) |
| W15 thr 0.6 direct | n=33 med -4 hit 45% (base 59%, +8) | n=33 med +7 hit 61% (base 66%, +14) | n=28 med +44 hit 79% (base 73%, +36) | n=33 med -4 hit 45% (base 59%, +8) | n=33 med +7 hit 61% (base 66%, +14) | n=28 med +44 hit 79% (base 73%, +36) |
| W15 thr 0.6 contrarian | n=33 med +4 hit 55% (base 41%, -8) | n=33 med -7 hit 39% (base 34%, -14) | n=28 med -44 hit 21% (base 27%, -36) | n=33 med +4 hit 55% (base 41%, -8) | n=33 med -7 hit 39% (base 34%, -14) | n=28 med -44 hit 21% (base 27%, -36) |
| W30 thr 0.2 direct | n=24 med +14 hit 75% (base 65%, +14) | n=24 med +23 hit 75% (base 79%, +23) | n=21 med +49 hit 86% (base 91%, +48) | n=24 med +14 hit 75% (base 65%, +14) | n=24 med +23 hit 75% (base 79%, +23) | n=21 med +49 hit 86% (base 91%, +48) |
| W30 thr 0.2 contrarian | n=24 med -14 hit 25% (base 35%, -14) | n=24 med -23 hit 25% (base 21%, -23) | n=21 med -49 hit 14% (base 9%, -48) | n=24 med -14 hit 25% (base 35%, -14) | n=24 med -23 hit 25% (base 21%, -23) | n=21 med -49 hit 14% (base 9%, -48) |
| W30 thr 0.4 direct | n=23 med +13 hit 70% (base 67%, +14) | n=23 med +33 hit 78% (base 81%, +24) | n=20 med +57 hit 90% (base 95%, +48) | n=23 med +13 hit 70% (base 67%, +14) | n=23 med +33 hit 78% (base 81%, +24) | n=20 med +57 hit 90% (base 95%, +48) |
| W30 thr 0.4 contrarian | n=23 med -13 hit 30% (base 33%, -14) | n=23 med -33 hit 22% (base 19%, -24) | n=20 med -57 hit 10% (base 5%, -48) | n=23 med -13 hit 30% (base 33%, -14) | n=23 med -33 hit 22% (base 19%, -24) | n=20 med -57 hit 10% (base 5%, -48) |
| W30 thr 0.6 direct | n=21 med +6 hit 52% (base 67%, +14) | n=21 med +21 hit 62% (base 81%, +24) | n=18 med +53 hit 83% (base 95%, +48) | n=21 med +6 hit 52% (base 67%, +14) | n=21 med +21 hit 62% (base 81%, +24) | n=18 med +53 hit 83% (base 95%, +48) |
| W30 thr 0.6 contrarian | n=21 med -6 hit 48% (base 33%, -14) | n=21 med -21 hit 38% (base 19%, -24) | n=18 med -53 hit 17% (base 5%, -48) | n=21 med -6 hit 48% (base 33%, -14) | n=21 med -21 hit 38% (base 19%, -24) | n=18 med -53 hit 17% (base 5%, -48) |
| DIVERGENCE: W30 lead thr 0.3 while price flat (<0.15%) direct | n=21 med +16 hit 67% (base 67%, +14) | n=21 med +31 hit 86% (base 81%, +24) | n=19 med +47 hit 89% (base 95%, +48) | n=21 med +16 hit 67% (base 67%, +14) | n=21 med +31 hit 86% (base 81%, +24) | n=19 med +47 hit 89% (base 95%, +48) |
| DIVERGENCE: W30 lead thr 0.3 while price flat (<0.15%) contrarian | n=21 med -16 hit 33% (base 33%, -14) | n=21 med -31 hit 14% (base 19%, -24) | n=19 med -47 hit 11% (base 5%, -48) | n=21 med -16 hit 33% (base 33%, -14) | n=21 med -31 hit 14% (base 19%, -24) | n=19 med -47 hit 11% (base 5%, -48) |
| DIVERGENCE: W30 lead thr 0.5 while price flat (<0.15%) direct | n=23 med +14 hit 65% (base 67%, +14) | n=23 med +29 hit 87% (base 81%, +24) | n=20 med +51 hit 90% (base 95%, +48) | n=23 med +14 hit 65% (base 67%, +14) | n=23 med +29 hit 87% (base 81%, +24) | n=20 med +51 hit 90% (base 95%, +48) |
| DIVERGENCE: W30 lead thr 0.5 while price flat (<0.15%) contrarian | n=23 med -14 hit 35% (base 33%, -14) | n=23 med -29 hit 13% (base 19%, -24) | n=20 med -51 hit 10% (base 5%, -48) | n=23 med -14 hit 35% (base 33%, -14) | n=23 med -29 hit 13% (base 19%, -24) | n=20 med -51 hit 10% (base 5%, -48) |

### BUILDUP -- Four-class buildup on options (premium x OI) (Flow) · long/short buildup, covering, unwinding
_folklore: CE short buildup = resistance = bearish, PE short buildup = support = bullish, LB = buyers aggressive_  
variants tried: 12; best on train: **PE LB >=2 of 3 (folklore direction)**; verdict: **weak lead (watch forward)**
holdout 30 min: n=31 hit 87% vs base 81% (+6 pts), median +28 vs +24 (+4 pts); train hit lift +6 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| net classes >= 1 direct | n=60 med -5 hit 42% (base 51%, +0) | n=60 med -3 hit 48% (base 52%, +2) | n=57 med -2 hit 49% (base 53%, +12) | n=60 med -5 hit 42% (base 51%, +0) | n=60 med -3 hit 48% (base 52%, +2) | n=57 med -2 hit 49% (base 53%, +12) |
| net classes >= 1 contrarian | n=60 med +5 hit 58% (base 49%, -0) | n=60 med +3 hit 52% (base 48%, -2) | n=57 med +2 hit 51% (base 47%, -12) | n=60 med +5 hit 58% (base 49%, -0) | n=60 med +3 hit 52% (base 48%, -2) | n=57 med +2 hit 51% (base 47%, -12) |
| net classes >= 2 direct | n=60 med -5 hit 42% (base 51%, +0) | n=60 med -3 hit 48% (base 52%, +2) | n=57 med -2 hit 49% (base 53%, +12) | n=60 med -5 hit 42% (base 51%, +0) | n=60 med -3 hit 48% (base 52%, +2) | n=57 med -2 hit 49% (base 53%, +12) |
| net classes >= 2 contrarian | n=60 med +5 hit 58% (base 49%, -0) | n=60 med +3 hit 52% (base 48%, -2) | n=57 med +2 hit 51% (base 47%, -12) | n=60 med +5 hit 58% (base 49%, -0) | n=60 med +3 hit 52% (base 48%, -2) | n=57 med +2 hit 51% (base 47%, -12) |
| CE SB >=2 of 3 (folklore direction) | n=35 med +13 hit 69% (base 67%, +14) | n=35 med +18 hit 80% (base 81%, +24) | n=32 med +44 hit 94% (base 95%, +48) | n=35 med +13 hit 69% (base 67%, +14) | n=35 med +18 hit 80% (base 81%, +24) | n=32 med +44 hit 94% (base 95%, +48) |
| PE SB >=2 of 3 (folklore direction) | n=26 med -15 hit 27% (base 33%, -14) | n=26 med -33 hit 8% (base 19%, -24) | n=24 med -44 hit 4% (base 5%, -48) | n=26 med -15 hit 27% (base 33%, -14) | n=26 med -33 hit 8% (base 19%, -24) | n=24 med -44 hit 4% (base 5%, -48) |
| CE LB >=2 of 3 (folklore direction) | n=27 med -17 hit 15% (base 33%, -14) | n=27 med -29 hit 7% (base 19%, -24) | n=27 med -62 hit 7% (base 5%, -48) | n=27 med -17 hit 15% (base 33%, -14) | n=27 med -29 hit 7% (base 19%, -24) | n=27 med -62 hit 7% (base 5%, -48) |
| PE LB >=2 of 3 (folklore direction) | n=31 med +18 hit 74% (base 67%, +14) | n=31 med +28 hit 87% (base 81%, +24) | n=27 med +40 hit 96% (base 95%, +48) | n=31 med +18 hit 74% (base 67%, +14) | n=31 med +28 hit 87% (base 81%, +24) | n=27 med +40 hit 96% (base 95%, +48) |
| CE SC >=2 of 3 (folklore direction) | n=5 med -32 hit 0% (base 33%, -14) | n=5 med -44 hit 0% (base 19%, -24) | n=5 med -40 hit 0% (base 5%, -48) | n=5 med -32 hit 0% (base 33%, -14) | n=5 med -44 hit 0% (base 19%, -24) | n=5 med -40 hit 0% (base 5%, -48) |
| PE SC >=2 of 3 (folklore direction) | n=23 med +12 hit 70% (base 67%, +14) | n=23 med +19 hit 83% (base 81%, +24) | n=20 med +49 hit 95% (base 95%, +48) | n=23 med +12 hit 70% (base 67%, +14) | n=23 med +19 hit 83% (base 81%, +24) | n=20 med +49 hit 95% (base 95%, +48) |
| CE LU >=2 of 3 (folklore direction) | n=8 med +13 hit 62% (base 67%, +14) | n=8 med +26 hit 75% (base 81%, +24) | n=6 med +49 hit 100% (base 95%, +48) | n=8 med +13 hit 62% (base 67%, +14) | n=8 med +26 hit 75% (base 81%, +24) | n=6 med +49 hit 100% (base 95%, +48) |
| PE LU >=2 of 3 (folklore direction) | n=19 med -22 hit 16% (base 33%, -14) | n=19 med -31 hit 11% (base 19%, -24) | n=18 med -69 hit 0% (base 5%, -48) | n=19 med -22 hit 16% (base 33%, -14) | n=19 med -31 hit 11% (base 19%, -24) | n=18 med -69 hit 0% (base 5%, -48) |

### RESIDUAL -- OI up + premium residual (writers vs buyers) (Flow) · likh rahe ya kharid rahe
_OI up and premium below its delta-implied path = writers initiated (calls: bearish, puts: bullish)_  
variants tried: 4; best on train: **resid thr 2.0 direct**; verdict: **EARNS A PLACE (hypothesis; forward pass bar applies)**
holdout 30 min: n=62 hit 56% vs base 46% (+10 pts), median +6 vs -4 (+11 pts); train hit lift +10 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| resid thr 0.0 direct | n=79 med +5 hit 54% (base 49%, -0) | n=79 med +2 hit 53% (base 49%, -1) | n=76 med -11 hit 49% (base 48%, -11) | n=79 med +5 hit 54% (base 49%, -0) | n=79 med +2 hit 53% (base 49%, -1) | n=76 med -11 hit 49% (base 48%, -11) |
| resid thr 0.0 contrarian | n=79 med -5 hit 46% (base 51%, +0) | n=79 med -2 hit 47% (base 51%, +1) | n=76 med +11 hit 51% (base 52%, +11) | n=79 med -5 hit 46% (base 51%, +0) | n=79 med -2 hit 47% (base 51%, +1) | n=76 med +11 hit 51% (base 52%, +11) |
| resid thr 2.0 direct | n=62 med +5 hit 60% (base 48%, -1) | n=62 med +6 hit 56% (base 46%, -4) | n=56 med -15 hit 45% (base 44%, -14) | n=62 med +5 hit 60% (base 48%, -1) | n=62 med +6 hit 56% (base 46%, -4) | n=56 med -15 hit 45% (base 44%, -14) |
| resid thr 2.0 contrarian | n=62 med -5 hit 40% (base 52%, +1) | n=62 med -6 hit 44% (base 54%, +4) | n=56 med +15 hit 55% (base 56%, +14) | n=62 med -5 hit 40% (base 52%, +1) | n=62 med -6 hit 44% (base 54%, +4) | n=56 med +15 hit 55% (base 56%, +14) |

### SPURT -- OI spurt: one strike takes most of a side's new OI, near price (Flow) · ek strike pe bheed
_direct: call spurt just above = fresh resistance; put spurt just below = fresh support_  
variants tried: 8; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| share>=0.4 within 1 step direct | n=8 med -6 hit 50% (base 33%, -14) | n=8 med -15 hit 25% (base 19%, -24) | n=7 med -48 hit 0% (base 5%, -48) | n=8 med -6 hit 50% (base 33%, -14) | n=8 med -15 hit 25% (base 19%, -24) | n=7 med -48 hit 0% (base 5%, -48) |
| share>=0.4 within 1 step contrarian | n=8 med +6 hit 50% (base 67%, +14) | n=8 med +15 hit 75% (base 81%, +24) | n=7 med +48 hit 100% (base 95%, +48) | n=8 med +6 hit 50% (base 67%, +14) | n=8 med +15 hit 75% (base 81%, +24) | n=7 med +48 hit 100% (base 95%, +48) |
| share>=0.4 within 2 step direct | n=22 med -0 hit 50% (base 33%, -14) | n=22 med -8 hit 32% (base 19%, -24) | n=21 med -25 hit 19% (base 5%, -48) | n=22 med -0 hit 50% (base 33%, -14) | n=22 med -8 hit 32% (base 19%, -24) | n=21 med -25 hit 19% (base 5%, -48) |
| share>=0.4 within 2 step contrarian | n=22 med +0 hit 50% (base 67%, +14) | n=22 med +8 hit 68% (base 81%, +24) | n=21 med +25 hit 81% (base 95%, +48) | n=22 med +0 hit 50% (base 67%, +14) | n=22 med +8 hit 68% (base 81%, +24) | n=21 med +25 hit 81% (base 95%, +48) |
| share>=0.6 within 1 step direct | n=5 med -13 hit 40% (base 33%, -14) | n=5 med -0 hit 40% (base 19%, -24) | n=4 med -52 hit 0% (base 5%, -48) | n=5 med -13 hit 40% (base 33%, -14) | n=5 med -0 hit 40% (base 19%, -24) | n=4 med -52 hit 0% (base 5%, -48) |
| share>=0.6 within 1 step contrarian | n=5 med +13 hit 60% (base 67%, +14) | n=5 med +0 hit 60% (base 81%, +24) | n=4 med +52 hit 100% (base 95%, +48) | n=5 med +13 hit 60% (base 67%, +14) | n=5 med +0 hit 60% (base 81%, +24) | n=4 med +52 hit 100% (base 95%, +48) |
| share>=0.6 within 2 step direct | n=17 med -3 hit 47% (base 33%, -14) | n=17 med -1 hit 41% (base 19%, -24) | n=16 med -33 hit 25% (base 5%, -48) | n=17 med -3 hit 47% (base 33%, -14) | n=17 med -1 hit 41% (base 19%, -24) | n=16 med -33 hit 25% (base 5%, -48) |
| share>=0.6 within 2 step contrarian | n=17 med +3 hit 53% (base 67%, +14) | n=17 med +1 hit 59% (base 81%, +24) | n=16 med +33 hit 75% (base 95%, +48) | n=17 med +3 hit 53% (base 67%, +14) | n=17 med +1 hit 59% (base 81%, +24) | n=16 med +33 hit 75% (base 95%, +48) |

### FRESH -- Fresh OI at a strike that was nearly empty at 09:15 (Positioning) · naya strike
_the day's writers chose this strike: call side above = cap, put side below = floor_  
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| fresh strike within 1 step direct | n=12 med -9 hit 42% (base 47%, -1) | n=12 med -20 hit 33% (base 45%, -6) | n=12 med -38 hit 42% (base 42%, -14) | n=12 med -9 hit 42% (base 47%, -1) | n=12 med -20 hit 33% (base 45%, -6) | n=12 med -38 hit 42% (base 42%, -14) |
| fresh strike within 1 step contrarian | n=12 med +9 hit 58% (base 53%, +1) | n=12 med +20 hit 67% (base 55%, +6) | n=12 med +38 hit 58% (base 58%, +16) | n=12 med +9 hit 58% (base 53%, +1) | n=12 med +20 hit 67% (base 55%, +6) | n=12 med +38 hit 58% (base 58%, +16) |
| fresh strike within 2 step direct | n=23 med -5 hit 48% (base 55%, +3) | n=23 med -1 hit 48% (base 59%, +9) | n=23 med +36 hit 65% (base 64%, +26) | n=23 med -5 hit 48% (base 55%, +3) | n=23 med -1 hit 48% (base 59%, +9) | n=23 med +36 hit 65% (base 64%, +26) |
| fresh strike within 2 step contrarian | n=23 med +5 hit 52% (base 45%, -3) | n=23 med +1 hit 52% (base 41%, -9) | n=23 med -36 hit 35% (base 36%, -26) | n=23 med +5 hit 52% (base 45%, -3) | n=23 med +1 hit 52% (base 41%, -9) | n=23 med -36 hit 35% (base 36%, -26) |

### WALL-RANGE -- Position inside the OI range [put wall, call wall] (Walls) · deewar ke paas
_bounce: near the put wall = support = up; break: walls fail_  
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| near wall edge 0.15 bounce | n=3 med -37 hit 0% (base 33%, -14) | n=3 med -37 hit 0% (base 19%, -24) | n=3 med -62 hit 0% (base 5%, -48) | n=3 med -37 hit 0% (base 33%, -14) | n=3 med -37 hit 0% (base 19%, -24) | n=3 med -62 hit 0% (base 5%, -48) |
| near wall edge 0.15 break | n=3 med +37 hit 100% (base 67%, +14) | n=3 med +37 hit 100% (base 81%, +24) | n=3 med +62 hit 100% (base 95%, +48) | n=3 med +37 hit 100% (base 67%, +14) | n=3 med +37 hit 100% (base 81%, +24) | n=3 med +62 hit 100% (base 95%, +48) |
| near wall edge 0.3 bounce | n=12 med -19 hit 42% (base 33%, -14) | n=12 med -28 hit 17% (base 19%, -24) | n=12 med -48 hit 8% (base 5%, -48) | n=12 med -19 hit 42% (base 33%, -14) | n=12 med -28 hit 17% (base 19%, -24) | n=12 med -48 hit 8% (base 5%, -48) |
| near wall edge 0.3 break | n=12 med +19 hit 58% (base 67%, +14) | n=12 med +28 hit 83% (base 81%, +24) | n=12 med +48 hit 92% (base 95%, +48) | n=12 med +19 hit 58% (base 67%, +14) | n=12 med +28 hit 83% (base 81%, +24) | n=12 med +48 hit 92% (base 95%, +48) |

### WALL-SHIFT -- Wall migration (call wall up / put wall up = bullish) (Walls) · deewar khisak rahi
_MenthorQ shift rule; Indian 'OI shift'_  
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| wall moved in last 15m direct | n=6 med +22 hit 67% (base 67%, +14) | n=6 med +21 hit 83% (base 81%, +24) | n=6 med +59 hit 100% (base 95%, +48) | n=6 med +22 hit 67% (base 67%, +14) | n=6 med +21 hit 83% (base 81%, +24) | n=6 med +59 hit 100% (base 95%, +48) |
| wall moved in last 15m contrarian | n=6 med -22 hit 33% (base 33%, -14) | n=6 med -21 hit 17% (base 19%, -24) | n=6 med -59 hit 0% (base 5%, -48) | n=6 med -22 hit 33% (base 33%, -14) | n=6 med -21 hit 17% (base 19%, -24) | n=6 med -59 hit 0% (base 5%, -48) |
| wall moved in last 30m direct | n=7 med +27 hit 71% (base 67%, +14) | n=7 med +26 hit 86% (base 81%, +24) | n=7 med +40 hit 86% (base 95%, +48) | n=7 med +27 hit 71% (base 67%, +14) | n=7 med +26 hit 86% (base 81%, +24) | n=7 med +40 hit 86% (base 95%, +48) |
| wall moved in last 30m contrarian | n=7 med -27 hit 29% (base 33%, -14) | n=7 med -26 hit 14% (base 19%, -24) | n=7 med -40 hit 14% (base 5%, -48) | n=7 med -27 hit 29% (base 33%, -14) | n=7 med -26 hit 14% (base 19%, -24) | n=7 med -40 hit 14% (base 5%, -48) |

### WALL-UNWIND -- Wall unwinding near price = breakout (Quantsapp); building = holds (Walls) · deewar toot rahi / ban rahi
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| wall dOI10 near price (1 step) direct | n=16 med -8 hit 38% (base 50%, +0) | n=16 med -6 hit 38% (base 50%, +0) | n=11 med -10 hit 45% (base 50%, +5) | n=16 med -8 hit 38% (base 50%, +0) | n=16 med -6 hit 38% (base 50%, +0) | n=11 med -10 hit 45% (base 50%, +5) |
| wall dOI10 near price (1 step) contrarian | n=16 med +8 hit 62% (base 50%, +0) | n=16 med +6 hit 62% (base 50%, +0) | n=11 med +10 hit 55% (base 50%, +5) | n=16 med +8 hit 62% (base 50%, +0) | n=16 med +6 hit 62% (base 50%, +0) | n=11 med +10 hit 55% (base 50%, +5) |
| wall dOI10 near price (2 step) direct | n=22 med -3 hit 45% (base 47%, -2) | n=22 med -11 hit 32% (base 44%, -6) | n=17 med -21 hit 35% (base 42%, -16) | n=22 med -3 hit 45% (base 47%, -2) | n=22 med -11 hit 32% (base 44%, -6) | n=17 med -21 hit 35% (base 42%, -16) |
| wall dOI10 near price (2 step) contrarian | n=22 med +3 hit 55% (base 53%, +2) | n=22 med +11 hit 68% (base 56%, +6) | n=17 med +21 hit 65% (base 58%, +16) | n=22 med +3 hit 55% (base 53%, +2) | n=22 med +11 hit 68% (base 56%, +6) | n=17 med +21 hit 65% (base 58%, +16) |

### OI-WEIGHTED -- OI-weighted strikes / OI-implied range (Positioning) · OI ka centre
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| outside [PWS,CWS] direct | n=19 med -8 hit 47% (base 33%, -14) | n=19 med -25 hit 21% (base 19%, -24) | n=19 med -67 hit 0% (base 5%, -48) | n=19 med -8 hit 47% (base 33%, -14) | n=19 med -25 hit 21% (base 19%, -24) | n=19 med -67 hit 0% (base 5%, -48) |
| toward OI midpoint (>0.2%) direct | n=19 med -14 hit 21% (base 33%, -14) | n=19 med -30 hit 11% (base 19%, -24) | n=19 med -66 hit 0% (base 5%, -48) | n=19 med -14 hit 21% (base 33%, -14) | n=19 med -30 hit 11% (base 19%, -24) | n=19 med -66 hit 0% (base 5%, -48) |
| outside [PWS,CWS] contrarian | n=19 med +8 hit 53% (base 67%, +14) | n=19 med +25 hit 79% (base 81%, +24) | n=19 med +67 hit 100% (base 95%, +48) | n=19 med +8 hit 53% (base 67%, +14) | n=19 med +25 hit 79% (base 81%, +24) | n=19 med +67 hit 100% (base 95%, +48) |
| toward OI midpoint (>0.2%) contrarian | n=19 med +14 hit 79% (base 67%, +14) | n=19 med +30 hit 89% (base 81%, +24) | n=19 med +66 hit 100% (base 95%, +48) | n=19 med +14 hit 79% (base 67%, +14) | n=19 med +30 hit 89% (base 81%, +24) | n=19 med +66 hit 100% (base 95%, +48) |

### MAXPAIN -- Max pain pull (Pinning) · max pain ki taraf
_toward: price drifts to max pain; away: contrarian_  
variants tried: 8; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| any dist>0.2% toward | n=20 med -15 hit 25% (base 33%, -14) | n=20 med -30 hit 10% (base 19%, -24) | n=20 med -64 hit 5% (base 5%, -48) | n=20 med -15 hit 25% (base 33%, -14) | n=20 med -30 hit 10% (base 19%, -24) | n=20 med -64 hit 5% (base 5%, -48) |
| any dist>0.2% away | n=20 med +15 hit 75% (base 67%, +14) | n=20 med +30 hit 90% (base 81%, +24) | n=20 med +64 hit 95% (base 95%, +48) | n=20 med +15 hit 75% (base 67%, +14) | n=20 med +30 hit 90% (base 81%, +24) | n=20 med +64 hit 95% (base 95%, +48) |
| any dist>0.5% toward | n=12 med -12 hit 42% (base 33%, -14) | n=12 med -23 hit 17% (base 19%, -24) | n=12 med -53 hit 0% (base 5%, -48) | n=12 med -12 hit 42% (base 33%, -14) | n=12 med -23 hit 17% (base 19%, -24) | n=12 med -53 hit 0% (base 5%, -48) |
| any dist>0.5% away | n=12 med +12 hit 58% (base 67%, +14) | n=12 med +23 hit 83% (base 81%, +24) | n=12 med +53 hit 100% (base 95%, +48) | n=12 med +12 hit 58% (base 67%, +14) | n=12 med +23 hit 83% (base 81%, +24) | n=12 med +53 hit 100% (base 95%, +48) |
| expiry pm dist>0.2% toward | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |
| expiry pm dist>0.2% away | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |
| expiry pm dist>0.5% toward | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |
| expiry pm dist>0.5% away | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |

### TRAPPED -- Trapped inventory: OI written OTM now ITM (Trapped) · fansa hua maal
_continuation: trapped call writers cover = fuel upward; reversal: they are the ones who defend_  
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| trapped ratio>=2.0 continuation | n=27 med +1 hit 52% (base 62%, +12) | n=27 med +12 hit 67% (base 72%, +18) | n=25 med +39 hit 80% (base 82%, +39) | n=27 med +1 hit 52% (base 62%, +12) | n=27 med +12 hit 67% (base 72%, +18) | n=25 med +39 hit 80% (base 82%, +39) |
| trapped ratio>=2.0 reversal | n=27 med -1 hit 48% (base 38%, -12) | n=27 med -12 hit 33% (base 28%, -18) | n=25 med -39 hit 20% (base 18%, -39) | n=27 med -1 hit 48% (base 38%, -12) | n=27 med -12 hit 33% (base 28%, -18) | n=25 med -39 hit 20% (base 18%, -39) |
| trapped ratio>=4.0 continuation | n=27 med +1 hit 52% (base 62%, +12) | n=27 med +12 hit 67% (base 72%, +18) | n=25 med +39 hit 80% (base 82%, +39) | n=27 med +1 hit 52% (base 62%, +12) | n=27 med +12 hit 67% (base 72%, +18) | n=25 med +39 hit 80% (base 82%, +39) |
| trapped ratio>=4.0 reversal | n=27 med -1 hit 48% (base 38%, -12) | n=27 med -12 hit 33% (base 28%, -18) | n=25 med -39 hit 20% (base 18%, -39) | n=27 med -1 hit 48% (base 38%, -12) | n=27 med -12 hit 33% (base 28%, -18) | n=25 med -39 hit 20% (base 18%, -39) |

### GFLIP -- Gamma flip: above = positive gamma (dealer conv.) (Dealer) · gamma palat level
_dealer: above flip = supportive hedging = up-drift; writer: Indian writers are short gamma either side, so sign flips_  
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| dealer conv, dist>0.2% | n=19 med -22 hit 26% (base 33%, -14) | n=19 med -32 hit 21% (base 19%, -24) | n=19 med -66 hit 5% (base 5%, -48) | n=19 med -22 hit 26% (base 33%, -14) | n=19 med -32 hit 21% (base 19%, -24) | n=19 med -66 hit 5% (base 5%, -48) |
| dealer conv, dist>0.5% | n=19 med -23 hit 37% (base 33%, -14) | n=19 med -27 hit 16% (base 19%, -24) | n=19 med -56 hit 0% (base 5%, -48) | n=19 med -23 hit 37% (base 33%, -14) | n=19 med -27 hit 16% (base 19%, -24) | n=19 med -56 hit 0% (base 5%, -48) |
| writer conv, dist>0.2% | n=19 med +22 hit 74% (base 67%, +14) | n=19 med +32 hit 79% (base 81%, +24) | n=19 med +66 hit 95% (base 95%, +48) | n=19 med +22 hit 74% (base 67%, +14) | n=19 med +32 hit 79% (base 81%, +24) | n=19 med +66 hit 95% (base 95%, +48) |
| writer conv, dist>0.5% | n=19 med +23 hit 63% (base 67%, +14) | n=19 med +27 hit 84% (base 81%, +24) | n=19 med +56 hit 100% (base 95%, +48) | n=19 med +23 hit 63% (base 67%, +14) | n=19 med +27 hit 84% (base 81%, +24) | n=19 med +56 hit 100% (base 95%, +48) |

### VANNA -- Vanna flow: IV change x vanna book -> hedge flow (Dealer) · IV girne pe kharid
variants tried: 4; best on train: **writer conv, |dIV10|>0.05**; verdict: **weak lead (watch forward)**
holdout 30 min: n=57 hit 60% vs base 49% (+10 pts), median +7 vs -0 (+7 pts); train hit lift +10 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| dealer conv, |dIV10|>0.05 | n=57 med -5 hit 44% (base 50%, +0) | n=57 med -7 hit 40% (base 51%, +0) | n=54 med -5 hit 50% (base 51%, +10) | n=57 med -5 hit 44% (base 50%, +0) | n=57 med -7 hit 40% (base 51%, +0) | n=54 med -5 hit 50% (base 51%, +10) |
| dealer conv, |dIV10|>0.15 | n=47 med -9 hit 36% (base 51%, +0) | n=47 med -4 hit 47% (base 52%, +2) | n=42 med -11 hit 45% (base 53%, +12) | n=47 med -9 hit 36% (base 51%, +0) | n=47 med -4 hit 47% (base 52%, +2) | n=42 med -11 hit 45% (base 53%, +12) |
| writer conv, |dIV10|>0.05 | n=57 med +5 hit 56% (base 50%, -0) | n=57 med +7 hit 60% (base 49%, -0) | n=54 med +5 hit 50% (base 49%, -10) | n=57 med +5 hit 56% (base 50%, -0) | n=57 med +7 hit 60% (base 49%, -0) | n=54 med +5 hit 50% (base 49%, -10) |
| writer conv, |dIV10|>0.15 | n=47 med +9 hit 64% (base 49%, -0) | n=47 med +4 hit 53% (base 48%, -2) | n=42 med +11 hit 55% (base 47%, -12) | n=47 med +9 hit 64% (base 49%, -0) | n=47 med +4 hit 53% (base 48%, -2) | n=42 med +11 hit 55% (base 47%, -12) |

### CHARM -- Charm flow: delta decay of the book -> hedge flow into close (Dealer) · time decay ka hedge
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| dealer conv, any | n=23 med -14 hit 30% (base 33%, -14) | n=23 med -24 hit 13% (base 19%, -24) | n=21 med -57 hit 5% (base 5%, -48) | n=23 med -14 hit 30% (base 33%, -14) | n=23 med -24 hit 13% (base 19%, -24) | n=21 med -57 hit 5% (base 5%, -48) |
| dealer conv, pm dte<=1 | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |
| writer conv, any | n=23 med +14 hit 70% (base 67%, +14) | n=23 med +24 hit 87% (base 81%, +24) | n=21 med +57 hit 95% (base 95%, +48) | n=23 med +14 hit 70% (base 67%, +14) | n=23 med +24 hit 87% (base 81%, +24) | n=21 med +57 hit 95% (base 95%, +48) |
| writer conv, pm dte<=1 | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |

### DEX -- Delta-weighted OI (writer book delta) (Dealer) · writer ka delta
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| writer long = bullish, |x|>0.1 | n=7 med -15 hit 43% (base 33%, -14) | n=7 med -15 hit 43% (base 19%, -24) | n=7 med -50 hit 0% (base 5%, -48) | n=7 med -15 hit 43% (base 33%, -14) | n=7 med -15 hit 43% (base 19%, -24) | n=7 med -50 hit 0% (base 5%, -48) |
| writer long = bullish, |x|>0.3 | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |
| writer long = sell futures, |x|>0.1 | n=7 med +15 hit 57% (base 67%, +14) | n=7 med +15 hit 57% (base 81%, +24) | n=7 med +50 hit 100% (base 95%, +48) | n=7 med +15 hit 57% (base 67%, +14) | n=7 med +15 hit 57% (base 81%, +24) | n=7 med +50 hit 100% (base 95%, +48) |
| writer long = sell futures, |x|>0.3 | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |

### TILT -- Call/put tilt near the money (SpotGamma tilt, contrarian at extremes) (Dealer) · call-put jhukav
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| tilt thr 1.5 direct | n=7 med -16 hit 43% (base 33%, -14) | n=7 med -8 hit 29% (base 19%, -24) | n=7 med -50 hit 0% (base 5%, -48) | n=7 med -16 hit 43% (base 33%, -14) | n=7 med -8 hit 29% (base 19%, -24) | n=7 med -50 hit 0% (base 5%, -48) |
| tilt thr 1.5 contrarian | n=7 med +16 hit 57% (base 67%, +14) | n=7 med +8 hit 71% (base 81%, +24) | n=7 med +50 hit 100% (base 95%, +48) | n=7 med +16 hit 57% (base 67%, +14) | n=7 med +8 hit 71% (base 81%, +24) | n=7 med +50 hit 100% (base 95%, +48) |
| tilt thr 3.0 direct | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |
| tilt thr 3.0 contrarian | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |

### IV-PRICE -- IV change against the price move (Vol) · IV aur price saath ya ulta
variants tried: 8; best on train: **dIV10 thr 0.1 chase=fade**; verdict: **EARNS A PLACE (hypothesis; forward pass bar applies)**
holdout 30 min: n=30 hit 30% vs base 19% (+11 pts), median -11 vs -24 (+13 pts); train hit lift +11 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| dIV10 thr 0.1 chase=fade | n=30 med -7 hit 43% (base 33%, -14) | n=30 med -11 hit 30% (base 19%, -24) | n=28 med -37 hit 7% (base 5%, -48) | n=30 med -7 hit 43% (base 33%, -14) | n=30 med -11 hit 30% (base 19%, -24) | n=28 med -37 hit 7% (base 5%, -48) |
| dIV10 thr 0.1 chase=continue | n=30 med +7 hit 57% (base 67%, +14) | n=30 med +11 hit 70% (base 81%, +24) | n=28 med +37 hit 93% (base 95%, +48) | n=30 med +7 hit 57% (base 67%, +14) | n=30 med +11 hit 70% (base 81%, +24) | n=28 med +37 hit 93% (base 95%, +48) |
| dIV10 thr 0.3 chase=fade | n=22 med -6 hit 45% (base 33%, -14) | n=22 med -12 hit 23% (base 19%, -24) | n=20 med -39 hit 10% (base 5%, -48) | n=22 med -6 hit 45% (base 33%, -14) | n=22 med -12 hit 23% (base 19%, -24) | n=20 med -39 hit 10% (base 5%, -48) |
| dIV10 thr 0.3 chase=continue | n=22 med +6 hit 55% (base 67%, +14) | n=22 med +12 hit 77% (base 81%, +24) | n=20 med +39 hit 90% (base 95%, +48) | n=22 med +6 hit 55% (base 67%, +14) | n=22 med +12 hit 77% (base 81%, +24) | n=20 med +39 hit 90% (base 95%, +48) |
| dIV30 thr 0.1 chase=fade | n=37 med -8 hit 35% (base 39%, -12) | n=37 med -24 hit 32% (base 29%, -17) | n=34 med -38 hit 24% (base 19%, -38) | n=37 med -8 hit 35% (base 39%, -12) | n=37 med -24 hit 32% (base 29%, -17) | n=34 med -38 hit 24% (base 19%, -38) |
| dIV30 thr 0.1 chase=continue | n=37 med +8 hit 65% (base 61%, +12) | n=37 med +24 hit 68% (base 71%, +17) | n=34 med +38 hit 76% (base 81%, +38) | n=37 med +8 hit 65% (base 61%, +12) | n=37 med +24 hit 68% (base 71%, +17) | n=34 med +38 hit 76% (base 81%, +38) |
| dIV30 thr 0.3 chase=fade | n=17 med -18 hit 29% (base 33%, -14) | n=17 med -27 hit 18% (base 19%, -24) | n=14 med -53 hit 0% (base 5%, -48) | n=17 med -18 hit 29% (base 33%, -14) | n=17 med -27 hit 18% (base 19%, -24) | n=14 med -53 hit 0% (base 5%, -48) |
| dIV30 thr 0.3 chase=continue | n=17 med +18 hit 71% (base 67%, +14) | n=17 med +27 hit 82% (base 81%, +24) | n=14 med +53 hit 100% (base 95%, +48) | n=17 med +18 hit 71% (base 67%, +14) | n=17 med +27 hit 82% (base 81%, +24) | n=14 med +53 hit 100% (base 95%, +48) |

### SKEW -- Skew change (puts richer = bearish; Chordia: paid put buying = bullish) (Vol) · put mehenge ho rahe
variants tried: 8; best on train: **skew2 30m change thr 0.3 direct**; verdict: **noise**
holdout 30 min: n=49 hit 41% vs base 40% (+0 pts), median -9 vs -9 (-0 pts); train hit lift +0 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| skew2 30m change thr 0.3 direct | n=49 med +3 hit 57% (base 45%, -3) | n=49 med -9 hit 41% (base 40%, -9) | n=49 med -22 hit 37% (base 36%, -26) | n=49 med +3 hit 57% (base 45%, -3) | n=49 med -9 hit 41% (base 40%, -9) | n=49 med -22 hit 37% (base 36%, -26) |
| skew2 30m change thr 0.3 contrarian (Chordia) | n=49 med -3 hit 43% (base 55%, +3) | n=49 med +9 hit 59% (base 60%, +9) | n=49 med +22 hit 63% (base 64%, +26) | n=49 med -3 hit 43% (base 55%, +3) | n=49 med +9 hit 59% (base 60%, +9) | n=49 med +22 hit 63% (base 64%, +26) |
| skew2 30m change thr 0.8 direct | n=10 med -7 hit 30% (base 40%, -10) | n=10 med -22 hit 20% (base 31%, -16) | n=10 med -20 hit 20% (base 23%, -36) | n=10 med -7 hit 30% (base 40%, -10) | n=10 med -22 hit 20% (base 31%, -16) | n=10 med -20 hit 20% (base 23%, -36) |
| skew2 30m change thr 0.8 contrarian (Chordia) | n=10 med +7 hit 70% (base 60%, +10) | n=10 med +22 hit 80% (base 69%, +16) | n=10 med +20 hit 80% (base 77%, +36) | n=10 med +7 hit 70% (base 60%, +10) | n=10 med +22 hit 80% (base 69%, +16) | n=10 med +20 hit 80% (base 77%, +36) |
| skew25 30m change thr 0.3 direct | n=14 med +17 hit 93% (base 45%, -3) | n=14 med +15 hit 57% (base 41%, -9) | n=14 med -28 hit 43% (base 37%, -26) | n=14 med +17 hit 93% (base 45%, -3) | n=14 med +15 hit 57% (base 41%, -9) | n=14 med -28 hit 43% (base 37%, -26) |
| skew25 30m change thr 0.3 contrarian (Chordia) | n=14 med -17 hit 7% (base 55%, +3) | n=14 med -15 hit 43% (base 59%, +9) | n=14 med +28 hit 57% (base 63%, +21) | n=14 med -17 hit 7% (base 55%, +3) | n=14 med -15 hit 43% (base 59%, +9) | n=14 med +28 hit 57% (base 63%, +21) |
| skew25 30m change thr 0.8 direct | n=1 med +23 hit 100% (base 67%, +14) | n=1 med +30 hit 100% (base 81%, +24) | n=1 med +32 hit 100% (base 95%, +48) | n=1 med +23 hit 100% (base 67%, +14) | n=1 med +30 hit 100% (base 81%, +24) | n=1 med +32 hit 100% (base 95%, +48) |
| skew25 30m change thr 0.8 contrarian (Chordia) | n=1 med -23 hit 0% (base 33%, -14) | n=1 med -30 hit 0% (base 19%, -24) | n=1 med -32 hit 0% (base 5%, -48) | n=1 med -23 hit 0% (base 33%, -14) | n=1 med -30 hit 0% (base 19%, -24) | n=1 med -32 hit 0% (base 5%, -48) |

### IV-OI -- IV vs OI per side: supply (writing) vs demand (buying) (Vol) · supply ya demand
variants tried: 2; best on train: **OI up x IV direct**; verdict: **noise**
holdout 30 min: n=89 hit 54% vs base 49% (+5 pts), median +4 vs -1 (+6 pts); train hit lift +5 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| OI up x IV direct | n=89 med -1 hit 48% (base 49%, -0) | n=89 med +4 hit 54% (base 49%, -1) | n=85 med -5 hit 48% (base 48%, -10) | n=89 med -1 hit 48% (base 49%, -0) | n=89 med +4 hit 54% (base 49%, -1) | n=85 med -5 hit 48% (base 48%, -10) |
| OI up x IV contrarian | n=89 med +1 hit 52% (base 51%, +0) | n=89 med -4 hit 46% (base 51%, +1) | n=85 med +5 hit 52% (base 52%, +10) | n=89 med +1 hit 52% (base 51%, +0) | n=89 med -4 hit 46% (base 51%, +1) | n=85 med +5 hit 52% (base 52%, +10) |

### EM-USED -- Expected move (straddle) used up -> fade (Vol) · range khatam
variants tried: 6; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| EM=straddle/0.8, used>=80% -> fade | n=7 med -11 hit 29% (base 33%, -14) | n=7 med -5 hit 29% (base 19%, -24) | n=5 med -21 hit 0% (base 5%, -48) | n=7 med -11 hit 29% (base 33%, -14) | n=7 med -5 hit 29% (base 19%, -24) | n=5 med -21 hit 0% (base 5%, -48) |
| EM=straddle/0.8, used>=100% -> fade | n=2 med -29 hit 0% (base 33%, -14) | n=2 med -28 hit 0% (base 19%, -24) | n=0 | n=2 med -29 hit 0% (base 33%, -14) | n=2 med -28 hit 0% (base 19%, -24) | n=0 |
| EM=straddle/1.0, used>=80% -> fade | n=11 med -19 hit 27% (base 33%, -14) | n=11 med -24 hit 27% (base 19%, -24) | n=9 med -34 hit 22% (base 5%, -48) | n=11 med -19 hit 27% (base 33%, -14) | n=11 med -24 hit 27% (base 19%, -24) | n=9 med -34 hit 22% (base 5%, -48) |
| EM=straddle/1.0, used>=100% -> fade | n=7 med -11 hit 29% (base 33%, -14) | n=7 med -5 hit 29% (base 19%, -24) | n=5 med -21 hit 0% (base 5%, -48) | n=7 med -11 hit 29% (base 33%, -14) | n=7 med -5 hit 29% (base 19%, -24) | n=5 med -21 hit 0% (base 5%, -48) |
| EM=straddle/1.25, used>=80% -> fade | n=15 med -17 hit 33% (base 33%, -14) | n=15 med -18 hit 27% (base 19%, -24) | n=13 med -48 hit 8% (base 5%, -48) | n=15 med -17 hit 33% (base 33%, -14) | n=15 med -18 hit 27% (base 19%, -24) | n=13 med -48 hit 8% (base 5%, -48) |
| EM=straddle/1.25, used>=100% -> fade | n=11 med -19 hit 27% (base 33%, -14) | n=11 med -24 hit 27% (base 19%, -24) | n=9 med -34 hit 22% (base 5%, -48) | n=11 med -19 hit 27% (base 33%, -14) | n=11 med -24 hit 27% (base 19%, -24) | n=9 med -34 hit 22% (base 5%, -48) |

### STRADDLE-DECAY -- ATM straddle vs its open value (Vol) · straddle gal raha ya badh raha
variants tried: 2; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| decay<0.9 fade / expand>1.1 continue | n=10 med -7 hit 40% (base 67%, +14) | n=10 med +4 hit 90% (base 81%, +24) | n=10 med +19 hit 100% (base 95%, +48) | n=10 med -7 hit 40% (base 67%, +14) | n=10 med +4 hit 90% (base 81%, +24) | n=10 med +19 hit 100% (base 95%, +48) |
| decay<0.8 fade / expand>1.1 continue | n=10 med -7 hit 40% (base 67%, +14) | n=10 med +4 hit 90% (base 81%, +24) | n=10 med +19 hit 100% (base 95%, +48) | n=10 med -7 hit 40% (base 67%, +14) | n=10 med +4 hit 90% (base 81%, +24) | n=10 med +19 hit 100% (base 95%, +48) |

### PARITY -- Synthetic future (K+C-P) vs futures (Vol) · option ka bhav vs future
_Cremers-Weinbaum direct: calls rich = up; Muravyev: a parity gap is option mispricing, not a forecast_  
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| synth-fut > 5 pts direct | n=23 med +14 hit 70% (base 67%, +14) | n=23 med +24 hit 87% (base 81%, +24) | n=21 med +57 hit 95% (base 95%, +48) | n=23 med +14 hit 70% (base 67%, +14) | n=23 med +24 hit 87% (base 81%, +24) | n=21 med +57 hit 95% (base 95%, +48) |
| synth-fut > 5 pts contrarian | n=23 med -14 hit 30% (base 33%, -14) | n=23 med -24 hit 13% (base 19%, -24) | n=21 med -57 hit 5% (base 5%, -48) | n=23 med -14 hit 30% (base 33%, -14) | n=23 med -24 hit 13% (base 19%, -24) | n=21 med -57 hit 5% (base 5%, -48) |
| synth-fut > 15 pts direct | n=23 med +14 hit 70% (base 67%, +14) | n=23 med +24 hit 87% (base 81%, +24) | n=21 med +57 hit 95% (base 95%, +48) | n=23 med +14 hit 70% (base 67%, +14) | n=23 med +24 hit 87% (base 81%, +24) | n=21 med +57 hit 95% (base 95%, +48) |
| synth-fut > 15 pts contrarian | n=23 med -14 hit 30% (base 33%, -14) | n=23 med -24 hit 13% (base 19%, -24) | n=21 med -57 hit 5% (base 5%, -48) | n=23 med -14 hit 30% (base 33%, -14) | n=23 med -24 hit 13% (base 19%, -24) | n=21 med -57 hit 5% (base 5%, -48) |

### FUT-QUAD -- Futures price x OI quadrant (10 min) (Futures) · future mein naya maal ya bhaagna
variants tried: 6; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| buildup thr 0.1% continuation | n=9 med +5 hit 56% (base 59%, +10) | n=9 med -7 hit 44% (base 67%, +15) | n=7 med +20 hit 71% (base 75%, +36) | n=9 med +5 hit 56% (base 59%, +10) | n=9 med -7 hit 44% (base 67%, +15) | n=7 med +20 hit 71% (base 75%, +36) |
| buildup thr 0.1% contrarian | n=9 med -5 hit 44% (base 41%, -10) | n=9 med +7 hit 56% (base 33%, -15) | n=7 med -20 hit 29% (base 25%, -36) | n=9 med -5 hit 44% (base 41%, -10) | n=9 med +7 hit 56% (base 33%, -15) | n=7 med -20 hit 29% (base 25%, -36) |
| covering/unwinding thr 0.1% -> fade | n=4 med +5 hit 75% (base 42%, -8) | n=4 med -60 hit 25% (base 34%, -13) | n=4 med -72 hit 25% (base 27%, -36) | n=4 med +5 hit 75% (base 42%, -8) | n=4 med -60 hit 25% (base 34%, -13) | n=4 med -72 hit 25% (base 27%, -36) |
| buildup thr 0.2% continuation | n=7 med +5 hit 57% (base 52%, +1) | n=7 med -4 hit 43% (base 54%, +4) | n=4 med +0 hit 50% (base 56%, +14) | n=7 med +5 hit 57% (base 52%, +1) | n=7 med -4 hit 43% (base 54%, +4) | n=4 med +0 hit 50% (base 56%, +14) |
| buildup thr 0.2% contrarian | n=7 med -5 hit 43% (base 48%, -1) | n=7 med +4 hit 57% (base 46%, -4) | n=4 med -0 hit 50% (base 44%, -14) | n=7 med -5 hit 43% (base 48%, -1) | n=7 med +4 hit 57% (base 46%, -4) | n=4 med -0 hit 50% (base 44%, -14) |
| covering/unwinding thr 0.2% -> fade | n=0 | n=0 | n=0 | n=0 | n=0 | n=0 |

### BASIS -- Basis (fut - spot) change (Futures) · future ka premium
variants tried: 8; best on train: **basis change 10m > 3 pts widen=bullish**; verdict: **noise**
holdout 30 min: n=126 hit 51% vs base 47% (+4 pts), median +0 vs -4 (+4 pts); train hit lift +4 pts

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| basis change 10m > 3 pts widen=bullish | n=126 med -1 hit 48% (base 48%, -1) | n=126 med +0 hit 51% (base 47%, -4) | n=118 med -10 hit 46% (base 46%, -13) | n=126 med -1 hit 48% (base 48%, -1) | n=126 med +0 hit 51% (base 47%, -4) | n=118 med -10 hit 46% (base 46%, -13) |
| basis change 10m > 3 pts widen=bearish | n=126 med +1 hit 52% (base 52%, +1) | n=126 med -0 hit 49% (base 53%, +4) | n=118 med +10 hit 54% (base 54%, +13) | n=126 med +1 hit 52% (base 52%, +1) | n=126 med -0 hit 49% (base 53%, +4) | n=118 med +10 hit 54% (base 54%, +13) |
| basis change 10m > 8 pts widen=bullish | n=59 med +5 hit 56% (base 46%, -3) | n=59 med -4 hit 46% (base 42%, -7) | n=54 med -15 hit 37% (base 38%, -20) | n=59 med +5 hit 56% (base 46%, -3) | n=59 med -4 hit 46% (base 42%, -7) | n=54 med -15 hit 37% (base 38%, -20) |
| basis change 10m > 8 pts widen=bearish | n=59 med -5 hit 44% (base 54%, +3) | n=59 med +4 hit 54% (base 58%, +7) | n=54 med +15 hit 63% (base 62%, +20) | n=59 med -5 hit 44% (base 54%, +3) | n=59 med +4 hit 54% (base 58%, +7) | n=54 med +15 hit 63% (base 62%, +20) |
| basis change 30m > 3 pts widen=bullish | n=88 med +2 hit 51% (base 47%, -1) | n=88 med -3 hit 48% (base 45%, -6) | n=85 med -19 hit 42% (base 43%, -14) | n=88 med +2 hit 51% (base 47%, -1) | n=88 med -3 hit 48% (base 45%, -6) | n=85 med -19 hit 42% (base 43%, -14) |
| basis change 30m > 3 pts widen=bearish | n=88 med -2 hit 49% (base 53%, +1) | n=88 med +3 hit 52% (base 55%, +4) | n=85 med +19 hit 58% (base 57%, +14) | n=88 med -2 hit 49% (base 53%, +1) | n=88 med +3 hit 52% (base 55%, +4) | n=85 med +19 hit 58% (base 57%, +14) |
| basis change 30m > 8 pts widen=bullish | n=53 med -6 hit 45% (base 43%, -5) | n=53 med -8 hit 40% (base 36%, -11) | n=49 med -25 hit 31% (base 30%, -33) | n=53 med -6 hit 45% (base 43%, -5) | n=53 med -8 hit 40% (base 36%, -11) | n=49 med -25 hit 31% (base 30%, -33) |
| basis change 30m > 8 pts widen=bearish | n=53 med +6 hit 55% (base 57%, +5) | n=53 med +8 hit 60% (base 64%, +11) | n=49 med +25 hit 69% (base 70%, +33) | n=53 med +6 hit 55% (base 57%, +5) | n=53 med +8 hit 60% (base 64%, +11) | n=49 med +25 hit 69% (base 70%, +33) |

### KEY-GAMMA -- Key gamma strike as magnet (Dealer) · gamma ka chumbak
variants tried: 4; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| within 2 steps magnet | n=15 med -0 hit 47% (base 33%, -14) | n=15 med -20 hit 13% (base 19%, -24) | n=15 med -40 hit 0% (base 5%, -48) | n=15 med -0 hit 47% (base 33%, -14) | n=15 med -20 hit 13% (base 19%, -24) | n=15 med -40 hit 0% (base 5%, -48) |
| within 2 steps repel | n=15 med +0 hit 53% (base 67%, +14) | n=15 med +20 hit 87% (base 81%, +24) | n=15 med +40 hit 100% (base 95%, +48) | n=15 med +0 hit 53% (base 67%, +14) | n=15 med +20 hit 87% (base 81%, +24) | n=15 med +40 hit 100% (base 95%, +48) |
| within 4 steps magnet | n=18 med -16 hit 28% (base 33%, -14) | n=18 med -29 hit 6% (base 19%, -24) | n=18 med -66 hit 6% (base 5%, -48) | n=18 med -16 hit 28% (base 33%, -14) | n=18 med -29 hit 6% (base 19%, -24) | n=18 med -66 hit 6% (base 5%, -48) |
| within 4 steps repel | n=18 med +16 hit 72% (base 67%, +14) | n=18 med +29 hit 94% (base 81%, +24) | n=18 med +66 hit 94% (base 95%, +48) | n=18 med +16 hit 72% (base 67%, +14) | n=18 med +29 hit 94% (base 81%, +24) | n=18 med +66 hit 94% (base 95%, +48) |

### OI-ACCEL -- OI acceleration at ATM with the move (Velocity) · OI tez ho raha
variants tried: 2; best on train: **None**; verdict: **insufficient n (train)**

| variant | train 15 | train 30 | train 60 | holdout 15 | holdout 30 | holdout 60 |
|---|---|---|---|---|---|---|
| ATM OI accelerating x1.5 continuation | n=16 med -7 hit 44% (base 54%, +3) | n=16 med +2 hit 56% (base 58%, +7) | n=15 med +16 hit 60% (base 61%, +20) | n=16 med -7 hit 44% (base 54%, +3) | n=16 med +2 hit 56% (base 58%, +7) | n=15 med +16 hit 60% (base 61%, +20) |
| ATM OI accelerating x1.5 reversal | n=16 med +7 hit 56% (base 46%, -3) | n=16 med -2 hit 44% (base 42%, -7) | n=15 med -16 hit 40% (base 39%, -20) | n=16 med +7 hit 56% (base 46%, -3) | n=16 med -2 hit 44% (base 42%, -7) | n=15 med -16 hit 40% (base 39%, -20) |

## State reads (median |move| 30/60 min and continuation rate vs all minutes)

### GEX-SIGN -- Signed GEX sign (dealer conv.) (Dealer) · gamma + ya -
_positive = pinning (smaller |move|, less continuation); negative = trend_  
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | pos | 19 | +30 | +58 | 88% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | pos | 19 | +30 | +58 | 88% |

### GEX-ABS -- Absolute gamma concentration vs the day so far (Dealer) · gamma kitna bhaari
_high absolute gamma = pin candidate_  
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | high | 10 | +8 | +66 | 90% |
| train | low | 14 | +19 | +43 | 86% |
| train | mid | 24 | +27 | +55 | 65% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | high | 10 | +8 | +66 | 90% |
| test | low | 14 | +19 | +43 | 86% |
| test | mid | 24 | +27 | +55 | 65% |

### GAMMA-HHI -- Gamma concentration (HHI) (Positioning) · gamma ek jagah
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | high | 17 | +31 | +80 | 65% |
| train | low | 29 | +26 | +39 | 64% |
| train | mid | 37 | +28 | +64 | 46% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | high | 17 | +31 | +80 | 65% |
| test | low | 29 | +26 | +39 | 64% |
| test | mid | 37 | +28 | +64 | 46% |

### OI-HHI -- OI concentration (HHI, both sides) (Positioning) · OI ek jagah
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | low | 19 | +28 | +55 | 61% |
| train | mid | 4 | +8 | +38 | 75% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | low | 19 | +28 | +55 | 61% |
| test | mid | 4 | +8 | +38 | 75% |

### IV-REGIME -- ATM IV vs its open (expanding / compressing) (Vol) · IV khul rahi / dab rahi
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | expand | 14 | +23 | +40 | 50% |
| train | flat | 17 | +34 | +80 | 67% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | expand | 14 | +23 | +40 | 50% |
| test | flat | 17 | +34 | +80 | 67% |

### STRADDLE-REGIME -- Straddle vs open (decay / expand) (Vol) · straddle gal raha / badh raha
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | expand | 12 | +31 | +51 | 67% |
| train | flat | 13 | +30 | +68 | 54% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | expand | 12 | +31 | +51 | 67% |
| test | flat | 13 | +30 | +68 | 54% |

### EM-USED-STATE -- Expected move used (straddle/0.8) (Vol) · range kitna use hua
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | mid | 15 | +18 | +48 | 67% |
| train | used<50% | 2 | +79 | +90 | 50% |
| train | used>100% | 2 | +28 | - | 0% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | mid | 15 | +18 | +48 | 67% |
| test | used<50% | 2 | +79 | +90 | 50% |
| test | used>100% | 2 | +28 | - | 0% |

### CHURN -- Volume/OI churn at the chain (both sides) (Flow) · ghoom-phir
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | high | 21 | +25 | +57 | 85% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | high | 21 | +25 | +57 | 85% |

### VRP -- ATM IV vs realised 30-min vol (Vol) · IV vs asli halchal
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | IV>>RV | 7 | +34 | +81 | 43% |
| train | IV~RV | 21 | +28 | +49 | 75% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | IV>>RV | 7 | +34 | +81 | 43% |
| test | IV~RV | 21 | +28 | +49 | 75% |

### NEAR-KEY-GAMMA -- Within half a step of the key gamma strike (Dealer) · gamma strike ke upar
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | far | 20 | +30 | +63 | 94% |
| train | near | 4 | +22 | +37 | 100% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | far | 20 | +30 | +63 | 94% |
| test | near | 4 | +22 | +37 | 100% |

### NEAR-MAXPAIN-EXP -- Expiry afternoon, within one step of max pain (Pinning) · max pain ke paas, expiry
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| test | ALL (base) | 69 | +25 | +48 | 67% |

### OI-ACCEL-STATE -- ATM OI pace vs 10 min earlier (Velocity) · OI tez ya dheemi
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | accel | 23 | +24 | +45 | 73% |
| train | decel | 28 | +20 | +48 | 56% |
| train | steady | 47 | +25 | +50 | 61% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | accel | 23 | +24 | +45 | 73% |
| test | decel | 28 | +20 | +48 | 56% |
| test | steady | 47 | +25 | +50 | 61% |

### ROLL-WEEK -- Monthly roll week (futures OI drifting) (Futures) · roll ka hafta
| split | state | n | med abs 30 | med abs 60 | continuation 30 |
|---|---|---|---|---|---|
| train | ALL (base) | 69 | +25 | +48 | 67% |
| train | normal | 23 | +30 | +57 | 71% |
| test | ALL (base) | 69 | +25 | +48 | 67% |
| test | normal | 23 | +30 | +57 | 71% |

## Extremes (fresh high/low; + = the extreme held at 30 min)

### EXT-STATES -- OI state at the fresh extreme (detector v2, re-run from cache) · high/low pe OI kya kar raha
| split | key | n | median | p25 | p75 | held>0 |
|---|---|---|---|---|---|---|
| train | BASE H | 13 | +48 | +40 | +52 | 100% |
| train | BASE L | 47 | -8 | -30 | +8 | 40% |
| train | H | CHASING | 5 | +44 | +38 | +49 | 100% |
| train | H | QUIET | 6 | +50 | +45 | +56 | 100% |
| train | L | CHASING | 13 | +5 | -14 | +8 | 62% |
| train | L | DEFENDED | 6 | -1 | -8 | +8 | 50% |
| train | L | PRESSING | 13 | -22 | -38 | +7 | 31% |
| train | L | QUIET | 10 | -19 | -34 | +8 | 30% |
| test | BASE H | 13 | +48 | +40 | +52 | 100% |
| test | BASE L | 47 | -8 | -30 | +8 | 40% |
| test | H | CHASING | 5 | +44 | +38 | +49 | 100% |
| test | H | QUIET | 6 | +50 | +45 | +56 | 100% |
| test | L | CHASING | 13 | +5 | -14 | +8 | 62% |
| test | L | DEFENDED | 6 | -1 | -8 | +8 | 50% |
| test | L | PRESSING | 13 | -22 | -38 | +7 | 31% |
| test | L | QUIET | 10 | -19 | -34 | +8 | 30% |

### EXT-FUT -- Futures leg at the fresh extreme (quadrant x who is hitting) · future kya kar raha high/low pe
| split | key | n | median | p25 | p75 | held>0 |
|---|---|---|---|---|---|---|
| train | BASE H | 13 | +48 | +40 | +52 | 100% |
| train | BASE L | 47 | -8 | -30 | +8 | 40% |
| train | L | flat | buyers | 14 | -7 | -41 | +14 | 43% |
| train | L | flat | sellers | 18 | -10 | -22 | +5 | 39% |
| test | BASE H | 13 | +48 | +40 | +52 | 100% |
| test | BASE L | 47 | -8 | -30 | +8 | 40% |
| test | L | flat | buyers | 14 | -7 | -41 | +14 | 43% |
| test | L | flat | sellers | 18 | -10 | -22 | +5 | 39% |

### EXT-COMBO -- OI state x futures leg at the extreme · OI aur future milke
| split | key | n | median | p25 | p75 | held>0 |
|---|---|---|---|---|---|---|
| train | BASE H | 13 | +48 | +40 | +52 | 100% |
| train | BASE L | 47 | -8 | -30 | +8 | 40% |
| test | BASE H | 13 | +48 | +40 | +52 | 100% |
| test | BASE L | 47 | -8 | -30 | +8 | 40% |

### EXT-STRONG -- Strong defence (x>=3, share>=50%) / strong unwind (x<=-2) · zor se likh rahe / zor se bhaag rahe
| split | key | n | median | p25 | p75 | held>0 |
|---|---|---|---|---|---|---|
| train | BASE H | 13 | +48 | +40 | +52 | 100% |
| train | BASE L | 47 | -8 | -30 | +8 | 40% |
| test | BASE H | 13 | +48 | +40 | +52 | 100% |
| test | BASE L | 47 | -8 | -30 | +8 | 40% |

### EXT-DTE -- DEFENDED at the extreme by days to expiry · expiry ke paas defence
| split | key | n | median | p25 | p75 | held>0 |
|---|---|---|---|---|---|---|
| train | BASE H | 13 | +48 | +40 | +52 | 100% |
| train | BASE L | 47 | -8 | -30 | +8 | 40% |
| train | L | 2+ | 6 | -1 | -8 | +8 | 50% |
| test | BASE H | 13 | +48 | +40 | +52 | 100% |
| test | BASE L | 47 | -8 | -30 | +8 | 40% |
| test | L | 2+ | 6 | -1 | -8 | +8 | 50% |

## Levels (touch -> + = rejected, 30 min; compare with 'strike line')
| split | level | side | n | median | rejected>0 |
|---|---|---|---|---|---|
| train | strike line | both | 8 | +5 | 50% |
| test | strike line | both | 8 | +5 | 50% |

## Day type (first hour -> afternoon)

**train**: n_days=1, base continuation 100%, median VWAP crosses after 12:00 0, median |afternoon| +116
| prediction | n | median (pred x afternoon) | hit |
|---|---|---|---|
| writer-lead first hour (puts add more = up) | 1 | +116 | 100% |
| PCR window at 10:15 (>1 = up) | 1 | +116 | 100% |
| fut quadrant 09:15-10:15 (buildup = continue) | 1 | +116 | 100% |
| morning direction (10:15) continues | 1 | +116 | 100% |
| GEX sign at 10:15 (dealer: pos = fade morning) | 1 | -116 | 0% |
| regime | n | continuation | VWAP crosses (med) | med abs afternoon |
|---|---|---|---|---|
| both sides writing at open (RANGE open) = one-sided | 1 | 100% | 0 | +116 |
| GEX sign 10:15 = pos | 1 | 100% | 0 | +116 |
| EM used by 10:15 = mid | 1 | 100% | 0 | +116 |
| IV 10:15 vs open = flat | 1 | 100% | 0 | +116 |
| DTE = 2+ | 1 | 100% | 0 | +116 |

**test**: n_days=1, base continuation 100%, median VWAP crosses after 12:00 0, median |afternoon| +116
| prediction | n | median (pred x afternoon) | hit |
|---|---|---|---|
| writer-lead first hour (puts add more = up) | 1 | +116 | 100% |
| PCR window at 10:15 (>1 = up) | 1 | +116 | 100% |
| fut quadrant 09:15-10:15 (buildup = continue) | 1 | +116 | 100% |
| morning direction (10:15) continues | 1 | +116 | 100% |
| GEX sign at 10:15 (dealer: pos = fade morning) | 1 | -116 | 0% |
| regime | n | continuation | VWAP crosses (med) | med abs afternoon |
|---|---|---|---|---|
| both sides writing at open (RANGE open) = one-sided | 1 | 100% | 0 | +116 |
| GEX sign 10:15 = pos | 1 | 100% | 0 | +116 |
| EM used by 10:15 = mid | 1 | 100% | 0 | +116 |
| IV 10:15 vs open = flat | 1 | 100% | 0 | +116 |
| DTE = 2+ | 1 | 100% | 0 | +116 |

## Special tables

**train**
```
{
 "straddle/open by DTE and time (median)": {
  "2+": {
   "09:30": 1.011,
   "10:00": 0.999,
   "10:30": 0.986,
   "11:00": 0.994,
   "11:30": 1.064,
   "12:00": 1.049,
   "12:30": 1.085,
   "13:00": 1.108,
   "13:30": 1.105,
   "14:00": 1.092,
   "14:30": 1.1,
   "15:00": 1.059
  }
 },
 "realised range 15:00-15:29 by DTE (median pts, n)": {
  "2+": [
   46,
   1
  ]
 },
 "Baltussen: sign(day so far @14:45) x move 14:45->15:25 by GEX sign": {
  "gex pos": {
   "n": 1,
   "med": 8.799999999999272,
   "hit": 1.0,
   "p25": 8.799999999999272,
   "p75": 8.799999999999272,
   "mean": 8.799999999999272
  },
  "all": {
   "n": 1,
   "med": 8.799999999999272,
   "hit": 1.0,
   "p25": 8.799999999999272,
   "p75": 8.799999999999272,
   "mean": 8.799999999999272
  }
 },
 "sticky-strike slope: dIV_atm (vol pts) per +1% spot, per day": {
  "n": 1,
  "med": -2.033406939826831,
  "hit": 0.0,
  "p25": -2.033406939826831,
  "p75": -2.033406939826831,
  "mean": -2.033406939826831
 }
}
```

**test**
```
{
 "straddle/open by DTE and time (median)": {
  "2+": {
   "09:30": 1.011,
   "10:00": 0.999,
   "10:30": 0.986,
   "11:00": 0.994,
   "11:30": 1.064,
   "12:00": 1.049,
   "12:30": 1.085,
   "13:00": 1.108,
   "13:30": 1.105,
   "14:00": 1.092,
   "14:30": 1.1,
   "15:00": 1.059
  }
 },
 "realised range 15:00-15:29 by DTE (median pts, n)": {
  "2+": [
   46,
   1
  ]
 },
 "Baltussen: sign(day so far @14:45) x move 14:45->15:25 by GEX sign": {
  "gex pos": {
   "n": 1,
   "med": 8.799999999999272,
   "hit": 1.0,
   "p25": 8.799999999999272,
   "p75": 8.799999999999272,
   "mean": 8.799999999999272
  },
  "all": {
   "n": 1,
   "med": 8.799999999999272,
   "hit": 1.0,
   "p25": 8.799999999999272,
   "p75": 8.799999999999272,
   "mean": 8.799999999999272
  }
 },
 "sticky-strike slope: dIV_atm (vol pts) per +1% spot, per day": {
  "n": 1,
  "med": -2.033406939826831,
  "hit": 0.0,
  "p25": -2.033406939826831,
  "p75": -2.033406939826831,
  "mean": -2.033406939826831
 }
}
```

**IV-open percentile (vs earlier days) -> median |afternoon move|**
```
{}
```

## Participant-wise OI (EOD -> next day open-to-close spot)
files with a following cached day: 3
| read | n | median | hit |
|---|---|---|---|
| Client fut net (sign -> next day contrarian) | 3 | +312 | 100% |
| Client fut net (sign -> next day direct) | 3 | -312 | 0% |
| Client opt stance (sign -> next day contrarian) | 3 | +312 | 100% |
| Client opt stance (sign -> next day direct) | 3 | -312 | 0% |
| DII fut net (sign -> next day contrarian) | 3 | +312 | 100% |
| DII fut net (sign -> next day direct) | 3 | -312 | 0% |
| DII opt stance (sign -> next day contrarian) | 3 | -312 | 33% |
| DII opt stance (sign -> next day direct) | 3 | +312 | 67% |
| FII fut net (sign -> next day contrarian) | 3 | -312 | 0% |
| FII fut net (sign -> next day direct) | 3 | +312 | 100% |
| FII opt stance (sign -> next day contrarian) | 3 | -312 | 0% |
| FII opt stance (sign -> next day direct) | 3 | +312 | 100% |
| Pro fut net (sign -> next day contrarian) | 3 | +312 | 100% |
| Pro fut net (sign -> next day direct) | 3 | -312 | 0% |
| Pro opt stance (sign -> next day contrarian) | 3 | +312 | 100% |
| Pro opt stance (sign -> next day direct) | 3 | -312 | 0% |
| d Client fut net (sign -> next day contrarian) | 2 | +0 | 50% |
| d Client fut net (sign -> next day direct) | 2 | +0 | 50% |
| d Client opt stance (sign -> next day contrarian) | 2 | +312 | 100% |
| d Client opt stance (sign -> next day direct) | 2 | -312 | 0% |
| d DII fut net (sign -> next day contrarian) | 2 | +312 | 100% |
| d DII fut net (sign -> next day direct) | 2 | -312 | 0% |
| d DII opt stance (sign -> next day contrarian) | 2 | +312 | 100% |
| d DII opt stance (sign -> next day direct) | 2 | -312 | 0% |
| d FII fut net (sign -> next day contrarian) | 2 | +0 | 50% |
| d FII fut net (sign -> next day direct) | 2 | +0 | 50% |
| d FII opt stance (sign -> next day contrarian) | 2 | +0 | 50% |
| d FII opt stance (sign -> next day direct) | 2 | +0 | 50% |
| d Pro fut net (sign -> next day contrarian) | 2 | -312 | 0% |
| d Pro fut net (sign -> next day direct) | 2 | +312 | 100% |
| d Pro opt stance (sign -> next day contrarian) | 2 | -312 | 0% |
| d Pro opt stance (sign -> next day direct) | 2 | +312 | 100% |
