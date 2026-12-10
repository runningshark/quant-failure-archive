# -*- coding: utf-8 -*-
"""第七十二轮（第 273–276 条）：CME 比特币期货的机构持仓（CFTC 金融期货持仓报告）决定持有 BTC 还是空仓。
用法：py r72.py count | py r72.py"""
import json, math, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, net_returns, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
FEE, HURDLE = 0.001, 3.75; SPLIT = pd.Timestamp("2022-01-01"); START, END = "2018-11-01", "2026-10-31"
# 政府停摆期间的报告是事后补发的：这些日期的报告一律当作到这一天才知道（保守的写法）
LATE = [("2018-12-18", "2019-03-05", "2019-03-09"), ("2025-09-30", "2025-12-31", "2026-02-01")]


def cot(sym="btc"):
    x = pd.read_csv(os.path.join(D, "cot_cme_%s.csv" % sym), parse_dates=["date"]).set_index("date").astype(float); oi = x.open_interest_all
    f = pd.DataFrame(dict(am=(x.asset_mgr_positions_long - x.asset_mgr_positions_short) / oi, lev=(x.lev_money_positions_long - x.lev_money_positions_short) / oi,
                          nr=(x.nonrept_positions_long_all - x.nonrept_positions_short_all) / oi, am_n=x.asset_mgr_positions_long - x.asset_mgr_positions_short))
    avail = f.index + pd.Timedelta(days=5)                 # 周二的报告周五美东下午公布；当作周日 00:00 UTC 那根日线收盘时才用
    for a, b, c in LATE:
        m = (f.index >= a) & (f.index <= b); avail = avail.where(~m, pd.Timestamp(c))
    f["avail"] = avail
    return f


def price(sym="BTCUSDT"):
    x = pd.read_csv(os.path.join(D, "spot_%s.csv" % sym)); x.index = pd.to_datetime(x.open_time, unit="ms"); return x.close.astype(float)


def weekly_signal(kind, win=26, late_weeks=0, sym="btc"):
    f = cot(sym)
    if kind == "CT1": s = f.am > f.am.rolling(win).median().shift(1)                       # 资产管理人净多占比高于之前 win 周的中位数
    elif kind == "CT2": s = f.lev < f.lev.rolling(win).median().shift(1)                   # 杠杆基金净空得比平时多
    elif kind == "CT3": s = f.nr < f.nr.rolling(win).median().shift(1)                     # 散户（不用申报的小户）净多比平时少
    elif kind == "CT4": s = f.am_n - f.am_n.shift(4) > 0                                   # 资产管理人的净多（张数）比 4 周前多
    ok = (f.am.rolling(win).median().shift(1).notna()) if kind != "CT4" else f.am_n.shift(4).notna()
    s = s.astype(float).where(ok)
    return pd.DataFrame(dict(sig=s.values, avail=f.avail.values + pd.Timedelta(weeks=late_weeks)), index=f.index)


def daily_pos(kind, px, **kw):
    """第 t 天收盘的仓位 = 到第 t 天为止已经公布的最新一份报告的信号。"""
    w = weekly_signal(kind, **kw).dropna(); w = w.sort_values("avail", kind="stable"); w = w[~w.avail.duplicated(keep="last")]   # 同一天补发的几份，用报告日最晚的那份（排序要稳定）
    s = pd.Series(w.sig.values, pd.DatetimeIndex(w.avail.values)); s = s.groupby(level=0).last()
    return s.reindex(px.index.union(s.index)).ffill().reindex(px.index)


def timing(kind, sym="BTCUSDT", cot_sym="btc", variants=True, **kw):
    px = price(sym); ret = px.pct_change(); pos = daily_pos(kind, px, sym=cot_sym, **kw); m = (px.index >= START) & (px.index <= END) & pos.notna().values
    p, r = pos[m], ret[m]
    def st(pp, rr, c=FEE):
        net = net_returns(pp, rr, c); a, b, t = ols_alpha(net.values, rr.values); return net, a, b, t
    net, a, beta, t = st(p, r); tr, te = p.index < SPLIT, p.index >= SPLIT; _, a1, _, t1 = st(p[tr], r[tr]); _, a2_, _, t2_ = st(p[te], r[te]); _, ac, _, tc = st(p, r, 2 * FEE); sp, ns = shift_test(p, r, FEE)
    held = p.shift(1).fillna(0); eq = lambda z: float((1 + z).prod())
    o = dict(n=int(len(p)), start=str(p.index[0].date()), end=str(p.index[-1].date()), alpha=a * 365, t=t, beta=beta, alpha_train=a1 * 365, t_train=t1, alpha_test=a2_ * 365, t_test=t2_, alpha_cost2=ac * 365, t_cost2=tc, shift_p=sp, n_shift=ns,
             switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(p.mean()), eq_rule=eq(net), eq_hold=eq(r), mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()),
             ann_in=float(r[held > 0].mean() * 365), ann_out=float(r[held == 0].mean() * 365), by_year={int(y): [float((1 + g).prod() - 1), float((1 + r[g.index]).prod() - 1)] for y, g in net.groupby(net.index.year)})
    if not variants: return o, pd.DataFrame(dict(pos=p, net=net))
    V = {"13 周的中位数": dict(win=13), "52 周的中位数": dict(win=52), "晚一周用": dict(late_weeks=1)} if kind != "CT4" else {"晚一周用": dict(late_weeks=1)}
    o["variants"] = {}
    for lab, kk in V.items():
        q = daily_pos(kind, px, **kk); mm = (px.index >= START) & (px.index <= END) & q.notna().values; _, av, _, tv = st(q[mm], ret[mm]); o["variants"][lab] = dict(alpha=av * 365, t=tv)
    if kind == "CT4":
        for n_ in (2, 8):
            f = cot(); s = (f.am_n - f.am_n.shift(n_) > 0).astype(float).where(f.am_n.shift(n_).notna()); w = pd.DataFrame(dict(sig=s.values, avail=f.avail.values), index=f.index).dropna()
            q = pd.Series(w.sig.values, pd.DatetimeIndex(w.avail.values)).groupby(level=0).last(); q = q.reindex(px.index.union(q.index)).ffill().reindex(px.index); mm = (px.index >= START) & (px.index <= END) & q.notna().values
            _, av, _, tv = st(q[mm], ret[mm]); o["variants"]["和 %d 周前比" % n_] = dict(alpha=av * 365, t=tv)
    oe, _ = timing(kind, "ETHUSDT", "eth", variants=False) if kind != "CT4" or True else (None, None); o["variants"]["ETH（CME 以太坊期货，2021 年起）"] = dict(alpha=oe["alpha"], t=oe["t"])
    c = {"择时超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


NAMES = {"CT1": (273, "CME 比特币期货里资产管理人的净多占比高于之前 26 周的中位数，就持有 BTC"), "CT2": (274, "CME 比特币期货里杠杆基金净空得比之前 26 周的中位数多，就持有 BTC"),
         "CT3": (275, "CME 比特币期货里散户（不用申报的小户）净多占比低于之前 26 周的中位数，就持有 BTC"), "CT4": (276, "CME 比特币期货里资产管理人的净多张数比 4 周前多，就持有 BTC")}


def main():
    px = price()
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in NAMES:
            p = daily_pos(k, px); p = p[(p.index >= START) & (p.index <= END)].dropna(); print(k, "%s 起 %d 天，换仓 %d 次，持有 %.0f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        return
    R = {}
    for k in NAMES:
        o, df = timing(k); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail72_%s.csv" % k))
        print(o["no"], k, o["verdict"], "|", {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in")}, "| 变体", {a: round(b["alpha"], 3) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results72.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
