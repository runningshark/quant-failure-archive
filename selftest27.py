"""第二十七轮 · 自检。"""
import os, sys
import numpy as np, pandas as pd
import run27 as R, signals27 as S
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
T27 = pd.read_csv(os.path.join(HERE, "results", "trades27.csv"), parse_dates=["t0"])
T24 = pd.read_csv(os.path.join(R.STUDY24, "results", "trades24.csv"), parse_dates=["t0"])
a = T27[T27.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret
b = T24[T24.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret.reindex(a.index)
say(float((a - b).abs().max()) < 1e-12, f"2. “触发就空”和第二十四轮逐笔一致：{len(a)} 笔，最大差 {float((a - b).abs().max()):.1e}")
# 3. RSI 背离：另一种写法（Pine 的 valuewhen / barssince 逐根模拟）
rng = np.random.default_rng(7); C = np.cumsum(rng.normal(0, 1, 4000)) + 500; H = C + np.abs(rng.normal(0, 0.5, 4000))
osc = S.S.rsi(C, 14); ph = S.pivot_high(osc, 2, 2)
alt = np.zeros(len(C), bool); hist = []
phm1 = np.concatenate([[False], ph[:-1]])
for t in range(len(C)):
    bs = next((k for k in range(t + 1) if phm1[t - k]), None)
    if ph[t]:
        if len(hist) >= 1:
            po, phh = hist[-1]
            alt[t] = (osc[t - 2] < po) and (bs is not None and 2 <= bs <= 10) and (H[t - 2] > phh)
        hist.append((osc[t - 2], H[t - 2]))
v1 = S.rsi_bear_divergence(H, C)
say((alt == v1).all() and v1.sum() > 20, f"3. RSI 背离和逐根模拟 valuewhen / barssince 的写法比：{len(C)} 根里不一致 {(alt != v1).sum()} 根（信号 {v1.sum()} 次）")
# 4. Top G 和 [NM] 反转 K 线：逐根直接按定义判断
H2 = C + np.abs(rng.normal(0, 0.5, 4000)); L2 = C - np.abs(rng.normal(0, 0.5, 4000))
n1 = S.nm_reversal_short(H2, L2, C)
alt_n1 = np.array([t >= 7 and L2[t] < L2[t-1] and H2[t] > H2[t-1] and C[t] < H2[t] - (H2[t] - L2[t]) / 2 and all(H2[t] > H2[t-k] for k in range(2, 8)) for t in range(len(C))])
g1, g2 = S.top_g(H2, L2, C)
alt_base = np.array([t >= 150 and H2[t] < H2[t-149:t+1].max() and H2[t-1] == H2[t-150:t].max() for t in range(len(C))])
say((n1 == alt_n1).all() and ((g1 | g2) == alt_base).all(), f"4. 反转 K 线、Top G 的共同条件逐根核对：不一致 {(n1 != alt_n1).sum()} / {((g1 | g2) != alt_base).sum()} 根")
print("自检：" + ("全部通过" if ok_all else "有没通过的"))
