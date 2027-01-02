"""ATR-uitbraak M15 (docs/spec_atr_uitbraak_v0.1.md) — met de hand uitgerekend."""
import numpy as np
import pandas as pd
import pytest

from katsu.atrbreak import h1_trend, signals


def test_signaal_drempel():
    idx = pd.date_range("2025-03-04 10:00", periods=4, freq="15min")
    b = pd.DataFrame({"open": [100, 100, 100.5, 103], "high": [101, 101, 103.5, 103.2],
                      "low": [99, 99.5, 100.4, 100.0], "close": [100, 100.5, 103.0, 100.2]}, index=idx)
    a15 = np.array([np.nan, 2.0, 2.0, 2.0])
    s = signals(b, a15)
    # candle 2: bullish, 103,0 ≥ 100,5 + 1,2 × 2 = 102,9 -> long · candle 3: bearish, 100,2 ≤ 103 − 2,4 = 100,6 -> short
    assert s.s.tolist() == [2, 3] and s.d.tolist() == [1, -1]


def test_net_onder_drempel_en_verkeerde_kleur():
    idx = pd.date_range("2025-03-04 10:00", periods=3, freq="15min")
    b = pd.DataFrame({"open": [100, 100, 103], "high": [101, 103, 103.5], "low": [99, 99.9, 102.8],
                      "close": [100, 102.3, 103.1]}, index=idx)
    # candle 1: 102,3 < 100 + 2,4 · candle 2: 103,1 − 102,3 = 0,8 te klein
    assert signals(b, np.array([np.nan, 2.0, 2.0])).empty


def test_h1_filter_alleen_gesloten_uren():
    idx = pd.date_range("2025-03-03 00:00", periods=4 * 60, freq="15min")
    c = np.r_[np.full(4 * 55, 100.0), np.full(4 * 5, 110.0)]          # 55 uur vlak, dan hoger
    b = pd.DataFrame({"open": c, "high": c, "low": c, "close": c}, index=idx)
    t = h1_trend(b)
    # candle 4·55 (eerste op 110, opent om 55:00) sluit om 55:15: laatst gesloten H1 = uur 54 (100) -> niet boven EMA
    assert t[4 * 55] == 0 or t[4 * 55] == 0 * 1
    # candle 4·56 − 1 sluit om 56:00: H1 van uur 55 (sluit 110) is dan net gesloten -> boven EMA
    assert t[4 * 56 - 1] == 1
    assert (t[:4 * 50] == 0).all()                                        # te weinig aanloop
