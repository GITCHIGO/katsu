"""
Combinatie-check over alle strategieën (besluit Gitchi 2 jan 2027): elke trade opnieuw uitgevoerd met een ander
TP/SL-raster, plus vaste context bij de instap (D1-trend mee/tegen/neutraal, volatiliteitsregime). Alleen onderzoek.

- De instap blijft exact dezelfde (tijd, richting, vulprijs). Alleen de uitstap verandert: SL = k × R-eenheid van de
  strategie, TP = tp × de nieuwe SL (of geen TP), uiterlijk tot de tijdslimiet van de strategie ("cap").
- De uitvoering doet de KATSU-motor (katsu.execution.simulate) op M15, met SL eerst en alle kosten; swap met
  driedubbele woensdag (zoals ronde 7).
- Context op de instap, alleen met gesloten data: D1 = vorige afgesloten serverdag.
  · D1-trend: close t.o.v. SMA(50) D1; binnen 0,5 × ATR(14) D1 = neutraal; anders mee of tegen de trade.
  · Volatiliteit: ATR(14) D1 / gemiddelde ATR(14) D1 van de 100 dagen ervoor: < 0,85 laag · 0,85–1,15 normaal · > 1,15 hoog.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from katsu.execution import M1, OrderPlan, simulate
from katsu.ronde7 import atr_arr
from scripts.atr_uitbraak_run import swap_fix
from scripts.dashboard_build import INS, placebo_plan

FAR = 1e4          # "geen TP": TP 10 000 R ver
Q = pd.Timedelta("15min")


def variants(kind: str):
    """TP/SL-raster per soort strategie. (label, k, tp); k = None → oorspronkelijke uitstap (geen herberekening)."""
    tps = [(1.0, "1R"), (1.5, "1,5R"), (2.0, "2R"), (3.0, "3R"), (None, "geen TP")]
    if kind == "geen":
        return [("origineel", None, None)]
    if kind == "signaal_sl":                            # eigen SL + signaal-uitstap: SL blijft, alleen TP erbij
        return [("origineel", None, None)] + [(f"SL 1× · TP {t}", 1.0, v) for v, t in tps[:-1]]
    out = [("origineel", None, None)]
    for k in (1.0, 1.5):
        out += [(f"SL {'1' if k == 1 else '1,5'}× · {('TP ' + t) if v else t}", k, v) for v, t in tps]
    return out


class PairData:
    def __init__(self, bars: pd.DataFrame, m: str):
        self.m, self.bars, self.idx = m, bars, bars.index
        self.ins = replace(INS[m], min_sl_atr=0.0)
        self.M = M1(bars, self.ins)
        h, l, c = (bars[k].to_numpy(float) for k in ("high", "low", "close"))
        self.a15 = atr_arr(h, l, c)
        day = bars.index.normalize()
        g = pd.DataFrame({"h": h, "l": l, "c": c}, index=bars.index).groupby(day)
        d1 = pd.DataFrame({"h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
        a = pd.Series(atr_arr(d1.h.to_numpy(), d1.l.to_numpy(), d1.c.to_numpy()), index=d1.index)
        sma = d1.c.rolling(50).mean()
        ratio = a / a.rolling(100).mean().shift(1)
        k = np.searchsorted(d1.index.values, day.values, side="left") - 1     # vorige afgesloten serverdag
        ok = k >= 0
        diff = np.full(len(h), np.nan); band = np.full(len(h), np.nan); vr = np.full(len(h), np.nan)
        diff[ok] = (d1.c - sma).to_numpy()[k[ok]]; band[ok] = 0.5 * a.to_numpy()[k[ok]]; vr[ok] = ratio.to_numpy()[k[ok]]
        self.trend = np.where(~np.isfinite(diff) | ~np.isfinite(band), 0, np.where(diff > band, 1, np.where(diff < -band, -1, 0)))
        self.trend_ok = np.isfinite(diff) & np.isfinite(band)
        self.volr = vr
        t1 = self.idx[1:].append(pd.DatetimeIndex([self.idx[-1] + Q]))
        hh, dw = t1.hour, t1.dayofweek
        self.ok_next = ~((hh >= 23) | (hh < 1) | (dw >= 5)) & np.isfinite(self.a15)

    def pos(self, times) -> np.ndarray:
        return self.idx.get_indexer(pd.to_datetime(pd.Series(times), format="mixed"))


def context(P: PairData, fi: np.ndarray, d: np.ndarray):
    """D1-trend t.o.v. de richting van de trade en volatiliteitsregime, op de vulcandle."""
    tr, ok, vr = P.trend[fi], P.trend_ok[fi], P.volr[fi]
    d1 = np.where(~ok, "onbekend", np.where(tr == 0, "neutraal", np.where(tr == d, "mee", "tegen")))
    vol = np.where(~np.isfinite(vr), "onbekend", np.where(vr < 0.85, "laag", np.where(vr > 1.15, "hoog", "normaal")))
    return d1, vol


def order_kind(P: PairData, i: int, d: int, fill_px: float):
    """Welk ordertype gaf deze vulprijs op candle i? Markt (open + spread + slippage), limiet (beter dan de open)
    of stop (slechter dan de open + slippage). Geeft (soort, orderprijs) zodat de motor exact dezelfde vulling geeft."""
    M, ins = P.M, P.ins
    tol = 0.5 * ins.tick
    ask_o, bid_o = M.o[i] + M.sp[i], M.o[i]
    if d > 0:
        if abs(fill_px - (ask_o + ins.slip)) <= tol:
            return "market", None
        return ("limit", float(fill_px)) if fill_px < ask_o + tol else ("stop", float(fill_px - ins.slip))
    if abs(fill_px - (bid_o - ins.slip)) <= tol:
        return "market", None
    return ("limit", float(fill_px)) if fill_px > bid_o - tol else ("stop", float(fill_px + ins.slip))


def reexit_one(P: PairData, i: int, d: int, fill_px: float, R0: float, cap: pd.Timestamp, k: float, tp):
    """Zelfde instap, nieuwe uitstap. Geeft (r in nieuwe R, reden, uitstaptijd) of None."""
    M, ins = P.M, P.ins
    t = P.idx[i]
    hold = (cap - t) / pd.Timedelta(days=1)
    if not np.isfinite(hold) or hold <= 0 or not (R0 > 0):
        return None
    long = d > 0
    R = k * R0
    kind, level = order_kind(P, i, d, fill_px)
    anchor = fill_px - d * R + d * M.sp[i]                 # motor: SL = anker − spread (atr = 0) = vulprijs − R
    tp_price = fill_px + d * (tp if tp is not None else FAR) * R
    ins2 = replace(ins, max_hold_days=hold)
    plan = OrderPlan("LONG" if long else "SHORT", t, kind, float(anchor), 0.0,
                     level, t + Q if kind != "market" else None, market=P.m, tp_price=float(tp_price))
    tr = simulate(plan, M, ins2)
    if tr.status != "gesloten":
        return None
    return swap_fix(None, tr, ins2)[0], tr.exit_reason, tr.exit_time, tr.risk


def reexit(P: PairData, rows: pd.DataFrame, k: float, tp, scale_back=False, tp_rows=None):
    """Alle trades van één pair opnieuw. scale_back: r terug in de oorspronkelijke R (voor de herberekening).
    tp_rows: TP per trade (in R), voor de herberekening van strategieën met een TP op een prijsniveau."""
    fi = P.pos(rows.fill_time)
    tps = tp_rows if tp_rows is not None else [tp] * len(rows)
    out_r, out_w, out_e = [], [], []
    for i, d, f, R0, cap, tpi in zip(fi, rows.d, rows.fill_px, rows.R0, rows.cap, tps):
        tpi = None if tpi is None or not np.isfinite(tpi) else float(tpi)
        res = reexit_one(P, int(i), int(d), float(f), float(R0), cap, k, tpi) if i >= 0 else None
        if res is None:
            out_r.append(np.nan); out_w.append(None); out_e.append(None); continue
        r, why, et, _ = res
        out_r.append(r * k if scale_back else r); out_w.append(why); out_e.append(str(et))
    return np.array(out_r, float), out_w, out_e


def placebo(P: PairData, rows: pd.DataFrame, k, tp, rng, period_bounds) -> np.ndarray:
    """Zelfde richting, SL/TP even groot in ATR M15, zelfde max looptijd, marktorder op een willekeurige candle in
    dezelfde periode. k = None (oorspronkelijke uitstap zonder SL): SL/TP ver weg, resultaat in de R-eenheid."""
    idx, n = P.idx, len(P.idx)
    fi = P.pos(rows.fill_time)
    out = []
    kk, scale = (k, 1.0) if k is not None else (1000.0, 1000.0)
    for i, d, R0, cap, per in zip(fi, rows.d, rows.R0, rows.cap, rows.periode):
        lo_, hi_ = period_bounds[per]
        cand = np.nonzero((idx >= lo_) & (idx < hi_) & P.ok_next)[0]
        cand = cand[(np.abs(cand - i) > 96 * 5) & (cand + 1 < n)]
        if i < 0 or not len(cand) or not np.isfinite(P.a15[i]) or P.a15[i] <= 0:
            out.append(np.nan); continue
        ii = int(cand[rng.integers(len(cand))])
        rk = kk * R0 / P.a15[i] * P.a15[ii]
        t = idx[ii + 1]
        hold = (cap - idx[i]) / pd.Timedelta(days=1)
        ins2 = replace(P.ins, max_hold_days=hold)
        tpd = (tp if (tp is not None and k is not None) else FAR) * rk
        pt = simulate(placebo_plan(int(d), ins2, P.M, P.bars, ii, rk, tpd, 0.0, P.m), P.M, ins2)
        out.append(swap_fix(None, pt, ins2)[0] * scale if pt.status == "gesloten" else np.nan)
        _ = t
    return np.array(out, float)
