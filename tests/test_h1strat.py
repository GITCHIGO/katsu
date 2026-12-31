"""PSAR en CCI op H1 (docs/spec_psar_v0.1.md, docs/spec_cci_v0.1.md) — met de hand uitgerekend."""
import numpy as np
import pandas as pd
import pytest

from katsu.execution import M1, Instrument
from katsu.h1strat import cci, h1, leg, psar, swap_nights


def test_psar_stappen_met_de_hand():
    # stijgend: c[1] ≥ c[0] -> long, SAR start op low[0] = 9, EP = high[1] = 12, af 0,01
    h = np.array([10, 12, 13, 14, 14.5, 9.0]); l = np.array([9, 10, 11, 12, 13, 8.0]); c = np.array([9.5, 11, 12.5, 13.5, 14, 8.5])
    sar, trend, flip = psar(h, l, c, 0.01, 0.01, 0.1)
    # t=2: 9 + 0,01 × (12 − 9) = 9,03; max is min(9,03, l1=10, l0=9) = 9,0
    assert sar[2] == pytest.approx(9.0)
    # t=2: high 13 > EP 12 -> EP 13, af 0,02 · t=3: 9 + 0,02 × (13 − 9) = 9,08 -> min(9,08, 11, 10) = 9,08
    assert sar[3] == pytest.approx(9.08)
    # t=5: close 8,5 < SAR -> flip naar short
    assert flip[5] and trend[5] == -1 and not flip[2:5].any()


def test_psar_touch_variant_keert_eerder():
    h = np.array([10, 12, 13, 14, 14.5, 14.2]); l = np.array([9, 10, 11, 12, 13, 9.1]); c = np.array([9.5, 11, 12.5, 13.5, 14, 14.0])
    _, _, f_close = psar(h, l, c, mode="close")
    _, _, f_touch = psar(h, l, c, mode="touch", buf=np.zeros(6))
    assert not f_close[5] and f_touch[5]          # low raakt de SAR, close blijft erboven


def test_cci_met_de_hand():
    # 20 candles met TP = 1..20: SMA = 10,5, gem. afwijking = 5, CCI = (20 − 10,5) / (0,015 × 5) = 126,67
    tp = np.arange(1, 21, dtype=float)
    out = cci(tp, tp, tp, 20)
    assert np.isnan(out[18]) and out[19] == pytest.approx(9.5 / 0.075)


def test_swap_driedubbel_woensdag():
    d = lambda s: int(np.datetime64(s, "D").astype(np.int64))
    assert swap_nights(d("2025-03-03"), d("2025-03-04")) == 1      # ma -> di
    assert swap_nights(d("2025-03-05"), d("2025-03-06")) == 3      # wo -> do: driedubbel
    assert swap_nights(d("2025-03-07"), d("2025-03-10")) == 1      # vr -> ma: alleen vrijdag
    assert swap_nights(d("2025-03-03"), d("2025-03-10")) == 7      # hele week: 1+1+3+1+1


def test_h1_opbouw_en_leg():
    idx = pd.date_range("2025-03-04 10:00", periods=12, freq="15min")
    p = 100 + 0.5 * np.arange(12)
    b = pd.DataFrame({"open": p, "high": p + 0.3, "low": p - 0.3, "close": p + 0.1, "spread": 0}, index=idx)
    hb, k = h1(b)
    assert len(hb) == 3 and k.tolist() == [0, 4, 8] and hb.high.iat[0] == pytest.approx(101.8)
    ins = Instrument("G", tick=0.01, point=0.01, min_spread=0.10, slip=0.05, commission=0.08, swap=0.40, rollover_min_spread=0.0)
    d = M1(b, ins)
    t = leg(d, ins, 4, 8, long=False, r_unit=2.0)                   # short 11:00 -> 12:00
    assert t["fill"] == pytest.approx(102 - 0.05) and t["exit"] == pytest.approx(104 + 0.10 + 0.05)
    assert t["r"] == pytest.approx((101.95 - 104.15 - 0.08) / 2.0) and t["nachten"] == 0
