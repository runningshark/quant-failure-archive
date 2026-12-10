# -*- coding: utf-8 -*-
"""
第四十三到四十六轮的 18 个候选（TradingView 上流行、之前没测过的方向）：进场、邻近变体、压力测试、判定。信号在 signals.py。
规则和通过标准来自《事先登记_第四十三到四十六轮.md》，这里只是照着实现，不做任何调参。统计和判定的写法和第十、十一、十二轮相同。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
import signals as SG
from signals import SIG

HURDLE = 3.7                                    # 累计 162 个主检验，Bonferroni 校正 3.61，取 3.7
SERIES = G.load()
for _s in SERIES:
    SG.PEERS.setdefault(_s.sym, []).append(_s)

SPECS = [
    dict(rd=43, no=145, id="I1", name="AMD / Power of Three（亚洲时段区间被扫以后反着做）", kind="amd"),
    dict(rd=43, no=146, id="I2", name="前一天高低点突破", kind="pdh"),
    dict(rd=43, no=147, id="I3", name="Killzone（伦敦、纽约开盘时段突破）", kind="kz"),
    dict(rd=43, no=148, id="I4", name="结构突破 BOS（顺势）", kind="bos"),
    dict(rd=43, no=149, id="I5", name="结构转变 CHoCH（反转）", kind="choch"),
    dict(rd=43, no=150, id="I6", name="OTE 最佳入场区（回撤 0.62–0.79）", kind="ote"),
    dict(rd=44, no=151, id="S1", name="SMT 背离（BTC 和 ETH）", kind="smt"),
    dict(rd=44, no=152, id="V1", name="成交量分布：POC 回踩", kind="poc"),
    dict(rd=44, no=153, id="V2", name="成交量分布：收回价值区", kind="va"),
    dict(rd=45, no=154, id="H1", name="谐波形态（Gartley、蝙蝠、蝴蝶）", kind="harm"),
    dict(rd=45, no=155, id="T1", name="自动趋势线突破", kind="tl"),
    dict(rd=45, no=156, id="W1", name="威科夫弹簧、上冲回落", kind="wy"),
    dict(rd=45, no=157, id="E1", name="艾略特波浪（买第 5 浪）", kind="ew"),
    dict(rd=46, no=158, id="R1", name="砖形图转向", kind="renko"),
    dict(rd=46, no=159, id="R2", name="三线反转图转向", kind="lb"),
    dict(rd=46, no=160, id="M1", name="Lorentzian 近邻分类", kind="knn"),
    dict(rd=46, no=161, id="M2", name="K 均值自适应 SuperTrend", kind="kst"),
    dict(rd=46, no=162, id="N1", name="江恩 1×1 角度线回踩", kind="gann"),
]
for _s in SPECS:
    _s["lmt"] = False
SEED = {s["id"]: 4300 + i for i, s in enumerate(SPECS)}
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
    "amd": [("吸筹区间改成 00–06 点", dict(a_end=6)), ("诱导窗口延到 20 点", dict(m_end=20)), ("止盈 3R", dict(Rm=3.0))],
    "pdh": [("止盈 3R", dict(Rm=3.0)), ("止盈 1.5R", dict(Rm=1.5)), ("最长持有 24 根", dict(hold=24))],
    "kz": [("时段开始前看 8 根", dict(pre=8)), ("只做伦敦时段", dict(zones=((7, 10),))), ("只做纽约时段", dict(zones=((12, 15),))), ("止盈 3R", dict(Rm=3.0))],
    "bos": [("摆动点左右各 5 根", dict(k=5)), ("摆动点左右各 2 根", dict(k=2)), ("止盈 3R", dict(Rm=3.0))],
    "choch": [("摆动点左右各 5 根", dict(k=5)), ("摆动点左右各 2 根", dict(k=2)), ("止盈 3R", dict(Rm=3.0))],
    "ote": [("回撤区 0.5–0.79", dict(z0=0.5)), ("摆动点左右各 5 根", dict(k=5)), ("这一段至少 3 个 ATR", dict(minleg=3.0))],
    "smt": [("看 24 根的高低点", dict(look=24)), ("看 96 根的高低点", dict(look=96)), ("另一个最近 6 根都没有创新高", dict(near=6))],
    "poc": [("用前 240 根", dict(win=240)), ("用前 72 根", dict(win=72)), ("上一根离 POC 至少 1 个 ATR", dict(away=1.0))],
    "va": [("用前 240 根", dict(win=240)), ("用前 72 根", dict(win=72))],
    "harm": [("比例容差 0.03", dict(tol=0.03)), ("比例容差 0.08", dict(tol=0.08)), ("摆动点左右各 3 根", dict(k=3))],
    "tl": [("摆动点左右各 3 根", dict(k=3)), ("趋势线最多用 240 根", dict(life=240)), ("止盈 3R", dict(Rm=3.0))],
    "wy": [("区间看前 96 根", dict(look=96)), ("区间不超过 6 个 ATR", dict(width=6.0)), ("放量 2 倍", dict(vol=2.0))],
    "ew": [("摆动点左右各 3 根", dict(k=3)), ("4 浪回撤 0.236–0.618", dict(r_hi=0.618)), ("止盈 3R", dict(Rm=3.0))],
    "renko": [("砖 1.5 个 ATR", dict(mult=1.5)), ("砖 0.75 个 ATR", dict(mult=0.75)), ("止盈 3R", dict(Rm=3.0))],
    "lb": [("两线反转", dict(nline=2)), ("四线反转", dict(nline=4)), ("止盈 3R", dict(Rm=3.0))],
    "knn": [("最近的 16 个", dict(nn=16)), ("止损 2 个 ATR", dict(sl=2.0)), ("止盈 3R", dict(Rm=3.0))],
    "kst": [("表现的平滑系数 0.05", dict(alpha=0.05)), ("表现的平滑系数 0.2", dict(alpha=0.2)), ("止盈 3R", dict(Rm=3.0))],
    "gann": [("每根升 0.05 个 ATR", dict(slope=0.05)), ("每根升 0.2 个 ATR", dict(slope=0.2)), ("摆动点左右各 20 根", dict(k=20))],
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
