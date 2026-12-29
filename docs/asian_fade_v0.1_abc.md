# Asian-range-fade v0.1 · toets C/A/B (werkwijze 29 dec 2026)

Zelfde regels en trades als `docs/asian_fade_v0.1_resultaat.md`, nu met de vooruit-periode (10 okt – 28 Dec 2026, live-candles van het VPS) en de 9 zoektochten. Zoeken alleen op EURUSD.

## Zonder filters

| pair | 2010–2019 | 2025 | 2026 (t/m 9 okt) | vooruit |
|---|---|---|---|---|
| EURUSD | 2216 · -0.051R (-0.064) | 224 · -0.057R (-0.208) | 173 · -0.203R (-0.265) | 46 · +1.018R (-0.444) |
| GBPUSD | 2255 · -0.082R (-0.095) | 221 · +0.067R (-0.092) | 175 · -0.047R (-0.169) | 45 · -0.398R (-0.537) |
| XAUUSD | 579 · -0.348R (-0.394) | 207 · -0.271R (-0.337) | 152 · -0.339R (-0.433) | 43 · +0.687R (+0.159) |

Per cel: trades · gem. R na kosten (tussen haakjes: gem. zonder de beste trade).

## De 9 zoektochten (EURUSD)

| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo · zonder beste | vooruit (vanaf 10 okt) n · gem. R · zonder beste | N | oordeel |
|---|---|---|---|---|---|---|---|
| C (2025 → 2026) | 300 | – | maar 224 trades | – | – | – | niet mogelijk |
| C (2025 → 2026) | 100 | volatiliteit: hoog, laag; ar_atr: 0,25–0,4, 0,4–0,6, <0,25; uur_signaal: 07–08, 09–10, 13–14 | 100 · +0.502 · +1.05 | 72 · -0.133 · -0.47 · -0.705 · -0.272 | 24 · +2.370 · -0.430 (aanwijzing, < 30) | 231 | houdt geen stand |
| C (2025 → 2026) | 50 | trend_d1: mee, tegen; volatiliteit: laag | 50 · +1.530 · +1.77 | 35 · -0.504 · -1.31 · -1.120 · -0.807 | 4 · -0.350 · -1.161 (aanwijzing, < 30) | 230 | houdt geen stand |
| A (2025–26 → 2010–2019) | 300 | weekdag: di, ma, vr, wo; nfp_dag: nee | 302 · +0.033 · +0.18 | 1669 · -0.093 · -1.47 · -0.133 · -0.110 | – | 174 | houdt geen stand |
| A (2025–26 → 2010–2019) | 100 | trend_d1: mee, neutraal; weekdag: do, ma, vr, wo; volatiliteit: hoog, laag | 102 · +0.549 · +1.24 | 663 · -0.122 · -1.14 · -0.252 · -0.162 | – | 231 | houdt geen stand |
| A (2025–26 → 2010–2019) | 50 | trend_d1: mee; volatiliteit: hoog, laag; ar_atr: 0,25–0,4, 0,4–0,6, <0,25; uur_signaal: 07–08, 09–10, 13–14 | 50 · +1.351 · +1.54 | 307 · -0.204 · -1.73 · -0.315 · -0.237 | – | 337 | verkenning |
| B (2010–2019 → 2025–26) | 300 | richting: short; weekdag: di, do, vr, wo; kosten: 0,12–0,20, <0,06, >0,20; ar_atr: 0,25–0,4, 0,4–0,6, <0,25, >0,6; diepte: 0,05–0,15, >0,15, onbekend | 309 · +0.379 · +2.44 | 44 · -0.400 · -1.78 · +0.194 · -0.574 | – | 366 | houdt geen stand |
| B (2010–2019 → 2025–26) | 100 | richting: short; trend_h4: neutraal, tegen; trend_d1: mee, tegen; volatiliteit: laag, normaal, onbekend; kosten: 0,12–0,20, <0,06, >0,20; ar_atr: 0,25–0,4, 0,4–0,6, <0,25, onbekend; diepte: 0,05–0,15, >0,15, onbekend | 100 · +0.967 · +2.65 | 17 · -0.526 · -1.88 · -0.169 · -0.758 | – | 479 | houdt geen stand |
| B (2010–2019 → 2025–26) | 50 | richting: short; trend_h4: neutraal, tegen; trend_d1: mee, tegen; weekdag: di, do, vr, wo; volatiliteit: laag, normaal, onbekend; kosten: 0,12–0,20, <0,06, >0,20; diepte: 0,05–0,15, >0,15, onbekend; range_gisteren: 0,8–1,2, >1,2, onbekend | 50 · +1.590 · +2.54 | 8 · -0.694 · -2.53 · +0.127 · -0.920 | – | 534 | verkenning |

## Wat opvalt

- C op ~100: 2025 +0.502R → 2026 -0.133R (72 trades) → vooruit +2.370R (24 trades; zonder beste -0.430R).
- C op ~50: 2025 +1.530R → 2026 -0.504R (35 trades) → vooruit -0.350R (4 trades; zonder beste -1.161R).
- De vooruit-periode zonder filters (EURUSD +1,02R) komt uit één trade met een SL van 1,3 pips die +66,8R opleverde; zonder de 3 beste trades is het −0,74R. Zonder minimum-SL kan één trade met een piepkleine SL het gemiddelde in R volledig vertekenen.

## Oordeel: **STOPPEN**
