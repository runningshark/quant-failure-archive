# -*- coding: utf-8 -*-
"""
每周卖出平值跨式（BTC、ETH，不对冲和每天对冲），用 Deribit 的真实成交价。4 个条目的定义、回测、判定。
规则和通过标准来自《事先登记_第四轮.md》，这里只是照着实现，不做任何调参。

分两步：select() 从逐笔成交里选出每周的行权价、算出成交均价；weeks() 再算收益。
逐笔成交不随仓库分发（运行 download_data.py 可以重新下载）；仓库里带的是第一步的结果 data/selected.csv.gz，
没有逐笔成交时 weeks() 直接用它。
"""
import math
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RES = os.path.join(HERE, "results")
SPLIT = pd.Timestamp("2024-01-01")
HURDLE = 3.1                                   # 累计 25 个主检验，Bonferroni 校正 3.09，取 3.1
FEE_OPEN, FEE_SETTLE, HEDGE_COST = 0.0003, 0.00015, 0.0005
WINDOWS = {"am": (8.5, 12.5), "pm": (12.5, 16.5)}       # 进场窗口（UTC 小时）
MAX_OFF = 0.03                                 # 行权价离目标最多 3%
YEAR = 365.0 * 86400.0

SPECS = [
    dict(no=31, id="V1", name="BTC 每周卖出平值跨式（不对冲）", cur="BTC", hedge=False),
    dict(no=32, id="V2", name="ETH 每周卖出平值跨式（不对冲）", cur="ETH", hedge=False),
    dict(no=33, id="V3", name="BTC 每周卖出平值跨式（每天对冲）", cur="BTC", hedge=True),
    dict(no=34, id="V4", name="ETH 每周卖出平值跨式（每天对冲）", cur="ETH", hedge=True),
]
BY_ID = {s["id"]: s for s in SPECS}


COMBOS = [("am", "sell", "straddle"), ("pm", "sell", "straddle"), ("am", "all", "straddle"), ("am", "sell", "strangle")]
SEL = os.path.join(DATA, "selected.csv.gz")
HAVE_RAW = os.path.exists(os.path.join(DATA, "trades_BTC.csv.gz"))
DB = {}


def raw(cur):
    """逐笔成交、每天的交割价、永续合约每天 08:00 的价格。"""
    if cur not in DB:
        t = pd.read_csv(os.path.join(DATA, "trades_%s.csv.gz" % cur))
        t["friday"] = pd.to_datetime(t.friday)
        t["hour"] = (t.time_ms / 1000.0 - (t.friday - pd.Timestamp(0)).dt.total_seconds()) / 3600.0        # 距当天 00:00 UTC 的小时数
        t["usd"] = t.price * t.index_price
        d = pd.read_csv(os.path.join(DATA, "delivery_%s.csv" % cur), index_col=0, parse_dates=True)["price"]
        h = pd.read_csv(os.path.join(DATA, "perp1h_%s.csv.gz" % cur), index_col=0, parse_dates=True)["open"]
        DB[cur] = (t, d, h[h.index.hour == 8].rename(lambda x: x.normalize()))
    return DB[cur]


def ncdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_delta_call(S, K, sig, tau):
    if tau <= 0 or sig <= 0:
        return 1.0 if S > K else 0.0
    return ncdf((math.log(S / K) + 0.5 * sig * sig * tau) / (sig * math.sqrt(tau)))


def vwap(g, col):
    return float((g[col] * g.amount).sum() / g.amount.sum())


def pick(g, target):
    ks = np.array(sorted(g.strike.unique()), dtype=float)
    return float(ks[np.argmin(np.abs(ks - target))]) if len(ks) else None


def select(cur, window, mode, kind):
    """第一步：每个周五选出行权价，算出两条腿的成交量加权均价（美元）、进场时的现货价和隐含波动率，配上到期交割价和之后 6 天 08:00 的对冲价。"""
    T, deliv, h8 = raw(cur)
    lo, hi = WINDOWS[window]
    T = T[(T.hour >= lo) & (T.hour < hi)]
    rows = []
    for f, g in T.groupby("friday"):
        exp = f + pd.Timedelta(days=7)
        if exp not in deliv.index:
            continue
        idx = float(g.index_price.median())
        use = g[g.direction == "sell"] if mode == "sell" else g
        c, p = use[use.type == "C"], use[use.type == "P"]
        if kind == "straddle":
            both = sorted(set(c.strike) & set(p.strike))
            if not both:
                continue
            kc = kp = float(min(both, key=lambda k: abs(k - idx)))
            if abs(kc / idx - 1.0) > MAX_OFF:
                continue
        else:
            kc, kp = pick(c, idx * 1.10), pick(p, idx * 0.90)
            if kc is None or kp is None or abs(kc / (idx * 1.10) - 1.0) > MAX_OFF or abs(kp / (idx * 0.90) - 1.0) > MAX_OFF:
                continue
        gc, gp = c[c.strike == kc], p[p.strike == kp]
        used = pd.concat([gc, gp])
        row = dict(cur=cur, window=window, mode=mode, kind=kind, friday=f, expiry=exp, s0=vwap(used, "index_price"), kc=kc, kp=kp,
                   call_usd=vwap(gc, "usd"), put_usd=vwap(gp, "usd"), iv=vwap(used.dropna(subset=["iv"]), "iv") / 100.0,
                   t_entry=vwap(used, "time_ms") / 1000.0, st=float(deliv[exp]), n_trades=len(used))
        for k in range(1, 7):
            day = f + pd.Timedelta(days=k)
            row["p%d" % k] = float(h8[day]) if day in h8.index else float("nan")
        rows.append(row)
    return pd.DataFrame(rows)


def make_selected():
    """把第一步的结果存成 data/selected.csv.gz，并存一份每个周五的交割价。"""
    pd.concat([select(c, *x) for c in ("BTC", "ETH") for x in COMBOS]).to_csv(SEL, index=False, float_format="%.10g", compression="gzip")
    d = pd.DataFrame({c: raw(c)[1] for c in ("BTC", "ETH")})
    d[(d.index.dayofweek == 4) & (d.index >= "2019-07-01")].to_csv(os.path.join(DATA, "delivery_fridays.csv"), float_format="%.10g")


_SEL = {}


def table(cur, window, mode, kind):
    if HAVE_RAW:
        key = (cur, window, mode, kind)
        if key not in _SEL:
            _SEL[key] = select(*key)
        return _SEL[key]
    if "all" not in _SEL:
        _SEL["all"] = pd.read_csv(SEL, parse_dates=["friday", "expiry"])
    t = _SEL["all"]
    return t[(t.cur == cur) & (t.window == window) & (t["mode"] == mode) & (t.kind == kind)]


def fridays_price(cur):
    if HAVE_RAW:
        return raw(cur)[1]
    return pd.read_csv(os.path.join(DATA, "delivery_fridays.csv"), index_col=0, parse_dates=True)[cur]


def weeks(cur, window="am", mode="sell", kind="straddle", premium_mult=1.0, fee_mult=1.0):
    """第二步：每个周五一行，算出不对冲（r）和每天对冲（rh）的周收益。mode="all97"：用全部成交的均价再打 97 折。"""
    t = table(cur, window, "all" if mode == "all97" else mode, kind)
    mult = premium_mult * (0.97 if mode == "all97" else 1.0)
    rows = []
    for x in t.itertuples():
        prem = (x.call_usd + x.put_usd) * mult
        t_exp = x.expiry.timestamp() + 8 * 3600.0
        payoff = max(x.st - x.kc, 0.0) + max(x.kp - x.st, 0.0)
        fee = (2 * FEE_OPEN + FEE_SETTLE) * fee_mult
        r = (prem - payoff) / x.s0 - fee
        pts = [(x.t_entry, x.s0)]                       # 每天 08:00 对冲：持有 h 个标的，抵掉卖出期权的 delta
        for k in range(1, 7):
            pk = getattr(x, "p%d" % k)
            if pk == pk:
                pts.append((x.friday.timestamp() + k * 86400.0 + 8 * 3600.0, pk))
        pts.append((t_exp, x.st))
        hp, pnl, cost = 0.0, 0.0, 0.0
        for (ta, sa), (tb, sb) in zip(pts[:-1], pts[1:]):
            tau = (t_exp - ta) / YEAR
            hn = bs_delta_call(sa, x.kc, x.iv, tau) + (bs_delta_call(sa, x.kp, x.iv, tau) - 1.0)
            cost += abs(hn - hp) * sa * HEDGE_COST * fee_mult
            hp = hn
            pnl += hp * (sb - sa)
        cost += abs(hp) * x.st * HEDGE_COST * fee_mult
        rows.append(dict(friday=x.friday, expiry=x.expiry, s0=x.s0, kc=x.kc, kp=x.kp, prem=prem / x.s0, iv=x.iv, st=x.st, payoff=payoff / x.s0, move=x.st / x.s0 - 1.0,
                         r=r, rh=r + (pnl - cost) / x.s0, n_trades=x.n_trades, hedge_pnl=pnl / x.s0, hedge_cost=cost / x.s0))
    return pd.DataFrame(rows).set_index("expiry")


def series(spec, **kw):
    """周收益序列（按到期日）。从第一个满足条件的周五开始；中间没有合适行权价的周记 0。返回 (收益, 标的当周涨跌, 明细)。"""
    w = weeks(spec["cur"], **kw)
    w = w[w.friday >= "2019-07-01"]
    full = pd.date_range(w.index[0], w.index[-1], freq="7D")
    r = w["rh" if spec["hedge"] else "r"].reindex(full).fillna(0.0)
    deliv = fridays_price(spec["cur"])
    und = deliv.reindex(full) / deliv.reindex(full - pd.Timedelta(days=7)).values - 1.0
    return r, und, w


def nw_t(x, lags=4):
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 20 or x.std() == 0:
        return float("nan")
    m = x.mean()
    e = x - m
    s = (e @ e) / n
    for k in range(1, lags + 1):
        s += 2.0 * (1.0 - k / (lags + 1.0)) * (e[k:] @ e[:-k]) / n
    return m / math.sqrt(s / n) if s > 0 else float("nan")


def alpha(y, x, lags=4):
    """y 对 x 回归的截距和它的 t（Newey-West）。"""
    d = pd.concat([y, x], axis=1).dropna()
    if len(d) < 20:
        return float("nan"), float("nan")
    yv, A = d.iloc[:, 0].values, np.column_stack([np.ones(len(d)), d.iloc[:, 1].values])
    b = np.linalg.lstsq(A, yv, rcond=None)[0]
    u = yv - A @ b
    Au = A * u[:, None]
    Sm = Au.T @ Au
    for k in range(1, lags + 1):
        G = Au[k:].T @ Au[:-k]
        Sm += (1.0 - k / (lags + 1.0)) * (G + G.T)
    Ai = np.linalg.inv(A.T @ A)
    return float(b[0]), float(b[0] / math.sqrt((Ai @ Sm @ Ai)[0, 0]))


def perf(r):
    eq = (1.0 + r).cumprod()
    sd = r.std()
    return dict(n=int(len(r)), ret=float(r.mean() * 52), vol=float(sd * math.sqrt(52)), sharpe=float(r.mean() / sd * math.sqrt(52)) if sd > 0 else float("nan"),
                t=nw_t(r.values), mdd=float((eq / eq.cummax() - 1.0).min()), total=float(eq.iloc[-1] - 1.0))


def stat(r, und):
    out = {}
    for key, m in (("all", r.index == r.index), ("train", r.index < SPLIT), ("test", r.index >= SPLIT)):
        p = perf(r[m])
        a, ta = alpha(r[m], und[m])
        p.update(alpha=a * 52, t_alpha=ta)
        out[key] = p
    return out


def evaluate(spec):
    r, und, w = series(spec)
    st = stat(r, und)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], cur=spec["cur"], hedge=spec["hedge"], start=str(r.index[0].date()), end=str(r.index[-1].date()), stats=st)
    stress = {}
    for label, kw in (("权利金打 95 折", dict(premium_mult=0.95)), ("权利金打 90 折", dict(premium_mult=0.90)), ("费用翻倍", dict(fee_mult=2.0))):
        rr, uu, _ = series(spec, **kw)
        s2 = stat(rr, uu)["all"]
        stress[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"])
    var = {}
    for label, kw in (("进场窗口 12:30–16:30", dict(window="pm")), ("全部成交均价打 97 折", dict(mode="all97")), ("宽跨式（±10%）", dict(kind="strangle"))):
        rr, uu, ww = series(spec, **kw)
        s2 = stat(rr, uu)["all"]
        var[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"], mdd=s2["mdd"], weeks=int(len(ww)))
    res.update(stress=stress, variants=var)
    a, trn, te = st["all"], st["train"], st["test"]
    vt, vr = [v["t"] for v in var.values()], [v["ret"] for v in var.values()]
    same_sign = all(x > 0 for x in vr)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    stress_ok = all(v["ret"] > 0 for v in stress.values())
    c = {"全样本 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE,
         "训练段和验证段都为正且 t ≥ 2": trn["ret"] > 0 and te["ret"] > 0 and trn["t"] >= 2.0 and te["t"] >= 2.0,
         "对标的涨跌回归后的超额 t ≥ 2": a["t_alpha"] >= 2.0,
         "邻近变体全部为正且三分之二 t ≥ 1.5": same_sign and two_thirds,
         "压力测试后仍为正": stress_ok}
    if all(c.values()):
        verdict = "通过"
    elif a["t"] >= 2.0 and trn["ret"] > 0 and te["ret"] > 0 and a["t_alpha"] >= 2.0 and stress_ok and same_sign:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, verdict=verdict)
    # 不用来判定、但一定要报告的风险数字
    worst = r.nsmallest(5)
    x = r.values
    res["risk"] = dict(worst_week=float(r.min()), worst5=[(str(d.date()), float(v)) for d, v in worst.items()], skew=float(((x - x.mean()) ** 3).mean() / x.std() ** 3),
                       win=float((r > 0).mean()), best_week=float(r.max()), weeks=int(len(r)), weeks_traded=int(len(w)),
                       sum_worst5=float(worst.sum()), sum_all=float(r.sum()))
    res["desc"] = dict(prem=float(w.prem.mean()), payoff=float(w.payoff.mean()), iv=float(w.iv.mean()), abs_move=float(w.move.abs().mean()),
                       realized=float(math.sqrt((w.move ** 2).mean() * 52)), off_atm=float((w.kc / w.s0 - 1.0).abs().mean()), n_trades=float(w.n_trades.median()),
                       hedge_pnl=float(w.hedge_pnl.mean() * 52), hedge_cost=float(w.hedge_cost.mean() * 52))
    yr = {}
    for y in sorted(set(r.index.year)):
        xx = r[r.index.year == y]
        if len(xx) >= 8:
            yr[int(y)] = float((1 + xx).prod() - 1)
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
