"""第二十九轮 · 自检。"""
import os
import numpy as np, pandas as pd
import run29 as R, signals29 as S
import events24 as E, run24 as R24
HERE = os.path.dirname(os.path.abspath(__file__)); ok_all = True
def say(ok, text):
    global ok_all; ok_all &= bool(ok); print(("通过 " if ok else "没通过 ") + text, flush=True)
ev = pd.read_csv(os.path.join(R.STUDY24, "data", "events.csv"), parse_dates=["t0"])
diff = chk = 0
for e in ev.sample(25, random_state=1).itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    full = S.all_signals(w, i0)
    for j in range(i0, i0 + 73, 3):
        part = S.all_signals(w.iloc[: j + 1], i0)
        for k in S.SIGNALS:
            chk += 1; diff += int(bool(part[k][j]) != bool(full[k][j]))
say(diff == 0, f"1. 未来函数：25 个事件、{chk} 个（信号, 时刻）截断重算，不一致 {diff} 个")
T = pd.read_csv(os.path.join(HERE, "results", "trades29.csv"), parse_dates=["t0"])
T24 = pd.read_csv(os.path.join(R.STUDY24, "results", "trades24.csv"), parse_dates=["t0"])
a = T[T.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret
b = T24[T24.signal == "S0 触发就空"].set_index(["t0", "symbol", "hold"]).ret.reindex(a.index)
say(float((a - b).abs().max()) < 1e-12, f"2. “触发就空”和第二十四轮逐笔一致：{len(a)} 笔，最大差 {float((a - b).abs().max()):.1e}")

rng = np.random.default_rng(29); n = 3000
C = np.exp(np.cumsum(rng.normal(0, 0.01, n))) * 100; O = np.concatenate([[C[0]], C[:-1]]) * np.exp(rng.normal(0, 0.002, n))
H = np.maximum(O, C) * np.exp(np.abs(rng.normal(0, 0.004, n))); L = np.minimum(O, C) * np.exp(-np.abs(rng.normal(0, 0.004, n)))
V = rng.random(n) * 1000 + 1

# 3. 抛物线 SAR：照 Pine 参考手册的 pine_sar 逐行直译（var 变量、na 用 None），和 signals29.sar 比；再查两个不变式
def pine_sar_literal(high, low, close, start, inc, mx):
    out = []; st = {"result": None, "maxMin": None, "acc": None, "isBelow": False}
    for bi in range(len(close)):
        first = False
        if bi == 1:
            if close[bi] > close[bi - 1]: st.update(isBelow=True, maxMin=high[bi], result=low[bi - 1])
            else: st.update(isBelow=False, maxMin=low[bi], result=high[bi - 1])
            first = True; st["acc"] = start
        r = None if st["result"] is None else st["result"] + st["acc"] * (st["maxMin"] - st["result"])
        st["result"] = r
        if st["isBelow"]:
            if r is not None and r > low[bi]:
                first = True; st.update(isBelow=False, result=max(high[bi], st["maxMin"]), maxMin=low[bi], acc=start)
        else:
            if r is not None and r < high[bi]:
                first = True; st.update(isBelow=True, result=min(low[bi], st["maxMin"]), maxMin=high[bi], acc=start)
        if not first and st["maxMin"] is not None:
            if st["isBelow"]:
                if high[bi] > st["maxMin"]: st.update(maxMin=high[bi], acc=min(st["acc"] + inc, mx))
            else:
                if low[bi] < st["maxMin"]: st.update(maxMin=low[bi], acc=min(st["acc"] + inc, mx))
        if st["result"] is not None:
            if st["isBelow"]:
                st["result"] = min(st["result"], low[bi - 1])
                if bi > 1: st["result"] = min(st["result"], low[bi - 2])
            else:
                st["result"] = max(st["result"], high[bi - 1])
                if bi > 1: st["result"] = max(st["result"], high[bi - 2])
        out.append(np.nan if st["result"] is None else st["result"])
    return np.array(out)
d3 = []; inv = 0
for p in ((0.02, 0.02, 0.2), (0.01, 0.004, 1.0)):
    m, l = S.sar(H, L, C, *p), pine_sar_literal(H, L, C, *p)
    d3.append(float(np.nanmax(np.abs(m - l)))); same_nan = (np.isnan(m) == np.isnan(l)).all()
    inv += int((~((m[1:] <= L[1:]) | (m[1:] >= H[1:]))).sum()) + int(not same_nan)
say(max(d3) == 0 and inv == 0, f"3. 抛物线 SAR 和逐行直译 Pine 参考手册的写法比：两组参数最大差 {max(d3):.1e}；每根 SAR 都在当根最低价之下或最高价之上，例外 {inv} 根")

# 4. ENVELOPE RSI、均线死叉、RSI & CCI：逐根按定义判断（CCI 用循环算平均绝对偏差）
src = (H + L) / 2; up = np.array([np.nan if t < 7 else src[t-7:t+1].mean() * 1.0022 for t in range(n)])
rs8 = S.S.rsi(src, 8)
cr = lambda a, b, t: (a[t] > b[t] and a[t-1] <= b[t-1]) or (a[t] < b[t] and a[t-1] >= b[t-1])
alt_v = np.array([t >= 8 and C[t] < up[t] and C[t-1] >= up[t-1] and rs8[t] > 80 and (cr(L, up, t) or cr(C, up, t) or cr(H, up, t) or cr(O, up, t)) for t in range(n)])
s12 = np.array([np.nan if t < 11 else C[t-11:t+1].mean() for t in range(n)]); s26 = np.array([np.nan if t < 25 else C[t-25:t+1].mean() for t in range(n)])
alt_m = np.array([t >= 26 and s12[t] < s26[t] and s12[t-1] >= s26[t-1] for t in range(n)])
tp = (H + L + C) / 3; cci = np.full(n, np.nan)
for t in range(13, n):
    win = tp[t-13:t+1]; mu = win.mean(); cci[t] = (tp[t] - mu) / (0.015 * np.abs(win - mu).mean())
r14 = S.S.rsi(C, 14)
alt_d = np.array([t >= 14 and r14[t] < 70 and r14[t-1] >= 70 and cci[t] < 100 and cci[t-1] >= 100 for t in range(n)])
# 合成数据里 V1 很少出现，另做一段先急涨后回落的序列专门测它
Cp = np.concatenate([np.full(50, 100.0), 100 * np.exp(np.cumsum(np.full(40, 0.02))), 100 * np.exp(0.8) * np.exp(np.cumsum(np.full(30, -0.004)))])
Hp, Lp, Op = Cp * 1.001, Cp * 0.999, np.concatenate([[Cp[0]], Cp[:-1]])
srcp = (Hp + Lp) / 2; upp = S.sma(srcp, 8) * 1.0022; rsp = S.S.rsi(srcp, 8)
alt_vp = np.array([t >= 8 and Cp[t] < upp[t] and Cp[t-1] >= upp[t-1] and rsp[t] > 80 for t in range(len(Cp))])
vp = S.envelope_rsi_sell(Op, Hp, Lp, Cp)
v1, m1, d1 = S.envelope_rsi_sell(O, H, L, C), S.ma_cross_short(C), S.diget_rsi_cci_sell(H, L, C)
say((alt_v == v1).all() and (alt_m == m1).all() and (alt_d == d1).all() and (alt_vp == vp).all() and vp.sum() >= 1 and m1.sum() > 20 and d1.sum() > 5,
    f"4. ENVELOPE RSI / 均线死叉 / RSI & CCI 逐根核对：不一致 {(alt_v != v1).sum()} / {(alt_m != m1).sum()} / {(alt_d != d1).sum()} 根（信号 {v1.sum()} / {m1.sum()} / {d1.sum()} 次）；急涨回落序列里 ENVELOPE RSI 出 {vp.sum()} 次，和按定义判断一致")

# 5. LOKEN：逐根递推（照 Pine 的 var 写法，ema / rma 先用简单平均起头），和向量化的结果比
def loken_loop(C, V):
    r50, r40 = S.S.rsi(C, 50), S.S.rsi(C, 40)
    clip = lambda x: x if np.isnan(x) else min(max(x, 0.0), 20.0)
    bank = np.array([clip(1.5 * (x - 50)) for x in r50]); hot = np.array([clip(0.7 * (x - 30)) for x in r40])
    def rec(x, k, kind):
        out = np.full(len(x), np.nan); p = np.nan
        for t in range(len(x)):
            if np.isnan(p):
                w = x[max(0, t - k + 1): t + 1]
                p = w.mean() if (t >= k - 1 and not np.isnan(w).any()) else np.nan
            else:
                p = (2 / (k + 1)) * x[t] + (1 - 2 / (k + 1)) * p if kind == "ema" else (x[t] + (k - 1) * p) / k
            out[t] = p
        return out
    hotma = rec((rec(hot, 2, "rma") * 34 + rec(hot, 7, "rma") * 33 + rec(hot, 31, "rma") * 33) / 100, 2, "ema")
    b2 = np.array([np.nan if t < 1 else (bank[t] + bank[t-1]) / 2 for t in range(len(C))])
    bankma = (b2 * 70 + rec(bank, 7, "ema") * 20 + rec(bank, 31, "ema") * 10) / 100
    hs, bs = rec(hotma, 2, "rma"), rec(bankma, 4, "rma")
    hb = (hot * 10 + hotma * 35 + hs * 15 + bankma * 35 + bs * 5) / 100
    las = rec(bank * sum(1 / k for k in range(2, 8)), 31, "ema")
    l1 = np.array([t >= 1 and bank[t] < 8.5 and bank[t-1] >= 8.5 and hot[t] < 18 and bankma[t] < bs[t] and hotma[t] < hs[t] and bank[t] < 5 for t in range(len(C))])
    l2 = np.array([t >= 1 and las[t] > hb[t] and las[t-1] <= hb[t-1] and las[t] > 12 and bank[t] > 8.5 for t in range(len(C))])
    return l1, l2
Cl = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.012, 6000)))
a1, a2 = S.loken(Cl, np.ones(len(Cl))); b1, b2 = loken_loop(Cl, np.ones(len(Cl)))
say((a1 == b1).all() and (a2 == b2).all() and a1.sum() > 0 and a2.sum() > 0,
    f"5. LOKEN 逐根递推和向量化比：Bearish 不一致 {(a1 != b1).sum()} 根、Sell 不一致 {(a2 != b2).sum()} 根（信号 {a1.sum()} / {a2.sum()} 次，6000 根）")

# 6. SAR + EMA200 + MACD：用第 3 项核对过的 SAR，EMA、MACD 逐根递推
def ema_loop(x, k):
    out = np.full(len(x), np.nan); p = np.nan
    for t in range(len(x)):
        if np.isnan(p):
            w = x[max(0, t - k + 1): t + 1]; p = w.mean() if (t >= k - 1 and not np.isnan(w).any()) else np.nan
        else: p = (2 / (k + 1)) * x[t] + (1 - 2 / (k + 1)) * p
        out[t] = p
    return out
sr = pine_sar_literal(H, L, C, 0.02, 0.02, 0.2); mac = ema_loop(C, 12) - ema_loop(C, 26); dl = mac - ema_loop(mac, 9); e2 = ema_loop(C, 200)
alt_p = np.array([t >= 1 and sr[t] > H[t] and dl[t] < 0 and dl[t-1] >= 0 and (O[t] + H[t] + L[t] + C[t]) / 4 < e2[t] for t in range(n)])
alt_b = np.array([t >= 1 and C[t] < s_ and C[t-1] >= s1 for t, (s_, s1) in enumerate(zip(pine_sar_literal(H, L, C, 0.01, 0.004, 1.0), np.concatenate([[np.nan], pine_sar_literal(H, L, C, 0.01, 0.004, 1.0)[:-1]])))])
p1, b1_ = S.sar_ema_macd_sell(O, H, L, C), S.bigbeluga_sar_down(H, L, C)
say((alt_p == p1).all() and (alt_b == b1_).all() and p1.sum() > 5 and b1_.sum() > 20,
    f"6. SAR + EMA200 + MACD、BigBeluga SAR 转空逐根核对：不一致 {(alt_p != p1).sum()} / {(alt_b != b1_).sum()} 根（信号 {p1.sum()} / {b1_.sum()} 次）")

# 7. 预热方式换一种（EMA、RMA 从第一个有效值起头，不用简单平均），268 个事件开仓窗口里的信号变不变
def ema_first(x, k, kind):
    x = np.asarray(x, float); out = np.full(len(x), np.nan); p = np.nan
    for t in range(len(x)):
        if np.isnan(x[t]): out[t] = p; continue
        p = x[t] if np.isnan(p) else ((2 / (k + 1)) * x[t] + (1 - 2 / (k + 1)) * p if kind == "ema" else (x[t] + (k - 1) * p) / k)
        out[t] = p
    return out
orig_ema, orig_rma = S.ema, S.rma
changed = total = 0
for e in ev.itertuples():
    h1 = E.hourly(E.load("h1", e.symbol)); m15 = E.load("m15", e.symbol)
    w, U, D, _ = R24.window(h1, m15, e.t0); i0 = w.index.get_loc(e.t0)
    base = S.all_signals(w, i0)
    S.ema, S.rma = (lambda x, k: ema_first(x, k, "ema")), (lambda x, k: ema_first(x, k, "rma"))
    alt = S.all_signals(w, i0)
    S.ema, S.rma = orig_ema, orig_rma
    for k in S.SIGNALS:
        total += 1; changed += int(not (base[k][i0:i0 + 73] == alt[k][i0:i0 + 73]).all())
say(changed == 0, f"7. EMA / RMA 换一种起头方式：268 个事件 × 8 个信号的开仓窗口里，信号有变化的 {changed} 个（共 {total} 个）")
print("自检：" + ("全部通过" if ok_all else "有没通过的"))
