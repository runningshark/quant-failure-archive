# -*- coding: utf-8 -*-
"""
第二十轮的 4 个候选：怎么跑、对照、邻近变体、压力测试、判定。模拟在 sim.py。
规则和通过标准来自《事先登记_第二十轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import datetime

import sim as Z

HURDLE = 3.6                                    # 累计 112 个主检验，Bonferroni 校正 3.511，往上取一位小数 3.6
SEED = {"OI1": 201, "MOON1": 202, "DOW1": 203, "TOM1": 204}
SPECS = [
    dict(no=114, id="OI1", name="持仓量一天跌 8% 以上、价格也跌，做多 7 天（BTC、ETH）", kind="oi1", group="event"),
    dict(no=115, id="MOON1", name="新月前后 15 天持有 BTC", kind="moon", group="timing"),
    dict(no=116, id="DOW1", name="只在周一持有 BTC", kind="dow", group="timing"),
    dict(no=117, id="TOM1", name="月末最后一天到月初第 3 天持有 BTC", kind="tom", group="timing"),
]
BY_ID = {s["id"]: s for s in SPECS}
PERP_LABEL = "换成币安 BTCUSDT 永续合约的价格"
LATE = {"oi1": "晚一天进场", "moon": PERP_LABEL, "dow": PERP_LABEL, "tom": PERP_LABEL}
HOLD = {"oi1": 7}
OI_START = pd.Timestamp("2020-09-01")
WEEKDAY = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
_C = {}


def daily():
    if "x" not in _C:
        _C["x"] = Z.load_daily()
    return _C["x"]


def series(spec=None, coin="btc"):
    key = ("cm", coin)
    if key not in _C:
        _C[key] = Z.load_cm(coin)
    return _C[key]


def perp_series():
    if "perp" not in _C:
        _C["perp"] = Z.load_perp("BTCUSDT")
    return _C["perp"]


def period(spec):
    """(序列的第一天, 最后一天, 训练段和验证段的分界)。"""
    if spec["group"] == "timing":
        return Z.CM_START, Z.CM_LAST, Z.SPLIT_CM
    return OI_START, Z.LAST_DAY, Z.SPLIT


def ev_hi(spec, hold=None):
    return Z.LAST_DAY


# ---------------- 跑一遍 ----------------

def run(spec, **kw):
    if spec["kind"] == "oi1":
        return Z.run_oi1(daily(), **kw)
    raise ValueError(spec["kind"])


def held(spec, B, **kw):
    kw = {k: v for k, v in kw.items() if k != "coin"}
    lo = B.days[0].date()
    hi = B.days[-1].date() + datetime.timedelta(days=1)
    return Z.held_set(spec["kind"], lo, hi, **kw)


def positions(spec, B=None, **kw):
    B = series(spec) if B is None else B
    return Z.pos_calendar(B, held(spec, B, **kw))


def variants(spec):
    return {
        "oi1": [("门槛 5%", dict(th=0.05)), ("门槛 12%", dict(th=0.12)), ("拿 3 天", dict(hold=3)), ("拿 14 天", dict(hold=14))],
        "moon": [("新月前后 3 天", dict(center="new", a=-3, b=3)), ("只在满月前后 3 天空仓", dict(center="full", a=-3, b=3, invert=True)),
                 ("新月到之后 14 天", dict(center="new", a=0, b=14)), ("ETH", dict(coin="eth"))],
        "dow": [("周日和周一", dict(wd=(6, 0))), ("周一和周二", dict(wd=(0, 1))), ("周一到周五", dict(wd=(0, 1, 2, 3, 4))), ("ETH 的周一", dict(coin="eth"))],
        "tom": [("月末最后一天到月初第 2 天", dict(a=-1, b=2)), ("月末最后两天到月初第 3 天", dict(a=-2, b=3)), ("月初第 1 到第 5 天", dict(a=1, b=5)),
                ("ETH", dict(coin="eth"))],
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
         "随机相位检验 p ≤ 0.001": bool(p <= 0.001),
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
    return Z.controls_daily(daily(), tr, SEED[spec["id"]], W=90, gap=7, debug=debug)


def evaluate_event(spec):
    k = spec["kind"]
    lo, hi, split = period(spec)
    hi = ev_hi(spec)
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
    base = tr.R_gross.values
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
        var[lab] = net_stats(run(spec, **kw), lo, ev_hi(spec, kw.get("hold")))
    res.update(stress=stress, other=other, variants=var)
    if (tr.d < 0).any() and (tr.d > 0).any():
        res["long"] = net_stats(tr[tr.d > 0], lo, hi)
        res["short"] = net_stats(tr[tr.d < 0], lo, hi)
        res["edge_long"] = pair_stats(ed[tr.d.values > 0], tr.t_e.values[tr.d.values > 0], lo, hi)
        res["edge_short"] = pair_stats(ed[tr.d.values < 0], tr.t_e.values[tr.d.values < 0], lo, hi)
    ty = pd.to_datetime(tr.t_e, unit="ms").dt.year.values
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), gross=float(g.R_gross.mean()), edge=float(np.nanmean(g.R_gross - g.ctrl)))
                     for y, g in tr.groupby(ty)}
    res["by_symbol"] = {s: dict(n=int(len(g)), mean=float(g.R_net.mean()), edge=float(np.nanmean(g.R_gross - g.ctrl))) for s, g in tr.groupby("sym")}
    res["checks"], res["verdict"] = verdict(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    return res, tr


# ---------------- 评估：择时规则（和第十六、十九轮相同，平移检验换成随机相位检验） ----------------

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
    H = held(spec, B)
    pos = Z.pos_calendar(B, H)
    net = Z.net_returns(pos, ret)
    m = np.asarray(days < split)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=k, group="timing", lo=days[0], hi=days[-1], split=split)
    res["all"] = tstats(net, ret)
    res["train"] = tstats(net[m], ret[m])
    res["test"] = tstats(net[~m], ret[~m])
    if shifts:
        p, ns = Z.phase_test(B, k, H, SEED[spec["id"]])
        res["shift"] = dict(p=p, n=ns)
    Bp = perp_series()
    qp = positions(spec, Bp)
    stress = {"成本翻倍": tstats(Z.net_returns(pos, ret, 2 * Z.FEE), ret), LATE[k]: tstats(Z.net_returns(qp, Bp.ret), Bp.ret)}
    other = {"零成本": tstats(Z.net_returns(pos, ret, 0.0), ret)}
    var = {}
    for lab, kw in variants(spec):
        Bv = series(coin=kw.get("coin", "btc"))
        q = positions(spec, Bv, **kw)
        var[lab] = tstats(Z.net_returns(q, Bv.ret), Bv.ret)
        var[lab]["in_market"] = float(q.mean())
    res.update(stress=stress, other=other, variants=var)
    if k == "dow":
        res["by_weekday"] = {}
        for w in range(7):
            q = positions(spec, B, wd=(w,))
            res["by_weekday"][WEEKDAY[w]] = tstats(Z.net_returns(q, ret), ret)
            res["by_weekday"][WEEKDAY[w]]["gross"] = tstats(Z.net_returns(q, ret, 0.0), ret)["alpha"]
    held_ = np.concatenate([[0.0], pos[:-1]])
    res["rule"] = perf(net)
    res["hold"] = perf(ret)
    res["in_market"] = float(pos.mean())
    sw = np.flatnonzero(np.diff(np.concatenate([[0.0], pos])) != 0)
    res["switches"] = int(len(sw))
    res["trades"] = []
    res["ret_in"] = float(ret[held_ == 1].mean() * 365) if (held_ == 1).any() else float("nan")
    res["ret_out"] = float(ret[held_ == 0].mean() * 365) if (held_ == 0).any() else float("nan")
    res["vol_in"] = float(ret[held_ == 1].std() * math.sqrt(365)) if (held_ == 1).sum() > 2 else float("nan")
    res["vol_out"] = float(ret[held_ == 0].std() * math.sqrt(365)) if (held_ == 0).sum() > 2 else float("nan")
    yr = pd.Series(net, index=days)
    rr = pd.Series(ret, index=days)
    hd = pd.Series(held_, index=days)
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
