# -*- coding: utf-8 -*-
"""
第十七轮的 5 个候选：怎么跑、对照、邻近变体、压力测试、判定。模拟在 sim.py。
规则和通过标准来自《事先登记_第十七轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import sim as Z

HURDLE = 3.5                                    # 累计 98 个主检验，Bonferroni 校正 3.475，取 3.5
SEED = {"X1": 171, "X2": 172, "X3": 173, "E1": 174, "E2": 175}
SPECS = [
    dict(no=99, id="X1", name="52 周高点（周度横截面）", kind="x1", group="port"),
    dict(no=100, id="X2", name="残差动量（周度横截面）", kind="x2", group="port"),
    dict(no=101, id="X3", name="残差短期反转（周度横截面）", kind="x3", group="port"),
    dict(no=102, id="E1", name="USDT 增发后做多 BTC", kind="e1", group="event"),
    dict(no=103, id="E2", name="现货带动的大涨做多、合约带动的大涨做空", kind="e2", group="event"),
]
BY_ID = {s["id"]: s for s in SPECS}
LATE = {"x1": "晚一天调仓", "x2": "晚一天调仓", "x3": "晚一天调仓", "e1": "晚一天进场", "e2": "晚一天进场"}
HOLD = {"e1": 7, "e2": 3}
_C = {}


def daily():
    if "x" not in _C:
        _C["x"] = Z.load_daily()
    return _C["x"]


def period(spec):
    """(序列的第一天, 最后一天, 训练段和验证段的分界)。"""
    return Z.START, Z.LAST_DAY, Z.SPLIT


# ---------------- 跑一遍 ----------------

def table(spec, **kw):
    """周度组合每个周日的分数（缓存在 sim 里）。"""
    k = spec["kind"]
    X = daily()
    if k == "x1":
        look = kw.get("look", 365)
        ath = kw.get("ath", False)
        need = {365: 180, 180: 90}[look]
        return Z.x1_table(X, look, need, ath), ("x1", look, need, ath)
    look = kw.get("look", 90)
    need = {90: 60, 180: 120}[look]
    L = kw.get("L", 28 if k == "x2" else 7)
    sign = 1 if k == "x2" else -1
    return Z.resid_table(X, look, need, L, sign), ("res", look, need, L, sign)


def port_lo(tab):
    X = daily()
    return X.days[min(tab)] if tab else Z.START


def run(spec, **kw):
    k = spec["kind"]
    if spec["group"] == "port":
        tab, _ = table(spec, **kw)
        kk = {a: b for a, b in kw.items() if a in ("cost_mult", "late", "nside", "rand", "every")}
        return Z.run_portfolio(daily(), tab, lo=port_lo(tab), **kk)
    if k == "e1":
        return Z.run_e1(daily(), **kw)
    if k == "e2":
        return Z.run_e2(daily(), **kw)
    raise ValueError(k)


def variants(spec):
    k = spec["kind"]
    return {
        "x1": [("用过去 180 天的最高价", dict(look=180)), ("用上线以来的最高价", dict(ath=True)), ("多空各 2 个", dict(nside=2)), ("每两周调一次仓", dict(every=2))],
        "x2": [("残差之和用最近 56 天", dict(L=56)), ("用最近 14 天", dict(L=14)), ("回归用过去 180 天", dict(look=180)), ("多空各 2 个", dict(nside=2))],
        "x3": [("残差之和用最近 3 天", dict(L=3)), ("用最近 14 天", dict(L=14)), ("回归用过去 180 天", dict(look=180)), ("多空各 2 个", dict(nside=2))],
        "e1": [("门槛 0.2%", dict(thr=0.002)), ("门槛 1%", dict(thr=0.01)), ("拿 3 天", dict(hold=3)), ("拿 14 天", dict(hold=14))],
        "e2": [("门槛 8%", dict(thr=0.08)), ("门槛 10%", dict(thr=0.10)), ("拿 1 天", dict(hold=1)), ("拿 7 天", dict(hold=7))],
    }[k]


# ---------------- 统计 ----------------

def ev_hi(spec, hold=None):
    """事件类日序列的最后一天。E1 的信号只到 2026-05-24（用到 05-23 的流通量），序列到最后一笔能平仓的那天。"""
    if spec["kind"] == "e1":
        h = HOLD["e1"] if hold is None else hold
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


def nz(x):
    return x if x == x else -math.inf


def verdict(c_all, c_edge, trn, te, etr, ete, var, st):
    vt = [nz(v["t"]) for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(v["mean"] > 0 for v in st.values())
    c = {"扣成本后为正，t ≥ %.1f" % HURDLE: bool(c_all["mean"] > 0 and nz(c_all["t"]) >= HURDLE),
         "超出随手进场（随手选币）的部分为正，t ≥ %.1f" % HURDLE: bool(c_edge["mean"] > 0 and nz(c_edge["t"]) >= HURDLE),
         "训练段、验证段扣成本后都为正且 t ≥ 2，超出的部分两段都为正": bool(trn["mean"] > 0 and te["mean"] > 0 and nz(trn["t"]) >= 2.0 and nz(te["t"]) >= 2.0
                                                    and etr["mean"] > 0 and ete["mean"] > 0),
         "邻近变体扣成本后全部为正，三分之二 t ≥ 1.5": bool(all_pos and two_thirds),
         "两项压力测试后扣成本仍为正": bool(st_ok)}
    if all(c.values()):
        v = "通过"
    elif (c_all["mean"] > 0 and nz(c_all["t"]) >= 2.0 and c_edge["mean"] > 0 and nz(c_edge["t"]) >= 2.0 and trn["mean"] > 0 and te["mean"] > 0
          and all_pos and st_ok):
        v = "待观察"
    else:
        v = "失败"
    return c, v


# ---------------- 评估：事件类 ----------------

def controls(spec, tr, debug=None):
    return Z.controls_daily(daily(), tr, SEED[spec["id"]], debug=debug)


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
    if k == "e2":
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
    res["weeks_full"] = sum(1 for sc in tab.values() if len(sc) >= 6)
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
    res["checks"], res["verdict"] = verdict(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    det = pd.DataFrame(dict(net=net, gross=gross, ctrl_net=cn, ctrl_gross=cg))
    det.index.name = "day"
    return res, det.reset_index()


def evaluate(spec):
    return evaluate_event(spec) if spec["group"] == "event" else evaluate_port(spec)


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
