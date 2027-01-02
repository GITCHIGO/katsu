# ATR-volatiliteitsuitbraak XAUUSD M15 v0.1 · lus C

Volgens `docs/spec_atr_uitbraak_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2). XAUUSD = hoofdtest; EURUSD/GBPUSD dezelfde regels, alleen voor de tabel per pair. Vooruit-periode 10 okt – 31-12-2026. KATSU-motor: spread (min, rollover-verbreding), commissie, slippage; swap met driedubbele woensdag. Max 1 positie tegelijk.

## 0. Vooraf gemeten: SL-afstand (XAUUSD, alle kandidaat-trades 2025–nu vóór de minimum-SL)

- In $: mediaan 12.94 · kwartielen 8.41 / 19.70
- In ATR(14) D1: mediaan 0.162 · kwartielen 0.122 / 0.227
- De minimum-SL (0,1 × ATR D1) filtert 12% van de kandidaat-trades weg (door de regel 'max 1 positie' kan het aantal echte trades licht anders uitvallen).

## 1. XAUUSD zonder filters (basis)

| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |
|---|---|---|---|---|---|---|---|---|
| 2025 | 614 | +69.2 | +0.113 | 46% | +2.02 | -0.055 | 21.3 | +0.106 |
| 2026 | 439 | +15.8 | +0.036 | 42% | +0.56 | -0.045 | 30.7 | +0.026 |
| vooruit | 143 | -32.1 | -0.225 | 32% | -2.33 | -0.134 | 32.5 | -0.262 |

### Long en short apart

| been | 2025 | 2026 (t/m 9 okt) | vooruit |
|---|---|---|---|
| long | 372 · +0.176 · +65.4 | 195 · +0.095 · +18.5 | 54 · -0.347 · -18.7 |
| short | 242 · +0.016 · +3.8 | 244 · -0.011 · -2.7 | 89 · -0.151 · -13.4 |

Per cel: trades · gem. R · totaal R.

### Varianten (XAUUSD, zonder filters)

| variant | 2025 | 2026 (t/m 9 okt) | vooruit | winrate 2026 |
|---|---|---|---|---|
| basis (buffer + minimum-SL) | 614 · +0.113 · +69.2 | 439 · +0.036 · +15.8 | 143 · -0.225 · -32.1 | 42% |
| zonder minimum-SL (info) | 664 · +0.092 · +61.2 | 507 · +0.037 · +18.7 | 165 · -0.196 · -32.4 | 42% |
| 1,5× spread | 618 · +0.114 · +70.4 | 441 · +0.031 · +13.8 | 143 · -0.225 · -32.1 | 42% |
| variant 1: origineel van de bron | 716 · +0.074 · +52.9 | 538 · +0.033 · +17.8 | 170 · -0.166 · -28.2 | 43% |
| variant 2: zonder H1-filter | 857 · +0.035 · +29.9 | 601 · +0.048 · +28.6 | 204 · -0.094 · -19.1 | 43% |

## 2. Per pair, zonder filters

| pair | 2025 | 2026 (t/m 9 okt) | vooruit |
|---|---|---|---|
| XAUUSD | 614 · +0.113 · +69.2 | 439 · +0.036 · +15.8 | 143 · -0.225 · -32.1 |
| EURUSD | 566 · -0.087 · -49.1 | 452 · -0.246 · -111.0 | 138 · -0.160 · -22.1 |
| GBPUSD | 583 · -0.152 · -88.7 | 446 · -0.221 · -98.5 | 163 · -0.142 · -23.2 |

\* onder 30 trades: alleen een aanwijzing.

## 3. Lus C op XAUUSD: zoeken op 2025 → meten op 2026

| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |
|---|---|---|---|---|---|---|
| 100+ | richting: long; body: 0,5–0,8, >0,8; sl_d1: 0,2–0,4, >0,4; spread_r: <0,02, >0,05 | 110 · +49.8 · +0.453 · 59% | 65 · +14.1 · +0.216 · 49% · +1.32 · -0.212 · 9.2 | 21 · -5.0 · -0.239 (aanwijzing, < 30) | 128 | houdt geen stand |
| 50+ | richting: long; body: 0,5–0,8, >0,8; sl_d1: 0,2–0,4, >0,4; sessie: Londen, Tokyo, buiten; spread_r: <0,02, >0,05 | 51 · +33.2 · +0.651 · 67% | 29 · +8.2 · +0.283 · 52% · +1.53 · -0.157 · 6.1 | 12 · -0.8 · -0.067 (aanwijzing, < 30) | 171 | houdt geen stand |

Dezelfde filters (100+) op elk pair — informatie, gekozen op XAUUSD 2025:

| pair | 2025 | 2026 | vooruit |
|---|---|---|---|
| XAUUSD | 110 · +0.453 · +49.8 | 65 · +0.216 · +14.1 | 21 · -0.239 · -5.0 |
| EURUSD | 113 · -0.021 · -2.3 | 80 · -0.212 · -17.0 | 16 · -0.335 · -5.4 |
| GBPUSD | 92 · -0.313 · -28.8 | 77 · -0.159 · -12.2 | 21 · -0.002 · -0.0 |

Dezelfde filters (50+) op elk pair — informatie, gekozen op XAUUSD 2025:

| pair | 2025 | 2026 | vooruit |
|---|---|---|---|
| XAUUSD | 51 · +0.651 · +33.2 | 29 · +0.283 · +8.2 | 12 · -0.067 · -0.8 |
| EURUSD | 47 · +0.120 · +5.7 | 36 · -0.234 · -8.4 | 7 · -0.077 · -0.5 |
| GBPUSD | 44 · -0.420 · -18.5 | 28 · -0.178 · -5.0 | 8 · +0.827 · +6.6 |

Lat (2026): totaal R > 0, gem. ≥ +0,05R, t ≥ 2, beter dan de placebo, vooruit niet negatief (< 30 = aanwijzing).

## 4. Weerlegging (spec Bot 4, 2026, zonder filters)

- ✓ — netto 2026 +0.036R per trade (totaal +15.8R)
- ✓ — winrate 2026 42% (grens ~42% bij 1,5R)
- ✓ — tegenover de placebo: +0.036 vs -0.045R
- ✓ — met minimum-SL +0.036R · zonder de 3 beste +0.026R
- ✓ — 1,5× spread 2026 +0.031R

## 5. Handcontrole

10/10 trades: signaal (eigen ATR), H1-filter (eigen H1 + EMA50), instap, SL en TP apart nagerekend en gelijk; de uitstap komt van de motor van Test #1.

| richting | signaalcandle | instap | SL | TP | uitstap | R | zelfde |
|---|---|---|---|---|---|---|---|
| long | 2026-08-28 09:45:00 | 2026-08-28 10:00:00 @ 4613.03 | 4587.34 | 4651.57 | 2026-08-28 17:00:00 · SL | -1.013 | ja |
| short | 2026-10-08 08:45:00 | 2026-10-08 09:00:00 @ 4117.50 | 4127.73 | 4102.16 | 2026-10-08 10:15:00 · SL | -1.032 | ja |
| long | 2026-09-17 14:45:00 | 2026-09-17 15:00:00 @ 4350.33 | 4323.57 | 4390.47 | 2026-09-18 09:15:00 · TP | +1.482 | ja |
| long | 2026-01-22 17:15:00 | 2026-01-22 17:30:00 @ 4854.26 | 4835.11 | 4882.99 | 2026-01-22 18:30:00 · TP | +1.496 | ja |
| short | 2026-04-06 02:15:00 | 2026-04-06 02:30:00 @ 4609.70 | 4636.07 | 4570.15 | 2026-04-06 04:00:00 · SL | -1.013 | ja |
| long | 2025-10-09 14:30:00 | 2025-10-09 14:45:00 @ 4044.62 | 4035.40 | 4058.45 | 2025-10-09 16:30:00 · SL | -1.036 | ja |
| long | 2025-02-24 09:30:00 | 2025-02-24 09:45:00 @ 2944.21 | 2939.19 | 2951.74 | 2025-02-24 10:30:00 · SL | -1.066 | ja |
| long | 2026-09-22 20:45:00 | 2026-09-22 21:00:00 @ 4351.33 | 4337.43 | 4372.18 | 2026-09-23 05:00:00 · SL | -1.053 | ja |
| short | 2025-11-14 13:45:00 | 2025-11-14 14:00:00 @ 4132.65 | 4154.88 | 4099.30 | 2025-11-14 15:00:00 · TP | +1.497 | ja |
| long | 2026-07-21 17:00:00 | 2026-07-21 17:15:00 @ 4066.31 | 4050.75 | 4089.65 | 2026-07-22 03:00:00 · TP | +1.469 | ja |

Uitstap 2026: {'SL': 254, 'TP': 185}. Gem. swap 0.005R per trade · gem. looptijd 5.5 uur.

## Oordeel: **STOPPEN**

## Wat opvalt (toelichting Claude)

- **Het verloop van de bron komt precies terug, en daarna verdwijnt de edge.** 2025, het jaar van de bron (data t/m 2025), is goed: +0,113R per trade over 614 trades, t 2,02. In 2026 zakt dat naar +0,036R (t 0,56). In de vooruit-periode is het **−0,225R per trade over 143 trades** (t −2,33), duidelijk negatief en slechter dan de placebo (−0,134R).
- **De weerleggingspunten van Bot 4 worden in 2026 net gehaald**: netto +0,036R, winrate 42%, beter dan de placebo, en het houdt stand bij 1,5× spread. Maar het is zo weinig dat de lat van lus C (≥ +0,05R, t ≥ 2) het niet haalt. De vooruit-periode maakt het helemaal af.
- **De winst zat bij long, in de goud-rally:** 2025 long +0,18R tegenover short +0,02R. In de vooruit-periode verliest long het meest (−0,35R).
- **De zoektocht kiest weer "alleen long"** met grote body's en een ruime SL. Dat geeft in 2026 +0,22 en +0,28R (t 1,32 en 1,53), maar in de vooruit-periode −0,24 en −0,07R.
- **EURUSD en GBPUSD zijn zwaar negatief** (−0,22 tot −0,25R in 2026). Het idee werkt, als het al werkte, alleen op goud.
- **De SL was bij goud meestal ruim genoeg:** mediaan $12,94 (0,16 × ATR D1). De minimum-SL filterde maar 12% weg, en de kosten spelen nauwelijks mee (1,5× spread: −0,005R).
