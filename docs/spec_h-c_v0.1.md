# H-C v0.1 — Test #1 + 60-daags trendfilter (diagnose, spec bevroren 27 dec 2026)

Voorstel van Ichizu (Grok), akkoord Gitchi 27 dec 2026. **Alleen onderzoek**: KATSU Live, Test #1 en Zone blijven
ongewijzigd. Eén variant (N = 1): geen andere lookbacks (30/50/100), niets bijsturen na het resultaat.

## 1. Vraag
Komt het verlies van Test #1 vóór 2025 (−139,7R in 2010–2019) doordat de trades tegen de grote trend in gingen?

## 2. Regel
- Test #1 blijft exact hetzelfde: zelfde signalen, filters, 38,2%-limiet, SL, TP (max 2R), annuleringsregel,
  kosten en uitvoering (`scripts/vooruittest.rows_for` + `setup_trades`, `katsu/execution.py`).
- Eén extra voorwaarde op het moment van het signaal (`t_sig`, servertijd):
  - D = de serverdatum van het signaal. D1 = servertijd-dagen opgebouwd uit de M15-candles; alleen dagen vóór D
    tellen (de lopende dag nooit).
  - `Close(D−1)` = slot van de laatste afgesloten dag; `Close(D−61)` = slot 60 handelsdagen eerder.
  - **Long** alleen als `Close(D−1) > Close(D−61)`, **short** alleen als `Close(D−1) < Close(D−61)`.
    Bij gelijk: geen trade.
- Max 1 trade per pair blijft gelden. Daarom wordt de rij trades opnieuw opgebouwd: een signaal dat wegvalt,
  blokkeert geen latere trade meer.

## 3. Data en periodes
- **2010–2019**: signalen van 1 jan 2010 tot en met 31 dec 2019. Een trade van eind december mag in januari 2020
  verder lopen; dat is een oneven maand.
- **2025–26**: signalen van 1 jan 2025 tot 9 okt 2026 (einde data).
- **2020–2024**: geen enkele trade. Net als bij de bestaande Test #1-historiek worden de koersen van vóór 2025
  alleen als aanloop gebruikt: voor ATR, trends en hier ook het slot van 60 dagen eerder. Er worden daar geen
  resultaten berekend of bekeken.
- Begin 2010 zijn er nog geen 61 afgesloten dagen. Signalen zonder geldige filterwaarde tellen in **geen van
  beide** reeksen mee (ook niet in de vergelijking zonder filter), zodat de vergelijking eerlijk blijft.

## 4. Rapport
1. Per periode, per pair en totaal:
   - **Test #1 zonder filter**;
   - **H-C** (met filter): trades, winrate, gem. R na alle kosten (incl. swap), totaal R, max. drawdown in R;
   - **weggefilterd**: de trades van Test #1 tegen de trend in (of gelijk): trades, winrate, gem. R, totaal R;
   - **Δ** = gem. R van H-C − gem. R van Test #1, met een t-waarde. De t-waarde vergelijkt de behouden trades met
     de weggefilterde trades (Welch), want daaruit komt het verschil.
   - Ook het aantal trades dat er in H-C nieuw bij komt, omdat een eerdere trade niet meer blokkeert.
2. **Handcontrole:** 10 willekeurige trades. Met een aparte berekening van de dagsloten wordt gecontroleerd dat:
   - beide gebruikte dagen vóór de signaaldag liggen;
   - de beslissing klopt;
   - de trade zelf gelijk is aan dezelfde trade in Test #1 zonder filter.

## 5. Beslisregel (vooraf vast, geen discussie achteraf)
- **GO naar een vervolg-spec** als alle drie gelden:
  - in **beide** periodes is H-C minstens **+0,05R per trade beter** dan Test #1 zonder filter;
  - H-C haalt in 2010–2019 zelf **≥ 0,00R** per trade na alle kosten;
  - H-C haalt in 2025–26 **≥ +0,20R** per trade.
- **NO-GO** in alle andere gevallen: stoppen, niet bijsturen op 30, 50 of 100 dagen. Een simpel trendfilter lost
  het probleem van Test #1 vóór 2025 dan niet op.
- Ook bij een GO verandert er niets aan KATSU Live zonder nieuwe spec en akkoord van Gitchi.
