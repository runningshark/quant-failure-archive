# -*- coding: utf-8 -*-
"""第六十七轮：事件表和 1 分钟线。只负责读数据、找事件、按规则走一笔交易，不做判定。"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
MIN, HOUR, DAY = 60000, 3600000, 86400000
TH = -0.005                                         # 极端负费率：一次结算 ≤ −0.5%（网上统计的口径）
_F, _M = {}, {}


def funding(sym):
    if sym not in _F:
        d = pd.read_csv(os.path.join(D, "funding", sym + ".csv"))
        d = d.dropna(subset=["last_funding_rate"])
        t = (d.calc_time.values.astype(np.int64) // MIN) * MIN               # 结算时刻取整到分钟
        o = np.argsort(t, kind="stable"); t, r = t[o], d.last_funding_rate.values.astype(float)[o]
        keep = np.r_[t[1:] != t[:-1], True]; _F[sym] = (t[keep], r[keep])      # 同一分钟有两条的（先是 0 的占位、再是真正的费率），留后一条
    return _F[sym]


def bars(sym):
    """这个合约下载到的全部 1 分钟线（几个月拼起来），按时间排序。"""
    if sym not in _M:
        fs = sorted(f for f in os.listdir(os.path.join(D, "m1")) if f.rsplit("_", 1)[0] == sym)
        parts = [np.load(os.path.join(D, "m1", f)) for f in fs]
        if not parts:
            _M[sym] = None
        else:
            t = np.concatenate([p["t"] for p in parts]); o = np.argsort(t, kind="stable"); t = t[o]; keep = np.r_[True, t[1:] != t[:-1]]
            _M[sym] = {k: np.concatenate([p[k] for p in parts])[o][keep] for k in ("t", "o", "h", "l", "c", "qv")}
    return _M[sym]


def price_at(B, t):
    """t 这一分钟开始那一根的开盘价（没有这一根就 NaN）。"""
    i = np.searchsorted(B["t"], t)
    return B["o"][i] if i < len(B["t"]) and B["t"][i] == t else np.nan


def close_before(B, t):
    """t 之前最后一根已经收完的 1 分钟线的收盘价（要在 t 前 10 分钟以内）。"""
    i = np.searchsorted(B["t"], t) - 1
    return B["c"][i] if i >= 0 and t - B["t"][i] <= 10 * MIN else np.nan


def events():
    """所有 ≤ −0.5% 的结算，附上：结算前 1 分钟往前 24 小时的涨幅、这一段（和上一次极端负费率隔 3 天以上算新的一段）里的第几次。"""
    rows = []
    for f in sorted(os.listdir(os.path.join(D, "funding"))):
        sym = f[:-4]; t, r = funding(sym); idx = np.flatnonzero(r <= TH)
        if not len(idx): continue
        B = bars(sym); prev = -10 ** 18; k = 0
        for i in idx:
            T = t[i]; k = 0 if T - prev > 3 * DAY else k + 1; prev = T
            p0, p24 = (close_before(B, T - MIN), close_before(B, T - MIN - DAY)) if B is not None else (np.nan, np.nan)      # 用结算前 1 分钟那一刻已经知道的价格
            rows.append(dict(sym=sym, t=int(T), fr=float(r[i]), nth=k, pump24=p0 / p24 - 1 if p24 > 0 else np.nan))
    e = pd.DataFrame(rows); e["date"] = pd.to_datetime(e.t, unit="ms"); return e


def trade(sym, T, side, enter, hold, fee=0.001):
    """side=+1 做多、−1 做空，名义 1 倍，不设止损。enter="before"：结算前 1 分钟那一根的开盘价进场（这一次结算的资金费算在内）；"after"：结算那一分钟开始的那一根开盘价进场（这一次不算）。
    hold：从结算时刻算起，持有到 T + hold 那一分钟开始的那一根开盘价平仓。持有期间每次结算都按方向收付资金费。返回 dict（缺数据返回 None）。"""
    B = bars(sym)
    if B is None: return None
    te = T - MIN if enter == "before" else T; tx = T + hold
    pe, px = price_at(B, te), price_at(B, tx)
    if not (pe > 0 and px > 0): return None
    ft, fr = funding(sym)
    a = np.searchsorted(ft, te, side="right"); b = np.searchsorted(ft, tx, side="left")       # 进场以后、平仓之前（含 T 本身，若 before）
    fsum = float(fr[a:b].sum()) if enter == "before" else float(fr[np.searchsorted(ft, T, side="right"):b].sum())
    i0, i1 = np.searchsorted(B["t"], te), np.searchsorted(B["t"], tx)
    worst = (B["l"][i0:i1].min() / pe - 1) if side > 0 else (B["h"][i0:i1].max() / pe - 1)
    gross = side * (px / pe - 1)
    return dict(gross=gross, fund=-side * fsum, cost=2 * fee, net=gross - side * fsum - 2 * fee, adverse=-side * worst if side > 0 else worst, bars=int(i1 - i0), exp_bars=int((tx - te) // MIN))


def trade_at(sym, T, side, enter, hold, fee, delay):
    """晚 delay 毫秒进场（压力测试），平仓时刻不变。"before" 晚 1 分钟就是结算那一刻进场，这一次的资金费拿不到。"""
    B = bars(sym)
    if B is None: return None
    te = (T - MIN if enter == "before" else T) + delay; tx = T + hold
    pe, px = price_at(B, te), price_at(B, tx)
    if not (pe > 0 and px > 0) or tx <= te: return None
    ft, fr = funding(sym); b = np.searchsorted(ft, tx, side="left")
    a = np.searchsorted(ft, te, side="left") if te < T else np.searchsorted(ft, te, side="right")      # 结算那一刻或之后才进场的，这一次资金费拿不到
    fsum = float(fr[a:b].sum())
    i0, i1 = np.searchsorted(B["t"], te), np.searchsorted(B["t"], tx)
    worst = (B["l"][i0:i1].min() / pe - 1) if side > 0 else (B["h"][i0:i1].max() / pe - 1)
    return dict(gross=side * (px / pe - 1), fund=-side * fsum, cost=2 * fee, net=side * (px / pe - 1) - side * fsum - 2 * fee, adverse=-worst if side > 0 else worst, bars=int(i1 - i0), exp_bars=int((tx - te) // MIN))
