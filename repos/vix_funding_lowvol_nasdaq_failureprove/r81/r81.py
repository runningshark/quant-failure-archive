# -*- coding: utf-8 -*-
"""第八十一轮（第 294–296 条）：BTC 自己的资金费给 BTC 择时；ETH 和 BTC 按比价趋势轮动。用法：py r81.py count | py r81.py"""
import json, math, os, sys
import numpy as np, pandas as pd
from tharness import evaluate
from common import shift_test
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE, FEE = 3.8, 0.001


def spot(c):
    x = pd.read_csv(os.path.join(D, "spot_%sUSDT.csv" % c)); x.index = pd.to_datetime(x.open_time, unit="ms"); return x.close.astype(float)


def funding7(c="BTC"):
    """第 d 天（日线 d 的收盘 = d+1 日 00:00 UTC）以前 7 天结算的资金费合计，折成年化。00:00 的那次结算算在前一天。"""
    f = pd.read_csv(os.path.join(D, "funding_events_btc_eth.csv")); f = f[f.sym == c + "USDT"]; s = pd.Series(f.rate.values, pd.to_datetime(f.calc_time, unit="ms"))
    day = s.groupby((s.index - pd.Timedelta(seconds=1)).normalize()).sum()      # (d 00:00, d+1 00:00] 的结算算在日线 d
    return day.rolling(7).sum() * 365 / 7


def pos_fd(kind, hi=0.8, win=365):
    f = funding7()
    if kind == "FD2": return (f > 0).astype(float).where(f.notna())
    q, md = f.rolling(win, min_periods=win).quantile(hi).shift(1), f.rolling(win, min_periods=win).median().shift(1); out = []; st = 1.0
    for v, a, m in zip(f.values, q.values, md.values):
        if np.isnan(a) or np.isnan(v): out.append(np.nan); continue
        if st == 1.0 and v >= a: st = 0.0
        elif st == 0.0 and v <= m: st = 1.0
        out.append(st)
    return pd.Series(out, f.index)


# ---------- ETH / BTC 轮动 ----------
def cm(c):
    if c == "BTC":
        x = pd.read_csv(os.path.join(D, "coinmetrics_btc.csv")); x.index = pd.to_datetime(x.time); return x.PriceUSD.astype(float).dropna()
    x = pd.read_csv(os.path.join(D, "coinmetrics_eth_price.csv")); x.index = pd.to_datetime(x.date); return x.PriceUSD.astype(float).dropna()


def eb_weights(n=50, late=0):
    b, e = cm("BTC"), cm("ETH"); idx = b.index.intersection(e.index); b, e = b[idx], e[idx]; r = e / b
    w = (r > r.rolling(n).mean()).astype(float).where(r.rolling(n).mean().notna())             # 1 = 全仓 ETH，0 = 全仓 BTC
    return b, e, (w.shift(late) if late else w)


def alpha2(net, X, lags=10):
    y = np.asarray(net, float); A = np.column_stack([np.ones(len(y))] + [np.asarray(x, float) for x in X]); bt = np.linalg.lstsq(A, y, rcond=None)[0]; u = y - A @ bt; Xu = A * u[:, None]; S = Xu.T @ Xu
    for k in range(1, lags + 1):
        G = Xu[k:].T @ Xu[:-k]; S += (1.0 - k / (lags + 1.0)) * (G + G.T)
    V = np.linalg.inv(A.T @ A) @ S @ np.linalg.inv(A.T @ A); return float(bt[0]), float(bt[0] / math.sqrt(V[0, 0]))


START_EB, END_EB, SPLIT_EB = "2017-01-01", "2026-05-23", pd.Timestamp("2022-01-01")


def eb_run(n=50, late=0, cost=FEE, full=True):
    b, e, w = eb_weights(n, late); rb, re_ = b.pct_change(), e.pct_change(); m = (w.index >= START_EB) & (w.index <= END_EB) & w.notna().values
    w, rb, re_ = w[m], rb[m], re_[m]; held = w.shift(1).fillna(w.iloc[0]); net = held * re_ + (1 - held) * rb - cost * 2 * (w - held).abs()   # 换一次要卖一个、买一个
    a, t = alpha2(net, [rb, re_]); o = dict(alpha=a * 365, t=t)
    if not full: return o
    tr, te = net.index < SPLIT_EB, net.index >= SPLIT_EB; a1, t1 = alpha2(net[tr], [rb[tr], re_[tr]]); a2, t2 = alpha2(net[te], [rb[te], re_[te]]); oc = eb_run(n, late, 2 * cost, False)
    W, R1, R2 = w.values, rb.values, re_.values; A = np.column_stack([np.ones(len(W)), R1, R2]); P = np.linalg.pinv(A)[0]
    def al(k):
        q = np.roll(W, k); h = np.concatenate([[q[0]], q[:-1]]); return float(P @ (h * R2 + (1 - h) * R1 - cost * 2 * np.abs(q - h)))
    real = al(0); sh = np.array([al(k) for k in range(180, len(W) - 180 + 1)]); sp = float(((sh >= real).sum() + 1) / (len(sh) + 1))
    eq = lambda z: float((1 + z).prod())
    o.update(n=int(len(w)), alpha_train=a1 * 365, t_train=t1, alpha_test=a2 * 365, t_test=t2, alpha_cost2=oc["alpha"], t_cost2=oc["t"], shift_p=sp, switches=int((w.diff().fillna(0) != 0).sum()), share_eth=float(w.mean()),
             eq_rule=eq(net), eq_btc=eq(rb), eq_eth=eq(re_), eq_5050=eq(0.5 * rb + 0.5 * re_), by_year={int(y): [float((1 + g).prod() - 1), float((1 + rb[g.index]).prod() - 1), float((1 + re_[g.index]).prod() - 1)] for y, g in net.groupby(net.index.year)})
    o["variants"] = {"20 日均线": eb_run(20, full=False), "100 日均线": eb_run(100, full=False), "晚一天": eb_run(n, 1, full=False)}
    c = {"择时超额 t ≥ %.1f" % HURDLE: o["t"] >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "平移检验 p ≤ 0.001": sp <= 0.001, "成本翻倍后 t ≥ 2": oc["t"] >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k: bool(v) for k, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0) else "失败")
    return o, pd.DataFrame(dict(w_eth=w, net=net))


START, END, SPLIT = "2020-03-01", "2026-10-31", pd.Timestamp("2024-01-01")
NAMES = {"FD1": (294, "BTC 资金费 7 天年化到了之前一年的 80% 分位（多头拥挤）就卖 BTC，回到中位数以下再买"), "FD2": (295, "BTC 资金费 7 天年化为正就持有 BTC"), "EB1": (296, "ETH/BTC 比价高于 50 日均线就全仓 ETH，否则全仓 BTC")}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        px = spot("BTC")
        for k in ("FD1", "FD2"):
            p = pos_fd(k).reindex(px.index); p = p[(p.index >= START) & (p.index <= END)].dropna(); print(k, "%s 起 %d 天，换仓 %d 次，持有 %.0f%%" % (p.index[0].date(), len(p), (p.diff().fillna(0) != 0).sum(), 100 * p.mean()))
        b, e, w = eb_weights(); w = w[(w.index >= START_EB) & (w.index <= END_EB)].dropna(); print("EB1 %s 起 %d 天，换仓 %d 次，ETH 占 %.0f%%" % (w.index[0].date(), len(w), (w.diff().fillna(0) != 0).sum(), 100 * w.mean())); return
    R = {}; px = spot("BTC")
    for k in ("FD1", "FD2"):
        var = {"晚一天": pos_fd(k).shift(1)}
        if k == "FD1": var.update({"90% 分位": pos_fd(k, hi=0.9), "70% 分位": pos_fd(k, hi=0.7), "和之前半年比": pos_fd(k, win=180)})
        else:
            f = funding7(); var.update({"年化 > 10%": (f > 0.10).astype(float).where(f.notna()), "年化 > 国债的大约水平 5%": (f > 0.05).astype(float).where(f.notna())})
        o, df = evaluate(pos_fd(k), px, START, END, SPLIT, HURDLE, variants=var); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; df.to_csv(os.path.join(HERE, "results", "detail81_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_in", "ann_in", "ann_out")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    o, df = eb_run(); o["no"], o["name"], o["id"] = NAMES["EB1"][0], NAMES["EB1"][1], "EB1"; R["EB1"] = o; df.to_csv(os.path.join(HERE, "results", "detail81_EB1.csv"))
    print(296, "EB1", o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a in ("alpha", "t", "t_train", "t_test", "shift_p", "t_cost2", "switches", "share_eth", "eq_rule", "eq_btc", "eq_eth", "eq_5050")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()})
    json.dump(R, open(os.path.join(HERE, "results", "results81.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
