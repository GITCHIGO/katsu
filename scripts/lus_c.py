"""
Rapport volgens lus C (docs/onderzoek_werkwijze.md, v2 van 29 dec 2026) uit een opgeslagen trades-CSV.

Gebruik: python -m scripts.lus_c <trades.csv> <strategie: williams | sessie_A | sessie_B | asianfade> <rapport.md>
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from katsu.zoek import apply, max_dd, per_pair, period_of, run_c, stats

STRATS = {
    "williams": ("Williams-volatiliteitsuitbraak XAUUSD v0.1", "docs/spec_williams_v0.1.md",
                 lambda d: d[d["mode"] == "williams"], "scripts.williams_run"),
    "sessie_A": ("Intraday-sessie-effect EURUSD v0.1 — variant A (short 03–11, long 11–16 NY)",
                 "docs/spec_sessie_effect_v0.1.md", lambda d: d[d.variant == "A"], "scripts.sessie_run"),
    "sessie_B": ("Intraday-sessie-effect EURUSD v0.1 — variant B (short 02–08, long 08–16 NY)",
                 "docs/spec_sessie_effect_v0.1.md", lambda d: d[d.variant == "B"], "scripts.sessie_run"),
    "asianfade": ("Asian-range-fade v0.1 — EURUSD", "docs/spec_asian_fade_v0.1.md",
                  lambda d: d[d.markt == "EURUSD"], "scripts.asianfade_run"),
}


def main(csv, key, out_md):
    title, spec, sel, mod = STRATS[key]
    feats = __import__(mod, fromlist=["SEARCH"]).SEARCH
    df = sel(pd.read_csv(csv))
    df["periode"] = period_of(df.fill_time).to_numpy()
    last = pd.to_datetime(df.fill_time).max()
    L = [f"# {title} · lus C", "",
         f"Volgens `{spec}` en `docs/onderzoek_werkwijze.md` (v2, 29 dec 2026): zoeken op 2025, meten op 2026 "
         f"(t/m 9 okt), vooruit-periode 10 okt – {last:%d-%m-%Y} apart. Alle R na kosten.", "",
         "## Zonder filters", "",
         "| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |",
         "|---|---|---|---|---|---|---|---|---|"]
    for p in ("2025", "2026", "vooruit"):
        x = df[df.periode == p]
        s = stats(x)
        L.append(f"| {p} | {s['n']} | {s['tot']:+.1f} | {s['m']:+.3f} | {(x.r > 0).mean():.0%} | {s['t']:+.2f} | "
                 f"{s['mp']:+.3f} | {max_dd(x):.1f} | {s['zb3']:+.3f} |")
    if "markt" in df:
        L += ["", "### Per pair, zonder filters", ""] + per_pair(df)
    tab, oordeel, det = run_c(df, feats)
    L += ["", "## De twee niveaus (zoeken op 2025 → meten op 2026)", ""] + tab
    if "markt" in df:
        L += ["", "Pair is een gewoon filter in de zoektocht: de keuze valt alleen op 2025 en moet in 2026 standhouden."]
        for d in det:
            L += ["", f"### Per pair, combinatie {d['minn']}+", ""] + per_pair(apply(df, d["sel"]))
    L += ["", "Lat (2026): totaal R > 0, gem. ≥ +0,05R per trade, t ≥ 2 (per week geclusterd), beter dan de placebo, en de "
          "vooruit-periode niet negatief (onder 30 trades alleen een aanwijzing).", "", f"## Oordeel: **{oordeel.upper()}**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    return oordeel, det


if __name__ == "__main__":
    main(*sys.argv[1:4])
