# -*- coding: utf-8 -*-
"""第一百二十六轮 第 27 批：list_27.json 里能翻成规则的 EA。规则见 rules_27.md，全部 20 个的去留见 triage_27.json。"""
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
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def rmax(x, n): return pd.Series(x).rolling(n).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n).min().to_numpy()
def rsum(x, n): return pd.Series(x).rolling(n).sum().to_numpy()
def srv_tod_min(t): return ((np.asarray(t) + SRV) % DAY) // MIN
def srv_day(t): return (np.asarray(t) + SRV) // DAY
def srv_dow(t):
    """服务器时间星期几，MQL 口径：0 周日 … 6 周六。"""
    return ((np.asarray(t) + SRV) // DAY + 4) % 7


def wpr(B, n):
    """MT4/MT5 Williams %R：−100×(最高n − 收盘)/(最高n − 最低n)，含当根。"""
    hh, ll = rmax(B["h"], n), rmin(B["l"], n); rg = hh - ll
    return -100 * (hh - B["c"]) / np.where(rg == 0, np.nan, rg)


def minute_bar(D, B):
    """每分钟属于 B 的第几根。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


@njit(cache=False)
def simx(o, h, l, s, cap, d, e, sl, tp, mode, a1, a2, a3, atrm, first_sl_only):
    """1 分钟逐笔。mode 0 无移动；
    10 MasterMind2 式：浮盈 > a1 且止损还在进场价不利一侧 → 保本；浮盈 > a2 且 止损 < 价 − a3 → 止损 = 价 − a2（空单对称，空单无止损也移）；
    11 ORB 式：止损还没到进场价时，dist = 进场 − 止损，浮盈 ≥ a1×dist → 止损 = 价 − a3×ATR（只往有利移）；否则浮盈 ≥ a2×dist → 保本。
    返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            px = h[m]
            if mode == 10:
                if px - e > a1 and sl < e: sl = e
                if px - e > a2 and sl < px - a3: sl = px - a2
            elif mode == 11:
                if sl < e:
                    dist = e - sl; pr = px - e
                    if pr >= a1 * dist:
                        ns = px - a3 * atrm[m]
                        if ns > sl: sl = ns
                    elif pr >= a2 * dist:
                        sl = e
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            px = l[m]
            if mode == 10:
                if e - px > a1 and sl > e: sl = e
                if e - px > a2 and (sl > px + a3 or sl <= 0): sl = px + a2
            elif mode == 11:
                if sl > e:
                    dist = sl - e; pr = e - px
                    if pr >= a1 * dist:
                        ns = px + a3 * atrm[m]
                        if ns < sl: sl = ns
                    elif pr >= a2 * dist:
                        sl = e
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


_NOATR = np.zeros(1)


# ---------------- 17002 The MasterMind 3（MT5） ----------------
def X17002(D, c):
    """WPR 26/27/29/30 同时 < −99.99 买、同时 > −0.01 卖（刚收盘那根）；反向信号平掉反向单；同时最多 3 单。止损 2000 点。"""
    ea = "mt5_17002_MasterMind3"
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    w = [wpr(B, k) for k in (26, 27, 29, 30)]
    with np.errstate(invalid="ignore"):
        buy = np.logical_and.reduce([x < -99.99 for x in w]); sell = np.logical_and.reduce([x > -0.01 for x in w])
    sig = np.where(buy, 1, np.where(sell, -1, 0)); sig[:31] = 0
    pos = []; out = []          # pos: [s, d, e, m, px, why]
    for j in np.flatnonzero(sig != 0):
        if j + 1 >= nb or not np.isfinite(P[j]): continue
        d = int(sig[j]); s = first[j + 1]
        keep = []
        for q in pos:
            if q[3] < s: out.append(q); continue
            if q[1] == -d: q[3], q[4], q[5] = s, o[s], 0; out.append(q); continue   # 反向信号平仓
            keep.append(q)
        pos = keep
        if len(pos) >= 3: continue
        e = o[s]; cap = min(s + MAXHOLD_MIN, n)
        m, px, why = simx(o, h, l, s, cap, d, e, e - d * 2000 * P[j], 0.0, 0, 0.0, 0.0, 0.0, _NOATR, False)
        pos.append([s, d, e, m, px, why])
    out += pos
    return [rec(D, ea, c, "H1", q[0], q[3], q[1], q[2], q[4], q[5]) for q in sorted(out, key=lambda q: q[0])]


# ---------------- 16726 The MasterMind 2（MT5） ----------------
def X16726(D, c):
    """Stoch(100,3,3,SMMA,收盘/收盘) 信号线 <3 且 WPR100 < −99.9 买；>97 且 > −0.1 卖。新 K 线开盘：有信号且第 0 号持仓是空单 → 只平它（源码 bug：
    多单从不被信号平）；否则持仓 ≤2 就开。止损止盈 50 点，保本 15，移动 5/间隔 14.9。"""
    ea = "mt5_16726_MasterMind2"
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    hh, ll = rmax(C, 100), rmin(C, 100); den = rsum(hh - ll, 3)
    main = 100 * rsum(C - ll, 3) / np.where(den == 0, np.nan, den); sg = smma(np.nan_to_num(main, nan=50.0), 3).copy(); sg[:110] = np.nan
    w = wpr(B, 100)
    with np.errstate(invalid="ignore"):
        buy = (sg < 3) & (w < -99.9); sell = (sg > 97) & (w > -0.1)
    sig = np.where(buy, 1, np.where(sell, -1, 0)); sig[:110] = 0
    pos = []; out = []
    for j in np.flatnonzero(sig != 0):
        if j + 1 >= nb or not np.isfinite(P[j]): continue
        d = int(sig[j]); s = first[j + 1]; p = P[j]
        keep = []
        for q in pos:
            if q[3] < s: out.append(q)
            else: keep.append(q)
        pos = keep
        if pos and pos[0][1] < 0:                       # 第 0 号持仓（最早那笔）是空单 → 平掉，本根不开
            q = pos.pop(0); q[3], q[4], q[5] = s, o[s], 0; out.append(q); continue
        if len(pos) > 2: continue
        e = o[s]; cap = min(s + MAXHOLD_MIN, n)
        m, px, why = simx(o, h, l, s, cap, d, e, e - d * 50 * p, e + d * 50 * p, 10, 15 * p, 5 * p, 14.9 * p, _NOATR, False)
        pos.append([s, d, e, m, px, why])
    out += pos
    return [rec(D, ea, c, "H1", q[0], q[3], q[1], q[2], q[4], q[5]) for q in sorted(out, key=lambda q: q[0])]


# ---------------- 16867 Exp_WPR ----------------
def X16867(D, c):
    """H4 WPR14：从 ≤−60 上穿 → 买、平空；从 ≥−40 下穿 → 卖、平多。止损 100 点 止盈 200 点（H4 点）。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]; w = wpr(B, 14); w1 = sh(w)
    with np.errstate(invalid="ignore"):
        up = (w1 <= -60) & (w > -60); dn = (w1 >= -40) & (w < -40)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:20] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 0), 0, c, "mt5_16867_Exp_WPR", "H4")


# ---------------- 20629 Exp_Sar_Tm_Plus ----------------
def X20629(D, c):
    """H4 抛物线 SAR(0.02,0.2)：收盘从 SAR 下方翻到上方 → 买；收盘在 SAR 上方 → 平空（反之对称）。持仓超过 240 分钟平。止损 100 止盈 200（H4 点）。"""
    B = bars(D, 4 * H, SRV); P = atr(B, 14) / PTS["H4"]; S = psar(B["h"], B["l"], 0.02, 0.2); C = B["c"]
    with np.errstate(invalid="ignore"):
        ab = C > S; be = C < S
    up = ab & np.r_[False, be[:-1]]
    dn = be & np.r_[False, ab[:-1]]
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:5] = 0
    ex = np.where(be, 1, np.where(ab, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 0), 0, c, "mt5_20629_Exp_Sar_Tm_Plus", "H4", maxhold=240)


# ---------------- 74208 EA Money Management（Foster–Stuart 记录数） ----------------
@njit(cache=False)
def _fs(o, p):
    """窗口 = 第 k 根及之前共 p 个开盘价。每个值（最老的除外）与窗口内更早的所有值比：严格创新高记 +1、严格创新低记 −1。
    返回 trend = 新高数 − 新低数，dev = 新高数 + 新低数，rng = 窗口最高 − 最低。"""
    n = len(o); tr = np.full(n, np.nan); dv = np.full(n, np.nan); rg = np.full(n, np.nan)
    for k in range(p - 1, n):
        st = k - p + 1; mx = o[st]; mn = o[st]; t = 0; v = 0
        for i in range(st + 1, k + 1):
            x = o[i]
            if x > mx: t += 1; v += 1; mx = x
            elif x < mn: t -= 1; v += 1; mn = x
        tr[k] = t; dv[k] = v; rg[k] = mx - mn
    return tr, dv, rg


def X74208(D, c):
    """H1 开盘价的 Foster–Stuart 记录数。买 3 组 (20,2)(115,4)(427,9)：trend ≤ −L → 买；卖 3 组 (26,10)(134,14)(263,25)：trend ≥ L → 卖。
    每根新 K 线开盘判断、开盘价进；每组可多单，但新单价格必须比本组所有未平单更优（买更低、卖更高）。止损 = 窗口开盘价极差，止盈 = dev×极差/(p−1)。"""
    ea = "mt5_74208_FosterStewart"
    B = bars(D, H); o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); O = B["o"]
    out = []
    for d, p, L in ((1, 20, 2), (1, 115, 4), (1, 427, 9), (-1, 26, 10), (-1, 134, 14), (-1, 263, 25)):
        L = max(1, min(L, p - 1)); tr, dv, rg = _fs(O, p)
        with np.errstate(invalid="ignore"):
            sig = (tr <= -L) if d > 0 else (tr >= L)
        pos = []
        for k in np.flatnonzero(sig):
            if k < p or not rg[k] > 0: continue
            s = first[k]; e = o[s]
            pos = [q for q in pos if q[1] >= s]
            if pos:
                if d > 0 and not e < min(q[0] for q in pos): continue
                if d < 0 and not e > max(q[0] for q in pos): continue
            sl = e - d * rg[k]; tp = e + d * dv[k] * rg[k] / (p - 1)
            if tp == e: tp = 0.0
            m, px, why = simx(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, sl, tp, 0, 0.0, 0.0, 0.0, _NOATR, False)
            pos.append((e, m)); out.append(rec(D, ea, c, "H1", s, m, d, e, px, why))
    return sorted(out, key=lambda r: r["s"])


# ---------------- 77180 EMA Cross Scalper M15 ----------------
def X77180(D, c):
    """M15 EMA10/EMA30，源码 CopyBuffer 到普通数组（下标 0 是较老那根）照字面 → 实际是 EMA10 下穿（j−1 在上、j ≤）买、上穿卖（逆势）。
    只在新 K 线开盘时间 WIB 19:00–22:59（UTC 12:00–15:59）开仓，单仓。止损 7 点 止盈 20 点（M15 点）。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; f, s_ = ema(B["c"], 10), ema(B["c"], 30)
    f1, s1 = sh(f), sh(s_)
    with np.errstate(invalid="ignore"):
        buy = (f <= s_) & (f1 > s1); sell = (f >= s_) & (f1 < s1) & ~buy
    hu = ((np.r_[B["t"][1:], B["t"][-1] + 15 * MIN]) // H) % 24          # 第 j+1 根开盘的 UTC 小时
    ok = (hu >= 12) & (hu <= 15)
    ent = np.where(buy & ok, 1, np.where(sell & ok, -1, 0)); ent[:40] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 7, 20, 0), 0, c, "mt5_77180_EMA_Cross_Scalper", "M15")


# ---------------- 76333 AAPL ORB ----------------
def X76333(D, c):
    """服务器 16:45–17:00 三根 M5 的开盘区间；17:05 起到 19:30 前，上一根 M5 最高破区间上沿 → 挂买入止损（上沿 + 0.8 点），
    下沿对称；止损 = 区间另一侧 ∓ 0.8 点，止盈 2R；浮盈 1.2R 保本、1.3R 移到 价 − 0.3×ATR14(M5)（止损到进场价后不再动）；
    持仓满 20 根 M5 平；19:30 删挂单；22:45 全平，周五 20:00 全平，周六日不做。"""
    ea = "mt5_76333_AAPL_ORB"
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    B = bars(D, 5 * MIN); A5 = atr(B, 14); P = A5 / PTS["M5"]; first = B["first"]; nb = len(first)
    Bt = B["t"]; tod = srv_tod_min(Bt); day = srv_day(Bt); dow = srv_dow(Bt)
    mb = minute_bar(D, B); atrm = np.nan_to_num(A5[np.clip(mb - 1, 0, None)], nan=0.0)
    mtod = srv_tod_min(t)
    out = []
    starts = np.r_[0, np.flatnonzero(np.diff(day)) + 1]; ends = np.r_[starts[1:], nb]
    for a, b in zip(starts, ends):
        if dow[a] in (0, 6): continue
        ks = np.arange(a, b)
        zone = ks[(tod[ks] >= 1005) & (tod[ks] < 1020)]
        kf_c = ks[tod[ks] >= 1020]
        if len(zone) < 2 or not len(kf_c): continue
        kf = kf_c[0]
        if kf < 15 or not np.isfinite(A5[kf - 1]): continue
        zh, zl = B["h"][zone].max(), B["l"][zone].min()
        if zh - zl < 0.2 * A5[kf - 1]: continue
        fri = dow[a] == 5
        # 当天强平分钟：22:45（周五 20:00），以及当天结束
        endm = first[b] if b < nb else n
        hard_tod = 1200 if fri else 1365
        hm = np.flatnonzero(mtod[first[a]:endm] >= hard_tod)
        hard = first[a] + hm[0] if len(hm) else endm
        cut_c = ks[tod[ks] >= 1170]
        cutm = first[cut_c[0]] if len(cut_c) else endm                     # 19:30 删挂单
        legs = []
        for d in (1, -1):
            kk = [k for k in range(kf + 1, b) if tod[k] < 1170 and first[k] < hard
                  and ((B["h"][k - 1] > zh) if d > 0 else (B["l"][k - 1] < zl))]
            if not kk: continue
            k0 = kk[0]; s0 = first[k0]; p = P[k0 - 1]
            if not np.isfinite(p): continue
            buf = 0.8 * p
            L = zh + buf if d > 0 else zl - buf
            L = max(L, o[s0]) if d > 0 else min(L, o[s0])
            slv = zl - buf if d > 0 else zh + buf
            tpv = L + d * 2 * abs(L - slv)
            seg = slice(s0, min(cutm, hard))
            hit = np.flatnonzero(h[seg] >= L) if d > 0 else np.flatnonzero(l[seg] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]; e = max(L, o[m0]) if d > 0 else min(L, o[m0])
            if d * (e - slv) <= 0 or d * (tpv - e) <= 0: continue
            legs.append([d, m0, e, slv, tpv])
        fills = sorted(q[1] for q in legs)
        for d, m0, e, slv, tpv in legs:
            ke = mb[m0]; cap = hard
            for k in range(ke + 20, b):
                if first[k] >= hard: break
                nf = sum(1 for f_ in fills if f_ < first[k])
                if tod[k] >= 1170 or nf < 2: cap = min(cap, first[k]); break
            m, px, why = simx(o, h, l, m0, max(cap, m0 + 1), d, e, slv, tpv, 11, 1.3, 1.2, 0.3, atrm, True)
            out.append(rec(D, ea, c, "M5", m0, m, d, e, px, why))
    return sorted(out, key=lambda r: r["s"])


# ---------------- 78537 H4 Breakout Retest XAU ----------------
def X78537(D, c):
    """服务器 00:00–04:00 的 M5 最高/最低为区间。04:00 起每根 M5 收盘：收在区间上方 → 等回踩；回踩（最低 ≤ 上沿）后再收在上沿上方 → 下一根开盘买；
    途中收到下沿下方 → 作废（空头对称）。每天最多 1 笔，同时只一单。止损 2%，止盈 4%。"""
    ea = "mt5_78537_H4BreakoutRetest"
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, 5 * MIN); first = B["first"]; nb = len(first); tod = srv_tod_min(B["t"]); day = srv_day(B["t"])
    Hh, Ll, Cc = B["h"], B["l"], B["c"]
    out = []; free_at = 0
    starts = np.r_[0, np.flatnonzero(np.diff(day)) + 1]; ends = np.r_[starts[1:], nb]
    for a, b in zip(starts, ends):
        ks = np.arange(a, b); zone = ks[tod[ks] < 240]; rest = ks[tod[ks] >= 240]
        if not len(zone) or not len(rest): continue
        zh, zl = Hh[zone].max(), Ll[zone].min(); st = 0; touched = False
        for k in rest:
            if k < 1: continue
            cl, lo, hi = Cc[k - 1], Ll[k - 1], Hh[k - 1]; go = 0
            if st == 0:
                if cl > zh: st = 1; touched = False
                elif cl < zl: st = -1; touched = False
            elif st == 1:
                if lo <= zh: touched = True
                if cl < zl: st = 0
                elif touched and cl > zh: go = 1; st = 0
            else:
                if hi >= zl: touched = True
                if cl > zh: st = 0
                elif touched and cl < zl: go = -1; st = 0
            if go:
                s = first[k]
                if s < free_at: continue                      # 已有持仓：不开，状态照样清零
                e = o[s]
                m, px, why = simx(o, h, l, s, min(s + MAXHOLD_MIN, n), go, e, e * (1 - go * 0.02), e * (1 + go * 0.04), 0, 0.0, 0.0, 0.0, _NOATR, False)
                out.append(rec(D, ea, c, "M5", s, m, go, e, px, why)); free_at = m if why == 0 else m + 1
                break                                         # 当天已开 1 笔
    return out


# ---------------- 77748 ZoneUS30 ----------------
def X77748(D, c):
    """M30，只做空。昨天（服务器日）最高 PH，区间 PH×(1±0.06%)，下沿 bot。阶段：收盘 ≥ bot → 1；之后收盘 ≤ bot×(1−0.4%) → 2；
    之后收盘回到 [bot, top] → 信号，空仓就在下一根开盘卖。每天阶段清零。止损 +4%，止盈 −0.75%。"""
    ea = "mt5_77748_ZoneUS30"
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, 30 * MIN); first = B["first"]; nb = len(first); Bd = bars(D, DAY, SRV)
    di = np.searchsorted(Bd["t"], B["t"], side="right") - 1
    out = []; free_at = 0; cur = -1; stg = 0
    for k in range(1, nb):
        dk = di[k]
        if dk < 1: continue
        if dk != cur: cur = dk; stg = 0
        ph = Bd["h"][dk - 1]; hz = ph * 0.0012 / 2; top, bot = ph + hz, ph - hz
        cl = B["c"][k - 1]
        if stg == 0 and cl >= bot: stg = 1
        if stg == 1 and cl <= bot * (1 - 0.004): stg = 2
        if stg == 2 and bot <= cl <= top: stg = 3
        if stg != 3: continue
        stg = 0
        s = first[k]
        if s < free_at: continue
        e = o[s]
        m, px, why = simx(o, h, l, s, min(s + MAXHOLD_MIN, n), -1, e, e * 1.04, e * (1 - 0.0075), 0, 0.0, 0.0, 0.0, _NOATR, False)
        out.append(rec(D, ea, c, "M30", s, m, -1, e, px, why)); free_at = m if why == 0 else m + 1
    return out


FUNCS = [X17002, X16726, X16867, X20629, X74208, X77180, X76333, X78537, X77748]
