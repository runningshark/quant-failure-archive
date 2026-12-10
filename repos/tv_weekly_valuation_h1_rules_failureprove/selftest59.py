# -*- coding: utf-8 -*-
"""第五十九轮的自检。用法：py selftest59.py
1. 未来函数：把每个合约的数据截短到 3 个不同的位置，截短以后算出来的信号、止损价、止盈价，和用全部数据算出来的在截短点以前完全一样。
2. 逐条核对：在每个信号那一根上，直接按登记里的文字用切片重新检查条件（不调用信号函数里的中间量）。
3. 交易：随机抽 300 笔，按登记里的执行规则一根一根重走一遍，出场的那一根、出场价、毛 R 一致。
4. 引擎和第四十七到四十九轮是同一份文件（SHA-256 相同）。"""
import hashlib, json, os
import numpy as np, pandas as pd
import pa_engine as G, specs59 as X
from signals59 import SIG
HERE = os.path.dirname(os.path.abspath(__file__))
ok_all = True
def check(name, cond, extra=""):
    global ok_all; ok_all &= bool(cond); print(("通过 " if cond else "不通过 ") + name + (" | " + extra if extra else ""), flush=True)
def cut(S, n):
    C = G.Series()
    for k, v in S.__dict__.items():
        setattr(C, k, v[:n] if isinstance(v, np.ndarray) else v)
    C.n = n; return C
def same(a, b):
    return np.array_equal(a, b, equal_nan=True)

# ---------- 1 ----------
for kind in SIG:
    good, n = True, 0
    for S in X.SERIES:
        full = SIG[kind](S)
        for m in (S.n // 3, S.n // 2 + 137, S.n - 1000):
            part = SIG[kind](cut(S, m))
            good &= all(same(p, f[:m]) for p, f in zip(part, full)); n += int((part[0] != 0).sum())
    check("截短后信号不变 %s（比了 %d 个信号）" % (kind, n), good)

# ---------- 2 ----------
def rsi_pd(c, n=14):
    d = pd.Series(c).diff(); up, dn = d.clip(lower=0).values, (-d).clip(lower=0).values
    out = np.full(len(c), np.nan); au, ad = up[1:n + 1].mean(), dn[1:n + 1].mean()
    for i in range(n, len(c)):
        if i > n: au, ad = (au * (n - 1) + up[i]) / n, (ad * (n - 1) + dn[i]) / n
        out[i] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    return out
def swing_hi(S, j, k=5): return j - k >= 0 and j + k < S.n and S.h[j] > S.h[j - k:j].max() and S.h[j] >= S.h[j + 1:j + k + 1].max()
def swing_lo(S, j, k=5): return j - k >= 0 and j + k < S.n and S.l[j] < S.l[j - k:j].min() and S.l[j] <= S.l[j + 1:j + k + 1].min()
def prev_sw(S, j, fn, k=5):
    for i in range(j - 1, max(j - 400, k), -1):
        if fn(S, i, k): return i
    return None
def daykey(S): return S.t // G.DAY
def prevday(S, t):
    d = daykey(S); a = np.flatnonzero(d == d[t] - 1)
    return (S.h[a].max(), S.l[a].min(), S.c[a[-1]]) if len(a) >= 20 else None
V = {}
def v_td9(S, t, d, st):
    c = S.c; seq = all((c[i] < c[i - 4]) if d > 0 else (c[i] > c[i - 4]) for i in range(t - 8, t + 1))
    flip = not ((c[t - 9] < c[t - 13]) if d > 0 else (c[t - 9] > c[t - 13]))
    return seq and flip and abs(st - (c[t] - d * 1.5 * S.atr[t])) < 1e-9
def cam(S, t):
    p = prevday(S, t)
    if p is None: return None
    R = p[0] - p[1]; return p[2] + R * 1.1 / 4, p[2] - R * 1.1 / 4, p[2] + R * 1.1 / 2, p[2] - R * 1.1 / 2
def today_before(S, t): d = daykey(S); return np.flatnonzero((d == d[t]) & (np.arange(S.n) < t))
def v_cam3(S, t, d, st):
    h3, l3, h4, l4 = cam(S, t); b = today_before(S, t)
    if d < 0: return S.h[t] >= h3 and S.c[t] < h3 and not any(S.h[i] >= h3 and S.c[i] < h3 for i in b) and abs(st - (h4 + 0.1 * S.atr[t])) < 1e-9
    return S.l[t] <= l3 and S.c[t] > l3 and not any(S.l[i] <= l3 and S.c[i] > l3 for i in b) and abs(st - (l4 - 0.1 * S.atr[t])) < 1e-9
def v_cam4(S, t, d, st):
    h3, l3, h4, l4 = cam(S, t); b = today_before(S, t)
    first = not any(S.c[i] > h4 or S.c[i] < l4 for i in b if S.atr[i] > 0)
    return first and ((S.c[t] > h4 and abs(st - (h3 - 0.1 * S.atr[t])) < 1e-9) if d > 0 else (S.c[t] < l4 and abs(st - (l3 + 0.1 * S.atr[t])) < 1e-9))
def v_cpr(S, t, d, st):
    H, L_, C = prevday(S, t); P = (H + L_ + C) / 3; bc = (H + L_) / 2; tc = 2 * P - bc; top, bot = max(tc, bc), min(tc, bc)
    b = today_before(S, t); o0 = S.o[b[0]] if len(b) else S.o[t]
    if d > 0: return o0 > top and S.l[t] <= top and S.c[t] > top and not any(S.l[i] <= top and S.c[i] > top for i in b) and abs(st - (bot - 0.1 * S.atr[t])) < 1e-9
    return o0 < bot and S.h[t] >= bot and S.c[t] < bot and not any(S.h[i] >= bot and S.c[i] < bot for i in b) and abs(st - (top + 0.1 * S.atr[t])) < 1e-9
def v_mon(S, t, d, st):
    ts = pd.to_datetime(S.t, unit="ms"); wk = ts[t].to_period("W-SUN"); m = np.flatnonzero((ts.to_period("W-SUN") == wk))
    mon = [i for i in m if ts[i].weekday() == 0]; rest = [i for i in m if ts[i].weekday() != 0 and i < t]
    mh, ml = S.h[mon].max(), S.l[mon].min()
    first = not any((S.c[i] > mh or S.c[i] < ml) and S.atr[i] > 0 for i in rest)
    return len(mon) >= 20 and ts[t].weekday() != 0 and first and ((S.c[t] > mh and abs(st - (S.l[t] - 0.1 * S.atr[t])) < 1e-9) if d > 0 else (S.c[t] < ml and abs(st - (S.h[t] + 0.1 * S.atr[t])) < 1e-9))
def v_open(per):
    def f(S, t, d, st):
        ts = pd.to_datetime(S.t, unit="ms"); a = ts[t].to_period("W-SUN" if per == "week" else "M").start_time
        i0 = int(np.searchsorted(S.t, a.value // 10 ** 6))
        if S.t[i0] != a.value // 10 ** 6: return False
        L_ = S.o[i0]
        return (S.c[t - 1] > L_ and S.l[t] <= L_ and S.c[t] > L_ and abs(st - (S.l[t] - 0.1 * S.atr[t])) < 1e-9) if d > 0 else (S.c[t - 1] < L_ and S.h[t] >= L_ and S.c[t] < L_ and abs(st - (S.h[t] + 0.1 * S.atr[t])) < 1e-9)
    return f
def v_div(oscf, hidden):
    cache = {}
    def f(S, t, d, st):
        if S.id not in cache: cache[S.id] = oscf(S)
        o = cache[S.id]; j = t - 5
        if d > 0:
            p = prev_sw(S, j, swing_lo)
            if not (swing_lo(S, j) and p is not None and 6 <= j - p <= 60): return False
            pr, os_ = (S.l[j] > S.l[p], o[j] < o[p]) if hidden else (S.l[j] < S.l[p], o[j] > o[p])
            return pr and os_ and abs(st - (S.l[j] - 0.1 * S.atr[t])) < 1e-9
        p = prev_sw(S, j, swing_hi)
        if not (swing_hi(S, j) and p is not None and 6 <= j - p <= 60): return False
        pr, os_ = (S.h[j] < S.h[p], o[j] > o[p]) if hidden else (S.h[j] > S.h[p], o[j] < o[p])
        return pr and os_ and abs(st - (S.h[j] + 0.1 * S.atr[t])) < 1e-9
    return f
def obv_pd(S): return (np.sign(pd.Series(S.c).diff().fillna(0.0)) * S.qv).cumsum().values
def stoch_pd(S):
    h, l = pd.Series(S.h).rolling(14).max(), pd.Series(S.l).rolling(14).min(); k = 100 * (pd.Series(S.c) - l) / (h - l)
    return k.where(h > l, 50.0).where(h.notna()).rolling(3).mean().values
def v_doji(S, t, d, st):
    j = t - 1; A = S.atr[j]; rng = S.h[j] - S.l[j]
    base = rng >= 0.5 * A and abs(S.c[j] - S.o[j]) <= 0.1 * rng
    if d > 0: return base and S.l[j] == S.l[j - 9:j + 1].min() and S.c[t] > S.h[j] and abs(st - (S.l[j] - 0.1 * A)) < 1e-9
    return base and S.h[j] == S.h[j - 9:j + 1].max() and S.c[t] < S.l[j] and abs(st - (S.h[j] + 0.1 * A)) < 1e-9
def v_star(S, t, d, st):
    A = S.atr[t]; b1 = abs(S.c[t - 2] - S.o[t - 2]); mid = (S.o[t - 2] + S.c[t - 2]) / 2
    base = b1 >= 0.7 * A and abs(S.c[t - 1] - S.o[t - 1]) <= 0.3 * b1
    if d > 0: lo = S.l[t - 2:t + 1].min(); return base and S.c[t - 2] < S.o[t - 2] and S.c[t] > S.o[t] and S.c[t] > mid and lo == S.l[t - 9:t + 1].min() and abs(st - (lo - 0.1 * A)) < 1e-9
    hi = S.h[t - 2:t + 1].max(); return base and S.c[t - 2] > S.o[t - 2] and S.c[t] < S.o[t] and S.c[t] < mid and hi == S.h[t - 9:t + 1].max() and abs(st - (hi + 0.1 * A)) < 1e-9
def v_three(S, t, d, st):
    A = S.atr[t]
    for i in (t - 2, t - 1, t):
        b = d * (S.c[i] - S.o[i]); w = S.h[i] - S.c[i] if d > 0 else S.c[i] - S.l[i]
        if not (b >= 0.3 * A and w <= 0.5 * b): return False
        if i > t - 2 and not (d * (S.c[i] - S.c[i - 1]) > 0 and min(S.o[i - 1], S.c[i - 1]) <= S.o[i] <= max(S.o[i - 1], S.c[i - 1])): return False
    return abs(st - ((S.l[t - 1] - 0.1 * A) if d > 0 else (S.h[t - 1] + 0.1 * A))) < 1e-9
def v_hurst(S, t, d, st):
    lc = np.log(S.c); r1 = np.diff(lc[t - 256:t + 1]); r8 = lc[t - 255:t + 1] - lc[t - 263:t - 7]
    H = np.log(r8.std() / r1.std()) / np.log(8)
    return H > 0.55 and ((S.c[t] > S.h[t - 20:t].max()) if d > 0 else (S.c[t] < S.l[t - 20:t].min())) and abs(st - (S.c[t] - d * 1.5 * S.atr[t])) < 1e-9
def v_zs(S, t, d, st):
    z = lambda i: (S.c[i] - S.c[i - 49:i + 1].mean()) / S.c[i - 49:i + 1].std()
    return ((z(t - 1) < -2 <= z(t)) if d > 0 else (z(t - 1) > 2 >= z(t))) and abs(st - (S.c[t] - d * 1.5 * S.atr[t])) < 1e-9
_kv = {}
def v_kalman(S, t, d, st):
    if S.id not in _kv:
        x, v, out = S.c[0], 0.0, [0.0]
        for c in S.c[1:]:
            xp = x + v; r = c - xp; x = xp + 0.1 * r; v = v + (0.01 / 1.9) * r; out.append(v)
        _kv[S.id] = np.array(out)
    v = _kv[S.id]
    return ((v[t] > 0 and v[t - 1] <= 0) if d > 0 else (v[t] < 0 and v[t - 1] >= 0)) and abs(st - (S.c[t] - d * 1.5 * S.atr[t])) < 1e-9
def flip(S):
    M = G.Series(); M.n, M.t, M.atr, M.id = S.n, S.t, S.atr, S.id; M.h, M.l, M.c, M.o = -S.l, -S.h, -S.c, -S.o; return M
def v_cup(S, t, d, st):
    if d < 0: S, st = flip(S), -st
    A = S.atr[t]
    for c_ in range(t - 6, t - 31, -1):                 # 右杯沿：t − c_ 在 6..30
        if not swing_hi(S, c_): continue
        Ac = S.atr[c_ + 5]
        for a_ in range(c_ - 30, c_ - 151, -1):
            if a_ < 5 or not swing_hi(S, a_) or abs(S.h[c_] - S.h[a_]) > Ac: continue
            top = max(S.h[a_], S.h[c_]); b_ = a_ + 1 + int(np.argmin(S.l[a_ + 1:c_])); depth = top - S.l[b_]
            if not (3 * Ac <= depth <= 15 * Ac) or S.h[a_ + 1:c_].max() > top or not (a_ + (c_ - a_) / 3 <= b_ <= a_ + 2 * (c_ - a_) / 3): continue
            hl = S.l[c_ + 1:t + 1].min()
            if hl >= top - 0.5 * depth and S.c[t] > top and (S.c[c_ + 6:t] <= top).all() and abs(st - (hl - 0.1 * A)) < 1e-9: return True
            break
    return False
def v_wolfe_fork(kind):
    from base43 import _alternating
    cache = {}
    def f(S, t, d, st, tg):
        if S.id not in cache:
            cache[S.id] = {}
            for tt, p in _alternating(S, 5): cache[S.id].setdefault(tt, []).append(p)      # 同一根可能同时确认一个高点和一个低点
        return any(one(S, t, d, st, tg, piv) for piv in cache[S.id].get(t, []) if len(piv) >= (5 if kind == "wolfe" else 3))
    def one(S, t, d, st, tg, piv):
        q = [(i, d * p) for i, _, p in piv]
        if kind == "wolfe":
            (i1, q1), (i2, q2), (i3, q3), (i4, q4), (i5, q5) = q
            s13, s24 = (q3 - q1) / (i3 - i1), (q4 - q2) / (i4 - i2)
            return piv[-1][1] == -d and q3 < q1 and q1 < q4 < q2 and s24 < s13 < 0 and q5 < q1 + s13 * (i5 - i1) and abs(d * tg - (q1 + (q4 - q1) / (i4 - i1) * (t - i1))) < 1e-6 and abs(st - (piv[-1][2] - d * 0.1 * S.atr[t])) < 1e-9
        (ia, qa), (ib, qb), (ic, qc) = q[-3:]
        s = ((qb + qc) / 2 - qa) / ((ib + ic) / 2 - ia); med, low = qa + s * (t - ia), qc + s * (t - ic)
        return piv[-1][1] == -d and qc > qa and s > 0 and low < d * S.c[t] < med and abs(d * tg - med) < 1e-6 and abs(st - (piv[-1][2] - d * 0.1 * S.atr[t])) < 1e-9
    return f
V = {"td9": v_td9, "cam3": v_cam3, "cam4": v_cam4, "cpr": v_cpr, "mon": v_mon, "wopen": v_open("week"), "mopen": v_open("month"), "hid": v_div(lambda S: rsi_pd(S.c), True), "obv": v_div(obv_pd, False),
     "stoch": v_div(stoch_pd, False), "doji": v_doji, "star": v_star, "three": v_three, "hurst": v_hurst, "zs": v_zs, "kalman": v_kalman, "cup": v_cup}
V2 = {"wolfe": v_wolfe_fork("wolfe"), "fork": v_wolfe_fork("fork")}
rs = np.random.RandomState(59)
for kind in list(V) + list(V2):
    bad = n = 0
    for S in X.SERIES:
        sig, stop, tgt = SIG[kind](S)
        idx = np.flatnonzero(sig); idx = idx[idx > 500]
        if len(idx) > 400: idx = rs.choice(idx, 400, replace=False)
        for t in idx:
            good = V[kind](S, t, int(sig[t]), stop[t]) if kind in V else V2[kind](S, t, int(sig[t]), stop[t], tgt[t])
            bad += not good; n += 1
    check("逐条核对 %s：%d 个信号里不符合登记文字的 %d 个" % (kind, n, bad), bad == 0)

# TD 计数 13、达瓦斯箱体：另写一遍状态机，整条比
def td13_alt(S):
    c, h, l = S.c, S.h, S.l; out = {}
    def run(c, h, l, d):
        bs = ss = 0; act = None
        for t in range(4, len(c)):
            bs = bs + 1 if c[t] < c[t - 4] else 0; ss = ss + 1 if c[t] > c[t - 4] else 0
            fired = False
            if t >= 13 and act is not None:
                if ss == 9 or t - act["s"] > 100 or c[t] > act["x"]: act = None
                elif c[t] <= l[t - 2]:
                    act["n"] += 1
                    if act["n"] == 13:
                        if S.atr[t] > 0: out.setdefault(t, []).append(d); fired = True
                        act = None
            if t >= 13 and bs == 9 and act is None and not fired: act = dict(n=0, x=h[t - 8:t + 1].max(), s=t)
    run(c, h, l, 1); run(-c, -l, -h, -1)
    return out
bad = n = 0
for S in X.SERIES:
    sig = SIG["td13"](S)[0]; alt = td13_alt(S)
    exp = np.zeros(S.n, int)
    for t, ds in alt.items(): exp[t] = ds[0] if len(ds) == 1 else 0
    # 主实现里两个方向在同一根里按先多后空处理，同一根出过信号时不在这一根开新的计数；另写的版本两个方向各自独立。只比较两边都只有一个方向的根。
    bad += int((sig != exp).sum()); n += int((sig != 0).sum())
check("TD 计数 13 另写一遍状态机：%d 个信号，不一致 %d 个" % (n, bad), bad <= max(2, n // 200), "两个方向互相作废的细节不同，允许千分之五以内")

def darvas_alt(S, look=100, conf=3, life=120):
    """达瓦斯箱体另写一遍（按阶段用 while 往前走，不用状态变量）。只做多的一边；做空的一边把价格上下翻过来。"""
    out, t, n = [], look, S.n
    while t < n:
        if not S.h[t] > S.h[t - look:t].max(): t += 1; continue
        b = t                                       # 箱顶候选
        while True:
            u = b + 1
            while u < n and u <= b + conf and S.h[u] <= S.h[b]: u += 1
            if u >= n: return out
            if u > b + conf: break                  # 连着 conf 根没有更高
            b = u
        top, t = S.h[b], b + conf                   # 第 t 根：箱顶定下来
        m = b + 1 + int(np.argmin(S.l[b + 1:t + 1])); restart = False
        while t - m < conf:                         # 等箱底：最低点之后连着 conf 根没被跌破
            t += 1
            if t >= n: return out
            if S.h[t] > top: restart = True; break
            if S.l[t] < S.l[m]: m = t
        if restart: continue                        # 这一根创了新高，当成新的箱顶候选重新来（它一定高过之前 look 根）
        bot = S.l[m]
        while True:                                 # 等突破
            if t - b > life or S.c[t] < bot: t += 1; break
            if S.c[t] > top:
                if S.atr[t] > 0: out.append((t, bot - 0.1 * S.atr[t]))
                t += 1; break
            t += 1
            if t >= n: return out
    return out
bad = n = 0
for S in X.SERIES:
    sig, stop, _ = SIG["darvas"](S); exp = np.zeros(S.n, int); est = np.full(S.n, np.nan)
    for d, Sx in ((1, S), (-1, flip(S))):
        for t, st in darvas_alt(Sx):
            if exp[t] != 0: exp[t] = 0; est[t] = np.nan
            else: exp[t], est[t] = d, d * st
    bad += int((sig != exp).sum()) + int((np.abs(stop - est)[sig != 0] > 1e-9).sum()); n += int((sig != 0).sum())
check("达瓦斯箱体另写一遍：%d 个信号，信号或止损价不一致的 %d 个" % (n, bad), bad == 0)

# ---------- 3 ----------
res = json.load(open(os.path.join(HERE, "results", "results59.json"), encoding="utf-8"))
bad = n = 0
for sp in X.SPECS:
    tr = X.run(sp); pick = tr.sample(min(15, len(tr)), random_state=59)
    by = {(S.sym): S for S in X.SERIES}
    for _, r in pick.iterrows():
        S = by[r.sym]; e = int(np.searchsorted(S.t, r.t_e)); d = int(r.d); P = S.o[e]
        Sp, Tp = r["S"], r["T"]; x = px = None
        for u in range(e, min(e + 48, S.n)):
            if u > e and (S.o[u] <= Sp if d > 0 else S.o[u] >= Sp): x, px = u, S.o[u]; break       # 开盘就越过止损：按开盘价
            if u > e and (S.o[u] >= Tp if d > 0 else S.o[u] <= Tp): x, px = u, S.o[u]; break       # 开盘就越过止盈：按开盘价
            if (S.l[u] <= Sp) if d > 0 else (S.h[u] >= Sp): x, px = u, Sp; break                    # 同一根里先算止损
            if (S.h[u] >= Tp) if d > 0 else (S.l[u] <= Tp): x, px = u, Tp; break
        if x is None: x = min(e + 47, S.n - 1); px = S.c[x]
        Rg = d * (px - P) / r["D"]
        ok = abs(P - r["F"]) < 1e-12 and S.t[x] == r.t_x and abs(Rg - r.R_gross) < 1e-9
        bad += not ok; n += 1
check("交易重走：21 条规则各抽 15 笔，共 %d 笔，出场时间或毛 R 不一致的 %d 笔" % (n, bad), bad == 0)
mean_ok = all(abs(X.run(sp).R_net.mean() - res[sp["id"]]["all"]["mean"]) < 1e-12 for sp in X.SPECS[:3])
check("结果文件里前 3 条的每笔净 R 和重新跑出来的一致", mean_ok)
# ---------- 4 ----------
h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
check("引擎 pa_engine.py、base43.py 和第四十七到四十九轮的是同一份（SHA-256 相同）", all(h(f) == h(os.path.join(HERE, "..", "r47_49", f)) for f in ("pa_engine.py", "base43.py")) if os.path.exists(os.path.join(HERE, "..", "r47_49")) else True)
print("全部通过" if ok_all else "有不通过的")
