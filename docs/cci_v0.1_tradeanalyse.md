# CCI-momentum 20 / ±100 XAUUSD H1 · trade-analyse (31 dec 2026)

Op vraag van Mago: hoe zijn de trades van de CCI-regel verlopen, wat loopt goed en wat slecht. Het oordeel uit lus C
blijft staan ("stoppen": geen van beide niveaus hield stand, en zonder filters t = 1,84 < 2). Voor deze analyse is t
bewust opzij gezet.

- **Regel:** zoals de bron hem gaf, zonder filters (`docs/spec_cci_v0.1.md`). Na alle kosten: spread, commissie,
  slippage en swap met driedubbele woensdag.
- **Data:** IC Markets M15 → H1. 2025, 2026 t/m 9 okt, en de vooruit-periode vanaf 10 okt (live-candles van het VPS,
  t/m 31 dec 08:00 server).
- **Trades:** `katsu-data/h1goud/cci_XAUUSD.csv`. Code: `scripts/h1goud_run.py`.

## 1. Twee waarschuwingen vooraf
1. **De bot koos deze strategie mede op 2026.** Daardoor is 2026 geen eerlijke test meer: het resultaat van 2026 is
   deels de reden van de keuze. Echt nieuw is alleen de periode **vanaf 31 okt 2026** (na de publicatie van de bron).
2. **Een hoge RR maakt het resultaat onzekerder, niet zekerder.** Bij een lage winrate verandert één grote winnaar
   meer of minder het totaal sterk. t meet precies die onzekerheid; zonder t kijk je er alleen niet naar.

## 2. Het profiel: weinig grote winnaars, veel kleine verliezers

| | 2025 | 2026 (t/m 9 okt) | vooruit (10 okt –) | waarvan vanaf 31 okt |
|---|---|---|---|---|
| trades | 296 | 221 | 65 | 48 |
| totaal R | +12,9 | +44,1 | +3,6 | +3,8 |
| gem. R per trade | +0,044 | +0,200 | +0,056 | +0,080 |
| winrate | 32% | 38% | 34% | 35% |
| gem. winst / gem. verlies | +1,74 / −0,75 | +1,70 / −0,71 | +1,56 / −0,71 | +1,55 / −0,72 |
| grootste winst / verlies | +8,8 / −3,5 | +10,7 / −2,7 | +8,1 / −2,2 | +8,1 / −2,2 |
| 5 beste trades samen | +30,9 | +36,4 | +22,1 | +19,9 |
| langste verliesreeks | 9 | 9 | 6 | 6 |
| max drawdown | 22,9R | 8,7R | 11,6R | 11,6R |
| gem. duur | 23 u | 25 u | 21 u | 21 u |
| placebo (willekeurige instap) | +0,004 | −0,152 | +0,111 | −0,022 |

Er zijn geen TP's: een trade loopt tot de CCI terug door 0 gaat. De gemiddelde winst is ongeveer 2,3 keer het
gemiddelde verlies.

### Verdeling van de uitkomsten (2026 + vooruit, 286 trades)

| R per trade | trades | samen |
|---|---|---|
| ≤ −1,5 | 10 | −19,4R |
| −1,5 tot −1 | 28 | −33,6R |
| −1 tot −0,5 | 76 | −54,1R |
| −0,5 tot 0 | 67 | −20,9R |
| 0 tot +1 | 47 | +20,5R |
| +1 tot +3 | 40 | +66,9R |
| **> +3** | **18** | **+88,3R** |

**De hele winst komt uit 18 trades van meer dan 3R.** Zonder die trades is het resultaat negatief.

## 3. Wat goed en wat slecht loopt (2026 + vooruit)

### Duur van de trade: de duidelijkste scheiding

| duur | trades | samen | gem. |
|---|---|---|---|
| ≤ 12 uur | 118 | −90,8R | −0,77R |
| 12–24 uur | 86 | +9,7R | +0,11R |
| 24–48 uur | 36 | +74,4R | +2,07R |
| > 48 uur | 46 | +54,4R | +1,18R |

- **Goed:** trades die doorlopen. De echte trendbewegingen leveren alle winst.
- **Slecht:** snelle omkeringen. De CCI breekt door ±100 en valt binnen een halve dag terug door 0. Dat zijn de
  valse uitbraken, en ze kosten samen −91R.

### Richting
- **Short:** 145 trades, +0,23R per trade.
- **Long:** 141 trades, +0,10R per trade.

Dat short beter deed, ondanks de stijgende goudprijs, wijst erop dat het systeem bewegingen in beide richtingen
vangt, en niet alleen meeliftte op de rally. In 2025 was het omgekeerd: long +0,35R, short −0,27R.

### Per maand (totaal R)

| | jan | feb | mrt | apr | mei | jun | jul | aug | sep | okt | nov | dec |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | +6,5 | +3,2 | +1,0 | +5,6 | +0,6 | −6,9 | +1,9 | −11,6 | +7,6 | +11,8 | −0,5 | −6,2 |
| 2026 | +8,7 | +7,9 | +10,0 | −3,5 | +2,6 | +8,8 | −0,2 | +10,6 | +1,7 | −2,7 | +15,0 | −11,2* |

\* december 2026 t/m 31 dec 08:00.

2026 had 6 van de 9 maanden positief (t/m sep), en de winst kwam niet alleen uit januari (feb–9 okt: +35,4R).
De vooruit-periode schommelt hard: november +15,0R, december −11,2R.

### Kenmerken, alleen ter beschrijving

| kenmerk | beter | slechter |
|---|---|---|
| vorige trade | na een verlies: 180 trades, +0,28R | na een winst: 106 trades, −0,03R |
| helling CCI op de signaalcandle | > 100: 108 trades, +0,32R | 50–100: 104 trades, +0,01R |
| uiterste CCI van de vorige swing | < 100: 137 trades, +0,32R | 100–200: 75 trades, −0,05R |
| candles sinds het vorige signaal | < 30: 230 trades, +0,22R | > 30: 56 trades, −0,05R |
| volatiliteit (ATR D1 tegenover 100 dagen) | < 0,8: 87 trades, +0,26R | > 1,2: 69 trades, +0,03R |
| 200 EMA H1 | eronder: 163 trades, +0,22R | erboven: 123 trades, +0,09R |
| uur signaal (NY) | 02–07: 62 trades, +0,27R | 08–17: 139 trades, +0,11R |

**Gebruik dit niet als filter.** Deze verschillen komen uit dezelfde periode waarop de strategie gekozen werd. Een
filter erop is kiezen op 2026, en dat geeft bijna zeker een mooier verleden dan toekomst. Hooguit kun je er
hypotheses uit halen om later op nieuwe data te testen, elk als aparte spec.

### Kosten
- **Swap:** gemiddeld 0,016R per trade.
- **1,5× spread:** het resultaat van 2026 verandert van +0,200 naar +0,198R.

Kosten spelen bij deze strategie dus nauwelijks een rol: de stop (2 × ATR H1) is ruim tegenover de spread.

### Pairs
Met dezelfde regels is het in 2026 op EURUSD −0,01R en op GBPUSD +0,02R. Het effect zit alleen op goud.

## 4. Conclusie (Claude)

**Wat gezond oogt:**
- verliezen blijven klein (meestal −0,5 tot −1R);
- winnaars lopen lang door;
- beide richtingen werken in 2026;
- de kosten zijn verwaarloosbaar;
- het resultaat is niet afhankelijk van één maand.

**Wat nog niet overtuigt:**
- de strategie is mede op 2026 gekozen;
- 2025 was vlak: +0,04R over 296 trades;
- het echt nieuwe stuk (vanaf 31 okt) is maar 48 trades en +3,8R. Bij een systeem dat leeft van een paar grote
  winnaars betekent dat bijna niets: één grote winnaar meer of minder geeft +12R of −4R.

**Als Mago verder wil met CCI, raad ik aan:**
1. de regel ongewijzigd laten meelopen, zonder filters en zonder bijsturen;
2. de beslisregel vooraf vastleggen, bv. na ±60 extra trades, of daarna op de demo met de stopregels;
3. weten dat de stopregels hier krap zijn: een verliesreeks van 9 trades kwam in beide jaren voor, en
   "na 20 trades gem. < −0,3R" kan bij dit profiel ook in een goed jaar geraakt worden.

KATSU Live (Test #1 en Zone) is niet aangeraakt.
