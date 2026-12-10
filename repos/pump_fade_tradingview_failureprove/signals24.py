"""第二十四轮 · 信号：照 TradingView 脚本的原代码（Pine Script）复写，参数用作者的默认值。
脚本作者：AlgoAlpha（Liquidation Reversal Signals，MPL 2.0）、upslidedown（%R Trend Exhaustion）、
veryfid（Boom Hunter）、ChartingCycles（Exhaustion Signal）。这里只按算法重写，不含原代码。"""
import math
import numpy as np, pandas as pd

# ---------- 基础（和 TradingView 的 ta.* 一致） ----------
def sma(x, n):
    return pd.Series(x).rolling(n, min_periods=n).mean().to_numpy()

def stdev_pop(x, n):
    return pd.Series(x).rolling(n, min_periods=n).std(ddof=0).to_numpy()

def ema(x, n):
    return pd.Series(x).ewm(alpha=2.0 / (n + 1), adjust=False).mean().to_numpy()

def rma(x, n):
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    ok = np.flatnonzero(~np.isnan(x))
    if len(ok) < n: return out
    s = ok[0]
    out[s + n - 1] = x[s:s + n].mean()
    for i in range(s + n, len(x)):
        out[i] = out[i - 1] + (x[i] - out[i - 1]) / n
    return out

def rsi(C, n=14):
    ch = np.diff(C, prepend=np.nan)
    up = rma(np.where(np.isnan(ch), np.nan, np.maximum(ch, 0)), n)
    dn = rma(np.where(np.isnan(ch), np.nan, np.maximum(-ch, 0)), n)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = 100 - 100 / (1 + up / dn)
    r = np.where(dn == 0, 100.0, np.where(up == 0, 0.0, r))
    return np.where(np.isnan(up) | np.isnan(dn), np.nan, r)

def true_range(H, L, C):
    pc = np.concatenate([[np.nan], C[:-1]])
    tr = np.fmax(H - L, np.fmax(np.abs(H - pc), np.abs(L - pc)))
    tr[0] = H[0] - L[0]
    return tr

def supertrend(H, L, C, factor, n):
    """ta.supertrend(factor, n)：返回方向，-1 是多头（上升），1 是空头。"""
    atr = rma(true_range(H, L, C), n)
    src = (H + L) / 2
    up0, lo0 = src + factor * atr, src - factor * atr
    N = len(C); d = np.ones(N, dtype=int); ub = np.full(N, np.nan); lb = np.full(N, np.nan); st = np.full(N, np.nan)
    for i in range(N):
        if np.isnan(atr[i]): continue
        pu = ub[i - 1] if i > 0 and not np.isnan(ub[i - 1]) else 0.0
        pl = lb[i - 1] if i > 0 and not np.isnan(lb[i - 1]) else 0.0
        cp = C[i - 1] if i > 0 else np.nan
        lb[i] = lo0[i] if (lo0[i] > pl or cp < pl) else pl
        ub[i] = up0[i] if (up0[i] < pu or cp > pu) else pu
        if i == 0 or np.isnan(atr[i - 1]):
            d[i] = 1
        elif st[i - 1] == pu:
            d[i] = -1 if C[i] > ub[i] else 1
        else:
            d[i] = 1 if C[i] < lb[i] else -1
        st[i] = lb[i] if d[i] == -1 else ub[i]
    return d

def crossunder(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    out = np.zeros(len(a), bool)
    out[1:] = (a[1:] < b[1:]) & (a[:-1] >= b[:-1])
    return out

def crossover(a, b):
    return crossunder(b, a)

# ---------- S3 / S4：AlgoAlpha 爆仓反转 ----------
def up_down_volume(o, c, v, hour_of_bar, n_hours):
    """15 分钟 K 线按 requestUpAndDownVolume 的规则分上涨量、下跌量，再加到所属的 1 小时。"""
    U = np.zeros(n_hours); D = np.zeros(n_hours); buy = True
    for i in range(len(c)):
        if c[i] > o[i]: buy = True
        elif c[i] < o[i]: buy = False
        elif i > 0 and c[i] > c[i - 1]: buy = True
        elif i > 0 and c[i] < c[i - 1]: buy = False
        k = hour_of_bar[i]
        if 0 <= k < n_hours:
            if buy: U[k] += v[i]
            else: D[k] += v[i]
    return U, D

def algoalpha(H, L, C, U, D, length=200, z_th=3.0, timeout=50):
    with np.errstate(divide="ignore", invalid="ignore"):
        sU, sD = stdev_pop(U, length), stdev_pop(D, length)
        zU = np.where(sU != 0, (U - sma(U, length)) / sU, np.nan)
        zD = np.where(sD != 0, (D - sma(D, length)) / sD, np.nan)
    d = supertrend(H, L, C, 2.0, 10)
    short_liq = (d < 0) & (zU > z_th)
    long_liq = (d > 0) & (zD > z_th)
    N = len(C); plot = np.zeros(N, int); last_dir = 0; last_i = 0; valid = 0; cur = 0
    for i in range(N):
        if i > 0 and d[i] != d[i - 1]: cur = 0
        if i > 0 and d[i] < 0 <= d[i - 1] and last_dir == 1 and valid == 1:
            if i - last_i < timeout: cur = 1
            valid = 0
        if i > 0 and d[i] > 0 >= d[i - 1] and last_dir == -1 and valid == 1:
            if i - last_i < timeout: cur = -1
            valid = 0
        if short_liq[i]: last_dir, last_i, valid = -1, i, 1
        if long_liq[i]: last_dir, last_i, valid = 1, i, 1
        plot[i] = cur
    bear = (plot == -1) & (np.concatenate([[0], plot[:-1]]) != -1)
    return bear, short_liq

# ---------- S5：%R Trend Exhaustion ----------
def willr(H, L, C, n):
    hh = pd.Series(H).rolling(n, min_periods=n).max().to_numpy()
    ll = pd.Series(L).rolling(n, min_periods=n).min().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        return 100 * (C - hh) / (hh - ll)

def pr_exhaustion(H, L, C, threshold=20):
    s = ema(willr(H, L, C, 21), 7)
    l = ema(willr(H, L, C, 112), 3)
    ob = (s >= -threshold) & (l >= -threshold)
    prev = np.concatenate([[False], ob[:-1]])
    return (~ob) & prev

# ---------- S6 / S7：Boom Hunter ----------
def eot_quotients(C, lp=20, k1=0.8, k2=0.4):
    pi = 2 * math.asin(1)
    a = 0.707 * 2 * pi / 100
    alpha1 = (math.cos(a) + math.sin(a) - 1) / math.cos(a)
    a1 = math.exp(-1.414 * pi / lp); b1 = 2 * a1 * math.cos(1.414 * pi / lp)
    c2, c3 = b1, -a1 * a1; c1 = 1 - c2 - c3
    N = len(C); HP = np.zeros(N); F = np.zeros(N); X = np.zeros(N); peak = 0.0
    for i in range(N):
        cm1 = C[i - 1] if i >= 1 else C[0]
        cm2 = C[i - 2] if i >= 2 else C[0]
        hp1 = HP[i - 1] if i >= 1 else 0.0
        hp2 = HP[i - 2] if i >= 2 else 0.0
        HP[i] = (1 - alpha1 / 2) * (1 - alpha1 / 2) * (C[i] - 2 * cm1 + cm2) + 2 * (1 - alpha1) * hp1 - (1 - alpha1) * (1 - alpha1) * hp2
        f1 = F[i - 1] if i >= 1 else 0.0
        f2 = F[i - 2] if i >= 2 else 0.0
        F[i] = c1 * (HP[i] + hp1) / 2 + c2 * f1 + c3 * f2
        peak = 0.991 * peak
        if abs(F[i]) > peak: peak = abs(F[i])
        X[i] = F[i] / peak if peak != 0 else 0.0
    Q1 = (X + k1) / (k1 * X + 1)
    Q2 = (X + k2) / (k2 * X + 1)
    return Q1, Q2

def boom_hunter(H, L, C):
    Q1, Q2 = eot_quotients(C)
    cross = crossover(Q1, Q2) | crossunder(Q1, Q2)
    exit_ = cross & (C > sma(C, 200)) & (Q1 > 0.5)
    r = rsi(C, 14)
    lo = pd.Series(r).rolling(14, min_periods=14).min().to_numpy()
    hi = pd.Series(r).rolling(14, min_periods=14).max().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        st = 100 * (r - lo) / (hi - lo)
    k = sma(st, 3); dd = sma(k, 3)
    dump = (k < 25) & crossunder(k, dd) & (C > ema(C, 30))
    return exit_, dump

# ---------- S8 / S9：Exhaustion Signal ----------
def exhaustion_count(c, L1=9, L2=12, L3=14):
    N = len(c); bull = bear = cyc = 0; out = np.zeros(N, int)
    for i in range(N):
        if i < 4 or np.isnan(c[i - 4]):
            bull = bear = cyc = 0; out[i] = 0; continue
        nb = ns = nc = 0
        if c[i] < c[i - 4]: nb, nc = 1, 1
        elif c[i] > c[i - 4]: ns, nc = 1, 1
        pb, ps, pcyc = bull, bear, cyc
        if pcyc < L1:
            if c[i] < c[i - 4]: bull, bear = pb + 1, 0; cyc = bull
            elif c[i] > c[i - 4]: bear, bull = ps + 1, 0; cyc = bear
            else: bull, bear, cyc = nb, ns, nc
        else:
            if pb > 0:
                if pb < L2: ok = c[i] < c[i - 3]
                else: ok = c[i] < c[i - 2]
                if ok and pb <= L3 - 1: bull = pb + 1; cyc = bull
                else: bull, bear, cyc = nb, ns, nc
            elif ps > 0:
                if ps < L2: ok = c[i] > c[i - 3]
                else: ok = c[i] > c[i - 2]
                if ok and ps <= L3 - 1: bear = ps + 1; cyc = bear
                else: bull, bear, cyc = nb, ns, nc
            else:
                bull, bear, cyc = nb, ns, nc
        out[i] = bear
        if bull == L3 or bear == L3: bull = bear = cyc = 0
    return out

# ---------- 汇总 ----------
SIGNALS = ["S0 触发就空", "S1 RSI(14) 下穿 70", "S2 SuperTrend(10,3) 转空", "S3 AlgoAlpha 爆仓反转（看跌）",
           "S4 AlgoAlpha 空头爆仓尖峰", "S5 %R 趋势衰竭", "S6 Boom Hunter 见顶点", "S7 Boom Hunter 下跌探测",
           "S8 Exhaustion Signal 看跌 9", "S9 Exhaustion Signal 看跌 14"]

def all_signals(w, U, D, i0):
    H, L, C = w.high.to_numpy(), w.low.to_numpy(), w.close.to_numpy()
    N = len(C)
    s0 = np.zeros(N, bool); s0[i0] = True
    r = rsi(C, 14)
    s1 = crossunder(r, np.full(N, 70.0))
    d = supertrend(H, L, C, 3.0, 10)
    s2 = np.zeros(N, bool); s2[1:] = (d[1:] == 1) & (d[:-1] == -1)
    s3, s4 = algoalpha(H, L, C, U, D)
    s5 = pr_exhaustion(H, L, C)
    s6, s7 = boom_hunter(H, L, C)
    cnt = exhaustion_count(C)
    s8, s9 = cnt == 9, cnt == 14
    return dict(zip(SIGNALS, [s0, s1, s2, s3, s4, s5, s6, s7, s8, s9]))
