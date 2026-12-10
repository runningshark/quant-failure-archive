# -*- coding: utf-8 -*-
"""
第十六轮的模拟（公开的部分）：梅耶倍数、两年均线乘数、五月卖出，都是 BTC 满仓 / 空仓的择时规则；
统计量是择时超额和平移检验（和第九轮相同）。规则见《事先登记_第十六轮.md》，这里只是照着实现。
登记的另外 3 条（Pi 周期、减半周期、十月必涨）没有被判为失败，不在失败档案里，这里不放它们的代码。

- 均线、平均都用 math.fsum（精确舍入，和求和顺序、机器都无关）；只用加减乘除和开方。
"""
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
FEE = 0.0010
START = pd.Timestamp("2013-01-01")
LAST_DAY = pd.Timestamp("2026-05-23")
SPLIT = pd.Timestamp("2020-01-01")
END_ENV = os.environ.get("R10_END")
FSUM = math.fsum


class Btc(object):
    pass


def load(end=None):
    """Coin Metrics 社区数据的 BTC 每日价格（PriceUSD）。end：只读到这一天（含）为止（自检未来函数用）。"""
    end = end or END_ENV
    s = pd.read_csv(os.path.join(DATA, "coinmetrics_btc_price.csv"), index_col=0, parse_dates=True).PriceUSD
    s = s[s.index <= LAST_DAY]
    if end is not None:
        s = s[s.index <= pd.Timestamp(end)]
    assert ((s.index[1:] - s.index[:-1]) == pd.Timedelta(days=1)).all(), "日期不连续"
    B = Btc()
    B.days = s.index
    B.P = s.values.astype(float)
    B.n = len(B.P)
    B.ret = np.full(B.n, np.nan)
    B.ret[1:] = B.P[1:] / B.P[:-1] - 1.0
    B.i0 = int(np.searchsorted(B.days.values, START.to_datetime64()))
    B._ma = {}
    return B


def sma(B, k):
    """k 日均线（含当天）；前 k−1 天没有值。"""
    if ("s", k) not in B._ma:
        out = np.full(B.n, np.nan)
        P = B.P.tolist()
        for t in range(k - 1, B.n):
            out[t] = FSUM(P[t - k + 1:t + 1]) / k
        B._ma[("s", k)] = out
    return B._ma[("s", k)]


def period_days(B):
    return B.days[B.i0:]


def run_state(B, exit_c, entry_c, lag=1):
    """状态型规则：从 START 那天开始满仓。第 t 天收盘时看第 t−lag 天的指标：满仓时 exit_c(q) 为真就空仓；空仓时 entry_c(q) 为真就满仓。"""
    st = 1.0
    pos = np.zeros(B.n - B.i0)
    for k, t in enumerate(range(B.i0, B.n)):
        q = t - lag
        if st == 1.0:
            if exit_c(q):
                st = 0.0
        elif entry_c(q):
            st = 1.0
        pos[k] = st
    return pos


def pos_mayer(B, hi=2.4, lo=1.0, lag=1):
    m = sma(B, 200)
    P = B.P
    return run_state(B, lambda q: P[q] / m[q] >= hi, lambda q: P[q] / m[q] <= lo, lag)


def pos_2yma(B, hi=5.0, lo=1.0, lag=1):
    m = sma(B, 730)
    P = B.P
    return run_state(B, lambda q: P[q] >= hi * m[q], lambda q: P[q] <= lo * m[q], lag)


def calendar_pos(B, inside, late=0):
    """第 t 天收盘的仓位 = 第 t+1 天在不在持有的区间里；late=1：区间整体往后挪一天（看第 t 天）。"""
    out = np.zeros(B.n - B.i0)
    for k, d in enumerate(period_days(B)):
        x = (d + pd.Timedelta(days=1 - late)).date()
        out[k] = 1.0 if inside(x) else 0.0
    return out


def pos_months(B, months, late=0):
    return calendar_pos(B, lambda x: x.month in months, late)


# ---------------- 统计（和第十五轮同一份代码） ----------------

def net_returns(pos, ret, cost=FEE):
    held = np.concatenate([[0.0], pos[:-1]])
    return held * ret - cost * np.abs(pos - held)


def ols_alpha(y, x, lags=10):
    """y = α + β·x，返回 (α 日均, β, α 的 t 值)，标准误用 Newey-West（滞后 10）。只用加减乘除和开方。"""
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    k = np.isfinite(y) & np.isfinite(x)
    y, x = y[k], x[k]
    n = len(y)
    if n < 30:
        return float("nan"), float("nan"), float("nan")
    mx, my = FSUM(x.tolist()) / n, FSUM(y.tolist()) / n
    dx = x - mx
    sxx = FSUM((dx * dx).tolist())
    b = FSUM((dx * (y - my)).tolist()) / sxx
    a = my - b * mx
    u = y - a - b * x
    z0, z1 = u, x * u

    def cross(p, q, k):
        return FSUM((p[k:] * q[:n - k]).tolist())
    S00, S01, S11 = cross(z0, z0, 0), cross(z0, z1, 0), cross(z1, z1, 0)
    for L in range(1, lags + 1):
        wgt = 1.0 - L / (lags + 1.0)
        S00 += wgt * 2.0 * cross(z0, z0, L)
        S11 += wgt * 2.0 * cross(z1, z1, L)
        S01 += wgt * (cross(z0, z1, L) + cross(z1, z0, L))
    sx = FSUM(x.tolist())
    sxx2 = FSUM((x * x).tolist())
    det = n * sxx2 - sx * sx
    i00, i01 = sxx2 / det, -sx / det
    v00 = i00 * (i00 * S00 + i01 * S01) + i01 * (i00 * S01 + i01 * S11)
    return a, b, a / math.sqrt(v00) if v00 > 0 else float("nan")


def alpha_fast(net, r):
    n = len(r)
    mr, mn = FSUM(r.tolist()) / n, FSUM(net.tolist()) / n
    dr = r - mr
    b = FSUM((dr * (net - mn)).tolist()) / FSUM((dr * dr).tolist())
    return mn - b * mr


def shift_ks(n, gap=180, seasonal=False):
    ks = range(gap, n - gap + 1)
    if seasonal:
        ks = [k for k in ks if abs(k - round(k / 365.25) * 365.25) > 60 or round(k / 365.25) == 0]
    return list(ks)


def shift_test(pos, ret, cost=FEE, gap=180, seasonal=False, full=False):
    """平移检验（和第九轮相同）。seasonal=True：不用离 365.25 天整数倍 60 天以内的平移。"""
    p, r = np.asarray(pos, float), np.asarray(ret, float)
    n = len(p)

    def alpha(q):
        return alpha_fast(net_returns(q, r, cost), r)
    real = alpha(p)
    ks = shift_ks(n, gap, seasonal)
    al = np.array([alpha(np.roll(p, k)) for k in ks])
    pv = (float((al >= real).sum()) + 1.0) / (len(ks) + 1.0)
    return (pv, len(ks), real, al, ks) if full else (pv, len(ks))


def nw_t(x, lags=10):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 30 or x.std() == 0:
        return float("nan")
    m = x.mean()
    e = x - m
    s = (e @ e) / n
    for k in range(1, lags + 1):
        s += 2.0 * (1.0 - k / (lags + 1.0)) * (e[k:] @ e[:-k]) / n
    return m / math.sqrt(s / n) if s > 0 else float("nan")
