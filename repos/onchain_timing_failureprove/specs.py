# -*- coding: utf-8 -*-
"""
第九轮（链上指标择时）登记的 6 个候选里，判定为失败的 5 个：定义、回测、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第九轮.md》，这里只是照着实现，不做任何调参。
第 6 个候选（稳定币供应增长）没有被判为失败，不在失败档案里，这里没有它的代码和结果。
"""
import math
import os

import numpy as np
import pandas as pd

import engine as G

HURDLE = 3.3                                    # 累计 45 个主检验，Bonferroni 校正 3.26，取 3.3
P_PASS, P_WATCH = 0.001, 0.05                   # 平移检验的门槛
SPLIT = pd.Timestamp("2020-01-01")
END = os.environ.get("R9_END") or None          # 自检未来函数时用：只读到这一天为止的数据
B = G.load(END)
IDX = B.index
PRICE = B["PriceUSD"]
RET = PRICE / PRICE.shift(1) - 1
DATA_END = IDX[-1]

SPECS = [
    dict(no=49, id="O1", name="MVRV 估值择时", kind="mvrv", start="2012-01-01"),
    dict(no=50, id="O2", name="交易所余额下降", kind="exbal", start="2012-01-01"),
    dict(no=51, id="O3", name="活跃地址上升", kind="addr", start="2012-01-01"),
    dict(no=52, id="O4", name="哈希率带", kind="hash", start="2012-01-01"),
    dict(no=53, id="O5", name="Puell 倍数", kind="puell", start="2012-01-01"),
]
BY_ID = {s["id"]: s for s in SPECS}


# ---------- 每个指标各自“当天该不该满仓”（只用到当天为止的指标；什么时候能用在 position() 里统一处理）----------
def _band(x, top, bottom):
    """状态机：开始时满仓；x 升到 top 以上空仓；空仓期间 x 跌到 bottom 以下重新满仓。x 缺数据的日子保持原状。"""
    out, state = np.zeros(len(x)), 1.0
    for i, v in enumerate(x.values):
        if v == v:
            if state == 1.0 and v > top:
                state = 0.0
            elif state == 0.0 and v < bottom:
                state = 1.0
        out[i] = state
    return pd.Series(out, index=x.index)


def sig_mvrv(top=3.5, bottom=1.0):
    return _band(B["CapMVRVCur"], top, bottom)


def sig_exbal(k=30, mode="bal"):
    if mode == "flow":                                                     # 过去 k 天流入减流出为负
        return ((B["FlowInExNtv"] - B["FlowOutExNtv"]).rolling(k, min_periods=k).sum() < 0).astype(float)
    x = B["SplyExNtv"] / B["SplyCur"] if mode == "ratio" else B["SplyExNtv"]
    return (x < x.shift(k)).astype(float)


def sig_addr(fast=30, slow=365, col="AdrActCnt"):
    x = B[col]
    return (x.rolling(fast, min_periods=fast).mean() > x.rolling(slow, min_periods=slow).mean()).astype(float)


def sig_hash(fast=30, slow=60, confirm=False):
    h = B["HashRate"]
    up = (h.rolling(fast, min_periods=fast).mean() >= h.rolling(slow, min_periods=slow).mean())
    if not confirm:
        return up.astype(float)
    okp = (PRICE.rolling(10, min_periods=10).mean() > PRICE.rolling(20, min_periods=20).mean()).values      # 原版的价格确认
    out, state = np.zeros(len(h)), 1.0
    for i, u in enumerate(up.values):
        if not u:
            state = 0.0
        elif state == 0.0 and okp[i]:
            state = 1.0
        out[i] = state
    return pd.Series(out, index=h.index)


def sig_puell(top=4.0, bottom=0.5):
    iss = B["IssTotUSD"]
    return _band(iss / iss.rolling(365, min_periods=365).mean(), top, bottom)


SIG = dict(mvrv=sig_mvrv, exbal=sig_exbal, addr=sig_addr, hash=sig_hash, puell=sig_puell)


def position(spec, lag=0, **o):
    """第 t 天收盘时决定的仓位：只用到第 t−1−lag 天为止的指标。"""
    return SIG[spec["kind"]](**o).shift(1 + lag).fillna(0.0)


def run(spec, cost_mult=1.0, lag=0, **o):
    """返回 (每天净收益, 仓位, 同期 BTC 的涨跌)，都从这个候选的起始日开始。"""
    pos = position(spec, lag=lag, **o)
    net = G.net_returns(pos, RET, cost=G.COST * cost_mult)
    m = IDX >= pd.Timestamp(spec["start"])
    return net[m], pos[m], RET[m]


def n_switch(pos_full, start, lo=None, hi=None):
    """进出次数：从起始日算起仓位变了多少次（起始日当天相对前一天的变化也算，因为那一次同样付了成本）。"""
    chg = pos_full.diff().abs() > 0
    m = chg.index >= pd.Timestamp(start)
    if lo is not None:
        m &= chg.index >= lo
    if hi is not None:
        m &= chg.index < hi
    return int(chg[m].sum())


def in_out(spec, lo=None):
    """持有的日子和空仓的日子，BTC 自己的表现各是什么样（年化平均涨幅、年化波动、天数占比）。只是描述，不参与判定。lo：只看这一天以后。"""
    held = position(spec).shift(1).fillna(0.0)
    m = IDX >= max(pd.Timestamp(spec["start"]), lo or pd.Timestamp(spec["start"]))
    held, r = held[m], RET[m]
    out = {}
    for key, mm in (("in", held == 1.0), ("out", held == 0.0)):
        x = r[mm]
        out[key] = dict(share=float(mm.mean()), ret=float(x.mean() * 365) if len(x) > 1 else None, vol=float(x.std() * math.sqrt(365)) if len(x) > 1 else None,
                        total=float((1 + x).prod() - 1) if len(x) else 0.0)
    return out


def variants(spec):
    k = spec["kind"]
    if k == "mvrv":
        return [("顶部线 3.0", dict(top=3.0)), ("顶部线 4.0", dict(top=4.0)), ("底部线 1.2", dict(bottom=1.2)), ("底部线 0.8", dict(bottom=0.8))]
    if k == "exbal":
        return [("和 7 天前比", dict(k=7)), ("和 90 天前比", dict(k=90)), ("改用净流量", dict(mode="flow")), ("改用余额占流通量的比例", dict(mode="ratio"))]
    if k == "addr":
        return [("30 日对 180 日", dict(slow=180)), ("90 日对 365 日", dict(fast=90)), ("14 日对 365 日", dict(fast=14)), ("换成交易笔数", dict(col="TxCnt"))]
    if k == "hash":
        return [("30 日对 90 日", dict(slow=90)), ("60 日对 120 日", dict(fast=60, slow=120)), ("20 日对 60 日", dict(fast=20)), ("加上价格确认", dict(confirm=True))]
    if k == "puell":
        return [("顶部线 3", dict(top=3.0)), ("顶部线 5", dict(top=5.0)), ("底部线 0.6", dict(bottom=0.6)), ("底部线 0.4", dict(bottom=0.4))]
    raise ValueError(k)


# ---------- 统计 ----------
def timing(net, r):
    """
    择时超额：年化、t、贝塔。
    这一段里仓位一次都没变过的时候（一直满仓或一直空仓），净收益和持有完全成比例，没有做过任何择时：超额记 0，t 记为缺失。
    """
    nv, rv = net.values.astype(float), r.values.astype(float)
    b = np.cov(nv, rv, bias=True)[0, 1] / rv.var()
    if (nv - nv.mean() - b * (rv - rv.mean())).std() < 1e-12:
        return dict(alpha=0.0, t=float("nan"), beta=float(b))
    a, beta, t = G.ols_alpha(net, r)
    return dict(alpha=a * 365, t=t, beta=beta)


def stat(net, r):
    out = {}
    for key, m in (("all", slice(None)), ("train", net.index < SPLIT), ("test", net.index >= SPLIT)):
        n_, r_ = net[m], r[m]
        p = G.perf(n_)
        p.update(timing(n_, r_))
        h = G.perf(r_)
        p.update(hold_ret=h["ret"], hold_sharpe=h["sharpe"], hold_mdd=h["mdd"], hold_cagr=h["cagr"], hold_total=h["total"])
        out[key] = p
    return out


def trips(spec, pos):
    """每一次空仓：哪天离场、哪天回场、离场价和回场价（回场价比离场价低，这一次躲对了）。"""
    out, d0 = [], None
    v = pos.values
    for i in range(1, len(v)):
        if v[i - 1] == 1.0 and v[i] == 0.0:
            d0 = i
        elif v[i - 1] == 0.0 and v[i] == 1.0 and d0 is not None:
            out.append(dict(out=str(pos.index[d0].date()), back=str(pos.index[i].date()), p_out=float(PRICE[pos.index[d0]]), p_back=float(PRICE[pos.index[i]])))
            d0 = None
    if d0 is not None:
        out.append(dict(out=str(pos.index[d0].date()), back=None, p_out=float(PRICE[pos.index[d0]]), p_back=float(PRICE.iloc[-1])))
    return out


def forward_stats(days, ks=(90, 180, 365), lo=None):
    """在这些日子之后买入（指标晚一天才知道，所以是再下一天的收盘价），持有 k 天的涨幅：个数、中位数、上涨的比例。"""
    P = PRICE.values
    out = {}
    for k in ks:
        v = [P[i + 2 + k] / P[i + 2] - 1.0 for i in days if i + 2 + k < len(P) and (lo is None or IDX[i] >= lo)]
        out[str(k)] = dict(n=len(v), median=float(np.median(v)) if v else None, up=float(np.mean([x > 0 for x in v])) if v else None)
    return out


def extras(spec):
    """
    只是描述、不参与判定的东西。
    mvrv：原文的顶部线 3.7（登记时写的是 3.5）和顶部线从 3.0 到 4.2 的结果；每轮牛市里 MVRV 的最高值。
    puell：每轮牛市里 Puell 倍数的最高值。
    hash：把哈希率带当“买点”看——均线收复（以及再加上价格确认）之后的涨幅，和任意一天买、和只看价格均线金叉相比。
    """
    k, out = spec["kind"], {}
    i0 = int(np.searchsorted(IDX.values, np.datetime64(spec["start"])))
    years = ("2013", "2017", "2021", "2024", "2025")
    if k == "mvrv":
        x = B["CapMVRVCur"]
        net, pos, r = run(spec, top=3.7)
        st = stat(net, r)
        a = st["all"]
        out["orig"] = dict(top=3.7, alpha=a["alpha"], t=a["t"], alpha_train=st["train"]["alpha"], t_train=st["train"]["t"], alpha_test=st["test"]["alpha"], t_test=st["test"]["t"],
                           p=G.shift_test(pos, r)[0], total=a["total"], cagr=a["cagr"], sharpe=a["sharpe"], mdd=a["mdd"], trips=trips(spec, pos))
        sweep = []
        for j in range(13):
            top = round(3.0 + 0.1 * j, 1)
            n2, p2, r2 = run(spec, top=top)
            t2 = timing(n2, r2)
            sweep.append(dict(top=top, alpha=t2["alpha"], t=t2["t"], outs=[z["out"] for z in trips(spec, p2)]))
        out["sweep"] = sweep
        out["peaks"] = {y: float(x[y].max()) for y in years if x[y].notna().any()}
        out["last_above"] = str(x[x > 3.5].index[-1].date())
    elif k == "puell":
        iss = B["IssTotUSD"]
        x = iss / iss.rolling(365, min_periods=365).mean()
        out["peaks"] = {y: float(x[y].max()) for y in years if x[y].notna().any()}
        out["lows"] = {y: float(x[y].min()) for y in ("2015", "2018", "2021", "2022", "2024") if x[y].notna().any()}
        out["last_above"] = str(x[x > 4.0].index[-1].date())
    elif k == "hash":
        h = B["HashRate"]
        f, sl = h.rolling(30, min_periods=30).mean(), h.rolling(60, min_periods=60).mean()
        up, ok = (f >= sl).values, sl.notna().values
        okp = (PRICE.rolling(10, min_periods=10).mean() > PRICE.rolling(20, min_periods=20).mean()).values
        rec = [i for i in range(max(i0, 1), len(IDX)) if ok[i] and ok[i - 1] and up[i] and not up[i - 1]]      # 30 日线收复 60 日线的那一天
        conf = set()
        for i in rec:                                                                                            # 收复之后，等到价格 10 日线在 20 日线之上
            j = i
            while j < len(IDX) and up[j] and not okp[j]:
                j += 1
            if j < len(IDX) and up[j]:
                conf.add(j)
        conf = sorted(conf)
        cross = [i for i in range(max(i0, 21), len(IDX)) if okp[i] and not okp[i - 1]]                           # 对照：只看价格均线金叉
        anyday = list(range(i0, len(IDX)))
        lo = SPLIT
        out["events"] = dict(n_rec=len(rec), n_rec_test=sum(1 for i in rec if IDX[i] >= lo), n_conf=len(conf), n_conf_test=sum(1 for i in conf if IDX[i] >= lo),
                             rec=forward_stats(rec), conf=forward_stats(conf), cross=forward_stats(cross), anyday=forward_stats(anyday),
                             rec_test=forward_stats(rec, lo=lo), conf_test=forward_stats(conf, lo=lo), cross_test=forward_stats(cross, lo=lo), anyday_test=forward_stats(anyday, lo=lo))
    return out


def evaluate(spec):
    net, pos, r = run(spec)
    st = stat(net, r)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], start=str(net.index[0].date()), end=str(net.index[-1].date()), stats=st,
               in_market=float(pos.mean()), switches=n_switch(position(spec), spec["start"]), total=float((1 + net).prod() - 1), hold_total=float((1 + r).prod() - 1))
    p, n_shift = G.shift_test(pos, r)
    res["shift"] = dict(p=p, n=n_shift)
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("指标再晚两天", dict(lag=2)), ("零成本", dict(cost_mult=0.0))):
        n2, _, r2 = run(spec, **kw)
        s2 = timing(n2, r2)
        stress[label] = dict(alpha=s2["alpha"], t=s2["t"])
    var = {}
    for label, kw in variants(spec):
        n2, p2, r2 = run(spec, **kw)
        s2 = timing(n2, r2)
        var[label] = dict(alpha=s2["alpha"], t=s2["t"], in_market=float(p2.mean()), switches=n_switch(position(spec, **kw), spec["start"]))
    res.update(stress=stress, variants=var)
    res["in_out"], res["in_out_test"] = in_out(spec), in_out(spec, lo=SPLIT)
    res["other"] = extras(spec)
    m23 = net.index >= pd.Timestamp("2023-01-01")                      # 最近三年多，单独列出来（描述）
    t23 = timing(net[m23], r[m23])
    res["recent"] = dict(since="2023-01-01", total=float((1 + net[m23]).prod() - 1), hold_total=float((1 + r[m23]).prod() - 1), alpha=t23["alpha"], t=t23["t"], in_market=float(pos[m23].mean()))
    tr = trips(spec, pos)
    good = sum(1 for x in tr if x["p_back"] < x["p_out"])
    res["trips"] = dict(n=len(tr), good=good, list=tr if len(tr) <= 12 else [])
    a, trn, te = st["all"], st["train"], st["test"]
    vt, va = [v["t"] for v in var.values()], [v["alpha"] for v in var.values()]
    same_sign = all(x > 0 for x in va)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    stress_ok = all(stress[x]["alpha"] > 0 for x in stress if x != "零成本")
    both_pos = trn["alpha"] > 0 and te["alpha"] > 0
    c = {"全样本择时超额的 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE,
         "训练段和验证段的择时超额都为正且 t ≥ 2": bool(both_pos and trn["t"] >= 2.0 and te["t"] >= 2.0),
         "平移检验 p ≤ %.3f" % P_PASS: p <= P_PASS,
         "邻近变体全部为正且三分之二 t ≥ 1.5": same_sign and two_thirds,
         "压力测试后仍为正": stress_ok}
    if all(c.values()):
        verdict = "通过"
    elif a["t"] >= 2.0 and both_pos and p <= P_WATCH and same_sign and stress_ok:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, verdict=verdict, key=dict(t_all=a["t"], t_train=trn["t"], t_test=te["t"], alpha_train=trn["alpha"], alpha_test=te["alpha"],
                                                    in_train=float(pos[pos.index < SPLIT].mean()), in_test=float(pos[pos.index >= SPLIT].mean()),
                                                    sw_train=n_switch(position(spec), spec["start"], hi=SPLIT), sw_test=n_switch(position(spec), spec["start"], lo=SPLIT)))
    yr = {}
    for y in sorted(set(net.index.year)):
        m = net.index.year == y
        if m.sum() > 20:
            yr[int(y)] = dict(ret=float((1 + net[m]).prod() - 1), hold=float((1 + r[m]).prod() - 1), in_market=float(pos[m].mean()))
    res["yearly"] = yr
    return res, net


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
