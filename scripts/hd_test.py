"""
H-D v0.1 — eenmalige onderzoekstest (docs/spec_h-d_v0.1.md). Raakt KATSU Live niet.

Gebruik:  python -m scripts.hd_test <map met *_M15_full.pkl> <katsu-data map> <rapport.md>
2020–2024 wordt meteen na het laden weggegooid en nooit gebruikt (reserve-eindtest).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.donchian import apply_correlation, max_drawdown
from katsu.meanrev import ATR_N, HIGH, LOW, MAX_DAYS, SL_ATR, SMA_N, random_trades, simulate_pair
from scripts.ha_test import INS, PERIODS, frame, load, monthly, stats

SEED = 2027
EXITS = ("SIGNAAL", "TIJD", "SL", "EINDE_PERIODE")


# ---------- tweede, eenvoudige uitwerking voor de handcontrole (los van katsu/meanrev.py) ----------
def check_trade(b: pd.DataFrame, ins, t) -> dict:
    d1 = b.resample("D").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    s = d1.index.get_loc(t.signaal_dag)
    c = list(d1["close"])
    # RSI(2) met een gewone lus
    g = [max(c[i] - c[i - 1], 0) for i in range(1, s + 1)]
    lo = [max(c[i - 1] - c[i], 0) for i in range(1, s + 1)]
    ag, al = sum(g[:2]) / 2, sum(lo[:2]) / 2
    for i in range(2, len(g)):
        ag, al = (ag + g[i]) / 2, (al + lo[i]) / 2
    rsi = (50.0 if ag == 0 else 100.0) if al == 0 else 100 - 100 / (1 + ag / al)
    long = rsi < LOW
    assert long or rsi > HIGH, f"geen signaal: RSI {rsi}"
    # ATR(14) Wilder met een gewone lus
    tr = [d1["high"].iloc[0] - d1["low"].iloc[0]]
    for i in range(1, s + 1):
        h, l, pc = d1["high"].iloc[i], d1["low"].iloc[i], c[i - 1]
        tr.append(max(h - l, abs(h - pc), abs(l - pc)))
    atr = sum(tr[1:ATR_N + 1]) / ATR_N
    for i in range(ATR_N + 1, s + 1):
        atr = (atr * (ATR_N - 1) + tr[i]) / ATR_N

    def spread(ts, row):
        sp = max(row["spread"] * ins.point, ins.min_spread)
        m = ts.hour * 60 + ts.minute
        if ins.rollover_min_spread > 0 and (m >= 23 * 60 + 55 or m < 90):
            sp = max(2 * sp, ins.rollover_min_spread)
        return sp

    e_day = d1.index[s + 1]
    rows = b[b.index >= e_day]
    ts0, r0 = rows.index[0], rows.iloc[0]
    fill = r0["open"] + spread(ts0, r0) + ins.slip if long else r0["open"] - ins.slip
    sl = round(round((fill - (1 if long else -1) * SL_ATR * atr) / ins.tick) * ins.tick, 10)
    days = list(d1.index)
    e = days.index(e_day)
    for j, (ts, row) in enumerate(rows.iterrows()):
        sp = spread(ts, row)
        if long and row["low"] <= sl:
            px = (row["open"] if (j > 0 and row["open"] <= sl) else sl) - ins.slip
            return dict(fill=fill, sl=sl, exit_time=ts, exit=px, reden="SL", rsi=rsi)
        if not long and row["high"] + sp >= sl:
            o = row["open"] + sp
            px = (o if (j > 0 and o >= sl) else sl) + ins.slip
            return dict(fill=fill, sl=sl, exit_time=ts, exit=px, reden="SL", rsi=rsi)
        last_of_day = j + 1 == len(rows) or rows.index[j + 1].normalize() != ts.normalize()
        if last_of_day:
            di = days.index(ts.normalize())
            sma = sum(c[di - SMA_N + 1:di + 1]) / SMA_N
            sig = (c[di] > sma) if long else (c[di] < sma)
            if sig or di - e >= MAX_DAYS - 1:
                if j + 1 == len(rows):
                    break
                nts, nr = rows.index[j + 1], rows.iloc[j + 1]
                px = nr["open"] - ins.slip if long else nr["open"] + spread(nts, nr) + ins.slip
                return dict(fill=fill, sl=sl, exit_time=nts, exit=px, reden="SIGNAAL" if sig else "TIJD", rsi=rsi)
    ts, row = rows.index[-1], rows.iloc[-1]
    px = row["close"] - ins.slip if long else row["close"] + spread(ts, row) + ins.slip
    return dict(fill=fill, sl=sl, exit_time=ts, exit=px, reden="EINDE_PERIODE", rsi=rsi)


def main(m15_dir, data_dir, out_md):
    m15_dir, data_dir, out_md = Path(m15_dir), Path(data_dir), Path(out_md)
    bars = load(m15_dir)
    rng = np.random.default_rng(SEED)
    all_tr, rnd = {}, {}
    for p, (a, z) in PERIODS.items():
        trs, rr = [], []
        for m, ins in INS.items():
            b = bars[m][a:z]
            t = simulate_pair(b, ins, m)
            trs += t
            rr += random_trades(b, ins, m, 3 * max(len(t), 1), rng)
        apply_correlation(trs)
        all_tr[p], rnd[p] = frame(trs), frame(rr)
    pool = [(p, i) for p in PERIODS for i in range(len(all_tr[p]))]
    pick = [pool[i] for i in np.random.default_rng(SEED + 1).choice(len(pool), 10, replace=False)]
    checks = []
    for p, i in pick:
        row = all_tr[p].iloc[i]
        a, z = PERIODS[p]
        chk = check_trade(bars[row.markt][a:z], INS[row.markt], row)
        same = (abs(chk["fill"] - row.fill) < 1e-9 and abs(chk["sl"] - row.sl) < 1e-9 and chk["reden"] == row.reden
                and chk["exit_time"] == row.exit_time and abs(chk["exit"] - row.exit) < 1e-9)
        checks.append((p, row, chk, same))

    hist = data_dir / "historiek"
    t1 = pd.concat([pd.read_csv(hist / "T1_voor_2025.csv", parse_dates=["fill_time"]),
                    pd.read_csv(hist / "T1_2025_26.csv", parse_dates=["fill_time"])])
    last = max(b.index.max() for b in bars.values())
    L = ["# H-D v0.1 — D1 mean-reversion RSI(2) · resultaat", "",
         f"Eenmalige run volgens `docs/spec_h-d_v0.1.md` (één parameterset, niets afgesteld). Data tot "
         f"{last:%d-%m-%Y}. 2020–2024 is meteen weggegooid en niet gebruikt (reserve-eindtest). Alle R na spread "
         "(ook de verbreding rond middernacht, want de instap is op de dagopen), commissie en slippage; 'na' = ook na "
         "swap (huidige IC-tarieven, benadering).", ""]
    decision = {}
    for p, (a, z) in PERIODS.items():
        df, rd = all_tr[p], rnd[p]
        L += [f"## {p}", "", "| pair | trades | winrate | gem. R vóór swap | gem. R na | totaal R na | max DD (R) | "
              "gem. houdduur (d) | swap (R) | SIGNAAL / TIJD / SL |", "|---|---|---|---|---|---|---|---|---|---|"]
        for m in list(INS) + ["totaal"]:
            sub = df if m == "totaal" else df[df.markt == m]
            s = stats(sub, weighted=(m == "totaal"))
            if s["n"] == 0:
                L.append(f"| {m} | 0 | – | – | – | – | – | – | – | – |"); continue
            vc = sub["reden"].value_counts()
            ex = " / ".join(str(int(vc.get(k, 0))) for k in EXITS[:3])
            L.append(f"| {m} | {s['n']} | {s['win']:.0%} | {s['gem_voor']:+.3f} | {s['gem_na']:+.3f} | "
                     f"{s['tot_na']:+.1f} | {s['dd']:.1f} | {s['hold']:.1f} | {s['swap']:.1f} | {ex} |")
        L += ["", "Totaal-rij: totaal R, drawdown en swap mét de EUR/GBP-regel (0,5R); gem. R per trade zonder gewicht.",
              ""]
        best = df["r_na"].max()
        zonder = df["r_na"].drop(df["r_na"].idxmax()).mean()
        kost = (df["commissie_r"]).mean()
        L += [f"- Beste trade: {best:+.2f}R. Gemiddelde zonder de beste trade: {zonder:+.3f}R.",
              f"- Gem. commissie per trade {kost:.3f}R · gem. swap per trade {df['swap_r'].mean():.3f}R.",
              f"- Long {int((df.richting == 'LONG').sum())} · short {int((df.richting == 'SHORT').sum())}; "
              f"gem. R na: long {df[df.richting == 'LONG'].r_na.mean():+.3f}, "
              f"short {df[df.richting == 'SHORT'].r_na.mean():+.3f}.", ""]
        rs = stats(rd)
        L += [f"**Willekeurige instap** (zelfde SL, uitstap en kosten; {rs['n']} trades, vaste seed): "
              f"gem. {rs['gem_na']:+.3f}R na kosten, winrate {rs['win']:.0%}. "
              f"H-D minus willekeurig: {df['r_na'].mean() - rs['gem_na']:+.3f}R per trade.", ""]
        t1p = t1[(t1.fill_time >= a) & (t1.fill_time <= z)]
        zz = min(pd.Timestamp(z), last)
        mt1 = monthly(t1p.fill_time, t1p.r_echt.to_numpy(), a, zz)
        mhd = monthly(df.exit_time, (df.r_na * df.gewicht).to_numpy(), a, zz)
        corr = float(np.corrcoef(mt1, mhd)[0, 1])
        dd1, dd2 = max_drawdown(mt1.to_numpy()), max_drawdown((mt1 + mhd).to_numpy())
        L += [f"**Samen met Test #1** (per maand, {len(mt1)} maanden; Test #1 {len(t1p)} trades, {mt1.sum():+.1f}R):",
              f"- correlatie van de maand-R: {corr:+.2f}",
              f"- max drawdown per maand: Test #1 alleen {dd1:.1f}R · Test #1 + H-D {dd2:.1f}R ({dd2 / dd1:.0%} van Test #1 alleen)",
              f"- totaal: Test #1 {mt1.sum():+.1f}R · H-D {mhd.sum():+.1f}R · samen {(mt1 + mhd).sum():+.1f}R", ""]
        rv = df["r_voor_swap"]
        mhv = monthly(df.exit_time, (rv * df.gewicht).to_numpy(), a, zz)
        decision[p] = dict(gem=df["r_na"].mean(), zonder=zonder, ratio=dd2 / dd1, gem_v=rv.mean(),
                           zonder_v=rv.drop(rv.idxmax()).mean(), ratio_v=max_drawdown((mt1 + mhv).to_numpy()) / dd1)

    ok = sum(c[3] for c in checks)
    L += ["## Handcontrole: 10 willekeurige trades opnieuw uitgerekend", "",
          f"Een tweede, aparte uitwerking (gewone lussen voor RSI, ATR, SMA en de candles) rekende {ok}/10 trades "
          "exact hetzelfde uit (vulprijs, SL, reden, uitstaptijd en -prijs).", "",
          "| periode | pair | richting | RSI(2) signaaldag | vulling | SL | uitstap | reden | R bruto | zelfde |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for p, r, c, same in checks:
        L.append(f"| {p} | {r.markt} | {r.richting} | {c['rsi']:.1f} | {r.fill_time:%d-%m-%Y %H:%M} @ {r.fill:.5g} | "
                 f"{r.sl:.5g} | {r.exit_time:%d-%m-%Y %H:%M} @ {r.exit:.5g} | {r.reden} | {r.r_bruto:+.3f} | "
                 f"{'ja' if same else 'NEE: ' + str(c)} |")
    L.append("")
    A = all(d["gem"] >= 0.05 and d["zonder"] >= 0 for d in decision.values())
    B = all(d["gem"] >= 0 and d["ratio"] <= 0.80 for d in decision.values())
    go = A or B
    L += ["## Beslisregel (vooraf vastgelegd, spec §5)", ""]
    for p, d in decision.items():
        L.append(f"- {p}: gem. R na kosten {d['gem']:+.3f} (A vraagt ≥ +0,05; B vraagt ≥ 0) · zonder beste trade "
                 f"{d['zonder']:+.3f} · DD Test #1 + H-D = {d['ratio']:.0%} van Test #1 alleen (B vraagt ≤ 80%)")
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
    od = data_dir / "ha"
    od.mkdir(exist_ok=True)
    for p, df in all_tr.items():
        df.to_csv(od / f"hd_v0.1_{p.replace('–', '-')}.csv", index=False)
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
