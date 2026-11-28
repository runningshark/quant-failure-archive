# -*- coding: utf-8 -*-
"""
第二十一轮自检。用法：  py selftest.py（约 20 秒）
1. 指标算得对不对：挑 17 条规则（每一大类都有），在 BTC 上用最直白的逐日循环另写一遍，仓位必须逐日相同。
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
MOD = "specs21" if os.path.exists(os.path.join(HERE, "specs21.py")) else "specs"
ZOO = "zoo21" if os.path.exists(os.path.join(HERE, "zoo21.py")) else "zoo"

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
o, c, h, l, v = (fa[k]["BTCUSDT"].values for k in ("open", "close", "high", "low", "qvol"))
T = len(c)
IDX = fa["close"].index


def ew(x, a, n):
    out, y, cnt = [nan] * len(x), None, 0
    for i, z in enumerate(x):
        if z != z:
            continue
        y = z if y is None else a * z + (1 - a) * y
        cnt += 1
        if cnt >= n:
            out[i] = y
    return out


def hy(enter, leave):
    p, out = 0, []
    for e, x in zip(enter, leave):
        p = 0 if x else (1 if e else p)
        out.append(p)
    return np.array(out, dtype=bool)


def wma_l(x, n):
    out = [nan] * len(x)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]
        if any(z != z for z in w):
            continue
        out[i] = sum((k + 1) * w[k] for k in range(n)) / (n * (n + 1) / 2.0)
    return out


def mean_l(x, i, n):
    w = x[i - n + 1:i + 1]
    return sum(w) / n


gt = lambda a, b: [(x == x and y == y and x > y) for x, y in zip(a, b)]
tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, T)]
chk = {}
# HMA(49)
w1, w2 = wma_l(list(c), 24), wma_l(list(c), 49)
hm = wma_l([2 * a - b if (a == a and b == b) else nan for a, b in zip(w1, w2)], 7)
chk["收盘 > HMA(49)"] = np.array(gt(c, hm))
# TEMA(20)
e1 = ew(c, 2 / 21, 20)
e2 = ew(e1, 2 / 21, 20)
e3 = ew(e2, 2 / 21, 20)
chk["收盘 > TEMA(20)"] = np.array(gt(c, [3 * a - 3 * b + d for a, b, d in zip(e1, e2, e3)]))
# VWMA(50)
vw = [nan] * T
for i in range(49, T):
    vw[i] = sum(c[k] * v[k] for k in range(i - 49, i + 1)) / sum(v[k] for k in range(i - 49, i + 1))
chk["收盘 > VWMA(50)"] = np.array(gt(c, vw))
# KAMA(10,2,30)
km, kv = [nan] * T, None
for i in range(T):
    if i < 10:
        continue
    vol = sum(abs(c[k] - c[k - 1]) for k in range(i - 9, i + 1))
    er = abs(c[i] - c[i - 10]) / vol if vol > 0 else 0.0
    sc = (er * (2 / 3 - 2 / 31) + 2 / 31) ** 2
    kv = c[i] if kv is None else kv + sc * (c[i] - kv)
    km[i] = kv
chk["KAMA(10,2,30) 带宽 0%"] = hy(gt(c, km), [x == x and y == y and x < y for x, y in zip(c, km)])
# 抛物线 SAR(0.02, 0.2)
lg, sar, ep, af = True, l[0], h[0], 0.02
ps = [False]
for i in range(1, T):
    sar = sar + af * (ep - sar)
    if lg:
        sar = min(sar, l[i - 1], l[i - 2] if i >= 2 else l[i - 1])
        if l[i] < sar:
            lg, sar, ep, af = False, ep, l[i], 0.02
        elif h[i] > ep:
            ep, af = h[i], min(af + 0.02, 0.2)
    else:
        sar = max(sar, h[i - 1], h[i - 2] if i >= 2 else h[i - 1])
        if h[i] > sar:
            lg, sar, ep, af = True, ep, h[i], 0.02
        elif l[i] < ep:
            ep, af = l[i], min(af + 0.02, 0.2)
    ps.append(lg)
chk["SAR(0.02,0.2) 在价格下方"] = np.array(ps)
# Aroon(25) 上 > 下
ar = []
for i in range(T):
    if i < 25:
        ar.append(False)
        continue
    wh, wl = list(h[i - 25:i + 1]), list(l[i - 25:i + 1])
    bh = 25 - max(k for k in range(26) if wh[k] == max(wh))
    bl = 25 - max(k for k in range(26) if wl[k] == min(wl))
    ar.append((25 - bh) > (25 - bl))
chk["Aroon(25) 上 > 下"] = np.array(ar)
# Vortex(14)
vx = [False] * T
for i in range(14, T):
    s = sum(tr[k] for k in range(i - 13, i + 1))
    vp = sum(abs(h[k] - l[k - 1]) for k in range(i - 13, i + 1)) / s
    vm = sum(abs(l[k] - h[k - 1]) for k in range(i - 13, i + 1)) / s
    vx[i] = vp > vm
chk["Vortex(14) VI+ > VI−"] = np.array(vx)
# 威廉 %R(14)
wr = [nan] * T
for i in range(13, T):
    hh, ll = max(h[i - 13:i + 1]), min(l[i - 13:i + 1])
    wr[i] = -100 * (hh - c[i]) / (hh - ll)
chk["%R(14) < −80 买 > −20 卖"] = hy([x == x and x < -80 for x in wr], [x == x and x > -20 for x in wr])
# MFI(14) > 50
tp = [(h[i] + l[i] + c[i]) / 3 for i in range(T)]
mf = [nan] * T
for i in range(14, T):
    pos_ = sum(tp[k] * v[k] for k in range(i - 13, i + 1) if tp[k] > tp[k - 1])
    neg_ = sum(tp[k] * v[k] for k in range(i - 13, i + 1) if tp[k] < tp[k - 1])
    mf[i] = 100 - 100 / (1 + pos_ / neg_) if neg_ > 0 else 100.0
chk["MFI(14) > 50 持有"] = np.array([x == x and x > 50 for x in mf])
# CMF(20) > 0
mv = [((c[i] - l[i]) - (h[i] - c[i])) / (h[i] - l[i]) * v[i] if h[i] > l[i] else 0.0 for i in range(T)]
chk["CMF(20) > 0 持有"] = np.array([i >= 19 and sum(mv[i - 19:i + 1]) / sum(v[i - 19:i + 1]) > 0 for i in range(T)])
# 吊灯止损 22, 3
at22 = ew(tr, 1 / 22, 22)
chk["收盘 > 22 日最高 − 3×ATR"] = np.array([i >= 21 and at22[i] == at22[i] and c[i] > max(h[i - 21:i + 1]) - 3 * at22[i] for i in range(T)])
# UT Bot(2, 10)
at10 = ew(tr, 1 / 10, 10)
ts, p, pc_, pts, ut = None, 0, None, None, []
for i in range(T):
    if at10[i] != at10[i]:
        ut.append(False)
        continue
    nl = 2 * at10[i]
    if ts is None:
        ts = c[i] - nl
        ut.append(False)
        pc_, pts = c[i], ts
        continue
    if c[i] > pts and pc_ > pts:
        ts = max(pts, c[i] - nl)
    elif c[i] < pts and pc_ < pts:
        ts = min(pts, c[i] + nl)
    elif c[i] > pts:
        ts = c[i] - nl
    else:
        ts = c[i] + nl
    if pc_ < pts and c[i] > pts:
        p = 1
    elif pc_ > pts and c[i] < pts:
        p = 0
    ut.append(p == 1)
    pc_, pts = c[i], ts
chk["UT Bot(2, 10)"] = np.array(ut)
# CHOP(14) < 38.2 且收盘 > 20 日均线
ch = []
for i in range(T):
    if i < 19:
        ch.append(False)
        continue
    ratio = sum(tr[i - 13:i + 1]) / (max(h[i - 13:i + 1]) - min(l[i - 13:i + 1]))
    ch.append(ratio < 14 ** 0.382 and c[i] > mean_l(c, i, 20))
chk["CHOP(14) < 38.2 且收盘 > 20 日均线"] = np.array(ch)
# 平均 K 线收阳
ha, ho = [], None
for i in range(T):
    hc = (o[i] + h[i] + l[i] + c[i]) / 4
    ho = (o[i] + c[i]) / 2 if ho is None else (ho + prev) / 2
    prev = hc
    ha.append(hc > ho)
chk["平均 K 线收阳持有"] = np.array(ha)
# StochRSI K > D
d_ = [nan] + [c[i] - c[i - 1] for i in range(1, T)]
up = ew([max(x, 0) if x == x else nan for x in d_], 1 / 14, 14)
dn = ew([max(-x, 0) if x == x else nan for x in d_], 1 / 14, 14)
rs = [100 - 100 / (1 + up[i] / dn[i]) if up[i] == up[i] and dn[i] > 0 else nan for i in range(T)]
st_ = [nan] * T
for i in range(T):
    w = rs[i - 13:i + 1] if i >= 13 else []
    if len(w) == 14 and all(z == z for z in w):
        st_[i] = 100 * (rs[i] - min(w)) / (max(w) - min(w))
k3 = [sum(st_[i - 2:i + 1]) / 3 if i >= 2 and all(z == z for z in st_[i - 2:i + 1]) else nan for i in range(T)]
d3 = [sum(k3[i - 2:i + 1]) / 3 if i >= 2 and all(z == z for z in k3[i - 2:i + 1]) else nan for i in range(T)]
chk["StochRSI K > D 持有"] = np.array(gt(k3, d3))
# Fisher(9) 比前一天高
md = [(h[i] + l[i]) / 2 for i in range(T)]
fv, ff, fs = 0.0, 0.0, [nan] * T
for i in range(8, T):
    hi, lo = max(md[i - 8:i + 1]), min(md[i - 8:i + 1])
    x = (md[i] - lo) / (hi - lo) - 0.5 if hi > lo else 0.0
    fv = 0.66 * x + 0.67 * fv
    fv = 0.999 if fv > 0.99 else (-0.999 if fv < -0.99 else fv)
    ff = 0.5 * math.log((1 + fv) / (1 - fv)) + 0.5 * ff
    fs[i] = ff
chk["Fisher(9) 比前一天高时持有"] = np.array([i >= 1 and fs[i] == fs[i] and fs[i - 1] == fs[i - 1] and fs[i] > fs[i - 1] for i in range(T)])
# 波动突破 1×振幅 持有 5 天
trig = [i >= 1 and c[i] - c[i - 1] > 1.0 * (h[i - 1] - l[i - 1]) for i in range(T)]
chk["涨幅 > 1×前一天振幅 买 持有 5 天"] = np.array([any(trig[max(0, i - 4):i + 1]) for i in range(T)])
bad = [k for k, x in chk.items() if not np.array_equal(x, POS[k])]
for k in bad:
    print("   不一致：%s，%d 天不同，第一天 %s" % (k, int((chk[k] != POS[k]).sum()), IDX[int(np.argmax(chk[k] != POS[k]))].date()))
print("1. 逐日循环另写 %d 条规则：%s" % (len(chk), "仓位全部逐日相同" if not bad else "不一致 → " + "、".join(bad)), flush=True)
ok &= not bad

# ---- 2. 未来函数 ----
subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "--dump"], check=True, env=dict(os.environ, R21_END=CUT), cwd=HERE)
z = np.load(os.path.join(HERE, "results", "_trunc.npz"))
worst = 0.0
for k in ("A", "B"):
    n = int(z["n" + k])
    for a in ("G", "G1", "TO"):
        worst = max(worst, float(np.abs(D[a][k][:n] - z["%s_%s" % (a, k)]).max()))
os.remove(os.path.join(HERE, "results", "_trunc.npz"))
print("2. 未来函数：数据截到 %s，截止日前 A 组 %d 天、B 组 %d 天，%d 条规则的收益和换手最大差异 %.1e %s" % (
    CUT, int(z["nA"]), int(z["nB"]), len(POS), worst, "通过" if worst < 1e-12 else "不通过"), flush=True)
ok &= worst < 1e-12

# ---- 3. 自助法的块均值 ----
rng = np.random.default_rng(1)
F = rng.standard_normal((500, 7))
cs = np.vstack([np.zeros((1, 7)), np.cumsum(np.vstack([F, F]), axis=0)])
st0, ln = rng.integers(0, 500, 60), rng.integers(1, 40, 60)
a = (cs[st0 + ln] - cs[st0]).sum(axis=0)
b = sum(F[np.arange(s_, s_ + n_) % 500].sum(axis=0) for s_, n_ in zip(st0, ln))
bm = R.boot_means(F, nboot=4000, block=10, seed=3)
dev = float(np.abs((bm.mean(axis=0) - F.mean(axis=0)) / (bm.std(axis=0) / math.sqrt(4000))).max())
print("3. 自助法：前缀和与直接取数的差 %.1e；4000 次重抽的均值和样本均值的差（以标准误计）最大 %.2f" % (float(np.abs(a - b).max()), dev), flush=True)
ok &= float(np.abs(a - b).max()) < 1e-9 and dev < 4.5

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
x = D["bench"]["A"]["BTC"][i0:i1]
_, m, _, t = R.alpha_t(Y, x[:, None])
j = int(np.nanargmax(t))
y = Y[:, j]
A = np.column_stack([np.ones(len(x)), x])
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
