"""
H-D v0.1 — D1 mean-reversion met RSI(2) (docs/spec_h-d_v0.1.md). Alleen onderzoek; raakt KATSU Live niet.
Zelfde uitvoering als H-A (katsu/donchian.py): BID-data, ASK = BID + spread, long op ASK in / BID uit.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from katsu.donchian import HATrade, _close, daily, wilder_atr
from katsu.execution import M1, Instrument, _round_tick

RSI_N, LOW, HIGH, SMA_N, ATR_N, SL_ATR, MAX_DAYS = 2, 10.0, 90.0, 5, 14, 2.0, 5


def wilder_rsi(close: np.ndarray, n: int = RSI_N) -> np.ndarray:
    c = np.asarray(close, float)
    rsi = np.full(len(c), np.nan)
    if len(c) <= n:
        return rsi
    ch = np.diff(c)
    g, l = np.maximum(ch, 0), np.maximum(-ch, 0)
    ag, al = g[:n].mean(), l[:n].mean()

    def val(ag, al):
        if al == 0:
            return 50.0 if ag == 0 else 100.0
        return 100 - 100 / (1 + ag / al)
    rsi[n] = val(ag, al)
    for i in range(n + 1, len(c)):
        ag = (ag * (n - 1) + g[i - 1]) / n
        al = (al * (n - 1) + l[i - 1]) / n
        rsi[i] = val(ag, al)
    return rsi


def _prep(bars, ins):
    d = M1(bars, ins)
    d1 = daily(bars)
    first = np.searchsorted(d.t.values, d1.index.values)
    last = np.r_[first[1:], len(d.t)]
    cl = d1["close"].to_numpy(float)
    sma = pd.Series(cl).rolling(SMA_N).mean().to_numpy()
    return d, d1, first, last, cl, sma, wilder_atr(d1, ATR_N)


def _entry(d, k, long, ins):
    return d.o[k] + d.sp[k] + ins.slip if long else d.o[k] - ins.slip


def _walk(market, ins, d, days, first, last, cl, sma, long, fill, sl, k0, e, sday, t_end=None):
    """Volgt één positie vanaf vulcandle k0 (dag e). Geeft (trade, dagindex waarop de exit-beslissing viel of None)."""
    s = 1.0 if long else -1.0
    slip = ins.slip
    n = len(days) if t_end is None else t_end
    for t in range(e, n):
        for k in range(k0 if t == e else first[t], last[t]):
            hit = (d.lo[k] <= sl) if long else (d.h[k] + d.sp[k] >= sl)
            if hit:
                o_adv = d.o[k] if long else d.o[k] + d.sp[k]
                gap = k != k0 and ((o_adv <= sl) if long else (o_adv >= sl))
                px = (o_adv if gap else sl) - s * slip
                return _close(market, long, sday, d, k0, k, fill, sl, px, "SL", ins), None
        sig = np.isfinite(sma[t]) and ((cl[t] > sma[t]) if long else (cl[t] < sma[t]))
        tijd = t - e >= MAX_DAYS - 1
        if sig or tijd:
            reason = "SIGNAAL" if sig else "TIJD"
            if t + 1 < len(days):
                k = first[t + 1]
                px = d.o[k] - slip if long else d.o[k] + d.sp[k] + slip
                return _close(market, long, sday, d, k0, k, fill, sl, px, reason, ins), t
            break
    k = last[n - 1] - 1
    px = d.c[k] - slip if long else d.c[k] + d.sp[k] + slip
    return _close(market, long, sday, d, k0, k, fill, sl, px, "EINDE_PERIODE", ins), None


def simulate_pair(bars: pd.DataFrame, ins: Instrument, market: str) -> list[HATrade]:
    d, d1, first, last, cl, sma, atr = _prep(bars, ins)
    days = d1.index
    rsi = wilder_rsi(cl)
    trades, t = [], 0
    while t < len(days) - 1:
        if np.isfinite(atr[t]) and np.isfinite(rsi[t]) and (rsi[t] < LOW or rsi[t] > HIGH):
            long = bool(rsi[t] < LOW)
            k0 = first[t + 1]
            fill = _entry(d, k0, long, ins)
            sl = _round_tick(fill - (1 if long else -1) * SL_ATR * atr[t], ins.tick)
            tr, t_exit = _walk(market, ins, d, days, first, last, cl, sma, long, fill, sl, k0, t + 1, days[t])
            trades.append(tr)
            if t_exit is not None:
                t = t_exit                  # nieuwe beslissing op de close van de exit-dag (instap op dezelfde open)
                continue
            # SL of einde: volgende beslissing op de close van de dag van de uitstap
            t = int(np.searchsorted(days.values, tr.exit_time.normalize().to_datetime64(), side="left"))
            continue
        t += 1
    return trades


def random_trades(bars: pd.DataFrame, ins: Instrument, market: str, n: int, rng) -> list[HATrade]:
    """Controle: instap op de open van een willekeurige dag, willekeurige richting; zelfde SL, uitstap en kosten."""
    d, d1, first, last, cl, sma, atr = _prep(bars, ins)
    days = d1.index
    ok = [i for i in range(1, len(days)) if np.isfinite(atr[i - 1])]
    out = []
    for _ in range(n):
        e = int(rng.choice(ok))
        long = bool(rng.integers(2))
        k0 = first[e]
        fill = _entry(d, k0, long, ins)
        sl = _round_tick(fill - (1 if long else -1) * SL_ATR * atr[e - 1], ins.tick)
        out.append(_walk(market, ins, d, days, first, last, cl, sma, long, fill, sl, k0, e, days[e - 1])[0])
    return out
