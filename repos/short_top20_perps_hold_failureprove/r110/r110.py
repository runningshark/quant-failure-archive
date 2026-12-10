# -*- coding: utf-8 -*-
"""第一百一十轮（第 400–401 条）：成交额前 20 的永续全部做空、拿一年不动。规则见 事先登记_第一百一十轮.md。
用法：python r110.py count（只数个数）；python r110.py（算结果）"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE, FEE, SPLIT = 3.89, 0.001, pd.Timestamp("2024-01-01")
FIRST, LAST = pd.Timestamp("2020-05-01"), pd.Timestamp("2026-12-01")
GIVEN = ["BTC", "ETH", "SOL", "ZEC", "XRP", "PIPPIN", "DOGE", "BNB", "MERL", "HYPE", "SUI", "1000PEPE", "ADA", "FARTCOIN", "ARC", "AVAX", "ENA", "TURBO", "TNSR", "BCH"]
_C = {}


def data():
    if "C" not in _C:
        rd = lambda n: pd.read_csv(os.path.join(D, n + ".csv.gz"), index_col=0, parse_dates=True)
        C = rd("close"); C = C[C.index <= LAST]; Q = rd("qvol").reindex(C.index); F = rd("funding_daily").reindex(index=C.index, columns=C.columns).fillna(0.0)
        _C.update(C=C, Q=Q, F=F, first={s: C[s].first_valid_index() for s in C.columns})
    return _C["C"], _C["Q"], _C["F"]


def universe(a, N=20, exclude=()):
    """a = 开仓价那天（每月 1 日，收盘 = 2 日 00:00）。用 a 和之前 6 天的平均日成交额。"""
    C, Q, F = data(); win = Q.loc[a - pd.Timedelta(days=6): a]; avg = win.mean()
    ok = [s for s in C.columns if s not in exclude and _C["first"][s] is not None and _C["first"][s] <= a + pd.Timedelta(days=1) - pd.Timedelta(days=90)
          and C.at[a, s] > 0 and win[s].notna().sum() == 7 and avg[s] >= 5e6]
    return list(avg[ok].sort_values(ascending=False).index[:N])


def cohort(a, N=20, months=12, exclude=(), funding=True, fee=FEE):
    """返回这批从 a 收盘起每天的累计盈亏（占本金，不复利）和选中的币。"""
    C, Q, F = data(); U = universe(a, N, exclude)
    if len(U) < 10: return None, U
    b = min(a + pd.DateOffset(months=months), C.index[-1]); full = a + pd.DateOffset(months=months) <= C.index[-1]
    P = C.loc[a:b, U]; rel = (P / P.iloc[0]).ffill()                     # 下架后按最后的价格
    w = 1.0 / len(U); price = (w * (1 - rel)).sum(axis=1)
    fund = (w * rel.shift(1) * F.loc[a:b, U]).iloc[1:].sum(axis=1).cumsum().reindex(P.index).fillna(0.0) if funding else 0.0
    V = price + fund - fee                                                # 开仓成本
    if full: V.iloc[-1] -= fee * float((w * rel.iloc[-1]).sum())          # 平仓成本
    V.iloc[0] = 0.0
    return V, U


def portfolio(N=20, months=12, exclude=(), funding=True, fee=FEE):
    C, Q, F = data(); anchors = [d for d in pd.date_range(FIRST, LAST, freq="MS")]
    pnl = {a: [] for a in anchors[1:]}; info = []
    for a in anchors[:-1]:
        V, U = cohort(a, N, months, exclude, funding, fee)
        if V is None: continue
        info.append(dict(anchor=str(a.date()), n=len(U), final=float(V.iloc[-1]), min=float(V.min()), complete=bool(a + pd.DateOffset(months=months) <= C.index[-1])))
        prev = 0.0
        for e in anchors:
            if e <= a or e > V.index[-1]: continue
            pnl[e].append(float(V[e] - prev)); prev = float(V[e])
    r = pd.Series({e: np.mean(v) for e, v in pnl.items() if v}); return r, info


def nw(x, lags=3, X=None):
    y = np.asarray(x, float); n = len(y); Z = np.ones((n, 1)) if X is None else np.column_stack([np.ones(n), X])
    b = np.linalg.lstsq(Z, y, rcond=None)[0]; e = y - Z @ b; G = Z * e[:, None]; S = G.T @ G
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1); A = G[L:].T @ G[:-L]; S += w * (A + A.T)
    Vb = np.linalg.inv(Z.T @ Z) @ S @ np.linalg.inv(Z.T @ Z); return float(b[0]), float(b[0] / math.sqrt(Vb[0, 0]))


SPEC = {"SA1": (400, ()), "SA2": (401, ("BTCUSDT", "ETHUSDT"))}


def evaluate(k):
    no, ex = SPEC[k]; r, info = portfolio(exclude=ex); m, t = nw(r.values); tr, te = r[r.index <= SPLIT], r[r.index > SPLIT]; mtr, ttr = nw(tr.values); mte, tte = nw(te.values)
    _, tc = nw(portfolio(exclude=ex, fee=2 * FEE)[0].values)
    var = {"前 10 名": nw(portfolio(N=10, exclude=ex)[0].values), "前 50 名": nw(portfolio(N=50, exclude=ex)[0].values), "持有 6 个月": nw(portfolio(months=6, exclude=ex)[0].values), "不算资金费": nw(portfolio(exclude=ex, funding=False)[0].values)}
    C = data()[0]; btc = C["BTCUSDT"]; sb = pd.Series({e: -(btc[e] / btc[e - pd.DateOffset(months=1)] - 1) for e in r.index}); a, ta = nw(r.values, X=sb.values)
    done = [i for i in info if i["complete"]]
    ch = {"t ≥ %.2f" % HURDLE: t >= HURDLE, "两段 t 都 ≥ 2": ttr >= 2 and tte >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均都为正": all(v[0] > 0 for v in var.values())}
    return dict(no=no, months=len(r), start=str(r.index[0].date()), end=str(r.index[-1].date()), mean_month=m, ann=m * 12, t=t, win=float((r > 0).mean()), worst_month=float(r.min()), mean_train=mtr, t_train=ttr, mean_test=mte, t_test=tte, t_cost2=tc,
                alpha_vs_short_btc_month=a, t_alpha=ta, short_btc_mean_month=float(sb.mean()),
                cohorts=len(info), cohorts_complete=len(done), cohort_final_mean=float(np.mean([i["final"] for i in done])), cohort_final_worst=float(min(i["final"] for i in done)), cohort_final_best=float(max(i["final"] for i in done)),
                cohort_share_positive=float(np.mean([i["final"] > 0 for i in done])), cohort_min_nav_worst=float(min(i["min"] for i in info)), cohorts_below_minus100=int(sum(i["min"] <= -1 for i in info)),
                by_year={str(y): float(g.sum()) for y, g in r.groupby((r.index - pd.Timedelta(days=2)).year)},
                variants={x: dict(mean=y[0], t=y[1]) for x, y in var.items()}, checks={x: bool(y) for x, y in ch.items()},
                verdict="通过" if all(ch.values()) else ("待观察" if (t >= 2 and mtr > 0 and mte > 0) else "失败")), r, info


def part_a():
    C, Q, F = data(); a = pd.Timestamp("2025-12-01"); U = universe(a); mine = [s[:-4] for s in U]
    P = C.loc[a:, U]; rel = (P / P.iloc[0]).ffill(); nav = 100 + (5 * (1 - rel)).sum(axis=1)
    fund = (5 * rel.shift(1) * F.loc[a:, U]).iloc[1:].sum(axis=1).cumsum().reindex(P.index).fillna(0.0)
    legs = {s[:-4]: dict(p0=float(P[s].iloc[0]), p1=float(rel[s].iloc[-1] * P[s].iloc[0]), pnl=float(5 * (1 - rel[s].iloc[-1])), funding=float((5 * rel[s].shift(1) * F.loc[a:, s]).iloc[1:].sum()), worst=float(5 * (1 - rel[s].max()))) for s in U}
    return dict(universe_mine=mine, given=GIVEN, same=sorted(mine) == sorted(GIVEN), only_mine=sorted(set(mine) - set(GIVEN)), only_given=sorted(set(GIVEN) - set(mine)),
                end=str(P.index[-1].date()), nav_price_only=float(nav.iloc[-1]), nav_min=float(nav.min()), nav_min_day=str(nav.idxmin().date()), nav_max=float(nav.max()),
                funding_total=float(fund.iloc[-1]), cost_total=float(0.1 + 0.001 * (5 * rel.iloc[-1]).sum()), nav_with_funding_cost=float(nav.iloc[-1] + fund.iloc[-1] - 0.1 - 0.001 * (5 * rel.iloc[-1]).sum()),
                btc_short_same_period=float(100 * (1 - C["BTCUSDT"].iloc[-1] / C.at[a, "BTCUSDT"])), legs=legs), nav


def main():
    C, Q, F = data()
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        anchors = pd.date_range(FIRST, LAST, freq="MS")[:-1]; ns = [len(universe(a)) for a in anchors]; ns2 = [len(universe(a, exclude=SPEC["SA2"][1])) for a in anchors]
        print("合约", C.shape[1], "日期", C.index[0].date(), C.index[-1].date(), "批数", len(anchors), "每批币数 最少/最多", min(ns), max(ns), "不足 10 个的批", sum(n < 10 for n in ns), "不足 20 个的批", sum(n < 20 for n in ns), "SA2 最少", min(ns2))
        U = universe(pd.Timestamp("2025-12-01")); print("2025-12-02 那批我选出的：", [s[:-4] for s in U]); print("和对方不同：我有他没有", sorted(set(s[:-4] for s in U) - set(GIVEN)), "他有我没有", sorted(set(GIVEN) - set(s[:-4] for s in U)))
        return
    R = {}; A, nav = part_a(); R["A"] = A; nav.to_csv(os.path.join(HERE, "nav110_A.csv"), header=["nav"])
    print("A", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in A.items() if k not in ("legs", "given", "universe_mine")})
    for k in SPEC:
        o, r, info = evaluate(k); R[k] = o; r.to_csv(os.path.join(HERE, "monthly110_%s.csv" % k), header=["ret"]); pd.DataFrame(info).to_csv(os.path.join(HERE, "cohorts110_%s.csv" % k), index=False)
        print(o["no"], k, o["verdict"], {a: (round(b, 4) if isinstance(b, float) else b) for a, b in o.items() if a not in ("variants", "checks", "by_year")}, {a: round(b, 3) for a, b in o["by_year"].items()}, {a: (round(b["mean"], 4), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results110.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
