# -*- coding: utf-8 -*-
"""
第五十九轮的信号：TradingView 上还没测过的 7 类 1 小时进场规则，共 21 条，按最常见的写法各写一条。
每个函数返回三列：sig（+1 做多，−1 做空，0 没有）、stop（止损价）、tgt（止盈价，NaN 表示用 2R）。
信号都在那一根收盘时才知道，下一根开盘进场。规则见《事先登记_第五十六到五十九轮.md》。
"""
import numpy as np

import pa_engine as G
from base43 import _out, _put, _hours, _roll_prev_max, _roll_prev_min, _alternating, _rsi

H1, DAY = G.H1, G.DAY


# ================= 一、TD Sequential =================

def _td_setups(S):
    """bs[t] = 到第 t 根为止连续多少根“收盘低于 4 根以前的收盘”（买入结构的计数），ss 对称。计数从“价格翻转”开始：前一根不满足条件。"""
    c = S.c
    bs, ss = np.zeros(S.n, int), np.zeros(S.n, int)
    for t in range(4, S.n):
        bs[t] = bs[t - 1] + 1 if c[t] < c[t - 4] else 0
        ss[t] = ss[t - 1] + 1 if c[t] > c[t - 4] else 0
    return bs, ss


def sig_td9(S, need=9, sl=1.5, stop_at="atr", **_):
    """TD 结构 9：连续 9 根收盘都低于各自 4 根以前的收盘，第 9 根收盘做多；连续 9 根都高于的做空。止损 1.5 个 ATR（stop_at="ext"：放在这 9 根的最低 / 最高价外面 0.1 个 ATR）。"""
    bs, ss = _td_setups(S)
    sig, stop, tgt = _out(S.n)
    for t in range(need + 4, S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        if bs[t] == need:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A if stop_at == "atr" else S.l[t - need + 1:t + 1].min() - 0.1 * A)
        elif ss[t] == need:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A if stop_at == "atr" else S.h[t - need + 1:t + 1].max() + 0.1 * A)
    return sig, stop, tgt


def sig_td13(S, need=13, sl=1.5, life=100, **_):
    """TD 计数 13：买入结构 9 完成以后开始数，每有一根“收盘不高于 2 根以前的最低价”记一次（不用连续），数到 13 的那一根收盘做多。
    中途出现反方向的结构 9、或者收盘高过那个结构里的最高价、或者超过 life 根还没数完，就作废；同方向又出一个结构 9 时接着数。卖出对称。"""
    bs, ss = _td_setups(S)
    sig, stop, tgt = _out(S.n)
    cnt = {1: None, -1: None}                     # 方向 → [计数, 作废价, 开始的那一根]
    for t in range(13, S.n):
        A = S.atr[t]
        for d, own, opp in ((1, bs, ss), (-1, ss, bs)):
            st = cnt[d]
            if st is not None:
                dead = opp[t] == 9 or t - st[2] > life or (S.c[t] > st[1] if d > 0 else S.c[t] < st[1])
                if dead:
                    cnt[d] = st = None
            if st is not None:
                hit = S.c[t] <= S.l[t - 2] if d > 0 else S.c[t] >= S.h[t - 2]
                if hit:
                    st[0] += 1
                    if st[0] == need:
                        if A > 0:
                            _put(sig, stop, tgt, t, d, S.c[t] - d * sl * A)
                        cnt[d] = None
            if own[t] == 9 and cnt[d] is None and sig[t] == 0:
                cnt[d] = [0, S.h[t - 8:t + 1].max() if d > 0 else S.l[t - 8:t + 1].min(), t]
    return sig, stop, tgt


# ================= 二、其他枢轴点 =================

def _prev_day(S):
    """逐根给出“前一个 UTC 日”的最高、最低、收盘（前一天不满 20 根或者不连着就是 NaN），以及当天是不是已经换了一天。"""
    hr, day = _hours(S)
    ph, pl, pc = (np.full(S.n, np.nan) for _ in range(3))
    cur, a, b, c, m = None, np.nan, np.nan, np.nan, 0
    dh, dl, dc, dn = -np.inf, np.inf, np.nan, 0
    for t in range(S.n):
        if day[t] != cur:
            if cur is not None and day[t] == cur + 1 and dn >= 20:
                a, b, c = dh, dl, dc
            else:
                a = b = c = np.nan
            cur, dh, dl, dn = day[t], -np.inf, np.inf, 0
        ph[t], pl[t], pc[t] = a, b, c
        dh, dl, dc, dn = max(dh, S.h[t]), min(dl, S.l[t]), S.c[t], dn + 1
    return ph, pl, pc, day


def sig_cam3(S, mult=1.1, **_):
    """Camarilla H3 / L3 反着做：H3 = 昨收 + 昨天振幅 × 1.1 ÷ 4，L3 对称；H4、L4 用 ÷ 2。当天第一根“最高价碰到 H3、收盘回到 H3 下方”的做空，止损在 H4 上方 0.1 个 ATR；L3 对称做多。每天每个方向最多一笔。"""
    ph, pl, pc, day = _prev_day(S)
    sig, stop, tgt = _out(S.n)
    cur, did = None, {1: False, -1: False}
    for t in range(S.n):
        if day[t] != cur:
            cur, did = day[t], {1: False, -1: False}
        A = S.atr[t]
        if not (ph[t] == ph[t] and A > 0):
            continue
        R = ph[t] - pl[t]
        h3, l3, h4, l4 = pc[t] + R * mult / 4, pc[t] - R * mult / 4, pc[t] + R * mult / 2, pc[t] - R * mult / 2
        if not did[-1] and S.h[t] >= h3 and S.c[t] < h3:
            _put(sig, stop, tgt, t, -1, h4 + 0.1 * A); did[-1] = True
        if not did[1] and S.l[t] <= l3 and S.c[t] > l3:
            _put(sig, stop, tgt, t, 1, l4 - 0.1 * A); did[1] = True
    return sig, stop, tgt


def sig_cam4(S, mult=1.1, **_):
    """Camarilla H4 / L4 突破：当天第一根收盘高于 H4 的做多，止损在 H3 下方 0.1 个 ATR；收盘低于 L4 的做空。每天最多一笔。"""
    ph, pl, pc, day = _prev_day(S)
    sig, stop, tgt = _out(S.n)
    cur, done = None, False
    for t in range(S.n):
        if day[t] != cur:
            cur, done = day[t], False
        A = S.atr[t]
        if done or not (ph[t] == ph[t] and A > 0):
            continue
        R = ph[t] - pl[t]
        h3, l3, h4, l4 = pc[t] + R * mult / 4, pc[t] - R * mult / 4, pc[t] + R * mult / 2, pc[t] - R * mult / 2
        if S.c[t] > h4:
            _put(sig, stop, tgt, t, 1, h3 - 0.1 * A); done = True
        elif S.c[t] < l4:
            _put(sig, stop, tgt, t, -1, l3 + 0.1 * A); done = True
    return sig, stop, tgt


def sig_cpr(S, **_):
    """中枢区间 CPR：P = (昨高 + 昨低 + 昨收) ÷ 3，BC = (昨高 + 昨低) ÷ 2，TC = 2P − BC，区间是这两条线之间。
    当天开在区间上方：第一根“最低价碰到区间上沿、收盘还在上沿上方”的做多，止损在区间下沿下方 0.1 个 ATR。开在区间下方对称做空。每天最多一笔。"""
    ph, pl, pc, day = _prev_day(S)
    sig, stop, tgt = _out(S.n)
    cur, done, side = None, False, 0
    for t in range(S.n):
        if not ph[t] == ph[t]:
            cur = day[t]; done = True
            continue
        P = (ph[t] + pl[t] + pc[t]) / 3.0; bc = (ph[t] + pl[t]) / 2.0; tc = 2 * P - bc
        top, bot = max(tc, bc), min(tc, bc)
        if day[t] != cur:
            cur, done = day[t], False
            side = 1 if S.o[t] > top else (-1 if S.o[t] < bot else 0)
        A = S.atr[t]
        if done or side == 0 or not A > 0:
            continue
        if side > 0 and S.l[t] <= top and S.c[t] > top:
            _put(sig, stop, tgt, t, 1, bot - 0.1 * A); done = True
        elif side < 0 and S.h[t] >= bot and S.c[t] < bot:
            _put(sig, stop, tgt, t, -1, top + 0.1 * A); done = True
    return sig, stop, tgt


# ================= 三、周一区间、周开盘价、月开盘价 =================

def sig_monday(S, **_):
    """周一区间突破：周一（UTC）全天的最高、最低价是区间。周二到周日，第一根收盘高于区间上沿的做多、低于下沿的做空，止损在那一根的另一头外面 0.1 个 ATR。每周最多一笔。周一不满 20 根的那一周不做。"""
    hr, day = _hours(S)
    dow = (day + 3) % 7                              # 1970-01-01 是周四；0 = 周一
    week = (day + 3) // 7
    sig, stop, tgt = _out(S.n)
    cur, mh, ml, mn, done = None, -np.inf, np.inf, 0, False
    for t in range(S.n):
        if week[t] != cur:
            cur, mh, ml, mn, done = week[t], -np.inf, np.inf, 0, False
        if dow[t] == 0:
            mh, ml, mn = max(mh, S.h[t]), min(ml, S.l[t]), mn + 1
            continue
        A = S.atr[t]
        if done or mn < 20 or not A > 0:
            continue
        if S.c[t] > mh:
            _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A); done = True
        elif S.c[t] < ml:
            _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A); done = True
    return sig, stop, tgt


def _open_level(S, per):
    """per="week"：这一周周一 0 点（UTC）那一根的开盘价；"month"：这个月 1 日 0 点那一根的开盘价。这一段里没赶上那一根的，是 NaN。"""
    hr, day = _hours(S)
    ms = S.t.astype("datetime64[ms]")
    if per == "week":
        key = (day + 3) // 7
        first = (hr == 0) & ((day + 3) % 7 == 0)
    else:
        mon = ms.astype("datetime64[M]")
        key = mon.astype(np.int64)
        first = ms == mon.astype("datetime64[ms]")
    lvl = np.full(S.n, np.nan)
    cur, v = None, np.nan
    for t in range(S.n):
        if key[t] != cur:
            cur, v = key[t], (S.o[t] if first[t] else np.nan)
        lvl[t] = v
    return lvl, day


def _retest(S, lvl, day, **_):
    """关键位回踩：前一根收在关键位上方，这一根最低价碰到关键位、收盘还在上方：做多，止损在这一根最低价下方 0.1 个 ATR。在下方对称做空。每天每个方向最多一笔。"""
    sig, stop, tgt = _out(S.n)
    cur, did = None, {1: False, -1: False}
    for t in range(1, S.n):
        if day[t] != cur:
            cur, did = day[t], {1: False, -1: False}
        L, A = lvl[t], S.atr[t]
        if not (L == L and lvl[t - 1] == L and A > 0):
            continue
        if not did[1] and S.c[t - 1] > L and S.l[t] <= L and S.c[t] > L:
            _put(sig, stop, tgt, t, 1, S.l[t] - 0.1 * A); did[1] = True
        elif not did[-1] and S.c[t - 1] < L and S.h[t] >= L and S.c[t] < L:
            _put(sig, stop, tgt, t, -1, S.h[t] + 0.1 * A); did[-1] = True
    return sig, stop, tgt


def sig_wopen(S, **_):
    return _retest(S, *_open_level(S, "week"))


def sig_mopen(S, **_):
    return _retest(S, *_open_level(S, "month"))


# ================= 四、其他背离 =================

def _obv(S):
    d = np.sign(np.diff(S.c, prepend=S.c[0]))
    return np.cumsum(d * S.qv)


def _stoch(S, n=14, sm=3):
    hh = np.full(S.n, np.nan); ll = np.full(S.n, np.nan)
    if S.n >= n:
        hh[n - 1:] = np.lib.stride_tricks.sliding_window_view(S.h, n).max(1)
        ll[n - 1:] = np.lib.stride_tricks.sliding_window_view(S.l, n).min(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        k = np.where(hh > ll, 100.0 * (S.c - ll) / (hh - ll), 50.0)
    k[:n - 1] = np.nan
    out = np.full(S.n, np.nan)
    if S.n >= n + sm:
        out[n + sm - 2:] = np.lib.stride_tricks.sliding_window_view(k[n - 1:], sm).mean(1)
    return out


def _div(S, osc, hidden, k=5, lo=6, hi=60):
    """摆动点背离。常规：价格的新摆动低点比前一个（相隔 lo–hi 根）低，指标在那一根反而比前一个高：做多；高点对称做空。
    隐藏：价格的新摆动低点比前一个高，指标反而更低：做多（顺着趋势）；高点对称做空。止损在这个摆动点外面 0.1 个 ATR。"""
    sh, sl_ = G.swings(S.h, S.l, k)
    sig, stop, tgt = _out(S.n)
    ph = pl = None
    for t in range(k, S.n):
        j = t - k
        A = S.atr[t]
        if sh[j]:
            if ph is not None and lo <= j - ph <= hi and A > 0 and osc[j] == osc[j] and osc[ph] == osc[ph]:
                price_up, osc_up = S.h[j] > S.h[ph], osc[j] > osc[ph]
                if (not hidden and price_up and not osc_up and osc[j] != osc[ph]) or (hidden and S.h[j] < S.h[ph] and osc_up):
                    _put(sig, stop, tgt, t, -1, S.h[j] + 0.1 * A)
            ph = j
        if sl_[j]:
            if pl is not None and lo <= j - pl <= hi and A > 0 and osc[j] == osc[j] and osc[pl] == osc[pl]:
                price_dn, osc_dn = S.l[j] < S.l[pl], osc[j] < osc[pl]
                if (not hidden and price_dn and not osc_dn and osc[j] != osc[pl]) or (hidden and S.l[j] > S.l[pl] and osc_dn):
                    _put(sig, stop, tgt, t, 1, S.l[j] - 0.1 * A)
            pl = j
    return sig, stop, tgt


def sig_hidden(S, k=5, hi=60, n=14, **_):
    """RSI(14) 的隐藏背离。"""
    return _div(S, _rsi(S.c, n), True, k=k, hi=hi)


def sig_obv(S, k=5, hi=60, **_):
    """OBV（收盘涨就加上这一根的成交额，跌就减去）的常规背离。"""
    return _div(S, _obv(S), False, k=k, hi=hi)


def sig_stoch(S, k=5, hi=60, n=14, sm=3, **_):
    """随机指标 %K(14, 3) 的常规背离。"""
    return _div(S, _stoch(S, n, sm), False, k=k, hi=hi)


# ================= 五、其他 K 线形态 =================

def sig_doji(S, body=0.1, look=10, minr=0.5, **_):
    """十字星反转：实体不超过整根振幅的 10%、振幅不小于 0.5 个 ATR，而且这一根的最低价是最近 10 根（含）里最低的；下一根收盘高过十字星的最高价：做多，止损在十字星最低价下方 0.1 个 ATR。高位对称做空。"""
    sig, stop, tgt = _out(S.n)
    rng = S.h - S.l
    lo10 = np.full(S.n, np.nan); hi10 = np.full(S.n, np.nan)
    if S.n >= look:
        lo10[look - 1:] = np.lib.stride_tricks.sliding_window_view(S.l, look).min(1)
        hi10[look - 1:] = np.lib.stride_tricks.sliding_window_view(S.h, look).max(1)
    for t in range(look, S.n):
        j = t - 1
        A = S.atr[j]
        if not (A > 0 and rng[j] >= minr * A and abs(S.c[j] - S.o[j]) <= body * rng[j]):
            continue
        if S.l[j] == lo10[j] and S.c[t] > S.h[j]:
            _put(sig, stop, tgt, t, 1, S.l[j] - 0.1 * A)
        elif S.h[j] == hi10[j] and S.c[t] < S.l[j]:
            _put(sig, stop, tgt, t, -1, S.h[j] + 0.1 * A)
    return sig, stop, tgt


def sig_star(S, big=0.7, small=0.3, look=10, **_):
    """晨星 / 暮星：第一根是实体不小于 0.7 个 ATR 的阴线，第二根实体不超过第一根的 30%，第三根是阳线、收盘高过第一根实体的中点，而且三根里的最低价是最近 10 根里最低的：第三根收盘做多，止损在三根最低价下方 0.1 个 ATR。暮星对称做空。"""
    sig, stop, tgt = _out(S.n)
    for t in range(look, S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        o1, c1, o2, c2, o3, c3 = S.o[t - 2], S.c[t - 2], S.o[t - 1], S.c[t - 1], S.o[t], S.c[t]
        b1 = abs(c1 - o1)
        if b1 < big * A or abs(c2 - o2) > small * b1:
            continue
        mid = (o1 + c1) / 2.0
        if c1 < o1 and c3 > o3 and c3 > mid:
            lo = S.l[t - 2:t + 1].min()
            if lo == S.l[t - look + 1:t + 1].min():
                _put(sig, stop, tgt, t, 1, lo - 0.1 * A)
        elif c1 > o1 and c3 < o3 and c3 < mid:
            hi = S.h[t - 2:t + 1].max()
            if hi == S.h[t - look + 1:t + 1].max():
                _put(sig, stop, tgt, t, -1, hi + 0.1 * A)
    return sig, stop, tgt


def sig_three(S, body=0.3, wick=0.5, **_):
    """红三兵 / 三只乌鸦（顺着做）：连续三根阳线，每根实体不小于 0.3 个 ATR、收盘一根比一根高、开盘在前一根的实体里面、上影线不超过实体的 50%：第三根收盘做多，止损在第二根最低价下方 0.1 个 ATR。三只乌鸦对称做空。"""
    sig, stop, tgt = _out(S.n)
    for t in range(3, S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        for d in (1, -1):
            ok = True
            for i in (t - 2, t - 1, t):
                b = d * (S.c[i] - S.o[i])
                w = (S.h[i] - S.c[i]) if d > 0 else (S.c[i] - S.l[i])
                if not (b >= body * A and w <= wick * b):
                    ok = False; break
                if i > t - 2:
                    lo_, hi_ = min(S.o[i - 1], S.c[i - 1]), max(S.o[i - 1], S.c[i - 1])
                    if not (d * (S.c[i] - S.c[i - 1]) > 0 and lo_ <= S.o[i] <= hi_):
                        ok = False; break
            if ok:
                _put(sig, stop, tgt, t, d, (S.l[t - 1] - 0.1 * A) if d > 0 else (S.h[t - 1] + 0.1 * A))
    return sig, stop, tgt


# ================= 六、统计类 =================

def _hurst(S, win=256, q=8):
    """Hurst 指数（方差比的写法）：最近 win 根里，q 根对数收益的标准差 ÷ 1 根对数收益的标准差，取对数再除以 ln(q)。0.5 是随机游走，大于 0.5 偏趋势。"""
    lc = np.log(S.c)
    out = np.full(S.n, np.nan)
    if S.n <= win + q:
        return out
    r1 = np.diff(lc, prepend=lc[0]); rq = np.full(S.n, np.nan); rq[q:] = lc[q:] - lc[:-q]
    v = np.lib.stride_tricks.sliding_window_view
    s1 = v(r1[1:], win).std(1)                     # 对应结束于第 win..n-1 根
    sq = v(rq[q:], win).std(1)                     # 对应结束于第 q+win-1..n-1 根
    e = np.arange(q + win - 1, S.n)
    a = s1[e - win]; b = sq[e - (q + win - 1)]
    with np.errstate(divide="ignore", invalid="ignore"):
        out[e] = np.where((a > 0) & (b > 0), np.log(b / a) / np.log(q), np.nan)
    return out


def sig_hurst(S, th=0.55, win=256, q=8, look=20, sl=1.5, **_):
    """Hurst 指数高于 0.55（偏趋势）的时候才做 20 根高低点突破：收盘高过之前 20 根的最高价做多，低过最低价做空，止损 1.5 个 ATR。"""
    H = _hurst(S, win, q)
    hi, lo = _roll_prev_max(S.h, look), _roll_prev_min(S.l, look)
    sig, stop, tgt = _out(S.n)
    for t in range(win + q, S.n):
        A = S.atr[t]
        if not (A > 0 and H[t] > th):
            continue
        if S.c[t] > hi[t]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif S.c[t] < lo[t]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


def _kalman_v(S, a=0.1, b=None):
    """卡尔曼滤波（位置 + 速度，稳态增益，也叫 α-β 滤波）：先按速度预测，再用“收盘 − 预测”修正位置（× a）和速度（× b）。返回速度。"""
    b = a * a / (2.0 - a) if b is None else b
    x, v = S.c[0], 0.0
    out = np.zeros(S.n)
    for t in range(1, S.n):
        xp = x + v
        r = S.c[t] - xp
        x, v = xp + a * r, v + b * r
        out[t] = v
    return out


def sig_kalman(S, a=0.1, sl=1.5, warm=200, **_):
    """卡尔曼滤波的速度由负转正做多、由正转负做空，止损 1.5 个 ATR。每段开头 200 根不做。"""
    v = _kalman_v(S, a)
    sig, stop, tgt = _out(S.n)
    for t in range(max(1, warm), S.n):
        A = S.atr[t]
        if not A > 0:
            continue
        if v[t] > 0 and v[t - 1] <= 0:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif v[t] < 0 and v[t - 1] >= 0:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


def sig_zscore(S, n=50, z=2.0, sl=1.5, **_):
    """Z 分数回归：Z = (收盘 − 50 根均线) ÷ 50 根标准差。Z 从 −2 下方回到 −2 上方做多，从 +2 上方回到 +2 下方做空，止损 1.5 个 ATR。"""
    sig, stop, tgt = _out(S.n)
    if S.n <= n:
        return sig, stop, tgt
    w = np.lib.stride_tricks.sliding_window_view(S.c, n)
    zs = np.full(S.n, np.nan)
    sd = w.std(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        zs[n - 1:] = np.where(sd > 0, (S.c[n - 1:] - w.mean(1)) / sd, np.nan)
    for t in range(n, S.n):
        A = S.atr[t]
        if not (A > 0 and zs[t] == zs[t] and zs[t - 1] == zs[t - 1]):
            continue
        if zs[t - 1] < -z <= zs[t]:
            _put(sig, stop, tgt, t, 1, S.c[t] - sl * A)
        elif zs[t - 1] > z >= zs[t]:
            _put(sig, stop, tgt, t, -1, S.c[t] + sl * A)
    return sig, stop, tgt


# ================= 七、其他图形 =================

def _mirror(S):
    """把价格上下翻过来（做空的形态当成做多的来找）。"""
    M = G.Series()
    M.n, M.t, M.atr, M.sym = S.n, S.t, S.atr, S.sym
    M.o, M.c, M.h, M.l, M.qv = -S.o, -S.c, -S.l, -S.h, S.qv
    return M


def _cup_long(S, k=5, wmin=30, wmax=150, rim=1.0, dmin=3.0, dmax=15.0, hmax=30, hdepth=0.5):
    """杯柄（做多的一边）。返回 (信号那一根, 止损价) 的列表。"""
    sh, _ = G.swings(S.h, S.l, k)
    highs = np.flatnonzero(sh)
    out, cups = [], []
    hp = 0
    for t in range(S.n):
        while hp < len(highs) and highs[hp] + k <= t:           # 第 highs[hp] 根的摆动高点在第 t 根确认
            c_ = highs[hp]; hp += 1
            if highs[hp - 1] + k != t:
                continue
            A = S.atr[t]
            if not A > 0:
                continue
            best = None
            for a_ in highs[:hp - 1][::-1]:
                w = c_ - a_
                if w > wmax:
                    break
                if w < wmin or abs(S.h[c_] - S.h[a_]) > rim * A:
                    continue
                seg = S.l[a_ + 1:c_]
                b_ = a_ + 1 + int(np.argmin(seg))
                top = max(S.h[a_], S.h[c_])
                depth = top - S.l[b_]
                if not (dmin * A <= depth <= dmax * A):
                    continue
                if S.h[a_ + 1:c_].max() > top:                   # 杯子里面不能有比两边杯沿更高的
                    continue
                if not (a_ + w / 3.0 <= b_ <= a_ + 2.0 * w / 3.0):   # 杯底在中间三分之一
                    continue
                best = (c_, top, depth)
                break
            if best:
                cups.append(best)
        keep = []
        for c_, top, depth in cups:
            if t <= c_ + k:                                      # 确认那一根只登记，不出信号
                keep.append((c_, top, depth)); continue
            if t - c_ > hmax:
                continue
            hl = S.l[c_ + 1:t + 1].min()
            if hl < top - hdepth * depth:                        # 柄跌得太深，作废
                continue
            if S.c[t] > top:
                if t - c_ >= 3 and S.atr[t] > 0:
                    out.append((t, hl - 0.1 * S.atr[t]))
                continue
            keep.append((c_, top, depth))
        cups = keep
    return out


def sig_cup(S, **o):
    """杯柄：两个摆动高点（左右各 5 根）相隔 30–150 根、高度相差不到 1 个 ATR，中间的最低点比杯沿低 3–15 个 ATR、位置在中间三分之一、中间没有更高的价；
    右杯沿确认以后（它右边第 5 根收盘）到它右边第 30 根，回落一直不超过杯深的一半，其中哪一根收盘高过杯沿：做多，止损在柄的最低价下方 0.1 个 ATR。倒过来的做空。"""
    kw = {x: o[x] for x in ("k", "wmin", "wmax", "rim", "dmin", "dmax", "hmax", "hdepth") if x in o}
    sig, stop, tgt = _out(S.n)
    for t, s in _cup_long(S, **kw):
        _put(sig, stop, tgt, t, 1, s)
    for t, s in _cup_long(_mirror(S), **kw):
        _put(sig, stop, tgt, t, -1, -s)
    return sig, stop, tgt


def _darvas_long(S, look=100, conf=3, life=120):
    """达瓦斯箱体（做多的一边）。返回 (信号那一根, 止损价)。"""
    hi_prev = _roll_prev_max(S.h, look)
    out = []
    st, top, bot, cnt, born = 0, np.nan, np.nan, 0, 0
    for t in range(look, S.n):
        A = S.atr[t]
        if st == 0:
            if S.h[t] > hi_prev[t]:
                st, top, cnt, born = 1, S.h[t], 0, t
        elif st == 1:
            if S.h[t] > top:
                top, cnt, born = S.h[t], 0, t
            else:
                cnt += 1
                if cnt == conf:
                    st, bot, cnt = 2, S.l[born + 1:t + 1].min(), 0
                    cnt = int(t - (born + 1 + int(np.argmin(S.l[born + 1:t + 1]))))
                    if cnt >= conf:
                        st = 3
        elif st == 2:
            if S.h[t] > top:
                st, top, cnt, born = 1, S.h[t], 0, t
            elif S.l[t] < bot:
                bot, cnt = S.l[t], 0
            else:
                cnt += 1
                if cnt >= conf:
                    st = 3
        if st == 3:
            if t - born > life or S.c[t] < bot:
                st = 0
            elif S.c[t] > top:
                if A > 0:
                    out.append((t, bot - 0.1 * A))
                st = 0
    return out


def sig_darvas(S, **o):
    """达瓦斯箱体：创 100 根新高以后连续 3 根没有再创新高，这个高点就是箱顶；之后的最低点连续 3 根没有被跌破，就是箱底。箱体定下来以后，收盘高过箱顶做多，止损在箱底下方 0.1 个 ATR；
    先收到箱底下方、或者从箱顶算起超过 120 根，箱体作废。倒过来的做空。"""
    kw = {x: o[x] for x in ("look", "conf", "life") if x in o}
    sig, stop, tgt = _out(S.n)
    for t, s in _darvas_long(S, **kw):
        _put(sig, stop, tgt, t, 1, s)
    for t, s in _darvas_long(_mirror(S), **kw):
        _put(sig, stop, tgt, t, -1, -s)
    return sig, stop, tgt


def sig_wolfe(S, k=5, **_):
    """沃尔夫波浪：五个交替的摆动点 1-2-3-4-5（做多：1、3、5 是低点）。3 低于 1，4 低于 2 但高于 1，1–3 连线和 2–4 连线都往下、而且 2–4 更陡（收敛），5 跌破 1–3 连线的延长线。
    5 确认的那一根做多，止损在 5 下方 0.1 个 ATR，止盈在 1–4 连线延长到这一根的价位。做空对称。"""
    sig, stop, tgt = _out(S.n)
    for t, piv in _alternating(S, k):
        if len(piv) < 5 or t >= S.n:
            continue
        (i1, t1, p1), (i2, _, p2), (i3, _, p3), (i4, _, p4), (i5, t5, p5) = piv
        if i5 + k != t:
            continue
        d = -t5                                           # 5 是低点做多
        A = S.atr[t]
        if not A > 0:
            continue
        q1, q2, q3, q4, q5 = d * p1, d * p2, d * p3, d * p4, d * p5      # 做空时上下翻过来
        s13, s24 = (q3 - q1) / (i3 - i1), (q4 - q2) / (i4 - i2)
        if not (q3 < q1 and q4 < q2 and q4 > q1 and s13 < 0 and s24 < s13):
            continue
        if not q5 < q1 + s13 * (i5 - i1):
            continue
        target = q1 + (q4 - q1) / (i4 - i1) * (t - i1)
        _put(sig, stop, tgt, t, d, p5 - d * 0.1 * A, d * target)
    return sig, stop, tgt


def sig_fork(S, k=5, **_):
    """安德鲁音叉：三个交替的摆动点 A（低）、B（高）、C（低，比 A 高）。中线从 A 出发穿过 B、C 的中点，下轨是过 C 的平行线。
    C 确认的那一根，如果收盘在下轨和中线之间：做多，止损在 C 下方 0.1 个 ATR，止盈在中线延长到这一根的价位。倒过来的做空。"""
    sig, stop, tgt = _out(S.n)
    for t, piv in _alternating(S, k):
        if len(piv) < 3 or t >= S.n:
            continue
        (ia, ta, pa), (ib, _, pb), (ic, tc, pc_) = piv[-3:]
        if ic + k != t:
            continue
        d = -tc
        A = S.atr[t]
        if not A > 0:
            continue
        qa, qb, qc, c = d * pa, d * pb, d * pc_, d * S.c[t]
        if not qc > qa:
            continue
        mx, my = (ib + ic) / 2.0, (qb + qc) / 2.0
        s = (my - qa) / (mx - ia)
        med, low = qa + s * (t - ia), qc + s * (t - ic)
        if s > 0 and low < c < med:
            _put(sig, stop, tgt, t, d, pc_ - d * 0.1 * A, d * med)
    return sig, stop, tgt


SIG = {"td9": sig_td9, "td13": sig_td13, "cam3": sig_cam3, "cam4": sig_cam4, "cpr": sig_cpr, "mon": sig_monday, "wopen": sig_wopen, "mopen": sig_mopen,
       "hid": sig_hidden, "obv": sig_obv, "stoch": sig_stoch, "doji": sig_doji, "star": sig_star, "three": sig_three,
       "hurst": sig_hurst, "kalman": sig_kalman, "zs": sig_zscore, "cup": sig_cup, "darvas": sig_darvas, "wolfe": sig_wolfe, "fork": sig_fork}
