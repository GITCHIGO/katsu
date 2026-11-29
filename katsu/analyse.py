"""
KATSU Analyse — "de ogen" (docs/analyse_spec.md).

Volgt per trade het koerspad na de vulling, in R t.o.v. het risico bij de vulling, op M15-candles (servertijd):
- R-niveaus 0,25R … 3,0R: welk niveau werd geraakt vóór de koers −1R (de SL) raakte?
- MFE vóór de SL (hoogste R vóór −1R), MAE vóór de TP (diepste R vóór de TP), hoe ver de koers na de TP nog liep.
- Echte trades (gesloten) en schaduwtrades (geannuleerd, geblokkeerd, gelogd: wat had het plan gedaan?).
Alleen lezen en rekenen. Verandert NIETS aan KATSU of de orders.

Conventies (zoals de backtest, voorzichtig):
- Het pad begint op de candle NA de vulcandle (binnen de vulcandle is de volgorde onbekend).
- Raakt één candle zowel het niveau als −1R: "onzeker", telt als SL eerst.
- Candles zijn BID-prijzen; de spread zit in de kosten (cost_r), niet in het pad.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from katsu.execution import M1, OrderPlan, simulate

GRID = np.round(np.arange(0.25, 3.0001, 0.05), 2)          # 0,25R … 3,0R
WAT_ALS = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0)
WINDOW = pd.Timedelta(days=14)                               # max. looptijd van KATSU-trades
WIDE = 1.10                                                  # wat-als: SL 10 % verder
NA_TP = 96                                                   # 24 u aan M15-candles na de TP
STEP = pd.Timedelta("15min")
SCHADUW = ("geannuleerd", "geblokkeerd", "log", "gemist")      # signalen zonder echte trade
HISTORIEK = __import__("os").path.join(__import__("os").path.dirname(__file__), "analyse_historiek.json")
SETUP_KORT = {"Test #1 (FVG)": "T1", "AMD-extra (#386)": "AMD", "Zone GBPUSD": "ZONE"}


# ------------------------------------------------------------------ pad en metingen (puur, testbaar)

def path(bars: pd.DataFrame, fill_time, fill_px: float, sl_px: float, direction: str,
         end_time=None, spread=None) -> tuple[np.ndarray, np.ndarray, np.ndarray, bool]:
    """(hoog_R, laag_R, slot_R, afgekapt) per candle na de vulcandle tot end_time (exclusief; standaard vulling + 14 d).
    Zoals de motor: een LONG sluit op de BID (candle zelf), een SHORT op de ASK (candle + spread in prijs).
    afgekapt = True als de data ophoudt vóór het einde van het venster."""
    risk = abs(fill_px - sl_px)
    if not risk > 0:
        return np.array([]), np.array([]), np.array([]), True
    t0 = pd.Timestamp(fill_time).floor("15min") + STEP       # eerste candle na de vulcandle
    t1 = pd.Timestamp(end_time) if end_time is not None else pd.Timestamp(fill_time) + WINDOW
    sel = np.asarray((bars.index >= t0) & (bars.index < t1))
    w = bars[sel]
    h, lo, c = (w[k].to_numpy(float) for k in ("high", "low", "close"))
    if str(direction).upper() == "LONG":                     # backtest schrijft 'long'/'short', live 'LONG'/'SHORT'
        hi_r, lo_r, cl_r = (h - fill_px) / risk, (lo - fill_px) / risk, (c - fill_px) / risk
    else:
        sp = np.zeros(len(w)) if spread is None else np.asarray(spread, float)[sel]
        hi_r, lo_r, cl_r = (fill_px - lo - sp) / risk, (fill_px - h - sp) / risk, (fill_px - c - sp) / risk
    cut = len(bars) == 0 or bars.index[-1] < t1 - STEP
    return hi_r, lo_r, cl_r, bool(cut)


def own_outcome(hi_r, lo_r, tp_r, sl_in_fill_bar=False) -> str | None:
    """Zelfcontrole: wat zegt het pad bij de eigen TP van de trade? TP / SL / open."""
    if sl_in_fill_bar:
        return "SL"
    if tp_r is None:
        return None
    return {"up": "TP", "down": "SL", "onzeker": "SL", "geen": "open"}[first_touch(hi_r, lo_r, tp_r)[0]]


def first_touch(hi_r: np.ndarray, lo_r: np.ndarray, up: float, down: float = -1.0) -> tuple[str, int | None]:
    """Wat raakt de koers eerst: +up ('up'), down ('down'), beide in één candle ('onzeker') of geen van beide ('geen')."""
    hu = np.flatnonzero(hi_r >= up - 1e-12)
    hd = np.flatnonzero(lo_r <= down + 1e-12)
    iu = int(hu[0]) if len(hu) else None
    idn = int(hd[0]) if len(hd) else None
    if iu is None and idn is None:
        return "geen", None
    if idn is None or (iu is not None and iu < idn):
        return "up", iu
    if iu is not None and iu == idn:
        return "onzeker", iu
    return "down", idn


def metrics(hi_r: np.ndarray, lo_r: np.ndarray, tp_r: float | None, sl_in_fill_bar: bool = False,
            cl_r: np.ndarray | None = None) -> dict:
    """Metingen van één pad. tp_r = afstand tot de TP van de trade in R (None = onbekend).
    sl_in_fill_bar: de SL werd al in de vulcandle geraakt (dan is elk niveau 'SL eerst')."""
    if sl_in_fill_bar:
        return {"niveaus": "d" * len(GRID), "niveaus_breed": "d" * len(GRID), "r_max_voor_sl": 0.0, "onzeker": False, "mae_voor_tp": None,
                "na_tp": None, "laatste_r": -1.0, "sl_geraakt": True}
    codes = []
    for lvl in GRID:
        res, _ = first_touch(hi_r, lo_r, float(lvl))
        codes.append({"up": "u", "down": "d", "onzeker": "o", "geen": "g"}[res])
    # wat-als SL 10 % verder: nieuw risico = 1,1 × oud; TP x nieuwe R = 1,1·x oude R, SL op −1,1 oude R.
    # (SL in de vulcandle blijft voorzichtig 'SL eerst', ook voor de bredere SL: binnen die candle weten we niets)
    wide = []
    for lvl in GRID:
        res, _ = first_touch(hi_r, lo_r, float(lvl) * WIDE, -WIDE)
        wide.append({"up": "u", "down": "d", "onzeker": "o", "geen": "g"}[res])
    hd = np.flatnonzero(lo_r <= -1.0 + 1e-12)
    isl = int(hd[0]) if len(hd) else len(hi_r)
    before = hi_r[:isl]
    r_max = max(float(before.max()), 0.0) if len(before) else 0.0     # nooit in winst = 0
    onzeker = bool(isl < len(hi_r) and hi_r[isl] > max(r_max, 0.0))
    mae = na_tp = None
    if tp_r is not None and tp_r > 0:
        hu = np.flatnonzero(hi_r >= tp_r - 1e-12)
        if len(hu) and (not len(hd) or hu[0] < hd[0]):
            itp = int(hu[0])
            mae = float(min(lo_r[:itp + 1].min(), 0.0))
            after = hi_r[itp + 1:itp + 1 + NA_TP]
            na_tp = float(max(after.max() - tp_r, 0.0)) if len(after) else None
    ends = cl_r if cl_r is not None else lo_r                 # zonder slotkoersen: voorzichtig de low
    last = -1.0 if len(hd) else float(ends[-1]) if len(ends) else 0.0
    return {"niveaus": "".join(codes), "niveaus_breed": "".join(wide), "r_max_voor_sl": round(r_max, 3), "onzeker": onzeker,
            "mae_voor_tp": None if mae is None else round(mae, 3), "na_tp": None if na_tp is None else round(na_tp, 3),
            "laatste_r": round(last, 3), "sl_geraakt": bool(len(hd))}


def level_result(rec: dict, lvl: float, wide: bool = False) -> float | None:
    """Resultaat in R (vóór kosten) als de TP op lvl had gestaan. None = loopt nog (pad afgekapt, niets geraakt).
    wide = True: met een SL die 10 % verder ligt (R dan in het nieuwe, grotere risico)."""
    i = int(np.argmin(np.abs(GRID - lvl)))
    c = rec["niveaus_breed" if wide else "niveaus"][i]
    if c == "u":
        return float(GRID[i])
    if c in ("d", "o"):
        return -1.0
    if rec.get("afgekapt"):
        return None
    last = rec.get("laatste_r", 0.0)
    return last / WIDE if wide else last


def summarize(recs: list[dict]) -> dict:
    """Samenvatting van een groep trades: % niveau geraakt vóór SL, verwachte R per vaste TP (na kosten), MFE/MAE."""
    n = len(recs)
    out = {"n": n}
    if n == 0:
        return out
    pct, ev = [], []
    for lvl in GRID:
        res = [level_result(r, lvl) for r in recs]
        hit = [x for x in res if x is not None]
        pct.append(round(100 * sum(x > 0 for x in hit) / len(hit), 1) if hit else None)
        net = [x - r.get("cost_r", 0.0) for x, r in zip(res, recs) if x is not None]
        ev.append(round(float(np.mean(net)), 3) if net else None)
    out["pct_geraakt"] = pct
    out["ev_per_tp"] = ev
    out["wat_als"] = {str(l): ev[int(np.argmin(np.abs(GRID - l)))] for l in WAT_ALS}
    breed = {}
    for l in WAT_ALS:
        res = [level_result(r, l, wide=True) for r in recs]
        net = [x - r.get("cost_r", 0.0) / WIDE for x, r in zip(res, recs) if x is not None]   # kosten in het grotere risico
        breed[str(l)] = round(float(np.mean(net)), 3) if net else None
    out["wat_als_sl_breder"] = breed
    # mediaan: één trade die 90R doorloopt mag het beeld niet bepalen
    out["med_r_max_voor_sl"] = round(float(np.median([r["r_max_voor_sl"] for r in recs])), 3)
    maes = [r["mae_voor_tp"] for r in recs if r.get("mae_voor_tp") is not None]
    out["gem_mae_winnaars"] = round(float(np.mean(maes)), 3) if maes else None
    out["winnaars_dicht_bij_sl"] = (round(100 * sum(m <= -0.75 for m in maes) / len(maes), 1) if maes else None)
    nat = [r["na_tp"] for r in recs if r.get("na_tp") is not None]
    out["med_na_tp"] = round(float(np.median(nat)), 3) if nat else None
    chk = [r["pad_uitkomst"] == r["uitkomst"] for r in recs if r.get("pad_uitkomst") in ("TP", "SL")
           and r.get("uitkomst") in ("TP", "SL")]
    out["pad_klopt"] = round(100 * sum(chk) / len(chk), 1) if chk else None
    real = [r["r_echt"] for r in recs if r.get("r_echt") is not None]
    out["gem_r_echt"] = round(float(np.mean(real)), 3) if real else None
    out["onzeker"] = sum(bool(r.get("onzeker")) for r in recs)
    # toetsregel (brein): verbetering per vaste TP t.o.v. wat de trade echt deed, met t geclusterd per week
    if all(r.get("r_echt") is not None for r in recs):
        from katsu.dashboard_calc import clustered_t
        weeks = np.array([r.get("week") or (str(pd.Timestamp(r["fill_time"]).to_period("W")) if r.get("fill_time")
                                            else f"#{i}") for i, r in enumerate(recs)])
        ver, tv = [], []
        for lvl in GRID:
            res = [level_result(r, lvl) for r in recs]
            keep = [i for i, x in enumerate(res) if x is not None]
            d = np.array([res[i] - recs[i].get("cost_r", 0.0) - recs[i]["r_echt"] for i in keep])
            ver.append(round(float(d.mean()), 3) if len(d) else None)
            t = clustered_t(d, weeks[keep]) if len(d) >= 2 else float("nan")
            tv.append(round(t, 2) if np.isfinite(t) else None)
        out["verbetering_per_tp"] = ver
        out["t_verbetering"] = tv
    return out


# ------------------------------------------------------------------ live: echte en schaduwtrades

def _window_end(o: dict, fill_time) -> pd.Timestamp | None:
    """AMD sluit op de dag zelf (servermiddernacht, zoals de backtest): het venster eindigt dan; anders 14 dagen."""
    if o.get("close_eod"):
        return pd.Timestamp(fill_time).normalize() + pd.Timedelta(days=1)
    return None


def _cost_r(ins, risk: float, real: dict | None = None) -> float:
    """Kosten die NIET in het pad zitten (de spread zit er al in: vulling op de ask/bid, pad op bid/ask).
    Echte trade: commissie + swap van de broker / risico in geld. Schaduw: commissie + slippage van het instrument."""
    if real and real.get("risk_money"):
        return float(-((real.get("commission") or 0.0) + (real.get("swap") or 0.0)) / real["risk_money"])
    return float((ins.commission + ins.slip) / risk) if risk > 0 else 0.0


def _ins_for(o: dict, ins):
    """Zoals de backtest: geen minimum-SL; AMD sluit op de dagclose zonder maximumduur."""
    ins = replace(ins, min_sl_atr=0.0)
    return replace(ins, max_hold_days=None, close_eod=True) if o.get("close_eod") else ins


def shadow_trade(o: dict, bars: pd.DataFrame, ins):
    """Het signaal zonder annuleerregel en zonder 'één tegelijk' door de motor (simulate) gestuurd."""
    p = shadow_plan(o, bars)
    if p is None:
        return None
    d = M1(bars, ins)
    tr = simulate(p, d, ins)
    if tr.status == "gesloten" and o.get("tp_mode") == "zone_bij_vulling" and o.get("leg_high") is not None:
        # Zone: de TP wordt pas bij de vulling bepaald (uiterste van het vertrekbeen tot vóór de vulcandle)
        from katsu.live.levels import zone_tp_plan
        seg = bars[(bars.index >= pd.Timestamp(o["t_sig"])) & (bars.index < pd.Timestamp(tr.entry_time).floor("15min"))]
        tp = zone_tp_plan(o["direction"], float(o["leg_high"]), seg["high"].to_numpy(), seg["low"].to_numpy())
        tr = simulate(replace(p, tp_price=float(tp), max_rr=2.0), d, ins)
    return tr


def shadow_plan(o: dict, bars: pd.DataFrame) -> OrderPlan | None:
    """Het orderplan van een signaal zonder annuleerregel (wat het plan zelf zou doen)."""
    t = pd.Timestamp(o["t_sig"])
    i = bars.index.searchsorted(t)
    if i >= len(bars):
        return None
    if o.get("valid_until"):
        vu = pd.Timestamp(o["valid_until"])
    else:
        vu = bars.index[min(i + int(o.get("valid_bars") or 480), len(bars) - 1)] + STEP
    kind = o.get("kind") or ("limit" if o.get("limit") is not None else "market")
    return OrderPlan(o["direction"], t, kind, float(o["anchor"]), float(o["atr"] or 0.0),
                     None if o.get("limit") is None else float(o["limit"]), vu if kind != "market" else None,
                     market=o["market"], tp_price=None if o.get("tp_plan") is None else float(o["tp_plan"]),
                     cancel_price=None, max_rr=o.get("max_rr") or 2.0)


def live_records(orders: list[dict], bars_by_market: dict, ins_by_market: dict) -> list[dict]:
    """Records voor alle echte trades (gesloten) en schaduwtrades (geannuleerd, geblokkeerd, gelogd, gemist)."""
    recs = []
    spreads = {}
    for o in orders:
        m = o.get("market")
        bars = bars_by_market.get(m)
        if bars is None or len(bars) == 0 or m not in ins_by_market:
            continue
        ins = _ins_for(o, ins_by_market[m])
        if m not in spreads:
            spreads[m] = M1(bars, ins).sp
        base = {"id": o["id"], "setup": SETUP_KORT.get(o["setup"], o["setup"]), "markt": m, "richting": o["direction"],
                "t_sig": str(o["t_sig"])}
        try:
            if o["state"] == "gesloten" and o.get("fill_px") is not None and o.get("sl") is not None:
                fill, sl, tp = float(o["fill_px"]), float(o["sl"]), o.get("tp")
                ft, et = pd.Timestamp(o["fill_time"]), pd.Timestamp(o["exit_time"])
                soort, extra, reason = "echt", {"r_echt": o.get("r_net")}, o.get("exit_reason")
            elif o["state"] in SCHADUW:
                tr = shadow_trade(o, bars, ins)
                if tr is None or tr.status != "gesloten":
                    continue
                fill, sl, tp, ft, et = tr.fill, tr.sl, tr.tp, pd.Timestamp(tr.entry_time), pd.Timestamp(tr.exit_time)
                soort, extra, reason = "schaduw", {"reden": o["state"], "r_echt": None, "r_motor": tr.r_net}, tr.exit_reason
            else:
                continue
            risk = abs(fill - sl)
            tp_r = abs(float(tp) - fill) / risk if tp is not None and risk > 0 else None
            in_fill = reason == "SL" and et.floor("15min") == ft.floor("15min")
            hi, lo, cl, cut = path(bars, ft, fill, sl, o["direction"], _window_end(o, ft), spreads[m])
            pad = own_outcome(hi, lo, tp_r, in_fill)        # zelfcontrole: zegt het pad hetzelfde als de echte uitkomst?
            recs.append({**base, "soort": soort, **extra, "fill_time": str(ft), "exit_time": str(et), "uitkomst": reason,
                         "pad_uitkomst": pad, "tp_r": None if tp_r is None else round(tp_r, 3),
                         "cost_r": round(_cost_r(ins, risk, o if soort == "echt" else None), 4),
                         "afgekapt": cut, **metrics(hi, lo, tp_r, in_fill, cl)})
        except Exception as ex:                             # één kapotte order mag de rest niet tegenhouden
            recs.append({**base, "soort": "fout", "fout": repr(ex)[:200]})
    return recs


def build(orders: list[dict], bars_by_market: dict, ins_by_market: dict, now, historiek: dict | None = None) -> dict:
    """Volledige analyse: records + samenvatting per setup (echt, schaduw, samen) + historische referentie."""
    recs = live_records(orders, bars_by_market, ins_by_market)
    ok = [r for r in recs if r.get("soort") in ("echt", "schaduw")]
    setups = {}
    for s in ("T1", "AMD", "ZONE"):
        mine = [r for r in ok if r["setup"] == s]
        setups[s] = {"echt": summarize([r for r in mine if r["soort"] == "echt"]),
                     "schaduw": summarize([r for r in mine if r["soort"] == "schaduw"]),
                     "samen": summarize(mine)}
        if historiek and s in historiek:
            setups[s]["historiek"] = historiek[s]
    return {"berekend": str(now), "grid": [float(x) for x in GRID], "wat_als_niveaus": list(WAT_ALS),
            "setups": setups, "trades": recs, "fouten": [r for r in recs if r.get("soort") == "fout"]}


def write(res: dict, out_path: str) -> None:
    """Schrijft analyse.json veilig weg (eerst een tijdelijk bestand, dan vervangen)."""
    import json
    import os
    from katsu.live.fsutil import replace_retry
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    tmp = out_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, default=str)
    replace_retry(tmp, out_path)


def load_historiek(path: str) -> dict | None:
    """De historische referentie (scripts/analyse_historiek.py) per setup; None als het bestand ontbreekt."""
    import json
    import os
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
