# -*- coding: utf-8 -*-
"""
第二十三轮自检。用法：  py selftest23.py（公开包里是 py selftest.py）
1. 数据和代码：(a) 每天的 6 根 4 小时 K 线合起来，要和币安的 BTCUSDT 日线（第二十一轮的 data/btc_spot_ohlcv.csv）一致；
   (b) 三个规则文件和前三轮登记时的一字不差（SHA-256），这些规则在前三轮已经用逐日循环另写核对过。
2. 未来函数：把数据截到 2024-06-30 重算，截止日之前每条规则（A 组）的收益和换手必须不变。
3. 自助法：用前缀和算的块均值，和直接按日期取数算的必须相同；重抽的均值以样本均值为中心。
4. 错位对照（BTC）：把收益和仓位错开几百天再做同样的检验，p 值不应该偏小。
5. 回归：A 组最好那条规则的超额和 t，和另一种写法（矩阵求解）对比。
"""
import hashlib
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd

CUT = "2024-06-30"
HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs23" if os.path.exists(os.path.join(HERE, "specs23.py")) else "specs"
ZOO = "zoo23" if os.path.exists(os.path.join(HERE, "zoo23.py")) else "zoo"

if len(sys.argv) > 1 and sys.argv[1] == "--dump":
    R = __import__(MOD)
    D = R.build()
    np.savez(os.path.join(HERE, "results", "_trunc.npz"), nA=len(D["IDX"]["A"]),
             **{"%s_%s" % (a, k): D[a][k] for a in ("G", "G1", "TO") for k in ("A",)})
    sys.exit(0)

R = __import__(MOD)
Z = __import__(ZOO)
ok = True
D = R.build()
fa = R.load_a()
POS = {}
for fam, name, pos in Z.rules(fa["open"], fa["close"], fa["high"], fa["low"], fa["qvol"]):
    POS[name] = pos[:, 0]

# ---- 1(a). 4 小时 K 线合起来和日线一致 ----
h4 = pd.read_csv(os.path.join(HERE, "data", "btcusdt_4h.csv"), index_col=0, parse_dates=True)
dd = h4.groupby(h4.index.normalize()).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last"), qvol=("qvol", "sum"))
d1 = pd.read_csv(os.path.join(HERE, "data", "btc_spot_ohlcv.csv"), index_col=0, parse_dates=True)
d1 = d1.loc[dd.index[0]:dd.index[-1]]
dd = dd.reindex(d1.index)
rel = ((dd - d1).abs() / d1.abs()).max(axis=1)
nbad = int((rel > 1e-8).sum())
print("1a. 4 小时 K 线按天合起来，和币安的 BTCUSDT 日线比：%d 天里 %d 天有差别（相对差 > 1e-8）%s" % (len(d1), nbad, "，最大相对差 %.1e" % float(rel.max())), flush=True)
for day in rel[rel > 1e-8].index[:5]:
    print("     %s：4 小时合起来 %s，日线 %s" % (day.date(), dd.loc[day].round(2).to_dict(), d1.loc[day].round(2).to_dict()))
ok &= nbad <= 3

# ---- 1(b). 规则代码和前三轮登记时的一字不差 ----
REGISTERED = {"zoo3.py": "4cd9f9b9876c9c9f7e4d24209f5fbe46e9f0ae88e3c92c1aff41fb125e884e1d",     # 第三轮登记时的 zoo.py
              "zoo21.py": "fc981414ed4ba042f8144db5725cac675ae3531d43589a5071267b4548c8fed0",    # 第二十一轮
              "zoo22.py": "0beccd6f4b31ae9d28875a19f728f6a703157c9f0e40f6bc392a3ca715b7cb39"}    # 第二十二轮
same = {fn: hashlib.sha256(open(os.path.join(HERE, fn), "rb").read()).hexdigest() == h for fn, h in REGISTERED.items()}
print("1b. 规则代码和前三轮登记时的 SHA-256：" + "，".join("%s %s" % (fn, "相同" if v else "不同") for fn, v in same.items()) + "；规则 %d 条" % len(POS), flush=True)
ok &= all(same.values())

# ---- 2. 未来函数 ----
subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "--dump"], check=True, env=dict(os.environ, R23_END=CUT), cwd=HERE)
zz = np.load(os.path.join(HERE, "results", "_trunc.npz"))
worst = 0.0
for k in ("A",):
    n = int(zz["n" + k])
    for a_ in ("G", "G1", "TO"):
        worst = max(worst, float(np.abs(D[a_][k][:n] - zz["%s_%s" % (a_, k)]).max()))
os.remove(os.path.join(HERE, "results", "_trunc.npz"))
print("2. 未来函数：数据截到 %s，截止日前 A 组 %d 根，%d 条规则的收益和换手最大差异 %.1e %s" % (
    CUT, int(zz["nA"]), len(POS), worst, "通过" if worst < 1e-12 else "不通过"), flush=True)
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
for k in range(180 * 6, 2900 * 6, 68 * 6):
    rr = np.roll(r, k)
    g = np.zeros(P_.shape)
    g[1:] = P_[:-1] * rr[1:, None]
    D2 = dict(G={"A": g}, G1={"A": g}, TO={"A": D["TO"]["A"]}, EX={"A": D["EX"]["A"]}, IDX={"A": D["IDX"]["A"]}, fams=D["fams"], names=D["names"],
              bench={"A": dict(BTC=rr)})
    ps_.append(R.analyze(D2, "A", nboot=2000, detail=False)["rc_p"])
ps_ = np.array(ps_)
print("4. 错位对照 %d 次（错开 180 到 2,900 天）：p 值中位数 %.2f，最小 %.3f，小于 0.05 的 %d 次" % (len(ps_), np.median(ps_), ps_.min(), int((ps_ < 0.05).sum())), flush=True)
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
for L_ in range(1, R.LAG + 1):
    s += 2.0 * (1.0 - L_ / (R.LAG + 1.0)) * (e[L_:] @ e[:-L_]) / len(e)
t2 = beta[0] / math.sqrt(s / len(e))
print("5. A 组最好的规则（%s）：超额 %.7f / %.7f（每根 K 线的均值），t %.4f / %.4f" % (D["names"][j], m[j], beta[0], t[j], t2), flush=True)
ok &= abs(m[j] - beta[0]) < 1e-12 and abs(t[j] - t2) < 1e-9
print("自检：" + ("全部通过" if ok else "有没通过的"))
sys.exit(0 if ok else 1)
