# -*- coding: utf-8 -*-
"""
第五十轮：1 小时顺势信号（Ehlers MAMA / FAMA、Even Better Sinewave）只做 BTC、ETH，换两种压低成本的执行方式：
放宽止损（3 个 ATR，最长拿 168 根），或者在信号收盘价挂限价单（有效 3 根）。信号在 signals49.py（和第四十九轮逐字节相同）。
规则和通过标准来自《事先登记_第五十到五十五轮.md》。统计和判定的写法和第十到十二轮、第四十九轮相同。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G
from signals49 import SIG

HURDLE = 3.7                                    # 累计 200 个主检验，Bonferroni 校正 3.66，取 3.7
ALL = G.load()                                  # 随手进场的对照按合约编号取数据，所以全部读进来
SERIES = [S for S in ALL if S.sym in ("BTCUSDT", "ETHUSDT")]

KIND = {"mama_wide": dict(sig="mama", mode="mkt", sl=3.0, hold=168), "ebsw_wide": dict(sig="ebsw", mode="mkt", sl=3.0, hold=168),
        "mama_lmt": dict(sig="mama", mode="lmt", sl=1.5, hold=48, nb=3, off=0.0), "ebsw_lmt": dict(sig="ebsw", mode="lmt", sl=1.5, hold=48, nb=3, off=0.0)}
SPECS = [
    dict(rd=50, no=179, id="L1", name="MAMA / FAMA 交叉，止损 3 个 ATR、最长拿 168 根（BTC、ETH）", kind="mama_wide"),
    dict(rd=50, no=180, id="L2", name="Even Better Sinewave，止损 3 个 ATR、最长拿 168 根（BTC、ETH）", kind="ebsw_wide"),
    dict(rd=50, no=181, id="L3", name="MAMA / FAMA 交叉，在信号收盘价挂限价单（BTC、ETH）", kind="mama_lmt"),
    dict(rd=50, no=182, id="L4", name="Even Better Sinewave，在信号收盘价挂限价单（BTC、ETH）", kind="ebsw_lmt"),
]
SEED = {s["id"]: 5000 + i for i, s in enumerate(SPECS)}
BY_ID = {s["id"]: s for s in SPECS}


def run_market(kind, late=0, cost_mult=1.0, hold=None, optimistic=False, Rm=2.0, **o):
    """mkt：信号那根收盘后下一根开盘市价进场，止损 sl 个 ATR（按进场价算），止盈 Rm 倍。
    lmt：在信号那根的收盘价（往有利方向再让 off 个 ATR）挂限价单，之后 nb 根以内碰到就成交（开盘就越过的按开盘价成交）；止损、止盈按挂单价算；成交那一根不算止盈。
    同一个合约一次一单；有持仓或者有挂单在等的时候不看新信号。"""
    cfg = dict(KIND[kind]); cfg.update(o)
    hold = cfg["hold"] if hold is None else hold
    out = []
    for S in SERIES:
        sig, _, _ = SIG[cfg["sig"]](S)
        busy = -1                                # 到这一根为止（含）不接新信号
        for t in np.flatnonzero(sig):
            A = S.atr[t]
            if t <= busy or not A > 0:
                continue
            d, D = int(sig[t]), cfg["sl"] * A
            if cfg["mode"] == "mkt":
                e = t + 1 + late
                if e >= S.n:
                    break
                if not S.inu[e]:
                    continue
                P = S.o[e]
                Sp, Tp = P - d * D, P + d * Rm * D
                x, px, typ = G.run_trade(S, e, d, P, Sp, Tp, False, hold, optimistic)
                out.append(G.book(S, t, e, d, P, P, Sp, Tp, D, False, x, px, typ, cost_mult))
                busy = x
            else:
                Ep = S.c[t] - d * cfg["off"] * A
                first, last = t + 1 + late, t + late + cfg["nb"]
                busy = min(last, S.n - 1)
                for u in range(first, min(last, S.n - 1) + 1):
                    hit = (S.l[u] <= Ep) if d > 0 else (S.h[u] >= Ep)
                    if not hit:
                        continue
                    if not S.inu[u]:
                        break
                    F = min(S.o[u], Ep) if d > 0 else max(S.o[u], Ep)
                    Sp, Tp = Ep - d * D, Ep + d * Rm * D
                    x, px, typ = G.run_trade(S, u, d, F, Sp, Tp, True, hold, optimistic)
                    out.append(G.book(S, t, u, d, F, Ep, Sp, Tp, D, True, x, px, typ, cost_mult))
                    busy = x
                    break
    return out


def ctrl_for(spec, tr, optimistic=False):
    """随手进场的对照。最长持有和“去掉前后多少根”跟着这条规则走（引擎里这两个数原来固定是 48）。"""
    hold = KIND[spec["kind"]]["hold"]
    old_vec, old_gap = G.run_vec, G.GAP_BARS
    G.run_vec = lambda *a, **k: old_vec(*a, **dict(k, hold=hold))
    G.GAP_BARS = hold
    try:
        return G.controls(ALL, tr, seed=SEED[spec["id"]], optimistic=optimistic)
    finally:
        G.run_vec, G.GAP_BARS = old_vec, old_gap


def run(spec, **kw):
    tr = pd.DataFrame(run_market(spec["kind"], **kw))
    if len(tr):
        tr = tr.sort_values(["t_e", "sym"]).reset_index(drop=True)
    return tr


VAR = {
    "mama_wide": [("止损 2 个 ATR", dict(sl=2.0)), ("止损 4 个 ATR", dict(sl=4.0)), ("最长拿 72 根", dict(hold=72)), ("止盈 3R", dict(Rm=3.0))],
    "ebsw_wide": [("止损 2 个 ATR", dict(sl=2.0)), ("止损 4 个 ATR", dict(sl=4.0)), ("最长拿 72 根", dict(hold=72)), ("止盈 3R", dict(Rm=3.0))],
    "mama_lmt": [("挂单有效 1 根", dict(nb=1)), ("挂单有效 6 根", dict(nb=6)), ("挂在收盘价再让 0.25 个 ATR 的地方", dict(off=0.25)), ("止损 2 个 ATR", dict(sl=2.0))],
    "ebsw_lmt": [("挂单有效 1 根", dict(nb=1)), ("挂单有效 6 根", dict(nb=6)), ("挂在收盘价再让 0.25 个 ATR 的地方", dict(off=0.25)), ("止损 2 个 ATR", dict(sl=2.0))],
}


def variants(spec):
    return VAR[spec["kind"]]


def count_signals():
    """只数信号，不算任何收益。"""
    out = {}
    for k in ("mama", "ebsw"):
        n = nl = 0
        for S in SERIES:
            sig, _, _ = SIG[k](S); n += int((sig != 0).sum()); nl += int((sig > 0).sum())
        out[k] = dict(n=n, long=nl, short=n - nl)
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
    ctrl, cnt = ctrl_for(spec, tr)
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
    co, _ = ctrl_for(spec, tro, optimistic=True)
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
