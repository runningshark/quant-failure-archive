# -*- coding: utf-8 -*-
"""第八十九轮（第 320–327 条）：美股的日历和事件效应、BAB、波动率突破、杠杆 ETF 损耗（美股）。用法：py r89.py count | py r89.py"""
import json, os, sys
import numpy as np, pandas as pd, statsmodels.api as sm
from common import ols_alpha, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); HURDLE, FEE = 3.8, 0.001; END = pd.Timestamp("2026-09-30")


def market():
    x = pd.read_csv(os.path.join(D, "ff_daily.csv"), parse_dates=["date"]).set_index("date") / 100.0; x = x[x.index <= END]; mkt = x.mkt_rf + x.rf; return (1 + mkt).cumprod(), mkt, x.rf


def fomc():
    return set(pd.to_datetime(pd.read_csv(os.path.join(D, "fomc_scheduled.csv")).date))


# ---------- 仓位：第 d 天的值 = 第 d 天收盘决定、吃第 d+1 天收益的仓位；“持有第 d+1 天”就是 pos[d] = 1 ----------
def hold_days(idx, days):
    """days：要持有的交易日集合（吃这些天的收益）。返回仓位序列：pos[d] = 1 当且仅当下一个交易日在 days 里。"""
    nxt = pd.Series(idx[1:].append(pd.DatetimeIndex([idx[-1] + pd.Timedelta(days=1)])), index=idx); return nxt.isin(days).astype(float)


def last_first(idx, a, b):
    ym = idx.to_period("M"); s = pd.Series(1, index=idx); rk_f = s.groupby(ym).cumsum(); rk_l = s[::-1].groupby(ym[::-1]).cumsum()[::-1]; return rk_f, rk_l


def days_for(kind, idx, **kw):
    ym = idx.to_period("M"); rk_f, rk_l = last_first(idx, 0, 0); mon = idx.month
    if kind == "DEC": ms = kw.get("months", (12,)); return set(idx[np.isin(mon, ms)])
    if kind == "SANTA": a, b = kw.get("a", 5), kw.get("b", 2); return set(idx[((mon == 12) & (rk_l.values <= a)) | ((mon == 1) & (rk_f.values <= b))])
    if kind == "PF1":
        F = sorted(d for d in fomc() if d <= END); pos = {d: i for i, d in enumerate(idx)}; out = set(); before, after = kw.get("before", 0), kw.get("after", 0)
        for d in F:
            if d in pos:
                i = pos[d]; out.update(idx[max(0, i - before): i + after + 1])
        return out
    if kind == "OPX":
        out = set(); s = pd.Series(idx, index=idx)
        for p, g in s.groupby(ym):
            fr = [d for d in pd.date_range(p.start_time, p.end_time) if d.weekday() == 4][2]          # 第三个星期五（日历上）
            wk = [d for d in g if fr - pd.Timedelta(days=fr.weekday()) <= d <= fr]
            if kw.get("mon_thu"): wk = [d for d in wk if d < fr]
            if kw.get("last5"): wk = [d for d in g if d <= fr][-5:]
            out.update(wk)
        return out
    if kind == "PAY":
        lo, hi = kw.get("lo", 0), kw.get("hi", 2); out = set(); s = pd.Series(idx, index=idx)
        for p, g in s.groupby(ym):
            g = list(g); k = max(i for i, d in enumerate(g) if d.day <= 15) if any(d.day <= 15 for d in g) else 0; out.update(g[max(0, k - lo): k + hi + 1])
        return out
    raise KeyError(kind)


def vb_pos(idx, mult=1.0, n=20):
    m, s = idx.rolling(n).mean(), idx.rolling(n).std(); pos = []; cur = 0.0
    for c, mm, ss in zip(idx.values, m.values, s.values):
        if np.isnan(ss): pos.append(np.nan); continue
        if cur == 0 and c > mm + mult * ss: cur = 1.0
        elif cur == 1 and c < mm: cur = 0.0
        pos.append(cur)
    return pd.Series(pos, index=idx.index)


def evaluate(p, mkt, rf, start, end, split, cost=FEE, variants=None):
    ex = mkt - rf; m = (p.index >= start) & (p.index <= end) & p.notna().values; p, x = p[m], ex[m]
    def st(pp, xx, c=cost):
        held = pp.shift(1).fillna(pp.iloc[0]); net = held * xx - c * (pp - held).abs(); a_, b_, t_ = ols_alpha(net.values, xx.values); return net, a_, b_, t_
    net, a, beta, t = st(p, x); tr, te = p.index < split, p.index >= split; _, a1, _, t1 = st(p[tr], x[tr]); _, a2, _, t2 = st(p[te], x[te]); _, ac, _, tc = st(p, x, 2 * cost); sp, ns = shift_test(p, x, cost)
    held = p.shift(1).fillna(0); o = dict(n=int(len(p)), start=str(p.index[0].date()), alpha=a * 252, beta=beta, t=t, alpha_train=a1 * 252, t_train=t1, alpha_test=a2 * 252, t_test=t2, alpha_cost2=ac * 252, t_cost2=tc, shift_p=sp, n_shift=ns,
                                          switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(p.mean()), ann_in=float(x[held > 0].mean() * 252), ann_out=float(x[held == 0].mean() * 252),
                                          by_decade={int(y): float(g.mean() * 252) for y, g in net.groupby((net.index.year // 10) * 10)}, variants={})
    for k, v in (variants or {}).items():
        mm = (v.index >= start) & (v.index <= end) & v.notna().values; _, av, _, tv = st(v[mm], ex[mm]); o["variants"][k] = dict(alpha=av * 252, t=tv)
    c = {"择时超额 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "平移检验 p ≤ 0.001": sp <= 0.001, "成本翻倍后 t ≥ 2": tc >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k_: bool(v_) for k_, v_ in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


def nw_mean(x, lags=10):
    m = sm.OLS(np.asarray(x, float), np.ones(len(x))).fit(cov_type="HAC", cov_kwds=dict(maxlags=lags, use_correction=False)); return float(m.params[0]), float(m.tvalues[0])


def series_eval(net_fn, start, end, split, variants):
    """不是择时的策略（BAB、杠杆 ETF 损耗）：每天的净收益平均值的 t。net_fn(cost_mult) 返回净收益。"""
    net = net_fn(1.0); net = net[(net.index >= start) & (net.index <= end)].dropna(); a, t = nw_mean(net); a1, t1 = nw_mean(net[net.index < split]); a2, t2 = nw_mean(net[net.index >= split])
    n2 = net_fn(2.0); n2 = n2[n2.index.isin(net.index)]; ac, tc = nw_mean(n2); g = net_fn(0.0); g = g[g.index.isin(net.index)]; ag, tg = nw_mean(g); eq = (1 + net).cumprod()
    o = dict(n=int(len(net)), start=str(net.index[0].date()), mean=a * 252, t=t, gross=ag * 252, t_gross=tg, mean_train=a1 * 252, t_train=t1, mean_test=a2 * 252, t_test=t2, mean_cost2=ac * 252, t_cost2=tc,
             sharpe=float(net.mean() / net.std() * 252 ** .5), mdd=float((eq / eq.cummax() - 1).min()), by_decade={int(y): float(s.mean() * 252) for y, s in net.groupby((net.index.year // 10) * 10)}, variants={})
    for k, f in variants.items():
        v = f(); v = v[(v.index >= start) & (v.index <= end)].dropna(); lg = 3 if "月度" in k else 10; av, tv = nw_mean(v, lg); o["variants"][k] = dict(mean=av * (12 if "月度" in k else 252), t=tv)
    c = {"扣成本后平均收益 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "成本翻倍后 t ≥ 2": tc >= 2, "变体全部为正": all(v["mean"] > 0 for v in o["variants"].values())}
    o["checks"] = {k_: bool(v_) for k_, v_ in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, net


def bab_net(cost_mult, cost=0.02):
    b = pd.read_csv(os.path.join(D, "aqr_bab_usa_daily.csv"), parse_dates=["date"]).set_index("date").bab; return b - cost_mult * cost / 252


def letf_net(cost_mult, lev=2, borrow=0.02, fee=0.0095, rebal="M"):
    """合成的每日重置杠杆 ETF：+lev 倍 = lev·(市场 − 国债) + 国债 − 费率；−lev 倍 = −lev·(市场 − 国债) + 国债 − 费率。做空两只各 50% 的资金（每 rebal 调回各 50%），
    卖空所得的保证金拿国债利息，借券费每年 borrow；调回时的换手每边 0.10%。返回策略每天的收益减去国债利率（超额）。"""
    _, mkt, rf = market(); ex = mkt - rf; up = lev * ex + rf - fee / 252; dn = -lev * ex + rf - fee / 252; per = mkt.index.to_period(rebal); out = []; wu = wd = 0.5; prev = None
    for d, u, w, f in zip(mkt.index, up.values, dn.values, rf.values):
        if prev is not None and per[mkt.index.get_loc(d)] != prev:
            tw = wu + wd; tu, td = tw / 2, tw / 2; c = cost_mult * FEE * (abs(tu - wu) + abs(td - wd)); wu, wd = tu, td
        else: c = 0.0
        r = -(wu * u + wd * w) + (wu + wd) * f + f - cost_mult * borrow / 252 * (wu + wd) - c       # 空头的盈亏 + 卖空所得的利息 + 本金的利息 − 借券费 − 换手成本
        out.append(r - f); wu *= (1 + u) / (1 + r); wd *= (1 + w) / (1 + r); prev = per[mkt.index.get_loc(d)]
    return pd.Series(out, index=mkt.index)


S0, E0 = pd.Timestamp("1928-01-01"), END
SPEC = {"DEC": (320, "十二月效应：只在 12 月持有美国股市，其余时间拿国债", S0, "1977-01-01", dict(), {"11–12 月": dict(months=(11, 12))}),
        "SANTA": (321, "圣诞行情：只持有 12 月最后 5 个交易日和 1 月头 2 个交易日", S0, "1977-01-01", dict(), {"最后 3 天加头 3 天": dict(a=3, b=3), "最后 7 天加头 2 天": dict(a=7, b=2)}),
        "PF1": (322, "议息前漂移：只在按计划的议息声明公布那天持有美国股市", pd.Timestamp("1994-09-01"), "2012-01-01", dict(), {"公布前一天和当天": dict(before=1), "公布当天和后一天": dict(after=1)}),
        "OPX": (323, "期权到期周：只在每月第三个星期五所在的那一周持有", pd.Timestamp("1973-05-01"), "2000-01-01", dict(), {"到期周的周一到周四": dict(mon_thu=True), "到期日和之前 4 个交易日": dict(last5=True)}),
        "PAY": (324, "发薪日：只持有每月 15 日（或之前最后一个交易日）和之后 2 个交易日", S0, "1977-01-01", dict(), {"15 日前 1 天到后 3 天": dict(lo=1, hi=3), "15 日前后各 1 天": dict(lo=1, hi=1)}),
        "VB1": (325, "波动率突破：收盘高于 20 日均线 + 1 个标准差就买入，跌回 20 日均线以下就卖", S0, "1977-01-01", None, {"1.5 个标准差": dict(mult=1.5), "50 日": dict(n=50)}),
        "BAB": (326, "BAB 因子（AQR，美国）：杠杆做多低贝塔、做空高贝塔，扣每年 2% 成本", pd.Timestamp("1931-01-01"), "1977-01-01", None, None),
        "LETF": (327, "杠杆 ETF 损耗：同时做空 2 倍做多和 2 倍做空的合成 ETF 各 50%，每月调回", S0, "1977-01-01", None, None)}


def pos_for(k, idx, **kw):
    if k == "VB1": return vb_pos(idx, **kw)
    return hold_days(idx.index, days_for(k, idx.index, **kw))


def main():
    idx, mkt, rf = market()
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k, s in SPEC.items():
            if k in ("BAB", "LETF"): continue
            p = pos_for(k, idx); p = p[(p.index >= s[2]) & (p.index <= E0)].dropna(); print(k, "%s 起 %d 个交易日，持有 %.1f%%，换仓 %d 次" % (p.index[0].date(), len(p), 100 * p.mean(), (p.diff().fillna(0) != 0).sum()))
        b = bab_net(1.0); print("BAB %s 到 %s，%d 天" % (b.index[0].date(), b.index[-1].date(), len(b))); return
    R = {}
    for k, s in SPEC.items():
        no, name, st, sp = s[0], s[1], s[2], pd.Timestamp(s[3])
        if k == "BAB":
            o, net = series_eval(bab_net, st, E0, sp, {"去掉每年 1 月": lambda: (lambda n: n[n.index.month != 1])(bab_net(1.0)), "月度收益（Newey-West 3 阶）": lambda: (1 + bab_net(1.0)).groupby(bab_net(1.0).index.to_period("M")).prod().to_timestamp() - 1, "1963 年起": lambda: (lambda n: n[n.index >= "1963-07-01"])(bab_net(1.0))})
            df = pd.DataFrame(dict(net=net))
        elif k == "LETF":
            o, net = series_eval(letf_net, st, E0, sp, {"3 倍": lambda: letf_net(1.0, lev=3), "每周调回": lambda: letf_net(1.0, rebal="W")}); df = pd.DataFrame(dict(net=net))
        else:
            p = pos_for(k, idx); var = {lab: pos_for(k, idx, **kw) for lab, kw in s[5].items()}; var["晚一天"] = p.shift(1); o, df = evaluate(p, mkt, rf, st, E0, sp, variants=var)
        o["no"], o["name"], o["id"] = no, name, k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail89_%s.csv" % k))
        print(no, k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_decade", "variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b.get("alpha", b.get("mean")), 4), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results89.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
