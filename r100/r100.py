# -*- coding: utf-8 -*-
"""第一百轮（第 371–372 条）：第九十九轮多币版（370）换一批没用过的币——每天成交额第 11 到 40 名——再检验；以及前 40 名合在一起（加密货币）。用法：py r100.py count | py r100.py"""
import json, os, sys
import numpy as np, pandas as pd
import study as S
from common import ols_alpha
HERE = os.path.dirname(os.path.abspath(__file__)); HURDLE, FEE = 3.8, 0.001; START, END, SPLIT = "2020-04-01", "2026-11-24", pd.Timestamp("2024-01-01")
_P = {}


def panel():
    if "P" not in _P: _P["P"] = S.load()
    return _P["P"]


def s0_all(close, ma=200, n_in=20, n_out=10, k=2.0, risk=0.005):
    """每个币各自的基础版仓位（只用收盘价，同第九十九轮），向量化以外的部分逐日循环。返回“候选仓位”：进场条件当天满足、持有到出场条件满足。"""
    C = close.values; n, m = C.shape; sma = close.rolling(ma).mean().values; hh = close.rolling(n_in).max().shift(1).values; ll = close.rolling(n_out).min().shift(1).values
    a = close.diff().abs().rolling(14).mean().values; W = np.zeros((n, m)); entry = np.zeros((n, m), bool)
    for j in range(m):
        w = 0.0; stop = np.nan
        for i in range(n):
            c = C[i, j]
            if not np.isfinite(c) or not np.isfinite(sma[i, j]) or not np.isfinite(a[i, j]) or a[i, j] <= 0 or not np.isfinite(hh[i, j]) or not np.isfinite(ll[i, j]): w = 0.0; continue
            if w == 0:
                if c > sma[i, j] and c > hh[i, j]: w = min(1.0, risk * c / (k * a[i, j])); stop = c - k * a[i, j]; entry[i, j] = True
            elif c < stop or c < ll[i, j] or c < sma[i, j]: w = 0.0
            W[i, j] = w
    return W, entry


def portfolio(skip=10, N=30, cost=FEE, **kw):
    """只在进场那天的币池（当天成交额第 skip+1 到 skip+N 名，有永续合约，连续 90 天有价格）里的币才能进场；进场以后持有到出场条件满足，不管之后还在不在币池。
    合计仓位超过 1 按比例缩小；多头按永续合约付资金费；价格中断（下架）当天按最后的价格平掉。对照：当天币池等权持有。"""
    P = panel(); U = S.universe(P, N=N, skip=skip).values; W0, E = s0_all(P.close, **kw); n, m = W0.shape; W = np.zeros((n, m))
    live = np.zeros(m, bool)
    for i in range(n):
        for j in range(m):
            if W0[i, j] == 0: live[j] = False
            elif E[i, j]: live[j] = bool(U[i, j])
            if live[j]: W[i, j] = W0[i, j]
    W = pd.DataFrame(W, index=P.close.index, columns=P.close.columns); tot = W.sum(axis=1); W = W.div(tot.clip(lower=1.0), axis=0)
    R = P.ret.fillna(0.0); F = P.fund.fillna(0.0); held = W.shift(1).fillna(0.0)
    net = (held * R).sum(axis=1) - (held * F).sum(axis=1) - cost * (W - held).abs().sum(axis=1)
    Ud = pd.DataFrame(U, index=W.index, columns=W.columns); ew = (P.ret.where(Ud.shift(1).fillna(False).astype(bool))).mean(axis=1)
    return net, ew, W


def evalp(net, ew, W, variants):
    m = (net.index >= START) & (net.index <= END) & ew.notna().values; n, x = net[m], ew[m]; a, b, t = ols_alpha(n.values, x.values); tr, te = n.index < SPLIT, n.index >= SPLIT
    a1, _, t1 = ols_alpha(n[tr].values, x[tr].values); a2, _, t2 = ols_alpha(n[te].values, x[te].values); eq = (1 + n).cumprod()
    o = dict(n=int(len(n)), start=str(n.index[0].date()), end=str(n.index[-1].date()), alpha=a * 365, beta=b, t=t, alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, mean=float(n.mean() * 365),
             sharpe=float(n.mean() / n.std() * 365 ** .5), sharpe_bench=float(x.mean() / x.std() * 365 ** .5), mdd=float((eq / eq.cummax() - 1).min()), eq=float(eq.iloc[-1]), avg_exposure=float(W.sum(axis=1)[m].mean()),
             by_year={int(y): float((1 + g).prod() - 1) for y, g in n.groupby(n.index.year)}, variants={})
    for k, (nv, xv) in variants.items():
        mm = (nv.index >= START) & (nv.index <= END) & xv.notna().values; av, _, tv = ols_alpha(nv[mm].values, xv[mm].values); o["variants"][k] = dict(alpha=av * 365, t=tv)
    return o


SPEC = {"P1": (371, "基础版同时用在每天成交额第 11 到 40 名的币上（和第 370 条的前 10 名不重叠）", dict(skip=10, N=30))}  # 公开版只保留失败的 371；同一轮另一条不在这里公开


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k, s in SPEC.items():
            _, _, W = portfolio(**s[2]); m = (W.index >= START) & (W.index <= END); print(s[0], k, "平均合计仓位 %.0f%%，平均同时持有 %.1f 个，进场 %d 次" % (100 * W.sum(axis=1)[m].mean(), (W[m] > 0).sum(axis=1).mean(), int(((W[m] > 0) & (W.shift(1)[m] == 0)).sum().sum())))
        return
    R = {}
    for k, s in SPEC.items():
        kw = s[2]; net, ew, W = portfolio(**kw); n2, x2, _ = portfolio(cost=2 * FEE, **kw)
        var = {"55 日突破、20 日出场": portfolio(n_in=55, n_out=20, **kw)[:2], "150 日均线": portfolio(ma=150, **kw)[:2], "止损 3 倍 ATR": portfolio(k=3.0, **kw)[:2], "每个仓位 1%": portfolio(risk=0.01, **kw)[:2]}
        o = evalp(net, ew, W, var); mm = (n2.index >= START) & (n2.index <= END) & x2.notna().values; ac, _, tc = ols_alpha(n2[mm].values, x2[mm].values); o["alpha_cost2"], o["t_cost2"] = ac * 365, tc
        ch = {"超额 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": tc >= 2, "变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
        o["checks"] = {a: bool(b) for a, b in ch.items()}; o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
        o["no"], o["id"], o["name"] = s[0], k, s[1]; R[k] = o; pd.DataFrame(dict(net=net, ew=ew)).to_csv(os.path.join(HERE, "results", "detail100_%s.csv" % k))
        print(s[0], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("variants", "checks", "name", "id", "no", "by_year")}, {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results100.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
