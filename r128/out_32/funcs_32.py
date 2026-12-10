# -*- coding: utf-8 -*-
"""第 32 批：list_32.json 里能翻成规则的 EA。规则见 rules_32.md，全部 25 个的去留见 triage_32.json。
本批用到的自定义指标都翻在这里（每个指标一个函数，EA 函数调用它）：
Arrows&Curves、i-Regr（MT5 版）、FlatTrend、RSI_Slowdown、ChandelExitSign、Fractal_ADX_Cloud、Fractal_WPR、KDJ、
PFE、AdaptiveRenko、TrendManager、T3MA-ALARM、The_20s_v020、wajdyss_Ichimoku_Candle、XDPO_Histogram、
BykovTrend_V2、ColorX2MA、AFStar、Color_PEMA_Envelopes_Digit_System、Bezier、ColorJJRSX，
以及 MQL5 向导 K 线形态库（直接复用第 28 批 candle_patterns / wizard_book 的写法）。"""
from smooth import *          # xma / jjma / jurx / get_start_bars / price_series 等（先导入 smooth，再导入 eng，让 eng 的 sma/ema 生效）
import smooth as SM
from eng import *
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


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def nz(x): return np.nan_to_num(np.asarray(x, float), nan=0.0)


def srv_hour(t):
    """服务器时间（UTC+2）的小时。"""
    return ((np.asarray(t) + SRV) // H) % 24


def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()


def last_min(B, n):
    """每根 K 线最后一分钟在 1 分钟数组里的下标。"""
    f = B["first"]; return np.r_[f[1:] - 1, n - 1]


def P_of(D, B, tf):
    """1 点（4 位报价 pip）对应的价格，取信号那根 K 线收盘时的 ATR14 ÷ PTS[周期]。
    H6、D1 没有自己的 PTS，按 GUIDE「D1 用 H1 的点」：取该 K 线最后一根已收盘 H1 的 ATR14 ÷ 12。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    B1 = bars(D, H); P1 = atr(B1, 14) / PTS["H1"]
    idx = np.searchsorted(B1["first"], last_min(B, len(D["t"])), "right") - 1
    return P1[idx]


def htf_index(Bsmall, Bbig, n):
    """小周期第 j 根收盘（= 第 j+1 根开盘）那一刻，大周期最后一根已收盘 K 线的下标（没有为 −1）。"""
    t_close = last_min(Bsmall, n) + 1                       # 第 j 根收盘后的第一分钟
    k = np.searchsorted(Bbig["first"], t_close, "right") - 1  # 这一分钟所在的大周期 K 线
    return k - 1


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = np.asarray(up, bool); dn = np.asarray(dn, bool)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()   # j 之前最近的箭头方向
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


@njit(cache=False)
def simt(o, h, l, s, cap, d, e, sl, tp, act, trail, step):
    """1 分钟逐笔，MT5 式移动止损：浮盈 > act 且 止损比 价−(trail+step) 更差 → 止损 = 价−trail（空单对称，空单无止损也移）。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            px = h[m]
            if trail > 0 and px - e > act and sl < px - (trail + step): sl = px - trail
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            px = l[m]
            if trail > 0 and e - px > act and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def book(D, B, ent, exl, exs, stops, c, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, noreverse=False, trail=None):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组（同一根可能两边都平）。
    ent[j]=±1：第 j 根收盘出信号、第 j+1 根开盘进；exl[j]/exs[j]：第 j 根收盘出信号、第 j+1 根开盘平（只认 ≥ 进场那根的信号）。
    noreverse=True：信号平仓的那一笔报价不再开新单（源码平仓和开仓不在同一次 start/OnTick 里）。
    trail(j) → (启动浮盈, 移动距离, 步长)：用 simt（MT5 式移动止损）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        if trail is None:
            m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, 0, False)
        else:
            a_, t_, st_ = trail(j)
            if not (np.isfinite(a_) and np.isfinite(t_)): continue
            m, px, why = simt(o, h, l, s, cap, d, o[s], sl, tp, a_, t_, st_)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why))
        free_at = m + 1 if (why != 0 or noreverse) else m
    return out


def exp_book(D, B, bo, so, bc, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN):
    """Exp_ 系列（TradeAlgorithms 净额账户）：每品种一个仓位；第 j 根收盘算出四个标志，第 j+1 根开盘先平后开；
    同向已有仓不开，反向仓没被平掉也不开。StopLoss_/TakeProfit_ 1000/2000 点（5 位）= 100/200 个 4 位点。"""
    bo = np.asarray(bo, bool).copy(); so = np.asarray(so, bool).copy()
    bc = np.asarray(bc, bool).copy(); sc = np.asarray(sc, bool).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return book(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), c, ea, tf, maxhold=maxhold)


def two_books(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200):
    """多空两个魔术号各自独立（_M 版函数）：多单本子只看开多/平多，空单本子只看开空/平空。"""
    bo = np.asarray(bo, bool).copy(); so = np.asarray(so, bool).copy()
    bo[:warm] = False; so[:warm] = False
    z = np.zeros(len(bo), bool)
    a = book(D, B, np.where(bo, 1, 0), np.asarray(bc, bool), z, stopsP(P, slp, tpp, 0), c, ea, tf)
    b = book(D, B, np.where(so, -1, 0), z, np.asarray(sc, bool), stopsP(P, slp, tpp, 0), c, ea, tf)
    return sorted(a + b, key=lambda x: x["s"])


# =====================================================================================
# MT5 口径的内置指标
# =====================================================================================
@njit(cache=False)
def rsi_mt5(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前为 0。"""
    m = len(x); out = np.zeros(m); pos = 0.0; neg = 0.0
    if m <= n: return out
    sp = 0.0; sn = 0.0
    for i in range(1, n + 1):
        d = x[i] - x[i - 1]
        if d > 0: sp += d
        else: sn -= d
    pos = sp / n; neg = sn / n
    out[n] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    for i in range(n + 1, m):
        d = x[i] - x[i - 1]
        pos = (pos * (n - 1) + (d if d > 0 else 0.0)) / n
        neg = (neg * (n - 1) + (-d if d < 0 else 0.0)) / n
        out[i] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    return out


@njit(cache=False)
def _ema0(x, n):
    """MT5 ADX.mq5 里的 ExponentialMA 递推，前值从 0 开始。"""
    pr = 2.0 / (n + 1); out = np.zeros(len(x)); prev = 0.0
    for i in range(1, len(x)):
        prev = x[i] * pr + prev * (1 - pr); out[i] = prev
    return out


def adx_mt5(B, n):
    """MT5 ADX.mq5：+DM/−DM 只留大的一个（相等都为 0），各除以 TR×100，再 EMA(n) 成 +DI/−DI，DX 再 EMA(n) 成 ADX。"""
    h, l, c = B["h"], B["l"], B["c"]
    pdm = nz(np.maximum(h - sh(h), 0)); ndm = nz(np.maximum(sh(l) - l, 0))
    p2 = np.where(pdm > ndm, pdm, 0.0); n2 = np.where(ndm > pdm, ndm, 0.0)
    pc = sh(c); trv = nz(np.maximum(np.maximum(np.abs(h - l), np.abs(h - pc)), np.abs(l - pc)))
    safe = np.where(trv == 0, 1, trv)
    PD = np.where(trv != 0, 100 * p2 / safe, 0.0); ND = np.where(trv != 0, 100 * n2 / safe, 0.0)
    PDI = _ema0(PD, n); NDI = _ema0(ND, n); sm = PDI + NDI
    DX = np.where(sm != 0, 100 * np.abs(PDI - NDI) / np.where(sm == 0, 1, sm), 0.0)
    return _ema0(DX, n), PDI, NDI


@njit(cache=False)
def wpr_mt5(h, l, c, n):
    """MT5 WPR.mq5：−(最高−收)/(最高−最低)×100，最高最低含本根共 n 根；区间为 0 时沿用上一个值。"""
    m = len(c); out = np.full(m, np.nan); prev = -50.0
    for i in range(n - 1, m):
        hh = h[i]; ll = l[i]
        for k in range(1, n):
            if h[i - k] > hh: hh = h[i - k]
            if l[i - k] < ll: ll = l[i - k]
        if hh != ll: prev = -(hh - c[i]) * 100.0 / (hh - ll)
        out[i] = prev
    return out


def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / np.where(md == 0, np.nan, 0.015 * md)


# =====================================================================================
# MQL5 向导 K 线形态库（照抄第 28 批 out_28/funcs_28.py 的 candle_patterns / wizard_book，保持各批一致）
# v="A"：ACandlePatterns.mqh；v="B"：CandlePatterns.mqh。两版差别见 out_28/rules_28.md 开头。
# 第 j 根 = shift 1（向导 EA Expert_EveryTick=false，在新 K 线开盘用已收盘的 1、2、3 根）。
# =====================================================================================
def candle_patterns(B, ma_period, v="A"):
    O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    def s(x, k): return sh(x, k - 1) if k > 1 else x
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
    """CExpertSignal：direction = 权重1 ×(Long − Short)。direction ≥ 开仓阈值 → 开多；−direction ≥ 开仓阈值 → 开空；
    −direction ≥ 平仓阈值 → 平多；direction ≥ 平仓阈值 → 平空。反手 = 平仓与开仓同时成立（下一根开盘先平后开）。"""
    dr = (np.asarray(L, float) - np.asarray(S, float))
    ent = np.where(dr >= thr_open, 1, np.where(-dr >= thr_open, -1, 0)); ent[:warm] = 0
    ex = np.where(-dr >= thr_close, 1, np.where(dr >= thr_close, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, slp, tpp, 0), 0, c, ea, "H1")


def cross_up(x, lev): return (x > lev) & (sh(x) < lev)
def cross_dn(x, lev): return (x < lev) & (sh(x) > lev)


# =====================================================================================
# 自定义指标
# =====================================================================================
@njit(cache=False)
def _arrows_curves_k(h, l, c, SSP, Channel, Ch_Stop, relay):
    n = len(c); buy = np.zeros(n); sell = np.zeros(n)
    up = False; old = False; up2 = False; old2 = False
    start = SSP + 1 + relay - 1
    for i in range(start, n):
        Hh = h[i - relay]; Ll = l[i - relay]
        for k in range(relay, relay + SSP):
            if h[i - k] > Hh: Hh = h[i - k]
            if l[i - k] < Ll: Ll = l[i - k]
        smax = Hh - (Ll - Hh) * Channel / 100.0
        smin = Ll + (Hh - Ll) * Channel / 100.0
        smax2 = Hh - (Hh - Ll) * (Channel + Ch_Stop) / 100.0
        smin2 = Ll + (Hh - Ll) * (Channel + Ch_Stop) / 100.0
        C = c[i]
        if C < smin and C < smax and up2: up = False
        if C > smax and C > smin and (not up2): up = True
        if (C > smax2 or C > smin2) and (not up): up2 = False
        if (C < smin2 or C < smax2) and up: up2 = True
        if C < smin and C < smax and (not up2):
            sell[i] = Ll; up2 = True
        if C > smax and C > smin and up2:
            buy[i] = Hh; up2 = False
        if up != old and (not up): sell[i] = Ll
        if up != old and up: buy[i] = Hh
        old = up; old2 = up2
    return buy, sell


def ind_arrows_curves(B, SSP=20, Channel=0, Ch_Stop=30, relay=10):
    """Arrows&Curves.mq5（lukas1）：通道 = 往前错开 relay 根的 SSP 根最高/最低；顺序状态机给 Buy/Sell 箭头。
    返回 (BuyBuffer≠0, SellBuffer≠0)。注意指标缓冲 0 是 Sell、缓冲 1 是 Buy。"""
    b, s = _arrows_curves_k(B["h"], B["l"], B["c"], SSP, Channel, Ch_Stop, relay)
    return b != 0, s != 0


def regr_at(y, ends, nbars=250, degree=1, kstd=2.0):
    """i-Regr（MT5 版，16709 页面的 i-Regr.mq5，和 EA 调用参数一致）：把 ends[i] 当作 shift 0，
    对 y[ends−nbars .. ends]（共 nbars+1 个，n=0 为最新）做 n 的 degree 次最小二乘，
    返回 shift 0 处中线 fx、上轨 fx+sq、下轨 fx−sq，sq = kstd·sqrt(Σ残差²/(nbars+1))。"""
    w = nbars + 1; ends = np.asarray(ends); m = len(ends)
    fx = np.full(m, np.nan); sq = np.full(m, np.nan)
    nn = (w - 1) - np.arange(w)
    X = np.vander(nn / float(nbars), degree + 1, increasing=True)
    Q, _ = np.linalg.qr(X); row0 = Q[w - 1]
    ok = np.flatnonzero(ends >= nbars); off = np.arange(w - 1, -1, -1)
    for a in range(0, len(ok), 20000):
        sel = ok[a:a + 20000]
        Wc = y[ends[sel][:, None] - off[None, :]]
        ref = Wc[:, -1:]; Wd = Wc - ref
        coef = Wd @ Q
        rss = np.maximum((Wd ** 2).sum(1) - (coef ** 2).sum(1), 0.0)
        fx[sel] = coef @ row0 + ref[:, 0]
        sq[sel] = np.sqrt(rss / w) * kstd
    return fx, fx + sq, fx - sq


def ind_flattrend(B):
    """FlatTrend.mq5：SAR(0.02,0.2) 在收盘下方且 +DI>−DI → 1（Buy）；SAR 下方且 +DI≤−DI → 3（End_Buy）；
    SAR 上方（≥收盘）且 +DI>−DI → 2（End_Sell）；SAR 上方且 +DI≤−DI → 0（Sell）。ADX 用 MT5 口径（14）。"""
    sar = psar(B["h"], B["l"], 0.02, 0.2); _, pdi, ndi = adx_mt5(B, 14)
    below = sar < B["c"]; up = pdi > ndi
    return np.where(below, np.where(up, 1, 3), np.where(up, 2, 0))


def ind_rsi_slowdown(B, RSIPeriod=2, LevelMax=90, LevelMin=10):
    """RSI_Slowdown.mq5（SeekSlowdown=true）：RSI ≥ 90 且 |RSI(前一根) − RSI| < 1 → 买箭头；RSI ≤ 10 且同样「放缓」→ 卖箭头。"""
    r = rsi_mt5(B["c"], RSIPeriod); dr = np.abs(sh(r) - r)
    with np.errstate(invalid="ignore"):
        buy = (r >= LevelMax) & (dr < 1); sell = (r <= LevelMin) & (dr < 1)
    buy[:16] = False; sell[:16] = False
    return buy, sell


@njit(cache=False)
def _chandel_k(h, l, c, A, RangePeriod, Shift, start):
    n = len(c); buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_)
    direction = 0; Up1 = 0.0; Dn1 = 0.0
    for i in range(start, n):
        hh = -1e300; ll = 1e300
        for k in range(Shift, Shift + RangePeriod):
            if h[i - k] > hh: hh = h[i - k]
            if l[i - k] < ll: ll = l[i - k]
        HH0 = hh - A[i]; LL0 = ll + A[i]
        if direction >= 0:
            if c[i] < HH0:
                direction = -1; Up = LL0; Dn = HH0
            else:
                Up = HH0; Dn = LL0
        else:
            if c[i] > LL0:
                direction = 1; Dn = LL0; Up = HH0
            else:
                Up = LL0; Dn = HH0
        if Dn1 <= Up1 and Dn > Up: buy[i] = True
        if Dn1 >= Up1 and Dn < Up: sell[i] = True
        Up1 = Up; Dn1 = Dn
    return buy, sell


def ind_chandel(B, RangePeriod=15, Shift=1, ATRPeriod=14, MultipleATR=4):
    """ChandelExitSign.mq5：HH0 = 前 15 根（不含本根）最高 − 4×ATR14，LL0 = 前 15 根最低 + 4×ATR14，
    direction 状态机给出 Up/Dn，Dn 由 ≤Up 变 >Up → 买箭头，反之 → 卖箭头。"""
    A = nz(atr(B, ATRPeriod)) * MultipleATR
    start = max(max(ATRPeriod, RangePeriod + Shift) + 1, 12)
    return _chandel_k(B["h"], B["l"], B["c"], A, RangePeriod, Shift, start)


@njit(cache=False)
def _fdi_speed(p, index, e_period, normal_speed):
    """Fractal_* 系列共用：价格路径分形维数 → 自适应周期 speed（MathRound 四舍五入，远离 0）。hurst ≤ 0 时返回 −1。"""
    g = e_period - 1
    pmax = 0.0; pmin = 9999999999.0
    for i in range(index - e_period + 1, index + 1):
        if p[i] > pmax: pmax = p[i]
        if p[i] < pmin: pmin = p[i]
    length = 0.0; prior = 0.0
    for k in range(0, g + 1):
        if pmax - pmin > 0.0:
            diff = (p[index - k] - pmin) / (pmax - pmin)
            if k > 0:
                length += np.sqrt((diff - prior) ** 2 + 1.0 / (e_period * e_period))
            prior = diff
    if length > 0.0:
        fdi = 1.0 + (np.log(length) + np.log(2.0)) / np.log(2.0 * g)
    else:
        fdi = 0.0
    hurst = 2.0 - fdi
    if hurst <= 0.0: return -1
    beta = (1.0 / hurst) / 2.0
    v = normal_speed * beta
    return int(np.floor(v + 0.5))


@njit(cache=False)
def _get_ema(period, index, arr):
    e = arr[index - period]; sf = 2.0 / (1.0 + period)
    for iii in range(period - 1, -1, -1):
        e = arr[max(index - iii, 0)] * sf + e * (1.0 - sf)
    return e


@njit(cache=False)
def _fractal_adx_k(h, l, c, e_period, normal_speed):
    n = len(c); PD = np.zeros(n); ND = np.zeros(n); TMP = np.zeros(n)
    dip = np.zeros(n); dim = np.zeros(n); adxv = np.zeros(n)
    start = max(e_period, normal_speed)
    for i in range(start, n):
        period = _fdi_speed(c, i, e_period, normal_speed)
        if period < 1 or i < period: continue          # 源码 index<period 时不更新（period≤0 时源码会越界，这里跳过）
        dP = max(h[i] - h[i - 1], 0.0); dN = max(l[i - 1] - l[i], 0.0)
        if dP > dN: dN = 0.0
        elif dP < dN: dP = 0.0
        else:
            dP = 0.0; dN = 0.0
        trv = max(max(abs(h[i] - l[i]), abs(h[i] - c[i - 1])), abs(l[i] - c[i - 1]))
        if trv != 0:
            PD[i] = 100.0 * dP / trv; ND[i] = 100.0 * dN / trv
        else:
            PD[i] = 0.0; ND[i] = 0.0
        dip[i] = _get_ema(period, i, PD); dim[i] = _get_ema(period, i, ND)
        s = dip[i] + dim[i]
        TMP[i] = 100.0 * abs((dip[i] - dim[i]) / s) if s != 0 else 0.0
        adxv[i] = _get_ema(period, i, TMP)
    return dip, dim, adxv


def ind_fractal_adx(B, e_period=30, normal_speed=30):
    """Fractal_ADX_Cloud.mq5：用 30 根收盘的分形维数算自适应周期 speed，再按 speed 算「窗口 EMA」版的 +DI/−DI/ADX。
    返回 (+DI, −DI)（指标缓冲 0、1）。"""
    dip, dim, _ = _fractal_adx_k(B["h"], B["l"], B["c"], e_period, normal_speed)
    return dip, dim


@njit(cache=False)
def _fractal_wpr_k(h, l, c, e_period, normal_speed):
    n = len(c); out = np.full(n, np.nan); prev = -50.0
    start = max(e_period, normal_speed)
    for i in range(start, n):
        period = _fdi_speed(c, i, e_period, normal_speed)
        if period < 1 or i < period: continue          # 源码返回 EMPTY_VALUE
        hh = 0.0; ll = 9999999999.0
        for k in range(i - period + 1, i + 1):
            if h[k] > hh: hh = h[k]
            if l[k] < ll: ll = l[k]
        res = hh - ll
        if res != 0: w = -(hh - c[i]) * 100.0 / res
        else: w = prev
        prev = w; out[i] = w
    return out


def ind_fractal_wpr(B, e_period=30, normal_speed=30):
    """Fractal_WPR.mq5：同样的自适应周期 speed，WPR = −(speed 根最高 − 收盘)/(最高 − 最低)×100。"""
    return _fractal_wpr_k(B["h"], B["l"], B["c"], e_period, normal_speed)


def ind_kdj(B, KdjPeriod=30, M1=3, M2=6):
    """kdj.mq4（senlin ge）：RSV = (C − 30 根最低)/(30 根最高 − 30 根最低)×100，K = SMA3(RSV)，D = SMA6(K)，KDC = K − D。
    同时给出「第 k 根开盘第一笔」时的 K0、KDC0（当前 K 线 高=低=收=开盘价，其余用已收盘值），供 at_open 用。"""
    Hh, L, C, O = B["h"], B["l"], B["c"], B["o"]
    hh = rmax(Hh, KdjPeriod); ll = rmin(L, KdjPeriod)
    with np.errstate(invalid="ignore", divide="ignore"):
        rsv = (C - ll) / (hh - ll) * 100
        K = sma(rsv, M1); Dd = sma(K, M2)
        hh0 = np.fmax(sh(rmax(Hh, KdjPeriod - 1)), O); ll0 = np.fmin(sh(rmin(L, KdjPeriod - 1)), O)
        rsv0 = (O - ll0) / (hh0 - ll0) * 100
        K0 = (rsv0 + sh(rsv, 1) + sh(rsv, 2)) / 3.0
        D0 = (K0 + sh(K, 1) + sh(K, 2) + sh(K, 3) + sh(K, 4) + sh(K, 5)) / 6.0
    return K, K - Dd, K0, K0 - D0


def ind_pfe(B, P, PfePeriod=5, XLength=5, XPhase=100):
    """PFE.mq5：pfe = (p − p[−5]) / (_Point + Σ|逐根差|)，再 JJMA(5, 相位 100) 平滑（begin = 6）。_Point = 0.1 个 4 位点。"""
    p = B["c"]; n = len(p); noise = 0.1 * nz(P)
    for k in range(PfePeriod):
        noise = noise + np.abs(sh(p, k) - sh(p, k + 1))
    with np.errstate(invalid="ignore", divide="ignore"):
        pfe = (p - sh(p, PfePeriod)) / noise
    b = PfePeriod + 1; pfe[:b] = 0.0; pfe = nz(pfe)
    return SM.xma(4, pfe, XLength, XPhase, begin=b)


@njit(cache=False)
def _adaptive_renko_k(c, vol, sens, start):
    n = len(c); upB = np.zeros(n); dnB = np.zeros(n); upT = np.zeros(n); dnT = np.zeros(n)
    Brick = max(0.0, sens[start]); Up = c[start]; Dn = c[start]; trend = 0
    for i in range(start, n):
        Hi = c[i]; Lo = c[i]
        vlt = max(vol[i], sens[i])
        if Hi > Up + Brick:
            if Brick != 0: Up += np.floor((Hi - Up) / Brick) * Brick
            Brick = vlt; Dn = Up - Brick
        if Lo < Dn - Brick:
            if Brick != 0: Dn -= np.floor((Dn - Lo) / Brick) * Brick
            Brick = vlt; Up = Dn + Brick
        upB[i] = Up; dnB[i] = Dn
        if upB[i - 1] < Up: trend = 1
        if dnB[i - 1] > Dn: trend = -1
        if trend > 0: upT[i] = Dn - Brick
        if trend < 0: dnT[i] = Up + Brick
    return upT, dnT


def ind_adaptive_renko(B, P, K=1.0, VltPeriod=10, WideMin=2):
    """AdaptiveRenko.mq5（ATR 模式、收盘价）：砖高 = max(K×ATR10, WideMin 点)；收盘超过上沿一整砖则上沿按整砖上移、
    砖高换成当前波动、下沿 = 上沿 − 砖；向下对称。上沿上移 → 趋势 +1，下沿下移 → −1。
    返回 (UpTrend 缓冲 2, DnTrend 缓冲 3)，非 0 表示该方向。WideMin 2 点 = 0.2 个 4 位点。"""
    vol = K * nz(atr(B, VltPeriod)); sens = WideMin * 0.1 * nz(P)
    return _adaptive_renko_k(B["c"], vol, sens, VltPeriod)


def ind_trend_manager(B, P, DVLimit=70, L1=23, L2=84):
    """TrendManager.mq5：diff = SMA23(收) − SMA84(收)；diff ≥ DVLimit 点 → 颜色 0；≤ −DVLimit 点 → 1；否则 3。DVLimit 70 点 = 7 个 4 位点。"""
    pr = B["c"]; f = SM.xma(0, pr, L1, 15, begin=0); s = SM.xma(0, pr, L2, 100, begin=0)
    d = f - s; lim = DVLimit * 0.1 * P
    with np.errstate(invalid="ignore"):
        col = np.where(d >= lim, 0, np.where(d <= -lim, 1, 3))
    return col


def ind_t3ma(B, MAPeriod=4):
    """T3MA-ALARM.mq5（1150 页面，Integer）：EMA4(收) 再做一次 EMA4；方向由升转降 → 卖箭头，由降转升 → 买箭头。"""
    m = ema(ema(B["c"], MAPeriod), MAPeriod); n = len(m)
    d = np.zeros(n)
    for i in range(2, n):
        d[i] = d[i - 1]
        if m[i] > m[i - 1]: d[i] = 1
        if m[i] < m[i - 1]: d[i] = -1
    buy = (d == 1) & (sh(d) == -1); sell = (d == -1) & (sh(d) == 1)
    return buy, sell


def ind_the20s(B, P, Level=100, Ratio=0.2):
    """The_20s_v020.mq5（MODE_1，Direct=false）：前一根开在上 20%、收在下 20%，本根最低 ≤ 前低 − Level 点 → 卖箭头；
    否则前一根开在下 20%、收在上 20%，本根最高 ≥ 前高 + Level 点 → 买箭头。Level 100 点 = 10 个 4 位点。"""
    O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    rng = sh(Hh) - sh(L); top = sh(Hh) - rng * Ratio; bot = sh(L) + rng * Ratio; dl = Level * 0.1 * P
    with np.errstate(invalid="ignore"):
        sell = (sh(O) >= top) & (sh(C) <= bot) & (L <= sh(L) - dl)
        buy = ~sell & (sh(O) <= bot) & (sh(C) >= top) & (Hh >= sh(Hh) + dl)
    sell[:15] = False; buy[:15] = False
    return buy, sell


def ind_wajdyss(B, Kijun=26):
    """wajdyss_Ichimoku_Candle.mq5：kijun = (26 根最高 + 26 根最低)/2（含本根）；收 > kijun → 3（阳）/2（阴）；
    收 < kijun → 0（阴）/1（阳）；收 = kijun 时源码不赋值，这里沿用上一根颜色。"""
    O, C = B["o"], B["c"]
    kj = (rmax(B["h"], Kijun) + rmin(B["l"], Kijun)) / 2
    col = np.full(len(C), np.nan)
    with np.errstate(invalid="ignore"):
        col = np.where(C > kj, np.where(C >= O, 3.0, 2.0), np.where(C < kj, np.where(C <= O, 0.0, 1.0), np.nan))
    col = pd.Series(col).ffill().fillna(0).to_numpy()
    return col


def ind_xdpo(B, L1=12, P1=15, L2=5, P2=15):
    """XDPO_Histogram.mq5：diff = 收 − SMA12(收)，再 JJMA(5, 相位 15) 平滑（begin = GetStartBars(SMA,12) = 12）。"""
    pr = B["c"]; x1 = SM.xma(0, pr, L1, P1, begin=0); diff = pr - x1
    b = SM.get_start_bars(0, L1, P1); diff = np.where(np.isfinite(diff), diff, 0.0)
    return SM.xma(4, diff, L2, P2, begin=b)


def ind_bykov(B, RISK=3, SSP=9):
    """BykovTrend_V2.mq5：K = 33 − RISK = 30；WPR9 < −70 → 趋势 −1，> −30 → +1（否则保持）；
    颜色：趋势 + → 0（阳）/1（阴），趋势 − → 4（阴）/3（阳），趋势 0 → 2。"""
    K = 33 - RISK; w = wpr_mt5(B["h"], B["l"], B["c"], SSP); n = len(w)
    tr_ = np.zeros(n); t = 0
    for i in range(SSP, n):
        if w[i] < -100 + K: t = -1
        if w[i] > -K: t = 1
        tr_[i] = t
    O, C = B["o"], B["c"]
    return np.where(tr_ > 0, np.where(O <= C, 0, 1), np.where(tr_ < 0, np.where(O >= C, 4, 3), 2))


def ind_color_x2ma(B, L1=12, P1=15, L2=5, P2=15):
    """ColorX2MA.mq5：SMA12(收) 再 JJMA(5, 相位 15)（第二级 begin = 12）；颜色 1 = 上升、2 = 下降、0 = 持平。
    前 min_rates_total（12+30+1）根颜色按 0。"""
    pr = B["c"]; x1 = SM.xma(0, pr, L1, P1, begin=0)
    b = SM.get_start_bars(0, L1, P1); x1f = np.where(np.isfinite(x1), x1, 0.0)
    x2 = SM.xma(4, x1f, L2, P2, begin=b)
    with np.errstate(invalid="ignore"):
        col = np.where(sh(x2) < x2, 1, np.where(sh(x2) > x2, 2, 0))
    col[:b + SM.get_start_bars(4, L2, P2) + 1] = 0
    return x2, col


@njit(cache=False)
def _afstar_k(o, h, l, c):
    n = len(c); buyA = np.zeros(n, np.bool_); sellA = np.zeros(n, np.bool_); tv = np.zeros(n)
    Sell1_prev = 0; Buy1_prev = 0; Sell2_prev = 0.0; Buy2_prev = 999999999.0; WPR_prev = -50.0
    x1 = 67.0 + 1.0; x2 = 33.0 - 1.0; value10 = 3.0 + 1.0 * 2.0      # 只有 RiskCnt=StartRisk=1 这一次（源码是 if 不是 while）
    for i in range(11, n):
        tv[i] = 0.0
        # 均线交叉扫描（Slow 8..9、Fast 3..3.5 步长 0.2）：fast−slow 的符号只取决于 c[i]−c[i−1] 和 c[i−1]−c[i−2]，等价于下面两行
        Buy1 = 1 if (c[i - 1] < c[i - 2] and c[i] > c[i - 1]) else 0
        Sell1 = 1 if (c[i - 1] > c[i - 2] and c[i] < c[i - 1]) else 0
        Sell2 = 0.0; Buy2 = 0.0
        avg = 0.0
        for k in range(0, 10): avg += abs(h[i - k] - l[i - k])
        Range = avg / 10.0
        mro2 = False
        for k in range(0, 6):
            if abs(c[i - k - 3] - c[i - k]) >= Range * 4.6:
                mro2 = True; break
        per = 4 if mro2 else int(value10)
        hh = h[i]; ll = l[i]
        for k in range(1, per):
            if h[i - k] > hh: hh = h[i - k]
            if l[i - k] < ll: ll = l[i - k]
        res = hh - ll
        if res != 0: W = -(hh - c[i]) * 100.0 / res
        else: W = WPR_prev
        WPR_prev = W
        value2 = 100.0 - abs(W)
        tv[i] = value2
        if value2 < x2:
            i1 = 1
            while i - i1 > 0 and tv[i - i1] >= x2 and tv[i - i1] <= x1: i1 += 1
            if tv[i - i1] > x1: Sell2 = h[i] + Range * 0.5
        if value2 > x1:
            i1 = 1
            while i - i1 > 0 and tv[i - i1] >= x2 and tv[i - i1] <= x1: i1 += 1
            if tv[i - i1] < x2: Buy2 = l[i] - Range * 0.5
        b = (Buy1 > 0 and Buy2 > 0) or (Buy1 > 0 and Buy2_prev > 0) or (Buy1_prev > 0 and Buy2 > 0)
        s = (Sell1 > 0 and Sell2 > 0) or (Sell1 > 0 and Sell2_prev > 0) or (Sell1_prev > 0 and Sell2 > 0)
        if b and s:
            b = False; s = False
        buyA[i] = b; sellA[i] = s
        Sell1_prev = Sell1; Buy1_prev = Buy1; Sell2_prev = Sell2; Buy2_prev = Buy2
    return buyA, sellA


def ind_afstar(B):
    """AFStar.mq5：两部分同时（或相邻两根先后）成立才出箭头：(1) 一步「EMA」快慢线交叉（实质是收盘由降转升/由升转降）；
    (2) RiskCnt=1 的 WPR(4 或 5) 走出 32–68 区间：由 >68 区间直接（中间只隔 32–68 的根）跌到 <32 → 卖，反之 → 买。"""
    return _afstar_k(B["o"], B["h"], B["l"], B["c"])


def ind_pema_env(B, P, EmaLength=50.01, Deviation=0.1, Shift=1, Digit=2):
    """Color_PEMA_Envelopes_Digit_System.mq5：8 级串联 EMA(50.01) 组合成 PEMA（系数 8,−28,56,−70,56,−28,8,−1），
    按 _Point×10^Digit（= 10 个 4 位点）取整；上轨 = PEMA×1.001，下轨 = PEMA×0.999；
    收盘 > 前 Shift 根的上轨 → 颜色 4（阳）/3（阴），收盘 < 前一根下轨 → 0（阴）/1（阳），否则 2。"""
    x = B["c"]; r = [None] * 9; r[0] = x
    for k in range(1, 9):
        prev = r[k - 1] if k == 1 else np.where(np.isfinite(r[k - 1]), r[k - 1], 0.0)
        r[k] = SM.ema(prev, EmaLength, begin=k - 1)
    pema = 8 * r[1] - 28 * r[2] + 56 * r[3] - 70 * r[4] + 56 * r[5] - 28 * r[6] + 8 * r[7] - r[8]
    g = 10.0 * P
    with np.errstate(invalid="ignore"):
        pema = g * np.round(pema / g)
    up = (1 + Deviation / 100.0) * pema; dn = (1 - Deviation / 100.0) * pema
    O, C = B["o"], B["c"]
    with np.errstate(invalid="ignore"):
        col = np.where(C > sh(up, Shift), np.where(O <= C, 4, 3), 2)
        col = np.where(C < sh(dn, Shift), np.where(O > C, 0, 1), col)
    col[:Shift + 2] = 2
    return col


def ind_bezier(B, BPeriod=8, T=0.5):
    """Bezier.mq5：加权价 (2C+H+L)/4 的 8 阶 Bernstein 加权和 Σ C(8,i) t^i (1−t)^(8−i) p[−i]，t = 0.5。"""
    from math import comb
    p = (2 * B["c"] + B["h"] + B["l"]) / 4.0; r = np.zeros(len(p))
    for i in range(BPeriod + 1):
        r = r + nz(sh(p, i)) * comb(BPeriod, i) * T ** i * (1 - T) ** (BPeriod - i)
    r[:BPeriod + 1] = np.nan
    return r


def ind_jjrsx(B, P, JurXPeriod=8, JMAPeriod=3, JMAPhase=100, HighLevel=100, LowLevel=-100):
    """ColorJJRSX.mq5：dP = 收 − 前收（为 0 时绝对值用 _Point = 0.1 个 4 位点）；RSX = 100×JurX8(dP)/JurX8(|dP|)，
    再 JJMA(3, 相位 100)；颜色：上升 → 4（>HighLevel）或 3，下降 → 0（<LowLevel）或 1，持平 → 2。
    EA 传 HighLevel=100、LowLevel=−100。"""
    p = B["c"]; d = nz(p - sh(p)); a = np.abs(d); a = np.where(a == 0, 0.1 * nz(P), a)
    d[0] = 0.0; a[0] = 0.0
    up = SM.jurx(d, JurXPeriod, begin=1); dn = SM.jurx(a, JurXPeriod, begin=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = 100 * up / dn
    r = np.where(np.isfinite(r), r, 0.0)
    jj = SM.jjma(r, JMAPeriod, JMAPhase, begin=2)
    pj = sh(jj)
    with np.errstate(invalid="ignore"):
        col = np.where(jj > pj, np.where(jj > HighLevel, 4, 3), np.where(jj < pj, np.where(jj < LowLevel, 0, 1), 2))
    col[:2 + 30 + 1] = 2
    return col


# =====================================================================================
# 各 EA
# =====================================================================================
def X311(D, c):
    """Expert_ABH_BH_CCI（mt5 311，H1）：牛/熊孕线 + CCI(11)；向导投票 开 40 / 平 20，无止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; pt = candle_patterns(B, 5, "A")
    cc = cci_x(B["c"], 11); pc = sh(cc)
    with np.errstate(invalid="ignore"):
        L = np.where(pt["bull_har"] & (cc < -50), 80, 0)
        L = np.where(((cc > -80) & (pc < -80)) | ((cc < 80) & (pc > 80)), 40, L)
        S = np.where(pt["bear_har"] & (cc > 50), 80, 0)
        S = np.where(((cc < 80) & (pc > 80)) | ((cc < -80) & (pc > -80)), 40, S)
    return wizard_book(D, B, L, S, 40, 20, P, 0, 0, c, "mt5_311_BH_BH_CCI", warm=40)


def X19643(D, c):
    """Arrows and Curves EA（mt5 19643，H1）：EA 把指标缓冲 0（Sell 箭头）当买、缓冲 1（Buy 箭头）当卖——照字面。
    空仓时开单，持仓时反向「需要」只平仓不反手；止损止盈各 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    ab, asl = ind_arrows_curves(B)
    need_buy = asl; need_sell = ab & ~asl
    ent = np.where(need_buy, 1, np.where(need_sell, -1, 0)); ent[:40] = 0
    return book(D, B, ent, need_sell, need_buy, stopsP(P, 50, 50, 0), c, "mt5_19643_ArrowsCurves", "H1", noreverse=True)


def X19110(D, c):
    """Multi Time Frame Trader（mt5 19110）：i-Regr(线性, 2σ, 250) 在 M1/M5/H1 上。每根 M5 收盘判断：
    H1 斜率 < 0 且 M5 最高 ≥ M5 上轨 且 该 M5 最后一根 M1 最高 ≥ M1 上轨 → 卖，止损 = 进场 + (上轨−中线)/2，止盈 = M5 中线；
    做多对称。多空两本独立（对冲账户、各自只持一单），无信号平仓。"""
    n = len(D["t"]); B = bars(D, 5 * MIN); B1 = bars(D, H)
    lm = last_min(B, n); N5 = len(B["c"])
    mid5, top5, bot5 = regr_at(B["c"], np.arange(N5))
    mid1, top1, bot1 = regr_at(D["c"], lm)
    # H1：shift 0 是当前未完成的 H1（收盘价 = 此刻价格 c[lm]），shift 1..250 是已收盘 H1
    hcur = np.searchsorted(B1["first"], lm, "right") - 1
    C1 = B1["c"]; wts = 125.0 - np.arange(250)        # 窗口 C1[h−250..h−1] 第 pos 个元素对应 n = 250−pos，权重 n−125
    R = np.full(len(C1) + 1, np.nan)
    if len(C1) >= 250:
        W = np.lib.stride_tricks.sliding_window_view(C1, 250)
        R[250:250 + len(W)] = W @ wts
    Sx = np.full(N5, np.nan); okh = hcur >= 250
    Sx[okh] = R[hcur[okh]] + (0 - 125.0) * D["c"][lm[okh]]
    slope = -250.0 * Sx                                   # 同号于 fx(0) − fx(250)（分母为正常数，省略）
    with np.errstate(invalid="ignore"):
        sell = (slope < 0) & (B["h"] >= top5) & (D["h"][lm] >= top1)
        buy = (slope > 0) & (B["l"] <= bot5) & (D["l"][lm] <= bot1)

    def st(j, d, e):
        if d < 0:
            tp = mid5[j]; sl = e + (top5[j] - mid5[j]) / 2.0
            return (sl, tp, 0.0) if tp < e else (np.nan, 0.0, 0.0)     # 止盈在进场价上方会被拒单
        tp = mid5[j]; sl = e - (mid5[j] - bot5[j]) / 2.0
        return (sl, tp, 0.0) if tp > e else (np.nan, 0.0, 0.0)
    z = np.zeros(N5, bool)
    a = book(D, B, np.where(buy, 1, 0), z, z, st, c, "mt5_19110_MTF_iRegr", "M5")
    b = book(D, B, np.where(sell, -1, 0), z, z, st, c, "mt5_19110_MTF_iRegr", "M5")
    return sorted(a + b, key=lambda x: x["s"])


def X21929(D, c):
    """Flat Trend EA（mt5 21929，H1）：FlatTrend 状态 Buy → 开多、平空；Sell → 开空、平多；End_* → 多空都平。
    只在服务器 10:00–18:59 开新单；止损止盈 50 点，移动止损 5 点（浮盈 > 10 点启动，步长 5 点）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; col = ind_flattrend(B)
    hr = srv_hour(np.r_[B["t"][1:], B["t"][-1] + H])     # 第 j+1 根开盘的服务器小时
    ok = (hr >= 10) & (hr < 19)
    ent = np.where((col == 1) & ok, 1, np.where((col == 0) & ok, -1, 0)); ent[:40] = 0
    exl = col != 1; exs = col != 0
    return book(D, B, ent, exl, exs, stopsP(P, 50, 50, 0), c, "mt5_21929_FlatTrend", "H1",
                trail=lambda j: (10 * P[j], 5 * P[j], 5 * P[j]))


def X16526(D, c):
    """Exp_RSI_Slowdown（mt5 16526，H6）：RSI(2) ≥ 90 且放缓 → 买（顺势）、平空；≤ 10 且放缓 → 卖、平多；
    无箭头时按最近一个箭头的方向平反向仓。止损 100 点、止盈 200 点。"""
    B = bars(D, 6 * H, SRV); P = P_of(D, B, "H6"); bu, se = ind_rsi_slowdown(B)
    exl, exs = arrow_close(bu, se)
    return exp_book(D, B, bu, se, exl, exs, P, c, "mt5_16526_RSI_Slowdown", "H6", warm=21)


def X17639(D, c):
    """Exp_ChandelExitSign_ReOpen（mt5 17639，H4）：ChandelExitSign 买/卖箭头开仓并平反向，无箭头按最近箭头平反向；
    顺势加仓（每 300 点加一单，最多 10 单）按单仓忽略。止损 100、止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; bu, se = ind_chandel(B)
    exl, exs = arrow_close(bu, se)
    return exp_book(D, B, bu, se, exl, exs, P, c, "mt5_17639_ChandelExitSign", "H4", warm=22)


def X17027(D, c):
    """Exp_Fractal_ADX_Cloud（mt5 17027，H4）：Fractal +DI 上穿 −DI → 开多，+DI > −DI → 平空；反之对称。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; dip, dim = ind_fractal_adx(B)
    pdp, pdm = sh(dip), sh(dim)
    with np.errstate(invalid="ignore"):
        up = dip > dim; dn = dip < dim
        bo = up & (pdp <= pdm); so = dn & (pdp >= pdm)
    return exp_book(D, B, bo, so, dn, up, P, c, "mt5_17027_Fractal_ADX_Cloud", "H4", warm=34)


def X7967(D, c):
    """AutoKdj（mt4 7967，D1）：新 K 线第一笔用 KDJ 的 shift 0（开盘价当收盘）和 shift 1 判断：
    空仓：KDC 由正转负 或 (KDC<0 且 K 下降) → 卖；KDC 由负转正 或 (KDC>0 且 K 上升) → 买；
    持仓：KDC 下穿 或 K 下降 → 平多；KDC 上穿 或 K 上升 → 平空（平仓那一笔不开新单）。止损 100 点（whichmethod=2），无止盈。"""
    B = bars(D, DAY, SRV); P = P_of(D, B, "D1"); K, KDC, K0, KDC0 = ind_kdj(B)
    Kp, KDCp = sh(K), sh(KDC)
    with np.errstate(invalid="ignore"):
        sell = ((KDCp > 0) & (KDC0 < 0)) | ((KDC0 < 0) & (Kp - K0 > 0))
        buy = ~sell & (((KDCp < 0) & (KDC0 > 0)) | ((KDC0 > 0) & (Kp - K0 < 0)))
        cl = ((KDCp > 0) & (KDC0 < 0)) | (Kp > K0)
        cs = ((KDCp < 0) & (KDC0 > 0)) | (Kp < K0)
    ent = at_open(np.where(buy, 1, np.where(sell, -1, 0))); ent[:40] = 0
    return book(D, B, ent, at_open(cl), at_open(cs), stopsP(P, 100, 0, 0), c, "mt4_7967_AutoKdj", "D1", noreverse=True)


def X16044(D, c):
    """Exp_PFE_Extr（mt5 16044，H4）：PFE(5, JJMA5 相位100) 上穿 +0.5 → 开多，> 0.5 → 平空；下穿 −0.5 → 开空，< −0.5 → 平多。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; v = ind_pfe(B, P); pv = sh(v)
    with np.errstate(invalid="ignore"):
        bo = (v > 0.5) & (pv <= 0.5); so = (v < -0.5) & (pv >= -0.5)
        bc = v < -0.5; sc = v > 0.5
    return exp_book(D, B, bo, so, bc, sc, P, c, "mt5_16044_PFE_Extr", "H4", warm=45)


def X22499(D, c):
    """Exp_AdaptiveRenko_Duplex（mt5 22499，H4）：多单本子：UpTrend 出现（前一根是 DnTrend）→ 开多，DnTrend 出现 → 平多；
    空单本子对称；两本独立。止损 100、止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; ut, dt = ind_adaptive_renko(B, P)
    u = ut != 0; d = dt != 0; pu = np.r_[False, u[:-1]]; pd_ = np.r_[False, d[:-1]]
    return two_books(D, B, u & pd_, d, d & pu, u, P, c, "mt5_22499_AdaptiveRenko_Duplex", "H4", warm=16)


def X21998(D, c):
    """Exp_TrendManager_Tm_Plus（mt5 21998，H4）：颜色变 0（快 SMA23 高于慢 SMA84 超过 7 点）→ 开多、平空；变 1 → 开空、平多。
    止损 2000/止盈 6000（5 位）= 200/600 点；持仓超过 12000 分钟平仓。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; col = ind_trend_manager(B, P); pc = sh(col.astype(float))
    bo = (col == 0) & (pc != 0); so = (col == 1) & (pc != 1)
    return exp_book(D, B, bo, so, col == 1, col == 0, P, c, "mt5_21998_TrendManager_Tm", "H4", warm=90,
                    slp=200, tpp=600, maxhold=12000)


def X17581(D, c):
    """T3MA（mt5 17581，H1）：T3MA-ALARM 买箭头（第 1 根）→ 买，卖箭头 → 卖；对冲账户，每个箭头各开一单，
    只靠止损 20 点、止盈 125 点出场（无信号平仓）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bu, se = ind_t3ma(B)
    ent = np.where(bu, 1, np.where(se, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros(len(ent), int), stopsP(P, 20, 125, 0), 0, c, "mt5_17581_T3MA", "H1", overlap=True)


def X2192(D, c):
    """Exp_The_20s_v020（mt5 2192，H1）：The_20s 买/卖箭头开仓并平反向，无箭头按最近箭头平反向。止损 100、止盈 200 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bu, se = ind_the20s(B, P)
    exl, exs = arrow_close(bu, se)
    return exp_book(D, B, bu, se, exl, exs, P, c, "mt5_2192_The_20s", "H1", warm=20)


def X21612(D, c):
    """Exp_wajdyss_Ichimoku_Candle_MMRec（mt5 21612，H1）：颜色由 <2 变 >1（收盘站上 kijun）→ 开多；颜色 <2 → 平多；
    空单对称；多空两个魔术号独立。按亏损减仓（MMRec）忽略。止损 100、止盈 200 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; col = ind_wajdyss(B); pc = sh(col)
    with np.errstate(invalid="ignore"):
        up = col > 1; dn = col < 2
        bo = up & (pc < 2); so = dn & (pc > 1)
    return two_books(D, B, bo, dn, so, up, P, c, "mt5_21612_wajdyss_Ichimoku", "H1", warm=32)


def X15294(D, c):
    """Exp_XDPO_Histogram（mt5 15294，H4）：XDPO 由降转升 → 开多，上升 → 平空；由升转降 → 开空，下降 → 平多。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; v = ind_xdpo(B)
    v0, v1, v2 = sh(v, 2), sh(v, 1), v
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        bo = rise & (v0 > v1); so = fall & (v0 < v1)
    return exp_book(D, B, bo, so, fall, rise, P, c, "mt5_15294_XDPO_Histogram", "H4", warm=48)


def X21216(D, c):
    """Exp_BykovTrend_ColorX2MA（mt5 21216，H4）：两套独立系统、四个魔术号：
    A（BykovTrend_V2）颜色 <2 且前一根 >1 → 开多，颜色 <2 → 平空；颜色 >2 且前一根 <3 → 开空，>2 → 平多；
    B（ColorX2MA）颜色变 1 → 开多、平空；变 2 → 开空、平多。各自止损 100、止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; ea = "mt5_21216_BykovTrend_ColorX2MA"
    ca = ind_bykov(B).astype(float); pa = sh(ca)
    with np.errstate(invalid="ignore"):
        A = two_books(D, B, (ca < 2) & (pa > 1), ca > 2, (ca > 2) & (pa < 3), ca < 2, P, c, ea, "H4", warm=14)
    _, cb = ind_color_x2ma(B); cb = cb.astype(float); pb = sh(cb)
    with np.errstate(invalid="ignore"):
        Bk = two_books(D, B, (cb == 1) & (pb != 1), cb == 2, (cb == 2) & (pb != 2), cb == 1, P, c, ea, "H4", warm=46)
    return sorted(A + Bk, key=lambda x: x["s"])


def X18783(D, c):
    """Exp_AFStar（mt5 18783，H4）：AFStar 买/卖箭头开仓并平反向，无箭头按最近箭头平反向。止损 100、止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; bu, se = ind_afstar(B)
    exl, exs = arrow_close(bu, se)
    return exp_book(D, B, bu, se, exl, exs, P, c, "mt5_18783_AFStar", "H4", warm=16)


def X18748(D, c):
    """Exp_Color_PEMA_Envelopes_Digit_System（mt5 18748，H4）：收盘突破上一根 PEMA 上轨（颜色 >2，前一根 <3）→ 开多、平空；
    跌破下轨（颜色 <2，前一根 >1）→ 开空、平多。止损 100、止盈 200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; col = ind_pema_env(B, P).astype(float); pc = sh(col)
    with np.errstate(invalid="ignore"):
        up = col > 2; dn = col < 2
        bo = up & (pc < 3); so = dn & (pc > 1)
    return exp_book(D, B, bo, so, dn, up, P, c, "mt5_18748_PEMA_Envelopes", "H4", warm=20)


def X16883(D, c):
    """Exp_Bezier_ReOpen（mt5 16883，H4）：Bezier 线由降转升 → 开多，上升 → 平空；反之对称。顺势加仓按单仓忽略。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; v = ind_bezier(B)
    v0, v1, v2 = sh(v, 2), sh(v, 1), v
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        bo = rise & (v0 > v1); so = fall & (v0 < v1)
    return exp_book(D, B, bo, so, fall, rise, P, c, "mt5_16883_Bezier", "H4", warm=16)


def X16673(D, c):
    """Exp_X2MA_JJRSX（mt5 16673，M30 进场 + H4 趋势）：H4 ColorX2MA 最近一根已收盘颜色 1 → 趋势多（平空），2 → 趋势空（平多）；
    M30 ColorJJRSX 颜色 >2 且前一根 <3（刚转升）且趋势多 → 开多；颜色 <2 且前一根 >1 且趋势空 → 开空。止损 100、止盈 200 点。"""
    B = bars(D, 30 * MIN); B4 = bars(D, 4 * H); n = len(D["t"]); P = atr(B, 14) / PTS["M30"]
    col = ind_jjrsx(B, P).astype(float); pc = sh(col)
    _, c4 = ind_color_x2ma(B4)
    k = htf_index(B, B4, n)
    tr4 = np.where(k >= 46, np.where(c4[np.maximum(k, 0)] == 1, 1, np.where(c4[np.maximum(k, 0)] == 2, -1, 0)), 0)
    with np.errstate(invalid="ignore"):
        bo = (tr4 > 0) & (col > 2) & (pc < 3); so = (tr4 < 0) & (col < 2) & (pc > 1)
    return exp_book(D, B, bo, so, tr4 < 0, tr4 > 0, P, c, "mt5_16673_X2MA_JJRSX", "M30", warm=40)


def X17006(D, c):
    """Exp_Fractal_WPR（mt5 17006，H1，DIRECT）：Fractal_WPR 上穿 −70 → 开多、平空；下穿 −30 → 开空、平多。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; w = ind_fractal_wpr(B); pw = sh(w)
    with np.errstate(invalid="ignore"):
        bo = (w > -70) & (pw <= -70); so = (w < -30) & (pw >= -30)
    return exp_book(D, B, bo, so, so, bo, P, c, "mt5_17006_Fractal_WPR", "H1", warm=70)


FUNCS = [X311, X19643, X19110, X21929, X16526, X17639, X17027, X7967, X16044, X22499, X21998, X17581,
         X2192, X21612, X15294, X21216, X18783, X18748, X16883, X16673, X17006]
