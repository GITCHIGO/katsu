"""Williams-uitbraak en klok-trades (docs/spec_williams_v0.1.md, docs/spec_sessie_effect_v0.1.md)."""
import numpy as np
import pandas as pd
import pytest

from katsu.execution import M1, Instrument
from katsu.klok import trade
from katsu.williams import signals
from katsu.zoek import stats

INS = Instrument("TEST", tick=0.01, point=0.01, min_spread=0.10, slip=0.05, commission=0.02, swap=0.40,
                 rollover_min_spread=0.0)


def two_days(day2):
    """Dag 1 (2025-03-03): high 102, low 98 -> RG = 4. Dag 2 = lijst candles vanaf 01:00 server."""
    i1 = pd.date_range("2025-03-03 01:00", periods=4, freq="15min")
    r1 = [(100, 102, 98, 100)] * 4
    i2 = pd.date_range("2025-03-04 01:00", periods=len(day2), freq="15min")
    df = pd.DataFrame(r1 + day2, index=i1.append(i2), columns=["open", "high", "low", "close"])
    return df.assign(spread=0)


def test_williams_long_drempel():
    # O = 100,0 · drempel long 100 + 0,7 × 4 = 102,8
    b = two_days([(100, 101, 99.5, 100.5), (100.5, 103.2, 100.4, 102.9), (102.9, 103.5, 102.5, 103)])
    s = signals(b)
    assert len(s) == 1 and s.d[0] == 1 and s.s[0] == 5 and s.e[0] == 6
    assert s.RG[0] == pytest.approx(4.0) and s.O[0] == pytest.approx(100.0)


def test_williams_close_moet_drempel_halen():
    b = two_days([(100, 103.5, 99.5, 102.7), (102.7, 102.8, 102, 102.5)])       # wick erover, close niet
    assert signals(b).empty


def test_williams_short_en_maar_een_per_dag():
    b = two_days([(100, 100.2, 97, 97.1), (97.1, 97.2, 96, 96.5), (96.5, 104, 96, 103.5)])
    s = signals(b)
    assert s.d.tolist() == [-1] and s.s[0] == 4                                  # 97,1 < 97,2 (= 100 − 2,8)


def test_williams_geen_instap_na_2300():
    rows = [(100, 100.5, 99.5, 100)] * 87 + [(100, 103.5, 100, 103.2), (103.2, 103.4, 103, 103.1)]
    b = two_days(rows)                                                            # signaal 22:45 -> instap 23:00 mag
    s = signals(b)
    assert len(s) == 1 and b.index[s.e[0]] == pd.Timestamp("2025-03-04 23:00")
    rows2 = [(100, 100.5, 99.5, 100)] * 88 + [(100, 103.5, 100, 103.2), (103.2, 103.4, 103, 103.1)]
    assert signals(two_days(rows2)).empty                                         # signaal 23:00 -> instap 23:15: te laat


def test_vergelijking_gisteren():
    b = two_days([(100, 102.3, 99.5, 102.1), (102.1, 103.2, 102, 103)])           # close 102,1 > high gisteren 102
    s = signals(b, mode="gisteren")
    assert s.d[0] == 1 and s.s[0] == 4


def _flat(n=40, start="2025-03-04 10:00", price=1.1000, step=0.0):
    idx = pd.date_range(start, periods=n, freq="15min")
    p = price + step * np.arange(n)
    return pd.DataFrame({"open": p, "high": p + 0.0005, "low": p - 0.0005, "close": p, "spread": 0}, index=idx)


FX = Instrument("FX", tick=0.00001, point=0.00001, min_spread=0.00010, slip=0.00002, commission=0.00007,
                swap=0.00005, rollover_min_spread=0.0)


def test_klok_short_tijd():
    b = _flat(step=-0.0001)                                                       # daalt 1 pip per candle
    d = M1(b, FX)
    t = trade(d, FX, 0, 32, r_unit=0.0040, long=False)                            # 8 uur short
    assert t["fill"] == pytest.approx(1.1000 - 0.00002)
    assert t["exit"] == pytest.approx(1.1000 - 0.0032 + 0.00010 + 0.00002)
    assert t["r"] == pytest.approx((t["fill"] - t["exit"] - 0.00007) / 0.0040)
    assert t["r_free"] == pytest.approx(0.8)


def test_klok_long_sl_en_swap():
    b = _flat(n=60, start="2025-03-04 20:00")                                     # loopt over middernacht
    b.iloc[30, b.columns.get_loc("low")] = 1.0950
    d = M1(b, FX)
    t = trade(d, FX, 0, 50, r_unit=0.0020, long=True, sl_mult=1.0)
    assert t["reden"] == "SL" and t["exit"] == pytest.approx(1.1000 + 0.0001 + 0.00002 - 0.0020 - 0.00002)
    assert t["nachten"] == 1 and t["r"] == pytest.approx(t["r_bruto"] - (0.00007 + 0.00005) / 0.0020)


def test_zonder_3_beste():
    df = pd.DataFrame({"r": [10, 5, 3, -1, -1, 0], "fill": [0, 1, 2, 3, 4, 5]})
    s = stats(df)
    assert s["zb3"] == pytest.approx(-2 / 3) and s["zb"] == pytest.approx(6 / 5)
