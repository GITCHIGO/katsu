"""Handberekende scenario's voor het trade-rapport (labels helpt/schaadt/positief, max 1 trade per pair)."""
import pandas as pd
import pytest

from scripts.trade_rapport import breakdown, oaat, standard


def _df(rows):
    return pd.DataFrame(rows, columns=["periode", "x", "r"])


def test_helpt_en_schaadt():
    # 2025: x=a 30× +0,5R, x=b 30× −0,5R → gemiddelde 0; a +0,5 beter, b −0,5 slechter. 2026 idem.
    rows = [(p, "a", 0.5) for p in ("2025", "2026") for _ in range(30)] + \
           [(p, "b", -0.5) for p in ("2025", "2026") for _ in range(30)]
    out = {r["waarde"]: r for r in breakdown(_df(rows), "x")}
    assert out["a"]["label"] == "helpt" and out["a"]["positief"]
    assert out["b"]["label"] == "schaadt" and not out["b"]["positief"]
    assert out["a"]["gem_verschil"] == pytest.approx(0.5)


def test_wisselend_en_te_weinig():
    # a: 2025 beter (+0,5 vs 0), 2026 slechter (−0,5 vs 0) → wisselend. c: maar 29 trades per periode → te weinig.
    rows = [("2025", "a", 0.5)] * 30 + [("2025", "b", -0.5)] * 30 + \
           [("2026", "a", -0.5)] * 30 + [("2026", "b", 0.5)] * 30 + \
           [("2025", "c", 1.0)] * 29 + [("2026", "c", 1.0)] * 29
    out = {r["waarde"]: r for r in breakdown(_df(rows), "x")}
    assert out["a"]["label"] == "wisselend"
    assert out["c"]["label"] == "te weinig" and not out["c"]["positief"]


def test_een_periode_is_niet_genoeg():
    rows = [("2025", "a", 0.5)] * 30 + [("2025", "b", -0.5)] * 30
    out = {r["waarde"]: r for r in breakdown(_df(rows), "x")}
    assert out["a"]["label"] == "te weinig"


def test_oaat_slaat_overlappende_trade_over():
    df = pd.DataFrame({"markt": ["EURUSD", "EURUSD", "GBPUSD", "EURUSD"],
                       "fill_time": ["2025-01-02 10:00", "2025-01-02 11:00", "2025-01-02 11:00", "2025-01-02 12:00"],
                       "exit_time": ["2025-01-02 12:00", "2025-01-02 13:00", "2025-01-02 12:00", "2025-01-02 14:00"]})
    # 2e EURUSD opent vóór de 1e sluit → weg; GBPUSD is een ander pair → blijft; 4e opent om 12:00 = sluiting → blijft.
    assert list(oaat(df).index) == [0, 2, 3]


def test_standard_tijden():
    # 2025-01-06 17:00 server = 10:00 NY (maandag, winter) = 15:00 Londen → Londen+NY, uur 10–14, houdduur 2 u.
    df = pd.DataFrame({"markt": ["EURUSD"], "richting": ["LONG"], "r": [1.0],
                       "fill_time": ["2025-01-06 17:00"], "exit_time": ["2025-01-06 19:00"]})
    x = standard(df).iloc[0]
    assert (x.sessie, x.uur_ny, x.weekdag, x.maand, x.houdduur, x.richting, x.periode) == \
           ("Londen+NY", "10–14", "ma", "jan", "1–4 u", "long", "2025")
