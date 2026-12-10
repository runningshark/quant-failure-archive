# -*- coding: utf-8 -*-
"""第 33 批：list_33.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_33.md，25 个的去留见 triage_33.json。
本批的自定义指标全部翻在这里（ind_* 函数）；Kositsin 平滑库用 smooth.py（SM.xma / SM.stddev），不自己重写。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑用 SM.xxx 调
from eng import *
import smooth as SM
import numpy as np
import pandas as pd
from numba import njit


# ---------------- 小工具 ----------------
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def no_stops(j, d, e): return 0.0, 0.0, 0.0


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()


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


TFMS = {"M15": 15 * MIN, "H1": H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H, "H12": 12 * H}


def tf_bars(D, tf):
    """H4 照统一做法 bars(D, 4H)；H6/H8/H12（MT5 按服务器零点对齐）用 bars(D, k·H, SRV)。"""
    if tf in ("H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）在周期 tf 上的价格：M15/H1/H4 = ATR14/PTS；H6/H8/H12 没有 PTS，
    用收盘时刻之前最后一根已收盘 H4 的 ATR14/25。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    B4 = bars(D, 4 * H); P4 = atr(B4, 14) / PTS["H4"]
    idx = np.searchsorted(B4["t"] + 4 * H, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, P4[np.clip(idx, 0, None)], np.nan)


def exp_net(D, B, bo, bc, so, sc, P, slp, tpp, c, ea, tf, warm):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    n = len(B["c"])
    ent = np.where(bo, 1, np.where(so, -1, 0)); ent[:warm] = 0
    return run_book2(D, B, ent, np.asarray(bc, bool), np.asarray(sc, bool), stopsP(P, slp, tpp, 0), 0, c, ea, tf)


def exp_duplex(D, B, bo, bc, so, sc, P, slp, tpp, c, ea, tf, warm):
    """Duplex / 按 magic 分开的两套：多单和空单各自独立（对冲账户，可以同时一多一空）。"""
    n = len(B["c"]); z = np.zeros(n, bool)
    eL = np.where(bo, 1, 0); eL[:warm] = 0
    eS = np.where(so, -1, 0); eS[:warm] = 0
    st = stopsP(P, slp, tpp, 0)
    return (run_book2(D, B, eL, np.asarray(bc, bool), z, st, 0, c, ea, tf) +
            run_book2(D, B, eS, z, np.asarray(sc, bool), st, 0, c, ea, tf))


def prev(x, k=1):
    """x 的前 k 根（第 j 根位置放 x[j−k]）；布尔/整数数组前面补默认值。"""
    x = np.asarray(x)
    if x.dtype == bool:
        return np.r_[np.zeros(k, bool), x[:-k]]
    return sh(x.astype(float), k)


# =====================================================================================
# 指标：MT4 / MT5 自带指标的口径（源码里调用的）
# =====================================================================================
def cci_close(x, n):
    """MT5 iCCI（单一价格序列，这里 PRICE_CLOSE）：(x − SMA_n)/(0.015 × 平均绝对偏差)。偏差为 0 时记 0。"""
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if len(x) < n: return out
    W = np.lib.stride_tricks.sliding_window_view(x, n)
    m = W.mean(1); md = np.abs(W - m[:, None]).mean(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(md != 0, (x[n - 1:] - m) / (0.015 * md), 0.0)
    out[n - 1:] = v
    return out


def ao_ind(B):
    md = (B["h"] + B["l"]) / 2
    return sma(md, 5) - sma(md, 34)


def wpr_mt5(B, n):
    """MT5 iWPR / WPR Custom：−100·(HH−C)/(HH−LL)，HH/LL 含当根共 n 根；HH==LL 时沿用上一根。"""
    hh = rmax(B["h"], n); ll = rmin(B["l"], n)
    with np.errstate(invalid="ignore", divide="ignore"):
        w = np.where(hh != ll, -(hh - B["c"]) * 100 / (hh - ll), np.nan)
    w = pd.Series(w).ffill().to_numpy().copy()
    w[:n - 1] = np.nan
    return w


# =====================================================================================
# 8460：LabTrend1_v2.1（MT4）、Fisher_Yur4ik
# =====================================================================================
@njit(cache=False)
def _labtrend_k(h, l, c, risk, length):
    n = len(c); trend = np.zeros(n); up = np.zeros(n, np.bool_); dn = np.zeros(n, np.bool_)
    tp = 1e300                                     # trend 缓冲初值 = EMPTY_VALUE（正数）
    for i in range(n):
        if i < length - 1:
            trend[i] = tp; continue
        smax = h[i]; smin = l[i]
        for k in range(1, length):
            if h[i - k] > smax: smax = h[i - k]
            if l[i - k] < smin: smin = l[i - k]
        bsmax = smax - (smax - smin) * (33.0 - risk) / 100.0
        bsmin = smin + (smax - smin) * (33.0 - risk) / 100.0
        t = tp
        if tp < 0 and c[i] > bsmax: t = 1.0
        if tp > 0 and c[i] < bsmin: t = -1.0
        if t > 0 and tp < 0: up[i] = True
        if t < 0 and tp > 0: dn[i] = True
        trend[i] = t; tp = t
    return trend, up, dn


def ind_labtrend(B, risk=3.0, length=9):
    """LabTrend1_v2.1：9 根最高/最低通道收窄 (33−Risk)% 后的上下沿；收盘破上沿转多（画 UpTrendSignal 箭头）、破下沿转空。
    trend 缓冲初值 EMPTY_VALUE（正），所以第一次只能先转空。返回 trend、上翻箭头、下翻箭头（布尔）。"""
    return _labtrend_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), float(risk), int(length))


def ind_fisher_yur4ik(B, period=10):
    """Fisher_Yur4ik：源码的递推是从新往旧算（i=0 最新），所以每次只重算 i=0、1：
    第 0 根 = 不带递推的纯值 F0；第 1 根 = 用第 0 根的 Value 递推出的 G。返回 F0[i] 和 G[i]（G[i] 用的是 i+1 的纯值）。
    EA 在第 j 根读 Fx_0n=F0[j]、Fx_1n=G[j−1]（用 j 递推）、Fx_2n=G[j−2]（在 j−1 时写下后不再变）。"""
    hh = rmax(B["h"], period); ll = rmin(B["l"], period); pr = (B["h"] + B["l"]) / 2
    with np.errstate(invalid="ignore", divide="ignore"):
        nm = (pr - ll) / (hh - ll)
        v0 = np.clip(0.33 * 2 * (nm - 0.5), -0.999, 0.999)
        F0 = 0.5 * np.log((1 + v0) / (1 - v0))
        v0n = np.r_[v0[1:], np.nan]; F0n = np.r_[F0[1:], np.nan]
        w = np.clip(0.33 * 2 * (nm - 0.5) + 0.67 * v0n, -0.999, 0.999)
        G = 0.5 * np.log((1 + w) / (1 - w)) + 0.5 * F0n
    return F0, G


# =====================================================================================
# Exp_ 系列指标
# =====================================================================================
def ind_stochastic_diff(B, K=5, Dp=3, S=3, xmeth=7, xlen=13, xphase=15):
    """StochasticDiff：XMA(MAIN − SIGNAL)，默认 T3(13, 曲率 15)；begin = K+D+S = 11（源码 maxbar 换成正序下标）。"""
    m, s = stoch(B, K, Dp, S)
    return SM.xma(xmeth, m - s, xlen, xphase, begin=K + Dp + S)


def ind_colormarsi(B):
    """ColorMaRsi-Trigger：res = sign(EMA5 − EMA10) + sign(RSI3(加权价) − RSI13(中价))，夹到 ±1。返回 ExtMapBuffer（缓冲 1）。"""
    C = B["c"]
    ma1 = ema(C, 5); ma2 = ema(C, 10)
    r1 = rsi(price(B, 6), 3); r2 = rsi(price(B, 4), 13)
    with np.errstate(invalid="ignore"):
        res = np.where(ma1 > ma2, 1, 0) + np.where(ma1 < ma2, -1, 0) + np.where(r1 > r2, 1, 0) + np.where(r1 < r2, -1, 0)
    res = np.clip(res, -1, 1).astype(float)
    res[:15] = np.nan
    return res


def ind_candlesticks_bw(B):
    """CandlesticksBW 颜色缓冲：AO、AC 都 ≥ 前一根 → 0（阳）/1（阴）；都 ≤ → 5（阴）/4（阳）；否则 2（阳）/3（阴）。"""
    ao = ao_ind(B); ac = ao - sma(ao, 5); O, C = B["o"], B["c"]
    with np.errstate(invalid="ignore"):
        up = (ao >= sh(ao)) & (ac >= sh(ac)); dn = (ao <= sh(ao)) & (ac <= sh(ac))
        col = np.where(up, np.where(O <= C, 0, 1), np.where(dn, np.where(O >= C, 5, 4), np.where(O <= C, 2, 3))).astype(float)
    col[:40] = np.nan
    return col


def ind_slow_stoch(B, K=5, Dp=3, S=3, xmeth=4, xlen=5, xphase=15):
    """Slow-Stoch：主线、信号线各自 XMA（默认 JJMA(5, 相位 15)），begin = K+D+S = 11。"""
    m, s = stoch(B, K, Dp, S); b = K + Dp + S
    return SM.xma(xmeth, m, xlen, xphase, begin=b), SM.xma(xmeth, s, xlen, xphase, begin=b)


def ind_pinbars(B, P, min_size_pt=1.0, max_body=0.33, rel_prev=0.33, ratio=2.0):
    """iPinBars：第 j 根是针形柱（在 j+1 开盘画箭头）。看涨（BufferArrowUP）：低点低于前两根、实体中点 ≤ 前一根低点+33% 前根振幅、
    上影×2 ≤ 下影；看跌对称。共同条件：振幅 ≥ MinCandleSizePT 点、实体 ≤ 33% 振幅、实体在前一根高低点之内。"""
    O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    ub = np.maximum(O, C); db = np.minimum(O, C); size = Hh - L; body = np.abs(O - C)
    H2, L2, H3, L3 = sh(Hh), sh(L), sh(Hh, 2), sh(L, 2)
    ps = (H2 - L2) * rel_prev; mid = (ub + db) * 0.5
    with np.errstate(invalid="ignore"):
        base = (size >= min_size_pt * P) & (body <= size * max_body) & (ub <= H2) & (db >= L2)
        dn = base & (Hh > H2) & (Hh >= H3) & (mid >= H2 - ps) & ((db - L) * ratio <= Hh - ub)
        up = base & (L < L2) & (L <= L3) & (mid <= L2 + ps) & ((Hh - ub) * ratio <= db - L)
    return up, dn


def ind_ppo_cloud(B):
    """PPO_Cloud：ppo = (EMA12 − EMA26)/EMA26（XMA EMA，begin 0），信号 = XMA EMA9(ppo)，begin = 0。"""
    pr = SM.price_series(1, B["o"], B["h"], B["l"], B["c"])
    f = SM.xma(1, pr, 12, 15, begin=0); s = SM.xma(1, pr, 26, 15, begin=0)
    s = np.where(s == 0, 1.0, s)
    ppo = (f - s) / s
    return ppo, SM.xma(1, ppo, 9, 15, begin=0)


def ind_tz_pivots(B, P, start_h=0, offset_pts=10.0):
    """TimeZonePivotsOpenSystem 颜色缓冲：每个服务器日 start_h 点那根 K 线的开盘价 ± Offset 点；
    收盘 > 上沿 → 0（阳）/1（阴）；收盘 < 下沿 → 4（阴）/3（阳）；否则 2。点数用锚点前一根已收盘 K 线的 P。"""
    t = B["t"]; srv = t + SRV; hour = (srv // H) % 24; day = srv // DAY
    n = len(t); col = np.full(n, 2.0); last_day = -1; lo = np.nan; dd = np.nan
    O, C = B["o"], B["c"]
    for i in range(n):
        if day[i] != last_day and hour[i] == start_h:
            last_day = day[i]; lo = O[i]; dd = offset_pts * (P[i - 1] if i > 0 else np.nan)
        if last_day >= 0 and np.isfinite(dd):
            up = lo + dd; dn = lo - dd
            if C[i] > up: col[i] = 0.0 if C[i] >= O[i] else 1.0
            if C[i] < dn: col[i] = 4.0 if C[i] <= O[i] else 3.0
    return col


def ind_vortex(B, n=14):
    """VortexIndicator：VI+ = Σ|H − L前| / Σ TR，VI− = Σ|L − H前| / Σ TR（各 n 根，TR = ATR(1)）。缓冲 0 = VI−，缓冲 1 = VI+。"""
    Hh, L = B["h"], B["l"]
    up = np.abs(Hh - sh(L)); dn = np.abs(L - sh(Hh)); trr = tr(B)
    su = pd.Series(up).rolling(n).sum().to_numpy(); sd = pd.Series(dn).rolling(n).sum().to_numpy()
    st = pd.Series(trr).rolling(n).sum().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(st > 0, su / st, np.nan), np.where(st > 0, sd / st, np.nan)


def ind_cai_channel(B, Pb, xmeth=0, xlen=12, xphase=15, dev_pts=100.0, digit_pts=10.0, shift=2):
    """i-CAiChannel_System_Digit：xma = SMA12(收盘)（begin 1），stdev = sqrt(Σ(x−xma)²/12)；
    CAi 线 line = line_prev + k·(xma − line_prev)，k = 1 − σ²/(line_prev−xma)²（(line_prev−xma)² < σ² 或 =0 时 k=0）；前 14 根 line = xma。
    上沿 = ceil((line + Dev)/格)·格，下沿 = floor((line − Dev)/格)·格（Dev 1000 点 → 100 个 4 位点，格 = 10^Digit 点 → 10 个 4 位点）。
    颜色：收盘 > 2 根前的上沿 → 4（阳）/3（阴）；收盘 < 2 根前的下沿 → 0（阴）/1（阳）；否则 2。"""
    C = B["c"].astype(float); O = B["o"]; n = len(C)
    pr = SM.price_series(1, B["o"], B["h"], B["l"], B["c"])
    xm = SM.xma(xmeth, pr, xlen, xphase, begin=1)
    sd = SM.stddev(pr, xm, xlen, 1.0, begin=1)
    mrt = SM.get_start_bars(xmeth, xlen, xphase) + shift
    line = np.full(n, np.nan); lp = np.nan
    for b in range(1, n):
        x = xm[b]
        if b <= mrt: lp = x
        pdx = (lp - x) ** 2; ps = sd[b] ** 2
        k = 0.0 if (not np.isfinite(pdx) or not np.isfinite(ps) or pdx < ps or pdx == 0) else 1.0 - ps / pdx
        ln = lp + k * (x - lp)
        line[b] = ln; lp = ln
    g = digit_pts * Pb
    with np.errstate(invalid="ignore", divide="ignore"):
        upv = np.ceil((line + dev_pts * Pb) / g) * g
        dnv = np.floor((line - dev_pts * Pb) / g) * g
        u2 = sh(upv, shift); d2 = sh(dnv, shift)
        col = np.full(n, 2.0)
        col = np.where(C > u2, np.where(O <= C, 4.0, 3.0), col)
        col = np.where(C < d2, np.where(O > C, 0.0, 1.0), col)
    col[:mrt + 1] = np.nan
    return col


def ind_ftma_candle(B, ftma=10):
    """FineTuningMACandle（默认 rank=2、shift1..3=1 → 权重全相等 = SMA10）：FT 收盘 = SMA10(收盘)；
    Gap 比较 |open−close| ≤ 10 写的是价格差不是点数，按外汇字面恒成立 → FT 开盘 = 上一根 FT 收盘。
    颜色：FT 开 < FT 收 → 2；> → 0；= → 1。"""
    fc = sma(B["c"], ftma); fo = sh(fc)
    with np.errstate(invalid="ignore"):
        col = np.where(fo < fc, 2.0, np.where(fo > fc, 0.0, 1.0))
    col[:ftma + 1] = np.nan
    return col


def ind_wiseman2(B):
    """wlxBWWiseMan-2：AO[j−4]>0、AO[j−3]>0、AO[j−4]<AO[j−3]、AO[j−3]>AO[j−2]>AO[j−1]>AO[j] → 买箭头；
    AO 两根 <0、先降后连升三根 → 卖箭头（源码就是这样，买箭头出现在 AO 正值区连跌时）。"""
    a = ao_ind(B); a1, a2, a3, a4 = sh(a), sh(a, 2), sh(a, 3), sh(a, 4)
    with np.errstate(invalid="ignore"):
        buy = (a4 > 0) & (a3 > 0) & (a4 < a3) & (a3 > a2) & (a2 > a1) & (a1 > a)
        sell = (a4 < 0) & (a3 < 0) & (a4 > a3) & (a3 < a2) & (a2 < a1) & (a1 < a)
    return buy, sell


@njit(cache=False)
def _omni_k(Hh, L, C, MA, ATR, kv, mr, start):
    n = len(C); TU = np.zeros(n); TD = np.zeros(n); SU = np.zeros(n); SD = np.zeros(n)
    tp = 0; sminp = C[start]; smaxp = C[start]
    for b in range(start, n):
        smax = MA[b] + kv * ATR[b]; smin = MA[b] - kv * ATR[b]
        t = tp
        if Hh[b] > smaxp: t = 1
        if L[b] < sminp: t = -1
        if t > 0:
            if smin < sminp: smin = sminp
            TU[b] = smin - (mr - 1) * ATR[b]
            if b > 0 and TU[b] < TU[b - 1] and TU[b - 1] != 0: TU[b] = TU[b - 1]
        if t < 0:
            if smax > smaxp: smax = smaxp
            TD[b] = smax + (mr - 1) * ATR[b]
            if b > 0 and TD[b] > TD[b - 1] and TD[b - 1] != 0: TD[b] = TD[b - 1]
        if tp <= 0 and t > 0: SU[b] = TU[b]
        if tp >= 0 and t < 0: SD[b] = TD[b]
        tp = t; sminp = smin; smaxp = smax
    return TU, TD, SU, SD


def ind_omni_trend(B, ma_len=13, atr_len=11, kv=1.3, money_risk=0.15):
    """Omni_Trend：EMA13(收盘) ± 1.3·ATR11 通道；最高破上一根上沿 → 趋势转多，最低破下沿 → 转空；
    多头时线 = max(下沿, 前下沿) + 0.85·ATR 且只升不降（空头对称）。转向那根给 SignUp/SignDown。"""
    MA = ema(B["c"], ma_len); A = atr(B, atr_len)
    start = max(atr_len, ma_len)
    return _omni_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), MA, A, kv, money_risk, start)


def ind_waddah(B):
    """Waddah_Attar_Trend：(T3(12) − T3(26))·JJMA(9)（T3 曲率 100、JJMA 相位 100，都 begin 0；源码各除以 _Point，只是常数缩放）。
    颜色：≥ 前一根 → 0，否则 1。"""
    pr = B["c"].astype(float)
    f = SM.xma(7, pr, 12, 100, begin=0); s = SM.xma(7, pr, 26, 100, begin=0); jm = SM.xma(4, pr, 9, 100, begin=0)
    ind = (f - s) * jm
    with np.errstate(invalid="ignore"):
        col = np.where(ind >= sh(ind), 0.0, 1.0)
    col[~np.isfinite(ind) | ~np.isfinite(sh(ind))] = np.nan
    return col


def ind_ssl(B, xlen=12):
    """SSL（本版）：收盘 < SMA12(最低) → 颜色 1，否则 0（上沿 SMA12(最高) 只用于画线，不影响颜色）。"""
    dn = SM.xma(0, B["l"].astype(float), xlen, 15, begin=0)
    with np.errstate(invalid="ignore"):
        col = np.where(B["c"] < dn, 1.0, 0.0)
    col[~np.isfinite(dn)] = np.nan
    return col


def ind_wpr_slowdown(B, n=12, lmax=-20.0, lmin=-80.0):
    """WPR_Slowdown：WPR ≥ −20 且 |WPR − 前一根| < 1 → 买箭头；WPR ≤ −80 且变化 < 1 → 卖箭头。"""
    w = wpr_mt5(B, n)
    with np.errstate(invalid="ignore"):
        slow = np.abs(sh(w) - w) < 1
        return (w >= lmax) & slow, (w <= lmin) & slow


@njit(cache=False)
def _braintrend2_k(Hh, L, O, C, per):
    n = len(C); col = np.full(n, np.nan)
    vals = np.zeros(per); glava = 0
    emax = 0.0; river = False                     # 首次计算时被未初始化的 glava_/Emaxtra_/river_（0/0/false）覆盖，照源码
    for b in range(1, n):
        trv = Hh[b] - L[b]
        if abs(Hh[b] - C[b - 1]) > trv: trv = abs(Hh[b] - C[b - 1])
        if abs(L[b] - C[b - 1]) > trv: trv = abs(L[b] - C[b - 1])
        vals[glava] = trv
        a = 0.0; w = float(per); cur = glava
        for J in range(per):
            a += vals[cur] * w; w -= 1.0; cur -= 1
            if cur == -1: cur = per - 1
        a = 2.0 * a / (7.0 * 8.0)
        glava += 1
        if glava == per: glava = 0
        wid = 0.7 * a
        if river and L[b] < emax - wid:
            river = False; emax = Hh[b]
        if (not river) and Hh[b] > emax + wid:
            river = True; emax = L[b]
        if river and L[b] > emax: emax = L[b]
        if (not river) and Hh[b] < emax: emax = Hh[b]
        if river:
            col[b] = 0.0 if O[b] <= C[b] else 1.0
        else:
            col[b] = 4.0 if O[b] >= C[b] else 3.0
    return col


def ind_braintrend2(B, per=7):
    """BrainTrend2_V2：ATR = LWMA7(TR)（2Σ/(7·8)），宽度 0.7·ATR；river（多/空）状态机。颜色：多 0/1，空 3/4。点差按 0。"""
    c = _braintrend2_k(B["h"].astype(float), B["l"].astype(float), B["o"].astype(float), B["c"].astype(float), int(per))
    c[:per + 2] = np.nan
    return c


def ind_nolag_lwma(B, n=7):
    """AbsolutelyNoLagLwma：LWMA7(LWMA7(收盘))。颜色：比前一根高 → 2，低 → 0，相等 → 1。"""
    x = lwma(lwma(B["c"].astype(float), n), n)
    with np.errstate(invalid="ignore"):
        col = np.where(sh(x) < x, 2.0, np.where(sh(x) > x, 0.0, 1.0))
    col[:2 * n + 1] = np.nan
    return col


def ind_elder(B, ma_p=13, fast=12, slow=26, sig=9):
    """ElderImpulseSystem 颜色：dma = EMA13 差分，d0/d1 = MACD 柱（主线 − SMA 信号线）本根/前根。
    dma>0 且 d0>d1 且 d0>0 → 2；dma<0 且 d0<d1 且 d0<0 → 1；(MA≤前 且 d0>0) 或 (dma≤0 且 d0>d1) 或 (dma≥0 且 d0<0) 或 (dma≥0 且 d0<d1) → 0（覆盖前两条）。都不满足按 0。"""
    MA = ema(B["c"], ma_p); m, s = macd(B["c"], fast, slow, sig)
    dma = MA - sh(MA); d0 = m - s; d1 = sh(d0)
    with np.errstate(invalid="ignore"):
        col = np.zeros(len(MA))
        col = np.where((dma > 0) & (d0 > d1) & (d0 > 0), 2.0, col)
        col = np.where((dma < 0) & (d0 < d1) & (d0 < 0), 1.0, col)
        z = ((dma <= 0) & (d0 > 0)) | ((dma <= 0) & (d0 > d1)) | ((dma >= 0) & (d0 < 0)) | ((dma >= 0) & (d0 < d1))
        col = np.where(z, 0.0, col)
    col[:40] = np.nan
    return col


# =====================================================================================
# 16764：Heiken ashi smoothed oscillator（mladen）、pivot-2（按 EA 在新 K 线第一笔读到的实际值）
# =====================================================================================
@njit(cache=False)
def _lwma_partial(x, per):
    n = len(x); out = np.empty(n)
    for r in range(n):
        sw = float(per); s = per * x[r]
        for k in range(1, per):
            if r - k < 0: break
            w = per - k; sw += w; s += w * x[r - k]
        out[r] = s / sw
    return out


@njit(cache=False)
def _ha_osc_k(O, Hh, L, C, pre, pos):
    n = len(C)
    mo = _lwma_partial(O, pre); mc = _lwma_partial(C, pre); ml = _lwma_partial(L, pre); mh = _lwma_partial(Hh, pre)
    hao = np.empty(n); hac = np.empty(n); mid = np.empty(n)
    for i in range(n):
        ho = (hao[i - 1] + hac[i - 1]) / 2.0 if i > 0 else (O[i] + C[i]) / 2.0
        hc = (mo[i] + mh[i] + ml[i] + mc[i]) / 4.0
        hao[i] = ho; hac[i] = hc; mid[i] = (ho + hc) / 2.0
    w4 = _lwma_partial(mid, pos)
    val = np.zeros(n)
    for i in range(1, n): val[i] = w4[i] - w4[i - 1]
    return val


def ind_ha_smoothed_osc(B, pre=7, pos=7):
    """Heiken ashi smoothed oscillator：开高低收各做 LWMA7（不足 7 根按已有根数加权）→ HA 开收 → (HA开+HA收)/2 再 LWMA7 → val = 差分。
    缓冲 1 = valc（val<0 为 1，否则 0），缓冲 2 = lin = val。"""
    return _ha_osc_k(B["o"].astype(float), B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), pre, pos)


def ind_pivot2_live(B):
    """pivot-2 的 Pivot（缓冲 3）在第 n 根 K 线第一笔报价时的值（EA 每根新 K 线开盘读 shift 0）。
    指标每个 tick 从当天第一根（ds）重算、而 LastHigh/LastLow 是静态变量：
      n == ds（当天第一根）：P = (昨日最高 + 昨日最低 + 昨日最后一根收盘)/3（正常的日枢轴）；
      n > ds：P = (max(O_ds, H_{ds−1}, H_ds..H_{n−2}) + min(O_ds, L_{ds−1}, L_ds..L_{n−2}) + C_{ds−1})/3（源码静态变量没复位造成的）。
    服务器日（UTC+2）。返回长度 n 的数组，第 n 根位置 = 第 n 根开盘时读到的值。"""
    t = B["t"]; O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]; n = len(t)
    day = (t + SRV) // DAY
    out = np.full(n, np.nan)
    ds = -1; pds = -1; yh = np.nan; yl = np.nan
    runH = np.nan; runL = np.nan                 # 当天 ds..n−2 的最高/最低
    for i in range(n):
        if i == 0 or day[i] != day[i - 1]:
            if ds >= 0:
                yh = max(O[ds], np.max(Hh[ds:i])); yl = min(O[ds], np.min(L[ds:i]))
                out[i] = (yh + yl + C[i - 1]) / 3.0
            pds = ds; ds = i; runH = np.nan; runL = np.nan
            continue
        if ds <= 0 or pds < 0: continue
        if i - 2 >= ds:
            hv = Hh[i - 2]; lv = L[i - 2]
            runH = hv if not np.isfinite(runH) else max(runH, hv)
            runL = lv if not np.isfinite(runL) else min(runL, lv)
        mh = max(O[ds], Hh[ds - 1]); ml = min(O[ds], L[ds - 1])
        if np.isfinite(runH): mh = max(mh, runH); ml = min(ml, runL)
        out[i] = (mh + ml + C[ds - 1]) / 3.0
    return out


# =====================================================================================
# 各 EA
# =====================================================================================
@njit(cache=False)
def _sim_trail0(o, h, l, s, cap, d, sl, tp, trail):
    """开仓起就跟踪：止损 = max(止损, 最高 − trail)（多），每分钟先判止损止盈再挪。返回 (出场分钟, 价, 原因)。"""
    for m in range(s, cap):
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if h[m] - trail > sl: sl = h[m] - trail
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if l[m] + trail < sl: sl = l[m] + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X8460(D, c):
    """Laptrend_1（mt4 8460）：在 M15 上逐根判断（源码逐 tick 用 shift 0）。H1、M15 LabTrend 方向 + M15 Fisher_Yur4ik 穿 0 + M15 ADX；
    止损 100、止盈 40、开仓即 100 点跟踪止损；ADX/±DI 三者相差都 < 7 时全部平仓。"""
    B = bars(D, 15 * MIN); B1 = bars(D, H); P = atr(B, 14) / PTS["M15"]; n = len(B["c"])
    tr15, up15, dn15 = ind_labtrend(B); tr1, up1, dn1 = ind_labtrend(B1)
    F0, G = ind_fisher_yur4ik(B, 10)
    fx0 = (F0 + sh(G)) / 2; fx1 = (sh(G) + sh(G, 2)) / 2           # sglag2(Fx_0n,Fx_1n)、sglag2(Fx_1n,Fx_2n)
    ad, pdi, mdi = adx(B, 14)
    # 每根 M15 收盘时最后一根已收盘 H1
    h1 = np.searchsorted(B1["t"] + H, B["t"] + 15 * MIN, "right") - 1

    def lastidx(flag):
        idx = np.where(flag, np.arange(len(flag)), -1)
        return np.maximum.accumulate(idx)
    lu15, ld15 = lastidx(up15), lastidx(dn15); lu1, ld1 = lastidx(up1), lastidx(dn1)
    BIG = 3000
    ent = np.zeros(n, int); exl = np.zeros(n, bool); exs = np.zeros(n, bool)
    FUp = FD = FclUp = FclD = False; SHUp = SHD = SMUp = SMD = False
    for j in range(60, n):
        a0, a1 = fx0[j], fx1[j]
        if np.isfinite(a0) and np.isfinite(a1):
            if a1 < 0 and a0 > 0: FUp, FD = True, False
            if a1 > 0 and a0 < 0: FD, FUp = True, False
            if a1 > 0.25 and a0 < 0.25: FclUp, FclD = True, False
            if a1 < -0.25 and a0 > -0.25: FclD, FclUp = True, False
        if not (np.isfinite(ad[j]) and np.isfinite(ad[j - 1])): continue
        if abs(pdi[j] - mdi[j]) < 7 and abs(ad[j] - pdi[j]) < 7 and abs(ad[j] - mdi[j]) < 7:
            FUp = FD = FclUp = FclD = False
            exl[j] = True; exs[j] = True
            continue
        k = h1[j]
        if k < 0: continue
        di = (k - lu1[k]) if (lu1[k] >= 0 and k - lu1[k] < BIG) else BIG
        dk = (k - ld1[k]) if (ld1[k] >= 0 and k - ld1[k] < BIG) else BIG
        if di < dk: SHUp, SHD = True, False
        if di > dk: SHD, SHUp = True, False
        do = (j - lu15[j]) if (lu15[j] >= 0 and j - lu15[j] < BIG) else BIG
        dm = (j - ld15[j]) if (ld15[j] >= 0 and j - ld15[j] < BIG) else BIG
        if do < dm: SMUp, SMD = True, False
        if do > dm: SMD, SMUp = True, False
        rising = ad[j] > ad[j - 1]
        if SHUp and SMUp and FUp and pdi[j] > mdi[j] and rising:
            ent[j] = 1; exs[j] = True
        elif SHD and SMD and FD and pdi[j] < mdi[j] and rising:
            ent[j] = -1; exl[j] = True
        elif SMD or FD or FclUp:
            exl[j] = True
        elif SMUp or FUp or FclD:
            exs[j] = True
    # 逐笔：开仓即跟踪的 100 点移动止损（sim 的 mode 1 要浮盈超过 trail 才动，这里自己写）
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nn = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs); ea = "mt4_8460_Laptrend"
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= n: break
        s = first[j + 1]
        if s < free_at or not np.isfinite(P[j]): continue
        d = int(ent[j]); arr = il if d > 0 else isx; kk = np.searchsorted(arr, j + 1)
        cap = first[arr[kk] + 1] if (kk < len(arr) and arr[kk] + 1 < n) else nn
        cap = min(cap, s + MAXHOLD_MIN, nn)
        if cap <= s: continue
        e = o[s]; sl = e - d * 100 * P[j]; tp = e + d * 40 * P[j]
        m, px, why = _sim_trail0(o, h, l, s, cap, d, sl, tp, 100 * P[j])
        out.append(rec(D, ea, c, "M15", s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


def candle_patterns(B, ma_period, v="A"):
    """照抄 out_28/funcs_28.py 的向导形态库（这里只用到约会线 bull_ml / bear_ml，A 版 ACandlePatterns.mqh）。"""
    O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    body = np.abs(O - C); ab1 = sma(body, ma_period)
    o1, c1 = O, C; o2, c2 = sh(O), sh(C)
    with np.errstate(invalid="ignore"):
        P = {}
        P["bear_ml"] = (c2 - o2 > ab1) & (o1 - c1 > ab1) & (np.abs(c1 - c2) < 0.1 * ab1)
        P["bull_ml"] = (o2 - c2 > ab1) & (c1 - o1 > ab1) & (np.abs(c1 - c2) < 0.1 * ab1)
    return P


def wizard_book(D, B, L, S, thr_open, thr_close, P, slp, tpp, c, ea, warm=60):
    """同 out_28：direction = L − S；≥ 开仓阈值开多、≤ −阈值开空；−direction ≥ 平仓阈值平多、direction ≥ 平仓阈值平空。"""
    dr = (np.asarray(L, float) - np.asarray(S, float))
    ent = np.where(dr >= thr_open, 1, np.where(-dr >= thr_open, -1, 0)); ent[:warm] = 0
    ex = np.where(-dr >= thr_close, 1, np.where(dr >= thr_close, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, slp, tpp, 0), 0, c, ea, "H1")


def X319(D, c):
    """Expert_AML_CCI（mt5 319，H1）：约会线 + CCI(18)；MAPeriod 3；开 40 / 平 20；无止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; pt = candle_patterns(B, 3, "A")
    cc = cci_close(B["c"], 18); c1, c2 = cc, sh(cc)
    with np.errstate(invalid="ignore"):
        L = np.where(pt["bull_ml"] & (c1 < -50), 80, 0)
        L = np.where(((c1 > -80) & (c2 < -80)) | ((c1 < 80) & (c2 > 80)), 40, L)
        S = np.where(pt["bear_ml"] & (c1 > 50), 80, 0)
        S = np.where(((c1 < 80) & (c2 > 80)) | ((c1 < -80) & (c2 > -80)), 40, S)
    return wizard_book(D, B, L, S, 40, 20, P, 0, 0, c, "mt5_319_ML_CCI", warm=40)


def X16255(D, c):
    """Exp_StochasticDiff（H6）：T3 平滑的 (Stoch 主线 − 信号线)。由降转升开多/平空，由升转降开空/平多。"""
    tf = "H6"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_stochastic_diff(B); v1, v2 = sh(v), sh(v, 2)
    with np.errstate(invalid="ignore"):
        upst = v1 < v; dnst = v1 > v
        bo = upst & (v2 >= v1); so = dnst & (v2 <= v1)
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_16255_StochasticDiff", tf, 30)


def X23292(D, c):
    """Exp_ColorMaRsi-Trigger_MMRec_Duplex（H4）：MaRsi-Trigger 由 ≤0 变 >0 开多、<0 平多；由 ≥0 变 <0 开空、>0 平空。多空两套独立。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    m = ind_colormarsi(B); m1 = sh(m)
    with np.errstate(invalid="ignore"):
        bo = (m > 0) & (m1 <= 0); bc = m < 0; so = (m < 0) & (m1 >= 0); sc = m > 0
    return exp_duplex(D, B, bo, bc, so, sc, P, 100, 200, c, "mt5_23292_ColorMaRsiTrigger_Duplex", tf, 25)


def X16081(D, c):
    """Exp_CandlesticksBW（H4）：颜色 <2（AO、AC 同升）且前一根 >1 → 开多；颜色 >3（同降）且前一根 <4 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_candlesticks_bw(B); c1 = sh(col)
    with np.errstate(invalid="ignore"):
        upst = col < 2; dnst = col > 3
        bo = upst & (c1 > 1); so = dnst & (c1 < 4)
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_16081_CandlesticksBW", tf, 45)


def X23141(D, c):
    """Exp_Slow-Stoch_Duplex（H8）：JJMA 平滑的随机指标主线上穿信号线开多、主线 < 信号线平多；空单对称；两套独立。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    m, s = ind_slow_stoch(B); m1, s1 = sh(m), sh(s)
    with np.errstate(invalid="ignore"):
        bo = (m1 <= s1) & (m > s); bc = m < s; so = (m1 >= s1) & (m < s); sc = m > s
    return exp_duplex(D, B, bo, bc, so, sc, P, 100, 200, c, "mt5_23141_SlowStoch_Duplex", tf, 50)


def X63971(D, c):
    """ExpPinBar（H1，对冲账户）：针形柱收盘后下一根开盘进场，每个信号单独开一单（可同时多单、多空并存）；
    止损 = 针形柱影线端 ∓ 60 点，止盈 50 点；没有信号平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    up, dn = ind_pinbars(B, P)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:20] = 0
    Lw, Hh = B["l"], B["h"]

    def st(j, d, e):
        p = P[j]
        sl = (Lw[j] - 60 * p) if d > 0 else (Hh[j] + 60 * p)
        if d > 0 and sl >= e: sl = e - 1e-12           # CorrectStopLoss：止损至少在现价之外
        if d < 0 and sl <= e: sl = e + 1e-12
        return sl, e + d * 50 * p, 0.0
    return run_book(D, B, ent, np.zeros(len(ent), int), st, 0, c, "mt5_63971_ExpPinBar", "H1", overlap=True)


def X16066(D, c):
    """Exp_PPO_Cloud（H4）：PPO 上穿信号线开多（PPO > 信号平空），下穿开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    p, s = ind_ppo_cloud(B); p1, s1 = sh(p), sh(s)
    with np.errstate(invalid="ignore"):
        upst = p > s; dnst = p < s
        bo = upst & (p1 <= s1); so = dnst & (p1 >= s1)
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_16066_PPO_Cloud", tf, 40)


def X22429(D, c):
    """Exp_TimeZonePivotsOpenSystem（H1）：每日服务器 0 点开盘价 ± 10 点通道；收盘首次站上上沿开多，跌破下沿开空。"""
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    col = ind_tz_pivots(B, P, 0, 10.0); c1 = sh(col)
    with np.errstate(invalid="ignore"):
        upst = col < 2; dnst = col > 2
        bo = upst & (c1 > 1); so = dnst & (c1 < 3)
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_22429_TimeZonePivotsOpen", tf, 30)


def X23180(D, c):
    """Exp_VortexIndicator_MMRec_Duplex（H4）：VI+ 上穿 VI− 开多、VI− > VI+ 平多；VI+ 下穿 VI− 开空、VI+ > VI− 平空；两套独立。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_vortex(B, 14); u1, d1 = sh(up), sh(dn)
    with np.errstate(invalid="ignore"):
        bo = (up > dn) & (u1 <= d1); bc = dn > up; so = (up < dn) & (u1 >= d1); sc = dn < up
    return exp_duplex(D, B, bo, bc, so, sc, P, 100, 200, c, "mt5_23180_Vortex_Duplex", tf, 25)


def X16029(D, c):
    """Exp_i-CAiChannel_System_Digit（H12）：收盘突破 2 根前的 CAi 通道上沿（颜色 3/4）开多，跌破下沿（0/1）开空。"""
    tf = "H12"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_cai_channel(B, P); c1 = sh(col)
    with np.errstate(invalid="ignore"):
        upst = col > 2; dnst = col < 2
        bo = upst & (c1 < 3); so = dnst & (c1 > 1)
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_16029_CAiChannel", tf, 20)


def X22898(D, c):
    """Exp_FineTuningMACandle_Duplex（H4）：FT 蜡烛（实际 = SMA10 收盘的升降）转升开多、转降平多；转降开空、转升平空；两套独立。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_ftma_candle(B); c1 = sh(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 2) & (c1 != 2); bc = col == 0; so = (col == 0) & (c1 != 0); sc = col == 2
    return exp_duplex(D, B, bo, bc, so, sc, P, 100, 200, c, "mt5_22898_FineTuningMACandle_Duplex", tf, 15)


def arrows_book(D, B, buy, sell, P, c, ea, tf, warm):
    """箭头型 Exp：买箭头 → 开多/平空，卖箭头 → 开空/平多；没有箭头时往前找最近一个箭头，按其方向平反向仓。"""
    n = len(B["c"])
    last = np.where(buy, 1, np.where(sell, -1, 0)).astype(float); last[last == 0] = np.nan
    last = pd.Series(last).ffill().to_numpy()
    bc = sell | (~buy & ~sell & (last == -1)); sc = buy | (~buy & ~sell & (last == 1))
    return exp_net(D, B, buy, bc, sell, sc, P, 100, 200, c, ea, tf, warm)


def X11208(D, c):
    """Exp_wlxBWWiseMan-2（H4）：AO 形态箭头；买箭头开多平空、卖箭头开空平多，无箭头时按最近箭头平反向仓。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    buy, sell = ind_wiseman2(B)
    return arrows_book(D, B, buy, sell, P, c, "mt5_11208_wlxBWWiseMan2", tf, 45)


def X18749(D, c):
    """Exp_Omni_Trend（H4）：SignUp 开多/平空，SignDown 开空/平多；多头线存在平空、空头线存在平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    TU, TD, SU, SD = ind_omni_trend(B)
    bo = SU != 0; so = SD != 0
    bc = so | (TD != 0); sc = bo | (TU != 0)
    return exp_net(D, B, bo, bc, so, sc, P, 100, 200, c, "mt5_18749_Omni_Trend", tf, 20)


def X16409(D, c):
    """Exp_Waddah_Attar_Trend（H4，DIRECT）：柱子由降转升（颜色 1→0）开多/平空，由升转降开空/平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_waddah(B); c1 = sh(col)
    with np.errstate(invalid="ignore"):
        upst = col == 0; dnst = col == 1
        bo = upst & (c1 > 0); so = dnst & (c1 < 1)
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_16409_WaddahAttarTrend", tf, 40)


def X17844(D, c):
    """Exp_SSL（H4）：收盘回到 SMA12(最低) 之上（颜色 1→0）开多/平空，跌破（0→1）开空/平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_ssl(B); c1 = sh(col)
    with np.errstate(invalid="ignore"):
        upst = col == 0; dnst = col == 1
        bo = upst & (c1 == 1); so = dnst & (c1 == 0)
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_17844_SSL", tf, 20)


def X16560(D, c):
    """Exp_WPR_Slowdown（H6）：WPR(12) ≥ −20 且放缓 → 买箭头；≤ −80 且放缓 → 卖箭头；箭头型开平。"""
    tf = "H6"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    buy, sell = ind_wpr_slowdown(B)
    return arrows_book(D, B, buy, sell, P, c, "mt5_16560_WPR_Slowdown", tf, 20)


def X21363(D, c):
    """Exp_BrainTrend2_AbsolutelyNoLagLwma_MMRec（H6）：A = BrainTrend2 颜色转多/转空，B = LWMA(LWMA) 转升/转降；
    A、B 各有独立的多单和空单（4 个 magic），止损 200 点、止盈 500 点。"""
    tf = "H6"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    ca = ind_braintrend2(B); a1 = sh(ca)
    with np.errstate(invalid="ignore"):
        A_up = ca < 2; A_dn = ca > 2
        A_bo = A_up & (a1 > 1); A_so = A_dn & (a1 < 3)
    cb = ind_nolag_lwma(B); b1 = sh(cb)
    with np.errstate(invalid="ignore"):
        B_bo = (cb == 2) & (b1 != 2); B_so = (cb == 0) & (b1 != 0)
        B_bc = cb == 0; B_sc = cb == 2
    ea = "mt5_21363_BrainTrend2_NoLagLwma"
    return (exp_duplex(D, B, A_bo, A_dn, A_so, A_up, P, 200, 500, c, ea, tf, 15) +
            exp_duplex(D, B, B_bo, B_bc, B_so, B_sc, P, 200, 500, c, ea, tf, 20))


def X22971(D, c):
    """Vlado（H1）：WPR(14) 第 1 根 < −75 → 做多信号，> −25 → 做空信号；空仓就开，持反向仓就先平再开；无止损止盈。"""
    B = bars(D, H); w = wpr_mt5(B, 14)
    with np.errstate(invalid="ignore"):
        buy = w < -75; sell = (w > -25) & ~buy
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, no_stops, 0, c, "mt5_22971_Vlado", "H1")


def X12548(D, c):
    """Exp_ElderImpulseSystem（H4）：颜色变 2（EMA13 升 + MACD 柱升且 >0）开多/平空；变 1 开空/平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_elder(B); c1 = sh(col)
    with np.errstate(invalid="ignore"):
        upst = col == 2; dnst = col == 1
        bo = upst & ((c1 == 1) | (c1 == 0)); so = dnst & ((c1 == 0) | (c1 == 2))
    return exp_net(D, B, bo, dnst, so, upst, P, 100, 200, c, "mt5_12548_ElderImpulse", tf, 45)


def X16764(D, c):
    """PivotHeiken 3（H1）：只在新 K 线开盘运行。HA 平滑振荡 val<0 且价 < 枢轴 → 买；val>0 且价 > 枢轴 → 卖；
    反向条件平仓；止损 50、止盈 350 点；第 2 类移动止损（浮盈 > 50 点后止损 = 价 − 50），只在每根开盘挪。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; nb = len(B["c"])
    val = ind_ha_smoothed_osc(B); piv = ind_pivot2_live(B); C = B["c"]
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nn = len(o); out = []; ea = "mt5_16764_PivotHeiken3"
    pos = 0; s0 = 0; e = 0.0; sl = 0.0; tp = 0.0
    for nbar in range(30, nb):
        j = nbar - 1; m0 = first[nbar]; m1 = first[nbar + 1] if nbar + 1 < nb else nn
        pv = piv[nbar]; bid = o[m0]
        ok = np.isfinite(pv) and np.isfinite(P[j])
        if pos != 0:
            ext = False
            if m0 - s0 >= MAXHOLD_MIN:
                ext = True
            elif ok:
                if pos > 0 and val[j] > 0 and C[j] > pv: ext = True
                if pos < 0 and val[j] < 0 and C[j] < pv: ext = True
            if ext:
                out.append(rec(D, ea, c, "H1", s0, m0, pos, e, o[m0], 0)); pos = 0
            elif ok:
                ts = 50 * P[j]
                if pos > 0 and bid - e > ts and sl < bid - ts: sl = bid - ts
                if pos < 0 and e - bid > ts and (sl > bid + ts or sl == 0): sl = bid + ts
        if pos == 0 and ok:
            d = 0
            if val[j] < 0 and C[j] < pv: d = 1
            elif val[j] > 0 and C[j] > pv: d = -1
            if d != 0:
                pos = d; s0 = m0; e = o[m0]; sl = e - d * 50 * P[j]; tp = e + d * 350 * P[j]
        if pos != 0:
            m, px, why = sim(o, h, l, m0, m1, pos, e, sl, tp, 0.0, 0, False)
            if why != 0:
                out.append(rec(D, ea, c, "H1", s0, m, pos, e, px, why)); pos = 0
    if pos != 0:
        out.append(rec(D, ea, c, "H1", s0, nn - 1, pos, e, o[nn - 1], 0))
    return out


FUNCS = [X8460, X319, X16255, X23292, X16081, X23141, X63971, X16066, X22429, X23180, X16029, X22898,
         X11208, X18749, X16409, X17844, X16560, X21363, X22971, X12548, X16764]
