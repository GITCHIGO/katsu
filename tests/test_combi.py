"""Combinatie-check: handberekende scenario's voor ordertype, nieuwe uitstap en context (D1-trend, volatiliteit)."""
import numpy as np
import pandas as pd
import pytest

from katsu.combi import PairData, context, order_kind, reexit, reexit_one, variants
from tests.test_ronde7 import FLAT, bars_from


def test_raster_per_soort():
    assert len(variants("bracket")) == 11 and len(variants("tijd")) == 11
    assert [v[1] for v in variants("signaal_sl")] == [None, 1.0, 1.0, 1.0, 1.0]       # H-A/H-D: SL blijft 1×
    assert variants("geen") == [("origineel", None, None)]


def test_ordertype_uit_de_vulprijs():
    P = PairData(bars_from([FLAT] * 10), "XAUUSD")        # open 100, spread 0,10, slippage 0,25
    assert order_kind(P, 1, 1, 100.35) == ("market", None)           # 100 + 0,10 + 0,25
    assert order_kind(P, 1, 1, 99.90) == ("limit", 99.90)            # beter dan de ASK-open
    assert order_kind(P, 1, 1, 100.80) == ("stop", pytest.approx(100.55))
    assert order_kind(P, 1, -1, 99.75) == ("market", None)           # 100 − 0,25
    assert order_kind(P, 1, -1, 100.40) == ("limit", 100.40)
    assert order_kind(P, 1, -1, 99.20) == ("stop", pytest.approx(99.45))


def test_nieuwe_uitstap_tp_en_tijdslimiet():
    rows = [FLAT] * 20
    rows[6] = (100, 102.40, 99.9, 102)                    # raakt TP 102,35 (SL 1×, TP 2R), niet 103,35 (SL 1,5×)
    P = PairData(bars_from(rows), "XAUUSD")
    cap = P.idx[12]
    r, why, et, risk = reexit_one(P, 1, 1, 100.35, 1.0, cap, 1.0, 2.0)
    assert why == "TP" and risk == pytest.approx(1.0) and r == pytest.approx(2.0 - 0.08)
    r, why, et, risk = reexit_one(P, 1, 1, 100.35, 1.0, cap, 1.5, 2.0)
    # geen SL/TP geraakt → sluiten op de close van de laatste candle vóór de limiet (index 11): BID 100 − slippage
    assert why == "MAX_DUUR" and et == P.idx[11] and risk == pytest.approx(1.5)
    assert r == pytest.approx((100 - 0.25 - 100.35) / 1.5 - 0.08 / 1.5)


def test_terugrekenen_naar_oorspronkelijke_R():
    rows = [FLAT] * 20
    P = PairData(bars_from(rows), "XAUUSD")
    g = pd.DataFrame({"fill_time": [str(P.idx[1])], "d": [1], "fill_px": [100.35], "R0": [2.0], "cap": [P.idx[5]]})
    r, why, _ = reexit(P, g, 1000.0, None, scale_back=True)      # SL en TP ver weg = alleen de tijdsuitstap
    assert why == ["MAX_DUUR"] and r[0] == pytest.approx((99.75 - 100.35 - 0.08) / 2.0)


def _trend_bars(step):
    """170 handelsdagen, elke dag 96 candles; prijs stijgt (of daalt) met `step` per dag, vaste dagrange."""
    days = pd.bdate_range("2024-01-01", periods=170)
    idx, rows = [], []
    for k, d in enumerate(days):
        base = 100 + step * k
        for j in range(96):
            idx.append(d + pd.Timedelta(minutes=15 * j)); rows.append((base, base + 0.5, base - 0.5, base))
    b = pd.DataFrame(rows, index=pd.DatetimeIndex(idx), columns=["open", "high", "low", "close"]); b["spread"] = 10.0
    return b


def test_context_d1_trend_en_volatiliteit():
    P = PairData(_trend_bars(1.0), "XAUUSD")             # +1 per dag, ATR D1 ≈ 1 → ver boven SMA50 (> 0,5 ATR)
    i = np.array([len(P.idx) - 1])
    assert context(P, i, np.array([1])) == (np.array(["mee"]), np.array(["normaal"]))
    assert context(P, i, np.array([-1]))[0][0] == "tegen"
    P = PairData(_trend_bars(0.0), "XAUUSD")             # vlak → neutraal
    assert context(P, np.array([len(P.idx) - 1]), np.array([1]))[0][0] == "neutraal"
