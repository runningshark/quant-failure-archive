# -*- coding: utf-8 -*-
"""
配对交易的 3 个候选：距离法、协整法、ETH/BTC 比值回归。定义、回测、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第五轮.md》，这里只是照着实现，不做任何调参。
"""
import math
import os

import numpy as np
import pandas as pd

import study as S

HURDLE = 3.2                                   # 累计 28 个主检验，Bonferroni 校正 3.12，取 3.2
START = "2020-07-01"
LEG = 0.05                                     # 每条腿占资金的 5%
END = os.environ.get("R5_END") or None         # 自检未来函数时用
P = S.load(end=END)
IDX, COLS = P.close.index, P.close.columns
BTC = P.ret["BTCUSDT"]
DATA_END = IDX[-1]
_pc = pd.read_csv(os.path.join(S.DATA, "perp_close.csv.gz"), index_col=0, parse_dates=True).reindex(index=IDX, columns=COLS)
_rp = _pc / _pc.shift(1) - 1
RET_PERP = _rp.where(_rp.notna(), P.ret)

SPECS = [
    dict(no=35, id="S1", name="距离法配对交易", kind="dist"),
    dict(no=36, id="S2", name="协整配对交易", kind="coint"),
    dict(no=37, id="S3", name="ETH/BTC 比值回归", kind="ratio"),
]
BY_ID = {s["id"]: s for s in SPECS}
CV = P.close.values
POOL = S.universe(P, 30, True, min_hist=180).values
_w = np.where(P.weekly & (IDX >= pd.Timestamp(START)))[0]
FORM_DAYS = list(_w[::4])                      # 每 4 周的周日收盘重新选对


def choose(cands, n_pairs):
    """cands 已经按好坏排好序。依次取，同一个币最多出现在 2 对里。"""
    used, out = {}, []
    for c in cands:
        i, j = c[0], c[1]
        if used.get(i, 0) < 2 and used.get(j, 0) < 2:
            out.append(c)
            used[i], used[j] = used.get(i, 0) + 1, used.get(j, 0) + 1
            if len(out) == n_pairs:
                break
    return out


def pairs_dist(t, form, n_pairs):
    """距离法：形成期里两条净值曲线之差的平方和最小的若干对。返回 (i, j, σ)。"""
    cols = np.where(POOL[t])[0]
    w = CV[t - form + 1:t + 1][:, cols]
    cols = cols[np.isfinite(w).all(axis=0)]
    n = CV[t - form + 1:t + 1][:, cols]
    n = n / n[0]
    c = []
    for a in range(len(cols)):
        d = n[:, a:a + 1] - n[:, a + 1:]
        ssd = (d * d).sum(axis=0)
        c += [(float(ssd[k]), int(cols[a]), int(cols[a + 1 + k]), float(d[:, k].std())) for k in range(d.shape[1])]
    c.sort()
    return [(x[0], x[1], x[3]) for x in choose([(i, j, s_, sd) for s_, i, j, sd in c], n_pairs)]


def pairs_coint(t, form, n_pairs):
    """协整法：log A = a + b·log B 的残差做单位根检验，t 值最负的若干对（b 在 0.5 到 2 之间）。返回 (i, j, σ, a, b)。"""
    cols = np.where(POOL[t])[0]
    w = CV[t - form + 1:t + 1][:, cols]
    cols = cols[np.isfinite(w).all(axis=0)]
    lp = np.log(CV[t - form + 1:t + 1][:, cols])
    c = []
    for a in range(len(cols)):
        for k in range(a + 1, len(cols)):
            y, x = lp[:, a], lp[:, k]
            vx = x.var()
            if vx <= 0:
                continue
            b = ((x - x.mean()) * (y - y.mean())).mean() / vx
            if not 0.5 <= b <= 2.0:
                continue
            a0 = y.mean() - b * x.mean()
            e = y - a0 - b * x
            de, e1 = np.diff(e), e[:-1]
            den = (e1 * e1).sum()
            if den <= 0:
                continue
            rho = (e1 * de).sum() / den
            u = de - rho * e1
            se = math.sqrt((u * u).sum() / (len(u) - 1) / den)
            if se > 0:
                c.append((rho / se, int(cols[a]), int(cols[k]), float(e.std()), float(a0), float(b)))
    c.sort()
    return [(x[0], x[1], x[3], x[4], x[5]) for x in choose([(i, j, ts, sd, a0, b) for ts, i, j, sd, a0, b in c], n_pairs)]


def pair_weights(kind, thr=2.0, form=180, n_pairs=10):
    """S1、S2 每天收盘的目标仓位。状态只取决于价格：超过阈值开仓，价差变号平仓，换对的日子全部平掉。"""
    W = np.zeros(CV.shape)
    opens = 0
    for a, t0 in enumerate(FORM_DAYS):
        if t0 - form + 1 < 0:
            continue
        t1 = FORM_DAYS[a + 1] if a + 1 < len(FORM_DAYS) else len(IDX)
        for pr in (pairs_dist(t0, form, n_pairs) if kind == "dist" else pairs_coint(t0, form, n_pairs)):
            i, j, sd = pr[0], pr[1], pr[2]
            if sd <= 0:
                continue
            pos = 0
            for d in range(t0, t1):                     # t1 那天不持有旧配对：等于在换对日收盘强制平仓
                pa, pb = CV[d, i], CV[d, j]
                if not (np.isfinite(pa) and np.isfinite(pb)):
                    pos = 0
                    continue
                if kind == "dist":
                    sp, wb = pa / CV[t0, i] - pb / CV[t0, j], LEG
                else:
                    sp, wb = math.log(pa) - pr[3] - pr[4] * math.log(pb), LEG * pr[4]
                if pos != 0 and sp * pos >= 0:          # pos = −sign(开仓时的价差)；价差变号（或回到 0）就平
                    pos = 0
                if pos == 0 and abs(sp) > thr * sd:
                    pos = -1 if sp > 0 else 1
                    opens += 1
                if pos != 0:
                    W[d, i] += pos * LEG
                    W[d, j] -= pos * wb
    return pd.DataFrame(W, index=IDX, columns=COLS), opens


def ratio_weights(win=90, thr=2.0):
    """S3：log(ETH/BTC) 相对过去 win 天的 z 值。z>thr 空 ETH 多 BTC，z<−thr 反过来，z 变号平仓。"""
    s = np.log(P.close["ETHUSDT"] / P.close["BTCUSDT"])
    z = ((s - s.rolling(win, min_periods=win).mean()) / s.rolling(win, min_periods=win).std()).values
    W = np.zeros(CV.shape)
    ie, ib = COLS.get_loc("ETHUSDT"), COLS.get_loc("BTCUSDT")
    pos = opens = 0
    for d in range(len(IDX)):
        if not np.isfinite(z[d]):
            pos = 0
            continue
        if pos != 0 and z[d] * pos >= 0:
            pos = 0
        if pos == 0 and abs(z[d]) > thr:
            pos = -1 if z[d] > 0 else 1
            opens += 1
        W[d, ie], W[d, ib] = pos * 0.5, -pos * 0.5
    return pd.DataFrame(W, index=IDX, columns=COLS), opens


def weights(spec, **o):
    if spec["kind"] == "ratio":
        return ratio_weights(o.get("win", 90), o.get("thr", 2.0))
    return pair_weights(spec["kind"], o.get("thr", 2.0), o.get("form", 180), o.get("n_pairs", 10))


_CACHE = {}


def run(spec, cost_mult=1.0, delay=0, pen=0.0, perp_price=False, part="both", fund=True, **o):
    key = (spec["id"], tuple(sorted(o.items())))
    if key not in _CACHE:
        _CACHE[key] = weights(spec, **o)
    W = _CACHE[key][0]
    if part == "long":
        W = W.clip(lower=0.0)
    elif part == "short":
        W = W.clip(upper=0.0)
    r, tr = S.simulate(W, RET_PERP if perp_price else P.ret, F=P.fund if fund else None, cost=S.COST * cost_mult, rebal=P.daily, delay=delay,
                       pen=P.pen, pen_size=pen, start=START)
    return r, tr, 365


def variants(spec):
    if spec["kind"] == "ratio":
        return [("窗口 60 天", dict(win=60)), ("窗口 180 天", dict(win=180)), ("阈值 1.5", dict(thr=1.5)), ("阈值 2.5", dict(thr=2.5))]
    return [("开仓阈值 1.5σ", dict(thr=1.5)), ("开仓阈值 2.5σ", dict(thr=2.5)), ("形成期 90 天", dict(form=90)), ("取 20 对", dict(n_pairs=20))]


def stat(r):
    out = {}
    for key, rr in (("all", r), ("train", r[r.index < S.SPLIT]), ("test", r[r.index >= S.SPLIT])):
        p = S.perf(rr)
        a, beta, ta = S.ols_alpha(rr, BTC.reindex(rr.index))
        p.update(alpha=a * 365, beta=beta, t_alpha=ta)
        out[key] = p
    return out


def extras(r, tr):
    wk = (1.0 + r).resample("W-SUN").prod() - 1.0
    win, loss = wk[wk > 0], wk[wk < 0]
    te = r[r.index >= S.SPLIT]
    eq = (1.0 + te).cumprod()
    return dict(total=float((1.0 + r).prod() - 1.0), total_test=float(eq.iloc[-1] - 1.0), mdd_test=float((eq / eq.cummax() - 1.0).min()),
                rebalances=int((tr > 1e-4).sum()), turnover=float(tr.sum() / (len(r) / 365.0)), week_win=float((wk > 0).mean()),
                payoff=float(win.mean() / -loss.mean()) if len(loss) and len(win) else float("nan"), worst_week=float(wk.min()), worst_day=float(r.min()))


def evaluate(spec):
    r, tr, _ = run(spec)
    st = stat(r)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], start=str(r.index[0].date()), end=str(r.index[-1].date()), stats=st, extras=extras(r, tr))
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("晚一天执行", dict(delay=1)), ("下架惩罚 30%", dict(pen=0.30)), ("零成本", dict(cost_mult=0.0))):
        s2 = stat(run(spec, **kw)[0])["all"]
        stress[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"])
    var = {}
    for label, kw in variants(spec):
        s2 = stat(run(spec, **kw)[0])["all"]
        var[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"])
    res.update(stress=stress, variants=var)
    z = dict(cost_mult=0.0)
    sp_, sf = run(spec, part="short", fund=False, **z)[0], run(spec, part="short", **z)[0]
    lp, lf = run(spec, part="long", fund=False, **z)[0], run(spec, part="long", **z)[0]
    res["parts"] = dict(short_price=float(sp_.mean() * 365), short_fund=float((sf - sp_).mean() * 365), long_price=float(lp.mean() * 365),
                        long_fund=float((lf - lp).mean() * 365), cost=st["all"]["ret"] - stress["零成本"]["ret"])
    s2 = stat(run(spec, perp_price=True)[0])["all"]
    res["perp_price"] = dict(ret=s2["ret"], sharpe=s2["sharpe"], t=s2["t"], mdd=s2["mdd"])
    if spec["id"] == "S2":                           # 事后说明用（不是登记的候选）：方向反过来，赌价差继续拉开
        Wr = -_CACHE[(spec["id"], ())][0]
        q = {}
        for lab, cm in (("net", 1.0), ("zero", 0.0)):
            rr, _ = S.simulate(Wr, P.ret, F=P.fund, cost=S.COST * cm, rebal=P.daily, pen=P.pen, pen_size=0.0, start=START)
            q[lab] = stat(rr)
        res["reverse"] = dict(ret=q["net"]["all"]["ret"], t=q["net"]["all"]["t"], sharpe=q["net"]["all"]["sharpe"], ret_train=q["net"]["train"]["ret"], t_train=q["net"]["train"]["t"],
                              ret_test=q["net"]["test"]["ret"], t_test=q["net"]["test"]["t"], ret_zero_cost=q["zero"]["all"]["ret"], t_zero_cost=q["zero"]["all"]["t"])
    W, opens = _CACHE[(spec["id"], ())]
    w = W[W.index >= START]
    gross = w.abs().sum(axis=1)
    res["coverage"] = dict(opens=int(opens), days_in_market=float((gross > 0).mean()), avg_gross=float(gross.mean()), reselections=len(FORM_DAYS) if spec["kind"] != "ratio" else 0)
    first = tr.index[(tr > 0).values][0]
    pa = S.perf(r[r.index >= first])
    res["active"] = dict(start=str(first.date()), ret=pa["ret"], sharpe=pa["sharpe"], t=pa["t"], mdd=pa["mdd"], years=pa["years"])
    a, trn, te = st["all"], st["train"], st["test"]
    vt, vr = [v["t"] for v in var.values()], [v["ret"] for v in var.values()]
    same_sign = all(x > 0 for x in vr)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    stress_ok = all(stress[x]["ret"] > 0 for x in stress if x != "零成本")
    c = {"全样本 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE,
         "训练段和验证段都为正且 t ≥ 2": trn["ret"] > 0 and te["ret"] > 0 and trn["t"] >= 2.0 and te["t"] >= 2.0,
         "对市场回归后的超额 t ≥ 2": a["t_alpha"] >= 2.0,
         "邻近变体全部为正且三分之二 t ≥ 1.5": same_sign and two_thirds,
         "压力测试后仍为正": stress_ok}
    if all(c.values()):
        verdict = "通过"
    elif a["t"] >= 2.0 and trn["ret"] > 0 and te["ret"] > 0 and a["t_alpha"] >= 2.0 and stress_ok and same_sign:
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
