# audit_CROSS -- cross-index agreement (outcome: NIFTY spot, 30 min)

| read | split | NIFTY alone | +1 agrees | both agree | one disagrees |
|---|---|---|---|---|---|
| WRITER-LEAD [W10 thr 0.4 direct] | train | n=0 | n=0 | n=0 | n=0 |
| WRITER-LEAD [W10 thr 0.4 direct] | test | n=33 med +2 hit 55% | n=0 | n=0 | n=0 |
| FUT-QUAD [buildup thr 0.1% continuation] | train | n=0 | n=0 | n=0 | n=0 |
| FUT-QUAD [buildup thr 0.1% continuation] | test | n=9 med -7 hit 44% | n=0 | n=0 | n=0 |
| IV-PRICE [dIV10 thr 0.1 chase=fade] | train | n=0 | n=0 | n=0 | n=0 |
| IV-PRICE [dIV10 thr 0.1 chase=fade] | test | n=30 med -11 hit 30% | n=0 | n=0 | n=0 |
| RESIDUAL [resid thr 0.0 direct] | train | n=0 | n=0 | n=0 | n=0 |
| RESIDUAL [resid thr 0.0 direct] | test | n=79 med +2 hit 53% | n=0 | n=0 | n=0 |
| BUILDUP [net classes >= 1 direct] | train | n=0 | n=0 | n=0 | n=0 |
| BUILDUP [net classes >= 1 direct] | test | n=60 med -3 hit 48% | n=0 | n=0 | n=0 |
