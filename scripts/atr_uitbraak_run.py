"""
ATR-volatiliteitsuitbraak M15 v0.1 (docs/spec_atr_uitbraak_v0.1.md), lus C. XAUUSD = hoofdtest; EURUSD en GBPUSD
met dezelfde regels alleen voor de tabel per pair. Uitvoering: KATSU-motor (katsu.execution.simulate).

Gebruik: python -m scripts.atr_uitbraak_run <map met *_M15_tot_nu.pkl> <katsu-data map> <rapport.md>
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.atrbreak import K, h1_trend, signals
from katsu.execution import M1, OrderPlan, simulate
from katsu.h1strat import swap_nights
from katsu.structure import atr
from katsu.zoek import apply, max_dd, period_of, run_c, stats
from scripts.dashboard_build import INS, placebo_plan
from scripts.verken2_build import T0

PAIRS = ("XAUUSD", "EURUSD", "GBPUSD")
B0, S0 = "2024-09-01", pd.Timestamp("2025-01-01")
SEED = 20270102
FEATS = ["richting", "uitbraak", "body", "sl_d1", "afstand_ema", "atr_rel", "sessie", "spread_r", "sinds"]


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def bins(x, edges, labels):
    return "onbekend" if x is None or not np.isfinite(x) else labels[int(np.searchsorted(edges, x, side="right"))]


def sessie(ts):
    """Tokyo 09–17 JST, Londen 08–17, NY 08–17 (lokale tijd, met zomertijd). Servertijd = NY + 7 u."""
    ny = (pd.Timestamp(ts) - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward")
    lo, tk = ny.tz_convert("Europe/London"), ny.tz_convert("Asia/Tokyo")
    in_ny, in_lo, in_tk = 8 <= ny.hour < 17, 8 <= lo.hour < 17, 9 <= tk.hour < 17
    return "Londen+NY" if (in_lo and in_ny) else "Londen" if in_lo else "NY" if in_ny else "Tokyo" if in_tk else "buiten"


class Ctx:
    def __init__(self, bars, m):
        self.m, self.bars = m, bars
        self.ins = replace(INS[m], min_sl_atr=0.0, rr=1.5, max_hold_days=3650)
        self.M = M1(bars, self.ins)
        self.a15 = atr(bars, 14).to_numpy()
        self.a15_100 = pd.Series(self.a15).rolling(100).mean().to_numpy()
        self.side = h1_trend(bars)
        hb = bars[["high", "low", "close"]].resample("1h", label="left", closed="left").agg(
            {"high": "max", "low": "min", "close": "last"}).dropna()
        pc = hb.close.shift()
        self.h1_atr = pd.concat([hb.high - hb.low, (hb.high - pc).abs(), (hb.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
        self.h1_ema = hb.close.ewm(span=50, adjust=False).mean()
        self.h1_close = hb.close
        self.h1_end = (hb.index + pd.Timedelta("1h")).values
        g = bars.groupby(bars.index.normalize())
        d1 = pd.DataFrame({"high": g.high.max(), "low": g.low.min(), "close": g.close.last()})
        pcd = d1.close.shift()
        self.atr_d1 = pd.concat([d1.high - d1.low, (d1.high - pcd).abs(), (d1.low - pcd).abs()], axis=1).max(axis=1).rolling(14).mean()
        self.sig = signals(bars, self.a15)

    def d1_atr(self, i):
        prev = self.atr_d1[self.atr_d1.index < self.bars.index[i].normalize()]
        return float(prev.iloc[-1]) if len(prev) and np.isfinite(prev.iloc[-1]) else np.nan

    def h1_at(self, i):
        j = int(np.searchsorted(self.h1_end, (self.bars.index[i] + pd.Timedelta("15min")).to_datetime64(), side="right")) - 1
        return j


def swap_fix(C, tr, ins):
    """Vervangt de swap van de motor (elke middernacht, vr→ma = 3) door de brokerregel: woensdag ×3, weekend 0."""
    long = tr.direction == "LONG"
    rate = ins.swap if (long or ins.swap_short is None) else ins.swap_short
    d0 = int(np.datetime64(tr.entry_time.normalize(), "D").astype(np.int64))
    d1 = int(np.datetime64(tr.exit_time.normalize(), "D").astype(np.int64))
    new = max(rate, 0.0) * swap_nights(d0, d1) / tr.risk
    return tr.r_net + (tr.swap_r or 0.0) - new, new


def run(C, variant="basis", spread_mult=1.0, min_sl=True, rng=None, info=None):
    ins = C.ins if spread_mult == 1 else replace(C.ins, point=C.ins.point * spread_mult, min_spread=C.ins.min_spread * spread_mult,
                                                 rollover_min_spread=C.ins.rollover_min_spread * spread_mult)
    M = C.M if spread_mult == 1 else M1(C.bars, ins)
    b, idx = C.bars, C.bars.index
    o, h, l, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    tick = ins.tick
    out, busy_until, last_sig = [], None, None
    for r in C.sig.itertuples():
        s, d = int(r.s), int(r.d)
        e = s + 1
        if e >= len(idx) or idx[s] < pd.Timestamp(B0) + pd.Timedelta(days=30):
            continue
        if variant != "zonder H1-filter" and C.side[s] != d:
            continue
        if busy_until is not None and idx[e] < busy_until:
            continue
        A = C.d1_atr(s)
        if variant == "origineel bron":
            sl = (l[s] - tick) if d > 0 else (h[s] + tick)
            if abs(c[s] - sl) < 5 * tick:
                continue
            tp = c[s] + d * 1.5 * abs(c[s] - sl)
            anchor = sl + M.sp[e] if d > 0 else sl - M.sp[e]                 # motor trekt spread af: SL exact = sl
            plan = OrderPlan("LONG" if d > 0 else "SHORT", idx[e], "market", float(anchor), 0.0, market=C.m,
                             tp_price=round(tp, 10), max_rr=1e6)
        else:
            anchor = (l[s] - tick) if d > 0 else (h[s] + tick)
            plan = OrderPlan("LONG" if d > 0 else "SHORT", idx[e], "market", float(anchor), float(C.a15[s]), market=C.m)
        tr = simulate(plan, M, ins)
        if tr.status != "gesloten":
            continue
        if info is not None and variant == "basis" and spread_mult == 1:
            info.append({"t": idx[s], "risk": tr.risk, "risk_d1": tr.risk / A if np.isfinite(A) else np.nan})
        if variant != "origineel bron" and min_sl and (not np.isfinite(A) or tr.risk < 0.1 * A):
            continue
        rr, swr = swap_fix(C, tr, ins)
        rec = {"markt": C.m, "richting": "long" if d > 0 else "short", "fill_time": str(tr.entry_time),
               "exit_time": str(tr.exit_time), "fill": minutes(tr.entry_time), "exit": minutes(tr.exit_time),
               "fill_px": tr.fill, "sl_px": tr.sl, "tp_px": tr.tp, "exit_px": tr.exit_price, "risk": tr.risk,
               "reden": tr.exit_reason, "r": round(rr, 5), "swap_r": round(swr, 5), "sig_time": str(idx[s])}
        if variant == "basis" and spread_mult == 1 and min_sl:
            j = C.h1_at(s)
            ah = C.h1_atr.iat[j] if j >= 0 else np.nan
            rng_s = h[s] - l[s]
            rec.update({
                "uitbraak": bins(abs(c[s] - c[s - 1]) / C.a15[s], [1.5, 2.0], ["1,2–1,5", "1,5–2", ">2"]),
                "body": bins(abs(c[s] - o[s]) / rng_s if rng_s > 0 else np.nan, [0.5, 0.8], ["<0,5", "0,5–0,8", ">0,8"]),
                "sl_d1": bins(tr.risk / A, [0.2, 0.4], ["0,1–0,2", "0,2–0,4", ">0,4"]),
                "afstand_ema": bins(abs(C.h1_close.iat[j] - C.h1_ema.iat[j]) / ah if ah and ah > 0 else np.nan, [0.5, 1.5],
                                    ["<0,5", "0,5–1,5", ">1,5"]),
                "atr_rel": bins(C.a15[s] / C.a15_100[s], [1.0, 1.5], ["<1", "1–1,5", ">1,5"]),
                "sessie": sessie(idx[s] + pd.Timedelta("15min")),
                "spread_r": bins(M.sp[e] / tr.risk, [0.02, 0.05], ["<0,02", "0,02–0,05", ">0,05"]),
                "sinds": "eerste" if last_sig is None else bins((idx[s] - last_sig) / pd.Timedelta(hours=1), [1, 6],
                                                                ["<1 u", "1–6 u", ">6 u"])})
            # placebo: zelfde richting, SL in ATR M15 en TP 1,5R, marktorder op een willekeurige andere candle
            per = period_of([str(tr.entry_time)]).iat[0] if tr.entry_time >= S0 else None
            rec["rp"] = None
            if per is not None and rng is not None:
                lo_, hi_ = {"2025": ("2025-01-01", "2026-01-01"), "2026": ("2026-01-01", "2026-10-10"),
                            "vooruit": ("2026-10-10", "2030-01-01")}[per]
                cand = np.nonzero((idx >= lo_) & (idx < hi_))[0]
                cand = cand[(np.abs(cand - s) > 96 * 5) & (cand + 1 < len(idx)) & np.isfinite(C.a15[cand])]
                if len(cand):
                    ii = int(cand[rng.integers(len(cand))])
                    rk = tr.risk / C.a15[s] * C.a15[ii]
                    pt = simulate(placebo_plan(d, ins, M, b, ii, rk, 1.5 * rk, C.a15[ii], C.m), M, ins)
                    if pt.status == "gesloten":
                        rec["rp"] = round(swap_fix(C, pt, ins)[0], 5)
        out.append(rec)
        busy_until = tr.exit_time
        last_sig = idx[s]
    df = pd.DataFrame(out)
    df = df[pd.to_datetime(df.fill_time) >= S0].reset_index(drop=True)
    df["periode"] = period_of(df.fill_time).to_numpy()
    return df


def handcheck(C, df, n=10, seed=4):
    """Aparte uitwerking: ATR (eigen lus), signaal, H1-filter (eigen H1 + EMA), vulprijs, SL en TP."""
    b, ins = C.bars, C.ins
    hb = b.close.resample("1h").last().dropna()
    ema = hb.ewm(span=50, adjust=False).mean()
    rng = np.random.default_rng(seed)
    ok, lines = 0, []
    for i in rng.choice(len(df), n, replace=False):
        r = df.iloc[i]
        st = pd.Timestamp(r.sig_time); k = b.index.get_loc(st)
        trs = [max(b.high.iat[j] - b.low.iat[j], abs(b.high.iat[j] - b.close.iat[j - 1]), abs(b.low.iat[j] - b.close.iat[j - 1]))
               for j in range(k - 13, k + 1)]
        a = sum(trs) / 14
        long = r.richting == "long"
        sig = ((b.close.iat[k] > b.open.iat[k]) and b.close.iat[k] >= b.close.iat[k - 1] + K * a) if long else \
              ((b.close.iat[k] < b.open.iat[k]) and b.close.iat[k] <= b.close.iat[k - 1] - K * a)
        closed = hb[hb.index + pd.Timedelta("1h") <= st + pd.Timedelta("15min")]
        h1ok = (closed.iat[-1] > ema[closed.index[-1]]) if long else (closed.iat[-1] < ema[closed.index[-1]])
        et = b.index[k + 1]; row = b.iloc[k + 1]
        sp = max(row.spread * ins.point, ins.min_spread); mm = et.hour * 60 + et.minute
        if ins.rollover_min_spread > 0 and (mm >= 23 * 60 + 55 or mm < 90):
            sp = max(2 * sp, ins.rollover_min_spread)
        fill = row.open + sp + ins.slip if long else row.open - ins.slip
        sl = (b.low.iat[k] - ins.tick - (sp + 0.1 * a)) if long else (b.high.iat[k] + ins.tick + (sp + 0.1 * a))
        sl = round(round(sl / ins.tick) * ins.tick, 10)
        tp = round(round((fill + 1.5 * (fill - sl) if long else fill - 1.5 * (sl - fill)) / ins.tick) * ins.tick, 10)
        same = sig and h1ok and str(et) == r.fill_time and abs(fill - r.fill_px) < 1e-9 and abs(sl - r.sl_px) < 1e-6 \
            and abs(tp - r.tp_px) < 1e-6
        ok += same
        lines.append(f"| {r.richting} | {r.sig_time} | {r.fill_time} @ {r.fill_px:.2f} | {r.sl_px:.2f} | {r.tp_px:.2f} | "
                     f"{r.exit_time} · {r.reden} | {r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return ok, lines


def cell(x):
    s = stats(x)
    return f"{s['n']} · {s['m']:+.3f} · {s['tot']:+.1f}" if s["n"] else "–"


def main(m15_dir, data_dir, out_md):
    rng = np.random.default_rng(SEED)
    C = {m: Ctx(pd.read_pickle(Path(m15_dir) / f"{m}_M15_tot_nu.pkl").loc[B0:], m) for m in PAIRS}
    info = []
    base = {m: run(C[m], rng=rng, info=info if m == "XAUUSD" else None) for m in PAIRS}
    G = base["XAUUSD"]
    var = {"basis (buffer + minimum-SL)": G,
           "zonder minimum-SL (info)": run(C["XAUUSD"], min_sl=False),
           "1,5× spread": run(C["XAUUSD"], spread_mult=1.5),
           "variant 1: origineel van de bron": run(C["XAUUSD"], variant="origineel bron"),
           "variant 2: zonder H1-filter": run(C["XAUUSD"], variant="zonder H1-filter")}
    od = Path(data_dir) / "atr_uitbraak"; od.mkdir(exist_ok=True)
    for m, x in base.items():
        x.to_csv(od / f"{m}.csv", index=False)
    inf = pd.DataFrame(info); inf = inf[inf.t >= S0]
    last = pd.to_datetime(G.fill_time).max()
    L = ["# ATR-volatiliteitsuitbraak XAUUSD M15 v0.1 · lus C", "",
         f"Volgens `docs/spec_atr_uitbraak_v0.1.md` en `docs/onderzoek_werkwijze.md` (v2). XAUUSD = hoofdtest; EURUSD/GBPUSD "
         f"dezelfde regels, alleen voor de tabel per pair. Vooruit-periode 10 okt – {last:%d-%m-%Y}. KATSU-motor: spread "
         "(min, rollover-verbreding), commissie, slippage; swap met driedubbele woensdag. Max 1 positie tegelijk.", "",
         "## 0. Vooraf gemeten: SL-afstand (XAUUSD, alle kandidaat-trades 2025–nu vóór de minimum-SL)", "",
         f"- In $: mediaan {inf.risk.median():.2f} · kwartielen {inf.risk.quantile(.25):.2f} / {inf.risk.quantile(.75):.2f}",
         f"- In ATR(14) D1: mediaan {inf.risk_d1.median():.3f} · kwartielen {inf.risk_d1.quantile(.25):.3f} / {inf.risk_d1.quantile(.75):.3f}",
         f"- De minimum-SL (0,1 × ATR D1) filtert {(inf.risk_d1 < 0.1).mean():.0%} van de kandidaat-trades weg "
         "(door de regel 'max 1 positie' kan het aantal echte trades licht anders uitvallen).", "",
         "## 1. XAUUSD zonder filters (basis)", "",
         "| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |",
         "|---|---|---|---|---|---|---|---|---|"]
    for p in ("2025", "2026", "vooruit"):
        x = G[G.periode == p]; s = stats(x)
        L.append(f"| {p} | {s['n']} | {s['tot']:+.1f} | {s['m']:+.3f} | {(x.r > 0).mean():.0%} | {s['t']:+.2f} | {s['mp']:+.3f} | "
                 f"{max_dd(x):.1f} | {s['zb3']:+.3f} |")
    L += ["", "### Long en short apart", "", "| been | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|"]
    for side in ("long", "short"):
        L.append(f"| {side} | " + " | ".join(cell(G[(G.richting == side) & (G.periode == p)]) for p in ("2025", "2026", "vooruit")) + " |")
    L += ["", "Per cel: trades · gem. R · totaal R.", "", "### Varianten (XAUUSD, zonder filters)", "",
          "| variant | 2025 | 2026 (t/m 9 okt) | vooruit | winrate 2026 |", "|---|---|---|---|---|"]
    for lab, x in var.items():
        y = x[x.periode == "2026"]
        L.append(f"| {lab} | " + " | ".join(cell(x[x.periode == p]) for p in ("2025", "2026", "vooruit")) +
                 f" | {(y.r > 0).mean():.0%} |")
    L += ["", "## 2. Per pair, zonder filters", "", "| pair | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|"]
    for m, x in base.items():
        L.append(f"| {m} | " + " | ".join(cell(x[x.periode == p]) + (" *" if 0 < (x.periode == p).sum() < 30 else "")
                                          for p in ("2025", "2026", "vooruit")) + " |")
    L += ["", "\\* onder 30 trades: alleen een aanwijzing.", ""]
    tab, oordeel, det = run_c(G, FEATS)
    L += ["## 3. Lus C op XAUUSD: zoeken op 2025 → meten op 2026", ""] + tab
    for dct in det:
        L += ["", f"Dezelfde filters ({dct['minn']}+) op elk pair — informatie, gekozen op XAUUSD 2025:", "",
              "| pair | 2025 | 2026 | vooruit |", "|---|---|---|---|"]
        for m, x in base.items():
            y = apply(x, dct["sel"]) if all(f in x for f in dct["sel"]) else x.iloc[0:0]
            L.append(f"| {m} | " + " | ".join(cell(y[y.periode == p]) for p in ("2025", "2026", "vooruit")) + " |")
    L += ["", "Lat (2026): totaal R > 0, gem. ≥ +0,05R, t ≥ 2, beter dan de placebo, vooruit niet negatief (< 30 = aanwijzing).", ""]
    g26 = G[G.periode == "2026"]; s26 = stats(g26)
    v15 = var["1,5× spread"]; s15 = stats(v15[v15.periode == "2026"])
    refute = [(s26["m"] <= 0, f"netto 2026 {s26['m']:+.3f}R per trade (totaal {s26['tot']:+.1f}R)"),
              ((g26.r > 0).mean() < 0.42, f"winrate 2026 {(g26.r > 0).mean():.0%} (grens ~42% bij 1,5R)"),
              (s26["m"] <= s26["mp"], f"tegenover de placebo: {s26['m']:+.3f} vs {s26['mp']:+.3f}R"),
              (s26["m"] <= 0 or s26["zb3"] <= 0, f"met minimum-SL {s26['m']:+.3f}R · zonder de 3 beste {s26['zb3']:+.3f}R"),
              (s15["m"] <= 0, f"1,5× spread 2026 {s15['m']:+.3f}R")]
    L += ["## 4. Weerlegging (spec Bot 4, 2026, zonder filters)", ""] + [f"- {'✗ weerlegd' if b_ else '✓'} — {t_}" for b_, t_ in refute]
    ok, hc = handcheck(C["XAUUSD"], G[G.periode.isin(["2025", "2026"])])
    L += ["", "## 5. Handcontrole", "", f"{ok}/10 trades: signaal (eigen ATR), H1-filter (eigen H1 + EMA50), instap, SL en TP "
          "apart nagerekend en gelijk; de uitstap komt van de motor van Test #1.", "",
          "| richting | signaalcandle | instap | SL | TP | uitstap | R | zelfde |", "|---|---|---|---|---|---|---|---|"] + hc
    reasons = G[G.periode == "2026"].reden.value_counts().to_dict()
    L += ["", f"Uitstap 2026: {reasons}. Gem. swap {G.swap_r.mean():.3f}R per trade · gem. looptijd "
          f"{((G.exit - G.fill) / 60).mean():.1f} uur.", ""]
    final = oordeel if not any(b_ for b_, _ in refute) or oordeel == "stoppen" else oordeel + " (maar weerlegd op een punt hierboven)"
    L += [f"## Oordeel: **{final.upper()}**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
