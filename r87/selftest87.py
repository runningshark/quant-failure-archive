# -*- coding: utf-8 -*-
"""第八十七轮自检：RB1 用另一种写法（分别算两条腿的资金曲线，每天按比例合并）重算；截断检验；诊断：训练段夏普。用法：py selftest87.py"""
import numpy as np, pandas as pd
import r87 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
P, _ = R.panel(); c = R.PAPER; px = P[c][(P.index >= R.START) & (P.index <= R.END)].values; n = len(c)
# 不扣成本时：每天净收益 = 多头当天收益 − 0.7 × 空头当天收益；多头 = 等权平均收益，空头 = 买入持有篮子的收益
bh = px[0] / px[0] / n; out = []
for i in range(1, len(px)):
    r = px[i] / px[i - 1] - 1; rl = r.mean(); rs = (bh * r).sum() / bh.sum(); bh = bh * (1 + r); out.append(rl - 0.7 * rs)
net, mkt = R.simulate("RB1", x=0.7, cost=0.0); ok(np.abs(np.array(out) - net.values).max() < 1e-12, "1 RB1 不扣成本：两种写法逐日一致（最大差 %.1e）" % np.abs(np.array(out) - net.values).max())
o = R.run("RB1")[0]; import json; res = json.load(open(R.os.path.join(R.HERE, "results", "results87.json"), encoding="utf-8")); ok(abs(o["alpha"] - res["RB1"]["alpha"]) < 1e-12, "2 重跑结果相同")
full, _ = R.simulate("RB2", x=1.0); old = R.END; R.END = pd.Timestamp("2021-12-31"); R._C.clear(); cut, _ = R.simulate("RB2", x=1.0); R.END = old; R._C.clear()
ok(np.abs(cut.values - full[cut.index].values).max() < 1e-12, "3 数据截到 2021 年底，之前每天的收益不变")
tr = net.index < R.SPLIT; nt, _ = R.simulate("RB1", x=0.7); sh = lambda z: z.mean() / z.std() * 365 ** .5
print("诊断（不是判定标准）：2018–2021 夏普 RB1 扣成本 %.2f，只做多等权 %.2f；2022 年起 %.2f 对 %.2f" % (sh(nt[tr]), sh(mkt[tr]), sh(nt[~tr]), sh(mkt[~tr])))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
