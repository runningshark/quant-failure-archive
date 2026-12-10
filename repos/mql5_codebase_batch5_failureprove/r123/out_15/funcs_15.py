# -*- coding: utf-8 -*-
"""第一百二十三轮 第 15 批：list_15.json 里能翻成规则的 EA。规则见 rules_15.md，全部 25 个的去留见 triage_15.json。"""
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
def rsum(x, n): return pd.Series(x).rolling(n).sum().to_numpy()
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24


def stoch_main(hi, lo, c, k, sl):
    """Stochastic 主线（MT4/MT5 口径：slowing 为分子分母各自求和）。"""
    hh, ll = rmax(hi, k), rmin(lo, k)
    num, den = rsum(c - ll, sl), rsum(hh - ll, sl)
    return 100 * num / np.where(den == 0, np.nan, den)


def wpr(B, n):
    hh, ll = rmax(B["h"], n), rmin(B["l"], n)
    return -100 * (hh - B["c"]) / np.where(hh - ll == 0, np.nan, hh - ll)


def cci_x(x, n):
    """CCI 用单一价格序列（MT5 iCCI PRICE_CLOSE 口径）。"""
    m = sma(x, n)
    md = pd.Series(x).rolling(n).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True).to_numpy()
    return (x - m) / (0.015 * np.where(md == 0, np.nan, md))


def bb_at_open(c, o, n, k):
    """第 j+1 根开盘第一笔时的布林带（当前根收盘价 = 开盘价）。返回放在 j+1 位置的 (中轨, 标准差)。"""
    s1 = sh(rsum(c, n - 1)) + o
    s2 = sh(rsum(c ** 2, n - 1)) + o ** 2
    mu = s1 / n; sd = np.sqrt(np.maximum(s2 / n - mu ** 2, 0))
    return mu, sd


def baropen_mask(D, B):
    iso = np.zeros(len(D["o"]), np.bool_); iso[B["first"]] = True; return iso


@njit(cache=False)
def simg(o, h, l, s, cap, d, e, sl, tp, trig, dist, step, iso, bar_only, first_sl_only):
    """通用 1 分钟逐笔。移动止损：浮盈 > trig 时新止损 = 价 − d·dist，比旧止损有利超过 step 才挪。
    bar_only=True：只在每根 K 线开盘那一分钟用开盘价挪（源码只在新 K 线第一笔管理持仓）；否则每分钟用最高/最低价挪。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if bar_only and trig > 0 and iso[m] and m > s:
            px = o[m]
            if d * (px - e) > trig:
                nsl = px - d * dist
                if d > 0:
                    if nsl - sl > step: sl = nsl
                else:
                    if sl <= 0 or sl - nsl > step: sl = nsl
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if (not bar_only) and trig > 0 and h[m] - e > trig:
                nsl = h[m] - dist
                if nsl - sl > step: sl = nsl
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if (not bar_only) and trig > 0 and e - l[m] > trig:
                nsl = l[m] + dist
                if sl <= 0 or sl - nsl > step: sl = nsl
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_book_g(D, B, ent, ex, stops, bar_only, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, reent_same=True):
    """同 eng.run_book，出场用 simg。stops(j,d,e) -> (sl, tp, trig, dist, step)，价格单位；返回非有限值就不开。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); out = []; free_at = 0
    iso = baropen_mask(D, B)
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + maxhold, len(o))
        sl, tp, tg, ds, st = stops(j, d, o[s])
        if not all(np.isfinite(v) for v in (sl, tp, tg, ds, st)): continue
        m, px, why = simg(o, h, l, s, cap, d, o[s], sl, tp, tg, ds, st, iso, bar_only, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        free_at = m if (why == 0 and reent_same) else m + 1
    return out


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


def reenter_loop(D, B, condbar, simfun, reverse_on_opp, coin, ea, tf, maxhold=MAXHOLD_MIN):
    """「空仓时只要信号还在就马上开」的单仓循环。condbar[k]：第 k 根开盘时（用第 k−1 根收盘值）的方向。
    每根开盘空仓且有信号就开；止损后若本根信号仍在，下一分钟立刻重开；reverse_on_opp=True 时
    反向信号那根开盘平仓并同一分钟反手。simfun(s, cap, d, e, kbar) -> (m, px, why)。"""
    o = D["o"]; first = B["first"]; nb = len(first); n = len(o); out = []
    nz = np.flatnonzero(condbar != 0); up = np.flatnonzero(condbar == 1); dn = np.flatnonzero(condbar == -1)
    k = 0
    pend = None                                    # (分钟, 方向, 所在根)
    while True:
        if pend is None:
            i = np.searchsorted(nz, k)
            if i >= len(nz): break
            k = nz[i]
            if k >= nb: break
            pend = (first[k], int(condbar[k]), k)
        s, d, kb = pend; pend = None
        if s >= n - 1: break
        cap = n
        if reverse_on_opp:
            arr = dn if d > 0 else up; i = np.searchsorted(arr, kb + 1)
            if i < len(arr): cap = first[arr[i]]
        cap = min(cap, s + maxhold, n)
        m, px, why = simfun(s, cap, d, o[s], kb)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        kk = np.searchsorted(first, m, side="right") - 1              # 出场所在根
        if why == 0 and reverse_on_opp and m == cap and kk < nb and first[kk] == m and condbar[kk] == -d:
            pend = (m, -d, kk); continue                              # 反手
        if why == 0:
            k = kk + 1 if first[kk] != m else kk + 1
            # 强平（30 天）后从下一根开始找
            continue
        if m + 1 < (first[kk + 1] if kk + 1 < nb else n) and condbar[kk] != 0:
            pend = (m + 1, int(condbar[kk]), kk); continue           # 本根信号仍在，下一分钟重开
        k = kk + 1
    return out


# ---------------- 各 EA ----------------
def X63916(D, c):
    """ExpWPRBB（MT5，H1）：WPR(32) 从 −80 以下拐头向上 且 开盘价 < 布林(58,2) 中轨与下轨的中点 → 买；反之卖。
    止损 = 2.6×布林半宽，止盈 = 1.3×ATR64。多空各自可加仓，但只在价格比最近一张同向单更有利时才加。"""
    B = bars(D, H); o_, cl = B["o"], B["c"]; n = len(cl)
    w = wpr(B, 32)
    sw = np.where((w > sh(w)) & (sh(w) <= -80), 1, np.where((w < sh(w)) & (sh(w) >= -20), -1, 0))
    mu, sd = bb_at_open(cl, o_, 58, 2.0)                      # 第 k 根开盘时的布林
    sb_k = np.where(o_ < mu - sd, 1, np.where(o_ > mu + sd, -1, 0))   # (上轨+中轨)/2 = 中轨 + 1σ
    trr = tr(B); a64_k = (sh(rsum(trr, 63)) + np.abs(o_ - sh(cl))) / 64   # 第 k 根开盘第一笔的 ATR64
    sb = np.r_[sb_k[1:], 0]; sdj = np.r_[sd[1:], np.nan]; aj = np.r_[a64_k[1:], np.nan]
    sig = np.where((sw == sb) & (sw != 0), sw, 0); sig[:70] = 0
    oo, hh, ll = D["o"], D["h"], D["l"]; first = B["first"]; out = []
    for d in (1, -1):
        book = []                                               # (进场价, 出场分钟)
        for j in np.flatnonzero(sig == d):
            if j + 1 >= n: break
            s = first[j + 1]; e = oo[s]
            if not (np.isfinite(sdj[j]) and np.isfinite(aj[j])): continue
            live = [b for b in book if b[1] >= s]
            if live:
                last = live[-1][0]
                if d > 0 and not (last > e): continue
                if d < 0 and not (last < e): continue
            sl = e - d * 2.6 * 2.0 * sdj[j]; tp = e + d * 1.3 * aj[j]
            m, px, why = sim(oo, hh, ll, s, min(s + MAXHOLD_MIN, len(oo)), d, e, sl, tp, 0.0, 0, False)
            out.append(rec(D, "mt5_63916_ExpWPRBB", c, "H1", s, m, d, e, px, why)); book.append((e, m))
    return out


def X16967(D, c, k1=2.0, k2=3.5):
    """Expert MACD EURUSD 1 Hour（MT5，H1）：MACD(5,15,3) 主线先跌后涨的 V 形、从 −2 点以下翻到 +2 点以上、信号线先降后升 → 买；
    镜像（终点 < −3.5 点）→ 卖。主线拐头平仓；移动止损 25 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; m, s = macd(B["c"], 5, 15, 3)
    m1, m2, m3, m4 = m, sh(m), sh(m, 2), sh(m, 3); s5, s6, s7, s8 = s, sh(s), sh(s, 2), sh(s, 3)
    buy = (s8 > s7) & (s7 > s6) & (s6 < s5) & (m4 > m3) & (m3 < m2) & (m2 < m1) & (m2 < -k1 * P) & (m4 < 0) & (m1 > k1 * P)
    sell = (s8 < s7) & (s7 < s6) & (s6 > s5) & (m4 < m3) & (m3 > m2) & (m2 > m1) & (m2 > k1 * P) & (m4 > 0) & (m1 < -k2 * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0
    ex = np.where(m1 < m2, 1, np.where(m1 > m2, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 0, 25), 1, c, "mt5_16967_ExpertMACD_H1", "H1")


def X1048(D, c):
    """MA2CCI（MT5，H1）：SMA4 上穿 SMA8 且 CCI(4,收盘) 同一根上穿 0 → 买（反之卖）；止损 = ATR4；均线反向交叉平仓。"""
    B = bars(D, H); cl = B["c"]; f, s = sma(cl, 4), sma(cl, 8); cc = cci_x(cl, 4); a4 = atr(B, 4)
    xu = (f > s) & (sh(f) <= sh(s)); xd = (f < s) & (sh(f) >= sh(s))
    cu = (cc > 0) & (sh(cc) <= 0); cd = (cc < 0) & (sh(cc) >= 0)
    ent = np.where(xu & cu, 1, np.where(xd & cd, -1, 0)); ent[:12] = 0
    ex = np.where(xd, 1, np.where(xu, -1, 0))
    def st(j, d, e): return e - d * a4[j], 0.0, 0.0
    return run_book(D, B, ent, ex, st, 0, c, "mt5_1048_MA2CCI", "H1")


def X8164(D, c):
    """gpfTCPivotLimit（MT4，H1，TgtProfit=1）：前一服务器日的经典轴点。上一根冲过 R1（开在 R1 下）、刚收盘那根收回 R1 下 → 卖，
    止损 R2、止盈 S1；S1 对称买，止损 S2、止盈 R1。移动止损 30 点，只在每根 H1 开盘时挪。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Bd = bars(D, DAY, SRV)
    o_, h_, l_, c_ = B["o"], B["h"], B["l"], B["c"]; n = len(c_)
    pp = (Bd["h"] + Bd["l"] + Bd["c"]) / 3; r1 = 2 * pp - Bd["l"]; s1 = 2 * pp - Bd["h"]
    r2 = pp + (r1 - s1); s2 = pp - (r1 - s1); r3 = Bd["h"] + 2 * (pp - Bd["l"]); s3 = Bd["l"] - 2 * (Bd["h"] - pp)
    T = np.r_[B["t"][1:], B["t"][-1] + H]                        # 第 j+1 根开盘时刻
    kd = np.searchsorted(Bd["t"], T, side="right") - 1
    src = np.where(srv_hour(T) >= 1, kd - 1, kd - 2); ok = src >= 0; src = np.clip(src, 0, None)
    R1, R2, R3, S1, S2, S3 = r1[src], r2[src], r3[src], s1[src], s2[src], s3[src]
    sell = ok & ((sh(h_) > R1) | (sh(c_) >= R1)) & (sh(o_) < R1) & (c_ <= R1)
    buy = ok & ((sh(l_) < S1) | (sh(c_) <= S1)) & (sh(o_) > S1) & (c_ >= S1)
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[:30] = 0
    def st(j, d, e):
        p = P[j]
        if d < 0:
            if S1[j] < e < R2[j]: return R2[j], S1[j], 30 * p, 30 * p, 0.0
            if S3[j] < e < R2[j]: return R2[j], S3[j], 30 * p, 30 * p, 0.0     # 错误 130 后的重发
            return np.nan, 0.0, 0.0, 0.0, 0.0
        if S2[j] < e < R1[j]: return S2[j], R1[j], 30 * p, 30 * p, 0.0
        if S2[j] < e < R3[j]: return S2[j], R3[j], 30 * p, 30 * p, 0.0
        return np.nan, 0.0, 0.0, 0.0, 0.0
    return run_book_g(D, B, ent, np.zeros(n, int), st, True, c, "mt4_8164_gpfTCPivotLimit", "H1")


def X1079(D, c):
    """up3x1_Krohabor_D（MT5，H1）：SMA24/60/120 都右移 6 根；快线上穿中线、且快线和中线（本根和上根）都在慢线（本根和上根）之上 → 买；
    镜像卖。止损 110、止盈 5、移动止损 10（5 位点数 ÷10）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    f = sma(cl, 24); m = sma(cl, 60); s = sma(cl, 120)
    f0, f1, m0, m1, s0, s1 = sh(f, 5), sh(f, 6), sh(m, 5), sh(m, 6), sh(s, 5), sh(s, 6)
    buy = (f0 > m0) & (f1 < m1) & (f0 > s0) & (f0 > s1) & (f1 > s0) & (f1 > s1) & (m0 > s0) & (m0 > s1) & (m1 > s0) & (m1 > s1)
    sell = (f0 < m0) & (f1 > m1) & (f0 < s0) & (f0 < s1) & (f1 < s0) & (f1 < s1) & (m0 < s0) & (m0 < s1) & (m1 < s0) & (m1 < s1)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ent[:130] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 110, 5, 10), 1, c, "mt5_1079_up3x1_Krohabor_D", "H1")


@njit(cache=False)
def _ff(o, h, l, first, upf, dnf, maxhold):
    n = len(o); nb = len(first); N = 2 * nb + 10
    Sa = np.empty(N, np.int64); Ma = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    Ea = np.empty(N); Xa = np.empty(N); Wa = np.empty(N, np.int64); cnt = 0
    nan = np.nan
    cfu = nan; cfd = nan; Uy = nan; Um = nan; Dy = nan; Dm = nan
    bpos = False; be = 0.0; bsl = 0.0; bs0 = 0
    spos = False; se = 0.0; ssl = 0.0; ss0 = 0
    for k in range(6, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        bpend = False; spend = False; bL = 0.0; bS = 0.0; sL = 0.0; sS = 0.0   # 上一根的挂单已过期
        fu = upf[k]; fd = dnf[k]
        if not np.isnan(fu) and (np.isnan(cfu) or fu != cfu):
            cfu = fu; Um = Uy; Uy = cfu
        if not np.isnan(fd) and (np.isnan(cfd) or fd != cfd):
            cfd = fd; Dm = Dy; Dy = cfd
        if (not bpos) and (not np.isnan(cfu)) and (not np.isnan(Uy)) and (not np.isnan(Um)) and Uy > Um:
            if o[a] < cfu and (not np.isnan(cfd)) and cfd < cfu:
                bpend = True; bL = cfu; bS = cfd
        elif (not spos) and (not np.isnan(cfd)) and (not np.isnan(Dy)) and (not np.isnan(Dm)) and Dy < Dm:
            if o[a] > cfd and (not np.isnan(cfu)) and cfu > cfd:
                spend = True; sL = cfd; sS = cfu
        else:
            if bpos and (not np.isnan(Dy)) and Dy > bsl and Dy < o[a]: bsl = Dy
            if spos and (not np.isnan(Uy)) and Uy < ssl and Uy > o[a]: ssl = Uy
        for m in range(a, b):
            # 多头
            if bpend:
                if h[m] >= bL:
                    be = bL if o[m] < bL else o[m]; bsl = bS; bs0 = m; bpos = True; bpend = False
                    if l[m] <= bsl:
                        Sa[cnt] = bs0; Ma[cnt] = m; Dd[cnt] = 1; Ea[cnt] = be; Xa[cnt] = bsl; Wa[cnt] = 1; cnt += 1; bpos = False
            elif bpos:
                if l[m] <= bsl:
                    Sa[cnt] = bs0; Ma[cnt] = m; Dd[cnt] = 1; Ea[cnt] = be; Xa[cnt] = bsl if o[m] > bsl else o[m]; Wa[cnt] = 1; cnt += 1; bpos = False
                elif m - bs0 >= maxhold:
                    Sa[cnt] = bs0; Ma[cnt] = m; Dd[cnt] = 1; Ea[cnt] = be; Xa[cnt] = o[m]; Wa[cnt] = 0; cnt += 1; bpos = False
            # 空头
            if spend:
                if l[m] <= sL:
                    se = sL if o[m] > sL else o[m]; ssl = sS; ss0 = m; spos = True; spend = False
                    if h[m] >= ssl:
                        Sa[cnt] = ss0; Ma[cnt] = m; Dd[cnt] = -1; Ea[cnt] = se; Xa[cnt] = ssl; Wa[cnt] = 1; cnt += 1; spos = False
            elif spos:
                if h[m] >= ssl:
                    Sa[cnt] = ss0; Ma[cnt] = m; Dd[cnt] = -1; Ea[cnt] = se; Xa[cnt] = ssl if o[m] < ssl else o[m]; Wa[cnt] = 1; cnt += 1; spos = False
                elif m - ss0 >= maxhold:
                    Sa[cnt] = ss0; Ma[cnt] = m; Dd[cnt] = -1; Ea[cnt] = se; Xa[cnt] = o[m]; Wa[cnt] = 0; cnt += 1; spos = False
    if bpos:
        Sa[cnt] = bs0; Ma[cnt] = n - 1; Dd[cnt] = 1; Ea[cnt] = be; Xa[cnt] = o[n - 1]; Wa[cnt] = 0; cnt += 1
    if spos:
        Sa[cnt] = ss0; Ma[cnt] = n - 1; Dd[cnt] = -1; Ea[cnt] = se; Xa[cnt] = o[n - 1]; Wa[cnt] = 0; cnt += 1
    return Sa[:cnt], Ma[:cnt], Dd[:cnt], Ea[:cnt], Xa[:cnt], Wa[:cnt]


def X20127(D, c):
    """Fractured Fractals（MT5，H1）：最新上分形高于前一个上分形 → 在最新上分形挂买入止损（止损 = 最新下分形，有效 1 根）；
    下分形对称挂卖出止损。持仓后每根开盘把止损挪到最新的同侧分形（只朝有利方向）。多空可同时持有。"""
    B = bars(D, H); hh, ll = B["h"], B["l"]
    h1, h2, hm1, hm2 = np.r_[hh[1:], np.nan], np.r_[hh[2:], np.nan, np.nan], sh(hh), sh(hh, 2)
    l1, l2, lm1, lm2 = np.r_[ll[1:], np.nan], np.r_[ll[2:], np.nan, np.nan], sh(ll), sh(ll, 2)
    upfr = np.where((hh > h1) & (hh > h2) & (hh >= hm1) & (hh >= hm2), hh, np.nan)
    dnfr = np.where((ll < l1) & (ll < l2) & (ll <= lm1) & (ll <= lm2), ll, np.nan)
    upf = sh(upfr, 3); dnf = sh(dnfr, 3)                       # 第 k 根开盘时读第 k−3 根的分形（右边两根已收盘）
    S, M, Dd, E, X, W = _ff(D["o"], D["h"], D["l"], B["first"], upf, dnf, MAXHOLD_MIN)
    return [rec(D, "mt5_20127_FracturedFractals", c, "H1", int(s), int(m), int(d), e, px, int(w)) for s, m, d, e, px, w in zip(S, M, Dd, E, X, W)]


def X22274(D, c):
    """OHLC Stochastic（MT5，H12）：Stoch(5,3,3) 主线 > 信号且其一 < 30 → 买；主线 < 信号且其一 > 70 → 卖；反向信号平仓反手。
    无止损止盈，移动止损 5 点（浮盈 > 7 点开始，步长 2）；空仓时信号仍在就立刻重开。"""
    B = bars(D, 12 * H, SRV); Bh = bars(D, H); P1 = atr(Bh, 14) / PTS["H1"]
    sm = stoch_main(B["h"], B["l"], B["c"], 5, 3); sg = sma(sm, 3)
    cb = (sm > sg) & ((sm < 30) | (sg < 30)); cs = (sm < sg) & ((sm > 70) | (sg > 70))
    cond = np.where(cb, 1, np.where(cs, -1, 0)); condbar = np.r_[0, cond[:-1]]; condbar[:3] = 0
    jh = np.searchsorted(Bh["t"], B["t"], side="right") - 2
    pk = np.where(jh >= 0, P1[np.clip(jh, 0, None)], np.nan)
    condbar[~np.isfinite(pk)] = 0
    o, h, l = D["o"], D["h"], D["l"]; iso = baropen_mask(D, B)
    def sf(s, cap, d, e, kb):
        p = pk[kb]
        return simg(o, h, l, s, cap, d, e, 0.0, 0.0, 7 * p, 5 * p, 2 * p, iso, False, False)
    return reenter_loop(D, B, condbar, sf, True, c, "mt5_22274_OHLC_Stochastic", "H12")


def X23090(D, c):
    """Open Close（MT5，H1）：上一根开盘高于前一根开盘、收盘低于前一根收盘 → 买；反之卖。
    多单在 开盘、收盘都低于前一根时平，空单在都高于前一根时平；平仓那根不再开。"""
    B = bars(D, H); O, C = B["o"], B["c"]
    buy = (O > sh(O)) & (C < sh(C)); sell = (O < sh(O)) & (C > sh(C))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:3] = 0
    ex = np.where((O < sh(O)) & (C < sh(C)), 1, np.where((O > sh(O)) & (C > sh(C)), -1, 0))
    return run_book2(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_23090_OpenClose", "H1", reent_same=False)


def X16995(D, c):
    """The MasterMind（MT5，H1）：Stoch(100,3,3, SMMA, 收盘/收盘) 信号线 < 3 且 WPR(100) < −99.9 → 买；信号线 > 97 且 WPR > −0.1 → 卖；
    反向信号平仓。止损 15、止盈 45（移动止损因步长 bug 在止盈前永远轮不到）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; cl = B["c"]
    sm = stoch_main(cl, cl, cl, 100, 3); sg = smma(sm, 3); w = wpr(B, 100)
    buy = (sg < 3) & (w < -99.9); sell = (sg > 97) & (w > -0.1)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:110] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 15, 45, 0), 0, c, "mt5_16995_MasterMind", "H1")


def X19070(D, c):
    """Pending orders by time（MT5，H1）：服务器 9 点那根开盘在价格 ±20 点挂买入止损/卖出止损（止损 20），
    服务器 2 点那根开盘删单并平掉所有持仓；止盈 500 点。两边可同时成交。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    hr = srv_hour(B["t"]); k9 = np.flatnonzero(hr == 9); k2 = np.flatnonzero(hr == 2); out = []
    for k in k9:
        if k < 20 or not np.isfinite(P[k - 1]): continue
        i = np.searchsorted(k2, k + 1)
        if i >= len(k2): break
        a = first[k]; end = first[k2[i]]; p = P[k - 1]
        for d in (1, -1):
            L = o[a] + d * 20 * p
            seg = np.flatnonzero(h[a:end] >= L) if d > 0 else np.flatnonzero(l[a:end] <= L)
            if not len(seg): continue
            m0 = a + seg[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
            m, px, why = sim(o, h, l, m0, min(end, m0 + MAXHOLD_MIN), d, e, L - d * 20 * p, e + d * 500 * p, 0.0, 0, True)
            out.append(rec(D, "mt5_19070_PendingOrdersByTime", c, "H1", m0, m, d, e, px, why))
    return out


def X20353(D, c):
    """Bollinger Bands N positions v2（MT5，H1）：新 K 线开盘价 > 布林(20,2) 上轨 → 平空、开多；< 下轨 → 平多、开空（顺势突破）。
    最多同时 2 单（含反向单，先数后平）。止损 30、止盈 60、移动止损 5（步长 1，只在每根开盘挪）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o_, cl = B["o"], B["c"]; nb = len(cl)
    mu, sd = bb_at_open(cl, o_, 20, 2.0)
    sgk = np.where(o_ > mu + 2 * sd, 1, np.where(o_ < mu - 2 * sd, -1, 0)); sgk[:25] = 0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; iso = baropen_mask(D, B)
    book = []                                                   # dict: d, s, e, m, px, why
    for k in np.flatnonzero(sgk != 0):
        p = P[k - 1]
        if not np.isfinite(p): continue
        a = first[k]; d = int(sgk[k])
        live = [t for t in book if t["m"] >= a and t["s"] < a]
        if len(live) >= 2: continue
        for t in live:
            if t["d"] == -d: t["m"], t["px"], t["why"] = a, o[a], 0
        e = o[a]
        m, px, why = simg(o, h, l, a, min(a + MAXHOLD_MIN, len(o)), d, e, e - d * 30 * p, e + d * 60 * p, 6 * p, 5 * p, 1 * p, iso, True, False)
        book.append(dict(d=d, s=a, e=e, m=m, px=px, why=why))
    return [rec(D, "mt5_20353_BB_N_positions", c, "H1", t["s"], t["m"], t["d"], t["e"], t["px"], t["why"]) for t in book]


@njit(cache=False)
def _grp(x, k, arr, cur, lowmode):
    v = np.inf if lowmode else -np.inf
    for i in range(x, x + 3):
        if k - i < 0: break
        u = cur if i == 0 else arr[k - i]
        if lowmode:
            if u < v: v = u
        else:
            if u > v: v = u
    return v


@njit(cache=False)
def _mm(k, arr, cur, lowmode):
    """MaximumMinimum：从当前根起每 3 根一组往回找，下一组更低（更高）就继续，否则返回本组极值。"""
    x = 0
    while True:
        a1 = _grp(x, k, arr, cur, lowmode)
        if k - (x + 5) < 0: return a1
        a2 = _grp(x + 3, k, arr, cur, lowmode)
        if (lowmode and a1 > a2) or ((not lowmode) and a1 < a2): x += 3
        else: return a1


@njit(cache=False)
def _fibo(o, h, l, first, hb, lb, sarS, sarF, P, maxhold):
    n = len(o); nb = len(first); N = 4 * nb + 10
    Sa = np.empty(N, np.int64); Ma = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    Ea = np.empty(N); Xa = np.empty(N); Wa = np.empty(N, np.int64); cnt = 0
    # 每边状态：挂单(价, 止损, 止盈, 过期分钟)、持仓(进场, 止损, 止盈, 开始分钟, 点值)
    pend = np.zeros(2, np.bool_); pL = np.zeros(2); pS = np.zeros(2); pT = np.zeros(2); pX = np.zeros(2, np.int64)
    pos = np.zeros(2, np.bool_); pe = np.zeros(2); psl = np.zeros(2); ptp = np.zeros(2); p0 = np.zeros(2, np.int64); pp = np.zeros(2)
    for k in range(30, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n
        ss = sarS[k - 1]; sf = sarF[k - 1]; p = P[k - 1]
        ok = np.isfinite(ss) and np.isfinite(sf) and np.isfinite(p)
        lorun = np.inf; hirun = -np.inf
        for m in range(a, b):
            price = o[m]
            for q in range(2):
                if pend[q] and m >= pX[q]: pend[q] = False
            if ok:
                if ss < sf and sf < price and (not pend[0]) and (not pos[0]):
                    mn = _mm(k, lb, min(lorun, price), True); mx = hb[k - 1]
                    op = mn + 0.5 * (mx - mn); sl = mn - 30 * p; tp = mn + 1.61 * (mx - mn)
                    if not (price - op < 0.5 * p or price - sl < 0.5 * p or tp - price < 0.5 * p):
                        pend[0] = True; pL[0] = op; pS[0] = sl; pT[0] = tp; pX[0] = m + 3; pp[0] = p
                if ss > sf and sf > price and (not pend[1]) and (not pos[1]):
                    mx = _mm(k, hb, max(hirun, price), False); mn = lb[k - 1]
                    op = mx - 0.5 * (mx - mn); sl = mx + 30 * p; tp = mx - 1.61 * (mx - mn)
                    if not (op - price < 0.5 * p or sl - price < 0.5 * p or price - tp < 0.5 * p):
                        pend[1] = True; pL[1] = op; pS[1] = sl; pT[1] = tp; pX[1] = m + 3; pp[1] = p
            for q in range(2):
                d = 1 if q == 0 else -1
                if pend[q]:
                    hit = (l[m] <= pL[q]) if d > 0 else (h[m] >= pL[q])
                    if hit:
                        e = (pL[q] if o[m] > pL[q] else o[m]) if d > 0 else (pL[q] if o[m] < pL[q] else o[m])
                        pend[q] = False; pos[q] = True; pe[q] = e; psl[q] = pS[q]; ptp[q] = pT[q]; p0[q] = m
                        if (d > 0 and l[m] <= psl[q]) or (d < 0 and h[m] >= psl[q]):
                            Sa[cnt] = m; Ma[cnt] = m; Dd[cnt] = d; Ea[cnt] = e; Xa[cnt] = psl[q]; Wa[cnt] = 1; cnt += 1; pos[q] = False
                elif pos[q]:
                    e = pe[q]; sl = psl[q]; tp = ptp[q]; px = 0.0; why = -1; tq = pp[q]
                    if d > 0:
                        if l[m] <= sl: px = sl if o[m] > sl else o[m]; why = 1
                        elif h[m] >= tp: px = tp if o[m] < tp else o[m]; why = 2
                    else:
                        if h[m] >= sl: px = sl if o[m] < sl else o[m]; why = 1
                        elif l[m] <= tp: px = tp if o[m] > tp else o[m]; why = 2
                    if why < 0 and m - p0[q] >= maxhold: px = o[m]; why = 0
                    if why >= 0:
                        Sa[cnt] = p0[q]; Ma[cnt] = m; Dd[cnt] = d; Ea[cnt] = e; Xa[cnt] = px; Wa[cnt] = why; cnt += 1; pos[q] = False
                    else:
                        if d > 0:
                            nsl = h[m] - 10 * tq
                            if h[m] - e >= 10 * tq and nsl > sl and nsl - sl >= 5 * tq: psl[q] = nsl
                        else:
                            nsl = l[m] + 10 * tq
                            if e - l[m] >= 10 * tq and sl > nsl and sl - nsl > 5 * tq: psl[q] = nsl
            if l[m] < lorun: lorun = l[m]
            if h[m] > hirun: hirun = h[m]
    for q in range(2):
        if pos[q]:
            Sa[cnt] = p0[q]; Ma[cnt] = n - 1; Dd[cnt] = 1 if q == 0 else -1; Ea[cnt] = pe[q]; Xa[cnt] = o[n - 1]; Wa[cnt] = 0; cnt += 1
    return Sa[:cnt], Ma[:cnt], Dd[:cnt], Ea[:cnt], Xa[:cnt], Wa[:cnt]


def X16851(D, c):
    """Fibo iSAR（MT5，H1）：慢 SAR(0.01,0.1) < 快 SAR(0.02,0.2) < 价格 → 在 [摆动低点, 上一根最高] 的 50% 回撤挂买入限价，
    止损 = 低点 − 30 点，止盈 = 161.8% 扩展（源码 1.61）；挂单 3 分钟过期后按新价位重挂。卖出对称。移动止损 10 点、步长 5。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    sS = psar(B["h"], B["l"], 0.01, 0.1); sF = psar(B["h"], B["l"], 0.02, 0.2)
    S, M, Dd, E, X, W = _fibo(D["o"], D["h"], D["l"], B["first"], B["h"], B["l"], sS, sF, P, MAXHOLD_MIN)
    return [rec(D, "mt5_16851_Fibo_iSAR", c, "H1", int(s), int(m), int(d), e, px, int(w), fin=MAKER, tp_maker=True)
            for s, m, d, e, px, w in zip(S, M, Dd, E, X, W)]


def X70465(D, c):
    """VR Rsi Robot（MT5，H1+D1）：H1 RSI(12) 和 D1 RSI(18)（都用已收盘的两根）同时 ≥20 且上升 → 买（先平空）；
    同时 ≤80 且下降 → 卖（先平多）。一直在市，无止损止盈。"""
    B = bars(D, H); Bd = bars(D, DAY, SRV); r = rsi(B["c"], 12); rd = rsi(Bd["c"], 18)
    T = np.r_[B["t"][1:], B["t"][-1] + H]
    kd = np.searchsorted(Bd["t"], T, side="right") - 1; ok = kd >= 2; kk = np.clip(kd, 2, None)
    d1, d2 = rd[kk - 1], rd[kk - 2]
    up = ok & (r >= 20) & (r > sh(r)) & (d1 >= 20) & (d1 > d2)
    dn = ok & (r <= 80) & (r < sh(r)) & (d1 <= 80) & (d1 < d2)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:30] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_70465_VR_Rsi_Robot", "H1")


@njit(cache=False)
def _sim17849(o, h, l, s, cap, d, e, sl, first, cb, dist):
    """空单：价格跌破上一根收盘时，止损移到 上一根收盘 + dist（只往下移）。多单的移动止损在源码里永远不成立。"""
    nb = len(first); k = np.searchsorted(first, s, side="right") - 1
    for m in range(s, cap):
        while k + 1 < nb and m >= first[k + 1]: k += 1
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            c1 = cb[k - 1]
            if l[m] < c1 and c1 + dist < sl: sl = c1 + dist
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X17849(D, c):
    """Trade on qualified RSI（MT5，H1）：RSI(28) 连续 7 根已收盘 ≥ 55 → 卖；连续 7 根 ≤ 45 → 买（逆势）。止损 21 点。
    空单在价格低于上一根收盘时把止损移到 上一根收盘 + 21 点。空仓时只要条件还在就立刻（下一分钟）重开。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; r = rsi(B["c"], 28)
    hi = pd.Series(r).rolling(7).min().to_numpy(); lo = pd.Series(r).rolling(7).max().to_numpy()
    cond = np.where(hi >= 55, -1, np.where(lo <= 45, 1, 0)); condbar = np.r_[0, cond[:-1]]; condbar[:40] = 0
    Pk = np.r_[np.nan, P[:-1]]; condbar[~np.isfinite(Pk)] = 0
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; cb = B["c"]
    def sf(s, cap, d, e, kb):
        p = Pk[kb]
        return _sim17849(o, h, l, s, cap, d, e, e - d * 21 * p, first, cb, 21 * p)
    return reenter_loop(D, B, condbar, sf, False, c, "mt5_17849_QualifiedRSI", "H1")


def X17400(D, c):
    """Moving Average Trade System（MT5，H1）：SMA(中价)5>20>40，且 SMA40 刚从 SMA60 下方（上一根 SMA40 ≤ 本根 SMA60）升到上方 1 点以上 → 买；
    镜像卖。每个信号都开新单。SMA40 ≤ SMA60 平多（≥ 平空）。止损 50、止盈 50、移动止损 11（只在每根开盘挪）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4)
    s5, s20, s40, s60 = sma(md, 5), sma(md, 20), sma(md, 40), sma(md, 60)
    buy = (s5 > s20) & (s20 > s40) & (s40 - s60 >= 1 * P) & (sh(s40) <= s60)
    sell = (s5 < s20) & (s20 < s40) & (s60 - s40 >= 1 * P) & (sh(s40) >= s60)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:65] = 0
    ex = np.where(s40 <= s60, 1, np.where(s40 >= s60, -1, 0))
    def st(j, d, e):
        p = P[j]; return e - d * 50 * p, e + d * 50 * p, 11 * p, 11 * p, 0.0
    return run_book_g(D, B, ent, ex, st, True, c, "mt5_17400_MA_TradeSystem", "H1", overlap=True)


FUNCS = [X63916, X16967, X1048, X8164, X1079, X20127, X22274, X23090, X16995, X19070, X20353, X16851, X70465, X17849, X17400]
