# Williams-volatiliteitsuitbraak XAUUSD v0.1 (spec, bevroren 29 dec 2026)

Voorstel van Bot 4 (Grok-team van Ichizu). Bron: YuRa Trading (5 jul 2026), regel van Larry Williams.
Toets volgens `docs/onderzoek_werkwijze.md`. Alleen onderzoek.

## Regels (LONG, SHORT gespiegeld)
- **Dag** = serverdag van de broker (17:00–17:00 NY). **O** = open van de eerste candle van die dag.
  **RG** = high − low van de vorige serverdag met candles.
- **Signaal:** de eerste M15-close > O + 0,7 × RG (long) of < O − 0,7 × RG (short). Max 1 trade per dag.
- **Instap:** marktorder op de open van de volgende candle, uiterlijk 16:00 NY (23:00 server).
- **SL** = vulprijs ∓ 0,7 × RG, zonder buffer. De trade valt weg als de SL kleiner is dan 0,1 × ATR(14) D1.
- **TP** = 3 × de SL-afstand.
- **Uitstap op tijd:** basis na max 5 handelsdagen na de instapdag, om 16:45 NY. Variant: dezelfde dag om 16:45 NY.
  De motor sluit op de close van de candle ervoor.
- **Kosten:** KATSU-motor (spread, commissie, slippage, swap per nacht). Gevoeligheid: 1,5× spread.

## Vergelijkingen en kenmerken
- **Vergelijking:** dezelfde SL, TP en looptijd op de eerste close boven het high of onder het low van gisteren.
- **Placebo:** zelfde SL, TP en looptijd als marktorder op hetzelfde kwartier van een andere dag.
- **Kenmerken:**
  - richting;
  - trend H1, H4 en D1;
  - weekdag;
  - volatiliteit;
  - NFP-dag;
  - kosten;
  - RG tegenover de ATR;
  - gap (× ATR);
  - uur van het signaal (NY);
  - breekt het signaal ook het high of low van gisteren;
  - afstand van O tot het high of low van gisteren (in RG);
  - rendement over 20 dagen;
  - dagen sinds het vorige signaal;
  - SL tegenover de ATR D1.

## Weerlegd als
- toets C niet slaagt;
- netto ≤ 0 sinds mei 2017;
- 2026 apart ≤ 0;
- niet beter dan de uitbraak van gisteren;
- < 2 signalen per week.
