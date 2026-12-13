# -*- coding: utf-8 -*-
"""第 53 批：list_53.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_53.md，25 个的去留见 triage_53.json。
本批来自第三阶段复查（原分类：马丁/网格/加仓、多品种），一半是 barabashkakvn 移植的 MT5 EA（对冲账户写法），一半是 Kositsin 的 Exp_ 系列。
每个自定义指标翻成一个 ind_* 函数；Kositsin 平滑库用 smooth.py（SM.xma / SM.jjma / SM.ema / SM.momentum），不自己重写。
JBrainTrend1Sig 的 JMA/Stoch 口径、MT5 ADX/RSI、Exp_ 账本写法照 r130 第 41 批 funcs_41.py 复制。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑一律写 SM.xxx
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# =====================================================================================
# 小工具（stopsP / at_open / run_book2 / tf_points / exp_net / arrow_close 照第 41 批）
# =====================================================================================
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[np.asarray(cond)[1:], np.zeros(1, dtype=np.asarray(cond).dtype)]


def nz(x): return np.nan_to_num(np.asarray(x, float), nan=0.0)
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rsum(x, n): return pd.Series(x).rolling(n).sum().to_numpy()
def shf(x, k=1): return sh(np.asarray(x, float), k)


def srv_hour(t):
    """服务器时间（UTC+2）的小时。"""
    return ((np.asarray(t) + SRV) // H) % 24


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


TFMS = {"M1": MIN, "M5": 5 * MIN, "M30": 30 * MIN, "H1": H, "H2": 2 * H, "H3": 3 * H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H, "H12": 12 * H}


def tf_bars(D, tf):
    """H1/H4 照 eng 默认（UTC 整点）；H2/H3/H6/H8/H12 按服务器零点对齐 bars(D, k·H, SRV)。"""
    if tf in ("H2", "H3", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）：M5/H1/H4 = ATR14/PTS；H2/H3/H6/H8/H12 = 该 K 线收盘时刻之前最后一根已收盘 H4 的 ATR14/25；
    M1 = 最后一根已收盘 M5 的 ATR14/3.5。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    if tf == "M1":
        B5 = bars(D, 5 * MIN); P5 = atr(B5, 14) / PTS["M5"]
        idx = np.searchsorted(B5["t"] + 5 * MIN, B["t"] + MIN, "right") - 1
        return np.where(idx >= 0, P5[np.clip(idx, 0, None)], np.nan)
    B4 = bars(D, 4 * H); P4 = atr(B4, 14) / PTS["H4"]
    idx = np.searchsorted(B4["t"] + 4 * H, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, P4[np.clip(idx, 0, None)], np.nan)


def last_closed(Bbig, ms_big, B, ms_small):
    """对小周期第 j 根（收盘时刻 t+ms_small），返回此刻最后一根已收盘的大周期 K 线下标（没有为 −1）。"""
    return np.searchsorted(Bbig["t"] + ms_big, B["t"] + ms_small, "right") - 1


def _clean(a, warm):
    a = np.asarray(a, bool).copy(); a[:warm] = False; return a


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo, so, bc, sc = (_clean(x, warm) for x in (bo, so, bc, sc))
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold)


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = np.asarray(up, bool); dn = np.asarray(dn, bool)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


def cross_net(D, B, a, b, P, c, ea, tf, warm):
    """两线型：a[j] > b[j] → 平空，且 a[j−1] ≤ b[j−1] → 开多；a[j] < b[j] → 平多，且 a[j−1] ≥ b[j−1] → 开空。"""
    with np.errstate(invalid="ignore"):
        up = a > b; dn = a < b
        bo = up & (shf(a) <= shf(b)); so = dn & (shf(a) >= shf(b))
    return exp_net(D, B, bo, dn, so, up, P, c, ea, tf, warm)


def slope_net(D, B, v, P, c, ea, tf, warm):
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] < v[j−2] → 开多；v[j] < v[j−1] → 平多，且 v[j−1] > v[j−2] → 开空。"""
    v0, v1, v2 = shf(v, 2), shf(v, 1), np.asarray(v, float)
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        bo = rise & (v0 > v1); so = fall & (v0 < v1)
    return exp_net(D, B, bo, fall, so, rise, P, c, ea, tf, warm)


# ---------------- 带「K 线开盘时修改止损」和「带步长移动止损」的逐分钟模拟 ----------------
@njit(cache=False)
def sim2(o, h, l, s, cap, d, e, sl, tp, T, S, bk, bp, lvl, first, b0, inc_s):
    """从第 s 分钟（第 b0 根 K 线开盘）开始管理一笔。
    T>0：逐分钟带步长移动止损（浮盈 > T+S 且止损落后超过 T+S 时，止损移到 最优价 − T；先判出场再按本分钟高/低点更新）。
    bk：只在之后每根 K 线开盘那一笔（first[b]）按开盘价修改止损：1 移动止损（浮盈 > bp 且止损落后 > bp → 开盘价 − bp），
        3 浮盈 > bp 移到保本，4 开盘价越过 lvl[b]（多 ≥、空 ≤）且有浮盈时移到保本。inc_s=True 时进场那根开盘也算一次。
    返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    nb = len(first); bi = b0 if inc_s else b0 + 1
    for m in range(s, cap):
        if bk != 0 and bi < nb and m == first[bi]:
            px = o[m]
            if bk == 1:
                if d > 0 and px - e > bp and sl < px - bp: sl = px - bp
                if d < 0 and e - px > bp and (sl <= 0 or sl > px + bp): sl = px + bp
            elif bk == 3:
                if d * (px - e) > bp and sl != e: sl = e
            elif bk == 4:
                if ((d > 0 and px >= lvl[bi]) or (d < 0 and px <= lvl[bi])) and d * (px - e) > 0 and sl != e: sl = e
            bi += 1
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if T > 0 and h[m] - e > T + S and sl < h[m] - (T + S): sl = h[m] - T
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if T > 0 and e - l[m] > T + S and (sl <= 0 or sl > l[m] + (T + S)): sl = l[m] + T
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def book(D, B, ent, exl, exs, stopf, c, ea, tf, overlap=False, bk=0, lvl=None, inc_s=False, block_after_exit=False,
         maxhold=MAXHOLD_MIN):
    """通用账本：ent[j]=±1 第 j 根收盘信号、j+1 开盘进；exl/exs 平多/平空布尔数组（第 j 根收盘出、j+1 开盘平）。
    stopf(j, d, e) → (止损价, 止盈价, T, S, bp)，返回 None 表示这单不开（源码里止损止盈不合法时不下单）。
    block_after_exit=True：信号平仓那根开盘不再开新单（源码有持仓就只做平仓检查）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    lv = np.zeros(nb) if lvl is None else np.asarray(lvl, float)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        r = stopf(j, d, o[s])
        if r is None: continue
        sl, tp, T, S, bp = r
        if not all(np.isfinite(v) for v in r): continue
        m, px, why = sim2(o, h, l, s, cap, d, o[s], sl, tp, T, S, bk, bp, lv, first, j + 1, inc_s)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why))
        free_at = m + 1 if (why != 0 or block_after_exit) else m
    return out


# =====================================================================================
# MT5 内置指标口径（照第 32/41 批）和「新 K 线开盘那一刻」的 shift 0 值
# =====================================================================================
@njit(cache=False)
def rsi_mt5_state(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；返回 (RSI, pos, neg)，第 n 根之前 RSI 为 0、pos/neg 为 NaN。"""
    m = len(x); out = np.zeros(m); P = np.full(m, np.nan); N = np.full(m, np.nan)
    if m <= n: return out, P, N
    sp = 0.0; sn = 0.0
    for i in range(1, n + 1):
        d = x[i] - x[i - 1]
        if d > 0: sp += d
        else: sn -= d
    pos = sp / n; neg = sn / n; P[n] = pos; N[n] = neg
    out[n] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    for i in range(n + 1, m):
        d = x[i] - x[i - 1]
        pos = (pos * (n - 1) + (d if d > 0 else 0.0)) / n
        neg = (neg * (n - 1) + (-d if d < 0 else 0.0)) / n
        P[i] = pos; N[i] = neg
        out[i] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    return out, P, N


def rsi_mt5(x, n): return rsi_mt5_state(np.asarray(x, float), n)[0]


def rsi_open(C, O, n):
    """第 k 根开盘那一刻的 RSI（shift 0，收盘 = 开盘价）：用第 k−1 根收盘后的 pos/neg 再递推一步。"""
    _, Pp, Nn = rsi_mt5_state(np.asarray(C, float), n)
    pp = shf(Pp); nn = shf(Nn); d = O - shf(C)
    pos = (pp * (n - 1) + np.maximum(d, 0)) / n; neg = (nn * (n - 1) + np.maximum(-d, 0)) / n
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(neg != 0, 100 - 100 / (1 + pos / np.where(neg == 0, 1, neg)), np.where(pos != 0, 100.0, 50.0))
    r[~np.isfinite(pp)] = np.nan
    return r


def sma_open(C, O, n):
    """第 k 根开盘那一刻的 SMA(n)：前 n−1 根收盘 + 本根开盘价。"""
    return (shf(rsum(C, n - 1)) + O) / n if n > 1 else np.asarray(O, float)


def bands_open(C, O, n, k):
    """第 k 根开盘那一刻的 Bollinger（MT5 iBands，总体标准差）：返回 (中轨, 上轨, 下轨)。"""
    s1 = shf(rsum(C, n - 1)) + O; s2 = shf(rsum(C * C, n - 1)) + O * O
    m = s1 / n; sd = np.sqrt(np.maximum(s2 / n - m * m, 0))
    return m, m + k * sd, m - k * sd


def cci_open(C, O, n):
    """第 k 根开盘那一刻的 CCI(n, 收盘)：窗口 = 前 n−1 根收盘 + 本根开盘价。"""
    C = np.asarray(C, float); O = np.asarray(O, float); N = len(C); out = np.full(N, np.nan)
    if N <= n: return out
    W = np.lib.stride_tricks.sliding_window_view(C, n - 1)          # W[m] = C[m .. m+n−2]，结束于 m+n−2 = k−1
    k0 = n - 1
    for s0 in range(0, len(W), 20000):
        blk = W[s0:s0 + 20000]; kk = np.arange(s0 + k0, s0 + k0 + len(blk)); ok = kk < N
        blk = blk[ok]; kk = kk[ok]; ov = O[kk]
        mu = (blk.sum(1) + ov) / n
        md = (np.abs(blk - mu[:, None]).sum(1) + np.abs(ov - mu)) / n
        with np.errstate(invalid="ignore", divide="ignore"):
            out[kk] = np.where(md != 0, (ov - mu) / (0.015 * md), 0.0)
    return out


def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)。"""
    x = np.asarray(x, float); W = np.lib.stride_tricks.sliding_window_view(x, n); out = np.full(len(x), np.nan)
    mu = W.mean(1); md = np.abs(W - mu[:, None]).mean(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[n - 1:] = np.where(md != 0, (x[n - 1:] - mu) / (0.015 * md), 0.0)
    return out


def lwma_fast(x, n):
    """MT5 LWMA（权重 1..n，最新权重最大）。"""
    x = np.asarray(x, float); w = np.arange(n, 0, -1, dtype=float)   # convolve 会翻转核：最新一根乘 n
    out = np.full(len(x), np.nan)
    if len(x) >= n: out[n - 1:] = np.convolve(x, w, "valid") / w.sum()
    return out


@njit(cache=False)
def _ema0(x, n):
    """MT5 ADX.mq5 里的 ExponentialMA 递推，前值从 0 开始。"""
    pr = 2.0 / (n + 1); out = np.zeros(len(x)); prev = 0.0
    for i in range(1, len(x)):
        prev = x[i] * pr + prev * (1 - pr); out[i] = prev
    return out


def adx_mt5(B, n):
    """MT5 ADX.mq5（照第 32/41 批）：+DM/−DM 只留大的一个，各 ×100/TR，再 EMA(n) 成 +DI/−DI，DX 再 EMA(n) 成 ADX。"""
    h, l, c = B["h"], B["l"], B["c"]
    pdm = nz(np.maximum(h - sh(h), 0)); ndm = nz(np.maximum(sh(l) - l, 0))
    p2 = np.where(pdm > ndm, pdm, 0.0); n2 = np.where(ndm > pdm, ndm, 0.0)
    pc = sh(c); trv = nz(np.maximum(np.maximum(np.abs(h - l), np.abs(h - pc)), np.abs(l - pc)))
    safe = np.where(trv == 0, 1, trv)
    PD = np.where(trv != 0, 100 * p2 / safe, 0.0); ND = np.where(trv != 0, 100 * n2 / safe, 0.0)
    PDI = _ema0(PD, n); NDI = _ema0(ND, n); sm_ = PDI + NDI
    DX = np.where(sm_ != 0, 100 * np.abs(PDI - NDI) / np.where(sm_ == 0, 1, sm_), 0.0)
    return _ema0(DX, n), PDI, NDI


def stoch_raw(B, n):
    """MT5 iStochastic(n, ·, slowing 1, STO_LOWHIGH) 主线：100×(C−LL_n)/(HH_n−LL_n)，区间为 0 时 100。"""
    hh = rmax(B["h"], n); ll = rmin(B["l"], n); den = hh - ll
    return np.where(den != 0, 100.0 * (B["c"] - ll) / np.where(den == 0, 1, den), 100.0)


# =====================================================================================
# 自定义指标
# =====================================================================================
@njit(cache=False)
def _multitrend(h, l, c, adx, K, Kstop, Kperiod, start):
    n = len(c); buy = np.zeros(n); sell = np.zeros(n); prev = 0
    for i in range(start, n):
        a = adx[i]
        ssp = int(np.ceil(Kperiod / a)) if a > 0 else 1000000
        if ssp < 1: ssp = 1
        if ssp > i + 1: ssp = i + 1
        rng = 0.0; mx = h[i]; mn = l[i]
        for q in range(i - ssp + 1, i + 1):
            rng += abs(h[q] - l[q])
            if h[q] > mx: mx = h[q]
            if l[q] < mn: mn = l[q]
        rng /= ssp
        sw = (mx - mn) * K / 100.0; smin = mn + sw; smax = mx - sw
        tr = prev
        if c[i] < smin:
            tr = -1
            if prev > -1: sell[i] = h[i] + rng * Kstop
        if c[i] > smax:
            tr = 1
            if prev < 1: buy[i] = l[i] - rng * Kstop
        prev = tr
    return buy, sell


def ind_multitrend_signal_kvn(B, K=48, Kstop=0.5, Kperiod=150, PerADX=14):
    """1392 MultiTrend_Signal_KVN：SSP = ceil(Kperiod / ADX(14))（MT5 ADX）；最近 SSP 根的最高 SsMax / 最低 SsMin、平均振幅 Range；
    Swing = (SsMax−SsMin)×K/100；收盘 < SsMin+Swing → 趋势 −1（上一状态不是 −1 时出卖箭头）；收盘 > SsMax−Swing → +1（买箭头）。
    从第 Kperiod+PerADX+1 根起算。返回 (买箭头, 卖箭头) 布尔数组。"""
    ad = adx_mt5(B, PerADX)[0]
    b, s = _multitrend(B["h"], B["l"], B["c"], ad, float(K), float(Kstop), float(Kperiod), Kperiod + PerADX + 1)
    return b != 0, s != 0


def ind_buysell(B, ma_period=14, atr_period=60):
    """1109 BuySell：SMA14(收盘) 上升 → 缓冲 1（DnBuffer = MA − ATR60，EA 叫 UpTrend）非 0；下降 → 缓冲 0（UpBuffer = MA + ATR）非 0。
    返回 (上升态, 下降态) 布尔数组（MA 相等两者都 0）。"""
    m = sma(B["c"], ma_period)
    with np.errstate(invalid="ignore"):
        rise = m > shf(m); fall = m < shf(m)
    return rise, fall


@njit(cache=False)
def _jbt1sig(r7, sto, JH, JL, JC, start):
    n = len(JC); buy = np.zeros(n); sell = np.zeros(n); p = 0; old = 0
    for i in range(start, n):
        rng = r7[i] / 2.3; rng2 = r7[i] * 1.5 / 4
        v3 = abs(JC[i] - JC[i - 2])
        if sto[i] < 47 and v3 > rng: p = 1
        if sto[i] > 53 and v3 > rng: p = 2
        if v3 <= rng: continue
        if sto[i] < 47 and (p == 1 or p == 0):
            if old > 0: sell[i] = JH[i] + rng2
            old = -1
        if sto[i] > 53 and (p == 2 or p == 0):
            if old < 0: buy[i] = JL[i] - rng2
            old = 1
    return buy, sell


def ind_jbraintrend1sig(B, atrp=7, stop=9, jlen=7, jph=100):
    """1189 JBrainTrend1Sig：range = ATR7/2.3，range2 = ATR7×1.5/4，val3 = |JMA(收)[t] − JMA(收)[t−2]|（JMA.mq5 = SM.jjma, begin 0）；
    Stoch(9, slowing 1) 主线 < 47 且 val3 > range → 空（上一状态为多时出卖箭头），> 53 → 多（上一状态为空时出买箭头）。
    OldTrend 初值 0，第一次只定状态不出箭头。从第 max(7,9,30)+2−1 = 31 根起。返回 (买箭头, 卖箭头)。"""
    h, l, c = (B[k].astype(float) for k in "hlc")
    JH = SM.jjma(h, jlen, jph, begin=0); JL = SM.jjma(l, jlen, jph, begin=0); JC = SM.jjma(c, jlen, jph, begin=0)
    start = max(atrp, stop, 30) + 2 - 1
    b, s = _jbt1sig(nz(atr(B, atrp)), nz(stoch_raw(B, stop)), nz(JH), nz(JL), nz(JC), start)
    return b != 0, s != 0


def ind_ultrarsi(B, rsi_p=13, wm=4, start=3, wph=100, step=5, steps=10, sm_=4, slen=3, sph=100):
    """1189 UltraRSI：RSI(13)（MT5）用 11 条 JJMA（周期 3,8,…,53，相位 100，begin=13）平滑；
    从第 13+GetStartBars(JJMA,53)+1 = 44 根起，数这 11 条线比上一根高的条数 upsch、其余 dnsch，
    各做 JJMA(3, 相位 100, begin=44) 得 Bulls/Bears。返回 (Bulls, Bears)。"""
    r = rsi_mt5(B["c"].astype(float), rsi_p)
    mx = rsi_p + SM.get_start_bars(wm, start + step * steps, wph) + 1
    ups = np.zeros(len(r))
    for k in range(steps + 1):
        v = SM.xma(wm, r, start + k * step, wph, begin=rsi_p)
        with np.errstate(invalid="ignore"):
            ups += (v > shf(v))
    ups[:mx] = np.nan; dns = (steps + 1) - ups
    return SM.xma(sm_, ups, slen, sph, begin=mx), SM.xma(sm_, dns, slen, sph, begin=mx)


@njit(cache=False)
def _ma_round_channel(ma, atrv, R, start):
    n = len(ma); ind = np.zeros(n); up = np.zeros(n); dn = np.zeros(n)
    M1 = ma[start]; A1 = 0.0; r1g = 0.0
    for b in range(start, n):
        M0 = ma[b]; res1 = ind[b - 1]; RR = R[b]
        if (M0 > M1 + RR or M0 < M1 - RR or M0 > res1 + RR or M0 < res1 - RR
                or (M0 > res1 and A1 == 1.0) or (M0 < res1 and A1 == -1.0)):
            ind[b] = M0
        else:
            ind[b] = res1
        res0 = ind[b]
        if res0 < res1: A0 = -1.0
        elif res0 > res1: A0 = 1.0
        else: A0 = A1
        r0 = r1g
        if res0 == res1:
            if res1 != ind[b - 2]: r0 = atrv[b]
            else: r0 = r1g
            up[b] = res0 + r0; dn[b] = res0 - r0
        A1 = A0; M1 = M0; r1g = r0
    return ind, up, dn


def ind_ma_rounding_channel(B, P, xlen=12, maround=500, atrp=12, atrf=1.0):
    """1216 MA_Rounding_Channel：MA = SMA12(收盘, XMA begin=2)；MA 偏离上一根 MA 或上一输出超过 MaRo，或顺上次方向继续走才更新，否则保持；
    输出持平的那些根画通道：刚持平时 range = ATR12×1，之后沿用；上轨 = 输出 + range、下轨 = 输出 − range，其余根上下轨为 0。
    EA 传 MaRound=500（5 位报价 500 点 = 50 个 4 位点）→ MaRo = 50×P。SMA 还没输出（EMPTY_VALUE）时按极大值参与比较。返回 (上轨, 下轨)。"""
    m = SM.xma(0, B["c"].astype(float), xlen, 15, begin=2)
    m = np.where(np.isfinite(m), m, 1e300)
    ind, up, dn = _ma_round_channel(m, nz(atr(B, atrp)) * atrf, (maround / 10.0) * nz(P), 2)
    bad = (ind >= 1e299) | (shf(ind) >= 1e299) | ~np.isfinite(np.asarray(P, float))
    up[bad] = 0.0; dn[bad] = 0.0
    return up, dn


@njit(cache=False)
def _adaptive_renko(c, vlt, sens, start):
    n = len(c); upb = np.zeros(n); dnb = np.zeros(n); utr = np.zeros(n); dtr = np.zeros(n)
    Up = c[start]; Dn = c[start]; Brick = sens[start]; trend = 0
    for b in range(start, n):
        Hi = c[b]; Lo = Hi; v = max(vlt[b], sens[b])
        if Hi > Up + Brick:
            if Brick: Up += np.floor((Hi - Up) / Brick) * Brick
            Brick = v; Dn = Up - Brick
        if Lo < Dn - Brick:
            if Brick: Dn -= np.floor((Dn - Lo) / Brick) * Brick
            Brick = v; Up = Dn + Brick
        upb[b] = Up; dnb[b] = Dn
        if upb[b - 1] < Up: trend = 1
        if dnb[b - 1] > Dn: trend = -1
        if trend > 0: utr[b] = Dn - Brick
        if trend < 0: dtr[b] = Up + Brick
    return utr, dtr


def ind_adaptive_renko(B, P, K=1.0, vlt_period=10, widemin=2):
    """1188 AdaptiveRenko（ATR 模式、收盘价）：砖块 = max(K×ATR10, WideMin 点)；收盘超过上沿+砖块 → 上沿按整砖上移、下沿 = 上沿 − 新砖；
    跌破下沿−砖块对称；上沿抬高 → 趋势 +1，下沿降低 → −1；+1 时 UpTrend = 下沿 − 砖块，−1 时 DnTrend = 上沿 + 砖块。
    WideMin=2 是 5 位报价的 2 点 = 0.2 个 4 位点 → 0.2×P。从第 VltPeriod 根起算。返回 (UpTrend 非 0, DnTrend 非 0)。"""
    sens = 0.2 * nz(P)
    sens = np.where(sens > 0, sens, 1e-12)
    u, d = _adaptive_renko(B["c"].astype(float), nz(atr(B, vlt_period)) * K, sens, vlt_period)
    return u != 0, d != 0


@njit(cache=False)
def _asym_stoch(h, l, c, sens, k0, k1, slow, start):
    n = len(c); out = np.full(n, np.nan)
    for i in range(start, n):
        mx = 0.0; mn = 0.0; cc = 0.0
        for j in range(i - slow + 1, i + 1):
            a = h[j]
            for q in range(j - k0 + 1, j + 1):
                if h[q] > a: a = h[q]
            b = l[j]
            for q in range(j - k1 + 1, j + 1):
                if l[q] < b: b = l[q]
            mx += a; mn += b; cc += c[j]
        delta = mx - mn; diff = sens[i] - delta
        if diff > 0:
            delta = sens[i]; mn -= diff / 2
        out[i] = 100 * (cc - mn) / delta if delta != 0 else -2.0
    return out


def ind_asimmetric_stoch_nr(B, P, kshort=5, klong=12, dlen=7, slowing=3):
    """1279 AsimmetricStochNR，按 EA 的 iCustom 实参照字面：EA 少传了 Sens，参数整体错位 → Sens=80（5 位点 = 8 个 4 位点 → 8×P）、
    OverBought=20、OverSold=16711680（clrBlue）。于是从第二根起恒有 XStoch[上一根] < OverSold → 最高价窗口 = 12 根、最低价窗口 = 5 根。
    Stoch = 100×(Σ3 收盘 − Σ3 最低)/(Σ3 最高 − Σ3 最低)，区间 < 8 点时区间取 8 点、最低和往下挪一半差额（源码用的是全局 sens，没乘 Slowing）。
    信号线 = SMA7（XMA begin = 15）。返回 (主线, 信号线)。"""
    h, l, c = (B[k].astype(float) for k in "hlc"); start = max(kshort, klong) + slowing
    st = _asym_stoch(h, l, c, 8.0 * nz(P), klong, kshort, slowing, start)   # 第一根源码还是 5/5 窗口，只影响一根，省略
    sg = SM.xma(0, st, dlen, 15, begin=start)
    return st, sg


def ind_slow_stoch(B, kp=5, dp=3, slowing=3, xlen=5, xph=15):
    """2183 Slow-Stoch：MT5 Stochastic(5,3,3, SMA, 低/高) 主线用 JJMA(5, 相位 15, begin = 5+3+3 = 11) 平滑。返回平滑主线。"""
    m, _ = stoch(B, kp, dp, slowing)
    return SM.xma(4, nz(m), xlen, xph, begin=kp + dp + slowing)


@njit(cache=False)
def _f2a_ao(v1, v2, start):
    n = len(v1); buy = np.zeros(n); sell = np.zeros(n); trend = 0
    for b in range(start, n):
        a0 = v1[b]; a1 = v1[b - 1] if b - 1 >= start else 0.0; a2 = v1[b - 2] if b - 2 >= start else 0.0
        cur = v2[b]; prv = v2[b - 1] if b - 1 >= start else 0.0
        if trend <= 0:
            if a0 > a1 and cur >= prv and a1 <= a2:
                buy[b] = 1.0; trend = 1
        if trend >= 0:
            if a0 < a1 and cur <= prv and a1 >= a2:
                sell[b] = 1.0; trend = -1
    return buy, sell


def ind_f2a_ao(B, filt=3, fast=13, slow=144):
    """1654 F2a_AO：价 = (5C+2O+H+L)/9；Value1 = EMA13 − EMA144，Value2 = EMA3（CMoving_Average EMA，begin=10）；
    趋势 ≤ 0 时 Value1 由降转升（V1[t]>V1[t−1] 且 V1[t−1] ≤ V1[t−2]）且 EMA3 不降 → 买箭头、趋势 +1；对称卖箭头。
    环形缓冲初值 0（第 10 根之前的「上一根」按 0）。返回 (买箭头, 卖箭头)。"""
    o, h, l, c = (B[k].astype(float) for k in "ohlc")
    x = (c * 5 + o * 2 + h + l) / 9; b0 = 10
    v1 = nz(SM.ema(x, fast, begin=b0) - SM.ema(x, slow, begin=b0)); v2 = nz(SM.ema(x, filt, begin=b0))
    b, s = _f2a_ao(v1, v2, b0)
    return b != 0, s != 0


def ind_tsi_macd(B, fast=8, slow=21, mom=1, l1=5, l2=8, l3=5, ph=15):
    """11214 TSI_MACD（XMA 默认 EMA）：MACD = EMA8 − EMA21（收盘，begin 0）；mtm = Momentum1(MACD)；
    TSI = 100×EMA8(EMA5(mtm)) / EMA8(EMA5(|mtm|))（begin 1/1），信号 = EMA5(TSI)（begin 1）；为 0 时置 1e-9。返回 (TSI, 信号)。"""
    c = B["c"].astype(float)
    macd_ = SM.ema(c, fast, begin=0) - SM.ema(c, slow, begin=0)
    m = SM.momentum(macd_, mom, begin=0)
    r2 = mom; r3 = r2 + SM.get_start_bars(1, l1, ph); r4 = r3 + SM.get_start_bars(1, l2, ph)
    xm = SM.ema(m, l1, begin=r2); xa = SM.ema(np.abs(m), l1, begin=r2)
    xxm = SM.ema(xm, l2, begin=r3); xxa = SM.ema(xa, l2, begin=r3)
    with np.errstate(invalid="ignore", divide="ignore"):
        tsi = np.where(xxa != 0, 100 * xxm / np.where(xxa == 0, 1, xxa), 0.0)
    tsi = np.where(tsi == 0, 1e-9, tsi); tsi[~np.isfinite(xxa)] = np.nan
    sg = SM.ema(tsi, l3, begin=r4); sg = np.where(sg == 0, 1e-9, sg)
    return tsi, sg


def ind_bbsqueeze_lreg(B, period=20):
    """1071 BBSqueeze 柱状线：dxma[i] = C[i] − ((20 根最高 + 20 根最低)/2 + EMA20(收盘)[i])/2；
    LinearRegressionValue = 对最近 20 根 dxma 做直线回归在最新一根的拟合值（源码分子分母同时变号，结果就是最新一根的拟合值）。
    从第 2×20 根起算。EA 只用柱状线的正负（UpHist = 值 ≥ 0，DnHist = 值 < 0），挤压点不用。返回回归值。"""
    h, l, c = (B[k].astype(float) for k in "hlc"); n = len(c)
    xm = SM.ema(c, period, begin=0)
    dx = c - ((rmax(h, period) + rmin(l, period)) / 2 + xm) / 2
    out = np.full(n, np.nan)
    if n >= period:
        W = np.lib.stride_tricks.sliding_window_view(dx, period)       # 旧→新
        xs = np.arange(period, dtype=float); xm_ = xs.mean(); sxx = ((xs - xm_) ** 2).sum()
        ym = W.mean(1); b = ((W - ym[:, None]) * (xs - xm_)).sum(1) / sxx
        out[period - 1:] = ym + b * (period - 1 - xm_)
    out[:2 * period] = np.nan
    return out


def afirma_open(B, periods=4, taps=21, window=4):
    """2288 AFIRMA 的 ARMA 线（缓冲 1）：每根新 K 线开盘重算（会重画），EA 读 shift 1、2、3。
    在第 k 根开盘：价格 p[0] = 开盘价（当前收盘），p[s] = 第 k−s 根收盘；FIRMA[n] = Σ p[0..20]·w/Σw，FIRMA[n+1] = Σ p[1..21]·w/Σw（n=10）；
    再用 p[0..n] 拟合三次多项式外推：ARMA[shift n−q] = a0 + q·a1 + q²·a2 + q³·a3。Blackman 窗 × sinc(Periods=4)。
    返回 (A1, A2, A3) = 第 k 根开盘时 shift 1/2/3 的 ARMA 值（下标 k）。"""
    o, c = B["o"].astype(float), B["c"].astype(float); N = len(c)
    k_ = np.arange(taps, dtype=float)
    w = 0.42 - 0.50 * np.cos(2 * np.pi * k_ / taps) + 0.08 * np.cos(4 * np.pi * k_ / taps)
    w = w * np.sin(np.pi * (k_ - taps / 2.0) / periods) / np.pi / (k_ - taps / 2.0)
    ws = w.sum(); n = (taps - 1) // 2
    sx2 = (2 * n + 1) / 3.0; sx3 = n * (n + 1) / 2.0; sx4 = sx2 * (3 * n * n + 3 * n - 1) / 5.0
    sx5 = sx3 * (2 * n * n + 2 * n - 1) / 3.0; sx6 = sx2 * (3 * n * n * n * (n + 2) - 3 * n + 1) / 7.0
    den = sx6 * sx4 / sx5 - sx5
    A = np.full((N, 3), np.nan)
    if N <= taps + 2: return A[:, 0], A[:, 1], A[:, 2]
    # p 矩阵：行 k，列 s = 0..taps（p[s]）
    Wc = np.lib.stride_tricks.sliding_window_view(c, taps)[:, ::-1]      # 行 r：c[r+taps−1], c[r+taps−2], …, c[r]
    ks = np.arange(taps + 1, N)                                           # 需要 p[1..taps] = c[k−1..k−taps]
    Pm = np.empty((len(ks), taps + 1)); Pm[:, 0] = o[ks]; Pm[:, 1:] = Wc[ks - taps]
    f_n = Pm[:, :taps] @ w / ws; f_n1 = Pm[:, 1:taps + 1] @ w / ws
    a0 = f_n; a1 = f_n - f_n1
    i_ = np.arange(n + 1, dtype=float)
    pn = Pm[:, n - np.arange(n + 1)]                                     # p[n−i]
    sx2y = 2.0 * (pn @ (i_ ** 2)) / n / (n + 1); sx3y = 2.0 * (pn @ (i_ ** 3)) / n / (n + 1)
    p = sx2y - a0 * sx2 - a1 * sx3; q = sx3y - a0 * sx3 - a1 * sx4
    a2 = (p * sx6 / sx5 - q) / den; a3 = (q * sx4 / sx5 - p) / den
    for col, s in enumerate((1, 2, 3)):
        qq = n - s
        A[ks, col] = a0 + qq * a1 + qq * qq * a2 + qq ** 3 * a3
    return A[:, 0], A[:, 1], A[:, 2]


@njit(cache=False)
def _x2ma_parabolic(x, pt, start, stepH, maxH, stepL, maxL):
    n = len(x); ups = np.zeros(n); dns = np.zeros(n)
    dirlong = False; last_high = 0.0; last_low = 999999999.0; ep = x[start - 1]; st = 0.0
    for b in range(start, n):
        plo = x[b] - pt[b]; phi = x[b] + pt[b]
        prev = max(ups[b - 1], dns[b - 1])
        sar = prev + st * (ep - prev)
        if dirlong:
            if ep < phi and st + stepL <= maxL: st += stepL
            if sar >= plo:
                st = stepL; dirlong = False; ep = plo; last_low = plo
                sar = last_high if phi < last_high else phi
            else:
                if ep < plo and st + stepL <= maxL: st += stepL
                if ep < phi:
                    last_high = phi; ep = phi
        else:
            if ep > plo and st + stepH <= maxH: st += stepH
            if sar <= phi:
                st = stepH; dirlong = True; ep = phi; last_high = phi
                sar = last_low if plo > last_low else plo
            else:
                if ep > phi and st + stepH <= maxH: st += stepH
                if ep > plo:
                    last_low = plo; ep = plo
        if x[b] < sar: ups[b] = sar
        else: dns[b] = sar
    return ups, dns


def ind_colorx2ma_parabolic(B, P, l1=12, p1=15, l2=5, p2=15, stepH=0.2, maxH=0.5, stepL=0.02, maxL=0.05):
    """1204 ColorX2MA-Parabolic：X2MA = JJMA5(相位 15, begin 12)(SMA12(收盘))；在 X2MA 上跑抛物线（X2MA ± 1 个 _Point 当高低，
    _Point = 0.1 个 4 位点 → 0.1×P）：下降段步长 0.2 上限 0.5、上升段步长 0.02 上限 0.05（源码参数照字面）。
    从第 12+30+2 = 44 根起；SAR 在 X2MA 上方记 UpSar，下方记 DnSar。买箭头 = 上一根 UpSar>0 且本根 DnSar>0；卖箭头相反。返回 (买, 卖)。"""
    sb = SM.get_start_bars(0, l1, p1)
    x = SM.xma(4, SM.xma(0, B["c"].astype(float), l1, p1, begin=0), l2, p2, begin=sb)
    start = sb + SM.get_start_bars(4, l2, p2) + 2
    x = nz(x)
    ups, dns = _x2ma_parabolic(x, 0.1 * nz(P), start, stepH, maxH, stepL, maxL)
    buy = (shf(ups) > 0) & (dns > 0); sell = (shf(dns) > 0) & (ups > 0)
    buy[:start + 1] = False; sell[:start + 1] = False
    return buy, sell


# =====================================================================================
# EA
# =====================================================================================
def X21032(D, c):   # FullDump（H1，对冲账户每个信号各开一单）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    C, O, Hh, Ll = B["c"], B["o"], B["h"], B["l"]; dep = 6
    r_cl, _, _ = rsi_mt5_state(C.astype(float), 14); r0 = rsi_open(C, O, 14)
    mid_c, up_c, lo_c = bands(C, 20, 2.0)
    mid0, up0, lo0 = bands_open(C, O, 20, 2.0)
    # shift 0..5：shift 0 = 开盘值，shift 1..5 = 前 5 根收盘值
    rs = np.vstack([r0] + [shf(r_cl, q) for q in range(1, dep)])
    los = np.vstack([lo0] + [shf(lo_c, q) for q in range(1, dep)])
    ups = np.vstack([up0] + [shf(up_c, q) for q in range(1, dep)])
    with np.errstate(invalid="ignore"):
        b1 = (rs < 30).any(0); s1 = (rs > 70).any(0)
        # 源码字面是「当前 Ask ≤ 第 i 根下轨」（i=0..5），要求现价同时 ≥ 当前中轨，合成数据上 0 次成立 → 按注释原意改成
        # 「第 i 根的价格碰到第 i 根下轨」：shift 0 用开盘价，shift 1..5 用该根最低/最高价（见 rules）
        lows = np.vstack([O] + [shf(Ll, q) for q in range(1, dep)]); highs = np.vstack([O] + [shf(Hh, q) for q in range(1, dep)])
        b2 = (lows <= los).any(0); s2 = (highs >= ups).any(0)
        b3 = O >= mid0; s3 = O <= mid0
    lowest = np.minimum(shf(rmin(Ll, dep - 1)), O); highest = np.maximum(shf(rmax(Hh, dep - 1)), O)
    bk = b1 & b2 & b3; sk = s1 & s2 & s3; bk[:60] = False; sk[:60] = False
    # 第 k 根开盘判断 → 放到 k−1；止损止盈价也按 k 算
    slb = lowest - 10 * shf(P); tpb = up0 + 10 * shf(P); sls = highest + 10 * shf(P); tps = lo0 - 10 * shf(P)

    def stf(slv, tpv):
        def f(j, d, e):
            sl, tp = slv[j + 1], tpv[j + 1]
            if not (np.isfinite(sl) and np.isfinite(tp)): return None
            if d > 0 and (sl >= e or tp <= e): return None
            if d < 0 and (sl <= e or tp >= e): return None
            return sl, tp, 0.0, 0.0, 0.0
        return f
    z = np.zeros(len(C), bool); ea = "mt5_21032_FullDump"
    eL = np.where(at_open(bk), 1, 0); eS = np.where(at_open(sk), -1, 0)
    return (book(D, B, eL, z, z, stf(slb, tpb), c, ea, "H1", overlap=True, bk=4, lvl=up0, inc_s=True) +
            book(D, B, eS, z, z, stf(sls, tps), c, ea, "H1", overlap=True, bk=4, lvl=lo0, inc_s=True))


def X1392(D, c):   # Exp_MultiTrend_Signal_KVN（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_multitrend_signal_kvn(B)
    last = pd.Series(np.where(up, 1.0, np.where(dn, -1.0, np.nan))).ffill().shift(1).to_numpy()
    bo = up & (last < 0); so = dn & (last > 0)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, bo, exl, so, exs, P, c, "mt5_1392_MultiTrend_Signal_KVN", tf, warm=150 + 14 + 1 + 4)


def X21759(D, c):   # RSI_Expert（H1，对冲账户每个信号各开一单）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    r = rsi_mt5(B["c"].astype(float), 14); r1 = shf(r)
    with np.errstate(invalid="ignore"):
        buy = (r > 20) & (r1 < 20); sell = ~buy & (r < 60) & (r1 > 60)
    buy[:20] = False; sell[:20] = False
    ent = np.where(buy, 1, np.where(sell, -1, 0))

    def f(j, d, e): return 0.0, e + d * 60 * P[j], 15 * P[j], 5 * P[j], 0.0
    return book(D, B, ent, sell, buy, f, c, "mt5_21759_RSI_Expert", "H1", overlap=True)


def X21616(D, c):   # Freeman（H1，多空各自单仓，加仓/锁仓手数忽略）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    C, O = B["c"].astype(float), B["o"].astype(float)
    # shift 1 = 收盘值（j），shift 0 = 第 k 根开盘值；源码数组没设成序列，[0]=shift1、[1]=shift0（照字面）
    ma5_1 = sma(C, 5); ma9_1 = sma(C, 9); ma5_0 = sma_open(C, O, 5); ma9_0 = sma_open(C, O, 9)
    r15_1 = shf(rsi_mt5(C, 15)) ; r20_1 = shf(rsi_mt5(C, 20))   # 第 k 根时 shift1 = 第 k−1 根
    r15_0 = rsi_open(C, O, 15); r20_0 = rsi_open(C, O, 20); r14_0 = rsi_open(C, O, 14)
    m5_1 = shf(ma5_1); m9_1 = shf(ma9_1)
    with np.errstate(invalid="ignore"):
        b2 = (r20_0 < 34) & (r20_1 > r20_0) & (r14_0 < 68) & (m9_1 > ma9_0)
        b1 = (r15_0 < 34) & (r15_1 > r15_0) & (r14_0 < 70) & (m5_1 > ma5_0)
        s2 = (r20_0 > 68) & (r20_1 < r20_0) & (r14_0 > 34) & (m9_1 < ma9_0)
        s1 = (r15_0 > 70) & (r15_1 < r15_0) & (r14_0 > 34) & (m5_1 < ma5_0)
    bk = b1 | b2; sk = s1 | s2; bk[:40] = False; sk[:40] = False
    # ATR(5) shift 0：前 4 根 TR + 本根开盘时 TR（= |O − 上一收盘|）
    trv = nz(tr(B)); a0 = (shf(rsum(trv, 4)) + np.abs(O - shf(C))) / 5
    Pp = shf(P)

    def f(j, d, e):
        a = a0[j + 1]
        if not np.isfinite(a) or a <= 0: return None
        sl = e - d * 14 * a; tp = e + 2 * a if d > 0 else e - 14 * a   # 空单止盈源码误用 SLFactor（照字面）
        return sl, tp, 5 * Pp[j + 1], 5 * Pp[j + 1], 0.0
    z = np.zeros(len(C), bool); ea = "mt5_21616_Freeman"
    return (book(D, B, np.where(at_open(bk), 1, 0), z, z, f, c, ea, "H1") +
            book(D, B, np.where(at_open(sk), -1, 0), z, z, f, c, ea, "H1"))


def X21679(D, c):   # Forex Fraus M1（M1 K 线，对冲账户每个信号各开一单）
    B = bars(D, MIN); P = tf_points(D, B, "M1")
    O, Hh, Ll = B["o"].astype(float), B["h"].astype(float), B["l"].astype(float); n = 360
    hh = np.maximum(shf(rmax(Hh, n - 1)), O); ll = np.minimum(shf(rmin(Ll, n - 1)), O)
    with np.errstate(invalid="ignore", divide="ignore"):
        w = np.where(hh != ll, -100 * (hh - O) / (hh - ll), np.nan)
    hr = srv_hour(B["t"])
    ok = (hr >= 7) & (hr <= 16)
    bk = ok & (w < -99.9); sk = ok & ~bk & (w > -0.1); bk[:n + 5] = False; sk[:n + 5] = False
    eb = at_open(bk); es = at_open(sk); ent = np.where(eb, 1, np.where(es, -1, 0))
    Pp = shf(P)

    def f(j, d, e):
        p = Pp[j + 1]
        return e - d * 50 * p, e + d * 150 * p, 1 * p, 1 * p, 0.0
    return book(D, B, ent, es, eb, f, c, "mt5_21679_Forex_Fraus_M1", "M5", overlap=True)


def X21672(D, c):   # 1H EUR_USD（H1，对冲账户每个信号各开一单）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    C, O, Hh, Ll = (B[k].astype(float) for k in ("c", "o", "h", "l"))
    mm, _ = macd(C, 12, 26, 9)
    m1, m2, m3, m4 = shf(mm, 1), shf(mm, 2), shf(mm, 3), shf(mm, 4)       # 第 k 根时 shift 1..4
    f0 = sma_open(C, O, 10); s0 = sma_open(C, O, 100)
    h1, h2, l1, l2 = shf(Hh, 1), shf(Hh, 2), shf(Ll, 1), shf(Ll, 2)
    with np.errstate(invalid="ignore"):
        bk = ((m1 > m2) & (m2 < m3) & (f0 > s0) & (O > h1) & (m2 < 0)) | ((m2 > m3) & (m3 < m4) & (f0 > s0) & (O > h2) & (m3 < 0))
        sk = ((m1 < m2) & (m2 > m3) & (f0 < s0) & (O < l1) & (m2 > 0)) | ((m2 < m3) & (m3 > m4) & (f0 < s0) & (O < l2) & (m3 > 0))
    bk[:110] = False; sk[:110] = False
    Pp = shf(P)

    def f(j, d, e):
        p = Pp[j + 1]; return e - d * 150 * p, e + d * 150 * p, 5 * p, 5 * p, 0.0
    z = np.zeros(len(C), bool); ea = "mt5_21672_1H_EUR_USD"
    return (book(D, B, np.where(at_open(bk), 1, 0), z, z, f, c, ea, "H1", overlap=True) +
            book(D, B, np.where(at_open(sk), -1, 0), z, z, f, c, ea, "H1", overlap=True))


def X1109(D, c):   # Exp_BuySell（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    rise, fall = ind_buysell(B)
    bo = rise & np.r_[False, fall[:-1]]
    so = fall & np.r_[False, rise[:-1]]
    return exp_net(D, B, bo, fall, so, rise, P, c, "mt5_1109_BuySell", tf, warm=14 + 60 + 1 + 3 + 1)


def X23061(D, c):   # FT CCI MA（H1，对冲账户每个信号各开一单；服务器 5:00–9:59 平掉全部）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    C = B["c"].astype(float)
    ma_ = lwma_fast((B["h"] + B["l"] + 2 * C) / 4, 200); cc = cci_x((B["h"] + B["l"] + C) / 3, 14)
    hr_next = srv_hour(B["t"] + H)                       # 第 j+1 根开盘的服务器小时
    trade = (hr_next >= 10) | (hr_next < 5)
    with np.errstate(invalid="ignore"):
        b = ((C > ma_) & (cc < -100)) | ((C < ma_) & (cc < -200))
        s = ~b & (((C < ma_) & (cc > 100)) | ((C > ma_) & (cc > 200)))
    b &= trade; s &= trade; b[:210] = False; s[:210] = False
    ent = np.where(b, 1, np.where(s, -1, 0)); closeall = ~trade

    def f(j, d, e): return e - d * 150 * P[j], e + d * 150 * P[j], 0.0, 0.0, 0.0
    return book(D, B, ent, closeall, closeall, f, c, "mt5_23061_FT_CCI_MA", "H1", overlap=True)


def X1189(D, c):   # Exp_JBrainSig1_UltraRSI（H4，Composition 模式）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up1, dn1 = ind_jbraintrend1sig(B)
    st1 = pd.Series(np.where(dn1, -1.0, np.where(up1, 1.0, np.nan))).ffill().to_numpy()   # 最近一根箭头（含本根），同根先看卖
    bo1 = up1; so1 = dn1; sc1 = st1 == 1; bc1 = st1 == -1
    bu, be = ind_ultrarsi(B)
    with np.errstate(invalid="ignore"):
        sc2 = bu > be; bc2 = be > bu
        bo2 = sc2 & (shf(bu) <= shf(be)); so2 = bc2 & (shf(be) <= shf(bu))
    bo = (bo1 & sc2) | (bo2 & sc1); so = (so1 & bc2) | (so2 & bc1)
    return exp_net(D, B, bo, bc1 & bc2, so, sc1 & sc2, P, c, "mt5_1189_JBrainSig1_UltraRSI", tf, warm=78)


@njit(cache=False)
def _tmlm(o, h, l, first, cond_b, cond_s, P, cap_min, sl_p, tp_p, be_p, maxhold):
    """Trend Me Leave Me 状态机：cmd=−1/买 时只许做多，cmd=卖 时只许做空；止盈出场 → 同方向，止损出场 → 换方向。
    保本只在新 K 线开盘那一笔检查。返回 (s, m, d, e, px, why) 数组。"""
    nb = len(first); n = len(o); res = np.zeros((nb, 6)); cnt = 0; cmd = 1; free_at = 0
    lvl = np.zeros(nb)
    for j in range(nb - 1):
        s = first[j + 1]
        if s < free_at: continue
        d = 0
        if cmd == 1 and cond_b[j]: d = 1
        elif cmd == -1 and cond_s[j]: d = -1
        if d == 0: continue
        p = P[j]
        if not np.isfinite(p): continue
        e = o[s]; sl = e - d * sl_p * p; tp = e + d * tp_p * p
        cap = min(s + maxhold, n)
        bi = j + 2; m = s; px = 0.0; why = 0; done = False
        for m in range(s, cap):
            if bi < nb and m == first[bi]:
                if d * (o[m] - e) > be_p * p and sl != e: sl = e
                bi += 1
            if d > 0:
                if l[m] <= sl:
                    px = sl if o[m] > sl else o[m]; why = 1; done = True; break
                if h[m] >= tp:
                    px = tp if o[m] < tp else o[m]; why = 2; done = True; break
            else:
                if h[m] >= sl:
                    px = sl if o[m] < sl else o[m]; why = 1; done = True; break
                if l[m] <= tp:
                    px = tp if o[m] > tp else o[m]; why = 2; done = True; break
        if not done:
            m = cap if cap < n else n - 1; px = o[m]; why = 0
        res[cnt, 0] = s; res[cnt, 1] = m; res[cnt, 2] = d; res[cnt, 3] = e; res[cnt, 4] = px; res[cnt, 5] = why; cnt += 1
        if why == 1: cmd = -d
        elif why == 2: cmd = d
        free_at = m + 1
    return res[:cnt]


def X19951(D, c):   # Trend Me Leave Me（H1）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    sar = psar(B["h"], B["l"], 0.02, 0.2); ad = adx_mt5(B, 14)[0]; C = B["c"]
    with np.errstate(invalid="ignore"):
        cb = (sar < C) & (ad < 20); cs = (sar > C) & (ad < 20)
    cb[:40] = False; cs[:40] = False
    r = _tmlm(D["o"], D["h"], D["l"], B["first"], cb, cs, np.asarray(P, float), 0, 50.0, 180.0, 5.0, MAXHOLD_MIN)
    return [rec(D, "mt5_19951_Trend_Me_Leave_Me", c, "H1", int(x[0]), int(x[1]), int(x[2]), x[3], x[4], int(x[5])) for x in r]


def X1216(D, c):   # Exp_MA_Rounding_Channel（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_ma_rounding_channel(B, P)
    C = B["c"].astype(float); up1, dn1, c1 = shf(up), shf(dn), shf(C)
    ch = (up != 0) & (dn != 0)
    with np.errstate(invalid="ignore"):
        bo = ch & (C > up) & ((up1 == 0) | (c1 <= up1))
        so = ch & (C < dn) & ((dn1 == 0) | (c1 >= dn1))
        sc = ch & (C > up); bc = ch & (C < dn)
        # 本根没有通道：往前找最近一根有通道（上轨非 0）的，按它的上下轨判断
        lu = pd.Series(np.where(up != 0, up, np.nan)).ffill().shift(1).to_numpy()
        ld = pd.Series(np.where(up != 0, dn, np.nan)).ffill().shift(1).to_numpy()
        sc = sc | (~ch & (C > lu)); bc = bc | (~ch & (C < ld))
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1216_MA_Rounding_Channel", tf, warm=12 + 3 + 3 + 1)


def X20493(D, c):   # EMA_WMA v2（H1）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    O = B["o"].astype(float)
    e = ema(O, 28); w = lwma_fast(O, 8)                    # 开盘价上的均线，shift 0 在开盘时已确定
    with np.errstate(invalid="ignore"):
        bk = (e < w) & (shf(e) > shf(w)); sk = (e > w) & (shf(e) < shf(w))
    bk[:40] = False; sk[:40] = False
    eb = at_open(bk); es = at_open(sk); ent = np.where(eb, 1, np.where(es, -1, 0))
    Pp = shf(P)

    def f(j, d, e_): return e_ - d * 50 * Pp[j + 1], e_ + d * 50 * Pp[j + 1], 0.0, 0.0, 0.0
    return book(D, B, ent, es, eb, f, c, "mt5_20493_EMA_WMA_v2", "H1")


def X1188(D, c):   # Exp_AdaptiveRenko（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    u, d = ind_adaptive_renko(B, P)
    bo = u & ~np.r_[False, u[:-1]]; so = d & ~np.r_[False, d[:-1]]
    return exp_net(D, B, bo, d, so, u, P, c, "mt5_1188_AdaptiveRenko", tf, warm=10 + 3 + 1 + 2)


def X1068(D, c):   # Exp_3Parabolic（H6/H3 方向过滤 + H1 SAR 翻转）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    sar3 = psar(B["h"], B["l"], 0.02, 0.2); C = B["c"]
    flags = []
    for ms in (6 * H, 3 * H):
        Bb = bars(D, ms, SRV); sb = psar(Bb["h"], Bb["l"], 0.02, 0.2)
        k = last_closed(Bb, ms, B, H); kk = np.clip(k, 0, None)
        with np.errstate(invalid="ignore"):
            flags.append((np.where(k >= 0, sb[kk] < Bb["c"][kk], False), np.where(k >= 0, sb[kk] > Bb["c"][kk], False)))
    with np.errstate(invalid="ignore"):
        upn = sar3 < C; dnn = sar3 > C
        bo = flags[0][0] & flags[1][0] & np.r_[False, dnn[:-1]] & upn
        so = flags[0][1] & flags[1][1] & np.r_[False, upn[:-1]] & dnn
    return exp_net(D, B, bo, dnn, so, upn, P, c, "mt5_1068_3Parabolic", "H1", warm=10)


@njit(cache=False)
def _ivan(o, h, l, cm, first, c1, c2, c13, sm_prev, P, maxhold):
    """Ivan：多空两个槽（对冲账户，同向加仓省略）。每根开盘按 CCI100/CCI13 的开盘值更新全局方向并开仓；
    逐分钟：止损检查，然后按当前价重算 SMMA36（上一根 SMMA ×35 + 当前价）/36 做保本（浮盈 > 5 点 → 开仓价）或止损跟到均线（均线比止损好 10 点以上）。
    反向穿回 ±100 → 全平；止损出场后置 closeAll，下一根没有开仓信号时全平。"""
    nb = len(first); n = len(o); res = np.zeros((4 * nb, 6)); cnt = 0
    gB = False; gS = False; closeAll = False
    act = np.zeros(2, np.bool_); ps = np.zeros(2, np.int64); pe = np.zeros(2); psl = np.zeros(2)
    for k in range(1, nb):
        a = first[k]; bend = first[k + 1] if k + 1 < nb else n
        p = P[k - 1]
        if not np.isfinite(p): p = 0.0
        # ---- 新 K 线开盘：先信号 ----
        res_sig = 0
        if np.isfinite(c1[k]) and np.isfinite(c2[k]) and np.isfinite(c13[k]):
            if (c2[k] > 100 and c1[k] < 100) or (c2[k] < -100 and c1[k] > -100):
                gB = False; gS = False; closeAll = True; res_sig = 0
            elif c1[k] > 100 and not gB:
                gB = True; gS = False; closeAll = False; res_sig = 1
            elif c1[k] < -100 and not gS:
                gB = False; gS = True; closeAll = False; res_sig = -1
            elif gB and c13[k] < -100: res_sig = 1
            elif gS and c13[k] > 100: res_sig = -1
        ma0 = (sm_prev[k] * 35 + o[a]) / 36
        if res_sig != 0 and p > 0 and np.isfinite(ma0):
            sl_slot = 0 if res_sig > 0 else 1
            if not act[sl_slot]:
                if res_sig > 0 and ma0 <= o[a] and o[a] - ma0 >= 50 * p:
                    act[0] = True; ps[0] = a; pe[0] = o[a]; psl[0] = ma0
                if res_sig < 0 and ma0 >= o[a] and ma0 - o[a] >= 50 * p:
                    act[1] = True; ps[1] = a; pe[1] = o[a]; psl[1] = ma0
        elif res_sig == 0 and closeAll:
            for q in range(2):
                if act[q] and ps[q] < a:
                    d = 1 if q == 0 else -1
                    res[cnt, 0] = ps[q]; res[cnt, 1] = a; res[cnt, 2] = d; res[cnt, 3] = pe[q]; res[cnt, 4] = o[a]; res[cnt, 5] = 0; cnt += 1
                    act[q] = False
            closeAll = False
        # ---- 本根内逐分钟 ----
        for m in range(a, bend):
            for q in range(2):
                if not act[q]: continue
                d = 1 if q == 0 else -1; e = pe[q]; sl = psl[q]
                hit = False; px = 0.0; why = 0
                if m - ps[q] >= maxhold:
                    hit = True; px = o[m]; why = 0
                elif d > 0 and sl > 0 and l[m] <= sl:
                    hit = True; px = sl if o[m] > sl else o[m]; why = 1
                elif d < 0 and sl > 0 and h[m] >= sl:
                    hit = True; px = sl if o[m] < sl else o[m]; why = 1
                if hit:
                    res[cnt, 0] = ps[q]; res[cnt, 1] = m; res[cnt, 2] = d; res[cnt, 3] = e; res[cnt, 4] = px; res[cnt, 5] = why; cnt += 1
                    act[q] = False
                    if why == 1: closeAll = True
                    continue
                pc = cm[m]; mac = (sm_prev[k] * 35 + pc) / 36
                if not np.isfinite(mac) or p <= 0: continue
                if d > 0:
                    if mac > pc: continue
                    if sl < e and e + 5 * p < pc:
                        psl[q] = e; continue
                    if mac - 10 * p > sl: psl[q] = mac
                else:
                    if mac < pc: continue
                    if sl > e and e - 5 * p > pc:
                        psl[q] = e; continue
                    if sl != 0.0 and mac + 10 * p < sl: psl[q] = mac
    for q in range(2):
        if act[q]:
            d = 1 if q == 0 else -1
            res[cnt, 0] = ps[q]; res[cnt, 1] = n - 1; res[cnt, 2] = d; res[cnt, 3] = pe[q]; res[cnt, 4] = o[n - 1]; res[cnt, 5] = 0; cnt += 1
    return res[:cnt]


def X17706(D, c):   # Ivan（H1，对冲账户，加仓省略）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    C, O = B["c"].astype(float), B["o"].astype(float)
    c1 = cci_open(C, O, 100); c2 = shf(cci_x(C, 100)); c13 = cci_open(C, O, 13)
    sm = shf(smma(C, 36)); sm[:40] = np.nan; c1[:110] = np.nan
    r = _ivan(D["o"], D["h"], D["l"], D["c"], B["first"], c1, c2, c13, sm, np.asarray(P, float), MAXHOLD_MIN)
    out = [rec(D, "mt5_17706_Ivan", c, "H1", int(x[0]), int(x[1]), int(x[2]), x[3], x[4], int(x[5])) for x in r]
    out.sort(key=lambda z: z["s"])
    return out


def X1279(D, c):   # Exp_AsimmetricStochNR（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    st, sg = ind_asimmetric_stoch_nr(B, P)
    with np.errstate(invalid="ignore"):
        up = st > sg; dn = st < sg
        bo = up & (shf(st) < shf(sg)); so = dn & (shf(st) > shf(sg))
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1279_AsimmetricStochNR", tf, warm=12 + 3 + 7 + 1 + 2 + 1)


def X2183(D, c):   # Exp_Slow-Stoch（H4，twist 模式）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_slow_stoch(B)
    return slope_net(D, B, v, P, c, "mt5_2183_Slow-Stoch", tf, warm=5 + 3 + 3 + 30 + 3 + 1)


def X1654(D, c):   # Exp_F2a_AO（H12 信号，D1 上一根阴阳过滤）
    tf = "H12"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_f2a_ao(B)
    Bd = bars(D, DAY, SRV); k = last_closed(Bd, DAY, B, 12 * H); kk = np.clip(k, 0, None)
    trend = np.where(k >= 0, Bd["c"][kk] - Bd["o"][kk], 0.0)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up & (trend > 0), exl, dn & (trend < 0), exs, P, c, "mt5_1654_F2a_AO", tf, warm=144 + 3 + 9 + 1)


def X11214(D, c):   # Exp_TSI_MACD（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    t, s = ind_tsi_macd(B)
    return cross_net(D, B, t, s, P, c, "mt5_11214_TSI_MACD", tf, warm=30)


def X1071(D, c):   # Exp_BBSqueeze（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    lr = ind_bbsqueeze_lreg(B)
    with np.errstate(invalid="ignore"):
        pos = lr > 0; neg = lr < 0
    bo = pos & np.r_[False, neg[:-1]]; so = neg & np.r_[False, pos[:-1]]
    return exp_net(D, B, bo, neg, so, pos, P, c, "mt5_1071_BBSqueeze", tf, warm=45)


def X18824(D, c):   # Trade in Channel（H1）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    Hh, Ll, C = (B[k].astype(float) for k in ("h", "l", "c")); n = 20
    R = rmax(Hh, n); Rp = shf(R); S = rmin(Ll, n); Sp = shf(S); piv = (R + S + C) / 3
    with np.errstate(invalid="ignore"):
        ob = ((Hh >= R) & (R == Rp)) | ((C < R) & (R == Rp) & (C > piv))        # 「isOpenBuy」→ 开空
        os_ = ((Ll <= S) & (S == Sp)) | ((C > S) & (S == Sp) & (C < piv))       # 「isOpenSell」→ 开多
        exl = (Hh >= R) & (R == Rp); exs = (Ll <= S) & (S == Sp)
    ob[:30] = False; os_[:30] = False
    ent = np.where(ob, -1, np.where(os_, 1, 0))
    a4 = atr(B, 4)

    def f(j, d, e):
        sl = (R[j] + a4[j]) if d < 0 else (S[j] - a4[j])
        if not np.isfinite(sl) or (d > 0 and sl >= e) or (d < 0 and sl <= e): return None
        return sl, 0.0, 0.0, 0.0, 30 * P[j]
    return book(D, B, ent, exl, exs, f, c, "mt5_18824_Trade_in_Channel", "H1", bk=1, block_after_exit=True)


def X2288(D, c):   # Exp_AFIRMA（H4，ARMA 线开盘重算）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    a1, a2, a3 = afirma_open(B)
    with np.errstate(invalid="ignore"):
        rise = a2 < a1; fall = a2 > a1
        bk = rise & (a3 > a2); sk = fall & (a3 < a2)
    bo, bc, so, sc = at_open(bk), at_open(fall), at_open(sk), at_open(rise)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_2288_AFIRMA", tf, warm=21 + 3 + 1)


def X1204(D, c):   # Exp_ColorX2MA-Parabolic（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_colorx2ma_parabolic(B, P)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, c, "mt5_1204_ColorX2MA-Parabolic", tf, warm=12 + 30 + 2 + 3 + 1)


FUNCS = [X21032, X1392, X21759, X21616, X21679, X21672, X1109, X23061, X1189, X19951, X1216, X20493, X1188, X1068,
         X17706, X1279, X2183, X1654, X11214, X1071, X18824, X2288, X1204]
