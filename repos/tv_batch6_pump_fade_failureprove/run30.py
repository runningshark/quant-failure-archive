"""第三十轮 · 主程序：TradingView 第六批热门脚本（第二组搜索词，收藏 1,000–2,000），在第二十四轮的 268 个事件里按信号开空。"""
import json, os, sys, time
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
STUDY24 = os.environ.get("STUDY24", HERE)   # 公开仓库里第二十四轮的代码和数据就在同一个目录
sys.path.insert(0, STUDY24)
import events24 as E, run24 as R24
import signals30 as S26
RES = os.path.join(HERE, "results")
HOLDS = (24, 72); N_CUM = 125; SEED = 30; SPLIT = pd.Timestamp("2026-01-01")
SIGNALS = S26.SIGNALS
RULES = [(s, h) for s in SIGNALS for h in HOLDS]
RULE_NAMES = [f"{s} · 持有 {h} 小时" for s, h in RULES]

def run_events(ev):
    rows = []; cache = {}
    for e in ev.itertuples():
        if e.symbol not in cache:
            cache.clear()
            cache[e.symbol] = (E.hourly(E.load("h1", e.symbol)), E.load("m15", e.symbol), E.load_funding(e.symbol))
        h1, m15, fund = cache[e.symbol]
        w, U, D, nmiss = R24.window(h1, m15, e.t0)
        i0 = w.index.get_loc(e.t0)
        sig = S26.all_signals(w, i0)
        for s, hold in RULES:
            out = {"symbol": e.symbol, "t0": e.t0, "signal": s, "hold": hold}
            for c, key in ((R24.COST, ""), (R24.COST2, "_cost2")):
                t = R24.trade(w, fund, i0, sig[s], hold, c)
                if t is None:
                    out.update({"traded": False, "ret" + key: 0.0, "ret_nofund" + key: 0.0})
                else:
                    out.update({"traded": True, "delay": t["delay"], "liq": t["liq"], "funding": t["funding"], "n_funding": t["n_funding"],
                                "entry": t["entry"], "exit": t["exit"], "ret" + key: t["ret"], "ret_nofund" + key: t["ret_nofund"]})
            rows.append(out)
    return pd.DataFrame(rows)

def matrix(T, col):
    M_ = T.pivot_table(index=["t0", "symbol"], columns=["signal", "hold"], values=col, aggfunc="first")
    return M_[[(s, h) for s, h in RULES]]

def summarize(T):
    Mx = matrix(T, "ret"); M2 = matrix(T, "ret_cost2"); MN = matrix(T, "ret_nofund")
    g = R24.weeks(Mx.index); R = Mx.to_numpy()
    rc = R24.reality_check(R, g, seed=SEED); rc2 = R24.reality_check(M2.to_numpy(), g, seed=SEED)
    t0 = pd.DatetimeIndex(Mx.index.get_level_values("t0"))
    tr, te = t0 < SPLIT, t0 >= SPLIT
    _, _, t_tr, _, _ = R24.cluster_t(R[tr], g[tr])
    m_te, _, t_te, _, _ = R24.cluster_t(R[te], g[te])
    best_tr = int(np.argmax(t_tr))
    traded = T.pivot_table(index=["t0", "symbol"], columns=["signal", "hold"], values="traded", aggfunc="first")[[(s, h) for s, h in RULES]].to_numpy()
    rules = []
    for k, (s, h) in enumerate(RULES):
        sub = T[(T.signal == s) & (T.hold == h) & (T.traded)]
        diff = R[:, k] - Mx[("S0 触发就空", h)].to_numpy()
        md, _, td, _, _ = R24.cluster_t(diff[:, None], g)
        rules.append({"rule": RULE_NAMES[k], "mean": float(rc["m"][k]), "t": float(rc["t"][k]), "t_cost2": float(rc2["t"][k]),
                      "mean_nofund": float(MN.to_numpy()[:, k].mean()), "trade_share": float(traded[:, k].mean()), "n_trades": int(len(sub)),
                      "mean_per_trade": float(sub.ret.mean()) if len(sub) else 0.0, "win_rate": float((sub.ret > 0).mean()) if len(sub) else 0.0,
                      "n_liq": int(sub.liq.sum()) if len(sub) else 0, "median_delay": float(sub.delay.median()) if len(sub) else None,
                      "train_t": float(t_tr[k]), "test_mean": float(m_te[k]), "test_t": float(t_te[k]), "vs_naive_mean": float(md[0]), "vs_naive_t": float(td[0])})
    checks = {f"Reality Check 的 p < {0.025 / N_CUM:.6f}": rc["p"] < 0.025 / N_CUM,
              "训练段（2025 年及以前）选出的最好规则，验证段（2026 年）t ≥ 2": float(t_te[best_tr]) >= 2.0,
              "成本翻倍后 p < 0.05": rc2["p"] < 0.05}
    verdict = "通过" if all(checks.values()) else ("待观察" if (rc["p"] < 0.05 and m_te[best_tr] > 0) else "失败")
    return {"n_events": int(len(Mx)), "n_weeks": int(len(set(g))), "n_train": int(tr.sum()), "n_test": int(te.sum()),
            "rc": {k: rc[k] for k in ("p", "tmax", "crit95")}, "rc_cost2": {k: rc2[k] for k in ("p", "tmax", "crit95")},
            "best": RULE_NAMES[int(np.argmax(rc["t"]))], "train_best": RULE_NAMES[best_tr], "train_best_test_mean": float(m_te[best_tr]),
            "train_best_test_t": float(t_te[best_tr]), "share_positive": float((rc["m"] > 0).mean()), "n_t_gt2": int((rc["t"] > 2).sum()),
            "checks": checks, "verdict": verdict, "rules": rules}

def main():
    os.makedirs(RES, exist_ok=True); t_start = time.time()
    ev = pd.read_csv(os.path.join(STUDY24, "data", "events.csv"), parse_dates=["t0"])
    T = run_events(ev)
    T.to_csv(os.path.join(RES, "trades30.csv"), index=False)
    out = summarize(T); out["seconds"] = round(time.time() - t_start)
    json.dump(out, open(os.path.join(RES, "results30.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    L = [f"第三十轮 {out['verdict']} | {out['n_events']} 个事件（{out['n_weeks']} 周），10 条规则 | 最好的 {out['best']} t {max(r['t'] for r in out['rules']):.2f} | "
         f"Reality Check p {out['rc']['p']:.4f}（95% 临界值 {out['rc']['crit95']:.2f}）| 平均收益为正 {out['share_positive']:.0%}，t>2 的 {out['n_t_gt2']} 条",
         f"   训练段最好的 {out['train_best']} → 验证段平均 {out['train_best_test_mean']:+.2%} t {out['train_best_test_t']:.2f} | 成本翻倍 p {out['rc_cost2']['p']:.4f}",
         "   判定项 " + str(out["checks"])]
    for r in sorted(out["rules"], key=lambda r: -r["t"]):
        L.append(f"   {r['rule']}：平均 {r['mean']:+.2%} t {r['t']:.2f}（成本翻倍 {r['t_cost2']:.2f}）| 出信号 {r['trade_share']:.0%}，每笔 {r['mean_per_trade']:+.2%}，胜率 {r['win_rate']:.0%}，爆仓 {r['n_liq']}，"
                 f"信号离触发 {r['median_delay']} 小时 | 不算资金费 {r['mean_nofund']:+.2%} | 训练 t {r['train_t']:.2f} / 验证 {r['test_mean']:+.2%} t {r['test_t']:.2f} | 比触发就空 {r['vs_naive_mean']:+.2%} t {r['vs_naive_t']:.2f}")
    L.append(f"用时 {out['seconds']} 秒")
    open(os.path.join(RES, "run_all30.log"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))

if __name__ == "__main__":
    main()
