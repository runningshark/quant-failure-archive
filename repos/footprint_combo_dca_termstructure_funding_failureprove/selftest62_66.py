# -*- coding: utf-8 -*-
"""第六十二到六十六轮的自检。用法：py selftest62_66.py"""
import csv, json, math, os
import numpy as np, pandas as pd
import pa_engine as G, specs62 as X, signals62 as Z, r64, r65, r66
HERE = os.path.dirname(os.path.abspath(__file__)); ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("通过 " if cond else "不通过 ") + name, flush=True)
def cut(S, n):
    C = G.Series()
    for k, v in S.__dict__.items(): setattr(C, k, v[:n] if isinstance(v, np.ndarray) else v)
    C.n = n; return C
same = lambda a, b: np.array_equal(a, b, equal_nan=True)
# 1. 截短数据后信号不变
for kind in Z.SIG:
    good, n = True, 0
    for S in X.SERIES:
        full = Z.SIG[kind](S)
        for m in (S.n // 3, S.n - 1000):
            part = Z.SIG[kind](cut(S, m)); good &= all(same(p, f[:m]) for p, f in zip(part, full)); n += int((part[0] != 0).sum())
    check("62/63 截短后信号不变 %s（比了 %d 个信号）" % (kind, n), good)
# 2. Footprint：抽 300 个小时用最笨的循环重算
rs = np.random.RandomState(62); bad = 0
for S in X.SERIES:
    sb, ss, dr = Z.footprint(S); t, c, qv, tb = Z._M1[S.sym]; pos = {int(k): i for i, k in enumerate(t)}
    hrs = np.r_[rs.choice(np.flatnonzero(sb | ss), 100, replace=False), rs.choice(S.n, 50, replace=False)]
    for i in hrs:
        m0 = int(S.t[i] // 60000); idx = [pos[m] for m in range(m0, m0 + 60) if m in pos]
        if len(idx) < 50: bad += sb[i] or ss[i]; continue
        cells = {}; tot = buy = 0.0
        for j in idx:
            r = math.floor(math.log(c[j]) / math.log(1.001)); up = 1.0 if c[j] > c[j - 1] else (0.0 if c[j] < c[j - 1] else 0.5)
            v = cells.setdefault(r, [0.0, 0.0]); v[0] += qv[j]; v[1] += qv[j] * up; tot += qv[j]; buy += tb[j]
        fl = {r: (1 if 2 * v[1] - v[0] > 0 else -1) for r, v in cells.items() if v[0] >= 0.02 * tot and abs(2 * v[1] - v[0]) >= 0.7 * v[0] and 2 * v[1] != v[0]}
        B = any(all(fl.get(r + q) == 1 for q in range(3)) for r in fl); Sx = any(all(fl.get(r + q) == -1 for q in range(3)) for r in fl)
        bad += (B != sb[i]) or (Sx != ss[i]) or abs((2 * buy - tot) / tot - dr[i]) > 1e-9
check("62 Footprint 抽 300 个小时用循环重算（堆叠失衡、整根的买卖差），不一致的 %d 个" % bad, bad == 0)
# 3. 组合规则：在信号上按文字核对
bad = n = 0
for S in X.SERIES:
    c = pd.Series(S.c); ema = lambda k: c.ewm(span=k, adjust=False).mean()
    d = c.diff(); au = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); ad = (-d).clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); rsi = 100 - 100 / (1 + au / ad)
    mid, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0); av = pd.Series(S.qv).rolling(20).mean().shift(1)
    sig = Z.sig_rsi_bb_vol(S)[0]
    for t in np.flatnonzero(sig)[200:]:
        ok = S.qv[t] > 1.5 * av[t] and ((c[t] < mid[t] - 2 * sd[t] and rsi[t] < 31) if sig[t] > 0 else (c[t] > mid[t] + 2 * sd[t] and rsi[t] > 69)); bad += not ok; n += 1      # RSI 的起点算法略有不同，留 1 个点的余量
    for kind, base in (("cam4_mtf", Z.sig_cam4(S)[0]), ("mama_mtf", Z.sig_mama(S)[0])):
        sg = Z.SIG[kind](S)[0]; e200 = Z._ema(S.c, 200)
        for t in np.flatnonzero(base):
            keep = S.bias[t] == base[t] and (kind == "cam4_mtf" or (e200[t] == e200[t] and base[t] * (S.c[t] - e200[t]) > 0)); bad += (sg[t] != (base[t] if keep else 0)); n += 1
        bad += int((sg[base == 0] != 0).sum())
check("63 组合规则在 %d 个信号上按登记的文字核对，不符合的 %d 个" % (n, bad), bad == 0)
# 4. 机器人：另写一遍（按“一轮一轮”走）
for sp in r64.SPECS:
    S = r64.series(sp["sym"]); sizes = [1, 1, 2, 4, 8, 16]; t = 0; deals = []; n = S.n
    while t < n:
        if not S.inu[t]: t += 1; continue
        base = S.o[t]; units = 1 / base; cost = 1.0; k = 1; t0 = t; done = False
        while t < n and not done:
            f = False
            while k < 6 and S.l[t] <= base * (1 - 0.02 * k): px = min(S.o[t], base * (1 - 0.02 * k)); units += sizes[k] / px; cost += sizes[k]; k += 1; f = True
            tg = cost / units * 1.015
            if S.h[t] >= tg and not f: deals.append((int(S.t[t0]), int(S.t[t]), k, (units * max(S.o[t], tg) - cost) / 32)); done = True
            t += 1
    _, _, _, d = r64.bot(sp["sym"])
    check("64-%s 机器人另写一遍：%d 轮的开始、结束、成交次数、每轮收益一致" % (sp["id"], len(d)), len(deals) == len(d) and all(a[0] == b.start and a[1] == b.end and a[2] == b.fills and abs(a[3] - b.ret) < 1e-12 for a, b in zip(deals, d.itertuples())))
# 5. 期限结构：门槛只用以前的数据；每周的 ratio 另算
for sp in r65.SPECS:
    r, und, on, w = r65.run(sp["cur"]); w0 = r65.table(sp["cur"]); ratio = (w0.iv1w / w0.dvol).values; exp = []
    for i in range(len(ratio)): exp.append(None if i < 26 else bool(ratio[i] < np.median(ratio[i - 26:i])))
    exp = [e for e in exp if e is not None]
    T, _ = r65.r51.data(sp["cur"]); f = w0.friday.iloc[100]; g = T[(T.friday == f) & (T.hour >= 8.5) & (T.hour < 12.5)]; g = g[(g.strike / g.index_price - 1).abs() <= 0.03]
    dv = pd.read_csv(os.path.join(HERE, "data", "dvol_%s.csv" % sp["cur"])); row = dv[dv.time_ms + 43200000 <= int(f.value // 10 ** 6)].iloc[-1]
    check("65-%s 门槛用循环另算（只用之前 26 周），%d 周一致；抽一周核对隐含波动率和 DVOL" % (sp["id"], len(exp)), exp == list(on.values) and abs(g.iv.median() - w0.iv1w.iloc[100]) < 1e-9 and abs(row.close - w0.dvol.iloc[100]) < 1e-9)
# 6. 资金费差：不用 pandas 另写一遍
for sp in r66.SPECS:
    cur = sp["cur"]; b = {}
    for row in csv.DictReader(open(os.path.join(HERE, "data", "funding_daily.csv"))):
        if row[cur + "USDT"]: b[row[""]] = float(row[cur + "USDT"])
    dd = {}
    for row in csv.DictReader(open(os.path.join(HERE, "data", "deribit_funding_%s.csv" % cur))):
        day = pd.Timestamp(int(row["time_ms"]) - 3600000, unit="ms").strftime("%Y-%m-%d"); v = dd.setdefault(day, [0.0, 0]); v[0] += float(row["interest_1h"]); v[1] += 1
    days = [d for d in sorted(b) if d in dd and dd[d][1] >= 20 and "2020-04-01" <= d <= "2026-10-31"]; df = [b[d] - dd[d][0] for d in days]
    side, s, net = [], 0.0, []
    for i in range(len(df)):
        if i >= 6:
            m = math.fsum(df[i - 6:i + 1]) / 7
            if abs(m) > 0: s = 1.0 if m > 0 else -1.0
        side.append(s); held = side[i - 1] if i else 0.0; net.append(held * df[i] - 0.001 * abs(s - held))
    r, sd, d0 = r66.run(cur)
    check("66-%s 不用 pandas 另写一遍：%d 天的方向和净收益一致" % (sp["id"], len(days)), len(days) == len(r) and np.array_equal(np.array(side), sd.values) and np.allclose(net, r.values, atol=1e-12))
print("全部通过" if ok_all else "有不通过的")
