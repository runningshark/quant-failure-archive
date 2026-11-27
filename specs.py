# -*- coding: utf-8 -*-
"""
第八轮的 3 个候选（成交量和流动性）：定义、回测、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第八轮.md》，这里只是照着实现，不做任何调参。
"""
import math
import os

import numpy as np
import pandas as pd

import study as S

HURDLE = 3.3                                    # 累计 39 个主检验，Bonferroni 校正 3.22，取 3.3
START = "2020-07-01"
END = os.environ.get("R8_END") or None          # 自检未来函数时用：只读到这一天为止的数据
P = S.load(end=END)
IDX, COLS = P.close.index, P.close.columns
BTC = P.ret["BTCUSDT"]
DATA_END = IDX[-1]

SPECS = [
    dict(no=46, id="L1", name="非流动性溢价", kind="illiq"),
    dict(no=47, id="L2", name="成交量冲击", kind="volshock"),
    dict(no=48, id="L3", name="量价配合", kind="volmom"),
]
BY_ID = {s["id"]: s for s in SPECS}

_pc = pd.read_csv(os.path.join(S.DATA, "perp_close.csv.gz"), index_col=0, parse_dates=True).reindex(index=IDX, columns=COLS)
_rp = _pc / _pc.shift(1) - 1
RET_PERP = _rp.where(_rp.notna(), P.ret)        # 永续合约自己的价格（没有的日子用现货），只用于“换成合约价格重算”

# ---------- 信号：都只用到当天为止的数据 ----------
Q = P.qvol.where(P.qvol > 0)


def illiq(win=30):
    """非流动性：过去 win 天“当天涨跌幅的绝对值 ÷ 当天成交额”的平均（至少三分之二的天数有数据）。"""
    return (P.ret.abs() / Q).rolling(win, min_periods=int(round(win * 2 / 3))).mean()


def abvol(k=7):
    """放量倍数：最近 k 天的成交额 ÷ 再往前 8 周里每 k 天的平均成交额（至少 42 天有数据）。"""
    recent = P.qvol.rolling(k, min_periods=k).sum()
    base = P.qvol.shift(k).rolling(56, min_periods=42).sum() * (k / 56.0)
    return (recent / base.where(base > 0)).replace([np.inf, -np.inf], np.nan)


def mom(k=7):
    return (P.close / P.close.shift(k) - 1).where(P.run >= k + 1)


def half(sig, by, N, upper=True):
    """只保留币池里 by 不低于（upper=False 时是低于）当天中位数的那一半，其余的信号置空。"""
    U = S.universe(P, N, True)
    b = by.where(U)
    med = b.median(axis=1)
    keep = b.ge(med, axis=0) if upper else b.lt(med, axis=0)
    return sig.where(keep)


def xs(sig, N=30, n_leg=None, min_n=None, weighting="equal"):
    """横截面多空：币池里信号最高的 n_leg 个做多、最低的 n_leg 个做空，多空各 50%。有信号的币不足 min_n 个时空仓。"""
    U = S.universe(P, N, True).values
    X = sig.values
    n_leg = n_leg or N // 3
    min_n = min_n or int(round(N * 0.8))
    iv = 1.0 / P.ret.rolling(30, min_periods=20).std().values if weighting == "invvol" else None
    W = np.zeros(X.shape)
    for i in range(len(X)):
        cols = np.where(U[i] & np.isfinite(X[i]))[0]
        if len(cols) < max(min_n, 2 * n_leg):
            continue
        order = cols[np.argsort(X[i, cols], kind="mergesort")]
        lo, hi = order[:n_leg], order[-n_leg:]
        if iv is None:
            W[i, hi], W[i, lo] = 0.5 / n_leg, -0.5 / n_leg
        else:
            for leg, sgn in ((hi, 1.0), (lo, -1.0)):
                a = iv[i, leg]
                med = np.nanmedian(a) if np.isfinite(a).any() else 1.0
                a = np.where(np.isfinite(a), a, med)
                W[i, leg] = sgn * 0.5 * a / a.sum()
    return pd.DataFrame(W, index=IDX, columns=COLS)


def weights(spec, N=30, n_leg=None, weighting="equal", win=30, k=7, part="upper", plain=False):
    kind = spec["kind"]
    if kind == "illiq":
        return xs(illiq(win), N=N, n_leg=n_leg, weighting=weighting)
    if kind == "volshock":
        return xs(abvol(k), N=N, n_leg=n_leg, weighting=weighting)
    n_leg = n_leg or (5 if N == 30 else N // 6)
    if plain:                                                              # 对照：不看成交量，直接做涨幅最高和最低的
        return xs(mom(k), N=N, n_leg=n_leg, weighting=weighting)
    return xs(half(mom(k), abvol(k), N, upper=(part == "upper")), N=N, n_leg=n_leg, min_n=int(round(N * 0.4)), weighting=weighting)


_CACHE = {}


def book(spec, **o):
    key = (spec["id"], tuple(sorted(o.items())))
    if key not in _CACHE:
        _CACHE[key] = weights(spec, **o)
    return _CACHE[key]


def run(spec, cost_mult=1.0, delay=0, pen=0.0, perp_price=False, side="both", fund=True, **o):
    """返回 (每天净收益, 每次调仓的换手)。side：只算一侧；fund=False：不计资金费。o 里是邻近变体要改的参数。"""
    W = book(spec, **o)
    if side == "long":
        W = W.clip(lower=0.0)
    elif side == "short":
        W = W.clip(upper=0.0)
    return S.simulate(W, RET_PERP if perp_price else P.ret, F=P.fund if fund else None, cost=S.COST * cost_mult, rebal=P.weekly, delay=delay,
                      pen=P.pen, pen_size=pen, start=START)


def variants(spec):
    i = spec["id"]
    if i == "L1":
        return [("池子 50 个", dict(N=50)), ("每边 6 个", dict(n_leg=6)), ("按波动率倒数加权", dict(weighting="invvol")), ("窗口 60 天", dict(win=60))]
    if i == "L2":
        return [("池子 50 个", dict(N=50)), ("每边 6 个", dict(n_leg=6)), ("按波动率倒数加权", dict(weighting="invvol")), ("改看 14 天", dict(k=14))]
    return [("池子 50 个", dict(N=50)), ("每边 3 个", dict(n_leg=3)), ("按波动率倒数加权", dict(weighting="invvol")), ("都改看 14 天", dict(k=14))]


# ---------- 统计 ----------
def stat(r):
    out = {}
    for key, rr in (("all", r), ("train", r[r.index < S.SPLIT]), ("test", r[r.index >= S.SPLIT])):
        p = S.perf(rr)
        a, beta, ta = S.ols_alpha(rr, BTC.reindex(rr.index))
        p.update(alpha=a * 365, beta=beta, t_alpha=ta)
        out[key] = p
    return out


def brief(r):
    s = stat(r)
    return dict(ret=s["all"]["ret"], t=s["all"]["t"], sharpe=s["all"]["sharpe"], mdd=s["all"]["mdd"], t_train=s["train"]["t"], t_test=s["test"]["t"])


def extras(r, tr):
    wk = (1.0 + r).resample("W-SUN").prod() - 1.0
    win, loss = wk[wk > 0], wk[wk < 0]
    te = r[r.index >= S.SPLIT]
    eq = (1.0 + te).cumprod()
    return dict(total=float((1.0 + r).prod() - 1.0), total_test=float(eq.iloc[-1] - 1.0), mdd_test=float((eq / eq.cummax() - 1.0).min()),
                rebalances=int((tr > 0).sum()), turnover=float(tr.sum() / (len(r) / 365.0)), week_win=float((wk > 0).mean()),
                payoff=float(win.mean() / -loss.mean()) if len(loss) and len(win) else float("nan"), worst_week=float(wk.min()), worst_day=float(r.min()))


def evaluate(spec):
    r, tr = run(spec)
    st = stat(r)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], start=str(r.index[0].date()), end=str(r.index[-1].date()), stats=st, extras=extras(r, tr))
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("晚一天执行", dict(delay=1)), ("下架惩罚 30%", dict(pen=0.30)), ("零成本", dict(cost_mult=0.0))):
        b = brief(run(spec, **kw)[0])
        stress[label] = dict(ret=b["ret"], t=b["t"], sharpe=b["sharpe"])
    var = {}
    for label, kw in variants(spec):
        b = brief(run(spec, **kw)[0])
        var[label] = dict(ret=b["ret"], t=b["t"], sharpe=b["sharpe"])
    res.update(stress=stress, variants=var)
    z = dict(cost_mult=0.0)
    sp_, sf = run(spec, side="short", fund=False, **z)[0], run(spec, side="short", **z)[0]
    lp, lf = run(spec, side="long", fund=False, **z)[0], run(spec, side="long", **z)[0]
    res["parts"] = dict(short_price=float(sp_.mean() * 365), short_fund=float((sf - sp_).mean() * 365), long_price=float(lp.mean() * 365),
                        long_fund=float((lf - lp).mean() * 365), cost=st["all"]["ret"] - stress["零成本"]["ret"])
    res["perp_price"] = brief(run(spec, perp_price=True)[0])
    W = book(spec)
    wk = W[(W.index >= START) & P.weekly]
    res["coverage"] = dict(weeks=int(len(wk)), weeks_active=int((wk.abs().sum(axis=1) > 0).sum()), names=int((wk != 0).any(axis=0).sum()))
    other = {}
    if spec["id"] == "L1":
        other["成交额水平（做多成交额最低的 10 个）"] = brief(S.simulate(xs(-P.liq), P.ret, F=P.fund, cost=S.COST, rebal=P.weekly, pen=P.pen, start=START)[0])
    if spec["id"] == "L3":
        other["缩量的那一半里做同样的事"] = brief(run(spec, part="lower")[0])
        other["不看成交量，直接做涨幅最高和最低各 5 个"] = brief(run(spec, plain=True)[0])
        other["不看成交量，零成本"] = brief(run(spec, plain=True, cost_mult=0.0)[0])
        other["缩量的那一半，零成本"] = brief(run(spec, part="lower", cost_mult=0.0)[0])
    res["other"] = other
    a, trn, te = st["all"], st["train"], st["test"]
    vt, vr = [v["t"] for v in var.values()], [v["ret"] for v in var.values()]
    same_sign = all(x > 0 for x in vr)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    stress_ok = all(stress[x]["ret"] > 0 for x in stress if x != "零成本")
    both_pos = trn["ret"] > 0 and te["ret"] > 0
    c = {"全样本 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE,
         "训练段和验证段都为正且 t ≥ 2": bool(both_pos and trn["t"] >= 2.0 and te["t"] >= 2.0),
         "对 BTC 回归后的超额 t ≥ 2": a["t_alpha"] >= 2.0,
         "邻近变体全部为正且三分之二 t ≥ 1.5": same_sign and two_thirds,
         "压力测试后仍为正": stress_ok}
    if all(c.values()):
        verdict = "通过"
    elif a["t"] >= 2.0 and both_pos and a["t_alpha"] >= 2.0 and stress_ok and same_sign:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, verdict=verdict, key=dict(t_all=a["t"], t_train=trn["t"], t_test=te["t"], ret_train=trn["ret"], ret_test=te["ret"]))
    yr = {}
    for y in sorted(set(r.index.year)):
        x = r[r.index.year == y]
        if len(x) > 20:
            eq = (1 + x).cumprod()
            yr[int(y)] = dict(ret=float(eq.iloc[-1] - 1), mdd=float((eq / eq.cummax() - 1).min()))
    res["yearly"] = yr
    return res, r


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
