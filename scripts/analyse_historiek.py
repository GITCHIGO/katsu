"""
KATSU Analyse — historische referentie per setup (docs/analyse_spec.md §3).
Zelfde code als de backtest/KATSU Live (vooruittest.rows_for + setup_trades), daarna per trade het pad in R
met katsu.analyse (zelfde metingen als live).

Periodes:
- voor_2025: 2010–2019 + ONEVEN maanden 2020–2024 (de even maanden 2020–2024 blijven onaangeroerd, werkregel 7)
- 2025_26:   1 jan 2025 – 9 okt 2026 (verkenningsdata)

Gebruik: python -m scripts.analyse_historiek <map met *_M15_2010*.csv> <uitmap voor trades-csv> [<samenvatting.json>]
Standaard samenvatting: katsu/analyse_historiek.json (wordt door KATSU Live ingelezen).
"""
from __future__ import annotations

import glob
import json
import os
import sys
from dataclasses import replace

import numpy as np
import pandas as pd

from katsu import analyse as A
from katsu.data import load_mt5_csv
from katsu.execution import M1
import scripts.vooruittest as V
from scripts.dashboard_build import INS

MARKETS = ("EURUSD", "GBPUSD", "XAUUSD")
END = pd.Timestamp("2026-10-10")
PERIODS = {
    "voor_2025": (pd.Timestamp("2009-06-01"),
                  lambda t: np.asarray((t >= "2010-01-01") & (t < "2025-01-01") & ((t.year < 2020) | (t.month % 2 == 1)))),
    "2025_26": (pd.Timestamp("2023-01-01"), lambda t: np.asarray((t >= "2025-01-01") & (t < END))),
}


def find_csv(folder, m):
    f = sorted(glob.glob(os.path.join(folder, f"*{m}_M15_2010*.csv")))
    if not f:
        raise FileNotFoundError(f"geen {m}_M15_2010*.csv in {folder}")
    return f[0]


def even_month(t) -> bool:
    t = pd.Timestamp(t)
    return 2020 <= t.year <= 2024 and t.month % 2 == 0


def records(tr: pd.DataFrame, bars: dict, setup: str) -> list[dict]:
    """Eén record per historische trade, met dezelfde metingen als live."""
    out, sp = [], {}
    eod = setup.startswith("AMD")
    for row in tr.itertuples(index=False):
        m = row.markt
        ins = replace(INS[m], min_sl_atr=0.0)
        if m not in sp:
            sp[m] = M1(bars[m], ins).sp
        fill, sl, tp = float(row.fill_px), float(row.sl_px), float(row.tp_px)
        risk = abs(fill - sl)
        if not risk > 0:
            continue
        ft, et = pd.Timestamp(row.fill_time), pd.Timestamp(row.exit_time)
        tp_r = abs(tp - fill) / risk
        in_fill = row.uitkomst == "SL" and et.floor("15min") == ft.floor("15min")
        end = A._window_end({"close_eod": eod}, ft)
        hi, lo, cl, cut = A.path(bars[m], ft, fill, sl, row.richting, end, sp[m])
        out.append({"setup": A.SETUP_KORT.get(setup, setup), "markt": m, "richting": row.richting, "fill_time": str(ft),
                    "uitkomst": row.uitkomst, "pad_uitkomst": A.own_outcome(hi, lo, tp_r, in_fill), "tp_r": round(tp_r, 3), "r_echt": float(row.r_net),
                    "cost_r": round(A._cost_r(ins, risk), 4), "afgekapt": cut,
                    "week": str(ft.to_period("W")), **A.metrics(hi, lo, tp_r, in_fill, cl)})
    return out


def main(folder, outdir, summary_path=None):
    summary_path = summary_path or A.HISTORIEK
    os.makedirs(outdir, exist_ok=True)
    raw = {m: load_mt5_csv(find_csv(folder, m)) for m in MARKETS}
    res = {}
    for pname, (warm, mask) in PERIODS.items():
        bars = {m: b[(b.index >= warm) & (b.index < END + pd.Timedelta(days=15))] for m, b in raw.items()}
        df = V.rows_for(bars, mask, np.random.default_rng(20261021))
        for name in V.PRESETS:
            tr = V.setup_trades(df, name)
            tr = tr[~tr.loopt]
            assert not any(even_month(t) for t in tr.t_sig) or pname != "voor_2025", "even maand 2020–24 gebruikt!"
            recs = records(tr, bars, name)
            short = A.SETUP_KORT.get(name, name)
            pd.DataFrame(recs).to_csv(os.path.join(outdir, f"{short}_{pname}.csv"), index=False)
            res.setdefault(short, {})[pname] = A.summarize(recs)
            print(short, pname, res[short][pname]["n"], res[short][pname].get("wat_als"), flush=True)
    res["_info"] = {"periodes": {"voor_2025": "2010–2019 + oneven maanden 2020–2024", "2025_26": "jan 2025 – 9 okt 2026"},
                    "berekend": str(pd.Timestamp.now().floor("s")), "even_maanden_2020_24": "niet gebruikt"}
    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    return res


if __name__ == "__main__":
    main(*sys.argv[1:4])
