# Fade van de Asian range v0.1 · resultaat

Eenmalige run volgens `docs/spec_asian_fade_v0.1.md`. EURUSD = hoofdtest; GBPUSD en XAUUSD met dezelfde regels als vergelijking. Uitvoering: KATSU-motor (M15, spread met minimum, commissie, slippage; geen swap: intraday). 2010–2019 (goud vanaf mei 2017) en 2025–26; 2020–2024 niet gebruikt.

## 1. Vaste regel per pair

| pair | periode | trades | gem. R | t | zonder kosten | placebo | 1,5× spread | close-variant | mediaan kosten (R) | mediaan SL (pips) |
|---|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 2010–2019 | 2216 | -0.051 | -0.89 | +0.185 | -0.146 | -0.074 | -0.031 (1872) | 0.169 | 11.4 |
| EURUSD | 2025–26 | 397 | -0.121 | -0.77 | +0.180 | -0.320 | -0.119 | -0.108 (327) | 0.211 | 7.1 |
| GBPUSD | 2010–2019 | 2255 | -0.082 | -1.65 | +0.124 | -0.110 | -0.100 | -0.008 (1945) | 0.155 | 14.7 |
| GBPUSD | 2025–26 | 396 | +0.016 | +0.11 | +0.281 | -0.195 | -0.007 | -0.053 (337) | 0.184 | 9.2 |
| XAUUSD | 2010–2019 | 579 | -0.348 | -3.60 | +0.155 | -0.487 | -0.371 | -0.236 (477) | 0.419 | 16.2 |
| XAUUSD | 2025–26 | 359 | -0.300 | -2.87 | -0.174 | -0.187 | -0.299 | -0.252 (277) | 0.091 | 74.7 |

Pips voor goud = $0,10. De close-variant: uitbraak = close voorbij de range.

## 2. Kosten en SL op EURUSD (waarschuwing Bot 4)

- Mediaan kosten 0.174R (grens Bot 4: 0,15R) · kwartielen 0.105 / 0.283R.
- Mediaan SL 10.7 pips · kwartielen 6.3 / 18.5 pips.
- Per SL-grootte (beide periodes samen): 10–20: 857 tr -0.009R (zonder kosten +0.153) · 5–10: 770 tr -0.103R (zonder kosten +0.170) · <5: 438 tr -0.183R (zonder kosten +0.385) · >20: 548 tr +0.012R (zonder kosten +0.091).

## 3. Zoektochten op EURUSD

Gulzig zoeken naar het hoogste gem. R. A: zoeken op 2025–26 → meten op 2010–2019. B: omgekeerd. "Houdt stand" = in de periode waar niet op gezocht is ≥ +0,05R, t ≥ 2, beter dan de placebo en ≥ 100 trades.

| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo | N | oordeel |
|---|---|---|---|---|---|---|
| A | 300 | weekdag: di, ma, vr, wo; nfp_dag: nee | 302 · +0.033 · +0.18 | 1669 · -0.093 · -1.47 · -0.133 | 174 | houdt geen stand |
| A | 100 | trend_d1: mee, neutraal; weekdag: do, ma, vr, wo; volatiliteit: hoog, laag | 102 · +0.549 · +1.24 | 663 · -0.122 · -1.14 · -0.252 | 231 | houdt geen stand |
| A | 50 | trend_d1: mee; volatiliteit: hoog, laag; ar_atr: 0,25–0,4, 0,4–0,6, <0,25; uur_signaal: 07–08, 09–10, 13–14 | 50 · +1.351 · +1.54 | 307 · -0.204 · -1.73 · -0.315 | 337 | houdt geen stand |
| B | 300 | richting: short; weekdag: di, do, vr, wo; kosten: 0,12–0,20, <0,06, >0,20; ar_atr: 0,25–0,4, 0,4–0,6, <0,25, >0,6; diepte: 0,05–0,15, >0,15, onbekend | 309 · +0.379 · +2.44 | 44 · -0.400 · -1.78 · -0.292 | 366 | houdt geen stand |
| B | 100 | richting: short; trend_h4: neutraal, tegen; trend_d1: mee, tegen; volatiliteit: laag, normaal, onbekend; kosten: 0,12–0,20, <0,06, >0,20; ar_atr: 0,25–0,4, 0,4–0,6, <0,25, onbekend; diepte: 0,05–0,15, >0,15, onbekend | 100 · +0.967 · +2.65 | 17 · -0.526 · -1.88 · -0.645 | 479 | houdt geen stand |
| B | 50 | richting: short; trend_h4: neutraal, tegen; trend_d1: mee, tegen; weekdag: di, do, vr, wo; volatiliteit: laag, normaal, onbekend; kosten: 0,12–0,20, <0,06, >0,20; diepte: 0,05–0,15, >0,15, onbekend; range_gisteren: 0,8–1,2, >1,2, onbekend | 50 · +1.590 · +2.54 | 8 · -0.694 · -2.53 · -0.584 | 534 | houdt geen stand |

## 4. Handcontrole

10/10 trades exact gelijk met een aparte berekening (eigen tijdzone-omrekening, AR, uitbraak, signaal, instap, SL en uitstap).

| pair | richting | instap | SL | uitstap | reden | R | zelfde |
|---|---|---|---|---|---|---|---|
| EURUSD | long | 2010-10-29 14:45:00 @ 1.3893 | 1.3804 | 2010-10-29 17:45:00 @ 1.3916 | MAX_DUUR | +0.245 | ja |
| EURUSD | long | 2013-09-12 09:15:00 @ 1.3302 | 1.3297 | 2013-09-12 10:15:00 @ 1.3297 | SL | -1.268 | ja |
| GBPUSD | long | 2025-04-30 09:15:00 @ 1.339 | 1.3381 | 2025-04-30 11:00:00 @ 1.338 | SL | -1.122 | ja |
| GBPUSD | short | 2015-01-07 09:45:00 @ 1.5146 | 1.5151 | 2015-01-07 10:00:00 @ 1.5152 | SL | -1.193 | ja |
| GBPUSD | short | 2017-12-29 09:15:00 @ 1.3464 | 1.3473 | 2017-12-29 09:45:00 @ 1.3473 | SL | -1.125 | ja |
| GBPUSD | short | 2012-02-23 09:15:00 @ 1.5696 | 1.5701 | 2012-02-23 10:00:00 @ 1.5702 | SL | -1.193 | ja |
| EURUSD | long | 2013-11-05 11:00:00 @ 1.3496 | 1.3477 | 2013-11-05 14:30:00 @ 1.3477 | SL | -1.059 | ja |
| EURUSD | short | 2014-04-03 09:30:00 @ 1.3766 | 1.3772 | 2014-04-03 13:45:00 @ 1.3773 | SL | -1.162 | ja |
| GBPUSD | short | 2011-10-14 14:45:00 @ 1.5778 | 1.5806 | 2011-10-14 15:00:00 @ 1.5806 | SL | -1.039 | ja |
| GBPUSD | short | 2014-09-05 09:45:00 @ 1.6324 | 1.6333 | 2014-09-05 15:30:00 @ 1.6333 | SL | -1.125 | ja |

## 5. Beslisregel (uit de spec van Bot 4)

- ✗ EURUSD netto > 0 (beide periodes samen): -0.062R
- ✗ > 0 bij 1,5× spread: -0.081R
- ✗ 2025–26 apart > 0: -0.121R
- ✓ ≥ 100 trades in 2025–26: 397
- ✗ EURUSD duidelijk beter (≥ +0,05R) dan GBPUSD en XAUUSD: EUR -0.062 · GBP -0.067 · XAU -0.330
- ✗ t ≥ 2 (samen, per week): -1.14
- ✗ een zoektocht houdt stand in de periode waar niet op gezocht is: zie §3

**Besluit: weerlegd — stoppen, niet bijsturen.**

## Wat dit betekent (toelichting Claude)

- **Vóór kosten zit er wel iets.** Op EURUSD en GBPUSD ligt het resultaat zonder kosten rond +0,12 tot +0,28R, in beide periodes. Met kosten is het ook telkens beter dan de placebo, met ongeveer 0,1 tot 0,2R. Het terugvallen na een valse uitbraak uit de Asian range lijkt dus echt te bestaan. Kanttekening: "zonder kosten" heeft ook een kleinere SL, zonder spread in de buffer, waardoor het cijfer wat te mooi uitvalt.
- **De kosten nemen het weer weg.** De mediaan van de kosten is 0,17R op EURUSD, boven de grens van 0,15R die Bot 4 zelf zette. Hoe kleiner de SL, hoe slechter: onder 5 pips −0,18R, boven 20 pips +0,01R.
- **Goud werkt helemaal niet:** −0,30 tot −0,35R, ook zonder kosten in 2025–26.
- **Elke zoektocht faalt in de periode waar niet op gezocht is.** Op het speelveld haalt de computer tot +1,59R; op de controle wordt dat −0,12 tot −0,69R. Dat is het bekende beeld van een toevalstreffer.
- **Mogelijke vraag voor Bot 4,** maar alleen als nieuwe hypothese met een eigen spec, niet als bijsturing van deze: kan dezelfde fade met een goedkopere instap (een limietorder in plaats van een marktorder), alleen bij een grote SL, wél de kosten overleven? Dat moet dan vooraf vastliggen, met nieuwe controles.
- KATSU Live is niet aangeraakt.
