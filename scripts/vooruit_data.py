"""
Bouwt de doorlopende M15-reeks "tot nu" per pair: de historische MT5-export (t/m 9 okt 2026) + de live-candles van
het VPS (katsu-data/bars, elk uur een venster van 60 dagen), opnieuw samengesteld uit de git-geschiedenis.
Controleert dat overlappende candles exact gelijk zijn en meldt het grootste gat.

Gebruik: python -m scripts.vooruit_data <katsu-data map> <map met *_M15_full.pkl>
"""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

PAIRS = ("EURUSD", "GBPUSD", "XAUUSD")
COLS = ["open", "high", "low", "close", "spread"]


def version(repo, commit, m):
    raw = subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:bars/{m}_M15.csv"]).decode()
    return pd.read_csv(io.StringIO(raw), parse_dates=["tijd_server"], index_col=0)[COLS]


def main(repo, m15_dir):
    repo, m15_dir = Path(repo), Path(m15_dir)
    commits = subprocess.check_output(["git", "-C", str(repo), "log", "--reverse", "--format=%h", "--",
                                       "bars/EURUSD_M15.csv"]).decode().split()
    pick = sorted(set(commits[::500] + [commits[-1]]), key=commits.index)      # vensters van 60 d overlappen ruim
    for m in PAIRS:
        live = None
        for c in pick:
            v = version(repo, c, m)
            if live is None:
                live = v
                continue
            ov = live.index.intersection(v.index)
            diff = (live.loc[ov, COLS[:4]] - v.loc[ov, COLS[:4]]).abs().max().max() if len(ov) else 0.0
            assert len(ov) > 0, f"{m}: geen overlap tussen live-vensters ({c})"
            assert diff < 1e-9, f"{m}: live-vensters verschillen ({diff})"
            live = pd.concat([live, v[~v.index.isin(live.index)]]).sort_index()
        hist = pd.read_pickle(m15_dir / f"{m}_M15_full.pkl")[COLS]
        ov = hist.index.intersection(live.index)
        diff = (hist.loc[ov, COLS[:4]] - live.loc[ov, COLS[:4]]).abs().max().max()
        assert diff < 1e-9, f"{m}: historisch en live verschillen op de overlap ({diff})"
        full = pd.concat([hist, live[live.index > hist.index.max()]]).sort_index()
        gap = full[full.index >= "2026-10-01"].index.to_series().diff().max()
        full.to_pickle(m15_dir / f"{m}_M15_tot_nu.pkl")
        print(f"{m}: live {live.index.min()} → {live.index.max()} · overlap {len(ov)} candles gelijk · "
              f"grootste gat sinds okt {gap}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
