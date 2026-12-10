# -*- coding: utf-8 -*-
"""
第十八轮的 6 个候选：怎么跑、对照、邻近变体、压力测试、判定。模拟在 sim.py。
规则和通过标准来自《事先登记_第十八轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import sim as Z

HURDLE = 3.5                                    # 累计 104 个主检验，Bonferroni 校正 3.491，取 3.5
SEED = {"B1": 181, "M4": 182, "OB1": 183, "OB2": 184, "FS1": 185, "CNY": 186}
SPECS = [
    dict(no=104, id="B1", name="广度推力后做多 BTC", kind="b1", group="event"),
    dict(no=105, id="M4", name="美国 M2 增长时持有 BTC（滞后 70 天）", kind="m4", group="timing"),
    dict(no=106, id="OB1", name="订单簿买盘比卖盘厚时持有 BTC", kind="ob1", group="timing"),
    dict(no=107, id="OB2", name="订单簿极端失衡的日子跟着做（BTC、ETH）", kind="ob2", group="event"),
    dict(no=108, id="FS1", name="资金费高时结算前做空", kind="fs1", group="event"),
    dict(no=109, id="CNY", name="春节前两周空仓", kind="cny", group="timing"),
]
BY_ID = {s["id"]: s for s in SPECS}
LATE = {"b1": "晚一天进场", "ob2": "晚一天进场", "fs1": "晚一根进场", "m4": "数据再晚一天", "ob1": "数据再晚一天", "cny": "区间晚一天"}
HOLD = {"b1": 30, "ob2": 3}
SEASONAL = ("cny",)
_C = {}


def daily():
    if "x" not in _C:
        _C["x"] = Z.load_daily()
    return _C["x"]


def hourly():
    if "h" not in _C:
        _C["h"] = Z.load_hourly()
    return _C["h"]


def series(spec):
    k = spec["kind"]
    key = "spot" if k == "ob1" else "cm"
    if key not in _C:
        _C[key] = Z.load_spot() if key == "spot" else Z.load_cm()
    return _C[key]


def period(spec):
    k = spec["kind"]
    if k in ("ob1", "ob2"):
        return Z.OB_START, Z.LAST_DAY, Z.SPLIT_OB
    if k in ("m4", "cny"):
        return Z.CM_START, Z.CM_LAST, Z.SPLIT_CM
    return Z.START, Z.LAST_DAY, Z.SPLIT


# ---------------- 跑一遍 ----------------

def run(spec, **kw):
    k = spec["kind"]
    if k == "b1":
        return Z.run_b1(daily(), **kw)
    if k == "ob2":
        return Z.run_ob2(daily(), **kw)
    if k == "fs1":
        return Z.run_fs1(hourly(), **kw)
    raise ValueError(k)


def positions(spec, extra_lag=0, **kw):
    k = spec["kind"]
    B = series(spec)
    if k == "m4":
        kw = dict(kw)
        lag = kw.pop("lag", 70)
        return Z.pos_m4(B, lag=lag + extra_lag, **kw)
    if k == "ob1":
        return Z.pos_ob1(B, lag=extra_lag, **kw)
    if k == "cny":
        return Z.pos_cny(B, late=extra_lag, **kw)
    raise ValueError(k)


def variants(spec):
    return {
        "b1": [("拿 10 天", dict(hold=10)), ("拿 60 天", dict(hold=60)), ("门槛 0.45 / 0.60", dict(lo=0.45, hi=0.60)), ("15 天之内", dict(win=15))],
        "m4": [("滞后 30 天", dict(lag=30)), ("滞后 100 天", dict(lag=100)), ("和 6 个月前比", dict(back=6)), ("和 1 个月前比", dict(back=1))],
        "ob1": [("用 2% 以内", dict(level=2)), ("用 5% 以内", dict(level=5)), ("高于前 30 天的中位数", dict(rel=True)), ("最近 3 天的平均", dict(avg=3))],
        "ob2": [("门槛 1.5 个标准差", dict(thr=1.5)), ("门槛 3 个标准差", dict(thr=3.0)), ("拿 1 天", dict(hold=1)), ("拿 7 天", dict(hold=7))],
        "fs1": [("门槛 0.03%", dict(thr=0.0003)), ("门槛 0.1%", dict(thr=0.001)), ("只拿 1 根（结算那一刻平仓）", dict(post=0)), ("提前 2 小时进场", dict(pre=2))],
        "cny": [("春节前 7 天", dict(before=7)), ("春节前 21 天", dict(before=21)), ("春节前 28 天", dict(before=28)), ("一直空仓到正月初七", dict(last=6))],
    }[spec["kind"]]


# ---------------- 统计 ----------------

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


def nz(x):
    return x if x == x else -math.inf


def verdict(c_all, c_edge, trn, te, etr, ete, var, st):
    vt = [nz(v["t"]) for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(v["mean"] > 0 for v in st.values())
    c = {"扣成本后为正，t ≥ %.1f" % HURDLE: bool(c_all["mean"] > 0 and nz(c_all["t"]) >= HURDLE),
         "超出随手进场的部分为正，t ≥ %.1f" % HURDLE: bool(c_edge["mean"] > 0 and nz(c_edge["t"]) >= HURDLE),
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


def verdict_timing(full, trn, te, p, var, st):
    vt = [nz(v["t"]) for v in var.values()]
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
    if k == "fs1":
        return Z.controls_fs1(hourly(), tr, SEED[spec["id"]], debug=debug)
    W, gap = (90, 7) if k == "b1" else (30, 3)
    return Z.controls_daily(daily(), tr, SEED[spec["id"]], W=W, gap=gap, debug=debug)


def evaluate_event(spec):
    k = spec["kind"]
    lo, hi, split = period(spec)
    tr = run(spec)
    ctrl, cnt = controls(spec, tr)
    tr["ctrl"], tr["n_ctrl"] = ctrl, cnt
    split_ms = int(split.value // 10 ** 6)
    m = np.asarray(tr.t_e.values < split_ms)
    hi_tr = split - pd.Timedelta(days=1) + pd.Timedelta(days=HOLD.get(k, 1))
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="event", lo=lo, hi=hi, split=split)
    res["all"] = net_stats(tr, lo, hi)
    res["train"] = net_stats(tr[m], lo, hi_tr)
    res["test"] = net_stats(tr[~m], split, hi)
    base = tr.R_px.values if k == "fs1" else tr.R_gross.values
    ed = base - ctrl
    res["edge"] = pair_stats(ed, tr.t_e.values, lo, hi)
    res["edge"].update(actual=float(np.mean(base)), ctrl=float(np.nanmean(ctrl)), n_ctrl_mean=float(cnt[cnt > 0].mean()) if (cnt > 0).any() else 0.0,
                       no_ctrl=int((cnt == 0).sum()))
    res["edge_train"] = pair_stats(ed[m], tr.t_e.values[m], lo, split - pd.Timedelta(days=1))
    res["edge_test"] = pair_stats(ed[~m], tr.t_e.values[~m], split, hi)
    stress = {"成本翻倍": net_stats(run(spec, cost_mult=2.0), lo, hi), LATE[k]: net_stats(run(spec, late=1), lo, hi)}
    other = {"零成本": net_stats(run(spec, cost_mult=0.0), lo, hi)}
    var = {}
    for lab, kw in variants(spec):
        var[lab] = net_stats(run(spec, **kw), lo, hi)
    res.update(stress=stress, other=other, variants=var)
    if (tr.d < 0).any() and (tr.d > 0).any():
        res["long"] = net_stats(tr[tr.d > 0], lo, hi)
        res["short"] = net_stats(tr[tr.d < 0], lo, hi)
        res["edge_long"] = pair_stats(ed[tr.d.values > 0], tr.t_e.values[tr.d.values > 0], lo, hi)
        res["edge_short"] = pair_stats(ed[tr.d.values < 0], tr.t_e.values[tr.d.values < 0], lo, hi)
    ty = pd.to_datetime(tr.t_e, unit="ms").dt.year.values
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), gross=float(g.R_gross.mean()),
                                  edge=float(np.nanmean((g.R_px if k == "fs1" else g.R_gross) - g.ctrl)))
                     for y, g in tr.groupby(ty)}
    if k in ("ob2", "fs1"):
        res["by_symbol"] = {s: dict(n=int(len(g)), mean=float(g.R_net.mean())) for s, g in tr.groupby("sym")}
    if k == "fs1":
        res["fund_mean"] = float(tr.fund.mean())
        res["px_mean"] = float(tr.R_px.mean())
    res["checks"], res["verdict"] = verdict(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    return res, tr


# ---------------- 评估：择时规则（和第十六轮相同） ----------------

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
    B = series(spec)
    days = B.days
    ret = B.ret
    pos = positions(spec)
    net = Z.net_returns(pos, ret)
    m = np.asarray(days < split)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="timing", lo=days[0], hi=days[-1], split=split)
    res["all"] = tstats(net, ret)
    res["train"] = tstats(net[m], ret[m])
    res["test"] = tstats(net[~m], ret[~m])
    if shifts:
        p, ns = Z.shift_test(pos, ret, seasonal=k in SEASONAL)
        res["shift"] = dict(p=p, n=ns)
    stress = {"成本翻倍": tstats(Z.net_returns(pos, ret, 2 * Z.FEE), ret), LATE[k]: tstats(Z.net_returns(positions(spec, extra_lag=1), ret), ret)}
    other = {"零成本": tstats(Z.net_returns(pos, ret, 0.0), ret)}
    var = {}
    for lab, kw in variants(spec):
        q = positions(spec, **kw)
        var[lab] = tstats(Z.net_returns(q, ret), ret)
        var[lab]["in_market"] = float(q.mean())
    res.update(stress=stress, other=other, variants=var)
    held = np.concatenate([[0.0], pos[:-1]])
    res["rule"] = perf(net)
    res["hold"] = perf(ret)
    res["in_market"] = float(pos.mean())
    sw = np.flatnonzero(np.diff(np.concatenate([[0.0], pos])) != 0)
    res["switches"] = int(len(sw))
    res["trades"] = [dict(day=str(days[i].date()), to=int(pos[i]), price=float(B.P[i])) for i in sw] if k == "m4" else []
    res["ret_in"] = float(ret[held == 1].mean() * 365) if (held == 1).any() else float("nan")
    res["ret_out"] = float(ret[held == 0].mean() * 365) if (held == 0).any() else float("nan")
    res["vol_in"] = float(ret[held == 1].std() * math.sqrt(365)) if (held == 1).sum() > 2 else float("nan")
    res["vol_out"] = float(ret[held == 0].std() * math.sqrt(365)) if (held == 0).sum() > 2 else float("nan")
    yr = pd.Series(net, index=days)
    rr = pd.Series(ret, index=days)
    hd = pd.Series(held, index=days)
    res["yearly"] = {int(y): dict(rule=float((1 + g).prod() - 1), hold=float((1 + rr[g.index]).prod() - 1), in_market=float(hd[g.index].mean()))
                     for y, g in yr.groupby(yr.index.year)}
    res["checks"], res["verdict"] = verdict_timing(res["all"], res["train"], res["test"], res["shift"]["p"] if shifts else 1.0, var, stress)
    det = pd.DataFrame(dict(day=days, pos=pos, ret=ret, net=net))
    return res, det


def evaluate(spec):
    return evaluate_event(spec) if spec["group"] == "event" else evaluate_timing(spec)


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
