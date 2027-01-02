"""Ronde 7: handberekende scenario's voor de definities en de gemeenschappelijke orderregels."""
import numpy as np
import pandas as pd
import pytest

from katsu.execution import M1
from katsu.ronde7 import (Sig, after_friday_cut, blackout, friday_cut, fvg_bull, h4_ranges, min_sl, ob_index,
                          resolve, run_orders, signals, swings)
from scripts.dashboard_build import INS

GOLD = INS["XAUUSD"]


def bars_from(rows, start="2025-01-06 02:00"):
    """rows: lijst (o, h, l, c); spread 10 punten = 0,10 (= minimum goud)."""
    idx = pd.date_range(start, periods=len(rows), freq="15min")
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx, dtype=float)
    df["spread"] = 10.0
    return df


FLAT = (100, 100.2, 99.8, 100)


# ---------------------------------------------------------------- definities
def test_fvg_bull():
    h = np.array([10, 11, 12, 13.0]); l = np.array([9, 10, 10.5, 11.5])
    i, bot, top = fvg_bull(h, l)
    # c3=2: low 10.5 > high c1 10 → zone [10, 10.5]; c3=3: 11.5 > 11 → [11, 11.5]
    assert list(i) == [2, 3] and list(bot) == [10, 11] and list(top) == [10.5, 11.5]


def test_swings_strikt_links_gelijk_rechts():
    h = np.array([1, 2, 5, 5, 3, 2, 1.0])
    l = np.array([5, 4, 1, 1, 3, 4, 5.0])
    sh, sl = swings(h, l)
    # index 2: 5 > 2, 1 en ≥ 5, 3 → swing; index 3: 5 niet strikt hoger dan index 2 → geen swing
    assert list(np.nonzero(sh)[0]) == [2] and list(np.nonzero(sl)[0]) == [2]


def test_tijdregels():
    assert blackout(pd.Timestamp("2025-01-06 23:00")) and blackout(pd.Timestamp("2025-01-07 00:45"))
    assert not blackout(pd.Timestamp("2025-01-07 01:00")) and not blackout(pd.Timestamp("2025-01-06 22:45"))
    assert friday_cut(pd.Timestamp("2025-01-07 10:00")) == pd.Timestamp("2025-01-10 23:00")
    assert after_friday_cut(pd.Timestamp("2025-01-10 23:00")) and not after_friday_cut(pd.Timestamp("2025-01-10 22:45"))


def test_minimum_sl():
    assert min_sl("EURUSD", 0.0050) == pytest.approx(0.0020)      # 0,30 × 50 pips = 15 pips < 20 pips
    assert min_sl("EURUSD", 0.0100) == pytest.approx(0.0030)      # 0,30 × 100 pips = 30 pips
    assert min_sl("XAUUSD", 40.0) == pytest.approx(6.0)           # 0,15 × 40


def test_order_block_keuze():
    O = np.full(7, 10.0); C = np.array([9, 11, 11, 11, 11, 11, 11.0])   # alleen candle 0 is bearish
    assert ob_index(O, C, 6) is None              # c3=6: c2=5, c1=4, 3 vóór c1 = 3, 2, 1 → 0 ligt te ver
    assert ob_index(O, C, 5) == 0                 # c3=5: c1=3, 3 vóór c1 = 2, 1, 0 → 0
    C2 = np.array([9, 11, 11, 9, 9, 11.0])        # c2=4 en c1=3 bearish: de laatste (c2) telt
    assert ob_index(np.full(6, 10.0), C2, 5) == 4


def test_h4_range_ongeldig_en_herstel():
    H = [10, 11, 15, 12, 11, 11.5, 12, 11, 16.5, 17, 18, 17, 16]
    L = [9, 8.5, 9, 8, 7, 8, 9, 10, 15, 16, 17, 16, 15]
    C = [9.5, 10, 12, 10, 8, 10, 10, 10.5, 16, 16.5, 17.5, 16.5, 15.5]
    RH, RL, ok, young, yp, touch, rid = h4_ranges(*(np.array(x, float) for x in (H, L, C)))
    # swing high 2 (15) bevestigd bij 4, swing low 4 (7) bij 6 → range vanaf 6; close 16 > 15 op 8 → ongeldig;
    # nieuwe swing high 10 (18) bevestigd bij 12 → weer geldig met RH 18, RL 7
    assert list(ok) == [False] * 6 + [True, True] + [False] * 4 + [True]
    assert (RH[6], RL[6], RH[12], RL[12]) == (15, 7, 18, 7)
    assert young[7] == "low" and young[12] == "high" and yp[12] == 10
    assert touch[6] == 1 and touch[7] == 2        # EQ 11: candle 6 (9–12) raakt, candle 7 (10–11) ook (11 ≤ 11)


# ---------------------------------------------------------------- orderregels
def _setup(rows, start="2025-01-06 02:00"):
    b = bars_from(rows, start)
    return b, M1(b, GOLD), b.index, b.close.to_numpy(float)


def test_resolve_vulling_op_ask():
    rows = [FLAT] * 20
    rows[2] = (100, 100.2, 99.45, 100)           # ASK-low 99,55 > 99,5 → nog niet
    rows[4] = (100, 100.2, 99.40, 100)           # ASK-low 99,50 ≤ 99,5 → gevuld
    b, M, idx, c = _setup(rows)
    assert resolve(Sig(0, 1, 99.5, 99.0, 99.0), 1, idx, M, c) == ("fill", 4)


def test_resolve_geen_vulling_in_rollover_maar_wel_annuleren():
    rows = [FLAT] * 6
    rows[3] = (100, 100, 98.0, 98.5)             # 23:15 server: geen vulling; close 98,5 < 99 → geannuleerd
    b, M, idx, c = _setup(rows, "2025-01-06 22:30")
    assert resolve(Sig(0, 1, 99.5, 99.0, 99.0), 1, idx, M, c) == ("weg", 3)


def test_resolve_16_candles_kill_en_vrijdag():
    b, M, idx, c = _setup([FLAT] * 30)
    assert resolve(Sig(0, 1, 99.0, 98.0, 98.0), 1, idx, M, c) == ("weg", 16)          # candles 1..16
    assert resolve(Sig(0, 1, 99.0, 98.0, 98.0, kill=3), 1, idx, M, c) == ("weg", 2)
    b, M, idx, c = _setup([FLAT] * 10, "2025-01-10 22:00")
    assert resolve(Sig(0, 1, 99.0, 98.0, 98.0), 1, idx, M, c) == ("weg", 3)           # 23:00 vrijdag → weg


def _run(rows, sigs, start="2025-01-06 02:00", A=10.0):
    b, M, idx, c = _setup(rows, start)
    n = len(rows)
    return run_orders(sigs, b, M, GOLD, "XAUUSD", np.full(n, A), np.full(n, 1.0))


def _rows_tp():
    rows = [FLAT] * 40
    rows[3] = (100, 100.2, 99.4, 100)            # vulling limiet 99,5
    rows[10] = (100, 101.8, 99.9, 101)           # TP 101,75 geraakt
    return rows


def test_minimum_sl_verbreed_en_tp():
    tr, cnt = _run(_rows_tp(), [Sig(0, 1, 99.5, 99.0, 99.0)])
    t = tr[0]["tr"]
    # structurele SL 99,0 − (0,10 + 0,1 × 1) = 98,8 → 0,7 < minimum 0,15 × 10 = 1,5 → SL 98,0; TP 99,5 + 2,25
    assert (t.fill, t.sl, t.tp, t.exit_reason) == (99.5, 98.0, 101.75, "TP") and tr[0]["verbreed"]
    assert tr[0]["struct"] == pytest.approx(0.7) and t.r_net == pytest.approx(1.5 - 0.08 / 1.5)


def test_vervangen_beide_richtingen_positie_en_groep():
    rows = _rows_tp()
    tr, cnt = _run(rows, [Sig(0, 1, 99.0, 98.5, 98.5), Sig(2, 1, 99.5, 99.0, 99.0, group="g"),
                          Sig(5, 1, 99.9, 99.0, 99.0), Sig(12, 1, 99.9, 99.0, 99.0, group="g")])
    assert len(tr) == 1 and tr[0]["sig"].s == 2
    assert cnt["vervangen"] == 1 and cnt["positie_open"] == 1 and cnt["groep_gebruikt"] == 1
    tr, cnt = _run(rows, [Sig(0, 1, 99.5, 99.0, 99.0), Sig(0, -1, 100.5, 101.0, 101.0)])
    assert tr == [] and cnt["beide_richtingen"] == 2


def test_sl_te_breed_overslaan():
    tr, cnt = _run(_rows_tp(), [Sig(0, 1, 99.5, 99.0, 99.0)], A=0.5)   # 0,7 > 1,0 × 0,5
    assert tr == [] and cnt["sl_te_breed"] == 1


def test_tp_begrensd_en_minimaal_1R():
    tr, cnt = _run(_rows_tp(), [Sig(0, 1, 99.5, 99.0, 99.0, tp_cap=100.5, min_rr=1.0)])
    assert tr == [] and cnt["tp_te_klein"] == 1                          # ruimte 1,0 < 1 × 1,5
    tr, _ = _run(_rows_tp(), [Sig(0, 1, 99.5, 99.0, 99.0, tp_cap=101.2, min_rr=1.0)])
    assert tr[0]["tr"].tp == 101.2 and tr[0]["tp_begrensd"]
    tr, _ = _run(_rows_tp(), [Sig(0, 1, 99.5, 99.0, 99.0, tp_cap=102.0, min_rr=1.0)])
    assert tr[0]["tr"].tp == 101.75 and not tr[0]["tp_begrensd"]


def test_uitstap_vrijdag_16u_ny_en_24_uur():
    rows = [FLAT] * 20
    rows[2] = (100, 100.2, 99.4, 100)            # vrijdag 20:00 server gevuld
    tr, _ = _run(rows, [Sig(1, 1, 99.5, 99.0, 99.0)], start="2025-01-10 19:30")
    t = tr[0]["tr"]
    assert (t.entry_time, t.exit_time, t.exit_reason) == (pd.Timestamp("2025-01-10 20:00"),
                                                          pd.Timestamp("2025-01-10 22:45"), "MAX_DUUR")
    rows = [FLAT] * 120
    rows[1] = (100, 100.2, 99.4, 100)            # maandag 02:15 gevuld → dinsdag 02:15 dicht (laatste candle 02:00)
    tr, _ = _run(rows, [Sig(0, 1, 99.5, 99.0, 99.0)])
    assert tr[0]["tr"].exit_time == pd.Timestamp("2025-01-07 02:00") and tr[0]["tr"].exit_reason == "MAX_DUUR"


# ---------------------------------------------------------------- 7.3 unicorn + spiegeling
UNI = [(100, 100.5, 99.5, 100), (100, 100.3, 99.2, 99.5), (99.5, 99.6, 98.0, 98.5),      # 2 = swing low 98,0
       (98.5, 99.5, 98.4, 99.3), (99.3, 100.2, 99.0, 100.0), (100.0, 101.0, 99.8, 100.8),  # 5 = swing high 101 (bullish)
       (100.8, 100.9, 100.0, 100.1), (100.1, 100.5, 99.5, 99.6), (99.6, 99.7, 98.6, 98.8),
       (98.8, 98.9, 97.8, 98.0),                                                           # 9 = sweep onder 98,0
       (98.0, 99.0, 97.9, 98.9), (98.9, 101.5, 98.9, 101.3),                               # 11 = breuk: close > 101
       (101.3, 102.0, 100.6, 101.8), (101.8, 102.2, 101.0, 102.0)] + [(102, 102, 102, 102)] * 17


def test_unicorn_long():
    b = bars_from(UNI)
    s = [x for x in signals(b, "7.3") if x.d == 1]
    # breaker = candle 5 [99,8–101]; FVG c3 = 12 [99,0–100,6]; overlap [99,8–100,6]; instap 100,6;
    # SL-anker = laagste low sinds de sweep 97,8; annuleren onder breaker-low 99,8
    assert len(s) == 1 and (s[0].s, s[0].limit, s[0].anchor, s[0].cancel) == (12, 100.6, 97.8, 99.8)
    assert s[0].feats["sweep_tot_breuk"] == 2 and s[0].feats["overlap_breaker"] == pytest.approx(0.8 / 1.2)
    c = [x for x in signals(b, "7.3", control=True) if x.d == 1]
    assert len(c) == 1 and (c[0].limit, c[0].cancel) == (100.6, 99.0)


def test_short_is_gespiegelde_long():
    b = bars_from(UNI)
    m = pd.DataFrame({"open": -b.open, "high": -b.low, "low": -b.high, "close": -b.close, "spread": b.spread})
    s = [x for x in signals(m, "7.3") if x.d == -1]
    assert len(s) == 1 and (s[0].s, s[0].limit, s[0].anchor, s[0].cancel) == (12, -100.6, -97.8, -99.8)


# ---------------------------------------------------------------- hulpfuncties van het testscript
def test_tertielgroepen_zoals_qcut():
    from scripts.ronde7_run import tertile_label
    assert [tertile_label(v, 2.0, 3.0) for v in (1, 2, 2.5, 3, 4)] == ["≤2.00", "≤2.00", "2.00–3.00", "2.00–3.00", ">3.00"]
    assert [tertile_label(v, 1.0, 1.0) for v in (0.5, 1.0, 1.5)] == ["<1.00", "=1.00", ">1.00"]
    assert tertile_label(float("nan"), 1, 2) == "onbekend"


def test_overlap_met_test1():
    from scripts.ronde7_run import mark_t1
    T1 = pd.DataFrame({"markt": ["EURUSD"], "richting": ["long"], "fill_time": pd.to_datetime(["2025-03-03 10:00"])})
    df = pd.DataFrame({"markt": ["EURUSD", "EURUSD", "EURUSD", "GBPUSD"], "richting": ["long", "long", "short", "long"],
                       "fill_time": ["2025-03-03 14:00", "2025-03-03 14:15", "2025-03-03 10:00", "2025-03-03 10:00"]})
    # binnen 4 u en zelfde pair + richting → ja; 4 u 15 → nee; andere richting of pair → nee
    assert list(mark_t1(df, T1).test1) == ["ja", "nee", "nee", "nee"]
