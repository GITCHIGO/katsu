"""
Gedetailleerd trade-rapport per strategie + één overzicht over alle strategieën (besluit Gitchi, 2 jan 2027):
wat loopt goed en wat slecht, per richting, pair, weekdag, uur, sessie, maand, houdduur, uitstap en de eigen
kenmerken van elke strategie, per periode. Alleen beschrijvend: niets hierin is een filter dat al getest is.

Label per kenmerkwaarde (vast, vooraf):
  - "helpt"   : in elke periode met ≥ 30 trades minstens +0,10R beter dan het gemiddelde van die strategie in die
                periode, en dat in minstens 2 periodes;
  - "schaadt" : idem, minstens 0,10R slechter;
  - "positief": in elke periode met ≥ 30 trades gem. ≥ +0,05R na kosten, in minstens 2 periodes.
Periodes: 2010–2019, 2025, 2026 (t/m 9 okt), vooruit (vanaf 10 okt 2026). 2020–2024 komt niet voor.

Gebruik: python -m scripts.trade_rapport <katsu-data map> <uitmap>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.zoek import period_of

PERIODS = ("2010–2019", "2025", "2026", "vooruit")
MIN_N, DIFF, POS = 30, 0.10, 0.05
STD = ["richting", "pair", "weekdag", "uur_ny", "sessie", "maand", "houdduur", "uitstap"]
GEDRAG = ["houdduur", "uitstap"]          # uitkomsten, geen filters: ze beschrijven hoe winnaars en verliezers lopen
VOORAF = ["richting", "pair", "weekdag", "uur_ny", "sessie", "maand"]
LABEL = {"richting": "richting", "pair": "pair", "weekdag": "weekdag (serverdag)", "uur_ny": "uur van de instap (NY)",
         "sessie": "sessie bij de instap", "maand": "kalendermaand", "houdduur": "houdduur", "uitstap": "manier van uitstappen"}
MONTHS = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
DAYS = ["ma", "di", "wo", "do", "vr", "za", "zo"]


def oaat(df):
    """Max 1 trade per pair tegelijk (zoals Test #1 en het dashboard)."""
    df = df.sort_values("fill_time", kind="stable")
    keep, last = [], {}
    ft, et = pd.to_datetime(df.fill_time), pd.to_datetime(df.exit_time)
    for i, m, f, x in zip(df.index, df.markt, ft, et):
        if m in last and f < last[m]:
            continue
        last[m] = x; keep.append(i)
    return df.loc[keep]


def standard(df):
    """Zet de vaste kenmerken op elke trade (uit instap- en uitstaptijd, servertijd = NY + 7 u)."""
    df = df.copy()
    ft, et = pd.to_datetime(df.fill_time), pd.to_datetime(df.exit_time)
    ny = ft - pd.Timedelta(hours=7)
    nyz = pd.DatetimeIndex(ny).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward")
    lo, tk = nyz.tz_convert("Europe/London"), nyz.tz_convert("Asia/Tokyo")
    in_ny, in_lo, in_tk = (nyz.hour >= 8) & (nyz.hour < 17), (lo.hour >= 8) & (lo.hour < 17), (tk.hour >= 9) & (tk.hour < 17)
    df["sessie"] = np.where(in_lo & in_ny, "Londen+NY", np.where(in_lo, "Londen", np.where(in_ny, "NY",
                            np.where(in_tk, "Tokyo", "buiten"))))
    h = ny.dt.hour
    df["uur_ny"] = pd.cut(h, [-1, 1, 5, 9, 13, 17, 23], labels=["00–02", "02–06", "06–10", "10–14", "14–18", "18–24"]).astype(str)
    df["weekdag"] = [DAYS[d] for d in ft.dt.dayofweek]
    df["maand"] = [MONTHS[m - 1] for m in ft.dt.month]
    hrs = (et - ft).dt.total_seconds() / 3600
    df["houdduur"] = pd.cut(hrs, [-1, 1, 4, 12, 24, 72, 1e9], labels=["< 1 u", "1–4 u", "4–12 u", "12–24 u", "1–3 d", "> 3 d"]).astype(str)
    if df.get("geen_exit") is not None:
        df.loc[df.geen_exit.astype(bool), "houdduur"] = "onbekend"
    df["pair"] = df["markt"]
    df["richting"] = df["richting"].str.lower()
    if "uitstap" not in df:
        df["uitstap"] = "n.v.t."
    df["periode"] = period_of(df.fill_time).to_numpy()
    return df


# ---------------------------------------------------------------- laders per strategie
def L(path):
    return pd.read_csv(path)


def loaders(D):
    D = Path(D)

    def ha():
        x = pd.concat([L(D / "ha/ha_v0.1_2010-2019.csv"), L(D / "ha/ha_v0.1_2025-26.csv")])
        return x.assign(r=x.r_na, uitstap=x.reden), []

    def hd():
        x = pd.concat([L(D / "ha/hd_v0.1_2010-2019.csv"), L(D / "ha/hd_v0.1_2025-26.csv")])
        return x.assign(r=x.r_na, uitstap=x.reden), []

    def hc():
        x = pd.concat([L(D / "ha/hc_v0.1_2010-2019.csv"), L(D / "ha/hc_v0.1_2025-26.csv")])
        return x.assign(r=x.r_net, uitstap=x.uitkomst), ["trend60"]

    def rg():
        x = oaat(L(D / "verken2/RG.csv"))
        return x.assign(uitstap=x.reden), ["trend_m15", "trend_h1", "trend_h4", "trend_d1", "volatiliteit", "nfp_dag",
                                          "sweep_dag", "sl_atr", "kosten", "niveau", "wick", "aanrakingen", "rr_plan"]

    def ts():
        x = oaat(L(D / "verken2/TS.csv"))
        return x.assign(uitstap=x.reden), ["trend_m15", "trend_h1", "trend_h4", "trend_d1", "volatiliteit", "nfp_dag",
                                          "sweep_dag", "sl_atr", "kosten", "leeftijd", "diepte", "samenval", "rond_getal"]

    def gn():
        x = L(D / "goudnacht/trades.csv")
        return x.assign(markt="XAUUSD", richting="long"), ["trend_h1", "trend_h4", "trend_d1", "gap", "ny_sessie",
                                                           "spread_med", "vorige_nacht", "positie_gisteren", "rend20",
                                                           "dag_maand", "atr_ratio", "nfp_dag"]

    def af():
        old = L(D / "asianfade/trades.csv"); old = old[(old.variant == "basis") & (old.per == 0)]
        new = L(D / "asianfade/trades_tot_nu.csv"); new = new[new.variant == "basis"]
        x = pd.concat([old, new[pd.to_datetime(new.fill_time) >= "2025-01-01"]])
        return x.assign(uitstap=x.reden), ["trend_m15", "trend_h1", "trend_h4", "trend_d1", "volatiliteit", "nfp_dag",
                                          "kosten", "ar_atr", "ar_rel20", "diepte", "wacht", "ruimte_r", "sl_pips",
                                          "ar_gisteren", "range_gisteren"]

    def wi():
        x = L(D / "williams/trades.csv"); x = x[x["mode"] == "williams"]
        return x.assign(uitstap=x.reden), ["trend_h1", "trend_h4", "trend_d1", "volatiliteit", "nfp_dag", "kosten", "rg_atr",
                                          "gap", "breekt_gisteren", "afstand_o", "rend20", "dagen_sinds", "sl_atr_d1"]

    def se(v):
        def f():
            x = L(D / "sessie/trades.csv"); x = x[x.variant == v]
            return x.assign(richting=x.been), ["nfp_dag", "trend_h4", "trend_d1", "ar_atr", "beweging", "gisteren",
                                               "short_vandaag", "atr_ratio", "maandeinde"]
        return f

    def h1(name, feats):
        def f():
            x = pd.concat([L(D / f"h1goud/{name}_{m}.csv") for m in ("XAUUSD", "EURUSD", "GBPUSD")])
            return x.assign(uitstap=x.reden), feats
        return f

    def atrb():
        x = pd.concat([L(D / f"atr_uitbraak/{m}.csv") for m in ("XAUUSD", "EURUSD", "GBPUSD")])
        return x.assign(uitstap=x.reden), ["uitbraak", "body", "sl_d1", "afstand_ema", "atr_rel", "spread_r", "sinds"]

    def t1():
        x = pd.concat([L(D / "historiek/T1_voor_2025.csv"), L(D / "historiek/T1_2025_26.csv")])
        ft = pd.to_datetime(x.fill_time)
        x = x[(ft < "2020-01-01") | (ft >= "2025-01-01")]
        x = x.assign(exit_time=x.fill_time, geen_exit=True)          # de historiek bewaart geen uitstaptijd
        return x.assign(r=x.r_echt, uitstap=x.uitkomst), []

    def r7(spec):
        feats = {"7.1": ["impuls", "ob_h1", "overlap", "ob_leeftijd", "fvg_atr", "verbreed", "sl_d1", "ob_pos", "test1"],
                 "7.2": ["pos_pct", "range_d1", "range_leeftijd", "fvg_atr", "tp_begrensd", "verbreed", "eq_aanrakingen",
                         "jongste_swing", "test1"],
                 "7.3": ["sweep_diepte", "sweep_tot_breuk", "breuk_body", "swing_hoogte_d1", "overlap_breaker", "verbreed",
                         "sl_d1", "onder_gisteren", "test1"]}[spec]
        return lambda: (L(D / f"ronde7/{spec}_trades.csv"), feats)

    return [
        ("H-A v0.1 · Donchian-trendvolgen D1", "alle pairs", ha),
        ("H-C v0.1 · Test #1 + 60-daags trendfilter", "alle pairs", hc),
        ("H-D v0.1 · RSI(2) mean-reversion D1", "alle pairs", hd),
        ("Verkenning #1 · afwijzing op een rond getal (M15)", "alle pairs, zonder filters", rg),
        ("Verkenning #2 · Turtle Soup (H1)", "alle pairs, zonder filters", ts),
        ("Goud overnacht long", "XAUUSD", gn),
        ("Asian-range-fade", "alle pairs", af),
        ("Williams-volatiliteitsuitbraak", "XAUUSD", wi),
        ("Sessie-effect EURUSD · variant A (03–11 / 11–16 NY)", "EURUSD", se("A")),
        ("Sessie-effect EURUSD · variant B (02–08 / 08–16 NY)", "EURUSD", se("B")),
        ("Parabolic SAR 0,01/0,1 · H1", "alle pairs", h1("psar", ["afstand_sar", "vorige_trend", "vorige_trade", "ema200",
                                                                 "atr_ratio", "rend20", "uur_flip", "afstand_gisteren"])),
        ("CCI-momentum 20/±100 · H1", "alle pairs", h1("cci", ["helling", "vorige_swing", "afstand_sma", "bars_sinds",
                                                             "vorige_trade", "ema200", "atr_ratio", "uur_signaal"])),
        ("ATR-volatiliteitsuitbraak · M15", "alle pairs", atrb),
        *[(f"Ronde 7.{k} · {nm}", "alle pairs", r7(f"7.{k}")) for k, nm in
          ((1, "order block H1 + FVG M15"), (2, "premium/discount H4 + FVG M15"), (3, "unicorn (breaker + FVG) M15"))],
        ("Test #1 (FVG) · referentie, backtest-historiek", "alle pairs", t1),
    ]


# ---------------------------------------------------------------- analyse
def breakdown(df, col):
    """Per waarde en periode: n, gem. R, totaal R, verschil met het gemiddelde van de strategie in die periode."""
    base = df.groupby("periode").r.mean()
    rows = []
    for v, g in df.groupby(col):
        rec = {"kenmerk": col, "waarde": str(v)}
        for p in PERIODS:
            x = g[g.periode == p]
            rec[f"n_{p}"] = len(x)
            rec[f"m_{p}"] = x.r.mean() if len(x) else np.nan
            rec[f"tot_{p}"] = x.r.sum() if len(x) else np.nan
            rec[f"d_{p}"] = (x.r.mean() - base.get(p, np.nan)) if len(x) else np.nan
        ok = [p for p in PERIODS if rec[f"n_{p}"] >= MIN_N]
        d = [rec[f"d_{p}"] for p in ok]; m = [rec[f"m_{p}"] for p in ok]
        rec["periodes_30"] = len(ok)
        rec["label"] = ("helpt" if len(ok) >= 2 and all(x >= DIFF for x in d) else
                        "schaadt" if len(ok) >= 2 and all(x <= -DIFF for x in d) else "wisselend" if len(ok) >= 2 else "te weinig")
        rec["positief"] = len(ok) >= 2 and all(x >= POS for x in m)
        rec["gem_verschil"] = float(np.mean(d)) if d else np.nan
        rows.append(rec)
    return rows


def fmt_cell(n, m):
    return "–" if n == 0 else f"{n} · {m:+.2f}" + ("" if n >= MIN_N else "*")


def section(name, scope, df, feats):
    L_ = [f"## {name}", "", f"Bereik: {scope}. R na kosten. Per cel: trades · gem. R (* = minder dan {MIN_N} trades).", ""]
    present = [p for p in PERIODS if (df.periode == p).any()]
    L_ += ["| periode | trades | totaal R | gem. R | winrate | gem. winst / verlies | gem. zonder 3 beste | langste verliesreeks |",
           "|---|---|---|---|---|---|---|---|"]
    for p in present:
        x = df[df.periode == p].sort_values("fill_time")
        w, l_ = x[x.r > 0].r, x[x.r <= 0].r
        run = mx = 0
        for v in x.r:
            run = run + 1 if v <= 0 else 0; mx = max(mx, run)
        zb3 = np.sort(x.r.to_numpy())[:-3].mean() if len(x) > 3 else np.nan
        L_.append(f"| {p} | {len(x)} | {x.r.sum():+.1f} | {x.r.mean():+.3f} | {(x.r > 0).mean():.0%} | "
                  f"{w.mean() if len(w) else 0:+.2f} / {l_.mean() if len(l_) else 0:+.2f} | {zb3:+.3f} | {mx} |")
    allrows = []
    for col in STD + feats:
        if col not in df or df[col].nunique() < 2:
            continue
        allrows += breakdown(df, col)
    T = pd.DataFrame(allrows)
    F = T[~T.kenmerk.isin(GEDRAG)]
    good = F[F.label == "helpt"].sort_values("gem_verschil", ascending=False)
    bad = F[F.label == "schaadt"].sort_values("gem_verschil")
    pos = F[F.positief].sort_values("gem_verschil", ascending=False)
    gd = T[T.kenmerk == "houdduur"]

    def lst(X, empty):
        if not len(X):
            return [f"- {empty}"]
        out = []
        for _, r in X.head(10).iterrows():
            per = " · ".join(f"{p}: {int(r[f'n_{p}'])} tr {r[f'm_{p}']:+.2f}R" for p in present if r[f"n_{p}"] >= MIN_N)
            out.append(f"- **{LABEL.get(r.kenmerk, r.kenmerk)} = {r.waarde}** ({r.gem_verschil:+.2f}R t.o.v. gemiddeld) — {per}")
        return out
    if len(gd):
        L_ += ["", "**Gedrag: resultaat per houdduur** (uitkomst, geen filter):", "",
               "| houdduur | " + " | ".join(present) + " |", "|---|" + "---|" * len(present)]
        order = ["< 1 u", "1–4 u", "4–12 u", "12–24 u", "1–3 d", "> 3 d", "onbekend"]
        for _, d in gd.assign(_o=gd.waarde.map({v: i for i, v in enumerate(order)})).sort_values("_o").iterrows():
            L_.append(f"| {d.waarde} | " + " | ".join(fmt_cell(int(d[f'n_{p}']), d[f'm_{p}']) for p in present) + " |")
    L_ += ["", "**Helpt — vooraf bekende kenmerken (in elke periode met ≥ 30 trades minstens +0,10R beter dan gemiddeld):**", ""] + lst(good, "niets")
    L_ += ["", "**Schaadt (in elke periode met ≥ 30 trades minstens 0,10R slechter):**", ""] + lst(bad, "niets")
    L_ += ["", "**Op zich positief na kosten (≥ +0,05R in elke periode met ≥ 30 trades):**", ""] + lst(pos, "niets")
    L_ += ["", "<details><summary>Volledige uitsplitsing</summary>", ""]
    for col in [c for c in STD + feats if c in T.kenmerk.unique()]:
        X = T[T.kenmerk == col]
        L_ += [f"**{LABEL.get(col, col)}**", "", "| waarde | " + " | ".join(present) + " | label |",
               "|---|" + "---|" * len(present) + "---|"]
        order = (MONTHS if col == "maand" else DAYS if col == "weekdag" else None)
        if order:
            X = X.assign(_o=X.waarde.map({v: i for i, v in enumerate(order)})).sort_values("_o")
        for _, d in X.iterrows():
            L_.append(f"| {d.waarde} | " + " | ".join(fmt_cell(int(d[f'n_{p}']), d[f'm_{p}']) for p in present) +
                      f" | {d.label}{' · positief' if d.positief else ''} |")
        L_.append("")
    L_ += ["</details>", ""]
    T.insert(0, "strategie", name)
    return L_, T


def main(data_dir, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    sections, tables, overview = [], [], []
    for name, scope, fn in loaders(data_dir):
        raw, feats = fn()
        df = standard(raw.reset_index(drop=True))
        feats = [f for f in feats if f in df]
        sec, T = section(name, scope, df, feats)
        sections += sec; tables.append(T)
        ov = {"strategie": name}
        for p in PERIODS:
            x = df[df.periode == p]
            ov[p] = f"{len(x)} · {x.r.mean():+.3f}" if len(x) else "–"
        overview.append(ov)
        print(name, len(df), flush=True)
    ALL = pd.concat(tables, ignore_index=True)
    ALL.to_csv(out / "KATSU_kenmerken_alle_strategieen.csv", index=False)
    # over alle strategieën heen: vaste kenmerken die bij meerdere strategieën hetzelfde doen
    S = ALL[ALL.kenmerk.isin(VOORAF) & ~ALL.strategie.str.startswith("Test #1")]
    cross = []
    for (k, v), g in S.groupby(["kenmerk", "waarde"]):
        h, s_ = g[g.label == "helpt"].strategie.tolist(), g[g.label == "schaadt"].strategie.tolist()
        if len(h) >= 2 or len(s_) >= 2:
            cross.append((k, v, h, s_))
    head = ["# KATSU — trade-analyse van alle onderzochte strategieën (2 jan 2027)", "",
            "Doel (Mago): bij elke strategie alle trades zo gedetailleerd mogelijk bekijken, om de goede en slechte "
            "eigenschappen eruit te halen en later zelf een strategie te bouwen met alleen de goede.", "",
            "**Leeswijzer**", "",
            "- Alles is in R na kosten, met dezelfde KATSU-uitvoering als Test #1.",
            "- Periodes: 2010–2019, 2025, 2026 (t/m 9 okt), vooruit (vanaf 10 okt 2026). 2020–2024 zit er nooit in.",
            f"- **Helpt / schaadt:** in elke periode met ≥ {MIN_N} trades minstens {DIFF:.2f}R beter of slechter dan het "
            "gemiddelde van die strategie, in minstens 2 periodes. Eén goede periode telt dus niet.",
            "- **Positief:** op zich ≥ +0,05R na kosten, in elke periode met ≥ 30 trades (minstens 2).",
            "- **Alleen beschrijvend.** Wat hier \"helpt\" is nog geen vondst: het komt uit dezelfde data, en combineren "
            "van veel filters maximaliseert het toeval. Een eigen strategie uit deze lessen moet daarna op nieuwe "
            "data getest worden (vooruit-periode en demo).",
            "- Alle cijfers per kenmerk staan ook in `KATSU_kenmerken_alle_strategieen.csv` (voor de bots).", "",
            "## Overzicht (trades · gem. R per trade)", "",
            "| strategie | " + " | ".join(PERIODS) + " |", "|---|" + "---|" * len(PERIODS)]
    head += [f"| {o['strategie']} | " + " | ".join(o[p] for p in PERIODS) + " |" for o in overview]
    head += ["", "Let op: per strategie tellen hier alle onderzochte pairs samen; de uitsplitsing per pair staat bij elke strategie.",
             "", "## Over alle strategieën heen: vooraf bekende kenmerken die bij 2 of meer strategieën hetzelfde doen", "",
             "Kalendermaanden zijn zwak bewijs: elke maand komt maar één keer per jaar voor.", "",
             "| kenmerk | waarde | helpt bij | schaadt bij |", "|---|---|---|---|"]
    head += [f"| {LABEL.get(k, k)} | {v} | {', '.join(h) or '–'} | {', '.join(s) or '–'} |" for k, v, h, s in
             sorted(cross, key=lambda z: (z[0], z[1]))] or ["| – | – | – | – |"]
    head += [""]
    lessen = Path(__file__).resolve().parents[1] / "docs" / "trade_lessen.md"
    les = lessen.read_text(encoding="utf-8").splitlines() if lessen.exists() else ["## Lessen", "", "(nog niet geschreven)"]
    Path(out / "KATSU_trade_analyse_alle_strategieen.md").write_text("\n".join(head + les + ["", "---", ""] + sections), encoding="utf-8")
    print("klaar")


if __name__ == "__main__":
    main(*sys.argv[1:3])
