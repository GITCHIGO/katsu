"""H-C v0.1 (docs/spec_h-c_v0.1.md) — trendfilter, met de hand uitgerekend."""
import numpy as np
import pandas as pd
import pytest

from katsu.trendfilter import d1_closes, trend_state, welch_t


def closes(vals):
    return pd.Series(vals, index=pd.date_range("2024-01-01", periods=len(vals), freq="D"), dtype=float)


def test_d1_slot_is_laatste_candle_van_de_dag():
    idx = pd.DatetimeIndex(["2024-01-01 00:00", "2024-01-01 23:45", "2024-01-02 10:00"])
    b = pd.DataFrame({"close": [1.0, 2.0, 3.0]}, index=idx)
    assert d1_closes(b).tolist() == [2.0, 3.0]


def test_mee_tegen_gelijk_met_n3():
    c = closes([10, 11, 12, 13, 14])          # dagen 1..5 jan
    # signaal op 5 jan: D−1 = 4 jan (13), D−4 = 1 jan (10) -> stijgend
    s = trend_state(["2024-01-05 10:00", "2024-01-05 10:00"], ["long", "short"], c, n=3)
    assert s.trend60.tolist() == ["mee", "tegen"]
    assert s.close_d1.tolist() == [13, 13] and s.close_d61.tolist() == [10, 10]
    assert pd.Timestamp(s.dag_d1[0]) == pd.Timestamp("2024-01-04")
    g = trend_state(["2024-01-05 10:00"], ["long"], closes([10, 11, 12, 10, 99]), n=3)
    assert g.trend60.tolist() == ["gelijk"]     # 10 == 10; het slot van 5 jan (99) telt nooit mee


def test_geen_vooruitkijken_lopende_dag():
    c = closes([10, 11, 12, 13, 1])           # 5 jan zakt hard, maar die dag loopt nog
    s = trend_state(["2024-01-05 23:45"], ["short"], c, n=3)
    assert s.trend60[0] == "tegen" and s.close_d1[0] == 13


def test_signaal_na_weekend_gebruikt_laatste_handelsdag():
    c = pd.Series([10, 11, 12, 13], index=pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"]))
    s = trend_state(["2024-01-08 01:00"], ["short"], c, n=2)        # maandag: D−1 = vrijdag 5 jan, D−3 = 3 jan
    assert s.close_d1[0] == 13 and s.close_d61[0] == 11 and s.trend60[0] == "tegen"


def test_te_weinig_dagen_onbekend():
    s = trend_state(["2024-01-03 10:00"], ["long"], closes([10, 11, 12]), n=3)
    assert s.trend60[0] == "onbekend"


def test_welch_t():
    assert welch_t([1, 2, 3], [1, 2, 3]) == pytest.approx(0.0)
    # gemiddelden 2 en 0, var 1 en 1, n 3 en 3: t = 2 / sqrt(1/3 + 1/3)
    assert welch_t([1, 2, 3], [-1, 0, 1]) == pytest.approx(2 / np.sqrt(2 / 3))
