# -*- coding: utf-8 -*-
"""第一百二十五轮 第 24 批：list_24.json 里能翻成规则的 EA。规则见 rules_24.md，全部 25 个的去留见 triage_24.json。"""
from eng import *
import numpy as np
import pandas as pd
from numba import njit


# ---------------- 小工具 ----------------
# ---------------- 小工具 ----------------
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def lag(x, k): return sh(np.asarray(x, float), k) if k > 0 else np.asarray(x, float)
def srv_hour(t): return ((np.asarray(t) + SRV) // H) % 24
def srv_dow(t):
    """服务器时间星期几，MQL 口径：0 周日 … 6 周六。"""
    return ((np.asarray(t) + SRV) // DAY + 4) % 7          # 1970-01-01 是周四
def srv_tod_min(t): return ((np.asarray(t) + SRV) % DAY) // MIN


def minute_bar(D, B):
    """每分钟属于 B 的第几根。"""
    return np.searchsorted(B["first"], np.arange(len(D["t"])), "right") - 1


def adx_ema(B, n):
    """MT5 iADX 口径：+DM/−DM 取大者，原始 DI = 100×DM/TR，再做 EMA(n)。返回 (adx, +DI, −DI)。"""
    h, l, c = B["h"], B["l"], B["c"]
    up = np.maximum(np.r_[0, np.diff(h)], 0); dn = np.maximum(np.r_[0, -np.diff(l)], 0)
    pdm = np.where(up > dn, up, 0.0); mdm = np.where(dn > up, dn, 0.0)
    pc = sh(c); trr = np.nanmax(np.vstack([h, pc]), axis=0) - np.nanmin(np.vstack([l, pc]), axis=0)
    pr = np.where(trr > 0, 100 * pdm / np.where(trr > 0, trr, 1), 0.0); mr = np.where(trr > 0, 100 * mdm / np.where(trr > 0, trr, 1), 0.0)
    pdi, mdi = ema(pr, n), ema(mr, n)
    dx = np.where(pdi + mdi > 0, 100 * np.abs(pdi - mdi) / np.where(pdi + mdi > 0, pdi + mdi, 1), 0.0)
    return ema(dx, n), pdi, mdi


@njit(cache=False)
def simg(o, h, l, isb, s, cap, d, e, sl, tp, trm, trail, step, tstart, pcm, first_sl_only):
    """1 分钟逐笔。trm：0 无；1 逐笔 MT5 式（浮盈 > trail+step 且 止损 < 价−(trail+step) → 止损 = 价−trail；step=0 即 MT4 普通移动）；
    2 同 1 但只在新 K 线开盘那一分钟用开盘价做；3 UBS 式（浮盈 ≥ trail+tstart → 新止损 = 价−trail，比旧止损好 step 以上才改）；
    4 只在新 K 线开盘：价−trail−step > 止损 → 止损 = 价−trail（无浮盈条件）。
    pcm ≥ 0：从第 pcm 分钟起价格回到 ≥ 进场价（不亏）就平。返回 (出场分钟, 出场价, 原因)。"""
    for m in range(s, cap):
        first = first_sl_only and m == s
        if d > 0:
            if isb[m] and m > s:
                px = o[m]
                if trm == 2:
                    if px - e > trail + step and sl < px - (trail + step): sl = px - trail
                elif trm == 4:
                    if px - trail - step > sl: sl = px - trail
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or first) else o[m]), 1
            if (not first) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if pcm >= 0 and m >= pcm and h[m] >= e: return m, (o[m] if o[m] >= e else e), 0
            px = h[m]
            if trm == 1:
                if px - e > trail + step and sl < px - (trail + step): sl = px - trail
            elif trm == 3:
                if px - e >= trail + tstart:
                    nw = px - trail
                    if sl <= 0 or nw >= sl + step: sl = nw
        else:
            if isb[m] and m > s:
                px = o[m]
                if trm == 2:
                    if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
                elif trm == 4:
                    if sl <= 0 or px + trail + step < sl: sl = px + trail
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or first) else o[m]), 1
            if (not first) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if pcm >= 0 and m >= pcm and l[m] <= e: return m, (o[m] if o[m] <= e else e), 0
            px = l[m]
            if trm == 1:
                if e - px > trail + step and (sl <= 0 or sl > px + (trail + step)): sl = px + trail
            elif trm == 3:
                if e - px >= trail + tstart:
                    nw = px + trail
                    if sl <= 0 or nw <= sl - step: sl = nw
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def isb_of(D, B):
    x = np.zeros(len(D["o"]), np.bool_); x[B["first"]] = True; return x


def run_g(D, B, ent, ex, par, trm, coin, ea, tf, overlap=False, reent=False, life=0, maxpos=0, gap=False):
    """ent[j]=±1：第 j 根收盘信号，第 j+1 根开盘进。ex[j]=+1/−1：第 j 根收盘平多/平空，下一根开盘平。
    par(j,d,e) → (止损价, 止盈价, trail, step)。reent=True：信号在整根 j+1 内有效，空仓（或未满）就在那一分钟开盘进。
    life>0：持有到第 j+1+life 根开盘平。maxpos>0：同方向最多同时持有几笔（overlap=True 时用）。
    gap=True：信号平仓那一分钟不能再开新单（源码平仓后 return，下一根才开）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); isb = isb_of(D, B)
    if isinstance(ex, tuple): exl, exs = ex
    else: exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    out = []; free_at = 0; ends = {1: [], -1: []}
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        a = first[j + 1]; b = first[j + 2] if j + 2 < nb else n; d = int(ent[j])
        arr = exl if d > 0 else exs; k = np.searchsorted(arr, j + 1)
        capx = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        if life: capx = min(capx, first[j + 1 + life] if j + 1 + life < nb else n)
        s = a
        while s < b:
            if not overlap and s < free_at:
                if not reent: break
                s = free_at
                if s >= b: break
            if maxpos and sum(1 for x in ends[d] if x > s) >= maxpos:
                if not reent: break
                s = min(x for x in ends[d] if x > s)
                continue
            sl, tp, trail, step = par(j, d, o[s])
            if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trail)): break
            cap = min(capx, s + MAXHOLD_MIN, n)
            if cap <= s: break
            m, px, why = simg(o, h, l, isb, s, cap, d, o[s], sl, tp, trm, trail, step, 0.0, -1, False)
            out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
            end = m + 1 if (gap or why != 0) else m; free_at = end; ends[d].append(end)
            if len(ends[d]) > 50: ends[d] = [x for x in ends[d] if x > s]
            if not reent or end <= s or m >= n - 1: break
            s = end
    return out


def parP(P, slp, tpp, trp=0, stp=0):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, trp * p, stp * p
    return f


# ---------------- 各 EA ----------------

# ---------------- 本批额外工具 ----------------
def momentum(x, n):
    """MT4/MT5 iMomentum：100 × x / x[−n]。"""
    return 100 * x / lag(x, n)


def ac_osc(B):
    """iAC：AO = SMA5(中价) − SMA34(中价)，AC = AO − SMA5(AO)。"""
    md = price(B, 4); ao = sma(md, 5) - sma(md, 34); return ao - sma(ao, 5)


def last_closed(Bx, t_end, tfms):
    """在时刻 t_end（毫秒）已收盘的最后一根 Bx 的下标（开盘 ≤ t_end − 周期）；没有则 −1。"""
    return np.searchsorted(Bx["t"], np.asarray(t_end) - tfms, "right") - 1


def pick(x, idx):
    """x[idx]，idx<0 给 nan。"""
    x = np.asarray(x, float); out = np.full(len(idx), np.nan); ok = idx >= 0; out[ok] = x[idx[ok]]; return out


# ---------------- 各 EA ----------------

# ---------------- 本批额外工具 ----------------
def momentum(x, n):
    """MT4/MT5 iMomentum：100 × x / x[−n]。"""
    return 100 * x / lag(x, n)


def ac_osc(B):
    """iAC：AO = SMA5(中价) − SMA34(中价)，AC = AO − SMA5(AO)。"""
    md = price(B, 4); ao = sma(md, 5) - sma(md, 34); return ao - sma(ao, 5)


def last_closed(Bx, t_end, tfms):
    """在时刻 t_end（毫秒）已收盘的最后一根 Bx 的下标（开盘 ≤ t_end − 周期）；没有则 −1。"""
    return np.searchsorted(Bx["t"], np.asarray(t_end) - tfms, "right") - 1


def pick(x, idx):
    """x[idx]，idx<0 给 nan。"""
    x = np.asarray(x, float); out = np.full(len(idx), np.nan); ok = idx >= 0; out[ok] = x[idx[ok]]; return out


@njit(cache=False)
def sim_ais(o, h, l, s, cap, d, e, sl, tp, trl):
    """AIS1 专用：逐分钟，先判止损止盈；再按当分钟的移动距离 trl[m]：有浮盈、未到止盈、价 − trl > 止损 → 止损 = 价 − trl（空单对称）。"""
    for m in range(s, cap):
        if d > 0:
            if l[m] <= sl: return m, (sl if o[m] > sl else o[m]), 1
            if h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            px = h[m]; t_ = trl[m]
            if t_ > 0 and px > e and px < tp and px - t_ > sl: sl = px - t_
        else:
            if h[m] >= sl: return m, (sl if o[m] < sl else o[m]), 1
            if l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            px = l[m]; t_ = trl[m]
            if t_ > 0 and px < e and px > tp and px + t_ < sl: sl = px + t_
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


# ---------------- 各 EA ----------------
def X16686(D, c):
    """DayTrading（mt5 16686，M5）：SAR 刚翻到价格下方 + 动量<100 + MACD(开) 主线<信号 + 随机<35 → 买；对称卖；反向信号平仓；止盈 50、移动 25 点，无止损。"""
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; cl = B["c"]
    m_, s_ = macd(B["o"], 12, 26, 9); st, _ = stoch(B, 5, 3, 3); sar = psar(B["h"], B["l"], 0.02, 0.2); mo = momentum(B["o"], 14)
    buy = (sar <= cl) & (lag(sar, 1) > sar) & (mo < 100) & (m_ < s_) & (st < 35)
    sell = (sar >= cl) & (lag(sar, 1) < sar) & (mo > 100) & (m_ > s_) & (st > 60)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ent[:200] = 0
    ex = (np.flatnonzero(sell), np.flatnonzero(buy))
    return run_g(D, B, ent, ex, parP(P, 0, 50, 25, 0), 1, c, "mt5_16686_DayTrading", "M5", reent=True)


def X22142(D, c):
    """Rollback system（mt5 22142，H1）：服务器 0 点（周一、周五除外）空仓时，看过去 24 根的涨跌和回撤，四条规则顺序判断开仓；止损止盈各 50 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; nb = len(B["t"]); out_ent = np.zeros(nb, int)
    O, Hh, Ll, C = B["o"], B["h"], B["l"], B["c"]
    hr = srv_hour(B["t"]); dw = srv_dow(B["t"])
    hh = pd.Series(Hh).rolling(24).max().to_numpy(); ll = pd.Series(Ll).rolling(24).min().to_numpy()   # 第 j−23..j 根
    for k in range(30, nb):
        if hr[k] != 0 or dw[k] in (1, 5): continue
        j = k - 1; p = P[j]
        if not np.isfinite(p): continue
        oc = O[k - 24] - C[j]; co = C[j] - O[k - 24]; cl_ = C[j] - ll[j]; hc = hh[j] - C[j]
        if oc > 18 * p and cl_ < (20 - 3) * p: out_ent[j] = 1
        elif co > 18 * p and hc > (20 + 3) * p: out_ent[j] = 1
        elif co > 18 * p and hc < (20 - 3) * p: out_ent[j] = -1
        elif oc > 18 * p and cl_ > (20 + 3) * p: out_ent[j] = -1
    return run_book(D, B, out_ent, np.zeros(nb, int), stopsP(P, 50, 50, 0), 0, c, "mt5_22142_RollbackSystem", "H1")


def X19467(D, c):
    """Billy（mt5 19467，图表 H1）：最近 4 根已收盘 H1 的高点和开盘价都依次走低，且 M5、M6 随机指标(5,3,3) 最近两根已收盘都是主线>信号线 → 买；止盈 32 点、无止损，最多 6 笔。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, O = B["h"], B["o"]; tend = B["t"] + H
    dn = (Hh < lag(Hh, 1)) & (lag(Hh, 1) < lag(Hh, 2)) & (lag(Hh, 2) < lag(Hh, 3)) & (O < lag(O, 1)) & (lag(O, 1) < lag(O, 2)) & (lag(O, 2) < lag(O, 3))
    ok = dn.copy()
    for ms in (5 * MIN, 6 * MIN):
        Bx = bars(D, ms); mn, sg = stoch(Bx, 5, 3, 3); i0 = last_closed(Bx, tend, ms); i1 = i0 - 1
        ok &= (pick(mn, i0) > pick(sg, i0)) & (pick(mn, i1) > pick(sg, i1))
    ent = np.where(ok, 1, 0); ent[:30] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 0, 32), 0, c, "mt5_19467_Billy", "H1", overlap=True, maxpos=6)


def X17561(D, c):
    """UmnickTrader（mt5 17561，H1）：上一根 (O+H+L+C)/4 比上次触发价变动 ≥170 点才动作；空仓就按当前方向开仓（亏损后翻方向），止盈止损 = 最近 8 笔的最大浮盈/最大浮亏（加点差修正）的平均，初始各 170 点。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    first = B["first"]; nb = len(first); typ = (B["o"] + B["h"] + B["l"] + B["c"]) / 4
    SB, SP = 170.0, 5.0                                         # StopBase 0.0170 = 170 点，spred 0.0005 = 5 点
    prev = 0.0; dirn = 1; aP = np.zeros(8); aL = np.zeros(8); idx = 0; is_open = False; last = None; pos_end = -1; out = []
    for k in range(20, nb):
        p = P[k - 1]
        if not np.isfinite(p): continue
        if abs(typ[k - 1] - prev) < SB * p: continue
        prev = typ[k - 1]; s = first[k]
        if pos_end > s: continue                                  # 还有持仓
        if is_open:
            r, mfe, mae = last; is_open = False
            if r > 0: aP[idx] = mfe - SP * 3; aL[idx] = SB + SP * 7
            else: aP[idx] = SB - SP * 3; aL[idx] = mae + SP * 7; dirn = -dirn
            idx = (idx + 1) % 8
        lim = aP.sum() / 8 if aP.sum() > SB / 2 else SB
        stp = aL.sum() / 8 if aL.sum() > SB / 2 else SB
        d = dirn; e = o[s]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * stp * p, e + d * lim * p, 0.0, 0, False)
        r_ = rec(D, "mt5_17561_UmnickTrader", c, "H1", s, m, d, e, px, why); out.append(r_)
        hmax = max(h[s:m].max(), px) if m > s else px; lmin = min(l[s:m].min(), px) if m > s else px   # 不含出场那一分钟的极值，出场价本身算进去
        if d > 0: mfe, mae = (hmax - e) / p, (e - lmin) / p
        else: mfe, mae = (e - lmin) / p, (hmax - e) / p
        last = (r_["net"], max(mfe, 0.0), max(mae, 0.0)); is_open = True; pos_end = m + 1
    return out


def X17475(D, c):
    """E-Skoch-Open（mt5 17475，H1，锁仓账户）：收盘[j−2]>收盘[j−1] 且 收盘[j]<收盘[j−1] → 买；收盘[j−2]>收盘[j−1] 且 收盘[j−1]<收盘[j] → 卖；多空各最多 1 笔、可并存；止损 130 止盈 200 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; C = B["c"]
    b = (lag(C, 2) > lag(C, 1)) & (C < lag(C, 1)); s_ = (lag(C, 2) > lag(C, 1)) & (lag(C, 1) < C)
    out = []
    for d, cond in ((1, b), (-1, s_)):
        ent = np.where(cond, d, 0); ent[:20] = 0
        out += run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 130, 200, 0), 0, c, "mt5_17475_ESkochOpen", "H1")
    return sorted(out, key=lambda r: r["s"])


def X20847(D, c):
    """Modified Moving Averages（mt5 20847，H1）：SMA12 右移 6；上一根开在均线上、收在均线下 → 卖（平多），反之买（平空）；止损 10.5、止盈 28.5 点（源码 105/285 是 5 位点）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; mav = lag(sma(B["c"], 12), 5)      # 第 k 根开盘时 ma[0] = SMA12[k−6] = SMA12[j−5]
    O, C = B["o"], B["c"]
    sell = (O > mav) & (C < mav); buy = (O < mav) & (C > mav)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:30] = 0; ex = np.where(sell, 1, np.where(buy, -1, 0))
    return run_g(D, B, ent, ex, parP(P, 10.5, 28.5), 0, c, "mt5_20847_ModifiedMA", "H1", gap=True)


def X22098(D, c, brk=30.0, shf=10.0):
    """Ketty（mt5 22098，图表 H1）：服务器 07:00、08:00 两根 H1 的高低点作通道；09:00–18:00 每分钟（无挂单时）：上一根 H1 最低 < 通道下沿 −30 点 → 在上沿 +10 点挂买入止损；最高 > 上沿 +30 点 → 在下沿 −10 点挂卖出止损；止损 35 止盈 75；18:00 后撤单。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    isb = np.zeros(n, np.bool_); out = []; kb = minute_bar(D, B)
    sd0 = (t[0] + SRV) // DAY + 1; sd1 = (t[-1] + SRV) // DAY
    for sd in range(sd0, sd1 + 1):
        T0 = sd * DAY - SRV
        i7 = np.searchsorted(B["t"], T0 + 7 * H)
        if i7 + 1 >= len(B["t"]) or B["t"][i7] != T0 + 7 * H or B["t"][i7 + 1] != T0 + 8 * H: continue
        mx = max(B["h"][i7], B["h"][i7 + 1]); mn = min(B["l"][i7], B["l"][i7 + 1])
        a = np.searchsorted(t, T0 + 9 * H); bnd = np.searchsorted(t, T0 + 18 * H + 1)        # 可以挂单的分钟：09:00–18:00
        dl = np.searchsorted(t, T0 + 18 * H + MIN)                                           # 18:01 起撤单
        if a >= bnd: continue
        kk = kb[a:bnd] - 1; okk = kk >= 14
        kk2 = np.clip(kk, 0, None); pm = np.where(okk, P[kk2], np.nan)
        sb = okk & (B["l"][kk2] < mn - brk * pm); ss = okk & ~sb & (B["h"][kk2] > mx + brk * pm)
        lvb = mx + shf * pm; lvs = mn - shf * pm
        vb = sb & (lvb > o[a:bnd]); vs = ss & (lvs < o[a:bnd])                               # 买入止损价必须高于现价
        cand = np.flatnonzero(vb | vs); m = a
        while True:
            q = np.searchsorted(cand, m - a)
            if q >= len(cand): break
            m0 = a + cand[q]; d = 1 if vb[cand[q]] else -1; L = lvb[cand[q]] if d > 0 else lvs[cand[q]]; p = pm[cand[q]]
            seg = h[m0:dl] >= L if d > 0 else l[m0:dl] <= L
            if not seg.any(): break                                                         # 到 18:00 后撤单，今天不再有
            mf = m0 + int(np.argmax(seg)); e = max(L, o[mf]) if d > 0 else min(L, o[mf])
            mm, px, why = simg(o, h, l, isb, mf, min(mf + MAXHOLD_MIN, n), d, e, L - d * 35 * p, L + d * 75 * p, 0, 0.0, 0.0, 0.0, -1, True)
            out.append(rec(D, "mt5_22098_Ketty", c, "H1", int(mf), int(mm), d, e, px, why))
            m = mf + 1
            if m >= bnd: break
    return sorted(out, key=lambda r: r["s"])


def X17274(D, c):
    """SimpleTrade（mt5 17274，H1）：新 K 线空仓时 开盘[0] > 开盘[3] → 买，否则卖，止损 120 点；有持仓则在新 K 线开盘全平（本根不再开）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O = B["o"]
    sig = np.where(O > lag(O, 3), 1, -1); sig[:20] = 0
    ent = at_open(sig)
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 120, 0), 0, c, "mt5_17274_SimpleTrade", "H1", life=1, gap=True)


def X17038(D, c):
    """TREND_alexcud v2（mt5 17038，图表 H1）：M15/H1/H4 五条 SMA(5..34) 的方向 + M15/H4 的 AC 打分得 Signal；空仓时 Signal>1 买、Signal<1 卖（照字面，Signal=0/−1 都卖）；持多 Signal<−1 平、持空 Signal>1 平；止损 20 止盈 30 点。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; nb = len(B["t"]); tend = B["t"] + H
    TFs = [(bars(D, 15 * MIN), 15 * MIN), (B, H), (bars(D, 4 * H, SRV), 4 * H)]
    U = []; Dn = []
    for q, (Bx, ms) in enumerate(TFs):
        i1 = last_closed(Bx, tend, ms); u = np.zeros(nb); dd = np.zeros(nb)
        for per in (5, 8, 13, 21, 34):
            m = sma(Bx["c"], per); a = pick(m, i1); b_ = pick(m, i1 - 1)
            u += (a > b_); dd += (a < b_)
        if q != 1:
            ac = ac_osc(Bx); a0, a1, a2, a3 = pick(ac, i1), pick(ac, i1 - 1), pick(ac, i1 - 2), pick(ac, i1 - 3)
            ua = np.zeros(nb); da = np.zeros(nb)
            c1 = ((a1 > a2) & (a2 > a3) & (a0 < 0) & (a0 > a1)) | ((a0 > a1) & (a1 > a2) & (a0 > 0))
            ua[c1] = 3; da[c1] = 0
            c2 = ((a1 < a2) & (a2 < a3) & (a0 > 0) & (a0 < a1)) | ((a0 < a1) & (a1 < a2) & (a0 < 0))
            ua[c2] = 0; da[c2] = 3
            c3 = ((((a1 < a2) | (a2 < a3)) & (a0 < 0) & (a0 > a1)) | ((a0 > a1) & (a1 < a2) & (a0 > 0))) | \
                 ((((a1 > a2) | (a2 > a3)) & (a0 > 0) & (a0 < a1)) | ((a0 < a1) & (a1 > a2) & (a0 < 0)))
            ua[c3] = 0; da[c3] = 0
            u += ua; dd += da
        U.append(u * 12.5); Dn.append(dd * 12.5)
    sig = np.zeros(nb, int)
    sig[(U[0] > 50) & (U[1] > 50) & (U[2] > 50)] = 1
    sig[(Dn[0] > 50) & (Dn[1] > 50) & (Dn[2] > 50)] = -1
    sig[(U[0] >= 75) & (U[1] >= 75) & (U[2] >= 75)] = 2
    sig[(Dn[0] >= 75) & (Dn[1] >= 75) & (Dn[2] >= 75)] = -2
    ent = np.where(sig > 1, 1, np.where(sig < 1, -1, 0)); ent[:24 * 10] = 0
    ex = np.where(sig < -1, 1, np.where(sig > 1, -1, 0))
    return run_g(D, B, ent, ex, parP(P, 20, 30), 0, c, "mt5_17038_TRENDalexcudV2", "H1", gap=True)


def X23628(D, c):
    """Back kick（mt5 23628，H1）：新 K 线开盘时多空都没有持仓 → 同时开一笔多一笔空，各自止损 50 止盈 140 点；两笔都平掉后等下一根新 K 线再开。"""
    o, h, l = D["o"], D["h"], D["l"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    first = B["first"]; nb = len(first); out = []; busy = -1
    for k in range(20, nb):
        s = first[k]
        if s <= busy: continue
        p = P[k - 1]
        if not np.isfinite(p): continue
        e = o[s]; end = s
        for d in (1, -1):
            m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, n), d, e, e - d * 50 * p, e + d * 140 * p, 0.0, 0, False)
            out.append(rec(D, "mt5_23628_BackKick", c, "H1", s, m, d, e, px, why)); end = max(end, m)
        busy = end
    return out


def X20397(D, c):
    """Hans123 Trader v2（mt5 20397，H1）：服务器 06–09 点每根新 K 线（挂单 <5 张时）在最近 80 根（含当前根）最高价挂买入止损、最低价挂卖出止损，当天 23:59 失效；任何一张成交就删掉所有挂单；止损止盈 50，逐笔移动 10 点（步长 5）。"""
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    first = B["first"]; nb = len(first); isb = np.zeros(n, np.bool_); out = []; hr = srv_hour(B["t"])
    h79 = pd.Series(B["h"]).rolling(79).max().to_numpy(); l79 = pd.Series(B["l"]).rolling(79).min().to_numpy()
    day = (B["t"] + SRV) // DAY
    k = 100
    while k < nb:
        if not (6 <= hr[k] < 10): k += 1; continue
        dd = day[k]; T_exp = dd * DAY - SRV + 23 * H + 59 * MIN; mexp = min(np.searchsorted(t, T_exp), n)
        ks = [q for q in range(k, min(k + 4, nb)) if day[q] == dd and 6 <= hr[q] < 10]
        buys = []; sells = []; cnt = 0
        for i, q in enumerate(ks):
            s = first[q]; nxt = first[ks[i + 1]] if i + 1 < len(ks) else mexp
            p = P[q - 1]
            if cnt < 5 and np.isfinite(p) and np.isfinite(h79[q - 1]):
                HH = max(h79[q - 1], o[s]); LL = min(l79[q - 1], o[s])
                if HH > o[s]: buys.append(HH); cnt += 1
                if LL < o[s]: sells.append(LL); cnt += 1
            m = s
            while m < nxt and (buys or sells):
                bl = min(buys) if buys else np.inf; sl_ = max(sells) if sells else -np.inf
                hb = np.flatnonzero(h[m:nxt] >= bl); hs = np.flatnonzero(l[m:nxt] <= sl_)
                ib = hb[0] if len(hb) else 10**9; is_ = hs[0] if len(hs) else 10**9
                if ib == 10**9 and is_ == 10**9: break
                if ib == is_: d = 1 if abs(bl - o[m + ib]) <= abs(o[m + is_] - sl_) else -1
                else: d = 1 if ib < is_ else -1
                mf = m + min(ib, is_); L = bl if d > 0 else sl_; e = max(L, o[mf]) if d > 0 else min(L, o[mf])
                pp = P[np.searchsorted(B["t"], t[mf], "right") - 2]
                mm, px, why = simg(o, h, l, isb, mf, min(mf + MAXHOLD_MIN, n), d, e, L - d * 50 * pp, L + d * 50 * pp, 1, 10 * pp, 5 * pp, 0.0, -1, True)
                out.append(rec(D, "mt5_20397_Hans123v2", c, "H1", int(mf), int(mm), d, e, px, why))
                buys = []; sells = []; cnt = 0; m = mf + 1                      # 成交即删除全部挂单
        k = (ks[-1] + 1) if ks else k + 1
    return sorted(out, key=lambda r: r["s"])


def X23108(D, c):
    """E-Friday（mt5 23108，H1）：服务器 05:00–10:59、周五除外，空仓随时开：刚收盘那根阴线 → 买、阳线 → 卖（源码读当前未收盘那根，挪一根）；止损止盈 50，逐笔移动 5 点（步长 5）；源码的 10 点后平仓写在 return 之后，永不执行（照字面不平）。"""
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; O, C = B["o"], B["c"]
    hn = np.r_[srv_hour(B["t"])[1:], -1]; dn = np.r_[srv_dow(B["t"])[1:], -1]         # 第 j+1 根的服务器时间
    okt = (hn >= 5) & (hn <= 10) & (dn != 5)
    ent = np.where(okt & (O > C), 1, np.where(okt & (O < C), -1, 0)); ent[:20] = 0
    return run_g(D, B, ent, np.zeros_like(ent), parP(P, 50, 50, 5, 5), 1, c, "mt5_23108_EFriday", "H1", reent=True)


def X19977(D, c):
    """MACDSimpleReshetov（mt5 19977，H1）：MACD(11,13,10)；空仓时 主线、信号同号且 主线>0 且 主线>信号 → 买，主线<0 且 主线<信号 → 卖；持多主线<0 平、持空主线>0 平；无止损止盈。"""
    B = bars(D, H); m_, s_ = macd(B["c"], 11, 13, 10)
    same = m_ * s_ > 0
    ent = np.where(same & (m_ > 0) & (m_ > s_), 1, np.where(same & (m_ < 0) & (m_ < s_), -1, 0)); ent[:40] = 0
    ex = np.where(m_ < 0, 1, np.where(m_ > 0, -1, 0))
    return run_g(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0, 0.0), 0, c, "mt5_19977_MACDSimpleReshetov", "H1", gap=True)


FUNCS = [X16686, X22142, X19467, X17561, X17475, X20847, X22098, X17274, X17038, X23628, X20397, X23108, X19977]
