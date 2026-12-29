"""
Fade van de Asian range v0.1 (docs/spec_asian_fade_v0.1.md): trades (basis, close-variant, 1,5× spread), kenmerken,
placebo, zoektochten A/B op EURUSD (~300/100/50), handcontrole en rapport. Raakt KATSU Live niet.

Gebruik: python -m scripts.asianfade_run <map met *_M15_full.pkl> <katsu-data map> <rapport.md>
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu import research as R
from katsu.asianfade import london, signals
from katsu.dashboard_events import bin_label, day_context
from katsu.execution import M1, OrderPlan, planned_cost_r, simulate
from katsu.structure import atr
from scripts.dashboard_build import INS, free, placebo_plan
from scripts.verken2_build import GOLD_START, PERIODS, T0, common, cost_bin

MARKETS = ("EURUSD", "GBPUSD", "XAUUSD")
PIPS = {"EURUSD": 0.0001, "GBPUSD": 0.0001, "XAUUSD": 0.10}
SEED = 20261229
SEARCH = ["richting", "trend_m15", "trend_h1", "trend_h4", "trend_d1", "weekdag", "volatiliteit", "nfp_dag", "kosten",
          "ar_atr", "ar_rel20", "diepte", "wacht", "uur_signaal", "ruimte_r", "sl_pips", "ar_gisteren", "range_gisteren"]


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def scaled(ins, f):
    return replace(ins, point=ins.point * f, min_spread=ins.min_spread * f, rollover_min_spread=ins.rollover_min_spread * f)


def run(bars, m, per, s0, s1, rng):
    base = replace(INS[m], min_sl_atr=0.0, rr=1e6)
    ins15, insf = scaled(base, 1.5), free(base)
    M, M15, Mf = M1(bars, base), M1(bars, ins15), M1(bars, insf)
    idx = bars.index
    a15 = atr(bars, 14).to_numpy()
    med = pd.Series(a15).rolling(20 * 96, min_periods=96).median().shift(1).to_numpy()
    tr15 = R.htf_trend(bars, "15min", "15min")
    h1 = R.htf_trend(bars, "15min", "1h"); h4 = R.htf_trend(bars, "15min", "4h"); dd1 = R.htf_trend(bars, "15min", "1D")
    ctx = day_context(bars)
    g = bars.groupby(idx.normalize())
    d1 = pd.DataFrame({"high": g.high.max(), "low": g.low.min(), "close": g.close.last()})
    pc = d1.close.shift()
    atr_d1 = pd.concat([d1.high - d1.low, (d1.high - pc).abs(), (d1.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    lt = london(idx)
    ldf = pd.DataFrame({"h": bars.high.to_numpy(), "l": bars.low.to_numpy()}, index=lt.normalize())
    lday = ldf.groupby(level=0).agg(h=("h", "max"), l=("l", "min"))
    start = max(pd.Timestamp(s0), GOLD_START) if (m == "XAUUSD" and per == 0) else pd.Timestamp(s0)
    ok = np.asarray((idx >= start) & (idx < pd.Timestamp(s1))) & np.isfinite(a15)
    slot = (idx.hour * 60 + idx.minute).to_numpy()
    pool = {k: np.nonzero(ok & (slot == k))[0] for k in np.unique(slot)}
    out = []
    for variant, close_b in (("basis", False), ("close", True)):
        sig = signals(bars, close_breakout=close_b)
        ar_w = (sig.arh - sig.arl).to_numpy()
        for n, r in enumerate(sig.itertuples()):
            s, e, x, d = int(r.s), int(r.e), int(r.x), int(r.d)
            if not ok[s]:
                continue
            hold = (idx[x] - idx[e]) / pd.Timedelta(days=1)
            plan = OrderPlan("LONG" if d > 0 else "SHORT", idx[e], "market", r.anchor, float(a15[s]), market=m)
            tr = simulate(plan, M, replace(base, max_hold_days=hold))
            if tr.status != "gesloten":
                continue
            rec = {"variant": variant, "per": per, "markt": m, "fill_time": str(tr.entry_time), "exit_time": str(tr.exit_time),
                   "fill": minutes(tr.entry_time), "exit": minutes(tr.exit_time), "reden": tr.exit_reason,
                   "fill_px": tr.fill, "sl_px": tr.sl, "exit_px": tr.exit_price, "risk": tr.risk, "r": round(tr.r_net, 5)}
            if variant == "basis":
                t15 = simulate(plan, M15, replace(ins15, max_hold_days=hold))
                tf = simulate(plan, Mf, replace(insf, max_hold_days=hold))
                rec["r15"] = round(t15.r_net, 5) if t15.status == "gesloten" else None
                rec["rf"] = round(tf.r_net, 5) if tf.status == "gesloten" else None
                _, cr = planned_cost_r(plan, M, base)
                rec["kosten_r"] = cr
                # placebo: zelfde richting, SL-afstand en looptijd, marktorder op hetzelfde kwartier van een andere dag
                cand = pool.get(int(slot[s]), np.array([], int))
                cand = cand[(np.abs(cand - s) >= 96 * 5) & (cand + 1 < len(idx))]
                rp = None
                if len(cand):
                    ii = int(cand[rng.integers(len(cand))])
                    pt = simulate(placebo_plan(d, base, M, bars, ii, tr.risk, 1e6 * tr.risk, a15[ii], m), M,
                                  replace(base, max_hold_days=hold))
                    rp = pt.r_net if pt.status == "gesloten" else None
                rec["rp"] = None if rp is None else round(rp, 5)
                # kenmerken
                sday = idx[s].normalize()
                ad = atr_d1[atr_d1.index < sday]
                A = float(ad.iloc[-1]) if len(ad) and np.isfinite(ad.iloc[-1]) else np.nan
                prev_w = ar_w[max(0, n - 20):n]
                depth = (r.anchor - r.arh) if d < 0 else (r.arl - r.anchor)
                room = (tr.fill - r.arl) / tr.risk if d < 0 else (r.arh - tr.fill) / tr.risk
                ld = lday[lday.index < r.dag]
                yh, yl = (ld.h.iat[-1], ld.l.iat[-1]) if len(ld) else (np.nan, np.nan)
                hit_y = "ja" if (np.isfinite(yh) and (r.arh >= yh or r.arl <= yl)) else ("nee" if np.isfinite(yh) else "onbekend")
                sh = lt[s].hour
                rec.update(common(bars, s, d, a15, med, tr15, h1, h4, dd1, ctx, idx[s] + pd.Timedelta("15min")))
                rec.update({
                    "kosten": cost_bin(cr if cr is not None else np.nan),
                    "ar_atr": bin_label([(r.arh - r.arl) / A], [0.25, 0.4, 0.6], ["<0,25", "0,25–0,4", "0,4–0,6", ">0,6"])[0],
                    "ar_rel20": bin_label([(r.arh - r.arl) / prev_w.mean() if len(prev_w) >= 10 else np.nan], [0.8, 1.2],
                                          ["<0,8", "0,8–1,2", ">1,2"])[0],
                    "diepte": bin_label([depth / A], [0.05, 0.15], ["<0,05", "0,05–0,15", ">0,15"])[0],
                    "wacht": ["0", "1–2", "3–8", ">8"][0 if s == r.b else 1 if s - r.b <= 2 else 2 if s - r.b <= 8 else 3],
                    "uur_signaal": "07–08" if sh <= 8 else "09–10" if sh <= 10 else "11–12" if sh <= 12 else "13–14",
                    "ruimte_r": bin_label([room], [1, 2, 4], ["<1", "1–2", "2–4", ">4"])[0],
                    "sl_pips": bin_label([tr.risk / PIPS[m]], [5, 10, 20], ["<5", "5–10", "10–20", ">20"])[0],
                    "ar_gisteren": hit_y,
                    "range_gisteren": bin_label([(yh - yl) / A if np.isfinite(yh) else np.nan], [0.8, 1.2],
                                                ["<0,8", "0,8–1,2", ">1,2"])[0]})
            out.append(rec)
    return out


def tstat(r, fill_min):
    r = np.asarray(r, float)
    if len(r) < 2:
        return float("nan")
    wk = (14610 + np.asarray(fill_min) // 1440 + 3) // 7
    m = r.mean(); ds = pd.Series(r - m).groupby(wk).sum().to_numpy()
    return float(m / (np.sqrt((ds ** 2).sum()) / len(r)))


def st(df, col="r"):
    if not len(df):
        return dict(n=0, m=np.nan, t=np.nan, tot=0.0, mf=np.nan, mp=np.nan, win=np.nan)
    return dict(n=len(df), m=df[col].mean(), t=tstat(df[col], df.fill), tot=df[col].sum(),
                mf=pd.to_numeric(df.rf).mean(), mp=pd.to_numeric(df.rp).mean(), win=(df[col] > 0).mean())


def greedy(df, minn):
    on = {f: set(df[f].unique()) for f in SEARCH}
    mask = lambda on: np.logical_and.reduce([df[f].isin(on[f]).to_numpy() for f in SEARCH])
    cur, tried = df.r.mean(), 1
    while True:
        best = None
        for f in SEARCH:
            if len(on[f]) <= 1:
                continue
            for v in on[f]:
                o2 = {g: (s - {v} if g == f else s) for g, s in on.items()}
                mk = mask(o2); tried += 1
                if mk.sum() >= minn:
                    val = df.r.to_numpy()[mk].mean()
                    if best is None or val > best[0]:
                        best = (val, f, v)
        if best is None or best[0] <= cur + 1e-12:
            break
        cur = best[0]; on[best[1]].discard(best[2])
    return {f: sorted(on[f]) for f in SEARCH if len(on[f]) < df[f].nunique()}, tried


def apply(df, sel):
    mk = np.ones(len(df), bool)
    for f, v in sel.items():
        mk &= df[f].isin(v).to_numpy()
    return df[mk]


def handcheck(full, df, n=10, seed=11):
    """Aparte uitwerking: AR, uitbraak, signaal, instap, SL en uitstap met eenvoudige lussen en eigen tijdzone-omrekening."""
    rng = np.random.default_rng(seed)
    ok, lines = 0, []
    for i in rng.choice(len(df), n, replace=False):
        r = df.iloc[i]; m = r.markt; b = full[m]; ins = INS[m]
        ft = pd.Timestamp(r.fill_time)
        lon = (b.index - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous="NaT",
                                                            nonexistent="shift_forward").tz_convert("Europe/London")
        lday = lon[b.index.get_loc(ft)].normalize()
        sel = (lon >= lday) & (lon < lday + pd.Timedelta(days=1))
        day = b[sel]; dl = lon[sel]
        arb = day[(dl.hour < 7)]
        arh, arl = arb.high.max(), arb.low.min()
        ses = day[(dl.hour >= 7) & (dl.hour < 16)]
        bi = next(k for k in range(len(ses)) if ses.high.iat[k] > arh or ses.low.iat[k] < arl)
        short = ses.high.iat[bi] > arh
        si = next(k for k in range(bi, len(ses)) if (ses.close.iat[k] < arh if short else ses.close.iat[k] > arl))
        entry = ses.index[si + 1]
        anchor = ses.high.iloc[bi:si + 1].max() if short else ses.low.iloc[bi:si + 1].min()
        def sp(ts, raw):
            v = max(raw * ins.point, ins.min_spread); mm = ts.hour * 60 + ts.minute
            if ins.rollover_min_spread > 0 and (mm >= 23 * 60 + 55 or mm < 90):
                v = max(2 * v, ins.rollover_min_spread)
            return v
        k0 = b.index.get_loc(entry)
        tr = b.iloc[k0 - 14:k0]          # ATR(14) M15 van de signaalcandle (k0−1) en de 13 ervoor
        pcs = b.close.iloc[k0 - 15:k0 - 1].to_numpy()
        a = np.mean([max(hh - ll, abs(hh - p), abs(ll - p)) for hh, ll, p in zip(tr.high, tr.low, pcs)])
        s0 = sp(entry, b.spread.iat[k0])
        fill = b.open.iat[k0] - ins.slip if short else b.open.iat[k0] + s0 + ins.slip
        sl = round(round(((anchor + s0 + 0.1 * a) if short else (anchor - s0 - 0.1 * a)) / ins.tick) * ins.tick, 10)
        x_ts = ses.index[-1] + pd.Timedelta("15min")
        k, ex, why = k0, None, None
        while b.index[k] < x_ts:
            spk = sp(b.index[k], b.spread.iat[k])
            if short and b.high.iat[k] + spk >= sl:
                o = b.open.iat[k] + spk; ex = (o if (k > k0 and o >= sl) else sl) + ins.slip; why = "SL"; break
            if not short and b.low.iat[k] <= sl:
                o = b.open.iat[k]; ex = (o if (k > k0 and o <= sl) else sl) - ins.slip; why = "SL"; break
            k += 1
        if ex is None:
            k -= 1; spk = sp(b.index[k], b.spread.iat[k])
            ex = (b.close.iat[k] + spk + ins.slip) if short else (b.close.iat[k] - ins.slip); why = "MAX_DUUR"
        same = (str(entry) == r.fill_time and abs(fill - r.fill_px) < 1e-9 and abs(sl - r.sl_px) < 1e-9
                and abs(ex - r.exit_px) < 1e-9 and why == r.reden)
        ok += same
        lines.append(f"| {m} | {'short' if short else 'long'} | {r.fill_time} @ {r.fill_px:.5g} | {r.sl_px:.5g} | "
                     f"{r.exit_time} @ {r.exit_px:.5g} | {r.reden} | {r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return ok, lines


def main(m15_dir, data_dir, out_md):
    rng = np.random.default_rng(SEED)
    full = {m: pd.read_pickle(Path(m15_dir) / f"{m}_M15_full.pkl") for m in MARKETS}
    rows = []
    for m in MARKETS:
        for per, (name, b0, b1, s0, s1) in PERIODS.items():
            bars = full[m][(full[m].index >= b0) & (full[m].index < b1)]
            rr = run(bars, m, per, s0, s1, rng)
            rows += rr
            print(m, name, sum(r["variant"] == "basis" for r in rr), flush=True)
    df = pd.DataFrame(rows)
    ft = pd.to_datetime(df.fill_time)
    assert not ((ft >= "2020-01-01") & (ft < "2025-01-01")).any()
    od = Path(data_dir) / "asianfade"; od.mkdir(exist_ok=True)
    df.to_csv(od / "trades.csv", index=False)
    B = df[df.variant == "basis"].copy()
    C = df[df.variant == "close"]
    PN = {0: "2010–2019", 1: "2025–26"}

    L = ["# Fade van de Asian range v0.1 · resultaat", "",
         "Eenmalige run volgens `docs/spec_asian_fade_v0.1.md`. EURUSD = hoofdtest; GBPUSD en XAUUSD met dezelfde regels "
         "als vergelijking. Uitvoering: KATSU-motor (M15, spread met minimum, commissie, slippage; geen swap: intraday). "
         "2010–2019 (goud vanaf mei 2017) en 2025–26; 2020–2024 niet gebruikt.", "",
         "## 1. Vaste regel per pair", "",
         "| pair | periode | trades | gem. R | t | zonder kosten | placebo | 1,5× spread | close-variant | mediaan kosten (R) | mediaan SL (pips) |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in MARKETS:
        for per in (0, 1):
            x = B[(B.markt == m) & (B.per == per)]; c = C[(C.markt == m) & (C.per == per)]
            s = st(x)
            L.append(f"| {m} | {PN[per]} | {s['n']} | {s['m']:+.3f} | {s['t']:+.2f} | {s['mf']:+.3f} | {s['mp']:+.3f} | "
                     f"{pd.to_numeric(x.r15).mean():+.3f} | {c.r.mean():+.3f} ({len(c)}) | "
                     f"{pd.to_numeric(x.kosten_r).median():.3f} | {(x.risk / PIPS[m]).median():.1f} |")
    L += ["", "Pips voor goud = $0,10. De close-variant: uitbraak = close voorbij de range.", ""]
    e = B[B.markt == "EURUSD"]
    kos = pd.to_numeric(e.kosten_r)
    L += ["## 2. Kosten en SL op EURUSD (waarschuwing Bot 4)", "",
          f"- Mediaan kosten {kos.median():.3f}R (grens Bot 4: 0,15R) · kwartielen {kos.quantile(.25):.3f} / {kos.quantile(.75):.3f}R.",
          f"- Mediaan SL {(e.risk / 1e-4).median():.1f} pips · kwartielen {(e.risk / 1e-4).quantile(.25):.1f} / "
          f"{(e.risk / 1e-4).quantile(.75):.1f} pips.",
          "- Per SL-grootte (beide periodes samen): " + " · ".join(
              f"{k}: {len(g)} tr {g.r.mean():+.3f}R (zonder kosten {pd.to_numeric(g.rf).mean():+.3f})"
              for k, g in e.groupby("sl_pips")) + ".", ""]

    L += ["## 3. Zoektochten op EURUSD", "",
          "Gulzig zoeken naar het hoogste gem. R. A: zoeken op 2025–26 → meten op 2010–2019. B: omgekeerd. \"Houdt stand\" ="
          " in de periode waar niet op gezocht is ≥ +0,05R, t ≥ 2, beter dan de placebo en ≥ 100 trades.", "",
          "| richting | min trades | filters | zoekperiode n · gem. R · t | controleperiode n · gem. R · t · placebo | N | oordeel |",
          "|---|---|---|---|---|---|---|"]
    held = False
    for lab, sp_, cp in (("A", 1, 0), ("B", 0, 1)):
        S_, C_ = e[e.per == sp_], e[e.per == cp]
        for minn in (300, 100, 50):
            if len(S_) < minn:
                L.append(f"| {lab} | {minn} | – | maar {len(S_)} trades | – | – | niet mogelijk |"); continue
            sel, tried = greedy(S_, minn)
            a, b = st(apply(S_, sel)), st(apply(C_, sel))
            okk = minn >= 100 and b["n"] >= 100 and b["m"] >= 0.05 and b["t"] >= 2 and b["m"] > b["mp"]
            held |= okk
            fil = "; ".join(f"{k}: {', '.join(map(str, v))}" for k, v in sel.items()) or "geen"
            L.append(f"| {lab} | {minn} | {fil} | {a['n']} · {a['m']:+.3f} · {a['t']:+.2f} | {b['n']} · {b['m']:+.3f} · "
                     f"{b['t']:+.2f} · {b['mp']:+.3f} | {tried} | {'houdt stand' if okk else 'houdt geen stand'} |")
    L.append("")

    ok, hc = handcheck(full, B)
    L += ["## 4. Handcontrole", "", f"{ok}/10 trades exact gelijk met een aparte berekening (eigen tijdzone-omrekening, AR, "
          "uitbraak, signaal, instap, SL en uitstap).", "",
          "| pair | richting | instap | SL | uitstap | reden | R | zelfde |", "|---|---|---|---|---|---|---|---|"] + hc + [""]

    e0, e1 = e[e.per == 0], e[e.per == 1]
    tot = st(e); t15 = pd.to_numeric(e.r15).mean()
    oth = {m: B[B.markt == m].r.mean() for m in ("GBPUSD", "XAUUSD")}
    crit = [("EURUSD netto > 0 (beide periodes samen)", tot["m"] > 0, f"{tot['m']:+.3f}R"),
            ("> 0 bij 1,5× spread", t15 > 0, f"{t15:+.3f}R"),
            ("2025–26 apart > 0", e1.r.mean() > 0, f"{e1.r.mean():+.3f}R"),
            ("≥ 100 trades in 2025–26", len(e1) >= 100, f"{len(e1)}"),
            ("EURUSD duidelijk beter (≥ +0,05R) dan GBPUSD en XAUUSD", all(tot["m"] >= v + 0.05 for v in oth.values()),
             f"EUR {tot['m']:+.3f} · GBP {oth['GBPUSD']:+.3f} · XAU {oth['XAUUSD']:+.3f}"),
            ("t ≥ 2 (samen, per week)", tot["t"] >= 2, f"{tot['t']:+.2f}"),
            ("een zoektocht houdt stand in de periode waar niet op gezocht is", held, "zie §3")]
    L += ["## 5. Beslisregel (uit de spec van Bot 4)", ""] + [f"- {'✓' if c else '✗'} {n}: {v}" for n, c, v in crit]
    go = all(c for _, c, _ in crit[:6])
    L += ["", f"**Besluit: {'houdt stand → kandidaat voor een vaste spec en vooruit-test (akkoord Gitchi nodig)' if go else 'weerlegd — stoppen, niet bijsturen'}.**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
