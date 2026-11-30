# -*- coding: utf-8 -*-
"""第八十三轮（第 299–301 条）：只做多的低风险选币（Coin Metrics 的上百个资产，2018 年起）。用法：py r83.py count | py r83.py"""
import json, math, os, sys
import numpy as np, pandas as pd
from common import nw_t
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data", "cm")
HURDLE, FEE = 3.8, 0.001; START, END, SPLIT = pd.Timestamp("2018-01-01"), pd.Timestamp("2026-05-22"), pd.Timestamp("2021-07-01"); TOP, K = 50, 10
EXCL = {"usdt", "usdt_avaxc", "usdt_eth", "usdt_omni", "usdt_trx", "usdc", "usdc_avaxc", "usdc_eth", "usdc_trx", "dai", "sai", "busd", "tusd", "tusd_eth", "tusd_trx", "pax", "gusd", "husd", "usdk", "lusd_eth", "frax_eth", "usdd_eth", "usde_eth",
        "susde_eth", "sdai_eth", "usdm_eth", "pyusd_eth", "crvusd_eth", "fdusd_eth", "eurc_eth", "buidl_eth", "paxg", "xaut", "wbtc", "renbtc", "hbtc", "weth", "bnb_eth", "leo_eth", "avaxp", "avaxx", "flow_native", "pol_eth", "wnxm", "hedg"}   # 稳定币、包装币、黄金代币、重复的链上版本
_C = {}


def panel():
    if "p" not in _C:
        P, C = {}, {}
        for f in sorted(os.listdir(D)):
            a = f[:-4]
            if a in EXCL: continue
            x = pd.read_csv(os.path.join(D, f), parse_dates=["time"]).set_index("time")
            if "CapMrktCurUSD" not in x or x.PriceUSD.notna().sum() < 120: continue
            P[a], C[a] = x.PriceUSD, x.CapMrktCurUSD
        _C["p"] = (pd.DataFrame(P).sort_index(), pd.DataFrame(C).sort_index())
    return _C["p"]


def weights(kind, win=30, k=K, top=TOP, seed=None):
    """每周日收盘做决定：前一天市值前 top 名、价格历史 ≥ 90 天的币里，按 kind 选最小的 k 个，等权持有到下个周日。seed 不是 None 时随机选 k 个（对照）。"""
    P, C = panel(); R = np.log(P).diff(); out = {}; rng = np.random.RandomState(seed) if seed is not None else None
    vol = R.rolling(win, min_periods=win).std(); mx = R.rolling(win, min_periods=win).max(); cov = R.rolling(90, min_periods=90).cov(R["btc"]) if kind == "LV3" else None
    if kind == "LV3": beta = cov.div(R["btc"].rolling(90, min_periods=90).var(), axis=0)
    age = P.notna().cumsum()
    for d in P.index[(P.index >= START - pd.Timedelta(days=7)) & (P.index <= END) & (P.index.weekday == 6)]:
        cap = C.loc[d - pd.Timedelta(days=1)] if (d - pd.Timedelta(days=1)) in C.index else None
        if cap is None: continue
        ok = (age.loc[d] >= 90) & cap.notna() & P.loc[d].notna(); uni = cap[ok].sort_values(ascending=False).index[:top]
        sc = {"LV1": vol, "LV2": mx, "LV3": beta if kind == "LV3" else None}[kind].loc[d, uni].dropna() if kind in ("LV1", "LV2", "LV3") else None
        if rng is not None: pick = list(rng.choice(list(uni), size=min(k, len(uni)), replace=False))
        else: pick = list(sc.sort_values(kind="mergesort").index[:k])
        out[d] = (pick, list(uni))
    return out


def returns(W, cost=FEE):
    P, C = panel(); R = P.pct_change(); days = R.index[(R.index > START) & (R.index <= END)]; dates = sorted(W); rows = []; prev = {}
    for i, d in enumerate(dates):
        nxt = dates[i + 1] if i + 1 < len(dates) else END + pd.Timedelta(days=1); pick, uni = W[d]; w = {a: 1.0 / len(pick) for a in pick}
        to = sum(abs(w.get(a, 0) - prev.get(a, 0)) for a in set(w) | set(prev)); first = True
        for t in days[(days > d) & (days <= nxt)]:
            r = R.loc[t, pick].fillna(0.0).mean(); m = R.loc[t, uni].fillna(0.0).mean()
            rows.append((t, r - (cost * to if first else 0.0), m)); first = False
        prev = w
    x = pd.DataFrame(rows, columns=["t", "ret", "mkt"]).set_index("t"); return x


def alpha(x):
    from common import ols_alpha
    a, b, t = ols_alpha(x.ret.values, x.mkt.values); return a * 365, b, t


def run(kind):
    W = weights(kind); x = returns(W); a, b, t = alpha(x); tr, te = x[x.index < SPLIT], x[x.index >= SPLIT]; a1, _, t1 = alpha(tr); a2, _, t2 = alpha(te); ac, _, tc = alpha(returns(W, 2 * FEE))
    rnd = [returns(weights(kind, seed=s)) for s in range(20)]; rm = pd.concat([r_.ret for r_ in rnd], axis=1).mean(axis=1); d_ = (x.ret - rm).dropna()
    from common import ols_alpha; ad, _, td = ols_alpha(d_.values, x.mkt[d_.index].values)
    eq = lambda z: float((1 + z).prod())
    o = dict(n=int(len(x)), alpha=a, beta=b, t=t, alpha_train=a1, t_train=t1, alpha_test=a2, t_test=t2, alpha_cost2=ac, t_cost2=tc, vs_random_alpha=ad * 365, vs_random_t=td, eq_rule=eq(x.ret), eq_mkt=eq(x.mkt), eq_random=eq(rm),
             mdd=float(((1 + x.ret).cumprod() / (1 + x.ret).cumprod().cummax() - 1).min()), mdd_mkt=float(((1 + x.mkt).cumprod() / (1 + x.mkt).cumprod().cummax() - 1).min()),
             sharpe_rule=float(x.ret.mean() / x.ret.std() * 365 ** .5), sharpe_mkt=float(x.mkt.mean() / x.mkt.std() * 365 ** .5), by_year={int(y): [float((1 + g.ret).prod() - 1), float((1 + g.mkt).prod() - 1)] for y, g in x.groupby(x.index.year)})
    V = {"LV1": [("60 天波动率", dict(win=60)), ("选 5 个", dict(k=5)), ("币池前 30", dict(top=30))], "LV2": [("60 天的最大单日涨幅", dict(win=60)), ("选 5 个", dict(k=5)), ("币池前 30", dict(top=30))], "LV3": [("选 5 个", dict(k=5)), ("币池前 30", dict(top=30))]}[kind]
    o["variants"] = {}
    for lab, kw in V:
        a_, _, t_ = alpha(returns(weights(kind, **kw))); o["variants"][lab] = dict(alpha=a_, t=t_)
    c = {"超额 t ≥ %.1f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "比随机选币多的部分为正且 t ≥ 2": ad > 0 and td >= 2, "成本翻倍后 t ≥ 2": tc >= 2, "邻近变体全部为正": all(v["alpha"] > 0 for v in o["variants"].values())}
    o["checks"] = {k_: bool(v) for k_, v in c.items()}; o["verdict"] = "通过" if all(c.values()) else ("待观察" if (t >= 2 and a1 > 0 and a2 > 0 and ad > 0) else "失败")
    return o, x


NAMES = {"LV1": (299, "每周从市值前 50 的币里挑 30 天波动率最低的 10 个，等权只做多"), "LV2": (300, "每周挑 30 天最大单日涨幅最小的 10 个（反彩票），等权只做多"), "LV3": (301, "每周挑 90 天对 BTC 的贝塔最低的 10 个，等权只做多")}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        P, C = panel(); print("资产 %d 个；%s 到 %s" % (P.shape[1], P.index[0].date(), P.index[-1].date()))
        for k in NAMES:
            W = weights(k); d0 = sorted(W); print(k, "调仓 %d 周；币池大小 首周 %d、2020 年初 %d、最后 %d；首周选中 %s" % (len(W), len(W[d0[0]][1]), len(W[[d for d in d0 if d.year == 2020][0]][1]), len(W[d0[-1]][1]), W[d0[0]][0]))
        return
    R = {}
    for k in NAMES:
        o, x = run(k); o["no"], o["name"], o["id"] = NAMES[k][0], NAMES[k][1], k; R[k] = o; x.to_csv(os.path.join(HERE, "results", "detail83_%s.csv" % k))
        print(o["no"], k, o["verdict"], {a: round(b, 4) if isinstance(b, float) else b for a, b in o.items() if a not in ("by_year", "variants", "checks", "name", "id", "no")}, "| 变体", {a: (round(b["alpha"], 3), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results", "results83.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)


if __name__ == "__main__":
    main()
