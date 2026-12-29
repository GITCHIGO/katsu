"""
Williams-volatiliteitsuitbraak op goud (docs/spec_williams_v0.1.md). Alleen onderzoek; raakt KATSU Live niet.
Dag = serverdag (17:00–17:00 NY = D1-candle van de broker). O = open van de eerste candle van de dag,
RG = high − low van de vorige serverdag met candles.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

K = 0.7
LAST_ENTRY = 23 * 60          # 16:00 NY = 23:00 server: laatste instap


def signals(bars: pd.DataFrame, mode: str = "williams") -> pd.DataFrame:
    """
    mode "williams": eerste M15-close > O + 0,7·RG (long) of < O − 0,7·RG (short).
    mode "gisteren": eerste M15-close > high van gisteren (long) of < low van gisteren (short) — de vergelijking.
    Instap op de open van de volgende candle van dezelfde serverdag, uiterlijk 23:00 server. Max 1 per dag.
    Geeft: dag, d, s (signaalcandle), e (instapcandle), O, RG, yh, yl, yc.
    """
    idx = bars.index
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    day = idx.normalize().values
    starts = np.r_[0, np.nonzero(day[1:] != day[:-1])[0] + 1]
    ends = np.r_[starts[1:], len(day)]
    mins = (idx.hour * 60 + idx.minute).to_numpy()
    rows = []
    for j in range(1, len(starts)):
        a, z = starts[j], ends[j]
        pa, pz = starts[j - 1], ends[j - 1]
        yh, yl, yc = h[pa:pz].max(), l[pa:pz].min(), c[pz - 1]
        RG, O = yh - yl, o[a]
        if RG <= 0:
            continue
        up, dn = (O + K * RG, O - K * RG) if mode == "williams" else (yh, yl)
        for k in range(a, z - 1):
            if mins[k + 1] > LAST_ENTRY:
                break
            if c[k] > up or c[k] < dn:
                rows.append((pd.Timestamp(day[a]), 1 if c[k] > up else -1, k, k + 1, O, RG, yh, yl, yc))
                break
    return pd.DataFrame(rows, columns=["dag", "d", "s", "e", "O", "RG", "yh", "yl", "yc"])
