"""第二十八轮 · 自检。"""
import os, math
import numpy as np, pandas as pd
import run28 as R, signals28 as S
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
T28 = pd.read_csv(os.path.join(HERE, "results", "trades28.csv"), parse_dates=["t0"])
T24 = pd.read_csv(os.path.join(R.STUDY24, "results", "trades24.csv"), parse_dates=["t0"])
a = T28[T28.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret
b = T24[T24.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret.reindex(a.index)
say(float((a - b).abs().max()) < 1e-12, f"2. “触发就空”和第二十四轮逐笔一致：{len(a)} 笔，最大差 {float((a - b).abs().max()):.1e}")
rng = np.random.default_rng(8); n = 3000
C = np.cumsum(rng.normal(0, 1, n)) + 500; O = C + rng.normal(0, 0.6, n)
H = np.maximum(O, C) + np.abs(rng.normal(0, 0.5, n)); L = np.minimum(O, C) - np.abs(rng.normal(0, 0.5, n))
# 3. Top Bottom：逐根按 Pine v4 的 lowest / highest / barssince / crossunder 定义判断
loc = [t >= 2 * 14 - 1 and L[t] < L[t-14:t].min() and L[t] <= L[t-27:t-13].min() for t in range(n)]
loc2 = [t >= 2 * 14 - 1 and H[t] > H[t-14:t].max() and H[t] >= H[t-27:t-13].max() for t in range(n)]
def bs(c, t):
    k = next((k for k in range(t + 1) if c[t - k]), None); return k
alt = np.zeros(n, bool)
for t in range(1, n):
    b0, t0_, b1, t1 = bs(loc, t), bs(loc2, t), bs(loc, t - 1), bs(loc2, t - 1)
    alt[t] = None not in (b0, t0_, b1, t1) and b0 < t0_ and b1 >= t1
k1 = S.top_bottom_sell(H, L)
say((alt == k1).all() and k1.sum() > 20, f"3. Top Bottom SELL 逐根核对：{n} 根里不一致 {(alt != k1).sum()} 根（信号 {k1.sum()} 次）")
# 4. 布林反转：逐根按原代码的条件判断（总体标准差）
up = np.array([np.nan if t < 18 else C[t-18:t+1].mean() + 2 * C[t-18:t+1].std() for t in range(n)])
alt1 = np.array([t >= 19 and H[t-1] > up[t-1] and C[t-1] > O[t-1] and C[t] < up[t] and C[t] < O[t] for t in range(n)])
alt2 = np.array([t >= 20 and H[t-2] > up[t-2] and C[t-2] > O[t-2] and C[t-1] < up[t-1] and C[t-1] < O[t-1] and C[t] < L[t-1] for t in range(n)])
e1, e2 = S.boll_reversal(O, H, L, C)
say((alt1 == e1).all() and (alt2 == e2).all() and e1.sum() > 20 and e2.sum() > 5, f"4. 布林反转 R / 确认逐根核对：不一致 {(alt1 != e1).sum()} / {(alt2 != e2).sum()} 根（信号 {e1.sum()} / {e2.sum()} 次）")
# 5. AlgoAlpha 用到的两个函数：HMA 和"最近秩"分位数
w = lambda x, m: np.array([np.nan if t < m - 1 else (x[t-m+1:t+1] * np.arange(1, m + 1)).sum() / (m * (m + 1) / 2) for t in range(len(x))])
hma_alt = w(2 * w(C, 25) - w(C, 50), 7); hma_s = S.hma(C, 50)
mask = ~np.isnan(hma_alt)
d5a = float(np.nanmax(np.abs(hma_alt - hma_s))); same_nan = (np.isnan(hma_alt) == np.isnan(hma_s)).all()
d5b = 0
for _ in range(500):
    a_ = list(rng.random(rng.integers(1, 52)))
    d5b += int(S.pct_nearest_rank(a_, 90) != np.percentile(a_, 90, method="inverted_cdf"))
say(d5a < 1e-9 and same_nan and d5b == 0, f"5. HMA(50) 和直接按定义算的最大差 {d5a:.1e}；最近秩 90% 分位和 numpy 的 inverted_cdf 比，500 次里不一致 {d5b} 次")
# 6. Fun_Trades Sell 和黄金比例见顶：逐根按定义判断
r = S.S.rsi(C, 14); e50 = S.S.ema(C, 50)
alt6 = np.array([t >= 1 and r[t] > 70 and C[t] < O[t] and C[t] < O[t-1] and C[t] > e50[t] for t in range(n)])
s111 = np.array([np.nan if t < 110 else C[t-110:t+1].mean() for t in range(n)]); s350 = np.array([np.nan if t < 349 else C[t-349:t+1].mean() for t in range(n)])
alt7 = np.array([t >= 350 and 2 * s350[t] < s111[t] and 2 * s350[t-1] >= s111[t-1] for t in range(n)])
f1, p1 = S.funtrades_sell(O, C), S.golden_top(C)
Cp = np.concatenate([np.full(400, 100.0), 100 * np.exp(np.linspace(0, 6, 600))])  # 每根涨 1%：第一次跑时用的每根 0.5%，SMA111 追不上 2 倍 SMA350，没有交叉
p1b = S.golden_top(Cp); alt7b = np.array([t >= 350 and 2 * Cp[t-349:t+1].mean() < Cp[t-110:t+1].mean() and 2 * Cp[t-350:t].mean() >= Cp[t-111:t].mean() for t in range(len(Cp))])
say((alt6 == f1).all() and f1.sum() > 5 and (alt7 == p1).all() and (alt7b == p1b).all() and p1b.sum() == 1,
    f"6. Fun_Trades Sell 逐根核对不一致 {(alt6 != f1).sum()} 根（信号 {f1.sum()} 次）；黄金比例见顶不一致 {(alt7 != p1).sum()} 根，在一段指数上涨里出 {p1b.sum()} 次")
print("自检：" + ("全部通过" if ok_all else "有没通过的"))
