"""第三十轮 · 自检。"""
import os
import numpy as np, pandas as pd
import run30 as R, signals30 as S
import events24 as E, run24 as R24
HERE = os.path.dirname(os.path.abspath(__file__)); ok_all = True
def say(ok, text):
    global ok_all; ok_all &= bool(ok); print(("通过 " if ok else "没通过 ") + text, flush=True)
ev = pd.read_csv(os.path.join(R.STUDY24, "data", "events.csv"), parse_dates=["t0"])
diff = chk = 0
for e in ev.sample(25, random_state=1).itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    full = S.all_signals(w, i0)
    for j in range(i0, i0 + 73, 3):
        part = S.all_signals(w.iloc[: j + 1], i0)
        for k in S.SIGNALS:
            chk += 1; diff += int(bool(part[k][j]) != bool(full[k][j]))
say(diff == 0, f"1. 未来函数：25 个事件、{chk} 个（信号, 时刻）截断重算，不一致 {diff} 个")
T = pd.read_csv(os.path.join(HERE, "results", "trades30.csv"), parse_dates=["t0"])
T24 = pd.read_csv(os.path.join(R.STUDY24, "results", "trades24.csv"), parse_dates=["t0"])
a = T[T.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret
b = T24[T24.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret.reindex(a.index)
say(float((a - b).abs().max()) < 1e-12, f"2. “触发就空”和第二十四轮逐笔一致：{len(a)} 笔，最大差 {float((a - b).abs().max()):.1e}")

rng = np.random.default_rng(30); n = 3000
C = np.exp(np.cumsum(rng.normal(0, 0.01, n))) * 100; O = np.concatenate([[C[0]], C[:-1]]) * np.exp(rng.normal(0, 0.002, n))
H = np.maximum(O, C) * np.exp(np.abs(rng.normal(0, 0.004, n))); L = np.minimum(O, C) * np.exp(-np.abs(rng.normal(0, 0.004, n)))
V = rng.lognormal(6, 0.8, n)
mean = lambda x, t, k: np.nan if t < k - 1 else x[t-k+1:t+1].mean()

# 3. EWO + RSI：SMA、MFI 用循环按 Pine 参考手册算，状态逐根递推
hl2, tp = (H + L) / 2, (H + L + C) / 3
ewo = np.array([mean(hl2, t, 5) - mean(hl2, t, 34) for t in range(n)])
mf = np.full(n, np.nan)
for t in range(14, n):
    up = lo = 0.0
    for k in range(t - 13, t + 1):
        ch = tp[k] - tp[k-1]
        up += V[k] * (0.0 if ch <= 0 else tp[k]); lo += V[k] * (0.0 if ch >= 0 else tp[k])
    mf[t] = 100 - 100 / (1 + up / lo)
r14 = S.S.rsi(C, 14); vma = np.array([mean(V, t, 20) for t in range(n)])
alt = np.zeros(n, bool); osz = False; last = 0
for t in range(1, n):
    if r14[t] < 30: osz = True
    vok = V[t] > vma[t] * 0.8
    rb = (r14[t] > 40 and r14[t-1] <= 40 and mf[t] > 30 and ewo[t] > ewo[t-1] and vok and ((t >= 11 and C[t] > H[t-10:t].max()) or osz))
    rs = r14[t] < 60 and r14[t-1] >= 60 and mf[t] < 70 and ewo[t] < ewo[t-1] and vok
    if rb: osz = False
    if rb and last != 1: last = 1
    if rs and last != -1: alt[t] = True; last = -1
w1 = S.ewo_rsi_short(O, H, L, C, V); dm = float(np.nanmax(np.abs(mf - S.mfi(tp, V, 14))))
say((alt == w1).all() and w1.sum() > 5 and dm < 1e-9, f"3. EWO + RSI 开空逐根递推核对：不一致 {(alt != w1).sum()} 根（信号 {w1.sum()} 次）；MFI 和照手册循环算的最大差 {dm:.1e}")

# 4. 实体比 + RSI、dump K 线：逐根按定义判断（ATR 用循环递推）
alt_c = np.array([t >= 25 and C[t-1] > O[t-1] and C[t] < O[t] and 0.9 * (C[t-1] - O[t-1]) <= O[t] - C[t] <= 9 * (C[t-1] - O[t-1])
                  and 60 < r14[t] < 100 and V[t] > (V[t-24:t].max() + V[t-24:t].min()) / 2 * 1.05 for t in range(n)])
tr = np.array([H[0] - L[0]] + [max(H[t] - L[t], abs(H[t] - C[t-1]), abs(L[t] - C[t-1])) for t in range(1, n)])
atr = np.full(n, np.nan); atr[13] = tr[:14].mean()
for t in range(14, n): atr[t] = (tr[t] + 13 * atr[t-1]) / 14
alt_u = np.array([t >= 1 and H[t] - L[t] >= atr[t] * 1.9 and C[t] < C[t-1] for t in range(n)])
c1, u1 = S.body_rsi_sell(O, H, L, C, V), S.dump_candle(H, L, C)
say((alt_c == c1).all() and (alt_u == u1).all() and c1.sum() > 5 and u1.sum() > 5,
    f"4. 实体比 + RSI 卖出、dump K 线逐根核对：不一致 {(alt_c != c1).sum()} / {(alt_u != u1).sum()} 根（信号 {c1.sum()} / {u1.sum()} 次）")

# 5. 协整 Sell：线性回归用 np.polyfit、分位数用 np.percentile、相关系数用 np.corrcoef，逐根算
def ema_loop(x, k):
    out = np.full(len(x), np.nan); p = np.nan
    for t in range(len(x)):
        if np.isnan(p):
            w_ = x[max(0, t - k + 1): t + 1]; p = w_.mean() if (t >= k - 1 and not np.isnan(w_).any()) else np.nan
        else: p = (2 / (k + 1)) * x[t] + (1 - 2 / (k + 1)) * p
        out[t] = p
    return out
def coint_loop(C, method="linear"):
    N = len(C); e14, e60 = ema_loop(C, 14), ema_loop(C, 60)
    lr = lambda x, t: np.nan if t < 99 or np.isnan(x[t-99:t+1]).any() else np.polyval(np.polyfit(np.arange(100), x[t-99:t+1], 1), 99)
    spread = np.array([e14[t] - (lr(e60, t) + lr(e14, t)) for t in range(N)])
    sd = lambda x, t, k: np.nan if t < k - 1 or np.isnan(x[t-k+1:t+1]).any() else x[t-k+1:t+1].std()
    ns = np.array([spread[t] / sd(C, t, 20) for t in range(N)])
    z = np.array([np.nan if t < 99 or np.isnan(ns[t-99:t+1]).any() else (ns[t] - ns[t-99:t+1].mean()) / ns[t-99:t+1].std() for t in range(N)])
    pc = lambda t, q: np.nan if t < 99 or np.isnan(z[t-99:t+1]).any() else np.percentile(z[t-99:t+1], q, method=method)
    cr = np.array([np.nan if t < 29 or np.isnan(e14[t-29:t+1]).any() or np.isnan(e60[t-29:t+1]).any() else np.corrcoef(e14[t-29:t+1], e60[t-29:t+1])[0, 1] for t in range(N)])
    rv = np.array([sd(spread, t, 20) for t in range(N)])
    out = np.zeros(N, bool); last = ""; lb = None
    for t in range(1, N):
        stat = t >= 19 and not np.isnan(rv[t-19:t+1]).any() and rv[t] < rv[t-19:t+1].min() * 1.5
        rawb = stat and z[t] < pc(t, 10) and z[t] - z[t-1] > 0 and cr[t] > 0.7
        raws = stat and z[t] > pc(t, 90) and z[t] - z[t-1] < 0 and cr[t] > 0.7
        gap = lb is None or t - lb >= 10
        if rawb and last != "Buy" and gap: last, lb = "Buy", t
        if raws and last != "Sell" and gap: last, lb = "Sell", t; out[t] = True
    return out
Cz = np.exp(np.cumsum(rng.normal(0, 0.01, 1500))) * 100
z_loop, z_vec = coint_loop(Cz), S.cointegration_sell(Cz)
say((z_loop == z_vec).all() and z_vec.sum() > 0, f"5. 协整 Sell 逐根核对（np.polyfit、np.percentile、np.corrcoef）：1500 根里不一致 {(z_loop != z_vec).sum()} 根（信号 {z_vec.sum()} 次）")

# 6. 两个没定死的写法换一种，268 个事件开仓窗口里的信号变不变：
#    （a）线性插值分位数换成 (n+1)p 的排位；（b）EMA、RMA 从第一个有效值起头
def ema_first(x, k, kind):
    x = np.asarray(x, float); out = np.full(len(x), np.nan); p = np.nan
    for t in range(len(x)):
        if np.isnan(x[t]): out[t] = p; continue
        p = x[t] if np.isnan(p) else ((2 / (k + 1)) * x[t] + (1 - 2 / (k + 1)) * p if kind == "ema" else (x[t] + (k - 1) * p) / k)
        out[t] = p
    return out
orig_q = pd.core.window.rolling.Rolling.quantile
def q_weibull(self, q, interpolation="linear", **kw):
    return self.apply(lambda a: np.percentile(a, q * 100, method="weibull"), raw=True)
orig_ema, orig_rma = S.P.ema, S.P.rma
chg_a = chg_b = 0; tot = 0
for e in ev.itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    base = S.all_signals(w, i0)
    pd.core.window.rolling.Rolling.quantile = q_weibull
    alt_a = S.all_signals(w, i0)
    pd.core.window.rolling.Rolling.quantile = orig_q
    S.P.ema, S.P.rma = (lambda x, k: ema_first(x, k, "ema")), (lambda x, k: ema_first(x, k, "rma"))
    alt_b = S.all_signals(w, i0)
    S.P.ema, S.P.rma = orig_ema, orig_rma
    for k in S.SIGNALS:
        tot += 1
        chg_a += int(not (base[k][i0:i0 + 73] == alt_a[k][i0:i0 + 73]).all())
        chg_b += int(not (base[k][i0:i0 + 73] == alt_b[k][i0:i0 + 73]).all())
say(chg_a == 0 and chg_b == 0, f"6. 写法换一种，268 个事件 × 5 个信号的开仓窗口里信号有变化的：分位数换排位 {chg_a} 个，EMA 换起头 {chg_b} 个（共 {tot} 个）")
print("自检：" + ("全部通过" if ok_all else "有没通过的"))
