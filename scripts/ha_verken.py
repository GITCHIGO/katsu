"""
Verkenningsraster H-A (Donchian) voor de testpagina. GEEN besluit: alleen om mee te spelen (besluit Gitchi 27 dec 2026).
Zelfde motor als H-A v0.1 (katsu/donchian.py). 2020–2024 wordt meteen weggegooid.

Gebruik: python -m scripts.ha_verken <map met *_M15_full.pkl> <uit.json>
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd

from katsu.donchian import apply_correlation, simulate_pair
from scripts.ha_test import INS, PERIODS, load

ENTRY = (10, 20, 30, 40, 55)
EXIT = (5, 10, 20)
SL = (1.5, 2.0, 3.0)
MK = {m: i for i, m in enumerate(INS)}


def main(m15_dir, out):
    bars = load(Path(m15_dir))
    res = {}
    for e, x, sl in itertools.product(ENTRY, EXIT, SL):
        rows = []
        for pi, (p, (a, z)) in enumerate(PERIODS.items()):
            trs = []
            for m, ins in INS.items():
                trs += simulate_pair(bars[m][a:z], ins, m, entry_n=e, exit_n=x, sl_atr=sl)
            apply_correlation(trs)
            for t in trs:
                rows.append([pi, MK[t.markt], int((t.exit_time.normalize() - pd.Timestamp("1970-01-01")).days),
                             round(t.r_na, 4), round(t.r_voor_swap, 4), t.gewicht])
        res[f"{e}-{x}-{sl:g}"] = rows
        print(e, x, sl, len(rows), flush=True)
    Path(out).write_text(json.dumps({"entry": ENTRY, "exit": EXIT, "sl": SL, "combos": res}, separators=(",", ":")))


if __name__ == "__main__":
    main(*sys.argv[1:3])
