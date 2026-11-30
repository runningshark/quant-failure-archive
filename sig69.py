# -*- coding: utf-8 -*-
"""第六十九轮：按一篇网文的思路（“只有 CVD 和订单簿失衡两个信号有用，两个一致才进场”）写成规则。Bybit BTCUSDT、ETHUSDT 永续，逐笔成交 + 盘口。
每分钟结束时判断一次，只用到这一分钟为止的数据。规则见《事先登记_第六十九轮.md》。"""
import datetime as dt, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); NPZ = os.path.join(HERE, "data", "npz")
SYMS = ("BTCUSDT", "ETHUSDT")
DAYS = ["%s-10" % m for m in ("2025-11", "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10")]
MIN = 60000
nxt = lambda d: (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
_C = {}


def minutes(sym, d):
    """这一天每分钟一行：buy、sell（主动买、卖的数量）、c（最后一笔成交价，没有成交沿用上一分钟）、cvd（当天累计的 买 − 卖）、obi（这一分钟里每次盘口推送后前 10 档 (买量 − 卖量) ÷ (买量 + 卖量) 的平均）。"""
    if (sym, d) in _C: return _C[(sym, d)]
    a = np.load(os.path.join(NPZ, "tr_%s_%s.npz" % (sym, d))); b = np.load(os.path.join(NPZ, "ob_%s_%s.npz" % (sym, d)))
    t, p, q, s = a["t"], a["p"], a["q"], a["s"].astype(float); t0 = int(pd.Timestamp(d).value // 10 ** 6)
    m = ((t - t0) // MIN).astype(np.int64); ok = (m >= 0) & (m < 1440)
    buy = np.bincount(m[ok], (q * (s > 0))[ok], 1440); sell = np.bincount(m[ok], (q * (s < 0))[ok], 1440)
    last = np.searchsorted(t, t0 + (np.arange(1440) + 1) * MIN) - 1
    c = np.where(last >= 0, p[np.maximum(last, 0)], np.nan)
    tot = b["bv"] + b["av"]; imb = np.where(tot > 0, (b["bv"] - b["av"]) / np.where(tot > 0, tot, 1), 0.0)
    mo = ((b["t"] - t0) // MIN).astype(np.int64); ok2 = (mo >= 0) & (mo < 1440)
    cnt = np.bincount(mo[ok2], minlength=1440); sm = np.bincount(mo[ok2], imb[ok2], 1440)
    obi = np.where(cnt > 0, sm / np.maximum(cnt, 1), np.nan)
    _C[(sym, d)] = dict(t0=t0, buy=buy, sell=sell, c=c, cvd=np.cumsum(buy - sell), obi=obi)
    return _C[(sym, d)]


def sig_agree(M, w=15, dth=0.10, oth=0.20, use_cvd=True, use_obi=True):
    """A：最近 w 分钟 (主动买 − 主动卖) ÷ 成交量 的绝对值 ≥ dth，最近 1 分钟的订单簿失衡绝对值 ≥ oth，两个同方向：顺着做。返回每分钟的方向（0 = 没有）。"""
    cb = np.concatenate([[0.0], np.cumsum(M["buy"])]); cs = np.concatenate([[0.0], np.cumsum(M["sell"])]); out = np.zeros(1440, np.int64)
    for k in range(59, 1440):
        B = cb[k + 1] - cb[k + 1 - w]; S = cs[k + 1] - cs[k + 1 - w]
        if B + S <= 0 or not M["obi"][k] == M["obi"][k]: continue
        r = (B - S) / (B + S); o = M["obi"][k]
        dc = (1 if r >= dth else (-1 if r <= -dth else 0)) if use_cvd else 0
        do = (1 if o >= oth else (-1 if o <= -oth else 0)) if use_obi else 0
        if use_cvd and use_obi: out[k] = dc if (dc != 0 and dc == do) else 0
        else: out[k] = dc if use_cvd else do
    return out


def sig_div(M, look=60, gap=5, oth=0.20, use_obi=True):
    """B：CVD 背离。这一分钟的收盘价高过之前 look 分钟（不含最近 gap 分钟）里的最高收盘价，而 CVD 低于那个最高点当时的 CVD：看空；低点对称看多。再要求订单簿失衡同方向（绝对值 ≥ oth）。"""
    c, cvd, obi = M["c"], M["cvd"], M["obi"]; out = np.zeros(1440, np.int64)
    for k in range(look, 1440):
        seg = c[k - look:k - gap + 1]
        if not (c[k] == c[k]) or np.isnan(seg).any(): continue
        j = k - look + int(np.argmax(seg)); i = k - look + int(np.argmin(seg)); d = 0
        if c[k] > c[j] and cvd[k] < cvd[j]: d = -1
        elif c[k] < c[i] and cvd[k] > cvd[i]: d = 1
        if d and use_obi and not (obi[k] == obi[k] and d * obi[k] >= oth): d = 0
        out[k] = d
    return out


def two_days(sym, d):
    a = np.load(os.path.join(NPZ, "tr_%s_%s.npz" % (sym, d))); b = np.load(os.path.join(NPZ, "tr_%s_%s.npz" % (sym, nxt(d))))
    return np.concatenate([a["t"], b["t"]]), np.concatenate([a["p"], b["p"]])


def trades(sym, d, sig, hold=15, fee=0.00055, delay_ms=0, one=True):
    """每分钟结束后的第一笔成交价进场（市价），拿 hold 分钟后按当时的成交价平仓。一次一单：持仓期间的信号不做。"""
    M = minutes(sym, d); T, P = two_days(sym, d); rows = []; busy = -1
    for k in np.flatnonzero(sig):
        te = M["t0"] + (k + 1) * MIN + delay_ms
        if one and te < busy: continue
        e = int(np.searchsorted(T, te)); x = int(np.searchsorted(T, te + hold * MIN))
        if x >= len(T): continue
        g = sig[k] * (P[x] / P[e] - 1); rows.append(dict(sym=sym, day=d, k=int(k), d=int(sig[k]), gross=g, net=g - 2 * fee)); busy = te + hold * MIN
    return pd.DataFrame(rows)
