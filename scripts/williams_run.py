"""
Williams-volatiliteitsuitbraak XAUUSD v0.1 (docs/spec_williams_v0.1.md): trades (basis = max 5 handelsdagen, variant
= dezelfde dag dicht), vergelijking "uitbraak van gisteren", placebo, kenmerken, toets C/A/B, handcontrole, rapport.

Gebruik: python -m scripts.williams_run <XAUUSD_M15_tot_nu.pkl> <katsu-data map> <rapport.md>
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu import research as R
from katsu.dashboard_events import bin_label, day_context
from katsu.execution import M1, OrderPlan, XAUUSD, planned_cost_r, simulate
from katsu.structure import atr
from katsu.williams import K, signals
from katsu.zoek import period_of, run_abc, stats
from scripts.dashboard_build import placebo_plan
from scripts.verken2_build import T0, common, cost_bin

SEED = 20261229
WINDOWS = [("2016-12-01", "2020-01-10", "2017-05-01", "2020-01-01"), ("2024-06-01", "2027-01-01", "2025-01-01", "2027-01-01")]
SEARCH = ["richting", "trend_h1", "trend_h4", "trend_d1", "weekdag", "volatiliteit", "nfp_dag", "kosten",
          "rg_atr", "gap", "uur_signaal", "breekt_gisteren", "afstand_o", "rend20", "dagen_sinds", "sl_atr_d1"]


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def plan_for(d, idx, M, e, dist, m="XAUUSD", ins=XAUUSD):
    """Marktorder op de open van candle e met SL op precies `dist` van de vulprijs (geen buffer): anker zo gekozen
    dat de motor (SL = anker ∓ spread bij de vulling) exact vulprijs ∓ dist geeft."""
    if d > 0:
        fill = M.o[e] + M.sp[e] + ins.slip; anchor = fill - dist + M.sp[e]
    else:
        fill = M.o[e] - ins.slip; anchor = fill + dist - M.sp[e]
    return OrderPlan("LONG" if d > 0 else "SHORT", idx[e], "market", float(anchor), 0.0, market=m)


def exit_after(days, day, n):
    """23:45 server op de n-de handelsdag na `day` (n = 0: dezelfde dag)."""
    i = int(np.searchsorted(days, day.to_datetime64()))
    j = min(i + n, len(days) - 1)
    return pd.Timestamp(days[j]) + pd.Timedelta(hours=23, minutes=45)


def build(bars, s0, s1, rng):
    ins = replace(XAUUSD, min_sl_atr=0.0, rr=3.0)
    M = M1(bars, ins)
    idx = bars.index
    days = np.unique(idx.normalize().values)
    a15 = atr(bars, 14).to_numpy()
    med = pd.Series(a15).rolling(20 * 96, min_periods=96).median().shift(1).to_numpy()
    tr15 = R.htf_trend(bars, "15min", "15min")
    h1 = R.htf_trend(bars, "15min", "1h"); h4 = R.htf_trend(bars, "15min", "4h"); dd1 = R.htf_trend(bars, "15min", "1D")
    ctx = day_context(bars)
    g = bars.groupby(idx.normalize())
    d1 = pd.DataFrame({"high": g.high.max(), "low": g.low.min(), "close": g.close.last()})
    pc = d1.close.shift()
    atr_d1 = pd.concat([d1.high - d1.low, (d1.high - pc).abs(), (d1.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    ok = np.asarray((idx >= s0) & (idx < s1))
    slot = (idx.hour * 60 + idx.minute).to_numpy()
    pool = {k: np.nonzero(ok & (slot == k))[0] for k in np.unique(slot)}
    out = []
    for mode in ("williams", "gisteren"):
        sig = signals(bars, mode=mode)
        prev_day = None
        for r in sig.itertuples():
            s, e, d = int(r.s), int(r.e), int(r.d)
            if not ok[s]:
                continue
            ad = atr_d1[atr_d1.index < r.dag]
            A = float(ad.iloc[-1]) if len(ad) and np.isfinite(ad.iloc[-1]) else np.nan
            dist = K * r.RG
            if not np.isfinite(A) or dist < 0.1 * A:
                continue                                  # minimum-SL (spec)
            plan = plan_for(d, idx, M, e, dist)
            res = {}
            for var, n in (("5 dagen", 5), ("zelfde dag", 0)):
                hold = (exit_after(days, r.dag, n) - idx[e]) / pd.Timedelta(days=1)
                if hold <= 0:
                    continue
                tr = simulate(plan, M, replace(ins, max_hold_days=hold))
                if tr.status == "gesloten":
                    res[var] = tr
            if "5 dagen" not in res:
                continue
            tr = res["5 dagen"]
            rec = {"mode": mode, "markt": "XAUUSD", "fill_time": str(tr.entry_time), "exit_time": str(tr.exit_time),
                   "fill": minutes(tr.entry_time), "exit": minutes(tr.exit_time), "reden": tr.exit_reason,
                   "fill_px": tr.fill, "sl_px": tr.sl, "tp_px": tr.tp, "exit_px": tr.exit_price, "risk": tr.risk,
                   "r": round(tr.r_net, 5), "r_dag": round(res["zelfde dag"].r_net, 5) if "zelfde dag" in res else None,
                   "dag": str(r.dag.date())}
            if mode == "williams":
                hold5 = (exit_after(days, r.dag, 5) - idx[e]) / pd.Timedelta(days=1)
                rec["_e"], rec["_d"], rec["_dist"], rec["_hold"] = e, d, dist, hold5
                cand = pool.get(int(slot[s]), np.array([], int))
                cand = cand[(np.abs(cand - s) >= 96 * 5) & (cand + 1 < len(idx))]
                rp = None
                if len(cand):
                    ii = int(cand[rng.integers(len(cand))])
                    pt = simulate(placebo_plan(d, ins, M, bars, ii, tr.risk, 3 * tr.risk, 0.0, "XAUUSD"), M,
                                  replace(ins, max_hold_days=hold5))
                    rp = pt.r_net if pt.status == "gesloten" else None
                rec["rp"] = None if rp is None else round(rp, 5)
                _, cr = planned_cost_r(plan, M, ins)
                rec.update(common(bars, s, d, a15, med, tr15, h1, h4, dd1, ctx, idx[s] + pd.Timedelta("15min")))
                ny_h = (idx[s] - pd.Timedelta(hours=7)).hour
                broke = (bars.close.iat[s] > r.yh) if d > 0 else (bars.close.iat[s] < r.yl)
                afst = ((r.yh - r.O) if d > 0 else (r.O - r.yl)) / r.RG
                prev_days = d1.index[d1.index < r.dag]
                r20 = (d1.close.loc[prev_days[-1]] - d1.close.loc[prev_days[-21]]) / A if len(prev_days) > 21 else np.nan
                since = None if prev_day is None else int(np.searchsorted(days, r.dag.to_datetime64()) -
                                                           np.searchsorted(days, prev_day.to_datetime64()))
                rec.update({"kosten": cost_bin(cr if cr is not None else np.nan),
                            "rg_atr": bin_label([r.RG / A], [0.8, 1.2], ["<0,8", "0,8–1,2", ">1,2"])[0],
                            "gap": bin_label([(r.O - r.yc) / A], [-0.1, 0.1], ["<−0,1", "−0,1–0,1", ">0,1"])[0],
                            "uur_signaal": "18–01 NY" if (ny_h >= 18 or ny_h < 2) else ("02–07 NY" if ny_h < 8 else
                                           ("08–11 NY" if ny_h < 12 else "12–16 NY")),
                            "breekt_gisteren": "ja" if broke else "nee",
                            "afstand_o": bin_label([afst], [0.25, 0.5], ["<0,25", "0,25–0,5", ">0,5"])[0],
                            "rend20": bin_label([r20], [-2, 0, 2], ["<−2", "−2–0", "0–2", ">2"])[0],
                            "dagen_sinds": "eerste" if since is None else ("1" if since <= 1 else ("2–3" if since <= 3 else "4+")),
                            "sl_atr_d1": bin_label([dist / A], [0.5, 0.8], ["<0,5", "0,5–0,8", ">0,8"])[0]})
                prev_day = r.dag
            out.append(rec)
    df = pd.DataFrame(out)
    # 1,5× spread voor de Williams-trades
    ins15 = replace(ins, point=ins.point * 1.5, min_spread=ins.min_spread * 1.5, rollover_min_spread=ins.rollover_min_spread * 1.5)
    M15 = M1(bars, ins15)
    w = df["mode"] == "williams"
    r15 = []
    for _, rec in df[w].iterrows():
        e, d, dist, hold = int(rec["_e"]), int(rec["_d"]), rec["_dist"], rec["_hold"]
        t15 = simulate(plan_for(d, idx, M15, e, dist, ins=ins15), M15, replace(ins15, max_hold_days=hold))
        r15.append(round(t15.r_net, 5) if t15.status == "gesloten" else None)
    df.loc[w, "r15"] = r15
    return df.drop(columns=["_e", "_d", "_dist", "_hold"], errors="ignore")


def handcheck(full, df, n=10, seed=3):
    """Aparte uitwerking met eenvoudige lussen: O, RG, signaal, instap, SL, TP en uitstap."""
    ins = XAUUSD
    rng = np.random.default_rng(seed)
    ok, lines = 0, []
    for i in rng.choice(len(df), n, replace=False):
        r = df.iloc[i]
        day = pd.Timestamp(r.dag)
        dates = sorted(set(full.index.normalize()))
        di = dates.index(day)
        today, yday = full[full.index.normalize() == day], full[full.index.normalize() == dates[di - 1]]
        O, RG = today.open.iat[0], yday.high.max() - yday.low.min()
        up, dn = O + 0.7 * RG, O - 0.7 * RG
        k = next(j for j in range(len(today) - 1) if today.close.iat[j] > up or today.close.iat[j] < dn)
        long = today.close.iat[k] > up
        et = today.index[k + 1]
        row = full.loc[et]
        mm = et.hour * 60 + et.minute
        sp = max(row.spread * ins.point, ins.min_spread)
        if ins.rollover_min_spread > 0 and (mm >= 23 * 60 + 55 or mm < 90):
            sp = max(2 * sp, ins.rollover_min_spread)
        fill = row.open + sp + ins.slip if long else row.open - ins.slip
        dist = 0.7 * RG
        sl = round(round((fill - dist if long else fill + dist) / ins.tick) * ins.tick, 10)
        tp = round(round((fill + 3 * abs(fill - sl) if long else fill - 3 * abs(fill - sl)) / ins.tick) * ins.tick, 10)
        same = (str(et) == r.fill_time and abs(fill - r.fill_px) < 1e-9 and abs(sl - r.sl_px) < 1e-9
                and abs(tp - r.tp_px) < 1e-9)
        ok += same
        lines.append(f"| {r.dag} | {'long' if long else 'short'} | O {O:.2f} · RG {RG:.2f} | {r.fill_time} @ {r.fill_px:.2f} | "
                     f"{r.sl_px:.2f} | {r.tp_px:.2f} | {r.exit_time} · {r.reden} | {r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return ok, lines


def cell(s):
    return f"{s['n']} · {s['m']:+.3f}R ({s['zb3']:+.3f})" if s["n"] else "–"


def main(pkl, data_dir, out_md):
    full = pd.read_pickle(pkl)
    rng = np.random.default_rng(SEED)
    df = pd.concat([build(full[(full.index >= b0) & (full.index < b1)], s0, s1, rng) for b0, b1, s0, s1 in WINDOWS],
                   ignore_index=True)
    df["periode"] = period_of(df.fill_time).to_numpy()
    od = Path(data_dir) / "williams"; od.mkdir(exist_ok=True)
    df.to_csv(od / "trades.csv", index=False)
    W, G = df[df["mode"] == "williams"], df[df["mode"] == "gisteren"]
    PER = ("2010–2019", "2025", "2026", "vooruit")
    last = pd.to_datetime(df.fill_time).max()
    L = ["# Williams-volatiliteitsuitbraak XAUUSD v0.1 · resultaat (toets C/A/B)", "",
         f"Volgens `docs/spec_williams_v0.1.md` en `docs/onderzoek_werkwijze.md`. Goud vanaf mei 2017; 2020–2024 niet "
         f"gebruikt; vooruit-periode 10 okt – {last:%d-%m-%Y} (live-candles VPS). KATSU-motor: spread (min $0,10, rond de "
         "heropening $0,50), commissie, slippage, swap per nacht. Per cel: trades · gem. R na kosten (zonder de 3 beste).", "",
         "## 1. Zonder filters", "",
         "| reeks | 2017–2019 | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|---|"]
    for lab, x, col in (("Williams, max 5 dagen (basis)", W, "r"), ("Williams, zelfde dag dicht", W, "r_dag"),
                        ("Williams, 1,5× spread", W, "r15"), ("Williams, alleen long", W[W.richting == "long"], "r"),
                        ("Williams, alleen short", W[W.richting == "short"], "r"),
                        ("Vergelijking: uitbraak high/low gisteren", G, "r"),
                        ("Placebo (zelfde SL/TP/looptijd, andere dag)", W, "rp")):
        cells = []
        for p in PER:
            y = x[x.periode == p].copy()
            y["r"] = pd.to_numeric(y[col], errors="coerce")
            cells.append(cell(stats(y.dropna(subset=["r"]))))
        L.append(f"| {lab} | " + " | ".join(cells) + " |")
    weeks = {p: (pd.to_datetime(W[W.periode == p].fill_time).max() - pd.to_datetime(W[W.periode == p].fill_time).min()).days / 7
             for p in PER if (W.periode == p).any()}
    per_week = {p: (W.periode == p).sum() / w for p, w in weeks.items() if w > 0}
    L += ["", "Signalen per week: " + " · ".join(f"{p} {v:.1f}" for p, v in per_week.items()) +
          f". Uitstap (basis): " + ", ".join(f"{k} {v}" for k, v in W.reden.value_counts().items()) + ".", ""]
    tab, oordeel, det = run_abc(W, SEARCH)
    L += ["## 2. De 9 zoektochten", ""] + tab + [""]
    ok, hc = handcheck(full, W)
    L += ["## 3. Handcontrole", "", f"{ok}/10 trades: O, RG, signaal, instap, SL en TP apart nagerekend en gelijk. De "
          "uitstap komt van dezelfde motor als Test #1.", "",
          "| dag | richting | O · RG | instap | SL | TP | uitstap | R | zelfde |", "|---|---|---|---|---|---|---|---|---|"] + hc + [""]
    since = W[W.periode.isin(["2010–2019", "2025", "2026", "vooruit"])]
    c_ok = any(x["ok"] for x in det if x["richting"] == "C")
    crit = [("toets C slaagt", c_ok, oordeel),
            ("netto > 0 sinds mei 2017 (alle periodes)", since.r.mean() > 0, f"{since.r.mean():+.3f}R"),
            ("2026 apart > 0", W[W.periode == "2026"].r.mean() > 0, f"{W[W.periode == '2026'].r.mean():+.3f}R"),
            ("beter dan de uitbraak van gisteren (alle periodes)", W.r.mean() > G.r.mean(), f"{W.r.mean():+.3f} vs {G.r.mean():+.3f}R"),
            ("≥ 2 signalen per week (elke periode)", all(v >= 2 for v in per_week.values()),
             ", ".join(f"{v:.1f}" for v in per_week.values()))]
    L += ["## 4. Weerlegging (spec Bot 4)", ""] + [f"- {'✓' if c else '✗'} {n}: {v}" for n, c, v in crit]
    L += ["", f"## Oordeel: **{oordeel.upper()}**" + ("" if all(c for _, c, _ in crit) or oordeel == "stoppen"
                                                    else " (maar weerlegd op minstens één punt hierboven)"), ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
