# -*- coding: utf-8 -*-
"""
第七轮用的工具：读小时线、按交易清单算每天的净收益、统计量。
统计量（Newey-West 的 t、回归超额、业绩指标）和前几轮用的是同一份代码。
"""
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
COST = 0.0010                           # 每次开仓、平仓各付名义金额的 0.10%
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


# ---------------- 小时线 ----------------

class Market:
    """
    t：每个整点（“时刻”）；px：这个时刻的价格 = 从它开始的那根小时线的开盘价，最后多一个时刻用最后一根的收盘价。
    hi / lo：从第 k 个时刻开始的那根小时线的最高、最低价。fund：这个时刻结算的资金费率（没有结算的时刻是 0）。
    """

    def __init__(self, sym, end=None):
        H = pd.read_csv(os.path.join(DATA, "h1_%s.csv.gz" % sym), index_col=0, parse_dates=True)
        F = pd.read_csv(os.path.join(DATA, "funding_%s.csv" % sym), index_col=0, parse_dates=True)["rate"]
        if end is not None:                                   # 自检未来函数时用：只读到这一天为止
            H = H.loc[:pd.Timestamp(end) + pd.Timedelta(hours=23)]
            F = F.loc[:pd.Timestamp(end) + pd.Timedelta(hours=24)]
        assert ((H.index[1:] - H.index[:-1]) == pd.Timedelta(hours=1)).all(), "小时线不连续"
        self.sym = sym
        self.t = H.index.append(pd.DatetimeIndex([H.index[-1] + pd.Timedelta(hours=1)]))
        self.px = np.append(H["open"].values, H["close"].values[-1]).astype(float)
        self.hi, self.lo = H["high"].values.astype(float), H["low"].values.astype(float)
        self.fund = F.groupby(F.index.floor("h")).sum().reindex(self.t).fillna(0.0).values
        self._i0 = self.t[0]

    def loc(self, ts):
        """时刻 → 序号；不在数据范围里返回 None。"""
        k = int((pd.Timestamp(ts) - self._i0) / pd.Timedelta(hours=1))
        return k if 0 <= k < len(self.t) and self.t[k] == pd.Timestamp(ts) else None


def local(date, hour, tz):
    """某地当地时间的某一天某个整点 → UTC（不带时区的时间戳）。夏令时照算。"""
    d = pd.Timestamp(date)
    return pd.Timestamp(year=d.year, month=d.month, day=d.day, hour=hour, tz=tz).tz_convert("UTC").tz_localize(None)


def run_trades(mk, trades, cost=COST, start="2020-01-01"):
    """
    trades：每笔是 (a, b, side, exit_px)。a：进场的时刻序号（按 px[a] 成交）；b：出场后的第一个时刻序号；
    side：+1 做多、−1 做空；exit_px：出场价（None 表示按 px[b]）。名义金额 = 进场时的全部资金，交易之间不重叠。
    资金费：进场之后、出场之前跨过的每个结算时刻，按当时的价格和费率计（多头付、空头收）。
    返回 (按 UTC 日历日的净收益, 每笔交易的净收益)。
    """
    n = len(mk.t)
    E = np.ones(n)
    cur, last, per = 1.0, 0, []
    for a, b, side, xp in sorted(trades):
        assert a >= last and b > a, "交易重叠或顺序不对"
        E[last:a + 1] = cur
        pe = mk.px[a]
        k = np.arange(a + 1, b + 1)
        rel = mk.px[k] / pe
        f = np.where(k < b, side * mk.fund[k] * rel, 0.0).cumsum()          # 出场那个时刻不算
        E[k] = cur * (1.0 + side * (rel - 1.0) - cost - f)
        xr = (mk.px[b] if xp is None else xp) / pe
        fin = cur * (1.0 + side * (xr - 1.0) - cost - cost * xr - (f[-1] if len(f) else 0.0))
        E[b] = fin
        per.append(fin / cur - 1.0)
        cur, last = fin, b
    E[last:] = cur
    mid = pd.Series(E, index=mk.t)
    mid = mid[mid.index.hour == 0]
    r = (mid / mid.shift(1) - 1.0).dropna()
    r.index = r.index - pd.Timedelta(days=1)                                # 一天的收益记在这一天上
    return r[r.index >= pd.Timestamp(start)], np.array(per)
