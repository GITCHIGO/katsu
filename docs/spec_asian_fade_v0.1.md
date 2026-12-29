# Fade van de Asian range v0.1 (spec, bevroren 29 dec 2026)

Voorstel van Bot 4 (Grok-team van Ichizu). Bron: FxBacktest, *Asian Range Breakout: Follow or Fade?*.
Alleen onderzoek; KATSU Live blijft ongewijzigd.

## Pairs
EURUSD is de hoofdtest. GBPUSD en XAUUSD krijgen exact dezelfde regels, alleen als vergelijking. Op die twee wordt
niet gezocht.

## Tijd
Europe/London met zomertijd. Servertijd = New York + 7 u, het hele jaar. Per candle omgerekend via de tijdzones:
Londen = server − 2 u, en − 3 u in de weken waarin de zomertijd van Londen en New York niet samenvalt.

## Regels (SHORT bij een uitbraak boven de range, LONG gespiegeld)
- **Asian range (AR):** de hoogste high en laagste low van de candles die openen van 00:00 t/m 06:45 Londen.
  Minstens 8 candles.
- **Uitbraak:** de eerste candle vanaf 07:00 met high > AR-high of low < AR-low. Een wick telt.
  Breekt dezelfde candle beide kanten, dan geen trade.
  Variant: de eerste close voorbij de range.
- **Signaal:** de eerste candle vanaf de uitbraakcandle (die mag het zelf zijn) die terug binnen de range sluit.
  De signaalcandle opent uiterlijk om 14:45, zodat de instap uiterlijk om 15:00 valt.
- **Annulering:** raakt de andere kant van de range vóór of in de signaalcandle, dan geen trade. Max 1 trade per
  dag per pair.
- **Instap:** marktorder op de open van de candle na het signaal.
- **SL:** het extreem vanaf de uitbraak t/m de signaalcandle, plus spread en 0,1 × ATR(14) M15 (KATSU-motor).
- **TP:** geen.
- **Uitstap:** op de vaste tijd van 16:00 Londen. De motor sluit op de close van de candle van 15:45, wat praktisch
  gelijk is aan de open van 16:00. De SL kan eerder raken.

## Kosten
KATSU-motor: spread met minimum, commissie en slippage. Geen swap, want het is intraday.
Gevoeligheid: 1,5× spread.

## Kenmerken
- **Vast:**
  - richting;
  - trend M15, H1, H4 en D1;
  - weekdag;
  - volatiliteit;
  - NFP-dag;
  - kosten in R.
- **Eigen:**
  - breedte van de AR tegenover de ATR(14) D1;
  - breedte van de AR tegenover het gemiddelde van de 20 vorige;
  - diepte van de uitbraak (× ATR D1);
  - candles tussen uitbraak en signaal;
  - uur van het signaal;
  - ruimte tot de andere kant van de range (in R);
  - SL in pips;
  - raakte de AR de high of low van gisteren;
  - range van gisteren (× ATR D1).

## Controles en beslisregel (uit de spec van Bot 4)
- **Placebo:** zelfde richting, SL-afstand en looptijd, als marktorder op hetzelfde kwartier van een andere dag.
- **Zoektochten op EURUSD:**
  - A: zoeken op 2025–26 → meten op 2010–2019;
  - B: zoeken op 2010–2019 → meten op 2025–26;
  - telkens op minstens 300, 100 en 50 trades.
- **Weerlegd** als één van deze geldt:
  - EURUSD netto ≤ 0;
  - netto ≤ 0 bij 1,5× spread;
  - 2025–26 apart ≤ 0;
  - < 100 trades in 2025–26;
  - EURUSD niet minstens 0,05R beter dan GBPUSD én XAUUSD;
  - t < 2;
  - geen zoektocht die standhoudt in de periode waar niet op gezocht is.
