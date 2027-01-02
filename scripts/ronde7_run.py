"""
Ronde 7 (docs/spec_ronde7.md): 7.1 order block H1 + FVG, 7.2 premium/discount H4 + FVG, 7.3 unicorn.
Per spec: basis per pair, controlegroep, overlap met Test #1, gem. zonder 3 beste, placebo, 1,5× spread, lus C,
weerlegging (4 punten), handcontrole en de trade-uitsplitsing (scripts/trade_rapport.py).

Gebruik: python -m scripts.ronde7_run <map met *_M15_tot_nu.pkl> <katsu-data map> <uitmap>
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.execution import M1, simulate
from katsu.ronde7 import Px, after_friday_cut, blackout, friday_cut, min_sl, run_orders, signals
from katsu.zoek import apply, holds_c2, max_dd, period_of, run_c, stats
from scripts.atr_uitbraak_run import swap_fix
from scripts.dashboard_build import INS, placebo_plan
from scripts.verken2_build import T0

PAIRS = ("EURUSD", "GBPUSD", "XAUUSD")
B0, S0 = "2024-09-01", pd.Timestamp("2025-01-01")
SEED = 20270103
PER = ("2025", "2026", "vooruit")
NAME = {"7.1": "Order block H1 + FVG M15", "7.2": "Premium/discount H4 + FVG M15", "7.3": "Unicorn (breaker + FVG) M15"}
CTRL = {"7.1": "alle M15-FVG's (instap bovenkant FVG, zelfde SL/TP/looptijd, zonder OB)",
        "7.2": "zelfde regels in de verkeerde helft (longs in premium, shorts in discount)",
        "7.3": "zelfde sweep + breuk, eerste FVG uit de breukbeweging zonder breaker-overlap"}
FEATS = {"7.1": ["impuls", "ob_h1", "overlap", "ob_leeftijd", "fvg_atr", "verbreed", "sl_d1", "ob_pos"],
         "7.2": ["pos_pct", "range_d1", "range_leeftijd", "fvg_atr", "tp_begrensd", "verbreed", "eq_aanrakingen",
                 "jongste_swing"],
         "7.3": ["sweep_diepte", "sweep_tot_breuk", "breuk_body", "swing_hoogte_d1", "overlap_breaker", "verbreed",
                 "sl_d1", "onder_gisteren"]}
LABEL = {"impuls": "grootte impuls (body c2 / ATR H1)", "ob_h1": "OB-hoogte / ATR H1", "overlap": "overlap / breedte FVG",
         "ob_leeftijd": "leeftijd OB bij vulling (H1-candles)", "fvg_atr": "FVG-grootte / ATR M15",
         "verbreed": "SL verbreed tot minimum", "sl_d1": "structurele SL / ATR D1", "ob_pos": "OB t.o.v. gisteren",
         "pos_pct": "positie FVG-midden in de range (% vanaf RL)", "range_d1": "range-hoogte / ATR D1",
         "range_leeftijd": "leeftijd range (H4-candles)", "tp_begrensd": "TP begrensd door RH",
         "eq_aanrakingen": "aanrakingen EQ", "jongste_swing": "jongste H4-swing",
         "sweep_diepte": "sweep-diepte / ATR M15", "sweep_tot_breuk": "candles sweep → breuk",
         "breuk_body": "body breuk-candle / ATR M15", "swing_hoogte_d1": "hoogte SLo–SH / ATR D1",
         "overlap_breaker": "overlap / breaker-hoogte", "onder_gisteren": "sweep ook onder low van gisteren"}
FIXED = {"eq_aanrakingen": ([0.5, 2.5], ["0", "1–2", "3+"]), "sweep_tot_breuk": ([3.5, 7.5], ["1–3", "4–7", "8–12"]),
         "pos_pct": ([25.0], ["0–25", "25–50"])}


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def spread_ins(ins, mult):
    return ins if mult == 1 else replace(ins, point=ins.point * mult, min_spread=ins.min_spread * mult,
                                         rollover_min_spread=ins.rollover_min_spread * mult)


class Pair:
    def __init__(self, bars, m):
        self.m, self.bars, self.idx = m, bars, bars.index
        self.ins = replace(INS[m], rr=1.5, min_sl_atr=0.0)
        self.M = M1(bars, self.ins)
        P = Px(bars, 1)
        self.A, self.a15 = P.A, P.a15
        t1 = self.idx[1:].append(pd.DatetimeIndex([self.idx[-1] + pd.Timedelta("15min")]))
        h, dw = t1.hour, t1.dayofweek
        self.ok_next = ~((h >= 23) | (h < 1) | (dw >= 5) | ((dw == 4) & (h >= 23))) & np.isfinite(self.a15)


def period_range(p):
    return {"2025": ("2025-01-01", "2026-01-01"), "2026": ("2026-01-01", "2026-10-10"),
            "vooruit": ("2026-10-10", "2030-01-01")}[p]


def records(C: Pair, trades, rng=None, placebo=False):
    idx, n = C.idx, len(C.idx)
    out = []
    for x in trades:
        sig, tr = x["sig"], x["tr"]
        rr, swr = swap_fix(None, tr, x["ins"])
        rec = {"markt": C.m, "richting": "long" if sig.d > 0 else "short", "fill_time": str(tr.entry_time),
               "exit_time": str(tr.exit_time), "fill": minutes(tr.entry_time), "exit": minutes(tr.exit_time),
               "fill_px": tr.fill, "sl_px": tr.sl, "tp_px": tr.tp, "exit_px": tr.exit_price, "risk": tr.risk,
               "reden": tr.exit_reason, "uitstap": tr.exit_reason, "r": round(rr, 5), "swap_r": round(swr, 5),
               "sig_time": str(idx[sig.s]), "sig_i": sig.s, "fill_i": x["fill_i"], "limit": sig.limit,
               "anchor": sig.anchor, "cancel": sig.cancel, "tp_cap": sig.tp_cap, "min_sl": x["min_sl"],
               "A": x["A"], "sl_d1": x["struct"] / x["A"], "verbreed": "ja" if x["verbreed"] else "nee",
               "tp_begrensd": "ja" if x["tp_begrensd"] else "nee"}
        for k, v in sig.feats.items():
            if k == "ob_einde":
                rec["ob_leeftijd"] = (x["fill_i"] - int(np.searchsorted(idx.values, np.datetime64(v), side="left"))) / 4
            else:
                rec[k] = v
        rec["rp"] = None
        if placebo and rng is not None:
            per = period_of([rec["fill_time"]]).iat[0]
            lo_, hi_ = period_range(per)
            cand = np.nonzero((idx >= lo_) & (idx < hi_) & C.ok_next)[0]
            cand = cand[(np.abs(cand - sig.s) > 96 * 5) & (cand + 1 < n)]
            if len(cand):
                ii = int(cand[rng.integers(len(cand))])
                rk = tr.risk / C.a15[sig.s] * C.a15[ii]
                t = idx[ii + 1]
                hold = min(t + pd.Timedelta(days=1), friday_cut(t)) - t
                ins_p = replace(C.ins, max_hold_days=hold / pd.Timedelta(days=1))
                pt = simulate(placebo_plan(sig.d, ins_p, C.M, C.bars, ii, rk, 1.5 * rk, C.a15[ii], C.m), C.M, ins_p)
                if pt.status == "gesloten":
                    rec["rp"] = round(swap_fix(None, pt, ins_p)[0], 5)
        out.append(rec)
    df = pd.DataFrame(out)
    if len(df):
        df = df[pd.to_datetime(df.fill_time) >= S0].reset_index(drop=True)
        df["periode"] = period_of(df.fill_time).to_numpy()
    return df


def run_spec(spec, Cs, rng):
    base, ctrl, sp15, cnts = [], [], [], {}
    for m, C in Cs.items():
        sg = signals(C.bars, spec)
        tr, cnt = run_orders(sg, C.bars, C.M, C.ins, m, C.A, C.a15, start=S0)
        base.append(records(C, tr, rng, placebo=True)); cnts[m] = cnt
        tc, cc = run_orders(signals(C.bars, spec, control=True), C.bars, C.M, C.ins, m, C.A, C.a15, start=S0)
        ctrl.append(records(C, tc)); cnts[m + " controle"] = cc
        ins15 = spread_ins(C.ins, 1.5); M15 = M1(C.bars, ins15)
        t15, _ = run_orders(sg, C.bars, M15, ins15, m, C.A, C.a15, start=S0)
        C15 = Pair.__new__(Pair); C15.__dict__.update(C.__dict__); C15.ins, C15.M = ins15, M15
        sp15.append(records(C15, t15))
    cat = lambda xs: pd.concat([x for x in xs if len(x)], ignore_index=True)
    return cat(base), cat(ctrl), cat(sp15), cnts


def t1_trades(data_dir):
    t = pd.read_csv(Path(data_dir) / "historiek" / "T1_2025_26.csv")[["markt", "richting", "fill_time"]]
    v = json.loads((Path(data_dir) / "vooruittest.json").read_text())
    tv = pd.DataFrame([x for x in v["trades"] if x["setup"].startswith("Test #1")])[["markt", "richting", "fill_time"]]
    x = pd.concat([t, tv], ignore_index=True)
    x["fill_time"] = pd.to_datetime(x.fill_time, format="mixed")
    x["richting"] = x.richting.str.lower()
    return x


def mark_t1(df, T1):
    if not len(df):
        return df
    ft = pd.to_datetime(df.fill_time)
    hit = np.zeros(len(df), bool)
    for (m, r), g in T1.groupby(["markt", "richting"]):
        tt = np.sort(g.fill_time.values)
        sel = ((df.markt == m) & (df.richting == r)).to_numpy()
        if not sel.any():
            continue
        f = ft[sel].values
        k = np.searchsorted(tt, f)
        d1 = np.abs(tt[np.clip(k, 0, len(tt) - 1)] - f)
        d0 = np.abs(tt[np.clip(k - 1, 0, len(tt) - 1)] - f)
        hit[np.nonzero(sel)[0]] = np.minimum(d0, d1) <= np.timedelta64(4, "h")
    df = df.copy(); df["test1"] = np.where(hit, "ja", "nee")
    return df


def tertile_label(v, e0, e1):
    """Tertielgroepen zoals pandas.qcut (rechts gesloten): ≤ e0 · (e0, e1] · > e1.
    Vallen beide grenzen samen (veel gelijke waarden): < e · = e · > e."""
    if not np.isfinite(v):
        return "onbekend"
    if e0 == e1:
        return f"<{e0:.2f}" if v < e0 else f"={e0:.2f}" if v == e0 else f">{e1:.2f}"
    return f"≤{e0:.2f}" if v <= e0 else f"{e0:.2f}–{e1:.2f}" if v <= e1 else f">{e1:.2f}"


def bin_feats(df, spec, edges=None):
    """Getallen → 3 groepen met de tertielen van 2025 (gekozen op het zoekjaar); vaste groepen waar de spec ze noemt."""
    df = df.copy(); edges = dict(edges or {})
    for f in FEATS[spec]:
        if f not in df or not pd.api.types.is_numeric_dtype(df[f]):
            continue                                             # tekst (ja/nee, boven/onder …) blijft zoals hij is
        x = pd.to_numeric(df[f], errors="coerce")
        if f in FIXED:
            e, lab = FIXED[f]
            df[f] = [("onbekend" if not np.isfinite(v) else lab[int(np.searchsorted(e, v, side="right"))]) for v in x]
            continue
        if f not in edges:
            q = x[df.periode == "2025"].quantile([1 / 3, 2 / 3]).to_numpy()
            edges[f] = [float(q[0]), float(q[1])]
        df[f] = [tertile_label(v, *edges[f]) for v in x]
    return df, edges


def cell(x, star=True):
    s = stats(x)
    return (f"{s['n']} · {s['m']:+.3f} · {s['tot']:+.1f}" + (" *" if star and s["n"] < 30 else "")) if s["n"] else "–"


def full_rows(df, label=None):
    L = []
    for p in PER:
        x = df[df.periode == p]; s = stats(x)
        if not s["n"]:
            L.append(f"| {label or p} | 0 | – | – | – | – | – | – | – |"); continue
        L.append(f"| {label or p} | {s['n']} | {s['tot']:+.1f} | {s['m']:+.3f} | {(x.r > 0).mean():.0%} | {s['t']:+.2f} | "
                 f"{s['mp']:+.3f} | {max_dd(x):.1f} | {s['zb3']:+.3f} |")
    return L


HEAD = ["| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |",
        "|---|---|---|---|---|---|---|---|---|"]


def refute(x, ctrl26):
    """De 4 weerleggingspunten (2026) + vooruit. Geeft lijst (weerlegd?, tekst)."""
    a, v = x[x.periode == "2026"], x[x.periode == "vooruit"]
    s, sv = stats(a), stats(v)
    lo, sh = stats(a[a.richting == "long"]), stats(a[a.richting == "short"])
    lat = holds_c2(s, sv)
    return [(not lat, f"lat: 2026 {s['n']} tr · totaal {s['tot']:+.1f}R · gem. {s['m']:+.3f}R · t {s['t']:+.2f} · placebo "
                      f"{s['mp']:+.3f} · vooruit {sv['n']} tr {sv['m']:+.3f}R" + (" (< 30: aanwijzing)" if sv["n"] < 30 else "")),
            (not (s["zb3"] > 0), f"gem. zonder 3 beste 2026: {s['zb3']:+.3f}R"),
            (not (s["m"] > ctrl26), f"controlegroep 2026: {s['m']:+.3f}R tegenover {ctrl26:+.3f}R"),
            (not (lo["m"] >= 0 and sh["m"] >= 0), f"long {lo['n']} tr {lo['m']:+.3f}R · short {sh['n']} tr {sh['m']:+.3f}R")]


# ---------------------------------------------------------------- handcontrole (eigen code, los van katsu.ronde7)
def _mirror(b, d):
    if d > 0:
        return b
    return pd.DataFrame({"open": -b.open, "high": -b.low, "low": -b.high, "close": -b.close, "spread": b.spread})


def _own_sp(row, t, ins):
    sp = max(row.spread * ins.point, ins.min_spread); mm = t.hour * 60 + t.minute
    if ins.rollover_min_spread > 0 and (mm >= 23 * 60 + 55 or mm < 90):
        sp = max(2 * sp, ins.rollover_min_spread)
    return sp


def _own_atr(b, k, n=14):
    trs = [max(b.high.iat[j] - b.low.iat[j], abs(b.high.iat[j] - b.close.iat[j - 1]), abs(b.low.iat[j] - b.close.iat[j - 1]))
           for j in range(k - n + 1, k + 1)]
    return sum(trs) / n


def _own_swing(H, L, i, kind):
    if i < 2 or i + 2 >= len(H):
        return False
    if kind == "high":
        return H[i] > H[i - 1] and H[i] > H[i - 2] and H[i] >= H[i + 1] and H[i] >= H[i + 2]
    return L[i] < L[i - 1] and L[i] < L[i - 2] and L[i] <= L[i + 1] and L[i] <= L[i + 2]


def handcheck(spec, C: Pair, df, n=10, seed=7):
    b, ins = C.bars, C.ins
    rng = np.random.default_rng(seed)
    ok, lines = 0, []
    for i in rng.choice(len(df), min(n, len(df)), replace=False):
        r = df.iloc[i]; d = 1 if r.richting == "long" else -1
        mb = _mirror(b, d)                                       # long-logica op gespiegelde prijzen
        s, f = int(r.sig_i), d * r.limit
        sig_ok = True
        if spec in ("7.1", "7.2"):
            c3 = int(r._c3)
            sig_ok &= mb.low.iat[c3] > mb.high.iat[c3 - 2] and s == c3
            fb, ft = mb.high.iat[c3 - 2], mb.low.iat[c3]
        if spec == "7.1":
            hb = mb.groupby(mb.index.floor("h")).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
            k = hb.index.get_loc(pd.Timestamp(r._h1_c3))
            sig_ok &= hb.low.iat[k] > hb.high.iat[k - 2]
            ob = next(j for j in (k - 1, k - 2, k - 3, k - 4, k - 5) if hb.close.iat[j] < hb.open.iat[j])
            sig_ok &= hb.index[ob] == pd.Timestamp(r._ob_t)
            olo, ohi = hb.low.iat[ob], hb.high.iat[ob]
            known = hb.index[k] + pd.Timedelta("1h")
            sig_ok &= b.index[c3] >= known
            later = hb.iloc[k + 1:][hb.index[k + 1:] + pd.Timedelta("1h") <= b.index[c3] + pd.Timedelta("15min")]
            sig_ok &= len(later) <= 24 and not (later.close < olo).any()
            sig_ok &= abs(min(ft, ohi) - f) < 1e-9 and min(ft, ohi) > max(fb, olo)
        if spec == "7.2":
            hb = mb.groupby(mb.index.floor("4h")).agg({"open": "first", "high": "max", "low": "min", "close": "last"})
            H, L, Cc = hb.high.to_numpy(), hb.low.to_numpy(), hb.close.to_numpy()
            T = b.index[s] + pd.Timedelta("15min")
            kmax = int(np.searchsorted((hb.index + pd.Timedelta("4h")).values, T.to_datetime64(), side="right")) - 1
            ph = max(p for p in range(kmax - 1) if _own_swing(H, L, p, "high") and p + 2 <= kmax)
            pl = max(p for p in range(kmax - 1) if _own_swing(H, L, p, "low") and p + 2 <= kmax)
            rh, rl = H[ph], L[pl]
            sig_ok &= abs(rh - d * r._RH) < 1e-9 and abs(rl - d * r._RL) < 1e-9
            sig_ok &= not (Cc[ph + 2:kmax + 1] > rh).any() and not (Cc[pl + 2:kmax + 1] < rl).any()
            mid = (fb + ft) / 2
            sig_ok &= rl < mid < (rh + rl) / 2 and abs(mid - f) < 1e-9
        if spec == "7.3":
            H, L, O, Cc = (mb[k].to_numpy() for k in ("high", "low", "open", "close"))
            t, brk, lo_i, hi_i, c3 = int(r._sweep), int(r._brk), int(r._slo), int(r._sh), int(r._c3)
            sig_ok &= _own_swing(H, L, lo_i, "low") and _own_swing(H, L, hi_i, "high") and lo_i < hi_i < t - 2
            sig_ok &= L[t] < L[lo_i] and not (L[hi_i + 3:t] < L[lo_i]).any()
            sig_ok &= Cc[brk] > H[hi_i] and brk - t <= 12 and not (Cc[t + 1:brk] > H[hi_i]).any()
            br = next(j for j in (hi_i, hi_i - 1, hi_i - 2) if Cc[j] > O[j])
            sig_ok &= L[c3] > H[c3 - 2] and t <= c3 <= brk + 2
            top = min(L[c3], H[br]); sig_ok &= top > max(H[c3 - 2], L[br]) and abs(top - f) < 1e-9
            sig_ok &= abs(L[t:s + 1].min() - d * r.anchor) < 1e-9
        # uitvoering: eerste candle vanaf s+1 (buiten 16–18 u NY) waarop de limiet geraakt wordt
        e = s + 1; j = e; fill_ok = False
        while j < min(e + 16, len(b)):
            t_ = b.index[j]; row = b.iloc[j]; sp = _own_sp(row, t_, ins)
            if not (t_.hour >= 23 or t_.hour < 1):
                if (d > 0 and row.low + sp <= r.limit) or (d < 0 and row.high >= r.limit):
                    fill_ok = str(t_) == r.fill_time; break
            j += 1
        row = b.iloc[j]; sp = _own_sp(row, b.index[j], ins)
        fill = min(r.limit, row.open + sp) if d > 0 else max(r.limit, row.open)
        a = _own_atr(b, s)
        sl = r.anchor - d * (sp + 0.1 * a); risk = d * (fill - sl)
        msl = min_sl(C.m, r.A)
        if risk < msl:
            sl = fill - d * msl; risk = msl
        sl = round(round(sl / ins.tick) * ins.tick, 10)
        risk = d * (fill - sl)
        tp = fill + d * 1.5 * risk
        if isinstance(r.tp_cap, float) and np.isfinite(r.tp_cap) and d * (r.tp_cap - tp) < 0:
            tp = r.tp_cap
        tp = round(round(tp / ins.tick) * ins.tick, 10)
        same = bool(sig_ok and fill_ok and abs(fill - r.fill_px) < 1e-9 and abs(sl - r.sl_px) < 1e-6 and abs(tp - r.tp_px) < 1e-6)
        ok += same
        lines.append(f"| {C.m} | {r.richting} | {r.sig_time} | {r.fill_time} @ {r.fill_px:.5g} | {r.sl_px:.5g} | {r.tp_px:.5g} | "
                     f"{r.exit_time} · {r.reden} | {r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return ok, lines


# ---------------------------------------------------------------- rapport
def report(spec, base, ctrl, sp15, cnts, Cs, T1, edges):
    from scripts.trade_rapport import section, standard
    feats = FEATS[spec]
    c26 = stats(ctrl[ctrl.periode == "2026"])["m"]
    last = pd.to_datetime(base.fill_time).max()
    L = [f"# KATSU ronde 7 · spec {spec}: {NAME[spec]} · lus C", "",
         f"Volgens `docs/spec_ronde7.md` (gemeenschappelijk deel + {spec}) en `docs/onderzoek_werkwijze.md` v2. EURUSD, GBPUSD, "
         f"XAUUSD, zelfde regels. KATSU-motor op M15 (SL eerst), spread met minimum en rollover-verbreding, commissie, "
         f"slippage, swap met driedubbele woensdag. Vooruit-periode 10 okt – {last:%d-%m-%Y}. R na kosten.", "",
         "## 1. Basis zonder filters (alle pairs samen)", ""] + HEAD + full_rows(base)
    L += ["", "### Long en short apart", "", "| been | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|"]
    for sd in ("long", "short"):
        L.append(f"| {sd} | " + " | ".join(cell(base[(base.richting == sd) & (base.periode == p)]) for p in PER) + " |")
    L += ["", "### Per pair", "", "| pair | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|"]
    for m in PAIRS:
        L.append(f"| {m} | " + " | ".join(cell(base[(base.markt == m) & (base.periode == p)]) for p in PER) + " |")
    L += ["", "### Per pair en richting (2026)", "", "| pair | long | short |", "|---|---|---|"]
    for m in PAIRS:
        L.append(f"| {m} | " + " | ".join(cell(base[(base.markt == m) & (base.richting == sd) & (base.periode == "2026")])
                                          for sd in ("long", "short")) + " |")
    L += ["", "Per cel: trades · gem. R · totaal R. \\* onder 30 trades: alleen een aanwijzing.", ""]
    vb = (base.verbreed == "ja")
    L += [f"**SL verbreed tot het minimum:** {vb.mean():.0%} van de trades (" +
          ", ".join(f"{m} {vb[base.markt == m].mean():.0%}" for m in PAIRS) + "). Uitstap: " +
          ", ".join(f"{k} {v}" for k, v in base.reden.value_counts().items()) +
          f". Gem. looptijd {((base.exit - base.fill) / 60).mean():.1f} u.", ""]
    tot = {k: sum(c[k] for m, c in cnts.items() if "controle" not in m) for k in next(iter(cnts.values()))}
    L += ["**Wat er met de signalen gebeurde (2025–nu, alle pairs):** " + ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in tot.items()
                                                                                  if v) + ".", ""]
    L += ["## 2. Controlegroep", "", f"{CTRL[spec]}.", ""] + HEAD + full_rows(ctrl)
    L += ["", "| pair | 2025 | 2026 | vooruit |", "|---|---|---|---|"]
    for m in PAIRS:
        L.append(f"| {m} | " + " | ".join(cell(ctrl[(ctrl.markt == m) & (ctrl.periode == p)]) for p in PER) + " |")
    b26 = stats(base[base.periode == "2026"])["m"]
    L += ["", f"2026: spec {b26:+.3f}R per trade tegenover controlegroep {c26:+.3f}R → "
          f"{'de bouwsteen voegt iets toe' if b26 > c26 else 'de bouwsteen voegt niets toe'} (verschil {b26 - c26:+.3f}R).", ""]
    ov = base.test1 == "ja"
    L += ["## 3. Overlap met Test #1 (zelfde pair en richting, instap binnen 4 uur)", "",
          "| periode | trades | waarvan samen met Test #1 | resultaat overlap | resultaat zonder overlap |", "|---|---|---|---|---|"]
    for p in PER:
        x = base[base.periode == p]
        L.append(f"| {p} | {len(x)} | {int((x.test1 == 'ja').sum())} | {cell(x[x.test1 == 'ja'])} | {cell(x[x.test1 == 'nee'])} |")
    L += ["", "## 4. Varianten (alle pairs, zonder filters)", "", "| variant | 2025 | 2026 | vooruit |", "|---|---|---|---|",
          "| basis | " + " | ".join(cell(base[base.periode == p]) for p in PER) + " |",
          "| 1,5× spread | " + " | ".join(cell(sp15[sp15.periode == p]) for p in PER) + " |",
          "| zonder Test #1-overlap | " + " | ".join(cell(base[(base.periode == p) & ~ov]) for p in PER) + " |", ""]
    tab, oordeel, det = run_c(base, feats)
    L += ["## 5. Lus C: zoeken op 2025 → meten op 2026 en vooruit", "",
          "Kenmerken: " + "; ".join(LABEL[f] for f in feats) + " + pair. Getallen in 3 groepen volgens de tertielen van 2025 "
          "(zoals pandas.qcut: ≤ grens 1 · tot en met grens 2 · erboven): " +
          "; ".join(f"{f} {e[0]:.2f} / {e[1]:.2f}" for f, e in edges.items()) + ".", ""] + tab
    refs = {"basis (geen filters)": refute(base, c26)}
    for dc in det:
        y = apply(base, dc["sel"])
        refs[f"lus C {dc['minn']}+"] = refute(y, c26)
        L += ["", f"Filters {dc['minn']}+ per pair (gekozen op 2025, alle pairs samen):", "",
              "| pair | 2025 | 2026 | vooruit |", "|---|---|---|---|"]
        for m in PAIRS:
            L.append(f"| {m} | " + " | ".join(cell(y[(y.markt == m) & (y.periode == p)]) for p in PER) + " |")
        L += ["", "| been | 2025 | 2026 | vooruit |", "|---|---|---|---|"]
        for sd in ("long", "short"):
            L.append(f"| {sd} | " + " | ".join(cell(y[(y.richting == sd) & (y.periode == p)]) for p in PER) + " |")
    for dc in det:
        if not dc["ok"] or len(dc["sel"]) < 2:
            continue
        L += ["", f"### Robuustheid {dc['minn']}+: telkens één filter weglaten (achteraf, alleen ter info)", "",
              "| zonder filter | 2025 | 2026 | vooruit |", "|---|---|---|---|"]
        for k in dc["sel"]:
            y = apply(base, {f: v for f, v in dc["sel"].items() if f != k})
            L.append(f"| {LABEL.get(k, k)} | " + " | ".join(cell(y[y.periode == p]) for p in PER) + " |")
    L += ["", "## 6. Weerlegging (2026)", ""]
    cand = {}
    for lab, rr in refs.items():
        L += [f"**{lab}**", ""] + [f"- {'✗ weerlegd' if w else '✓'} — {t}" for w, t in rr] + [""]
        cand[lab] = not any(w for w, _ in rr)
    n25 = int((base.periode == "2025").sum())
    ok100 = cand.get("lus C 100+", False) or (cand["basis (geen filters)"] and n25 >= 100)
    ok50 = cand.get("lus C 50+", False) or (cand["basis (geen filters)"] and n25 >= 50)
    final = "REGIME-KANDIDAAT" if ok100 else "REGIME-KANDIDAAT (zwakker)" if ok50 else "stoppen"
    hc_ok, hc_lines = 0, []
    for m in PAIRS:
        x = base[(base.markt == m) & base.periode.isin(["2025", "2026", "vooruit"])]
        if len(x):
            o_, l_ = handcheck(spec, Cs[m], x, n=4 if m != "XAUUSD" else 2)
            hc_ok += o_; hc_lines += l_
    L += ["## 7. Handcontrole", "", f"{hc_ok}/{len(hc_lines)} trades apart nagerekend met eigen code (eigen H1/H4 via "
          "groupby, eigen swings, FVG, OB/range/breaker, eerste vulcandle buiten de rollover, vulprijs, SL met minimum, TP): "
          "gelijk.", "", "| pair | richting | signaal | instap | SL | TP | uitstap | R | zelfde |",
          "|---|---|---|---|---|---|---|---|---|"] + hc_lines
    L += ["", f"## Oordeel: **{final.upper()}**", ""]
    # trade-uitsplitsing (werkwijze §6)
    sb = standard(base.reset_index(drop=True))
    sec, _ = section(f"Trade-uitsplitsing {spec} · {NAME[spec]}", "alle pairs, basis zonder filters", sb, feats + ["test1"])
    L += ["---", ""] + sec
    return L, final, {"hc": (hc_ok, len(hc_lines)), "refs": refs, "det": det}


def main(m15_dir, data_dir, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    od = Path(data_dir) / "ronde7"; od.mkdir(exist_ok=True)
    Cs = {m: Pair(pd.read_pickle(Path(m15_dir) / f"{m}_M15_tot_nu.pkl").loc[B0:], m) for m in PAIRS}
    T1 = t1_trades(data_dir)
    summary = []
    for k, spec in enumerate(("7.1", "7.2", "7.3")):
        rng = np.random.default_rng(SEED + k)
        base, ctrl, sp15, cnts = run_spec(spec, Cs, rng)
        base = mark_t1(base, T1); ctrl = mark_t1(ctrl, T1)
        raw = base.copy()
        base, edges = bin_feats(base, spec)
        ctrl, _ = bin_feats(ctrl, spec, edges)
        L, final, info = report(spec, base, ctrl, sp15, cnts, Cs, T1, edges)
        (out / f"KATSU_ronde7_{spec}.md").write_text("\n".join(L), encoding="utf-8")
        raw.to_csv(od / f"{spec}_trades_ruw.csv", index=False)        # kenmerken als getal
        base.to_csv(od / f"{spec}_trades.csv", index=False)           # kenmerken in groepen (zoals in lus C)
        ctrl.to_csv(od / f"{spec}_controle.csv", index=False)
        s26, sv = stats(base[base.periode == "2026"]), stats(base[base.periode == "vooruit"])
        summary.append((spec, final, s26, sv, stats(ctrl[ctrl.periode == "2026"]), info["hc"]))
        print(spec, final, f"2026 {s26['n']} {s26['m']:+.3f} t {s26['t']:+.2f} · vooruit {sv['n']} {sv['m']:+.3f} · hc {info['hc']}")
    return summary


if __name__ == "__main__":
    main(*sys.argv[1:4])
