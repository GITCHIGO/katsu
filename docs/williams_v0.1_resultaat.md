# Williams-volatiliteitsuitbraak XAUUSD v0.1 · resultaat (toets C/A/B)

Volgens `docs/spec_williams_v0.1.md` en `docs/onderzoek_werkwijze.md`. Goud vanaf mei 2017; 2020–2024 niet gebruikt; vooruit-periode 10 okt – 28-12-2026 (live-candles VPS). KATSU-motor: spread (min $0,10, rond de heropening $0,50), commissie, slippage, swap per nacht. Per cel: trades · gem. R na kosten (zonder de 3 beste).

## 1. Zonder filters

| reeks | 2017–2019 | 2025 | 2026 (t/m 9 okt) | vooruit |
|---|---|---|---|---|
| Williams, max 5 dagen (basis) | 327 · -0.130R (-0.158) | 123 · +0.249R (+0.181) | 102 · +0.059R (-0.030) | 26 · +0.128R (-0.246) |
| Williams, zelfde dag dicht | 327 · -0.079R (-0.107) | 123 · +0.096R (+0.032) | 102 · +0.062R (-0.017) | 26 · +0.239R (-0.062) |
| Williams, 1,5× spread | 327 · -0.145R (-0.174) | 123 · +0.249R (+0.180) | 102 · +0.059R (-0.030) | 26 · +0.128R (-0.246) |
| Williams, alleen long | 184 · -0.026R (-0.076) | 73 · +0.697R (+0.599) | 48 · -0.004R (-0.204) | 9 · -0.547R (-1.027) |
| Williams, alleen short | 143 · -0.263R (-0.332) | 50 · -0.404R (-0.620) | 54 · +0.116R (-0.053) | 17 · +0.485R (-0.052) |
| Vergelijking: uitbraak high/low gisteren | 539 · -0.202R (-0.220) | 213 · +0.204R (+0.164) | 162 · +0.208R (+0.156) | 47 · +0.237R (+0.049) |
| Placebo (zelfde SL/TP/looptijd, andere dag) | 327 · -0.366R (-0.397) | 123 · -0.178R (-0.258) | 102 · +0.074R (-0.014) | 26 · +0.083R (-0.292) |

Signalen per week: 2010–2019 2.4 · 2025 2.4 · 2026 2.6 · vooruit 2.5. Uitstap (basis): SL 369, TP 116, MAX_DUUR 92, EINDE_DATA 1.

## 2. De 9 zoektochten

| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo · zonder beste | vooruit (vanaf 10 okt) n · gem. R · zonder beste | N | oordeel |
|---|---|---|---|---|---|---|---|
| C (2025 → 2026) | 300 | – | maar 123 trades | – | – | – | niet mogelijk |
| C (2025 → 2026) | 100 | dagen_sinds: 1, 2–3, 4+; sl_atr_d1: 0,5–0,8, <0,5 | 100 · +0.308 · +1.86 | 90 · +0.036 · +0.21 · +0.113 · +0.003 | 19 · +0.478 · +0.338 (aanwijzing, < 30) | 139 | houdt geen stand |
| C (2025 → 2026) | 50 | richting: long; gap: <−0,1, −0,1–0,1; uur_signaal: 08–11 NY, 12–16 NY, 18–01 NY | 53 · +0.907 · +3.95 | 34 · -0.106 · -0.38 · -0.182 · -0.200 | 7 · -0.415 · -0.909 (aanwijzing, < 30) | 180 | houdt geen stand |
| A (2025–26 → 2010–2019) | 300 | – | maar 225 trades | – | – | – | niet mogelijk |
| A (2025–26 → 2010–2019) | 100 | trend_d1: mee, neutraal; gap: >0,1, −0,1–0,1; rend20: <−2, >2, −2–0 | 100 · +0.646 · +3.76 | 167 · -0.053 · -0.41 · -0.456 · -0.071 | – | 183 | houdt geen stand |
| A (2025–26 → 2010–2019) | 50 | trend_d1: mee, neutraal; gap: >0,1, −0,1–0,1; uur_signaal: 02–07 NY, 08–11 NY, 18–01 NY; dagen_sinds: 1, 4+, eerste | 50 · +0.909 · +3.20 | 78 · -0.061 · -0.31 · -0.451 · -0.100 | – | 226 | verkenning |
| B (2010–2019 → 2025–26) | 300 | nfp_dag: nee; kosten: 0,06–0,12, 0,12–0,20, <0,06; dagen_sinds: 1, 2–3, 4+ | 302 · -0.106 · -1.04 | 214 · +0.151 · +1.35 · -0.078 · +0.137 | – | 196 | houdt geen stand |
| B (2010–2019 → 2025–26) | 100 | kosten: 0,12–0,20, <0,06, >0,20; uur_signaal: 02–07 NY, 08–11 NY, 18–01 NY; dagen_sinds: 1, 2–3, eerste | 100 · +0.235 · +1.30 | 183 · +0.096 · +0.84 · -0.033 · +0.080 | – | 199 | houdt geen stand |
| B (2010–2019 → 2025–26) | 50 | richting: long; kosten: 0,12–0,20, <0,06, >0,20; gap: <−0,1, −0,1–0,1; dagen_sinds: 1, 2–3, eerste | 54 · +0.480 · +1.81 | 102 · +0.433 · +2.36 · +0.011 · +0.408 | – | 243 | verkenning |

## 3. Handcontrole

10/10 trades: O, RG, signaal, instap, SL en TP apart nagerekend en gelijk. De uitstap komt van dezelfde motor als Test #1.

| dag | richting | O · RG | instap | SL | TP | uitstap | R | zelfde |
|---|---|---|---|---|---|---|---|---|
| 2026-01-22 | long | O 4832.77 · RG 132.48 | 2026-01-22 22:15:00 @ 4926.30 | 4833.56 | 5204.52 | 2026-01-28 03:30:00 · TP | +2.973 | ja |
| 2025-01-23 | short | O 2756.12 · RG 22.85 | 2025-01-23 15:45:00 @ 2737.62 | 2753.62 | 2689.62 | 2025-01-23 18:30:00 · SL | -1.021 | ja |
| 2026-05-19 | short | O 4568.21 · RG 103.76 | 2026-05-19 16:30:00 @ 4491.95 | 4564.58 | 4274.06 | 2026-05-21 04:15:00 · SL | -1.016 | ja |
| 2018-02-20 | short | O 1346.66 · RG 5.57 | 2018-02-20 03:30:00 @ 1341.89 | 1345.79 | 1330.19 | 2018-02-20 19:30:00 · TP | +2.979 | ja |
| 2026-01-27 | long | O 5013.15 · RG 120.92 | 2026-01-27 12:00:00 @ 5099.14 | 5014.50 | 5353.06 | 2026-01-28 22:15:00 · TP | +2.994 | ja |
| 2017-09-13 | short | O 1331.67 · RG 9.48 | 2017-09-13 17:30:00 @ 1323.87 | 1330.51 | 1303.95 | 2017-09-14 20:45:00 · SL | -1.110 | ja |
| 2017-07-03 | short | O 1241.54 · RG 9.03 | 2017-07-03 10:30:00 @ 1234.76 | 1241.08 | 1215.80 | 2017-07-07 16:00:00 · TP | +2.734 | ja |
| 2018-02-26 | long | O 1328.20 · RG 6.33 | 2018-02-26 03:45:00 @ 1334.36 | 1329.93 | 1347.65 | 2018-02-27 15:00:00 · SL | -1.165 | ja |
| 2017-10-13 | long | O 1293.37 · RG 7.83 | 2017-10-13 15:45:00 @ 1301.98 | 1296.50 | 1318.42 | 2017-10-16 21:30:00 · SL | -1.279 | ja |
| 2018-06-07 | long | O 1296.41 · RG 8.00 | 2018-06-07 15:30:00 @ 1302.87 | 1297.27 | 1319.67 | 2018-06-07 16:15:00 · SL | -1.059 | ja |

## 4. Weerlegging (spec Bot 4)

- ✗ toets C slaagt: stoppen
- ✗ netto > 0 sinds mei 2017 (alle periodes): -0.004R
- ✓ 2026 apart > 0: +0.059R
- ✓ beter dan de uitbraak van gisteren (alle periodes): -0.004 vs -0.021R
- ✓ ≥ 2 signalen per week (elke periode): 2.4, 2.4, 2.6, 2.5

## Oordeel: **STOPPEN**

## Wat opvalt (toelichting Claude)

- **De winst van 2025 is de goud-rally, geen voordeel van de setup.** Het long-been haalt +0,70R in 2025, maar in 2026 is dat −0,00R. De placebo (zelfde SL, TP en looptijd op een willekeurige dag) doet het in 2026 zelfs iets beter dan Williams: +0,074 tegenover +0,059R. Dat klopt met de waarschuwing van de bron.
- **Toets C faalt.** Zoeken op 2025 vindt +0,31 tot +0,91R; in 2026 wordt dat +0,04 en −0,11R.
- **De vergelijkingsregel valt op.** De gewone uitbraak van het high of low van gisteren (zelfde SL van 0,7 × RG, 3R, max 5 dagen) staat in alle recente periodes positief: 2025 +0,20R (213 trades), 2026 +0,21R (162), vooruit +0,24R (47). In 2017–2019 is hij −0,20R. Dat is geen vondst van deze test: hij was alleen de vergelijking, en niemand heeft hem vooraf als hypothese gekozen. Wil Bot 4 hem testen, dan als nieuwe spec door de volledige toets C (zoeken op 2025, meten op 2026), met eigen placebo.
- KATSU Live is niet aangeraakt.
