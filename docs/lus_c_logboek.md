# Logboek lus C — getoetste strategieën (meervoudig testen)

Elke regel = één strategie of vooraf vastgelegde variant die door lus C ging (2 niveaus = 2 kansen op t ≥ 2).

| # | datum | strategie | 100+ | 50+ | oordeel |
|---|---|---|---|---|---|
| 1 | 29-12-2026 | Asian-range-fade EURUSD | 2026 −0,133R | 2026 −0,504R | stoppen |
| 2 | 29-12-2026 | Williams-uitbraak XAUUSD | 2026 +0,036R (t 0,21) | 2026 −0,106R | stoppen |
| 3 | 29-12-2026 | Sessie-effect EURUSD, variant A | 2026 −0,188R | 2026 −0,245R | stoppen |
| 4 | 29-12-2026 | Sessie-effect EURUSD, variant B | 2026 −0,034R | 2026 −0,230R | stoppen |
| 5 | 31-12-2026 | Parabolic SAR 0,01/0,1 XAUUSD H1 | 2026 +0,108R (t 0,59), vooruit −0,57R | 2026 +0,279R (t 1,70), vooruit −0,22R | stoppen |
| 6 | 31-12-2026 | CCI-momentum 20/±100 XAUUSD H1 | 2026 +0,164R (t 0,80), vooruit −0,28R | 2026 +0,026R | stoppen (regel zonder filters: 2026 +0,200R, t 1,84) |
| 7 | 02-01-2027 | ATR-volatiliteitsuitbraak XAUUSD M15 | 2026 +0,216R (t 1,32), vooruit −0,24R | 2026 +0,283R (t 1,53), vooruit −0,07R | stoppen (zonder filters: vooruit −0,225R over 143 trades) |
| 8 | 02-01-2027 | Ronde 7.1 · order block H1 + FVG M15 (3 pairs) | 2026 −0,187R | 2026 −0,255R | stoppen (OB slechter dan losse FVG's) |
| 9 | 02-01-2027 | Ronde 7.2 · premium/discount H4 + FVG M15 (3 pairs) | 2026 +0,246R (t 1,67), vooruit +0,14R / 28 | 2026 +0,505R (t 2,88), vooruit +0,04R / 14 | REGIME-KANDIDAAT (zwakker) — broos, zie resultaat |
| 10 | 02-01-2027 | Ronde 7.3 · unicorn M15 (3 pairs) | 2026 −0,189R | 2026 −0,353R | stoppen |

Kans dat er bij toeval minstens één "kandidaat" tussen zit: bij 7 strategieën × 2 niveaus ongeveer 25–30%; na ronde 7
(10 strategieën × 2 niveaus) ongeveer 35%. Eén zwakke kandidaat is dus ongeveer wat toeval ook zou opleveren.
