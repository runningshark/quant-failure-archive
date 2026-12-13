# -*- coding: utf-8 -*-
"""第 47 批：list_47.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_47.md，27 个的去留见 triage_47.json。
本批全部是 Kositsin 的 Exp_ 系列（TradeAlgorithms.mqh，净额账户；Duplex 按多空两个 magic 独立两本账）。
自定义指标每个翻成一个 ind_* 函数；Kositsin 平滑库用 smooth.py（SM.xma / SM.jjma / SM.jurx / SM.fatl / SM.satl ...），不自己重写。
通用工具（stopsP、run_book2、tf_bars、tf_points、exp_net、exp_duplex、arrow_close、rsi_mt5、wpr_mt5、adx_mt5、trix_mt5、
_round_color、_schaff_k、ind_jjrsx）照抄第 40–43 批，保持各批一致。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑用 SM.xxx 调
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
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def shf(x, k=1): return sh(np.asarray(x, float), k)
def PS(B, ipc): return SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"])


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


TFMS = {"M30": 30 * MIN, "H1": H, "H2": 2 * H, "H3": 3 * H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H, "H12": 12 * H, "D1": DAY}


def tf_bars(D, tf):
    """M30/H1/H4 按 eng 默认（UTC 整点）；H2/H3/H6/H8/H12 按服务器零点对齐；D1 按服务器日。"""
    if tf == "D1":
        return bars(D, DAY, SRV)
    if tf in ("H2", "H3", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）的价格：M30/H1/H4 = ATR14/PTS；H2/H3/H6/H8/H12 = 该 K 线收盘前最后一根已收盘 H4 的 ATR14/25。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    Bb = bars(D, 4 * H); a = atr(Bb, 14) / PTS["H4"]; ms = 4 * H
    idx = np.searchsorted(Bb["t"] + ms, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, a[np.clip(idx, 0, None)], np.nan)


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ 1000/2000 ÷10）。"""
    bo = np.asarray(bo, bool).copy(); so = np.asarray(so, bool).copy()
    bc = np.asarray(bc, bool).copy(); sc = np.asarray(sc, bool).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold)


def exp_duplex(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200):
    """Duplex（多空两个 magic）：多单和空单各自独立一本账（可以同时一多一空）。"""
    n = len(B["c"]); z = np.zeros(n, bool)
    eL = np.where(np.asarray(bo, bool), 1, 0); eL[:warm] = 0
    eS = np.where(np.asarray(so, bool), -1, 0); eS[:warm] = 0
    st = stopsP(P, slp, tpp, 0)
    out = (run_book2(D, B, eL, np.asarray(bc, bool), z, st, 0, c, ea, tf) +
           run_book2(D, B, eS, z, np.asarray(sc, bool), st, 0, c, ea, tf))
    return sorted(out, key=lambda r: (r["s"], r["d"]))


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = np.asarray(up, bool); dn = np.asarray(dn, bool)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


def slope_flags(v, strict_prev=True):
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] 比 v[j−2] 低（strict：<；否则 ≤）→ 开多；反之对称。"""
    v0, v1, v2 = shf(v, 2), shf(v, 1), np.asarray(v, float)
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        if strict_prev:
            bo = rise & (v0 > v1); so = fall & (v0 < v1)
        else:
            bo = rise & (v0 >= v1); so = fall & (v0 <= v1)
    return bo, fall, so, rise


def cross_flags(a, b, strict_prev=False):
    """主线/信号线：a[j] > b[j] → 平空，且 a[j−1] ≤ b[j−1]（strict：<）→ 开多；反之对称。返回 (开多, 平多, 开空, 平空)。"""
    a = np.asarray(a, float); b = np.asarray(b, float); pa, pb = shf(a), shf(b)
    with np.errstate(invalid="ignore"):
        up = a > b; dn = a < b
        if strict_prev:
            bo = up & (pa < pb); so = dn & (pa > pb)
        else:
            bo = up & (pa <= pb); so = dn & (pa >= pb)
    return bo, dn, so, up


def level_flags(col, up_set, dn_set):
    """颜色型：col[j] ∈ up_set → 平空，且 col[j−1] ∉ up_set（并且是有效值）→ 开多；dn_set 对称。返回 (开多, 平多, 开空, 平空)。"""
    col = np.asarray(col, float); pc = shf(col)
    up = np.isin(col, up_set); dn = np.isin(col, dn_set)
    pu = np.isin(pc, up_set); pd_ = np.isin(pc, dn_set); ok = np.isfinite(pc)
    return up & ~pu & ok, dn, dn & ~pd_ & ok, up


# =====================================================================================
# MT5 内置指标
# =====================================================================================
@njit(cache=False)
def rsi_mt5(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前为 0。"""
    m = len(x); out = np.zeros(m)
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
def wpr_mt5(h, l, c, n):
    """MT5 WPR.mq5：−(最高−收)/(最高−最低)×100，最高最低含本根共 n 根；区间为 0 时沿用上一个值。"""
    m = len(c); out = np.full(m, np.nan); pv = -50.0
    for i in range(n - 1, m):
        hh = h[i]; ll = l[i]
        for k in range(1, n):
            if h[i - k] > hh: hh = h[i - k]
            if l[i - k] < ll: ll = l[i - k]
        if hh != ll: pv = -(hh - c[i]) * 100.0 / (hh - ll)
        out[i] = pv
    return out


@njit(cache=False)
def adx_mt5(h, l, c, n):
    """MT5 ADX.mq5（不是 Wilder 版）：+DM/−DM 取较大者（相等都置 0），除以 TR×100，再用 EMA(α=2/(n+1)) 平滑，第 0 根为 0。
    返回 +DI、−DI。"""
    m = len(c); pdi = np.zeros(m); mdi = np.zeros(m); pr = 2.0 / (n + 1.0)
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
    return pdi, mdi


def ema_from(x, n, begin=0):
    """MT5 MovingAverages.mqh ExponentialMAOnBuffer(begin)：buffer[begin]=price[begin]，之后 EMA 递推，之前为 0。"""
    x = np.asarray(x, float); y = np.zeros(len(x)); a = 2.0 / (n + 1)
    if begin >= len(x): return y
    y[begin:] = pd.Series(x[begin:]).ewm(alpha=a, adjust=False).mean().to_numpy()
    return y


def trix_mt5(x, n):
    """MT5 TRIX.mq5：三重 EMA（第二级从 n−1、第三级从 2n−2 起算），TRIX = (E3 − E3[−1]) / E3[−1]，3n−2 根之前为 NaN。"""
    e1 = ema_from(x, n, 0); e2 = ema_from(e1, n, n - 1); e3 = ema_from(e2, n, 2 * n - 2)
    p = shf(e3); t = (e3 - p) / np.where(p == 0, np.nan, p); t[:3 * n - 2] = np.nan
    return t


def momentum_mt5(x, n):
    """MT5 Momentum.mq5：100 × x / x[−n]。"""
    x = np.asarray(x, float); p = shf(x, n)
    return 100.0 * x / np.where(p == 0, np.nan, p)


@njit(cache=False)
def _round_color(x, u, start, up_c, dn_c, init):
    """*_Digit 指标：线值按单位 u 取整（MathRound），取整后上升 → up_c，下降 → dn_c，不变沿用上一根颜色（起始为 init）。
    同一根里前后两值用同一个单位 u[i] 取整（u 随 ATR 变，见 rules）。"""
    n = len(x); col = np.full(n, np.nan); last = init
    for i in range(max(start, 1), n):
        if not (np.isfinite(x[i]) and np.isfinite(x[i - 1]) and np.isfinite(u[i]) and u[i] > 0):
            continue
        tr = np.floor(x[i] / u[i] + 0.5) - np.floor(x[i - 1] / u[i] + 0.5)
        if tr > 0: last = up_c
        elif tr < 0: last = dn_c
        col[i] = last
    return col


def stdev_dots(line, start, period=9, k1=1.5):
    """*_StDev 指标的「平方滤波」：d = line[j] − line[j−1]，σ = 最近 period 个 d 的总体标准差（除以 period）；
    d > k1·σ → 多头点（BULLS1 或 BULLS2，EA 两个缓冲任一非空即算），d < −k1·σ → 空头点。从第 start 根起。"""
    x = np.asarray(line, float); d = x - shf(x)
    sd = pd.Series(d).rolling(period).std(ddof=0).to_numpy()
    with np.errstate(invalid="ignore"):
        bull = d > k1 * sd; bear = d < -k1 * sd
    bull[:start] = False; bear[:start] = False
    return bull, bear


# =====================================================================================
# 指标 1：KalmanFilter（13895）
# =====================================================================================
@njit(cache=False)
def _kalman_k(x, K):
    n = len(x); out = np.empty(n); vel = np.zeros(n); out[0] = x[0]; v = 0.0; s = np.sqrt(K / 100.0); k = K / 100.0
    for b in range(1, n):
        dd = x[b] - out[b - 1]
        err = out[b - 1] + dd * s
        v += dd * k
        out[b] = err + v; vel[b] = v
    return out, vel


def ind_kalman(B, K=1.0, ipc=7):
    """KalmanFilter（Signal=Kalman）：价格 = 加权收盘 (H+L+2C)/4；Distance = 价 − 上一值；值 = 上一值 + Distance·sqrt(K/100) + V，
    V += Distance·K/100（V 从 0 起，第 0 根值 = 价格）。颜色（缓冲 1）：V > 0 → 1，否则 0（从第 1 根起）。"""
    _, v = _kalman_k(PS(B, ipc).astype(float), float(K))
    col = np.where(v > 0, 1.0, 0.0); col[0] = np.nan
    return col


# =====================================================================================
# 指标 2：ColorJFatl_Digit（19653 / 16872，两份文件相同）
# =====================================================================================
def ind_color_jfatl_digit(B, u, jlen=5, jph=-100):
    """FATL（39 抽头 FIR，系数与 smooth.FATL_TABLE 逐个核对相同）从第 38 根起直接求和，JJMA(5, 相位 −100, begin=38)，
    按 _Point×10^Digit（Digit=2 → u = 10 个 4 位点）取整；颜色 2 升 / 0 降 / 不变沿用（从第 39 根起）。"""
    c = B["c"].astype(float); T = np.asarray(SM.FATL_TABLE, float); n = len(c)
    f = np.convolve(c, T)[:n]; f[:len(T) - 1] = np.nan
    jf = SM.jjma(f, jlen, jph, begin=len(T) - 1)
    return _round_color(jf, np.asarray(u, float), len(T), 2.0, 0.0, 1.0)


# =====================================================================================
# 指标 3：Fisher_org_v1（15873）
# =====================================================================================
@njit(cache=False)
def _fisher_org_k(h, l, price, length, pt, first):
    n = len(h); F = np.full(n, np.nan); T = np.full(n, np.nan); V1 = 0.0
    F[first - 1] = 0.0
    for bar in range(first, n):
        smax = 0.0; smin = 9999999999.0
        for k in range(length):
            smax = max(smax, h[bar - k]); smin = min(smin, l[bar - k])
        if smax == smin: smax += pt[bar]
        w = (price[bar] - smin) / (smax - smin)
        V0 = (w - 0.5) + 0.67 * V1
        V0 = min(V0, 999.0); V0 = max(V0, -999.0)
        den = 1.0 - V0
        r2 = (1.0 + V0) / den if den != 0 else np.inf
        if r2 < 0.0000001: r2 = 1.0
        F[bar] = 0.5 * np.log(r2) + 0.5 * F[bar - 1]
        T[bar] = F[bar - 1]
        V1 = V0
    return F, T


def ind_fisher_org(B, P, length=7, ipc=1):
    """Fisher_org_v1：最近 7 根（含本根）最高最低（相等时最高 + _Point = 0.1×P）；Value = (wpr − 0.5) + 0.67×Value[−1]（只夹到 ±999）；
    Fish = 0.5·ln((1+V)/(1−V)) + 0.5·Fish[−1]，比值 < 1e−7（含负数）按 1；触发线 = 上一根 Fish。从第 7 根起（第 6 根 Fish=0）。"""
    p = PS(B, ipc).astype(float)
    pt = 0.1 * pd.Series(np.asarray(P, float)).bfill().ffill().to_numpy()
    return _fisher_org_k(B["h"].astype(float), B["l"].astype(float), p, int(length), pt, int(length))


# =====================================================================================
# 指标 4：XFatlXSatlCloud（19628）
# =====================================================================================
def ind_xfatl_xsatl(B, m1=4, l1=3, p1=15, m2=4, l2=5, p2=15, ipc=1):
    """主循环从第 39 根起（min_rates_1），FATL/SATL 的环形价格缓冲从第 39 根才开始写（之前的格子是 0）→ 用「前 39 根价格置 0」照搬。
    XFATL = XMA(JJMA3, ph15)(FATL, begin=39)；XSATL = XMA(JJMA5, ph15)(SATL, begin=min_rates_2=39+GetStartBars(JJMA)=69)
    （源码第二条线用的是 min_rates_2 而不是 min_rates_4，照字面）。缓冲 0 = XFATL，1 = XSATL。"""
    p = PS(B, ipc).astype(float).copy(); p[:39] = 0.0
    fat = SM.fatl(p, begin=0); sat = SM.satl(p, begin=0)
    mr2 = 39 + SM.get_start_bars(m1, l1, p1)
    xf = SM.xma(m1, fat, l1, p1, begin=39)
    xs = SM.xma(m2, sat, l2, p2, begin=mr2)
    return xf, xs


# =====================================================================================
# 指标 5：Directed_Movement（15575）
# =====================================================================================
def ind_directed_movement(B, n=14, m1=0, l1=12, p1=15, m2=4, l2=5, p2=15):
    """RSI(14, 收盘, MT5 口径) → XMA1 = SMA12（begin 14）→ XMA2 = JJMA5 ph15（begin 14+12=26）。缓冲 0 = XMA1，1 = XMA2。"""
    r = rsi_mt5(B["c"].astype(float), int(n))
    b2 = n + SM.get_start_bars(m1, l1, p1)
    x1 = SM.xma(m1, r, l1, p1, begin=n)
    x2 = SM.xma(m2, x1, l2, p2, begin=b2)
    return x1, x2


# =====================================================================================
# 指标 6：Laguerre_ADX（13997）
# =====================================================================================
@njit(cache=False)
def _laguerre_rsi_k(x, gamma, start):
    """Laguerre 四级滤波 + CU/(CU+CD)（Ehlers Laguerre RSI 写法）；状态从 0 起；CU+CD=0 时沿用上一个值（初值 0）。"""
    n = len(x); out = np.full(n, np.nan)
    L0 = 0.0; L1 = 0.0; L2 = 0.0; L3 = 0.0; last = 0.0
    for i in range(start, n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        L0 = (1 - gamma) * x[i] + gamma * L0A
        L1 = -gamma * L0 + L0A + gamma * L1A
        L2 = -gamma * L1 + L1A + gamma * L2A
        L3 = -gamma * L2 + L2A + gamma * L3A
        CU = 0.0; CD = 0.0
        if L0 >= L1: CU = L0 - L1
        else: CD = L1 - L0
        if L1 >= L2: CU += L1 - L2
        else: CD += L2 - L1
        if L2 >= L3: CU += L2 - L3
        else: CD += L3 - L2
        if CU + CD != 0: last = CU / (CU + CD)
        out[i] = last
    return out


def ind_laguerre_adx(B, n=14, gamma=0.764):
    """MT5 ADX(14) 的 +DI、−DI 各过一遍 Laguerre 滤波（gamma 0.764），从正序第 14 根起（倒序 limit = rates_total−15）。
    缓冲 0 = L(+DI)，1 = L(−DI)。"""
    pdi, mdi = adx_mt5(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), int(n))
    return _laguerre_rsi_k(pdi, gamma, int(n)), _laguerre_rsi_k(mdi, gamma, int(n))


# =====================================================================================
# 指标 7：iWPRSign（15771）
# =====================================================================================
def ind_iwprsign(B, n=14, up_lv=-30, dn_lv=-70):
    """WPR(14, MT5)：上一根 ≤ −70、本根 > −70 → 买箭头；上一根 ≥ −30、本根 < −30 → 卖箭头。箭头画在 低−3/8·ATR / 高+3/8·ATR（非 0）。
    从正序第 15 根起（倒序 limit = rates_total − 16）。"""
    w = wpr_mt5(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), int(n)); pw = shf(w)
    with np.errstate(invalid="ignore"):
        buy = (w > dn_lv) & (pw <= dn_lv); sell = (w < up_lv) & (pw >= up_lv)
    buy[:15] = False; sell[:15] = False
    return buy, sell


# =====================================================================================
# 指标 8：RAVI_Histogram（16100）
# =====================================================================================
def ind_ravi(B, fm=1, fl=7, sm=1, sl=65, ipc=1):
    """RAVI = 100 × (EMA7 − EMA65) / EMA65（两条 XMA 都是 EMA，begin 0，从第 0 根起递推）。缓冲 0。"""
    p = PS(B, ipc).astype(float)
    f = SM.xma(fm, p, fl, 15, begin=0); s = SM.xma(sm, p, sl, 15, begin=0)
    s = np.where(s == 0, 1.0, s)
    return 100.0 * (f - s) / s


# =====================================================================================
# 指标 9：TriXCandle（14107）
# =====================================================================================
def ind_trixcandle(B, n=14):
    """开/高/低/收各算 MT5 iTriX(14)；颜色（缓冲 4）= 2（TriX开 < TriX收）、0（>）、1（相等）。"""
    to = trix_mt5(B["o"].astype(float), n); tc = trix_mt5(B["c"].astype(float), n)
    with np.errstate(invalid="ignore"):
        col = np.where(to < tc, 2.0, np.where(to > tc, 0.0, 1.0))
    col[~(np.isfinite(to) & np.isfinite(tc))] = np.nan
    return col


# =====================================================================================
# 指标 10：Laguerre_ROC（14380）
# =====================================================================================
@njit(cache=False)
def _laguerre_roc_k(p, vp, gamma, start, pt):
    n = len(p); out = np.full(n, np.nan)
    r0 = (p[start - 1] - p[start - 1 - vp]) / p[start - 1 - vp] + pt
    L0 = r0; L1 = r0; L2 = r0; L3 = r0; last = 0.0
    for i in range(start, n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        roc = (p[i] - p[i - vp]) / p[i - vp] + pt
        L0 = (1 - gamma) * roc + gamma * L0A
        L1 = -gamma * L0 + L0A + gamma * L1A
        L2 = -gamma * L1 + L1A + gamma * L2A
        L3 = -gamma * L2 + L2A + gamma * L3A
        CU = 0.0; CD = 0.0
        if L0 >= L1: CU = L0 - L1
        else: CD = L1 - L0
        if L1 >= L2: CU += L1 - L2
        else: CD += L2 - L1
        if L2 >= L3: CU += L2 - L3
        else: CD += L3 - L2
        if CU + CD != 0: last = CU / (CU + CD)
        out[i] = last
    return out


def ind_laguerre_roc(B, vperiod=5, gamma=0.5, up_lv=0.75, dn_lv=0.25):
    """ROC = (C − C[−5])/C[−5] + _Point（外汇 _Point=0.00001，常数，对 Laguerre 后的比值几乎无影响）；四级 Laguerre 初值都取第 5 根的 ROC，
    从第 6 根起。LROC = CU/(CU+CD)。颜色（缓冲 2）：> 0.75 → 4，> 0.5 → 3，否则 2；再 < 0.25 → 0，< 0.5 → 1。"""
    v = _laguerre_roc_k(B["c"].astype(float), int(vperiod), gamma, int(vperiod) + 1, 1e-5)
    with np.errstate(invalid="ignore"):
        col = np.where(v > up_lv, 4.0, np.where(v > 0.5, 3.0, 2.0))
        col = np.where(v < dn_lv, 0.0, np.where(v < 0.5, 1.0, col))
    col[~np.isfinite(v)] = np.nan
    return col


# =====================================================================================
# 指标 11：i4_DRF_v2 / i4_DRF_v3（16418 / 16438）
# =====================================================================================
def ind_i4_drf(B, n=11, v3=False):
    """v2：最近 11 根（含本根）收盘差 > 0 记 +1，否则 −1；v3：最高价差 > 0 记 +1、最低价差 < 0 记 −1（两项独立）。
    和 ÷ 11 × 100；颜色（缓冲 1）：> 0 → 1，否则 0。从第 11 根起。"""
    if not v3:
        d = np.diff(B["c"].astype(float), prepend=np.nan)
        s = np.where(d > 0, 1.0, -1.0)
    else:
        dh = np.diff(B["h"].astype(float), prepend=np.nan); dl = np.diff(B["l"].astype(float), prepend=np.nan)
        s = np.where(dh > 0, 1.0, 0.0) - np.where(dl < 0, 1.0, 0.0)
    s[0] = np.nan
    tot = pd.Series(s).rolling(n).sum().to_numpy() / n * 100
    col = np.where(tot > 0, 1.0, 0.0); col[~np.isfinite(tot)] = np.nan; col[:n] = np.nan
    return col


# =====================================================================================
# 指标 12：ColorXvaMA_Digit_StDev（16478）
# =====================================================================================
def ind_xvama_digit_stdev(B, P, l1=15, l2=5, ph2=100, digit=2, k1=1.5, period=9):
    """X = EMA15(收)（begin 0）；L4 = int(15/4)=3、L8 = L12 = 1 根前的 X（环形缓冲没写过的格子按 0，只影响开头几根）；
    vel = X−X₃、acc = X−2X₃+X₁、aaa = X−3X₃+3X₁−X₁；vama = X+vel+acc/2+aaa/6；xvama = JJMA(5, 相位 100, begin=GetStartBars(EMA)=0)。
    颜色（缓冲 1）：按 _Point·10^Digit（= 10 个 4 位点）取整后上升 1、下降 0、不变沿用。
    点（缓冲 3/5 多、2/4 空）：用未取整的 xvama 的逐根差 d 和最近 9 个 d 的总体标准差 σ：d > 1.5σ → 多点，d < −1.5σ → 空点。"""
    X = SM.ema(B["c"].astype(float), l1, begin=0)
    L4 = int(l1 / 4); L8 = int(l1 / 8); L12 = int(l1 / 12)
    def lag(k): return np.nan_to_num(sh(X, k), nan=0.0) if k > 0 else X
    X4, X8, X12 = lag(L4), lag(L8), lag(L12)
    vel = X - X4; acc = X - 2 * X4 + X8; aaa = X - 3 * X4 + 3 * X8 - X12
    vama = X + vel + acc / 2 + aaa / 6
    xv = SM.jjma(vama, l2, ph2, begin=SM.get_start_bars(1, l1, 15))
    u = 10 ** (digit - 1) * np.asarray(P, float)
    col = _round_color(xv, u, 40, 1.0, 0.0, 0.0)
    bull, bear = stdev_dots(xv, 45, period, k1)
    return col, bull, bear


# =====================================================================================
# 指标 13：ROC2_VG（15640）
# =====================================================================================
def ind_roc2_vg(B, r1=8, r2=14):
    """两条 MOM（ROCType 默认 MOM）：缓冲 0 = C − C[−8]，缓冲 1 = C − C[−14]（从第 14 根起）。"""
    c = B["c"].astype(float)
    a = c - shf(c, r1); b = c - shf(c, r2); m = max(r1, r2)
    a[:m] = np.nan; b[:m] = np.nan
    return a, b


# =====================================================================================
# 指标 14：LeManSignal（15219）
# =====================================================================================
def ind_lemansignal(B, L=12):
    """第 i 根只用之前的 K 线：H1 = 前 1..L 根最高，H2 = 前 L+1..2L 根最高，H3 = 前 2..L+1 根最高，H4 = 前 L+2..2L+1 根最高（低点同理）。
    H3 ≤ H4 且 H1 > H2 → 买箭头；L3 ≥ L4 且 L1 < L2 → 卖箭头。从第 2L+3 根起。"""
    h = B["h"].astype(float); l = B["l"].astype(float)
    mh = rmax(h, L); ml = rmin(l, L)
    H1, H2, H3, H4 = shf(mh, 1), shf(mh, L + 1), shf(mh, 2), shf(mh, L + 2)
    L1, L2, L3, L4 = shf(ml, 1), shf(ml, L + 1), shf(ml, 2), shf(ml, L + 2)
    with np.errstate(invalid="ignore"):
        buy = (H3 <= H4) & (H1 > H2); sell = (L3 >= L4) & (L1 < L2)
    st = 2 * L + 3; buy[:st] = False; sell[:st] = False
    return buy, sell


# =====================================================================================
# 指标 15：KPrmSt（13928）
# =====================================================================================
def ind_kprmst(B, per1=14, per2=3, per3=3, per4=5):
    """环形数组存最近 14 根各自的「5 根最高/最低」⇒ 等于最近 18 根（含本根）的最高 HH / 最低 LL；
    res = round((C − LL)/(HH − LL)×100)（区间 0 时 50）；Ind = EMA3(res)，Sig = EMA3(Ind)（EMASeries 从第一个有效值起递推），
    输出两条都 NormalizeDouble(…,0) 取整。缓冲 0 = Ind，1 = Sig。"""
    w = per1 + per4 - 1
    hh = rmax(B["h"].astype(float), w); ll = rmin(B["l"].astype(float), w); c = B["c"].astype(float)
    rg = hh - ll
    with np.errstate(invalid="ignore", divide="ignore"):
        res = np.where(rg != 0, np.floor((c - ll) / np.where(rg != 0, rg, 1.0) * 100 + 0.5), 50.0)
    res[:w - 1] = np.nan
    b0 = w - 1
    ind = SM.ema(res, per2, begin=b0); sig = SM.ema(ind, per3, begin=b0 + 1)
    return np.floor(ind + 0.5), np.floor(sig + 0.5)


# =====================================================================================
# 指标 16：Go（15190）
# =====================================================================================
def ind_go(B, period=174):
    """Go = SMA174(收 − 开)/_Point；颜色（缓冲 1）：> 0 → 1，< 0 → 2，= 0 → 0（从第 175 根起）。"""
    v = sma(B["c"].astype(float) - B["o"].astype(float), period)
    col = np.where(v > 0, 1.0, np.where(v < 0, 2.0, 0.0)); col[:period + 1] = np.nan; col[~np.isfinite(v)] = np.nan
    return col


# =====================================================================================
# 指标 17：i-BandsPrice（13729）
# =====================================================================================
def ind_bandsprice(B, xlen=100, bper=100, bdev=2.0, smooth_=5, up_lv=25, dn_lv=-25, ipc=1):
    """xma = SMA100(收)；stdev = 2×sqrt(Σ(价−xma[t])²/100)（StdDevSeries，begin = GetStartBars(SMA,100)+1 = 101）；
    res = 100×(价 − (xma − stdev))/(2·stdev) − 50；jres = JJMA(5, 相位 100, begin 201)。
    颜色（缓冲 1）：> 25 → 4，> 0 → 3，否则 2；再 < −25 → 0，< 0 → 1。"""
    p = PS(B, ipc).astype(float)
    x = SM.sma(p, xlen, begin=0)
    b1 = SM.get_start_bars(0, xlen, 15) + 1
    sd = SM.stddev(p, x, bper, bdev, begin=b1)
    sdz = np.where(sd == 0, 1.0, sd)
    res = 100 * (p - (x - sd)) / (2 * sdz) - 50
    jr = SM.jjma(nz(res), smooth_, 100, begin=b1 + bper)
    with np.errstate(invalid="ignore"):
        col = np.where(jr > up_lv, 4.0, np.where(jr > 0, 3.0, 2.0))
        col = np.where(jr < dn_lv, 0.0, np.where(jr < 0, 1.0, col))
    col[~np.isfinite(jr)] = np.nan
    return col


# =====================================================================================
# 指标 18：ColorXdinMA_StDev（15304）
# =====================================================================================
def ind_xdinma_stdev(B, lm=10, lp=20, k1=1.5, period=9, ipc=1):
    """XdinMA = 2×SMA10 − SMA20（收盘，begin 0）；点：d = XdinMA[j] − XdinMA[j−1]，最近 9 个 d 的总体标准差 σ，
    d > 1.5σ → 多点（缓冲 3/5），d < −1.5σ → 空点（缓冲 2/4），从第 max(10,20)+1+9 = 30 根起。"""
    p = PS(B, ipc).astype(float)
    x = 2 * SM.sma(p, lm, begin=0) - SM.sma(p, lp, begin=0)
    bull, bear = stdev_dots(x, max(lm, lp) + 1 + period, period, k1)
    return x, bull, bear


# =====================================================================================
# 指标 19：ColorZerolagMomentumOSMA（13340）
# =====================================================================================
@njit(cache=False)
def _zl_osma_k(fast, s1, s2, i0):
    n = len(fast); out = np.full(n, np.nan)
    c1 = (s1 - 1.0) / s1; c2 = (s2 - 1.0) / s2
    slow1 = fast[i0] / s1; osma1 = (fast[i0] - slow1) / s2
    for i in range(i0 + 1, n):
        slow = fast[i] / s1 + slow1 * c1
        osma = (fast[i] - slow) / s2 + osma1 * c2
        out[i] = osma; slow1 = slow; osma1 = osma
    return out


def ind_zerolag_momentum_osma(B, s1=15, s2=15, F=(0.43, 0.26, 0.16, 0.10, 0.05), N=(8, 21, 34, 55, 89)):
    """FastTrend = 0.43·Mom8 + 0.26·Mom21 + 0.26·Mom34（源码 Osc3 误用 Factor2，照字面）+ 0.10·Mom55 + 0.05·Mom89（MT5 Momentum = 100·C/C[−n]）；
    SlowTrend = Fast/15 + Slow[−1]·14/15；OSMA = (Fast − Slow)/15 + OSMA[−1]·14/15。初值在第 3·89+2 = 269 根（Slow=Fast/15、OSMA=(Fast−Slow)/15），
    从第 270 根起输出。缓冲 0 = OSMA。"""
    c = B["c"].astype(float)
    m = [momentum_mt5(c, k) for k in N]
    fast = F[0] * m[0] + F[1] * m[1] + F[1] * m[2] + F[3] * m[3] + F[4] * m[4]
    i0 = 3 * max(N) + 2
    if len(c) <= i0 + 1: return np.full(len(c), np.nan)
    return _zl_osma_k(nz(fast), float(s1), float(s2), i0)


# =====================================================================================
# 指标 20：ColorSchaffTriXTrendCycle（13488）
# =====================================================================================
@njit(cache=False)
def _schaff_k(macd, cyc):
    """ColorSchaff*TrendCycle 的 OnCalculate：环形数组 MACD[]/ST[] 长度 Cycle，Count[] 初值全 0、static count=1
    （所以第 1、2 根都写在 0 号格，照源码）；从正序第 1 根起，STC[0] = 0；Factor = 0.5。"""
    n = len(macd); stc = np.zeros(n); M = np.zeros(cyc); ST = np.zeros(cyc)
    cnt_arr = np.zeros(cyc, np.int64); count = 1; st1 = False; st2 = False
    for i in range(1, n):
        b0 = cnt_arr[0]; b1 = cnt_arr[1]
        M[b0] = macd[i]
        lo = M.min(); hi = M.max()
        if hi - lo != 0: ST[b0] = (M[b0] - lo) / (hi - lo) * 100
        else: ST[b0] = ST[b1]
        if st1: ST[b0] = 0.5 * (ST[b0] - ST[b1]) + ST[b1]
        st1 = True
        lo = ST.min(); hi = ST.max()
        if hi - lo != 0: stc[i] = (ST[b0] - lo) / (hi - lo) * 200 - 100
        else: stc[i] = stc[i - 1]
        if st2: stc[i] = 0.5 * (stc[i] - stc[i - 1]) + stc[i - 1]
        st2 = True
        if i < n - 1:
            count -= 1
            if count < 0: count = cyc - 1
            for k in range(cyc):
                v = k + count
                if v > cyc - 1: v -= cyc
                cnt_arr[k] = v
    return stc


def ind_schaff_trix(B, fast=23, slow=50, cycle=10, hi=60, lo=-60):
    """MACD = TriX23 − TriX50（MT5 iTriX，收盘；还没出值时按 0）→ Schaff 双重随机（Cycle 10，Factor 0.5）= STC（−100..+100）。
    颜色（缓冲 1，从第 3·50+10+1−1 = 160 根起）：STC > 0：> 60 时 升/平 7、降 6；否则 升/平 5、降 4；STC < 0：< −60 时 降 0、升/平 1；
    否则 降 2、升/平 3；STC = 0 → 4。"""
    c = B["c"].astype(float)
    stc = _schaff_k(nz(trix_mt5(c, fast) - trix_mt5(c, slow)), int(cycle))
    d = stc - shf(stc)
    col = np.full(len(c), 4.0)
    col = np.where(stc > 0, np.where(stc > hi, np.where(d >= 0, 7.0, 6.0), np.where(d >= 0, 5.0, 4.0)), col)
    col = np.where(stc < 0, np.where(stc < lo, np.where(d < 0, 0.0, 1.0), np.where(d < 0, 2.0, 3.0)), col)
    col[:3 * max(fast, slow) + cycle] = np.nan
    return col


# =====================================================================================
# 指标 21：ColorJ2JMAStDev（15331）
# =====================================================================================
def ind_j2jma_stdev(B, l1=5, l2=5, ph1=100, ph2=100, k1=1.5, period=9, ipc=1):
    """J2JMA = JJMA(5, 相位 100, begin 30)(JJMA(5, 相位 100, begin 0)(收盘))；点：d = 线[j] − 线[j−1]，最近 9 个 d 的总体标准差 σ，
    d > 1.5σ → 多点，d < −1.5σ → 空点，从第 60+9 = 69 根起。"""
    p = PS(B, ipc).astype(float)
    j1 = SM.jjma(p, l1, ph1, begin=0); j2 = SM.jjma(j1, l2, ph2, begin=30)
    bull, bear = stdev_dots(j2, 60 + period, period, k1)
    return j2, bull, bear


# =====================================================================================
# 指标 22：ColorXXDPO（13525）
# =====================================================================================
def ind_xxdpo(B, m1=7, l1=21, p1=15, m2=4, l2=5, p2=100, ipc=1):
    """x1 = XMA(T3, 21, 曲率 15)(收盘, begin 0)；DPO = 价 − x1；XXDPO = XMA(JJMA, 5, 相位 100)(DPO, begin = GetStartBars(T3)=0)。缓冲 0。"""
    p = PS(B, ipc).astype(float)
    x1 = SM.xma(m1, p, l1, p1, begin=0)
    return SM.xma(m2, p - x1, l2, p2, begin=SM.get_start_bars(m1, l1, p1))


# =====================================================================================
# 指标 23：ColorZerolagJJRSX（13854，用 JJRSX）
# =====================================================================================
def ind_jjrsx(B, length=8, smooth_=8, phase=100, ipc=1):
    """JJRSX.mq5：dp = 价格 − 前价格（从第 1 根起）；jrsx = JurX(dp)/JurX(|dp|)（begin 1），夹到 ±1，再 JJMA(Smooth, phase, begin 1)。
    分母为 0 时源码给 EMPTY_VALUE（会弄坏 JJMA），这里沿用上一个值（只可能出现在最开头）。JJMA 还没出值时按 0。"""
    p = PS(B, ipc).astype(float)
    dp = np.r_[0.0, np.diff(p)]
    u = SM.jurx(dp, length, begin=1); d = SM.jurx(np.abs(dp), length, begin=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.clip(u / d, -1, 1)
    r = np.where(d == 0, np.nan, r); r[0] = 0.0
    r = pd.Series(r).ffill().fillna(0.0).to_numpy()
    return nz(SM.jjma(r, smooth_, phase, begin=1))


@njit(cache=False)
def _slow_k(fast, sm, start):
    n = len(fast); out = np.full(n, np.nan); c = (sm - 1.0) / sm
    out[start] = fast[start] / sm
    for i in range(start + 1, n):
        out[i] = fast[i] / sm + out[i - 1] * c
    return out


def ind_zerolag_jjrsx(B, sm=15, smooth_=8, phase=100, F=(0.05, 0.10, 0.16, 0.26, 0.43), N=(8, 21, 34, 55, 89)):
    """Fast = 0.05·J8 + 0.10·J21 + 0.10·J34（源码 Osc3 误用 Factor2，照字面）+ 0.26·J55 + 0.43·J89（Jk = JJRSX(k, Smooth 8, 相位 100)）；
    Slow = Fast/15 + Slow[−1]·14/15，初值在第 3·32+2 = 98 根（Slow = Fast/15），Fast 也从第 98 根起有效。缓冲 0 = Fast，1 = Slow。"""
    J = [ind_jjrsx(B, k, smooth_, phase) for k in N]
    fast = F[0] * J[0] + F[1] * J[1] + F[1] * J[2] + F[3] * J[3] + F[4] * J[4]
    st = 3 * 32 + 2
    if len(fast) <= st + 1: return np.full(len(fast), np.nan), np.full(len(fast), np.nan)
    slow = _slow_k(fast, float(sm), st)
    fast = fast.copy(); fast[:st] = np.nan
    return fast, slow


# =====================================================================================
# 各 EA
# =====================================================================================
def X13895(D, c):
    """Exp_KalmanFilter（H3）：CopyBuffer 取 3 个但用 Col[1]、Col[0]（= 第 j−1、j−2 根颜色，源码下标错位，照字面）：
    j−1 为 1 → 平空，且 j−2 为 0 → 开多；j−1 为 0 → 平多，且 j−2 为 1 → 开空。"""
    tf = "H3"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_kalman(B); c1 = shf(col, 1); c0 = shf(col, 2)
    up = c1 == 1; dn = c1 == 0
    bo = up & (c0 == 0); so = dn & (c0 == 1)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_13895_Exp_KalmanFilter", tf, warm=10)


def X19653(D, c):
    """Exp_ColorJFatl_Digit_Tm_Plus（H4）：颜色变 2 → 开多（2 → 平空），变 0 → 开空（0 → 平多）；持仓超过 240 分钟平。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_jfatl_digit(B, 10 * P)
    bo, bc, so, sc = level_flags(col, [2.0], [0.0])
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_19653_Exp_ColorJFatl_Digit_Tm_Plus", tf, warm=74, maxhold=240)


def X15873(D, c):
    """Exp_Fisher_org_v1（H8）：Fish 上穿触发线（前一根 ≤）→ 开多，Fish > 触发线 → 平空；反之对称。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    F, T = ind_fisher_org(B, P)
    bo, bc, so, sc = cross_flags(F, T, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15873_Exp_Fisher_org_v1", tf, warm=12)


def X19628(D, c):
    """Exp_XFatlXSatlCloud_Duplex（H4，多空两个 magic）：多本子：XFATL 上穿 XSATL（前一根 ≤）开多，XFATL < XSATL 平多；
    空本子：XFATL 下穿 XSATL 开空，XFATL > XSATL 平空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    xf, xs = ind_xfatl_xsatl(B)
    bo, bc, so, sc = cross_flags(xf, xs, strict_prev=False)
    return exp_duplex(D, B, bo, bc, so, sc, P, c, "mt5_19628_Exp_XFatlXSatlCloud_Duplex", tf, warm=110)


def X15575(D, c):
    """Exp_Directed_Movement（H4）：SMA12(RSI14) 上穿 JJMA5 平滑线（前一根 ≤）→ 开多，在上方 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    x1, x2 = ind_directed_movement(B)
    bo, bc, so, sc = cross_flags(x1, x2, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15575_Exp_Directed_Movement", tf, warm=60)


def X13997(D, c):
    """Exp_Laguerre_ADX（H4）：L(+DI) 上穿 L(−DI)（前一根严格 <）→ 开多，L(+DI) > L(−DI) → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_laguerre_adx(B)
    bo, bc, so, sc = cross_flags(up, dn, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13997_Exp_Laguerre_ADX", tf, warm=20)


def X15771(D, c):
    """Exp_iWPRSign（H1）：买箭头 → 开多并平空，卖箭头 → 开空并平多；本根没箭头按最近一个箭头平反向仓。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    buy, sell = ind_iwprsign(B)
    exl, exs = arrow_close(buy, sell)
    return exp_net(D, B, buy, exl, sell, exs, P, c, "mt5_15771_Exp_iWPRSign", tf, warm=20)


def X16100(D, c):
    """Exp_RAVI_Histogram（H4）：RAVI 上穿 +0.1（前一根 ≤）→ 开多，RAVI > 0.1 → 平空；下穿 −0.1 → 开空，RAVI < −0.1 → 平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_ravi(B); pv = shf(v)
    with np.errstate(invalid="ignore"):
        up = v > 0.1; dn = v < -0.1
        bo = up & (pv <= 0.1); so = dn & (pv >= -0.1)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_16100_Exp_RAVI_Histogram", tf, warm=100)


def X16872(D, c):
    """Exp_ColorJFatl_Digit_ReOpen（H4）：信号同 19653（颜色变 2 开多 / 变 0 开空，2 平空 / 0 平多），无持仓时间限制；
    源码的「盈利每 300 点加仓、最多 10 次」按单仓忽略。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_jfatl_digit(B, 10 * P)
    bo, bc, so, sc = level_flags(col, [2.0], [0.0])
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_16872_Exp_ColorJFatl_Digit_ReOpen", tf, warm=74)


def X14107(D, c):
    """Exp_TriXCandle（H4）：TriX 蜡烛颜色变 2（TriX开 < TriX收）→ 开多，2 → 平空；变 0 → 开空，0 → 平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_trixcandle(B)
    bo, bc, so, sc = level_flags(col, [2.0], [0.0])
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14107_Exp_TriXCandle", tf, warm=45)


def X14380(D, c):
    """Exp_Laguerre_ROC（H8）：颜色变 4（LROC > 0.75）→ 开多，颜色 > 2（LROC > 0.5）→ 平空；变 0（< 0.25）→ 开空，颜色 < 2（< 0.5）→ 平多。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_laguerre_roc(B); pc = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 4) & (pc < 4); so = (col == 0) & (pc > 0)
        sc = col > 2; bc = col < 2
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14380_Exp_Laguerre_ROC", tf, warm=12)


def X16418(D, c):
    """Exp_i4_DRF_v2（H4，TrendMode=DIRECT）：颜色变 1 → 开多，1 → 平空；变 0 → 开空，0 → 平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = level_flags(ind_i4_drf(B, 11, v3=False), [1.0], [0.0])
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_16418_Exp_i4_DRF_v2", tf, warm=15)


def X16478(D, c):
    """Exp_ColorXvaMA_Digit_StDev（H4）：开仓 POINT：多点 → 开多，空点 → 开空；平仓 DIRECT：颜色 0 → 平多，颜色 1 → 平空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col, bull, bear = ind_xvama_digit_stdev(B, P)
    with np.errstate(invalid="ignore"):
        bc = col < 1; sc = col > 0
    return exp_net(D, B, bull, bc, bear, sc, P, c, "mt5_16478_Exp_ColorXvaMA_Digit_StDev", tf, warm=50)


def X15640(D, c):
    """Exp_ROC2_VG（H4，Invert=false）：MOM8 上穿 MOM14（前一根 ≤）→ 开多，MOM8 > MOM14 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    a, b = ind_roc2_vg(B)
    bo, bc, so, sc = cross_flags(a, b, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15640_Exp_ROC2_VG", tf, warm=20)


def X16438(D, c):
    """Exp_i4_DRF_v3（H4，TrendMode=DIRECT）：同 16418，指标换成高低点版。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = level_flags(ind_i4_drf(B, 11, v3=True), [1.0], [0.0])
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_16438_Exp_i4_DRF_v3", tf, warm=15)


def X15219(D, c):
    """Exp_LeManSignal（H4）：只有买箭头 → 开多并平空，只有卖箭头 → 开空并平多；两种同时出现 → 什么都不做；
    没有单独箭头时往前找最近一根「只有一种箭头」的 K 线，按它的方向平反向仓。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    buy, sell = ind_lemansignal(B)
    u1 = buy & ~sell; d1 = sell & ~buy
    exl, exs = arrow_close(u1, d1)
    return exp_net(D, B, u1, exl, d1, exs, P, c, "mt5_15219_Exp_LeManSignal", tf, warm=30)


def X13928(D, c):
    """Exp_KPrmSt（H6）：Ind 上穿 Sig（前一根 ≤，均为取整后的值）→ 开多，Ind > Sig → 平空；反之对称。"""
    tf = "H6"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    a, b = ind_kprmst(B)
    bo, bc, so, sc = cross_flags(a, b, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13928_Exp_KPrmSt", tf, warm=25)


def X15190(D, c):
    """Exp_Go（H1）：颜色由 2 变 1 → 开多，由 1 变 2 → 开空；颜色 1 → 平空，颜色 2 → 平多。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_go(B); pc = shf(col)
    up = col == 1; dn = col == 2
    bo = up & (pc == 2); so = dn & (pc == 1)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_15190_Exp_Go", tf, warm=180)


def X13729(D, c):
    """Exp_i-BandsPrice（H1）：颜色变 4（> 25）→ 开多，颜色 > 1（≥ 0）→ 平空；变 0（< −25）→ 开空，颜色 < 2（< 0）→ 平多。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_bandsprice(B); pc = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 4) & (pc < 4); so = (col == 0) & (pc > 0)
        sc = col > 1; bc = col < 2
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13729_Exp_i-BandsPrice", tf, warm=240)


def X15304(D, c):
    """Exp_ColorXdinMA_StDev（H4）：开仓 POINT：多点 → 开多，空点 → 开空；平仓 DIRECT：线下降（j < j−1）→ 平多，上升 → 平空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    x, bull, bear = ind_xdinma_stdev(B); px = shf(x)
    with np.errstate(invalid="ignore"):
        bc = px > x; sc = px < x
    return exp_net(D, B, bull, bc, bear, sc, P, c, "mt5_15304_Exp_ColorXdinMA_StDev", tf, warm=35)


def X13340(D, c):
    """Exp_ColorZerolagMomentumOSMA（H4）：OSMA 由降转升（j−1 < j 且 j−2 > j−1）→ 开多，上升 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_zerolag_momentum_osma(B), strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13340_Exp_ColorZerolagMomentumOSMA", tf, warm=275)


def X13488(D, c):
    """Exp_ColorSchaffTriXTrendCycle（H4）：颜色 > 5（STC > 60）→ 平空，且前一根 < 6 → 开多；颜色 < 2（STC < −60）→ 平多，且前一根 > 1 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_schaff_trix(B); pc = shf(col)
    with np.errstate(invalid="ignore"):
        up = col > 5; dn = col < 2
        bo = up & (pc < 6); so = dn & (pc > 1)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_13488_Exp_ColorSchaffTriXTrendCycle", tf, warm=166)


def X15331(D, c):
    """Exp_ColorJ2JMAStDev（H4）：开仓 POINT：多点 → 开多，空点 → 开空；平仓 DIRECT：线下降 → 平多，上升 → 平空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    x, bull, bear = ind_j2jma_stdev(B); px = shf(x)
    with np.errstate(invalid="ignore"):
        bc = px > x; sc = px < x
    return exp_net(D, B, bull, bc, bear, sc, P, c, "mt5_15331_Exp_ColorJ2JMAStDev", tf, warm=73)


def X13525(D, c):
    """Exp_ColorXXDPO（H6）：XXDPO 由降转升 → 开多，上升 → 平空；由升转降 → 开空，下降 → 平多。"""
    tf = "H6"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_xxdpo(B), strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13525_Exp_ColorXXDPO", tf, warm=40)


def X13854(D, c):
    """Exp_ColorZerolagJJRSX（H4）：Fast 上穿 Slow（前一根严格 <）→ 开多，Fast > Slow → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    f, s = ind_zerolag_jjrsx(B)
    bo, bc, so, sc = cross_flags(f, s, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13854_Exp_ColorZerolagJJRSX", tf, warm=102)


FUNCS = [X13895, X19653, X15873, X19628, X15575, X13997, X15771, X16100, X16872, X14107, X14380, X16418, X16478,
         X15640, X16438, X15219, X13928, X15190, X13729, X15304, X13340, X13488, X15331, X13525, X13854]
