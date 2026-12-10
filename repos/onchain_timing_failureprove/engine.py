# -*- coding: utf-8 -*-
"""
第九轮用的工具：读 Coin Metrics 的日数据、按“满仓 / 空仓”算每天的净收益、择时超额、平移检验。
统计量（Newey-West 的 t、回归超额、业绩指标）和前几轮用的是同一份代码。
"""
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
COST = 0.0010                           # 每次从空仓到满仓、从满仓到空仓各付 0.10%
ANN = 365


def nw_t(x, lags=10):
    """均值的 t 值，标准误用 Newey-West 修正自相关。"""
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


def ols_alpha(y, x, lags=10):
    """y = alpha + beta·x，返回 (alpha 日均, beta, alpha 的 t 值)，标准误同样用 Newey-West。"""
    d = pd.concat([pd.Series(y), pd.Series(x)], axis=1).dropna()
    yv, xv = d.iloc[:, 0].values, d.iloc[:, 1].values
    if len(yv) < 30:
        return float("nan"), float("nan"), float("nan")
    X = np.column_stack([np.ones(len(xv)), xv])
    b = np.linalg.lstsq(X, yv, rcond=None)[0]
    u = yv - X @ b
    Xu = X * u[:, None]
    S = Xu.T @ Xu
    for k in range(1, lags + 1):
        G = Xu[k:].T @ Xu[:-k]
        S += (1.0 - k / (lags + 1.0)) * (G + G.T)
    Xi = np.linalg.inv(X.T @ X)
    V = Xi @ S @ Xi
    return b[0], b[1], b[0] / math.sqrt(V[0, 0])


def perf(r, ann=ANN):
    r = pd.Series(r).dropna()
    if len(r) < 30:
        return dict(n=len(r))
    eq = (1.0 + r).cumprod()
    sd = r.std() * math.sqrt(ann)
    mu = r.mean() * ann
    return dict(n=int(len(r)), years=round(len(r) / ann, 2), ret=mu, vol=sd, sharpe=mu / sd if sd > 0 else float("nan"),
                t=nw_t(r.values), mdd=float((eq / eq.cummax() - 1.0).min()),
                cagr=float(eq.iloc[-1] ** (ann / len(r)) - 1.0) if eq.iloc[-1] > 0 else -1.0,
                total=float(eq.iloc[-1] - 1.0))


def load(end=None):
    """BTC 的日数据（Coin Metrics 社区数据）。行是 UTC 日期。end：自检未来函数时用，只读到这一天为止。"""
    B = pd.read_csv(os.path.join(DATA, "coinmetrics_btc.csv"), index_col=0, parse_dates=True).apply(pd.to_numeric, errors="coerce")
    B = B[B["PriceUSD"].notna()]
    assert ((B.index[1:] - B.index[:-1]) == pd.Timedelta(days=1)).all(), "日期不连续"
    return B if end is None else B.loc[:end]


def net_returns(pos, ret, cost=COST):
    """
    pos[t]：第 t 天收盘时决定的仓位（1 满仓，0 空仓）。第 t 天的涨跌 ret[t] 由前一天决定的仓位吃到；
    第 t 天收盘换仓时付成本。返回每天的净收益。
    """
    held = pos.shift(1).fillna(0.0)
    return held * ret - cost * (pos - held).abs()


def alpha_fast(net, r):
    """择时超额（日均）：net 对 r 回归的截距。"""
    b = np.cov(net, r, bias=True)[0, 1] / r.var()
    return net.mean() - b * r.mean()


def shift_test(pos, ret, cost=COST, gap=180, full=False):
    """
    平移检验：把仓位序列相对于价格首尾相接地平移 gap 到 N−gap 天之间的每一种天数，每次算一次择时超额。
    返回 (p, 平移次数)。p = 平移之后的超额不低于真实超额的比例（把真实的那一次也算进去）。
    full=True 时另外返回真实的超额和每一种平移的超额（日均），自检用。
    """
    p, r = pos.values.astype(float), ret.values.astype(float)
    n = len(p)

    def alpha(q):
        held = np.concatenate([[0.0], q[:-1]])
        return alpha_fast(held * r - cost * np.abs(q - held), r)
    real = alpha(p)
    ks = range(gap, n - gap + 1)
    al = np.array([alpha(np.roll(p, k)) for k in ks])
    pv = (float((al >= real).sum()) + 1.0) / (len(ks) + 1.0)
    return (pv, len(ks), real, al) if full else (pv, len(ks))
