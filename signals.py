# -*- coding: utf-8 -*-
"""
第四十九轮的信号：1 小时图上 14 条进场规则（摆动点锚定 VWAP、CVD 背离、高成交量节点、旗形、楔形、Nadaraya-Watson 包络、回归通道、
NR7、内包线、Ehlers 的三个滤波器、等高等低被扫、折价区顺势）。
每个函数返回三列：sig（+1 做多，−1 做空，0 没有）、stop（止损价）、tgt（止盈价，NaN 表示用 2R）。
信号都在那一根收盘时才知道，下一根开盘进场。规则见《事先登记_第四十七到四十九轮.md》。
"""
import csv
import gzip
import math
import os

import numpy as np

import pa_engine as G
from base43 import _out, _put, _structure, _roll_prev_max, _roll_prev_min

HERE = os.path.dirname(os.path.abspath(__file__))
_TB = {}


def taker(S):
    """这一段每根 K 线的主动买入成交额（来自 data/h1tb）；对不上的根是 NaN。"""
    if S.sym not in _TB:
        t, v = [], []
        with gzip.open(os.path.join(HERE, "data", "h1tb", S.sym + ".csv.gz"), "rt") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                t.append(int(r[0])); v.append(float(r[6]))
        t = np.array(t, np.int64)
        t = np.where(t > 10 ** 14, t // 1000, t)
        _TB[S.sym] = (t, np.array(v))
    t, v = _TB[S.sym]
    pos = np.searchsorted(t, S.t)
    ok = (pos < len(t)) & (t[np.minimum(pos, len(t) - 1)] == S.t)
    out = np.full(S.n, np.nan)
    out[ok] = v[pos[ok]]
    return out


# ---------- 1. 摆动点锚定 VWAP ----------

def sig_avwap(S, k=10, sl=1.0, **_):
    """从最近一个已确认的摆动高点（左右各 10 根）起算的成交额加权均价（用典型价）。收盘第一次站上它：做多，止损在它下方 1 个 ATR。摆动低点对称做空。"""
    sh, sl_ = G.swings(S.h, S.l, k)
    tp = (S.h + S.l + S.c) / 3.0
    sig, stop, tgt = _out(S.n)
    cpv, cv = np.cumsum(tp * S.qv), np.cumsum(S.qv)

    def vw(a, t):                                    # 从第 a 根到第 t 根（含）
        den = cv[t] - (cv[a - 1] if a > 0 else 0.0)
        return (cpv[t] - (cpv[a - 1] if a > 0 else 0.0)) / den if den > 0 else np.nan
    ah = al = None
    used_h = used_l = True
    for t in range(1, S.n):
        j = t - k
        if j >= 0:
            if sh[j]:
                ah, used_h = j, False
            if sl_[j]:
                al, used_l = j, False
        A = S.atr[t]
        if not A > 0:
            continue
        if ah is not None and not used_h and t - 1 >= ah:
            v, vp = vw(ah, t), vw(ah, t - 1)
            if np.isfinite(v) and np.isfinite(vp) and S.c[t] > v and S.c[t - 1] <= vp:
                _put(sig, stop, tgt, t, 1, v - sl * A)
                used_h = True
        if al is not None and not used_l and t - 1 >= al:
            v, vp = vw(al, t), vw(al, t - 1)
            if np.isfinite(v) and np.isfinite(vp) and S.c[t] < v and S.c[t - 1] >= vp:
                _put(sig, stop, tgt, t, -1, v + sl * A)
                used_l = True
    return sig, stop, tgt


# ---------- 2. CVD 背离 ----------

def sig_cvd(S, k=5, lo=6, hi=60, detrend=168, **_):
    """每根的主动买卖差 = 2 × 主动买入成交额 − 成交额，先减掉之前 168 根的平均（去掉长期漂移），再累计成 CVD。新确认的摆动高点比前一个摆动高点（相隔 6–60 根）高，而它那一根的 CVD 比前一个低：做空，止损在这个高点上方 0.1 个 ATR。低点对称做多。"""
    tb = taker(S)
    d = np.where(np.isfinite(tb), 2 * tb - S.qv, 0.0)
    if detrend:                                      # 减掉之前 detrend 根的平均（不含当根），去掉“主动卖出长期偏多”造成的漂移
        cs = np.cumsum(np.r_[0.0, d])
        i = np.arange(S.n)
        a = np.maximum(i - detrend, 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            base = np.where(i > a, (cs[i] - cs[a]) / np.maximum(i - a, 1), 0.0)
        d = d - base
    cvd = np.cumsum(d)
    sh, sl_ = G.swings(S.h, S.l, k)
    sig, stop, tgt = _out(S.n)
    ph = pl = None
    for t in range(k, S.n):
        j = t - k
        A = S.atr[t]
        if sh[j]:
            if ph is not None and lo <= j - ph <= hi and S.h[j] > S.h[ph] and cvd[j] < cvd[ph] and A > 0 and np.isfinite(tb[j]) and np.isfinite(tb[ph]):
                _put(sig, stop, tgt, t, -1, S.h[j] + 0.1 * A)
            ph = j
        if sl_[j]:
            if pl is not None and lo <= j - pl <= hi and S.l[j] < S.l[pl] and cvd[j] > cvd[pl] and A > 0 and np.isfinite(tb[j]) and np.isfinite(tb[pl]):
                _put(sig, stop, tgt, t, 1, S.l[j] - 0.1 * A)
            pl = j
    return sig, stop, tgt


# ---------- 3. 高成交量节点 ----------

def sig_hvn(S, k=5, mult=2.0, life=120, sl=1.0, **_):
    """摆动点（左右各 5 根）那一根的成交额 ≥ 之前 50 根平均的 2 倍，这个摆动点的价格算一个“高成交量节点”。确认以后 120 根以内，
    价格第一次回到节点（低点节点：最低价 ≤ 节点价 + 0.25 个 ATR、收盘仍在节点价上方）：做多，止损在节点下方 1 个 ATR。高点节点对称。收盘穿过节点就作废，每个节点只用一次。"""
    sh, sl_ = G.swings(S.h, S.l, k)
    cs = np.cumsum(np.r_[0.0, S.qv])
    sig, stop, tgt = _out(S.n)
    lo = hi = None                                   # (确认的那一根, 价格)
    for t in range(S.n):
        A = S.atr[t]
        if lo is not None and t > lo[0]:
            if t - lo[0] > life or S.c[t] < lo[1]:
                lo = None
            elif A > 0 and S.l[t] <= lo[1] + 0.25 * A and S.c[t] > lo[1]:
                _put(sig, stop, tgt, t, 1, lo[1] - sl * A); lo = None
        if hi is not None and t > hi[0]:
            if t - hi[0] > life or S.c[t] > hi[1]:
                hi = None
            elif A > 0 and S.h[t] >= hi[1] - 0.25 * A and S.c[t] < hi[1]:
                _put(sig, stop, tgt, t, -1, hi[1] + sl * A); hi = None
        j = t - k
        if j >= 50 and (sh[j] or sl_[j]):
            if S.qv[j] >= mult * (cs[j] - cs[j - 50]) / 50.0:
                if sl_[j]:
                    lo = (t, S.l[j])
                if sh[j]:
                    hi = (t, S.h[j])
    return sig, stop, tgt


# ---------- 4. 旗形 ----------

def sig_flag(S, pole=4.0, span=12, nmin=5, nmax=24, retr=0.5, **_):
    """旗杆：到这一根为止的 12 根里，从最低价涨到这一根的最高价 ≥ 4 个 ATR，而且这一根的最高价是这 12 根里最高的。
    旗面：之后 5 到 24 根，最低价都没有跌回旗杆的一半以下。收盘第一次高于旗杆和旗面的最高价：做多，止损在旗面最低价下方 0.1 个 ATR。下跌对称。"""
    sig, stop, tgt = _out(S.n)
    up = dn = None                                   # [旗杆那一根, 旗杆高点, 旗杆高度, 旗面最高, 旗面最低]
    for t in range(span, S.n):
        A = S.atr[t]
        if not A > 0:
            up = dn = None
            continue
        lo12, hi12 = S.l[t - span + 1: t + 1].min(), S.h[t - span + 1: t + 1].max()
        new_up = S.h[t] >= hi12 and S.h[t] - lo12 >= pole * A
        new_dn = S.l[t] <= lo12 and hi12 - S.l[t] >= pole * A
        if up is not None:
            p, ph, ht, fh, fl = up
            n = t - p
            if S.l[t] < ph - retr * ht or n > nmax + 1:
                up = None
            elif S.c[t] > max(ph, fh):
                if n - 1 >= nmin:
                    _put(sig, stop, tgt, t, 1, fl - 0.1 * A)
                up = None
            else:
                up[3], up[4] = max(fh, S.h[t]), min(fl, S.l[t])
        if dn is not None:
            p, pl, ht, fh, fl = dn
            n = t - p
            if S.h[t] > pl + retr * ht or n > nmax + 1:
                dn = None
            elif S.c[t] < min(pl, fl):
                if n - 1 >= nmin:
                    _put(sig, stop, tgt, t, -1, fh + 0.1 * A)
                dn = None
            else:
                dn[3], dn[4] = max(fh, S.h[t]), min(fl, S.l[t])
        if new_up:
            up = [t, S.h[t], S.h[t] - lo12, -np.inf, np.inf]
        if new_dn:
            dn = [t, S.l[t], hi12 - S.l[t], -np.inf, np.inf]
    return sig, stop, tgt


# ---------- 5. 楔形 ----------

def sig_wedge(S, k=5, look=120, minw=2.0, **_):
    """最近两个摆动高点 a1、a2 和两个摆动低点 b1、b2（左右各 5 根，都在最近 120 根以内）。上升楔形：高点、低点都一个比一个高，下边线比上边线陡（两线收敛），
    起点处宽度 ≥ 2 个 ATR；收盘跌破下边线：做空，止损在 a2 上方 0.1 个 ATR。下降楔形对称：收盘站上上边线做多，止损在 b2 下方。每个楔形只做一次。"""
    sh, sl_ = G.swings(S.h, S.l, k)
    sig, stop, tgt = _out(S.n)
    hs, ls = [], []
    w = None                                         # (方向, 上线(i1,p1,i2,p2), 下线, 最后一个点的位置)
    for t in range(S.n):
        A = S.atr[t]
        if w is not None and t > w[3]:
            d, U, Lw, last = w
            vu = U[3] + (U[3] - U[1]) / (U[2] - U[0]) * (t - U[2])
            vl = Lw[3] + (Lw[3] - Lw[1]) / (Lw[2] - Lw[0]) * (t - Lw[2])
            if vu <= vl or t - last > look:
                w = None
            elif d == -1 and S.c[t] < vl:
                if A > 0:
                    _put(sig, stop, tgt, t, -1, U[3] + 0.1 * A)
                w = None
            elif d == 1 and S.c[t] > vu:
                if A > 0:
                    _put(sig, stop, tgt, t, 1, Lw[3] - 0.1 * A)
                w = None
            elif (d == -1 and S.c[t] > vu) or (d == 1 and S.c[t] < vl):
                w = None
        j = t - k
        if j >= 0 and (sh[j] or sl_[j]):
            if sh[j]:
                hs.append((j, S.h[j]))
            if sl_[j]:
                ls.append((j, S.l[j]))
            if len(hs) >= 2 and len(ls) >= 2 and A > 0:
                (i1, p1), (i2, p2) = hs[-2], hs[-1]
                (j1, q1), (j2, q2) = ls[-2], ls[-1]
                if min(i1, j1) >= t - look and p1 - q1 >= minw * A:
                    su, sd = (p2 - p1) / (i2 - i1), (q2 - q1) / (j2 - j1)
                    if su > 0 and sd > 0 and sd > su:
                        w = (-1, (i1, p1, i2, p2), (j1, q1, j2, q2), t)
                    elif su < 0 and sd < 0 and su < sd:
                        w = (1, (i1, p1, i2, p2), (j1, q1, j2, q2), t)
                    else:
                        w = None
                else:
                    w = None
    return sig, stop, tgt


# ---------- 6. Nadaraya-Watson 包络（不重绘的写法） ----------

_NW = {}


def _nw(S, h=8.0, L=40, n=100):
    key = (S.id, S.n, h, L, n)
    if key in _NW:
        return _NW[key]
    wts = np.exp(-(np.arange(L) ** 2) / (2 * h * h))[::-1]          # 最后一个权重对应当根
    y = np.full(S.n, np.nan)
    if S.n >= L:
        y[L - 1:] = np.lib.stride_tricks.sliding_window_view(S.c, L) @ wts / wts.sum()
    err = np.abs(S.c - y)
    mae = np.full(S.n, np.nan)
    if S.n >= L + n:
        cs = np.cumsum(np.r_[0.0, np.nan_to_num(err)])
        mae[L + n - 2:] = (cs[L + n - 1:] - cs[L - 1: -n]) / n
    _NW[key] = (y, mae)
    return _NW[key]


def sig_nw(S, h=8.0, mult=3.0, sl=1.5, **_):
    """高斯核回归线：只用当根和之前 39 根的收盘价加权平均（权重按距离用高斯函数，带宽 8），不用之后的数据。带子 = 回归线 ± 3 × 最近 100 根“收盘价离回归线的距离”的平均。
    收盘第一次跌破下带：做多，止损 1.5 个 ATR，止盈在回归线。上带对称做空。"""
    y, mae = _nw(S, h)
    lo, hi = y - mult * mae, y + mult * mae
    sig, stop, tgt = _out(S.n)
    for t in range(1, S.n):
        A = S.atr[t]
        if not (A > 0 and np.isfinite(lo[t]) and np.isfinite(lo[t - 1])):
            continue
        if S.c[t] < lo[t] and S.c[t - 1] >= lo[t - 1]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A, y[t])
        elif S.c[t] > hi[t] and S.c[t - 1] <= hi[t - 1]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A, y[t])
    return sig, stop, tgt


# ---------- 7. 线性回归通道 ----------

_RG = {}


def _reg(S, n=100):
    key = (S.id, S.n, n)
    if key in _RG:
        return _RG[key]
    end, sd = np.full(S.n, np.nan), np.full(S.n, np.nan)
    if S.n >= n:
        W = np.lib.stride_tricks.sliding_window_view(S.c, n)
        x = np.arange(n) - (n - 1) / 2.0
        mean = W.mean(1)
        beta = (W * x).sum(1) / (x * x).sum()
        e = mean + beta * x[-1]
        res2 = ((W - mean[:, None]) ** 2).sum(1) - beta * beta * (x * x).sum()
        end[n - 1:], sd[n - 1:] = e, np.sqrt(np.maximum(res2, 0.0) / n)
    _RG[key] = (end, sd)
    return _RG[key]


def sig_reg(S, n=100, mult=2.0, sl=1.5, **_):
    """最近 100 根收盘价的线性回归线，通道 = 回归线当根的值 ± 2 × 残差的标准差。收盘第一次跌破下沿：做多，止损 1.5 个 ATR，止盈在回归线当根的值。上沿对称做空。"""
    e, sd = _reg(S, n)
    lo, hi = e - mult * sd, e + mult * sd
    sig, stop, tgt = _out(S.n)
    for t in range(1, S.n):
        A = S.atr[t]
        if not (A > 0 and np.isfinite(lo[t]) and np.isfinite(lo[t - 1])):
            continue
        if S.c[t] < lo[t] and S.c[t - 1] >= lo[t - 1]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A, e[t])
        elif S.c[t] > hi[t] and S.c[t - 1] <= hi[t - 1]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A, e[t])
    return sig, stop, tgt


# ---------- 8、9. NR7、内包线 ----------

def _break_after(S, setup, hi, lo, wait):
    """setup[j] 为真的那一根之后 wait 根以内，第一根收盘高于 hi[j] 的做多（止损 lo[j] 外面），低于 lo[j] 的做空。新的 setup 会顶掉旧的。"""
    sig, stop, tgt = _out(S.n)
    cur = None
    for t in range(S.n):
        if cur is not None:
            j = cur
            A = S.atr[t]
            if t - j > wait:
                cur = None
            elif A > 0 and S.c[t] > hi[j]:
                _put(sig, stop, tgt, t, 1, lo[j] - 0.1 * A); cur = None
            elif A > 0 and S.c[t] < lo[j]:
                _put(sig, stop, tgt, t, -1, hi[j] + 0.1 * A); cur = None
        if setup[t]:
            cur = t
    return sig, stop, tgt


def sig_nr7(S, n=7, wait=3, **_):
    """NR7：这一根的高低差是最近 7 根里最小的。之后 3 根以内，第一根收盘高于它的最高价：做多，止损在它的最低价下方 0.1 个 ATR；低于它的最低价：做空。"""
    r = S.h - S.l
    setup = np.zeros(S.n, bool)
    if S.n > n:
        setup[n - 1:] = r[n - 1:] <= np.lib.stride_tricks.sliding_window_view(r, n).min(1)
        setup[n - 1:] &= r[n - 1:] < np.lib.stride_tricks.sliding_window_view(r, n)[:, :-1].min(1)
    return _break_after(S, setup, S.h, S.l, wait)


def sig_inside(S, wait=3, **_):
    """内包线：这一根的最高价不高于、最低价不低于前一根（母线）。之后 3 根以内，第一根收盘高于母线最高价：做多，止损在母线最低价下方 0.1 个 ATR；低于母线最低价：做空。"""
    setup = np.zeros(S.n, bool)
    setup[1:] = (S.h[1:] <= S.h[:-1]) & (S.l[1:] >= S.l[:-1])
    mh, ml = np.r_[np.nan, S.h[:-1]], np.r_[np.nan, S.l[:-1]]
    return _break_after(S, setup, mh, ml, wait)


# ---------- 10–12. Ehlers ----------

_EH = {}


def _mama(S, fast=0.5, slow=0.05):
    key = ("mama", S.id, S.n, fast, slow)
    if key in _EH:
        return _EH[key]
    p = ((S.h + S.l) / 2.0).tolist()
    n = S.n
    sm, det, I1, Q1, jI, jQ, I2, Q2, Re, Im, per, ph = ([0.0] * n for _ in range(12))
    mama, fama = [0.0] * n, [0.0] * n
    for i in range(n):
        if i < 6:
            mama[i] = fama[i] = p[i]
            per[i] = 6.0
            continue
        adj = 0.075 * per[i - 1] + 0.54
        sm[i] = (4 * p[i] + 3 * p[i - 1] + 2 * p[i - 2] + p[i - 3]) / 10.0
        det[i] = (0.0962 * sm[i] + 0.5769 * sm[i - 2] - 0.5769 * sm[i - 4] - 0.0962 * sm[i - 6]) * adj
        Q1[i] = (0.0962 * det[i] + 0.5769 * det[i - 2] - 0.5769 * det[i - 4] - 0.0962 * det[i - 6]) * adj
        I1[i] = det[i - 3]
        jI[i] = (0.0962 * I1[i] + 0.5769 * I1[i - 2] - 0.5769 * I1[i - 4] - 0.0962 * I1[i - 6]) * adj
        jQ[i] = (0.0962 * Q1[i] + 0.5769 * Q1[i - 2] - 0.5769 * Q1[i - 4] - 0.0962 * Q1[i - 6]) * adj
        I2[i] = 0.2 * (I1[i] - jQ[i]) + 0.8 * I2[i - 1]
        Q2[i] = 0.2 * (Q1[i] + jI[i]) + 0.8 * Q2[i - 1]
        Re[i] = 0.2 * (I2[i] * I2[i - 1] + Q2[i] * Q2[i - 1]) + 0.8 * Re[i - 1]
        Im[i] = 0.2 * (I2[i] * Q2[i - 1] - Q2[i] * I2[i - 1]) + 0.8 * Im[i - 1]
        pr = per[i - 1]
        if Im[i] != 0.0 and Re[i] != 0.0:
            a = math.atan(Im[i] / Re[i])
            if a != 0.0:
                pr = 2 * math.pi / a
        pr = min(pr, 1.5 * per[i - 1]); pr = max(pr, 0.67 * per[i - 1])
        pr = min(max(pr, 6.0), 50.0)
        per[i] = 0.2 * pr + 0.8 * per[i - 1]
        ph[i] = math.degrees(math.atan(Q1[i] / I1[i])) if I1[i] != 0.0 else ph[i - 1]
        dp = max(ph[i - 1] - ph[i], 1.0)
        al = max(fast / dp, slow)
        mama[i] = al * p[i] + (1 - al) * mama[i - 1]
        fama[i] = 0.5 * al * mama[i] + (1 - 0.5 * al) * fama[i - 1]
    _EH[key] = (np.array(mama), np.array(fama))
    return _EH[key]


def _ssf(x, period):
    a1 = math.exp(-1.414 * math.pi / period)
    b1 = 2 * a1 * math.cos(1.414 * math.pi / period)
    c2, c3 = b1, -a1 * a1
    c1 = 1 - c2 - c3
    out = [0.0] * len(x)
    for i in range(2, len(x)):
        out[i] = c1 * (x[i] + x[i - 1]) / 2.0 + c2 * out[i - 1] + c3 * out[i - 2]
    return out


def _ebsw(S, dur=40, ssf=10):
    key = ("ebsw", S.id, S.n, dur, ssf)
    if key in _EH:
        return _EH[key]
    c = S.c.tolist()
    a1 = (1 - math.sin(2 * math.pi / dur)) / math.cos(2 * math.pi / dur)
    hp = [0.0] * S.n
    for i in range(1, S.n):
        hp[i] = 0.5 * (1 + a1) * (c[i] - c[i - 1]) + a1 * hp[i - 1]
    f = _ssf(hp, ssf)
    w = np.zeros(S.n)
    for i in range(2, S.n):
        pw = (f[i] * f[i] + f[i - 1] * f[i - 1] + f[i - 2] * f[i - 2]) / 3.0
        w[i] = (f[i] + f[i - 1] + f[i - 2]) / 3.0 / math.sqrt(pw) if pw > 0 else 0.0
    _EH[key] = w
    return w


def _roof(S, hp_len=48, ssf=10):
    key = ("roof", S.id, S.n, hp_len, ssf)
    if key in _EH:
        return _EH[key]
    c = S.c.tolist()
    ang = 0.707 * 2 * math.pi / hp_len
    a1 = (math.cos(ang) + math.sin(ang) - 1) / math.cos(ang)
    hp = [0.0] * S.n
    for i in range(2, S.n):
        hp[i] = (1 - a1 / 2) ** 2 * (c[i] - 2 * c[i - 1] + c[i - 2]) + 2 * (1 - a1) * hp[i - 1] - (1 - a1) ** 2 * hp[i - 2]
    _EH[key] = np.array(_ssf(hp, ssf))
    return _EH[key]


def _cross(S, a, b, sl, warm=200):
    """a 上穿 b 做多、下穿做空，止损 sl 个 ATR；每段开头 warm 根不做（滤波器预热）。"""
    sig, stop, tgt = _out(S.n)
    for t in range(max(1, warm), S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        if a[t] > b[t] and a[t - 1] <= b[t - 1]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif a[t] < b[t] and a[t - 1] >= b[t - 1]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


def sig_mama(S, fast=0.5, slow=0.05, sl=1.5, **_):
    """Ehlers 的 MAMA / FAMA（自适应均线，快慢上限 0.5、0.05）：MAMA 上穿 FAMA 做多，下穿做空，止损 1.5 个 ATR。"""
    m, f = _mama(S, fast, slow)
    return _cross(S, m, f, sl)


def sig_ebsw(S, dur=40, th=0.85, sl=1.5, **_):
    """Ehlers 的 Even Better Sinewave（高通 40、超级平滑 10）：指标上穿 +0.85 做多，下穿 −0.85 做空，止损 1.5 个 ATR。"""
    w = _ebsw(S, dur)
    sig, stop, tgt = _out(S.n)
    for t in range(200, S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        if w[t] > th and w[t - 1] <= th:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif w[t] < -th and w[t - 1] >= -th:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


def sig_roof(S, hp_len=48, ssf=10, sl=1.5, **_):
    """Ehlers 的 Roofing 滤波器（两极高通 48、超级平滑 10）：在零轴下方拐头向上（这一根比上一根高、上一根不比再上一根高、上一根小于 0）做多；零轴上方拐头向下做空。止损 1.5 个 ATR。"""
    r = _roof(S, hp_len, ssf)
    sig, stop, tgt = _out(S.n)
    for t in range(200, S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        if r[t] > r[t - 1] and r[t - 1] <= r[t - 2] and r[t - 1] < 0:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif r[t] < r[t - 1] and r[t - 1] >= r[t - 2] and r[t - 1] > 0:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


# ---------- 13. 等高、等低被扫 ----------

def sig_eq(S, k=3, tol=0.1, lo=4, hi=60, life=60, **_):
    """两个已确认的摆动高点（左右各 3 根）相隔 4–60 根、最高价相差不超过 0.1 个 ATR，算“等高”，价位取两者里高的。之后 60 根以内，某一根最高价冲过这个价位、收盘回到它下面：做空，
    止损在这一根最高价上方 0.1 个 ATR。收盘站上这个价位就作废，每组只做一次。等低对称做多。"""
    sh, sl_ = G.swings(S.h, S.l, k)
    sig, stop, tgt = _out(S.n)
    ph = pl = None
    eh = el = None                                   # (确认的那一根, 价位)
    for t in range(S.n):
        A = S.atr[t]
        if eh is not None and t > eh[0]:
            if t - eh[0] > life or S.c[t] > eh[1]:
                eh = None
            elif A > 0 and S.h[t] > eh[1] and S.c[t] < eh[1]:
                _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A); eh = None
        if el is not None and t > el[0]:
            if t - el[0] > life or S.c[t] < el[1]:
                el = None
            elif A > 0 and S.l[t] < el[1] and S.c[t] > el[1]:
                _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A); el = None
        j = t - k
        if j >= 0 and A > 0:
            if sh[j]:
                if ph is not None and lo <= j - ph <= hi and abs(S.h[j] - S.h[ph]) <= tol * A and S.h[j + 1: t + 1].max() <= max(S.h[j], S.h[ph]):
                    eh = (t, max(S.h[j], S.h[ph]))
                ph = j
            if sl_[j]:
                if pl is not None and lo <= j - pl <= hi and abs(S.l[j] - S.l[pl]) <= tol * A and S.l[j + 1: t + 1].min() >= min(S.l[j], S.l[pl]):
                    el = (t, min(S.l[j], S.l[pl]))
                pl = j
    return sig, stop, tgt


# ---------- 14. 折价区顺势（溢价区顺势做空） ----------

def sig_pd(S, k=3, kr=10, **_):
    """结构方向用 1 小时的结构突破（摆动点左右各 3 根）。结构向上时，区间 = 最近一个已确认的大摆动低点（左右各 10 根）到它之后的最高价。
    收盘在区间中点以下（折价区）、这一根收阳而上一根收阴：做多，止损在区间低点下方 0.1 个 ATR，止盈在区间高点。每个区间只做一次。结构向下对称（溢价区做空）。"""
    ev, _ = _structure(S, k)
    sh, sl_ = G.swings(S.h, S.l, kr)
    sig, stop, tgt = _out(S.n)
    state = 0
    rl = rh = None                                   # [起点位置, 起点价, 之后的极值, 用过没有]
    for t in range(1, S.n):
        if ev[t] != 0:
            state = 1 if ev[t] > 0 else -1
        j = t - kr
        if j >= 0:
            if sl_[j]:
                rl = [j, S.l[j], S.h[j: t + 1].max(), False]
            if sh[j]:
                rh = [j, S.h[j], S.l[j: t + 1].min(), False]
        A = S.atr[t]
        if rl is not None:
            rl[2] = max(rl[2], S.h[t])
            if S.c[t] < rl[1]:
                rl = None
            elif state == 1 and not rl[3] and A > 0 and S.c[t] < (rl[1] + rl[2]) / 2.0 and S.c[t] > S.o[t] and S.c[t - 1] < S.o[t - 1]:
                _put(sig, stop, tgt, t, 1, rl[1] - 0.1 * A, rl[2]); rl[3] = True
        if rh is not None:
            rh[2] = min(rh[2], S.l[t])
            if S.c[t] > rh[1]:
                rh = None
            elif state == -1 and not rh[3] and A > 0 and S.c[t] > (rh[1] + rh[2]) / 2.0 and S.c[t] < S.o[t] and S.c[t - 1] > S.o[t - 1]:
                _put(sig, stop, tgt, t, -1, rh[1] + 0.1 * A, rh[2]); rh[3] = True
    return sig, stop, tgt


SIG = {"avwap": sig_avwap, "cvd": sig_cvd, "hvn": sig_hvn, "flag": sig_flag, "wedge": sig_wedge, "nw": sig_nw, "reg": sig_reg,
       "nr7": sig_nr7, "ib": sig_inside, "mama": sig_mama, "ebsw": sig_ebsw, "roof": sig_roof, "eq": sig_eq, "pd": sig_pd}
