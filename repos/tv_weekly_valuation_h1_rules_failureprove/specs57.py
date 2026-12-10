# -*- coding: utf-8 -*-
"""
第五十七轮（周线指标）、第五十八轮（长期估值带）里失败的 4 个候选：仓位、邻近变体、压力测试、判定。仓位在 long57.py，统计在 sim16.py（和第十六轮同一份）。
规则和通过标准来自《事先登记_第五十六到五十九轮.md》，这里只是照着实现，不做任何调参。判定的写法和第十六轮相同。
"""
import math

import numpy as np
import pandas as pd

import long57 as L
import sim16 as Z

HURDLE = 3.75                                    # 累计 233 个主检验，Bonferroni 校正 3.70，取 3.75
SPLIT = pd.Timestamp("2020-01-01")
SPECS = [
    dict(rd=57, no=204, id="W1", name="牛市支撑带（周线，20 周均线和 21 周指数均线）", kind="band", start="2013-01-01"),
    dict(rd=57, no=205, id="W2", name="周线 RSI(14) 在 50 上方就持有", kind="rsi", start="2013-01-01"),
    dict(rd=58, no=208, id="V2", name="幂律通道（逐日重新回归，历史排名 20% 买、80% 卖）", kind="powerlaw", start="2015-01-01"),
    dict(rd=58, no=209, id="V3", name="200 周均线热力图（均线 30 天涨幅的历史排名 20% 买、80% 卖）", kind="heat", start="2015-01-01"),
]
BY_ID = {s["id"]: s for s in SPECS}


def positions(spec, late=0, **kw):
    B = L.btc(spec["start"])
    k, lag = spec["kind"], 1 + late
    if k == "band":
        return L.pos_band(B, lag=lag, **kw)
    if k == "rsi":
        return L.pos_rsi(B, lag=lag, **kw)
    return L.pos_rank(B, k, lag=lag, **kw)


RANKV = [("10% 买、90% 卖", dict(lo=0.1, hi=0.9)), ("30% 买、70% 卖", dict(lo=0.3, hi=0.7)), ("20% 买、90% 卖", dict(lo=0.2, hi=0.9)), ("10% 买、80% 卖", dict(lo=0.1, hi=0.8))]
VAR = {"band": [("只看 20 周均线", dict(mode="sma")), ("只看 21 周指数均线", dict(mode="ema")), ("要连续两周", dict(confirm=2))],
       "rsi": [("高于 55 买、低于 45 卖", dict(hi=55.0, lo=45.0)), ("RSI(10)", dict(n=10)), ("RSI(21)", dict(n=21))],
       "powerlaw": RANKV, "heat": RANKV}


def variants(spec):
    return VAR[spec["kind"]]


def tstats(net, ret):
    a, b, t = Z.ols_alpha(net, ret)
    return dict(alpha=float(a * 365), beta=float(b), t=float(t))


def perf(r):
    r = pd.Series(r, dtype=float)
    eq = (1.0 + r).cumprod()
    sd = float(r.std()) * math.sqrt(365)
    mu = float(r.mean()) * 365
    return dict(ret=mu, vol=sd, sharpe=mu / sd if sd > 0 else float("nan"), mdd=float((eq / eq.cummax() - 1.0).min()), total=float(eq.iloc[-1] - 1.0))


def nz(x):
    return x if x == x else -math.inf


def verdict(full, trn, te, p, var, st):
    vt = [v["t"] for v in var.values()]
    vm = [v["alpha"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if nz(x) >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(v["alpha"] > 0 for v in st.values())
    c = {"全样本择时超额的 t ≥ %.2f" % HURDLE: bool(full["alpha"] > 0 and nz(full["t"]) >= HURDLE),
         "训练段和验证段的择时超额都为正，各自 t ≥ 2": bool(trn["alpha"] > 0 and te["alpha"] > 0 and nz(trn["t"]) >= 2.0 and nz(te["t"]) >= 2.0),
         "平移检验 p ≤ 0.001": bool(p <= 0.001),
         "邻近变体的择时超额全部为正，三分之二 t ≥ 1.5": bool(all_pos and two_thirds),
         "两项压力测试后择时超额仍为正": bool(st_ok)}
    if all(c.values()):
        v = "通过"
    elif full["alpha"] > 0 and nz(full["t"]) >= 2.0 and trn["alpha"] > 0 and te["alpha"] > 0 and p <= 0.05 and all_pos and st_ok:
        v = "待观察"
    else:
        v = "失败"
    return c, v


def evaluate(spec):
    B = L.btc(spec["start"])
    days = B.days[B.i0:]
    ret = B.ret[B.i0:]
    pos = positions(spec)
    net = Z.net_returns(pos, ret)
    m = np.asarray(days < SPLIT)
    res = dict(rd=spec["rd"], no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], lo=str(days[0].date()), hi=str(days[-1].date()), split=str(SPLIT.date()))
    res["all"], res["train"], res["test"] = tstats(net, ret), tstats(net[m], ret[m]), tstats(net[~m], ret[~m])
    p, ns = Z.shift_test(pos, ret)
    res["shift"] = dict(p=p, n=ns)
    stress = {"成本翻倍": tstats(Z.net_returns(pos, ret, 2 * Z.FEE), ret), "晚一天": tstats(Z.net_returns(positions(spec, late=1), ret), ret)}
    other = {"零成本": tstats(Z.net_returns(pos, ret, 0.0), ret)}
    var = {}
    for lab, kw in variants(spec):
        q = positions(spec, **kw)
        var[lab] = tstats(Z.net_returns(q, ret), ret)
        var[lab]["in_market"] = float(q.mean()); var[lab]["switches"] = int(np.abs(np.diff(q)).sum())
    res.update(stress=stress, other=other, variants=var)
    held = np.concatenate([[0.0], pos[:-1]])
    res["rule"], res["hold"] = perf(net), perf(ret)
    res["rule_train"], res["hold_train"], res["rule_test"], res["hold_test"] = perf(net[m]), perf(ret[m]), perf(net[~m]), perf(ret[~m])
    res["in_market"] = float(pos.mean())
    sw = np.flatnonzero(np.diff(pos) != 0) + 1
    res["switches"] = int(len(sw))
    res["trades"] = [dict(day=str(days[k].date()), to=int(pos[k]), price=float(B.P[B.i0 + k])) for k in sw]
    res["ret_in"] = float(ret[held == 1].mean() * 365) if (held == 1).any() else float("nan")
    res["ret_out"] = float(ret[held == 0].mean() * 365) if (held == 0).any() else float("nan")
    yr, rr, hd = pd.Series(net, index=days), pd.Series(ret, index=days), pd.Series(held, index=days)
    res["yearly"] = {int(y): dict(rule=float((1 + g).prod() - 1), hold=float((1 + rr[g.index]).prod() - 1), in_market=float(hd[g.index].mean())) for y, g in yr.groupby(yr.index.year)}
    res["checks"], res["verdict"] = verdict(res["all"], res["train"], res["test"], p, var, stress)
    return res, pd.DataFrame(dict(day=days, pos=pos, ret=ret, net=net))


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o
