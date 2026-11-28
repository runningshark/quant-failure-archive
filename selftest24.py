"""第二十四轮 · 自检。"""
import os, sys, time
import numpy as np, pandas as pd
import events24 as E, signals24 as S, run24 as R
HERE = os.path.dirname(os.path.abspath(__file__))
ok_all = True
def say(ok, text):
    global ok_all
    ok_all &= bool(ok)
    print(("通过 " if ok else "没通过 ") + text, flush=True)

ev = pd.read_csv(os.path.join(HERE, "data", "events.csv"), parse_dates=["t0"])
rng = np.random.default_rng(2024)

# 1. 事件复核：直接从 1 小时 K 线文件重算
bad = 0
for e in ev.itertuples():
    h = E.hourly(E.load("h1", e.symbol))
    c0, c24 = h.close[e.t0], h.close[e.t0 - pd.Timedelta(hours=24)]
    prev = h.loc[e.t0 - pd.Timedelta(days=30): e.t0 - pd.Timedelta(hours=1)]
    pc = prev.close; p24 = h.close.shift(24).reindex(prev.index)
    earlier = ((pc >= 2 * p24) & p24.notna()).any()
    if not (c0 >= 2 * c24) or earlier or e.t0 - E.listing(e.symbol) < pd.Timedelta(days=30): bad += 1
say(bad == 0, f"1. 事件复核：{len(ev)} 个事件里不合定义的 {bad} 个")

# 2. 未来函数：截断数据重算信号，开仓窗口里每 3 根比一次
sample = ev.sample(25, random_state=1)
diff = 0; checked = 0
for e in sample.itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    full = S.all_signals(w, U, D, i0)
    for j in range(i0, i0 + 73, 3):
        part = S.all_signals(w.iloc[: j + 1], U[: j + 1], D[: j + 1], i0)
        for k in S.SIGNALS:
            checked += 1
            diff += int(part[k][j] != full[k][j])
say(diff == 0, f"2. 未来函数：{len(sample)} 个事件、{checked} 个（信号, 时刻）截断重算，不一致 {diff} 个")

# 3. 指标的第二种写法
import zoo21
x = np.cumsum(rng.normal(0, 1, 3000)) + 500
r1 = S.rsi(x, 14); r2 = zoo21.rsi(pd.Series(x), 14).to_numpy() if hasattr(zoo21.rsi(pd.Series(x), 14), "to_numpy") else np.asarray(zoo21.rsi(pd.Series(x), 14))
m = ~np.isnan(r1) & ~np.isnan(r2)
say(np.nanmax(np.abs(r1[m][100:] - r2[m][100:])) < 1e-6, f"3a. RSI 和第二十一轮的写法比（去掉前 100 根初值差）：最大差 {np.nanmax(np.abs(r1[m][100:] - r2[m][100:])):.1e}")

def es_literal(c, L1=9, L2=12, L3=14):
    """照 Pine 原代码的分支一行一行抄的第二种写法。"""
    bull = bear = cyc = 0; res = []
    for i in range(len(c)):
        has4, has3, has2 = i >= 4, i >= 3, i >= 2
        nb = ns = nc = 0
        if has4:
            if c[i] < c[i - 4]: nb = 1; nc = 1
            elif c[i] > c[i - 4]: ns = 1; nc = 1
        pB, pS, pC = bull, bear, cyc
        if not has4:
            bull = bear = cyc = 0
        elif pC < L1:
            if c[i] < c[i - 4]: bull = pB + 1; bear = 0; cyc = bull
            elif c[i] > c[i - 4]: bear = pS + 1; bull = 0; cyc = bear
            else: bull, bear, cyc = nb, ns, nc
        elif pB > 0:
            if pB < L2:
                if has3 and c[i] < c[i - 3]: bull = pB + 1; cyc = bull
                else: bull, bear, cyc = nb, ns, nc
            elif pB < L3 - 1:
                if has2 and c[i] < c[i - 2]: bull = pB + 1; cyc = bull
                else: bull, bear, cyc = nb, ns, nc
            elif pB == L3 - 1:
                if has2 and c[i] < c[i - 2]: bull = L3; cyc = bull
                else: bull, bear, cyc = nb, ns, nc
        elif pS > 0:
            if pS < L2:
                if has3 and c[i] > c[i - 3]: bear = pS + 1; cyc = bear
                else: bull, bear, cyc = nb, ns, nc
            elif pS < L3 - 1:
                if has2 and c[i] > c[i - 2]: bear = pS + 1; cyc = bear
                else: bull, bear, cyc = nb, ns, nc
            elif pS == L3 - 1:
                if has2 and c[i] > c[i - 2]: bear = L3; cyc = bear
                else: bull, bear, cyc = nb, ns, nc
        else:
            bull, bear, cyc = nb, ns, nc
        res.append(bear)
        if bull == L3 or bear == L3: bull = bear = cyc = 0
    return np.array(res)
y = np.round(np.cumsum(rng.normal(0.02, 1, 20000)), 0) + 1000
a, b = S.exhaustion_count(y), es_literal(y)
say((a == b).all() and (a == 9).sum() > 50 and (a == 14).sum() > 5, f"3b. Exhaustion Signal 计数和逐行照抄的写法比：{len(y)} 根里不一致 {(a != b).sum()} 根（计到 9 的 {(a == 9).sum()} 次，到 14 的 {(a == 14).sum()} 次）")

Q1, Q2 = S.eot_quotients(np.cumsum(rng.normal(0, 1, 5000)) + 300)
say((Q1 >= Q2 - 1e-12).all() and np.abs(Q1).max() <= 1 + 1e-12, f"3c. Boom Hunter：|X| ≤ 1 时 Quotient1 ≥ Quotient2，两者只在 X = ±1 时相等（最大 |Q1| = {np.abs(Q1).max():.6f}）")

# 4. 一笔交易手算
T = pd.read_csv(os.path.join(HERE, "results", "trades24.csv"), parse_dates=["t0"])
t = T[(T.traded) & (~T.liq.astype(bool)) & (T.n_funding > 0)].sample(1, random_state=3).iloc[0]
h1 = E.hourly(E.load("h1", t.symbol)); fund = E.load_funding(t.symbol)
t_in = t.t0 + pd.Timedelta(hours=int(t.delay) + 1); t_out = t_in + pd.Timedelta(hours=int(t.hold))
pe, px = h1.close[t_in - pd.Timedelta(hours=1)], h1.close[t_out - pd.Timedelta(hours=1)]
ff = fund[(fund.index.round("min") >= t_in) & (fund.index.round("min") < t_out)]
fp = sum(r * h1.close[ft.round("min") - pd.Timedelta(hours=1)] / pe for ft, r in ff.items())
manual = (pe - px) / pe - 2 * R.COST + fp
say(abs(manual - t.ret) < 1e-10, f"4. 手算一笔（{t.symbol} {t.t0} {t.signal} 持有 {t.hold}）：{manual:.6f}，程序 {t.ret:.6f}")

# 5. 自助法
M = R.matrix(T, "ret"); g = R.weeks(M.index); X = M.to_numpy()
m, se, tt, S_, n = R.cluster_t(X, g)
idx = np.random.default_rng(7).integers(0, len(n), size=(4000, len(n)))
mb = S_[idx].sum(1) / n[idx].sum(1)[:, None]
dev = np.abs(mb.mean(0) - m) / (mb.std(0) / np.sqrt(4000))
say(dev.max() < 4.5, f"5. 自助法：4000 次按周重抽的均值和样本均值的差（以标准误计）最大 {dev.max():.2f}；重抽标准差 / 聚类标准误 中位数 {np.median(mb.std(0) / se):.2f}")

# 6. 错位对照：每条规则在开仓窗口里随便挑一根开空，20 次
ps = []
cache = {}
win = {}
for e in ev.itertuples():
    if e.symbol not in cache:
        cache = {e.symbol: (E.hourly(E.load("h1", e.symbol)), E.load("m15", e.symbol), E.load_funding(e.symbol))}
    h1, m15, fund = cache[e.symbol]
    w, U, D, _ = R.window(h1, m15, e.t0)
    win[(e.t0, e.symbol)] = (w, fund, w.index.get_loc(e.t0))
keys = list(M.index)
for rep in range(20):
    rr = np.random.default_rng(100 + rep); Xp = np.zeros((len(keys), len(R.RULES)))
    for i, key in enumerate(keys):
        w, fund, i0 = win[key]
        for k, (s, hold) in enumerate(R.RULES):
            sig = np.zeros(len(w), bool); sig[i0 + rr.integers(0, 73)] = True
            Xp[i, k] = R.trade(w, fund, i0, sig, hold, R.COST)["ret"]
    ps.append(R.reality_check(Xp, g, b=2000, seed=rep)["p"])
ps = np.array(ps)
say(np.median(ps) > 0.2, f"6. 错位对照 20 次（随便挑开仓时刻）：Reality Check p 中位数 {np.median(ps):.2f}，最小 {ps.min():.3f}，小于 0.05 的 {(ps < 0.05).sum()} 次")
print("自检：" + ("全部通过" if ok_all else "有没通过的"))
