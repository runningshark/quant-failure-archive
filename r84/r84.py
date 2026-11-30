# -*- coding: utf-8 -*-
"""第八十四轮（第 302–304 条）：纳斯达克综合指数 1971 年起的三个经典择时规则（美股，不是加密货币）。用法：py r84.py count | py r84.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE, FEE = 3.8, 0.001; START, END, SPLIT = pd.Timestamp("1972-03-01"), pd.Timestamp("2026-11-27"), pd.Timestamp("1999-01-01")


def data():
    x = pd.read_csv(os.path.join(D, "NASDAQCOM.csv"), parse_dates=["observation_date"]).set_index("observation_date").NASDAQCOM; px = pd.to_numeric(x, errors="coerce").dropna()
    r = pd.read_csv(os.path.join(D, "DTB3.csv"), parse_dates=["observation_date"]).set_index("observation_date").DTB3; rf = pd.to_numeric(r, errors="coerce").reindex(px.index).ffill() / 100 / 252
    return px, rf


def pos(kind, px, a=1, b=3, n=None):
    """pos[t]：第 t 个交易日收盘决定、吃到第 t+1 个交易日的涨跌。"""
    idx = px.index; ym = idx.to_period("M")
    if kind == "TM1":                                   # 月末效应：持有每个月最后 a 个交易日和下个月头 b 个交易日
        g = pd.Series(np.arange(len(idx)), idx).groupby(ym); first = g.transform("min").values; last = g.transform("max").values; i = np.arange(len(idx))
        hold_day = ((last - i) < a) | ((i - first) < b)                # 第 i 天的涨跌要不要吃
        return pd.Series(np.concatenate([hold_day[1:], [False]]).astype(float), idx)   # 第 t 天收盘决定第 t+1 天
    if kind == "TM2":                                   # Faber：月末收盘高于最近 10 个月末收盘的平均就持有下个月
        n = n or 10; me = px.groupby(ym).tail(1); s = (me > me.rolling(n).mean()).astype(float).where(me.rolling(n).mean().notna()); return s.reindex(idx).ffill()
    n = n or 200; return (px > px.rolling(n).mean()).astype(float).where(px.rolling(n).mean().notna())   # 200 日均线


def evaluate(p, px, rf, cost=FEE, variants=None):
    r = px.pct_change(); ex = r - rf; m = (p.index >= START) & (p.index <= END) & p.notna().values & ex.notna().values; p, x = p[m], ex[m]
    def st(pp, xx, c=cost):
        held = pp.shift(1).fillna(pp.iloc[0]); net = held * xx - c * (pp - held).abs(); a_, b_, t_ = ols_alpha(net.values, xx.values); return net, a_, b_, t_
    net, a, beta, t = st(p, x); tr, te = p.index < SPLIT, p.index >= SPLIT; _, a1, _, t1 = st(p[tr], x[tr]); _, a2, _, t2 = st(p[te], x[te]); _, ac, _, tc = st(p, x, 2 * cost); sp, ns = shift_test(p, x, cost)
    held = p.shift(1).fillna(0); f = rf[p.index]; strat = net + f; eq = lambda z: float((1 + z).prod())
    o = dict(n=int(len(p)), start=str(p.index[0].date()), alpha=a * 252, beta=beta, t=t, alpha_train=a1 * 252, t_train=t1, alpha_test=a2 * 252, t_test=t2, alpha_cost2=ac * 252, t_cost2=tc, shift_p=sp, n_shift=ns,
             switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(p.mean()), ann_in=float(x[held > 0].mean() * 252), ann_out=float(x[held == 0].mean() * 252),
             sharpe_rule=float(net.mean() / net.std() * 252 ** .5), sharpe_hold=float(x.mean() / x.std() * 252 ** .5), eq_rule=eq(strat), eq_hold=eq(x + f),
             mdd=float(((1 + strat).cumprod() / (1 + strat).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + x + f).cumprod() / (1 + x + f).cumprod().cummax() - 1).min()),
             by_decade={int(y): [float(g.mean() * 252), float(x[g.index].mean() * 252)] for y, g in net.groupby((net.index.year // 10) * 10)})
    o["variants"] = {}
    for k, v in (variants or {}).items():
        mm = (v.index >= START) & (v.index <= END) & v.notna().values & ex.notna().values; _, av, _, tv = st(v[mm], ex[mm]); o["variants"][k] = dict(alpha=av * 252, t=tv)
    c = {"择时超额 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "平移检验 p ≤ 0.001": sp <= 0.001, "成本翻倍后 t ≥ 2": tc >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


NAMES = {"TM1": (302, "月末效应：只持有每个月最后 1 个交易日和下个月头 3 个交易日的纳指，其余时间拿现金"), "TM2": (303, "Faber 10 个月均线：月末收盘高于 10 个月平均就持有纳指一个月"), "TM3": (304, "200 日均线：纳指收盘高于 200 日均线就持有")}


def main():
    px, rf = data()
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in NAMES:
            p = pos(k, px); p = p[(p.index >= START) & (p.index <= END)].dropna(); print(k, "%s 起 %d 个交易日，换仓 %d 次，持有 %.0f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        return
    V = {"TM1": {"最后 1 天和头 4 天": pos("TM1", px, 1, 4), "最后 2 天和头 3 天": pos("TM1", px, 2, 3), "最后 1 天和头 2 天": pos("TM1", px, 1, 2)}, "TM2": {"8 个月": pos("TM2", px, n=8), "12 个月": pos("TM2", px, n=12)}, "TM3": {"150 日": pos("TM3", px, n=150), "250 日": pos("TM3", px, n=250)}}
    R = {}
    for k in NAMES:
        var = dict(V[k]); var["晚一天"] = pos(k, px).shift(1)
        o, df = evaluate(pos(k, px), px, rf, variants=var); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail84_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_decade", "variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results84.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
