"""
Handcontrole verkenningsdashboard 2: 10 willekeurige trades per setup volledig opnieuw uitgerekend met gewone lussen
(los van katsu/setups2.py en katsu/execution.py): signaal, vulling, SL, TP en uitstap.
Gebruik: python -m scripts.verken2_check <map met *_M15_full.pkl> <katsu-data map>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.dashboard_build import INS

STEP = {"EURUSD": 0.005, "GBPUSD": 0.005, "XAUUSD": 10.0}
PIP = {"EURUSD": 0.0001, "GBPUSD": 0.0001, "XAUUSD": 0.10}


def spread(ins, ts, raw):
    sp = max(raw * ins.point, ins.min_spread)
    m = ts.hour * 60 + ts.minute
    if ins.rollover_min_spread > 0 and (m >= 23 * 60 + 55 or m < 90):
        sp = max(2 * sp, ins.rollover_min_spread)
    return sp


def atr14(df, k):
    """ATR(14) als gewoon gemiddelde van de true range, op rij k (met een lus)."""
    trs = []
    for i in range(k - 13, k + 1):
        h, l, pc = df.high.iat[i], df.low.iat[i], df.close.iat[i - 1]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return sum(trs) / 14


def walk(b, ins, long, fill, sl, tp, k0, hold_h, stop_entry):
    """Loopt candle per candle tot SL, TP of de maximale duur (SL eerst; in de vulcandle geen TP bij een stoporder)."""
    end_t = b.index[k0] + pd.Timedelta(hours=hold_h)
    k = k0
    while k < len(b) and b.index[k] < end_t:
        ts = b.index[k]; sp = spread(ins, ts, b.spread.iat[k])
        o, h, l = b.open.iat[k], b.high.iat[k], b.low.iat[k]
        if long:
            if l <= sl:
                return ts, ((o if (k != k0 and o <= sl) else sl) - ins.slip), "SL"
            if h >= tp and not (stop_entry and k == k0):
                return ts, tp, "TP"
        else:
            if h + sp >= sl:
                return ts, ((o + sp if (k != k0 and o + sp >= sl) else sl) + ins.slip), "SL"
            if l + sp <= tp and not (stop_entry and k == k0):
                return ts, tp, "TP"
        k += 1
    k -= 1
    ts = b.index[k]; sp = spread(ins, ts, b.spread.iat[k])
    return ts, (b.close.iat[k] - ins.slip) if long else (b.close.iat[k] + sp + ins.slip), "MAX_DUUR"


def rnd(x, tick):
    return round(round(x / tick) * tick, 10)


def check_rg(b, ins, r):
    m = r.markt; step = STEP[m]; long = r.richting == "long"
    k = b.index.get_loc(pd.Timestamp(r.fill_time)); t = k - 1
    R = r.niveau_px
    pc, lo, hi, cl, op = b.close.iat[t - 1], b.low.iat[t], b.high.iat[t], b.close.iat[t], b.open.iat[k]
    sig = (pc > R and lo <= R and cl > R and op >= R) if long else (pc < R and hi >= R and cl < R and op <= R)
    sp = spread(ins, b.index[k], b.spread.iat[k])
    fill = op + sp + ins.slip if long else op - ins.slip
    a = atr14(b, t)
    sl = rnd((lo - (sp + 0.1 * a)) if long else (hi + (sp + 0.1 * a)), ins.tick)
    risk = abs(fill - sl)
    tp = R + step if long else R - step
    tp = min(tp, fill + 2 * risk) if long else max(tp, fill - 2 * risk)
    tp = rnd(tp, ins.tick)
    ts, px, why = walk(b, ins, long, fill, sl, tp, k, 4, stop_entry=False)
    return sig, fill, sl, tp, ts, px, why


def check_ts(b, ins, r):
    m = r.markt; long = r.richting == "long"
    k = b.index.get_loc(pd.Timestamp(r.fill_time))
    hb = b[["open", "high", "low", "close"]].resample("1h").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    hour = b.index[k].floor("1h")
    t = hb.index.get_loc(hour)
    win = hb.iloc[t - 20:t]
    lvl = win.low.min() if long else win.high.max()
    pos = [i for i in range(20) if (win.low.iat[i] if long else win.high.iat[i]) == lvl][-1]
    age = 20 - pos
    inside = b[(b.index >= hour) & (b.index < hour + pd.Timedelta("1h"))]
    brk = next(i for i, (l, h) in enumerate(zip(inside.low, inside.high)) if (l < lvl if long else h > lvl))
    kb = b.index.get_loc(inside.index[brk])
    stop = lvl + PIP[m] if long else lvl - PIP[m]
    sp = spread(ins, b.index[k], b.spread.iat[k])
    ok_fill = (b.high.iat[k] + sp >= stop) if long else (b.low.iat[k] <= stop)
    first = all(not ((b.high.iat[j] + spread(ins, b.index[j], b.spread.iat[j]) >= stop) if long else (b.low.iat[j] <= stop))
                for j in range(kb + 1, k))
    sig = age >= 4 and kb < k and ok_fill and first
    o = b.open.iat[k] + sp if long else b.open.iat[k]
    fill = (max(stop, o) + ins.slip) if long else (min(stop, o) - ins.slip)
    anchor = b.low.iloc[kb:k + 1].min() if long else b.high.iloc[kb:k + 1].max()
    a1 = atr14(hb, t - 1)
    sl = rnd(anchor - (sp + 0.1 * a1) if long else anchor + (sp + 0.1 * a1), ins.tick)
    risk = abs(fill - sl)
    tp = rnd(fill + 2 * risk if long else fill - 2 * risk, ins.tick)
    ts, px, why = walk(b, ins, long, fill, sl, tp, k, 8, stop_entry=True)
    return sig, fill, sl, tp, ts, px, why


def main(m15_dir, data_dir):
    full = {m: pd.read_pickle(Path(m15_dir) / f"{m}_M15_full.pkl") for m in STEP}
    rng = np.random.default_rng(5)
    lines, okn = [], 0
    for k, fn in (("RG", check_rg), ("TS", check_ts)):
        df = pd.read_csv(Path(data_dir) / "verken2" / f"{k}.csv")
        for i in rng.choice(len(df), 10, replace=False):
            r = df.iloc[i]
            ins = INS[r.markt]
            b = full[r.markt]
            sig, fill, sl, tp, ts, px, why = fn(b, ins, r)
            same = (sig and abs(fill - r.fill_px) < 1e-9 and abs(sl - r.sl_px) < 1e-9 and abs(tp - r.tp_px) < 1e-9
                    and str(ts) == r.exit_time and abs(px - r.exit_px) < 1e-9 and why == r.reden)
            okn += same
            lines.append(f"| {k} | {r.markt} | {r.richting} | {r.fill_time} @ {r.fill_px:.5g} | {r.sl_px:.5g} | "
                         f"{r.tp_px:.5g} | {r.exit_time} @ {r.exit_px:.5g} | {r.reden} | "
                         f"{'ja' if same else f'NEE (signaal {sig}, {fill:.5g}/{sl:.5g}/{tp:.5g}/{ts}/{px:.5g}/{why})'} |")
    print(f"{okn}/20 gelijk")
    print("| setup | pair | richting | vulling | SL | TP | uitstap | reden | zelfde |\n|---|---|---|---|---|---|---|---|---|")
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
