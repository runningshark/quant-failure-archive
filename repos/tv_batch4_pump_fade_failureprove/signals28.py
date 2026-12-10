"""第二十八轮 · 信号：TradingView 第四批热门脚本，照原代码（Pine Script）复写，参数用作者的默认值。
作者：StrategicalCharts（Reversal Indicator）、ceyhun（Top Bottom）、AlgoAlpha（Reversal Signals & Trailing Stop）、
Fun_Trades（Reversal Indicator）、umur.ozkul（Golden Ratio Fibonacci Multipliers Top Detector）。只按算法重写，不含原代码。"""
import math
import numpy as np, pandas as pd
import signals24 as S

def _s(x): return pd.Series(np.asarray(x, float))
def sma(x, n): return _s(x).rolling(n, min_periods=n).mean().to_numpy()
def shift(x, k):
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if 0 < k < len(x): out[k:] = x[:len(x) - k]
    return out
def wma(x, n):
    w = np.arange(1, n + 1, dtype=float)
    return _s(x).rolling(n, min_periods=n).apply(lambda a: (a * w).sum() / w.sum(), raw=True).to_numpy()
def hma(x, n):
    return wma(2 * wma(x, n // 2) - wma(x, n), int(round(math.sqrt(n))))

def boll_reversal(O, H, L, C, n=19, mult=2.0):
    basis = sma(C, n); dev = mult * _s(C).rolling(n, min_periods=n).std(ddof=0).to_numpy(); up = basis + dev
    e1 = (shift(H, 1) > shift(up, 1)) & (shift(C, 1) > shift(O, 1)) & (C < up) & (C < O)
    e2 = (shift(H, 2) > shift(up, 2)) & (shift(C, 2) > shift(O, 2)) & (shift(C, 1) < shift(up, 1)) & (shift(C, 1) < shift(O, 1)) & (C < shift(L, 1))
    return e1, e2

def barssince(cond):
    out = np.full(len(cond), np.nan); last = None
    for t, c in enumerate(cond):
        if c: last = t
        if last is not None: out[t] = t - last
    return out

def top_bottom_sell(H, L, per=14):
    hh1 = shift(_s(H).rolling(per, min_periods=per).max().to_numpy(), 1)
    hhp = shift(_s(H).rolling(per, min_periods=per).max().to_numpy(), per)
    ll1 = shift(_s(L).rolling(per, min_periods=per).min().to_numpy(), 1)
    llp = shift(_s(L).rolling(per, min_periods=per).min().to_numpy(), per)
    loc2 = (H > hh1) & (H >= hhp)
    loc = (L < ll1) & (L <= llp)
    top, bottom = barssince(loc2), barssince(loc)
    return (bottom < top) & (shift(bottom, 1) >= shift(top, 1))

def pct_nearest_rank(a, p):
    if not a: return np.nan
    s = sorted(a); r = math.ceil(p / 100 * len(s))
    return s[max(r, 1) - 1]

def algoalpha_trailing(O, H, L, C, mid_len=50, mem=50, pct=90, bmult=2.0, atr_len=14, trail_mult=2.1, inval=2):
    N = len(C); out = np.zeros(N, bool)
    mid = hma(C, mid_len); atr = S.rma(S.true_range(H, L, C), atr_len)
    bull_b = bear_b = 0.0; bull_m = []; bear_m = []
    tdir = 0; last = 0; trail = np.nan; outside = 0
    for t in range(N):
        while len(bull_m) > mem: bull_m.pop()
        while len(bear_m) > mem: bear_m.pop()
        d = 1 if C[t] > O[t] else -1; body = abs(C[t] - O[t])
        if d < 0:
            if bull_b > 0: bull_m.insert(0, bull_b)
            bull_b = 0.0
        else:
            bull_b += body
        if d > 0:
            if bear_b > 0: bear_m.insert(0, bear_b)
            bear_b = 0.0
        else:
            bear_b += body
        up = pct_nearest_rank(bull_m, pct) * bmult + mid[t]
        lo = mid[t] - pct_nearest_rank(bear_m, pct) * bmult
        inside = (C[t] >= lo) and (C[t] <= up)
        bull_rej = inside and L[t] < lo
        bear_rej = inside and H[t] > up
        up_src = mid[t] + (up - mid[t]) * trail_mult
        lo_src = mid[t] - (mid[t] - lo) * trail_mult
        can = tdir == 0
        bull_sig = can and bull_rej and last != 1 and ((not bear_rej) or C[t] >= O[t])
        bear_sig = can and bear_rej and last != -1 and ((not bull_rej) or C[t] < O[t])
        if bull_sig:
            tdir, last, outside = 1, 1, 0
            dist = max(mid[t] - lo_src, atr[t] * trail_mult)
            trail = min(mid[t] - dist, L[t])
        elif bear_sig:
            tdir, last, outside = -1, -1, 0
            dist = max(up_src - mid[t], atr[t] * trail_mult)
            trail = max(mid[t] + dist, H[t])
            out[t] = True
        elif tdir == 1:
            trail = max(trail, lo_src) if not np.isnan(lo_src) else trail
            outside = outside + 1 if L[t] < trail else 0
            if outside >= inval: tdir, trail, outside = 0, np.nan, 0
        elif tdir == -1:
            trail = min(trail, up_src) if not np.isnan(up_src) else trail
            outside = outside + 1 if H[t] > trail else 0
            if outside >= inval: tdir, trail, outside = 0, np.nan, 0
        else:
            trail = np.nan
    return out

def funtrades_sell(O, C):
    r = S.rsi(C, 14); e = S.ema(C, 50)
    return (r > 70) & (C < O) & (C < shift(O, 1)) & (C > e)

def golden_top(C):
    s111, s350 = sma(C, 111), sma(C, 350)
    x2 = 2 * s350
    return (x2 < s111) & (shift(x2, 1) >= shift(s111, 1))

SIGNALS = ["S0 触发就空", "E1 布林反转 R", "E2 布林反转确认", "K1 Top Bottom SELL", "TS1 AlgoAlpha 反转（跟踪止损版）", "F1 Fun_Trades Sell", "P1 黄金比例见顶（Pi 周期顶）"]

def all_signals(w, i0):
    O, H, L, C = (w[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    N = len(C)
    s0 = np.zeros(N, bool); s0[i0] = True
    e1, e2 = boll_reversal(O, H, L, C)
    k1 = top_bottom_sell(H, L)
    ts1 = algoalpha_trailing(O, H, L, C)
    f1 = funtrades_sell(O, C)
    p1 = golden_top(C)
    return dict(zip(SIGNALS, [s0, e1, e2, k1, ts1, f1, p1]))
