# -*- coding: utf-8 -*-
"""
自检。用法： py selftest.py
1. （有逐笔成交时）挑 8 个周五，用最直白的循环从逐笔成交重新选行权价、算均价，必须和 select() 的结果一致。
2. 看涨和看跌的价差应该约等于现货价减行权价（买卖权平价），说明美元折算和选价没有弄错。
3. 收到的权利金应该和用成交时的隐含波动率按 Black-Scholes 算出来的跨式价格接近。
4. 对冲之后的周收益波动应该明显小于不对冲的；对冲价全部等于进场价、到期价也等于进场价时，对冲盈亏应为 0。
"""
import math
import sys

import numpy as np
import pandas as pd

import specs as R

ok = True
if R.HAVE_RAW:
    bad = 0
    for cur in ("BTC", "ETH"):
        T, deliv, _ = R.raw(cur)
        sel = R.select(cur, "am", "sell", "straddle").set_index("friday")
        for f in list(sel.index[::max(1, len(sel) // 4)])[:4]:
            g = T[(T.friday == f) & (T.hour >= 8.5) & (T.hour < 12.5)]
            idx = sorted(g.index_price)[len(g) // 2] if len(g) % 2 else sum(sorted(g.index_price)[len(g) // 2 - 1:len(g) // 2 + 1]) / 2.0
            legs = {}
            for row in g.itertuples():
                if row.direction == "sell":
                    legs.setdefault((row.strike, row.type), []).append(row)
            ks = sorted(k for (k, tp) in legs if tp == "C" and (k, "P") in legs)
            k = min(ks, key=lambda x: abs(x - idx))
            vw = lambda rows: sum(x.price * x.index_price * x.amount for x in rows) / sum(x.amount for x in rows)
            c, p = vw(legs[(k, "C")]), vw(legs[(k, "P")])
            both = legs[(k, "C")] + legs[(k, "P")]
            s0 = sum(x.index_price * x.amount for x in both) / sum(x.amount for x in both)
            x = sel.loc[f]
            if not (k == x.kc and abs(c / x.call_usd - 1) < 1e-9 and abs(p / x.put_usd - 1) < 1e-9 and abs(s0 / x.s0 - 1) < 1e-9):
                bad += 1
    print("1. 从逐笔成交用循环重算 8 个周五：%s" % ("全部一致" if not bad else "%d 个不一致" % bad))
    ok &= bad == 0
else:
    print("1. 跳过：没有逐笔成交（运行 download_data.py 下载之后可以查这一项）")

for cur in ("BTC", "ETH"):
    t = R.table(cur, "am", "sell", "straddle")
    par = ((t.call_usd - t.put_usd) - (t.s0 - t.kc)).abs() / t.s0
    tau = ((t.expiry - pd.Timestamp(0)).dt.total_seconds() + 8 * 3600 - t.t_entry) / R.YEAR
    bs = []
    for x, ta in zip(t.itertuples(), tau):
        d1 = (math.log(x.s0 / x.kc) + 0.5 * x.iv ** 2 * ta) / (x.iv * math.sqrt(ta))
        d2 = d1 - x.iv * math.sqrt(ta)
        call = x.s0 * R.ncdf(d1) - x.kc * R.ncdf(d2)
        bs.append((call + call - x.s0 + x.kc) / (x.call_usd + x.put_usd))
    w = R.weeks(cur)
    print("%s：2. 平价偏差中位数 %.3f%%（占现货价）；3. Black-Scholes 价格 ÷ 实收权利金 中位数 %.3f；4. 周收益标准差 不对冲 %.2f%% → 对冲 %.2f%%" % (
        cur, 100 * par.median(), float(np.median(bs)), 100 * w.r.std(), 100 * w.rh.std()))
    ok &= par.median() < 0.005 and 0.93 < np.median(bs) < 1.07 and w.rh.std() < w.r.std()
t = R.table("BTC", "am", "sell", "straddle").iloc[:50].copy()
for k in range(1, 7):
    t["p%d" % k] = t.s0
t["st"] = t.s0
keep = (R.HAVE_RAW, dict(R._SEL))
R.HAVE_RAW, R._SEL = False, {"all": t.assign(cur="BTC", window="am", mode="sell", kind="straddle")}
w0 = R.weeks("BTC")
R.HAVE_RAW, R._SEL = keep[0], keep[1]
z = float((w0.hedge_pnl.abs()).max())
print("4. 价格不动时对冲盈亏的最大绝对值 %.1e" % z)
ok &= z < 1e-12
print("自检：" + ("全部通过" if ok else "有没通过的"))
sys.exit(0 if ok else 1)
