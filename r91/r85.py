# -*- coding: utf-8 -*-
"""第八十五轮（第 305–307 条）：美国股市整体（Ken French 的市值加权市场组合，含股息）1926 年起的三条经典趋势规则（美股）。用法：py r85.py count | py r85.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE, FEE = 3.8, 0.001; START, END, SPLIT = pd.Timestamp("1928-01-01"), pd.Timestamp("2026-09-30"), pd.Timestamp("1977-01-01")


def data():
    x = pd.read_csv(os.path.join(D, "ff_daily.csv"), parse_dates=["date"]).set_index("date") / 100.0
    rf = x.rf; mkt = x.mkt_rf + x.rf; idx = (1 + mkt).cumprod(); return idx, mkt, rf


def pos(kind, idx, n=None):
    ym = idx.index.to_period("M")
    if kind == "UM1": n = n or 200; return (idx > idx.rolling(n).mean()).astype(float).where(idx.rolling(n).mean().notna())
    me = idx.groupby(ym).tail(1)
    if kind == "UM2": n = n or 10; s = (me > me.rolling(n).mean()).astype(float).where(me.rolling(n).mean().notna())
    else:                                                       # UM3：过去 12 个月的收益高于同期国债（时间序列动量）
        n = n or 12; _, _, rf = data(); cum_rf = (1 + rf).cumprod().groupby(ym).tail(1); s = ((me / me.shift(n)) > (cum_rf / cum_rf.shift(n))).astype(float).where(me.shift(n).notna())
    return s.reindex(idx.index).ffill()


def evaluate(p, idx, mkt, rf, cost=FEE, variants=None):
    ex = mkt - rf; m = (p.index >= START) & (p.index <= END) & p.notna().values; p, x = p[m], ex[m]
    def st(pp, xx, c=cost):
        held = pp.shift(1).fillna(pp.iloc[0]); net = held * xx - c * (pp - held).abs(); a_, b_, t_ = ols_alpha(net.values, xx.values); return net, a_, b_, t_
    net, a, beta, t = st(p, x); tr, te = p.index < SPLIT, p.index >= SPLIT; _, a1, _, t1 = st(p[tr], x[tr]); _, a2, _, t2 = st(p[te], x[te]); _, ac, _, tc = st(p, x, 2 * cost); sp, ns = shift_test(p, x, cost)
    held = p.shift(1).fillna(0); f = rf[p.index]; strat = net + f; eq = lambda z: float((1 + z).prod())
    o = dict(n=int(len(p)), start=str(p.index[0].date()), end=str(p.index[-1].date()), alpha=a * 252, beta=beta, t=t, alpha_train=a1 * 252, t_train=t1, alpha_test=a2 * 252, t_test=t2, alpha_cost2=ac * 252, t_cost2=tc, shift_p=sp, n_shift=ns,
             switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(p.mean()), ann_in=float(x[held > 0].mean() * 252), ann_out=float(x[held == 0].mean() * 252),
             sharpe_rule=float(net.mean() / net.std() * 252 ** .5), sharpe_hold=float(x.mean() / x.std() * 252 ** .5), eq_rule=eq(strat), eq_hold=eq(x + f),
             mdd=float(((1 + strat).cumprod() / (1 + strat).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + x + f).cumprod() / (1 + x + f).cumprod().cummax() - 1).min()),
             by_decade={int(y): [float(g.mean() * 252), float(x[g.index].mean() * 252)] for y, g in net.groupby((net.index.year // 10) * 10)})
    o["variants"] = {}
    for k, v in (variants or {}).items():
        mm = (v.index >= START) & (v.index <= END) & v.notna().values; _, av, _, tv = st(v[mm], ex[mm]); o["variants"][k] = dict(alpha=av * 252, t=tv)
    c = {"择时超额 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "平移检验 p ≤ 0.001": sp <= 0.001, "成本翻倍后 t ≥ 2": tc >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


NAMES = {"UM1": (305, "美国股市整体高于 200 日均线就持有，否则拿国债"), "UM2": (306, "Faber 10 个月均线：月末高于 10 个月平均就持有美国股市一个月"), "UM3": (307, "12 个月时间序列动量：过去 12 个月跑赢国债就持有美国股市一个月")}


def main():
    idx, mkt, rf = data()
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in NAMES:
            p = pos(k, idx); p = p[(p.index >= START) & (p.index <= END)].dropna(); print(k, "%s 起 %d 个交易日，换仓 %d 次，持有 %.0f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        return
    V = {"UM1": {"150 日": pos("UM1", idx, 150), "250 日": pos("UM1", idx, 250)}, "UM2": {"8 个月": pos("UM2", idx, 8), "12 个月": pos("UM2", idx, 12)}, "UM3": {"6 个月": pos("UM3", idx, 6), "9 个月": pos("UM3", idx, 9)}}
    R = {}
    for k in NAMES:
        var = dict(V[k]); var["晚一天"] = pos(k, idx).shift(1)
        o, df = evaluate(pos(k, idx), idx, mkt, rf, variants=var); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail85_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_decade", "variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results85.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
