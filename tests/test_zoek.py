"""Gedeelde toets C/A/B (docs/onderzoek_werkwijze.md)."""
import numpy as np
import pandas as pd
import pytest

from katsu.zoek import apply, greedy, holds_ab, holds_c, period_of, verdict


def test_periodes():
    p = period_of(["2015-03-01", "2025-06-01", "2026-10-09 23:45", "2026-10-10 00:00"])
    assert p.tolist() == ["2010–2019", "2025", "2026", "vooruit"]
    with pytest.raises(AssertionError):
        period_of(["2022-01-03"])


def test_gulzig_laat_slechtste_waarde_weg():
    df = pd.DataFrame({"r": [1, 1, 1, -2, -2, 0.5], "f": ["a", "a", "a", "b", "b", "c"]})
    sel, tried = greedy(df, ["f"], minn=3)
    assert sel == {"f": ["a"]}                             # eerst 'b' weg (0,875), dan 'c' weg (1,0; 3 trades ≥ 3)
    sel2, _ = greedy(df, ["f"], minn=4)
    assert sel2 == {"f": ["a", "c"]} and len(apply(df, sel2)) == 4
    sel3, _ = greedy(df, ["f"], minn=6)
    assert sel3 == {}                                      # niets weg te laten
    assert tried >= 3


def test_lat_c():
    ok = dict(n=60, m=0.10, t=2.5, mp=0.0)
    assert holds_c(ok, dict(n=12, m=0.01))
    assert not holds_c(ok, dict(n=12, m=-0.01))            # vooruit negatief
    assert holds_c(ok, dict(n=0, m=float("nan")))          # geen vooruit-trades: geen veto
    assert not holds_c(dict(n=49, m=0.10, t=2.5, mp=0.0), dict(n=0, m=float("nan")))
    assert not holds_c(dict(n=60, m=0.10, t=2.5, mp=0.2), dict(n=0, m=float("nan")))   # niet beter dan placebo


def test_lat_ab_en_oordeel():
    ok = dict(n=120, m=0.06, t=2.1, mp=0.0)
    assert holds_ab(ok, 100) and not holds_ab(ok, 50)      # 50-niveau = verkenning
    assert verdict(True, True) == "STERKE KANDIDAAT"
    assert verdict(True, False) == "REGIME-KANDIDAAT"
    assert verdict(False, True).startswith("interessant")
    assert verdict(False, False) == "stoppen"


from katsu.zoek import holds_c2, max_dd, verdict_c2


def test_lus_c_lat_en_oordeel():
    ok = dict(n=40, tot=4.0, m=0.10, t=2.2, mp=0.0)
    assert holds_c2(ok, dict(n=10, m=0.02))
    assert not holds_c2(ok, dict(n=10, m=-0.02))                                  # vooruit negatief
    assert not holds_c2(dict(n=40, tot=4.0, m=0.10, t=1.9, mp=0.0), dict(n=0, m=float("nan")))
    assert not holds_c2(dict(n=40, tot=4.0, m=0.10, t=2.2, mp=0.15), dict(n=0, m=float("nan")))
    assert verdict_c2(True, True) == "REGIME-KANDIDAAT" and verdict_c2(True, False) == "REGIME-KANDIDAAT"
    assert verdict_c2(False, True) == "REGIME-KANDIDAAT (zwakker)" and verdict_c2(False, False) == "stoppen"


def test_max_dd():
    df = pd.DataFrame({"fill": [3, 1, 2, 4], "r": [-1.5, 1.0, -2.0, 1.0]})           # volgorde op fill: 1, −2, −1,5, 1
    assert max_dd(df) == pytest.approx(3.5)


from katsu.zoek import per_pair, run_c


def test_pair_is_filter_en_tabel():
    rows = []
    for i in range(60):   # EURUSD 2025 goed, GBPUSD 2025 slecht; 2026 omgekeerd (keuze mag alleen op 2025)
        rows.append(dict(markt="EURUSD", fill_time=f"2025-{1 + i % 12:02d}-10", fill=i, r=1.0 if i % 2 else 0.2, f="x", rp=0.0))
        rows.append(dict(markt="GBPUSD", fill_time=f"2025-{1 + i % 12:02d}-11", fill=i, r=-0.5, f="x", rp=0.0))
        rows.append(dict(markt="EURUSD", fill_time=f"2026-{1 + i % 9:02d}-10", fill=10**6 + i, r=-0.5, f="x", rp=0.0))
        rows.append(dict(markt="GBPUSD", fill_time=f"2026-{1 + i % 9:02d}-11", fill=10**6 + i, r=1.0, f="x", rp=0.0))
    df = pd.DataFrame(rows)
    L, oordeel, det = run_c(df, ["f"])
    assert det[1]["sel"] == {"markt": ["EURUSD"]}          # 50+: gekozen op 2025
    assert det[1]["test"]["m"] == pytest.approx(-0.5)       # en in 2026 gemeten op diezelfde keuze -> faalt
    assert oordeel == "stoppen"
    tab = per_pair(df)
    assert any(t.startswith("| EURUSD | 60 · +0.600 · +36.0") for t in tab)
