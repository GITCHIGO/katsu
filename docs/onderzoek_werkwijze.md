# Werkwijze strategieonderzoek (besluit Gitchi, 29 dec 2026)

Geldt voor alle nieuwe specs van het Grok-team (Bot 3/Bot 4 via Ichizu) en voor de specs van ronde 2. Code:
`katsu/zoek.py` (gedeelde toets, getest in `tests/test_zoek.py`). KATSU Live (Test #1 en Zone) blijft ongewijzigd.

## 1. Data en periodes
- **2010–2019** (goud vanaf mei 2017), **2025**, **2026** (1 jan – 9 okt 2026) en de **vooruit-periode** vanaf
  10 okt 2026 tot de laatste candle.
  - De vooruit-candles komen uit de live-candles van het VPS: `katsu-data/bars`, opnieuw samengesteld uit de
    git-geschiedenis.
  - Gecontroleerd op 29 dec 2026: waar ze overlappen met de historische export (5–9 okt) zijn de prijzen en de
    spread exact gelijk.
- **2020–2024 blijft altijd dicht.** Koersen van vóór een periode dienen alleen als aanloop voor indicatoren.
- Nooit zoeken en meten op dezelfde periode.

## 2. Zoektochten
Gulzig zoeken naar de filtercombinatie met het hoogste gem. R na kosten, op minstens ~300, ~100 en ~50 trades,
in drie richtingen:
- **C (hoofdtoets):** zoeken op 2025 → meten op 2026. Dezelfde combinatie apart tonen op de vooruit-periode
  (daar is niet op gezocht).
- **A (extra):** zoeken op 2025–26 → meten op 2010–2019.
- **B (extra):** zoeken op 2010–2019 → meten op 2025–26.

Per zoektocht wordt het aantal geprobeerde combinaties (N) vermeld.

## 3. Lat
- **C houdt stand** als in 2026 alles geldt:
  - ≥ +0,05R per trade na kosten;
  - t ≥ 2, geclusterd per week;
  - beter dan de placebo;
  - ≥ 50 trades;
  - en de vooruit-periode is niet negatief. Het aantal trades daar wordt altijd vermeld; onder 30 trades is het
    alleen een aanwijzing.
- **A/B houden stand** als in de periode waar niet op gezocht is alles geldt:
  - ≥ +0,05R per trade na kosten;
  - t ≥ 2;
  - beter dan de placebo;
  - ≥ 100 trades.

  Het niveau van ~50 trades is bij A/B alleen verkenning.

## 4. Oordeel per strategie
| C | A of B | oordeel |
|---|---|---|
| slaagt | slaagt | **STERKE KANDIDAAT** |
| slaagt | – | **REGIME-KANDIDAAT** (mogelijk tijdelijke edge; Gitchi is bereid elk half jaar tot jaar van edge te wisselen) |
| – | slaagt | interessant, maar niet wat Gitchi zoekt |
| – | – | stoppen |

Een kandidaat gaat **nooit direct live**. Eerst komt een vaste spec, dan een vooruit-test op de demo met kleine
positie en vooraf vastgelegde stopregels:
- na 20 trades gem. < −0,3R: stop;
- na 40 trades gem. < 0: stop.

## 5. Rapport per strategie
- resultaten zonder filters;
- een tabel met de 9 zoektochten (C/A/B × ~300/~100/~50): zoekperiode → controleperiode, trades, gem. R, t,
  placebo, N, oordeel;
- de vooruit-periode bij C;
- wat opvalt;
- een conclusie met het oordeel uit §4.

Bij elke controle- en vooruit-cel staat ook het **gem. zonder de beste trade**.

## 6. Les uit de eerste run (Asian-fade, 29 dec 2026)
Eén EURUSD-trade met een SL van 1,3 pips leverde +66,8R op. Daardoor stond de vooruit-periode op +1,02R per
trade, terwijl het zonder de 3 beste trades −0,74R was.

Advies aan Bot 4: neem in elke spec een **minimum-SL** op, bv. ≥ 0,5 × ATR van de setup-timeframe of een vast
aantal pips, zodat R niet ontploft bij een piepkleine stop.
