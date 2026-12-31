# CCI-momentum 20 / ±100 XAUUSD H1 v0.1 · lus C

Volgens `docs/spec_cci_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2). XAUUSD = hoofdtest; EURUSD/GBPUSD met dezelfde regels alleen voor de tabel per pair. Vooruit-periode 10 okt – 30-12-2026 (live-candles VPS); daarbinnen apart vanaf 31 okt (na de bron). KATSU-prijsregels: spread (min, rollover-verbreding), commissie, slippage, swap met driedubbele woensdag.

## 1. XAUUSD zonder filters (basis)

| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |
|---|---|---|---|---|---|---|---|---|
| 2025 | 296 | +12.9 | +0.044 | 32% | +0.62 | +0.004 | 22.9 | -0.026 |
| 2026 jan | 23 | +8.7 | +0.377 | 35% | +0.76 | -0.225 | 5.8 | -0.249 |
| 2026 feb–9 okt | 198 | +35.4 | +0.179 | 38% | +1.68 | -0.143 | 8.7 | +0.057 |
| 2026 totaal (t/m 9 okt) | 221 | +44.1 | +0.200 | 38% | +1.84 | -0.152 | 8.7 | +0.083 |
| vooruit vanaf 10 okt | 65 | +3.6 | +0.056 | 34% | +0.35 | +0.111 | 11.6 | -0.194 |
|   waarvan vanaf 31 okt | 48 | +3.8 | +0.080 | 35% | +0.38 | -0.022 | 11.6 | -0.262 |

### Long en short apart (2025 · 2026)

| been | 2025 | 2026 (t/m 9 okt) | vooruit |
|---|---|---|---|
| long | 151 · +0.347R · +52.4 | 110 · +0.212R · +23.3 | 31 · -0.282R · -8.7 |
| short | 145 · -0.273R · -39.5 | 111 · +0.187R · +20.8 | 34 · +0.364R · +12.4 |

### Vooraf vastgelegde varianten (XAUUSD, zonder filters)

| variant | 2025: trades · gem. R · totaal | 2026: trades · gem. R · totaal | vooruit: trades · gem. R |
|---|---|---|---|
| basis (geen SL) | 296 · +0.044 · +12.9 | 221 · +0.200 · +44.1 | 65 · +0.056 · +3.6 |
| 1,5× spread | 296 · +0.041 · +12.0 | 221 · +0.198 · +43.8 | 65 · +0.054 · +3.5 |
| SL 2 × ATR H1 | 296 · +0.059 · +17.4 | 222 · +0.203 · +45.0 | 66 · +0.066 · +4.3 |

## 2. Per pair, zonder filters

| pair | 2025: trades · gem. R · totaal R | 2026: trades · gem. R · totaal R | vooruit: trades · gem. R · totaal R |
|---|---|---|---|
| XAUUSD | 296 · +0.044 · +12.9 | 221 · +0.200 · +44.1 | 65 · +0.056 · +3.6 |
| EURUSD | 349 · -0.097 · -33.9 | 248 · -0.012 · -3.1 | 75 · -0.176 · -13.2 |
| GBPUSD | 328 · -0.028 · -9.1 | 248 · +0.024 · +5.9 | 74 · -0.102 · -7.5 |

\* onder 30 trades: alleen een aanwijzing.

## 3. Lus C op XAUUSD: zoeken op 2025 → meten op 2026

| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |
|---|---|---|---|---|---|---|
| 100+ | richting: long; vorige_swing: 100–200, <100; afstand_sma: 0,5–1, >1 | 107 · +53.3 · +0.498 · 37% | 77 · +12.7 · +0.164 · 35% · +0.80 · -0.135 · 10.8 | 24 · -6.7 · -0.278 (aanwijzing, < 30) | 92 | houdt geen stand |
| 50+ | richting: long; afstand_sma: 0,5–1, >1; bars_sinds: <10, >30 | 50 · +29.4 · +0.587 · 42% | 46 · +1.2 · +0.026 · 35% · +0.17 · -0.226 · 5.8 | 12 · -4.0 · -0.333 (aanwijzing, < 30) | 92 | houdt geen stand |

**100+:** vanaf 31 okt 16 trades · -0.064R

Dezelfde filters op elk pair (informatie; gekozen op XAUUSD 2025):

| pair | 2025: trades · gem. R · totaal R | 2026: trades · gem. R · totaal R | vooruit: trades · gem. R · totaal R |
|---|---|---|---|
| XAUUSD | 107 · +0.498 · +53.3 | 77 · +0.164 · +12.7 | 24 · -0.278 · -6.7 * |
| EURUSD | 113 · +0.003 · +0.3 | 70 · +0.069 · +4.9 | 23 · -0.554 · -12.7 * |
| GBPUSD | 109 · +0.107 · +11.6 | 82 · -0.021 · -1.7 | 25 · -0.361 · -9.0 * |

\* onder 30 trades: alleen een aanwijzing.

**50+:** vanaf 31 okt 6 trades · -0.103R

Dezelfde filters op elk pair (informatie; gekozen op XAUUSD 2025):

| pair | 2025: trades · gem. R · totaal R | 2026: trades · gem. R · totaal R | vooruit: trades · gem. R · totaal R |
|---|---|---|---|
| XAUUSD | 50 · +0.587 · +29.4 | 46 · +0.026 · +1.2 | 12 · -0.333 · -4.0 * |
| EURUSD | 64 · -0.107 · -6.9 | 46 · -0.195 · -9.0 | 16 · -0.438 · -7.0 * |
| GBPUSD | 61 · -0.104 · -6.3 | 49 · +0.033 · +1.6 | 19 · -0.595 · -11.3 * |

\* onder 30 trades: alleen een aanwijzing.

Lat (2026): totaal R > 0, gem. ≥ +0,05R, t ≥ 2, beter dan de placebo, vooruit niet negatief (< 30 trades = aanwijzing).

## 4. Weerlegging (spec Bot 4, op 2026, zonder filters)

- ✓ — netto 2026 +0.200R per trade (spec: weerlegd onder +0,1R)
- ✓ — shorts 2026 +0.187R; totaal +0.200 vs placebo -0.152R
- ✓ — jan 2026 +8.7R · feb–9 okt +35.4R
- ✓ — 1,5× spread 2026 +0.198R
- ✓ — vanaf 31 okt 48 trades · +0.080R

## 5. Handcontrole

10/10 trades: CCI-kruising (aparte CCI met pandas), instaptijd, vulprijs en uitstaptijd (CCI terug door 0) gelijk.

| richting | signaal | instap | uitstap | R | zelfde |
|---|---|---|---|---|---|
| short | signaal 2026-01-16 17:00:00 (CCI 14 → -329) | 2026-01-16 18:00:00 @ 4571.00 | 2026-01-19 02:00:00 @ 4673.05 | -2.676 | ja |
| short | signaal 2025-07-03 15:00:00 (CCI -59 → -280) | 2025-07-03 16:00:00 @ 3324.21 | 2025-07-04 08:00:00 @ 3341.22 | -0.813 | ja |
| short | signaal 2025-09-11 05:00:00 (CCI -50 → -144) | 2025-09-11 06:00:00 @ 3637.06 | 2025-09-11 19:00:00 @ 3633.49 | +0.203 | ja |
| short | signaal 2025-03-14 18:00:00 (CCI -27 → -102) | 2025-03-14 19:00:00 @ 2984.37 | 2025-03-17 03:00:00 @ 2990.42 | -0.383 | ja |
| long | signaal 2026-06-22 03:00:00 (CCI -63 → 112) | 2026-06-22 04:00:00 @ 4201.17 | 2026-06-22 19:00:00 @ 4182.58 | -0.434 | ja |
| short | signaal 2026-06-09 17:00:00 (CCI 82 → -275) | 2026-06-09 18:00:00 @ 4300.34 | 2026-06-11 11:00:00 @ 4105.32 | +5.050 | ja |
| long | signaal 2025-06-11 22:00:00 (CCI 48 → 154) | 2025-06-11 23:00:00 @ 3347.19 | 2025-06-16 08:00:00 @ 3427.25 | +3.031 | ja |
| short | signaal 2025-03-06 10:00:00 (CCI -71 → -194) | 2025-03-06 11:00:00 @ 2904.57 | 2025-03-06 18:00:00 @ 2914.88 | -0.854 | ja |
| long | signaal 2025-10-10 18:00:00 (CCI 46 → 156) | 2025-10-10 19:00:00 @ 3998.35 | 2025-10-14 10:00:00 @ 4112.03 | +3.022 | ja |
| long | signaal 2025-07-31 11:00:00 (CCI 58 → 110) | 2025-07-31 12:00:00 @ 3310.27 | 2025-07-31 20:00:00 @ 3294.79 | -0.844 | ja |

Gem. houdduur 23 uur · gem. swap 0.016R per trade.

## Oordeel: **STOPPEN**

## Wat opvalt (toelichting Claude)

- **De regel zonder filters is het sterkste resultaat tot nu toe, maar haalt de lat net niet.** In 2026: 221 trades, +0,200R per trade, +44,1R totaal, ruim beter dan de placebo (−0,152R), en niet uit januari alleen (feb–9 okt +35,4R). De vooruit-periode is positief: +0,056R over 65 trades, en +0,080R over 48 trades vanaf 31 okt. Alleen **t = 1,84** blijft onder 2. Zonder de 3 beste trades is 2026 nog +0,083R, maar de vooruit-periode dan −0,19R.
- **In 2025 deed dezelfde regel niets:** +0,044R, t 0,62. Een zoektocht op 2025 kan hem dus nooit als "regime" vinden. De zoektocht koos "alleen long" (de rally van 2025); in 2026 gaf dat +0,16 en +0,03R, met een negatieve vooruit-periode. Dat het hele systeem in 2026 werkt (long +0,21R én short +0,19R), en niet alleen de long-kant, is opvallend.
- **Alleen goud.** EURUSD −0,01R en GBPUSD +0,02R in 2026.
- **Oordeel volgens de regels: stoppen.** Beide niveaus falen, en de regel zonder filters haalt t ≥ 2 niet. Wie hem toch wil volgen, kan hem ongewijzigd laten meelopen en na meer vooruit-data opnieuw meten. Pas dan wordt het iets, en dat is Mago's beslissing. Dit is strategie 6 onder lus C: de kans op een toevalstreffer stijgt met elke strategie.
