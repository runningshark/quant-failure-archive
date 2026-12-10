# -*- coding: utf-8 -*-
"""第一百二十一轮 第 7 批：list_7.json 里能翻成规则的 EA。规则见 rules_7.md，全部 25 个的去留见 triage_7.json。"""
from eng import *
import numpy as np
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


def srv_hour(t): return ((t + SRV) % DAY) // H
def srv_dow(t): return ((t + SRV) // DAY + 4) % 7          # MT4 DayOfWeek：0=周日（1970-01-01 是周四）


def h1_closed(Bh, T):
    """时刻 T（毫秒）时最近一根已收盘的 1 小时 K 线下标。"""
    return np.searchsorted(Bh["t"], np.asarray(T) - H, side="right") - 1


@njit
def first_up(h, s0, s1, lev):
    for m in range(s0, s1):
        if h[m] >= lev: return m
    return -1


@njit
def first_dn(l, s0, s1, lev):
    for m in range(s0, s1):
        if l[m] <= lev: return m
    return -1


# ---------------- 各 EA ----------------
def X103(D, c):
    """K_eSimpleMA：EMA17 与 EMA19 交叉（收盘那根对前一根）→ 顺向开单，止损 31 止盈 69（Digits==5 已 ×10，即 4 位点），反向交叉平仓反手。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; a, b = ema(B["c"], 17), ema(B["c"], 19)
    up = (a > b) & (sh(a) < sh(b)); dn = (a < b) & (sh(a) > sh(b))
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:40] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 31, 69, 0), 0, c, "mt5_103_K_eSimpleMA", "H1")


def X8006(D, c):
    """VLT_TRADER：上一根振幅 < 前 8 根（2..9）里最小的非零振幅 → 在上一根最高 +10 点挂买入止损单（止损/止盈各 10 点），
    最低 −10 点挂卖出止损单；挂单不过期；多空两边各自最多一张（挂单或持仓）。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]; nb = len(first)
    R = B["h"] - B["l"]; Rp = np.where(R > 0, R, np.inf)
    mn = pd.Series(sh(Rp)).rolling(8).min().to_numpy()      # 第 j−8..j−1 根
    cond = (R < mn) & np.isfinite(mn) & np.isfinite(P); cond[:30] = False
    idx = np.flatnonzero(cond); out = []
    for d in (1, -1):
        nxt = 0
        for j in idx:
            if j < nxt or j + 1 >= nb: continue
            p = P[j]; s0 = first[j + 1]
            lev = B["h"][j] + 10 * p if d > 0 else B["l"][j] - 10 * p
            if d * (o[s0] - lev) >= 0: continue                 # 现价已越过挂单价，MT4 拒单
            m0 = first_up(h, s0, n, lev) if d > 0 else first_dn(l, s0, n, lev)
            if m0 < 0: break                                      # 挂单一直没成交（不过期）
            e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
            sl, tp = lev - d * 10 * p, lev + d * 10 * p
            m, px, why = sim(o, h, l, m0, min(m0 + MAXHOLD_MIN, n), d, e, sl, tp, 0.0, 0, True)
            out.append(rec(D, "mt4_8006_VLT_TRADER", c, "H1", m0, m, d, e, px, why))
            nxt = np.searchsorted(first, m, side="right") - 1     # 平仓所在那根收盘后才再挂
            nxt = max(nxt, j + 1)
    return out


def X7612(D, c):
    """EURUSD breakout（M15）：服务器 06:00–12:00 的 24 根 M15 振幅 ≤ 30 点时，12:00–16:00 内上一根最低 > 区间高 +3 点 → 买；
    上一根最高 < 区间低 −3 点 → 卖。每天多空各最多一次，周二到周五。止损 12 止盈 15。"""
    B = bars(D, 15 * MIN); P = atr(B, 14) / PTS["M15"]; t = B["t"]; nb = len(t)
    hh, ll = rmax(B["h"], 24), rmin(B["l"], 24)
    sod = (t + SRV) % DAY; day = (t + SRV) // DAY; dow = srv_dow(t)
    k_end = np.flatnonzero(sod == 11 * H + 45 * MIN)          # 每天 11:45 那根（区间最后一根）
    ent = np.zeros(nb, int)
    for k in k_end:
        if k < 30 or k + 1 >= nb or t[k] - t[k - 23] != 23 * 15 * MIN: continue
        if not (2 <= dow[k] <= 5) or not np.isfinite(P[k]): continue
        top, low = hh[k], ll[k]
        if top - low > 30 * P[k]: continue
        js = np.arange(k, min(k + 17, nb - 1))                 # 决策 K 线 j+1 开盘在 12:00..15:45
        js = js[(day[js + 1] == day[k]) & (srv_hour(t[js + 1]) >= 12) & (srv_hour(t[js + 1]) < 16)]
        b_ok = js[B["l"][js] > top + 3 * P[js]]; s_ok = js[B["h"][js] < low - 3 * P[js]]
        if len(b_ok): ent[b_ok[0]] = 1
        if len(s_ok): ent[s_ok[0]] = -1
    return run_book(D, B, ent, np.zeros(nb, int), stopsP(P, 12, 15, 0), 0, c, "mt4_7612_EURUSD_breakout", "M15", overlap=True)


def X8158(D, c):
    """HarVesteR：收盘 ±10 点在 SMA50、SMA100 同一侧，MACD(12,24) 主线 >0 且最近 6 根内出现过 <0 → 买（要先有过收盘 < SMA100 才武装）；
    止损 = 最近 6 根最低；收盘超过 开仓价 + 2×止损距离 → 下一根开盘平（源码此处平一半，这里整单平）。空头对称。多空两本账。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]; first = B["first"]; nb = len(first)
    m = ema(C, 12) - ema(C, 24); s50, s100 = sma(C, 50), sma(C, 100)
    mn6, mx6 = rmin(m, 6), rmax(m, 6); lo6, hi6 = rmin(B["l"], 6), rmax(B["h"], 6)
    buy = (C + 10 * P > s50) & (C + 10 * P > s100) & (m > 0) & (mn6 < 0)
    sell = (C - 10 * P < s50) & (C - 10 * P < s100) & (m < 0) & (mx6 > 0)
    arm_b = C < s100; arm_s = C > s100
    out = []
    for d, sig, arm in ((1, buy, arm_b), (-1, sell, arm_s)):
        armed = False; busy_until = -1; last_arm_reset = -1
        arm_idx = np.flatnonzero(arm)
        for j in range(110, nb - 1):
            if not armed:
                k = np.searchsorted(arm_idx, last_arm_reset)        # 武装：上次开仓那根（含）以后有过 arm
                if k < len(arm_idx) and arm_idx[k] <= j: armed = True
            if not sig[j] or not armed or j < busy_until or not np.isfinite(P[j]): continue
            s = first[j + 1]; e = o[s]; sl = lo6[j] if d > 0 else hi6[j]
            if d * (e - sl) <= 0: continue                           # 止损在错误一侧，拒单
            armed = False; last_arm_reset = j
            thr = e + d * 2 * abs(e - sl)
            seg = C[j + 1:min(j + 1 + 800, nb - 1)]
            hit = np.flatnonzero(d * (seg - thr) > 0)
            cap = first[j + 1 + hit[0] + 1] if len(hit) else n
            cap = min(cap, s + MAXHOLD_MIN, n)
            mm, px, why = sim(o, h, l, s, cap, d, e, sl, 0.0, 0.0, 0, False)
            out.append(rec(D, "mt4_8158_HarVesteR", c, "H1", s, mm, d, e, px, why))
            busy_until = np.searchsorted(first, mm, side="right") - 1
    return out


def X7690(D, c):
    """Get Rich or Die Trying：服务器 21:00 那根开盘，前 17 根里阴线多 → 买，阳线多 → 卖（逆势）。
    止损 100、止盈 40（TakeProfit2 平仓）、移动止损 30。允许多单重叠。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    up = rsum((O > C).astype(float), 17); dn = rsum((O < C).astype(float), 17)
    T = np.r_[B["t"][1:], B["t"][-1] + H]
    at = srv_hour(T) == 21
    ent = np.where(at & (up > dn), 1, np.where(at & (up < dn), -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 100, 40, 30), 1, c, "mt4_7690_GetRichOrDieTrying", "H1", overlap=True)


def X8942(D, c):
    """ytg_Multi_Stoch（单品种部分）：Stoch(5,3,3,SMA,低/高) 主线 <20 且上穿信号线 → 买；>80 且下穿 → 卖。止损 50 止盈 10。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mn, sg = stoch(B, 5, 3, 3)
    buy = (mn < 20) & (sh(mn) < sh(sg)) & (mn > sg); sell = (mn > 80) & (sh(mn) > sh(sg)) & (mn < sg)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 10, 0), 0, c, "mt4_8942_ytg_Multi_Stoch", "H1")


def X18487(D, c):
    """Bullish and Bearish Engulfing（照字面）：默认参数下源码对多头吞噬和空头吞噬都执行「平多单、开空单」，
    空单没有止损止盈、永远不被平 → 每个吞噬形态开一张空单，持有到 30 天上限。"""
    B = bars(D, H); O, Hh, L, C = B["o"], B["h"], B["l"], B["c"]
    pO, pH, pL, pC = sh(O), sh(Hh), sh(L), sh(C)
    bull = (O < C) & (pO > pC) & (Hh > pH) & (C > pO) & (O <= pC) & (L < pL)   # 开盘 vs 前收盘放宽为 ≤（连续市场无跳空）
    bear = (O > C) & (pO < pC) & (Hh > pH) & (O >= pC) & (C < pO) & (L < pL)
    ent = np.where(bull | bear, -1, 0); ent[:5] = 0
    return run_book(D, B, ent, np.zeros_like(ent), lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_18487_Engulfing", "H1", overlap=True)


def X7662(D, c):
    """Channels：EMA2 与 EMA220 包络线（±0.3/0.7/1%）的穿越，买用收盘价 EMA2、卖用开盘价 EMA2。无止损止盈，只有 30 点移动止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    ec, eo, m = ema(B["c"], 2), ema(B["o"], 2), ema(B["c"], 220)
    lo = {k: m * (1 - k / 100) for k in (1.0, 0.7, 0.3)}; up = {k: m * (1 + k / 100) for k in (1.0, 0.7, 0.3)}
    pc, po = sh(ec), sh(eo)
    xu = lambda x, lv: (x > lv) & (sh(x) < lv)
    xd = lambda x, lv: (x < lv) & (sh(x) > lv)
    buy = xu(ec, lo[1.0]) | xu(ec, lo[0.7]) | ((ec < lo[0.3]) & (pc < lo[0.3])) | xu(ec, m) | xu(ec, up[0.3]) | xu(ec, up[0.7])
    sell = xd(eo, up[1.0]) | xd(eo, up[0.7]) | xd(eo, up[0.3]) | xd(eo, m) | xd(eo, lo[0.3]) | xd(eo, lo[0.7])
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:250] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 0, 0, 30), 1, c, "mt4_7662_Channels", "H1")


def X17992(D, c):
    """bollinger（MT5 净头寸）：Bands(80,3)；最高 > 上轨且最低 > 中轨 → 卖；最低 < 下轨且最高 < 中轨 → 买。
    空仓就开；持仓时出反向信号且浮盈 ≥0 才平仓反手，浮亏不动。无止损止盈。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, H); first = B["first"]; nb = len(first); C = B["c"]
    mid, upb, lob = bands(C, 80, 3.0)
    sig = np.where((B["h"] > upb) & (B["l"] > mid), -1, np.where((B["l"] < lob) & (B["h"] < mid), 1, 0)); sig[:85] = 0
    out = []; pos = 0; s = e = 0; ea = "mt5_17992_Bollinger"
    for j in np.flatnonzero(sig != 0):
        if j + 1 >= nb: break
        t_in = first[j + 1]
        if pos != 0 and t_in >= s + MAXHOLD_MIN:                   # 30 天上限
            cap = min(s + MAXHOLD_MIN, n - 1)
            mm, px, why = sim(o, h, l, s, cap, pos, e, 0.0, 0.0, 0.0, 0, False)
            out.append(rec(D, ea, c, "H1", s, mm, pos, e, px, why)); pos = 0
        d = int(sig[j])
        if pos == 0:
            pos, s, e = d, t_in, o[t_in]
        elif d == -pos and pos * (C[j] - e) >= 0:
            out.append(rec(D, ea, c, "H1", s, t_in, pos, e, o[t_in], 0))
            pos, s, e = d, t_in, o[t_in]
    if pos != 0:
        cap = min(s + MAXHOLD_MIN, n - 1)
        mm, px, why = sim(o, h, l, s, cap, pos, e, 0.0, 0.0, 0.0, 0, False)
        out.append(rec(D, ea, c, "H1", s, mm, pos, e, px, why))
    return out


def X7595(D, c):
    """UniversalMACrossEA v4：EMA10/EMA80 交叉（第 j−1、j 根收盘），下一根开盘进；止损 100 止盈 200 移动 40；反向交叉平仓反手。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; f, s = ema(B["c"], 10), ema(B["c"], 80)
    up = (sh(f) < sh(s)) & (f > s); dn = (sh(f) > sh(s)) & (f < s)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:100] = 0
    ex = np.where(dn, 1, np.where(up, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 100, 200, 40), 1, c, "mt4_7595_UniversalMACross", "H1")


def X7602(D, c):
    """Surefirething（按 D1）：每个服务器日开盘，用前一天 收盘 ±0.55×振幅 挂卖出限价/买入限价，止损 15 止盈 10（以挂单价计），
    服务器 23:59 平掉所有持仓、删掉挂单。"""
    o, h, l = D["o"], D["h"], D["l"]; tt = D["t"]; n = len(o)
    Bd = bars(D, DAY, SRV); Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; out = []
    for k in range(1, len(Bd["t"])):
        s0 = Bd["first"][k]
        s1 = np.searchsorted(tt, Bd["t"][k] + DAY - MIN)          # 23:59 那一分钟
        if s1 <= s0 or s1 >= n: continue
        C, R = Bd["c"][k - 1], Bd["h"][k - 1] - Bd["l"][k - 1]
        jh = h1_closed(Bh, tt[s0])
        if jh < 15 or not np.isfinite(P[jh]) or R <= 0: continue
        p = P[jh]
        for d, L in ((-1, C + 0.55 * R), (1, C - 0.55 * R)):
            if d * (o[s0] - L) <= 0: continue                    # 限价在错误一侧，拒单
            m0 = first_dn(l, s0, s1, L) if d > 0 else first_up(h, s0, s1, L)
            if m0 < 0: continue
            e = min(L, o[m0]) if d > 0 else max(L, o[m0])
            m, px, why = sim(o, h, l, m0, s1, d, e, L - d * 15 * p, L + d * 10 * p, 0.0, 0, True)
            out.append(rec(D, "mt4_7602_Surefirething", c, "D1", m0, m, d, e, px, why, fin=MAKER, tp_maker=True))
    return out


def X14181(D, c):
    """Nevalyashka（不倒翁）：始终持一单，止损 10 止盈 20；每次平仓后立刻反方向开新单（第一单做空）。手数马丁忽略。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o)
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; first = B["first"]
    bar_of = np.repeat(np.arange(len(first)), np.diff(np.r_[first, n]))
    out = []; d = -1; s = first[16] if len(first) > 16 else n
    while s < n - 1:
        jh = bar_of[s] - 1; p = P[jh]
        if not np.isfinite(p) or p <= 0: s += 1; continue
        e = o[s]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 10 * p, e + d * 20 * p, 0.0, 0, False)
        out.append(rec(D, "mt4_14181_Nevalyashka", c, "H1", s, m, d, e, px, why))
        d = -d; s = m + 1
    return out


def X7817(D, c):
    """MoStAsHaR15 Pivot：日枢轴 + 中点共 13 条线，现价所在区间上沿为买入止盈、下沿为卖出止盈（距离要 >14 点）；
    ADX>20、DI 方向、EMA5(收盘)−EMA8(开盘) ≥5 点、OsMA 上升 → 买；对称卖。止损 20、移动止损 10。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Bd = bars(D, DAY, SRV)
    O, C = B["o"], B["c"]; t = B["t"]; nb = len(t)
    T = np.r_[t[1:], t[-1] + H]                                     # 决策时刻 = 第 j+1 根开盘
    kd = np.searchsorted(Bd["t"], T, side="right") - 1 - 1          # 前一个服务器日
    ok = kd >= 0; kk = np.clip(kd, 0, None)
    yh, yl = Bd["h"][kk], Bd["l"][kk]
    hr = srv_hour(t); idx = np.where(hr == 2, np.arange(nb), -1); last2 = np.maximum.accumulate(idx)
    q = np.r_[last2[1:], last2[-1]]                                 # 不晚于第 j+1 根的最近一根 02:00 K 线
    ok &= q >= 1; yc = C[np.clip(q - 1, 0, None)]
    Pv = (yh + yl + yc) / 3; R1 = 2 * Pv - yl; S1 = 2 * Pv - yh; R2 = Pv + (yh - yl); S2 = Pv - (yh - yl)
    R3 = 2 * Pv + (yh - 2 * yl); S3 = 2 * Pv - (2 * yh - yl)
    M5, M4, M3, M2, M1, M0 = (R2 + R3) / 2, (R1 + R2) / 2, (Pv + R1) / 2, (Pv + S1) / 2, (S1 + S2) / 2, (S2 + S3) / 2
    LV = np.vstack([S3, M0, S2, M1, S1, M2, Pv, M3, R1, M4, R2, M5, R3])
    ax, pdi, mdi = adx(B, 14); e5, e8 = ema(C, 5), ema(O, 8)
    mm, ss = macd(C, 12, 26, 9); osm = mm - ss
    buy = ok & (ax > 20) & (pdi > sh(pdi)) & (pdi > mdi) & (e5 - e8 >= 5 * P) & (osm > sh(osm))
    sell = ok & (ax > 20) & (mdi > sh(mdi)) & (pdi < mdi) & (e8 - e5 >= 5 * P) & (osm < sh(osm))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:60] = 0

    def st(j, d, e):
        lv = LV[:, j]; p = P[j]; sup = res = np.nan
        for i in range(12):
            if (e - lv[i]) * (e - lv[i + 1]) < 0:
                sup, res = (lv[i], lv[i + 1]) if i < 11 else (lv[0], lv[1])   # 最后一档源码写成 S3/M0
        if not np.isfinite(sup) or not np.isfinite(p): return np.nan, np.nan, np.nan
        if d > 0 and res - e > 14 * p: return e - 20 * p, res, 10 * p
        if d < 0 and e - sup > 14 * p: return e + 20 * p, sup, 10 * p
        return np.nan, np.nan, np.nan
    return run_book(D, B, ent, np.zeros_like(ent), st, 1, c, "mt4_7817_MostasHaR15_Pivot", "H1")


def X7639(D, c):
    """3sma：SMA9 > SMA14 > SMA29（都用上一根收盘为止，ma_shift=1）→ 买，SMA9 < SMA14 平多；对称卖。无止损止盈。"""
    B = bars(D, H); C = B["c"]; a, b, g = sma(C, 9), sma(C, 14), sma(C, 29)
    buy = (a > b) & (b > g); sell = (a < b) & (b < g)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:35] = 0
    ex = np.where(a < b, 1, np.where(a > b, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt4_7639_3sma", "H1")


def X1160(D, c):
    """20_200 expert v4.2：服务器 14:00 那根开盘、空仓时，Open[2] − Open[6] > 0.6 点 → 买（止损 147 止盈 39）；
    Open[6] − Open[2] > 2.1 点 → 卖（止损 267 止盈 32）。最长持有 504 小时。参数按 5 位报价 ÷10。手数马丁忽略。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O = B["o"]
    T = np.r_[B["t"][1:], B["t"][-1] + H]; at = srv_hour(T) == 14
    o2, o6 = sh(O, 1), sh(O, 5)                                   # 相对第 j+1 根：shift 2 = j−1，shift 6 = j−5
    buy = at & (o2 - o6 > 0.6 * P); sell = at & (o6 - o2 > 2.1 * P)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ent[:20] = 0

    def st(j, d, e):
        p = P[j]
        return (e - 147 * p, e + 39 * p, 0.0) if d > 0 else (e + 267 * p, e - 32 * p, 0.0)
    return run_book(D, B, ent, np.zeros_like(ent), st, 0, c, "mt5_1160_20_200_AntS", "H1", maxhold=504 * 60)


def X7687(D, c):
    """GBP9AM：服务器 10:00 看价 p，挂买入止损 p+18（止损 p−4、止盈 p+58）和卖出止损 p−22（止损 p−4、止盈 p−62），
    一边成交撤另一边（OCO），服务器 18:00 平仓删单。每天一次。"""
    o, h, l = D["o"], D["h"], D["l"]; tt = D["t"]; n = len(o)
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; out = []
    s_list = np.flatnonzero((tt + SRV) % DAY == 10 * H)
    for s0 in s_list:
        s1 = np.searchsorted(tt, tt[s0] + 8 * H)                   # 18:00
        if s1 >= n or s1 <= s0: continue
        jh = h1_closed(Bh, tt[s0])
        if jh < 15 or not np.isfinite(P[jh]): continue
        p = P[jh]; px0 = o[s0]
        bl, sl_b, tp_b = px0 + 18 * p, px0 - 4 * p, px0 + 58 * p
        ss, sl_s, tp_s = px0 - 22 * p, px0 - 4 * p, px0 - 62 * p
        mb = first_up(h, s0, s1, bl); ms = first_dn(l, s0, s1, ss)
        if mb < 0 and ms < 0: continue
        if mb >= 0 and (ms < 0 or mb < ms or (mb == ms and abs(o[mb] - bl) <= abs(o[ms] - ss))):
            d, m0, e, sl, tp = 1, mb, max(bl, o[mb]), sl_b, tp_b
        else:
            d, m0, e, sl, tp = -1, ms, min(ss, o[ms]), sl_s, tp_s
        m, px, why = sim(o, h, l, m0, s1, d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt4_7687_GBP9AM", c, "H1", m0, m, d, e, px, why))
    return out


FUNCS = [X103, X8006, X7612, X8158, X7690, X8942, X7662, X17992, X7595, X7602, X14181, X7817, X7639, X1160, X7687]
