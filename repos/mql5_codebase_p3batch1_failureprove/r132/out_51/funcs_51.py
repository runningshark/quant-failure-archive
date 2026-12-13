# -*- coding: utf-8 -*-
"""第 51 批：list_51.json 里能翻成规则的 EA。规则见 rules_51.md，全部 25 个的去留见 triage_51.json。
本批的自定义指标都翻在这里：Digital_MACD（2159，65/64 抽头 FIR + XMA 信号线）、TrendEnvelopes（1424）、
MAMA_Optim（1203，环形缓冲照源码）。其余是终端自带指标（MACD/OsMA/Bands/MA/RSI/CCI/AO/TEMA）。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效
import smooth as SM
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


def srv_hm(t):
    """服务器时间（UTC+2）一天里的分钟数。"""
    return ((np.asarray(t) + SRV) // MIN) % 1440


def srv_dow(t):
    """服务器时间星期几，0=周日 … 6=周六（1970-01-01 是周四）。"""
    return (((np.asarray(t) + SRV) // DAY) + 4) % 7


def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def nz(x): return np.nan_to_num(x, nan=0.0)


def bar_of_minute(D, B):
    """每一分钟属于第几根 K 线。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


def recs(D, ea, coin, tf, arr, fin=TAKER):
    """numba 引擎输出 (s, m, d, e, px, why) 数组 → 交易记录。"""
    out = []
    for s, m, d, e, px, why in arr:
        out.append(rec(D, ea, coin, tf, int(s), int(m), int(d), float(e), float(px), int(why), fin=fin))
    return out


@njit(cache=False)
def sim_mgmt(o, h, l, s, cap, d, e, sl, tp, be_at, be_lock, tr_start, tr_dist, tr_step, skip_first):
    """逐分钟管理：先止损、再止盈，然后按本分钟最高/最低价更新保本和移动止损。
    保本：浮盈 ≥ be_at 且止损还没到 开仓价+be_lock → 移到 开仓价+be_lock（be_at≤0 关闭）。
    移动：浮盈 > tr_start 时 新止损 = 极值 − tr_dist，比原止损好 tr_step 以上才移（tr_dist≤0 关闭）。
    skip_first：挂单成交那一分钟只认止损、不更新。返回 (出场分钟, 价, 原因 0/1/2)。"""
    for m in range(s, cap):
        first = skip_first and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl or first else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if not first:
                if be_at > 0 and h[m] - e >= be_at and sl < e + be_lock: sl = e + be_lock
                if tr_dist > 0 and h[m] - e > tr_start:
                    nw = h[m] - tr_dist
                    if nw > sl + tr_step: sl = nw
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl or first else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if not first:
                if be_at > 0 and e - l[m] >= be_at and (sl <= 0 or sl > e - be_lock): sl = e - be_lock
                if tr_dist > 0 and e - l[m] > tr_start:
                    nw = l[m] + tr_dist
                    if sl <= 0 or nw < sl - tr_step: sl = nw
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_book_mg(D, B, ent, ex, P, slp, tpp, be_at, be_lock, tr_start, tr_dist, tr_step, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """同 eng.run_book（单仓），出场用 sim_mgmt；所有距离都是点数，乘信号那根的 P[j]。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        p = P[j]
        if not np.isfinite(p) or p <= 0: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o)); e = o[s]
        m, px, why = sim_mgmt(o, h, l, s, cap, d, e, e - d * slp * p, (e + d * tpp * p) if tpp else 0.0,
                              be_at * p, be_lock * p, tr_start * p, tr_dist * p, tr_step * p, False)
        out.append(rec(D, ea, coin, tf, s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


@njit(cache=False)
def bar_engine(o, h, l, first, entB, exLB, exSB, exAllB, slD, tpD, pcD, trD, trstep, trmode, reent, maxhold):
    """在第 b 根开盘那一分钟依次：持仓时检查平仓（exAll / 平多 exLB / 平空 exSB / 浮盈超过 pc / 持有超时），
    不平则按 trmode 在开盘价上移动止损（1：止损 = 开盘价 −d·tr，只往有利方向、改善 ≥ trstep 才移）；
    空仓且 entB[b]≠0 就在开盘价进场（reent=False 时这一根刚平过仓就不进）；然后逐分钟查止损止盈（先止损）。
    slD/tpD/pcD/trD 是第 b 根进场时用的价格距离（0 = 不设）。"""
    n = len(o); nb = len(first); res = np.zeros((nb + 5, 6)); k = 0
    pos = False; d = 0; e = 0.0; sl = 0.0; tp = 0.0; pc = 0.0; trd = 0.0; s = 0
    for b in range(1, nb):
        f = first[b]; nx = first[b + 1] if b + 1 < nb else n
        exited = False
        if pos:
            cl = exAllB[b] or (d > 0 and exLB[b]) or (d < 0 and exSB[b]) or (pc > 0 and d * (o[f] - e) > pc) or (f - s >= maxhold)
            if cl:
                res[k, 0] = s; res[k, 1] = f; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[f]; res[k, 5] = 0; k += 1
                pos = False; exited = True
            elif trmode == 1 and trd > 0:
                nw = o[f] - d * trd
                if d > 0 and nw > sl + trstep: sl = nw
                if d < 0 and (sl <= 0 or nw < sl - trstep): sl = nw
        if (not pos) and entB[b] != 0 and (reent or not exited) and not exAllB[b]:
            d = entB[b]; e = o[f]; s = f; pos = True
            sl = (e - d * slD[b]) if slD[b] > 0 else 0.0; tp = (e + d * tpD[b]) if tpD[b] > 0 else 0.0
            pc = pcD[b]; trd = trD[b]
        if pos:
            for m in range(f, nx):
                hit = 0; px = 0.0
                if d > 0:
                    if sl > 0 and l[m] <= sl: hit = 1; px = sl if o[m] > sl else o[m]
                    elif tp > 0 and h[m] >= tp: hit = 2; px = tp if o[m] < tp else o[m]
                else:
                    if sl > 0 and h[m] >= sl: hit = 1; px = sl if o[m] < sl else o[m]
                    elif tp > 0 and l[m] <= tp: hit = 2; px = tp if o[m] > tp else o[m]
                if hit:
                    res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = hit; k += 1
                    pos = False; break
    if pos:
        res[k, 0] = s; res[k, 1] = n - 1; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[n - 1]; res[k, 5] = 0; k += 1
    return res[:k]


def macd_mt(x, f, s, g):
    """MT4/MT5 iMACD：主线 = EMA(f) − EMA(s)，信号线 = SMA(主线, g)。"""
    m = ema(x, f) - ema(x, s); return m, sma(m, g)


def ao_color(B):
    """MT5 内置 iAO：AO = SMA5(中价) − SMA34(中价)；颜色缓冲 1：AO[i] ≥ AO[i−1] → 0（绿），否则 1（红）。（同第 35 批）"""
    mp = (B["h"] + B["l"]) / 2; a = sma(mp, 5) - sma(mp, 34)
    with np.errstate(invalid="ignore"):
        col = np.where(a >= sh(a), 0.0, 1.0)
    col[~np.isfinite(sh(a))] = np.nan
    return a, col


def P_of(B, tf):
    return atr(B, 14) / PTS[tf]


def last_closed_idx(tb, span, T):
    """周期 span 的 K 线开盘时间 tb；时刻 T 时最后一根已收盘 K 线的下标（没有为 −1）。"""
    return np.searchsorted(tb + span, T, "right") - 1
DM_FAST = np.array([0.214984061, 0.2065763732, 0.190372889, 0.1675422436, 0.139705315, 0.1087951881, 0.0768869405, 0.0460244906, 0.0180517395, -0.0055294579, -0.0236660212, -0.0358140055, -0.041949776, -0.042533145, -0.0384279507, -0.0307917433, -0.0209443384, -0.0102335925, 9.32767e-05, 0.0089950015, 0.0157131144, 0.0198149331, 0.0211989019, 0.0200639819, 0.0168532934, 0.0121825067, 0.0067474241, 0.0012444305, -0.0037087682, -0.0076300416, -0.0102110543, -0.0113306266, -0.0110462105, -0.0095662166, -0.0072080453, -0.0043494435, -0.001377197, 0.0013575268, 0.0035760416, 0.0050946166, 0.0058339574, 0.0058160431, 0.0051486631, 0.0039984014, 0.002561938, 0.0010531475, -0.0003481453, -0.0014937154, -0.0022905986, -0.0027000514, -0.002735908, -0.0024543322, -0.0019409837, -0.0012957482, -0.0006179734, 5.7542e-06, 0.0005111297, 0.0008605279, 0.0010441921, 0.0010775684, 0.0009966494, 0.00085373, 0.0007142855, 0.0006599146, -0.0008151017])
DM_SLOW = np.array([0.0825641231, 0.082278308, 0.0814249974, 0.0800166909, 0.0780735197, 0.0756232268, 0.072700974, 0.0693478349, 0.0656105823, 0.0615409157, 0.057193954, 0.0526285643, 0.0479025123, 0.0430785482, 0.038215288, 0.0333706133, 0.028602116, 0.0239614376, 0.0194972056, 0.0152532583, 0.0112682658, 0.0075745482, 0.0041980052, 0.0011588603, -0.0015292889, -0.0038593393, -0.0058303888, -0.0074473108, -0.0087203043, -0.0096645874, -0.0102995666, -0.0106483424, -0.0107374524, -0.0105952115, -0.0102516944, -0.0097377645, -0.0090838346, -0.0083237046, -0.0074804382, -0.0065902734, -0.0056742995, -0.0047554314, -0.0038574209, -0.0029983549, -0.0021924972, -0.0014513858, -0.0007848072, -0.0001995891, 0.0003009728, 0.0007162164, 0.0010478905, 0.0012994016, 0.0014755433, 0.0015824007, 0.0016272598, 0.0016185271, 0.0015648336, 0.0014747659, 0.0013569946, 0.0012193896, 0.0010695971, 0.0009140878, 0.000759154, 0.0016019033])


# =====================================================================================
# 指标：Digital_MACD（mt5 2159_digital_macd.mq5）
# =====================================================================================
def digital_macd(c, sig_len=5):
    """DMACD = Σ 快系数·C[bar−k]（k=0..64）− Σ 慢系数·C[bar−k]（k=0..63），从 bar=66 起算（min_rates_1=66）；
    源码再除以 _Point，只是缩放，不影响转折判断，这里不除。信号线 = XMA(SMA,5)，begin=66（EA 的 MACDtwist 模式不用信号线）。"""
    n = len(c); fa = np.full(n, np.nan); sl = np.full(n, np.nan)
    if n > 66:
        cf = np.convolve(c, DM_FAST, mode="full")[:n]; cs = np.convolve(c, DM_SLOW, mode="full")[:n]
        fa[66:] = cf[66:]; sl[66:] = cs[66:]
    dm = fa - sl
    sg = SM.xma(0, dm, sig_len, 100, begin=66) if n > 80 else np.full(n, np.nan)
    return dm, sg


# =====================================================================================
# 指标：TrendEnvelopes（mt5 1424_trendenvelopes.mq5）
# =====================================================================================
@njit(cache=False)
def _trend_env(c, ma, at, dev, sens, i0):
    n = len(c); up = np.full(n, np.nan); dn = np.full(n, np.nan); us = np.full(n, np.nan); ds = np.full(n, np.nan)
    tr = np.zeros(n)
    psmax = 0.0; psmin = 999999999.9; ptr = 0
    for i in range(i0, n):
        smax = (1 + dev / 100) * ma[i]; smin = (1 - dev / 100) * ma[i]
        t = ptr
        if c[i] > psmax: t = 1
        if c[i] < psmin: t = -1
        if t > 0:
            if smin < psmin: smin = psmin
            up[i] = smin
            if ptr < 0: us[i] = smin - sens * at[i]
        else:
            if smax > psmax: smax = psmax
            dn[i] = smax
            if ptr > 0: ds[i] = smax + sens * at[i]
        tr[i] = t
        psmax = smax; psmin = smin; ptr = t
    return up, dn, us, ds, tr


def trend_envelopes(B, ma_period=14, dev=0.2, atr_period=15, sens=0.5):
    """EMA14(收盘) 的 ±0.2% 包络 + 趋势锁定（上升时下轨只升不降、下降时上轨只降不升）；
    趋势翻转那根出信号点：向上 = 下轨 − 0.5·ATR15，向下 = 上轨 + 0.5·ATR15。源码 Deviation 先 max 再 min 的写法等于直接用输入 0.2。
    从时间下标 min_rates_total = max(15,14)+1 = 16 开始；第一根计算时 prev_smin=999999999.9 的初始化照搬（开头会有一次假信号）。"""
    ma = ema(B["c"], ma_period); at = atr(B, atr_period)
    return _trend_env(B["c"], nz(ma), nz(at), dev, sens, max(atr_period, ma_period) + 1)


# =====================================================================================
# 指标：MAMA_Optim（mt5 1203_mama_optim.mq5）
# =====================================================================================
@njit(cache=False)
def _cv(co, a1, a2):
    return (0.0962 * a1[co[0]] + 0.5769 * a1[co[2]] - 0.5769 * a1[co[4]] - 0.0962 * a1[co[6]]) * (0.075 * a2[co[1]] + 0.54)


@njit(cache=False)
def mama_optim(p, fast=0.5, slow=0.05):
    """逐行照源码：7 格环形缓冲，Count[k] = k 根以前那一格（初值全 0，第一根算完才开始轮换，静态 count 初值 1）。
    jI、jQ 的周期因子用的是 I1、Q1 自己（源码如此）。first = StartBar = 8；MAMA[7] = FAMA[7] = price[7]。"""
    n = len(p); MA = np.full(n, np.nan); FA = np.full(n, np.nan)
    smooth = np.zeros(7); det = np.zeros(7); Q1 = np.zeros(7); I1 = np.zeros(7); I2 = np.zeros(7); Q2 = np.zeros(7)
    jI = np.zeros(7); jQ = np.zeros(7); Re = np.zeros(7); Im = np.zeros(7); per = np.zeros(7); ph = np.zeros(7)
    co = np.zeros(7, np.int64); cnt = 1
    if n < 9: return MA, FA
    MA[7] = p[7]; FA[7] = p[7]
    for bar in range(8, n):
        b0 = co[0]; b1 = co[1]; b3 = co[3]
        smooth[b0] = (4 * p[bar] + 3 * p[bar - 1] + 2 * p[bar - 2] + p[bar - 3]) / 10.0
        det[b0] = _cv(co, smooth, per)
        Q1[b0] = _cv(co, det, per)
        I1[b0] = det[b3]
        jI[b0] = _cv(co, I1, I1)
        jQ[b0] = _cv(co, Q1, Q1)
        I2[b0] = I1[b0] - jQ[b0]
        Q2[b0] = Q1[b0] + jI[b0]
        I2[b0] = 0.2 * I2[co[0]] + 0.8 * I2[co[1]]
        Q2[b0] = 0.2 * Q2[co[0]] + 0.8 * Q2[co[1]]
        Re[b0] = I2[b0] * I2[b1] + Q2[b0] * Q2[b1]
        Im[b0] = I2[b0] * Q2[b1] - Q2[b0] * I2[b1]
        Re[b0] = 0.2 * Re[co[0]] + 0.8 * Re[co[1]]
        Im[b0] = 0.2 * Im[co[0]] + 0.8 * Im[co[1]]
        if Im[b0] != 0 and Re[b0] != 0:
            r = np.arctan(Im[b0] / Re[b0])
            per[b0] = 6.285714 / r if r != 0 else 6.285714
        else:
            per[b0] = 6.285714
        if per[b0] > 1.50 * per[b1]: per[b0] = 1.50 * per[b1]
        if per[b0] < 0.67 * per[b1]: per[b0] = 0.67 * per[b1]
        if per[b0] < 6.00: per[b0] = 6.00
        if per[b0] > 50.0: per[b0] = 50.0
        per[b0] = 0.2 * per[b0] + 0.8 * per[b1]
        if I1[b0] != 0: ph[b0] = 57.27272987 * np.arctan(Q1[b0] / I1[b0])
        else: ph[b0] = 57.27272987
        dph = ph[b1] - ph[b0]
        if dph < 1: dph = 1.0
        al = fast / dph
        if al < slow: al = slow
        MA[bar] = al * p[bar] + (1.0 - al) * MA[bar - 1]
        FA[bar] = 0.5 * al * MA[bar] + (1.0 - 0.5 * al) * FA[bar - 1]
        if bar < n - 1:
            cnt -= 1
            if cnt < 0: cnt = 6
            for i in range(7):
                v = i + cnt
                if v > 6: v -= 7
                co[i] = v
    return MA, FA


# =====================================================================================
# EA 函数
# =====================================================================================
@njit(cache=False)
def _straddle(o, h, l, c, hr, mi, Pm, maxhold):
    """8366 Straddle&Trail：逐分钟模拟两张止损挂单。"""
    n = len(o); res = np.zeros((n // 60 + 10, 6)); k = 0
    state = 0; bl = 0.0; sll = 0.0; m = 0
    while m < n:
        p = Pm[m]
        if not (p > 0):
            m += 1; continue
        if state == 0:
            if hr[m] == 12 and mi[m] <= 30:       # IsTimeToPlaceEntries：12:00–12:30 服务器时间
                bl = o[m] + 30 * p; sll = o[m] - 30 * p; state = 1
            else:
                m += 1; continue
        else:
            frz = hr[m] == 12 and mi[m] >= 28 and mi[m] <= 30    # IsItEventTime：12:28–12:30 不调整
            if not frz:
                bl = o[m] + 30 * p; sll = o[m] - 30 * p
        hb = h[m] >= bl; hs = l[m] <= sll
        if hb or hs:
            d = 1
            if hb and hs:
                d = -1 if c[m] >= o[m] else 1      # 同一分钟两边都碰：按 开→低→高→收（收阳）或 开→高→低→收 的先后
            elif hs:
                d = -1
            lv = bl if d > 0 else sll
            e = max(lv, o[m]) if d > 0 else min(lv, o[m])
            cap = min(m + maxhold, n)
            mx, px, why = sim_mgmt(o, h, l, m, cap, d, e, lv - d * 30 * p, lv + d * 60 * p, 5 * p, 1 * p, 15 * p, 15 * p, 0.0, True)
            res[k, 0] = m; res[k, 1] = mx; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = why; k += 1
            state = 0; m = mx + 1
            continue
        m += 1
    return res[:k]


def X8366(D, c):   # Straddle&Trail
    B = bars(D, H); P = P_of(B, "H1"); bi = bar_of_minute(D, B)
    Pm = np.where(bi >= 1, P[np.maximum(bi - 1, 0)], np.nan)
    hm = srv_hm(D["t"])
    arr = _straddle(D["o"], D["h"], D["l"], D["c"], hm // 60, hm % 60, nz(Pm), MAXHOLD_MIN)
    return recs(D, "mt4_8366_StraddleTrail", c, "H1", arr)


def X7636(D, c):   # BollTrade
    B = bars(D, H); P = P_of(B, "H1")
    _, up, dn = bands(B["o"], 4, 2.0)
    with np.errstate(invalid="ignore"):
        ent = np.where(B["c"] < dn - 3 * P, 1, np.where(B["c"] > up + 3 * P, -1, 0))
    ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 20, 3, 0), 0, c, "mt4_7636_BollTrade", "H1")


def X7708(D, c):   # Currencyprofits_01.1
    B = bars(D, H); P = P_of(B, "H1"); C = B["c"]
    e6 = sh(ema(C, 6)); s12 = sh(sma(C, 12)); lo6 = sh(rmin(B["l"], 6)); hi6 = sh(rmax(B["h"], 6))
    with np.errstate(invalid="ignore"):
        ent = np.where((e6 > s12) & (C <= lo6), 1, np.where((e6 < s12) & (C >= hi6), -1, 0))
        ex = np.where(C >= hi6, 1, np.where(C <= lo6, -1, 0))
    ent[:20] = 0
    return run_book(D, B, ent, ex, stopsP(P, 50, 0, 0), 0, c, "mt4_7708_Currencyprofits", "H1")


def X158(D, c):    # Multik（单品种）
    B = bars(D, H); C = B["c"]; O = B["o"]; n = 50
    s49 = pd.Series(C).rolling(n - 1).sum().to_numpy()
    s0 = (s49 + np.r_[O[1:], np.nan]) / n          # 第 j+1 根开盘时的 SMA50（当前根收盘价=开盘价）
    s1 = sma(C, n); s2 = sh(s1)
    d2 = s1 - s0; d1 = s2 - s1                      # 源码 dsma2 = SMA[2]−SMA[3]、dsma1 = SMA[1]−SMA[2]（数组非时间序列）
    with np.errstate(invalid="ignore"):
        ent = np.where((d2 < 0) & (d1 < 0), 1, np.where((d2 > 0) & (d1 > 0), -1, 0))
        ex = np.where(d1 > 0, 1, np.where(d1 < 0, -1, 0))
    ent[:3 * n] = 0
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_158_Multik", "H1")


def X23325(D, c):  # MACD Cleaner
    B = bars(D, H); P = P_of(B, "H1"); Dd = bars(D, DAY, SRV)
    mm, _ = macd_mt(Dd["c"], 15, 33, 11)
    k = last_closed_idx(Dd["t"], DAY, B["t"] + H)
    ok = k >= 40
    kk = np.maximum(k, 2)
    m1 = mm[kk]; m2 = mm[kk - 1]; m3 = mm[kk - 2]
    with np.errstate(invalid="ignore"):
        buy = ok & (m3 >= m2) & (m2 >= m1); sell = ok & (m3 <= m2) & (m2 <= m1)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0))
    return run_book(D, B, ent, -ent, stopsP(P, 35, 30, 0), 0, c, "mt5_23325_MACDCleaner", "H1")


def X19233(D, c):  # MACD Stochastic（Stochastic 默认关）
    B = bars(D, H); P = P_of(B, "H1"); mm, sg = macd_mt(B["c"], 12, 26, 9)
    pm, ps = sh(mm), sh(sg)
    with np.errstate(invalid="ignore"):
        buy = (mm > sg) & (pm <= ps) & (mm < 0) & (pm < 0)
        sell = (mm < sg) & (pm >= ps) & (mm > 0) & (pm > 0)
    hm = srv_hm(np.r_[B["t"][1:], B["t"][-1]])     # 第 j+1 根开盘时刻
    hh, mi = hm // 60, hm % 60
    good = ((hh == 8) & (mi >= 15) & (mi <= 35)) | ((hh == 13) & (mi >= 45)) | ((hh == 14) & (mi <= 42)) | \
           ((hh == 22) & (mi >= 15) & (mi <= 45))
    ent = np.where(buy & good, 1, np.where(sell & good, -1, 0)); ent[:60] = 0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; open_exits = []
    for j in np.flatnonzero(ent):
        if j + 1 >= nb: break
        s = first[j + 1]
        open_exits = [x for x in open_exits if x > s]
        if len(open_exits) >= 5: continue
        d = int(ent[j]); e = o[s]; p = P[j]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, len(o)), d, e, e - d * 100 * p, e + d * 100 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_19233_MACDStochastic", c, "H1", s, m, d, e, px, why)); open_exits.append(m)
    return out


def X193(D, c):    # 五指标感知（权重固定为 1）
    B = bars(D, H); P = P_of(B, "H1"); C = B["c"]; O = B["o"]
    s5 = sma(C, 5); s8 = pd.Series(C).rolling(8).sum().to_numpy()
    s9o = (s8 + np.r_[O[1:], np.nan]) / 9              # 第 j+1 根开盘时的 SMA9（shift 0）
    r = rsi(C, 14); cc = cci(B, 14); _, col = ao_color(B)
    with np.errstate(invalid="ignore"):
        i1 = np.where((sh(s5) < s9o) & (s5 > s9o), 1, np.where((sh(s5) > s9o) & (s5 < s9o), -1, 0))
        i2 = np.where((sh(r) < 30) & (r > 30), 1, np.where((sh(r) > 70) & (r < 70), -1, 0))
        i3 = np.where((sh(cc) < -100) & (cc > -100), 1, np.where((sh(cc) > 100) & (cc < 100), -1, 0))
        i4 = np.where(s5 > sh(s5), 1, np.where(s5 < sh(s5), -1, 0))
        i5 = np.where(col == 0, 1, np.where(col == 1, -1, 0))
    brain = 4 * (i1 + i2 + i3 + i4 + i5); sg = np.sign(brain).astype(int); sg[:40] = 0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0; last = 0
    for j in np.flatnonzero(sg):
        if j + 1 >= nb: break
        s = first[j + 1]; d = int(sg[j])
        if s < free_at or d == last: continue
        e = o[s]; p = P[j]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, len(o)), d, e, e - d * 100 * p, e + d * 40 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_193_Perceptron5", c, "H1", s, m, d, e, px, why)); free_at = m if why == 0 else m + 1; last = d
    return out


def X155(D, c):    # MartGreg（只测信号）
    B = bars(D, H); P = P_of(B, "H1"); md = (B["h"] + B["l"]) / 2
    m1, _ = macd_mt(md, 5, 20, 3); m2, _ = macd_mt(md, 10, 15, 3)
    with np.errstate(invalid="ignore"):
        buy = (sh(m1, 2) > sh(m1)) & (sh(m1) < m1) & (m2 > sh(m2))
        sell = (sh(m1, 2) < sh(m1)) & (sh(m1) > m1) & (m2 < sh(m2))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 150, 0), 0, c, "mt5_155_MartGreg", "H1")


def X1085(D, c):   # Divergence Trader（MT5 版）
    B = bars(D, H); P = P_of(B, "H1")
    dv = sma(B["o"], 7) - sma(B["o"], 88)          # Divergence() 化简后 = (快MA−慢MA) 在 shift 1
    with np.errstate(invalid="ignore"):
        ent = np.where((dv >= 11 * P) & (dv <= 79 * P), 1, np.where((dv <= -11 * P) & (dv >= -79 * P), -1, 0))
    ent[:100] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 55, 55, 0), 0, c, "mt5_1085_DivergenceTrader", "H1")


@njit(cache=False)
def _cidomo(o, h, l, t, first, Hb, Lb, Pb, maxhold):
    n = len(o); nb = len(first); res = np.zeros((nb + 5, 6)); k = 0
    state = 0; bl = 0.0; sll = 0.0; pp = 0.0; expt = 0
    d = 0; e = 0.0; sl = 0.0; tp = 0.0; s = 0
    for b in range(15, nb):
        f = first[b]; nx = first[b + 1] if b + 1 < nb else n
        p = Pb[b - 1]
        if state == 2:
            pr = o[f]
            if d > 0:
                if pr - e > 40 * pp and sl < pr - 40 * pp: sl = pr - 35 * pp
            else:
                if e - pr > 40 * pp and (sl > pr + 40 * pp or sl == 0): sl = pr + 35 * pp
            if f - s >= maxhold:
                res[k, 0] = s; res[k, 1] = f; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[f]; res[k, 5] = 0; k += 1
                state = 0
        elif state == 0 and p > 0:
            hi = o[f]; lo = o[f]
            for q in range(b - 14, b):
                if Hb[q] > hi: hi = Hb[q]
                if Lb[q] < lo: lo = Lb[q]
            pp = p; bl = hi + 3 * pp; sll = lo - 3 * pp; state = 1
            srv = t[f] + 7200000; expt = (srv // 86400000 + 1) * 86400000 - 7200000
        m = f
        while m < nx:
            if state == 1:
                if t[m] >= expt:
                    state = 0; break
                hb = h[m] >= bl; hs = l[m] <= sll
                if hb or hs:
                    dd = 1
                    if hb and hs:
                        dd = -1 if o[m] - sll < bl - o[m] else 1
                    elif hs:
                        dd = -1
                    lv = bl if dd > 0 else sll
                    d = dd; e = max(lv, o[m]) if d > 0 else min(lv, o[m]); s = m
                    sl = lv - d * 50 * pp; tp = lv + d * 50 * pp; state = 2
                    if (d > 0 and l[m] <= sl) or (d < 0 and h[m] >= sl):
                        res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = sl; res[k, 5] = 1; k += 1
                        state = 0; break
                m += 1
                continue
            if state == 2:
                hit = 0; px = 0.0
                if d > 0:
                    if l[m] <= sl: hit = 1; px = sl if o[m] > sl else o[m]
                    elif h[m] >= tp: hit = 2; px = tp if o[m] < tp else o[m]
                else:
                    if h[m] >= sl: hit = 1; px = sl if o[m] < sl else o[m]
                    elif l[m] <= tp: hit = 2; px = tp if o[m] > tp else o[m]
                if hit:
                    res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = hit; k += 1
                    state = 0; break
                m += 1
                continue
            break
    return res[:k]


def X23288(D, c):  # Cidomo（H4）
    B = bars(D, 4 * H); P = P_of(B, "H4")
    arr = _cidomo(D["o"], D["h"], D["l"], D["t"], B["first"], B["h"], B["l"], nz(P), MAXHOLD_MIN)
    return recs(D, "mt5_23288_Cidomo", c, "H4", arr)


def X20010(D, c):  # MACD EA
    B = bars(D, H); P = P_of(B, "H1"); mm, sg = macd_mt(B["c"], 120, 260, 90)
    with np.errstate(invalid="ignore"):
        bu = (sh(mm) > sh(sg)) & (sh(mm, 3) < sh(sg, 3))      # 第 b 根开盘：shift2 = j−1、shift4 = j−3（j = b−1）
        se = (sh(mm) < sh(sg)) & (sh(mm, 3) > sh(sg, 3))
    nb = len(B["c"]); entB = np.zeros(nb, np.int64); exL = np.zeros(nb, np.bool_); exS = np.zeros(nb, np.bool_)
    entB[1:] = np.where(bu, 1, np.where(se, -1, 0))[:-1]; entB[:400] = 0
    exL[1:] = se[:-1]; exS[1:] = bu[:-1]
    Pb = np.r_[np.nan, P[:-1]]; Pb = nz(Pb)
    arr = bar_engine(D["o"], D["h"], D["l"], B["first"], entB, exL, exS, np.zeros(nb, np.bool_), 80 * Pb, 500 * Pb, 70 * Pb,
                     np.zeros(nb), 0.0, 0, False, MAXHOLD_MIN)
    return recs(D, "mt5_20010_MACD_EA", c, "H1", arr)


def X63569(D, c):  # Martingale Pulse EA（默认 EMA_CROSSOVER，只测信号）
    B = bars(D, H); P = P_of(B, "H1"); C = B["c"]; em = ema(C, 15)
    with np.errstate(invalid="ignore"):
        bu = (sh(C) < sh(em)) & (C > em); se = (sh(C) > sh(em)) & (C < em)
    nb = len(C); hm = srv_hm(B["t"]); dw = srv_dow(B["t"])
    insess = (dw >= 1) & (dw <= 5) & (hm >= 60) & (hm < 23 * 60)
    entB = np.zeros(nb, np.int64); entB[1:] = np.where(bu, 1, np.where(se, -1, 0))[:-1]
    entB[~insess] = 0; entB[:30] = 0
    exL = np.zeros(nb, np.bool_); exS = np.zeros(nb, np.bool_); exL[1:] = se[:-1]; exS[1:] = bu[:-1]
    exL &= insess; exS &= insess
    Pb = nz(np.r_[np.nan, P[:-1]])
    arr = bar_engine(D["o"], D["h"], D["l"], B["first"], entB, exL, exS, ~insess, 100 * Pb, 200 * Pb, np.zeros(nb),
                     np.zeros(nb), 0.0, 0, False, MAXHOLD_MIN)
    return recs(D, "mt5_63569_MartingalePulse", c, "H1", arr)


@njit(cache=False)
def _bbea(o, h, l, c, bi, dayid, hmn, Ob, Cb, Hb, Lb, U, M, Lw, maD, Pb, dayrng4, maxhold):
    """54612 BollingerBandsEA Ver3.0 逐分钟模拟（见 rules）。"""
    n = len(o); res = np.zeros((n // 30 + 10, 6)); k = 0
    pos = False; d = 0; e = 0.0; sl = 0.0; tp = 0.0; s = 0; risk = 0.0
    cur_day = -1; dhi = 0.0; dlo = 0.0; dayR = 0.0; sellSL = 0.0; buySL = 0.0
    bhi = 0.0; blo = 0.0; cur_bar = -1
    for m in range(n):
        if dayid[m] != cur_day:
            cur_day = dayid[m]; dhi = o[m]; dlo = o[m]; dayR = 0.0; sellSL = 0.0; buySL = 0.0
        b = bi[m]
        if b != cur_bar:
            cur_bar = b; bhi = o[m]; blo = o[m]
        if o[m] > dhi: dhi = o[m]
        if o[m] < dlo: dlo = o[m]
        if o[m] > bhi: bhi = o[m]
        if o[m] < blo: blo = o[m]
        j = b - 1
        if (not pos) and j >= 30 and dayR <= 0 and Pb[j] > 0 and maD[b] > 0:
            pr = o[m]; p = Pb[j]
            if Ob[j] > Cb[j] and Cb[j] > U[j] and pr > U[j] and (U[j] - M[j]) > 20 * p and pr < maD[b] and not (sellSL < 0):
                ns = 0.0
                if Hb[j] > bhi: ns = Hb[j]
                elif Hb[j] < bhi: ns = bhi
                if ns > 0:
                    s_ = ns + 10 * p; t_ = dlo
                    if s_ > pr and t_ < pr:
                        pos = True; d = -1; e = pr; sl = s_; tp = t_; s = m; risk = s_ - pr
            elif Cb[j] > Ob[j] and Cb[j] < Lw[j] and pr < Lw[j] and (M[j] - Lw[j]) > 20 * p and pr > maD[b] and not (buySL < 0):
                ns = 0.0
                if Lb[j] > blo: ns = blo
                elif Lb[j] < blo: ns = Lb[j]
                if ns > 0:
                    s_ = ns - 10 * p; t_ = dhi
                    if s_ < pr and t_ > pr:
                        pos = True; d = 1; e = pr; sl = s_; tp = t_; s = m; risk = pr - s_
        if pos:
            hit = 0; px = 0.0
            if d > 0:
                if l[m] <= sl: hit = 1; px = sl if o[m] > sl else o[m]
                elif h[m] >= tp: hit = 2; px = tp if o[m] < tp else o[m]
            else:
                if h[m] >= sl: hit = 1; px = sl if o[m] < sl else o[m]
                elif l[m] <= tp: hit = 2; px = tp if o[m] > tp else o[m]
            if hit == 0:
                # 收盘这笔报价上：移动止损、30 分钟后浮亏就平
                rng = (dhi - dlo) / dhi * 100 if dhi > 0 else 0.0
                avg = (rng + dayrng4[m]) / 5
                PP = 50.0 if rng < avg else 75.0
                if d > 0:
                    pr = e + (c[m] - e) * PP / 100; sr = e + (e - sl) * 2
                    if pr > sr and pr > sl: sl = pr
                else:
                    pr = e - (e - c[m]) * PP / 100; sr = e - (sl - e) * 2
                    if pr < sr and sl > pr: sl = pr
                if m - s >= 30 and d * (c[m] - e) < 0:
                    hit = 3; px = c[m]
                elif m - s >= maxhold:
                    hit = 3; px = c[m]
            if hit:
                why = 0 if hit == 3 else hit
                res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = why; k += 1
                R = d * (px - e) / risk if risk > 0 else 0.0
                dayR += R
                if why == 1:
                    if d < 0: sellSL += R
                    else: buySL += R
                pos = False
        if h[m] > dhi: dhi = h[m]
        if l[m] < dlo: dlo = l[m]
        if h[m] > bhi: bhi = h[m]
        if l[m] < blo: blo = l[m]
    return res[:k]


def X54612(D, c):  # BollingerBandsEA Ver3.0
    B = bars(D, H); P = P_of(B, "H1"); Dd = bars(D, DAY, SRV)
    M, U, Lw = bands(B["c"], 20, 2.0)
    ma100 = sma(Dd["c"], 100)
    kd = last_closed_idx(Dd["t"], DAY, B["t"])            # 第 b 根开盘时最后一根已收盘的服务器日
    maD = np.where(kd >= 0, ma100[np.maximum(kd, 0)], np.nan)
    bi = bar_of_minute(D, B); dayid = (D["t"] + SRV) // DAY
    rngD = (Dd["h"] - Dd["l"]) / Dd["h"] * 100
    r4 = pd.Series(rngD).rolling(4).sum().to_numpy()       # 前 4 个已收盘日的振幅% 之和
    kdm = np.searchsorted(Dd["t"], D["t"], "right") - 1      # 分钟所在的服务器日下标
    dayr4 = np.where(kdm >= 1, r4[np.maximum(kdm - 1, 0)], np.nan)
    arr = _bbea(D["o"], D["h"], D["l"], D["c"], bi, dayid, srv_hm(D["t"]), B["o"], B["c"], B["h"], B["l"],
                nz(U), nz(M), nz(Lw), nz(maD), nz(P), nz(dayr4), MAXHOLD_MIN)
    return recs(D, "mt5_54612_BollingerBandsEA", c, "H1", arr)


def X62732(D, c):  # EMA_RSI_RISK-EA
    B = bars(D, H); P = P_of(B, "H1"); C = B["c"]; ef = ema(C, 12); es = ema(C, 26); r = rsi(C, 14)
    with np.errstate(invalid="ignore"):
        # 源码 fastBuf[0] 是 shift2、fastBuf[1] 是 shift1（非时间序列数组），字面「bullCross」= 快线下穿慢线且 RSI≥55，
        # 合成数据上 0 笔（下穿时 RSI 几乎不会 ≥55），按 GUIDE 改成原意：快线上穿慢线（shift2 ≤、shift1 >）
        bull = (sh(ef) <= sh(es)) & (ef > es) & (r >= 55)
        bear = (sh(ef) >= sh(es)) & (ef < es) & (r <= 45)
    hh = srv_hm(np.r_[B["t"][1:], B["t"][-1]]) // 60
    win = (hh >= 1) & (hh < 23)
    ent = np.where(bull & win, 1, np.where(bear & win, -1, 0)); ent[:40] = 0
    return run_book_mg(D, B, ent, np.zeros_like(ent), P, 30, 60, 15, 0, 20, 20, 0, c, "mt5_62732_EMA_RSI_RISK", "H1")


def X450(D, c):    # Exp_TEMA（单品种）
    B = bars(D, H); C = B["c"]; O = B["o"]; n = 15; a = 2.0 / (n + 1)
    e1 = ema(C, n); e2 = ema(e1, n); e3 = ema(e2, n); T = 3 * e1 - 3 * e2 + e3
    On = np.r_[O[1:], np.nan]
    f1 = e1 + a * (On - e1); f2 = e2 + a * (f1 - e2); f3 = e3 + a * (f2 - e3); T0 = 3 * f1 - 3 * f2 + f3   # 第 j+1 根开盘时的 TEMA
    T1 = T; T2 = sh(T)
    d2 = T1 - T0; d1 = T2 - T1                     # 源码 TEMA[4] 是静态数组，设不了时间序列：TEMA[0]=shift3 … TEMA[3]=shift0
    with np.errstate(invalid="ignore"):
        ent = np.where((d2 < 0) & (d1 > 0), 1, np.where((d2 > 0) & (d1 < 0), -1, 0))
        ex = np.where(d1 < 0, 1, np.where(d1 > 0, -1, 0))       # UpStop(d1<0) 平多，DnStop(d1>0) 平空
    ent[:3 * n] = 0
    P = P_of(B, "H1")
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 0), 0, c, "mt5_450_Exp_TEMA", "H1")


def X21495(D, c):  # 3sma（MT5 版）
    B = bars(D, H); P = P_of(B, "H1"); C = B["c"]
    m1 = sma(C, 9); m2 = sh(sma(C, 14), 1); m3 = sh(sma(C, 29), 2)     # 水平位移 0/1/2
    sp = 10 * P
    with np.errstate(invalid="ignore"):
        ent = np.where((m1 > m2 + sp) & (m2 > m3 + sp), 1, np.where((m1 < m2 - sp) & (m2 < m3 - sp), -1, 0))
        ex = np.where(m1 < m2 - sp / 2, 1, np.where(m1 > m2 + sp / 2, -1, 0))
    ent[:40] = 0
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_21495_3sma", "H1")


def X21733(D, c):  # Above Below MA
    B = bars(D, H); tp_ = (B["h"] + B["l"] + B["c"]) / 3; em = ema(tp_, 6)
    with np.errstate(invalid="ignore"):
        bu = (B["o"] < em) & (B["c"] < em) & (sh(em) < em)
        se = (B["o"] > em) & (B["c"] > em) & (sh(em) > em)
    ent = np.where(bu, 1, np.where(se, -1, 0)); ent[:20] = 0
    ex = np.where(se, 1, np.where(bu, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_21733_AboveBelowMA", "H1")


@njit(cache=False)
def _dma(o, h, l, bi, hr, cond, Pb, maxhold):
    """17752 DoubleMA Crossover：逐分钟，cond[b] 是第 b 根时 shift1 的 SMA2−SMA5 符号。"""
    n = len(o); res = np.zeros((n // 60 + 10, 6)); k = 0
    state = 0; dd = 0; lv = 0.0; slv = 0.0; e = 0.0; s = 0
    for m in range(n):
        b = bi[m]
        if b < 6: continue
        cd = cond[b]
        if state == 2:
            if (dd > 0 and cd < 0) or (dd < 0 and cd > 0) or m - s >= maxhold:
                res[k, 0] = s; res[k, 1] = m; res[k, 2] = dd; res[k, 3] = e; res[k, 4] = o[m]; res[k, 5] = 0; k += 1
                state = 0
        elif state == 1:
            if (dd > 0 and cd < 0) or (dd < 0 and cd > 0):
                state = 0
        if state == 0 and hr[m] >= 11 and hr[m] <= 16 and cd != 0 and Pb[b - 1] > 0:
            p = Pb[b - 1]; dd = 1 if cd > 0 else -1
            lv = o[m] + dd * 45 * p; slv = lv - dd * 25 * p; state = 1
        if state == 1:
            if (dd > 0 and h[m] >= lv) or (dd < 0 and l[m] <= lv):
                e = max(lv, o[m]) if dd > 0 else min(lv, o[m]); s = m; state = 2
                if (dd > 0 and l[m] <= slv) or (dd < 0 and h[m] >= slv):
                    res[k, 0] = s; res[k, 1] = m; res[k, 2] = dd; res[k, 3] = e; res[k, 4] = slv; res[k, 5] = 1; k += 1
                    state = 0
                continue
        elif state == 2:
            if (dd > 0 and l[m] <= slv) or (dd < 0 and h[m] >= slv):
                px = slv
                if dd > 0 and o[m] < slv: px = o[m]
                if dd < 0 and o[m] > slv: px = o[m]
                res[k, 0] = s; res[k, 1] = m; res[k, 2] = dd; res[k, 3] = e; res[k, 4] = px; res[k, 5] = 1; k += 1
                state = 0
    return res[:k]


def X17752(D, c):  # DoubleMA Crossover EA
    B = bars(D, H); P = P_of(B, "H1"); C = B["c"]
    df = sma(C, 2) - sma(C, 5)
    cond = np.r_[0.0, np.sign(nz(df))[:-1]]          # 第 b 根内看 shift1 = b−1
    bi = bar_of_minute(D, B); hr = srv_hm(D["t"]) // 60
    arr = _dma(D["o"], D["h"], D["l"], bi, hr, cond, nz(P), MAXHOLD_MIN)
    return recs(D, "mt5_17752_DoubleMACrossover", c, "H1", arr)


def X1424(D, c):   # Exp_TrendEnvelopes（H4）
    B = bars(D, 4 * H); P = P_of(B, "H4")
    up, dn, us, ds, tr = trend_envelopes(B)
    ent = np.where(np.isfinite(us), 1, np.where(np.isfinite(ds), -1, 0)); ent[:25] = 0
    ex = np.where(tr > 0, -1, np.where(tr < 0, 1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 0), 0, c, "mt5_1424_Exp_TrendEnvelopes", "H4")


@njit(cache=False)
def _bandosma_dir(os_, up, lo, ma):
    n = len(os_); out = np.zeros(n, np.int64); d = 0
    for j in range(1, n):
        a0, a1 = os_[j - 1], os_[j]
        if not (np.isfinite(a0) and np.isfinite(up[j - 1]) and np.isfinite(ma[j - 1])):
            continue
        if d > 0:
            if a0 >= ma[j - 1] and a1 < ma[j]: d = 0
        elif d < 0:
            if a0 <= ma[j - 1] and a1 > ma[j]: d = 0
        if a0 <= lo[j - 1] and a1 > lo[j]: d = 1
        elif a0 >= up[j - 1] and a1 < up[j]: d = -1
        out[j] = d
    return out


def X45595(D, c):  # MQL5 教材第六部分：BandOsMA
    B = bars(D, H); P = P_of(B, "H1"); tp_ = (B["h"] + B["l"] + B["c"]) / 3
    mm, sg = macd_mt(tp_, 12, 26, 9); osma = mm - sg
    _, up, lo = bands(osma, 26, 2.0); ma10 = sma(osma, 10)
    dr = _bandosma_dir(osma, up, lo, ma10)              # 第 j 根收盘后（第 j+1 根开盘时）的方向
    nb = len(dr); sB = np.zeros(nb, np.int64); sB[1:] = dr[:-1]; sB[:60] = 0
    exL = sB != 1; exS = sB != -1
    Pb = nz(np.r_[np.nan, P[:-1]])
    arr = bar_engine(D["o"], D["h"], D["l"], B["first"], sB, exL, exS, np.zeros(nb, np.bool_), 100 * Pb, np.zeros(nb),
                     np.zeros(nb), 100 * Pb, 0.0, 1, True, MAXHOLD_MIN)
    return recs(D, "mt5_45595_BandOsMA", c, "H1", arr)


def X68934(D, c):  # SilviosEAbest26（照字面：iRSI 句柄当数值，等于只做多、没有 RSI 过滤）
    B = bars(D, H); P = P_of(B, "H1")
    lo48 = sh(rmin(B["l"], 48))
    with np.errstate(invalid="ignore"):
        ent = np.where(B["c"] <= lo48 + 10 * P, 1, 0)
    ent[:60] = 0
    return run_book_mg(D, B, ent, np.zeros_like(ent), P, 25, 75, 5, 2, -1e18, 15, 3, c, "mt5_68934_SilviosEAbest26", "H1")


def X2159(D, c):   # Exp_Digital_MACD（H4，MACDtwist）
    B = bars(D, 4 * H); P = P_of(B, "H4")
    v, _ = digital_macd(B["c"])
    v2, v1, v0 = v, sh(v), sh(v, 2)                 # Value[2]=j, Value[1]=j−1, Value[0]=j−2
    with np.errstate(invalid="ignore"):
        up = v1 < v2; dn = v1 > v2
        ent = np.where(up & (v0 > v1), 1, np.where(dn & (v0 < v1), -1, 0))
        ex = np.where(up, -1, np.where(dn, 1, 0))
    ent[:80] = 0
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 0), 0, c, "mt5_2159_Exp_Digital_MACD", "H4")


def X1203(D, c):   # Exp_MAMA（H4）
    B = bars(D, 4 * H); P = P_of(B, "H4")
    ma, fa = mama_optim(B["c"].astype(np.float64), 0.5, 0.05)
    with np.errstate(invalid="ignore"):
        up = ma > fa; dn = ma < fa
        ent = np.where(up & (sh(ma) < sh(fa)), 1, np.where(dn & (sh(ma) > sh(fa)), -1, 0))
        ex = np.where(up, -1, np.where(dn, 1, 0))
    ent[:20] = 0
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 0), 0, c, "mt5_1203_Exp_MAMA", "H4")


FUNCS = [X8366, X7636, X7708, X158, X23325, X19233, X193, X155, X1085, X23288, X20010, X63569, X54612,
         X62732, X450, X21495, X21733, X17752, X1424, X45595, X68934, X2159, X1203]
