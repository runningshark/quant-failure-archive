# -*- coding: utf-8 -*-
"""
第十四轮的事后诊断（不参与判定，登记里没有）：看清楚 H1、H2、H5 的数字是从哪儿来的。
1. H1（负资金费做多）：按币、按年份的超出随手进场；把 2022 年拿掉会怎样。
2. H2（升水过高做空）：LUNA 下架那一笔（2022-05-11 做空，在最后一个有价格的收盘平仓）拿掉之后。
3. H5（低贝塔）：组合平均的净多头（多头仓位减空头仓位）、BTC 和 ETH 在多头里的比例；
   每天的收益对“市场”（当季 10 个币的平均）和对 BTC 回归的截距（年化）和 t。H6 也算一遍。
用法：py tools/diagnostics.py（公开包里）或 py diagnostics14.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
try:
    import specs14 as X
    import sim14 as Z
except ImportError:
    import specs as X
    import sim as Z
G = X.G
OUT = {}
pc = lambda v: "%+.2f%%" % (100 * v)


def ols_alpha(y, xs):
    """y = a + b·x 的截距（每天）和它的 Newey-West t（滞后 10 天）。"""
    df = pd.concat([y] + xs, axis=1).dropna()
    Y = df.iloc[:, 0].values
    Xm = np.c_[np.ones(len(df)), df.iloc[:, 1:].values]
    b = np.linalg.lstsq(Xm, Y, rcond=None)[0]
    e = Y - Xm @ b
    n, k = Xm.shape
    XtX = np.linalg.inv(Xm.T @ Xm)
    S = (Xm * e[:, None]).T @ (Xm * e[:, None]) / n
    for L in range(1, 11):
        w = 1 - L / 11.0
        A = (Xm[L:] * e[L:, None]).T @ (Xm[:-L] * e[:-L, None]) / n
        S += w * (A + A.T)
    V = XtX @ S @ XtX * n
    return b, b / np.sqrt(np.diag(V))


Xd = X.daily()
# ---------- 1. H1 ----------
sp = X.BY_ID["H1"]
tr = X.run(sp)
c, _ = X.controls(sp, tr)
tr["edge"] = tr.R_gross - c
tr["year"] = pd.to_datetime(tr.t_e, unit="ms").dt.year
by = tr.groupby("sym").agg(n=("R_net", "size"), net=("R_net", "mean"), edge=("edge", "mean")).sort_values("n", ascending=False)
no22 = tr[tr.year != 2022]
OUT["H1"] = dict(by_symbol=by.head(10).round(5).reset_index().values.tolist(),
                 no2022=dict(n=int(len(no22)), net=float(no22.R_net.mean()), edge=float(no22.edge.mean()),
                             t=X.net_stats(no22)["t"], edge_t=X.pair_stats(no22.edge.values, no22.t_e.values)["t"]))
print("H1 负资金费做多：笔数最多的币（笔数、每笔净收益、超出随手进场）")
for s, n, m, e in OUT["H1"]["by_symbol"]:
    print("   %-14s %4d  %s  %s" % (s, n, pc(m), pc(e)))
o = OUT["H1"]["no2022"]
print("   拿掉 2022 年：%d 笔，每笔净 %s（t %.2f），超出随手进场 %s（t %.2f）" % (o["n"], pc(o["net"]), o["t"], pc(o["edge"]), o["edge_t"]))

# ---------- 2. H2 ----------
sp = X.BY_ID["H2"]
tr = X.run(sp)
c, _ = X.controls(sp, tr)
tr["edge"] = tr.R_gross - c
big = tr[tr.early == 1]
rest = tr[tr.early == 0]
OUT["H2"] = dict(early=[(r.sym, str(Xd.days[r.e].date()), str(Xd.days[r.x].date()), float(r.R_net)) for r in big.itertuples()],
                 rest=dict(n=int(len(rest)), net=float(rest.R_net.mean()), t=X.net_stats(rest)["t"], edge=float(rest.edge.mean()),
                           edge_t=X.pair_stats(rest.edge.values, rest.t_e.values)["t"]))
for s, a, b, r in OUT["H2"]["early"]:
    print("H2 升水过高做空：提前平仓的一笔 %s %s 进场、%s 平仓，净 %s" % (s, a, b, pc(r)))
o = OUT["H2"]["rest"]
print("   拿掉这一笔：%d 笔，每笔净 %s（t %.2f），超出随手进场 %s（t %.2f）" % (o["n"], pc(o["net"]), o["t"], pc(o["edge"]), o["edge_t"]))

# ---------- 3. H5、H6 ----------
R = Z.daily_returns(Xd)
mkt = np.full(Xd.n, np.nan)
for i in range(Xd.n):
    cols = [Xd.col[s] for s in sorted(Xd.member[i])]
    v = R[i, cols] if cols else np.array([])
    v = v[np.isfinite(v)]
    if len(v):
        mkt[i] = v.mean()
mkt = pd.Series(mkt, index=Xd.days)
btc = pd.Series(R[:, Xd.col["BTCUSDT"]], index=Xd.days)
for sid, kind in (("H5", "beta"), ("H6", "skew")):
    tab = Z.score_table(Xd, kind)
    netx, inl = [], {"BTCUSDT": 0, "ETHUSDT": 0}
    weeks = 0
    for i, sc in sorted(tab.items()):
        if len(sc) < 6 or not (G.START <= Xd.days[i] <= G.LAST_DAY):
            continue
        o = sorted(sc, key=lambda s: (sc[s], s))
        w = Z.weights(o[:3], o[-3:], sc, kind)
        weeks += 1
        netx.append(sum(w.values()))
        for s in inl:
            inl[s] += int(w.get(s, 0) > 0)
    net, gross, _ = X.run(X.BY_ID[sid])
    lo, hi = G.START, G.LAST_DAY
    y = net[(net.index >= lo) & (net.index <= hi)]
    b1, t1 = ols_alpha(y, [mkt.reindex(y.index)])
    b2, t2 = ols_alpha(y, [btc.reindex(y.index)])
    b3, t3 = ols_alpha(y, [mkt.reindex(y.index), btc.reindex(y.index)])
    OUT[sid] = dict(weeks=weeks, net_long=float(np.mean(netx)), in_long={s: v / weeks for s, v in inl.items()},
                    vs_mkt=dict(alpha=float(b1[0] * 365), t=float(t1[0]), beta=float(b1[1])),
                    vs_btc=dict(alpha=float(b2[0] * 365), t=float(t2[0]), beta=float(b2[1])),
                    vs_both=dict(alpha=float(b3[0] * 365), t=float(t3[0]), beta_mkt=float(b3[1]), beta_btc=float(b3[2])))
    o = OUT[sid]
    print("%s：%d 周，平均净多头 %s（多头仓位减空头仓位）；BTC 在多头里的周 %.0f%%，ETH %.0f%%" % (
        sid, weeks, pc(o["net_long"]), 100 * o["in_long"]["BTCUSDT"], 100 * o["in_long"]["ETHUSDT"]))
    print("   对市场回归：截距年化 %s（t %.2f），贝塔 %.2f；对 BTC：截距 %s（t %.2f），贝塔 %.2f；两个一起：截距 %s（t %.2f）" % (
        pc(o["vs_mkt"]["alpha"]), o["vs_mkt"]["t"], o["vs_mkt"]["beta"], pc(o["vs_btc"]["alpha"]), o["vs_btc"]["t"], o["vs_btc"]["beta"],
        pc(o["vs_both"]["alpha"]), o["vs_both"]["t"]))

dst = os.path.join(HERE if os.path.isdir(os.path.join(HERE, "results")) else os.path.dirname(HERE), "results", "diagnostics.json")
json.dump(X.clean(OUT), open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
