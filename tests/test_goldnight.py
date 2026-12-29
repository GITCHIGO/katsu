"""Goud overnacht (docs/spec_goud_nacht_v0.1.md) — met de hand uitgerekend."""
import numpy as np
import pandas as pd
import pytest

from katsu.execution import M1, Instrument
from katsu.goldnight import atr_before, d1_atr, trade, windows

INS = Instrument("TEST", tick=0.01, point=0.01, min_spread=0.10, slip=0.25, commission=0.08, swap=0.40,
                 rollover_min_spread=0.50)


def bars(start, end, price=100.0, step=0.0):
    idx = pd.date_range(start, end, freq="15min")
    idx = idx[(idx.hour >= 1)]                         # goud: elke serverdag 01:00–23:45
    p = price + step * np.arange(len(idx))
    return pd.DataFrame({"open": p, "high": p + 0.5, "low": p - 0.5, "close": p, "spread": 0}, index=idx)


def test_vensters_ny_naar_server():
    # NY maandag 2025-03-03 18:00 = server dinsdag 01:00; uit 03:00 NY = server 10:00
    b = bars("2025-03-03 01:00", "2025-03-08 23:45")
    w = windows(b)
    assert [d.strftime("%a") for d in w.ny_datum] == ["Mon", "Tue", "Wed", "Thu"]   # vrijdagavond: geen
    assert b.index[w.k0[0]] == pd.Timestamp("2025-03-04 01:00")
    assert b.index[w.k1[0]] == pd.Timestamp("2025-03-04 10:00")


def test_feestdag_geen_trade():
    b = bars("2025-03-03 01:00", "2025-03-08 23:45")
    b = b[b.index.normalize() != pd.Timestamp("2025-03-05")]     # server woensdag dicht -> NY dinsdagavond weg
    w = windows(b)
    assert [d.strftime("%a") for d in w.ny_datum] == ["Mon", "Wed", "Thu"]


def test_variant_1815():
    b = bars("2025-03-03 01:00", "2025-03-05 23:45")
    w = windows(b, start_ny="18:15", hold_h=8.75)
    assert b.index[w.k0[0]] == pd.Timestamp("2025-03-04 01:15") and b.index[w.k1[0]] == pd.Timestamp("2025-03-04 10:00")


def test_trade_prijzen_en_kosten():
    b = bars("2025-03-03 01:00", "2025-03-05 23:45", step=0.1)
    w = windows(b)
    k0, k1 = int(w.k0[0]), int(w.k1[0])
    d = M1(b, INS)
    t = trade(d, INS, k0, k1, r_unit=10.0)
    # instap om 01:00: rollover-venster -> spread max(2 × 0,10; 0,50) = 0,50; + slip 0,25
    assert t["fill"] == pytest.approx(b.open.iat[k0] + 0.50 + 0.25)
    assert t["exit"] == pytest.approx(b.open.iat[k1] - 0.25)                    # 10:00: BID-open − slip
    assert t["nachten"] == 0 and t["swap_r"] == 0.0
    move = b.open.iat[k1] - b.open.iat[k0]                                      # 36 candles × 0,1 = 3,6
    assert move == pytest.approx(3.6)
    assert t["r_bruto"] == pytest.approx((3.6 - 0.75 - 0.25) / 10)
    assert t["r"] == pytest.approx((3.6 - 1.0 - 0.08) / 10)
    assert t["r_free"] == pytest.approx(0.36)


def test_dubbele_spread():
    b = bars("2025-03-03 01:00", "2025-03-05 23:45")
    w = windows(b)
    d = M1(b, INS)
    a = trade(d, INS, int(w.k0[0]), int(w.k1[0]), 10.0)
    c = trade(d, INS, int(w.k0[0]), int(w.k1[0]), 10.0, spread_mult=2.0)
    assert c["fill"] - a["fill"] == pytest.approx(0.50)                         # instapspread 0,50 -> 1,00


def test_sl_en_gap():
    b = bars("2025-03-03 01:00", "2025-03-05 23:45")
    w = windows(b)
    k0, k1 = int(w.k0[0]), int(w.k1[0])
    b.iloc[k0 + 4, b.columns.get_loc("low")] = 80.0                             # zakt diep, open blijft 100
    d = M1(b, INS)
    t = trade(d, INS, k0, k1, 10.0, sl_mult=1.0)
    assert t["reden"] == "SL" and t["exit"] == pytest.approx(100.75 - 10.0 - 0.25)
    b.iloc[k0 + 4, b.columns.get_loc("open")] = 85.0                            # gap onder de SL -> open
    t = trade(M1(b, INS), INS, k0, k1, 10.0, sl_mult=1.0)
    assert t["exit"] == pytest.approx(85.0 - 0.25) and t["r_free"] == -1.0


def test_swap_als_middernacht_gekruist():
    b = bars("2025-03-03 01:00", "2025-03-06 23:45")
    w = windows(b, start_ny="10:00")                                            # 17:00 server -> 02:00 volgende dag
    t = trade(M1(b, INS), INS, int(w.k0[0]), int(w.k1[0]), 10.0)
    assert t["nachten"] == 1 and t["swap_r"] == pytest.approx(0.04)


def test_atr_vorige_dag():
    b = bars("2025-03-01 01:00", "2025-03-20 23:45")
    atr = d1_atr(b)
    # elke dag: high − low = 1,0 (vlak) -> ATR 1,0; op dag 15 bestaat de eerste waarde
    assert atr_before(atr, pd.Timestamp("2025-03-20 01:00")) == pytest.approx(1.0)
    assert np.isnan(atr_before(atr, pd.Timestamp("2025-03-05 01:00")))
