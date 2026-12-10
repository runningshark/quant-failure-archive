# -*- coding: utf-8 -*-
"""第 35 批：list_35.json 里能翻成规则的 EA。规则见 rules_35.md，全部 25 个的去留见 triage_35.json。
本批的自定义指标都翻在这里：K 线形态库（复用 out_28 的 candle_patterns，A 版）、i-Regr（MT5 版）、Heiken_Ashi_Smoothed、
Fractals at Close prices、KDJ Indicator、SpearmanRankCorrelation_Histogram、ColorMETRO、LeManTrend、
Percentage_Crossover_Channel、ICHI_OSC、SilverTrend（彩色 K 线）、SilverTrend_Signal、RJTX_Matches_Smoothed、RSIOMA、
BrakeExp / BrakeParb、trend_arrows、NRTR_ATR_STOP，以及 MT5 内置 AO/AC 的颜色缓冲。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的版本用 SM.xxx 显式调用
from eng import *
import smooth as SM
import numpy as np
import pandas as pd
from numba import njit


# =====================================================================================
# 小工具
# =====================================================================================
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def no_stops(j, d, e): return 0.0, 0.0, 0.0


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], np.zeros(1, dtype=np.asarray(cond).dtype)]


def srv_hm(t):
    """服务器时间（UTC+2）一天里的分钟数。"""
    return ((np.asarray(t) + SRV) // MIN) % 1440


def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()


def nz(x): return np.nan_to_num(np.asarray(x, float), nan=0.0)


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, reent=False):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组（同一根可能同时平多和平空）。
    reent=True：信号在 j+1 整根内有效，这根里空仓了（止损止盈出场后）就在那一分钟再进，每个信号最多 1 笔。（照抄 out_28）"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]; bend = first[j + 2] if j + 2 < nb else n
        if not overlap and s < free_at:
            if not reent or free_at >= bend: continue
            s = free_at
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def exp_book(D, B, bo, so, bc, sc, P, c, ea, tf, warm, slp=100, tpp=200):
    """TradeAlgorithms（Exp_ 系列，净额单仓）：第 j 根收盘的开/平标志，第 j+1 根开盘先平后开；
    同向已有仓不开；止损 1000、止盈 2000 个 5 位点 = 100 / 200 点。开多优先（同根两个开仓标志时先开多，空单被持仓挡住）。"""
    bo = np.asarray(bo, bool); so = np.asarray(so, bool)
    ent = np.where(bo, 1, np.where(so, -1, 0)); ent[:warm] = 0
    return run_book2(D, B, ent, np.asarray(bc, bool), np.asarray(sc, bool), stopsP(P, slp, tpp, 0), 0, c, ea, tf)


def duplex_book(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200):
    """Duplex（多空两个魔术号，对冲账户，多空各自单仓独立管理）。"""
    e1 = np.where(np.asarray(bo, bool), 1, 0); e1[:warm] = 0
    e2 = np.where(np.asarray(so, bool), -1, 0); e2[:warm] = 0
    z = np.zeros(len(e1), bool)
    a = run_book2(D, B, e1, np.asarray(bc, bool), z, stopsP(P, slp, tpp, 0), 0, c, ea, tf)
    b = run_book2(D, B, e2, z, np.asarray(sc, bool), stopsP(P, slp, tpp, 0), 0, c, ea, tf)
    return sorted(a + b, key=lambda r: r["s"])


def cross_up(x, lev): return (x > lev) & (sh(x) < lev)
def cross_dn(x, lev): return (x < lev) & (sh(x) > lev)


# =====================================================================================
# MT5 口径的内置指标
# =====================================================================================
def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)。（同 out_31）"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / np.where(md == 0, np.nan, 0.015 * md)


@njit(cache=False)
def rsi_mt5(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前为 0（源码就是 0）。（同 out_29）"""
    m = len(x); out = np.zeros(m); pos = np.zeros(m); neg = np.zeros(m)
    if m <= n: return out
    sp = 0.0; sn = 0.0
    for i in range(1, n + 1):
        d = x[i] - x[i - 1]
        if d > 0: sp += d
        else: sn -= d
    pos[n] = sp / n; neg[n] = sn / n
    out[n] = 100 - 100 / (1 + pos[n] / neg[n]) if neg[n] != 0 else (100.0 if pos[n] != 0 else 50.0)
    for i in range(n + 1, m):
        d = x[i] - x[i - 1]
        pos[i] = (pos[i - 1] * (n - 1) + (d if d > 0 else 0.0)) / n
        neg[i] = (neg[i - 1] * (n - 1) + (-d if d < 0 else 0.0)) / n
        out[i] = 100 - 100 / (1 + pos[i] / neg[i]) if neg[i] != 0 else (100.0 if pos[i] != 0 else 50.0)
    return out


def ao_color(B):
    """MT5 内置 iAO：AO = SMA5(中价) − SMA34(中价)；颜色缓冲 1：AO[i] ≥ AO[i−1] → 0（绿），否则 1（红）。"""
    mp = (B["h"] + B["l"]) / 2; ao = sma(mp, 5) - sma(mp, 34)
    with np.errstate(invalid="ignore"):
        col = np.where(ao >= sh(ao), 0.0, 1.0)
    col[~np.isfinite(sh(ao))] = np.nan
    return ao, col


def ac_color(B):
    """MT5 内置 iAC：AC = AO − SMA5(AO)；颜色同 AO 的规则。"""
    mp = (B["h"] + B["l"]) / 2; ao = sma(mp, 5) - sma(mp, 34); ac = ao - sma(ao, 5)
    with np.errstate(invalid="ignore"):
        col = np.where(ac >= sh(ac), 0.0, 1.0)
    col[~np.isfinite(sh(ac))] = np.nan
    return ac, col


# =====================================================================================
# 向导 K 线形态库 + 打分（照抄 out_28/funcs_28.py，保持各批一致）
# =====================================================================================
def candle_patterns(B, ma_period, v="A"):
    O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    def s(x, k): return sh(x, k - 1) if k > 1 else x          # shift k（k≥1）在第 j 根的值
    o1, o2, o3 = s(O, 1), s(O, 2), s(O, 3); c1, c2, c3 = s(C, 1), s(C, 2), s(C, 3)
    h1, h2 = s(Hh, 1), s(Hh, 2); l1, l2 = s(L, 1), s(L, 2)
    body = np.abs(O - C); ab = sma(body, ma_period); ab1 = ab; ab2 = sh(ab, 1)
    ma = sma(C, ma_period); ca1 = ma; ca2 = sh(ma, 1)
    mp1, mp2, mp3 = (h1 + l1) / 2, (h2 + l2) / 2, s((Hh + L) / 2, 3)
    moc2, moc3 = (o2 + c2) / 2, (o3 + c3) / 2
    with np.errstate(invalid="ignore"):
        P = {}
        P["3bc"] = (o3 - c3 > ab1) & (o2 - c2 > ab1) & (o1 - c1 > ab1) & (mp2 < mp3) & (mp1 < mp2)
        P["3ws"] = (c3 - o3 > ab1) & (c2 - o2 > ab1) & (c1 - o1 > ab1) & (mp2 > mp3) & (mp1 > mp2)
        P["dcc"] = (c2 - o2 > ab1) & (c1 < c2) & (c1 > o2) & (moc2 > (ca1 if v == "A" else ca2)) & (o1 > h2)
        P["pl"] = (c1 - o1 > ab1) & (o2 - c2 > ab1) & ((c2 > c1) if v == "A" else (c1 > c2)) & (c1 < o2) & (moc2 < ca2) & (o1 < l2)
        P["mdoji"] = (o3 - c3 > ab1) & (ab2 < ab1 * 0.1) & (c2 < c3) & (o2 < o3) & (o1 > c2) & (c1 > c2)
        P["edoji"] = (c3 - o3 > ab1) & (ab2 < ab1 * 0.1) & (c2 > c3) & (o2 > o3) & (o1 < c2) & (c1 < c2)
        P["bear_eng"] = (o2 < c2) & (o1 - c1 > ab1) & (c1 < o2) & (moc2 > ca2) & (o1 > c2)
        P["bull_eng"] = (o2 > c2) & (c1 - o1 > ab1) & (c1 > o2) & (moc2 < ca2) & (o1 < c2)
        P["estar"] = (c3 - o3 > ab1) & (np.abs(c2 - o2) < ab1 * 0.5) & (c2 > c3) & (o2 > o3) & (c1 < moc3)
        P["mstar"] = (o3 - c3 > ab1) & (np.abs(c2 - o2) < ab1 * 0.5) & (c2 < c3) & (o2 < o3) & (c1 > moc3)
        up3 = h1 - (h1 - l1) / 3.0
        P["hammer"] = (mp1 < ca2) & (np.minimum(o1, c1) > up3) & (c1 < c2) & (o1 < o2)
        if v == "A":
            P["hanging"] = (mp1 > ca2) & (c1 > up3) & (c1 > c2) & (o1 > o2)
        else:
            P["hanging"] = (mp1 > ca2) & (np.minimum(o1, c1) > up3) & (c1 > c2) & (o1 > o2)
        P["bear_har"] = (c1 < o1) & (c2 - o2 > ab1) & (c1 > o2) & (o1 < c2) & (mp2 > ca2)
        P["bull_har"] = (c1 > o1) & (o2 - c2 > ab1) & (c1 < o2) & (o1 > c2) & (mp2 < ca2)
        P["bear_ml"] = (c2 - o2 > ab1) & (o1 - c1 > ab1) & (np.abs(c1 - c2) < 0.1 * ab1)
        P["bull_ml"] = (o2 - c2 > ab1) & (c1 - o1 > ab1) & (np.abs(c1 - c2) < 0.1 * ab1)
    P["all_bull"] = P["3ws"] | P["pl"] | P["mdoji"] | P["bull_eng"] | P["bull_har"] | P["mstar"] | P["bull_ml"]
    P["all_bear"] = P["3bc"] | P["dcc"] | P["edoji"] | P["bear_eng"] | P["bear_har"] | P["estar"] | P["bear_ml"]
    return P


def wizard_book(D, B, L, S, thr_open, thr_close, P, slp, tpp, c, ea, warm=60):
    """CExpertSignal：direction = 权重1 ×(Long − Short)。≥ 开仓阈值开多、−direction ≥ 开仓阈值开空；平仓阈值同理；反手 = 同时成立。（照抄 out_28）"""
    dr = (np.asarray(L, float) - np.asarray(S, float))
    ent = np.where(dr >= thr_open, 1, np.where(-dr >= thr_open, -1, 0)); ent[:warm] = 0
    ex = np.where(-dr >= thr_close, 1, np.where(dr >= thr_close, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, slp, tpp, 0), 0, c, ea, "H1")


# =====================================================================================
# 自定义指标
# =====================================================================================
def i_regr(B, degree=3, kstd=2.0, nbars=250):
    """i-Regr 多项式回归通道（照抄 out_28）：每根 j 当作 shift 0，对最近 nbars+1 根收盘做 degree 次最小二乘，
    返回 n=0 处的拟合值 fx、fx+sq、fx−sq，sq = kstd·sqrt(Σ残差²/(nbars+1))。"""
    c = B["c"]; N = len(c); w = nbars + 1
    fx = np.full(N, np.nan); sq = np.full(N, np.nan)
    if N < w: return fx, fx.copy(), fx.copy()
    nn = (w - 1) - np.arange(w)
    X = np.vander(nn / float(nbars), degree + 1, increasing=True)
    Q, _ = np.linalg.qr(X)
    row0 = Q[w - 1]
    W = np.lib.stride_tricks.sliding_window_view(c, w)
    for a in range(0, len(W), 20000):
        Wc = W[a:a + 20000]
        coef = Wc @ Q
        fit = coef @ Q.T
        rss = ((Wc - fit) ** 2).sum(1)
        fx[w - 1 + a: w - 1 + a + len(Wc)] = coef @ row0
        sq[w - 1 + a: w - 1 + a + len(Wc)] = np.sqrt(rss / w) * kstd
    return fx, fx + sq, fx - sq


def heiken_ashi_smoothed(B, method=4, length=30, phase=100):
    """Heiken_Ashi_Smoothed.mq5：O/H/L/C 各自 XMA（begin 0）；bar ≤ min_rates(=GetStartBars+1) 时缓冲直接取 XMA；
    之后 HAO = (HAO[−1]+HAC[−1])/2，HAC = (XO+XH+XL+XC)/4；颜色 0 = HAO<HAC（阳），1 = 其它。"""
    xo = SM.xma(method, B["o"], length, phase, begin=0); xc = SM.xma(method, B["c"], length, phase, begin=0)
    xh = SM.xma(method, B["h"], length, phase, begin=0); xl = SM.xma(method, B["l"], length, phase, begin=0)
    mr = SM.get_start_bars(method, length, phase) + 1
    n = len(xo); hao = xo.copy(); hac = xc.copy(); col = np.full(n, np.nan)
    for i in range(mr + 1, n):
        hao[i] = (hao[i - 1] + hac[i - 1]) / 2
        hac[i] = (xo[i] + xh[i] + xl[i] + xc[i]) / 4
        col[i] = 0.0 if hao[i] < hac[i] else 1.0
    return hao, hac, col


@njit(cache=False)
def fractal_close_signals(c, nscan=30):
    """Fractals at Close prices + EA 的扫描。返回 buy[k]、sell[k]：第 k 根开盘（当前 K 线 = k）时的买/卖条件。
    分形：c[i] > c[i+1], c[i+2] 且 ≥ c[i−1], c[i−2]（上）；对称（下）。指标只算到 shift 3（i ≤ k−3，右边两根已收盘）。
    EA 从 shift 2 往回扫到 shift 29：找最近两个下分形 L1（近）、L2；找到 L2 就 break（上分形的搜索也一起停）。
    L2 < L1 → 买条件；最近两个上分形 U2 > U1 → 卖条件。"""
    n = len(c); up = np.zeros(n, np.bool_); dn = np.zeros(n, np.bool_)
    for i in range(2, n - 2):
        if c[i] > c[i + 1] and c[i] > c[i + 2] and c[i] >= c[i - 1] and c[i] >= c[i - 2]: up[i] = True
        if c[i] < c[i + 1] and c[i] < c[i + 2] and c[i] <= c[i - 1] and c[i] <= c[i - 2]: dn[i] = True
    buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_)
    for k in range(nscan + 5, n):
        ll = np.nan; pl = np.nan; lu = np.nan; pu = np.nan
        for s in range(2, nscan):
            i = k - s
            if s >= 3 and dn[i]:
                if np.isnan(ll):
                    ll = c[i]; continue
                if np.isnan(pl):
                    pl = c[i]; break
            if s >= 3 and up[i]:
                if np.isnan(lu):
                    lu = c[i]; continue
                if np.isnan(pu):
                    pu = c[i]; break
        if not np.isnan(ll) and not np.isnan(pl) and pl < ll: buy[k] = True
        if not np.isnan(lu) and not np.isnan(pu) and pu > lu: sell[k] = True
    return buy, sell


@njit(cache=False)
def kdj_ind(h, l, c, M1=3, M2=6, P=30):
    """KDJ Indicator.mq5：i < P 时全部 50；之后 RSV[i] = (C[i] − 前 P 根最低)/(前 P 根最高 − 前 P 根最低)×100（不含第 i 根），
    区间为 0 时 RSV = 1；K[i] = RSV[i−M1..i−1] 平均（不含 i）；D[i] = K[i−M2..i−1] 平均；KDC = K − D。"""
    n = len(c); rsv = np.full(n, 50.0); K = np.full(n, 50.0); Dd = np.full(n, 50.0); kdc = np.full(n, 50.0)
    for i in range(P, n):
        mh = h[i - P]; ml = l[i - P]
        for k in range(i - P + 1, i):
            if h[k] > mh: mh = h[k]
            if l[k] < ml: ml = l[k]
        rsv[i] = (c[i] - ml) / (mh - ml) * 100.0 if mh - ml != 0.0 else 1.0
        s = 0.0
        for k in range(i - M1, i): s += rsv[k]
        K[i] = s / M1
        s = 0.0
        for k in range(i - M2, i): s += K[k]
        Dd[i] = s / M2
        kdc[i] = K[i] - Dd[i]
    return kdc, K


@njit(cache=False)
def spearman_ind(x, N=14, hi=0.5, lo=-0.5):
    """SpearmanRankCorrelation_Histogram（direction=true）：窗口 = 当前及之前 N−1 根（k=0 最新）。
    排序后数组按降序（SortInt 带时间序列标志），并列取平均名次（源码循环里 i=k 之后又 i++ 会跳过一格，照抄）。
    值 = 1 − 6Σ(R2[k]−k−1)²/(N³−N)。颜色：>hi 4，>0 3，<lo 0，<0 1，=0 2。"""
    n = len(x); val = np.full(n, np.nan); col = np.full(n, np.nan)
    pi = np.zeros(N); tr = np.zeros(N); r2 = np.zeros(N)
    for b in range(N - 1, n):
        for k in range(N): pi[k] = x[b - k]
        si = np.sort(pi)[::-1].copy()
        for i in range(N): tr[i] = i + 1
        i = 0
        while i < N - 1:
            if si[i] != si[i + 1]:
                i += 1; continue
            dup = si[i]; k = i + 1; cnt = 1; avg = i + 1.0
            while k < N:
                if si[k] == dup:
                    cnt += 1; avg += k + 1; k += 1
                else: break
            avg /= cnt
            for m in range(i, k): tr[m] = avg
            i = k + 1
        for i in range(N):
            for k in range(N):
                if pi[i] == si[k]:
                    r2[i] = tr[k]; break
        z2 = 0.0
        for i in range(N): z2 += (r2[i] - i - 1) ** 2
        r = 1 - 6 * z2 / (N ** 3 - N)
        val[b] = r
        cl = 2
        if r > 0: cl = 4 if r > hi else 3
        if r < 0: cl = 0 if r < lo else 1
        col[b] = cl
    return val, col


@njit(cache=False)
def color_metro(rsi, fast=5, slow=15):
    """ColorMETRO.mq5：从第 0 根起（f/s max1=−DBL_MAX、min1=+DBL_MAX，趋势 0）按 StepRSI 递推。
    返回 缓冲 0 = 快线（Line2），缓冲 1 = 慢线（Line3）。"""
    n = len(rsi); L2 = np.full(n, np.nan); L3 = np.full(n, np.nan)
    BIG = 1.7976931348623157e308
    fmax1 = -BIG; fmin1 = BIG; smax1 = -BIG; smin1 = BIG; ft = 0; st = 0
    for i in range(n):
        r = rsi[i]
        fmax0 = r + 2 * fast; fmin0 = r - 2 * fast
        if r > fmax1: ft = 1
        if r < fmin1: ft = -1
        if ft > 0 and fmin0 < fmin1: fmin0 = fmin1
        if ft < 0 and fmax0 > fmax1: fmax0 = fmax1
        smax0 = r + 2 * slow; smin0 = r - 2 * slow
        if r > smax1: st = 1
        if r < smin1: st = -1
        if st > 0 and smin0 < smin1: smin0 = smin1
        if st < 0 and smax0 > smax1: smax0 = smax1
        if ft > 0: L2[i] = fmin0 + fast
        if ft < 0: L2[i] = fmax0 - fast
        if st > 0: L3[i] = smin0 + slow
        if st < 0: L3[i] = smax0 - slow
        fmin1 = fmin0; fmax1 = fmax0; smin1 = smin0; smax1 = smax0
    return L2, L3


def lemantrend(B, Min=13, Midle=21, Max=34, PeriodEMA=3):
    """LeManTrend.mq5：HH = Σ(高 − 前 Min/Midle/Max 根最高（不含当根）)，LL = Σ(前 N 根最低 − 低)；
    Bulls = EMA3(HH)、Bears = EMA3(LL)（CMoving_Average EMA，从 start = max(Min,Midle,Max) 那根起步）。"""
    h, l = B["h"], B["l"]
    HH = sum(h - sh(rmax(h, p), 1) for p in (Min, Midle, Max))
    LL = sum(sh(rmin(l, p), 1) - l for p in (Min, Midle, Max))
    st = max(Min, Midle, Max)
    return SM.ema(HH, PeriodEMA, begin=st), SM.ema(LL, PeriodEMA, begin=st)


@njit(cache=False)
def pcc_ind(price, percent=50.0):
    """Percentage_Crossover_Channel.mq5：pct = Percent/100，plus = 1+pct/100，minus = 1−pct/100；
    中线第一根 = 价，之后 价×minus > 前中线 → 价×minus；价×plus < 前中线 → 价×plus；否则不变。上/下轨 = 中线×plus/minus。"""
    pct = percent / 100.0; pv = 1 + pct / 100.0; mv = 1 - pct / 100.0
    n = len(price); mid = np.full(n, np.nan)
    mid[1] = price[1]
    for i in range(2, n):
        p = price[i]
        if p * mv > mid[i - 1]: mid[i] = p * mv
        elif p * pv < mid[i - 1]: mid[i] = p * pv
        else: mid[i] = mid[i - 1]
    return mid * pv, mid, mid * mv


def ichi_osc(B, a_ichi=22, method=4, length=5, phase=15):
    """ICHI_OSC.mq5：ts=11, ks=33, sb=66 的 iIchimoku；markt = Chikou[i−ks] − SpanA[i−ks]（CopyBuffer 从 shift ks 起取，
    Chikou 缓冲 = 收盘，SpanA 缓冲 = (Tenkan+Kijun)/2，均为未平移的缓冲）；trend = Tenkan − Kijun；
    osc = −(trend − markt)（源码再除以 _Point，JJMA 对比例缩放不变，省略）；XMA(JJMA 5, 15, begin = ks+sb+1)。
    颜色：>0 且上升 0、>0 下降 1、<0 上升 4、<0 下降 3、其它 2。"""
    ts = int(a_ichi * 0.5); ks = int(a_ichi * 1.5); sb = int(a_ichi * 3.0)
    h, l, c = B["h"], B["l"], B["c"]
    tk = (rmax(h, ts) + rmin(l, ts)) / 2; kj = (rmax(h, ks) + rmin(l, ks)) / 2; sa = (tk + kj) / 2
    osc = -((tk - kj) - (sh(c, ks) - sh(sa, ks)))
    begin = ks + sb + 1
    x = SM.xma(method, np.where(np.isfinite(osc), osc, 0.0), length, phase, begin=begin)
    p = sh(x, 1); col = np.full(len(x), 2.0)
    with np.errstate(invalid="ignore"):
        col = np.where((x > 0) & (p < x), 0.0, np.where((x > 0) & (p > x), 1.0, col))
        col = np.where((x < 0) & (p < x), 4.0, np.where((x < 0) & (p > x), 3.0, col))
    col[~(np.isfinite(x) & np.isfinite(p))] = np.nan
    return x, col


@njit(cache=False)
def silvertrend_core(o, h, l, c, SSP=9, RISK=3):
    """SilverTrend 两个版本共用的趋势：SsMax = max(低[i], 高[i−SSP+1..i])，SsMin = min(收[i], 低[i−SSP+1..i])，
    K = 33−RISK；收 < SsMin+(SsMax−SsMin)K/100 → 下；收 > SsMax−(SsMax−SsMin)K/100 → 上；否则沿用。从第 SSP 根起算，初始趋势 0。"""
    n = len(c); tr = np.zeros(n); K = 33 - RISK; t = 0
    for i in range(SSP, n):
        smx = l[i]; smn = c[i]
        for k in range(i - SSP + 1, i + 1):
            if smx < h[k]: smx = h[k]
            if smn >= l[k]: smn = l[k]
        lo = smn + (smx - smn) * K / 100.0; hi = smx - (smx - smn) * K / 100.0
        if c[i] < lo: t = -1
        if c[i] > hi: t = 1
        tr[i] = t
    return tr


def silvertrend_colors(B, SSP=9, RISK=3):
    """SilverTrend.mq5（CrazyChart 彩色 K 线）：上升趋势 阳/平 0、阴 1；下降趋势 阴/平 4、阳 3；无趋势 2。"""
    o, c = B["o"], B["c"]; t = silvertrend_core(B["o"], B["h"], B["l"], B["c"], SSP, RISK)
    col = np.full(len(c), 2.0)
    col = np.where(t > 0, np.where(o <= c, 0.0, 1.0), col)
    col = np.where(t < 0, np.where(o >= c, 4.0, 3.0), col)
    col[:SSP] = np.nan
    return col


def silvertrend_signal(B, SSP=9, RISK=3):
    """SilverTrend_Signal.mq5：uptrend（初始 false，收 < smin → false、收 > smax → true）由假变真 → 买箭头，由真变假 → 卖箭头。"""
    t = silvertrend_core(B["o"], B["h"], B["l"], B["c"], SSP, RISK)
    up = np.zeros(len(t), bool); u = False
    for i in range(len(t)):
        if t[i] > 0: u = True
        elif t[i] < 0: u = False
        up[i] = u
    old = np.r_[False, up[:-1]]
    buy = up & ~old; sell = ~up & old
    buy[:SSP] = False; sell[:SSP] = False
    return buy, sell


def rjtx_state(B, iPeriod=10, method=0, length=12, phase=15):
    """RJTX_Matches_Smoothed.mq5：xclose = XMA(收)，xOpen 环形缓冲存 XMA(开)，取 iPeriod 根之前那格：
    xclose[i] > xOpen[i−iPeriod] → 买缓冲非 0（多头），否则卖缓冲非 0。"""
    xo = SM.xma(method, B["o"], length, phase, begin=0); xc = SM.xma(method, B["c"], length, phase, begin=0)
    ref = sh(xo, iPeriod)
    with np.errstate(invalid="ignore"):
        up = xc > ref
    ok = np.isfinite(xc) & np.isfinite(ref)
    return up & ok, (~up) & ok


def rsioma(B, n=14, mom=1):
    """RSIOMA.mq5（默认 EMA 14、Momentum 1、MARSIOMA 不参与本 EA 模式）：
    x = EMA14(收)；rel = x[t]−x[t−1]；sump = 14×SMA14(max(rel,0))、sumn = 14×SMA14(−min(rel,0))（begin 1）；
    positive/negative 从第 16 根起 Wilder 递推（前值从 0 开始）；RSI = 50 − 100/(1+pos/neg)（neg=0 时 RSI=0）。
    颜色缓冲（缓冲 1）：RSI>0：>20 → 4，否则 3；RSI<0：<−20 → 0，否则 1；=0 → 2。"""
    c = B["c"]; x = SM.ema(c, n, begin=0); rel = SM.momentum(x, mom, begin=0)
    m2 = mom + 0; m3 = m2 + n + 1
    sump = n * SM.sma(np.maximum(np.nan_to_num(rel), 0), n, begin=max(m2, 1))
    sumn = n * SM.sma(-np.minimum(np.nan_to_num(rel), 0), n, begin=max(m2, 1))
    N = len(c); R = np.full(N, np.nan); pp = 0.0; pn = 0.0
    for i in range(m3, N):
        pos = (pp * (n - 1) + sump[i]) / n; neg = (pn * (n - 1) + sumn[i]) / n
        res = 1.0 + pos / neg if neg != 0 else 2.0
        R[i] = 50 - 100 / res if res != 0 else 0.0
        pp, pn = pos, neg
    col = np.full(N, np.nan)
    with np.errstate(invalid="ignore"):
        col = np.where(R > 0, np.where(R > 20, 4.0, 3.0), np.where(R < 0, np.where(R < -20, 0.0, 1.0), 2.0))
    col[~np.isfinite(R)] = np.nan
    return R, col


@njit(cache=False)
def brake_ind(h, l, P, kind, a, bpts, shpts, i0):
    """BrakeExp（kind 0）/ BrakeParb（kind 1）：从 i0 起（多头模式，起点价 = 低[i0]，起点 = i0）。
    每根先更新段内最高/最低，曲线 = 起点价 ± f(经过根数)：exp 型 (e^(n·a)−1)·b，抛物线型 n^a·b；
    多头时曲线 > 低 → 转空，起点价 = 段内最高(+偏移)；空头时曲线 < 高 → 转多，起点价 = 段内最低(−偏移)。
    b = bpts 个 5 位点（= bpts/10 × P[段起点]），偏移 = shpts/10 × P[转向那根]。返回每根是否多头模式（NaN 表示未开始）。"""
    n = len(h); st = np.full(n, np.nan)
    isl = True; bp = l[i0]; bb = i0; mx = -1e300; mn = 1e300; bscale = bpts / 10.0 * P[i0]
    for i in range(i0, n):
        if mx < h[i]: mx = h[i]
        if mn > l[i]: mn = l[i]
        e = i - bb
        if kind == 0: cv = (np.exp(e * a) - 1) * bscale
        else: cv = (e ** a) * bscale
        v = bp + cv if isl else bp - cv
        if isl and v > l[i]:
            isl = False; bp = mx + shpts / 10.0 * P[i]; bb = i; mx = -1e300; mn = 1e300; bscale = bpts / 10.0 * P[i]
        elif (not isl) and v < h[i]:
            isl = True; bp = mn - shpts / 10.0 * P[i]; bb = i; mx = -1e300; mn = 1e300; bscale = bpts / 10.0 * P[i]
        st[i] = 1.0 if isl else 0.0
    return st


def trend_arrows(B, G, iPeriod=15):
    """trend_arrows.mq5（iFullPeriods=1）：H1 图上「周期分隔」= 服务器时间 4 小时整点（hour%4==0）。
    HH = 前 iPeriod 个完整 4 小时块的最高价平均，LL = 最低价平均（G = 按服务器时间切的 4 小时 K 线）。
    收 > HH → TrendUp = LL；收 < LL → TrendDown = HH；否则沿用前一根有值的那条线（值换成当根的 HH/LL）。
    买箭头 = TrendUp 由 0 变非 0，卖箭头 = TrendDown 由 0 变非 0。"""
    g = np.searchsorted(G["t"], B["t"], "right") - 1
    hm = pd.Series(G["h"]).rolling(iPeriod).mean().shift(1).to_numpy()
    lm = pd.Series(G["l"]).rolling(iPeriod).mean().shift(1).to_numpy()
    HH = np.where(g >= 0, hm[np.clip(g, 0, None)], np.nan); LL = np.where(g >= 0, lm[np.clip(g, 0, None)], np.nan)
    c = B["c"]; n = len(c); tu = np.zeros(n); td = np.zeros(n)
    for i in range(1, n):
        if not (np.isfinite(HH[i]) and np.isfinite(LL[i])): continue
        if c[i] > HH[i]: tu[i] = LL[i]
        elif c[i] < LL[i]: td[i] = HH[i]
        else:
            if td[i - 1]: td[i] = HH[i]
            if tu[i - 1]: tu[i] = LL[i]
    su = (tu != 0) & (np.r_[0.0, tu[:-1]] == 0); sd = (td != 0) & (np.r_[0.0, td[:-1]] == 0)
    return tu, td, su, sd


@njit(cache=False)
def nrtr_atr_stop(h, l, A, coef, i0):
    """NRTR_ATR_STOP.mq5 全量递推（前向下标，bar+1 = i−1）。处理第 i 根时会改写第 i−1 根的 Up/Down（翻转时），
    返回的是最终值（= EA 在第 i 根开盘读 shift 1 时看到的值；是否非 0 只取决于第 i−1 根及以前的数据）。"""
    n = len(h); Up = np.zeros(n); Dn = np.zeros(n); Up1 = np.zeros(n); Dn1 = np.zeros(n)
    T = 0; T_ = 0
    for i in range(i0, n):
        Up[i] = 0.0; Dn[i] = 0.0; Up1[i] = 0.0; Dn1[i] = 0.0
        R = coef * A[i]
        if T <= 0 and l[i - 1] > Dn[i - 1]:
            Up[i - 1] = l[i - 1] - R; T = 1
        if T >= 0 and h[i - 1] < Up[i - 1]:
            Dn[i - 1] = h[i - 1] + R; T = -1
        if T >= 0:
            if l[i - 1] > Up[i - 1] + R: Up[i] = l[i - 1] - R
            else: Up[i] = Up[i - 1]
        if T <= 0:
            if h[i - 1] < Dn[i - 1] - R: Dn[i] = h[i - 1] + R
            else: Dn[i] = Dn[i - 1]
        if T > 0 and T_ <= 0: Up1[i] = Up[i]
        if T < 0 and T_ >= 0: Dn1[i] = Dn[i]
        T_ = T
    return Up, Dn, Up1, Dn1


# =====================================================================================
# 各 EA
# =====================================================================================
def X315(D, c):
    """Expert_AH_HM_CCI（mt5 315，H1）：锤头/上吊线（A 版形态库，MA 5）+ CCI(11, 收盘)；开 40 / 平 20，无止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; pt = candle_patterns(B, 5, "A")
    x = cci_x(B["c"], 11); x2 = sh(x)
    with np.errstate(invalid="ignore"):
        L = np.where(pt["hammer"] & (x < 40), 80, 0)
        L = np.where(((x > 30) & (x2 < 30)) | ((x > 70) & (x2 < 70)), 40, L)
        S = np.where(pt["hanging"] & (x > 60), 80, 0)
        S = np.where(((x < 70) & (x2 > 70)) | ((x < 30) & (x2 > 30)), 40, S)
    return wizard_book(D, B, L, S, 40, 20, P, 0, 0, c, "mt5_315_H_HM_CCI", warm=60)


def X16709(D, c):
    """e-Regr MT5 版（mt5 16709，H1）：参数传错位 → i-Regr(degree 2, kstd 3.0, 250)；缓冲号也错位：
    「中线」读的是上轨、「上轨」读的是中线。低 ≤ 下轨买；否则 高 ≥ 中线 卖；收 ≥ 上轨平多，收 ≤ 上轨平空。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    fx, U, Lb = i_regr(B, 2, 3.0, 250)
    with np.errstate(invalid="ignore"):
        buy = B["l"] <= Lb; sell = (B["h"] >= fx) & ~buy
        exl = B["c"] >= U; exs = B["c"] <= U
    tn = np.r_[B["t"][1:], B["t"][-1] + H]; hm = srv_hm(tn); ok_t = (hm >= 180) & (hm < 21 * 60 + 20)
    Dd = bars(D, DAY, SRV); rng = Dd["h"] - Dd["l"]
    di = np.searchsorted(Dd["t"], tn, "right") - 1
    yr = np.where(di >= 1, rng[np.clip(di - 1, 0, None)], np.nan)
    with np.errstate(invalid="ignore"):
        big = ok_t & (yr > 150 * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[~ok_t | big] = 0; ent[:260] = 0
    exl = exl | big; exs = exs | big
    return run_book2(D, B, ent, exl, exs, no_stops, 0, c, "mt5_16709_e-Regr_MT5", "H1")


def X15214(D, c):
    """Exp_Heiken_Ashi_Smoothed（mt5 15214，H1）：HAS(JJMA 30, 相位 100) 颜色 1→0 开多（平空），0→1 开空（平多）；
    颜色 0 平空、1 平多。止损 100 / 止盈 200 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; _, _, col = heiken_ashi_smoothed(B, 4, 30, 100)
    p = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (p == 1) & (col == 0); so = (p == 0) & (col == 1)
        sc = col == 0; bc = col == 1
    return exp_book(D, B, bo, so, bc | so, sc | bo, P, c, "mt5_15214_Exp_HA_Smoothed", "H1", warm=40)


def X19829(D, c):
    """Fractals at Close prices EA（mt5 19829，H1）：每根新 K 线开盘：服务器 10:00–22:00 以外平掉全部、不做别的；
    最近两个收盘价下分形抬高 → 平空、无多单则开多；最近两个上分形降低 → 平多、无空单则开空。
    止损 30、止盈 50 点；移动止损（只在新 K 线开盘检查）：浮盈 > 20 点且止损 < 价−20 点 → 止损移到 价−15 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    buyc, sellc = fractal_close_signals(B["c"].astype(float), 30)
    hr = srv_hm(B["t"]) // 60; intime = (hr >= 10) & (hr < 22)
    ea = "mt5_19829_FractalsAtClose"; out = []; pos = None

    def close(m, why=0, px=None):
        out.append(rec(D, ea, c, "H1", pos["s"], m, pos["d"], pos["e"], o[m] if px is None else px, why))

    for k in range(40, nb):
        a = first[k]
        if not intime[k]:                                     # 交易时段外：平掉全部，本根什么都不做
            if pos is not None: close(a); pos = None
            continue
        p = P[k - 1]
        if np.isfinite(p):
            if buyc[k]:
                if pos is not None and pos["d"] < 0: close(a); pos = None
                if pos is None:
                    e = o[a]; pos = dict(d=1, s=a, e=e, sl=e - 30 * p, tp=e + 50 * p, p=p)
            if sellc[k]:
                if pos is not None and pos["d"] > 0: close(a); pos = None
                if pos is None:
                    e = o[a]; pos = dict(d=-1, s=a, e=e, sl=e + 30 * p, tp=e - 50 * p, p=p)
        if pos is not None:                                   # 移动止损：新 K 线开盘那一刻
            px = o[a]; q = pos["p"]
            if pos["d"] > 0 and px - pos["e"] > 20 * q and pos["sl"] < px - 20 * q: pos["sl"] = px - 15 * q
            if pos["d"] < 0 and pos["e"] - px > 20 * q and (pos["sl"] > px + 20 * q or pos["sl"] == 0): pos["sl"] = px + 15 * q
        # 本根 K 线内逐分钟
        if pos is not None:
            b = first[k + 1] if k + 1 < nb else n
            cap = min(b, pos["s"] + MAXHOLD_MIN, n)
            m, px, why = sim(o, h, l, a, cap, pos["d"], pos["e"], pos["sl"], pos["tp"], 0.0, 0, False)
            if why != 0:
                close(m, why, px); pos = None
            elif cap < b:
                close(cap); pos = None
    if pos is not None: close(n - 1)
    return out


def X19487(D, c):
    """KDJ Expert Advisor（mt5 19487，H1）：空仓时（每笔报价都判断）KDC 由负转正、或 KDC > 0 且 K 上升 → 买；
    对称卖。KDC、K 取当前 K 线（shift 0）和上一根，但这个指标的 K、D 只用到前面已收盘的 RSV，所以开盘就能定。
    止损 25、止盈 45 点；本根内被止损止盈打掉、条件仍成立就在那一分钟再进。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    kdc, K = kdj_ind(B["h"], B["l"], B["c"].astype(float), 3, 6, 30)
    kp = sh(kdc); Kp = sh(K)
    with np.errstate(invalid="ignore"):
        buy = ((kp < 0) & (kdc > 0)) | ((kdc > 0) & (Kp - K < 0))
        sell = ((kp > 0) & (kdc < 0)) | ((kdc < 0) & (Kp - K > 0))
    cond = np.where(buy, 1, np.where(sell, -1, 0))
    ent = at_open(cond); ent[:45] = 0
    z = np.zeros(len(ent), bool)
    return run_book2(D, B, ent, z, z, stopsP(P, 25, 45, 0), 0, c, "mt5_19487_KDJ", "H1", reent=True)


def X23279(D, c):
    """Exp_SpearmanRankCorrelation_Histogram（mt5 23279，H4，模式 1 穿零轴）：颜色 >2（正）且前一根 <3 → 开多；
    <2（负）且前一根 >1 → 开空；颜色 >2 平空，<2 平多。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; _, col = spearman_ind(B["c"].astype(float), 14, 0.5, -0.5)
    p = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col > 2) & (p < 3); so = (col < 2) & (p > 1)
        sc = col > 2; bc = col < 2
    return exp_book(D, B, bo, so, bc, sc, P, c, "mt5_23279_Exp_Spearman", "H4", warm=25)


def X23203(D, c):
    """Exp_ColorMETRO_MMRec_Duplex（mt5 23203，H4，多空两套）：ColorMETRO(RSI 7, 5, 15)。
    多：快线上穿慢线（j 快 > 慢，j−1 快 ≤ 慢）开多，慢 > 快 平多；空：快线下穿慢线开空，慢 < 快 平空。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; r = rsi_mt5(B["c"].astype(float), 7)
    f, s = color_metro(r, 5, 15); fp, sp = sh(f), sh(s)
    with np.errstate(invalid="ignore"):
        bo = (f > s) & (fp <= sp); bc = s > f
        so = (f < s) & (fp >= sp); sc = s < f
    return duplex_book(D, B, bo, bc, so, sc, P, c, "mt5_23203_Exp_ColorMETRO_Duplex", "H4", warm=30)


def X14358(D, c):
    """Exp_LeManTrend（mt5 14358，H4）：LeManTrend(13,21,34,EMA3)。Bulls 上穿 Bears 开多（平空），下穿开空（平多）；
    Bulls > Bears 平空，< 平多。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; f, s = lemantrend(B, 13, 21, 34, 3); fp, sp = sh(f), sh(s)
    with np.errstate(invalid="ignore"):
        bo = (f > s) & (fp <= sp); so = (f < s) & (fp >= sp)
        sc = f > s; bc = f < s
    return exp_book(D, B, bo, so, bc, sc, P, c, "mt5_14358_Exp_LeManTrend", "H4", warm=45)


def X19913(D, c):
    """Percentage_Crossover_Channel_EA（mt5 19913，H1）：通道 Percent 50（中线 ±0.5%）。
    低价由下轨之上碰到/跌破下轨（j−1 低 > 下轨，j 低 ≤ 下轨）→ 平空开多；高价由上轨之下碰到/突破上轨 → 平多开空。无止损止盈。"""
    B = bars(D, H); up, md, dn = pcc_ind(B["c"].astype(float), 50.0)
    with np.errstate(invalid="ignore"):
        lo = (sh(B["l"]) > sh(dn)) & (B["l"] <= dn); so = (sh(B["h"]) < sh(up)) & (B["h"] >= up)
    ent = np.where(lo, 1, np.where(so, -1, 0)); ent[:5] = 0
    return run_book2(D, B, ent, so, lo, no_stops, 0, c, "mt5_19913_PercentCrossChannel", "H1")


def X17713(D, c):
    """Exp_ICHI_OSC（mt5 17713，H4）：ICHI_OSC(22, JJMA 5, 15) 颜色。颜色 ∈ {0,3} 且前一根 ∈ {1,2,4} → 开多；
    颜色 ∈ {0,3} → 平空；颜色 ∈ {1,4} 且前一根 ∈ {0,1,3} → 开空；颜色 ∈ {1,4} → 平多。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; _, col = ichi_osc(B, 22, 4, 5, 15); p = sh(col)
    up = np.isin(col, [0, 3]); dn = np.isin(col, [1, 4])
    bo = up & np.isin(p, [2, 1, 4]); so = dn & np.isin(p, [0, 1, 3])
    return exp_book(D, B, bo, so, dn, up, P, c, "mt5_17713_Exp_ICHI_OSC", "H4", warm=140)


def X20943(D, c):
    """Exp_SilverTrend_Duplex（mt5 20943，H4，多空两套）：SilverTrend(9,3) 彩色 K 线。
    多：颜色 <2 且前一根 >1 开多，颜色 >2 平多；空：颜色 >2 且前一根 >0 开空（源码写成 >0，照字面），颜色 <2 平空。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; col = silvertrend_colors(B, 9, 3); p = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col < 2) & (p > 1); bc = col > 2
        so = (col > 2) & (p > 0); sc = col < 2
    return duplex_book(D, B, bo, bc, so, sc, P, c, "mt5_20943_Exp_SilverTrend_Duplex", "H4", warm=15)


def X22882(D, c):
    """Exp_RJTX_Matches_Smoothed_Duplex（mt5 22882，H4，多空两套）：SMA12(收) > 10 根前的 SMA12(开) → 多头状态，否则空头。
    多：多头状态且无多单 → 开多，空头状态 → 平多；空：对称。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; up, dn = rjtx_state(B, 10, 0, 12, 15)
    return duplex_book(D, B, up, dn, dn, up, P, c, "mt5_22882_Exp_RJTX_Duplex", "H4", warm=30)


def X17054(D, c):
    """Exp_RSIOMA（mt5 17054，H4，模式 HistDisposition）：源码把颜色缓冲（缓冲 1，0–4）当信号线读，照字面：
    RSIOMA 上穿「颜色值」（j RSI > 颜色、j−1 RSI ≤ 颜色）开多，RSI > 颜色 平空；下穿开空，RSI < 颜色 平多。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; R, col = rsioma(B, 14, 1); Rp, cp = sh(R), sh(col)
    with np.errstate(invalid="ignore"):
        bo = (R > col) & (Rp <= cp); so = (R < col) & (Rp >= cp)
        sc = R > col; bc = R < col
    return exp_book(D, B, bo, so, bc, sc, P, c, "mt5_17054_Exp_RSIOMA", "H4", warm=40)


def _brake(D, c, kind, a, bpts, shpts, ea):
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    st = brake_ind(B["h"], B["l"], np.nan_to_num(P, nan=0.0), kind, a, bpts, shpts, 15)
    p = sh(st)
    with np.errstate(invalid="ignore"):
        bo = (st == 1) & (p == 0); so = (st == 0) & (p == 1)
        sc = st == 1; bc = st == 0
    return exp_book(D, B, bo, so, bc, sc, P, c, ea, "H4", warm=20)


def X1100(D, c):
    """Exp_BrakeExp（mt5 1100，H4）：BrakeExp(A 3, B 1)：曲线 = (e^(0.3n)−1)×1 个 5 位点。转多那根开多（平空），转空那根开空（平多）；
    多头模式平空，空头模式平多。止损 100 / 止盈 200 点。"""
    return _brake(D, c, 0, 0.3, 1.0, 0.0, "mt5_1100_Exp_BrakeExp")


def X1101(D, c):
    """Exp_BrakeParb（mt5 1101，H4）：BrakeParb(A 1.5, B 1, 偏移 10)：曲线 = n^1.5 × 24 个 5 位点（B×_Point×H4 秒数×0.1/60），
    转向时起点价外移 10 个 5 位点。信号同 1100。"""
    return _brake(D, c, 1, 1.5, 24.0, 10.0, "mt5_1101_Exp_BrakeParb")


def _last_arrow_book(D, B, P, buy, sell, c, ea, tf, warm):
    """ReOpen 模板（17065；17064 同模板）：箭头开仓并平反向；没有新箭头时，往回找最近一个箭头，买箭头 → 平空、卖箭头 → 平多。
    同向盈利加仓（ReOpen，每 300 点、最多 10 次）不做，按单仓只测信号。"""
    n = len(buy); state = np.zeros(n); s = 0
    for i in range(n):
        if buy[i]: s = 1
        elif sell[i]: s = -1
        state[i] = s
    return exp_book(D, B, buy, sell, state == -1, state == 1, P, c, ea, tf, warm)


def X17065(D, c):
    """Exp_SilverTrend_Signal_ReOpen（mt5 17065，H4）：SilverTrend_Signal(9,3) 箭头；加仓部分省略。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; buy, sell = silvertrend_signal(B, 9, 3)
    return _last_arrow_book(D, B, P, buy, sell, c, "mt5_17065_Exp_SilverTrend_Signal_ReOpen", "H4", 20)


def X16993(D, c):
    """Exp_Zonal_Trading（mt5 16993，H4）：AO 和 AC 颜色都绿（上升）→ 开多；都红 → 开空；任一红 → 平多；任一绿 → 平空。
    状态型：空仓且条件仍成立，下一根再开（每根同向最多一次）。止损 100 / 止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; _, ca = ao_color(B); _, cc = ac_color(B)
    T = np.where(ca == 0, 1, np.where(ca == 1, -1, 0)); T_ = np.where(cc == 0, 1, np.where(cc == 1, -1, 0))
    bo = (T > 0) & (T_ > 0); so = (T < 0) & (T_ < 0)
    bc = (T < 0) | (T_ < 0); sc = (T > 0) | (T_ > 0)
    return exp_book(D, B, bo, so, bc, sc, P, c, "mt5_16993_Exp_Zonal_Trading", "H4", warm=45)


def X15545(D, c):
    """Exp_trend_arrows（mt5 15545，H1）：trend_arrows(15,1)：买箭头开多（平空），卖箭头开空（平多）；
    TrendUp 非 0 平空，TrendDown 非 0 平多。止损 100 / 止盈 200 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; G = bars(D, 4 * H, SRV)
    tu, td, su, sd = trend_arrows(B, G, 15)
    return exp_book(D, B, su, sd, (td != 0) | sd, (tu != 0) | su, P, c, "mt5_15545_Exp_trend_arrows", "H1", warm=80)


def X18448(D, c):
    """Exp_NRTR_ATR_STOP（mt5 18448，H1）：NRTR_ATR_STOP(ATR 20, 系数 2)：买箭头（缓冲 2）开多并平空、卖箭头（缓冲 3）开空并平多；
    上线（缓冲 0）非 0 平空，下线（缓冲 1）非 0 平多。止损 100 / 止盈 200 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; A = atr(B, 20)
    Up, Dn, Up1, Dn1 = nrtr_atr_stop(B["h"], B["l"], np.nan_to_num(A, nan=0.0), 2.0, 21)
    bo = Up1 != 0; so = Dn1 != 0
    return exp_book(D, B, bo, so, (Dn != 0) | so, (Up != 0) | bo, P, c, "mt5_18448_Exp_NRTR_ATR_STOP", "H1", warm=30)


FUNCS = [X315, X16709, X15214, X19829, X19487, X23279, X23203, X14358, X19913, X17713, X20943, X22882,
         X17054, X1100, X1101, X17065, X16993, X15545, X18448]
