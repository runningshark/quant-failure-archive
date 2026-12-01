# -*- coding: utf-8 -*-
"""第一百零五轮（第 381–384 条）：币安季度合约基差。规则见 事先登记_第一百零五轮.md。
用法：python r105.py count（只数个数）；python r105.py（算结果）"""
import json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
HURDLE, FEE, SPLIT, START, END = 3.87, 0.001, pd.Timestamp("2024-01-01"), pd.Timestamp("2021-01-01"), pd.Timestamp("2026-09-30")
SPEC = {"BC1-BTC": (381, "BC", "BTC"), "BC1-ETH": (382, "BC", "ETH"), "BS1-BTC": (383, "BS", "BTC"), "BS1-ETH": (384, "BS", "ETH")}


def expiry(c):
    s = c.split("_")[1]; return pd.Timestamp("20%s-%s-%s 08:00" % (s[:2], s[2:4], s[4:]))


def load(coin):
    S = pd.read_csv(os.path.join(D, "spot_%s.csv" % coin), parse_dates=["date"]).set_index("date").c
    F = pd.read_csv(os.path.join(D, "fut_%s.csv" % coin), parse_dates=["date"]).pivot(index="date", columns="contract", values="c")
    idx = S.index[(S.index >= START) & (S.index <= END)]; F = F.reindex(idx); S = S.reindex(idx)
    return S, F


def days_left(c, d):
    return (expiry(c) - (d + pd.Timedelta(days=1))).total_seconds() / 86400


def basis(S, F, c, d):
    f = F.at[d, c] if c in F.columns else np.nan; dl = days_left(c, d)
    if not (f > 0 and S[d] > 0 and dl > 0): return np.nan
    return (f / S[d] - 1) * 365 / dl


def front(S, F, d, min_days=14):
    cs = sorted([c for c in F.columns if days_left(c, d) >= min_days and F.at[d, c] > 0], key=expiry)
    return cs[0] if cs else None


def front_basis(S, F):
    out = {}
    for d in S.index:
        c = front(S, F, d); out[d] = basis(S, F, c, d) if c else np.nan
    return pd.Series(out)


def nw_t(x, lags=10):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 3: return float("nan"), float("nan")
    m = x.mean(); e = x - m; v = (e @ e) / n
    for L in range(1, lags + 1): v += 2 * (1 - L / (lags + 1)) * (e[L:] @ e[:-L]) / n
    return m, m / math.sqrt(v / n) if v > 0 else float("nan")


def bc_positions(S, F, entry=0.10, exitb=0.03):
    """每天收盘决定的持仓合约（None = 空仓）。"""
    pos = {}; cur = None
    for d in S.index:
        if cur is not None:
            if not (F.at[d, cur] > 0) or days_left(cur, d) < 7:
                c2 = front(S, F, d); cur = c2 if (c2 and basis(S, F, c2, d) >= entry) else None
            elif basis(S, F, cur, d) < exitb: cur = None
        else:
            c = front(S, F, d)
            if c and basis(S, F, c, d) >= entry: cur = c
        pos[d] = cur
    return pd.Series(pos)


def bc_returns(S, F, pos, rf, fee=FEE):
    days = S.index; ex = []
    for i in range(len(days) - 1):
        d0, d1 = days[i], days[i + 1]; c = pos[d0] if isinstance(pos[d0], str) else None; prev = (pos[days[i - 1]] if isinstance(pos[days[i - 1]], str) else None) if i > 0 else None
        if c is None:
            r = rf.get(d1, 0.0)
        else:
            f0, f1 = F.at[d0, c], F.at[d1, c]
            if not (f1 > 0): f1 = f0   # 到期那天没有收盘：按前一天算（不会发生在离到期 7 天以上）
            r = (S[d1] / S[d0] - 1) - (f1 / f0 - 1) * f0 / S[d0]
        legs = 0
        if c != prev:
            if prev is None: legs = 2
            elif c is None: legs = 2
            else: legs = 2   # 换合约：平旧合约、开新合约
        if i == 0: legs = 2 if c is not None else 0
        r -= legs * fee
        ex.append((d1, r - rf.get(d1, 0.0)))
    return pd.Series(dict(ex))


def run_bc(coin, entry=0.10, exitb=0.03, delay=0, fee=FEE):
    S, F = load(coin); rf = pd.read_csv(os.path.join(D, "rf_daily.csv"), parse_dates=["date"]).set_index("date").rf.to_dict()
    pos = bc_positions(S, F, entry, exitb)
    if delay: pos = pd.Series([None] * delay + list(pos.values[:-delay]), index=pos.index, dtype=object)
    return bc_returns(S, F, pos, rf, fee), pos


def bs_trades(coin, q=0.9, hold=7, delay=0, fee=FEE):
    S, F = load(coin); b = front_basis(S, F); qs = {}; days = list(S.index)
    for i, d in enumerate(days):
        past = b[(b.index < d) & (b.index >= d - pd.Timedelta(days=365))].dropna()
        qs[d] = past.quantile(q) if len(past) >= 180 else np.nan
    qs = pd.Series(qs); rows = []; busy = None
    for i in range(1, len(days)):
        d, p = days[i], days[i - 1]
        if busy is not None and d <= busy: continue
        if b[d] > qs[d] and b[p] <= qs[p]:
            j = i + delay; k = j + hold
            if k >= len(days): continue
            e, x = S[days[j]], S[days[k]]
            if not (e > 0 and x > 0): continue
            rows.append(dict(date=days[i], entry=days[j], exit=days[k], basis=b[d], q=qs[d], pe=e, px=x, net=-(x / e - 1) - 2 * fee)); busy = days[k]
    return pd.DataFrame(rows)


def wk_t(T):
    if len(T) < 2: return float("nan"), float("nan")
    x = T.net.values; m = x.mean(); g = pd.Series(x - m).groupby(T.entry.dt.to_period("W").values).sum().values; G = len(g)
    v = (g ** 2).sum() / len(x) ** 2 * G / max(G - 1, 1); return m, m / math.sqrt(v) if v > 0 else float("nan")


def evaluate(k):
    no, kind, coin = SPEC[k]
    if kind == "BC":
        ex, pos = run_bc(coin); m, t = nw_t(ex.values); mtr, ttr = nw_t(ex[ex.index < SPLIT].values); mte, tte = nw_t(ex[ex.index >= SPLIT].values)
        _, tc = nw_t(run_bc(coin, fee=2 * FEE)[0].values)
        var = {"开仓门槛 5%": nw_t(run_bc(coin, entry=0.05)[0].values), "开仓门槛 15%": nw_t(run_bc(coin, entry=0.15)[0].values),
               "平仓门槛 0%": nw_t(run_bc(coin, exitb=0.0)[0].values), "晚一天": nw_t(run_bc(coin, delay=1)[0].values)}
        o = dict(n_days=len(ex), start=str(ex.index[0].date()), end=str(ex.index[-1].date()), share_in=float(pos.map(lambda c: isinstance(c, str)).mean()),
                 entries=int((pos.map(lambda c: isinstance(c, str)) & ~pos.shift(1).map(lambda c: isinstance(c, str))).sum()), ann_excess=m * 365, mean=m, t=t, mean_train=mtr, t_train=ttr, mean_test=mte, t_test=tte, t_cost2=tc,
                 by_year={str(y): float(v * 365) for y, v in ex.groupby(ex.index.year).mean().items()})
        T = pd.DataFrame(dict(date=ex.index, excess=ex.values, contract=[pos.get(d - pd.Timedelta(days=1)) for d in ex.index]))
    else:
        T = bs_trades(coin); m, t = wk_t(T); tr, te = T[T.entry < SPLIT], T[T.entry >= SPLIT]; mtr, ttr = wk_t(tr); mte, tte = wk_t(te)
        _, tc = wk_t(bs_trades(coin, fee=2 * FEE))
        var = {"80% 分位": wk_t(bs_trades(coin, q=0.8)), "持有 3 天": wk_t(bs_trades(coin, hold=3)), "持有 14 天": wk_t(bs_trades(coin, hold=14)), "晚一天": wk_t(bs_trades(coin, delay=1))}
        o = dict(n=len(T), start=str(T.entry.min().date()), end=str(T.entry.max().date()), mean=m, t=t, win=float((T.net > 0).mean()), n_train=len(tr), mean_train=mtr, t_train=ttr, n_test=len(te), mean_test=mte, t_test=tte, t_cost2=tc)
    ch = {"t ≥ %.2f" % HURDLE: t >= HURDLE, "训练段、验证段 t 都 ≥ 2": ttr >= 2 and tte >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均都为正": all(v[0] > 0 for v in var.values())}
    o.update(no=no, variants={a: dict(mean=b[0], t=b[1]) for a, b in var.items()}, checks={a: bool(b) for a, b in ch.items()},
             verdict="通过" if all(ch.values()) else ("待观察" if (t >= 2 and mtr > 0 and mte > 0) else "失败"))
    return o, T


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for coin in ["BTC", "ETH"]:
            S, F = load(coin); b = front_basis(S, F); pos = bc_positions(S, F); T = bs_trades(coin)
            print(coin, "基差能算的天数 %d（%s 起），BC1 在场 %.0f%% 的天数、进场 %d 次；BS1 事件 %d 个（训练段 %d）" % (b.notna().sum(), b.first_valid_index().date(), 100 * pos.notna().mean(), int((pos.notna() & pos.shift(1).isna()).sum()), len(T), (T.entry < SPLIT).sum() if len(T) else 0))
        return
    R = {}
    for k in SPEC:
        o, T = evaluate(k); R[k] = o; T.to_csv(os.path.join(HERE, "detail105_%s.csv" % k), index=False)
        print(o["no"], k, o["verdict"], {a: (round(b, 4) if isinstance(b, float) else b) for a, b in o.items() if a not in ("variants", "checks", "by_year")}, {a: (round(b["mean"], 5), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results105.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
