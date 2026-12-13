# -*- coding: utf-8 -*-
"""第 52 批：list_52.json 里能翻成规则的 EA（第三阶段：粗筛误排除后复查的「马丁/网格/工具/新闻/多品种」类）。
规则见 rules_52.md，25 个的去留见 triage_52.json。
自定义指标（AltrTrend_Signal_v2_2、XMACD、GG-RSI-CCI、MBKAsctrend3、BlauTSStochastic、HullTrend、CorrectedAverage、
NonLagDot / ColorNonLagDotMACD）和 MT5 内置指标都翻成函数；Kositsin 平滑库一律用 smooth.py（SM.xma / SM.ema）。
sim_gen / engine / rsi_mt5 / wpr_mt5 / adx_mt5 / alligator / exp_net / arrow_close 照抄第 40、50 批，保持各批一致。"""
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
def shf(x, k=1): return sh(np.asarray(x, float), k)
def PS(B, ipc): return SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"])
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def srv_day(t): return (np.asarray(t) + SRV) // DAY
def _b(x): return np.asarray(x, bool)
def tf_pts(B, tf): return atr(B, 14) / PTS[tf]


def toK(x):
    """第 j 根收盘的标志 → 第 j+1 根开盘执行。"""
    x = np.asarray(x)
    return np.r_[np.zeros(1, x.dtype), x[:-1]]


def _isb(D, B):
    z = np.zeros(len(D["o"]), np.bool_); z[B["first"]] = True; return z


def _bi(D, B):
    """每一分钟属于第几根 K 线。"""
    bi = np.zeros(len(D["o"]), np.int64); bi[B["first"][1:]] = 1; return np.cumsum(bi)


# =====================================================================================
# 1 分钟逐笔模拟
# =====================================================================================
@njit(cache=False)
def sim_x(o, h, l, s, cap, d, e, sl, tp, ts, st, kind, isb, skipfirst):
    """kind 0：无移动止损；
    1：barabashkakvn 式逐 tick：价−开仓 > TS+Step 且 止损 < 价−(TS+Step) → 止损 = 价−TS（先查止损止盈，再用本分钟最高/最低）；
    2：同 1，但只在每根 K 线开盘那一分钟用开盘价判断（源码只在新 K 线调用 Trailing()），先改止损再查本分钟；
    3：逐 tick、不要求浮盈：价 − TS − Step > 止损 → 止损 = 价 − TS（17156 Alligator 的 Trailing_start）。
    skipfirst：挂单成交那一分钟只认止损。返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    for m in range(s, cap):
        if kind == 2 and isb[m] and m > s:
            p = o[m]
            if d > 0:
                if p - e > ts + st and sl < p - (ts + st): sl = p - ts
            else:
                if e - p > ts + st and (sl > p + ts + st or sl == 0): sl = p + ts
        first = skipfirst and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if kind == 1 and h[m] - e > ts + st and sl < h[m] - (ts + st): sl = h[m] - ts
            if kind == 3 and h[m] - ts - st > sl: sl = h[m] - ts
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if kind == 1 and e - l[m] > ts + st and (sl > l[m] + ts + st or sl == 0): sl = l[m] + ts
            if kind == 3 and sl > 0 and l[m] + ts + st < sl: sl = l[m] + ts
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def engine(D, B, entK, exLK, exSK, stopsK, c, ea, tf, kind=0, rev=True, overlap=False, maxhold=MAXHOLD_MIN):
    """按「第 k 根开盘执行」的口径：entK[k]=±1 在第 k 根开盘进场；exLK[k]/exSK[k] 在第 k 根开盘平多/平空（先平后开）。
    stopsK(k, d, e) → (止损价, 止盈价, TS, Step)，返回非有限值表示这次不开。
    rev=True：同一开盘先平反向仓再开新仓；rev=False：第 k 根开盘时必须已经空仓（源码先数持仓再平仓）。
    单仓：已有持仓时（无论方向）不开；overlap=True：每个信号单独一笔。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []
    isb = _isb(D, B) if kind == 2 else np.zeros(1, np.bool_)
    il = np.flatnonzero(np.asarray(exLK, bool)); isx = np.flatnonzero(np.asarray(exSK, bool))
    free_at = 0; last_sig_exit = -1
    for k in np.flatnonzero(np.asarray(entK) != 0):
        if k >= nb: break
        s = first[k]
        if not overlap:
            if s < free_at: continue
            if not rev and last_sig_exit == s: continue
        d = int(entK[k]); arr = il if d > 0 else isx; q = np.searchsorted(arr, k + 1)
        cap = first[arr[q]] if q < len(arr) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        r = stopsK(k, d, o[s])
        if r is None or not all(np.isfinite(r)): continue
        sl, tp, ts, st = r
        m, px, why = sim_x(o, h, l, s, cap, d, o[s], sl, tp, ts, st, kind, isb, False)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why))
        free_at = m if why == 0 else m + 1
        last_sig_exit = m if why == 0 else -1
    return out


def stK(P, slp, tpp, ts=0.0, st=0.0):
    """开盘执行口径的止损止盈：点数用信号那根（k−1）的 P。"""
    def f(k, d, e):
        p = P[k - 1]
        return ((e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, ts * p, st * p)
    return f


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


def exp_net(D, B, bo, bc, so, sc, P, c, ea, tf, warm, slp=100, tpp=200, maxhold=MAXHOLD_MIN):
    """Exp_ 系列净额账户（TradeAlgorithms.mqh）：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开；买卖同根都有时买优先。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo = _b(bo).copy(); so = _b(so).copy(); bc = _b(bc).copy(); sc = _b(sc).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold)


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = _b(up); dn = _b(dn)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


def cross_flags(a, b):
    """Exp_ 「两线位置」型（MACDdisposition / HullTrend）：a(j) > b(j) → 平空，且 a(j−1) ≤ b(j−1) → 开多；对称。返回 (bo, bc, so, sc)。"""
    a = np.asarray(a, float); b = np.asarray(b, float); pa = shf(a); pb = shf(b)
    with np.errstate(invalid="ignore"):
        up = a > b; dn = a < b
        return up & (pa <= pb), dn, dn & (pa >= pb), up


def twist_flags(x):
    """Exp_ 「方向改变」型：x(j) > x(j−1) → 平空，且 x(j−1) < x(j−2) → 开多；对称。"""
    x = np.asarray(x, float); p1 = shf(x); p2 = shf(x, 2)
    with np.errstate(invalid="ignore"):
        up = p1 < x; dn = p1 > x
        return up & (p2 > p1), dn, dn & (p2 < p1), up


# =====================================================================================
# MT5 内置指标（及「新 K 线开盘那一刻」的 shift 0 值）
# =====================================================================================
@njit(cache=False)
def rsi_state(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前为 0。返回 (RSI, 平均涨, 平均跌)。"""
    m = len(x); out = np.zeros(m); P = np.zeros(m); N = np.zeros(m)
    if m <= n: return out, P, N
    sp = 0.0; sn = 0.0
    for i in range(1, n + 1):
        d = x[i] - x[i - 1]
        if d > 0: sp += d
        else: sn -= d
    pos = sp / n; neg = sn / n
    P[n] = pos; N[n] = neg
    out[n] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    for i in range(n + 1, m):
        d = x[i] - x[i - 1]
        pos = (pos * (n - 1) + (d if d > 0 else 0.0)) / n
        neg = (neg * (n - 1) + (-d if d < 0 else 0.0)) / n
        P[i] = pos; N[i] = neg
        out[i] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    return out, P, N


def rsi_mt5(x, n): return rsi_state(np.asarray(x, float), n)[0]


def rsi_open(c, o, n):
    """第 k 根开盘那一刻（本根收盘 = 开盘价）的 RSI。"""
    r, P, N = rsi_state(np.asarray(c, float), n)
    d = o - shf(c); pos = (shf(P) * (n - 1) + np.maximum(d, 0)) / n; neg = (shf(N) * (n - 1) + np.maximum(-d, 0)) / n
    with np.errstate(invalid="ignore", divide="ignore"):
        v = np.where(neg != 0, 100 - 100 / (1 + pos / np.where(neg == 0, np.nan, neg)), np.where(pos != 0, 100.0, 50.0))
    v[:n + 1] = 0.0
    return v


@njit(cache=False)
def wpr_mt5(h, l, c, n):
    """WPR：−(最高−收)/(最高−最低)×100，含本根共 n 根；区间为 0 时沿用上一个值。"""
    m = len(c); out = np.full(m, np.nan); pv = -50.0
    for i in range(n - 1, m):
        hh = h[i]; ll = l[i]
        for k in range(1, n):
            if h[i - k] > hh: hh = h[i - k]
            if l[i - k] < ll: ll = l[i - k]
        if hh != ll: pv = -(hh - c[i]) * 100.0 / (hh - ll)
        out[i] = pv
    return out


@njit(cache=False)
def _adx_step(hi, lo, pc, ph, pl, pdi0, mdi0, ad0, pr):
    tp = hi - ph; tn = pl - lo
    if tp < 0: tp = 0.0
    if tn < 0: tn = 0.0
    if tp > tn: tn = 0.0
    elif tp < tn: tp = 0.0
    else:
        tp = 0.0; tn = 0.0
    tr = max(abs(hi - lo), abs(hi - pc), abs(lo - pc))
    pd_ = 100.0 * tp / tr if tr != 0 else 0.0
    nd_ = 100.0 * tn / tr if tr != 0 else 0.0
    pdi = pd_ * pr + pdi0 * (1 - pr); mdi = nd_ * pr + mdi0 * (1 - pr)
    s = pdi + mdi
    dx = 100.0 * abs(pdi - mdi) / s if s != 0 else 0.0
    return dx * pr + ad0 * (1 - pr), pdi, mdi


@njit(cache=False)
def adx_mt5(h, l, c, n):
    """MT5 ADX.mq5：+DM/−DM 取较大者（相等都置 0），除以 TR×100，EMA(α=2/(n+1)) 平滑得 +DI/−DI；
    DX = 100|+DI−−DI|/(+DI+−DI)，ADX = DX 的同样 EMA。第 0 根全为 0。返回 (ADX, +DI, −DI)。"""
    m = len(c); pdi = np.zeros(m); mdi = np.zeros(m); ad = np.zeros(m); pr = 2.0 / (n + 1.0)
    for i in range(1, m):
        ad[i], pdi[i], mdi[i] = _adx_step(h[i], l[i], c[i - 1], h[i - 1], l[i - 1], pdi[i - 1], mdi[i - 1], ad[i - 1], pr)
    return ad, pdi, mdi


@njit(cache=False)
def adx_open(h, l, c, o, n):
    """第 k 根开盘那一刻（本根 H=L=C=开盘价）的 MT5 ADX / +DI / −DI。"""
    ad, pdi, mdi = adx_mt5(h, l, c, n); m = len(c); pr = 2.0 / (n + 1.0)
    A = np.zeros(m); Pp = np.zeros(m); Mm = np.zeros(m)
    for k in range(1, m):
        A[k], Pp[k], Mm[k] = _adx_step(o[k], o[k], c[k - 1], h[k - 1], l[k - 1], pdi[k - 1], mdi[k - 1], ad[k - 1], pr)
    return A, Pp, Mm


def ema_open(c, o, n):
    """第 k 根开盘那一刻的 EMA(n)：α·开盘价 + (1−α)·EMA(k−1)。"""
    a = 2.0 / (n + 1); return a * o + (1 - a) * shf(ema(c, n))


def cci_mt5(x, n):
    """MT5 CCI.mq5（应用价格为 x）：(x − SMA)/(0.015·平均绝对偏差)，偏差为 0 时 0。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(md != 0, (x - m) / (0.015 * md), 0.0)


@njit(cache=False)
def psar_pre(h, l, step, mx):
    """同 eng.psar 的递推；额外返回每根「检查本根反转之前」的值 pre[i]（= MT5 在第 i 根开盘那一刻的 SAR，
    只用到第 i−1 根及以前）。post[i] = 本根收盘后的最终值（= eng.psar）。"""
    n = len(h); pre = np.full(n, np.nan); post = np.full(n, np.nan); up = True; af = step; ep = h[0]; sar = l[0]
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i >= 2 else l[i - 1])
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i >= 2 else h[i - 1])
        pre[i] = sar
        if up:
            if l[i] < sar: up = False; sar = ep; ep = l[i]; af = step
            elif h[i] > ep: ep = h[i]; af = min(af + step, mx)
        else:
            if h[i] > sar: up = True; sar = ep; ep = h[i]; af = step
            elif l[i] < ep: ep = l[i]; af = min(af + step, mx)
        post[i] = sar
    return pre, post


def alligator_w(B):
    """iAlligator(13,8,8,5,5,3,SMMA,PRICE_WEIGHTED)：SMMA((H+L+2C)/4) 13/8/5，右移 8/5/3。返回 (颚, 齿, 唇)，第 j 根的值 = 第 j−shift 根算出的 SMMA。"""
    w = (B["h"] + B["l"] + 2 * B["c"]) / 4
    return shf(smma(w, 13), 8), shf(smma(w, 8), 5), shf(smma(w, 5), 3)


def bands_open(c, o, n, k):
    """第 k 根开盘那一刻的布林带（本根收盘 = 开盘价；总体标准差）。返回 (中, 上, 下)。"""
    s1 = shf(pd.Series(c).rolling(n - 1).sum().to_numpy()); s2 = shf(pd.Series(c * c).rolling(n - 1).sum().to_numpy())
    m = (s1 + o) / n; v = np.maximum((s2 + o * o) / n - m * m, 0)
    sd = np.sqrt(v); return m, m + k * sd, m - k * sd


# =====================================================================================
# 自定义指标
# =====================================================================================
@njit(cache=False)
def _altr_k(h, l, c, adx, K, Kperiod):
    n = len(c); buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_)
    trend = 0; old = 0
    for j in range(16, n):
        a = adx[j - 1]
        if a <= 0: continue
        ssp = int(np.ceil(Kperiod / a))
        if ssp > j + 1: ssp = j + 1
        mx = h[j]; mn = l[j]
        for q in range(j - ssp + 1, j + 1):
            if h[q] > mx: mx = h[q]
            if l[q] <= mn: mn = l[q]
        res = (mx - mn) * K / 100.0
        smin = mn + res; smax = mx - res
        if c[j] < smin: trend = -1
        if c[j] > smax: trend = 1
        if old == 0: old = trend
        if trend != old and c[j] > smax: buy[j] = True
        if trend != old and c[j] < smin: sell[j] = True
        old = trend
    return buy, sell


def altrtrend(B, K=30, Kperiod=150, PerADX=14):
    """2164 AltrTrend_Signal_v2_2.mq5：SSP = ceil(Kperiod / ADX(前一根))，取含本根往前 SSP 根的最高/最低，
    Res = (最高−最低)×K%，收盘 < 最低+Res → trend=−1，> 最高−Res → +1，否则沿用；trend 由 −1 变 +1 那根标买箭头、反之卖箭头。
    ADX 用 MT5 口径。源码 trend 是局部变量、增量计算时未初始化，这里按全量一次算（沿用上一根）。"""
    ad, _, _ = adx_mt5(B["h"], B["l"], B["c"], PerADX)
    return _altr_k(B["h"], B["l"], B["c"], ad, float(K), float(Kperiod))


def xmacd(B, method=1, fast=12, slow=26, phase=100, sig_method=0, sig_len=9, sig_phase=100, ipc=1):
    """1096 XMACD.mq5：MACD = XMA(fast) − XMA(slow)（begin 0），信号线 = XMA(sig)(MACD)，begin = max(GetStartBars(fast), GetStartBars(slow))。"""
    p = PS(B, ipc)
    m = SM.xma(method, p, fast, phase, begin=0) - SM.xma(method, p, slow, phase, begin=0)
    ms = max(SM.get_start_bars(method, fast, phase), SM.get_start_bars(method, slow, phase))
    return m, SM.xma(sig_method, m, sig_len, sig_phase, begin=ms)


def gg_rsi_cci(B, n=8, method=2, p1=14, p2=20, phase=100):
    """1253 GG-RSI-CCI.mq5：RSI(8)、CCI(8)（都用收盘价，MT5 口径）各做 SMMA14 和 SMMA20（series 模式 begin = 第 8 根）；
    两个都快 > 慢 → 颜色 2，都快 < 慢 → 0，否则 1。"""
    c = B["c"]; r = rsi_mt5(c, n); cc = nz(cci_mt5(c, n))
    x1r = SM.xma(method, r, p1, phase, begin=n); x2r = SM.xma(method, r, p2, phase, begin=n)
    x1c = SM.xma(method, cc, p1, phase, begin=n); x2c = SM.xma(method, cc, p2, phase, begin=n)
    with np.errstate(invalid="ignore"):
        col = np.where((x1r > x2r) & (x1c > x2c), 2, np.where((x1r < x2r) & (x1c < x2c), 0, 1)).astype(float)
    col[np.isnan(x2r) | np.isnan(x2c)] = np.nan
    return col


@njit(cache=False)
def _mbk_k(w1v, w2v, w3v, wa, wb, wc, up, dn, up1, dn1, start):
    n = len(w1v); buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_); old = 0
    for j in range(start, n):
        a = 100 + w1v[j]; b = 100 + w2v[j]; c3 = 100 + w3v[j]
        v = wa * a + wb * b + wc * c3; trend = 0
        if v < dn and c3 <= dn1: trend = -1
        if v > up and c3 >= up1: trend = 1
        if old != 0 and trend != old and trend > 0: buy[j] = True
        if old != 0 and trend != old and trend < 0: sell[j] = True
        if trend != 0: old = trend
    return buy, sell


def mbkasctrend3(B, L1=9, L2=33, L3=77, swing=3, aver=-5, W1=1.0, W2=3.0, W3=1.0):
    """1459 MBKAsctrend3.mq5：三条 WPR(9/33/77)+100 加权（1:3:1），> 70 且 WPR77+100 ≥ 55 → trend=+1，
    < 30 且 ≤ 45 → −1，否则 0；oldtrend 只在 trend≠0 时更新，trend 由 −1 变 +1（oldtrend≠0）标买箭头，反之卖箭头。"""
    h, l, c = B["h"], B["l"], B["c"]; s = W1 + W2 + W3
    a = wpr_mt5(h, l, c, L1); b = wpr_mt5(h, l, c, L2); d = wpr_mt5(h, l, c, L3)
    return _mbk_k(a, b, d, W1 / s, W2 / s, W3 / s, 67.0 + swing, 33.0 - swing, 50.0 - aver, 50.0 + aver, max(L1, L2, L3, 10))


def blau_ts_stoch(B, method=1, XL=5, XL1=20, XL2=5, XL3=3, phase=15, ipc=1):
    """2035 BlauTSStochastic.mq5：Stoch = 价 − 最低(5)，Range = 最高(5) − 最低(5)，各做三级 XMA(EMA 20/5/3)，
    Ind = 200·xxxStoch/xxxRange − 100（xxxRange=0 时 0）。begin：一级 5、二级 5+GSB(20)、三级再 +GSB(5)。返回直方图 Ind。"""
    p = PS(B, ipc); LL = rmin(B["l"], XL); HH = rmax(B["h"], XL)
    st = p - LL; rg = HH - LL
    m1 = XL; m2 = m1 + SM.get_start_bars(method, XL1, phase); m3 = m2 + SM.get_start_bars(method, XL2, phase)
    st = np.where(np.arange(len(p)) < m1 - 1, 0.0, st); rg = np.where(np.arange(len(p)) < m1 - 1, 0.0, rg)
    xs = SM.xma(method, SM.xma(method, SM.xma(method, st, XL1, phase, begin=m1), XL2, phase, begin=m2), XL3, phase, begin=m3)
    xr = SM.xma(method, SM.xma(method, SM.xma(method, rg, XL1, phase, begin=m1), XL2, phase, begin=m2), XL3, phase, begin=m3)
    with np.errstate(invalid="ignore", divide="ignore"):
        ind = np.where(xr != 0, 200 * xs / np.where(xr == 0, np.nan, xr) - 100, 0.0)
    ind[np.isnan(xr)] = np.nan
    return ind


def hulltrend(B, XL=20, ipc=1, method=3, phase=15):
    """11213 HullTrend.mq5：hma = 2·LWMA(10) − LWMA(20)，信号线 = LWMA(4)(hma)（begin = GetStartBars(LWMA,20) = 20）。返回 (hma, 信号线)。"""
    p = PS(B, ipc); x2 = SM.xma(method, p, XL // 2, phase, begin=0); x = SM.xma(method, p, XL, phase, begin=0)
    hma = 2 * x2 - x; sq = int(np.floor(np.sqrt(XL)))
    return hma, SM.xma(method, hma, sq, phase, begin=SM.get_start_bars(method, XL, phase))


@njit(cache=False)
def _corr_avg_k(ma, sd, f0):
    n = len(ma); out = np.full(n, np.nan)
    if f0 >= n: return out
    out[f0] = ma[f0]
    for f in range(f0 + 1, n):
        v1 = sd[f] ** 2; v2 = (out[f - 1] - ma[f]) ** 2
        k = 0.0 if (v2 < v1 or v2 == 0) else 1 - v1 / v2
        out[f] = out[f - 1] + k * (ma[f] - out[f - 1])
    return out


def corrected_average(B, length=12):
    """1363 CorrectedAverage.mq5（SMA、收盘）：CA(起点 第 12 根) = SMA；之后 v1 = StdDev²，v2 = (CA[−1] − SMA)²，
    k = 0（v2 < v1 或 v2 = 0）否则 1 − v1/v2，CA = CA[−1] + k·(SMA − CA[−1])。StdDev 为 MT5 iStdDev(SMA) 总体标准差。"""
    c = B["c"]; ma = sma(c, length); sd = pd.Series(c).rolling(length).std(ddof=0).to_numpy()
    return _corr_avg_k(ma, sd, length)


def nonlagdot(B, length):
    """1296 NonLagDot.mq5（SMA、收盘、Filter 0、Deviation 0）：对 SMA(length) 做 Len = 5·length − 1 抽头加权：
    t 从 0 起，前段步长 1/(length−2)、过 1 后步长 7/(4·length−1)；g = 1（t ≤ 0.5）否则 1/(3πt+1)，权 = g·cos(πt)。
    NLD[t] = Σ 权[i]·SMA[t−i] / Σ 权。"""
    PI = 3.1415926535; Phase = length - 1; Cycle = 4; Len = length * Cycle + Phase
    dT1 = (2 * Cycle - 1) / (Cycle * length - 1); dT2 = 1.0 / (Phase - 1); Coeff = 3 * PI
    w = np.zeros(Len); t = 0.0
    for i in range(Len):
        g = 1.0 / (Coeff * t + 1)
        if t <= 0.5: g = 1.0
        w[i] = g * np.cos(PI * t)
        if t < 1: t += dT2
        elif t < Len - 1: t += dT1
    ma = sma(B["c"], length); out = np.full(len(ma), np.nan)
    if w.sum() <= 0 or len(ma) < Len + length: return out
    W = np.lib.stride_tricks.sliding_window_view(ma, Len)      # W[q] = ma[q..q+Len−1]，最后一个是最新
    out[Len - 1:] = (W @ w[::-1]) / w.sum()
    return out


def color_nonlagdot_macd(B, fast=12, slow=26, sig=9):
    """1296 ColorNonLagDotMACD.mq5：MACD = NonLagDot(12) − NonLagDot(26)，信号线 = EMA9(MACD)（CMoving_Average，begin = 6·26 = 156）。"""
    m = nonlagdot(B, fast) - nonlagdot(B, slow); ms = 6 * max(fast, slow)
    mm = np.where(np.arange(len(m)) < ms, 0.0, nz(m))
    return m, SM.ema(mm, sig, begin=ms)


# =====================================================================================
# EA
# =====================================================================================
# ---------- 71467 KSQ Fair Value Gap EA ----------
@njit(cache=False)
def _fvg_trade(o, h, l, s, cap, d, e, sl, tp, isb, bi, Ab, Pb):
    """每根新 K 线开盘（m > s）用开盘价依次做：保本（浮盈 ≥ 1 ATR 且止损未过开仓价 → 止损 = 开仓价 ± 0.5 点）、
    「中点止盈」分批平仓（价越过 开仓价 ± (止盈距离/2) → 按整单在这一开盘价平，原因码 3）、ATR 移动止损（止损 = 价 ∓ 1 ATR，只朝有利方向）；
    再查本分钟的止损止盈。ATR 取上一根已收盘的。"""
    for m in range(s, cap):
        if isb[m] and m > s:
            k = bi[m]; p = o[m]; A = Ab[k - 1]; buf = 0.5 * Pb[k - 1]
            if d > 0:
                if p >= e + A and sl < e:
                    be = max(e + buf, sl)
                    if be > sl and be < p: sl = be
                if p >= e + 0.5 * (tp - e): return m, p, 3
                ns = p - A
                if ns > sl and ns < p: sl = ns
            else:
                if p <= e - A and (sl > e or sl == 0):
                    be = e - buf
                    if sl != 0 and sl < be: be = sl
                    if (sl == 0 or be < sl) and be > p: sl = be
                if p <= e - 0.5 * (e - tp): return m, p, 3
                ns = p + A
                if (sl == 0 or ns < sl) and ns > p: sl = ns
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


@njit(cache=False)
def _fvg_loop(o, h, l, first, isb, bi, Bo, Bh, Bl, Bc, Pb, Ab, gapB, gapS, regB, regS, maxhold, lookback, maxf, start):
    n = len(o); nb = len(first)
    up = np.zeros(maxf); lo = np.zeros(maxf); tsx = np.zeros(maxf, np.int64); bull = np.zeros(maxf, np.bool_)
    filled = np.zeros(maxf, np.bool_); traded = np.zeros(maxf, np.bool_); cnt = 0
    res = np.zeros((nb, 6)); nr = 0
    lx = -1; lw = 0; sx = -1; sw = 0          # 多单 / 空单 出场分钟和原因
    for k in range(start, nb):
        s = first[k]
        # 1) 扫描 FVG（第三根 i ∈ [k−lookback+1, k−1]）
        for i in range(max(2, k - lookback + 1), k):
            for dirb in range(2):
                isbull = dirb == 0
                if isbull and not gapB[i]: continue
                if (not isbull) and not gapS[i]: continue
                ex = False
                for q in range(cnt):
                    if tsx[q] == i - 1 and bull[q] == isbull:
                        ex = True; break
                if ex: continue
                if cnt >= maxf:
                    for q in range(cnt - 1):
                        up[q] = up[q + 1]; lo[q] = lo[q + 1]; tsx[q] = tsx[q + 1]; bull[q] = bull[q + 1]
                        filled[q] = filled[q + 1]; traded[q] = traded[q + 1]
                    cnt -= 1
                if isbull:
                    lo[cnt] = Bh[i - 2]; up[cnt] = Bl[i]
                else:
                    up[cnt] = Bl[i - 2]; lo[cnt] = Bh[i]
                tsx[cnt] = i - 1; bull[cnt] = isbull; filled[cnt] = False; traded[cnt] = False; cnt += 1
        # 2) 回补状态：只用本根开盘价（开盘那一刻 最高=最低=开盘）
        p = Bo[k]
        for q in range(cnt):
            if filled[q]: continue
            if bull[q] and p <= up[q]: filled[q] = True
            if (not bull[q]) and p >= lo[q]: filled[q] = True
        # 3) 进场（上一根 j = k−1）
        j = k - 1; A0 = Ab[j]
        if not (A0 > 0): continue
        lbusy = lx > s or (lx == s and lw != 3)
        sbusy = sx > s or (sx == s and sw != 3)
        for q in range(cnt):
            if filled[q] or traded[q]: continue
            sz = up[q] - lo[q]
            if bull[q]:
                if Bl[j] <= up[q] and Bl[j] >= lo[q] - sz and Bc[j] > Bo[j] and Bc[j] >= lo[q] and regB[k] and not lbusy:
                    e = o[s]; cap = min(n, s + maxhold)
                    m, px, why = _fvg_trade(o, h, l, s, cap, 1, e, e - 1.5 * A0, e + 3.0 * A0, isb, bi, Ab, Pb)
                    traded[q] = True; lbusy = True; lx = m; lw = why
                    res[nr, 0] = s; res[nr, 1] = m; res[nr, 2] = 1; res[nr, 3] = e; res[nr, 4] = px; res[nr, 5] = why; nr += 1
            else:
                if Bh[j] >= lo[q] and Bh[j] <= up[q] + sz and Bc[j] < Bo[j] and Bc[j] <= up[q] and regS[k] and not sbusy:
                    e = o[s]; cap = min(n, s + maxhold)
                    m, px, why = _fvg_trade(o, h, l, s, cap, -1, e, e + 1.5 * A0, e - 3.0 * A0, isb, bi, Ab, Pb)
                    traded[q] = True; sbusy = True; sx = m; sw = why
                    res[nr, 0] = s; res[nr, 1] = m; res[nr, 2] = -1; res[nr, 3] = e; res[nr, 4] = px; res[nr, 5] = why; nr += 1
    return res[:nr]


def X71467(D, c):   # KSQ Fair Value Gap EA
    B = bars(D, H); P = tf_pts(B, "H1"); o, h, l, cl = B["o"], B["h"], B["l"], B["c"]
    Ab = atr(B, 14)
    with np.errstate(invalid="ignore"):
        gapB = np.r_[False, False, (l[2:] - h[:-2]) >= 10 * P[2:]] & np.r_[False, False, l[2:] > h[:-2]]
        gapS = np.r_[False, False, (l[:-2] - h[2:]) >= 10 * P[2:]] & np.r_[False, False, l[:-2] > h[2:]]
    gapB = nz(gapB).astype(np.bool_); gapS = nz(gapS).astype(np.bool_)
    # H4 EMA50/200（未收盘的 H4 用本根 H1 开盘价更新一次）
    B4 = bars(D, 4 * H); e50 = ema(B4["c"], 50); e200 = ema(B4["c"], 200)
    i4 = np.searchsorted(B4["t"], B["t"], "right") - 1            # 本根 H1 开盘时所在的 H4
    pv = i4 - 1; ok = pv >= 0; pv = np.clip(pv, 0, None)
    a50 = 2 / 51.0; a200 = 2 / 201.0
    f50 = np.where(ok, a50 * o + (1 - a50) * e50[pv], np.nan); f200 = np.where(ok, a200 * o + (1 - a200) * e200[pv], np.nan)
    f200[np.r_[pv < 200]] = np.nan
    ad, pdi, mdi = adx_open(h, l, cl, o, 14)
    with np.errstate(invalid="ignore"):
        regB = (o > f50) & (f50 > f200) & (ad >= 20) & (pdi > mdi)
        regS = (o < f50) & (f50 < f200) & (ad >= 20) & (mdi > pdi)
    isb = _isb(D, B); bi = _bi(D, B)
    r = _fvg_loop(D["o"], D["h"], D["l"], B["first"], isb, bi, o, h, l, cl, nz(P), nz(Ab), gapB, gapS,
                  regB.astype(np.bool_), regS.astype(np.bool_), MAXHOLD_MIN, 200, 50, 205)
    return [rec(D, "mt5_71467_KSQ_FVG", c, "H1", int(a), int(b), int(d), e, px, 0 if int(w) == 3 else int(w))
            for a, b, d, e, px, w in r]


# ---------- 17156 Alligator ----------
def X17156(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); jaw, teeth, lips = alligator_w(B)
    # 第 k 根（新 K 线）读：颚 index 0 → jaw[k]，齿 index 5 → teeth[k−5]，唇 index 16 → lips[k−16]；全是已收盘数据，挪到 j=k−1
    J = np.r_[jaw[1:], np.nan]                        # J[j]  = jaw[j+1]   = SMMA13[j−7]
    T = shf(np.r_[teeth[1:], np.nan], 5)              # T[j]  = teeth[j−4] = SMMA8[j−9]
    Lp = shf(np.r_[lips[1:], np.nan], 16)             # Lp[j] = lips[j−15] = SMMA5[j−18]
    n = len(J); sb = np.zeros(n); ss = np.zeros(n); cb = 1.0; cs = 1.0
    with np.errstate(invalid="ignore"):
        for j in range(n):
            p = P[j]
            if not (np.isfinite(J[j]) and np.isfinite(T[j]) and np.isfinite(Lp[j]) and np.isfinite(p)):
                sb[j] = cb; ss[j] = cs; continue
            if Lp[j] > J[j] + 5 * p: cb = 1.0
            if J[j] > Lp[j] + 5 * p: cs = 1.0
            if Lp[j] + 1 * p < T[j]: cb = 0.0
            if J[j] + 1 * p < T[j]: cs = 0.0
            sb[j] = cb; ss[j] = cs
    eL = ((sb == 1) & (shf(sb) == 0)).astype(int); eS = -((ss == 1) & (shf(ss) == 0)).astype(int)
    eL[:60] = 0; eS[:60] = 0
    z = np.zeros(n, bool); st = stK(P, 80, 80, 80, 10)
    return (engine(D, B, toK(eL), z, z, st, c, "mt5_17156_Alligator", "H1", kind=3) +
            engine(D, B, toK(eS), z, z, st, c, "mt5_17156_Alligator", "H1", kind=3))


# ---------- 21523 Separate trade ----------
def X21523(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]
    e65 = ema(cl, 65); e14 = ema(cl, 14); a26 = atr(B, 26); sd54 = pd.Series(cl).rolling(54).std(ddof=0).to_numpy()
    with np.errstate(invalid="ignore"):
        bu = (e65 < e14) & (a26 < 16 * P) & (sd54 < 51 * P)
        se = (e65 > e14) & (a26 < 16 * P) & (sd54 < 51 * P)
    ent = np.where(bu, 1, np.where(se, -1, 0)); ent[:70] = 0
    z = np.zeros(len(ent), bool)
    return engine(D, B, toK(ent), z, z, stK(P, 50, 50, 5, 5), c, "mt5_21523_SeparateTrade", "H1", kind=1)


# ---------- 2164 Exp_AltrTrend_Signal_v2_2 ----------
def X2164(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); up, dn = altrtrend(B)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, c, "mt5_2164_ExpAltrTrend", "H1", 16)


# ---------- 20886 Two MA one RSI ----------
def X20886(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]
    f = shf(sma(cl, 10), 3); s_ = sma(cl, 20); r = rsi_mt5(cl, 10)
    with np.errstate(invalid="ignore"):
        bu = (shf(f) < shf(s_)) & (f > s_) & (r > 70)
        se = (shf(f) > shf(s_)) & (f < s_) & (r < 30)
    eL = bu.astype(int); eS = -se.astype(int); eL[:30] = 0; eS[:30] = 0
    z = np.zeros(len(eL), bool); st = stK(P, 50, 150, 15, 5)
    return (engine(D, B, toK(eL), z, z, st, c, "mt5_20886_TwoMAoneRSI", "H1", kind=1) +
            engine(D, B, toK(eS), z, z, st, c, "mt5_20886_TwoMAoneRSI", "H1", kind=1))


# ---------- 18222 Breakthrough_BB ----------
def X18222(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]
    m9 = sma(cl, 9); mid, bu_, bl_ = bands(cl, 28, 1.6)
    with np.errstate(invalid="ignore"):
        bu = (shf(cl, 3) < bu_) & (cl > bu_) & (m9 > shf(m9, 3))
        se = (shf(cl, 3) > bl_) & (cl < bl_) & (m9 < shf(m9, 3))
        exl = cl < mid; exs = cl > mid
    ent = np.where(bu, 1, np.where(se, -1, 0)); ent[:35] = 0
    return engine(D, B, toK(ent), toK(exl), toK(exs), stK(P, 0, 0), c, "mt5_18222_BreakthroughBB", "H1", rev=False)


# ---------- 77691 Gold Breakout EA ----------
def X77691(D, c):
    B = bars(D, 4 * H); h, l, cl = B["h"], B["l"], B["c"]
    up = shf(rmax(h, 20), 1); upp = shf(rmax(h, 20), 2); e200 = ema(cl, 200); A = atr(B, 20)
    with np.errstate(invalid="ignore"):
        bu = (cl > up) & (shf(cl) <= upp) & (cl >= e200)
    ent = bu.astype(int); ent[:210] = 0
    def st(j, d, e):
        r = 2.0 * A[j]; return e - r, e + 2.0 * r, 0.0
    return run_book(D, B, ent, np.zeros(len(ent), int), st, 0, c, "mt5_77691_GoldBreakout", "H4")


# ---------- 19469 GreenTrade ----------
def X19469(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); md = (B["h"] + B["l"]) / 2; m = smma(md, 67); r = rsi_mt5(B["c"], 57)
    with np.errstate(invalid="ignore"):
        bu = (m > shf(m, 1)) & (shf(m, 1) > shf(m, 3)) & (shf(m, 3) > shf(m, 6)) & (r > 60)
        se = (m < shf(m, 1)) & (shf(m, 1) < shf(m, 3)) & (shf(m, 3) < shf(m, 6)) & (r < 36)
    ent = np.where(bu, 1, np.where(se, -1, 0)); ent[:80] = 0
    z = np.zeros(len(ent), bool)
    return engine(D, B, toK(ent), z, z, stK(P, 300, 300, 12, 5), c, "mt5_19469_GreenTrade", "H1", kind=2)


# ---------- 22884 LBS ----------
@njit(cache=False)
def _lbs_loop(o, h, l, first, dayid, hourok, Bo, Bh, Bl, Pb, maxhold, isb_dummy):
    n = len(o); nb = len(first); res = np.zeros((nb, 6)); nr = 0
    bp = np.zeros(8); bs = np.zeros(8); bd = np.zeros(8, np.int64); nbuy = 0
    sp = np.zeros(8); ss = np.zeros(8); sd = np.zeros(8, np.int64); nsell = 0
    busy_until = -1
    for k in range(20, nb):
        s = first[k]; e_ = first[k + 1] if k + 1 < nb else n
        if busy_until >= s: continue
        j = k - 1; p = Pb[j]
        if hourok[k] and p > 0 and nbuy < 8 and nsell < 8:
            O = Bo[k]
            b = Bh[j] if Bh[j] >= O else O
            if b - O < 10 * p: b = O + 10 * p
            sv = Bl[j] if Bl[j] <= O else O
            if O - sv < 10 * p: sv = O - 10 * p
            bp[nbuy] = b; bs[nbuy] = b - 50 * p; bd[nbuy] = dayid[s]; nbuy += 1
            sp[nsell] = sv; ss[nsell] = sv + 50 * p; sd[nsell] = dayid[s]; nsell += 1
        if nbuy == 0 and nsell == 0: continue
        for m in range(s, e_):
            # 过期（当天收盘）
            q = 0
            while q < nbuy:
                if bd[q] != dayid[m]:
                    bp[q] = bp[nbuy - 1]; bs[q] = bs[nbuy - 1]; bd[q] = bd[nbuy - 1]; nbuy -= 1
                else: q += 1
            q = 0
            while q < nsell:
                if sd[q] != dayid[m]:
                    sp[q] = sp[nsell - 1]; ss[q] = ss[nsell - 1]; sd[q] = sd[nsell - 1]; nsell -= 1
                else: q += 1
            if nbuy == 0 and nsell == 0: break
            ib = -1; best_b = 1e300
            for q in range(nbuy):
                if h[m] >= bp[q] and bp[q] < best_b: best_b = bp[q]; ib = q
            iss = -1; best_s = -1e300
            for q in range(nsell):
                if l[m] <= sp[q] and sp[q] > best_s: best_s = sp[q]; iss = q
            if ib < 0 and iss < 0: continue
            if ib >= 0 and iss >= 0:
                if abs(bp[ib] - o[m]) <= abs(o[m] - sp[iss]): iss = -1
                else: ib = -1
            if ib >= 0:
                d = 1; e = bp[ib] if o[m] < bp[ib] else o[m]; sl = bs[ib]
            else:
                d = -1; e = sp[iss] if o[m] > sp[iss] else o[m]; sl = ss[iss]
            nbuy = 0; nsell = 0
            cap = min(n, m + maxhold)
            mm, px, why = sim_x(o, h, l, m, cap, d, e, sl, 0.0, 5 * p, 15 * p, 1, isb_dummy, True)
            res[nr, 0] = m; res[nr, 1] = mm; res[nr, 2] = d; res[nr, 3] = e; res[nr, 4] = px; res[nr, 5] = why; nr += 1
            busy_until = mm
            break
    return res[:nr]


def X22884(D, c):   # LBS
    B = bars(D, H); P = tf_pts(B, "H1"); hr = srv_hour(B["t"])
    hourok = (hr == 10) | (hr == 11) | (hr == 12)
    r = _lbs_loop(D["o"], D["h"], D["l"], B["first"], srv_day(D["t"]), hourok, B["o"], B["h"], B["l"], nz(P),
                  MAXHOLD_MIN, np.zeros(1, np.bool_))
    return [rec(D, "mt5_22884_LBS", c, "H1", int(a), int(b), int(d), e, px, int(w)) for a, b, d, e, px, w in r]


# ---------- 19940 SAR RSI MTS ----------
def X19940(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); o, cl = B["o"], B["c"]
    pre, post = psar_pre(B["h"], B["l"], 0.05, 0.5)
    sar_cur = pre; sar_prev = shf(post); r_cur = rsi_open(cl, o, 14); r_prev = shf(rsi_mt5(cl, 14))
    with np.errstate(invalid="ignore"):
        bu = (sar_prev < o) & (sar_prev < sar_cur) & (r_cur > 50) & (r_cur > r_prev)
        se = (sar_prev > o) & (sar_prev > sar_cur) & (r_cur < 50) & (r_cur < r_prev)
    entK = np.where(bu, 1, np.where(se, -1, 0)); entK[:20] = 0
    z = np.zeros(len(entK), bool)
    return engine(D, B, entK, z, z, stK(P, 10, 40, 15, 5), c, "mt5_19940_SAR_RSI_MTS", "H1", kind=2)


# ---------- 20752 Bands 2 ----------
@njit(cache=False)
def _bands2_loop(o, h, l, first, ok, U, Lw, Pb, maxhold, isb_dummy):
    n = len(o); nb = len(first); res = np.zeros((nb, 6)); nr = 0
    for k in range(20, nb):
        if not ok[k]: continue
        s = first[k]; e_ = first[k + 1] if k + 1 < nb else n; p = Pb[k - 1]
        bp = U[k]; sv = Lw[k]
        for m in range(s, e_):
            tb = h[m] >= bp; ts_ = l[m] <= sv
            if not (tb or ts_): continue
            if tb and ts_:
                if abs(bp - o[m]) <= abs(o[m] - sv): ts_ = False
                else: tb = False
            if tb:
                d = 1; e = bp if o[m] < bp else o[m]; sl = Lw[k]; tp = bp + 21 * p
            else:
                d = -1; e = sv if o[m] > sv else o[m]; sl = U[k]; tp = sv - 21 * p
            cap = min(n, m + maxhold)
            mm, px, why = sim_x(o, h, l, m, cap, d, e, sl, tp, 15 * p, 5 * p, 1, isb_dummy, True)
            res[nr, 0] = m; res[nr, 1] = mm; res[nr, 2] = d; res[nr, 3] = e; res[nr, 4] = px; res[nr, 5] = why; nr += 1
            break
    return res[:nr]


def X20752(D, c):   # Bands 2（只测第一档）
    B = bars(D, H); P = tf_pts(B, "H1"); o = B["o"]
    _, U, Lw = bands_open(B["c"], o, 15, 2.0); hr = srv_hour(B["t"])
    with np.errstate(invalid="ignore"):
        ok = (hr >= 4) & (hr < 18) & (U > o) & (o > Lw) & np.isfinite(P)
    r = _bands2_loop(D["o"], D["h"], D["l"], B["first"], ok, nz(U), nz(Lw), nz(P), MAXHOLD_MIN, np.zeros(1, np.bool_))
    return [rec(D, "mt5_20752_Bands2", c, "H1", int(a), int(b), int(d), e, px, int(w)) for a, b, d, e, px, w in r]


# ---------- 19166 HarVesteR ----------
def X19166(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); h, cl = B["h"], B["c"]
    m1 = sma(cl, 50); m2 = sma(cl, 100); mac = ema(cl, 12) - ema(cl, 24); mx6 = rmax(mac, 6); hh6 = rmax(h, 6)
    with np.errstate(invalid="ignore"):
        se = (cl - 10 * P < m1) & (cl - 10 * P < m2) & (mac < 0) & (mx6 > 0) & (cl > m2)
    se[:110] = False
    o, hm, lm = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    for j in np.flatnonzero(se):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        e = o[s]; sl = hh6[j]; r = sl - e
        if not (r > 0): continue
        tgt = e - 2.0 * r
        hit = np.flatnonzero(cl[j + 1:] < tgt)
        cap = first[j + 1 + hit[0] + 1] if (len(hit) and j + 1 + hit[0] + 1 < nb) else n
        cap = min(cap, s + MAXHOLD_MIN, n)
        if cap <= s: continue
        m, px, why = sim(o, hm, lm, s, cap, -1, e, sl, 0.0, 0.0, 0, False)
        out.append(rec(D, "mt5_19166_HarVesteR", c, "H1", s, m, -1, e, px, why)); free_at = m if why == 0 else m + 1
    return out


# ---------- 1096 Exp_XMACD ----------
def X1096(D, c):
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); m, sgl = xmacd(B)
    bo, bc, so, sc = cross_flags(m, sgl)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1096_ExpXMACD", "H4", 13)


# ---------- 1253 Exp_GG-RSI-CCI ----------
def X1253(D, c):
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); col = gg_rsi_cci(B); pc = shf(col)
    with np.errstate(invalid="ignore"):
        bo = (col == 2) & (pc != 2); so = (col == 0) & (pc != 0)
        bc = (col == 0) | (col == 1); sc = (col == 2) | (col == 1)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1253_ExpGGRSICCI", "H4", 8 + 21 + 4)


# ---------- 20492 TrueSort_1100 ----------
def X20492(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); o, cl = B["o"], B["c"]
    ns = (10, 20, 50, 100, 200)
    E0 = [ema_open(cl, o, n) for n in ns]          # 第 k 根开盘那一刻（shift 0）
    E1 = [shf(ema(cl, n)) for n in ns]             # 第 k−1 根（shift 1）
    ad, _, _ = adx_open(B["h"], B["l"], cl, o, 24)
    with np.errstate(invalid="ignore"):
        bull0 = (E0[0] > E0[1]) & (E0[1] > E0[2]) & (E0[2] > E0[3]) & (E0[3] > E0[4])
        bull1 = (E1[0] > E1[1]) & (E1[1] > E1[2]) & (E1[2] > E1[3]) & (E1[3] > E1[4])
        bear0 = (E0[0] < E0[1]) & (E0[1] < E0[2]) & (E0[2] < E0[3]) & (E0[3] < E0[4])
        bear1 = (E1[0] < E1[1]) & (E1[1] < E1[2]) & (E1[2] < E1[3]) & (E1[3] < E1[4])
        ob = (ad > 20) & bull0 & bull1; os_ = (ad > 20) & bear0 & bear1
        cb = (E0[0] <= E0[1]) | (E0[1] <= E0[2]) | (E0[2] <= E0[3]) | (E0[3] <= E0[4])
        cs = (E0[0] >= E0[1]) | (E0[1] >= E0[2]) | (E0[2] >= E0[3]) | (E0[3] >= E0[4])
    entK = np.where(ob, 1, np.where(os_, -1, 0)); entK[:220] = 0
    return engine(D, B, entK, cb, cs, stK(P, 50, 150, 5, 1), c, "mt5_20492_TrueSort1100", "H1", kind=2)


# ---------- 22138 EA Close ----------
def X22138(D, c):
    B = bars(D, H); P = tf_pts(B, "H1"); cc = cci(B, 14); main, _ = stoch(B, 5, 3, 3)
    wp = (B["h"] + B["l"] + 2 * B["c"]) / 4
    with np.errstate(invalid="ignore"):
        bu = (cc < -120) & (main < 30) & (B["o"] > wp)
        se = (cc > 120) & (main > 70) & (B["c"] < wp)
    ent = np.where(bu, 1, np.where(se, -1, 0)); ent[:20] = 0
    return run_book2(D, B, ent, se & ~bu, bu, stopsP(P, 35, 75, 0), 0, c, "mt5_22138_EAClose", "H1", overlap=True)


# ---------- 1459 Exp_MBKAsctrend3 ----------
def X1459(D, c):
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); up, dn = mbkasctrend3(B)
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, c, "mt5_1459_ExpMBKAsctrend3", "H4", 77 + 4)


# ---------- 2035 Exp_BlauTSStochastic ----------
def X2035(D, c):
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); ind = blau_ts_stoch(B)
    bo, bc, so, sc = twist_flags(ind)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_2035_ExpBlauTSStochastic", "H4", 4)


# ---------- 11213 Exp_HullTrend ----------
def X11213(D, c):
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); hma, sgl = hulltrend(B)
    bo, bc, so, sc = cross_flags(hma, sgl)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_11213_ExpHullTrend", "H4", 28)


# ---------- 1363 Exp_CorrectedAverage ----------
def X1363(D, c):
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); ca = corrected_average(B); cl = B["c"]
    with np.errstate(invalid="ignore"):
        lv = 30 * P
        up = cl > ca + lv; dn = cl < ca - lv
        bo = up & (shf(cl) <= shf(ca) + lv); so = dn & (shf(cl) >= shf(ca) - lv)
    return exp_net(D, B, bo, dn, so, up, P, c, "mt5_1363_ExpCorrectedAverage", "H4", 16)


# ---------- 1296 Exp_ColorNonLagDotMACD ----------
def X1296(D, c):
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); m, sgl = color_nonlagdot_macd(B)
    bo, bc, so, sc = cross_flags(m, sgl)
    return exp_net(D, B, bo, bc, so, sc, P, c, "mt5_1296_ExpColorNonLagDotMACD", "H4", 336)


FUNCS = [X71467, X17156, X21523, X2164, X20886, X18222, X77691, X19469, X22884, X19940, X20752, X19166,
         X1096, X1253, X20492, X22138, X1459, X2035, X11213, X1363, X1296]
