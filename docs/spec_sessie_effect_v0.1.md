# Intraday-sessie-effect EURUSD v0.1 (spec, bevroren 29 dec 2026)

Voorstel van Bot 4. Bronnen:
- Breedon & Ranaldo (QMUL WP 694, 2012);
- QuantRocket;
- de replicatie van FX手法検証ラボ op note.com. Die gebruikt New York-tijd; gecontroleerd op 29 dec 2026.

Toets volgens `docs/onderzoek_werkwijze.md`. Alleen onderzoek.

## Regels (ma–vr, NY-datum; twee benen per dag, elk een aparte trade)
- **Variant A:** SHORT 03:00–11:00 NY, LONG 11:00–16:00 NY.
- **Variant B:** SHORT 02:00–08:00 NY, LONG 08:00–16:00 NY.
- **Tijd:** servertijd = NY + 7 u.
- **Instap en uitstap:** de open van de M15-candle op het begin- en eindtijdstip. Is de markt dicht, dan de eerste
  candle binnen 30 minuten; anders geen trade.
- **R** = 0,5 × ATR(14) D1 van de vorige serverdag.
- **SL:** basis geen. Variant: instap ∓ 0,5 × ATR(14) D1 (= 1R).
- **Kosten:** KATSU-motor (spread, commissie, slippage). Geen swap: het venster kruist geen middernacht.
  Gevoeligheid: 1,5× spread.

## Placebo en kenmerken
- **Placebo:** zelfde been, richting en duur, op een willekeurig ander heel startuur op dezelfde NY-datum. Daarnaast
  een rangschikking van elk startuur.
- **Kenmerken:**
  - been;
  - weekdag;
  - NFP-dag;
  - trend H4 en D1;
  - range 17:00–02:00 NY tegenover de ATR;
  - beweging van 17:00 NY tot de start (× ATR);
  - rendement van gisteren;
  - resultaat van het short-been van vandaag (voor het long-been);
  - ATR tegenover het gemiddelde van 100 dagen;
  - laatste handelsdag van de maand.

## Weerlegd als
- toets C niet slaagt;
- 2026 netto ≤ 0;
- netto ≤ 0 bij 1,5× spread;
- long-been netto ≤ 0;
- niet beter dan de placebo.
