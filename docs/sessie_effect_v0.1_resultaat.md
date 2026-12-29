# Intraday-sessie-effect EURUSD v0.1 · resultaat (toets C/A/B)

Volgens `docs/spec_sessie_effect_v0.1.md` en `docs/onderzoek_werkwijze.md`. Uren in New York-tijd (de replicatie gebruikt ook NY-tijd). R = 0,5 × ATR(14) D1. Vooruit-periode 10 okt – 28-12-2026. Per cel: trades · gem. R na kosten (zonder de 3 beste).

## 1. Zonder filters

| variant · reeks | 2010–2019 | 2025 | 2026 (t/m 9 okt) | vooruit |
|---|---|---|---|---|
| A · beide benen | 4996 · -0.001R (-0.005) | 518 · -0.124R (-0.138) | 402 · -0.084R (-0.103) | 110 · +0.097R (+0.023) |
| A · short-been | 2578 · +0.012R (+0.006) | 259 · -0.148R (-0.177) | 201 · -0.040R (-0.075) | 55 · +0.267R (+0.126) |
| A · long-been | 2418 · -0.016R (-0.020) | 259 · -0.100R (-0.122) | 201 · -0.128R (-0.166) | 55 · -0.074R (-0.126) |
| A · beide, SL 0,5 ATR | 4996 · -0.001R (-0.004) | 518 · -0.117R (-0.131) | 402 · -0.072R (-0.091) | 110 · +0.054R (-0.021) |
| A · beide, 1,5× spread | 4996 · -0.007R (-0.010) | 518 · -0.125R (-0.139) | 402 · -0.086R (-0.105) | 110 · +0.095R (+0.022) |
| A · beide, zonder kosten | 4996 · +0.041R (+0.038) | 518 · -0.086R (-0.100) | 402 · -0.034R (-0.053) | 110 · +0.141R (+0.068) |
| A · placebo (ander startuur) | 4996 · -0.032R (-0.035) | 518 · -0.026R (-0.040) | 402 · -0.063R (-0.091) | 110 · +0.015R (-0.044) |
| B · beide benen | 4998 · +0.010R (+0.006) | 518 · -0.014R (-0.032) | 402 · -0.055R (-0.076) | 110 · -0.178R (-0.223) |
| B · short-been | 2579 · +0.025R (+0.019) | 259 · -0.042R (-0.067) | 201 · -0.021R (-0.047) | 55 · -0.012R (-0.096) |
| B · long-been | 2419 · -0.005R (-0.014) | 259 · +0.013R (-0.022) | 201 · -0.088R (-0.132) | 55 · -0.344R (-0.416) |
| B · beide, SL 0,5 ATR | 4998 · +0.012R (+0.008) | 518 · -0.011R (-0.028) | 402 · -0.066R (-0.088) | 110 · -0.176R (-0.221) |
| B · beide, 1,5× spread | 4998 · +0.005R (+0.001) | 518 · -0.016R (-0.033) | 402 · -0.056R (-0.078) | 110 · -0.179R (-0.225) |
| B · beide, zonder kosten | 4998 · +0.052R (+0.048) | 518 · +0.024R (+0.006) | 402 · -0.005R (-0.027) | 110 · -0.133R (-0.179) |
| B · placebo (ander startuur) | 4998 · -0.047R (-0.050) | 518 · -0.038R (-0.055) | 402 · -0.079R (-0.106) | 110 · -0.016R (-0.068) |

Zonder kosten in pips per trade: A 2010–2019: +1.95 · A 2025: -3.53 · A 2026: -1.08 · A vooruit: +4.73 · B 2010–2019: +2.54 · B 2025: +1.01 · B 2026: -0.09 · B vooruit: -4.50.

## 2. Elk startuur met dezelfde duur en richting (2010–2019 / 2025–26)

- A · short 03:00 NY (8 u): +0.012R / -0.061R → plaats 4 / 16 van 24.
- A · long 11:00 NY (5 u): -0.016R / -0.108R → plaats 3 / 23 van 24.
- B · short 02:00 NY (6 u): +0.025R / -0.031R → plaats 2 / 8 van 24.
- B · long 08:00 NY (8 u): -0.005R / -0.064R → plaats 2 / 16 van 24.

## 3A. De 9 zoektochten — variant A

| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo · zonder beste | vooruit (vanaf 10 okt) n · gem. R · zonder beste | N | oordeel |
|---|---|---|---|---|---|---|---|
| C (2025 → 2026) | 300 | weekdag: di, do, ma | 310 · -0.089 · -2.29 | 240 · -0.059 · -1.06 · -0.057 · -0.070 | 68 · +0.048 · +0.004 | 94 | houdt geen stand |
| C (2025 → 2026) | 100 | been: long; nfp_dag: nee; trend_d1: mee, neutraal; ar_atr: 0,25–0,4, <0,25 | 102 · -0.025 · -0.43 | 70 · -0.188 · -3.03 · -0.114 · -0.220 | 23 · -0.102 · -0.150 (aanwijzing, < 30) | 147 | houdt geen stand |
| C (2025 → 2026) | 50 | been: long; trend_d1: mee, tegen; ar_atr: 0,25–0,4, <0,25; beweging: omhoog >0,2, vlak; atr_ratio: 0,8–1,2, <0,8 | 53 · +0.064 · +0.70 | 35 · -0.245 · -2.91 · -0.104 · -0.271 | 3 · +0.196 · -0.063 (aanwijzing, < 30) | 174 | houdt geen stand |
| A (2025–26 → 2010–2019) | 300 | nfp_dag: nee; beweging: omhoog >0,2, omlaag >0,2; gisteren: dag omlaag, vlak; maandeinde: nee | 340 · -0.028 · -0.70 | 1797 · +0.019 · +1.11 · -0.034 · +0.017 | – | 148 | houdt geen stand |
| A (2025–26 → 2010–2019) | 100 | been: short; weekdag: di, do, ma, wo; beweging: omhoog >0,2, omlaag >0,2; gisteren: dag omlaag, vlak; maandeinde: nee | 111 · +0.071 · +0.82 | 637 · +0.052 · +1.29 · -0.019 · +0.045 | – | 175 | houdt geen stand |
| A (2025–26 → 2010–2019) | 50 | been: short; weekdag: di, do, ma, wo; trend_h4: mee, neutraal; trend_d1: mee, neutraal; beweging: omhoog >0,2, omlaag >0,2; gisteren: dag omlaag, vlak | 50 · +0.209 · +1.73 | 314 · +0.075 · +1.24 · -0.009 · +0.061 | – | 201 | verkenning |
| B (2010–2019 → 2025–26) | 300 | been: short; weekdag: di, do, vr, wo; nfp_dag: nee; beweging: omhoog >0,2, onbekend; gisteren: dag omhoog, vlak; atr_ratio: 0,8–1,2, <0,8, >1,2; maandeinde: nee | 310 · +0.207 · +3.62 | 52 · -0.263 · -1.72 · -0.196 · -0.312 | – | 268 | houdt geen stand |
| B (2010–2019 → 2025–26) | 100 | been: short; weekdag: di, do, vr, wo; trend_h4: neutraal, tegen; beweging: omhoog >0,2, omlaag >0,2, onbekend; gisteren: dag omhoog, vlak; atr_ratio: <0,8, >1,2, onbekend; maandeinde: nee | 106 · +0.356 · +3.60 | 32 · -0.349 · -2.22 · -0.190 · -0.404 | – | 246 | houdt geen stand |
| B (2010–2019 → 2025–26) | 50 | been: short; weekdag: di, do, vr, wo; trend_d1: mee, neutraal; ar_atr: 0,25–0,4, <0,25, onbekend; beweging: omhoog >0,2, omlaag >0,2, onbekend; gisteren: dag omhoog, vlak; atr_ratio: <0,8, >1,2; maandeinde: nee | 53 · +0.484 · +4.32 | 11 · -0.080 · -0.26 · +0.359 · -0.326 | – | 296 | verkenning |

Oordeel variant A: **stoppen**

## 3B. De 9 zoektochten — variant B

| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo · zonder beste | vooruit (vanaf 10 okt) n · gem. R · zonder beste | N | oordeel |
|---|---|---|---|---|---|---|---|
| C (2025 → 2026) | 300 | weekdag: di, ma, vr, wo; atr_ratio: 0,8–1,2, >1,2 | 304 · +0.047 · +1.12 | 228 · -0.019 · -0.42 · -0.052 · -0.033 | 88 · -0.176 · -0.196 | 94 | houdt geen stand |
| C (2025 → 2026) | 100 | been: long; weekdag: di, do, vr, wo; nfp_dag: nee; beweging: omhoog >0,2, omlaag >0,2 | 103 · +0.208 · +2.84 | 78 · -0.034 · -0.29 · -0.124 · -0.074 | 24 · -0.435 · -0.492 (aanwijzing, < 30) | 147 | houdt geen stand |
| C (2025 → 2026) | 50 | weekdag: di, do, vr, wo; nfp_dag: nee; ar_atr: 0,25–0,4, <0,25; beweging: omhoog >0,2, omlaag >0,2; short_vandaag: n.v.t., winst | 50 · +0.256 · +3.05 | 39 · -0.230 · -1.68 · -0.303 · -0.265 | 13 · -0.435 · -0.521 (aanwijzing, < 30) | 177 | houdt geen stand |
| A (2025–26 → 2010–2019) | 300 | beweging: omhoog >0,2, omlaag >0,2; atr_ratio: 0,8–1,2, >1,2 | 312 · +0.090 · +2.06 | 1994 · +0.019 · +0.93 · -0.032 · +0.015 | – | 94 | houdt geen stand |
| A (2025–26 → 2010–2019) | 100 | been: long; weekdag: di, do, ma, vr; trend_d1: neutraal, tegen; beweging: omhoog >0,2, omlaag >0,2; atr_ratio: 0,8–1,2, >1,2 | 101 · +0.228 · +3.18 | 699 · +0.027 · +0.75 · -0.030 · +0.017 | – | 175 | houdt geen stand |
| A (2025–26 → 2010–2019) | 50 | been: long; weekdag: di, do, ma; trend_d1: neutraal, tegen; ar_atr: <0,25, >0,4; beweging: omhoog >0,2, omlaag >0,2; atr_ratio: 0,8–1,2, >1,2 | 51 · +0.403 · +3.01 | 305 · +0.066 · +1.39 · +0.001 · +0.055 | – | 224 | verkenning |
| B (2010–2019 → 2025–26) | 300 | trend_h4: neutraal; gisteren: dag omhoog, dag omlaag; atr_ratio: <0,8, >1,2, onbekend; maandeinde: nee | 315 · +0.167 · +3.34 | 62 · -0.178 · -2.09 · -0.041 · -0.199 | – | 193 | houdt geen stand |
| B (2010–2019 → 2025–26) | 100 | weekdag: di, do, ma, vr; trend_h4: neutraal; ar_atr: 0,25–0,4, >0,4, onbekend; gisteren: dag omhoog; atr_ratio: <0,8, >1,2, onbekend | 102 · +0.311 · +3.46 | 23 · -0.070 · -0.44 · -0.040 · -0.121 | – | 246 | houdt geen stand |
| B (2010–2019 → 2025–26) | 50 | trend_h4: neutraal; trend_d1: mee, neutraal; ar_atr: 0,25–0,4, >0,4, onbekend; beweging: omhoog >0,2, onbekend, vlak; gisteren: dag omhoog; atr_ratio: <0,8, >1,2, onbekend | 51 · +0.541 · +4.60 | 6 · -0.371 · -0.87 · +0.042 · -0.520 | – | 271 | verkenning |

Oordeel variant B: **stoppen**

## 4. Handcontrole

10/10 trades apart nagerekend en gelijk (tijden, prijzen, ATR, R).

| variant | been | NY-datum | instap | uitstap | R | zelfde |
|---|---|---|---|---|---|---|
| B | long | 2018-11-01 | 2018-11-01 15:00:00 @ 1.13952 | 2018-11-01 23:00:00 @ 1.14103 | +0.387 | ja |
| B | long | 2010-02-25 | 2010-02-25 15:00:00 @ 1.34800 | 2010-02-25 23:00:00 @ 1.35476 | +0.878 | ja |
| B | long | 2026-01-14 | 2026-01-14 15:00:00 @ 1.16600 | 2026-01-14 23:00:00 @ 1.16430 | -0.759 | ja |
| A | long | 2013-09-25 | 2013-09-25 18:00:00 @ 1.35355 | 2013-09-25 23:00:00 @ 1.35254 | -0.266 | ja |
| B | short | 2014-09-24 | 2014-09-24 09:00:00 @ 1.28514 | 2014-09-24 15:00:00 @ 1.28274 | +0.513 | ja |
| B | long | 2012-03-01 | 2012-03-01 15:00:00 @ 1.32912 | 2012-03-01 23:00:00 @ 1.33107 | +0.304 | ja |
| A | short | 2012-07-20 | 2012-07-20 10:00:00 @ 1.22672 | 2012-07-20 18:00:00 @ 1.21759 | +1.777 | ja |
| B | short | 2012-07-25 | 2012-07-25 09:00:00 @ 1.20589 | 2012-07-25 15:00:00 @ 1.21484 | -1.709 | ja |
| B | long | 2018-12-26 | 2018-12-26 15:00:00 @ 1.13848 | 2018-12-26 23:00:00 @ 1.13534 | -0.789 | ja |
| A | short | 2011-02-08 | 2011-02-08 10:00:00 @ 1.36188 | 2011-02-08 18:00:00 @ 1.36865 | -0.966 | ja |

## 5. Weerlegging (spec Bot 4)

- Variant A: ✗ toets C slaagt · ✗ 2026 netto > 0 · ✗ > 0 bij 1,5× spread (alle periodes) · ✗ long-been netto > 0 (alle periodes) · ✓ beter dan de placebo (alle periodes) (2026: -0.084R, 1,5×: -0.020R, long: -0.032R)
- Variant B: ✗ toets C slaagt · ✗ 2026 netto > 0 · ✗ > 0 bij 1,5× spread (alle periodes) · ✗ long-been netto > 0 (alle periodes) · ✓ beter dan de placebo (alle periodes) (2026: -0.055R, 1,5×: -0.004R, long: -0.016R)

## Oordeel: **STOPPEN**

## Wat opvalt (toelichting Claude)

- **2010–2019 bevestigt de replicatie, vóór kosten.** Zonder kosten is het +1,95 (A) en +2,54 pips (B) per trade. De Japanse replicatie had +2,07 pips vóór kosten. Na kosten blijft er nauwelijks iets over: +0,01 tot +0,02R.
- **In 2025–26 is het effect weg, zelfs vóór kosten.** Variant A zonder kosten: −3,5 pips in 2025 en −1,1 pips in 2026. Variant B: +1,0 en −0,1 pips. Het long-been is in elke variant netto negatief.
- **Geen bijzonder uur.** In 2025–26 staat het long-been van variant A op plaats 23 van 24 starturen, en het short-been van variant B op plaats 8.
- **Alle zoektochten falen.** Wat bij A en B in 2010–2019 net positief blijft (+0,02 tot +0,05R), haalt nergens t ≥ 2.
- Bot 4 verwachtte zelf ongeveer 0,03R. Dat klopt voor 2010–2019; recent is het negatief.
- KATSU Live is niet aangeraakt.
