# -*- coding: utf-8 -*-
"""第一百零六轮（第 385–386 条）：特征池 + 概率模型（AiTrade 思路）。规则见 事先登记_第一百零六轮.md。
用法：python r106.py count（只数笔数）；python r106.py（算结果）"""
import json, math, os, sys, warnings
import numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
COINS = ["BTC", "ETH", "BNB", "XRP", "ADA", "DOGE", "LINK", "LTC", "SOL", "AVAX"]
FEATS = ["vol_50", "range_50", "upper_shadow_50", "lower_shadow_50", "ma50_dev", "body_ratio_50", "hour_sin", "hour_cos",
         "breakout_pullback_ratio", "false_breakout_count_10", "atr_contraction_5_20", "range_position_20", "taker_buy_ratio_10", "volume_ratio_5_50", "ret_10", "ret_50"]
HURDLE, FEE, SPLIT, FIRST, LAST = 3.87, 0.001, pd.Timestamp("2024-07-01"), pd.Timestamp("2022-01-01"), pd.Timestamp("2026-10-31 23:00")
TP, SL, HOLD = 2.0, 1.0, 24


def features(x):
    o, h, l, c, v, tb = (x[k].astype(float) for k in ["o", "h", "l", "c", "v", "tbv"])
    f = pd.DataFrame(index=x.index); r = c.pct_change(); hl = (h - l).where(h > l)
    f["vol_50"] = r.rolling(50).std(); f["range_50"] = ((h - l) / c).rolling(50).mean()
    f["upper_shadow_50"] = ((h - np.maximum(o, c)) / hl).rolling(50, min_periods=40).mean()
    f["lower_shadow_50"] = ((np.minimum(o, c) - l) / hl).rolling(50, min_periods=40).mean()
    f["ma50_dev"] = c / c.rolling(50).mean() - 1; f["body_ratio_50"] = ((c - o).abs() / hl).rolling(50, min_periods=40).mean()
    hr = pd.to_datetime(x.t, unit="ms").dt.hour.values; f["hour_sin"] = np.sin(2 * np.pi * hr / 24); f["hour_cos"] = np.cos(2 * np.pi * hr / 24)
    ph = h.shift(1).rolling(20).max(); brk = (c > ph).values; cv, hv, phv = c.values, h.values, ph.values; n = len(x); bpr = np.zeros(n)
    for i in range(n):
        for j in range(i, max(i - 10, -1), -1):
            if brk[j]:
                size = cv[j] - phv[j]; top = hv[j:i + 1].max(); bpr[i] = min((top - cv[i]) / size, 10.0) if size > 0 else 0.0; break
    f["breakout_pullback_ratio"] = bpr; f.loc[ph.isna(), "breakout_pullback_ratio"] = np.nan
    f["false_breakout_count_10"] = ((h > ph) & (c <= ph)).astype(float).rolling(10).sum()
    tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()], axis=1).max(axis=1)
    f["atr_contraction_5_20"] = tr.rolling(5).mean() / tr.rolling(20).mean()
    lo, hi = l.rolling(20).min(), h.rolling(20).max(); f["range_position_20"] = ((c - lo) / (hi - lo)).where(hi > lo)
    f["taker_buy_ratio_10"] = tb.rolling(10).sum() / v.rolling(10).sum(); f["volume_ratio_5_50"] = v.rolling(5).mean() / v.rolling(50).mean()
    f["ret_10"] = c / c.shift(10) - 1; f["ret_50"] = c / c.shift(50) - 1
    return f.replace([np.inf, -np.inf], np.nan), tr.rolling(20).mean()


def outcomes(x, atr, sign, hold=HOLD, delay=0):
    """每根 i 收盘发信号，第 i+1+delay 根开盘进场；返回 (标签, 净收益未扣费, 平仓根位置)。"""
    o, h, l, c = (x[k].astype(float).values for k in ["o", "h", "l", "c"]); n = len(o); a = atr.values
    lab = np.full(n, np.nan); ret = np.full(n, np.nan); ex = np.full(n, -1)
    for i in range(n - 1 - delay - hold):
        e0 = i + 1 + delay; e = o[e0]; A = a[i]
        if not (A > 0 and e > 0): continue
        tp, sl = e + sign * TP * A, e - sign * SL * A; done = False
        for k in range(e0, e0 + hold):
            hit_sl = l[k] <= sl if sign > 0 else h[k] >= sl; hit_tp = h[k] >= tp if sign > 0 else l[k] <= tp
            if hit_sl:
                px = (min(o[k], sl) if sign > 0 else max(o[k], sl)) if k > e0 else sl; lab[i] = 0; ret[i] = sign * (px / e - 1); ex[i] = k; done = True; break
            if hit_tp:
                px = (max(o[k], tp) if sign > 0 else min(o[k], tp)) if k > e0 else tp; lab[i] = 1; ret[i] = sign * (px / e - 1); ex[i] = k; done = True; break
        if not done:
            k = e0 + hold - 1; lab[i] = 0; ret[i] = sign * (c[k] / e - 1); ex[i] = k
    return lab, ret, ex


_P = {}


def panel():
    if "P" in _P: return _P["P"]
    P = {}
    for coin in COINS:
        x = pd.read_csv(os.path.join(D, coin + "USDT.csv.gz")).reset_index(drop=True); f, atr = features(x)
        ts = pd.to_datetime(x.t, unit="ms"); ok = ts >= ts.iloc[0] + pd.Timedelta(days=60)
        P[coin] = dict(x=x, f=f, atr=atr, ts=ts, ok=ok.values)
    _P["P"] = P; return P


def outc(coin, sign, hold=HOLD, delay=0):
    key = (coin, sign, hold, delay)
    if key not in _P: p = panel()[coin]; _P[key] = outcomes(p["x"], p["atr"], sign, hold, delay)
    return _P[key]


def select(X, y, use_all=False):
    if use_all: return list(FEATS)
    auc = {k: abs(roc_auc_score(y, X[k]) - 0.5) for k in FEATS}; top = sorted(auc, key=auc.get, reverse=True)[:10]; keep = []
    C = X[top].corr()
    for k in top:
        if all(abs(C.at[k, j]) <= 0.8 for j in keep): keep.append(k)
    return keep


def predictions(sign, use_all=False):
    """向前滚动：每季度重训，返回每个币每根的样本外概率和当季门槛（90%、95% 分位）。"""
    key = ("pred", sign, use_all)
    if key in _P: return _P[key]
    P = panel(); rows = []
    for coin in COINS:
        lab = outc(coin, sign)[0]; p = P[coin]
        rows.append(pd.DataFrame({"coin": coin, "i": np.arange(len(lab)), "ts": p["ts"].values, "y": lab, "ok": p["ok"]}).join(p["f"].reset_index(drop=True)))
    A = pd.concat(rows, ignore_index=True); A = A[A.ok & A[FEATS].notna().all(axis=1)]
    out = []; log = []
    for q in pd.period_range(FIRST, LAST, freq="Q"):
        cut = q.start_time; tr = A[(A.ts + pd.Timedelta(hours=HOLD + 1) <= cut) & A.y.notna()]; te = A[(A.ts >= cut) & (A.ts <= min(q.end_time, LAST))]
        if te.empty: continue
        feats = select(tr, tr.y.values, use_all); mu, sd = tr[feats].mean(), tr[feats].std().replace(0, 1)
        m = LogisticRegression(penalty="l1", C=0.05, solver="liblinear", max_iter=200, random_state=0).fit((tr[feats] - mu) / sd, tr.y.values)
        ptr = m.predict_proba((tr[feats] - mu) / sd)[:, 1]; th90, th95 = np.quantile(ptr, 0.9), np.quantile(ptr, 0.95)
        pte = m.predict_proba((te[feats] - mu) / sd)[:, 1]
        out.append(pd.DataFrame({"coin": te.coin.values, "i": te.i.values, "ts": te.ts.values, "p": pte, "th90": th90, "th95": th95}))
        log.append(dict(q=str(q), n_train=len(tr), base=float(tr.y.mean()), feats=feats, coef={k: float(b) for k, b in zip(feats, m.coef_[0]) if b != 0}, th90=float(th90)))
    _P[key] = (pd.concat(out, ignore_index=True), log); return _P[key]


def trades(sign, th="th90", hold=HOLD, delay=0, use_all=False, fee=FEE):
    pr, _ = predictions(sign, use_all); rows = []
    for coin, g in pr[pr.p >= pr[th]].groupby("coin"):
        _, ret, ex = outc(coin, sign, hold, delay); ts = panel()[coin]["ts"]; busy = -1
        for i in g.i.values:
            if i + 1 + delay <= busy or ex[i] < 0: continue
            rows.append(dict(coin=coin, i=int(i), entry=ts.iloc[i + 1 + delay], exit_bar=int(ex[i]), gross=ret[i], net=ret[i] - 2 * fee)); busy = ex[i]
    return pd.DataFrame(rows)


def random_control(T, sign, draws=20, seed=106):
    """同一个币、同一季度里随机挑同样多的进场时刻，同样的止盈止损，平均净收益。"""
    rng = np.random.default_rng(seed); pr, _ = predictions(sign); res = []
    pr = pr.assign(q=pd.PeriodIndex(pr.ts, freq="Q"))
    T = T.assign(q=pd.PeriodIndex(T.entry, freq="Q"))
    for _ in range(draws):
        tot = []
        for (coin, q), g in T.groupby(["coin", "q"]):
            pool = pr[(pr.coin == coin) & (pr.q == q)].i.values; _, ret, ex = outc(coin, sign)
            pick = rng.choice(pool, size=min(len(g), len(pool)), replace=False); tot += [ret[i] - 2 * FEE for i in pick if ex[i] >= 0]
        res.append(np.mean(tot))
    return float(np.mean(res))


def wk_t(T):
    if len(T) < 2: return float("nan"), float("nan")
    x = T.net.values; m = x.mean(); g = pd.Series(x - m).groupby(pd.PeriodIndex(T.entry, freq="W").values).sum().values; G = len(g)
    v = (g ** 2).sum() / len(x) ** 2 * G / max(G - 1, 1); return m, m / math.sqrt(v) if v > 0 else float("nan")


SPEC = {"ML-L": (385, 1), "ML-S": (386, -1)}


def evaluate(k):
    no, sign = SPEC[k]; T = trades(sign); m, t = wk_t(T); tr, te = T[T.entry < SPLIT], T[T.entry >= SPLIT]; mtr, ttr = wk_t(tr); mte, tte = wk_t(te)
    _, tc = wk_t(trades(sign, fee=2 * FEE))
    var = {"进场门槛 95% 分位": wk_t(trades(sign, th="th95")), "最长持有 12 根": wk_t(trades(sign, hold=12)), "不筛选（16 个特征直接 L1）": wk_t(trades(sign, use_all=True)), "晚一根进场": wk_t(trades(sign, delay=1))}
    ch = {"t ≥ %.2f" % HURDLE: t >= HURDLE, "前后两段 t 都 ≥ 2": ttr >= 2 and tte >= 2, "成本翻倍 t ≥ 2": tc >= 2, "变体平均都为正": all(v[0] > 0 for v in var.values())}
    rc = random_control(T, sign); pr, log = predictions(sign)
    lab = pd.concat([pd.DataFrame({"coin": c, "i": np.arange(len(outc(c, sign)[0])), "y": outc(c, sign)[0]}) for c in COINS]); pr = pr.merge(lab, on=["coin", "i"]).dropna(subset=["y"])
    oos_auc = float(roc_auc_score(pr.y, pr.p)); base_rate = float(pr.y.mean()); hit_rate = float(pr[pr.p >= pr.th90].y.mean())
    o = dict(no=no, n=len(T), coins=int(T.coin.nunique()), start=str(T.entry.min()), end=str(T.entry.max()), mean=m, t=t, win=float((T.net > 0).mean()),
             n_train=len(tr), mean_train=mtr, t_train=ttr, n_test=len(te), mean_test=mte, t_test=tte, t_cost2=tc, random_mean=rc, vs_random=m - rc, oos_auc=oos_auc, base_rate=base_rate, label_rate_when_signal=hit_rate,
             by_year={str(y): [int(len(g)), float(g.net.mean())] for y, g in T.groupby(T.entry.dt.year)}, by_coin={c: [int(len(g)), float(g.net.mean())] for c, g in T.groupby("coin")},
             variants={a: dict(mean=b[0], t=b[1]) for a, b in var.items()}, checks={a: bool(b) for a, b in ch.items()},
             verdict="通过" if all(ch.values()) else ("待观察" if (t >= 2 and mtr > 0 and mte > 0) else "失败"), models=log)
    return o, T


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k, (no, sign) in SPEC.items():
            T = trades(sign); print(no, k, "%d 笔（%d 个币），%s 到 %s，前段 %d、后段 %d" % (len(T), T.coin.nunique(), T.entry.min(), T.entry.max(), (T.entry < SPLIT).sum(), (T.entry >= SPLIT).sum()), flush=True)
        return
    R = {}
    for k in SPEC:
        o, T = evaluate(k); R[k] = o; T.to_csv(os.path.join(HERE, "trades106_%s.csv" % k), index=False)
        print(o["no"], k, o["verdict"], {a: (round(b, 5) if isinstance(b, float) else b) for a, b in o.items() if a not in ("variants", "checks", "models", "by_coin")}, {a: (round(b["mean"], 5), round(b["t"], 2)) for a, b in o["variants"].items()}, flush=True)
    json.dump(R, open(os.path.join(HERE, "results106.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)


if __name__ == "__main__":
    main()
