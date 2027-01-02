# KATSU ronde 7 — spec 7.1, 7.2, 7.3 (Bot 4 via Mago, 2 jan 2027)

Letterlijk overgenomen; de keuzes van Claude waar de spec iets openlaat staan onderaan (§ Invulling).

```text
KATSU RONDE 7 — GEMEENSCHAPPELIJK (geldt voor spec 7.1, 7.2, 7.3)

Markten: EURUSD, GBPUSD, XAUUSD. Uitvoering M15. Long en short gespiegeld.
Alleen gesloten candles. HTF-candles (H1/H4) pas bruikbaar na hun close; H4 volgens 17:00 New York.

Definities
- Bullish FVG (candles c1,c2,c3): low(c3) > high(c1). Zone = [high(c1), low(c3)]. Bekend na close c3.
- Swing high: high strikt hoger dan de 2 candles links en ≥ de 2 candles rechts; bekend na close van de 2e rechter candle. Swing low gespiegeld.

Orderregels
- Max 1 positie of wachtende order per pair. Nieuw signaal vervangt een ongevulde order. Long en short signaal op dezelfde candle: geen order.
- Limietorder vanaf de volgende M15-candle, geldig 16 M15-candles (4 uur). Elke zone maar één keer gebruiken.
- Geen nieuwe orders en geen vullingen tussen 16:00 en 18:00 New York (rollover). Vrijdag vanaf 16:00 NY niets nieuws.

SL
- Structureel (per spec) minus buffer = spread + 0,1 × ATR(14) M15.
- Minimum-SL: FX het grootste van 20 pips en 0,30 × ATR(14) D1; goud 0,15 × ATR(14) D1. Is de SL krapper: verbreden tot het minimum (niet overslaan). Rapporteer hoeveel % verbreed werd.
- Structurele SL > 1,0 × ATR(14) D1: signaal overslaan.

TP en uitstap
- TP 1,5R (tenzij spec anders). Max 24 uur in de trade, en uiterlijk vrijdag 16:00 NY sluiten op de markt.
- SL en TP in dezelfde candle: SL telt.

Kosten: spread (incl. rollover-verbreding), commissie, slippage, swap met driedubbele woensdag.

Testmethode (lus C)
- Eerst de vaste basisversie zonder filters, per pair, 2025 / 2026 (1 jan–9 okt) / vooruit vanaf 10 okt 2026. Long en short apart.
- Dan lus C: beste filtercombinatie zoeken op 2025, exact dezelfde meten op 2026 + vooruit. Niveaus 100+ en 50+ trades/jaar. Pair alleen kiezen op 2025.
- Bij elke spec ook tonen: (a) controlegroep, zie spec; (b) hoeveel instappen samenvallen met Test #1 (zelfde pair, richting, instap binnen 4 uur) en het resultaat zonder die overlap; (c) gemiddelde zonder de 3 beste trades; (d) placebo.

Weerlegd als (2026, basis en lus C):
1. de lat niet gehaald: totaal R > 0, gem. ≥ +0,05R na kosten, t ≥ 2, beter dan placebo, vooruit niet negatief;
2. of gemiddelde zonder 3 beste ≤ 0;
3. of niet beter dan de controlegroep (dan voegt de bouwsteen niets toe aan een losse FVG);
4. of alleen positief door één richting (long en short moeten elk ≥ 0 zijn in 2026, les C1).

==================================================

STRATEGIE 7.1: Order block H1 + FVG M15 · BRON: BigBeluga (TradingView, "Market Concepts · Lesson 10 — Order Blocks + FVG Confluence", 20-08-2026); OB-definitie TTrades "Order Blocks Simplified". Geen backtest in de bron.
IDEE IN 1 ZIN: Na een sterke H1-impuls instappen wanneer de prijs terugkeert naar het laatste tegengestelde H1-candle (order block) en daar een nieuwe M15-FVG in dezelfde richting vormt.

REGELS (LONG, SHORT gespiegeld):
- Impuls: bullish H1-FVG op H1-candles c1,c2,c3 (bekend na close c3).
- Order block (OB): de laatste bearish H1-candle (close < open) onder c1–c2; zo niet, de laatste bearish candle binnen de 3 H1-candles vóór c1; geen gevonden = geen OB. OB-zone = [low, high] van die candle.
- OB geldig 24 H1-candles na close c3, of tot een H1-close onder OB-low, of tot er één trade uit is gekomen.
- Signaal: een nieuwe bullish M15-FVG, bekend terwijl de OB geldig is, waarvan de zone overlapt met de OB-zone (overlap-breedte > 0).
- Instap: buy-limit op de bovenkant van de overlap, vanaf de volgende M15-candle, 16 candles geldig. Geannuleerd bij een M15-close onder de onderkant van de overlap, of als de OB ongeldig wordt.
- SL: onder min(OB-low, M15-FVG-low) − buffer; minimum en maximum volgens gemeenschappelijk deel.
- TP: 1,5R.
- Max looptijd: 24 uur; vrijdag 16:00 NY sluiten.

CONTROLEGROEP: alle bullish/bearish M15-FVG's met exact dezelfde instap (bovenkant FVG), SL-logica, minimum, TP en looptijd, zonder OB-eis.

KENMERKEN OM OP TE FILTEREN:
1. grootte impuls (body c2 / ATR(14) H1)
2. OB-hoogte / ATR(14) H1
3. overlap-breedte / breedte M15-FVG
4. leeftijd van de OB bij vulling (H1-candles)
5. M15-FVG-grootte / ATR(14) M15
6. SL verbreed tot minimum ja/nee
7. structurele SL / ATR D1 vóór verbreding
8. positie OB t.o.v. high/low van gisteren (binnen/boven/onder)

MIJN KEUZES OM HET MECHANISCH TE MAKEN: "sterke impuls" = het bestaan van een H1-FVG; OB gezocht onder c1–c2 en anders 3 candles terug; instap op bovenkant overlap (eerste aanraking); TP 1,5R i.p.v. "volgende structuur"; buffer op ATR M15.

WAT HET ZOU WEERLEGGEN: de vier punten uit het gemeenschappelijk deel; vooral punt 3: niet beter dan de losse M15-FVG's = de OB voegt niets toe.

==================================================

STRATEGIE 7.2: Premium/discount H4 + FVG M15 · BRON: TTrades, "Understanding Premium and Discount in Trading" (17-06-2025); LuxAlgo "Smart Money Concepts" (TradingView). Geen backtest in de bron.
IDEE IN 1 ZIN: Alleen FVG's kopen in de goedkope helft van de H4-range en verkopen in de dure helft.

REGELS (LONG, SHORT gespiegeld):
- Range: tussen de laatst bevestigde H4-swing high (RH) en de laatst bevestigde H4-swing low (RL). Equilibrium EQ = (RH + RL) / 2.
- Range ongeldig na een H4-close boven RH of onder RL; geen trades tot er aan die kant een nieuwe swing bevestigd is (nieuwe range = die swing + de laatste swing aan de andere kant).
- Signaal long: een nieuwe bullish M15-FVG waarvan het midden strikt tussen RL en EQ ligt (discount).
- Instap: buy-limit op het midden van de FVG, vanaf de volgende M15-candle, 16 candles geldig. Geannuleerd bij een M15-close onder de FVG-low of onder RL, of als de range ongeldig wordt.
- SL: onder de FVG-low − buffer; minimum en maximum volgens gemeenschappelijk deel.
- TP: 1,5R, maar begrensd op RH. Alleen instappen als het TP dan nog ≥ 1,0R ligt (gemeten bij plaatsing).
- Max looptijd: 24 uur; vrijdag 16:00 NY sluiten.

CONTROLEGROEP: dezelfde regels, maar longs op FVG's in premium (midden tussen EQ en RH) en shorts in discount. Is die even goed, dan voegt premium/discount niets toe. Alleen controle, geen variant.
Extra: toon apart de overlap met Test #1 (dit idee lijkt het meest op het tegen-de-trend-karakter van Test #1).

KENMERKEN OM OP TE FILTEREN:
1. positie FVG-midden in de range (% vanaf RL; 0–25 / 25–50)
2. range-hoogte / ATR(14) D1
3. leeftijd van de range (H4-candles sinds de jongste swing)
4. FVG-grootte / ATR(14) M15
5. TP begrensd door RH ja/nee
6. SL verbreed tot minimum ja/nee
7. aantal eerdere aanrakingen van EQ binnen deze range
8. richting van de laatste H4-swing (jongste swing is high of low)

MIJN KEUZES OM HET MECHANISCH TE MAKEN: range = laatste bevestigde H4-swings (2/2-definitie); instap op FVG-midden (bron: "PD-array"); SL onder de FVG i.p.v. onder RL (RL ligt op H4 vaak > 1 × ATR D1); TP begrensd op RH met ≥ 1R-eis; geen trendfilter (bewust).

WAT HET ZOU WEERLEGGEN: de vier punten uit het gemeenschappelijk deel; vooral punt 3: de controlegroep (verkeerde helft) even goed of beter.

==================================================

STRATEGIE 7.3: Unicorn (breaker + FVG) M15 · BRON: TTrades, "The Unicorn Entry Model Explained (Breaker Blocks and Fair Value Gaps)" (21-06-2025); video 19-09-2023. Geen vaste SL/TP/timeframe in de bron, geen backtest. Let op: in ronde 2 toonden andere bronnen slechte backtests; dicht bij sweep + CHoCH (al gefaald).
IDEE IN 1 ZIN: Na een sweep onder een swing low en een breuk boven de swing high instappen in de overlap van de breaker-candle en een FVG uit de breukbeweging.

REGELS (LONG, SHORT gespiegeld):
- Structuur: SLo = laatste bevestigde swing low; SH = eerste swing high erna; beide bevestigd vóór de sweep.
- Sweep: de eerste M15-candle na bevestiging van SH met low < SLo.
- Breaker: de eerste bullish candle (close > open) bij terugtellen vanaf de SH-candle: SH, SH−1, SH−2. Geen gevonden = geen setup. Breaker-zone = [low, high].
- Breuk: binnen 12 M15-candles na de sweep-candle een M15-close > high van SH. Zo niet = setup vervalt.
- Signaal: een bullish M15-FVG waarvan c3 valt tussen de sweep-candle en 2 candles na de breuk-candle, en die overlapt met de breaker-zone. Meerdere: die met de breedste overlap.
- Instap: buy-limit op de bovenkant van de overlap, vanaf de candle na (breuk bevestigd én FVG bekend). Is de overlap in de tussentijd al geraakt: geen order. 16 candles geldig. Geannuleerd bij een M15-close onder de breaker-low.
- SL: onder de laagste low sinds de sweep − buffer; minimum en maximum volgens gemeenschappelijk deel.
- TP: 1,5R.
- Max looptijd: 24 uur; vrijdag 16:00 NY sluiten.

CONTROLEGROEP: dezelfde sweep + breuk, instap op de eerste bullish M15-FVG uit de breukbeweging zonder breaker-overlap-eis.
Onder 50 trades in 2025 (per pair of totaal): alleen een aanwijzing; regels niet oprekken.

KENMERKEN OM OP TE FILTEREN:
1. sweep-diepte onder SLo / ATR(14) M15
2. aantal candles van sweep tot breuk
3. body breuk-candle / ATR(14) M15
4. hoogte SLo–SH / ATR(14) D1
5. overlap-breedte / breaker-hoogte
6. SL verbreed tot minimum ja/nee
7. structurele SL / ATR D1 vóór verbreding
8. sweep ook onder de low van gisteren ja/nee

MIJN KEUZES OM HET MECHANISCH TE MAKEN: swing-definitie 2/2; breaker = eerste bullish candle rond de swing high; breukvenster 12 candles; FVG-venster tot 2 candles na de breuk; breedste overlap bij meerdere; geen order als de zone al geraakt is.

WAT HET ZOU WEERLEGGEN: de vier punten uit het gemeenschappelijk deel; plus: niet duidelijk beter dan de eerdere sweep + CHoCH-resultaten.```

## Invulling (Claude, 2 jan 2027) — waar de spec iets openliet

Gemeenschappelijk
- Servertijd = NY + 7 u: 16–18 u NY = candles 23:00–00:45 server; vrijdag 16 u NY = 23:00 server. Een wachtende order
  vervalt vrijdag om 23:00 server (niet over het weekend). In het rollovervenster blijft een order geldig (de 16 candles
  tellen door), maar vult niet; een close voorbij het annuleerniveau annuleert wel.
- Vulling: long als de ASK-low (low + spread) de limiet raakt, short als de BID-high raakt (zoals de KATSU-motor);
  vulprijs = limiet of beter bij een gap. Op de vulcandle telt alleen de SL (TP pas vanaf de volgende candle).
- "Structurele SL > 1,0 × ATR D1" en "TP ≥ 1,0R" worden gemeten bij plaatsing (limiet − structurele SL incl. buffer).
  Minimum-SL op de vulcandle (verbreden). ATR(14) D1 = die van de vorige afgesloten serverdag.
- Long + short op dezelfde candle: geen nieuwe order; een bestaande wachtende order blijft staan. Een signaal dat niet
  geplaatst mag worden (SL te breed, rollover, …) vervangt de bestaande order niet.
- Placebo: zelfde richting, SL even groot in ATR M15, TP 1,5R, marktorder op een willekeurige candle in dezelfde periode
  (niet binnen 5 dagen van de echte trade, niet in de rollover/na vrijdag 16 u NY), zelfde max looptijd.
- Lus C: getallen in 3 groepen met de tertielen van 2025 (zoals pandas.qcut, rechts gesloten); vaste groepen: positie
  0–25 / 25–50 %, EQ-aanrakingen 0 / 1–2 / 3+, candles sweep→breuk 1–3 / 4–7 / 8–12. Pair is een gewoon filter.

7.1
- "Onder c1–c2" gelezen als "van c1–c2": eerst c2, dan c1; anders c1−1, c1−2, c1−3 (jongste eerst).
- "Nieuwe" M15-FVG: c3 start op of na de close van H1-c3. Past een FVG bij meerdere geldige OB's: de jongste OB
  (is die al gebruikt, dan de volgende). Een H1-close onder OB-low maakt de OB ongeldig vanaf die close.
- Leeftijd OB = aantal M15-candles tussen OB-bekend en vulling / 4.

7.2
- Range: RH = laatst bevestigde H4-swing high, RL = laatst bevestigde swing low (elk op zich de jongste). Na een
  H4-close voorbij RH (of RL) ongeldig tot er aan díe kant een nieuwe swing bevestigd is. Een nieuwe swing zonder
  breuk vervangt RH/RL gewoon. Een wachtende order vervalt bij ongeldig worden, niet bij een nieuwe swing.
- EQ-aanrakingen: H4-candles van deze range (tot en met de laatste gesloten) met low ≤ EQ ≤ high.
- Controlegroep: longs met FVG-midden strikt tussen EQ en RH, shorts gespiegeld; verder identiek (ook TP ≤ RH en ≥ 1R).

7.3
- Structuur: SLo = jongste bevestigde swing low; SH = eerste swing high erna; een nieuwe swing low start opnieuw.
  Elke structuur levert hoogstens één sweep.
- Meerdere FVG's: gekozen op het eerste moment waarop de breuk bevestigd is én minstens één passende FVG bekend is
  (de breedste overlap van wat dan bekend is); later gevormde FVG's tellen niet meer. Zo wordt niet vooruit gekeken.
- SL-anker = laagste low van de sweep-candle tot het moment van plaatsing.
- Controlegroep: annuleren bij een close onder de FVG-low (er is geen breaker-eis, dus ook geen breaker-low).
