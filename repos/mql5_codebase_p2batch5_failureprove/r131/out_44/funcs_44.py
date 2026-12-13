# -*- coding: utf-8 -*-
"""第 44 批：list_44.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_44.md，28 个的去留见 triage_44.json。
本批除 77009（SuperTrendTV，CTrade 写法）外全部是 Kositsin 的 Exp_ 系列（TradeAlgorithms.mqh，净额账户；Duplex 按多空两本账）。
自定义指标每个翻成一个 ind_* 函数；Kositsin 平滑库用 smooth.py（SM.xma / SM.jjma / SM.fatl / SM.satl / SM.momentum / SM.price_series），不自己重写。
通用工具（stopsP、run_book2、tf_bars、tf_points、exp_net、exp_duplex、slope_net、cross_net、arrows_net、rsi_mt5、demarker_mt5）
照抄第 43 批；ColorJFatl_Digit、JJRSX、Schaff 环形缓冲、CyclePeriod、METRO 递推、TRIX 照抄第 39–43 批，保持各批一致。"""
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


def prev(x, k=1):
    """x 的前 k 根（第 j 根位置放 x[j−k]）；布尔数组前面补 False。"""
    x = np.asarray(x)
    if x.dtype == bool:
        return np.r_[np.zeros(k, bool), x[:-k]]
    return sh(x.astype(float), k)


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


TFMS = {"M30": 30 * MIN, "H1": H, "H2": 2 * H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H, "H12": 12 * H}


def tf_bars(D, tf):
    """M30/H1/H4 照统一做法；H2/H6/H8/H12（MT5 按服务器零点对齐）用 bars(D, k·H, SRV)。"""
    if tf in ("H2", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）在周期 tf 上的价格：M30/H1/H4 = ATR14/PTS；H2/H6/H8/H12 没有 PTS，
    用该 K 线收盘时刻之前最后一根已收盘 H4 的 ATR14/25（第 36 批起的统一做法）。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    B4 = bars(D, 4 * H); P4 = atr(B4, 14) / PTS["H4"]
    idx = np.searchsorted(B4["t"] + 4 * H, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, P4[np.clip(idx, 0, None)], np.nan)


def exp_net(D, B, bo, bc, so, sc, P, slp, tpp, c, ea, tf, warm, maxhold=MAXHOLD_MIN):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo = np.asarray(bo, bool).copy(); so = np.asarray(so, bool).copy()
    bc = np.asarray(bc, bool).copy(); sc = np.asarray(sc, bool).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold)


def exp_duplex(D, B, bo, bc, so, sc, P, slp, tpp, c, ea, tf, warm):
    """Duplex / 按 magic 分开的两套：多单和空单各自独立（可以同时一多一空）。"""
    n = len(B["c"]); z = np.zeros(n, bool)
    eL = np.where(np.asarray(bo, bool), 1, 0); eL[:warm] = 0
    eS = np.where(np.asarray(so, bool), -1, 0); eS[:warm] = 0
    st = stopsP(P, slp, tpp, 0)
    return (run_book2(D, B, eL, np.asarray(bc, bool), z, st, 0, c, ea, tf) +
            run_book2(D, B, eS, z, np.asarray(sc, bool), st, 0, c, ea, tf))


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = np.asarray(up, bool); dn = np.asarray(dn, bool)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


def arrows_net(D, B, up, dn, P, c, ea, tf, warm):
    """箭头型 Exp_：买箭头 → 开多并平空，卖箭头 → 开空并平多；本根没箭头按最近一个箭头平反向。"""
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, 100, 200, c, ea, tf, warm)


def slope_net(D, B, v, P, c, ea, tf, warm, strict_prev=True, slp=100, tpp=200):
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] 比 v[j−2] 低（strict_prev=True：<；否则 ≤）→ 开多；
    v[j] < v[j−1] → 平多，且 v[j−1] 比 v[j−2] 高 → 开空。"""
    v0, v1, v2 = sh(v, 2), sh(v, 1), v
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        if strict_prev:
            bo = rise & (v0 > v1); so = fall & (v0 < v1)
        else:
            bo = rise & (v0 >= v1); so = fall & (v0 <= v1)
    return exp_net(D, B, bo, fall, so, rise, P, slp, tpp, c, ea, tf, warm)


def cross_net(D, B, ind, sig, P, c, ea, tf, warm):
    """主线/信号线型：ind[j] > sig[j] → 平空，且 ind[j−1] ≤ sig[j−1] → 开多；反之对称。"""
    with np.errstate(invalid="ignore"):
        up = ind > sig; dn = ind < sig
        bo = up & (sh(ind) <= sh(sig)); so = dn & (sh(ind) >= sh(sig))
    return exp_net(D, B, bo, dn, so, up, P, 100, 200, c, ea, tf, warm)


def htf_map(Bs, tfs, Bb, tfb):
    """小周期第 j 根收盘时刻，大周期最后一根已收盘 K 线的下标（没有为 −1）。"""
    return np.searchsorted(Bb["t"] + TFMS[tfb], Bs["t"] + TFMS[tfs], "right") - 1


def x2_net(D, Bs, trend, bo_raw, so_raw, P, c, ea, tf, warm):
    """*_X2 EA：大周期趋势 Trend（+1/−1/0）+ 小周期信号。Trend<0 → 平多，且小周期刚转空 → 开空；
    Trend>0 → 平空，且小周期刚转多 → 开多；Trend=0 什么都不做。BuyPosClose_/SellPosClose_ 默认 false（小周期信号不平仓）。"""
    with np.errstate(invalid="ignore"):
        bo = (trend > 0) & bo_raw; so = (trend < 0) & so_raw
    return exp_net(D, Bs, bo, trend < 0, so, trend > 0, P, 100, 200, c, ea, tf, warm)


# =====================================================================================
# MT5 口径的内置指标（照第 32 批）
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


def atr_mt5(B, n):
    """MT5 iATR = TR 的 n 期简单平均（与 eng.atr 同）。"""
    return atr(B, n)


BIG = 1.7976931348623157e308      # MQL 的 EMPTY_VALUE / DBL_MAX


def demarker_mt5(B, n):
    """MT5 DeMarker.mq5：DeMax = max(H−H[−1],0)，DeMin = max(L[−1]−L,0)（第 0 根为 0），各取 n 期 SMA；DeM = a/(a+b)，分母 0 时为 0。"""
    h, l = B["h"], B["l"]
    dmx = np.r_[0.0, np.maximum(np.diff(h), 0)]; dmn = np.r_[0.0, np.maximum(-np.diff(l), 0)]
    a = sma(dmx, n); b = sma(dmn, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(a + b != 0, a / (a + b), 0.0)


def stoch_mt5(B, k=5, d=3, sl=3):
    """MT5 Stochastic.mq5（STO_LOWHIGH，信号线 SMA）：主线分母为 0 时取 100。"""
    hh = rmax(B["h"], k); ll = rmin(B["l"], k)
    num = pd.Series(B["c"] - ll).rolling(sl).sum().to_numpy(); den = pd.Series(hh - ll).rolling(sl).sum().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        main = np.where(den == 0, 100.0, 100 * num / den)
    return main, sma(main, d)


def momentum_mt5(x, n):
    """MT5 iMomentum = 100 × x / x[−n]。"""
    return 100.0 * x / sh(x, n)



# =====================================================================================
# 本批补充的小工具
# =====================================================================================
def shf(x, k=1): return sh(np.asarray(x, float), k)


def PS(B, ipc):
    """Kositsin PriceSeries（1 收 2 开 3 高 4 低 5 中 6 典型 7 加权 ...）。MQL5 ENUM_APPLIED_PRICE 的 PRICE_CLOSE..PRICE_WEIGHTED 也是 1..7。"""
    return SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"]).astype(float)


def cross_strict_net(D, B, a, b, P, c, ea, tf, warm):
    """两线型（前一根严格反向）：a[j] > b[j] → 平空，且 a[j−1] < b[j−1] → 开多；a[j] < b[j] → 平多，且 a[j−1] > b[j−1] → 开空。"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        up = a > b; dn = a < b
        bo = up & (shf(a) < shf(b)); so = dn & (shf(a) > shf(b))
    return exp_net(D, B, bo, dn, so, up, P, 100, 200, c, ea, tf, warm)


def color_net(D, B, col, buy_now, buy_prev, sell_now, sell_prev, P, c, ea, tf, warm, close_on_prev=False):
    """颜色型 Exp_：buy_now(col[j]) → 平空，且 buy_prev(col[j−1]) → 开多；sell_now(col[j]) → 平多，且 sell_prev(col[j−1]) → 开空。"""
    col = np.asarray(col, float); pc = shf(col)
    with np.errstate(invalid="ignore"):
        bn = buy_now(col) & np.isfinite(col); sn = sell_now(col) & np.isfinite(col)
        bo = bn & buy_prev(pc) & np.isfinite(pc); so = sn & sell_prev(pc) & np.isfinite(pc)
    return exp_net(D, B, bo, sn, so, bn, P, 100, 200, c, ea, tf, warm)


@njit(cache=False)
def _round_color(x, u, start, upc, dnc, init):
    """*_Digit 指标（照第 41 批）：线按 u 取整（MathRound），取整后上升 upc、下降 dnc、不变沿用上一根颜色。"""
    n = len(x); col = np.full(n, np.nan); last = init
    for i in range(max(start, 1), n):
        if not (np.isfinite(x[i]) and np.isfinite(x[i - 1]) and np.isfinite(u[i]) and u[i] > 0):
            continue
        tr = np.floor(x[i] / u[i] + 0.5) - np.floor(x[i - 1] / u[i] + 0.5)
        if tr > 0: last = upc
        elif tr < 0: last = dnc
        col[i] = last
    return col


def ema_from(x, n, begin=0):
    """MT5 MovingAverages.mqh ExponentialMAOnBuffer(begin)：buffer[begin]=price[begin]，之后 EMA 递推，之前为 0（照第 41 批）。"""
    x = np.asarray(x, float); y = np.zeros(len(x)); a = 2.0 / (n + 1)
    if begin >= len(x): return y
    y[begin:] = pd.Series(x[begin:]).ewm(alpha=a, adjust=False).mean().to_numpy()
    return y


def trix_mt5(x, n):
    """MT5 TRIX.mq5（照第 41 批）：三重 EMA，TRIX = (E3 − E3[−1]) / E3[−1]，3n−3 根之前为 NaN。"""
    e1 = ema_from(x, n, 0); e2 = ema_from(e1, n, n - 1); e3 = ema_from(e2, n, 2 * n - 2)
    p = shf(e3); t = (e3 - p) / np.where(p == 0, np.nan, p); t[:3 * n - 2] = np.nan
    return t


def cci_mt5(p, n):
    """MT5 CCI.mq5（指定价格）：SP = SMA(n)，D = Σ|p − SP|×0.015/n，CCI = (p − SP)/D，D=0 时 0；前 n−1 根为 0。"""
    p = np.asarray(p, float); sp = sma(p, n)
    md = pd.Series(p).rolling(n).apply(lambda v: np.abs(v - v.mean()).sum(), raw=True).to_numpy() * 0.015 / n
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(md != 0, (p - sp) / md, 0.0)
    out[:n - 1] = 0.0
    return out


@njit(cache=False)
def _recount(cnt, size, Co):
    """Recount_ArrayZeroPos（static count 从 1 起）：照第 39 批。"""
    cnt -= 1
    if cnt < 0: cnt = size - 1
    for i in range(size):
        v = i + cnt
        if v > size - 1: v -= size
        Co[i] = v
    return cnt


def cut_minutes(D, srv_hm):
    """服务器时间（UTC+2）每天 hh:mm 那一分钟在 1 分钟数组里的下标（Tm 版 EA 的强制平仓时刻）。"""
    m = ((D["t"] + SRV) // MIN) % 1440
    return np.flatnonzero(m == srv_hm)


def run_book_cut(D, B, ent, exl, exs, stops, cut, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """同 run_book2（单仓），另加强制平仓分钟 cut（升序下标）：持仓碰到 cut 那一分钟按开盘价平。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        q = np.searchsorted(cut, s + 1)
        if q < len(cut): cap = min(cap, cut[q])
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, 0, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


# =====================================================================================
# 指标 1：ColorLaguerre（15165）
# =====================================================================================
@njit(cache=False)
def _laguerre_lv(v, hi, mid, lo):
    lv = 0
    if v > hi: lv = 1
    elif v > mid: lv = 2
    if v < lo: lv = 4
    elif v <= mid: lv = 3
    return lv


@njit(cache=False)
def _laguerre_k(p, g, hi, mid, lo):
    """ColorLaguerre.mq5：从第 1 根起，L0..L3 初值 = price[1]；LRSI 在整个循环里保留（CU+CD=0 时沿用旧值再 ×100，照源码）；
    颜色从第 32 根起（PointIndicator(31,…) 里 bar<32 直接返回，未赋值按 0）。1 = 强（Lime）、2 = 弱（Red）。"""
    n = len(p); lr = np.zeros(n); col = np.zeros(n)
    if n < 3: return lr, col
    L0 = p[1]; L1 = p[1]; L2 = p[1]; L3 = p[1]; LRSI = 0.0
    for bar in range(1, n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        L0 = (1 - g) * p[bar] + g * L0A
        L1 = -g * L0 + L0A + g * L1A
        L2 = -g * L1 + L1A + g * L2A
        L3 = -g * L2 + L2A + g * L3A
        CU = 0.0; CD = 0.0
        if L0 >= L1: CU = L0 - L1
        else: CD = L1 - L0
        if L1 >= L2: CU += L1 - L2
        else: CD += L2 - L1
        if L2 >= L3: CU += L2 - L3
        else: CD += L3 - L2
        if CU + CD != 0: LRSI = CU / (CU + CD)
        LRSI *= 100
        lr[bar] = LRSI
        if bar < 32: continue
        l0 = _laguerre_lv(lr[bar], hi, mid, lo); l1 = _laguerre_lv(lr[bar - 1], hi, mid, lo)
        c = col[bar]
        if l0 == 1: c = 1.0
        elif l0 == 2:
            if l1 == 1: c = 2.0
            elif l1 == 2: c = col[bar - 1]
            else: c = 1.0
        elif l0 == 3:
            if l1 == 1 or l1 == 2: c = 2.0
            elif l1 == 3: c = col[bar - 1]
            else: c = 1.0
        elif l0 == 4: c = 2.0
        col[bar] = c
    return lr, col


def ind_color_laguerre(B, gamma=0.7, hi=85, mid=50, lo=15):
    """缓冲 1（颜色）：Laguerre RSI（收盘价）> 85 → 1；从 >85 回落到 50–85 → 2；上穿 50 → 1；下穿 50 → 2；< 15 → 2；区间内不变沿用。"""
    return _laguerre_k(B["c"].astype(float), float(gamma), float(hi), float(mid), float(lo))[1]


# =====================================================================================
# 指标 2：iCCI_NR（14475）
# =====================================================================================
def ind_icci_nr(B, P, Sens=1, n=10, m1=0, l1=3, p1=15, m2=4, l2=10, p2=100, ipc=6, hi=100, mid=0, lo=-100):
    """iCCI_NR.mq5：price = 典型价；x2 = JJMA(10, 相位 100, begin 3)(SMA3(price))；
    div = Σ_{k=bar−9..bar}|price[k] − x2[bar]|；div = 0.015/10 × max(div, Sens×10×_Point)；CCI_NR = (price − x2)/div。
    _Point 按 5 位报价 = P/10（Sens×10 个 5 位点 = 1 个 4 位点）。颜色：>100 → 0，0..100 → 1，=0 → 2，−100..0 → 3，<−100 → 4（从第 47 根起）。"""
    pr = PS(B, ipc); N = len(pr)
    x1 = SM.xma(m1, pr, l1, p1, begin=0); mr1 = SM.get_start_bars(m1, l1, p1)
    x2 = SM.xma(m2, nz(x1), l2, p2, begin=mr1)
    pad = np.r_[np.full(n - 1, np.nan), pr]
    W = np.lib.stride_tricks.sliding_window_view(pad, n)
    with np.errstate(invalid="ignore"):
        div = np.nansum(np.abs(W - x2[:, None]), axis=1)
        sens = Sens * n * np.asarray(P, float) / 10.0
        div = (0.015 / n) * np.maximum(div, sens)
        ind = np.where(div != 0, (pr - x2) / div, 0.0)
        col = np.full(N, 2.0)
        col = np.where(ind > mid, np.where(ind > hi, 0.0, 1.0), col)
        col = np.where(ind < mid, np.where(ind < lo, 4.0, 3.0), col)
    mrt = mr1 + (mr1 + SM.get_start_bars(m2, l2, p2)) + 1 + n
    col[~np.isfinite(x2) | ~np.isfinite(np.asarray(P, float))] = np.nan; col[:mrt] = np.nan
    return col


# =====================================================================================
# 指标 3：XDPO / XDPOCandle（15513）
# =====================================================================================
def ind_xdpo_line(x, m1=0, l1=12, p1=15, m2=7, l2=5, p2=15):
    """XDPO.mq5 缓冲 1 = XMA2(XMA1(price))：默认 SMA12 → T3(5, 曲率 15)，第二级 begin = GetStartBars(SMA,12) = 12。"""
    x1 = SM.xma(m1, np.asarray(x, float), l1, p1, begin=0)
    return SM.xma(m2, nz(x1), l2, p2, begin=SM.get_start_bars(m1, l1, p1))


def ind_xdpo_candle(B, **kw):
    """XDPOCandle.mq5 颜色（缓冲 4）：平滑开盘 < 平滑收盘 → 2，> → 0，相等 → 1。"""
    so_ = ind_xdpo_line(B["o"], **kw); sc_ = ind_xdpo_line(B["c"], **kw)
    with np.errstate(invalid="ignore"):
        col = np.where(so_ < sc_, 2.0, np.where(so_ > sc_, 0.0, 1.0))
    col[~(np.isfinite(so_) & np.isfinite(sc_))] = np.nan
    return col


# =====================================================================================
# 指标 4：i-AMMA（13798）
# =====================================================================================
def ind_amma(B, n=25):
    """i-AMMA.mq5：IndBuffer[1] = price[1]，之后 AMMA = ((n−1)·AMMA[−1] + price)/n（收盘价）。"""
    c = B["c"].astype(float); out = np.full(len(c), np.nan)
    if len(c) < 3: return out
    out[1:] = pd.Series(c[1:]).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
    return out


# =====================================================================================
# 指标 5：Leading（12560）
# =====================================================================================
@njit(cache=False)
def _leading_k(pr, a1, a2):
    n = len(pr); net = np.zeros(n); em = np.zeros(n); lead = 0.0
    for bar in range(n):
        if bar > 2:
            lead = 2.0 * pr[bar] + (a1 - 2.0) * pr[bar - 1] + (1.0 - a1) * lead
            net[bar] = a2 * lead + (1 - a2) * net[bar - 1]
            em[bar] = 0.5 * pr[bar] + 0.5 * em[bar - 1]
        else:
            lead = pr[bar]; net[bar] = lead; em[bar] = lead
    return net, em


def ind_leading(B, a1=0.25, a2=0.33):
    """Leading.mq5（Ehlers Leading Indicator，中价）：缓冲 0 NetLead、缓冲 1 EMA(α=0.5)。前 3 根（bar ≤ min_rates_total=2）= 价格。"""
    return _leading_k(((B["h"] + B["l"]) / 2).astype(float), float(a1), float(a2))


# =====================================================================================
# 指标 6：ColorZerolagTriX（13214）
# =====================================================================================
def ind_zerolag_trix(B, smoothing=15, F=(0.05, 0.10, 0.16, 0.26, 0.43), N=(8, 21, 34, 55, 89)):
    """ColorZerolagTriX.mq5：Fast = Σ Factor_k × TRIX(N_k)（Osc3 源码误用 Factor2，照字面）；
    Slow 在第 3×89+2 = 269 根初始化为 Fast/15，之后 Slow = Fast/15 + Slow[−1]×14/15。返回 (Fast, Slow)。"""
    c = B["c"].astype(float); n = len(c)
    T = [trix_mt5(c, k) for k in N]
    fast = F[0] * T[0] + F[1] * T[1] + F[1] * T[2] + F[3] * T[3] + F[4] * T[4]
    i0 = 3 * max(N) + 2; slow = np.full(n, np.nan); fo = np.full(n, np.nan)
    if n <= i0 + 1: return fo, slow
    k = (smoothing - 1.0) / smoothing
    s = fast[i0] / smoothing; slow[i0] = s
    for i in range(i0 + 1, n):
        s = fast[i] / smoothing + s * k; slow[i] = s
    fo[i0:] = fast[i0:]
    return fo, slow


# =====================================================================================
# 指标 7：Directed_Movement / Directed_Movement_Candle（15761）
# =====================================================================================
def ind_directed_movement(B, ipc, rsi_n=14, m1=0, l1=12, p1=15, m2=4, l2=5, p2=15):
    """Directed_Movement.mq5 缓冲 1（Mode=MODE_SECOND）：RSI14(指定价格) → XMA1 SMA12（begin 14）→ XMA2 JJMA(5, 相位 15)（begin 14+12=26）。"""
    r = rsi_mt5(PS(B, ipc), rsi_n)
    x1 = SM.xma(m1, r, l1, p1, begin=rsi_n)
    return SM.xma(m2, nz(x1), l2, p2, begin=rsi_n + SM.get_start_bars(m1, l1, p1))


def ind_directed_movement_candle(B):
    """Directed_Movement_Candle 颜色（缓冲 4）：开盘价版 < 收盘价版 → 2，> → 0，相等 → 1（MQL5 PRICE_OPEN=2、PRICE_CLOSE=1）。"""
    xo = ind_directed_movement(B, 2); xc = ind_directed_movement(B, 1)
    with np.errstate(invalid="ignore"):
        col = np.where(xo < xc, 2.0, np.where(xo > xc, 0.0, 1.0))
    col[~(np.isfinite(xo) & np.isfinite(xc))] = np.nan
    return col


# =====================================================================================
# 指标 8：iDeMarkerSign（15801）
# =====================================================================================
def ind_demarker_sign(B, n=14, up=0.7, dn=0.3):
    """iDeMarkerSign.mq5：DeMarker 上穿 0.3（前一根 ≤ 0.3、本根 > 0.3）→ 买箭头；下穿 0.7 → 卖箭头。从第 15 根起。返回 (买, 卖)。"""
    d = demarker_mt5(B, n); p = shf(d)
    with np.errstate(invalid="ignore"):
        buy = (d > dn) & (p <= dn); sell = (d < up) & (p >= up)
    buy[:n + 1] = False; sell[:n + 1] = False
    return buy, sell


# =====================================================================================
# 指标 9：JFatl_Digit_System / JSatl_Digit_System（15888 / 16371）
# =====================================================================================
def ind_jxtl_digit_system(B, P, kind="fatl", jlen=5, jph=-100, shift=2, digit=2):
    """最高价、最低价各做 FATL（39 抽头，从第 38 根）/ SATL（65 抽头，首值第 64 根）→ JJMA(5, 相位 −100, begin 38 / 65)，
    按 _Point×10^Digit 取整（5 位报价 → 10 个 4 位点 = 10·P）。颜色（缓冲 6，从 39/65+30+Shift 根起）：
    收盘 > 2 根前的上轨 → 4（阳）/3；收盘 < 2 根前的下轨 → 0（阴）/1（后一条覆盖前一条）；否则 2。"""
    h = B["h"].astype(float); l = B["l"].astype(float); o = B["o"].astype(float); c = B["c"].astype(float)
    if kind == "fatl":
        fh = SM.fatl(h, begin=0); fl = SM.fatl(l, begin=0); jb = 38; size = 39
    else:
        fh = SM.satl(h, begin=0); fl = SM.satl(l, begin=0); jb = 65; size = 65
    jh = SM.jjma(fh, jlen, jph, begin=jb); jl = SM.jjma(fl, jlen, jph, begin=jb)
    u = (10.0 ** (digit - 1)) * np.asarray(P, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        up = u * np.floor(jh / u + 0.5); dn = u * np.floor(jl / u + 0.5)
        ups = shf(up, shift); dns = shf(dn, shift)
        col = np.full(len(c), 2.0)
        col = np.where(c > ups, np.where(o < c, 4.0, 3.0), col)
        col = np.where(c < dns, np.where(o > c, 0.0, 1.0), col)
    col[~(np.isfinite(ups) & np.isfinite(dns))] = np.nan
    col[:size + 30 + shift] = np.nan
    return col


# =====================================================================================
# 指标 10：NRatioSign（12594）
# =====================================================================================
@njit(cache=False)
def _nratio_osc_k(pr, o, c, Kf):
    """NRTR（±Kf% 的跟踪线）+ Oscil = 100×|price − NRTR|/price/Kf（从第 1 根起；初始趋势看第 1 根阴阳，NRTR 用第 0 根价格）。
    NormalizeDouble(…, _Digits) 省略。"""
    n = len(pr); osc = np.full(n, np.nan)
    if n < 3: return osc
    if c[1] > o[1]:
        tr1 = 1; nr1 = pr[0] * (1.0 - Kf * 0.01)
    else:
        tr1 = -1; nr1 = pr[0] * (1.0 + Kf * 0.01)
    for bar in range(1, n):
        p = pr[bar]; nr0 = nr1; tr0 = tr1
        if tr1 >= 0:
            if p < nr1:
                tr0 = -1; nr0 = p * (1.0 + Kf * 0.01)
            else:
                tr0 = 1; lp = p * (1.0 - Kf * 0.01)
                nr0 = lp if lp > nr1 else nr1
        if tr1 <= 0:
            if p > nr1:
                tr0 = 1; nr0 = p * (1.0 - Kf * 0.01)
            else:
                tr0 = -1; hp = p * (1.0 + Kf * 0.01)
                nr0 = hp if hp < nr1 else nr1
        osc[bar] = (100.0 * abs(p - nr0) / p) / Kf
        tr1 = tr0; nr1 = nr0
    return osc


def ind_nratio_sign(B, xm=0, xl=3, xp=15, ipc=1, Kf=1.0, Sharp=2.0, up=80, dn=20, mode_out=True):
    """NRatioSign.mq5：NRatio = 100 × XMA(SMA3, begin 1)(Oscil)^Sharp；MODE_OUT：NRatio 下穿 80 → 卖箭头，上穿 20 → 买箭头
    （MODE_IN 反过来）。NRatio1 初值 50。返回 (买, 卖)。"""
    pr = PS(B, ipc)
    osc = _nratio_osc_k(pr, B["o"].astype(float), B["c"].astype(float), float(Kf))
    x = SM.xma(xm, nz(osc), xl, xp, begin=1)
    nr = 100.0 * np.power(x, Sharp)
    p = shf(nr); p[0] = 50.0
    with np.errstate(invalid="ignore"):
        if mode_out:
            sell = (nr < up) & (p >= up); buy = (nr > dn) & (p <= dn)
        else:
            buy = (nr > up) & (p <= up); sell = (nr < dn) & (p >= dn)
    return buy, sell


# =====================================================================================
# 指标 11：ColorJFatl_Digit（18424 / 19344，照第 41 批 21214）
# =====================================================================================
def ind_color_jfatl_digit(B, u, jlen=5, jph=-100):
    """ColorJFatl_Digit：FATL（39 抽头 FIR，系数与 smooth.FATL_TABLE 逐个相同）从第 38 根起，JJMA(5, 相位 −100, begin=38)，
    按 _Point×100 取整（u = 10×P），颜色 2 升 / 0 降 / 不变沿用（从第 39 根起）。"""
    c = B["c"].astype(float); T = np.asarray(SM.FATL_TABLE, float); n = len(c)
    f = np.convolve(c, T)[:n]; f[:len(T) - 1] = np.nan
    jf = SM.jjma(f, jlen, jph, begin=len(T) - 1)
    return _round_color(jf, np.asarray(u, float), len(T), 2.0, 0.0, 1.0)


# =====================================================================================
# 指标 12：Schaff 环形缓冲（照第 43 批）+ ColorSchaffDeMarker / ColorSchaffJJRSX TrendCycle（14064 / 13850）
# =====================================================================================
@njit(cache=False)
def _schaff_k(macd, cyc):
    """ColorSchaff*TrendCycle 的 OnCalculate：环形数组 MACD[]/ST[] 长度 Cycle，Count[] 初值全 0、static count=1；
    从正序第 1 根起，STC[0] = 0；Factor = 0.5。"""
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
    m = np.asarray(fast, float) - np.asarray(slow, float)
    return _schaff_k(nz(m), int(cycle))


def schaff_color(stc, start, hi=60, lo=-60):
    """颜色（缓冲 1）：STC>0：>60 时 升/平 7、降 6，否则 升/平 5、降 4；STC<0：<−60 时 降 0、升/平 1，否则 降 2、升/平 3；=0 → 4。"""
    s = np.asarray(stc, float); d = s - shf(s)
    with np.errstate(invalid="ignore"):
        col = np.full(len(s), 4.0)
        col = np.where(s > 0, np.where(s > hi, np.where(d >= 0, 7.0, 6.0), np.where(d >= 0, 5.0, 4.0)), col)
        col = np.where(s < 0, np.where(s < lo, np.where(d < 0, 0.0, 1.0), np.where(d < 0, 2.0, 3.0)), col)
    col[:start] = np.nan
    return col


def ind_jjrsx(B, length=8, smooth=8, phase=100, ipc=1):
    """JJRSX.mq5（照第 43 批，13850_jjrsx.mq5 与 22221_JJRSX.mq5 算法相同）：dp = 价格差；JurX(dp)/JurX(|dp|)（begin 1）夹到 ±1，
    再 JJMA(Smooth, phase, begin 1)。分母为 0 时沿用上一个值（极少见）。"""
    p = PS(B, ipc)
    dp = np.r_[0.0, np.diff(p)]
    u = SM.jurx(dp, length, begin=1); d = SM.jurx(np.abs(dp), length, begin=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.clip(u / d, -1, 1)
    r = np.where(d == 0, np.nan, r); r[0] = 0.0
    r = pd.Series(r).ffill().fillna(0.0).to_numpy()
    return SM.jjma(r, smooth, phase, begin=1)


# =====================================================================================
# 指标 13：ColorXdinMA（13526）
# =====================================================================================
def ind_xdinma(B, m=0, l_main=10, l_plus=20, ph=15, ipc=1):
    """ColorXdinMA.mq5 缓冲 0：2×XMA(10) − XMA(20)（默认 SMA，收盘价，begin 0）。"""
    pr = PS(B, ipc)
    return 2 * SM.xma(m, pr, l_main, ph, begin=0) - SM.xma(m, pr, l_plus, ph, begin=0)


# =====================================================================================
# 指标 14：SuperTrendTV（77009）
# =====================================================================================
@njit(cache=False)
def _supertrend_tv_k(h, l, c, period, factor):
    """SuperTrendTV.mq5（TradingView 口径）：ATR = Wilder（首值 = 前 period 个 TR 的平均）；上下轨 = 中价 ± factor·ATR，
    下轨只升不降（除非上一根收盘跌破上一根下轨）、上轨只降不升；方向 −1 = 上升（线 = 下轨）、+1 = 下降（线 = 上轨）。返回 (线, 方向)。"""
    n = len(c); tr = np.zeros(n); at = np.zeros(n); upb = np.zeros(n); lob = np.zeros(n)
    st = np.full(n, np.nan); dr = np.zeros(n)
    for i in range(n):
        if i == 0: tr[i] = h[0] - l[0]
        else:
            pc = c[i - 1]
            tr[i] = max(h[i] - l[i], max(abs(h[i] - pc), abs(l[i] - pc)))
        if i < period - 1:
            continue
        if i == period - 1:
            s = 0.0
            for k in range(period): s += tr[k]
            at[i] = s / period
        else:
            at[i] = (tr[i] - at[i - 1]) / period + at[i - 1]
        mid = (h[i] + l[i]) / 2.0
        up = mid + factor * at[i]; lo = mid - factor * at[i]
        hp = i > period - 1
        pu = upb[i - 1] if hp else 0.0; pl = lob[i - 1] if hp else 0.0
        hc = i > 0; pcl = c[i - 1] if hc else 0.0
        if not (lo > pl or (hc and pcl < pl)): lo = pl
        if not (up < pu or (hc and pcl > pu)): up = pu
        if not hp: d = 1
        elif st[i - 1] == upb[i - 1]: d = -1 if c[i] > up else 1
        else: d = 1 if c[i] < lo else -1
        upb[i] = up; lob[i] = lo; dr[i] = d
        st[i] = lo if d == -1 else up
    return st, dr


# =====================================================================================
# 指标 15：Digital_CCI_Woodies（14492）
# =====================================================================================
WOODIES_FIR = np.array([
    0.225654509516691000, 0.21924126458513900, 0.20068847968989900, 0.17199251376592300, 0.13627040812928600,
    0.09716444691033020, 0.05850647966034450, 0.02374481402976710, -0.00442869436477854, -0.02436367832290450,
    -0.03556173658348070, -0.03863068174342280, -0.03505645644492430, -0.02689634908050020, -0.01641578870330520,
    -0.00573862260748731, 0.00342620684434000, 0.00996574022237624, 0.01342232808872480, 0.01393940042379780,
    0.01211499384832860, 0.00883315067608292, 0.00502356811075590, 0.00151954406404245, -0.00108567173532015,
    -0.01333016897970480])


def ind_digital_cci_woodies(B, m1=0, l1=14, p1=15, m2=0, l2=6, p2=15, ipc=1):
    """Digital_CCI_Woodies.mq5：res = 26 抽头数字滤波（从第 26 根起）；rel = res − XMA(res)（begin 26）；
    dev = 0.015 × XMA(|rel|)（begin 26+GetStartBars）；CCI = rel/dev（dev=0 → 0）。返回 (A：14 周期 = 缓冲 0，B：6 周期 = 缓冲 1)。"""
    pr = PS(B, ipc); n = len(pr); mr = 26
    res = np.convolve(pr, WOODIES_FIR)[:n]; res[:mr] = np.nan
    out = []
    for m, L, ph in ((m1, l1, p1), (m2, l2, p2)):
        x = SM.xma(m, res, L, ph, begin=mr); rel = res - x
        dev = 0.015 * SM.xma(m, np.abs(rel), L, ph, begin=mr + SM.get_start_bars(m, L, ph))
        with np.errstate(invalid="ignore", divide="ignore"):
            v = np.where(dev != 0, rel / dev, 0.0)
        v[~np.isfinite(dev)] = np.nan
        out.append(v)
    return out[0], out[1]


# =====================================================================================
# 指标 16：JMACandleSign（14229）
# =====================================================================================
def ind_jma_candle_sign(B, jlen=7, jph=100):
    """JMACandleSign.mq5：JMA.mq5（独立文件，与 SmoothAlgorithms 的 JJMASeries 同一算法，begin 0）分别平滑开盘价和收盘价；
    JMA(开) 由 ≥ JMA(收) 变成 < → 买箭头；由 ≤ 变成 > → 卖箭头。返回 (买, 卖)。"""
    jo = SM.jjma(B["o"].astype(float), jlen, jph, begin=0); jc = SM.jjma(B["c"].astype(float), jlen, jph, begin=0)
    po = shf(jo); pc = shf(jc)
    with np.errstate(invalid="ignore"):
        buy = (po >= pc) & (jo < jc); sell = (po <= pc) & (jo > jc)
    return buy, sell


# =====================================================================================
# 指标 17：ColorMETRO_DeMarker（14452，递推照第 42 批 _metro_k）
# =====================================================================================
@njit(cache=False)
def _metro_k(x, fast, slow):
    n = len(x); L1 = np.full(n, np.nan); L2 = np.full(n, np.nan)
    BIGV = 999999.0
    fmax1 = -BIGV; fmin1 = BIGV; smax1 = -BIGV; smin1 = BIGV; ft = 0; st = 0
    for i in range(n):
        r = x[i]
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
        if ft > 0: L1[i] = fmin0 + fast
        if ft < 0: L1[i] = fmax0 - fast
        if st > 0: L2[i] = smin0 + slow
        if st < 0: L2[i] = smax0 - slow
        fmin1 = fmin0; fmax1 = fmax0; smin1 = smin0; smax1 = smax0
    return L1, L2


def ind_color_metro_demarker(B, n=7, fast=5, slow=15):
    """ColorMETRO_DeMarker：输入 100×DeMarker(7)（预热期按 0）；StepSizeFast 5 / StepSizeSlow 15 阶梯线。缓冲 0 = 快线、1 = 慢线。"""
    return _metro_k(nz(100.0 * demarker_mt5(B, n)), float(fast), float(slow))


# =====================================================================================
# 指标 18：ColorJMomentum（13357）
# =====================================================================================
def ind_jmomentum(B, mlen=8, jlen=8, jph=1, ipc=1):
    """ColorJMomentum.mq5 缓冲 0：动量 = 价 − 8 根前价（CMomentum，begin 0）→ JJMA(8, 相位, begin 9)，再 ÷_Point（只看斜率，不影响）。
    EA 的 iCustom 少传了 JPhase：实参依次落到 MLength=8、JMLength=8、JPhase=IPC=PRICE_CLOSE=1、IPC=0（→ 收盘价），所以相位 = 1。"""
    mom = SM.momentum(PS(B, ipc), mlen, begin=0)
    return SM.jjma(nz(mom), jlen, jph, begin=mlen + 1)


# =====================================================================================
# 指标 19：CyclePeriod（13538，照第 39 批 _cycle_period_k）
# =====================================================================================
@njit(cache=False)
def _cycle_period_k(h, l, alpha):
    n = len(h)
    K0 = (1.0 - 0.5 * alpha) ** 2; K1 = 2.0; K2 = K1 * (1.0 - alpha); K3 = (1.0 - alpha) ** 2
    F0 = 0.0962; F1 = 0.5769; F2 = 0.5; F3 = 0.08
    C1 = np.zeros(7, np.int64); C2 = np.zeros(5, np.int64); c1 = 1; c2 = 1
    Sm = np.zeros(7); Cy = np.zeros(7); Q1 = np.zeros(7); I1 = np.zeros(7); Pr = np.zeros(7); DP = np.zeros(5)
    inst = 1.0; cp = 1.0; out = np.zeros(n)
    for bar in range(n):
        b0 = C1[0]; b1 = C1[1]; b2 = C1[2]; b3 = C1[3]; b4 = C1[4]; b6 = C1[6]
        Pr[b0] = (h[bar] + l[bar]) / 2.0
        Sm[b0] = (Pr[b0] + 2.0 * Pr[b1] + 2.0 * Pr[b2] + Pr[b3]) / 6.0
        if bar < 6: Cy[b0] = (Pr[b0] - 2.0 * Pr[b1] + Pr[b2]) / 4.0
        else: Cy[b0] = K0 * (Sm[b0] - K1 * Sm[b1] + Sm[b2]) + K2 * Cy[b1] - K3 * Cy[b2]
        Q1[b0] = (F0 * Cy[b0] + F1 * Cy[b2] - F1 * Cy[b4] - F0 * Cy[b6]) * (F2 + F3 * inst)
        I1[b0] = Cy[C1[3]]
        if Q1[b0] != 0 and Q1[b1] != 0:
            DP[C2[0]] = (I1[b0] / Q1[b0] - I1[b1] / Q1[b1]) / (1.0 + I1[b0] * I1[b1] / (Q1[b0] * Q1[b1]))
        z = C2[0]
        DP[z] = max(0.1, DP[z]); DP[z] = min(1.1, DP[z])
        M = np.sort(DP.copy())
        md = M[2]
        DC = 15.0 if md == 0 else 6.28318 / md + 0.5
        inst = 0.67 * inst + 0.33 * DC
        cp = 0.85 * cp + 0.15 * inst
        out[bar] = cp
        if bar < n - 1:
            c1 = _recount(c1, 7, C1); c2 = _recount(c2, 5, C2)
    return out


def ind_cycle_period(B, alpha=0.07):
    """CyclePeriod.mq5（Ehlers 主导周期，中价）缓冲 0。"""
    return _cycle_period_k(B["h"].astype(float), B["l"].astype(float), float(alpha))


# =====================================================================================
# 指标 20：Extrem_N（14890）
# =====================================================================================
def ind_extrem_n(B, period=9):
    """Extrem_N.mq5：缓冲 0 = 最高价 > 9 根前最高价 时的最高价（否则 0）；缓冲 1 = 最低价 < 9 根前最低价 时的最低价（否则 0）。返回 (Up≠0, Dn≠0)。"""
    h = B["h"]; l = B["l"]
    up = h > shf(h, period); dn = l < shf(l, period)
    up[:period] = False; dn[:period] = False
    return up, dn


# =====================================================================================
# 指标 21：CronexCCI（13535）
# =====================================================================================
def ind_cronex_cci(B, n=25, m=0, fast=14, slow=25, ph=15):
    """CronexCCI.mq5：MT5 iCCI(25, 收盘)；A = XMA(14)（begin 正序 25），B = XMA(25)(A)（begin 25+GetStartBars=39）。返回 (A, B)。"""
    cc = cci_mt5(B["c"].astype(float), n)
    a = SM.xma(m, cc, fast, ph, begin=n)
    b = SM.xma(m, nz(a), slow, ph, begin=n + SM.get_start_bars(m, fast, ph))
    return a, b


# =====================================================================================
# 指标 22：CoppockHist（13533）
# =====================================================================================
def ind_coppock(B, r1=14, r2=11, sp=3, ipc=1):
    """CoppockHist.mq5 缓冲 0：ROCSum = (p − p[−14])/p[−14] + (p − p[−11])/p[−11]（从第 14 根起），再 SMA3（MASeries begin 14）。"""
    p = PS(B, ipc)
    with np.errstate(invalid="ignore", divide="ignore"):
        roc = (p - shf(p, r1)) / shf(p, r1) + (p - shf(p, r2)) / shf(p, r2)
    st = max(r1, r2); roc[:st] = np.nan
    return SM.sma(roc, sp, begin=st)


# =====================================================================================
# 指标 23：ColorBearsGap（14433）
# =====================================================================================
def ind_color_bears_gap(B, m1=0, l1=12, p1=15, m2=4, l2=5, p2=15):
    """ColorBearsGap.mq5：xbullsC = JJMA(5,15, begin 12)(最高 − SMA12(收盘))，xbullsO 同理用开盘价；
    Ind = xbullsO[t] − xbullsC[t−1]（÷_Point 只缩放）；颜色 >0 → 0、<0 → 2、=0 → 1（从第 12+30+2=44 根起）。"""
    h = B["h"].astype(float); mr1 = SM.get_start_bars(m1, l1, p1)
    xc = SM.xma(m2, nz(h - SM.xma(m1, B["c"].astype(float), l1, p1, begin=0)), l2, p2, begin=mr1)
    xo = SM.xma(m2, nz(h - SM.xma(m1, B["o"].astype(float), l1, p1, begin=0)), l2, p2, begin=mr1)
    ind = xo - shf(xc)
    with np.errstate(invalid="ignore"):
        col = np.where(ind > 0, 0.0, np.where(ind < 0, 2.0, 1.0))
    col[~np.isfinite(ind)] = np.nan
    col[:mr1 + SM.get_start_bars(m2, l2, p2) + 2] = np.nan
    return col


# =====================================================================================
# EA
# =====================================================================================
def _tf(D, tf):
    B = tf_bars(D, tf); return B, tf_points(D, B, tf)


def X15165(D, c):
    """Exp_Laguerre（H1）：颜色 2→1 开多，1→2 开空；颜色 1 平空、2 平多。"""
    tf = "H1"; B, P = _tf(D, tf); col = ind_color_laguerre(B)
    return color_net(D, B, col, lambda x: x == 1, lambda x: x == 2, lambda x: x == 2, lambda x: x == 1,
                     P, c, "mt5_15165_Laguerre", tf, 40)


def X14475(D, c):
    """Exp_iCCI_NR（H8）：本根颜色 0 且前一根 >0 开多；颜色 4 且前一根 <4 开空；前一根颜色 <2 平空、>2 平多（照字面看 Col[0]）。"""
    tf = "H8"; B, P = _tf(D, tf); col = ind_icci_nr(B, P); pc = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 0) & (pc > 0); so = (col == 4) & (pc < 4)
        sc = pc < 2; bc = pc > 2
    return exp_net(D, B, bo, bc, so, sc, P, 100, 200, c, "mt5_14475_iCCI_NR", tf, 52)


def X15513(D, c):
    """Exp_XDPOCandle（H4）：平滑 K 线颜色变 2 开多（平空），变 0 开空（平多）。"""
    tf = "H4"; B, P = _tf(D, tf); col = ind_xdpo_candle(B)
    return color_net(D, B, col, lambda x: x == 2, lambda x: x != 2, lambda x: x == 0, lambda x: x != 0,
                     P, c, "mt5_15513_XDPOCandle", tf, 40)


def X13798(D, c):
    """Exp_i-AMMA（H4）：AMMA(25) 斜率由降转升开多 / 由升转降开空。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_amma(B), P, c, "mt5_13798_i-AMMA", tf, 30)


def X12560(D, c):
    """Exp_Leading（H4）：NetLead 上穿 EMA 开多 / 下穿开空（前一根严格反向）。"""
    tf = "H4"; B, P = _tf(D, tf); net, em = ind_leading(B)
    return cross_strict_net(D, B, net, em, P, c, "mt5_12560_Leading", tf, 15)


def X13214(D, c):
    """Exp_ColorZerolagTriX（H4）：Fast 上穿 Slow 开多 / 下穿开空（前一根严格反向）。"""
    tf = "H4"; B, P = _tf(D, tf); fa, sl = ind_zerolag_trix(B)
    return cross_strict_net(D, B, fa, sl, P, c, "mt5_13214_ColorZerolagTriX", tf, 275)


def X15761(D, c):
    """Exp_Directed_Movement_Candle（H4）：颜色变 2 开多（2 平空），变 0 开空（0 平多）。"""
    tf = "H4"; B, P = _tf(D, tf); col = ind_directed_movement_candle(B)
    return color_net(D, B, col, lambda x: x == 2, lambda x: x < 2, lambda x: x == 0, lambda x: x > 0,
                     P, c, "mt5_15761_Directed_Movement_Candle", tf, 62)


def X15801(D, c):
    """Exp_iDeMarkerSign（H4）：DeMarker 上穿 0.3 买箭头 / 下穿 0.7 卖箭头，箭头开仓并平反向，无箭头按最近箭头平反向。"""
    tf = "H4"; B, P = _tf(D, tf); bu, se = ind_demarker_sign(B)
    return arrows_net(D, B, bu, se, P, c, "mt5_15801_iDeMarkerSign", tf, 20)


def _digit_system(D, c, kind, ea):
    tf = "H4"; B, P = _tf(D, tf); col = ind_jxtl_digit_system(B, P, kind)
    return color_net(D, B, col, lambda x: x > 2, lambda x: x < 3, lambda x: x < 2, lambda x: x > 1,
                     P, c, ea, tf, (39 if kind == "fatl" else 65) + 30 + 2 + 4)


def X15888(D, c):
    """Exp_JFatl_Digit_System（H4）：收盘突破 2 根前的 JFATL(高/低) 取整通道，颜色 >2 开多 / <2 开空。"""
    return _digit_system(D, c, "fatl", "mt5_15888_JFatl_Digit_System")


def X16371(D, c):
    """Exp_JSatl_Digit_System（H4）：同 15888，FATL 换 SATL。"""
    return _digit_system(D, c, "satl", "mt5_16371_JSatl_Digit_System")


def X12594(D, c):
    """Exp_NRatioSign（H4）：NRatio 上穿 20 买箭头 / 下穿 80 卖箭头（MODE_OUT）。"""
    tf = "H4"; B, P = _tf(D, tf); bu, se = ind_nratio_sign(B)
    return arrows_net(D, B, bu, se, P, c, "mt5_12594_NRatioSign", tf, 15)


def X18424(D, c):
    """Exp_ColorJFatl_Digit_Tm（H4）：颜色变 2 开多 / 变 0 开空；另外每天服务器 23:59 那一分钟强制平仓（TimeTrade 默认 0:00–23:59）。"""
    tf = "H4"; B, P = _tf(D, tf); col = ind_color_jfatl_digit(B, 10 * P); pc = shf(col)
    warm = 39 + 30 + 1 + 4
    with np.errstate(invalid="ignore"):
        bn = col == 2; sn = col == 0
        bo = bn & (pc < 2); so = sn & (pc > 0)
    for a in (bo, so, bn, sn): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book_cut(D, B, ent, sn, bn, stopsP(P, 100, 200, 0), cut_minutes(D, 23 * 60 + 59),
                        c, "mt5_18424_ColorJFatl_Digit_Tm", tf)


def X19344(D, c):
    """Exp_ColorJFatl_Digit_Duplex（H4 / H4）：多单本子颜色变 2 开多、颜色 0 平多；空单本子颜色变 0 开空、颜色 2 平空。"""
    tf = "H4"; B, P = _tf(D, tf); col = ind_color_jfatl_digit(B, 10 * P); pc = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 2) & (pc < 2); so = (col == 0) & (pc > 0)
        bc = col == 0; sc = col == 2
    return exp_duplex(D, B, bo, bc, so, sc, P, 100, 200, c, "mt5_19344_ColorJFatl_Digit_Duplex", tf, 39 + 30 + 1 + 4)


def _schaff_net(D, c, stc, start, ea, tf):
    B, P = _tf(D, tf); s = stc(B); col = schaff_color(s, start)
    return color_net(D, B, col, lambda x: x > 5, lambda x: x < 6, lambda x: x < 2, lambda x: x > 1,
                     P, c, ea, tf, start + 5)


def X14064(D, c):
    """Exp_ColorSchaffDeMarkerTrendCycle（H4）：STC 进入 >60 区（颜色 6/7）开多，进入 <−60 区（颜色 0/1）开空；在区内平反向。"""
    return _schaff_net(D, c, lambda B: ind_schaff(nz(demarker_mt5(B, 23)), nz(demarker_mt5(B, 50)), 10), 60,
                       "mt5_14064_ColorSchaffDeMarkerTrendCycle", "H4")


def X13850(D, c):
    """Exp_ColorSchaffJJRSXTrendCycle（H4）：同 14064，快慢线换成 JJRSX(23/50, Smooth 8, 相位 100)。"""
    return _schaff_net(D, c, lambda B: ind_schaff(ind_jjrsx(B, 23, 8, 100), ind_jjrsx(B, 50, 8, 100), 10), 90,
                       "mt5_13850_ColorSchaffJJRSXTrendCycle", "H4")


def X13526(D, c):
    """Exp_ColorXdinMA（H6）：2·SMA10 − SMA20 斜率由降转升开多 / 由升转降开空。"""
    tf = "H6"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_xdinma(B), P, c, "mt5_13526_ColorXdinMA", tf, 25)


def X77009(D, c):
    """SuperTrend TV EA（图表周期，默认 H1）：方向翻成 −1（上升）→ 平空、开多，止损 = 刚收盘那根的 SuperTrend 线（下轨）；
    翻成 +1 → 平多、开空，止损 = 上轨。无止盈；开盘价已越过止损线则不开（只平）。"""
    tf = "H1"; B = tf_bars(D, tf)
    st, dr = _supertrend_tv_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), 10, 3.0)
    pdr = shf(dr)
    flip = (dr != 0) & (pdr != 0) & (dr != pdr) & np.isfinite(pdr)
    bo = flip & (dr == -1); so = flip & (dr == 1)
    ent = np.where(bo, 1, np.where(so, -1, 0)); ent[:12] = 0

    def stops(j, d, e):
        s = st[j]
        if not np.isfinite(s) or (d > 0 and s >= e) or (d < 0 and s <= e): return np.nan, 0.0, 0.0
        return s, 0.0, 0.0
    return run_book2(D, B, ent, so, bo, stops, 0, c, "mt5_77009_SuperTrendTV", tf)


def X14492(D, c):
    """Exp_Digital_CCI_Woodies（H6）：6 周期线上穿 14 周期线开多 / 下穿开空。"""
    tf = "H6"; B, P = _tf(D, tf); a, b = ind_digital_cci_woodies(B)
    return cross_net(D, B, b, a, P, c, "mt5_14492_Digital_CCI_Woodies", tf, 58)


def X14229(D, c):
    """Exp_JMACandleSign（H4）：JMA(开) 下穿 JMA(收) 买箭头 / 上穿卖箭头。"""
    tf = "H4"; B, P = _tf(D, tf); bu, se = ind_jma_candle_sign(B)
    return arrows_net(D, B, bu, se, P, c, "mt5_14229_JMACandleSign", tf, 36)


def X14452(D, c):
    """Exp_ColorMETRO_DeMarker（H8）：DeMarker 快阶梯线上穿慢阶梯线开多 / 下穿开空。"""
    tf = "H8"; B, P = _tf(D, tf); f, s = ind_color_metro_demarker(B)
    return cross_net(D, B, f, s, P, c, "mt5_14452_ColorMETRO_DeMarker", tf, 12)


def X13357(D, c):
    """Exp_ColorJMomentum（H8）：JJMA 平滑动量斜率由降转升开多 / 由升转降开空。"""
    tf = "H8"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_jmomentum(B), P, c, "mt5_13357_ColorJMomentum", tf, 8 + 31 + 4)


def X13538(D, c):
    """Exp_CyclePeriod（H6）：主导周期线斜率由降转升开多 / 由升转降开空。"""
    tf = "H6"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_cycle_period(B), P, c, "mt5_13538_CyclePeriod", tf, 25)


def X14890(D, c):
    """Exp_Extrem_N（H4）：本根只有 Up（新高于 9 根前）且前一根有 Dn → 开多；本根只有 Dn 且前一根有 Up → 开空；只有 Up 平空、只有 Dn 平多。"""
    tf = "H4"; B, P = _tf(D, tf); up, dn = ind_extrem_n(B)
    bn = up & ~dn; sn = dn & ~up
    bo = bn & prev(dn); so = sn & prev(up)
    return exp_net(D, B, bo, sn, so, bn, P, 100, 200, c, "mt5_14890_Extrem_N", tf, 12)


def X13535(D, c):
    """Exp_CronexCCI（H4）：CCI 的 SMA14 上穿其 SMA25 开多 / 下穿开空。"""
    tf = "H4"; B, P = _tf(D, tf); a, b = ind_cronex_cci(B)
    return cross_net(D, B, a, b, P, c, "mt5_13535_CronexCCI", tf, 25 + 14 + 25 + 4)


def X13533(D, c):
    """Exp_CoppockHist（H8）：Coppock 斜率由降转升开多 / 由升转降开空。"""
    tf = "H8"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_coppock(B), P, c, "mt5_13533_CoppockHist", tf, 23)


def X14433(D, c):
    """Exp_ColorBearsGap（H8）：颜色变 0（Ind>0）开多、平空；变 2（Ind<0）开空、平多。"""
    tf = "H8"; B, P = _tf(D, tf); col = ind_color_bears_gap(B)
    return color_net(D, B, col, lambda x: x == 0, lambda x: x > 0, lambda x: x == 2, lambda x: x < 2,
                     P, c, "mt5_14433_ColorBearsGap", tf, 48)


FUNCS = [X15165, X14475, X15513, X13798, X12560, X13214, X15761, X15801, X15888, X16371, X12594, X18424, X19344,
         X14064, X13850, X13526, X77009, X14492, X14229, X14452, X13357, X13538, X14890, X13535, X13533, X14433]
