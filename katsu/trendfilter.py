"""
H-C v0.1 (docs/spec_h-c_v0.1.md): 60-daags trendfilter op afgesloten D1-sloten. Alleen onderzoek.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

LOOKBACK = 60


def d1_closes(bars: pd.DataFrame) -> pd.Series:
    """Slot per servertijd-dag (laatste candle van die dag)."""
    return bars["close"].groupby(bars.index.normalize()).last()


def trend_state(t_sig, richting, closes: pd.Series, n: int = LOOKBACK) -> pd.DataFrame:
    """
    Per signaal: 'mee' / 'tegen' / 'gelijk' / 'onbekend' (te weinig dagen), plus de gebruikte dagen en sloten.
    Alleen dagen strikt vóór de signaaldag tellen: D−1 = laatste afgesloten dag, D−61 = n handelsdagen eerder.
    """
    t = pd.DatetimeIndex(pd.to_datetime(t_sig))
    days = closes.index.values
    vals = closes.to_numpy(float)
    pos = np.searchsorted(days, t.normalize().values, side="left")      # eerste dag >= D
    i1, i0 = pos - 1, pos - 1 - n
    ok = i0 >= 0
    c1 = np.where(ok, vals[np.clip(i1, 0, None)], np.nan)
    c0 = np.where(ok, vals[np.clip(i0, 0, None)], np.nan)
    long = np.asarray(pd.Series(richting).str.lower().eq("long"))
    up, down = c1 > c0, c1 < c0
    state = np.where(~ok, "onbekend", np.where(c1 == c0, "gelijk",
                     np.where((long & up) | (~long & down), "mee", "tegen")))
    return pd.DataFrame({"trend60": state, "dag_d1": np.where(ok, days[np.clip(i1, 0, None)], np.datetime64("NaT", "ns")),
                         "dag_d61": np.where(ok, days[np.clip(i0, 0, None)], np.datetime64("NaT", "ns")),
                         "close_d1": c1, "close_d61": c0})


def welch_t(a, b) -> float:
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return float("nan")
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float((a.mean() - b.mean()) / se) if se > 0 else float("nan")
