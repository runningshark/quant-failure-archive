# -*- coding: utf-8 -*-
"""第八十九轮自检。用法：py selftest89.py"""
import calendar, csv, datetime as dt, json, math, os
import numpy as np, pandas as pd, statsmodels.api as sm
import r89 as R
bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m, flush=True)
idx, mkt, rf = R.market(); D = [d.date() for d in idx.index]; res = json.load(open(os.path.join(R.HERE, "results", "results89.json"), encoding="utf-8"))
def same(kind, mine, **kw):
    p = R.pos_for(kind, idx, **kw); want = {D[i] for i in range(len(D) - 1) if D[i + 1] in mine}; got = {d.date() for d, v in p.items() if v == 1 and d.date() != D[-1]}; return want == got
# 圣诞：用循环按月份另算
by = {}
for d in D: by.setdefault((d.year, d.month), []).append(d)
santa = set()
for (y, m), g in by.items():
    if m == 12: santa.update(g[-5:])
    if m == 1: santa.update(g[:2])
ok(same("SANTA", santa), "1 圣诞行情的持有日用循环另算一致")
F = {dt.date.fromisoformat(r["date"]) for r in csv.DictReader(open(os.path.join(R.D, "fomc_scheduled.csv")))}; ok(same("PF1", {d for d in D if d in F}), "2 议息日用另一种写法一致（%d 个在交易日里）" % len([d for d in D if d in F]))
opx = set()
for (y, m), g in by.items():
    c = calendar.Calendar(); fr = [d for d in c.itermonthdates(y, m) if d.month == m and d.weekday() == 4][2]; opx.update(d for d in g if fr - dt.timedelta(days=fr.weekday()) <= d <= fr)
ok(same("OPX", opx), "3 期权到期周用 calendar 另算一致")
pay = set()
for (y, m), g in by.items():
    k = max([i for i, d in enumerate(g) if d.day <= 15], default=0); pay.update(g[k:k + 3])
ok(same("PAY", pay), "4 发薪日用循环另算一致")
dec = {d for d in D if d.month == 12}; ok(same("DEC", dec), "5 十二月一致")
o, df = R.evaluate(R.pos_for("SANTA", idx), mkt, rf, R.S0, R.E0, pd.Timestamp("1977-01-01")); ex = (mkt - rf)[df.index]
m = sm.OLS(df.net.values, sm.add_constant(ex.values)).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False)); ok(abs(m.tvalues[0] - o["t"]) < 1e-6 and abs(o["t"] - res["SANTA"]["t"]) < 1e-9, "6 圣诞行情的 t 和 statsmodels 一致（%.4f）" % m.tvalues[0])
# BAB：用纯 Python 另算平均和 Newey-West t
x = [float(r["bab"]) - 0.02 / 252 for r in csv.DictReader(open(os.path.join(R.D, "aqr_bab_usa_daily.csv"))) if "1931-01-01" <= r["date"] <= "2026-09-30"]
n = len(x); mu = sum(x) / n; e = [v - mu for v in x]; s = sum(v * v for v in e) / n
for l in range(1, 11): s += 2 * (1 - l / 11) * sum(e[i] * e[i - l] for i in range(l, n)) / n
ok(abs(mu * 252 - res["BAB"]["mean"]) < 1e-12 and abs(mu / math.sqrt(s / n) - res["BAB"]["t"]) < 1e-6, "7 BAB 平均 %.4f、t %.4f 用纯 Python 另算一致" % (mu * 252, mu / math.sqrt(s / n)))
for a, b in (("1931-01-01", "1976-12-31"), ("1977-01-01", "2026-09-30")):
    z = [float(r["bab"]) - 0.02 / 252 for r in csv.DictReader(open(os.path.join(R.D, "aqr_bab_usa_daily.csv"))) if a <= r["date"] <= b]; print("   BAB %s 到 %s：%d 天，年化 %.2f%%" % (a, b, len(z), 100 * 252 * sum(z) / len(z)))
cut = R.pos_for("VB1", idx[:"1976-12-31"]).dropna(); full = R.pos_for("VB1", idx); ok((cut == full[cut.index]).all(), "8 波动率突破：截到 1976 年底，之前的仓位不变")
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
