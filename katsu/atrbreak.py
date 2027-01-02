"""
ATR-volatiliteitsuitbraak M15 (docs/spec_atr_uitbraak_v0.1.md). Alleen onderzoek; raakt KATSU Live niet.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

K = 1.2


def h1_trend(bars: pd.DataFrame, span: int = 50) -> np.ndarray:
    """
    Per M15-candle i: +1 als de laatst GESLOTEN H1-candle (op het moment dat candle i sluit) boven EMA(50) H1 sloot,
    −1 als eronder, 0 als onbekend. H1 uit M15 (servertijd).
    """
    hb = bars["close"].resample("1h", label="left", closed="left").last().dropna()
    ema = hb.ewm(span=span, adjust=False).mean()
    side = np.sign((hb - ema).to_numpy())
    side[:span] = 0                                                  # te weinig aanloop
    end = (hb.index + pd.Timedelta("1h")).values                     # sluitmoment van elke H1-candle
    close_i = (bars.index + pd.Timedelta("15min")).values            # sluitmoment van elke M15-candle
    j = np.searchsorted(end, close_i, side="right") - 1              # laatste H1 die gesloten is
    out = np.zeros(len(bars), int)
    ok = j >= 0
    out[ok] = side[j[ok]]
    return out


def signals(bars: pd.DataFrame, a15: np.ndarray) -> pd.DataFrame:
    """Long: close > open én close ≥ vorige close + 1,2 × ATR(14) M15. Short gespiegeld. Geeft s (index) en d."""
    o, c = bars["open"].to_numpy(float), bars["close"].to_numpy(float)
    pc = np.r_[np.nan, c[:-1]]
    lng = (c > o) & (c >= pc + K * a15)
    sht = (c < o) & (c <= pc - K * a15)
    s = np.nonzero(lng | sht)[0]
    return pd.DataFrame({"s": s, "d": np.where(lng[s], 1, -1)})
