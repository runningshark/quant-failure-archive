"""第三十六轮 · 主程序。A：24 小时腰斩之后接多（6 条）；B：24 小时涨五成时追多（5 条）。两组各做一次 Reality Check。"""
import json, os, sys, time
import numpy as np, pandas as pd
import events36 as E
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "results")
COST, COST2 = 0.001, 0.002
ENTRY_WIN = 24
B_, SPLIT = 10_000, pd.Timestamp("2026-01-01")
N_CUM = {"A": 130, "B": 131}; SEED = {"A": 361, "B": 362}
RULES = {"A": [("A0 触发就买", 24, None), ("A0 触发就买", 72, None), ("A1 第一根阳线", 24, None), ("A1 第一根阳线", 72, None), ("A2 RSI 回到 30 以上", 24, None), ("A2 RSI 回到 30 以上", 72, None)],
         "B": [("B0 触发就追", 6, None), ("B0 触发就追", 24, None), ("B0 触发就追", 72, None), ("B1 触发就追，15% 止损", 24, 0.15), ("B1 触发就追，15% 止损", 72, 0.15)]}
NAIVE = {"A": "A0 触发就买", "B": "B0 触发就追"}
def name(r): return f"{r[0]} · 持有 {r[1]} 小时"

def window(h1, t0):
    w = h1.loc[t0 - E.PRE: t0 + E.POST].copy(); miss = w.close.isna()
    w["close"] = w.close.ffill()
    for k in ("open", "high", "low"): w[k] = w[k].where(~miss, w.close)
    return w, int(miss.sum())
def rsi(c, n=14):
    d = np.diff(c, prepend=np.nan); up = np.where(d > 0, d, 0.0); dn = np.where(d < 0, -d, 0.0)
    out = np.full(len(c), np.nan)
    if len(c) <= n: return out
    au, ad = up[1:n + 1].mean(), dn[1:n + 1].mean()
    out[n] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    for i in range(n + 1, len(c)):
        au = (au * (n - 1) + up[i]) / n; ad = (ad * (n - 1) + dn[i]) / n
        out[i] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    return out
def entries(w, i0, group):
    """每种入场在哪一根买（窗口里的位置），没有是 None。只用到那一根为止的数据。"""
    O, C = w.open.to_numpy(), w.close.to_numpy()
    if group == "B": return {"B0 触发就追": i0, "B1 触发就追，15% 止损": i0}
    r = rsi(C); out = {"A0 触发就买": i0, "A1 第一根阳线": None, "A2 RSI 回到 30 以上": None}
    for j in range(i0 + 1, i0 + ENTRY_WIN + 1):
        if C[j] > O[j]: out["A1 第一根阳线"] = j; break
    for j in range(i0, i0 + ENTRY_WIN + 1):
        if r[j - 1] <= 30 < r[j]: out["A2 RSI 回到 30 以上"] = j; break
    return out
def trade(w, fund, b, hold, stop, cost):
    O, L, C = w.open.to_numpy(), w.low.to_numpy(), w.close.to_numpy()
    pe = C[b]; last = b + hold; px = C[last]; stopped = False
    if stop is not None:
        for k in range(b + 1, b + hold + 1):
            if L[k] <= pe * (1 - stop): last, px, stopped = k, min(pe * (1 - stop), O[k]), True; break
    t_in = w.index[b] + pd.Timedelta(hours=1); t_out = w.index[last] + pd.Timedelta(hours=1)
    fp = 0.0; nf = 0
    if len(fund):
        f = fund.loc[t_in - pd.Timedelta(minutes=1): t_out]
        f = f[(f.index.round("min") >= t_in) & (f.index.round("min") < t_out)]; nf = len(f)
        for ft, rate in f.items():
            j = w.index.get_indexer([ft.round("min").floor("h") - pd.Timedelta(hours=1)])[0]
            fp += rate * (C[j] if j >= 0 else pe) / pe
    r_nf = (px - pe) / pe - 2 * cost
    lo = float(np.min(L[b + 1: min(b + 24, last) + 1])) / pe - 1
    return dict(entry=pe, exit=px, stopped=stopped, funding=-fp, n_funding=nf, ret=r_nf - fp, ret_nofund=r_nf, low24=lo)
def run_events(ev, group):
    rows = []; cache = {}
    for e in ev.itertuples():
        if e.symbol not in cache:
            cache.clear(); cache[e.symbol] = (E.hourly(E.load(e.symbol)), E.load_funding(e.symbol))
        h1, fund = cache[e.symbol]; w, nmiss = window(h1, e.t0); i0 = w.index.get_loc(e.t0); ent = entries(w, i0, group)
        for r in RULES[group]:
            b = ent[r[0]]; out = {"symbol": e.symbol, "t0": e.t0, "rule": name(r), "miss_h1": nmiss, "traded": b is not None}
            for c, key in ((COST, ""), (COST2, "_cost2")):
                if b is None: out.update({"ret" + key: 0.0, "ret_nofund" + key: 0.0}); continue
                t = trade(w, fund, b, r[1], r[2], c)
                out.update({"delay": b - i0, "entry": t["entry"], "exit": t["exit"], "stopped": t["stopped"], "funding": t["funding"], "n_funding": t["n_funding"], "low24": t["low24"],
                            "ret" + key: t["ret"], "ret_nofund" + key: t["ret_nofund"]})
            rows.append(out)
    return pd.DataFrame(rows)
def cluster_t(R, g):
    N = len(R); m = R.mean(0); G = pd.Series(range(N)).groupby(g).indices
    S_ = np.array([R[ix].sum(0) for ix in G.values()]); n = np.array([len(ix) for ix in G.values()])
    k = len(n); se = np.sqrt(((S_ - n[:, None] * m) ** 2).sum(0) * k / (k - 1)) / N
    with np.errstate(divide="ignore", invalid="ignore"): t = np.where(se > 0, m / se, 0.0)
    return m, se, t, S_, n
def reality_check(R, g, seed, b=B_):
    m, se, t, S_, n = cluster_t(R, g); rng = np.random.default_rng(seed); G = len(n); mx = np.empty(b); done = 0
    while done < b:
        k = min(1000, b - done); idx = rng.integers(0, G, size=(k, G)); mb = S_[idx].sum(1) / n[idx].sum(1)[:, None]
        with np.errstate(divide="ignore", invalid="ignore"): Tb = np.where(se > 0, (mb - m) / se, -np.inf)
        mx[done: done + k] = Tb.max(1); done += k
    return dict(p=float((mx >= t.max()).mean()), tmax=float(t.max()), crit95=float(np.quantile(mx, 0.95)), m=m, se=se, t=t)
def weeks(t0): return pd.DatetimeIndex(t0).to_period("W-SUN").astype(str).to_numpy()
def matrix(T, col, group):
    return T.pivot_table(index=["t0", "symbol"], columns="rule", values=col, aggfunc="first")[[name(r) for r in RULES[group]]]
def summarize(T, group):
    names = [name(r) for r in RULES[group]]
    M, M2, MN = matrix(T, "ret", group), matrix(T, "ret_cost2", group), matrix(T, "ret_nofund", group)
    t0 = pd.DatetimeIndex(M.index.get_level_values("t0")); g = weeks(t0); R = M.to_numpy()
    rc = reality_check(R, g, SEED[group]); rc2 = reality_check(M2.to_numpy(), g, SEED[group])
    tr, te = t0 < SPLIT, t0 >= SPLIT
    _, _, t_tr, _, _ = cluster_t(R[tr], g[tr]); m_te, _, t_te, _, _ = cluster_t(R[te], g[te]); best_tr = int(np.argmax(t_tr))
    rules = []
    for k, nm in enumerate(names):
        sub = T[(T.rule == nm) & T.traded]; hold = RULES[group][k][1]
        nv = f"{NAIVE[group]} · 持有 {hold} 小时"; md, _, td, _, _ = cluster_t((R[:, k] - M[nv].to_numpy())[:, None], g)
        rules.append({"rule": nm, "mean": float(rc["m"][k]), "t": float(rc["t"][k]), "t_cost2": float(rc2["t"][k]), "mean_nofund": float(MN.to_numpy()[:, k].mean()),
                      "trade_share": float(len(sub) / len(M)), "n_trades": int(len(sub)), "mean_per_trade": float(sub.ret.mean()), "median_per_trade": float(sub.ret.median()), "win_rate": float((sub.ret > 0).mean()),
                      "worst": float(sub.ret.min()), "n_stopped": int(sub.stopped.sum()), "median_delay": float(sub.delay.median()), "low24_median": float(sub.low24.median()), "low24_p10": float(sub.low24.quantile(0.1)),
                      "train_t": float(t_tr[k]), "train_mean": float(R[tr, k].mean()), "test_mean": float(m_te[k]), "test_t": float(t_te[k]), "vs_naive_mean": float(md[0]), "vs_naive_t": float(td[0]),
                      "years": {int(y): float(R[t0.year == y, k].mean()) for y in sorted(set(t0.year))}})
    thr = 0.025 / N_CUM[group]
    checks = {f"Reality Check 的 p < {thr:.6f}": rc["p"] < thr, "训练段（2025 年及以前）选出的最好规则，验证段（2026 年）t ≥ 2": float(t_te[best_tr]) >= 2.0, "成本翻倍后 p < 0.05": rc2["p"] < 0.05}
    verdict = "通过" if all(checks.values()) else ("待观察" if (rc["p"] < 0.05 and m_te[best_tr] > 0) else "失败")
    return {"group": group, "n_events": int(len(M)), "n_weeks": int(len(set(g))), "n_train": int(tr.sum()), "n_test": int(te.sum()), "years_n": {int(y): int((t0.year == y).sum()) for y in sorted(set(t0.year))},
            "rc": {k: rc[k] for k in ("p", "tmax", "crit95")}, "rc_cost2": {k: rc2[k] for k in ("p", "tmax", "crit95")}, "best": names[int(np.argmax(rc["t"]))], "train_best": names[best_tr],
            "train_best_train_t": float(t_tr[best_tr]), "train_best_test_mean": float(m_te[best_tr]), "train_best_test_t": float(t_te[best_tr]),
            "funding_missing_trades": int((T.traded & (T.n_funding == 0)).sum()), "checks": checks, "verdict": verdict, "rules": rules}
def main():
    os.makedirs(RES, exist_ok=True); out = {}; lines = []
    for group in "AB":
        ev = pd.read_csv(os.path.join(HERE, "data", f"events_{group}.csv"), parse_dates=["t0"])
        T = run_events(ev, group); T.to_csv(os.path.join(RES, f"trades36_{group}.csv"), index=False)
        o = out[group] = summarize(T, group)
        lines.append(f"{group} 组 {o['verdict']} | {o['n_events']} 个事件（{o['n_weeks']} 周）| 最好的 {o['best']} t {o['rc']['tmax']:.2f} | Reality Check p {o['rc']['p']:.4f}（95% 临界值 {o['rc']['crit95']:.2f}）| 成本翻倍 p {o['rc_cost2']['p']:.4f}")
        lines.append(f"   训练段最好的 {o['train_best']}（训练 t {o['train_best_train_t']:.2f}）→ 2026 年平均 {o['train_best_test_mean']:+.2%} t {o['train_best_test_t']:.2f} | 资金费缺失的交易 {o['funding_missing_trades']} 笔 | 判定项 {o['checks']}")
        for r in o["rules"]:
            lines.append(f"   {r['rule']}：平均 {r['mean']:+.2%} t {r['t']:.2f}（成本翻倍 {r['t_cost2']:.2f}）| 出信号 {r['trade_share']:.0%}，每笔 {r['mean_per_trade']:+.2%}（中位数 {r['median_per_trade']:+.2%}），胜率 {r['win_rate']:.0%}，最差 {r['worst']:+.1%}，止损 {r['n_stopped']} 笔 | "
                         f"不算资金费 {r['mean_nofund']:+.2%} | 训练 {r['train_mean']:+.2%} t {r['train_t']:.2f} / 2026 年 {r['test_mean']:+.2%} t {r['test_t']:.2f} | 比触发就做 {r['vs_naive_mean']:+.2%} t {r['vs_naive_t']:.2f} | 24 小时内最低 中位 {r['low24_median']:+.1%} 最差一成 {r['low24_p10']:+.1%}")
            lines.append("      分年度 " + "  ".join(f"{y}:{v:+.1%}" for y, v in r["years"].items()))
    json.dump(out, open(os.path.join(RES, "results36.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    open(os.path.join(RES, "run_all36.log"), "w", encoding="utf-8").write("\n".join(lines) + "\n"); print("\n".join(lines))
if __name__ == "__main__": main()
