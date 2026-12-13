# -*- coding: utf-8 -*-
"""第 54 批：list_54.json 里能翻成规则的 EA。规则见 rules_54.md，全部 25 个的去留见 triage_54.json。
本批的自定义指标都翻在这里：SimpleBars（11429）、TrendMagic（6981）、SuperWoodiesCCI（1448）、JMASlope（1524）、
ADX_Smoothed（1294）、ADX_Cross_Hull_Style + UltraXMA（1469）、VolatilityPivot（2277）、BvsB（11415）、TrendValue（1223）、
XMUV + MUV_NorDIFF_Cloud（1676）、RSI Custom Smoothing（23199）、donchian_channel（20444）。
终端自带指标（MT5 口径）：iADX（EMA 平滑）、iCCI、iRSI（首值 SMA 种子 + Wilder）、iATR、iMA、iMACD（信号线 SMA）、iSAR。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效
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
    return np.r_[cond[1:], np.zeros(1, dtype=np.asarray(cond).dtype)]


def srv_hm(t):
    """服务器时间（UTC+2）一天里的分钟数。"""
    return ((np.asarray(t) + SRV) // MIN) % 1440


def srv_dow(t):
    """服务器时间星期几，0=周日 … 6=周六（1970-01-01 是周四）。"""
    return (((np.asarray(t) + SRV) // DAY) + 4) % 7


def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def _b(x): return np.asarray(x, bool)


def bar_of_minute(D, B):
    """每一分钟属于第几根 K 线。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


def recs(D, ea, coin, tf, arr, fin=TAKER):
    """numba 引擎输出 (s, m, d, e, px, why) 数组 → 交易记录。"""
    out = []
    for s, m, d, e, px, why in arr:
        out.append(rec(D, ea, coin, tf, int(s), int(m), int(d), float(e), float(px), int(why), fin=fin))
    return out


TFMS = {"M5": 5 * MIN, "M15": 15 * MIN, "M30": 30 * MIN, "H1": H, "H2": 2 * H, "H3": 3 * H, "H4": 4 * H,
        "H6": 6 * H, "H8": 8 * H, "H12": 12 * H, "D1": DAY}


def tf_bars(D, tf):
    """M5–H4 按 eng 默认（UTC 整点）；H2/H3/H6/H8/H12 按服务器零点对齐；D1 按服务器日。"""
    if tf == "D1":
        return bars(D, DAY, SRV)
    if tf in ("H2", "H3", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）的价格：M5–H4 = 本周期 ATR14/PTS；H2/H3/H6/H8/H12 = 该 K 线收盘时刻之前最后一根已收盘 H4 的 ATR14/25。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    Bb = bars(D, 4 * H); a = atr(Bb, 14) / PTS["H4"]; ms = 4 * H
    idx = np.searchsorted(Bb["t"] + ms, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, a[np.clip(idx, 0, None)], np.nan)


def last_closed_idx(tb, span, T):
    """周期 span 的 K 线开盘时间 tb；时刻 T 时最后一根已收盘 K 线的下标（没有为 −1）。"""
    return np.searchsorted(tb + span, T, "right") - 1


# =====================================================================================
# 公共引擎
# =====================================================================================
def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组（同一根可能同时平多和平空）。
    第 j 根收盘出信号，第 j+1 根开盘先平后开（平仓那一分钟可以进新单）。"""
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
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开；买卖同根都有时买优先。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo = _b(bo).copy(); so = _b(so).copy(); bc = _b(bc).copy(); sc = _b(sc).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold)


def arrow_lookback(up, dn):
    """箭头往前回溯：第 j 根之前（不含 j）最近一根有箭头的方向（同一根两种都有时先看买箭头），+1 / −1 / NaN。"""
    up = _b(up); dn = _b(dn)
    cur = np.where(up, 1.0, np.where(dn, -1.0, np.nan))
    return pd.Series(cur).ffill().shift(1).to_numpy()


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = _b(up); dn = _b(dn); s = arrow_lookback(up, dn)
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


@njit(cache=False)
def mg_step(o, h, l, m0, m1, d, e, sl, tp, trs, trd, trst):
    """逐分钟管理 [m0, m1)：先止损、再止盈，然后按本分钟最高/最低价更新移动止损
    （浮盈 > trs 时新止损 = 极值 − trd，比原止损好 trst 以上才移；trd≤0 关闭）。
    返回 (出场分钟 或 −1, 出场价, 原因, 新止损)。"""
    for m in range(m0, m1):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1, sl
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2, sl
            if trd > 0 and h[m] - e > trs:
                nw = h[m] - trd
                if nw > sl + trst: sl = nw
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1, sl
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2, sl
            if trd > 0 and e - l[m] > trs:
                nw = l[m] + trd
                if sl <= 0 or nw < sl - trst: sl = nw
    return -1, 0.0, 0, sl


@njit(cache=False)
def bar_mgmt(o, h, l, first, entB, exLB, exSB, slD, tpD, trsD, trdD, trstD, reent, maxhold):
    """在第 b 根开盘那一分钟：持仓时先查平仓标志（exLB 平多 / exSB 平空 / 超过最长持有），平了就在开盘价出场；
    空仓且 entB[b]≠0 就在开盘价进场（reent=False 时这一根刚平过仓就不进）；然后逐分钟查止损止盈和移动止损。
    slD/tpD/trsD/trdD/trstD 是第 b 根进场时用的价格距离（0 = 不设）。"""
    n = len(o); nb = len(first); res = np.zeros((nb + 5, 6)); k = 0
    pos = False; d = 0; e = 0.0; sl = 0.0; tp = 0.0; trs = 0.0; trd = 0.0; trst = 0.0; s = 0
    for b in range(1, nb):
        f = first[b]; nx = first[b + 1] if b + 1 < nb else n
        exited = False
        if pos:
            if (d > 0 and exLB[b]) or (d < 0 and exSB[b]) or (f - s >= maxhold):
                res[k, 0] = s; res[k, 1] = f; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[f]; res[k, 5] = 0; k += 1
                pos = False; exited = True
        if (not pos) and entB[b] != 0 and (reent or not exited):
            d = entB[b]; e = o[f]; s = f; pos = True
            sl = (e - d * slD[b]) if slD[b] > 0 else 0.0; tp = (e + d * tpD[b]) if tpD[b] > 0 else 0.0
            trs = trsD[b]; trd = trdD[b]; trst = trstD[b]
        if pos:
            m, px, why, sl = mg_step(o, h, l, f, nx, d, e, sl, tp, trs, trd, trst)
            if m >= 0:
                res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = why; k += 1
                pos = False
    if pos:
        res[k, 0] = s; res[k, 1] = n - 1; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[n - 1]; res[k, 5] = 0; k += 1
    return res[:k]


def run_bar_mgmt(D, B, entB, exLB, exSB, Pb, sl, tp, trs, trd, trst, reent, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """bar_mgmt 的包装：entB/exLB/exSB 按「第 b 根开盘」排列；Pb[b] 是第 b 根开盘时用的 1 点价格（= 第 b−1 根的 ATR 换算）；
    sl/tp/trs/trd/trst 是点数（标量或数组），0 = 不设。"""
    nb = len(B["first"])
    Pb = np.nan_to_num(np.asarray(Pb, float), nan=0.0)
    def arr(x): return np.broadcast_to(np.asarray(x, float), (nb,)) * Pb
    entB = np.asarray(entB, np.int64).copy(); entB[Pb <= 0] = 0
    res = bar_mgmt(D["o"], D["h"], D["l"], B["first"], entB, _b(exLB), _b(exSB),
                   arr(sl), arr(tp), arr(trs), arr(trd), arr(trst), reent, maxhold)
    return recs(D, ea, coin, tf, res)


def run_book_mg(D, B, ent, ex, P, slp, tpp, tr_start, tr_dist, tr_step, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """同 eng.run_book（单仓），出场用 mg_step（止损止盈 + 移动止损）；所有距离都是点数，乘信号那根的 P[j]。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        p = P[j]
        if not np.isfinite(p) or p <= 0: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n); e = o[s]
        m, px, why, _ = mg_step(o, h, l, s, cap, d, e, (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0,
                                tr_start * p, tr_dist * p, tr_step * p)
        if m < 0:
            m = cap if cap < n else n - 1; px = o[m]; why = 0
        out.append(rec(D, ea, coin, tf, s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


# =====================================================================================
# 终端自带指标（MT5 口径）
# =====================================================================================
@njit(cache=False)
def adx_mt5(h, l, c, n):
    """MT5 ADX.mq5：+DM/−DM 取较大者（相等都置 0），除以 TR×100，EMA(α=2/(n+1)) 平滑得 +DI/−DI；
    DX = 100|+DI−−DI|/(+DI+−DI)（和为 0 时 0），ADX = DX 的同样 EMA。第 0 根全为 0。返回 (ADX, +DI, −DI)。"""
    m = len(c); pdi = np.zeros(m); mdi = np.zeros(m); ad = np.zeros(m); pr = 2.0 / (n + 1.0)
    for i in range(1, m):
        tp = h[i] - h[i - 1]; tn = l[i - 1] - l[i]
        if tp < 0: tp = 0.0
        if tn < 0: tn = 0.0
        if tp > tn: tn = 0.0
        elif tp < tn: tp = 0.0
        else:
            tp = 0.0; tn = 0.0
        tr = max(abs(h[i] - l[i]), abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        pd_ = 100.0 * tp / tr if tr != 0 else 0.0
        nd_ = 100.0 * tn / tr if tr != 0 else 0.0
        pdi[i] = pd_ * pr + pdi[i - 1] * (1 - pr)
        mdi[i] = nd_ * pr + mdi[i - 1] * (1 - pr)
        s = pdi[i] + mdi[i]
        dx = 100.0 * abs(pdi[i] - mdi[i]) / s if s != 0 else 0.0
        ad[i] = dx * pr + ad[i - 1] * (1 - pr)
    return ad, pdi, mdi


def cci_mt5(p, n):
    """MT5 CCI.mq5：(价 − SMA_n) / (0.015 × 平均绝对偏差)，偏差相对当根 SMA；分母为 0 时 0；前 n−1 根 NaN。"""
    p = np.asarray(p, float); m = len(p); out = np.full(m, np.nan)
    if m < n: return out
    W = np.lib.stride_tricks.sliding_window_view(p, n)
    mu = W.mean(1); md = np.abs(W - mu[:, None]).mean(1) * 0.015
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(md != 0, (p[n - 1:] - mu) / np.where(md != 0, md, 1.0), 0.0)
    out[n - 1:] = v
    return out


@njit(cache=False)
def rsi_mt5(x, n):
    """MT5 RSI.mq5：第 n 根用前 n 个差值的简单平均做种子，之后 Wilder 递推；返回 (RSI, 正均值, 负均值)，第 n 根之前为 0。"""
    m = len(x); r = np.zeros(m); P = np.zeros(m); N = np.zeros(m)
    if m <= n: return r, P, N
    sp = 0.0; sn = 0.0
    for i in range(1, n + 1):
        d = x[i] - x[i - 1]
        if d > 0: sp += d
        else: sn -= d
    P[n] = sp / n; N[n] = sn / n
    r[n] = 100.0 - 100.0 / (1.0 + P[n] / N[n]) if N[n] != 0 else (100.0 if P[n] != 0 else 50.0)
    for i in range(n + 1, m):
        d = x[i] - x[i - 1]
        P[i] = (P[i - 1] * (n - 1) + (d if d > 0 else 0.0)) / n
        N[i] = (N[i - 1] * (n - 1) + (-d if d < 0 else 0.0)) / n
        r[i] = 100.0 - 100.0 / (1.0 + P[i] / N[i]) if N[i] != 0 else (100.0 if P[i] != 0 else 50.0)
    return r, P, N


def atr_mt5(B, n):
    return atr(B, n)


def macd_mt(x, f, s, g):
    """MT5 iMACD：主线 = EMA(f) − EMA(s)，信号线 = SMA(主线, g)。"""
    m = ema(x, f) - ema(x, s); return m, sma(m, g)


# =====================================================================================
# 指标 1：SimpleBars（11429_SimpleBars.mq5，Ivan Kornilov）
# =====================================================================================
@njit(cache=False)
def _simplebars_k(o, h, l, c, period):
    n = len(c); col = np.full(n, np.nan); prev = 0; trend = 0
    for bar in range(period + 1, n):
        bp = c[bar]; sp = c[bar]
        if prev == 0:
            trend = 1 if c[bar] > o[bar] else -1
        else:
            if prev == 1:
                if bp > l[bar - 1]:
                    trend = 1
                else:
                    for j in range(2, period + 1):
                        if bp > l[bar - j]:
                            trend = 1; break
                        else:
                            trend = -1
            if prev == -1:
                if sp < h[bar - 1]:
                    trend = -1
                else:
                    for j in range(2, period + 1):
                        if sp < h[bar - j]:
                            trend = -1; break
                        else:
                            trend = 1
        if trend == -1: col[bar] = 1.0
        if trend == 1: col[bar] = 0.0
        prev = trend
    return col


def simplebars(B, period=6):
    """SimpleBars（useclose=true）：多头状态下收盘价跌破前 1..period 根所有最低价 → 转空；空头状态下收盘价升破前 period 根
    所有最高价 → 转多；第一根按阴阳定。颜色 0 = 多、1 = 空。"""
    return _simplebars_k(B["o"].astype(float), B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), int(period))


# =====================================================================================
# 指标 2：TrendMagic（6981_trendmagic.mq5）—— EA 只读颜色缓冲：CCI(50, 中价) ≥ 0 → 0，< 0 → 1
# =====================================================================================
def trendmagic_color(B, cci_period=50):
    v = cci_mt5((B["h"] + B["l"]) / 2.0, cci_period)
    col = np.full(len(v), np.nan)
    ok = np.isfinite(v)
    col[ok] = np.where(v[ok] >= 0, 0.0, 1.0)
    return col


# =====================================================================================
# 指标 3：SuperWoodiesCCI（1448）—— EA 只读缓冲 2（Hist = CCI(50, 典型价)）
# =====================================================================================
def superwoodies_hist(B, cci_period=50):
    return cci_mt5((B["h"] + B["l"] + B["c"]) / 3.0, cci_period)


# =====================================================================================
# 指标 4：JMASlope（1524_jmaslope.mq5）
# =====================================================================================
def jmaslope(B, length=14, phase=0):
    """JMA = CJJMA::JJMASeries(begin=1, Phase 0, Length 14, 收盘价)；斜率 = JMA[t] − JMA[t−1]（第 1 根减的是 0，照源码，属预热期）。"""
    c = B["c"].astype(float)
    j = SM.jjma(c, length, phase, begin=1)
    jj = np.where(np.isfinite(j), j, 0.0)
    s = jj - np.r_[0.0, jj[:-1]]
    s[~np.isfinite(j)] = np.nan
    return s


# =====================================================================================
# 指标 5：ADX_Smoothed（1294_adx_smoothed.mq5）
# =====================================================================================
@njit(cache=False)
def _adx_smoothed_k(dip, dim, adx, a1, a2):
    n = len(dip); P = np.zeros(n); M = np.zeros(n); A = np.zeros(n)
    sp = 0.0; sm = 0.0; sa = 0.0
    for i in range(1, n):
        sp = 2 * dip[i] + (a1 - 2) * dip[i - 1] + (1 - a1) * sp
        sm = 2 * dim[i] + (a1 - 2) * dim[i - 1] + (1 - a1) * sm
        sa = 2 * adx[i] + (a1 - 2) * adx[i - 1] + (1 - a1) * sa
        P[i] = a2 * sp + (1 - a2) * P[i - 1]
        M[i] = a2 * sm + (1 - a2) * M[i - 1]
        A[i] = a2 * sa + (1 - a2) * A[i - 1]
    return P, M, A


def adx_smoothed(B, period=14, alpha1=0.25, alpha2=0.33):
    """MT5 iADX(period) 的 +DI/−DI/ADX 先过 s = 2x[t] + (α1−2)x[t−1] + (1−α1)s，再 y = α2·s + (1−α2)y（初值都为 0）。返回 (+DI, −DI, ADX)。"""
    ad, pdi, mdi = adx_mt5(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), int(period))
    return _adx_smoothed_k(pdi, mdi, ad, float(alpha1), float(alpha2))


# =====================================================================================
# 指标 6：ADX_Cross_Hull_Style（1469）+ UltraXMA（1469）
# =====================================================================================
def adx_cross_hull(B, period=14):
    """+DI' = 2·(+DI of iADX(period/2 取整)) − (+DI of iADX(period))，−DI' 同理；前一根 +DI' < −DI'、本根 +DI' > −DI' → 买箭头；反之卖箭头。"""
    h, l, c = B["h"].astype(float), B["l"].astype(float), B["c"].astype(float)
    _, p1, m1 = adx_mt5(h, l, c, int(period)); _, p2, m2 = adx_mt5(h, l, c, int(np.floor(period / 2.0)))
    pp = 2 * p2 - p1; mm = 2 * m2 - m1
    up = (sh(pp) < sh(mm)) & (pp > mm); dn = (sh(pp) > sh(mm)) & (pp < mm)
    w = int(max(period + 1, 10)) + 1
    up[:w] = False; dn[:w] = False
    return up, dn


def ultraxma(B, start=3, wph=100, step=5, steps=10, slen=3, sph=100):
    """UltraXMA：收盘价用 11 条 JJMA（周期 3、8、…、53，相位 100，begin 0）平滑；每根数 11 条里比上一根高的条数 upsch，
    其余为 dnsch（从 min_rates_xma = GetStartBars(JJMA,53,100)+1 = 31 起）；Bulls = JJMA3(upsch)、Bears = JJMA3(dnsch)（相位 100，begin 31）。"""
    c = B["c"].astype(float); n = len(c)
    m_xma = SM.get_start_bars(4, start + step * steps, wph) + 1
    ups = np.zeros(n)
    for k in range(steps + 1):
        v = SM.xma(4, c, start + k * step, wph, begin=0)
        with np.errstate(invalid="ignore"):
            ups += (v > sh(v)).astype(float)
    ups[:m_xma] = 0.0
    dns = (steps + 1) - ups; dns[:m_xma] = 0.0
    return SM.xma(4, ups, slen, sph, begin=m_xma), SM.xma(4, dns, slen, sph, begin=m_xma)


# =====================================================================================
# 指标 7：VolatilityPivot（2277_volatilitypivot.mq5，Mode_ATR）
# =====================================================================================
@njit(cache=False)
def _volpivot_k(c, dstop, i0):
    n = len(c); up = np.full(n, np.nan); dn = np.full(n, np.nan); up1 = np.zeros(n, np.bool_); dn1 = np.zeros(n, np.bool_)
    if i0 >= n: return up, dn, up1, dn1
    prev = c[i0 - 1]
    for i in range(i0, n):
        ds = dstop[i]
        if c[i] == prev:
            st = prev
        elif c[i - 1] < prev and c[i] < prev:
            st = min(prev, c[i] + ds)
        elif c[i - 1] > prev and c[i] > prev:
            st = max(prev, c[i] - ds)
        else:
            st = c[i] - ds if c[i] > prev else c[i] + ds
        if c[i] > st: up[i] = st
        if c[i] < st: dn[i] = st
        if i > i0:
            if np.isnan(up[i - 1]) and not np.isnan(up[i]): up1[i] = True
            if np.isnan(dn[i - 1]) and not np.isnan(dn[i]): dn1[i] = True
        prev = st
    return up, dn, up1, dn1


def volatility_pivot(B, atr_range=100, ima_range=10, atr_factor=3.0):
    """DeltaStop = 3 × EMA10(ATR100)（CMoving_Average::EMASeries，begin = atr_range+ima_range+1）；NRTR 式止损线：
    连续两根在线下 → 线 = min(线, C+Δ)；连续两根在线上 → 线 = max(线, C−Δ)；穿越时重置到 C∓Δ。
    返回 (上升线 Up, 下降线 Dn, 上升起点 Up1, 下降起点 Dn1)。"""
    c = B["c"].astype(float); i0 = int(atr_range + ima_range) + 1
    a = atr(B, atr_range)
    e = SM.ema(np.where(np.isfinite(a), a, 0.0), ima_range, begin=i0)
    return _volpivot_k(c, atr_factor * np.nan_to_num(e), i0)


# =====================================================================================
# 指标 8：BvsB（11415_bvsb.mq5）：A = H − XMA(收)，B = XMA(收) − L（默认 SMA12，begin 0）
# =====================================================================================
def bvsb(B, method=0, length=12, phase=15):
    x = SM.xma(method, B["c"].astype(float), length, phase, begin=0)
    return B["h"] - x, x - B["l"]


# =====================================================================================
# 指标 9：TrendValue（1223_trendvalue.mq5）
# =====================================================================================
@njit(cache=False)
def _trendvalue_k(c, hma, lma, at, sens, i0):
    n = len(c); up = np.full(n, np.nan); dn = np.full(n, np.nan); up1 = np.zeros(n, np.bool_); dn1 = np.zeros(n, np.bool_)
    hm1 = 0.0; lm1 = 0.0; trend = 0
    for i in range(i0, n):
        a = at[i] * sens; hm0 = hma[i] + a; lm0 = lma[i] - a
        if c[i] > hm1: trend = 1
        if c[i] < lm1: trend = -1
        if trend > 0:
            lm0 = max(lm0, lm1); up[i] = lm0
        if trend < 0:
            hm0 = min(hm0, hm1); dn[i] = hm0
        if i > i0:
            if np.isnan(up[i - 1]) and not np.isnan(up[i]): up1[i] = True
            if np.isnan(dn[i - 1]) and not np.isnan(dn[i]): dn1[i] = True
        lm1 = lm0; hm1 = hm0
    return up, dn, up1, dn1


def trendvalue(B, period=13, atr_period=15, sens=1.5):
    """高线 = LWMA13(最高) + 1.5·ATR15，低线 = LWMA13(最低) − 1.5·ATR15；收盘上破前一根高线 → 多（低线只升不降），
    下破前一根低线 → 空（高线只降不升）；初始前值为 0（源码静态变量），所以第一根必为多。返回 (Up, Dn, Up1, Dn1)。"""
    hma = lwma(B["h"].astype(float), period); lma = lwma(B["l"].astype(float), period); a = atr(B, atr_period)
    i0 = int(atr_period + period)
    return _trendvalue_k(B["c"].astype(float), np.nan_to_num(hma), np.nan_to_num(lma), np.nan_to_num(a), float(sens), i0)


# =====================================================================================
# 指标 10：XMUV（1676_xmuv.mq5）+ MUV_NorDIFF_Cloud（1676_muv_nordiff_cloud.mq5）
# =====================================================================================
def xmuv(B, method=0, length=14, phase=0):
    """x = (H+L+C+L)/2（阴线）、(H+L+C+H)/2（阳线）、(H+L+C+C)/2（平）；价 = ((x−L)+(x−H))/2，为 0 时用收盘；线 = XMA(价)（begin 0）。"""
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]
    x = np.where(c < o, (h + l + c + l) / 2, np.where(c > o, (h + l + c + h) / 2, (h + l + c + c) / 2))
    p = ((x - l) + (x - h)) / 2; p = np.where(p == 0, c, p)
    return SM.xma(method, p.astype(float), length, phase, begin=0)


@njit(cache=False)
def _muv_nordiff_k(S, E, mom, K, i0):
    n = len(S); sres = np.full(n, np.nan); eres = np.full(n, np.nan)
    vs = np.zeros(K); ve = np.zeros(K); c0 = 0; count = 1
    for i in range(max(i0, mom), n):
        vs[c0] = S[i] - S[i - mom]; ve[c0] = E[i] - E[i - mom]
        smax = vs.max(); smin = vs.min(); emax = ve.max(); emin = ve.min()
        sr = smax - smin; er = emax - emin
        sres[i] = 100 - 200 * (smax - vs[c0]) / sr if sr > 0 else 100.0
        eres[i] = 100 - 200 * (emax - ve[c0]) / er if er > 0 else 100.0
        count -= 1
        if count < 0: count = K - 1
        c0 = count
    return sres, eres


def muv_nordiff_cloud(B, ma_period=14, mom=1, kperiod=14):
    """SMA 版和 EMA 版 XMUV 各自的 1 根动量，在最近 K 根（环形缓冲，照源码的槽位轮换，初值 0）里归一到 ±100；
    任一版 = +100 → 买箭头（缓冲 4），任一版 = −100 → 卖箭头（缓冲 5）。"""
    S = np.nan_to_num(xmuv(B, 0, ma_period, 0)); E = np.nan_to_num(xmuv(B, 1, ma_period, 0))
    i0 = int(ma_period + mom + kperiod)
    sres, eres = _muv_nordiff_k(S, E, int(mom), int(kperiod), i0)
    up = (sres == 100.0) | (eres == 100.0); dn = (sres == -100.0) | (eres == -100.0)
    return up, dn


# =====================================================================================
# 指标 11：RSI Custom Smoothing（23199_RSI_Custom_Smoothing.mq5）
# =====================================================================================
def rsi_custom_smoothing(x, period, smooth=6):
    """MT5 RSI（SMA 种子 + Wilder，前 period 根为 0）再取 SMA6（SimpleMAOnBuffer，begin 0，含开头的 0）。"""
    r, _, _ = rsi_mt5(np.asarray(x, float), int(period))
    return sma(r, smooth)


# =====================================================================================
# EA 函数
# =====================================================================================
def X22573(D, c):   # RNN（Reshetov）
    """H1。RSI(9, 开盘价) 在第 b 根（新 K 线，开盘价已知，值是确定的）、b−9、b−18 三点，按 8 个默认权重组合成做空概率；
    空仓时每根新 K 线开盘：概率 < 0.5 买、否则卖；止损 = 止盈 = 100 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    r, _, _ = rsi_mt5(B["o"].astype(float), 9)
    w = np.array([6, 96, 90, 35, 64, 83, 66, 50], float)
    p1 = r / 100.0; p2 = sh(r, 9) / 100.0; p3 = sh(r, 18) / 100.0
    q1, q2, q3 = 1 - p1, 1 - p2, 1 - p3
    prob = (q1 * (q2 * (q3 * w[0] + p3 * w[1]) + p2 * (q3 * w[2] + p3 * w[3]))
            + p1 * (q2 * (q3 * w[4] + p3 * w[5]) + p2 * (q3 * w[6] + p3 * w[7]))) / 100.0
    sp = prob * 2.0 - 1.0
    cond = np.where(sp < 0, 1, -1); cond[~np.isfinite(sp)] = 0; cond[:30] = 0
    ent = at_open(cond)
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 100, 100, 0), 0, c, "mt5_22573_RNN", "H1")


@njit(cache=False)
def _donch_k(o, h, l, c, t, mb, UP, LO, Pb, maxhold):
    n = len(o); res = np.zeros((n // 60 + 10, 6)); k = 0
    pos = False; d = 0; e = 0.0; sl = 0.0; s = 0; last = -(10 ** 15)
    for m in range(n):
        b = mb[m]
        if b < 3: continue
        p = Pb[b]
        if not pos:
            if t[m] - last >= 86400000 and np.isfinite(p) and p > 0:
                u1 = UP[b - 1]; u2 = UP[b - 2]; l1 = LO[b - 1]; l2 = LO[b - 2]
                if np.isfinite(u1) and np.isfinite(u2) and np.isfinite(LO[b]) and np.isfinite(UP[b]):
                    if u1 > u2:
                        if LO[b] < o[m]:
                            pos = True; d = 1; e = o[m]; sl = LO[b]; s = m; last = t[m]
                    elif l1 < l2:
                        if UP[b] > o[m]:
                            pos = True; d = -1; e = o[m]; sl = UP[b]; s = m; last = t[m]
        if pos:
            hit = False; px = 0.0
            if d > 0 and l[m] <= sl:
                hit = True; px = sl if o[m] > sl else o[m]
            elif d < 0 and h[m] >= sl:
                hit = True; px = sl if o[m] < sl else o[m]
            if hit:
                res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = 1; k += 1
                pos = False
            elif m - s >= maxhold:
                res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = c[m]; res[k, 5] = 0; k += 1
                pos = False
            else:
                # 本分钟收盘价上判断移动止损（下一分钟起生效）：多单价格 > 下轨 + 5 点 且止损 < 下轨 → 止损移到下轨
                if d > 0 and c[m] > LO[b] + 5 * p and sl < LO[b]: sl = LO[b]
                if d < 0 and c[m] < UP[b] - 5 * p and sl > UP[b]: sl = UP[b]
        if k >= res.shape[0] - 2: break
    if pos:
        res[k, 0] = s; res[k, 1] = n - 1; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[n - 1]; res[k, 5] = 0; k += 1
    return res[:k]


def X20444(D, c):   # 唐奇安 (Donchain) 顺势交易（Donchain_counter）
    """H1 唐奇安(20)：上轨[b] = 第 b−20..b−1 根最高价的最大值（不含当根），下轨同理。逐分钟：空仓且距上次开仓 ≥ 24 小时：
    上轨[b−1] > 上轨[b−2] → 买，止损 = 当根下轨；否则下轨[b−1] < 下轨[b−2] → 卖，止损 = 当根上轨；无止盈。
    持仓时价格高于下轨 + 50 个 5 位点（5 点）且止损低于下轨 → 止损移到下轨（空单对称）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    hb, lb = B["h"].astype(float), B["l"].astype(float)
    UP = sh(rmax(hb, 20)); LO = sh(rmin(lb, 20))
    Pb = sh(P)
    mb = bar_of_minute(D, B)
    res = _donch_k(D["o"], D["h"], D["l"], D["c"], D["t"], mb, UP, LO, Pb, MAXHOLD_MIN)
    return recs(D, "mt5_20444_Donchain_counter", c, "H1", res)


def X11429(D, c):   # Exp_SimpleBars（H6）
    tf = "H6"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = simplebars(B, 6); pc = sh(col)
    bo = (col == 0) & (pc == 1); so = (col == 1) & (pc == 0)
    return exp_net(D, B, bo, col == 1, so, col == 0, P, c, "mt5_11429_Exp_SimpleBars", tf, 12)


def X6981(D, c):    # Exp_TrendMagic（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = trendmagic_color(B, 50); pc = sh(col)
    bo = (col == 0) & (pc == 1); so = (col == 1) & (pc == 0)
    return exp_net(D, B, bo, col == 1, so, col == 0, P, c, "mt5_6981_Exp_TrendMagic", tf, 55)


def X1448(D, c):    # Exp_SuperWoodiesCCI（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = superwoodies_hist(B, 50); pv = sh(v)
    with np.errstate(invalid="ignore"):
        bo = (v > 0) & (pv <= 0); so = (v < 0) & (pv >= 0)
        return exp_net(D, B, bo, v < 0, so, v > 0, P, c, "mt5_1448_Exp_SuperWoodiesCCI", tf, 60)


def X1524(D, c):    # Exp_JMASlope（H4，Mode=breakdown）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = jmaslope(B, 14, 0); pv = sh(v)
    with np.errstate(invalid="ignore"):
        bo = (v > 0) & (pv <= 0); so = (v < 0) & (pv >= 0)
        return exp_net(D, B, bo, v < 0, so, v > 0, P, c, "mt5_1524_Exp_JMASlope", tf, 40)


def X1294(D, c):    # Exp_ADX_Smoothed（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    dp, dm, _ = adx_smoothed(B, 14, 0.25, 0.33); pdp, pdm = sh(dp), sh(dm)
    with np.errstate(invalid="ignore"):
        bo = (dp > dm) & (pdp <= pdm); so = (dp < dm) & (pdp >= pdm)
        return exp_net(D, B, bo, dp < dm, so, dp > dm, P, c, "mt5_1294_Exp_ADX_Smoothed", tf, 40)


def X2277(D, c):    # Exp_VolatilityPivot（H4，Mode_ATR，TrueDirect）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn, up1, dn1 = volatility_pivot(B, 100, 10, 3.0)
    upt = np.isfinite(up); dnt = np.isfinite(dn)
    return exp_net(D, B, up1, dn1 | dnt, dn1, up1 | upt, P, c, "mt5_2277_Exp_VolatilityPivot", tf, 115)


def X11415(D, c):   # Exp_BvsB（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    A, Bv = bvsb(B, 0, 12, 15); pA, pB = sh(A), sh(Bv)
    with np.errstate(invalid="ignore"):
        bo = (A > Bv) & (pA <= pB); so = (A < Bv) & (pA >= pB)
        return exp_net(D, B, bo, A < Bv, so, A > Bv, P, c, "mt5_11415_Exp_BvsB", tf, 16)


def X1223(D, c):    # Exp_TrendValue（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn, up1, dn1 = trendvalue(B, 13, 15, 1.5)
    upt = np.isfinite(up); dnt = np.isfinite(dn)
    return exp_net(D, B, up1, dn1 | dnt, dn1, up1 | upt, P, c, "mt5_1223_Exp_TrendValue", tf, 32)


def X1469(D, c):    # Exp_ADX_Cross_Hull_Style（H4，带 UltraXMA 过滤的那个文件）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    upA, dnA = adx_cross_hull(B, 14)
    bu, be = ultraxma(B)
    bo = upA.copy(); sc = upA.copy(); so = dnA.copy(); bc = dnA.copy()
    with np.errstate(invalid="ignore"):
        x1 = bu < be; x2 = bu > be
    bo[x1] = False; bc[x1] = True
    so[x2] = False; sc[x2] = True
    lb = arrow_lookback(upA, dnA)
    none = ~bc & ~sc
    bc = bc | (none & (lb == -1)); sc = sc | (none & (lb == 1))
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1469_Exp_ADX_Cross_Hull_Style", tf, 70)


def X1676(D, c):    # Exp_MUV_NorDIFF_Cloud（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = muv_nordiff_cloud(B, 14, 1, 14)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, c, "mt5_1676_Exp_MUV_NorDIFF_Cloud", tf, 60)


@njit(cache=False)
def _bo15_k(o, h, l, first, fma, sma_, hr, dow, Pb, maxhold):
    n = len(o); nb = len(first); res = np.zeros((nb + 5, 6)); k = 0
    LTR = 0.0; STR = 0.0; pos = False; d = 0; e = 0.0; sl = 0.0; tp = 0.0; s = 0; pe = 0.0
    for b in range(1, nb):
        f = first[b]; nx = first[b + 1] if b + 1 < nb else n
        p = Pb[b]
        valid = np.isfinite(fma[b]) and np.isfinite(sma_[b]) and np.isfinite(p) and p > 0
        if pos:
            ex = False
            if dow[b] == 5 and hr[b] >= 20: ex = True
            elif valid and d > 0 and fma[b] < sma_[b]: ex = True
            elif f - s >= maxhold: ex = True
            if ex:
                res[k, 0] = s; res[k, 1] = f; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[f]; res[k, 5] = 0; k += 1
                pos = False
        if not pos:
            be = False; se = False
            if valid and hr[b] >= 7 and hr[b] <= 16:
                be = fma[b] > sma_[b]; se = fma[b] < sma_[b]
            if LTR > 0 and be:
                if o[f] >= LTR:
                    pos = True; d = 1; e = o[f]; s = f; sl = e - 50 * p; tp = e + 50 * p; pe = p
                    LTR = 0.0
            # HandleOpenSell 第一行就是 return：空单永远不开（照字面）
            if be and LTR == 0.0:
                LTR = o[f] + 10 * p; STR = 0.0
            elif se and STR == 0.0:
                STR = o[f] - 10 * p; LTR = 0.0
        if pos:
            m, px, why, sl = mg_step(o, h, l, f, nx, d, e, sl, tp, 20 * pe, 15 * pe, 5 * pe)
            if m >= 0:
                res[k, 0] = s; res[k, 1] = m; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = why; k += 1
                pos = False
    if pos:
        res[k, 0] = s; res[k, 1] = n - 1; res[k, 2] = d; res[k, 3] = e; res[k, 4] = o[n - 1]; res[k, 5] = 0; k += 1
    return res[:k]


def X17057(D, c):   # BreakOut15（MT5 版，M15 信号周期）
    """M15：每根新 M15 开盘：SMA10 / SMA80（shift 0，当根收盘价 = 开盘价，开盘时精确可算）。持多且 快 < 慢 或 周五 ≥ 20 点 → 平。
    空仓且服务器 7–16 点：快 > 慢 → 若已有突破价且开盘价 ≥ 突破价 → 开多（SL 50 / TP 50 点，移动 15 步长 5）；突破价为 0 时设为开盘价 + 10 点。
    空单开仓函数第一行就 return（源码如此），只做多。"""
    tf = "M15"; B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]
    cl = B["c"].astype(float); o = B["o"].astype(float)
    s9 = pd.Series(cl).rolling(9).sum().to_numpy(); s79 = pd.Series(cl).rolling(79).sum().to_numpy()
    fma = (sh(s9) + o) / 10.0; sma_ = (sh(s79) + o) / 80.0
    hr = (srv_hm(B["t"]) // 60).astype(np.int64); dw = srv_dow(B["t"]).astype(np.int64)
    res = _bo15_k(D["o"], D["h"], D["l"], B["first"], fma, sma_, hr, dw, sh(P), MAXHOLD_MIN)
    return recs(D, "mt5_17057_BreakOut15", c, tf, res)


def X22353(D, c):   # MA Envelopes（只测第一档挂单）
    """H1：服务器 20、21 点的新 K 线开盘：EMA109（当根收盘 = 开盘价，开盘时精确可算）及其 ±0.05% 包络。
    上根收盘在 EMA 上方且低于上轨、开盘价 > EMA → 在 EMA 挂买入限价，SL = 下轨，TP = 上轨 + 8 点；卖对称。
    挂单到 22:00 那根开盘删除。每张挂单各自成交、各自止损止盈（对冲账户，第一档已有持仓时不再挂第一档）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    first = B["first"]; nb = len(first)
    cl = B["c"].astype(float); ob = B["o"].astype(float)
    e1 = ema(cl, 109); a = 2.0 / 110.0
    ma0 = a * ob + (1 - a) * sh(e1)
    up0 = ma0 * (1 + 0.0005); lo0 = ma0 * (1 - 0.0005)
    hr = srv_hm(B["t"]) // 60
    c1 = sh(cl)
    out = []; long_busy = 0; short_busy = 0
    for b in range(120, nb):
        if hr[b] not in (20, 21): continue
        p = P[b - 1]
        if not (np.isfinite(p) and p > 0 and np.isfinite(ma0[b])): continue
        f = first[b]
        # 删除时刻：下一个服务器 22 点（含）以后的 K 线开盘
        kk = b + 1
        while kk < nb and hr[kk] not in (22, 23): kk += 1
        dl = first[kk] if kk < nb else n
        if c1[b] > ma0[b] and c1[b] < up0[b] and ob[b] > ma0[b]:
            d = 1; L = ma0[b]; sl = lo0[b]; tp = up0[b] + 8 * p
            if f < long_busy: continue
        elif c1[b] < ma0[b] and c1[b] > lo0[b] and ob[b] < ma0[b]:
            d = -1; L = ma0[b]; sl = up0[b]; tp = lo0[b] - 8 * p
            if f < short_busy: continue
        else:
            continue
        seg = (l[f:dl] <= L) if d > 0 else (h[f:dl] >= L)
        if not seg.any(): continue
        m = f + int(np.argmax(seg))
        e = min(o[m], L) if d > 0 else max(o[m], L)
        cap = min(m + MAXHOLD_MIN, n)
        mx, px, why = sim(o, h, l, m, cap, d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt5_22353_MA_Envelopes", c, "H1", m, mx, d, e, px, why, fin=MAKER))
        if d > 0: long_busy = max(long_busy, mx + 1)
        else: short_busy = max(short_busy, mx + 1)
    return out


def X23199(D, c):   # jMaster RSI
    """图表 H1（源码没写），每根新 H1 开盘：长 RSI = RSI Custom Smoothing(10) 在 M15，短 = (4) 在 M5，都取最近已收盘那根 [1]。
    买：int(长[1]) > 25、int(短[1]) < 25、长[1] > 长[4]、短[1] > 短[2]；卖：int(长[1]) < 75、int(短[1]) > 75、长[1] < 长[4]、短[1] < 短[2]。
    空仓且 H4 最近 5 根（含当前未完成那根，收盘 = 当前价）收盘价线性回归斜率 |b×4| > 40 点 → 按买/卖开；持仓时反向条件平仓（这根不再开）。
    默认不设止损、止盈、移动止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; nb = len(B["first"])
    T = B["t"]
    B15 = bars(D, 15 * MIN); B5 = bars(D, 5 * MIN); B4 = bars(D, 4 * H)
    RL = rsi_custom_smoothing(B15["c"].astype(float), 10); RS = rsi_custom_smoothing(B5["c"].astype(float), 4)
    k15 = last_closed_idx(B15["t"], 15 * MIN, T); k5 = last_closed_idx(B5["t"], 5 * MIN, T)
    ok = (k15 >= 4) & (k5 >= 2)
    k15c = np.clip(k15, 3, None); k5c = np.clip(k5, 1, None)
    rl1 = RL[k15c]; rl4 = RL[k15c - 3]; rs1 = RS[k5c]; rs2 = RS[k5c - 1]
    with np.errstate(invalid="ignore"):
        cBuy = ok & (np.trunc(rl1) > 25) & (np.trunc(rs1) < 25) & (rl1 > rl4) & (rs1 > rs2)
        cSell = ok & (np.trunc(rl1) < 75) & (np.trunc(rs1) > 75) & (rl1 < rl4) & (rs1 < rs2)
    # H4 回归：当前 H4（含 T）收盘 = 当前价（上一根 H1 收盘），再加 4 根已收盘 H4
    i4 = np.searchsorted(B4["t"], T, "right") - 1
    c4 = B4["c"].astype(float); cur = sh(B["c"].astype(float))
    X = np.zeros((nb, 5)); X[:, 0] = cur
    for q in range(1, 5):
        idx = i4 - q
        X[:, q] = np.where(idx >= 0, c4[np.clip(idx, 0, None)], np.nan)
    xs = np.arange(5.0); sx = xs.sum(); sx2 = (xs ** 2).sum(); cc = sx2 * 5 - sx * sx
    bcoef = ((X * xs).sum(1) * 5 - sx * X.sum(1)) / cc
    slope = np.abs(bcoef * 4)
    Pb = sh(P)
    with np.errstate(invalid="ignore"):
        gate = slope > 40 * Pb
    entB = np.where(gate & cBuy, 1, np.where(gate & cSell, -1, 0)); entB[:30] = 0
    return run_bar_mgmt(D, B, entB, cSell, cBuy, Pb, 0, 0, 0, 0, 0, False, c, "mt5_23199_jMaster_RSI", "H1")


@njit(cache=False)
def _nrtr_flip_k(h, l, c, at, Pb, coef, rev):
    n = len(c); flip = np.zeros(n, np.int64); trade = 1
    for b in range(4, n):
        p = Pb[b]
        if not (np.isfinite(at[b - 1]) and np.isfinite(p)) or p <= 0: continue
        dif = coef * at[b - 1]
        if trade == 1:
            low = min(l[b - 2], l[b - 3]); line = low - dif
            if line - c[b - 1] > dif or low - line >= rev * p:
                trade = -1; flip[b] = -1
        else:
            hig = max(h[b - 2], h[b - 3]); line = hig + dif
            if c[b - 1] - line > dif or line - hig >= rev * p:
                trade = 1; flip[b] = 1
    return flip


def X22718(D, c):   # NRTR_Revers（MT5 版）
    """H1，每根新 K 线开盘：dif = 3 × ATR3[1]。多头状态：line = min(L[2],L[3]) − dif，C[1] < line − dif 或 dif ≥ 50 点 → 转空；
    空头状态对称。转向时：有持仓 → 平掉（不开新单）；空仓 → 按新方向开仓。SL 50 / TP 1000 点，移动 15 点（步长 45：浮盈 > 60 点起）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Pb = sh(P)
    a3 = atr(B, 3)
    flip = _nrtr_flip_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), a3, Pb, 3.0, 50.0)
    return run_bar_mgmt(D, B, flip, flip == -1, flip == 1, Pb, 50, 1000, 60, 15, 45, False, c, "mt5_22718_NRTR_Revers", "H1")


def X20827(D, c):   # MACD 和 SAR
    """H1，每根新 K 线开盘：MACD(12,26,9)[1]、SAR(0.02,0.2)[1]、Bid = 开盘价。买：主线 > 信号线、信号线 < 0、SAR < Bid → 平空、开多；
    卖：主线 < 信号线、信号线 > 0、SAR > Bid → 平多、开空。无止损止盈。同向每根加一张（最多 10）省略，按单仓。"""
    B = bars(D, H)
    cl = B["c"].astype(float); ob = B["o"].astype(float)
    mn, sg = macd_mt(cl, 12, 26, 9); sar = psar(B["h"].astype(float), B["l"].astype(float), 0.02, 0.2)
    with np.errstate(invalid="ignore"):
        buyB = (sh(mn) > sh(sg)) & (sh(sg) < 0) & (sh(sar) < ob)
        sellB = (sh(mn) < sh(sg)) & (sh(sg) > 0) & (sh(sar) > ob)
    buyB[:40] = False; sellB[:40] = False
    buy = at_open(buyB); sell = at_open(sellB)
    ent = np.where(buy, 1, np.where(sell, -1, 0))
    return run_book2(D, B, ent, sell, buy, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_20827_MACD_and_SAR", "H1")


def X20621(D, c):   # UniversalMACrossEA（MT5 版）
    """H1：EMA10 / EMA80 在已收盘的 [2]→[1] 交叉开仓（新 K 线开盘），反向交叉平仓并反手；SL 100 / TP 200 点，
    移动止损 40 点（步长 5：浮盈 > 45 点起，止损每改善 5 点才移）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    cl = B["c"].astype(float); f = ema(cl, 10); s = ema(cl, 80)
    with np.errstate(invalid="ignore"):
        up = (sh(f) < sh(s)) & (f > s); dn = (sh(f) > sh(s)) & (f < s)
    up[:100] = False; dn[:100] = False
    ent = np.where(up, 1, np.where(dn, -1, 0))
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book_mg(D, B, ent, ex, P, 100, 200, 45, 40, 5, c, "mt5_20621_UniversalMACrossEA", "H1")


@njit(cache=False)
def _lucky_k(o, h, l, hm, Pm, maxhold):
    n = len(o); res = np.zeros((n // 1000 + 10, 6)); k = 0
    m = 0
    while m < n:
        if hm[m] != 630:
            m += 1; continue
        p = Pm[m]
        if not (np.isfinite(p) and p > 0):
            m += 1; continue
        md = m + 1
        while md < n and hm[md] != 1350: md += 1
        bu = o[m] + 20 * p; se = o[m] - 20 * p
        for q in range(m, md):
            hb = h[q] >= bu; hs = l[q] <= se
            if not (hb or hs): continue
            d = 0
            if hb and hs:
                if o[q] >= bu: d = 1
                elif o[q] <= se: d = -1
                else: d = 1 if (bu - o[q]) <= (o[q] - se) else -1
            else:
                d = 1 if hb else -1
            if d > 0:
                e = max(bu, o[q]); sl = bu - 50 * p; tp = bu + 150 * p
            else:
                e = min(se, o[q]); sl = se + 50 * p; tp = se - 150 * p
            # 成交那一分钟只认止损
            hit = False
            if d > 0 and l[q] <= sl:
                hit = True; px = sl
            elif d < 0 and h[q] >= sl:
                hit = True; px = sl
            if hit:
                res[k, 0] = q; res[k, 1] = q; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = 1; k += 1
                break
            mx, px, why, _ = mg_step(o, h, l, q + 1, md, d, e, sl, tp, 10 * p, 5 * p, 5 * p)
            if mx < 0:
                mx = md if md < n else n - 1; px = o[mx]; why = 0
            res[k, 0] = q; res[k, 1] = mx; res[k, 2] = d; res[k, 3] = e; res[k, 4] = px; res[k, 5] = why; k += 1
            break
        if k >= res.shape[0] - 2: break
        m = md
    return res[:k]


def X20637(D, c):   # e-News-Lucky（MT5 版）
    """逐分钟：每天服务器 10:30 在当分钟开盘价 ±20 点挂 Buy Stop / Sell Stop（SL 50、TP 150 点，从挂单价算），
    一张成交即删另一张；移动止损 5 点（步长 5：浮盈 > 10 点起）；22:30 删挂单并平仓。1 点 = 最近已收盘 H1 的 ATR14 ÷ 12。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    mb = bar_of_minute(D, B); Pm = sh(P)[np.clip(mb, 0, None)]
    res = _lucky_k(D["o"], D["h"], D["l"], srv_hm(D["t"]).astype(np.int64), Pm, MAXHOLD_MIN)
    return recs(D, "mt5_20637_e-News-Lucky", c, "H1", res)


FUNCS = [X22573, X20444, X11429, X6981, X17057, X22353, X23199, X22718, X1448, X1524,
         X20827, X1294, X2277, X20621, X11415, X1223, X1469, X1676, X20637]
