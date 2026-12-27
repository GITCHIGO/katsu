"""
H-C v0.1 — Test #1 + 60-daags trendfilter, eenmalige diagnose (docs/spec_h-c_v0.1.md). Raakt KATSU Live niet.

Gebruik: python -m scripts.hc_test <map met *_M15_2010*.csv> <katsu-data map> <rapport.md>
Geen enkele trade in 2020–2024; koersen van vóór 2025 alleen als aanloop (zoals de bestaande Test #1-historiek).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

import scripts.vooruittest as V
from katsu.data import load_mt5_csv
from katsu.donchian import max_drawdown
from katsu.trendfilter import LOOKBACK, d1_closes, trend_state, welch_t
from scripts.analyse_historiek import find_csv

NAME = "Test #1 (FVG)"
MARKETS = ("EURUSD", "GBPUSD", "XAUUSD")
END = pd.Timestamp("2026-10-10")
PERIODS = {  # naam: (aanloop vanaf, signalen vanaf, signalen tot, candles tot)
    "2010–2019": ("2009-06-01", "2010-01-01", "2020-01-01", "2020-02-01"),
    "2025–26": ("2023-01-01", "2025-01-01", str(END.date()), str((END + pd.Timedelta(days=15)).date())),
}
SEED = 20261021          # zelfde seed als de historiek (placebo-kolommen; raakt de trades niet)


def with_trend(df, bars):
    parts = []
    for m, g in df.groupby("markt", sort=False):
        st = trend_state(g["t_sig"], g["richting"], d1_closes(bars[m]))
        st.index = g.index
        parts.append(st)
    return df.join(pd.concat(parts))


def stats(tr):
    if len(tr) == 0:
        return dict(n=0, win=np.nan, gem=np.nan, tot=0.0, dd=0.0)
    tr = tr.sort_values("exit_time")
    r = tr["r_net"].to_numpy(float)
    return dict(n=len(r), win=float((r > 0).mean()), gem=float(r.mean()), tot=float(r.sum()), dd=max_drawdown(r))


def fmt(s, dd=True):
    if s["n"] == 0:
        return "0 | – | – | –" + (" | –" if dd else "")
    out = f"{s['n']} | {s['win']:.0%} | {s['gem']:+.3f} | {s['tot']:+.1f}"
    return out + (f" | {s['dd']:.1f}" if dd else "")


def check(row, bars):
    """Tweede, aparte berekening van de dagsloten voor één trade."""
    b = bars[row.markt]
    c = b["close"].resample("D").last().dropna()
    d = pd.Timestamp(row.t_sig).normalize()
    prev = c[c.index < d]
    c1, c0 = prev.iloc[-1], prev.iloc[-1 - LOOKBACK]
    long = row.richting == "long"
    mee = (c1 > c0) if long else (c1 < c0)
    return dict(d1=prev.index[-1], d61=prev.index[-1 - LOOKBACK], c1=c1, c0=c0, mee=bool(mee),
                voor_signaal=bool(prev.index[-1] < d and prev.index[-1 - LOOKBACK] < d))


def main(folder, data_dir, out_md):
    raw = {m: load_mt5_csv(find_csv(folder, m)) for m in MARKETS}
    L = ["# H-C v0.1 — Test #1 + 60-daags trendfilter · resultaat", "",
         "Eenmalige run volgens `docs/spec_h-c_v0.1.md` (één variant). Zelfde Test #1-code, uitvoering en kosten; "
         "alleen het filter op afgesloten dagsloten is toegevoegd. Geen trades in 2020–2024. R = na alle kosten "
         "(spread, commissie, slippage, swap).", ""]
    dec, checks = {}, []
    rng_pick = np.random.default_rng(7)
    for p, (warm, s0, s1, b1) in PERIODS.items():
        bars = {m: b[(b.index >= warm) & (b.index < b1)] for m, b in raw.items()}
        mask = lambda t, s0=s0, s1=s1: np.asarray((t >= s0) & (t < s1))
        df = V.rows_for(bars, mask, np.random.default_rng(SEED))
        assert not ((df.t_sig >= "2020-01-01") & (df.t_sig < "2025-01-01")).any(), "signaal in 2020–2024!"
        df = with_trend(df, bars)
        known = df[df.trend60 != "onbekend"]
        n_unknown = int(V.setup_trades(df, NAME).pipe(lambda x: (x.trend60 == "onbekend").sum()))
        base = V.setup_trades(known, NAME)
        base = base[~base.loopt]
        hc = V.setup_trades(known[known.trend60 == "mee"], NAME)
        hc = hc[~hc.loopt]
        out = base[base.trend60 != "mee"]
        key = lambda x: set(zip(x.markt, x.t_sig, x.richting))
        nieuw = len(key(hc) - key(base))
        L += [f"## {p}", "",
              f"Signalen van {pd.Timestamp(s0):%d-%m-%Y} t/m {pd.Timestamp(s1) - pd.Timedelta(days=1):%d-%m-%Y}. Zonder geldige filterwaarde (te weinig dagen aan het begin): "
              f"{n_unknown} trades, in geen van beide reeksen meegeteld.", "",
              "| pair | reeks | trades | winrate | gem. R | totaal R | max DD (R) |", "|---|---|---|---|---|---|---|"]
        for m in list(MARKETS) + ["totaal"]:
            f = (lambda x: x) if m == "totaal" else (lambda x, m=m: x[x.markt == m])
            for lab, x in (("Test #1 zonder filter", base), ("**H-C (met filter)**", hc), ("weggefilterd", out)):
                L.append(f"| {m} | {lab} | {fmt(stats(f(x)))} |")
        L += ["", "| pair | Δ gem. R (H-C − Test #1) | t (behouden vs weggefilterd) | nieuw erbij in H-C |",
              "|---|---|---|---|"]
        for m in list(MARKETS) + ["totaal"]:
            f = (lambda x: x) if m == "totaal" else (lambda x, m=m: x[x.markt == m])
            sb, sh = stats(f(base)), stats(f(hc))
            kept = f(base)[f(base).trend60 == "mee"].r_net
            t = welch_t(kept, f(out).r_net)
            nw = len(key(f(hc)) - key(f(base)))
            L.append(f"| {m} | {sh['gem'] - sb['gem']:+.3f} | {t:+.2f} | {nw} |")
        sb, sh, so = stats(base), stats(hc), stats(out)
        L += ["", f"- Het filter houdt {sh['n']} van de {sb['n']} trades over "
              f"({sh['n'] / sb['n']:.0%}); {nieuw} daarvan komen er nieuw bij omdat een eerdere trade niet meer blokkeert.",
              f"- Mee met de trend {sh['gem']:+.3f}R per trade · tegen de trend {so['gem']:+.3f}R per trade.",
              f"- Long/short in H-C: {int((hc.richting == 'long').sum())}/{int((hc.richting == 'short').sum())} "
              f"(Test #1: {int((base.richting == 'long').sum())}/{int((base.richting == 'short').sum())}).", ""]
        dec[p] = dict(delta=sh["gem"] - sb["gem"], hc=sh["gem"], base=sb["gem"])
        od = Path(data_dir) / "ha"
        od.mkdir(exist_ok=True)
        hc[["markt", "richting", "t_sig", "fill_time", "exit_time", "uitkomst", "r_net", "trend60"]].to_csv(
            od / f"hc_v0.1_{p.replace('–', '-')}.csv", index=False)
        for i in rng_pick.choice(len(hc), 5, replace=False):
            row = hc.iloc[i]
            twin = base[(base.markt == row.markt) & (base.t_sig == row.t_sig) & (base.richting == row.richting)]
            checks.append((p, row, check(row, bars), twin))

    ok = 0
    L += ["## Handcontrole: 10 willekeurige H-C-trades", "",
          "Dagsloten apart opnieuw berekend (kalenderdagen met data, gewone filter op datum < signaaldag).", "",
          "| periode | pair | richting | signaal | D−1 (slot) | D−61 (slot) | vóór signaaldag | beslissing klopt | "
          "trade = Test #1 |", "|---|---|---|---|---|---|---|---|---|"]
    for p, r, c, twin in checks:
        same_close = abs(c["c1"] - r.close_d1) < 1e-12 and abs(c["c0"] - r.close_d61) < 1e-12
        if len(twin):
            tw = twin.iloc[0]
            same_trade = (tw.fill_time == r.fill_time and tw.exit_time == r.exit_time and abs(tw.r_net - r.r_net) < 1e-12)
            st = "ja" if same_trade else "NEE"
        else:
            same_trade, st = True, "nieuw (zat niet in Test #1: geblokkeerd)"
        good = c["voor_signaal"] and c["mee"] and same_close and same_trade
        ok += good
        L.append(f"| {p} | {r.markt} | {r.richting} | {pd.Timestamp(r.t_sig):%d-%m-%Y %H:%M} | "
                 f"{c['d1']:%d-%m-%Y} ({c['c1']:.5g}) | {c['d61']:%d-%m-%Y} ({c['c0']:.5g}) | "
                 f"{'ja' if c['voor_signaal'] else 'NEE'} | {'ja' if (c['mee'] and same_close) else 'NEE'} | {st} |")
    L += ["", f"{ok}/10 trades in orde.", ""]

    g1 = all(d["delta"] >= 0.05 for d in dec.values())
    g2 = dec["2010–2019"]["hc"] >= 0.0
    g3 = dec["2025–26"]["hc"] >= 0.20
    go = g1 and g2 and g3
    L += ["## Beslisregel (vooraf vastgelegd, spec §5)", ""]
    for p, d in dec.items():
        L.append(f"- {p}: Test #1 {d['base']:+.3f}R → H-C {d['hc']:+.3f}R per trade (Δ {d['delta']:+.3f}; vereist ≥ +0,05)")
    L += [f"- Δ ≥ +0,05 in beide periodes: {'ja' if g1 else 'nee'}",
          f"- H-C 2010–2019 ≥ 0,00R: {'ja' if g2 else 'nee'} ({dec['2010–2019']['hc']:+.3f})",
          f"- H-C 2025–26 ≥ +0,20R: {'ja' if g3 else 'nee'} ({dec['2025–26']['hc']:+.3f})", "",
          f"**Besluit: {'GO naar een vervolg-spec (KATSU Live blijft ongewijzigd)' if go else 'NO-GO — stoppen, niet bijsturen op 30/50/100 dagen'}.**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
