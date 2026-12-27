"""
H-A v0.1 — eenmalige onderzoekstest (docs/spec_h-a_v0.1.md). Raakt KATSU Live niet.

Gebruik:  python -m scripts.ha_test <map met EURUSD/GBPUSD/XAUUSD_M15_full.pkl> <katsu-data map> <rapport.md>
2020–2024 wordt meteen na het laden weggegooid en nooit gebruikt (reserve-eindtest).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.donchian import (ATR_N, ENTRY_N, EXIT_N, SL_ATR, apply_correlation, max_drawdown, random_trades,
                            simulate_pair)
from katsu.execution import EURUSD, XAUUSD
from scripts.laag2_h4 import GBPUSD

INS = {"EURUSD": EURUSD, "GBPUSD": GBPUSD, "XAUUSD": XAUUSD}
PERIODS = {"2010–2019": ("2010-01-01", "2019-12-31 23:59"), "2025–26": ("2025-01-01", "2026-12-31 23:59")}
SEED = 2026


def load(m15_dir: Path):
    out = {}
    for m in INS:
        b = pd.read_pickle(m15_dir / f"{m}_M15_full.pkl")
        keep = (b.index.year < 2020) | (b.index.year >= 2025)         # 2020–2024 eruit, voor alles
        out[m] = b[keep]
    return out


def frame(trades):
    return pd.DataFrame([{**t.__dict__, "r_voor_swap": t.r_voor_swap, "r_na": t.r_na} for t in trades])


def stats(df: pd.DataFrame, weighted=False):
    if df.empty:
        return dict(n=0, win=np.nan, gem_voor=np.nan, gem_na=np.nan, tot_na=0.0, dd=0.0, hold=np.nan, swap=0.0)
    df = df.sort_values("exit_time")
    w = df["gewicht"].to_numpy() if weighted else np.ones(len(df))
    hold = (df["exit_time"] - df["fill_time"]).dt.total_seconds().mean() / 86400
    return dict(n=len(df), win=(df["r_na"] > 0).mean(), gem_voor=df["r_voor_swap"].mean(), gem_na=df["r_na"].mean(),
                tot_voor=float((df["r_voor_swap"] * w).sum()), tot_na=float((df["r_na"] * w).sum()),
                dd=max_drawdown((df["r_na"] * w).to_numpy()), hold=hold, swap=float((df["swap_r"] * w).sum()))


def monthly(series_time, values, start, end):
    idx = pd.period_range(pd.Timestamp(start), pd.Timestamp(end), freq="M")
    s = pd.Series(values, index=pd.DatetimeIndex(series_time).to_period("M")).groupby(level=0).sum()
    return s.reindex(idx, fill_value=0.0)


# ---------- tweede, eenvoudige uitwerking voor de handcontrole (los van katsu/donchian.py) ----------
def check_trade(b: pd.DataFrame, ins, t) -> dict:
    d1 = b.resample("D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    s = d1.index.get_loc(t.signaal_dag)
    win = d1.iloc[s - ENTRY_N + 1:s + 1]
    long = t.richting == "LONG"
    level = round(win["high"].max() + ins.tick, 10) if long else round(win["low"].min() - ins.tick, 10)
    # Wilder-ATR opnieuw, met een gewone lus over de dagen tot en met s
    trs = []
    for i in range(s + 1):
        h, l = d1["high"].iloc[i], d1["low"].iloc[i]
        trs.append(h - l if i == 0 else max(h - l, abs(h - d1["close"].iloc[i - 1]), abs(l - d1["close"].iloc[i - 1])))
    atr = sum(trs[1:ATR_N + 1]) / ATR_N
    for i in range(ATR_N + 1, s + 1):
        atr = (atr * (ATR_N - 1) + trs[i]) / ATR_N

    def spread(ts, row):
        sp = max(row["spread"] * ins.point, ins.min_spread)
        mins = ts.hour * 60 + ts.minute
        if ins.rollover_min_spread > 0 and (mins >= 23 * 60 + 55 or mins < 90):
            sp = max(2 * sp, ins.rollover_min_spread)
        return sp

    day1 = b[b.index.normalize() == d1.index[s + 1]]
    fill = fill_t = None
    for ts, row in day1.iterrows():
        sp = spread(ts, row)
        if long and row["high"] + sp >= level:
            fill, fill_t = max(level, row["open"] + sp) + ins.slip, ts; break
        if not long and row["low"] <= level:
            fill, fill_t = min(level, row["open"]) - ins.slip, ts; break
    sl = round(round((fill - (1 if long else -1) * SL_ATR * atr) / ins.tick) * ins.tick, 10)
    after = b[b.index >= fill_t]
    exit_px = exit_t = None
    days = list(d1.index)
    for ts, row in after.iterrows():
        sp = spread(ts, row)
        if long and row["low"] <= sl:
            exit_px = (row["open"] if (ts != fill_t and row["open"] <= sl) else sl) - ins.slip
        elif not long and row["high"] + sp >= sl:
            o = row["open"] + sp
            exit_px = (o if (ts != fill_t and o >= sl) else sl) + ins.slip
        if exit_px is not None:
            exit_t = ts; break
        # laatste candle van de dag: kanaal-check op de close
        nxt = after.index[after.index.get_loc(ts) + 1] if after.index.get_loc(ts) + 1 < len(after) else None
        if nxt is None or nxt.normalize() != ts.normalize():
            di = days.index(ts.normalize())
            if di >= EXIT_N:
                prev = d1.iloc[di - EXIT_N:di]
                c = d1["close"].iloc[di]
                if (long and c < prev["low"].min()) or (not long and c > prev["high"].max()):
                    if nxt is None:
                        exit_px = row["close"] - ins.slip if long else row["close"] + sp + ins.slip
                        exit_t = ts
                    else:
                        r2 = after.loc[nxt]
                        exit_px = r2["open"] - ins.slip if long else r2["open"] + spread(nxt, r2) + ins.slip
                        exit_t = nxt
                    break
    if exit_px is None:
        ts = after.index[-1]; row = after.iloc[-1]
        exit_px = row["close"] - ins.slip if long else row["close"] + spread(ts, row) + ins.slip
        exit_t = ts
    risk = abs(fill - sl)
    r = (exit_px - fill) / risk * (1 if long else -1)
    return dict(fill=fill, sl=sl, exit_time=exit_t, exit=exit_px, r_bruto=r)


def main(m15_dir, data_dir, out_md):
    m15_dir, data_dir, out_md = Path(m15_dir), Path(data_dir), Path(out_md)
    bars = load(m15_dir)
    rng = np.random.default_rng(SEED)
    all_tr, rnd, checks = {}, {}, []
    for p, (a, z) in PERIODS.items():
        trs, rr = [], []
        for m, ins in INS.items():
            b = bars[m][a:z]
            t = simulate_pair(b, ins, m)
            trs += t
            rr += random_trades(b, ins, m, 3 * max(len(t), 1), rng)
        apply_correlation(trs)
        all_tr[p], rnd[p] = frame(trs), frame(rr)
    # handcontrole: 10 willekeurige trades over beide periodes
    pool = [(p, i) for p in PERIODS for i in range(len(all_tr[p]))]
    pick = [pool[i] for i in np.random.default_rng(SEED + 1).choice(len(pool), 10, replace=False)]
    for p, i in pick:
        row = all_tr[p].iloc[i]
        a, z = PERIODS[p]
        chk = check_trade(bars[row.markt][a:z], INS[row.markt], row)
        same = (abs(chk["fill"] - row.fill) < 1e-9 and abs(chk["sl"] - row.sl) < 1e-9
                and chk["exit_time"] == row.exit_time and abs(chk["r_bruto"] - row.r_bruto) < 1e-9)
        checks.append((p, row, chk, same))

    # ---- Test #1 maandreeks ----
    hist = Path(data_dir) / "historiek"
    t1 = pd.concat([pd.read_csv(hist / "T1_voor_2025.csv", parse_dates=["fill_time"]),
                    pd.read_csv(hist / "T1_2025_26.csv", parse_dates=["fill_time"])])
    last = max(b.index.max() for b in bars.values())

    L = [f"# H-A v0.1 — Daily Donchian trendvolgen · resultaat", "",
         f"Eenmalige run volgens `docs/spec_h-a_v0.1.md` (één variant, niets afgesteld). Data tot "
         f"{last:%d-%m-%Y}. 2020–2024 is meteen weggegooid en niet gebruikt (reserve-eindtest). Alle R na spread, commissie en "
         "slippage; 'na' = ook na swap (huidige IC-tarieven, benadering).", ""]
    decision = {}
    for p, (a, z) in PERIODS.items():
        df, rd = all_tr[p], rnd[p]
        L += [f"## {p}", "", "| pair | trades | winrate | gem. R vóór swap | gem. R na | totaal R na | max DD (R) | "
              "gem. houdduur (d) | swap (R) |", "|---|---|---|---|---|---|---|---|---|"]
        for m in list(INS) + ["totaal"]:
            sub = df if m == "totaal" else df[df.markt == m]
            s = stats(sub, weighted=(m == "totaal"))
            if s["n"] == 0:
                L.append(f"| {m} | 0 | – | – | – | – | – | – | – |"); continue
            L.append(f"| {m} | {s['n']} | {s['win']:.0%} | {s['gem_voor']:+.3f} | {s['gem_na']:+.3f} | "
                     f"{s['tot_na']:+.1f} | {s['dd']:.1f} | {s['hold']:.1f} | {s['swap']:.1f} |")
        L.append("")
        L.append("Totaal-rij: totaal R, drawdown en swap mét de EUR/GBP-regel (0,5R); gem. R per trade zonder gewicht.")
        L.append("")
        # uitschieter
        best = df["r_na"].max()
        zonder = df["r_na"].drop(df["r_na"].idxmax()).mean()
        top5 = df["r_na"].nlargest(5).sum()
        L += [f"- Beste trade: {best:+.2f}R. Gemiddelde zonder de beste trade: {zonder:+.3f}R. "
              f"De 5 beste trades samen: {top5:+.1f}R van {df['r_na'].sum():+.1f}R totaal (zonder gewicht).",
              f"- Uitstap: " + ", ".join(f"{k} {v}" for k, v in df["reden"].value_counts().items()) + ".",
              f"- Long {int((df.richting == 'LONG').sum())} · short {int((df.richting == 'SHORT').sum())}; "
              f"gem. R na: long {df[df.richting == 'LONG'].r_na.mean():+.3f}, "
              f"short {df[df.richting == 'SHORT'].r_na.mean():+.3f}.", ""]
        # willekeurige instap
        rs = stats(rd)
        L += [f"**Willekeurige instap** (zelfde SL, exit en kosten; {rs['n']} trades, vaste seed): "
              f"gem. {rs['gem_na']:+.3f}R na kosten, winrate {rs['win']:.0%}. "
              f"H-A minus willekeurig: {df['r_na'].mean() - rs['gem_na']:+.3f}R per trade.", ""]
        # correlatie met Test #1 (maanden)
        t1p = t1[(t1.fill_time >= a) & (t1.fill_time <= z)]
        mt1 = monthly(t1p.fill_time, t1p.r_echt.to_numpy(), a, min(pd.Timestamp(z), last))
        mha = monthly(df.exit_time, (df.r_na * df.gewicht).to_numpy(), a, min(pd.Timestamp(z), last))
        corr = float(np.corrcoef(mt1, mha)[0, 1])
        dd1, dd2 = max_drawdown(mt1.to_numpy()), max_drawdown((mt1 + mha).to_numpy())
        L += [f"**Samen met Test #1** (per maand, {len(mt1)} maanden; Test #1 {len(t1p)} trades, {mt1.sum():+.1f}R):",
              f"- correlatie van de maand-R: {corr:+.2f}",
              f"- max drawdown per maand: Test #1 alleen {dd1:.1f}R · Test #1 + H-A {dd2:.1f}R "
              f"({dd2 / dd1:.0%} van Test #1 alleen)" if dd1 > 0 else "- max drawdown: Test #1 heeft geen drawdown",
              f"- totaal: Test #1 {mt1.sum():+.1f}R · H-A {mha.sum():+.1f}R · samen {(mt1 + mha).sum():+.1f}R", ""]
        rv = df["r_voor_swap"]
        mhv = monthly(df.exit_time, (rv * df.gewicht).to_numpy(), a, min(pd.Timestamp(z), last))
        decision[p] = dict(gem=df["r_na"].mean(), zonder=zonder, ratio=(dd2 / dd1 if dd1 > 0 else np.inf),
                           gem_v=rv.mean(), zonder_v=rv.drop(rv.idxmax()).mean(),
                           ratio_v=(max_drawdown((mt1 + mhv).to_numpy()) / dd1 if dd1 > 0 else np.inf))

    # ---- handcontrole ----
    ok = sum(c[3] for c in checks)
    L += ["## Handcontrole: 10 willekeurige trades opnieuw uitgerekend", "",
          f"Een tweede, aparte uitwerking (gewone lus over de candles, eigen ATR en kanaal) rekende {ok}/10 "
          "trades exact hetzelfde uit (vulprijs, SL, uitstaptijd en R).", "",
          "| periode | pair | richting | vulling | SL | uitstap | reden | R bruto | zelfde |", "|---|---|---|---|---|---|---|---|---|"]
    for p, r, c, same in checks:
        L.append(f"| {p} | {r.markt} | {r.richting} | {r.fill_time:%d-%m-%Y %H:%M} @ {r.fill:.5g} | {r.sl:.5g} | "
                 f"{r.exit_time:%d-%m-%Y %H:%M} @ {r.exit:.5g} | {r.reden} | {r.r_bruto:+.3f} | "
                 f"{'ja' if same else 'NEE: ' + str(c)} |")
    L.append("")

    # ---- beslisregel ----
    A = all(d["gem"] >= 0.05 and d["zonder"] >= 0 for d in decision.values())
    B = all(d["gem"] >= 0 and d["ratio"] <= 0.80 for d in decision.values())
    go = A or B
    L += ["## Beslisregel (vooraf vastgelegd, spec §5)", ""]
    for p, d in decision.items():
        L.append(f"- {p}: gem. R na kosten {d['gem']:+.3f} (A vraagt ≥ +0,05; B vraagt ≥ 0) · zonder beste trade "
                 f"{d['zonder']:+.3f} · DD Test #1 + H-A = {d['ratio']:.0%} van Test #1 alleen (B vraagt ≤ 80%)")
    L += ["", f"- A: {'gehaald' if A else 'niet gehaald'} · B: {'gehaald' if B else 'niet gehaald'}", "",
          "Robuustheid (alleen informatie): zelfs als swap volledig gratis zou zijn:"]
    for p, d in decision.items():
        L.append(f"- {p}: gem. R {d['gem_v']:+.3f} · zonder beste trade {d['zonder_v']:+.3f} · DD-verhouding "
                 f"{d['ratio_v']:.0%}")
    Av = all(d["gem_v"] >= 0.05 and d["zonder_v"] >= 0 for d in decision.values())
    Bv = all(d["gem_v"] >= 0 and d["ratio_v"] <= 0.80 for d in decision.values())
    L += [f"- A {'gehaald' if Av else 'niet gehaald'} · B {'gehaald' if Bv else 'niet gehaald'} "
          f"→ het besluit hangt {'WEL' if (Av or Bv) != go else 'niet'} af van de swap-benadering.", "",
          f"**Besluit: {'GO naar schaduw-logging (aparte spec, akkoord Gitchi nodig)' if go else 'NO-GO — stoppen, niet bijsturen'}.**", ""]
    out_md.write_text("\n".join(L), encoding="utf-8")
    od = Path(data_dir) / "ha"
    od.mkdir(exist_ok=True)
    for p, df in all_tr.items():
        df.to_csv(od / f"ha_v0.1_{p.replace('–', '-')}.csv", index=False)
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
