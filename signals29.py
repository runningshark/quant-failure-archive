"""第二十九轮 · 信号：TradingView 第五批热门脚本（换了一组搜索词），照原代码（Pine Script）复写，参数用作者的默认值。
作者：Saleh_Toodarvari（ENVELOPE RSI；Parabolic SAR + EMA 200 + MACD）、InvestyourAsset、mikailhs（DiGet）、BigBeluga、LOKEN94。
只按算法重写，不含原代码。"""
import numpy as np, pandas as pd
import signals24 as S

def _a(x): return np.asarray(x, float)
def sma(x, n): return pd.Series(_a(x)).rolling(n, min_periods=n).mean().to_numpy()
def shift(x, k):
    x = _a(x); out = np.full(len(x), np.nan)
    if 0 < k < len(x): out[k:] = x[:len(x) - k]
    return out

def _pine_recursive(x, n, step):
    """Pine 的 ema / rma：上一根是 na 时用 sma(x, n) 起头，否则递推。"""
    x = _a(x); s = sma(x, n); out = np.full(len(x), np.nan); prev = np.nan
    for i in range(len(x)):
        prev = s[i] if np.isnan(prev) else step(x[i], prev)
        out[i] = prev
    return out
def ema(x, n):
    a = 2.0 / (n + 1); return _pine_recursive(x, n, lambda v, p: a * v + (1 - a) * p)
def rma(x, n):
    return _pine_recursive(x, n, lambda v, p: (v + (n - 1) * p) / n)

def crossunder(a, b): return S.crossunder(a, b)
def crossover(a, b): return S.crossunder(b, a)
def cross(a, b): return crossover(a, b) | crossunder(a, b)

def cci(src, n):
    src = _a(src); m = sma(src, n)
    dev = pd.Series(src).rolling(n, min_periods=n).apply(lambda w: np.abs(w - w.mean()).mean(), raw=True).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        return (src - m) / (0.015 * dev)

def sar(H, L, C, start, inc, mx):
    """ta.sar，照 Pine 参考手册里的等价写法逐根递推。"""
    N = len(C); out = np.full(N, np.nan)
    result = maxmin = acc = np.nan; below = None
    for i in range(N):
        first = False
        if i == 1:
            if C[1] > C[0]: below, maxmin, result = True, H[1], L[0]
            else: below, maxmin, result = False, L[1], H[0]
            first = True; acc = start
        result = result + acc * (maxmin - result)
        if below is True:
            if result > L[i]:
                first = True; below = False; result = max(H[i], maxmin); maxmin = L[i]; acc = start
        elif below is False:
            if result < H[i]:
                first = True; below = True; result = min(L[i], maxmin); maxmin = H[i]; acc = start
        if not first:
            if below is True and H[i] > maxmin:
                maxmin = H[i]; acc = min(acc + inc, mx)
            elif below is False and L[i] < maxmin:
                maxmin = L[i]; acc = min(acc + inc, mx)
        if below is True:
            result = min(result, L[i - 1])
            if i > 1: result = min(result, L[i - 2])
        elif below is False:
            result = max(result, H[i - 1])
            if i > 1: result = max(result, H[i - 2])
        out[i] = result
    return out

def envelope_rsi_sell(O, H, L, C, n=8, pct=0.22, rsi_n=8, ob=80):
    src = (H + L) / 2
    up = sma(src, n) * (1 + pct / 100.0)
    r = S.rsi(src, rsi_n)
    cross_sell = crossunder(C, up)
    cond = (r > ob) & (cross(L, up) | cross(C, up) | cross(H, up) | cross(O, up))
    return cross_sell & cond

def sar_ema_macd_sell(O, H, L, C):
    s = sar(H, L, C, 0.02, 0.02, 0.2)
    e200 = ema(C, 200)
    macd = ema(C, 12) - ema(C, 26); sig = ema(macd, 9); delta = macd - sig
    bearish = (O + H + L + C) / 4 < e200
    return (s > H) & crossunder(delta, np.zeros(len(C))) & bearish

def ma_cross_short(C): return crossunder(sma(C, 12), sma(C, 26))

def diget_rsi_cci_sell(H, L, C):
    r = S.rsi(C, 14); c = cci((H + L + C) / 3, 14)
    return crossunder(r, np.full(len(C), 70.0)) & crossunder(c, np.full(len(C), 100.0))

def bigbeluga_sar_down(H, L, C): return crossunder(C, sar(H, L, C, 0.01, 0.004, 1.0))

def loken(C, V):
    def f(sens, n, base):
        x = sens * (S.rsi(C, n) - base)
        return np.where(x > 20, 20.0, np.where(x < 0, 0.0, x))   # NaN 保持 NaN
    bank, hot = f(1.5, 50, 50), f(0.7, 40, 30)
    bank = np.where(np.isnan(S.rsi(C, 50)), np.nan, bank); hot = np.where(np.isnan(S.rsi(C, 40)), np.nan, hot)
    hotma = ema((rma(hot, 2) * 34 + rma(hot, 7) * 33 + rma(hot, 31) * 33) / 100, 2)
    bankma = (sma(bank, 2) * 70 + ema(bank, 7) * 20 + ema(bank, 31) * 10) / 100
    hotsignal, banksignal = rma(hotma, 2), rma(bankma, 4)
    x = (hot * 10 + hotma * 35 + hotsignal * 15 + bankma * 35 + banksignal * 5) / 100
    with np.errstate(divide="ignore", invalid="ignore"):
        hbma = (x * V) / V                                            # vwma(x, 1)
    lowamp = bank / 2 + bank / 3 + bank / 4 + bank / 5 + bank / 6 + bank / 7
    lowampsignal = ema(lowamp, 31)
    k85 = np.full(len(C), 8.5)
    bearish = crossunder(bank, k85) & (hot < 18) & (bankma < banksignal) & (hotma < hotsignal) & (bank < 5)
    greed = crossover(lowampsignal, hbma) & (lowampsignal > 12) & (bank > 8.5)
    return bearish, greed

SIGNALS = ["S0 触发就空", "V1 ENVELOPE RSI Sell", "P1 SAR + EMA200 + MACD Sell", "M1 均线死叉（InvestYourAsset）",
           "D1 RSI & CCI SELL（DiGet）", "B1 BigBeluga SAR 转空", "L1 LOKEN Bearish", "L2 LOKEN Sell"]

def all_signals(w, i0):
    O, H, L, C, V = (w[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    N = len(C); s0 = np.zeros(N, bool); s0[i0] = True
    l1, l2 = loken(C, V)
    return dict(zip(SIGNALS, [s0, envelope_rsi_sell(O, H, L, C), sar_ema_macd_sell(O, H, L, C), ma_cross_short(C),
                              diget_rsi_cci_sell(H, L, C), bigbeluga_sar_down(H, L, C), l1, l2]))
