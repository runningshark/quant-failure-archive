# -*- coding: utf-8 -*-
"""第 25 批：list_25.json 里能翻成规则的 EA。规则见 rules_25.md，全部 20 个的去留见 triage_25.json。"""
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


def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def srv_dow(t):
    """服务器时间星期几，MQL 口径：0 周日 … 6 周六。"""
    return ((np.asarray(t) + SRV) // DAY + 4) % 7          # 1970-01-01 是周四


def last_closed(tbig, T):
    """时刻 T 时，大周期（开盘时间数组 tbig）里最近一根已收盘的下标。"""
    return np.searchsorted(tbig, T, "right") - 2


def ac_ind(B):
    md = price(B, 4); ao = sma(md, 5) - sma(md, 34); return ao - sma(ao, 5)


def rvi(B, n):
    """MT5 iRVI：主线 = SMA_n(对称加权 C−O) / SMA_n(对称加权 H−L)，信号线 = 主线 1-2-2-1 加权。"""
    co = B["c"] - B["o"]; hl = B["h"] - B["l"]
    v1 = (co + 2 * sh(co) + 2 * sh(co, 2) + sh(co, 3)) / 6; v2 = (hl + 2 * sh(hl) + 2 * sh(hl, 2) + sh(hl, 3)) / 6
    s2 = pd.Series(v2).rolling(n).sum().to_numpy()
    m = pd.Series(v1).rolling(n).sum().to_numpy() / np.where(s2 == 0, np.nan, s2)
    return m, (m + 2 * sh(m) + 2 * sh(m, 2) + sh(m, 3)) / 6


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, reent=False):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组（同一根可能同时平多和平空）。
    reent=True：信号在 j+1 整根内有效，这根里空仓了（止损止盈出场后）就在那一分钟再进，每根最多 1 笔。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]; bend = first[j + 2] if j + 2 < nb else n
        if not overlap and s < free_at:
            if not reent or free_at >= bend: continue
            s = free_at
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


@njit(cache=False)
def simt(o, h, l, s, cap, d, e, sl, tp, act, trail, step):
    """1 分钟逐笔，MT5 式移动：浮盈 > act 且 止损比 价−(trail+step) 更差 → 止损 = 价−trail（空单对称，空单无止损也移）。"""
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            px = h[m]
            if trail > 0 and px - e > act and sl < px - (trail + step): sl = px - trail
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            px = l[m]
            if trail > 0 and e - px > act and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


# ---------------- 各 EA ----------------
def X16968(D, c):
    """GO（mt5 16968，H1）：GO = 3×(SMA174(收) − SMA174(开))。GO>0 平全部空单、每根新 K 线加一笔多（最多 5 笔）；GO<0 对称。无止损止盈。"""
    B = bars(D, H); g = sma(B["c"], 174) - sma(B["o"], 174)
    sg = np.where(np.isfinite(g), np.sign(g), 0).astype(int)
    n = len(sg); run = np.zeros(n, int)
    for j in range(1, n):
        run[j] = run[j - 1] + 1 if (sg[j] == sg[j - 1] and sg[j] != 0) else 0
    ent = np.where(run < 5, sg, 0)
    ex = np.where(sg < 0, 1, np.where(sg > 0, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_16968_GO", "H1", overlap=True)


def X17185(D, c):
    """JK BullP AutoTrader（mt5 17185，H1）：Bulls(13) 的 shift2 > shift1 > 0 → 卖（总持仓 < 2 就开，可叠成 2 笔，可和多单对冲）；
    shift1 < 0 → 买（总持仓 = 0 才开）。逐笔判断：这根里出场后条件仍成立就再开。止损 100 止盈 350，移动 100 步长 40。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bp = bulls(B, 13)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    sell = (sh(bp) > bp) & (bp > 0); buy = bp < 0
    out = []; ends = []
    for k in range(20, nb):
        j = k - 1
        if not np.isfinite(P[j]): continue
        if sell[j]: d, lim = -1, 2
        elif buy[j]: d, lim = 1, 1
        else: continue
        p = P[j]; s = first[k]; bend = first[k + 1] if k + 1 < nb else n
        ends = [x for x in ends if x > s]
        while s < bend:
            tot = sum(1 for x in ends if x > s)
            while tot < lim:
                e = o[s]; sl = e - d * 100 * p; tp = e + d * 350 * p
                m, px, why = simt(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, sl, tp, 100 * p, 100 * p, 40 * p)
                out.append(rec(D, "mt5_17185_JK_BullP", c, "H1", s, m, d, e, px, why))
                ends.append(m if why == 0 else m + 1); tot += 1
            nxt = [x for x in ends if s < x < bend]
            if not nxt: break
            s = min(nxt)
    return out


def X73884(D, c):
    """002 Inside Bar（mt5 73884，H1）：新 K 线开盘、无持仓无挂单时：k−2 主 K 线（实体 ≥ 80% 振幅），k−1 内包且振幅 ≤ 主 K 线 50%。
    主阳 → 主 K 线高点挂买入止损单；主阴 → 低点挂卖出止损单；止损 0.62×主振幅，止盈 2.5 倍风险，挂单 3 根后失效。"""
    B = bars(D, H); o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o)
    Bo, Bh, Bl, Bc = B["o"], B["h"], B["l"], B["c"]; out = []; busy = 0
    for k in range(2, nb):
        s = first[k]
        if s < busy: continue
        hm, lm, om, cm = Bh[k - 2], Bl[k - 2], Bo[k - 2], Bc[k - 2]; hi, li = Bh[k - 1], Bl[k - 1]
        rg = hm - lm
        if rg <= 0 or hi >= hm or li <= lm: continue
        if abs(cm - om) / rg * 100 < 80: continue
        if (hi - li) / rg * 100 > 50: continue
        sld = rg * 0.62; d = 1 if cm > om else -1
        lev = hm if d > 0 else lm
        if (d > 0 and lev < o[s]) or (d < 0 and lev > o[s]): continue
        sl = lev - d * sld; tp = lev + d * sld * 2.5
        exp = first[k + 3] if k + 3 < nb else n
        seg = slice(s, exp)
        hit = np.flatnonzero(h[seg] >= lev) if d > 0 else np.flatnonzero(l[seg] <= lev)
        if not len(hit): busy = exp; continue
        m0 = s + hit[0]; e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
        m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt5_73884_InsideBar", c, "H1", m0, m, d, e, px, why))
        busy = m if why == 0 else m + 1
    return out


def X18827(D, c):
    """OzFx（mt5 18827，H1）：Stoch(5,3,3) 主线 shift1 > 50 且 AC 从负翻正（AC1 > AC2、AC1 > 0、AC2 < 0）且无多单 → 买；对称卖。
    多空两本账。反向条件出现就平。5 笔分批（1 笔无止损、4 笔止损 100、止盈 50/100/150/200）按规定当整单在第一个出场点：止损 100 止盈 50。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; st, _ = stoch(B, 5, 3, 3); ac = ac_ind(B)
    bc = (st > 50) & (ac > sh(ac)) & (ac > 0) & (sh(ac) < 0)
    sc = (st < 50) & (ac < sh(ac)) & (ac < 0) & (sh(ac) > 0)
    ex = np.where(sc, 1, np.where(bc, -1, 0))
    out = []
    for d, cond in ((1, bc), (-1, sc)):
        ent = np.where(cond, d, 0); ent[:40] = 0
        out += run_book(D, B, ent, ex, stopsP(P, 100, 50, 0), 0, c, "mt5_18827_OzFx", "H1")
    return out


def _three_tf(D, f_ind, ea, c):
    """Exp_3STO / Exp_3RVI 共用：M30、M15 主线 vs 信号线定趋势，M5 主线上穿信号线（shift2 ≤、shift1 >）且两趋势同向 → 进；任一周期反向 → 平。"""
    B5, B15, B30 = bars(D, 5 * MIN), bars(D, 15 * MIN), bars(D, 30 * MIN)
    P = atr(B5, 14) / PTS["M5"]
    m5, s5 = f_ind(B5); m15, s15 = f_ind(B15); m30, s30 = f_ind(B30)
    T = B5["t"] + 5 * MIN
    i15 = last_closed(B15["t"], T); i30 = last_closed(B30["t"], T)
    ok = (i15 >= 0) & (i30 >= 0); i15c = np.clip(i15, 0, None); i30c = np.clip(i30, 0, None)
    t1 = np.where(ok, np.sign(m30[i30c] - s30[i30c]), 0); t2 = np.where(ok, np.sign(m15[i15c] - s15[i15c]), 0)
    t1 = np.nan_to_num(t1); t2 = np.nan_to_num(t2)
    t3 = np.nan_to_num(np.sign(m5 - s5))
    up = (m5 > s5) & (sh(m5) <= sh(s5)) & (t1 > 0) & (t2 > 0)
    dn = (m5 < s5) & (sh(m5) >= sh(s5)) & (t1 < 0) & (t2 < 0)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:50] = 0
    exl = (t1 < 0) | (t2 < 0) | (t3 < 0); exs = (t1 > 0) | (t2 > 0) | (t3 > 0)
    return run_book2(D, B5, ent, exl, exs, stopsP(P, 100, 200, 0), 0, c, ea, "M5", reent=True)


def X16732(D, c):
    """Exp_3STO（mt5 16732，M5 信号 + M15/M30 趋势）：Stoch(5,3,3,SMA,低高)。止损 1000 止盈 2000 个 5 位点 = 100/200 点。"""
    return _three_tf(D, lambda B: stoch(B, 5, 3, 3), "mt5_16732_Exp_3STO", c)


def X16733(D, c):
    """Exp_3RVI（mt5 16733）：同 3STO，指标换成 RVI(13)。"""
    return _three_tf(D, lambda B: rvi(B, 13), "mt5_16733_Exp_3RVI", c)


def X73638(D, c):
    """Long-Only Breakout（mt5 73638，H1）：空仓时，上一根收盘 > 再上一根最高 → 开盘买；止损 = 上一根最低，止盈 = 1 倍风险。
    最小风险 5000 点按 BTC 报价（点 0.01 → 50 美元）理解为 风险 ≥ 价格 0.05%（见规则）。"""
    B = bars(D, H); Lw = B["l"]
    ent = np.where(B["c"] > sh(B["h"]), 1, 0); ent[:3] = 0
    def st(j, d, e):
        r = e - Lw[j]
        if r <= 0 or r < 0.0005 * e: return np.nan, np.nan, np.nan
        return Lw[j], e + r, 0.0
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_73638_BreakoutLong", "H1")


def X77738(D, c):
    """RSI Exhaustion Reversal（mt5 77738，M5）：信号 K 线开盘在服务器 14:00–17:59，RSI14 从 < 65 上穿到 ≥ 65 → 卖。
    止损 4 ATR14 止盈 4 ATR14（M5），持有满 96 根 M5 平仓。只做空。"""
    B = bars(D, 5 * MIN); a = atr(B, 14); r = rsi(B["c"], 14); hr = srv_hour(B["t"])
    cond = (sh(r) < 65) & (r >= 65) & (hr >= 14) & (hr < 18) & (a > 0)
    ent = np.where(cond, -1, 0); ent[:30] = 0
    def st(j, d, e): return e - d * 4 * a[j], e + d * 4 * a[j], 0.0
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_77738_RSI_Exhaustion", "M5", maxhold=96 * 5)


def X78688(D, c):
    """FxCraft RangeBreakout（mt5 78688）：服务器时间周一到周五，00:00–06:59 的 1 分钟最高最低为区间；07:00 挂
    买入止损 = 高 + 2 点、卖出止损 = 低 − 2 点（20 个 5 位点），止损 = 区间另一侧外 2 点，止盈 1 倍风险；一张成交撤另一张；
    20:00 撤未成交挂单，22:00 平仓。每天只做一次。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]
    Bd = bars(D, DAY, SRV); out = []
    tod = ((t + SRV) % DAY) // MIN
    for k in range(len(Bd["t"])):
        d0 = Bd["first"][k]; d1 = Bd["first"][k + 1] if k + 1 < len(Bd["t"]) else n
        dow = int(srv_dow(Bd["t"][k]))
        if dow < 1 or dow > 5: continue
        td = tod[d0:d1]
        r_end = d0 + np.searchsorted(td, 7 * 60); c_end = d0 + np.searchsorted(td, 20 * 60); f_end = d0 + np.searchsorted(td, 22 * 60)
        if r_end <= d0 or r_end >= d1: continue
        hi = h[d0:r_end].max(); lo = l[d0:r_end].min(); s = r_end
        jh = last_closed(Bh["t"], t[s])
        if jh < 0 or not np.isfinite(P[jh]): continue
        p = P[jh]; sh_ = 2 * p
        bp, bsl = hi + sh_, lo - sh_; btp = bp + (bp - bsl)
        sp, ssl = lo - sh_, hi + sh_; stp = sp - (ssl - sp)
        cand = []
        if bp > o[s]:
            hit = np.flatnonzero(h[s:c_end] >= bp)
            if len(hit): cand.append((s + hit[0], 1, bp, bsl, btp))
        if sp < o[s]:
            hit = np.flatnonzero(l[s:c_end] <= sp)
            if len(hit): cand.append((s + hit[0], -1, sp, ssl, stp))
        if not cand: continue
        cand.sort(key=lambda x: (x[0], abs(x[2] - o[x[0]])))
        m0, d, lev, sl, tp = cand[0]
        e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
        m, px, why = sim(o, h, l, m0, max(f_end, m0 + 1) if f_end < n else n, d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt5_78688_FxCraftRangeBreakout", c, "H1", m0, m, d, e, px, why))
    return out


def X77653(D, c):
    """EMA Cross Demo（mt5 77653，H1）：EMA12/26 收盘交叉，反向交叉平仓并反手；止损 2 ATR14，止盈 3 ATR14。"""
    B = bars(D, H); a = atr(B, 14); f, s_ = ema(B["c"], 12), ema(B["c"], 26)
    up = (f > s_) & (sh(f) <= sh(s_)); dn = (f < s_) & (sh(f) >= sh(s_))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:30] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    def st(j, d, e): return e - d * 2 * a[j], e + d * 3 * a[j], 0.0
    return run_book(D, B, ent, ex, st, 0, c, "mt5_77653_EMA_Cross_Demo", "H1")


def X77470(D, c):
    """RiskGuard Lite（mt5 77470，H1）：空仓时 EMA20/50 收盘交叉开仓，止损 2 ATR14，止盈 3 ATR14，无信号平仓。"""
    B = bars(D, H); a = atr(B, 14); f, s_ = ema(B["c"], 20), ema(B["c"], 50)
    up = (f > s_) & (sh(f) <= sh(s_)); dn = (f < s_) & (sh(f) >= sh(s_))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:60] = 0
    def st(j, d, e): return e - d * 2 * a[j], e + d * 3 * a[j], 0.0
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_77470_RiskGuardLite", "H1")


FUNCS = [X16968, X17185, X73884, X18827, X16732, X16733, X73638, X77738, X78688, X77653, X77470]
