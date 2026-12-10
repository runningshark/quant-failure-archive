"""第二十六轮 · 自检。"""
import os, sys
import numpy as np, pandas as pd
import run26 as R, signals26 as S
import events24 as E, run24 as R24
HERE = os.path.dirname(os.path.abspath(__file__)); ok_all = True
def say(ok, text):
    global ok_all; ok_all &= bool(ok); print(("通过 " if ok else "没通过 ") + text, flush=True)
ev = pd.read_csv(os.path.join(R.STUDY24, "data", "events.csv"), parse_dates=["t0"])
# 1. 未来函数：截断数据重算
diff = chk = 0
for e in ev.sample(20, random_state=1).itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    full = S.all_signals(w, i0)
    for j in range(i0, i0 + 73, 4):
        part = S.all_signals(w.iloc[: j + 1], i0, window=j - i0)
        for k in S.SIGNALS:
            chk += 1; diff += int(bool(part[k][j]) != bool(full[k][j]))
say(diff == 0, f"1. 未来函数：20 个事件、{chk} 个（信号, 时刻）截断重算，不一致 {diff} 个")
# 2. “触发就空”和第二十四轮逐笔一致
T26 = pd.read_csv(os.path.join(HERE, "results", "trades26.csv"), parse_dates=["t0"])
T24 = pd.read_csv(os.path.join(R.STUDY24, "results", "trades24.csv"), parse_dates=["t0"])
a = T26[T26.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret
b = T24[T24.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret.reindex(a.index)
say(float((a - b).abs().max()) < 1e-12, f"2. “触发就空”和第二十四轮逐笔一致：{len(a)} 笔，最大差 {float((a - b).abs().max()):.1e}")
# 3. 拐点：和直接比大小的写法对照
rng = np.random.default_rng(3); x = np.round(np.cumsum(rng.normal(0, 1, 3000)), 1)
p1 = S._pivots(x, 5, True)
p2 = [(t, x[t - 5]) for t in range(10, len(x)) if all(x[t - 5] > x[t - 5 + k] for k in range(-5, 6) if k != 0)]
say(p1 == p2, f"3. 拐点：{len(p1)} 个看跌拐点，和直接比大小的写法一致：{p1 == p2}")
# 4. 背离：随机挑一个看跌背离，逐条核对定义
found = None
for e in ev.sample(40, random_state=5).itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    O, H, L, C, V = (w[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    neg, pos = S.divergence_counts(O, H, L, C, V, t_from=i0, t_to=i0 + 73)
    if neg.max() > 0: found = (e, w, O, H, L, C, V, int(np.argmax(neg > 0))); break
e, w, O, H, L, C, V, t = found
rsi = S.S.rsi(C, 14); inds = S._indicators(O, H, L, C, V)
ph = [p for p in S._pivots(C, 5, True) if p[0] <= t][::-1][:10]
cnt = 0
for src in inds:
    hit = False
    if src[t] < src[t - 1] or C[t] < C[t - 1]:
        for pos_x, val in ph:
            ln = t - pos_x + 5
            if ln > 100: break
            if ln > 5 and src[t - 1] < src[t - ln] and C[t - 1] > val:
                line1 = np.linspace(src[t - ln], src[t - 1], ln)[::-1]   # 从 t−1 往回到拐点
                line2 = np.linspace(C[t - ln], C[t - 1], ln)[::-1]
                ys = range(2, ln)
                if all(src[t - y] <= line1[y - 1] + 1e-12 and C[t - y] <= line2[y - 1] + 1e-12 for y in ys):
                    hit = True; break
    cnt += hit
neg_t = S.divergence_counts(O, H, L, C, V, t_from=t, t_to=t + 1)[0][t]
say(cnt == neg_t, f"4. 背离（{e.symbol} {e.t0} 之后第 {t - w.index.get_loc(e.t0)} 小时）：另一种写法数出 {cnt} 个看跌背离，程序 {neg_t} 个")
print("自检：" + ("全部通过" if ok_all else "有没通过的"))
