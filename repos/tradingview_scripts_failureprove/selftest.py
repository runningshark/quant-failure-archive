# -*- coding: utf-8 -*-
"""
第二十二轮自检。用法：  py selftest.py（约 15 秒）
1. 指标算得对不对：14 种指标各挑一条规则，在 BTC 上用最直白的逐日循环（不用 pandas）另写一遍，仓位必须逐日相同。
2. 未来函数：把数据截到 2024-06-30 重算，截止日之前每条规则（A、B 两组）的收益和换手必须不变。
3. 自助法：用前缀和算的块均值，和直接按日期取数算的必须相同；重抽的均值以样本均值为中心。
4. 错位对照（BTC）：把收益和仓位错开几百天再做同样的检验，p 值不应该偏小。
5. 回归：A 组最好那条规则的超额和 t，和另一种写法（矩阵求解）对比。
"""
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd

CUT = "2024-06-30"
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs22" if os.path.exists(os.path.join(HERE, "specs22.py")) else "specs"
ZOO = "zoo22" if os.path.exists(os.path.join(HERE, "zoo22.py")) else "zoo"

if len(sys.argv) > 1 and sys.argv[1] == "--dump":
    R = __import__(MOD)
    D = R.build()
    np.savez(os.path.join(HERE, "results", "_trunc.npz"), nA=len(D["IDX"]["A"]), nB=len(D["IDX"]["B"]),
             **{"%s_%s" % (a, k): D[a][k] for a in ("G", "G1", "TO") for k in ("A", "B")})
    sys.exit(0)

R = __import__(MOD)
Z = __import__(ZOO)
nan = float("nan")
ok = True
D = R.build()
fa = R.load_a()
POS = {}
for fam, name, pos in Z.rules(fa["open"], fa["close"], fa["high"], fa["low"], fa["qvol"]):
    POS[name] = pos[:, 0]
o, c, h, l, v = (list(fa[k]["BTCUSDT"].values) for k in ("open", "close", "high", "low", "qvol"))
T = len(c)
IDX = fa["close"].index


def ew(x, a, n):
    """EMA：第一个有值的数起算，攒够 n 个数才出值（和 pandas ewm(adjust=False, min_periods=n) 相同，只用于开头有缺值的序列）。"""
    out, y, cnt = [nan] * len(x), None, 0
    for i, z in enumerate(x):
        if z != z:
            continue
        y = z if y is None else a * z + (1 - a) * y
        cnt += 1
        if cnt >= n:
            out[i] = y
    return out


def mean_w(x, i, n):
    w = x[i - n + 1:i + 1]
    return sum(w) / n if i >= n - 1 and all(z == z for z in w) else nan


def pstd(x, i, n):
    m = mean_w(x, i, n)
    if m != m:
        return nan
    return math.sqrt(sum((z - m) ** 2 for z in x[i - n + 1:i + 1]) / n)


def wma_l(x, n):
    out = [nan] * len(x)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]
        if all(z == z for z in w):
            out[i] = sum((k + 1) * w[k] for k in range(n)) / (n * (n + 1) / 2.0)
    return out


def hyst_l(enter, leave):
    p, out = 0, []
    for e, x in zip(enter, leave):
        p = 0 if x else (1 if e else p)
        out.append(p == 1)
    return np.array(out)


gt = lambda a, b: a == a and b == b and a > b
tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, T)]
chk = {}

# 1 Squeeze Momentum：动量 = 每个 20 天窗口里直接做最小二乘（numpy.polyfit）的末端值
x = [nan] * T
for i in range(19, T):
    x[i] = c[i] - ((max(h[i - 19:i + 1]) + min(l[i - 19:i + 1])) / 2.0 + sum(c[i - 19:i + 1]) / 20.0) / 2.0
val = [nan] * T
for i in range(38, T):
    b1, b0 = np.polyfit(np.arange(20.0), np.array(x[i - 19:i + 1]), 1)
    val[i] = b0 + b1 * 19
chk["SQZ 动量 > 0 持有"] = np.array([gt(z, 0.0) for z in val])
on = [False] * T
for i in range(19, T):
    on[i] = 2.0 * pstd(c, i, 20) < 1.5 * mean_w(tr, i, 20)
fire = [i > 0 and on[i - 1] and not on[i] and val[i] == val[i] for i in range(T)]
chk["挤压释放且动量 > 0 买、动量 < 0 卖，布林带 2 倍（作者修正后）"] = hyst_l([f and gt(z, 0.0) for f, z in zip(fire, val)], [gt(0.0, z) for z in val])

# 2 QQE(14, 5, 4.236)
d = [nan] + [c[i] - c[i - 1] for i in range(1, T)]
up = ew([max(z, 0.0) if z == z else nan for z in d], 1 / 14, 14)
dn = ew([max(-z, 0.0) if z == z else nan for z in d], 1 / 14, 14)
rs = [(100.0 if b == 0 else 100 - 100 / (1 + a / b)) if (a == a and b == b) else nan for a, b in zip(up, dn)]
rm = ew(rs, 2 / 6, 5)
dl = [nan] + [abs(rm[i - 1] - rm[i]) for i in range(1, T)]
dar = [z * 4.236 for z in ew(ew(dl, 2 / 28, 27), 2 / 28, 27)]
s0 = next(i for i in range(T) if rm[i] == rm[i] and dar[i] == dar[i])
LB, SB, tq, trend = {}, {}, [False] * T, 1
for t in range(s0, T):
    nl, ns = rm[t] - dar[t], rm[t] + dar[t]
    LB[t] = max(LB[t - 1], nl) if (t > s0 and rm[t - 1] > LB[t - 1] and rm[t] > LB[t - 1]) else nl
    SB[t] = min(SB[t - 1], ns) if (t > s0 and rm[t - 1] < SB[t - 1] and rm[t] < SB[t - 1]) else ns
    if t >= s0 + 2:
        a0, a1 = rm[t] - SB[t - 1], rm[t - 1] - SB[t - 2]
        b0, b1 = LB[t - 1] - rm[t], LB[t - 2] - rm[t - 1]
        if (a0 > 0 and a1 <= 0) or (a0 < 0 and a1 >= 0):
            trend = 1
        elif (b0 > 0 and b1 <= 0) or (b0 < 0 and b1 >= 0):
            trend = -1
    tq[t] = trend == 1
chk["QQE(14,5,4.236) 趋势向上持有"] = np.array(tq)

# 3 Range Filter(100, 3)
ad = [nan] + [abs(c[i] - c[i - 1]) for i in range(1, T)]
sr = [z * 3.0 for z in ew(ew(ad, 2 / 101, 100), 2 / 200, 199)]
rf, filt, upc, dnc, ci = [False] * T, None, 0, 0, 0
for i in range(T):
    if sr[i] != sr[i]:
        continue
    p = 0.0 if filt is None else filt
    if c[i] > p:
        f = p if c[i] - sr[i] < p else c[i] - sr[i]
    else:
        f = p if c[i] + sr[i] > p else c[i] + sr[i]
    if filt is not None:
        upc, dnc = (upc + 1, 0) if f > filt else ((0, dnc + 1) if f < filt else (upc, dnc))
        if c[i] > f and c[i] != c[i - 1] and upc > 0:
            ci = 1
        elif c[i] < f and c[i] != c[i - 1] and dnc > 0:
            ci = -1
    filt = f
    rf[i] = ci == 1
chk["Range Filter(100, 3) 买入信号后持有、卖出信号后空仓"] = np.array(rf)

# 4 HalfTrend(振幅 2, 通道 2)
ht, trn, nxt, mxl, mnh = [False] * T, 0, 0, l[0], h[0]
for i in range(1, T):
    hp, lp, hm, lm = max(h[i - 1:i + 1]), min(l[i - 1:i + 1]), (h[i - 1] + h[i]) / 2, (l[i - 1] + l[i]) / 2
    if nxt == 1:
        mxl = max(lp, mxl)
        if hm < mxl and c[i] < l[i - 1]:
            trn, nxt, mnh = 1, 0, hp
    else:
        mnh = min(hp, mnh)
        if lm > mnh and c[i] > h[i - 1]:
            trn, nxt, mxl = 0, 1, lp
    ht[i] = trn == 0
chk["HalfTrend(振幅 2, 通道 2) 向上时持有"] = np.array(ht)

# 5 AlphaTrend(1, 14, MFI)
tp = [(h[i] + l[i] + c[i]) / 3 for i in range(T)]
mf = [nan] * T
for i in range(14, T):
    ps = sum(tp[k] * v[k] for k in range(i - 13, i + 1) if tp[k] > tp[k - 1])
    ng = sum(tp[k] * v[k] for k in range(i - 13, i + 1) if tp[k] < tp[k - 1])
    mf[i] = 100 - 100 / (1 + ps / ng) if ng > 0 else 100.0
at, prev = [nan] * T, 0.0
for i in range(13, T):
    atr = sum(tr[i - 13:i + 1]) / 14
    u, dw = l[i] - atr, h[i] + atr
    at[i] = (prev if u < prev else u) if (mf[i] == mf[i] and mf[i] >= 50) else (prev if dw > prev else dw)
    prev = at[i]
chk["AlphaTrend(1, 14, MFI（默认）) 上穿两根前的自己买、下穿卖"] = hyst_l([i >= 2 and gt(at[i], at[i - 2]) for i in range(T)],
                                                                        [i >= 2 and gt(at[i - 2], at[i]) for i in range(T)])

# 6 OTT(2, 1.4)：VAR 和 OTT 按 Pine 的写法逐行翻译
vv, var = [], 0.0
for i in range(T):
    if i >= 8:
        u = sum(max(c[k] - c[k - 1], 0.0) for k in range(max(i - 8, 1), i + 1))
        dd = sum(max(c[k - 1] - c[k], 0.0) for k in range(max(i - 8, 1), i + 1))
        cmo = (u - dd) / (u + dd) if u + dd != 0 else 0.0
    else:
        cmo = 0.0
    var = (2 / 3) * abs(cmo) * c[i] + (1 - (2 / 3) * abs(cmo)) * var
    vv.append(var)
ottv, lsp, ssp, dr = [], None, None, 1
for i in range(T):
    m = vv[i]
    ls, ss = m - m * 0.014, m + m * 0.014
    lp_ = ls if lsp is None else lsp
    sp_ = ss if ssp is None else ssp
    if m > lp_:
        ls = max(ls, lp_)
    if m < sp_:
        ss = min(ss, sp_)
    if dr == -1 and m > sp_:
        dr = 1
    elif dr == 1 and m < lp_:
        dr = -1
    mt = ls if dr == 1 else ss
    ottv.append(mt * 201.4 / 200 if m > mt else mt * 198.6 / 200)
    lsp, ssp = ls, ss
chk["OTT(2, 1.4) 支撑线（VAR 均线）上穿 OTT 买、下穿卖"] = hyst_l([i >= 2 and vv[i] > ottv[i - 2] for i in range(T)], [i >= 2 and vv[i] < ottv[i - 2] for i in range(T)])

# 7 Trend Magic(CCI 20, ATR 5)：收盘 > 线
tm, prev = [nan] * T, 0.0
for i in range(19, T):          # CCI 有值以前，代码里这条线没有值（Pine 里是 0），从第 20 天起从 0 开始棘轮，两者以后完全相同
    atr = sum(tr[i - 4:i + 1]) / 5
    w = c[i - 19:i + 1]
    mu = sum(w) / 20
    md = sum(abs(z - mu) for z in w) / 20
    cond = (c[i] - mu) / (0.015 * md) >= 0
    u, dw = l[i] - atr, h[i] + atr
    tm[i] = (prev if u < prev else u) if cond else (prev if dw > prev else dw)
    prev = tm[i]
chk["收盘 > Trend Magic(CCI 20, ATR 5) 线时持有"] = np.array([gt(a, b) for a, b in zip(c, tm)])

# 8 Hull Suite：HMA(55) 比两天前高
hm = wma_l([2 * a - b if (a == a and b == b) else nan for a, b in zip(wma_l(c, 27), wma_l(c, 55))], 7)
chk["HMA(55) 比两天前高时持有（默认）"] = np.array([i >= 2 and gt(hm[i], hm[i - 2]) for i in range(T)])

# 9 Williams Vix Fix：亮绿柱买、持有 10 天
wv = [nan] * T
for i in range(21, T):
    hc = max(c[i - 21:i + 1])
    wv[i] = (hc - l[i]) / hc * 100
grn = []
for i in range(T):
    a = mean_w(wv, i, 20)
    up_ = a + 2 * pstd(wv, i, 20) if a == a else nan
    rh = max(wv[i - 49:i + 1]) * 0.85 if i >= 49 and all(z == z for z in wv[i - 49:i + 1]) else nan
    grn.append((up_ == up_ and wv[i] == wv[i] and wv[i] >= up_) or (rh == rh and wv[i] == wv[i] and wv[i] >= rh))
chk["Vix Fix 亮绿柱买、持有 10 天"] = np.array([any(grn[max(0, i - 9):i + 1]) for i in range(T)])

# 10 Coral Trend(21, 0.4)：比前一天高
cd = 0.4
di = (21 - 1.0) / 2.0 + 1.0
c1 = 2.0 / (di + 1.0)
k3, k4, k5 = 3.0 * (cd * cd + cd * cd * cd), -3.0 * (2.0 * cd * cd + cd + cd * cd * cd), 3.0 * cd + 1.0 + cd * cd * cd + 3.0 * cd * cd
ii = [0.0] * 6
bf = []
for i in range(T):
    z = c[i]
    for k in range(6):
        ii[k] = c1 * z + (1.0 - c1) * ii[k]
        z = ii[k]
    bf.append(-cd * cd * cd * ii[5] + k3 * ii[4] + k4 * ii[3] + k5 * ii[2])
chk["Coral(21, 0.4) 比前一天高（绿色）时持有"] = np.array([bf[i] > (bf[i - 1] if i else 0.0) for i in range(T)])

# 11 Waddah Attar Explosion：绿柱高过爆发线和死区
mc = [a - b if (a == a and b == b) else nan for a, b in zip(ew(c, 2 / 21, 20), ew(c, 2 / 41, 40))]
dz = ew(tr, 1 / 100, 100)
wae = []
for i in range(T):
    t1 = (mc[i] - mc[i - 1]) * 150 if i and mc[i] == mc[i] and mc[i - 1] == mc[i - 1] else nan
    e1 = 4 * pstd(c, i, 20)
    wae.append(gt(t1, e1) and gt(t1, dz[i] * 3.7))
chk["绿柱高过爆发线和死区时持有"] = np.array(wae)

# 12 Pivot Point SuperTrend(2, 3, 10)
atr10 = ew(tr, 1 / 10, 10)
pp, cen, tup, tdn, trd = [False] * T, None, None, None, 1
s1 = next(i for i in range(T) if atr10[i] == atr10[i])
for i in range(s1, T):
    if i - s1 >= 4:
        lastpp = None
        if h[i - 2] >= max(h[i - 4:i + 1]):
            lastpp = h[i - 2]
        elif l[i - 2] <= min(l[i - 4:i + 1]):
            lastpp = l[i - 2]
        if lastpp is not None:
            cen = lastpp if cen is None else (cen * 2 + lastpp) / 3
    if cen is None:
        continue
    u, dw = cen - 3 * atr10[i], cen + 3 * atr10[i]
    nu = max(u, tup) if (tup is not None and c[i - 1] > tup) else u
    nd = min(dw, tdn) if (tdn is not None and c[i - 1] < tdn) else dw
    if tdn is not None and c[i] > tdn:
        trd = 1
    elif tup is not None and c[i] < tup:
        trd = -1
    tup, tdn = nu, nd
    pp[i] = trd == 1
chk["Pivot Point SuperTrend(2, 3, 10) 向上时持有"] = np.array(pp)

# 13 Tillson T3(8, 0.7)：比前一天高
es, z = [], c
for k in range(6):
    z = ew(z, 2 / 9, 8)
    es.append(z)
a = 0.7
t3 = [(-a ** 3) * e6 + (3 * a * a + 3 * a ** 3) * e5 + (-6 * a * a - 3 * a - 3 * a ** 3) * e4 + (1 + 3 * a + a ** 3 + 3 * a * a) * e3
      for e3, e4, e5, e6 in zip(es[2], es[3], es[4], es[5])]
chk["T3(8, 0.7) 比前一天高时持有"] = np.array([i >= 1 and gt(t3[i], t3[i - 1]) for i in range(T)])

# 14 MavilimW(3, 5)：收盘 > 线
mw = c
for n in (3, 5, 8, 13, 21, 34):
    mw = wma_l(mw, n)
chk["收盘 > MavilimW(3, 5) 时持有"] = np.array([gt(a, b) for a, b in zip(c, mw)])

bad = [k for k, x_ in chk.items() if not np.array_equal(x_, POS[k])]
for k in bad:
    print("   不一致：%s，%d 天不同，第一天 %s" % (k, int((chk[k] != POS[k]).sum()), IDX[int(np.argmax(chk[k] != POS[k]))].date()))
print("1. 逐日循环另写 %d 条规则（14 种指标各一条以上）：%s" % (len(chk), "仓位全部逐日相同" if not bad else "不一致 → " + "、".join(bad)), flush=True)
ok &= not bad

# ---- 2. 未来函数 ----
subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "--dump"], check=True, env=dict(os.environ, R22_END=CUT), cwd=HERE)
zz = np.load(os.path.join(HERE, "results", "_trunc.npz"))
worst = 0.0
for k in ("A", "B"):
    n = int(zz["n" + k])
    for a_ in ("G", "G1", "TO"):
        worst = max(worst, float(np.abs(D[a_][k][:n] - zz["%s_%s" % (a_, k)]).max()))
os.remove(os.path.join(HERE, "results", "_trunc.npz"))
print("2. 未来函数：数据截到 %s，截止日前 A 组 %d 天、B 组 %d 天，%d 条规则的收益和换手最大差异 %.1e %s" % (
    CUT, int(zz["nA"]), int(zz["nB"]), len(POS), worst, "通过" if worst < 1e-12 else "不通过"), flush=True)
ok &= worst < 1e-12

# ---- 3. 自助法的块均值 ----
rng = np.random.default_rng(1)
F = rng.standard_normal((500, 7))
cs = np.vstack([np.zeros((1, 7)), np.cumsum(np.vstack([F, F]), axis=0)])
st0, ln = rng.integers(0, 500, 60), rng.integers(1, 40, 60)
a1 = (cs[st0 + ln] - cs[st0]).sum(axis=0)
b1 = sum(F[np.arange(s_, s_ + n_) % 500].sum(axis=0) for s_, n_ in zip(st0, ln))
bm = R.boot_means(F, nboot=4000, block=10, seed=3)
dev = float(np.abs((bm.mean(axis=0) - F.mean(axis=0)) / (bm.std(axis=0) / math.sqrt(4000))).max())
print("3. 自助法：前缀和与直接取数的差 %.1e；4000 次重抽的均值和样本均值的差（以标准误计）最大 %.2f" % (float(np.abs(a1 - b1).max()), dev), flush=True)
ok &= float(np.abs(a1 - b1).max()) < 1e-9 and dev < 4.5

# ---- 4. 错位对照（BTC）：收益错开，仓位不动 ----
ps_ = []
r = D["bench"]["A"]["BTC"]
P_ = np.column_stack([POS[nm] for nm in D["names"]]).astype(float)
for k in range(180, 2900, 68):
    rr = np.roll(r, k)
    g = np.zeros(P_.shape)
    g[1:] = P_[:-1] * rr[1:, None]
    D2 = dict(G={"A": g}, G1={"A": g}, TO={"A": D["TO"]["A"]}, EX={"A": D["EX"]["A"]}, IDX={"A": D["IDX"]["A"]}, fams=D["fams"], names=D["names"],
              bench={"A": dict(BTC=rr)})
    ps_.append(R.analyze(D2, "A", nboot=2000, detail=False)["rc_p"])
ps_ = np.array(ps_)
print("4. 错位对照 %d 次：p 值中位数 %.2f，最小 %.3f，小于 0.05 的 %d 次" % (len(ps_), np.median(ps_), ps_.min(), int((ps_ < 0.05).sum())), flush=True)
ok &= np.median(ps_) > 0.2 and (ps_ < 0.05).mean() <= 0.15

# ---- 5. 回归的另一种写法（A 组） ----
IA = D["IDX"]["A"]
i0, i1 = IA.searchsorted(pd.Timestamp(R.START["A"])), IA.searchsorted(R.LAST, side="right")
Y = (D["G"]["A"] - R.COST * D["TO"]["A"])[i0:i1]
xb = D["bench"]["A"]["BTC"][i0:i1]
_, m, _, t = R.alpha_t(Y, xb[:, None])
j = int(np.nanargmax(t))
y = Y[:, j]
A = np.column_stack([np.ones(len(xb)), xb])
beta = np.linalg.solve(A.T @ A, A.T @ y)
e = (y - A[:, 1] * beta[1]) - beta[0]
s = (e @ e) / len(e)
for L_ in range(1, 11):
    s += 2.0 * (1.0 - L_ / 11.0) * (e[L_:] @ e[:-L_]) / len(e)
t2 = beta[0] / math.sqrt(s / len(e))
print("5. A 组最好的规则（%s）：超额 %.6f / %.6f（日均），t %.4f / %.4f" % (D["names"][j], m[j], beta[0], t[j], t2), flush=True)
ok &= abs(m[j] - beta[0]) < 1e-12 and abs(t[j] - t2) < 1e-9
print("自检：" + ("全部通过" if ok else "有没通过的"))
sys.exit(0 if ok else 1)
