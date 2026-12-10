# -*- coding: utf-8 -*-
"""
第十二轮的信号：双底双顶、头肩、收敛三角形（用摆动点），缠论的一买、二买、三买（用笔）。
每个函数返回三列：sig（+1 做多，−1 做空，0 没有）、stop（止损价）、tgt（止盈价，NaN 表示用 2R）。
信号都在那一根收盘时才知道，下一根开盘进场。规则见《事先登记_第十二轮.md》。
"""
import numpy as np

import pa_engine as G

WIN = 60          # 形态确认以后，最多等多少根来突破


def ema(x, n):
    out = np.empty(len(x))
    a = 2.0 / (n + 1.0)
    e = float(x[0])
    for i in range(len(x)):
        e = x[i] if i == 0 else a * x[i] + (1 - a) * e
        out[i] = e
    return out


def macd(c, hist=False):
    """和第十一轮相同：MACD 线（12 日 EMA 减 26 日 EMA）；hist=True 时返回 MACD 柱（MACD 线减 9 日信号线）。前 33 根不用。"""
    m = ema(c, 12) - ema(c, 26)
    x = m - ema(m, 9) if hist else m
    x[:33] = np.nan
    return x


def _out(n):
    return np.zeros(n, np.int8), np.full(n, np.nan), np.full(n, np.nan)


def _put(sig, stop, tgt, t, d, s, g=np.nan):
    if sig[t] != 0 and sig[t] != d:          # 同一根两个方向都有信号：不做
        sig[t] = 0
        stop[t] = tgt[t] = np.nan
        return
    sig[t], stop[t], tgt[t] = d, s, g


# ---------------- 双底、双顶 ----------------

def sig_double(S, k=3, tol=0.5, minh=1.5, mm=False, **_):
    sh, sl = G.swings(S.h, S.l, k)
    h, l, c, atr = S.h.tolist(), S.l.tolist(), S.c.tolist(), S.atr.tolist()
    n = S.n
    sig, stop, tgt = _out(n)
    lows, highs = [], []
    armL = armS = None
    for t in range(n):
        A = atr[t]
        if armL is not None:
            if l[t] < armL[1] or t - armL[2] > WIN:
                armL = None
            elif c[t] > armL[0]:
                H, low, b, ht = armL
                _put(sig, stop, tgt, t, 1, low - 0.1 * A, H + ht if mm else np.nan)
                armL = None
        if armS is not None:
            if h[t] > armS[1] or t - armS[2] > WIN:
                armS = None
            elif c[t] < armS[0]:
                L, top, b, ht = armS
                _put(sig, stop, tgt, t, -1, top + 0.1 * A, L - ht if mm else np.nan)
                armS = None
        j = t - k
        if j < 0 or not A > 0:
            if j >= 0:
                if sl[j]:
                    lows.append(j)
                if sh[j]:
                    highs.append(j)
            continue
        if sl[j]:
            if lows:
                a, b = lows[-1], j
                if 6 <= b - a <= 120 and abs(l[b] - l[a]) <= tol * A:
                    H = max(h[a:b + 1])
                    bot = min(l[a], l[b])
                    if H - bot >= minh * A and max(c[b + 1:t + 1]) <= H:
                        armL = (H, bot, b, H - bot)
            lows.append(j)
        if sh[j]:
            if highs:
                a, b = highs[-1], j
                if 6 <= b - a <= 120 and abs(h[b] - h[a]) <= tol * A:
                    L = min(l[a:b + 1])
                    top = max(h[a], h[b])
                    if top - L >= minh * A and min(c[b + 1:t + 1]) >= L:
                        armS = (L, top, b, top - L)
            highs.append(j)
    return sig, stop, tgt


# ---------------- 头肩底、头肩顶 ----------------

def _neck(p, x):
    n1, N1, n2, N2, flat = p
    return max(N1, N2) if flat else N1 + (N2 - N1) * (x - n1) / (n2 - n1)


def _neck_s(p, x):
    n1, N1, n2, N2, flat = p
    return min(N1, N2) if flat else N1 + (N2 - N1) * (x - n1) / (n2 - n1)


def sig_hs(S, k=3, tol=1.0, flat=False, stop_head=False, **_):
    sh, sl = G.swings(S.h, S.l, k)
    h, l, c, atr = S.h.tolist(), S.l.tolist(), S.c.tolist(), S.atr.tolist()
    n = S.n
    sig, stop, tgt = _out(n)
    lows, highs = [], []
    armL = armS = None
    for t in range(n):
        A = atr[t]
        if armL is not None:
            p, rs, hd, cc = armL
            if l[t] < rs or t - cc > WIN:
                armL = None
            elif c[t] > _neck(p, t):
                _put(sig, stop, tgt, t, 1, (hd if stop_head else rs) - 0.1 * A)
                armL = None
        if armS is not None:
            p, rs, hd, cc = armS
            if h[t] > rs or t - cc > WIN:
                armS = None
            elif c[t] < _neck_s(p, t):
                _put(sig, stop, tgt, t, -1, (hd if stop_head else rs) + 0.1 * A)
                armS = None
        j = t - k
        if j < 0:
            continue
        if sl[j]:
            if len(lows) >= 2 and A > 0:
                a, b, cc = lows[-2], lows[-1], j
                if l[b] < l[a] and l[b] < l[cc] and abs(l[a] - l[cc]) <= tol * A and min(l[a], l[cc]) - l[b] >= 0.5 * A and cc - a <= 200:
                    n1 = a + int(np.argmax(h[a:b + 1]))
                    n2 = b + int(np.argmax(h[b:cc + 1]))
                    if n1 < n2:
                        p = (n1, h[n1], n2, h[n2], flat)
                        if min(h[n1], h[n2]) - l[b] >= 1.5 * A and all(c[x] <= _neck(p, x) for x in range(cc + 1, t + 1)):
                            armL = (p, l[cc], l[b], cc)
            lows.append(j)
        if sh[j]:
            if len(highs) >= 2 and A > 0:
                a, b, cc = highs[-2], highs[-1], j
                if h[b] > h[a] and h[b] > h[cc] and abs(h[a] - h[cc]) <= tol * A and h[b] - max(h[a], h[cc]) >= 0.5 * A and cc - a <= 200:
                    n1 = a + int(np.argmin(l[a:b + 1]))
                    n2 = b + int(np.argmin(l[b:cc + 1]))
                    if n1 < n2:
                        p = (n1, l[n1], n2, l[n2], flat)
                        if h[b] - max(l[n1], l[n2]) >= 1.5 * A and all(c[x] >= _neck_s(p, x) for x in range(cc + 1, t + 1)):
                            armS = (p, h[cc], h[b], cc)
            highs.append(j)
    return sig, stop, tgt


# ---------------- 收敛三角形 ----------------

def sig_tri(S, k=3, look=120, minw=2.0, stop_line=False, **_):
    sh, sl = G.swings(S.h, S.l, k)
    h, l, c, atr = S.h.tolist(), S.l.tolist(), S.c.tolist(), S.atr.tolist()
    n = S.n
    sig, stop, tgt = _out(n)
    lows, highs = [], []
    arm = None
    used = set()
    for t in range(n):
        A = atr[t]
        if arm is not None:
            a1, a2, b1, b2, last = arm
            U = h[a1] + (h[a2] - h[a1]) * (t - a1) / (a2 - a1)
            D = l[b1] + (l[b2] - l[b1]) * (t - b1) / (b2 - b1)
            if t - last > WIN or U <= D:
                arm = None
            elif c[t] > U:
                _put(sig, stop, tgt, t, 1, (D if stop_line else l[b2]) - 0.1 * A)
                arm = None
            elif c[t] < D:
                _put(sig, stop, tgt, t, -1, (U if stop_line else h[a2]) + 0.1 * A)
                arm = None
        j = t - k
        if j < 0:
            continue
        new = False
        if sl[j]:
            lows.append(j)
            new = True
        if sh[j]:
            highs.append(j)
            new = True
        if not new or len(highs) < 2 or len(lows) < 2 or not A > 0:
            continue
        a1, a2 = highs[-2], highs[-1]
        b1, b2 = lows[-2], lows[-1]
        if (a2, b2) in used:
            continue
        if not (h[a2] < h[a1] and l[b2] > l[b1] and max(a1, b1) < min(a2, b2) and t - min(a1, b1) <= look and h[a1] - l[b1] >= minw * A):
            continue
        U = h[a1] + (h[a2] - h[a1]) * (t - a1) / (a2 - a1)
        D = l[b1] + (l[b2] - l[b1]) * (t - b1) / (b2 - b1)
        if U - D < 0.5 * A:
            continue
        last = max(a2, b2)
        ok = True
        for x in range(last + 1, t + 1):
            Ux = h[a1] + (h[a2] - h[a1]) * (x - a1) / (a2 - a1)
            Dx = l[b1] + (l[b2] - l[b1]) * (x - b1) / (b2 - b1)
            if c[x] > Ux or c[x] < Dx:
                ok = False
                break
        if ok:
            arm = (a1, a2, b1, b2, last)
            used.add((a2, b2))
    return sig, stop, tgt


# ---------------- 缠论：包含处理、分型、笔 ----------------

def chan_fractals(h, l):
    """K 线包含处理后找分型。返回分型列表，每个是 (确认的那一根, 类型 +1 顶 / −1 底, 合并后 K 线的序号, 高, 低, 极值所在的那一根)。
    合并后第 j 根的分型，要等第 j+1 根合并 K 线出现（原始 K 线不被第 j 根包含）的那一根收盘才确认。"""
    Mh, Ml, Mhi, Mli = [], [], [], []
    out = []
    for i in range(len(h)):
        hi, lo = h[i], l[i]
        if Mh:
            ph, pl = Mh[-1], Ml[-1]
            if (hi <= ph and lo >= pl) or (hi >= ph and lo <= pl):
                up = len(Mh) < 2 or Mh[-1] > Mh[-2]
                if up:
                    if hi > ph:
                        Mh[-1], Mhi[-1] = hi, i
                    if lo > pl:
                        Ml[-1], Mli[-1] = lo, i
                else:
                    if hi < ph:
                        Mh[-1], Mhi[-1] = hi, i
                    if lo < pl:
                        Ml[-1], Mli[-1] = lo, i
                continue
        Mh.append(hi)
        Ml.append(lo)
        Mhi.append(i)
        Mli.append(i)
        m = len(Mh) - 1
        if m >= 2:
            j = m - 1
            if Mh[j] > Mh[j - 1] and Mh[j] > Mh[j + 1]:
                out.append((i, 1, j, Mh[j], Ml[j], Mhi[j]))
            elif Ml[j] < Ml[j - 1] and Ml[j] < Ml[j + 1]:
                out.append((i, -1, j, Mh[j], Ml[j], Mli[j]))
    return out


def chan_events(h, l, gap=4):
    """按时间顺序处理分型，生成笔的端点。每次端点变化（新的一笔成立，或者最后一个端点被更极端的同类分型替换）记一个事件：
    (确认的那一根, 当时的端点列表的副本)。端点是 (类型, 合并序号, 高, 低, 极值所在的那一根)。"""
    P = []
    ev = []
    for (i, typ, mi, fh, fl, raw) in chan_fractals(h, l):
        f = (typ, mi, fh, fl, raw)
        if not P:
            P.append(f)
            continue
        last = P[-1]
        if typ == last[0]:
            if (typ == 1 and fh > last[2]) or (typ == -1 and fl < last[3]):
                P[-1] = f
                ev.append((i, list(P[-7:])))
        else:
            top, bot = (last, f) if last[0] == 1 else (f, last)
            if mi - last[1] >= gap and top[2] > bot[2] and bot[3] < top[3]:
                P.append(f)
                ev.append((i, list(P[-7:])))
    return ev


def _area(hist, a, b, sign):
    """第 a 到第 b 根（含）MACD 柱里和笔同方向那一部分的面积。"""
    seg = hist[a:b + 1]
    if len(seg) == 0 or np.isnan(seg).any():
        return np.nan
    return float(np.sum(np.maximum(-seg, 0.0))) if sign < 0 else float(np.sum(np.maximum(seg, 0.0)))


def _peak(hist, a, b, sign):
    seg = hist[a:b + 1]
    if len(seg) == 0 or np.isnan(seg).any():
        return np.nan
    return float(max(0.0, -seg.min())) if sign < 0 else float(max(0.0, seg.max()))


def _beichi(hist, dif, P4, mode="area", dif_zero=False):
    """P4 = 最后四个端点 [x, 前一个同向端点, y, 当前端点]。当前端点比前一个同向端点更极端、力度更小 → 背驰。"""
    p0, p1, p2, p3 = P4
    d = p3[0]                                  # −1：当前是底（下跌笔结束）
    if d == -1:
        if not p3[3] < p1[3]:
            return False
    else:
        if not p3[2] > p1[2]:
            return False
    f = _area if mode == "area" else _peak
    cur = f(hist, p2[4], p3[4], d)
    prev = f(hist, p0[4], p1[4], d)
    if not (np.isfinite(cur) and np.isfinite(prev)) or not cur < prev:
        return False
    if dif_zero:
        v = dif[p3[4]]
        if not np.isfinite(v) or (d == -1 and not v < 0) or (d == 1 and not v > 0):
            return False
    return True


def sig_chan(S, which=3, gap=4, mode="area", dif_zero=False, stop_alt=False, above=0.0, need1=True, **_):
    h, l = S.h.tolist(), S.l.tolist()
    atr = S.atr
    hist = macd(S.c, hist=True)
    dif = macd(S.c, hist=False)
    n = S.n
    sig, stop, tgt = _out(n)
    used = set()
    for (i, P) in chan_events(h, l, gap):
        cur = P[-1]
        d = -cur[0]                            # 底 → 做多（+1），顶 → 做空（−1）
        tag = (P[-2][4], cur[0]) if len(P) >= 2 else None
        if tag is None or tag in used:
            continue
        A = atr[i]
        if not A > 0:
            continue
        ok, s = False, np.nan
        if which == 1 and len(P) >= 4:
            if _beichi(hist, dif, P[-4:], mode, dif_zero):
                ok = True
                s = cur[3] - 0.1 * A if d > 0 else cur[2] + 0.1 * A
        elif which == 2 and len(P) >= 6:
            prev = P[-3]                       # 前一个同向端点（应该是一买）
            first = _beichi(hist, dif, P[-6:-2], mode, False) if need1 else (prev[3] < P[-5][3] if d > 0 else prev[2] > P[-5][2])
            if first and ((d > 0 and cur[3] > prev[3]) or (d < 0 and cur[2] < prev[2])):
                ok = True
                if stop_alt:
                    s = prev[3] - 0.1 * A if d > 0 else prev[2] + 0.1 * A
                else:
                    s = cur[3] - 0.1 * A if d > 0 else cur[2] + 0.1 * A
        elif which == 3 and len(P) >= 6:
            q = P[-6:]
            if d > 0:
                ZG = min(q[0][2], q[2][2])
                ZD = max(q[1][3], q[3][3])
                if ZG > ZD and cur[3] > ZG + above * A:
                    ok = True
                    s = (ZG if stop_alt else cur[3]) - 0.1 * A
            else:
                ZD = max(q[0][3], q[2][3])
                ZG = min(q[1][2], q[3][2])
                if ZG > ZD and cur[2] < ZD - above * A:
                    ok = True
                    s = (ZD if stop_alt else cur[2]) + 0.1 * A
        if ok:
            used.add(tag)
            _put(sig, stop, tgt, i, d, s)
    return sig, stop, tgt


SIG = {"double": sig_double, "hs": sig_hs, "tri": sig_tri,
       "chan1": lambda S, **o: sig_chan(S, which=1, **o),
       "chan2": lambda S, **o: sig_chan(S, which=2, **o),
       "chan3": lambda S, **o: sig_chan(S, which=3, **o)}
