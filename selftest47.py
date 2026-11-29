# -*- coding: utf-8 -*-
"""第四十七、四十八轮自检。用法：py selftest47.py
1. 未来函数：把事件窗口截到某一根为止（一分钟数据、持仓量也截到同一时刻），截止之前的信号必须和用完整窗口算的一样。
2. “触发就空”的每一笔和第二十四轮、第二十五轮归档的结果一致。
3. 另一种写法（逐根循环，不用累计和、滚动窗口）重算全部信号，逐根一致。
4. 手工小例子。"""
import os, sys
import numpy as np, pandas as pd
import run47 as R
from run47 import E, R24, M, S
ok_all = True
def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)

EV = {rd: pd.read_csv(R.CFG[rd]["events"], parse_dates=["t0"]) for rd in (47, 48)}
def prep(e):
    h1, m15 = E.hourly(E.load("h1", e.symbol)), E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0)
    return w, w.index.get_loc(e.t0)

# ---------- 1. 未来函数 ----------
rng = np.random.default_rng(47)
bad = n = 0
for rd in (47, 48):
    ev = EV[rd].iloc[rng.choice(len(EV[rd]), 30, replace=False)]
    for e in ev.itertuples():
        w, i0 = prep(e)
        m1 = S.load_m1(e.symbol) if rd == 47 else None
        mm = M.load(e.symbol, e.t0) if rd == 48 else None
        full = S.signals47(w, i0, m1) if rd == 47 else S.signals48(w, M.hourly(mm, w.index), i0)
        for c in (i0 + 1, i0 + 7, i0 + 30, i0 + 71):
            wc = w.iloc[: c + 1]
            tend = wc.index[-1] + pd.Timedelta(minutes=59, seconds=59)
            if rd == 47:
                part = S.signals47(wc, i0, None if m1 is None else m1.loc[:tend])
            else:
                part = S.signals48(wc, M.hourly(mm.loc[:tend], wc.index), i0)
            for k in full:
                n += 1
                bad += int(not np.array_equal(full[k][: c + 1], part[k]))
say("未来函数", bad == 0, "60 个事件 × 4 个截止点 × 各信号 = %d 组，不一致 %d 组" % (n, bad))

# ---------- 2. 触发就空 ----------
for rd, path in ((47, os.path.join(R.STUDY24, "results", "trades24.csv")), (48, os.path.join(R.STUDY25, "results", "trades25.csv"))):
    old = pd.read_csv(path, parse_dates=["t0"]); old = old[old.signal == "S0 触发就空"].set_index(["symbol", "t0", "hold"]).ret
    new = pd.read_csv(os.path.join(R.RES, "trades%d.csv" % rd), parse_dates=["t0"]); new = new[new.signal == "S0 触发就空"].set_index(["symbol", "t0", "hold"]).ret
    j = old.to_frame("a").join(new.to_frame("b"), how="outer")
    d = (j.a - j.b).abs().max()
    say("触发就空和第 %d 轮一致" % (24 if rd == 47 else 25), len(j) == len(old) == len(new) and d < 1e-12, "%d 笔，最大差 %.1e" % (len(j), d))

# ---------- 3. 另一种写法 ----------
def alt47(w, i0, m1):
    N = len(w); O, H, L, C = (w[k].tolist() for k in ("open", "high", "low", "close"))
    V = [0.0 if v != v else v for v in w.volume.tolist()]; TB = [0.0 if v != v else v for v in w.taker_buy_vol.tolist()]
    TP = [(H[i] + L[i] + C[i]) / 3 for i in range(N)]
    out = {k: [False] * N for k in S.SIGNALS47}
    out[S.SIGNALS47[0]][i0] = True
    a = max(0, i0 - 48); j0 = min(range(a, i0 + 1), key=lambda i: (L[i], i))
    for i in range(i0, N):
        sv = sum(V[j0: i + 1])
        if sv > 0 and C[i] < sum(TP[j] * V[j] for j in range(j0, i + 1)) / sv: out[S.SIGNALS47[1]][i] = True
    top, below = -1, False
    for i in range(i0, N):
        if top < 0 or H[i] > H[top]: top, below = i, False
        sv = sum(V[top: i + 1])
        if sv <= 0: continue
        x = sum(TP[j] * V[j] for j in range(top, i + 1)) / sv
        if i - top >= 3 and C[i] < x:
            out[S.SIGNALS47[2]][i] = True
            if below and H[i] >= x: out[S.SIGNALS47[3]][i] = True
            below = True
    d = [2 * TB[i] - V[i] for i in range(N)]; cvd = []; run = 0.0
    for x in d: run += x; cvd.append(run)
    for i in range(i0, N):
        a = max(0, i - 24)
        if i > 0 and H[i] > max(H[a:i]) and cvd[i] < max(cvd[a:i]) and C[i] < O[i]: out[S.SIGNALS47[4]][i] = True
        if i >= 6 and C[i] > C[i - 6] and sum(d[i - 5: i + 1]) < 0: out[S.SIGNALS47[5]][i] = True
        if i >= 48 and V[i - 1] >= max(V[i - 48: i]) and V[i - 1] > 0 and TB[i - 1] / V[i - 1] > 0.5 and C[i] < O[i - 1]: out[S.SIGNALS47[6]][i] = True
    if m1 is not None:
        for i in range(i0, N):
            q = m1.loc[w.index[i]: w.index[i] + pd.Timedelta(minutes=59)]
            if len(q) < 30: continue
            best_s = best_b = cs = cb = 0; last = None
            for t, v, tb in zip(q.index, q.v.tolist(), q.tbv.tolist()):
                if last is not None and t - last != pd.Timedelta(minutes=1): cs = cb = 0
                cs = cs + 1 if (v > 0 and v - tb >= 3 * tb) else 0
                cb = cb + 1 if (v > 0 and tb >= 3 * (v - tb)) else 0
                best_s, best_b, last = max(best_s, cs), max(best_b, cb), t
            if best_s >= 3: out[S.SIGNALS47[7]][i] = True
            if best_b >= 3 and C[i] < O[i]: out[S.SIGNALS47[8]][i] = True
    return out

def alt48(w, mh, i0):
    N = len(w); C, H = w.close.tolist(), w.high.tolist(); oi = mh.oi.ffill(limit=3).tolist()
    out = {k: [False] * N for k in S.SIGNALS48}; out[S.SIGNALS48[0]][i0] = True
    ch = lambda x, i, n: (x[i] / x[i - n] - 1) if i >= n and x[i] == x[i] and x[i - n] == x[i - n] and x[i - n] != 0 else float("nan")
    for i in range(i0, N):
        p4, o4, p1, o1 = ch(C, i, 4), ch(oi, i, 4), ch(C, i, 1), ch(oi, i, 1)
        if p4 >= 0.05 and o4 <= -0.05: out[S.SIGNALS48[1]][i] = True
        if any(ch(C, j, 4) >= 0.05 and ch(oi, j, 4) >= 0.05 for j in range(max(0, i - 4), i)) and p1 <= -0.03 and o1 <= -0.03: out[S.SIGNALS48[2]][i] = True
        if p4 <= -0.05 and o4 >= 0.05: out[S.SIGNALS48[3]][i] = True
        if p4 <= -0.05 and o4 <= -0.05: out[S.SIGNALS48[4]][i] = True
        prev = [x for x in oi[max(0, i - 24): i] if x == x]
        if oi[i] == oi[i] and prev and max(prev) > 0 and oi[i] > max(prev) and H[i] <= 0.95 * max(H[max(0, i - 23): i + 1]): out[S.SIGNALS48[5]][i] = True
    return out

for rd in (47, 48):
    bad = {k: 0 for k in R.CFG[rd]["signals"]}; nsig = {k: 0 for k in bad}
    ev = EV[rd].iloc[rng.choice(len(EV[rd]), 60, replace=False)]
    for e in ev.itertuples():
        w, i0 = prep(e)
        if rd == 47:
            m1 = S.load_m1(e.symbol); a, b = S.signals47(w, i0, m1), alt47(w, i0, m1)
        else:
            mh = M.hourly(M.load(e.symbol, e.t0), w.index); a, b = S.signals48(w, mh, i0), alt48(w, mh, i0)
        for k in bad:
            x, y = np.asarray(a[k])[i0:], np.asarray(b[k])[i0:]
            bad[k] += int((x != y).sum()); nsig[k] += int(x.sum())
    say("第 %d 轮另一种写法" % rd, sum(bad.values()) == 0, "60 个事件，各信号不一致的根数 %s；信号次数 %s" % (list(bad.values()), list(nsig.values())))

# ---------- 4. 手工小例子 ----------
idx = pd.date_range("2026-01-01", periods=60, freq="h")
px = [1.0] * 50 + [2.0, 2.2, 2.1, 2.0, 1.9, 1.5, 1.4, 1.3, 1.2, 1.1]
w = pd.DataFrame({"open": px, "high": [p * 1.01 for p in px], "low": [p * 0.99 for p in px], "close": px, "volume": [100.0] * 60, "taker_buy_vol": [50.0] * 60}, index=idx)
sg = S.signals47(w, 50, None)
# 最高点在第 51 根（2.2×1.01）；从它锚定的 VWAP：第 54 根（离锚点 3 根）时 = (2.2+2.1+2.0+1.9)/4 = 2.05，收盘 1.9 < 2.05 → A2 第一次出现在第 54 根
a2 = int(np.flatnonzero(sg[S.SIGNALS47[2]])[0])
# 暴涨起点锚在第 2 根（前 48 根里最低价并列时取最早的：第 50−48=2 根）。从它起的 VWAP 到第 58 根是 (48×1 + 15.6)/57 = 1.1158（收盘 1.2 在上面），
# 到第 59 根是 (48 + 16.7)/58 = 1.1155，收盘 1.1 在下面 → A1 第一次出现在第 59 根。（第一次写这个例子时把预期写成了“不出现”，是我算错了，程序没有改。）
a1 = np.flatnonzero(sg[S.SIGNALS47[1]])
a1 = int(a1[0]) if len(a1) else -1
say("手工例子·锚定 VWAP", a2 == 54 and a1 == 59, "A2 第一次出现在第 %d 根（应为 54）；A1 第一次出现在第 %d 根（应为 59）" % (a2, a1))
print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
