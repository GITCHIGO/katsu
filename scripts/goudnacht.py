"""
Goud overnacht long (docs/spec_goud_nacht_v0.1.md): alle trades, varianten, kenmerken, placebo (andere starturen),
zoektochten A/B op ~300/100/50 trades, handcontrole en rapport. Raakt KATSU Live niet.

Gebruik: python -m scripts.goudnacht <XAUUSD_M15_full.pkl> <katsu-data map> <rapport.md> <dashboard.json>
Geen enkele trade in 2020–2024.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu import research as R
from katsu.dashboard_events import bin_label, nfp_day, rel_trend
from katsu.execution import M1, XAUUSD
from katsu.goldnight import atr_before, d1_atr, trade, windows

PERIODS = {   # code: (naam, candles vanaf, candles tot, NY-datum vanaf, NY-datum tot)
    0: ("2017–2019", "2016-12-01", "2020-01-02", "2017-05-01", "2019-12-31"),
    1: ("2025–26", "2024-06-01", "2026-10-11", "2025-01-01", "2026-10-09"),
}
SEED = 20261229
SEARCH = ["trend_h1", "trend_h4", "trend_d1", "gap", "ny_sessie", "spread_r", "spread_med", "vorige_nacht",
          "positie_gisteren", "rend20", "dag_maand", "atr_ratio", "nfp_dag"]
FEATS = SEARCH + ["weekdag"]                       # weekdag: alleen beschrijvend (vast ma–do)
T0 = pd.Timestamp("2010-01-01")


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def build_period(bars, per, ny0, ny1, rng):
    ins = XAUUSD
    d = M1(bars, ins)
    atr = d1_atr(bars)
    atr100 = atr.rolling(100, min_periods=60).mean()
    idx = bars.index
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    raw_sp = bars["spread"].to_numpy(float) * ins.point
    h1 = R.htf_trend(bars, "15min", "1h"); h4 = R.htf_trend(bars, "15min", "4h"); dd1 = R.htf_trend(bars, "15min", "1D")
    g = bars.groupby(idx.normalize())
    day_hi, day_lo, day_cl = g["high"].max(), g["low"].min(), g["close"].last()
    in_p = lambda w: w[(w.ny_datum >= ny0) & (w.ny_datum <= ny1)].reset_index(drop=True)
    base = in_p(windows(bars, "18:00", 9.0, max_wait_min=30))
    var1815 = in_p(windows(bars, "18:15", 8.75, max_wait_min=30))
    others = {hh: in_p(windows(bars, f"{hh:02d}:00", 9.0, max_wait_min=30)) for hh in range(24) if hh != 18}
    ins_norol = replace(ins, rollover_min_spread=0.0)
    d_norol = M1(bars, ins_norol)
    rows, var = [], {"basis": [], "18:15": [], "SL 1×ATR": [], "1,5× spread": [], "2× spread": [],
                     "zonder rollover-verbreding": []}
    other_by_day = {hh: dict(zip(w.ny_datum, zip(w.k0, w.k1))) for hh, w in others.items()}
    prev_r = None
    entry_sp = []
    for w in base.itertuples():
        k0, k1 = int(w.k0), int(w.k1)
        ru = atr_before(atr, idx[k0])
        if not np.isfinite(ru) or ru <= 0:
            continue
        t = trade(d, ins, k0, k1, ru)
        var["basis"].append(t["r"])
        var["SL 1×ATR"].append(trade(d, ins, k0, k1, ru, sl_mult=1.0)["r"])
        var["1,5× spread"].append(trade(d, ins, k0, k1, ru, spread_mult=1.5)["r"])
        var["2× spread"].append(trade(d, ins, k0, k1, ru, spread_mult=2.0)["r"])
        var["zonder rollover-verbreding"].append(trade(d_norol, ins_norol, k0, k1, ru)["r"])
        # kenmerken (alles bekend op het moment van de instap)
        sday = idx[k0].normalize()
        prev_days = day_cl.index[day_cl.index < sday]
        yd = prev_days[-1]
        gap = (o[k0] - c[k0 - 1]) / ru
        ny_s = bars[(idx >= yd + pd.Timedelta(hours=15)) & (idx < yd + pd.Timedelta(hours=24))]
        nys = (ny_s.close.iat[-1] - ny_s.open.iat[0]) / ru if len(ny_s) else np.nan
        rng_y = day_hi[yd] - day_lo[yd]
        pos = (o[k0] - day_lo[yd]) / rng_y if rng_y > 0 else np.nan
        r20 = (day_cl[yd] - day_cl[prev_days[-21]]) / ru if len(prev_days) > 21 else np.nan
        med = np.median(entry_sp[-20:]) if len(entry_sp) >= 5 else np.nan
        sp_rel = raw_sp[k0] / med if med and med > 0 else np.nan
        entry_sp.append(raw_sp[k0])
        a100 = atr100[atr100.index < sday]
        ar = ru / a100.iloc[-1] if len(a100) and np.isfinite(a100.iloc[-1]) else np.nan
        dd = np.array([1])
        f = {"trend_h1": rel_trend(np.array([h1[k0 - 1]]), dd)[0], "trend_h4": rel_trend(np.array([h4[k0 - 1]]), dd)[0],
             "trend_d1": rel_trend(np.array([dd1[k0 - 1]]), dd)[0],
             "gap": bin_label([gap], [-0.1, 0.1], ["<−0,1", "−0,1–0,1", ">0,1"])[0],
             "ny_sessie": bin_label([nys], [-0.3, 0, 0.3], ["<−0,3", "−0,3–0", "0–0,3", ">0,3"])[0],
             "spread_r": bin_label([d.sp[k0] / ru], [0.02, 0.04], ["<0,02", "0,02–0,04", ">0,04"])[0],
             "spread_med": bin_label([sp_rel], [1.0, 1.5], ["≤ mediaan", "1–1,5×", ">1,5×"])[0],
             "vorige_nacht": "geen" if prev_r is None else ("winst" if prev_r > 0 else "verlies"),
             "positie_gisteren": bin_label([pos], [0, 1 / 3, 2 / 3, 1], ["onder low", "onderste derde", "midden",
                                                                          "bovenste derde", "boven high"])[0],
             "rend20": bin_label([r20], [-2, 0, 2], ["<−2", "−2–0", "0–2", ">2"])[0],
             "dag_maand": "1–10" if sday.day <= 10 else ("11–20" if sday.day <= 20 else "21–31"),
             "atr_ratio": bin_label([ar], [0.8, 1.2], ["<0,8", "0,8–1,2", ">1,2"])[0],
             "nfp_dag": "ja" if nfp_day(pd.DatetimeIndex([idx[k0]]))[0] else "nee",
             "weekdag": ["ma", "di", "wo", "do"][w.ny_datum.dayofweek]}
        # placebo: een willekeurig ander startuur op dezelfde NY-datum, zelfde 9 uur, zelfde kosten
        cand = [hh for hh in other_by_day if w.ny_datum in other_by_day[hh]]
        rp = None
        if cand:
            hh = cand[rng.integers(len(cand))]
            a0, a1 = other_by_day[hh][w.ny_datum]
            ru2 = atr_before(atr, idx[a0])
            if np.isfinite(ru2) and ru2 > 0:
                rp = trade(d, ins, int(a0), int(a1), ru2)["r"]
        rows.append({"per": per, "ny_datum": str(w.ny_datum.date()), "fill_time": str(idx[k0]), "exit_time": str(idx[k1]),
                     "fill": minutes(idx[k0]), "exit": minutes(idx[k1]), "fill_px": t["fill"], "exit_px": t["exit"],
                     "atr": ru, "r": round(t["r"], 5), "rf": round(t["r_free"], 5), "rp": None if rp is None else round(rp, 5),
                     **f})
        prev_r = t["r"]
    for w in var1815.itertuples():
        ru = atr_before(atr, idx[int(w.k0)])
        if np.isfinite(ru) and ru > 0:
            var["18:15"].append(trade(d, ins, int(w.k0), int(w.k1), ru)["r"])
    hours = {}
    for hh, wdf in others.items():
        rs = []
        for w in wdf.itertuples():
            ru = atr_before(atr, idx[int(w.k0)])
            if np.isfinite(ru) and ru > 0:
                rs.append(trade(d, ins, int(w.k0), int(w.k1), ru)["r"])
        hours[hh] = rs
    hours[18] = var["basis"]
    return pd.DataFrame(rows), var, hours


def tstat(r, fill_min):
    r = np.asarray(r, float)
    if len(r) < 2:
        return float("nan")
    wk = ((14610 + np.asarray(fill_min) // 1440 + 3) // 7)
    m = r.mean()
    dsum = pd.Series(r - m).groupby(wk).sum().to_numpy()
    return float(m / (np.sqrt((dsum ** 2).sum()) / len(r)))


def stats(df):
    r = df.r.to_numpy(float)
    if not len(r):
        return dict(n=0, m=np.nan, t=np.nan, tot=0.0, dd=0.0, win=np.nan, mf=np.nan, mp=np.nan)
    cum = np.cumsum(r); dd = float((np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max())
    return dict(n=len(r), m=float(r.mean()), t=tstat(r, df.fill.to_numpy()), tot=float(r.sum()), dd=dd,
                win=float((r > 0).mean()), mf=float(df.rf.mean()), mp=float(pd.to_numeric(df.rp).mean()))


def greedy(df, minn):
    on = {f: set(df[f].unique()) for f in SEARCH}
    mask = lambda on: np.logical_and.reduce([df[f].isin(on[f]).to_numpy() for f in SEARCH])
    cur, tried = df.r.mean(), 1
    while True:
        best = None
        for f in SEARCH:
            if len(on[f]) <= 1:
                continue
            for v in on[f]:
                o2 = {g: (s - {v} if g == f else s) for g, s in on.items()}
                m = mask(o2); tried += 1
                if m.sum() >= minn:
                    val = df.r.to_numpy()[m].mean()
                    if best is None or val > best[0]:
                        best = (val, f, v)
        if best is None or best[0] <= cur + 1e-12:
            break
        cur = best[0]; on[best[1]].discard(best[2])
    sel = {f: sorted(on[f]) for f in SEARCH if len(on[f]) < df[f].nunique()}
    return sel, tried


def apply(df, sel):
    m = np.ones(len(df), bool)
    for f, vals in sel.items():
        m &= df[f].isin(vals).to_numpy()
    return df[m]


def handcheck(full, rows, n=10, seed=7):
    """Tweede, aparte uitwerking: tijden, prijzen en R per trade opnieuw met eenvoudige pandas-stappen."""
    ins = XAUUSD
    rng = np.random.default_rng(seed)
    ok, out = 0, []
    for i in rng.choice(len(rows), n, replace=False):
        r = rows.iloc[i]
        ny = pd.Timestamp(r.ny_datum)
        s = ny + pd.Timedelta(hours=25); e = s + pd.Timedelta(hours=9)
        b0 = full[full.index >= s].iloc[0]; t0 = full.index[full.index >= s][0]
        t1 = full.index[full.index >= e][0]; b1 = full.loc[t1]
        m0 = t0.hour * 60 + t0.minute
        sp = max(b0.spread * ins.point, ins.min_spread)
        if ins.rollover_min_spread > 0 and (m0 >= 23 * 60 + 55 or m0 < 90):
            sp = max(2 * sp, ins.rollover_min_spread)
        fill = b0.open + sp + ins.slip
        ex = b1.open - ins.slip
        days = full[full.index < t0.normalize()]
        dl = days.groupby(days.index.normalize()).agg({"high": "max", "low": "min", "close": "last"}).tail(15)
        trs = [max(hh - ll, abs(hh - pc), abs(ll - pc)) for hh, ll, pc in zip(dl.high[1:], dl.low[1:], dl.close[:-1])]
        atr = sum(trs[-14:]) / 14
        rr = (ex - fill - ins.commission) / atr
        same = (str(t0) == r.fill_time and str(t1) == r.exit_time and abs(fill - r.fill_px) < 1e-9
                and abs(ex - r.exit_px) < 1e-9 and abs(atr - r.atr) < 1e-9 and abs(rr - r.r) < 1e-4)
        ok += same
        out.append(f"| {r.ny_datum} ({['ma','di','wo','do'][ny.dayofweek]}) | {r.fill_time} @ {r.fill_px:.2f} | "
                   f"{r.exit_time} @ {r.exit_px:.2f} | {r.atr:.2f} | {r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return ok, out


def fm(x, d=3):
    return "–" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:+.{d}f}"


def main(pkl, data_dir, out_md, out_json):
    full = pd.read_pickle(pkl)
    rng = np.random.default_rng(SEED)
    dfs, vars_, hours = {}, {}, {}
    for per, (name, b0, b1, ny0, ny1) in PERIODS.items():
        bars = full[(full.index >= b0) & (full.index < b1)]
        dfs[per], vars_[per], hours[per] = build_period(bars, per, pd.Timestamp(ny0), pd.Timestamp(ny1), rng)
        print(name, len(dfs[per]), flush=True)
    allrows = pd.concat([dfs[0], dfs[1]], ignore_index=True)
    bad = pd.to_datetime(allrows.fill_time)
    assert not ((bad >= "2020-01-01") & (bad < "2025-01-01")).any()
    od = Path(data_dir) / "goudnacht"; od.mkdir(exist_ok=True)
    allrows.to_csv(od / "trades.csv", index=False)

    L = ["# Goud overnacht long v0.1 · resultaat", "",
         "Eenmalige run volgens `docs/spec_goud_nacht_v0.1.md`. Koop XAUUSD op de heropening (18:00 NY = 01:00 server), "
         "verkoop om 03:00 NY (10:00 server), ma–do-avond. R = ATR(14) D1. Kosten: spread (met KATSU's verbreding rond "
         "de heropening: minstens $0,50), commissie, slippage. Swap: het venster kruist de rollover niet (0 nachten, "
         "gecontroleerd). 2017–2019 = mei 2017 – dec 2019 (eerder geen M15-goud); 2020–2024 niet gebruikt.", ""]
    L += ["## 1. Vaste regel en vooraf vastgelegde varianten", "",
          "| variant | 2017–2019: trades · gem. R · t | 2025–26: trades · gem. R · t |", "|---|---|---|"]
    for v in vars_[0]:
        a, b = np.array(vars_[0][v]), np.array(vars_[1][v])
        ta = a.mean() / (a.std(ddof=1) / np.sqrt(len(a))); tb = b.mean() / (b.std(ddof=1) / np.sqrt(len(b)))
        L.append(f"| {v} | {len(a)} · {a.mean():+.3f} · {ta:+.2f} | {len(b)} · {b.mean():+.3f} · {tb:+.2f} |")
    s0, s1 = stats(dfs[0]), stats(dfs[1])
    L += ["", f"Basis in detail: 2017–2019 totaal {s0['tot']:+.1f}R, max DD {s0['dd']:.1f}R, winrate {s0['win']:.0%}, "
          f"zonder kosten {s0['mf']:+.3f}R · 2025–26 totaal {s1['tot']:+.1f}R, max DD {s1['dd']:.1f}R, winrate "
          f"{s1['win']:.0%}, zonder kosten {s1['mf']:+.3f}R. (t hierboven per trade; per week geclusterd: "
          f"{s0['t']:+.2f} en {s1['t']:+.2f}.)", ""]
    L += ["## 2. Placebo: 9 uur long vanaf elk ander startuur (NY), zelfde weekdagen en kosten", "",
          "| startuur NY | 2017–2019 gem. R | 2025–26 gem. R |", "|---|---|---|"]
    for hh in range(24):
        a, b = np.array(hours[0][hh]), np.array(hours[1][hh])
        mark = " **← strategie**" if hh == 18 else ""
        L.append(f"| {hh:02d}:00{mark} | {a.mean():+.3f} ({len(a)}) | {b.mean():+.3f} ({len(b)}) |")
    valid = {p: [hh for hh in hours[p] if len(hours[p][hh])] for p in (0, 1)}
    rank = {p: 1 + sum(np.mean(hours[p][hh]) > np.mean(hours[p][18]) for hh in valid[p] if hh != 18) for p in (0, 1)}
    L += ["", "08:00 en 17:00 NY hebben geen trades: instap of uitstap valt in de dagelijkse sluiting van goud "
          "(17:00–18:00 NY).",
          f"18:00 staat op plaats {rank[0]} van {len(valid[0])} in 2017–2019 en op plaats {rank[1]} van {len(valid[1])} "
          "in 2025–26.", ""]

    # zoektochten
    L += ["## 3. Zoektochten naar de beste filtercombinatie", "",
          "Gulzig zoeken naar het hoogste gem. R met een minimum aantal trades. A: zoeken op 2025–26 → meten op "
          "2017–2019. B: omgekeerd. Weekdag is niet doorzocht (vast ma–do). \"Houdt stand\" = in de periode waar "
          "NIET op gezocht is: ≥ +0,05R, t ≥ 2 (per week), beter dan de placebo, ≥ 100 trades.", "",
          "| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo | N | oordeel |",
          "|---|---|---|---|---|---|---|"]
    presets = []
    for lab, sp, cp in (("A", 1, 0), ("B", 0, 1)):
        for minn in (300, 100, 50):
            if len(dfs[sp]) < minn:
                continue
            sel, tried = greedy(dfs[sp], minn)
            a, b = stats(apply(dfs[sp], sel)), stats(apply(dfs[cp], sel))
            ok = b["n"] >= 100 and b["m"] >= 0.05 and b["t"] >= 2 and b["m"] > b["mp"] and minn >= 100
            fil = "; ".join(f"{k}: {', '.join(v)}" for k, v in sel.items()) or "geen"
            L.append(f"| {lab} | {minn} | {fil} | {a['n']} · {a['m']:+.3f} · {a['t']:+.2f} | {b['n']} · {b['m']:+.3f} · "
                     f"{b['t']:+.2f} · {b['mp']:+.3f} | {tried} | {'houdt stand' if ok else 'houdt geen stand'} |")
            presets.append({"naam": f"{lab}{minn}", "sel": sel, "tried": tried})
    L += ["", "Let op: \"spread in R\" hangt af van de goudprijs ($1.300 in 2017–19, $3.000–4.800 in 2025–26). Een filter "
          "daarop kiest in de ene periode waarden die in de andere niet voorkomen (0 trades): dat is geen vondst.", ""]

    ok, hc = handcheck(full, allrows)
    L += ["## 4. Handcontrole", "", f"{ok}/10 trades exact gelijk met een aparte berekening (tijden, prijzen, ATR, R).", "",
          "| NY-datum | instap | uitstap | ATR D1 | R | zelfde |", "|---|---|---|---|---|---|"] + hc + [""]

    # beslisregel uit de spec
    b0v, b1v = np.array(vars_[0]["basis"]), np.array(vars_[1]["basis"])
    s15_0, s15_1 = np.array(vars_[0]["1,5× spread"]), np.array(vars_[1]["1,5× spread"])
    t_all = tstat(np.r_[dfs[0].r, dfs[1].r], np.r_[dfs[0].fill, dfs[1].fill])
    crit = [("netto > 0 sinds mei 2017 (beide periodes samen)", np.r_[b0v, b1v].mean() > 0, f"{np.r_[b0v, b1v].mean():+.3f}R"),
            ("> 0 bij 1,5× spread (samen)", np.r_[s15_0, s15_1].mean() > 0, f"{np.r_[s15_0, s15_1].mean():+.3f}R"),
            ("beter dan elk ander startuur (beide periodes)", rank[0] == 1 and rank[1] == 1, f"plaats {rank[0]} van {len(valid[0])} en {rank[1]} van {len(valid[1])}"),
            ("2025–26 apart > 0", b1v.mean() > 0, f"{b1v.mean():+.3f}R"),
            ("t ≥ 2 (samen, per week geclusterd)", t_all >= 2, f"{t_all:+.2f}")]
    L += ["## 5. Beslisregel (uit de spec van Bot 4)", ""] + [f"- {'✓' if c else '✗'} {n}: {v}" for n, c, v in crit]
    L += ["", f"**Besluit: {'houdt stand → kandidaat voor een vaste spec en vooruit-test (akkoord Gitchi nodig)' if all(c for _, c, _ in crit) else 'weerlegd — stoppen, niet bijsturen'}.**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    Path(out_json).write_text(json.dumps({"rows": allrows[["per", "fill", "exit", "r", "rf", "rp"] + FEATS].to_dict("list"),
                                          "presets": presets}, ensure_ascii=False, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:5])
