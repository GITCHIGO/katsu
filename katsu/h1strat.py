"""
H1-strategieën op goud (docs/spec_psar_v0.1.md, docs/spec_cci_v0.1.md): Parabolic SAR (stop-and-reverse) en
CCI-momentum. Alleen onderzoek; raakt KATSU Live niet.

H1-candles worden uit M15 opgebouwd (servertijd). Uitvoering op de M15-data met KATSU's prijsregels
(BID-data, ASK = BID + spread met minimum en rollover-verbreding; katsu.execution.M1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from katsu.execution import M1, Instrument

OHLC = {"open": "first", "high": "max", "low": "min", "close": "last"}


def h1(bars: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """H1-candles en per H1-candle de index van de eerste M15-candle ervan in `bars`."""
    hb = bars[["open", "high", "low", "close"]].resample("1h", label="left", closed="left").agg(OHLC).dropna(subset=["open"])
    k = np.searchsorted(bars.index.values, hb.index.values, side="left")
    return hb, k


def atr_simple(h, l, c, n=14) -> np.ndarray:
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    return pd.Series(tr).rolling(n).mean().to_numpy()


def psar(h, l, c, af0=0.01, step=0.01, afmax=0.1, mode="close", buf=None):
    """
    Parabolic SAR (Wilder). sar[t] = SAR-waarde voor candle t, alleen berekend uit candles t.e.m. t−1.
    mode "close": omkeren als de close van t aan de verkeerde kant van sar[t] sluit (basis van de spec).
    mode "touch": omkeren als de low (long) / high (short) van t sar[t] ∓ buf[t] raakt (variant met intrabar-stop).
    Geeft sar, trend (+1/−1 NA candle t) en flip (True als candle t omkeert).
    """
    n = len(c)
    sar = np.full(n, np.nan); trend = np.zeros(n, int); flip = np.zeros(n, bool)
    if n < 3:
        return sar, trend, flip
    up = c[1] >= c[0]
    s = l[0] if up else h[0]
    ep = h[1] if up else l[1]
    af = af0
    trend[1] = 1 if up else -1
    for t in range(2, n):
        s = s + af * (ep - s)
        s = min(s, l[t - 1], l[t - 2]) if up else max(s, h[t - 1], h[t - 2])
        sar[t] = s
        b = 0.0 if buf is None else buf[t]
        if mode == "close":
            rev = (c[t] < s) if up else (c[t] > s)
        else:
            rev = (l[t] <= s - b) if up else (h[t] >= s + b)
        if rev:
            flip[t] = True
            up = not up
            s, ep, af = ep, (l[t] if up is False else h[t]), af0
        else:
            if up and h[t] > ep:
                ep, af = h[t], min(af + step, afmax)
            elif not up and l[t] < ep:
                ep, af = l[t], min(af + step, afmax)
        trend[t] = 1 if up else -1
    return sar, trend, flip


def cci(h, l, c, n=20) -> np.ndarray:
    """CCI(n) = (TP − SMA(TP)) / (0,015 × gemiddelde absolute afwijking), TP = (H + L + C) / 3."""
    tp = (np.asarray(h) + np.asarray(l) + np.asarray(c)) / 3
    out = np.full(len(tp), np.nan)
    for t in range(n - 1, len(tp)):
        w = tp[t - n + 1:t + 1]
        m = w.mean()
        md = np.abs(w - m).mean()
        out[t] = (tp[t] - m) / (0.015 * md) if md > 0 else 0.0
    return out


def swap_nights(day0: int, day1: int) -> int:
    """Aantal aangerekende nachten tussen serverdatum day0 en day1 (dagen sinds 1970): elke rollover op een
    werkdag telt 1, woensdag telt 3 (dekt het weekend), zaterdag en zondag 0."""
    n = 0
    for d in range(int(day0), int(day1)):
        wd = (d + 3) % 7                       # 0 = maandag
        n += 0 if wd >= 5 else (3 if wd == 2 else 1)
    return n


def leg(d: M1, ins: Instrument, k0: int, k1: int, long: bool, r_unit: float, sl: float | None = None,
        spread_mult: float = 1.0, entry_px: float | None = None, exit_px: float | None = None) -> dict:
    """
    Eén trade op de M15-data: instap op de open van k0 (of op entry_px, bv. een omkeer op een stopprijs),
    uitstap op de open van k1 (of op exit_px). Optionele SL vanaf de vulcandle (long: BID-low, short: ASK-high);
    sprong erover: de open. Swap met driedubbele woensdag. R = r_unit.
    """
    sp = d.sp * spread_mult
    s = 1.0 if long else -1.0
    fill = entry_px if entry_px is not None else (d.o[k0] + sp[k0] + ins.slip if long else d.o[k0] - ins.slip)
    k_exit, why = k1, "OMKEER"
    px = exit_px if exit_px is not None else (d.o[k1] - ins.slip if long else d.o[k1] + sp[k1] + ins.slip)
    if sl is not None:
        for k in range(k0, k1):
            if long and d.lo[k] <= sl:
                k_exit, px, why = k, ((d.o[k] if (k > k0 and d.o[k] <= sl) else sl) - ins.slip), "SL"
                break
            if not long and d.h[k] + sp[k] >= sl:
                o = d.o[k] + sp[k]
                k_exit, px, why = k, ((o if (k > k0 and o >= sl) else sl) + ins.slip), "SL"
                break
    nights = swap_nights(d.day[k0], d.day[k_exit])
    rate = ins.swap if (long or ins.swap_short is None) else ins.swap_short
    swap_px = nights * max(rate, 0.0)
    gross = s * (px - fill) / r_unit
    return {"fill": float(fill), "exit": float(px), "reden": why, "k0": int(k0), "k_exit": int(k_exit), "nachten": nights,
            "r_bruto": float(gross), "r": float(gross - (ins.commission + swap_px) / r_unit),
            "swap_r": float(swap_px / r_unit)}
