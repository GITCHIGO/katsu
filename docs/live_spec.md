# KATSU Live — spec v0.2 (21 okt 2026; gebouwd, nog niet op de VPS)

Doel: de drie vastgelegde setups (`katsu/presets.py`, plan `docs/vooruittest_plan.md`) **live** zoeken op de
IC Markets-**demo**, de orders zelf plaatsen en beheren, Gitchi verwittigen via Discord en alles tonen op een eigen
dashboard. Zelfde code als de backtester (werkregel 3). Alleen demo tot de vooruit-test iets bewezen heeft.

Wijzigingen t.o.v. v0.1 staan onderaan (§9).

## 1. Waar en waarmee
- **Windows-VPS** van Gitchi (TransIP), met MT5 (IC Markets-demo, ingelogd) en Python ≥ 3.11. GAMAN en GAMAN-X gaan
  offline (besluit Gitchi 21 okt 2026).
- Koppeling: officieel Python-pakket `MetaTrader5` (gratis; alleen Windows; terminal moet open zijn) — `katsu/live/broker.py`.
- **Data uitsluitend uit MT5** (IC Markets) — geen TradingView (andere bron = andere candles = andere setups; les uit
  GAMAN-X; werkregels 3 en 4).
- Code in de KATSU-repo (`katsu/live/…`), met tests en een nep-MT5 (`katsu/live/fake.py`). Installatie:
  `docs/live_installatie.md`.
- **Geheimen** (MT5-wachtwoord, Discord-webhook, dashboardwachtwoord) in `C:\katsu\config.toml`, **buiten de repo**
  (voorbeeld: `docs/live_config_voorbeeld.toml`).

## 2. Ritme
- **10 s na de sluiting van elke M15-candle:** de laatste **24 maanden** gesloten M15-candles uit MT5 ophalen (de
  candle die nog loopt valt weg), dezelfde rijen bouwen als de vooruit-test (`scripts/vooruittest.rows_for`) en de
  nieuwe signalen van de drie setups nemen (`katsu/live/scan.py`).
  - Getest: 18 en 24 maanden geschiedenis geven exact dezelfde setups als de backtest vanaf 2023 (12 maanden niet).
  - Getest: op 69 afgekapte momenten (sep–okt 2026) vond de scan met alleen data tot dat moment exact dezelfde setups,
    kenmerken en orderplannen als de backtest op alle data → geen vooruitkijken.
- **Elke 10 s:** orderbeheer (§3).
- **Elk uur:** controle backtest ↔ broker (§5) herberekenen.
- Na een onderbreking: signalen van gemiste candles (max. 7 dagen terug) worden nog geplaatst als de backtest de order
  op dit moment nog open zou hebben; anders gelogd als **gemist**.
- De candles worden bij elke scan bewaard in `C:\katsu\data\bars\<PAIR>_M15_live.pkl` (ook bruikbaar voor de vooruit-test).

## 3. Orders (gelijk aan de backtest)
| Setup | Order | Geldig | Annuleren | Na vulling |
|---|---|---|---|---|
| Test #1 (FVG) | limiet 38,2% in het gat, SL anchor ± (spread + 0,1 ATR), TP oude high max 2R | 480 M15-candles na het signaal (geteld, zoals de backtest) | TP-niveau eerst geraakt | max. 14 dagen open |
| AMD-extra | markt (C2-E1) of limiet in FVG (C1-E2), SL voorbij manipulatie, TP overkant Azië-range | E2 tot 18:00 server | TP eerst geraakt (E2) | sluiten om **23:55 server** |
| Zone GBPUSD | limiet op de rand, SL onder de zone | 7 dagen | geen | TP = oude high vóór de vulling, max 2R (bij de vulling gezet; tot dan voorlopig 2R) |

- **Eén trade tegelijk per setup per pair** (zoals `one_at_a_time` in de backtest): meerdere limieten van dezelfde
  setup op hetzelfde pair mogen klaarstaan; zodra er één vult, gaan de andere van de broker af (**wacht**). Is de trade
  dicht, dan gaan ze terug naar de broker — tenzij de koers hun limiet raakte terwijl de trade liep (**geblokkeerd**,
  de backtest slaat die ook over). Een marktorder terwijl er een trade loopt: geblokkeerd. Setups blokkeren elkaar niet.
  - **"Terwijl de trade liep" (besluit Gitchi 7 dec 2026, geval 3 dec GBPUSD):** geblokkeerd als de limiet geraakt werd
    in een M15-candle vóór de sluitcandle van de lopende trade, of in de sluitcandle terwijl hij tussen de vulling en
    het sluitniveau (SL/TP) van die trade ligt (dan werd hij onderweg geraakt). Ligt de limiet **voorbij** het
    sluitniveau, dan kon de koers hem pas raken na de sluiting: de order gaat terug naar MT5 (koers al voorbij de
    limiet = marktorder), zoals de backtest die trade ook neemt. Vroeger blokkeerde KATSU elke limiet waar de koers
    bij het terugzetten al voorbij stond — ook in dat geval (3 dec: limiet 1,29768 net voorbij SL 1,29766, gemiste
    backtest-TP +1,80R).
  - Bekend, zeldzaam verschil dat blijft: ligt de limiet tussen vulling en SL en wordt hij geraakt in de sluitcandle,
    dan blokkeert live (juist), maar laat de backtest op M15 hem toch vullen (te optimistisch; aanpassen = nieuwe spec).
- Vullen twee limieten van dezelfde groep in dezelfde seconden: de vroegste blijft, de andere wordt meteen gesloten.
- Een limiet die bij het plaatsen al voorbij de koers ligt, wordt een marktorder (backtest: vulling op de open).
- SL bij het plaatsen: met de **minimumspread** van het instrument (de backtest gebruikt de spread van de vulcandle;
  die is vooraf onbekend en in de IC-data meestal ≤ het minimum). TP wordt bij de vulling herrekend met de echte
  vulprijs (zelfde formule als de backtest; test: gelijk aan `simulate`).
- Max. duur valt in het weekend → sluiten vrijdag 23:50 server.
- Elke setup heeft een eigen *magic number* (710101 / 710102 / 710103); commentaar = order-ID.
- Vaste lots (instelbaar in config.toml, max. 1,0): EURUSD 0,10 · GBPUSD 0,10 · XAUUSD 0,02 (vanaf 7 dec 2026: goud
  0,01, keuze Gitchi; hij past config.toml zelf aan).
- **AMD-extra gestopt op 7 dec 2026** (besluit Gitchi, docs/vooruittest_plan.md): geen nieuwe AMD-signalen of -orders.
- Geen dagstop (zoals de backtest van deze setups); wel een **noodknop** (alles annuleren/sluiten, scanner pauzeren).
- Toestanden (`katsu/live/orders.py`): log · geplaatst · wacht · gevuld · gesloten · geannuleerd · geblokkeerd ·
  geweigerd · gemist.

## 4. Discord
**Sinds 22 okt 2026 (keuze Gitchi): alleen dringend + trades** — fout/noodknop, geweigerd, gevuld, gesloten, plus de waakhond (docs/agent_spec.md §8). De rest staat in het dashboard.

Oorspronkelijk: Berichten: nieuw signaal (stand loggen) · order geplaatst (setup, pair, richting, entry, SL, TP, lot, geldig tot) ·
gevuld · gesloten (TP/SL/einde dag/max duur, R, pips, bedrag) · geannuleerd (reden) · geblokkeerd · geweigerd ·
fout of verbinding weg. Dagoverzicht om 23:00 BE. Een mislukt Discord-bericht stopt KATSU nooit.

## 5. Dashboard (stijl B 'Glas Aurora', gekozen 21 okt 2026)
Flask op de VPS, poort 8080, via **http** op het IP van de VPS (keuze Gitchi). Wachtwoord ≥ 4 tekens (keuze Gitchi; uniek!),
max. 5 foute pogingen per 15 min per IP en 20 per 24 u in totaal, sessiecookie (HttpOnly, SameSite=Strict), CSRF-sleutel op elke knop.
Werkt op gsm (onderbalk met 4 tabs) en desktop.
- **Nu:** status (verbonden, demo/live, laatste en volgende scan), netto totaal sinds de start + curve (besluit Gitchi 5 nov 2026; was: deze maand), lopende trades met live R
  (balk van SL naar TP), klaarstaande en wachtende orders, per setup totaal. Ververst elke 20 s.
  Signalen "alleen gelogd" staan hier alleen in de stand loggen (besluit Gitchi 5 nov 2026); ze blijven op Controle en Log.
- **Resultaten:** alles (standaard, besluit Gitchi 5 nov 2026) / deze maand; trades, winrate, gem. R, totaal R, totale winst, totaal verlies, netto, lopend;
  per setup en per setup × pair (ook pips); curve per setup (R); lijst van trades. Bedragen = echte MT5-cijfers
  (winst + commissie + swap) in de rekeningmunt; R = netto / bedrag op het spel bij de vulling (MT5 `order_calc_profit`).
- **Controle (werkregel 5):** elke trade backtest ↔ MT5 naast elkaar (vulprijs, slippage in pips, uitkomst, R,
  commissie, swap) en signalen backtest ↔ live. **Gelijk** = in beide, zelfde uitkomst (TP / SL / tijd) en < 0,25R
  verschil. Overeenkomst = gelijk / alle trades. Signalen uit de stand loggen (geen echte order mogelijk) staan in de
  lijst als "stand loggen (telt niet mee)" en tellen niet mee (besluit Gitchi 6 nov 2026). Doel ≥ 90 % op de eerste 20 trades; daaronder: niets verder bouwen.
- **Log:** alle scans, signalen, orders, geblokkeerde en gemiste signalen, fouten (werkregel 8). Bestanden:
  `C:\katsu\data\log\<datum>.jsonl`.

## 6. Veiligheid
- Alleen demo: KATSU stopt bij de start als het account geen demo is (tenzij `allow_live = true`, bewust).
- Maximaal 1 open trade per setup per pair; elke order met SL en TP bij de broker (ontbreken ze, dan zet KATSU ze
  opnieuw en meldt het).
- Herstart veilig: toestand in `C:\katsu\data\state.json`; bij de start vergelijkt KATSU met de open orders en
  posities in MT5 (vulling of sluiting tijdens de stilstand wordt opgepikt). Onbekende orders met een KATSU-magic
  worden gemeld, niet aangeraakt.
- Een fout in één ronde stopt het programma niet (log + Discord).
- Bestanden (status, orders, deals, vragen) worden vervangen met tot 20 nieuwe pogingen binnen ±2 s als Windows
  "Access is denied" geeft omdat de waakhond of verzamelaar het bestand net leest (fout van 26 okt 2026, 04:33 server).
- Kill-switch op het dashboard (met bevestiging).

## 7. Bouwvolgorde en tests (status)
1. MT5-adapter + nep-MT5 — klaar.
2. Live-scan = dezelfde functies als de vooruit-test — klaar; tests: SL/TP gelijk aan `simulate`, scan op
   afgekapte data = backtest.
3. Orderbeheer als toestandsmachine — klaar; handberekende tests (vulling, TP/SL, R en bedrag, verlopen in candles
   en in tijd, annuleren op tick en op candle, wachten/terugzetten/blokkeren, marktorder, einde dag, max duur,
   zone-TP bij vulling, herstart, noodknop, weigering, dubbele vulling, ontbrekende SL/TP).
4. Discord + dashboard + runner + controle — klaar; tests (login, pogingen, CSRF, pagina's, runner-ronde, weigert
   live-account).
5. **Naspelen** (`scripts/live_replay.py`): het echte orderbeheer met de nep-MT5 op juni – 9 okt 2026 →
   **51/51 trades gelijk** aan de backtest (ideale broker: geen slippage; de echte demo zal afwijken — daarvoor is §5).
6. Proef op de VPS: één week stand **loggen** (geen orders), signalen vergelijken op de pagina Controle; daarna
   stand **orders** op demo.

## 8. Bekende verschillen live ↔ backtest (verwacht, zichtbaar op Controle)
- Slippage, echte spread en commissie/swap van IC Markets i.p.v. de vaste kosten van de backtest.
- Binnen één M15-candle neemt de backtest bij twijfel de ongunstigste volgorde (SL eerst, annuleren eerst, geen TP in
  de vulcandle). Live gebeurt wat echt gebeurt → live kan iets beter uitvallen; dat is geen fout.
- AMD sluit live om 23:55 i.p.v. op de close van de 23:45-candle (goud sluit bij IC om 23:58).

## 9. Wijzigingen t.o.v. v0.1
- §3: "maximaal 1 order per setup per pair" vervangen door de backtestregel (meerdere limieten mogen klaarstaan,
  max. 1 trade; wacht/geblokkeerd). v0.1 week daarin af van de backtest.
- §2: geschiedenis 24 maanden (v0.1: ±18) — getest.
- §3: SL met minimumspread; AMD sluit 23:55; max. duur in weekend → vrijdag 23:50; marktbare limiet → marktorder.
- §5: dashboard via http op poort 8080 met de beveiliging hierboven; stijl B.
- §5: definitie van "gelijk" en "overeenkomst" vastgelegd.

## Tab Analyse (29 nov 2026, docs/analyse_spec.md)
Zesde tab: per setup de grafiek "% trades dat dit R-niveau haalde vóór de SL" (live echt, schaduw, historiek), een
wat-als-tabel (vaste TP, SL 10 % verder) en de metingen per trade. Leest alleen `C:\katsu\data\analyse.json`, die de
runner elk uur in een apart draadje schrijft. Verandert niets aan de strategie.

## Startpagina: alleen echte trades van de actieve setups (7 dec 2026, besluit Gitchi)
- "Netto totaal" en de setupkaartjes tellen alleen gesloten MT5-trades van de **actieve** setups (Test #1 + Zone).
  AMD (gestopt) staat nergens meer op het dashboard; op Controle telt het nog mee in de overeenkomst (het zegt iets
  over KATSU zelf), met een regel uitleg. Het MT5-saldo bevat AMD wel; het verschil (−€266) is een keuze van Gitchi.
- Nieuw blok **"Niet doorgegaan op MT5 · telt niet mee"**: trades die de backtest nam maar MT5 niet (controle:
  "alleen backtest"), met de reden (geblokkeerd, geweigerd, gemist, …) en de backtest-uitkomst. Alleen ter info,
  om later een eerlijk beeld te hebben; nooit in de winst.
  - 17 dec 2026 (wens Gitchi): ook de signalen uit de stand loggen ná de logweek (vanaf 28-10) staan erin, met reden
    "stand loggen (geen order naar MT5)". De bewuste logweek (21–28 okt) blijft eruit.
- **Stand loggen per ongeluk telt mee (besluit Gitchi 17 dec 2026).** KATSU stond van 8 dec 21:05 BE tot het herstel
  op "loggen" door een fout in config.toml, zonder dat Gitchi het wist. De backtest-trades van die signalen tellen
  mee in alle resultaten (netto totaal, per setup, per pair, Resultaten), alsof ze live gebeurd waren: R uit de
  backtest, bedrag = R × risico in geld bij de lots (MT5 `order_calc_profit`, dus een schatting, zonder echte
  slippage). Gemarkeerd als "stand loggen" en met een regel onder het totaal; ze staan dan niet meer bij "Niet
  doorgegaan". Het MT5-saldo bevat ze uiteraard niet. Code: `report.ONGELUK_LOGGEN`, `accidental_log_trades`.

## Stand bovenaan (17 dec 2026, besluit Gitchi)
De kop van elke pagina toont de stand: groen **orders**, of rood **LOGGEN · geen orders naar MT5**; de melding op de
startpagina is bij loggen rood en zegt hoe je het herstelt. Aanleiding: KATSU stond van 8 tot 17 dec ongemerkt op loggen.
