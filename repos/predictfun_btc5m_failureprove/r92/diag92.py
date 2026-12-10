# -*- coding: utf-8 -*-
"""第九十二轮事后诊断（看过主结果之后做的，不参与判定）"""
import json, math, random, numpy as np, os, sys
sys.argv = ["x", "none"]
import engine92 as E
BN = E.load_binance(); M = E.load_markets(); slots = E.build_slots(BN, M)
out = {}
# 1. 开盘前：卖一 ≤ 0.48 / 0.49 的期数和能成交的份数；按方向；照"先出现的那一方"买入拿到结算的收益
pre = dict(n=len(slots))
for lim in (0.47, 0.48, 0.49):
    cnt = 0; sh = 0.0; trades = []; side_up = 0
    for s in slots:
        rows = E.load_fills(s.m["mid"])
        got = None
        for ms, ix, q, p, sz in rows:
            if ms >= -5000: break
            if ms < -290000: continue
            # 吃单买 X 的价格 = X 的卖一；吃单卖 X 的对面 = 1 − 价格
            if q == "B": side, a = ix, p
            else: side, a = (2 if ix == 1 else 1), 1 - p
            if a <= lim:
                sh += sz
                if got is None: got = (side, a)
        if got:
            cnt += 1; side, a = got; side_up += (side == 1)
            n = E.buy_shares(a, 0.02); won = s.up_won if side == 1 else 1 - s.up_won
            trades.append(dict(start=s.start, side=side, ask=a, won=won, ret=n * won - 1, t=0, exit="hold"))
    st = E.stats(trades)
    pre[str(lim)] = dict(slots=cnt, shares=round(sh), up_share=side_up / max(cnt, 1), stats=st,
                         ev_if_fair=float(np.mean([0.5 * E.buy_shares(x["ask"], 0.02) - 1 for x in trades])) if trades else None)
out["preopen"] = pre
# 2. 校准：t = 30, 60, 90, 120, 150 时公允模型 P 和盘口（Up 的可成交卖一）各自对结果的校准
cal = {}
for t in (30, 60, 90, 120, 150):
    rows = []
    for s in slots:
        p = s.P(t); a = E.exec_buy(s.bk, 1, t, (0.15, 2.0)); b = E.exec_sell(s.bk, 1, t, (0.15, 2.0))
        if p is None: continue
        rows.append((p, a, b, s.up_won))
    P = np.array([r[0] for r in rows]); Y = np.array([r[3] for r in rows])
    mid = np.array([((r[1] + r[2]) / 2) if (r[1] is not None and r[2] is not None) else np.nan for r in rows])
    ok = ~np.isnan(mid)
    def brier(x, y): return float(np.mean((x - y) ** 2))
    cal[t] = dict(n=len(rows), brier_model=brier(P, Y), brier_book=brier(mid[ok], Y[ok]), brier_model_same=brier(P[ok], Y[ok]), brier_half=brier(np.full(ok.sum(), 0.5), Y[ok]))
    bins = [0, .3, .4, .45, .55, .6, .7, 1.01]
    tab = []
    for lo, hi in zip(bins[:-1], bins[1:]):
        k = (P >= lo) & (P < hi)
        if k.sum() > 20: tab.append((lo, hi, int(k.sum()), round(float(P[k].mean()), 3), round(float(Y[k].mean()), 3)))
    cal[t]["model_bins"] = tab
out["calibration"] = cal
# 3. 刮单花了多少：D2 被刮掉的那些，卖出价相对买入价
T = json.load(open("results/trades92_main.json"))
sc = [x for x in T["D2"] if x["exit"] == "scratch"]
out["scratch"] = dict(n=len(sc), mean_ret=float(np.mean([x["ret"] for x in sc])), mean_bid_minus_ask=float(np.mean([x["bid"] - x["ask"] for x in sc])),
                      mean_exit_t=float(np.mean([x["exit_t"] for x in sc])), hold_n=len(T["D2"]) - len(sc),
                      hold_mean=float(np.mean([x["ret"] for x in T["D2"] if x["exit"] == "hold"])))
# 4. 基准：每期结果的 Up 比例
out["base_up"] = float(np.mean([s.up_won for s in slots]))
json.dump(out, open("results/diag92.json", "w"), indent=1)
print(json.dumps(out, indent=1)[:6000])
