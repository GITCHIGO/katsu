"""
Verkenningsdashboard 2 (docs/spec_verkenning_rg_ts.md): signalen voor
  #1 afwijzing op een rond getal (M15) en #2 Turtle Soup (H1, instap op M15).
Alleen onderzoek; raakt KATSU Live niet. Uitvoering gebeurt met katsu.execution.simulate (zelfde motor als Test #1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

STEP = {"EURUSD": 0.005, "GBPUSD": 0.005, "XAUUSD": 10.0}       # ronde niveaus
MAJOR = {"EURUSD": 0.01, "GBPUSD": 0.01, "XAUUSD": 50.0}       # hoofdniveau (,x00 / $50)
PIP = {"EURUSD": 0.0001, "GBPUSD": 0.0001, "XAUUSD": 0.10}     # Turtle Soup: stop 1 pip voorbij het niveau
TS_LOOKBACK, TS_MIN_AGE = 20, 4
OHLC = {"open": "first", "high": "max", "low": "min", "close": "last"}


def _eps(step):
    return step * 1e-6


def round_signals(bars: pd.DataFrame, step: float) -> pd.DataFrame:
    """
    #1 op elke M15-candle t (alleen gesloten): long als vorige close > R, low ≤ R en close > R; short gespiegeld.
    Bij meerdere niveaus telt het niveau het dichtst bij de close. Geeft kolommen i (candle t), d (+1/−1), level.
    """
    o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    pc = np.r_[np.nan, c[:-1]]
    e = _eps(step)
    n = len(c)
    out_i, out_d, out_r = [], [], []
    # long: hoogste veelvoud strikt onder de close, daarna lagere
    base = (np.ceil(c / step - 1e-9) - 1) * step
    lvl_long = np.full(n, np.nan)
    for k in range(3):
        R = base - k * step
        ok = np.isnan(lvl_long) & (l <= R + e) & (pc > R + e) & (c > R + e)
        lvl_long[ok] = R[ok]
    base_s = (np.floor(c / step + 1e-9) + 1) * step
    lvl_short = np.full(n, np.nan)
    for k in range(3):
        R = base_s + k * step
        ok = np.isnan(lvl_short) & (h >= R - e) & (pc < R - e) & (c < R - e)
        lvl_short[ok] = R[ok]
    for lv, d in ((lvl_long, 1), (lvl_short, -1)):
        idx = np.nonzero(np.isfinite(lv))[0]
        out_i.append(idx); out_d.append(np.full(len(idx), d)); out_r.append(np.round(lv[idx], 6))
    df = pd.DataFrame({"i": np.concatenate(out_i), "d": np.concatenate(out_d), "level": np.concatenate(out_r)})
    return df.sort_values(["i", "d"], kind="stable").reset_index(drop=True)


def touches_today(bars: pd.DataFrame, i: np.ndarray, level: np.ndarray) -> np.ndarray:
    """Aantal eerdere M15-candles van dezelfde serverdag (vóór candle i) waarvan het bereik het niveau raakte."""
    h, l = bars["high"].to_numpy(float), bars["low"].to_numpy(float)
    day = bars.index.normalize()
    start = np.searchsorted(bars.index.values, day.values, side="left")
    out = np.zeros(len(i), int)
    for n, (k, R) in enumerate(zip(i, level)):
        a = start[k]
        out[n] = int(((l[a:k] <= R) & (h[a:k] >= R)).sum())
    return out


def h1_bars(bars: pd.DataFrame) -> pd.DataFrame:
    return bars[["open", "high", "low", "close"]].resample("1h", label="left", closed="left").agg(OHLC).dropna(
        subset=["open"])


def simple_atr(df: pd.DataFrame, n: int = 14) -> np.ndarray:
    """Zelfde ATR als katsu.structure.atr (gewoon gemiddelde van de true range)."""
    pc = df["close"].shift()
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean().to_numpy()


def turtle_signals(bars: pd.DataFrame) -> pd.DataFrame:
    """
    #2: per H1-candle t het niveau (laagste low / hoogste high van de 20 H1-candles ervoor, minstens 4 oud) en de
    eerste M15-candle binnen t die erdoor breekt. Geeft per signaal: d, level, age, b (M15-index doorbraak),
    e (eerste M15-index na H1-candle t), atr_h1 (van H1-candle t−1).
    """
    hb = h1_bars(bars)
    hi, lo = hb["high"].to_numpy(float), hb["low"].to_numpy(float)
    a1 = simple_atr(hb)
    t15 = bars.index.values
    bh, bl = bars["high"].to_numpy(float), bars["low"].to_numpy(float)
    starts = np.searchsorted(t15, hb.index.values, side="left")
    ends = np.searchsorted(t15, (hb.index + pd.Timedelta("1h")).values, side="left")
    rows = []
    W = TS_LOOKBACK
    for t in range(W, len(hb)):
        if not np.isfinite(a1[t - 1]):
            continue
        wl, wh = lo[t - W:t], hi[t - W:t]
        jl = W - 1 - int(np.argmin(wl[::-1]))            # meest recente candle met de laagste low
        jh = W - 1 - int(np.argmax(wh[::-1]))
        s, e = starts[t], ends[t]
        for d, j, lvl in ((1, jl, wl[jl]), (-1, jh, wh[jh])):
            age = W - j
            if age < TS_MIN_AGE:
                continue
            seg = bl[s:e] < lvl if d > 0 else bh[s:e] > lvl
            if not seg.any():
                continue
            rows.append((d, float(lvl), age, s + int(np.argmax(seg)), e, float(a1[t - 1])))
    return pd.DataFrame(rows, columns=["d", "level", "age", "b", "e", "atr_h1"])


def turtle_fill(bh, bl, sp, d, level, pip, b, e):
    """
    Zoekt de stop-vulling na de doorbraakcandle b, tot het einde van de H1-candle (e = eerste index erna).
    Long: buy-stop op level + pip, gevuld als de ASK-high (bid high + spread) eraan komt.
    Short: sell-stop op level − pip, gevuld als de BID-low eraan komt.
    Geeft (vulindex j, stopprijs, anker) of None. Anker = laagste low (long) / hoogste high (short) van b t/m j.
    """
    stop = round(level + pip, 10) if d > 0 else round(level - pip, 10)
    for j in range(b + 1, e):
        hit = (bh[j] + sp[j] >= stop) if d > 0 else (bl[j] <= stop)
        if hit:
            anchor = float(bl[b:j + 1].min()) if d > 0 else float(bh[b:j + 1].max())
            return j, stop, anchor
    return None
