# -*- coding: utf-8 -*-
"""
第四十九轮的 14 个候选（1 小时图）：进场、邻近变体、压力测试、判定。信号在 signals.py。
规则和通过标准来自《事先登记_第四十七到四十九轮.md》，这里只是照着实现，不做任何调参。统计和判定的写法和第十到十二轮、第四十三到四十六轮相同。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
from signals import SIG

HURDLE = 3.7                                    # 累计 178 个主检验，Bonferroni 校正 3.63，取 3.7
SERIES = G.load()

SPECS = [
    dict(rd=49, no=165, id="X1", name="摆动点锚定 VWAP 收复 / 跌破", kind="avwap"),
    dict(rd=49, no=166, id="X2", name="CVD 背离（摆动点）", kind="cvd"),
    dict(rd=49, no=167, id="X3", name="高成交量节点回踩", kind="hvn"),
    dict(rd=49, no=168, id="X4", name="旗形突破", kind="flag"),
    dict(rd=49, no=169, id="X5", name="楔形突破", kind="wedge"),
    dict(rd=49, no=170, id="X6", name="Nadaraya-Watson 包络回归（不重绘）", kind="nw"),
    dict(rd=49, no=171, id="X7", name="线性回归通道回归", kind="reg"),
    dict(rd=49, no=172, id="X8", name="NR7 突破", kind="nr7"),
    dict(rd=49, no=173, id="X9", name="内包线突破", kind="ib"),
    dict(rd=49, no=174, id="X10", name="Ehlers MAMA / FAMA 交叉", kind="mama"),
    dict(rd=49, no=175, id="X11", name="Ehlers Even Better Sinewave", kind="ebsw"),
    dict(rd=49, no=176, id="X12", name="Ehlers Roofing 滤波器拐头", kind="roof"),
    dict(rd=49, no=177, id="X13", name="等高、等低被扫后反着做", kind="eq"),
    dict(rd=49, no=178, id="X14", name="折价区顺势做多、溢价区顺势做空", kind="pd"),
]
for _s in SPECS:
    _s["lmt"] = False
SEED = {s["id"]: 4900 + i for i, s in enumerate(SPECS)}
BY_ID = {s["id"]: s for s in SPECS}

def run_market(kind, late=0, cost_mult=1.0, hold=G.HOLD, optimistic=False, Rm=2.0, **o):
    """市价单：一次一单；止损距离不到 0.5 ATR 放宽到 0.5 ATR，超过 3 ATR 不做；止盈 Rm 倍（信号给了止盈价时用它，进场价已经越过的不做）。"""
    out = []
    for S in SERIES:
        sig, stop, tgt = SIG[kind](S, **o)
        pos_until = -1
        for t in np.flatnonzero(sig):
            e = t + 1 + late
            if e >= S.n:
                break
            if pos_until > e - 1 or not S.inu[e]:
                continue
            A = S.atr[t]
            if not A > 0:
                continue
            d = int(sig[t])
            P = S.o[e]
            D = d * (P - stop[t])
            if D < 0.5 * A:
                D = 0.5 * A
            if D > 3.0 * A:
                continue
            Sp = P - d * D
            if np.isfinite(tgt[t]):
                Tp = tgt[t]
                if d * (Tp - P) <= 0:
                    continue
            else:
                Tp = P + d * Rm * D
            x, px, typ = G.run_trade(S, e, d, P, Sp, Tp, False, hold, optimistic)
            out.append(G.book(S, t, e, d, P, P, Sp, Tp, D, False, x, px, typ, cost_mult))
            pos_until = x
    return out


def run(spec, **kw):
    tr = pd.DataFrame(run_market(spec["kind"], **kw))
    if len(tr):
        tr = tr.sort_values(["t_e", "sym"]).reset_index(drop=True)
    return tr


VAR = {
    "avwap": [("摆动点左右各 5 根", dict(k=5)), ("止损 1.5 个 ATR", dict(sl=1.5)), ("止盈 3R", dict(Rm=3.0))],
    "cvd": [("摆动点左右各 3 根", dict(k=3)), ("两个摆动点最多隔 120 根", dict(hi=120)), ("不去漂移的原始 CVD", dict(detrend=0)), ("止盈 3R", dict(Rm=3.0))],
    "hvn": [("成交额 3 倍", dict(mult=3.0)), ("节点用 240 根", dict(life=240)), ("摆动点左右各 10 根", dict(k=10))],
    "flag": [("旗杆至少 6 个 ATR", dict(pole=6.0)), ("旗面最多回撤 0.382", dict(retr=0.382)), ("旗面至少 3 根", dict(nmin=3))],
    "wedge": [("摆动点左右各 3 根", dict(k=3)), ("四个点在最近 240 根以内", dict(look=240)), ("止盈 3R", dict(Rm=3.0))],
    "nw": [("带子 2 倍", dict(mult=2.0)), ("带宽 5", dict(h=5.0)), ("止损 2 个 ATR", dict(sl=2.0))],
    "reg": [("用 50 根", dict(n=50)), ("用 200 根", dict(n=200)), ("通道 2.5 倍标准差", dict(mult=2.5))],
    "nr7": [("NR4", dict(n=4)), ("之后 6 根以内", dict(wait=6)), ("止盈 3R", dict(Rm=3.0))],
    "ib": [("之后 6 根以内", dict(wait=6)), ("之后 1 根以内", dict(wait=1)), ("止盈 3R", dict(Rm=3.0))],
    "mama": [("快慢上限 0.25、0.05", dict(fast=0.25)), ("止损 2 个 ATR", dict(sl=2.0)), ("止盈 3R", dict(Rm=3.0))],
    "ebsw": [("高通 20", dict(dur=20)), ("门槛 0.5", dict(th=0.5)), ("止盈 3R", dict(Rm=3.0))],
    "roof": [("高通 80", dict(hp_len=80)), ("超级平滑 20", dict(ssf=20)), ("止盈 3R", dict(Rm=3.0))],
    "eq": [("相差不超过 0.2 个 ATR", dict(tol=0.2)), ("摆动点左右各 5 根", dict(k=5)), ("止盈 3R", dict(Rm=3.0))],
    "pd": [("大摆动点左右各 20 根", dict(kr=20)), ("大摆动点左右各 5 根", dict(kr=5)), ("结构用左右各 5 根", dict(k=5))],
}


def variants(spec):
    return VAR[spec["kind"]]


def count_signals():
    """只数信号，不算任何收益（登记之前用）。"""
    out = {}
    for sp in SPECS:
        n = nl = ntr = nsym = 0
        for S in SERIES:
            sig, _, _ = SIG[sp["kind"]](S)
            m = (sig != 0) & S.inu
            m[-1] = False
            k = int(m.sum())
            n += k; nl += int(((sig > 0) & m).sum()); nsym += k > 0
            ntr += int((m & (S.t < G.SPLIT.value // 10 ** 6)).sum())
        out[sp["id"]] = dict(n=n, long=nl, short=n - nl, train=ntr, test=n - ntr, segments=nsym)
    return out


# ---------------- 统计和判定（和第十轮相同） ----------------

def net_stats(tr, lo=G.START, hi=G.LAST_DAY):
    if len(tr) == 0:
        return dict(n=0, mean=float("nan"), t=float("nan"), per_year=0.0)
    x = G.daily(tr.R_net.values, tr.t_x.values, lo, hi)
    s = G.series_stats(x)
    r = tr.R_net
    s.update(n=int(len(tr)), n_per_year=float(len(tr) / ((hi - lo).days + 1) * 365), mean=float(r.mean()), mean_gross=float(tr.R_gross.mean()),
             win=float((r > 0).mean()), avg_win=float(r[r > 0].mean()) if (r > 0).any() else float("nan"),
             avg_loss=float(r[r <= 0].mean()) if (r <= 0).any() else float("nan"), cost=float(tr.R_cost.mean()), fund=float(tr.R_fund.mean()),
             exits={k: float(v) for k, v in tr.exit.value_counts(normalize=True).items()})
    return s


def split(tr):
    m = pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT
    return tr[m.values], tr[~m.values]


def edge_stats(tr, ctrl, lo=G.START, hi=G.LAST_DAY):
    ok = np.isfinite(ctrl)
    ed = tr.R_gross.values[ok] - ctrl[ok]
    x = G.daily(ed, tr.t_e.values[ok], lo, hi)
    return dict(n=int(ok.sum()), mean=float(ed.mean()) if len(ed) else float("nan"), t=G.nw_t(x.values),
                actual=float(tr.R_gross.values[ok].mean()) if len(ed) else float("nan"), ctrl=float(np.mean(ctrl[ok])) if len(ed) else float("nan"))


def evaluate(spec, quick=False):
    sid = spec["id"]
    tr = run(spec)
    ctrl, cnt = G.controls(SERIES, tr, seed=SEED[sid])
    tr["ctrl"], tr["n_ctrl"] = ctrl, cnt
    trn, te = split(tr)
    mtr = np.asarray(pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT)
    res = dict(rd=spec["rd"], no=spec["no"], id=sid, name=spec["name"], kind=spec["kind"])
    res["all"] = net_stats(tr)
    res["train"] = net_stats(trn, G.START, G.SPLIT + pd.Timedelta(days=2))
    res["test"] = net_stats(te, G.SPLIT, G.LAST_DAY)
    res["edge"] = edge_stats(tr, ctrl)
    res["edge_train"] = edge_stats(tr[mtr], ctrl[mtr], G.START, G.SPLIT - pd.Timedelta(days=1))
    res["edge_test"] = edge_stats(tr[~mtr], ctrl[~mtr], G.SPLIT, G.LAST_DAY)
    res["ctrl_missing"] = int((~np.isfinite(ctrl)).sum())
    res["ctrl_mean_n"] = float(cnt[cnt > 0].mean()) if (cnt > 0).any() else 0.0
    if quick:
        return res, tr
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("晚一根 K 线", dict(late=1)), ("零成本", dict(cost_mult=0.0)),
                      ("同一根 K 线里先算止盈", dict(optimistic=True)), ("最长持有 24 根", dict(hold=24))):
        s2 = net_stats(run(spec, **kw))
        stress[label] = dict(n=s2["n"], mean=s2["mean"], t=s2["t"], per_year=s2["per_year"])
    var = {}
    for label, kw in variants(spec):
        s2 = net_stats(run(spec, **kw))
        var[label] = dict(n=s2["n"], mean=s2["mean"], t=s2["t"], per_year=s2["per_year"], win=s2["win"])
    res.update(stress=stress, variants=var)
    # 登记里列出的另外报告：同一根 K 线里先算止盈时，随机对照也这样算
    tro = run(spec, optimistic=True)
    co, _ = G.controls(SERIES, tro, seed=SEED[sid], optimistic=True)
    eo = edge_stats(tro, co)
    ph = dict(opt_actual=eo["actual"], opt_ctrl=eo["ctrl"], opt_edge=eo["mean"], opt_t=eo["t"], opt_net=float(tro.R_net.mean()))
    res["posthoc"] = ph
    res["long"] = net_stats(tr[tr.d > 0])
    res["short"] = net_stats(tr[tr.d < 0])
    ty = pd.to_datetime(tr.t_e, unit="ms")
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), total=float(g.R_net.sum()), gross=float(g.R_gross.mean()),
                                  edge=float((g.R_gross - g.ctrl).mean()))
                     for y, g in tr.groupby(ty.dt.year.values)}
    bysym = tr.groupby("sym").agg(n=("R_net", "size"), mean=("R_net", "mean"), gross=("R_gross", "mean"))
    res["by_symbol"] = {k: dict(n=int(v.n), mean=float(v["mean"]), gross=float(v.gross)) for k, v in bysym.sort_values("n", ascending=False).iterrows()}
    hr = ty.dt.hour.values
    res["by_hour"] = {int(hh): dict(n=int(len(g)), gross=float(g.R_gross.mean()), edge=float((g.R_gross - g.ctrl).mean()))
                      for hh, g in tr.groupby(hr // 4 * 4)}
    res["R_dist"] = {q: float(tr.R_net.quantile(q)) for q in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)}
    a, trn_, te_ = res["all"], res["train"], res["test"]
    ed, et, ev = res["edge"], res["edge_train"], res["edge_test"]
    vt = [v["t"] for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(stress[k]["mean"] > 0 for k in ("成本翻倍", "晚一根 K 线"))
    c = {"扣成本后为正，组合 t ≥ %.1f" % HURDLE: a["mean"] > 0 and a["t"] >= HURDLE,
         "超出随机进场的部分为正，t ≥ %.1f" % HURDLE: ed["mean"] > 0 and ed["t"] >= HURDLE,
         "训练段、验证段扣成本后都为正且 t ≥ 2，超出随机进场的部分两段都为正": bool(trn_["mean"] > 0 and te_["mean"] > 0 and trn_["t"] >= 2.0 and te_["t"] >= 2.0 and et["mean"] > 0 and ev["mean"] > 0),
         "邻近变体扣成本后全部为正，三分之二 t ≥ 1.5": all_pos and two_thirds,
         "两项压力测试后扣成本仍为正": st_ok}
    if all(c.values()):
        verdict = "通过"
    elif a["mean"] > 0 and a["t"] >= 2.0 and ed["mean"] > 0 and ed["t"] >= 2.0 and trn_["mean"] > 0 and te_["mean"] > 0 and all_pos and st_ok:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, verdict=verdict)
    return res, tr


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
