# -*- coding: utf-8 -*-
"""第五十二、五十三轮共用：BTC、ETH 永续合约 30 分钟 K 线上的定时交易（某个时刻进、某个时刻出），事件日和对照日。"""
import math, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
COINS = ("BTCUSDT", "ETHUSDT")
COST = 0.001                       # 每边 0.10%
SPLIT = pd.Timestamp("2024-01-01")
START, END = pd.Timestamp("2020-04-01"), pd.Timestamp("2026-10-31")
_PX, _FD = {}, None


def px(sym):
    if sym not in _PX:
        d = pd.read_csv(os.path.join(HERE, "data", "m30_%s.csv.gz" % sym))
        d.index = pd.to_datetime(d.t, unit="ms")
        _PX[sym] = d[~d.index.duplicated()].sort_index()[["o", "h", "l", "c"]].astype(float)
    return _PX[sym]


def funding():
    global _FD
    if _FD is None:
        f = pd.read_csv(os.path.join(HERE, "data", "funding_daily.csv"), index_col=0, parse_dates=True)
        _FD = f[list(COINS)].astype(float)
    return _FD


def fund_paid(sym, t0, t1):
    """多头在 [t0, t1) 付出的资金费（按天的费率 × 这一天里持仓的比例）。"""
    f, tot, day = funding()[sym], 0.0, t0.normalize()
    while day < t1:
        a, b = max(t0, day), min(t1, day + pd.Timedelta(days=1))
        r = f.get(day, np.nan)
        if r == r and b > a:
            tot += r * (b - a) / pd.Timedelta(days=1)
        day += pd.Timedelta(days=1)
    return tot


def trade(t0, t1, d, cost=COST, sig=None):
    """在 t0 那根 30 分钟 K 线的开盘进、t1 那根的开盘出，方向 d（+1 多，−1 空；d=None 时用 sig(sym) 给出）。BTC、ETH 各做一半。
    返回 (净收益, 毛收益)；任何一个币缺数据就返回 None。"""
    net, gross = [], []
    for sym in COINS:
        p = px(sym)
        if t0 not in p.index or t1 not in p.index:
            return None
        dd = d if d is not None else sig(sym)
        if dd is None:
            return None
        g = dd * (p.o[t1] / p.o[t0] - 1.0)
        gross.append(g)
        net.append(g - 2 * cost - dd * fund_paid(sym, t0, t1) if dd != 0 else 0.0)
    return float(np.mean(net)), float(np.mean(gross))


def tstat(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std() > 0 else float("nan")


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3 or len(b) < 3:
        return float("nan"), float("nan")
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se) if se > 0 else float("nan")


def judge(ev, ctl, hurdle):
    """ev、ctl：DataFrame（t、net、gross、net2 = 成本翻倍的净收益）。"""
    tr, te = ev[ev.t < SPLIT], ev[ev.t >= SPLIT]
    diff, tdiff = welch(ev.gross, ctl.gross)
    o = dict(n=int(len(ev)), n_ctl=int(len(ctl)), mean=float(ev.net.mean()), t=tstat(ev.net), gross=float(ev.gross.mean()), win=float((ev.net > 0).mean()),
             mean_train=float(tr.net.mean()), t_train=tstat(tr.net), n_train=int(len(tr)), mean_test=float(te.net.mean()), t_test=tstat(te.net), n_test=int(len(te)),
             t_cost2=tstat(ev.net2), mean_cost2=float(ev.net2.mean()), ctl_gross=float(ctl.gross.mean()), vs_ctl=diff, vs_ctl_t=tdiff,
             worst=float(ev.net.min()), best=float(ev.net.max()),
             by_year={int(y): [int(len(g)), float(g.net.mean())] for y, g in ev.groupby(ev.t.dt.year)})
    c = {"净收益 t ≥ %.1f" % hurdle: o["t"] >= hurdle, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2,
         "比对照日多的部分为正且 t ≥ 2": diff > 0 and tdiff >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2}
    o["checks"] = c
    o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and diff > 0) else "失败")
    return o


def table(times, fn):
    rows = []
    for t in times:
        r = fn(t)
        if r is not None:
            rows.append(dict(t=t, net=r[0][0], gross=r[0][1], net2=r[1][0]))
    return pd.DataFrame(rows, columns=["t", "net", "gross", "net2"])
