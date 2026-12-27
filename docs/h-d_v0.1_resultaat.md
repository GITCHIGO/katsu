# H-D v0.1 — D1 mean-reversion RSI(2) · resultaat

Eenmalige run volgens `docs/spec_h-d_v0.1.md` (één parameterset, niets afgesteld). Data tot 09-10-2026. 2020–2024 is meteen weggegooid en niet gebruikt (reserve-eindtest). Alle R na spread (ook de verbreding rond middernacht, want de instap is op de dagopen), commissie en slippage; 'na' = ook na swap (huidige IC-tarieven, benadering).

## 2010–2019

| pair | trades | winrate | gem. R vóór swap | gem. R na | totaal R na | max DD (R) | gem. houdduur (d) | swap (R) | SIGNAAL / TIJD / SL |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 330 | 58% | -0.042 | -0.052 | -17.3 | 19.7 | 4.5 | 3.4 | 226 / 56 / 47 |
| GBPUSD | 348 | 55% | -0.019 | -0.035 | -12.2 | 14.3 | 4.6 | 5.5 | 237 / 59 / 51 |
| XAUUSD | 369 | 50% | -0.042 | -0.093 | -34.2 | 38.0 | 4.3 | 18.8 | 250 / 49 / 69 |
| totaal | 1047 | 54% | -0.034 | -0.061 | -55.5 | 59.1 | 4.5 | 25.8 | 713 / 164 / 167 |

Totaal-rij: totaal R, drawdown en swap mét de EUR/GBP-regel (0,5R); gem. R per trade zonder gewicht.

- Beste trade: +3.64R. Gemiddelde zonder de beste trade: -0.064R.
- Gem. commissie per trade 0.003R · gem. swap per trade 0.026R.
- Long 524 · short 523; gem. R na: long -0.063, short -0.058.

**Willekeurige instap** (zelfde SL, uitstap en kosten; 3141 trades, vaste seed): gem. -0.056R na kosten, winrate 54%. H-D minus willekeurig: -0.005R per trade.

**Samen met Test #1** (per maand, 120 maanden; Test #1 802 trades, -139.7R):
- correlatie van de maand-R: -0.09
- max drawdown per maand: Test #1 alleen 142.3R · Test #1 + H-D 197.8R (139% van Test #1 alleen)
- totaal: Test #1 -139.7R · H-D -55.5R · samen -195.2R

## 2025–26

| pair | trades | winrate | gem. R vóór swap | gem. R na | totaal R na | max DD (R) | gem. houdduur (d) | swap (R) | SIGNAAL / TIJD / SL |
|---|---|---|---|---|---|---|---|---|---|
| EURUSD | 63 | 54% | -0.096 | -0.108 | -6.8 | 8.5 | 4.2 | 0.8 | 41 / 11 / 11 |
| GBPUSD | 56 | 55% | -0.071 | -0.092 | -5.1 | 5.7 | 4.7 | 1.2 | 40 / 7 / 9 |
| XAUUSD | 59 | 54% | -0.094 | -0.107 | -6.3 | 8.8 | 4.4 | 0.7 | 34 / 8 / 17 |
| totaal | 178 | 54% | -0.087 | -0.103 | -17.0 | 18.2 | 4.4 | 2.1 | 115 / 26 / 37 |

Totaal-rij: totaal R, drawdown en swap mét de EUR/GBP-regel (0,5R); gem. R per trade zonder gewicht.

- Beste trade: +2.72R. Gemiddelde zonder de beste trade: -0.119R.
- Gem. commissie per trade 0.004R · gem. swap per trade 0.015R.
- Long 78 · short 100; gem. R na: long -0.045, short -0.148.

**Willekeurige instap** (zelfde SL, uitstap en kosten; 534 trades, vaste seed): gem. -0.035R na kosten, winrate 53%. H-D minus willekeurig: -0.067R per trade.

**Samen met Test #1** (per maand, 22 maanden; Test #1 154 trades, +35.5R):
- correlatie van de maand-R: +0.29
- max drawdown per maand: Test #1 alleen 5.2R · Test #1 + H-D 14.3R (273% van Test #1 alleen)
- totaal: Test #1 +35.5R · H-D -17.0R · samen +18.5R

## Handcontrole: 10 willekeurige trades opnieuw uitgerekend

Een tweede, aparte uitwerking (gewone lussen voor RSI, ATR, SMA en de candles) rekende 10/10 trades exact hetzelfde uit (vulprijs, SL, reden, uitstaptijd en -prijs).

| periode | pair | richting | RSI(2) signaaldag | vulling | SL | uitstap | reden | R bruto | zelfde |
|---|---|---|---|---|---|---|---|---|---|
| 2010–2019 | EURUSD | LONG | 0.5 | 04-10-2018 00:00 @ 1.1477 | 1.1308 | 11-10-2018 00:00 @ 1.1518 | SIGNAAL | +0.244 | ja |
| 2010–2019 | XAUUSD | SHORT | 98.6 | 09-04-2010 00:00 @ 1150 | 1182 | 14-04-2010 00:00 @ 1151.2 | SIGNAAL | -0.036 | ja |
| 2010–2019 | GBPUSD | SHORT | 91.6 | 12-02-2014 00:00 @ 1.6448 | 1.6644 | 13-02-2014 09:45 @ 1.6645 | SL | -1.002 | ja |
| 2010–2019 | GBPUSD | LONG | 0.6 | 04-06-2012 00:00 @ 1.5376 | 1.5167 | 07-06-2012 00:00 @ 1.5488 | SIGNAAL | +0.534 | ja |
| 2010–2019 | GBPUSD | LONG | 9.9 | 15-02-2013 00:00 @ 1.5497 | 1.5275 | 20-02-2013 19:30 @ 1.5275 | SL | -1.001 | ja |
| 2025–26 | XAUUSD | LONG | 8.3 | 03-02-2026 01:00 @ 4672.2 | 4261 | 09-02-2026 01:00 @ 4983.4 | SIGNAAL | +0.757 | ja |
| 2010–2019 | XAUUSD | LONG | 10.0 | 07-09-2015 00:00 @ 1124.3 | 1092.5 | 14-09-2015 00:00 @ 1107.5 | TIJD | -0.528 | ja |
| 2025–26 | XAUUSD | SHORT | 93.9 | 07-05-2025 01:00 @ 3438 | 3594.2 | 09-05-2025 01:00 @ 3305.5 | SIGNAAL | +0.849 | ja |
| 2010–2019 | XAUUSD | SHORT | 99.8 | 25-06-2019 01:00 @ 1419.2 | 1452.3 | 28-06-2019 01:00 @ 1410.5 | SIGNAAL | +0.264 | ja |
| 2010–2019 | XAUUSD | SHORT | 97.5 | 06-04-2011 00:00 @ 1455.2 | 1488.6 | 12-04-2011 00:00 @ 1463.7 | SIGNAAL | -0.253 | ja |

## Beslisregel (vooraf vastgelegd, spec §5)

- 2010–2019: gem. R na kosten -0.061 (A vraagt ≥ +0,05; B vraagt ≥ 0) · zonder beste trade -0.064 · DD Test #1 + H-D = 139% van Test #1 alleen (B vraagt ≤ 80%)
- 2025–26: gem. R na kosten -0.103 (A vraagt ≥ +0,05; B vraagt ≥ 0) · zonder beste trade -0.119 · DD Test #1 + H-D = 273% van Test #1 alleen (B vraagt ≤ 80%)

- A: niet gehaald · B: niet gehaald

Robuustheid (alleen informatie): zelfs als swap volledig gratis zou zijn:
- 2010–2019: gem. R -0.034 · zonder beste trade -0.038 · DD-verhouding 122%
- 2025–26: gem. R -0.087 · zonder beste trade -0.103 · DD-verhouding 261%
- A niet gehaald · B niet gehaald → het besluit hangt niet af van de swap-benadering.

**Besluit: NO-GO — stoppen, niet bijsturen.**

## Wat dit betekent (toelichting Claude)

- **Er is geen voordeel, ook niet vóór kosten.** Commissie is ongeveer 0,003R per trade en swap 0,02–0,03R per trade, want de ruime SL op D1 maakt de kosten klein. Ook zonder swap blijft het negatief in beide periodes. Het is dus geen kostenprobleem: het signaal zelf voorspelt niets.
- **Niet beter dan toeval.** Willekeurig instappen met dezelfde SL en uitstap doet het even goed of beter: −0,005R per trade verschil vóór 2025, −0,067R in 2025–26. De hoge winrate (54%) komt door de uitstap, niet door het RSI-signaal: je sluit snel boven de SMA en laat de verliezers lopen tot de SL of de tijd.
- **Samen met Test #1 wordt het slechter.** In 2025–26 is de correlatie met Test #1 +0,29 en verdrievoudigt de drawdown.
- KATSU Live (Test #1 en Zone) is niet aangeraakt.

## Eindbalans over de drie families (H-A, H-C, H-D)

| test | familie | 2010–2019 (na kosten) | 2025–26 (na kosten) | beter dan toeval? | besluit |
|---|---|---|---|---|---|
| H-A v0.1 | trendvolgen, Donchian D1 | −0,163R/trade | −0,005R/trade | nee (vóór 2025 −0,02R) | NO-GO |
| H-C v0.1 | Test #1 + 60-daags trendfilter | −0,195R/trade | +0,143R/trade (slechter dan Test #1) | – | NO-GO |
| H-D v0.1 | mean-reversion, RSI(2) D1 | −0,061R/trade | −0,103R/trade | nee | NO-GO |

**Wat de drie samen zeggen:**
- De bekende eenvoudige regels uit de handboeken (trend, trendfilter, mean-reversion op D1) hebben op EURUSD, GBPUSD en goud bij IC Markets **geen voordeel** na realistische uitvoering. Dat klopt met wat de literatuur verwacht: zulke openbare regels zijn al lang weggehandeld.
- **Test #1 blijft de enige kandidaat**, met als enige positieve periode 2025–26. Dat is precies de periode waarop zijn filters gekozen zijn. De vooruit-test en de demo zijn dus de echte toets, en die is pas na veel meer trades betrouwbaar.
- **Advies:** geen nieuwe families meer testen op dezelfde historische data. Elke extra test vergroot de kans dat er toevallig één "werkt" (meervoudig testen). Laat Test #1 lopen, verzamel trades, en beslis met de stopregels die vooraf vastliggen.
