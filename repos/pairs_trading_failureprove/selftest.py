# -*- coding: utf-8 -*-
"""
自检。用法： py selftest.py
1. 未来函数：把数据截到 2024-06-30 重算，截止日之前三个候选每天的目标仓位必须完全不变。
2. S3（ETH/BTC 比值）用最直白的逐日循环重写一遍，仓位必须逐日相同。
3. S1 某一次选对：用逐对循环重算平方和，选出来的 10 对必须相同。
4. 随机配对对照：把选对换成随机挑 10 对，其余规则不变，零成本下 t 值应该在 0 附近。
"""
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd

CUT = "2024-06-30"
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) > 1 and sys.argv[1] == "--dump":
    import specs as R
    pd.to_pickle({s["id"]: R.weights(s)[0] for s in R.SPECS}, os.path.join(HERE, "results", "_trunc.pkl"))
    sys.exit(0)
import specs as R       # noqa: E402
import study as S       # noqa: E402

ok = True
subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "--dump"], check=True, env=dict(os.environ, R5_END=CUT), cwd=HERE)
tr = pd.read_pickle(os.path.join(HERE, "results", "_trunc.pkl"))
os.remove(os.path.join(HERE, "results", "_trunc.pkl"))
last = max(d for d in R.FORM_DAYS if R.IDX[d] <= pd.Timestamp(CUT))
for s in R.SPECS:
    a = R.weights(s)[0]
    a = a[a.index <= CUT]
    b = tr[s["id"]].reindex(index=a.index, columns=a.columns).fillna(0.0)
    d = float(np.abs(a.values - b.values).max())
    print("1. 未来函数 %s：仓位最大差异 %.1e %s" % (s["id"], d, "通过" if d < 1e-12 else "不通过"))
    ok &= d < 1e-12
# 2. S3 逐日循环
e, b = R.P.close["ETHUSDT"].values, R.P.close["BTCUSDT"].values
pos, out = 0, []
for i in range(len(e)):
    if i < 89 or not all(np.isfinite(e[i - 89:i + 1])) or not all(np.isfinite(b[i - 89:i + 1])):
        pos = 0
        out.append(0.0)
        continue
    w = [math.log(e[k] / b[k]) for k in range(i - 89, i + 1)]
    m = sum(w) / 90
    sd = math.sqrt(sum((x - m) ** 2 for x in w) / 89)
    z = (w[-1] - m) / sd
    if pos != 0 and z * pos >= 0:
        pos = 0
    if pos == 0 and abs(z) > 2:
        pos = -1 if z > 0 else 1
    out.append(pos * 0.5)
W3 = R.ratio_weights()[0]["ETHUSDT"].values
d = float(np.abs(W3 - np.array(out)).max())
print("2. S3 逐日循环重写：仓位最大差异 %.1e" % d)
ok &= d < 1e-12
# 3. S1 一次选对
t = R.FORM_DAYS[40]
cols = [j for j in np.where(R.POOL[t])[0] if np.isfinite(R.CV[t - 179:t + 1, j]).all()]
c = []
for x in range(len(cols)):
    for y in range(x + 1, len(cols)):
        na, nb = R.CV[t - 179:t + 1, cols[x]] / R.CV[t - 179, cols[x]], R.CV[t - 179:t + 1, cols[y]] / R.CV[t - 179, cols[y]]
        c.append((sum((p - q) ** 2 for p, q in zip(na, nb)), cols[x], cols[y]))
c.sort()
used, mine = {}, []
for _, i, j in c:
    if used.get(i, 0) < 2 and used.get(j, 0) < 2 and len(mine) < 10:
        mine.append((i, j))
        used[i], used[j] = used.get(i, 0) + 1, used.get(j, 0) + 1
same = mine == [(i, j) for i, j, _ in R.pairs_dist(t, 180, 10)]
print("3. S1 选对（%s）逐对循环重算：%s" % (R.IDX[t].date(), "10 对完全相同" if same else "不一致"))
ok &= same
# 4. 随机配对对照
rng = np.random.default_rng(5)
real = R.pairs_dist
ts = []
for _ in range(60):
    def fake(t, form, n_pairs, _real=real):
        cols = [j for j in np.where(R.POOL[t])[0] if np.isfinite(R.CV[t - form + 1:t + 1, j]).all()]
        out_ = []
        for _k in range(n_pairs):
            i, j = rng.choice(cols, 2, replace=False)
            n = R.CV[t - form + 1:t + 1]
            out_.append((int(i), int(j), float((n[:, i] / n[0, i] - n[:, j] / n[0, j]).std())))
        return out_
    R.pairs_dist = fake
    W, _ = R.pair_weights("dist")
    r, _ = S.simulate(W, R.P.ret, F=None, cost=0.0, rebal=R.P.daily, start=R.START)
    ts.append(S.nw_t(r.values))
R.pairs_dist = real
ts = np.array(ts)
print("4. 随机配对 60 次（零成本、不计资金费）：t 值平均 %.2f，标准差 %.2f，范围 %.2f 到 %.2f" % (ts.mean(), ts.std(), ts.min(), ts.max()))
print("自检：" + ("全部通过" if ok else "有没通过的"))
sys.exit(0 if ok else 1)
