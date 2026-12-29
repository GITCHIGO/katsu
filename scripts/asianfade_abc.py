"""
Asian-range-fade v0.1 opnieuw volgens de werkwijze van 29 dec 2026 (docs/onderzoek_werkwijze.md): zelfde trades
(scripts/asianfade_run.run), nu met de vooruit-periode tot de laatste candle en de 9 zoektochten C/A/B op EURUSD.

Gebruik: python -m scripts.asianfade_abc <map met *_M15_tot_nu.pkl> <rapport.md> [trades.csv]
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.zoek import period_of, run_abc, stats
from scripts.asianfade_run import MARKETS, SEARCH, run

SEED = 20261229
PERIODS = {0: ("2009-12-01", "2020-01-03", "2010-01-01", "2020-01-01"),
           1: ("2024-09-01", "2027-01-01", "2025-01-01", "2027-01-01")}


def main(m15_dir, out_md):
    rng = np.random.default_rng(SEED)
    rows = []
    for m in MARKETS:
        full = pd.read_pickle(Path(m15_dir) / f"{m}_M15_tot_nu.pkl")
        for per, (b0, b1, s0, s1) in PERIODS.items():
            bars = full[(full.index >= b0) & (full.index < b1)]
            rows += [r for r in run(bars, m, per, s0, s1, rng) if r["variant"] == "basis"]
    df = pd.DataFrame(rows)
    df["periode"] = period_of(df.fill_time).to_numpy()
    if len(sys.argv) > 3:
        df.to_csv(sys.argv[3], index=False)                 # trades incl. vooruit-periode
    last = pd.to_datetime(df.fill_time).max()
    L = ["# Asian-range-fade v0.1 · toets C/A/B (werkwijze 29 dec 2026)", "",
         f"Zelfde regels en trades als `docs/asian_fade_v0.1_resultaat.md`, nu met de vooruit-periode (10 okt – "
         f"{last:%d %b %Y}, live-candles van het VPS) en de 9 zoektochten. Zoeken alleen op EURUSD.", "",
         "## Zonder filters", "", "| pair | 2010–2019 | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|---|"]
    for m in MARKETS:
        cells = []
        for p in ("2010–2019", "2025", "2026", "vooruit"):
            s = stats(df[(df.markt == m) & (df.periode == p)])
            cells.append(f"{s['n']} · {s['m']:+.3f}R ({s['zb']:+.3f})" if s["n"] else "–")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    e = df[df.markt == "EURUSD"]
    tab, oordeel, det = run_abc(e, SEARCH)
    L += ["", "Per cel: trades · gem. R na kosten (tussen haakjes: gem. zonder de beste trade).", "", "## De 9 zoektochten (EURUSD)", ""] + tab
    c_best = [d for d in det if d["richting"] == "C"]
    L += ["", "## Wat opvalt", ""]
    for d in c_best:
        v = d["vooruit"]
        L.append(f"- C op ~{d['minn']}: 2025 {d['zoek']['m']:+.3f}R → 2026 {d['controle']['m']:+.3f}R "
                 f"({d['controle']['n']} trades) → vooruit {v['m']:+.3f}R ({v['n']} trades; zonder beste {v['zb']:+.3f}R).")
    L.append("- De vooruit-periode zonder filters (EURUSD +1,02R) komt uit één trade met een SL van 1,3 pips die "
             "+66,8R opleverde; zonder de 3 beste trades is het −0,74R. Zonder minimum-SL kan één trade met een "
             "piepkleine SL het gemiddelde in R volledig vertekenen.")
    L += ["", f"## Oordeel: **{oordeel.upper()}**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:3])
