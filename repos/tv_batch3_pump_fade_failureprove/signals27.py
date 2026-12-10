"""第二十七轮 · 信号：TradingView 第三批热门脚本，照原代码（Pine Script）复写，参数用作者的默认值。
作者：Profit_Through_Patience（[NM] Reversal Candles v01）、BigBeluga（Top G indicator）、
QuantSignalLabs（RSI Overbought/Oversold + Divergence Indicator）。只按算法重写，不含原代码。"""
import numpy as np, pandas as pd
import signals24 as S

def _s(x): return pd.Series(np.asarray(x, float))
def shift(x, k):
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if 0 < k < len(x): out[k:] = x[:len(x) - k]
    elif k == 0: out = x.copy()
    return out

def nm_reversal_short(H, L, C):
    cond = (L < shift(L, 1)) & (H > shift(H, 1)) & (C < H - (H - L) / 2)
    for k in range(2, 8):
        cond &= H > shift(H, k)
    return cond

def top_g(H, L, C, length=150):
    hi = _s(H).rolling(length, min_periods=length).max().to_numpy()
    lo = _s(L).rolling(length, min_periods=length).min().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        roc = 100 * (C - shift(C, 8)) / shift(C, 8)
        sd = _s(roc).rolling(200, min_periods=200).std(ddof=0).to_numpy()
        roc = roc / sd
    base = (H < hi) & (shift(H, 1) == shift(hi, 1))
    top = base & (shift(roc, 2) > 2) & (lo == shift(lo, 5))
    simple = base & ~top
    return top, simple

def pivot_high(x, left, right):
    """在第 t 根确认的拐点（中间那根是 t−right），中间那根必须严格高过左边 left 根和右边 right 根。"""
    x = np.asarray(x, float); N = len(x); out = np.zeros(N, bool)
    for t in range(left + right, N):
        c = x[t - right]
        win = np.concatenate([x[t - right - left: t - right], x[t - right + 1: t + 1]])
        if not np.isnan(c) and not np.isnan(win).any() and (c > win).all():
            out[t] = True
    return out

def rsi_bear_divergence(H, C, lbl=2, lbr=2, rmin=2, rmax=10):
    osc = S.rsi(C, 14)
    ph = pivot_high(osc, lbl, lbr)
    N = len(C); out = np.zeros(N, bool)
    osc_l, hi_l = shift(osc, lbr), shift(H, lbr)
    prev_osc = prev_hi = np.nan; last_ph = None
    for t in range(N):
        # _inRange(phFound[1])：距上一根为止最近一次拐点确认（phFound[1] 为真）的根数
        bars = (t - (last_ph + 1)) if last_ph is not None else None
        if ph[t]:
            in_range = bars is not None and rmin <= bars <= rmax
            if in_range and osc_l[t] < prev_osc and hi_l[t] > prev_hi:
                out[t] = True
            prev_osc, prev_hi, last_ph = osc_l[t], hi_l[t], t
    return out

SIGNALS = ["S0 触发就空", "N1 反转 K 线（[NM] Reversal Candles）", "G1 Top G 的 Top", "G2 Top G 的 v", "V1 RSI 看跌背离"]

def all_signals(w, i0):
    H, L, C = (w[k].to_numpy(float) for k in ("high", "low", "close"))
    N = len(C)
    s0 = np.zeros(N, bool); s0[i0] = True
    n1 = nm_reversal_short(H, L, C)
    g1, g2 = top_g(H, L, C)
    v1 = rsi_bear_divergence(H, C)
    return dict(zip(SIGNALS, [s0, n1, g1, g2, v1]))
