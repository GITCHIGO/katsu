"""KATSU Analyse (docs/analyse_spec.md) — handberekende scenario's op zelfgemaakte M15-candles."""
import copy
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from katsu import analyse as A
from katsu.execution import EURUSD

ZERO = replace(EURUSD, min_spread=0.0, slip=0.0, commission=0.0, swap=0.0, swap_short=0.0,
               rollover_min_spread=0.0, point=0.0, min_sl_atr=0.0)


def bars(start, rows, spread=0):
    """rows = [(open, high, low, close), ...] als M15-candles vanaf start."""
    idx = pd.date_range(start, periods=len(rows), freq="15min")
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)
    df["spread"] = spread
    return df


# ---------------------------------------------------------------- pad in R

def test_pad_long_begint_na_de_vulcandle():
    # vulling 1.1000 om 10:05 (vulcandle 10:00), SL 1.0990 -> risico 10 pips
    b = bars("2026-11-02 10:00", [(1.1, 1.1020, 1.0980, 1.1), (1.1, 1.1005, 1.0995, 1.1002)])
    hi, lo, cl, cut = A.path(b, "2026-11-02 10:05", 1.1000, 1.0990, "LONG", end_time="2026-11-02 10:30")
    # de vulcandle (high 1.1020 / low 1.0980) telt NIET mee: volgorde binnen die candle is onbekend
    assert hi.tolist() == pytest.approx([0.5]) and lo.tolist() == pytest.approx([-0.5]) and cl.tolist() == pytest.approx([0.2])
    assert cut is False


def test_pad_short_rekent_op_de_ask():
    # SHORT 1.1000, SL 1.1010; candle high 1.1002 low 1.0990, spread 2 pips
    # hoog_R = (1.1000 - (1.0990 + 0.0002)) / 0.0010 = 0.8 · laag_R = (1.1000 - (1.1002 + 0.0002)) / 0.0010 = -0.4
    b = bars("2026-11-02 10:00", [(1.1, 1.1, 1.1, 1.1), (1.1, 1.1002, 1.0990, 1.0995)])
    sp = np.array([0.0002, 0.0002])
    hi, lo, cl, _ = A.path(b, "2026-11-02 10:00", 1.1000, 1.1010, "SHORT", "2026-11-02 10:30", sp)
    assert hi[0] == pytest.approx(0.8) and lo[0] == pytest.approx(-0.4) and cl[0] == pytest.approx(0.3)


def test_pad_afgekapt_als_de_data_te_vroeg_stopt():
    b = bars("2026-11-02 10:00", [(1.1, 1.1, 1.1, 1.1)] * 3)
    *_, cut = A.path(b, "2026-11-02 10:00", 1.1, 1.099, "LONG")       # venster 14 dagen, data 45 min
    assert cut is True


# ---------------------------------------------------------------- wat eerst?

@pytest.mark.parametrize("hi,lo,lvl,res", [
    ([0.3, 1.2], [-0.2, -0.5], 1.0, ("up", 1)),           # +1R in candle 2, SL nooit
    ([0.3, 0.6], [-0.2, -1.1], 1.0, ("down", 1)),         # SL eerst
    ([0.3, 1.5], [-0.2, -1.2], 1.0, ("onzeker", 1)),      # beide in dezelfde candle
    ([0.3, 0.6], [-0.2, -0.5], 1.0, ("geen", None)),
])
def test_first_touch(hi, lo, lvl, res):
    assert A.first_touch(np.array(hi), np.array(lo), lvl) == res


# ---------------------------------------------------------------- metingen

def test_metingen_van_een_winnaar_die_later_toch_de_sl_raakt():
    hi, lo = np.array([0.3, 1.2, 0.5]), np.array([-0.2, -0.6, -1.1])
    m = A.metrics(hi, lo, tp_r=1.0)
    i025, i120, i125 = (int(np.argmin(abs(A.GRID - x))) for x in (0.25, 1.2, 1.25))
    assert m["niveaus"][i025] == "u" and m["niveaus"][i120] == "u" and m["niveaus"][i125] == "d"
    assert m["r_max_voor_sl"] == pytest.approx(1.2)
    assert m["mae_voor_tp"] == pytest.approx(-0.6)        # diepste punt t/m de TP-candle
    assert m["na_tp"] == pytest.approx(0.0)               # na de TP nog maar 0,5R hoog: niet verder dan 1,0R
    assert m["sl_geraakt"] and m["laatste_r"] == -1.0 and m["onzeker"] is False


def test_onzekere_candle_telt_als_sl():
    m = A.metrics(np.array([0.3, 1.5]), np.array([-0.2, -1.2]), tp_r=1.0)
    i = int(np.argmin(abs(A.GRID - 1.0)))
    assert m["niveaus"][i] == "o" and m["onzeker"] is True
    assert m["r_max_voor_sl"] == pytest.approx(0.3)       # de SL-candle zelf telt niet als 'vóór de SL'
    assert m["mae_voor_tp"] is None                       # TP niet zeker vóór de SL
    assert A.level_result({**m, "afgekapt": False}, 1.0) == -1.0


def test_sl_in_de_vulcandle():
    m = A.metrics(np.array([2.0]), np.array([0.5]), tp_r=1.0, sl_in_fill_bar=True)
    assert set(m["niveaus"]) == {"d"} and m["r_max_voor_sl"] == 0.0


def test_nog_lopend_telt_niet_mee():
    m = A.metrics(np.array([0.3]), np.array([-0.2]), tp_r=2.0, cl_r=np.array([0.1]))
    assert A.level_result({**m, "afgekapt": True}, 1.0) is None     # niets geraakt, data stopt: onbekend
    assert A.level_result({**m, "afgekapt": False}, 1.0) == pytest.approx(0.1)   # venster voorbij: slotkoers


def test_samenvatting_handberekend():
    # trade 1 haalt 1,5R zonder SL; trade 2 haalt 0,6R en raakt dan de SL. Kosten 0,1R per trade.
    a = A.metrics(np.array([0.6, 1.5]), np.array([-0.3, 0.2]), tp_r=1.5)
    b = A.metrics(np.array([0.6, 0.2]), np.array([-0.3, -1.0]), tp_r=1.5)
    recs = [{**a, "afgekapt": False, "cost_r": 0.1, "r_echt": 1.4}, {**b, "afgekapt": False, "cost_r": 0.1, "r_echt": -1.1}]
    s = A.summarize(recs)
    g = list(A.GRID)
    assert s["n"] == 2
    assert s["pct_geraakt"][g.index(0.5)] == 100.0 and s["pct_geraakt"][g.index(1.0)] == 50.0
    # TP 0,5R: beide winnen 0,5 - 0,1 = 0,4 · TP 1,0R: (+0,9 en -1,1) / 2 = -0,1
    assert s["wat_als"]["0.5"] == pytest.approx(0.4) and s["wat_als"]["1.0"] == pytest.approx(-0.1)
    assert s["med_r_max_voor_sl"] == pytest.approx((1.5 + 0.6) / 2)
    assert s["gem_mae_winnaars"] == pytest.approx(-0.3) and s["gem_r_echt"] == pytest.approx(0.15)


# ---------------------------------------------------------------- echte en schaduwtrades

def order(**kw):
    o = {"id": "x1", "key": "k", "setup": "Test #1 (FVG)", "market": "EURUSD", "direction": "LONG", "kind": "limit",
         "t_sig": "2026-11-02 10:00:00", "anchor": 1.0990, "atr": 0.0, "limit": 1.0995, "tp_plan": 1.1015,
         "cancel": 1.1010, "max_rr": 2.0, "valid_until": None, "valid_bars": 10, "close_eod": False,
         "tp_mode": "vast", "leg_high": None, "state": "geannuleerd"}
    o.update(kw)
    return o


# 10:00 raakt het annuleerniveau 1.1010 (KATSU annuleerde) · 10:15 zakt tot 1.0994 -> limiet 1.0995 gevuld
# 10:30 high 1.1006 -> TP (2R-plafond: 1.0995 + 2 × 0.0005 = 1.1005)
B = bars("2026-11-02 10:00", [(1.1005, 1.1012, 1.1000, 1.1000), (1.1000, 1.1000, 1.0994, 1.0996),
                              (1.0996, 1.1006, 1.0996, 1.1004)] + [(1.1004, 1.1004, 1.1000, 1.1002)] * 4)


def test_schaduw_van_een_geannuleerde_limiet():
    recs = A.live_records([order()], {"EURUSD": B}, {"EURUSD": ZERO})
    assert len(recs) == 1
    r = recs[0]
    assert r["soort"] == "schaduw" and r["reden"] == "geannuleerd" and r["setup"] == "T1"
    assert r["uitkomst"] == "TP" and r["tp_r"] == pytest.approx(2.0) and r["r_motor"] == pytest.approx(2.0)
    assert r["r_max_voor_sl"] == pytest.approx((1.1006 - 1.0995) / 0.0005)      # 2,2R
    assert r["pad_uitkomst"] == "TP"


def test_echte_trade_gebruikt_de_brokercijfers():
    o = order(state="gesloten", fill_px=1.0995, fill_time="2026-11-02 10:20:00", sl=1.0990, tp=1.1005,
              exit_time="2026-11-02 10:40:00", exit_reason="TP", r_net=1.9, risk_money=50.0, commission=-5.0, swap=0.0)
    r = A.live_records([o], {"EURUSD": B}, {"EURUSD": ZERO})[0]
    assert r["soort"] == "echt" and r["r_echt"] == 1.9
    assert r["cost_r"] == pytest.approx(0.1)          # €5 commissie / €50 risico
    assert r["pad_uitkomst"] == "TP" and r["uitkomst"] == "TP"


def test_analyse_verandert_de_orders_niet_en_een_kapotte_order_stopt_niets():
    orders = [order(), order(id="x2", anchor=None), order(id="x3", state="geplaatst")]
    before = copy.deepcopy(orders)
    res = A.build(orders, {"EURUSD": B}, {"EURUSD": ZERO}, pd.Timestamp("2026-11-03"))
    assert orders == before                                       # alleen lezen
    assert [r["soort"] for r in res["trades"]] == ["schaduw", "fout"]   # lopende order (geplaatst) telt niet
    assert res["setups"]["T1"]["schaduw"]["n"] == 1 and res["setups"]["AMD"]["echt"]["n"] == 0
    assert len(res["fouten"]) == 1


def test_amd_venster_stopt_om_middernacht():
    b = bars("2026-11-02 23:00", [(1.1, 1.1, 1.1, 1.1)] * 8)          # tot 00:45 volgende dag
    hi, *_ = A.path(b, "2026-11-02 23:00", 1.1, 1.099, "LONG", A._window_end({"close_eod": True}, "2026-11-02 23:00"))
    assert len(hi) == 3                                               # 23:15, 23:30, 23:45


def test_schrijven_en_lezen(tmp_path):
    res = A.build([order()], {"EURUSD": B}, {"EURUSD": ZERO}, pd.Timestamp("2026-11-03"))
    p = str(tmp_path / "analyse.json")
    A.write(res, p)
    import json
    back = json.load(open(p, encoding="utf-8"))
    assert back["setups"]["T1"]["schaduw"]["n"] == 1 and back["grid"][0] == 0.25
    assert A.load_historiek(str(tmp_path / "bestaat_niet.json")) is None


def test_verbetering_tegenover_de_echte_uitkomst():
    # twee trades in verschillende weken; echt: +2,0R en -1,0R. Met TP 0,5R: 0,5 - 0 - 2,0 = -1,5 en 0,5 + 1,0 = +1,5
    a = A.metrics(np.array([0.6, 2.1]), np.array([-0.3, 0.2]), tp_r=2.0)
    b = A.metrics(np.array([0.6, 0.2]), np.array([-0.3, -1.0]), tp_r=2.0)
    recs = [{**a, "afgekapt": False, "r_echt": 2.0, "week": "w1"}, {**b, "afgekapt": False, "r_echt": -1.0, "week": "w2"}]
    s = A.summarize(recs)
    i = list(A.GRID).index(0.5)
    assert s["verbetering_per_tp"][i] == pytest.approx(0.0)
    assert s["verbetering_per_tp"][list(A.GRID).index(2.0)] == pytest.approx(0.0)    # 2R = het echte plan
    assert "verbetering_per_tp" not in A.summarize([{**a, "afgekapt": False, "r_echt": None}])


def test_wat_als_sl_tien_procent_verder():
    # pad zakt tot -1,05R (oude SL geraakt) en stijgt daarna tot +1,2R.
    # Met SL 10 % verder (op -1,1 oud) overleeft de trade; TP 1,0 nieuwe R = 1,1 oude R -> geraakt.
    m = A.metrics(np.array([0.2, 0.1, 1.2]), np.array([-0.5, -1.05, 0.3]), tp_r=2.0)
    i = list(A.GRID).index(1.0)
    assert m["niveaus"][i] == "d" and m["niveaus_breed"][i] == "u"
    s = A.summarize([{**m, "afgekapt": False, "cost_r": 0.11}])
    assert s["wat_als"]["1.0"] == pytest.approx(-1.11)
    assert s["wat_als_sl_breder"]["1.0"] == pytest.approx(1.0 - 0.1)       # kosten 0,11 oude R = 0,10 nieuwe R


def test_dashboard_tab_analyse(tmp_path):
    from katsu.live.notify import Logbook
    from katsu.live.report import results
    from katsu.live.web import Snapshot, make_app
    snap = Snapshot()
    snap.set({"orders": [], "results_month": results([]), "results_all": results([]), "control": {}, "errors": []})
    p = str(tmp_path / "analyse.json")
    app = make_app(snap, "1234", "x" * 40, Logbook(str(tmp_path / "log")), analyse_path=p)
    c = app.test_client()
    c.post("/login", data={"pw": "1234"})
    html = c.get("/analyse").get_data(as_text=True)
    assert "Nog geen analyse" in html and "href='/analyse' class='on'" in html          # zonder bestand: nette melding
    A.write(A.build([order()], {"EURUSD": B}, {"EURUSD": ZERO}, pd.Timestamp("2026-11-03")), p)
    html = c.get("/analyse?s=T1").get_data(as_text=True)
    assert "Hoeveel % haalde dit R-niveau" in html and "aanwijzingen, geen conclusies" in html   # < 30 trades
    assert "schaduw · geannuleerd" in html and "<polyline" in html
    assert c.get("/analyse?s=<script>").status_code == 200                               # rare invoer -> Test #1
    open(p, "w").write("{kapot")
    assert "Nog geen analyse" in c.get("/analyse").get_data(as_text=True)                # kapot bestand: geen crash


def test_historiek_periodes_raken_even_maanden_niet():
    from scripts import analyse_historiek as H
    mask = H.PERIODS["voor_2025"][1]
    t = pd.DatetimeIndex(["2019-06-03", "2021-02-01", "2021-03-01", "2024-12-02", "2025-01-02"])
    assert mask(t).tolist() == [True, False, True, False, False]       # feb en dec 2020–24 = even = eindtest
    assert H.PERIODS["2025_26"][1](t).tolist() == [False, False, False, False, True]
    assert H.even_month("2022-08-15") and not H.even_month("2019-08-15")


def test_historiek_records_zelfde_metingen_als_live():
    from scripts import analyse_historiek as H
    tr = pd.DataFrame([{"markt": "EURUSD", "richting": "LONG", "fill_px": 1.0995, "sl_px": 1.0990, "tp_px": 1.1005,
                        "fill_time": pd.Timestamp("2026-11-02 10:20"), "exit_time": pd.Timestamp("2026-11-02 10:40"),
                        "uitkomst": "TP", "r_net": 1.9}])
    b = B.copy()
    b["spread"] = 0
    r = H.records(tr, {"EURUSD": b}, "Test #1 (FVG)")[0]
    assert r["setup"] == "T1" and r["tp_r"] == pytest.approx(2.0) and r["r_echt"] == 1.9
    assert r["r_max_voor_sl"] == pytest.approx(2.2) and r["week"].startswith("2026-11-02")


def test_richting_in_kleine_letters_zoals_de_backtest():
    b = bars("2026-11-02 10:00", [(1.1, 1.1, 1.1, 1.1), (1.1, 1.1005, 1.0995, 1.1002)])
    up = A.path(b, "2026-11-02 10:00", 1.1, 1.099, "long", "2026-11-02 10:30")
    UP = A.path(b, "2026-11-02 10:00", 1.1, 1.099, "LONG", "2026-11-02 10:30")
    assert up[0].tolist() == UP[0].tolist() == pytest.approx([0.5])


def test_weekanalyse_van_de_agent_op_de_tab(tmp_path):
    from katsu.live import agentbox as AB
    from katsu.live.notify import Logbook
    from katsu.live.report import results
    from katsu.live.web import Snapshot, make_app
    repo = tmp_path / "repo"
    (repo / "logboek").mkdir(parents=True)
    (repo / "logboek" / "2026-12-06-week.md").write_text("Status: OK\nweek")
    (repo / "logboek" / "2026-12-06-analyse.md").write_text("Geen sterke patronen deze week <b>x</b>")
    assert AB.last_status(str(repo)) == ("2026-12-06", "Status: OK")          # status komt uit dag/week, niet analyse
    assert [b["soort"] for b in AB.logbooks(str(repo))] == ["week", "analyse"]
    snap = Snapshot()
    snap.set({"orders": [], "results_month": results([]), "results_all": results([]), "control": {}, "errors": []})
    p = str(tmp_path / "analyse.json")
    A.write(A.build([order()], {"EURUSD": B}, {"EURUSD": ZERO}, pd.Timestamp("2026-11-03")), p)
    app = make_app(snap, "1234", "x" * 40, Logbook(str(tmp_path / "log")),
                   agent={"vragen": str(tmp_path / "v.json"), "repo": str(repo)}, analyse_path=p)
    c = app.test_client()
    c.post("/login", data={"pw": "1234"})
    html = c.get("/analyse").get_data(as_text=True)
    assert "Laatste weekanalyse van de agent · 2026-12-06" in html and "Geen sterke patronen" in html
    assert "<b>x</b>" not in html                                              # veilig ge-escaped
