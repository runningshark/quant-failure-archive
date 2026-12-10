# -*- coding: utf-8 -*-
"""第一百二十三轮 第 13 批：list_13.json 里能翻成规则的 EA。规则见 rules_13.md，全部 25 个的去留见 triage_13.json。"""
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# ---------------- 小工具 ----------------
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（run_book 在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def lag(x, k): return sh(np.asarray(x, float), k) if k > 0 else np.asarray(x, float)


def adx_ema(B, n):
    """MT4/MT5 iADX 口径：+DM/−DM 取大者，原始 DI = 100×DM/TR，再做 EMA(n)。返回 (adx, +DI, −DI)。"""
    h, l, c = B["h"], B["l"], B["c"]
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
    up = np.maximum(up, 0); dn = np.maximum(dn, 0)
    pdm = np.where(up > dn, up, 0.0); mdm = np.where(dn > up, dn, 0.0)
    pc = sh(c); trr = np.nanmax(np.vstack([h, pc]), axis=0) - np.nanmin(np.vstack([l, pc]), axis=0)
    pr = np.where(trr > 0, 100 * pdm / np.where(trr > 0, trr, 1), 0.0); mr = np.where(trr > 0, 100 * mdm / np.where(trr > 0, trr, 1), 0.0)
    pdi, mdi = ema(pr, n), ema(mr, n)
    dx = np.where(pdi + mdi > 0, 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, 1), 0.0)
    return ema(dx, n), pdi, mdi


def ao_ac(B):
    """AO = SMA5(中价) − SMA34(中价)；AC = AO − SMA5(AO)。"""
    md = (B["h"] + B["l"]) / 2
    ao = sma(md, 5) - sma(md, 34)
    return ao, ao - sma(ao, 5)


def idx_closed(Bx, dur, T):
    """在时刻 T（毫秒）已经收盘的 Bx 最后一根的下标（收盘时刻 = 开盘 + dur ≤ T）。"""
    return np.searchsorted(Bx["t"] + dur, T, "right") - 1


def minute_bar(D, B):
    """每分钟属于 B 的第几根。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


@njit(cache=False)
def simx(o, h, l, s, cap, d, e, sl, tp, tr_trig, tr_dist, first_sl_only):
    """1 分钟逐笔：止损/止盈；浮盈 > tr_trig 后止损跟在 极值 − tr_dist（只朝有利方向移）。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if tr_dist > 0 and h[m] - e > tr_trig and h[m] - tr_dist > sl: sl = h[m] - tr_dist
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if tr_dist > 0 and e - l[m] > tr_trig and (sl <= 0 or l[m] + tr_dist < sl): sl = l[m] + tr_dist
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_reent(D, B, ent, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """信号 ent[j] 在整根 j+1 期间都有效：只要空仓就在那一分钟开盘进（源码逐 tick/定时器检查、空仓即开）。单仓。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        a = first[j + 1]; b = first[j + 2] if j + 2 < nb else n
        s = max(a, free_at); d = int(ent[j])
        while s < b:
            sl, tp, trl = stops(j, d, o[s])
            if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): break
            cap = min(s + maxhold, n)
            m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
            out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
            free_at = m if why == 0 else m + 1
            s = free_at
    return out


# ---------------- 各 EA ----------------
@njit(cache=False)
def _wss(o, h, l, c, hr, bid, lwb, lwr, rtl, rts, P, trail_pts, h0, h1):
    n = len(o); N = n // 30 + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    pos = 0; e = 0.0; sl = 0.0; tp = 0.0; s0 = 0; tenb = True; lastbar = -1
    for m in range(1, n):
        k = bid[m]
        if k < 1 or not np.isfinite(lwb[m]) or not np.isfinite(P[m]): continue
        if k != lastbar:
            tenb = True; lastbar = k
        inside = hr[m] >= h0 and hr[m] <= h1
        if pos != 0:
            if not inside:
                S[cnt] = s0; M[cnt] = m; Dd[cnt] = pos; E[cnt] = e; X[cnt] = o[m]; W[cnt] = 0; cnt += 1; pos = 0
            else:
                fm = m == s0; ex = False; px = 0.0; why = 0
                if pos > 0:
                    if l[m] <= sl:
                        px = sl if (o[m] > sl or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and h[m] >= tp:
                        px = tp if o[m] < tp else o[m]; why = 2; ex = True
                    elif h[m] - e > trail_pts * P[m] and h[m] - trail_pts * P[m] > sl:
                        sl = h[m] - trail_pts * P[m]
                else:
                    if h[m] >= sl:
                        px = sl if (o[m] < sl or fm) else o[m]; why = 1; ex = True
                    elif (not fm) and l[m] <= tp:
                        px = tp if o[m] > tp else o[m]; why = 2; ex = True
                    elif e - l[m] > trail_pts * P[m] and l[m] + trail_pts * P[m] < sl:
                        sl = l[m] + trail_pts * P[m]
                if ex:
                    S[cnt] = s0; M[cnt] = m; Dd[cnt] = pos; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1; pos = 0
                    continue
        if not inside: continue
        up = c[m - 1] < lwb[m] and h[m] >= lwb[m]
        dn = c[m - 1] > lwr[m] and l[m] <= lwr[m]
        if pos != 0:
            if up or dn: tenb = False
            continue
        if up and tenb:
            f = lwb[m] if o[m] < lwb[m] else o[m]
            tenb = False
            if rtl[m] > f and lwr[m] < f:
                pos = 1; e = f; sl = lwr[m]; tp = rtl[m]; s0 = m
        elif dn and tenb:
            f = lwr[m] if o[m] > lwr[m] else o[m]
            tenb = False
            if rts[m] < f and lwb[m] > f:
                pos = -1; e = f; sl = lwb[m]; tp = rts[m]; s0 = m
        if cnt >= N - 2: break
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X7591(D, c):
    """Wss_trader（mt4 7591）：前一日轴点 ± 20 点穿越进场，8–16 点交易，17 点全平，移动止损 20 点。"""
    B = bars(D, H); Dd = bars(D, DAY, SRV); P = atr(B, 14) / PTS["H1"]; nb = len(B["t"])
    di = np.searchsorted(Dd["t"], B["t"], "right") - 1 - 1                  # 前一个服务器日
    ok = di >= 0; di = np.clip(di, 0, None)
    pH, pL, pC = Dd["h"][di], Dd["l"][di], Dd["c"][di]
    piv = (pH + pL + pC) / 3; Pk = lag(P, 1)                                 # 点数用上一根已收盘 H1
    lwb = piv + 20 * Pk; lwr = piv - 20 * Pk; lrr = piv - 40 * Pk
    rtl = np.maximum(pC + (pH - pL) * 1.1 / 2, lrr - 20 * Pk)
    rts = np.minimum(pC - (pH - pL) * 1.1 / 2, lrr - 20 * Pk)
    for a in (lwb, lwr, rtl, rts): a[~ok] = np.nan
    mb = minute_bar(D, B); hr = srv_hour(D["t"]).astype(np.int64)
    S, M, Dr, E, X, W = _wss(D["o"], D["h"], D["l"], D["c"], hr, mb, lwb[mb], lwr[mb], rtl[mb], rts[mb], Pk[mb], 20.0, 8, 16)
    return [rec(D, "mt4_7591_WssTrader", c, "H1", int(S[i]), int(M[i]), int(Dr[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


def X8484(D, c):
    """hilow（mt4 8484，H1）：近 3 根回到 50 根高点附近 + SMMA3(中价) 拐头 + 高点递降 → 卖；低点那边（源码 bug：用的是第 54 根的最低价）→ 买。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, Ll = B["h"], B["l"]
    m = smma((Hh + Ll) / 2, 3)
    hi = lag(rmax(Hh, 50), 5)                       # 源码 High[5..54] → j−5..j−54
    lw = lag(Ll, 54)                                # 源码 zLow 返回 Low[54]（bug，照字面）
    h1, h2, h3 = lag(Hh, 1), lag(Hh, 2), lag(Hh, 3); l1, l2, l3 = lag(Ll, 1), lag(Ll, 2), lag(Ll, 3)
    m0, m1, m2, m3 = m, lag(m, 1), lag(m, 2), lag(m, 3)
    hmax = np.maximum(h1, np.maximum(h2, h3)); lmin = np.minimum(l1, np.minimum(l2, l3))
    ss = (hmax > hi - 5 * P) & (m3 <= m2) & (m2 >= m1) & (m1 >= m0) & (h3 >= h2) & (h2 >= h1)
    bb = (lmin < lw + 5 * P) & (m3 >= m2) & (m2 <= m1) & (m1 <= m0) & (l3 <= l2) & (l2 <= l1)
    ent = np.where(bb, 1, np.where(ss, -1, 0)); ent[:60] = 0
    ex = np.where(ss, 1, np.where(bb, -1, 0))
    def st(j, d, e):
        p = P[j]
        if d > 0: return e - 30 * p, e + 50 * p, 30 * p
        return e - 30 * p, e - 50 * p, 30 * p         # 空单：源码条件 OpenPrice < Ask+30点 立即成立 → 进场即按进场价平
    return run_book(D, B, ent, ex, st, 1, c, "mt4_8484_HiLow", "H1")


@njit(cache=False)
def _psar_open(h, l, o, step, mx):
    """每根 K 线开盘第一笔时 MT4 iSAR(shift 0) 的值：用前面各根推出的本根 SAR；开盘价已越过就翻转成 EP。"""
    n = len(h); out = np.full(n, np.nan); up = True; af = step; ep = h[0]; sar = l[0]
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i >= 2 else l[i - 1])
            out[i] = ep if o[i] < sar else sar
            if l[i] < sar: up = False; sar = ep; ep = l[i]; af = step
            elif h[i] > ep: ep = h[i]; af = min(af + step, mx)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i >= 2 else h[i - 1])
            out[i] = ep if o[i] > sar else sar
            if h[i] > sar: up = True; sar = ep; ep = h[i]; af = step
            elif l[i] < ep: ep = l[i]; af = min(af + step, mx)
    return out


@njit(cache=False)
def _ytg_limits(o, h, l, first, parab, Pk, slp, k0):
    n = len(o); nb = len(first); N = 4 * nb + 10
    S = np.empty(N, np.int64); Dd = np.empty(N, np.int64); E = np.empty(N); SL = np.empty(N); TP = np.empty(N); cnt = 0
    bl = 0.0; bsl = 0.0; btp = 0.0; hb = False
    sl_ = 0.0; ssl = 0.0; stp = 0.0; hs = False
    for k in range(k0, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        pa = parab[k]; p = Pk[k]
        if np.isfinite(pa) and np.isfinite(p):
            if pa < o[a]:
                bl = pa; bsl = pa - slp * p; btp = pa + slp * p; hb = True
            if pa > o[a]:
                sl_ = pa; ssl = pa + slp * p; stp = pa - slp * p; hs = True
        for m in range(a, b):
            if hb and l[m] <= bl:
                S[cnt] = m; Dd[cnt] = 1; E[cnt] = bl if o[m] > bl else o[m]; SL[cnt] = bsl; TP[cnt] = btp; cnt += 1; hb = False
            if hs and h[m] >= sl_:
                S[cnt] = m; Dd[cnt] = -1; E[cnt] = sl_ if o[m] < sl_ else o[m]; SL[cnt] = ssl; TP[cnt] = stp; cnt += 1; hs = False
            if not hb and not hs: break
        if cnt >= N - 4: break
    return S[:cnt], Dd[:cnt], E[:cnt], SL[:cnt], TP[:cnt]


def X8926(D, c):
    """ytg_Parabolic_exp（mt4 8926，H4）：每根 H4 开盘在 SAR(0.009,0.2) 处挂限价单（SAR 在价下挂买限、在价上挂卖限，已有就移到新 SAR），止损止盈各 50 点；每笔成交独立持有。"""
    B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    parab = _psar_open(B["h"], B["l"], B["o"], 0.009, 0.2)
    S, Dr, E, SL, TP = _ytg_limits(o, h, l, B["first"], parab, lag(P, 1), 50.0, 30)
    out = []
    for i in range(len(S)):
        s = int(S[i]); d = int(Dr[i])
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, E[i], SL[i], TP[i], 0.0, 0, True)
        out.append(rec(D, "mt4_8926_ytgParabolicExp", c, "H4", s, m, d, E[i], px, why, fin=MAKER))
    return out


def X1053(D, c):
    """gpfTCPivotStop（mt5 1053，H1）：收盘上穿/下穿前一日轴点 → 买/卖；止损 S3/R3、止盈 R3/S3（不合规时改 S2/R3、R2/S3）。"""
    B = bars(D, H); Dd = bars(D, DAY, SRV); cl = B["c"]; nb = len(cl)
    tk = np.r_[B["t"][1:], B["t"][-1] + H]                                    # 第 j+1 根开盘时刻
    di = np.searchsorted(Dd["t"], tk, "right") - 2; ok = di >= 0; di = np.clip(di, 0, None)
    hh, ll, cc = Dd["h"][di], Dd["l"][di], Dd["c"][di]
    pv = (hh + ll + cc) / 3; r1 = 2 * pv - ll; s1 = 2 * pv - hh; r2 = pv + (r1 - s1); s2 = pv - (r1 - s1)
    r3 = hh + 2 * (pv - ll); s3 = ll - 2 * (hh - pv)
    c1, c2 = cl, lag(cl, 1)
    buy = ok & (c1 > pv) & (c2 <= pv); sell = ok & (c1 < pv) & (c2 >= pv)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ent[:2] = 0
    def st(j, d, e):
        if d > 0:
            if s3[j] < e and r3[j] > e: return s3[j], r3[j], 0.0
            if s2[j] < e and r3[j] > e: return s2[j], r3[j], 0.0
        else:
            if r3[j] > e and s3[j] < e: return r3[j], s3[j], 0.0
            if r2[j] > e and s3[j] < e: return r2[j], s3[j], 0.0
        return np.nan, np.nan, np.nan
    return run_book(D, B, ent, np.zeros(nb, int), st, 0, c, "mt5_1053_gpfTCPivotStop", "H1")


def X16877(D, c):
    """Simple FX（mt5 16877，H1）：EMA50/EMA200(中价) 连续两根同向定趋势，趋势与上次开仓方向相反时开仓；反向趋势平仓；止损 30 止盈 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = (B["h"] + B["l"]) / 2
    sf, lf = ema(md, 50), ema(md, 200); nb = len(sf)
    tr_ = np.where((sf > lf) & (lag(sf, 1) > lag(lf, 1)), 1, np.where((sf < lf) & (lag(sf, 1) < lag(lf, 1)), -1, 0)); tr_[:200] = 0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; n = len(o)
    bear_at = np.flatnonzero(tr_ == -1); bull_at = np.flatnonzero(tr_ == 1)
    out = []; last = 0; pos_end = -1
    for j in range(200, nb - 1):
        s = first[j + 1]
        if last == 0:
            last = tr_[j]
        if pos_end >= s: continue                    # 新 K 线开盘时仍有持仓：只平不开
        t = tr_[j]
        if t != 0 and t == -last:
            d = int(t); last = t
            arr = bear_at if d > 0 else bull_at; k = np.searchsorted(arr, j + 1)
            cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
            cap = min(cap, s + MAXHOLD_MIN, n); p = P[j]
            m, px, why = sim(o, h, l, s, cap, d, o[s], o[s] - d * 30 * p, o[s] + d * 50 * p, 0.0, 0, False)
            out.append(rec(D, "mt5_16877_SimpleFX", c, "H1", s, m, d, o[s], px, why)); pos_end = m
    return out


def X1075(D, c):
    """TrendCapture（mt5 1075，H1）：收盘在 SAR 上方且 ADX<20 → 买，下方且 ADX<20 → 卖；上一笔赚就同向、亏就换向；止损 180、止盈 50、浮盈 5 点保本。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    s_ = psar(B["h"], B["l"], 0.02, 0.2); ax, _, _ = adx_ema(B, 14)
    buy = (cl > s_) & (ax < 20); sell = (cl < s_) & (ax < 20)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(cl); n = len(o)
    out = []; free_at = 0; adir = 0
    for j in range(30, nb - 1):
        s = first[j + 1]
        if s < free_at: continue
        d = 0
        if buy[j] and not sell[j] and adir != -1: d = 1
        elif sell[j] and not buy[j] and adir != 1: d = -1
        if d == 0: continue
        p = P[j]; e = o[s]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 180 * p, e + d * 50 * p, 5 * p, 3, False)
        out.append(rec(D, "mt5_1075_TrendCapture", c, "H1", s, m, d, e, px, why))
        g = d * (px - e)
        adir = d if g > 0 else -d
        free_at = m if why == 0 else m + 1
    return out


def X1106(D, c):
    """GO（mt5 1106，H1）：GO = 3×(EMA174(收) − EMA174(开))×量，>0 买、<0 卖，一直在市反手，无止损止盈。"""
    B = bars(D, H); go = ema(B["c"], 174) - ema(B["o"], 174)
    ent = np.where(go > 0, 1, np.where(go < 0, -1, 0)); ent[:174] = 0
    ex = np.where(go < 0, 1, np.where(go > 0, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_1106_GO", "H1")


def X17741(D, c):
    """EMA（mt5 17741，H1）：EMA5/EMA10(中价) 交叉后置 check；EMA 拉开 >2 点且价格离上一根高/低点有 3 点回撤 → 开仓；虚拟止盈 5、止损 20 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = (B["h"] + B["l"]) / 2
    e5, e10 = ema(md, 5), ema(md, 10); cl = B["c"]; Hp, Lp = lag(B["h"], 1), lag(B["l"], 1)
    cross = ((lag(e5, 1) > lag(e10, 1)) & (e5 < e10)) | ((lag(e5, 1) < lag(e10, 1)) & (e5 > e10))
    sellc = (e10 - e5 > 2 * P) & (cl >= Lp + 3 * P); buyc = (e5 - e10 > 2 * P) & (cl <= Hp - 3 * P)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(cl); n = len(o)
    out = []; free_at = 0; check = 0
    for j in range(20, nb - 1):
        s = first[j + 1]
        if s < free_at: continue                     # 持仓中：不检查交叉
        if cross[j]: check = 1
        if not check: continue
        d = -1 if sellc[j] else (1 if buyc[j] else 0)
        if d == 0: continue
        p = P[j]; e = o[s]; check = 0
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 20 * p, e + d * 5 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_17741_EMA", c, "H1", s, m, d, e, px, why))
        free_at = m if why == 0 else m + 1
    return out


def X19603(D, c):
    """DojiTrader（mt5 19603，H1）：前 2–3 根里有十字星（实体 ≤1 点）且最近一根收盘突破十字星高/低 → 顺势开仓，服务器 8–17 点；止损止盈各 50 点；持空遇买信号反手（卖信号反手分支是 bug，永不触发）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C, Hh, Ll = B["o"], B["c"], B["h"], B["l"]; nb = len(O)
    dj = np.abs(O - C) <= P
    d1, d2, d3 = dj, lag(dj, 1) > 0, lag(dj, 2) > 0
    dH = np.where(~d1 & d2, lag(Hh, 1), np.where(~d1 & ~d2 & d3, lag(Hh, 2), np.nan))
    dL = np.where(~d1 & d2, lag(Ll, 1), np.where(~d1 & ~d2 & d3, lag(Ll, 2), np.nan))
    hrk = srv_hour(np.r_[B["t"][1:], B["t"][-1] + H]); okh = (hrk >= 8) & (hrk < 17)
    ent = np.where(okh & (C > dH), 1, np.where(okh & (C < dL), -1, 0)); ent[:20] = 0
    ex = np.where(ent == 1, -1, 0)
    return run_book(D, B, ent, ex, stopsP(P, 50, 50, 0), 0, c, "mt5_19603_DojiTrader", "H1")


def X49448(D, c):
    """Simple Three Inside（mt5 49448，H1）：三内升/三内降形态 → 顺势开仓，空仓时每分钟都可进；止损止盈各 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C, Hh, Ll = B["o"], B["c"], B["h"], B["l"]
    O1, C1, O2, C2, H2, L2 = O, C, lag(O, 1), lag(C, 1), lag(Hh, 2), lag(Ll, 2); O3, C3 = lag(O, 2), lag(C, 2)
    bull = (O3 > C3) & (O2 < C2) & (O2 > L2) & (C2 < H2) & (O1 < C1) & (O1 > O2) & (O1 <= C2) & (C1 > H2)
    bear = (O3 < C3) & (O2 > C2) & (O2 < H2) & (C2 > L2) & (O1 > C1) & (O1 < O2) & (O1 >= C2) & (C1 < L2)
    ent = np.where(bull, 1, np.where(bear, -1, 0)); ent[:20] = 0
    return run_reent(D, B, ent, stopsP(P, 50, 50, 0), 0, c, "mt5_49448_ThreeInside", "H1")


def _ac_code(ac):
    a0, a1, a2, a3 = ac, lag(ac, 1), lag(ac, 2), lag(ac, 3)
    c1 = ((a1 > a2) & (a2 > a3) & (a0 < 0) & (a0 > a1)) | ((a0 > a1) & (a1 > a2) & (a0 > 0))
    c2 = ((a1 < a2) & (a2 < a3) & (a0 > 0) & (a0 < a1)) | ((a0 < a1) & (a1 < a2) & (a0 < 0))
    c3 = ((((a1 < a2) | (a2 < a3)) & (a0 < 0) & (a0 > a1)) | ((a0 > a1) & (a1 < a2) & (a0 > 0))) | \
         ((((a1 > a2) | (a2 > a3)) & (a0 > 0) & (a0 < a1)) | ((a0 < a1) & (a1 > a2) & (a0 < 0)))
    return np.where(c3, 0.0, np.where(c2, -1.0, np.where(c1, 1.0, np.nan)))


def X1162(D, c):
    """Smatf（mt5 1162，图表 H1）：M15/H1/H4 各 5 条 SMA(5,8,13,21,34) 上升个数 + M15/H4 的 AC 加 3 分，三个周期都 >4 → 买；全反 → 卖；反向信号平仓；止损止盈各 55 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; nb = len(B["t"])
    T = np.r_[B["t"][1:], B["t"][-1] + H]                                       # 第 j+1 根开盘时刻
    U = []; Dn = []
    for ms, useac in ((15 * MIN, True), (H, False), (4 * H, True)):
        Bx = bars(D, ms); cx = Bx["c"]; up = np.zeros(len(cx)); dn = np.zeros(len(cx))
        for n_ in (5, 8, 13, 21, 34):
            m = sma(cx, n_); up += (m > lag(m, 1)); dn += (m < lag(m, 1))
        ix = idx_closed(Bx, ms, T); okx = ix >= 40; ix = np.clip(ix, 0, None)
        u = up[ix]; d = dn[ix]
        if useac:
            _, ac = ao_ac(Bx); code = pd.Series(_ac_code(ac)[ix]).ffill().fillna(0).to_numpy()
            u = u + 3 * (code == 1); d = d + 3 * (code == -1)
        u[~okx] = 0; d[~okx] = 0; U.append(u); Dn.append(d)
    buy = (U[0] > 4) & (U[1] > 4) & (U[2] > 4); sell = (Dn[0] > 4) & (Dn[1] > 4) & (Dn[2] > 4)
    sig = np.where(sell, -1, np.where(buy, 1, 0)); sig[:40] = 0
    ex = np.where(sig < 0, 1, np.where(sig > 0, -1, 0))
    return run_book(D, B, sig, ex, stopsP(P, 55, 55, 0), 0, c, "mt5_1162_Smatf", "H1")


def X17239(D, c):
    """2MA_4Level（mt5 17239，H1）：SMMA50/SMMA130(中价) 交叉，或快线穿过 慢线 ±25/±50 点的平行线 → 开仓；空仓时随时可进；止盈 55、止损 260 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = (B["h"] + B["l"]) / 2
    f0, s0 = smma(md, 50), smma(md, 130); f1, s1 = lag(f0, 1), lag(s0, 1)
    sig = np.zeros(len(f0), int); done = np.zeros(len(f0), bool)
    for lv, dsg in ((0, 1), (50, 1), (25, 1), (-50, 1), (-25, 1), (0, -1), (50, -1), (25, -1), (-50, -1), (-25, -1)):
        off0 = s0 + lv * P; off1 = s1 + lv * P
        cnd = ((f1 <= off1) & (f0 > off0)) if dsg > 0 else ((f1 >= off1) & (f0 < off0))
        cnd = cnd & ~done; sig[cnd] = dsg; done |= cnd
    sig[:140] = 0
    return run_reent(D, B, sig, stopsP(P, 260, 55, 0), 0, c, "mt5_17239_2MA4Level", "H1")


def X60413(D, c, lo=20.0, hi=80.0):
    """EXSR（mt5 60413，H1）：倒数第二根收盘 K 线 RSI14<20、最低破布林(20,2)下轨、收阳 → 买（反之卖）；空仓时随时可进；止损 15、止盈 30 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    r = rsi(cl, 14); _, ub, lb = bands(cl, 20, 2.0)
    buy = (r < lo) & (r > 0) & (B["l"] < lb) & (cl > B["o"])
    sell = (r > hi) & (B["h"] > ub) & (cl < B["o"])
    s0 = np.where(buy, 1, np.where(sell, -1, 0))
    ent = np.r_[0, s0[:-1]]; ent[:30] = 0                                       # 源码用 shift 2（g_price_data[1]）
    return run_reent(D, B, ent, stopsP(P, 15, 30, 0), 0, c, "mt5_60413_EXSR", "H1")


def _fractal_up(h):
    """MT5 iFractals 上分形：中间那根 > 右边两根（较新），≥ 左边两根。第 i 根要等 i+2 收盘才确认。"""
    hn1, hn2 = np.r_[h[1:], np.nan], np.r_[h[2:], np.nan, np.nan]; ho1, ho2 = lag(h, 1), lag(h, 2)
    return (h > hn1) & (h > hn2) & (h >= ho1) & (h >= ho2)


def _chaos_inputs(O, Hh, Ll, C, P):
    """多头一侧（空头一侧传入取负的价格）。第 k 根开盘时用 j=k−1 收盘时的数值，都放在下标 j。"""
    md = (Hh + Ll) / 2
    lips = lag(smma(md, 5), 3); teeth = lag(smma(md, 8), 5); jaw = lag(smma(md, 13), 8)
    ao, ac = ao_ac(dict(h=Hh, l=Ll)); std = pd.Series(C).rolling(10).std(ddof=0).to_numpy(); m21 = smma(C, 21)
    sig1 = (ao > lag(ao, 1)) & (lag(ao, 1) > 0) & (lips > teeth) & (teeth > jaw)
    sig2 = (ao < lag(ao, 1)) & (lag(ao, 1) < 0) & (lips < teeth) & (teeth < jaw)
    fu = _fractal_up(Hh); nb = len(Hh)
    fidx = np.where(fu, np.arange(nb), -1).astype(float)
    fidx = pd.Series(np.where(fidx >= 0, fidx, np.nan)).ffill().to_numpy()
    last = lag(fidx, 2)                                                         # 第 j 根时最近已确认的分形（≤ j−2）
    fval = np.where(np.isfinite(last) & (np.arange(nb) - np.nan_to_num(last, nan=-99) <= 9),
                    Hh[np.nan_to_num(last, nan=0).astype(int)], np.nan)
    trl = (std > lag(std, 1)) & (ao > lag(ao, 1)) & (ac > lag(ac, 1))
    cls = lips > lag(O, 1)
    sig = np.where(sig1, 1, np.where(sig2, 2, 0))
    return sig, fval, lips, cls, trl, m21


@njit(cache=False)
def _chaos(o, h, l, first, sig, fval, lips, cls, trl, m21, P, tok, j0, fib):
    n = len(o); nb = len(first); N = nb + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    pend = False; pp = 0.0; psl = 0.0; ptp = 0.0
    pos = False; e = 0.0; sl = 0.0; tp = 0.0; s0 = 0
    for k in range(j0 + 1, nb):
        j = k - 1; a = first[k]; b = first[k + 1] if k + 1 < nb else n; p = P[j]
        if not np.isfinite(p) or not np.isfinite(lips[j]): continue
        # 移动止损（每笔都查，不受时段限制）：止损移到 SMMA21
        if pos and np.isfinite(m21[j]) and sl < m21[j] and abs(sl - m21[j]) > 1e-12 and trl[j] and m21[j] + p <= o[a]:
            sl = m21[j]
        closenow = False
        if tok[k]:
            if sig[j] == 1 and np.isfinite(fval[j]) and fval[j] > lips[j] and (not pend) and (not pos):
                tp_ = lips[j] + (fval[j] - lips[j]) * fib
                if tp_ - fval[j] > p and fval[j] - lips[j] > p and o[a] + p < fval[j]:
                    pend = True; pp = fval[j]; psl = lips[j]; ptp = tp_
            if sig[j] == 2: pend = False
            if cls[j] and pos: closenow = True
        if closenow:
            S[cnt] = s0; M[cnt] = a; E[cnt] = e; X[cnt] = o[a]; W[cnt] = 0; cnt += 1; pos = False
        for m in range(a, b):
            if pos:
                fm = m == s0
                if l[m] <= sl:
                    S[cnt] = s0; M[cnt] = m; E[cnt] = e; X[cnt] = sl if (o[m] > sl or fm) else o[m]; W[cnt] = 1; cnt += 1; pos = False
                elif (not fm) and h[m] >= tp:
                    S[cnt] = s0; M[cnt] = m; E[cnt] = e; X[cnt] = tp if o[m] < tp else o[m]; W[cnt] = 2; cnt += 1; pos = False
                continue
            if pend and h[m] >= pp:
                pend = False; pos = True; s0 = m; e = pp if o[m] < pp else o[m]; sl = psl; tp = ptp
                if l[m] <= sl:
                    S[cnt] = s0; M[cnt] = m; E[cnt] = e; X[cnt] = sl; W[cnt] = 1; cnt += 1; pos = False
        if pos and a - s0 > MAXHOLD_MIN:
            S[cnt] = s0; M[cnt] = a; E[cnt] = e; X[cnt] = o[a]; W[cnt] = 0; cnt += 1; pos = False
        if cnt >= N - 3: break
    return S[:cnt], M[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X19378(D, c):
    """JS-Chaos（mt5 19378，H1）：AO 上升且 >0、鳄鱼线多头排列 → 在最近上分形挂买入止损，止损=唇线、止盈=唇线+1.618×(分形−唇线)；移动止损到 SMMA21；唇线高于前一根开盘价平多。空头对称。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; nb = len(B["t"])
    tk = pd.to_datetime(np.r_[B["t"], B["t"][-1] + H][:nb] + SRV, unit="ms")
    hr, dow, mon, day = tk.hour.to_numpy(), tk.dayofweek.to_numpy() + 1, tk.month.to_numpy(), tk.day.to_numpy()
    tok = (hr >= 7) & (hr <= 18) & ~((dow == 1) & (hr < 3)) & ~((dow >= 5) & (hr > 18)) & ~((mon == 1) & (day < 10)) & ~((mon == 12) & (day > 20))
    o, h, l = D["o"], D["h"], D["l"]; out = []
    for d in (1, -1):
        if d > 0:
            sig, fv, lips, cls, trl, m21 = _chaos_inputs(B["o"], B["h"], B["l"], B["c"], P)
            S, M, E, X, W = _chaos(o, h, l, B["first"], sig, fv, lips, cls, trl, m21, P, tok, 60, 1.618)
        else:
            sig, fv, lips, cls, trl, m21 = _chaos_inputs(-B["o"], -B["l"], -B["h"], -B["c"], P)
            S, M, E, X, W = _chaos(-o, -l, -h, B["first"], sig, fv, lips, cls, trl, m21, P, tok, 60, 1.618)
            E, X = -E, -X
        out += [rec(D, "mt5_19378_JSChaos", c, "H1", int(S[i]), int(M[i]), d, E[i], X[i], int(W[i])) for i in range(len(S))]
    return sorted(out, key=lambda r: r["s"])


@njit(cache=False)
def _sim_barstep(o, h, l, isb, s, cap, d, e, sl, tp, trail, step):
    """止损止盈逐分钟；每根新 K 线开盘那一分钟（不含进场那一分钟）先按开盘价做移动止损：价格 − trail − step 高于止损就移到 价格 − trail。"""
    for m in range(s, cap):
        if isb[m] and m > s:
            if d > 0:
                if o[m] - trail - step > sl: sl = o[m] - trail
            else:
                if o[m] + trail + step < sl: sl = o[m] + trail
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X18219(D, c):
    """N Candles v2（mt5 18219，H1）：连续 3 根同色 → 顺势开一单（每个信号都开，多单并存）；止损止盈各 50 点；每根新 K 线开盘按 10 点（步长 4 点）移动止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]; nb = len(O)
    bull = O < C; bear = O > C
    b3 = lag(bull, 2) > 0; s3 = lag(bear, 2) > 0
    nb1 = ~(lag(O, 1) > lag(C, 1)) & ~(O > C); ns1 = ~(lag(O, 1) < lag(C, 1)) & ~(O < C)
    ent = np.where(b3 & nb1, 1, np.where(s3 & ns1, -1, 0)); ent[:20] = 0
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); first = B["first"]
    isb = np.zeros(n, np.bool_); isb[first] = True; out = []
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]; d = int(ent[j]); p = P[j]; e = o[s]
        if not np.isfinite(p): continue
        m, px, why = _sim_barstep(o, h, l, isb, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 50 * p, e + d * 50 * p, 10 * p, 4 * p)
        out.append(rec(D, "mt5_18219_NCandlesV2", c, "H1", s, m, d, e, px, why))
    return out


@njit(cache=False)
def _london(o, h, l, ts, day_first, day_t0, atr7, dprev, maxhold):
    n = len(o); nd = len(day_first); N = nd + 5
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64); E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    free_at = 0
    for di in range(nd):
        t0 = day_t0[di]; m = day_first[di]
        hi = -1e300; lo = 1e300
        while m < n and ts[m] < t0 + 7 * 3600000:
            if h[m] > hi: hi = h[m]
            if l[m] < lo: lo = l[m]
            m += 1
        if m >= n or ts[m] >= t0 + 11 * 3600000: continue
        ms = m
        if o[ms] > hi: hi = o[ms]
        if o[ms] < lo: lo = o[ms]
        at = atr7[di]; da = dprev[di]
        if not (np.isfinite(at) and np.isfinite(da)) or at <= 0 or da <= 0: continue
        rs = hi - lo
        if rs < 0.15 * da or rs > 0.70 * da: continue
        if free_at > ms: continue                                   # 前一天的仓还在：挂单马上被删
        eb = hi + 0.15 * at; es = lo - 0.15 * at; sd = 1.2 * at
        vb = eb > o[ms]; vs = es < o[ms]
        for mm in range(ms, n):
            if ts[mm] >= t0 + 11 * 3600000: break
            hb = vb and h[mm] >= eb; hs = vs and l[mm] <= es
            if hb and hs:
                if abs(eb - o[mm]) <= abs(o[mm] - es): hs = False
                else: hb = False
            if hb or hs:
                d = 1 if hb else -1
                lev = eb if hb else es
                e = (eb if o[mm] < eb else o[mm]) if hb else (es if o[mm] > es else o[mm])
                cap = mm + maxhold
                if cap > n: cap = n
                mx, px, why = sim(o, h, l, mm, cap, d, e, lev - d * sd, lev + d * 1.8 * sd, 0.0, 0, True)
                S[cnt] = mm; M[cnt] = mx; Dd[cnt] = d; E[cnt] = e; X[cnt] = px; W[cnt] = why; cnt += 1
                free_at = mx if why == 0 else mx + 1
                break
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X75586(D, c):
    """GoldLondonBreakout（mt5 75586，H1）：服务器 0–7 点区间（区间要在日 ATR 的 15%–70% 之间），7 点在区间外 0.15 ATR(H1) 挂买入止损/卖出止损（OCO，11 点撤），止损 1.2 ATR、止盈 1.8R。"""
    B = bars(D, H); Dd = bars(D, DAY, SRV); o, h, l = D["o"], D["h"], D["l"]
    atrh = atr(B, 14); datr = atr(Dd, 14); t0 = Dd["t"]
    ih = np.searchsorted(B["t"] + H, t0 + 7 * H, "right") - 1                  # 7 点前最后一根已收盘 H1
    atr7 = np.where(ih >= 0, atrh[np.clip(ih, 0, None)], np.nan)
    dprev = np.r_[np.nan, datr[:-1]]                                            # 上一个已收盘日的 ATR14
    S, M, Dr, E, X, W = _london(o, h, l, D["t"], Dd["first"], t0, atr7, dprev, MAXHOLD_MIN)
    return [rec(D, "mt5_75586_GoldLondonBreakout", c, "H1", int(S[i]), int(M[i]), int(Dr[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


def X18576(D, c):
    """Intersection 2 iMA（mt5 18576，H1）：EMA4/EMA18(收盘)，3 根前快>慢、刚收盘快<慢 → 「买」（照字面）；反之「卖」。有反向单时只平不开；同向可叠加；进场后 20 点移动止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; f, s_ = ema(B["c"], 4), ema(B["c"], 18)
    buy = (f < s_) & (lag(f, 2) > lag(s_, 2)); sell = (f > s_) & (lag(f, 2) < lag(s_, 2))
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(f); n = len(o)
    pos = []                                                                   # [s, d, e, m, px, why]
    for j in range(20, nb - 1):
        if not (buy[j] or sell[j]): continue
        a = first[j + 1]; d = 1 if buy[j] else -1
        opp = [p for p in pos if p[1] == -d and p[3] >= a and not p[6]]
        if opp:
            for p in opp:
                p[3], p[4], p[5], p[6] = a, o[a], 0, True
            continue
        pp = P[j]; e = o[a]
        m, px, why = simx(o, h, l, a, min(a + MAXHOLD_MIN, n), d, e, e - d * 20 * pp, 0.0, -1e18, 20 * pp, False)
        pos.append([a, d, e, m, px, why, False])
    return [rec(D, "mt5_18576_Intersection2iMA", c, "H1", int(p[0]), int(p[3]), int(p[1]), p[2], p[4], int(p[5])) for p in pos]


def X48139(D, c):
    """Indices Testing（mt5 48139）：每天服务器 01:30 买入，23:30 平仓，无止损止盈。"""
    o = D["o"]; n = len(o); tt = D["t"] + SRV; day = tt // DAY; tod = (tt % DAY) // MIN
    ent = np.flatnonzero((tod >= 90) & (tod < 95)); out = []
    if len(ent) == 0: return out
    ent = ent[np.r_[True, day[ent][1:] != day[ent][:-1]]]
    cl = np.flatnonzero(tod >= 1410)
    for s in ent:
        k = np.searchsorted(cl, s)
        if k >= len(cl): break
        m = int(cl[k])
        if day[m] != day[s]: m = min(m, s + 22 * 60)
        out.append(rec(D, "mt5_48139_IndicesTesting", c, "D1", int(s), m, 1, o[s], o[m], 0))
    return out


FUNCS = [X7591, X8484, X8926, X1053, X16877, X1075, X1106, X17741, X19603, X49448, X1162, X17239,
         X60413, X19378, X18219, X75586, X18576, X48139]
