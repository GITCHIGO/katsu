# Parabolic SAR 0,01/0,1 XAUUSD H1 v0.1 (spec, bevroren 31 dec 2026)

Voorstel van Bot 4. Bron: J. S. Tuteja, XAUUSD Global (*Parabolic SAR gold*). Toets: lus C
(`docs/onderzoek_werkwijze.md`). XAUUSD is de hoofdtest; EURUSD en GBPUSD krijgen dezelfde regels, alleen voor de
tabel per pair. Alleen onderzoek.

## Regels (stop-and-reverse, altijd in de markt)
- **SAR (Wilder) op H1**, opgebouwd uit M15 (servertijd): start en stap 0,01, max 0,1. Alleen gesloten candles.
  De SAR van candle t wordt berekend uit candles t.e.m. t−1.
- **Flip** als de close aan de verkeerde kant van de SAR sluit. Dan wordt de positie omgedraaid op de open van de
  volgende H1-candle die bestaat (bij goud na 23:00 server: 01:00).
- **R** = |vulprijs − SAR bij de instap|, minstens 0,1 × ATR(14) D1 (opgehoogd, niet overgeslagen).
  Geen TP, geen max-R.
- **Kosten:** KATSU-prijsregels (spread met minimum en rollover-verbreding, commissie, slippage). Swap per rollover:
  woensdag ×3, zaterdag en zondag 0.
- **Varianten, vooraf vastgelegd:**
  - intrabar-stop op de SAR ∓ (spread + 0,1 × ATR(14) H1): omkeer op de stopprijs, uitgevoerd op M15;
  - 1,5× spread;
  - buurinstelling 0,01/0,2.

## Kenmerken
- richting;
- afstand instap−SAR (× ATR H1);
- lengte van de vorige trend;
- resultaat van de vorige trade;
- boven of onder de 200 EMA H1;
- ATR D1 tegenover het gemiddelde van 100 dagen;
- rendement over 20 dagen;
- uur van de flip (NY);
- afstand tot het high of low van gisteren.

## Placebo
Zelfde richting en houdduur (in H1-candles), instap op een willekeurige H1-open in dezelfde periode, R = hetzelfde
aantal ATR H1.

## Weerlegging (2026)
- netto ≤ 0;
- shorts ≤ 0 én het totaal niet beter dan de placebo;
- de winst komt vrijwel alleen uit januari;
- netto ≤ 0 bij 1,5× spread;
- 0,01/0,2 verliest duidelijk (≤ −0,05R);
- de periode vanaf 31 okt is negatief.
