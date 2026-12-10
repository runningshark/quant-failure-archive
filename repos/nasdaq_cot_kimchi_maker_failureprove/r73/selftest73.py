# -*- coding: utf-8 -*-
"""第七十三轮自检。用法：py selftest73.py"""
import bisect, csv, os, statistics
import numpy as np, pandas as pd
import r73 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
fx = [(r["observation_date"], float(r["DEXKOUS"])) for r in csv.DictReader(open(os.path.join(R.D, "DEXKOUS.csv"))) if r["DEXKOUS"] not in ("", ".")]
fd = [a for a, _ in fx]
for coin in ("BTC", "ETH"):
    up = {r["date"]: float(r["close_krw"]) for r in csv.DictReader(open(os.path.join(R.D, "upbit_KRW-%s.csv" % coin)))}
    bn = {str(pd.Timestamp(int(r["open_time"]), unit="ms").date()): float(r["close"]) for r in csv.DictReader(open(os.path.join(R.D, "spot_%sUSDT.csv" % coin)))}
    mine = {}
    for d in sorted(set(up) & set(bn)):
        i = bisect.bisect_left(fd, d) - 1
        if i >= 0: mine[d] = up[d] / (bn[d] * fx[i][1]) - 1
    p = R.premium(coin); z = [str(t.date()) for t in p.index]
    ok(len(z) == len(mine) and max(abs(mine[d] - p[pd.Timestamp(d)]) for d in z) < 1e-12, "1 %s 溢价用循环另算：%d 天一致（汇率严格用前一天以前的）" % (coin, len(z)))
    ks = sorted(mine); v = [mine[k] for k in ks]; a7 = [np.nan] * 6 + [sum(v[i - 6:i + 1]) / 7 for i in range(6, len(v))]; pos = {}
    for i in range(len(v)):
        if i >= 6 + 365:
            med = statistics.median(a7[i - 365:i]); pos[ks[i]] = float(a7[i] < med)
    q = R.pos_kp("KP1", coin).dropna(); zz = [str(t.date()) for t in q.index]
    ok(all(pos[d] == q[pd.Timestamp(d)] for d in zz) and len(zz) == len(pos), "2 %s KP1 的仓位用 statistics.median 另算：%d 天一致" % (coin, len(zz)))
# 3. KP2 的状态机
p = R.premium("BTC").rolling(7).mean(); v = p.values; q2 = R.pos_kp("KP2"); st = 1.0; bad2 = 0; n2 = 0
for i in range(7 + 365, len(v)):
    w = [x for x in v[i - 365:i]]; hi = float(np.quantile(w, 0.9)); md = statistics.median(w)
    if st == 1.0 and v[i] >= hi: st = 0.0
    elif st == 0.0 and v[i] <= md: st = 1.0
    bad2 += st != q2.iloc[i]; n2 += 1
ok(bad2 == 0, "3 KP2 的进出用循环另算：%d 天，不一致 %d 天" % (n2, bad2))
# 4. 截短数据
full = {(k, c): R.pos_kp(k, c) for k, c, _, _ in R.SPECS}; ob = R.binance; CUT = pd.Timestamp("2022-06-30"); R.binance = lambda coin, _o=ob: _o(coin)[:CUT]
okk = all((R.pos_kp(k, c).dropna() == full[(k, c)][R.pos_kp(k, c).dropna().index]).all() for k, c, _, _ in R.SPECS); R.binance = ob
ok(okk, "4 价格截到 2022-06-30：之前的仓位都不变（第一次跑时核对代码按规则名存结果，BTC 的被 ETH 覆盖，改成按规则名加币种）")
# 5. 安慰剂（不扣成本）
px = R.binance("BTC"); r = px.pct_change()[R.START:R.END].dropna(); rng = np.random.RandomState(73); ts = []
for k in range(300):
    pp = np.zeros(len(r)); cuts = np.sort(rng.choice(np.arange(1, len(r)), 137, replace=False)); s = float(rng.randint(2)); last = 0
    for cc in list(cuts) + [len(r)]: pp[last:cc] = s; s = 1 - s; last = cc
    net = pd.Series(pp, r.index).shift(1).fillna(0) * r; ts.append(R.ols_alpha(net.values, r.values)[2])
ts = np.array(ts); ok(abs(ts.mean()) < 0.3, "5 和价格无关的随机仓位（换 137 次，不扣成本）：t 平均 %+.2f、标准差 %.2f" % (ts.mean(), ts.std()))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
