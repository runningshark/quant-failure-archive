"""第二十四轮 · 主程序：每个“24 小时翻倍”事件，按 10 个信号 × 2 个持有期开空，Reality Check。"""
import json, os, sys, time
import numpy as np, pandas as pd
import events24 as E, signals24 as S
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
HOLDS = (24, 72)
WINDOW = 72          # 触发那根之后 72 根
COST, COST2 = 0.001, 0.002
N_CUM = 119
B, SEED = 10_000, 24
SPLIT = pd.Timestamp("2026-01-01")
RULES = [(s, h) for s in S.SIGNALS for h in HOLDS]
RULE_NAMES = [f"{s} · 持有 {h} 小时" for s, h in RULES]

def window(h1, m15, t0):
    w = h1.loc[t0 - E.PRE: t0 + E.POST].copy()
    miss = w.close.isna()
    w["close"] = w.close.ffill()
    for k in ("open", "high", "low"):
        w[k] = w[k].where(~miss, w.close)
    w["volume"] = w.volume.fillna(0.0)
    q = m15.loc[w.index[0]: w.index[-1] + pd.Timedelta(minutes=45)]
    k = ((q.index - w.index[0]) // pd.Timedelta(hours=1)).to_numpy()
    U, D = S.up_down_volume(q.open.to_numpy(), q.close.to_numpy(), q.volume.to_numpy(), k, len(w))
    return w, U, D, int(miss.sum())

def trade(w, fund, i0, sig, hold, cost):
    hit = np.flatnonzero(sig[i0: i0 + WINDOW + 1])
    if not len(hit): return None
    b = i0 + int(hit[0]); C, Hh = w.close.to_numpy(), w.high.to_numpy()
    pe = C[b]; last = b + hold
    t_in = w.index[b] + pd.Timedelta(hours=1); t_out = t_in + pd.Timedelta(hours=hold)
    liq = bool(np.nanmax(Hh[b + 1: last + 1]) >= 2 * pe)
    if len(fund):
        f = fund.loc[t_in - pd.Timedelta(minutes=1): t_out]
        f = f[(f.index.round("min") >= t_in) & (f.index.round("min") < t_out)]
    else:
        f = pd.Series(dtype=float)
    fp = 0.0
    for ft, rate in f.items():
        j = w.index.get_indexer([ft.round("min").floor("h") - pd.Timedelta(hours=1)])[0]
        fp += rate * (C[j] if j >= 0 else pe) / pe
    px = C[last]
    gross = (pe - px) / pe
    if liq:
        r = r_nf = -1.0 - cost
    else:
        r_nf = gross - 2 * cost
        r = r_nf + fp
    return dict(delay=int(hit[0]), entry=pe, exit=px, liq=liq, funding=fp, n_funding=len(f), ret=r, ret_nofund=r_nf)

def run_events(ev, cost_list=(COST, COST2)):
    rows = []; cache = {}
    for e in ev.itertuples():
        if e.symbol not in cache:
            cache.clear()
            h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol); fund = E.load_funding(e.symbol)
            cache[e.symbol] = (h1, m15, fund)
        h1, m15, fund = cache[e.symbol]
        w, U, D, nmiss = window(h1, m15, e.t0)
        i0 = w.index.get_loc(e.t0)
        sig = S.all_signals(w, U, D, i0)
        for s, hold in RULES:
            out = {"symbol": e.symbol, "t0": e.t0, "signal": s, "hold": hold, "miss_h1": nmiss}
            for c in cost_list:
                t = trade(w, fund, i0, sig[s], hold, c)
                key = "" if c == COST else "_cost2"
                if t is None:
                    out.update({"traded": False, "ret" + key: 0.0, "ret_nofund" + key: 0.0})
                else:
                    out.update({"traded": True, "delay": t["delay"], "liq": t["liq"], "funding": t["funding"], "n_funding": t["n_funding"],
                                "entry": t["entry"], "exit": t["exit"], "ret" + key: t["ret"], "ret_nofund" + key: t["ret_nofund"]})
            rows.append(out)
    return pd.DataFrame(rows)

# ---------- 统计 ----------
def matrix(T, col):
    M = T.pivot_table(index=["t0", "symbol"], columns=["signal", "hold"], values=col, aggfunc="first")
    M = M[[(s, h) for s, h in RULES]]
    return M

def cluster_t(R, g):
    N = len(R); m = R.mean(0)
    G = pd.Series(range(N)).groupby(g).indices
    S_ = np.array([R[ix].sum(0) for ix in G.values()]); n = np.array([len(ix) for ix in G.values()])
    resid = S_ - n[:, None] * m
    k = len(n)
    se = np.sqrt((resid ** 2).sum(0) * k / (k - 1)) / N
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where(se > 0, m / se, 0.0)
    return m, se, t, S_, n

def reality_check(R, g, b=B, seed=SEED):
    m, se, t, S_, n = cluster_t(R, g)
    rng = np.random.default_rng(seed); G = len(n); mx = np.empty(b); done = 0
    while done < b:
        k = min(1000, b - done)
        idx = rng.integers(0, G, size=(k, G))
        Sb = S_[idx].sum(1); Nb = n[idx].sum(1)
        mb = Sb / Nb[:, None]
        with np.errstate(divide="ignore", invalid="ignore"):
            Tb = np.where(se > 0, (mb - m) / se, -np.inf)
        mx[done: done + k] = Tb.max(1); done += k
    tmax = t.max()
    return dict(p=float((mx >= tmax).mean()), tmax=float(tmax), crit95=float(np.quantile(mx, 0.95)), m=m, se=se, t=t)

def weeks(index):
    return pd.DatetimeIndex(index.get_level_values("t0")).to_period("W-SUN").astype(str).to_numpy()

def summarize(T):
    M = matrix(T, "ret"); M2 = matrix(T, "ret_cost2"); MN = matrix(T, "ret_nofund")
    g = weeks(M.index); R = M.to_numpy()
    rc = reality_check(R, g); rc2 = reality_check(M2.to_numpy(), g)
    t0 = pd.DatetimeIndex(M.index.get_level_values("t0"))
    tr, te = t0 < SPLIT, t0 >= SPLIT
    _, _, t_tr, _, _ = cluster_t(R[tr], g[tr])
    m_te, se_te, t_te, _, _ = cluster_t(R[te], g[te])
    best_tr = int(np.argmax(t_tr))
    old_tr, old_te = t0 < pd.Timestamp("2024-01-01"), t0 >= pd.Timestamp("2024-01-01")
    _, _, t_otr, _, _ = cluster_t(R[old_tr], g[old_tr]); m_ote, _, t_ote, _, _ = cluster_t(R[old_te], g[old_te])
    best_otr = int(np.argmax(t_otr))
    rules = []
    traded = T.pivot_table(index=["t0", "symbol"], columns=["signal", "hold"], values="traded", aggfunc="first")[[(s, h) for s, h in RULES]]
    for k, (s, h) in enumerate(RULES):
        sub = T[(T.signal == s) & (T.hold == h) & (T.traded)]
        naive = M[("S0 触发就空", h)].to_numpy()
        diff = R[:, k] - naive
        md, sd, td, _, _ = cluster_t(diff[:, None], g)
        rules.append({"rule": RULE_NAMES[k], "mean": float(rc["m"][k]), "t": float(rc["t"][k]), "t_cost2": float(rc2["t"][k]),
                      "mean_nofund": float(MN.to_numpy()[:, k].mean()), "trade_share": float(traded.to_numpy()[:, k].mean()),
                      "n_trades": int(len(sub)), "mean_per_trade": float(sub.ret.mean()) if len(sub) else 0.0,
                      "win_rate": float((sub.ret > 0).mean()) if len(sub) else 0.0, "n_liq": int(sub.liq.sum()) if len(sub) else 0,
                      "median_delay": float(sub.delay.median()) if len(sub) else None,
                      "train_t": float(t_tr[k]), "test_mean": float(m_te[k]), "test_t": float(t_te[k]),
                      "vs_naive_mean": float(md[0]), "vs_naive_t": float(td[0])})
    years = {}
    for y in sorted(set(t0.year)):
        sel = t0.year == y
        years[int(y)] = {"n": int(sel.sum()), **{RULE_NAMES[k]: float(R[sel, k].mean()) for k in range(len(RULES))}}
    fund_missing = int(((T.traded) & (T.n_funding == 0)).sum())
    checks = {f"Reality Check 的 p < {0.025 / N_CUM:.6f}": rc["p"] < 0.025 / N_CUM,
              "训练段（2025 年及以前）选出的最好规则，验证段（2026 年）t ≥ 2": float(t_te[best_tr]) >= 2.0,
              "成本翻倍后 p < 0.05": rc2["p"] < 0.05}
    verdict = "通过" if all(checks.values()) else ("待观察" if (rc["p"] < 0.05 and m_te[best_tr] > 0) else "失败")
    return {"n_events": int(len(M)), "n_weeks": int(len(set(g))), "n_train": int(tr.sum()), "n_test": int(te.sum()),
            "rc": {k: rc[k] for k in ("p", "tmax", "crit95")}, "rc_cost2": {k: rc2[k] for k in ("p", "tmax", "crit95")},
            "best": RULE_NAMES[int(np.argmax(rc["t"]))], "train_best": RULE_NAMES[best_tr],
            "train_best_test_mean": float(m_te[best_tr]), "train_best_test_t": float(t_te[best_tr]),
            "old_split": {"train_best": RULE_NAMES[best_otr], "test_mean": float(m_ote[best_otr]), "test_t": float(t_ote[best_otr])},
            "share_positive": float((rc["m"] > 0).mean()), "n_t_gt2": int((rc["t"] > 2).sum()),
            "funding_missing_trades": fund_missing, "checks": checks, "verdict": verdict, "rules": rules, "years": years}

def main():
    os.makedirs(RES, exist_ok=True)
    t_start = time.time()
    ev = pd.read_csv(os.path.join(HERE, "data", "events.csv"), parse_dates=["t0"])
    T = run_events(ev)
    T.to_csv(os.path.join(RES, "trades24.csv"), index=False)
    out = summarize(T)
    out["seconds"] = round(time.time() - t_start)
    json.dump(out, open(os.path.join(RES, "results24.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    lines = [f"第二十四轮 {out['verdict']} | {out['n_events']} 个事件（{out['n_weeks']} 周），20 条规则 | 最好的 {out['best']} t {max(r['t'] for r in out['rules']):.2f} | "
             f"Reality Check p {out['rc']['p']:.4f}（95% 临界值 {out['rc']['crit95']:.2f}）| 平均收益为正 {out['share_positive']:.0%}，t>2 的 {out['n_t_gt2']} 条",
             f"   训练段最好的 {out['train_best']} → 验证段平均 {out['train_best_test_mean']:+.2%} t {out['train_best_test_t']:.2f} | 成本翻倍 p {out['rc_cost2']['p']:.4f}",
             f"   老切分（2024-01-01）：训练段最好的 {out['old_split']['train_best']} → 验证段 {out['old_split']['test_mean']:+.2%} t {out['old_split']['test_t']:.2f}",
             f"   资金费缺失的交易 {out['funding_missing_trades']} 笔", "   判定项 " + str(out["checks"])]
    for r in sorted(out["rules"], key=lambda r: -r["t"]):
        lines.append(f"   {r['rule']}：平均 {r['mean']:+.2%} t {r['t']:.2f}（成本翻倍 {r['t_cost2']:.2f}）| 出信号 {r['trade_share']:.0%}，每笔 {r['mean_per_trade']:+.2%}，胜率 {r['win_rate']:.0%}，爆仓 {r['n_liq']}，"
                     f"信号离触发 {r['median_delay']} 小时 | 不算资金费 {r['mean_nofund']:+.2%} | 训练 t {r['train_t']:.2f} / 验证 {r['test_mean']:+.2%} t {r['test_t']:.2f} | 比触发就空 {r['vs_naive_mean']:+.2%} t {r['vs_naive_t']:.2f}")
    lines.append(f"用时 {out['seconds']} 秒")
    open(os.path.join(RES, "run_all24.log"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))

if __name__ == "__main__":
    main()
