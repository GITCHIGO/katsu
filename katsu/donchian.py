"""
H-A v0.1 — Daily Donchian trendvolgen (docs/spec_h-a_v0.1.md). Alleen onderzoek; raakt KATSU Live niet.

Prijzen in de MT5-data zijn BID; ASK = BID + spread (met minimum en rollover-verbreding, zoals katsu/execution.M1).
Long: instap op ASK, uitstap/SL op BID. Short: instap op BID, uitstap/SL op ASK.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from katsu.execution import M1, Instrument, _round_tick

ENTRY_N, EXIT_N, ATR_N, SL_ATR = 20, 10, 20, 2.0


def daily(bars: pd.DataFrame) -> pd.DataFrame:
    """D1 per serverdatum uit fijnere candles (of dagcandles zelf)."""
    day = bars.index.normalize()
    g = bars.groupby(day)
    return pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                         "close": g["close"].last()})


def wilder_atr(d1: pd.DataFrame, n: int = ATR_N) -> np.ndarray:
    """ATR van Wilder: eerste waarde = gemiddelde van de eerste n true ranges, daarna (vorige·(n−1) + TR) / n."""
    h, lo, c = (d1[k].to_numpy(float) for k in ("high", "low", "close"))
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - lo, np.abs(h - pc), np.abs(lo - pc)]), axis=0)
    tr[0] = h[0] - lo[0]
    atr = np.full(len(tr), np.nan)
    if len(tr) <= n:
        return atr
    atr[n] = tr[1:n + 1].mean()                       # TR vanaf dag 1 (dag 0 heeft geen vorige close)
    for i in range(n + 1, len(tr)):
        atr[i] = (atr[i - 1] * (n - 1) + tr[i]) / n
    return atr


@dataclass
class HATrade:
    markt: str
    richting: str
    signaal_dag: pd.Timestamp
    fill_time: pd.Timestamp
    fill: float
    sl: float
    risk: float
    exit_time: pd.Timestamp
    exit: float
    reden: str                  # SL / KANAAL / EINDE_PERIODE
    r_bruto: float
    commissie_r: float
    swap_r: float
    nachten: int
    gewicht: float = 1.0        # EUR/GBP-correlatieregel (0,5 of 1)

    @property
    def r_voor_swap(self) -> float:
        return self.r_bruto - self.commissie_r

    @property
    def r_na(self) -> float:
        return self.r_bruto - self.commissie_r - self.swap_r


def _swap_rate(ins: Instrument, long: bool) -> float:
    rate = ins.swap if (long or ins.swap_short is None) else ins.swap_short
    return max(rate, 0.0)                              # een swap-opbrengst telt nooit mee


def simulate_pair(bars: pd.DataFrame, ins: Instrument, market: str, entry_n: int = ENTRY_N, exit_n: int = EXIT_N,
                  sl_atr: float = SL_ATR) -> list[HATrade]:
    """Alle H-A-trades van één pair op één doorlopende periode (bars = M15 of dagcandles, servertijd).
    De standaardwaarden zijn spec v0.1; andere waarden alleen voor de verkenningspagina."""
    d = M1(bars, ins)
    d1 = daily(bars)
    days = d1.index
    atr = wilder_atr(d1)
    hi, lo, cl, op = (d1[k].to_numpy(float) for k in ("high", "low", "close", "open"))
    # index van de eerste fijne candle per dag
    first = np.searchsorted(d.t.values, days.values)
    last = np.r_[first[1:], len(d.t)]
    slip, tick = ins.slip, ins.tick
    trades: list[HATrade] = []
    pos = None                                          # (long, fill, sl, fi, signal_day)
    t = entry_n - 1
    while t < len(days):
        # ---- lopende positie: SL binnen de dag; kanaal-exit op de close ----
        if pos is not None:
            long, fill, sl, fi, sday = pos
            exited = False
            for k in range(max(first[t], fi + 1), last[t]):
                if long:
                    hit, o_adv = d.lo[k] <= sl, d.o[k]
                else:
                    hit, o_adv = d.h[k] + d.sp[k] >= sl, d.o[k] + d.sp[k]
                if hit:
                    gap = (o_adv <= sl) if long else (o_adv >= sl)
                    px = (o_adv if gap else sl) - (slip if long else -slip)
                    trades.append(_close(market, long, sday, d, fi, k, fill, sl, px, "SL", ins))
                    pos, exited = None, True
                    break
            if not exited and t >= exit_n:
                ch_lo, ch_hi = lo[t - exit_n:t].min(), hi[t - exit_n:t].max()
                if (long and cl[t] < ch_lo) or (not long and cl[t] > ch_hi):
                    if t + 1 < len(days):
                        k = first[t + 1]
                        px = d.o[k] - slip if long else d.o[k] + d.sp[k] + slip
                        trades.append(_close(market, long, sday, d, fi, k, fill, sl, px, "KANAAL", ins))
                    else:
                        k = last[t] - 1
                        px = d.c[k] - slip if long else d.c[k] + d.sp[k] + slip
                        trades.append(_close(market, long, sday, d, fi, k, fill, sl, px, "EINDE_PERIODE", ins))
                    pos = None
                    exited = True
                    # na een kanaal-exit mag op t+1 een nieuwe order staan (positie sluit bij de open)
            if pos is not None and t == len(days) - 1:
                k = last[t] - 1
                px = d.c[k] - slip if long else d.c[k] + d.sp[k] + slip
                trades.append(_close(market, long, sday, d, fi, k, fill, sl, px, "EINDE_PERIODE", ins))
                pos = None
        # ---- nieuwe stop-orders voor dag t+1 ----
        if pos is None and t + 1 < len(days) and np.isfinite(atr[t]):
            up = _round_tick(hi[t - entry_n + 1:t + 1].max() + tick, tick)
            dn = _round_tick(lo[t - entry_n + 1:t + 1].min() - tick, tick)
            ent = None
            for k in range(first[t + 1], last[t + 1]):
                ask_h, ask_o = d.h[k] + d.sp[k], d.o[k] + d.sp[k]
                L, S = ask_h >= up, d.lo[k] <= dn
                if L and S:
                    break                                    # beide in dezelfde candle: geen trade
                if L:
                    ent = (True, max(up, ask_o) + slip, k); break
                if S:
                    ent = (False, min(dn, d.o[k]) - slip, k); break
            if ent is not None:
                long, fill, k = ent
                s = 1.0 if long else -1.0
                sl = _round_tick(fill - s * sl_atr * atr[t], tick)
                # vulcandle raakt ook de SL -> SL telt (voorzichtig)
                in_bar = (d.lo[k] <= sl) if long else (d.h[k] + d.sp[k] >= sl)
                if in_bar:
                    px = sl - s * slip
                    trades.append(_close(market, long, days[t], d, k, k, fill, sl, px, "SL", ins))
                else:
                    pos = (long, fill, sl, k, days[t])
        t += 1
    return trades


def _close(market, long, sday, d: M1, fi, k, fill, sl, px, reason, ins) -> HATrade:
    s = 1.0 if long else -1.0
    risk = s * (fill - sl)
    nights = int(d.day[k] - d.day[fi])
    return HATrade(market, "LONG" if long else "SHORT", pd.Timestamp(sday), pd.Timestamp(d.t[fi]), float(fill),
                   float(sl), float(risk), pd.Timestamp(d.t[k]), float(px), reason, float(s * (px - fill) / risk),
                   float(ins.commission / risk), float(_swap_rate(ins, long) * nights / risk), nights)


def apply_correlation(trades: list[HATrade]) -> None:
    """EUR/GBP-regel: tweede positie in dezelfde richting telt 0,5R; zelfde vuldag: beide 0,5R."""
    eg = sorted([t for t in trades if t.markt in ("EURUSD", "GBPUSD")], key=lambda t: t.fill_time)
    for t in eg:
        other = "GBPUSD" if t.markt == "EURUSD" else "EURUSD"
        for u in eg:
            if u.markt != other or u.richting != t.richting:
                continue
            if u.fill_time.normalize() == t.fill_time.normalize():
                t.gewicht = u.gewicht = 0.5
            elif u.fill_time < t.fill_time < u.exit_time:
                t.gewicht = 0.5


def random_trades(bars: pd.DataFrame, ins: Instrument, market: str, n: int, rng) -> list[HATrade]:
    """Controle: instap op de open van een willekeurige dag, willekeurige richting; zelfde SL, exit en kosten."""
    d = M1(bars, ins)
    d1 = daily(bars)
    days = d1.index
    atr = wilder_atr(d1)
    hi, lo, cl = (d1[k].to_numpy(float) for k in ("high", "low", "close"))
    first = np.searchsorted(d.t.values, days.values)
    last = np.r_[first[1:], len(d.t)]
    ok = [i for i in range(ENTRY_N, len(days) - 1) if np.isfinite(atr[i - 1])]
    out = []
    for _ in range(n):
        t0 = int(rng.choice(ok))
        long = bool(rng.integers(2))
        s = 1.0 if long else -1.0
        k0 = first[t0]
        fill = d.o[k0] + d.sp[k0] + ins.slip if long else d.o[k0] - ins.slip
        sl = _round_tick(fill - s * SL_ATR * atr[t0 - 1], ins.tick)
        res = None
        for t in range(t0, len(days)):
            for k in range(first[t] if t > t0 else k0, last[t]):
                hit = (d.lo[k] <= sl) if long else (d.h[k] + d.sp[k] >= sl)
                if hit:
                    o_adv = d.o[k] if long else d.o[k] + d.sp[k]
                    gap = k != k0 and ((o_adv <= sl) if long else (o_adv >= sl))
                    res = (k, (o_adv if gap else sl) - s * ins.slip, "SL"); break
            if res:
                break
            if t >= EXIT_N and ((long and cl[t] < lo[t - EXIT_N:t].min()) or (not long and cl[t] > hi[t - EXIT_N:t].max())):
                k = first[t + 1] if t + 1 < len(days) else last[t] - 1
                px = (d.o[k] - ins.slip) if long else (d.o[k] + d.sp[k] + ins.slip)
                res = (k, px, "KANAAL"); break
        if res is None:
            k = len(d.t) - 1
            res = (k, (d.c[k] - ins.slip) if long else (d.c[k] + d.sp[k] + ins.slip), "EINDE_PERIODE")
        out.append(_close(market, long, days[t0 - 1], d, k0, res[0], fill, sl, res[1], res[2], ins))
    return out


def max_drawdown(r: np.ndarray) -> float:
    """Grootste daling van de cumulatieve som (in R), als positief getal."""
    if len(r) == 0:
        return 0.0
    c = np.cumsum(r)
    peak = np.maximum.accumulate(np.r_[0.0, c])[1:]
    return float(max(0.0, (peak - c).max()))
