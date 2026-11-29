# -*- coding: utf-8 -*-
"""第五十六到五十八轮的自检。用法：py selftest56_58.py
1. 第五十六轮：不用 pandas 另写一遍溢价、仓位、每天的净收益，和 r56.py 逐天比；截短数据后以前的仓位不变。
2. 第五十七轮：周线指标用 pandas 自带的写法另算一遍，仓位逐天比；截短数据后以前的仓位不变。
3. 第五十八轮：历史排名用最笨的办法另算一遍；截短数据后以前的仓位不变；指标逐天核对。
4. 结果文件里的择时超额用 numpy 的最小二乘另算一遍。"""
import csv, json, math, os, subprocess, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
ok_all = True
def check(name, cond, extra=""):
    global ok_all; ok_all &= bool(cond); print(("通过 " if cond else "不通过 ") + name + (" | " + extra if extra else ""))

# ---------- 1. 第五十六轮 ----------
import r56
def rd(fn, tcol, ccol, unit):
    out = {}
    for r in csv.DictReader(open(os.path.join(HERE, "data", fn))):
        out[int(r[tcol]) // (1000 if unit == "ms" else 1) // 86400] = float(r[ccol])
    return out
def naive56(coin, kind, n=7, base=30, cost=0.001):
    b, c = rd("spot_%sUSDT.csv" % coin, "open_time", "close", "ms"), rd("coinbase_%sUSD.csv" % coin, "time", "close", "s")
    last = int(pd.Timestamp("2026-10-31").value // 10 ** 9 // 86400)
    days = [d for d in sorted(b) if d in c and d <= last]
    prem = {d: c[d] / b[d] - 1.0 for d in days}
    dec = {}
    for i, d in enumerate(days):
        if kind == "level":
            if i >= n - 1: dec[d] = 1.0 if math.fsum(prem[x] for x in days[i - n + 1:i + 1]) / n > 0 else 0.0
        else:
            if i >= base - 1: dec[d] = 1.0 if prem[d] - math.fsum(prem[x] for x in days[i - base + 1:i + 1]) / base > 0 else 0.0
    first = int(pd.Timestamp("2017-10-01").value // 10 ** 9 // 86400)
    ds = [d for d in days if d in dec and d >= first]
    net, ret = [], []
    for i in range(1, len(ds)):
        d, p = ds[i], ds[i - 1]
        r = b[d] / b[p] - 1.0
        held = dec[p]; net.append(held * r - cost * abs(dec[d] - held)); ret.append(r)
    return ds, [dec[d] for d in ds], np.array(net), np.array(ret)
res56 = json.load(open(os.path.join(HERE, "results", "results56.json"), encoding="utf-8"))
for sp in r56.SPECS:
    coin = sp["kw"].get("coin", "BTC")
    ds, dec, net, ret = naive56(coin, sp["kind"])
    d1, r1 = r56.positions(sp["kind"], **sp["kw"])
    n1 = r56.G.net_returns(d1, r1, 0.001).iloc[1:]
    same = len(d1) == len(dec) and np.array_equal(d1.values, np.array(dec)) and np.allclose(n1.values, net, atol=1e-12)
    X = np.column_stack([np.ones(len(ret)), ret]); a = np.linalg.lstsq(X, net, rcond=None)[0][0] * 365
    check("56-%s 另写一遍：%d 天的仓位和净收益一致，择时超额 %.4f 对 %.4f" % (sp["id"], len(dec), a, res56[sp["id"]]["alpha"]), same and abs(a - res56[sp["id"]]["alpha"]) < 1e-9)
    # 截短：只用到 2022-06-30 的数据
    old = r56.END; r56.END = pd.Timestamp("2022-06-30"); d2, _ = r56.positions(sp["kind"], **sp["kw"]); r56.END = old
    check("56-%s 截短到 2022-06-30 后，之前 %d 天的仓位不变" % (sp["id"], len(d2)), d2.equals(d1.loc[:d2.index[-1]]))

# ---------- 2、3. 第五十七、五十八轮 ----------
import specs57 as X57, long57 as L, sim16 as Z
res57 = json.load(open(os.path.join(HERE, "results", "results57.json"), encoding="utf-8"))
B = L.btc("2013-01-01")
s = pd.Series(B.P, index=B.days)
w = s[s.index.weekday == 6]
# pandas 的写法
sma20 = w.rolling(20).mean()
def pema(x, k):
    out = x.copy() * np.nan; v = x.dropna()
    if len(v) < k: return out
    e = [np.nan] * (k - 1) + [v.iloc[:k].mean()]
    a = 2.0 / (k + 1)
    for val in v.iloc[k:]: e.append(a * val + (1 - a) * e[-1])
    out.loc[v.index] = e; return out
ema21 = pema(w, 21)
def keep(on, off):
    st, out = 0.0, []
    for a, b in zip(on, off):
        st = 1.0 if a else (0.0 if b else st); out.append(st)
    return pd.Series(out, index=on.index)
def daily_from_weekly(sw, lag=1):
    out = []
    for d in B.days[B.i0:]:
        q = d - pd.Timedelta(days=lag); k = sw.loc[:q]
        out.append(float(k.iloc[-1]) if len(k) and k.iloc[-1] == k.iloc[-1] else 0.0)
    return np.array(out)
band = keep(w > np.maximum(sma20, ema21), w < np.minimum(sma20, ema21))
check("57-W1 用 pandas 另算，%d 天仓位一致" % (B.n - B.i0), np.array_equal(daily_from_weekly(band), L.pos_band(B)))
d = w.diff(); up, dn = d.clip(lower=0), (-d).clip(lower=0)
def wilder(x, n):
    v = x.iloc[1:]; out = [np.nan] * n + [v.iloc[:n].mean()]
    for val in v.iloc[n:]: out.append((out[-1] * (n - 1) + val) / n)
    return pd.Series(out, index=x.index)
au, ad = wilder(up, 14), wilder(dn, 14)
rsi = 100 - 100 / (1 + au / ad)
check("57-W2 用 pandas 另算，仓位一致", np.array_equal(daily_from_weekly(keep(rsi > 50, rsi <= 50)), L.pos_rsi(B)))
B5 = L.btc("2015-01-01")
for kind in ("powerlaw", "heat"):
    x = L.XF[kind](B5); r = L.expanding_rank(x)
    idx = np.random.RandomState(58).choice(np.flatnonzero(np.isfinite(r)), 300, replace=False)
    brute = np.array([np.mean(x[:t + 1][np.isfinite(x[:t + 1])] <= x[t]) for t in idx])
    check("58-%s 历史排名抽 300 天用最笨的办法重算，一致" % kind, np.allclose(brute, r[idx], atol=1e-12))
t = 4000
d0 = (B5.days[:t + 1] - pd.Timestamp("2009-01-03")).days.values.astype(float)
co = np.polyfit(np.log10(d0), np.log10(B5.P[:t + 1]), 1)
check("58-V2 第 %s 天的幂律回归用 numpy.polyfit 另算，残差一致（斜率 %.3f）" % (str(B5.days[t].date()), co[0]), abs(L.x_powerlaw(B5)[t] - (np.log10(B5.P[t]) - np.polyval(co, np.log10(d0[-1])))) < 1e-9)
check("58-V3 1,400 天均线和 30 天涨幅用 pandas 另算，一致", np.allclose(pd.Series(B5.P).rolling(1400).mean().pct_change(30).values[1500:], L.x_heat(B5)[1500:], atol=1e-12))
# 截短：子进程里只读到 2019-06-30、2023-06-30，比较截止日以前的仓位
code = "import json,specs57 as X;print(json.dumps({s['id']:X.positions(s).tolist() for s in X.SPECS}))"
for end in ("2019-06-30", "2023-06-30"):
    out = json.loads(subprocess.run([sys.executable, "-c", code], cwd=HERE, env=dict(os.environ, R10_END=end), capture_output=True, text=True).stdout)
    good = True; n = 0
    for sp in X57.SPECS:
        full = X57.positions(sp); cut = np.array(out[sp["id"]]); good &= np.array_equal(full[:len(cut)], cut); n += len(cut)
    check("57/58 截短到 %s 后，这几条规则之前共 %d 天的仓位不变" % (end, n), good)
for sp in X57.SPECS:
    det = pd.read_csv(os.path.join(HERE, "results", "detail_%s.csv.gz" % sp["id"]))
    held = np.concatenate([[0.0], det.pos.values[:-1]]); net = held * det.ret.values - 0.001 * np.abs(det.pos.values - held)
    Xm = np.column_stack([np.ones(len(det)), det.ret.values]); a = np.linalg.lstsq(Xm, net, rcond=None)[0][0] * 365
    check("%d-%s 择时超额用 numpy 最小二乘另算：%.4f 对 %.4f" % (sp["rd"], sp["id"], a, res57[sp["id"]]["all"]["alpha"]), abs(a - res57[sp["id"]]["all"]["alpha"]) < 1e-8)
# 安慰剂：把 W1、V2 的仓位随机平移当成“真实的”，t 的分布
rs = np.random.RandomState(5758)
for sid in ("W1", "V2"):
    sp = X57.BY_ID[sid]; Bx = L.btc(sp["start"]); ret = Bx.ret[Bx.i0:]; pos = X57.positions(sp); ts = []
    for _ in range(200):
        q = np.roll(pos, rs.randint(180, len(pos) - 180)); ts.append(Z.ols_alpha(Z.net_returns(q, ret), ret)[2])
    print("安慰剂 %s：随机平移 200 次，t 平均 %.2f、标准差 %.2f，|t| ≥ 2 的占 %.1f%%" % (sid, np.mean(ts), np.std(ts), 100 * np.mean(np.abs(ts) >= 2)))
print("全部通过" if ok_all else "有不通过的")
