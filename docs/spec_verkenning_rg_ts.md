# Verkenningsdashboard 2 — Ronde getallen (#1) en Turtle Soup (#2) · spec v0.1 (27 dec 2026)

Voorstel van Ichizu (Grok), akkoord Gitchi 27 dec 2026. **Alleen verkenning**: KATSU Live, Test #1 en Zone blijven
ongewijzigd. Gitchi zet zelf kenmerken aan/uit, zoals in het oude bouwstenen-dashboard (`docs/dashboard_spec.md`).
Een vondst wordt pas iets na een vooraf vastgelegde vooruit-test of demo (werkregel 7).

## 1. Data en periodes
- EURUSD, GBPUSD, XAUUSD · M15 · MT5-exports van IC Markets (servertijd).
- **Speelveld:** signalen 1 jan 2025 – 9 okt 2026. **Controle:** signalen 2010–2019. Goud heeft pas vanaf
  6 april 2017 echte M15-candles; goud-signalen in de controle starten daarom op 1 mei 2017 (een maand aanloop).
- **2020–2024: geen enkel signaal of resultaat** (reserve). Koersen van vóór 2025 alleen als aanloop voor ATR,
  trends en volatiliteit, zoals de bestaande Test #1-historiek.
- Alleen gesloten candles. H1, H4 en D1 worden uit M15 opgebouwd (servertijd).

## 2. Uitvoering (zelfde motor als Test #1: `katsu/execution.simulate`)
- Een long koopt op de ASK en verkoopt op de BID, een short omgekeerd. Spread met minimum en rollover-verbreding,
  plus commissie, slippage en swap, zoals in KATSU.
- **SL** = anker − (spread bij de vulling + 0,10 × ATR). De ATR is KATSU's ATR(14), een gewoon voortschrijdend
  gemiddelde.
- SL en TP in dezelfde M15-candle: de SL telt. In de vulcandle telt alleen de SL (stoporder) of beide
  (marktorder), zoals de motor dat altijd doet.
- Na de maximale looptijd sluit de trade op de close van de laatste candle ervoor.
- **Max 1 trade per pair per setup tegelijk.** Dit wordt in het dashboard toegepast ná de filters, net zoals
  `setup_trades` bij Test #1.

## 3. Setup #1 — afwijzing op een rond getal (M15)
Bron: C. L. Osler, *Currency Orders and Exchange Rate Dynamics*, Journal of Finance (2003).
- **Niveaus:** FX elk veelvoud van 0,0050; goud elk veelvoud van $10.
- **Long-signaal op candle t:** de vorige close ligt boven R, de low van t ≤ R en de close van t ligt boven R.
  Bij meerdere niveaus telt het hoogste R dat aan alles voldoet (het dichtst bij de close).
  Short: gespiegeld (vorige close < R, high ≥ R, close < R).
- **Instap:** marktorder op de open van t+1. Ligt die open (BID) al onder R (long) of boven R (short), dan geen trade.
- **Anker** = low(t) (long) / high(t) (short). Buffer 0,10 × ATR(14) M15.
- **TP** = het volgende ronde niveau voorbij R (R ± stap), maximaal 2R. Ligt het dichter dan 1R: geen trade.
- **Max looptijd** 16 M15-candles (4 uur).

## 4. Setup #2 — Turtle Soup (H1)
Bron: L. B. Raschke & L. Connors, *Street Smarts* (1996).
- **Niveau L (long):** de laagste low van de 20 afgesloten H1-candles vóór H1-candle t. De candle die L zette
  ligt minstens 4 H1-candles vóór t. Short: de hoogste high, gespiegeld.
- **Doorbraak:** de eerste M15-candle binnen H1-candle t waarvan de low (BID) onder L zakt.
  Short: de high (BID) boven H.
- **Instap:** een buy-stop op L + 1 pip (FX 0,0001; goud $0,10), alleen op een latere M15-candle dan de doorbraak,
  geldig tot het einde van H1-candle t. Geen nieuwe poging. Short: een sell-stop op H − 1 pip.
- **Anker** = de laagste low vanaf de doorbraak tot en met de vulcandle (short: de hoogste high).
  Buffer 0,10 × ATR(14) H1, van de laatste afgesloten H1-candle.
- **TP** 2R vast. **Max looptijd** 8 uur (8 H1-candles).

## 5. Kenmerken (filters), alleen wat bekend is op het moment van de order
**Voor beide setups:**
- richting;
- trend M15, H1, H4 en D1: mee / tegen / neutraal (dezelfde trendspotter als het oude dashboard);
- sessie en uur (Belgische tijd), weekdag;
- volatiliteit: laag / normaal / hoog, zoals het oude dashboard;
- NFP-dag;
- sweep van gisteren: de low of high van gisteren al geveegd vóór het signaal;
- SL × ATR;
- geplande kosten in R: < 0,06 · 0,06–0,12 · 0,12–0,20 · > 0,20. De kosten-filter staat standaard op ≤ 0,12R,
  de grens die Ichizu voorstelt; dat is uit te zetten.

**Alleen #1:**
- soort niveau: hoofdniveau (FX ,x00 · goud veelvoud van $50) / tussenniveau;
- wick: het deel van de candle onder het niveau (long) gedeeld door het bereik, < 33% · 33–66% · ≥ 66%;
- eerdere aanrakingen van R vandaag (serverdag): 0 / 1 / 2+;
- geplande RR: 1–1,5 · 1,5–2 · 2.

**Alleen #2:**
- leeftijd van L: 4–8 / 9–20 H1-candles;
- diepte van de doorbraak tot de vulling, gedeeld door ATR H1: < 0,25 · 0,25–0,5 · > 0,5;
- samenval met de low/high van gisteren of van Azië: binnen 0,25 × ATR H1 (ja/nee);
- afstand van L tot het dichtste ronde getal, gedeeld door ATR H1: < 0,25 · 0,25–1 · > 1.

## 6. Wat het dashboard toont
Per setup, per filtercombinatie, voor speelveld en controle apart:
- trades, winrate, gem. R na kosten, gem. R zonder kosten, totaal R, max drawdown en een curve;
- de **placebo**: zelfde richting, SL- en TP-afstand en looptijd, als marktorder op hetzelfde kwartier van een
  willekeurige andere dag (minstens 5 dagen weg), zelfde markt en periode;
- per kenmerk een uitsplitsing per waarde, voor speelveld en controle; een klik zet die waarde aan of uit.

**Vangrails:**
- een teller van bekeken combinaties per setup;
- de KATSU-toetsregel als ✓/✗: in beide periodes ≥ 300 trades, ≥ +0,05R gemiddeld, t ≥ max(2; √(2·ln N)),
  t geclusterd per week;
- en beter dan de placebo in beide periodes.

## 7. Controle van de bouw
- Tests met de hand uitgerekend voor beide signalen, de stopvulling en het anker (`tests/test_setups2.py`).
- 10 willekeurige trades per setup apart nagerekend.
- De pagina geeft voor "alle filters uit" exact dezelfde cijfers als Python.
