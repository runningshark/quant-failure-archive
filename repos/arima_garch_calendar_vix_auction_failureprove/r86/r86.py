# -*- coding: utf-8 -*-
"""第八十六轮（第 308–310 条）：Ken French 数据库的美股因子组合——动量 UMD、价值 HML、盈利 RMW——扣掉假设的交易成本以后，长期平均收益是否显著为正（美股）。用法：py r86.py count | py r86.py"""
import json, os, sys
import numpy as np, pandas as pd, statsmodels.api as sm
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); HURDLE = 3.8; END = pd.Timestamp("2026-09-30")
SPEC = {"UMD": (308, "动量因子 UMD：做多过去 12 个月（跳过最近 1 个月）涨得最多的美股，做空涨得最少的", "umd_daily.csv", "mom", "1927-01-01", "1977-01-01", 0.04),
        "HML": (309, "价值因子 HML：做多账面市值比高的美股，做空低的", "hml_daily.csv", "hml", "1927-01-01", "1977-01-01", 0.01),
        "RMW": (310, "盈利因子 RMW：做多盈利能力强的美股，做空弱的", "rmw_daily.csv", "rmw", "1963-07-01", "1995-01-01", 0.01)}


def series(k):
    s = SPEC[k]; x = pd.read_csv(os.path.join(D, s[2]), parse_dates=["date"]).set_index("date")[s[3]] / 100.0; return x[(x.index >= s[4]) & (x.index <= END)]


def nw_mean(x, lags=10):
    m = sm.OLS(np.asarray(x, float), np.ones(len(x))).fit(cov_type="HAC", cov_kwds=dict(maxlags=lags, use_correction=False)); return float(m.params[0]), float(m.tvalues[0])


def evaluate(k):
    s = SPEC[k]; r = series(k); c = s[6] / 252; net = r - c; split = pd.Timestamp(s[5])
    a, t = nw_mean(net); a1, t1 = nw_mean(net[net.index < split]); a2, t2 = nw_mean(net[net.index >= split]); ac, tc = nw_mean(r - 2 * c); g, tg = nw_mean(r)
    m = (1 + net).groupby(net.index.to_period("M")).prod() - 1
    var = {"去掉每年 1 月": net[net.index.month != 1], "月度收益（Newey-West 3 阶）": m, "1963 年起": net[net.index >= "1963-07-01"]}
    V = {}
    for name, v in var.items():
        av, tv = nw_mean(v, 3 if "月度" in name else 10); V[name] = dict(mean=av * (12 if "月度" in name else 252), t=tv)
    eq = (1 + net).cumprod(); o = dict(no=s[0], name=s[1], id=k, n=int(len(net)), start=str(net.index[0].date()), end=str(net.index[-1].date()), cost_per_year=s[6], mean=a * 252, t=t, gross=g * 252, t_gross=tg,
             mean_train=a1 * 252, t_train=t1, mean_test=a2 * 252, t_test=t2, mean_cost2=ac * 252, t_cost2=tc, sharpe=float(net.mean() / net.std() * 252 ** .5), mdd=float((eq / eq.cummax() - 1).min()),
             by_decade={int(y): float(g_.mean() * 252) for y, g_ in net.groupby((net.index.year // 10) * 10)}, variants=V)
    ch = {"扣成本后平均收益 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "成本翻倍后 t ≥ 2": tc >= 2, "变体全部为正": all(v["mean"] > 0 for v in V.values())}
    o["checks"] = {a_: bool(b_) for a_, b_ in ch.items()}; o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, net


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in SPEC: r = series(k); print(k, "%s 到 %s，%d 个交易日" % (r.index[0].date(), r.index[-1].date(), len(r)))
        return
    R = {}
    for k in SPEC:
        o, net = evaluate(k); R[k] = o; net.to_csv(os.path.join(HERE, "results", "detail86_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_decade", "variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b["mean"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results86.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
