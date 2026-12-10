# -*- coding: utf-8 -*-
"""第八十八轮（第 314–319 条）：时间序列模型和无监督学习用在 BTC、ETH 日线上——ARIMA 预测方向、GARCH 波动率目标、SARIMA 周内季节性、K 均值划分市场状态。
用法：py r88.py count | py r88.py（ARIMA 要拟合几千次，用多进程，大约半小时）"""
import json, os, sys, warnings
from multiprocessing import Pool
import numpy as np, pandas as pd
from tharness import evaluate
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE = 3.8; START, END, SPLIT = "2018-01-01", "2026-05-22", pd.Timestamp("2022-01-01"); REFIT = 7


def price(c):
    f, col = ("coinmetrics_btc.csv", "time") if c == "BTC" else ("coinmetrics_eth_price.csv", "date")
    x = pd.read_csv(os.path.join(D, f)); x.index = pd.to_datetime(x[col]); p = x.PriceUSD.astype(float).dropna(); return p[p.index <= END]


def refit_days(px):
    i0 = int(np.searchsorted(px.index.values, np.datetime64(START))) - 1; return list(range(i0, len(px), REFIT))


# ---------- ARIMA(p,0,q)，p、q ∈ {0,1,2}，按 AIC 选；每 7 天在最近 win 天的对数收益（%）上重新拟合 ----------
def _arima_block(args):
    y, i, win, orders, n_ahead = args          # y：全部对数收益（%）；在 y[i-win+1..i] 上拟合，给出第 i..i+n_ahead-1 天收盘时对下一天的预测
    warnings.filterwarnings("ignore"); from statsmodels.tsa.arima.model import ARIMA
    w = y[max(0, i - win + 1): i + 1]; best = None
    for p, q in orders:
        try:
            r = ARIMA(w, order=(p, 0, q), trend="c").fit()
            if best is None or r.aic < best[0]: best = (r.aic, p, q, r.params)
        except Exception: pass
    _, p, q, par = best; mu = par[0]; phi = par[1:1 + p]; th = par[1 + p:1 + p + q]
    seg = y[max(0, i - win + 1): min(len(y), i + n_ahead)]; e = np.zeros(len(seg)); out = []
    for t in range(len(seg)):
        f = mu + sum(phi[k] * (seg[t - 1 - k] - mu) for k in range(p) if t - 1 - k >= 0) + sum(th[k] * e[t - 1 - k] for k in range(q) if t - 1 - k >= 0)
        e[t] = seg[t] - f
        if t >= len(w) - 1:                    # 第 t 天收盘：对第 t+1 天的预测
            nf = mu + sum(phi[k] * (seg[t - k] - mu) for k in range(p) if t - k >= 0) + sum(th[k] * e[t - k] for k in range(q) if t - k >= 0); out.append(nf)
    return i, out, (p, q)


def arima_forecast(px, win=730, orders=None):
    orders = orders or [(p, q) for p in range(3) for q in range(3)]; y = (np.log(px).diff() * 100).fillna(0.0).values; R = refit_days(px)
    with Pool(min(8, os.cpu_count() or 2)) as pool: res = pool.map(_arima_block, [(y, i, win, orders, REFIT) for i in R])
    f = pd.Series(np.nan, index=px.index); od = {}
    for i, out, o in res:
        f.iloc[i:i + len(out)] = out; od[str(px.index[i].date())] = o
    return f, od


# ---------- SARIMA(1,0,0)(1,0,0)7 ----------
def _sarima_block(args):
    y, i, win, n_ahead = args; warnings.filterwarnings("ignore"); from statsmodels.tsa.statespace.sarimax import SARIMAX
    w = y[max(0, i - win + 1): i + 1]; r = SARIMAX(w, order=(1, 0, 0), seasonal_order=(1, 0, 0, 7), trend="c").fit(disp=False); c, a, s = r.params[0], r.params[1], r.params[2]
    out = []
    for t in range(i, min(len(y), i + n_ahead)):                      # (1−aB)(1−sB^7) y = c + e
        out.append(c + a * y[t] + s * y[t - 6] - a * s * y[t - 7])
    return i, out


def sarima_forecast(px, win=730):
    y = (np.log(px).diff() * 100).fillna(0.0).values; R = refit_days(px)
    with Pool(min(8, os.cpu_count() or 2)) as pool: res = pool.map(_sarima_block, [(y, i, win, REFIT) for i in R])
    f = pd.Series(np.nan, index=px.index)
    for i, out in res: f.iloc[i:i + len(out)] = out
    return f


# ---------- GARCH(1,1) 波动率目标 ----------
def garch_vol(px, win=1000):
    from arch import arch_model
    y = (np.log(px).diff() * 100).fillna(0.0).values; R = refit_days(px); v = pd.Series(np.nan, index=px.index)
    for i in R:
        w = y[max(0, i - win + 1): i + 1]; r = arch_model(w, mean="Constant", vol="GARCH", p=1, q=1, dist="normal").fit(disp="off")
        mu, om, al, be = r.params["mu"], r.params["omega"], r.params["alpha[1]"], r.params["beta[1]"]; s2 = float(r.conditional_volatility[-1]) ** 2
        for t in range(i, min(len(y), i + REFIT)):
            s2 = om + al * (y[t] - mu) ** 2 + be * s2                # 第 t 天收盘以后，对第 t+1 天的方差（第 i 天从拟合给出的 σ²_i 开始）
            v.iloc[t] = np.sqrt(s2 * 365) / 100                  # 年化波动率
    return v


def vol_target_pos(vol, target=0.5, band=0.10):
    raw = (target / vol).clip(upper=1.0); pos = []; cur = np.nan
    for x in raw.values:
        if np.isnan(x): pos.append(np.nan); continue
        if np.isnan(cur) or abs(x - cur) > band: cur = x
        pos.append(cur)
    return pd.Series(pos, index=vol.index)


# ---------- K 均值 ----------
def kmeans_pos(px, n=3):
    from sklearn.cluster import KMeans
    lr = np.log(px).diff(); F = pd.DataFrame(dict(r=lr.rolling(20).sum(), v=lr.rolling(20).std())); nxt = lr.shift(-1); R = refit_days(px); pos = pd.Series(np.nan, index=px.index)
    for i in R:
        tr = F.iloc[:i].dropna(); tr = tr[tr.index < px.index[i]]; yv = nxt[tr.index]; ok = yv.notna(); tr, yv = tr[ok], yv[ok]   # 只用第 i 天以前、下一天收益已知的样本
        m, s = tr.mean(), tr.std(); km = KMeans(n_clusters=n, n_init=10, random_state=0).fit(((tr - m) / s).values); good = {c: yv.values[km.labels_ == c].mean() > 0 for c in range(n)}
        for t in range(i, min(len(px), i + REFIT)):
            x = F.iloc[t]
            if x.isna().any(): continue
            pos.iloc[t] = float(good[int(km.predict((((x - m) / s).values).reshape(1, -1))[0])])
    return pos


NAMES = {"AR1": (314, "ARIMA 预测 BTC 明天涨就持有（每周按 AIC 在 p、q ≤ 2 里选阶数，最近 730 天）"), "AR2": (315, "同上，ETH"), "GV1": (316, "GARCH(1,1) 波动率目标：BTC 仓位 = min(1, 50% ÷ 预测年化波动)"),
         "GV2": (317, "同上，ETH"), "SA1": (318, "SARIMA(1,0,0)(1,0,0)7 预测 BTC 明天涨就持有（周内季节性）"), "KM1": (319, "K 均值（20 天收益和波动，3 类）：BTC 所在的那一类历史上第二天平均为正就持有")}


def positions(k, **kw):
    c = "ETH" if k in ("AR2", "GV2") else "BTC"; px = price(c)
    if k in ("AR1", "AR2"): f, od = arima_forecast(px, **kw); return (f > 0).astype(float).where(f.notna()), px, od
    if k in ("GV1", "GV2"): t = kw.pop("target", 0.5); return vol_target_pos(garch_vol(px, **kw), target=t), px, None
    if k == "SA1": f = sarima_forecast(px, **kw); return (f > 0).astype(float).where(f.notna()), px, None
    return kmeans_pos(px, **kw), px, None


VARS = {"AR1": {"固定 ARMA(1,1)": dict(orders=[(1, 1)]), "最近 365 天": dict(win=365)}, "AR2": {"固定 ARMA(1,1)": dict(orders=[(1, 1)]), "最近 365 天": dict(win=365)},
        "GV1": {"目标 40%": dict(target=0.4), "目标 70%": dict(target=0.7)}, "GV2": {"目标 40%": dict(target=0.4), "目标 70%": dict(target=0.7)},
        "SA1": {"最近 365 天": dict(win=365), "最近 1,460 天": dict(win=1460)}, "KM1": {"2 类": dict(n=2), "4 类": dict(n=4)}}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for c in ("BTC", "ETH"): px = price(c); print(c, "价格 %s 到 %s；交易 %s 起 %d 天；重新拟合 %d 次" % (px.index[0].date(), px.index[-1].date(), START, (px.index >= START).sum(), len(refit_days(px))))
        return
    only = sys.argv[1:] or list(NAMES); R = json.load(open(os.path.join(HERE, "results", "results88.json"), encoding="utf-8")) if os.path.exists(os.path.join(HERE, "results", "results88.json")) else {}
    for k in only:
        p, px, od = positions(k); var = {lab: positions(k, **dict(kw))[0] for lab, kw in VARS[k].items()}; var["晚一天"] = p.shift(1)
        o, df = evaluate(p, px, START, END, SPLIT, HURDLE, variants=var); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k
        if od: from collections import Counter; o["orders"] = {"%d,%d" % a: b for a, b in Counter(od.values()).most_common()}
        R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail88_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in", "ann_in", "ann_out", "sharpe_rule", "sharpe_hold", "mdd", "mdd_hold")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
        json.dump(R, open(os.path.join(HERE, "results", "results88.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
