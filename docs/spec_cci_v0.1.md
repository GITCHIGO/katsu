# CCI-momentum 20 / ±100 XAUUSD H1 v0.1 (spec, bevroren 31 dec 2026)

Voorstel van Bot 4. Bron: J. S. Tuteja, XAUUSD Global (30 okt 2026, *CCI indicator gold*). Toets: lus C. XAUUSD is
de hoofdtest; EURUSD en GBPUSD krijgen dezelfde regels, alleen voor de tabel per pair. Alleen onderzoek.

## Regels (LONG, SHORT gespiegeld)
- **CCI(20) op H1** = (TP − SMA20(TP)) / (0,015 × gemiddelde absolute afwijking), met TP = (H+L+C)/3. Alleen
  gesloten candles.
- **Signaal:** CCI gaat van ≤ +100 naar > +100 (long), of van ≥ −100 naar < −100 (short).
  - Instap op de open van de volgende H1-candle.
  - Geen nieuw signaal zolang er een positie loopt.
- **Uitstap:** CCI kruist terug door 0. De trade sluit op de open van de volgende candle. Gaat dezelfde candle ook
  door de tegengestelde ±100, dan wordt er op die open omgedraaid.
- **R** = 2 × ATR(14) H1 bij de instap. Is dat minder dan 0,1 × ATR(14) D1, dan wordt de trade overgeslagen.
  Geen TP.
- **Kosten:** zoals de SAR-spec (KATSU-prijsregels; swap met driedubbele woensdag).
- **Varianten, vooraf vastgelegd:**
  - SL op instap ∓ 2 × ATR H1, zonder herinstap tot een nieuw signaal;
  - 1,5× spread.

## Kenmerken
- richting;
- helling van de CCI op de signaalcandle;
- uiterste CCI van de vorige swing;
- afstand tot de SMA(20) (× ATR H1);
- candles sinds het vorige signaal;
- resultaat van de vorige trade;
- boven of onder de 200 EMA H1;
- ATR-verhouding;
- uur van het signaal (NY).

## Placebo en weerlegging
Placebo zoals de SAR-spec.

Weerlegd (2026) als:
- netto ≤ 0 of < +0,1R;
- shorts ≤ 0 én niet beter dan de placebo;
- de winst komt vrijwel alleen uit januari;
- netto ≤ 0 bij 1,5× spread;
- de periode vanaf 31 okt is negatief.
