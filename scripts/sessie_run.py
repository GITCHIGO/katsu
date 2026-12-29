"""
Intraday-sessie-effect EURUSD v0.1 (docs/spec_sessie_effect_v0.1.md): twee benen per dag (short Europa, long VS),
varianten A (03–11 / 11–16 NY) en B (02–08 / 08–16 NY), met en zonder SL, 1,5× spread, placebo (zelfde been op een
ander startuur), kenmerken, toets C/A/B, handcontrole en rapport.

Gebruik: python -m scripts.sessie_run <EURUSD_M15_tot_nu.pkl> <katsu-data map> <rapport.md>
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu import research as R
from katsu.dashboard_events import bin_label, nfp_day, rel_trend
from katsu.execution import EURUSD, M1
from katsu.goldnight import atr_before, d1_atr, windows
from katsu.klok import trade
from katsu.zoek import period_of, run_abc, stats
from scripts.verken2_build import T0

SEED = 20261229
VARIANTS = {"A": (("short", "03:00", 8.0), ("long", "11:00", 5.0)),
            "B": (("short", "02:00", 6.0), ("long", "08:00", 8.0))}
WINDOWS = [("2009-12-01", "2020-01-03", "2010-01-01", "2019-12-31"), ("2024-06-01", "2027-01-01", "2025-01-01", "2026-12-31")]
WEEK = (0, 1, 2, 3, 4)
SEARCH = ["been", "weekdag", "nfp_dag", "trend_h4", "trend_d1", "ar_atr", "beweging", "gisteren", "short_vandaag",
          "atr_ratio", "maandeinde"]


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def build(bars, ny0, ny1, rng):
    ins = EURUSD
    ins15 = replace(ins, point=ins.point * 1.5, min_spread=ins.min_spread * 1.5,
                    rollover_min_spread=ins.rollover_min_spread * 1.5)
    d, d15 = M1(bars, ins), M1(bars, ins15)
    idx = bars.index
    atr = d1_atr(bars)
    atr100 = atr.rolling(100, min_periods=60).mean()
    g = bars.groupby(idx.normalize())
    d1 = pd.DataFrame({"open": g.open.first(), "close": g.close.last()})
    h4 = R.htf_trend(bars, "15min", "4h"); dd1 = R.htf_trend(bars, "15min", "1D")
    month_last = pd.Series(idx.normalize()).groupby([idx.year, idx.month]).max()
    last_days = set(month_last.values)
    ny_ok = lambda w: w[(w.ny_datum >= ny0) & (w.ny_datum <= ny1)].reset_index(drop=True)
    # placebo-vensters: zelfde duur, elk heel startuur
    plac = {}
    for dur in (5.0, 6.0, 8.0):
        for hh in range(24):
            w = ny_ok(windows(bars, f"{hh:02d}:00", dur, weekdays=WEEK, max_wait_min=30))
            plac[(dur, hh)] = dict(zip(w.ny_datum, zip(w.k0, w.k1)))
    rows, hours = [], {}
    for var, legs in VARIANTS.items():
        short_res = {}
        for been, start, dur in legs:
            long = been == "long"
            w = ny_ok(windows(bars, start, dur, weekdays=WEEK, max_wait_min=30))
            for x in w.itertuples():
                k0, k1 = int(x.k0), int(x.k1)
                A = atr_before(atr, idx[k0])
                if not np.isfinite(A) or A <= 0:
                    continue
                ru = 0.5 * A
                t = trade(d, ins, k0, k1, ru, long=long)
                tsl = trade(d, ins, k0, k1, ru, long=long, sl_mult=1.0)
                t15 = trade(d15, ins15, k0, k1, ru, long=long)
                # placebo: zelfde been en duur, willekeurig ander heel startuur op dezelfde NY-datum
                sh = int(start[:2])
                cand = [hh for hh in range(24) if hh != sh and x.ny_datum in plac[(dur, hh)]]
                rp = None
                if cand:
                    p0, p1 = plac[(dur, cand[rng.integers(len(cand))])][x.ny_datum]
                    A2 = atr_before(atr, idx[p0])
                    if np.isfinite(A2) and A2 > 0:
                        rp = trade(d, ins, int(p0), int(p1), 0.5 * A2, long=long)["r"]
                sday = idx[k0].normalize()
                prev = d1.index[d1.index < sday]
                ar = bars[(idx >= sday) & (idx < sday + pd.Timedelta(hours=9))]          # 17:00–02:00 NY
                mv = (bars.open.iat[k0] - ar.open.iat[0]) / A if len(ar) else np.nan
                gis = (d1.close[prev[-1]] - d1.open[prev[-1]]) / A if len(prev) else np.nan
                a100 = atr100[atr100.index < sday]
                arat = A / a100.iloc[-1] if len(a100) and np.isfinite(a100.iloc[-1]) else np.nan
                sv = short_res.get(x.ny_datum) if long else None
                dd = np.array([1 if long else -1])
                rows.append({"variant": var, "been": been, "markt": "EURUSD", "ny_datum": str(x.ny_datum.date()),
                             "fill_time": str(idx[k0]), "exit_time": str(idx[k1]), "fill": minutes(idx[k0]),
                             "fill_px": t["fill"], "exit_px": t["exit"], "atr": A,
                             "r": round(t["r"], 5), "r_sl": round(tsl["r"], 5), "r15": round(t15["r"], 5),
                             "rf": round(t["r_free"], 5), "rp": None if rp is None else round(rp, 5),
                             "weekdag": ["ma", "di", "wo", "do", "vr"][x.ny_datum.dayofweek],
                             "nfp_dag": "ja" if nfp_day(pd.DatetimeIndex([idx[k0]]))[0] else "nee",
                             "trend_h4": rel_trend(np.array([h4[k0 - 1]]), dd)[0],
                             "trend_d1": rel_trend(np.array([dd1[k0 - 1]]), dd)[0],
                             "ar_atr": bin_label([(ar.high.max() - ar.low.min()) / A if len(ar) else np.nan], [0.25, 0.4],
                                                 ["<0,25", "0,25–0,4", ">0,4"])[0],
                             "beweging": bin_label([mv], [-0.2, 0.2], ["omlaag >0,2", "vlak", "omhoog >0,2"])[0],
                             "gisteren": bin_label([gis], [-0.3, 0.3], ["dag omlaag", "vlak", "dag omhoog"])[0],
                             "short_vandaag": "n.v.t." if not long else ("onbekend" if sv is None else
                                                                         ("winst" if sv > 0 else "verlies")),
                             "atr_ratio": bin_label([arat], [0.8, 1.2], ["<0,8", "0,8–1,2", ">1,2"])[0],
                             "maandeinde": "ja" if sday in last_days else "nee"})
                if not long:
                    short_res[x.ny_datum] = t["r"]
    # rangschikking: elk startuur, zelfde duur en richting
    for var, legs in VARIANTS.items():
        for been, start, dur in legs:
            for hh in range(24):
                rs = []
                for nyd, (p0, p1) in plac[(dur, hh)].items():
                    A = atr_before(atr, idx[p0])
                    if np.isfinite(A) and A > 0:
                        rs.append(trade(d, ins, int(p0), int(p1), 0.5 * A, long=(been == "long"))["r"])
                hours[(var, been, hh)] = rs
    return pd.DataFrame(rows), hours


def handcheck(full, df, n=10, seed=5):
    ins = EURUSD
    rng = np.random.default_rng(seed)
    ok, lines = 0, []
    for i in rng.choice(len(df), n, replace=False):
        r = df.iloc[i]
        start = {"A": {"short": 3, "long": 11}, "B": {"short": 2, "long": 8}}[r.variant][r.been]
        end = {"A": {"short": 11, "long": 16}, "B": {"short": 8, "long": 16}}[r.variant][r.been]
        ny = pd.Timestamp(r.ny_datum)
        t0, t1 = ny + pd.Timedelta(hours=start + 7), ny + pd.Timedelta(hours=end + 7)
        b0, b1 = full.loc[t0], full.loc[t1]
        sp0, sp1 = max(b0.spread * ins.point, ins.min_spread), max(b1.spread * ins.point, ins.min_spread)
        days = full[full.index < t0.normalize()]
        dl = days.groupby(days.index.normalize()).agg({"high": "max", "low": "min", "close": "last"}).tail(15)
        A = np.mean([max(h - l, abs(h - p), abs(l - p)) for h, l, p in zip(dl.high[1:], dl.low[1:], dl.close[:-1])][-14:])
        if r.been == "long":
            fill, ex = b0.open + sp0 + ins.slip, b1.open - ins.slip; rr = (ex - fill - ins.commission) / (0.5 * A)
        else:
            fill, ex = b0.open - ins.slip, b1.open + sp1 + ins.slip; rr = (fill - ex - ins.commission) / (0.5 * A)
        same = (str(t0) == r.fill_time and abs(fill - r.fill_px) < 1e-9 and abs(ex - r.exit_px) < 1e-9
                and abs(A - r.atr) < 1e-9 and abs(rr - r.r) < 1e-4)
        ok += same
        lines.append(f"| {r.variant} | {r.been} | {r.ny_datum} | {r.fill_time} @ {r.fill_px:.5f} | {r.exit_time} @ "
                     f"{r.exit_px:.5f} | {r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return ok, lines


def cell(x, col="r"):
    y = x.copy(); y["r"] = pd.to_numeric(y[col], errors="coerce"); y = y.dropna(subset=["r"])
    s = stats(y)
    return f"{s['n']} · {s['m']:+.3f}R ({s['zb3']:+.3f})" if s["n"] else "–"


def main(pkl, data_dir, out_md):
    full = pd.read_pickle(pkl)
    rng = np.random.default_rng(SEED)
    parts, hours = [], {}
    for b0, b1, n0, n1 in WINDOWS:
        df_, h_ = build(full[(full.index >= b0) & (full.index < b1)], pd.Timestamp(n0), pd.Timestamp(n1), rng)
        parts.append(df_)
        for k, v in h_.items():
            hours.setdefault(k, {})[n0[:4]] = v
    df = pd.concat(parts, ignore_index=True)
    df["periode"] = period_of(df.fill_time).to_numpy()
    od = Path(data_dir) / "sessie"; od.mkdir(exist_ok=True)
    df.to_csv(od / "trades.csv", index=False)
    PER = ("2010–2019", "2025", "2026", "vooruit")
    last = pd.to_datetime(df.fill_time).max()
    L = ["# Intraday-sessie-effect EURUSD v0.1 · resultaat (toets C/A/B)", "",
         f"Volgens `docs/spec_sessie_effect_v0.1.md` en `docs/onderzoek_werkwijze.md`. Uren in New York-tijd (de "
         f"replicatie gebruikt ook NY-tijd). R = 0,5 × ATR(14) D1. Vooruit-periode 10 okt – {last:%d-%m-%Y}. "
         "Per cel: trades · gem. R na kosten (zonder de 3 beste).", "",
         "## 1. Zonder filters", "", "| variant · reeks | 2010–2019 | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|---|"]
    for var in VARIANTS:
        V = df[df.variant == var]
        for lab, x, col in (("beide benen", V, "r"), ("short-been", V[V.been == "short"], "r"),
                            ("long-been", V[V.been == "long"], "r"), ("beide, SL 0,5 ATR", V, "r_sl"),
                            ("beide, 1,5× spread", V, "r15"), ("beide, zonder kosten", V, "rf"),
                            ("placebo (ander startuur)", V, "rp")):
            L.append(f"| {var} · {lab} | " + " | ".join(cell(x[x.periode == p], col) for p in PER) + " |")
    pips = df.groupby(["variant", "periode"]).apply(lambda x: (pd.to_numeric(x.rf) * 0.5 * x.atr / 1e-4).mean())
    L += ["", "Zonder kosten in pips per trade: " + " · ".join(f"{v} {p}: {x:+.2f}" for (v, p), x in pips.items()) + ".", ""]
    L += ["## 2. Elk startuur met dezelfde duur en richting (2010–2019 / 2025–26)", ""]
    for var, legs in VARIANTS.items():
        for been, start, dur in legs:
            sh = int(start[:2])
            res = {hh: (np.mean(hours[(var, been, hh)].get("2010", [np.nan]) or [np.nan]),
                        np.mean(hours[(var, been, hh)].get("2025", [np.nan]) or [np.nan])) for hh in range(24)}
            r0 = 1 + sum(v[0] > res[sh][0] for hh, v in res.items() if hh != sh and np.isfinite(v[0]))
            r1 = 1 + sum(v[1] > res[sh][1] for hh, v in res.items() if hh != sh and np.isfinite(v[1]))
            L.append(f"- {var} · {been} {start} NY ({dur:g} u): {res[sh][0]:+.3f}R / {res[sh][1]:+.3f}R → plaats {r0} / {r1} van 24.")
    L.append("")
    oordelen = {}
    for var in VARIANTS:
        tab, oordeel, det = run_abc(df[df.variant == var], SEARCH)
        oordelen[var] = (oordeel, det)
        L += [f"## 3{var}. De 9 zoektochten — variant {var}", ""] + tab + ["", f"Oordeel variant {var}: **{oordeel}**", ""]
    ok, hc = handcheck(full, df)
    L += ["## 4. Handcontrole", "", f"{ok}/10 trades apart nagerekend en gelijk (tijden, prijzen, ATR, R).", "",
          "| variant | been | NY-datum | instap | uitstap | R | zelfde |", "|---|---|---|---|---|---|---|"] + hc + [""]
    L += ["## 5. Weerlegging (spec Bot 4)", ""]
    for var in VARIANTS:
        V = df[df.variant == var]
        c_ok = any(x["ok"] for x in oordelen[var][1] if x["richting"] == "C")
        r26 = V[V.periode == "2026"].r.mean()
        crit = [("toets C slaagt", c_ok), ("2026 netto > 0", r26 > 0), ("> 0 bij 1,5× spread (alle periodes)", V.r15.mean() > 0),
                ("long-been netto > 0 (alle periodes)", V[V.been == "long"].r.mean() > 0),
                ("beter dan de placebo (alle periodes)", V.r.mean() > pd.to_numeric(V.rp).mean())]
        L.append(f"- Variant {var}: " + " · ".join(f"{'✓' if c else '✗'} {n}" for n, c in crit) +
                 f" (2026: {r26:+.3f}R, 1,5×: {V.r15.mean():+.3f}R, long: {V[V.been == 'long'].r.mean():+.3f}R)")
    final = "stoppen" if all(o[0] == "stoppen" for o in oordelen.values()) else " / ".join(f"{k}: {o[0]}" for k, o in oordelen.items())
    L += ["", f"## Oordeel: **{final.upper()}**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
