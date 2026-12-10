# -*- coding: utf-8 -*-
"""第一百二十四轮 第 19 批：list_19.json 里能翻成规则的 EA。规则见 rules_19.md，全部 25 个的去留见 triage_19.json。"""
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# ---------------- 小工具 ----------------
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def lag(x, k): return sh(np.asarray(x, float), k) if k > 0 else np.asarray(x, float)
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def srv_dow(t):
    """服务器时间星期几，MQL 口径：0 周日 … 6 周六。"""
    return ((np.asarray(t) + SRV) // DAY + 4) % 7          # 1970-01-01 是周四
def srv_tod_min(t): return ((np.asarray(t) + SRV) % DAY) // MIN


def minute_bar(D, B):
    """每分钟属于 B 的第几根。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


def adx_ema(B, n):
    """MT5 iADX 口径：+DM/−DM 取大者，原始 DI = 100×DM/TR，再做 EMA(n)。返回 (adx, +DI, −DI)。"""
    h, l, c = B["h"], B["l"], B["c"]
    up = np.maximum(np.r_[0, np.diff(h)], 0); dn = np.maximum(np.r_[0, -np.diff(l)], 0)
    pdm = np.where(up > dn, up, 0.0); mdm = np.where(dn > up, dn, 0.0)
    pc = sh(c); trr = np.nanmax(np.vstack([h, pc]), axis=0) - np.nanmin(np.vstack([l, pc]), axis=0)
    pr = np.where(trr > 0, 100 * pdm / np.where(trr > 0, trr, 1), 0.0); mr = np.where(trr > 0, 100 * mdm / np.where(trr > 0, trr, 1), 0.0)
    pdi, mdi = ema(pr, n), ema(mr, n)
    dx = np.where(pdi + mdi > 0, 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, 1), 0.0)
    return ema(dx, n), pdi, mdi


@njit(cache=False)
def simg(o, h, l, isb, s, cap, d, e, sl, tp, trm, trail, step, tstart, pcm, first_sl_only):
    """1 分钟逐笔。trm：0 无；1 逐笔 MT5 式（浮盈 > trail+step 且 止损 < 价−(trail+step) → 止损 = 价−trail；step=0 即 MT4 普通移动）；
    2 同 1 但只在新 K 线开盘那一分钟用开盘价做；3 UBS 式（浮盈 ≥ trail+tstart → 新止损 = 价−trail，比旧止损好 step 以上才改）；
    4 只在新 K 线开盘：价−trail−step > 止损 → 止损 = 价−trail（无浮盈条件）。
    pcm ≥ 0：从第 pcm 分钟起价格回到 ≥ 进场价（不亏）就平。返回 (出场分钟, 出场价, 原因)。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if d > 0:
            if isb[m] and m > s:
                px = o[m]
                if trm == 2:
                    if px - e > trail + step and sl < px - (trail + step): sl = px - trail
                elif trm == 4:
                    if px - trail - step > sl: sl = px - trail
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if pcm >= 0 and m >= pcm and h[m] >= e: return m, (o[m] if o[m] >= e else e), 0
            px = h[m]
            if trm == 1:
                if px - e > trail + step and sl < px - (trail + step): sl = px - trail
            elif trm == 3:
                if px - e >= trail + tstart:
                    nw = px - trail
                    if sl <= 0 or nw >= sl + step: sl = nw
        else:
            if isb[m] and m > s:
                px = o[m]
                if trm == 2:
                    if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
                elif trm == 4:
                    if sl <= 0 or px + trail + step < sl: sl = px + trail
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if pcm >= 0 and m >= pcm and l[m] <= e: return m, (o[m] if o[m] <= e else e), 0
            px = l[m]
            if trm == 1:
                if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
            elif trm == 3:
                if e - px >= trail + tstart:
                    nw = px + trail
                    if sl <= 0 or nw <= sl - step: sl = nw
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def isb_of(D, B):
    x = np.zeros(len(D["o"]), np.bool_); x[B["first"]] = True; return x


def run_g(D, B, ent, ex, par, trm, coin, ea, tf, overlap=False, reent=False, life=0, maxpos=0):
    """ent[j]=±1：第 j 根收盘信号，第 j+1 根开盘进。ex[j]=+1/−1：第 j 根收盘平多/平空，下一根开盘平。
    par(j,d,e) → (止损价, 止盈价, trail, step)。reent=True：信号在整根 j+1 内有效，空仓（或未满）就在那一分钟开盘进。
    life>0：持有到第 j+1+life 根开盘平。maxpos>0：同方向最多同时持有几笔（overlap=True 时用）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); isb = isb_of(D, B)
    if isinstance(ex, tuple): exl, exs = ex
    else: exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    out = []; free_at = 0; ends = {1: [], -1: []}
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        a = first[j + 1]; b = first[j + 2] if j + 2 < nb else n; d = int(ent[j])
        arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        capx = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        if life: capx = min(capx, first[j + 1 + life] if j + 1 + life < nb else n)
        s = a
        while s < b:
            if not overlap and s < free_at:
                if not reent: break
                s = free_at
                if s >= b: break
            if maxpos and sum(1 for x in ends[d] if x > s) >= maxpos:
                if not reent: break
                s = min(x for x in ends[d] if x > s)
                continue
            sl, tp, trail, step = par(j, d, o[s])
            if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trail)): break
            cap = min(capx, s + MAXHOLD_MIN, n)
            if cap <= s: break
            m, px, why = simg(o, h, l, isb, s, cap, d, o[s], sl, tp, trm, trail, step, 0.0, -1, False)
            out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
            end = m if why == 0 else m + 1; free_at = end; ends[d].append(end)
            if len(ends[d]) > 50: ends[d] = [x for x in ends[d] if x > s]
            if not reent or end <= s or m >= n - 1: break
            s = end
    return out


def parP(P, slp, tpp, trp=0, stp=0):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, trp * p, stp * p
    return f


# ---------------- 各 EA ----------------
def X20676(D, c):
    """Expotest（mt5 20676，H1）：SAR(0.02,0.2) ≤ 价格 → 买，≥ → 卖；空仓随时进；止损 15、止盈 20 点（源码 150/200 是 5 位）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; s_ = psar(B["h"], B["l"], 0.02, 0.2); cl = B["c"]
    ent = np.where(s_ >= cl, -1, np.where(s_ <= cl, 1, 0)); ent[:5] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 15, 20), 0, c, "mt5_20676_Expotest", "H1", reent=True)


def X17056(D, c):
    """EMA_WMA（mt5 17056，H1）：EMA28(开)/LWMA8(开) 交叉，新 K 线开盘判断；EMA 下穿 LWMA → 平空买，上穿 → 平多卖；止损止盈各 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; e = ema(B["o"], 28); w = lwma(B["o"], 8)
    buy = (e < w) & (lag(e, 1) > lag(w, 1)); sell = (e > w) & (lag(e, 1) < lag(w, 1))
    sig = np.where(buy, 1, np.where(sell, -1, 0)); sig[:30] = 0
    ent = at_open(sig); ex = -ent
    return run_g(D, B, ent, ex, parP(P, 50, 50), 0, c, "mt5_17056_EMA_WMA", "H1")


def X17030(D, c):
    """ADX System（mt5 17030，H1）：ADX 上升且 +DI 从 ADX 下方穿到上方 → 买（−DI 同理卖）；反向形态平仓；止损 100、止盈 15、移动 20 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ax, pdi, mdi = adx_ema(B, 14)
    AP, AC = lag(ax, 1), ax; PP, PC = lag(pdi, 1), pdi; MP, MC = lag(mdi, 1), mdi
    buy = (AP < AC) & (PP < AP) & (PC > AC); sell = (AP < AC) & (MP < AP) & (MC > AC)
    xl = (AP > AC) & (PP > AP) & (PC < AC); xs = (AP > AC) & (MP > AP) & (MC < AC)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    ex = (np.flatnonzero(xl), np.flatnonzero(xs))            # 平多、平空条件可能同时成立，分开给
    return run_g(D, B, ent, ex, parP(P, 100, 15, 20, 0), 1, c, "mt5_17030_ADXSystem", "H1", reent=True)


def X21394(D, c):
    """MostasHaR15 Pivot（mt5 21394，H1）：前一日轴点 13 条线分区，ADX>20、+DI 上升且>−DI、EMA5(收)−EMA8(开) ≥5 点、OsMA 上升 → 买，止盈 = 所在区上沿；卖对称；止损 20、移动 5+5 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Dd = bars(D, DAY, SRV); nb = len(B["t"]); cl = B["c"]
    di = np.searchsorted(Dd["t"], B["t"], "right") - 1 - 1; ok = di >= 0; di = np.clip(di, 0, None)
    yH, yL = Dd["h"][di], Dd["l"][di]
    hr = srv_hour(B["t"]); idx = np.where(hr == 2, np.arange(nb), -1).astype(float)
    last2 = pd.Series(np.where(idx >= 0, idx, np.nan)).ffill().to_numpy()
    ok &= np.isfinite(last2) & (np.arange(nb) - np.nan_to_num(last2, nan=-999) <= 25) & (np.nan_to_num(last2, nan=0) >= 1)
    yC = cl[np.clip(np.nan_to_num(last2, nan=1).astype(int) - 1, 0, None)]
    Pv = (yH + yL + yC) / 3; R1 = 2 * Pv - yL; S1 = 2 * Pv - yH; R2 = Pv + (yH - yL); S2 = Pv - (yH - yL)
    R3 = 2 * Pv + (yH - 2 * yL); S3 = 2 * Pv - (2 * yH - yL)
    M5 = (R2 + R3) / 2; M4 = (R1 + R2) / 2; M3 = (Pv + R1) / 2; M2 = (Pv + S1) / 2; M1 = (S1 + S2) / 2; M0 = (S2 + S3) / 2
    bid = cl; Sup = np.zeros(nb); Res = np.zeros(nb)
    for A, Bq, su, re in ((S3, M0, S3, M0), (M0, S2, M0, S2), (S2, M1, S2, M1), (M1, S1, M1, S1), (S1, M2, S1, M2), (M2, Pv, M2, Pv),
                          (Pv, M3, Pv, M3), (M3, R1, M3, R1), (R1, M4, R1, M4), (M4, R2, M4, R2), (R2, M5, R2, M5), (M5, R3, S3, M0)):
        mk = (bid - A) * (bid - Bq) < 0; Sup[mk] = su[mk]; Res[mk] = re[mk]
    dif1 = bid - Sup; dif2 = Res - bid                                  # 源码 >14 个 5 位点 = 1.4 点
    ax, pdi, mdi = adx_ema(B, 14); mc = ema(cl, 5); mo = ema(B["o"], 8); m_, s_ = macd(cl, 12, 26, 9); osma = m_ - s_
    buy = ok & (dif2 > 1.4 * P) & (ax > 20) & (pdi > lag(pdi, 1)) & (pdi > mdi) & (mc - mo >= 5 * P) & (lag(mc, 1) > lag(mo, 1)) & (osma > lag(osma, 1))
    sell = ok & (dif1 > 1.4 * P) & (ax > 20) & (mdi > lag(mdi, 1)) & (pdi < mdi) & (mo - mc >= 5 * P) & (lag(mo, 1) > lag(mc, 1)) & (osma < lag(osma, 1))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0
    def par(j, d, e):
        p = P[j]
        if d > 0:
            tp = Res[j]
            if tp != 0 and tp <= e: return np.nan, np.nan, np.nan, np.nan
            return e - 20 * p, tp, 5 * p, 5 * p
        tp = Sup[j]
        if tp != 0 and tp >= e: return np.nan, np.nan, np.nan, np.nan
        return e + 20 * p, tp, 5 * p, 5 * p
    return run_g(D, B, ent, np.zeros_like(ent), par, 1, c, "mt5_21394_MostasHaR15Pivot", "H1", reent=True)


def X18609(D, c):
    """N Candles v4（mt5 18609，H1）：连续 3 根同色（最早一根不能是十字）→ 顺势开仓，每方向最多 2 笔；止损止盈各 50；每根新 K 线开盘移动止损 10 点（步长 4）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    bu, be = O < C, O > C
    b3 = (lag(bu, 2) > 0) & ~be & ~(lag(be, 1) > 0); s3 = (lag(be, 2) > 0) & ~bu & ~(lag(bu, 1) > 0)
    ent = np.where(b3, 1, np.where(s3, -1, 0)); ent[:20] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 50, 50, 10, 4), 4, c, "mt5_18609_NCandlesV4", "H1", overlap=True, maxpos=2)


def X20087(D, c):
    """OpenTime 2（mt5 20087）：只在服务器周四；09:30–14:00 空仓就买（止损 30 止盈 90），19:50 平；14:30–19:00 空仓就买（止损 10 止盈 35），23:20 平；移动 30 点（步长 3）。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    isb = np.zeros(n, np.bool_); tod = srv_tod_min(t); dow = srv_dow(t); day = (t + SRV) // DAY
    thu = np.flatnonzero(dow == 4); out = []
    if not len(thu): return out
    dstart = thu[np.r_[True, day[thu][1:] != day[thu][:-1]]]
    for a0 in dstart:
        dd = day[a0]; d_end = np.searchsorted(day, dd + 1)
        for (w0, w1, cl_, slp, tpp) in ((570, 840, 1190, 30, 90), (870, 1140, 1400, 10, 35)):
            s = a0 + np.searchsorted(tod[a0:d_end], w0); we = a0 + np.searchsorted(tod[a0:d_end], w1 + 1)
            capT = a0 + np.searchsorted(tod[a0:d_end], cl_)
            if capT >= d_end: capT = min(d_end, n)
            while s < we and s < capT:
                jh = np.searchsorted(B["t"], t[s], "right") - 2
                if jh < 14 or not np.isfinite(P[jh]): break
                p = P[jh]; e = o[s]
                m, px, why = simg(o, h, l, isb, s, capT, 1, e, e - slp * p, e + tpp * p, 1, 30 * p, 3 * p, 0.0, -1, False)
                out.append(rec(D, "mt5_20087_OpenTime2", c, "H1", int(s), int(m), 1, e, px, why))
                if why == 0: break
                s = m + 1
    return sorted(out, key=lambda r: r["s"])


def X20585(D, c):
    """Doji Arrows（mt5 20585，H1）：前一根实体 <1 点（十字星），刚收盘那根收盘突破十字星高点 → 买、跌破低点 → 卖；每个信号都开；止损 30 止盈 90；每根新 K 线开盘移动 15 点（步长 5）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C, Hh, Ll = B["o"], B["c"], B["h"], B["l"]
    dj = lag(np.abs(O - C), 1) < P
    ent = np.where(dj & (C > lag(Hh, 1)), 1, np.where(dj & (C < lag(Ll, 1)), -1, 0)); ent[:20] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 30, 90, 15, 5), 2, c, "mt5_20585_DojiArrows", "H1", overlap=True)


def X20879(D, c):
    """Previous Candle Breakdown（mt5 20879，图表 H1）：价格突破上一根 H4 高点 +10 点且 SMA10(右移3) > SMA30 → 买（每根 H4 每方向一次，最多 10 笔）；卖对称；止损 50 止盈 150，逐笔移动 15 点（步长 5）。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B1 = bars(D, H); B4 = bars(D, 4 * H)
    P1 = atr(B1, 14) / PTS["H1"]; f = lag(sma(B1["c"], 10), 3); s_ = sma(B1["c"], 30)
    k1 = minute_bar(D, B1); k4 = minute_bar(D, B4); j1 = np.clip(k1 - 1, 0, None); ok1 = k1 >= 35
    Pm = np.where(ok1, P1[j1], np.nan); okb = ok1 & (f[j1] > s_[j1]); oks = ok1 & (f[j1] < s_[j1])
    pk = np.clip(k4 - 1, 0, None); ok4 = k4 >= 1
    lvb = B4["h"][pk] + 10 * Pm; lvs = B4["l"][pk] - 10 * Pm
    trb = ok4 & okb & np.isfinite(lvb) & (h >= lvb); trs = ok4 & oks & np.isfinite(lvs) & (l <= lvs)
    isb = np.zeros(n, np.bool_); out = []; first4 = B4["first"]; nb4 = len(first4)
    for d, tr_, lv in ((1, trb, lvb), (-1, trs, lvs)):
        ends = []; idx = np.flatnonzero(tr_)
        if not len(idx): continue
        kk = k4[idx]; startpos = np.r_[0, np.flatnonzero(np.diff(kk)) + 1]
        for sp in range(len(startpos)):
            seg = idx[startpos[sp]: (startpos[sp + 1] if sp + 1 < len(startpos) else len(idx))]
            for m0 in seg:
                ends = [x for x in ends if x > m0]
                if len(ends) >= 10: continue
                L = lv[m0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0]); p = Pm[m0]
                m, px, why = simg(o, h, l, isb, int(m0), min(int(m0) + MAXHOLD_MIN, n), d, e, e - d * 50 * p, e + d * 150 * p, 1, 15 * p, 5 * p, 0.0, -1, False)
                out.append(rec(D, "mt5_20879_PrevCandleBreakdown", c, "H1", int(m0), int(m), d, e, px, why))
                ends.append(m if why == 0 else m + 1)
                break
    return sorted(out, key=lambda r: r["s"])


def X20824(D, c):
    """Executor Candles（mt5 20824，H1）：默认关掉主周期趋势 → 只有 5 个看涨形态（锤子、看涨吞没、刺透、晨星、十字晨星）买、2 个看跌形态（暮星、十字暮星）卖；空仓随时进；止损止盈 50，逐笔移动 15 点（步长 5）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    o1, c1, h1, l1 = B["o"], B["c"], B["h"], B["l"]
    o2, c2, h2, l2 = lag(o1, 1), lag(c1, 1), lag(h1, 1), lag(l1, 1)
    o3, c3, h3, l3 = lag(o1, 2), lag(c1, 2), lag(h1, 2), lag(l1, 2)
    eq = lambda a, b: np.abs(a - b) < 0.5 * P
    with np.errstate(all="ignore"):
        hammer = ~eq(c1, o1) & (o1 - c1 < 0) & ((h1 - c1) * 100 / (c1 - o1) > 200) & ((o1 - l1) * 100 / (c1 - o1) < 15) & (o2 - c2 > 0)
        bull = ~eq(o2, c2) & (o1 - c1 < 0) & (o2 - c2 > 0) & (c1 >= o2) & (o1 <= c2) & ((c1 - o1) / (o2 - c2) > 1.5)
        pierc = ~eq(h2, l2) & (o1 - c1 < 0) & (o2 - c2 > 0) & ((o2 - c2) / (h2 - l2) > 0.6) & (o1 < l2) & (c1 > c2 + (o2 - c2) / 2)
        mstar = ~eq(o3, c3) & ~eq(h3, l3) & ~eq(h2, l2) & ~eq(h1, l1) & (o3 - c3 > 0) & (c2 - o2 > 0) & (c1 - o1 > 0) & (c2 < c3) & (o1 > c2) & \
            ((np.abs(o3 - c1) + np.abs(o1 - c3)) / (o3 - c3) < 0.1) & ((o3 - c3) / (h3 - l3) > 0.8) & ((c2 - o2) / (h2 - l2) < 0.3) & ((c1 - o1) / (h1 - l1) > 0.8)
        mdoji = ~eq(o3, c3) & (o3 - c3 > 0) & (c2 - o2 == 0) & (c1 - o1 > 0) & (c2 <= c3) & (o1 >= c2) & ((np.abs(o3 - c1) + np.abs(o1 - c3)) / (o3 - c3) < 0.1)
        estar = ~eq(c3, o3) & ~eq(h3, l3) & ~eq(h1, l1) & (o3 - c3 < 0) & (c2 - o2 < 0) & (c1 - o1 < 0) & (c2 > c3) & (o1 < c2) & \
            ((np.abs(o3 - c1) + np.abs(o1 - c3)) / (c3 - o3) < 0.1) & ((c3 - o3) / (h3 - l3) > 0.8) & ((o2 - c2) / (h2 - l2) < 0.3) & ((o1 - c1) / (h1 - l1) > 0.8)
        edoji = ~eq(o3, c3) & (o3 - c3 < 0) & (c2 - o2 == 0) & (c1 - o1 < 0) & (c2 >= c3) & (o1 <= c2) & ((np.abs(o3 - c1) + np.abs(o1 - c3)) / (o3 - c3) < 0.1)
    buy = hammer | bull | pierc | mstar | mdoji; sell = estar | edoji
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 50, 50, 15, 5), 1, c, "mt5_20824_ExecutorCandles", "H1", reent=True)


def X19207(D, c):
    """e-Skoch pending（mt5 19207，H1）：昨天日线高点 < 前天、上一根 H1 高点 < 再上一根 → 在上一根高点 +70 点挂买入止损（只往低处改），止损 10 止盈 60；卖出一侧源码 bug 永不触发。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Dd = bars(D, DAY, SRV)
    first = B["first"]; nb = len(first); isb = np.zeros(n, np.bool_)
    dk = np.searchsorted(Dd["t"], B["t"], "right") - 1
    out = []; pend = np.nan; psl = ptp = 0.0; pos_end = -1
    for k in range(20, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        if pos_end >= a: continue                                   # 有持仓：不挂单（也不会有挂单）
        if dk[k] >= 2 and np.isfinite(P[k - 1]):
            if Dd["h"][dk[k] - 2] > Dd["h"][dk[k] - 1] and B["h"][k - 2] > B["h"][k - 1]:
                pr = B["h"][k - 1] + 70 * P[k - 1]
                if not np.isfinite(pend) or pr < pend:
                    pend = pr; psl = pr - 10 * P[k - 1]; ptp = pr + 60 * P[k - 1]
        if not np.isfinite(pend): continue
        hit = np.flatnonzero(h[a:b] >= pend)
        if not len(hit): continue
        m0 = a + hit[0]; e = max(pend, o[m0])
        m, px, why = simg(o, h, l, isb, m0, min(m0 + MAXHOLD_MIN, n), 1, e, psl, ptp, 0, 0.0, 0.0, 0.0, -1, True)
        out.append(rec(D, "mt5_19207_eSkochPending", c, "H1", int(m0), int(m), 1, e, px, why))
        pend = np.nan; pos_end = m
    return out


def X19498(D, c):
    """Daily BreakPoint（mt5 19498，H1）：上一根阳线实体 5–50 点且包含「前一日开盘 +20 点」、现价高于前一日开盘 20 点以上 → 平多开空（反向）；阴线对称 → 平空开多；止盈 30、无止损，逐笔移动 2 点（步长 2）；同向可叠加。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Dd = bars(D, DAY, SRV); O, C = B["o"], B["c"]; nb = len(O)
    dk = np.searchsorted(Dd["t"], B["t"], "right") - 1; okd = dk >= 1; DO = Dd["o"][np.clip(dk - 1, 0, None)]
    lo, lc, pp = lag(O, 1), lag(C, 1), lag(P, 1)                      # 第 k 根开盘：上一根 k−1，点值取 k−1
    bb = lc > lo; bp = 20 * pp
    bull = okd & bb & (O - DO >= bp) & (lc - lo <= 50 * pp) & (lc - lo >= 5 * pp) & (DO + bp >= lo) & (DO + bp <= lc)
    bear = okd & ~bb & (DO - O >= bp) & (lo - lc <= 50 * pp) & (lo - lc >= 5 * pp) & (DO - bp <= lo) & (DO - bp >= lc)
    sig = np.where(bull, -1, np.where(bear, 1, 0)); sig[:20] = 0
    ent = at_open(sig); ex = at_open(np.where(bull, 1, np.where(bear, -1, 0)))
    return run_g(D, B, ent, ex, parP(P, 0, 30, 2, 2), 1, c, "mt5_19498_DailyBreakPoint", "H1", overlap=True)


def X21774(D, c):
    """Nextbar（mt5 21774，H1）：刚收盘 − 前一根收盘 > 15 点 → 买，< −15 点 → 卖；止损 30 止盈 50，逐笔移动 1 点（步长 5）；持有 2 根后在开盘平。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    ent = np.where(C - lag(C, 1) > 15 * P, 1, np.where(lag(C, 1) - C > 15 * P, -1, 0)); ent[:20] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 30, 50, 1, 5), 1, c, "mt5_21774_Nextbar", "H1", life=2)


def X17066(D, c):
    """Price Rollback（mt5 17066，H1）：服务器周五 00:00 开盘，24 根前开盘价 − 刚收盘价 > 1 点 → 买，反之 > 1 点 → 卖；止损止盈 50，逐笔移动 5 点（步长 5），22:46 平。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    O, C = B["o"], B["c"]; first = B["first"]; nb = len(first); isb = np.zeros(n, np.bool_)
    ks = np.flatnonzero((srv_dow(B["t"]) == 5) & (srv_hour(B["t"]) == 0)); out = []; tod = srv_tod_min(t)
    for k in ks:
        if k < 30 or k >= nb: continue
        j = k - 1; p = P[j]
        if not np.isfinite(p): continue
        opcl = O[k - 24] - C[j]; d = 1 if opcl > p else (-1 if -opcl > p else 0)
        if d == 0: continue
        s = first[k]; e = o[s]
        dend = np.searchsorted(t, (t[s] + SRV) // DAY * DAY - SRV + DAY)
        cap = s + np.searchsorted(tod[s:dend], 22 * 60 + 46)
        cap = min(cap, n)
        if cap <= s: continue
        m, px, why = simg(o, h, l, isb, s, cap, d, e, e - d * 50 * p, e + d * 50 * p, 1, 5 * p, 5 * p, 0.0, -1, False)
        out.append(rec(D, "mt5_17066_PriceRollback", c, "H1", int(s), int(m), d, e, px, why))
    return out


def X17564(D, c):
    """MoneyRain（mt5 17564，H1）：新 K 线空仓时 DeMarker(31) > 0.5 → 买，否则卖；止盈 5、止损 20 点；马丁手数忽略。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; dm = demarker(B, 31)
    ent = np.where(dm > 0.5, 1, np.where(np.isfinite(dm), -1, 0)); ent[:40] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 20, 5), 0, c, "mt5_17564_MoneyRain", "H1")


def X73711(D, c):
    """Universal Breakout Study（mt5 73711，H1）：每个工作日服务器 02:00 取前 48 根 H1（跳过周六日）的高低点，周二至周五挂买入止损/卖出止损（OCO，1110 分钟失效）；止损 0.61×箱高、止盈 1.0×箱高；浮盈 22 点后移动 12 点（步长 1）；持仓 70 分钟后不亏即平。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    isb = np.zeros(n, np.bool_); out = []
    wk = ~np.isin(srv_dow(B["t"]), (0, 6)); widx = np.flatnonzero(wk)
    sd0 = (t[0] + SRV) // DAY + 1; sd1 = (t[-1] + SRV) // DAY
    for sd in range(sd0, sd1 + 1):
        dw = (sd + 4) % 7
        if dw not in (2, 3, 4, 5): continue                           # 周一至周五才有箱，周二至周五才交易
        T0 = sd * DAY - SRV + 2 * H                                    # 服务器 02:00
        ib = np.searchsorted(B["t"], T0)                               # 第一根开盘 ≥ 02:00 的 H1
        q = np.searchsorted(widx, ib) - 1                              # 02:00 前最后一根工作日 H1
        if q < 48 or ib >= len(B["t"]): continue
        sel = widx[q - 47: q + 1]; bh = B["h"][sel].max(); bl = B["l"][sel].min(); sz = bh - bl
        p = P[ib - 1]; s0 = np.searchsorted(t, T0)
        if s0 >= n or not np.isfinite(p) or sz <= 0: continue
        exp_ = np.searchsorted(t, T0 + 1110 * MIN)
        vb = bh >= o[s0]; vs = bl <= o[s0]
        if not (vb or vs): continue
        mb = s0 + np.argmax(h[s0:exp_] >= bh) if vb and (h[s0:exp_] >= bh).any() else n
        ms = s0 + np.argmax(l[s0:exp_] <= bl) if vs and (l[s0:exp_] <= bl).any() else n
        if mb == n and ms == n: continue
        if mb == ms:
            d = 1 if abs(bh - o[mb]) <= abs(o[ms] - bl) else -1
        else:
            d = 1 if mb < ms else -1
        m0 = mb if d > 0 else ms; L = bh if d > 0 else bl
        e = max(L, o[m0]) if d > 0 else min(L, o[m0])
        sl = L - d * 0.61 * sz; tp = L + d * 1.0 * sz
        m, px, why = simg(o, h, l, isb, int(m0), min(int(m0) + MAXHOLD_MIN, n), d, e, sl, tp, 3, 12 * p, 1 * p, 10 * p, int(m0) + 70, True)
        out.append(rec(D, "mt5_73711_UniversalBreakoutStudy", c, "H1", int(m0), int(m), d, e, px, why))
    return out


def X18066(D, c):
    """Morse code（mt5 18066，H1，默认掩码 "0" + 买）：刚收盘那根不是阳线 → 买一笔（每根都开，可叠加）；止损止盈各 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    ent = np.where(~(B["o"] < B["c"]), 1, 0); ent[:20] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 50, 50), 0, c, "mt5_18066_MorseCode", "H1", overlap=True)


def X21147(D, c, size=15.0):
    """Candle shadows v1（mt5 21147，H1）：服务器 6–18 点，每根 H1 前 7 分钟内，本根无上影（最高 ≤ 开盘+1 点）且价格已跌到开盘 −15 点 → 买（反之卖）；每根最多一笔；止损止盈 50、逐笔移动 15（步长 5）；第 3 根起不亏即平，第 5 根开盘强平。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    first = B["first"]; nb = len(first); isb = np.zeros(n, np.bool_); out = []; tod = srv_tod_min(t)
    for k in range(20, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n; p = P[k - 1]
        if not np.isfinite(p): continue
        e7 = a + np.searchsorted(t[a:b], B["t"][k] + 7 * MIN)
        if e7 <= a: continue
        ok = (tod[a:e7] >= 360) & (tod[a:e7] < 1080)
        if not ok.any(): continue
        ob = B["o"][k]; hm = np.maximum.accumulate(h[a:e7]); lm = np.minimum.accumulate(l[a:e7])
        cb = ok & (hm <= ob + p) & (l[a:e7] <= ob - size * p); cs = ok & (lm >= ob - p) & (h[a:e7] >= ob + size * p)
        ib = np.argmax(cb) if cb.any() else 99; is_ = np.argmax(cs) if cs.any() else 99
        if ib == 99 and is_ == 99: continue
        d = 1 if ib < is_ else -1; m0 = a + min(ib, is_)
        L = ob - d * size * p; e = min(L, o[m0]) if d > 0 else max(L, o[m0])
        cap = first[k + 5] if k + 5 < nb else n; pcm = first[k + 3] if k + 3 < nb else n
        m, px, why = simg(o, h, l, isb, int(m0), min(cap, int(m0) + MAXHOLD_MIN), d, e, e - d * 50 * p, e + d * 50 * p, 1, 15 * p, 5 * p, 0.0, int(pcm), False)
        out.append(rec(D, "mt5_21147_CandleShadowsV1", c, "H1", int(m0), int(m), d, e, px, why))
    return out


def X20495(D, c):
    """ChannelEA2（mt5 20495，H1）：服务器 01:00–10:59 共 10 根 H1 的高低点作通道，11:00 在上沿挂买入止损（止损=下沿）、下沿挂卖出止损（止损=上沿），无止盈，两张都可成交；次日 01:00 全平全撤。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); isb = np.zeros(n, np.bool_); out = []
    sd0 = (t[0] + SRV) // DAY + 1; sd1 = (t[-1] + SRV) // DAY
    for sd in range(sd0, sd1 + 1):
        T1 = sd * DAY - SRV + 1 * H; T11 = sd * DAY - SRV + 11 * H; Tn = T1 + DAY
        i0 = np.searchsorted(B["t"], T1); i1 = np.searchsorted(B["t"], T11)
        if i1 - i0 < 2 or i1 >= len(B["t"]) or B["t"][i1] != T11: continue
        mx = B["h"][i0:i1].max(); mn = B["l"][i0:i1].min()
        s0 = B["first"][i1]; cap = min(np.searchsorted(t, Tn), n)
        if cap <= s0: continue
        for d in (1, -1):
            L = mx if d > 0 else mn; slv = mn if d > 0 else mx
            hit = np.flatnonzero(h[s0:cap] >= L) if d > 0 else np.flatnonzero(l[s0:cap] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
            if (d > 0 and slv >= e) or (d < 0 and slv <= e): continue
            m, px, why = simg(o, h, l, isb, int(m0), cap, d, e, slv, 0.0, 0, 0.0, 0.0, 0.0, -1, True)
            out.append(rec(D, "mt5_20495_ChannelEA2", c, "H1", int(m0), int(m), d, e, px, why))
    return sorted(out, key=lambda r: r["s"])


FUNCS = [X20676, X17056, X17030, X21394, X18609, X20087, X20585, X20879, X20824, X19207, X19498, X21774,
         X17066, X17564, X73711, X18066, X21147, X20495]
