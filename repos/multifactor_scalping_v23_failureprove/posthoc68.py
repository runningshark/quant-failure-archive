# -*- coding: utf-8 -*-
"""第六十八轮的事后诊断（看过结果才做的，只能当线索）：信号之后 1、5、15、60 分钟，顺着信号方向的涨跌（不扣成本），和同一天随机时刻比。"""
import numpy as np, pandas as pd, day68 as D
df = pd.read_csv("results/trades68.csv"); rows = []
H = (60000, 300000, 900000, 3600000)      # 毫秒，用整数（浮点数会让 searchsorted 每次把整列转换一遍）
rs = np.random.RandomState(6868)
for (sym, day), g in df.groupby(["sym", "day"]):
    T, P, n0 = D.two_days(sym, day)
    def ret(e, d, h):
        k = np.searchsorted(T, T[e] + h); return d * (P[k] / P[e] - 1) if k < len(T) else np.nan
    for r in g.itertuples():
        e = r.i + 1; c = rs.randint(int(g.i.min()), n0 - 1, 20)
        rows.append([ret(e, r.d, h) for h in H] + [np.nanmean([ret(int(x) + 1, r.d, h) for x in c]) for h in H] + [r.kind, sym + day])
X = pd.DataFrame(rows, columns=["s1", "s5", "s15", "s60", "c1", "c5", "c15", "c60", "kind", "g"])
for h in ("1", "5", "15", "60"):
    e = X["s" + h] - X["c" + h]; m = e.mean(); s = (e - m).groupby(X.g).sum(); k = len(s); t = m / (np.sqrt((s ** 2).sum() * k / (k - 1)) / len(e))
    print("%s 分钟后：顺着信号 %+.4f%%，随机时刻 %+.4f%%，差 %+.4f%%（t %.2f）；一进一出吃单成本 0.11%%" % (h, 100 * X["s" + h].mean(), 100 * X["c" + h].mean(), 100 * m, t))
