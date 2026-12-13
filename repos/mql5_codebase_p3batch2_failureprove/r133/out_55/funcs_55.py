# -*- coding: utf-8 -*-
"""第 55 批：list_55.json 里能翻成规则的 EA（第三阶段：粗筛误排除后复查的马丁/多品种/机器学习等类）。
规则见 rules_55.md，全部 25 个的去留见 triage_55.json。
本批翻译的自定义指标：T3MA-ALARM（1150）、Heiken ashi smoothed oscillator（20680，同 16764 的指标）、RFTL（22662，用 smooth.rftl）、
BBands_Stop_v1（1070）、Kolier_SuperTrend（1209）、Beginner（1443）、KaufWMAcross（11418，含 MT5 iAMA）、Candles_Smoothed（1190）、
XMA_Ishimoku / 3XMA_Ishimoku（1290）、MovingAverage_FN（1317，N44 的 496 抽头 FIR + JJMA）、FigurelliSeries（1641）、laguerre（22906）。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的方法一律用 SM.xma 调
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# =====================================================================================
# 小工具
# =====================================================================================
TFMS = {"M30": 30 * MIN, "H1": H, "H2": 2 * H, "H3": 3 * H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H, "H12": 12 * H, "D1": DAY}


def tf_bars(D, tf):
    """M30/H1/H4 按 eng 默认（UTC 整点）；H2/H3/H6/H8/H12 按服务器零点对齐；D1 按服务器日。"""
    if tf == "D1":
        return bars(D, DAY, SRV)
    if tf in ("H2", "H3", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）的价格：M30/H1/H4 = ATR14/PTS；H2/H3/H6/H8/H12 = 该 K 线收盘前最后一根已收盘 H4 的 ATR14/25。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    Bb = bars(D, 4 * H); a = atr(Bb, 14) / PTS["H4"]; ms = 4 * H
    idx = np.searchsorted(Bb["t"] + ms, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, a[np.clip(idx, 0, None)], np.nan)


def stopsP(P, slp, tpp, ts=0.0, step=0.0, be=0.0):
    """返回 stops(j,d,e) -> (止损价, 止盈价, 移动止损距离, 移动步长, 保本触发距离)，点数 × P[j]。"""
    def f(j, d, e):
        p = P[j]
        return ((e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, ts * p, step * p, be * p)
    return f


def shf(x, k):
    """右移 k 根（第 j 根的值 = 第 j−k 根算出的值）。"""
    return sh(x, k) if k > 0 else x


def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()


def state_ffill(sig):
    """sig[j] ∈ {+1,−1,0}：返回「到第 j 根为止最近一个非 0 信号」的方向（之前没有为 0）。"""
    s = pd.Series(np.where(sig != 0, sig, np.nan)).ffill().fillna(0).to_numpy()
    return s.astype(int)


@njit(cache=False)
def _manage(d, e, sl, p, ts, step, be):
    """barabashkakvn 式移动止损 / 保本（按价格 p 判断一次）：
    保本（be>0）：多单 p ≥ e+be 时：止损 < e 就移到 e（本次不再移动止损）；否则若 ts>0 走移动止损。p 没到 e+be 什么都不做。
    移动止损：多单 p−e > ts+step 且 止损 < p−(ts+step) → 止损 = p−ts；空单对称（止损为 0 视为没有止损也移动）。"""
    if d > 0:
        if be > 0:
            if p >= e + be:
                if sl < e:
                    return e
                if ts > 0 and p - e > ts + step and sl < p - (ts + step):
                    return p - ts
            return sl
        if ts > 0 and p - e > ts + step and sl < p - (ts + step):
            return p - ts
        return sl
    else:
        if be > 0:
            if p <= e - be:
                if sl > e:
                    return e
                if ts > 0 and e - p > ts + step and (sl > p + (ts + step) or sl <= 0):
                    return p + ts
            return sl
        if ts > 0 and e - p > ts + step and (sl > p + (ts + step) or sl <= 0):
            return p + ts
        return sl


@njit(cache=False)
def sim_x(o, h, l, s, cap, d, e, sl, tp, ts, step, be, atopen, isopen, skip_tp_first):
    """1 分钟逐笔管理一笔单（同一分钟止损止盈都碰到算止损）。
    atopen=True：移动止损/保本只在 EA 周期每根新 K 线开盘那一分钟按开盘价判断一次（源码写在新 K 线判断之后）；
    atopen=False：每分钟先查止损止盈，再按这一分钟的最高价（多）/最低价（空）更新（源码每个 tick 都跑）。
    返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    for m in range(s, cap):
        first = skip_tp_first and m == s
        if atopen and isopen[m] and m > s and (ts > 0 or be > 0):
            sl = _manage(d, e, sl, o[m], ts, step, be)
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl or first else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if (not atopen) and (ts > 0 or be > 0): sl = _manage(d, e, sl, h[m], ts, step, be)
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl or first else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if (not atopen) and (ts > 0 or be > 0): sl = _manage(d, e, sl, l[m], ts, step, be)
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def open_mask(D, B):
    m = np.zeros(len(D["o"]), np.bool_); m[B["first"]] = True; return m


def run_gen(D, B, ent, exl, exs, stops, coin, ea, tf, atopen=False, overlap=False, maxhold=MAXHOLD_MIN, sl_skip=None):
    """同 eng.run_book，但：平多 exl / 平空 exs 是两个独立的布尔数组（第 j 根收盘出信号、j+1 开盘平）；
    出场用 sim_x（barabashkakvn 式移动止损 + 保本）。stops(j,d,e) -> (sl, tp, ts, step, be)。
    sl_skip(j,d,e,sl)=True 时这个信号不开（源码「止损已在价格另一边」之类的检查）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs); isopen = open_mask(D, B)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, ts, st, be = stops(j, d, o[s])
        if not all(np.isfinite(v) for v in (sl, tp, ts, st, be)): continue
        if sl_skip is not None and sl_skip(j, d, o[s], sl): continue
        m, px, why = sim_x(o, h, l, s, cap, d, o[s], sl, tp, ts, st, be, atopen, isopen, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def exp_run(D, B, P, ent, exl, exs, coin, ea, tf, slp=100, tpp=200):
    """Exp_ 系列（TradeAlgorithms 净额单仓）：StopLoss_/TakeProfit_ 1000/2000 points ÷10 = 100/200 点。"""
    return run_gen(D, B, ent, exl, exs, stopsP(P, slp, tpp), coin, ea, tf)


# =====================================================================================
# 通用指标（MT5 口径）
# =====================================================================================
def ao_ind(B):
    md = (B["h"] + B["l"]) / 2; return sma(md, 5) - sma(md, 34)


def ac_ind(B):
    a = ao_ind(B); return a - sma(a, 5)


def cci_x(x, n):
    """MT5 iCCI，价格序列 x（不一定是典型价）。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        return (x - m) / (0.015 * md)


def rsi_uv(x, n):
    """同 eng.rsi 的平滑上涨/下跌均值（SMMA）。"""
    d = np.r_[0, np.diff(x)]; return smma(np.maximum(d, 0), n), smma(np.maximum(-d, 0), n)


def alligator(B):
    """Alligator：SMMA(中价) 13/8/5，右移 8/5/3（第 j 根的值 = 第 j−shift 根算出的 SMMA）。返回 (颚, 齿, 唇)。"""
    md = (B["h"] + B["l"]) / 2
    return shf(smma(md, 13), 8), shf(smma(md, 8), 5), shf(smma(md, 5), 3)


@njit(cache=False)
def ama_mt5(x, period, fast, slow):
    """MT5 Examples/AMA.mq5（iAMA）：第 period 根起 AMA = AMA_prev + (ER·(fsc−ssc)+ssc)²·(x−AMA_prev)，
    ER = |x[i]−x[i−period]| / Σ|Δx|（噪声为 0 时 ER=0）；第 period−1 根 AMA = x。"""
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


# =====================================================================================
# 自定义指标
# =====================================================================================
def t3ma_alarm(c, period=19):
    """T3MA-ALARM（1150）：EMA(period) 再做一次 EMA(period)（MT5 iMA 套在 iMA 句柄上）；
    方向 Dir：线升 +1、线降 −1、持平沿用；Buy 箭头 = Dir 由 −1 变 +1，Sell 箭头 = 由 +1 变 −1。返回 (buy, sell) 布尔数组。"""
    m = ema(ema(c, period), period)
    dm = np.r_[0.0, np.diff(m)]
    dr = np.where(dm > 0, 1.0, np.where(dm < 0, -1.0, np.nan))
    dr = pd.Series(dr).ffill().fillna(0).to_numpy()
    pdr = np.r_[0.0, dr[:-1]]
    return (dr == 1) & (pdr == -1), (dr == -1) & (pdr == 1)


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


def ha_smoothed_osc(B, pre=7, pos=7):
    """Heiken ashi smoothed oscillator（mladen 2018；同 16764 用的那份）：开高低收各 LWMA7（不足 7 根按已有根数加权）→
    HA 开 = (上根 HA 开 + 上根 HA 收)/2、HA 收 = 四个平滑价均值 → (HA开+HA收)/2 再 LWMA7 → val = 一阶差分（第 0 根为 0）。
    缓冲 1 = valc（val<0 为 1，否则 0），缓冲 2 = lin = val。只返回 val。"""
    return _ha_osc_k(B["o"].astype(float), B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), pre, pos)


@njit(cache=False)
def bbands_stop_trend(c, up, dn, length, mrisk):
    """BBands_Stop_v1（1070）：返回趋势 trend[i]（+1 时 UpTrendBuffer 非 0，−1 时 DownTrendBuffer 非 0，0 两个都为 0）。
    第一次计算从第 Length+1 根开始，smax1=−999999999、smin1=+999999999（源码初值，首根会被夹到这个值，几根后恢复正常）。"""
    n = len(c); tr = np.zeros(n)
    smax1 = -999999999.0; smin1 = 999999999.0; bsmax1 = -999999999.0; bsmin1 = 999999999.0; trend = 0
    for i in range(length + 1, n):
        smax0 = up[i]; smin0 = dn[i]
        if c[i] > smax1: trend = 1
        if c[i] < smin1: trend = -1
        if trend > 0 and smin0 < smin1: smin0 = smin1
        if trend < 0 and smax0 > smax1: smax0 = smax1
        dsize = mrisk * (smax0 - smin0)
        bsmax0 = smax0 + dsize; bsmin0 = smin0 - dsize
        if trend > 0 and bsmin0 < bsmin1: bsmin0 = bsmin1
        if trend < 0 and bsmax0 > bsmax1: bsmax0 = bsmax1
        tr[i] = trend
        smax1 = smax0; smin1 = smin0; bsmax1 = bsmax0; bsmin1 = bsmin0
    return tr


@njit(cache=False)
def kolier_supertrend(h, l, c, at, mult, st):
    """Kolier_SuperTrend（1209），TrendMode = ExpertSignal(3)。正序逐根（源码时间序列倒序循环，bar+1 = 上一根）。
    返回 (Up, Dn, Buy, Sell)，0 表示空。"""
    n = len(c); Up = np.zeros(n); Dn = np.zeros(n); Bu = np.zeros(n); Se = np.zeros(n); phase = 0
    for i in range(st, n):
        med = (h[i] + l[i]) / 2; a = at[i] * mult; bu = med + a; bl = med - a
        if phase == 0:
            Up[i] = med; Dn[i] = med
        if phase != 1 and c[i] > Dn[i - 1] and Dn[i - 1] != 0:
            phase = 1; Up[i] = bl
        if phase != -1 and c[i] < Up[i - 1] and Up[i - 1] != 0:
            phase = -1; Dn[i] = bu
        if phase == 1:
            if bl > Up[i - 1] or Up[i] != 0: Up[i] = bl
            else: Up[i] = Up[i - 1]
        if phase == -1:
            if bu < Dn[i - 1] or Dn[i] != 0: Dn[i] = bu
            else: Dn[i] = Dn[i - 1]
        if Dn[i - 1] != 0 and Up[i] != 0: Bu[i] = Up[i]
        if Up[i - 1] != 0 and Dn[i] != 0: Se[i] = Dn[i]
    return Up, Dn, Bu, Se


@njit(cache=False)
def beginner_arrows(h, l, c, per, otstup, st):
    """Beginner（1443）：HH/LL = 最近 per 根（含本根）最高/最低，diff = (HH−LL)·Otstup/100；
    收盘 < LL+diff 且 trend≠下 → 卖箭头、trend=下；否则 收盘 > HH−diff 且 trend≠上 → 买箭头、trend=上。返回 sig（+1 买 −1 卖 0 无）。"""
    n = len(c); sig = np.zeros(n, np.int64); trend = 0
    for i in range(st, n):
        hh = h[i - per + 1]; ll = l[i - per + 1]
        for k in range(i - per + 2, i + 1):
            if h[k] > hh: hh = h[k]
            if l[k] < ll: ll = l[k]
        diff = (hh - ll) * otstup / 100.0
        if c[i] < ll + diff and trend != -1:
            sig[i] = -1; trend = -1
        elif c[i] > hh - diff and trend != 1:
            sig[i] = 1; trend = 1
    return sig


def kaufwmacross(B, ama_p=9, fast=2, slow=30, ma_p=13):
    """KaufWMAcross（11418）：AMA(9,2,30) 与 LWMA13（收盘）。买箭头 = AMA 由上方穿到 MA 下方（AMA[j−1]>MA[j−1] 且 AMA[j]<MA[j]），
    卖箭头 = 由下方穿到上方（源码就是这么写的，买在「AMA 下穿」）。返回 sig。"""
    c = B["c"]; a = ama_mt5(c.astype(float), ama_p, fast, slow); m = lwma(c, ma_p)
    with np.errstate(invalid="ignore"):
        b = (sh(a) > sh(m)) & (a < m); s = (sh(a) < sh(m)) & (a > m)
    return np.where(b, 1, np.where(s, -1, 0))


def candles_smoothed(B, method=3, length=30, phase=100):
    """Candles_Smoothed（1190）：开高低收各自 XMA（LWMA30，begin 0）。返回 (SHigh, SLow)。"""
    return (SM.xma(method, B["h"], length, phase, begin=0), SM.xma(method, B["l"], length, phase, begin=0))


def xma_ishimoku(B, period, length, method=0, phase=15):
    """XMA_Ishimoku：中值 = (最近 period 根最高价 + 最近 period 根最低价)/2，从第 period 根起算；再 XMA（默认 SMA）。"""
    mid = (rmax(B["h"], period) + rmin(B["l"], period)) / 2
    mid[:period] = np.nan
    return SM.xma(method, np.nan_to_num(mid), length, phase, begin=period)


def figurelli(B, start=6, step=6, total=36):
    """FigurelliSeries（1641）：36 条 EMA（周期 6,12,…,216，收盘）。值 = 收盘在其上方的条数 − 在其下方的条数。
    从第 start+step·(total−1) 根（下标）起才有值（源码 limit），之前为 NaN。"""
    c = B["c"]; up = np.zeros(len(c)); dn = np.zeros(len(c))
    for k in range(total):
        m = ema(c, start + step * k); up += (c > m); dn += (c < m)
    v = up - dn; v[:start + step * (total - 1)] = np.nan
    return v


@njit(cache=False)
def laguerre_rsi(x, gamma):
    """laguerre.mq5（22906）：L0..L3 初值 = 第 0 根价格；L0=(1−γ)x+γL0′，L1=−γL0+L0′+γL1′，…；
    CU/CD 累加，LRSI = CU/(CU+CD)（CU+CD=0 时沿用上一个值，初始 0）。"""
    n = len(x); out = np.zeros(n)
    L0 = L1 = L2 = L3 = x[0]; lrsi = 0.0
    for i in range(n):
        L0A = L0; L1A = L1; L2A = L2; L3A = L3
        L0 = (1 - gamma) * x[i] + gamma * L0A
        L1 = -gamma * L0 + L0A + gamma * L1A
        L2 = -gamma * L1 + L1A + gamma * L2A
        L3 = -gamma * L2 + L2A + gamma * L3A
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


# =====================================================================================
# MovingAverage_FN（1317）：N44 号数字低通滤波（496 抽头 FIR，系数照源码 case N44 抄录）+ XMA(JJMA 12, 相位 15)，都从第 700 根起
# =====================================================================================
FN44_TABLE = np.array([
    0.0965266056533, 0.0957803193257, 0.0942981660431, 0.0921008116224, 0.0892188231434, 0.0856921603368,
    0.0815695123716, 0.0769074909162, 0.0717696947652, 0.0662256630728, 0.0603497374014, 0.0542198491824,
    0.0479162592368, 0.0415202678006, 0.0351129219376, 0.028773736676, 0.02257946302411, 0.01660291039136,
    0.01091185789082, 0.00556805953752, 0.000626374093292, -0.00386598279495, -0.00787003505812, -0.01135549867902,
    -0.01430106885634, -0.01669455550439, -0.01853284826146, -0.01982173330364, -0.02057555085349, -0.02081671595874,
    -0.02057510073949, -0.01988730618997, -0.01879582315123, -0.0173481149345, -0.01559562567059, -0.01359274987521,
    -0.01139576482237, -0.00906176556506, -0.00664760430299, -0.00420887097693, -0.001798914770061, 0.000532053553103,
    0.002737788896472, 0.00477672853636, 0.00661261212979, 0.00821497010515, 0.00955950103881, 0.010628306382,
    0.01141000649181, 0.01189971532523, 0.012098901519, 0.01201511576746, 0.01166161950638, 0.01105690080996,
    0.01022411006333, 0.00919041055283, 0.00798627794944, 0.00664474463295, 0.00520062378886, 0.00368971218311,
    0.002148006806906, 0.000610930147176, -0.000887398575887, -0.002314852709891, -0.00364191673613, -0.00484224156243,
    -0.00589310515275, -0.00677579607428, -0.00747588899118, -0.00798343287152, -0.00829302660619, -0.00840380782357,
    -0.00831933355389, -0.00804737905257, -0.00759964296336, -0.00699138504875, -0.0062409867563, -0.00536946595444,
    -0.00439993981415, -0.00335706162621, -0.002266434229787, -0.001154023045042, -4.55717650683e-05, 0.001033958728342,
    0.002060923355797, 0.003013479240292, 0.00387202604064, 0.00461958058818, 0.00524208868623, 0.0057286623894,
    0.00607174483268, 0.00626719252111, 0.00631428642561, 0.00621566163012, 0.00597716938988, 0.00560766598903,
    0.00511874530066, 0.00452441271461, 0.00384071502787, 0.003085333238619, 0.002277148723259, 0.001435790857523,
    0.000581179951411, -0.0002669254546533, -0.001089370700415, -0.001868019687371, -0.00258614176558, -0.00322875381629,
    -0.00378292170676, -0.00423800306425, -0.00458583853437, -0.00482087983644, -0.0049402595878, -0.00494379464522,
    -0.00483393586377, -0.00461565336954, -0.00429627194035, -0.00388525380829, -0.0033939412896, -0.002835258776722,
    -0.002223388630891, -0.001573422256155, -0.000901002177038, -0.0002219522631607, 0.000448079588825, 0.001093976527164,
    0.001701481341398, 0.002257505812365, 0.002750398529456, 0.0031701862998, 0.00350876021375, 0.00376002866981,
    0.00392000819606, 0.00398687925894, 0.00396097723986, 0.0038447481, 0.00364264620209, 0.00336099844663,
    0.003007817120615, 0.00259259174254, 0.002126038166267, 0.001619835768266, 0.001086338394728, 0.000538284664602,
    -1.15038497371e-05, -0.00055041222304, -0.001066319348243, -0.00154785985874, -0.001984675082046, -0.002367622470865,
    -0.002688967300259, -0.002942527061298, -0.00312378839856, -0.00322997169671, -0.0032600694558, -0.00321482796273,
    -0.003096705389092, -0.00290977516573, -0.002659611674854, -0.002353126346635, -0.001998391999535, -0.001604431735024,
    -0.001181000342338, -0.000738341463392, -0.000286951781665, 0.000162669596028, 0.00060025617187, 0.001016008383868,
    0.001400805183185, 0.001746403344041, 0.002045607017592, 0.002292415196634, 0.00248213401932, 0.002611465195264,
    0.002678549732649, 0.002682989270278, 0.002625825065301, 0.002509491368162, 0.002337729968772, 0.002115486218501,
    0.001848768303053, 0.001544496359205, 0.001210321550457, 0.000854444389627, 0.000485410736615, 0.0001119143549043,
    -0.0002574065793937, -0.00061416471458, -0.000950413764965, -0.001258818928172, -0.001532816410868, -0.001766748591442,
    -0.001955977275495, -0.002096972169506, -0.00218737067627, -0.002226013006943, -0.002212944121126, -0.002149393248405,
    -0.002037724717662, -0.001881361704982, -0.001684689442688, -0.00145293863399, -0.001192048892231, -0.0009085207598,
    -0.000609256934603, -0.0003013960493002, 7.85416326291e-06, 0.0003113844191246, 0.000602342901345, 0.000874289652,
    0.001121337165903, 0.001338271858853, 0.001520665648329, 0.001664960363455, 0.001768535720781, 0.001829749904753,
    0.001847963604718, 0.001823531089225, 0.001757780575022, 0.001652959428739, 0.001512174163446, 0.001339294328332,
    0.00113885861804, 0.00091595332425, 0.000676089418321, 0.00042506423158, 0.0001688294907175, -8.6654723354e-05,
    -0.000335550441171, -0.000572278355584, -0.000791637090274, -0.000988919350416, -0.001160007555669, -0.001301459285236,
    -0.001410572458369, -0.001485438119804, -0.001524961952206, -0.001528883399675, -0.001497758777848, -0.001432940064736,
    -0.001336522995707, -0.001211293139063, -0.001060639950185, -0.000888478340245, -0.000699138713842, -0.000497272306431,
    -0.0002877246682574, -7.54338662933e-05, 0.0001346934543213, 0.000337887582933, 0.000529629142885, 0.00070573989696,
    0.000862481458265, 0.000996623993341, 0.001105517819868, 0.001187137878407, 0.001240123817028, 0.001263794528269,
    0.001258152940922, 0.001223872140018, 0.001162271533454, 0.00107526642996, 0.000965322577929, 0.000835380776543,
    0.000688787379962, 0.000529204042623, 0.000360525078083, 0.0001867746521361, 1.202194153634e-05, -0.0001597229349225,
    -0.00032458758433, -0.000478937850485, -0.000619443604454, -0.00074315760568, -0.000847570991784, -0.000930666388773,
    -0.000990949401671, -0.001027479769807, -0.001039875706857, -0.001028316051121, -0.000993523172496, -0.000936737871128,
    -0.00085968070855, -0.000764499949735, -0.000653718796804, -0.000530168850576, -0.000396916229119, -0.0002571922027719,
    -0.0001143112313591, 2.840423254256e-05, 0.0001677005999019, 0.0003004644161983, 0.000423795067038, 0.000535062503561,
    0.00063196677813, 0.000712576528948, 0.000775376525404, 0.000819284996939, 0.000843673577984, 0.000848373762309,
    0.000833668519773, 0.000800278723258, 0.000749338362099, 0.000682360052459, 0.000601189943993, 0.000507963696432,
    0.000405046572422, 0.000294982428092, 0.0001804192531913, 6.40611691019e-05, -5.14058658871e-05, -0.0001633692614093,
    -0.0002693500665096, -0.000367055087369, -0.000454430609269, -0.000529696836567, -0.000591388932853, -0.000638380625873,
    -0.000669906227975, -0.000685567832536, -0.000685335275985, -0.000669544822255, -0.000638879403877, -0.000594344366485,
    -0.000537245687997, -0.000469142132942, -0.000391814721102, -0.000307214483403, -0.0002174211570774, -0.0001245824104625,
    -3.087582690877e-05, 6.15539608479e-05, 0.000150627448189, 0.0002343988604285, 0.0003110723152381, 0.000379061631929,
    0.000437006934827, 0.000483809417899, 0.000518643579899, 0.000540981372889, 0.000550583243579, 0.000547509498037,
    0.000532103279315, 0.000504985835706, 0.000467028255344, 0.000419327844947, 0.000363182379336, 0.0003000518718475,
    0.0002315196316893, 0.0001592644666061, 8.50030455932e-05, 1.046558593807e-05, -6.26542309384e-05, -0.0001327268522921,
    -0.0001982368357221, -0.0002577991680187, -0.0003102032721505, -0.000354416362827, -0.000389631570372, -0.000415248066587,
    -0.000430910052815, -0.000436488497168, -0.000432088778861, -0.000418036393322, -0.000394876186446, -0.000363339302894,
    -0.000324334408219, -0.000278914257963, -0.0002282573812138, -0.0001736318482881, -0.000116361668243, -5.78069939012e-05,
    6.81635829491e-07, 5.77862242275e-05, 0.0001122446993363, 0.0001628939903198, 0.0002086803824013, 0.0002486869716982,
    0.0002821453757484, 0.0003084600074558, 0.000327206684932, 0.000338148354424, 0.000341218810077, 0.000336548443682,
    0.000324420339168, 0.0003052946463264, 0.0002797727201281, 0.0002485833254581, 0.0002125663137183, 0.0001726544904406,
    0.000129842003016, 8.51635223517e-05, 3.96702668518e-05, -5.59398526922e-06, -4.96120166624e-05, -9.14328356367e-05,
    -0.0001301597661172, -0.0001650084704446, -0.0001952896637128, -0.0002204333494423, -0.000240004671575, -0.0002537070401476,
    -0.000261378212198, -0.0002629975900278, -0.0002586809044663, -0.0002486771478994, -0.0002333560606826, -0.0002131901404605,
    -0.0001887648880682, -0.0001607238609037, -0.0001297939940441, -9.67465714139e-05, -6.23683414389e-05, -2.746553633713e-05,
    7.16720555343e-06, 4.07572554129e-05, 7.25844531094e-05, 0.0001019785146871, 0.0001283484973163, 0.0001511705695595,
    0.0001700408280427, 0.0001846129051808, 0.0001946919458009, 0.0002001554686019, 0.0002009957269453, 0.0001973066848129,
    0.000189291984318, 0.0001772303508721, 0.0001614934287671, 0.0001425148387687, 0.0001208023703087, 9.69024156252e-05,
    7.13937923487e-05, 4.48973930235e-05, 1.800202990542e-05, -8.67425145053e-06, -3.45345382474e-05, -5.90391090715e-05,
    -8.1668358531e-05, -0.0001019656533012, -0.0001195194159801, -0.0001340056244295, -0.0001451553418709, -0.0001527935918546,
    -0.0001567935051397, -0.0001571580507737, -0.000153878420035, -0.0001471266126687, -0.000137064281323, -0.0001239372479699,
    -0.0001080395781213, -8.97342988115e-05, -6.9394851711e-05, -4.74420903086e-05, -2.429566551667e-05, -4.10014865019e-07,
    2.377702206048e-05, 4.7841456893e-05, 7.13191901864e-05, 9.38938341342e-05, 0.0001151621552291, 0.0001347887382353,
    0.0001525216948065, 0.0001681204203215, 0.0001814093793351, 0.0001922381131758, 0.0002005386112133, 0.000206271481699,
    0.0002094742822487, 0.0002101838767632, 0.0002085980173721, 0.0002046761241815, 0.0001987844053963, 0.0001910527886051,
    0.0001816947859271, 0.0001709450452939, 0.0001590871189226, 0.0001463760210681, 0.0001330869167299, 0.0001194556287074,
    0.0001057367405558, 9.21476038251e-05, 7.8805661504e-05, 6.63380879067e-05, 5.42009376187e-05, 4.30026065462e-05,
    3.28520033422e-05, 2.377806907943e-05, 1.582497773319e-05, 8.9992555927e-06, 3.32918914565e-06, -1.19878813026e-06,
    -4.58189312119e-06, -6.86315666128e-06, -8.06982897263e-06, -0.0001210123408918,
])
assert FN44_TABLE.size == 496


def movingaverage_fn(B, method=4, length=12, phase=15):
    """MovingAverage_FN：digfilter[i] = Σ_k FN44[k]·Close[i−k]（i ≥ 700 才算），再 XMASeries(begin=700, JJMA 12, 相位 15)。"""
    c = B["c"].astype(float); n = len(c)
    fn = np.zeros(n)
    if n > 700:
        conv = np.convolve(c, FN44_TABLE)[:n]
        fn[700:] = conv[700:]
    return SM.xma(method, fn, length, phase, begin=700)


# =====================================================================================
# RSI 趋势线 + RFTL（22662）：照源码逐根模拟（含 BufferRSIUP/DW 两个 500 格静态数组从不清零的写法）
# =====================================================================================
@njit(cache=False)
def rsi_tl_signals(r, r0, rf, c, start):
    """r[j]：已收盘第 j 根的 RSI30；r0[j]：第 j+1 根开盘那一刻（收盘价 = 开盘价）的 RSI（源码 rsi_array[0]）。
    第 j 个位置 = 第 j+1 根开盘时的判断。返回 (开多, 开空, 平多, 平空) 布尔数组。"""
    n = len(r); UP = np.zeros(500); DW = np.zeros(500)
    bl = np.zeros(n, np.bool_); bs = np.zeros(n, np.bool_); xl = np.zeros(n, np.bool_); xs = np.zeros(n, np.bool_)
    for j in range(start, n):
        # rsi_array[i] = r[j+1-i]（i≥1）
        for i in range(497):
            a1 = r[j - i]; a2 = r[j - i - 1]; a3 = r[j - i - 2]
            if a1 < a2 and a2 >= a3: UP[i + 2] = a2
            if a1 > a2 and a2 <= a3: DW[i + 2] = a2
        vol1 = 0.0; vol2 = 0.0; vol3 = 0.0; vol4 = 0.0; k = 0; pos1 = -1; pos2 = -1; pos3 = -1; pos4 = -1
        for i in range(500):
            if UP[i] > 40 and k == 0:
                vol1 = UP[i]; pos1 = i; k += 1
            if UP[i] > 60 and UP[i] > vol1 and k != 0:
                vol2 = UP[i]; pos2 = i; k += 1
            if k > 1: break
        for i in range(pos2):
            if DW[i] != 0.0 and DW[i] < 40:
                vol1 = 0.0; vol2 = 0.0
        k = 0
        for i in range(500):
            if DW[i] < 60 and DW[i] != 0 and k == 0:
                vol3 = DW[i]; pos3 = i; k += 1
            if DW[i] != 0 and DW[i] < 40 and DW[i] < vol3 and k != 0:
                vol4 = DW[i]; pos4 = i; k += 1
            if k > 1: break
        for i in range(pos4):
            if UP[i] != 0 and UP[i] > 60:
                vol3 = 0.0; vol4 = 0.0
        if not (np.isfinite(r0[j]) and np.isfinite(rf[j])): continue
        xl[j] = r0[j] > 70; xs[j] = r0[j] < 30
        volDW = 0.0; volDW1 = 0.0; volUP = 0.0; volUP1 = 0.0
        if vol3 != 0 and vol4 != 0:
            volDW = vol3 + (pos3 * (vol3 - vol4) / (pos4 - pos3))
            volDW1 = vol3 + ((pos3 - 1) * (vol3 - vol4) / (pos4 - pos3))
        if volDW != 0 and r[j] < volDW and r[j - 1] > volDW1 and rf[j] > c[j] and r[j - 1] > 50 and r0[j] > 47 and pos2 > pos4:
            bs[j] = True
        if vol1 != 0 and vol2 != 0:
            volUP = vol1 + (pos1 * (vol1 - vol2) / (pos2 - pos1))
            volUP1 = vol1 + ((pos1 - 1) * (vol1 - vol2) / (pos2 - pos1))
        if volUP != 0 and r[j] > volUP and r[j - 1] < volUP1 and rf[j] < c[j] and r[j - 1] < 50 and r0[j] < 55 and pos4 > pos2:
            bl[j] = True
    return bl, bs, xl, xs


# =====================================================================================
# 各 EA
# =====================================================================================
def _sig(buy, sell):
    """buy 优先。"""
    return np.where(buy, 1, np.where(sell, -1, 0)).astype(int)


def X22693(D, c):
    """Peceptron_Mult（H1）：新 K 线、无持仓时，结果 = Σ(x−100)·AC[shift 0/7/14/21]，默认权重 0/−80/−40/−60；
    第 j+1 根开盘时 shift 7/14/21 = 第 j−6/j−13/j−20 根。>0 开多、<0 开空；止损 40 点、止盈 95 点。只跑一个品种。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ac = ac_ind(B)
    r = -80 * sh(ac, 6) - 40 * sh(ac, 13) - 60 * sh(ac, 20)
    r = np.nan_to_num(r)
    ent = np.where(r > 0, 1, np.where(r < 0, -1, 0)); ent[:60] = 0
    z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 40, 95), c, "mt5_22693_PerceptronMult", "H1")


def X1150(D, c):
    """T3MA(MTC)（H1）：T3MA-ALARM(EMA19 的 EMA19) 方向翻转箭头（Shift=1，已收盘 j）。买箭头：平空、无仓开多；卖箭头对称。
    TakeProfit 300 points（5 位报价 → 30 点），无止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bu, se = t3ma_alarm(B["c"], 19)
    ent = _sig(bu, se); ent[:60] = 0
    return run_gen(D, B, ent, se, bu, stopsP(P, 0, 30), c, "mt5_1150_T3MA_MTC", "H1")


def X21976(D, c):
    """Basic CCI RSI（H1）：新 K 线，RSI15[j]、[j−1] 都 >75 且 CCI12(典型价)[j]、[j−1] 都 >80 → 买；RSI 都 <30 且 CCI 都 <−95 → 卖。
    不查持仓、每单各带止损 125 点 / 止盈 60 点（对冲账户写法 → 每个信号独立一笔 overlap）；移动止损 5 点 + 步长 5 点逐 tick。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; r = rsi(B["c"], 15); ci = cci(B, 12)
    with np.errstate(invalid="ignore"):
        buy = (r > 75) & (sh(r) > 75) & (ci > 80) & (sh(ci) > 80)
        sell = (r < 30) & (sh(r) < 30) & (ci < -95) & (sh(ci) < -95)
    ent = _sig(buy, sell); z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 125, 60, 5, 5), c, "mt5_21976_BasicCCIRSI", "H1", overlap=True)


def X20680(D, c):
    """AlliHeik（H1）：Heiken ashi smoothed oscillator(7 LWMA,7 LWMA,2 SMMA)，EA 读缓冲 1（valc 颜色 0/1）和缓冲 2（val）：
    多 = valc[j]<val[j] 且 valc[j−1]≥val[j−1]（即 val 由 ≤0 变 >0），空 = valc[j]>val[j] 且 valc[j−1]≤val[j−1]（val 由 ≥0 变 <0）。
    无持仓才开（CloseOpposite 默认关）；止损止盈各 50 点；移动止损默认 0。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; val = ha_smoothed_osc(B, 7, 7)
    vc = np.where(val < 0, 1.0, 0.0)
    buy = (vc < val) & (sh(vc) >= sh(val)); sell = (vc > val) & (sh(vc) <= sh(val))
    ent = _sig(buy, sell); ent[:30] = 0; z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 50, 50), c, "mt5_20680_AlliHeik", "H1")


def X18645(D, c):
    """Nevalyashka_BreakdownLevel（H1 图表）：服务器日 07:26–09:13 区间 = H1 图上开盘时间落在其中的 08:00、09:00 两根（即 08:00–09:59）的最高/最低。
    10:00 起（09:13–10:00 当前根在区间内，价格不可能突破）到 23:30 前、无持仓且当天没有盈利平仓过：价格 > 区间高 → 买（止损区间低、止盈 = 进价 + 区间宽），
    < 区间低 → 卖（对称）；1 分钟线模拟，按突破价成交。止损出场（亏损）→ 下一分钟开盘反向开单，止损止盈 = 上一笔亏损距离（手数×2 忽略），
    一直反手到某笔盈利为止；盈利平仓的那天不再开新突破单。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); out = []; ea = "mt5_18645_NevalyashkaBreakdown"
    sday = (t + SRV) // DAY
    dstart = np.flatnonzero(np.r_[True, np.diff(sday) != 0])
    free_at = 0; tradeday = -1
    for di, a0 in enumerate(dstart):
        dd = sday[a0]; d0 = dd * DAY - SRV
        if dd == tradeday: continue
        r0 = np.searchsorted(t, d0 + 8 * H); r1 = np.searchsorted(t, d0 + 10 * H)
        w1 = np.searchsorted(t, d0 + 23 * H + 30 * MIN)
        if r1 - r0 < 60: continue
        mx = h[r0:r1].max(); mn = l[r0:r1].min()
        if not (mx > mn): continue
        a = max(r1, free_at)
        if a >= w1: continue
        hit = np.flatnonzero((h[a:w1] > mx) | (l[a:w1] < mn))
        if not len(hit): continue
        m = a + hit[0]
        up = h[m] > mx; dn = l[m] < mn
        d = 1 if (up and (not dn or abs(o[m] - mx) <= abs(o[m] - mn))) else -1
        if d > 0: e = max(mx, o[m]); sl = mn; tp = e + (mx - mn)
        else: e = min(mn, o[m]); sl = mx; tp = e - (mx - mn)
        s = m; first_leg = True
        while True:
            cap = min(s + MAXHOLD_MIN, n)
            mm, px, why = sim(o, h, l, s, cap, d, e, sl, tp, 0.0, 0, first_leg)
            out.append(rec(D, ea, c, "H1", s, mm, d, e, px, why))
            if why == 1 and d * (px - e) < 0 and mm + 1 < n:
                loss = abs(px - e); s = mm + 1; d = -d; e = o[s]; sl = e - d * loss; tp = e + d * loss; first_leg = False
                continue
            if d * (px - e) >= 0: tradeday = sday[mm]
            free_at = mm if why == 0 else mm + 1
            break
    return out


def X22662(D, c):
    """RSI RFTL EA（H1）：照源码每根新 K 线重建 RSI30 高低点表（静态数组不清零）、两点连趋势线；
    买：RSI[j] 上穿下降趋势线（RSI[j] > 线(本根)、RSI[j−1] < 线(上根)）且 RFTL[j] < 收盘[j]、RSI[j−1]<50、开盘时 RSI<55、pos4>pos2；卖对称。
    开盘时 RSI>70 平多、<30 平空；多空各自最多 1 单；止损止盈各 50 点，移动止损 5+5 点逐 tick。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"].astype(float); O = B["o"].astype(float)
    r = rsi(C, 30); u, v = rsi_uv(C, 30)
    d0 = np.r_[O[1:] - C[:-1], np.nan]
    u0 = u + (np.maximum(d0, 0) - u) / 30.0; v0 = v + (np.maximum(-d0, 0) - v) / 30.0
    with np.errstate(invalid="ignore", divide="ignore"):
        r0 = 100 - 100 / (1 + u0 / np.where(v0 == 0, np.nan, v0))
    rf = SM.rftl(C)
    bl, bs, xl, xs = rsi_tl_signals(np.nan_to_num(r, nan=50.0), r0, np.nan_to_num(rf, nan=np.nan), C, 560)
    z = np.zeros(len(C), bool); st = stopsP(P, 50, 50, 5, 5)
    out = run_gen(D, B, bl.astype(int), xl, z, st, c, "mt5_22662_RSI_RFTL", "H1")
    out += run_gen(D, B, -bs.astype(int), z, xs, st, c, "mt5_22662_RSI_RFTL", "H1")
    return out


def _vrzver(D, c, ts, ea):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    e3, e5, e7 = ema(C, 3), ema(C, 5), ema(C, 7); k, dd = stoch(B, 42, 5, 7); r = rsi(C, 14)
    with np.errstate(invalid="ignore"):
        up = (e3 > e5) & (e5 > e7) & (dd < k) & (k < 40) & (r < 40)
        dw = (e7 > e5) & (e5 > e3) & (dd > k) & (k > 60) & (r > 60)
    ent = _sig(up, dw); ent[:60] = 0; z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 50 / 1.5, 70, ts, 5 if ts else 0, 20), c, ea, "H1", atopen=True)


def X19781(D, c):
    """VR---ZVER v.2（H1）：EMA3>EMA5>EMA7 且 Stoch(42,5,7) 信号线<主线且主线<40 且 RSI14<40 → 买；全反 → 卖（指标 shift 0 按 j）。
    无持仓才开；止损 = 50/1.5 = 33.3 点、止盈 70 点；新 K 线开盘时：浮盈 ≥20 点止损移到保本，之后移动止损 15 点（步长 5）。锁仓挂单（InpLock 默认开）按关掉测。"""
    return _vrzver(D, c, 15, "mt5_19781_VRZVERv2")


def X19541(D, c):
    """VR---ZVER（v1，H1）：同 19781 但没有移动止损，只有 20 点保本。锁仓挂单按关掉测。"""
    return _vrzver(D, c, 0, "mt5_19541_VRZVER")


def X1070(D, c):
    """Exp_BBands_Stop（H4）：BBands_Stop_v1(20, 2, MoneyRisk 1)：趋势由 −1 变 +1（DnTrend[j−1]≠0 且 UpTrend[j]≠0）开多，UpTrend[j]≠0 平空；对称。
    SL/TP 1000/2000 points → 100/200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; C = B["c"].astype(float)
    _, up, dn = bands(C, 20, 2.0)
    tr = bbands_stop_trend(C, np.nan_to_num(up), np.nan_to_num(dn), 20, 0.0)
    ent = _sig((tr > 0) & (sh(tr) < 0), (tr < 0) & (sh(tr) > 0)); ent[:25] = 0
    return exp_run(D, B, P, ent, tr < 0, tr > 0, c, "mt5_1070_ExpBBandsStop", "H4")


def X16886(D, c):
    """DoubleUp2（H1）：CCI8(收盘) > 230 且 MACD(13,33) 主线 > 2.3 点（源码 ×1e6 > 230，即 0.00023）→ 平多、无空单则开空；
    CCI < −230 且 MACD < −2.3 点 → 平空、开多。源码 tick 级、用 shift 0，这里按收盘 j。无止损止盈；
    源码 close() 循环用 OrdersTotal()（挂单数=0）所以「浮盈 >120 points 平仓」永远不执行，照字面没有。手数翻倍忽略。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"].astype(float)
    ci = cci_x(C, 8); m = ema(C, 13) - ema(C, 33)
    with np.errstate(invalid="ignore"):
        sell = (ci > 230) & (m > 2.3 * P); buy = (~sell) & (ci < -230) & (m < -2.3 * P)
    ent = _sig(buy, sell); ent[:40] = 0
    return run_gen(D, B, ent, sell, buy, stopsP(P, 0, 0), c, "mt5_16886_DoubleUp2", "H1")


def X17390(D, c):
    """BollTrade（M30）：Bollinger(4, 2, 开盘价)；收盘 > 上轨 + 3 点 → 卖，< 下轨 − 3 点 → 买（源码 tick 级、无持仓才开，这里按收盘 j）；
    止盈 3 点、止损 20 点。手数随余额增加忽略。"""
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]; C = B["c"]
    _, up, dn = bands(B["o"].astype(float), 4, 2.0)
    with np.errstate(invalid="ignore"):
        buy = C < dn - 3 * P; sell = C > up + 3 * P
    ent = _sig(buy, sell); ent[:20] = 0; z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 20, 3), c, "mt5_17390_BollTrade", "M30")


def X50198(D, c):
    """Beginner Programming MovingAverage（无马丁那个文件，H1）：SMA50；C[j−1]>MA[j−1] 且 C[j]<MA[j] → 卖；C[j−1]<MA 且 C[j]>MA → 买；
    无持仓才开；150 points（5 位）→ 止损止盈各 15 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; m = sma(C, 50)
    with np.errstate(invalid="ignore"):
        sell = (sh(m) < sh(C)) & (m > C); buy = (sh(m) > sh(C)) & (m < C)
    ent = _sig(buy, sell); z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 15, 15), c, "mt5_50198_MACrossBeginner", "H1")


def X21124(D, c):
    """Area MACD（H1）：MACD(12,26) 主线最近 60 根（shift 0..59 → j−59..j）正值之和 > |负值之和| → 买，< → 卖；
    每根新 K 线都开一单（不查持仓，每单独立 overlap）；止损 100 点、止盈 150 点；移动止损 5+5 点只在新 K 线开盘判断。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; m = ema(C, 12) - ema(C, 26)
    pu = pd.Series(np.maximum(m, 0)).rolling(60).sum().to_numpy(); pd_ = pd.Series(np.minimum(m, 0)).rolling(60).sum().to_numpy()
    with np.errstate(invalid="ignore"):
        ent = _sig(pu > np.abs(pd_), pu < np.abs(pd_))
    ent[:100] = 0; z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 100, 150, 5, 5), c, "mt5_21124_AreaMACD", "H1", atopen=True, overlap=True)


def X1209(D, c):
    """Exp_Kolier_SuperTrend（H4）：Kolier_SuperTrend(ExpertSignal, ATR10, ×3)。买信号：开多、平空；否则上升线非 0：平空；卖对称。SL/TP 100/200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    Up, Dn, Bu, Se = kolier_supertrend(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), np.nan_to_num(atr(B, 10)), 3.0, 13)
    ent = _sig(Bu != 0, Se != 0); ent[:20] = 0
    return exp_run(D, B, P, ent, (Se != 0) | (Dn != 0), (Bu != 0) | (Up != 0), c, "mt5_1209_ExpKolierSuperTrend", "H4")


def X1443(D, c):
    """Exp_Beginner（H4）：Beginner(Otstup 30, Per 9) 买箭头开多平空、卖箭头开空平多；无箭头时按最近一个箭头的方向平反向仓。SL/TP 100/200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    sig = beginner_arrows(B["h"].astype(float), B["l"].astype(float), B["c"].astype(float), 9, 30.0, 10)
    stt = state_ffill(sig)
    return exp_run(D, B, P, sig, stt == -1, stt == 1, c, "mt5_1443_ExpBeginner", "H4")


def X11418(D, c):
    """Exp_KaufWMAcross（H6）：AMA(9,2,30) 下穿 LWMA13 出买箭头（开多平空），上穿出卖箭头；无箭头按最近箭头方向平反向仓。SL/TP 100/200 点。"""
    B = tf_bars(D, "H6"); P = tf_points(D, B, "H6"); sig = kaufwmacross(B); sig[:20] = 0
    stt = state_ffill(sig)
    return exp_run(D, B, P, sig, stt == -1, stt == 1, c, "mt5_11418_ExpKaufWMAcross", "H6")


def X1190(D, c):
    """Exp_Candles_XSmoothed（H4）：Candles_Smoothed(LWMA30)；收盘 < 平滑最低 − 30 points(3 点) → 平多、（就是 j 这根时）开空；
    收盘 > 平滑最高 + 3 点 → 平空、开多。j 这根两边都没破就往前找最近一根破了的，按它的方向平反向仓。SL/TP 100/200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; SHi, SLo = candles_smoothed(B); C = B["c"]
    with np.errstate(invalid="ignore"):
        sig = _sig(C > SHi + 3 * P, C < SLo - 3 * P)
    sig[:35] = 0; stt = state_ffill(sig)
    return exp_run(D, B, P, sig, stt == -1, stt == 1, c, "mt5_1190_ExpCandlesXSmoothed", "H4")


def X1290(D, c):
    """Exp_3XMA_Ishimoku（H4）：XMA1 = SMA8(3 根中值)，XMA2 = SMA25(6 根中值)，XMA3 = SMA80(9 根中值)。
    XMA1[j] > max(XMA2,XMA3)[j] → 平空，且 XMA1[j−1] ≤ max(…)[j−1] → 开多；XMA1 < min(…) 对称。SL/TP 100/200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]
    x1 = xma_ishimoku(B, 3, 8); x2 = xma_ishimoku(B, 6, 25); x3 = xma_ishimoku(B, 9, 80)
    mx = np.maximum(x2, x3); mn = np.minimum(x2, x3)
    with np.errstate(invalid="ignore"):
        ups = x1 > mx; dns = x1 < mn
        ent = _sig(ups & (sh(x1) <= sh(mx)), dns & (sh(x1) >= sh(mn)))
    return exp_run(D, B, P, ent, dns, ups, c, "mt5_1290_Exp3XMAIshimoku", "H4")


def X1317(D, c):
    """Exp_MovingAverage_FN（H4）：MovingAverage_FN(N44, JJMA12, 相位 15)；x[j]>x[j−1] → 平空，且 x[j−1]<x[j−2] → 开多；对称。SL/TP 100/200 点。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; x = movingaverage_fn(B)
    with np.errstate(invalid="ignore"):
        ri = x > sh(x); fa = x < sh(x)
        ent = _sig(ri & (sh(x, 2) > sh(x)), fa & (sh(x, 2) < sh(x)))
    return exp_run(D, B, P, ent, fa, ri, c, "mt5_1317_ExpMovingAverageFN", "H4")


def X1641(D, c):
    """Exp_FigurelliSeries（M30）：FigurelliSeries(6,6,36 EMA)；服务器时间 08:00 那根 M30 开盘时，上一根（07:30）值 > 0 → 开多，< 0 → 开空；
    之后任何一根已收盘 M30 值反号 → 下一根开盘平仓；服务器 23:59 平仓。SL/TP 1000/2000 points → 100/200 点（M30 点）。"""
    B = bars(D, 30 * MIN); P = atr(B, 14) / PTS["M30"]; v = figurelli(B)
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; first = B["first"]; nb = len(first); n = len(o); out = []
    sm = ((B["t"] + SRV) // MIN) % 1440; sg = np.sign(np.nan_to_num(v))
    for j in range(1, nb - 1):
        if sm[j + 1] != 480 or sg[j] == 0 or not np.isfinite(v[j]) or not np.isfinite(P[j]): continue
        d = int(sg[j]); s = first[j + 1]; e = o[s]
        opp = np.flatnonzero(sg[j + 1:] == -d)
        cap = first[j + 1 + opp[0] + 1] if (len(opp) and j + 1 + opp[0] + 1 < nb) else n
        tend = np.searchsorted(t, B["t"][j + 1] + (23 * 60 + 59 - 480) * MIN)
        cap = min(cap, tend, s + MAXHOLD_MIN, n)
        if cap <= s: continue
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 100 * P[j], e + d * 200 * P[j], 0.0, 0, False)
        out.append(rec(D, "mt5_1641_ExpFigurelliSeries", c, "M30", s, m, d, e, px, why))
    return out


def X21629(D, c):
    """Sidus（H1）：源码括号错误使交易代码在 RSI 取数失败的分支里、永远不执行（字面 0 笔），按原意修：
    RSI14[j−1]<50 且 RSI14[j]>50，且 Alligator 颚/齿/唇各自 [j]−[j−1] > Delta（0.00003 → 0.3 点）→ 买，止损 = 低[j] − 3 点（≥ 开盘价则不开）；
    RSI 下穿 50 且三条线差都 < Delta（源码就是 < +Delta）→ 卖，止损 = 高[j] + 3 点。止盈 75 点；移动止损 5 点 + 步长 15 点逐 tick；
    不查持仓（每个信号独立 overlap）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; jaw, teeth, lips = alligator(B); r = rsi(B["c"], 14)
    dj, dt, dl = jaw - sh(jaw), teeth - sh(teeth), lips - sh(lips); dl_ = 0.3 * P
    with np.errstate(invalid="ignore"):
        buy = (sh(r) < 50) & (r > 50) & (dj > dl_) & (dt > dl_) & (dl > dl_)
        sell = (sh(r) > 50) & (r < 50) & (dj < dl_) & (dt < dl_) & (dl < dl_)
    ent = _sig(buy, sell); ent[:40] = 0; z = np.zeros(len(ent), bool)
    Lo, Hi = B["l"], B["h"]

    def st(j, d, e):
        p = P[j]; sl = Lo[j] - 3 * p if d > 0 else Hi[j] + 3 * p
        return sl, e + d * 75 * p, 5 * p, 15 * p, 0.0

    def skip(j, d, e, sl): return (sl >= e) if d > 0 else (sl <= e)
    return run_gen(D, B, ent, z, z, st, c, "mt5_21629_Sidus", "H1", overlap=True, sl_skip=skip)


def X19578(D, c):
    """ma-shift Puria method（H1）：EMA14、EMA80、MACD(11,102) 主线，用 j、j−1、j−2：
    买 = 快>慢、慢[j]>慢[j−2]、快[j]>快[j−1]、MACD[j]>0、MACD[j−2]<0、x1>阈值 且 (x1≥x2 或 x2≤0)，x1 = 快[j]−快[j−1]、x2 = 快[j−1]−快[j−2]；卖对称。
    源码阈值比较单位错（点数 vs 20×点值价格），按外汇字面 = x1 > 0.002 点。多空各自最多 1 单；止损 45、止盈 75 点；移动止损 15+5 点只在新 K 线开盘判断。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    f, s = ema(C, 14), ema(C, 80); m = ema(C, 11) - ema(C, 102)
    x1b = f - sh(f); x2b = sh(f) - sh(f, 2); thr = 0.002 * P
    with np.errstate(invalid="ignore"):
        buy = (f > s) & (s > sh(s, 2)) & (f > sh(f)) & (m > 0) & (sh(m, 2) < 0) & (x1b > thr) & ((x1b >= x2b) | (x2b <= 0))
        sell = (f < s) & (s < sh(s, 2)) & (f < sh(f)) & (m < 0) & (sh(m, 2) > 0) & (-x1b > thr) & ((-x1b >= -x2b) | (-x2b <= 0))
    buy[:110] = False; sell[:110] = False; z = np.zeros(len(C), bool); stp = stopsP(P, 45, 75, 15, 5)
    out = run_gen(D, B, buy.astype(int), z, z, stp, c, "mt5_19578_PuriaMAshift", "H1", atopen=True)
    out += run_gen(D, B, -sell.astype(int), z, z, stp, c, "mt5_19578_PuriaMAshift", "H1", atopen=True)
    return out


def X22906(D, c):
    """GlamTrader（H1）：LWMA14(加权价, 右移 1) 取 [j]（= 第 j−1 根算的值），Laguerre(0.7) 收盘，AO；指标 shift 0 按 j。
    无持仓：MA > 收盘 且 Laguerre > 0.15 且 AO[j] > AO[j−1] → 买；否则 MA < 收盘 且 Laguerre < 0.75 且 AO 下降 → 卖。
    止损止盈各 50 点；有持仓时新 K 线开盘做移动止损 5 点 + 步长 15 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    ma_ = shf(lwma(price(B, 6), 14), 1); lg = laguerre_rsi(C.astype(float), 0.7); a = ao_ind(B)
    with np.errstate(invalid="ignore"):
        buy = (ma_ > C) & (lg > 0.15) & (a > sh(a)); sell = (ma_ < C) & (lg < 0.75) & (a < sh(a))
    ent = _sig(buy, sell); ent[:40] = 0; z = np.zeros(len(ent), bool)
    return run_gen(D, B, ent, z, z, stopsP(P, 50, 50, 5, 15), c, "mt5_22906_GlamTrader", "H1", atopen=True)


def X22914(D, c):
    """Contrarian trade MA（H1 图表，W1 数据）：服务器周一的每根 H1 新 K 线、无持仓时：
    上周 W1 的 LWMA7(加权价) > 本周 W1 开盘价 → 买，< → 卖（另两个条件 max<上周收盘 / min>上周收盘 因区间含上周本身永不成立）。
    止损 300 点、无止盈；持仓超过 7 天后的第一根新 K 线开盘平仓（那根不再开）。W1 按服务器时间周日 0 点开始。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    W = bars(D, 7 * DAY, SRV + 4 * DAY); wp = (W["h"] + W["l"] + 2 * W["c"]) / 4; wma = lwma(wp, 7)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; bt = B["t"]; nb = len(first); n = len(o); out = []
    dow = (((bt + SRV) // DAY) + 4) % 7
    wk = np.searchsorted(W["t"], bt, "right") - 1
    free_at = 0
    for k in range(1, nb):
        if dow[k] != 1 or first[k] < free_at: continue
        w = wk[k]
        if w < 1 or not np.isfinite(wma[w - 1]) or not np.isfinite(P[k - 1]): continue
        if wma[w - 1] > W["o"][w]: d = 1
        elif wma[w - 1] < W["o"][w]: d = -1
        else: continue
        s = first[k]; e = o[s]
        k2 = np.searchsorted(bt, bt[k] + 7 * DAY, "right")
        cap = min(first[k2] if k2 < nb else n, s + MAXHOLD_MIN, n)
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 300 * P[k - 1], 0.0, 0.0, 0, False)
        out.append(rec(D, "mt5_22914_ContrarianTradeMA", c, "H1", s, m, d, e, px, why))
        free_at = m + 1
    return out


FUNCS = [X22693, X1150, X21976, X20680, X18645, X22662, X19781, X19541, X1070, X16886, X17390, X50198, X21124,
         X1209, X1443, X11418, X1190, X1290, X1317, X1641, X21629, X19578, X22906, X22914]
