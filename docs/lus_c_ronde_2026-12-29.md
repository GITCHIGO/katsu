# Lus C — Asian-range-fade, Williams-uitbraak, sessie-effect A/B (29 dec 2026)

Werkwijze v2: `docs/onderzoek_werkwijze.md`. Alle vier: **stoppen**. Strategieën getoetst onder lus C tot nu: 4 (zie `docs/lus_c_logboek.md`).

---

## Asian-range-fade v0.1 — EURUSD · lus C

Volgens `docs/spec_asian_fade_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2, 29 dec 2026): zoeken op 2025, meten op 2026 (t/m 9 okt), vooruit-periode 10 okt – 28-12-2026 apart. Alle R na kosten.

### Zonder filters

| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |
|---|---|---|---|---|---|---|---|---|
| 2025 | 224 | -12.8 | -0.057 | 22% | -0.24 | -0.191 | 41.8 | -0.361 |
| 2026 | 173 | -35.2 | -0.203 | 21% | -1.08 | -0.638 | 49.3 | -0.384 |
| vooruit | 46 | +46.8 | +1.018 | 22% | +0.72 | -0.612 | 21.7 | -0.735 |

### De twee niveaus (zoeken op 2025 → meten op 2026)

| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |
|---|---|---|---|---|---|---|
| 100+ | volatiliteit: hoog, laag; ar_atr: 0,25–0,4, 0,4–0,6, <0,25; uur_signaal: 07–08, 09–10, 13–14 | 100 · +50.2 · +0.502 · 26% | 72 · -9.5 · -0.133 · 21% · -0.47 · -0.705 · 24.5 | 24 · +56.9 · +2.370 (aanwijzing, < 30) | 231 | houdt geen stand |
| 50+ | trend_d1: mee, tegen; volatiliteit: laag | 50 · +76.5 · +1.530 · 30% | 35 · -17.7 · -0.504 · 17% · -1.31 · -1.120 · 24.7 | 4 · -1.4 · -0.350 (aanwijzing, < 30) | 230 | houdt geen stand |

Lat (2026): totaal R > 0, gem. ≥ +0,05R per trade, t ≥ 2 (per week geclusterd), beter dan de placebo, en de vooruit-periode niet negatief (onder 30 trades alleen een aanwijzing).

### Oordeel: **STOPPEN**

---

## Williams-volatiliteitsuitbraak XAUUSD v0.1 · lus C

Volgens `docs/spec_williams_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2, 29 dec 2026): zoeken op 2025, meten op 2026 (t/m 9 okt), vooruit-periode 10 okt – 28-12-2026 apart. Alle R na kosten.

### Zonder filters

| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |
|---|---|---|---|---|---|---|---|---|
| 2025 | 123 | +30.7 | +0.249 | 36% | +1.69 | -0.178 | 15.6 | +0.181 |
| 2026 | 102 | +6.0 | +0.059 | 31% | +0.37 | +0.074 | 10.9 | -0.030 |
| vooruit | 26 | +3.3 | +0.128 | 35% | +0.44 | +0.083 | 5.7 | -0.246 |

### De twee niveaus (zoeken op 2025 → meten op 2026)

| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |
|---|---|---|---|---|---|---|
| 100+ | dagen_sinds: 1, 2–3, 4+; sl_atr_d1: 0,5–0,8, <0,5 | 100 · +30.8 · +0.308 · 37% | 90 · +3.3 · +0.036 · 31% · +0.21 · +0.113 · 9.8 | 19 · +9.1 · +0.478 (aanwijzing, < 30) | 139 | houdt geen stand |
| 50+ | richting: long; gap: <−0,1, −0,1–0,1; uur_signaal: 08–11 NY, 12–16 NY, 18–01 NY | 53 · +48.1 · +0.907 · 55% | 34 · -3.6 · -0.106 · 26% · -0.38 · -0.182 · 8.5 | 7 · -2.9 · -0.415 (aanwijzing, < 30) | 180 | houdt geen stand |

Lat (2026): totaal R > 0, gem. ≥ +0,05R per trade, t ≥ 2 (per week geclusterd), beter dan de placebo, en de vooruit-periode niet negatief (onder 30 trades alleen een aanwijzing).

### Oordeel: **STOPPEN**

---

## Intraday-sessie-effect EURUSD v0.1 — variant A (short 03–11, long 11–16 NY) · lus C

Volgens `docs/spec_sessie_effect_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2, 29 dec 2026): zoeken op 2025, meten op 2026 (t/m 9 okt), vooruit-periode 10 okt – 28-12-2026 apart. Alle R na kosten.

### Zonder filters

| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |
|---|---|---|---|---|---|---|---|---|
| 2025 | 518 | -64.3 | -0.124 | 44% | -3.87 | -0.026 | 68.0 | -0.138 |
| 2026 | 402 | -33.8 | -0.084 | 47% | -1.94 | -0.063 | 42.9 | -0.103 |
| vooruit | 110 | +10.6 | +0.097 | 46% | +1.73 | +0.015 | 6.1 | +0.023 |

### De twee niveaus (zoeken op 2025 → meten op 2026)

| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |
|---|---|---|---|---|---|---|
| 100+ | been: long; nfp_dag: nee; trend_d1: mee, neutraal; ar_atr: 0,25–0,4, <0,25 | 102 · -2.5 · -0.025 · 46% | 70 · -13.2 · -0.188 · 40% · -3.03 · -0.114 · 15.1 | 23 · -2.3 · -0.102 (aanwijzing, < 30) | 147 | houdt geen stand |
| 50+ | been: long; trend_d1: mee, tegen; ar_atr: 0,25–0,4, <0,25; beweging: omhoog >0,2, vlak; atr_ratio: 0,8–1,2, <0,8 | 53 · +3.4 · +0.064 · 45% | 35 · -8.6 · -0.245 · 37% · -2.91 · -0.104 · 8.7 | 3 · +0.6 · +0.196 (aanwijzing, < 30) | 174 | houdt geen stand |

Lat (2026): totaal R > 0, gem. ≥ +0,05R per trade, t ≥ 2 (per week geclusterd), beter dan de placebo, en de vooruit-periode niet negatief (onder 30 trades alleen een aanwijzing).

### Oordeel: **STOPPEN**

---

## Intraday-sessie-effect EURUSD v0.1 — variant B (short 02–08, long 08–16 NY) · lus C

Volgens `docs/spec_sessie_effect_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2, 29 dec 2026): zoeken op 2025, meten op 2026 (t/m 9 okt), vooruit-periode 10 okt – 28-12-2026 apart. Alle R na kosten.

### Zonder filters

| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |
|---|---|---|---|---|---|---|---|---|
| 2025 | 518 | -7.5 | -0.014 | 51% | -0.41 | -0.038 | 25.0 | -0.032 |
| 2026 | 402 | -22.0 | -0.055 | 46% | -1.23 | -0.079 | 32.4 | -0.076 |
| vooruit | 110 | -19.6 | -0.178 | 45% | -2.84 | -0.016 | 22.0 | -0.223 |

### De twee niveaus (zoeken op 2025 → meten op 2026)

| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |
|---|---|---|---|---|---|---|
| 100+ | been: long; weekdag: di, do, vr, wo; nfp_dag: nee; beweging: omhoog >0,2, omlaag >0,2 | 103 · +21.4 · +0.208 · 62% | 78 · -2.6 · -0.034 · 42% · -0.29 · -0.124 · 9.1 | 24 · -10.4 · -0.435 (aanwijzing, < 30) | 147 | houdt geen stand |
| 50+ | weekdag: di, do, vr, wo; nfp_dag: nee; ar_atr: 0,25–0,4, <0,25; beweging: omhoog >0,2, omlaag >0,2; short_vandaag: n.v.t., winst | 50 · +12.8 · +0.256 · 64% | 39 · -9.0 · -0.230 · 36% · -1.68 · -0.303 · 10.3 | 13 · -5.7 · -0.435 (aanwijzing, < 30) | 177 | houdt geen stand |

Lat (2026): totaal R > 0, gem. ≥ +0,05R per trade, t ≥ 2 (per week geclusterd), beter dan de placebo, en de vooruit-periode niet negatief (onder 30 trades alleen een aanwijzing).

### Oordeel: **STOPPEN**

---

## Wat opvalt (toelichting Claude)

- **Hetzelfde patroon bij alle vier.** De computer vindt op 2025 telkens iets moois: +0,21 tot +1,53R per trade. In 2026 wordt dat telkens ongeveer nul of negatief, van +0,04 tot −0,50R. Dat is precies wat toeval doet: wie 140–230 combinaties probeert op één jaar, vindt altijd iets.
- **Williams komt het dichtst bij.** Op 100+ haalt hij in 2026 nog +0,036R, maar met t 0,21 en onder de placebo (+0,113R). Zonder filters is 2026 +0,059R; zonder de 3 beste trades is dat −0,03R.
- **De vooruit-periode kan misleiden.** Asian-fade op 100+ staat vooruit op +2,37R per trade (24 trades), maar dat komt van één trade van +66,8R met een SL van 1,3 pips. Het oordeel blijft stoppen, want 2026 zelf faalt.
- **Advies voor Bot 4:** zet in elke spec een minimum-SL, en kies setups met genoeg trades (100+ per jaar zonder filters). Met maar ±100 trades per jaar is +0,05R niet van nul te onderscheiden.
