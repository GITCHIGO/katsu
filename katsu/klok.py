"""
Trades op vaste klokuren (sessie-effect EURUSD, docs/spec_sessie_effect_v0.1.md). Alleen onderzoek.
Zelfde prijsregels als KATSU: BID-data, ASK = BID + spread (met minimum en rollover-verbreding, katsu.execution.M1).
Long: in op ASK-open + slip, uit op BID-open − slip. Short: in op BID-open − slip, uit op ASK-open + slip.
"""
from __future__ import annotations

from katsu.execution import M1, Instrument


def trade(d: M1, ins: Instrument, k0: int, k1: int, r_unit: float, long: bool = True,
          sl_mult: float | None = None, spread_mult: float = 1.0) -> dict:
    """
    Instap op de open van k0, uitstap op de open van k1. Variant met stop: SL op instap ∓ sl_mult × r_unit,
    gecontroleerd vanaf de vulcandle (long: BID-low, short: ASK-high); sprong over de SL (k > k0): de open.
    R = r_unit. Kosten: commissie en swap per servermiddernacht (een swap-opbrengst telt nooit mee).
    """
    sp = d.sp * spread_mult
    s = 1.0 if long else -1.0
    fill = d.o[k0] + sp[k0] + ins.slip if long else d.o[k0] - ins.slip
    sl = fill - s * sl_mult * r_unit if sl_mult else None
    k_exit, why = k1, "TIJD"
    px = d.o[k1] - ins.slip if long else d.o[k1] + sp[k1] + ins.slip
    if sl is not None:
        for k in range(k0, k1):
            if long and d.lo[k] <= sl:
                gap = k > k0 and d.o[k] <= sl
                k_exit, px, why = k, (d.o[k] if gap else sl) - ins.slip, "SL"
                break
            if not long and d.h[k] + sp[k] >= sl:
                o = d.o[k] + sp[k]
                gap = k > k0 and o >= sl
                k_exit, px, why = k, (o if gap else sl) + ins.slip, "SL"
                break
    nights = int(d.day[k_exit] - d.day[k0])
    rate = ins.swap if (long or ins.swap_short is None) else ins.swap_short
    swap_px = nights * max(rate, 0.0)
    gross = s * (px - fill) / r_unit
    return {"fill": float(fill), "exit": float(px), "reden": why, "k_exit": int(k_exit), "nachten": nights,
            "r_bruto": float(gross), "r": float(gross - (ins.commission + swap_px) / r_unit),
            "r_free": float(s * (d.o[k_exit] - d.o[k0]) / r_unit) if why == "TIJD" else float(-sl_mult)}
