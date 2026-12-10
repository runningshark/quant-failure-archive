# -*- coding: utf-8 -*-
"""第 30 批（第二阶段：带自定义指标）：list_30.json 里能翻成规则的 EA。
规则见 rules_30.md，全部 25 个的去留见 triage_30.json。
每个自定义指标翻成一个 ind_* 函数（输入 K 线 dict，输出各缓冲区数组，颜色缓冲照源码算），EA 函数调用它。"""
from smooth import *            # Kositsin SmoothAlgorithms 的翻译（本批只用到 rftl）
import smooth as SM
from eng import *               # 放在后面：sma/ema/smma/lwma 等用 eng 的 MT4/MT5 口径
import numpy as np
import pandas as pd
from numba import njit


# ======================================================================
# 小工具
# ======================================================================
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def last_closed(tbig, T):
    """时刻 T 时，大周期（开盘时间数组 tbig）里最近一根已收盘的下标。"""
    return np.searchsorted(tbig, T, "right") - 2


def nz(x):
    return np.nan_to_num(np.asarray(x, float), nan=0.0)


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, reent=False):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组。
    reent=True：信号 j 在 j+1 整根内有效；j+1 开盘时还在持仓、这根里出场了，就在出场那一分钟再进（每根最多 1 笔）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]; bend = first[j + 2] if j + 2 < nb else n
        if not overlap and s < free_at:
            if not reent or free_at >= bend: continue
            s = free_at
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


@njit(cache=False)
def simt(o, h, l, s, cap, d, e, sl, tp, act, trail, step):
    """1 分钟逐笔，MT5 式移动：浮盈 > act 且 止损比 价−(trail+step) 更差 → 止损 = 价−trail（空单对称，空单无止损也移）。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            px = h[m]
            if trail > 0 and px - e > act and sl < px - (trail + step): sl = px - trail
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            px = l[m]
            if trail > 0 and e - px > act and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def ao_ind(B):
    md = price(B, 4); return sma(md, 5) - sma(md, 34)


def ac_ind(B):
    ao = ao_ind(B); return ao - sma(ao, 5)


def cci_x(x, n):
    """MT5 iCCI 公式，作用在给定价格序列上（|偏差|均值为 0 时记 0）。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        r = (x - m) / (0.015 * md)
    return np.where(md == 0, 0.0, r)


# ======================================================================
# 指标
# ======================================================================
def ind_vq(B, P, Length=5, Method=3, Smoothing=1, Filter=5):
    """VQ.mq4（Volatility Quality，raff1410）。Method 3 = LWMA。Filter×Point 用 ATR 点 P 换算。
    缓冲：SumVQ(0)、UpBuffer(1)/DnBuffer(2)（按 DIR 上色，空 = NaN）、UpArrow(3)/DnArrow(4)、VQ、DIR。"""
    MH = ma(B["h"], Length, Method); ML = ma(B["l"], Length, Method)
    MO = ma(B["o"], Length, Method); MC = ma(B["c"], Length, Method); MC1 = sh(MC, Smoothing)
    with np.errstate(divide="ignore", invalid="ignore"):
        den1 = np.maximum(MH - ML, np.maximum(MH - MC1, MC1 - ML))
        VQ = np.abs(((MC - MC1) / den1 + (MC - MO) / (MH - ML)) * 0.5) * ((MC - MC1 + (MC - MO)) * 0.5)
    n = len(VQ); SumVQ = np.full(n, np.nan); DIR = np.zeros(n); up = np.full(n, np.nan); dn = np.full(n, np.nan)
    ua = np.full(n, np.nan); da = np.full(n, np.nan)
    s = np.nan; d = 0.0
    for i in range(n):
        v = VQ[i]
        if not np.isfinite(v):
            DIR[i] = d; SumVQ[i] = s; continue
        if not np.isfinite(s): s = B["c"][i - 1] if i > 0 else B["c"][i]
        prev = s
        if not (Filter > 0 and abs(v) < Filter * P[i]): s = s + v
        if s - prev > 0: d = 1.0
        if prev - s > 0: d = -1.0
        SumVQ[i] = s; DIR[i] = d
        if d > 0:
            up[i] = s
            if i > 0 and DIR[i - 1] < 0: up[i - 1] = SumVQ[i - 1]
            dn[i] = np.nan
        elif d < 0:
            dn[i] = s
            if i > 0 and DIR[i - 1] > 0: dn[i - 1] = SumVQ[i - 1]
            up[i] = np.nan
        if i > 0 and d == 1 and DIR[i - 1] == -1: ua[i] = SumVQ[i - 1]
        if i > 0 and d == -1 and DIR[i - 1] == 1: da[i] = SumVQ[i - 1]
    return dict(SumVQ=SumVQ, UpBuffer=up, DnBuffer=dn, UpArrow=ua, DnArrow=da, VQ=VQ, DIR=DIR)


def ind_trix(B, TRIX_Period=13, Signal_Period=8):
    """TRIX.mq4（raff1410）：SMMA→SMMA→EMA 三重平滑后的变化率；信号线 EMA8。
    缓冲：0 trix、1 signal、2 上箭头（信号线由上穿到下 = trix 上穿信号线）、3 下箭头、4/5 柱 = trix−signal。"""
    b1 = smma(B["c"], TRIX_Period); b2 = smma(b1, TRIX_Period); b7 = ema(b2, TRIX_Period)
    trix = (b7 - sh(b7)) / sh(b7); sig = ema(trix, Signal_Period)
    upa = np.where((sig < trix) & (sh(sig) >= sh(trix)), sig - 0.0001, np.nan)
    dna = np.where((sig > trix) & (sh(sig) <= sh(trix)), sig + 0.0001, np.nan)
    return dict(trix=trix, signal=sig, up_arrow=upa, dn_arrow=dna, hist=trix - sig)


def ind_madelta(B, P, d=0.00195, m=39.2, F=26, S=51):
    """madelta_inc.mq5：px = (m×(SMA26(加权价) − EMA51(中价)))³，高低门槛滞回。
    均线差先按 ATR 点 P 换成欧元美元口径（1 点 = 0.0001）。缓冲：ag=px、ac=颜色(1 升 / 2 降 / 0 未定)、bg=hi、cg=lo。"""
    mf = sma(price(B, 6), F); ms = ema(price(B, 4), S)
    diff = (mf - ms) / P * 0.0001
    px = (m * diff) ** 3
    n = len(px); ag = px.copy(); ac = np.zeros(n); bg = np.full(n, np.nan); cg = np.full(n, np.nan)
    hi = 0.0; lo = 0.0; tr = 0
    for i in range(n):
        v = px[i]
        if not np.isfinite(v): continue
        if v > hi: hi = v; lo = hi - d; tr = 1
        if v < lo: lo = v; hi = lo + d; tr = 2
        bg[i] = hi; cg[i] = lo; ac[i] = tr
    return dict(ag=ag, ac=ac, bg=bg, cg=cg)


def ind_heiken_ashi(B):
    """MT5 Examples\\Heiken_Ashi：缓冲 0 开、1 高、2 低、3 收、4 颜色（开<收 为 0 蓝，否则 1 红）。"""
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]; n = len(o)
    ho = np.empty(n); hc = (o + h + l + c) / 4.0
    ho[0] = o[0]; hc0 = c[0]; prevc = hc0
    for i in range(1, n):
        ho[i] = (ho[i - 1] + prevc) / 2.0; prevc = hc[i]
    hcl = hc.copy(); hcl[0] = hc0
    hh = np.maximum(h, np.maximum(ho, hcl)); hl = np.minimum(l, np.minimum(ho, hcl))
    col = np.where(ho < hcl, 0.0, 1.0)
    return dict(open=ho, high=hh, low=hl, close=hcl, color=col)


def ind_ravi(B, Period1=12, Period2=72):
    """Ravi.mq4：100×(SMA_p1 − SMA_p2)/SMA_p2（收盘价）。"""
    s1 = sma(B["c"], Period1); s2 = sma(B["c"], Period2)
    return dict(ravi=(s1 - s2) / s2 * 100.0)


@njit(cache=False)
def _cci_first_tick(tp, op, n):
    """新 K 线第一个价位（高=低=收=开）时的 CCI：窗口最后一个典型价换成开盘价。"""
    N = len(tp); out = np.full(N, np.nan)
    for k in range(n - 1, N):
        s = op[k]
        for i in range(k - n + 1, k): s += tp[i]
        mu = s / n
        md = abs(op[k] - mu)
        for i in range(k - n + 1, k): md += abs(tp[i] - mu)
        md /= n
        out[k] = 0.0 if md == 0 else (op[k] - mu) / (0.015 * md)
    return out


@njit(cache=False)
def _ccit3_live(cfin, cfirst, w1, c1, c2, c3, c4):
    """CCIT3_Simple 实盘口径：每根新 K 线先用 第1根(已收盘)最终 CCI 再用 第0根第一个价位 CCI 各推一次 6 级 EMA，
    状态连续 → 每根 K 线被推两次（先首价、后终值）。返回每根收盘后的 MCCI（= 用终值那次的输出）。"""
    n = len(cfin); out = np.zeros(n); w2 = 1.0 - w1
    e1 = e2 = e3 = e4 = e5 = e6 = 0.0
    for k in range(n):
        for step in range(2):
            v = cfirst[k] if step == 0 else cfin[k]
            if not np.isfinite(v): continue
            if v < 1000:
                e1 = w1 * v + w2 * e1; e2 = w1 * e1 + w2 * e2; e3 = w1 * e2 + w2 * e3
                e4 = w1 * e3 + w2 * e4; e5 = w1 * e4 + w2 * e5; e6 = w1 * e5 + w2 * e6
                r = c1 * e6 + c2 * e5 + c3 * e4 + c4 * e3
            else:
                r = 0.0
            if step == 1: out[k] = r
    return out


def ind_ccit3_simple(B, CCI_Period=285, T3_Period=60, Koeff_B=0.618):
    """CCIT3_Simple_v_2-01.mq5：CCI(典型价) 再做 T3（6 级 EMA，n=(T3_Period+1)/2 整除）。
    缓冲：0 MCCI、1 颜色(>0 为 1 绿、<0 为 2 红、=0 为 0)、2 MA(=MCCI)、3 MA 颜色(恒 1)。"""
    tp = (B["h"] + B["l"] + B["c"]) / 3.0
    cfin = cci_x(tp, CCI_Period)
    cfirst = _cci_first_tick(tp, B["o"].astype(float), CCI_Period)
    b = Koeff_B; b2 = b * b; b3 = b2 * b
    c1 = -b3; c2 = 3.0 * (b2 + b3); c3 = -3.0 * (2.0 * b2 + b + b3); c4 = 1.0 + 3.0 * b + b3 + 3.0 * b2
    nn = T3_Period
    nn = 1 if nn < 1 else (nn + 1) // 2
    w1 = 2.0 / (nn + 1.0)
    mc = _ccit3_live(cfin, cfirst, w1, c1, c2, c3, c4)
    col = np.where(mc > 0, 1.0, np.where(mc < 0, 2.0, 0.0))
    return dict(MCCI=mc, color=col, MA=mc.copy(), MAcolor=np.ones(len(mc)))


def ind_inverse_reaction(B, MaPeriod=3, Coefficient=1.618):
    """InverseReaction.mq5：PriceChanges = 收−开；上界 = Coefficient × 最近 MaPeriod 根（含本根）|收−开| 均值；下界 = −上界。"""
    pc = B["c"] - B["o"]
    u = Coefficient * pd.Series(np.abs(pc)).rolling(MaPeriod).mean().to_numpy()
    return dict(PriceChanges=pc, UpperLevel=u, LowerLevel=-u)


@njit(cache=False)
def _supertrend_k(cci, a, hi, lo, L):
    n = len(cci); TU = np.zeros(n); TD = np.zeros(n); SU = np.zeros(n); SD = np.zeros(n)
    for i in range(1, n):
        c0 = cci[i]; c1 = cci[i - 1]
        if not (np.isfinite(c0) and np.isfinite(c1) and np.isfinite(a[i])): continue
        if c0 >= L and c1 < L: TU[i] = TD[i - 1]
        if c0 <= L and c1 > L: TD[i] = TU[i - 1]
        if c0 > L:
            TU[i] = lo[i] - a[i]
            if TU[i] < TU[i - 1] and c1 >= L: TU[i] = TU[i - 1]
        if c0 < L:
            TD[i] = hi[i] + a[i]
            if TD[i] > TD[i - 1] and c1 <= L: TD[i] = TD[i - 1]
        if TD[i - 1] != 0.0 and TU[i] != 0.0: SU[i] = TU[i]
        if TU[i - 1] != 0.0 and TD[i] != 0.0: SD[i] = TD[i]
    return TU, TD, SU, SD


def ind_supertrend(B, CCIPeriod=50, ATRPeriod=5, Level=0):
    """Supertrend.mq5（jnrtrading / Kositsin 版）：CCI(典型价) 与 Level 比较决定方向，线 = 低−ATR 或 高+ATR 且只朝有利方向移动。
    缓冲：0 TrendUp、1 TrendDown、2 SignUp(买点)、3 SignDown(卖点)；空值 0。"""
    TU, TD, SU, SD = _supertrend_k(cci(B, CCIPeriod), atr(B, ATRPeriod), B["h"].astype(float), B["l"].astype(float), float(Level))
    return dict(TrendUp=TU, TrendDown=TD, SignUp=SU, SignDown=SD)


def ind_custom_ma(x, period, method):
    """Custom Moving Average Input Color.mq5：SMA/EMA/SMMA/LWMA（PLOT_SHIFT 只影响画图，CopyBuffer 取未平移的缓冲）。"""
    return ma(x, period, method)


# ---------------- MQL5 向导 K 线形态（ACandlePatterns.mqh） ----------------
def cp_base(B, ma_period):
    o, h, l, c = B["o"], B["h"], B["l"], B["c"]
    AB = sma(np.abs(o - c), ma_period)                 # AvgBody(1)：shift1..shift(ma_period)
    MA = sma(c, ma_period)                              # CloseAvg
    return o, h, l, c, AB, MA


def cp_patterns(B, ma_period):
    o, h, l, c, AB, MA = cp_base(B, ma_period)
    O2, C2, H2, L2, MA2 = sh(o), sh(c), sh(h), sh(l), sh(MA)
    O3, C3, H3, L3 = sh(o, 2), sh(c, 2), sh(h, 2), sh(l, 2)
    MP1, MP2, MP3 = (h + l) / 2, (H2 + L2) / 2, (H3 + L3) / 2
    MOC2 = (O2 + C2) / 2
    return dict(
        bull_engulf=(O2 > C2) & (c - o > AB) & (c > O2) & (MOC2 < MA2) & (o < C2),
        bear_engulf=(O2 < C2) & (o - c > AB) & (c < O2) & (MOC2 > MA2) & (o > C2),
        bull_harami=(c > o) & (O2 - C2 > AB) & (c < O2) & (o > C2) & (MP2 < MA2),
        bear_harami=(c < o) & (C2 - O2 > AB) & (c > O2) & (o < C2) & (MP2 > MA2),
        white_soldiers=(C3 - O3 > AB) & (C2 - O2 > AB) & (c - o > AB) & (MP2 > MP3) & (MP1 > MP2),
        black_crows=(O3 - C3 > AB) & (O2 - C2 > AB) & (o - c > AB) & (MP2 < MP3) & (MP1 < MP2))


def wizard_book(D, B, L, S, coin, ea, tf, thr_open=40, thr_close=20):
    """CExpert + 单个 filter（权重 1）：Direction = L − S。≥ThresholdOpen 开多（≤−ThresholdOpen 开空），
    持多时 −Direction ≥ ThresholdClose 平多（随后同一价位按开仓条件反手）。每根新 K 线判断一次，无止损止盈。"""
    dirn = L - S
    ent = np.where(dirn >= thr_open, 1, np.where(-dirn >= thr_open, -1, 0)); ent[:60] = 0
    exl = -dirn >= thr_close; exs = dirn >= thr_close
    return run_book2(D, B, ent, exl, exs, lambda j, d, e: (0.0, 0.0, 0.0), 0, coin, ea, tf)


# ======================================================================
# 各 EA
# ======================================================================
def X8160(D, c):
    """Volatility Quality EA（mt4 8160，H1）：VQ 上箭头（DIR 由 −1 翻 +1）→ 平空开多；下箭头 → 平多开空。止损 60 点，无止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; v = ind_vq(B, P)
    up = np.isfinite(v["UpArrow"]); dn = np.isfinite(v["DnArrow"])
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:30] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 60, 0, 0), 0, c, "mt4_8160_VQ_EA", "H1")


def X8273(D, c):
    """Trix EA（mt4 8273，H1）：TRIX(13,8) 上箭头 → 平空开多；下箭头 → 平多开空。止损 50 点，无止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; t = ind_trix(B)
    up = np.isfinite(t["up_arrow"]); dn = np.isfinite(t["dn_arrow"])
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:60] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 50, 0, 0), 0, c, "mt4_8273_Trix_EA", "H1")


def X1554(D, c):
    """madelta_ea（mt5 1554，H1）：px 滞回状态 trade=+1/−1，一直在场：状态翻转就反手。无止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; g = ind_madelta(B, P)
    tr = np.where(g["ac"] == 1, 1, np.where(g["ac"] == 2, -1, 0)); tr[:60] = 0
    ent = tr.copy()
    ex = np.where(tr == -1, 1, np.where(tr == 1, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_1554_madelta", "H1")


def X114(D, c):
    """Heiken Ashi based EA（mt5 114，H1）：连续 3 根 HA 阳线且 HA 开盘价加速上升 → 平空、开多；止损 = 4 根前 HA 开盘价，
    要求开盘价离止损 ≥ 30 点。空头对称。无止盈，反向信号平仓。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ha = ind_heiken_ashi(B)
    hO, hC = ha["open"], ha["close"]
    a, b, cc, s = hO, sh(hO), sh(hO, 2), sh(hO, 3)
    e, f, g = hC, sh(hC), sh(hC, 2)
    w, x, y = a - b, b - cc, cc - s
    Dl = (e > a) & (f > b) & (g > cc) & (0 < y) & (y < x) & (x < w)
    Ds = (e < a) & (f < b) & (g < cc) & (0 > y) & (y > x) & (x > w)
    sig = np.where(Dl, 1, np.where(Ds, -1, 0)); sig[:20] = 0
    ST = s

    def st(j, d, e0):
        r = e0 - ST[j]
        if r * d < 0 or abs(r) < 30 * P[j]: return np.nan, 0.0, 0.0
        return ST[j], 0.0, 0.0
    ex = np.where(sig == -1, 1, np.where(sig == 1, -1, 0))
    return run_book(D, B, sig, ex, st, 0, c, "mt5_114_HA_kea", "H1")


def X250(D, c):
    """ThreeEMA 向导 EA（mt5 250，H1）：EMA5>EMA12>EMA24 → 开多（空仓时每根都可进）；EMA5<EMA12<EMA24 → 平多并开空。
    止损 400 点、止盈 900 点（m_adjusted_point，4 位点）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    f, m, s = ema(B["c"], 5), ema(B["c"], 12), ema(B["c"], 24)
    lg = (f > m) & (m > s); st_ = (f < m) & (m < s)
    ent = np.where(lg, 1, np.where(st_, -1, 0)); ent[:30] = 0
    ex = np.where(st_, 1, np.where(lg, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 400, 900, 0), 0, c, "mt5_250_ThreeEMA", "H1")


def X8323(D, c):
    """RAVI+AO（mt4 8323，H1）：AC[j]>AC[j−1]>0 且 RAVI(12,72)[j]>RAVI[j−1] 且 RAVI[j]>0.3 → 买；对称卖。止损止盈各 50 点。
    一次一单；持仓中错过的新 K 线判断在出场后补做（同一根内用上一根已收盘的信号进场）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ac = ac_ind(B); q = ind_ravi(B, 12, 72)["ravi"]
    buy = (ac > sh(ac)) & (sh(ac) > 0) & (q > sh(q)) & (q > 0.3)
    sell = (ac < sh(ac)) & (sh(ac) < 0) & (q < sh(q)) & (q < -0.3)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:80] = 0
    z = np.zeros(len(ent), bool)
    return run_book2(D, B, ent, z, z, stopsP(P, 50, 50, 0), 0, c, "mt4_8323_RAVI_AO", "H1", reent=True)


def X305(D, c):
    """向导 看涨/看跌吞没 + Stochastic(47,9,13) 信号线（mt5 305，H1，K 线形态均线周期 5）。"""
    B = bars(D, H); pt = cp_patterns(B, 5); _, sg = stoch(B, 47, 9, 13)
    L = np.where(pt["bull_engulf"] & (sg < 30), 80, 0)
    L = np.where(((sg > 20) & (sh(sg) < 20)) | ((sg > 80) & (sh(sg) < 80)), 40, L)
    S = np.where(pt["bear_engulf"] & (sg > 70), 80, 0)
    S = np.where(((sg < 80) & (sh(sg) > 80)) | ((sg < 20) & (sh(sg) > 20)), 40, S)
    return wizard_book(D, B, L, S, c, "mt5_305_BE_Stoch", "H1")


@njit(cache=False)
def _dtrsi_core(R, C, RF):
    """DT-RSI-EXP1 信号（逐根 M15，照源码：BufferRSIUP/DW 是全局数组、从不清零 → 旧值残留）。
    R：M15 RSI(47)，C：M15 收盘，RF：每根 M15 收盘时可用的 H4 RFTL（shift1）。返回 buy、sell 布尔数组（第 j 根收盘判断）。"""
    n = len(R); UP = np.zeros(500); DW = np.zeros(500)
    buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_)
    for j in range(505, n):
        for i in range(500):
            r1 = R[j - i]; r2 = R[j - i - 1]; r3 = R[j - i - 2]
            if i + 2 < 500:
                if r1 < r2 and r2 >= r3: UP[i + 2] = r2
                if r1 > r2 and r2 <= r3: DW[i + 2] = r2
        k = 0; vol1 = 0.0; vol2 = 0.0; pos1 = 0; pos2 = 0
        for i in range(500):
            if UP[i] > 40 and k == 0:
                vol1 = UP[i]; pos1 = i; k += 1
            if UP[i] > 60 and UP[i] > vol1 and k != 0:
                vol2 = UP[i]; pos2 = i; k += 1
            if k > 1: break
        for i in range(pos2):
            if DW[i] != 0 and DW[i] < 40:
                vol1 = 0.0; vol2 = 0.0
        k = 0; vol3 = 0.0; vol4 = 0.0; pos3 = 0; pos4 = 0
        for i in range(500):
            if DW[i] < 60 and DW[i] != 0 and k == 0:
                vol3 = DW[i]; pos3 = i; k += 1
            if DW[i] != 0 and DW[i] < 40 and DW[i] < vol3 and k != 0:
                vol4 = DW[i]; pos4 = i; k += 1
            if k > 1: break
        for i in range(pos4):
            if UP[i] != 0 and UP[i] > 60:
                vol3 = 0.0; vol4 = 0.0
        rsi0 = R[j]; rsi1 = R[j]; rsi2 = R[j - 1]; rf = RF[j]
        if not (np.isfinite(rsi1) and np.isfinite(rsi2) and np.isfinite(rf)): continue
        volDW = 0.0; volDW1 = 0.0; volUP = 0.0; volUP1 = 0.0
        if vol3 != 0 and vol4 != 0 and pos4 != pos3:
            volDW = vol3 + (pos3 * (vol3 - vol4) / (pos4 - pos3))
            volDW1 = vol3 + ((pos3 - 1) * (vol3 - vol4) / (pos4 - pos3))
        if volDW != 0 and rsi1 < volDW and rsi2 > volDW1 and rf > C[j] and rsi2 > 50 and rsi0 > 47 and pos2 > pos4:
            sell[j] = True
        if vol1 != 0 and vol2 != 0 and pos2 != pos1:
            volUP = vol1 + (pos1 * (vol1 - vol2) / (pos2 - pos1))
            volUP1 = vol1 + ((pos1 - 1) * (vol1 - vol2) / (pos2 - pos1))
        if volUP != 0 and rsi1 > volUP and rsi2 < volUP1 and rf < C[j] and rsi2 < 50 and rsi0 < 55 and pos4 > pos2:
            buy[j] = True
    return buy, sell


def X7670(D, c):
    """DT-RSI-EXP1（mt4 7670，M15）：RSI(47) 顶/底连趋势线，RSI 突破趋势线 + H4 RFTL 方向过滤 → 进场；
    多单 RSI>70 平、空单 RSI<30 平；止损 26 止盈 76 点。多空两本账（可同时各持一单）。"""
    B = bars(D, 15 * MIN); B4 = bars(D, 4 * H); P = atr(B, 14) / PTS["M15"]
    R = rsi(B["c"], 47)
    rf4 = SM.rftl(B4["c"])
    idx = last_closed(B4["t"], B["t"] + 15 * MIN)
    RF = np.where(idx >= 0, rf4[np.clip(idx, 0, None)], np.nan)
    buy, sell = _dtrsi_core(np.nan_to_num(R, nan=50.0), B["c"].astype(float), RF)
    exl = R > 70; exs = R < 30
    z = np.zeros(len(R), bool)
    out = run_book2(D, B, np.where(buy, 1, 0), exl, z, stopsP(P, 26, 76, 0), 0, c, "mt4_7670_DT_RSI", "M15", reent=True)
    out += run_book2(D, B, np.where(sell, -1, 0), z, exs, stopsP(P, 26, 76, 0), 0, c, "mt4_7670_DT_RSI", "M15", reent=True)
    return out


def X313(D, c):
    """向导 看涨/看跌孕线 + RSI(37)（mt5 313，H1，K 线形态均线周期 7）。"""
    B = bars(D, H); pt = cp_patterns(B, 7); r = rsi(B["c"], 37)
    L = np.where(pt["bull_harami"] & (r < 40), 80, 0)
    L = np.where(((r > 30) & (sh(r) < 30)) | ((r > 70) & (sh(r) < 70)), 40, L)
    S = np.where(pt["bear_harami"] & (r > 60), 80, 0)
    S = np.where(((r < 70) & (sh(r) > 70)) | ((r < 30) & (sh(r) > 30)), 40, S)
    return wizard_book(D, B, L, S, c, "mt5_313_BH_RSI", "H1")


def X286(D, c):
    """向导 三白兵/三乌鸦 + CCI(37)（mt5 286，H1，K 线形态均线周期 13）。"""
    B = bars(D, H); pt = cp_patterns(B, 13); q = cci_x(B["c"].astype(float), 37)
    L = np.where(pt["white_soldiers"] & (q < -50), 80, 0)
    L = np.where(((q > -80) & (sh(q) < -80)) | ((q < 80) & (sh(q) > 80)), 40, L)
    S = np.where(pt["black_crows"] & (q > 50), 80, 0)
    S = np.where(((q < 80) & (sh(q) > 80)) | ((q < -80) & (sh(q) > -80)), 40, S)
    return wizard_book(D, B, L, S, c, "mt5_286_BC_WS_CCI", "H1")


def X992(D, c):
    """EA_CCIT3（mt5 992，H1）：CCIT3_Simple(285,60,0.618) 由 ≤0 变 >0 → 开多；由 ≥0 变 <0 → 开空；仅空仓时开。
    止盈 1750 个 5 位点 = 175 点，无止损，不反手（Trade_overturn=false）→ 只靠止盈或 30 天上限出场。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mc = ind_ccit3_simple(B)["MCCI"]
    p = sh(mc)
    ent = np.where((p <= 0) & (mc > 0), 1, np.where((p >= 0) & (mc < 0), -1, 0)); ent[:300] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 0, 175, 0), 0, c, "mt5_992_EA_CCIT3", "H1")


def X1805(D, c):
    """IREA（mt5 1805，H1）：刚收盘那根 |收−开| 超过 1.618×近 3 根均值、且在 30~200 点之间，而前一根不满足 →
    逆向开仓（阴线买、阳线卖）。止损 100 点、止盈 25 点（5 位点 ÷10）。空仓才判断，持仓时错过的新 K 线出场后补判。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ir = ind_inverse_reaction(B)
    ch = np.abs(ir["PriceChanges"]); sg = (ch > ir["UpperLevel"]) & (ch < 200 * P) & (ch > 30 * P)
    sig = sg & ~np.r_[False, sg[:-1]]
    ent = np.where(sig, np.where(ir["PriceChanges"] < 0, 1, -1), 0); ent[:20] = 0
    z = np.zeros(len(ent), bool)
    return run_book2(D, B, ent, z, z, stopsP(P, 100, 25, 0), 0, c, "mt5_1805_IREA", "H1", reent=True)


def X15239(D, c):
    """Exp_SuperTrend（mt5 15239，H1）：SignUp 买点 → 开多（并平空）；SignDown 卖点 → 开空（并平多）；
    另外 TrendUp 非 0 → 平空，TrendDown 非 0 → 平多。止损 1000 止盈 2000 个 5 位点 = 100/200 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; st = ind_supertrend(B)
    up = st["SignUp"] != 0; dn = st["SignDown"] != 0
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:60] = 0
    exl = dn | (st["TrendDown"] != 0); exs = up | (st["TrendUp"] != 0)
    return run_book2(D, B, ent, exl, exs, stopsP(P, 100, 200, 0), 0, c, "mt5_15239_Exp_SuperTrend", "H1")


def X18440(D, c):
    """Crossing of two iMA（mt5 18440，H1）：SMMA5 上穿 SMMA8（且 SMMA13 < SMMA5）→ 买；下穿（且 SMMA13 > SMMA5）→ 卖；
    交叉晚一根的补进场（不看过滤线，3 根内无进场记录时）。每个信号单独开（可多单）。止损 50 止盈 50 点，
    移动 10 点、步长 4 点，从开仓起就移动（源码把浮盈条件注释掉了）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"].astype(float)
    F = ind_custom_ma(cl, 5, 2); S = ind_custom_ma(cl, 8, 2); T = ind_custom_ma(cl, 13, 2)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    out = []; ent_bars = []
    for j in range(20, nb - 1):
        if not (np.isfinite(F[j - 2]) and np.isfinite(S[j - 2]) and np.isfinite(T[j]) and np.isfinite(P[j])): continue
        d = 0
        if F[j] > S[j] and F[j - 1] < S[j - 1]:
            if not (T[j] >= F[j]): d = 1
        elif F[j] < S[j] and F[j - 1] > S[j - 1]:
            if not (T[j] <= F[j]): d = -1
        elif F[j] > S[j] and F[j - 2] < S[j - 2]:
            if not any(x in (j - 2, j - 1, j) for x in ent_bars[-3:]): d = 1
        elif F[j] < S[j - 2] and F[j - 1] > S[j - 2]:
            if not any(x in (j - 2, j - 1, j) for x in ent_bars[-3:]): d = -1
        if d == 0: continue
        s = first[j + 1]; e = o[s]; p = P[j]
        m, px, why = simt(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 50 * p, e + d * 50 * p, -1e300, 10 * p, 4 * p)
        out.append(rec(D, "mt5_18440_Cross2iMA", c, "H1", s, m, d, e, px, why)); ent_bars.append(j + 1)   # 进场所在 K 线
    return out


FUNCS = [X8160, X8273, X1554, X114, X250, X8323, X305, X7670, X313, X286, X992, X1805, X15239, X18440]
