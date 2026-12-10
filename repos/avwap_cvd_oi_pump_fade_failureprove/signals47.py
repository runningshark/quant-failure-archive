# -*- coding: utf-8 -*-
"""第四十七、四十八轮的信号：在“24 小时翻倍”的事件窗口里找开空的时刻。每个信号是一列真假值，和 1 小时 K 线一一对应；
只用到当根收盘为止的数据。开仓、持有、爆仓、资金费都用第二十四轮的代码。"""
import gzip, os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
SIGNALS47 = ["S0 触发就空", "A1 跌破从暴涨起点锚定的 VWAP", "A2 跌破从最高点锚定的 VWAP", "A3 反弹到最高点锚定的 VWAP 被压回",
             "C1 CVD 背离（价格新高、CVD 没新高、收阴）", "C2 价涨而主动卖出占优（6 小时）", "C3 买盘高潮后收阴",
             "F1 一分钟连续卖方失衡（Footprint 近似）", "F2 买方失衡却收阴（Footprint 近似）"]
SIGNALS48 = ["S0 触发就空", "Q1 价涨仓降（4 小时）", "Q2 价涨仓增之后第一次价跌仓降", "Q3 价跌仓增（4 小时）", "Q4 价跌仓降（4 小时）", "Q5 持仓量新高而价格没新高"]


def load_m1(sym):
    p = os.path.join(HERE, "data", "m1", sym + ".csv.gz")
    if not os.path.exists(p):
        return None
    d = pd.read_csv(p)
    if not len(d):
        return None
    t = d.t.astype("int64").to_numpy()
    d.index = pd.to_datetime(np.where(t > 10 ** 14, t // 1000, t), unit="ms")
    d = d[~d.index.duplicated()].sort_index()
    return d[["o", "h", "l", "c", "v", "tbv"]].astype(float)


def minute_features(m1, index):
    """每根 1 小时 K 线里的一分钟特征：run = 最长的“连续卖方失衡分钟数”（卖出量 ≥ 3 倍买入量，且这一分钟有成交）；
    runb = 最长的“连续买方失衡分钟数”（买入量 ≥ 3 倍卖出量）；n = 这一小时有几根一分钟 K 线。"""
    N = len(index)
    run, runb, n = np.zeros(N), np.zeros(N), np.zeros(N)
    if m1 is None:
        return run, runb, n
    q = m1.loc[index[0]: index[-1] + pd.Timedelta(minutes=59)]
    if not len(q):
        return run, runb, n
    k = ((q.index - index[0]) // pd.Timedelta(hours=1)).to_numpy()
    mi = ((q.index - index[0]) // pd.Timedelta(minutes=1)).to_numpy()
    sell = (q.v - q.tbv).to_numpy(); buy = q.tbv.to_numpy()
    imb = (q.v.to_numpy() > 0) & (sell >= 3.0 * buy)
    imbb = (q.v.to_numpy() > 0) & (buy >= 3.0 * sell)
    cur, curb, last_k, last_m = 0, 0, -1, -10
    for j in range(len(q)):
        if k[j] != last_k or mi[j] != last_m + 1:
            cur = curb = 0
        cur = cur + 1 if imb[j] else 0
        curb = curb + 1 if imbb[j] else 0
        if cur > run[k[j]]:
            run[k[j]] = cur
        if curb > runb[k[j]]:
            runb[k[j]] = curb
        n[k[j]] += 1
        last_k, last_m = k[j], mi[j]
    return run, runb, n


def _prev_max(x, n):
    """out[i] = x[i-n..i-1] 的最大值（不含当根）；不足 n 根时用已有的。"""
    return pd.Series(x).shift(1).rolling(n, min_periods=1).max().to_numpy()


def signals47(w, i0, m1=None):
    N = len(w)
    O, H, L, C = (w[k].to_numpy() for k in ("open", "high", "low", "close"))
    V = np.nan_to_num(w.volume.to_numpy())
    TB = np.nan_to_num(w.taker_buy_vol.to_numpy())
    TP = (H + L + C) / 3.0
    out = {}
    s0 = np.zeros(N, bool); s0[i0] = True
    out[SIGNALS47[0]] = s0
    # A1：锚在触发前 48 根（含触发那根）里最低价的那一根
    a = max(0, i0 - 48)
    j0 = a + int(np.argmin(L[a: i0 + 1]))
    pv, vv = np.cumsum((TP * V)[j0:]), np.cumsum(V[j0:])
    av = np.full(N, np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        av[j0:] = np.where(vv > 0, pv / vv, np.nan)
    out[SIGNALS47[1]] = (C < av) & (np.arange(N) >= i0)
    # A2、A3：锚在触发以来最高价的那一根，创新高就重新锚
    a2, a3 = np.zeros(N, bool), np.zeros(N, bool)
    top, spv, sv, below = -1, 0.0, 0.0, False
    for i in range(i0, N):
        if top < 0 or H[i] > H[top]:
            top, spv, sv, below = i, 0.0, 0.0, False
        spv += TP[i] * V[i]; sv += V[i]
        if sv <= 0:
            continue
        x = spv / sv
        if i - top >= 3 and C[i] < x:
            a2[i] = True
            if below and H[i] >= x:
                a3[i] = True
            below = True
    out[SIGNALS47[2]], out[SIGNALS47[3]] = a2, a3
    # CVD
    delta = 2 * TB - V
    cvd = np.cumsum(delta)
    ph, pc = _prev_max(H, 24), _prev_max(cvd, 24)
    ge = np.arange(N) >= i0
    out[SIGNALS47[4]] = ge & (H > ph) & (cvd < pc) & (C < O)
    d6 = pd.Series(delta).rolling(6, min_periods=6).sum().to_numpy()
    c6 = np.concatenate([np.full(6, np.nan), C[:-6]])
    out[SIGNALS47[5]] = ge & (C > c6) & (d6 < 0)
    vmax = pd.Series(V).rolling(48, min_periods=48).max().to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        share = np.where(V > 0, TB / V, np.nan)
    clim = (V >= vmax) & (share > 0.5)
    c3 = np.zeros(N, bool)
    c3[1:] = clim[:-1] & (C[1:] < O[:-1])
    out[SIGNALS47[6]] = ge & c3
    # Footprint 近似（一分钟）
    run, runb, n1 = minute_features(m1, w.index)
    out[SIGNALS47[7]] = ge & (run >= 3) & (n1 >= 30)
    with np.errstate(divide="ignore", invalid="ignore"):
        pos = np.where(H > L, (C - L) / (H - L), 0.5)
    out[SIGNALS47[8]] = ge & (runb >= 3) & (n1 >= 30) & (C < O)
    return out


def signals48(w, mh, i0):
    N = len(w)
    C, H = w.close.to_numpy(), w.high.to_numpy()
    oi = mh.oi.ffill(limit=3).to_numpy()
    ge = np.arange(N) >= i0
    def chg(x, n):
        p = np.concatenate([np.full(n, np.nan), x[:-n]])
        with np.errstate(divide="ignore", invalid="ignore"):
            return x / p - 1
    p4, o4, p1, o1 = chg(C, 4), chg(oi, 4), chg(C, 1), chg(oi, 1)
    s0 = np.zeros(N, bool); s0[i0] = True
    q1 = ge & (p4 >= 0.05) & (o4 <= -0.05)
    upup = (p4 >= 0.05) & (o4 >= 0.05)
    seen = pd.Series(upup).shift(1).rolling(4, min_periods=1).max().fillna(0).to_numpy() > 0
    q2 = ge & seen & (p1 <= -0.03) & (o1 <= -0.03)
    q3 = ge & (p4 <= -0.05) & (o4 >= 0.05)
    q4 = ge & (p4 <= -0.05) & (o4 <= -0.05)
    po = _prev_max(np.where(np.isfinite(oi), oi, -np.inf), 24)
    hh = pd.Series(H).rolling(24, min_periods=1).max().to_numpy()
    q5 = ge & np.isfinite(oi) & (oi > po) & np.isfinite(po) & (po > 0) & (H <= 0.95 * hh)
    return dict(zip(SIGNALS48, [s0, q1, q2, q3, q4, q5]))
