# H-A v0.1 — Daily Donchian trendvolgen (spec, bevroren 27 dec 2026)

Voorstel van Ichizu (Grok), akkoord Gitchi 27 dec 2026. **Alleen onderzoek**: KATSU Live, Test #1 en Zone blijven
ongewijzigd. Eén variant (N = 1): geen grid, geen optimalisatie, geen aanpassing per pair of uur, niets bijsturen
na het resultaat.

## 1. Data en periodes
- Markten: EURUSD, GBPUSD, XAUUSD. MT5-exports van IC Markets (servertijd), M15.
  - Goud heeft in de MT5-export tot half januari 2016 alleen dagcandles en daarna tot begin 2017 uurcandles.
    Daar wordt gerekend op de fijnste candles die er zijn, met de voorzichtige regel hieronder (SL eerst bij
    twijfel).
- **Vóór 2025 = 2010–2019** (doorlopend). **2025–26 = 1 jan 2025 – 9 okt 2026** (einde data).
- **2020–2024 wordt niet gebruikt.** De even maanden zijn de reserve-eindtest en mogen niet bekeken worden. Een
  D1-strategie met trades van weken kan op losse oneven maanden niet eerlijk gemeten worden zonder de even maanden
  te gebruiken (voor kanalen, ATR of het verdere verloop van een trade). Daarom wordt die hele periode overgeslagen.
- Elke periode wordt apart berekend. Er wordt geen data van buiten de periode gebruikt, ook niet als aanloop: de
  eerste trade kan pas vallen als er 20 dagcandles binnen de periode zijn. Een trade die op het einde van een
  periode nog open is, sluit op de laatste slotkoers (EINDE_PERIODE).

## 2. Regels (mechanisch, geen vooruitkijken)
- D1 = servertijd-dag (00:00–24:00 server), opgebouwd uit de M15-candles. Alleen afgesloten dagen.
- Na de close van dag t (alleen als er op dag t+1 geen positie op dat pair loopt, of als die bij de open van
  t+1 sluit):
  - **long:** buy-stop op de hoogste high van de laatste 20 afgesloten dagen (t−19…t) + 1 tick;
  - **short:** sell-stop op de laagste low van de laatste 20 afgesloten dagen − 1 tick.
  - De orders gelden alleen op dag t+1 en vervallen daarna.
  - Worden beide op dezelfde dag geraakt, dan telt de eerste aanraking (M15). Vallen beide in dezelfde candle,
    dan wordt er geen trade genomen.
- **SL** = 2,0 × ATR(20, Wilder) van dag t, vanaf de werkelijke vulprijs. Geen TP.
- **Kanaal-exit:**
  - een long sluit op de open van de volgende dag als de close van een afgesloten dag onder de laagste low van
    de 10 voorgaande dagen ligt (de dag zelf niet meegerekend);
  - een short sluit als de close boven de hoogste high van de 10 voorgaande dagen ligt.
  - De SL kan elk moment eerder geraakt worden (op M15).
- Maximaal 1 positie per pair.
- **EUR/GBP-correlatieregel:** staat EURUSD al open in dezelfde richting als een nieuwe GBPUSD-trade (of
  omgekeerd), dan telt de nieuwe trade voor 0,5R. Vullen ze op dezelfde dag, dan tellen beide voor 0,5R. Dit
  gewicht geldt voor de portefeuille (totaal R, drawdown). "Gem. R per trade" is per trade, zonder gewicht.

## 3. Uitvoering en kosten (zelfde instrumenten als KATSU, `katsu/execution.py`)
- **Instap (stop-order):** een long vult op de ASK (bid + spread van de candle, met minimum en verbreding rond de
  rollover), op het stopniveau of op de open als de koers erover springt, plus slippage. Een short vult op de BID.
- **Uitstap:** een long sluit op de BID, een short op de ASK, met slippage. Springt de koers over de SL (nacht,
  weekend), dan sluit de trade op de open van die candle.
- **In de vulcandle:** raakt die candle ook de SL, dan telt de SL (voorzichtig).
- **Volgorde binnen een dag** op M15 (keuze Gitchi). Voor goud vóór 2016 op dagcandles: raakt de vuldag de
  SL, dan telt de SL.
- **Kosten:** commissie en slippage zoals in KATSU. Swap per nacht met de **huidige IC-tarieven** voor alle jaren
  (keuze Gitchi, een benadering):
  - EURUSD long 0,8 pip per nacht, short 0 (een swap-opbrengst telt nooit mee);
  - GBPUSD en XAUUSD zoals in `katsu/execution.py`.
  - Het aantal nachten = het aantal kalenderdagen tussen vuldag en sluitdag. Het weekend telt dus voor 3.
- Gerapporteerd: **vóór swap** (spread + commissie + slippage) en **na alle kosten** (ook swap).

## 4. Rapport
1. Per periode (2010–2019, 2025–26) en per pair + totaal: trades, winrate, gem. R, totaal R, max. drawdown in R,
   gem. houdduur in dagen, swap in R (totaal).
2. Correlatie per maand (R) met Test #1, in 2010–2019 en in 2025–26. Voor Test #1 komt de historiek uit
   `scripts/analyse_historiek.py`; van de periode vóór 2025 zijn alleen de maanden 2010–2019 gebruikt. Plus de
   drawdown van Test #1 alleen en van Test #1 + H-A samen.
3. Controles:
   - **willekeurige instap:** dezelfde SL, exit en kosten, maar een willekeurige dag en richting (3× zoveel trades
     als H-A, vaste seed);
   - **10 willekeurige trades** stap voor stap nagerekend met een tweede, eenvoudige uitwerking.

## 5. Beslisregel (vooraf vast, geen discussie achteraf)
- **GO naar schaduw-logging** als ofwel A ofwel B geldt:
  - **A:** gem. R per trade na alle kosten (ook swap) ≥ +0,05 in 2010–2019 én in 2025–26, én zonder de beste
    trade blijft het gemiddelde ≥ 0 in beide periodes.
  - **B:** gem. R per trade na alle kosten ≥ 0 in beide periodes, én de max. drawdown per maand van Test #1 + H-A
    is ≤ 80% van die van Test #1 alleen, in beide periodes.
- **Schaduw-logging** betekent: KATSU logt de signalen zonder orders, als aparte spec. Een echte tweede strategie
  komt er pas na akkoord van Gitchi (werkregel 2: één strategie tegelijk).
- **NO-GO** in alle andere gevallen, zeker als het resultaat vóór 2025 negatief is na kosten, of als alles
  afhangt van één uitschieter. Bij een NO-GO stoppen, niet bijsturen.
- De beslissing valt op de cijfers **na alle kosten**. "Vóór swap" is alleen informatie.
