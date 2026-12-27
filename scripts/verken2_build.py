"""
Verkenningsdashboard 2 (docs/spec_verkenning_rg_ts.md): alle trades van #1 (ronde getallen) en #2 (Turtle Soup) met
kenmerken, uitkomst met kosten, zonder kosten en een placebo. Zelfde motor als Test #1 (katsu.execution.simulate).

Gebruik: python -m scripts.verken2_build <map met *_M15_full.pkl> <katsu-data map> <uit.json>
Geen enkel signaal in 2020–2024.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu import research as R
from katsu.dashboard_events import bin_label, day_context, nfp_day, rel_trend, session_label
from katsu.execution import M1, OrderPlan, planned_cost_r, simulate
from katsu.setups2 import MAJOR, PIP, STEP, round_signals, touches_today, turtle_fill, turtle_signals
from katsu.structure import atr
from scripts.dashboard_build import INS, free, placebo_plan

MARKETS = ("EURUSD", "GBPUSD", "XAUUSD")
END = pd.Timestamp("2026-10-10")
GOLD_START = pd.Timestamp("2017-05-01")
PERIODS = {   # code: (naam, candles vanaf, candles tot, signalen vanaf, signalen tot)
    0: ("controle 2010–2019", "2010-01-01", "2020-01-03", "2010-01-01", "2020-01-01"),
    1: ("speelveld 2025–26", "2024-09-01", "2026-10-11", "2025-01-01", str(END.date())),
}
HOLD = {"RG": 4 / 24, "TS": 8 / 24}
T0 = pd.Timestamp("2010-01-01")
SEED = 20261227


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def cost_bin(x):
    return bin_label([x], [0.06, 0.12, 0.2], ["<0,06", "0,06–0,12", "0,12–0,20", ">0,20"])[0]


def common(bars, s, d, a15, med, tr15, h1, h4, d1, ctx, t_sig):
    be = t_sig - pd.Timedelta(hours=1)
    pl, ph = ctx.prev_l.iat[s], ctx.prev_h.iat[s]
    dl, dh = ctx.day_l_sofar.iat[s], ctx.day_h_sofar.iat[s]
    sw = (dl < pl) if d > 0 else (dh > ph)
    vol = a15[s] / med[s] if np.isfinite(med[s]) and med[s] > 0 else np.nan
    dd = np.array([d])
    return {"richting": "long" if d > 0 else "short",
            "trend_m15": rel_trend(np.array([tr15[s]]), dd)[0], "trend_h1": rel_trend(np.array([h1[s]]), dd)[0],
            "trend_h4": rel_trend(np.array([h4[s]]), dd)[0], "trend_d1": rel_trend(np.array([d1[s]]), dd)[0],
            "sessie": session_label(np.array([be.hour]))[0], "uur": f"{be.hour:02d}",
            "weekdag": ["ma", "di", "wo", "do", "vr", "za", "zo"][be.dayofweek],
            "volatiliteit": bin_label([vol], [0.8, 1.25], ["laag", "normaal", "hoog"])[0],
            "nfp_dag": "ja" if nfp_day(pd.DatetimeIndex([t_sig]))[0] else "nee",
            "sweep_dag": "onbekend" if np.isnan(pl) else ("ja" if sw else "nee")}


def run(bars, m, per, s0, s1, rng):
    a15 = atr(bars, 14).to_numpy()
    med = pd.Series(a15).rolling(20 * 96, min_periods=96).median().shift(1).to_numpy()
    tr15 = R.htf_trend(bars, "15min", "15min")
    h1 = R.htf_trend(bars, "15min", "1h"); h4 = R.htf_trend(bars, "15min", "4h"); d1 = R.htf_trend(bars, "15min", "1D")
    ctx = day_context(bars)
    idx = bars.index
    start = max(pd.Timestamp(s0), GOLD_START) if (m == "XAUUSD" and per == 0) else pd.Timestamp(s0)
    in_win = lambda t: (t >= start) & (t < pd.Timestamp(s1))
    ok = np.asarray(in_win(idx)) & np.isfinite(a15)
    slot = (idx.hour * 60 + idx.minute).to_numpy()
    pool = {k: np.nonzero(ok & (slot == k))[0] for k in np.unique(slot)}
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    out = {"RG": [], "TS": []}

    def placebo(d, ins, M, ref, risk, tp_dist):
        cand = pool.get(int(slot[ref]), np.array([], int))
        cand = cand[(np.abs(cand - ref) >= 96 * 5) & (cand + 1 < len(idx))]
        if not len(cand):
            return None
        ii = int(cand[rng.integers(len(cand))])
        pt = simulate(placebo_plan(d, ins, M, bars, ii, risk, tp_dist, a15[ii], m), M, ins)
        return pt.r_net if pt.status == "gesloten" else None

    def row(setup, tr, trf, plan, M, ins, s, d, t_sig, extra, ref, tp_dist, atr_set):
        _, cr = planned_cost_r(plan, M, ins)
        rec = {"per": per, "markt": m, "fill": minutes(tr.entry_time), "exit": minutes(tr.exit_time),
               "r": round(float(tr.r_net), 4), "rf": round(float(trf.r_net), 4) if trf.status == "gesloten" else None,
               "rp": None, "fill_time": str(tr.entry_time), "exit_time": str(tr.exit_time), "reden": tr.exit_reason,
               "fill_px": tr.fill, "sl_px": tr.sl, "tp_px": tr.tp, "exit_px": tr.exit_price,
               **common(bars, s, d, a15, med, tr15, h1, h4, d1, ctx, t_sig),
               "sl_atr": bin_label([tr.risk / atr_set], [0.5, 1, 2], ["<0,5", "0,5–1", "1–2", ">2"])[0],
               "kosten": cost_bin(cr if cr is not None else np.nan), **extra}
        p = placebo(d, ins, M, ref, tr.risk, tp_dist)
        rec["rp"] = None if p is None else round(float(p), 4)
        out[setup].append(rec)

    # ---------- #1 ronde getallen ----------
    ins = replace(INS[m], min_sl_atr=0.0, max_hold_days=HOLD["RG"], rr=2.0)
    insf = free(ins)
    M, Mf = M1(bars, ins), M1(bars, insf)
    step = STEP[m]
    sig = round_signals(bars, step)
    for r in sig.itertuples():
        i, d, R_ = int(r.i), int(r.d), float(r.level)
        if i + 1 >= len(idx) or not ok[i]:
            continue
        if (d > 0 and o[i + 1] < R_) or (d < 0 and o[i + 1] > R_):
            continue
        t_sig = idx[i] + pd.Timedelta("15min")
        plan = OrderPlan("LONG" if d > 0 else "SHORT", idx[i + 1], "market", float(l[i] if d > 0 else h[i]),
                         float(a15[i]), market=m, tp_price=round(R_ + d * step, 6), max_rr=2.0, min_rr=1.0)
        tr = simulate(plan, M, ins)
        if tr.status != "gesloten":
            continue
        trf = simulate(plan, Mf, insf)
        major = abs(R_ / MAJOR[m] - round(R_ / MAJOR[m])) < 1e-6
        lo_part = (R_ - l[i]) if d > 0 else (h[i] - R_)
        rng_ = h[i] - l[i]
        rr = abs(tr.tp - tr.fill) / tr.risk
        extra = {"niveau": "hoofdniveau" if major else "tussenniveau",
                 "wick": bin_label([lo_part / rng_ if rng_ > 0 else np.nan], [1 / 3, 2 / 3], ["<33%", "33–66%", "≥66%"])[0],
                 "aanrakingen": ["0", "1", "2+"][min(2, int(touches_today(bars, np.array([i]), np.array([R_]))[0]))],
                 "rr_plan": bin_label([rr], [1.5, 1.999], ["1–1,5", "1,5–2", "2"])[0], "niveau_px": R_}
        row("RG", tr, trf, plan, M, ins, i, d, t_sig, extra, i, abs(tr.tp - tr.fill), a15[i])

    # ---------- #2 Turtle Soup ----------
    ins = replace(INS[m], min_sl_atr=0.0, max_hold_days=HOLD["TS"], rr=2.0)
    insf = free(ins)
    M, Mf = M1(bars, ins), M1(bars, insf)
    sig = turtle_signals(bars)
    for r in sig.itertuples():
        d, b, e, lvl, a1 = int(r.d), int(r.b), int(r.e), float(r.level), float(r.atr_h1)
        if not ok[b]:
            continue
        f = turtle_fill(h, l, M.sp, d, lvl, PIP[m], b, e)
        if f is None:
            continue
        j, stop, anchor = f
        plan = OrderPlan("LONG" if d > 0 else "SHORT", idx[j], "stop", anchor, a1, limit_price=stop,
                         valid_until=idx[j] + pd.Timedelta("15min"), market=m)
        tr = simulate(plan, M, ins)
        if tr.status != "gesloten":
            continue
        assert tr.entry_time == idx[j]
        trf = simulate(plan, Mf, insf)
        t_sig = idx[b] + pd.Timedelta("15min")
        depth = (lvl - anchor) / a1 if d > 0 else (anchor - lvl) / a1
        pl = ctx.prev_l.iat[b] if d > 0 else ctx.prev_h.iat[b]
        al = ctx.asia_l.iat[b] if d > 0 else ctx.asia_h.iat[b]
        near = any(np.isfinite(x) and abs(lvl - x) <= 0.25 * a1 for x in (pl, al))
        rn = round(lvl / STEP[m]) * STEP[m]
        extra = {"leeftijd": "4–8" if r.age <= 8 else "9–20",
                 "diepte": bin_label([depth], [0.25, 0.5], ["<0,25", "0,25–0,5", ">0,5"])[0],
                 "samenval": "ja" if near else "nee",
                 "rond_getal": bin_label([abs(lvl - rn) / a1], [0.25, 1], ["<0,25", "0,25–1", ">1"])[0],
                 "niveau_px": lvl}
        row("TS", tr, trf, plan, M, ins, b, d, t_sig, extra, j - 1, 2 * tr.risk, a1)
    return out


def main(m15_dir, data_dir, out_json):
    rng = np.random.default_rng(SEED)
    allr = {"RG": [], "TS": []}
    for m in MARKETS:
        full = pd.read_pickle(Path(m15_dir) / f"{m}_M15_full.pkl")
        for per, (name, b0, b1, s0, s1) in PERIODS.items():
            bars = full[(full.index >= b0) & (full.index < b1)]
            res = run(bars, m, per, s0, s1, rng)
            for k in allr:
                allr[k] += res[k]
            print(m, name, {k: len(v) for k, v in res.items()}, flush=True)
    od = Path(data_dir) / "verken2"
    od.mkdir(exist_ok=True)
    for k, rows in allr.items():
        df = pd.DataFrame(rows)
        bad = pd.to_datetime(df.fill_time)
        assert not ((bad >= "2020-01-01") & (bad < "2025-01-01")).any(), "trade in 2020–2024!"
        df.to_csv(od / f"{k}.csv", index=False)
    Path(out_json).write_text(json.dumps(allr, separators=(",", ":"), ensure_ascii=False, default=float))


if __name__ == "__main__":
    main(*sys.argv[1:4])
