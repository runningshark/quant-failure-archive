# -*- coding: utf-8 -*-
"""第五十七轮（周线指标）、第五十八轮（长期估值带）的仓位（公开的版本只留失败的 4 条：牛市支撑带、周线 RSI、幂律通道、200 周均线热力图）。BTC 每日价格用 Coin Metrics 社区数据（和第十六轮同一份文件）。
约定和第十六轮相同：pos[k] 是第 k 天收盘时的仓位（1 满仓，0 空仓），第二天吃到；收盘时只看 lag 天以前（默认前一天）为止的指标。"""
import math
import numpy as np
import pandas as pd
import sim16 as Z

_B = {}


def btc(start):
    if start not in _B:
        Z.START = pd.Timestamp(start); _B[start] = Z.load()
    return _B[start]


# ---------------- 周线 ----------------

def weekly(B):
    """周线收盘 = 每个周日那天的价格。返回 (周日在日线里的位置, 周收盘价)。"""
    idx = np.flatnonzero(B.days.weekday.values == 6)
    return idx, B.P[idx]


def w_sma(w, k):
    out = np.full(len(w), np.nan)
    for t in range(k - 1, len(w)):
        out[t] = math.fsum(w[t - k + 1:t + 1].tolist()) / k
    return out


def w_ema(w, k):
    """第 k 周取前 k 周的平均，之后 α = 2 ÷ (k + 1)。"""
    out = np.full(len(w), np.nan); a = 2.0 / (k + 1)
    for t in range(k - 1, len(w)):
        out[t] = math.fsum(w[:k].tolist()) / k if t == k - 1 else a * w[t] + (1.0 - a) * out[t - 1]
    return out


def w_rsi(w, n=14):
    """Wilder 的 RSI：前 n 次涨跌取简单平均，之后每次 = (前值 × (n − 1) + 这次) ÷ n。"""
    out = np.full(len(w), np.nan); d = np.diff(w); up, dn = np.maximum(d, 0.0), np.maximum(-d, 0.0)
    if len(d) < n:
        return out
    au, ad = up[:n].mean(), dn[:n].mean()
    for t in range(n, len(w)):
        if t > n:
            au, ad = (au * (n - 1) + up[t - 1]) / n, (ad * (n - 1) + dn[t - 1]) / n
        out[t] = 100.0 if ad == 0 else 100.0 - 100.0 / (1.0 + au / ad)
    return out


def to_daily(B, idx, sw, lag):
    """周线状态 sw（NaN 当空仓）落到每一天：第 t 天收盘时用“不晚于第 t−lag 天的最后一个周日”的状态。"""
    pos = np.zeros(B.n - B.i0)
    for k, t in enumerate(range(B.i0, B.n)):
        j = int(np.searchsorted(idx, t - lag, side="right")) - 1
        pos[k] = sw[j] if j >= 0 and sw[j] == sw[j] else 0.0
    return pos


def keep_state(on, off):
    """on 为真变满仓，off 为真变空仓，都不是就保持；一开始空仓。"""
    st, out = 0.0, np.zeros(len(on))
    for t in range(len(on)):
        if on[t]:
            st = 1.0
        elif off[t]:
            st = 0.0
        out[t] = st
    return out


def pos_band(B, mode="both", confirm=1, lag=1):
    """牛市支撑带：周收盘在 20 周均线和 21 周指数均线两条线上方就满仓，在两条线下方就空仓，夹在中间保持。confirm=2：要连续两周。"""
    idx, w = weekly(B); s, e = w_sma(w, 20), w_ema(w, 21)
    hi = np.maximum(s, e) if mode == "both" else (s if mode == "sma" else e)
    lo = np.minimum(s, e) if mode == "both" else hi
    with np.errstate(invalid="ignore"):
        on, off = w > hi, w < lo
    if confirm == 2:
        on = on & np.concatenate([[False], on[:-1]]); off = off & np.concatenate([[False], off[:-1]])
    return to_daily(B, idx, keep_state(on, off), lag)


def pos_rsi(B, n=14, hi=50.0, lo=50.0, lag=1):
    """周线 RSI 高于 hi 满仓，低于 lo 空仓（hi = lo = 50 时就是“在 50 上方就持有”）。"""
    idx, w = weekly(B); r = w_rsi(w, n)
    with np.errstate(invalid="ignore"):
        return to_daily(B, idx, keep_state(r > hi, r <= lo), lag)


# ---------------- 长期估值带 ----------------

def expanding_rank(x, min_n=365):
    """out[t] = 到第 t 天为止（含当天）有值的 x 里，不大于 x[t] 的占多少；有值的不到 min_n 个时是 NaN。"""
    out = np.full(len(x), np.nan); seen = []
    import bisect
    for t in range(len(x)):
        v = x[t]
        if v == v:
            bisect.insort(seen, v)
            if len(seen) >= min_n:
                out[t] = bisect.bisect_right(seen, v) / len(seen)
    return out


def x_powerlaw(B, min_n=365):
    """幂律通道：每天用到当天为止的全部数据，把 log10(价格) 对 log10(距 2009-01-03 的天数) 重新做一次最小二乘回归；返回当天的 log10(价格) − 回归值。"""
    d = np.log10((B.days - pd.Timestamp("2009-01-03")).days.values.astype(float)); y = np.log10(B.P)
    out = np.full(B.n, np.nan)
    n = np.arange(1, B.n + 1, dtype=float); sx, sy, sxx, sxy = np.cumsum(d), np.cumsum(y), np.cumsum(d * d), np.cumsum(d * y)
    for t in range(min_n - 1, B.n):
        det = n[t] * sxx[t] - sx[t] ** 2; b = (n[t] * sxy[t] - sx[t] * sy[t]) / det; a = (sy[t] - b * sx[t]) / n[t]
        out[t] = y[t] - (a + b * d[t])
    return out


def x_heat(B, span=30):
    """200 周均线热力图：200 周（1400 天）均线最近 30 天涨了百分之几。"""
    m = Z.sma(B, 1400); out = np.full(B.n, np.nan)
    out[span:] = m[span:] / m[:-span] - 1.0
    return out


XF = {"powerlaw": x_powerlaw, "heat": x_heat}


def pos_rank(B, kind, lo=0.2, hi=0.8, lag=1):
    """指标在自己到当天为止的历史里排到前 (1 − hi) 就空仓，排到后 lo 就满仓，中间保持；一开始满仓（和第十六轮相同）。"""
    key = ("rk", kind)
    if key not in B._ma:
        B._ma[key] = expanding_rank(XF[kind](B))
    r = B._ma[key]
    return Z.run_state(B, lambda q: r[q] >= hi, lambda q: r[q] <= lo, lag)
