# -*- coding: utf-8 -*-
"""
第十三轮的 6 个候选（仓位和执行）：怎么跑、打乱 K 线顺序的对照、邻近变体、压力测试、判定。模拟在 sim.py。
规则和通过标准来自《事先登记_第十三轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
import sim as Z

HURDLE = 3.4                                    # 累计 69 个主检验，Bonferroni 校正 3.38，取 3.4
K_SHUF = 10                                     # A 组打乱几次
SERIES = G.load()
SEED = {"E1": 131, "E2": 132, "E3": 133, "E4": 134, "E5": 135, "E6": 136}

SPECS = [
    dict(no=72, id="E1", name="网格（合约中性网格）", group="A", kind="grid"),
    dict(no=73, id="E2", name="马丁格尔（摊平加仓）", group="A", kind="dca"),
    dict(no=74, id="E3", name="随机进场加移动止损（Van Tharp）", group="A", kind="trail"),
    dict(no=75, id="E4", name="保本止损", group="B", kind="be"),
    dict(no=76, id="E5", name="分批止盈", group="B", kind="partial"),
    dict(no=77, id="E6", name="浮盈加仓", group="B", kind="pyr"),
]
BY_ID = {s["id"]: s for s in SPECS}
_SHUF = {}


def shuf_series(k):
    if k not in _SHUF:
        _SHUF[k] = [Z.shuffled(S, k) for S in SERIES]
    return _SHUF[k]


# ---------------- 机器人（E1、E2） ----------------

def run_bot(kind, series=None, stats=None, **kw):
    fn = Z.grid_block if kind == "grid" else Z.dca_block
    return Z.run_bots(series if series is not None else SERIES, fn, stats=stats, **kw)


def day_stats(x, lo=G.START, hi=G.LAST_DAY):
    x = x[(x.index >= lo) & (x.index <= hi)]
    s = G.series_stats(x)
    s.update(mean=float(x.mean()), n=int(len(x)), annual=float(x.mean() * 365))
    return s


# ---------------- 每一笔单独算的（E3–E6） ----------------

def _exit(kind, S, e, d, A, **o):
    if kind == "trail":
        m = o.get("m", 3.0)
        parts = Z.ex_trail(S, e, d, A, m=m, hold=o.get("hold", 480), chand=o.get("chand", False), lag=o.get("lag", False))
        return parts, m * A
    if kind == "be":
        return Z.ex_be(S, e, d, A, trig=o.get("trig", 1.0), Rm=o.get("Rm", 2.0), hold=48, off=o.get("off", 0.0), lag=o.get("lag", False)), A
    if kind == "partial":
        return Z.ex_partial(S, e, d, A, f1=o.get("f1", 0.5), r1=o.get("r1", 1.0), r2=o.get("r2", 2.0), hold=48, be=o.get("be", True), late=o.get("late", False)), A
    raise ValueError(kind)


def run_entries(spec, series=None, cost_mult=1.0, base=False, **o):
    """每一笔随机进场的结果。base=True 时是“不加这个做法”的版本。"""
    kind = spec["kind"]
    rows = []
    for S0, S in zip(SERIES, series if series is not None else SERIES):
        es, ds = Z.entries(S0, SEED[spec["id"]])
        for e, d in zip(es.tolist(), ds.tolist()):
            A = S.atr[e - 1]
            if not A > 0:
                continue
            if kind == "pyr":
                sm = o.get("sm", 2.0)
                if base:
                    units, x, X, typ = Z.ex_pyr(S, e, d, A, nmax=1, sm=sm, hold=96)
                else:
                    units, x, X, typ = Z.ex_pyr(S, e, d, A, step=o.get("step", 1.0), nmax=o.get("nmax", 4), sm=sm, hold=96,
                                                move=o.get("move", True), late=o.get("late", False))
                D = sm * A
                g, nt = Z.book_pyr(S, e, d, D, units, x, X, cost_mult)
                rows.append((S.sym, S.id, e, x, d, g, nt, int(S.t[e]), int(S.t[x]), typ, len(units)))
                continue
            oo = dict(o)
            if base:
                if kind == "be":
                    oo.update(trig=float("inf"), lag=False, off=0.0)
                elif kind == "partial":
                    oo.update(f1=0.0, late=False)
            parts, D = _exit(kind, S, e, d, A, **oo)
            g, nt, x = Z.book_parts(S, e, d, D, parts, cost_mult)
            rows.append((S.sym, S.id, e, x, d, g, nt, int(S.t[e]), int(S.t[x]), parts[-1][3], len(parts)))
    return pd.DataFrame(rows, columns=["sym", "sid", "e", "x", "d", "R_gross", "R_net", "t_e", "t_x", "exit", "parts"])


def net_stats(tr, lo=G.START, hi=G.LAST_DAY):
    if len(tr) == 0:
        return dict(n=0, mean=float("nan"), t=float("nan"), per_year=0.0)
    x = G.daily(tr.R_net.values, tr.t_x.values, lo, hi)
    s = G.series_stats(x)
    r = tr.R_net
    s.update(n=int(len(tr)), n_per_year=float(len(tr) / ((hi - lo).days + 1) * 365), mean=float(r.mean()), mean_gross=float(tr.R_gross.mean()),
             win=float((r > 0).mean()), avg_win=float(r[r > 0].mean()) if (r > 0).any() else float("nan"),
             avg_loss=float(r[r <= 0].mean()) if (r <= 0).any() else float("nan"), cost=float((tr.R_gross - tr.R_net).mean()),
             exits={k: float(v) for k, v in tr.exit.value_counts(normalize=True).items()})
    return s


def pair_stats(v, t_e, lo=G.START, hi=G.LAST_DAY):
    """每一笔一个数（改进，或超出打乱的部分），按进场日加总。"""
    v = np.asarray(v, float)
    ok = np.isfinite(v)
    x = G.daily(v[ok], np.asarray(t_e)[ok], lo, hi)
    return dict(n=int(ok.sum()), mean=float(v[ok].mean()) if ok.any() else float("nan"), t=G.nw_t(x.values), per_year=float(x.mean() * 365))


def split_mask(t_ms):
    return np.asarray(pd.to_datetime(t_ms, unit="ms") < G.SPLIT)


# ---------------- 变体和压力测试 ----------------

def variants(spec):
    k = spec["kind"]
    if k == "grid":
        return [("每格 0.5%", dict(step=0.005, N=20)), ("每格 2%", dict(step=0.02, N=5)), ("区间 ±20%", dict(step=0.01, N=20)), ("出了区间就平仓重开", dict(reset=True))]
    if k == "dca":
        return [("每跌 3% 补一次", dict(drop=0.03)), ("补仓金额每次 1.5 倍", dict(mult=1.5)), ("止盈 1%", dict(tp=0.01)), ("加满后再跌 5% 止损", dict(stop=0.05))]
    if k == "trail":
        return [("2 个 ATR", dict(m=2.0)), ("4 个 ATR", dict(m=4.0)), ("从最高价（最低价）算", dict(chand=True)), ("最长持有 120 根", dict(hold=120))]
    if k == "be":
        return [("到 0.5R 就移", dict(trig=0.5)), ("到 1.5R 才移", dict(trig=1.5)), ("移到进场价外面 0.2%", dict(off=0.002)), ("止盈改成 3R", dict(Rm=3.0))]
    if k == "partial":
        return [("第一半成交后止损不移", dict(be=False)), ("第一半在 1.5R", dict(r1=1.5)), ("第二部分在 3R", dict(r2=3.0)), ("先平三分之一", dict(f1=1.0 / 3.0))]
    return [("每 0.5A 加一次", dict(step=0.5)), ("最多 2 份", dict(nmax=2)), ("止损 1A", dict(sm=1.0)), ("加仓后止损不移", dict(move=False))]


STRESS_LATE = {"grid": ("价格越过格子 0.05% 才成交", dict(through=0.0005)), "dca": ("补仓改成下一根开盘市价", dict(late=True)),
               "trail": ("移动止损晚一根更新", dict(lag=True)), "be": ("止损晚一根移到进场价", dict(lag=True)),
               "partial": ("第一半改成下一根开盘市价平", dict(late=True)), "pyr": ("加仓改成下一根开盘市价", dict(late=True))}


# ---------------- 判定 ----------------

def verdict_A(c_all, c_edge, trn, te, etr, ete, var, st):
    vt = [v["t"] for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(v["mean"] > 0 for v in st.values())
    c = {"扣成本后为正，t ≥ %.1f" % HURDLE: c_all["mean"] > 0 and c_all["t"] >= HURDLE,
         "超出打乱的部分为正，t ≥ %.1f" % HURDLE: c_edge["mean"] > 0 and c_edge["t"] >= HURDLE,
         "训练段、验证段扣成本后都为正且 t ≥ 2，超出打乱的部分两段都为正": bool(trn["mean"] > 0 and te["mean"] > 0 and trn["t"] >= 2.0 and te["t"] >= 2.0 and etr["mean"] > 0 and ete["mean"] > 0),
         "邻近变体扣成本后全部为正，三分之二 t ≥ 1.5": all_pos and two_thirds,
         "两项压力测试后扣成本仍为正": st_ok}
    if all(c.values()):
        v = "通过"
    elif c_all["mean"] > 0 and c_all["t"] >= 2.0 and c_edge["mean"] > 0 and c_edge["t"] >= 2.0 and trn["mean"] > 0 and te["mean"] > 0 and all_pos and st_ok:
        v = "待观察"
    else:
        v = "失败"
    return c, v


def verdict_B(imp, trn, te, var, st):
    vt = [v["t"] for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(v["mean"] > 0 for v in st.values())
    c = {"改进为正，t ≥ %.1f" % HURDLE: imp["mean"] > 0 and imp["t"] >= HURDLE,
         "训练段、验证段的改进都为正且 t ≥ 2": bool(trn["mean"] > 0 and te["mean"] > 0 and trn["t"] >= 2.0 and te["t"] >= 2.0),
         "邻近变体的改进全部为正，三分之二 t ≥ 1.5": all_pos and two_thirds,
         "两项压力测试后改进仍为正": st_ok}
    if all(c.values()):
        v = "通过"
    elif imp["mean"] > 0 and imp["t"] >= 2.0 and trn["mean"] > 0 and te["mean"] > 0 and all_pos and st_ok:
        v = "待观察"
    else:
        v = "失败"
    return c, v


def _yearly_days(x):
    return {int(y): dict(days=int(len(g)), annual=float(g.mean() * 365)) for y, g in x.groupby(x.index.year)}


def evaluate_bot(spec):
    kind = spec["kind"]
    st_list = []
    real = run_bot(kind, stats=st_list)
    sh = [run_bot(kind, series=shuf_series(k)) for k in range(K_SHUF)]
    ctrl = pd.concat(sh, axis=1).mean(axis=1)
    edge = real - ctrl
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], group="A", kind=kind)
    res["all"] = day_stats(real)
    res["ctrl"] = day_stats(ctrl)
    res["edge"] = day_stats(edge)
    res["train"] = day_stats(real, G.START, G.SPLIT - pd.Timedelta(days=1))
    res["test"] = day_stats(real, G.SPLIT, G.LAST_DAY)
    res["edge_train"] = day_stats(edge, G.START, G.SPLIT - pd.Timedelta(days=1))
    res["edge_test"] = day_stats(edge, G.SPLIT, G.LAST_DAY)
    res["shuffles"] = [float(s.mean() * 365) for s in sh]
    stress = {"成本翻倍": day_stats(run_bot(kind, cost_mult=2.0))}
    lab, kw = STRESS_LATE[kind]
    stress[lab] = day_stats(run_bot(kind, **kw))
    other = {"零成本": day_stats(run_bot(kind, cost_mult=0.0)), "不算资金费": day_stats(run_bot(kind, fund=False))}
    var = {lab: day_stats(run_bot(kind, **kw)) for lab, kw in variants(spec)}
    res.update(stress=stress, other=other, variants=var, yearly=_yearly_days(real), yearly_edge=_yearly_days(edge))
    q = pd.DataFrame(st_list)
    ph = dict(quarters=int(len(q)), q_pos=float((q.pnl > 0).mean()), q_worst=float(q.pnl.min()), q_best=float(q.pnl.max()), q_median=float(q.pnl.median()))
    if kind == "grid":
        ph.update(fills_per_q=float(q.fills.mean()), outside=float(q.outside.sum() / q.bars.sum()))
    else:
        cy = [x for cs in q.cycles for x in cs]
        tps = [x for x in cy if x[2] == "tp"]
        ph.update(cycles=int(len(cy)), cycles_tp=float(len(tps) / max(len(cy), 1)), cycles_per_q=float(len(cy) / len(q)),
                  ended_open=float(np.mean([1.0 if (cs and cs[-1][2] == "end") else 0.0 for cs in q.cycles])),
                  ended_open_loss=float(np.mean([1.0 if (cs and cs[-1][2] == "end" and cs[-1][1] < 0) else 0.0 for cs in q.cycles])),
                  max_so=float(np.mean([max(x[0] for x in cs) == 5 if cs else 0 for cs in q.cycles])),
                  so_dist={str(k): float(np.mean([x[0] == k for x in cy])) for k in range(6)})
    res["posthoc"] = ph
    res["checks"], res["verdict"] = verdict_A(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    return res, q


def evaluate_trail(spec):
    tr = run_entries(spec)
    sh = [run_entries(spec, series=shuf_series(k)) for k in range(K_SHUF)]
    for s in sh:
        assert (s.e.values == tr.e.values).all() and (s.sid.values == tr.sid.values).all()
    ctrl = np.mean([s.R_gross.values for s in sh], axis=0)
    tr["ctrl"] = ctrl
    m = split_mask(tr.t_e.values)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], group="A", kind=spec["kind"])
    res["all"] = net_stats(tr)
    res["train"] = net_stats(tr[m], G.START, G.SPLIT + pd.Timedelta(days=2))
    res["test"] = net_stats(tr[~m], G.SPLIT, G.LAST_DAY)
    ed = tr.R_gross.values - ctrl
    res["edge"] = pair_stats(ed, tr.t_e.values)
    res["edge"].update(actual=float(tr.R_gross.mean()), ctrl=float(ctrl.mean()))
    res["edge_train"] = pair_stats(ed[m], tr.t_e.values[m], G.START, G.SPLIT - pd.Timedelta(days=1))
    res["edge_test"] = pair_stats(ed[~m], tr.t_e.values[~m], G.SPLIT, G.LAST_DAY)
    res["shuffles"] = [float(s.R_gross.mean()) for s in sh]
    stress = {"成本翻倍": net_stats(run_entries(spec, cost_mult=2.0))}
    lab, kw = STRESS_LATE[spec["kind"]]
    stress[lab] = net_stats(run_entries(spec, **kw))
    other = {"零成本": net_stats(run_entries(spec, cost_mult=0.0))}
    var = {lab: net_stats(run_entries(spec, **kw)) for lab, kw in variants(spec)}
    res.update(stress=stress, other=other, variants=var)
    res["long"] = net_stats(tr[tr.d > 0])
    res["short"] = net_stats(tr[tr.d < 0])
    ty = pd.to_datetime(tr.t_e, unit="ms").dt.year.values
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), gross=float(g.R_gross.mean()), edge=float((g.R_gross - g.ctrl).mean()))
                     for y, g in tr.groupby(ty)}
    res["hold"] = dict(median=float((tr.x - tr.e + 1).median()), mean=float((tr.x - tr.e + 1).mean()))
    res["checks"], res["verdict"] = verdict_A(res["all"], res["edge"], res["train"], res["test"], res["edge_train"], res["edge_test"], var, stress)
    return res, tr


def _pair(spec, cost_mult=1.0, **kw):
    r = run_entries(spec, cost_mult=cost_mult, **kw)
    b = run_entries(spec, cost_mult=cost_mult, base=True, **{k: v for k, v in kw.items() if k not in ("lag", "late")})
    assert (r.e.values == b.e.values).all() and (r.sid.values == b.sid.values).all()
    return r, b


def evaluate_pair(spec):
    r, b = _pair(spec)
    imp = r.R_net.values - b.R_net.values
    m = split_mask(r.t_e.values)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], group="B", kind=spec["kind"])
    res["all"] = pair_stats(imp, r.t_e.values)
    res["train"] = pair_stats(imp[m], r.t_e.values[m], G.START, G.SPLIT - pd.Timedelta(days=1))
    res["test"] = pair_stats(imp[~m], r.t_e.values[~m], G.SPLIT, G.LAST_DAY)
    res["gross_improve"] = pair_stats(r.R_gross.values - b.R_gross.values, r.t_e.values)
    res["rule"] = net_stats(r)
    res["base"] = net_stats(b)
    stress = {}
    rr, bb = _pair(spec, cost_mult=2.0)
    stress["成本翻倍"] = pair_stats(rr.R_net.values - bb.R_net.values, rr.t_e.values)
    lab, kw = STRESS_LATE[spec["kind"]]
    rr, bb = _pair(spec, **kw)
    stress[lab] = pair_stats(rr.R_net.values - bb.R_net.values, rr.t_e.values)
    rr, bb = _pair(spec, cost_mult=0.0)
    other = {"零成本": pair_stats(rr.R_net.values - bb.R_net.values, rr.t_e.values)}
    var = {}
    for lab, kw in variants(spec):
        rr, bb = _pair(spec, **kw)
        var[lab] = pair_stats(rr.R_net.values - bb.R_net.values, rr.t_e.values)
        var[lab].update(rule=float(rr.R_net.mean()), base=float(bb.R_net.mean()))
    res.update(stress=stress, other=other, variants=var)
    res["long"] = pair_stats(imp[r.d.values > 0], r.t_e.values[r.d.values > 0])
    res["short"] = pair_stats(imp[r.d.values < 0], r.t_e.values[r.d.values < 0])
    ty = pd.to_datetime(r.t_e, unit="ms").dt.year.values
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(imp[g.index].mean())) for y, g in r.groupby(ty)}
    if spec["kind"] == "pyr":
        res["posthoc"] = dict(units={str(k): float((r.parts == k).mean()) for k in range(1, 5)})
    else:
        res["posthoc"] = dict(rule_exits={k: float(v) for k, v in r.exit.value_counts(normalize=True).items()})
    r = r.assign(base_R_net=b.R_net.values, base_R_gross=b.R_gross.values, base_exit=b.exit.values, improve=imp)
    res["checks"], res["verdict"] = verdict_B(res["all"], res["train"], res["test"], var, stress)
    return res, r


def evaluate(spec):
    if spec["kind"] in ("grid", "dca"):
        return evaluate_bot(spec)
    if spec["kind"] == "trail":
        return evaluate_trail(spec)
    return evaluate_pair(spec)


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
    return o
