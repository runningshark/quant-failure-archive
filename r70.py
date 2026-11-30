# -*- coding: utf-8 -*-
"""第七十轮 · 从 Quantpedia、QuantConnect 找来的六个方向（第 259–268 条）。
用法：py r70.py count   只数信号，不算收益
      py r70.py         全部运行，结果写到 results/results70.json"""
import json, math, os, sys
import numpy as np, pandas as pd
from dateutil.easter import easter
from numba import njit
from common import nw_t, ols_alpha, net_returns, shift_test

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
FEE = 0.001                      # 每边成本
HURDLE = 3.75                    # 累计 265 个检验的 Bonferroni 是 3.73
SPLIT_H = pd.Timestamp("2024-01-01")   # 小时线、日线事件类：训练段到 2023 年底
SPLIT_D = pd.Timestamp("2020-01-01")   # 2013 年起的日线择时：训练段到 2019 年底（和第九、十六轮相同）
DAY = pd.Timedelta(days=1)


# ---------- 数据 ----------
def h1():
    x = pd.read_csv(os.path.join(D, "btc_spot_1h.csv.gz")); x.index = pd.to_datetime(x.t, unit="ms"); return x[["o", "c"]].astype(float)


def d1(name="spot_BTCUSDT.csv"):
    x = pd.read_csv(os.path.join(D, name)); x.index = pd.to_datetime(x.open_time, unit="ms"); return x.close.astype(float)


def cm():
    x = pd.read_csv(os.path.join(D, "coinmetrics_btc.csv")); x.index = pd.to_datetime(x.time); return x[["PriceUSD", "AdrActCnt", "SplyCur"]].astype(float)


def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))) if len(x) > 2 and x.std() > 0 else float("nan")


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))


def judge_event(ev, diff, tdiff, extra=None):
    """ev：DataFrame（t、gross）。净收益 = gross − 2·FEE；成本翻倍 = gross − 4·FEE。"""
    net, net2 = ev.gross - 2 * FEE, ev.gross - 4 * FEE; tr, te = net[ev.t < SPLIT_H], net[ev.t >= SPLIT_H]
    o = dict(n=int(len(ev)), mean=float(net.mean()), t=tstat(net), gross=float(ev.gross.mean()), t_gross=tstat(ev.gross), win=float((net > 0).mean()), n_train=int(len(tr)), mean_train=float(tr.mean()), t_train=tstat(tr),
             n_test=int(len(te)), mean_test=float(te.mean()), t_test=tstat(te), mean_cost2=float(net2.mean()), t_cost2=tstat(net2), vs_ctl=float(diff), vs_ctl_t=float(tdiff), worst=float(net.min()), best=float(net.max()),
             by_year={int(y): [int(len(g)), float(g.mean())] for y, g in net.groupby(ev.t.dt.year.values)})
    c = {"净收益 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段都为正且 t ≥ 2": o["mean_train"] > 0 and o["mean_test"] > 0 and o["t_train"] >= 2 and o["t_test"] >= 2, "比对照多的部分为正且 t ≥ 2": diff > 0 and tdiff >= 2, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2}
    c = {k: bool(v) for k, v in c.items()}; o["checks"] = c; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["mean_train"] > 0 and o["mean_test"] > 0 and diff > 0) else "失败")
    if extra: o.update(extra)
    return o


# ---------- 259、260 · 美国节假日 ----------
def nyse_holidays(y0=2017, y1=2026):
    """纽约证券交易所的休市日（按规则算；不含国丧等临时休市）。"""
    def nth(y, m, wd, n): d = pd.Timestamp(y, m, 1); d += pd.Timedelta(days=(wd - d.weekday()) % 7); return d + pd.Timedelta(days=7 * (n - 1))
    def last_mon(y, m): d = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0); return d - pd.Timedelta(days=d.weekday())
    def obs(d, sat_to_fri=True):
        if d.weekday() == 5: return d - DAY if sat_to_fri else None
        return d + DAY if d.weekday() == 6 else d
    out = []
    for y in range(y0, y1 + 1):
        hs = [obs(pd.Timestamp(y, 1, 1), sat_to_fri=False), nth(y, 1, 0, 3), nth(y, 2, 0, 3), pd.Timestamp(easter(y)) - 2 * DAY, last_mon(y, 5), obs(pd.Timestamp(y, 6, 19)) if y >= 2022 else None,
              obs(pd.Timestamp(y, 7, 4)), nth(y, 9, 0, 1), nth(y, 11, 3, 4), obs(pd.Timestamp(y, 12, 25))]
        out += [h for h in hs if h is not None]
    return sorted(out)


def holiday_trades(px, n_high=None, late=0):
    """D−1（节前最后一个交易日）那天的 UTC 日收盘买，D+1（节后第一个交易日）那天的 UTC 日收盘卖。"""
    hol = set(nyse_holidays()); is_td = lambda d: d.weekday() < 5 and d not in hol; rows = []
    for h in sorted(hol):
        a = h - DAY
        while not is_td(a): a -= DAY
        b = h + DAY
        while not is_td(b): b += DAY
        a += late * DAY
        if a not in px.index or b not in px.index or a - 20 * DAY not in px.index or a >= b: continue
        if n_high and not px[a] > px[a - n_high * DAY:a - DAY].max(): continue
        rows.append(dict(t=a, exit=b, hol=h, days=(b - a).days, gross=px[b] / px[a] - 1.0))
    return pd.DataFrame(rows)


def holiday_controls(px, ev, k=20, seed=70259):
    """每笔配 k 笔对照：前后 90 天里随机挑一天开始，拿同样的天数，不和任何节假日窗口重叠。"""
    rng = np.random.RandomState(seed); allw = holiday_trades(px); busy = set()
    for r in allw.itertuples():
        busy |= set(pd.date_range(r.t, r.exit))
    out = []
    for r in ev.itertuples():
        cand = [s for s in pd.date_range(r.t - 90 * DAY, r.t + 90 * DAY) if s in px.index and s + r.days * DAY in px.index and not (set(pd.date_range(s, s + r.days * DAY)) & busy)]
        pick = rng.choice(len(cand), size=k, replace=False); out.append(np.mean([px[cand[i] + r.days * DAY] / px[cand[i]] - 1.0 for i in pick]))
    return np.array(out)


def run_hd(n_high=None):
    px = d1(); ev = holiday_trades(px, n_high); ctl = holiday_controls(px, ev); d = ev.gross.values - ctl
    o = judge_event(ev, d.mean(), tstat(d), dict(ctl_gross=float(ctl.mean())))
    var = {"晚一天进场": holiday_trades(px, n_high, late=1), "只做长周末（持有 ≥ 4 天）": ev[ev.days >= 4], "只做周中的节假日（持有 2 天）": ev[ev.days == 2]}
    if n_high: var.update({"10 天新高": holiday_trades(px, 10), "20 天新高": holiday_trades(px, 20)})
    o["variants"] = {k: dict(n=int(len(v)), mean=float(v.gross.mean() - 2 * FEE), t=tstat(v.gross - 2 * FEE)) for k, v in var.items()}
    return o, ev.assign(ctl=ctl)


# ---------- 261–263 · 21–23 点的条件版 ----------
def session_table():
    """每个 UTC 日：21:00 那根的开盘买、22:00 那根的收盘（23:00）卖；条件都在当天 00:00 用之前的数据判断。"""
    h = h1(); o21 = h.o[h.index.hour == 21]; c22 = h.c[h.index.hour == 22]
    o21.index = o21.index.normalize(); c22.index = c22.index.normalize()
    t = pd.DataFrame(dict(gross=c22 / o21 - 1.0)).dropna()
    dc = h.c[h.index.hour == 23]; dc.index = dc.index.normalize() + DAY           # 当天 00:00 时已知的上一日收盘
    for k in (10, 20, 50, 200): t["up%d" % k] = (dc > dc.rolling(k).mean()).reindex(t.index)
    lr = np.log(h.c).diff(); v = lr.rolling(720).std(); v0 = v[v.index.hour == 23]; v0.index = v0.index.normalize() + DAY   # 到 00:00 为止最近 720 根
    t["vol"] = v0.reindex(t.index); t["med"] = v0.rolling(365).median().reindex(t.index)
    t["hivol"] = t.vol > t.med; t["fri"] = t.index.weekday == 4; t["wd"] = t.index.weekday
    t = t[(t.index >= "2018-10-01") & t.med.notna()]; t["t"] = t.index
    return t


SE = [dict(no=261, id="SE1", name="21–23 点做多，只在周五做", cond=lambda t: t.fri),
      dict(no=262, id="SE2", name="21–23 点做多，只在上升日做（00:00 时价格在 50 日均线上方）", cond=lambda t: t.up50.astype(bool)),
      dict(no=263, id="SE3", name="21–23 点做多，只在高波动日做（30 天波动率高于它一年的中位数）", cond=lambda t: t.hivol)]


def run_se(sp, t=None):
    t = session_table() if t is None else t; m = sp["cond"](t).values; ev, ctl = t[m], t[~m]; diff, td = welch(ev.gross, ctl.gross)
    o = judge_event(ev, diff, td, dict(ctl_gross=float(ctl.gross.mean()), n_ctl=int(len(ctl)), all_gross=float(t.gross.mean()), all_t_gross=tstat(t.gross)))
    if sp["id"] == "SE1": var = {"周四": t.wd == 3, "周六": t.wd == 5, "周日": t.wd == 6, "周一到周三": t.wd <= 2}
    elif sp["id"] == "SE2": var = {"10 日均线": t.up10.astype(bool), "20 日均线": t.up20.astype(bool), "200 日均线": t.up200.astype(bool), "下跌日（50 日均线下方）": ~t.up50.astype(bool)}
    else: var = {"低波动日": ~t.hivol, "高波动而且上升日": t.hivol & t.up50.astype(bool), "高波动而且周五": t.hivol & t.fri}
    o["variants"] = {k: dict(n=int(v.sum()), mean=float(t.gross[v.values].mean() - 2 * FEE), gross=float(t.gross[v.values].mean()), t_gross=tstat(t.gross[v.values])) for k, v in var.items()}
    o["maker"] = dict(mean=float(ev.gross.mean() - 0.0004), t=tstat(ev.gross - 0.0004))      # 每边 0.02%（挂单费率，不保证成交），只作参考
    return o, ev[["t", "gross"]]


# ---------- 264 · BTC 和黄金的双动量 ----------
def gold_weights(X=8, late=0, volcap=None):
    b, g = d1(), d1("spot_PAXGUSDT.csv"); idx = b.index.intersection(g.index); b, g = b[idx], g[idx]
    rb, rg = b / b.shift(7 * X) - 1.0, g / g.shift(7 * X) - 1.0; wb = pd.Series(np.nan, idx); wg = pd.Series(np.nan, idx)
    dec = (idx.weekday == (2 + late) % 7) & rb.notna().values
    pick_b = (rb > rg) & (rb > 0); pick_g = (rg > rb) & (rg > 0)
    sb = sg = 1.0
    if volcap:
        wk = lambda p: (p / p.shift(7) - 1.0).rolling(7 * 12).apply(lambda z: np.std(z[6::7], ddof=1), raw=True) * math.sqrt(52)
        sb, sg = (volcap / wk(b)).clip(upper=1.0), (volcap / wk(g)).clip(upper=1.0); dec = dec & sb.notna().values
    wb[dec] = (pick_b * sb)[dec]; wg[dec] = (pick_g * sg)[dec]
    first = idx[dec][0]; wb, wg = wb.ffill().fillna(0.0), wg.ffill().fillna(0.0)
    return b, g, wb, wg, first


def alpha2(net, X, lags=10):
    """net 对两个因子回归的截距和 Newey-West t。"""
    y = np.asarray(net, float); A = np.column_stack([np.ones(len(y))] + [np.asarray(x, float) for x in X]); bt = np.linalg.lstsq(A, y, rcond=None)[0]; u = y - A @ bt; Xu = A * u[:, None]; S = Xu.T @ Xu
    for k in range(1, lags + 1):
        G = Xu[k:].T @ Xu[:-k]; S += (1.0 - k / (lags + 1.0)) * (G + G.T)
    Xi = np.linalg.inv(A.T @ A); V = Xi @ S @ Xi
    return float(bt[0]), float(bt[0] / math.sqrt(V[0, 0])), bt[1:].tolist()


def gold_net(b, g, wb, wg, first, cost=FEE):
    r_b, r_g = b.pct_change(), g.pct_change(); hb, hg = wb.shift(1).fillna(0.0), wg.shift(1).fillna(0.0)
    net = hb * r_b + hg * r_g - cost * ((wb - hb).abs() + (wg - hg).abs()); m = net.index > first
    return net[m], r_b[m], r_g[m]


def run_gm():
    out = {}
    def one(wts, cost=FEE):
        b, g, wb, wg, first = wts; net, rb, rg = gold_net(b, g, wb, wg, first, cost); a, t, beta = alpha2(net, [rb, rg]); return net, rb, rg, a, t, beta
    W = gold_weights(8); net, rb, rg, a, t, beta = one(W); tr, te = net.index < SPLIT_H, net.index >= SPLIT_H
    a_tr, t_tr, _ = alpha2(net[tr], [rb[tr], rg[tr]]); a_te, t_te, _ = alpha2(net[te], [rb[te], rg[te]]); _, _, _, a2, t2, _ = one(W, 2 * FEE)
    b, g, wb, wg, first = W; m = wb.index > first; pb, pg, r1, r2 = wb[m].values, wg[m].values, rb.values, rg.values; n = len(pb); A = np.column_stack([np.ones(n), r1, r2]); P = np.linalg.pinv(A)[0]
    def al(k):
        qb, qg = np.roll(pb, k), np.roll(pg, k); hb, hg = np.concatenate([[0.0], qb[:-1]]), np.concatenate([[0.0], qg[:-1]]); return float(P @ (hb * r1 + hg * r2 - FEE * (np.abs(qb - hb) + np.abs(qg - hg))))
    real = al(0); sh = np.array([al(k) for k in range(180, n - 180 + 1)]); p = float(((sh >= real).sum() + 1.0) / (len(sh) + 1.0))
    eq = lambda x: float((1.0 + x).prod())
    var = {}
    for lab, w in [("回看 4 周", gold_weights(4)), ("回看 12 周", gold_weights(12)), ("晚一天（周四）", gold_weights(8, late=1)), ("加 20% 的波动率上限", gold_weights(8, volcap=0.20))]:
        _, _, _, av, tv, _ = one(w); var[lab] = dict(alpha=av * 365, t=tv)
    w4, w8, w12 = gold_weights(4), W, gold_weights(12); wbc, wgc = (w4[2] + w8[2] + w12[2]) / 3.0, (w4[3] + w8[3] + w12[3]) / 3.0
    _, _, _, av, tv, _ = one((b, g, wbc, wgc, w12[4])); var["4、8、12 周各占三分之一"] = dict(alpha=av * 365, t=tv)
    sw = int((((wb[m].diff().abs() + wg[m].diff().abs()) > 0)).sum())
    o = dict(n=int(n), start=str(net.index[0].date()), end=str(net.index[-1].date()), alpha=a * 365, t=t, beta_btc=beta[0], beta_gold=beta[1], alpha_train=a_tr * 365, t_train=t_tr, alpha_test=a_te * 365, t_test=t_te, alpha_cost2=a2 * 365, t_cost2=t2, shift_p=p, n_shift=int(len(sh)),
             switches=sw, share_btc=float(pb.mean()), share_gold=float(pg.mean()), share_cash=float(1 - pb.mean() - pg.mean()), eq_rule=eq(net), eq_btc=eq(rb), eq_gold=eq(rg), eq_5050=eq(0.5 * rb + 0.5 * rg),
             mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()), mdd_btc=float(((1 + rb).cumprod() / (1 + rb).cumprod().cummax() - 1).min()), variants=var,
             by_year={int(y): [float((1 + x).prod() - 1), float((1 + rb[x.index]).prod() - 1), float((1 + rg[x.index]).prod() - 1)] for y, x in net.groupby(net.index.year)})
    return finish_timing(o), pd.DataFrame(dict(w_btc=wb[m], w_gold=wg[m], net=net))


def finish_timing(o):
    c = {"择时超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    c = {k: bool(v) for k, v in c.items()}; o["checks"] = c; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o


# ---------- 265、267 · BTC 日线择时（Coin Metrics，2013 年起） ----------
def timing(pos, px, start="2013-01-01", variants=None, cost=FEE):
    ret = px.pct_change(); m = pos.index >= start; pos, ret = pos[m].astype(float), ret[m]
    def st(p, r, c=cost):
        net = net_returns(p, r, c); a, b, t = ols_alpha(net.values, r.values); return net, a, b, t
    net, a, beta, t = st(pos, ret); tr, te = pos.index < SPLIT_D, pos.index >= SPLIT_D
    _, a_tr, _, t_tr = st(pos[tr], ret[tr]); _, a_te, _, t_te = st(pos[te], ret[te]); _, a2, _, t2 = st(pos, ret, 2 * cost); p, ns = shift_test(pos, ret, cost)
    held = pos.shift(1).fillna(0.0); eq = lambda x: float((1.0 + x).prod())
    ch = pos.diff().fillna(0.0); trades = [(str(d.date()), "买" if v > 0 else "卖", float(px[d])) for d, v in ch[ch != 0].items()]
    o = dict(n=int(len(pos)), alpha=a * 365, t=t, beta=beta, alpha_train=a_tr * 365, t_train=t_tr, alpha_test=a_te * 365, t_test=t_te, alpha_cost2=a2 * 365, t_cost2=t2, shift_p=p, n_shift=ns, switches=int((ch != 0).sum()), share_in=float(pos.mean()),
             eq_rule=eq(net), eq_hold=eq(ret), ann_in=float(ret[held > 0].mean() * 365), ann_out=float(ret[held == 0].mean() * 365) if (held == 0).any() else float("nan"),
             mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + ret).cumprod() / (1 + ret).cumprod().cummax() - 1).min()), trades=trades[:60],
             variants={k: (lambda z: dict(alpha=z[1] * 365, t=z[3], switches=int((v[m].astype(float).diff().fillna(0) != 0).sum())))(st(v[m].astype(float), ret)) for k, v in (variants or {}).items()})
    return finish_timing(o), pd.DataFrame(dict(pos=pos, net=net))


def band_state(rank, hi, lo):
    """满仓时 rank ≥ hi 就空仓，空仓时 rank ≤ lo 就回场；一开始满仓。"""
    r = rank.values; out = np.ones(len(r)); s = 1.0
    for i in range(len(r)):
        if np.isfinite(r[i]):
            if s == 1.0 and r[i] >= hi: s = 0.0
            elif s == 0.0 and r[i] <= lo: s = 1.0
        out[i] = s
    return pd.Series(out, rank.index)


def hist_rank(x, window=1460, minp=730):
    """x[t] 在它之前 window 天（不含 t；window=None 就是全部历史）的值里的百分位。"""
    v = x.values; out = np.full(len(v), np.nan)
    for i in range(len(v)):
        if np.isfinite(v[i]):
            w = v[(0 if window is None else max(0, i - window)):i]; w = w[np.isfinite(w)]
            if len(w) >= minp: out[i] = float((w <= v[i]).mean())
    return pd.Series(out, x.index)


def metcalfe_pos(kind="n2", hi=0.8, lo=0.2, window=730):
    """市值 ÷ 网络价值（活跃地址 30 天平均的函数）的对数，取它在之前 window 天里的百分位；决定只用到前一天的指标。"""
    c = cm(); n = c.AdrActCnt.rolling(30).mean(); cap = np.log(c.PriceUSD * c.SplyCur)
    if kind == "n2": m = cap - 2.0 * np.log(n)
    elif kind == "nlogn": m = cap - np.log(n * np.log(n))
    elif kind == "n1": m = cap - np.log(n)
    return band_state(hist_rank(m, window).shift(1), hi, lo), c.PriceUSD


def run_mc():
    pos, px = metcalfe_pos(); var = {"90% 卖、10% 买": metcalfe_pos(hi=0.9, lo=0.1)[0], "70% 卖、30% 买": metcalfe_pos(hi=0.7, lo=0.3)[0], "n·ln n（Odlyzko）": metcalfe_pos("nlogn")[0], "百分位用之前 3 年": metcalfe_pos(window=1095)[0], "百分位用之前 4 年": metcalfe_pos(window=1460)[0], "百分位用全部历史（最初的写法）": metcalfe_pos(window=None)[0]}
    return timing(pos, px, variants=var)


@njit(cache=True)
def _fwd(r, mu, var, A, pi):
    T = len(r); al = np.zeros((T, 2)); c = np.zeros(T)
    for t in range(T):
        for j in range(2):
            e = math.exp(-0.5 * (r[t] - mu[j]) ** 2 / var[j]) / math.sqrt(2 * math.pi * var[j])
            p = pi[j] if t == 0 else al[t - 1, 0] * A[0, j] + al[t - 1, 1] * A[1, j]
            al[t, j] = p * e
        c[t] = al[t, 0] + al[t, 1]
        if c[t] <= 0.0: c[t] = 1e-300
        al[t, 0] /= c[t]; al[t, 1] /= c[t]
    return al, c


@njit(cache=True)
def _em(r, iters):
    """两个状态的高斯隐马尔可夫模型，Baum-Welch。初值：|r − 中位数| 小的一半是状态 0，大的一半是状态 1。"""
    T = len(r); med = np.median(r); dev = np.abs(r - med); cut = np.median(dev)
    mu = np.zeros(2); var = np.zeros(2); cnt = np.zeros(2)
    for t in range(T):
        j = 0 if dev[t] <= cut else 1; mu[j] += r[t]; cnt[j] += 1
    mu /= cnt
    for t in range(T):
        j = 0 if dev[t] <= cut else 1; var[j] += (r[t] - mu[j]) ** 2
    var /= cnt
    A = np.array([[0.95, 0.05], [0.05, 0.95]]); pi = np.array([0.5, 0.5])
    for _ in range(iters):
        al, c = _fwd(r, mu, var, A, pi); be = np.ones((T, 2)); e = np.zeros((T, 2))
        for t in range(T):
            for j in range(2): e[t, j] = math.exp(-0.5 * (r[t] - mu[j]) ** 2 / var[j]) / math.sqrt(2 * math.pi * var[j])
        for t in range(T - 2, -1, -1):
            for i in range(2): be[t, i] = (A[i, 0] * e[t + 1, 0] * be[t + 1, 0] + A[i, 1] * e[t + 1, 1] * be[t + 1, 1]) / c[t + 1]
        g = al * be; xi = np.zeros((2, 2))
        for t in range(T - 1):
            for i in range(2):
                for j in range(2): xi[i, j] += al[t, i] * A[i, j] * e[t + 1, j] * be[t + 1, j] / c[t + 1]
        for i in range(2):
            s = xi[i, 0] + xi[i, 1]; A[i, 0] = xi[i, 0] / s; A[i, 1] = xi[i, 1] / s
        pi[0] = g[0, 0]; pi[1] = g[0, 1]
        for j in range(2):
            w = g[:, j].sum(); mu[j] = (g[:, j] * r).sum() / w; var[j] = max((g[:, j] * (r - mu[j]) ** 2).sum() / w, 1e-8)
    return mu, var, A, pi


def hmm_pos(refit=30, pick="mean", thr=0.5, window=None, iters=100, start="2013-01-01", end=None):
    """每 refit 天用到前一天为止的日收益重新估计；之后每天用同一组参数做滤波（只用到前一天的收益），
    “好状态”的概率 > thr 就持有。pick='mean'：均值高的状态；'var'：方差小的状态。"""
    c = cm(); px = c.PriceUSD if end is None else c.PriceUSD[:end]; lr = np.log(px).diff().dropna(); r = lr.values; idx = lr.index
    i0 = int(np.searchsorted(idx, pd.Timestamp(start))); pos = pd.Series(np.nan, px.index); par = []
    for k in range(i0, len(r) + 1, refit):
        lo = 0 if window is None else max(0, k - 1 - window)
        mu, var, A, pi = _em(r[lo:k - 1], iters)                 # 第 k 天收盘做决定，用到第 k−1 天为止的收益
        good = int(np.argmax(mu)) if pick == "mean" else int(np.argmin(var)); hi = min(k + refit, len(r) + 1)
        al, _ = _fwd(r[lo:hi - 1], mu, var, A, pi)               # al[t]：用到第 lo+t 天为止的收益的滤波概率
        for t in range(k, hi):
            if t < len(r): pos[idx[t]] = 1.0 if al[t - 1 - lo, good] > thr else 0.0
        par.append((str(idx[min(k, len(r) - 1)].date()), float(mu[0]), float(mu[1]), float(math.sqrt(var[0])), float(math.sqrt(var[1])), float(A[0, 0]), float(A[1, 1]), good))
    return pos.fillna(0.0), px, par


def run_hm(pick="mean"):
    pos, px, par = hmm_pos(pick=pick)
    var = {"概率门槛 0.7": hmm_pos(pick=pick, thr=0.7)[0], "每 365 天重新估计": hmm_pos(pick=pick, refit=365)[0], "只用最近 4 年估计": hmm_pos(pick=pick, window=1460)[0], "晚一天执行": pos.shift(1).fillna(0.0)}
    o, df = timing(pos, px, variants=var); o["params_first"], o["params_last"] = par[0], par[-1]; o["good_is_state1"] = float(np.mean([p[-1] for p in par])); o["n_refit"] = len(par)
    return o, df


# ---------- 266 · 日线、1 小时两个周期的 MACD ----------
def macd_sig(c, f=12, s=26, g=9):
    m = c.ewm(span=f, adjust=False).mean() - c.ewm(span=s, adjust=False).mean(); return m, m.ewm(span=g, adjust=False).mean()


def mt_entries(h, daily=True):
    m, s = macd_sig(h.c); cross = ((m > s) & (m.shift(1) <= s.shift(1))).values
    dc = h.c[h.index.hour == 23]; dc.index = dc.index.normalize(); dm, ds = macd_sig(dc); up = (dm > ds).shift(1)       # 日线信号在那一天收完之后才用
    upb = up.reindex(h.index.normalize()).fillna(False).values.astype(bool)
    return cross & upb if daily else cross


@njit(cache=True)
def _mt_sim(o, c, ent, i0, mode, fixed):
    """mode 0：进场后第一根不是阳线（收盘 ≤ 开盘）的那根收盘出；mode 1：固定拿 fixed 根。持仓时不再进场。"""
    n = len(c); ei = np.zeros(n, np.int64); xi = np.zeros(n, np.int64); k = 0; i = i0
    while i < n - 1:
        if ent[i]:
            j = i + 1
            if mode == 0:
                while j < n - 1 and c[j] > o[j]: j += 1
            else: j = min(i + fixed, n - 1)
            ei[k] = i; xi[k] = j; k += 1; i = j
        else: i += 1
    return ei[:k], xi[:k]


def mt_trades(mode=0, fixed=1, daily=True, late=0, start="2018-01-01"):
    h = h1(); ent = mt_entries(h, daily)
    if late: ent = np.concatenate([np.zeros(late, bool), ent[:-late]])
    i0 = int(np.searchsorted(h.index, pd.Timestamp(start))); ei, xi = _mt_sim(h.o.values, h.c.values, ent, i0, mode, fixed); c = h.c.values
    return pd.DataFrame(dict(t=h.index[ei], exit=h.index[xi], ei=ei, bars=xi - ei, gross=c[xi] / c[ei] - 1.0)), h


def mt_controls(ev, h, mode=0, fixed=1, k=20, seed=70266):
    """每笔配 k 笔对照：前后 720 根里随机挑一根收盘进场，用同样的出场规则。"""
    rng = np.random.RandomState(seed); o, c = h.o.values, h.c.values; n = len(c); out = np.zeros(len(ev))
    for q, i in enumerate(ev.ei.values):
        s = rng.randint(max(30, i - 720), min(n - 2, i + 720) + 1, size=k); tot = 0.0
        for a in s:
            j = a + 1
            if mode == 0:
                while j < n - 1 and c[j] > o[j]: j += 1
            else: j = min(a + fixed, n - 1)
            tot += c[j] / c[a] - 1.0
        out[q] = tot / k
    return out


def run_mt():
    ev, h = mt_trades(); ctl = mt_controls(ev, h); d = ev.gross.values - ctl
    o = judge_event(ev, d.mean(), tstat(d), dict(ctl_gross=float(ctl.mean()), bars_mean=float(ev.bars.mean()), bars_median=float(ev.bars.median())))
    var = {}
    for lab, kw in [("固定拿 1 根（文章的第二步）", dict(mode=1, fixed=1)), ("不看日线（只用 1 小时 MACD 金叉）", dict(daily=False)), ("晚一根进场", dict(late=1)), ("固定拿 24 根", dict(mode=1, fixed=24))]:
        v, _ = mt_trades(**kw); var[lab] = dict(n=int(len(v)), mean=float(v.gross.mean() - 2 * FEE), gross=float(v.gross.mean()), t_gross=tstat(v.gross))
    o["variants"] = var
    return o, ev.assign(ctl=ctl)


NAMES = {"HD1": (259, "美国节假日前买入 BTC（节前一个交易日收盘买，节后一个交易日收盘卖）"), "HD2": (260, "美国节假日前买入 BTC，只在进场那天收盘创 5 天新高时做"), "GM1": (264, "BTC 和黄金（PAXG）的双动量轮动（每周三，回看 8 周）"),
         "MC1": (265, "Metcalfe 定律估值（市值 ÷ 活跃地址的平方，在之前 2 年里的百分位 80% 卖、20% 买）"), "MT1": (266, "日线 MACD 向上时做 1 小时 MACD 金叉，第一根非阳线收盘出"), "HM1": (267, "隐马尔可夫两状态模型，均值高的状态概率过半就持有 BTC"), "HM2": (268, "隐马尔可夫两状态模型，方差小的状态概率过半就持有 BTC")}


def count():
    px = d1(); a, b = holiday_trades(px), holiday_trades(px, 5)
    print("HD1 节假日 %d 个（%s 到 %s），2024 年以前 %d 个；持有天数分布 %s" % (len(a), a.t.min().date(), a.t.max().date(), (a.t < SPLIT_H).sum(), a.days.value_counts().sort_index().to_dict()))
    print("HD2 进场那天收盘高于之前 5 天最高收盘的 %d 个，2024 年以前 %d 个；10 天 %d 个，20 天 %d 个" % (len(b), (b.t < SPLIT_H).sum(), len(holiday_trades(px, 10)), len(holiday_trades(px, 20))))
    t = session_table(); print("SE 共 %d 天（%s 到 %s）；周五 %d，上升日 %d，高波动日 %d；2024 年以前 %d 天" % (len(t), t.index.min().date(), t.index.max().date(), t.fri.sum(), t.up50.sum(), t.hivol.sum(), (t.index < SPLIT_H).sum()))
    b_, g_, wb, wg, first = gold_weights(8); m = wb.index > first; print("GM1 %s 起 %d 天；换仓 %d 次；BTC %.0f%%、黄金 %.0f%%、空仓 %.0f%% 的时间" % (first.date(), m.sum(), ((wb[m].diff().abs() + wg[m].diff().abs()) > 0).sum(), 100 * wb[m].mean(), 100 * wg[m].mean(), 100 * (1 - wb[m].mean() - wg[m].mean())))
    for lab, kw in [("MC1 主规则", {}), ("90/10", dict(hi=0.9, lo=0.1)), ("70/30", dict(hi=0.7, lo=0.3)), ("n·ln n", dict(kind="nlogn")), ("3 年", dict(window=1095)), ("4 年", dict(window=1460)), ("全部历史", dict(window=None))]:
        p, _ = metcalfe_pos(**kw); p = p[p.index >= "2013-01-01"]; ch = p.diff().fillna(0); print(lab, "换仓 %d 次，在场 %.0f%%：" % ((ch != 0).sum(), 100 * p.mean()), [(str(d.date()), "买" if v > 0 else "卖") for d, v in ch[ch != 0].items()])
    ev, _ = mt_trades(); print("MT1 %d 笔（%s 起），2024 年以前 %d 笔；持有根数 平均 %.1f、中位数 %d；固定 1 根 %d 笔；不看日线 %d 笔" % (len(ev), ev.t.min().date(), (ev.t < SPLIT_H).sum(), ev.bars.mean(), ev.bars.median(), len(mt_trades(mode=1)[0]), len(mt_trades(daily=False)[0])))
    for lab, kw in [("HM1 主规则", {}), ("方差小的状态", dict(pick="var")), ("门槛 0.7", dict(thr=0.7)), ("每 365 天", dict(refit=365)), ("最近 4 年", dict(window=1460))]:
        p, _, par = hmm_pos(**kw); p = p[p.index >= "2013-01-01"]; print(lab, "换仓 %d 次，在场 %.0f%%，重新估计 %d 次，好状态是状态 1 的比例 %.2f" % ((p.diff().fillna(0) != 0).sum(), 100 * p.mean(), len(par), np.mean([q[-1] for q in par])))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count": return count()
    R = {}; os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    def put(k, o, df, no=None, name=None):
        o["no"], o["name"], o["id"] = (no, name, k) if no else (NAMES[k][0], NAMES[k][1], k); R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail70_%s.csv" % k))
        print(o["no"], k, o["verdict"], "|", {a: (round(b, 4) if isinstance(b, float) else b) for a, b in o.items() if a in ("n", "mean", "t", "gross", "alpha", "t_train", "t_test", "vs_ctl", "vs_ctl_t", "shift_p", "t_cost2", "switches")}, flush=True)
    put("HD1", *run_hd()); put("HD2", *run_hd(5)); t = session_table()
    for sp in SE: o, df = run_se(sp, t); put(sp["id"], o, df, sp["no"], sp["name"])
    put("GM1", *run_gm()); put("MC1", *run_mc()); put("MT1", *run_mt()); put("HM1", *run_hm("mean")); put("HM2", *run_hm("var"))
    json.dump(R, open(os.path.join(HERE, "results", "results70.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
