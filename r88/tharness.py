# -*- coding: utf-8 -*-
"""通用的择时检验（第八十轮起）：满仓或空仓的规则，统计量是择时超额（每天净收益对标的当天涨跌回归的截距，年化），
t 用 Newey-West（10 阶），平移检验把仓位相对价格平移 180 到 N−180 天。"""
import numpy as np, pandas as pd
from common import ols_alpha, net_returns, shift_test


def evaluate(pos, px, start, end, split, hurdle, fee=0.001, variants=None, ann=365):
    ret = px.pct_change(); pos = pos.reindex(px.index)
    m = (px.index >= start) & (px.index <= end) & pos.notna().values; p, r = pos[m].astype(float), ret[m]
    def st(pp, rr, c=fee):
        net = net_returns(pp, rr, c); a, b, t = ols_alpha(net.values, rr.values); return net, a, b, t
    net, a, beta, t = st(p, r); tr, te = p.index < split, p.index >= split
    _, a1, _, t1 = st(p[tr], r[tr]); _, a2, _, t2 = st(p[te], r[te]); _, ac, _, tc = st(p, r, 2 * fee); sp, ns = shift_test(p, r, fee)
    held = p.shift(1).fillna(0); eq = lambda z: float((1 + z).prod())
    o = dict(n=int(len(p)), start=str(p.index[0].date()), end=str(p.index[-1].date()), alpha=a * ann, t=t, beta=beta, alpha_train=a1 * ann, t_train=t1, alpha_test=a2 * ann, t_test=t2, alpha_cost2=ac * ann, t_cost2=tc,
             shift_p=sp, n_shift=ns, switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(p.mean()), eq_rule=eq(net), eq_hold=eq(r),
             sharpe_rule=float(net.mean() / net.std() * ann ** .5), sharpe_hold=float(r.mean() / r.std() * ann ** .5),
             mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()),
             ann_in=float(r[held > 0].mean() * ann), ann_out=float(r[held == 0].mean() * ann) if (held == 0).any() else float("nan"),
             by_year={int(y): [float((1 + g).prod() - 1), float((1 + r[g.index]).prod() - 1)] for y, g in net.groupby(net.index.year)})
    o["variants"] = {}
    for k, v in (variants or {}).items():
        v = v.reindex(px.index); mm = (px.index >= start) & (px.index <= end) & v.notna().values; _, av, _, tv = st(v[mm].astype(float), ret[mm]); o["variants"][k] = dict(alpha=av * ann, t=tv)
    c = {"择时超额 t ≥ %.1f" % hurdle: o["t"] >= hurdle, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


def lag_to(series, idx):
    """把按日期的序列对到 idx：第 d 天只用日期严格早于 d 的最近一个值。"""
    s = series.dropna().sort_index(); vals = np.full(len(idx), np.nan); j = np.searchsorted(s.index.values, idx.values, side="left") - 1
    ok = j >= 0; vals[ok] = s.values[j[ok]]; return pd.Series(vals, idx)
