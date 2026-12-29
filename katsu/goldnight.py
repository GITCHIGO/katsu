"""
Goud overnacht long (docs/spec_goud_nacht_v0.1.md): koop XAUUSD bij de heropening (18:00 New York) en verkoop
9 uur later (03:00 NY), op ma–do-avond (NY). Alleen onderzoek; raakt KATSU Live niet.

Tijd: servertijd van IC Markets = New York + 7 u, het hele jaar (18:00 NY = 01:00 server, 03:00 NY = 10:00 server).
Prijzen in de data zijn BID; ASK = BID + spread (met minimum en rollover-verbreding, zoals katsu.execution.M1).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from katsu.execution import M1, Instrument

NY_TO_SERVER = 7
WEEKDAYS = (0, 1, 2, 3)          # maandag t/m donderdag (NY-datum van de instap)


def windows(bars: pd.DataFrame, start_ny: str = "18:00", hold_h: float = 9.0, weekdays=WEEKDAYS,
            max_wait_min: int = 60) -> pd.DataFrame:
    """
    Per NY-datum met weekdag in `weekdays`: instapcandle k0 = eerste M15-candle op of na het startuur (NY),
    uitstapcandle k1 = eerste candle op of na start + hold. Opent de markt niet binnen `max_wait_min` minuten
    (feestdag, sluiting), dan geen trade. Geeft kolommen ny_datum, k0, k1.
    """
    t = bars.index.values
    hh, mm = (int(x) for x in start_ny.split(":"))
    first_day = (bars.index[0] - pd.Timedelta(hours=NY_TO_SERVER)).normalize()
    last_day = (bars.index[-1] - pd.Timedelta(hours=NY_TO_SERVER)).normalize()
    rows = []
    for ny in pd.date_range(first_day, last_day, freq="D"):
        if ny.dayofweek not in weekdays:
            continue
        s = ny + pd.Timedelta(hours=hh + NY_TO_SERVER, minutes=mm)
        e = s + pd.Timedelta(hours=hold_h)
        k0 = int(np.searchsorted(t, s.to_datetime64(), side="left"))
        k1 = int(np.searchsorted(t, e.to_datetime64(), side="left"))
        if k0 >= len(t) or k1 >= len(t) or k1 <= k0:
            continue
        if (t[k0] - s.to_datetime64()) > np.timedelta64(max_wait_min, "m"):
            continue
        if (t[k1] - e.to_datetime64()) > np.timedelta64(max_wait_min, "m"):
            continue
        rows.append((ny, k0, k1))
    return pd.DataFrame(rows, columns=["ny_datum", "k0", "k1"])


def d1_atr(bars: pd.DataFrame, n: int = 14) -> pd.Series:
    """ATR(14) op serverdagen (gewoon gemiddelde van de true range, KATSU-standaard), per serverdatum."""
    g = bars.groupby(bars.index.normalize())
    d1 = pd.DataFrame({"high": g["high"].max(), "low": g["low"].min(), "close": g["close"].last()})
    pc = d1["close"].shift()
    tr = pd.concat([d1.high - d1.low, (d1.high - pc).abs(), (d1.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def atr_before(atr: pd.Series, ts: pd.Timestamp) -> float:
    """ATR van de laatste afgesloten serverdag vóór het moment ts."""
    prev = atr[atr.index < pd.Timestamp(ts).normalize()]
    return float(prev.iloc[-1]) if len(prev) and np.isfinite(prev.iloc[-1]) else float("nan")


def trade(d: M1, ins: Instrument, k0: int, k1: int, r_unit: float, sl_mult: float | None = None,
          spread_mult: float = 1.0) -> dict:
    """
    Long op de ASK-open van k0 (+ slippage), uit op de BID-open van k1 (− slippage).
    Variant met stop: SL = vulprijs − sl_mult × r_unit (zonder buffer), gecontroleerd op de BID-low van k0 t/m
    k1−1; raakt de vulcandle de SL, dan telt de SL; springt de koers eroverheen (k > k0), dan de open.
    R = r_unit (1 × ATR D1). Kosten: commissie; swap per servermiddernacht die gekruist wordt.
    """
    sp = d.sp * spread_mult
    fill = d.o[k0] + sp[k0] + ins.slip
    sl = fill - sl_mult * r_unit if sl_mult else None
    k_exit, px, why = k1, d.o[k1] - ins.slip, "TIJD"
    if sl is not None:
        for k in range(k0, k1):
            if d.lo[k] <= sl:
                gap = k > k0 and d.o[k] <= sl
                k_exit, px, why = k, (d.o[k] if gap else sl) - ins.slip, "SL"
                break
    nights = int(d.day[k_exit] - d.day[k0])
    swap_px = nights * max(ins.swap, 0.0)
    gross = (px - fill) / r_unit
    return {"fill": float(fill), "exit": float(px), "reden": why, "k_exit": int(k_exit), "nachten": nights,
            "r_bruto": float(gross), "commissie_r": float(ins.commission / r_unit), "swap_r": float(swap_px / r_unit),
            "r": float(gross - ins.commission / r_unit - swap_px / r_unit),
            "r_free": float((d.o[k1] - d.o[k0]) / r_unit) if why == "TIJD" else float(-sl_mult)}
