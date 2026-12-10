# -*- coding: utf-8 -*-
"""
第六十二轮（Footprint）、第六十三轮（多个指标组合、多周期共振）的信号，1 小时图，只做 BTC、ETH。
每个函数返回三列：sig（+1 做多，−1 做空，0 没有）、stop（止损价）、tgt（NaN 表示用 2R）。信号在那一根收盘时才知道，下一根开盘进场。规则见《事先登记_第六十二到六十六轮.md》。
"""
import os
import numpy as np
import pa_engine as G
from base43 import _out, _put, _rsi, _adx
from signals59 import sig_cam4
from signals49 import sig_mama

HERE = os.path.dirname(os.path.abspath(__file__))
_M1, _FP = {}, {}


def footprint(S, w=0.001, th=0.70, minshare=0.02, k=3):
    """按 Footprint IQ Pro 公开说明里的做法，用 1 分钟线把每根 1 小时 K 线拆成价格格子：每分钟的成交额记到这一分钟收盘价所在的格子（格子宽 w，按价格的比例）；这一分钟收盘比上一分钟高，整分钟的成交额算买，低算卖，持平各一半（脚本在 1 分钟模式下就是按小周期 K 线的涨跌分买卖的）。
    一个格子里 |买 − 卖| ÷ (买 + 卖) ≥ th（脚本默认 70%）、而且这个格子的成交额不小于整根的 minshare，算一个失衡格；上下相邻的 k 个以上同方向的失衡格是“堆叠失衡”。
    返回 (有没有买方堆叠, 有没有卖方堆叠, 整根按交易所记录的主动买卖算的 (买 − 卖) ÷ 成交额)；这一小时的 1 分钟线不满 50 根的是 False / NaN。"""
    key = (S.sym, S.t[0], S.n, w, th, minshare, k)
    if key in _FP:
        return _FP[key]
    if S.sym not in _M1:
        z = np.load(os.path.join(HERE, "data", "m1_%s.npz" % S.sym)); _M1[S.sym] = (z["t"], z["c"], z["qv"], z["tb"])
    t, c, qv, tb = _M1[S.sym]
    h0 = S.t // 60000
    a, b = np.searchsorted(t, h0), np.searchsorted(t, h0 + 60)
    row = np.floor(np.log(c) / np.log(1.0 + w)).astype(np.int64)
    dc = np.diff(c, prepend=c[0]); up = np.where(dc > 0, 1.0, np.where(dc < 0, 0.0, 0.5))      # 这一分钟收盘比上一分钟高算买、低算卖、持平各一半
    sb, ss, dr = np.zeros(S.n, bool), np.zeros(S.n, bool), np.full(S.n, np.nan)
    for i in range(S.n):
        if b[i] - a[i] < 50:
            continue
        r, q, bu = row[a[i]:b[i]], qv[a[i]:b[i]], tb[a[i]:b[i]]
        tot = q.sum()
        if not tot > 0:
            continue
        dr[i] = (2.0 * bu.sum() - tot) / tot
        u, inv = np.unique(r, return_inverse=True)
        vq, vb = np.bincount(inv, q), np.bincount(inv, q * up[a[i]:b[i]])      # 格子里的买量：收涨的那些分钟的成交额（脚本的算法）
        d = 2.0 * vb - vq
        with np.errstate(divide="ignore", invalid="ignore"):
            flag = np.where((vq >= minshare * tot) & (np.abs(d) >= th * vq), np.sign(d), 0.0)
        run, prev = 0, 0.0
        for j in range(len(u)):
            if flag[j] != 0 and flag[j] == prev and u[j] == u[j - 1] + 1:
                run += 1
            else:
                run = 1 if flag[j] != 0 else 0
            prev = flag[j]
            if run >= k:
                if flag[j] > 0:
                    sb[i] = True
                else:
                    ss[i] = True
    _FP[key] = (sb, ss, dr)
    return _FP[key]


def sig_fp_stack(S, th=0.70, k=3, w=0.001, sl=1.5, **_):
    """堆叠失衡顺着做：这一根里有买方堆叠失衡、没有卖方的：做多；反过来做空。止损 1.5 个 ATR。"""
    sb, ss, _d = footprint(S, w=w, th=th, k=k)
    sig, stop, tgt = _out(S.n)
    for t in np.flatnonzero(sb ^ ss):
        A = S.atr[t]
        if A > 0:
            d = 1 if sb[t] else -1
            _put(sig, stop, tgt, t, d, S.c[t] - d * sl * A)
    return sig, stop, tgt


def sig_fp_absorb(S, dth=0.10, minr=0.5, sl=1.5, **_):
    """吸收：整根主动卖出明显多于主动买入（(买 − 卖) ÷ 成交额 ≤ −dth），K 线却收涨、振幅不小于 minr 个 ATR：做多；反过来做空。止损 1.5 个 ATR。"""
    _a, _b, dr = footprint(S)
    sig, stop, tgt = _out(S.n)
    for t in range(1, S.n):
        A = S.atr[t]
        if not (A > 0 and dr[t] == dr[t] and S.h[t] - S.l[t] >= minr * A):
            continue
        if dr[t] <= -dth and S.c[t] > S.o[t]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif dr[t] >= dth and S.c[t] < S.o[t]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


# ---------------- 组合、多周期共振 ----------------

def _ema(x, n):
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    a = 2.0 / (n + 1); v = x[:n].mean(); out[n - 1] = v
    for i in range(n, len(x)):
        v = a * x[i] + (1 - a) * v; out[i] = v
    return out


def _keep(S, base, ok):
    """只留下 ok[t, 方向] 为真的信号。"""
    sig, stop, tgt = base
    sig, stop, tgt = sig.copy(), stop.copy(), tgt.copy()
    for t in np.flatnonzero(sig):
        if not ok(t, int(sig[t])):
            sig[t] = 0; stop[t] = tgt[t] = np.nan
    return sig, stop, tgt


def sig_cam4_mtf(S, mult=1.1, **_):
    """Camarilla H4 / L4 突破，加上 4 小时结构方向一致（做多要 4 小时看多）。"""
    return _keep(S, sig_cam4(S, mult=mult), lambda t, d: S.bias[t] == d)


def sig_mama_mtf(S, n=200, sl=1.5, **_):
    """MAMA / FAMA 交叉，加上 4 小时结构方向一致、而且收盘在 200 根指数均线的同一侧。"""
    e = _ema(S.c, n)
    return _keep(S, sig_mama(S, sl=sl), lambda t, d: S.bias[t] == d and e[t] == e[t] and d * (S.c[t] - e[t]) > 0)


def sig_rsi_bb_vol(S, rsi=30.0, bb=2.0, vol=1.5, n=20, sl=1.5, **_):
    """RSI + 布林带 + 放量：RSI(14) < 30、收盘在布林带（20, 2）下轨下方、成交额大于之前 20 根平均的 1.5 倍：做多；RSI > 70、收盘在上轨上方、放量：做空。止损 1.5 个 ATR。"""
    sig, stop, tgt = _out(S.n)
    if S.n <= n + 15:
        return sig, stop, tgt
    r = _rsi(S.c, 14)
    w = np.lib.stride_tricks.sliding_window_view(S.c, n); mid, sd = np.full(S.n, np.nan), np.full(S.n, np.nan)
    mid[n - 1:], sd[n - 1:] = w.mean(1), w.std(1)
    av = np.full(S.n, np.nan); av[n:] = np.lib.stride_tricks.sliding_window_view(S.qv, n).mean(1)[:-1]
    for t in range(n, S.n):
        A = S.atr[t]
        if not (A > 0 and r[t] == r[t] and S.qv[t] > vol * av[t]):
            continue
        if r[t] < rsi and S.c[t] < mid[t] - bb * sd[t]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif r[t] > 100 - rsi and S.c[t] > mid[t] + bb * sd[t]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


def sig_triple(S, fast=20, slow=50, adx=25.0, sl=1.5, **_):
    """趋势 + 动量 + 强度三重确认：20 根指数均线在 50 根上方、MACD（12, 26, 9）柱子由负转正、ADX(14) > 25：做多；全部反过来做空。止损 1.5 个 ATR。"""
    sig, stop, tgt = _out(S.n)
    ef, es = _ema(S.c, fast), _ema(S.c, slow)
    line = _ema(S.c, 12) - _ema(S.c, 26)
    sg = np.full(S.n, np.nan); ok = np.flatnonzero(np.isfinite(line))
    if len(ok) > 9:
        sg[ok[0]:] = _ema(line[ok[0]:], 9)
    hist = line - sg
    ad = _adx(S.h, S.l, S.c, 14)
    ad = ad[0] if isinstance(ad, tuple) else ad
    for t in range(1, S.n):
        A = S.atr[t]
        if not (A > 0 and hist[t] == hist[t] and hist[t - 1] == hist[t - 1] and es[t] == es[t] and ad[t] > adx):
            continue
        if ef[t] > es[t] and hist[t] > 0 >= hist[t - 1]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif ef[t] < es[t] and hist[t] < 0 <= hist[t - 1]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


SIG = {"fp_stack": sig_fp_stack, "fp_absorb": sig_fp_absorb, "cam4_mtf": sig_cam4_mtf, "mama_mtf": sig_mama_mtf, "rsi_bb_vol": sig_rsi_bb_vol, "triple": sig_triple}
