"""
Gedeelde toets voor strategieonderzoek (docs/onderzoek_werkwijze.md): zoektochten C/A/B op ~300/100/50 trades,
de lat per richting en het oordeel per strategie. Alleen onderzoek.

Verwacht een DataFrame met per trade: fill_time (str of Timestamp), fill (minuten sinds 2010-01-01), r (na kosten),
rp (placebo, mag ontbreken), en kenmerkkolommen.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

D2026, VOORUIT = pd.Timestamp("2026-01-01"), pd.Timestamp("2026-10-10")
LEVELS = (300, 100, 50)


def period_of(fill_time) -> pd.Series:
    """'2010–2019', '2025', '2026' of 'vooruit' (vanaf 10 okt 2026). 2020–2024 mag niet voorkomen."""
    t = pd.to_datetime(pd.Series(fill_time), format="mixed")
    assert not ((t >= "2020-01-01") & (t < "2025-01-01")).any(), "trade in 2020–2024!"
    out = np.where(t < "2020-01-01", "2010–2019", np.where(t < D2026, "2025", np.where(t < VOORUIT, "2026", "vooruit")))
    return pd.Series(out, index=t.index)


def tstat(r, fill_min) -> float:
    r = np.asarray(r, float)
    if len(r) < 2:
        return float("nan")
    wk = (14610 + np.asarray(fill_min) // 1440 + 3) // 7
    m = r.mean()
    ds = pd.Series(r - m).groupby(wk).sum().to_numpy()
    se = np.sqrt((ds ** 2).sum()) / len(r)
    return float(m / se) if se > 0 else float("nan")


def stats(df: pd.DataFrame) -> dict:
    if not len(df):
        return dict(n=0, m=float("nan"), t=float("nan"), mp=float("nan"), tot=0.0, zb=float("nan"), zb3=float("nan"))
    mp = pd.to_numeric(df["rp"], errors="coerce").mean() if "rp" in df else float("nan")
    r = df.r.to_numpy(float)
    zb = float((r.sum() - r.max()) / (len(r) - 1)) if len(r) > 1 else float("nan")   # gem. zonder de beste trade
    zb3 = float(np.sort(r)[:-3].mean()) if len(r) > 3 else float("nan")             # gem. zonder de 3 beste
    return dict(n=len(df), m=float(r.mean()), t=tstat(r, df.fill), mp=float(mp), tot=float(r.sum()), zb=zb, zb3=zb3)


def greedy(df: pd.DataFrame, feats, minn: int):
    """Laat telkens de kenmerkwaarde weg die het gem. R het meest verhoogt, zolang er ≥ minn trades overblijven."""
    on = {f: set(df[f].astype(str).unique()) for f in feats}
    cols = {f: df[f].astype(str).to_numpy() for f in feats}
    r = df.r.to_numpy(float)

    def mask(o):
        m = np.ones(len(df), bool)
        for f in feats:
            m &= np.isin(cols[f], list(o[f]))
        return m
    cur, tried = r.mean() if len(r) else -np.inf, 1
    while True:
        best = None
        for f in feats:
            if len(on[f]) <= 1:
                continue
            for v in sorted(on[f]):
                o2 = {g: (s - {v} if g == f else s) for g, s in on.items()}
                mk = mask(o2); tried += 1
                if mk.sum() >= minn:
                    val = r[mk].mean()
                    if best is None or val > best[0]:
                        best = (val, f, v)
        if best is None or best[0] <= cur + 1e-12:
            break
        cur = best[0]; on[best[1]].discard(best[2])
    full = {f: set(df[f].astype(str).unique()) for f in feats}
    return {f: sorted(on[f]) for f in feats if on[f] != full[f]}, tried


def apply(df: pd.DataFrame, sel: dict) -> pd.DataFrame:
    m = np.ones(len(df), bool)
    for f, vals in sel.items():
        m &= df[f].astype(str).isin(vals).to_numpy()
    return df[m]


def holds_c(s26: dict, sv: dict) -> bool:
    return (s26["n"] >= 50 and s26["m"] >= 0.05 and s26["t"] >= 2 and s26["m"] > s26["mp"]
            and (sv["n"] == 0 or not (sv["m"] < 0)))


def holds_ab(sc: dict, minn: int) -> bool:
    return minn >= 100 and sc["n"] >= 100 and sc["m"] >= 0.05 and sc["t"] >= 2 and sc["m"] > sc["mp"]


def verdict(c_ok: bool, ab_ok: bool) -> str:
    if c_ok and ab_ok:
        return "STERKE KANDIDAAT"
    if c_ok:
        return "REGIME-KANDIDAAT"
    if ab_ok:
        return "interessant, maar niet wat Gitchi zoekt (alleen A/B)"
    return "stoppen"


def run_abc(df: pd.DataFrame, feats) -> tuple[list[str], str, list[dict]]:
    """
    Voert de 9 zoektochten uit. Geeft (markdown-regels, oordeel, details). df bevat alle periodes; de kolom 'periode'
    wordt hier gezet. Een vooruit-trade telt nooit mee in een zoekperiode.
    """
    df = df.copy()
    df["periode"] = period_of(df.fill_time).to_numpy()
    P = lambda *ps: df[df.periode.isin(ps)]
    runs = [("C", P("2025"), P("2026"), "2025 → 2026"),
            ("A", P("2025", "2026"), P("2010–2019"), "2025–26 → 2010–2019"),
            ("B", P("2010–2019"), P("2025", "2026"), "2010–2019 → 2025–26")]
    L = ["| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo · "
         "zonder beste | vooruit (vanaf 10 okt) n · gem. R · zonder beste | N | oordeel |", "|---|---|---|---|---|---|---|---|"]
    c_ok = ab_ok = False
    det = []
    for lab, S, C, name in runs:
        for minn in LEVELS:
            if len(S) < minn:
                L.append(f"| {lab} ({name}) | {minn} | – | maar {len(S)} trades | – | – | – | niet mogelijk |")
                continue
            sel, tried = greedy(S, feats, minn)
            a, b = stats(apply(S, sel)), stats(apply(C, sel))
            v = stats(apply(P("vooruit"), sel)) if lab == "C" else None
            if lab == "C":
                ok = holds_c(b, v); c_ok |= ok
            else:
                ok = holds_ab(b, minn); ab_ok |= ok
            fil = "; ".join(f"{k}: {', '.join(vs)}" for k, vs in sel.items()) or "geen"
            vtxt = (f"{v['n']} · {v['m']:+.3f} · {v['zb']:+.3f}" + (" (aanwijzing, < 30)" if v["n"] < 30 else "")) if v else "–"
            L.append(f"| {lab} ({name}) | {minn} | {fil} | {a['n']} · {a['m']:+.3f} · {a['t']:+.2f} | {b['n']} · "
                     f"{b['m']:+.3f} · {b['t']:+.2f} · {b['mp']:+.3f} · {b['zb']:+.3f} | {vtxt} | {tried} | "
                     f"{'houdt stand' if ok else ('verkenning' if (lab != 'C' and minn < 100) else 'houdt geen stand')} |")
            det.append(dict(richting=lab, minn=minn, sel=sel, zoek=a, controle=b, vooruit=v, N=tried, ok=ok))
    return L, verdict(c_ok, ab_ok), det


# ---------------- Lus C (besluit Gitchi 29 dec 2026, v2: vervangt A/B/C) ----------------
C_LEVELS = (100, 50)          # trades per jaar in het zoekjaar 2025


def max_dd(df: pd.DataFrame) -> float:
    if not len(df):
        return 0.0
    r = df.sort_values("fill").r.to_numpy(float)
    c = np.cumsum(r)
    return float((np.maximum.accumulate(np.r_[0.0, c])[1:] - c).max())


def holds_c2(s26: dict, sv: dict) -> bool:
    """2026: totaal R > 0, gem. ≥ +0,05R, t ≥ 2, beter dan de placebo; vooruit niet negatief (0 trades: geen veto)."""
    return (s26["n"] > 0 and s26["tot"] > 0 and s26["m"] >= 0.05 and s26["t"] >= 2 and s26["m"] > s26["mp"]
            and (sv["n"] == 0 or not (sv["m"] < 0)))


def verdict_c2(ok100: bool, ok50: bool) -> str:
    if ok100:
        return "REGIME-KANDIDAAT"
    if ok50:
        return "REGIME-KANDIDAAT (zwakker)"
    return "stoppen"


def run_c(df: pd.DataFrame, feats) -> tuple[list[str], str, list[dict]]:
    """Zoeken op 2025 (≥ 100 of ≥ 50 trades), dezelfde combinatie meten op 2026 en op de vooruit-periode.
    Pair ('markt') is altijd een gewoon filter in de zoektocht als er meer dan één pair is (besluit Gitchi 29 dec 2026):
    de keuze valt alleen op 2025 en moet in 2026 standhouden."""
    df = df.copy()
    feats = list(feats)
    if "markt" in df and df["markt"].nunique() > 1 and "markt" not in feats:
        feats = ["markt"] + feats
    df["periode"] = period_of(df.fill_time).to_numpy()
    S, T, V = (df[df.periode == p] for p in ("2025", "2026", "vooruit"))
    L = ["| niveau | filters | 2025: trades · totaal R · gem. R · winrate | 2026: trades · totaal R · gem. R · winrate · t · "
         "placebo · max DD | vooruit: trades · totaal R · gem. R | N | oordeel |", "|---|---|---|---|---|---|---|"]
    ok = {}
    det = []
    for minn in C_LEVELS:
        if len(S) < minn:
            L.append(f"| {minn}+ | – | maar {len(S)} trades in 2025 | – | – | – | niet mogelijk |")
            ok[minn] = False
            continue
        sel, tried = greedy(S, feats, minn)
        a, b, v = (apply(x, sel) for x in (S, T, V))
        sa, sb, sv = stats(a), stats(b), stats(v)
        wr = lambda x: f"{(x.r > 0).mean():.0%}" if len(x) else "–"
        ok[minn] = holds_c2(sb, sv)
        fil = "; ".join(f"{k}: {', '.join(vs)}" for k, vs in sel.items()) or "geen"
        vtxt = f"{sv['n']} · {sv['tot']:+.1f} · {sv['m']:+.3f}" + (" (aanwijzing, < 30)" if sv["n"] < 30 else "")
        L.append(f"| {minn}+ | {fil} | {sa['n']} · {sa['tot']:+.1f} · {sa['m']:+.3f} · {wr(a)} | {sb['n']} · {sb['tot']:+.1f} · "
                 f"{sb['m']:+.3f} · {wr(b)} · {sb['t']:+.2f} · {sb['mp']:+.3f} · {max_dd(b):.1f} | {vtxt} | {tried} | "
                 f"{'houdt stand' if ok[minn] else 'houdt geen stand'} |")
        det.append(dict(minn=minn, sel=sel, zoek=sa, test=sb, vooruit=sv, N=tried, ok=ok[minn], dd=max_dd(b)))
    return L, verdict_c2(ok.get(100, False), ok.get(50, False)), det


def per_pair(df: pd.DataFrame, periods=("2025", "2026", "vooruit")) -> list[str]:
    """Tabel per pair: trades · gem. R · totaal R per periode. Onder 30 trades: alleen een aanwijzing (*)."""
    df = df.copy()
    df["periode"] = period_of(df.fill_time).to_numpy()
    L = ["| pair | " + " | ".join(f"{p}: trades · gem. R · totaal R" for p in periods) + " |",
         "|---|" + "---|" * len(periods)]
    for m in sorted(df["markt"].unique()):
        cells = []
        for p in periods:
            x = df[(df.markt == m) & (df.periode == p)]
            cells.append(f"{len(x)} · {x.r.mean():+.3f} · {x.r.sum():+.1f}" + (" *" if len(x) < 30 else "") if len(x) else "–")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    L.append("")
    L.append("\\* onder 30 trades: alleen een aanwijzing.")
    return L
