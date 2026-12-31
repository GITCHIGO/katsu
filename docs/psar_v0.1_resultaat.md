# Parabolic SAR 0,01/0,1 XAUUSD H1 v0.1 · lus C

Volgens `docs/spec_psar_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2). XAUUSD = hoofdtest; EURUSD/GBPUSD met dezelfde regels alleen voor de tabel per pair. Vooruit-periode 10 okt – 30-12-2026 (live-candles VPS); daarbinnen apart vanaf 31 okt (na de bron). KATSU-prijsregels: spread (min, rollover-verbreding), commissie, slippage, swap met driedubbele woensdag.

## 1. XAUUSD zonder filters (basis)

| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |
|---|---|---|---|---|---|---|---|---|
| 2025 | 209 | +21.3 | +0.102 | 42% | +1.24 | -0.031 | 13.0 | +0.044 |
| 2026 jan | 16 | -2.0 | -0.124 | 38% | -0.55 | +0.610 | 3.2 | -0.558 |
| 2026 feb–9 okt | 141 | +9.9 | +0.070 | 44% | +0.73 | -0.013 | 10.7 | -0.031 |
| 2026 totaal (t/m 9 okt) | 157 | +7.9 | +0.050 | 43% | +0.57 | +0.051 | 10.7 | -0.041 |
| vooruit vanaf 10 okt | 55 | +3.4 | +0.062 | 42% | +0.44 | -0.060 | 7.2 | -0.123 |
|   waarvan vanaf 31 okt | 40 | +3.9 | +0.097 | 42% | +0.53 | -0.108 | 7.2 | -0.143 |

### Long en short apart (2025 · 2026)

| been | 2025 | 2026 (t/m 9 okt) | vooruit |
|---|---|---|---|
| long | 104 · +0.400R · +41.6 | 79 · +0.032R · +2.5 | 27 · -0.191R · -5.2 |
| short | 105 · -0.193R · -20.3 | 78 · +0.069R · +5.3 | 28 · +0.306R · +8.6 |

### Vooraf vastgelegde varianten (XAUUSD, zonder filters)

| variant | 2025: trades · gem. R · totaal | 2026: trades · gem. R · totaal | vooruit: trades · gem. R |
|---|---|---|---|
| basis 0,01/0,1 (flip op de close) | 209 · +0.102 · +21.3 | 157 · +0.050 · +7.9 | 55 · +0.062 · +3.4 |
| 1,5× spread | 209 · +0.100 · +20.8 | 157 · +0.049 · +7.8 | 55 · +0.061 · +3.4 |
| intrabar-stop op SAR + buffer | 275 · +0.069 · +18.9 | 209 · +0.197 · +41.2 | 71 · +0.042 · +3.0 |
| buurinstelling 0,01/0,2 | 225 · +0.053 · +12.0 | 159 · +0.205 · +32.5 | 57 · +0.117 · +6.7 |

## 2. Per pair, zonder filters

| pair | 2025: trades · gem. R · totaal R | 2026: trades · gem. R · totaal R | vooruit: trades · gem. R · totaal R |
|---|---|---|---|
| XAUUSD | 209 · +0.102 · +21.3 | 157 · +0.050 · +7.9 | 55 · +0.062 · +3.4 |
| EURUSD | 229 · -0.065 · -14.9 | 177 · -0.029 · -5.2 | 55 · -0.004 · -0.2 |
| GBPUSD | 229 · -0.030 · -6.9 | 176 · -0.060 · -10.6 | 48 · +0.080 · +3.9 |

\* onder 30 trades: alleen een aanwijzing.

## 3. Lus C op XAUUSD: zoeken op 2025 → meten op 2026

| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |
|---|---|---|---|---|---|---|
| 100+ | richting: long; rend20: 0–2, >2, −2–0 | 102 · +40.9 · +0.401 · 52% | 56 · +6.1 · +0.108 · 43% · +0.59 · -0.089 · 8.9 | 13 · -7.4 · -0.566 (aanwijzing, < 30) | 77 | houdt geen stand |
| 50+ | richting: long; afstand_gisteren: >0,5, voorbij | 57 · +28.8 · +0.505 · 58% | 39 · +10.9 · +0.279 · 51% · +1.70 · +0.149 · 5.4 | 14 · -3.1 · -0.220 (aanwijzing, < 30) | 77 | houdt geen stand |

**100+:** vanaf 31 okt 9 trades · -0.459R

Dezelfde filters op elk pair (informatie; gekozen op XAUUSD 2025):

| pair | 2025: trades · gem. R · totaal R | 2026: trades · gem. R · totaal R | vooruit: trades · gem. R · totaal R |
|---|---|---|---|
| XAUUSD | 102 · +0.401 · +40.9 | 56 · +0.108 · +6.1 | 13 · -0.566 · -7.4 * |
| EURUSD | 96 · -0.020 · -1.9 | 53 · -0.093 · -5.0 | 4 · +0.221 · +0.9 * |
| GBPUSD | 96 · -0.054 · -5.2 | 62 · -0.047 · -2.9 | 9 · +0.086 · +0.8 * |

\* onder 30 trades: alleen een aanwijzing.

**50+:** vanaf 31 okt 9 trades · -0.121R

Dezelfde filters op elk pair (informatie; gekozen op XAUUSD 2025):

| pair | 2025: trades · gem. R · totaal R | 2026: trades · gem. R · totaal R | vooruit: trades · gem. R · totaal R |
|---|---|---|---|
| XAUUSD | 57 · +0.505 · +28.8 | 39 · +0.279 · +10.9 | 14 · -0.220 · -3.1 * |
| EURUSD | 55 · +0.037 · +2.0 | 45 · -0.198 · -8.9 | 14 · -0.056 · -0.8 * |
| GBPUSD | 58 · -0.092 · -5.3 | 46 · -0.262 · -12.1 | 13 · +0.286 · +3.7 * |

\* onder 30 trades: alleen een aanwijzing.

Lat (2026): totaal R > 0, gem. ≥ +0,05R, t ≥ 2, beter dan de placebo, vooruit niet negatief (< 30 trades = aanwijzing).

## 4. Weerlegging (spec Bot 4, op 2026, zonder filters)

- ✓ — netto 2026 +0.050R per trade (totaal +7.9R)
- ✓ — shorts 2026 +0.069R; totaal +0.050 vs placebo +0.051R
- ✓ — jan 2026 -2.0R · feb–9 okt +9.9R
- ✓ — 1,5× spread 2026 +0.049R
- ✓ — buurinstelling 0,01/0,2 in 2026 +0.205R
- ✓ — vanaf 31 okt 40 trades · +0.097R

## 5. Handcontrole

10/10 trades: flip (aparte SAR-berekening), instaptijd, vulprijs en uitstaptijd gelijk.

| richting | signaal | instap | uitstap | R | zelfde |
|---|---|---|---|---|---|
| short | flip 2025-07-17 10:00:00 | 2025-07-17 11:00:00 @ 3325.56 | 2025-07-18 10:00:00 @ 3342.43 | -0.337 | ja |
| short | flip 2025-10-14 15:00:00 | 2025-10-14 16:00:00 @ 4106.44 | 2025-10-15 05:00:00 @ 4182.09 | -1.050 | ja |
| short | flip 2026-06-23 05:00:00 | 2026-06-23 06:00:00 @ 4146.71 | 2026-06-25 03:00:00 @ 4012.78 | +1.796 | ja |
| short | flip 2025-01-27 01:00:00 | 2025-01-27 02:00:00 @ 2767.32 | 2025-01-28 12:00:00 @ 2743.84 | +1.244 | ja |
| long | flip 2026-09-08 02:00:00 | 2026-09-08 03:00:00 @ 4423.40 | 2026-09-08 22:00:00 @ 4375.42 | -0.842 | ja |
| long | flip 2025-11-18 10:00:00 | 2025-11-18 11:00:00 @ 4037.02 | 2025-11-19 19:00:00 @ 4074.40 | +0.948 | ja |
| short | flip 2025-04-01 18:00:00 | 2025-04-01 19:00:00 @ 3113.54 | 2025-04-02 20:00:00 @ 3131.87 | -0.536 | ja |
| long | flip 2026-05-07 09:00:00 | 2026-05-07 10:00:00 @ 4739.51 | 2026-05-08 01:00:00 @ 4678.35 | -1.149 | ja |
| short | flip 2026-08-28 18:00:00 | 2026-08-28 19:00:00 @ 4524.34 | 2026-09-02 15:00:00 @ 4332.77 | +1.770 | ja |
| short | flip 2025-06-03 16:00:00 | 2025-06-03 17:00:00 @ 3345.68 | 2025-06-04 18:00:00 @ 3377.83 | -0.710 | ja |

Gem. houdduur 28 H1-candles · gem. swap 0.017R per trade · R-minimum (0,1 × ATR D1) toegepast op 1 trade(s).

## Oordeel: **STOPPEN**

## Wat opvalt (toelichting Claude)

- **Zonder filters gebeurt er in 2026 niets.** Het resultaat is +0,050R per trade, met t 0,57, exact gelijk aan de placebo (+0,051R). Zonder de 3 beste trades is het negatief.
- **De winst van 2025 is de goud-rally.** Long haalde +0,40R per trade, short −0,19R. De zoektocht kiest daarom "alleen long". In 2026 levert dat nog +0,11R op (t 0,59) en +0,28R (t 1,70, 39 trades), maar de vooruit-periode is voor beide niveaus negatief.
- **Twee varianten ogen in 2026 beter:** de intrabar-stop (+0,20R, 209 trades) en 0,01/0,2 (+0,21R, 159 trades). Maar wie op 2025 kiest, kiest de basis (+0,10 tegenover +0,07 en +0,05R). Een variant kiezen omdat 2026 er beter uitziet, is kiezen op 2026, en dat mag niet. Wil Bot 4 er één testen, dan als nieuwe spec, gemeten op data die nog moet komen.
- **EURUSD en GBPUSD zijn negatief.** Wat er is, is alleen goud.
