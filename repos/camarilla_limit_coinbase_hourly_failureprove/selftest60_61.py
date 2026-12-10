# -*- coding: utf-8 -*-
"""第六十、六十一轮的自检。用法：py selftest60_61.py
第六十轮：1. 截短数据后，截短点以前成交的交易完全不变；2. 每条抽 300 笔，按登记的文字直接从前一天的 K 线重算枢轴点、检查成交条件和成交价，再一根一根重走出场。
第六十一轮：3. R1、R3 不用 pandas 另写一遍，仓位和每天的净收益逐天一致；4. 截短数据后以前的仓位不变。"""
import csv, json, math, os
import numpy as np, pandas as pd
import pa_engine as G, specs60 as X, r61
HERE = os.path.dirname(os.path.abspath(__file__))
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("通过 " if cond else "不通过 ") + name, flush=True)
def cut(S, n):
    C = G.Series()
    for k, v in S.__dict__.items(): setattr(C, k, v[:n] if isinstance(v, np.ndarray) else v)
    C.n = n; return C
full_series = X.SERIES
cols = ["sym", "e", "x", "d", "F", "E", "S", "T", "D", "px", "R_gross", "R_net"]
for sp in X.SPECS:
    full = X.run(sp); good = True; n = 0
    for frac in (0.4, 0.75):
        X.SERIES = [cut(S, int(S.n * frac)) for S in full_series]
        part = X.run(sp); X.SERIES = full_series
        for S in full_series:
            lim = int(S.n * frac) - 60
            a = full[(full.sym == S.sym) & (full.x < lim)][cols].reset_index(drop=True); b = part[(part.sym == S.sym) & (part.x < lim)][cols].reset_index(drop=True)
            good &= a.equals(b); n += len(a)
    check("60-%s 截短数据后，之前平仓的 %d 笔交易完全不变" % (sp["id"], n), good)
    by = {S.sym: S for S in full_series}; bad = 0; pick = full.sample(300, random_state=60)
    for _, r in pick.iterrows():
        S = by[r.sym]; u, d = int(r.e), int(r.d); dk = S.t // G.DAY
        prev = np.flatnonzero(dk == dk[u] - 1); today = np.flatnonzero((dk == dk[u]) & (np.arange(S.n) < u))
        H, L_, C = S.h[prev].max(), S.l[prev].min(), S.c[prev[-1]]; R = H - L_
        h3, l3, h4, l4 = C + R * 1.1 / 4, C - R * 1.1 / 4, C + R * 1.1 / 2, C - R * 1.1 / 2
        if sp["kind"] == "fade":
            A = S.atr[prev[-1]]; Ep, Sp = (l3, l4 - 0.1 * A) if d > 0 else (h3, h4 + 0.1 * A)
            o0 = S.o[today[0]] if len(today) else S.o[u]
            touched = lambda i: (S.l[i] <= l3) if d > 0 else (S.h[i] >= h3)
            # “同一根两边都碰到的都不做”指两边的挂单都还在的时候；另一边当天已经碰过（成交过）或者开盘就在线外面（没挂）的，这一根只剩这一边的单
            other_gone = ((o0 >= h3) if d > 0 else (o0 <= l3)) or any(((S.h[i] >= h3) if d > 0 else (S.l[i] <= l3)) for i in today)
            ok = len(prev) >= 20 and touched(u) and (other_gone or not ((S.l[u] <= l3) and (S.h[u] >= h3))) and not ((o0 <= l3) if d > 0 else (o0 >= h3))
            # 当天之前碰到过这一边的，只能是因为当时有持仓（没有成交）；这里只检查这一笔自己的条件
        else:
            t = int(r.sig); A = S.atr[t]; Ep, Sp = (h4, h3 - 0.1 * A) if d > 0 else (l4, l3 + 0.1 * A)
            tb = np.flatnonzero((dk == dk[t]) & (np.arange(S.n) < t))
            pt = np.flatnonzero(dk == dk[t] - 1); Ht, Lt, Ct = S.h[pt].max(), S.l[pt].min(), S.c[pt[-1]]; Rt = Ht - Lt
            ok = ((S.c[t] > Ct + Rt * 0.55) if d > 0 else (S.c[t] < Ct - Rt * 0.55)) and not any((S.c[i] > Ct + Rt * 0.55 or S.c[i] < Ct - Rt * 0.55) and S.atr[i] > 0 for i in tb) and 1 <= u - t <= 6
            ok &= not any(((S.l[i] <= Ct + Rt * 0.55) if d > 0 else (S.h[i] >= Ct - Rt * 0.55)) for i in range(t + 1, u)) and ((S.l[u] <= Ep) if d > 0 else (S.h[u] >= Ep))
            Ep, Sp = (Ct + Rt * 0.55, Ct + Rt * 0.275 - 0.1 * A) if d > 0 else (Ct - Rt * 0.55, Ct - Rt * 0.275 + 0.1 * A)
        D = d * (Ep - Sp)
        if D < 0.5 * A: D = 0.5 * A; Sp = Ep - d * D
        F = min(S.o[u], Ep) if d > 0 else max(S.o[u], Ep); Tp = Ep + d * 2 * D
        ok &= D <= 3 * A + 1e-12 and abs(F - r.F) < 1e-9 and abs(Sp - r.S) < 1e-9 and abs(Tp - r["T"]) < 1e-9
        x = px = None
        for i in range(u, min(u + 48, S.n)):
            if i > u and ((S.o[i] <= Sp) if d > 0 else (S.o[i] >= Sp)): x, px = i, S.o[i]; break
            if i > u and ((S.o[i] >= Tp) if d > 0 else (S.o[i] <= Tp)): x, px = i, S.o[i]; break
            if (S.l[i] <= Sp) if d > 0 else (S.h[i] >= Sp): x, px = i, (min(F, Sp) if d > 0 else max(F, Sp)) if i == u else Sp; break
            if i > u and ((S.h[i] >= Tp) if d > 0 else (S.l[i] <= Tp)): x, px = i, Tp; break
        if x is None: x = min(u + 47, S.n - 1); px = S.c[x]
        cin, cout = 0.0002, (0.0002 if (px == Tp or (x > u and ((S.o[x] >= Tp) if d > 0 else (S.o[x] <= Tp)))) else 0.0010)
        net = (d * (px / F - 1) - cin - cout - d * S.fh[u:x + 1].sum()) * F / D
        ok &= x == int(r.x) and abs(d * (px - F) / D - r.R_gross) < 1e-9 and abs(net - r.R_net) < 1e-9
        bad += not ok
    check("60-%s 抽 300 笔按登记的文字重算（枢轴点、成交、止损止盈、出场、净 R），不一致的 %d 笔" % (sp["id"], bad), bad == 0)

# ---------- 第六十一轮 ----------
def rd(fn, tcol, unit):
    out = {}
    for r in csv.DictReader(open(os.path.join(HERE, "data", fn))):
        t = int(r[tcol]) // (1000 if unit == "ms" else 1)
        if t % 3600: continue                        # 2018-02-09 到 02-11 币安有 43 根小时线不是整点开始的（停机恢复之后），主程序把它们当成缺的，这里也一样
        out[t // 3600 + 1] = float(r["close"])       # 键：收盘时刻（从 1970 年起第几个小时）
    return out
res = json.load(open(os.path.join(HERE, "results", "results61.json"), encoding="utf-8"))
for sp in r61.SPECS:
    coin = sp["kw"]["coin"]; b, c = rd("spot1h_%sUSDT.csv" % coin, "open_time", "ms"), rd("coinbase1h_%sUSD.csv" % coin, "time", "s")
    if sp["f"] == "daily":
        d0 = int(pd.Timestamp("2017-08-17").value // 10 ** 9 // 86400); d1 = int(pd.Timestamp("2026-10-31").value // 10 ** 9 // 86400)
        snap = {}
        for D in range(d0, d1 + 1):
            h = D * 24 + 23                          # 第 D 天 23 点
            if h in b and h in c: snap[D] = c[h] / b[h] - 1.0
        dec, lastpx, last = {}, {}, None
        for D in range(d0, d1 + 1):
            w = [snap[k] for k in range(D - 29, D + 1) if k in snap]
            if D in snap and len(w) >= 27: dec[D] = 1.0 if snap[D] - math.fsum(w) / len(w) > 0 else 0.0
            elif (D - 1) in dec: dec[D] = dec[D - 1]
            h = (D + 1) * 24; last = b.get(h, last); lastpx[D] = last
        s0 = int(pd.Timestamp("2017-10-01").value // 10 ** 9 // 86400); ds = [D for D in range(s0, d1 + 1) if D in dec]
        net = np.array([dec[ds[i - 1]] * (lastpx[ds[i]] / lastpx[ds[i] - 1] - 1) - 0.001 * abs(dec[ds[i]] - dec[ds[i - 1]]) for i in range(1, len(ds))]); ret = np.array([lastpx[D] / lastpx[D - 1] - 1 for D in ds[1:]])
        d1_, r1_ = r61.daily_positions(**sp["kw"]); n1 = r61.G.net_returns(d1_, r1_, 0.001).iloc[1:]
        a = np.linalg.lstsq(np.column_stack([np.ones(len(ret)), ret]), net, rcond=None)[0][0] * 365
        check("61-%s 不用 pandas 另写一遍：%d 天仓位和净收益一致，择时超额 %.4f 对 %.4f" % (sp["id"], len(ds), a, res[sp["id"]]["alpha"]), len(ds) == len(d1_) and np.array_equal(np.array([dec[D] for D in ds]), d1_.values) and np.allclose(net, n1.values, atol=1e-12) and abs(a - res[sp["id"]]["alpha"]) < 1e-9)
        old = r61.END; r61.END = pd.Timestamp("2022-06-30 23:00"); d2, _ = r61.daily_positions(**sp["kw"]); r61.END = old
        check("61-%s 截短到 2022-06-30 后，之前 %d 天的仓位不变" % (sp["id"], len(d2) - 1), d2.iloc[:-1].equals(d1_.loc[:d2.index[-2]]))
print("全部通过" if ok_all else "有不通过的")
