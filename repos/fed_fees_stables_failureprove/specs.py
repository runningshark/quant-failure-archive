# -*- coding: utf-8 -*-
"""
第十九轮的 4 个候选：怎么跑、对照、邻近变体、压力测试、判定。模拟在 sim.py。
规则和通过标准来自《事先登记_第十九轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import sim as Z

HURDLE = 3.6                                    # 累计 108 个主检验，Bonferroni 校正 3.501，往上取一位小数 3.6
SEED = {"NL1": 191, "FE": 192, "UD1": 193, "SSR1": 194}
SPECS = [
    dict(no=110, id="NL1", name="美联储净流动性增加时持有 BTC", kind="nl1", group="timing"),
    dict(no=111, id="FE", name="链上手续费创一年新高就做空（BTC、ETH）", kind="fe", group="event"),
    dict(no=112, id="UD1", name="USDT 市占率低于 50 天平均时持有 BTC", kind="ud1", group="timing"),
    dict(no=113, id="SSR1", name="稳定币供给比率低于 200 天平均时持有 BTC", kind="ssr1", group="timing"),
]
BY_ID = {s["id"]: s for s in SPECS}
LATE = {"fe": "晚一天进场", "nl1": "数据再晚一天", "ud1": "数据再晚一天", "ssr1": "数据再晚一天"}
HOLD = {"fe": 30}
SEASONAL = ()
_C = {}


def daily():
    if "x" not in _C:
        _C["x"] = Z.load_daily()
    return _C["x"]


def series(spec):
    k = spec["kind"]
    lo = {"nl1": Z.CM_START, "ud1": Z.UD_START, "ssr1": Z.SSR_START}[k]
    key = ("cm", k)
    if key not in _C:
        _C[key] = Z.load_cm(lo)
    return _C[key]


def period(spec):
    """(序列的第一天, 最后一天, 训练段和验证段的分界)。"""
    k = spec["kind"]
    if k == "nl1":
        return Z.CM_START, Z.CM_LAST, Z.SPLIT_CM
    if k == "ud1":
        return Z.UD_START, Z.CM_LAST, Z.SPLIT_19
    if k == "ssr1":
        return Z.SSR_START, Z.CM_LAST, Z.SPLIT_19
    return Z.START, Z.LAST_DAY, Z.SPLIT


def ev_hi(spec, hold=None):
    """FE 的信号只到 2026-05-24（用到 05-23 的手续费），日序列到最后一笔能平仓的那天。"""
    h = HOLD["fe"] if hold is None else hold
    return min(Z.LAST_DAY, Z.CM_LAST + pd.Timedelta(days=1 + h))


# ---------------- 跑一遍 ----------------

def run(spec, **kw):
    if spec["kind"] == "fe":
        return Z.run_fe(daily(), **kw)
    raise ValueError(spec["kind"])


def positions(spec, extra_lag=0, **kw):
    k = spec["kind"]
    B = series(spec)
    if k == "nl1":
        return Z.pos_nl1(B, lag=2 + extra_lag, **kw)
    kw = dict(kw)
    kind = kw.pop("kind", "ud" if k == "ud1" else "ssr")
    kk = kw.pop("k", 50 if k == "ud1" else 200)
    return Z.pos_below_ma(B, kind, kk, lag=1 + extra_lag)


def variants(spec):
    return {
        "nl1": [("和 1 周前比", dict(back=1)), ("和 13 周前比", dict(back=13)), ("高于最近 13 周的平均", dict(ma=13)), ("只看总资产", dict(assets_only=True))],
        "fe": [("拿 10 天", dict(hold=10)), ("拿 60 天", dict(hold=60)), ("30 天的平均手续费", dict(avg=30)), ("创 90 天新高", dict(look=90))],
        "ud1": [("20 天平均", dict(k=20)), ("100 天平均", dict(k=100)), ("200 天平均", dict(k=200)), ("USDT 加 USDC", dict(kind="ud2"))],
        "ssr1": [("50 天平均", dict(k=50)), ("100 天平均", dict(k=100)), ("365 天平均", dict(k=365)), ("只用 USDT", dict(kind="ssr1"))],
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
    res["trades"] = []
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
