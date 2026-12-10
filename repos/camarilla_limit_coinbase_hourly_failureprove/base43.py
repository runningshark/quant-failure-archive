# -*- coding: utf-8 -*-
"""
第四十三到四十六轮的信号：TradingView 上流行、之前没测过的 18 种进场规则，按最常见的写法各写一条。
每个函数返回三列：sig（+1 做多，−1 做空，0 没有）、stop（止损价）、tgt（止盈价，NaN 表示用 2R）。
信号都在那一根收盘时才知道，下一根开盘进场。规则见各轮的《事先登记》。
"""
import numpy as np

import pa_engine as G

H1, DAY = G.H1, G.DAY
PEERS = {}          # 合约 → Series 列表；SMT 背离要用到另一个合约，由 specs 填


def _out(n):
    return np.zeros(n, np.int8), np.full(n, np.nan), np.full(n, np.nan)


def _put(sig, stop, tgt, t, d, s, g=np.nan):
    if sig[t] != 0 and sig[t] != d:          # 同一根两个方向都有信号：不做
        sig[t] = 0
        stop[t] = tgt[t] = np.nan
        return
    sig[t], stop[t], tgt[t] = d, s, g


def _hours(S):
    return ((S.t // H1) % 24).astype(int), (S.t // DAY).astype(np.int64)


def _roll_prev_max(x, n):
    """out[t] = x[t-n..t-1] 的最大值（不含当根），不足 n 根是 NaN。"""
    out = np.full(len(x), np.nan)
    if len(x) > n:
        out[n:] = np.lib.stride_tricks.sliding_window_view(x, n).max(1)[:-1]
    return out


def _roll_prev_min(x, n):
    return -_roll_prev_max(-x, n)


def _zigzag_events(S, k):
    """逐根给出“到这一根收盘为止刚确认的摆动点”：返回 (确认的那一根, 摆动点所在的根, 类型 +1 高点 / −1 低点, 价格) 的列表，按确认时间排。"""
    sh, sl = G.swings(S.h, S.l, k)
    ev = []
    for j in np.flatnonzero(sh | sl):
        if sh[j]:
            ev.append((j + k, j, 1, S.h[j]))
        if sl[j]:
            ev.append((j + k, j, -1, S.l[j]))
    ev.sort()
    return ev


def _alternating(S, k):
    """把摆动点整理成高低交替的序列（连着两个同类的，留更极端的那个）。返回每次序列有变化时的 (确认的那一根, 当时的序列快照最后 5 个点)。"""
    piv, out = [], []
    for t, j, typ, px in _zigzag_events(S, k):
        if piv and piv[-1][1] == typ:
            if (typ == 1 and px > piv[-1][2]) or (typ == -1 and px < piv[-1][2]):
                piv[-1] = (j, typ, px)
            else:
                continue
        else:
            piv.append((j, typ, px))
        out.append((t, tuple(piv[-5:])))
    return out


# ================= 第四十三轮：ICT 日内 =================

def sig_amd(S, a_end=8, m_end=16, **_):
    """AMD / Power of Three：00:00–08:00（UTC）是吸筹区间；08:00–16:00 里价格先扫过区间的一边、收盘又回到区间里（诱导），就反着做。"""
    hr, day = _hours(S)
    sig, stop, tgt = _out(S.n)
    cur, ahi, alo, cnt, done, ext_hi, ext_lo = None, -np.inf, np.inf, 0, False, -np.inf, np.inf
    for t in range(S.n):
        if day[t] != cur:
            cur, ahi, alo, cnt, done, ext_hi, ext_lo = day[t], -np.inf, np.inf, 0, False, -np.inf, np.inf
        if hr[t] < a_end:
            ahi, alo, cnt = max(ahi, S.h[t]), min(alo, S.l[t]), cnt + 1
            continue
        if hr[t] >= m_end or done or cnt < a_end:
            continue
        ext_hi, ext_lo = max(ext_hi, S.h[t]), min(ext_lo, S.l[t])
        A = S.atr[t]
        up = S.h[t] > ahi and S.c[t] < ahi and S.c[t] > alo
        dn = S.l[t] < alo and S.c[t] > alo and S.c[t] < ahi
        if up and not dn:
            _put(sig, stop, tgt, t, -1, ext_hi + 0.1 * A); done = True
        elif dn and not up:
            _put(sig, stop, tgt, t, 1, ext_lo - 0.1 * A); done = True
        elif up and dn:
            done = True
    return sig, stop, tgt


def sig_pdh(S, **_):
    """前一天高低点突破：当天第一根收盘高于昨天最高价的做多，低于昨天最低价的做空，每天最多一笔。"""
    hr, day = _hours(S)
    sig, stop, tgt = _out(S.n)
    cur, phi, plo, pn, dhi, dlo, dn_, done = None, np.nan, np.nan, 0, -np.inf, np.inf, 0, False
    for t in range(S.n):
        if day[t] != cur:
            if cur is not None and day[t] == cur + 1:
                phi, plo, pn = dhi, dlo, dn_
            else:
                phi, plo, pn = np.nan, np.nan, 0
            cur, dhi, dlo, dn_, done = day[t], -np.inf, np.inf, 0, False
        if not done and pn >= 20:
            A = S.atr[t]
            if S.c[t] > phi:
                _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A); done = True
            elif S.c[t] < plo:
                _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A); done = True
        dhi, dlo, dn_ = max(dhi, S.h[t]), min(dlo, S.l[t]), dn_ + 1
    return sig, stop, tgt


def sig_killzone(S, zones=((7, 10), (12, 15)), pre=6, **_):
    """Killzone：伦敦（07–10 点 UTC）、纽约（12–15 点）开盘时段里，第一根收盘越过时段开始前 6 根高低点的，顺着做。"""
    hr, day = _hours(S)
    sig, stop, tgt = _out(S.n)
    done = {}
    for t in range(pre + 1, S.n):
        for z0, z1 in zones:
            if z0 <= hr[t] < z1:
                key = (day[t], z0)
                if key in done:
                    continue
                s0 = t - (hr[t] - z0)                     # 时段第一根的位置
                if s0 - pre < 0 or S.t[t] - S.t[s0 - pre] != (t - s0 + pre) * H1:
                    continue
                hi, lo = S.h[s0 - pre:s0].max(), S.l[s0 - pre:s0].min()
                A = S.atr[t]
                if S.c[t] > hi:
                    _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A); done[key] = 1
                elif S.c[t] < lo:
                    _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A); done[key] = 1
    return sig, stop, tgt


def _structure(S, k=3):
    """1 小时结构：收盘越过最近一个已确认的摆动高点 = 向上突破，跌破摆动低点 = 向下突破。
    返回每根的 (事件：0 没有，+1/−1 顺着原方向的突破 BOS，+2/−2 第一次反向的突破 CHoCH；当时用来放止损的摆动点价格)。"""
    sh, sl = G.swings(S.h, S.l, k)
    ev, ref = np.zeros(S.n, np.int8), np.full(S.n, np.nan)
    state, lh, ll, last_h, last_l = 0, None, None, np.nan, np.nan
    for t in range(S.n):
        up = lh is not None and S.c[t] > lh
        dn = ll is not None and S.c[t] < ll
        if up and not dn:
            ev[t], ref[t] = (1 if state == 1 else 2), last_l
            state, lh = 1, None
        elif dn and not up:
            ev[t], ref[t] = (-1 if state == -1 else -2), last_h
            state, ll = -1, None
        j = t - k
        if j >= 0:
            if sh[j]:
                lh = last_h = S.h[j]
            if sl[j]:
                ll = last_l = S.l[j]
    return ev, ref


def sig_bos(S, k=3, **_):
    """BOS：结构已经向上时，收盘再越过一个摆动高点，顺着做多；止损放在最近的摆动低点外面。向下对称。"""
    ev, ref = _structure(S, k)
    sig, stop, tgt = _out(S.n)
    for t in np.flatnonzero(np.abs(ev) == 1):
        d = int(np.sign(ev[t]))
        if np.isfinite(ref[t]):
            _put(sig, stop, tgt, t, d, ref[t] - d * 0.1 * S.atr[t])
    return sig, stop, tgt


def sig_choch(S, k=3, **_):
    """CHoCH：结构向下时第一次收盘越过摆动高点，当反转做多；止损放在最近的摆动低点外面。向上对称。"""
    ev, ref = _structure(S, k)
    sig, stop, tgt = _out(S.n)
    for t in np.flatnonzero(np.abs(ev) == 2):
        d = int(np.sign(ev[t]))
        if np.isfinite(ref[t]):
            _put(sig, stop, tgt, t, d, ref[t] - d * 0.1 * S.atr[t])
    return sig, stop, tgt


def sig_ote(S, k=3, z0=0.62, z1=0.79, minleg=2.0, life=48, **_):
    """OTE：向上突破以后，等价格回撤到这一段涨幅的 0.62–0.79 之间（最低价进了这个区、收盘没有跌穿 0.79）就做多，止损在这一段的起点外面，止盈在这一段的高点。向下对称。"""
    ev, ref = _structure(S, k)
    sig, stop, tgt = _out(S.n)
    leg = None                                           # (方向, 起点价, 极值价, 突破的那一根)
    for t in range(S.n):
        if ev[t] != 0 and np.isfinite(ref[t]):
            d = int(np.sign(ev[t]))
            leg = [d, ref[t], S.h[t] if d > 0 else S.l[t], t]
            continue
        if leg is None:
            continue
        d, L, X, t0 = leg
        if t - t0 > life or d * (S.c[t] - L) < 0:
            leg = None
            continue
        A = S.atr[t]
        rng = d * (X - L)
        hi_zone, lo_zone = X - d * z0 * rng, X - d * z1 * rng          # 做多时：hi_zone 在上、lo_zone 在下
        touched = (S.l[t] <= hi_zone) if d > 0 else (S.h[t] >= hi_zone)
        held = (S.c[t] >= lo_zone) if d > 0 else (S.c[t] <= lo_zone)
        if t - t0 >= 3 and rng >= minleg * A and touched and held:
            _put(sig, stop, tgt, t, d, L - d * 0.1 * A, X)
            leg = None
            continue
        if d > 0:
            leg[2] = max(X, S.h[t])
        else:
            leg[2] = min(X, S.l[t])
    return sig, stop, tgt


# ================= 第四十四轮：SMT 背离、成交量分布 =================

def sig_smt(S, look=48, near=3, **_):
    """SMT 背离（BTC 和 ETH 之间）：一个创了 48 根新高、另一个最近 3 根都没有创新高，而且这一根收阴，就做空创新高的那个。新低对称。只在 BTCUSDT、ETHUSDT 上做。"""
    sig, stop, tgt = _out(S.n)
    other = {"BTCUSDT": "ETHUSDT", "ETHUSDT": "BTCUSDT"}.get(S.sym)
    if other is None or other not in PEERS:
        return sig, stop, tgt
    hh, ll = _roll_prev_max(S.h, look), _roll_prev_min(S.l, look)
    for P in PEERS[other]:
        pos = np.searchsorted(P.t, S.t)
        ok = (pos < P.n) & (P.t[np.minimum(pos, P.n - 1)] == S.t)
        phh, pll = _roll_prev_max(P.h, look), _roll_prev_min(P.l, look)       # 另一个合约：最近 near 根之前的 48 根高低点（自检发现原来写成了 50 根，和登记不符，已改；见结果说明）
        for t in np.flatnonzero(ok):
            q = pos[t]
            if q < look + near or t < look or not np.isfinite(hh[t]):
                continue
            A = S.atr[t]
            ref_h, ref_l = phh[q - near + 1], pll[q - near + 1]
            if not np.isfinite(ref_h):
                continue
            p_newh = P.h[q - near + 1:q + 1].max() > ref_h
            p_newl = P.l[q - near + 1:q + 1].min() < ref_l
            if S.h[t] > hh[t] and not p_newh and S.c[t] < S.o[t]:
                _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A)
            elif S.l[t] < ll[t] and not p_newl and S.c[t] > S.o[t]:
                _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A)
    return sig, stop, tgt


_VP = {}


def _profile(S, win=120, bins=40, va=0.70):
    """滚动成交量分布：用前 win 根（不含当根）的典型价和成交额，分 bins 格。返回每根的 POC、价值区上沿 VAH、下沿 VAL。"""
    key = (S.id, S.n, win, bins, va)
    if key in _VP:
        return _VP[key]
    tp = (S.h + S.l + S.c) / 3.0
    poc, vah, val = (np.full(S.n, np.nan) for _ in range(3))
    for t in range(win, S.n):
        p, v = tp[t - win:t], S.qv[t - win:t]
        lo, hi = p.min(), p.max()
        if not hi > lo:
            continue
        w = (hi - lo) / bins
        idx = np.minimum(((p - lo) / w).astype(int), bins - 1)
        hist = np.bincount(idx, weights=v, minlength=bins)
        m = int(hist.argmax())
        a = b = m
        tot, acc = hist.sum(), hist[m]
        while acc < va * tot and (a > 0 or b < bins - 1):
            up = hist[b + 1] if b < bins - 1 else -1.0
            dn = hist[a - 1] if a > 0 else -1.0
            if up >= dn:
                b += 1; acc += up
            else:
                a -= 1; acc += dn
        poc[t], val[t], vah[t] = lo + (m + 0.5) * w, lo + a * w, lo + (b + 1) * w
    _VP[key] = (poc, vah, val)
    return _VP[key]


def sig_poc(S, win=120, away=0.5, **_):
    """POC 回踩：上一根收盘在 POC 上方至少 0.5 个 ATR，这一根最低价碰到 POC、收盘仍在 POC 上方，做多；止损在 POC 下方 1 个 ATR。下方对称。"""
    poc, _, _ = _profile(S, win)
    sig, stop, tgt = _out(S.n)
    for t in range(win + 1, S.n):
        A, p = S.atr[t], poc[t]
        if not (np.isfinite(p) and A > 0):
            continue
        if S.c[t - 1] > p + away * A and S.l[t] <= p and S.c[t] > p:
            _put(sig, stop, tgt, t, 1, p - 1.0 * A)
        elif S.c[t - 1] < p - away * A and S.h[t] >= p and S.c[t] < p:
            _put(sig, stop, tgt, t, -1, p + 1.0 * A)
    return sig, stop, tgt


def sig_va(S, win=120, **_):
    """价值区回归：上一根收盘在价值区下沿之下、这一根收回价值区里，做多，目标 POC；从上沿之上收回对称做空。"""
    poc, vah, val = _profile(S, win)
    sig, stop, tgt = _out(S.n)
    for t in range(win + 1, S.n):
        A = S.atr[t]
        if not (np.isfinite(poc[t]) and A > 0):
            continue
        if S.c[t - 1] < val[t] and val[t] < S.c[t] < poc[t]:
            _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A, poc[t])
        elif S.c[t - 1] > vah[t] and vah[t] > S.c[t] > poc[t]:
            _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A, poc[t])
    return sig, stop, tgt


# ================= 第四十五轮：谐波、趋势线、威科夫、艾略特 =================

def sig_harmonic(S, k=5, tol=0.05, **_):
    """谐波形态（Gartley、蝙蝠、蝴蝶）：五个交替的摆动点 X-A-B-C-D 的比例对上，D 点确认以后反着做，止损在 D 外面。"""
    sig, stop, tgt = _out(S.n)
    for t, piv in _alternating(S, k):
        if len(piv) < 5 or t >= S.n:
            continue
        (xi, xt, X), (_, _, Av), (_, _, B), (_, _, C), (di, dt, D) = piv
        if di + k != t:                                   # 只在 D 点刚确认的那一根看
            continue
        d = -dt                                           # D 是低点做多，是高点做空
        XA, AB, BC, AD = d * (Av - X), d * (Av - B), d * (C - B), d * (Av - D)
        if not (XA > 0 and AB > 0 and BC > 0 and AD > 0):
            continue
        r1, r2, r3 = AB / XA, BC / AB, AD / XA
        if not (0.382 <= r1 <= 0.786 and 0.382 <= r2 <= 0.886):
            continue
        gart = abs(r3 - 0.786) <= tol and r1 <= 0.68
        bat = abs(r3 - 0.886) <= tol and r1 <= 0.55
        butt = abs(r3 - 1.27) <= tol + 0.02 and r1 >= 0.70
        if gart or bat or butt:
            _put(sig, stop, tgt, t, d, D - d * 0.1 * S.atr[t])
    return sig, stop, tgt


def sig_trendline(S, k=5, life=120, **_):
    """自动趋势线突破：最近两个已确认的摆动高点一个比一个低，连成下降趋势线；收盘第一次站上这条线做多，止损在最近的摆动低点外面。上升趋势线对称。"""
    sh, sl = G.swings(S.h, S.l, k)
    sig, stop, tgt = _out(S.n)
    hs, ls = [], []
    line_h = line_l = None                                # (i1, p1, i2, p2)
    for t in range(S.n):
        A = S.atr[t]
        if line_h is not None:
            i1, p1, i2, p2 = line_h
            v = p2 + (p2 - p1) / (i2 - i1) * (t - i2)
            vp = p2 + (p2 - p1) / (i2 - i1) * (t - 1 - i2)
            if t - i2 > life:
                line_h = None
            elif S.c[t] > v and S.c[t - 1] <= vp:
                if ls:
                    _put(sig, stop, tgt, t, 1, ls[-1][1] - 0.1 * A)
                line_h = None
        if line_l is not None:
            i1, p1, i2, p2 = line_l
            v = p2 + (p2 - p1) / (i2 - i1) * (t - i2)
            vp = p2 + (p2 - p1) / (i2 - i1) * (t - 1 - i2)
            if t - i2 > life:
                line_l = None
            elif S.c[t] < v and S.c[t - 1] >= vp:
                if hs:
                    _put(sig, stop, tgt, t, -1, hs[-1][1] + 0.1 * A)
                line_l = None
        j = t - k
        if j >= 0:
            if sh[j]:
                hs.append((j, S.h[j]))
                if len(hs) >= 2 and hs[-1][1] < hs[-2][1]:
                    line_h = (hs[-2][0], hs[-2][1], hs[-1][0], hs[-1][1])
                else:
                    line_h = None
            if sl[j]:
                ls.append((j, S.l[j]))
                if len(ls) >= 2 and ls[-1][1] > ls[-2][1]:
                    line_l = (ls[-2][0], ls[-2][1], ls[-1][0], ls[-1][1])
                else:
                    line_l = None
    return sig, stop, tgt


def sig_wyckoff(S, look=48, width=8.0, vol=1.5, **_):
    """威科夫弹簧 / 上冲回落：前 48 根是一个窄区间（高低差不超过 8 个 ATR）；这一根放量（成交额超过前 20 根平均的 1.5 倍）跌破区间下沿又收回，做多；冲破上沿又收回，做空。"""
    sig, stop, tgt = _out(S.n)
    rh, rl = _roll_prev_max(S.h, look), _roll_prev_min(S.l, look)
    vm = np.full(S.n, np.nan)
    if S.n > 20:
        cs = np.cumsum(np.r_[0.0, S.qv])
        vm[20:] = (cs[20:-1] - cs[:-21]) / 20.0
    for t in range(look, S.n):
        A = S.atr[t - 1]
        if not (A > 0 and np.isfinite(rh[t]) and np.isfinite(vm[t])):
            continue
        if rh[t] - rl[t] > width * A or S.qv[t] <= vol * vm[t]:
            continue
        if S.l[t] < rl[t] and S.c[t] > rl[t]:
            _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A)
        elif S.h[t] > rh[t] and S.c[t] < rh[t]:
            _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A)
    return sig, stop, tgt


def sig_elliott(S, k=5, r_lo=0.236, r_hi=0.5, **_):
    """艾略特波浪（买第 5 浪）：五个交替的摆动点 0-1-2-3-4 满足：2 浪不破起点，3 浪创新高且不比 1 浪短，4 浪不和 1 浪重叠、回撤 3 浪的 0.236–0.5。4 浪的低点确认以后做多，止损在它外面。下跌对称。"""
    sig, stop, tgt = _out(S.n)
    for t, piv in _alternating(S, k):
        if len(piv) < 5 or t >= S.n:
            continue
        (_, _, P0), (_, _, P1), (_, _, P2), (_, _, P3), (i4, t4, P4) = piv
        if i4 + k != t:
            continue
        d = -t4
        w1, w3, w4 = d * (P1 - P0), d * (P3 - P2), d * (P3 - P4)
        if not (w1 > 0 and w3 > 0 and w4 > 0):
            continue
        if d * (P2 - P0) <= 0 or d * (P3 - P1) <= 0 or w3 < w1 or d * (P4 - P1) <= 0:
            continue
        if not (r_lo <= w4 / w3 <= r_hi):
            continue
        _put(sig, stop, tgt, t, d, P4 - d * 0.1 * S.atr[t])
    return sig, stop, tgt


# ================= 第四十六轮：砖形图、三线反转、机器学习类、江恩 =================

def sig_renko(S, mult=1.0, **_):
    """砖形图：砖的大小是 1 个 ATR（新砖形成时取当时的 ATR）；反方向要走满 2 块砖才算转向。转向的那一根顺着新方向做，止损在 2 块砖以外。"""
    sig, stop, tgt = _out(S.n)
    base, d, b = None, 0, None
    for t in range(S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        if base is None:
            base, b = S.c[t], mult * A
            continue
        c = S.c[t]
        new_d = d
        moved = False
        while True:
            if d >= 0 and c >= base + b and d == 1:
                base += b; moved = True
            elif d <= 0 and c <= base - b and d == -1:
                base -= b; moved = True
            elif d == 0 and c >= base + b:
                base += b; new_d = d = 1; moved = True
            elif d == 0 and c <= base - b:
                base -= b; new_d = d = -1; moved = True
            elif d == 1 and c <= base - 2 * b:
                base -= 2 * b; new_d = -1; d = -1; moved = True
                _put(sig, stop, tgt, t, -1, base + 2 * b + 0.0)
            elif d == -1 and c >= base + 2 * b:
                base += 2 * b; new_d = 1; d = 1; moved = True
                _put(sig, stop, tgt, t, 1, base - 2 * b - 0.0)
            else:
                break
        if moved:
            b = mult * A
    return sig, stop, tgt


def sig_linebreak(S, nline=3, **_):
    """三线反转图：收盘创新高画一条上升线，创新低画一条下降线；上升途中收盘跌破最近 3 条线的最低点才转向（下降途中对称）。转向的那一根顺着新方向做，止损在被反转的那几条线的另一头外面。"""
    sig, stop, tgt = _out(S.n)
    lines = []                                            # (低, 高, 方向)
    for t in range(S.n):
        c = S.c[t]
        if not lines:
            if t > 0 and c != S.c[t - 1]:
                lo, hi = min(c, S.c[t - 1]), max(c, S.c[t - 1])
                lines.append((lo, hi, 1 if c > S.c[t - 1] else -1))
            continue
        lo0, hi0, d0 = lines[-1]
        A = S.atr[t]
        last = lines[-nline:]
        if d0 == 1:
            if c > hi0:
                lines.append((hi0, c, 1))
            elif c < min(x[0] for x in last):
                top = max(x[1] for x in last)
                lines.append((c, lo0, -1))
                if A > 0:
                    _put(sig, stop, tgt, t, -1, top + 0.1 * A)
        else:
            if c < lo0:
                lines.append((c, lo0, -1))
            elif c > max(x[1] for x in last):
                bot = min(x[0] for x in last)
                lines.append((hi0, c, 1))
                if A > 0:
                    _put(sig, stop, tgt, t, 1, bot - 0.1 * A)
        if len(lines) > 50:
            lines = lines[-20:]
    return sig, stop, tgt


def _rsi(c, n):
    d = np.diff(c, prepend=c[0])
    up, dn = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    au, ad = up[1:n + 1].mean(), dn[1:n + 1].mean()
    out[n] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    for i in range(n + 1, len(c)):
        au, ad = (au * (n - 1) + up[i]) / n, (ad * (n - 1) + dn[i]) / n
        out[i] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    return out


def _cci(h, l, c, n=20):
    tp = (h + l + c) / 3.0
    out = np.full(len(c), np.nan)
    if len(c) < n:
        return out
    w = np.lib.stride_tricks.sliding_window_view(tp, n)
    m = w.mean(1)
    md = np.abs(w - m[:, None]).mean(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        out[n - 1:] = np.where(md > 0, (tp[n - 1:] - m) / (0.015 * md), 0.0)
    return out


def _adx(h, l, c, n=14):
    up, dn = np.diff(h, prepend=h[0]), -np.diff(l, prepend=l[0])
    pdm, mdm = np.where((up > dn) & (up > 0), up, 0.0), np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.r_[c[0], c[:-1]]), np.abs(l - np.r_[c[0], c[:-1]])))
    out = np.full(len(c), np.nan)
    if len(c) < 2 * n + 1:
        return out
    a_tr, a_p, a_m = tr[1:n + 1].sum(), pdm[1:n + 1].sum(), mdm[1:n + 1].sum()
    dx = np.full(len(c), np.nan)
    for i in range(n, len(c)):
        if i > n:
            a_tr, a_p, a_m = a_tr - a_tr / n + tr[i], a_p - a_p / n + pdm[i], a_m - a_m / n + mdm[i]
        pdi, mdi = (100 * a_p / a_tr, 100 * a_m / a_tr) if a_tr > 0 else (0.0, 0.0)
        dx[i] = 100 * abs(pdi - mdi) / (pdi + mdi) if pdi + mdi > 0 else 0.0
    a = np.nanmean(dx[n:2 * n])
    out[2 * n - 1] = a
    for i in range(2 * n, len(c)):
        a = (a * (n - 1) + dx[i]) / n
        out[i] = a
    return out


_KNN = {}


def _knn_pred(S, nn=8, back=2000, step=4, ahead=4):
    """Lorentzian 近邻分类（简化）：5 个特征（RSI14、RSI9、CCI20、ADX14、4 根涨幅 ÷ ATR），标签是“之后 4 根涨还是跌”。
    每根在过去 2000 根里每隔 4 根取一个已知结果的历史时刻，按 Lorentzian 距离找最近的 8 个，把它们的标签加起来。"""
    key = (S.id, S.n, nn, back, step, ahead)
    if key in _KNN:
        return _KNN[key]
    c = S.c
    with np.errstate(divide="ignore", invalid="ignore"):
        mom = np.r_[np.full(4, np.nan), (c[4:] - c[:-4])] / S.atr
    F = np.column_stack([_rsi(c, 14) / 100.0, _rsi(c, 9) / 100.0, np.clip((_cci(S.h, S.l, c) + 200) / 400.0, 0, 1), _adx(S.h, S.l, c) / 100.0, np.clip((mom + 4) / 8.0, 0, 1)])
    y = np.zeros(S.n)
    y[:-ahead] = np.sign(c[ahead:] - c[:-ahead])
    good = np.isfinite(F).all(1)
    pred = np.zeros(S.n)
    for t in range(60 + ahead, S.n):
        if not good[t]:
            continue
        hi = t - ahead                                    # 标签要用到 hi + ahead ≤ t 的收盘价
        idx = np.arange(hi, max(hi - back, 40), -step)
        idx = idx[good[idx]]
        if len(idx) < nn:
            continue
        dist = np.log1p(np.abs(F[idx] - F[t])).sum(1)
        near = idx[np.argpartition(dist, nn - 1)[:nn]]
        pred[t] = y[near].sum()
    _KNN[key] = pred
    return pred


def sig_knn(S, nn=8, sl=1.5, **_):
    """近邻分类翻多 / 翻空：预测值从不大于 0 变成大于 0 做多，从不小于 0 变成小于 0 做空；止损 1.5 个 ATR。"""
    pred = _knn_pred(S, nn)
    sig, stop, tgt = _out(S.n)
    for t in range(1, S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        if pred[t] > 0 and pred[t - 1] <= 0:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif pred[t] < 0 and pred[t - 1] >= 0:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


_ST = {}


def _supertrends(S, n=10, factors=(1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0)):
    key = (S.id, S.n, n)
    if key in _ST:
        return _ST[key]
    atr = G.wilder_atr(S.h, S.l, S.c, n)
    hl2 = (S.h + S.l) / 2.0
    D, Ln = np.zeros((len(factors), S.n), np.int8), np.full((len(factors), S.n), np.nan)
    for fi, f in enumerate(factors):
        ub = lb = np.nan
        d = 1
        for t in range(S.n):
            a = atr[t]
            if not a > 0:
                continue
            bu, bl = hl2[t] + f * a, hl2[t] - f * a
            if np.isnan(ub):
                ub, lb = bu, bl
            else:
                ub = bu if (bu < ub or S.c[t - 1] > ub) else ub
                lb = bl if (bl > lb or S.c[t - 1] < lb) else lb
                if d == 1 and S.c[t] < lb:
                    d = -1
                elif d == -1 and S.c[t] > ub:
                    d = 1
            D[fi, t], Ln[fi, t] = d, (lb if d == 1 else ub)
    _ST[key] = (np.asarray(factors), D, Ln)
    return _ST[key]


def sig_kmeans_st(S, alpha=0.1, **_):
    """K 均值自适应 SuperTrend（简化）：9 个倍数（1 到 5）的 SuperTrend 各记一个“最近表现”（顺着它的方向拿着的收益的指数平均）；
    把 9 个表现分成三堆（一维 K 均值的最优分法），取表现最好那一堆的倍数平均、四舍五入到 0.5，用这个倍数的 SuperTrend。它转向的那一根顺着做，止损在它的线上。"""
    fac, D, Ln = _supertrends(S)
    nf = len(fac)
    r = np.diff(S.c, prepend=S.c[0])
    perf = np.zeros((nf, S.n))
    for t in range(1, S.n):
        perf[:, t] = perf[:, t - 1] + alpha * (r[t] * D[:, t - 1] - perf[:, t - 1])
    P = perf.T                                             # N × 9
    order = np.argsort(P, 1)
    Ps = np.take_along_axis(P, order, 1)
    cs, cs2 = np.cumsum(Ps, 1), np.cumsum(Ps ** 2, 1)

    def sse(a, b):                                         # 第 a..b 个（含）的组内平方和
        s = cs[:, b] - (cs[:, a - 1] if a > 0 else 0.0)
        s2 = cs2[:, b] - (cs2[:, a - 1] if a > 0 else 0.0)
        return s2 - s * s / (b - a + 1)
    best, cut = np.full(S.n, np.inf), np.zeros(S.n, np.int64)
    for i in range(1, nf - 1):
        for j in range(i + 1, nf):
            e = sse(0, i - 1) + sse(i, j - 1) + sse(j, nf - 1)
            m = e < best - 1e-18
            best[m], cut[m] = e[m], j
    sig, stop, tgt = _out(S.n)
    prev = 0
    for t in range(30, S.n):
        top = order[t, cut[t]:]
        f = round(float(fac[top].mean()) * 2) / 2.0
        fi = int(np.argmin(np.abs(fac - f)))
        d = int(D[fi, t])
        A = S.atr[t]
        if prev != 0 and d != prev and d != 0 and A > 0 and np.isfinite(Ln[fi, t]):
            _put(sig, stop, tgt, t, d, Ln[fi, t])
        prev = d
    return sig, stop, tgt


def sig_gann(S, k=10, slope=0.1, wait=12, life=240, **_):
    """江恩 1×1 角度线（一种常见的简化）：从已确认的大摆动低点（左右各 10 根）画一条上升线，每根升 0.1 个 ATR（取摆动点当时的 ATR）。
    价格回落碰到这条线（最低价到线上方 0.25 个 ATR 以内）而收盘仍在线上方，做多，止损在线下方 1 个 ATR。每个摆动点只用一次。高点对称。"""
    sh, sl = G.swings(S.h, S.l, k)
    sig, stop, tgt = _out(S.n)
    up = dn = None                                         # (起点位置, 起点价, 每根的斜率)
    for t in range(S.n):
        A = S.atr[t]
        if up is not None:
            j, p, s = up
            v = p + s * (t - j)
            if t - j > life or S.c[t] < v:
                up = None
            elif t - j >= wait + k and S.l[t] <= v + 0.25 * A and S.c[t] > v:
                _put(sig, stop, tgt, t, 1, v - 1.0 * A); up = None
        if dn is not None:
            j, p, s = dn
            v = p - s * (t - j)
            if t - j > life or S.c[t] > v:
                dn = None
            elif t - j >= wait + k and S.h[t] >= v - 0.25 * A and S.c[t] < v:
                _put(sig, stop, tgt, t, -1, v + 1.0 * A); dn = None
        j = t - k
        if j >= 0 and S.atr[j] > 0:
            if sl[j]:
                up = (j, S.l[j], slope * S.atr[j])
            if sh[j]:
                dn = (j, S.h[j], slope * S.atr[j])
    return sig, stop, tgt


SIG = {"amd": sig_amd, "pdh": sig_pdh, "kz": sig_killzone, "bos": sig_bos, "choch": sig_choch, "ote": sig_ote,
       "smt": sig_smt, "poc": sig_poc, "va": sig_va,
       "harm": sig_harmonic, "tl": sig_trendline, "wy": sig_wyckoff, "ew": sig_elliott,
       "renko": sig_renko, "lb": sig_linebreak, "knn": sig_knn, "kst": sig_kmeans_st, "gann": sig_gann}
