# -*- coding: utf-8 -*-
"""第 57 批：list_57.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_57.md，30 个的去留见 triage_57.json。
本批来自第三阶段复查（原分类：马丁/网格/加仓、多品种等误排除）。一半是 Kositsin 的 Exp_ 系列（TradeAlgorithms.mqh，净额账户），
一半是 barabashkakvn 移植的 MT5 EA 和 2026 年的新 EA。每个自定义指标翻成一个 ind_* 函数，EA 函数调用它；
Kositsin 平滑库用 smooth.py（SM.xma / SM.sma / SM.ema / SM.jjma / SM.stddev / SM.momentum），不自己重写。
Exp_ 账本、MT5 RSI/WPR/DeMarker/Stoch 口径、LeManTrend / XMA_Ichimoku / BlauErgodicMDI 的写法照 r130/r128 各批 funcs 复制。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑一律写 SM.xxx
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
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进/平）。"""
    c = np.asarray(cond)
    return np.r_[c[1:], np.zeros(1, dtype=c.dtype)]


def nz(x): return np.nan_to_num(np.asarray(x, float), nan=0.0)
def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def shf(x, k=1):
    """k > 0：往后移 k 根（第 j 根取 j−k）；k < 0：取 j+|k|（只用于确认分形右侧，调用处保证只读已收盘 K 线）。"""
    x = np.asarray(x, float)
    if k >= 0: return sh(x, k) if k > 0 else x.copy()
    return np.r_[x[-k:], np.full(-k, np.nan)]


def srv_hour(t):
    """服务器时间（UTC+2）的小时。"""
    return ((np.asarray(t) + SRV) // H) % 24


def srv_min_of_day(t):
    return ((np.asarray(t) + SRV) // MIN) % 1440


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


TFMS = {"M15": 15 * MIN, "M30": 30 * MIN, "H1": H, "H2": 2 * H, "H3": 3 * H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H,
        "H12": 12 * H, "D1": DAY}


def tf_bars(D, tf):
    """M15/M30/H1/H4 按 eng 默认（UTC 整点）；H2/H3/H6/H8/H12 按服务器零点对齐；D1 按服务器日。"""
    if tf == "D1":
        return bars(D, DAY, SRV)
    if tf in ("H2", "H3", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）的价格：M15/M30/H1/H4 = ATR14/PTS；D1 = 该日线收盘前最后一根已收盘 H1 的 ATR14/12；
    H2/H3/H6/H8/H12 = 最后一根已收盘 H4 的 ATR14/25。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    if tf == "D1":
        Bb = bars(D, H); a = atr(Bb, 14) / PTS["H1"]; ms = H
    else:
        Bb = bars(D, 4 * H); a = atr(Bb, 14) / PTS["H4"]; ms = 4 * H
    idx = np.searchsorted(Bb["t"] + ms, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, a[np.clip(idx, 0, None)], np.nan)


def _clean(a, warm):
    a = np.asarray(a, bool).copy(); a[:warm] = False; return a


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ 1000/2000 ÷10）。"""
    bo, so, bc, sc = (_clean(x, warm) for x in (bo, so, bc, sc))
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf)


def cross_flags(a, b):
    """两线型（CopyBuffer 2 根）：a[j] > b[j] → 平空，且 a[j−1] ≤ b[j−1] → 开多；a[j] < b[j] → 平多，且 a[j−1] ≥ b[j−1] → 开空。
    返回 (开多, 平多, 开空, 平空)。"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    with np.errstate(invalid="ignore"):
        up = a > b; dn = a < b
        bo = up & (shf(a) <= shf(b)); so = dn & (shf(a) >= shf(b))
    return bo, dn, so, up


def slope_flags(v, strict_prev=True):
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] < v[j−2]（strict）或 ≤（非 strict）→ 开多；对称。"""
    v = np.asarray(v, float); v0, v1 = shf(v, 2), shf(v, 1)
    with np.errstate(invalid="ignore"):
        rise = v1 < v; fall = v1 > v
        if strict_prev:
            bo = rise & (v0 > v1); so = fall & (v0 < v1)
        else:
            bo = rise & (v0 >= v1); so = fall & (v0 <= v1)
    return bo, fall, so, rise


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = np.asarray(up, bool); dn = np.asarray(dn, bool)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


# ---------------- 通用逐分钟模拟（止损止盈 + 逐笔带步长移动止损 + 新 K 线开盘的移动止损/平仓条件） ----------------
@njit(cache=False)
def simx(o, h, l, s, cap, d, e, sl, tp, T, S, first, b0, BT, BS, ocond, othr, skip_tp_first):
    """从第 s 分钟（第 b0 根 K 线内）开始管理一笔价格 e 的单。
    T>0：逐分钟 MT5 式移动止损（浮盈 > T+S 且止损落后超过 T+S → 止损 = 最优价 ∓ T；先判出场再按本分钟高/低点更新）。
    之后每根 K 线开盘那一分钟（first[b]，b > b0）先做：ocond[b] 且 浮盈(开盘价) > othr[b] → 按开盘价平（原因 0）；
    BT>0：开盘价浮盈 > BT+BS 且止损落后超过 BT+BS → 止损 = 开盘价 ∓ BT。skip_tp_first：成交那一分钟只认止损。
    返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    nb = len(first); bi = b0 + 1; use_o = len(ocond) > 0
    for m in range(s, cap):
        if bi < nb and m == first[bi]:
            px = o[m]
            if use_o and ocond[bi] and d * (px - e) > othr[bi]:
                return m, px, 0
            if BT > 0:
                if d > 0 and px - e > BT + BS and sl < px - (BT + BS): sl = px - BT
                if d < 0 and e - px > BT + BS and (sl <= 0 or sl > px + (BT + BS)): sl = px + BT
            bi += 1
        first_m = skip_tp_first and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first_m) else o[m]), 1
            if (not first_m) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if T > 0 and h[m] - e > T + S and sl < h[m] - (T + S): sl = h[m] - T
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first_m) else o[m]), 1
            if (not first_m) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if T > 0 and e - l[m] > T + S and (sl <= 0 or sl > l[m] + (T + S)): sl = l[m] + T
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def bookx(D, B, ent, exl, exs, stopf, c, ea, tf, overlap=False, block_after_exit=False, ocondL=None, ocondS=None,
          othr=None, maxhold=MAXHOLD_MIN):
    """通用账本：ent[j]=±1 第 j 根收盘信号、j+1 开盘进；exl/exs 平多/平空布尔数组（第 j 根收盘出、j+1 开盘平）。
    stopf(j, d, e) → (止损价, 止盈价, T, S, BT, BS) 或 None（不下单）。ocondL/ocondS[b]：第 b 根开盘的平多/平空条件（再加浮盈 > othr[b]）。
    block_after_exit=True：信号平仓那根开盘不再开新单。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    empty_b = np.zeros(0, np.bool_); empty_f = np.zeros(0)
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
        sl, tp, T, S, BT, BS = r
        if not all(np.isfinite(v) for v in r): continue
        oc = (ocondL if d > 0 else ocondS)
        if oc is None:
            ocb, oth = empty_b, empty_f
        else:
            ocb, oth = np.asarray(oc, np.bool_), np.asarray(othr, float)
        m, px, why = simx(o, h, l, s, cap, d, o[s], sl, tp, T, S, first, j + 1, BT, BS, ocb, oth, False)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why))
        free_at = m + 1 if (why != 0 or block_after_exit) else m
    return out


# =====================================================================================
# MT5 内置指标口径（照 r130 第 41/43 批）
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


def demarker_mt5(B, n):
    """MT5 DeMarker.mq5：DeMax = max(H−H[−1],0)，DeMin = max(L[−1]−L,0)（第 0 根为 0），各取 n 期 SMA；DeM = a/(a+b)，分母 0 时为 0。"""
    h, l = B["h"], B["l"]
    dmx = np.r_[0.0, np.maximum(np.diff(h), 0)]; dmn = np.r_[0.0, np.maximum(-np.diff(l), 0)]
    a = sma(dmx, n); b = sma(dmn, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(a + b != 0, a / (a + b), 0.0)
    r[~np.isfinite(a)] = np.nan
    return r


def stoch_mt5(B, k=5, d=3, sl=3):
    """MT5 Stochastic.mq5（STO_LOWHIGH，信号线 SMA）：主线 = 100×Σ(C−LL)/Σ(HH−LL)（slowing 根求和），分母为 0 时取 100。"""
    hh = rmax(B["h"], k); ll = rmin(B["l"], k)
    num = pd.Series(B["c"] - ll).rolling(sl).sum().to_numpy(); den = pd.Series(hh - ll).rolling(sl).sum().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        main = np.where(den == 0, 100.0, 100 * num / den)
    main[~np.isfinite(den)] = np.nan
    return main, sma(main, d)


def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / np.where(md == 0, np.nan, 0.015 * md)


def cci_at_open(B, n):
    """新 K 线第一笔时 MT5 iCCI(典型价) 在 shift 0 的值：第 k 根 H=L=C=O[k]，典型价 = O[k]，前 n−1 根用已收盘典型价。"""
    tp = (B["h"] + B["l"] + B["c"]) / 3.0; O = B["o"]; N = len(O); out = np.full(N, np.nan)
    if N <= n: return out
    W = np.lib.stride_tricks.sliding_window_view(tp, n - 1)        # W[i] = tp[i .. i+n−2]
    win = np.concatenate([W[:N - n + 1], O[n - 1:, None]], axis=1)  # 第 k=i+n−1 根：tp[k−n+1..k−1] + O[k]
    mu = win.mean(1); md = np.abs(win - mu[:, None]).mean(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[n - 1:] = np.where(md == 0, np.nan, (O[n - 1:] - mu) / (0.015 * md))
    return out


def smma_mt5(x, n):
    """MT5 iMA MODE_SMMA：第 n−1 根 = 前 n 根简单平均，之后 (前值×(n−1)+x)/n。"""
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if len(x) < n: return out
    v = x[:n].mean(); out[n - 1] = v
    for i in range(n, len(x)):
        v = (v * (n - 1) + x[i]) / n; out[i] = v
    return out


# =====================================================================================
# 指标 1：HighsLowsSignal（2314，Robert Hill）
# =====================================================================================
def ind_highslows(B, n=3):
    """第 i 根：最近 n 根（i, i−1, …, i−n+1）每根都比前一根最高更高且最低更高 → 买箭头；
    否则每根都最高更低且最低更低 → 卖箭头（else if，买优先）。箭头值 = 低−3/8 ATR15 / 高+3/8 ATR15（非 0）。"""
    h, l = B["h"], B["l"]
    hh = np.ones(len(h), bool); hl = hh.copy(); lh = hh.copy(); ll = hh.copy()
    for k in range(n):
        a = shf(h, k); b = shf(h, k + 1); c = shf(l, k); d = shf(l, k + 1)
        with np.errstate(invalid="ignore"):
            hh &= a > b; hl &= c > d; lh &= a < b; ll &= c < d
    up = hh & hl; dn = ~up & lh & ll
    up[:15] = False; dn[:15] = False          # 指标从第 min_rates_total−1 = 14 根起算
    return up, dn


# =====================================================================================
# 指标 2：StochasticCGOscillator（2312，Ehlers CG 的随机化）
# =====================================================================================
@njit(cache=False)
def _recount(C, cnt):
    L = len(C); cnt -= 1
    if cnt < 0: cnt = L - 1
    for k in range(L):
        v = k + cnt
        if v > L - 1: v -= L
        C[k] = v
    return cnt


@njit(cache=False)
def _stoch_cg_k(h, l, L):
    n = len(h); st = np.full(n, np.nan); tr = np.full(n, np.nan)
    Price = np.zeros(L); CG = np.zeros(L); V = np.zeros(4)
    C1 = np.arange(L); C2 = np.arange(4); c1 = 1; c2 = 1
    shift = (L + 1.0) / 2.0
    for bar in range(3, n):
        Price[C1[0]] = (h[bar] + l[bar]) / 2.0
        if bar < L:
            c1 = _recount(C1, c1); c2 = _recount(C2, c2)
            continue
        num = 0.0; den = 0.0
        for k in range(L):
            num += (1.0 + k) * Price[C1[k]]; den += Price[C1[k]]
        CG[C1[0]] = (-num / den + shift) if den != 0.0 else 0.0
        hh = CG[C1[0]]; ll = CG[C1[0]]
        for k in range(L):
            t = CG[C1[k]]
            if t > hh: hh = t
            if t < ll: ll = t
        V[C2[0]] = (CG[C1[0]] - ll) / (hh - ll) if hh != ll else 0.0
        s = (4.0 * V[C2[0]] + 3.0 * V[C2[1]] + 2.0 * V[C2[2]] + V[C2[3]]) / 10.0
        st[bar] = 2.0 * (s - 0.5)
        tr[bar] = 0.96 * (st[bar - 1] + 0.02)
        c1 = _recount(C1, c1); c2 = _recount(C2, c2)
    return st, tr


def ind_stoch_cg(B, L=10):
    """StochasticCGOscillator.mq5：环形缓冲照源码（static count=1 起步，第 3、4 根共用一个槽）。
    CG = −Σ(1+k)·中价[k]/Σ中价 + (L+1)/2；Value1 = (CG − L 根最低 CG)/(最高−最低)；
    主线 = 2×((4V0+3V1+2V2+V3)/10 − 0.5)；触发线 = 0.96×(主线[t−1] + 0.02)。返回 (主线, 触发线)。"""
    return _stoch_cg_k(B["h"].astype(float), B["l"].astype(float), int(L))


# =====================================================================================
# 指标 3：LeManTrend / ColorLeManTrend（1354；写法照 r128 第 35 批）
# =====================================================================================
def lemantrend(B, Min=13, Midle=21, Max=34, PeriodEMA=3):
    """HH = Σ(高 − 前 Min/Midle/Max 根最高（不含当根）)，LL = Σ(前 N 根最低 − 低)；
    Bulls = EMA3(HH)、Bears = EMA3(LL)（CMoving_Average EMA，从 start = max(Min,Midle,Max) 那根起步）。"""
    h, l = B["h"], B["l"]
    HH = sum(h - sh(rmax(h, p), 1) for p in (Min, Midle, Max))
    LL = sum(sh(rmin(l, p), 1) - l for p in (Min, Midle, Max))
    st = max(Min, Midle, Max)
    return SM.ema(HH, PeriodEMA, begin=st), SM.ema(LL, PeriodEMA, begin=st)


# =====================================================================================
# 指标 4：StepSto_v1（1414）
# =====================================================================================
@njit(cache=False)
def _stepsto_k(c, A, i0, kf, ks):
    n = len(c); fast = np.full(n, np.nan); slow = np.full(n, np.nan)
    if i0 >= n: return fast, slow
    amax1 = 0.0; amin1 = 999999999.9
    sminMin1 = c[i0]; smaxMin1 = c[i0]; sminMax1 = c[i0]; smaxMax1 = c[i0]; sminMid1 = c[i0]; smaxMid1 = c[i0]
    tMax = 1; tMin = -1; tMid = 1
    lmin = 0.0; lmax = 0.0; lmid = 0.0
    for i in range(i0, n):
        a = A[i]
        amax0 = a if a > amax1 else amax1
        amin0 = a if a < amin1 else amin1
        ssMin = kf * amin0; ssMax = kf * amax0; ssMid = kf * 0.5 * ks * (amax0 + amin0)
        smaxMin0 = c[i] + 2 * ssMin; sminMin0 = c[i] - 2 * ssMin
        smaxMax0 = c[i] + 2 * ssMax; sminMax0 = c[i] - 2 * ssMax
        smaxMid0 = c[i] + 2 * ssMid; sminMid0 = c[i] - 2 * ssMid
        if c[i] > smaxMin1: tMin = 1
        if c[i] < sminMin1: tMin = -1
        if c[i] > smaxMax1: tMax = 1
        if c[i] < sminMax1: tMax = -1
        if c[i] > smaxMid1: tMid = 1
        if c[i] < sminMid1: tMid = -1
        if tMin > 0 and sminMin0 < sminMin1: sminMin0 = sminMin1
        if tMin < 0 and smaxMin0 > smaxMin1: smaxMin0 = smaxMin1
        if tMax > 0 and sminMax0 < sminMax1: sminMax0 = sminMax1
        if tMax < 0 and smaxMax0 > smaxMax1: smaxMax0 = smaxMax1
        if tMid > 0 and sminMid0 < sminMid1: sminMid0 = sminMid1
        if tMid < 0 and smaxMid0 > smaxMid1: smaxMid0 = smaxMid1
        if tMin > 0: lmin = sminMin0 + ssMin
        if tMin < 0: lmin = smaxMin0 - ssMin
        if tMax > 0: lmax = sminMax0 + ssMax
        if tMax < 0: lmax = smaxMax0 - ssMax
        if tMid > 0: lmid = sminMid0 + ssMid
        if tMid < 0: lmid = smaxMid0 - ssMid
        bsmin = lmax - ssMax; bsmax = lmax + ssMax
        fast[i] = (lmin - bsmin) / (bsmax - bsmin) * 100.0
        slow[i] = (lmid - bsmin) / (bsmax - bsmin) * 100.0
        amax1 = amax0; amin1 = amin0
        sminMin1 = sminMin0; smaxMin1 = smaxMin0; sminMax1 = sminMax0; smaxMax1 = smaxMax0
        sminMid1 = sminMid0; smaxMid1 = smaxMid0
    return fast, slow


def ind_stepsto(B, kf=1.0, ks=1.0):
    """StepSto_v1.mq5：ATR10 的「自起算以来最大值/最小值」做三条阶梯线（快 Kfast×ATRmin、慢 Kfast×ATRmax、中 0.5×(max+min)），
    快线 = (linemin − bsmin)/(bsmax − bsmin)×100，慢线 = (linemid − bsmin)/(bsmax − bsmin)×100，bs = linemax ∓ ATRmax。
    从第 min_rates_total = 10 根起算（初值都取那根收盘，趋势 Max +1 / Min −1 / Mid +1）。返回 (快, 慢)。"""
    A = nz(atr(B, 10)); return _stepsto_k(B["c"].astype(float), A, 10, float(kf), float(ks))


# =====================================================================================
# 指标 5：CenterOfGravity（1140）
# =====================================================================================
def ind_cog(B, per=10, sper=3):
    """CenterOfGravity.mq5：Ext1 = SMA10(收) × LWMA10(收) / _Point（_Point 只是缩放，省略）；
    Ext2 = SMA3(Ext1)（begin = Period+1 = 11）。颜色（第 Period+SmoothPeriod+3 = 16 根起）：Ext1 < Ext2 → 2，否则 1。"""
    c = B["c"].astype(float)
    e1 = SM.sma(c, per, begin=0) * SM.lwma(c, per, begin=0)
    e2 = SM.sma(e1, sper, begin=per + 1)
    with np.errstate(invalid="ignore"):
        col = np.where(e1 < e2, 2.0, 1.0)
    col[~(np.isfinite(e1) & np.isfinite(e2))] = np.nan; col[:per + sper + 3] = np.nan
    return col


# =====================================================================================
# 指标 6：XMA_Ichimoku_Channel（1268；中线写法照 r130 第 43 批 ind_xma_ichimoku）
# =====================================================================================
def ind_xma_ichimoku(B, up_p, dn_p, method, length, phase):
    """XMA_Ichimoku：(最近 up_p 根最高 + 最近 dn_p 根最低)/2（含本根，Up_mode=HIGH、Dn_mode=LOW），
    再 XMA；源码 begin = maxbar（倒序）= 正序下标 max(up_p, dn_p)。"""
    mid = (rmax(B["h"], up_p) + rmin(B["l"], dn_p)) / 2.0
    b = max(up_p, dn_p)
    return SM.xma(method, nz(mid), length, phase, begin=b)


def ind_xma_ichimoku_channel(B, up_p=3, dn_p=3, method=0, length=100, phase=15, up_pct=1.0, dn_pct=1.0):
    """XMA_Ichimoku_Channel.mq5：上轨 = (1+1%)×XMA，下轨 = (1−1%)×XMA（PriceShift=0）。返回 (上轨, 下轨)。"""
    x = ind_xma_ichimoku(B, up_p, dn_p, method, length, phase)
    return (1 + up_pct / 100.0) * x, (1 - dn_pct / 100.0) * x


# =====================================================================================
# 指标 7：ColorBBCandles（1152）
# =====================================================================================
def ind_bbcandles(B, n=100, devs=(1.0, 1.5, 2.0, 2.5, 3.0)):
    """ColorBBCandles.mq5：中线 EMA100(收)（CMoving_Average，begin 0），StdDev = CStdDeviation(收, 中线, 100, 1.0, begin = 101)；
    颜色：收 > 上轨5 → 10，> 上4 → 9，> 上3 → 8，> 上2 → 7，> 上1 → 6；< 下5 → 0 … < 下1 → 4；其它（含第 101 根及以前）→ 5。"""
    c = B["c"].astype(float)
    ma = SM.ema(c, n, begin=0); sd = SM.stddev(c, ma, n, 1.0, begin=n + 1)
    col = np.full(len(c), 5.0)
    with np.errstate(invalid="ignore"):
        ok = np.isfinite(sd) & (np.arange(len(c)) > n + 1)
        up = [ma + sd * k for k in devs]; dn = [ma - sd * k for k in devs]
        sig = ok & ((c > up[0]) | (c < dn[0]))
        v = np.full(len(c), np.nan)
        for lvl, k in ((10, 4), (9, 3), (8, 2), (7, 1), (6, 0)):
            v = np.where(np.isnan(v) & (c > up[k]), lvl, v)
        for lvl, k in ((0, 4), (1, 3), (2, 2), (3, 1), (4, 0)):
            v = np.where(np.isnan(v) & (c < dn[k]), lvl, v)
    col = np.where(sig, v, 5.0)
    col[:n + 1] = np.nan
    return col


# =====================================================================================
# 指标 8：Arrows_Curves（1097；状态机照 r128 第 32 批，补上 BuyStop/SellStop 两个缓冲）
# =====================================================================================
@njit(cache=False)
def _arrows_curves_k(h, l, c, SSP, Channel, Ch_Stop, relay):
    n = len(c); buy = np.zeros(n); sell = np.zeros(n); bstop = np.zeros(n); sstop = np.zeros(n)
    up = False; old = False; up2 = False; old2 = False
    start = SSP + relay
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
        if up2 != old2 and up2: bstop[i] = smax2
        if up2 != old2 and (not up2): sstop[i] = smin2
        old = up; old2 = up2
    return buy, sell, bstop, sstop


def ind_arrows_curves(B, SSP=20, Channel=0, Ch_Stop=30, relay=10):
    """Arrows&Curves.mq5：通道 = 往前错开 relay 根的 SSP 根最高/最低；顺序状态机给 Buy/Sell 箭头和 BuyStop/SellStop 点。
    返回 (Buy≠0, Sell≠0, BuyStop≠0, SellStop≠0)。缓冲编号：0 Sell、1 Buy、2 SellStop、3 BuyStop。"""
    b, s, bs, ss = _arrows_curves_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), SSP, Channel, Ch_Stop, relay)
    return b != 0, s != 0, bs != 0, ss != 0


# =====================================================================================
# 指标 9：ColorBullsBearsEyes（1103）
# =====================================================================================
@njit(cache=False)
def _bbeyes_k(x, i0, gamma):
    n = len(x); out = np.full(n, np.nan); L0 = 0.0; L1 = 0.0; L2 = 0.0; L3 = 0.0
    for i in range(i0, n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        L0 = (1.0 - gamma) * x[i] + gamma * L0A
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
        out[i] = 100.0 * (CU / (CU + CD) if CU + CD != 0 else 0.0)
    return out


@njit(cache=False)
def _bbeyes_sign(col, i0):
    n = len(col); sg = np.zeros(n)
    for i in range(i0, n):
        p = sg[i - 1]; cl = col[i]; v = 0.0
        if p > 0 and cl == 1: v = -2.0
        elif (p <= 0 and cl == 1) or (p < 0 and cl == 0): v = -1.0
        if p < 0 and cl == 2: v = 2.0
        elif (p >= 0 and cl == 2) or (p > 0 and cl == 0): v = 1.0
        sg[i] = v
    return sg


def ind_bbeyes_sign(B, period=13, gamma=0.6, hi=75, lo=25):
    """ColorBullsBearsEyes.mq5（Mode = breakdown2）：x = BullsPower + BearsPower = 高 + 低 − 2×EMA13(收)（MT5 iBulls/BearsPower）；
    Laguerre 四级（gamma 0.6，从第 period = 13 根起，初值 0）→ CU/(CU+CD)×100。颜色：< 25 → 1，> 75 → 2，否则 0（第 31 根起）。
    SignBuffer（缓冲 2）：前值 > 0 且颜色 1 → −2；(前值 ≤ 0 且颜色 1) 或 (前值 < 0 且颜色 0) → −1；前值 < 0 且颜色 2 → +2；
    (前值 ≥ 0 且颜色 2) 或 (前值 > 0 且颜色 0) → +1；其它 0。"""
    x = B["h"] + B["l"] - 2.0 * ema(B["c"], period)
    v = _bbeyes_k(x.astype(float), period, float(gamma))
    with np.errstate(invalid="ignore"):
        col = np.where(v < lo, 1.0, np.where(v > hi, 2.0, 0.0))
    i0 = period + period + 4          # 颜色/Sign 循环从 limit − min_rates_total 起 = 正序第 30 根
    return _bbeyes_sign(col, i0)


# =====================================================================================
# 指标 10：XMA_Range_Bands（1278）
# =====================================================================================
def ind_xma_range_bands(B, m1=0, L1=100, p1=15, m2=4, L2=20, p2=100):
    """XMA_Range_Bands.mq5：中线 = XMA(收, SMA100)，带宽 = XMA(高−低, JJMA20, 相位 100)（都 begin 0）；
    上轨 = 中线 + 带宽，下轨 = 中线 − 带宽（输入 Deviation=2.0 在源码里没被用到）。返回 (上轨, 下轨)。"""
    c = B["c"].astype(float)
    x = SM.xma(m1, c, L1, p1, begin=0); r = SM.xma(m2, (B["h"] - B["l"]).astype(float), L2, p2, begin=0)
    return x + r, x - r


# =====================================================================================
# 指标 11：ColorJVariation（1315）
# =====================================================================================
def ind_jvariation(B, per=12, jlen=3, jph=100):
    """ColorJVariation.mq5（iCustom 默认价 = 收盘，begin 0，MA 方法 SMA）：ma1 = SMA12(价)（begin 0），
    ma2 = SMA12(价 − ma1)（begin 12），ma3 = SMA12(价 − ma2 − ma1)（begin 24），线 = JJMA(ma3, 3, 相位 100)（begin 36）。"""
    c = B["c"].astype(float)
    m1 = SM.sma(c, per, begin=0)
    m2 = SM.sma(c - m1, per, begin=per)
    m3 = SM.sma(c - m2 - m1, per, begin=2 * per)
    return SM.jjma(m3, jlen, jph, begin=3 * per)


# =====================================================================================
# 指标 12：DynamicRS_C（2334）
# =====================================================================================
@njit(cache=False)
def _dynrs_k(h, l, c, L):
    n = len(c); ind = np.zeros(n); col = np.zeros(n)
    f = L
    ind[f - 1] = c[f - 1]; col[f - 1] = 1
    for b in range(f, n):
        cl = 1.0
        if h[b] < h[b - 1] and h[b] < h[b - L] and h[b] < ind[b - 1]:
            ind[b] = h[b]
            cl = 1.0 if col[b - 1] == 2 else 0.0
        elif l[b] > l[b - 1] and l[b] > l[b - L] and l[b] > ind[b - 1]:
            ind[b] = l[b]
            cl = 1.0 if col[b - 1] == 0 else 2.0
        else:
            ind[b] = ind[b - 1]
            cl = col[b - 1]
            if cl == 1:
                if col[b - 2] == 0: cl = 2.0
                if col[b - 2] == 2: cl = 0.0
        col[b] = cl
    col[:f] = np.nan
    return col


def ind_dynamicrs(B, L=5):
    """DynamicRS_C.mq5：线从第 L−1 根 = 收盘起；高 < 前高、< L 根前高、< 前线值 → 线 = 高，颜色 = (前色 2 → 1，否则 0)；
    否则 低 > 前低、> L 根前低、> 前线值 → 线 = 低，颜色 = (前色 0 → 1，否则 2)；否则线不变、颜色沿用，若为 1 则看前前色 0→2、2→0。
    返回颜色缓冲（缓冲 1）。没初始化的颜色缓冲按 0。"""
    return _dynrs_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), int(L))


# =====================================================================================
# 指标 13：StepRSI 类阶梯（ColorMETRO / ColorStepXCCX 共用）
# =====================================================================================
@njit(cache=False)
def _metro_k(x, fast, slow, start):
    """阶梯线：起点 fmin1=smin1=+999999、fmax1=smax1=−999999、趋势 0（第一根两个 if 都成立 → 趋势 −1）。返回 (快线, 慢线)。"""
    n = len(x); L2 = np.full(n, np.nan); L3 = np.full(n, np.nan)
    fmax1 = -999999.0; fmin1 = 999999.0; smax1 = -999999.0; smin1 = 999999.0; ft = 0; st = 0
    for i in range(start, n):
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
        if ft > 0: L2[i] = fmin0 + fast
        if ft < 0: L2[i] = fmax0 - fast
        if st > 0: L3[i] = smin0 + slow
        if st < 0: L3[i] = smax0 - slow
        fmin1 = fmin0; fmax1 = fmax0; smin1 = smin0; smax1 = smax0
    return L2, L3


# =====================================================================================
# 指标 14：BlauCSI（1954）
# =====================================================================================
def ind_blaucsi(B, method=1, XL=1, L1=20, L2=5, L3=3, ph=15, ipc1=1, ipc2=2):
    """BlauCSI.mq5：Mom = 价1[t] − 价2[t−XL+1]（默认 收 − 开，同一根），Range = XL 根内最高 − 最低（默认 高 − 低）；
    两者各做三级 XMA（EMA 20/5/3，begin 都是 0：min_rates_1 = XL−1 = 0，EMA 的 GetStartBars = 0）；
    线 = 100 × XXXMom / XXXRange（分母 0 时 0）。"""
    p1 = SM.price_series(ipc1, B["o"], B["h"], B["l"], B["c"]); p2 = SM.price_series(ipc2, B["o"], B["h"], B["l"], B["c"])
    mom = p1 - shf(p2, XL - 1) if XL > 1 else p1 - p2
    rng = (rmax(B["h"], XL) - rmin(B["l"], XL)) if XL > 1 else (B["h"] - B["l"]).astype(float)
    g = lambda Ln: SM.get_start_bars(method, Ln, ph)
    b1 = XL - 1; b2 = b1 + g(L1); b3 = b2 + g(L2)
    xm = SM.xma(method, nz(mom), L1, ph, begin=b1); xr = SM.xma(method, nz(rng), L1, ph, begin=b1)
    xxm = SM.xma(method, xm, L2, ph, begin=b2); xxr = SM.xma(method, xr, L2, ph, begin=b2)
    x3m = SM.xma(method, xxm, L3, ph, begin=b3); x3r = SM.xma(method, xxr, L3, ph, begin=b3)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(x3r != 0, 100.0 * x3m / x3r, 0.0)


# =====================================================================================
# 指标 15：BlauErgodicMDI（1987；写法照 r130 第 40 批 ind_blau_mdi）
# =====================================================================================
def ind_blau_mdi(B, method=1, L=20, L1=5, L2=3, L3=8, ph=15, ipc=1):
    """BlauErgodicMDI：xprice = XMA(价, 20)；dif = (价 − xprice)/_Point；xdif = XMA(dif, 5)；xxdif = XMA(xdif, 3) = 柱（缓冲 2）；
    xxxdif = XMA(xxdif, 8)（缓冲 1）。begin 逐级加 GetStartBars（EMA 都是 0）。/_Point 只是缩放，这里省略。返回 (柱, 信号)。"""
    price = SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"])
    g = lambda Ln: SM.get_start_bars(method, Ln, ph)
    m1 = g(L); m2 = m1 + g(L1); m3 = m2 + g(L2)
    xp = SM.xma(method, price, L, ph, begin=0)
    dif = price - xp
    xd = SM.xma(method, dif, L1, ph, begin=m1)
    xxd = SM.xma(method, xd, L2, ph, begin=m2)
    xxxd = SM.xma(method, xxd, L3, ph, begin=m3)
    return xxd, xxxd


# =====================================================================================
# 指标 16：DSSBressert（1255）
# =====================================================================================
@njit(cache=False)
def _dss_k(h, l, c, ep, sp):
    n = len(c); k = 2.0 / (1.0 + ep); mit = np.full(n, np.nan); dss = np.full(n, np.nan)
    i0 = sp + 1
    if i0 >= n: return dss, mit
    mit[i0 - 1] = 50.0; dss[i0 - 1] = 50.0
    for i in range(i0, n):
        hh = h[i]; ll = l[i]
        for q in range(1, sp):
            if h[i - q] > hh: hh = h[i - q]
            if l[i - q] < ll: ll = l[i - q]
        if hh != ll:
            M = (c[i] - ll) / (hh - ll) * 100.0
            mit[i] = k * (M - mit[i - 1]) + mit[i - 1]
        else:
            mit[i] = mit[i - 1]
    for i in range(i0, n):
        hh = -1e300; ll = 1e300
        for q in range(0, sp):
            v = mit[i - q]
            if v == v:
                if v > hh: hh = v
                if v < ll: ll = v
        if hh != ll:
            Dv = (mit[i] - ll) / (hh - ll) * 100.0
            dss[i] = k * (Dv - dss[i - 1]) + dss[i - 1]
        else:
            dss[i] = dss[i - 1]
    return dss, mit


def ind_dss_bressert(B, ep=8, sp=13):
    """DSSBressert.mq5：MIT = EMA8 递推((收 − 13 根最低)/(13 根最高 − 最低)×100)，DSS = 同样对 MIT 的 13 根高低再做一次；
    起点第 Sto_period+1 = 14 根，前一根初值 50。源码 MIT 窗口里第 13 根以前的缓冲没初始化，这里跳过；区间为 0（源码会除零）时沿用上一个值。
    返回 (DSS = 缓冲 0, MIT = 缓冲 1)。"""
    return _dss_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), int(ep), int(sp))


# =====================================================================================
# 指标 17：ColorStepXCCX（1312）
# =====================================================================================
def ind_stepxccx(B, dm=4, dper=30, dph=100, mm=7, mper=7, mph=15, ipc=6, fast=5, slow=30):
    """ColorStepXCCX.mq5：xma = XMA(典型价, JJMA30, 相位 100, begin 0)；从第 GetStartBars = 30 根起
    up = 价 − xma，dn = |up|，各 XMA(T3 7, curvature 15, begin 30)；xccx = 100×xup/xdn（xup = 0 时 0）；
    再做 StepRSI 式阶梯（快 5、慢 30，第 30 根起）。返回 (快线 = 缓冲 0, 慢线 = 缓冲 1)。"""
    p = SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"])
    x = SM.xma(dm, p, dper, dph, begin=0)
    b = SM.get_start_bars(dm, dper, dph)
    up = p - x; dn = np.abs(up)
    xu = SM.xma(mm, nz(up), mper, mph, begin=b); xd = SM.xma(mm, nz(dn), mper, mph, begin=b)
    with np.errstate(invalid="ignore", divide="ignore"):
        xc = np.where(xu != 0.0, 100.0 * xu / xd, 0.0)
    xc[:b] = np.nan
    return _metro_k(nz(xc), float(fast), float(slow), b)


# =====================================================================================
# 指标 18：TSI_DeMarker / TSI_WPR（11256 / 11246）
# =====================================================================================
def ind_tsi_x(x, n_ind, method, mom=1, L1=5, L2=8, L3=20, ph=15):
    """TSI_DeMarker.mq5 / TSI_WPR.mq5（倒序 set=true，begin = maxbar 换成正序下标）：
    mtm = Momentum(x, 1)（begin = 指标周期 25），|mtm|；xmtm/xabs = XMA(L1)（begin 26）；xx = XMA(L2)（begin 26+GSB(L1)）；
    tsi = 100×xxmtm/xxabs（分母 0 → 0，再 0 → 1e−9）；信号 = XMA(tsi, L3)（begin 再加 GSB(L2)，0 → 1e−9）。返回 (tsi = 缓冲 0, 信号 = 缓冲 1)。"""
    g = lambda Ln: SM.get_start_bars(method, Ln, ph)
    b1 = n_ind; b2 = b1 + mom; b3 = b2 + g(L1); b4 = b3 + g(L2)
    m = SM.momentum(nz(x), mom, begin=b1); a = np.abs(m)
    xm = SM.xma(method, nz(m), L1, ph, begin=b2); xa = SM.xma(method, nz(a), L1, ph, begin=b2)
    xxm = SM.xma(method, nz(xm), L2, ph, begin=b3); xxa = SM.xma(method, nz(xa), L2, ph, begin=b3)
    with np.errstate(invalid="ignore", divide="ignore"):
        t = np.where(xxa != 0, 100.0 * xxm / xxa, 0.0)
    t = np.where(t == 0, 1e-9, t); t[~(np.isfinite(xxm) & np.isfinite(xxa))] = np.nan
    s = SM.xma(method, nz(t), L3, ph, begin=b4)
    s = np.where(s == 0, 1e-9, s)
    return t, s


# =====================================================================================
# EA：Kositsin 的 Exp_ 系列（净额账户，SL 1000 / TP 2000 points ÷10 = 100 / 200 点）
# =====================================================================================
def X2314(D, c):   # Exp_HighsLowsSignal（H4）
    """连续 3 根高点和低点都抬高 → 买箭头：开多、平空；连续 3 根都降低 → 卖箭头：开空、平多。
    本根没有箭头时往前找最近一根箭头，按它的方向平反向仓。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_highslows(B, 3)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, c, "mt5_2314_Exp_HighsLowsSignal", tf, warm=20)


def X2312(D, c):   # Exp_StochasticCGOscillator（H8）
    """StochasticCG(10) 主线 > 触发线 → 平空，且前一根主线 ≤ 触发线 → 开多；对称。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    st, tr = ind_stoch_cg(B, 10)
    bo, bc, so, sc = cross_flags(st, tr)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_2312_Exp_StochasticCGOscillator", tf, warm=20)


def X1414(D, c):   # Exp_StepSto_v1（H4）
    """StepSto 慢线 > 50：平空，且快线上穿慢线（j 快 > 慢、j−1 快 ≤ 慢）→ 开多；慢线 < 50：平多，且快线下穿 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    f, s = ind_stepsto(B, 1.0, 1.0)
    with np.errstate(invalid="ignore"):
        bo = (s > 50) & (f > s) & (shf(f) <= shf(s)); sc = s > 50
        so = (s < 50) & (f < s) & (shf(f) >= shf(s)); bc = s < 50
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1414_Exp_StepSto_v1", tf, warm=16)


def X1140(D, c):   # Exp_CenterOfGravity（H4）
    """颜色 j = 1（Ext1 ≥ Ext2）→ 平空，且 j−1 = 2 → 开多；颜色 j = 2 → 平多，且 j−1 = 1 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_cog(B, 10, 3); p = shf(col)
    bo = (col == 1) & (p == 2); sc = col == 1
    so = (col == 2) & (p == 1); bc = col == 2
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1140_Exp_CenterOfGravity", tf, warm=20)


def X1268(D, c):   # Exp_XMA_Ichimoku_Channel（H4）
    """收盘 > 上轨 → 平空，且前一根收盘 ≤ 前一根上轨 → 开多；收盘 < 下轨 → 平多，且前一根 ≥ 下轨 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_xma_ichimoku_channel(B, 3, 3, 0, 100, 15, 1.0, 1.0); C = B["c"].astype(float)
    with np.errstate(invalid="ignore"):
        sc = C > up; bo = sc & (shf(C) <= shf(up))
        bc = C < dn; so = bc & (shf(C) >= shf(dn))
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1268_Exp_XMA_Ichimoku_Channel", tf, warm=110)


def X1152(D, c):   # Exp_ColorBBCandles（H4）
    """颜色 j > 5（收盘在 1 倍上轨外）→ 平空，且 j−1 < 6 → 开多；j < 5 → 平多，且 j−1 > 4 → 开空；j = 5 → 多空都平。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_bbcandles(B, 100); p = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (col > 5) & (p < 6); so = (col < 5) & (p > 4)
        sc = (col > 5) | (col == 5); bc = (col < 5) | (col == 5)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1152_Exp_ColorBBCandles", tf, warm=105)


def X1097(D, c):   # Exp_Arrows_Curves（H4）
    """Buy 箭头 → 开多、平空；Sell 箭头 → 开空、平多；两种箭头同根 → 两边都平、都不开。
    本根没箭头时从本根往前找最近的 SellStop / BuyStop 点：SellStop → 平空，BuyStop → 平多。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    b, s, bs, ss = ind_arrows_curves(B, 20, 0, 30, 10)
    none = ~b & ~s
    sd = pd.Series(np.where(ss, 1.0, np.where(bs, -1.0, np.nan))).ffill().to_numpy()
    exs = b | (none & (sd == 1)); exl = s | (none & (sd == -1))
    bo = b & ~s; so = s & ~b
    return exp_net(D, B, bo, exl, so, exs, P, c, "mt5_1097_Exp_Arrows_Curves", tf, warm=35)


def X1103(D, c):   # Exp_BullsBearsEyes（H4，breakdown2）
    """SignBuffer j > 0 → 平空，= +2 → 开多；< 0 → 平多，= −2 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    sg = ind_bbeyes_sign(B, 13, 0.6, 75, 25)
    return exp_net(D, B, sg == 2, sg < 0, sg == -2, sg > 0, P, c, "mt5_1103_Exp_BullsBearsEyes", tf, warm=35)


def X1278(D, c):   # Exp_XMA_Range_Bands（H4）
    """收盘 > 上轨 → 平空，且前一根收盘 ≤ 前上轨 → 开多；收盘 < 下轨 → 平多，且前一根 ≥ 前下轨 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_xma_range_bands(B); C = B["c"].astype(float)
    with np.errstate(invalid="ignore"):
        sc = C > up; bo = sc & (shf(C) <= shf(up))
        bc = C < dn; so = bc & (shf(C) >= shf(dn))
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1278_Exp_XMA_Range_Bands", tf, warm=110)


def X1315(D, c):   # Exp_ColorJVariation（D1）
    """JVariation 线 j > j−1 → 平空，且 j−1 < j−2 → 开多；j < j−1 → 平多，且 j−1 > j−2 → 开空。"""
    tf = "D1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_jvariation(B, 12, 3, 100)
    bo, bc, so, sc = slope_flags(v, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1315_Exp_ColorJVariation", tf, warm=75)


def X2334(D, c):   # Exp_DynamicRS_C（H4）
    """颜色 j−1 = 0 且 j ≠ 0 → 开多、平空；颜色 j−1 = 2 且 j ≠ 2 → 开空、平多（只有这两个事件才平仓）。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_dynamicrs(B, 5); p = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (p == 0) & np.isfinite(col) & (col != 0); so = (p == 2) & np.isfinite(col) & (col != 2)
    return exp_net(D, B, bo, so, so, bo, P, c, "mt5_2334_Exp_DynamicRS_C", tf, warm=10)


def X1954(D, c):   # Exp_BlauCSI（H4，Mode = twist）
    """BlauCSI 线 j > j−1 → 平空，且 j−1 ≤ j−2 → 开多；j < j−1 → 平多，且 j−1 ≥ j−2 → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_blaucsi(B)
    bo, bc, so, sc = slope_flags(v, strict_prev=False)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1954_Exp_BlauCSI", tf, warm=30)


def X1987(D, c):   # Exp_BlauErgodicMDI（H4，Mode = twist）
    """柱（xxdif）j > j−1 → 平空，且 j−1 < j−2 → 开多；对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    hist, _ = ind_blau_mdi(B)
    bo, bc, so, sc = slope_flags(hist, strict_prev=True)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1987_Exp_BlauErgodicMDI", tf, warm=40)


def X1255(D, c):   # Exp_DSSBressert（H4）
    """DSS（缓冲 0）> MIT（缓冲 1）→ 平空，且前一根 DSS ≤ MIT → 开多；MIT > DSS → 平多，且前一根 MIT ≤ DSS → 开空。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    dss, mit = ind_dss_bressert(B, 8, 13)
    bo, bc, so, sc = cross_flags(dss, mit)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1255_Exp_DSSBressert", tf, warm=40)


def X1312(D, c):   # Exp_ColorStepXCCX（H4）
    """快线（缓冲 0）> 慢线（缓冲 1）→ 平空，且前一根快 ≤ 慢 → 开多；对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    f, s = ind_stepxccx(B)
    bo, bc, so, sc = cross_flags(f, s)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1312_Exp_ColorStepXCCX", tf, warm=45)


def X11256(D, c):   # Exp_TSI_DeMarker（H8，EA 默认 SMA、信号线 20）
    """TSI(DeMarker 25) 主线 > 信号线 → 平空，且前一根主线 ≤ 信号线 → 开多；对称。"""
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    dem = demarker_mt5(B, 25)
    t, s = ind_tsi_x(dem, 25, 0, 1, 5, 8, 20, 15)
    bo, bc, so, sc = cross_flags(t, s)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_11256_Exp_TSI_DeMarker", tf, warm=70)


def X11246(D, c):   # Exp_TSI_WPR（H4，EA 默认 EMA、信号线 20）
    """TSI(WPR 25) 主线 > 信号线 → 平空，且前一根主线 ≤ 信号线 → 开多；对称。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    w = wpr_mt5(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), 25)
    t, s = ind_tsi_x(w, 25, 1, 1, 5, 8, 20, 15)
    bo, bc, so, sc = cross_flags(t, s)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_11246_Exp_TSI_WPR", tf, warm=70)


# =====================================================================================
# EA：其它（barabashkakvn 移植、2026 年新 EA）
# =====================================================================================
@njit(cache=False)
def _pend_stop(o, h, l, s, n, d, E, dl):
    """从第 s 分钟起等一张止损挂单（价 E）：多单 最高 ≥ E 成交、最低 ≤ dl 删除；空单对称。
    同一分钟两边都碰到：开盘已越过哪边就是哪边，否则离开盘近的那边先发生。返回 (分钟, 1 成交 / 0 删除或到数据末尾)。"""
    for m in range(s, n):
        if d > 0:
            fill = h[m] >= E; dele = l[m] <= dl
            if fill and dele:
                if o[m] >= E: return m, 1
                if o[m] <= dl: return m, 0
                return (m, 1) if (E - o[m]) <= (o[m] - dl) else (m, 0)
            if fill: return m, 1
            if dele: return m, 0
        else:
            fill = l[m] <= E; dele = h[m] >= dl
            if fill and dele:
                if o[m] <= E: return m, 1
                if o[m] >= dl: return m, 0
                return (m, 1) if (o[m] - E) <= (dl - o[m]) else (m, 0)
            if fill: return m, 1
            if dele: return m, 0
    return n - 1, 0


def X22471(D, c):   # Probe（H4 CCI）
    """H4 CCI(60, 典型价)：j−1 < −120 且 j > −120 → j+1 开盘在 价+30 点挂 Buy Stop，止损 = 挂单价 − 50 点；
    j−1 > 120 且 j < 120 → 价−30 点挂 Sell Stop，止损 +50 点。无止盈。挂单在价格反向离开挂单价超过 45 点（1.5×30）时删除，
    不过期；有挂单时不再挂新的。成交后各自独立（对冲账户），移动止损 5 点、步长 5 点（浮盈 > 10 点且止损落后 > 10 点 → 价 ∓ 5 点）。"""
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf); first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    tp_ = (B["h"] + B["l"] + B["c"]) / 3.0; cc = cci_x(tp_, 60); pc = shf(cc)
    with np.errstate(invalid="ignore"):
        bs = (cc > -120) & (pc < -120); ss = (cc < 120) & (pc > 120)
    sig = np.where(bs, 1, np.where(ss, -1, 0)); sig[:70] = 0
    out = []; free = 0; eb = np.zeros(0, np.bool_); ef = np.zeros(0)
    for j in np.flatnonzero(sig != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free: continue
        p = P[j]
        if not np.isfinite(p): continue
        d = int(sig[j]); E = o[s] + d * 30 * p; dl = E - d * 45 * p
        m, ok = _pend_stop(o, h, l, s, n, d, E, dl)
        free = m + 1
        if not ok: continue
        e = max(E, o[m]) if d > 0 else min(E, o[m])
        sl = E - d * 50 * p
        cap = min(m + MAXHOLD_MIN, n)
        mx, px, why = simx(o, h, l, m, cap, d, e, sl, 0.0, 5 * p, 5 * p, first, nb, 0.0, 0.0, eb, ef, True)
        out.append(rec(D, "mt5_22471_Probe", c, tf, m, mx, d, e, px, why))
    return out


def X20548(D, c):   # Brandy（H1）
    """只在新 K 线开盘动作。EMA70 的 shift 0 用新 K 线第一笔算：E70₀ = E70[j] + 2/71×(O − E70[j])。
    空仓时：E70[j] > E70₀ 且 EMA20[j] > E70₀（源码把平仓均线的 shift 0 误取成开仓均线）→ 买；E70[j] < E70₀ 且 EMA20[j] < E70₀ → 卖。
    持多时开盘 E70[j] < E70₀ → 平多（同一笔不再开）；空对称。止损 50 / 止盈 150 点；移动止损只在新 K 线开盘：浮盈 > 10 点且止损落后 > 10 点 → 开盘价 ∓ 5 点。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    C = B["c"].astype(float); O = B["o"].astype(float)
    e70 = ema(C, 70); e20 = ema(C, 20); a = 2.0 / 71.0
    p70 = shf(e70); p20 = shf(e20); e70_0 = p70 + a * (O - p70)        # 第 k 根开盘时
    with np.errstate(invalid="ignore"):
        cb = (p70 > e70_0) & (p20 > e70_0); cs = (p70 < e70_0) & (p20 < e70_0)
        xl = p70 < e70_0; xs = p70 > e70_0
    ent = at_open(np.where(cb, 1, np.where(cs, -1, 0))); ent[:150] = 0
    exl = at_open(xl); exs = at_open(xs)
    def stopf(j, d, e):
        p = P[j]
        return e - d * 50 * p, e + d * 150 * p, 0.0, 0.0, 5 * p, 5 * p
    return bookx(D, B, ent, exl, exs, stopf, c, "mt5_20548_Brandy", tf, block_after_exit=True)


def X17545(D, c):   # MacdPatternTraderAll0.01（H1）
    """六个形态里只有形态 6 在默认参数下会出信号（形态 1–5 的状态变量是每次调用都清零的局部变量，开仓条件自相矛盾；
    形态 6 卖出一侧因 `if(barnumm>maxbars) barnumm=0;sstop=1;` 缺大括号永远到不了 5 根）。形态 6 买：MACD(快 4、慢 8) 主线（j）
    连续恰好 5 根 < −10 点后回到 −10 点之上 → 买；连续到第 6 根就清零并停住直到回到 −10 点上方。只在服务器 8:00–16:00 开盘的 K 线上运行。
    止损 = 前 26 根最低 − 20 点；止盈 = 从当根（shift 0 最高 = 开盘价）起每 42 根一段，往前一段更高就继续往前，取最后一段最高。
    出场：止损止盈，或在交易时段内某根开盘时 浮盈 > 5 点 且 前一根收盘 > EMA21（第一次分批平仓，按整单平）。每个信号各开一单。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf); first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    C = B["c"].astype(float); O = B["o"].astype(float); Hh = B["h"].astype(float); Lw = B["l"].astype(float)
    m6 = ema(C, 4) - ema(C, 8); e21 = ema(C, 21)
    hr = srv_hour(B["t"]); inh = (hr >= 8) & (hr <= 16)
    maxbars, minbars, countbars = 5, 5, 4
    barnumm = 0; sstop = 0; barnumms = 0; stop = 0
    sigs = []
    for k in range(60, nb):
        if not inh[k]: continue
        p = P[k - 1]
        if not np.isfinite(p): continue
        mc = m6[k - 1]; maxur = 5 * p; minur = -10 * p
        # ---- 卖出一侧（照字面，含缺大括号的 bug）
        if mc < maxur: sstop = 0
        if mc > maxur and barnumm <= maxbars and sstop == 0: barnumm += 1
        if barnumm > maxbars: barnumm = 0
        sstop = 1
        if barnumm < minbars and mc < maxur: barnumm = 0
        if mc < maxur and barnumm > countbars:
            sigs.append((k, -1)); barnumm = 0; sstop = 0
            continue
        # ---- 买入一侧
        if mc > minur: stop = 0
        if mc < minur and barnumms <= maxbars and stop == 0: barnumms += 1
        if barnumms > maxbars:
            stop = 1; barnumms = 0
        if barnumms < minbars and mc > minur: barnumms = 0
        if mc > minur and barnumms > countbars:
            sigs.append((k, 1)); barnumms = 0; stop = 0
    ocL = np.zeros(nb, bool); ocS = np.zeros(nb, bool)
    with np.errstate(invalid="ignore"):
        ocL[1:] = inh[1:] & (C[:-1] > e21[:-1]); ocS[1:] = inh[1:] & (C[:-1] < e21[:-1])
    othr = np.r_[np.nan, 5 * P[:-1]]
    out = []
    for k, d in sigs:
        p = P[k - 1]; s = first[k]; e = o[s]
        if d > 0:
            sl = Lw[k - 26:k].min() - 20 * p
            if sl > e: sl -= p
            x = 0
            def blk(x0):
                lo_ = k - x0 - 41; hi_ = k - x0
                if lo_ < 0: return -1.0
                v = Hh[lo_:hi_].max() if hi_ > lo_ else -1.0
                if x0 == 0: v = max(v, O[k])
                else: v = max(v, Hh[hi_])
                return v
            tp = blk(0)
            while True:
                nx = blk(x + 42)
                if nx > tp:
                    x += 42; tp = nx
                else:
                    break
            if not (tp > e): continue
        else:
            sl = Hh[k - 26:k].max() + 20 * p
            if sl < e: sl += p
            x = 0
            def blk(x0):
                lo_ = k - x0 - 41; hi_ = k - x0
                if lo_ < 0: return 1e300
                v = Lw[lo_:hi_].min() if hi_ > lo_ else 1e300
                if x0 == 0: v = min(v, O[k])
                else: v = min(v, Lw[hi_])
                return v
            tp = blk(0)
            while True:
                nx = blk(x + 42)
                if nx < tp:
                    x += 42; tp = nx
                else:
                    break
            if not (tp < e): continue
        cap = min(s + MAXHOLD_MIN, n)
        oc = ocL if d > 0 else ocS
        m, px, why = simx(o, h, l, s, cap, d, e, sl, tp, 0.0, 0.0, first, k, 0.0, 0.0, oc, nz(othr), False)
        out.append(rec(D, "mt5_17545_MacdPatternTraderAll", c, tf, s, m, d, e, px, why))
    return out


def X20545(D, c):   # Momentum-M15（M15）
    """新 K 线开盘：MA = SMMA26(最低价) 右移 8（取 8 根前的值），动量 = 100×开盘价 / 23 根前开盘价（shift 0 用当根开盘价）。
    空仓：开盘 − 前收 > 3 点 → 跳空计时 100（之后每次空仓开盘减 1，减到 0 前不开仓）；动量 < 99.8 且 前收 < MA 且 开 < MA
    且 最近 6 个动量单调不增 → 买；动量 > 100.2 且 前收、开 > MA 且 最近 6 个单调不减 → 卖。
    持仓：多单在 最近 10 个动量单调不增 或 前收 < MA 时于开盘平；空对称。平仓那一笔不再开仓。无止损止盈（移动止损默认 0）。"""
    tf = "M15"; B = tf_bars(D, tf); P = tf_points(D, B, tf); first = B["first"]; nb = len(first)
    o = D["o"]; n = len(o)
    O = B["o"].astype(float); C = B["c"].astype(float)
    ma = shf(smma_mt5(B["l"].astype(float), 26), 8)
    mom = 100.0 * O / shf(O, 23)
    def mono(t, down):
        ok = np.ones(nb, bool)
        for i in range(t - 1):
            a = shf(mom, i); b = shf(mom, i + 1)
            with np.errstate(invalid="ignore"):
                ok &= (a <= b) if down else (a >= b)
        return ok
    dn6, up6, dn10, up10 = mono(6, True), mono(6, False), mono(10, True), mono(10, False)
    pC = shf(C); gapc = (O - pC) > 3 * shf(P)
    with np.errstate(invalid="ignore"):
        cb = (mom < 99.8) & (pC < ma) & (O < ma) & dn6
        cs = (mom > 100.2) & (pC > ma) & (O > ma) & up6
        xl = dn10 | (pC < ma); xs = up10 | (pC > ma)
    out = []; d = 0; s = 0; timer = 0; ea = "mt5_20545_Momentum_M15"
    for k in range(100, nb):
        mk = first[k]
        if d != 0 and mk - s >= MAXHOLD_MIN:
            m = s + MAXHOLD_MIN; out.append(rec(D, ea, c, tf, s, m, d, o[s], o[m], 0)); d = 0
        if d == 0:
            if gapc[k]: timer = 100
            if timer > 0:
                timer -= 1
                if timer > 0: continue
            if not np.isfinite(ma[k]) or not np.isfinite(mom[k]): continue
            if cb[k]: d = 1; s = mk
            elif cs[k]: d = -1; s = mk
        else:
            if (d > 0 and xl[k]) or (d < 0 and xs[k]):
                out.append(rec(D, ea, c, tf, s, mk, d, o[s], o[mk], 0)); d = 0
    if d != 0:
        m = min(s + MAXHOLD_MIN, n - 1); out.append(rec(D, ea, c, tf, s, m, d, o[s], o[m], 0))
    return out


def X17484(D, c):   # Polish_Layer（H1）
    """（逐 tick 的 shift 0/1 改成 j/j−1，趋势用的 shift 1/2 相应改成 j−1/j−2）EMA9[j−1] > EMA45[j−1] 且 RSI14[j−1] > RSI14[j−2] 为多头，
    多头且 Stoch(5,3,3) 主线上穿 19、DeMarker14 上穿 0.35、WPR14 上穿 −81 在同一根（j−1 在下、j 在上）→ 买；空头对称（下穿 81 / 0.63 / −19）→ 卖。
    同时只持一单；止损 77 点、止盈 17 点。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    C = B["c"].astype(float)
    e9 = ema(C, 9); e45 = ema(C, 45); r = rsi_mt5(C, 14)
    st, _ = stoch_mt5(B, 5, 3, 3); dm = demarker_mt5(B, 14)
    w = wpr_mt5(B["h"].astype(float), B["l"].astype(float), C, 14)
    with np.errstate(invalid="ignore"):
        lg = (shf(e9) > shf(e45)) & (shf(r) > shf(r, 2)); sg = (shf(e9) < shf(e45)) & (shf(r) < shf(r, 2))
        b = lg & (shf(st) < 19) & (st >= 19) & (shf(dm) < 0.35) & (dm >= 0.35) & (shf(w) < -81) & (w >= -81)
        s = sg & (shf(st) > 81) & (st <= 81) & (shf(dm) > 0.63) & (dm <= 0.63) & (shf(w) > -19) & (w <= -19)
    ent = np.where(b, 1, np.where(s, -1, 0)); ent[:60] = 0
    return run_book(D, B, ent, np.zeros(len(ent), int), stopsP(P, 77, 17, 0), 0, c, "mt5_17484_Polish_Layer", tf)


def X76153(D, c):   # Session Opening Range Breakout EA（图表 H1）
    """服务器 08:00–08:30 的 1 分钟最高/最低（含 08:30 那根 1 分钟的开盘价）为区间。之后在 10:30 前每根新 H1 开盘（以及 08:30 后第一笔）
    看上一根已收盘 H1 收盘：> 区间高 + 2 点 → 买；< 区间低 − 2 点 → 卖；每天最多 1 笔。止损 = 区间另一侧 ∓ 3 点，止盈 = 2 倍风险。
    不平仓（对冲账户，隔日仓位各自到止损止盈）。按风险算手数忽略。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf); first = B["first"]; Bt = B["t"]; C = B["c"].astype(float)
    t = D["t"]; o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    d0 = (t[0] + SRV) // DAY; d1 = (t[-1] + SRV) // DAY
    out = []; ea = "mt5_76153_SessionORB"
    for dd in range(int(d0), int(d1) + 1):
        trs = dd * DAY - SRV + 480 * MIN
        a = np.searchsorted(t, trs); b = np.searchsorted(t, trs + 30 * MIN)
        if b <= a or b >= n or t[b] >= trs + 150 * MIN: continue
        rH = max(h[a:b].max(), o[b]); rL = min(l[a:b].min(), o[b])
        if not (rH > rL > 0): continue
        cands = []
        k0 = np.searchsorted(first, b, "right") - 1
        if k0 >= 1: cands.append((b, k0 - 1))
        for hh in (60, 120):
            k = np.searchsorted(Bt, trs + hh * MIN)
            if k < len(Bt) and Bt[k] == trs + hh * MIN and first[k] > b and k >= 1:
                cands.append((first[k], k - 1))
        for s, jc in cands:
            p = P[jc]
            if not np.isfinite(p): continue
            c1 = C[jc]
            if c1 > rH + 2 * p: d = 1
            elif c1 < rL - 2 * p: d = -1
            else: continue
            e = o[s]
            sl = rL - 3 * p if d > 0 else rH + 3 * p
            if d * (e - sl) <= 0: break
            tp = e + 2.0 * (e - sl)
            cap = min(s + MAXHOLD_MIN, n)
            m, px, why = sim(o, h, l, s, cap, d, e, sl, tp, 0.0, 0, False)
            out.append(rec(D, ea, c, tf, s, m, d, e, px, why))
            break
    return out


def X22033(D, c):   # FT_CCI（H1）
    """新 K 线第一笔读 CCI(14, 典型价) shift 0（当根 H=L=C=开盘价）：< −210 → 平所有空单、开一张多单；> 210 → 平所有多单、开一张空单。
    不查已有同向持仓（对冲账户，每根都可能再开一张），每张止损止盈各 50 点。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    cc0 = cci_at_open(B, 14)
    with np.errstate(invalid="ignore"):
        bk = cc0 < -210; sk = cc0 > 210
    ent = at_open(np.where(bk, 1, np.where(sk, -1, 0))); ent[:20] = 0
    exl = at_open(sk); exs = at_open(bk)
    return run_book2(D, B, ent, exl, exs, stopsP(P, 50, 50, 0), 0, c, "mt5_22033_FT_CCI", tf, overlap=True)


@njit(cache=False)
def _gold_fractal_k(o, h, l, scan, swH, swL, dup, maxhold):
    n = len(o); cap_out = n // 30 + 10
    rs = np.zeros(cap_out, np.int64); rm = np.zeros(cap_out, np.int64); rd = np.zeros(cap_out, np.int64)
    re = np.zeros(cap_out); rp = np.zeros(cap_out); rw = np.zeros(cap_out, np.int64); nt = 0
    pb = np.zeros(3); ps = np.zeros(3)
    pos = 0; e = 0.0; sl = 0.0; tp = 0.0; st = 0
    for m in range(n):
        if pos != 0:
            first_m = (m == st); xp = 0.0; why = -1
            if m - st >= maxhold:
                xp = o[m]; why = 0
            elif pos > 0:
                if l[m] <= sl: xp = sl if (o[m] > sl or first_m) else o[m]; why = 1
                elif (not first_m) and h[m] >= tp: xp = tp if o[m] < tp else o[m]; why = 2
            else:
                if h[m] >= sl: xp = sl if (o[m] < sl or first_m) else o[m]; why = 1
                elif (not first_m) and l[m] <= tp: xp = tp if o[m] > tp else o[m]; why = 2
            if why >= 0:
                if nt < cap_out:
                    rs[nt] = st; rm[nt] = m; rd[nt] = pos; re[nt] = e; rp[nt] = xp; rw[nt] = why; nt += 1
                pos = 0
                continue
            # ---- 持仓管理（照 ManagePositions，用本分钟最有利/最不利价）
            if pos > 0:
                fav = (h[m] - e) / e * 100.0; loss = (e - l[m]) / e * 100.0
                if fav >= 0.10 and sl < e * (1 + 0.00025): sl = e * (1 + 0.00025)
                if fav >= 0.20 and fav <= 1.0 and sl < h[m] * (1 - 0.002): sl = h[m] * (1 - 0.002)
                if loss >= 1.0: tp = e * (1 - 0.0015)
            else:
                fav = (e - l[m]) / e * 100.0; loss = (h[m] - e) / e * 100.0
                if fav >= 0.10 and sl > e * (1 - 0.00025): sl = e * (1 - 0.00025)
                if fav >= 0.20 and fav <= 1.0 and sl > l[m] * (1 + 0.002): sl = l[m] * (1 + 0.002)
                if loss >= 1.0: tp = e * (1 + 0.0015)
            continue
        # ---- 空仓：先看挂单成交
        best = 1e300; bd = 0; bE = 0.0
        for q in range(3):
            E = pb[q]
            if E > 0 and h[m] >= E:
                dist = E - o[m] if E > o[m] else 0.0
                if dist < best: best = dist; bd = 1; bE = E
            E = ps[q]
            if E > 0 and l[m] <= E:
                dist = o[m] - E if E < o[m] else 0.0
                if dist < best: best = dist; bd = -1; bE = E
        if bd != 0:
            pos = bd; st = m
            if bd > 0:
                e = bE if bE > o[m] else o[m]; sl = bE * (1 - 0.02); tp = bE * (1 + 0.01)
                if l[m] <= sl:
                    if nt < cap_out:
                        rs[nt] = m; rm[nt] = m; rd[nt] = 1; re[nt] = e; rp[nt] = sl; rw[nt] = 1; nt += 1
                    pos = 0
            else:
                e = bE if bE < o[m] else o[m]; sl = bE * (1 + 0.02); tp = bE * (1 - 0.01)
                if h[m] >= sl:
                    if nt < cap_out:
                        rs[nt] = m; rm[nt] = m; rd[nt] = -1; re[nt] = e; rp[nt] = sl; rw[nt] = 1; nt += 1
                    pos = 0
            for q in range(3):
                pb[q] = 0.0; ps[q] = 0.0
            continue
        # ---- 每 15 分钟扫描一次，挂新单
        if scan[m]:
            px = o[m]
            sw = swH[m]
            if sw > 0:
                cnt = 0
                for q in range(3):
                    if pb[q] > 0: cnt += 1
                if cnt < 3 and px < sw * (1 - 0.0002):
                    E = sw * (1 - 0.001); sim_ = False
                    for q in range(3):
                        if pb[q] > 0 and abs(pb[q] - E) <= dup[m]: sim_ = True
                    if (not sim_) and E > px:
                        for q in range(3):
                            if pb[q] == 0:
                                pb[q] = E; break
            sw = swL[m]
            if sw > 0:
                cnt = 0
                for q in range(3):
                    if ps[q] > 0: cnt += 1
                if cnt < 3 and px > sw * (1 + 0.0002):
                    E = sw * (1 + 0.001); sim_ = False
                    for q in range(3):
                        if ps[q] > 0 and abs(ps[q] - E) <= dup[m]: sim_ = True
                    if (not sim_) and E < px:
                        for q in range(3):
                            if ps[q] == 0:
                                ps[q] = E; break
    if pos != 0 and nt < cap_out:
        rs[nt] = st; rm[nt] = n - 1; rd[nt] = pos; re[nt] = e; rp[nt] = o[n - 1]; rw[nt] = 0; nt += 1
    return rs[:nt], rm[:nt], rd[:nt], re[:nt], rp[:nt], rw[:nt]


def X78308(D, c):   # Gold MT5 Fractal Breakout EA（分形固定用 H1）
    """无持仓时每 15 分钟扫描：H1 最近一个左右各 5 根的分形高点（往前 200 根内）→ 在 高点×(1−0.10%) 挂 Buy Stop（要求现价 < 高点×(1−0.02%) 且挂单价 > 现价），
    最近分形低点 → 在 低点×(1+0.10%) 挂 Sell Stop；同方向最多 3 张，和已有挂单价相差 ≤ 10 点的不重复挂；挂单 GTC 不过期。
    任一张成交后删除全部挂单；同时只持一单。止损 2%、止盈 1%（按挂单价算）；浮盈 ≥ 0.10% → 止损移到 开仓价 +0.025%；
    浮盈在 0.20%–1.00% 之间 → 止损跟在 价 − 0.20%；浮亏 ≥ 1% → 止盈改到 开仓价 − 0.15%（救援）。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf); first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); t = D["t"]
    Hh = B["h"].astype(float); Lw = B["l"].astype(float)
    isH = np.ones(nb, bool); isL = np.ones(nb, bool)
    for k in range(1, 6):
        with np.errstate(invalid="ignore"):
            isH &= (Hh > shf(Hh, k)) & (Hh > shf(Hh, -k)); isL &= (Lw < shf(Lw, k)) & (Lw < shf(Lw, -k))
    idx = np.arange(nb, dtype=float)
    lastH = pd.Series(np.where(isH, idx, np.nan)).ffill().to_numpy(); lastL = pd.Series(np.where(isL, idx, np.nan)).ffill().to_numpy()
    swHb = np.zeros(nb); swLb = np.zeros(nb)
    for b in range(215, nb):
        th = lastH[b - 6]; tl = lastL[b - 6]
        if np.isfinite(th) and th >= b - 200: swHb[b] = Hh[int(th)]
        if np.isfinite(tl) and tl >= b - 200: swLb[b] = Lw[int(tl)]
    bidx = np.searchsorted(first, np.arange(n), "right") - 1
    swH = swHb[bidx]; swL = swLb[bidx]
    dup = nz(10 * np.r_[np.nan, P[:-1]])[bidx]
    scan = (t // MIN) % 15 == 0
    rs, rm, rd, re, rp, rw = _gold_fractal_k(o, h, l, scan, swH, swL, dup, MAXHOLD_MIN)
    return [rec(D, "mt5_78308_GoldFractalBreakout", c, tf, int(a), int(b), int(d), e, px, int(w))
            for a, b, d, e, px, w in zip(rs, rm, rd, re, rp, rw)]


def X77414(D, c):   # MACrossoverEA（H1）
    """新 K 线、空仓时：CopyBuffer(…,1,2,arr) 未设倒序，arr[0] 是 shift 2、arr[1] 是 shift 1；源码 buySignal = fast[0] > slow[0] && fast[1] ≤ slow[1]，
    即 SMA5 由上向下穿 SMA21 → 买，由下向上穿 → 卖（照字面，和描述相反）。止损 30 / 止盈 60 点（300/600 points ÷10）。"""
    tf = "H1"; B = tf_bars(D, tf); P = tf_points(D, B, tf); C = B["c"].astype(float)
    f = sma(C, 5); s = sma(C, 21)
    with np.errstate(invalid="ignore"):
        b = (shf(f) > shf(s)) & (f <= s); se = (shf(f) < shf(s)) & (f >= s)
    ent = np.where(b, 1, np.where(se, -1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros(len(ent), int), stopsP(P, 30, 60, 0), 0, c, "mt5_77414_MACrossoverEA", tf)


FUNCS = [X2314, X2312, X1414, X1140, X1268, X1152, X1097, X1103, X1278, X1315, X2334, X1954, X1987, X1255, X1312,
         X11256, X11246, X22471, X20548, X17545, X20545, X17484, X76153, X22033, X78308, X77414]
