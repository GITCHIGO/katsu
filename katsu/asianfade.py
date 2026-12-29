"""
Fade van de Asian range (docs/spec_asian_fade_v0.1.md). Alleen onderzoek; raakt KATSU Live niet.

Tijd: Europe/London met zomertijd. Servertijd = New York + 7 u (hele jaar), dus Londen = server − 2 u, en − 3 u in
de weken waarin de zomertijd van Londen en New York niet samenvalt. We rekenen per candle om via de tijdzones.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

AR_END = 7 * 60          # Asian range: candles die openen van 00:00 t/m 06:45 Londen
LAST_SIGNAL = 14 * 60 + 45   # signaalcandle opent uiterlijk 14:45 -> instap uiterlijk 15:00
EXIT = 16 * 60           # uitstap: open van de candle van 16:00 Londen


def london(idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Servertijd (naïef) -> Londense lokale tijd (naïef)."""
    ny = (idx - pd.Timedelta(hours=7)).tz_localize("America/New_York", ambiguous="NaT", nonexistent="shift_forward")
    return ny.tz_convert("Europe/London").tz_localize(None)


def signals(bars: pd.DataFrame, close_breakout: bool = False) -> pd.DataFrame:
    """
    Per Londense dag hoogstens één signaal. SHORT bij een uitbraak boven de AR, LONG bij een uitbraak eronder.
    Uitbraak (vanaf 07:00): high > AR-high of low < AR-low (variant: close erboven/eronder). Beide kanten in dezelfde
    candle: geen trade. Signaal: eerste candle vanaf de uitbraak die terug binnen sluit (short: close < AR-high).
    Breekt eerst (of in dezelfde candle) de andere kant: geen trade. Signaalcandle opent uiterlijk 14:45.
    Geeft per signaal: dag, d (+1 long / −1 short), b, s (indexen), e (instapcandle = s+1), x (candle van 16:00),
    arh, arl, anchor (extreem van b t/m s).
    """
    lt = london(bars.index)
    mins = (lt.hour * 60 + lt.minute).to_numpy()
    day = lt.normalize()
    h, l, c = (bars[k].to_numpy(float) for k in ("high", "low", "close"))
    rows = []
    ok = ~pd.isna(lt)
    dvals = day.values
    starts = np.r_[0, np.nonzero(dvals[1:] != dvals[:-1])[0] + 1]
    ends = np.r_[starts[1:], len(dvals)]
    for a, z in zip(starts, ends):
        if not ok[a]:
            continue
        m = mins[a:z]
        ar = np.nonzero(m < AR_END)[0] + a
        if len(ar) < 8:
            continue
        arh, arl = h[ar].max(), l[ar].min()
        sess = np.nonzero((m >= AR_END) & (m < EXIT))[0] + a
        xs = np.nonzero(m >= EXIT)[0] + a
        if not len(sess) or not len(xs):
            continue
        x = int(xs[0])
        b = d = None
        for k in sess:
            up = (c[k] > arh) if close_breakout else (h[k] > arh)
            dn = (c[k] < arl) if close_breakout else (l[k] < arl)
            if up and dn:
                break
            if up or dn:
                b, d = int(k), (-1 if up else 1)
                break
        if b is None:
            continue
        s = None
        for k in range(b, x):
            if mins[k] > LAST_SIGNAL:
                break
            if (d < 0 and l[k] < arl) or (d > 0 and h[k] > arh):
                break                                         # andere kant geraakt: geen trade die dag
            if (d < 0 and c[k] < arh) or (d > 0 and c[k] > arl):
                s = k
                break
        if s is None or s + 1 >= x:
            continue
        anchor = float(h[b:s + 1].max()) if d < 0 else float(l[b:s + 1].min())
        rows.append((day[a], d, b, s, s + 1, x, float(arh), float(arl), anchor))
    return pd.DataFrame(rows, columns=["dag", "d", "b", "s", "e", "x", "arh", "arl", "anchor"])
