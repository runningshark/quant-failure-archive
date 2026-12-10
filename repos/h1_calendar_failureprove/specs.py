# -*- coding: utf-8 -*-
"""
第七轮的 3 个候选（日历和时段类）：定义、回测、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第七轮.md》，这里只是照着实现，不做任何调参。
"""
import math
import os

import numpy as np
import pandas as pd

import engine as G

HURDLE = 3.2                                    # 累计 36 个主检验，Bonferroni 校正 3.20，取 3.2
MIN_TRADES = 30
START = "2020-01-01"
SPLIT = pd.Timestamp("2024-01-01")
END = os.environ.get("R7_END") or None          # 自检未来函数时用：行情只读到这一天为止
MK = {"BTC": G.Market("BTCUSDT", END), "ETH": G.Market("ETHUSDT", END)}
DATA_END = MK["BTC"].t[-2].normalize()
_d = pd.Series(MK["BTC"].px, index=MK["BTC"].t)
_d = _d[_d.index.hour == 0]
BTC = (_d / _d.shift(1) - 1.0).dropna()
BTC.index = BTC.index - pd.Timedelta(days=1)    # BTC 每个 UTC 日历日的涨跌

# 美联储例行议息会议的声明日（会议第二天，纽约时间 14:00 发布）。来源：federalreserve.gov 的会议日程。
FOMC = """2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15
2022-01-26 2022-03-16 2022-05-04 2022-06-15 2022-07-27 2022-09-21 2022-11-02 2022-12-14
2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18
2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10
2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09""".split()

SPECS = [
    dict(no=38, id="G1", name="CME 缺口回补", kind="gap"),
    dict(no=39, id="F1", name="议息前 24 小时做多", kind="fomc"),
    dict(no=40, id="T1", name="每天 21 点到 23 点做多", kind="hours"),
]
BY_ID = {s["id"]: s for s in SPECS}


# ---------- 三类候选的交易清单 ----------
def gap_trades(coin="BTC", th=0.01, max_hours=None, stop_mult=None, delay=0, through=0.0, shift=0):
    """
    每个周末：周五芝加哥 16:00 的价格 Pf，周日芝加哥 17:00 的价格 Ps。|Ps/Pf − 1| ≥ th 就在周日开盘往回补的方向做。
    触到 Pf 按 Pf 平；到下一个周五 16:00 还没触到按当时的价格平。shift：把“周五”换成往后数第几天（对照用）。
    返回 (交易清单, 每笔的说明)。
    """
    mk = MK[coin]
    out, info = [], []
    for fri in pd.date_range("2019-12-27", mk.t[-1], freq="W-FRI"):
        d = fri + pd.Timedelta(days=shift)
        af, a0 = mk.loc(G.local(d, 16, "America/Chicago")), mk.loc(G.local(d + pd.Timedelta(days=2), 17, "America/Chicago"))
        tend = G.local(d + pd.Timedelta(days=7), 16, "America/Chicago")
        if af is None or a0 is None or mk.t[a0] < pd.Timestamp(START):
            continue
        pf, ps = mk.px[af], mk.px[a0]
        gap = ps / pf - 1.0
        if abs(gap) < th:
            continue
        side = -1 if gap > 0 else 1
        a = a0 + delay
        bend = mk.loc(tend)
        bend = (len(mk.t) - 1 if bend is None else bend) + delay
        if max_hours is not None:
            bend = min(bend, a + max_hours)
        bend = min(bend, len(mk.t) - 1)
        if a >= bend:
            continue
        pe = mk.px[a]
        if delay and ((side < 0 and pe <= pf) or (side > 0 and pe >= pf)):
            continue                                                       # 晚一小时的时候缺口已经补上了，这一次不做
        lvl = pf * (1.0 - through) if side < 0 else pf * (1.0 + through)
        stop = None if stop_mult is None else pe * (1.0 + stop_mult * abs(gap)) if side < 0 else pe * (1.0 - stop_mult * abs(gap))
        b, xp, how = bend, None, "到期"
        for j in range(a, bend):
            if stop is not None and (mk.hi[j] >= stop if side < 0 else mk.lo[j] <= stop):
                b, xp, how = j + 1, stop, "止损"
                break
            if mk.lo[j] <= lvl if side < 0 else mk.hi[j] >= lvl:
                b, xp, how = j + 1, pf, "回补"
                break
        out.append((a, b, side, xp))
        info.append(dict(time=str(mk.t[a]), gap=float(gap), how=how, hours=int(b - a)))
    return out, info


def fomc_trades(coin="BTC", lead=24, after=0, delay=0, shift=0, first=None):
    """T = 声明日纽约时间 14:00。T − lead 小时做多，T + after 小时平。shift：整体挪几天（对照用）。"""
    mk = MK[coin]
    out, info = [], []
    for d in FOMC:
        if first is not None and d < first:
            continue
        T = G.local(pd.Timestamp(d) + pd.Timedelta(days=shift), 14, "America/New_York")
        a, b = mk.loc(T - pd.Timedelta(hours=lead)), mk.loc(T + pd.Timedelta(hours=after))
        if a is None or b is None or b + delay > len(mk.t) - 1 or mk.t[a] < pd.Timestamp(START):
            continue
        out.append((a + delay, b + delay, 1, None))
        info.append(dict(time=str(mk.t[a + delay]), day=d))
    return out, info


def hours_trades(coin="BTC", h0=21, h1=23, weekdays=False, delay=0):
    """每天 UTC h0 点做多，h1 点平（h1 = 24 就是第二天 0 点）。"""
    mk = MK[coin]
    out, info = [], []
    for day in pd.date_range(START, mk.t[-2].normalize(), freq="D"):
        if weekdays and day.dayofweek >= 5:
            continue
        a, b = mk.loc(day + pd.Timedelta(hours=h0)), mk.loc(day + pd.Timedelta(hours=h1))
        if a is None or b is None or b + delay > len(mk.t) - 1:
            continue
        out.append((a + delay, b + delay, 1, None))
        info.append(dict(time=str(mk.t[a + delay])))
    return out, info


def trades(spec, **o):
    return {"gap": gap_trades, "fomc": fomc_trades, "hours": hours_trades}[spec["kind"]](**o)


def run(spec, cost_mult=1.0, **o):
    """返回 (每天净收益, 每笔交易的净收益, 每笔的说明)。o 里是邻近变体或压力测试要改的参数。"""
    tr, info = trades(spec, **o)
    r, per = G.run_trades(MK[o.get("coin", "BTC")], tr, cost=G.COST * cost_mult, start=START)
    return r, per, info


def variants(spec):
    i = spec["id"]
    if i == "G1":
        return [("缺口门槛 0.5%", dict(th=0.005)), ("缺口门槛 2%", dict(th=0.02)), ("最多拿 48 小时", dict(max_hours=48)), ("加止损", dict(stop_mult=2.0)), ("换成 ETH", dict(coin="ETH"))]
    if i == "F1":
        return [("提前 48 小时进场", dict(lead=48)), ("声明后 2 小时再平", dict(after=2)), ("换成 ETH", dict(coin="ETH")), ("去掉 2020 年", dict(first="2021-01-01"))]
    return [("20 点到 22 点", dict(h0=20, h1=22)), ("22 点到 24 点", dict(h0=22, h1=24)), ("只做周一到周五", dict(weekdays=True)), ("换成 ETH", dict(coin="ETH"))]


def stresses(spec):
    s = [("成本翻倍", dict(cost_mult=2.0)), ("晚一小时执行", dict(delay=1))]
    if spec["id"] == "G1":
        s.append(("触价不成交", dict(through=0.001)))
    return s


# ---------- 统计 ----------
def stat(r):
    out = {}
    for key, rr in (("all", r), ("train", r[r.index < SPLIT]), ("test", r[r.index >= SPLIT])):
        p = G.perf(rr)
        a, beta, ta = G.ols_alpha(rr, BTC.reindex(rr.index))
        p.update(alpha=a * 365, beta=beta, t_alpha=ta)
        out[key] = p
    return out


def trade_stats(per):
    per = np.asarray(per)
    if not len(per):
        return dict(n=0)
    win, loss = per[per > 0], per[per < 0]
    return dict(n=int(len(per)), win=float((per > 0).mean()), mean=float(per.mean()), median=float(np.median(per)),
                avg_win=float(win.mean()) if len(win) else 0.0, avg_loss=float(loss.mean()) if len(loss) else 0.0, worst=float(per.min()), best=float(per.max()))


def describe(spec):
    """另外报告、不参与判定的东西。"""
    i, d = spec["id"], {}
    rz, pz, _ = run(spec, cost_mult=0.0)
    sz = stat(rz)
    d["zero_cost"] = dict(ret=sz["all"]["ret"], t=sz["all"]["t"], sharpe=sz["all"]["sharpe"], mdd=sz["all"]["mdd"], t_train=sz["train"]["t"], t_test=sz["test"]["t"],
                          per_trade=float(np.mean(pz)), yearly={int(y): float((1.0 + rz[rz.index.year == y]).prod() - 1.0) for y in sorted(set(rz.index.year))})
    if i == "G1":
        _, per, info = run(spec)
        how = pd.Series([x["how"] for x in info])
        hrs = np.array([x["hours"] for x in info])
        per = np.asarray(per)
        tr_all, info_all = gap_trades(th=0.0)
        g = np.array([abs(x["gap"]) for x in info_all])
        d.update(weekends=int(len(info_all)), gap_median=float(np.median(g)), share_ge_th=float((g >= 0.01).mean()),
                 fill_rate=float((how == "回补").mean()), fill_24h=float(((how == "回补") & (hrs <= 24)).mean()), fill_hours_median=float(np.median(hrs[(how == "回补").values])),
                 mean_filled=float(per[(how == "回补").values].mean()), mean_unfilled=float(per[(how != "回补").values].mean()), n_unfilled=int((how != "回补").sum()),
                 up=int(sum(1 for x in info if x["gap"] > 0)), down=int(sum(1 for x in info if x["gap"] < 0)))
        isup = np.array([x["gap"] > 0 for x in info])
        d["up_mean"], d["up_win"], d["down_mean"], d["down_win"] = float(per[isup].mean()), float((per[isup] > 0).mean()), float(per[~isup].mean()), float((per[~isup] > 0).mean())
        d["worst"] = [dict(day=info[k]["time"][:10], gap=info[k]["gap"], net=float(per[k])) for k in np.argsort(per)[:4]]
        pl = {}
        for sh, name in ((1, "周六"), (2, "周日"), (3, "周一"), (4, "周二"), (5, "周三"), (6, "周四")):
            r, per2, inf2 = run(spec, shift=sh)
            pl[name] = dict(n=int(len(per2)), fill_rate=float(np.mean([x["how"] == "回补" for x in inf2])), ret=float(r.mean() * 365), t=G.nw_t(r.values))
        d["other_days"] = pl
    elif i == "F1":
        pl = {}
        for sh, name in ((-7, "前一周同一时段"), (7, "后一周同一时段"), (-14, "前两周同一时段"), (14, "后两周同一时段")):
            r, per2, _ = run(spec, shift=sh)
            pl[name] = dict(n=int(len(per2)), mean=float(np.mean(per2)), win=float((np.asarray(per2) > 0).mean()), t=G.nw_t(r.values))
        d["other_weeks"] = pl
        z = run(spec, cost_mult=0.0)[1]
        d["raw"] = dict(n=int(len(z)), mean=float(np.mean(z)), median=float(np.median(z)), up=float((np.asarray(z) > 0).mean()))
    else:
        mk = MK["BTC"]
        px = pd.Series(mk.px, index=mk.t)
        px = px[px.index >= pd.Timestamp(START)]
        h = (px.shift(-1) / px - 1.0).dropna()                               # 每个小时的涨跌（记在这个小时开始的时刻）
        by = h.groupby(h.index.hour).mean() * 365                              # 每天只拿这一个小时，一年下来是多少
        two = {}
        for h0 in range(24):
            r, _, _ = run(spec, cost_mult=0.0, h0=h0, h1=h0 + 2) if h0 <= 22 else (None, None, None)
            if r is not None:
                two["%02d-%02d" % (h0, h0 + 2)] = dict(ret=float(r.mean() * 365), t=G.nw_t(r.values))
        rk = sorted(two, key=lambda k: -two[k]["t"])
        d.update(hour_mean_ann={str(k): float(v) for k, v in by.items()}, two_hour=two, rank_of_21_23=int(rk.index("21-23") + 1), n_windows=len(two))
        for key, kw in (("maker", dict(cost_mult=0.2)), ("eth_zero", dict(cost_mult=0.0, coin="ETH"))):      # 挂单费率 0.02% 一边；ETH 零成本
            s2 = stat(run(spec, **kw)[0])
            d[key] = dict(ret=s2["all"]["ret"], t=s2["all"]["t"], t_train=s2["train"]["t"], t_test=s2["test"]["t"])
    return d


def evaluate(spec):
    r, per, info = run(spec)
    st = stat(r)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], start=str(r.index[0].date()), end=str(r.index[-1].date()), stats=st,
               trades=trade_stats(per), total=float((1.0 + r).prod() - 1.0))
    te = r[r.index >= SPLIT]
    eq = (1.0 + te).cumprod()
    res["test_total"], res["test_mdd"] = float(eq.iloc[-1] - 1.0), float((eq / eq.cummax() - 1.0).min())
    stress = {}
    for label, kw in stresses(spec) + [("零成本", dict(cost_mult=0.0)), ("成本减半", dict(cost_mult=0.5))]:
        r2, per2, _ = run(spec, **kw)
        s2 = stat(r2)["all"]
        stress[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"], n=int(len(per2)))
    var = {}
    for label, kw in variants(spec):
        r2, per2, _ = run(spec, **kw)
        s2 = stat(r2)["all"]
        var[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"], n=int(len(per2)))
    res.update(stress=stress, variants=var, describe=describe(spec))
    res["days_in_market"] = float((r != 0).mean())
    a, trn, tst = st["all"], st["train"], st["test"]
    vt, vr = [v["t"] for v in var.values()], [v["ret"] for v in var.values()]
    same_sign = all(x > 0 for x in vr)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    stress_ok = all(stress[k]["ret"] > 0 for k, _ in stresses(spec))
    both_pos = trn["ret"] > 0 and tst["ret"] > 0
    c = {"全样本 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE,
         "训练段和验证段都为正且 t ≥ 2": bool(both_pos and trn["t"] >= 2.0 and tst["t"] >= 2.0),
         "对 BTC 回归后的超额 t ≥ 2": a["t_alpha"] >= 2.0,
         "邻近变体全部为正且三分之二 t ≥ 1.5": same_sign and two_thirds,
         "压力测试后仍为正": stress_ok}
    enough = len(per) >= MIN_TRADES
    if not enough:
        verdict = "失败"
    elif all(c.values()):
        verdict = "通过"
    elif a["t"] >= 2.0 and both_pos and a["t_alpha"] >= 2.0 and stress_ok and same_sign:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, enough_trades=bool(enough), verdict=verdict, key=dict(t_all=a["t"], t_train=trn["t"], t_test=tst["t"], ret_train=trn["ret"], ret_test=tst["ret"]))
    yr = {}
    for y in sorted(set(r.index.year)):
        x = r[r.index.year == y]
        if len(x) > 20:
            e2 = (1 + x).cumprod()
            yr[int(y)] = dict(ret=float(e2.iloc[-1] - 1), mdd=float((e2 / e2.cummax() - 1).min()))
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
