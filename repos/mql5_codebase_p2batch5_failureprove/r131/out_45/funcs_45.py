# -*- coding: utf-8 -*-
"""第 45 批：list_45.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_45.md，28 个的去留见 triage_45.json。
本批全部是 Kositsin 的 Exp_ 系列（TradeAlgorithms.mqh，净额账户单仓，SL 1000 / TP 2000 points → 100 / 200 个 4 位点）。
每个自定义指标翻成一个 ind_* 函数；Kositsin 平滑库一律用 smooth.py（SM.xma / SM.sma / SM.jjma / SM.price_series），不自己重写。
通用工具（stopsP、run_book2(capf)、tf_bars、tf_points、exp_net、arrow_close、*_flags、rsi_mt5、rvi_mt5、momentum_mt5、
wpr_mt5、cci_x、ind_bezier、_schaff_k）照抄第 32/35/39/40/43 批，保持各批一致。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑用 SM.xxx 调
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit
from math import comb


# =====================================================================================
# 小工具（照抄第 40 批）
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
def _b(x): return np.asarray(x, bool)


def srv_hm(t):
    """服务器时间（UTC+2）一天里的分钟数。"""
    return ((np.asarray(t) + SRV) // MIN) % 1440


def PS(B, ipc):
    return SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"])


TFMS = {"M30": 30 * MIN, "H1": H, "H2": 2 * H, "H3": 3 * H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H, "H12": 12 * H, "D1": DAY}


def tf_bars(D, tf):
    """M30/H1/H4 按 eng 默认（UTC 整点）；H2/H3/H6/H8/H12 按服务器零点对齐；D1 按服务器日。"""
    if tf == "D1":
        return bars(D, DAY, SRV)
    if tf in ("H2", "H3", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）的价格：M30/H1/H4 = ATR14/PTS；D1 = 最后一根已收盘 H1 的 ATR14/12；
    H2/H3/H6/H8/H12 = 该 K 线收盘时刻之前最后一根已收盘 H4 的 ATR14/25。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    if tf == "D1":
        Bb = bars(D, H); a = atr(Bb, 14) / PTS["H1"]; ms = H
    else:
        Bb = bars(D, 4 * H); a = atr(Bb, 14) / PTS["H4"]; ms = 4 * H
    idx = np.searchsorted(Bb["t"] + ms, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, a[np.clip(idx, 0, None)], np.nan)


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, capf=None):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组（同一根可能同时平多和平空）。
    第 j 根收盘出信号，第 j+1 根开盘先平后开（平仓那一分钟可以进新单）。capf(s)：额外的强制平仓分钟（每天 23:59 平仓）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if capf is not None: cap = min(cap, capf(s))
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def daily_close_capf(D, hm=23 * 60 + 59):
    """TimeTrade 默认 0:00–23:59：服务器 23:59 那一分钟不在交易时段 → 平掉全部持仓（在这一分钟开盘价平）。"""
    idx = np.flatnonzero(srv_hm(D["t"]) == hm); n = len(D["o"])
    def f(s):
        k = np.searchsorted(idx, s)
        return int(idx[k]) if k < len(idx) else n
    return f


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN, capf=None):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开；买卖同根都有时买优先。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo = _b(bo).copy(); so = _b(so).copy(); bc = _b(bc).copy(); sc = _b(sc).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold, capf=capf)


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = _b(up); dn = _b(dn)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


def slope_flags(v, strict_prev=True):
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] 比 v[j−2] 低（strict：<；否则 ≤）→ 开多；反之对称。
    返回 (bo, bc, so, sc)。"""
    v0, v1, v2 = sh(v, 2), sh(v, 1), np.asarray(v, float)
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        if strict_prev:
            bo = rise & (v0 > v1); so = fall & (v0 < v1)
        else:
            bo = rise & (v0 >= v1); so = fall & (v0 <= v1)
    return bo, fall, so, rise


def cross_flags(a, b, strict_prev=False):
    """主线/信号线：a[j] > b[j] → 平空，且 a[j−1] ≤ b[j−1]（strict：<）→ 开多；反之对称。"""
    a = np.asarray(a, float); b = np.asarray(b, float); pa, pb = sh(a), sh(b)
    with np.errstate(invalid="ignore"):
        up = a > b; dn = a < b
        if strict_prev:
            bo = up & (pa < pb); so = dn & (pa > pb)
        else:
            bo = up & (pa <= pb); so = dn & (pa >= pb)
    return bo, dn, so, up


def state_flags(up, dn):
    """区域/颜色状态：up[j] → 平空，且 up[j−1] 不成立 → 开多；dn[j] → 平多，且 dn[j−1] 不成立 → 开空。"""
    up = _b(up); dn = _b(dn)
    pu = np.r_[False, up[:-1]]; pd_ = np.r_[False, dn[:-1]]
    return up & ~pu, dn, dn & ~pd_, up


# =====================================================================================
# MT5 内置指标（照抄第 35/39/40 批）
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


def rvi_mt5(B, n=10):
    """MT5 RVI.mq5 主线：Σ_n[(C−O)+2(C1−O1)+2(C2−O2)+(C3−O3)] / Σ_n[(H−L)+2(…)+…]。"""
    co = B["c"] - B["o"]; hl = B["h"] - B["l"]
    v1 = co + 2 * sh(co) + 2 * sh(co, 2) + sh(co, 3); v2 = hl + 2 * sh(hl) + 2 * sh(hl, 2) + sh(hl, 3)
    s1 = pd.Series(v1).rolling(n).sum().to_numpy(); s2 = pd.Series(v2).rolling(n).sum().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(s2 != 0, s1 / s2, s1)
    return r


def momentum_mt5(x, n):
    """MT5 iMomentum = 100 × x[t] / x[t−n]。"""
    x = np.asarray(x, float); return 100.0 * x / sh(x, n)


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


def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        return (x - m) / np.where(md == 0, np.nan, 0.015 * md)


# =====================================================================================
# 指标 1：FatlSatlOsma（12579）
# =====================================================================================
FATL39 = np.array([0.4360409450, 0.3658689069, 0.2460452079, 0.1104506886, -0.0054034585, -0.0760367731, -0.0933058722,
                   -0.0670110374, -0.0190795053, 0.0259609206, 0.0502044896, 0.0477818607, 0.0249252327, -0.0047706151,
                   -0.0272432537, -0.0338917071, -0.0244141482, -0.0055774838, 0.0128149838, 0.0226522218, 0.0208778257,
                   0.0100299086, -0.0036771622, -0.0136744850, -0.0160483392, -0.0108597376, -0.0016060704, 0.0069480557,
                   0.0110573605, 0.0095711419, 0.0040444064, -0.0023824623, -0.0067093714, -0.0072003400, -0.0047717710,
                   0.0005541115, 0.0007860160, 0.0130129076, 0.0040364019])
SATL65 = np.array([0.0982862174, 0.0975682269, 0.0961401078, 0.0940230544, 0.0912437090, 0.0878391006, 0.0838544303,
                   0.0793406350, 0.0743569346, 0.0689666682, 0.0632381578, 0.0572428925, 0.0510534242, 0.0447468229,
                   0.0383959950, 0.0320735368, 0.0258537721, 0.0198005183, 0.0139807863, 0.0084512448, 0.0032639979,
                   -0.0015350359, -0.0059060082, -0.0098190256, -0.0132507215, -0.0161875265, -0.0186164872, -0.0205446727,
                   -0.0219739146, -0.0229204861, -0.0234080863, -0.0234566315, -0.0231017777, -0.0223796900, -0.0213300463,
                   -0.0199924534, -0.0184126992, -0.0166377699, -0.0147139428, -0.0126796776, -0.0105938331, -0.0084736770,
                   -0.0063841850, -0.0043466731, -0.0023956944, -0.0005535180, 0.0011421469, 0.0026845693, 0.0040471369,
                   0.0052380201, 0.0062194591, 0.0070340085, 0.0076266453, 0.0080376628, 0.0083037666, 0.0083694798,
                   0.0082901022, 0.0080741359, 0.0077543820, 0.0073260526, 0.0068163569, 0.0062325477, 0.0056078229,
                   0.0049516078, 0.0161380976])


def fir(x, coef, start):
    """y[t] = Σ_k coef[k]·x[t−k]（源码逐项展开的 FIR），t < start 为 NaN。"""
    x = np.asarray(x, float); n = len(x); y = np.full(n, np.nan); K = len(coef)
    if n >= K:
        W = np.lib.stride_tricks.sliding_window_view(x, K)       # W[i] = x[i .. i+K−1]，对应 t = i+K−1
        y[K - 1:] = W @ coef[::-1]
    y[:start] = np.nan
    return y


def ind_fatl_satl_osma(B):
    """FatlSatlOsma.mq5（Shmatkov）：价格 = 收盘（iCustom 只传 Shift=0，OnCalculate 短格式默认 PRICE_CLOSE）；
    值 = (FATL39 − SATL65)/_Point，从第 64 根起（min_rates_total−1）。/_Point 只是缩放，不影响斜率判断。"""
    c = B["c"]; return fir(c, FATL39, 64) - fir(c, SATL65, 64)


# =====================================================================================
# 指标 2：RangeExpansionIndex（12529，DeMark REI）
# =====================================================================================
@njit(cache=False)
def _rei_k(h, l, c, per):
    n = len(c); out = np.full(n, np.nan); first = per + 8 - 1
    for bar in range(first, n):
        s = 0.0; a = 0.0
        for k in range(per):
            i = bar - k
            d1 = h[i] - h[i - 2]; d2 = l[i] - l[i - 2]
            z1 = 0 if (h[i - 2] < c[i - 7] and h[i - 2] < c[i - 8] and h[i] < h[i - 5] and h[i] < h[i - 6]) else 1
            z2 = 0 if (l[i - 2] > c[i - 7] and l[i - 2] > c[i - 8] and l[i] > l[i - 5] and l[i] > l[i - 6]) else 1
            s += z1 * z2 * (d1 + d2)
            a += abs(d1) + abs(d2)
        out[bar] = s / a * 100 if a != 0 else 0.0
    return out


def ind_rei(B, per=8):
    """RangeExpansionIndex.mq5：每根 i 的 SubValue = num_zero1·num_zero2·((H−H[−2])+(L−L[−2]))，AbsValue = |H−H[−2]|+|L−L[−2]|；
    REI = 100·Σ_8 SubValue / Σ_8 AbsValue（分母 0 给 0），从第 per+8−1 根起。"""
    return _rei_k(B["h"], B["l"], B["c"], int(per))


# =====================================================================================
# 指标 3：Candles_Smoothed（15188）
# =====================================================================================
def ind_candles_smoothed(B, method=3, length=30, phase=100):
    """Candles_Smoothed.mq5：O/H/L/C 各自 XMA（默认 LWMA 30，begin 0）；颜色缓冲 4：平滑开 < 平滑收 → 0，否则 1；
    只在 bar > StartBars（= GetStartBars+1 = 31）时上色，之前 NaN。"""
    xo = SM.xma(method, B["o"], length, phase, begin=0); xc = SM.xma(method, B["c"], length, phase, begin=0)
    with np.errstate(invalid="ignore"):
        col = np.where(xo < xc, 0.0, 1.0)
    sb = SM.get_start_bars(method, length, phase) + 1
    col[:sb + 1] = np.nan; col[~(np.isfinite(xo) & np.isfinite(xc))] = np.nan
    return col


# =====================================================================================
# 指标 4：AroonHornSign（15336）
# =====================================================================================
@njit(cache=False)
def _aroon_horn_k(h, l, per, first):
    """每根 bar：k_h = 最近 per 根（含本根）里最高价距今几根（同值取最新），k_l 同理（最低）；
    BULLS = round(100 − (k_h+0.5)·100/per)，BEARS = round(100 − (k_l+0.5)·100/per)（NormalizeDouble(…,0)）；
    trend：BULLS>BEARS 且 BULLS≥50 → +1；BULLS<BEARS 且 BEARS≥50 → −1；否则沿用。trend 由 −1 变 +1 → 买箭头，+1 变 −1 → 卖箭头。"""
    n = len(h); up = np.zeros(n, np.bool_); dn = np.zeros(n, np.bool_); tp = 0
    for bar in range(first, n):
        if bar - per + 1 < 0: continue
        kh = 0; kl = 0; mh = h[bar]; ml = l[bar]
        for k in range(1, per):
            if h[bar - k] > mh: mh = h[bar - k]; kh = k
            if l[bar - k] < ml: ml = l[bar - k]; kl = k
        bulls = np.floor(100.0 - (kh + 0.5) * 100.0 / per + 0.5)
        bears = np.floor(100.0 - (kl + 0.5) * 100.0 / per + 0.5)
        tr = tp
        if bulls > bears and bulls >= 50: tr = 1
        if bulls < bears and bears >= 50: tr = -1
        if tp < 0 and tr > 0: up[bar] = True
        if tp > 0 and tr < 0: dn[bar] = True
        tp = tr
    return up, dn


def ind_aroon_horn_sign(B, per=9):
    """AroonHornSign.mq5：箭头（缓冲 1 = 买，缓冲 0 = 卖）。ATR(10) 只决定箭头画在哪，不影响有无。从第 max(9,10)−1 = 9 根起。"""
    return _aroon_horn_k(B["h"], B["l"], int(per), 9)


# =====================================================================================
# 指标 5：ColorXMUV（18434）
# =====================================================================================
def ind_color_xmuv(B, method=0, length=14, phase=15):
    """ColorXMUV.mq5：x = (H+L+C+L)/2（阴线）、(H+L+C+H)/2（阳线）、(H+L+C+C)/2（平）；价 = ((x−L)+(x−H))/2，为 0 时用收盘；
    线 = XMA(价)（默认 SMA14，begin 0）；颜色：上升 2，下降 0，持平 1（从第 1 根起）。"""
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]
    x = np.where(c < o, (h + l + c + l) / 2, np.where(c > o, (h + l + c + h) / 2, (h + l + c + c) / 2))
    p = ((x - l) + (x - h)) / 2; p = np.where(p == 0, c, p)
    v = SM.xma(method, p, length, phase, begin=0); pv = sh(v)
    with np.errstate(invalid="ignore"):
        col = np.where(pv < v, 2.0, np.where(pv > v, 0.0, 1.0))
    col[~(np.isfinite(v) & np.isfinite(pv))] = np.nan
    return col


# =====================================================================================
# 指标 6：Modified_Optimum_Elliptic_Filter（12549）
# =====================================================================================
@njit(cache=False)
def _moef_k(p):
    n = len(p); y = np.zeros(n)
    for bar in range(n):
        if bar > 4:
            y[bar] = (0.13785 * (2 * p[bar] - p[bar - 1]) + 0.0007 * (2 * p[bar - 1] - p[bar - 2])
                      + 0.13785 * (2 * p[bar - 2] - p[bar - 3]) + 1.2103 * y[bar - 1] - 0.4867 * y[bar - 2])
        else:
            y[bar] = p[bar]
    return y


def ind_moef(B):
    """Modified_Optimum_Elliptic_Filter.mq5（Ehlers）：价 = 中价 (H+L)/2；bar ≤ 4 时 = 价，之后
    y = 0.13785(2p−p1) + 0.0007(2p1−p2) + 0.13785(2p2−p3) + 1.2103·y1 − 0.4867·y2。"""
    return _moef_k((B["h"] + B["l"]) / 2.0)


# =====================================================================================
# 指标 7：DigVariation（13554）
# =====================================================================================
DIG_SP1 = np.array([0.2926875484300, 0.2698679548204, 0.2277786802786, 0.1726588586020, 0.1124127695806, 0.0550645669333,
                    0.00733791069745, -0.02637426808863, -0.0445334647733, -0.0483673837716, -0.0412219004631,
                    -0.02759007317598, -0.01206738017651, 0.001567315986223, 0.01094916192054, 0.01530469318242,
                    0.01532526278128, 0.01296015381098, 0.01157140552294, -0.00533181209765])


def ind_digvariation(B, period=12):
    """DigVariation.mq5（MA 方法 SMA，SmoothPower dig_1，价格 = 收盘）：ma = SMA12(价, begin 0)；vr = SMA12(价 − ma, begin 12)；
    calc = 1000·(价 − (ma + vr))；输出 = calc 的 20 抽头 FIR（dig_1 系数），从第 GetStartBars·2+52 = 76 根起。"""
    p = B["c"]
    ma_ = SM.sma(p, period, begin=0)
    vr = SM.sma(nz(p - ma_), period, begin=period)
    calc = 1000.0 * (p - (ma_ + vr))
    return fir(nz(calc), DIG_SP1, 2 * period + 52)


# =====================================================================================
# 指标 8：SMI_Correct（15996）
# =====================================================================================
def ind_smi_correct(B, extr=13, m1=1, l1=25, p1=15, m2=4, l2=3, p2=15, m3=4, l3=5, p3=15, ipc=1):
    """SMI_Correct.mq5：HH/LL = 最近 13 根（含本根）最高/最低；SM = 价 − (HH+LL)/2，HQ = HH − LL；
    XSM、XHQ = XMA1(EMA25, begin 13)；XXSM、XXHQ = XMA2(JJMA3, begin 13)；SMI = 100·XXSM/(XXHQ/2)（XXHQ 为 0 → 100；
    JJMA 还没出值时源码是 EMPTY/EMPTY·2 = 200）；Trigger = XMA3(JJMA5, SMI, begin 13+GetStartBars(JJMA)=43)。返回 (SMI, Trigger)。"""
    h, l = B["h"], B["l"]; p = PS(B, ipc)
    HH = pd.Series(h).rolling(extr).max().to_numpy(); LL = pd.Series(l).rolling(extr).min().to_numpy()
    SMv = nz(p - (HH + LL) / 2.0); HQ = nz(HH - LL)
    b1 = extr; b2 = b1 + SM.get_start_bars(m1, l1, p1); b3 = b2 + SM.get_start_bars(m2, l2, p2)
    XSM = SM.xma(m1, SMv, l1, p1, begin=b1); XHQ = SM.xma(m1, HQ, l1, p1, begin=b1)
    XXSM = SM.xma(m2, nz(XSM), l2, p2, begin=b2); XXHQ = SM.xma(m2, nz(XHQ), l2, p2, begin=b2)
    with np.errstate(invalid="ignore", divide="ignore"):
        smi = np.where(XXHQ != 0, 100.0 * (XXSM / (XXHQ / 2)), 100.0)
    smi = np.where(np.isfinite(XXSM) & np.isfinite(XXHQ), smi, 200.0)
    trig = SM.xma(m3, smi, l3, p3, begin=b3)
    smi = smi.copy(); smi[:b3] = np.nan
    return smi, trig


# =====================================================================================
# 指标 9：ColorSchaff*TrendCycle（13464 RSI、13463 Momentum、13487 RVI；核心照抄第 43 批 _schaff_k）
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


def ind_schaff(fast, slow, cycle=10):
    """缓冲 0 = STC（−100..+100），MACD = 快线 − 慢线（还没出值的按 0）。"""
    m = np.asarray(fast, float) - np.asarray(slow, float)
    return _schaff_k(nz(m), int(cycle))


def schaff_colors_state(stc, hi=60, lo=-60):
    """颜色缓冲 1：STC > HighLevel → 6/7，STC < LowLevel → 0/1。EA 只看 >5 和 <2，所以 买状态 = STC>60，卖状态 = STC<−60。"""
    with np.errstate(invalid="ignore"):
        return stc > hi, stc < lo


# =====================================================================================
# 指标 10：AnchoredMomentum / AnchoredMomentumCandle（14392）
# =====================================================================================
def ind_anchored_momentum(x, mom=8):
    """AnchoredMomentum.mq5：Mom = 100·(EMA/SMA − 1)。源码 EMA 句柄误用 MomPeriod（SmoothPeriod 没用上），照字面 EMA8/SMA8。"""
    s = sma(x, mom); e = ema(x, mom)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(s != 0, 100.0 * (e / s - 1.0), np.nan)


def ind_anchored_momentum_candle(B, mom=8):
    """AnchoredMomentumCandle.mq5：开 = AnchoredMomentum(开盘价)，收 = AnchoredMomentum(收盘价)；颜色：开 < 收 → 2，开 > 收 → 0，相等 → 1。"""
    mo = ind_anchored_momentum(B["o"], mom); mc = ind_anchored_momentum(B["c"], mom)
    with np.errstate(invalid="ignore"):
        col = np.where(mo < mc, 2.0, np.where(mo > mc, 0.0, 1.0))
    col[:mom] = np.nan; col[~(np.isfinite(mo) & np.isfinite(mc))] = np.nan
    return col


# =====================================================================================
# 指标 11：ColorBulls（14317）和 ColorBullsGap（14434）
# =====================================================================================
def ind_color_bulls(B, m1=0, l1=12, p1=15, m2=4, l2=5, p2=15, ipc=1):
    """ColorBulls.mq5：xma = XMA1(价, SMA12, begin 0)；bulls = H − xma；xbulls = XMA2(bulls, JJMA5, begin GetStartBars(SMA12)=12)/_Point；
    颜色（从第 12+30+1 = 43 根起）：上升 0，下降 2，持平 1。"""
    p = PS(B, ipc); xm = SM.xma(m1, p, l1, p1, begin=0)
    b1 = SM.get_start_bars(m1, l1, p1)
    xb = SM.xma(m2, nz(B["h"] - xm), l2, p2, begin=b1); pv = sh(xb)
    with np.errstate(invalid="ignore"):
        col = np.where(pv < xb, 0.0, np.where(pv > xb, 2.0, 1.0))
    col[:b1 + SM.get_start_bars(m2, l2, p2) + 1] = np.nan
    return col


def ind_color_bulls_gap(B, m1=0, l1=12, p1=15, m2=4, l2=5, p2=15):
    """ColorBullsGap.mq5：xbullsC = XMA2(H − XMA1(收))，xbullsO = XMA2(H − XMA1(开))（同 ColorBulls 的两条，平滑参数相同）；
    值 = xbullsO[t] − xbullsC[t−1]；颜色（从第 12+30+2 = 44 根起）：>0 → 0，<0 → 2，=0 → 1。"""
    b1 = SM.get_start_bars(m1, l1, p1)
    xc = SM.xma(m2, nz(B["h"] - SM.xma(m1, B["c"], l1, p1, begin=0)), l2, p2, begin=b1)
    xo = SM.xma(m2, nz(B["h"] - SM.xma(m1, B["o"], l1, p1, begin=0)), l2, p2, begin=b1)
    v = xo - sh(xc)
    with np.errstate(invalid="ignore"):
        col = np.where(v > 0, 0.0, np.where(v < 0, 2.0, 1.0))
    col[:b1 + SM.get_start_bars(m2, l2, p2) + 2] = np.nan; col[~np.isfinite(v)] = np.nan
    return col


# =====================================================================================
# 指标 12：Bezier_StDev（15322）
# =====================================================================================
def ind_bezier(B, BPeriod=8, T=0.5):
    """Bezier：加权价 (2C+H+L)/4 的 8 阶 Bernstein 加权和 Σ C(8,i) t^i (1−t)^(8−i) p[−i]，t = 0.5（照抄第 32 批）。"""
    p = (2 * B["c"] + B["h"] + B["l"]) / 4.0; r = np.zeros(len(p))
    for i in range(BPeriod + 1):
        r = r + nz(sh(p, i)) * comb(BPeriod, i) * T ** i * (1 - T) ** (BPeriod - i)
    r[:BPeriod + 1] = np.nan
    return r


def ind_bezier_stdev(B, BPeriod=8, T=0.5, dK=2.0, std_period=9):
    """Bezier_StDev.mq5：线 = Bezier（缓冲 0）；d = 线 − 前线；StDev = 最近 9 个 d 的总体标准差；
    d > dK·StDev → 多头点（缓冲 3，Bulls），d < −dK·StDev → 空头点（缓冲 2，Bears），从第 8+1+9 = 18 根起。
    源码把 d 和过滤值 NormalizeDouble 到 _Digits+2 位，这里不取整（加密货币价位不同）。返回 (线, 多点, 空点)。"""
    bz = ind_bezier(B, BPeriod, T); d = bz - sh(bz)
    s = pd.Series(d).rolling(std_period).std(ddof=0).to_numpy()
    with np.errstate(invalid="ignore"):
        bull = d > dK * s; bear = d < -dK * s
    st = BPeriod + 1 + std_period
    bull[:st] = False; bear[:st] = False
    return bz, bull, bear


# =====================================================================================
# 指标 13：iAnchMom（13787）、MAOscillatorHist（14965）、XDerivative（13944）、XKRI_Histogram（13962）
# =====================================================================================
def ind_ianchmom(B, smap=34, emap=20):
    """iAnchMom.mq5：100·(EMA20(收)/SMA34(收) − 1)。"""
    s = sma(B["c"], smap); e = ema(B["c"], emap)
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(s != 0, 100.0 * (e / s - 1.0), np.nan)
    v[:smap] = np.nan
    return v


def ind_maosc_hist(B, m1=0, l1=13, p1=15, m2=0, l2=24, p2=15, ipc=1):
    """MAOscillatorHist.mq5（iPeriod=0）：(XMA1(价) − XMA2(价))/_Point，默认 SMA13 − SMA24。"""
    p = PS(B, ipc)
    return SM.xma(m1, p, l1, p1, begin=0) - SM.xma(m2, p, l2, p2, begin=0)


def ind_xderivative(B, slowing=34, ipc=7, method=4, xlen=7, xphase=15):
    """XDerivative.mq5：der = 100·(价 − 价[−34])/34，价 = 加权 (H+L+2C)/4；线 = XMA(der)（JJMA 7, 相位 15，begin 34）。"""
    p = PS(B, ipc); der = 100.0 * (p - sh(p, slowing)) / slowing
    return SM.xma(method, nz(der), xlen, xphase, begin=slowing)


def ind_xkri(B, per=20, ipc=1, method=4, xlen=7, xphase=15):
    """XKRI_Histogram.mq5：mov = SMA20(价)；KRI = 100·(价 − mov)/mov；线 = XMA(KRI)（JJMA 7, 15，begin 21）。Ratio 参数源码没用。"""
    p = PS(B, ipc); mov = SM.sma(p, per, begin=0)
    with np.errstate(invalid="ignore", divide="ignore"):
        kri = 100.0 * (p - mov) / mov
    return SM.xma(method, nz(kri), xlen, xphase, begin=per + 1)


# =====================================================================================
# 指标 14：DigitalF-T01（14136）
# =====================================================================================
DIG_F24 = np.array([0.24470985659780, 0.23139774006970, 0.20613796947320, 0.17166230340640, 0.13146907903600,
                    0.08950387549560, 0.04960091651250, 0.01502270569607, -0.01188033734430, -0.02989873856137,
                    -0.03898967104900, -0.04014113626390, -0.03511968085800, -0.02611613850342, -0.01539056955666,
                    -0.00495353651394, 0.00368588764825, 0.00963614049782, 0.01265138888314, 0.01307496106868,
                    0.01169702291063, 0.00974841844086, 0.00898900012545, -0.00649745721156])


def ind_digitalf_t01(B, tfms, half_px):
    """DigitalF-T01.mq5：Dig = 收盘的 24 抽头 FIR（缓冲 0，从第 24 根起）；
    per = round(60·(时·60+分) // PeriodSeconds) + 1（整数除法，= 当天第几根 K 线 + 1，按服务器时间）；barX = bar − per = 前一个服务器日最后一根；
    Dig ≥ close[barX] → Trigger = close[barX] + halfchanel·_Point，否则 close[barX] − halfchanel·_Point（缓冲 1）。
    half_px：halfchanel 换算成价格的数组（见 X14136）。返回 (Dig, Trigger)。"""
    c = B["c"]; n = len(c)
    dig = fir(c, DIG_F24, 24)
    sec = ((B["t"] + SRV) // 1000) % 86400
    per = (sec // (tfms // 1000)).astype(np.int64) + 1
    bx = np.arange(n) - per
    ok = bx >= 0
    cx = np.where(ok, c[np.clip(bx, 0, None)], np.nan)
    with np.errstate(invalid="ignore"):
        trig = np.where(dig >= cx, cx + half_px, cx - half_px)
    trig[~(ok & np.isfinite(dig))] = np.nan
    st = max(24, int(round(60 * (23 * 60 + 59) // (tfms // 1000))) + 1)
    trig[:st] = np.nan
    return dig, trig


# =====================================================================================
# 指标 15：Q2MA（15618）
# =====================================================================================
def ind_q2ma(B, method=7, xlen=8, xphase=15):
    """Q2MA.mq5：缓冲 0 = XMA(收)，缓冲 1 = XMA(开)（默认 T3，长度 8，curvature 15，begin 0）。"""
    return SM.xma(method, B["c"], xlen, xphase, begin=0), SM.xma(method, B["o"], xlen, xphase, begin=0)


# =====================================================================================
# 指标 16：ColorZerolagRSIOSMA（13239）
# =====================================================================================
@njit(cache=False)
def _zl_osma_k(fast, start, s1, s2):
    n = len(fast); out = np.full(n, np.nan)
    if start >= n: return out
    c1 = (s1 - 1.0) / s1; c2 = (s2 - 1.0) / s2
    slow1 = fast[start] / s1; osma1 = (fast[start] - slow1) / s2
    for i in range(start + 1, n):
        slow = fast[i] / s1 + slow1 * c1
        osma = (fast[i] - slow) / s2 + osma1 * c2
        out[i] = osma
        slow1 = slow; osma1 = osma
    return out


def ind_zerolag_rsi_osma(B, s1=15, s2=7, periods=(8, 21, 34, 55, 89), factors=(0.05, 0.10, 0.16, 0.26, 0.43)):
    """ColorZerolagRSIOSMA.mq5：Fast = Σ Factor_k·RSI_k（第 3 项源码误用 Factor2，照字面）；起点 = 3·max(周期)+2 = 269：
    Slow = Fast/15、OSMA = (Fast − Slow)/7；之后 Slow = Fast/15 + Slow[−1]·14/15，OSMA = (Fast − Slow)/7 + OSMA[−1]·6/7（缓冲 0，从起点+1 起）。"""
    c = B["c"]; r = [rsi_mt5(c, p) for p in periods]; f1, f2, f3, f4, f5 = factors
    fast = f1 * r[0] + f2 * r[1] + f2 * r[2] + f4 * r[3] + f5 * r[4]
    return _zl_osma_k(fast, 3 * max(periods) + 2, float(s1), float(s2))


# =====================================================================================
# EA
# =====================================================================================
def X12579(D, c):
    """Exp_FatlSatlOsma（H12）：FatlSatlOsma 由降转升 → 开多，上升 → 平空；反之对称。"""
    tf = "H12"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_fatl_satl_osma(B), True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_12579_Exp_FatlSatlOsma", tf, warm=69)


def X12529(D, c):
    """Exp_RangeExpansionIndex（H8）：照字面——Dn_Indicator_level 是 uint，−60 变成 4294967236，买条件永远不成立、BUY_Close 恒真；
    只剩：REI 由 ≥60 跌到 <60 → 开空；REI ≥ 60 → 平空。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf); r = ind_rei(B, 8); pr = sh(r)
    UP = 60.0; DN = 4294967236.0
    with np.errstate(invalid="ignore"):
        buy_state = r > DN
        bo = buy_state & (pr <= DN)
        so = (r < UP) & (pr >= UP)
        sc = (buy_state | ~(r < UP)) & np.isfinite(r)
        bc = np.ones(len(r), bool)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_12529_Exp_RangeExpansionIndex", tf, warm=20)


def X15188(D, c):
    """Exp_Candles_Smoothed（H1）：平滑 K 线颜色由 1 变 0（平滑开 < 平滑收）→ 开多；由 0 变 1 → 开空；
    颜色 0 → 平空，颜色 1 → 平多。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_candles_smoothed(B, 3, 30, 100); pc = sh(col)
    bo = (pc == 1) & (col == 0); so = (pc == 0) & (col == 1)
    sc = col == 0; bc = col == 1
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15188_Exp_Candles_Smoothed", tf, warm=33)


def X14953(D, c):
    """Exp_WPR_Histogram（H4）：WPR14 > −30（颜色 0）且上一根不是 → 开多；< −70（颜色 2）且上一根不是 → 开空；颜色 0 平空、2 平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    w = wpr_mt5(B["h"], B["l"], B["c"], 14)
    with np.errstate(invalid="ignore"):
        col = np.where(w > -30, 0.0, np.where(w < -70, 2.0, 1.0))
    col[~np.isfinite(w)] = np.nan; pc = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 0) & (pc > 0); so = (col == 2) & (pc < 2)
    return exp_net(D, B, bo, col == 2, so, col == 0, P, c, "mt5_14953_Exp_WPR_Histogram", tf, warm=18)


def X15581(D, c):
    """Exp_CCI_Woodies（H4）：快 CCI6(中价) 上穿 慢 CCI14(中价)（本根 >，上一根 ≤）→ 开多；快 > 慢 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf); m = PS(B, 5)
    bo, bc, so, sc = cross_flags(cci_x(m, 6), cci_x(m, 14), False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15581_Exp_CCI_Woodies", tf, warm=18)


def X15336(D, c):
    """Exp_AroonHornSign（H4）：买箭头 → 开多并平空，卖箭头 → 开空并平多；本根没箭头按最近一个箭头平反向。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_aroon_horn_sign(B, 9); bc, sc = arrow_close(up, dn)
    return exp_net(D, B, up, bc, dn, sc, P, c, "mt5_15336_Exp_AroonHornSign", tf, warm=12)


def X18434(D, c):
    """Exp_ColorXMUV_Tm（H4）：颜色 2（上升）且上一根 ≤ 1 → 开多；颜色 0 且上一根 ≥ 1 → 开空；颜色 2 平空、0 平多；
    TimeTrade 0:00–23:59：服务器 23:59 那一分钟平掉全部持仓。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_xmuv(B, 0, 14, 15); pc = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 2) & (pc <= 1); so = (col == 0) & (pc >= 1)
    return exp_net(D, B, bo, col == 0, so, col == 2, P, c, "mt5_18434_Exp_ColorXMUV_Tm", tf, warm=18,
                   capf=daily_close_capf(D))


def X12549(D, c):
    """Exp_Modified_Optimum_Elliptic_Filter（H4）：滤波线由降转升 → 开多，上升 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_moef(B), True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_12549_Exp_Modified_Optimum_Elliptic_Filter", tf, warm=20)


def X13554(D, c):
    """Exp_DigVariation（H8）：DigVariation 由降转升 → 开多，上升 → 平空；反之对称。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_digvariation(B, 12), True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13554_Exp_DigVariation", tf, warm=80)


def X15996(D, c):
    """Exp_SMI_Correct（H4）：SMI 上穿 Trigger（本根 >，上一根 ≤）→ 开多；SMI > Trigger → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    smi, trg = ind_smi_correct(B)
    bo, bc, so, sc = cross_flags(smi, trg, False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15996_Exp_SMI_Correct", tf, warm=80)


def _schaff_ea(D, c, kind, ea):
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    if kind == "rsi":
        f, s = rsi_mt5(B["c"], 23), rsi_mt5(B["c"], 50)
    elif kind == "mom":
        f, s = momentum_mt5(B["c"], 23), momentum_mt5(B["c"], 50)
    else:
        f, s = rvi_mt5(B, 23), rvi_mt5(B, 50)
    up, dn = schaff_colors_state(ind_schaff(f, s, 10), 60, -60)
    bo, bc, so, sc = state_flags(up, dn)
    return exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm=170)


def X13464(D, c):
    """Exp_ColorSchaffRSITrendCycle（H4）：STC(RSI23 − RSI50, Cycle 10) 进入 >60 区 → 开多（在区内 → 平空）；进入 <−60 区 → 开空（在区内 → 平多）。"""
    return _schaff_ea(D, c, "rsi", "mt5_13464_Exp_ColorSchaffRSITrendCycle")


def X13463(D, c):
    """Exp_ColorSchaffMomentumTrendCycle（H4）：同 13464，快慢线换成 MT5 Momentum(23/50)。"""
    return _schaff_ea(D, c, "mom", "mt5_13463_Exp_ColorSchaffMomentumTrendCycle")


def X13487(D, c):
    """Exp_ColorSchaffRVITrendCycle（H4）：同 13464，快慢线换成 MT5 RVI 主线(23/50)。"""
    return _schaff_ea(D, c, "rvi", "mt5_13487_Exp_ColorSchaffRVITrendCycle")


def X14392(D, c):
    """Exp_AnchoredMomentumCandle（H4）：颜色 2（开盘动量 < 收盘动量）且上一根 < 2 → 开多；颜色 0 且上一根 > 0 → 开空；2 平空、0 平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_anchored_momentum_candle(B, 8); pc = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 2) & (pc < 2); so = (col == 0) & (pc > 0)
    return exp_net(D, B, bo, col == 0, so, col == 2, P, c, "mt5_14392_Exp_AnchoredMomentumCandle", tf, warm=14)


def X14317(D, c):
    """Exp_ColorBulls（H8）：颜色由 2（下降）变 0（上升）→ 开多，颜色 0 → 平空；由 0 变 2 → 开空，颜色 2 → 平多（持平色 1 不触发开仓）。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_bulls(B); pc = sh(col)
    bo = (col == 0) & (pc == 2); so = (col == 2) & (pc == 0)
    return exp_net(D, B, bo, col == 2, so, col == 0, P, c, "mt5_14317_Exp_ColorBulls", tf, warm=46)


def X14434(D, c):
    """Exp_ColorBullsGap（H8）：颜色 0（值 > 0）且上一根 > 0 → 开多；颜色 2（值 < 0）且上一根 < 2 → 开空；0 平空、2 平多。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_bulls_gap(B); pc = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 0) & (pc > 0); so = (col == 2) & (pc < 2)
    return exp_net(D, B, bo, col == 2, so, col == 0, P, c, "mt5_14434_Exp_ColorBullsGap", tf, warm=48)


def X15322(D, c):
    """Exp_Bezier_StDev（H4）：开仓 POINT——多头点 → 开多、空头点 → 开空；平仓 DIRECT——Bezier 下降 → 平多、上升 → 平空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bz, bull, bear = ind_bezier_stdev(B); pz = sh(bz)
    with np.errstate(invalid="ignore"):
        bc = pz > bz; sc = pz < bz
    return exp_net(D, B, bull, bc, bear, sc, P, c, "mt5_15322_Exp_Bezier_StDev", tf, warm=22)


def X13787(D, c):
    """Exp_iAnchMom（H8）：iAnchMom 上升（本根 > 上一根）且上一根 ≤ 再上一根 → 开多，上升 → 平空；反之对称（非严格）。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_ianchmom(B), False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13787_Exp_iAnchMom", tf, warm=39)


def X14965(D, c):
    """Exp_MAOscillatorHist（H4）：SMA13 − SMA24 由降转升 → 开多，上升 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_maosc_hist(B), True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14965_Exp_MAOscillatorHist", tf, warm=28)


def X14136(D, c):
    """Exp_DigitalF-T01（H3）：Dig 上穿 Trigger（本根 >，上一根 <）→ 开多；Dig > Trigger → 平空；反之对称（严格）。
    halfchanel 25 points（5 位报价）= 2.5 个 4 位点，按点数换算。"""
    tf = "H3"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    dig, trg = ind_digitalf_t01(B, TFMS[tf], 2.5 * P)
    bo, bc, so, sc = cross_flags(dig, trg, True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14136_Exp_DigitalF-T01", tf, warm=24)


def X15618(D, c):
    """Exp_Q2MA（H4）：T3(收) 上穿 T3(开)（本根 >，上一根 ≤）→ 开多；T3(收) > T3(开) → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    a, b = ind_q2ma(B)
    bo, bc, so, sc = cross_flags(a, b, False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15618_Exp_Q2MA", tf, warm=8)


def X13944(D, c):
    """Exp_XDerivative（H4）：XDerivative 由降转升 → 开多，上升 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_xderivative(B), True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13944_Exp_XDerivative", tf, warm=68)


def X13239(D, c):
    """Exp_ColorZerolagRSIOSMA（H4）：OSMA 由降转升 → 开多，上升 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_zerolag_rsi_osma(B), True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13239_Exp_ColorZerolagRSIOSMA", tf, warm=273)


def X13962(D, c):
    """Exp_XKRI_Histogram（H4）：XKRI 由降转升 → 开多，上升 → 平空；反之对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bo, bc, so, sc = slope_flags(ind_xkri(B), True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13962_Exp_XKRI_Histogram", tf, warm=55)


FUNCS = [X12579, X12529, X15188, X14953, X15581, X15336, X18434, X12549, X13554, X15996, X13464, X13463, X13487,
         X14392, X14317, X14434, X15322, X13787, X14965, X14136, X15618, X13944, X13239, X13962]
