# -*- coding: utf-8 -*-
"""第一百二十四轮 第 17 批：list_17.json 里能翻成规则的 EA。规则见 rules_17.md，全部 25 个的去留见 triage_17.json。"""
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


def lag(x, k): return sh(np.asarray(x, float), k) if k > 0 else np.asarray(x, float)


def idx_closed(Bx, dur, T):
    """在时刻 T（毫秒）已经收盘的 Bx 最后一根的下标。"""
    return np.searchsorted(Bx["t"] + dur, T, "right") - 1


def srv_tod(D):
    """每分钟的服务器日编号和服务器时间（当天第几分钟）。"""
    tt = D["t"] + SRV
    return tt // DAY, (tt % DAY) // MIN


def P_at(Bh, P, T):
    jh = idx_closed(Bh, H, T)
    return P[jh] if jh >= 0 else np.nan


@njit(cache=False)
def _pend_pair(o, h, l, s, cap, bs, ss):
    """从第 s 分钟起，买入止损 bs / 卖出止损 ss 二选一（OCO），到 cap 前没碰到就不做。
    同一分钟两边都碰到：离这一分钟开盘价近的那边先成交。返回 (成交分钟, 方向, 成交价)，没成交方向 0。"""
    for m in range(s, cap):
        hb = h[m] >= bs; hs = l[m] <= ss
        if hb and hs:
            if abs(bs - o[m]) <= abs(o[m] - ss): hs = False
            else: hb = False
        if hb: return m, 1, (bs if o[m] < bs else o[m])
        if hs: return m, -1, (ss if o[m] > ss else o[m])
    return cap, 0, 0.0


# ---------------- 各 EA ----------------
def X59303(D, c):
    """RSI EA（mt5 59303，H1）：RSI14 上穿 20 买、下穿 80 卖；反向信号平仓（同一分钟反手），无止损止盈。"""
    B = bars(D, H); r = rsi(B["c"], 14); r1 = lag(r, 1)
    buy = (r > 20) & (r1 <= 20); sell = (r < 80) & (r1 >= 80)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:20] = 0
    ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_59303_RSI_EA", "H1")


def X20672(D, c):
    """AO Lightning（mt5 20672，H1）：每根开盘算 AO（当前根中价 = 开盘价），AO 比上一根低 → 平空、加一张多（最多 10 张）；高 → 平多、加一张空。"""
    B = bars(D, H); md = (B["h"] + B["l"]) / 2; O = B["o"]; n = len(O)
    s4 = pd.Series(md).rolling(4).sum().to_numpy(); s33 = pd.Series(md).rolling(33).sum().to_numpy()
    ao_prev = sma(md, 5) - sma(md, 34)                         # 第 k−1 根的 AO
    ao0 = (lag(s4, 1) + O) / 5 - (lag(s33, 1) + O) / 34        # 第 k 根开盘第一笔的 AO
    ao1 = lag(ao_prev, 1)
    bk = ao0 < ao1; sk = ao0 > ao1                             # 第 k 根开盘的信号
    ent = np.zeros(n, int); ex = np.zeros(n, int); nb_ = 0; ns_ = 0
    for k in range(40, n):
        if bk[k]:
            ex[k - 1] = -1; ns_ = 0
            if nb_ < 10: ent[k - 1] = 1; nb_ += 1
        elif sk[k]:
            ex[k - 1] = 1; nb_ = 0
            if ns_ < 10: ent[k - 1] = -1; ns_ += 1
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_20672_AO_Lightning", "H1", overlap=True)


def X16885(D, c):
    """Opening and closing on time v2（mt5 16885，H1）：服务器 05:00 看 EMA50/EMA200(中价) 刚收盘那根，快>慢买、快<慢卖；止损 30 点、止盈 50 点；21:01 平。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = (B["h"] + B["l"]) / 2; f, s_ = ema(md, 50), ema(md, 200)
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); day, tod = srv_tod(D)
    op = np.flatnonzero(tod == 300); cl = np.flatnonzero(tod == 21 * 60 + 1); out = []; free_at = 0
    for s in op:
        if s < free_at: continue
        jh = idx_closed(B, H, t[s])
        if jh < 210 or not np.isfinite(P[jh]): continue
        k = np.searchsorted(cl, s); cap = int(cl[k]) if k < len(cl) else n
        free_at = cap                                         # 标志位在 21:01 才复位
        if f[jh] > s_[jh]: d = 1
        elif f[jh] < s_[jh]: d = -1
        else: continue
        e = o[s]; p = P[jh]
        m, px, why = sim(o, h, l, s, min(cap, s + MAXHOLD_MIN, n), d, e, e - d * 30 * p, e + d * 50 * p, 0.0, 0, False)
        out.append(rec(D, "mt5_16885_OpenCloseOnTime", c, "H1", s, m, d, e, px, why))
    return out


def X46309(D, c):
    """Random Trader（mt5 46309）：空仓就随机开多或开空（固定种子），止损 20 点、止盈 40 点，浮盈 10 点移保本。点数按 H1。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    rng = np.random.default_rng(46309); out = []
    s = int(B["first"][20]) if len(B["first"]) > 20 else n
    while s < n - 1:
        jh = idx_closed(B, H, t[s])
        p = P[jh] if jh >= 0 else np.nan
        if not np.isfinite(p):
            s += 60; continue
        d = 1 if rng.integers(2) == 0 else -1; e = o[s]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 20 * p, e + d * 40 * p, 10 * p, 3, False)
        out.append(rec(D, "mt5_46309_RandomTrader", c, "H1", s, m, d, e, px, why))
        s = m + 1
    return out


def X21743(D, c):
    """55 MA（mt5 55MA 21743，H1）：服务器 8–20 点每根开盘，EMA55(中价) 当前根（中价=开盘价）比上一根高 1 点以上 → 买，否则卖；每根都开一张，止损 30、止盈 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = (B["h"] + B["l"]) / 2; E = ema(md, 55); a = 2 / 56
    O = B["o"]; dif = a * (O - lag(E, 1))                     # 第 k 根开盘：MA[0] − MA[1]
    hr = ((B["t"] + SRV) // H) % 24
    ok = (hr >= 8) & (hr < 21) & np.isfinite(dif) & np.isfinite(lag(P, 1))
    d = np.where(dif > lag(P, 1), 1, -1)
    ent = at_open(np.where(ok, d, 0)).astype(int); ent[:60] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 30, 50, 0), 0, c, "mt5_21743_55MA", "H1", overlap=True)


def X74135(D, c):
    """Simple EMA Cross（mt5 74135，H1）：EMA9/EMA21(收盘) 交叉，空仓才开；止损 30 点、止盈 60 点（300/600 是 5 位点）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; f, s_ = ema(B["c"], 9), ema(B["c"], 21)
    up = (lag(f, 1) <= lag(s_, 1)) & (f > s_); dn = (lag(f, 1) >= lag(s_, 1)) & (f < s_)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 30, 60, 0), 0, c, "mt5_74135_EMACross", "H1")


@njit(cache=False)
def _ftbw(o, h, l, first, C, Hb, Lb, jaw, teeth, lips, lipsl, em, eml, P, k0):
    n = len(o); nb = len(first); N = nb * 2 + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    bpos = False; be = 0.0; bsl = 0.0; btp = 0.0; bs0 = 0; bseq = 0
    spos = False; se = 0.0; ssl = 0.0; stp = 0.0; ss0 = 0; sseq = 0
    seq = 0; opb = 0.0; oldopb = 0.0; ops = 0.0; oldops = 0.0
    for k in range(k0, nb):
        j = k - 1; a = first[k]; b = first[k + 1] if k + 1 < nb else n
        pj = P[j]
        if not (np.isfinite(pj) and np.isfinite(jaw[j]) and np.isfinite(lipsl[j]) and np.isfinite(eml[j])): continue
        upfr = Hb[j - 2] > max(Hb[j - 3], Hb[j - 4]) and Hb[j - 2] > max(Hb[j - 1], Hb[j])
        runlow = 1e300
        for m in range(a, b):
            cur = o[m]
            if cur < runlow: runlow = cur
            # ---- 持仓管理：先看新开的那张，动作一次就返回 ----
            order = 0
            if bpos and spos: order = 1 if bseq > sseq else -1
            elif bpos: order = 1
            elif spos: order = -1
            for step in range(2):
                dd = order if step == 0 else -order
                if dd == 0: break
                if dd == 1 and bpos:
                    if C[j] <= jaw[j] or spos:
                        S[cnt] = bs0; M[cnt] = m; Dd[cnt] = 1; E[cnt] = be; X[cnt] = cur; W[cnt] = 0; cnt += 1; bpos = False; break
                    if cur > be:
                        if lips[j] - lipsl[j] > em[j] - eml[j]:
                            if bsl < lips[j]:
                                if lips[j] < cur: bsl = lips[j]
                                break
                        else:
                            if bsl < teeth[j] or lips[j] > teeth[j]:
                                if teeth[j] < cur: bsl = teeth[j]
                                break
                elif dd == -1 and spos:
                    if C[j] >= jaw[j] or bpos:
                        S[cnt] = ss0; M[cnt] = m; Dd[cnt] = -1; E[cnt] = se; X[cnt] = cur; W[cnt] = 0; cnt += 1; spos = False; break
                    if cur < se:
                        if lipsl[j] - lips[j] < eml[j] - em[j]:
                            if ssl > lips[j]:
                                if lips[j] > cur: ssl = lips[j]
                                break
                        elif lipsl[j] - lips[j] > eml[j] - em[j]:
                            if ssl > teeth[j] or lips[j] < teeth[j]:
                                if teeth[j] > cur: ssl = teeth[j]
                                break
            # ---- 进场 ----
            buyex = bpos; sellex = spos
            if upfr and C[j] > teeth[j]: opb = Hb[j - 2] + pj
            if (not buyex) and C[j] > opb and opb != oldopb and abs(opb - lips[j]) < 100 * pj and opb > 0 and C[j] > teeth[j]:
                oldopb = opb; bpos = True; be = cur; bsl = cur - 50 * pj; btp = cur + 50 * pj; bs0 = m; seq += 1; bseq = seq
            dnfr = Lb[j - 2] < min(Lb[j - 3], Lb[j - 4]) and Lb[j - 2] < min(Lb[j], runlow)
            if dnfr and C[j] < teeth[j]: ops = Lb[j - 2] - pj
            if (not sellex) and C[j] < ops and ops != oldops and abs(ops - lips[j]) < 100 * pj and C[j] < teeth[j]:
                oldops = ops; spos = True; se = cur; ssl = cur + 50 * pj; stp = cur - 50 * pj; ss0 = m; seq += 1; sseq = seq
            # ---- 这一分钟内的止损止盈 ----
            if bpos:
                if l[m] <= bsl:
                    S[cnt] = bs0; M[cnt] = m; Dd[cnt] = 1; E[cnt] = be; X[cnt] = bsl if o[m] > bsl else o[m]; W[cnt] = 1; cnt += 1; bpos = False
                elif h[m] >= btp:
                    S[cnt] = bs0; M[cnt] = m; Dd[cnt] = 1; E[cnt] = be; X[cnt] = btp if o[m] < btp else o[m]; W[cnt] = 2; cnt += 1; bpos = False
            if spos:
                if h[m] >= ssl:
                    S[cnt] = ss0; M[cnt] = m; Dd[cnt] = -1; E[cnt] = se; X[cnt] = ssl if o[m] < ssl else o[m]; W[cnt] = 1; cnt += 1; spos = False
                elif l[m] <= stp:
                    S[cnt] = ss0; M[cnt] = m; Dd[cnt] = -1; E[cnt] = se; X[cnt] = stp if o[m] > stp else o[m]; W[cnt] = 2; cnt += 1; spos = False
            if bpos and m - bs0 >= 30 * 1440:
                S[cnt] = bs0; M[cnt] = m; Dd[cnt] = 1; E[cnt] = be; X[cnt] = o[m]; W[cnt] = 0; cnt += 1; bpos = False
            if spos and m - ss0 >= 30 * 1440:
                S[cnt] = ss0; M[cnt] = m; Dd[cnt] = -1; E[cnt] = se; X[cnt] = o[m]; W[cnt] = 0; cnt += 1; spos = False
            if cnt >= N - 4: break
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X17113(D, c):
    """FT BillWillams Trader（mt5 17113，H1）：鳄鱼线(SMA 中价)+分形突破，收盘越过分形 ± 1 点进场，止损止盈各 50 点，收盘穿颚线平，按唇/齿线移动止损。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = (B["h"] + B["l"]) / 2
    jaw = lag(sma(md, 13), 8); teeth = lag(sma(md, 8), 5); lips = lag(sma(md, 5), 3); lipsl = lag(lips, 1)
    em = ema(B["c"], 5); eml = lag(em, 1)
    S, M, Dr, E, X, W = _ftbw(D["o"], D["h"], D["l"], B["first"], B["c"], B["h"], B["l"], jaw, teeth, lips, lipsl, em, eml, P, 30)
    return [rec(D, "mt5_17113_FT_BillWilliams", c, "H1", int(S[i]), int(M[i]), int(Dr[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


@njit(cache=False)
def _absorb(o, h, l, first, Hb, Lb, P, k0, tpp, expm):
    n = len(o); nb = len(first); NO = 32; N = nb * 4 + 10
    S = np.empty(N, np.int64); M = np.empty(N, np.int64); Dd = np.empty(N, np.int64)
    E = np.empty(N); X = np.empty(N); W = np.empty(N, np.int64); cnt = 0
    oa = np.zeros(NO, np.bool_); ot = np.zeros(NO, np.int64); opx = np.zeros(NO); osl = np.zeros(NO); otp = np.zeros(NO); oex = np.zeros(NO, np.int64)
    pa = np.zeros(NO, np.bool_); pd_ = np.zeros(NO, np.int64); pe = np.zeros(NO); psl = np.zeros(NO); ptp = np.zeros(NO); ps0 = np.zeros(NO, np.int64)
    for k in range(k0, nb):
        a = first[k]; b = first[k + 1] if k + 1 < nb else n; pj = P[k - 1]
        H1 = Hb[k - 1]; H2 = Hb[k - 2]; L1 = Lb[k - 1]; L2 = Lb[k - 2]
        mr2 = 1e300
        for q in range(k - 9, k - 2): mr2 = min(mr2, Lb[q])          # 第 k−9..k−3 根
        mr1 = min(mr2, L2)                                              # 第 k−9..k−2 根
        eng2 = H2 > H1 and L2 < L1; eng1 = H1 > H2 and L1 < L2
        runlow = 1e300
        for m in range(a, b):
            cur = o[m]
            if cur < runlow: runlow = cur
            for i in range(NO):
                if oa[i] and oex[i] <= m: oa[i] = False                   # 挂单到期
            pos1 = False; pos2 = False; ord1 = False; ord2 = False
            for i in range(NO):
                if pa[i]:
                    if pd_[i] > 0: pos1 = True
                    else: pos2 = True
                if oa[i]:
                    if ot[i] > 0: ord1 = True
                    else: ord2 = True
            low2 = L2 < runlow and L2 < L1 and L2 <= mr2
            low1 = L1 < runlow and L1 <= mr1
            hi_ = 0.0; lo_ = 0.0; place = False
            if np.isfinite(pj):
                if (not pos1) and (not ord1) and low2 and eng2:
                    hi_ = H2; lo_ = L2; place = True
                elif (not pos2) and (not ord2) and low1 and eng1:
                    hi_ = H1; lo_ = L1; place = True
            if place:
                bp = hi_ + pj; sp = lo_ - pj
                if bp > cur:
                    for i in range(NO):
                        if not oa[i]:
                            oa[i] = True; ot[i] = 1; opx[i] = bp; osl[i] = lo_ - pj; otp[i] = bp + tpp * pj; oex[i] = m + expm; break
                if sp < cur:
                    for i in range(NO):
                        if not oa[i]:
                            oa[i] = True; ot[i] = -1; opx[i] = sp; osl[i] = hi_ + pj; otp[i] = sp - tpp * pj; oex[i] = m + expm; break
            # 已有持仓的止损止盈
            for i in range(NO):
                if not pa[i] or ps0[i] == m: continue
                d = pd_[i]; ex = False; px = 0.0; why = 0
                if d > 0:
                    if l[m] <= psl[i]: ex = True; why = 1; px = psl[i] if o[m] > psl[i] else o[m]
                    elif h[m] >= ptp[i]: ex = True; why = 2; px = ptp[i] if o[m] < ptp[i] else o[m]
                else:
                    if h[m] >= psl[i]: ex = True; why = 1; px = psl[i] if o[m] < psl[i] else o[m]
                    elif l[m] <= ptp[i]: ex = True; why = 2; px = ptp[i] if o[m] > ptp[i] else o[m]
                if not ex and m - ps0[i] >= 30 * 1440: ex = True; why = 0; px = o[m]
                if ex:
                    S[cnt] = ps0[i]; M[cnt] = m; Dd[cnt] = d; E[cnt] = pe[i]; X[cnt] = px; W[cnt] = why; cnt += 1; pa[i] = False
            # 挂单成交：离开盘价近的先成交，一边成交就删掉另一边全部挂单
            while True:
                best = -1; bd = 1e300
                for i in range(NO):
                    if not oa[i]: continue
                    if (ot[i] > 0 and h[m] >= opx[i]) or (ot[i] < 0 and l[m] <= opx[i]):
                        dist = abs(opx[i] - cur)
                        if dist < bd: bd = dist; best = i
                if best < 0: break
                d = ot[best]; oa[best] = False
                e = (opx[best] if cur < opx[best] else cur) if d > 0 else (opx[best] if cur > opx[best] else cur)
                sl = osl[best]; tp = otp[best]
                for i in range(NO):
                    if oa[i] and ot[i] == -d: oa[i] = False
                hit = (l[m] <= sl) if d > 0 else (h[m] >= sl)
                if hit:
                    S[cnt] = m; M[cnt] = m; Dd[cnt] = d; E[cnt] = e; X[cnt] = sl; W[cnt] = 1; cnt += 1
                else:
                    for i in range(NO):
                        if not pa[i]:
                            pa[i] = True; pd_[i] = d; pe[i] = e; psl[i] = sl; ptp[i] = tp; ps0[i] = m; break
            if cnt >= N - 40: break
    return S[:cnt], M[:cnt], Dd[:cnt], E[:cnt], X[:cnt], W[:cnt]


def X20565(D, c):
    """Absorption（mt5 20565，H1）：外包线（吞没）且外包那根是近 10 根最低 → 在外包线高低点外 1 点挂买入止损和卖出止损（8 小时有效，OCO），止损在另一端外 1 点，止盈 10 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    S, M, Dr, E, X, W = _absorb(D["o"], D["h"], D["l"], B["first"], B["h"], B["l"], P, 20, 10.0, 480)
    return [rec(D, "mt5_20565_Absorption", c, "H1", int(S[i]), int(M[i]), int(Dr[i]), E[i], X[i], int(W[i])) for i in range(len(S))]


def X18507(D, c):
    """EveningStar（mt5 18507，H1）：阳线 + 小实体阳线/十字星 + 阴线（第一、三根实体都不小于中间那根）→ 卖，止损 50、止盈 150 点；跳空条件关掉（见规则）。每个信号都开。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    b0 = np.abs(O - C); b1 = lag(b0, 1); b2 = lag(b0, 2)
    sig = (O > C) & (lag(O, 2) < lag(C, 2)) & (b0 >= b1) & (b2 >= b1) & (lag(C, 1) >= lag(O, 1))
    ent = np.where(sig, -1, 0); ent[:20] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 150, 0), 0, c, "mt5_18507_EveningStar", "H1", overlap=True)


@njit(cache=False)
def _sim_nup(o, h, l, s, cap, e, dist, step):
    """空单：进场后止损马上移到 进场价 + dist（止盈被源码改成 0），之后价格 + dist + step < 止损 时止损移到 价格 + dist。"""
    sl = e + dist
    for m in range(s, cap):
        if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
        if l[m] + dist + step < sl: sl = l[m] + dist
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X17794(D, c):
    """NUp1Down（mt5 17794，H1）：3 根依次走高的阳线后出 1 根阴线 → 卖。源码移动止损函数把止盈改成 0、进场后下一笔就把止损拉到价格上方 10 点，之后 10 点移动止损（步长 5）。每个信号都开。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    bull = C > O
    sig = (C < O) & lag(bull, 1).astype(bool) & (lag(C, 1) > lag(C, 2)) & lag(bull, 2).astype(bool) & (lag(C, 2) > lag(C, 3)) & lag(bull, 3).astype(bool)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; n = len(o); out = []
    for j in np.flatnonzero(sig):
        if j < 20 or j + 1 >= len(first) or not np.isfinite(P[j]): continue
        s = first[j + 1]; e = o[s]; p = P[j]
        m, px, why = _sim_nup(o, h, l, s, min(s + MAXHOLD_MIN, n), e, 10 * p, 5 * p)
        out.append(rec(D, "mt5_17794_NUp1Down", c, "H1", int(s), int(m), -1, e, px, why))
    return out


def X21595(D, c):
    """GBP9AM（mt5 21595）：服务器 10:00 在现价 +18 点挂买入止损（止损 现价−22、止盈 现价+40）、−22 点挂卖出止损（止损 现价+18、止盈 现价−40），OCO，18:00 全平。"""
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    day, tod = srv_tod(D)
    st = np.flatnonzero((tod >= 600) & (tod < 660)); st = st[np.r_[True, day[st][1:] != day[st][:-1]]] if len(st) else st
    cl = np.flatnonzero(tod >= 1080); out = []
    for s in st:
        k = np.searchsorted(cl, s)
        if k >= len(cl): break
        cap = int(cl[k])
        if day[cap] != day[s]: continue
        p = P_at(Bh, P, t[s])
        if not np.isfinite(p): continue
        a = o[s]; bs, ss = a + 18 * p, a - 22 * p
        m0, d, e = _pend_pair(o, h, l, s, cap, bs, ss)
        if d == 0: continue
        sl, tp = (a - 22 * p, a + 40 * p) if d > 0 else (a + 18 * p, a - 40 * p)
        m, px, why = sim(o, h, l, m0, cap, d, e, sl, tp, 0.0, 0, True)
        out.append(rec(D, "mt5_21595_GBP9AM", c, "H1", int(m0), int(m), int(d), e, px, why))
    return out


def X17279(D, c):
    """21hour（mt5 17279）：服务器 8:00 和 22:00 在现价 ±5 点挂买入/卖出止损（OCO，止盈 40 点，无止损），21:00 / 23:00 全平全撤。"""
    Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]; o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o)
    day, tod = srv_tod(D); out = []
    for st_, en_ in ((480, 1260), (1320, 1380)):
        st = np.flatnonzero(tod == st_); cl = np.flatnonzero(tod == en_)
        for s in st:
            k = np.searchsorted(cl, s)
            if k >= len(cl): break
            cap = int(cl[k])
            p = P_at(Bh, P, t[s])
            if not np.isfinite(p): continue
            a = o[s]; bs, ss = a + 5 * p, a - 5 * p
            m0, d, e = _pend_pair(o, h, l, s, cap, bs, ss)
            if d == 0: continue
            tp = bs + 40 * p if d > 0 else ss - 40 * p
            m, px, why = sim(o, h, l, m0, cap, d, e, 0.0, tp, 0.0, 0, True)
            out.append(rec(D, "mt5_17279_21hour", c, "H1", int(m0), int(m), int(d), e, px, why))
    out.sort(key=lambda r: r["s"])
    return out


FUNCS = [X59303, X20672, X16885, X21743, X74135, X17113, X20565, X18507, X17794, X21595, X17279]
