"""第二十六轮 · 信号：TradingView 第二批热门脚本，照原代码（Pine Script）复写，参数用作者的默认值。
作者：LonesomeTheBlue（Divergence for Many Indicators v4）、ChrisMoody（CM_Laguerre PPO PercentileRank Mkt Tops & Bottoms）、
LARP_Capital（Tops/Bottoms）、AlgoAlpha（Reversal Signals；Reversal and Breakout Signals）、TechnicalLab（Reversal）。只按算法重写，不含原代码。"""
import math
import numpy as np, pandas as pd
import signals24 as S

def _s(x): return pd.Series(np.asarray(x, float))
def sma(x, n): return _s(x).rolling(n, min_periods=n).mean().to_numpy()
def wma(x, n):
    w = np.arange(1, n + 1, dtype=float)
    return _s(x).rolling(n, min_periods=n).apply(lambda a: (a * w).sum() / w.sum(), raw=True).to_numpy()
def highest(x, n): return _s(x).rolling(n, min_periods=n).max().to_numpy()
def lowest(x, n): return _s(x).rolling(n, min_periods=n).min().to_numpy()
def shift(x, k):
    x = np.asarray(x, float); out = np.full(len(x), np.nan)
    if k < len(x): out[k:] = x[:len(x) - k]
    return out

# ---------- D1 / D2：Divergence for Many Indicators v4 ----------
def _indicators(O, H, L, C, V):
    macd = S.ema(C, 12) - S.ema(C, 26)
    sig = S.ema(macd, 9)
    hist = macd - sig
    rsi = S.rsi(C, 14)
    stk = sma(100 * (C - lowest(L, 14)) / (highest(H, 14) - lowest(L, 14)), 3)
    tp = C
    ma = sma(tp, 10)
    md = _s(tp).rolling(10, min_periods=10).apply(lambda a: np.abs(a - a.mean()).mean(), raw=True).to_numpy()
    with np.errstate(divide="ignore", invalid="ignore"):
        cci = (tp - ma) / (0.015 * md)
    mom = C - shift(C, 10)
    ch = np.diff(C, prepend=np.nan)
    obv = np.nancumsum(np.where(ch > 0, V, np.where(ch < 0, -V, 0.0)))
    with np.errstate(divide="ignore", invalid="ignore"):
        vwmacd = sma(C * V, 12) / sma(V, 12) - sma(C * V, 26) / sma(V, 26)
        cmfm = np.where(H - L != 0, ((C - L) - (H - C)) / (H - L), np.nan)
        cmf = sma(cmfm * V, 21) / sma(V, 21)
        up = _s(np.where(ch <= 0, 0.0, C) * V).rolling(14, min_periods=14).sum().to_numpy()
        dn = _s(np.where(ch >= 0, 0.0, C) * V).rolling(14, min_periods=14).sum().to_numpy()
        mfi = np.where(dn == 0, 100.0, np.where(up == 0, 0.0, 100 - 100 / (1 + up / dn)))
    return [macd, hist, rsi, stk, cci, mom, obv, vwmacd, cmf, mfi]

def _pivots(C, prd=5, high=True):
    """在第 t 根确认的拐点（中间那根是 t−prd），中间那根必须严格高（低）过左右各 prd 根。返回 (确认位置, 拐点值) 的列表。"""
    N = len(C); out = []
    for t in range(2 * prd, N):
        c = C[t - prd]
        if np.isnan(c): continue
        win = np.concatenate([C[t - 2 * prd: t - prd], C[t - prd + 1: t + 1]])
        if np.isnan(win).any(): continue
        if (high and (c > win).all()) or (not high and (c < win).all()):
            out.append((t, c))
    return out

def divergence_counts(O, H, L, C, V, prd=5, maxpp=10, maxbars=100, t_from=2, t_to=None):
    """每一根 K 线上，10 个指标里各有几个看跌常规背离、看涨常规背离（只用到这一根为止的数据）。"""
    N = len(C); inds = _indicators(O, H, L, C, V)
    ph = _pivots(C, prd, True); pl = _pivots(C, prd, False)
    neg = np.zeros(N, int); pos = np.zeros(N, int)
    php = [p for p, _ in ph]; plp = [p for p, _ in pl]
    import bisect
    for t in range(max(2, t_from), N if t_to is None else min(N, t_to)):
        k_h = bisect.bisect_right(php, t)   # 到这一根为止已经确认的拐点
        k_l = bisect.bisect_right(plp, t)
        hs = ph[max(0, k_h - 20):k_h][::-1]   # 最近的在前，最多 20 个
        ls = pl[max(0, k_l - 20):k_l][::-1]
        for src in inds:
            # 看跌常规背离
            if src[t] < src[t - 1] or C[t] < C[t - 1]:
                for x in range(min(maxpp, len(hs))):
                    pos_x, val_x = hs[x]
                    ln = t - pos_x + prd
                    if ln > maxbars: break
                    if ln > 5 and t - ln >= 0 and src[t - 1] < src[t - ln] and C[t - 1] > val_x:
                        s1 = (src[t - 1] - src[t - ln]) / (ln - 1); v1 = src[t - 1] - s1
                        s2 = (C[t - 1] - C[t - ln]) / (ln - 1); v2 = C[t - 1] - s2
                        ok = True
                        for y in range(2, ln):
                            if src[t - y] > v1 or C[t - y] > v2: ok = False; break
                            v1 -= s1; v2 -= s2
                        if ok: neg[t] += 1; break
            # 看涨常规背离
            if src[t] > src[t - 1] or C[t] > C[t - 1]:
                for x in range(min(maxpp, len(ls))):
                    pos_x, val_x = ls[x]
                    ln = t - pos_x + prd
                    if ln > maxbars: break
                    if ln > 5 and t - ln >= 0 and src[t - 1] > src[t - ln] and C[t - 1] < val_x:
                        s1 = (src[t - 1] - src[t - ln]) / (ln - 1); v1 = src[t - 1] - s1
                        s2 = (C[t - 1] - C[t - ln]) / (ln - 1); v2 = C[t - 1] - s2
                        ok = True
                        for y in range(2, ln):
                            if src[t - y] < v1 or C[t - y] < v2: ok = False; break
                            v1 -= s1; v2 -= s2
                        if ok: pos[t] += 1; break
    return neg, pos

# ---------- C1 / C2：CM Laguerre PPO PercentileRank ----------
def laguerre(p, g):
    N = len(p); L0 = L1 = L2 = L3 = 0.0; f = np.full(N, np.nan)
    for i in range(N):
        x = p[i]
        if np.isnan(x): continue
        l0 = (1 - g) * x + g * L0
        l1 = -g * l0 + L0 + g * L1
        l2 = -g * l1 + L1 + g * L2
        l3 = -g * l2 + L2 + g * L3
        L0, L1, L2, L3 = l0, l1, l2, l3
        f[i] = (l0 + 2 * l1 + 2 * l2 + l3) / 6
    return f

def percentrank(x, n):
    x = np.asarray(x, float); N = len(x); out = np.full(N, np.nan)
    for i in range(n, N):
        w = x[i - n: i]
        if np.isnan(w).any() or np.isnan(x[i]): continue
        out[i] = 100.0 * (w <= x[i]).sum() / n
    return out

def laguerre_top(H, L):
    hl2 = (H + L) / 2
    s, l = laguerre(hl2, 0.4), laguerre(hl2, 0.8)
    with np.errstate(divide="ignore", invalid="ignore"):
        ppo = (s - l) / l * 100
    pr = percentrank(ppo, 200)
    top = pr >= 90
    prev = np.concatenate([[False], top[:-1]])
    return top, (~top) & prev & ~np.isnan(pr)

# ---------- T1：Tops/Bottoms ----------
def tops_bottoms(H, L, C):
    valc = sma((H + L) / 2, 3)
    vol = sma(S.rma(S.true_range(H, L, C), 3), 3)
    with np.errstate(divide="ignore", invalid="ignore"):
        cvi = (C - valc) / (vol * math.sqrt(3))
    bear1 = cvi >= 0.43
    prev = np.concatenate([[False], bear1[:-1]])
    return prev & ~bear1

# ---------- A1：Reversal Signals [AlgoAlpha] ----------
def algoalpha_reversal(H, L, C, V, lookback=12, confirm=3, use_vol=True):
    N = len(C); out = np.zeros(N, bool)
    volhigh = V > sma(V, 20)
    cand = False; rl = rh = 0.0; conf = False; cnt = 0
    for t in range(N):
        score = 0
        for i in range(lookback):
            if t - i >= 0 and C[t] > H[t - i]: score += 1
        if score == lookback - 1:
            cand, rl, rh, conf, cnt = True, L[t], H[t], False, 0
        if cand:
            cnt += 1
            if C[t] > rh: cand = False
        cond = False
        if cand and C[t] < rl and not conf and cnt <= confirm + 1:
            conf = True; cond = True
        if cond and (not use_vol or volhigh[t]): out[t] = True
    return out

# ---------- R1：Reversal [TechnicalLab] ----------
def technicallab_reversal(H, L, C, lookback=20, confirm=3):
    N = len(C); out = np.zeros(N, bool)
    hh = shift(highest(H, lookback - 1), 1)
    active = fired = False; cnt = 0; top = bot = np.nan
    for t in range(N):
        if C[t] > hh[t]:
            active, fired, cnt, top, bot = True, False, 0, H[t], L[t]
        if active: cnt += 1
        if active and C[t] > top: active = False
        ok = active and not fired and cnt <= confirm + 1 and C[t] < bot
        if ok: fired = True; out[t] = True
    return out

# ---------- B1 / B2：Reversal and Breakout Signals [AlgoAlpha] ----------
def algoalpha_rb(O, H, L, C, V, ln=20, vlen=20, thr=2.0):
    N = len(C)
    strong = (V / sma(V, vlen)) > thr
    h = highest(wma(H, ln), ln); l = lowest(wma(L, ln), ln)
    hs = np.zeros(N); lst = np.zeros(N); hstore = 0.0; lstore = 0.0
    bo = np.zeros(N, bool); bd = np.zeros(N, bool); bbo = np.zeros(N, bool); bbd = np.zeros(N, bool)
    brej = np.zeros(N, bool); state_arr = np.zeros(N); state = 0.0
    up_rej = np.zeros(N, bool)
    for t in range(N):
        hp = h[t - 1] if t > 0 else np.nan; lp = l[t - 1] if t > 0 else np.nan
        if not (h[t] < hp or h[t] > hp): hstore = hp
        if not (l[t] < lp or l[t] > lp): lstore = lp
        hs[t], lst[t] = hstore, lstore
        cd = 1 if C[t] > O[t] else -1
        bo[t] = cd == 1 and C[t] > hstore and O[t] < hstore
        bd[t] = cd == -1 and C[t] < lstore and O[t] > lstore
        prev_bo = any(bo[t - k] for k in range(1, 5) if t - k >= 0)
        prev_bd = any(bd[t - k] for k in range(1, 5) if t - k >= 0)
        bbo[t] = (bo[t] or (prev_bo and cd == 1)) and bool(strong[t]) and not any(bbo[t - k] for k in range(1, 4) if t - k >= 0)
        bbd[t] = (bd[t] or (prev_bd and cd == -1)) and bool(strong[t]) and not any(bbd[t - k] for k in range(1, 4) if t - k >= 0)
        brej[t] = (H[t] > hstore and C[t] < hstore) and not any(brej[t - k] for k in range(1, 5) if t - k >= 0)
        if bbo[t]: state = 1
        if bbd[t]: state = -1
        lo_cross = t > 0 and L[t] > lst[t] and L[t - 1] <= lst[t - 1]   # ta.crossover(low, lstore)
        hi_cross = t > 0 and H[t] < hs[t] and H[t - 1] >= hs[t - 1]   # ta.crossunder(high, hstore)
        if (lo_cross and state == -1) or (hi_cross and state == 1): state = 0
        state_arr[t] = state
        up_rej[t] = brej[t] and state != 1
    return up_rej, bbd

SIGNALS = ["S0 触发就空", "D1 背离（任一指标）", "D2 背离（≥ 3 个）", "C1 Laguerre PPO 见顶柱", "C2 Laguerre PPO 见顶柱结束",
           "T1 Tops/Bottoms 红星", "A1 AlgoAlpha 反转", "R1 TechnicalLab 反转", "B1 AlgoAlpha 看跌反转", "B2 AlgoAlpha 看跌突破"]

def all_signals(w, i0, window=72):
    O, H, L, C, V = (w[k].to_numpy(float) for k in ("open", "high", "low", "close", "volume"))
    N = len(C)
    s0 = np.zeros(N, bool); s0[i0] = True
    neg, pos = divergence_counts(O, H, L, C, V, t_from=i0, t_to=i0 + window + 1)   # 背离只在开仓窗口里算（每根只用到它为止的数据）
    d1 = neg >= 1
    d2 = (neg >= 1) & (neg + pos >= 3)
    c1, c2 = laguerre_top(H, L)
    t1 = tops_bottoms(H, L, C)
    a1 = algoalpha_reversal(H, L, C, V)
    r1 = technicallab_reversal(H, L, C)
    b1, b2 = algoalpha_rb(O, H, L, C, V)
    return dict(zip(SIGNALS, [s0, d1, d2, c1, c2, t1, a1, r1, b1, b2]))
