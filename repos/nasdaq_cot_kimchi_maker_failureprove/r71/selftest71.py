# -*- coding: utf-8 -*-
"""第七十一轮自检。用法：py selftest71.py"""
import csv, gzip, math, os
import numpy as np, pandas as pd
import r71 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
D = R.D
# 1. NQ1 用循环另算
nq = [(r["observation_date"], r["NASDAQCOM"]) for r in csv.DictReader(open(os.path.join(D, "NASDAQCOM.csv"))) if r["NASDAQCOM"] not in ("", ".")]
cm = {r["time"]: float(r["PriceUSD"]) for r in csv.DictReader(open(os.path.join(D, "coinmetrics_btc.csv")))}
keys = sorted(cm); ix = {k: i for i, k in enumerate(keys)}
def sig(day):
    i = ix.get(day)
    if i is None or i < 50: return None
    p = [cm[keys[j]] for j in range(i - 49, i + 1)]
    return cm[keys[i]] > sum(p) / 50 and cm[keys[i]] / cm[keys[i - 20]] - 1 > 0
pos = {}; cur = None; lastwk = None
for d, _ in nq:
    t = pd.Timestamp(d); wk = t.to_period("W-SUN")
    if wk != lastwk:
        s = sig(str((t - pd.Timedelta(days=1)).date()))
        if s is not None: cur = float(s)
        lastwk = wk
    pos[t] = cur
a = R.nq1_pos(); z = [t for t in a.index if "2014-01-02" <= str(t.date()) <= "2026-05-22"]
ok(all(pos[t] == a[t] for t in z), "1 NQ1 每周的仓位用循环另算：%d 天一致" % len(z))
# 2. NQ2 用 numpy 另算
c = R.btc_h1(); v = c.values; n = 720; out = {}
cs, cs2 = np.cumsum(np.r_[0, v]), np.cumsum(np.r_[0, v * v])
for i in np.where(c.index.hour == 19)[0]:
    if i + 1 < n: continue
    m = (cs[i + 1] - cs[i + 1 - n]) / n; sd = math.sqrt(max((cs2[i + 1] - cs2[i + 1 - n]) / n - m * m, 0))
    out[c.index[i].normalize()] = 0.0 if v[i] < m - 2 * sd else 1.0
b = R.nq2_pos(); z = [t for t in b.index if t >= pd.Timestamp("2017-10-02") and t in out and not np.isnan(b[t])]
ok(sum(out[t] != b[t] for t in z) == 0, "2 NQ2 用累加和另算布林带：%d 天，不一致 %d 天" % (len(z), sum(out[t] != b[t] for t in z)))
# 3. 挂单用纯循环另算
for sym in ("BTCUSDT", "ETHUSDT"):
    rows = list(csv.DictReader(gzip.open(os.path.join(D, "m30_%s.csv.gz" % sym), "rt"))); res = []
    for i, r in enumerate(rows):
        t = int(r["t"]) // 60000
        if t % 1440 != 21 * 60 or i + 4 > len(rows) or int(rows[i + 3]["t"]) // 60000 - t != 90: continue
        L = float(r["o"]); lo = min(float(rows[i + k]["l"]) for k in range(4))
        if lo < L and t >= 18323 * 1440: res.append(float(rows[i + 3]["c"]) / L - 1)
    e = R.maker_trades(sym); e = e[e.filled & (e.t >= "2020-03-02")]
    ok(len(res) == len(e) and max(abs(x - y) for x, y in zip(res, e.gross)) < 1e-12, "3 %s 挂单成交和收益用循环另算：%d 笔一致" % (sym, len(e)))
# 4. 统计量
o, df = R.run_nq1(); import statsmodels.api as sm
px, rf = R.nasdaq(); ex = (px.pct_change() - rf)[df.index]; mm = sm.OLS(df.net.values, sm.add_constant(ex.values)).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False))
ok(abs(mm.tvalues[0] - o["t"]) < 1e-6, "4 NQ1 择时超额的 t 和 statsmodels 一致（差 %.1e）" % abs(mm.tvalues[0] - o["t"]))
# 5. 截短数据
full1, full2 = R.nq1_pos(), R.nq2_pos(); fm = R.maker_trades("BTCUSDT"); o1, o2, o3 = R.btc_cm, R.btc_h1, R.m30
CUT = pd.Timestamp("2021-06-30"); cmx, h1x, mx = R.btc_cm(), R.btc_h1(), R.m30("BTCUSDT")
R.btc_cm = lambda: cmx[:CUT]; R.btc_h1 = lambda: h1x[:CUT + pd.Timedelta(hours=23)]; R.m30 = lambda s: mx[:CUT + pd.Timedelta(hours=23, minutes=30)]
c1, c2, c3 = R.nq1_pos(), R.nq2_pos(), R.maker_trades("BTCUSDT"); z1 = c1.index[(c1.index <= CUT) & c1.notna().values]; z2 = c2.index[(c2.index <= CUT) & c2.notna().values]
ok((c1[z1] == full1[z1]).all() and (c2[z2] == full2[z2]).all() and (c3.gross.fillna(9).values == fm.gross.fillna(9).values[:len(c3)]).all(), "5 数据截到 2021-06-30：之前 NQ1 %d 天、NQ2 %d 天的仓位，挂单 %d 天的结果都不变" % (len(z1), len(z2), len(c3)))
R.btc_cm, R.btc_h1, R.m30 = o1, o2, o3
# 6. 安慰剂
rng = np.random.RandomState(71); x = ex; ts = []
for q in range(300):
    p = np.zeros(len(x)); cuts = np.sort(rng.choice(np.arange(1, len(x)), 140, replace=False)); s = float(rng.randint(2)); last = 0
    for cc in list(cuts) + [len(x)]: p[last:cc] = s; s = 1 - s; last = cc
    pp = pd.Series(p, x.index); held = pp.shift(1).fillna(pp.iloc[0]); net = held * x; ts.append(R.ols_alpha(net.values, x.values)[2])
ts = np.array(ts); ok(abs(ts.mean()) < 0.3 and (ts >= R.HURDLE).mean() < 0.01, "6 和价格无关的随机仓位（换 140 次，不扣成本；扣成本时随机仓位本来就该略负）：t 平均 %+.2f、标准差 %.2f" % (ts.mean(), ts.std()))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
