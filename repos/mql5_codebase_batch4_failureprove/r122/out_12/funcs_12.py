# -*- coding: utf-8 -*-
"""第一百二十二轮 第 12 批：list_12.json 里能翻成规则的 EA。规则见 rules_12.md，全部 25 个的去留见 triage_12.json。"""
from eng import *
import numpy as np
from numba import njit


# ---------------- 小工具 ----------------
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def no_stops(j, d, e): return 0.0, 0.0, 0.0


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（run_book 在 j 开盘进）。"""
    return np.r_[cond[1:], np.zeros(1, dtype=np.asarray(cond).dtype)]


def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rsum(x, n): return pd.Series(x).rolling(n).sum().to_numpy()
def srv_hour(t): return ((t + SRV) // H) % 24
def srv_dow(t): return (((t + SRV) // DAY) + 4) % 7          # 0=周日 … 6=周六（服务器时间）


def last_closed(tB, msB, t_now):
    """在时刻 t_now（毫秒）之前已经收盘的 B 周期最后一根的下标（没有则 −1）。"""
    return np.searchsorted(np.asarray(tB) + msB, t_now, side="right") - 1


def run_book2(D, B, ent, ex, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, reent_same=True):
    """同 eng.run_book（单仓）；reent_same=False 时信号平仓那分钟不能再开新单（要等下一根）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        free_at = m if (why == 0 and reent_same) else m + 1
    return out


def run_openbar(D, B, eo, xl, xs, lossfrac, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """只在每根 K 线开盘动作：eo[i]=±1 第 i 根开盘进场；持仓时 xl[i]/xs[i] 为真则第 i 根开盘平多/平空；
    lossfrac>0：开盘价相对进场价亏损 ≥ lossfrac 也在开盘平。平仓那根不再开新单。没有盘中止损止盈。"""
    o = D["o"]; first = B["first"]; nb = len(first); out = []
    inpos = False; d = 0; s = 0; e = 0.0
    for i in range(1, nb):
        a = first[i]
        if inpos:
            why = -1
            if lossfrac > 0 and d * (o[a] / e - 1) <= -lossfrac: why = 1
            elif (d > 0 and xl[i]) or (d < 0 and xs[i]): why = 0
            elif a - s >= maxhold: why = 0
            if why >= 0:
                out.append(rec(D, ea, coin, tf, s, a, d, e, o[a], why)); inpos = False
            continue
        if eo[i] != 0:
            inpos = True; d = int(eo[i]); s = a; e = o[a]
    if inpos:
        n = len(o) - 1; out.append(rec(D, ea, coin, tf, s, n, d, e, o[n], 0))
    return out


def fractals(h, l):
    """MT4 iFractals：上分形 = 比左边两根（更早）严格高、不低于右边两根；要等右边两根收盘才确认（第 i+2 根收盘后可用）。"""
    n = len(h); up = np.zeros(n); dn = np.zeros(n)
    i = np.arange(2, n - 2)
    cu = (h[i] > h[i - 1]) & (h[i] > h[i - 2]) & (h[i] >= h[i + 1]) & (h[i] >= h[i + 2])
    cd = (l[i] < l[i - 1]) & (l[i] < l[i - 2]) & (l[i] <= l[i + 1]) & (l[i] <= l[i + 2])
    up[i[cu]] = h[i[cu]]; dn[i[cd]] = l[i[cd]]
    return up, dn


# ---------------- 各 EA ----------------
def X7856(D, c):
    """Graal-Crossmuvingi（H1）：EMA13(收盘) 上穿 EMA34(开盘价) 且 Momentum14−100 > 0.1 且在上升 → 平空开多；对称开空。
    止盈 200 点，无止损，可多单并存（不查持仓）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    f, s = ema(B["c"], 13), ema(B["o"], 34); mom = 100 * B["c"] / sh(B["c"], 14) - 100
    up = (f > s) & (sh(f) < sh(s)) & (mom > 0.1) & (mom > sh(mom))
    dn = (f < s) & (sh(f) > sh(s)) & (mom < -0.1) & (mom < sh(mom))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:40] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 200, 0), 0, c, "mt4_7856_GraalCrossmuvingi", "H1", overlap=True)


@njit(cache=False)
def _pamxa(o, h, l, first, buy, sell, up, dn, P, maxhold):
    nb = len(first); n = len(o)
    S = []; M = []; Dd = []; E = []; X = []; W = []
    inpos = False; d = 0; s = 0; e = 0.0; sl = 0.0; tp = 0.0; p0 = 0.0
    for k in range(2, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        if inpos:
            # 新 K 线开盘：先移动止损（25 点 + 步长 5），再看 AO 反向穿零平仓
            px = o[a]
            if d > 0 and px - e > 30 * p0 and sl < px - 30 * p0: sl = px - 25 * p0
            if d < 0 and e - px > 30 * p0 and sl > px + 30 * p0: sl = px + 25 * p0
            if (d > 0 and dn[k]) or (d < 0 and up[k]) or a - s >= maxhold:
                S.append(s); M.append(a); Dd.append(d); E.append(e); X.append(px); W.append(0); inpos = False
        if not inpos and np.isfinite(P[k - 1]):
            dd = 1 if buy[k] else (-1 if sell[k] else 0)
            if dd != 0:
                inpos = True; d = dd; s = a; e = o[a]; p0 = P[k - 1]
                sl = e - d * 50 * p0; tp = e + d * 50 * p0
        if inpos:
            for m in range(a, b):
                if d > 0:
                    if l[m] <= sl:
                        S.append(s); M.append(m); Dd.append(d); E.append(e); X.append(min(sl, o[m])); W.append(1); inpos = False; break
                    if h[m] >= tp:
                        S.append(s); M.append(m); Dd.append(d); E.append(e); X.append(max(tp, o[m])); W.append(2); inpos = False; break
                else:
                    if h[m] >= sl:
                        S.append(s); M.append(m); Dd.append(d); E.append(e); X.append(max(sl, o[m])); W.append(1); inpos = False; break
                    if l[m] <= tp:
                        S.append(s); M.append(m); Dd.append(d); E.append(e); X.append(min(tp, o[m])); W.append(2); inpos = False; break
    return S, M, Dd, E, X, W


def X23201(D, c):
    """Day Trading PAMXA（H1）：日线 AO 上一天刚上穿 0（前天 <0、昨天 >0）当天，H1 Stoch(5,3,3) 上一根主线或信号线 < 25 → 买；
    AO 下穿当天、Stoch > 75 → 卖；AO 反向穿越当天开盘平仓。止损止盈各 50 点，移动 25+5 点只在每根开盘移。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Bd = bars(D, DAY, SRV)
    med = (Bd["h"] + Bd["l"]) / 2; ao = sma(med, 5) - sma(med, 34)
    dk = np.searchsorted(Bd["t"], B["t"], side="right") - 1
    ok = dk >= 2; dk2 = np.clip(dk, 2, None)
    a1, a2 = ao[dk2 - 1], ao[dk2 - 2]
    up = ok & (a2 < 0) & (a1 > 0); dn = ok & (a2 > 0) & (a1 < 0)
    mn, sg = stoch(B, 5, 3, 3); mn1, sg1 = sh(mn), sh(sg)
    buy = up & ((mn1 < 25) | (sg1 < 25)); sell = dn & ((mn1 > 75) | (sg1 > 75))
    S, M, Dd, E, X, W = _pamxa(D["o"], D["h"], D["l"], B["first"], buy, sell, up, dn, P, MAXHOLD_MIN)
    return [rec(D, "mt5_23201_DayTradingPAMXA", c, "H1", s, m, d, e, px, w) for s, m, d, e, px, w in zip(S, M, Dd, E, X, W)]


def X7823(D, c):
    """LBS V1.0（H1 图，照字面）：服务器 09 点、账户里什么单都没有时：挂买入止损 = 上一根 M15 最高 + 1 点 + ATR3(H1)，
    止损 = 该 M15 最低 − 1 点、止盈 = 进场价 + 30 点，不过期；同时市价卖出，止损 +30 点、止盈 −100 点。
    卖出止损单因止盈放在错误一侧被拒，不存在。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; A3 = atr(B, 3); B15 = bars(D, 15 * MIN)
    hr = srv_hour(B["t"]); out = []; t_free = 0
    for k in np.flatnonzero(hr == 9):
        if k < 20 or k + 1 >= len(B["t"]): continue
        a, b = B["first"][k], B["first"][k + 1]
        m0 = max(a, t_free)
        while m0 < b:
            p = P[k - 1]
            j15 = last_closed(B15["t"], 15 * MIN, D["t"][m0])
            if not (np.isfinite(p) and np.isfinite(A3[k - 1])) or j15 < 0: break
            ends = []
            # 市价卖出
            e = o[m0]; ms, pxs, ws = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), -1, e, e + 30 * p, e - 100 * p, 0.0, 0, False)
            out.append(rec(D, "mt4_7823_LBS", c, "H1", m0, ms, -1, e, pxs, ws)); ends.append(ms)
            # 买入止损（不过期）
            lev = B15["h"][j15] + p + A3[k - 1]; slb = B15["l"][j15] - p
            if lev > o[m0]:
                hit = np.flatnonzero(h[m0:] >= lev)
                if len(hit):
                    mf = m0 + hit[0]; eb = max(lev, o[mf])
                    mb, pxb, wb = sim(o, h, l, mf, min(mf + MAXHOLD_MIN, n), 1, eb, slb, lev + 30 * p, 0.0, 0, True)
                    out.append(rec(D, "mt4_7823_LBS", c, "H1", mf, mb, 1, eb, pxb, wb)); ends.append(mb)
                else:
                    ends.append(n)                     # 一直没成交：挂单永远挂着，之后不再开单
            t_free = max(ends) + 1; m0 = t_free
            if t_free >= n: return out
    return out


def X8456(D, c):
    """open_close & stochastic（H1）：每根新 K 线第一笔，Stoch(9,3,3) 主线 > 信号线（用开盘价当作本根收盘/最高/最低算）
    且 本根开盘 < 上一根开盘 且 本根开盘 < 上一根收盘 → 买；全部反过来 → 卖。反向条件在开盘平仓；
    开盘价相对进场亏损 ≥ 0.3%（账户亏损 ≥ 0.3×保证金，按 1:100 杠杆）也平。"""
    B = bars(D, H); o, h, l, cc = B["o"], B["h"], B["l"], B["c"]
    hh, ll = rmax(h, 9), rmin(l, 9)
    num, den = cc - ll, hh - ll
    main = 100 * rsum(num, 3) / np.where(rsum(den, 3) == 0, np.nan, rsum(den, 3))
    hh0 = np.fmax(sh(rmax(h, 8)), o); ll0 = np.fmin(sh(rmin(l, 8)), o)          # 本根只有开盘价时的 9 根最高/最低
    n0 = o - ll0; d0 = hh0 - ll0
    dsum = sh(den) + sh(den, 2) + d0
    main0 = 100 * (sh(num) + sh(num, 2) + n0) / np.where(dsum == 0, np.nan, dsum)
    sig0 = (sh(main) + sh(main, 2) + main0) / 3
    buy = (main0 > sig0) & (o < sh(o)) & (o < sh(cc)); sell = (main0 < sig0) & (o > sh(o)) & (o > sh(cc))
    eo = np.where(buy, 1, np.where(sell, -1, 0)); eo[:20] = 0
    return run_openbar(D, B, eo, sell, buy, 0.003, c, "mt4_8456_OpenCloseStoch", "H1")


def X7872(D, c):
    """Nextbar（H1，direction=1 顺势）：空仓时，上一根收盘 − 9 根前收盘 ≥ 77 点 → 买，≤ −77 点 → 卖。
    之后每根开盘：上一根收盘相对进场价盈利或亏损 ≥ 115 点就平；持有满 10 根开盘平。平仓后同一根可再开。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o = D["o"]; first = B["first"]; nb = len(first); cl = B["c"]
    mv = cl - sh(cl, 8)
    sig = np.where(mv >= 77 * P, 1, np.where(mv <= -77 * P, -1, 0)); sig[:20] = 0
    out = []; inpos = False
    for i in range(20, nb):
        a = first[i]
        if inpos:
            r = cl[i - 1] - e
            why = -1
            if (d > 0 and r >= 115 * p0) or (d < 0 and -r >= 115 * p0): why = 2
            elif (d > 0 and -r >= 115 * p0) or (d < 0 and r >= 115 * p0): why = 1
            elif i == i0 + 10: why = 0
            if why >= 0:
                out.append(rec(D, "mt4_7872_Nextbar", c, "H1", s, a, d, e, o[a], why)); inpos = False
        if not inpos and sig[i - 1] != 0 and np.isfinite(P[i - 1]):
            inpos = True; d = int(sig[i - 1]); s = a; e = o[a]; p0 = P[i - 1]; i0 = i
    return out


def _cci_m30_partial(c15, t15):
    """M15 第 j 根收盘时看到的 M30 CCI(12, 收盘)：最新一个值是正在走的 M30 的当前收盘（= c15[j]）。"""
    n = len(c15); endm30 = ((t15 + 15 * MIN) % (30 * MIN)) == 0
    k = np.where(endm30, 2, 1)
    idx = np.empty((n, 12), dtype=np.int64); idx[:, 0] = np.arange(n)
    for q in range(1, 12): idx[:, q] = np.arange(n) - k - 2 * (q - 1)
    valid = idx[:, -1] >= 0; idx = np.clip(idx, 0, None)
    x = c15[idx]; m = x.mean(1); md = np.abs(x - m[:, None]).mean(1)
    out = (x[:, 0] - m) / np.where(md == 0, np.nan, 0.015 * md); out[~valid] = np.nan
    return out


def X7601(D, c):
    """Sweet_Spot_Extreme（M15）：EMA85(中价) 上一根 > 再前一根、EMA70(中价) 刚收盘 > 前一根、M30 CCI(12) < −200 → 买；
    全部反过来且 CCI > 200 → 卖。EMA85 拐头（≤ 前一根）平多；盈利 > 10 点平（实际是止盈）。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; med = price(B, 4)
    m85, m70 = ema(med, 85), ema(med, 70); cci = _cci_m30_partial(B["c"], B["t"])
    up85 = m85 > sh(m85); dn85 = m85 < sh(m85)
    buy = up85 & (m70 > sh(m70)) & (cci < -200); sell = dn85 & (m70 < sh(m70)) & (cci > 200)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:200] = 0
    ex = np.where(~up85, 1, np.where(~dn85, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 10, 0), 0, c, "mt4_7601_SweetSpotExtreme", "M15")


def X7710(D, c):
    """Breadandbutter2（H1，按原意修）：LWMA5/10/15（开盘价，含本根开盘）上一根 5<10<15、本根 5>10>15 → 买；反过来 → 卖。
    空仓才开，止损止盈各 20 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; op = B["o"]
    w5, w10, w15 = lwma(op, 5), lwma(op, 10), lwma(op, 15)
    r0 = (w5 > w10) & (w10 > w15); f0 = (w5 < w10) & (w10 < w15)
    rise = sh(f0.astype(float)) == 1; fall = sh(r0.astype(float)) == 1
    co = np.where(rise & r0, 1, np.where(fall & f0, -1, 0)); co[:20] = 0
    ent = at_open(co)
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 20, 20, 0), 0, c, "mt4_7710_Breadandbutter2", "H1")


def X19503(D, c):
    """Larry Conners RSI2（H1）：RSI(2) < 6 且 收盘 > SMA200 → 买；RSI > 95 且 收盘 < SMA200 → 卖。
    收盘 > SMA5 平多、< SMA5 平空；止损 30、止盈 60 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    r = rsi(cl, 2); s200, s5 = sma(cl, 200), sma(cl, 5)
    buy = (r < 6) & (cl > s200) & ~(cl > s5); sell = (r > 95) & (cl < s200) & ~(cl < s5)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:210] = 0
    ex = np.where(cl > s5, 1, np.where(cl < s5, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 30, 60, 0), 0, c, "mt5_19503_LarryConnersRSI2", "H1")


@njit(cache=False)
def _bw(o, h, l, c, first, bo, bh, bl, P, teeth1, gopen, fu_s, fd_s, fu_a, fd_a, maxhold):
    nb = len(first); n = len(o)
    S = []; M = []; Dd = []; E = []; X = []; W = []
    inpos = False; d = 0; s = 0; e = 0.0; sl = 0.0
    for k in range(40, nb):
        p = P[k - 1]
        if not np.isfinite(p) or not np.isfinite(teeth1[k]): continue
        filt = 3.0 * p
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        O = bo[k]; hi = -1e300; lo = 1e300
        for m in range(a, b):
            if inpos:
                # 每个 tick（这里每分钟开头）按分形/鳄鱼齿重算止损，只往有利方向移
                px = o[m]
                if d > 0:
                    if bl[k - 1] < teeth1[k] and sl == 0.0: cand = bl[k - 1] - filt
                    elif fd_a[k] >= teeth1[k]: cand = fd_a[k] - filt
                    else: cand = teeth1[k] - filt
                    if cand != sl and px - cand > 0 and (cand > sl or sl == 0.0): sl = cand
                    if sl != 0.0 and l[m] <= sl:
                        S.append(s); M.append(m); Dd.append(d); E.append(e); X.append(min(sl, o[m])); W.append(1); inpos = False
                else:
                    if bh[k - 1] > teeth1[k] and sl == 0.0: cand = bh[k - 1] + filt
                    elif fu_a[k] <= teeth1[k] and fu_a[k] > 0: cand = fu_a[k] + filt
                    else: cand = teeth1[k] + filt
                    if cand != sl and cand - px > 0 and (cand < sl or sl == 0.0): sl = cand
                    if sl != 0.0 and h[m] >= sl:
                        S.append(s); M.append(m); Dd.append(d); E.append(e); X.append(max(sl, o[m])); W.append(1); inpos = False
                if inpos and m - s >= maxhold:
                    S.append(s); M.append(m); Dd.append(d); E.append(e); X.append(o[m]); W.append(0); inpos = False
            hi = max(hi, h[m]); lo = min(lo, l[m])
            if inpos or m + 1 >= n: continue
            fu = fu_s[k]; fd = fd_s[k]; cm = c[m]; sig = 0
            if gopen[k]:
                if fd > 0 and lo + filt <= fd and O >= fd and cm < O: sig = -1
                if fu > 0 and hi - filt >= fu and O <= fu and cm > O: sig = 1
            else:
                if fd > 0 and cm < O and ((bl[k - 1] <= fd and bo[k - 1] >= fd and lo + filt < bl[k - 1]) or
                                          (bl[k - 2] <= fd and bo[k - 2] >= fd and lo + filt < bl[k - 2])): sig = -1
                if fu > 0 and cm > O and ((bh[k - 1] >= fu and bo[k - 1] <= fu and hi - filt > bh[k - 1]) or
                                          (bh[k - 2] >= fu and bo[k - 2] <= fu and hi - filt > bh[k - 2])): sig = 1
            if sig != 0 and m + 1 < b:
                inpos = True; d = sig; s = m + 1; e = o[m + 1]; sl = 0.0
    if inpos:
        S.append(s); M.append(n - 1); Dd.append(d); E.append(e); X.append(o[n - 1]); W.append(0)
    return S, M, Dd, E, X, W


@njit(cache=False)
def _frac_pick(up, dn, teeth1, lim):
    """第 k 根当作当前根：从 k−3 往回找。fu_s：值 ≥ 齿线的上分形；fd_s：值 ≤ 齿线的下分形；fu_a/fd_a：最近一个任意分形。"""
    n = len(up); fu_s = np.zeros(n); fd_s = np.zeros(n); fu_a = np.zeros(n); fd_a = np.zeros(n)
    for k in range(3, n):
        t = teeth1[k]; gu = False; gd = False; au = False; ad = False
        for i in range(k - 3, max(-1, k - 3 - lim), -1):
            if up[i] > 0:
                if not au: fu_a[k] = up[i]; au = True
                if (not gu) and up[i] >= t: fu_s[k] = up[i]; gu = True
            if dn[i] > 0:
                if not ad: fd_a[k] = dn[i]; ad = True
                if (not gd) and dn[i] <= t: fd_s[k] = dn[i]; gd = True
            if gu and gd and au and ad: break
    return fu_s, fd_s, fu_a, fd_a


def X13859(D, c):
    """简单威廉姆斯 Bill_Williams（H1，参数按 5 位报价 ÷10）：鳄鱼张口（颚−齿 ≥ 25 点、唇−齿 ≥ 15 点）时，本根价格越过
    最近的有效分形 3 点且本根收阳/收阴 → 顺势进场；未张口时看前一/两根刺破分形后本根再创新高/新低。止损按分形/齿线逐 tick 移动。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; med = price(B, 4)
    jaw, teeth, lips = smma(med, 13), smma(med, 8), smma(med, 5)
    teeth1 = sh(teeth, 6); jaw1 = sh(jaw, 9); lips1 = sh(lips, 4)          # shift 1 再加各自右移 5/8/3
    Pk = sh(P)
    gopen = (np.abs(jaw1 - teeth1) >= 25 * Pk) & (np.abs(lips1 - teeth1) >= 15 * Pk)
    up, dn = fractals(B["h"], B["l"])
    t1 = np.nan_to_num(teeth1, nan=np.nan)
    fu_s, fd_s, fu_a, fd_a = _frac_pick(up, dn, np.nan_to_num(teeth1, nan=0.0), 2000)
    S, M, Dd, E, X, W = _bw(D["o"], D["h"], D["l"], D["c"], B["first"], B["o"], B["h"], B["l"], P, t1,
                           np.nan_to_num(gopen.astype(np.float64)) > 0, fu_s, fd_s, fu_a, fd_a, MAXHOLD_MIN)
    return [rec(D, "mt4_13859_BillWilliams", c, "H1", s, m, d, e, px, w) for s, m, d, e, px, w in zip(S, M, Dd, E, X, W)]


def X8441(D, c):
    """Open_close（H1）：每根新 K 线第一笔：本根开盘 > 上一根开盘 且 < 上一根收盘 → 买；开盘 < 上一根开盘 且 > 上一根收盘 → 卖。
    多单：开盘 < 上一根开盘 且 < 上一根收盘 时平；空单对称。开盘价亏损 ≥ 0.3%（0.3×保证金，1:100）也平。"""
    B = bars(D, H); o, cc = B["o"], B["c"]; po, pc = sh(o), sh(cc)
    buy = (o > po) & (o < pc); sell = (o < po) & (o > pc)
    xl = (o < po) & (o < pc); xs = (o > po) & (o > pc)
    eo = np.where(buy, 1, np.where(sell, -1, 0)); eo[:5] = 0
    return run_openbar(D, B, eo, xl, xs, 0.003, c, "mt4_8441_OpenClose", "H1")


def X1431(D, c):
    """MACDWaterlineCrossExpectator（M15）：MACD(12,26,9) 信号线（SMA）上穿 0 买、下穿 0 卖，买卖轮流（从买开始）。
    净额账户：反向信号来时若原单还在，只把它平掉、不反手；原单已被止损止盈平掉则开新单。止损 30、止盈 60 点。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    _, sg = macd(B["c"], 12, 26, 9); s1 = sh(sg)
    upx = (sg > 0) & (s1 < 0); dnx = (sg < 0) & (s1 > 0)
    first = B["first"]; nb = len(first)
    ev = []; flag = 1
    for j in np.flatnonzero(upx | dnx):
        if j < 40 or j + 1 >= nb: continue
        d = 1 if upx[j] else -1
        if d == flag: ev.append((j, d)); flag = -flag
    out = []; closing = False
    for q, (j, d) in enumerate(ev):
        s = first[j + 1]
        if closing: closing = False; continue
        nxt = first[ev[q + 1][0] + 1] if q + 1 < len(ev) else n
        cap = min(nxt, s + MAXHOLD_MIN, n); p = P[j]
        if not np.isfinite(p): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], o[s] - d * 30 * p, o[s] + d * 60 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_1431_MACDWaterline", c, "M15", s, m, d, o[s], px, why))
        closing = (why == 0 and m == nxt and nxt < n)
    return out


def X7609(D, c):
    """SMC MaxMin（H1）：服务器 15:00 空仓且无挂单时，在上一根 H1 最高 +1 点挂买入止损、最低 −1 点挂卖出止损；
    17:00 撤掉没成交的。买单止损 = 上一根最低 − 30 点，卖单止损 = 挂单时价格 + 30 点；止盈 ±500 点（从挂单时价格算）；移动止损 30 点。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; hr = srv_hour(B["t"]); first = B["first"]; nb = len(first)
    out = []; t_free = 0
    for k in np.flatnonzero(hr == 15):
        if k < 20 or k + 2 >= nb: continue
        a = first[k]; b = first[k + 2]; p = P[k - 1]
        if a < t_free or not np.isfinite(p): continue
        if B["t"][k + 2] - B["t"][k] != 2 * H: continue
        ends = []; px0 = o[a]
        for d, lev, slv in ((1, B["h"][k - 1] + p, B["l"][k - 1] - 30 * p), (-1, B["l"][k - 1] - p, px0 + 30 * p)):
            if (d > 0 and lev <= px0) or (d < 0 and lev >= px0): continue
            seg = (h[a:b] >= lev) if d > 0 else (l[a:b] <= lev)
            hit = np.flatnonzero(seg)
            if not len(hit): continue
            m0 = a + hit[0]; e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
            m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, slv, px0 + d * 500 * p, 30 * p, 1, True)
            out.append(rec(D, "mt4_7609_SMCMaxMin", c, "H1", m0, m, d, e, px, why)); ends.append(m)
        if ends: t_free = max(ends) + 1
    return out


@njit(cache=False)
def _donch(o, h, l, first, HH, LL, MID, AT, d, maxhold):
    nb = len(first); n = len(o)
    S = []; M = []; E = []; X = []; W = []
    inpos = False; s = 0; e = 0.0; sl = 0.0
    for k in range(21, nb):
        if not (np.isfinite(HH[k]) and np.isfinite(AT[k])): continue
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        if inpos:
            if (d > 0 and o[a] < MID[k]) or (d < 0 and o[a] > MID[k]) or a - s >= maxhold:
                S.append(s); M.append(a); E.append(e); X.append(o[a]); W.append(0); inpos = False
            elif d > 0 and MID[k] > sl + 0.1 * AT[k] and o[a] - MID[k] >= 0: sl = MID[k]
            elif d < 0 and MID[k] < sl - 0.1 * AT[k] and MID[k] - o[a] >= 0: sl = MID[k]
        pend = False; lev = 0.0; slp = 0.0
        if not inpos:
            lev = HH[k] if d > 0 else LL[k]; slp = MID[k]
            pend = (lev - o[a] >= 0) if d > 0 else (o[a] - lev >= 0)
        for m in range(a, b):
            if inpos:
                if d > 0 and l[m] <= sl:
                    S.append(s); M.append(m); E.append(e); X.append(min(sl, o[m])); W.append(1); inpos = False; break
                if d < 0 and h[m] >= sl:
                    S.append(s); M.append(m); E.append(e); X.append(max(sl, o[m])); W.append(1); inpos = False; break
            elif pend:
                if (d > 0 and h[m] >= lev) or (d < 0 and l[m] <= lev):
                    inpos = True; pend = False; s = m; sl = slp
                    e = max(lev, o[m]) if d > 0 else min(lev, o[m])
                    if (d > 0 and l[m] <= sl) or (d < 0 and h[m] >= sl):       # 成交那一分钟只认止损
                        S.append(s); M.append(m); E.append(e); X.append(sl); W.append(1); inpos = False; break
    if inpos:
        S.append(s); M.append(n - 1); E.append(e); X.append(o[n - 1]); W.append(0)
    return S, M, E, X, W


def X49272(D, c):
    """Simple Breakout（H1）：每根开盘在前 20 根最高挂买入止损、最低挂卖出止损（只挂一根，下根撤掉重挂），
    止损 = 20 根通道中线；每根开盘价跌破中线就平，中线上移超过 0.1×ATR20 就把止损移到中线。多空两本账各自一单。"""
    B = bars(D, H); HH = sh(rmax(B["h"], 20)); LL = sh(rmin(B["l"], 20)); MID = (HH + LL) / 2; AT = sh(atr(B, 20))
    out = []
    for d in (1, -1):
        S, M, E, X, W = _donch(D["o"], D["h"], D["l"], B["first"], HH, LL, MID, AT, d, MAXHOLD_MIN)
        out += [rec(D, "mt5_49272_BreakoutStrategy", c, "H1", s, m, d, e, px, w) for s, m, e, px, w in zip(S, M, E, X, W)]
    return out


def X18704(D, c):
    """EURUSD breakout（MT5 改写版，M15）：周二到周五，服务器 02:00 取之前 24 根 M15 的最高/最低，振幅 ≤ 72 点才交易；
    服务器 11:00–14:45 开盘的 M15：上一根最低 > 区间高 + 0.3 点 → 买；上一根最高 < 区间低 − 0.3 点 → 卖。每天多空各一次，止损 12、止盈 15 点。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; t = B["t"]; hr = srv_hour(t); dow = srv_dow(t)
    day = (t + SRV) // DAY; nb = len(t)
    ent = np.zeros(nb, dtype=np.int64)
    top = low = None; small = False; cur = -1; bought = sold = False
    for i in range(30, nb):
        if day[i] != cur:
            cur = day[i]; top = None; small = False; bought = sold = False
        if dow[i] < 2 or dow[i] > 5: continue
        if top is None and hr[i] == 2:
            top = B["h"][i - 24:i].max(); low = B["l"][i - 24:i].min(); p = P[i - 1]
            small = np.isfinite(p) and (top - low) <= 72 * p
        if top is None or not small or not (11 <= hr[i] <= 14): continue
        pp = P[i - 1]
        if not np.isfinite(pp): continue
        if (not bought) and B["l"][i - 1] > top + 0.3 * pp: ent[i - 1] = 1; bought = True
        if (not sold) and B["h"][i - 1] < low - 0.3 * pp: ent[i - 1] = -1; sold = True
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 12, 15, 0), 0, c, "mt5_18704_EURUSDbreakout", "M15", overlap=True)


def X1049(D, c):
    """TradeChannel（MT5 改写版，H1）：Resist/Support = 最近 20 根最高/最低（含上一根），Prev = 错一根的 20 根；Pivot =(R+S+收盘)/3。
    通道上沿没变且（上一根最高触到上沿 或 收盘在 Pivot 和上沿之间）→ 买，止损 = Support（ATR 句柄从没读，等于 0）；
    下沿对称 → 卖，止损 = Resist。上一根最高触到没变的上沿平多，最低触到没变的下沿平空；移动止损 30 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; hh, ll, cl = B["h"], B["l"], B["c"]
    R, S = rmax(hh, 20), rmin(ll, 20); Rp, Sp = sh(R), sh(S); piv = (R + S + cl) / 3
    rs, ss = (R == Rp), (S == Sp)
    opb = (rs & (hh >= R)) | (rs & (cl < R) & (cl > piv)); ops = (ss & (ll <= S)) | (ss & (cl > S) & (cl < piv))
    ent = np.where(opb & ~ops, 1, np.where(ops & ~opb, -1, 0)); ent[:30] = 0
    cb = rs & (hh >= R); cs = ss & (ll <= S)
    ex = np.where(cb, 1, np.where(cs, -1, 0))

    def stops(j, d, e):
        sl = S[j] if d > 0 else R[j]
        if (d > 0 and not sl < e) or (d < 0 and not sl > e): return np.nan, 0.0, 0.0
        return sl, 0.0, 30 * P[j]
    return run_book(D, B, ent, ex, stops, 1, c, "mt5_1049_TradeChannel", "H1")


def X21697(D, c):
    """XIT Three MA Cross（H1）：MACD 主线、信号线都在升，信号线比主线低 0.7 点以上，SMA14、SMA4 都在升，SMA14 > SMA60，SMA4 > SMA14 → 买；
    全部反过来 → 卖。止损、止盈 = 1 倍 H4 ATR14；SMA4 跌破 SMA14 平多（涨破平空）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    s60, s14, s4 = sma(cl, 60), sma(cl, 14), sma(cl, 4); mm, ms = macd(cl, 12, 26, 9)
    tr_ = 0.7 * P
    buy = (mm > sh(mm)) & (ms > sh(ms)) & (ms < mm - tr_) & (s14 > sh(s14)) & (s4 > sh(s4)) & (s14 > s60) & (s4 > s14)
    sell = (mm < sh(mm)) & (ms < sh(ms)) & (ms > mm + tr_) & (s14 < sh(s14)) & (s4 < sh(s4)) & (s14 < s60) & (s4 < s14)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:130] = 0
    ex = np.where(s4 < s14, 1, np.where(s4 > s14, -1, 0))
    B4 = bars(D, 4 * H, SRV); A4 = atr(B4, 14)
    k4 = last_closed(B4["t"], 4 * H, B["t"] + H); A4h = np.where(k4 >= 0, A4[np.clip(k4, 0, None)], np.nan)

    def stops(j, d, e):
        a = A4h[j]
        return e - d * a, e + d * a, 0.0
    return run_book(D, B, ent, ex, stops, 0, c, "mt5_21697_XITThreeMACross", "H1")


def X58250(D, c):
    """Adjustable MA（H1）：每根新 K 线开盘，EMA3 与 EMA9（本根收盘用开盘价代替）差距 ≥ 3 点时定方向；
    方向翻转就平掉原单反手（第一次定方向不开单）。无止损止盈。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, cl = B["o"], B["c"]; nb = len(o)
    e3, e9 = ema(cl, 3), ema(cl, 9); a3, a9 = 2 / 4, 2 / 10
    f0 = a3 * o + (1 - a3) * sh(e3); s0 = a9 * o + (1 - a9) * sh(e9)
    gap = 3 * sh(P); df = f0 - s0
    flip = np.zeros(nb, dtype=np.int64); st = 0
    for i in range(20, nb):
        if not np.isfinite(gap[i]) or not np.isfinite(df[i]): continue
        if st == 0:
            if df[i] >= gap[i]: st = 1
            elif -df[i] >= gap[i]: st = -1
        elif st == 1 and -df[i] >= gap[i]: st = -1; flip[i] = -1
        elif st == -1 and df[i] >= gap[i]: st = 1; flip[i] = 1
    ent = at_open(flip); ex = at_open(-flip)
    return run_book(D, B, ent, ex, no_stops, 0, c, "mt4_58250_AdjustableMA", "H1")


FUNCS = [X7856, X23201, X7823, X8456, X7872, X7601, X7710, X19503, X13859, X8441, X1431, X7609, X49272, X18704,
         X1049, X21697, X58250]
