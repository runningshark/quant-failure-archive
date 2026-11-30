# -*- coding: utf-8 -*-
"""第七十一轮（第 269–272 条）：用 BTC 的信号做纳指；21–23 点用挂单进场。
用法：py r71.py count   只数信号，不算收益
      py r71.py         全部运行，结果写到 results/results71.json"""
import json, math, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, shift_test

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE = 3.75
FEE_ETF = 0.001                 # 纳指每次换仓每边 0.10%（和以前一样保守）
MAKER, TAKER, SLIP = 0.0002, 0.0005, 0.0001   # 币安 U 本位合约普通用户的挂单、吃单费率，出场另加 0.01% 滑点
RT = MAKER + TAKER + SLIP       # 一进一出 0.08%
SPLIT_NQ = pd.Timestamp("2020-01-01"); SPLIT_MK = pd.Timestamp("2024-01-01")


def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std() > 0 else float("nan")


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


# ---------- 数据 ----------
def nasdaq():
    x = pd.read_csv(os.path.join(D, "NASDAQCOM.csv"), parse_dates=["observation_date"]).dropna(); x.index = x.observation_date; px = x.NASDAQCOM.astype(float)
    r = pd.read_csv(os.path.join(D, "DTB3.csv"), parse_dates=["observation_date"]); r.index = r.observation_date; rf = pd.to_numeric(r.DTB3, errors="coerce").reindex(px.index).ffill() / 100.0 / 252.0
    return px, rf


def btc_cm():
    x = pd.read_csv(os.path.join(D, "coinmetrics_btc.csv")); x.index = pd.to_datetime(x.time); return x.PriceUSD.astype(float)


def btc_h1():
    x = pd.read_csv(os.path.join(D, "btc_spot_1h.csv.gz")); x.index = pd.to_datetime(x.t, unit="ms"); return x.c.astype(float)


def m30(sym):
    x = pd.read_csv(os.path.join(D, "m30_%s.csv.gz" % sym)); x.index = pd.to_datetime(x.t, unit="ms"); return x[["o", "h", "l", "c"]].astype(float)


# ---------- 269 NQ1 · BTC 在 50 日均线上方、20 天涨幅为正，就持有纳指 ----------
def nq1_pos(sma=50, roc=20, same_day=False):
    """每周第一个美股交易日 D 做决定，用 BTC 到 D 那天 00:00 UTC 为止的日收盘（Coin Metrics 的 D−1 日）。
    主规则：仓位从 D 的收盘起生效（吃到 D+1 起的涨跌）。same_day=True：从 D−1 的收盘起生效（比实际早 3 到 4 小时知道 BTC，只作变体）。"""
    px, _ = nasdaq(); b = btc_cm(); sig = (b > b.rolling(sma).mean()) & (b / b.shift(roc) - 1.0 > 0)
    days = px.index; wk = days.to_period("W-SUN"); first = pd.Series(days, days).groupby(wk).transform("min") == days
    pos = pd.Series(np.nan, days)
    for d in days[first.values]:
        v = sig.get(d - pd.Timedelta(days=1))
        if v is None or pd.isna(v): continue
        pos[d] = float(bool(v))
    pos = pos.ffill()
    if same_day: pos = pos.shift(-1)          # 第 D−1 天收盘就换成 D 的决定
    return pos


# ---------- 270 NQ2 · BTC 跌破 30 天（720 根 1 小时）布林下轨就把纳指换成现金 ----------
def nq2_pos(n=720, k=2.0):
    """每个美股交易日 t：用 BTC 1 小时线到 20:00 UTC 为止（美股收盘前）的最后一根收盘，
    低于前 n 根（含这根）收盘的平均 − k 倍标准差，就在 t 的收盘换成现金；否则持有纳指。"""
    px, _ = nasdaq(); c = btc_h1(); lo = c.rolling(n).mean() - k * c.rolling(n).std(ddof=0); below = (c < lo) & lo.notna()
    at = below[below.index.hour == 19]; at.index = at.index.normalize()     # 19:00 那根在 20:00 收盘
    ok = lo[lo.index.hour == 19].notna(); ok.index = ok.index.normalize()
    pos = pd.Series(np.nan, px.index); v = (~at).astype(float).where(ok)
    pos[:] = v.reindex(px.index).values
    return pos


def nq_timing(pos, start, end=None, variants=None, cost=FEE_ETF):
    px, rf = nasdaq(); r = px.pct_change(); ex = r - rf
    m = (pos.index >= start) & pos.notna().values & r.notna().values
    if end: m &= pos.index <= end
    p, x, f = pos[m].astype(float), ex[m], rf[m]
    def st(pp, xx, c=cost):
        held = pp.shift(1).fillna(pp.iloc[0]); net = held * xx - c * (pp - held).abs(); a, b, t = ols_alpha(net.values, xx.values); return net, a, b, t
    net, a, beta, t = st(p, x); tr, te = p.index < SPLIT_NQ, p.index >= SPLIT_NQ
    _, a_tr, _, t_tr = st(p[tr], x[tr]); _, a_te, _, t_te = st(p[te], x[te]); _, a2, _, t2 = st(p, x, 2 * cost); sp, ns = shift_test(p, x, cost)
    eq = lambda z: float((1.0 + z).prod()); held = p.shift(1).fillna(p.iloc[0])
    strat = net + f; sd = lambda z: float(z.mean() / z.std() * math.sqrt(252))
    o = dict(n=int(len(p)), start=str(p.index[0].date()), end=str(p.index[-1].date()), alpha=a * 252, t=t, beta=beta, alpha_train=a_tr * 252, t_train=t_tr, alpha_test=a_te * 252, t_test=t_te, alpha_cost2=a2 * 252, t_cost2=t2, shift_p=sp, n_shift=ns,
             switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(held.mean()), sharpe_rule=sd(net), sharpe_hold=sd(x), eq_rule=eq(strat), eq_hold=eq(x + f),
             mdd=float(((1 + strat).cumprod() / (1 + strat).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + x + f).cumprod() / (1 + x + f).cumprod().cummax() - 1).min()),
             ann_in=float(x[held > 0].mean() * 252), ann_out=float(x[held == 0].mean() * 252) if (held == 0).any() else float("nan"),
             by_year={int(y): [float((1 + g).prod() - 1), float((1 + x[g.index] + f[g.index]).prod() - 1)] for y, g in strat.groupby(strat.index.year)})
    o["variants"] = {}
    for k, v in (variants or {}).items():
        mm = (v.index >= start) & v.notna().values & r.notna().values
        if end: mm &= v.index <= end
        _, av, _, tv = st(v[mm].astype(float), ex[mm]); o["variants"][k] = dict(alpha=av * 252, t=tv)
    c = {"择时超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


def run_nq1():
    var = {"30 日均线": nq1_pos(30), "70 日均线": nq1_pos(70), "10 天涨幅": nq1_pos(roc=10), "30 天涨幅": nq1_pos(roc=30), "提前一天生效（略带未来信息）": nq1_pos(same_day=True)}
    return nq_timing(nq1_pos(), "2014-01-01", end="2026-05-22", variants=var)   # Coin Metrics 的 BTC 价格到 2026-05-23


def run_nq2():
    var = {"1.5 个标准差": nq2_pos(k=1.5), "2.5 个标准差": nq2_pos(k=2.5), "360 根（15 天）": nq2_pos(n=360), "1,440 根（60 天）": nq2_pos(n=1440)}
    return nq_timing(nq2_pos(), "2017-10-01", variants=var)


# ---------- 271、272 · 21–23 点挂单进场 ----------
def maker_trades(sym, start_hour=21, offset=0.0):
    """每个 UTC 日：start_hour:00 那根 30 分钟 K 线开盘时，在开盘价 × (1 − offset) 挂买单；之后 4 根 30 分钟 K 线里
    最低价严格低于挂单价才算成交（等于价不算，模拟排队）。成交了就在第 4 根收盘（start_hour+2 点）市价卖出。"""
    x = m30(sym); o, l, c = x.o.values, x.l.values, x.c.values; idx = x.index
    st = np.where((idx.hour == start_hour) & (idx.minute == 0))[0]; rows = []
    for i in st:
        if i + 4 > len(c) or idx[i + 3] - idx[i] != pd.Timedelta(minutes=90): continue
        L = o[i] * (1 - offset); fill = l[i:i + 4].min() < L
        rows.append(dict(t=idx[i].normalize(), filled=bool(fill), gross=(c[i + 3] / L - 1.0) if fill else np.nan, mkt=c[i + 3] / o[i] - 1.0))
    return pd.DataFrame(rows)


def run_mk(sym):
    allt = maker_trades(sym); allt = allt[allt.t >= "2020-03-02"]; ev = allt[allt.filled].copy()
    ctl = pd.concat([maker_trades(sym, h) for h in range(0, 22) if h != 21]); ctl = ctl[ctl.filled & (ctl.t >= "2020-03-02")]
    net, net2 = ev.gross - RT, ev.gross - 2 * RT; tr, te = net[ev.t < SPLIT_MK], net[ev.t >= SPLIT_MK]; diff, td = welch(ev.gross, ctl.gross)
    o = dict(n=int(len(ev)), n_days=int(len(allt)), fill_rate=float(allt.filled.mean()), mean=float(net.mean()), t=tstat(net), gross=float(ev.gross.mean()), t_gross=tstat(ev.gross), win=float((net > 0).mean()),
             n_train=int(len(tr)), mean_train=float(tr.mean()), t_train=tstat(tr), n_test=int(len(te)), mean_test=float(te.mean()), t_test=tstat(te), mean_cost2=float(net2.mean()), t_cost2=tstat(net2),
             ctl_gross=float(ctl.gross.mean()), n_ctl=int(len(ctl)), vs_ctl=diff, vs_ctl_t=td, mkt_all=float(allt.mkt.mean()), mkt_filled=float(ev.mkt.mean()), mkt_unfilled=float(allt.mkt[~allt.filled].mean()),
             taker_rt_mean=float((allt.mkt - 2 * TAKER - 2 * SLIP).mean()), taker_rt_t=tstat(allt.mkt - 2 * TAKER - 2 * SLIP),
             by_year={int(y): [int(len(g)), float(g.mean())] for y, g in net.groupby(ev.t.dt.year.values)})
    var = {}
    for lab, kw in [("挂在开盘价下方 0.05%", dict(offset=0.0005)), ("挂在开盘价下方 0.10%", dict(offset=0.001)), ("22 点开始（22–24 点）", dict(start_hour=22)), ("20 点开始（20–22 点）", dict(start_hour=20))]:
        v = maker_trades(sym, **kw); v = v[v.filled & (v.t >= "2020-03-02")]; var[lab] = dict(n=int(len(v)), mean=float(v.gross.mean() - RT), t=tstat(v.gross - RT))
    o["variants"] = var
    c = {"净收益 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2, "比其他时段多的部分为正且 t ≥ 2": diff > 0 and td >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and diff > 0) else "失败")
    return o, ev


NAMES = {"NQ1": (269, "BTC 在 50 日均线上方而且 20 天涨幅为正，就持有纳指，否则拿现金（每周一）"), "NQ2": (270, "BTC 跌破 30 天布林下轨（1 小时线，2 个标准差）就把纳指换成现金"),
         "MK1": (271, "BTC 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出"), "MK2": (272, "ETH 永续 21–23 点做多，在 21 点开盘价挂买单进场，23 点市价出")}


def count():
    for lab, p, s in [("NQ1", nq1_pos(), "2014-01-01"), ("NQ2", nq2_pos(), "2017-10-01")]:
        q = p[(p.index >= s) & p.notna().values]; q = q[q.index <= ("2026-05-22" if lab == "NQ1" else "2026-12-31")]; print(lab, "%s 到 %s，%d 天，换仓 %d 次，持有 %.0f%%" % (q.index[0].date(), q.index[-1].date(), len(q), (q.diff().fillna(0) != 0).sum(), 100 * q.mean()))
    for k, v in [("30 日均线", nq1_pos(30)), ("70 日均线", nq1_pos(70)), ("10 天", nq1_pos(roc=10)), ("30 天", nq1_pos(roc=30))]:
        q = v[v.index >= "2014-01-01"].dropna(); print("  NQ1", k, "换仓", int((q.diff().fillna(0) != 0).sum()))
    for sym in ("BTCUSDT", "ETHUSDT"):
        a = maker_trades(sym); a = a[a.t >= "2020-03-02"]; print(sym, "%d 天，挂单成交 %d 天（%.0f%%），2024 年以前成交 %d 天" % (len(a), a.filled.sum(), 100 * a.filled.mean(), (a.filled & (a.t < SPLIT_MK)).sum()))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count": return count()
    R = {}
    for k, fn in [("NQ1", run_nq1), ("NQ2", run_nq2), ("MK1", lambda: run_mk("BTCUSDT")), ("MK2", lambda: run_mk("ETHUSDT"))]:
        o, df = fn(); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail71_%s.csv" % k))
        print(o["no"], k, o["verdict"], "|", {a: round(b, 5) if isinstance(b, float) else b for a, b in o.items() if a in ("n", "fill_rate", "mean", "t", "gross", "alpha", "t_train", "t_test", "vs_ctl", "vs_ctl_t", "shift_p", "t_cost2", "switches", "sharpe_rule", "sharpe_hold")}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results71.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
