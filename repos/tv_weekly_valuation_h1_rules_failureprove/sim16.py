# -*- coding: utf-8 -*-
"""
第十六轮的模拟：BTC 的周期指标（梅耶倍数、Pi 周期、两年均线乘数、减半周期）和月份季节性（五月卖出、十月必涨），
都是满仓 / 空仓的择时规则；统计量是择时超额和平移检验（和第九轮相同）。规则见《事先登记_第十六轮.md》，这里只是照着实现。

登记里没写死、这里定下的细节（结果报告里也写了）：
- P2 的变体“空仓后价格重新高于 350 日均线就满仓”：空仓以后，价格要先有一天不高于 350 日均线，之后再高于它才满仓
  （刚出场时价格远在 350 日均线之上，不这样写就会第二天马上回场）。
- 均线、平均都用 math.fsum（精确舍入，和求和顺序、机器都无关）；只用加减乘除和开方。
"""
import datetime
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
HALVINGS = [datetime.date(2012, 11, 28), datetime.date(2016, 7, 9), datetime.date(2020, 5, 11), datetime.date(2024, 4, 20)]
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


def ema(B, k=150):
    """k 日指数均线：第 k 天取前 k 天的平均，之后每天 = α × 当天价格 + (1 − α) × 前一天的值，α = 2 ÷ (k + 1)。"""
    if ("e", k) not in B._ma:
        out = np.full(B.n, np.nan)
        a = 2.0 / (k + 1)
        for t in range(k - 1, B.n):
            out[t] = FSUM(B.P[:k].tolist()) / k if t == k - 1 else a * B.P[t] + (1.0 - a) * out[t - 1]
        B._ma[("e", k)] = out
    return B._ma[("e", k)]


def period_days(B):
    return B.days[B.i0:]


def run_state(B, exit_c, entry_c, lag=1, reenter_after=None, need_below=None):
    """状态型规则：从 START 那天开始满仓。第 t 天收盘时看第 t−lag 天的指标：满仓时 exit_c(q) 为真就空仓；空仓时 entry_c(q) 为真就满仓。
    reenter_after：空仓满这么多天就满仓（P2 的变体）。need_below：空仓以后要先有一天 need_below(q) 为真，entry_c 才算数（P2 的变体）。"""
    st = 1.0
    pos = np.zeros(B.n - B.i0)
    out_day, armed = None, False
    for k, t in enumerate(range(B.i0, B.n)):
        q = t - lag
        if st == 1.0:
            if exit_c(q):
                st, out_day, armed = 0.0, t, False
        else:
            if need_below is not None and need_below(q):
                armed = True
            if reenter_after is not None:
                if t - out_day >= reenter_after:
                    st = 1.0
            elif entry_c(q) and (need_below is None or armed):
                st = 1.0
        pos[k] = st
    return pos


def pos_mayer(B, hi=2.4, lo=1.0, lag=1):
    m = sma(B, 200)
    P = B.P
    return run_state(B, lambda q: P[q] / m[q] >= hi, lambda q: P[q] / m[q] <= lo, lag)


def pos_pi(B, bottom=0.745, mode="pi", lag=1):
    s111, s350, s471, e150 = sma(B, 111), sma(B, 350), sma(B, 471), ema(B, 150)
    P = B.P
    top = lambda q: s111[q] >= 2.0 * s350[q]
    if mode == "pi":
        return run_state(B, top, lambda q: e150[q] <= bottom * s471[q], lag)
    if mode == "above350":
        return run_state(B, top, lambda q: P[q] > s350[q], lag, need_below=lambda q: P[q] <= s350[q])
    return run_state(B, top, None, lag, reenter_after=365)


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


def pos_halving(B, pre=365, post=548, late=0):
    return calendar_pos(B, lambda x: any(h - datetime.timedelta(days=pre) <= x <= h + datetime.timedelta(days=post) for h in HALVINGS), late)


def pos_months(B, months, late=0):
    return calendar_pos(B, lambda x: x.month in months, late)


def pos_range(B, a, b, late=0):
    """每年的 (月, 日) a 到 b 之间（含两端，不跨年）。"""
    return calendar_pos(B, lambda x: a <= (x.month, x.day) <= b, late)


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
