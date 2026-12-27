"""
H-D v0.1 (docs/spec_h-d_v0.1.md) — scenario's met de hand uitgerekend.

15 vlakke dagen (high 101, low 99, close 100): ATR(14) = 2 -> SL-afstand 4, RSI(2) = 50.
Dag 15 sluit op 99 (−1): gem. stijging 0, gem. daling (0 + 1)/2 = 0,5 -> RSI 0 -> long op de open van dag 16.
"""
import numpy as np
import pandas as pd
import pytest

from katsu.execution import Instrument
from katsu.meanrev import random_trades, simulate_pair, wilder_rsi
from tests.test_ha import bars

INS = Instrument("TEST", tick=0.01, point=0.01, min_spread=0.0, slip=0.0, commission=0.0, swap=0.0)
FLAT = [(100, 101, 99, 100)]
DOWN = [FLAT] * 15 + [[(100, 101, 99, 99)]]


def test_rsi_wilder():
    r = wilder_rsi([10, 11, 12, 11])
    assert np.isnan(r[:2]).all()
    assert r[2] == pytest.approx(100.0)       # +1, +1: daling 0
    assert r[3] == pytest.approx(50.0)        # stijging (1+0)/2 = 0,5 · daling (0+1)/2 = 0,5
    assert wilder_rsi([5, 5, 5])[2] == pytest.approx(50.0)


def test_long_signaal_exit():
    days = DOWN + [[(99.2, 99.5, 98.8, 99.3)],        # dag 16: instap 99,2 · close 99,3 < SMA5 99,66
                   [(99.3, 100.6, 99.2, 100.5)],      # dag 17: close 100,5 > SMA5 (100+100+99+99,3+100,5)/5 = 99,76
                   [(100.4, 100.5, 100.3, 100.4)]]    # dag 18: uitstap op de open 100,4
    tr = simulate_pair(bars(days), INS, "TEST")
    assert len(tr) == 1
    t = tr[0]
    assert t.richting == "LONG" and t.fill == pytest.approx(99.2) and t.sl == pytest.approx(95.2)
    assert t.fill_time == pd.Timestamp("2024-01-17 06:00")
    assert t.reden == "SIGNAAL" and t.exit == pytest.approx(100.4) and t.exit_time == pd.Timestamp("2024-01-19 06:00")
    assert t.r_bruto == pytest.approx(0.3) and t.nachten == 2


def test_kosten():
    ins = Instrument("TEST", tick=0.01, point=0.01, min_spread=0.02, slip=0.01, commission=0.04, swap=0.01)
    days = DOWN + [[(99.2, 99.5, 98.8, 99.3)], [(99.3, 100.6, 99.2, 100.5)], [(100.4, 100.5, 100.3, 100.4)]]
    t = simulate_pair(bars(days), ins, "TEST")[0]
    assert t.fill == pytest.approx(99.23) and t.sl == pytest.approx(95.23)     # ASK-open + slip
    assert t.exit == pytest.approx(100.39)                                       # BID-open − slip
    assert t.r_bruto == pytest.approx(0.29)
    assert t.commissie_r == pytest.approx(0.01) and t.swap_r == pytest.approx(0.005)
    assert t.r_na == pytest.approx(0.275)


def test_tijd_exit_en_nieuwe_instap_op_dezelfde_open():
    fall = [[(99.2, 99.3, 98.9, 99.0)], [(99.0, 99.1, 98.7, 98.8)], [(98.8, 98.9, 98.5, 98.6)],
            [(98.6, 98.7, 98.3, 98.4)], [(98.4, 98.5, 98.1, 98.2)],      # dag 16..20: elke close onder SMA5
            [(98.1, 98.2, 97.9, 98.0)]]                                  # dag 21: uitstap op de open (e+5)
    tr = simulate_pair(bars(DOWN + fall), INS, "TEST")
    a = tr[0]
    assert a.reden == "TIJD" and a.exit_time == pd.Timestamp("2024-01-22 06:00")
    assert a.exit == pytest.approx(98.1) and a.r_bruto == pytest.approx((98.1 - 99.2) / 4)
    # dag 20 heeft RSI 0 -> nieuwe long op dezelfde open (dag 21)
    assert len(tr) == 2 and tr[1].fill_time == a.exit_time and tr[1].reden == "EINDE_PERIODE"


def test_short_sl_met_gap():
    days = [FLAT] * 15 + [[(100, 101, 99, 101)],      # +1 -> RSI 100 -> short
                          [(100.9, 101.5, 100.5, 101.2)],   # instap 100,9 · SL 104,9 · close 101,2 > SMA5
                          [(105.5, 106, 105, 105.8)]]       # gap boven de SL -> uitstap op de open
    t = simulate_pair(bars(days), INS, "TEST")[0]
    assert t.richting == "SHORT" and t.fill == pytest.approx(100.9) and t.sl == pytest.approx(104.9)
    assert t.reden == "SL" and t.exit == pytest.approx(105.5) and t.r_bruto == pytest.approx(-1.15)


def test_sl_in_vulcandle():
    days = DOWN + [[(99.2, 99.4, 95.0, 95.5)]]          # instap 99,2, zelfde candle tot 95 (SL 95,2)
    t = simulate_pair(bars(days), INS, "TEST")[0]
    assert t.reden == "SL" and t.r_bruto == pytest.approx(-1.0)


def test_geen_signaal_geen_trade():
    assert simulate_pair(bars([FLAT] * 25), INS, "TEST") == []


def test_willekeurige_instap():
    tr = random_trades(bars([FLAT] * 30), INS, "TEST", 15, np.random.default_rng(3))
    assert len(tr) == 15 and all(t.risk == pytest.approx(4.0) for t in tr)
    assert all(t.reden in ("SIGNAAL", "TIJD", "SL", "EINDE_PERIODE") for t in tr)
