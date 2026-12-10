# -*- coding: utf-8 -*-
"""
第十六轮公开的 3 个候选（都失败了）：仓位、邻近变体、压力测试、判定。模拟在 sim.py。
登记的另外 3 条（Pi 周期、减半周期、十月必涨）没有被判为失败，不在失败档案里，这里不放它们。
规则和通过标准来自《事先登记_第十六轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import sim as Z

HURDLE = 3.5                                     # 累计 93 个主检验，Bonferroni 校正 3.46，取 3.5
SPECS = [
    dict(no=96, id="P1", name="梅耶倍数（2.4 卖、1.0 买）", kind="mayer"),
    dict(no=97, id="P3", name="两年均线乘数（5 倍卖、1 倍买）", kind="2yma"),
    dict(no=98, id="S1", name="五月卖出（11 月到 4 月持有）", kind="sellmay"),
]
BY_ID = {s["id"]: s for s in SPECS}
SEASONAL = {"sellmay"}
_C = {}


def btc():
    if "b" not in _C:
        _C["b"] = Z.load()
    return _C["b"]


def positions(spec, late=0, **kw):
    B = btc()
    k = spec["kind"]
    lag = 1 + late
    if k == "mayer":
        return Z.pos_mayer(B, lag=lag, **kw)
    if k == "2yma":
        return Z.pos_2yma(B, lag=lag, **kw)
    return Z.pos_months(B, kw.get("months", {11, 12, 1, 2, 3, 4}), late=late)


def variants(spec):
    k = spec["kind"]
    return {
        "mayer": [("2.0 / 1.0", dict(hi=2.0, lo=1.0)), ("2.8 / 1.0", dict(hi=2.8, lo=1.0)), ("2.4 / 0.8", dict(hi=2.4, lo=0.8)), ("2.4 / 1.2", dict(hi=2.4, lo=1.2))],
        "2yma": [("4 倍 / 1 倍", dict(hi=4.0)), ("6 倍 / 1 倍", dict(hi=6.0)), ("5 倍 / 0.8 倍", dict(lo=0.8)), ("5 倍 / 1.2 倍", dict(lo=1.2))],
        "sellmay": [("10 月到 4 月", dict(months={10, 11, 12, 1, 2, 3, 4})), ("11 月到 5 月", dict(months={11, 12, 1, 2, 3, 4, 5})),
                    ("12 月到 4 月", dict(months={12, 1, 2, 3, 4})), ("11 月到 3 月", dict(months={11, 12, 1, 2, 3}))],
    }[k]


def tstats(net, ret):
    a, b, t = Z.ols_alpha(net, ret)
    return dict(alpha=float(a * 365), beta=float(b), t=float(t))


def perf(r):
    r = pd.Series(r, dtype=float)
    eq = (1.0 + r).cumprod()
    sd = float(r.std()) * math.sqrt(365)
    mu = float(r.mean()) * 365
    return dict(ret=mu, vol=sd, sharpe=mu / sd if sd > 0 else float("nan"), mdd=float((eq / eq.cummax() - 1.0).min()), total=float(eq.iloc[-1] - 1.0),
                cagr=float(eq.iloc[-1] ** (365.0 / len(r)) - 1.0) if eq.iloc[-1] > 0 else -1.0)


def nz(x):
    return x if x == x else -math.inf


def verdict(full, trn, te, p, var, st):
    vt = [v["t"] for v in var.values()]
    vm = [v["alpha"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(v["alpha"] > 0 for v in st.values())
    c = {"全样本择时超额的 t ≥ %.1f" % HURDLE: bool(full["alpha"] > 0 and nz(full["t"]) >= HURDLE),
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


def evaluate(spec, shifts=True):
    B = btc()
    days = Z.period_days(B)
    ret = B.ret[B.i0:]
    pos = positions(spec)
    net = Z.net_returns(pos, ret)
    m = np.asarray(days < Z.SPLIT)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], lo=days[0], hi=days[-1], split=Z.SPLIT)
    res["all"] = tstats(net, ret)
    res["train"] = tstats(net[m], ret[m])
    res["test"] = tstats(net[~m], ret[~m])
    if shifts:
        p, ns = Z.shift_test(pos, ret, seasonal=spec["kind"] in SEASONAL)
        res["shift"] = dict(p=p, n=ns)
    stress = {"成本翻倍": tstats(Z.net_returns(pos, ret, 2 * Z.FEE), ret), "晚一天": tstats(Z.net_returns(positions(spec, late=1), ret), ret)}
    other = {"零成本": tstats(Z.net_returns(pos, ret, 0.0), ret)}
    var = {}
    for lab, kw in variants(spec):
        q = positions(spec, **kw)
        var[lab] = tstats(Z.net_returns(q, ret), ret)
        var[lab]["in_market"] = float(q.mean())
        var[lab]["switches"] = int(np.abs(np.diff(np.concatenate([[1.0 if spec["kind"] in ("mayer", "2yma") else 0.0], q]))).sum())
    res.update(stress=stress, other=other, variants=var)
    held = np.concatenate([[0.0], pos[:-1]])
    res["rule"] = perf(net)
    res["hold"] = perf(ret)
    res["rule_train"], res["hold_train"] = perf(net[m]), perf(ret[m])
    res["rule_test"], res["hold_test"] = perf(net[~m]), perf(ret[~m])
    res["in_market"] = float(pos.mean())
    start_state = 1.0 if spec["kind"] in ("mayer", "2yma") else 0.0
    sw = np.flatnonzero(np.diff(np.concatenate([[start_state], pos])) != 0)
    res["switches"] = int(len(sw))
    res["trades"] = [dict(day=str(days[k].date()), to=int(pos[k]), price=float(B.P[B.i0 + k])) for k in sw] if spec["kind"] in ("mayer", "2yma") else []
    res["ret_in"] = float(ret[held == 1].mean() * 365) if (held == 1).any() else float("nan")
    res["ret_out"] = float(ret[held == 0].mean() * 365) if (held == 0).any() else float("nan")
    res["vol_in"] = float(ret[held == 1].std() * math.sqrt(365)) if (held == 1).sum() > 2 else float("nan")
    res["vol_out"] = float(ret[held == 0].std() * math.sqrt(365)) if (held == 0).sum() > 2 else float("nan")
    yr = pd.Series(net, index=days)
    rr = pd.Series(ret, index=days)
    hd = pd.Series(held, index=days)
    res["yearly"] = {int(y): dict(rule=float((1 + g).prod() - 1), hold=float((1 + rr[g.index]).prod() - 1), in_market=float(hd[g.index].mean()))
                     for y, g in yr.groupby(yr.index.year)}
    res["checks"], res["verdict"] = verdict(res["all"], res["train"], res["test"], res["shift"]["p"] if shifts else 1.0, var, stress)
    det = pd.DataFrame(dict(day=days, pos=pos, ret=ret, net=net))
    return res, det


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return str(o.date())
    return o
