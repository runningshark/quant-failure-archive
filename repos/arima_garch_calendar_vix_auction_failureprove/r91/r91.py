# -*- coding: utf-8 -*-
"""第九十一轮（第 334–341 条）：给美股的日历事件规则加趋势过滤；把登记过的美股择时规则合成组合（等权、按波动率倒数加权）（美股）。用法：py r91.py count | py r91.py"""
import json, os, sys
import numpy as np, pandas as pd
import r89 as A, r85 as B
from common import ols_alpha, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); HURDLE, FEE = 3.8, 0.001; S0, E0, SP = pd.Timestamp("1928-01-01"), pd.Timestamp("2026-09-30"), pd.Timestamp("1977-01-01")
idx, mkt, rf = A.market()


def tom_days(ix, a=1, b=3):
    ym = ix.to_period("M"); s = pd.Series(1, index=ix); f = s.groupby(ym).cumsum(); l = s[::-1].groupby(ym[::-1]).cumsum()[::-1]; return set(ix[(f.values <= b) | (l.values <= a)])


def base_pos(k, **kw):
    if k == "TOM": return A.hold_days(idx.index, tom_days(idx.index, **kw))
    return A.pos_for(k, idx, **kw)


def trend(n=200):
    m = idx.rolling(n).mean(); return (idx > m).astype(float).where(m.notna())     # 第 d 天收盘在 n 日均线上方


FILT = {"DEC": 334, "SANTA": 335, "PF1": 336, "OPX": 337, "PAY": 338, "TOM": 339}
START = {"PF1": pd.Timestamp("1994-09-01"), "OPX": pd.Timestamp("1973-05-01")}; SPLIT = {"PF1": pd.Timestamp("2012-01-01"), "OPX": pd.Timestamp("2000-01-01")}


def filtered(k, n=200, **kw):
    return (base_pos(k, **kw) * trend(n)).where(trend(n).notna())


# 合成组合的成员：登记过的、用同一个美国股市（Ken French）数据的全部择时规则，不管当时的结论（第 305–307、320–325 条），加上本轮的月末效应 TOM
MEMBERS = {"UM1": lambda: B.pos("UM1", B.data()[0]), "UM2": lambda: B.pos("UM2", B.data()[0]), "UM3": lambda: B.pos("UM3", B.data()[0]),
           "DEC": lambda: base_pos("DEC"), "SANTA": lambda: base_pos("SANTA"), "PF1": lambda: base_pos("PF1"), "OPX": lambda: base_pos("OPX"), "PAY": lambda: base_pos("PAY"), "VB1": lambda: base_pos("VB1"), "TOM": lambda: base_pos("TOM")}


def member_net(cost=FEE):
    ex = mkt - rf; out = {}
    for k, f in MEMBERS.items():
        p = f().reindex(ex.index); held = p.shift(1); net = held * ex - cost * (p - held).abs(); out[k] = net.where(net.index >= START.get(k, S0))   # 议息从 1994-09、期权到期从 1973-05 才算成员
    return pd.DataFrame(out), ex


def combo(kind, cost=FEE, win=252, start=S0):
    N, ex = member_net(cost); N = N[N.index >= start]
    if kind == "EW": w = N.notna().astype(float)
    else: v = N.rolling(win, min_periods=win).std().shift(1); w = (1 / v).where(N.notna())                # 用到前一天为止的 win 天波动
    w = w.div(w.sum(axis=1), axis=0); c = (w * N).sum(axis=1, min_count=1); return c.dropna(), ex.reindex(c.dropna().index)


def eval_series(net, ex, split, variants):
    a, b, t = ols_alpha(net.values, ex.values); tr, te = net.index < split, net.index >= split; a1, _, t1 = ols_alpha(net[tr].values, ex[tr].values); a2, _, t2 = ols_alpha(net[te].values, ex[te].values)
    eq = (1 + net + rf.reindex(net.index)).cumprod(); o = dict(n=int(len(net)), start=str(net.index[0].date()), alpha=a * 252, beta=b, t=t, alpha_train=a1 * 252, t_train=t1, alpha_test=a2 * 252, t_test=t2,
                                                            sharpe=float(net.mean() / net.std() * 252 ** .5), sharpe_mkt=float(ex.mean() / ex.std() * 252 ** .5), mdd=float((eq / eq.cummax() - 1).min()), variants={})
    for k, (nv, xv) in variants.items(): av, _, tv = ols_alpha(nv.values, xv.values); o["variants"][k] = dict(alpha=av * 252, t=tv)
    return o


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in FILT:
            p = filtered(k); st = START.get(k, S0); p = p[(p.index >= st) & (p.index <= E0)].dropna(); print(k, "加 200 日均线过滤：%s 起，持有 %.1f%%，换仓 %d 次" % (p.index[0].date(), 100 * p.mean(), (p.diff().fillna(0) != 0).sum()))
        N, _ = member_net(); print("组合成员", list(N.columns), "；每个成员开始的日子", {k: str(N[k].first_valid_index().date()) for k in N}); return
    R = {}
    for k, no in FILT.items():
        st, sp = START.get(k, S0), SPLIT.get(k, SP); p = filtered(k); var = {"150 日均线": filtered(k, 150), "250 日均线": filtered(k, 250), "晚一天": p.shift(1)}
        o, df = A.evaluate(p, mkt, rf, st, E0, sp, variants=var); o["no"], o["id"] = no, k + "_F"; o["name"] = "%s 加趋势过滤：市场收盘在 200 日均线上方时才按规则持有" % k
        nf, _ = A.evaluate(base_pos(k), mkt, rf, st, E0, sp); o["unfiltered"] = dict(alpha=nf["alpha"], t=nf["t"], t_test=nf["t_test"]); R[k + "_F"] = o; df.to_csv(os.path.join(HERE, "results", "detail91_%s_F.csv" % k))
        print(no, k + "_F", o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "share_in", "switches")}, "| 不加过滤", {a: round(b, 3) for a, b in o["unfiltered"].items()}, "| 变体", {a: (round(b["alpha"], 4), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    for kind, no, name in (("EW", 340, "等权组合：第 305–307、320–325 条和月末效应 10 条美股择时规则每天的净超额收益平均"), ("IV", 341, "按波动率倒数加权的同一个组合（每条规则的权重 ∝ 1 ÷ 之前 252 天的波动）")):
        net, ex = combo(kind); n2, x2 = combo(kind, cost=2 * FEE); var = {"1963 年起": combo(kind, start=pd.Timestamp("1963-07-01")), ("126 天波动" if kind == "IV" else "去掉每年 12 月和 1 月"): (combo(kind, win=126) if kind == "IV" else (lambda n, x: (n[~n.index.month.isin([12, 1])], x[~x.index.month.isin([12, 1])]))(net, ex))}
        o = eval_series(net, ex, SP, var); ac, _, tc = ols_alpha(n2.values, x2.values); o["alpha_cost2"], o["t_cost2"] = ac * 252, tc
        ch = {"择时超额 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "成本翻倍后 t ≥ 2": tc >= 2, "变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
        o["checks"] = {a: bool(b) for a, b in ch.items()}; o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
        o["no"], o["id"], o["name"] = no, kind, name; R[kind] = o; pd.DataFrame(dict(net=net, ex=ex)).to_csv(os.path.join(HERE, "results", "detail91_%s.csv" % kind))
        print(no, kind, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b["alpha"], 4), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results91.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
