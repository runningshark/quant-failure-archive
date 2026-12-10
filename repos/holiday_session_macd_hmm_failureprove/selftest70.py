# -*- coding: utf-8 -*-
"""第七十轮自检：另一种写法重算、截短数据、安慰剂。用法：py selftest70.py"""
import csv, gzip, math, os
import numpy as np, pandas as pd
import r70 as R

bad = 0
def ok(c, msg):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + msg, flush=True)

D = R.D; DAY = pd.Timedelta(days=1)
# ---- 1. 节假日和 HD ----
known = "2021-01-01 2021-01-18 2021-02-15 2021-04-02 2021-05-31 2021-07-05 2021-09-06 2021-11-25 2021-12-24 2022-01-17 2022-02-21 2022-04-15 2022-05-30 2022-06-20 2022-07-04 2022-09-05 2022-11-24 2022-12-26 2023-01-02 2023-01-16 2023-02-20 2023-04-07 2023-05-29 2023-06-19 2023-07-04 2023-09-04 2023-11-23 2023-12-25 2024-01-01 2024-01-15 2024-02-19 2024-03-29 2024-05-27 2024-06-19 2024-07-04 2024-09-02 2024-11-28 2024-12-25 2025-01-01 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25".split()
mine = [str(h.date()) for h in R.nyse_holidays() if "2021" <= str(h.date()) < "2026"]
ok(mine == known, "1a 2021–2025 年的休市日和交易所公布的 %d 个逐个相同" % len(known))
rows = list(csv.DictReader(open(os.path.join(D, "spot_BTCUSDT.csv")))); close = {pd.Timestamp(int(r["open_time"]), unit="ms"): float(r["close"]) for r in rows}
px = R.d1(); hol = set(R.nyse_holidays())
for nh, lab in ((None, "HD1"), (5, "HD2")):
    ev = R.holiday_trades(px, nh); g = []
    for h in sorted(hol):
        a = h - DAY
        while a.weekday() >= 5 or a in hol: a -= DAY
        b = h + DAY
        while b.weekday() >= 5 or b in hol: b += DAY
        if a not in close or b not in close or (a - 20 * DAY) not in close: continue
        if nh and not close[a] > max(close[a - k * DAY] for k in range(1, nh + 1)): continue
        g.append((a, close[b] / close[a] - 1))
    ok(len(g) == len(ev) and max(abs(x[1] - y) for x, y in zip(g, ev.gross)) < 1e-12 and all(x[0] == y for x, y in zip(g, ev.t)), "1b %s 用循环另算：%d 笔逐笔一致" % (lab, len(ev)))
ev = R.holiday_trades(px); busy = set()
for r in ev.itertuples(): busy |= set(pd.date_range(r.t, r.exit))
ok(all(len(set(pd.date_range(a.exit + DAY, b.t - DAY))) >= 0 and a.exit <= b.t for a, b in zip(list(ev.itertuples())[:-1], list(ev.itertuples())[1:])), "1c 相邻两笔不重叠")

# ---- 2. SE ----
hr = [(int(r["t"]), float(r["o"]), float(r["c"])) for r in csv.DictReader(gzip.open(os.path.join(D, "btc_spot_1h.csv.gz"), "rt"))]
ts = np.array([x[0] for x in hr]) // 3600000; O = np.array([x[1] for x in hr]); C = np.array([x[2] for x in hr]); pos_of = {int(t): i for i, t in enumerate(ts)}
t = R.session_table(); mis = 0; chk = 0
dayclose = {}                                           # 某天 00:00 时已知的上一日收盘：前一天 23:00 那根的收盘
for i, hh in enumerate(ts):
    if hh % 24 == 23: dayclose[int(hh // 24) + 1] = C[i]
lr = np.diff(np.log(C)); vol_at = {}
for i, hh in enumerate(ts):
    if hh % 24 == 23 and i >= 720: vol_at[int(hh // 24) + 1] = float(np.std(lr[i - 720:i], ddof=1))
import bisect
dk, vk = sorted(dayclose), sorted(vol_at)                # 窗口按“有数据的日子”数（停机缺口那几天跳过），和主程序一样
for d in t.index[::7]:
    dn = int(d.value // 86400000000000); i21, i22 = pos_of.get(dn * 24 + 21), pos_of.get(dn * 24 + 22); g = C[i22] / O[i21] - 1
    q = bisect.bisect_right(dk, dn); ma = np.mean([dayclose[x] for x in dk[q - 50:q]]); up = dayclose[dn] > ma
    q = bisect.bisect_right(vk, dn); vs = [vol_at[x] for x in vk[q - 365:q]]; hv = vol_at[dn] > np.median(vs)
    r = t.loc[d]; chk += 1; mis += not (abs(g - r.gross) < 1e-12 and bool(r.up50) == up and bool(r.hivol) == hv and bool(r.fri) == (d.weekday() == 4))
ok(mis == 0, "2 SE 每 7 天抽 1 天用原始文件另算（收益、上升日、高波动日、周五）：%d 天，不一致 %d 天" % (chk, mis))

# ---- 3. GM1 ----
b, g, wb, wg, first = R.gold_weights(8); net, rb, rg = R.gold_net(b, g, wb, wg, first)
B, G = b.values, g.values; cur = (0.0, 0.0); W = []
for i, d in enumerate(b.index):
    if d.weekday() == 2 and i >= 56:
        x, y = B[i] / B[i - 56] - 1, G[i] / G[i - 56] - 1; cur = (1.0, 0.0) if (x > y and x > 0) else ((0.0, 1.0) if (y > x and y > 0) else (0.0, 0.0))
    W.append(cur)
W = np.array(W); n2 = []
for i in range(1, len(B)):
    n2.append(W[i - 1, 0] * (B[i] / B[i - 1] - 1) + W[i - 1, 1] * (G[i] / G[i - 1] - 1) - R.FEE * (abs(W[i, 0] - W[i - 1, 0]) + abs(W[i, 1] - W[i - 1, 1])))
n2 = pd.Series(n2, b.index[1:])[net.index]
ok(np.abs(W[:, 0] - wb.values).max() == 0 and np.abs(W[:, 1] - wg.values).max() == 0 and np.abs(n2.values - net.values).max() < 1e-12, "3a GM1 用循环另算：%d 天的仓位完全一致，净收益最大差 %.1e" % (len(net), np.abs(n2.values - net.values).max()))
import statsmodels.api as sm
m = sm.OLS(net.values, sm.add_constant(np.column_stack([rb.values, rg.values]))).fit(cov_type="HAC", cov_kwds=dict(maxlags=10, use_correction=False)); a, tt, _ = R.alpha2(net, [rb, rg])
ok(abs(m.params[0] - a) < 1e-12 and abs(m.tvalues[0] - tt) < 1e-6, "3b 两因子回归的截距和 t 和 statsmodels 的 HAC 一致（t 的差 %.1e）" % abs(tt - m.tvalues[0]))

# ---- 4. MC1 ----
pos, pxc = R.metcalfe_pos(); c = R.cm(); cap = np.log(c.PriceUSD.values * c.SplyCur.values); A = c.AdrActCnt.values; mm = np.full(len(A), np.nan)
for i in range(29, len(A)): mm[i] = cap[i] - 2 * math.log(A[i - 29:i + 1].mean())
st = 1.0; p2 = np.ones(len(A))
for i in range(1, len(A)):
    j = i - 1                                            # 第 i 天用第 i−1 天的指标
    if np.isfinite(mm[j]):
        w = mm[max(0, j - 730):j]; w = w[np.isfinite(w)]
        if len(w) >= 730:
            rk = (w <= mm[j]).mean()
            if st == 1 and rk >= 0.8: st = 0.0
            elif st == 0 and rk <= 0.2: st = 1.0
    p2[i] = st
ok(np.abs(p2 - pos.values).max() == 0, "4 MC1 用循环另算：%d 天的仓位完全一致" % len(p2))

# ---- 5. MT1 ----
ev, h = R.mt_trades(); n = len(C); k12, k26, k9 = 2 / 13, 2 / 27, 2 / 10; e12 = e26 = C[0]; sg = 0.0; M = np.zeros(n); S = np.zeros(n)
for i in range(n):
    if i: e12 += k12 * (C[i] - e12); e26 += k26 * (C[i] - e26)
    M[i] = e12 - e26; sg = M[i] if i == 0 else sg + k9 * (M[i] - sg); S[i] = sg
dcl = {}
for i, hh in enumerate(ts):
    if hh % 24 == 23: dcl[int(hh // 24)] = C[i]
days = sorted(dcl); upd = {}; e12 = e26 = dcl[days[0]]; sg = 0.0
for q, d in enumerate(days):
    if q: e12 += k12 * (dcl[d] - e12); e26 += k26 * (dcl[d] - e26)
    mv = e12 - e26; sg = mv if q == 0 else sg + k9 * (mv - sg)
    if q + 1 < len(days): upd[days[q + 1]] = mv > sg       # pandas 的 shift(1)：用相邻的上一个有数据的日子
i = int(np.searchsorted(h.index, pd.Timestamp("2018-01-01"))); tr = []
while i < n - 1:
    if M[i] > S[i] and M[i - 1] <= S[i - 1] and upd.get(int(ts[i] // 24), False):
        j = i + 1
        while j < n - 1 and C[j] > O[j]: j += 1
        tr.append((i, j, C[j] / C[i] - 1)); i = j
    else: i += 1
ok(len(tr) == len(ev) and all(a[0] == b_ for a, b_ in zip(tr, ev.ei)) and max(abs(a[2] - g_) for a, g_ in zip(tr, ev.gross)) < 1e-12, "5 MT1 用纯循环另算（EMA、金叉、日线方向、出场）：%d 笔逐笔一致" % len(ev))

# ---- 6. HMM ----
lr_ = np.log(c.PriceUSD).diff().dropna().values[:1500]; prev = -1e300; mono = True
for it in (1, 2, 5, 10, 30, 100):
    mu, var, Am, pi = R._em(lr_, it); _, cc = R._fwd(lr_, mu, var, Am, pi); ll = np.log(cc).sum(); mono &= ll >= prev - 1e-6; prev = ll
ok(mono, "6a Baum-Welch 的对数似然随迭代次数不下降（100 次后 %.2f）" % prev)
al, _ = R._fwd(lr_, mu, var, Am, pi); p = pi.copy(); f = np.zeros((len(lr_), 2))
for t_ in range(len(lr_)):
    e = np.exp(-0.5 * (lr_[t_] - mu) ** 2 / var) / np.sqrt(2 * np.pi * var); p = (p if t_ == 0 else p @ Am) * e; p = p / p.sum(); f[t_] = p
ok(np.abs(f - al).max() < 1e-12, "6b 滤波概率用 numpy 另写一遍，最大差 %.1e" % np.abs(f - al).max())
full, _, _ = R.hmm_pos(); cut, _, _ = R.hmm_pos(end="2019-12-31"); z = cut.index[cut.index >= "2013-01-01"]
ok((full[z] == cut[z]).all(), "6c 数据截到 2019-12-31，之前 %d 天的 HM 仓位不变" % len(z))
fv, _, _ = R.hmm_pos(pick="var"); z = full.index[full.index >= "2013-01-02"]
ok(((full[z] + fv[z]) == 1).all(), "6d HM1 和 HM2 的仓位正好相反")

# ---- 7. 截短数据（未来函数） ----
h_all, d_all, p_all, c_all = R.h1(), R.d1(), R.d1("spot_PAXGUSDT.csv"), R.cm(); CUT = pd.Timestamp("2023-06-30"); o_h1, o_d1, o_cm = R.h1, R.d1, R.cm
base = dict(hd=R.holiday_trades(d_all, 5), se=R.session_table(), gm=R.gold_weights(8), mc=R.metcalfe_pos()[0], mt=R.mt_trades()[0])
R.h1 = lambda: h_all[h_all.index <= CUT + pd.Timedelta(hours=23)]; R.d1 = lambda name="spot_BTCUSDT.csv": (d_all if name == "spot_BTCUSDT.csv" else p_all)[:CUT]; R.cm = lambda: c_all[:CUT]
x = R.holiday_trades(R.d1(), 5); y = base["hd"][base["hd"].exit <= CUT]; ok(len(x) == len(y) and np.abs(x.gross.values - y.gross.values).max() == 0, "7a 截到 2023-06-30：HD2 之前的 %d 笔不变" % len(x))
x = R.session_table(); y = base["se"].loc[x.index]; ok(len(x) > 1500 and (x[["gross", "up50", "hivol", "fri"]].values == y[["gross", "up50", "hivol", "fri"]].values).all(), "7b SE 之前的 %d 天（收益和三个条件）不变" % len(x))
x = R.gold_weights(8); ok((x[2] == base["gm"][2][x[2].index]).all() and (x[3] == base["gm"][3][x[3].index]).all(), "7c GM1 之前的 %d 天仓位不变" % len(x[2]))
x = R.metcalfe_pos()[0]; ok((x == base["mc"][x.index]).all(), "7d MC1 之前的 %d 天仓位不变" % len(x))
x = R.mt_trades()[0]; y = base["mt"][base["mt"].exit < x.exit.max()]; x = x[x.exit < x.exit.max()]; ok(len(x) == len(y) and np.abs(x.gross.values - y.gross.values).max() == 0, "7e MT1 之前的 %d 笔不变" % len(x))
R.h1, R.d1, R.cm = o_h1, o_d1, o_cm

# ---- 8. 安慰剂 ----
rng = np.random.RandomState(7070); px_ = c_all.PriceUSD; ret = px_.pct_change(); m_ = px_.index >= "2013-01-01"; ts_ = []
for q in range(200):
    for sw, lab in ((9, "少"), (670, "多")):
        n_ = int(m_.sum()); cuts = np.sort(rng.choice(np.arange(1, n_), size=sw, replace=False)); p_ = np.zeros(n_); s_ = float(rng.randint(2)); last = 0
        for cpt in list(cuts) + [n_]: p_[last:cpt] = s_; s_ = 1 - s_; last = cpt
        pp = pd.Series(p_, px_.index[m_]); net_ = R.net_returns(pp, ret[m_], R.FEE); ts_.append((lab, R.ols_alpha(net_.values, ret[m_].values)[2]))
a9 = np.array([v for l_, v in ts_ if l_ == "少"]); a670 = np.array([v for l_, v in ts_ if l_ == "多"])
ok(abs(a9.mean()) < 0.35 and (a9 >= R.HURDLE).mean() <= 0.01, "8a 和价格无关的随机仓位（换 9 次）：t 平均 %+.2f、标准差 %.2f，t ≥ 3.75 的占 %.1f%%" % (a9.mean(), a9.std(), 100 * (a9 >= R.HURDLE).mean()))
ok((a670 >= R.HURDLE).mean() <= 0.01, "8b 随机仓位（换 670 次，付成本）：t 平均 %+.2f、标准差 %.2f" % (a670.mean(), a670.std()))
ev, h = R.mt_trades(); f1 = pd.DataFrame(dict(ei=np.random.RandomState(1).randint(5000, len(h) - 800, size=1500))); g1 = R.mt_controls(f1, h, k=1, seed=5); g2 = R.mt_controls(f1, h, k=20, seed=6); d_ = g1 - g2
ok(abs(R.tstat(d_)) < 3, "8c MT1 把随机进场当成“真实的”，和对照的差 %+.4f%%（t %.2f）" % (100 * d_.mean(), R.tstat(d_)))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
