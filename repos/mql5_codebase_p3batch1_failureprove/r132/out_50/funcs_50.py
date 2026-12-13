# -*- coding: utf-8 -*-
"""第 50 批：list_50.json 里能翻成规则的 EA（第三阶段：粗筛误排除后复查的「马丁/网格/工具/多品种/机器学习/画线」类）。
规则见 rules_50.md，25 个的去留见 triage_50.json。
自定义指标（DeMark lines、TMA、Standard Deviation smoothing）和 MT5 内置指标都翻成函数；
rsi_mt5 / wpr_mt5 / ema_from / trix_mt5 / sim_ts 照抄第 37、47 批，保持各批一致。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效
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
def srv_hm(t): return ((np.asarray(t) + SRV) // MIN) % 1440
def srv_dow(t): return ((np.asarray(t) + SRV) // DAY + 4) % 7       # 0=周日 … 6=周六（1970-01-01 是周四）


# =====================================================================================
# 1 分钟逐笔模拟（带 barabashkakvn 式移动止损）
# =====================================================================================
@njit(cache=False)
def sim_gen(o, h, l, s, cap, d, e, sl, tp, ts, st, kind, isb, skipfirst):
    """kind 0：无移动止损；1：逐 tick（先查止损止盈，再用本分钟最高/最低：价−开仓 > TS+Step 且 止损 < 价−(TS+Step) → 止损 = 价−TS）；
    2：只在每根 K 线开盘那一分钟用开盘价做同样的判断（源码只在新 K 线调用 Trailing()），先改止损再查本分钟。
    skipfirst：挂单成交那一分钟只认止损。返回 (出场分钟, 出场价, 原因)。"""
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
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if kind == 1 and e - l[m] > ts + st and (sl > l[m] + ts + st or sl == 0): sl = l[m] + ts
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def _isb(D, B):
    z = np.zeros(len(D["o"]), np.bool_); z[B["first"]] = True; return z


def engine(D, B, entK, exLK, exSK, stopsK, c, ea, tf, kind=0, rev=True, overlap=False, maxhold=MAXHOLD_MIN):
    """按「第 k 根开盘执行」的口径：entK[k]=±1 在第 k 根开盘进场；exLK[k]/exSK[k] 在第 k 根开盘平多/平空（先平后开）。
    stopsK(k, d, e) → (止损价, 止盈价, TS, Step)，返回非有限值表示这次不开。
    rev=True：同一开盘先平反向仓再开新仓（平仓那一分钟可以进）；rev=False：第 k 根开盘时必须已经空仓（源码先数持仓再平仓）。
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
        m, px, why = sim_gen(o, h, l, s, cap, d, o[s], sl, tp, ts, st, kind, isb, False)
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


def toK(x):
    """第 j 根收盘的标志 → 第 j+1 根开盘执行。"""
    x = np.asarray(x)
    return np.r_[np.zeros(1, x.dtype), x[:-1]]


def tf_pts(B, tf):
    return atr(B, 14) / PTS[tf]


# =====================================================================================
# MT5/MT4 内置指标
# =====================================================================================
@njit(cache=False)
def rsi_mt5(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前为 0。（MT4 iRSI 同一算法）"""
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
def adx_mt5(h, l, c, n):
    """MT5 ADX.mq5：+DM/−DM 取较大者（相等都置 0），除以 TR×100，EMA(α=2/(n+1)) 平滑得 +DI/−DI；
    DX = 100|+DI−−DI|/(+DI+−DI)（和为 0 时 0），ADX = DX 的同样 EMA。第 0 根全为 0。返回 (ADX, +DI, −DI)。"""
    m = len(c); pdi = np.zeros(m); mdi = np.zeros(m); ad = np.zeros(m); pr = 2.0 / (n + 1.0)
    for i in range(1, m):
        tp = h[i] - h[i - 1]; tn = l[i - 1] - l[i]
        if tp < 0: tp = 0.0
        if tn < 0: tn = 0.0
        if tp > tn: tn = 0.0
        elif tp < tn: tp = 0.0
        else:
            tp = 0.0; tn = 0.0
        tr = max(abs(h[i] - l[i]), abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
        pd_ = 100.0 * tp / tr if tr != 0 else 0.0
        nd_ = 100.0 * tn / tr if tr != 0 else 0.0
        pdi[i] = pd_ * pr + pdi[i - 1] * (1 - pr)
        mdi[i] = nd_ * pr + mdi[i - 1] * (1 - pr)
        s = pdi[i] + mdi[i]
        dx = 100.0 * abs(pdi[i] - mdi[i]) / s if s != 0 else 0.0
        ad[i] = dx * pr + ad[i - 1] * (1 - pr)
    return ad, pdi, mdi


def ema_from(x, n, begin=0):
    """MT5 ExponentialMAOnBuffer(begin)：buffer[begin]=price[begin]，之后 EMA 递推，之前为 0。"""
    x = np.asarray(x, float); y = np.zeros(len(x)); a = 2.0 / (n + 1)
    if begin >= len(x): return y
    y[begin:] = pd.Series(x[begin:]).ewm(alpha=a, adjust=False).mean().to_numpy()
    return y


def trix_mt5(x, n):
    """MT5 TRIX.mq5：三重 EMA（第二级从 n−1、第三级从 2n−2 起算），TRIX = (E3 − E3[−1]) / E3[−1]，3n−2 根之前为 NaN。"""
    e1 = ema_from(x, n, 0); e2 = ema_from(e1, n, n - 1); e3 = ema_from(e2, n, 2 * n - 2)
    p = shf(e3); t = (e3 - p) / np.where(p == 0, np.nan, p); t[:3 * n - 2] = np.nan
    return t


def ac_ind(B):
    """AO = SMA5(中价) − SMA34(中价)；AC = AO − SMA5(AO)。"""
    md = (B["h"] + B["l"]) / 2; ao = sma(md, 5) - sma(md, 34); return ao - sma(ao, 5)


def alligator(B):
    """Alligator：SMMA(中价) 13/8/5，右移 8/5/3（第 j 根的值 = 第 j−shift 根算出的 SMMA）。返回 (颚, 齿, 唇)。"""
    md = (B["h"] + B["l"]) / 2
    return shf(smma(md, 13), 8), shf(smma(md, 8), 5), shf(smma(md, 5), 3)


def fractals_mt5(B):
    """MT5 Fractals.mq5：上分形 第 i 根 high > 右边两根（更新的）且 ≥ 左边两根；下分形对称。要等右边 2 根收盘才确认。"""
    h, l = B["h"], B["l"]
    hn1 = np.r_[h[1:], np.nan]; hn2 = np.r_[h[2:], np.nan, np.nan]
    ln1 = np.r_[l[1:], np.nan]; ln2 = np.r_[l[2:], np.nan, np.nan]
    with np.errstate(invalid="ignore"):
        up = (h > hn1) & (h > hn2) & (h >= shf(h, 1)) & (h >= shf(h, 2))
        dn = (l < ln1) & (l < ln2) & (l <= shf(l, 1)) & (l <= shf(l, 2))
    return up, dn


def stoch_ema_signal(B, k, d, slw):
    """iStochastic(…, MODE_EMA)：主线同 eng.stoch（slowing 求和比），信号线 = 主线的 EMA(d)。"""
    main, _ = stoch(B, k, d, slw)
    sig = pd.Series(main).ewm(span=d, adjust=False).mean().to_numpy()
    return main, sig


def stddev_mt5(x, n):
    """MT5 StdDev（SMA 法）：sqrt(Σ(x−SMA)²/n)。"""
    return pd.Series(x).rolling(n).std(ddof=0).to_numpy()


# =====================================================================================
# 自定义指标
# =====================================================================================
def tma_ind(x, length=30):
    """1456 TMA.mq5（Matias Romeo）：m = ceil(L/2)；权重循环 weights[i]=i+1、weights[m−i−1]=i+1 后写覆盖前写，
    结果是两头大中间小的 V 形（L=30：15,14,…,8,…,14,15），divisor = 权重和。
    TMA[bar] = Σ price[bar−m+n]·w[n] / divisor（n=0..m−1，只用到 bar−m..bar−1，不含本根）；前 m 根为空。"""
    m = int(np.ceil(length / 2.0)); w = np.zeros(m)
    for i in range(m):
        w[i] = i + 1; w[m - i - 1] = i + 1
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if len(x) <= m: return out
    W = np.lib.stride_tricks.sliding_window_view(x, m)      # W[t] = x[t..t+m−1]
    out[m:] = (W[:len(x) - m] @ w) / w.sum()
    return out


@njit(cache=False)
def _demark_k(o, h, l, c, showbars):
    """8296 DeMark lines.mq4（GreenDog v2.3，LevDP=2，qSteps=1，BackStep=0）买卖箭头缓冲（2、3）。
    返回 buy[j]/sell[j]：在第 j+1 根开盘重算指标时，第 j 根（shift 1）上有没有箭头。"""
    n = len(c); buy = np.zeros(n, np.bool_); sell = np.zeros(n, np.bool_)
    tdh = np.zeros(n, np.bool_); tdl = np.zeros(n, np.bool_)
    for i in range(2, n - 2):
        if h[i] >= h[i - 2] and h[i] > h[i + 2] and h[i] >= h[i - 1] and h[i] > h[i + 1]: tdh[i] = True
        if l[i] <= l[i - 2] and l[i] < l[i + 2] and l[i] <= l[i - 1] and l[i] < l[i + 1]: tdl[i] = True
    H1 = -1; H2 = -1; foundH = True; qH = 0.0
    L1 = -1; L2 = -1; foundL = True; qL = 0.0
    for j in range(4, n):
        lim = j + 1 - (showbars - 2)
        # ---- 下降趋势线（买）
        if tdh[j - 2] and H1 != j - 2:
            H1 = j - 2; H2 = -1
            for i in range(H1 - 1, -1, -1):
                if i < lim: break
                if tdh[i] and h[i] > h[H1]:
                    H2 = i; break
            foundH = H2 < 0
            if H2 >= 0:
                qH = (h[H2] - h[H1]) / (H1 - H2)
                for i in range(H1, j):
                    t = h[H2] - qH * (i - H2)
                    if c[i] > t and (c[i - 1] < c[i - 2] or o[i] > t or 2 * c[i - 1] - l[i - 1] < t):
                        foundH = True; break
        if H1 >= 0 and H2 >= lim and not foundH:
            t = h[H2] - qH * (j - H2)
            if c[j] > t and (c[j - 1] < c[j - 2] or o[j] > t or 2 * c[j - 1] - l[j - 1] < t):
                buy[j] = True; foundH = True
        # ---- 上升趋势线（卖）
        if tdl[j - 2] and L1 != j - 2:
            L1 = j - 2; L2 = -1
            for i in range(L1 - 1, -1, -1):
                if i < lim: break
                if tdl[i] and l[i] < l[L1]:
                    L2 = i; break
            foundL = L2 < 0
            if L2 >= 0:
                qL = (l[L1] - l[L2]) / (L1 - L2)
                for i in range(L1, j):
                    t = l[L2] + qL * (i - L2)
                    if c[i] < t and (c[i - 1] > c[i - 2] or o[i] < t or 2 * c[i - 1] - h[i - 1] > t):
                        foundL = True; break
        if L1 >= 0 and L2 >= lim and not foundL:
            t = l[L2] + qL * (j - L2)
            if c[j] < t and (c[j - 1] > c[j - 2] or o[j] < t or 2 * c[j - 1] - h[j - 1] > t):
                sell[j] = True; foundL = True
    return buy, sell


def demark_lines(B, showbars=3000):
    return _demark_k(B["o"], B["h"], B["l"], B["c"], showbars)


def stddev_smoothing(B, period=46):
    """23139 Standard_Deviation_smoothing.mq5：iStdDev(period, SMA, 收盘)，前 period−1 根置 0，再 SimpleMAOnBuffer(3)。"""
    sd = nz(stddev_mt5(B["c"], period)); sd[:period - 1] = 0.0
    out = sma(sd, 3); return out


# =====================================================================================
# 各 EA
# =====================================================================================
def X1640(D, c):
    """Exp_CandleTrend（mt5 1640，H4）。"""
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); o, cl = B["o"], B["c"]
    up = (o < cl).astype(int) - (o > cl).astype(int)
    cnt = up + shf(up, 1) + shf(up, 2)
    bull = cnt == 3; bear = cnt == -3; bull[:5] = False; bear[:5] = False
    ent = toK(np.where(bull, 1, np.where(bear, -1, 0)))
    return engine(D, B, ent, toK(bear), toK(bull), stK(P, 100, 200), c, "mt5_1640_Exp_CandleTrend", "H4")


def X1456(D, c):
    """Exp_TMA（mt5 1456，H4）。"""
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); cl = B["c"]; T = tma_ind(cl, 30); lv = 30 * P
    pc, pT = shf(cl), shf(T)
    with np.errstate(invalid="ignore"):
        upS = cl > T + lv; dnS = cl < T - lv
        bo = upS & (pc <= pT + lv); so = dnS & (pc >= pT - lv)
    bo[:20] = False; so[:20] = False
    ent = toK(np.where(bo, 1, np.where(so, -1, 0)))
    return engine(D, B, ent, toK(dnS), toK(upS), stK(P, 100, 200), c, "mt5_1456_Exp_TMA", "H4")


def X165(D, c):
    """Dual Trix / tootrix（mt5 165，H1）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); t = trix_mt5((B["h"] + B["l"]) / 2, 9)
    t0, t1, t2 = shf(t, 2), shf(t, 1), t
    with np.errstate(invalid="ignore"):
        buy = (t0 > t1) & (t1 < t2) & (t2 > t1); sell = (t0 < t1) & (t1 > t2) & (t2 < t1)
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0)))
    z = np.zeros(len(ent), bool)
    return engine(D, B, ent, z, z, stK(P, 50, 150), c, "mt5_165_DualTrix", "H1")


def X8214(D, c):
    """Polish Layer（mt4 8214，M15）。"""
    B = bars(D, 15 * MIN); P = tf_pts(B, "M15"); cl = B["c"]
    r = rsi_mt5(cl, 14); r9 = shf(sma(r, 9)); r45 = shf(sma(r, 45))
    p45 = shf(lwma(cl, 45)); p9 = shf(sma(cl, 9))
    mn, sg = stoch_ema_signal(B, 5, 3, 3); dm = demarker(B, 14); w = wpr_mt5(B["h"], B["l"], cl, 14)
    pm, ps, pdm, pw = shf(mn), shf(sg), shf(dm), shf(w)
    with np.errstate(invalid="ignore"):
        lg = (p9 > p45) & (r9 > r45); stt = (p9 < p45) & (r9 < r45)
        buy = lg & (pm < 19) & (mn >= 19) & (pm < ps) & (mn >= sg) & (pdm < 0.35) & (dm >= 0.35) & (pw < -81) & (w >= -81)
        sell = stt & (pm > 81) & (mn <= 81) & (pm > ps) & (mn <= sg) & (pdm > 0.63) & (dm <= 0.63) & (pw > -19) & (w <= -19)
    buy[:100] = False; sell[:100] = False
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0))); z = np.zeros(len(ent), bool)
    return engine(D, B, ent, z, z, stK(P, 7777, 17), c, "mt4_8214_PolishLayer", "M15")


def X21511(D, c):
    """CCI and Martin（mt5 21511，H1）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); o, cl = B["o"], B["c"]; x = cci(B, 27)
    c0, c1, c2, c3 = x, shf(x, 1), shf(x, 2), shf(x, 3)
    o1, cl1, o2, cl2 = shf(o, 1), shf(cl, 1), shf(o, 2), shf(cl, 2)
    with np.errstate(invalid="ignore"):
        buy = (c1 < 5) & (c2 < c3) & (c1 < c2) & (c0 > c1) & (o2 > cl2) & (o1 > cl1) & (o < cl) & (o1 < cl)
        sell = (c1 > -5) & (c2 > c3) & (c1 > c2) & (c0 < c1) & (o2 < cl2) & (o1 < cl1) & (o > cl) & (o1 > cl)
    buy[:40] = False; sell[:40] = False
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0))); z = np.zeros(len(ent), bool)
    return engine(D, B, ent, z, z, stK(P, 20, 50, 5, 15), c, "mt5_21511_CCIandMartin", "H1", kind=1)


@njit(cache=False)
def sim_sar(o, h, l, s, cap, d, e, sl, tp, first, q, sarK, trd):
    """18255 的 SarTrailingStop：每根新 K 线开盘（first[q]）用上一根的 SAR（sarK[q]）和开盘价：
    多单 止损 < SAR 且 SAR < 价 − trd → 止损 = SAR；空单对称（止损 > SAR 且 SAR > 价 + trd）。成交那一分钟只认止损。"""
    nb = len(first)
    for m in range(s, cap):
        while q < nb and first[q] < m: q += 1
        if q < nb and first[q] == m and m > s:
            sr = sarK[q]; p = o[m]
            if d > 0:
                if sl < sr and sr < p - trd: sl = sr
            else:
                if sl > sr and sr > p + trd: sl = sr
        fst = m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or fst) else o[m]), 1
            if (not fst) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or fst) else o[m]), 1
            if (not fst) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X18255(D, c):
    """RSI and Bollinger Bands（mt5 18255，H4：源码注释里的 set 文件是 eurusd4h）。"""
    B = bars(D, 4 * H); P = tf_pts(B, "H4"); cl = B["c"]; first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    r = rsi_mt5(cl, 8); _, bu, bl = bands(r, 14, 1.0)
    fu, fd = fractals_mt5(B)
    sar = psar(B["h"], B["l"], 0.003, 0.2); sarK = np.r_[np.nan, sar[:-1]]
    out = []
    lo30 = np.flatnonzero(r < 30); hi70 = np.flatnonzero(r > 70)
    for d in (1, -1):
        j = 40
        while j < nb - 1:
            fr = j - 2
            if d > 0:
                ok = fu[fr] and r[j] > bu[j] and cl[j] < B["h"][fr]
            else:
                ok = fd[fr] and r[j] < bl[j] and cl[j] > B["l"][fr]
            if not ok or not np.isfinite(P[j]):
                j += 1; continue
            s0 = first[j + 1]
            op = (B["h"][fr] + 15 * P[j]) if d > 0 else (B["l"][fr] - 15 * P[j])
            if (d > 0 and o[s0] >= op) or (d < 0 and o[s0] <= op):     # 挂单价已经在价格另一边：下单失败
                j += 1; continue
            arr = lo30 if d > 0 else hi70; q = np.searchsorted(arr, j)
            k = arr[q] if q < len(arr) else nb                         # 第 k 根 RSI 越界：下一根开盘删单、重置标志
            dt = first[k + 1] if k + 1 < nb else n
            if dt > s0:
                seg = (h[s0:dt] >= op) if d > 0 else (l[s0:dt] <= op)
                if seg.any():
                    m0 = s0 + int(np.argmax(seg))
                    e = max(op, o[m0]) if d > 0 else min(op, o[m0])
                    sl = op - d * 135 * P[j]; tp = op + d * 50 * P[j]
                    cap = min(m0 + MAXHOLD_MIN, n)
                    qb = int(np.searchsorted(first, m0, "right"))
                    m, px, why = sim_sar(o, h, l, m0, cap, d, e, sl, tp, first, qb, sarK, 10 * P[j])
                    out.append(rec(D, "mt5_18255_RSIandBB", c, "H4", m0, m, d, e, px, why))
            j = k + 1
    return sorted(out, key=lambda x: (x["s"], x["d"]))


def X22678(D, c, lev=20):
    """ScalpWiz 9001（mt5 22678，H1，只测第一档 10 点的止损单）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]; first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    _, bu, bl = bands(cl, 20, 2.0); out = []
    with np.errstate(invalid="ignore"):
        sig = np.where(cl - bu >= lev * P, -1, np.where(bl - cl >= lev * P, 1, 0))
    sig[:30] = 0
    for j in np.flatnonzero(sig):
        if j + 1 >= nb: break
        d = int(sig[j]); p = P[j]; s0 = first[j + 1]
        op = o[s0] + d * 10 * p; ex = min(s0 + 15, n)
        seg = (h[s0:ex] >= op) if d > 0 else (l[s0:ex] <= op)
        if not seg.any(): continue
        m0 = s0 + int(np.argmax(seg)); e = max(op, o[m0]) if d > 0 else min(op, o[m0])
        sl = op - d * 50 * p; tp = op + d * 50 * p
        m, px, why = sim_gen(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 5 * p, 15 * p, 1, np.zeros(1, np.bool_), True)
        out.append(rec(D, "mt5_22678_ScalpWiz9001", c, "H1", m0, m, d, e, px, why))
    return out


def X19459(D, c):
    """Bollinger Bands RSI（mt5 19459，H1；默认 Stoch 过滤，RSI 过滤关）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]
    m, b2u, b2l = bands(cl, 140, 2.0); _, b1u, b1l = bands(cl, 140, 1.0); _, b4u, b4l = bands(cl, 140, 4.0)
    eb = shf(b2u + (b1u - b2u) / 2); es = shf(b2l - (b2l - b1l) / 2)          # 1.5 倍标准差，取上一根（shift 1）
    cb = shf(b1u + (b4u - b1u) / 2); cs = shf(b1l - (b1l - b4l) / 2)          # 2.5 倍标准差
    st, _ = stoch(B, 20, 3, 3); pst = shf(st)
    with np.errstate(invalid="ignore"):
        buy = (cl <= es) & (pst < 5); sell = (cl >= eb) & (pst > 95)
        exl = cl >= cb; exs = cl <= cs
    buy[:150] = False; sell[:150] = False
    z = np.zeros(len(cl), bool); stp = stK(P, 200, 200)
    out = (engine(D, B, toK(np.where(buy, 1, 0)), toK(exl), z, stp, c, "mt5_19459_BollingerBandsRSI", "H1") +
           engine(D, B, toK(np.where(sell, -1, 0)), z, toK(exs), stp, c, "mt5_19459_BollingerBandsRSI", "H1"))
    return sorted(out, key=lambda x: (x["s"], x["d"]))


def X1104(D, c):
    """ArtificialIntelligence（mt5 1104，H1）：AC 感知器，权重 x1..x4 = 135,127,16,93（−100 后 35,27,−84,−7）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); a = ac_ind(B); first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    pc = 35 * a + 27 * shf(a, 7) - 84 * shf(a, 14) - 7 * shf(a, 21)
    out = []; pos = 0; e = 0.0; sl = 0.0; s = 0; ea = "mt5_1104_ArtificialIntelligence"
    isb = np.zeros(1, np.bool_)
    for k in range(70, nb):
        j = k - 1; p = P[j]; m0 = first[k]; px0 = o[m0]
        if not (np.isfinite(pc[j]) and np.isfinite(p)): continue
        buy = pc[j] > 0; sell = pc[j] < 0
        if (buy or sell) and pos != 0:
            if pos > 0 and px0 > sl + 2 * 85 * p:
                if sell:
                    out.append(rec(D, ea, c, "H1", s, m0, 1, e, px0, 0)); pos = -1; e = px0; s = m0; sl = px0 + 85 * p
                else:
                    sl = px0 - 85 * p
            elif pos < 0 and px0 < sl - 2 * 85 * p:
                if buy:
                    out.append(rec(D, ea, c, "H1", s, m0, -1, e, px0, 0)); pos = 0     # 源码买 Lots 只平掉空单（不反手）
                else:
                    sl = px0 + 85 * p
        elif pos == 0:
            if buy: pos = 1; e = px0; s = m0; sl = px0 - 85 * p
            elif sell: pos = -1; e = px0; s = m0; sl = px0 + 85 * p
        if pos != 0:
            cap = first[k + 1] if k + 1 < nb else n
            if m0 - s >= MAXHOLD_MIN:
                out.append(rec(D, ea, c, "H1", s, m0, pos, e, px0, 0)); pos = 0; continue
            m, px, why = sim_gen(o, h, l, m0, cap, pos, e, sl, 0.0, 0.0, 0.0, 0, isb, False)
            if why == 1:
                out.append(rec(D, ea, c, "H1", s, m, pos, e, px, why)); pos = 0
    return out


def X13315(D, c):
    """Well Martin（mt5 13315，H1）：多空必须和上一笔交替。"""
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]; first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    _, bu, bl = bands(cl, 84, 1.8); ad, _, _ = adx_mt5(B["h"], B["l"], cl, 40)
    pbu, pbl, pad = shf(bu), shf(bl), shf(ad)
    with np.errstate(invalid="ignore"):
        buy = (cl < pbl) & (pad < 45); sell = (cl > pbu) & (pad < 45)
    buy[:100] = False; sell[:100] = False
    out = []; free_at = 0; last = 0; isb = np.zeros(1, np.bool_)
    for j in np.flatnonzero(buy | sell):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        if buy[j] and last != 1: d = 1
        elif sell[j] and last != -1: d = -1
        else: continue
        p = P[j]; e = o[s]
        m, px, why = sim_gen(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 140 * p, e + d * 120 * p, 0.0, 0.0, 0, isb, False)
        out.append(rec(D, "mt5_13315_WellMartin", c, "H1", s, m, d, e, px, why))
        free_at = m if why == 0 else m + 1; last = d
    return out


def X22458(D, c):
    """RSI_Expert_v2.0（mt5 22458，H1）：每个信号单独开一笔（源码不查持仓）；Trailing() 定义了但没调用。"""
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]; r = rsi_mt5(cl, 21); pr = shf(r)
    f, s_ = sma(cl, 50), sma(cl, 200)
    with np.errstate(invalid="ignore"):
        buy = (r > 30) & (pr < 30) & (f > s_); sell = (r < 70) & (pr > 70) & (f < s_)
    buy[:210] = False; sell[:210] = False
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0))); z = np.zeros(len(ent), bool)
    return engine(D, B, ent, z, z, stK(P, 50, 50), c, "mt5_22458_RSIExpertV2", "H1", overlap=True)


def X19546(D, c):
    """EMA 6.12（mt5 19546，H1；实际是 SMA6/SMA54）：新 K 线开盘用 shift 0（只含开盘价）和 shift 1 判断交叉。"""
    B = bars(D, H); P = tf_pts(B, "H1"); o, cl = B["o"], B["c"]
    f, s_ = sma(cl, 6), sma(cl, 54)
    f0 = f + (o - cl) / 6; s0 = s_ + (o - cl) / 54          # 第 k 根开盘时的 shift 0：本根收盘价换成开盘价
    f1, s1 = shf(f), shf(s_)
    with np.errstate(invalid="ignore"):
        up = (s1 > f1) & (s0 < f0); dn = (s1 < f1) & (s0 > f0)
    up[:60] = False; dn[:60] = False
    ent = np.where(up, 1, np.where(dn, -1, 0))
    return engine(D, B, ent, dn, up, stK(P, 0, 10, 50, 5), c, "mt5_19546_EMA6_12", "H1", kind=2, rev=False)


def X72527(D, c):
    """Prime Quantum AI（mt5 72527，M15，默认「仅指标」模式）：ADX(14)>25 且 +DI>−DI 且 唇>齿>颚 → 多；反之空。"""
    B = bars(D, 15 * MIN); P = tf_pts(B, "M15"); first = B["first"]; nb = len(first)
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    ad, pdi, mdi = adx_mt5(B["h"], B["l"], B["c"], 14); jaw, teeth, lips = alligator(B)
    with np.errstate(invalid="ignore"):
        bull = (ad > 25) & (pdi > mdi) & (lips > teeth) & (teeth > jaw)
        bear = (ad > 25) & ~(pdi > mdi) & (lips < teeth) & (teeth < jaw)
    sig = np.where(bull, 1, np.where(bear, -1, 0)); sig[:40] = 0
    sigK = toK(sig)
    bid = np.repeat(np.arange(nb), np.diff(np.r_[first, n]))
    hm = srv_hm(t); dw = srv_dow(t)
    ok = (hm >= 120) & (hm < 1320) & (dw >= 1) & (dw <= 5)
    dirm = np.where(ok, sigK[bid], 0); cand = np.flatnonzero(dirm != 0)
    out = []; tt = 0; isb = np.zeros(1, np.bool_)
    while True:
        q = np.searchsorted(cand, tt)
        if q >= len(cand): break
        m0 = cand[q]; d = int(dirm[m0]); p = P[bid[m0] - 1]
        if not np.isfinite(p):
            tt = m0 + 1; continue
        e = o[m0]
        m, px, why = sim_gen(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, e - d * 100 * p, 0.0, 0.0, 0.0, 0, isb, False)
        out.append(rec(D, "mt5_72527_PrimeQuantumAI", c, "M15", m0, m, d, e, px, why))
        tt = m if why == 0 else m + 1
        if m >= n - 1: break
    return out


def X16918(D, c):
    """MACD Stochastic 2（mt5 16918，H1 图表，MACD 用 D1 含当天未完成那根）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); Bd = bars(D, DAY, SRV)
    o, hh, ll, cl = B["o"], B["h"], B["l"], B["c"]
    e12, e26 = ema(Bd["c"], 12), ema(Bd["c"], 26); M = e12 - e26
    di = np.searchsorted(Bd["t"], B["t"], "right") - 1
    ok = di >= 30
    dp = np.clip(di - 1, 0, None); dp2 = np.clip(di - 2, 0, None)
    a12, a26 = 2 / 13, 2 / 27
    m0 = (a12 * o + (1 - a12) * e12[dp]) - (a26 * o + (1 - a26) * e26[dp]); m1 = M[dp]; m2 = M[dp2]
    # Stoch(5,3,3) 主线在第 k 根开盘那一刻（本根 H=L=C=开盘价）
    H4p = shf(rmax(hh, 4)); L4p = shf(rmin(ll, 4))
    hh0 = np.maximum(H4p, o); ll0 = np.minimum(L4p, o)
    num0 = o - ll0; den0 = hh0 - ll0
    HH5, LL5 = rmax(hh, 5), rmin(ll, 5); num = cl - LL5; den = HH5 - LL5
    with np.errstate(invalid="ignore", divide="ignore"):
        st0 = 100 * (num0 + shf(num) + shf(num, 2)) / (den0 + shf(den) + shf(den, 2))
        buy = ok & (m0 < 0) & (m1 < 0) & (m2 < 0) & (m0 > m1) & (m1 < m2) & (st0 < 20)
        sell = ok & (m0 > 0) & (m1 > 0) & (m2 > 0) & (m0 < m1) & (m1 > m2) & (st0 > 80)
    buy[:20] = False; sell[:20] = False
    ent = np.where(buy, 1, np.where(sell, -1, 0)); z = np.zeros(len(ent), bool)
    return engine(D, B, ent, z, z, stK(P, 50, 50), c, "mt5_16918_MACDStochastic2", "H1", overlap=True)


def X20762(D, c):
    """Martingale（mt5 20762，原 M6，用 M5）：新 K 线开盘价离 SMA12(加权价，右移 3) 超过 5 点就顺势开。"""
    B = bars(D, 5 * MIN); P = tf_pts(B, "M5"); o = B["o"]
    ma0 = shf(sma((B["h"] + B["l"] + 2 * B["c"]) / 4, 12), 3)
    pP = shf(P)
    with np.errstate(invalid="ignore"):
        buy = o - ma0 > 5 * pP; sell = ma0 - o > 5 * pP
    buy[:30] = False; sell[:30] = False
    ent = np.where(buy, 1, np.where(sell, -1, 0)); z = np.zeros(len(ent), bool)
    return engine(D, B, ent, z, z, stK(P, 50, 50, 5, 5), c, "mt5_20762_Martingale", "M5", kind=2)


def X23210(D, c):
    """MACD No Sample（mt5 23210，H1）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); wp = (B["h"] + B["l"] + 2 * B["c"]) / 4
    ma_ = lwma(wp, 12); mn = ema(wp, 12) - ema(wp, 26); sg = sma(mn, 9)
    with np.errstate(invalid="ignore"):
        buy = (ma_ > shf(ma_)) & (mn < 0) & (mn > sg) & (shf(mn) < shf(sg)) & (np.abs(mn) > P)
        sell = (ma_ < shf(ma_)) & (mn > 0) & (mn < sg) & (shf(mn) > shf(sg)) & (np.abs(mn) > P)
    buy[:50] = False; sell[:50] = False
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0)))
    return engine(D, B, ent, toK(sell), toK(buy), stK(P, 0, 0, 25, 5), c, "mt5_23210_MACDNoSample", "H1", kind=2)


def X22550(D, c):
    """Three indicators（mt5 22550，原 M1，用 M5）。"""
    B = bars(D, 5 * MIN); o, cl = B["o"], B["c"]
    mn = ema(cl, 11) - ema(cl, 53); _, sg = stoch(B, 40, 23, 82); r = rsi_mt5(cl, 86)
    with np.errstate(invalid="ignore"):
        fc = np.sign(o - shf(o)); fm = -np.sign(mn - shf(mn)); fs = -np.sign(sg - 50); fr = -np.sign(r - 50)
        allv = np.vstack([fc, fm, fs, fr])
        buy = np.all(allv >= 0, axis=0); sell = np.all(allv <= 0, axis=0)
    both = buy & sell; buy &= ~both; sell &= ~both
    buy[:200] = False; sell[:200] = False
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0)))
    no = lambda k, d, e: (0.0, 0.0, 0.0, 0.0)
    return engine(D, B, ent, toK(sell), toK(buy), no, c, "mt5_22550_ThreeIndicators", "M5")


def X17386(D, c):
    """Trend_Catcher（mt5 17386，H1）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); cl = B["c"]
    sar = psar(B["h"], B["l"], 0.004, 0.2); e50, e200, e25 = ema(cl, 50), ema(cl, 200), ema(cl, 25)
    with np.errstate(invalid="ignore"):
        buy = (cl > sar) & (shf(cl) < shf(sar)) & (e50 > e200) & (cl > e25)
        sell = (cl < sar) & (shf(cl) > shf(sar)) & (e50 < e200) & (cl < e25)
    buy[:210] = False; sell[:210] = False
    dw = srv_dow(B["t"]); wk = (dw >= 1) & (dw <= 5)
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0))) * wk

    def st(k, d, e):
        j = k - 1; p = P[j]; dist = abs(e - sar[j])
        if not np.isfinite(dist) or dist <= 10 * p: return None
        dist = min(dist, 200 * p)
        return (e - d * dist, e + d * dist, 0.0, 0.0)
    return engine(D, B, ent, toK(sell), toK(buy), st, c, "mt5_17386_TrendCatcher", "H1", rev=False)


def X21299(D, c):
    """Auto ADX（mt5 21299，H1）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); ad, pdi, mdi = adx_mt5(B["h"], B["l"], B["c"], 14); pad = shf(ad)
    with np.errstate(invalid="ignore"):
        buy = (pdi > mdi) & (ad > 30) & (ad > pad); sell = (pdi < mdi) & (ad < 30) & (ad < pad)
        exl = (pdi < mdi) | (ad < pad); exs = (pdi > mdi) | (ad > pad)
    buy[:50] = False; sell[:50] = False
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0)))
    return engine(D, B, ent, toK(exl), toK(exs), stK(P, 50, 50, 5, 5), c, "mt5_21299_AutoADX", "H1", kind=1)


def X8296(D, c):
    """Demark Lines EA（mt4 8296，H1）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); buy, sell = demark_lines(B, 3000)
    both = buy & sell; buy = buy & ~both; sell = sell & ~both
    buy[:50] = False; sell[:50] = False
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0)))
    return engine(D, B, ent, toK(sell), toK(buy), stK(P, 30, 0), c, "mt4_8296_DemarkLinesEA", "H1")


def X21878(D, c):
    """Gordago EA（mt5 21878）：工作周期 M3、MACD 用 M12（含未完成那根）、Stoch 用 H1（含未完成那根）。"""
    o, h, l, cm = D["o"], D["h"], D["l"], D["c"]; n = len(o)
    B3 = bars(D, 3 * MIN); B12 = bars(D, 12 * MIN); Bh = bars(D, H); B5 = bars(D, 5 * MIN)
    f3 = B3["first"]; nb = len(f3); ml = np.r_[f3[1:], n] - 1          # 每根 M3 最后一分钟
    C3 = B3["c"]
    # M12 MACD（主线 = EMA12 − EMA26），未完成那根用当前价
    q = np.searchsorted(B12["first"], ml, "right") - 1; qp = np.clip(q - 1, 0, None)
    E12, E26 = ema(B12["c"], 12), ema(B12["c"], 26); M12 = E12 - E26
    a12, a26 = 2 / 13, 2 / 27
    mac0 = (a12 * C3 + (1 - a12) * E12[qp]) - (a26 * C3 + (1 - a26) * E26[qp]); mac1 = M12[qp]
    # H1 Stoch(5,3,3) 主线：未完成那根用到此刻为止的最高/最低和当前价
    r = np.searchsorted(Bh["first"], ml, "right") - 1
    hid = np.repeat(np.arange(len(Bh["first"])), np.diff(np.r_[Bh["first"], n]))
    chi = pd.Series(h).groupby(hid).cummax().to_numpy(); clo = pd.Series(l).groupby(hid).cummin().to_numpy()
    Hh, Lh, Ch = Bh["h"], Bh["l"], Bh["c"]
    H4p = shf(rmax(Hh, 4)); L4p = shf(rmin(Lh, 4))
    hi0 = np.maximum(chi[ml], H4p[r]); lo0 = np.minimum(clo[ml], L4p[r])
    num = Ch - rmin(Lh, 5); den = rmax(Hh, 5) - rmin(Lh, 5)
    rp, rp2 = np.clip(r - 1, 0, None), np.clip(r - 2, 0, None)
    sto1_full, _ = stoch(Bh, 5, 3, 3)
    with np.errstate(invalid="ignore", divide="ignore"):
        sto0 = 100 * ((C3 - lo0) + num[rp] + num[rp2]) / ((hi0 - lo0) + den[rp] + den[rp2])
        sto1 = sto1_full[rp]
        buy = (mac0 > mac1) & (mac1 < 0) & (sto0 < 37) & (sto0 > sto1)
        sell = (mac0 < mac1) & (mac1 > 0) & (sto0 > 96) & (sto0 < sto1)
    warm = np.searchsorted(ml, Bh["first"][min(40, len(Bh["first"]) - 1)])
    buy[:warm] = False; sell[:warm] = False
    a5 = atr(B5, 14) / PTS["M5"]; i5 = np.searchsorted(B5["first"], ml + 1, "right") - 2
    P3 = np.where(i5 >= 0, a5[np.clip(i5, 0, None)], np.nan)
    ent = toK(np.where(buy, 1, np.where(sell, -1, 0))); z = np.zeros(len(ent), bool)

    def st(k, d, e):
        p = P3[k - 1]
        if d > 0: return (e - 40 * p, e + 70 * p, 5 * p, 1 * p)
        return (e + 10 * p, e - 40 * p, 5 * p, 1 * p)
    return engine(D, B3, ent, z, z, st, c, "mt5_21878_GordagoEA", "M5", kind=1)


def X23139(D, c):
    """Flat Channel（mt5 23139，H1）：平滑标准差连续 4 次不升 = 横盘，最近 5 根高低点挂突破止损单。"""
    B = bars(D, H); P = tf_pts(B, "H1"); first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    sd = stddev_smoothing(B, 46)
    with np.errstate(invalid="ignore"):
        flat = (sd <= shf(sd, 1)) & (shf(sd, 1) <= shf(sd, 2)) & (shf(sd, 2) <= shf(sd, 3)) & (shf(sd, 3) <= shf(sd, 4))
    hi, lo = rmax(B["h"], 5), rmin(B["l"], 5)
    hr = ((B["t"] + SRV) // H) % 24
    ea = "mt5_23139_FlatChannel"; out = []; pend = {1: None, -1: None}; exits = []; last = 0
    isb = np.zeros(1, np.bool_)

    def resolve(t0, t1):
        while True:
            best = None
            for d in (1, -1):
                pd_ = pend[d]
                if pd_ is None: continue
                a = max(t0, pd_[3])
                if a >= t1: continue
                seg = (h[a:t1] >= pd_[0]) if d > 0 else (l[a:t1] <= pd_[0])
                if seg.any():
                    m0 = a + int(np.argmax(seg))
                    if best is None or m0 < best[0]: best = (m0, d)
            if best is None: return
            m0, d = best; op, sl, tp, _, p = pend[d]
            e = max(op, o[m0]) if d > 0 else min(op, o[m0])
            m, px, why = sim_gen(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 5 * p, 5 * p, 1, isb, True)
            out.append(rec(D, ea, c, "H1", m0, m, d, e, px, why)); exits.append(m)
            pend[1] = None; pend[-1] = None                       # 有新开仓 → 删掉所有挂单
            t0 = m0 + 1

    for j in range(60, nb - 1):
        T = first[j + 1]
        resolve(last, T); last = T
        if not flat[j]: continue
        p = P[j]; ht = hi[j] - lo[j]
        if not (np.isfinite(p) and np.isfinite(ht)): continue
        if not (15 * p < ht < 105 * p): continue
        if not (hr[j + 1] < 23): continue
        if not (o[T] > lo[j] and o[T] < hi[j]): continue
        npos = sum(1 for m in exits if m >= T)
        if npos >= 5: continue
        if pend[1] is None:
            pend[1] = (hi[j], lo[j], hi[j] + ht, T, p)
        elif pend[-1] is None:
            pend[-1] = (lo[j], hi[j], lo[j] - ht, T, p)
    resolve(last, n)
    return sorted(out, key=lambda x: (x["s"], x["d"]))


def X22870(D, c):
    """Bago EA（mt5 22870，H1）。"""
    B = bars(D, H); P = tf_pts(B, "H1"); first = B["first"]; nb = len(first)
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); ob, cb = B["o"], B["c"]
    ef, es = ema(cb, 5), ema(cb, 12); r = rsi_mt5(cb, 21); vf, vs = ema(cb, 144), ema(cb, 169)
    hr = ((B["t"] + SRV) // H) % 24
    RU = RD = EU = ED = TU = TD = False; RUt = RDt = EUt = EDt = 0
    pos = 0; e = sl = 0.0; s = 0; out = []; ea = "mt5_22870_BagoEA"; isb = np.zeros(1, np.bool_)

    def close(m, px, why):
        nonlocal pos
        out.append(rec(D, ea, c, "H1", s, m, pos, e, px, why)); pos = 0

    for k in range(200, nb):
        j = k - 1; T = first[k]; p = P[j]; px0 = o[T]
        if not np.isfinite(p): continue
        # ---- 状态寄存器（源码顺序）
        if r[j] > 50 and r[j - 1] < 50 and not RU: RU = True; RD = False
        RUt = RUt + 1 if RU else 0
        if RUt >= 2: RU = False
        if r[j] < 50 and r[j - 1] > 50 and not RD: RU = False; RD = True
        RDt = RDt + 1 if RD else 0
        if RDt >= 2: RD = False
        if ef[j] > es[j] and ef[j - 1] < es[j - 1] and not EU: EU = True; ED = False
        EUt = EUt + 1 if EU else 0
        if EUt >= 2: EU = False
        if ef[j] < es[j] and ef[j - 1] > es[j - 1] and not ED: EU = False; ED = True
        EDt = EDt + 1 if ED else 0
        if EDt >= 2: ED = False
        v1, v2 = vf[j], vs[j]
        if (cb[j] > v1 and cb[j] > v2) and (cb[j - 1] < v1 or cb[j - 1] < v2): TU = True; TD = False
        if (cb[j] < v1 and cb[j] < v2) and (cb[j - 1] > v1 or cb[j - 1] > v2): TU = False; TD = True
        if pos != 0 and T - s >= MAXHOLD_MIN: close(T, px0, 0)
        sess = (7 <= hr[k] <= 16) or (12 <= hr[k] <= 21) or hr[k] >= 23
        if sess:
            lsig = EU and RU and ((cb[j] >= v2 + 5 * p and cb[j] <= v2 + 120 * p and ob[j] < cb[j]) or cb[j] <= v2 - 5 * p)
            ssig = (not lsig) and ED and RD and ((cb[j] <= v2 - 5 * p and cb[j] >= v2 - 120 * p and ob[j] > cb[j]) or cb[j] >= v2 + 5 * p)
            if lsig or ssig:
                d = 1 if lsig else -1
                if pos == -d: close(T, px0, 0)
                if pos == 0: pos = d; e = px0; s = T; sl = px0 - d * 30 * p
            elif pos > 0:
                if ED or RD: close(T, px0, 0)
                elif TU:
                    if px0 >= v2 + 144 * p:
                        if sl < px0 - 30 * p: sl = px0 - 30 * p
                    elif px0 >= v2 + 89 * p:
                        if e < v2 + 89 * p: close(T, px0, 0)              # 第 2 次分批平仓位：按整单平
                        elif sl < px0 - 30 * p: sl = px0 - 30 * p
                    elif px0 >= v2 + 55 * p:
                        if e < v2 + 55 * p: close(T, px0, 0)              # 第 1 次分批平仓位：按整单平
                        elif sl < px0 - 30 * p: sl = px0 - 30 * p
                    elif sl < v2 - 5 * p: sl = v2 - 25 * p
                else:
                    if px0 >= v2 - 55 * p:
                        if sl < v2 - 75 * p: sl = v2 - 75 * p
                    elif px0 >= v2 - 89 * p:
                        if sl < v2 - 109 * p: sl = v2 - 109 * p
                    elif px0 >= v2 - 144 * p:
                        if sl < v2 - 164 * p: sl = v2 - 164 * p
            elif pos < 0:
                if EU or RU: close(T, px0, 0)
                elif TD:
                    if px0 <= v2 - 144 * p:
                        if sl > px0 + 30 * p: sl = px0 + 30 * p
                    elif px0 <= v2 - 89 * p:
                        if e > v2 - 89 * p: close(T, px0, 0)
                        elif sl > px0 + 30 * p: sl = px0 + 30 * p
                    elif px0 <= v2 - 55 * p:
                        if e > v2 - 55 * p: close(T, px0, 0)
                        elif sl > px0 + 30 * p: sl = px0 + 30 * p
                    elif sl > v2 + 25 * p: sl = v2 + 25 * p
                else:
                    if px0 <= v2 + 55 * p:
                        if sl > v2 + 75 * p: sl = v2 + 75 * p
                    elif px0 <= v2 + 89 * p:
                        if sl > v2 + 109 * p: sl = v2 + 109 * p
                    elif px0 <= v2 + 144 * p:
                        if sl > v2 + 164 * p: sl = v2 + 164 * p
        if pos != 0:
            cap = first[k + 1] if k + 1 < nb else n
            m, px, why = sim_gen(o, h, l, T, cap, pos, e, sl, 0.0, 0.0, 0.0, 0, isb, False)
            if why == 1: close(m, px, 1)
    return out


FUNCS = [X8296, X165, X8214, X21511, X18255, X22678, X19459, X1104, X13315, X22458, X19546, X72527, X16918,
         X20762, X23210, X22550, X22870, X17386, X21299, X1456, X21878, X23139, X1640]
