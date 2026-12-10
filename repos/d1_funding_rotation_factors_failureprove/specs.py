# -*- coding: utf-8 -*-
"""
第十四轮的 6 个候选：怎么跑、对照、邻近变体、压力测试、判定。模拟在 sim.py。
规则和通过标准来自《事先登记_第十四轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
import sim as Z

HURDLE = 3.5                                    # 累计 75 个主检验，Bonferroni 校正 3.40，取 3.5
SEED = {"H1": 141, "H2": 142, "H3": 143, "H4": 144, "H5": 145, "H6": 146}
SPECS = [
    dict(no=78, id="H1", name="负资金费做多", kind="fund", group="event"),
    dict(no=79, id="H2", name="升水过高做空", kind="basis", group="event"),
    dict(no=80, id="H3", name="BTC 领涨、山寨补涨", kind="leadlag", group="event"),
    dict(no=81, id="H4", name="BTC 强势之后换山寨", kind="rot", group="event"),
    dict(no=82, id="H5", name="低贝塔", kind="beta", group="port"),
    dict(no=83, id="H6", name="偏度（彩票效应）", kind="skew", group="port"),
]
BY_ID = {s["id"]: s for s in SPECS}
HOLD_DAYS = {"fund": 3, "basis": 3, "leadlag": 1, "rot": 7}     # 训练段的日序列多算几天，接住跨过 2024-01-01 才平仓的单
LATE = {"fund": "晚一天进场", "basis": "晚一天进场", "leadlag": "晚一根进场", "rot": "晚一天进场", "beta": "晚一天调仓", "skew": "晚一天调仓"}
_C = {}


def daily():
    if "x" not in _C:
        _C["x"] = Z.load_daily()
    return _C["x"]


def hourly():
    if "s" not in _C:
        _C["s"] = G.load()
        _C["b"] = Z.btc_close(_C["s"])
    return _C["s"]


def run(spec, **kw):
    k = spec["kind"]
    if k == "leadlag":
        S = hourly()
        return Z.run_leadlag(S, B=_C["b"], **kw)
    if k in ("fund", "basis", "rot"):
        return Z.run_events_daily(daily(), k, **kw)
    return Z.run_portfolio(daily(), k, **kw)


def variants(spec):
    k = spec["kind"]
    if k == "fund":
        return [("门槛 −0.1%", dict(thr=-0.001)), ("只要是负的", dict(thr=0.0)), ("拿 1 天", dict(hold=1)), ("拿 7 天", dict(hold=7))]
    if k == "basis":
        return [("门槛 +0.1%", dict(thr=0.001)), ("门槛 +0.3%", dict(thr=0.003)), ("拿 1 天", dict(hold=1)), ("拿 7 天", dict(hold=7))]
    if k == "leadlag":
        return [("5% 和 5 个百分点", dict(th=0.05, lag=0.05)), ("2% 和 2 个百分点", dict(th=0.02, lag=0.02)), ("拿 12 根", dict(hold=12)), ("拿 48 根", dict(hold=48))]
    if k == "rot":
        return [("门槛 10%", dict(thr=0.10)), ("门槛 25%", dict(thr=0.25)), ("用 60 天的涨幅", dict(win=60)), ("拿 14 天", dict(hold=14))]
    if k == "beta":
        return [("用过去 120 天", dict(look=120)), ("对 BTC 算贝塔", dict(bench="btc")), ("多空各 2 个", dict(nside=2)), ("多空等额", dict(bab=False))]
    return [("用 MAX 代替偏度", dict(score="max")), ("用过去 60 天", dict(look=60)), ("多空各 2 个", dict(nside=2)), ("每两周调一次仓", dict(every=2))]


# ---------------- 统计 ----------------

def net_stats(tr, lo=G.START, hi=G.LAST_DAY):
    if len(tr) == 0:
        return dict(n=0, mean=float("nan"), t=float("nan"), per_year=0.0)
    x = G.daily(tr.R_net.values, tr.t_x.values, lo, hi)
    s = G.series_stats(x)
    r = tr.R_net
    s.update(n=int(len(tr)), n_per_year=float(len(tr) / ((hi - lo).days + 1) * 365), mean=float(r.mean()), mean_gross=float(tr.R_gross.mean()),
             win=float((r > 0).mean()), avg_win=float(r[r > 0].mean()) if (r > 0).any() else float("nan"),
             avg_loss=float(r[r <= 0].mean()) if (r <= 0).any() else float("nan"), cost=float((tr.R_gross - tr.R_net).mean()),
             fund=float((tr.d * tr.fund).mean()), early=int(tr.early.sum()))
    return s


def pair_stats(v, t_e, lo=G.START, hi=G.LAST_DAY):
    """每一笔一个数（超出随手进场的部分），按进场日加总。"""
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    x = G.daily(v[ok], np.asarray(t_e)[ok], lo, hi)
    return dict(n=int(ok.sum()), mean=float(v[ok].mean()) if ok.any() else float("nan"), t=G.nw_t(x.values), per_year=float(x.mean() * 365))


def day_stats(x, lo=G.START, hi=G.LAST_DAY):
    x = x[(x.index >= lo) & (x.index <= hi)]
    s = G.series_stats(x.values)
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


# ---------------- 评估 ----------------

def controls(spec, tr, debug=None):
    if spec["kind"] == "leadlag":
        return Z.controls_hour(hourly(), tr, SEED[spec["id"]], debug=debug)
    return Z.controls_daily(daily(), tr, spec["kind"], SEED[spec["id"]], debug=debug)


def evaluate_event(spec):
    k = spec["kind"]
    tr = run(spec)
    ctrl, cnt = controls(spec, tr)
    tr["ctrl"], tr["n_ctrl"] = ctrl, cnt
    m = np.asarray(pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT)
    hi_tr = G.SPLIT - pd.Timedelta(days=1) + pd.Timedelta(days=HOLD_DAYS[k])
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="event")
    res["all"] = net_stats(tr)
    res["train"] = net_stats(tr[m], G.START, hi_tr)
    res["test"] = net_stats(tr[~m], G.SPLIT, G.LAST_DAY)
    ed = tr.R_gross.values - ctrl
    res["edge"] = pair_stats(ed, tr.t_e.values)
    res["edge"].update(actual=float(tr.R_gross.mean()), ctrl=float(np.nanmean(ctrl)), n_ctrl_mean=float(cnt[cnt > 0].mean()) if (cnt > 0).any() else 0.0,
                       no_ctrl=int((cnt == 0).sum()))
    res["edge_train"] = pair_stats(ed[m], tr.t_e.values[m], G.START, G.SPLIT - pd.Timedelta(days=1))
    res["edge_test"] = pair_stats(ed[~m], tr.t_e.values[~m], G.SPLIT, G.LAST_DAY)
    stress = {"成本翻倍": net_stats(run(spec, cost_mult=2.0)), LATE[k]: net_stats(run(spec, late=1))}
    other = {"零成本": net_stats(run(spec, cost_mult=0.0))}
    var = {lab: net_stats(run(spec, **kw)) for lab, kw in variants(spec)}
    res.update(stress=stress, other=other, variants=var)
    res["long"] = net_stats(tr[tr.d > 0])
    res["short"] = net_stats(tr[tr.d < 0])
    res["edge_long"] = pair_stats(ed[tr.d.values > 0], tr.t_e.values[tr.d.values > 0])
    res["edge_short"] = pair_stats(ed[tr.d.values < 0], tr.t_e.values[tr.d.values < 0])
    ty = pd.to_datetime(tr.t_e, unit="ms").dt.year.values
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), gross=float(g.R_gross.mean()), edge=float(np.nanmean(g.R_gross - g.ctrl)))
                     for y, g in tr.groupby(ty)}
    res["by_symbol"] = {s: dict(n=int(len(g)), mean=float(g.R_net.mean())) for s, g in tr.groupby("sym")}
    res["checks"], res["verdict"] = verdict(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    return res, tr


def evaluate_port(spec):
    k = spec["kind"]
    net, gross, info = run(spec)
    rn, rg = [], []
    for j in range(Z.K_CTRL):
        a, b, _ = run(spec, rand=SEED[spec["id"]] * 100 + j)
        rn.append(a)
        rg.append(b)
    cn = pd.concat(rn, axis=1).mean(axis=1)
    cg = pd.concat(rg, axis=1).mean(axis=1)
    edge = net - cn
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="port")
    res["all"] = day_stats(net)
    res["train"] = day_stats(net, G.START, G.SPLIT - pd.Timedelta(days=1))
    res["test"] = day_stats(net, G.SPLIT, G.LAST_DAY)
    res["ctrl"] = day_stats(cn)
    res["edge"] = day_stats(edge)
    res["edge_train"] = day_stats(edge, G.START, G.SPLIT - pd.Timedelta(days=1))
    res["edge_test"] = day_stats(edge, G.SPLIT, G.LAST_DAY)
    res["gross"] = day_stats(gross)
    res["ctrl_gross"] = day_stats(cg)
    res["edge_gross"] = day_stats(gross - cg)
    res["info"] = info
    stress = {"成本翻倍": day_stats(run(spec, cost_mult=2.0)[0]), LATE[k]: day_stats(run(spec, late=1)[0])}
    other = {"零成本": day_stats(run(spec, cost_mult=0.0)[0])}
    var = {lab: day_stats(run(spec, **kw)[0]) for lab, kw in variants(spec)}
    res.update(stress=stress, other=other, variants=var)
    res["yearly"] = {int(y): dict(days=int(len(g)), annual=float(g.mean() * 365), edge=float(edge[g.index].mean() * 365))
                     for y, g in net.groupby(net.index.year)}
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
