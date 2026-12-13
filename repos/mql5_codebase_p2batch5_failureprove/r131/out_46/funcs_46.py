# -*- coding: utf-8 -*-
"""第 46 批：list_46.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_46.md，28 个的去留见 triage_46.json。
全部是 Kositsin 的 Exp_ 系列（TradeAlgorithms.mqh，净额账户单仓；21410 的 NN3_MMRec 按 magic 分开 → 每套多空各一本账）。
每个自定义指标翻成一个 ind_* 函数；Kositsin 平滑库一律用 smooth.py（SM.xma / SM.jjma / SM.t3 / SM.jurx / SM.fatl / SM.lwma …）。
通用工具（stopsP、tf_bars、tf_points、run_book2、daily_close_capf、exp_net、exp_duplex、arrow_close、slope_flags、cross_flags、
_round_color、rvi/wpr 等）照抄第 40/43 批，保持各批一致；Stopreversal、ColorJFatl_Digit、ColorX2MA_Digit、JCCX、
Schaff 环形数组、Zerolag 五周期骨架与第 36/40/43 批同源同文，照抄那几批的翻译。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑用 SM.xxx 调
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit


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
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()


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
    第 j 根收盘出信号，第 j+1 根开盘先平后开（平仓那一分钟可以进新单）。capf(s)：额外的强制平仓分钟。"""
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


def _b(x): return np.asarray(x, bool)


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN, capf=None):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开；买卖同根都有时买优先。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo = _b(bo).copy(); so = _b(so).copy(); bc = _b(bc).copy(); sc = _b(sc).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold, capf=capf)


def exp_duplex(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200):
    """按 magic 分开的多空两本账（对冲账户）：多单和空单各自单仓、各自管理，可以同时一多一空。"""
    n = len(B["c"]); z = np.zeros(n, bool)
    eL = np.where(_b(bo), 1, 0); eL[:warm] = 0
    eS = np.where(_b(so), -1, 0); eS[:warm] = 0
    bc = _b(bc).copy(); sc = _b(sc).copy(); bc[:warm] = False; sc[:warm] = False
    st = stopsP(P, slp, tpp, 0)
    return run_book2(D, B, eL, bc, z, st, 0, c, ea, tf) + run_book2(D, B, eS, z, sc, st, 0, c, ea, tf)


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
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] 比 v[j−2] 低（strict：<；否则 ≤）→ 开多；反之对称。"""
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


def color2_flags(col, bull, bear, bull_prev, bear_prev):
    """颜色型（CopyBuffer 2 根）：col[j]==bull → 平空，且 bull_prev(col[j−1]) → 开多；col[j]==bear → 平多，且 bear_prev(col[j−1]) → 开空。
    bull_prev / bear_prev 是对前一根颜色的判断函数（照各 EA 源码的 <2、>0、==2 等写法）。"""
    col = np.asarray(col, float); p = sh(col)
    with np.errstate(invalid="ignore"):
        up = col == bull; dn = col == bear
        bo = up & np.isfinite(p) & bull_prev(p); so = dn & np.isfinite(p) & bear_prev(p)
    return bo, dn, so, up


@njit(cache=False)
def _round_color(x, u, start, up_c, dn_c, init):
    """Digit 版指标：线值按单位 u 取整（MathRound），取整后上升 → up_c，下降 → dn_c，不变沿用上一根颜色（第 start−1 根为 init）。
    同一根里前后两值用同一个单位 u[i] 取整（u 随 ATR 变）。"""
    n = len(x); col = np.full(n, np.nan); last = init
    for i in range(start, n):
        if not (np.isfinite(x[i]) and np.isfinite(x[i - 1]) and np.isfinite(u[i]) and u[i] > 0):
            continue
        tr = np.floor(x[i] / u[i] + 0.5) - np.floor(x[i - 1] / u[i] + 0.5)
        if tr > 0: last = up_c
        elif tr < 0: last = dn_c
        col[i] = last
    return col


# =====================================================================================
# MT5 内置指标（照第 40/43 批）
# =====================================================================================
def rvi_mt5(B, n=10):
    """MT5 RVI.mq5 主线：Σ_n[(C−O)+2(C1−O1)+2(C2−O2)+(C3−O3)] / Σ_n[(H−L)+2(…)+…]；
    信号线 = (RVI + 2·RVI[−1] + 2·RVI[−2] + RVI[−3]) / 6。"""
    co = B["c"] - B["o"]; hl = B["h"] - B["l"]
    v1 = co + 2 * sh(co) + 2 * sh(co, 2) + sh(co, 3); v2 = hl + 2 * sh(hl) + 2 * sh(hl, 2) + sh(hl, 3)
    s1 = pd.Series(v1).rolling(n).sum().to_numpy(); s2 = pd.Series(v2).rolling(n).sum().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(s2 != 0, s1 / s2, s1)
    sig = (r + 2 * sh(r) + 2 * sh(r, 2) + sh(r, 3)) / 6.0
    return r, sig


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


def ao_mt5(B):
    """MT5 iAO：SMA5(中价) − SMA34(中价)。"""
    md = (B["h"] + B["l"]) / 2.0
    return sma(md, 5) - sma(md, 34)


def ac_mt5(B):
    """MT5 iAC：AO − SMA5(AO)。"""
    ao = ao_mt5(B)
    return ao - sma(ao, 5)


# =====================================================================================
# 指标 1：Stopreversal（19425，与第 36 批 18942 同文）
# =====================================================================================
@njit(cache=False)
def _stopreversal(price, npips, start):
    m = len(price); buy = np.zeros(m, np.bool_); sell = np.zeros(m, np.bool_); prev = 0.0
    for i in range(start, m):
        p = price[i]; pp = price[i - 1]
        if p == prev: ts = prev
        elif pp < prev and p < prev: ts = min(prev, p * (1 + npips))
        elif pp > prev and p > prev: ts = max(prev, p * (1 - npips))
        elif p > prev: ts = p * (1 - npips)
        else: ts = p * (1 + npips)
        if p > ts and pp < prev and prev != 0: buy[i] = True
        if p < ts and pp > prev and prev != 0: sell[i] = True
        prev = ts
    return buy, sell


def ind_stopreversal(B, npips=0.004, ipc=1):
    """Stopreversal：价格百分比跟踪线（0.4%）翻转：价由线下翻到线上 → 买箭头（缓冲 1），反之卖箭头（缓冲 0）。
    PREV 初值 0；源码 limit = rates_total − min_rates_total(16)，正序第一根 = 15。"""
    return _stopreversal(PS(B, ipc), npips, 15)


# =====================================================================================
# 指标 2：XCCX / ColorXCCXCandle（14260）
# =====================================================================================
def ind_xccx(B, ipc, dm=4, dl=15, dph=15, mm=7, ml=15, mph=15):
    """XCCX：xma = XMA_D(价, begin 0)（JJMA 15，相位 15）；up = 价 − xma；
    XCCX = 100 × XMA_M(up) / XMA_M(|up|)（T3 15，曲率 15，begin = GetStartBars(JJMA) = 30）；分子为 0 时 EMPTY（这里 NaN）。"""
    p = PS(B, ipc)
    x = SM.xma(dm, p, dl, dph, begin=0)
    up = p - x
    b = SM.get_start_bars(dm, dl, dph)
    u = SM.xma(mm, nz(up), ml, mph, begin=b); d = SM.xma(mm, nz(np.abs(up)), ml, mph, begin=b)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(u != 0, 100.0 * u / d, np.nan)
    return r


def ind_color_xccx_candle(B):
    """ColorXCCXCandle：开盘价、收盘价各算一条 XCCX（缓冲 0/3）；开 < 收 → 颜色 2，开 > 收 → 0，相等 → 1（缓冲 4）。"""
    xo = ind_xccx(B, 2); xc = ind_xccx(B, 1)
    col = np.where(xo < xc, 2.0, np.where(xo > xc, 0.0, 1.0))
    col[~(np.isfinite(xo) & np.isfinite(xc))] = np.nan
    return col


# =====================================================================================
# 指标 3：LaguerreFilter（13971）
# =====================================================================================
@njit(cache=False)
def _laguerre_filter(h, l, g):
    """源码 static L0_..L3A_ 首次为 0，局部 L0..L3 从 0 起递推（前 5 根的 else 分支只改静态变量，满算时不影响局部递推）。
    缓冲 0 = (L0+2L1+2L2+L3)/6（bar > 4），缓冲 1 = FIR (p+2p1+2p2+p3)/6，p = 中价。"""
    n = len(h); lag = np.full(n, np.nan); fir = np.full(n, np.nan)
    L0 = 0.0; L1 = 0.0; L2 = 0.0; L3 = 0.0
    for i in range(n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        p = (h[i] + l[i]) / 2.0
        L0 = (1 - g) * p + g * L0A
        L1 = -g * L0 + L0A + g * L1A
        L2 = -g * L1 + L1A + g * L2A
        L3 = -g * L2 + L2A + g * L3A
        if i > 4:
            lag[i] = (L0 + 2.0 * L1 + 2.0 * L2 + L3) / 6.0
            fir[i] = (p + 2.0 * (h[i - 1] + l[i - 1]) / 2.0 + 2.0 * (h[i - 2] + l[i - 2]) / 2.0 + (h[i - 3] + l[i - 3]) / 2.0) / 6.0
        else:
            lag[i] = p
    return lag, fir


def ind_laguerre_filter(B, gamma=0.7):
    return _laguerre_filter(B["h"].astype(float), B["l"].astype(float), gamma)


# =====================================================================================
# 指标 4：ColorX2MA_Digit（21410，与第 40 批 15792 同文）
# =====================================================================================
def ind_colorx2ma_digit(B, P, digit=2, m1=0, l1=12, p1=15, m2=4, l2=5, p2=15, ipc=1):
    """ColorX2MA_Digit：XMA(SMA12, begin 0) → XMA(JJMA5, 相位 15, begin = GetStartBars(SMA,12) = 12)，
    按 _Point·10^Digit 取整（5 位报价 → 10^(Digit−1) 个 4 位点 = 10^(Digit−1)·P）；
    颜色（缓冲 1）：取整后上升 0、下降 2、不变沿用（从 min_rates_total = 12+30+2 起）。"""
    sb = SM.get_start_bars(m1, l1, p1)
    x2 = SM.xma(m2, SM.xma(m1, PS(B, ipc), l1, p1, begin=0), l2, p2, begin=sb)
    u = (10.0 ** (digit - 1)) * np.asarray(P, float)
    return _round_color(x2, u, sb + SM.get_start_bars(m2, l2, p2) + 2, 0.0, 2.0, 1.0)


# =====================================================================================
# 指标 5：StepMA_NRTR（15237）
# =====================================================================================
@njit(cache=False)
def _stepma_nrtr(h, l, c, pt, Len, Kv, start):
    """StepSizeCalc：最近 Len 根（含本根）的 H−L 最大值与最小值之和的一半 ×Kv，按 _Point 取整成点数（为 0 时取 1 点）。
    StepMACalc（Switch 默认 HighLow = 枚举 0 = false → 走收盘价分支）：smax0 = C+2S，smin0 = C−2S；
    首次 smax1 = L+2S、smin1 = H−2S、trend1 = 0；C > smax1 → trend +1，C < smin1 → −1，否则沿用；
    trend>0：smin0 = max(smin0, smin1)；trend<0：smax0 = min(smax0, smax1)。
    trend0>0 → 上线（缓冲 0）有值，前一根 trend<0 时买箭头（缓冲 2）；trend0<0 → 下线（缓冲 1），前一根 >0 时卖箭头（缓冲 3）。
    返回 (状态 +1/−1/0, 买箭头, 卖箭头)。"""
    n = len(c); st = np.zeros(n); buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_)
    first = True; smax1 = 0.0; smin1 = 0.0; trend1 = 0
    for i in range(start, n):
        mx = -1e300; mn = 1e300
        for k in range(Len):
            r = h[i - k] - l[i - k]
            if r > mx: mx = r
            if r < mn: mn = r
        p = pt[i]
        raw = 0.5 * Kv * (mx + mn)
        if np.isfinite(p) and p > 0:
            S = np.floor(raw / p + 0.5) * p
            if S == 0: S = p
        else:
            S = raw
            if S == 0: continue
        S2 = 2.0 * S
        if first:
            trend1 = 0; smax1 = l[i] + S2; smin1 = h[i] - S2; first = False
        smax0 = c[i] + S2; smin0 = c[i] - S2
        trend0 = trend1
        if c[i] > smax1: trend0 = 1
        if c[i] < smin1: trend0 = -1
        if trend0 > 0:
            if smin0 < smin1: smin0 = smin1
        else:
            if smax0 > smax1: smax0 = smax1
        t1_ = trend1
        smax1 = smax0; smin1 = smin0; trend1 = trend0
        st[i] = trend0
        if trend0 > 0 and t1_ < 0: buy[i] = True
        if trend0 < 0 and t1_ > 0: sell[i] = True
    return st, buy, sell


def ind_stepma_nrtr(B, P, Len=10, Kv=1.0):
    """_Point = 0.1 个 4 位点 = 0.1·P。源码 limit = rates_total − (Len+3)，正序第一根 = Len+2。"""
    return _stepma_nrtr(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float),
                        0.1 * np.asarray(P, float), Len, Kv, Len + 2)


# =====================================================================================
# 指标 6：LeManTrendHist（14375）
# =====================================================================================
def ind_lemantrend_hist(B, Min=13, Midle=21, Max=34, PeriodEMA=3, xm=4, xl=5, xph=100):
    """LeManTrendHist：HH = Σ(高 − 前 Min/Midle/Max 根最高（不含本根）)，LL = Σ(前 N 根最低 − 低)；
    Bulls = EMA3(HH)、Bears = EMA3(LL)（CMoving_Average EMA），Range = Bulls − Bears，再 XMA(JJMA5, 相位 100)。
    三个平滑的 begin 都是倒序 maxbar1 = 正序 min_rates_1 = Max+1 = 35。缓冲 0 = 平滑后的 Range。"""
    h, l = B["h"].astype(float), B["l"].astype(float)
    HH = sum(h - sh(rmax(h, p), 1) for p in (Min, Midle, Max))
    LL = sum(sh(rmin(l, p), 1) - l for p in (Min, Midle, Max))
    b = max(Min, Midle, Max) + 1
    bu = SM.ema(nz(HH), PeriodEMA, begin=b); be = SM.ema(nz(LL), PeriodEMA, begin=b)
    return SM.xma(xm, nz(bu - be), xl, xph, begin=b)


# =====================================================================================
# 指标 7：wlxBW5Zone（16122）
# =====================================================================================
@njit(cache=False)
def _bw5zone(ao, ac, start):
    """AO、AC 连续 5 根（本根和前 4 根）都上升 且 flagUP 未置 → 买箭头（Dir=ON 顺势），置 flagUP；
    连续 5 根都下降 且 flagDown 未置 → 卖箭头，置 flagDown。之后 AO 或 AC 本根比上一根低 → 清 flagUP；
    AO 或 AC 本根比上一根高 → 清 flagDown。flag 初值 false。"""
    n = len(ao); buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_)
    fu = False; fd = False
    for i in range(start, n):
        if not fu:
            if (ao[i] > ao[i - 1] and ao[i - 1] > ao[i - 2] and ao[i - 2] > ao[i - 3] and ao[i - 3] > ao[i - 4]
                    and ac[i] > ac[i - 1] and ac[i - 1] > ac[i - 2] and ac[i - 2] > ac[i - 3] and ac[i - 3] > ac[i - 4]):
                buy[i] = True; fu = True
        if not fd:
            if (ao[i] < ao[i - 1] and ao[i - 1] < ao[i - 2] and ao[i - 2] < ao[i - 3] and ao[i - 3] < ao[i - 4]
                    and ac[i] < ac[i - 1] and ac[i - 1] < ac[i - 2] and ac[i - 2] < ac[i - 3] and ac[i - 3] < ac[i - 4]):
                sell[i] = True; fd = True
        if ao[i] < ao[i - 1] or ac[i] < ac[i - 1]: fu = False
        if ao[i] > ao[i - 1] or ac[i] > ac[i - 1]: fd = False
    return buy, sell


def ind_wlx_bw5zone(B):
    """源码 min_rates_total = max(max(37,33)+4, 12) = 41，limit = rates_total − 41 → 正序第一根 40。"""
    return _bw5zone(nz(ao_mt5(B)), nz(ac_mt5(B)), 40)


# =====================================================================================
# 指标 8：ColorJFatl_Digit（15790，与第 40 批 21361/21409 同文）
# =====================================================================================
def ind_jfatl_digit(B, P, length=5, phase=-100, ipc=1, digit=2):
    """ColorJFatl_Digit：FATL（39 抽头，从第 38 根）→ JJMA(length, phase, begin 38)，按 _Point·10^Digit 取整
    （= 10^(Digit−1)·P）；颜色：取整后上升 2、下降 0、不变沿用（缓冲 1）。"""
    f = SM.fatl(PS(B, ipc), begin=0)
    j = SM.jjma(f, length, phase, begin=38)
    u = (10.0 ** (digit - 1)) * np.asarray(P, float)
    return _round_color(j, u, 38 + 30 + 1, 2.0, 0.0, 1.0)


# =====================================================================================
# 指标 9：TEMA_CUSTOM（13943）
# =====================================================================================
def ind_tema_custom(B, ipc=5, m=1, l1=12, l2=5, l3=5, ph=15):
    """TEMA_CUSTOM：x1 = XMA1(中价, EMA12, begin 0)，x2 = XMA2(x1, EMA5, begin StartBars1)，x3 = XMA3(x2, EMA5, begin StartBars2)；
    线 = 3·x1 − 3·x2 + x3。源码 StartBars2 被赋值两次（第二次用第 3 级参数）、StartBars3 未赋值，但 EMA 的 GetStartBars = 0，
    三级 begin 全是 0，不影响。"""
    p = PS(B, ipc)
    x1 = SM.xma(m, p, l1, ph, begin=0)
    x2 = SM.xma(m, x1, l2, ph, begin=SM.get_start_bars(m, l1, ph))
    x3 = SM.xma(m, x2, l3, ph, begin=SM.get_start_bars(m, l3, ph))
    return 3 * x1 - 3 * x2 + x3


# =====================================================================================
# 指标 10：ForexLine（14896）
# =====================================================================================
def ind_forexline(B, ipc=1):
    """ForexLine：x2 = LWMA10(LWMA5(收), begin 5)，x4 = LWMA20(LWMA20(收), begin 20)；颜色（缓冲 1）：x2 > x4 → 0，x2 < x4 → 2，否则 1。"""
    p = PS(B, ipc)
    x1 = SM.lwma(p, 5, begin=0); x2 = SM.lwma(x1, 10, begin=SM.get_start_bars(3, 5))
    x3 = SM.lwma(p, 20, begin=0); x4 = SM.lwma(x3, 20, begin=SM.get_start_bars(3, 20))
    col = np.where(x2 > x4, 0.0, np.where(x2 < x4, 2.0, 1.0))
    col[~(np.isfinite(x2) & np.isfinite(x4))] = np.nan
    return col


# =====================================================================================
# 指标 11：XMACandles（16649）
# =====================================================================================
def ind_xma_candles(B, m=7, L=12, ph=15):
    """XMACandles：开、收各做 XMA(T3 12，曲率 15，begin 0)；平滑开 < 平滑收 → 颜色 2，> → 0，= → 1（缓冲 4）。"""
    xo = SM.xma(m, B["o"].astype(float), L, ph, begin=0); xc = SM.xma(m, B["c"].astype(float), L, ph, begin=0)
    col = np.where(xo < xc, 2.0, np.where(xo > xc, 0.0, 1.0))
    col[~(np.isfinite(xo) & np.isfinite(xc))] = np.nan
    return col


# =====================================================================================
# 指标 12：ColorSchaff*TrendCycle（13489 WPR 版、13879 JCCX 版；环形数组照第 43 批）
# =====================================================================================
@njit(cache=False)
def _schaff_k(macd, cyc):
    """环形数组 MACD[]/ST[] 长度 Cycle，Count[] 初值全 0、static count=1（第 1、2 根都写在 0 号格，照源码）；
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
    """缓冲 0 = STC（−100..+100）。MACD = 快线 − 慢线；还没出值的按 0。"""
    m = np.asarray(fast, float) - np.asarray(slow, float)
    return _schaff_k(nz(m), int(cycle))


def schaff_color(stc, start, hi=60, lo=-60):
    """颜色（缓冲 1）：>0：>High 且 dSts≥0 → 7、<0 → 6；≤High 时 dSts≥0 → 5、否则 4；
    <0：<Low 且 dSts<0 → 0、否则 1；≥Low 时 dSts<0 → 2、否则 3；=0 → 4。从 start 起（之前源码是未赋值 0，这里 NaN）。"""
    d = stc - sh(stc)
    col = np.full(len(stc), 4.0)
    pos = stc > 0; neg = stc < 0
    with np.errstate(invalid="ignore"):
        col = np.where(pos & (stc > hi), np.where(d >= 0, 7.0, 6.0), col)
        col = np.where(pos & ~(stc > hi), np.where(d >= 0, 5.0, 4.0), col)
        col = np.where(neg & (stc < lo), np.where(d < 0, 0.0, 1.0), col)
        col = np.where(neg & ~(stc < lo), np.where(d < 0, 2.0, 3.0), col)
    col[:start] = np.nan
    return col


def ind_schaff_wpr(B, fast=23, slow=50, cycle=10):
    h, l, c = (B[k].astype(float) for k in "hlc")
    stc = ind_schaff(wpr_mt5(h, l, c, fast), wpr_mt5(h, l, c, slow), cycle)
    return schaff_color(stc, max(fast, slow) + cycle + 1 - 1)


def ind_jccx(B, jma_len=8, jma_phase=100, jurx_len=8, ipc=1):
    """JCCX.mq5（第 43 批同文）：jma = JJMA(价, JMALength, phase, begin 0)；up = 价 − jma；
    JCCX = JurX(up, begin 30) / JurX(|up|, begin 30)，夹到 ±1。JurX 还没出值时源码两个都是 EMPTY_VALUE，比值 = 1；
    分母为 0 时源码给 EMPTY_VALUE，这里沿用上一个值（极少见）。"""
    p = PS(B, ipc)
    jma = SM.jjma(p, jma_len, jma_phase, begin=0)
    up = p - jma
    u = SM.jurx(nz(up), jurx_len, begin=30); d = SM.jurx(nz(np.abs(up)), jurx_len, begin=30)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.clip(u / d, -1, 1)
    r = np.where(np.isfinite(u) & np.isfinite(d), r, 1.0)
    r = np.where(d == 0, np.nan, r)
    return pd.Series(r).ffill().fillna(1.0).to_numpy()


def ind_schaff_jccx(B, fast=23, slow=50, smooth=8, jph=100, cycle=10, ipc=1):
    """ColorSchaffJCCXTrendCycle：快/慢 JCCX = JCCX(JMALength = 23/50, 相位 100, JurX 8)。"""
    stc = ind_schaff(ind_jccx(B, fast, jph, smooth, ipc), ind_jccx(B, slow, jph, smooth, ipc), cycle)
    return schaff_color(stc, 32 + cycle + 1 - 1)


# =====================================================================================
# 指标 13：Zerolag 五周期骨架（13796 HLR、13875 JCCX；照第 40 批）
# =====================================================================================
@njit(cache=False)
def _zerolag_slow(fast, start, smoothing):
    n = len(fast); slow = np.full(n, np.nan)
    if start >= n: return slow
    c = (smoothing - 1.0) / smoothing
    slow[start] = fast[start] / smoothing
    for i in range(start + 1, n):
        slow[i] = fast[i] / smoothing + slow[i - 1] * c
    return slow


def _zerolag(oscs, factors, start, smoothing):
    """Fast = Σ Factor_k·Osc_k，源码第 3 项误用 Factor2（Osc3 = Factor2·Osc3），照字面；
    Slow[start] = Fast/smoothing，之后 Slow = Fast/smoothing + Slow[−1]·(smoothing−1)/smoothing。"""
    f1, f2, f3, f4, f5 = factors
    fast = f1 * oscs[0] + f2 * oscs[1] + f2 * oscs[2] + f4 * oscs[3] + f5 * oscs[4]
    fast = np.asarray(fast, float)
    slow = _zerolag_slow(np.where(np.isfinite(fast), fast, np.nan), start, float(smoothing))
    fast = fast.copy(); fast[:start] = np.nan
    return fast, slow


def ind_hlr(B, R):
    """HLR：100×(中价 − R 根最低)/(R 根最高 − R 根最低)（含本根），区间为 0 → 0；正序第 R+1 根起。"""
    hh = rmax(B["h"], R); ll = rmin(B["l"], R); md = (B["h"] + B["l"]) / 2.0; hl = hh - ll
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(hl != 0, 100.0 * (md - ll) / hl, 0.0)
    v[:R + 1] = np.nan
    return v


def ind_zerolag_hlr(B, smoothing=15, periods=(8, 21, 34, 55, 89), factors=(0.05, 0.10, 0.16, 0.26, 0.43)):
    """ColorZerolagHLR：StartBar = 3·max(周期)+2+1 = 270，首值在正序第 270 根。返回 (Fast=缓冲0, Slow=缓冲1)。"""
    osc = [ind_hlr(B, p) for p in periods]
    return _zerolag(osc, factors, 3 * max(periods) + 3, smoothing)


def ind_zerolag_jccx(B, smoothing=15, smooth=8, jph=100, periods=(8, 21, 34, 55, 89), factors=(0.05, 0.10, 0.16, 0.26, 0.43)):
    """ColorZerolagJCCX：五个 JCCX(JMALength = 周期, 相位 100, JurX 8)；StartBar = 3·32+2 = 98（正序第 98 根首值）。"""
    osc = [ind_jccx(B, p, jph, smooth, 1) for p in periods]
    return _zerolag(osc, factors, 98, smoothing)


# =====================================================================================
# 指标 14：LinearRegSlope_V1（14009）
# =====================================================================================
def ind_linreg_slope(B, L=12, ipc=1):
    """LinearRegSlope_V1：Smooth = XMA(SMA12, begin 0)；环形数组里 Smooth[Count[k]] = k 根前的值。
    bar > L 时 SumY = Σ_{k<L} y[t−k]、Sum1 = Σ k·y[t−k]；Num1 = L·Sum1 − SumBars·SumY；斜率 = 100·Num1/Num2，
    SumBars = L(L−1)/2，Num2 = SumBars² − L·Σk²。bar ≤ L 时两和为 0 → 斜率 0。触发线 = 斜率[t−1]（bar > 12）。
    源码在 SMA 还没出值的几根（2..10）里把 EMPTY_VALUE 当数用，窗口含这些值的 bar 13..21 是垃圾值，这里记 NaN。"""
    y = SM.xma(0, PS(B, ipc), L, 15, begin=0)
    n = len(y)
    SumBars = L * (L - 1) * 0.5; SumSqr = (L - 1.0) * L * (2.0 * L - 1.0) / 6.0; Num2 = SumBars * SumBars - L * SumSqr
    W = np.lib.stride_tricks.sliding_window_view(y, L)          # W[t−L+1] = y[t−L+1..t]
    k = np.arange(L)[::-1].astype(float)                         # 窗口最后一个元素 k=0
    Sum1 = np.full(n, np.nan); SumY = np.full(n, np.nan)
    Sum1[L - 1:] = W @ k; SumY[L - 1:] = W.sum(1)
    slope = 100.0 * (L * Sum1 - SumBars * SumY) / Num2
    slope[:L + 1] = 0.0
    trig = sh(slope); trig[:SM.get_start_bars(0, L, 15) + 1] = np.nan
    return slope, trig


# =====================================================================================
# 指标 15：ColorHMA_StDev（15328）和 ColorJFatl_StDev（15334）的标准差点
# =====================================================================================
def stdev_points(line, start, sp=9, k1=1.5):
    """dX = 线 − 前一根线，σ = 最近 sp 个 dX 的总体标准差；dX > k1·σ → 多头点（缓冲 3 或 5），dX < −k1·σ → 空头点（缓冲 2 或 4）。
    （两档 k1=1.5 / k2=2.5 合起来就是 > 1.5σ；源码 NormalizeDouble 到 _Digits+2 位的取整省略。）从 start 起。"""
    dX = line - sh(line)
    sd = pd.Series(dX).rolling(sp).std(ddof=0).to_numpy()
    with np.errstate(invalid="ignore"):
        bull = dX > k1 * sd; bear = dX < -k1 * sd
    bull[:start] = False; bear[:start] = False
    return bull, bear


def ind_hma_stdev(B, n=13, ipc=1):
    """ColorHMA_StDev：HMA = LWMA_√13(2·LWMA_6(价) − LWMA_13(价))，前两级 begin 0、第三级 begin 13；标准差点从 begin0 = 13+3+9 = 25 起。"""
    p = PS(B, ipc); h2 = n // 2; sq = int(np.floor(np.sqrt(n)))
    l1 = SM.lwma(p, h2, begin=0); l2 = SM.lwma(p, n, begin=0)
    hma = SM.lwma(nz(2 * l1 - l2), sq, begin=n)
    bull, bear = stdev_points(hma, n + sq + 9)
    return hma, bull, bear


def ind_jfatl_stdev(B, length=5, phase=-100, ipc=1):
    """ColorJFatl_StDev：FATL（39 抽头）→ JJMA(5, 相位 −100, begin 38)（不取整）；标准差点从 start = 39+30+9 = 78 起。"""
    f = SM.fatl(PS(B, ipc), begin=0)
    j = SM.jjma(f, length, phase, begin=38)
    bull, bear = stdev_points(j, 39 + 30 + 9)
    return j, bull, bear


# =====================================================================================
# 指标 16：DecEMA（13720）
# =====================================================================================
@njit(cache=False)
def _decema(e0, p0, alfa):
    n = len(e0); out = np.full(n, np.nan)
    E = np.full(10, p0)
    for i in range(1, n):
        x = e0[i]
        for k in range(10):
            E[k] = alfa * x + (1 - alfa) * E[k]; x = E[k]
        out[i] = (10 * E[0] - 45 * E[1] + 120 * E[2] - 210 * E[3] + 252 * E[4] - 210 * E[5] + 120 * E[6]
                  - 45 * E[7] + 10 * E[8] - E[9])
    return out


def ind_decema(B, ema_period=3, elength=15, ipc=1):
    """DecEMA：EMA0 = XMA(EMA3, begin 1)；十级级联 EMA（α = 2/(1+15)，各级初值 = 第 0 根价格），从第 1 根起；
    线 = 10E1 − 45E2 + 120E3 − 210E4 + 252E5 − 210E6 + 120E7 − 45E8 + 10E9 − E10。"""
    p = PS(B, ipc)
    e0 = SM.xma(1, p, ema_period, 0, begin=1)
    return _decema(nz(e0), float(p[0]), 2.0 / (1.0 + elength))


# =====================================================================================
# 指标 17：HullTrendOSMA（13793）
# =====================================================================================
def ind_hull_trend_osma(B, L=20, m=3, ph=15, L1=5, m1=4, ph1=100, ipc=1):
    """HullTrendOSMA：hma = 2·LWMA(价, 10) − LWMA(价, 20)（begin 0）；xhma = LWMA(hma, 4, begin 20)；
    osma = hma − xhma；xosma = JJMA(osma, 5, 相位 100, begin 24)（源码再除以 _Point，只是缩放，省略）。缓冲 0 = xosma。"""
    p = PS(B, ipc); sq = int(np.floor(np.sqrt(L)))
    x2 = SM.xma(m, p, L // 2, ph, begin=0); x = SM.xma(m, p, L, ph, begin=0)
    hma = 2 * x2 - x
    b1 = SM.get_start_bars(m, L, ph); b2 = b1 + SM.get_start_bars(m, sq, ph)
    xh = SM.xma(m, nz(hma), sq, ph, begin=b1)
    return SM.xma(m1, nz(hma - xh), L1, ph1, begin=b2)


# =====================================================================================
# 指标 18：ColorZerolagX10MA（13353）
# =====================================================================================
def ind_zerolag_x10ma(B, m=4, lens=(3, 5, 7, 9, 11, 13, 15, 17, 21, 23), fac=0.1, ph=15, sm=0, sl=3, sph=15, ipc=1):
    """ColorZerolagX10MA：十条 XMA(JJMA, 相位 15, begin 0) 各乘 0.1 相加，再 XMA(SMA3, begin 30)。
    源码第 10 条（长度 23）每根调用了两次 XMASeries：JJMA 对象每次调用都前进一步（第 0 根两次都重新初始化），
    等于把输入序列写成 p0, p1, p1, p2, p2, … 并取每根第二次的输出，这里照此计算。"""
    p = PS(B, ipc); n = len(p)
    z = np.zeros(n)
    for L in lens[:-1]:
        z += fac * SM.xma(m, p, L, ph, begin=0)
    pd2 = np.r_[p[:1], np.repeat(p[1:], 2)]
    x10 = SM.xma(m, pd2, lens[-1], ph, begin=0)
    z += fac * np.r_[x10[:1], x10[2::2]]
    b = max(SM.get_start_bars(m, L, ph) for L in lens)
    return SM.xma(sm, z, sl, sph, begin=b)


# =====================================================================================
# 指标 19：i-KlPrice（13736）
# =====================================================================================
def ind_klprice(B, l1=100, l2=20, ph2=100, smooth=20, ipc=1, up=50, dn=-50):
    """i-KlPrice：xma = XMA1(价, SMA)，源码误把长度写成 Length2 → SMA20（begin 0）；xrange = JJMA20(H−L, 相位 100, begin = GetStartBars(SMA,100) = 100)；
    dwband = xma − xrange；xrange 为 0 时按 1；res = 100·(价 − dwband)/(2·xrange) − 50；jres = JJMA(res, 20, 相位 100, begin 130)。
    颜色：>50 → 4，否则 >0 → 3；<−50 → 0，否则 <0 → 1；其余 2。"""
    p = PS(B, ipc)
    xma = SM.xma(0, p, l2, 15, begin=0)
    b1 = SM.get_start_bars(0, l1, 15); b2 = b1 + SM.get_start_bars(4, l2, ph2)
    xr = SM.jjma(B["h"] - B["l"], l2, ph2, begin=b1)
    dw = xma - xr
    xr = np.where(xr == 0, 1.0, xr)
    with np.errstate(invalid="ignore", divide="ignore"):
        res = 100 * (p - dw) / (2 * xr) - 50
    j = SM.jjma(nz(res), smooth, 100, begin=b2)
    col = np.full(len(j), 2.0)
    col = np.where(j > up, 4.0, np.where(j > 0, 3.0, col))
    col = np.where(j < dn, 0.0, np.where(j < 0, 1.0, col))
    col[~np.isfinite(j)] = np.nan
    return col


# =====================================================================================
# 指标 20：ColorBears（14314）
# =====================================================================================
def ind_color_bears(B, ipc=1):
    """ColorBears：bears = 低 − SMA12(价, begin 0)；JJMA(5, 相位 15, begin 12)（源码再除以 _Point，省略）；
    颜色（缓冲 1，从 12+30+1 = 43 起）：比上一根高 → 0，低 → 2，相等 → 1。"""
    x = SM.xma(0, PS(B, ipc), 12, 15, begin=0)
    v = SM.xma(4, nz(B["l"] - x), 5, 15, begin=SM.get_start_bars(0, 12, 15))
    p = sh(v)
    col = np.where(p < v, 0.0, np.where(p > v, 2.0, 1.0))
    col[:43] = np.nan; col[~(np.isfinite(v) & np.isfinite(p))] = np.nan
    return col


# =====================================================================================
# 指标 21：ColorJLaguerre（13358）
# =====================================================================================
@njit(cache=False)
def _laguerre_rsi(p, g):
    """Laguerre RSI：L* 初值 = 第 0 根价格；CU/CD 按 L0..L3 相邻差；CU+CD = 0 时沿用上一根 LRSI（初值 0）。"""
    n = len(p); out = np.zeros(n)
    L0 = p[0]; L1 = p[0]; L2 = p[0]; L3 = p[0]; lrsi = 0.0
    for i in range(n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        L0 = (1 - g) * p[i] + g * L0A
        L1 = -g * L0 + L0A + g * L1A
        L2 = -g * L1 + L1A + g * L2A
        L3 = -g * L2 + L2A + g * L3A
        cu = 0.0; cd = 0.0
        if L0 >= L1: cu = L0 - L1
        else: cd = L1 - L0
        if L1 >= L2: cu += L1 - L2
        else: cd += L2 - L1
        if L2 >= L3: cu += L2 - L3
        else: cd += L3 - L2
        if cu + cd != 0: lrsi = cu / (cu + cd)
        out[i] = lrsi
    return out


@njit(cache=False)
def _point_indicator(v, start, hi, mid, lo):
    """PointIndicator：Level = High(>85)、HighMid(>50)、LowMid(≤50)、Low(<15)。颜色：
    本根 High → 1；本根 Low → 2；本根 HighMid：前一根 High → 2、HighMid → 沿用、LowMid/Low → 1；
    本根 LowMid：前一根 High/HighMid → 2、LowMid → 沿用、Low → 1。从 bar ≥ 32 起（之前颜色 0）。"""
    n = len(v); col = np.zeros(n)
    for i in range(start, n):
        a = v[i]; b = v[i - 1]
        l0 = 0; l1 = 0
        if a > hi: l0 = 1
        elif a > mid: l0 = 2
        if a < lo: l0 = 4
        elif a <= mid: l0 = 3
        if b > hi: l1 = 1
        elif b > mid: l1 = 2
        if b < lo: l1 = 4
        elif b <= mid: l1 = 3
        c = col[i]
        if l0 == 1: c = 1.0
        elif l0 == 2:
            if l1 == 1: c = 2.0
            elif l1 == 2: c = col[i - 1]
            elif l1 == 3 or l1 == 4: c = 1.0
        elif l0 == 3:
            if l1 == 1 or l1 == 2: c = 2.0
            elif l1 == 3: c = col[i - 1]
            elif l1 == 4: c = 1.0
        elif l0 == 4: c = 2.0
        col[i] = c
    return col


def ind_color_jlaguerre(B, gamma=0.7, hi=85, mid=50, lo=15, jlen=3, jph=100, ipc=1):
    """ColorJLaguerre：Laguerre RSI(γ 0.7) → JJMA(3, 相位 100, begin 0) ×100（缓冲 0），颜色缓冲 1 见 _point_indicator（Min_rates_total 31 → bar ≥ 32）。"""
    lr = _laguerre_rsi(PS(B, ipc), gamma)
    j = 100.0 * SM.jjma(lr, jlen, jph, begin=0)
    return _point_indicator(nz(j), 32, float(hi), float(mid), float(lo))


# =====================================================================================
# EA 函数
# =====================================================================================
def X19425(D, c):   # Exp_Stopreversal_Tm（H1；TimeTrade 默认 0:00–23:59 → 服务器 23:59 强平）
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_stopreversal(B, 0.004, 1)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, c, "mt5_19425_Stopreversal_Tm", tf, warm=17, capf=daily_close_capf(D))


def X14260(D, c):   # Exp_ColorXCCXCandle（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_xccx_candle(B)
    bo, bc, so, sc = color2_flags(col, 2.0, 0.0, lambda p: p < 2, lambda p: p > 0)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14260_ColorXCCXCandle", tf, warm=34)


def X13971(D, c):   # Exp_LaguerreFilter（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    lag, fir = ind_laguerre_filter(B, 0.7)
    bo, bc, so, sc = cross_flags(fir, lag, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13971_LaguerreFilter", tf, warm=50)


def X21410(D, c):   # Exp_ColorX2MA_Digit_NN3_MMRec：A H12 / B H6 / C H3 三套，每套多空各一个 magic
    ea = "mt5_21410_ColorX2MA_Digit_NN3"; out = []
    for tf, dig, slp, tpp in (("H12", 2, 300, 1000), ("H6", 2, 200, 600), ("H3", 1, 100, 300)):
        B = tf_bars(D, tf); P = tf_points(D, B, tf)
        col = ind_colorx2ma_digit(B, P, dig)
        bo, bc, so, sc = color2_flags(col, 0.0, 2.0, lambda p: p > 0, lambda p: p < 2)
        out += exp_duplex(D, B, bo, bc, so, sc, P, c, ea, tf, warm=47, slp=slp, tpp=tpp)
    return sorted(out, key=lambda r: (r["s"], r["d"]))


def X15237(D, c):   # Exp_StepMA_NRTR（H1）
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    st, buy, sell = ind_stepma_nrtr(B, P, 10, 1.0)
    bc = sell | (st < 0); sc = buy | (st > 0)
    return exp_net(D, B, buy, bc, sell, sc, P, c, "mt5_15237_StepMA_NRTR", tf, warm=13)


def X14972(D, c):   # Exp_RVI_Histogram（H4，TMode = Cross）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    r, s = rvi_mt5(B, 14)
    bo, bc, so, sc = cross_flags(r, s, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14972_RVI_Histogram", tf, warm=18)


def X14375(D, c):   # Exp_LeManTrendHist（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_lemantrend_hist(B)
    bo, bc, so, sc = slope_flags(v, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14375_LeManTrendHist", tf, warm=69)


def X16122(D, c):   # Exp_wlxBW5Zone（H4，Dir = ON）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_wlx_bw5zone(B)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, c, "mt5_16122_wlxBW5Zone", tf, warm=42)


def X15790(D, c):   # Exp_ColorJFatl_Digit（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_jfatl_digit(B, P, 5, -100, 1, 2)
    bo, bc, so, sc = color2_flags(col, 2.0, 0.0, lambda p: p < 2, lambda p: p > 0)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_15790_ColorJFatl_Digit", tf, warm=74)


def X13943(D, c):   # Exp_TEMA_CUSTOM（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_tema_custom(B)
    bo, bc, so, sc = slope_flags(v, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13943_TEMA_CUSTOM", tf, warm=4)


def X14896(D, c):   # Exp_ForexLine（H8）
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_forexline(B)
    bo, bc, so, sc = color2_flags(col, 0.0, 2.0, lambda p: p > 0, lambda p: p < 2)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14896_ForexLine", tf, warm=44)


def X16649(D, c):   # Exp_XMACandles（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_xma_candles(B)
    bo, bc, so, sc = color2_flags(col, 2.0, 0.0, lambda p: p < 2, lambda p: p > 0)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_16649_XMACandles", tf, warm=4)


def _schaff_trade(D, c, colf, ea, warm):
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = colf(B); p = sh(col)
    with np.errstate(invalid="ignore"):
        up = col > 5; dn = col < 2
        bo = up & (p < 6); so = dn & (p > 1)
    return exp_net(D, B, bo, dn, so, up, P, c, ea, tf, warm=warm)


def X13489(D, c):   # Exp_ColorSchaffWPRTrendCycle（H4）
    return _schaff_trade(D, c, ind_schaff_wpr, "mt5_13489_ColorSchaffWPRTrendCycle", 166)


def X13879(D, c):   # Exp_ColorSchaffJCCXTrendCycle（H4）
    return _schaff_trade(D, c, ind_schaff_jccx, "mt5_13879_ColorSchaffJCCXTrendCycle", 48)


def X13796(D, c):   # Exp_ColorZerolagHLR（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    f, s = ind_zerolag_hlr(B)
    bo, bc, so, sc = cross_flags(f, s, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13796_ColorZerolagHLR", tf, warm=273)


def X13875(D, c):   # Exp_ColorZerolagJCCX（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    f, s = ind_zerolag_jccx(B)
    bo, bc, so, sc = cross_flags(f, s, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13875_ColorZerolagJCCX", tf, warm=102)


def X14009(D, c):   # Exp_LinearRegSlope_V1（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    sl, tg = ind_linreg_slope(B, 12, 1)
    bo, bc, so, sc = cross_flags(sl, tg, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14009_LinearRegSlope_V1", tf, warm=24)


def X15328(D, c):   # Exp_ColorHMA_StDev（H4）：开仓 POINT（标准差点），平仓 DIRECT（HMA 方向）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    hma, bull, bear = ind_hma_stdev(B, 13, 1); ph = sh(hma)
    with np.errstate(invalid="ignore"):
        return exp_net(D, B, bull, ph > hma, bear, ph < hma, P, c, "mt5_15328_ColorHMA_StDev", tf, warm=29)


def X15334(D, c):   # Exp_ColorJFatl_StDev（H4）：开仓 POINT，平仓 DIRECT
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    j, bull, bear = ind_jfatl_stdev(B); pj = sh(j)
    with np.errstate(invalid="ignore"):
        return exp_net(D, B, bull, pj > j, bear, pj < j, P, c, "mt5_15334_ColorJFatl_StDev", tf, warm=82)


def X13720(D, c):   # Exp_DecEMA（H8）
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_decema(B)
    bo, bc, so, sc = slope_flags(v, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13720_DecEMA", tf, warm=6)


def X13793(D, c):   # Exp_HullTrendOSMA（H8）
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_hull_trend_osma(B)
    bo, bc, so, sc = slope_flags(v, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13793_HullTrendOSMA", tf, warm=59)


def X13353(D, c):   # Exp_ColorZerolagX10MA（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_zerolag_x10ma(B)
    bo, bc, so, sc = slope_flags(v, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13353_ColorZerolagX10MA", tf, warm=37)


def X13736(D, c):   # Exp_i-KlPrice（H1）
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_klprice(B); p = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 4) & (p < 4); so = (col == 0) & (p > 0)
        sc = col > 2; bc = col < 2
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13736_i-KlPrice", tf, warm=163)


def X14314(D, c):   # Exp_ColorBears（H12）
    tf = "H12"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_bears(B)
    bo, bc, so, sc = color2_flags(col, 0.0, 2.0, lambda p: p == 2, lambda p: p == 0)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_14314_ColorBears", tf, warm=45)


def X13358(D, c):   # Exp_ColorJLaguerre（H1）
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_jlaguerre(B); p = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (p == 2) & (col == 1); so = (p == 1) & (col == 2)
        sc = bo | (col == 1); bc = so | (col == 2)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_13358_ColorJLaguerre", tf, warm=35)


FUNCS = [X19425, X14260, X13971, X21410, X15237, X14972, X14375, X16122, X15790, X13943, X14896, X16649,
         X13489, X13796, X14009, X15328, X13720, X13793, X13353, X13736, X13875, X14314, X15334, X13879, X13358]
