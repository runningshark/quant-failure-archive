# -*- coding: utf-8 -*-
"""第 59 批：list_59.json 里能翻成规则的 EA（含它们用到的自定义指标）。规则见 rules_59.md，30 个的去留见 triage_59.json。
本批来自第三阶段复查（原分类：马丁/网格/加仓、多品种/对冲），一半是 Kositsin 的 Exp_ 系列，一半是 barabashkakvn 等人的 MT5 EA。
每个自定义指标翻成一个 ind_* 函数；Kositsin 平滑库用 smooth.py（SM.xma / SM.ema / SM.jjma / SM.t3），不自己重写。
Exp_ 账本、MT5 RSI/ADX/CCI、开盘时刻 shift 0 的写法、sim2/book 照第 41/53 批（r130/out_41、r133/out_53）复制；
ColorAML 照第 42 批，UltraXXX 计数平滑照第 53 批 UltraRSI，DCT 低通照第 43 批 i-SpectrAnalysis_WPR。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑一律写 SM.xxx
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# =====================================================================================
# 小工具（照第 41/53 批）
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


def srv_day(t):
    """服务器日序号。"""
    return (np.asarray(t) + SRV) // DAY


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
    """1 点（4 位点）：M5/H1/H4 = ATR14/PTS；其它周期按 GUIDE（H2..H12 用最近已收盘 H4 ATR14/25）。"""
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
    a = np.asarray(a, float); b = np.asarray(b, float)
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


# ---------------- 带「浮盈保本」和「带步长移动止损」的逐分钟模拟（照第 53 批） ----------------
@njit(cache=False)
def sim2(o, h, l, s, cap, d, e, sl, tp, T, S, bk, bp, lvl, first, b0, inc_s):
    """T>0：逐分钟带步长移动止损（浮盈 > T+S 且止损落后超过 T+S 时，止损移到 最优价 − T；先判出场再按本分钟高/低点更新）。
    bk=3：每根 K 线开盘浮盈 > bp 移到保本（本批没用到）。返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    nb = len(first); bi = b0 if inc_s else b0 + 1
    for m in range(s, cap):
        if bk != 0 and bi < nb and m == first[bi]:
            px = o[m]
            if bk == 3:
                if d * (px - e) > bp and sl != e: sl = e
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


def book(D, B, ent, exl, exs, stopf, c, ea, tf, overlap=False, mode=0, maxhold=MAXHOLD_MIN):
    """通用账本：ent[j]=±1 第 j 根收盘信号、j+1 开盘进；exl/exs 平多/平空布尔数组（第 j 根收盘出、j+1 开盘平）。
    stopf(j, d, e) → (止损价, 止盈价, T, S)（mode=0，走 sim2 带步长移动止损）或 (止损价, 止盈价, trail)（mode=1/3，走 eng.sim），
    返回 None 表示这单不开（源码里止损不合法、过滤不通过时不下单）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs); lv = np.zeros(nb)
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
        if not all(np.isfinite(v) for v in r): continue
        if mode == 0:
            sl, tp, T, S = r
            m, px, why = sim2(o, h, l, s, cap, d, o[s], sl, tp, T, S, 0, 0.0, lv, first, j + 1, False)
        else:
            sl, tp, trl = r
            m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why))
        free_at = m if why == 0 else m + 1
    return out


# =====================================================================================
# MT5 内置指标口径（照第 41/53/55 批）和「新 K 线开盘那一刻」的 shift 0 值
# =====================================================================================
@njit(cache=False)
def rsi_mt5_state(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前 RSI 为 0。"""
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


def rsi_mt5(x, n): return rsi_mt5_state(np.asarray(x, float), n)


def cci_x(x, n):
    """MT5 iCCI（单一价格序列）：(x − SMA_n) / (0.015 × 平均绝对偏差_n)，偏差为 0 时 0。"""
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if len(x) < n: return out
    W = np.lib.stride_tricks.sliding_window_view(x, n)
    mu = W.mean(1); md = np.abs(W - mu[:, None]).mean(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[n - 1:] = np.where(md != 0, (x[n - 1:] - mu) / (0.015 * md), 0.0)
    return out


def cci_open(C, O, n):
    """第 k 根开盘那一刻的 CCI(n)：窗口 = 前 n−1 根价格 + 本根开盘价（典型价在开盘那一刻 = 开盘价）。"""
    C = np.asarray(C, float); O = np.asarray(O, float); N = len(C); out = np.full(N, np.nan)
    if N <= n: return out
    W = np.lib.stride_tricks.sliding_window_view(C, n - 1)          # W[m] = C[m .. m+n−2]，结束于 k−1
    kk = np.arange(n - 1, n - 1 + len(W)); ok = kk < N
    W = W[ok]; kk = kk[ok]; ov = O[kk]
    mu = (W.sum(1) + ov) / n
    md = (np.abs(W - mu[:, None]).sum(1) + np.abs(ov - mu)) / n
    with np.errstate(invalid="ignore", divide="ignore"):
        out[kk] = np.where(md != 0, (ov - mu) / (0.015 * md), 0.0)
    return out


@njit(cache=False)
def _ema0(x, n):
    """MT5 ADX.mq5 里的 ExponentialMA 递推，前值从 0 开始。"""
    pr = 2.0 / (n + 1); out = np.zeros(len(x)); prev = 0.0
    for i in range(1, len(x)):
        prev = x[i] * pr + prev * (1 - pr); out[i] = prev
    return out


def adx_mt5(B, n):
    """MT5 ADX.mq5：+DM/−DM 只留大的一个，各 ×100/TR，再 EMA(n) 成 +DI/−DI，DX 再 EMA(n) 成 ADX。"""
    h, l, c = B["h"], B["l"], B["c"]
    pdm = nz(np.maximum(h - sh(h), 0)); ndm = nz(np.maximum(sh(l) - l, 0))
    p2 = np.where(pdm > ndm, pdm, 0.0); n2 = np.where(ndm > pdm, ndm, 0.0)
    pc = sh(c); trv = nz(np.maximum(np.maximum(np.abs(h - l), np.abs(h - pc)), np.abs(l - pc)))
    safe = np.where(trv == 0, 1, trv)
    PD = np.where(trv != 0, 100 * p2 / safe, 0.0); ND = np.where(trv != 0, 100 * n2 / safe, 0.0)
    PDI = _ema0(PD, n); NDI = _ema0(ND, n); sm_ = PDI + NDI
    DX = np.where(sm_ != 0, 100 * np.abs(PDI - NDI) / np.where(sm_ == 0, 1, sm_), 0.0)
    return _ema0(DX, n), PDI, NDI


def mom_mt5(x, n):
    """MT5 iMomentum = 100 × x / x[−n]。"""
    x = np.asarray(x, float); return 100.0 * x / shf(x, n)


def wpr_mt5(B, n):
    """MT5 iWPR：−100·(HH−C)/(HH−LL)，HH/LL 含当根共 n 根；HH==LL 时沿用上一根（照第 33 批）。"""
    hh = rmax(B["h"], n); ll = rmin(B["l"], n)
    with np.errstate(invalid="ignore", divide="ignore"):
        w = np.where(hh != ll, -(hh - B["c"]) * 100 / (hh - ll), np.nan)
    w = pd.Series(w).ffill().to_numpy().copy()
    w[:n - 1] = np.nan
    return w


@njit(cache=False)
def ama_mt5(x, period, fast, slow):
    """MT5 iAMA（照第 55 批）：第 period 根起 AMA = AMA_prev + (ER·(fsc−ssc)+ssc)²·(x−AMA_prev)，第 period−1 根 AMA = x。"""
    n = len(x); out = np.full(n, np.nan); fsc = 2.0 / (fast + 1.0); ssc = 2.0 / (slow + 1.0)
    if n < period: return out
    out[period - 1] = x[period - 1]
    for i in range(period, n):
        sig = abs(x[i] - x[i - period]); noise = 0.0
        for k in range(period):
            noise += abs(x[i - k] - x[i - k - 1]) if i - k - 1 >= 0 else 0.0
        er = sig / noise if noise != 0 else 0.0
        sc = er * (fsc - ssc) + ssc
        out[i] = out[i - 1] + sc * sc * (x[i] - out[i - 1])
    return out


def ema_valid(x, n):
    """对从第一个有限值开始的序列做 EMA（MT5 iMA 套在指标句柄上：从指标首个有效值起算）。"""
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    ok = np.flatnonzero(np.isfinite(x))
    if len(ok) == 0: return out
    s = ok[0]; out[s:] = pd.Series(x[s:]).ffill().ewm(span=n, adjust=False).mean().to_numpy()
    return out


# =====================================================================================
# 自定义指标
# =====================================================================================
# ---------- 1066 AroonSignal ----------
@njit(cache=False)
def _aroon_signal_k(h, l, per, hi_lvl, lo_lvl, start):
    n = len(h); up = np.zeros(n, np.bool_); dn = np.zeros(n, np.bool_); last = 0
    for i in range(start, n):
        kh = 0; kl = 0; mh = h[i]; ml = l[i]
        for k in range(1, per):                       # 最高/最低价离当根的根数（并列取最近一根）
            if h[i - k] > mh: mh = h[i - k]; kh = k
            if l[i - k] < ml: ml = l[i - k]; kl = k
        bulls = 100 - (kh + 0.5) * 100 / per
        bears = 100 - (kl + 0.5) * 100 / per
        if bulls > hi_lvl and bears < lo_lvl:
            if last == -1: up[i] = True
            last = 1; continue
        if bulls < lo_lvl and bears > hi_lvl:
            if last == 1: dn[i] = True
            last = -1
    return up, dn


def ind_aroon_signal(B, per=9, hi_lvl=85, lo_lvl=15):
    """AroonSignal.mq5：BULLS = 100 − (最高价离当根根数 + 0.5)·100/9，BEARS 同理用最低价；BULLS>85 且 BEARS<15 → 趋势 +1，
    上一个趋势是 −1 时出买箭头；反向对称。从正序第 max(9,10) = 10 根起算。返回 (买箭头, 卖箭头)。"""
    return _aroon_signal_k(B["h"].astype(float), B["l"].astype(float), int(per), float(hi_lvl), float(lo_lvl), max(per, 10))


# ---------- 1596 TrendContinuation ----------
@njit(cache=False)
def _trend_cont_k(p, N):
    n = len(p); chp = np.zeros(n); chn = np.zeros(n); cfp = np.zeros(n); cfn = np.zeros(n)
    kp = np.zeros(n); kn = np.zeros(n)
    for i in range(1, n):
        d = p[i] - p[i - 1]
        if d > 0:
            chp[i] = -d; cfp[i] = chp[i] + cfp[i - 1]
        elif d < 0:
            chn[i] = d; cfn[i] = chn[i] + cfn[i - 1]
        a = max(0, i - N + 1)
        s_chp = 0.0; s_chn = 0.0; s_cfp = 0.0; s_cfn = 0.0
        for k in range(a, i + 1):
            s_chp += chp[k]; s_chn += chn[k]; s_cfp += cfp[k]; s_cfn += cfn[k]
        kp[i] = s_chp - s_cfn; kn[i] = s_chn - s_cfp
    return kp, kn


def ind_trend_continuation(B, N=20, xmeth=7, xper=5, xph=61):
    """TrendContinuation.mq5：环形缓冲 N=20 根：上涨根 Change_p = −Δ，CF_p = 连续上涨的 Change_p 累计；下跌根 Change_n = Δ，CF_n 同理；
    k_p = ΣChange_p − ΣCF_n，k_n = ΣChange_n − ΣCF_p（最近 20 根）。两条线 = XMA(k_p)、XMA(k_n)（begin = N+1 = 21）。
    源码 XMASeries 的 Length 参数误传了 XMethod（MODE_T3 = 7），XPeriod=5 没用上 → 照字面 T3(长度 7, 曲率 61)。÷_Point 只是缩放，省略。
    返回 (Plus 缓冲 0, Minus 缓冲 1)。"""
    kp, kn = _trend_cont_k(B["c"].astype(float), int(N))
    L = int(xmeth)                                    # 字面 bug：Length = XMethod
    return SM.xma(xmeth, kp, L, xph, begin=N + 1), SM.xma(xmeth, kn, L, xph, begin=N + 1)


# ---------- 1095 BinaryWave ----------
def ind_binarywave(B, blen=5, bph=100):
    """BinaryWave.mq5：7 个 ±1 票之和：C 对 EMA13、MACD(12,26) 主线比上一根、OsMA(12,26,9) 正负、CCI14(中价) 正负、
    Momentum14 对 100、RSI14 对 50、+DI14 对 −DI14（MT5 口径）；JJMA(5, 相位 100, begin=27) 平滑（与第 41 批 BinaryWave_StDev 的 wave 同）。"""
    h, l, c = (B[k].astype(float) for k in "hlc")
    ma = ema(c, 13); m12 = ema(c, 12) - ema(c, 26); osma = m12 - sma(m12, 9)
    cc = cci_x((h + l) / 2.0, 14); mo = mom_mt5(c, 14); rs = rsi_mt5(c, 14); _, pdi, ndi = adx_mt5(B, 14)
    with np.errstate(invalid="ignore"):
        tmp = (np.sign(nz(c - ma)) + np.sign(nz(m12 - shf(m12))) + np.sign(nz(osma)) + np.sign(nz(cc)) +
               np.sign(nz(mo - 100)) + np.sign(nz(rs - 50)) + np.sign(nz(pdi - ndi)))
    mrt1 = max(13, 26, 14, 26, 14) + 1
    return SM.xma(4, tmp, blen, bph, begin=mrt1)


# ---------- 2158 RSIOMA_V2 ----------
@njit(cache=False)
def _rsioma_v2_k(rel, L, m3):
    n = len(rel); out = np.full(n, np.nan)
    if n <= m3: return out
    sp = 0.0; sn = 0.0
    for b in range(1, m3):                            # bar ≥ min_rates_2 = 1 … min_rates_3−1 = 15，共 15 个，再 ÷14（照字面）
        sp += max(rel[b], 0.0); sn -= min(rel[b], 0.0)
    pp = sp / L; pn = sn / L
    for b in range(m3, n):
        pos = (pp * (L - 1) + max(rel[b], 0.0)) / L
        neg = (pn * (L - 1) - min(rel[b], 0.0)) / L
        out[b] = 100.0 - 100.0 / (1 + pos / neg) if neg != 0 else 0.0
        pp = pos; pn = neg
    return out


def ind_rsioma_v2(B, L=14, mom=1):
    """RSIOMA_V2.mq5（缓冲 4）：x = EMA14(收盘, begin 0)，rel = x − x[−1]（Momentum 1）；
    第 1..15 根的正/负 rel 之和 ÷14 作初值，之后 Wilder 递推（÷14），RSI = 100 − 100/(1+pos/neg)，neg=0 时 RSI=0。"""
    x = SM.xma(1, B["c"].astype(float), L, 15, begin=0)
    rel = np.r_[0.0, np.diff(x)] if mom == 1 else nz(x - shf(x, mom))
    m3 = SM.get_start_bars(1, L, 15) + mom + L + 1
    return _rsioma_v2_k(nz(rel), int(L), int(m3))


# ---------- 1426 ColorSchaffTrendCycle ----------
@njit(cache=False)
def _schaff_k2(macd, cyc, mr2):
    """ColorSchaffTrendCycle.mq5：环形数组 XMACD[]/ST[] 长度 Cycle，Count[] 初值 0、static count=1；
    bar ≤ min_rates_2 时只写 XMACD 并移位；之后 ST、STC 两级随机化 + Factor 0.5 平滑。"""
    n = len(macd); stc = np.full(n, np.nan); M = np.zeros(cyc); ST = np.zeros(cyc)
    cnt = np.zeros(cyc, np.int64); count = 1; st1 = False; st2 = False; prev = 0.0
    for i in range(0, n):
        b0 = cnt[0]; b1 = cnt[1]
        M[b0] = macd[i]
        if i > mr2:
            lo = M.min(); hi = M.max()
            if hi - lo != 0: ST[b0] = (M[b0] - lo) / (hi - lo) * 100
            else: ST[b0] = ST[b1]
            if st1: ST[b0] = 0.5 * (ST[b0] - ST[b1]) + ST[b1]
            st1 = True
            lo = ST.min(); hi = ST.max()
            if hi - lo != 0: v = (ST[b0] - lo) / (hi - lo) * 200 - 100
            else: v = prev
            if st2: v = 0.5 * (v - prev) + prev
            st2 = True
            stc[i] = v; prev = v
        if i < n - 1:
            count -= 1
            if count < 0: count = cyc - 1
            for k in range(cyc):
                v2 = k + count
                if v2 > cyc - 1: v2 -= cyc
                cnt[k] = v2
    return stc


def schaff_color(stc, hi=60, lo=-60):
    """颜色（缓冲 1）：STC>0：>60 时 升/平 7、降 6，否则 升/平 5、降 4；STC<0：<−60 时 降 0、升/平 1，否则 降 2、升/平 3；=0 → 4。"""
    s = np.asarray(stc, float); d = s - shf(s)
    with np.errstate(invalid="ignore"):
        col = np.full(len(s), 4.0)
        col = np.where(s > 0, np.where(s > hi, np.where(d >= 0, 7.0, 6.0), np.where(d >= 0, 5.0, 4.0)), col)
        col = np.where(s < 0, np.where(s < lo, np.where(d < 0, 0.0, 1.0), np.where(d < 0, 2.0, 3.0)), col)
    col[~(np.isfinite(s) & np.isfinite(shf(s)))] = np.nan
    return col


def ind_color_schaff(B, fast=23, slow=50, cycle=10):
    """MACD = EMA23 − EMA50（XMA EMA，begin 0）；min_rates_2 = max(GetStartBars(EMA))=0 + Cycle = 10。返回 (STC, 颜色)。"""
    c = B["c"].astype(float)
    m = SM.xma(1, c, fast, 100, begin=0) - SM.xma(1, c, slow, 100, begin=0)
    stc = _schaff_k2(nz(m), int(cycle), int(cycle))
    return stc, schaff_color(stc)


# ---------- 1384 ColorXADX ----------
def ind_color_xadx(B, per=14, ph=100, meth=7):
    """ColorXADX.mq5：+DM/−DM（只留大的一个，相等都为 0）×100/TR 后各做 XMA（T3，长度 14，曲率 100，begin 1）得 +DI/−DI；
    DX = 100·|+DI − −DI|/(+DI + −DI)，再 XMA（T3，begin = GetStartBars(T3)+1 = 1）得 ADX。返回 (+DI 缓冲0, −DI 缓冲1, ADX 缓冲2)。"""
    h, l, c = (B[k].astype(float) for k in "hlc")
    dp = nz(h - shf(h)); dn = nz(shf(l) - l)
    dp = np.maximum(dp, 0); dn = np.maximum(dn, 0)
    p2 = np.where(dp > dn, dp, 0.0); n2 = np.where(dn > dp, dn, 0.0)
    pc = shf(c); trv = nz(np.maximum(np.maximum(np.abs(h - l), np.abs(h - pc)), np.abs(l - pc)))
    safe = np.where(trv == 0, 1, trv)
    PD = np.where(trv != 0, 100 * p2 / safe, 0.0); ND = np.where(trv != 0, 100 * n2 / safe, 0.0)
    PD[0] = 0.0; ND[0] = 0.0
    xp = SM.xma(meth, PD, per, ph, begin=1); xn = SM.xma(meth, ND, per, ph, begin=1)
    s = xp + xn
    with np.errstate(invalid="ignore", divide="ignore"):
        dx = np.where(s != 0, 100.0 * np.abs((xp - xn) / np.where(s == 0, 1, s)), 0.0)
    dx = nz(dx)
    ad = SM.xma(meth, dx, per, ph, begin=SM.get_start_bars(meth, per, ph) + 1)
    return xp, xn, ad


# ---------- 2274 XD-RangeSwitch ----------
@njit(cache=False)
def _xd_rangeswitch_k(h, l, c, N):
    n = len(c); up = np.full(n, np.nan); dn = np.full(n, np.nan)
    up1 = np.zeros(n, np.bool_); dn1 = np.zeros(n, np.bool_)
    for i in range(N, n):
        mxp = h[i - 1]; mnp = l[i - 1]
        for k in range(2, N + 1):
            if h[i - k] > mxp: mxp = h[i - k]
            if l[i - k] < mnp: mnp = l[i - k]
        if c[i] > mxp:
            v = l[i]
            for k in range(1, N):
                if l[i - k] < v: v = l[i - k]
            dn[i] = v
        elif c[i] < mnp:
            v = h[i]
            for k in range(1, N):
                if h[i - k] > v: v = h[i - k]
            up[i] = v
        else:
            up[i] = up[i - 1]; dn[i] = dn[i - 1]
        if np.isnan(up[i - 1]) and not np.isnan(up[i]): up1[i] = True
        if np.isnan(dn[i - 1]) and not np.isnan(dn[i]): dn1[i] = True
    return up, dn, up1, dn1


def ind_xd_rangeswitch(B, N=4):
    """XD-RangeSwitch.mq5：收盘 > 前 4 根最高 → 下方线（缓冲 1）= 含当根 4 根最低；收盘 < 前 4 根最低 → 上方线（缓冲 0）= 含当根 4 根最高；
    否则两条线都沿用上一根。缓冲 2/3 = 上方线/下方线出现的第一根。返回 (上方线是否存在, 下方线是否存在, 上方线起点, 下方线起点)。"""
    up, dn, up1, dn1 = _xd_rangeswitch_k(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), int(N))
    return np.isfinite(up), np.isfinite(dn), up1, dn1


# ---------- 1338 ColorStochNR ----------
def ind_color_stoch_nr(B, K=5, Dp=3, slow=3):
    """ColorStochNR.mq5（Sens=0）：Main = 100·(Σ3 收盘 − Σ3 LL5)/(Σ3 HH5 − Σ3 LL5)（分母 0 → 100）；从正序第 K+D+S+1 = 12 根起，之前当 50；
    信号线 = SMA3(Main)（源码递推、种子 50）；颜色（缓冲 4）：Main > 信号 → 1，< → 2，相等 0。返回颜色。"""
    h, l, c = (B[k].astype(float) for k in "hlc")
    hh = rmax(h, K); ll = rmin(l, K)
    num = rsum(c, slow) - rsum(ll, slow); den = rsum(hh, slow) - rsum(ll, slow)
    with np.errstate(invalid="ignore", divide="ignore"):
        main = np.where(den != 0, 100.0 * num / np.where(den == 0, 1, den), 100.0)
    st = K + Dp + slow + 1
    main[:st] = 50.0
    sig = rsum(main, Dp) / Dp
    with np.errstate(invalid="ignore"):
        col = np.where(main > sig, 1.0, np.where(main < sig, 2.0, 0.0))
    col[:st + 1] = np.nan
    return col


# ---------- 1234 VortexIndicator ----------
def ind_vortex(B, n=14):
    """VortexIndicator.mq5：VI+ = Σ|H − L前| / Σ TR，VI− = Σ|L − H前| / Σ TR（环形缓冲 14 根，TR = ATR(1)）。返回 (VI+ 缓冲1, VI− 缓冲0)。"""
    Hh, L = B["h"], B["l"]
    up = np.abs(Hh - sh(L)); dn = np.abs(L - sh(Hh)); trr = tr(B)
    su = rsum(up, n); sd = rsum(dn, n); st = rsum(trr, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(st > 0, su / st, np.nan), np.where(st > 0, sd / st, np.nan)


# ---------- 1245 AnchoredMomentum ----------
def ind_anchored_momentum(x, mom=8):
    """AnchoredMomentum.mq5：Mom = 100·(EMA/SMA − 1)。源码 EMA 句柄误用 MomPeriod（SmoothPeriod=6 没用上），照字面 EMA8/SMA8。"""
    s = sma(x, mom); e = ema(x, mom)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(s != 0, 100.0 * (e / s - 1.0), np.nan)


# ---------- 1295 ColorAML（照第 42 批） ----------
@njit(cache=False)
def _aml_k(h, l, o, c, Fr, Lag, thr):
    n = len(c); pr = (h + l + 2 * o + 2 * c) / 6.0
    sm = pr.copy(); aml = np.full(n, np.nan); col = np.full(n, np.nan)
    s = Fr + Lag
    if n <= s + 1: return aml, col
    aml[s - 1] = sm[s - 1]; cl = 1.0
    for i in range(s, n):
        hh = h[i]; ll = l[i]
        for k in range(1, Fr):
            if h[i - k] > hh: hh = h[i - k]
            if l[i - k] < ll: ll = l[i - k]
        hh2 = h[i - Fr]; ll2 = l[i - Fr]
        for k in range(Fr + 1, 2 * Fr):
            if h[i - k] > hh2: hh2 = h[i - k]
            if l[i - k] < ll2: ll2 = l[i - k]
        r1 = (hh - ll) / Fr; r2 = (hh2 - ll2) / Fr; r3 = (max(hh, hh2) - min(ll, ll2)) / (2 * Fr)
        dim = 0.0
        if r1 + r2 > 0 and r3 > 0: dim = (np.log(r1 + r2) - np.log(r3)) * 1.44269504088896
        al = np.exp(-Lag * (dim - 1.0)); al = min(al, 1.0); al = max(al, 0.01)
        sm[i] = al * pr[i] + (1.0 - al) * sm[i - 1]
        if abs(sm[i] - sm[i - Lag]) >= thr[i]: aml[i] = sm[i]
        else: aml[i] = aml[i - 1]
        if aml[i] > aml[i - 1]: cl = 2.0
        if aml[i] < aml[i - 1]: cl = 0.0
        col[i] = cl
    return aml, col


def ind_color_aml(B, P, Fractal=6, Lag=7):
    """ColorAML：分形维数算 α = exp(−Lag·(D−1)) 夹到 [0.01, 1]，价格 (H+L+2O+2C)/6 指数平滑；
    平滑值比 Lag 根前变动 ≥ Lag² 个 _Point（49 points = 4.9 个 4 位点）才更新 AML。颜色 2 升、0 降、相等保持。返回颜色。"""
    thr = np.asarray(Lag * Lag * P / 10.0, float); thr = np.where(np.isfinite(thr), thr, np.inf)
    return _aml_k(B["h"].astype(float), B["l"].astype(float), B["o"].astype(float), B["c"].astype(float),
                  int(Fractal), int(Lag), thr)[1]


# ---------- 1167 2pbIdealXOSMA ----------
@njit(cache=False)
def _ideal_ma(w1, w2, s1, s0, r1, sc):
    d = (s0 - s1) * sc
    d2 = d * d - 1.0
    return (w1 * (s0 - r1) + r1 + w2 * r1 * d2) / (1.0 + w2 * d2)


@njit(cache=False)
def _2pb_ideal_k(p, sc, w):
    n = len(p); out = np.zeros(n)
    m0 = p[0]; m01 = p[0]; m11 = p[0]; m21 = p[0]
    for i in range(1, n):
        s = sc[i]
        m0 = _ideal_ma(w, w, p[i - 1], p[i], m0, s)
        m00 = _ideal_ma(w, w, p[i - 1], p[i], m01, s)
        m10 = _ideal_ma(w, w, m01, m00, m11, s)
        m20 = _ideal_ma(w, w, m11, m10, m21, s)
        m01 = m00; m11 = m10; m21 = m20
        out[i] = m0 - m20
    return out


def ind_2pb_ideal_xosma(B, P, per=10, slen=9, sph=100):
    """2pbIdealXOSMA.mq5（收盘价）：IdealMA R0 = (W1(S0−R1) + R1 + W2·R1·(dS²−1)) / (1 + W2·(dS²−1))，W1=W2=1/10；
    快线 = 一级 IdealMA，慢线 = 三级串联；差值再 JJMA(9, 相位 100, begin 1)。
    dS 是价格差的绝对值平方，量纲依赖报价：外汇上 dS² ≈ 0；这里把 dS 换成「4 位点 × 0.0001」（dS/P·1e−4），保持外汇上的效果。"""
    c = B["c"].astype(float)
    sc = np.where(np.isfinite(P) & (P > 0), 1e-4 / np.where(np.isfinite(P) & (P > 0), P, 1.0), 0.0)
    macd = _2pb_ideal_k(c, sc, 1.0 / per)
    return SM.xma(4, macd, slen, sph, begin=1)


# ---------- 1238 UltraWPR（照第 53 批 UltraRSI 写法） ----------
def ind_ultra_wpr(B, wpr_p=13, wm=4, start=3, wph=100, step=5, steps=10, sm_=4, slen=3, sph=100):
    """UltraWPR.mq5：WPR(13) 用 11 条 JJMA（周期 3,8,…,53，相位 100，begin=13）平滑；
    从第 13+GetStartBars(JJMA,53)+1 = 44 根起，数这 11 条线比上一根高的条数 upsch、其余 dnsch，
    各做 JJMA(3, 相位 100, begin=44) 得 Bulls（缓冲 0）/Bears（缓冲 1）。"""
    w = wpr_mt5(B, wpr_p)
    mx = wpr_p + SM.get_start_bars(wm, start + step * steps, wph) + 1
    ups = np.zeros(len(w)); wz = nz(w)
    for k in range(steps + 1):
        v = SM.xma(wm, wz, start + k * step, wph, begin=wpr_p)
        with np.errstate(invalid="ignore"):
            ups += (v > shf(v))
    ups[:mx] = np.nan; dns = (steps + 1) - ups
    return SM.xma(sm_, ups, slen, sph, begin=mx), SM.xma(sm_, dns, slen, sph, begin=mx)


# ---------- 2056 BlauErgodic ----------
def ind_blau_ergodic(B, xl=2, l1=20, l2=5, l3=3):
    """BlauErgodic.mq5（EMA）：mom = C − C[−(XLength−1)] = C − C[−1]，从第 1 根起；
    主线（缓冲 2）= 100·EMA3(EMA5(EMA20(mom))) / EMA3(EMA5(EMA20(|mom|)))（各级 begin 1）。"""
    c = B["c"].astype(float); k = xl - 1; b = int(xl)            # 源码 first = min_rates_1 = XLength = 2，各级 XMA begin 也是 2
    mom = np.zeros(len(c)); mom[b:] = c[b:] - c[b - k:len(c) - k]
    x1 = SM.xma(1, mom, l1, 15, begin=b); x2 = SM.xma(1, x1, l2, 15, begin=b); x3 = SM.xma(1, x2, l3, 15, begin=b)
    a1 = SM.xma(1, np.abs(mom), l1, 15, begin=b); a2 = SM.xma(1, a1, l2, 15, begin=b); a3 = SM.xma(1, a2, l3, 15, begin=b)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(a3 != 0, 100.0 * x3 / np.where(a3 == 0, 1, a3), 0.0)


# ---------- 2014 BlauSMStochastic ----------
def ind_blau_sm_stochastic(B, xl=5, l1=20, l2=5, l3=3):
    """BlauSMStochastic.mq5（EMA）：sm = C − (LL5+HH5)/2，half = (HH5−LL5)/2（环形缓冲 5 根含当根）；
    主线（缓冲 2）= 100·EMA3(EMA5(EMA20(sm))) / EMA3(EMA5(EMA20(half)))，各级 begin = XLength = 5。"""
    h, l, c = (B[k].astype(float) for k in "hlc")
    hh = rmax(h, xl); ll = rmin(l, xl)
    smv = nz(c - 0.5 * (ll + hh)); half = nz(0.5 * (hh - ll)); b = int(xl)
    x1 = SM.xma(1, smv, l1, 15, begin=b); x2 = SM.xma(1, x1, l2, 15, begin=b); x3 = SM.xma(1, x2, l3, 15, begin=b)
    a1 = SM.xma(1, half, l1, 15, begin=b); a2 = SM.xma(1, a1, l2, 15, begin=b); a3 = SM.xma(1, a2, l3, 15, begin=b)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(a3 != 0, 100.0 * x3 / np.where(a3 == 0, 1, a3), 0.0)


# ---------- 16109 i-SpectrAnalysis_RVI（DCT 低通照第 43 批） ----------
def _dct_filter(N=128, keep=20):
    """fastcosinetransform 是 NR cosft1（129 点 DCT-I），正变换 → 第 ≥ keep 个系数清零 → 反变换 = 线性投影矩阵。"""
    m = np.arange(N + 1)
    T = np.cos(np.pi * np.outer(m, m) / N); T[:, 0] *= 0.5; T[:, N] *= 0.5
    mask = (m < keep).astype(float)
    return (2.0 / N) * T @ np.diag(mask) @ T


def _spectr_rows(w, w0, rows, M=129):
    """决策根 j：倒序窗口 [w0[j]（第 j+1 根首个 tick 的值）, w[j], w[j−1], …, w[j−127]] 做 DCT 低通，取序号 rows。"""
    nb = len(w); F = _dct_filter(M - 1, 20)[rows]; win = M - 1
    v = np.full((nb, len(rows)), np.nan)
    if nb > win + 5:
        W = np.lib.stride_tricks.sliding_window_view(w, win)[:, ::-1]
        X = np.concatenate([w0[win - 1:, None], W], axis=1)
        ok = np.all(np.isfinite(X), axis=1)
        r = X @ F.T; r[~ok] = np.nan
        v[win - 1:] = r
    return v


def ind_spectr_rvi(B, n=14):
    """i-SpectrAnalysis_RVI.mq5：每次计算取最近 129 根 MT5 RVI(14) 主线和信号线（倒序，aa[0] = 当前 K 线），各自 DCT 低通（保留前 20 个系数）。
    EA 在新 K 线第一个 tick 读序号 1、2：当前 K 线（第 j+1 根）只有开盘价（O=H=L=C），它的 RVI 用前面已收盘的项 + 0 算。
    RVI：up = (C−O) + 2(C−O)[−1] + 2(C−O)[−2] + (C−O)[−3]，down 同理用 (H−L)，RVI = Σ14 up / Σ14 down；信号 = (R + 2R[−1] + 2R[−2] + R[−3])/6。
    返回 (主线_第 j 根, 信号_第 j 根, 主线_第 j−1 根, 信号_第 j−1 根)（都是第 j 根收盘后决策时看到的滤波值）。"""
    o, h, l, c = (B[k].astype(float) for k in "ohlc")
    co = c - o; hl = h - l
    up = co + 2 * shf(co) + 2 * shf(co, 2) + shf(co, 3)
    dn = hl + 2 * shf(hl) + 2 * shf(hl, 2) + shf(hl, 3)
    su = rsum(up, n); sd = rsum(dn, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        rvi = np.where(sd != 0, su / np.where(sd == 0, 1, sd), su)
    sig = (rvi + 2 * shf(rvi) + 2 * shf(rvi, 2) + shf(rvi, 3)) / 6.0
    # 第 j+1 根第一个 tick（放在下标 j）：本根 C−O=0、H−L=0
    up0 = 2 * co + 2 * shf(co) + shf(co, 2)               # 对第 j+1 根：2(C−O)[j] + 2(C−O)[j−1] + (C−O)[j−2]
    dn0 = 2 * hl + 2 * shf(hl) + shf(hl, 2)
    su0 = rsum(up, n - 1) + up0; sd0 = rsum(dn, n - 1) + dn0
    with np.errstate(invalid="ignore", divide="ignore"):
        rvi0 = np.where(sd0 != 0, su0 / np.where(sd0 == 0, 1, sd0), su0)
    sig0 = (rvi0 + 2 * rvi + 2 * shf(rvi) + shf(rvi, 2)) / 6.0
    a = _spectr_rows(rvi, rvi0, [1, 2]); b = _spectr_rows(sig, sig0, [1, 2])
    return a[:, 0], b[:, 0], a[:, 1], b[:, 1]


# =====================================================================================
# EA 函数
# =====================================================================================
def X1066(D, c):   # Exp_AroonSignal（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_aroon_signal(B); bc, sc = arrow_close(up, dn)
    return exp_net(D, B, up, bc, dn, sc, P, c, "mt5_1066_Exp_AroonSignal", tf, warm=12)


def X21196(D, c):   # Alexav D1 Profit GBPUSD（D1，对冲账户每个信号各开一笔；四单分批止盈按第一档整单）
    B = bars(D, DAY, SRV); o, h, cl = B["o"], B["h"], B["c"]
    ma = ema(h, 6); r = rsi_mt5(cl, 10); A = atr(B, 28); m = ema(cl, 5) - ema(cl, 21); m1 = shf(m)
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = (np.abs(m) - np.abs(m1)) / np.abs(m)
        buy = (o < ma) & (r < 80) & (cl > ma) & (r > 60) & ((m1 < 0) | (ratio > 0.5))
        sell = (o > ma) & (r > 25) & (cl < ma) & (r < 39) & ((m1 > 0) | (ratio > 0.15))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    def st(j, d, e):
        a = A[j]; return e - d * 1.6 * a, e + d * 1.0 * a, 0.0
    z = np.zeros(len(ent), bool)
    return run_book2(D, B, ent, z, z, st, 0, c, "mt5_21196_Alexav_D1_Profit", "D1", overlap=True)


def X1596(D, c):   # Exp_TrendContinuation（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    plus, minus = ind_trend_continuation(B)
    return cross_net(D, B, minus, plus, P, c, "mt5_1596_Exp_TrendContinuation", tf, warm=30)   # Plus < Minus → 买


def X1095(D, c):   # Exp_BinaryWave（H4，Mode=breakdown）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    w = ind_binarywave(B)
    return cross_net(D, B, w, np.zeros(len(w)), P, c, "mt5_1095_Exp_BinaryWave", tf, warm=61)


def X2158(D, c):   # Exp_RSIOMA_V2（H4，Mode=breakdown）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    R = ind_rsioma_v2(B); R1 = shf(R)
    with np.errstate(invalid="ignore"):
        up = R > 60; dn = R < 40
        bo = up & (R1 <= 60); so = dn & (R1 >= 40)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_2158_Exp_RSIOMA_V2", tf, warm=20)


def X21937(D, c):   # ssb5_123（H1，新 K 线开盘读 shift 0，按开盘价精确算）
    B = bars(D, H); O, Hh, L, C = (B[k].astype(float) for k in "ohlc")
    med = (Hh + L) / 2
    def sma_open(x, n): return (shf(rsum(x, n - 1)) + O) / n
    ao0 = sma_open(med, 5) - sma_open(med, 34); ao1 = shf(sma(med, 5) - sma(med, 34))
    mm = ema(O, 47) - ema(O, 95); osma = mm - sma(mm, 74)              # MACD/OsMA 用开盘价：第 k 根开盘就已确定
    smo = shf(smma(C, 45)) * (44 / 45) + O / 45                          # SMMA45(收) 在开盘那一刻
    K, Dd, S = 25, 12, 56
    hh0 = np.maximum(shf(rmax(Hh, K - 1)), O); ll0 = np.minimum(shf(rmin(L, K - 1)), O)
    num = C - rmin(L, K); den = rmax(Hh, K) - rmin(L, K)
    n0 = shf(rsum(num, S - 1)) + (O - ll0); d0 = shf(rsum(den, S - 1)) + (hh0 - ll0)
    with np.errstate(invalid="ignore", divide="ignore"):
        mainc = np.where(rsum(den, S) != 0, 100 * rsum(num, S) / rsum(den, S), 100.0)
        main0 = np.where(d0 != 0, 100 * n0 / np.where(d0 == 0, 1, d0), 100.0)
    sigc = smma(nz(mainc), Dd); sig0 = shf(sigc) * (Dd - 1) / Dd + main0 / Dd
    with np.errstate(invalid="ignore"):
        f = [np.sign(shf(O) - O),                                  # fcandle：O0 < O1 → +1
             np.sign(ao0), np.sign(ao1 - ao0),                       # fao、fao1（AO 下降 → +1）
             np.sign(mm), np.sign(mm - shf(mm)),                     # fmacd、fmacd1
             np.sign(shf(osma) - osma),                              # fosma1（OsMA 下降 → +1）
             np.sign(O - smo), np.sign(main0 - 50), np.sign(sig0 - 50)]
    F = np.vstack(f); bad = ~np.all(np.isfinite(F), axis=0)
    lg = np.all(F >= 0, axis=0) & ~bad; sg = np.all(F <= 0, axis=0) & ~bad
    lg[:250] = False; sg[:250] = False
    lgj = at_open(lg); sgj = at_open(sg)
    ent = np.where(lgj, 1, np.where(sgj, -1, 0))
    return run_book2(D, B, ent, sgj, lgj, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_21937_ssb5_123", "H1")


@njit(cache=False)
def _binario(o, h, l, first, mph, mpl, cl, P, maxhold):
    """Binario 的挂单/持仓逐分钟模拟（对冲账户，多空可以同时各一张）。"""
    n = len(o); nb = len(first)
    res = np.zeros((nb * 2 + 10, 6)); nr = 0
    bs = False; bs_px = 0.0; bs_sl = 0.0; bs_tp = 0.0; bs_T = 0.0; bs_S = 0.0
    ss = False; ss_px = 0.0; ss_sl = 0.0; ss_tp = 0.0; ss_T = 0.0; ss_S = 0.0
    Lon = False; Le = 0.0; Lsl = 0.0; Ltp = 0.0; Ls = 0; LT = 0.0; LS = 0.0
    Son = False; Se = 0.0; Ssl = 0.0; Stp = 0.0; Ss = 0; ST = 0.0; SS = 0.0
    for j in range(150, nb - 1):
        p = P[j]
        if not (p > 0) or not np.isfinite(mph[j]) or not np.isfinite(mpl[j]): continue
        if cl[j] < mph[j] and cl[j] > mpl[j]:
            if (not Lon) and (not bs):
                bs = True; bs_px = mph[j] + 25 * p; bs_sl = mpl[j] - 1 * p; bs_tp = mph[j] + 75 * p; bs_T = 15 * p; bs_S = 5 * p
            if (not Son) and (not ss):
                ss = True; ss_px = mpl[j] - 25 * p; ss_sl = mph[j] + 1 * p; ss_tp = mpl[j] - 75 * p; ss_T = 15 * p; ss_S = 5 * p
        a = first[j + 1]; b = first[j + 2] if j + 2 < nb else n
        for m in range(a, b):
            # 挂单成交（成交后删除全部挂单）
            fb = bs and h[m] >= bs_px; fs = ss and l[m] <= ss_px
            if fb and fs:
                if abs(o[m] - bs_px) <= abs(o[m] - ss_px): fs = False
                else: fb = False
            if fb:
                Lon = True; Le = max(o[m], bs_px); Lsl = bs_sl; Ltp = bs_tp; Ls = m; LT = bs_T; LS = bs_S
                bs = False; ss = False
            elif fs:
                Son = True; Se = min(o[m], ss_px); Ssl = ss_sl; Stp = ss_tp; Ss = m; ST = ss_T; SS = ss_S
                bs = False; ss = False
            if Lon:
                x = -1.0; why = 0
                if Lsl > 0 and l[m] <= Lsl: x = Lsl if (o[m] > Lsl or m == Ls) else o[m]; why = 1
                elif m > Ls and Ltp > 0 and h[m] >= Ltp: x = Ltp if o[m] < Ltp else o[m]; why = 2
                elif m - Ls >= maxhold: x = o[m]; why = 0
                if x > 0:
                    res[nr, 0] = Ls; res[nr, 1] = m; res[nr, 2] = 1; res[nr, 3] = Le; res[nr, 4] = x; res[nr, 5] = why; nr += 1
                    Lon = False
                elif h[m] - Le > LT + LS and Lsl < h[m] - (LT + LS):
                    Lsl = h[m] - LT
            if Son:
                x = -1.0; why = 0
                if Ssl > 0 and h[m] >= Ssl: x = Ssl if (o[m] < Ssl or m == Ss) else o[m]; why = 1
                elif m > Ss and Stp > 0 and l[m] <= Stp: x = Stp if o[m] > Stp else o[m]; why = 2
                elif m - Ss >= maxhold: x = o[m]; why = 0
                if x > 0:
                    res[nr, 0] = Ss; res[nr, 1] = m; res[nr, 2] = -1; res[nr, 3] = Se; res[nr, 4] = x; res[nr, 5] = why; nr += 1
                    Son = False
                elif Se - l[m] > ST + SS and (Ssl <= 0 or Ssl > l[m] + (ST + SS)):
                    Ssl = l[m] + ST
            if nr >= res.shape[0] - 2: return res[:nr]
    return res[:nr]


def _rows_to_rec(D, rows, ea, c, tf, fin=TAKER):
    out = []
    for r in rows:
        s, m, d, e, x, why = int(r[0]), int(r[1]), int(r[2]), float(r[3]), float(r[4]), int(r[5])
        out.append(rec(D, ea, c, tf, s, m, d, e, x, why, fin=fin))
    out.sort(key=lambda z: z["s"])
    return out


def X20844(D, c):   # Binario（H1，通道外两侧止损挂单，成交一侧删另一侧）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    mph = sma(B["h"], 144); mpl = sma(B["l"], 144)
    rows = _binario(D["o"], D["h"], D["l"], B["first"], mph.astype(float), mpl.astype(float), B["c"].astype(float), nz(P), MAXHOLD_MIN)
    return _rows_to_rec(D, rows, "mt5_20844_Binario", c, "H1")


def X1426(D, c):   # Exp_ColorSchaffTrendCycle（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    _, col = ind_color_schaff(B); cp = shf(col)
    with np.errstate(invalid="ignore"):
        up = col > 6; dn = col < 2
        bo = up & (cp >= 6); so = dn & (cp >= 2)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1426_Exp_ColorSchaffTrendCycle", tf, warm=25)


def X1384(D, c):   # Exp_ColorXADX（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    xp, xn, ad = ind_color_xadx(B)
    with np.errstate(invalid="ignore"):
        up = xp > xn; dn = xp < xn
        bo = up & (shf(xp) <= shf(xn)) & (ad > 30); so = dn & (shf(xp) >= shf(xn)) & (ad > 30)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1384_Exp_ColorXADX", tf, warm=10)


def X2274(D, c):   # Exp_XD-RangeSwitch（H4，Direct=FalshDirect 逆着信号）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn, up1, dn1 = ind_xd_rangeswitch(B, 4)
    # FalshDirect：缓冲 2（上方线起点）→ 买；缓冲 0（上方线）→ 平空；缓冲 3（下方线起点）→ 卖；缓冲 1（下方线）→ 平多
    return exp_net(D, B, up1, dn, dn1, up, P, c, "mt5_2274_Exp_XD-RangeSwitch", tf, warm=8)


def X1338(D, c):   # Exp_ColorStochNR（H4，Mode=OscDisposition）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_stoch_nr(B); cp = shf(col)
    with np.errstate(invalid="ignore"):
        up = col == 1; dn = col == 2
        bo = up & np.isfinite(cp) & (cp != 0); so = dn & np.isfinite(cp) & (cp != 0)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1338_Exp_ColorStochNR", tf, warm=16)


def X19414(D, c):   # RSI Eraser（H1，对冲账户：多空分开，每方向「当天开的单还在」就不再开）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    r = rsi_mt5(B["c"].astype(float), 14)
    Dd = bars(D, DAY, SRV); dday = srv_day(Dd["t"]); bday = srv_day(B["t"])
    pos = np.searchsorted(dday, bday) - 1                       # 第 k 根所在服务器日的前一日
    pl = np.where(pos >= 0, Dd["l"][np.clip(pos, 0, None)], np.nan); ph = np.where(pos >= 0, Dd["h"][np.clip(pos, 0, None)], np.nan)
    out = []
    for d in (1, -1):
        opened = []                                              # (服务器日, 出场分钟)
        for j in range(30, nb - 1):
            if r[j] == 0 or not np.isfinite(P[j]): continue
            if (d > 0) != (r[j] > 50): continue
            k = j + 1; s = first[k]; p = P[j]; px = B["c"][j]
            if not np.isfinite(pl[k]): continue
            if d > 0 and not (pl[k] - 10 * p >= px - 50 * p): continue
            if d < 0 and not (ph[k] + 10 * p <= px + 50 * p): continue
            if any(dy == bday[k] and mx > s for dy, mx in opened): continue
            e = o[s]; sl = e - d * 50 * p; tp = e + d * 150 * p
            cap = min(s + MAXHOLD_MIN, n)
            m, x, why = sim(o, h, l, s, cap, d, e, sl, tp, 50 * p, 3, False)
            out.append(rec(D, "mt5_19414_RSI_Eraser", c, "H1", s, m, d, e, x, why))
            opened = [z for z in opened if z[1] > s]; opened.append((bday[k], m))
    out.sort(key=lambda z: z["s"])
    return out


def X18164(D, c):   # Statistics（H1，每根开盘平旧开新）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; t = B["t"]; body = (B["c"] - B["o"]).astype(float); nb = len(t)
    bull = np.zeros(nb); bear = np.zeros(nb)
    thr = shf(P) * 1.0                                           # 10 points = 1 个 4 位点（按第 k−1 根的点值）
    for dd in range(1, 11):
        idx = np.searchsorted(t, t - dd * DAY); ok = (idx < nb) & (t[np.clip(idx, 0, nb - 1)] == t - dd * DAY)
        bdy = np.where(ok, body[np.clip(idx, 0, nb - 1)], 0.0)
        with np.errstate(invalid="ignore"):
            keep = ok & (np.abs(bdy) >= thr) & (bdy != 0)
        bull += np.where(keep & (bdy > 0), bdy, 0.0); bear += np.where(keep & (bdy < 0), -bdy, 0.0)
    sig = np.sign(bull - bear); sig[: 11 * 24] = 0; sig[~np.isfinite(thr)] = 0
    ent = at_open(sig.astype(int))
    allx = np.ones(nb, bool)
    return run_book2(D, B, ent, allx, allx, stopsP(P, 15, 0, 0), 0, c, "mt5_18164_Statistics", "H1")


def X1234(D, c):   # Exp_VortexIndicator（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    up, dn = ind_vortex(B, 14)
    return cross_net(D, B, up, dn, P, c, "mt5_1234_Exp_VortexIndicator", tf, warm=19)


@njit(cache=False)
def _currencyprofits(o, h, l, first, lo6, hi6, trend, slp, maxhold):
    n = len(o); nb = len(first); res = np.zeros((n // 30 + 10, 6)); nr = 0
    pos = 0; e = 0.0; sl = 0.0; s0 = 0
    for k in range(100, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        lo = lo6[k]; hi = hi6[k]; tr_ = trend[k]; sp = slp[k]
        if not (np.isfinite(lo) and np.isfinite(hi) and np.isfinite(sp)): continue
        for m in range(a, b):
            if pos != 0:
                x = -1.0; why = 0
                if pos > 0:
                    if l[m] <= sl: x = sl if (o[m] > sl or m == s0) else o[m]; why = 1
                    elif m > s0 and h[m] >= hi: x = hi if o[m] < hi else o[m]; why = 0
                else:
                    if h[m] >= sl: x = sl if (o[m] < sl or m == s0) else o[m]; why = 1
                    elif m > s0 and l[m] <= lo: x = lo if o[m] > lo else o[m]; why = 0
                if x < 0 and m - s0 >= maxhold: x = o[m]; why = 0
                if x > 0:
                    res[nr, 0] = s0; res[nr, 1] = m; res[nr, 2] = pos; res[nr, 3] = e; res[nr, 4] = x; res[nr, 5] = why; nr += 1
                    pos = 0
                continue                                      # 平仓那一笔 return，下一笔才可能再开
            if tr_ > 0 and l[m] <= lo:
                pos = 1; e = lo if o[m] > lo else o[m]; sl = e - sp; s0 = m
                if l[m] <= sl:
                    res[nr, 0] = m; res[nr, 1] = m; res[nr, 2] = 1; res[nr, 3] = e; res[nr, 4] = sl; res[nr, 5] = 1; nr += 1; pos = 0
            elif tr_ < 0 and h[m] >= hi:
                pos = -1; e = hi if o[m] < hi else o[m]; sl = e + sp; s0 = m
                if h[m] >= sl:
                    res[nr, 0] = m; res[nr, 1] = m; res[nr, 2] = -1; res[nr, 3] = e; res[nr, 4] = sl; res[nr, 5] = 1; nr += 1; pos = 0
            if nr >= res.shape[0] - 2: return res[:nr]
    return res[:nr]


def X17641(D, c):   # Currencyprofits_01.1（H1，逐分钟：价格碰到前 6 根最低/最高进出）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"].astype(float)
    lo6 = shf(rmin(B["l"], 6)); hi6 = shf(rmax(B["h"], 6))
    tr_ = shf(np.sign(nz(sma(C, 32) - sma(C, 86))) * np.where(np.isfinite(sma(C, 86)), 1, 0))
    rows = _currencyprofits(D["o"], D["h"], D["l"], B["first"], lo6, hi6, nz(tr_), 170 * shf(P), MAXHOLD_MIN)
    return _rows_to_rec(D, rows, "mt5_17641_Currencyprofits", c, "H1")


def X1245(D, c):   # Exp_AnchoredMomentum（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    m = ind_anchored_momentum(B["c"].astype(float), 8); m1 = shf(m)
    with np.errstate(invalid="ignore"):
        up = m > 0.025; dn = m < -0.025
        bo = up & (m1 <= 0.025); so = dn & (m1 <= -0.025)          # 开空条件照字面：前一根也 ≤ −0.025
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1245_Exp_AnchoredMomentum", tf, warm=12)


def X1295(D, c):   # Exp_AML（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    col = ind_color_aml(B, P); cp = shf(col)
    with np.errstate(invalid="ignore"):
        up = col == 2; dn = col == 0
        bo = up & np.isfinite(cp) & (cp != 2); so = dn & np.isfinite(cp) & (cp != 0)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1295_Exp_AML", tf, warm=20)


def X1167(D, c):   # Exp_2pbIdealXOSMA（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_2pb_ideal_xosma(B, P)
    return slope_net(D, B, v, P, c, "mt5_1167_Exp_2pbIdealXOSMA", tf, warm=36)


def X1238(D, c):   # Exp_UltraWPR（H4）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    bu, be = ind_ultra_wpr(B)
    return cross_net(D, B, bu, be, P, c, "mt5_1238_Exp_UltraWPR", tf, warm=50)


@njit(cache=False)
def _cci_now(C1, hk, cm, n):
    """每分钟收盘时 H1 CCI(n, 收盘) 的 shift 0：窗口 = 前 n−1 根已收盘 H1 收盘价 + 当前价。"""
    N = len(cm); out = np.full(N, np.nan); w = np.zeros(n)
    for m in range(N):
        k = hk[m]
        if k < n - 1: continue
        for i in range(n - 1): w[i] = C1[k - n + 1 + i]
        w[n - 1] = cm[m]
        mu = w.mean(); md = 0.0
        for i in range(n): md += abs(w[i] - mu)
        md /= n
        out[m] = (cm[m] - mu) / (0.015 * md) if md != 0 else 0.0
    return out


def X18663(D, c):   # RabbitM2（逐 tick → 每根 M1 收盘判断、下一分钟开盘执行；图表 H1）
    t = D["t"]; cm = D["c"].astype(float); n = len(t)
    Bm = dict(t=t, o=D["o"], h=D["h"], l=D["l"], c=D["c"], first=np.arange(n))
    B1 = bars(D, H); C1 = B1["c"].astype(float); P1 = atr(B1, 14) / PTS["H1"]
    hk = np.searchsorted(B1["t"], t, "right") - 1               # 每分钟所在 H1 根
    a40 = 2 / 41; a80 = 2 / 81; e40 = ema(C1, 40); e80 = ema(C1, 80)
    kp = np.clip(hk - 1, 0, None)
    f0 = np.where(hk >= 1, e40[kp] * (1 - a40) + a40 * cm, np.nan); s0 = np.where(hk >= 1, e80[kp] * (1 - a80) + a80 * cm, np.nan)
    st = pd.Series(np.where(f0 < s0, -1.0, np.where(f0 > s0, 1.0, np.nan))).ffill().fillna(0).to_numpy()
    cci = _cci_now(C1, hk.astype(np.int64), cm, 14)
    w = wpr_mt5(Bm, 50); w = np.where(w == 0, -1.0, w); wl = shf(w)
    hh100 = shf(rmax(B1["h"], 100))[np.clip(hk, 0, None)]; ll100 = shf(rmin(B1["l"], 100))[np.clip(hk, 0, None)]
    with np.errstate(invalid="ignore"):
        sell = (w < -20) & (wl > -20) & (wl < 0) & (st < 0) & (cci > 101)
        buy = (w > -80) & (wl < -80) & (wl < 0) & (st > 0) & (cci < 99)
        exl = (f0 < s0) | (D["l"] < ll100); exs = (f0 > s0) | (D["h"] > hh100)
    warm = int(np.searchsorted(hk, 101))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:warm] = 0
    Pm = P1[kp]
    return run_book2(D, Bm, ent, exl, exs, stopsP(Pm, 50, 50, 0), 0, c, "mt5_18663_RabbitM2", "M5")


def X18776(D, c):   # iCCI iMA（H1，对冲账户每个信号各开一笔，新 K 线开盘读 shift 0）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O = B["o"].astype(float)
    tp = ((B["h"] + B["l"] + B["c"]) / 3).astype(float)
    cc = cci_x(tp, 14); ma = ema_valid(cc, 15); a = 2 / 16
    c0 = cci_open(tp, O, 14); m0 = shf(ma) * (1 - a) + a * c0
    c2 = shf(cc, 2); m2 = shf(ma, 2)
    with np.errstate(invalid="ignore"):
        cb = ((c2 > 100) & (c0 <= 100)) | ((c0 < m0) & (c2 >= m2))
        cs = ((c2 < -100) & (c0 >= -100)) | ((c0 > m0) & (c2 <= m2))
        ob = (c0 > m0) & (c2 < m2); os_ = (c0 < m0) & (c2 > m2)
    ob[:40] = False; os_[:40] = False
    ent = np.where(at_open(ob), 1, np.where(at_open(os_), -1, 0))
    return run_book2(D, B, ent, at_open(cb), at_open(cs), stopsP(P, 50, 40, 0), 0, c, "mt5_18776_iCCI_iMA", "H1", overlap=True)


def X22003(D, c):   # Breadandbutter2（H1，对冲账户每个信号各开一笔，新 K 线开盘读 shift 0）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, Hh, L, C = (B[k].astype(float) for k in "ohlc")
    ADX, PDI, NDI = adx_mt5(B, 14); a = 2 / 15
    pdm = np.maximum(O - shf(Hh), 0); ndm = np.maximum(shf(L) - O, 0)
    p2 = np.where(pdm > ndm, pdm, 0.0); n2 = np.where(ndm > pdm, ndm, 0.0)
    trv = np.abs(O - shf(C)); safe = np.where(trv == 0, 1, trv)
    PD = np.where(trv != 0, 100 * p2 / safe, 0.0); ND = np.where(trv != 0, 100 * n2 / safe, 0.0)
    pd0 = shf(PDI) * (1 - a) + a * PD; nd0 = shf(NDI) * (1 - a) + a * ND; s_ = pd0 + nd0
    with np.errstate(invalid="ignore", divide="ignore"):
        dx0 = np.where(s_ != 0, 100 * np.abs(pd0 - nd0) / np.where(s_ == 0, 1, s_), 0.0)
    adx0 = shf(ADX) * (1 - a) + a * dx0; adx1 = shf(ADX)
    am = ama_mt5(C, 9, 2, 30); fsc = 2 / 3; ssc = 2 / 31
    sig = np.abs(O - shf(C, 9)); noise = np.abs(O - shf(C)) + shf(rsum(np.abs(np.r_[0.0, np.diff(C)]), 8))
    with np.errstate(invalid="ignore", divide="ignore"):
        er = np.where(noise != 0, sig / np.where(noise == 0, 1, noise), 0.0)
    sc = er * (fsc - ssc) + ssc; am0 = shf(am) + sc * sc * (O - shf(am)); am1 = shf(am)
    with np.errstate(invalid="ignore"):
        buy = (adx0 < adx1) & (am0 > am1); sell = (adx0 > adx1) & (am0 < am1)
    buy[:60] = False; sell[:60] = False
    bj = at_open(buy); sj = at_open(sell)
    ent = np.where(bj, 1, np.where(sj, -1, 0))
    return run_book2(D, B, ent, sj, bj, stopsP(P, 50, 50, 0), 0, c, "mt5_22003_Breadandbutter2", "H1", overlap=True)


def X2056(D, c):   # Exp_BlauErgodic（H4，Mode=twist）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_blau_ergodic(B)
    return slope_net(D, B, v, P, c, "mt5_2056_Exp_BlauErgodic", tf, warm=5)


def X77060(D, c):   # SessionReopenEA（H1：服务器 01:00 开多，跳过周一，持有 2 小时）
    B = bars(D, H); t = B["t"]; nb = len(t)
    hs = srv_hour(t); dow = (srv_day(t) + 4) % 7                 # 1970-01-01 是周四；MQL day_of_week：0 周日 … 1 周一
    rng = shf(rsum((B["h"] - B["l"]).astype(float), 480) / 480)  # 前 480 根 H1 的平均振幅（不含当根）
    cond = (hs == 1) & (dow != 1) & np.isfinite(rng)
    ent = at_open(cond.astype(int))
    def st(j, d, e): return e - 2.0 * rng[j + 1], 0.0, 0.0
    return run_book(D, B, ent, np.zeros(nb), st, 0, c, "mt5_77060_SessionReopenEA", "H1", maxhold=120)


def X16952(D, c):   # JS-MA-Day（H1 图表，D1 SMA3(中价)；23 点全平）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; t = B["t"]; nb = len(t); O = B["o"].astype(float)
    Dd = bars(D, DAY, SRV); dday = srv_day(Dd["t"]); bday = srv_day(t); hs = srv_hour(t)
    di = np.searchsorted(dday, bday)                             # 第 k 根所在服务器日在 Dd 里的下标
    md = ((Dd["h"] + Dd["l"]) / 2).astype(float)
    # 当天到第 k 根开盘为止的最高/最低（之前已收盘的 H1 + 本根开盘价）
    g = pd.Series(bday)
    hi_c = pd.Series(B["h"]).groupby(g).cummax().to_numpy(); lo_c = pd.Series(B["l"]).groupby(g).cummin().to_numpy()
    same = np.r_[False, bday[1:] == bday[:-1]]
    hi0 = np.where(same, np.maximum(shf(hi_c), O), O); lo0 = np.where(same, np.minimum(shf(lo_c), O), O)
    def at(arr, k):
        k = np.asarray(k); ok = (k >= 0) & (k < len(arr)); return np.where(ok, arr[np.clip(k, 0, len(arr) - 1)], np.nan)
    MA0 = ((hi0 + lo0) / 2 + at(md, di - 1) + at(md, di - 2)) / 3
    MA1 = (at(md, di - 1) + at(md, di - 2) + at(md, di - 3)) / 3
    MA2 = (at(md, di - 2) + at(md, di - 3) + at(md, di - 4)) / 3
    Op0 = at(Dd["o"], di); Op1 = at(Dd["o"], di - 1)
    with np.errstate(invalid="ignore"):
        buy = (MA0 < MA1) & (MA0 > Op0) & (MA1 < MA2) & (MA1 > Op1) & (hs < 23)
        sell = (MA0 > MA1) & (MA0 < Op0) & (MA1 > MA2) & (MA1 < Op1) & (hs < 23)
    ent = np.where(at_open(buy), 1, np.where(at_open(sell), -1, 0)); ent[:24 * 5] = 0
    ex = at_open(hs >= 23)
    def st(j, d, e):
        p = P[j]; return e - d * 50 * p, e + d * 300 * p, 15 * p, 5 * p
    return book(D, B, ent, ex, ex, st, c, "mt5_16952_JS-MA-Day", "H1")


def X2014(D, c):   # Exp_BlauSMStochastic（H4，Mode=twist）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    v = ind_blau_sm_stochastic(B)
    return slope_net(D, B, v, P, c, "mt5_2014_Exp_BlauSMStochastic", tf, warm=10)


def X16109(D, c):   # Exp_i-SpectrAnalysis_RVI（H4，每根决策时重算 DCT 低通，两线交叉）
    tf = "H4"; B = tf_bars(D, tf); P = tf_points(D, B, tf)
    a1, b1, a2, b2 = ind_spectr_rvi(B)
    with np.errstate(invalid="ignore"):
        up = a1 > b1; dn = a1 < b1
        bo = up & (a2 <= b2); so = dn & (a2 >= b2)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_16109_SpectrAnalysis_RVI", tf, warm=150)


def X78293(D, c):   # London Breakout EA（H1：服务器 0–7 点亚洲区间，7–11 点收盘突破，20 点平仓，每天一单）
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; A = atr(B, 14); t = B["t"]; nb = len(t)
    hs = srv_hour(t); bd = srv_day(t); C = B["c"].astype(float)
    g = pd.DataFrame(dict(d=bd, h=np.where(hs < 7, B["h"], np.nan), l=np.where(hs < 7, B["l"], np.nan)))
    ahi = g.groupby("d").h.transform("max").to_numpy(); alo = g.groupby("d").l.transform("min").to_numpy()
    buf = shf(P)                                                 # 10 points = 1 个 4 位点（按第 k−1 根）
    with np.errstate(invalid="ignore"):
        win = (hs >= 7) & (hs < 11) & np.isfinite(ahi) & np.isfinite(alo) & (ahi > alo)
        bsig = win & (shf(C) > ahi + buf); ssig = win & (shf(C) < alo - buf) & ~bsig
    s_ = np.where(bsig, 1, np.where(ssig, -1, 0))
    first_of_day = np.zeros(nb, int)
    seen = set()
    for k in np.flatnonzero(s_ != 0):
        if bd[k] in seen: continue
        seen.add(bd[k]); first_of_day[k] = s_[k]
    ent = at_open(first_of_day)
    ex = at_open(hs >= 20)
    def st(j, d, e):
        k = j + 1; bf = buf[k]
        sl = (alo[k] - bf) if d > 0 else (ahi[k] + bf)
        dist = d * (e - sl)
        if not (dist > 0) or dist > 3.0 * A[j]: return None
        return sl, e + d * 1.5 * dist, 0.0, 0.0
    return book(D, B, ent, ex, ex, st, c, "mt5_78293_LondonBreakout", "H1")


def X76927(D, c):   # Session Range Desk（H1：01:15 取前 8 根区间，D1 ATR 过滤，收盘突破，2R 止盈、1R 保本，23 点平仓）
    B = bars(D, H); t = B["t"]; nb = len(t); hs = srv_hour(t); bd = srv_day(t); C = B["c"].astype(float)
    Dd = bars(D, DAY, SRV); Ad = atr(Dd, 14); dday = srv_day(Dd["t"])
    di = np.searchsorted(dday, bd) - 1
    atr1 = np.where(di >= 0, Ad[np.clip(di, 0, None)], np.nan)        # D1 ATR14 shift 1
    rh = shf(rmax(B["h"], 8)); rl = shf(rmin(B["l"], 8))              # 在 01:00 那根上：前 8 根（不含当根）
    ent_raw = np.zeros(nb, int); RH = np.full(nb, np.nan); RL = np.full(nb, np.nan)
    for k0 in np.flatnonzero(hs == 1):
        hi, lo, a = rh[k0], rl[k0], atr1[k0]
        if not (np.isfinite(hi) and np.isfinite(lo) and np.isfinite(a)) or hi - lo <= 0: continue
        if hi - lo < 0.10 * a or hi - lo > 0.40 * a: continue
        for m in range(k0 + 1, min(k0 + 23, nb)):
            if bd[m] != bd[k0] or hs[m] >= 23: break
            if C[m - 1] > hi: ent_raw[m] = 1
            elif C[m - 1] < lo: ent_raw[m] = -1
            if ent_raw[m] != 0:
                RH[m] = hi; RL[m] = lo; break
    ent = at_open(ent_raw); ex = at_open(hs >= 23)
    def st(j, d, e):
        k = j + 1; sl = RL[k] if d > 0 else RH[k]
        dist = d * (e - sl)
        if not (dist > 0): return None
        return sl, e + d * 2.0 * dist, dist
    return book(D, B, ent, ex, ex, st, c, "mt5_76927_SessionRangeDesk", "H1", mode=3)


FUNCS = [X1066, X21196, X1596, X1095, X2158, X21937, X20844, X1426, X1384, X2274, X1338, X19414, X18164, X1234,
         X17641, X1245, X1295, X1167, X1238, X18663, X18776, X22003, X2056, X77060, X16952, X2014, X16109, X78293, X76927]
