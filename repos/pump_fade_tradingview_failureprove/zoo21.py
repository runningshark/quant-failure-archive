# -*- coding: utf-8 -*-
"""
第二十一轮：技术指标规则大全第二批（清单见《事先登记_第二十一轮.md》第 3 节）。
rules(O, C, H, L, V) 逐条给出 (类别, 规则名, 仓位)，仓位是 日期 × 币 的 0/1 矩阵：当天收盘后持有（1）还是空仓（0）。
所有指标只用到当天收盘为止的数据。入场和出场条件同一天都成立时按出场处理（和第三轮相同）。
要逐根递推的指标（抛物线 SAR、McGinley、KAMA、平均 K 线、Fisher、Schaff、UT Bot、连涨连跌的天数）遇到没有数据的日子从头再算。
"""
import itertools
import math

import numpy as np
import pandas as pd


# ---------------- 和第三轮相同的小工具 ----------------

def hyst(enter, leave):
    """入场条件成立变 1，出场条件成立变 0，都不成立保持原样。"""
    s = pd.DataFrame(np.nan, index=enter.index, columns=enter.columns)
    s = s.mask(enter.fillna(False).astype(bool), 1.0).mask(leave.fillna(False).astype(bool), 0.0)
    return s.ffill().fillna(0.0).values.astype(bool)


def state(cond):
    return cond.fillna(False).values.astype(bool)


def sma(x, n):
    return x.rolling(n, min_periods=n).mean()


def ema(x, n):
    return x.ewm(span=n, adjust=False, min_periods=n).mean()


def wilder(x, n):
    return x.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def rsi(C, n):
    d = C.diff()
    up, dn = wilder(d.clip(lower=0), n), wilder(-d.clip(upper=0), n)
    return 100.0 - 100.0 / (1.0 + up / dn)


def true_range(C, H, L):
    pc = C.shift(1)
    return pd.concat([H - L, (H - pc).abs(), (L - pc).abs()]).groupby(level=0).max().reindex(C.index)


def hold(trigger, m):
    """触发当天收盘买入，持有 m 天。"""
    return trigger.astype(float).rolling(m, min_periods=1).max().fillna(0.0).values.astype(bool)


def frame(v, like):
    return pd.DataFrame(v, index=like.index, columns=like.columns)


def conv(x, w):
    """按列做加权和：out[t] = Σ_i w[i]·x[t−len(w)+1+i]（w 从最早到最新）；窗口里有空值就是空。"""
    v = x.values
    n = len(w)
    out = np.full(v.shape, np.nan)
    wr = np.asarray(w, float)[::-1]
    for j in range(v.shape[1]):
        if len(v) >= n:
            out[n - 1:, j] = np.convolve(v[:, j], wr, mode="valid")
    return frame(out, x)


def wma(x, n):
    w = np.arange(1, n + 1, dtype=float)
    return conv(x, w / w.sum())


def per_col(f, *xs):
    """逐列递推：f(若干一维数组) → 一维数组。"""
    out = np.full(xs[0].shape, np.nan)
    for j in range(xs[0].shape[1]):
        out[:, j] = f(*[x.values[:, j] for x in xs])
    return frame(out, xs[0])


# ---------------- 第二批的指标 ----------------

def hma(C, n):
    return wma(2.0 * wma(C, n // 2) - wma(C, n), int(math.sqrt(n)))


def dema(C, n):
    e = ema(C, n)
    return 2.0 * e - ema(e, n)


def tema(C, n):
    e1 = ema(C, n)
    e2 = ema(e1, n)
    return 3.0 * e1 - 3.0 * e2 + ema(e2, n)


def zlema(C, n):
    lag = (n - 1) // 2
    return ema(C + (C - C.shift(lag)), n)


def vwma(C, V, n):
    return sma(C * V, n) / sma(V, n)


def alma(C, n, off=0.85, sig=6.0):
    m, s = off * (n - 1), n / sig
    w = np.array([math.exp(-((i - m) ** 2) / (2.0 * s * s)) for i in range(n)])
    return conv(C, w / w.sum())


def _mcginley(c, e, n):
    out = np.full(len(c), np.nan)
    md = np.nan
    for t in range(len(c)):
        if not np.isfinite(c[t]):
            md = np.nan
            continue
        if not np.isfinite(md):
            md = e[t]
        else:
            r = c[t] / md
            md = md + (c[t] - md) / (n * r * r * r * r)
        out[t] = md
    return out


def mcginley(C, n):
    return per_col(lambda c, e: _mcginley(c, e, n), C, ema(C, n))


def _kama(c, er, fast=2, slow=30):
    out = np.full(len(c), np.nan)
    f, s = 2.0 / (fast + 1), 2.0 / (slow + 1)
    k = np.nan
    for t in range(len(c)):
        if not (np.isfinite(c[t]) and np.isfinite(er[t])):
            k = np.nan
            continue
        sc = (er[t] * (f - s) + s) ** 2
        k = c[t] if not np.isfinite(k) else k + sc * (c[t] - k)
        out[t] = k
    return out


def kama(C, n):
    change = (C - C.shift(n)).abs()
    vol = (C - C.shift(1)).abs().rolling(n, min_periods=n).sum()
    er = (change / vol).where(vol > 0, 0.0).where(vol.notna())
    return per_col(_kama, C, er)


def _psar(h, l, step, amax):
    n = len(h)
    up = np.zeros(n, dtype=bool)
    t0 = None
    for t in range(n):
        if not (np.isfinite(h[t]) and np.isfinite(l[t])):
            t0 = None
            continue
        if t0 is None:
            t0, long_, sar, ep, af = t, True, l[t], h[t], step
            up[t] = False                      # 第一根不持有
            continue
        sar = sar + af * (ep - sar)
        if long_:
            sar = min(sar, l[t - 1], l[t - 2] if t - 2 >= t0 else l[t - 1])
            if l[t] < sar:
                long_, sar, ep, af = False, ep, l[t], step
            elif h[t] > ep:
                ep, af = h[t], min(af + step, amax)
        else:
            sar = max(sar, h[t - 1], h[t - 2] if t - 2 >= t0 else h[t - 1])
            if h[t] > sar:
                long_, sar, ep, af = True, ep, h[t], step
            elif l[t] < ep:
                ep, af = l[t], min(af + step, amax)
        up[t] = long_
    return up.astype(float)


def aroon(H, L, n):
    """Aroon Up / Down：最近 n+1 根里最高（最低）价离现在几根；有并列时取最近的一根。"""
    def one(v, hi):
        out = np.full(len(v), np.nan)
        if len(v) <= n:
            return out
        w = np.lib.stride_tricks.sliding_window_view(v, n + 1)
        ok = np.isfinite(w).all(axis=1)
        rev = w[:, ::-1]
        idx = np.argmax(rev, axis=1) if hi else np.argmin(rev, axis=1)
        val = 100.0 * (n - idx) / n
        out[n:] = np.where(ok, val, np.nan)
        return out
    up = per_col(lambda v: one(v, True), H)
    dn = per_col(lambda v: one(v, False), L)
    return up, dn


def vortex(C, H, L, n):
    tr = true_range(C, H, L)
    vp, vm = (H - L.shift(1)).abs(), (L - H.shift(1)).abs()
    s = tr.rolling(n, min_periods=n).sum()
    return vp.rolling(n, min_periods=n).sum() / s, vm.rolling(n, min_periods=n).sum() / s


def trix(C, n):
    e3 = ema(ema(ema(C, n), n), n)
    return 100.0 * (e3 / e3.shift(1) - 1.0)


def linreg(C, n):
    """最近 n 天收盘价对 0..n−1 的最小二乘：(斜率, 最后一天的拟合值)。"""
    i = np.arange(n, dtype=float)
    sx, sxx = i.sum(), (i * i).sum()
    sy = C.rolling(n, min_periods=n).sum()
    sxy = conv(C, i)
    slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    end = sy / n + slope * (n - 1) / 2.0
    return slope, end


def heikin(O, C, H, L):
    hc = (O + H + L + C) / 4.0

    def run(o, c, hcv):
        out = np.full(len(o), np.nan)
        ho = np.nan
        for t in range(len(o)):
            if not (np.isfinite(o[t]) and np.isfinite(c[t])):
                ho = np.nan
                continue
            ho = (o[t] + c[t]) / 2.0 if not np.isfinite(ho) else (ho + prev) / 2.0
            prev = hcv[t]
            out[t] = ho
        return out
    ho = per_col(run, O, C, hc)
    return hc, ho


def _ut(c, atr, a):
    n = len(c)
    pos = np.zeros(n)
    ts, p = np.nan, 0.0
    for t in range(n):
        if not (np.isfinite(c[t]) and np.isfinite(atr[t])):
            ts, p = np.nan, 0.0
            continue
        nl = a * atr[t]
        if not np.isfinite(ts):
            ts = c[t] - nl
            pos[t] = 0.0
            prev_c, prev_ts = c[t], ts
            continue
        if c[t] > prev_ts and prev_c > prev_ts:
            ts = max(prev_ts, c[t] - nl)
        elif c[t] < prev_ts and prev_c < prev_ts:
            ts = min(prev_ts, c[t] + nl)
        elif c[t] > prev_ts:
            ts = c[t] - nl
        else:
            ts = c[t] + nl
        if prev_c < prev_ts and c[t] > prev_ts:
            p = 1.0
        elif prev_c > prev_ts and c[t] < prev_ts:
            p = 0.0
        pos[t] = p
        prev_c, prev_ts = c[t], ts
    return pos


def fractal_levels(H, L):
    """已经确认的最近一个上分形的最高价、下分形的最低价（第 t−2 根比前后各两根都高 / 低，第 t 根收盘时确认）。"""
    h, l = H, L
    upf = (h.shift(2) > h.shift(4)) & (h.shift(2) > h.shift(3)) & (h.shift(2) > h.shift(1)) & (h.shift(2) > h)
    dnf = (l.shift(2) < l.shift(4)) & (l.shift(2) < l.shift(3)) & (l.shift(2) < l.shift(1)) & (l.shift(2) < l)
    return h.shift(2).where(upf).ffill(), l.shift(2).where(dnf).ffill()


def willr(C, H, L, n):
    hh, ll = H.rolling(n, min_periods=n).max(), L.rolling(n, min_periods=n).min()
    return -100.0 * (hh - C) / (hh - ll)


def stoch_of(x, n):
    lo, hi = x.rolling(n, min_periods=n).min(), x.rolling(n, min_periods=n).max()
    return 100.0 * (x - lo) / (hi - lo)


def ultimate(C, H, L):
    pc = C.shift(1)
    lo = pd.concat([L, pc]).groupby(level=0).min().reindex(C.index)
    hi = pd.concat([H, pc]).groupby(level=0).max().reindex(C.index)
    bp, tr = C - lo, hi - lo
    a = {n: bp.rolling(n, min_periods=n).sum() / tr.rolling(n, min_periods=n).sum() for n in (7, 14, 28)}
    return 100.0 * (4.0 * a[7] + 2.0 * a[14] + a[28]) / 7.0


def _fisher(med, hi, lo):
    n = len(med)
    out = np.full(n, np.nan)
    v, f = 0.0, 0.0
    started = False
    for t in range(n):
        if not (np.isfinite(med[t]) and np.isfinite(hi[t]) and np.isfinite(lo[t])):
            v, f, started = 0.0, 0.0, False
            continue
        x = (med[t] - lo[t]) / (hi[t] - lo[t]) - 0.5 if hi[t] > lo[t] else 0.0
        v = 0.66 * x + 0.67 * v
        v = 0.999 if v > 0.99 else (-0.999 if v < -0.99 else v)
        f = 0.5 * math.log((1.0 + v) / (1.0 - v)) + 0.5 * f
        out[t] = f
        started = True
    return out


def fisher(H, L, n):
    med = (H + L) / 2.0
    return per_col(_fisher, med, med.rolling(n, min_periods=n).max(), med.rolling(n, min_periods=n).min())


def _half_smooth(x):
    out = np.full(len(x), np.nan)
    p = np.nan
    for t in range(len(x)):
        if not np.isfinite(x[t]):
            p = np.nan
            continue
        p = x[t] if not np.isfinite(p) else p + 0.5 * (x[t] - p)
        out[t] = p
    return out


def schaff(C, fast=23, slow=50, cyc=10):
    m = ema(C, fast) - ema(C, slow)
    k1 = stoch_of(m, cyc)
    pf = per_col(_half_smooth, k1)
    k2 = stoch_of(pf, cyc)
    return per_col(_half_smooth, k2)


def roc(C, n):
    return 100.0 * (C / C.shift(n) - 1.0)


def _streak(c):
    out = np.full(len(c), np.nan)
    s = 0.0
    for t in range(len(c)):
        if t == 0 or not (np.isfinite(c[t]) and np.isfinite(c[t - 1])):
            s = 0.0
            out[t] = np.nan if not np.isfinite(c[t]) else 0.0
            continue
        if c[t] > c[t - 1]:
            s = s + 1.0 if s > 0 else 1.0
        elif c[t] < c[t - 1]:
            s = s - 1.0 if s < 0 else -1.0
        else:
            s = 0.0
        out[t] = s
    return out


def connors_rsi(C):
    st = per_col(_streak, C)
    r1 = C / C.shift(1) - 1.0

    def prank(v):
        out = np.full(len(v), np.nan)
        for t in range(100, len(v)):
            w = v[t - 100:t]
            if np.isfinite(v[t]) and np.isfinite(w).all():
                out[t] = 100.0 * float((w < v[t]).sum()) / 100.0
        return out
    pr = per_col(prank, r1)
    return (rsi(C, 3) + rsi(st, 2) + pr) / 3.0


def wavetrend(C, H, L, n1=10, n2=21):
    ap = (H + L + C) / 3.0
    esa = ema(ap, n1)
    d = ema((ap - esa).abs(), n1)
    ci = (ap - esa) / (0.015 * d)
    wt1 = ema(ci, n2)
    return wt1, sma(wt1, 4)


def mfi(C, H, L, V, n):
    tp = (H + L + C) / 3.0
    mf = tp * V
    pos = mf.where(tp > tp.shift(1), 0.0).where(tp.shift(1).notna())
    neg = mf.where(tp < tp.shift(1), 0.0).where(tp.shift(1).notna())
    ps, ns = pos.rolling(n, min_periods=n).sum(), neg.rolling(n, min_periods=n).sum()
    return 100.0 - 100.0 / (1.0 + ps / ns)


def mfv(C, H, L, V):
    rng = H - L
    m = ((C - L) - (H - C)) / rng
    return (m.where(rng > 0, 0.0) * V).where(C.notna())


def rules(O, C, H, L, V):
    """O、C、H、L、V：日期 × 币 的开盘、收盘、最高、最低、成交额。"""
    ok = C.notna().values
    tr = true_range(C, H, L)
    med = (H + L) / 2.0

    def out(fam, name, pos):
        return fam, name, pos & ok

    def above(x, b=0.0):
        return hyst(C > x * (1 + b), C < x * (1 - b))

    # ---- 一、均线的变种：收盘价在均线上方持有 ----
    for n in (9, 16, 25, 49, 100, 200):
        yield out("Hull 均线", "收盘 > HMA(%d)" % n, state(C > hma(C, n)))
    for n in (10, 20, 50, 100, 200):
        yield out("DEMA / TEMA", "收盘 > DEMA(%d)" % n, state(C > dema(C, n)))
        yield out("DEMA / TEMA", "收盘 > TEMA(%d)" % n, state(C > tema(C, n)))
    for n in (10, 20, 50, 100, 200):
        yield out("零滞后均线 ZLEMA", "收盘 > ZLEMA(%d)" % n, state(C > zlema(C, n)))
    for n in (10, 20, 50, 100, 200):
        yield out("成交量加权均线 VWMA", "收盘 > VWMA(%d)" % n, state(C > vwma(C, V, n)))
    for n in (9, 21, 50, 100, 200):
        yield out("ALMA", "收盘 > ALMA(%d)" % n, state(C > alma(C, n)))
    for n in (10, 20, 50, 100):
        yield out("McGinley 动态线", "收盘 > McGinley(%d)" % n, state(C > mcginley(C, n)))
    for n, b in itertools.product((10, 20, 30), (0.0, 0.01)):
        yield out("考夫曼自适应均线 KAMA", "KAMA(%d,2,30) 带宽 %g%%" % (n, 100 * b), above(kama(C, n), b))

    # ---- 二、趋势状态 ----
    for step, amax in itertools.product((0.01, 0.02, 0.03), (0.1, 0.2)):
        ps = per_col(lambda h, l: _psar(h, l, step, amax), H, L)
        yield out("抛物线 SAR", "SAR(%g,%g) 在价格下方" % (step, amax), state(ps > 0.5))
    for n in (14, 25, 50, 100):
        up, dn = aroon(H, L, n)
        yield out("Aroon", "Aroon(%d) 上 > 下" % n, state(up > dn))
        if n in (14, 25):
            yield out("Aroon", "Aroon(%d) 上 ≥70 且下 ≤30 买，上 < 下 卖" % n, hyst((up >= 70) & (dn <= 30), up < dn))
    for n in (14, 21, 28, 50):
        vp, vm = vortex(C, H, L, n)
        yield out("Vortex", "Vortex(%d) VI+ > VI−" % n, state(vp > vm))
    for n in (9, 15, 30):
        x = trix(C, n)
        yield out("TRIX", "TRIX(%d) > 0" % n, state(x > 0))
        yield out("TRIX", "TRIX(%d) > 信号线(9)" % n, state(x > ema(x, 9)))
    for n in (10, 20, 50, 100, 200):
        s, e = linreg(C, n)
        yield out("线性回归", "%d 日回归斜率 > 0" % n, state(s > 0))
        if n in (20, 50, 100):
            yield out("线性回归", "收盘 > %d 日回归线" % n, state(C > e))
    for n, k in ((22, 2.0), (22, 3.0), (22, 4.0), (10, 3.0), (50, 3.0)):
        stop = H.rolling(n, min_periods=n).max() - k * wilder(tr, n)
        yield out("吊灯止损 Chandelier", "收盘 > %d 日最高 − %g×ATR" % (n, k), state(C > stop))
    hc, ho = heikin(O, C, H, L)
    green, red = hc > ho, hc < ho
    yield out("平均 K 线 Heikin-Ashi", "平均 K 线收阳持有", state(green))
    yield out("平均 K 线 Heikin-Ashi", "连续 2 根阳买、连续 2 根阴卖", hyst(green & green.shift(1, fill_value=False), red & red.shift(1, fill_value=False)))
    jaw, teeth, lips = wilder(med, 13).shift(8), wilder(med, 8).shift(5), wilder(med, 5).shift(3)
    yield out("鳄鱼线 Alligator", "唇 > 齿 > 颚", state((lips > teeth) & (teeth > jaw)))
    yield out("鳄鱼线 Alligator", "收盘 > 颚", state(C > jaw))
    e13 = ema(C, 13)
    macd = ema(C, 12) - ema(C, 26)
    hist = macd - ema(macd, 9)
    yield out("Elder 脉冲 / 多头力量", "脉冲转绿买、转红卖", hyst((e13 > e13.shift(1)) & (hist > hist.shift(1)), (e13 < e13.shift(1)) & (hist < hist.shift(1))))
    yield out("Elder 脉冲 / 多头力量", "多头力量 > 0 且 EMA13 向上", state((H - e13 > 0) & (e13 > e13.shift(1))))
    atr10 = wilder(tr, 10)
    for a in (1.0, 2.0, 3.0):
        u = per_col(lambda c, x: _ut(c, x, a), C, atr10)
        yield out("UT Bot", "UT Bot(%g, 10)" % a, state(u > 0.5))
    for n in (10, 20, 50):
        yield out("SSL 通道", "SSL(%d)" % n, hyst(C > sma(H, n), C < sma(L, n)))
    fu, fd = fractal_levels(H, L)
    yield out("比尔·威廉姆斯分形", "突破上分形买、跌破下分形卖", hyst(C > fu, C < fd))

    # ---- 三、摆动类 ----
    for n in (10, 14, 21):
        w = willr(C, H, L, n)
        yield out("威廉 %R", "%%R(%d) < −80 买 > −20 卖" % n, hyst(w < -80, w > -20))
    for n in (14, 21, 50):
        yield out("威廉 %R", "%%R(%d) > −50 持有" % n, state(willr(C, H, L, n) > -50))
    k = sma(stoch_of(rsi(C, 14), 14), 3)
    d = sma(k, 3)
    yield out("Stoch RSI", "StochRSI K < 20 买 > 80 卖", hyst(k < 20, k > 80))
    yield out("Stoch RSI", "StochRSI K > D 持有", state(k > d))
    yield out("Stoch RSI", "StochRSI K > 50 持有", state(k > 50))
    uo = ultimate(C, H, L)
    yield out("终极振荡器 UO", "UO < 30 买 > 70 卖", hyst(uo < 30, uo > 70))
    yield out("终极振荡器 UO", "UO < 30 买 > 50 卖", hyst(uo < 30, uo > 50))
    yield out("终极振荡器 UO", "UO > 50 持有", state(uo > 50))
    ao = sma(med, 5) - sma(med, 34)
    yield out("AO 动量", "AO > 0 持有", state(ao > 0))
    yield out("AO 动量", "AO 比前一天高时持有", state(ao > ao.shift(1)))
    for n in (9, 20):
        f = fisher(H, L, n)
        yield out("Fisher 变换", "Fisher(%d) 比前一天高时持有" % n, state(f > f.shift(1)))
        yield out("Fisher 变换", "Fisher(%d) < −1.5 买 > 1.5 卖" % n, hyst(f < -1.5, f > 1.5))
    stc = schaff(C)
    yield out("Schaff 趋势周期", "STC > 50 持有", state(stc > 50))
    yield out("Schaff 趋势周期", "STC 上穿 25 买、下穿 75 卖", hyst((stc > 25) & (stc.shift(1) <= 25), (stc < 75) & (stc.shift(1) >= 75)))
    cop = wma(roc(C, 14) + roc(C, 11), 10)
    yield out("Coppock 曲线", "Coppock > 0 持有", state(cop > 0))
    yield out("Coppock 曲线", "Coppock 比前一天高时持有", state(cop > cop.shift(1)))
    kst = sma(roc(C, 10), 10) + 2 * sma(roc(C, 15), 10) + 3 * sma(roc(C, 20), 10) + 4 * sma(roc(C, 30), 15)
    yield out("KST", "KST > 信号线(9)", state(kst > sma(kst, 9)))
    yield out("KST", "KST > 0", state(kst > 0))
    for n in (20, 50):
        yield out("去趋势振荡器 DPO", "DPO(%d) > 0" % n, state(C - sma(C, n).shift(n // 2 + 1) > 0))
    r2 = rsi(C, 2)
    yield out("RSI(2)", "RSI(2) < 10 买，收盘 > 5 日均线卖", hyst(r2 < 10, C > sma(C, 5)))
    yield out("RSI(2)", "收盘 > 200 日均线时 RSI(2) < 10 买，收盘 > 5 日均线卖", hyst((r2 < 10) & (C > sma(C, 200)), C > sma(C, 5)))
    yield out("RSI(2)", "RSI(2) < 5 买 > 70 卖", hyst(r2 < 5, r2 > 70))
    crsi = connors_rsi(C)
    yield out("Connors RSI", "CRSI < 10 买 > 70 卖", hyst(crsi < 10, crsi > 70))
    yield out("Connors RSI", "CRSI < 20 买 > 80 卖", hyst(crsi < 20, crsi > 80))
    wt1, wt2 = wavetrend(C, H, L)
    yield out("WaveTrend", "WT1 > WT2 持有", state(wt1 > wt2))
    yield out("WaveTrend", "−53 以下金叉买、53 以上死叉卖", hyst((wt1 > wt2) & (wt1.shift(1) <= wt2.shift(1)) & (wt1 < -53),
                                                         (wt1 < wt2) & (wt1.shift(1) >= wt2.shift(1)) & (wt1 > 53)))

    # ---- 四、成交量类 ----
    m14 = mfi(C, H, L, V, 14)
    yield out("资金流量指数 MFI", "MFI(14) < 20 买 > 80 卖", hyst(m14 < 20, m14 > 80))
    yield out("资金流量指数 MFI", "MFI(14) < 30 买 > 70 卖", hyst(m14 < 30, m14 > 70))
    yield out("资金流量指数 MFI", "MFI(14) > 50 持有", state(m14 > 50))
    yield out("资金流量指数 MFI", "MFI(28) > 50 持有", state(mfi(C, H, L, V, 28) > 50))
    mv = mfv(C, H, L, V)
    for n in (20, 50):
        cmf = mv.rolling(n, min_periods=n).sum() / V.rolling(n, min_periods=n).sum()
        yield out("蔡金资金流 CMF", "CMF(%d) > 0 持有" % n, state(cmf > 0))
        if n == 20:
            yield out("蔡金资金流 CMF", "CMF(20) > 0.05 买 < −0.05 卖", hyst(cmf > 0.05, cmf < -0.05))
    ad = mv.fillna(0.0).cumsum().where(C.notna())
    for f, s in ((5, 20), (10, 50), (20, 100)):
        yield out("累积 / 派发线 A/D", "A/D 均线(%d/%d)" % (f, s), state(sma(ad, f) > sma(ad, s)))
    yield out("蔡金振荡器", "EMA3(A/D) − EMA10(A/D) > 0", state(ema(ad, 3) - ema(ad, 10) > 0))
    fi = (C - C.shift(1)) * V
    for n in (2, 13, 50):
        yield out("强力指数", "EMA%d(强力指数) > 0" % n, state(ema(fi, n) > 0))
    rng = H - L
    emv = ((med - med.shift(1)) / (V / rng)).where(rng > 0)
    yield out("简易波动指标 EMV", "SMA14(EMV) > 0", state(sma(emv, 14) > 0))
    sv = V.where((H + L + C) / 3.0 >= ((H + L + C) / 3.0).shift(1), -V).where(C.shift(1).notna())
    kvo = ema(sv, 34) - ema(sv, 55)
    yield out("Klinger 振荡器", "KVO > 信号线(13)", state(kvo > ema(kvo, 13)))
    yield out("Klinger 振荡器", "KVO > 0", state(kvo > 0))

    # ---- 五、波动和突破 ----
    for kk, m in itertools.product((0.5, 1.0), (1, 5)):
        trig = (C - C.shift(1)) > kk * (H.shift(1) - L.shift(1))
        yield out("波动突破（Larry Williams）", "涨幅 > %g×前一天振幅 买 持有 %d 天" % (kk, m), hold(trig.fillna(False), m))
    ratio = tr.rolling(14, min_periods=14).sum() / (H.rolling(14, min_periods=14).max() - L.rolling(14, min_periods=14).min())
    yield out("震荡指数 Choppiness", "CHOP(14) < 38.2 且收盘 > 20 日均线", state((ratio < 14 ** 0.382) & (C > sma(C, 20))))
    yield out("震荡指数 Choppiness", "CHOP(14) < 50 且收盘 > 50 日均线", state((ratio < 14 ** 0.5) & (C > sma(C, 50))))
