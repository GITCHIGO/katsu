"""KATSU Live: instellingen, resultaten, controle backtest ↔ broker, dashboard (login/noodknop), runner-ronde."""
import os

import numpy as np
import pandas as pd
import pytest

from katsu.live.config import check, load_config, Config
from katsu.live.fake import FakeBroker
from katsu.live.notify import Discord, Logbook
from katsu.live.report import control, results, summarize
from katsu.live.web import Snapshot, make_app

GOOD = """
[mt5]
login = 123
server = "ICMarketsSC-Demo"
[katsu]
mode = "loggen"
data_dir = '{d}'
lots = {{ EURUSD = 0.10, GBPUSD = 0.10, XAUUSD = 0.02 }}
[discord]
webhook = ""
[dashboard]
password = "een-lang-wachtwoord"
secret = "{s}"
port = 8080
"""


def write_cfg(tmp_path, **kw):
    text = GOOD.format(d=str(tmp_path / "data"), s="x" * 40)
    for k, v in kw.items():
        text = text.replace(k, v)
    f = tmp_path / "config.toml"
    f.write_text(text)
    return str(f)


def test_config_loads_and_validates(tmp_path):
    c = load_config(write_cfg(tmp_path))
    assert c.mode == "loggen" and c.lots["XAUUSD"] == 0.02 and c.login == 123 and not c.allow_live
    with pytest.raises(ValueError, match="4 tekens"):
        load_config(write_cfg(tmp_path, **{"een-lang-wachtwoord": "abc"}))
    with pytest.raises(ValueError, match="groter dan 1,0"):
        load_config(write_cfg(tmp_path, **{"XAUUSD = 0.02": "XAUUSD = 5.0"}))
    with pytest.raises(ValueError, match="loggen"):
        load_config(write_cfg(tmp_path, **{'mode = "loggen"': 'mode = "alles"'}))


def test_discord_without_webhook_does_nothing():
    assert Discord("").send("test") is False


def test_logbook_newest_first(tmp_path):
    lb = Logbook(str(tmp_path))
    lb.write({"time": "2026-10-20 10:00:00", "kind": "scan", "text": "a"})
    lb.write({"time": "2026-10-21 10:00:00", "kind": "scan", "text": "b"})
    lb.write({"time": "2026-10-21 10:15:00", "kind": "fout", "text": "c"})
    assert [x["text"] for x in lb.tail(10)] == ["c", "b", "a"]


# ------------------------------------------------------------------ resultaten

def closed(setup, market, net, r, pips, t):
    return {"setup": setup, "market": market, "state": "gesloten", "net": net, "r_net": r, "pips": pips,
            "exit_time": t, "key": f"{setup}|{market}|{t}|LONG|1", "t_sig": t, "direction": "LONG",
            "fill_px": 1.1, "exit_px": 1.1, "exit_reason": "TP"}


def test_results_hand():
    o = [closed("Test #1 (FVG)", "EURUSD", 21.5, 1.94, 22.2, "2026-10-21 12:00"),
         closed("Test #1 (FVG)", "GBPUSD", -11.8, -1.06, -11.1, "2026-10-22 12:00"),
         closed("Zone GBPUSD", "GBPUSD", 10.0, 0.9, 9.0, "2026-10-23 12:00"),
         {"setup": "Zone GBPUSD", "market": "GBPUSD", "state": "gevuld"}]
    r = results(o)
    a = r["algemeen"]
    # 3 gesloten: 2 winst, 1 verlies; netto 21,5 − 11,8 + 10 = 19,7; winst 31,5; verlies −11,8; R 1,94−1,06+0,9 = 1,78
    assert (a["trades"], a["winst"], a["verlies"]) == (3, 2, 1)
    assert a["netto"] == pytest.approx(19.7) and a["winst_geld"] == pytest.approx(31.5)
    assert a["verlies_geld"] == pytest.approx(-11.8) and a["totaal_R"] == pytest.approx(1.78)
    assert r["lopend"] == 1
    t1 = r["setups"]["Test #1 (FVG)"]
    assert t1["per_pair"]["EURUSD"]["trades"] == 1 and t1["per_pair"]["XAUUSD"]["trades"] == 0
    assert [round(x[1], 2) for x in t1["curve"]] == [1.94, 0.88]
    assert results(o, since=pd.Timestamp("2026-10-22"))["algemeen"]["trades"] == 2
    assert summarize([])["winrate"] is None


def test_gestopte_setup_amd_telt_niet_mee():
    """Besluit Gitchi 7 dec 2026: AMD gestopt; de resultaten (startpagina) tellen alleen Test #1 en Zone."""
    o = [closed("Test #1 (FVG)", "EURUSD", 21.5, 1.94, 22.2, "2026-10-21 12:00"),
         closed("AMD-extra (#386)", "XAUUSD", -70.0, -1.02, -378.0, "2026-12-03 12:00"),
         {"setup": "AMD-extra (#386)", "market": "EURUSD", "state": "gevuld"}]
    r = results(o)
    assert r["algemeen"]["trades"] == 1 and r["algemeen"]["netto"] == pytest.approx(21.5)
    assert "AMD-extra (#386)" not in r["setups"] and r["lopend"] == 0
    assert set(r["setups"]) == {"Test #1 (FVG)", "Zone GBPUSD"}


# ------------------------------------------------------------------ controle

def bt_row(setup_kind, t, fill, uit, r, limit=1.101):
    return {"markt": "EURUSD", "soort": setup_kind, "t_sig": pd.Timestamp(t), "plan_kind": "limit",
            "plan_richting": "LONG", "plan_anchor": 1.1, "plan_atr": 0.001, "plan_limit": limit,
            "plan_valid_until": pd.Timestamp(t), "plan_valid_bars": 480, "plan_tp": 1.105, "plan_cancel": 1.103,
            "plan_max_rr": 2.0, "plan_close_eod": np.nan, "fill_px": fill, "uitkomst": uit, "r_net": r,
            "status": "gesloten", "vulling": "gevuld"}


def test_control_compares_line_by_line():
    rows = pd.DataFrame([bt_row("FVG", "2026-10-21 10:15", 1.101, "TP", 1.9),
                         bt_row("FVG", "2026-10-21 14:15", 1.1012, "SL", -1.05, limit=1.1012),
                         bt_row("FVG", "2026-10-22 09:00", 1.1015, "SL", -1.05, limit=1.1015)])
    fake_rows_for = lambda bars, mask, rng: rows
    fake_trades = lambda df, name: df if name == "Test #1 (FVG)" else df.iloc[0:0]
    import katsu.live.report as R
    old = R.preset_mask
    R.preset_mask = lambda df, name: np.full(len(df), name == "Test #1 (FVG)")
    try:
        from katsu.live.scan import signal_from_row
        k = [signal_from_row(r, "Test #1 (FVG)").key for _, r in rows.iterrows()]
        live = [  # trade 1 gelijk; trade 2: live TP i.p.v. SL; trade 3 ontbreekt live
            {"key": k[0], "t_sig": "2026-10-21 10:15", "state": "gesloten", "fill_px": 1.10102, "exit_reason": "TP",
             "r_net": 1.80, "commission": -0.7, "swap": 0.0},
            {"key": k[1], "t_sig": "2026-10-21 14:15", "state": "gesloten", "fill_px": 1.1012, "exit_reason": "TP",
             "r_net": 1.9, "commission": -0.7, "swap": 0.0}]
        c = control(live, {}, pd.Timestamp("2026-10-21"), fake_rows_for, fake_trades)
    finally:
        R.preset_mask = old
    st = [t["status"] for t in c["trades"]]
    assert st == ["gelijk", "verschil: uitkomst SL vs TP", "alleen backtest"]
    assert c["trades"][0]["slippage_pips"] == pytest.approx(0.2)         # 1.10102 − 1.10100 = 0,2 pip slechter
    assert c["overeenkomst"] == pytest.approx(1 / 3)
    assert c["signalen"]["gelijk"] == 2 and c["signalen"]["backtest"] == 3


# ------------------------------------------------------------------ dashboard

@pytest.fixture
def client(tmp_path):
    snap = Snapshot()
    snap.set({"now": "2026-10-21 10:00:00", "connected": True, "mode": "orders", "paused": False,
              "account": {"login": 123, "demo": True}, "orders": [], "results_month": results([]),
              "results_all": results([]), "control": {}, "errors": [], "cur": "€"})
    app = make_app(snap, "een-lang-wachtwoord", "x" * 40, Logbook(str(tmp_path)))
    app.config["TESTING"] = True
    return app.test_client(), snap


def test_dashboard_requires_login_and_limits_attempts(client):
    c, _ = client
    assert c.get("/").status_code == 302
    r = c.post("/login", data={"pw": "fout"})
    assert "Fout wachtwoord" in r.get_data(as_text=True)
    for _ in range(4):
        c.post("/login", data={"pw": "fout"})
    assert c.post("/login", data={"pw": "een-lang-wachtwoord"}).status_code == 429     # ook juist wachtwoord: geblokkeerd


def test_dashboard_pages_and_kill_switch_with_csrf(client):
    c, snap = client
    assert c.post("/login", data={"pw": "een-lang-wachtwoord"}).status_code == 302
    for url in ("/", "/resultaten", "/resultaten?p=alles", "/controle", "/log", "/noodknop"):
        r = c.get(url)
        assert r.status_code == 200, url
        assert "katsu live" in r.get_data(as_text=True).lower()
    assert c.post("/noodknop", data={"csrf": "verkeerd"}).status_code == 400
    page = c.get("/noodknop").get_data(as_text=True)
    token = page.split("name='csrf' value='")[1].split("'")[0]
    assert c.post("/noodknop", data={"csrf": token}).status_code == 200
    assert snap.take_requests() == ["kill"]


# ------------------------------------------------------------------ runner

def flat_bars(start, n, px):
    idx = pd.date_range(start, periods=n, freq="15min")
    idx = idx[idx.dayofweek < 5]
    return pd.DataFrame({"open": px, "high": px + 0.0002, "low": px - 0.0002, "close": px, "tickvol": 100,
                         "spread": 2}, index=idx)


def test_runner_refuses_live_account_and_runs_a_round(tmp_path):
    from katsu.live.runner import Runner, next_scan_time
    cfg = load_config(write_cfg(tmp_path))
    with pytest.raises(SystemExit, match="GEEN demo"):
        Runner(cfg, broker=FakeBroker(demo=False), now_fn=lambda: pd.Timestamp("2026-10-21 10:15:10")).start()
    fb = FakeBroker()
    for m, p in (("EURUSD", 1.10), ("GBPUSD", 1.30), ("XAUUSD", 2400.0)):
        fb.bars[m] = flat_bars("2026-10-12", 900, p)
        fb.set_price(m, p, p + 0.00002, "2026-10-21 10:15:05")
    now = pd.Timestamp("2026-10-21 10:15:10")
    r = Runner(cfg, broker=fb, now_fn=lambda: now)
    r.start()
    r.next_scan = now                                      # meteen scannen
    r.once(now)
    assert r.last_scan_done == now and r.mgr.last_scan == "2026-10-21 10:15:00"
    assert os.path.exists(os.path.join(cfg.data_dir, "bars", "EURUSD_M15_live.pkl"))
    assert r.next_scan == pd.Timestamp("2026-10-21 10:30:10")
    assert next_scan_time(pd.Timestamp("2026-10-21 10:30:05")) == pd.Timestamp("2026-10-21 10:30:10")
    snap = r.snap.get()
    assert snap["mode"] == "loggen" and snap["connected"]
    r.snap.request("kill")
    r.once(now + pd.Timedelta(seconds=10))
    assert r.mgr.paused
    kinds = [x["kind"] for x in r.log.tail(50)]
    assert "scan" in kinds and "fout" in kinds                # noodknop wordt als 'fout' (rood) gelogd


def test_dashboard_global_limit_over_many_ips(tmp_path):
    """Kort wachtwoord: ook vanaf veel verschillende IP's samen max. 20 foute pogingen per 24 u."""
    snap = Snapshot()
    snap.set({"orders": [], "results_month": results([]), "results_all": results([])})
    app = make_app(snap, "1234", "x" * 40, Logbook(str(tmp_path)))
    c = app.test_client()
    import katsu.live.web as W
    old = W.time.sleep
    W.time.sleep = lambda s: None
    try:
        for i in range(20):
            c.post("/login", data={"pw": "fout"}, environ_base={"REMOTE_ADDR": f"10.0.0.{i}"})
        r = c.post("/login", data={"pw": "1234"}, environ_base={"REMOTE_ADDR": "10.0.1.1"})
    finally:
        W.time.sleep = old
    assert r.status_code == 429 and "24 uur" in r.get_data(as_text=True)


def test_resultaten_standaard_alles_en_gelogde_signalen_alleen_in_stand_loggen(client):
    c, snap = client
    c.post("/login", data={"pw": "een-lang-wachtwoord"})
    oud = {"id": "T1-GBP-1", "setup": "Test #1 (FVG)", "market": "GBPUSD", "direction": "SHORT", "state": "gesloten",
           "exit_time": "2026-10-29 12:20:35", "fill_px": 1.33258, "exit_px": 1.33029, "exit_reason": "TP",
           "r_net": 1.95, "net": 19.91, "pips": 22.9, "t_sig": "2026-10-29 06:15:00"}
    log = {"id": "ZONE-GBP-1", "key": "k", "setup": "Zone GBPUSD", "market": "GBPUSD", "direction": "LONG",
           "state": "log", "t_sig": "2026-10-28 14:45:00", "kind": "limit", "limit": 1.32811, "sl": 1.32736, "tp": None,
           "valid_until": None, "valid_bars": None, "lot": 0.1}
    snap.set({**snap.get(), "orders": [oud, log], "results_all": results([oud]), "results_month": results([])})
    page = c.get("/resultaten").get_data(as_text=True)
    assert "+1.95R" in page or "+1,95R" in page                     # oktober-trade staat er standaard bij
    assert "Laatste signalen" not in c.get("/").get_data(as_text=True)    # stand orders: geen gelogde signalen
    snap.set({**snap.get(), "mode": "loggen"})
    assert "Laatste signalen" in c.get("/").get_data(as_text=True)


def test_nu_toont_netto_totaal_niet_deze_maand(client):
    c, snap = client
    c.post("/login", data={"pw": "een-lang-wachtwoord"})
    okt = {"id": "a", "setup": "Test #1 (FVG)", "market": "GBPUSD", "direction": "SHORT", "state": "gesloten",
           "exit_time": "2026-10-29 12:20:35", "r_net": 1.95, "net": 19.91, "pips": 22.9}
    nov = {**okt, "id": "b", "exit_time": "2026-11-04 07:51:45", "r_net": 0.65, "net": 70.45}
    snap.set({**snap.get(), "orders": [okt, nov], "results_all": results([okt, nov]), "results_month": results([nov])})
    page = c.get("/").get_data(as_text=True)
    assert "netto totaal" in page and "netto deze maand" not in page
    assert "90.36" in page or "90,36" in page                       # 19,91 + 70,45 = 90,36 (= demo-saldo − 5.000)


def test_control_gelogde_signalen_tellen_niet_mee():
    # Zelfde 3 backtest-trades; trade 3 hoort bij een signaal uit de stand loggen (state "log") -> telt niet mee.
    rows = pd.DataFrame([bt_row("FVG", "2026-10-21 10:15", 1.101, "TP", 1.9),
                         bt_row("FVG", "2026-10-21 14:15", 1.1012, "SL", -1.05, limit=1.1012),
                         bt_row("FVG", "2026-10-22 09:00", 1.1015, "SL", -1.05, limit=1.1015)])
    import katsu.live.report as R
    old = R.preset_mask
    R.preset_mask = lambda df, name: np.full(len(df), name == "Test #1 (FVG)")
    try:
        from katsu.live.scan import signal_from_row
        k = [signal_from_row(r, "Test #1 (FVG)").key for _, r in rows.iterrows()]
        live = [{"key": k[0], "t_sig": "2026-10-21 10:15", "state": "gesloten", "fill_px": 1.10102, "exit_reason": "TP",
                 "r_net": 1.80, "commission": -0.7, "swap": 0.0},
                {"key": k[1], "t_sig": "2026-10-21 14:15", "state": "gesloten", "fill_px": 1.1012, "exit_reason": "TP",
                 "r_net": 1.9, "commission": -0.7, "swap": 0.0},
                {"key": k[2], "t_sig": "2026-10-22 09:00", "state": "log", "fill_px": None}]
        c = control(live, {}, pd.Timestamp("2026-10-21"), lambda b, m, g: rows,
                    lambda df, name: df if name == "Test #1 (FVG)" else df.iloc[0:0])
    finally:
        R.preset_mask = old
    assert [t["status"] for t in c["trades"]] == ["gelijk", "verschil: uitkomst SL vs TP", R.LOG_STATUS]
    assert c["n_trades"] == 2 and c["n_gelijk"] == 1 and c["overeenkomst"] == pytest.approx(1 / 2)   # was 1/3


def test_runner_analyse_schrijft_en_een_fout_stopt_katsu_niet(tmp_path, monkeypatch):
    """KATSU Analyse: draait elk uur na de scan; een fout in de analyse wordt alleen gelogd, KATSU loopt door."""
    import json
    from katsu import analyse as AN
    from katsu.live.runner import Runner
    cfg = load_config(write_cfg(tmp_path))
    fb = FakeBroker()
    for m, p in (("EURUSD", 1.10), ("GBPUSD", 1.30), ("XAUUSD", 2400.0)):
        fb.bars[m] = flat_bars("2026-10-12", 900, p)
        fb.set_price(m, p, p + 0.00002, "2026-10-21 10:15:05")
    now = pd.Timestamp("2026-10-21 10:15:10")
    r = Runner(cfg, broker=fb, now_fn=lambda: now)
    r.start()
    started = []
    monkeypatch.setattr(r, "start_analyse", lambda t: started.append(t))
    r.next_scan = now
    r.once(now)
    assert started == [now]                                  # na de scan gestart (draadje, hier onderschept)
    monkeypatch.undo()
    r.start_analyse(now, background=False)                   # echt rekenen, zonder draadje
    out = json.load(open(os.path.join(cfg.data_dir, "analyse.json"), encoding="utf-8"))
    assert set(out["setups"]) == {"T1", "AMD", "ZONE"} and out["berekend"] == str(now)
    assert r.analyse_busy is False
    # nu een kapotte analyse: geen uitzondering naar buiten, alleen een 'info'-regel in het logboek
    monkeypatch.setattr(AN, "build", lambda *a, **k: 1 / 0)
    r.start_analyse(now + pd.Timedelta(hours=1), background=False)
    assert r.analyse_busy is False
    texts = [x["text"] for x in r.log.tail(50) if x["kind"] == "info"]
    assert any("analyse mislukt" in t and "KATSU draait gewoon door" in t for t in texts)
    before = {k: v.state for k, v in r.mgr.orders.items()}
    r.once(now + pd.Timedelta(seconds=10))                   # de gewone ronde loopt gewoon verder
    assert {k: v.state for k, v in r.mgr.orders.items()} == before


def test_controle_negeert_gestopte_setup_na_de_stop():
    """AMD gestopt op 07-12 19:00 server: signalen van daarna zijn geen 'alleen backtest'; die van ervoor tellen nog."""
    rows = pd.DataFrame([bt_row("AMD", "2026-12-03 11:00", 1.101, "SL", -1.0),
                         bt_row("AMD", "2026-12-08 11:00", 1.102, "TP", 1.0, limit=1.102)])
    import katsu.live.report as R
    old = R.preset_mask
    R.preset_mask = lambda df, name: np.full(len(df), name == "AMD-extra (#386)")
    try:
        from katsu.live.scan import signal_from_row
        k = [signal_from_row(r, "AMD-extra (#386)").key for _, r in rows.iterrows()]
        live = [{"key": k[0], "setup": "AMD-extra (#386)", "t_sig": "2026-12-03 11:00", "state": "gesloten",
                 "fill_px": 1.101, "exit_reason": "SL", "r_net": -1.0, "commission": -0.7, "swap": 0.0}]
        c = control(live, {}, pd.Timestamp("2026-10-21"), lambda b, m, r: rows,
                    lambda df, name: df if name == "AMD-extra (#386)" else df.iloc[0:0])
    finally:
        R.preset_mask = old
    assert [t["status"] for t in c["trades"]] == ["gelijk"]
    assert c["signalen"]["backtest"] == 1 and c["signalen"]["alleen_backtest"] == []


def test_scan_geeft_geen_signalen_meer_voor_een_gestopte_setup():
    from katsu.live import scan as S
    rows = pd.DataFrame([dict(bt_row("AMD", t, np.nan, None, np.nan), status="niet_gevuld") for t in
                         ("2026-12-07 18:45", "2026-12-07 19:15")])
    old = S.preset_mask
    S.preset_mask = lambda df, name: np.full(len(df), name == "AMD-extra (#386)")
    try:
        sigs, missed, _ = S.scan({}, pd.Timestamp("2026-12-07 18:00"), pd.Timestamp("2026-12-07 20:00"),
                                 rows_for=lambda b, m, r: rows)
    finally:
        S.preset_mask = old
    assert [str(s.t_sig) for s in sigs] == ["2026-12-07 18:45:00"]      # alleen vóór de stop (19:00 server)


def test_startpagina_niet_doorgegaan_en_geen_amd(client):
    """Startpagina: totaal = alleen Test #1 + Zone (echte MT5-trades); blok 'Niet doorgegaan op MT5' ter info."""
    c, snap = client
    c.post("/login", data={"pw": "een-lang-wachtwoord"})
    orders = [closed("Test #1 (FVG)", "EURUSD", 21.5, 1.94, 22.2, "2026-12-01 12:00"),
              closed("AMD-extra (#386)", "XAUUSD", -70.0, -1.02, -378.0, "2026-12-03 12:00"),
              {"key": "kb", "setup": "Test #1 (FVG)", "market": "GBPUSD", "state": "geblokkeerd", "t_sig": "2026-12-03 15:45"}]
    ctrl = {"trades": [
        {"key": "kb", "setup": "T1", "markt": "GBPUSD", "t_sig": "2026-12-03 15:45", "richting": "SHORT", "bt_fill": 1.29768,
         "bt_uit": "TP", "bt_R": 1.80, "live_fill": None, "live_uit": None, "live_R": None, "slippage_pips": None,
         "commissie": None, "swap": None, "status": "alleen backtest"},
        {"key": "ka", "setup": "AMD", "markt": "XAUUSD", "t_sig": "2026-12-03 11:00", "richting": "SHORT", "bt_fill": 1.0,
         "bt_uit": "SL", "bt_R": -1.0, "live_fill": 1.0, "live_uit": "SL", "live_R": -1.02, "slippage_pips": 0.0,
         "commissie": -0.1, "swap": 0.0, "status": "gelijk"},
        {"key": "kl", "setup": "T1", "markt": "XAUUSD", "t_sig": "2026-12-10 02:30", "richting": "SHORT", "bt_fill": 3820.25,
         "bt_uit": "TP", "bt_R": 2.00, "live_fill": None, "live_uit": None, "live_R": None, "slippage_pips": None, "commissie": None, "swap": None, "status": "stand loggen (telt niet mee)"},
        {"key": "kw", "setup": "T1", "markt": "EURUSD", "t_sig": "2026-10-22 09:15", "richting": "LONG", "bt_fill": 1.1,
         "bt_uit": "SL", "bt_R": -1.0, "live_fill": None, "live_uit": None, "live_R": None, "slippage_pips": None, "commissie": None, "swap": None, "status": "stand loggen (telt niet mee)"}], "overeenkomst": 0.5, "n_trades": 2, "n_gelijk": 1}
    s = snap.get()
    s.update(results_all=results(orders), control=ctrl, orders=orders[:2], states={"kb": "geblokkeerd"})
    snap.set(s)
    html = c.get("/").get_data(as_text=True)          # 'orders' in de snapshot bevat de geblokkeerde order niet
    assert "netto totaal · Test #1 + Zone" in html and "+€21,50" in html and "−€70" not in html
    assert "Niet doorgegaan op MT5" in html and "geblokkeerd" in html and "+1.80R" in html
    assert ">AMD<" not in html
    assert "stand loggen (geen order naar MT5)" in html and "+2.00R" in html      # 10-12: stand loggen per ongeluk
    assert "22-10" not in html.split("Niet doorgegaan")[1]                        # de bewuste logweek niet
    assert "+€21,50" in html                                                      # totaal blijft alleen echte trades
    # stand loggen per ongeluk telt mee (17 dec): dan staat hij niet meer bij 'niet doorgegaan', wel bij het totaal
    v = {"key": "kl", "setup": "Test #1 (FVG)", "market": "XAUUSD", "direction": "SHORT", "state": "gesloten",
         "virtueel": True, "r_net": 2.0, "net": 46.5, "exit_time": "2026-12-10 09:00", "fill_px": 3820.25,
         "exit_px": 3770.03, "exit_reason": "TP", "pips": 502.2, "commission": 0.0, "swap": 0.0}
    s = snap.get()
    s.update(results_all=results(orders + [v]), virtueel=[v])
    snap.set(s)
    html = c.get("/").get_data(as_text=True)
    assert "+€68,00" in html and "Incl. 1 trade(s) uit de stand loggen per ongeluk" in html
    assert "stand loggen (geen order naar MT5)" not in html
    assert "· stand loggen" in c.get("/resultaten").get_data(as_text=True)
    ctl = c.get("/controle").get_data(as_text=True)
    assert "<td>AMD</td>" not in ctl and "AMD (gestopt op 07-12)" in ctl          # AMD-rij verborgen, telt wel mee


def test_stand_loggen_per_ongeluk_telt_mee_als_backtest_trade():
    """Besluit Gitchi 17 dec 2026: signalen uit de stand loggen vanaf 08-12 22:00 server tellen mee in het totaal,
    met de R van de backtest en bedrag = R × risico in geld (MT5). Logweek (okt) en lopende trades niet."""
    from katsu.live.report import accidental_log_trades
    key = "Test #1 (FVG)|XAUUSD|2026-12-10 02:30|SHORT|3820.254720"
    ctrl = {"trades": [
        {"key": key, "setup": "T1", "markt": "XAUUSD", "t_sig": "2026-12-10 02:30", "richting": "SHORT",
         "bt_fill": 3820.25, "bt_sl": 3845.36, "bt_uit": "TP", "bt_R": 2.0, "bt_exit": "2026-12-10 09:00",
         "bt_exit_px": 3770.03, "status": "stand loggen (telt niet mee)"},
        {"key": "Test #1 (FVG)|EURUSD|2026-12-17 11:45|LONG|1.1", "setup": "T1", "markt": "EURUSD", "t_sig": "2026-12-17 11:45",
         "richting": "LONG", "bt_fill": 1.1, "bt_sl": 1.099, "bt_uit": "loopt", "bt_R": None, "bt_exit": None,
         "status": "stand loggen (telt niet mee)"},
        {"key": "Test #1 (FVG)|EURUSD|2026-10-22 09:15|LONG|1.1", "setup": "T1", "markt": "EURUSD", "t_sig": "2026-10-22 09:15",
         "richting": "LONG", "bt_fill": 1.1, "bt_sl": 1.099, "bt_uit": "SL", "bt_R": -1.0, "bt_exit": "2026-10-22 12:00",
         "status": "stand loggen (telt niet mee)"}]}
    orders = [{"key": key, "lot": 0.01, "state": "log"}]
    # risico: 0,01 lot goud, 25,11 $ afstand = 25,11 $ -> in EUR (koers 1,08 als voorbeeld) = 23,25
    virt = accidental_log_trades(ctrl, orders, lambda m, d, lot, px, sl: -abs(px - sl) * lot * 100 / 1.08)
    assert len(virt) == 1
    v = virt[0]
    assert v["virtueel"] and v["state"] == "gesloten" and v["r_net"] == 2.0
    assert v["risk_money"] == pytest.approx(23.25, abs=0.01) and v["net"] == pytest.approx(46.50, abs=0.02)
    assert v["pips"] == pytest.approx((3820.25 - 3770.03) / 0.1)       # short: winst = fill - exit, goud-pip 0,1
    r = results([closed("Test #1 (FVG)", "EURUSD", 21.5, 1.94, 22.2, "2026-12-01 12:00")] + virt)
    assert r["algemeen"]["trades"] == 2 and r["algemeen"]["netto"] == pytest.approx(21.5 + 46.50, abs=0.02)
    assert r["setups"]["Test #1 (FVG)"]["per_pair"]["XAUUSD"]["trades"] == 1


def test_stand_staat_bovenaan_en_loggen_is_rood(client):
    c, snap = client
    c.post("/login", data={"pw": "een-lang-wachtwoord"})
    s = snap.get()
    s.update(mode="orders")
    snap.set(s)
    html = c.get("/").get_data(as_text=True)
    assert ">orders</b>" in html and "geen orders naar MT5" not in html
    s.update(mode="loggen")
    snap.set(s)
    for page in ("/", "/resultaten", "/controle"):
        html = c.get(page).get_data(as_text=True)
        assert "LOGGEN · geen orders naar MT5" in html                   # in de kop van elke pagina
    html = c.get("/").get_data(as_text=True)
    assert "banner red'>Stand <b>loggen</b>" in html and 'mode = "orders"' in html
