# -*- coding: utf-8 -*-
"""
第六十二、六十三轮的 6 个候选（1 小时图，只做 BTC、ETH）：进场、邻近变体、压力测试、判定。信号在 signals62.py。
规则和通过标准来自《事先登记_第六十二到六十六轮.md》，这里只是照着实现，不做任何调参。统计和判定的写法和第十到十二轮、第四十三到四十九轮相同。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
from signals62 import SIG

HURDLE = 3.75                                   # 累计 247 个主检验，Bonferroni 校正 3.71，取 3.75
ALL = G.load()                                  # 随手进场的对照按合约编号取数据，所以全部读进来
SERIES = [S for S in ALL if S.sym in ("BTCUSDT", "ETHUSDT")]

SPECS = [
    dict(rd=62, no=239, id="F1", name="Footprint 堆叠失衡顺着做（BTC、ETH）", kind="fp_stack"),
    dict(rd=62, no=240, id="F2", name="Footprint 吸收（主动卖出多却收涨）反着做（BTC、ETH）", kind="fp_absorb"),
    dict(rd=63, no=241, id="M1", name="Camarilla H4 / L4 突破 + 4 小时方向一致（BTC、ETH）", kind="cam4_mtf"),
    dict(rd=63, no=242, id="M2", name="MAMA 交叉 + 4 小时方向 + 200 均线同侧（BTC、ETH）", kind="mama_mtf"),
    dict(rd=63, no=243, id="M3", name="RSI + 布林带 + 放量（BTC、ETH）", kind="rsi_bb_vol"),
    dict(rd=63, no=244, id="M4", name="均线 + MACD + ADX 三重确认（BTC、ETH）", kind="triple"),
]
for _s in SPECS:
    _s["lmt"] = False
SEED = {s["id"]: 6200 + i for i, s in enumerate(SPECS)}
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
    "fp_stack": [("失衡门槛 60%", dict(th=0.60)), ("失衡门槛 80%", dict(th=0.80)), ("连着 2 格就算", dict(k=2)), ("格子宽 0.2%", dict(w=0.002))],
    "fp_absorb": [("门槛 5%", dict(dth=0.05)), ("门槛 15%", dict(dth=0.15)), ("止盈 3R", dict(Rm=3.0))],
    "cam4_mtf": [("系数 1.0", dict(mult=1.0)), ("系数 1.2", dict(mult=1.2)), ("止盈 3R", dict(Rm=3.0))],
    "mama_mtf": [("100 根均线", dict(n=100)), ("止损 2 个 ATR", dict(sl=2.0)), ("止盈 3R", dict(Rm=3.0))],
    "rsi_bb_vol": [("RSI 25 / 75", dict(rsi=25.0)), ("成交额 2 倍", dict(vol=2.0)), ("止盈 1R", dict(Rm=1.0))],
    "triple": [("ADX 20", dict(adx=20.0)), ("均线 50 / 200", dict(fast=50, slow=200)), ("止盈 3R", dict(Rm=3.0))],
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
    ctrl, cnt = G.controls(ALL, tr, seed=SEED[sid])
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
    co, _ = G.controls(ALL, tro, seed=SEED[sid], optimistic=True)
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
    c = {"扣成本后为正，组合 t ≥ %.2f" % HURDLE: a["mean"] > 0 and a["t"] >= HURDLE,
         "超出随机进场的部分为正，t ≥ %.2f" % HURDLE: ed["mean"] > 0 and ed["t"] >= HURDLE,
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
