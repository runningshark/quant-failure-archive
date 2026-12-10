# -*- coding: utf-8 -*-
"""
第二十二轮：TradingView 社区的热门脚本，14 种指标、36 条只做多的日线规则（清单见《事先登记_第二十二轮.md》第 3 节）。
rules(O, C, H, L, V) 逐条给出 (指标, 规则名, 仓位)，仓位是 日期 × 币 的 0/1 矩阵：当天收盘后持有（1）还是空仓（0）。
每个指标按原脚本（Pine Script）的算法重写，参数用脚本的默认值；只用到当天收盘为止的数据。
Pine 里 nz(x[1]) 把前一根没有值当成 0 的地方，这里照样当成 0（比如 Coral Trend、OTT 的 VAR、AlphaTrend、Trend Magic、Range Filter 从 0 起算）。
要逐根递推的指标，遇到没有数据的日子从头再算（和第三、二十一轮相同）。
通用的函数（均线、RSI、MFI、真实波幅、回归线等）用第二十一轮的 zoo21.py。
"""
import math

import numpy as np
import pandas as pd

from zoo21 import ema, frame, hma, hold, hyst, linreg, mfi, rsi, sma, state, true_range, wilder, wma


def segs(ok):
    """一维布尔数组里连续为真的段：[(起, 止), ...]（止不含）。"""
    out, s = [], None
    for i, v in enumerate(ok):
        if v and s is None:
            s = i
        elif not v and s is not None:
            out.append((s, i))
            s = None
    if s is not None:
        out.append((s, len(ok)))
    return out


def per_seg(f, *xs):
    """逐列、逐段递推：每一段里所有输入都有值；f(若干一维数组) → 一维数组。"""
    out = np.full(xs[0].shape, np.nan)
    arrs = [x.values for x in xs]
    for j in range(xs[0].shape[1]):
        cols = [a[:, j] for a in arrs]
        ok = np.all([np.isfinite(c) for c in cols], axis=0)
        for a, b in segs(ok):
            out[a:b, j] = f(*[c[a:b] for c in cols])
    return frame(out, xs[0])


def std0(x, n):
    """Pine 的 ta.stdev（默认 biased，除以 n）。"""
    return x.rolling(n, min_periods=n).std(ddof=0)


def tr_pine(C, H, L):
    """Pine 的 ta.tr(true)：前一天收盘没有值时用 H − L。"""
    tr = true_range(C, H, L)
    return tr.where(C.shift(1).notna(), H - L)


# ---------------- 1 Squeeze Momentum [LazyBear] ----------------
def squeeze(C, H, L, bbmult, n=20, kcmult=1.5):
    basis = sma(C, n)
    dev = bbmult * std0(C, n)
    rangema = sma(true_range(C, H, L), n)
    sqz_on = ((basis - dev) > (basis - rangema * kcmult)) & ((basis + dev) < (basis + rangema * kcmult))
    hh, ll = H.rolling(n, min_periods=n).max(), L.rolling(n, min_periods=n).min()
    _, val = linreg(C - ((hh + ll) / 2.0 + sma(C, n)) / 2.0, n)
    return val, sqz_on


# ---------------- 2 QQE（RSI、平滑、QQE 因子） ----------------
def _qqe(r, dar):
    """QQE（glaz 的 MT4 版）：longband、shortband 是 RSI 均线两侧的追踪线；trend 在 RSI 均线穿过前一根 shortband 时变 1，
    前一根 longband 穿过 RSI 均线时变 −1（Pine 的 cross 两个方向都算）。"""
    T = len(r)
    LB, SB = np.full(T, np.nan), np.full(T, np.nan)
    out = np.zeros(T)
    trend = 1

    def cross(x0, y0, x1, y1):
        return (x0 > y0 and x1 <= y1) or (x0 < y0 and x1 >= y1)

    for t in range(T):
        nl, ns = r[t] - dar[t], r[t] + dar[t]
        LB[t] = max(LB[t - 1], nl) if (t >= 1 and r[t - 1] > LB[t - 1] and r[t] > LB[t - 1]) else nl
        SB[t] = min(SB[t - 1], ns) if (t >= 1 and r[t - 1] < SB[t - 1] and r[t] < SB[t - 1]) else ns
        if t >= 2:
            if cross(r[t], SB[t - 1], r[t - 1], SB[t - 2]):
                trend = 1
            elif cross(LB[t - 1], r[t], LB[t - 2], r[t - 1]):
                trend = -1
        out[t] = trend
    return out


def qqe(C, n, sf, q):
    rs = rsi(C, n)
    rsima = ema(rs, sf)
    wp = 2 * n - 1
    dar = ema(ema((rsima.shift(1) - rsima).abs(), wp), wp) * q
    return per_seg(_qqe, rsima, dar), rsima


# ---------------- 3 Range Filter（DonovanWall 原作，guikroth 版） ----------------
def _range_filter(x, r):
    T = len(x)
    pos = np.zeros(T)
    filt = np.nan
    up = dn = 0
    cond = 0
    for i in range(T):
        p = filt if filt == filt else 0.0
        f = (p if x[i] - r[i] < p else x[i] - r[i]) if x[i] > p else (p if x[i] + r[i] > p else x[i] + r[i])
        if i > 0 and filt == filt:
            if f > filt:
                up, dn = up + 1, 0
            elif f < filt:
                up, dn = 0, dn + 1
        if i > 0:
            lc = x[i] > f and x[i] != x[i - 1] and up > 0
            sc = x[i] < f and x[i] != x[i - 1] and dn > 0
            cond = 1 if lc else (-1 if sc else cond)
        filt = f
        pos[i] = 1.0 if cond == 1 else 0.0
    return pos


def range_filter(C, per, mult=3.0):
    avrng = ema((C - C.shift(1)).abs(), per)
    smrng = ema(avrng, 2 * per - 1) * mult
    return per_seg(_range_filter, C, smrng)


# ---------------- 4 HalfTrend [everget] ----------------
def _halftrend(h, l, c, amp):
    T = len(c)
    out = np.full(T, np.nan)
    trend, nxt = 0, 0
    max_low, min_high = l[0], h[0]
    for i in range(amp - 1, T):
        hp, lp = h[i - amp + 1:i + 1].max(), l[i - amp + 1:i + 1].min()
        hma_, lma_ = h[i - amp + 1:i + 1].mean(), l[i - amp + 1:i + 1].mean()
        pl, ph = (l[i - 1], h[i - 1]) if i > 0 else (l[i], h[i])
        if nxt == 1:
            max_low = max(lp, max_low)
            if hma_ < max_low and c[i] < pl:
                trend, nxt, min_high = 1, 0, hp
        else:
            min_high = min(hp, min_high)
            if lma_ > min_high and c[i] > ph:
                trend, nxt, max_low = 0, 1, lp
        out[i] = 1.0 if trend == 0 else 0.0
    return out


def halftrend(C, H, L, amp):
    return per_seg(lambda h, l, c: _halftrend(h, l, c, amp), H, L, C)


# ---------------- 5 AlphaTrend、7 Trend Magic（棘轮式的 ATR 线） ----------------
def _ratchet(cond, upt, dnt):
    T = len(cond)
    out = np.full(T, np.nan)
    prev = 0.0
    for i in range(T):
        if not (upt[i] == upt[i] and dnt[i] == dnt[i] and cond[i] == cond[i]):
            prev = 0.0
            continue
        if cond[i] > 0.5:
            v = prev if upt[i] < prev else upt[i]
        else:
            v = prev if dnt[i] > prev else dnt[i]
        out[i] = v
        prev = v
    return out


def ratchet_line(cond, C, H, L, n_atr, coeff=1.0):
    atr = sma(tr_pine(C, H, L), n_atr)
    upt, dnt = L - atr * coeff, H + atr * coeff
    cf = cond.astype(float)
    out = np.full(C.shape, np.nan)
    for j in range(C.shape[1]):
        ok = np.isfinite(C.values[:, j])
        for a, b in segs(ok):
            out[a:b, j] = _ratchet(cf.values[a:b, j], upt.values[a:b, j], dnt.values[a:b, j])
    return frame(out, C)


def cci_close(C, n):
    """Pine 的 ta.cci(close, n)：(C − SMA) ÷ (0.015 × 平均绝对偏差)。"""
    m = sma(C, n)
    md = C.rolling(n, min_periods=n).apply(lambda w: np.abs(w - w.mean()).mean(), raw=True)
    return (C - m) / (0.015 * md)


# ---------------- 6 OTT（Optimized Trend Tracker，VAR 均线） ----------------
def _var(c, length=2, cmo_n=9):
    """VAR（Chande 的 VIDYA，OTT 默认的均线）：alpha = 2/(n+1) × |CMO(9)|，从 0 起算（Pine 的 nz）。"""
    T = len(c)
    up, dn = np.zeros(T), np.zeros(T)
    up[1:] = np.maximum(np.diff(c), 0.0)
    dn[1:] = np.maximum(-np.diff(c), 0.0)
    out = np.zeros(T)
    a = 2.0 / (length + 1)
    v = 0.0
    for i in range(T):
        cmo = 0.0
        if i >= cmo_n - 1:
            u, d = up[i - cmo_n + 1:i + 1].sum(), dn[i - cmo_n + 1:i + 1].sum()
            cmo = (u - d) / (u + d) if (u + d) != 0 else 0.0
        v = a * abs(cmo) * c[i] + (1 - a * abs(cmo)) * v
        out[i] = v
    return out


def _ott(m, pct):
    T = len(m)
    ott = np.full(T, np.nan)
    ls_prev = ss_prev = None
    d = 1
    for i in range(T):
        fark = m[i] * pct * 0.01
        ls, ss = m[i] - fark, m[i] + fark
        lsp = ls if ls_prev is None else ls_prev
        ssp = ss if ss_prev is None else ss_prev
        ls = max(ls, lsp) if m[i] > lsp else ls
        ss = min(ss, ssp) if m[i] < ssp else ss
        d = 1 if (d == -1 and m[i] > ssp) else (-1 if (d == 1 and m[i] < lsp) else d)
        mt = ls if d == 1 else ss
        ott[i] = mt * (200 + pct) / 200 if m[i] > mt else mt * (200 - pct) / 200
        ls_prev, ss_prev = ls, ss
    return ott


def ott(C, length=2, pct=1.4):
    var = per_seg(lambda c: _var(c, length), C)
    return var, per_seg(lambda m: _ott(m, pct), var)


# ---------------- 10 Coral Trend [LazyBear] ----------------
def _coral(c, sm=21, cd=0.4):
    di = (sm - 1.0) / 2.0 + 1.0
    c1 = 2.0 / (di + 1.0)
    c2 = 1.0 - c1
    c3 = 3.0 * (cd * cd + cd * cd * cd)
    c4 = -3.0 * (2.0 * cd * cd + cd + cd * cd * cd)
    c5 = 3.0 * cd + 1.0 + cd * cd * cd + 3.0 * cd * cd
    i = [0.0] * 6
    out = np.zeros(len(c))
    for t in range(len(c)):
        x = c[t]
        for k in range(6):
            i[k] = c1 * x + c2 * i[k]
            x = i[k]
        out[t] = -cd * cd * cd * i[5] + c3 * i[4] + c4 * i[3] + c5 * i[2]
    return out


# ---------------- 12 Pivot Point SuperTrend [LonesomeTheBlue] ----------------
def _ppst(h, l, c, atr, prd, factor=3.0):
    T = len(c)
    out = np.full(T, np.nan)
    center = np.nan
    tup = tdn = np.nan
    trend = 1
    for i in range(T):
        if i >= 2 * prd:
            wh, wl = h[i - 2 * prd:i + 1], l[i - 2 * prd:i + 1]
            ph = h[i - prd] if h[i - prd] >= wh.max() else np.nan
            pl = l[i - prd] if l[i - prd] <= wl.min() else np.nan
            lastpp = ph if ph == ph else pl
            if lastpp == lastpp:
                center = lastpp if center != center else (center * 2.0 + lastpp) / 3.0
        if center != center or atr[i] != atr[i]:
            continue
        up, dn = center - factor * atr[i], center + factor * atr[i]
        tup1 = max(up, tup) if (tup == tup and c[i - 1] > tup) else up
        tdn1 = min(dn, tdn) if (tdn == tdn and c[i - 1] < tdn) else dn
        if tdn == tdn and c[i] > tdn:
            trend = 1
        elif tup == tup and c[i] < tup:
            trend = -1
        tup, tdn = tup1, tdn1
        out[i] = 1.0 if trend == 1 else 0.0
    return out


def ppst(C, H, L, prd):
    atr = wilder(tr_pine(C, H, L), 10)
    return per_seg(lambda h, l, c, a: _ppst(h, l, c, a, prd), H, L, C, atr)


# ---------------- 13 Tillson T3、14 MavilimW [KivancOzbilgic] ----------------
def t3(C, n=8, a=0.7):
    e1 = ema(C, n)
    e2 = ema(e1, n)
    e3 = ema(e2, n)
    e4 = ema(e3, n)
    e5 = ema(e4, n)
    e6 = ema(e5, n)
    c1, c2 = -a ** 3, 3 * a * a + 3 * a ** 3
    c3, c4 = -6 * a * a - 3 * a - 3 * a ** 3, 1 + 3 * a + a ** 3 + 3 * a * a
    return c1 * e6 + c2 * e5 + c3 * e4 + c4 * e3


def mavilimw(C, f=3, s=5):
    t = f + s
    F = s + t
    Ft = t + F
    S = F + Ft
    m = C
    for n in (f, s, t, F, Ft, S):
        m = wma(m, n)
    return m


def rules(O, C, H, L, V):
    """O、C、H、L、V：日期 × 币 的开盘、收盘、最高、最低、成交额。"""
    ok = C.notna().values

    def out(fam, name, pos):
        return fam, name, pos & ok

    # 1 Squeeze Momentum [LazyBear]：布林带 20、肯特纳通道 20 × 1.5（真实波幅），动量 = 线性回归末端值
    val, sqz_on_15 = squeeze(C, H, L, 1.5)
    _, sqz_on_20 = squeeze(C, H, L, 2.0)
    fam = "Squeeze Momentum [LazyBear]"
    yield out(fam, "SQZ 动量 > 0 持有", state(val > 0))
    yield out(fam, "SQZ 动量 > 0 且比前一天高（亮绿）持有", state((val > 0) & (val > val.shift(1).fillna(0.0))))
    yield out(fam, "SQZ 动量比前一天高时持有", state(val > val.shift(1).fillna(0.0)))
    for on, tag in ((sqz_on_15, "布林带 1.5 倍（脚本页面上的代码）"), (sqz_on_20, "布林带 2 倍（作者修正后）")):
        fire = (~on.fillna(False)) & on.shift(1).fillna(False).astype(bool) & val.notna()
        yield out(fam, "挤压释放且动量 > 0 买、动量 < 0 卖，%s" % tag, hyst(fire & (val > 0), val < 0))
    # 2 QQE
    fam = "QQE"
    tr1, rm1 = qqe(C, 14, 5, 4.236)
    tr2, _ = qqe(C, 6, 5, 3.0)
    yield out(fam, "QQE(14,5,4.236) 趋势向上持有", state((tr1 == 1) & rm1.notna()))
    yield out(fam, "QQE(14,5,4.236) 趋势向上且 RSI 均线 > 50 持有", state((tr1 == 1) & (rm1 > 50)))
    yield out(fam, "QQE(6,5,3) 趋势向上持有", state(tr2 == 1))
    # 3 Range Filter
    fam = "Range Filter"
    for per in (100, 50, 20):
        yield out(fam, "Range Filter(%d, 3) 买入信号后持有、卖出信号后空仓" % per, state(range_filter(C, per) > 0.5))
    # 4 HalfTrend
    fam = "HalfTrend [everget]"
    for amp in (1, 2, 3):
        yield out(fam, "HalfTrend(振幅 %d, 通道 2) 向上时持有" % amp, state(halftrend(C, H, L, amp) > 0.5))
    # 5 AlphaTrend
    fam = "AlphaTrend [KivancOzbilgic]"
    for cond, tag in ((mfi(C, H, L, V, 14) >= 50, "MFI（默认）"), (rsi(C, 14) >= 50, "RSI（没有成交量时的算法）")):
        at = ratchet_line(cond, C, H, L, 14)
        yield out(fam, "AlphaTrend(1, 14, %s) 上穿两根前的自己买、下穿卖" % tag, hyst(at > at.shift(2), at < at.shift(2)))
    # 6 OTT
    fam = "OTT [KivancOzbilgic]"
    var, ot = ott(C)
    ot2 = ot.shift(2)
    yield out(fam, "OTT(2, 1.4) 支撑线（VAR 均线）上穿 OTT 买、下穿卖", hyst(var > ot2, var < ot2))
    yield out(fam, "OTT(2, 1.4) 收盘上穿 OTT 买、下穿卖", hyst(C > ot2, C < ot2))
    # 7 Trend Magic
    fam = "Trend Magic"
    cci = cci_close(C, 20)
    tm = ratchet_line((cci >= 0).where(cci.notna()), C, H, L, 5)
    yield out(fam, "收盘 > Trend Magic(CCI 20, ATR 5) 线时持有", state(C > tm))
    yield out(fam, "Trend Magic(CCI 20, ATR 5) 线比前一天高时持有", state(tm > tm.shift(1)))
    # 8 Hull Suite [InSilico]
    fam = "Hull Suite [InSilico]"
    h55 = hma(C, 55)
    eh55 = ema(2.0 * ema(C, 27) - ema(C, 55), int(round(math.sqrt(55))))
    h180 = hma(C, 180)
    yield out(fam, "HMA(55) 比两天前高时持有（默认）", state(h55 > h55.shift(2)))
    yield out(fam, "EHMA(55) 比两天前高时持有", state(eh55 > eh55.shift(2)))
    yield out(fam, "HMA(180) 比两天前高时持有", state(h180 > h180.shift(2)))
    # 9 Williams Vix Fix [ChrisMoody]
    fam = "Williams Vix Fix [ChrisMoody]"
    hc = C.rolling(22, min_periods=22).max()
    wvf = (hc - L) / hc * 100.0
    green = (wvf >= sma(wvf, 20) + 2.0 * std0(wvf, 20)) | (wvf >= wvf.rolling(50, min_periods=50).max() * 0.85)
    for m in (5, 10, 20):
        yield out(fam, "Vix Fix 亮绿柱买、持有 %d 天" % m, hold(green, m))
    # 10 Coral Trend [LazyBear]
    fam = "Coral Trend [LazyBear]"
    bfr = per_seg(_coral, C)
    yield out(fam, "Coral(21, 0.4) 比前一天高（绿色）时持有", state(bfr > bfr.shift(1).fillna(0.0)))
    yield out(fam, "收盘 > Coral(21, 0.4) 时持有", state(C > bfr))
    # 11 Waddah Attar Explosion [LazyBear]
    fam = "Waddah Attar Explosion [LazyBear]"
    macd = ema(C, 20) - ema(C, 40)
    t1 = (macd - macd.shift(1)) * 150.0
    e1 = 2.0 * 2.0 * std0(C, 20)
    dz = wilder(tr_pine(C, H, L), 100) * 3.7
    boom = (t1 > e1) & (t1 > dz)
    yield out(fam, "绿柱高过爆发线和死区时持有", state(boom))
    yield out(fam, "绿柱高过爆发线和死区时买、出现红柱卖", hyst(boom, t1 < 0))
    # 12 Pivot Point SuperTrend [LonesomeTheBlue]
    fam = "Pivot Point SuperTrend [LonesomeTheBlue]"
    for prd in (2, 4):
        yield out(fam, "Pivot Point SuperTrend(%d, 3, 10) 向上时持有" % prd, state(ppst(C, H, L, prd) > 0.5))
    # 13 Tillson T3 [KivancOzbilgic]
    fam = "Tillson T3 [KivancOzbilgic]"
    tt = t3(C)
    yield out(fam, "T3(8, 0.7) 比前一天高时持有", state(tt > tt.shift(1)))
    yield out(fam, "收盘 > T3(8, 0.7) 时持有", state(C > tt))
    # 14 MavilimW [KivancOzbilgic]
    fam = "MavilimW [KivancOzbilgic]"
    mw = mavilimw(C)
    yield out(fam, "收盘 > MavilimW(3, 5) 时持有", state(C > mw))
    yield out(fam, "MavilimW(3, 5) 比前一天高时持有", state(mw > mw.shift(1)))
