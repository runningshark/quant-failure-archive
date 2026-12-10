# -*- coding: utf-8 -*-
"""
本档案的 5 个失败条目（第二轮事先登记的 5 个候选，全部失败）：定义、回测、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第二轮.md》，这里只是照着实现，不做任何调参。
"""
import json
import math
import os

import numpy as np
import pandas as pd

import study as S

HURDLE = 3.1                                   # 累计 19 个主检验，Bonferroni 校正 3.01，取 3.1
START_N, START_P = "2020-07-01", "2020-10-01"
MIN_QV = 10e6                                  # 空头一侧的成交额门槛（美元）
CAP = 0.05                                     # 每个新币最多占 5%
EXCL = set("1000LUNCUSDT LUNA2USDT BEAMXUSDT POLUSDT RENDERUSDT SUSDT AUSDT GUSDT KAIAUSDT COMBOUSDT DUSDT SKYUSDT 1000XECUSDT "
           "LEVERUSDT HIFIUSDT BSVUSDT VICUSDT USTCUSDT".split())
NOT_COIN = {"DOTECOUSDT"}                      # 指数合约（波卡生态指数），早已下架，接口里查不到类型，按登记的第 1 节排除

END = os.environ.get("R2_END") or None        # 自检未来函数时用：只读到这一天为止的数据
P = S.load(end=END)
IDX, COLS = P.close.index, P.close.columns
BTC = P.ret["BTCUSDT"]
DATA_END = IDX[-1]


def _rd(name, **kw):
    return pd.read_csv(os.path.join(S.DATA, name), index_col=0, parse_dates=True, **kw)


# ---------- 老币：合约价格（没有的用现货），第一轮的做法 ----------
_pc = _rd("perp_close.csv.gz").reindex(index=IDX, columns=COLS)
_rp = _pc / _pc.shift(1) - 1
RET_PERP = _rp.where(_rp.notna(), P.ret)

# ---------- 新币：全部 U 本位永续上线后 14 个月的日线、成交额、资金费 ----------
C2 = _rd("perp2_close.csv.gz").reindex(index=IDX)
Q2 = _rd("perp2_qvol.csv.gz").reindex(index=IDX)
F2 = _rd("perp2_funding.csv.gz").reindex(index=IDX, columns=C2.columns)
R2 = C2 / C2.shift(1) - 1
META2 = pd.read_csv(os.path.join(S.DATA, "perp2_meta.csv"), index_col=0, encoding="utf-8")
SPOT_ALL = pd.read_csv(os.path.join(S.DATA, "spot_meta.csv"), index_col=0, encoding="utf-8")      # 含被排除的现货，只用它的上线日
S2P = json.load(open(os.path.join(S.DATA, "spot2perp.json"), encoding="utf-8"))
P2S = {p: s for s, ps in S2P.items() for p in ps}


def spot_of(perp):
    """这个合约对应的币安现货代码（没有就返回 None）。"""
    if perp in P2S:
        return P2S[perp]
    base = perp[:-4]
    for pre in ("1000000", "1000", "1M"):
        if base.startswith(pre):
            base = base[len(pre):]
            break
    s = base + "USDT"
    return s if s in SPOT_ALL.index else None


def new_coin_table():
    """按《事先登记》第 3 节的四条定义，标出哪些合约算新币。"""
    rows = []
    for p in C2.columns:
        first = C2[p].first_valid_index()
        if first is None:
            continue
        sp = spot_of(p)
        sp_first = pd.Timestamp(SPOT_ALL.loc[sp, "first"]) if sp is not None else None
        old_spot = sp_first is not None and sp_first < first - pd.Timedelta(days=30)
        why = ""
        if p in NOT_COIN:
            why = "指数合约"
        elif first < pd.Timestamp("2020-01-01"):
            why = "2020 年以前上线"
        elif old_spot:
            why = "老币补上合约"
        elif p in EXCL:
            why = "改名或迁移"
        rows.append(dict(symbol=p, first=first, spot=sp or "", spot_first=sp_first, excluded=why))
    return pd.DataFrame(rows).set_index("symbol")


NEW = new_coin_table()
NEWCOINS = list(NEW.index[NEW.excluded == ""])
_first = NEW.loc[NEWCOINS, "first"]
AGE = pd.DataFrame((IDX.values[:, None] - _first.values[None, :]) / np.timedelta64(1, "D"), index=IDX, columns=NEWCOINS)
AGE = AGE.where(AGE >= 0)

# ---------- 持仓数据（metrics）：按现货代码对齐成 日期 × 币 ----------
_mw = pd.read_csv(os.path.join(S.DATA, "metrics_weekly.csv.gz"))
_mw = _mw[(_mw.n > 0) & ((_mw.date <= END) if END else True)].copy()
_mw["spot"] = _mw.symbol.map(P2S)
_mw = _mw.dropna(subset=["spot"]).sort_values("n").drop_duplicates(["spot", "date"], keep="last")
_mw["date"] = pd.to_datetime(_mw.date)


def _field(col):
    return _mw.pivot(index="date", columns="spot", values=col).reindex(index=IDX, columns=COLS)


ACCT, TOPP = _field("count_long_short_ratio"), _field("sum_toptrader_long_short_ratio")
OI, OIV = _field("sum_open_interest"), _field("sum_open_interest_value")
with np.errstate(invalid="ignore", divide="ignore"):
    SIG = {
        "acct": -ACCT,                              # 散户多空账户比低的做多、高的做空
        "acct_chg": -(ACCT - ACCT.shift(7)),
        "top": TOPP,                                # 大户持仓多空比高的做多、低的做空
        "top_chg": TOPP - TOPP.shift(7),
        "oi": -(OI / OI.shift(7) - 1),              # 持仓量增速低的做多、高的做空
        "oi_val": -(OIV / OIV.shift(7) - 1),
    }
SIG = {k: v.replace([np.inf, -np.inf], np.nan) for k, v in SIG.items()}
SIG["oi_rev"] = -SIG["oi"]                          # 只用于事后说明：把 P3 的方向反过来是什么结果（不是登记的候选）

SPECS = [
    dict(no=25, id="N1", name="新上线永续做空（上线第 7–90 天）", kind="new", lo=7, hi=90, liq="7d"),
    dict(no=26, id="N2", name="上线第 91–365 天做空", kind="new", lo=91, hi=365, liq="30d"),
    dict(no=27, id="P1", name="散户多空账户比（反向）", kind="pos", sig="acct", alt="acct_chg"),
    dict(no=28, id="P2", name="大户持仓多空比（跟随）", kind="pos", sig="top", alt="top_chg"),
    dict(no=29, id="P3", name="持仓量增速（反向）", kind="pos", sig="oi", alt="oi_val"),
]
BY_ID = {s["id"]: s for s in SPECS}


def xs_min(sig, N=30, n_leg=None, min_n=None, weighting="equal"):
    """和第一轮的横截面多空相同，多一个条件：当周有信号的币不足 min_n 个就空仓。"""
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


def new_eligible(lo, hi, liq, min_qv=MIN_QV):
    """每天哪些新币可以做空：币龄在窗口里、当天有价格、成交额够。"""
    q = Q2[NEWCOINS]
    med = q.rolling(7, min_periods=5).median() if liq == "7d" else q.rolling(30, min_periods=20).median().shift(1)
    return ((AGE >= lo) & (AGE <= hi) & C2[NEWCOINS].notna() & (med >= min_qv)).values


def new_weights(lo, hi, liq, min_qv=MIN_QV, hedge="basket", n_hedge=20):
    """空头：窗口里的新币，每个 −min(5%, 50% ÷ 个数)，不足 3 个空仓。多头：最活跃的 20 个老币等权（或只用 BTC），合计等于空头。
    返回两块仓位：新币（按合约代码）和老币（按现货代码）。"""
    E = new_eligible(lo, hi, liq, min_qv)
    n = E.sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        per = np.where(n >= 3, np.minimum(CAP, 0.5 / np.maximum(n, 1)), 0.0)
    Ws = -(E * per[:, None])
    tot = -Ws.sum(axis=1)
    Wl = np.zeros(P.close.shape)
    if hedge == "btc":
        Wl[:, COLS.get_loc("BTCUSDT")] = tot
    else:
        U = S.universe(P, n_hedge, True, min_hist=365).values
        cnt = U.sum(axis=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            Wl = np.where(cnt[:, None] > 0, U * (tot / np.maximum(cnt, 1))[:, None], 0.0)
        Ws = np.where(cnt[:, None] > 0, Ws, 0.0)          # 没有对冲篮子的日子不开仓
    return pd.DataFrame(Ws, index=IDX, columns=["N:" + c for c in NEWCOINS]), pd.DataFrame(Wl, index=IDX, columns=COLS)


_RN = R2[NEWCOINS].copy()
_RN.columns = ["N:" + c for c in NEWCOINS]
_FN = F2[NEWCOINS].copy()
_FN.columns = _RN.columns
R_ALL = pd.concat([_RN, RET_PERP], axis=1)
F_ALL = pd.concat([_FN, P.fund], axis=1)


def run(spec, cost_mult=1.0, delay=0, pen=0.0, perp_price=False, part="both", fund=True, **o):
    """返回 (每天净收益, 每次调仓的换手, 年化系数)。o 里是邻近变体要改的参数。
    part：只算一侧（"short" / "long"），拆开看收益来源时用。fund=False：不计资金费。"""
    cost = S.COST * cost_mult
    if spec["kind"] == "pos":
        N = o.get("N", 30)
        W = xs_min(SIG[o.get("sig", spec["sig"])], N=N, n_leg=o.get("n_leg"), weighting=o.get("weighting", "equal"))
        if part == "long":
            W = W.clip(lower=0.0)
        elif part == "short":
            W = W.clip(upper=0.0)
        r, tr = S.simulate(W, RET_PERP if perp_price else P.ret, F=P.fund if fund else None, cost=cost, rebal=P.weekly, delay=delay,
                           pen=P.pen, pen_size=pen, start=START_P)
        return r, tr, 365
    Ws, Wl = new_weights(o.get("lo", spec["lo"]), o.get("hi", spec["hi"]), spec["liq"], o.get("min_qv", MIN_QV), o.get("hedge", "basket"))
    if part == "short":
        Wl = Wl * 0.0
    elif part == "long":
        Ws = Ws * 0.0
    W = pd.concat([Ws, Wl], axis=1)
    r, tr = S.simulate(W, R_ALL, F=F_ALL if fund else None, cost=cost, rebal=P.weekly, delay=delay, start=START_N)
    return r, tr, 365


def variants(spec):
    if spec["kind"] == "pos":
        return [("池子 20 个", dict(N=20)), ("每边 6 个", dict(n_leg=6)), ("按波动率倒数加权", dict(weighting="invvol")),
                ("信号换一种算法", dict(sig=spec["alt"]))]
    if spec["id"] == "N1":
        w = [("窗口 7–60 天", dict(hi=60)), ("窗口 7–120 天", dict(hi=120))]
    else:
        w = [("窗口 91–180 天", dict(hi=180)), ("窗口 181–365 天", dict(lo=181))]
    return w + [("成交额门槛 500 万", dict(min_qv=5e6)), ("成交额门槛 2000 万", dict(min_qv=20e6)), ("只用 BTC 对冲", dict(hedge="btc"))]


# ---------- 统计和判定 ----------
_U30 = S.universe(P, 30, True).shift(1)
EW30 = P.ret.where(_U30.fillna(False).astype(bool)).mean(axis=1)          # 第一轮币池 30 币等权篮子（用前一天的成员）


def alpha2(y, X, lags=10):
    """y 对若干个因子回归，返回 (alpha 日均, alpha 的 t 值)，标准误用 Newey-West。"""
    d = pd.concat([pd.Series(y)] + [pd.Series(x) for x in X], axis=1).dropna()
    if len(d) < 60:
        return float("nan"), float("nan")
    yv = d.iloc[:, 0].values
    A = np.column_stack([np.ones(len(d))] + [d.iloc[:, j + 1].values for j in range(len(X))])
    b = np.linalg.lstsq(A, yv, rcond=None)[0]
    u = yv - A @ b
    Au = A * u[:, None]
    Sm = Au.T @ Au
    for k in range(1, lags + 1):
        G = Au[k:].T @ Au[:-k]
        Sm += (1.0 - k / (lags + 1.0)) * (G + G.T)
    Ai = np.linalg.inv(A.T @ A)
    V = Ai @ Sm @ Ai
    return b[0], b[0] / math.sqrt(V[0, 0])


def stat(spec, r, ann=365):
    out = {}
    for key, rr in (("all", r), ("train", r[r.index < S.SPLIT]), ("test", r[r.index >= S.SPLIT])):
        p = S.perf(rr, ann)
        if len(rr) >= 60:
            a, beta, ta = S.ols_alpha(rr, BTC.reindex(rr.index))
            p.update(alpha_btc=a * ann, beta_btc=beta, t_alpha_btc=ta)
            if spec["kind"] == "new":
                a2, ta2 = alpha2(rr, [BTC.reindex(rr.index), EW30.reindex(rr.index)])
                p.update(alpha=a2 * ann, t_alpha=ta2)
            else:
                p.update(alpha=a * ann, t_alpha=ta)
        out[key] = p
    return out


def extras(r, tr, ann=365):
    wk = (1.0 + r).resample("W-SUN").prod() - 1.0
    win, loss = wk[wk > 0], wk[wk < 0]
    te = r[r.index >= S.SPLIT]
    eq_te = (1.0 + te).cumprod()
    return dict(total=float((1.0 + r).prod() - 1.0), total_test=float(eq_te.iloc[-1] - 1.0), mdd_test=float((eq_te / eq_te.cummax() - 1.0).min()),
                rebalances=int((tr > 0).sum()), turnover=float(tr.sum() / (len(r) / ann)), week_win=float((wk > 0).mean()),
                payoff=float(win.mean() / -loss.mean()) if len(loss) and len(win) else float("nan"),
                worst_week=float(wk.min()), worst_day=float(r.min()))


def event_study(lo, hi):
    """不经过回测引擎，直接按币龄统计新币：第 lo 天收盘买入、第 hi 天收盘卖出的涨跌；窗口内平均每天的资金费。"""
    start = pd.Timestamp(START_N)
    bh = []
    for c in NEWCOINS:
        a, p = AGE[c], C2[c]
        d0, d1 = a.index[a.values == lo], a.index[a.values == hi]
        if len(d0) and len(d1) and d0[0] >= start and np.isfinite(p[d0[0]]) and np.isfinite(p[d1[0]]):
            bh.append(p[d1[0]] / p[d0[0]] - 1)
    bh = np.array(bh)
    m = ((AGE > lo) & (AGE <= hi) & R2[NEWCOINS].notna()).values & (IDX.values[:, None] >= np.datetime64(start))
    f = np.where(m, np.nan_to_num(F2[NEWCOINS].values), np.nan)
    return dict(coins=int(len(bh)), bh_median=float(np.median(bh)), bh_mean=float(bh.mean()), bh_down=float((bh < 0).mean()),
                coin_days=int(m.sum()), funding_ann=float(np.nanmean(f) * 365))


def evaluate(spec):
    r, tr, ann = run(spec)
    st = stat(spec, r)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], start=str(r.index[0].date()), end=str(r.index[-1].date()),
               stats=st, extras=extras(r, tr))
    third = ("成本三倍", dict(cost_mult=3.0)) if spec["kind"] == "new" else ("下架惩罚 30%", dict(pen=0.30))
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("晚一天执行", dict(delay=1)), third, ("零成本", dict(cost_mult=0.0))):
        s2 = stat(spec, run(spec, **kw)[0])
        stress[label] = dict(ret=s2["all"]["ret"], t=s2["all"]["t"], sharpe=s2["all"]["sharpe"])
    res["stress"] = stress
    var = {}
    for label, kw in variants(spec):
        s2 = stat(spec, run(spec, **kw)[0])
        var[label] = dict(ret=s2["all"]["ret"], t=s2["all"]["t"], sharpe=s2["all"]["sharpe"])
    res["variants"] = var
    # 收益拆开看（各侧单独回测、零成本，所以加起来不完全等于合计）：空头和多头各自的价格盈亏、资金费
    z = dict(cost_mult=0.0)
    sp_, sf = run(spec, part="short", fund=False, **z)[0], run(spec, part="short", **z)[0]
    lp, lf = run(spec, part="long", fund=False, **z)[0], run(spec, part="long", **z)[0]
    res["parts"] = dict(short_price=float(sp_.mean() * 365), short_fund=float((sf - sp_).mean() * 365), long_price=float(lp.mean() * 365),
                        long_fund=float((lf - lp).mean() * 365), cost=st["all"]["ret"] - stress["零成本"]["ret"])
    if spec["kind"] == "new":
        res["parts_yearly"] = {int(y): dict(short_price=float(sp_[sp_.index.year == y].sum()), short_fund=float((sf - sp_)[sf.index.year == y].sum()),
                                            long=float(lf[lf.index.year == y].sum())) for y in sorted(set(r.index.year))}
        res["event"] = event_study(spec["lo"], spec["hi"])
    if spec["kind"] == "pos":
        s2 = stat(spec, run(spec, perp_price=True)[0])
        res["perp_price"] = dict(ret=s2["all"]["ret"], sharpe=s2["all"]["sharpe"], t=s2["all"]["t"], mdd=s2["all"]["mdd"])
    # 登记的区间开头有一段没有数据、一直空仓；这里另外给出“从第一次有仓位算起”的数字（t 基本不变，年化和夏普不被空仓期摊薄）
    first = tr.index[(tr > 0).values][0]
    pa = S.perf(r[r.index >= first])
    res["active"] = dict(start=str(first.date()), ret=pa["ret"], sharpe=pa["sharpe"], t=pa["t"], mdd=pa["mdd"], years=pa["years"])
    if spec["id"] == "P3":                           # 事后说明用：方向反过来（做多持仓量增长最快的）
        rr = run(spec, sig="oi_rev")[0]
        s2, s0 = stat(spec, rr), stat(spec, run(spec, sig="oi_rev", cost_mult=0.0)[0])
        res["reverse"] = dict(ret=s2["all"]["ret"], t=s2["all"]["t"], sharpe=s2["all"]["sharpe"], ret_train=s2["train"]["ret"], t_train=s2["train"]["t"],
                              ret_test=s2["test"]["ret"], t_test=s2["test"]["t"], ret_zero_cost=s0["all"]["ret"], t_zero_cost=s0["all"]["t"])
    # 判定（和《事先登记_第二轮.md》第 5 节一致）
    a, trn, te = st["all"], st["train"], st["test"]
    vt, vr = [v["t"] for v in var.values()], [v["ret"] for v in var.values()]
    same_sign = all(x > 0 for x in vr)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    stress_ok = all(stress[x]["ret"] > 0 for x in stress if x != "零成本")
    c = {"全样本 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE,
         "训练段和验证段都为正且 t ≥ 2": (trn["ret"] > 0 and te["ret"] > 0 and trn["t"] >= 2.0 and te["t"] >= 2.0),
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
    if spec["kind"] == "new":
        E = new_eligible(spec["lo"], spec["hi"], spec["liq"])
        wk = E[P.weekly & (IDX >= pd.Timestamp(START_N))]
        res["coverage"] = dict(coins=int(E[IDX >= pd.Timestamp(START_N)].any(axis=0).sum()), avg_n=float(wk.sum(axis=1).mean()),
                               weeks=int(len(wk)), weeks_active=int((wk.sum(axis=1) >= 3).sum()))
    else:
        W = xs_min(SIG[spec["sig"]])
        wk = W[P.weekly & (IDX >= pd.Timestamp(START_P))]
        res["coverage"] = dict(weeks=int(len(wk)), weeks_active=int((wk.abs().sum(axis=1) > 0).sum()))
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
