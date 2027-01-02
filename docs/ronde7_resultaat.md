# KATSU ronde 7 — resultaat (2 jan 2027)

Spec: `docs/spec_ronde7.md` (Bot 4, met de invulling van Claude onderaan). Werkwijze v2, lus C. EURUSD, GBPUSD en XAUUSD
met dezelfde regels, M15, KATSU-motor (SL eerst), alle kosten. 2025 = zoekjaar, 2026 = t/m 9 okt, vooruit = 10 okt –
31 dec 2026. Code: `katsu/ronde7.py`, `scripts/ronde7_run.py`; tests `tests/test_ronde7.py`. Handcontrole per spec
10/10 (eigen code). Volledige rapporten: `KATSU_ronde7_7.1.md`, `…7.2.md`, `…7.3.md`.

## In één oogopslag (basis zonder filters, alle pairs; trades · gem. R)

| spec | 2025 | 2026 | vooruit | controlegroep 2026 | voegt de bouwsteen iets toe? | oordeel |
|---|---|---|---|---|---|---|
| 7.1 order block + FVG | 466 · −0,026 | 365 · −0,109 | 94 · +0,018 | −0,051 | nee (−0,058R) | **stoppen** |
| 7.2 premium/discount + FVG | 976 · −0,087 | 753 · +0,083 (t 1,68) | 220 · −0,052 | −0,102 | ja in 2026 (+0,185R), niet in 2025 | **regime-kandidaat (zwakker), broos** |
| 7.3 unicorn | 618 · −0,176 | 464 · −0,092 | 136 · +0,031 | −0,103 | nauwelijks (+0,011R) | **stoppen** |

## 7.1 Order block H1 + FVG M15 — stoppen
- Zonder filters in 2026 −0,109R per trade; de losse M15-FVG's (controlegroep) doen het beter (−0,051R). Het order
  block voegt dus niets toe. Dat is weerleggingspunt 3, precies wat de spec als hoofdvraag stelde.
- Lus C: de filters uit 2025 (100+: 2025 +0,155R) vallen in 2026 om (−0,187R).

## 7.2 Premium/discount H4 + FVG M15 — formeel een zwakke kandidaat, maar broos
- **Zonder filters** niet goed genoeg: 2025 −0,087R, 2026 +0,083R (t 1,68), vooruit −0,052R.
- **Kant van de range:** in 2026 werkt de goede helft duidelijk beter dan de verkeerde (+0,083 tegenover −0,102R). In het
  zoekjaar 2025 was het omgekeerd (−0,087 tegenover 0,000R).
- **Lus C 50+ houdt stand** met de filters GBPUSD + XAUUSD, range ≤ 1,40 × ATR D1, range minstens 3 H4-candles oud en EQ
  nog niet geraakt:

  | periode | trades | gem. R | t |
  |---|---|---|---|
  | 2025 | 59 | +0,321 | – |
  | 2026 | 49 | +0,505 | 2,88 |
  | vooruit | 14 | +0,041 | – |

  Vooruit is alleen een aanwijzing, want het zijn minder dan 30 trades. Long en short zijn allebei positief. Het niveau
  100+ houdt geen stand (t 1,67).
- **Waarom broos:**
  1. **Eén grens beslist.** Met leeftijd ≥ 4 in plaats van ≥ 3 H4-candles valt het weg (vooruit 5 trades −0,55R).
     Dat bleek toevallig: een labelfout in mijn groepsindeling zette de grens eerst op ≥ 4. Na correctie naar de
     standaardregel (pandas.qcut) staat ze op ≥ 3.
  2. **Zonder het leeftijdsfilter** is vooruit −0,173R (32 trades). Zonder het EQ-filter zakt 2026 naar +0,099R.
  3. **Het vooruit-resultaat is dun:** 14 trades, +0,04R per trade, dus bijna nul.
  4. **De structurele SL speelt geen rol.** 100% van de trades werd verbreed tot de minimum-SL. In de praktijk is de
     strategie dus: koop het FVG-midden in discount, met SL = 20 pips of 0,3 × ATR D1 (FX), of 0,15 × ATR D1 (goud).
  5. **Meervoudig testen.** Na 10 strategieën × 2 niveaus is de kans op minstens één toevallige kandidaat ongeveer 35%.
- **Advies:** niet live zetten. De exacte combinatie bevriezen en vanaf nu alleen vooruit meten op papier, zonder
  bijstellen, met de stopregels uit de werkwijze: na 20 trades < −0,3R stop, na 40 trades < 0 stop. Bij ±50 trades per
  jaar duurt 20 trades ongeveer 5 maanden. Demo is ook mogelijk, maar vraagt eerst een live-spec en MT5-controle. Dat
  beslist Mago.

## 7.3 Unicorn (breaker + FVG) M15 — stoppen
- 2025 −0,176R, 2026 −0,092R. De breaker-eis voegt nauwelijks iets toe tegenover de eerste FVG uit dezelfde breuk
  (+0,011R).
- Niet beter dan de oude sweep + CHoCH-resultaten (bouwsteen 1: −0,07 tot −0,36R op M15). De spec-waarschuwing klopte.
- Lus C: 2025 +0,066R → 2026 −0,189R.

## Wat ronde 7 bevestigt (lessen, zie `docs/trade_lessen.md`)
- **Richting in de vooruit-periode:** opnieuw wint short en verliest long, bij alle drie de specs. Long −0,25 tot −0,29R,
  short +0,14 tot +0,32R. Les 1 (richting wisselt met het regime) geldt weer.
- **Minimum-SL op FX:** bij FVG-instappen op M15 is de structurele SL op FX bijna altijd kleiner dan 20 pips. 83–100%
  van de FX-trades wordt verbreed, en de "structuur" bepaalt dan niet meer waar de SL ligt.
- **Test #1-overlap is klein:** 2–5% van de trades. Zonder die overlap veranderen de resultaten nauwelijks.
