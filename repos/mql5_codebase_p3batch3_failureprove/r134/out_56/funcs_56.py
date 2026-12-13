# -*- coding: utf-8 -*-
"""第 56 批：list_56.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_56.md，31 个的去留见 triage_56.json。
本批来自第三阶段复查：一半是 Kositsin 的 Exp_ 系列（TradeAlgorithms.mqh，净额账户），一半是 barabashkakvn 移植的 MT5 EA
和几个 2025 年的新 EA（SMC 扫流动性、RMA 分位数框架、RegimeRouter、纽约开盘 K 线）。
每个自定义指标翻成一个 ind_* 函数；Kositsin 平滑库用 smooth.py（SM.xxx），不自己重写。
小工具、sim2/book 照 r133 第 53 批 funcs_53.py；ColorJJRSX 照 r128 第 32 批；ColorXPWMA_Digit 照 r130 第 42 批。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑一律写 SM.xxx
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# =====================================================================================
# 小工具（照第 53 批）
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


def srv_minute_of_day(t):
    return ((np.asarray(t) + SRV) // MIN) % 1440


def srv_day(t):
    return (np.asarray(t) + SRV) // DAY


def srv_dow(t):
    """服务器时间星期几（MQL：0 周日 … 5 周五 6 周六）。1970-01-01 是周四。"""
    return (srv_day(t) + 4) % 7


def PS(B, ipc):
    return SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"])


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组。第 j 根收盘出信号，第 j+1 根开盘先平后开。"""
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
    """1 点（4 位点）：M5/M30/H1/H4 = ATR14/PTS；H2/H3/H6/H8/H12 = 该 K 线收盘时刻之前最后一根已收盘 H4 的 ATR14/25。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    B4 = bars(D, 4 * H); P4 = atr(B4, 14) / PTS["H4"]
    idx = np.searchsorted(B4["t"] + 4 * H, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, P4[np.clip(idx, 0, None)], np.nan)


def _clean(a, warm):
    a = np.asarray(a, bool).copy(); a[:warm] = False; return a


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo, so, bc, sc = (_clean(x, warm) for x in (bo, so, bc, sc))
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold)


def exp_duplex(D, B, bo, bc, so, sc, P, slp, tpp, c, ea, tf, warm):
    """按 magic 分开的（*_M、*_M1 函数）：多单和空单各自独立一本账（可以同时一多一空）。照第 42 批。"""
    n = len(B["c"]); z = np.zeros(n, bool)
    bo, so, bc, sc = (_clean(x, warm) for x in (bo, so, bc, sc))
    st = stopsP(P, slp, tpp, 0)
    tl = run_book2(D, B, np.where(bo, 1, 0), bc, z, st, 0, c, ea, tf)
    ts = run_book2(D, B, np.where(so, -1, 0), z, sc, st, 0, c, ea, tf)
    return sorted(tl + ts, key=lambda r: (r["s"], r["d"]))


def cross_net(D, B, a, b, P, c, ea, tf, warm):
    """两线型：a[j] > b[j] → 平空，且 a[j−1] ≤ b[j−1] → 开多；a[j] < b[j] → 平多，且 a[j−1] ≥ b[j−1] → 开空。"""
    with np.errstate(invalid="ignore"):
        up = a > b; dn = a < b
        bo = up & (shf(a) <= shf(b)); so = dn & (shf(a) >= shf(b))
    return exp_net(D, B, bo, dn, so, up, P, c, ea, tf, warm)


def slope_net(D, B, v, P, c, ea, tf, warm):
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] < v[j−2] → 开多；对称。"""
    v0, v1, v2 = shf(v, 2), shf(v, 1), np.asarray(v, float)
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        bo = rise & (v0 > v1); so = fall & (v0 < v1)
    return exp_net(D, B, bo, fall, so, rise, P, c, ea, tf, warm)


def zero_net(D, B, v, P, c, ea, tf, warm):
    """过零型（Value[1]、Value[0] 两根）：v[j] > 0 → 平空，且 v[j−1] < 0 → 开多；v[j] < 0 → 平多，且 v[j−1] > 0 → 开空。"""
    pv = shf(v)
    with np.errstate(invalid="ignore"):
        up = v > 0; dn = v < 0
        bo = up & (pv < 0); so = dn & (pv > 0)
    return exp_net(D, B, bo, dn, so, up, P, c, ea, tf, warm)


# ---------------- 逐分钟模拟：带步长移动止损 + K 线开盘改止损（sim2/book 照第 53 批） ----------------
@njit(cache=False)
def sim2(o, h, l, s, cap, d, e, sl, tp, T, S, bk, bp, lvl, first, b0, inc_s):
    """从第 s 分钟（第 b0 根 K 线开盘）开始管理一笔。
    T>0：逐分钟带步长移动止损（浮盈 > T+S 且止损落后超过 T+S 时，止损移到 最优价 − T；先判出场再按本分钟高/低点更新）。
    bk：只在之后每根 K 线开盘那一笔（first[b]）按开盘价修改止损：1 移动止损，3 浮盈 > bp 移到保本，4 开盘价越过 lvl[b] 且有浮盈时移到保本。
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
    stopf(j, d, e) → (止损价, 止盈价, T, S, bp)，返回 None 表示这单不开。"""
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


@njit(cache=False)
def sim_lv(o, h, l, s, cap, d, e, sl, tp, T, S, first, b0, mode, lvA, lvB, ind):
    """本批新增：在每根 K 线开盘（进场那根之后）按外部给的价位改止损，然后逐分钟判止损止盈（同一分钟先止损）。
    mode 5（JS_SISTEM 影线移动）：多单 L = lvA[b]（此刻之前 15 根已收盘 M5 的最低价）：开盘价 − L > ind 且 L − 开仓价 > ind 且
          L − 止损 > ind → 止损 = L；空单用 lvB[b]（最高价）对称（止损为 0 也可以移）。
    mode 2（RegimeRouter 趋势单移动）：新止损 = 开盘价 − d × lvA[b]；多单比原止损高过 ind 才移，空单（原止损 > 0 时）低过 ind 才移。
    T>0 时另有逐分钟带步长移动止损（同 sim2）。"""
    nb = len(first); bi = b0 + 1
    for m in range(s, cap):
        if mode != 0 and bi < nb and m == first[bi]:
            px = o[m]
            if mode == 5:
                if d > 0:
                    L = lvA[bi]
                    if px - L > ind and L - e > ind and L - sl > ind: sl = L
                else:
                    Hh = lvB[bi]
                    if Hh - px > ind and e - Hh > ind and (sl - Hh > ind or sl == 0.0): sl = Hh
            elif mode == 2:
                dist = lvA[bi]
                if dist == dist and dist > 0:
                    ns = px - d * dist
                    if d > 0:
                        if ns > sl + ind: sl = ns
                    else:
                        if not (sl > 0 and ns >= sl - ind): sl = ns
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


def bar_of_minute(B, m):
    """分钟下标 m 所在的 K 线下标。"""
    return int(np.searchsorted(B["first"], m, "right") - 1)


# =====================================================================================
# MT5 内置指标口径（照第 32/41/53 批）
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


def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)。"""
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if len(x) < n: return out
    W = np.lib.stride_tricks.sliding_window_view(x, n)
    mu = W.mean(1); md = np.abs(W - mu[:, None]).mean(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[n - 1:] = np.where(md != 0, (x[n - 1:] - mu) / (0.015 * md), 0.0)
    return out


def cci_open(C, O, n):
    """第 k 根开盘那一刻的 CCI(n, 收盘)：窗口 = 前 n−1 根收盘 + 本根开盘价。"""
    C = np.asarray(C, float); O = np.asarray(O, float); N = len(C); out = np.full(N, np.nan)
    if N <= n: return out
    W = np.lib.stride_tricks.sliding_window_view(C, n - 1)
    k0 = n - 1
    for s0 in range(0, len(W), 20000):
        blk = W[s0:s0 + 20000]; kk = np.arange(s0 + k0, s0 + k0 + len(blk)); ok = kk < N
        blk = blk[ok]; kk = kk[ok]; ov = O[kk]
        mu = (blk.sum(1) + ov) / n
        md = (np.abs(blk - mu[:, None]).sum(1) + np.abs(ov - mu)) / n
        with np.errstate(invalid="ignore", divide="ignore"):
            out[kk] = np.where(md != 0, (ov - mu) / (0.015 * md), 0.0)
    return out


def ema_open(C, O, n):
    """第 k 根开盘那一刻的 EMA(n)（本根收盘 = 开盘价）：α·O[k] + (1−α)·EMA[k−1]。"""
    a = 2.0 / (n + 1); return a * np.asarray(O, float) + (1 - a) * shf(ema(np.asarray(C, float), n))


def lwma_fast(x, n):
    """MT5 LWMA（权重 1..n，最新权重最大）。"""
    x = np.asarray(x, float); w = np.arange(n, 0, -1, dtype=float)
    out = np.full(len(x), np.nan)
    if len(x) >= n: out[n - 1:] = np.convolve(x, w, "valid") / w.sum()
    return out


@njit(cache=False)
def _ema0(x, n):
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


def demarker_mt5(B, n):
    """MT5 DeMarker.mq5：DeMax = max(H−H[−1],0)，DeMin = max(L[−1]−L,0)（第 0 根为 0），各取 n 期 SMA；DeM = a/(a+b)，分母 0 时为 0。"""
    h, l = B["h"], B["l"]
    dmx = np.r_[0.0, np.maximum(np.diff(h), 0)]; dmn = np.r_[0.0, np.maximum(-np.diff(l), 0)]
    a = sma(dmx, n); b = sma(dmn, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(a + b != 0, a / (a + b), 0.0)


def rvi_mt5(B, n=10):
    """MT5 RVI.mq5：RVI = Σ_n[(C−O)+2(C1−O1)+2(C2−O2)+(C3−O3)] / Σ_n[(H−L)+2(…)+…]，信号 = (R+2R1+2R2+R3)/6。"""
    co = B["c"] - B["o"]; hl = B["h"] - B["l"]
    v1 = co + 2 * sh(co) + 2 * sh(co, 2) + sh(co, 3); v2 = hl + 2 * sh(hl) + 2 * sh(hl, 2) + sh(hl, 3)
    s1 = rsum(v1, n); s2 = rsum(v2, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(s2 != 0, s1 / s2, s1)
    sg = (r + 2 * sh(r) + 2 * sh(r, 2) + sh(r, 3)) / 6.0
    return r, sg


def macd_main(C, f, s): return ema(C, f) - ema(C, s)


# =====================================================================================
# 自定义指标
# =====================================================================================
@njit(cache=False)
def _qqe_tr(xr, dar):
    """QQECloud 的跟踪线 IndBuffer2：dar 还没有值（源码里是 EMPTY_VALUE×4.236=inf）时按源码推演结果恒为 0。"""
    n = len(xr); tr = np.zeros(n); prev_x = 50.0; t = 0.0
    for bar in range(1, n):
        x = xr[bar]; dv = t
        if not (dar[bar] == dar[bar]) or not (x == x):
            t = 0.0
        elif x < t:
            t = x + dar[bar]
            if prev_x < dv and t > dv: t = dv
        elif x > t:
            t = x - dar[bar]
            if prev_x > dv and t < dv: t = dv
        tr[bar] = t
        if x == x: prev_x = x
        else: prev_x = 50.0 if bar == 0 else prev_x
    return tr


def ind_qqecloud(B, rsi_p=14, SF=5, DARFACTOR=4.236, method=0, phase=15):
    """QQECloud.mq5（1645）：RSI14（MT5）→ XMA(SMA5, begin 15) = xrsi（缓冲 0）；|xrsi − 上一根 xrsi|（第 1 根的「上一根」= 50）
    → XMA(SMA27, begin 20) → XMA(SMA27, begin 47) → ×4.236 = dar；跟踪线（缓冲 1）：xrsi 在线下 → 线 = xrsi + dar（上一根 xrsi
    在旧线下而新线高过旧线时保持旧线），在线上 → xrsi − dar（对称）。"""
    C = B["c"].astype(float); r = rsi_mt5(C, rsi_p)
    m1 = rsi_p + 1; W = 2 * rsi_p - 1
    xr = SM.xma(method, r, SF, phase, begin=m1)
    prev = shf(xr); prev[1] = 50.0
    mom = np.abs(prev - xr)
    m2 = m1 + SM.get_start_bars(method, SF, phase); m3 = m2 + SM.get_start_bars(method, W, phase)
    xm = SM.xma(method, mom, W, phase, begin=m2)
    xxm = SM.xma(method, xm, W, phase, begin=m3)
    tr = _qqe_tr(np.asarray(xr, float), np.asarray(xxm * DARFACTOR, float))
    return xr, tr, m3 + SM.get_start_bars(method, W, phase)


def ind_vinini_trend_lrma(B, lrma_p=13, m1=0, len1=3, ph1=15, step=10, count=10, m2=4, len2=20, ph2=100, ipc=1):
    """VininI_Trend_LRMA.mq5（1366，EA 传 MA_Count=10）：LRMA13 = 3·LWMA13 − 2·SMA13（begin 0）；对 10 条 SMA(LRMA)（周期 3,13,…,93，
    begin 13）数 LRMA 在上方 +1、否则 −1（均线还没值也算 −1），res = 100·sum/10；再 JJMA(20, 相位 100, begin 13+93=106)。"""
    p = PS(B, ipc).astype(float)
    lr = 3 * SM.lwma(p, lrma_p, begin=0) - 2 * SM.sma(p, lrma_p, begin=0)
    s = np.zeros(len(p))
    for k in range(count):
        xl = SM.xma(m1, lr, len1 + k * step, ph1, begin=lrma_p)
        with np.errstate(invalid="ignore"):
            s += np.where(lr > xl, 1.0, -1.0)
    res = 100.0 * s / count
    b2 = lrma_p + SM.get_start_bars(m1, len1 + step * (count - 1), ph1)
    return SM.xma(m2, res, len2, ph2, begin=b2)


def ind_change_of_volatility(B, mp=1, short=6, long_=100):
    """ChangeOfVolatility.mq5（1366）：mom = 收盘 − mp 根前收盘；100·StdDev(mom, 6) / StdDev(mom, 100)（Kositsin StdDevSeries，系数 2 两边约掉），
    长 StdDev 为 0 时取 0。"""
    C = B["c"].astype(float)
    mom = SM.momentum(C, mp, begin=0)
    sl_ = SM.sma(mom, long_, begin=mp); stl = SM.stddev(mom, nz(sl_), long_, 2.0, begin=mp)
    ss_ = SM.sma(mom, short, begin=mp); sts = SM.stddev(mom, nz(ss_), short, 2.0, begin=mp)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(stl != 0, 100 * sts / np.where(stl == 0, 1, stl), 0.0)


def ind_marsi_trigger(B, nr=3, nrl=13, nm=5, nml=10):
    """MaRsi-Trigger（1129，EA 自己按同样公式算）：sign(EMA5−EMA10) + sign(RSI3(加权价) − RSI13(中价))，取值 −2..2（EA 用未截断的和）。"""
    C = B["c"].astype(float); Hh, Ll = B["h"], B["l"]
    w = (Hh + Ll + 2 * C) / 4.0; md = (Hh + Ll) / 2.0
    e1 = ema(C, nm); e2 = ema(C, nml); r1 = rsi_mt5(w, nr); r2 = rsi_mt5(md, nrl)
    return np.sign(e1 - e2) + np.sign(r1 - r2)


@njit(cache=False)
def _trend_cf_k(p):
    n = len(p); xp = np.zeros(n); xn = np.zeros(n); yp = np.zeros(n); yn = np.zeros(n)
    for b in range(1, n):
        d = p[b] - p[b - 1]
        if d > 0:
            xp[b] = d; yp[b] = d + yp[b - 1]
        else:
            xn[b] = -d; yn[b] = -d + yn[b - 1]
    return xp, xn, yp, yn


def ind_colortrend_cf(B, period=30):
    """ColorTrend_CF.mq5（1355）：dP = 收 − 前收；上涨根 x+ = dP、y+ = 连续上涨累计；否则（含持平）x− = −dP、y− = 连续累计。
    最近 30 根：上线 = Σx+ − Σy−，下线 = Σx− − Σy+（÷_Point 不影响交叉）。从第 30 根起。"""
    xp, xn, yp, yn = _trend_cf_k(B["c"].astype(float))
    up = rsum(xp, period) - rsum(yn, period); dn = rsum(xn, period) - rsum(yp, period)
    up[:period] = np.nan; dn[:period] = np.nan
    return up, dn


def ind_linregslope_v2(B, L=12, trig_shift=1, method=0, phase=15):
    """ColorLinearRegSlope_V2.mq5（1232）：S = SMA12(收)（begin 0）；对最近 12 个 S（iii=0 为最新）算
    Slope = (n·ΣiS − Σi·ΣS)/(Σi² 写反了号的 Divisor)、Intercept = (ΣS − Slope·Σi)/n，Reg（缓冲 0）= Intercept + Slope·10
    （TriggerShift=1 ⇒ TrigShift = 12−1−1 = 10；因为 Divisor 符号反了，结果等于普通回归在 1 根前那点的拟合值）；
    Trigger（缓冲 1）= 2·Reg − Reg[−1]，从第 15 根起。"""
    C = B["c"].astype(float); S = SM.xma(method, C, L, phase, begin=0)
    if trig_shift > L - 2: ts, ts_ = 1, L - 2
    else: ts, ts_ = L - 1 - trig_shift, trig_shift
    SumX = L * (L - 1) * 0.5; SumXX = (L - 1.0) * L * (2.0 * L - 1.0) / 6.0; Div = SumX * SumX - L * SumXX
    SY = rsum(S, L)
    kern = np.arange(L, dtype=float)            # iii 权重，np.convolve 翻转：S[b−iii] 乘 iii
    SXY = np.full(len(S), np.nan)
    if len(S) >= L: SXY[L - 1:] = np.convolve(S, kern, "valid")
    slope = (L * SXY - SumX * SY) / Div; icpt = (SY - slope * SumX) / L
    reg = icpt + slope * ts; reg[:L] = np.nan
    trg = 2.0 * reg - shf(reg, ts_)
    mrt = SM.get_start_bars(method, 1, phase) + L + trig_shift
    trg[:mrt + 1] = np.nan
    return reg, trg


def ind_3rdgenxma(B, method=1, L=50, phase=15, ipc=6):
    """3rdGenXMA.mq5（1069）：x1 = EMA100(典型价)，x2 = EMA50(x1)（begin = GetStartBars(EMA)=0），λ = 2，α = λ(99)/(100−λ)；
    线 = (α+1)·x1 − α·x2。"""
    p = PS(B, ipc).astype(float); Ls = 2 * L
    lam = Ls / L; alpha = lam * (Ls - 1) / (Ls - lam)
    x1 = SM.xma(method, p, Ls, phase, begin=0)
    x2 = SM.xma(method, x1, L, phase, begin=SM.get_start_bars(method, Ls, phase))
    return (alpha + 1) * x1 - alpha * x2


@njit(cache=False)
def _fisher_m11_k(hh, ll, h, l, res, ps, isx):
    n = len(h); ind = np.zeros(n); fp = 0.0
    for bar in range(1, n):
        HH = hh[bar]; LL = ll[bar]
        if HH - LL < res[bar]: HH = LL + res[bar]
        GR = HH - LL; mid = (h[bar] + l[bar]) / 2.0
        if GR != 0: pl = 2.0 * (mid - LL) / GR - 1.0
        else: pl = 0.99
        fish = ps * fp + (1.0 - ps) * pl
        sl_ = min(fish, 0.99); sl_ = max(sl_, -0.99)
        df = 1.0 - sl_
        fi = np.log((1 + sl_) / df) if df != 0 else 0.0
        ind[bar] = isx * ind[bar - 1] + (1.0 - isx) * fi
        fp = fish
    return ind


def ind_colorfisher_m11(B, P, rp=10, ps=0.3, isx=0.3, hi=1.01, lo=-1.01):
    """ColorFisher_m11.mq5（18785）：最近 10 根（含本根，开头不足 10 根时有几根算几根）最高/最低；位置 = 2(中价−最低)/区间 − 1；
    Fish = 0.3·上一 Fish + 0.7·位置，夹到 ±0.99；ln((1+F)/(1−F)) 再 0.3/0.7 平滑。颜色（缓冲 1）：> 1.01 → 0，0..1.01 → 1，0 → 2，
    −1.01..0 → 3，< −1.01 → 4（从第 11 根起）。区间下限 0.1·_Point = 0.01 个 4 位点。"""
    hh = pd.Series(B["h"]).rolling(rp, min_periods=1).max().to_numpy()
    ll = pd.Series(B["l"]).rolling(rp, min_periods=1).min().to_numpy()
    res = nz(0.01 * np.asarray(P, float))
    v = _fisher_m11_k(hh, ll, B["h"].astype(float), B["l"].astype(float), res, ps, isx)
    col = np.full(len(v), 2.0)
    col = np.where(v > 0, np.where(v > hi, 0.0, 1.0), col)
    col = np.where(v < 0, np.where(v < lo, 4.0, 3.0), col)
    col[:rp + 1] = np.nan
    return v, col


def ind_cmo(B, n=14):
    """CMO.mq5（1141）：MA = SMA14(收)；dP = MA − 前 MA，正部分记 Bulls、负部分记 Bears，各取最近 14 根之和（从第 15 根起算，之前当 0）；
    CMO = 100·(ΣBulls − ΣBears)/(ΣBulls + ΣBears)，和为 0 时 0。"""
    m = sma(B["c"].astype(float), n); d = m - shf(m)
    st = n + 1; d[:st] = 0.0; d = nz(d)
    bu = 0.5 * (np.abs(d) + d); be = 0.5 * (np.abs(d) - d)
    sb = pd.Series(bu).rolling(n, min_periods=1).sum().to_numpy(); se = pd.Series(be).rolling(n, min_periods=1).sum().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(sb + se != 0, (sb - se) / np.where(sb + se == 0, 1, sb + se) * 100, 0.0)
    v[:st] = np.nan
    return v


@njit(cache=False)
def _extremum_k(Hh, Ll, N):
    n = len(Hh); s = np.full(n, np.nan)
    for bar in range(N - 1, n):
        nn = 0.0; mm = 0.0
        for i in range(N):
            if Hh[bar] > Hh[bar - i] and Hh[bar] - Hh[bar - i] > nn: nn = Hh[bar] - Hh[bar - i]
        for i in range(N):
            if Ll[bar] < Ll[bar - i] and Ll[bar] - Ll[bar - i] < mm: mm = Hh[bar] - Ll[bar - i]
        s[bar] = nn + mm
    return s


def ind_extremum(B, N=20):
    """Extremum.mq5（1235）：n = 最近 20 根里 本根最高 − 某根最高 的最大正值；m 的循环源码写成「条件用最低价、赋值用 本根最高 − 那根最低」
    （照字面：m 一旦变正，之后每个最低价比本根低的位置都会把 m 改写成 本根最高 − 那根最低）。sum = n + m；
    缓冲 5（Uph）= sum（>0 时），缓冲 3（Dnh）= sum（<0 时），否则 0。"""
    s = _extremum_k(B["h"].astype(float), B["l"].astype(float), N)
    with np.errstate(invalid="ignore"):
        return np.where(s > 0, s, 0.0), np.where(s < 0, s, 0.0)


def ind_xrvi(B, m1=5, l1=10, p1=15, m2=5, l2=5, p2=15):
    """XRVI.mq5（1305）：rvi = (C−O)/(H−L)（区间 0 时 0）；主线 = JurX10(rvi)（begin 0），信号 = JurX5(主线)（begin GetStartBars(JurX)=0）。"""
    hl = B["h"] - B["l"]
    with np.errstate(invalid="ignore", divide="ignore"):
        r = np.where(hl != 0, (B["c"] - B["o"]) / np.where(hl == 0, 1, hl), 0.0)
    x = SM.xma(m1, r, l1, p1, begin=0)
    s = SM.xma(m2, x, l2, p2, begin=SM.get_start_bars(m1, l1, p1))
    return x, s


def ind_2mohlc(B, p1=24, p2=48):
    """2MoHLC_.mq5（1159）：两条 (最高+最低)/2 中线，分别取最近 24、48 根（含本根）。"""
    a = (rmax(B["h"], p1) + rmin(B["l"], p1)) / 2.0; b = (rmax(B["h"], p2) + rmin(B["l"], p2)) / 2.0
    return a, b


@njit(cache=False)
def _recount(cnt, c, size):
    c -= 1
    if c < 0: c = size - 1
    for iii in range(size):
        nb_ = iii + c
        if nb_ > size - 1: nb_ -= size
        cnt[iii] = nb_
    return c


@njit(cache=False)
def _fishercg_k(h, l, L):
    """照源码的环形缓冲（Count1 长 L、Count2 长 4，初值全 0，静态 count 从 1 开始）逐根模拟。"""
    n = len(h); f = np.full(n, np.nan); tg = np.full(n, np.nan)
    c1 = np.zeros(L, np.int64); CG = np.zeros(L); c2 = np.zeros(4, np.int64); V1 = np.zeros(4)
    k1 = 1; k2 = 1; shift = (L + 1.0) / 2.0; fprev = 0.0
    for bar in range(L, n):
        Num = 0.0; Den = 0.0
        for cc in range(L):
            pr = (h[bar - cc] + l[bar - cc]) / 2.0
            Num += (1.0 + cc) * pr; Den += pr
        CG[c1[0]] = (-Num / Den + shift) if Den != 0 else 0.0
        hh = CG[c1[0]]; ll = CG[c1[0]]
        for iii in range(L):
            tmp = CG[c1[iii]]
            if tmp > hh: hh = tmp
            if tmp < ll: ll = tmp
        V1[c2[0]] = (CG[c1[0]] - ll) / (hh - ll) if hh != ll else 0.0
        V2 = (4.0 * V1[c2[0]] + 3.0 * V1[c2[1]] + 2.0 * V1[c2[2]] + V1[c2[3]]) / 10.0
        f[bar] = 0.5 * np.log((1.0 + 1.98 * (V2 - 0.5)) / (1.0 - 1.98 * (V2 - 0.5)))
        tg[bar] = fprev; fprev = f[bar]
        if bar < n - 1:
            k1 = _recount(c1, k1, L); k2 = _recount(c2, k2, 4)
    return f, tg


def ind_fishercg(B, L=10):
    """FisherCGOscillator.mq5（2236）：CG = −Σ(1+i)·中价[t−i]/Σ中价 + (L+1)/2；在最近 L 个 CG 里归一化，4/3/2/1 加权，
    Fisher 变换 0.5·ln((1+1.98(v−0.5))/(1−1.98(v−0.5)))（缓冲 0）；Trigger（缓冲 1）= 上一根的值。"""
    return _fishercg_k(B["h"].astype(float), B["l"].astype(float), L)


def _oracle_from(c0, c1, c2, c3, r0, r1, r2, r3):
    D0 = c0 - r0; D1 = c1 - r1 - D0; s = D0 + D1; D2 = c2 - r2 - s; s = s + D2; D3 = c3 - r3 - s
    Dm = np.vstack([D0, D1, D2, D3])
    return Dm.max(0) + Dm.min(0)


def ind_oracle(B, n=55, smooth_=8):
    """Oracle.mq5（1179，Recount=true，会重画）在第 k 根开盘那一刻（EA 读信号的时刻）看到的信号线（缓冲 1）第 1、2、3 根。
    Oracle[t]：D0 = CCI[t] − RSI[t]，D1 = CCI[t+1] − RSI[t−1] − D0，D2 = CCI[t+2] − RSI[t−2] − (D0+D1)，D3 = CCI[t+3] − RSI[t−3] − (D0+D1+D2)
    （CCI 往后看 1..3 根、超过当前根时用当前根），Oracle = 最大 D + 最小 D；信号线 = 最近 8 个 Oracle 的平均。
    CCI55、RSI55 都用收盘价（MT5 口径）；当前根 k 的 CCI 按开盘那一刻算（收盘 = 开盘价）。t ≤ k−4 的 Oracle 只用已收盘数据，是定值。
    返回 (sig1, sig2, sig3)，下标是做决定的那根 k。"""
    C = B["c"].astype(float); O = B["o"].astype(float)
    CC = cci_x(C, n); CO = cci_open(C, O, n); R = rsi_mt5(C, n)
    # 定值 Oracle[t]（t 的 CCI 用到 t+3，都是已收盘）
    OF = _oracle_from(CC, np.r_[CC[1:], np.nan], np.r_[CC[2:], np.nan, np.nan],
                      np.r_[CC[3:], np.nan, np.nan, np.nan], R, shf(R, 1), shf(R, 2), shf(R, 3))
    # 特殊 Oracle：决定时刻 k，t = k − q（q = 1,2,3），CCI 下标 t+i 超过 k−1 的用 CO[k]
    SP = {}
    for q in (1, 2, 3):
        cs = []
        for i in range(4):
            lag = q - i
            cs.append(shf(CC, lag) if lag > 0 else CO)
        rs = [shf(R, q + i) for i in range(4)]
        SP[q] = _oracle_from(cs[0], cs[1], cs[2], cs[3], rs[0], rs[1], rs[2], rs[3])
    sig = {}
    for s in (1, 2, 3):
        tot = shf(rsum(OF, s + 4), 4)                       # Σ OF[t]，t = k−s−7 .. k−4
        for q in range(s, 4): tot = tot + SP[q]
        sig[s] = tot / smooth_
    for s in (1, 2, 3): sig[s][:n + smooth_ + 5] = np.nan
    return sig[1], sig[2], sig[3]


def ind_coeffofline_true(B, n=5, symbol_sign=1.0):
    """ColorCoeffofLine_true.mq5（1151）：中价 M；SMMA5(中价)（MT5 iMA，ma_shift = 3 ⇒ 第 t 根的值是第 t−3 根的 SMMA）。
    最近 5 根（t−4..t，最新权重 5）：TY = ΣM，ZY = Σ M·权重，AY = (TY + (55 − 2·ZY)·5/15)/15；SMMA 同样得 AI。
    值 = 1000·ln(AY/AI)（源码只对 EURUSD 等 8 个外汇品种乘 −1000，其它品种 +1000；AY/AI ≤ 0 时 ln 无意义 → NaN）。"""
    M = (B["h"] + B["l"]) / 2.0
    sm = shf(SM.smma(M, n, begin=0), 3)
    wts = np.arange(n, 0, -1, dtype=float)            # convolve 翻转：最新一根乘 n
    def zsum(x):
        out = np.full(len(x), np.nan)
        if len(x) >= n: out[n - 1:] = np.convolve(x, wts, "valid")
        return out
    TY = rsum(M, n); ZY = zsum(M); TI = rsum(sm, n); ZI = zsum(sm)
    N_ = float(sum(k * k for k in range(1, n + 1))); M_ = float(sum(range(1, n + 1)))
    AY = (TY + (N_ - 2 * ZY) * n / M_) / M_; AI = (TI + (N_ - 2 * ZI) * n / M_) / M_
    with np.errstate(invalid="ignore", divide="ignore"):
        rt = AY / AI
        v = np.where(rt > 0, symbol_sign * 1000.0 * np.log(np.where(rt > 0, rt, 1.0)), np.nan)
    return v


def ind_jjrsx(B, P, JurXPeriod=8, JMAPeriod=3, JMAPhase=100):
    """ColorJJRSX.mq5（2220，照第 32 批）：dP = 收 − 前收（|dP| 为 0 时用 _Point = 0.1 个 4 位点）；RSX = 100·JurX8(dP)/JurX8(|dP|)
    （begin 1），再 JJMA(3, 相位 100, begin 2)。EA 读缓冲 0（同一条线）。"""
    p = B["c"].astype(float); d = nz(p - sh(p)); a = np.abs(d); a = np.where(a == 0, 0.1 * nz(P), a)
    d[0] = 0.0; a[0] = 0.0
    up = SM.jurx(d, JurXPeriod, begin=1); dn = SM.jurx(a, JurXPeriod, begin=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        r = 100 * up / dn
    r = np.where(np.isfinite(r), r, 0.0)
    return SM.jjma(r, JMAPeriod, JMAPhase, begin=2)


def ind_cronex_demarker(B, n=25, m=0, fast=14, slow=25, ph=15):
    """CronexDeMarker.mq5（2398）：MT5 DeMarker25；A = XMA(SMA14)（begin 25），B = XMA(SMA25)(A)（begin 25+14=39）。"""
    dm = demarker_mt5(B, n)
    a = SM.xma(m, dm, fast, ph, begin=n)
    b = SM.xma(m, nz(a), slow, ph, begin=n + SM.get_start_bars(m, fast, ph))
    return a, b


@njit(cache=False)
def _lag_fil_step(price, g, w, i, c0, c1, c2, c3):
    if g <= 0: return price
    if i > 0:
        f0 = (1.0 - g) * price + g * w[0]
        f1 = -g * f0 + w[0] + g * w[1]
        f2 = -g * f1 + w[1] + g * w[2]
        f3 = -g * f2 + w[2] + g * w[3]
    else:
        f0 = price; f1 = price; f2 = price; f3 = price
    w[0] = f0; w[1] = f1; w[2] = f2; w[3] = f3
    return (c0 * f0 + c1 * f1 + c2 * f2 + c3 * f3) / (c0 + c1 + c2 + c3)


@njit(cache=False)
def _laguerre_rsi_k(x, gamma, sg, c0, c1, c2, c3):
    n = len(x); out = np.zeros(n); L = np.zeros(4); wf = np.zeros(4)
    for i in range(n):
        if i > 0:
            L0 = (1.0 - gamma) * x[i] + gamma * L[0]
            L1 = -gamma * L0 + L[0] + gamma * L[1]
            L2 = -gamma * L1 + L[1] + gamma * L[2]
            L3 = -gamma * L2 + L[2] + gamma * L[3]
        else:
            L0 = x[i]; L1 = x[i]; L2 = x[i]; L3 = x[i]
        lr = 0.0
        if i > 0:
            cu = 0.0; cd = 0.0
            if L0 >= L1: cu = L0 - L1
            else: cd = L1 - L0
            if L1 >= L2: cu += L1 - L2
            else: cd += L2 - L1
            if L2 >= L3: cu += L2 - L3
            else: cd += L3 - L2
            lr = cu / (cu + cd) if cu + cd != 0 else 0.0
        L[0] = L0; L[1] = L1; L[2] = L2; L[3] = L3
        out[i] = _lag_fil_step(lr, sg, wf, i, c0, c1, c2, c3)
    return out


def ind_laguerre_rsi_filter(B, gamma=0.8, sgamma=0.001, sspeed=2):
    """Laguerre_RSI_with_Laguerre_filter.mq5（19550）缓冲 2（osc）：收盘价的 Laguerre RSI（γ 0.8，CU/(CU+CD)，和为 0 时 0），
    再用 Laguerre 滤波（γ 0.001，速度 2 ⇒ 系数 1,2,2,1）平滑。"""
    cf = {0: (1, 1, 1, 1), 1: (1, 1, 2, 1), 2: (1, 2, 2, 1), 3: (2, 2, 2, 1), 4: (2, 3, 2, 1), 5: (3, 3, 2, 1), 6: (4, 3, 2, 1)}[max(0, min(6, sspeed))]
    return _laguerre_rsi_k(B["c"].astype(float), gamma, sgamma, *[float(v) for v in cf])


def ind_emaangle(B, P, n=34, start=6, end=0):
    """emaangle.mq5（19550）：角度 = mFactor·(EMA34[t−end] − EMA34[t−start])，mFactor = 10000/(start−end)（非 USDJPY）。
    10000 = 1/(外汇 1 点)，所以换成点数：角度 = (EMA 差 ÷ 1 点) / 6（1 点 = P[t]）。"""
    e = ema(B["c"].astype(float), n)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (shf(e, end) - shf(e, start)) / np.asarray(P, float) / (start - end)


@njit(cache=False)
def _ibs_up_k(E1, porog):
    n = len(E1); up = np.zeros(n); E0 = 0.0
    for bar in range(1, n):
        e = E1[bar]
        if e == e:
            raz = e - E0
            if abs(raz) > porog:
                if raz > 0: E0 = e - porog
                if raz < 0: E0 = e + porog
        up[bar] = E0
    return up


def ind_ibs_rsi_cci_v4(B, P, ibs_p=5, rsi_p=14, cci_p=14, porog=50, rng=25, smp=3):
    """IBS_RSI_CCI_v4.mq5（17527）：IBS = (C−L)/max(H−L, _Point) 的 SMA5（begin 1）；
    E1 = [700·(IBS−0.5) + CCI14(中价) + 9·(RSI14(收)−50)]/3（posit=−1 与三个 k=−1 相乘后的符号）；
    Up（缓冲 0）：上一根 Up 与 E1 差超过 50 时拉到 E1 ∓ 50，否则不动（第 0 根 = 0）；
    Dn（缓冲 1）= [SMA3(最近 25 根 Up 最高) + SMA3(最近 25 根 Up 最低)]/2（begin 14+5+25+1 = 45）。"""
    hl = np.maximum(B["h"] - B["l"], 0.1 * nz(P))
    with np.errstate(invalid="ignore", divide="ignore"):
        ser = (B["c"] - B["l"]) / hl
    x = SM.sma(ser, ibs_p, begin=1)
    cc = cci_x((B["h"] + B["l"]) / 2.0, cci_p); rr = rsi_mt5(B["c"].astype(float), rsi_p)
    E1 = ((x - 0.5) * 100.0 * 7.0 + cc + (rr - 50.0) * 9.0) / 3.0
    E1[:max(rsi_p, cci_p) + ibs_p] = np.nan
    up = _ibs_up_k(np.asarray(E1, float), float(porog))
    E3 = pd.Series(up).rolling(rng, min_periods=1).max().to_numpy(); E4 = pd.Series(up).rolling(rng, min_periods=1).min().to_numpy()
    b2 = max(rsi_p, cci_p) + ibs_p + rng + 1
    dn = (SM.sma(E3, smp, begin=b2) + SM.sma(E4, smp, begin=b2)) / 2.0
    return up, dn


@njit(cache=False)
def _round_color(x, u, start, upc, dnc):
    """*_Digit 指标：线值按 u（= _Point·10^Digit）取整；取整后比上一根高 → upc，低 → dnc，相等 → 沿用上一根颜色。照第 42 批。"""
    n = len(x); col = np.full(n, np.nan); last = np.nan
    for i in range(start, n):
        if not (np.isfinite(x[i]) and np.isfinite(x[i - 1]) and np.isfinite(u[i]) and u[i] > 0):
            continue
        tr = np.floor(x[i] / u[i] + 0.5) - np.floor(x[i - 1] / u[i] + 0.5)
        if tr > 0: last = upc
        elif tr < 0: last = dnc
        col[i] = last
    return col


def ind_xpwma_digit(B, P, iPeriod=14, iPower=2.00001, method=0, length=5, phase=15, ipc=1, digit=2):
    """ColorXPWMA_Digit.mq5（21723，与已测 21794 同一指标文件，照第 42 批）：PWMA = Σ(N−k)^2.00001·价[t−k] / Σ权重（N = 14，最新权重最大），
    从第 N 根起；再 XMA(SMA5, begin=N)，按 _Point·10^Digit（= 10 个 4 位点）取整；颜色（缓冲 1）升 2、降 0、不变沿用。"""
    p = PS(B, ipc).astype(float); n = len(p); N = int(iPeriod)
    w = np.array([(N - k) ** iPower for k in range(N)])
    pw = np.full(n, np.nan)
    if n >= N:
        W = np.lib.stride_tricks.sliding_window_view(p, N)
        pw[N - 1:] = W @ w[::-1] / w.sum()
    pw[:N] = np.nan
    xp = SM.xma(method, pw, length, phase, begin=N)
    u = 10 ** (digit - 1) * np.asarray(P, float)
    return _round_color(xp, u, N + SM.get_start_bars(method, length, phase) + 1, 2.0, 0.0)


# ---------------- RMA_Engine（75473）：RmaCore + RegimeDetector + AdverseMonitor ----------------
@njit(cache=False)
def _rma_regime_k(rg, first, hist, lb, eps_lo, eps_hi, slope_th, var_lo, z_exp):
    """CRegimeDetector::Calculate（hist_lookback=100 的分支）。返回 0 扩张 1 收缩 2 转收缩 3 转扩张 4 未知；first 之前为 −1（EMPTY）。"""
    n = len(rg); reg = np.full(n, -1, np.int64); DBL = 1.7976931348623157e308
    for i in range(first, n):
        prev = reg[i - 1] if i > first else 4
        st = i - hist + 1
        if st < first: st = first
        lo = DBL; hi = 0.0
        for k in range(st, i + 1):
            if rg[k] < lo and rg[k] > 0.0: lo = rg[k]
            if rg[k] > hi: hi = rg[k]
        if lo <= 0.0 or lo == DBL or hi <= 0.0:
            reg[i] = 4; continue
        cur = rg[i]
        # Slope
        slope = 0.0
        if i >= lb:
            sx = 0.0; sy = 0.0; sxy = 0.0; sxx = 0.0
            for jj in range(lb):
                x = float(jj); y = rg[i - lb + 1 + jj]
                sx += x; sy += y; sxy += x * y; sxx += x * x
            den = lb * sxx - sx * sx
            if abs(den) >= 1e-10: slope = (lb * sxy - sx * sy) / den
        # ZScore
        s1 = 0.0; s2 = 0.0; cnt = 0
        for k in range(st, i + 1):
            if rg[k] > 0.0:
                s1 += rg[k]; s2 += rg[k] * rg[k]; cnt += 1
        z = 0.0
        if not (i - st < 2 or cnt < 2):
            mean = s1 / cnt; var = s2 / cnt - mean * mean
            if var > 0.0: z = (cur - mean) / np.sqrt(var)
        # VariationRatio
        vr = 1.0
        if i >= lb:
            s1 = 0.0; s2 = 0.0
            for jj in range(lb):
                v = rg[i - lb + 1 + jj]; s1 += v; s2 += v * v
            mean = s1 / lb
            if mean < 1e-10: vr = 0.0
            else:
                var = s2 / lb - mean * mean
                vr = np.sqrt(var) / mean if var > 0.0 else 0.0
        rmin_ = cur / lo; rmax_ = cur / hi
        ce = rmin_ < 1.5 and rmax_ < eps_lo
        if ce and (vr < var_lo or abs(slope) < slope_th):
            reg[i] = 1; continue
        if (rmax_ > 0.7 and rmin_ > eps_hi) or (z > z_exp and rmin_ > 2.0):
            reg[i] = 0; continue
        if rmax_ > eps_lo and rmax_ < 1.0 and rmin_ > 1.0 and rmin_ < eps_hi:
            if slope < -slope_th or z < 0.0: reg[i] = 2
            elif slope > slope_th or z > 0.0: reg[i] = 3
            else: reg[i] = prev
            continue
        reg[i] = 0 if prev == 4 else prev
    return reg


def rma_engine(C, W=106, lb=20, hist=100, eps_lo=0.15, eps_hi=3.0, slope_th=0.0001, var_lo=0.1, z_exp=1.0, adv_lb=10):
    """RMA_Engine.mq5（75473）：窗口 W=106 根收盘，sma = 均值；f_w = 窗口里 ≤ 最新收盘的个数 / W（RmaCore::Fractile）；
    rma_w = sma/最新 − 1，rma_min = sma/最低 − 1，rma_max = sma/最高 − 1，range = (最高−最低)/sma；从第 W 根起。
    regime 从第 W+20 根起（CRegimeDetector，range 的 100 根包络、20 根斜率和变异系数、z 分数）；
    d_med_w = f_w − 0.5；D_k = 最近 10 步 d_med_w 上升次数 /（上升+下降），从第 W+10 根起。"""
    C = np.asarray(C, float); n = len(C)
    fw = np.full(n, np.nan); rw = np.full(n, np.nan); rmn = np.full(n, np.nan); rmx = np.full(n, np.nan); rg = np.full(n, np.nan)
    if n > W:
        Wv = np.lib.stride_tricks.sliding_window_view(C, W)[1:]          # 窗口结束于 i = W..n−1
        idx = np.arange(W, n)
        sm_ = Wv.mean(1); last = Wv[:, -1]; mn = Wv.min(1); mx = Wv.max(1)
        fw[idx] = (Wv <= last[:, None]).sum(1) / W
        rw[idx] = sm_ / last - 1; rmn[idx] = sm_ / mn - 1; rmx[idx] = sm_ / mx - 1; rg[idx] = (mx - mn) / sm_
    reg = _rma_regime_k(nz(rg), W + lb, hist, lb, eps_lo, eps_hi, slope_th, var_lo, z_exp)
    dm = fw - 0.5
    dd = dm - shf(dm)
    inc = rsum((dd > 0).astype(float), adv_lb); dec = rsum((dd < 0).astype(float), adv_lb)
    dk = np.where(inc + dec > 0, inc / np.where(inc + dec == 0, 1, inc + dec), 0.5)
    dk[:W + adv_lb] = np.nan
    return dict(fw=fw, rw=rw, rmin=rmn, rmax=rmx, dm=dm, dk=dk, reg=reg)


# ---------------- RegimeRouter（77535）的内部统计量 ----------------
@njit(cache=False)
def _hurst_k(C, nb):
    """HurstRS：对每根 j，用到 j 为止的 nb 个对数收益（块长 8,16,32,…,≤nb/4），R/S 均值的 log-log 斜率；不足 3 个点为 NaN。"""
    n = len(C); out = np.full(n, np.nan); r = np.empty(nb)
    for j in range(nb, n):
        ok = True
        for i in range(nb):
            a = C[j - nb + i]; b = C[j - nb + i + 1]
            if a <= 0 or b <= 0: ok = False; break
            r[i] = np.log(b / a)
        if not ok: continue
        lx = np.empty(16); ly = np.empty(16); pts = 0
        bl = 8
        while bl <= nb // 4:
            blocks = nb // bl
            if blocks < 1: break
            srs = 0.0; used = 0
            for bb in range(blocks):
                off = bb * bl; mean = 0.0
                for i in range(bl): mean += r[off + i]
                mean /= bl
                var = 0.0; cum = 0.0; mnc = 0.0; mxc = 0.0
                for i in range(bl):
                    dv = r[off + i] - mean; var += dv * dv; cum += dv
                    if cum < mnc: mnc = cum
                    if cum > mxc: mxc = cum
                var /= bl; sd = np.sqrt(var); rngv = mxc - mnc
                if sd > 0 and rngv > 0:
                    srs += rngv / sd; used += 1
            if used > 0:
                av = srs / used
                if av > 0:
                    lx[pts] = np.log(float(bl)); ly[pts] = np.log(av); pts += 1
            bl *= 2
        if pts < 3: continue
        sx = 0.0; sy = 0.0; sxy = 0.0; sxx = 0.0
        for i in range(pts):
            sx += lx[i]; sy += ly[i]; sxy += lx[i] * ly[i]; sxx += lx[i] * lx[i]
        den = pts * sxx - sx * sx
        if abs(den) < 1e-12: continue
        out[j] = (pts * sxy - sx * sy) / den
    return out


@njit(cache=False)
def _ac1_k(C, nb):
    """Lag1AutoCorr：到 j 为止的 nb 个对数收益的一阶自相关（分母为 0 时 NaN）。"""
    n = len(C); out = np.full(n, np.nan); r = np.empty(nb)
    for j in range(nb, n):
        for i in range(nb): r[i] = np.log(C[j - nb + i + 1] / C[j - nb + i])
        mean = r.mean(); num = 0.0; den = 0.0
        for i in range(nb):
            dv = r[i] - mean; den += dv * dv
            if i < nb - 1: num += dv * (r[i + 1] - mean)
        if den > 0: out[j] = num / den
    return out


# =====================================================================================
# EA 函数
# =====================================================================================
def X22122(D, c):   # Tunnel Method（H1）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"].astype(float)
    s160 = sma(C, 160); s80 = sma(C, 80); s20 = sma(C, 20)
    # 指标水平平移：第二条 ma_shift 1、第三条 2 ⇒ 缓冲[第 i 根] = 原均线[i−1]、[i−2]；shift 0 → 刚收盘的 j
    with np.errstate(invalid="ignore"):
        buy = (shf(s20, 3) < shf(s160, 1) - 0.5 * P) & (shf(s20, 2) > s160 + 0.5 * P)
        sell = (shf(s20, 3) > shf(s80, 2) + 0.5 * P) & (shf(s20, 2) < shf(s80, 1) - 0.5 * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:165] = 0
    z = np.zeros(len(C), bool)

    def stf(j, d, e):
        p = P[j]
        return e - d * 50 * p, e + d * 50 * p, 5 * p, 5 * p, 0.0
    return book(D, B, ent, z, z, stf, c, "mt5_22122_TunnelMethod", "H1")


def X1645(D, c):   # Exp_QQECloud（M30，只在服务器 08:00 开仓，23:59 平仓）
    tf = "M30"; B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]
    up, dn, mr = ind_qqecloud(B)
    with np.errstate(invalid="ignore"):
        bull = up > dn; bear = up < dn
    nxt_open = np.r_[B["t"][1:], B["t"][-1] + 30 * MIN]                 # 第 j+1 根的开盘时间
    at8 = srv_minute_of_day(nxt_open) == 8 * 60
    ent = np.where(bull & at8, 1, np.where(bear & at8, -1, 0)); ent[:mr + 4] = 0
    # 08:00 开仓 → 23:59 那一分钟强平（959 分钟）；期间反向信号在下一根开盘平仓
    return run_book2(D, B, ent, bear, bull, stopsP(P, 100, 200, 0), 0, c, "mt5_1645_QQECloud", tf, maxhold=959)


def X1366(D, c):   # Exp_VininI_Trend_LRMA（H4，BREAKDOWN 模式 + ChangeOfVolatility 过滤）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    v = ind_vinini_trend_lrma(B); tr = ind_change_of_volatility(B)
    pv = shf(v)
    with np.errstate(invalid="ignore"):
        up = v > 10; dn = v < -10
        bo = up & (pv <= 10) & (tr > 60); so = dn & (pv >= -10) & (tr > 60)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1366_VininI_Trend_LRMA", tf, warm=13 + 93 + 30 + 4)


def X77094(D, c):   # SMC Liquidity Sweep Scalper（H1）
    tf = "H1"; B = bars(D, H); ea = "mt5_77094_SMC_LiquiditySweep"
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    O, Hh, Ll, C = B["o"], B["h"], B["l"], B["c"]
    A = atr(B, 14); e50 = ema(C.astype(float), 50)
    out = []; busy = False; xm = 0
    shp = 0.0; shs = True; slp_ = 0.0; sls = True
    pend = False; pbuy = False; obh = obl = ext = 0.0; waited = 0
    for k in range(60, nb):
        m0 = first[k]
        if busy:
            if xm < m0: busy = False
            else: continue
        j = k - 1
        # UpdateSwingPoints：枢轴 = k−6，左右各 5 根（都已收盘），相等不算破坏
        pv = k - 6
        isH = True; isL = True
        for kk in range(1, 6):
            if Hh[pv - kk] > Hh[pv] or Hh[pv + kk] > Hh[pv]: isH = False
            if Ll[pv - kk] < Ll[pv] or Ll[pv + kk] < Ll[pv]: isL = False
        if isH: shp = Hh[pv]; shs = False
        if isL: slp_ = Ll[pv]; sls = False
        a = A[j]
        if pend:
            waited += 1
            if waited > 3:
                pend = False; continue
            conf = (C[j] > obh) if pbuy else (C[j] < obl)
            if not conf: continue
            if not (a > 0):
                pend = False; continue
            if Hh[j] - Ll[j] < 0.3 * a:
                pend = False; continue
            d = 1 if pbuy else -1; e = o[m0]
            sl = ext - d * 0.1 * a; sd = abs(e - sl)
            if sd < 0.5 * a or d * (e - sl) <= 0:
                pend = False; continue
            tp = e + d * 2.0 * sd
            cap = min(m0 + MAXHOLD_MIN, n)
            m, px, why = sim(o, h, l, m0, cap, d, e, sl, tp, 0.0, 0, False)
            out.append(rec(D, ea, c, tf, m0, m, d, e, px, why)); busy = True; xm = m
            # 源码开仓成功后不清 g_pendingActive：平仓后若仍在 3 根确认期内会按同一扫单再进（照字面）
        else:
            if not (a > 0): continue
            md = 0.15 * a
            if (not shs) and shp > 0 and Hh[j] > shp + md and C[j] < shp:
                shs = True
                if O[k] < e50[j]:              # TrendAllowsSell：H1 当前根收盘(=开盘价) < 当前根 EMA50 ⇔ 开盘价 < 上一根 EMA50
                    pend = True; pbuy = False; obh = max(O[j], C[j]); obl = min(O[j], C[j]); ext = Hh[j]; waited = 0
                continue
            if (not sls) and slp_ > 0 and Ll[j] < slp_ - md and C[j] > slp_:
                sls = True
                if O[k] > e50[j]:
                    pend = True; pbuy = True; obh = max(O[j], C[j]); obl = min(O[j], C[j]); ext = Ll[j]; waited = 0
    return out


def X19573(D, c):   # Momo_trades（H1）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"].astype(float)
    m = macd_main(C, 12, 26)
    def M(s): return shf(m, s - 1)              # shift s（新 K 线 k=j+1 时）= 第 j+1−s 根
    with np.errstate(invalid="ignore"):
        buy = (M(5) > M(6)) & (M(6) > M(7)) & (M(7) >= 0) & (M(8) <= 0) & (M(8) > M(9)) & (M(9) > M(10))
        sell = (M(5) < M(6)) & (M(6) < M(7)) & (M(7) <= 0) & (M(8) >= 0) & (M(8) < M(9)) & (M(9) < M(10))
        s22 = sma(C, 22)
        eb = shf(C, 5) - shf(s22, 5) > 5 * P; es = shf(s22, 5) - shf(C, 5) > 5 * P
    nxt = np.r_[B["t"][1:], B["t"][-1] + H]
    hr = srv_hour(nxt); dw = srv_dow(nxt)
    eod = hr >= np.where(dw == 5, 21, 23)                # 第 j+1 根开盘时到了收盘时段 → 平仓、不开新仓
    ent = np.where(buy & eb & ~eod, 1, np.where(sell & es & ~eod, -1, 0)); ent[:40] = 0

    def stf(j, d, e):
        return e - d * 25 * P[j], 0.0, 0.0, 0.0, 10 * P[j]
    return book(D, B, ent, eod, eod, stf, c, "mt5_19573_Momo_trades", tf, bk=3, block_after_exit=True)


def X1129(D, c):   # Exp_MaRsi-Trigger（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    r = ind_marsi_trigger(B)
    last = pd.Series(np.where(r != 0, r, np.nan)).ffill().shift(1).to_numpy()   # j 之前最近一个非 0 的 res
    with np.errstate(invalid="ignore"):
        bo = (r > 0) & (last < 0); so = (r < 0) & (last > 0)
    return exp_net(D, B, bo, r < 0, so, r > 0, P, c, "mt5_1129_MaRsi-Trigger", tf, warm=13 + 3)


def X1355(D, c):   # Exp_ColorTrend_CF（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    up, dn = ind_colortrend_cf(B, 30)
    return cross_net(D, B, up, dn, P, c, "mt5_1355_ColorTrend_CF", tf, warm=30 + 4)


def X1232(D, c):   # Exp_LinearRegSlopeV2（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    reg, trg = ind_linregslope_v2(B)
    return cross_net(D, B, trg, reg, P, c, "mt5_1232_LinearRegSlopeV2", tf, warm=1 + 12 + 1 + 4)


def X1069(D, c):   # Exp_3rdGenerationXMA（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    return slope_net(D, B, ind_3rdgenxma(B), P, c, "mt5_1069_3rdGenXMA", tf, warm=4)


def X19334(D, c):   # MAMACD（H1，多空各一本账）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ea = "mt5_19334_MAMACD"
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    C = B["c"].astype(float)
    m1 = lwma_fast(B["l"].astype(float), 85); m2 = lwma_fast(B["l"].astype(float), 75); m3 = ema(C, 5)
    mc = macd_main(C, 15, 26); mp = shf(mc)
    with np.errstate(invalid="ignore"):
        below = (m3 < m1) & (m3 < m2); above = (m3 > m1) & (m3 > m2)
        lq = (mc > 0) | (mc > mp); sq = (mc < 0) | (mc < mp)
    out = []
    for d in (1, -1):
        start = 0; xm = -1
        for k in range(90, nb):
            j = k - 1; m0 = first[k]
            arm = below[j] if d > 0 else above[j]
            go = (above[j] & lq[j]) if d > 0 else (below[j] & sq[j])
            if arm: start = 1
            if go and start == 1 and xm < m0:
                e = o[m0]; p = P[j]
                if not np.isfinite(p): start = 0; continue
                cap = min(m0 + MAXHOLD_MIN, n)
                m, px, why = sim(o, h, l, m0, cap, d, e, e - d * 15 * p, e + d * 15 * p, 0.0, 0, False)
                out.append(rec(D, ea, c, tf, m0, m, d, e, px, why)); xm = m
                start = 0
    return sorted(out, key=lambda r: (r["s"], r["d"]))


def X18785(D, c):   # Exp_ColorFisher_m11（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    _, col = ind_colorfisher_m11(B, P)
    pc = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 0) & (pc > 0); so = (col == 4) & (pc < 4)
        sc = col < 2; bc = col > 2
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_18785_ColorFisher_m11", tf, warm=10 + 1 + 4)


def X1141(D, c):   # Exp_CMO（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    return zero_net(D, B, ind_cmo(B, 14), P, c, "mt5_1141_CMO", tf, warm=14 + 3)


def X1235(D, c):   # Exp_Extremum（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    uph, dnh = ind_extremum(B, 20)
    u = uph != 0; dd = dnh != 0
    bo = u & np.r_[False, dd[:-1]]
    so = dd & np.r_[False, u[:-1]]
    return exp_net(D, B, bo, dd, so, u, P, c, "mt5_1235_Extremum", tf, warm=20 + 4)


def X1305(D, c):   # Exp_XRVI（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    x, s = ind_xrvi(B)
    return cross_net(D, B, x, s, P, c, "mt5_1305_XRVI", tf, warm=8 + 4)


def X1159(D, c):   # Exp_2MoHLC（H4，Breakdown 模式）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    a, b = ind_2mohlc(B, 24, 48); C = B["c"]
    hi = np.maximum(a, b); lo = np.minimum(a, b)
    with np.errstate(invalid="ignore"):
        up = C > hi; dn = C < lo
        bo = up & (shf(C) <= shf(hi)); so = dn & (shf(C) >= shf(lo))
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1159_2MoHLC", tf, warm=48 + 4)


def X19633(D, c):   # JS_SISTEM_2（H1，M5 影线移动止损）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ea = "mt5_19633_JS_SISTEM_2"
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    C = B["c"].astype(float)
    ea_, eb_, ec_ = ema(C, 55), ema(C, 89), ema(C, 144)
    mm = macd_main(C, 13, 55); osma = mm - sma(mm, 21)
    rv, rs = rvi_mt5(B, 44)
    with np.errstate(invalid="ignore"):
        buy = (osma > 0) & (rv > rs) & (rs >= 0.04) & (ea_ > eb_) & (eb_ > ec_) & (ea_ - ec_ < 28 * P)
        sell = (osma < 0) & (rv < rs) & (rs <= -0.04) & (ea_ < eb_) & (eb_ < ec_) & (ec_ - ea_ < 28 * P)
    sell = sell & ~buy
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:150] = 0
    # 每根 H1 开盘时，此刻之前 15 根已收盘 M5 的最低价 / 最高价
    B5 = bars(D, 5 * MIN); L15 = rmin(B5["l"], 15); H15 = rmax(B5["h"], 15)
    idx = np.searchsorted(B5["t"] + 5 * MIN, B["t"], "right") - 1
    lvA = np.where(idx >= 0, L15[np.clip(idx, 0, None)], np.nan); lvB = np.where(idx >= 0, H15[np.clip(idx, 0, None)], np.nan)
    lvA = nz(lvA); lvB = nz(lvB)
    out = []; free_at = 0; il = np.flatnonzero(sell); isx = np.flatnonzero(buy)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + MAXHOLD_MIN, n)
        p = P[j]
        if cap <= s or not np.isfinite(p): continue
        e = o[s]
        m, px, why = sim_lv(o, h, l, s, cap, d, e, e - d * 35 * p, e + d * 40 * p, 0.0, 0.0, first, j + 1, 5, lvA, lvB, 1.0 * p)
        out.append(rec(D, ea, c, tf, s, m, d, e, px, why)); free_at = m if why == 0 else m + 1
    return out


def X2236(D, c):   # Exp_FisherCGOscillator（H8）
    tf = "H8"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    f, tg = ind_fishercg(B, 10)
    return cross_net(D, B, f, tg, P, c, "mt5_2236_FisherCGOscillator", tf, warm=10 + 4)


def X21345(D, c):   # AOCCI（H1，卖出条件写成和买入一样 ⇒ 只做多）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    O, Hh, Ll, C = B["o"], B["h"], B["l"], B["c"].astype(float)
    med = (Hh + Ll) / 2.0; ao = sma(med, 5) - sma(med, 34); cc = cci_x((Hh + Ll + C) / 3.0, 55)
    piv = shf((Hh + Ll + C) / 3.0)                  # rates_D1 实为当前周期 shift 1 的 K 线
    with np.errstate(invalid="ignore"):
        jump = np.zeros(len(C), bool)
        for q in range(5): jump |= np.abs(shf(O, q + 1) - shf(O, q)) >= 100 * P
        for q in range(4): jump |= np.abs(shf(O, q + 2) - shf(O, q)) >= 100 * P
        buy = (ao > 0) & (cc >= 0) & (C > piv) & ((shf(ao) < 0) | (shf(cc) <= 0) | (shf(C) < piv)) & ~jump
    ent = np.where(buy, 1, 0); ent[:60] = 0
    z = np.zeros(len(C), bool)

    def stf(j, d, e):
        p = P[j]
        return e - d * 50 * p, e + d * 50 * p, 5 * p, 5 * p, 0.0
    return book(D, B, ent, z, z, stf, c, "mt5_21345_AOCCI", tf)


def X1179(D, c):   # Exp_Oracle（H4，twist 模式，指标会重画 → 按决策时刻重算）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    s1, s2, s3 = ind_oracle(B, 55, 8)              # 下标 k = 做决定（开盘）那根
    with np.errstate(invalid="ignore"):
        rise = s2 < s1; fall = s2 > s1
        bo = rise & (s3 >= s2); so = fall & (s3 <= s2)
    return exp_net(D, B, at_open(bo), at_open(fall), at_open(so), at_open(rise), P, c, "mt5_1179_Oracle", tf, warm=55 + 8 + 3 + 4)


def X1151(D, c):   # Exp_CoeffofLine_true（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    return zero_net(D, B, ind_coeffofline_true(B, 5, 1.0), P, c, "mt5_1151_CoeffofLine_true", tf, warm=5 + 1 + 2 + 1 + 3)


def X20591(D, c):   # BSS 1_0（H1，逆势排列；无止损止盈）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"].astype(float)
    e1, e2, e3 = ema(C, 5), ema(C, 25), ema(C, 125)
    with np.errstate(invalid="ignore"):
        buy = (e3 - e2 >= 5 * P) & (e2 - e1 >= 5 * P)
        sell = (e1 - e2 >= 5 * P) & (e2 - e3 >= 5 * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:130] = 0
    return run_book2(D, B, ent, sell, buy, stopsP(P, 0, 0, 0), 0, c, "mt5_20591_BSS", tf)


def X2220(D, c):   # Exp_ColorJJRSX（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    return slope_net(D, B, ind_jjrsx(B, P, 8, 3, 100), P, c, "mt5_2220_ColorJJRSX", tf, warm=2 + 30 + 4)


def X2398(D, c):   # Exp_CronexDeMarker（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    a, b = ind_cronex_demarker(B)
    return cross_net(D, B, a, b, P, c, "mt5_2398_CronexDeMarker", tf, warm=25 + 14 + 25 + 4)


def X19550(D, c):   # Starter_v6mod（H1，逆势；单仓；每日 3 次亏损停手）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ea = "mt5_19550_Starter_v6mod"
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; first = B["first"]; nb = len(first); n = len(o)
    C = B["c"].astype(float); med = (B["h"] + B["l"]) / 2.0
    lag = ind_laguerre_rsi_filter(B); ang = ind_emaangle(B, P); cc = cci_x(C, 14)
    m1 = ema(med, 120); m2 = ema(med, 40)
    with np.errstate(invalid="ignore"):
        bc = (lag < 0.15) & (m1 < shf(m1)) & (m2 < shf(m2)) & (cc < 0) & (shf(ang) < -3.0)
        sc = (lag > 0.85) & (m1 > shf(m1)) & (m2 > shf(m2)) & (cc > 0) & (shf(ang) > 3.0)
        xl = lag > 0.85; xs = lag < 0.15
    tk = B["t"]; dw = srv_dow(tk); hr = srv_hour(tk); day = srv_day(tk)
    fri18 = (dw == 5) & (hr >= 18); fri20 = (dw == 5) & (hr >= 20)
    out = []; closed = []          # (出场分钟, 服务器日, 是否亏损)
    busy_until = -1

    def losses_at(k):
        m0 = first[k]; dk = day[k]
        return sum(1 for (xm, xd, lo) in closed if xm < m0 and xd == dk and lo)

    k = 130
    while k < nb:
        m0 = first[k]
        if m0 <= busy_until: k += 1; continue
        if losses_at(k) >= 3 or fri18[k]: k += 1; continue
        j = k - 1; d = 1 if bc[j] else (-1 if sc[j] else 0)
        p = P[j]
        if d == 0 or not np.isfinite(p): k += 1; continue
        # 平仓点：之后第一根（指标平仓条件 或 周五 20 点）且当天亏损次数 < 3 的 K 线开盘
        xc = xl if d > 0 else xs
        cap = min(m0 + MAXHOLD_MIN, n)
        for b in range(k + 1, nb):
            if first[b] >= cap: break
            if (xc[b - 1] or fri20[b]) and losses_at(b) < 3:
                cap = first[b]; break
        e = o[m0]
        m, px, why = sim(o, h, l, m0, cap, d, e, e - d * 35 * p, e + d * 10 * p, 0.0, 0, False)
        out.append(rec(D, ea, c, tf, m0, m, d, e, px, why))
        closed.append((m, int(srv_day(t[m])), d * (px - e) < 0))
        busy_until = m if why != 0 else m - 1          # 信号平仓的那一笔报价里可以马上再开
        k = bar_of_minute(B, m) if why == 0 else bar_of_minute(B, m) + 1
    return out


def X19512(D, c):   # BeerGodEA（H1，K 线开盘后第 3 分钟进场，反向信号反手，无止损止盈）
    tf = "H1"; B = bars(D, H); ea = "mt5_19512_BeerGodEA"
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; first = B["first"]; nb = len(first); n = len(o)
    E = ema(B["c"].astype(float), 60); C = B["c"]
    ev = []
    for k in range(70, nb):
        s = first[k] + 3
        end = first[k + 1] if k + 1 < nb else n
        if s >= end or t[s] != B["t"][k] + 3 * MIN: continue
        bid = o[s]; j = k - 1
        # 当前 EMA60 = α·bid + (1−α)·EMA[j]，所以「bid < 当前 EMA 且 当前 EMA < 上一根 EMA」⇔ bid < EMA[j]
        if bid < E[j] and bid < C[j]: ev.append((s, 1))
        elif bid > E[j] and bid > C[j]: ev.append((s, -1))
    out = []; pos = 0; es = 0; ee = 0.0; pend_cap = 0
    for i, (s, d) in enumerate(ev):
        if pos != 0 and s >= es + MAXHOLD_MIN:     # 30 天上限先到
            cm = es + MAXHOLD_MIN
            out.append(rec(D, ea, c, tf, es, cm, pos, ee, o[cm], 0)); pos = 0
        if d == pos: continue
        if pos != 0:
            out.append(rec(D, ea, c, tf, es, s, pos, ee, o[s], 0))
        pos = d; es = s; ee = o[s]
    if pos != 0:
        cm = min(es + MAXHOLD_MIN, n - 1)
        out.append(rec(D, ea, c, tf, es, cm, pos, ee, o[cm], 0))
    return out


def X17527(D, c):   # Exp_IBS_RSI_CCI_v4（H4）
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    up, dn = ind_ibs_rsi_cci_v4(B, P)
    return cross_net(D, B, up, dn, P, c, "mt5_17527_IBS_RSI_CCI_v4", tf, warm=44 + 3 + 25 + 4)


def X22087(D, c):   # Sensitive（H1，对冲账户每个信号各开一单；反向信号平掉对面的单）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ea = "mt5_22087_Sensitive"
    C = B["c"].astype(float); O = B["o"].astype(float)
    mc = macd_main(C, 12, 26); sg = sma(mc, 9)
    m0 = ema_open(C, O, 12) - ema_open(C, O, 26)              # 第 k 根开盘那一刻的 MACD 主线（shift 0）
    s0 = (shf(rsum(mc, 8)) + m0) / 9.0                        # 信号线 SMA9：前 8 根收盘值 + 开盘值
    m1 = shf(mc); s1 = shf(sg); pk = shf(P)                    # shift 1 = 第 k−1 根
    with np.errstate(invalid="ignore"):
        buy = (m0 < 0) & (m0 > s0) & (m1 < s1) & (np.abs(m0) > 0.3 * pk)
        sell = (m0 > 0) & (m0 < s0) & (m1 > s1) & (np.abs(m0) > 0.3 * pk)
    bj = at_open(buy); sj = at_open(sell & ~buy)               # 第 k 根开盘判断 → 放到 j = k−1
    bj[:40] = False; sj[:40] = False

    def stf(j, d, e):
        p = P[j]
        return e - d * 35 * p, e + d * 75 * p, 5 * p, 5 * p, 0.0
    z = np.zeros(len(C), bool)
    return sorted(book(D, B, np.where(bj, 1, 0), sj, z, stf, c, ea, tf, overlap=True) +
                  book(D, B, np.where(sj, -1, 0), z, bj, stf, c, ea, tf, overlap=True), key=lambda r: (r["s"], r["d"]))


def X75473(D, c):   # Relative Moving Average EA（H1，RMA 分位数框架，无止损止盈）
    tf = "H1"; B = bars(D, H); ea = "mt5_75473_RMA"
    o, t = D["o"], D["t"]; first = B["first"]; nb = len(first); n = len(o)
    E = rma_engine(B["c"].astype(float))
    fw, rw, rmn, rmx, dm, dk, reg = E["fw"], E["rw"], E["rmin"], E["rmax"], E["dm"], E["dk"], E["reg"]
    NONE, LREV, SREV, LRVT, SRVT, TFL, TFS = 0, 1, 2, 3, 4, 5, 6
    EXP, CON = 0, 1
    HI, LO, NEAR, ADN, AUP = 0.9, 0.1, 0.1, 0.3, 0.7

    def Bin(f):
        if f <= 0.0: return 0
        if f >= 1.0: return 10
        return int(f * 10.0)

    def near(a, b):
        sc = max(abs(a), abs(b))
        return True if sc < 1e-10 else abs(a - b) / sc < NEAR

    S = dict(am=False, an=False, bl=False, bs=False, st=NONE, bd=0)
    out = []; pos = 0; es = 0; ee = 0.0

    def close(m, why=0):
        nonlocal pos
        out.append(rec(D, ea, c, tf, es, m, pos, ee, o[m], why)); pos = 0; S["st"] = NONE

    def opn(d, state, m):
        nonlocal pos, es, ee
        pos = d; es = m; ee = o[m]; S["st"] = state

    for k in range(128, nb):
        m0 = first[k]; j = k - 1
        if pos != 0 and m0 >= es + MAXHOLD_MIN:            # 30 天上限：当作「被止损/手动平掉」，下一根 Sync 时状态清零
            close(es + MAXHOLD_MIN)
        if reg[j] < 0 or not (np.isfinite(fw[j]) and np.isfinite(fw[j - 1]) and np.isfinite(dk[j]) and np.isfinite(rw[j])):
            continue
        f, fp, dmj, dmp, dkj, rg = fw[j], fw[j - 1], dm[j], dm[j - 1], dk[j], int(reg[j])
        atmax = f > HI and near(rw[j], rmx[j]); atmin = f < LO and near(rw[j], rmn[j])
        diff = f - fp; a, bprev = Bin(f), Bin(fp); cr = 1 if a > bprev else (-1 if a < bprev else 0)
        # OnBar
        if S["bl"] and dmp <= 0.0 and dmj > 0.0: S["bl"] = False
        if S["bs"] and dmp >= 0.0 and dmj < 0.0: S["bs"] = False
        if atmax: S["am"] = True; S["an"] = False
        if atmin: S["an"] = True; S["am"] = False
        if pos != 0:
            typ = 0 if pos > 0 else 1; pips = pos * (o[m0] - ee); st = S["st"]; act = 0   # 0 无 1 平 2 平并反手
            if (st == TFL and typ == 0 and dmj <= 0.0) or (st == TFS and typ == 1 and dmj >= 0.0):
                act = 1
            elif (typ == 0 and dmj < 0.0 and dkj < ADN) or (typ == 1 and dmj > 0.0 and dkj > AUP):
                act = 1
                if pips < 0.0 and typ == 0: S["bl"] = True
                if pips < 0.0 and typ == 1: S["bs"] = True
            elif (st == LREV or st == SREV) and rg == CON:
                if (st == LREV and typ == 1 and atmin and diff > 0.0) or (st == SREV and typ == 0 and atmax and diff < 0.0):
                    act = 2
            else:
                if cr != 0:
                    same = (cr > 0 and S["bd"] >= 0) or (cr < 0 and S["bd"] <= 0)
                    S["bd"] = S["bd"] + cr if same else cr
                med = 1 if (fp <= 0.5 and f > 0.5) else (-1 if (fp >= 0.5 and f < 0.5) else 0)
                bd = S["bd"]
                if st == LREV and typ == 1:
                    if (a < 5 and cr > 0 and bd >= 2) or med == 1 or (f < 0.5 and cr > 0 and a >= 3): act = 2
                elif st == SREV and typ == 0:
                    if (a > 5 and cr < 0 and bd <= -2) or med == -1 or (f > 0.5 and cr < 0 and a <= 7): act = 2
                elif st == LRVT and typ == 0:
                    if a >= 9 or (a > 5 and cr < 0 and bd <= -2): act = 2
                elif st == SRVT and typ == 1:
                    if a <= 1 or (a < 5 and cr > 0 and bd >= 2): act = 2
            if act:
                leg = st; close(m0)
                if act == 2:
                    if leg == LREV:
                        if diff > 0.0: opn(1, LRVT, m0)
                        elif atmin: opn(1, SREV, m0)
                    elif leg == SREV:
                        if diff < 0.0: opn(-1, SRVT, m0)
                        elif atmax: opn(-1, LREV, m0)
                    elif leg == LRVT and diff < 0.0 and f > 0.5: opn(-1, SRVT, m0)
                    elif leg == SRVT and diff > 0.0 and f < 0.5: opn(1, LRVT, m0)
            continue
        # HandleFlat → Entry
        ws = S["am"] and cr < 0; wl = S["an"] and cr > 0
        wrl = S["am"] and cr > 0 and dmj < 0.0; wrs = S["an"] and cr < 0 and dmj > 0.0
        if not (ws or wl or wrl or wrs): continue
        if ws and S["bs"] and dmj > 0.0:
            if rg != EXP: continue
            S["am"] = False; opn(1, TFL, m0); continue
        if wl and S["bl"] and dmj < 0.0:
            if rg != EXP: continue
            S["an"] = False; opn(-1, TFS, m0); continue
        if ws: S["am"] = False; opn(-1, LREV, m0); continue
        if wl: S["an"] = False; opn(1, SREV, m0); continue
        if wrl: S["am"] = False; opn(1, LRVT, m0); continue
        S["an"] = False; opn(-1, SRVT, m0)
    if pos != 0:
        close(min(es + MAXHOLD_MIN, n - 1))
    return out


def X21723(D, c):   # Exp_ColorXPWMA_Digit_MMRec（H1，多空按 magic 分两本账）
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    col = ind_xpwma_digit(B, P, iPeriod=14)
    pc = shf(col)
    up = col == 2; dn = col == 0
    bo = up & (pc != 2); so = dn & (pc != 0)
    return exp_duplex(D, B, bo, dn, so, up, P, 100, 200, c, "mt5_21723_ColorXPWMA_Digit_MMRec", tf, 14 + 5 + 4)


def X77535(D, c):   # RegimeRouter（H1：ADX/Hurst/自相关投票，趋势→突破、区间→z 分数回归）
    tf = "H1"; B = bars(D, H); ea = "mt5_77535_RegimeRouter"
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; first = B["first"]; nb = len(first); n = len(o)
    C = B["c"].astype(float); Hh, Ll = B["h"], B["l"]
    adxv, _, _ = adx_mt5(B, 14); A = atr(B, 14)
    hu = _hurst_k(C, 256); ac = _ac1_k(C, 120)
    ef, es_ = ema(C, 12), ema(C, 34)
    hh20 = shf(rmax(Hh, 20)); ll20 = shf(rmin(Ll, 20))          # 第 j−20..j−1 根（iHighest 从 shift 2 起 20 根）
    mu = sma(C, 20); sd = pd.Series(C).rolling(20).std(ddof=0).to_numpy()
    score = np.where(adxv >= 25, 1, np.where(adxv <= 20, -1, 0)) + np.where(hu >= 0.55, 1, np.where(hu <= 0.45, -1, 0)) \
        + np.where(ac >= 0.05, 1, np.where(ac <= -0.05, -1, 0))
    valid = np.isfinite(hu) & np.isfinite(ac)
    regime = np.where(valid & (score >= 2), 1, np.where(valid & (score <= -2), 2, 0))
    with np.errstate(invalid="ignore", divide="ignore"):
        tsig = np.where((ef > es_) & (C > hh20), 1, np.where((ef < es_) & (C < ll20), -1, 0))
        z = np.where(sd > 0, (C - mu) / np.where(sd > 0, sd, 1), 0.0)
        rsig = np.where(z <= -2.0, 1, np.where(z >= 2.0, -1, 0))
    trail = np.r_[np.nan, 2.0 * A[:-1]]                         # 第 b 根开盘移动止损用的距离 = 2·ATR(第 b−1 根)
    day = srv_day(B["t"])
    out = []; busy_until = -1; cur_day = -1; ntoday = 0; pnl = {}   # pnl：服务器日 → 当天平仓的风险百分比合计
    for k in range(258, nb):
        m0 = first[k]
        if day[k] != cur_day: cur_day = day[k]; ntoday = 0
        if m0 <= busy_until: continue
        j = k - 1; rg = int(regime[j])
        if rg == 0 or ntoday >= 10: continue
        if pnl.get(int(day[k]), 0.0) <= -3.0: continue
        d = int(tsig[j]) if rg == 1 else int(rsig[j])
        a = A[j]
        if d == 0 or not (a > 0): continue
        slm, tpm = (1.5, 3.0) if rg == 1 else (1.5, 1.2)
        e = o[m0]; sl = e - d * slm * a; tp = e + d * tpm * a
        cap = min(m0 + MAXHOLD_MIN, n)
        m, px, why = sim_lv(o, h, l, m0, cap, d, e, sl, tp, 0.0, 0.0, first, k, 2 if rg == 1 else 0, trail, trail, 0.0)
        out.append(rec(D, ea, c, tf, m0, m, d, e, px, why)); ntoday += 1
        xd = int(srv_day(t[m])); pnl[xd] = pnl.get(xd, 0.0) + 0.5 * d * (px - e) / (slm * a)
        busy_until = m                               # 平仓后下一根 K 线开盘才能再开（同一根里平掉也要等新 K 线）
    return out


def X78392(D, c):   # NYOpenCandleBasic（M5：服务器 16:30 那根 K 线实体方向，19:00 强平；成交量过滤按关闭测）
    tf = "M5"; B = bars(D, 5 * MIN); ea = "mt5_78392_NYOpenCandleBasic"
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; first = B["first"]; nb = len(first); n = len(o)
    O, Hh, Ll, C = B["o"], B["h"], B["l"], B["c"]
    mod = srv_minute_of_day(B["t"]); day = srv_day(B["t"])
    out = []
    for b in np.flatnonzero(mod == 16 * 60 + 30):
        k = b + 1
        if k >= nb or day[k] != day[b] or B["t"][k] != B["t"][b] + 5 * MIN: continue
        body = abs(C[b] - O[b]); wick = (Hh[b] - Ll[b]) - body
        if not (body > wick) or C[b] == O[b]: continue
        d = 1 if C[b] > O[b] else -1
        m0 = first[k]; e = o[m0]
        sc = 1.0 if e >= 5000.0 else e / 20000.0               # OnInit 的比例：价格 < 5000 时按 价格/20000 缩放（这里每次进场时按当时价格算）
        sl = e - d * 30.0 * sc; tp = e + d * 120.0 * sc
        close_t = (day[b] * DAY - SRV) + 19 * H                  # 当天服务器 19:00（UTC 时间戳）
        cap = int(np.searchsorted(t, close_t, "left")); cap = min(cap, n)
        if cap <= m0: continue
        m, px, why = sim(o, h, l, m0, cap, d, e, sl, tp, 0.0, 0, False)
        out.append(rec(D, ea, c, tf, m0, m, d, e, px, why))
    return out


FUNCS = [X22122, X1645, X1366, X77094, X19573, X1129, X1355, X1232, X1069, X19334, X18785, X1141, X1235, X1305, X1159,
         X19633, X2236, X21345, X1179, X1151, X20591, X2220, X2398, X19550, X19512, X17527, X22087, X75473, X21723,
         X77535, X78392]
