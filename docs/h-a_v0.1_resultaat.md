# H-A v0.1 — Daily Donchian trendvolgen · resultaat

Eenmalige run volgens `docs/spec_h-a_v0.1.md` (één variant, niets afgesteld). Data tot 09-10-2026. 2020–2024 is meteen weggegooid en niet gebruikt (reserve-eindtest). Alle R na spread, commissie en slippage; 'na' = ook na swap (huidige IC-tarieven, benadering).

## 2010–2019

| pair | trades | winrate | gem. R vóór swap | gem. R na | totaal R na | max DD (R) | gem. houdduur (d) | swap (R) |
|---|---|---|---|---|---|---|---|---|
| EURUSD | 94 | 31% | +0.016 | -0.040 | -3.8 | 19.3 | 29.1 | 5.3 |
| GBPUSD | 105 | 24% | -0.099 | -0.197 | -20.7 | 23.4 | 26.3 | 10.2 |
| XAUUSD | 100 | 27% | +0.108 | -0.242 | -24.2 | 35.8 | 28.0 | 35.1 |
| totaal | 299 | 27% | +0.006 | -0.163 | -46.5 | 59.8 | 27.8 | 46.1 |

Totaal-rij: totaal R, drawdown en swap mét de EUR/GBP-regel (0,5R); gem. R per trade zonder gewicht.

- Beste trade: +11.01R. Gemiddelde zonder de beste trade: -0.200R. De 5 beste trades samen: +38.9R van -48.7R totaal (zonder gewicht).
- Uitstap: KANAAL 192, SL 105, EINDE_PERIODE 2.
- Long 150 · short 149; gem. R na: long -0.202, short -0.123.

**Willekeurige instap** (zelfde SL, exit en kosten; 897 trades, vaste seed): gem. -0.144R na kosten, winrate 24%. H-A minus willekeurig: -0.019R per trade.

**Samen met Test #1** (per maand, 120 maanden; Test #1 802 trades, -139.7R):
- correlatie van de maand-R: +0.14
- max drawdown per maand: Test #1 alleen 142.3R · Test #1 + H-A 193.0R (136% van Test #1 alleen)
- totaal: Test #1 -139.7R · H-A -46.5R · samen -186.3R

## 2025–26

| pair | trades | winrate | gem. R vóór swap | gem. R na | totaal R na | max DD (R) | gem. houdduur (d) | swap (R) |
|---|---|---|---|---|---|---|---|---|
| EURUSD | 16 | 38% | +0.096 | -0.005 | -0.1 | 5.9 | 32.3 | 1.6 |
| GBPUSD | 19 | 26% | -0.265 | -0.379 | -7.2 | 9.7 | 25.3 | 2.2 |
| XAUUSD | 12 | 42% | +0.709 | +0.585 | +7.0 | 4.2 | 41.7 | 1.5 |
| totaal | 47 | 34% | +0.106 | -0.005 | -0.4 | 12.3 | 31.9 | 4.4 |

Totaal-rij: totaal R, drawdown en swap mét de EUR/GBP-regel (0,5R); gem. R per trade zonder gewicht.

- Beste trade: +6.69R. Gemiddelde zonder de beste trade: -0.151R. De 5 beste trades samen: +17.0R van -0.2R totaal (zonder gewicht).
- Uitstap: KANAAL 33, SL 11, EINDE_PERIODE 3.
- Long 28 · short 19; gem. R na: long +0.084, short -0.136.

**Willekeurige instap** (zelfde SL, exit en kosten; 141 trades, vaste seed): gem. -0.124R na kosten, winrate 30%. H-A minus willekeurig: +0.119R per trade.

**Samen met Test #1** (per maand, 22 maanden; Test #1 154 trades, +35.5R):
- correlatie van de maand-R: -0.09
- max drawdown per maand: Test #1 alleen 5.2R · Test #1 + H-A 5.9R (112% van Test #1 alleen)
- totaal: Test #1 +35.5R · H-A -0.4R · samen +35.1R

## Handcontrole: 10 willekeurige trades opnieuw uitgerekend

Een tweede, aparte uitwerking (gewone lus over de candles, eigen ATR en kanaal) rekende 10/10 trades exact hetzelfde uit (vulprijs, SL, uitstaptijd en R).

| periode | pair | richting | vulling | SL | uitstap | reden | R bruto | zelfde |
|---|---|---|---|---|---|---|---|---|
| 2010–2019 | GBPUSD | SHORT | 17-05-2010 01:45 @ 1.4475 | 1.4865 | 02-06-2010 00:00 @ 1.4647 | KANAAL | -0.441 | ja |
| 2010–2019 | GBPUSD | LONG | 18-04-2017 13:30 @ 1.2615 | 1.2426 | 29-05-2017 00:00 @ 1.28 | KANAAL | +0.980 | ja |
| 2010–2019 | EURUSD | SHORT | 24-03-2010 06:00 @ 1.3435 | 1.3693 | 18-06-2010 00:00 @ 1.2383 | KANAAL | +4.071 | ja |
| 2025–26 | GBPUSD | LONG | 15-04-2025 07:15 @ 1.3208 | 1.2973 | 13-05-2025 00:00 @ 1.3174 | KANAAL | -0.142 | ja |
| 2010–2019 | GBPUSD | LONG | 07-08-2013 12:30 @ 1.5435 | 1.5185 | 10-10-2013 00:00 @ 1.5953 | KANAAL | +2.060 | ja |
| 2010–2019 | XAUUSD | LONG | 22-06-2011 00:00 @ 1553.6 | 1522.8 | 23-06-2011 00:00 @ 1522.5 | SL | -1.008 | ja |
| 2010–2019 | EURUSD | LONG | 09-12-2015 16:00 @ 1.0981 | 1.0769 | 05-01-2016 12:00 @ 1.0769 | SL | -1.001 | ja |
| 2010–2019 | EURUSD | LONG | 06-06-2013 17:45 @ 1.3177 | 1.2969 | 24-06-2013 00:00 @ 1.3104 | KANAAL | -0.353 | ja |
| 2010–2019 | GBPUSD | SHORT | 22-02-2016 13:00 @ 1.4149 | 1.4441 | 14-03-2016 00:00 @ 1.4376 | KANAAL | -0.775 | ja |
| 2010–2019 | GBPUSD | LONG | 02-09-2016 15:30 @ 1.3318 | 1.3027 | 16-09-2016 20:45 @ 1.3027 | SL | -1.001 | ja |

## Beslisregel (vooraf vastgelegd, spec §5)

- 2010–2019: gem. R na kosten -0.163 (A vraagt ≥ +0,05; B vraagt ≥ 0) · zonder beste trade -0.200 · DD Test #1 + H-A = 136% van Test #1 alleen (B vraagt ≤ 80%)
- 2025–26: gem. R na kosten -0.005 (A vraagt ≥ +0,05; B vraagt ≥ 0) · zonder beste trade -0.151 · DD Test #1 + H-A = 112% van Test #1 alleen (B vraagt ≤ 80%)

- A: niet gehaald · B: niet gehaald

Robuustheid (alleen informatie): zelfs als swap volledig gratis zou zijn:
- 2010–2019: gem. R +0.006 · zonder beste trade -0.035 · DD-verhouding 106%
- 2025–26: gem. R +0.106 · zonder beste trade -0.043 · DD-verhouding 105%
- A niet gehaald · B niet gehaald → het besluit hangt niet af van de swap-benadering.

**Besluit: NO-GO — stoppen, niet bijsturen.**

## Wat dit betekent (toelichting Claude)

- **Vóór 2025 verliest H-A, ook zonder swap.** Na alle kosten is dat −0,16R per trade. Het verschil met een willekeurige instap is −0,02R, dus de Donchian-uitbraak voegt niets toe.
- **2025–26 zit rond nul.** De winst komt bijna helemaal uit goud, en vooral uit een paar trades: de 5 beste trades samen zijn +17R, het totaal is −0,2R.
- **Geen diversificatie.** Samen met Test #1 wordt de drawdown per maand groter, niet kleiner: 136% en 112%.
- **Goud alleen** ziet er beter uit vóór swap (+0,11R en +0,71R per trade). Dat is een vaststelling achteraf. Volgens de spec gelden dezelfde regels voor elke markt, zonder keuze per markt. Goud alleen testen zou een nieuwe hypothese zijn, gekozen ná het zien van dit resultaat. Daarvoor zou nieuwe, nog niet bekeken data nodig zijn. Die is er niet: 2020–2024 is gereserveerd voor de eindtest van Test #1.
- **Het besluit is NO-GO, volgens de regel die vooraf vastlag.** H-A wordt niet bijgestuurd (geen andere N, ATR-factor of exit), want dat is precies de curve-fitting die we na GAMAN niet meer doen.
- KATSU Live (Test #1 en Zone) is niet aangeraakt.
