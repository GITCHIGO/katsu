"""Fade van de Asian range (docs/spec_asian_fade_v0.1.md) — met de hand uitgerekend."""
import numpy as np
import pandas as pd
import pytest

from katsu.asianfade import london, signals


def day_bars(server_day="2025-01-15", ar=(1.1000, 1.1020), session=None):
    """Servertijd = Londen + 2 u in januari. AR: 28 candles 00:00–06:45 Londen tussen ar[0] en ar[1]."""
    t0 = pd.Timestamp(server_day) + pd.Timedelta(hours=2)          # 00:00 Londen
    rows, idx = [], []
    for i in range(28):
        idx.append(t0 + pd.Timedelta(minutes=15 * i)); rows.append((1.1010, ar[1], ar[0], 1.1010))
    for i, r in enumerate(session):
        idx.append(t0 + pd.Timedelta(hours=7, minutes=15 * i)); rows.append(r)
    # vul aan tot 16:15 Londen met vlakke candles
    while idx[-1] < t0 + pd.Timedelta(hours=16, minutes=15):
        idx.append(idx[-1] + pd.Timedelta(minutes=15)); rows.append((1.1010, 1.1012, 1.1008, 1.1010))
    return pd.DataFrame(rows, index=pd.DatetimeIndex(idx), columns=["open", "high", "low", "close"]).assign(spread=0)


def test_londen_tijd_zomer_en_winter():
    t = pd.DatetimeIndex(["2025-01-10 09:00", "2025-07-01 09:00", "2025-03-10 09:00", "2025-10-27 09:00"])
    assert london(t).strftime("%H:%M").tolist() == ["07:00", "07:00", "06:00", "06:00"]   # mrt/okt: 3 u verschil


def test_short_fade_wick_uitbraak():
    s = [(1.1015, 1.1030, 1.1012, 1.1025),     # 07:00 uitbraak (high 1,1030 > 1,1020), sluit erboven
         (1.1025, 1.1035, 1.1015, 1.1018)]     # 07:15 sluit terug onder 1,1020 -> signaal
    sig = signals(day_bars(session=s))
    assert len(sig) == 1
    r = sig.iloc[0]
    assert r.d == -1 and r.b == 28 and r.s == 29 and r.e == 30
    assert r.anchor == pytest.approx(1.1035) and r.arh == pytest.approx(1.1020)


def test_signaal_op_de_uitbraakcandle_zelf():
    s = [(1.1015, 1.1030, 1.1012, 1.1015)]    # wick erboven, sluit erbinnen
    r = signals(day_bars(session=s)).iloc[0]
    assert r.b == 28 and r.s == 28 and r.anchor == pytest.approx(1.1030)


def test_close_variant_vraagt_close_boven():
    s = [(1.1015, 1.1030, 1.1012, 1.1015),     # alleen wick -> geen close-uitbraak
         (1.1015, 1.1032, 1.1014, 1.1025),     # close-uitbraak
         (1.1025, 1.1028, 1.1010, 1.1012)]     # terug binnen -> signaal
    r = signals(day_bars(session=s), close_breakout=True).iloc[0]
    assert r.b == 29 and r.s == 30 and r.anchor == pytest.approx(1.1032)


def test_andere_kant_eerst_geen_trade():
    s = [(1.1015, 1.1030, 1.1012, 1.1025),     # uitbraak boven
         (1.1025, 1.1026, 1.0995, 1.1000)]     # breekt AR-low (1,1000) vóór een close terug binnen... close 1,1000 < high
    assert signals(day_bars(session=s)).empty


def test_beide_kanten_in_een_candle():
    assert signals(day_bars(session=[(1.1010, 1.1030, 1.0990, 1.1010)])).empty


def test_long_spiegel():
    s = [(1.1005, 1.1008, 1.0990, 1.0995),     # uitbraak onder 1,1000
         (1.0995, 1.1006, 1.0988, 1.1004)]     # sluit terug boven -> long
    r = signals(day_bars(session=s)).iloc[0]
    assert r.d == 1 and r.anchor == pytest.approx(1.0988)


def test_te_laat_geen_trade():
    flat = [(1.1010, 1.1012, 1.1008, 1.1010)] * 31                    # 07:00 t/m 14:30 niets
    s = flat + [(1.1015, 1.1030, 1.1012, 1.1025),                       # 14:45 uitbraak
                (1.1025, 1.1028, 1.1010, 1.1012)]                       # 15:00 terug binnen: te laat
    assert signals(day_bars(session=s)).empty
