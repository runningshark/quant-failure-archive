# -*- coding: utf-8 -*-
"""第七十三轮（第 277–279 条）：泡菜溢价（Upbit 比币安贵多少）决定持有 BTC / ETH 还是空仓。用法：py r73.py count | py r73.py"""
import json, os, sys
import numpy as np, pandas as pd
from common import ols_alpha, net_returns, shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
FEE, HURDLE = 0.001, 3.75; SPLIT = pd.Timestamp("2022-01-01"); START, END = "2018-10-01", "2026-10-31"


def binance(coin):
    x = pd.read_csv(os.path.join(D, "spot_%sUSDT.csv" % coin)); x.index = pd.to_datetime(x.open_time, unit="ms"); return x.close.astype(float)


def premium(coin):
    """第 t 天（UTC）收盘：Upbit 韩元收盘价 ÷（币安 USDT 收盘价 × 韩元汇率）− 1。汇率用 t 之前最近的一个（纽约中午的定价，到 t 的 00:00 UTC 以前已知）。"""
    u = pd.read_csv(os.path.join(D, "upbit_KRW-%s.csv" % coin), parse_dates=["date"]).set_index("date").close_krw.astype(float)
    fx = pd.read_csv(os.path.join(D, "DEXKOUS.csv"), parse_dates=["observation_date"]).set_index("observation_date").DEXKOUS; fx = pd.to_numeric(fx, errors="coerce").dropna()
    b = binance(coin); idx = u.index.intersection(b.index)
    fxl = pd.Series([fx[fx.index < d].iloc[-1] if (fx.index < d).any() else np.nan for d in idx], idx)
    return (u[idx] / (b[idx] * fxl) - 1.0).dropna()


def pos_kp(kind, coin="BTC", avg=7, win=365, hi=0.9):
    p = premium(coin).rolling(avg).mean()
    med = p.rolling(win, min_periods=win).median().shift(1)
    if kind == "KP1": s = (p < med).astype(float).where(med.notna())
    else:                                                          # KP2：溢价到了之前一年的 90% 分位就空仓，回到中位数以下再买
        q = p.rolling(win, min_periods=win).quantile(hi).shift(1); out = []; st = 1.0
        for v, a, m in zip(p.values, q.values, med.values):
            if np.isnan(a): out.append(np.nan); continue
            if st == 1.0 and v >= a: st = 0.0
            elif st == 0.0 and v <= m: st = 1.0
            out.append(st)
        s = pd.Series(out, p.index)
    return s


def timing(kind, coin="BTC", variants=True, **kw):
    px = binance(coin); ret = px.pct_change(); pos = pos_kp(kind, coin, **kw).reindex(px.index); m = (px.index >= START) & (px.index <= END) & pos.notna().values
    p, r = pos[m], ret[m]
    def st(pp, rr, c=FEE):
        net = net_returns(pp, rr, c); a, b, t = ols_alpha(net.values, rr.values); return net, a, b, t
    net, a, beta, t = st(p, r); tr, te = p.index < SPLIT, p.index >= SPLIT; _, a1, _, t1 = st(p[tr], r[tr]); _, a2, _, t2 = st(p[te], r[te]); _, ac, _, tc = st(p, r, 2 * FEE); sp, ns = shift_test(p, r, FEE)
    held = p.shift(1).fillna(0); eq = lambda z: float((1 + z).prod())
    o = dict(n=int(len(p)), start=str(p.index[0].date()), end=str(p.index[-1].date()), alpha=a * 365, t=t, beta=beta, alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, alpha_cost2=ac * 365, t_cost2=tc, shift_p=sp, n_shift=ns,
             switches=int((p.diff().fillna(0) != 0).sum()), share_in=float(p.mean()), eq_rule=eq(net), eq_hold=eq(r), mdd=float(((1 + net).cumprod() / (1 + net).cumprod().cummax() - 1).min()), mdd_hold=float(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()),
             ann_in=float(r[held > 0].mean() * 365), ann_out=float(r[held == 0].mean() * 365) if (held == 0).any() else float("nan"), by_year={int(y): [float((1 + g).prod() - 1), float((1 + r[g.index]).prod() - 1)] for y, g in net.groupby(net.index.year)})
    if not variants: return o, pd.DataFrame(dict(pos=p, net=net))
    V = {"不平均（当天的溢价）": dict(avg=1), "30 天平均": dict(avg=30), "和之前 180 天比": dict(win=180)}
    if kind == "KP2": V = {"80% 分位": dict(hi=0.8), "95% 分位": dict(hi=0.95), "不平均（当天的溢价）": dict(avg=1)}
    o["variants"] = {}
    for lab, kk in V.items():
        q = pos_kp(kind, coin, **{**kw, **kk}).reindex(px.index); mm = (px.index >= START) & (px.index <= END) & q.notna().values; _, av, _, tv = st(q[mm], ret[mm]); o["variants"][lab] = dict(alpha=av * 365, t=tv)
    c = {"择时超额 t ≥ %.2f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": o["t_train"] >= 2 and o["t_test"] >= 2, "平移检验 p ≤ 0.001": o["shift_p"] <= 0.001, "成本翻倍后 t ≥ 2": o["t_cost2"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (o["t"] >= 2 and o["alpha_train"] > 0 and o["alpha_test"] > 0) else "失败")
    return o, pd.DataFrame(dict(pos=p, net=net))


SPECS = [("KP1", "BTC", 277, "泡菜溢价（7 天平均）低于之前一年的中位数就持有 BTC（反着韩国散户）"), ("KP2", "BTC", 278, "泡菜溢价（7 天平均）到了之前一年的 90% 分位就卖 BTC，回到中位数以下再买"),
         ("KP1", "ETH", 279, "泡菜溢价（7 天平均）低于之前一年的中位数就持有 ETH")]


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k, c, no, _ in SPECS:
            pr = premium(c); p = pos_kp(k, c); p = p[(p.index >= START) & (p.index <= END)].dropna()
            print(no, k, c, "溢价 中位数 %.2f%%，1%% 分位 %.2f%%，99%% 分位 %.2f%%；%s 起 %d 天，换仓 %d 次，持有 %.0f%%" % (100 * pr.median(), 100 * pr.quantile(.01), 100 * pr.quantile(.99), p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        return
    R = {}
    for k, c, no, name in SPECS:
        o, df = timing(k, c); key = "%s_%s" % (k, c); o.update(no=no, name=name, id=key); R[key] = o; df.to_csv(os.path.join(HERE, "results", "detail73_%s.csv" % key))
        print(no, key, o["verdict"], "|", {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in")}, "| 变体", {a: round(b["alpha"], 3) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results73.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
