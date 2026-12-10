"""第二十五轮 · 自检。"""
import os, sys
import numpy as np, pandas as pd
import run25 as R, events24 as E, run24 as R24, metrics25 as M
HERE = os.path.dirname(os.path.abspath(__file__)); ok_all = True
def say(ok, text):
    global ok_all; ok_all &= bool(ok); print(("通过 " if ok else "没通过 ") + text, flush=True)
ev = pd.read_csv(os.path.join(HERE, "data", "events25.csv"), parse_dates=["t0"])
# 1. metrics 对齐：每根 1 小时 K 线用的是 HH:55 那个快照（直接读原始文件核对）
bad = n = 0
for e in ev.sample(20, random_state=2).itertuples():
    m = M.load(e.symbol, e.t0); idx = pd.date_range(e.t0 - pd.Timedelta(hours=24), e.t0 + pd.Timedelta(hours=144), freq="h")
    h = M.hourly(m, idx)
    for t in idx[::7]:
        raw = m.loc[t: t + pd.Timedelta(minutes=55)]
        want = raw.oi.iloc[-1] if len(raw) else np.nan
        n += 1; bad += int(not ((np.isnan(want) and np.isnan(h.oi[t])) or want == h.oi[t]))
        if len(raw) and raw.index[-1] > t + pd.Timedelta(minutes=55): bad += 1
say(bad == 0, f"1. metrics 对齐：{n} 个（事件, 小时）里用到的持仓量和原始文件里 HH:55 以前最后一个快照不一致的 {bad} 个")
# 2. 未来函数：截断 K 线和 metrics 重算信号
diff = chk = 0
for e in ev.sample(25, random_state=1).itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    mh = M.hourly(M.load(e.symbol, e.t0), w.index)
    full = R.signals(w, mh, i0)
    for j in range(i0, i0 + 73, 3):
        part = R.signals(w.iloc[: j + 1], mh.iloc[: j + 1], i0)
        for k in R.SIGNALS:
            chk += 1; diff += int(part[k][j] != full[k][j])
say(diff == 0, f"2. 未来函数：25 个事件、{chk} 个（信号, 时刻）截断重算，不一致 {diff} 个")
# 3. 和第二十四轮的“触发就空”对得上（同一批事件、同一个交易函数）
T25 = pd.read_csv(os.path.join(HERE, "results", "trades25.csv"), parse_dates=["t0"])
T24 = pd.read_csv(os.path.join(R.STUDY24, "results", "trades24.csv"), parse_dates=["t0"])
a = T25[T25.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret
b = T24[T24.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret.reindex(a.index)
say(float((a - b).abs().max()) < 1e-12, f"3. “触发就空”和第二十四轮逐笔一致：{len(a)} 笔，最大差 {float((a - b).abs().max()):.1e}")
# 4. 一个信号手算：O1 的第一次信号
e = ev.iloc[100]
h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
raw = M.load(e.symbol, e.t0)
first = None
for j in range(i0, i0 + 73):
    t = w.index[j]
    cur = raw.loc[t: t + pd.Timedelta(minutes=55)].oi; prv = raw.loc[t - pd.Timedelta(hours=1): t - pd.Timedelta(minutes=5)].oi
    if len(cur) and len(prv) and cur.iloc[-1] / prv.iloc[-1] - 1 <= -0.10: first = j - i0; break
row = T25[(T25.symbol == e.symbol) & (T25.t0 == e.t0) & (T25.signal == "O1 持仓量一小时降 ≥ 10%") & (T25.hold == 24)].iloc[0]
prog = int(row.delay) if row.traded else None
say(first == prog, f"4. O1 手算（{e.symbol} {e.t0}）：第一次信号在触发后 {first} 小时，程序 {prog}")
print("自检：" + ("全部通过" if ok_all else "有没通过的"))
