# ATR-volatiliteitsuitbraak XAUUSD M15 v0.1 (spec, bevroren 2 jan 2027)

Voorstel van Bot 4. Bron: FX Tool Studio, studie #30 (bijgewerkt 10 dec 2026, data t/m 2025). Toets: lus C
(`docs/onderzoek_werkwijze.md`). XAUUSD is de hoofdtest; EURUSD en GBPUSD krijgen dezelfde regels, alleen voor de
tabel per pair. Alleen onderzoek.

## Regels (LONG, SHORT gespiegeld)
- **ATR(14) M15:** gewoon gemiddelde van de true range, gesloten candles.
- **H1-filter:** de laatst gesloten H1-candle (op het moment dat de signaalcandle sluit) sluit boven de EMA(50) H1
  (long), of eronder (short). H1 is opgebouwd uit M15.
- **Signaal:** bullish candle (close > open) én close ≥ vorige close + 1,2 × ATR(14) M15.
- **Instap:** marktorder op de open van de volgende candle. Max 1 positie tegelijk; alle uren.
- **SL:** low van de signaalcandle − 1 tick − (spread + 0,1 × ATR M15), via de KATSU-motor. De trade valt weg als de
  SL kleiner is dan 0,1 × ATR(14) D1.
- **TP:** 1,5 × de afstand van de instap tot de SL. Geen tijd-exit.
- **R:** de afstand van de werkelijke instap tot de SL.
- **Swap:** brokerregel, woensdag ×3 en weekend 0. Dit vervangt de motorregel (vr→ma = 3).
- **Varianten, vooraf vastgelegd:**
  1. het origineel van de bron: SL 1 tick voorbij de candle zonder buffer, geen minimum-SL (alleen overslaan bij
     < 5 ticks), TP 1,5R vanaf de close van de signaalcandle;
  2. zonder H1-filter.

  Extra: 1,5× spread, en zonder minimum-SL (informatie).

## Kenmerken
- richting;
- grootte van de uitbraak (× ATR M15);
- body tegenover de range;
- SL (× ATR D1);
- afstand van de H1-close tot de EMA(50) (× ATR H1);
- ATR M15 tegenover het gemiddelde van 100 candles;
- sessie (Tokyo 09–17, Londen 08–17, NY 08–17, lokale tijd);
- spread bij de instap (in R);
- tijd sinds het vorige signaal.

## Placebo
Zelfde richting, SL (in ATR M15) en TP van 1,5R, als marktorder op een willekeurige andere candle in dezelfde
periode.

## Weerlegging (2026)
- netto ≤ 0;
- winrate < ~42%;
- niet beter dan de placebo;
- de winst verdwijnt met de minimum-SL of zonder de 3 beste trades;
- netto ≤ 0 bij 1,5× spread.
