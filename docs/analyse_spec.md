# KATSU Analyse — "ogen en brein" (spec v0.2, GEBOUWD 29 nov 2026, wens en akkoord Gitchi)

Doel (Gitchi): bots die KATSU Live **24/7 volgen**, bijhouden hoe elke trade verloopt, en **elke week** met
voorstellen komen ("de meeste trades halen +0,68R voor ze omkeren — gouden zone voor de TP?"), die met hem besproken
worden. **Niets wordt automatisch aangepast**: een voorstel wordt alleen uitgevoerd na akkoord van Gitchi, via
spec → historische test op ongeziene data → demo (werkregels 1, 3, 7).

## 1. De ogen — vaste code op de VPS (`katsu/analyse.py`, elk uur in de runner)
Rekent op de MT5-candles (M15, servertijd; dezelfde motor als de backtest, `katsu/execution.py`).

**Per trade** (alle drie de setups):
- **Echte trades** (gesloten): vulling, wachttijd signaal → vulling, slippage t.o.v. limiet.
- **Schaduwtrades**: elk geannuleerd signaal (alsof er niet geannuleerd werd) en elk geblokkeerd signaal (alsof het
  wel mocht). Zelfde plan (entry, SL, TP), zelfde motor. Apart gelabeld; tellen nooit mee in de resultaten.
- Gemeten, alles in R t.o.v. het risico bij de vulling:
  - **MFE** (verst in je voordeel) en **MAE** (verst tegen je), en wanneer;
  - **hoogste R vóór de SL** (verliezers) en **diepste R vóór de TP** (winnaars);
  - **R-niveaus geraakt vóór de SL**: voor elk niveau 0,25R … 3,0R (stap 0,05R) ja/nee;
  - **na de TP**: hoe ver de koers binnen 24 u nog doorliep (in R);
  - duur; **onzeker** = één M15-candle raakte zowel het niveau als de SL (volgorde onbekend → telt als SL eerst,
    zoals de backtest).
- Uitvoer: `C:\katsu\data\analyse.json` → verzamelaar → `katsu-data/analyse.json`.

**Historische referentie** (eenmalig, `scripts/analyse_historiek.py`): dezelfde metingen voor alle backtest-trades van
elke setup (2010–2019 + oneven maanden 2020–2024, en 2025 – 9 okt 2026 apart). Even maanden 2020–2024 **niet**.
Bestand `katsu-data/historiek/<setup>.csv`. Zo kan het brein elk patroon aan 15 jaar data toetsen.

**Inhalen vanaf de start (wens Gitchi 29 nov 2026):** bij de eerste run rekent de analyse alles na **sinds de start
van KATSU Live (21 okt 2026)**: alle echte trades sinds 28 okt, alle geannuleerde en geblokkeerde signalen, en ook de
signalen uit de logweek (21–28 okt) als schaduwtrades. De runner heeft 24 maanden M15-candles in het geheugen, dus
dat kan volledig. Daarna wordt elk nieuw signaal en elke trade **automatisch meegenomen** (elk uur), zonder einde.
De eerste weekrapportage na de bouw gaat dus meteen over de hele periode sinds de start.

## 2. Het brein — de agent (geplande taak, elke zondag 10:10 bij de weekreview)
Leest `analyse.json`, de historiek en de vooruit-test, en zoekt patronen:
- **TP-zone**: bij welk R-niveau ligt de hoogste verwachte winst als vaste TP ("gouden zone")?
- **SL**: hoeveel verliezers werden net geraakt (MAE vlak bij −1R) en kwamen daarna wel tot de TP?
- **Instap**: zou een diepere limiet (bv. 50% i.p.v. 38,2% in het FVG) beter zijn, en hoeveel vullingen kost dat?
- **Annuleerregel / blokkeren**: hoe doen de schaduwtrades het?
- **Tijd en markt**: uren, weekdagen, pairs waar het opvallend beter of slechter gaat.

**Toetsregel (verplicht, tegen toevalsvondsten):** een patroon telt pas als **sterk** wanneer het
1. ook in de **historiek** zichtbaar is (≥ 300 trades), in **dezelfde richting** zowel vóór 2025 als in 2025–26;
2. daar minstens **+0,05R per trade** verbetert t.o.v. de huidige regel, na kosten;
3. de lat haalt voor het aantal geteste varianten (bv. 56 TP-niveaus → t ≥ √(2·ln 56) ≈ 2,8);
4. en live (incl. schaduwtrades) het niet duidelijk tegenspreekt.
Anders: **"interessant, nog niet bewezen"** of **"waarschijnlijk toeval"** — en zo staat het ook in het rapport.

**Weekrapport** (`katsu-data/logboek/<datum>-analyse.md` en de tab Agent):
- max. **3 voorstellen**, genummerd; per voorstel: wat, cijfers (live / schaduw / historiek), sterkte, risico, en
  wat de volgende stap zou zijn (welke test). Ook als er niets is: "geen sterke patronen deze week".
- Gitchi kan in de tab Agent doorvragen (antwoorden om 07:10 en 19:10).

## 3. Op het dashboard — tab "Analyse" (ter info)
- Per setup: grafiek **"% trades dat dit R-niveau haalde vóór de SL"** (0,25R … 3R), live + schaduw, met de
  historische lijn ernaast; MFE/MAE; een **wat-als-tabel** (vaste TP op 0,5 / 0,75 / 1 / 1,5 / 2R; SL 10% ruimer).
- Onder 30 trades per setup: grote melding **"te weinig trades om iets te besluiten"**.
- Laatste weekvoorstellen van het brein.

## 4. Wat het NIET doet
- Past nooit KATSU, presets, SL/TP of stopregels aan; plaatst of sluit geen orders.
- Geen externe AI (Grok e.d.); geen extra toegang tot MT5 of de VPS.
- Een voorstel dat Gitchi goedkeurt, wordt een nieuwe spec en een nieuwe test; de lopende demo-test van de drie
  setups blijft ongewijzigd lopen (werkregel 7).

## 5. Bouw en tests
`katsu/analyse.py` (metingen, schaduwtrades), runner schrijft `analyse.json` elk uur, verzamelaar stuurt het mee,
`scripts/analyse_historiek.py`, tab Analyse in `katsu/live/web.py`, agentprompt van de weekreview aangevuld.
Tests met handberekende candle-reeksen (MFE/MAE, R-niveaus, onzeker-geval, schaduwtrade, wat-als-tabel).

## 6. Zo is het gebouwd (29 nov 2026) — afspraken die de cijfers bepalen
- **Pad**: begint op de M15-candle **ná** de vulcandle (binnen de vulcandle is de volgorde onbekend). LONG op de BID
  (candle), SHORT op de ASK (candle + spread, zoals de motor). Venster: 14 dagen (= maximale looptijd), AMD tot
  servermiddernacht (sluit op de dag zelf).
- **SL in de vulcandle** (echte uitkomst SL in dezelfde candle als de vulling): elk niveau telt als "SL eerst".
- **Kosten**: de spread zit al in het pad; daarbovenop echte trades = commissie + swap van MT5 / risico in geld,
  schaduw en historiek = commissie + slippage van het instrument. Wat-als-cijfers zijn **na kosten**.
- **Nog lopend** (data stopt vóór het venster om is en niets geraakt): telt niet mee voor dat niveau.
- **Schaduwtrades**: zelfde plan door `simulate` zonder annuleerprijs en zonder "één tegelijk"; Zone krijgt zijn TP
  bij de vulling zoals live (`zone_tp_plan`). Toestanden: geannuleerd, geblokkeerd, log, gemist.
- **MFE**: als mediaan getoond (één trade die 90R doorloopt mag het beeld niet bepalen).
- **Zelfcontrole**: per echte trade wordt het pad bij de eigen TP vergeleken met de echte uitkomst (TP/SL) —
  "pad klopt" moet ±100 % zijn; zo niet, dan klopt de meting niet en zegt de agent dat eerst.
  Eerste test op de echte data (29 nov): 100 %.
- **Toetsregel-cijfers**: per niveau `verbetering_per_tp` (wat-als − echte R per trade) en `t_verbetering`
  (t geclusterd per week), alleen waar de echte uitkomst bekend is (echte trades en historiek).
- **Wat-als SL 10 % verder**: R in het grotere risico (TP x R = 1,1·x oude R, SL op −1,1 oude R).
- **Historiek**: `scripts/analyse_historiek.py` → samenvatting `katsu/analyse_historiek.json` (in de code, KATSU Live
  leest die in) en per trade `katsu-data/historiek/<setup>_<periode>.csv`. Periodes `voor_2025` en `2025_26`.
  De backtest-trades zijn de trades zoals de backtest ze neemt (met annuleerregel, één tegelijk).
- **Runner**: elk uur na de scan, in een apart draadje, op een kopie van de orders. Een fout → alleen een
  "info"-regel in het log ("analyse mislukt (KATSU draait gewoon door)"), geen Discord, KATSU loopt door.
- **Niet gebouwd (eerlijk)**: wachttijd/slippage per trade (staat al op de tab Controle); een diepere instap kan de
  ogen niet narekenen (dat vraagt een nieuwe backtest) — de agent mag de MAE alleen als aanwijzing gebruiken.
  De weekvoorstellen staan in de tab Agent (logboek), niet apart op de tab Analyse.
- **Terugvallen**: `deploy/terugval.ps1` zet de VPS terug op tak `stabiel-2026-11-29` (installatie §12).
