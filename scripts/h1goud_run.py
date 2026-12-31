"""
Parabolic SAR 0,01/0,1 (docs/spec_psar_v0.1.md) en CCI-momentum 20/±100 (docs/spec_cci_v0.1.md) op H1, lus C.
XAUUSD = hoofdtest (zoektocht); EURUSD en GBPUSD met dezelfde regels alleen voor de tabel per pair.

Gebruik: python -m scripts.h1goud_run <map met *_M15_tot_nu.pkl> <katsu-data map> <uitmap>
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from katsu.execution import M1
from katsu.h1strat import OHLC, atr_simple, cci, h1, leg, psar
from katsu.zoek import apply, max_dd, period_of, run_c, stats
from scripts.dashboard_build import INS
from scripts.verken2_build import T0

PAIRS = ("XAUUSD", "EURUSD", "GBPUSD")
B0, S0 = "2024-06-01", pd.Timestamp("2025-01-01")
D31 = pd.Timestamp("2026-10-31")
SEED = 20261231
F_PSAR = ["richting", "afstand_sar", "vorige_trend", "vorige_trade", "ema200", "atr_ratio", "rend20", "uur_flip", "afstand_gisteren"]
F_CCI = ["richting", "helling", "vorige_swing", "afstand_sma", "bars_sinds", "vorige_trade", "ema200", "atr_ratio", "uur_signaal"]


def minutes(t):
    return int((pd.Timestamp(t) - T0).total_seconds() // 60)


def bins(x, edges, labels):
    if x is None or not np.isfinite(x):
        return "onbekend"
    return labels[int(np.searchsorted(edges, x, side="right"))]


class Ctx:
    """Alles wat per pair één keer berekend wordt."""

    def __init__(self, bars, m):
        self.m, self.ins = m, INS[m]
        self.bars = bars
        self.d = M1(bars, self.ins)
        self.hb, self.k = h1(bars)
        hb = self.hb
        self.h, self.l, self.c = (hb[x].to_numpy(float) for x in ("high", "low", "close"))
        self.atr_h1 = atr_simple(self.h, self.l, self.c, 14)
        self.ema200 = pd.Series(self.c).ewm(span=200, adjust=False).mean().to_numpy()
        self.sma20 = pd.Series(self.c).rolling(20).mean().to_numpy()
        g = bars.groupby(bars.index.normalize())
        d1 = pd.DataFrame({"high": g.high.max(), "low": g.low.min(), "close": g.close.last()})
        self.d1 = d1
        pc = d1.close.shift()
        tr = pd.concat([d1.high - d1.low, (d1.high - pc).abs(), (d1.low - pc).abs()], axis=1).max(axis=1)
        self.atr_d1 = tr.rolling(14).mean()
        self.atr_d1_100 = self.atr_d1.rolling(100, min_periods=60).mean()
        self.d1_days = d1.index.values

    def daily(self, t_bar):
        """ATR D1, ATR-verhouding, rendement 20 d, high/low gisteren — alleen afgesloten dagen vóór de candle."""
        day = self.hb.index[t_bar].normalize()
        i = int(np.searchsorted(self.d1_days, day.to_datetime64(), side="left")) - 1
        if i < 21:
            return np.nan, np.nan, np.nan, np.nan, np.nan
        A = self.atr_d1.iat[i]
        return (A, A / self.atr_d1_100.iat[i] if np.isfinite(self.atr_d1_100.iat[i]) else np.nan,
                (self.d1.close.iat[i] - self.d1.close.iat[i - 20]) / A, self.d1.high.iat[i], self.d1.low.iat[i])

    def ny_hour(self, t_bar):
        return (self.hb.index[t_bar] + pd.Timedelta(hours=1) - pd.Timedelta(hours=7)).hour      # sluiting van de candle


def uur_bin(h):
    return "18–01 NY" if (h >= 18 or h < 2) else ("02–07 NY" if h < 8 else ("08–11 NY" if h < 12 else "12–17 NY"))


def rec_base(C, k0, k_exit, long, t, sig_bar, extra):
    idx = C.bars.index
    return {"markt": C.m, "richting": "long" if long else "short", "fill_time": str(idx[k0]), "exit_time": str(idx[k_exit]),
            "fill": minutes(idx[k0]), "exit": minutes(idx[k_exit]), "fill_px": t["fill"], "exit_px": t["exit"],
            "r_unit": extra.pop("_ru"), "reden": t["reden"], "r": round(t["r"], 5), "swap_r": round(t["swap_r"], 5),
            "sig_bar": str(C.hb.index[sig_bar]), **extra}


# ------------------------------------------------------------------ PSAR
def run_psar(C, afmax=0.1, mode="close", spread_mult=1.0):
    h, l, c, k = C.h, C.l, C.c, C.k
    n = len(c)
    buf = None
    if mode == "touch":
        buf = C.d.sp[k] + 0.1 * np.r_[np.nan, C.atr_h1[:-1]]
        buf = np.nan_to_num(buf, nan=np.inf)                    # geen ATR: geen omkeer
    sar, trend, flip = psar(h, l, c, 0.01, 0.01, afmax, mode=mode, buf=buf)
    flips = np.nonzero(flip)[0]
    out, prev_r, prev_len = [], None, None
    for a, b in zip(flips[:-1], flips[1:]):
        long = trend[a] == 1
        if mode == "close":
            if b + 1 >= n:
                break
            e, x = a + 1, b + 1
            k0, k1 = int(k[e]), int(k[x])
            fill = C.d.o[k0] + C.d.sp[k0] * spread_mult + C.ins.slip if long else C.d.o[k0] - C.ins.slip
            sar_e = sar[e]
            ent = exi = None
        else:
            k0, p0 = touch_exec(C, a, long_before=not long, level=sar[a] + (buf[a] if long else -buf[a]))
            k1, p1 = touch_exec(C, b, long_before=long, level=sar[b] + (-buf[b] if long else buf[b]))
            fill, ent, exi, e = p0, p0, p1, a
            sar_e = sar[a + 1] if a + 1 < n else np.nan
        A, ar, r20, yh, yl = C.daily(a)
        if not np.isfinite(A) or not np.isfinite(sar_e):
            prev_len = b - a
            continue
        ru = max(abs(fill - sar_e), 0.1 * A)
        t = leg(C.d, C.ins, k0, k1, long, ru, spread_mult=spread_mult, entry_px=ent, exit_px=exi)
        ah = C.atr_h1[a]
        dist_y = ((yh - fill) if long else (fill - yl)) / A
        ex = {"_ru": ru, "duur_h1": int(b - a),
              "afstand_sar": bins(abs(fill - sar_e) / ah if ah > 0 else np.nan, [1, 2, 4], ["<1", "1–2", "2–4", ">4"]),
              "vorige_trend": bins(prev_len, [10, 30, 80], ["<10", "10–30", "30–80", ">80"]) if prev_len is not None else "onbekend",
              "vorige_trade": "geen" if prev_r is None else ("winst" if prev_r > 0 else "verlies"),
              "ema200": "boven" if c[a] > C.ema200[a] else "onder",
              "atr_ratio": bins(ar, [0.8, 1.2], ["<0,8", "0,8–1,2", ">1,2"]),
              "rend20": bins(r20, [-2, 0, 2], ["<−2", "−2–0", "0–2", ">2"]),
              "uur_flip": uur_bin(C.ny_hour(a)),
              "afstand_gisteren": bins(dist_y, [0, 0.5], ["voorbij", "0–0,5", ">0,5"])}
        out.append(rec_base(C, k0, t["k_exit"], long, t, a, ex))
        prev_r, prev_len = t["r"], b - a
    return out


def touch_exec(C, t_bar, long_before, level):
    """Intrabar-omkeer binnen H1-candle t_bar op `level`: eerste M15-candle die het raakt. Long sluiten = verkopen op
    de BID (level − slip, of de open bij een sprong); short sluiten = kopen op de ASK. De nieuwe positie opent op
    dezelfde prijs."""
    d, ins = C.d, C.ins
    a = int(C.k[t_bar]); z = int(C.k[t_bar + 1]) if t_bar + 1 < len(C.k) else len(d.o)
    for j in range(a, z):
        if long_before and d.lo[j] <= level:
            return j, (min(d.o[j], level) if j > a or d.o[j] <= level else level) - ins.slip
        if not long_before and d.h[j] + d.sp[j] >= level:
            o = d.o[j] + d.sp[j]
            return j, (max(o, level)) + ins.slip
    return z - 1, level - ins.slip if long_before else level + ins.slip


# ------------------------------------------------------------------ CCI
def run_cci(C, sl=False, spread_mult=1.0):
    h, l, c, k = C.h, C.l, C.c, C.k
    cc = cci(h, l, c, 20)
    n = len(c)
    out, prev_r, last_sig = [], None, None
    pos = None            # (long, e_bar, k0, ru, sig_bar, extra)
    t = 21
    swing_lo = swing_hi = np.nan
    while t < n - 1:
        if np.isfinite(cc[t]) and np.isfinite(cc[t - 1]):
            if cc[t] < 0:
                swing_lo = np.nanmin([swing_lo, cc[t]]) if cc[t - 1] < 0 else cc[t]
            else:
                swing_hi = np.nanmax([swing_hi, cc[t]]) if cc[t - 1] >= 0 else cc[t]
        if pos is not None:
            long, e, k0, ru, sb, ex, slpx = pos
            exit_now = (cc[t - 1] > 0 >= cc[t]) if long else (cc[t - 1] < 0 <= cc[t])
            # SL-variant: tussentijds gestopt?
            if slpx is not None:
                tr = leg(C.d, C.ins, k0, int(k[t + 1]), long, ru, sl=slpx, spread_mult=spread_mult)
                if tr["reden"] == "SL":
                    out.append(rec_base(C, k0, tr["k_exit"], long, tr, sb, dict(ex)))
                    prev_r, pos = tr["r"], None
                    t += 1
                    continue
            if exit_now:
                tr = leg(C.d, C.ins, k0, int(k[t + 1]), long, ru, sl=slpx, spread_mult=spread_mult)
                out.append(rec_base(C, k0, tr["k_exit"], long, tr, sb, dict(ex)))
                prev_r, pos = tr["r"], None
                rev = (cc[t] < -100 <= cc[t - 1]) if long else (cc[t] > 100 >= cc[t - 1])
                if rev:
                    pos = open_cci(C, t, not long, cc, prev_r, last_sig, swing_lo, swing_hi, sl, spread_mult)
                    last_sig = t
            t += 1
            continue
        lsig = cc[t - 1] <= 100 < cc[t]
        ssig = cc[t - 1] >= -100 > cc[t]
        if lsig or ssig:
            pos = open_cci(C, t, lsig, cc, prev_r, last_sig, swing_lo, swing_hi, sl, spread_mult)
            last_sig = t
        t += 1
    return out


def open_cci(C, t, long, cc, prev_r, last_sig, swing_lo, swing_hi, sl, spread_mult):
    A, ar, *_ = C.daily(t)
    ru = 2 * C.atr_h1[t]
    if not np.isfinite(A) or not np.isfinite(ru) or ru < 0.1 * A:
        return None                                                  # minimum-R: overslaan
    k0 = int(C.k[t + 1])
    fill = C.d.o[k0] + C.d.sp[k0] * spread_mult + C.ins.slip if long else C.d.o[k0] - C.ins.slip
    slpx = (fill - ru if long else fill + ru) if sl else None
    ah = C.atr_h1[t]
    ex = {"_ru": ru,
          "helling": bins((cc[t] - cc[t - 1]) * (1 if long else -1), [50, 100], ["<50", "50–100", ">100"]),
          "vorige_swing": bins(-swing_lo if long else swing_hi, [100, 200], ["<100", "100–200", ">200"]),
          "afstand_sma": bins(abs(C.c[t] - C.sma20[t]) / ah if ah > 0 else np.nan, [0.5, 1], ["<0,5", "0,5–1", ">1"]),
          "bars_sinds": "eerste" if last_sig is None else bins(t - last_sig, [10, 30], ["<10", "10–30", ">30"]),
          "vorige_trade": "geen" if prev_r is None else ("winst" if prev_r > 0 else "verlies"),
          "ema200": "boven" if C.c[t] > C.ema200[t] else "onder",
          "atr_ratio": bins(ar, [0.8, 1.2], ["<0,8", "0,8–1,2", ">1,2"]),
          "uur_signaal": uur_bin(C.ny_hour(t))}
    return (long, t + 1, k0, ru, t, ex, slpx)


# ------------------------------------------------------------------ placebo, periodes, rapport
def add_placebo(C, df, rng, rule):
    """Per trade: zelfde richting en houdduur (in H1-candles), instap op een willekeurige H1-open in dezelfde periode.
    R: zelfde aantal ATR(14) H1 als de echte trade."""
    hidx = C.hb.index
    per = period_of(df.fill_time).to_numpy()
    hper = np.full(len(hidx), "", dtype=object)
    ok = hidx >= S0
    hper[ok] = period_of(pd.Series(hidx[ok].astype(str))).to_numpy()
    df = df.reset_index(drop=True)
    rps = []
    for i, r in enumerate(df.itertuples()):
        e = int(np.searchsorted(hidx.values, pd.Timestamp(r.fill_time).floor("1h").to_datetime64()))
        dur = int(np.searchsorted(hidx.values, pd.Timestamp(r.exit_time).floor("1h").to_datetime64())) - e
        dur = max(dur, 1)
        cand = np.nonzero((hper == per[i]) & (np.arange(len(hidx)) + dur < len(hidx)))[0]
        cand = cand[np.abs(cand - e) > 24]
        if not len(cand) or not np.isfinite(C.atr_h1[e - 1]) or C.atr_h1[e - 1] <= 0:
            rps.append(None); continue
        j = int(cand[rng.integers(len(cand))])
        mult = r.r_unit / C.atr_h1[e - 1]
        ru = mult * C.atr_h1[j - 1] if np.isfinite(C.atr_h1[j - 1]) and C.atr_h1[j - 1] > 0 else r.r_unit
        t = leg(C.d, C.ins, int(C.k[j]), int(C.k[j + dur]), r.richting == "long", ru)
        rps.append(round(t["r"], 5))
    df["rp"] = rps
    return df


def periods(df):
    df = df[pd.to_datetime(df.fill_time) >= S0].copy()
    df["periode"] = period_of(df.fill_time).to_numpy()
    ft = pd.to_datetime(df.fill_time)
    df["sub"] = np.where(df.periode == "2026", np.where(ft < "2026-02-01", "2026 jan", "2026 feb–9 okt"),
                         np.where((df.periode == "vooruit") & (ft >= D31), "vanaf 31 okt", df.periode))
    return df


def row(x, label):
    s = stats(x)
    if not s["n"]:
        return f"| {label} | 0 | – | – | – | – | – | – | – |"
    return (f"| {label} | {s['n']} | {s['tot']:+.1f} | {s['m']:+.3f} | {(x.r > 0).mean():.0%} | {s['t']:+.2f} | "
            f"{s['mp']:+.3f} | {max_dd(x):.1f} | {s['zb3']:+.3f} |")


HDR = ["| periode | trades | totaal R | gem. R | winrate | t | placebo | max DD | gem. zonder 3 beste |",
       "|---|---|---|---|---|---|---|---|---|"]


def blocks(df):
    v31 = df[(df.periode == "vooruit") & (pd.to_datetime(df.fill_time) >= D31)]
    return [("2025", df[df.periode == "2025"]), ("2026 jan", df[df["sub"] == "2026 jan"]),
            ("2026 feb–9 okt", df[df["sub"] == "2026 feb–9 okt"]), ("2026 totaal (t/m 9 okt)", df[df.periode == "2026"]),
            ("vooruit vanaf 10 okt", df[df.periode == "vooruit"]), ("  waarvan vanaf 31 okt", v31)]


def pair_table(dfs):
    L = ["| pair | 2025: trades · gem. R · totaal R | 2026: trades · gem. R · totaal R | vooruit: trades · gem. R · totaal R |",
         "|---|---|---|---|"]
    for m, x in dfs.items():
        cells = []
        for p in ("2025", "2026", "vooruit"):
            y = x[x.periode == p]
            cells.append(f"{len(y)} · {y.r.mean():+.3f} · {y.r.sum():+.1f}" + (" *" if len(y) < 30 else "") if len(y) else "–")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    return L + ["", "\\* onder 30 trades: alleen een aanwijzing."]


def report(name, spec, base, variants, feats, refute, hc, out_md, extra_notes):
    G = base["XAUUSD"]
    last = pd.to_datetime(G.fill_time).max()
    L = [f"# {name} · lus C", "",
         f"Volgens `{spec}` en `docs/onderzoek_werkwijze.md` (v2). XAUUSD = hoofdtest; EURUSD/GBPUSD met dezelfde regels "
         f"alleen voor de tabel per pair. Vooruit-periode 10 okt – {last:%d-%m-%Y} (live-candles VPS); daarbinnen apart vanaf "
         "31 okt (na de bron). KATSU-prijsregels: spread (min, rollover-verbreding), commissie, slippage, swap met "
         "driedubbele woensdag.", "", "## 1. XAUUSD zonder filters (basis)", ""] + HDR
    L += [row(x, lab) for lab, x in blocks(G)]
    L += ["", "### Long en short apart (2025 · 2026)", "", "| been | 2025 | 2026 (t/m 9 okt) | vooruit |", "|---|---|---|---|"]
    for side in ("long", "short"):
        cells = []
        for p in ("2025", "2026", "vooruit"):
            s = stats(G[(G.richting == side) & (G.periode == p)])
            cells.append(f"{s['n']} · {s['m']:+.3f}R · {s['tot']:+.1f}" if s["n"] else "–")
        L.append(f"| {side} | " + " | ".join(cells) + " |")
    L += ["", "### Vooraf vastgelegde varianten (XAUUSD, zonder filters)", "",
          "| variant | 2025: trades · gem. R · totaal | 2026: trades · gem. R · totaal | vooruit: trades · gem. R |", "|---|---|---|---|"]
    for lab, x in variants.items():
        c = []
        for p in ("2025", "2026", "vooruit"):
            s = stats(x[x.periode == p])
            c.append(f"{s['n']} · {s['m']:+.3f} · {s['tot']:+.1f}" if s["n"] else "–")
        L.append(f"| {lab} | " + " | ".join(c) + " |")
    L += ["", "## 2. Per pair, zonder filters", ""] + pair_table(base)
    tab, oordeel, det = run_c(G, feats)
    L += ["", "## 3. Lus C op XAUUSD: zoeken op 2025 → meten op 2026", ""] + tab
    for dct in det:
        v31 = apply(G[(G.periode == "vooruit") & (pd.to_datetime(G.fill_time) >= D31)], dct["sel"])
        s31 = stats(v31)
        L += ["", f"**{dct['minn']}+:** vanaf 31 okt {s31['n']} trades · {s31['m']:+.3f}R" if s31["n"] else
              f"\n**{dct['minn']}+:** vanaf 31 okt geen trades", "",
              "Dezelfde filters op elk pair (informatie; gekozen op XAUUSD 2025):", ""]
        L += pair_table({m: apply(x, dct["sel"]) for m, x in base.items()})
    L += ["", "Lat (2026): totaal R > 0, gem. ≥ +0,05R, t ≥ 2, beter dan de placebo, vooruit niet negatief (< 30 trades = aanwijzing).",
          "", "## 4. Weerlegging (spec Bot 4, op 2026, zonder filters)", ""]
    L += [f"- {'✗ weerlegd' if bad else '✓'} — {txt}" for bad, txt in refute]
    L += ["", "## 5. Handcontrole", "", hc, ""] + extra_notes
    final = oordeel if not any(b for b, _ in refute) or oordeel == "stoppen" else oordeel + " (maar weerlegd op een punt hierboven)"
    L += ["", f"## Oordeel: **{final.upper()}**", ""]
    Path(out_md).write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))
    return oordeel


def handcheck_psar(C, df, n=10, seed=1):
    """Aparte SAR-berekening (lijsten, eigen opbouw van de H1-candles) en eigen prijsberekening."""
    b = C.bars
    hb = b.resample("1h").agg(OHLC).dropna()
    H, L_, Cl = list(hb.high), list(hb.low), list(hb.close)
    up = Cl[1] >= Cl[0]; s = L_[0] if up else H[0]; ep = H[1] if up else L_[1]; af = 0.01
    flips, sar = {}, [None, None]
    for t in range(2, len(Cl)):
        s += af * (ep - s)
        s = min(s, L_[t - 1], L_[t - 2]) if up else max(s, H[t - 1], H[t - 2])
        sar.append(s)
        if (up and Cl[t] < s) or ((not up) and Cl[t] > s):
            up = not up; s, ep, af = ep, (L_[t] if not up else H[t]), 0.01
            flips[hb.index[t]] = "long" if up else "short"
        elif up and H[t] > ep:
            ep, af = H[t], min(af + 0.01, 0.1)
        elif (not up) and L_[t] < ep:
            ep, af = L_[t], min(af + 0.01, 0.1)
    ins = C.ins
    rng = np.random.default_rng(seed)
    ok, lines = 0, []
    for i in rng.choice(len(df), n, replace=False):
        r = df.iloc[i]
        sig = pd.Timestamp(r.sig_bar)
        nxt_bar = lambda t: hb.index[hb.index.get_loc(t) + 1]          # volgende H1-candle die bestaat
        e_ts = nxt_bar(sig)
        row_ = b.loc[e_ts]
        sp = max(row_.spread * ins.point, ins.min_spread); mm = e_ts.hour * 60 + e_ts.minute
        if ins.rollover_min_spread > 0 and (mm >= 23 * 60 + 55 or mm < 90):
            sp = max(2 * sp, ins.rollover_min_spread)
        fill = row_.open + sp + ins.slip if r.richting == "long" else row_.open - ins.slip
        same = (flips.get(sig) == r.richting and str(e_ts) == r.fill_time and abs(fill - r.fill_px) < 1e-9)
        nxt = [t for t in flips if t > sig]
        same &= bool(nxt) and str(nxt_bar(nxt[0])) == r.exit_time
        ok += same
        lines.append(f"| {r.richting} | flip {sig} | {r.fill_time} @ {r.fill_px:.2f} | {r.exit_time} @ {r.exit_px:.2f} | "
                     f"{r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return (f"{ok}/10 trades: flip (aparte SAR-berekening), instaptijd, vulprijs en uitstaptijd gelijk.\n\n"
            "| richting | signaal | instap | uitstap | R | zelfde |\n|---|---|---|---|---|---|\n" + "\n".join(lines))


def handcheck_cci(C, df, n=10, seed=2):
    b = C.bars
    hb = b.resample("1h").agg(OHLC).dropna()
    tp = (hb.high + hb.low + hb.close) / 3
    sma = tp.rolling(20).mean()
    mad = tp.rolling(20).apply(lambda w: np.mean(np.abs(w - w.mean())), raw=True)
    cc = (tp - sma) / (0.015 * mad)
    ins = C.ins
    rng = np.random.default_rng(seed)
    ok, lines = 0, []
    for i in rng.choice(len(df), n, replace=False):
        r = df.iloc[i]
        sig = pd.Timestamp(r.sig_bar)
        j = hb.index.get_loc(sig)
        long = r.richting == "long"
        crossed = (cc.iat[j - 1] <= 100 < cc.iat[j]) if long else (cc.iat[j - 1] >= -100 > cc.iat[j])
        e_ts = hb.index[j + 1]
        jj = j + 1
        while not ((cc.iat[jj - 1] > 0 >= cc.iat[jj]) if long else (cc.iat[jj - 1] < 0 <= cc.iat[jj])):
            jj += 1
        x_ts = hb.index[jj + 1]
        row_ = b.loc[e_ts]
        sp = max(row_.spread * ins.point, ins.min_spread); mm = e_ts.hour * 60 + e_ts.minute
        if ins.rollover_min_spread > 0 and (mm >= 23 * 60 + 55 or mm < 90):
            sp = max(2 * sp, ins.rollover_min_spread)
        fill = row_.open + sp + ins.slip if long else row_.open - ins.slip
        same = crossed and str(e_ts) == r.fill_time and abs(fill - r.fill_px) < 1e-9 and str(x_ts) == r.exit_time
        ok += same
        lines.append(f"| {r.richting} | signaal {sig} (CCI {cc.iat[j - 1]:.0f} → {cc.iat[j]:.0f}) | {r.fill_time} @ {r.fill_px:.2f} | "
                     f"{r.exit_time} @ {r.exit_px:.2f} | {r.r:+.3f} | {'ja' if same else 'NEE'} |")
    return (f"{ok}/10 trades: CCI-kruising (aparte CCI met pandas), instaptijd, vulprijs en uitstaptijd (CCI terug door 0) gelijk.\n\n"
            "| richting | signaal | instap | uitstap | R | zelfde |\n|---|---|---|---|---|---|\n" + "\n".join(lines))


def main(m15_dir, data_dir, out_dir):
    out_dir = Path(out_dir); out_dir.mkdir(exist_ok=True, parents=True)
    rng = np.random.default_rng(SEED)
    ctx = {}
    for m in PAIRS:
        full = pd.read_pickle(Path(m15_dir) / f"{m}_M15_tot_nu.pkl")
        ctx[m] = Ctx(full[full.index >= B0], m)
    od = Path(data_dir) / "h1goud"; od.mkdir(exist_ok=True)

    # ---------- PSAR ----------
    base = {m: add_placebo(ctx[m], periods(pd.DataFrame(run_psar(ctx[m]))), rng, "psar") for m in PAIRS}
    G = base["XAUUSD"]
    var = {"basis 0,01/0,1 (flip op de close)": G,
           "1,5× spread": periods(pd.DataFrame(run_psar(ctx["XAUUSD"], spread_mult=1.5))),
           "intrabar-stop op SAR + buffer": periods(pd.DataFrame(run_psar(ctx["XAUUSD"], mode="touch"))),
           "buurinstelling 0,01/0,2": periods(pd.DataFrame(run_psar(ctx["XAUUSD"], afmax=0.2)))}
    for m, x in base.items():
        x.to_csv(od / f"psar_{m}.csv", index=False)
    g26 = G[G.periode == "2026"]
    s26, sj, sf = stats(g26), stats(G[G["sub"] == "2026 jan"]), stats(G[G["sub"] == "2026 feb–9 okt"])
    sh = stats(g26[g26.richting == "short"])
    v15 = var["1,5× spread"]; vb = var["buurinstelling 0,01/0,2"]
    s31 = stats(G[G["sub"] == "vanaf 31 okt"])
    refute = [(s26["m"] <= 0, f"netto 2026 {s26['m']:+.3f}R per trade (totaal {s26['tot']:+.1f}R)"),
              (sh["m"] <= 0 and s26["m"] <= s26["mp"], f"shorts 2026 {sh['m']:+.3f}R; totaal {s26['m']:+.3f} vs placebo {s26['mp']:+.3f}R"),
              (sj["tot"] > 0 and sf["tot"] <= 0, f"jan 2026 {sj['tot']:+.1f}R · feb–9 okt {sf['tot']:+.1f}R"),
              (stats(v15[v15.periode == "2026"])["m"] <= 0, f"1,5× spread 2026 {stats(v15[v15.periode == '2026'])['m']:+.3f}R"),
              (stats(vb[vb.periode == "2026"])["m"] <= -0.05, f"buurinstelling 0,01/0,2 in 2026 {stats(vb[vb.periode == '2026'])['m']:+.3f}R"),
              (s31["n"] > 0 and s31["m"] < 0, f"vanaf 31 okt {s31['n']} trades · {s31['m']:+.3f}R")]
    hc = handcheck_psar(ctx["XAUUSD"], G[G.periode.isin(["2025", "2026"])])
    notes = [f"Gem. houdduur {G.duur_h1.mean():.0f} H1-candles · gem. swap {G.swap_r.mean():.3f}R per trade · "
             f"R-minimum (0,1 × ATR D1) toegepast op {(G.r_unit > 0).sum() and (np.isclose(G.r_unit, G.r_unit.min())).sum()} trade(s)."]
    o1 = report("Parabolic SAR 0,01/0,1 XAUUSD H1 v0.1", "docs/spec_psar_v0.1.md", base, var, F_PSAR, refute, hc,
                out_dir / "KATSU_psar_resultaat.md", notes)

    # ---------- CCI ----------
    base = {m: add_placebo(ctx[m], periods(pd.DataFrame(run_cci(ctx[m]))), rng, "cci") for m in PAIRS}
    G = base["XAUUSD"]
    var = {"basis (geen SL)": G,
           "1,5× spread": periods(pd.DataFrame(run_cci(ctx["XAUUSD"], spread_mult=1.5))),
           "SL 2 × ATR H1": periods(pd.DataFrame(run_cci(ctx["XAUUSD"], sl=True)))}
    for m, x in base.items():
        x.to_csv(od / f"cci_{m}.csv", index=False)
    g26 = G[G.periode == "2026"]
    s26, sj, sf = stats(g26), stats(G[G["sub"] == "2026 jan"]), stats(G[G["sub"] == "2026 feb–9 okt"])
    sh = stats(g26[g26.richting == "short"])
    v15 = var["1,5× spread"]
    s31 = stats(G[G["sub"] == "vanaf 31 okt"])
    refute = [(s26["m"] < 0.1, f"netto 2026 {s26['m']:+.3f}R per trade (spec: weerlegd onder +0,1R)"),
              (sh["m"] <= 0 and s26["m"] <= s26["mp"], f"shorts 2026 {sh['m']:+.3f}R; totaal {s26['m']:+.3f} vs placebo {s26['mp']:+.3f}R"),
              (sj["tot"] > 0 and sf["tot"] <= 0, f"jan 2026 {sj['tot']:+.1f}R · feb–9 okt {sf['tot']:+.1f}R"),
              (stats(v15[v15.periode == "2026"])["m"] <= 0, f"1,5× spread 2026 {stats(v15[v15.periode == '2026'])['m']:+.3f}R"),
              (s31["n"] > 0 and s31["m"] < 0, f"vanaf 31 okt {s31['n']} trades · {s31['m']:+.3f}R")]
    hc = handcheck_cci(ctx["XAUUSD"], G[G.periode.isin(["2025", "2026"])])
    notes = [f"Gem. houdduur {(G.exit - G.fill).mean() / 60:.0f} uur · gem. swap {G.swap_r.mean():.3f}R per trade."]
    o2 = report("CCI-momentum 20 / ±100 XAUUSD H1 v0.1", "docs/spec_cci_v0.1.md", base, var, F_CCI, refute, hc,
                out_dir / "KATSU_cci_resultaat.md", notes)
    print("OORDELEN:", o1, "|", o2)


if __name__ == "__main__":
    main(*sys.argv[1:4])
