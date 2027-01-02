# Werkwijze strategieonderzoek — v2 (besluit Gitchi, 29 dec 2026)

Vervangt v1 (toets A/B/C) van dezelfde dag. Geldt voor alle nieuwe specs van het Grok-team (Bot 3/Bot 4 via Ichizu)
en voor de specs die bij Claude liggen. Code: `katsu/zoek.py` (`run_c`, getest in `tests/test_zoek.py`), rapport met
`scripts/lus_c.py`. KATSU Live (Test #1 en Zone) blijft ongewijzigd.

## Waarom
Gitchi zoekt **tijdelijke edges**: setups die nu werken, zoals Test #1 in 2025–26, en die hij elk half jaar tot jaar
kan vervangen. Of een setup in 2010–2019 werkte, is geen eis meer. De bescherming tegen toeval komt van:
1. 2026 als testjaar waarop niet gezocht wordt;
2. de vooruit-periode vanaf 10 okt 2026;
3. een demo met harde stopregels.

## 1. Alleen lus C
- Zoek de beste filtercombinatie op **2025**. Meet exact dezelfde combinatie op **2026** (1 jan – 9 okt 2026).
- Toon de **vooruit-periode** vanaf 10 okt 2026 apart: dezelfde combinatie, niet op gezocht.
  - De candles komen uit de live-candles van het VPS (`katsu-data/bars`, uit de git-geschiedenis), samengevoegd
    met `python -m scripts.lus_c_data <katsu-data> <map met *_M15_full.pkl>`.
  - Gecontroleerd op 29 dec 2026: waar ze overlappen met de historische export, zijn prijs en spread exact gelijk.
- 2010–2019 vervalt. **2020–2024 blijft dicht.**
- Zoeken gebeurt gulzig: telkens de kenmerkwaarde weglaten die het gem. R het meest verhoogt.

## 2. Twee niveaus (trades per jaar in het zoekjaar 2025)
Combinaties met **100+** en met **50+** trades in 2025. Beide worden gezocht en gerapporteerd.

## 2b. Per pair (besluit Gitchi, 29 dec 2026)
- Elk rapport toont de resultaten per pair (EURUSD, GBPUSD, XAUUSD) voor 2025, 2026 en de vooruit-periode: trades,
  gem. R en totaal R. Dat gebeurt zowel zonder filters als voor de gevonden combinatie van elk niveau.
- **Pair is een gewoon filter in de zoektocht.** Het wordt automatisch toegevoegd als de strategie meer dan één
  pair heeft. De keuze voor een pair valt dus alleen op 2025 en moet in 2026 standhouden op dezelfde lat.
  Kiezen op basis van 2026 is niet toegestaan.
- Onder 30 trades per pair is het alleen een aanwijzing (gemarkeerd met *).

## 3. Per niveau
- totaal R in 2025 en in 2026;
- trades;
- gem. R per trade na kosten;
- winrate;
- t, geclusterd per week;
- placebo;
- max drawdown;
- aantal geprobeerde combinaties (N);
- vooruit-periode (trades + R).

## 4. Lat en oordeel
Een niveau **houdt stand** als in 2026 alles geldt:
- totaal R positief;
- gem. ≥ +0,05R per trade na kosten;
- t ≥ 2;
- beter dan de placebo;
- de vooruit-periode is niet negatief. Het aantal trades daar wordt altijd vermeld; onder 30 is het alleen een
  aanwijzing, maar een negatieve vooruit-periode telt wel als veto (voorzichtig). 0 trades: geen veto.

| houdt stand op | oordeel |
|---|---|
| 100+ | **REGIME-KANDIDAAT** |
| alleen 50+ | **REGIME-KANDIDAAT (zwakker)** |
| geen van beide | **stoppen** |

## 5. Van kandidaat naar demo
Een kandidaat gaat nooit direct live:
1. eerst een vaste spec;
2. dan een vooruit-test op de demo met kleine positie;
3. met dezelfde stopregels als op het dashboard, vooraf vastgelegd en nooit onderweg aangepast:
   - na 20 trades gem. < −0,3R per trade: stop;
   - na 40 trades gem. < 0: stop.

## 6. Rapport per strategie
- resultaten zonder filters (2025, 2026, vooruit), ook met het gem. zonder de 3 beste trades;
- de tabel met de 2 niveaus en de kolommen uit §3;
- wat opvalt;
- een conclusie met het oordeel.
- **trade-uitsplitsing** (besluit Gitchi, 2 jan 2027): elke nieuwe strategie krijgt ook het detail uit
  `scripts/trade_rapport.py` (richting, pair, weekdag, uur NY, sessie, maand, houdduur, uitstap en de eigen kenmerken
  van de strategie; per periode trades · gem. R; labels helpt/schaadt/positief = in elke periode met ≥ 30 trades,
  minstens 2 periodes). De strategie wordt daarvoor toegevoegd aan `loaders()` en het grote rapport
  (`KATSU_trade_analyse_alle_strategieen.md`) wordt opnieuw gemaakt; de lessen staan in `docs/trade_lessen.md`.
  Houdduur en uitstap zijn uitkomsten, geen filters.
- **combinatie-check** (besluit Gitchi, 2 jan 2027): elke strategie gaat ook door `scripts/combi_run.py`: dezelfde
  instappen met een TP/SL-raster (SL 1× / 1,5×, TP 1 / 1,5 / 2 / 3R of geen TP) en extra filters (D1-trend
  mee/tegen/neutraal, volatiliteit, sessie, uur NY, weekdag, pair + eigen kenmerken). Officieel: beste variant + filters
  gekozen op 2025, gemeten op 2026 en vooruit (zelfde lat). Ter info, duidelijk gemarkeerd: de beste combinatie op alle
  data samen (niet te vertrouwen). De strategie wordt daarvoor toegevoegd aan `strategies()` in dat script.

## 7. Let op
- **Meervoudig testen.** Elke strategie krijgt 2 kansen op t ≥ 2. Hoe meer strategieën er getest worden, hoe groter
  de kans dat er één bij toeval slaagt (na ~10 strategieën ongeveer 40%). Het logboek
  (`docs/lus_c_logboek.md`) telt daarom mee. De demo met stopregels is de echte beveiliging.
- **Minimum-SL.** Eén EURUSD-trade met een SL van 1,3 pips gaf +66,8R. Een spec hoort een minimum-SL te hebben,
  anders kan R ontploffen.
