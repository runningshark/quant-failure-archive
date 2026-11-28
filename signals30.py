"""第三十轮 · 信号：TradingView 第六批热门脚本（第二组搜索词，收藏 1,000–2,000），照原代码（Pine Script）复写，参数用作者的默认值。
作者：Pridarasx（EWO,RSI advanced Signals Strategy）、am-solaris（Custom Buy and Sell Signal）、profitprotrading（Pump and Dump Candles）、
EdgeTerminal（Cointegration Buy and Sell Signals）。只按算法重写，不含原代码。"""
import numpy as np, pandas as pd
import signals24 as S
import signals29 as P          # Pine 写法的 sma / ema / rma / crossover / crossunder

def _a(x): return np.asarray(x, float)
def shift(x, k=1): return P.shift(x, k)
def bshift(b, k=1):
    b = np.asarray(b, bool); out = np.zeros(len(b), bool)
    if 0 < k < len(b): out[k:] = b[:-k]
    return out
def rmax(x, n): return pd.Series(_a(x)).rolling(n, min_periods=n).max().to_numpy()
def rmin(x, n): return pd.Series(_a(x)).rolling(n, min_periods=n).min().to_numpy()
def rsum(x, n): return pd.Series(_a(x)).rolling(n, min_periods=n).sum().to_numpy()
def stdev(x, n): return pd.Series(_a(x)).rolling(n, min_periods=n).std(ddof=0).to_numpy()

def mfi(src, V, n=14):
    """ta.mfi，照 Pine 参考手册：上一根比较是 na 时两边都算进去。"""
    src = _a(src); ch = src - shift(src, 1)
    up = np.where(ch <= 0, 0.0, src); lo = np.where(ch >= 0, 0.0, src)
    upper, lower = rsum(V * up, n), rsum(V * lo, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 100.0 - 100.0 / (1.0 + upper / lower)

def ewo_rsi_short(O, H, L, C, V):
    hl2 = (H + L) / 2
    ewo = P.sma(hl2, 5) - P.sma(hl2, 34); ewo1 = shift(ewo, 1)
    r = S.rsi(C, 14); m = mfi((H + L + C) / 3, V, 14)
    vol_ok = V > P.sma(V, 20) * 0.8
    breaking = C > shift(rmax(H, 10), 1)
    k40, k60 = np.full(len(C), 40.0), np.full(len(C), 60.0)
    raw_buy0 = P.crossover(r, k40) & (m > 30) & (ewo > ewo1) & vol_ok
    raw_sell = P.crossunder(r, k60) & (m < 70) & (ewo < ewo1) & vol_ok
    out = np.zeros(len(C), bool); oversold = False; last = 0
    for t in range(len(C)):
        if r[t] < 30: oversold = True
        rb = bool(raw_buy0[t]) and (bool(breaking[t]) or oversold)
        if rb: oversold = False
        if rb and last != 1: last = 1
        if raw_sell[t] and last != -1:
            out[t] = True; last = -1
    return out

def body_rsi_sell(O, H, L, C, V):
    r = S.rsi(C, 14)
    bull, bear = C > O, C < O
    body, prev = O - C, shift(C, 1) - shift(O, 1)
    body_ok = (body >= 0.9 * prev) & (body <= 9 * prev)
    hv, lv = shift(rmax(V, 24), 1), shift(rmin(V, 24), 1)
    vol_ok = V > (hv + lv) / 2 * 1.05
    return bshift(bull, 1) & bear & body_ok & (r > 60) & (r < 100) & vol_ok

def dump_candle(H, L, C):
    atr = S.rma(S.true_range(H, L, C), 14)
    return (H - L >= atr * 1.9) & (C < shift(C, 1))

def linreg(x, n):
    """ta.linreg(x, n, 0)：最近 n 根做最小二乘，取当根（最右端）的回归值。"""
    x = _a(x); j = np.arange(len(x), dtype=float)
    s0, s1 = rsum(x, n), rsum(j * x, n)
    start = j - n + 1
    sum_kx = s1 - start * s0                        # Σ k·x，k = 0..n-1
    mk, vk = (n - 1) / 2.0, (n * n - 1) / 12.0
    slope = (sum_kx / n - mk * s0 / n) / vk
    return s0 / n + slope * ((n - 1) - mk)

def cointegration_sell(C, z_n=100, pct=90.0, cooldown=10):
    e14, e60 = P.ema(C, 14), P.ema(C, 60)
    spread = e14 - (linreg(e60, z_n) + linreg(e14, z_n))
    with np.errstate(divide="ignore", invalid="ignore"):
        ns = spread / stdev(C, 20)
        z = (ns - P.sma(ns, z_n)) / stdev(ns, z_n)
    zs = pd.Series(z)
    zmax = zs.rolling(z_n, min_periods=z_n).quantile(pct / 100, interpolation="linear").to_numpy()
    zmin = zs.rolling(z_n, min_periods=z_n).quantile(1 - pct / 100, interpolation="linear").to_numpy()
    zroc = z - shift(z, 1)
    corr = pd.Series(e14).rolling(30, min_periods=30).corr(pd.Series(e60)).to_numpy()
    rv = stdev(spread, 20); stat = rv < rmin(rv, 20) * 1.5
    raw_buy = (z < zmin) & (zroc > 0) & (corr > 0.7) & stat
    raw_sell = (z > zmax) & (zroc < 0) & (corr > 0.7) & stat
    out = np.zeros(len(C), bool); last = ""; last_bar = None
    for t in range(len(C)):
        ok_gap = last_bar is None or t - last_bar >= cooldown
        buy = bool(raw_buy[t]) and last != "Buy" and ok_gap
        sell = bool(raw_sell[t]) and last != "Sell" and ok_gap
        if buy: last, last_bar = "Buy", t
        if sell: last, last_bar = "Sell", t; out[t] = True
    return out

SIGNALS = ["S0 触发就空", "W1 EWO + RSI 开空", "C1 实体比 + RSI 卖出", "U1 dump K 线", "Z1 协整 Sell"]

def all_signals(w, i0):
    O, H, L, C, V = (w[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    N = len(C); s0 = np.zeros(N, bool); s0[i0] = True
    return dict(zip(SIGNALS, [s0, ewo_rsi_short(O, H, L, C, V), body_rsi_sell(O, H, L, C, V), dump_candle(H, L, C), cointegration_sell(C)]))
