# -*- coding: utf-8 -*-
"""第 58 批：list_58.json 里 30 个 EA 的回测函数（含它们用到的自定义指标）。规则见 rules_58.md，去留见 triage_58.json。
Kositsin 的 Exp_ 系列按 TradeAlgorithms 净额账户写（exp_net）；平滑库用 smooth.py（SM.xma / SM.t3 / SM.ama / SM.fatl ...），不自己重写。
通用工具（stopsP、run_book2、tf_bars、tf_points、exp_net、slope_net、cross_net、arrows_net、x2_net、rsi_mt5、cci_mt5）照抄第 44 批，
Bezier 照抄第 32 批，UltraFatl 照抄第 39 批，保持各批一致。"""
from smooth import *          # 先导入 smooth，再导入 eng，让 eng 的 sma/ema 等同名函数生效；smooth 的平滑用 SM.xxx 调
import smooth as SM
from eng import *
import numpy as np
import pandas as pd
from numba import njit
from math import comb


# =====================================================================================
# 小工具
# =====================================================================================
def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def nz(x): return np.nan_to_num(np.asarray(x, float), nan=0.0)
def rmax(x, n): return pd.Series(x).rolling(n, min_periods=1).max().to_numpy()
def rmin(x, n): return pd.Series(x).rolling(n, min_periods=1).min().to_numpy()
def shf(x, k=1): return sh(np.asarray(x, float), k)


def srv_hm(t):
    """服务器时间（UTC+2）一天里的分钟数。"""
    return ((np.asarray(t) + SRV) // MIN) % 1440


def srv_dow(t):
    """服务器时间的星期几（0 = 周日 … 6 = 周六；1970-01-01 是周四）。"""
    return ((np.asarray(t) + SRV) // DAY + 4) % 7


def run_book2(D, B, ent, exl, exs, stops, mode, coin, ea, tf, maxhold=MAXHOLD_MIN, overlap=False, noreverse=False):
    """同 eng.run_book，但平多 exl / 平空 exs 是两个独立的布尔数组（同一根可能同时平多和平空）。
    第 j 根收盘出信号，第 j+1 根开盘先平后开（平仓那一分钟可以进新单）；noreverse=True：信号平仓那一笔报价不再开新单。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if not overlap and s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp, trl = stops(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(trl)): continue
        m, px, why = sim(o, h, l, s, cap, d, o[s], sl, tp, trl, mode, False)
        out.append(rec(D, ea, coin, tf, s, m, d, o[s], px, why))
        free_at = m + 1 if (why != 0 or noreverse) else m
    return out


TFMS = {"M30": 30 * MIN, "H1": H, "H2": 2 * H, "H4": 4 * H, "H6": 6 * H, "H8": 8 * H, "H12": 12 * H}


def tf_bars(D, tf):
    """M30/H1/H4 照统一做法；H2/H6/H8/H12（MT5 按服务器零点对齐）用 bars(D, k·H, SRV)。"""
    if tf in ("H2", "H6", "H8", "H12"):
        return bars(D, TFMS[tf], SRV)
    return bars(D, TFMS[tf])


def tf_points(D, B, tf):
    """1 点（4 位点）在周期 tf 上的价格：M30/H1/H4 = ATR14/PTS；H2/H6/H8/H12 没有 PTS，
    用该 K 线收盘时刻之前最后一根已收盘 H4 的 ATR14/25（第 36 批起的统一做法）。"""
    if tf in PTS:
        return atr(B, 14) / PTS[tf]
    B4 = bars(D, 4 * H); P4 = atr(B4, 14) / PTS["H4"]
    idx = np.searchsorted(B4["t"] + 4 * H, B["t"] + TFMS[tf], "right") - 1
    return np.where(idx >= 0, P4[np.clip(idx, 0, None)], np.nan)


def _tf(D, tf):
    B = tf_bars(D, tf); return B, tf_points(D, B, tf)


def exp_net(D, B, bo, bc, so, sc, P, slp, tpp, c, ea, tf, warm, maxhold=MAXHOLD_MIN):
    """Exp_ 系列净额账户：bo 开多、bc 平多、so 开空、sc 平空（第 j 根收盘的标志，j+1 开盘先平后开）。
    同向已有持仓不再开；反向持仓没被平掉时不开。止损止盈 = slp/tpp 个 4 位点（StopLoss_/TakeProfit_ ÷10）。"""
    bo = np.asarray(bo, bool).copy(); so = np.asarray(so, bool).copy()
    bc = np.asarray(bc, bool).copy(); sc = np.asarray(sc, bool).copy()
    for a in (bo, so, bc, sc): a[:warm] = False
    ent = np.where(bo, 1, np.where(so, -1, 0))
    return run_book2(D, B, ent, bc, sc, stopsP(P, slp, tpp, 0), 0, c, ea, tf, maxhold=maxhold)


def slope_net(D, B, v, P, c, ea, tf, warm, strict_prev=True, slp=100, tpp=200):
    """X2MA 型（CopyBuffer 3 根）：v[j] > v[j−1] → 平空，且 v[j−1] 比 v[j−2] 低（strict_prev=True：<；否则 ≤）→ 开多；
    v[j] < v[j−1] → 平多，且 v[j−1] 比 v[j−2] 高 → 开空。"""
    v0, v1, v2 = sh(v, 2), sh(v, 1), v
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        if strict_prev:
            bo = rise & (v0 > v1); so = fall & (v0 < v1)
        else:
            bo = rise & (v0 >= v1); so = fall & (v0 <= v1)
    return exp_net(D, B, bo, fall, so, rise, P, slp, tpp, c, ea, tf, warm)


def cross_net(D, B, ind, sig, P, c, ea, tf, warm):
    """主线/信号线型：ind[j] > sig[j] → 平空，且 ind[j−1] ≤ sig[j−1] → 开多；反之对称。"""
    with np.errstate(invalid="ignore"):
        up = ind > sig; dn = ind < sig
        bo = up & (sh(ind) <= sh(sig)); so = dn & (sh(ind) >= sh(sig))
    return exp_net(D, B, bo, dn, so, up, P, 100, 200, c, ea, tf, warm)


def level_net(D, B, v, up_lv, dn_lv, P, c, ea, tf, warm):
    """突破型（CopyBuffer 2 根）：v[j] > up_lv → 平空，且 v[j−1] ≤ up_lv → 开多；v[j] < dn_lv → 平多，且 v[j−1] ≥ dn_lv → 开空。"""
    pv = shf(v)
    with np.errstate(invalid="ignore"):
        up = v > up_lv; dn = v < dn_lv
        bo = up & (pv <= up_lv); so = dn & (pv >= dn_lv)
    return exp_net(D, B, bo, dn, so, up, P, 100, 200, c, ea, tf, warm)


def arrow_close(up, dn):
    """Exp_ 箭头类 EA 的平仓标志：本根有买箭头 → 平空，有卖箭头 → 平多；本根没箭头时往前找最近一根有箭头的
    （同一根两种箭头时先看买箭头），按它的方向平反向仓。返回 (平多, 平空)。"""
    up = np.asarray(up, bool); dn = np.asarray(dn, bool)
    cur = np.where(up, 1, np.where(dn, -1, 0)).astype(float)
    s = pd.Series(np.where(cur != 0, cur, np.nan)).ffill().shift(1).to_numpy()
    none = ~up & ~dn
    exl = dn | (none & (s == -1)); exs = up | (none & (s == 1))
    return exl, exs


def arrows_net(D, B, up, dn, P, c, ea, tf, warm):
    """箭头型 Exp_：买箭头 → 开多并平空，卖箭头 → 开空并平多；本根没箭头按最近一个箭头平反向。"""
    exl, exs = arrow_close(up, dn)
    return exp_net(D, B, up, exl, dn, exs, P, 100, 200, c, ea, tf, warm)


def htf_map(Bs, tfs, Bb, tfb):
    """小周期第 j 根收盘时刻，大周期最后一根已收盘 K 线的下标（没有为 −1）。"""
    return np.searchsorted(Bb["t"] + TFMS[tfb], Bs["t"] + TFMS[tfs], "right") - 1


def x2_net(D, Bs, trend, bo_raw, so_raw, P, c, ea, tf, warm):
    """*_X2 EA：大周期趋势 Trend（+1/−1/0）+ 小周期信号。Trend<0 → 平多，且小周期刚转空 → 开空；
    Trend>0 → 平空，且小周期刚转多 → 开多；Trend=0 什么都不做。"""
    with np.errstate(invalid="ignore"):
        bo = (trend > 0) & bo_raw; so = (trend < 0) & so_raw
    return exp_net(D, Bs, bo, trend < 0, so, trend > 0, P, 100, 200, c, ea, tf, warm)


def PS(B, ipc):
    """Kositsin PriceSeries（1 收 2 开 3 高 4 低 5 中 6 典型 7 加权 ...）。MQL5 ENUM_APPLIED_PRICE 的 PRICE_CLOSE..PRICE_WEIGHTED 也是 1..7。"""
    return SM.price_series(ipc, B["o"], B["h"], B["l"], B["c"]).astype(float)


# =====================================================================================
# 带「只在 K 线开盘改止损」的模拟（Master_MM_Droid、FarhadCrab1 用）
# =====================================================================================
@njit(cache=False)
def sim_bo(o, h, l, s, cap, d, e, sl, tp, first, b0, T, S, mode, skip_first):
    """从第 s 分钟开始管理一笔价格为 e 的单；第 b0 根及以后每根 K 线开盘那一分钟（first[b]）按开盘价改止损：
    mode 0（FarhadCrab1）：浮盈 > T+S 且止损落后 > T+S → 止损 = 价 − T；
    mode 1（Master_MM_Droid）：价 − T > 止损 + S（空单 价 + T < 止损 − S）→ 止损 = 价 − T（不要求浮盈）。
    skip_first：挂单成交那一分钟只认止损。返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    nb = len(first); bi = b0
    for m in range(s, cap):
        if T > 0 and bi < nb and m == first[bi]:
            px = o[m]
            if mode == 0:
                if d > 0 and px - e > T + S and sl < px - (T + S): sl = px - T
                if d < 0 and e - px > T + S and (sl <= 0 or sl > px + (T + S)): sl = px + T
            else:
                if d > 0 and px - T > sl + S: sl = px - T
                if d < 0 and sl > 0 and px + T < sl - S: sl = px + T
            bi += 1
        fst = skip_first and m == s
        if d > 0:
            if sl > 0 and l[m] <= sl: return m, (sl if (o[m] > sl or fst) else o[m]), 1
            if (not fst) and tp > 0 and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
        else:
            if sl > 0 and h[m] >= sl: return m, (sl if (o[m] < sl or fst) else o[m]), 1
            if (not fst) and tp > 0 and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def book_bo(D, B, ent, exl, exs, stopf, T, S, mode, c, ea, tf, maxhold=MAXHOLD_MIN):
    """单仓账本（同 run_book2），出场用 sim_bo：进场那根开盘不改止损，从下一根开盘起按 mode 改。
    stopf(j, d, e) → (止损价, 止盈价)；T、S 是数组（按信号那根 j 取）。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first); n = len(o); out = []; free_at = 0
    il = np.flatnonzero(exl); isx = np.flatnonzero(exs)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j]); arr = il if d > 0 else isx; k = np.searchsorted(arr, j + 1)
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else n
        cap = min(cap, s + maxhold, n)
        if cap <= s: continue
        sl, tp = stopf(j, d, o[s])
        if not (np.isfinite(sl) and np.isfinite(tp) and np.isfinite(T[j]) and np.isfinite(S[j])): continue
        m, px, why = sim_bo(o, h, l, s, cap, d, o[s], sl, tp, first, j + 2, T[j], S[j], mode, False)
        out.append(rec(D, ea, c, tf, s, m, d, o[s], px, why)); free_at = m if why == 0 else m + 1
    return out


def first_touch(h, l, a, b, level, d):
    """[a, b) 分钟里价格第一次碰到 level 的分钟（多：最高 ≥ level；空：最低 ≤ level），没有返回 −1。"""
    if b <= a: return -1
    seg = (h[a:b] >= level) if d > 0 else (l[a:b] <= level)
    k = int(np.argmax(seg))
    return a + k if seg[k] else -1


# =====================================================================================
# MT5 口径的内置指标（照第 44 批）
# =====================================================================================
@njit(cache=False)
def rsi_mt5(x, n):
    """MT5 RSI.mq5：前 n 个差值简单平均起步，之后 Wilder 平滑；第 n 根之前为 0。"""
    m = len(x); out = np.zeros(m); pos = 0.0; neg = 0.0
    if m <= n: return out
    sp = 0.0; sn = 0.0
    for i in range(1, n + 1):
        d = x[i] - x[i - 1]
        if d > 0: sp += d
        else: sn -= d
    pos = sp / n; neg = sn / n
    out[n] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    for i in range(n + 1, m):
        d = x[i] - x[i - 1]
        pos = (pos * (n - 1) + (d if d > 0 else 0.0)) / n
        neg = (neg * (n - 1) + (-d if d < 0 else 0.0)) / n
        out[i] = 100 - 100 / (1 + pos / neg) if neg != 0 else (100.0 if pos != 0 else 50.0)
    return out


def cci_mt5(p, n):
    """MT5 CCI.mq5（指定价格）：SP = SMA(n)，D = Σ|p − SP|×0.015/n，CCI = (p − SP)/D，D=0 时 0；前 n−1 根为 0。"""
    p = np.asarray(p, float); sp = sma(p, n)
    md = pd.Series(p).rolling(n).apply(lambda v: np.abs(v - v.mean()).sum(), raw=True).to_numpy() * 0.015 / n
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(md != 0, (p - sp) / md, 0.0)
    out[:n - 1] = 0.0
    return out


def smma_mt5(x, n):
    """MT5 MovingAverages SmoothedMA：第 n−1 根 = 前 n 个的简单平均，之后 (prev·(n−1) + x)/n；之前为 NaN。"""
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if len(x) < n: return out
    out[n - 1:] = pd.Series(np.r_[x[:n].mean(), x[n:]]).ewm(alpha=1.0 / n, adjust=False).mean().to_numpy()
    return out


def ao_mt5(B):
    """MT5 iAO = SMA5(中价) − SMA34(中价)，第 33 根起有值。"""
    md = (B["h"] + B["l"]) / 2.0
    return sma(md, 5) - sma(md, 34)


def ac_mt5(B):
    """MT5 iAC = AO − SMA5(AO)，第 37 根起有值。"""
    ao = ao_mt5(B); return ao - sma(ao, 5)


# =====================================================================================
# 指标 1：Color3rdGenXMA（1648）
# =====================================================================================
def ind_color3rdgenxma(B, method=1, XLength=50, XPhase=15, ipc=6):
    """3rdGenXMA：SLength = 2·50 = 100，Lambda = 2，Alpha = 2·99/98；x1 = EMA100(典型价)（begin 0），
    x2 = EMA50(x1)（begin = GetStartBars(EMA,100) = 0）；线 = (Alpha+1)·x1 − Alpha·x2。
    颜色（从第 min_rates_total = 0+0+2 根起）：线上升 2、下降 0、持平 1。"""
    p = PS(B, ipc); SL_ = 2 * XLength; lam = SL_ / XLength; alpha = lam * (SL_ - 1) / (SL_ - lam)
    mr = SM.get_start_bars(method, SL_, XPhase)
    x1 = SM.xma(method, p, SL_, XPhase, begin=0)
    x2 = SM.xma(method, nz(x1), XLength, XPhase, begin=mr)
    line = (alpha + 1) * x1 - alpha * x2
    pl = shf(line)
    with np.errstate(invalid="ignore"):
        col = np.where(pl < line, 2.0, np.where(pl > line, 0.0, 1.0))
    col[~(np.isfinite(line) & np.isfinite(pl))] = np.nan
    col[:mr + SM.get_start_bars(method, XLength, XPhase) + 2] = np.nan
    return col


# =====================================================================================
# 指标 2：VininI_Trend（1365）
# =====================================================================================
def ind_vinini_trend(B, m1=0, L1=3, ph1=15, step=10, cnt=10, m2=4, L2=20, ph2=100, ipc=1):
    """10 条 SMA（周期 3、13、…、93，begin 0）：收盘 > 均线记 +1，否则 −1（均线还没值时当 −1，同源码 EMPTY_VALUE 比较）；
    res = 100·sum/10（整数除法，这里正好整除）；再 JJMA(20, 相位 100)，begin = GetStartBars(SMA,93) = 93。"""
    p = PS(B, ipc); c = B["c"].astype(float); s = np.zeros(len(c))
    for k in range(cnt):
        v = SM.xma(m1, p, L1 + k * step, ph1, begin=0)
        with np.errstate(invalid="ignore"):
            s += np.where(c > v, 1.0, -1.0)
    res = np.trunc(100.0 * s / cnt)
    mr = SM.get_start_bars(m1, L1 + step * (cnt - 1), ph1)
    return SM.xma(m2, res, L2, ph2, begin=mr)


# =====================================================================================
# 指标 3：EF_distance + Flat-Trend（1389）
# =====================================================================================
@njit(cache=False)
def _ef_k(p, L, pw):
    """EF_distance.mq5：Res[本根] = Σ_{i<L} |p − p[−i]|^pw（环形缓冲 Count，Recount_ArrayZeroPos 照搬，static count 从 1 起）；
    线 = Σ_{i<L} Res[i 根前]·p[−i] / Σ Res[i 根前]（分母 0 时为 0）。从第 L 根起有值；早于第 L 根的 Res 为 0。"""
    n = len(p); out = np.full(n, np.nan); Res = np.zeros(L); Co = np.zeros(L, np.int64); count = 1
    for bar in range(L, n):
        r = 0.0
        for i in range(L):
            r += abs((p[bar] - p[bar - i]) ** pw)
        Res[Co[0]] = r
        norm = 0.0; val = 0.0
        for i in range(L):
            norm += Res[Co[i]]; val += Res[Co[i]] * p[bar - i]
        out[bar] = val / norm if norm != 0 else 0.0
        count -= 1
        if count < 0: count = L - 1
        for i in range(L):
            v = i + count
            if v > L - 1: v -= L
            Co[i] = v
    return out


def ind_ef_distance(B, L=10, pw=2.0, ipc=1):
    return _ef_k(PS(B, ipc), int(L), float(pw))


def ind_flat_trend(B, sd_n=20, sd_m=3, sd_l=5, sd_ph=15, atr_n=20, atr_m=3, atr_l=5, atr_ph=15):
    """Flat-Trend.mq5 缓冲 0（= res+1）：MT5 iATR(20)、iStdDev(20, SMA, 收盘)（源码 StdDev 也用 ATRPeriod，默认都是 20），
    各用 LWMA5 平滑（begin 20）；两条都比上一根低 → res 1，都比上一根高 → res 2，否则 0。"""
    a = atr(B, atr_n); s = pd.Series(B["c"]).rolling(atr_n).std(ddof=0).to_numpy()
    xa = SM.xma(atr_m, nz(a), atr_l, atr_ph, begin=atr_n)
    xs = SM.xma(sd_m, nz(s), sd_l, sd_ph, begin=sd_n)
    pa, ps_ = shf(xa), shf(xs)
    with np.errstate(invalid="ignore"):
        res = np.where((pa > xa) & (ps_ > xs), 1.0, np.where((pa < xa) & (ps_ < xs), 2.0, 0.0))
    return res + 1.0


# =====================================================================================
# 指标 4：Bezier（1073，照抄第 32 批）
# =====================================================================================
def ind_bezier(B, BPeriod=8, T=0.5):
    """Bezier.mq5：加权价 (2C+H+L)/4 的 8 阶 Bernstein 加权和 Σ C(8,i) t^i (1−t)^(8−i) p[−i]，t = 0.5。"""
    p = (2 * B["c"] + B["h"] + B["l"]) / 4.0; r = np.zeros(len(p))
    for i in range(BPeriod + 1):
        r = r + nz(sh(p, i)) * comb(BPeriod, i) * T ** i * (1 - T) ** (BPeriod - i)
    r[:BPeriod + 1] = np.nan
    return r


# =====================================================================================
# 指标 5：RD-TrendTrigger（1409）
# =====================================================================================
def ind_rd_trendtrigger(B, Regress=15, T3Length=5, T3Phase=70):
    """HHr = 最近 15 根最高，HHo = 再往前 15 根最高；LLr、LLo 同理。BuyPower = HHr − LLo，SellPower = HHo − LLr，
    TTF = (Buy − Sell)/(0.5·(Buy+Sell))·100；再 T3(5, 曲率 70)。源码第一次计算从正序第 32 根开始（begin 名义上是 30），
    这里 T3 从第 32 根初始化。"""
    h = B["h"].astype(float); l = B["l"].astype(float); R = Regress
    hr = pd.Series(h).rolling(R).max().to_numpy(); lr = pd.Series(l).rolling(R).min().to_numpy()
    ho = shf(hr, R); lo = shf(lr, R)
    bp = hr - lo; sp = ho - lr; rs = bp + sp
    with np.errstate(invalid="ignore", divide="ignore"):
        ttf = np.where(rs != 0, (bp - sp) / (0.5 * rs) * 100.0, 0.0)
    st = 2 * R + 2
    ttf[:st] = np.nan
    return SM.t3(ttf, T3Length, T3Phase, begin=st)


# =====================================================================================
# 指标 6：ColorCoppock（1483）
# =====================================================================================
def ind_color_coppock(B, r1=14, r2=10, m=3, n=12, ph=100, ipc=1):
    """ROCSum = (p − p[−14])/p[−14] + (p − p[−10])/p[−10]（从第 14 根起），再 LWMA12（begin 14）。"""
    p = PS(B, ipc)
    with np.errstate(invalid="ignore", divide="ignore"):
        roc = (p - shf(p, r1)) / shf(p, r1) + (p - shf(p, r2)) / shf(p, r2)
    st = max(r1, r2); roc[:st] = np.nan
    return SM.xma(m, roc, n, ph, begin=st)


# =====================================================================================
# 指标 7：T3_TRIX（2156）
# =====================================================================================
def ind_t3_trix(B, m=7, L1=10, L2=18, ph=70, ipc=1):
    """快线 xf = T3(10, 曲率 70)（begin 1），缓冲 2 = (xf − 前 xf)/前 xf，第 1 根的「前值」是第 0 根价格。返回 (快 TRIX, 慢 TRIX)。"""
    p = PS(B, ipc)
    out = []
    for L in (L1, L2):
        x = SM.xma(m, p, L, ph, begin=1); x[0] = p[0]
        px = shf(x)
        with np.errstate(invalid="ignore", divide="ignore"):
            t = np.where(px != 0, (x - px) / px, 0.0)
        t[0] = np.nan
        out.append(t)
    return out[0], out[1]


# =====================================================================================
# 指标 8：IBS_RSI_CCI_v4（17692）
# =====================================================================================
@njit(cache=False)
def _ibs_line_k(E1, porog):
    """台阶线：E0 = 上一根值（第 0 根为 0）；|E1 − E0| > porog 时 E0 = E1 ∓ porog。"""
    n = len(E1); up = np.zeros(n)
    for i in range(1, n):
        e0 = up[i - 1]; r = E1[i] - e0
        if abs(r) > porog:
            if r > 0: e0 = E1[i] - porog
            if r < 0: e0 = E1[i] + porog
        up[i] = e0
    return up


def ind_ibs_rsi_cci(B, ibs_n=5, rsi_n=14, cci_n=14, porog=50, rng=25, smooth_n=3):
    """IBS = (C − L)/max(H − L, Point) 的 SMA5（begin 1）；RSI(14, 收)、CCI(14, 中价) 为 MT5 内置；
    E1 = [(IBS−0.5)·100·7 + CCI + (RSI−50)·9]/3（三个系数 −1 再乘 posit=−1 抵消）；主线 = 台阶线（门限 50）；
    信号线 = [SMA3(主线 25 根最高) + SMA3(主线 25 根最低)]/2（begin 1+44=45）。返回 (主线, 信号线)。"""
    h, l, c = B["h"].astype(float), B["l"].astype(float), B["c"].astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        ibs = np.where(h > l, (c - l) / (h - l), 0.0)
    xi = SM.sma(ibs, ibs_n, begin=1)
    r = rsi_mt5(c, rsi_n); cc = cci_mt5((h + l) / 2.0, cci_n)
    E1 = ((nz(xi) - 0.5) * 100.0 * 7.0 + cc + (r - 50.0) * 9.0) / 3.0
    E1[0] = 0.0
    up = _ibs_line_k(E1, float(porog))
    e3 = rmax(up, rng); e4 = rmin(up, rng)
    mr = 1 + max(cci_n, rsi_n) + ibs_n + rng
    e5 = SM.sma(e3, smooth_n, begin=mr); e6 = SM.sma(e4, smooth_n, begin=mr)
    return up, (e5 + e6) / 2.0


# =====================================================================================
# 指标 9：ColorMomentum_AMA（1348）
# =====================================================================================
def ind_momentum_ama(B, n=8, ama_n=9, fast=2, slow=30, G=2.0, ipc=1):
    """Momentum = p − p[−8]（begin 0）；AMA(9, 快 2, 慢 30, 指数 2)（begin 9），缓冲 4。"""
    mom = SM.momentum(PS(B, ipc), n, begin=0)
    return SM.ama(nz(mom), ama_n, fast, slow, G, begin=n + 1)


# =====================================================================================
# 指标 10：BlauCMomentum（1935）、BlauCMI（1933）、BlauTStochI（2009）、BlauHLM（2423）
# =====================================================================================
def _xma3(x, m, L1, L2, L3, ph, b1):
    g1 = SM.get_start_bars(m, L1, ph); g2 = SM.get_start_bars(m, L2, ph)
    a = SM.xma(m, x, L1, ph, begin=b1)
    b = SM.xma(m, nz(a), L2, ph, begin=b1 + g1)
    return SM.xma(m, nz(b), L3, ph, begin=b1 + g1 + g2)


def ind_blau_cmomentum(B, m=1, XL=1, L1=20, L2=5, L3=3, ph=15):
    """Mom = 收 − 开[−(XL−1)]（XL=1：本根收 − 本根开），三重 EMA 20/5/3（begin 0），×100/Point（缩放不影响）。"""
    o = B["o"].astype(float); c = B["c"].astype(float)
    mom = c - shf(o, XL - 1) if XL > 1 else c - o
    return 100.0 * _xma3(mom, m, L1, L2, L3, ph, XL - 1)


def ind_blau_cmi(B, m=1, XL=1, L1=20, L2=5, L3=3, ph=15):
    """CMI = 100·EEE(Mom)/EEE(|Mom|)，Mom 同上，三重 EMA 20/5/3；分母 0 时 0。"""
    o = B["o"].astype(float); c = B["c"].astype(float)
    mom = c - shf(o, XL - 1) if XL > 1 else c - o
    a = _xma3(mom, m, L1, L2, L3, ph, XL - 1); b = _xma3(np.abs(mom), m, L1, L2, L3, ph, XL - 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b != 0, 100.0 * a / b, 0.0)


def ind_blau_tstochi(B, m=1, XL=20, L1=5, L2=8, L3=3, ph=15, ipc=1):
    """Stoch = p − 20 根最低，Range = 20 根最高 − 最低，各三重 EMA（5/8/3，EA 传的参数），begin 20；
    值 = 100·EEE(Stoch)/EEE(Range) − 50（分母 0 时 0）。"""
    p = PS(B, ipc); hh = rmax(B["h"], XL); ll = rmin(B["l"], XL)
    a = _xma3(p - ll, m, L1, L2, L3, ph, XL); b = _xma3(hh - ll, m, L1, L2, L3, ph, XL)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(b != 0, 100.0 * a / b - 50.0, 0.0)


def ind_blau_hlm(B, m=1, XL=2, L1=20, L2=5, L3=3, ph=15):
    """HMU = max(H − H[−(XL−1)], 0)，LMD = max(L[−(XL−1)] − L, 0)，HLM = HMU − LMD；三重 EMA 20/5/3（begin 2），缓冲 2。"""
    h = B["h"].astype(float); l = B["l"].astype(float); k = XL - 1
    hmu = np.maximum(h - shf(h, k), 0.0); lmd = np.maximum(-(l - shf(l, k)), 0.0)
    hlm = hmu - lmd; hlm[:XL] = np.nan
    return _xma3(hlm, m, L1, L2, L3, ph, XL)


# =====================================================================================
# 指标 11：TSI_CCI（11216）
# =====================================================================================
def ind_tsi_cci(B, m=1, cci_n=15, mom_n=1, L1=5, L2=8, L3=10, ph=15):
    """CCI(15, 收) 的 1 期动量 mtm（begin 15）；TSI = 100·EE(mtm)/EE(|mtm|)（EMA 5、8，begin 16、16），
    信号线 = EMA10(TSI)（begin 16）；TSI 或信号为 0 时改成 1e−9。返回 (TSI, 信号线)。"""
    cc = cci_mt5(B["c"].astype(float), cci_n)
    mtm = SM.momentum(cc, mom_n, begin=cci_n)
    b2 = cci_n + mom_n; g1 = SM.get_start_bars(m, L1, ph); g2 = SM.get_start_bars(m, L2, ph)
    a1 = SM.xma(m, nz(mtm), L1, ph, begin=b2); a2 = SM.xma(m, np.abs(nz(mtm)), L1, ph, begin=b2)
    b1_ = SM.xma(m, nz(a1), L2, ph, begin=b2 + g1); bb2 = SM.xma(m, nz(a2), L2, ph, begin=b2 + g1)
    with np.errstate(invalid="ignore", divide="ignore"):
        tsi = np.where(bb2 != 0, 100.0 * b1_ / bb2, 0.0)
    tsi = np.where(tsi == 0, 1e-9, tsi); tsi[~np.isfinite(b1_)] = np.nan
    sig = SM.xma(m, nz(tsi), L3, ph, begin=b2 + g1 + g2)
    sig = np.where(sig == 0, 1e-9, sig)
    return tsi, sig


# =====================================================================================
# 指标 12：OsHMA（1335）
# =====================================================================================
def ind_oshma(B, fast=13, slow=26):
    """HMA(n) = LWMA_{⌊√n⌋}(2·LWMA_{⌊n/2⌋} − LWMA_n)（收盘，begin 0；第三级 begin = n+1）；OsHMA = HMA13 − HMA26。"""
    c = B["c"].astype(float)

    def hma(n):
        a = SM.lwma(c, n // 2, begin=0); b = SM.lwma(c, n, begin=0)
        return SM.lwma(nz(2 * a - b), int(np.floor(np.sqrt(n))), begin=n + 1)
    return hma(fast) - hma(slow)


# =====================================================================================
# 指标 13：X2MA（1062）、MaByMa（11345）
# =====================================================================================
def ind_x2ma(B, m1=0, L1=12, p1=15, m2=4, L2=5, p2=15, ipc=1):
    """X2MA：SMA12(收)（begin 0）再 JJMA(5, 相位 15)（begin = GetStartBars(SMA,12) = 12）。"""
    x1 = SM.xma(m1, PS(B, ipc), L1, p1, begin=0)
    return SM.xma(m2, nz(x1), L2, p2, begin=SM.get_start_bars(m1, L1, p1))


def ind_mabyma(B, m1=0, L1=7, p1=15, m2=4, L2=7, p2=15, ipc=1):
    """MaByMa：A = SMA7(收)（begin 0），B = JJMA(7, 相位 15)(A)（begin 7）。返回 (A, B)。"""
    a = SM.xma(m1, PS(B, ipc), L1, p1, begin=0)
    b = SM.xma(m2, nz(a), L2, p2, begin=SM.get_start_bars(m1, L1, p1))
    return a, b


# =====================================================================================
# 指标 14：MAMy v3（22578）
# =====================================================================================
@njit(cache=False)
def _mamy_k(mc, mo, mw):
    """MAMy v3：Close 缓冲 = mc − mw；Open 缓冲在两组「同向」条件下 = mc − mo，否则 0；
    再：Open ≥ 0 且 Open > 前 Open 且 Close < 0 且前 Close ≥ 0（前 Close 用已改过的值）→ Close 改成 0。"""
    n = len(mc); op = np.zeros(n); cl = np.zeros(n)
    for i in range(1, n):
        craw = mc[i] - mw[i]; cl[i] = craw
        if ((mc[i] < mc[i - 1] and mw[i] < mw[i - 1] and mc[i] < mw[i] and mw[i] < mo[i] and mw[i - 1] < mo[i - 1] and craw <= cl[i - 1]) or
                (mc[i] > mc[i - 1] and mw[i] > mw[i - 1] and mc[i] > mw[i] and mw[i] > mo[i] and mw[i - 1] > mo[i - 1] and craw >= cl[i - 1])):
            op[i] = (mw[i] - mo[i]) + (mc[i] - mw[i])
        else:
            op[i] = 0.0
        if op[i] >= 0.0 and op[i] > op[i - 1] and craw < 0.0 and cl[i - 1] >= 0.0:
            cl[i] = 0.0
        else:
            cl[i] = craw
    return op, cl


def ind_mamy(B, n=3):
    """已收盘 K 线上的 MAMy（LWMA3 收盘/开盘/加权价），返回 (Open 缓冲, Close 缓冲, mc, mo, mw)。"""
    o, h, l, c = (B[k].astype(float) for k in "ohlc")
    mc = nz(lwma(c, n)); mo = nz(lwma(o, n)); mw = nz(lwma((h + l + 2 * c) / 4.0, n))
    op, cl = _mamy_k(mc, mo, mw)
    return op, cl, mc, mo, mw


def mamy_open_tick(B, n=3):
    """第 j+1 根刚开盘那一笔（O=H=L=C=开盘价）时 shift 0 的 MAMy 值，放在下标 j；shift 1 用第 j 根的终值。
    返回 (Open0, Close0, Open1, Close1)。只适用于 LWMA3（权重 1、2、3）。"""
    o, h, l, c = (B[k].astype(float) for k in "ohlc"); w = (h + l + 2 * c) / 4.0
    op, cl, mc, mo, mw = ind_mamy(B, n)
    on = np.r_[o[1:], np.nan]                          # 第 j+1 根开盘价
    lw = lambda x: (shf(x, 1) * 1 + x * 2 + on * 3) / 6.0
    mc0, mo0, mw0 = lw(c), lw(o), lw(w)
    craw = mc0 - mw0
    with np.errstate(invalid="ignore"):
        cond = (((mc0 < mc) & (mw0 < mw) & (mc0 < mw0) & (mw0 < mo0) & (mw < mo) & (craw <= cl)) |
                ((mc0 > mc) & (mw0 > mw) & (mc0 > mw0) & (mw0 > mo0) & (mw > mo) & (craw >= cl)))
        op0 = np.where(cond, (mw0 - mo0) + (mc0 - mw0), 0.0)
        cl0 = np.where((op0 >= 0) & (op0 > op) & (craw < 0) & (cl >= 0), 0.0, craw)
    op0[~np.isfinite(on)] = np.nan; cl0[~np.isfinite(on)] = np.nan
    return op0, cl0, op, cl


# =====================================================================================
# 指标 15：UltraFatl（1256，照抄第 39 批 + 颜色）
# =====================================================================================
def ind_ultrafatl(B, start=3, step=5, steps=10, wph=100, slen=3, sph=100):
    """FATL(收盘) 再用 11 条 JJMA（周期 3、8、…、53，相位 100，begin 40）平滑；每根数一数 11 条里比上一根高的条数 upsch、
    其余为 dnsch（从第 71 根起）；Bulls = JJMA3(upsch)，Bears = JJMA3(dnsch)（begin 71）。"""
    c = B["c"].astype(float); n = len(c)
    f = SM.fatl(c, begin=0)
    m_fatl = 40; m_xma = m_fatl + SM.get_start_bars(4, start + step * steps, wph) + 1
    ups = np.zeros(n)
    for sm_ in range(steps + 1):
        v = SM.xma(4, np.where(np.isfinite(f), f, 0.0), start + sm_ * step, wph, begin=m_fatl)
        with np.errstate(invalid="ignore"):
            ups += (v > sh(v)).astype(float)
    ups[:m_xma] = 0.0
    dns = (steps + 1) - ups; dns[:m_xma] = 0.0
    bulls = SM.xma(4, ups, slen, sph, begin=m_xma)
    bears = SM.xma(4, dns, slen, sph, begin=m_xma)
    return bulls, bears


def ultrafatl_color(bu, be, steps=10, up_lv=80, dn_lv=20):
    """颜色：Bulls > Bears：(Bulls > 8 或 Bears < 2) → 7（Bulls 不降）/8，否则 5/6；Bulls < Bears：(Bulls < 2 或 Bears > 8) → 1（Bears 不降）/2，
    否则 3/4；相等 0。8 和 2 = StepsTotal(10)×80% / ×20%。"""
    U = steps * up_lv / 100.0; Dn = steps * dn_lv / 100.0; pbu = shf(bu); pbe = shf(be)
    with np.errstate(invalid="ignore"):
        strong_b = (bu > U) | (be < Dn); strong_s = (bu < Dn) | (be > U)
        cb = np.where(strong_b, np.where(pbu <= bu, 7.0, 8.0), np.where(pbu <= bu, 5.0, 6.0))
        cs = np.where(strong_s, np.where(pbe <= be, 1.0, 2.0), np.where(pbe <= be, 3.0, 4.0))
        col = np.where(bu > be, cb, np.where(bu < be, cs, 0.0))
    col[~(np.isfinite(bu) & np.isfinite(be) & np.isfinite(pbu) & np.isfinite(pbe))] = np.nan
    return col


# =====================================================================================
# 指标 16：BW-wiseMan-1（2171）
# =====================================================================================
def ind_bw_wiseman1(B, back=2):
    """MT5 iAlligator（SMMA 中价 13/8/5，右移 8/5/3）。卖箭头（缓冲 0）：L 高于三条线、C < (H+L)/2、H 高于前 back 根最高；
    买箭头（缓冲 1）：H 低于三条线、C > (H+L)/2、L 低于前 back 根最低。返回 (卖箭头, 买箭头) 布尔。"""
    h, l, c = B["h"].astype(float), B["l"].astype(float), B["c"].astype(float); md = (h + l) / 2.0
    jaw = shf(smma_mt5(md, 13), 8); teeth = shf(smma_mt5(md, 8), 5); lips = shf(smma_mt5(md, 5), 3)
    with np.errstate(invalid="ignore"):
        hi_ok = np.ones(len(h), bool); lo_ok = np.ones(len(h), bool)
        for i in range(1, back + 1):
            hi_ok &= h > shf(h, i); lo_ok &= l < shf(l, i)
        sell = (l > lips) & (l > teeth) & (l > jaw) & (c < md) & hi_ok
        buy = (h < lips) & (h < teeth) & (h < jaw) & (c > md) & lo_ok
    return sell, buy


# =====================================================================================
# 指标 17：CronexAC（2396）、CronexAO（2397）、CronexRSI（2384）
# =====================================================================================
def ind_cronex(x, b1, m=0, fast=14, slow=25, ph=15):
    """Cronex*：A = XMA(14)(x)（begin b1），B = XMA(25)(A)（begin b1 + GetStartBars）。返回 (A, B)。"""
    a = SM.xma(m, nz(x), fast, ph, begin=b1)
    b = SM.xma(m, nz(a), slow, ph, begin=b1 + SM.get_start_bars(m, fast, ph))
    return a, b


# =====================================================================================
# EA
# =====================================================================================
def X1648(D, c):
    """Exp_Color3rdGenXMA（H4，SL 100 / TP 200 点）：每天服务器 08:00（UTC 06:00）那一分钟，看最后一根已收盘 H4 的颜色：
    2 → 开多，0 → 开空，1 不开；持仓满 720 分钟平仓（BuyPosClose/SellPosClose 默认 false，颜色不平仓）。"""
    tf = "H4"; B = bars(D, 4 * H); P = atr(B, 14) / PTS["H4"]; col = ind_color3rdgenxma(B)
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); ea = "mt5_1648_Color3rdGenXMA"; out = []
    starts = np.flatnonzero(srv_hm(t) == 8 * 60)
    k_arr = np.searchsorted(B["t"] + 4 * H, t[starts], "right") - 1
    free_at = 0; warm = 110
    for s, k in zip(starts, k_arr):
        if k < warm or s < free_at: continue
        cl = col[k]; p = P[k]
        if not (np.isfinite(cl) and np.isfinite(p)) or cl == 1: continue
        d = 1 if cl == 2 else -1; e = o[s]
        cap = min(s + 720, n)
        m, px, why = sim(o, h, l, s, cap, d, e, e - d * 100 * p, e + d * 200 * p, 0.0, 0, False)
        out.append(rec(D, ea, c, tf, s, m, d, e, px, why)); free_at = m + 1
    return out


def X1365(D, c):
    """Exp_VininI_Trend（H4，BREAKDOWN）：指标上穿 +10 开多/平空，下穿 −10 开空/平多。"""
    tf = "H4"; B, P = _tf(D, tf)
    return level_net(D, B, ind_vinini_trend(B), 10.0, -10.0, P, c, "mt5_1365_VininI_Trend", tf, 130)


def X1389(D, c):
    """Exp_EF_distance（H4）：EF 线由降转升开多（且 Flat-Trend 缓冲 ≥ V3 = 2，即 ATR 与 StdDev 同向变化），上升平空；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf); v = ind_ef_distance(B); vol = ind_flat_trend(B)
    v0, v1, v2 = sh(v, 2), sh(v, 1), v
    with np.errstate(invalid="ignore"):
        rise = v1 < v2; fall = v1 > v2
        bo = rise & (v0 > v1) & (vol >= 2); so = fall & (v0 < v1) & (vol >= 2)
    return exp_net(D, B, bo, fall, so, rise, P, 100, 200, c, "mt5_1389_EF_distance", tf, 35)


@njit(cache=False)
def _sim_be_trail(o, h, l, s, cap, d, e, sl, tp, be, lock, tr):
    """StraddleqTrail 持仓管理（逐分钟）：先判止损（成交那一分钟只认止损）、止盈；再按本分钟最高/最低：
    浮盈 > be 且止损还在保本外 → 止损 = 开仓价 ± lock；浮盈 > tr → 止损跟到 最高 − tr（只往有利方向）。成交那一分钟不改止损。"""
    for m in range(s, cap):
        fst = m == s
        if d > 0:
            if l[m] <= sl: return m, (sl if (o[m] > sl or fst) else o[m]), 1
            if (not fst) and h[m] >= tp: return m, (tp if o[m] < tp else o[m]), 2
            if not fst:
                if sl < e and h[m] > e + be: sl = e + lock
                if h[m] >= e + be and h[m] > e + tr and sl < h[m] - tr: sl = h[m] - tr
        else:
            if h[m] >= sl: return m, (sl if (o[m] < sl or fst) else o[m]), 1
            if (not fst) and l[m] <= tp: return m, (tp if o[m] > tp else o[m]), 2
            if not fst:
                if sl > e and l[m] < e - be: sl = e - lock
                if l[m] <= e - be and l[m] < e - tr and sl > l[m] + tr: sl = l[m] + tr
    if cap < len(o): return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def X17147(D, c):
    """Straddle&Trail（mt5 17147）：每天服务器 12:00–12:30 内（第一分钟起），没有挂单也没有持仓时，在现价 ±30 点挂 BuyStop/SellStop，
    止损 30、止盈 60 点；先成交的一张留下，另一张删掉；浮盈 5 点移保本（+0.1 点），浮盈 15 点后跟踪 15 点。挂单没有到期。"""
    tf = "H1"; B1 = bars(D, H); P1 = atr(B1, 14) / PTS["H1"]; ea = "mt5_17147_StraddleTrail"
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); out = []
    hm = srv_hm(t); inwin = (hm >= 12 * 60) & (hm <= 12 * 60 + 30)
    cand = np.flatnonzero(inwin)
    kP = np.searchsorted(B1["t"] + H, t, "right") - 1          # 每分钟：最后一根已收盘 H1
    pos = 0; free_at = 0
    while pos < len(cand):
        p0 = cand[pos]
        if p0 < free_at:
            pos = np.searchsorted(cand, free_at); continue
        k = kP[p0]
        if k < 20 or not np.isfinite(P1[k]):
            pos += 1; continue
        p = P1[k]; ref = o[p0]; bl = ref + 30 * p; sl_ = ref - 30 * p
        mb = first_touch(h, l, p0, n, bl, 1); ms = first_touch(h, l, p0, n, sl_, -1)
        if mb < 0 and ms < 0: break
        if ms < 0 or (mb >= 0 and (mb < ms or (mb == ms and abs(o[mb] - bl) <= abs(o[mb] - sl_)))):
            m0, d, lev = mb, 1, bl
        else:
            m0, d, lev = ms, -1, sl_
        e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
        cap = min(m0 + MAXHOLD_MIN, n)
        m, px, why = _sim_be_trail(o, h, l, m0, cap, d, e, lev - d * 30 * p, lev + d * 60 * p, 5 * p, 0.1 * p, 15 * p)
        out.append(rec(D, ea, c, tf, m0, m, d, e, px, why)); free_at = m + 1
        pos = np.searchsorted(cand, free_at)
    return out


def X1073(D, c):
    """Exp_Bezier（H4）：Bezier 线由降转升开多/上升平空；反之对称（严格比较）。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_bezier(B), P, c, "mt5_1073_Bezier", tf, 15)


def X1409(D, c):
    """Exp_RD-TrendTrigger（H4，twist）：v[j] > v[j−1] 平空，且 v[j−1] ≤ v[j−2] 开多；反之对称（前一根用非严格比较）。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_rd_trendtrigger(B), P, c, "mt5_1409_RD-TrendTrigger", tf, 60, strict_prev=False)


def X1483(D, c):
    """Exp_ColorCoppock（H4）：Coppock 由降转升开多/上升平空；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_color_coppock(B), P, c, "mt5_1483_ColorCoppock", tf, 35)


def X2156(D, c):
    """Exp_T3_TRIX（H4，twist）：快 TRIX（缓冲 2）由降转升开多/上升平空；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf); fast, _ = ind_t3_trix(B)
    return slope_net(D, B, fast, P, c, "mt5_2156_T3_TRIX", tf, 40)


def X22016(D, c):
    """MySystem（H1）：v = (Bulls5 + Bears5)/2；空仓时 v[j−1] < v[j] < 0 开多，v[j−1] > v[j] > 0 开空；SL 15、TP 95 点。"""
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    v = (bulls(B, 5) + bears(B, 5)) / 2.0; pv = shf(v)
    with np.errstate(invalid="ignore"):
        ent = np.where((pv < v) & (v < 0), 1, np.where((pv > v) & (v > 0), -1, 0))
    ent[:30] = 0
    z = np.zeros(len(ent), bool)
    return run_book2(D, B, ent, z, z, stopsP(P, 15, 95, 0), 0, c, "mt5_22016_MySystem", tf)


def X17692(D, c):
    """Exp_IBS_RSI_CCI_v4_X2（趋势 H8 + 进场 H1）：H8 主线 > 信号线 → 趋势多（平空），< → 趋势空（平多）；
    H1 主线上穿信号线（前一根 ≤）且趋势多 → 开多；下穿且趋势空 → 开空。H1 自身信号不平仓。"""
    Bs = bars(D, H); P = atr(Bs, 14) / PTS["H1"]; Bb = tf_bars(D, "H8")
    um, ds = ind_ibs_rsi_cci(Bb); k = htf_map(Bs, "H1", Bb, "H8")
    with np.errstate(invalid="ignore"):
        tr8 = np.where(um > ds, 1.0, np.where(um < ds, -1.0, 0.0)); tr8[~(np.isfinite(um) & np.isfinite(ds))] = 0.0
    tr8[:60] = 0.0
    trend = np.where(k >= 0, tr8[np.clip(k, 0, None)], 0.0)
    u1, d1 = ind_ibs_rsi_cci(Bs)
    with np.errstate(invalid="ignore"):
        bo = (shf(u1) <= shf(d1)) & (u1 > d1); so = (shf(u1) >= shf(d1)) & (u1 < d1)
    return x2_net(D, Bs, trend, bo, so, P, c, "mt5_17692_IBS_RSI_CCI_v4_X2", "H1", 60)


def X17209(D, c):
    """Master_MM_Droid（H1，对冲账户，4 套子系统各自一套魔术号；手数管理全忽略）。测其中 3 套，周一跳空那套不测（加密货币没有跳空）：
    RSI：RSI14 上穿 30 开多（没有多单时）、下穿 70 开空（没有空单时），止损 35 点，每根开盘按 50 点、步长 5 点移动止损，加仓忽略；
    箱体：服务器 8/14/22 点开盘在上一根 H1 高 + 6 点挂 BuyStop、低 − 6 点挂 SellStop（止损在对面挂单价），12/18/2 点全平全删，移动 35 点；
    周一：服务器周一 3 点开盘，最近 32 根 M5 高 + 15 点 / 低 − 15 点挂两张止损单（止损在对面价），周五 21 点全平全删，移动 100 点。"""
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ea = "mt5_17209_Master_MM_Droid"
    o, h, l, t = D["o"], D["h"], D["l"], D["t"]; n = len(o); first = B["first"]; nb = len(first); out = []
    # ---- RSI 子系统：多空两本账（对冲），各自单仓
    r = rsi_mt5(B["c"].astype(float), 14); pr = shf(r)
    with np.errstate(invalid="ignore"):
        bsig = (pr < 30) & (r > 30); ssig = (pr > 70) & (r < 70)
    bsig[:20] = False; ssig[:20] = False
    z = np.zeros(nb, bool); T = 50 * P; S = 5 * P
    st = lambda j, d, e: (e - d * 35 * P[j], 0.0)
    out += book_bo(D, B, np.where(bsig, 1, 0), z, z, st, T, S, 1, c, ea, tf)
    out += book_bo(D, B, np.where(ssig, -1, 0), z, z, st, T, S, 1, c, ea, tf)
    # ---- 挂单子系统（箱体、周一）：每张挂单各自一笔
    hb = srv_hm(B["t"]) // 60; dow = srv_dow(B["t"])

    def pend(b_set, lvl_b, lvl_s, cancel_min, trail_pts):
        for d, lev, opp in ((1, lvl_b, lvl_s), (-1, lvl_s, lvl_b)):
            a = first[b_set]
            m0 = first_touch(h, l, a, cancel_min, lev, d)
            if m0 < 0: continue
            e = max(lev, o[m0]) if d > 0 else min(lev, o[m0])
            jb = b_set - 1
            b0 = int(np.searchsorted(first, m0, "right"))
            m, px, why = sim_bo(o, h, l, m0, cancel_min, d, e, opp, 0.0, first, b0, trail_pts * P[jb], 5 * P[jb], 1, True)
            out.append(rec(D, ea, c, tf, m0, m, d, e, px, why))
    for b in range(20, nb - 1):
        jb = b - 1; p = P[jb]
        if not np.isfinite(p): continue
        if hb[b] in (8, 14, 22):                        # 箱体：4 小时后（12/18/2 点）清掉
            end_t = B["t"][b] + 4 * H
            cm = min(int(np.searchsorted(t, end_t)), n)
            pend(b, B["h"][jb] + 6 * p, B["l"][jb] - 6 * p, cm, 35)
        if dow[b] == 1 and hb[b] == 3:                  # 周一 3 点：最近 32 根 M5（含刚开的一根）
            s0 = first[b]; lo_ = max(s0 - 155, 0)
            hh = max(h[lo_:s0].max(), o[s0]) if s0 > lo_ else o[s0]
            ll = min(l[lo_:s0].min(), o[s0]) if s0 > lo_ else o[s0]
            end_t = B["t"][b] + (4 * 24 + 18) * H        # 周五 21 点
            cm = min(int(np.searchsorted(t, end_t)), n)
            pend(b, hh + 15 * p, ll - 15 * p, cm, 100)
    return sorted(out, key=lambda x: x["s"])


def X1348(D, c):
    """Exp_ColorMomentum_AMA（H4）：AMA 平滑动量（缓冲 4）由降转升开多/上升平空；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_momentum_ama(B), P, c, "mt5_1348_ColorMomentum_AMA", tf, 25)


def X1935(D, c):
    """Exp_BlauCMomentum（H4，twist）：v[j] > v[j−1] 平空，且 v[j−1] ≤ v[j−2] 开多；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_blau_cmomentum(B), P, c, "mt5_1935_BlauCMomentum", tf, 30, strict_prev=False)


def X11216(D, c):
    """Exp_TSI_CCI（H4）：TSI 上穿信号线开多/平空，下穿开空/平多（前一根 ≤ / ≥）。"""
    tf = "H4"; B, P = _tf(D, tf); a, b = ind_tsi_cci(B)
    return cross_net(D, B, a, b, P, c, "mt5_11216_TSI_CCI", tf, 40)


def X1335(D, c):
    """Exp_OsHMA（H4，twist）：OsHMA(13,26) 由降转升开多/上升平空；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_oshma(B), P, c, "mt5_1335_OsHMA", tf, 40)


def X1933(D, c):
    """Exp_BlauCMI（H4）：CMI 由降转升开多/上升平空；反之对称（严格）。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_blau_cmi(B), P, c, "mt5_1933_BlauCMI", tf, 30)


def X1062(D, c):
    """Exp_X2MA（H4）：X2MA 由降转升开多/上升平空；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_x2ma(B), P, c, "mt5_1062_X2MA", tf, 46)


def X22578(D, c):
    """MAMy Expert（H1）：新 K 线开盘读 shift 0（刚开的一根）和 shift 1。空仓：Open0 > 0 且 Open1 ≤ 0 开多，Open0 < 0 且 Open1 ≥ 0 开空；
    有仓：Close0 < 0 且 Close1 ≥ 0 平多，Close0 > 0 且 Close1 ≤ 0 平空（平仓那一笔不再开新单）。无止损止盈。"""
    tf = "H1"; B = bars(D, H); op0, cl0, op1, cl1 = mamy_open_tick(B)
    with np.errstate(invalid="ignore"):
        ent = np.where((op0 > 0) & (op1 <= 0), 1, np.where((op0 < 0) & (op1 >= 0), -1, 0))
        exl = (cl0 < 0) & (cl1 >= 0); exs = (cl0 > 0) & (cl1 <= 0)
    ent[:10] = 0
    return run_book2(D, B, ent, exl, exs, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_22578_MAMy", tf, noreverse=True)


def X1256(D, c):
    """Exp_UltraFatl（H4）：颜色 > 4 → 平空，且前一根颜色在 1..4 → 开多；颜色在 1..4 → 平多，且前一根 > 4 → 开空。"""
    tf = "H4"; B, P = _tf(D, tf); bu, be = ind_ultrafatl(B); col = ultrafatl_color(bu, be); pc = shf(col)
    with np.errstate(invalid="ignore"):
        bull = col > 4; bear = (col < 5) & (col != 0)
        bo = bull & (pc < 5) & (pc != 0); so = bear & (pc > 4)
    return exp_net(D, B, bo, bear, so, bull, P, 100, 200, c, "mt5_1256_UltraFatl", tf, 110)


def X2171(D, c):
    """Exp_BW-wiseMan-1（H1，retrogradely=true 反着用）：卖箭头（缓冲 0）→ 开多/平空，买箭头（缓冲 1）→ 开空/平多；
    本根没箭头按最近箭头平反向。"""
    tf = "H1"; B, P = _tf(D, tf); sell, buy = ind_bw_wiseman1(B)
    return arrows_net(D, B, sell, buy, P, c, "mt5_2171_BW-wiseMan-1", tf, 30)


def X2009(D, c):
    """Exp_BlauTStochI（H4，twist，EA 传 5/8/3）：v[j] > v[j−1] 平空，且 v[j−1] ≤ v[j−2] 开多；反之对称。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_blau_tstochi(B), P, c, "mt5_2009_BlauTStochI", tf, 35, strict_prev=False)


def X21962(D, c):
    """VR---BUCH（H1）：fast = SMA33(加权价) 右移 3、slow = SMA90(加权价) 右移 1（第 j 根的值 = j−3 / j−1 根的 SMA）、价 = C[j]；
    fast > slow 且 价 > fast → 买；fast < slow 且 价 < fast → 卖。有仓：买平空、卖平多；空仓：开对应方向。无止损止盈。"""
    tf = "H1"; B = bars(D, H); w = (B["h"] + B["l"] + 2 * B["c"]) / 4.0
    fast = shf(sma(w, 33), 3); slow = shf(sma(w, 90), 1); pc = B["c"]
    with np.errstate(invalid="ignore"):
        buy = (fast > slow) & (pc > fast); sell = (fast < slow) & (pc < fast)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:100] = 0
    return run_book2(D, B, ent, sell, buy, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_21962_VR-BUCH", tf)


def X2396(D, c):
    """Exp_CronexAC（H8）：A = SMA14(AC)、B = SMA25(A)，A 上穿 B 开多/平空，下穿开空/平多。"""
    tf = "H8"; B, P = _tf(D, tf); a, b = ind_cronex(ac_mt5(B), 37)
    return cross_net(D, B, a, b, P, c, "mt5_2396_CronexAC", tf, 80)


def X2397(D, c):
    """Exp_CronexAO（H8）：A = SMA14(AO)、B = SMA25(A)，交叉。"""
    tf = "H8"; B, P = _tf(D, tf); a, b = ind_cronex(ao_mt5(B), 33)
    return cross_net(D, B, a, b, P, c, "mt5_2397_CronexAO", tf, 76)


def X2384(D, c):
    """Exp_CronexRSI（H4）：A = SMA14(RSI25)、B = SMA25(A)，交叉。"""
    tf = "H4"; B, P = _tf(D, tf); a, b = ind_cronex(rsi_mt5(B["c"].astype(float), 25), 25)
    return cross_net(D, B, a, b, P, c, "mt5_2384_CronexRSI", tf, 68)


def X11345(D, c):
    """Exp_MaByMa（H12）：SMA7 与 JJMA7(SMA7) 交叉。"""
    tf = "H12"; B, P = _tf(D, tf); a, b = ind_mabyma(B)
    return cross_net(D, B, a, b, P, c, "mt5_11345_MaByMa", tf, 45)


def X2423(D, c):
    """Exp_BlauHLM（H4，twist）：缓冲 2 由降转升开多/上升平空；反之对称（严格）。"""
    tf = "H4"; B, P = _tf(D, tf)
    return slope_net(D, B, ind_blau_hlm(B), P, c, "mt5_2423_BlauHLM", tf, 35)


def X20184(D, c):
    """FarhadCrab1（H1，多空各自单仓、对冲账户）：
    每根开盘先看 D1：上一根 D1 收盘下穿 D1 EMA15（前一根在上）→ 平多并且这根什么都不做；上穿 → 平空并且什么都不做；
    否则：没有多单且 L[j] > EMA15(刚开那根，收=开盘价) → 开多；没有空单且 H[j] < EMA15 → 开空。
    SL 50、TP 50 点，移动止损 10 点、步长 5 点（只在之后每根开盘改）。"""
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]; ea = "mt5_20184_FarhadCrab1"
    o, c_, h_, l_ = B["o"], B["c"], B["h"], B["l"]; a = 2.0 / 16
    em = ema(c_, 15); on = np.r_[o[1:], np.nan]; em0 = a * on + (1 - a) * em
    BD = bars(D, DAY, SRV); emD = ema(BD["c"], 15); cD = BD["c"]
    with np.errstate(invalid="ignore"):
        xdn = (emD > cD) & (shf(emD) < shf(cD)); xup = (emD < cD) & (shf(emD) > shf(cD))
    k = np.searchsorted(BD["t"] + DAY, B["t"] + H, "right") - 1
    ok = k >= 16; kk = np.clip(k, 0, None)
    cdn = ok & xdn[kk]; cup = ok & xup[kk]; blk = cdn | cup
    with np.errstate(invalid="ignore"):
        buy = (l_ > em0) & ~blk; sell = (h_ < em0) & ~blk
    buy[:30] = False; sell[:30] = False
    z = np.zeros(len(buy), bool); T = 10 * P; S = 5 * P
    st = lambda j, d, e: (e - d * 50 * P[j], e + d * 50 * P[j])
    return sorted(book_bo(D, B, np.where(buy, 1, 0), cdn, z, st, T, S, 0, c, ea, tf) +
                  book_bo(D, B, np.where(sell, -1, 0), z, cup, st, T, S, 0, c, ea, tf), key=lambda x: x["s"])


def X19407(D, c):
    """OsMaSter v0（H1）：OsMA(9,26,5)（信号 SMA）；空仓时 Os[j−3] > Os[j−2] < Os[j−1] < Os[j] 开多，倒 V 开空；SL 30、TP 50 点。"""
    tf = "H1"; B = bars(D, H); P = atr(B, 14) / PTS["H1"]
    m, s = macd(B["c"], 9, 26, 5); os_ = m - s
    o1, o2, o3, o4 = os_, shf(os_, 1), shf(os_, 2), shf(os_, 3)
    with np.errstate(invalid="ignore"):
        ent = np.where((o4 > o3) & (o3 < o2) & (o2 < o1), 1, np.where((o4 < o3) & (o3 > o2) & (o2 > o1), -1, 0))
    ent[:40] = 0
    z = np.zeros(len(ent), bool)
    return run_book2(D, B, ent, z, z, stopsP(P, 30, 50, 0), 0, c, "mt5_19407_OsMaSter", tf)


def X77918(D, c):
    """WaveMaster Pro（H1）：服务器 2–22 点内，C[j] < SAR[j] → 平多、没有空单就开空；C[j] > SAR[j] → 平空、开多（反手）。无止损止盈。"""
    tf = "H1"; B = bars(D, H)
    sar = psar(B["h"].astype(float), B["l"].astype(float), 0.02, 0.2)
    hr = srv_hm(np.r_[B["t"][1:], B["t"][-1] + H]) // 60          # 执行时刻（第 j+1 根开盘）的服务器小时
    ok = (hr >= 2) & (hr < 22)
    with np.errstate(invalid="ignore"):
        up = (B["c"] > sar) & ok; dn = (B["c"] < sar) & ok
    up[:10] = False; dn[:10] = False
    ent = np.where(up, 1, np.where(dn, -1, 0))
    return run_book2(D, B, ent, dn, up, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "mt5_77918_WaveMaster", tf)


FUNCS = [X1648, X1365, X1389, X17147, X1409, X1483, X2156, X22016, X17209, X1348, X1935, X11216,
         X1335, X1933, X1062, X22578, X1256, X2171, X2009, X21962, X2396, X2397, X20184, X19407, X2384, X11345,
         X2423, X77918]
