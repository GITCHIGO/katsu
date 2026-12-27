"""
H-A v0.1 (docs/spec_h-a_v0.1.md) — scenario's met de hand uitgerekend.

Testmarkt zonder rollover-verbreding. 21 vlakke dagen (high 101, low 99, close 100) geven ATR(20) = 2,
dus SL-afstand = 4. Kanaal: buy-stop 101,01 / sell-stop 98,99 (tick 0,01).
"""
import numpy as np
import pandas as pd
import pytest

from katsu.donchian import (HATrade, apply_correlation, daily, max_drawdown, random_trades, simulate_pair,
                            wilder_atr)
from katsu.execution import Instrument

INS = Instrument("TEST", tick=0.01, point=0.01, min_spread=0.0, slip=0.0, commission=0.0, swap=0.0)
FLAT = [(100, 101, 99, 100)]


def bars(days):
    """days = lijst van dagen, elke dag een lijst van candles (o, h, l, c) om 06:00, 12:00, 18:00 ..."""
    rows, idx = [], []
    d0 = pd.Timestamp("2024-01-01")
    for i, day in enumerate(days):
        for j, (o, h, l, c) in enumerate(day):
            idx.append(d0 + pd.Timedelta(days=i, hours=6 + 6 * j))
            rows.append((o, h, l, c, 0))
    return pd.DataFrame(rows, index=pd.DatetimeIndex(idx), columns=["open", "high", "low", "close", "spread"])


def test_wilder_atr_constante_range():
    d1 = daily(bars([FLAT] * 25))
    atr = wilder_atr(d1)
    assert np.isnan(atr[:20]).all()
    assert atr[20] == pytest.approx(2.0) and atr[24] == pytest.approx(2.0)


def test_wilder_atr_formule():
    # 21 dagen range 2, dag 21 range 4 (high 102, low 98, vorige close 100): ATR = (2·19 + 4)/20 = 2,1
    d1 = daily(bars([FLAT] * 21 + [[(100, 102, 98, 100)]]))
    assert wilder_atr(d1)[21] == pytest.approx(2.1)


def _long_scenario():
    return [FLAT] * 21 + [
        [(100, 100.5, 99.5, 100.2), (100.2, 103, 100.1, 102.5)],   # dag 21: 2e candle raakt 101,01
        [(102.5, 105, 102, 104.5)],                                 # dag 22
        [(104.5, 104.6, 98, 98.5)],                                 # dag 23: close 98,5 < laagste low 10 d (99)
        [(98.4, 98.6, 98.2, 98.3)],                                 # dag 24: uitstap op de open 98,4
    ]


def test_long_breakout_kanaal_exit():
    tr = simulate_pair(bars(_long_scenario()), INS, "TEST")
    assert len(tr) == 1
    t = tr[0]
    assert t.richting == "LONG" and t.fill == pytest.approx(101.01) and t.sl == pytest.approx(97.01)
    assert t.fill_time == pd.Timestamp("2024-01-22 12:00")
    assert t.reden == "KANAAL" and t.exit == pytest.approx(98.4)
    assert t.exit_time == pd.Timestamp("2024-01-25 06:00")
    assert t.r_bruto == pytest.approx((98.4 - 101.01) / 4)          # −0,6525
    assert t.nachten == 3


def test_long_met_spread_slip_commissie_swap():
    ins = Instrument("TEST", tick=0.01, point=0.01, min_spread=0.02, slip=0.01, commission=0.04, swap=0.01)
    t = simulate_pair(bars(_long_scenario()), ins, "TEST")[0]
    # instap op ASK: niveau 101,01 + slip 0,01 = 101,02 · SL 97,02 · uitstap BID-open 98,4 − 0,01
    assert t.fill == pytest.approx(101.02) and t.sl == pytest.approx(97.02)
    assert t.exit == pytest.approx(98.39)
    assert t.r_bruto == pytest.approx((98.39 - 101.02) / 4)         # −0,6575
    assert t.commissie_r == pytest.approx(0.01)                    # 0,04 / 4
    assert t.swap_r == pytest.approx(0.0075)                       # 3 nachten × 0,01 / 4
    assert t.r_voor_swap == pytest.approx(-0.6675)
    assert t.r_na == pytest.approx(-0.675)


def test_short_sl_met_gap():
    days = [FLAT] * 21 + [[(100, 100.2, 98.5, 98.8)], [(103.5, 104, 103, 103.8)]]
    t = simulate_pair(bars(days), INS, "TEST")[0]
    assert t.richting == "SHORT" and t.fill == pytest.approx(98.99) and t.sl == pytest.approx(102.99)
    assert t.reden == "SL" and t.exit == pytest.approx(103.5)        # gap: gevuld op de open, niet op de SL
    assert t.r_bruto == pytest.approx((98.99 - 103.5) / 4)


def test_beide_kanten_zelfde_candle_geen_trade():
    days = [FLAT] * 21 + [[(100, 102, 98, 100)], [(100, 100.5, 99.5, 100)]]
    assert simulate_pair(bars(days), INS, "TEST") == []


def test_order_vervalt_na_een_dag():
    # dag 21 raakt niets; dag 22 raakt het oude niveau 101,01 niet meer (nieuw niveau = zelfde, wordt dag 22 wel
    # geraakt) -> controle dat er alleen op de geldige dag gevuld wordt
    days = [FLAT] * 21 + [[(100, 100.5, 99.5, 100)], [(100, 101.2, 99.8, 101)]]
    tr = simulate_pair(bars(days), INS, "TEST")
    assert len(tr) == 1 and tr[0].fill_time.normalize() == pd.Timestamp("2024-01-23")
    assert tr[0].reden == "EINDE_PERIODE"


def test_gap_instap_en_sl_in_vulcandle():
    # smalle dagen (range 0,5) -> ATR 0,5, SL-afstand 1. Dag 21 opent op 105 (boven 100,26): vulling op de open,
    # SL 104, dezelfde candle zakt tot 103,5 -> SL telt
    flat = [(100, 100.25, 99.75, 100)]
    days = [flat] * 21 + [[(105, 105.2, 103.5, 104)]]
    t = simulate_pair(bars(days), INS, "TEST")[0]
    assert t.fill == pytest.approx(105) and t.sl == pytest.approx(104)
    assert t.reden == "SL" and t.r_bruto == pytest.approx(-1.0)


def test_maar_een_positie_per_pair():
    days = _long_scenario()[:-2] + [[(104.5, 108, 104, 107.5)], [(107.5, 109, 107, 108.5)]]
    tr = simulate_pair(bars(days), INS, "TEST")
    assert len(tr) == 1 and tr[0].reden == "EINDE_PERIODE"


def _t(m, r, f, e):
    return HATrade(m, r, pd.Timestamp(f), pd.Timestamp(f), 1, 0.9, 0.1, pd.Timestamp(e), 1, "SL", 0, 0, 0, 0)


def test_correlatieregel():
    a = _t("EURUSD", "LONG", "2024-01-02 10:00", "2024-01-10")
    b = _t("GBPUSD", "LONG", "2024-01-05 10:00", "2024-01-08")      # EUR loopt al, zelfde richting -> 0,5
    c = _t("GBPUSD", "SHORT", "2024-01-09 10:00", "2024-01-12")     # andere richting -> 1
    d = _t("EURUSD", "SHORT", "2024-02-01 08:00", "2024-02-05")
    e = _t("GBPUSD", "SHORT", "2024-02-01 15:00", "2024-02-03")     # zelfde vuldag -> beide 0,5
    x = _t("XAUUSD", "LONG", "2024-01-05 10:00", "2024-01-08")      # goud telt niet mee
    apply_correlation([a, b, c, d, e, x])
    assert (a.gewicht, b.gewicht, c.gewicht, d.gewicht, e.gewicht, x.gewicht) == (1, 0.5, 1, 0.5, 0.5, 1)


def test_max_drawdown():
    assert max_drawdown(np.array([1, -2, 1, -1.5])) == pytest.approx(2.5)
    assert max_drawdown(np.array([-1, -1])) == pytest.approx(2.0)
    assert max_drawdown(np.array([])) == 0.0


def test_willekeurige_instap_zelfde_kosten_en_exit():
    days = [FLAT] * 40
    rng = np.random.default_rng(1)
    tr = random_trades(bars(days), INS, "TEST", 20, rng)
    assert len(tr) == 20
    assert all(t.risk == pytest.approx(4.0) for t in tr)           # SL = 2 × ATR(2)
    assert all(t.reden in ("SL", "KANAAL", "EINDE_PERIODE") for t in tr)


def test_parameters_andere_waarden():
    # zelfde scenario met SL 3 × ATR: SL = 101,01 − 6 = 95,01; uitkomst blijft de kanaal-exit
    t = simulate_pair(bars(_long_scenario()), INS, "TEST", sl_atr=3.0)[0]
    assert t.sl == pytest.approx(95.01) and t.reden == "KANAAL" and t.r_bruto == pytest.approx((98.4 - 101.01) / 6)
    # exit-kanaal 20 dagen: close 98,5 < laagste low 20 d (99) -> ook kanaal-exit
    assert simulate_pair(bars(_long_scenario()), INS, "TEST", exit_n=20)[0].reden == "KANAAL"
    # instap-kanaal 10: eerste order pas als de ATR bestaat (dag 20), zelfde trade
    assert simulate_pair(bars(_long_scenario()), INS, "TEST", entry_n=10)[0].fill == pytest.approx(101.01)
