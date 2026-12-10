# -*- coding: utf-8 -*-
"""第 34 批（第二阶段：带自定义指标）：list_34.json 里能翻成规则的 EA。
规则见 rules_34.md，全部 25 个的去留见 triage_34.json。
每个自定义指标翻成一个 ind_* 函数（输入 K 线 dict / 数组，输出缓冲区数组），EA 函数调用它。
Exp_ 系列（Kositsin）按 TRADEALGO.md 的统一约定：净额单仓、先平后开、SL 1000 / TP 2000 points（5 位报价 → 100 / 200 点）。"""
from smooth import *            # Kositsin SmoothAlgorithms 的翻译（本批用到 SMA/JJMA/LWMA）
import smooth as SM
from eng import *               # 放在后面：sma/ema/smma/lwma 等用 eng 的 MT4/MT5 口径
import numpy as np
import pandas as pd
from numba import njit

DBLMAX = np.finfo(np.float64).max


# ======================================================================
# 小工具
# ======================================================================
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def no_stops(j, d, e): return 0.0, 0.0, 0.0


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], np.zeros(1, dtype=np.asarray(cond).dtype)]


def nz(x): return np.nan_to_num(np.asarray(x, float), nan=0.0)


def srv_hm(t):
    """服务器时间（UTC+2）一天里的分钟数。"""
    return ((np.asarray(t) + SRV) // MIN) % 1440


def ffill_state(st):
    """st 里 0 表示「这根没有新状态」，向前填充最近一次的非 0 状态。"""
    s = pd.Series(np.where(st != 0, st, np.nan)).ffill().fillna(0).to_numpy()
    return s.astype(int)


def p_from_h1(D, B):
    """H6/H8 这种 PTS 表里没有的周期：1 点 = H1 ATR14 ÷ 12，取第 j 根大 K 线最后一根 H1。"""
    Bh = bars(D, H); P1 = atr(Bh, 14) / PTS["H1"]
    last_min = np.r_[B["first"][1:] - 1, len(D["o"]) - 1]
    k = np.searchsorted(Bh["first"], last_min, "right") - 1
    return P1[k]


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, force=None, simf=None):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立布尔数组（第 j 根收盘出、第 j+1 根开盘平）。
    force：1 分钟下标的有序数组，到这些分钟（开盘价）强制平仓（交易时段结束）。
    simf(s, cap, d, e, sl, tp, trl) → (分钟, 价, 原因)：自定义逐分钟出场模拟；None 用 eng.sim。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if force is not None and len(force):
            q = np.searchsorted(force, s)
            if q < len(force): cap = min(cap, int(force[q]))
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        if simf is None:
            m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        else:
            m, px, why = simf(s, cap, d, o[s], sl, tp, trl)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def exp_book(D, B, buy_state, sell_state, buy_open, sell_open, P, c, ea, tf, warm, slp=100, tpp=200, force=None):
    """Kositsin Exp_ 模板：买状态 → 平空，且（开多条件）开多；卖状态 → 平多，且（开空条件）开空。
    净额单仓、先平后开；SL/TP = 1000/2000 points → 100/200 点（P 为 1 点的价格）。"""
    bs = np.asarray(buy_state, bool); ss = np.asarray(sell_state, bool)
    bo = np.asarray(buy_open, bool) & bs; so = np.asarray(sell_open, bool) & ss
    ent = np.where(bo, 1, np.where(so, -1, 0)); ent[:warm] = 0
    return run_book2(D, B, ent, ss, bs, stopsP(P, slp, tpp, 0), 0, c, ea, tf, force=force)


@njit(cache=False)
def simt(o, h, l, s, cap, d, e, sl, tp, act, trail, step):
    """MT5 式移动止损（逐分钟）：浮盈 > act 且 止损比 价−(trail+step) 更差 → 止损 = 价−trail（空单对称，空单无止损也移）。"""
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


@njit(cache=False)
def sim_be_trail(o, h, l, s, cap, d, e, sl, tp, be, trail, step):
    """EA Trix 的 TrailingPositions（逐分钟、每次只改一次）：
    多单：浮盈 > be 且 止损 < 开仓价 → 止损 = 开仓价；否则 浮盈 > trail 且 止损 < 价−(trail+step) → 止损 = 价−trail。
    空单：浮盈 > be 且 止损 > 开仓价 → 止损 = 当前价（源码写的是 PriceCurrent，按触发价 e−be）；否则对称移动。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            px = h[m]
            if be > 0 and px - e > be and sl - e < 0:
                sl = e
            elif trail > 0 and px - e > trail and sl < px - (trail + step):
                sl = px - trail
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            px = l[m]
            if be > 0 and e - px > be and e - sl < 0:
                sl = e - be
            elif trail > 0 and e - px > trail and (sl > px + (trail + step) or sl == 0):
                sl = px + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


@njit(cache=False)
def sim_bar_trail(o, h, l, s, cap, d, e, sl, tp, act, trail, step, upd):
    """ExFractals：止损止盈是服务器端（逐分钟检查），移动止损只在 upd[m]=1 的分钟（新 K 线第一笔，价=开盘价）更新。"""
    for m in range(s, cap):
        if upd[m] and m > s:
            px = o[m]
            if d > 0:
                if px - e > act and sl < px - act: sl = px - trail
            else:
                if e - px > act and (sl > px + act or sl == 0): sl = px + trail
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def ema_from(x, n, begin=0):
    """MT5 MovingAverages.mqh ExponentialMAOnBuffer(begin)：buffer[begin]=price[begin]，之后 EMA 递推，之前为 0。"""
    x = np.asarray(x, float); y = np.zeros(len(x)); a = 2.0 / (n + 1)
    if begin >= len(x): return y
    y[begin] = x[begin]
    yy = pd.Series(x[begin:]).ewm(alpha=a, adjust=False).mean().to_numpy()
    y[begin:] = yy
    return y


def mql_round(x): return np.floor(np.asarray(x, float) + 0.5)


# ======================================================================
# 指标
# ======================================================================
def ind_total_power(B, PowerPeriod=10, LookbackPeriod=45, literal_uint=True):
    """TotalPowerIndicatorX（18314）：数最近 LookbackPeriod 根里 BullsPower>0 / BearsPower<0 的根数，
    Bulls = clamp(((bulls*100/LB)−50)*2)。源码 LookbackPeriod 是 uint：bulls*100/LB 是无符号整除，
    百分比 <50 时减 50 回绕成极大数，MathMin(100,·)=100（literal_uint=True 照字面）。"""
    bp = bulls(B, PowerPeriod) > 0; br = bears(B, PowerPeriod) < 0
    nb = pd.Series(bp.astype(float)).rolling(LookbackPeriod).sum().to_numpy()
    nr = pd.Series(br.astype(float)).rolling(LookbackPeriod).sum().to_numpy()
    def conv(cnt):
        pct = np.floor(cnt * 100 / LookbackPeriod)
        v = np.clip((pct - 50) * 2, 0, 100)
        if literal_uint: v = np.where(pct < 50, 100.0, v)
        return v
    Bu = conv(nb); Be = conv(nr)
    bad = np.isnan(nb) | np.isnan(nr); Bu[bad] = np.nan; Be[bad] = np.nan
    return Bu, Be


def ind_finetuning_macandle(B, FTMA=10, gap_always=True):
    """FineTuningMACandle（22881）：默认 rank=2、shift=1 → 所有权重 PM[h]=1 → 等权 10 根（=SMA10）的 O/H/L/C。
    源码 |open−close| <= Gap 直接拿价格和 10 比（漏乘 _Point），外汇上恒成立 → 蜡烛开盘 = 上一根平滑收盘（gap_always=True）。
    颜色：开 < 收 → 2，开 > 收 → 0，相等 → 1。"""
    Cs = pd.Series(B["c"]).rolling(FTMA).mean().to_numpy()
    Os = pd.Series(B["o"]).rolling(FTMA).mean().to_numpy()
    if gap_always: Op = sh(Cs, 1)
    else: Op = np.where(np.abs(B["o"] - B["c"]) <= 10, sh(Cs, 1), Os)
    col = np.where(Op < Cs, 2, np.where(Op > Cs, 0, 1)).astype(float)
    col[:FTMA + 1] = np.nan
    return col


@njit(cache=False)
def _ozy_k(h, l, c, hma, lma, L):
    n = len(c); col = np.full(n, np.nan)
    trend1 = 0; nexttrend0 = 0; maxl0 = 0.0; minh0 = 9999999.0
    start = L + 1
    for i in range(start, n):
        hh = h[i]; ll = l[i]
        for k in range(1, L):
            if h[i - k] > hh: hh = h[i - k]
            if l[i - k] < ll: ll = l[i - k]
        trend0 = trend1
        if nexttrend0 == 1:
            maxl0 = max(ll, maxl0)
            if hma[i] < maxl0 and c[i] < l[i - 1]:
                trend0 = 1; nexttrend0 = 0; minh0 = hh
        if nexttrend0 == 0:
            minh0 = min(hh, minh0)
            if lma[i] > minh0 and c[i] > h[i - 1]:
                trend0 = 0; nexttrend0 = 1; maxl0 = ll
        col[i] = 1.0 if trend0 == 0 else 0.0
        trend1 = trend0
    return col


def ind_ozymandias(B, Length=2):
    """Ozymandias（12543）：颜色 1 = 上升（trend0==0），0 = 下降。MA 方法 SMA(Length) 的高/低价。"""
    hma = nz(sma(B["h"], Length)); lma = nz(sma(B["l"], Length))
    return _ozy_k(B["h"], B["l"], B["c"], hma, lma, Length)


@njit(cache=False)
def _amka_k(price, n, fast, slow, G, dK, eps):
    N = len(price); ama = np.zeros(N); bulls_ = np.zeros(N); bears_ = np.zeros(N)
    slowSC = 2.0 / (slow + 1); fastSC = 2.0 / (fast + 1); dSC = fastSC - slowSC
    first = n + 2
    if N <= 2 * n + 7: return ama, bulls_, bears_
    A = price[first - 1]
    for bar in range(first, N):
        noise = eps
        for k in range(n):
            noise += abs(price[bar - k] - price[bar - k - 1])
        sig = abs(price[bar] - price[bar - n])
        ER = sig / noise
        SSC = ER * dSC + slowSC
        A = A + (SSC ** G) * (price[bar] - A)
        ama[bar] = A
    d = np.zeros(n)
    for bar in range(2 * n + 6, N):
        for k in range(n): d[k] = ama[bar - k] - ama[bar - k - 1]
        m = 0.0
        for k in range(n): m += d[k]
        m /= n
        s = 0.0
        for k in range(n): s += (d[k] - m) ** 2
        sd = (s / n) ** 0.5
        F = dK * sd
        if d[0] < -F: bears_[bar] = ama[bar]
        if d[0] > F: bulls_[bar] = ama[bar]
    return ama, bulls_, bears_


def ind_amka(B, ama_period=9, fast=2, slow=30, G=2.0, dK=1.0):
    """AMkA（1064）：Kaufman AMA（平滑常数 SSC^G），dAMA 超过 dK×最近 n 个 dAMA 的标准差 → 多头点 / 空头点。
    源码 noise 初值 Point/10000、NormalizeDouble(_Digits+2) 取整，这里用价格×1e−12 代替、不取整。"""
    c = B["c"].astype(float)
    return _amka_k(c, ama_period, fast, slow, G, dK, float(np.nanmean(c)) * 1e-12)


@njit(cache=False)
def _adxdmi_k(h, l, c, N, S):
    n = len(c); up = np.full(n, np.nan); dn = np.full(n, np.nan)
    PREP = 0.0; PREN = 0.0; PRETR = 0.0; PREADX = 0.0
    for bar in range(2, n):
        xx = 0.0
        if h[bar] > h[bar - 1] and (h[bar] - h[bar - 1]) > (l[bar - 1] - l[bar]): xx = h[bar] - h[bar - 1]
        PD = ((N - 1.0) * PREP + xx) / N
        xx = 0.0
        if l[bar] < l[bar - 1] and (l[bar - 1] - l[bar]) > (h[bar] - h[bar - 1]): xx = l[bar - 1] - l[bar]
        ND = ((N - 1.0) * PREN + xx) / N
        ph = max(h[bar], c[bar - 1]); pl = min(l[bar], c[bar - 1])
        tr_ = max(abs(ph - pl), abs(ph - c[bar - 1]), abs(c[bar - 1] - pl))
        tr_ = ((N - 1.0) * PRETR + tr_) / N
        if tr_ > 0:
            up[bar] = 100000 * PD / tr_; dn[bar] = 100000 * ND / tr_
        PREP = PD; PREN = ND; PRETR = tr_
    return up, dn


def ind_adxdmi(B, DMIPeriod=14, Smooth=10):
    """ADXDMI（15947）：Wilder 式递推的 +DM/−DM 除以递推 TR（×100000）；ADX 部分 EA 不用。"""
    return _adxdmi_k(B["h"], B["l"], B["c"], float(DMIPeriod), float(Smooth))


def ind_ewo(B):
    """Elliott_Wave_Oscillator（15262）：SMA5(中价) − JJMA35(中价, 相位 15)，两条都 begin=0（XMASeries(0,…)）。"""
    md = (B["h"] + B["l"]) / 2.0
    return SM.xma(0, md, 5, 15, begin=0) - SM.xma(4, md, 35, 15, begin=0)


def ind_pfe(B, PfePeriod=5, XLength=5, XPhase=100):
    """PFE（16037）：pfe = (P − P[−5]) / (_Point + Σ|ΔP|)，再 JJMA(5, 相位 100)，begin = PfePeriod+1。"""
    p = B["c"].astype(float); n = len(p); b = PfePeriod + 1
    dp = np.abs(np.diff(p, prepend=np.nan))
    noise = pd.Series(dp).rolling(PfePeriod).sum().to_numpy() + np.nanmean(p) * 1e-8
    pfe = (p - sh(p, PfePeriod)) / noise
    pfe = np.where(np.arange(n) < b, 0.0, nz(pfe))
    return SM.xma(4, pfe, XLength, XPhase, begin=b)


@njit(cache=False)
def _supertrend_k(cci, o, h, l, c, shift, start):
    n = len(c); TU = np.zeros(n); TD = np.zeros(n); SU = np.zeros(n); SD = np.zeros(n)
    for i in range(start, n):
        SU[i] = 0.0; SD[i] = 0.0; SU[i - 1] = 0.0; SD[i - 1] = 0.0
        now = cci[i] + 70.0; prev = cci[i - 1] + 70.0
        if now >= 0 and prev < 0: TU[i - 1] = TD[i - 1]
        if now <= 0 and prev > 0: TD[i - 1] = TU[i - 1]
        if now > 0:
            TD[i] = 0.0; TU[i] = l[i] - shift[i]
            if c[i] < o[i] and TD[i - 1] != TU[i - 1]: TU[i] = TU[i - 1]
            if TU[i] < TU[i - 1] and TD[i - 1] != TU[i - 1]: TU[i] = TU[i - 1]
            if h[i] < h[i - 1] and TD[i - 1] != TU[i - 1]: TU[i] = TU[i - 1]
        if now < 0:
            TU[i] = 0.0; TD[i] = h[i] + shift[i]
            if c[i] > o[i] and TU[i - 1] != TD[i - 1]: TD[i] = TD[i - 1]
            if TD[i] > TD[i - 1] and TD[i - 1] != TU[i - 1]: TD[i] = TD[i - 1]
            if l[i] > l[i - 1] and TU[i - 1] != TD[i - 1]: TD[i] = TD[i - 1]
        if TD[i - 1] != 0.0 and TU[i] != 0.0: SU[i - 1] = TD[i - 1]
        if TU[i - 1] != 0.0 and TD[i] != 0.0: SD[i - 1] = TU[i - 1]
    return TU, TD, SU, SD


def ind_super_trend(B, P, CCIPeriod=14):
    """Super_Trend（14269）：CCI(14, 典型价)+70 穿 0（即 CCI 穿 −70）定上/下趋势线；处理第 i 根时会改写第 i−1 根的
    TrendUp/TrendDown 和信号缓冲（SignUp[i−1] / SignDown[i−1]），按全历史一次算（已收盘 K 线的最终值）。UpDownShift = 20 points = 2 点。"""
    cc = nz(cci(B, CCIPeriod)); sft = 2.0 * nz(P)
    return _supertrend_k(cc, B["o"], B["h"], B["l"], B["c"], sft, CCIPeriod + 1)


@njit(cache=False)
def _frasma_k(p, e_period, normal_speed, maxsize):
    n = len(p); out = np.full(n, np.nan); cs = np.zeros(n + 1)
    for i in range(n): cs[i + 1] = cs[i] + p[i]
    g = e_period - 1; LOG_2 = np.log(2.0)
    for i in range(n):
        pmax = 0.0; pmin = 99999999.0
        for k in range(e_period):
            v = p[i - k] if i - k >= 0 else 0.0
            if v > pmax: pmax = v
            if v < pmin: pmin = v
        rng = pmax - pmin; length = 0.0; prior = 0.0
        for k in range(g + 1):
            if rng > 0.0:
                v = p[i - k] if i - k >= 0 else 0.0
                diff = (v - pmin) / rng
                if k > 0: length += np.sqrt((diff - prior) ** 2 + 1.0 / (e_period ** 2))
                prior = diff
        if length > 0.0: fdi = 1.0 + (np.log(length) + LOG_2) / np.log(2 * g)
        else: fdi = 0.0
        res = 2 - fdi
        if res == 0: res = 2.0
        alpha = (1.0 / res) / 2.0
        x = normal_speed * alpha
        r = np.floor(abs(x) + 0.5) * (1.0 if x >= 0 else -1.0)
        speed = int(min(max(r, 1.0), maxsize))
        a = i - speed + 1
        s = cs[i + 1] - cs[max(a, 0)]          # 更早的环形数组格子是 0（ArrayInitialize）
        out[i] = s / speed
    return out


def ind_frasma(B, e_period=30, normal_speed=20):
    """FRASMAv2（15817）：分形维数 FDI（最近 30 根）→ speed = round(20 × 1/(2(2−FDI)))（夹到 [1,10000]）→ 最近 speed 根收盘均值。
    颜色：上升 0，下降 2，持平 1。"""
    v = _frasma_k(B["c"].astype(float), e_period, float(normal_speed), 10000)
    pv = sh(v, 1)
    col = np.where(pv < v, 0, np.where(pv > v, 2, 1)).astype(float); col[:e_period + 2] = np.nan
    return v, col


@njit(cache=False)
def _xo_k(p, R, start):
    n = len(p); buy = np.zeros(n); sell = np.zeros(n)
    Hi = p[start - 1]; Lo = Hi; kr = 0; no = 0; trend_ = 0
    for i in range(start, n):
        r = R[i]
        if p[i] > Hi + r:
            Hi = p[i]; Lo = Hi - r; kr += 1; no = 0
        elif p[i] < Lo - r:
            Lo = p[i]; Hi = Lo + r; no += 1; kr = 0
        tr_ = trend_
        if kr > 0: tr_ = 1
        if no > 0: tr_ = -1
        if trend_ < 0 and tr_ > 0: buy[i] = 1.0
        if trend_ > 0 and tr_ < 0: sell[i] = 1.0
        trend_ = tr_
    return buy, sell


def ind_xosignal(B, P, Range=10):
    """XOSignal（17684）：点数图式翻转，箱 Range=10 points = 1 点（按信号那根的 ATR 点值）。
    收盘 > Hi+R → 新高（kr++），< Lo−R → 新低（no++）；趋势由空翻多 → 买箭头，由多翻空 → 卖箭头。"""
    R = Range / 10.0 * nz(P)
    return _xo_k(B["c"].astype(float), R, 30)


def ind_fast2(B):
    """Fast2（13620）：hist = (C−O) + (C1−O1)/√2 + (C2−O2)/√3（/_Point 不影响交叉）；LWMA3、LWMA9（begin=2）。"""
    d = B["c"] - B["o"]
    hist = d + sh(d, 1) / np.sqrt(2) + sh(d, 2) / np.sqrt(3); hist[:2] = 0.0
    return SM.xma(3, hist, 3, 15, begin=2), SM.xma(3, hist, 9, 15, begin=2)


@njit(cache=False)
def _kolier_k(h, l, c, atr_, mult, start):
    n = len(c); Up = np.zeros(n); Dn = np.zeros(n)
    phase = 0
    for i in range(start, n):
        med = (h[i] + l[i]) / 2; a = atr_[i] * mult
        bu = med + a; bl = med - a
        Up[i] = 0.0; Dn[i] = 0.0
        if phase == 0:
            Up[i] = med; Dn[i] = med
        if phase != 1 and c[i] > Dn[i - 1] and Dn[i - 1] != 0.0:
            phase = 1; Up[i] = bl; Up[i - 1] = Dn[i - 1]
        if phase != -1 and c[i] < Up[i - 1] and Up[i - 1] != 0.0:
            phase = -1; Dn[i] = bu; Dn[i - 1] = Up[i - 1]
        if phase == 1:
            if bl > Up[i - 1]: Up[i] = bl
            else: Up[i] = Up[i - 1]
        if phase == -1:
            if bu < Dn[i - 1]: Dn[i] = bu
            else: Dn[i] = Dn[i - 1]
    return Up, Dn


def ind_kolier(B, ATR_Period=10, ATR_Multiplier=3.0):
    """Kolier_SuperTrend（18160），TrendMode=NewWay：中价 ± 3×ATR10 的 SuperTrend；Up 缓冲（多头线）/Dn 缓冲（空头线），
    翻转那根把前一根的另一条线补成同值（处理第 i 根时改写第 i−1 根），按全历史一次算。"""
    a = nz(atr(B, ATR_Period))
    return _kolier_k(B["h"], B["l"], B["c"], a, ATR_Multiplier, ATR_Period + 3)


@njit(cache=False)
def _hans_k(day, mins, o, h, l, c, pe):
    n = len(c); col = np.full(n, 2.0)
    tday = -1; inper = True; hi0 = 0.0; lo0 = DBLMAX_; st0 = False; st1 = False
    for i in range(n):
        sd = day[i]; m = mins[i]
        if 240 <= m < 480:                       # 第 0 段 04:00–08:00（偏移后时间）
            if inper != False:
                inper = False
            if not st0:
                st0 = True; tday = sd
            hi0 = max(hi0, h[i]); lo0 = min(lo0, l[i])
        if 480 <= m < 720:                       # 第 1 段 08:00–12:00
            if inper != True:
                inper = True
            if not st1:
                st1 = True; tday = sd
        cl = 2.0
        if inper and tday == sd:
            up = hi0 + pe[i]; dn = lo0 - pe[i]
            if c[i] > up: cl = 0.0 if c[i] >= o[i] else 1.0
            if c[i] < dn: cl = 4.0 if c[i] <= o[i] else 3.0
        col[i] = cl
        if tday != -1 and tday != sd:
            tday = -1; inper = True; hi0 = 0.0; lo0 = DBLMAX_; st0 = False; st1 = False
    return col


DBLMAX_ = DBLMAX


def ind_hans(B, P, LocalTimeZone=0, DestTimeZone=4, PipsForEntry=100):
    """Hans_Indicator_Cloud_System（22477）在 M30 上：时间 = 服务器时间 + (Dest−Local) 小时；
    区间 = 偏移后 04:00–08:00 的最高/最低；之后到当天结束，收盘 > 高+100 points → 颜色 0/1（多），< 低−100 points → 4/3（空），否则 2。
    源码把 inperiod 声明成 bool：只有 0/1 两个值，第 2 段（08–12）的区间永远用不上，全天都用第 1 段区间，照字面。"""
    sh_t = B["t"] + SRV + (DestTimeZone - LocalTimeZone) * H
    day = (sh_t // DAY).astype(np.int64); mins = ((sh_t % DAY) // MIN).astype(np.int64)
    pe = PipsForEntry / 10.0 * nz(P)
    return _hans_k(day, mins, B["o"], B["h"], B["l"], B["c"], pe)


@njit(cache=False)
def _renko_k(c, o, S):
    """返回 upk[k]：第 k 根开盘那一刻（先用第 k−1 根最终收盘、再用第 k 根开盘价各喂一次）之后的 price_UP。"""
    n = len(c); upk = np.full(n, np.nan)
    s0 = S[0]
    r = np.floor(c[0] / s0 + 0.5) * s0
    UP = r; DN = r - s0
    upk[0] = UP
    for k in range(1, n):
        s = S[k - 1]
        for t in range(2):
            p = c[k - 1] if t == 0 else o[k]
            if p >= DN and p <= UP:
                pass
            elif p < DN:
                if p < DN - s / 2:
                    rr = np.floor(p / s + 0.5) * s
                    UP = rr + s; DN = rr
            else:
                if p > UP + s / 2:
                    rr = np.floor(p / s + 0.5) * s
                    DN = rr - s; UP = rr
        upk[k] = UP
    return upk


def ind_renko_level(B, P, InpSize=30):
    """Renko Level（20984）：价格网格 = InpSize 点；收盘跌破下沿半格以上 → 网格下移，涨破上沿半格以上 → 上移。
    指标只在新 K 线第一笔算（第 k−1 根按最终收盘、第 k 根按开盘价各算一次），EA 读 shift 0 的 UP。"""
    S = InpSize * nz(P); fv = S[np.argmax(S > 0)]; S = np.where(S > 0, S, fv)    # 预热期 ATR 还没有时用第一个有效值
    return _renko_k(B["c"].astype(float), B["o"].astype(float), S)


def ind_trix_arrows(B, PeriodEMA=14, SignalPeriod=8):
    """TRIX ARROWS（19067）：三重 EMA（ExponentialMAOnBuffer，begin 0 / n−1 / 2n−2）的变化率；
    信号线是周期 8 的同样算法。Up 箭头：信号线上穿 TRIX；Down 箭头：下穿。"""
    def trix(x, n):
        e1 = ema_from(x, n, 0); e2 = ema_from(e1, n, n - 1); e3 = ema_from(e2, n, 2 * n - 2)
        pe = sh(e3, 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            t = np.where(pe != 0, (e3 - pe) / pe, 0.0)
        t[:3 * (n - 1)] = np.nan
        return t
    x = B["c"].astype(float); T = trix(x, PeriodEMA); S = trix(x, SignalPeriod)
    with np.errstate(invalid="ignore"):
        up = (sh(S) < sh(T)) & (S > T); dn = (sh(S) > sh(T)) & (S < T)
    return up, dn


@njit(cache=False)
def _supres_k(h, l, c, period, overlook):
    """SupportResistance（61998）：非时间序列下标 i 用的是第 i−1 根的数据（源码 rates_total−i 的时间序列下标）。
    实盘/测试器里每根新 K 线会把上一根再算一遍（同样数据、静态变量连续更新两次），这里照做：每个 i 连算两次，取第二次。"""
    n = len(c); RB = np.full(n, np.nan); SB = np.full(n, np.nan)
    Support = False; Resistance = False; Savedmin = 0.0; Savedmax = 0.0
    for i in range(period + overlook, n):
        k = i - 1
        lo1 = l[k]; hi1 = h[k]
        for q in range(1, period):
            if l[k - q] < lo1: lo1 = l[k - q]
            if h[k - q] > hi1: hi1 = h[k - q]
        lo2 = lo1; hi2 = hi1
        for q in range(period, period + overlook):
            if k - q >= 0:
                if l[k - q] < lo2: lo2 = l[k - q]
                if h[k - q] > hi2: hi2 = h[k - q]
        sup = lo1 if lo1 == lo2 else 0.0
        res = hi1 if hi1 == hi2 else 0.0
        bup = (sup * 2 + hi1) / 3 < c[k]
        bbk = (lo1 + res * 2) / 3 > c[k]
        for rep in range(2):
            if sup != 0.0 and bup and ((not Support) or (sup > Savedmin and Savedmin != 0.0)):
                SB[i] = sup; Savedmin = sup; Support = True
            elif l[k] > Savedmin and Support:
                SB[i] = Savedmin
            else:
                SB[i] = np.nan; Support = False; Savedmin = 0.0
            if res != 0.0 and bbk and ((not Resistance) or (res < Savedmax and Savedmax != 0.0)):
                RB[i] = res; Savedmax = res; Resistance = True
            elif h[k] < Savedmax and Resistance:
                RB[i] = Savedmax
            else:
                RB[i] = np.nan; Resistance = False; Savedmax = 0.0
    return RB, SB


def ind_support_resistance(B, period=20, overlook=10):
    return _supres_k(B["h"], B["l"], B["c"], period, overlook)


@njit(cache=False)
def _zzf_proc(i, h, l, ZZ, FU, FD):
    """ZigZag on Fractals 处理第 i 根（非时间序列）。EMPTY 用 nan。"""
    if h[i] > h[i + 1] and h[i] > h[i + 2] and h[i] >= h[i - 1] and h[i] >= h[i - 2]:
        FU[i] = h[i]
        fb, pr, idx = _zzf_search(i, ZZ, FU, FD)
        if idx == -1: ZZ[i] = FU[i]
        if idx != -1:
            if fb == 1 and pr < FU[i]:
                ZZ[idx] = np.nan; ZZ[i] = FU[i]
            if fb == -1: ZZ[i] = FU[i]
    else:
        FU[i] = np.nan
    if l[i] < l[i + 1] and l[i] < l[i + 2] and l[i] <= l[i - 1] and l[i] <= l[i - 2]:
        FD[i] = l[i]
        fb, pr, idx = _zzf_search(i, ZZ, FU, FD)
        if idx == -1: ZZ[i] = FD[i]
        if idx != -1:
            if fb == -1 and pr > FD[i]:
                ZZ[idx] = np.nan; ZZ[i] = FD[i]
            if fb == 1: ZZ[i] = FD[i]
    else:
        FD[i] = np.nan
    if np.isnan(FU[i]) and np.isnan(FD[i]): ZZ[i] = np.nan


@njit(cache=False)
def _zzf_search(start, ZZ, FU, FD):
    for i in range(start, -1, -1):
        if not np.isnan(ZZ[i]):
            fb = 2; pr = 0.0
            if not np.isnan(FU[i]): fb = 1; pr = FU[i]
            if not np.isnan(FD[i]): fb = -1; pr = FD[i]
            if (not np.isnan(FU[i])) and (not np.isnan(FD[i])): return 0, pr, -1
            return fb, pr, i
    return 2, 0.0, -1


@njit(cache=False)
def _zzf_seen(h, l):
    """返回 seen[i]：第 i 根在它是 shift 3 的那一天（第一次被处理后）缓冲 0 的值（nan = EMPTY_VALUE）。
    处理顺序照增量计算：…, i−1, i−1, i, i, …（每根在相邻两次调用里各算一次）。"""
    n = len(h); ZZ = np.full(n, np.nan); FU = np.full(n, np.nan); FD = np.full(n, np.nan); seen = np.full(n, np.nan)
    for i in range(2, n - 2):
        _zzf_proc(i, h, l, ZZ, FU, FD)
        seen[i] = ZZ[i]
        _zzf_proc(i, h, l, ZZ, FU, FD)
    return seen


def ind_zigzag_on_fractals(B):
    return _zzf_seen(B["h"].astype(float), B["l"].astype(float))


def ind_exvol(B, ExPeriod=15):
    """exvol（21086，名字里有 vol 但只用价格）：最近 ExPeriod 根 (收−开) 的和 ÷ ExPeriod（单位 points，符号即可）。"""
    return pd.Series(B["c"] - B["o"]).rolling(ExPeriod).sum().to_numpy() / ExPeriod


def fractals_mt5(B):
    """MT5 iFractals：第 i 根高 > 后两根、≥ 前两根 → 上分形（第 i+2 根收盘后才确认）。返回在第 i 根位置的布尔数组。"""
    hh, ll = B["h"], B["l"]
    with np.errstate(invalid="ignore"):
        up = (hh > sh(hh, -1)) & (hh > sh(hh, -2)) & (hh >= sh(hh, 1)) & (hh >= sh(hh, 2))
        dn = (ll < sh(ll, -1)) & (ll < sh(ll, -2)) & (ll <= sh(ll, 1)) & (ll <= sh(ll, 2))
    return up, dn


def sh(x, k=1):
    """eng.sh 扩展：k<0 是往后看（只在已确认的分形里用，调用方负责错开）。"""
    x = np.asarray(x, float)
    if k > 0: return np.r_[np.full(k, np.nan), x[:-k]]
    if k < 0: return np.r_[x[-k:], np.full(-k, np.nan)]
    return x


@njit(cache=False)
def _serialma_fast(c):
    n = len(c); ma = np.full(n, np.nan); pt = np.zeros(n, np.bool_)
    anchor = 0; s = c[0]; ma[0] = c[0]
    for i in range(1, n):
        s += c[i]
        ma[i] = s / (i - anchor + 1)
        if (ma[i] - c[i]) * (ma[i - 1] - c[i - 1]) < 0:
            anchor = i; s = c[i]; ma[i] = c[i]; pt[i] = True
    return ma, pt


def ind_serialma(B):
    """SerialMA（20089）：从最近一次「收盘穿过均线」那根起算的累计均值；穿越那根（(MA−C) 与上一根异号）重置，MA=收盘，画点。"""
    return _serialma_fast(B["c"].astype(float))


def ind_zerolag_macd(B, fast=2, slow=34):
    """zerolag_macd（17114）：零滞后 EMA = 2·EMA − EMA(EMA)；MACD = 10×(快 − 慢)；
    缓冲 1 = MACD 上升时等于 MACD，否则 0（EA 把缓冲 1 当「信号线」用）。"""
    c = B["c"].astype(float)
    ef = ema(c, fast); es = ema(c, slow)
    m = 10 * ((2 * ef - ema(ef, fast)) - (2 * es - ema(es, slow)))
    up = np.where(m > sh(m, 1), m, 0.0); up[0] = 0.0
    return m, up


# ======================================================================
# 各 EA
# ======================================================================
def X18314(D, c):
    """Exp_TotalPowerIndicatorX（H4）：Bulls(缓冲0) 由 ≤ Bears 变成 > Bears → 开多（并平空）；反之开空。服务器 23:59 那一分钟强平。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    Bu, Be = ind_total_power(B, 10, 45, True)
    with np.errstate(invalid="ignore"):
        bs = Bu > Be; ss = Bu < Be
        bo = sh(Bu) <= sh(Be); so = sh(Bu) >= sh(Be)
    force = np.flatnonzero(srv_hm(D["t"]) == 1439)
    return exp_book(D, B, bs, ss, bo, so, P, c, "mt5_18314_TotalPowerX", "H4", 60, force=force)


def X22881(D, c):
    """Exp_FineTuningMACandle（H4）：颜色 2（上升）且上一根 <2 → 开多/平空；颜色 0 且上一根 >0 → 开空/平多。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    col = ind_finetuning_macandle(B, 10, True); pc = sh(col)
    with np.errstate(invalid="ignore"):
        return exp_book(D, B, col == 2, col == 0, pc < 2, pc > 0, P, c, "mt5_22881_FineTuningMACandle", "H4", 20)


def X12543(D, c):
    """Exp_Ozymandias（H4）：颜色 1（上升）且上一根为 0 → 开多/平空；颜色 0 且上一根为 1 → 开空/平多。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    col = ind_ozymandias(B, 2); pc = sh(col)
    return exp_book(D, B, col == 1, col == 0, pc == 0, pc == 1, P, c, "mt5_12543_Ozymandias", "H4", 10)


def X1064(D, c):
    """Exp_AMkA（H4）：本根有多头点 → 平空，且之前最近一个点是空头点 → 开多；空头点对称。
    本根无点：按之前最近一个点的方向平反向仓。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    _, bu, be = ind_amka(B)
    a = np.where(bu != 0, 1, np.where(be != 0, -1, 0))
    last = ffill_state(a); prevlast = np.r_[0, last[:-1]]
    bs = a == 1; ss = a == -1
    bo = prevlast < 0; so = prevlast > 0
    exl = last == -1; exs = last == 1
    ent = np.where(bs & bo, 1, np.where(ss & so, -1, 0)); ent[:40] = 0
    return run_book2(D, B, ent, exl, exs, stopsP(P, 100, 200, 0), 0, c, "mt5_1064_AMkA", "H4")


def X15262(D, c):
    """Exp_Elliott_Wave_Oscillator（H4）：EWO 斜率由降转升 → 开多（升就平空）；由升转降 → 开空。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    v = ind_ewo(B); v1 = sh(v, 1); v2 = sh(v, 2)
    with np.errstate(invalid="ignore"):
        return exp_book(D, B, v1 < v, v1 > v, v2 > v1, v2 < v1, P, c, "mt5_15262_EWO", "H4", 50)


def X15947(D, c):
    """Exp_ADXDMI（H8）：+DI 由 ≤ −DI 变成 > → 开多/平空；反之开空/平多。"""
    B = bars(D, 8 * H, SRV); P = p_from_h1(D, B)
    up, dn = ind_adxdmi(B, 14, 10)
    with np.errstate(invalid="ignore"):
        return exp_book(D, B, up > dn, up < dn, sh(up) <= sh(dn), sh(up) >= sh(dn), P, c, "mt5_15947_ADXDMI", "H8", 30)


def X16037(D, c):
    """Exp_PFE（H4）：PFE 的 JJMA 斜率由降转升 → 开多；由升转降 → 开空。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    v = ind_pfe(B); v1 = sh(v, 1); v2 = sh(v, 2)
    with np.errstate(invalid="ignore"):
        return exp_book(D, B, v1 < v, v1 > v, v2 > v1, v2 < v1, P, c, "mt5_16037_PFE", "H4", 50)


def X14269(D, c):
    """Exp_Super_Trend（H1）：读 shift 2（= 第 j−1 根）的 SignUp/SignDown（由第 j 根 CCI 穿 −70 产生）→ 开多/开空；
    无信号时从 shift 2 往前找最近一根有趋势线的，上升线 → 平空，下降线 → 平多。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    TU, TD, SU, SD = ind_super_trend(B, P, 14)
    up = np.r_[False, SU[:-1] != 0]
    dn = np.r_[False, SD[:-1] != 0]
    st = np.where(TU != 0, 1, np.where(TD != 0, -1, 0)); st = ffill_state(st); st1 = np.r_[0, st[:-1]]
    exs = up | (~up & ~dn & (st1 == 1)); exl = dn | (~up & ~dn & (st1 == -1))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:30] = 0
    return run_book2(D, B, ent, exl, exs, stopsP(P, 100, 200, 0), 0, c, "mt5_14269_SuperTrend", "H1")


def X15817(D, c):
    """Exp_FRASMAv2（H4）：颜色 0（上升）且上一根 >0 → 开多/平空；颜色 2 且上一根 <2 → 开空/平多。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    _, col = ind_frasma(B, 30, 20); pc = sh(col)
    with np.errstate(invalid="ignore"):
        return exp_book(D, B, col == 0, col == 2, pc > 0, pc < 2, P, c, "mt5_15817_FRASMAv2", "H4", 100)


def X17684(D, c):
    """Exp_XOSignal_ReOpen（H4）：第 j 根买箭头 → 开多/平空，卖箭头 → 开空/平多；无箭头时按之前最近箭头方向平反向仓。
    顺势加仓（每 300 points 加一次，最多 10 次）不做，只测信号（单仓）。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]
    bu, se = ind_xosignal(B, P, 10)
    a = np.where(bu != 0, 1, np.where(se != 0, -1, 0)); last = ffill_state(a)
    ent = a.copy(); ent[:40] = 0
    return run_book2(D, B, ent, last == -1, last == 1, stopsP(P, 100, 200, 0), 0, c, "mt5_17684_XOSignal", "H4")


def X13620(D, c):
    """Exp_Fast2（H8）：LWMA3(hist) 上穿 LWMA9(hist) → 开多/平空；下穿 → 开空/平多。"""
    B = bars(D, 8 * H, SRV); P = p_from_h1(D, B)
    m1, m2 = ind_fast2(B)
    with np.errstate(invalid="ignore"):
        return exp_book(D, B, m1 > m2, m1 < m2, sh(m1) < sh(m2), sh(m1) > sh(m2), P, c, "mt5_13620_Fast2", "H8", 20)


def X18160(D, c):
    """Exp_Kolier_SuperTrend_X2：H6 趋势（Up 缓冲 shift 2、3 都非 0 → +1；Dn 都非 0 → −1）；
    M30 进场：趋势 +1、M30 Up shift 2 非 0 且 Dn shift 4 非 0 → 开多；趋势反向 → 平仓。"""
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]; B6 = bars(D, 6 * H, SRV)
    U6, D6 = ind_kolier(B6, 10, 3.0); U3, D3 = ind_kolier(B, 10, 3.0)
    Tdec = np.r_[B["t"][1:], B["t"][-1] + 30 * MIN]
    cur = np.searchsorted(B6["t"], Tdec, "right") - 1
    i2 = cur - 2; i3 = cur - 3; ok = i3 >= 0
    i2c = np.clip(i2, 0, None); i3c = np.clip(i3, 0, None)
    tr_ = np.zeros(len(B["c"]), int)
    tr_ = np.where(ok & (U6[i2c] != 0) & (U6[i3c] != 0), 1, tr_)
    tr_ = np.where(ok & (D6[i2c] != 0) & (D6[i3c] != 0), -1, tr_)
    u2 = np.r_[False, U3[:-1] != 0]; d2 = np.r_[False, D3[:-1] != 0]
    u4 = np.r_[np.zeros(3, bool), U3[:-3] != 0]; d4 = np.r_[np.zeros(3, bool), D3[:-3] != 0]
    ent = np.where((tr_ > 0) & u2 & d4, 1, np.where((tr_ < 0) & d2 & u4, -1, 0)); ent[:40] = 0
    return run_book2(D, B, ent, tr_ < 0, tr_ > 0, stopsP(P, 100, 200, 0), 0, c, "mt5_18160_KolierST_X2", "M30")


def X22477(D, c):
    """Exp_Hans_Indicator_Cloud_System（M30）：颜色进入 0/1（向上突破）→ 开多；当前为 0/1 → 平空；3/4 对称。"""
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]
    col = ind_hans(B, P, 0, 4, 100); pc = sh(col)
    bs = (col == 0) | (col == 1); ss = (col == 3) | (col == 4)
    bo = ~((pc == 0) | (pc == 1)); so = ~((pc == 3) | (pc == 4))
    return exp_book(D, B, bs, ss, bo, so, P, c, "mt5_22477_HansCloud", "M30", 100)


def X20984(D, c):
    """Renko Level EA（H1）：新 K 线开盘时 Renko 上沿 UP 比上次高 → 平空、空仓则开多；比上次低 → 平多、开空。无止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    upk = ind_renko_level(B, sh(P, 1), 30)
    d = np.sign(np.r_[0.0, np.diff(upk)]); d[~np.isfinite(d)] = 0
    sig = at_open(d.astype(int)); sig[:30] = 0
    return run_book2(D, B, sig, sig == -1, sig == 1, no_stops, 0, c, "mt5_20984_RenkoLevel", "H1")


def X19067(D, c):
    """EA Trix（H1）：TRIX ARROWS 第 j 根 Up 箭头 → 平空、开多；Down → 平多、开空。
    SL 50、TP 150 点；保本 2 点；移动 10 点（步长 1）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]
    up, dn = ind_trix_arrows(B, 14, 8)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:60] = 0          # 两个箭头同时有：OpenBuy 覆盖 OpenSell
    simf = lambda s, cap, d, e, sl, tp, trl: sim_be_trail(o, h, l, s, cap, d, e, sl, tp, 2 * trl / 10, trl, trl / 10)
    return run_book2(D, B, ent, dn, up, stopsP(P, 50, 150, 10), 0, c, "mt5_19067_EA_Trix", "H1", simf=simf)


def X61998(D, c):
    """TradingLab MACD（H1）：MACD 计数器 + 支撑/阻力触碰计数器（各 7 根有效）+ EMA200 方向；每个信号都开新单（对冲账户）。
    止损 = EMA200 ∓ 50 points（5 点），止盈 = 1.5 倍风险距离。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; n = len(B["c"])
    mm, sg = macd(B["c"], 12, 26, 9); ma200 = ema(B["c"], 200)
    RB, SB = ind_support_resistance(B, 20, 10)
    Hh, Ll = B["h"], B["l"]; onext = np.r_[B["o"][1:], B["c"][-1]]
    V = 7; rt = st = du = uu = 0; ent = np.zeros(n, int); slv = np.zeros(n); tpv = np.zeros(n)
    for j in range(220, n - 1):
        # 新 K 线 j+1 开盘：shift 1 = j，shift 2 = j−1；SupportResistance 缓冲在 shift 1 = 下标 j
        if rt: rt -= 1
        if st: st -= 1
        if du: du -= 1
        if uu: uu -= 1
        if np.isfinite(RB[j]) and Hh[j] > RB[j]: rt = V
        if np.isfinite(SB[j]) and Ll[j] < SB[j]: st = V
        if mm[j - 1] > sg[j - 1] and mm[j] < sg[j] and mm[j - 1] < 0: uu = V      # 源码 Fast[0]=shift2、Fast[1]=shift1，照字面
        if mm[j - 1] < sg[j - 1] and mm[j] > sg[j] and mm[j - 1] > 0: du = V
        bid = onext[j]; m_ = ma200[j]; dist = 5 * P[j]
        if uu and st and m_ < bid and (uu == V or st == V):
            ent[j] = 1; slv[j] = m_ - dist; tpv[j] = bid + (bid - m_ + dist) * 1.5
        if du and rt and m_ > bid and (du == V or rt == V):
            ent[j] = -1; slv[j] = m_ + dist; tpv[j] = bid - (m_ - bid + dist) * 1.5
    def stops(j, d, e):
        sl = slv[j]; tp = tpv[j]
        if (d > 0 and not (sl < e < tp)) or (d < 0 and not (tp < e < sl)): return np.nan, 0.0, 0.0
        return sl, tp, 0.0
    return run_book2(D, B, ent, np.zeros(n, bool), np.zeros(n, bool), stops, 0, c, "mt5_61998_TradingLabMACD", "H1", overlap=True)


def X20527(D, c):
    """FX-CHAOS_SCALP（H1）：开 < 前高 且 收 > 前高、AO<0、收盘 > D1「ZigZag on Fractals」shift 3 的值 → 买；
    卖出分支源码误调 OpenBuy（止损在买价之上被拒），照字面只做多。SL / TP 各 50 points = 5 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Dd = bars(D, DAY, SRV)
    zz = ind_zigzag_on_fractals(Dd)
    Tdec = np.r_[B["t"][1:], B["t"][-1] + H]
    dd = np.searchsorted(Dd["t"], Tdec, "right") - 1; k3 = dd - 3
    zv = np.where(k3 >= 0, zz[np.clip(k3, 0, None)], np.nan)
    md = (B["h"] + B["l"]) / 2; ao = sma(md, 5) - sma(md, 34)
    with np.errstate(invalid="ignore"):
        buy = (B["o"] < sh(B["h"])) & (B["c"] > sh(B["h"])) & (ao < 0) & (B["c"] > zv)
    ent = np.where(buy, 1, 0); ent[:60] = 0
    z = np.zeros(len(ent), bool)
    return run_book2(D, B, ent, z, z, stopsP(P, 5, 5, 0), 0, c, "mt5_20527_FX-CHAOS_SCALP", "H1")


def X21086(D, c):
    """ExFractals（H1）：最近两个上分形均值 lvlup；新 K 线开盘价 > lvlup、上一根收盘 > lvlup、exvol(shift1) < 0 → 开多并平空单（不查是否已有多单，
    可同时多张）；下分形对称。SL 40、TP 100 点，移动 30 点（步长 5，只在新 K 线第一笔更新）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; n = len(B["c"])
    fu, fd = fractals_mt5(B); ex = ind_exvol(B, 15)
    Hh, Ll, C = B["h"], B["l"], B["c"]; onext = np.r_[B["o"][1:], C[-1]]
    U1 = U2 = D1 = D2 = 0.0; ent = np.zeros(n, int)
    for j in range(20, n - 1):
        k = j - 2                       # 新 K 线 j+1 开盘时 shift 3 = 第 j−2 根（右边两根 j−1、j 已收盘）
        if fu[k]:
            if U1 == 0: U1 = Hh[k]
            elif U2 == 0: U2 = Hh[k]
            else: U1, U2 = U2, Hh[k]
        if fd[k]:
            if D1 == 0: D1 = Ll[k]
            elif D2 == 0: D2 = Ll[k]
            else: D1, D2 = D2, Ll[k]
        I1 = ex[j]
        if not np.isfinite(I1): continue
        if U1 != 0 and U2 != 0:
            lv = (U1 + U2) / 2
            if onext[j] > lv and C[j] > lv and I1 < 0: ent[j] = 1; continue
        if D1 != 0 and D2 != 0:
            lv = (D1 + D2) / 2
            if lv > onext[j] and C[j] < lv and I1 > 0: ent[j] = -1
    upd = np.zeros(len(o), np.uint8); fb = B["first"]
    sig_bar = np.r_[False, ent[:-1] != 0]           # 开仓那一笔 return，不跑 Trailing
    upd[fb[~sig_bar]] = 1
    simf = lambda s, cap, d, e, sl, tp, trl: sim_bar_trail(o, h, l, s, cap, d, e, sl, tp, trl * 35 / 30, trl, trl / 6, upd)
    return run_book2(D, B, ent, ent == -1, ent == 1, stopsP(P, 40, 100, 30), 0, c, "mt5_21086_ExFractals", "H1",
                     overlap=True, simf=simf)


def X20089(D, c):
    """SerialMA_EA（H1）：shift 2 有穿越点 → 收盘(shift1) > MA(shift1) 开多（平所有空单），< 开空；每个信号都加一张同向单。无止损止盈。"""
    B = bars(D, H); C = B["c"]
    ma, pt = ind_serialma(B)
    p2 = np.r_[False, pt[:-1]]
    ent = np.where(p2 & (C > ma), 1, np.where(p2 & (C < ma), -1, 0)); ent[:5] = 0
    return run_book2(D, B, ent, ent == -1, ent == 1, no_stops, 0, c, "mt5_20089_SerialMA", "H1", overlap=True)


def X17114(D, c):
    """ZeroLagEA-AIP v0.0.4（H1）：只在服务器 9–15 点之间、新 K 线开盘判断；「信号线」= zerolag_macd 缓冲 1（MACD 上升时=MACD，否则 0）。
    主线/信号线在 shift 1 刚交叉（fresh）才动作：信号 > 主线 → 卖，< → 买；反向信号先平再反手；15:00 起强平。无止损止盈。"""
    B = bars(D, H); m, s = ind_zerolag_macd(B, 2, 34)
    with np.errstate(invalid="ignore"):
        fresh = ((sh(s) > sh(m)) & (s < m)) | ((sh(s) < sh(m)) & (s > m))
    d = np.where(fresh & (s > m), -1, np.where(fresh & (s < m), 1, 0))
    tn = np.r_[B["t"][1:], B["t"][-1] + H]; hr = srv_hm(tn) // 60
    dow = ((tn + SRV) // DAY + 4) % 7                      # 0=周日 … 5=周五
    win = (hr >= 9) & (hr < 15) & ~((dow == 5) & (hr == 21))
    d = np.where(win, d, 0); d[:60] = 0
    hm = srv_hm(D["t"]); inw = (hm >= 540) & (hm < 900)
    force = np.flatnonzero(~inw & np.r_[False, inw[:-1]])
    return run_book2(D, B, d, d == -1, d == 1, no_stops, 0, c, "mt5_17114_ZeroLagEA", "H1", force=force)


FUNCS = [X18314, X22881, X12543, X1064, X15262, X15947, X16037, X14269, X15817, X17684, X13620, X18160, X22477,
         X20984, X19067, X61998, X20527, X21086, X20089, X17114]
