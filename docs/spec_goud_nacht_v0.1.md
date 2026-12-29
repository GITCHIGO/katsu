# Goud overnacht long v0.1 (spec, bevroren 29 dec 2026)

Voorstel van Bot 4 (Grok-team van Ichizu). Bronnen: I. O. Schuch, MQL5-blog (6 nov 2026); Blose & Gondhalekar,
*A Gold Price Anomaly* (2014). Alleen onderzoek; KATSU Live blijft ongewijzigd.

## Regel (alleen long, XAUUSD)
- **Tijd:** servertijd van IC Markets = New York + 7 u, het hele jaar (gecontroleerd: goud heropent elke dag om
  01:00 server, zomer en winter).
- **Wanneer:** elke maandag- t/m donderdagavond (NY-datum).
  - Instap: op de open van de eerste M15-candle op of na 18:00 NY (= 01:00 server), uiterlijk 30 minuten later.
    Opent de markt niet, dan geen trade.
  - Uitstap: op de open van de candle van 03:00 NY (= 10:00 server).
- **R** = ATR(14) D1 van de laatste afgesloten serverdag (KATSU-standaard: gewoon gemiddelde van de true range).
- **Vooraf vastgelegde varianten:**
  - instap om 18:15 NY (8u45 looptijd);
  - SL op instap − 1 × ATR, zonder buffer;
  - spread × 1,5 en × 2;
  - zonder KATSU's spreadverbreding rond de heropening (alleen informatie).

## Kosten
Zoals KATSU (`katsu/execution.M1`):
- ASK = BID + spread, met een minimum van $0,10. Rond middernacht en de heropening (23:55–01:30 server) geldt
  minstens $0,50 of 2× de spread. De MT5-export geeft daar $0,04–0,05; dat is onrealistisch laag.
- Slippage $0,25 per kant, commissie $0,08.
- Swap per servermiddernacht. Het venster 01:00–10:00 kruist er geen.

## Periodes
- **2017–2019:** mei 2017 – dec 2019 (eerder geen M15-goud).
- **2025–26:** jan 2025 – 9 okt 2026.
- **2020–2024:** niet gebruikt.

## Kenmerken (filters)
- trend H1, H4 en D1;
- gap bij de heropening (× ATR);
- NY-sessie ervoor (08:00–17:00 NY, × ATR);
- spread bij de instap (in R, en tegenover de mediaan van de vorige 20 instappen);
- vorige nacht winst of verlies;
- positie tegenover de range van gisteren;
- rendement over 20 dagen (× ATR);
- dag van de maand;
- ATR tegenover het gemiddelde van 100 dagen;
- NFP-dag;
- weekdag: alleen beschrijvend, wordt niet doorzocht.

## Controles en beslisregel (uit de spec van Bot 4)
- **Placebo:** 9 uur long vanaf elk ander startuur op dezelfde dagen.
- **Zoektochten:**
  - A: zoeken op 2025–26 → meten op 2017–2019;
  - B: zoeken op 2017–2019 → meten op 2025–26;
  - telkens op minstens 300, 100 en 50 trades.
- **Weerlegd** als één van deze geldt:
  - netto ≤ 0 sinds mei 2017;
  - netto ≤ 0 bij 1,5× spread;
  - niet beter dan elk ander startuur;
  - 2025–26 apart ≤ 0;
  - t < 2.
