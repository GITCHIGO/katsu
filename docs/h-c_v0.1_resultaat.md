# H-C v0.1 — Test #1 + 60-daags trendfilter · resultaat

Eenmalige run volgens `docs/spec_h-c_v0.1.md` (één variant). Zelfde Test #1-code, uitvoering en kosten; alleen het filter op afgesloten dagsloten is toegevoegd. Geen trades in 2020–2024. R = na alle kosten (spread, commissie, slippage, swap).

## 2010–2019

Signalen van 01-01-2010 t/m 31-12-2019. Zonder geldige filterwaarde (te weinig dagen aan het begin): 9 trades, in geen van beide reeksen meegeteld.

| pair | reeks | trades | winrate | gem. R | totaal R | max DD (R) |
|---|---|---|---|---|---|---|
| EURUSD | Test #1 zonder filter | 359 | 42% | -0.140 | -50.4 | 62.2 |
| EURUSD | **H-C (met filter)** | 197 | 41% | -0.156 | -30.7 | 42.6 |
| EURUSD | weggefilterd | 167 | 44% | -0.105 | -17.5 | 22.2 |
| GBPUSD | Test #1 zonder filter | 370 | 38% | -0.232 | -86.0 | 86.0 |
| GBPUSD | **H-C (met filter)** | 200 | 37% | -0.253 | -50.5 | 51.3 |
| GBPUSD | weggefilterd | 170 | 39% | -0.209 | -35.5 | 35.5 |
| XAUUSD | Test #1 zonder filter | 64 | 45% | -0.012 | -0.8 | 12.6 |
| XAUUSD | **H-C (met filter)** | 29 | 41% | -0.065 | -1.9 | 9.2 |
| XAUUSD | weggefilterd | 36 | 50% | +0.078 | +2.8 | 7.3 |
| totaal | Test #1 zonder filter | 793 | 40% | -0.173 | -137.2 | 140.8 |
| totaal | **H-C (met filter)** | 426 | 39% | -0.195 | -83.1 | 89.4 |
| totaal | weggefilterd | 373 | 43% | -0.134 | -50.1 | 50.1 |

| pair | Δ gem. R (H-C − Test #1) | t (behouden vs weggefilterd) | nieuw erbij in H-C |
|---|---|---|---|
| EURUSD | -0.015 | -0.55 | 5 |
| GBPUSD | -0.020 | -0.38 | 0 |
| XAUUSD | -0.053 | -0.61 | 1 |
| totaal | -0.022 | -0.89 | 6 |

- Het filter houdt 426 van de 793 trades over (54%); 6 daarvan komen er nieuw bij omdat een eerdere trade niet meer blokkeert.
- Mee met de trend -0.195R per trade · tegen de trend -0.134R per trade.
- Long/short in H-C: 216/210 (Test #1: 391/402).

## 2025–26

Signalen van 01-01-2025 t/m 09-10-2026. Zonder geldige filterwaarde (te weinig dagen aan het begin): 0 trades, in geen van beide reeksen meegeteld.

| pair | reeks | trades | winrate | gem. R | totaal R | max DD (R) |
|---|---|---|---|---|---|---|
| EURUSD | Test #1 zonder filter | 47 | 51% | +0.086 | +4.0 | 6.5 |
| EURUSD | **H-C (met filter)** | 20 | 40% | -0.112 | -2.2 | 6.2 |
| EURUSD | weggefilterd | 28 | 57% | +0.185 | +5.2 | 4.4 |
| GBPUSD | Test #1 zonder filter | 55 | 62% | +0.300 | +16.5 | 4.2 |
| GBPUSD | **H-C (met filter)** | 30 | 57% | +0.208 | +6.2 | 3.4 |
| GBPUSD | weggefilterd | 25 | 68% | +0.411 | +10.3 | 2.2 |
| XAUUSD | Test #1 zonder filter | 52 | 54% | +0.288 | +15.0 | 6.7 |
| XAUUSD | **H-C (met filter)** | 38 | 53% | +0.225 | +8.6 | 5.7 |
| XAUUSD | weggefilterd | 14 | 57% | +0.457 | +6.4 | 4.1 |
| totaal | Test #1 zonder filter | 154 | 56% | +0.231 | +35.5 | 8.1 |
| totaal | **H-C (met filter)** | 88 | 51% | +0.143 | +12.6 | 7.3 |
| totaal | weggefilterd | 67 | 61% | +0.326 | +21.8 | 5.3 |

| pair | Δ gem. R (H-C − Test #1) | t (behouden vs weggefilterd) | nieuw erbij in H-C |
|---|---|---|---|
| EURUSD | -0.198 | -0.66 | 1 |
| GBPUSD | -0.092 | -0.64 | 0 |
| XAUUSD | -0.062 | -0.55 | 0 |
| totaal | -0.088 | -0.86 | 1 |

- Het filter houdt 88 van de 154 trades over (57%); 1 daarvan komen er nieuw bij omdat een eerdere trade niet meer blokkeert.
- Mee met de trend +0.143R per trade · tegen de trend +0.326R per trade.
- Long/short in H-C: 62/26 (Test #1: 85/69).

## Handcontrole: 10 willekeurige H-C-trades

Dagsloten apart opnieuw berekend (kalenderdagen met data, gewone filter op datum < signaaldag).

| periode | pair | richting | signaal | D−1 (slot) | D−61 (slot) | vóór signaaldag | beslissing klopt | trade = Test #1 |
|---|---|---|---|---|---|---|---|---|
| 2010–2019 | EURUSD | long | 11-03-2016 11:30 | 10-03-2016 (1.1176) | 15-12-2015 (1.0929) | ja | ja | ja |
| 2010–2019 | GBPUSD | long | 20-01-2017 14:15 | 19-01-2017 (1.234) | 27-10-2016 (1.2159) | ja | ja | ja |
| 2010–2019 | GBPUSD | short | 08-08-2019 15:00 | 07-08-2019 (1.2143) | 15-05-2019 (1.2842) | ja | ja | ja |
| 2010–2019 | GBPUSD | short | 11-09-2015 17:45 | 10-09-2015 (1.5441) | 18-06-2015 (1.5877) | ja | ja | ja |
| 2010–2019 | EURUSD | short | 25-04-2019 11:45 | 24-04-2019 (1.1152) | 30-01-2019 (1.1479) | ja | ja | ja |
| 2025–26 | EURUSD | short | 07-01-2025 15:00 | 06-01-2025 (1.039) | 10-10-2024 (1.0937) | ja | ja | ja |
| 2025–26 | GBPUSD | long | 22-05-2025 14:30 | 21-05-2025 (1.3419) | 26-02-2025 (1.2677) | ja | ja | ja |
| 2025–26 | GBPUSD | long | 30-05-2025 13:30 | 29-05-2025 (1.3491) | 06-03-2025 (1.2881) | ja | ja | ja |
| 2025–26 | GBPUSD | long | 24-08-2026 15:00 | 21-08-2026 (1.3642) | 29-05-2026 (1.3454) | ja | ja | ja |
| 2025–26 | GBPUSD | short | 24-07-2026 12:30 | 23-07-2026 (1.3314) | 30-04-2026 (1.3602) | ja | ja | ja |

10/10 trades in orde.

## Beslisregel (vooraf vastgelegd, spec §5)

- 2010–2019: Test #1 -0.173R → H-C -0.195R per trade (Δ -0.022; vereist ≥ +0,05)
- 2025–26: Test #1 +0.231R → H-C +0.143R per trade (Δ -0.088; vereist ≥ +0,05)
- Δ ≥ +0,05 in beide periodes: nee
- H-C 2010–2019 ≥ 0,00R: nee (-0.195)
- H-C 2025–26 ≥ +0,20R: nee (+0.143)

**Besluit: NO-GO — stoppen, niet bijsturen op 30/50/100 dagen.**

## Wat dit betekent (toelichting Claude)

- **De vraag is beantwoord, en het antwoord is nee.** Het verlies van Test #1 vóór 2025 komt niet door trades tegen de grote trend in. Trades mee met de 60-daagse trend zijn er zelfs iets slechter (−0,195R) dan trades ertegen in (−0,134R). Het probleem zit dieper: Test #1 verliest vóór 2025 in beide richtingen.
- **In 2025–26 maakt het filter Test #1 slechter.** Het gemiddelde zakt van +0,23R naar +0,14R per trade. Dat past bij hoe Test #1 gebouwd is: de setup koopt bewust tegen de M15-trend in (een terugkeer naar het gemiddelde), dus een trendfilter werkt ertegen.
- **Valkuil, niet doen:** "dan alleen tegen de trend in". Dat is een conclusie achteraf en het verschil is niet significant (t ≈ −0,9). Het zou opnieuw bijsturen op dezelfde data zijn.
- **Wat dit zegt over Test #1:** de filters van Test #1 zijn gekozen op 2025–26. Dat het vóór 2025 in alle richtingen verliest, maakt de kans groot dat het resultaat van 2025–26 grotendeels door die keuze komt. De echte toets blijft de vooruit-test en de demo. Daar staat Test #1 nu op 23 trades en +0,50R gemiddeld; dat is nog te weinig om iets te bewijzen.
- KATSU Live (Test #1 en Zone) is niet aangeraakt.
