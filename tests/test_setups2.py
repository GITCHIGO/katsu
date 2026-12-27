"""Verkenningsdashboard 2 (docs/spec_verkenning_rg_ts.md) — signalen, met de hand uitgerekend."""
import numpy as np
import pandas as pd
import pytest

from katsu.setups2 import round_signals, touches_today, turtle_fill, turtle_signals


def m15(rows, start="2025-03-03 00:00"):
    idx = pd.date_range(start, periods=len(rows), freq="15min")
    return pd.DataFrame(rows, index=idx, columns=["open", "high", "low", "close"]).assign(spread=0)


# ---------------- #1 ronde getallen (stap 0,005) ----------------

def test_long_afwijzing():
    b = m15([(1.1030, 1.1040, 1.1020, 1.1025),     # vorige close 1,1025 > 1,1000
             (1.1025, 1.1030, 1.0995, 1.1010)])    # low 1,0995 ≤ 1,1000, close 1,1010 > 1,1000
    s = round_signals(b, 0.005)
    assert s[["i", "d"]].values.tolist() == [[1, 1]] and s.level[0] == pytest.approx(1.1000)


def test_short_afwijzing_goud():
    b = m15([(2005, 2008, 2002, 2006), (2006, 2011, 2004, 2007)], start="2025-03-03 08:00")
    s = round_signals(b, 10.0)                         # high 2011 ≥ 2010, close 2007 < 2010, vorige close 2006 < 2010
    assert s[["i", "d"]].values.tolist() == [[1, -1]] and s.level[0] == pytest.approx(2010)


def test_geen_signaal_als_close_niet_terug():
    b = m15([(1.1030, 1.1040, 1.1020, 1.1025), (1.1025, 1.1030, 1.0990, 1.0995)])   # sluit onder 1,1000
    assert round_signals(b, 0.005).query("d == 1").empty


def test_close_precies_op_niveau_telt_niet():
    b = m15([(1.1030, 1.1040, 1.1020, 1.1025), (1.1025, 1.1030, 1.0990, 1.1000)])
    s = round_signals(b, 0.005)
    assert s.query("d == 1").empty                     # close = R is niet "boven"


def test_dichtste_niveau_bij_de_close():
    # vorige close 1,1060; candle zakt tot 1,0990 en sluit 1,1055: 1,1050 en 1,1000 voldoen, 1,1050 telt
    b = m15([(1.1060, 1.1065, 1.1055, 1.1060), (1.1060, 1.1062, 1.0990, 1.1055)])
    s = round_signals(b, 0.005).query("d == 1")
    assert s.level.tolist() == [pytest.approx(1.1050)]


def test_aanrakingen_vandaag():
    b = m15([(1.1010, 1.1012, 1.0998, 1.1005),     # raakt 1,1000
             (1.1005, 1.1020, 1.1003, 1.1015),     # raakt niet
             (1.1015, 1.1018, 1.0997, 1.1012)])    # raakt (signaalcandle zelf telt niet)
    assert touches_today(b, np.array([2]), np.array([1.1000])).tolist() == [1]


# ---------------- #2 Turtle Soup ----------------

def _h1_series(lows_highs, extra):
    """Bouwt M15 uit H1-candles: elke H1 = 4 gelijke M15-candles; daarna `extra` M15-candles voor de signaal-H1."""
    rows = []
    for lo, hi in lows_highs:
        mid = (lo + hi) / 2
        rows += [(mid, hi, lo, mid)] * 4
    return m15(rows + extra)


def test_turtle_long_signaal_en_vulling():
    # 20 H1-candles: low 1,1000 op H1-candle 5 (15 candles oud), verder lows 1,1010, highs 1,1050
    lh = [(1.1010, 1.1050)] * 20
    lh[5] = (1.1000, 1.1050)
    extra = [(1.1012, 1.1015, 1.0995, 1.0997),     # doorbraak onder 1,1000 (M15 #80)
             (1.0997, 1.0999, 1.0990, 1.0998),     # dieper, nog geen 1,1001
             (1.0998, 1.1004, 1.0996, 1.1003),     # high 1,1004 ≥ stop 1,1001 -> vulling (#82)
             (1.1003, 1.1006, 1.1001, 1.1005)]
    b = _h1_series(lh, extra)
    s = turtle_signals(b)
    lng = s[s.d == 1]
    assert len(lng) == 1
    r = lng.iloc[0]
    assert r.level == pytest.approx(1.1000) and r.age == 15 and r.b == 80 and r.e == 84
    f = turtle_fill(b.high.to_numpy(), b.low.to_numpy(), np.zeros(len(b)), 1, r.level, 0.0001, int(r.b), int(r.e))
    j, stop, anchor = f
    assert j == 82 and stop == pytest.approx(1.1001) and anchor == pytest.approx(1.0990)


def test_turtle_niveau_te_jong():
    lh = [(1.1010, 1.1050)] * 20
    lh[17] = (1.1000, 1.1050)                          # 3 candles oud -> geen long
    b = _h1_series(lh, [(1.1012, 1.1015, 1.0995, 1.0997)] * 4)
    assert turtle_signals(b).query("d == 1").empty


def test_turtle_geen_vulling_in_doorbraakcandle_en_na_het_uur():
    lh = [(1.1010, 1.1050)] * 20
    lh[5] = (1.1000, 1.1050)
    extra = [(1.1012, 1.1015, 1.0995, 1.1008),     # doorbraak én high boven 1,1001 in dezelfde candle: telt niet
             (1.1000, 1.1000, 1.0990, 1.0992), (1.0992, 1.0995, 1.0985, 1.0990), (1.0990, 1.0994, 1.0988, 1.0991),
             (1.0991, 1.1010, 1.0990, 1.1008)]     # volgende uur: te laat
    b = _h1_series(lh, extra)
    r = turtle_signals(b).query("d == 1").iloc[0]
    assert turtle_fill(b.high.to_numpy(), b.low.to_numpy(), np.zeros(len(b)), 1, r.level, 0.0001,
                       int(r.b), int(r.e)) is None


def test_turtle_short_met_spread():
    lh = [(1.1000, 1.1040)] * 20
    lh[8] = (1.1000, 1.1050)                           # hoogste high 1,1050, 12 oud
    extra = [(1.1045, 1.1055, 1.1040, 1.1052),     # doorbraak boven 1,1050
             (1.1052, 1.1058, 1.1047, 1.1048),     # BID-low 1,1047 ≤ stop 1,1049 -> vulling
             (1.1048, 1.1049, 1.1040, 1.1042), (1.1042, 1.1045, 1.1040, 1.1041)]
    b = _h1_series(lh, extra)
    r = turtle_signals(b).query("d == -1").iloc[0]
    assert r.level == pytest.approx(1.1050) and r.age == 12
    j, stop, anchor = turtle_fill(b.high.to_numpy(), b.low.to_numpy(), np.full(len(b), 0.0002), -1, r.level, 0.0001,
                                  int(r.b), int(r.e))
    assert j == 81 and stop == pytest.approx(1.1049) and anchor == pytest.approx(1.1058)
