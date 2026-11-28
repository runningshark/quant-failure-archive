# -*- coding: utf-8 -*-
"""
第二十二轮（TradingView 社区热门脚本）的检验：数据、币池、每条规则的收益、Reality Check、判定。
规则、统计量和通过标准来自《事先登记_第二十二轮.md》，这里只是照着实现（和第二十一轮的 specs21.py 相同，只换了规则和累计检验数）。
登记了两组：A · BTC（币安 BTCUSDT 现货日线）和 B · 每季度 10 个币（U 本位永续合约日线，资金费照算）。
"""
import json
import math
import os

import numpy as np
import pandas as pd

import zoo

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
SPLIT = pd.Timestamp("2024-01-01")              # 这一天之前是训练段，之后是验证段
COST = 0.0010                                   # 单边成本
END = os.environ.get("R22_END") or None         # 自检未来函数时用：只读到这一天为止的数据
LAST = pd.Timestamp("2026-10-31")
START = {"A": "2018-09-01", "B": "2020-04-01"}
NAME = {"A": "BTC", "B": "每季度 10 个币（永续合约）"}
N_CUM = 116
P_PASS, P_WATCH = 0.025 / N_CUM, 0.05           # 0.025 ÷ 累计 116 个检验（和第四轮以后的单边门槛一致）
NBOOT, BLOCK, SEED = 10000, 10, 20261128
N_POOL = 10


def _ff(x):
    """短暂缺数（3 天以内）沿用前一天的值；更长的断档当作没有数据（和第三轮相同）。"""
    f = x.ffill(limit=3)
    return f.where(x.bfill().notna())


def load_a():
    d = pd.read_csv(os.path.join(DATA, "btc_spot_ohlcv.csv"), index_col=0, parse_dates=True)
    if END is not None:
        d = d.loc[:END]
    assert ((d.index[1:] - d.index[:-1]) == pd.Timedelta(days=1)).all()
    f = {k: d[[k]].rename(columns={k: "BTCUSDT"}).astype(float) for k in ("open", "high", "low", "close", "qvol")}
    return f


def load_b():
    f = {}
    for k in ("open", "high", "low", "close", "qvol"):
        x = pd.read_csv(os.path.join(DATA, "perp_%s.csv.gz" % k), index_col=0, parse_dates=True).astype(float)
        if END is not None:
            x = x.loc[:END]
        f[k] = _ff(x)
    fund = pd.read_csv(os.path.join(DATA, "funding_daily.csv"), index_col=0, parse_dates=True).reindex(index=f["close"].index, columns=f["close"].columns).fillna(0.0)
    U = json.load(open(os.path.join(DATA, "universe.json")))
    q = [d.to_period("Q").start_time.strftime("%Y-%m-%d") for d in f["close"].index]
    mem = np.array([[s in set(U.get(k, ())) for s in f["close"].columns] for k in q])
    return f, fund, mem


def _gross(pos, R, F=None, U=None, n_pool=1):
    """仓位 pos（日期 × 币，0/1）→ 每天的毛收益、换手、平均仓位、晚一天执行的毛收益。U：每天在不在币池。"""
    W = pos.astype(float)
    if U is not None:
        W = W * U
    W = W / n_pool
    T = len(W)
    RF = R - (F if F is not None else 0.0)
    g, d, t = np.zeros(T), np.zeros(T), np.zeros(T)
    g[1:] = (W[:-1] * RF[1:]).sum(axis=1)
    d[2:] = (W[:-2] * RF[2:]).sum(axis=1)
    t[1:] = np.abs(np.diff(W, axis=0, prepend=np.zeros((1, W.shape[1])))).sum(axis=1)[:-1]
    ex = np.concatenate([[0.0], W[:-1].sum(axis=1)])
    return g, t, ex, d


def build(shift=0):
    """把全部规则在 A、B 两组上都算一遍。返回毛收益、换手（日期 × 规则）、基准、规则名和类别。"""
    out = dict(G={}, G1={}, TO={}, EX={}, IDX={}, bench={})
    fa = load_a()
    ca = fa["close"]
    Ra = np.nan_to_num((ca / ca.shift(1) - 1).values)
    fb, fund, mem = load_b()
    cb = fb["close"]
    Rb = np.nan_to_num((cb / cb.shift(1) - 1).values)
    Fb = fund.values
    if shift:
        Ra, Rb = np.roll(Ra, shift, axis=0), np.roll(Rb, shift, axis=0)
    fams, names = [], []
    for key, f, R, F, U, npool in (("A", fa, Ra, None, None, 1), ("B", fb, Rb, Fb, mem, N_POOL)):
        g, to, ex, g1 = [], [], [], []
        nm, fm = [], []
        for fam, name, pos in zoo.rules(f["open"], f["close"], f["high"], f["low"], f["qvol"]):
            a, b_, c, d = _gross(pos, R, F, U, npool)
            g.append(a)
            to.append(b_)
            ex.append(c)
            g1.append(d)
            nm.append(name)
            fm.append(fam)
        if key == "A":
            fams, names = fm, nm
        else:
            assert nm == names
        out["G"][key], out["TO"][key], out["EX"][key], out["G1"][key] = (np.column_stack(v) for v in (g, to, ex, g1))
        out["IDX"][key] = f["close"].index
    out["bench"]["A"] = dict(BTC=Ra[:, 0].copy())
    jb = list(cb.columns).index("BTCUSDT")
    ew = np.zeros(len(Rb))
    ew[1:] = ((mem[:-1] / float(N_POOL)) * Rb[1:]).sum(axis=1)
    out["bench"]["B"] = dict(BTC=Rb[:, jb].copy(), EW=ew)
    out["fams"], out["names"] = np.array(fams), np.array(names)
    return out


FACTORS = {"A": ("BTC",), "B": ("BTC", "EW")}


def nw_cols(e):
    """每一列的长期标准差（Newey-West，滞后 10 天）。e 已经减掉均值。"""
    T = len(e)
    s = (e * e).sum(axis=0) / T
    for k in range(1, 11):
        s += 2.0 * (1.0 - k / 11.0) * (e[k:] * e[:-k]).sum(axis=0) / T
    return np.sqrt(np.maximum(s, 0.0))


def alpha_t(Y, X):
    """每条规则的日净收益对基准回归。返回 (去掉基准后的序列 f, 超额日均, 长期标准差, t)。"""
    A = np.column_stack([np.ones(len(X)), X])
    beta = np.linalg.lstsq(A, Y, rcond=None)[0]
    f = Y - A[:, 1:] @ beta[1:]
    m = f.mean(axis=0)
    om = nw_cols(f - m)
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(om > 0, math.sqrt(len(Y)) * m / om, np.nan)
    return f, m, om, t


def boot_means(F, nboot=NBOOT, block=BLOCK, seed=SEED):
    """平稳自助法：整块整块地重抽日期（块长服从几何分布，首尾相接），返回每次重抽后各列的均值。所有列用同一组日期。
    做法：先数出每次重抽里每一天被抽中几次，再和 F 做一次矩阵乘法。"""
    T, K = F.shape
    rng = np.random.default_rng(seed)
    out = np.empty((nboot, K))
    m = int(T / block * 2) + 50
    for b0 in range(0, nboot, 250):
        nb = min(250, nboot - b0)
        d = np.zeros((nb, 2 * T + 1))
        for i in range(nb):
            lens = np.minimum(rng.geometric(1.0 / block, size=m), T)
            cum = np.cumsum(lens)
            n = int(np.searchsorted(cum, T)) + 1
            lens = lens[:n].copy()
            lens[-1] -= cum[n - 1] - T
            st = rng.integers(0, T, size=n)
            np.add.at(d[i], st, 1.0)
            np.add.at(d[i], st + lens, -1.0)
        cnt = np.cumsum(d, axis=1)[:, :2 * T]
        out[b0:b0 + nb] = ((cnt[:, :T] + cnt[:, T:]) @ F) / T
    return out


def sharpe(x):
    sd = x.std(axis=0)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(sd > 0, x.mean(axis=0) / sd * math.sqrt(365), np.nan)


def spearman(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    ra, rb = pd.Series(a[ok]).rank().values, pd.Series(b[ok]).rank().values
    return float(np.corrcoef(ra, rb)[0, 1])


def analyze(D, key, cost_mult=1.0, block=BLOCK, nboot=NBOOT, detail=True, delay=False):
    IDX = D["IDX"][key]
    i0 = IDX.searchsorted(pd.Timestamp(START[key]))
    i1 = IDX.searchsorted(LAST, side="right")
    isp = IDX.searchsorted(SPLIT)
    Y = (D["G1" if delay else "G"][key] - COST * cost_mult * D["TO"][key])[i0:i1]
    X = np.column_stack([D["bench"][key][f] for f in FACTORS[key]])[i0:i1]
    traded = D["TO"][key][i0:i1].sum(axis=0) > 0
    T = len(Y)
    f, m, om, t = alpha_t(Y, X)
    t = np.where(traded, t, np.nan)
    bm = boot_means(f, nboot=nboot, block=block)
    with np.errstate(divide="ignore", invalid="ignore"):
        Z = math.sqrt(T) * (bm - m) / om                # 每次重抽、每条规则“去掉真实均值后”的 t
    Z[:, ~np.isfinite(t)] = -np.inf
    vmax = float(np.nanmax(t))
    best = int(np.nanargmax(t))
    res = dict(key=key, name=NAME[key], start=str(IDX[i0].date()), end=str(IDX[i1 - 1].date()), days=int(T), rules=int(len(t)), rules_used=int(np.isfinite(t).sum()),
               max_t=vmax, best=str(D["names"][best]), best_family=str(D["fams"][best]), rc_p=float((Z.max(axis=1) >= vmax).mean()),
               crit95=float(np.quantile(Z.max(axis=1), 0.95)), share_pos=float(np.nanmean(t > 0)), share_t2=float(np.nanmean(t > 2)), median_t=float(np.nanmedian(t)))
    if not detail:
        return res
    # 训练段、验证段各自回归
    k = isp - i0
    _, m1, _, t1 = alpha_t(Y[:k], X[:k])
    _, m2, _, t2 = alpha_t(Y[k:], X[k:])
    t1, t2 = np.where(traded, t1, np.nan), np.where(traded, t2, np.nan)
    bt = int(np.nanargmax(t1))
    top = np.argsort(-np.nan_to_num(t1, nan=-9e9))[: max(1, int(round(0.10 * np.isfinite(t1).sum())))]
    _, mp, _, tp = alpha_t(Y[k:][:, top].mean(axis=1, keepdims=True), X[k:])
    res.update(train_best=dict(name=str(D["names"][bt]), family=str(D["fams"][bt]), t_train=float(t1[bt]), alpha_test=float(m2[bt] * 365), t_test=float(t2[bt])),
               top_decile=dict(n=int(len(top)), alpha_test=float(mp[0] * 365), t_test=float(tp[0])),
               spearman=spearman(t1, t2), share_pos_test=float(np.nanmean(t2 > 0)))
    # 每一类
    fam = []
    for name in pd.unique(D["fams"]):
        c = (D["fams"] == name) & np.isfinite(t)
        if not c.any():
            continue
        j = int(np.where(c)[0][np.argmax(t[c])])
        fam.append(dict(family=str(name), n=int(c.sum()), share_pos=float((t[c] > 0).mean()), median_t=float(np.median(t[c])), best=str(D["names"][j]), best_t=float(t[j]),
                        p_family=float((Z[:, c].max(axis=1) >= t[j]).mean()), median_t_train=float(np.nanmedian(t1[c])), median_t_test=float(np.nanmedian(t2[c])),
                        exposure=float(D["EX"][key][i0:i1][:, c].mean()), turnover=float(D["TO"][key][i0:i1][:, c].sum(axis=0).mean() / (T / 365.0))))
    res["families"] = fam
    # 排在前面的规则
    sh = sharpe(Y)
    order = np.argsort(-np.nan_to_num(t, nan=-9e9))[:10]
    res["top10"] = [dict(name=str(D["names"][j]), family=str(D["fams"][j]), t=float(t[j]), alpha=float(m[j] * 365), sharpe=float(sh[j]),
                         t_train=float(t1[j]), t_test=float(t2[j])) for j in order]
    # 和“一直持有”比夏普
    bh = X[:, -1] if key == "B" else X[:, 0]
    eq = np.cumprod(1 + bh)
    js = int(np.nanargmax(np.where(traded, sh, np.nan)))
    eqs = np.cumprod(1 + Y[:, js])
    res["hold"] = dict(sharpe=float(sharpe(bh[:, None])[0]), ret=float(bh.mean() * 365), mdd=float((eq / np.maximum.accumulate(eq) - 1).min()))
    res["best_sharpe"] = dict(name=str(D["names"][js]), sharpe=float(sh[js]), ret=float(Y[:, js].mean() * 365), mdd=float((eqs / np.maximum.accumulate(eqs) - 1).min()),
                              t_alpha=float(t[js]), share_beating_hold=float(np.nanmean(np.where(traded, sh, np.nan) > res["hold"]["sharpe"])))
    return res


def rule_table(D, key):
    """每条规则一行：全区间、训练段、验证段的超额 t，年化超额，夏普，平均仓位，年换手。"""
    IDX = D["IDX"][key]
    i0, i1, isp = IDX.searchsorted(pd.Timestamp(START[key])), IDX.searchsorted(LAST, side="right"), IDX.searchsorted(SPLIT)
    Y = (D["G"][key] - COST * D["TO"][key])[i0:i1]
    X = np.column_stack([D["bench"][key][f] for f in FACTORS[key]])[i0:i1]
    k = isp - i0
    _, m, _, t = alpha_t(Y, X)
    t1, t2 = alpha_t(Y[:k], X[:k])[3], alpha_t(Y[k:], X[k:])[3]
    return pd.DataFrame(dict(family=D["fams"], rule=D["names"], t=t, alpha_ann=m * 365, t_train=t1, t_test=t2, sharpe=sharpe(Y), ret_ann=Y.mean(axis=0) * 365,
                             exposure=D["EX"][key][i0:i1].mean(axis=0), turnover_per_year=D["TO"][key][i0:i1].sum(axis=0) / (len(Y) / 365.0)))


def evaluate(D, key):
    """主检验 + 压力和敏感性 + 判定。"""
    res = analyze(D, key)
    res["cost2"] = analyze(D, key, cost_mult=2.0, detail=False)
    res["cost0"] = analyze(D, key, cost_mult=0.0, detail=False)
    res["block5"] = analyze(D, key, block=5, detail=False)["rc_p"]
    res["block20"] = analyze(D, key, block=20, detail=False)["rc_p"]
    res["delay1"] = analyze(D, key, delay=True, detail=False)
    tb = res["train_best"]
    c = {"Reality Check 的 p < %.5f" % P_PASS: res["rc_p"] < P_PASS,
         "训练段选出的最好规则，验证段超额 t ≥ 2": tb["t_test"] >= 2.0,
         "成本翻倍后 p < 0.05": res["cost2"]["rc_p"] < P_WATCH}
    if all(c.values()):
        verdict = "通过"
    elif res["rc_p"] < P_WATCH and tb["alpha_test"] > 0:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, verdict=verdict)
    return res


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


def bench_with_funding(D):
    """登记第 6 节：B 组的两个基准也扣资金费（不用来判定）。"""
    fb, fund, mem = load_b()
    cb = fb["close"]
    Rb = np.nan_to_num((cb / cb.shift(1) - 1).values)
    Fb = fund.values
    jb = list(cb.columns).index("BTCUSDT")
    btc, ew = np.zeros(len(Rb)), np.zeros(len(Rb))
    btc[1:] = (Rb - Fb)[1:, jb]
    ew[1:] = ((mem[:-1] / float(N_POOL)) * (Rb - Fb)[1:]).sum(axis=1)
    return dict(D, bench=dict(D["bench"], B=dict(BTC=btc, EW=ew)))
