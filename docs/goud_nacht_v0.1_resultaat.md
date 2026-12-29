# Goud overnacht long v0.1 · resultaat

Eenmalige run volgens `docs/spec_goud_nacht_v0.1.md`. Koop XAUUSD op de heropening (18:00 NY = 01:00 server), verkoop om 03:00 NY (10:00 server), ma–do-avond. R = ATR(14) D1. Kosten: spread (met KATSU's verbreding rond de heropening: minstens $0,50), commissie, slippage. Swap: het venster kruist de rollover niet (0 nachten, gecontroleerd). 2017–2019 = mei 2017 – dec 2019 (eerder geen M15-goud); 2020–2024 niet gebruikt.

## 1. Vaste regel en vooraf vastgelegde varianten

| variant | 2017–2019: trades · gem. R · t | 2025–26: trades · gem. R · t |
|---|---|---|
| basis | 552 · -0.037 · -3.03 | 365 · +0.029 · +1.58 |
| 18:15 | 552 · -0.072 · -6.19 | 366 · +0.024 · +1.33 |
| SL 1×ATR | 552 · -0.038 · -3.13 | 365 · +0.025 · +1.33 |
| 1,5× spread | 552 · -0.056 · -4.65 | 365 · +0.025 · +1.37 |
| 2× spread | 552 · -0.076 · -6.27 | 365 · +0.021 · +1.17 |
| zonder rollover-verbreding | 552 · -0.005 · -0.45 | 365 · +0.035 · +1.90 |

Basis in detail: 2017–2019 totaal -20.2R, max DD 27.5R, winrate 42%, zonder kosten +0.048R · 2025–26 totaal +10.6R, max DD 5.1R, winrate 53%, zonder kosten +0.045R. (t hierboven per trade; per week geclusterd: -3.14 en +1.38.)

## 2. Placebo: 9 uur long vanaf elk ander startuur (NY), zelfde weekdagen en kosten

| startuur NY | 2017–2019 gem. R | 2025–26 gem. R |
|---|---|---|
| 00:00 | -0.056 (553) | +0.011 (367) |
| 01:00 | -0.061 (553) | -0.001 (367) |
| 02:00 | -0.054 (553) | +0.011 (366) |
| 03:00 | -0.046 (553) | +0.004 (367) |
| 04:00 | -0.051 (549) | +0.007 (367) |
| 05:00 | -0.055 (534) | +0.005 (366) |
| 06:00 | -0.063 (534) | +0.012 (356) |
| 07:00 | -0.064 (534) | +0.022 (356) |
| 08:00 | +nan (0) | +nan (0) |
| 09:00 | -0.112 (547) | +0.009 (362) |
| 10:00 | -0.065 (547) | +0.039 (363) |
| 11:00 | -0.064 (547) | +0.041 (363) |
| 12:00 | -0.059 (547) | +0.052 (363) |
| 13:00 | -0.058 (543) | +0.046 (363) |
| 14:00 | -0.061 (531) | +0.039 (363) |
| 15:00 | -0.061 (531) | +0.044 (353) |
| 16:00 | -0.056 (531) | +0.031 (353) |
| 17:00 | +nan (0) | +nan (0) |
| 18:00 **← strategie** | -0.037 (552) | +0.029 (365) |
| 19:00 | -0.035 (552) | +0.017 (366) |
| 20:00 | -0.035 (552) | +0.003 (366) |
| 21:00 | -0.033 (552) | -0.017 (366) |
| 22:00 | -0.036 (552) | -0.012 (366) |
| 23:00 | -0.044 (552) | +0.002 (366) |

08:00 en 17:00 NY hebben geen trades: instap of uitstap valt in de dagelijkse sluiting van goud (17:00–18:00 NY).
18:00 staat op plaats 5 van 22 in 2017–2019 en op plaats 8 van 22 in 2025–26.

## 3. Zoektochten naar de beste filtercombinatie

Gulzig zoeken naar het hoogste gem. R met een minimum aantal trades. A: zoeken op 2025–26 → meten op 2017–2019. B: omgekeerd. Weekdag is niet doorzocht (vast ma–do). "Houdt stand" = in de periode waar NIET op gezocht is: ≥ +0,05R, t ≥ 2 (per week), beter dan de placebo, ≥ 100 trades.

| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo | N | oordeel |
|---|---|---|---|---|---|---|
| A | 300 | positie_gisteren: bovenste derde, midden, onder low, onderste derde; rend20: 0–2, >2, −2–0 | 308 · +0.039 · +1.68 | 441 · -0.042 · -3.20 · -0.017 | 118 | houdt geen stand |
| A | 100 | trend_d1: mee; gap: <−0,1, −0,1–0,1; positie_gisteren: boven high, bovenste derde, onder low, onderste derde; atr_ratio: 0,8–1,2, >1,2; nfp_dag: nee | 107 · +0.126 · +3.04 | 113 · +0.026 · +0.81 · -0.040 | 256 | houdt geen stand |
| A | 50 | trend_h1: mee, neutraal; trend_d1: mee; ny_sessie: 0–0,3, <−0,3, >0,3; positie_gisteren: boven high, bovenste derde, onder low, onderste derde; dag_maand: 1–10, 21–31; atr_ratio: 0,8–1,2, >1,2 | 50 · +0.222 · +3.19 | 51 · -0.040 · -0.95 · +0.030 | 290 | houdt geen stand |
| B | 300 | spread_r: 0,02–0,04, >0,04; spread_med: 1–1,5×, >1,5×, ≤ mediaan; dag_maand: 11–20, 21–31; atr_ratio: 0,8–1,2, >1,2 | 318 · -0.014 · -0.81 | 0 · +nan · +nan · +nan | 206 | houdt geen stand |
| B | 100 | spread_r: 0,02–0,04; rend20: <−2, >2, −2–0; dag_maand: 11–20, 21–31; atr_ratio: 0,8–1,2, >1,2 | 112 · +0.046 · +1.31 | 0 · +nan · +nan · +nan | 243 | houdt geen stand |
| B | 50 | trend_d1: mee, tegen; spread_r: 0,02–0,04, <0,02; dag_maand: 11–20 | 53 · +0.085 · +1.85 | 78 · +0.034 · +1.02 · +0.015 | 204 | houdt geen stand |

Let op: "spread in R" hangt af van de goudprijs ($1.300 in 2017–19, $3.000–4.800 in 2025–26). Een filter daarop kiest in de ene periode waarden die in de andere niet voorkomen (0 trades): dat is geen vondst.

## 4. Handcontrole

10/10 trades exact gelijk met een aparte berekening (tijden, prijzen, ATR, R).

| NY-datum | instap | uitstap | ATR D1 | R | zelfde |
|---|---|---|---|---|---|
| 2025-01-29 (wo) | 2025-01-30 01:00:00 @ 2760.07 | 2025-01-30 10:00:00 @ 2768.91 | 29.21 | +0.300 | ja |
| 2026-04-20 (ma) | 2026-04-21 01:00:00 @ 4822.06 | 2026-04-21 10:00:00 @ 4778.48 | 121.55 | -0.359 | ja |
| 2025-10-02 (do) | 2025-10-03 01:00:00 @ 3856.33 | 2025-10-03 10:00:00 @ 3859.16 | 56.62 | +0.049 | ja |
| 2026-01-07 (wo) | 2026-01-08 01:00:00 @ 4460.16 | 2026-01-08 10:00:00 @ 4430.66 | 91.27 | -0.324 | ja |
| 2019-11-14 (do) | 2019-11-15 01:00:00 @ 1471.87 | 2019-11-15 10:00:00 @ 1464.17 | 16.91 | -0.460 | ja |
| 2018-08-27 (ma) | 2018-08-28 01:00:00 @ 1211.93 | 2018-08-28 10:00:00 @ 1211.44 | 13.34 | -0.043 | ja |
| 2026-06-29 (ma) | 2026-06-30 01:00:00 @ 4026.25 | 2026-06-30 10:00:00 @ 4029.59 | 120.26 | +0.027 | ja |
| 2017-07-26 (wo) | 2017-07-27 01:00:00 @ 1261.21 | 2017-07-27 10:00:00 @ 1262.51 | 12.26 | +0.100 | ja |
| 2018-04-26 (do) | 2018-04-27 01:00:00 @ 1317.39 | 2018-04-27 10:00:00 @ 1316.14 | 13.65 | -0.097 | ja |
| 2025-05-06 (di) | 2025-05-07 01:00:00 @ 3439.02 | 2025-05-07 10:00:00 @ 3392.24 | 91.29 | -0.513 | ja |

## 5. Beslisregel (uit de spec van Bot 4)

- ✗ netto > 0 sinds mei 2017 (beide periodes samen): -0.011R
- ✗ > 0 bij 1,5× spread (samen): -0.024R
- ✗ beter dan elk ander startuur (beide periodes): plaats 5 van 22 en 8 van 22
- ✓ 2025–26 apart > 0: +0.029R
- ✗ t ≥ 2 (samen, per week geclusterd): -0.95

**Besluit: weerlegd — stoppen, niet bijsturen.**
