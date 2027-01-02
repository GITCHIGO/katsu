"""
Combinatie-check over alle strategieën (besluit Gitchi 2 jan 2027). Per strategie:
1. herberekening van de oorspronkelijke trades met de gemeenschappelijke uitvoering (controle);
2. TP/SL-raster zonder filters (2025 / 2026 / vooruit);
3. lus C: per niveau (100+ en 50+ trades in 2025) de beste combinatie van TP/SL-variant + filters, gekozen op 2025,
   gemeten op 2026 en vooruit (met placebo) → oordeel volgens de werkwijze;
4. ter info: de beste combinatie op alle data samen (niet te vertrouwen: gekozen op de data die ze ook meet).
Filters: eigen kenmerken van de strategie + D1-trend mee/tegen/neutraal + volatiliteit + sessie + uur (NY) + weekdag + pair.

Gebruik: python -m scripts.combi_run <map met *_M15_tot_nu.pkl> <katsu-data map> <uitmap>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.asianfade import signals as af_signals
from katsu.combi import PairData, context, placebo, reexit, variants
from katsu.ronde7 import friday_cut
from katsu.zoek import apply, greedy, max_dd, period_of, stats
from scripts.ronde7_run import tertile_label
from scripts.trade_rapport import oaat, standard
from scripts.williams_run import exit_after

PAIRS = ("EURUSD", "GBPUSD", "XAUUSD")
PER = ("2025", "2026", "vooruit")
BOUNDS = {"2025": ("2025-01-01", "2026-01-01"), "2026": ("2026-01-01", "2026-10-10"), "vooruit": ("2026-10-10", "2030-01-01")}
LEVELS = (100, 50)
GEN = ["d1_trend", "volatiliteit", "sessie", "uur_ny", "weekdag"]
LABEL = {"d1_trend": "D1-trend", "volatiliteit": "volatiliteit", "sessie": "sessie", "uur_ny": "uur NY", "weekdag": "weekdag",
         "markt": "pair"}
SEED = 20270104


# ---------------------------------------------------------------- laders (alleen trades vanaf 2025)
def _L(D, p):
    return pd.read_csv(Path(D) / p)


def _since(x):
    return x[pd.to_datetime(x.fill_time, format="mixed") >= "2025-01-01"].reset_index(drop=True)


def _dir(s):
    return np.where(pd.Series(s).astype(str).str.lower().str.startswith("l"), 1, -1)


def strategies(D):
    """(naam, soort, lader). lader → (df, eigen kenmerken, cap-regel, tp voor de herberekening)."""
    def ha(f):
        def g(Ps):
            x = _since(_L(D, f"combi/{f}.csv"))
            x = x.assign(d=_dir(x.richting), fill_px=x.fill, R0=x.risk, r=x.r_na)
            return x, [], ("exit", None), None
        return g

    def hc(Ps):
        x = _since(_L(D, "ha/hc_v0.1_2025-26.csv"))
        return x.assign(d=_dir(x.richting), r=x.r_net, fill_px=np.nan, R0=np.nan, reden=x.uitkomst), ["trend60"], ("geen", None), None

    def v2(f, feats, hold_h):
        def g(Ps):
            x = _since(oaat(_L(D, f"combi/{f}.csv")))
            x = x.assign(d=_dir(x.richting), R0=(x.fill_px - x.sl_px).abs())
            tp0 = ((x.tp_px - x.fill_px).abs() / x.R0).to_numpy()
            return x, feats, ("vast", pd.Timedelta(hours=hold_h)), tp0
        return g

    def gn(Ps):
        x = _since(_L(D, "combi/goudnacht.csv"))
        x = x.assign(markt="XAUUSD", richting="long", d=1, R0=x.atr, reden="TIJD")
        return x, ["trend_h1", "trend_h4", "gap", "ny_sessie", "spread_med", "vorige_nacht", "positie_gisteren", "rend20",
                   "dag_maand", "atr_ratio", "nfp_dag"], ("exit", None), None

    def af(Ps):
        x = _L(D, "asianfade/trades_tot_nu.csv"); x = _since(x[x.variant == "basis"])
        x = x.assign(d=_dir(x.richting), R0=x.risk)
        caps = {}
        for m in x.markt.unique():                           # tijdslimiet = candle van 16:00 Londen (uit de signalen)
            P = Ps[m]; sg = af_signals(P.bars)
            caps[m] = dict(zip(P.idx[sg.e.to_numpy()], P.idx[np.minimum(sg.x.to_numpy(), len(P.idx) - 1)]))
        cap = [caps[m].get(pd.Timestamp(t), pd.NaT) for m, t in zip(x.markt, x.fill_time)]
        return x.assign(cap=cap), ["trend_m15", "trend_h1", "trend_h4", "nfp_dag", "kosten", "ar_atr", "ar_rel20", "diepte",
                                   "wacht", "ruimte_r", "sl_pips", "ar_gisteren", "range_gisteren"], ("kolom", None), None

    def wi(Ps):
        x = _L(D, "williams/trades.csv"); x = _since(x[x["mode"] == "williams"])
        x = x.assign(d=_dir(x.richting), R0=x.risk)
        days = np.unique(Ps["XAUUSD"].idx.normalize().values)
        cap = [exit_after(days, pd.Timestamp(dg), 5) for dg in x.dag]
        tp0 = ((x.tp_px - x.fill_px).abs() / x.R0).to_numpy()
        return x.assign(cap=cap), ["trend_h1", "trend_h4", "nfp_dag", "kosten", "rg_atr", "gap", "breekt_gisteren", "afstand_o",
                                   "rend20", "dagen_sinds", "sl_atr_d1"], ("kolom", None), tp0

    def se(v):
        def g(Ps):
            x = _L(D, "sessie/trades.csv"); x = _since(x[x.variant == v])
            x = x.assign(richting=x.been, d=_dir(x.been), R0=0.5 * x.atr, reden="TIJD")   # 1R = 0,5 × ATR (spec)
            return x, ["nfp_dag", "trend_h4", "ar_atr", "beweging", "gisteren", "short_vandaag", "atr_ratio", "maandeinde"], \
                ("exit", None), None
        return g

    def h1(name, feats):
        def g(Ps):
            x = _since(pd.concat([_L(D, f"h1goud/{name}_{m}.csv") for m in PAIRS], ignore_index=True))
            return x.assign(d=_dir(x.richting), R0=x.r_unit), feats, ("exit", None), None
        return g

    def atrb(Ps):
        x = _since(pd.concat([_L(D, f"atr_uitbraak/{m}.csv") for m in PAIRS], ignore_index=True))
        x = x.assign(d=_dir(x.richting), R0=x.risk)
        tp0 = ((x.tp_px - x.fill_px).abs() / x.R0).to_numpy()
        return x, ["uitbraak", "body", "sl_d1", "afstand_ema", "atr_rel", "spread_r", "sinds"], ("vast", pd.Timedelta(days=30)), tp0

    def r7(spec, feats):
        def g(Ps):
            x = _since(_L(D, f"ronde7/{spec}_trades.csv"))
            x = x.assign(d=_dir(x.richting), R0=x.risk)
            ft = pd.to_datetime(x.fill_time)
            cap = [min(t + pd.Timedelta(days=1), friday_cut(t)) for t in ft]
            tp0 = ((x.tp_px - x.fill_px).abs() / x.R0).to_numpy()
            return x.assign(cap=cap), feats, ("kolom", None), tp0
        return g

    V2F = ["trend_m15", "trend_h1", "trend_h4", "nfp_dag", "sweep_dag", "sl_atr", "kosten"]
    return [
        ("H-A v0.1 · Donchian-trendvolgen D1", "signaal_sl", ha("ha")),
        ("H-C v0.1 · Test #1 + 60-daags trendfilter", "geen", hc),
        ("H-D v0.1 · RSI(2) mean-reversion D1", "signaal_sl", ha("hd")),
        ("Verkenning #1 · afwijzing op een rond getal (M15)", "bracket",
         v2("RG", V2F + ["niveau", "wick", "aanrakingen", "rr_plan"], 4)),
        ("Verkenning #2 · Turtle Soup (H1)", "bracket", v2("TS", V2F + ["leeftijd", "diepte", "samenval", "rond_getal"], 8)),
        ("Goud overnacht long", "tijd", gn),
        ("Asian-range-fade", "bracket", af),
        ("Williams-volatiliteitsuitbraak", "bracket", wi),
        ("Sessie-effect EURUSD · variant A", "tijd", se("A")),
        ("Sessie-effect EURUSD · variant B", "tijd", se("B")),
        ("Parabolic SAR 0,01/0,1 · H1", "tijd", h1("psar", ["afstand_sar", "vorige_trend", "vorige_trade", "ema200", "atr_ratio",
                                                          "rend20", "uur_flip", "afstand_gisteren"])),
        ("CCI-momentum 20/±100 · H1", "tijd", h1("cci", ["helling", "vorige_swing", "afstand_sma", "bars_sinds", "vorige_trade",
                                                       "ema200", "atr_ratio", "uur_signaal"])),
        ("ATR-volatiliteitsuitbraak · M15", "bracket", atrb),
        ("Ronde 7.1 · order block H1 + FVG M15", "bracket",
         r7("7.1", ["impuls", "ob_h1", "overlap", "ob_leeftijd", "fvg_atr", "verbreed", "sl_d1", "ob_pos"])),
        ("Ronde 7.2 · premium/discount H4 + FVG M15", "bracket",
         r7("7.2", ["pos_pct", "range_d1", "range_leeftijd", "fvg_atr", "tp_begrensd", "verbreed", "eq_aanrakingen", "jongste_swing"])),
        ("Ronde 7.3 · unicorn (breaker + FVG) M15", "bracket",
         r7("7.3", ["sweep_diepte", "sweep_tot_breuk", "breuk_body", "swing_hoogte_d1", "overlap_breaker", "verbreed", "sl_d1",
                    "onder_gisteren"])),
    ]


# ---------------------------------------------------------------- hulp
def set_cap(x, rule, off):
    kind, val = rule
    ft, et = pd.to_datetime(x.fill_time, format="mixed"), pd.to_datetime(x.exit_time, format="mixed")
    if kind == "exit":
        return list(et + off)
    if kind == "vast":
        return list(ft + val)
    return list(pd.to_datetime(pd.Series(x["cap"])))


def bin_own(x, feats):
    """Eigen kenmerken die nog een getal zijn (veel waarden) → 3 groepen met de tertielen van 2025."""
    for f in feats:
        if f not in x:
            continue
        if pd.api.types.is_numeric_dtype(x[f]) and x[f].nunique() > 6:
            v = pd.to_numeric(x[f], errors="coerce")
            q = v[x.periode == "2025"].quantile([1 / 3, 2 / 3]).to_numpy()
            x[f] = [tertile_label(a, float(q[0]), float(q[1])) for a in v]
        else:
            x[f] = x[f].astype(str)
    return x


def holds(s26, sv):
    """Lat van de werkwijze (2026 + vooruit). Placebo onbekend (NaN) → dat punt wordt overgeslagen en vermeld."""
    pl = (not np.isfinite(s26["mp"])) or s26["m"] > s26["mp"]
    return (s26["n"] > 0 and s26["tot"] > 0 and s26["m"] >= 0.05 and s26["t"] >= 2 and pl
            and (sv["n"] == 0 or not (sv["m"] < 0)))


def cell(x, star=True):
    s = stats(x)
    return (f"{s['n']} · {s['m']:+.3f} · {s['tot']:+.1f}" + (" *" if star and s["n"] < 30 else "")) if s["n"] else "–"


def fil_txt(sel):
    return "; ".join(f"{LABEL.get(k, k)}: {', '.join(v)}" for k, v in sel.items()) or "geen"


# ---------------------------------------------------------------- per strategie
def run_strategy(name, kind, loader, Ps, rng):
    x, own, rule, tp0 = loader(Ps)
    x["periode"] = period_of(x.fill_time).to_numpy()
    x["fill"] = ((pd.to_datetime(x.fill_time, format="mixed") - pd.Timestamp("2010-01-01")).dt.total_seconds() // 60).astype(int)
    x = x[x.markt.isin(Ps)].reset_index(drop=True)
    sd = standard(x.assign(exit_time=x.exit_time if "exit_time" in x else x.fill_time).reset_index(drop=True))
    for c in ("sessie", "uur_ny", "weekdag"):
        x[c] = sd[c].to_numpy()
    d1, vol = np.full(len(x), "onbekend", dtype=object), np.full(len(x), "onbekend", dtype=object)
    for m, g in x.groupby("markt"):
        fi = Ps[m].pos(g.fill_time)
        ok = fi >= 0
        a, b = context(Ps[m], np.where(ok, fi, 0), g.d.to_numpy())
        d1[g.index] = np.where(ok, a, "onbekend"); vol[g.index] = np.where(ok, b, "onbekend")
    x["d1_trend"], x["volatiliteit"] = d1, vol
    own = [f for f in own if f in x]
    x = bin_own(x, own)
    feats = own + GEN
    info = {"naam": name, "soort": kind, "n": len(x)}
    # 1. herberekening van het origineel (controle van de gemeenschappelijke uitvoering)
    rep_k, rep_tp = {"bracket": (1.0, "tp0"), "signaal_sl": (1.0, None), "tijd": (1000.0, None)}.get(kind, (None, None))
    best_off, match, rep_rr = pd.Timedelta(0), None, None
    if rep_k is not None:
        offs = [pd.Timedelta(0), pd.Timedelta("15min")] if rule[0] == "exit" else [pd.Timedelta(0)]
        for off in offs:
            x["cap"] = set_cap(x, rule, off)
            rr = np.full(len(x), np.nan)
            for m, g in x.groupby("markt"):
                tps = tp0[g.index] if (rep_tp == "tp0" and tp0 is not None) else None
                r_, _, _ = reexit(Ps[m], g, rep_k, None, scale_back=(kind == "tijd"), tp_rows=tps)
                rr[g.index] = r_
            dif = np.abs(rr - x.r.to_numpy())
            mt = float(np.nanmean(dif <= 0.05)) if np.isfinite(rr).any() else 0.0
            if match is None or mt > match[0]:
                match, best_off = (mt, float(np.nanmean(rr - x.r.to_numpy())), int(np.isfinite(rr).sum())), off
                rep_rr = rr
        x["cap"] = set_cap(x, rule, best_off)
    info["herberekening"] = match
    # 2. raster
    V = {}
    for lab, k, tp in variants(kind):
        if k is None:                                  # origineel: herberekend met dezelfde kosten als het raster
            V[lab] = x.assign(rv=rep_rr if rep_k is not None else x.r.to_numpy(float)); continue
        rr = np.full(len(x), np.nan)
        for m, g in x.groupby("markt"):
            r_, _, _ = reexit(Ps[m], g, k, tp)
            rr[g.index] = r_
        V[lab] = x.assign(rv=rr)
    VV = {lab: v[np.isfinite(v.rv)].assign(r=lambda z: z.rv) for lab, v in V.items()}
    params = {lab: (k, tp) for lab, k, tp in variants(kind)}
    # 3. lus C per niveau: beste variant + filters op 2025
    res, tried_all = {}, 0
    for L in LEVELS:
        best = None
        for lab, v in VV.items():
            S = v[v.periode == "2025"]
            if len(S) < L:
                continue
            sel, tried = greedy(S, ["markt"] + feats if v.markt.nunique() > 1 else feats, L)
            tried_all += tried
            a = stats(apply(S, sel))
            if best is None or a["m"] > best[2]["m"]:
                best = (lab, sel, a)
        if best is None:
            res[L] = None; continue
        lab, sel, a = best
        y = apply(VV[lab], sel)
        k, tp = params[lab]
        y26 = y[y.periode == "2026"].copy()
        if kind != "geen":
            rp = np.full(len(y26), np.nan)
            for m, g in y26.groupby("markt"):
                rp[[y26.index.get_loc(i) for i in g.index]] = placebo(Ps[m], g, k, tp, rng, BOUNDS)
            y26["rp"] = rp
        s26, sv = stats(y26), stats(y[y.periode == "vooruit"])
        res[L] = dict(variant=lab, sel=sel, s25=a, s26=s26, sv=sv, y=y, ok=holds(s26, sv))
    info["N"] = tried_all
    # 4. info: beste op alle data samen
    allbest = {}
    for L in LEVELS:
        best = None
        for lab, v in VV.items():
            if len(v) < 2 * L:
                continue
            sel, _ = greedy(v, ["markt"] + feats if v.markt.nunique() > 1 else feats, 2 * L)
            a = stats(apply(v, sel))
            if best is None or a["m"] > best[2]["m"]:
                best = (lab, sel, a)
        allbest[L] = best
    verdict = "REGIME-KANDIDAAT" if (res.get(100) or {}).get("ok") else \
        "REGIME-KANDIDAAT (zwakker)" if (res.get(50) or {}).get("ok") else "stoppen"
    return dict(info=info, V=VV, res=res, allbest=allbest, verdict=verdict, feats=feats, x=x)


def section(R):
    info, VV, res = R["info"], R["V"], R["res"]
    L = [f"## {info['naam']}", ""]
    hb = info["herberekening"]
    if hb:
        L += [f"Controle: de oorspronkelijke trades opnieuw uitgevoerd met de gemeenschappelijke code → {hb[0]:.0%} binnen "
              f"0,05R van het origineel (gem. verschil {hb[1]:+.3f}R, {hb[2]} trades). Verschillen komen vooral van de swapregel "
              "(nu overal driedubbele woensdag) en de uitstapcandle bij tijds- of signaaluitstappen. De rij \"origineel\" "
              "hieronder is die herberekening, zodat alle varianten met dezelfde kosten vergeleken worden.", ""]
    else:
        L += ["Geen prijzen in de historiek: alleen filters, geen TP/SL-raster.", ""]
    L += ["**TP/SL-raster zonder filters** (trades · gem. R · totaal R):", "", "| variant | 2025 | 2026 | vooruit |", "|---|---|---|---|"]
    for lab, v in VV.items():
        L.append(f"| {lab} | " + " | ".join(cell(v[v.periode == p]) for p in PER) + " |")
    L += ["", "**Lus C — beste combinatie gekozen op 2025, gemeten op 2026 en vooruit:**", "",
          "| niveau | variant | filters | 2025 | 2026 · t · placebo · zonder 3 beste | 2026 long / short | vooruit | oordeel |",
          "|---|---|---|---|---|---|---|---|"]
    for lv in LEVELS:
        r = res.get(lv)
        if r is None:
            L.append(f"| {lv}+ | – | te weinig trades in 2025 | – | – | – | – | niet mogelijk |"); continue
        y = r["y"]; a, b, v = r["s25"], r["s26"], r["sv"]
        y26 = y[y.periode == "2026"]
        ls = " / ".join(cell(y26[y26.richting.astype(str).str.lower() == sd]) for sd in ("long", "short"))
        L.append(f"| {lv}+ | {r['variant']} | {fil_txt(r['sel'])} | {a['n']} · {a['m']:+.3f} | {b['n']} · {b['m']:+.3f} · "
                 f"t {b['t']:+.2f} · {b['mp']:+.3f} · {b['zb3']:+.3f} | {ls} | {cell(y[y.periode == 'vooruit'])} | "
                 f"{'houdt stand' if r['ok'] else 'houdt geen stand'} |")
    L += ["", "*Ter info — beste combinatie op alle data samen (2025 + 2026 + vooruit). Gekozen op dezelfde data die ze meet: "
          "zegt niets over de toekomst.*", "", "| min. trades (totaal) | variant | filters | 2025 | 2026 | vooruit |", "|---|---|---|---|---|---|"]
    for lv in LEVELS:
        b = R["allbest"].get(lv)
        if b is None:
            continue
        lab, sel, _ = b
        y = apply(VV[lab], sel)
        L.append(f"| {2 * lv}+ | {lab} | {fil_txt(sel)} | " + " | ".join(cell(y[y.periode == p]) for p in PER) + " |")
    L += ["", f"Oordeel: **{R['verdict']}** · geteste combinaties (N): {info['N']}", ""]
    return L


def main(m15_dir, data_dir, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    Ps = {m: PairData(pd.read_pickle(Path(m15_dir) / f"{m}_M15_tot_nu.pkl").loc["2024-06-01":], m) for m in PAIRS}
    rng = np.random.default_rng(SEED)
    allR, rows = [], []
    only = sys.argv[4] if len(sys.argv) > 4 else None
    for name, kind, loader in strategies(data_dir):
        if only and only.lower() not in name.lower():
            continue
        R = run_strategy(name, kind, loader, Ps, rng)
        allR.append(R)
        for lv in LEVELS:
            r = R["res"].get(lv)
            if r is None:
                continue
            rows.append({"strategie": name, "niveau": lv, "variant": r["variant"], "filters": fil_txt(r["sel"]),
                         **{f"{p}_{k}": r[s][k] for p, s in (("2025", "s25"), ("2026", "s26"), ("vooruit", "sv"))
                            for k in ("n", "m", "tot", "t")}, "placebo_2026": r["s26"]["mp"], "houdt_stand": r["ok"]})
        print(name, R["verdict"], R["info"]["herberekening"], flush=True)
    pd.DataFrame(rows).to_csv(out / "KATSU_combinatie_alle_strategieen.csv", index=False)
    Ntot = sum(R["info"]["N"] for R in allR)
    H = ["# KATSU — combinatie-check van alle strategieën (2 jan 2027)", "",
         "Vraag van Mago: niet alleen de strategie \"rauw\" testen, maar ook de beste combinatie zoeken van TP/SL, D1-trend "
         "(mee/tegen/neutraal), volatiliteit, sessie, uur, weekdag, pair en de eigen kenmerken van elke strategie.", "",
         "**Hoe**", "",
         "- Dezelfde instappen als in de oorspronkelijke test; alleen de uitstap verandert. TP/SL-raster: SL 1× of 1,5× de "
         "R-eenheid van de strategie, TP 1 / 1,5 / 2 / 3R of geen TP, uiterlijk tot de tijdslimiet van de strategie. "
         "Strategieën met een eigen SL én signaal-uitstap (H-A, H-D): SL blijft, alleen een TP erbij. H-C: geen prijzen → "
         "alleen filters.",
         "- D1-trend: close van gisteren t.o.v. SMA(50) D1, binnen 0,5 × ATR D1 = neutraal. Volatiliteit: ATR(14) D1 t.o.v. "
         "zijn gemiddelde over 100 dagen (< 0,85 laag, > 1,15 hoog).",
         "- **Officieel (lus C):** per niveau (≥ 100 en ≥ 50 trades in 2025) kiest de computer op 2025 de beste variant + "
         "filters. Exact die combinatie wordt gemeten op 2026 (t/m 9 okt) en de vooruit-periode (10 okt – 31 dec 2026). "
         "Lat: 2026 totaal > 0, gem. ≥ +0,05R, t ≥ 2, beter dan de placebo, vooruit niet negatief.",
         "- **Ter info:** de beste combinatie op alle data samen. Die ziet er altijd goed uit, omdat ze gekozen is op de "
         "data die ze meet. Niet gebruiken om te beslissen.",
         f"- Meervoudig testen: in totaal zijn **{Ntot:,}** combinaties geprobeerd. Hoe meer je probeert, hoe meer er bij "
         "toeval goed uitziet op 2025 — daarom telt alleen wat in 2026 én vooruit standhoudt.",
         "- Vereenvoudiging: de lijst instappen blijft dezelfde; met een langere TP kan een trade in het echt een volgende "
         "instap blokkeren. Dat is hier niet nagebootst.", "",
         "## Overzicht — officieel (gekozen op 2025)", "",
         "| strategie | zonder filters 2026 | 100+: variant · 2026 · vooruit | 50+: variant · 2026 · vooruit | oordeel |",
         "|---|---|---|---|---|"]
    for R in allR:
        o = R["V"]["origineel"]
        cells = []
        for lv in LEVELS:
            r = R["res"].get(lv)
            cells.append("–" if r is None else f"{r['variant']} · {r['s26']['n']} tr {r['s26']['m']:+.3f} (t {r['s26']['t']:+.1f}) · "
                         f"{r['sv']['n']} tr {r['sv']['m']:+.3f}" + (" ✓" if r["ok"] else ""))
        H.append(f"| {R['info']['naam']} | {cell(o[o.periode == '2026'])} | {cells[0]} | {cells[1]} | **{R['verdict']}** |")
    H += ["", "✓ = houdt stand op dat niveau.", "", "## Alleen TP/SL, zonder filters: beste variant op 2025 → 2026 → vooruit", "",
          "| strategie | origineel 2025 · 2026 · vooruit | beste op 2025 | die variant 2025 · 2026 · vooruit |", "|---|---|---|---|"]
    for R in allR:
        m = lambda v, p: stats(v[v.periode == p])["m"]
        best = max(R["V"], key=lambda lab: m(R["V"][lab], "2025") if (R["V"][lab].periode == "2025").any() else -9)
        o, b = R["V"]["origineel"], R["V"][best]
        H.append(f"| {R['info']['naam']} | " + " · ".join(f"{m(o, p):+.3f}" for p in PER) + f" | {best} | " +
                 " · ".join(f"{m(b, p):+.3f}" for p in PER) + " |")
    H += ["", "## Overzicht — ter info: beste op alle data samen (niet te vertrouwen)", "",
          "| strategie | ≥ 200 trades: variant · 2025 · 2026 · vooruit | ≥ 100 trades: variant · 2025 · 2026 · vooruit |", "|---|---|---|"]
    for R in allR:
        cells = []
        for lv in LEVELS:
            b = R["allbest"].get(lv)
            if b is None:
                cells.append("–"); continue
            y = apply(R["V"][b[0]], b[1])
            cells.append(f"{b[0]} · " + " · ".join(f"{stats(y[y.periode == p])['m']:+.2f}" for p in PER))
        H.append(f"| {R['info']['naam']} | {cells[0]} | {cells[1]} |")
    H += [""]
    body = []
    for R in allR:
        body += ["---", ""] + section(R)
    (out / "KATSU_combinatie_alle_strategieen.md").write_text("\n".join(H + body), encoding="utf-8")
    return allR


if __name__ == "__main__":
    main(*sys.argv[1:4])
