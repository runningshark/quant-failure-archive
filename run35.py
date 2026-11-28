"""第 131 条（第三十五轮）· 见顶信号出现后，再拉高到信号价的 1.2 倍才开空。

信号来自第 124、126–130 条（已公开，逐笔信号在 results/signals35_public.csv）和第 31–33 轮（还没公开，
只给逐事件收益：results/anon_returns35.csv）。判定按 事先登记_第三十五轮.md。"""
import os, sys, json
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from core35 import trade
from run24 import cluster_t, reality_check
N_CUM, SEED, B, SPLIT = 129, 35, 10_000, pd.Timestamp("2026-01-01")
XS = ["X1", "X2", "X3", "X4"]
XNAME = {"X1": "不到 30 分钟", "X2": "不到 30 分钟 + 止盈 5%", "X3": "24 小时", "X4": "24 小时 + 止盈 10%"}
def events():
    ev = pd.read_csv(os.path.join(HERE, "data", "events.csv"), parse_dates=["t0"])
    ev["wk"] = ev.t0.dt.to_period("W-SUN").astype(str); return ev
def run_trades(S):
    """从原始 K 线重算已公开信号的逐笔结果（要先跑 dl_stage1.py、dl_stage2.py）。"""
    import data35 as D
    rows = []
    for x in S.itertuples():
        h1, m15, fund = D.data(x.symbol)
        t_sig = x.t0 + pd.Timedelta(hours=int(x.delay) + 1); P = float(x.entry)
        fz = lambda a, b, pe, fund=fund, h1=h1: D.funding(fund, h1, a, b, pe)
        r1 = trade(m15, t_sig, P, fz)
        if r1 is None: continue
        r2 = trade(m15, t_sig, P, fz, cost=0.002)
        d = dict(round=x.round, signal=x.signal, symbol=x.symbol, t0=x.t0, delay=int(x.delay), P=P, entry_time=r1["entry_time"],
                 wait_h=(r1["entry_time"] - t_sig) / pd.Timedelta(hours=1))
        for X in XS: d[X] = r1[X]; d[X + "_kind"] = r1[X + "_kind"]; d[X + "_c2"] = r2[X]
        rows.append(d)
    return pd.DataFrame(rows)
def summarize(TR, A, S):
    ev = events(); g = ev.wk.to_numpy()
    order = json.load(open(os.path.join(HERE, "results", "signal_order.json"), encoding="utf-8"))
    key = {(s, t): i for i, (s, t) in enumerate(zip(ev.symbol, ev.t0))}
    cols = [(o, X) for o in order for X in XS]
    M, M2 = np.zeros((len(ev), len(cols))), np.zeros((len(ev), len(cols)))
    info = []
    for j, (o, X) in enumerate(cols):
        if o["public"]:
            sub = TR[(TR["round"] == o["round"]) & (TR.signal == o["label"])]
            for s, t, r, r2 in zip(sub.symbol, sub.t0, sub[X], sub[X + "_c2"]):
                M[key[(s, t)], j] = r; M2[key[(s, t)], j] = r2
            n, pt = len(sub), sub[X]
            liq = int((sub[X + "_kind"] == "爆仓").sum())
        else:
            lab = o["label"]; tr_ = A[f"{lab}|traded"].to_numpy() == 1
            M[:, j] = A[f"{lab}|{X}"].to_numpy(); M2[:, j] = A[f"{lab}|{X}_c2"].to_numpy()
            n, pt, liq = int(tr_.sum()), pd.Series(M[tr_, j]), int(A[f"{lab}|{X}_liq"].sum())
        info.append(dict(round=o["round"], signal=o["label"], public=o["public"], exit=XNAME[X], n_trades=int(n),
                         mean_per_trade=float(pt.mean()) if n else None, win_rate=float((pt > 0).mean()) if n else None, n_liq=liq))
    rc = reality_check(M, g, b=B, seed=SEED); rc2 = reality_check(M2, g, b=B, seed=SEED)
    tr = (ev.t0 < SPLIT).to_numpy(); te = ~tr
    _, _, t_tr, _, _ = cluster_t(M[tr], g[tr]); m_te, _, t_te, _, _ = cluster_t(M[te], g[te])
    best_tr = int(np.nanargmax(t_tr)); best = int(np.argmax(rc["t"]))
    for j, d in enumerate(info):
        d.update(mean=float(rc["m"][j]), t=float(rc["t"][j]), t_cost2=float(rc2["t"][j]), train_t=float(t_tr[j]), test_mean=float(m_te[j]), test_t=float(t_te[j]))
    checks = {f"Reality Check 的 p < {0.025 / N_CUM:.6f}": bool(rc["p"] < 0.025 / N_CUM),
              "训练段（2025 年及以前）选出的最好组合，验证段（2026 年）t ≥ 2": bool(t_te[best_tr] >= 2.0),
              "成本翻倍后 p < 0.05": bool(rc2["p"] < 0.05)}
    verdict = "通过" if all(checks.values()) else ("待观察" if (rc["p"] < 0.05 and m_te[best_tr] > 0) else "失败")
    lab = lambda j: f"{info[j]['signal']} · {info[j]['exit']}"
    # 已公开规则（不含触发就空）合并：等拉高再空 vs 原来信号一出就空、持有 24 小时
    P_ = TR[~TR.signal.str.startswith("S0")]; Sd = S[~S.signal.str.startswith("S0")]
    pooled = {"wait_" + X: dict(per_trade=float(P_[X].mean()), win=float((P_[X] > 0).mean()), liq_rate=float((P_[X + "_kind"] == "爆仓").mean())) for X in XS}
    pooled["direct_24h"] = dict(per_trade=float(Sd.ret24_direct.mean()), win=float((Sd.ret24_direct > 0).mean()), liq_rate=float(Sd.liq24_direct.astype(bool).mean()))
    share = (P_.groupby(["round", "signal"]).size() / Sd.groupby(["round", "signal"]).size()).dropna()
    pooled["pump_share_median"] = float(share.median()); pooled["n_rules"] = int(Sd.groupby(["round", "signal"]).ngroups)
    return dict(verdict=verdict, checks=checks, n_events=int(len(ev)), n_weeks=int(len(set(g))), n_signals=len(order), n_combos=len(cols),
                rc={k: float(rc[k]) for k in ("p", "tmax", "crit95")}, rc_cost2={k: float(rc2[k]) for k in ("p", "tmax", "crit95")},
                best=lab(best), train_best=lab(best_tr), train_best_train_t=float(t_tr[best_tr]), train_best_test_mean=float(m_te[best_tr]),
                train_best_test_t=float(t_te[best_tr]), pooled_public=pooled, combos=info)
def load_inputs():
    TR = pd.read_csv(os.path.join(HERE, "results", "trades35_public.csv"), parse_dates=["t0", "entry_time"])
    A = pd.read_csv(os.path.join(HERE, "results", "anon_returns35.csv"), parse_dates=["t0"])
    S = pd.read_csv(os.path.join(HERE, "results", "signals35_public.csv"), parse_dates=["t0"])
    return TR, A, S
if __name__ == "__main__":
    TR, A, S = load_inputs(); out = summarize(TR, A, S)
    print(out["verdict"], out["rc"], out["best"], "|", out["train_best"], f"{out['train_best_test_mean']:+.2%}", round(out["train_best_test_t"], 2))
