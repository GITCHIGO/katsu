# KATSU — combinatie-check van alle strategieën: resultaat (2 jan 2027)

Vraag van Mago: niet alleen "rauw" testen, maar bij elke strategie de beste combinatie zoeken van TP/SL, D1-trend
(mee/tegen/neutraal), volatiliteit, sessie, uur, weekdag, pair en de eigen kenmerken. Gekozen op 2025, gemeten op 2026
en de vooruit-periode (10 okt – 31 dec 2026), met daarnaast ter info de beste combinatie op alle data samen.
Code: `katsu/combi.py`, `scripts/combi_run.py`, `scripts/combi_vooruit.py`; tests `tests/test_combi.py`. Volledig rapport:
`KATSU_combinatie_alle_strategieen.md` (+ CSV).

## Uitkomst
- **Geen enkele strategie houdt stand**, op geen van beide niveaus: 16 strategieën, 2 niveaus, 78 079 geteste
  combinaties. Oordeel overal: stoppen.
- **Patroon bij de keuze op 2025:** meestal "geen TP" (winnaars laten lopen) plus 4–6 filters. 2025 ziet er dan sterk
  uit, bv. Turtle Soup +0,98R per trade. In 2026 zakt het of wordt het onzeker, en vooruit is het meestal negatief.
  Dat is overfitting zoals uit het boekje.
- **"Beste op alles samen" ziet er overal goed uit**, bv. Asian-fade +0,18 / +0,55 / +3,66R en CCI +0,39 / +0,81 /
  +0,75R. Dat is precies waarom die tabel niet mag beslissen: ze is gekozen op de data die ze meet.
- **Alleen TP/SL, zonder filters:** bij 14 strategieën koos 2025 een andere variant dan het origineel; in 2026 was die
  bij 8 van de 14 slechter dan het origineel. TP/SL achteraf bijstellen helpt dus niet structureel.
- **Aanwijzing zonder bewijs:** H-A (Donchian D1) is positief in 2026 (+0,46R) en vooruit (+0,73R), maar met maar 17 en
  3 trades. Te weinig voor lus C (30 trades in 2025).
- **Ronde 7.2:** de bevroren combinatie uit het ronde 7-rapport (alleen de spec-kenmerken) blijft een zwakke, brede
  aanwijzing. Met de bredere zoektocht kiest 2025 een andere combinatie, en die faalt in 2026. Dat bevestigt dat 7.2
  geen stevige vondst is.

## Hoe het gemeten is
- Dezelfde instappen als in de oorspronkelijke test; alleen de uitstap verandert. De herberekening van het origineel
  klopt voor 88–100% van de trades binnen 0,05R (H-A 90%, H-D 89%, de rest 96–100%).
- TP/SL-raster: SL 1× of 1,5× de R-eenheid van de strategie, TP 1 / 1,5 / 2 / 3R of geen TP, uiterlijk tot de
  tijdslimiet van de strategie. Voor ATR-uitbraak zonder TP: maximaal 30 dagen.
- H-A en H-D: de eigen SL blijft, alleen een TP erbij. H-C: geen prijzen in de historiek, dus alleen filters en geen
  vooruit-periode.
- D1-trend: close van gisteren t.o.v. SMA(50) D1, neutraal binnen 0,5 × ATR D1. Volatiliteit: ATR(14) D1 t.o.v. zijn
  gemiddelde over 100 dagen (< 0,85 laag, > 1,15 hoog).
- Vereenvoudiging: de lijst instappen blijft gelijk. Met een langere TP zou een trade in het echt soms een volgende
  instap blokkeren; dat is niet nagebootst.
- Voor de vooruit-periode zijn H-A, H-D, ronde getallen, Turtle Soup en goud overnacht opnieuw gedraaid met dezelfde
  code op de data tot nu (`scripts/combi_vooruit.py`). Tot 1 okt 2026 is elke trade gelijk aan de oude; H-A verschilt
  alleen bij 2 trades die toen nog openstonden.

## Wat dit betekent
De bouwstenen uit publieke strategieën geven op 2025–2026, ook met de beste combinatie, geen voorsprong die in de
volgende periode terugkomt. Test #1 blijft de enige met een positief resultaat in beide richtingen en beide jaren.
