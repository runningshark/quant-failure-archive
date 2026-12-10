# -*- coding: utf-8 -*-
"""
第十五轮的 12 个候选：怎么跑、对照、邻近变体、压力测试、判定。模拟在 sim.py。
规则和通过标准来自《事先登记_第十五轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import sim as Z

HURDLE = 3.5                                    # 累计 87 个主检验，Bonferroni 校正 3.44，取 3.5
SEED = {"OF1": 151, "OF2": 152, "OF3": 153, "ML1": 154, "ML2": 155, "V1": 156, "V2": 157, "M1": 158, "M2": 159, "M3": 160, "S1": 161, "D1": 162}
SPECS = [
    dict(no=84, id="OF1", name="主动买入占比高的做多（周度横截面）", kind="of1", group="port"),
    dict(no=85, id="OF2", name="主动买入占比的极端日", kind="of2", group="event"),
    dict(no=86, id="OF3", name="大单日跟随", kind="of3", group="event"),
    dict(no=87, id="ML1", name="岭回归选币（周度）", kind="ridge", group="port"),
    dict(no=88, id="ML2", name="梯度提升树选币（周度）", kind="gbm", group="port"),
    dict(no=89, id="V1", name="隐含波动率飙升后做多 BTC", kind="v1", group="event"),
    dict(no=90, id="V2", name="波动率风险溢价为正时持有 BTC", kind="v2", group="timing"),
    dict(no=91, id="M1", name="实际利率下降时持有 BTC", kind="m1", group="timing"),
    dict(no=92, id="M2", name="美元走弱时持有 BTC", kind="m2", group="timing"),
    dict(no=93, id="M3", name="FOMC 公布前 24 小时做多 BTC", kind="m3", group="event"),
    dict(no=94, id="S1", name="恐惧贪婪指数择时", kind="s1", group="timing"),
    dict(no=95, id="D1", name="BTC 市占率趋势", kind="d1", group="event"),
]
BY_ID = {s["id"]: s for s in SPECS}
LATE = {"of1": "晚一天调仓", "ridge": "晚一天调仓", "gbm": "晚一天调仓", "of2": "晚一天进场", "of3": "晚一天进场", "v1": "晚一天进场",
        "d1": "晚一天进场", "m3": "晚一根进场", "v2": "指标再晚一天", "m1": "指标再晚一天", "m2": "指标再晚一天", "s1": "指标再晚一天"}
HOLD = {"of2": 3, "of3": 3, "v1": 7, "d1": 7, "m3": 1}
_C = {}


def daily():
    if "x" not in _C:
        _C["x"] = Z.load_daily()
    return _C["x"]


def spot():
    if "b" not in _C:
        _C["b"] = Z.load_spot()
    return _C["b"]


def hourly():
    if "h" not in _C:
        _C["h"] = Z.load_hourly()
    return _C["h"]


def period(spec):
    """(序列的第一天, 最后一天, 训练段和验证段的分界)。"""
    k = spec["kind"]
    if k in ("v1", "v2"):
        return (Z.BVOL_START if k == "v1" else Z.BVOL_START + pd.Timedelta(days=1)), Z.LAST_DAY, Z.SPLIT_V
    if k in ("m1", "m2", "m3"):
        return pd.Timestamp("2017-09-01"), Z.LAST_DAY, Z.SPLIT
    if k == "s1":
        return pd.Timestamp("2018-02-01"), Z.LAST_DAY, Z.SPLIT
    return Z.START, Z.LAST_DAY, Z.SPLIT


# ---------------- 跑一遍 ----------------

def table(spec, **kw):
    """周度组合每个周日的分数（缓存）。"""
    k = spec["kind"]
    X = daily()
    if k == "of1":
        key = ("of1", kw.get("look", 7), kw.get("demean", False))
        if key not in _C:
            _C[key] = Z.taker_table(X, key[1], key[2])
    elif k == "ridge":
        key = ("ridge", kw.get("lam", 0.01), kw.get("window"), kw.get("refit", 1))
        if key not in _C:
            coef = {}
            _C[key] = Z.ridge_table(X, lam=key[1], window=key[2], refit=key[3], keep_coef=coef)
            _C[key + ("coef",)] = coef
    else:
        key = ("gbm", kw.get("n_trees", 100), kw.get("depth", 2), kw.get("window"))
        if key not in _C:
            sp = {}
            _C[key] = Z.gbm_table(X, n_trees=key[1], depth=key[2], window=key[3], keep_split=sp)
            _C[key + ("split",)] = sp
    return _C[key], key


def port_lo(tab):
    X = daily()
    return X.days[min(tab)] if tab else Z.START


def run(spec, **kw):
    k = spec["kind"]
    if spec["group"] == "port":
        tab, _ = table(spec, **kw)
        kk = {a: b for a, b in kw.items() if a in ("cost_mult", "late", "nside", "rand", "every")}
        return Z.run_portfolio(daily(), tab, lo=port_lo(tab), **kk)
    if k in ("of2", "of3"):
        return Z.run_flow_events(daily(), "share" if k == "of2" else "size", **kw)
    if k == "v1":
        return Z.run_v1(daily(), **kw)
    if k == "d1":
        return Z.run_d1(daily(), **kw)
    if k == "m3":
        return Z.run_m3(hourly(), **kw)
    raise ValueError(k)


def variants(spec):
    k = spec["kind"]
    return {
        "of1": [("只看过去 1 天", dict(look=1)), ("看过去 30 天", dict(look=30)), ("减去自己过去 90 天的平均占比", dict(demean=True)), ("多空各 2 个", dict(nside=2))],
        "of2": [("门槛 1.5 个标准差", dict(thr=1.5)), ("门槛 3 个标准差", dict(thr=3.0)), ("拿 1 天", dict(hold=1)), ("拿 7 天", dict(hold=7))],
        "of3": [("门槛 1.5 个标准差", dict(thr=1.5)), ("门槛 3 个标准差", dict(thr=3.0)), ("拿 1 天", dict(hold=1)), ("拿 7 天", dict(hold=7))],
        "ridge": [("λ = 0.1 × 样本数", dict(lam=0.1)), ("只用最近 104 周训练", dict(window=104)), ("多空各 2 个", dict(nside=2)), ("每 4 周重新训练", dict(refit=4))],
        "gbm": [("200 棵树", dict(n_trees=200)), ("深度 3", dict(depth=3)), ("只用最近 104 周训练", dict(window=104)), ("多空各 2 个", dict(nside=2))],
        "v1": [("第 80 百分位", dict(pct=80)), ("第 95 百分位", dict(pct=95)), ("拿 3 天", dict(hold=3)), ("拿 14 天", dict(hold=14))],
        "v2": [("已实现波动率用 14 天", dict(rv=14)), ("用 60 天", dict(rv=60)), ("溢价 > 5 才持有", dict(thr=5.0)), ("溢价高于前 90 天的中位数", dict(med=True))],
        "m1": [("和第 10 个观测前比", dict(back=10)), ("和第 60 个观测前比", dict(back=60)), ("用 5 年期", dict(which="5")), ("低于最近 50 个观测的平均", dict(ma=50))],
        "m2": [("20 个观测的平均", dict(ma=20)), ("100 个观测的平均", dict(ma=100)), ("和第 20 个观测前比", dict(back=20)), ("只用 t−14 天及以前的值", dict(lag=14))],
        "m3": [("公布前 12 小时进场", dict(before=12)), ("公布前 48 小时进场", dict(before=48)), ("公布后 2 小时才平仓", dict(after=2)), ("拿到公布那天的 UTC 收盘", dict(to_close=True))],
        "s1": [("20 / 80", dict(lo=20, hi=80)), ("30 / 70", dict(lo=30, hi=70)), ("用 7 天平均", dict(avg=7)), ("到“贪婪”（≥ 55）就卖", dict(hi=55))],
        "d1": [("门槛 1 个百分点", dict(thr=0.01)), ("门槛 3 个百分点", dict(thr=0.03)), ("用 60 天的变化", dict(win=60)), ("拿 14 天", dict(hold=14))],
    }[k]


# ---------------- 统计 ----------------

def ev_hi(spec, hold=None):
    """事件类日序列的最后一天。D1 的信号只到 2026-05-24（用到 05-23 的市占率），序列到最后一笔能平仓的那天。"""
    if spec["kind"] == "d1":
        h = HOLD["d1"] if hold is None else hold
        return min(Z.LAST_DAY, Z.CM_LAST + pd.Timedelta(days=1 + h))
    return Z.LAST_DAY


def net_stats(tr, lo, hi):
    if len(tr) == 0:
        return dict(n=0, mean=float("nan"), t=float("nan"), per_year=0.0)
    x = Z.daily(tr.R_net.values, tr.t_x.values, lo, hi)
    s = Z.series_stats(x)
    r = tr.R_net
    s.update(n=int(len(tr)), n_per_year=float(len(tr) / ((hi - lo).days + 1) * 365), mean=float(r.mean()), mean_gross=float(tr.R_gross.mean()),
             win=float((r > 0).mean()), avg_win=float(r[r > 0].mean()) if (r > 0).any() else float("nan"),
             avg_loss=float(r[r <= 0].mean()) if (r <= 0).any() else float("nan"), cost=float((tr.R_gross - tr.R_net).mean()))
    if "fund" in tr:
        s["fund"] = float((tr.d * tr.fund).mean())
    if "early" in tr:
        s["early"] = int(tr.early.sum())
    return s


def pair_stats(v, t_e, lo, hi):
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    x = Z.daily(v[ok], np.asarray(t_e)[ok], lo, hi)
    return dict(n=int(ok.sum()), mean=float(v[ok].mean()) if ok.any() else float("nan"), t=Z.nw_t(x.values), per_year=float(x.mean() * 365))


def day_stats(x, lo, hi):
    x = x[(x.index >= lo) & (x.index <= hi)]
    s = Z.series_stats(x.values)
    s.update(mean=float(x.mean()), n=int(len(x)), annual=float(x.mean() * 365))
    return s


def verdict(c_all, c_edge, trn, te, etr, ete, var, st):
    vt = [v["t"] for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(v["mean"] > 0 for v in st.values())
    c = {"扣成本后为正，t ≥ %.1f" % HURDLE: bool(c_all["mean"] > 0 and c_all["t"] >= HURDLE),
         "超出随手进场（随手选币）的部分为正，t ≥ %.1f" % HURDLE: bool(c_edge["mean"] > 0 and c_edge["t"] >= HURDLE),
         "训练段、验证段扣成本后都为正且 t ≥ 2，超出的部分两段都为正": bool(trn["mean"] > 0 and te["mean"] > 0 and trn["t"] >= 2.0 and te["t"] >= 2.0
                                                    and etr["mean"] > 0 and ete["mean"] > 0),
         "邻近变体扣成本后全部为正，三分之二 t ≥ 1.5": bool(all_pos and two_thirds),
         "两项压力测试后扣成本仍为正": bool(st_ok)}
    if all(c.values()):
        v = "通过"
    elif (c_all["mean"] > 0 and c_all["t"] >= 2.0 and c_edge["mean"] > 0 and c_edge["t"] >= 2.0 and trn["mean"] > 0 and te["mean"] > 0
          and all_pos and st_ok):
        v = "待观察"
    else:
        v = "失败"
    return c, v


def nz(x):
    return x if x == x else -math.inf


def verdict_timing(full, trn, te, p, var, st):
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


# ---------------- 评估：事件类 ----------------

def controls(spec, tr, debug=None):
    k = spec["kind"]
    if k == "m3":
        return Z.controls_m3(hourly(), tr, SEED[spec["id"]], debug=debug)
    return Z.controls_daily(daily(), tr, "d1" if k == "d1" else "x", SEED[spec["id"]], debug=debug)


def evaluate_event(spec):
    k = spec["kind"]
    lo, hi, split = period(spec)
    hi = ev_hi(spec)
    tr = run(spec)
    ctrl, cnt = controls(spec, tr)
    tr["ctrl"], tr["n_ctrl"] = ctrl, cnt
    m = np.asarray(pd.to_datetime(tr.t_e, unit="ms") < split)
    hi_tr = split - pd.Timedelta(days=1) + pd.Timedelta(days=HOLD[k])
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="event", lo=lo, hi=hi, split=split)
    res["all"] = net_stats(tr, lo, hi)
    res["train"] = net_stats(tr[m], lo, hi_tr)
    res["test"] = net_stats(tr[~m], split, hi)
    ed = tr.R_gross.values - ctrl
    res["edge"] = pair_stats(ed, tr.t_e.values, lo, hi)
    res["edge"].update(actual=float(tr.R_gross.mean()), ctrl=float(np.nanmean(ctrl)), n_ctrl_mean=float(cnt[cnt > 0].mean()) if (cnt > 0).any() else 0.0,
                       no_ctrl=int((cnt == 0).sum()))
    res["edge_train"] = pair_stats(ed[m], tr.t_e.values[m], lo, split - pd.Timedelta(days=1))
    res["edge_test"] = pair_stats(ed[~m], tr.t_e.values[~m], split, hi)
    stress = {"成本翻倍": net_stats(run(spec, cost_mult=2.0), lo, hi), LATE[k]: net_stats(run(spec, late=1), lo, hi)}
    other = {"零成本": net_stats(run(spec, cost_mult=0.0), lo, hi)}
    var = {}
    for lab, kw in variants(spec):
        var[lab] = net_stats(run(spec, **kw), lo, ev_hi(spec, kw.get("hold")))
    res.update(stress=stress, other=other, variants=var)
    if (tr.d < 0).any():
        res["long"] = net_stats(tr[tr.d > 0], lo, hi)
        res["short"] = net_stats(tr[tr.d < 0], lo, hi)
        res["edge_long"] = pair_stats(ed[tr.d.values > 0], tr.t_e.values[tr.d.values > 0], lo, hi)
        res["edge_short"] = pair_stats(ed[tr.d.values < 0], tr.t_e.values[tr.d.values < 0], lo, hi)
    ty = pd.to_datetime(tr.t_e, unit="ms").dt.year.values
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), gross=float(g.R_gross.mean()), edge=float(np.nanmean(g.R_gross - g.ctrl)))
                     for y, g in tr.groupby(ty)}
    if k in ("of2", "of3"):
        res["by_symbol"] = {s: dict(n=int(len(g)), mean=float(g.R_net.mean())) for s, g in tr.groupby("sym")}
    res["checks"], res["verdict"] = verdict(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    return res, tr


# ---------------- 评估：周度组合 ----------------

def evaluate_port(spec):
    k = spec["kind"]
    _, hi, split = period(spec)
    net, gross, info = run(spec)
    tab, key = table(spec)
    lo = port_lo(tab)
    rn, rg = [], []
    for j in range(Z.K_CTRL):
        a, b, _ = run(spec, rand=SEED[spec["id"]] * 100 + j)
        rn.append(a)
        rg.append(b)
    cn = pd.concat(rn, axis=1).mean(axis=1)
    cg = pd.concat(rg, axis=1).mean(axis=1)
    edge = net - cn
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="port", lo=lo, hi=hi, split=split)
    res["all"] = day_stats(net, lo, hi)
    res["train"] = day_stats(net, lo, split - pd.Timedelta(days=1))
    res["test"] = day_stats(net, split, hi)
    res["ctrl"] = day_stats(cn, lo, hi)
    res["edge"] = day_stats(edge, lo, hi)
    res["edge_train"] = day_stats(edge, lo, split - pd.Timedelta(days=1))
    res["edge_test"] = day_stats(edge, split, hi)
    res["gross"] = day_stats(gross, lo, hi)
    res["ctrl_gross"] = day_stats(cg, lo, hi)
    res["edge_gross"] = day_stats(gross - cg, lo, hi)
    res["info"] = info
    res["weeks"] = len(tab)
    stress = {"成本翻倍": day_stats(run(spec, cost_mult=2.0)[0], lo, hi), LATE[k]: day_stats(run(spec, late=1)[0], lo, hi)}
    other = {"零成本": day_stats(run(spec, cost_mult=0.0)[0], lo, hi)}
    var = {}
    for lab, kw in variants(spec):
        a = run(spec, **kw)[0]
        tv, _ = table(spec, **kw)
        var[lab] = day_stats(a, port_lo(tv), hi)
    res.update(stress=stress, other=other, variants=var)
    res["yearly"] = {int(y): dict(days=int(len(g)), annual=float(g.mean() * 365), edge=float(edge[g.index].mean() * 365))
                     for y, g in net[net.index >= lo].groupby(net[net.index >= lo].index.year)}
    if k == "ridge":
        coef = _C[key + ("coef",)]
        B = np.array([coef[i] for i in sorted(coef)])
        res["coef_mean"] = dict(zip(Z.FEATS, B.mean(axis=0).tolist()))
        res["coef_last"] = dict(zip(Z.FEATS, B[-1].tolist()))
        res["coef_pos_share"] = dict(zip(Z.FEATS, (B > 0).mean(axis=0).tolist()))
    if k == "gbm":
        sp = _C[key + ("split",)]
        S = np.array([sp[i] for i in sorted(sp)])
        res["split_share"] = dict(zip(Z.FEATS, (S.sum(axis=0) / S.sum()).tolist()))
    res["checks"], res["verdict"] = verdict(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    det = pd.DataFrame(dict(net=net, gross=gross, ctrl_net=cn, ctrl_gross=cg))
    det.index.name = "day"
    return res, det.reset_index()


# ---------------- 评估：择时规则 ----------------

def timing_pos(spec, days, lag_extra=0, **kw):
    B = spot()
    k = spec["kind"]
    if k == "v2":
        return Z.pos_v2(B, days, lag=1 + lag_extra, **kw)
    if k == "m1":
        return Z.pos_m1(B, days, lag=1 + lag_extra, **kw)
    if k == "m2":
        kw = dict(kw)
        lag = kw.pop("lag", 10)
        return Z.pos_m2(B, days, lag=lag + lag_extra, **kw)
    if k == "s1":
        return Z.pos_s1(B, days, lag=0 + lag_extra, **kw)
    raise ValueError(k)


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


def evaluate_timing(spec, shifts=True):
    k = spec["kind"]
    lo, hi, split = period(spec)
    B = spot()
    days = B.days[(B.days >= lo) & (B.days <= hi)]
    ret = B.ret.reindex(days).values.astype(float)
    pos = timing_pos(spec, days)
    net = Z.net_returns(pos, ret)
    m = np.asarray(days < split)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="timing", lo=lo, hi=hi, split=split)
    res["all"] = tstats(net, ret)
    res["train"] = tstats(net[m], ret[m])
    res["test"] = tstats(net[~m], ret[~m])
    if shifts:
        p, ns = Z.shift_test(pos, ret)
        res["shift"] = dict(p=p, n=ns)
    stress = {"成本翻倍": tstats(Z.net_returns(pos, ret, 2 * Z.FEE), ret),
              LATE[k]: tstats(Z.net_returns(timing_pos(spec, days, lag_extra=1), ret), ret)}
    other = {"零成本": tstats(Z.net_returns(pos, ret, 0.0), ret)}
    var = {}
    for lab, kw in variants(spec):
        q = timing_pos(spec, days, **kw)
        var[lab] = tstats(Z.net_returns(q, ret), ret)
        var[lab]["in_market"] = float(q.mean())
    res.update(stress=stress, other=other, variants=var)
    held = np.concatenate([[0.0], pos[:-1]])
    res["rule"] = perf(net)
    res["hold"] = perf(ret)
    res["in_market"] = float(pos.mean())
    res["switches"] = int(np.abs(np.diff(np.concatenate([[0.0], pos]))).sum())
    res["ret_in"] = float(ret[held == 1].mean() * 365) if (held == 1).any() else float("nan")
    res["ret_out"] = float(ret[held == 0].mean() * 365) if (held == 0).any() else float("nan")
    res["vol_in"] = float(ret[held == 1].std() * math.sqrt(365)) if (held == 1).sum() > 2 else float("nan")
    res["vol_out"] = float(ret[held == 0].std() * math.sqrt(365)) if (held == 0).sum() > 2 else float("nan")
    yr = pd.Series(net, index=days)
    rr = pd.Series(ret, index=days)
    res["yearly"] = {int(y): dict(rule=float((1 + g).prod() - 1), hold=float((1 + rr[g.index]).prod() - 1), in_market=float(pd.Series(held, index=days)[g.index].mean()))
                     for y, g in yr.groupby(yr.index.year)}
    res["checks"], res["verdict"] = verdict_timing(res["all"], res["train"], res["test"], res["shift"]["p"] if shifts else 1.0, var, stress)
    det = pd.DataFrame(dict(day=days, pos=pos, ret=ret, net=net))
    return res, det


def evaluate(spec):
    g = spec["group"]
    if g == "event":
        return evaluate_event(spec)
    if g == "port":
        return evaluate_port(spec)
    return evaluate_timing(spec)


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
