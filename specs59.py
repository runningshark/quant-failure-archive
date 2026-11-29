# -*- coding: utf-8 -*-
"""
第五十九轮的 21 个候选（1 小时图，只做 BTC、ETH）：进场、邻近变体、压力测试、判定。信号在 signals59.py。
规则和通过标准来自《事先登记_第五十六到五十九轮.md》，这里只是照着实现，不做任何调参。统计和判定的写法和第十到十二轮、第四十三到四十九轮相同。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
from signals59 import SIG

HURDLE = 3.75                                   # 累计 233 个主检验，Bonferroni 校正 3.70，取 3.75
ALL = G.load()                                  # 随手进场的对照按合约编号取数据，所以全部读进来
SERIES = [S for S in ALL if S.sym in ("BTCUSDT", "ETHUSDT")]

SPECS = [
    dict(rd=59, no=213, id="T1", name="TD 结构 9 反着做（BTC、ETH）", kind="td9"),
    dict(rd=59, no=214, id="T2", name="TD 计数 13 反着做（BTC、ETH）", kind="td13"),
    dict(rd=59, no=215, id="P1", name="Camarilla H3 / L3 反着做（BTC、ETH）", kind="cam3"),
    dict(rd=59, no=216, id="P2", name="Camarilla H4 / L4 突破（BTC、ETH）", kind="cam4"),
    dict(rd=59, no=217, id="P3", name="中枢区间 CPR 回踩（BTC、ETH）", kind="cpr"),
    dict(rd=59, no=218, id="K1", name="周一区间突破（BTC、ETH）", kind="mon"),
    dict(rd=59, no=219, id="K2", name="周开盘价回踩（BTC、ETH）", kind="wopen"),
    dict(rd=59, no=220, id="K3", name="月开盘价回踩（BTC、ETH）", kind="mopen"),
    dict(rd=59, no=221, id="D1", name="RSI 隐藏背离（BTC、ETH）", kind="hid"),
    dict(rd=59, no=222, id="D2", name="OBV 背离（BTC、ETH）", kind="obv"),
    dict(rd=59, no=223, id="D3", name="随机指标背离（BTC、ETH）", kind="stoch"),
    dict(rd=59, no=224, id="C1", name="十字星反转（BTC、ETH）", kind="doji"),
    dict(rd=59, no=225, id="C2", name="晨星 / 暮星（BTC、ETH）", kind="star"),
    dict(rd=59, no=226, id="C3", name="红三兵 / 三只乌鸦（BTC、ETH）", kind="three"),
    dict(rd=59, no=227, id="S1", name="Hurst 指数过滤的 20 根突破（BTC、ETH）", kind="hurst"),
    dict(rd=59, no=228, id="S2", name="卡尔曼滤波速度变号（BTC、ETH）", kind="kalman"),
    dict(rd=59, no=229, id="S3", name="Z 分数回归（BTC、ETH）", kind="zs"),
    dict(rd=59, no=230, id="G1", name="杯柄（BTC、ETH）", kind="cup"),
    dict(rd=59, no=231, id="G2", name="达瓦斯箱体（BTC、ETH）", kind="darvas"),
    dict(rd=59, no=232, id="G3", name="沃尔夫波浪（BTC、ETH）", kind="wolfe"),
    dict(rd=59, no=233, id="G4", name="安德鲁音叉回中线（BTC、ETH）", kind="fork"),
]
for _s in SPECS:
    _s["lmt"] = False
SEED = {s["id"]: 5900 + i for i, s in enumerate(SPECS)}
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
    "td9": [("止损放在 9 根的最低 / 最高价外面", dict(stop_at="ext")), ("止损 2 个 ATR", dict(sl=2.0)), ("止盈 3R", dict(Rm=3.0))],
    "td13": [("止损 2 个 ATR", dict(sl=2.0)), ("最多等 200 根", dict(life=200)), ("止盈 3R", dict(Rm=3.0))],
    "cam3": [("系数 1.0", dict(mult=1.0)), ("系数 1.2", dict(mult=1.2)), ("止盈 3R", dict(Rm=3.0))],
    "cam4": [("系数 1.0", dict(mult=1.0)), ("系数 1.2", dict(mult=1.2)), ("止盈 3R", dict(Rm=3.0))],
    "cpr": [("止盈 1R", dict(Rm=1.0)), ("止盈 3R", dict(Rm=3.0)), ("最长持有 24 根", dict(hold=24))],
    "mon": [("止盈 1R", dict(Rm=1.0)), ("止盈 3R", dict(Rm=3.0)), ("最长持有 24 根", dict(hold=24))],
    "wopen": [("止盈 1R", dict(Rm=1.0)), ("止盈 3R", dict(Rm=3.0)), ("最长持有 24 根", dict(hold=24))],
    "mopen": [("止盈 1R", dict(Rm=1.0)), ("止盈 3R", dict(Rm=3.0)), ("最长持有 24 根", dict(hold=24))],
    "hid": [("摆动点左右各 3 根", dict(k=3)), ("RSI(21)", dict(n=21)), ("止盈 3R", dict(Rm=3.0))],
    "obv": [("摆动点左右各 3 根", dict(k=3)), ("最长持有 24 根", dict(hold=24)), ("止盈 3R", dict(Rm=3.0))],
    "stoch": [("摆动点左右各 3 根", dict(k=3)), ("%K(21, 3)", dict(n=21)), ("止盈 3R", dict(Rm=3.0))],
    "doji": [("实体不超过 20%", dict(body=0.2)), ("最近 20 根的最低 / 最高", dict(look=20)), ("止盈 3R", dict(Rm=3.0))],
    "star": [("第一根实体不小于 1 个 ATR", dict(big=1.0)), ("第二根实体不超过 50%", dict(small=0.5)), ("止盈 3R", dict(Rm=3.0))],
    "three": [("实体不小于 0.5 个 ATR", dict(body=0.5)), ("影线不超过实体的 100%", dict(wick=1.0)), ("止盈 3R", dict(Rm=3.0))],
    "hurst": [("门槛 0.50", dict(th=0.5)), ("门槛 0.52", dict(th=0.52)), ("不加 Hurst 过滤", dict(th=-9.0))],
    "kalman": [("增益 0.05", dict(a=0.05)), ("增益 0.2", dict(a=0.2)), ("止盈 3R", dict(Rm=3.0))],
    "zs": [("用 100 根", dict(n=100)), ("门槛 2.5", dict(z=2.5)), ("止损 2 个 ATR", dict(sl=2.0))],
    "cup": [("杯沿相差不到 2 个 ATR", dict(rim=2.0)), ("杯宽最多 300 根", dict(wmax=300)), ("止盈 3R", dict(Rm=3.0))],
    "darvas": [("创 50 根新高", dict(look=50)), ("连续 5 根", dict(conf=5)), ("止盈 3R", dict(Rm=3.0))],
    "wolfe": [("摆动点左右各 3 根", dict(k=3)), ("摆动点左右各 10 根", dict(k=10)), ("最长持有 24 根", dict(hold=24))],
    "fork": [("摆动点左右各 3 根", dict(k=3)), ("摆动点左右各 10 根", dict(k=10)), ("最长持有 24 根", dict(hold=24))],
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
