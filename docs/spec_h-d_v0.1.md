# H-D v0.1 — D1 mean-reversion op korte termijn met RSI(2) (spec, bevroren 27 dec 2026)

Voorstel van Ichizu (Grok), akkoord Gitchi 27 dec 2026. **Alleen onderzoek**: KATSU Live, Test #1 en Zone blijven
ongewijzigd. Eén parameterset (N = 1): geen andere RSI-periodes, drempels of SMA's.

## 1. Data en periodes (zoals H-A v0.1)
- EURUSD, GBPUSD, XAUUSD, MT5-exports van IC Markets (servertijd), M15. Goud heeft tot half januari 2016
  alleen dagcandles en daarna tot begin 2017 uurcandles; daar telt de fijnste candle die er is.
- **2010–2019** en **2025–26** (1 jan 2025 – 9 okt 2026), elk apart berekend. Er wordt geen data van buiten de
  periode gebruikt. De eerste 15 dagen van een periode zijn aanloop (ATR(14)).
- **2020–2024 wordt niet gebruikt** (reserve-eindtest). Een trade die op het einde van een periode nog open is,
  sluit op de laatste slotkoers (EINDE_PERIODE).

## 2. Regels
- D1 = servertijd-dag opgebouwd uit de M15-candles. Alleen afgesloten dagen.
- Na de close van dag t, als er op dat pair geen positie loopt (of die op de open van t+1 sluit):
  - RSI(2) van Wilder op de sloten t/m dag t. Gemiddelde stijging en daling: de eerste waarde is het
    gemiddelde van de eerste 2 veranderingen, daarna (vorige · 1 + nieuwe) / 2.
    RSI = 100 − 100 / (1 + stijging/daling); daling 0 → 100, beide 0 → 50.
  - **Long** als RSI(2) < 10, **short** als RSI(2) > 90.
  - **Instap:** marktorder op de open van dag t+1. Dat is de eerste candle van die dag, met de spread van dat
    moment (rollover-verbreding inbegrepen) plus slippage.
- **SL** = 2,0 × ATR(14, Wilder) van dag t, vanaf de werkelijke vulprijs. Geen TP.
- **Uitstap**, wat eerst komt:
  1. **SIGNAAL:** de close van een afgesloten dag (vanaf de instapdag) ligt boven SMA(5) van de sloten
     (long), of eronder (short). De SMA bevat die dag zelf. De trade sluit op de open van de volgende dag.
  2. **TIJD:** uiterlijk op de open van de 5e handelsdag na de instapdag. Is de instap op dag e, dan sluit de
     trade op de open van dag e+5. Valt dat samen met een signaal, dan telt SIGNAAL.
  3. **SL:** eerder binnen de dag op M15. Raakt de vulcandle ook de SL, dan telt de SL. Springt de koers over
     de SL, dan sluit de trade op de open van die candle.
- Na een uitstap op de open van t+1 mag op diezelfde open een nieuwe trade starten, als dag t een signaal geeft.
- Max 1 positie per pair. **EUR/GBP-regel** zoals H-A: staat het andere pair al open in dezelfde richting, dan
  telt de nieuwe trade 0,5R. Beide vullen op dezelfde dag: beide 0,5R. Dit geldt voor de portefeuille (totaal,
  drawdown); het gemiddelde per trade is zonder gewicht.

## 3. Uitvoering en kosten
Zoals H-A v0.1 (`katsu/execution.py`):
- een long koopt op de ASK en verkoopt op de BID, een short omgekeerd;
- spread met minimum en rollover-verbreding;
- commissie en slippage zoals in KATSU;
- swap per nacht met de huidige IC-tarieven (benadering). Een swap-opbrengst telt nooit mee.

Gerapporteerd: vóór swap en na alle kosten.

## 4. Rapport
1. Per periode en per pair, plus totaal: trades, winrate, gem. R vóór swap, gem. R na, totaal R na, max. DD (R),
   gem. houdduur (dagen), swap (R), uitstap SIGNAAL / TIJD / SL.
2. Correlatie van de maand-R met Test #1, en de max. drawdown per maand van Test #1 alleen tegenover Test #1 +
   H-D. Test #1-historiek: 2010–2019 en 2025–26.
3. Controles:
   - willekeurige instap: willekeurige dag en richting, zelfde SL, uitstap en kosten, 3× zoveel trades,
     vaste seed;
   - 10 willekeurige trades nagerekend met een aparte uitwerking.

## 5. Beslisregel (vooraf vast, zoals H-A)
- **GO naar schaduw-logging** als A of B geldt, na alle kosten:
  - **A:** gem. R ≥ +0,05 in 2010–2019 én in 2025–26, én zonder de beste trade ≥ 0 in beide periodes.
  - **B:** gem. R ≥ 0,00 in beide periodes, én de max. drawdown per maand van Test #1 + H-D is ≤ 80% van die van
    Test #1 alleen, in beide periodes.
- **NO-GO** in alle andere gevallen: stoppen, niet bijsturen op RSI-periode, drempels of SMA.
- Ook bij een GO verandert er niets aan KATSU Live zonder aparte spec en akkoord van Gitchi (werkregel 2).
