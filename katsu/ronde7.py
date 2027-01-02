"""
Ronde 7 (docs/spec_ronde7.md): order block H1 + FVG M15 (7.1), premium/discount H4 + FVG M15 (7.2) en
unicorn = breaker + FVG M15 (7.3), elk met een controlegroep. Alleen onderzoek; raakt KATSU Live niet.

Opbouw
- Signalen worden voor LONG berekend. SHORT = dezelfde code op gespiegelde prijzen (open/close × −1, high ↔ −low),
  zodat long en short gegarandeerd exact gespiegeld zijn. Prijzen terug naar echt: echt = d × gespiegeld.
- Gedeelde orderregels (gemeenschappelijk deel) in `run_orders`: max 1 positie of wachtende order per pair, nieuw
  signaal vervangt een ongevulde order, long + short op dezelfde candle = geen order, limiet vanaf de volgende candle
  16 candles geldig, geen nieuwe orders en geen vullingen 16–18 u NY, vrijdag vanaf 16 u NY niets nieuws.
- De vulling zelf, SL (structuur − spread − 0,1 × ATR M15, minimum-SL), TP en uitstap doet de KATSU-motor
  (katsu.execution.simulate) op M15 met SL-eerst; max 24 u en uiterlijk vrijdag 16 u NY.

Servertijd = New York + 7 u (hele jaar). 16:00–18:00 NY = 23:00–01:00 server; vrijdag 16:00 NY = vrijdag 23:00 server.
H1/H4/D1 uit M15 (servertijd; H4 begint om 00:00 server = 17:00 NY), pas bruikbaar na hun close.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from katsu.execution import OrderPlan, simulate

OHLC = {"open": "first", "high": "max", "low": "min", "close": "last"}
Q = pd.Timedelta("15min")
VALID = 16                      # limietorder 16 M15-candles geldig
BIG = 1 << 60
FX_MIN_PIPS = 0.0020            # 20 pips EURUSD/GBPUSD


# ---------------------------------------------------------------- basis
def fvg_bull(h, l):
    """Bullish FVG met c3 = i: low(c3) > high(c1). Geeft (i, onder = high(c1), boven = low(c3))."""
    i = np.nonzero(l[2:] > h[:-2])[0] + 2
    return i, h[i - 2], l[i]


def swings(h, l):
    """Swing high op i: high strikt hoger dan de 2 links en ≥ de 2 rechts (bekend na close i+2). Low gespiegeld."""
    n = len(h)
    sh = np.zeros(n, bool); sl = np.zeros(n, bool)
    if n >= 5:
        c = slice(2, n - 2)
        sh[c] = (h[2:-2] > h[1:-3]) & (h[2:-2] > h[:-4]) & (h[2:-2] >= h[3:-1]) & (h[2:-2] >= h[4:])
        sl[c] = (l[2:-2] < l[1:-3]) & (l[2:-2] < l[:-4]) & (l[2:-2] <= l[3:-1]) & (l[2:-2] <= l[4:])
    return sh, sl


def atr_arr(h, l, c, n=14):
    pc = np.r_[np.nan, c[:-1]]
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    return pd.Series(tr).rolling(n).mean().to_numpy()


def htf(idx, o, h, l, c, rule):
    """HTF-candles uit M15 (servertijd, label links). Geeft DataFrame en het sluitmoment van elke candle."""
    df = pd.DataFrame({"open": o, "high": h, "low": l, "close": c}, index=idx)
    hb = df.resample(rule, label="left", closed="left").agg(OHLC).dropna(subset=["open"])
    return hb, (hb.index + pd.Timedelta(rule)).values


def last_closed(idx, end):
    """Per M15-candle i: index van de laatste HTF-candle die gesloten is wanneer candle i sluit (−1 = geen)."""
    return np.searchsorted(end, (idx + Q).values, side="right") - 1


def blackout(t: pd.Timestamp) -> bool:
    """16:00–18:00 NY = candles die starten tussen 23:00 en 01:00 server."""
    return t.hour >= 23 or t.hour < 1


def friday_cut(t: pd.Timestamp) -> pd.Timestamp:
    """Vrijdag 16:00 NY (= 23:00 server) van de week van t."""
    return t.normalize() + pd.Timedelta(days=4 - t.dayofweek, hours=23)


def after_friday_cut(t: pd.Timestamp) -> bool:
    return t >= friday_cut(t) if t.dayofweek <= 4 else True


class Px:
    """Prijsreeksen voor één richting (d = +1 echt, d = −1 gespiegeld) + gedeelde tijd-/ATR-reeksen."""
    def __init__(self, bars: pd.DataFrame, d: int):
        self.d, self.idx = d, bars.index
        o, h, l, c = (bars[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        if d > 0:
            self.o, self.h, self.l, self.c = o, h, l, c
        else:
            self.o, self.h, self.l, self.c = -o, -l, -h, -c
        self.a15 = atr_arr(h, l, c)                                      # ATR is richtingloos
        day = bars.index.normalize()
        g = pd.DataFrame({"h": h, "l": l, "c": c}, index=bars.index).groupby(day)
        d1 = pd.DataFrame({"h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
        a_d1 = pd.Series(atr_arr(d1.h.to_numpy(), d1.l.to_numpy(), d1.c.to_numpy()), index=d1.index)
        k = np.searchsorted(d1.index.values, day.values, side="left") - 1  # vorige afgesloten serverdag
        ok = k >= 0
        self.A = np.full(len(h), np.nan); self.A[ok] = a_d1.to_numpy()[k[ok]]
        yh = np.full(len(h), np.nan); yl = np.full(len(h), np.nan)
        yh[ok] = d1.h.to_numpy()[k[ok]]; yl[ok] = d1.l.to_numpy()[k[ok]]
        self.yh, self.yl = (yh, yl) if d > 0 else (-yl, -yh)


@dataclass
class Sig:
    s: int                      # candle waarvan de close het signaal geeft; order vanaf s+1
    d: int                      # +1 long, −1 short
    limit: float                # echte prijzen
    anchor: float               # structurele SL vóór buffer
    cancel: float               # M15-close voorbij dit niveau (long: eronder) annuleert
    kill: int = BIG             # eerste candle waarop de order niet meer geldig is (OB/range ongeldig)
    tp_cap: float | None = None
    min_rr: float | None = None
    group: object = None        # na één gevulde trade uit deze groep: later signaal van de groep overslaan
    feats: dict = field(default_factory=dict)


def to_real(sig_m: dict, d: int) -> Sig:
    """Signaal in gespiegelde prijzen (long-logica) → echte prijzen."""
    f = lambda x: None if x is None else d * x
    return Sig(sig_m["s"], d, f(sig_m["limit"]), f(sig_m["anchor"]), f(sig_m["cancel"]), sig_m.get("kill", BIG),
               f(sig_m.get("tp_cap")), sig_m.get("min_rr"), sig_m.get("group"), sig_m.get("feats", {}))


def min_sl(pair: str, A: float) -> float:
    return max(FX_MIN_PIPS, 0.30 * A) if pair != "XAUUSD" else 0.15 * A


# ---------------------------------------------------------------- 7.1 order block H1 + FVG M15
def ob_index(O, C, k):
    """Order block bij een bullish H1-FVG met c3 = k: de laatste bearish candle van c1–c2 (eerst c2), anders de
    laatste bearish candle van de 3 H1-candles vóór c1. None = geen OB."""
    return next((j for j in (k - 1, k - 2, k - 3, k - 4, k - 5) if j >= 0 and C[j] < O[j]), None)


def gen_ob(P: Px, control=False):
    """Signalen (long-logica op P). control=True: alle M15-FVG's, instap bovenkant FVG, zonder OB-eis."""
    idx, h, l, c, o = P.idx, P.h, P.l, P.c, P.o
    fi, fb, ft = fvg_bull(h, l)
    out = []
    if control:
        for i, b, t in zip(fi, fb, ft):
            out.append({"s": int(i), "limit": t, "anchor": b, "cancel": b,
                        "feats": {"fvg_atr": (t - b) / P.a15[i], "_c3": int(i)}})
        return out
    hb, hend = htf(idx, o, h, l, c, "1h")
    H, L, C, O = (hb[k].to_numpy(float) for k in ("high", "low", "close", "open"))
    ah = atr_arr(H, L, C)
    start_of = lambda t: int(np.searchsorted(idx.values, t, side="left"))   # eerste M15-candle op/na tijd t
    obs, obs_ob = [], []
    for k in np.nonzero(L[2:] > H[:-2])[0] + 2:                  # bullish H1-FVG, c3 = k
        ob = ob_index(O, C, k)
        if ob is None:
            continue
        lo_, hi_ = L[ob], H[ob]
        inv = hend[min(k + 24, len(H) - 1)] if k + 24 < len(H) else np.datetime64("2100-01-01")
        for m in range(k + 1, min(k + 25, len(H))):              # H1-close onder OB-low: meteen ongeldig
            if C[m] < lo_:
                inv = hend[m]; break
        obs_ob.append(ob)
        obs.append((hend[k], inv, lo_, hi_, k, abs(C[k - 1] - O[k - 1]) / ah[k] if ah[k] > 0 else np.nan,
                    (hi_ - lo_) / ah[k] if ah[k] > 0 else np.nan))
    if not obs:
        return out
    known = np.array([x[0] for x in obs])
    for i, b, t in zip(fi, fb, ft):
        ti = idx[i].to_datetime64()                              # FVG bekend na close i; "nieuw": c3 start na OB bekend
        T = ti + np.timedelta64(15, "m")
        j1 = int(np.searchsorted(known, ti, side="right"))       # OB bekend op of vóór de start van c3
        j0 = int(np.searchsorted(known, ti - np.timedelta64(5, "D"), side="left"))   # 24 H1-candles kunnen over een weekend lopen
        for j in range(j1 - 1, j0 - 1, -1):                      # jongste OB eerst
            kn, inv, lo_, hi_, k, imp, obh = obs[j]
            if not (T < inv):                                    # OB op dat moment al verlopen of gebroken
                continue
            top, bot = min(t, hi_), max(b, lo_)
            if top - bot <= 0:
                continue
            ym = (lo_ + hi_) / 2
            pos = "boven" if ym > P.yh[i] else "onder" if ym < P.yl[i] else "binnen"
            out.append({"s": int(i), "limit": top, "anchor": min(lo_, b), "cancel": bot, "kill": start_of(inv),
                        "group": ("OB", P.d, k),
                        "feats": {"impuls": imp, "ob_h1": obh, "overlap": (top - bot) / (t - b),
                                  "ob_einde": pd.Timestamp(kn), "fvg_atr": (t - b) / P.a15[i], "ob_pos": pos,
                                  "_c3": int(i), "_h1_c3": hb.index[k], "_ob_t": hb.index[obs_ob[j]]}})
    return out


# ---------------------------------------------------------------- 7.2 premium/discount H4 + FVG M15
def h4_ranges(H, L, C):
    """
    Per H4-candle k (na zijn close): RH, RL, geldig, jongste swing ('high'/'low'), pivot van de jongste swing,
    aantal eerdere EQ-aanrakingen (H4-candles met low ≤ EQ ≤ high sinds de range bestaat) en een range-id.
    """
    n = len(H)
    sh, sl = swings(H, L)
    RH = np.full(n, np.nan); RL = np.full(n, np.nan); ok = np.zeros(n, bool)
    young = np.array([""] * n, dtype=object); yp = np.full(n, -1); touch = np.zeros(n, int); rid = np.full(n, -1)
    last_h = last_l = None; brk_h = brk_l = False
    cur, cnt, rc = None, 0, 0
    for k in range(n):
        p = k - 2
        if p >= 2 and sh[p]:
            last_h = p; brk_h = False
        if p >= 2 and sl[p]:
            last_l = p; brk_l = False
        if last_h is not None and C[k] > H[last_h]:
            brk_h = True
        if last_l is not None and C[k] < L[last_l]:
            brk_l = True
        if last_h is None or last_l is None:
            continue
        rh, rl = H[last_h], L[last_l]
        key = (last_h, last_l)
        if key != cur:
            cur, cnt, rc = key, 0, rc + 1
        RH[k], RL[k] = rh, rl
        ok[k] = (not brk_h) and (not brk_l) and rh > rl
        young[k] = "high" if last_h > last_l else "low"
        yp[k] = max(last_h, last_l); rid[k] = rc
        eq = (rh + rl) / 2
        if L[k] <= eq <= H[k]:
            cnt += 1
        touch[k] = cnt
    return RH, RL, ok, young, yp, touch, rid


def gen_pd(P: Px, control=False):
    idx, h, l, c, o = P.idx, P.h, P.l, P.c, P.o
    hb, hend = htf(idx, o, h, l, c, "4h")
    H, L, C = (hb[k].to_numpy(float) for k in ("high", "low", "close"))
    RH, RL, ok, young, yp, touch, rid = h4_ranges(H, L, C)
    kk = last_closed(idx, hend)
    # eerste H4-candle (> k) waarop de range ongeldig wordt → de order vervalt vanaf die close
    n4 = len(H); nxt_bad = np.full(n4, n4)
    for k in range(n4 - 2, -1, -1):
        nxt_bad[k] = k + 1 if not ok[k + 1] else nxt_bad[k + 1]
    fi, fb, ft = fvg_bull(h, l)
    out = []
    for i, b, t in zip(fi, fb, ft):
        k = kk[i]
        if k < 0 or not ok[k]:
            continue
        rh, rl = RH[k], RL[k]; eq = (rh + rl) / 2; mid = (b + t) / 2
        if not control and not (rl < mid < eq):
            continue
        if control and not (eq < mid < rh):
            continue
        kb = nxt_bad[k]
        kill = int(np.searchsorted(idx.values, hend[kb], side="left")) if kb < n4 else BIG
        out.append({"s": int(i), "limit": mid, "anchor": b, "cancel": max(b, rl), "kill": kill, "tp_cap": rh,
                    "min_rr": 1.0, "feats": {"pos_pct": (mid - rl) / (rh - rl) * 100, "range_d1": (rh - rl) / P.A[i],
                                             "range_leeftijd": int(k - yp[k]), "fvg_atr": (t - b) / P.a15[i],
                                             "eq_aanrakingen": int(touch[k]), "jongste_swing": young[k],
                                             "_c3": int(i), "_RH": P.d * rh, "_RL": P.d * rl}})
    return out


# ---------------------------------------------------------------- 7.3 unicorn (breaker + FVG) M15
def gen_uni(P: Px, control=False):
    h, l, c, o = P.h, P.l, P.c, P.o
    n = len(h)
    sh, sl = swings(h, l)
    fvg = np.zeros(n, bool); fvg[2:] = l[2:] > h[:-2]
    out = []
    cur_l = cur_h = None; used = False
    for t in range(n):
        # sweep-controle met de structuur zoals bekend na de close van t−1 (pivots ≤ t−3)
        if cur_l is not None and cur_h is not None and not used and cur_h + 2 <= t - 1 and l[t] < l[cur_l]:
            used = True
            s = setup_uni(P, fvg, t, cur_l, cur_h, control)
            if s is not None:
                out.append(s)
        p = t - 2                                              # bevestigingen bij de close van t
        if p >= 2 and p < n - 2 and sl[p]:
            cur_l, cur_h, used = p, None, False
        if p >= 2 and p < n - 2 and sh[p] and cur_l is not None and p > cur_l and cur_h is None:
            cur_h = p
    return out


def setup_uni(P: Px, fvg, t, lo_i, hi_i, control):
    h, l, c, o, n = P.h, P.l, P.c, P.o, len(P.h)
    brk = next((b for b in range(t + 1, min(t + 13, n)) if c[b] > h[hi_i]), None)
    if brk is None:
        return None
    br = next((j for j in (hi_i, hi_i - 1, hi_i - 2) if j >= 0 and c[j] > o[j]), None)
    if br is None and not control:
        return None
    js = [j for j in range(max(t, 2), min(brk + 3, n)) if fvg[j]]      # c3 tussen sweep-candle en breuk + 2
    if control:
        if not js:
            return None
        j = js[0]; top, bot = l[j], h[j - 2]; T = max(brk, j); cancel = bot; ov = np.nan
    else:
        bl, bh = l[br], h[br]
        cand = [(min(l[j], bh) - max(h[j - 2], bl), j) for j in js]
        cand = [(w, j) for w, j in cand if w > 0]
        if not cand:
            return None
        T = max(brk, cand[0][1])                              # eerste moment: breuk bevestigd én een FVG bekend
        w, j = max(((w, j) for w, j in cand if j <= T), key=lambda x: (x[0], -x[1]))
        top, bot = min(l[j], bh), max(h[j - 2], bl); cancel = bl; ov = w / (bh - bl) if bh > bl else np.nan
    if T + 1 >= n:
        return None
    if (l[j + 1:T + 1] <= top).any():                          # zone al geraakt vóór de order vertrekt
        return None
    anchor = l[t:T + 1].min()                                  # laagste low sinds de sweep
    return {"s": int(T), "limit": top, "anchor": anchor, "cancel": cancel, "group": ("UNI", P.d, t),
            "feats": {"sweep_diepte": (l[lo_i] - l[t]) / P.a15[t], "sweep_tot_breuk": int(brk - t),
                      "breuk_body": abs(c[brk] - o[brk]) / P.a15[brk], "swing_hoogte_d1": (h[hi_i] - l[lo_i]) / P.A[t],
                      "overlap_breaker": ov, "onder_gisteren": "ja" if l[t] < P.yl[t] else "nee",
                      "_sweep": int(t), "_brk": int(brk), "_slo": int(lo_i), "_sh": int(hi_i), "_br": br, "_c3": int(j)}}


GEN = {"7.1": gen_ob, "7.2": gen_pd, "7.3": gen_uni}


def signals(bars: pd.DataFrame, spec: str, control=False) -> list[Sig]:
    out = []
    for d in (1, -1):
        P = Px(bars, d)
        out += [to_real(x, d) for x in GEN[spec](P, control)]
    return out


# ---------------------------------------------------------------- gedeelde orderregels
def resolve(sig: Sig, e: int, idx, M, c) -> tuple[str, int]:
    """
    Wat gebeurt er met een limietorder die vanaf candle e wacht (zonder vervanging)?
    ('fill', j) of ('weg', j): j = laatste candle waarop de order nog bestond.
    Per candle: vrijdag na 16 u NY → weg; vulling (niet tijdens 16–18 u NY); daarna annuleren op de close.
    """
    end = min(e + VALID, sig.kill, len(idx))
    long = sig.d > 0
    for j in range(e, end):
        t = idx[j]
        if after_friday_cut(t):
            return "weg", j - 1
        if not blackout(t):
            if (long and M.lo[j] + M.sp[j] <= sig.limit) or (not long and M.h[j] >= sig.limit):
                return "fill", j
        if (long and c[j] < sig.cancel) or (not long and c[j] > sig.cancel):
            return "weg", j
    return "weg", end - 1


def run_orders(sigs: list[Sig], bars: pd.DataFrame, M, ins, pair: str, A: np.ndarray, a15: np.ndarray,
               start: pd.Timestamp | None = None):
    """
    Speelt de signalen van één pair af volgens de gemeenschappelijke orderregels. Geeft (trades, tellers).
    Elke trade: dict met de Trade van de motor + plaatsingsinfo (structurele SL, verbreed, ...).
    """
    idx = bars.index; c = bars["close"].to_numpy(float); n = len(idx)
    cnt = {k: 0 for k in ("signalen", "beide_richtingen", "positie_open", "groep_gebruikt", "geen_order_tijd",
                          "sl_te_breed", "tp_te_klein", "ongeldig", "vervangen", "niet_gevuld", "gevuld")}
    by_s: dict[int, list[Sig]] = {}
    for x in sigs:
        by_s.setdefault(x.s, []).append(x)
    trades, used = [], set()
    pos_until = None
    pend = None                                                   # (sig, e, kind, j, plaatsinfo)

    def settle(upto):
        nonlocal pend, pos_until
        if pend is None or pend[3] > upto:
            return
        sig, e, kind, j, info = pend
        pend = None
        if kind != "fill":
            cnt["niet_gevuld"] += 1
            return
        t = idx[j]
        hold = min(t + pd.Timedelta(days=1), friday_cut(t)) - t
        ins2 = replace(ins, rr=1.5, min_sl_atr=0.0, max_hold_days=hold / pd.Timedelta(days=1))
        plan = OrderPlan("LONG" if sig.d > 0 else "SHORT", t, "limit", float(sig.anchor), float(a15[sig.s]),
                         float(sig.limit), t + Q, market=pair, tp_price=sig.tp_cap,
                         max_rr=1.5 if sig.tp_cap is not None else None, min_risk=info["min_sl"])
        tr = simulate(plan, M, ins2)
        if tr.status != "gesloten":
            cnt["ongeldig"] += 1
            return
        cnt["gevuld"] += 1
        struct = sig.d * (tr.fill - (sig.anchor - sig.d * (M.sp[j] + ins.sl_atr_buffer * a15[sig.s])))
        trades.append({"sig": sig, "tr": tr, "ins": ins2, "fill_i": j, "struct": struct,
                       "verbreed": struct < info["min_sl"] - 1e-12, **info})
        if sig.group is not None:
            used.add(sig.group)
        pos_until = tr.exit_time

    for s in sorted(by_s):
        e = s + 1
        settle(s)
        if e >= n:
            continue
        cand = by_s[s]
        cnt["signalen"] += len(cand)
        if start is not None and idx[e] < start:
            continue
        if len({x.d for x in cand}) > 1:
            cnt["beide_richtingen"] += len(cand)
            continue
        t_e = idx[e]
        if pos_until is not None and t_e <= pos_until:
            cnt["positie_open"] += len(cand)
            continue
        if blackout(t_e) or after_friday_cut(t_e):
            cnt["geen_order_tijd"] += len(cand)
            continue
        placed = None
        for sig in cand:
            if sig.group is not None and sig.group in used:
                cnt["groep_gebruikt"] += 1
                continue
            a = A[s]
            if not np.isfinite(a) or not np.isfinite(a15[s]) or sig.kill <= e:
                cnt["ongeldig"] += 1
                continue
            buf = M.sp[e] + ins.sl_atr_buffer * a15[s]
            risk0 = sig.d * (sig.limit - (sig.anchor - sig.d * buf))          # structurele SL bij plaatsing
            if risk0 <= 0:
                cnt["ongeldig"] += 1
                continue
            if risk0 > 1.0 * a:
                cnt["sl_te_breed"] += 1
                continue
            msl = min_sl(pair, a)
            if sig.tp_cap is not None:
                room = sig.d * (sig.tp_cap - sig.limit)
                if room < (sig.min_rr or 0) * max(risk0, msl):
                    cnt["tp_te_klein"] += 1
                    continue
            placed = (sig, {"min_sl": msl, "risk0": risk0, "A": a,
                            "tp_begrensd": sig.tp_cap is not None and sig.d * (sig.tp_cap - sig.limit) < 1.5 * max(risk0, msl)})
            break
        if placed is None:
            continue
        if pend is not None:
            cnt["vervangen"] += 1
        sig, info = placed
        kind, j = resolve(sig, e, idx, M, c)
        pend = (sig, e, kind, j, info)
    settle(BIG)
    return trades, cnt
