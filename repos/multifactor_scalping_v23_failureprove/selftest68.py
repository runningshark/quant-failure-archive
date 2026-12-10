# -*- coding: utf-8 -*-
"""第六十八轮的自检。用法：py selftest68.py
1. 直接 import 用户给的原程序（original_main.py），用它自己的 VPINCalculator、OFICalculator、CVDCalculator、RSICalculator、TrendFilter、OrderBook、SetupGenerator，
   把电脑时钟换成成交时间，按同样的顺序喂同样的数据，和 engine68.run 的信号逐个比（时刻、方向、类型、分数）。
2. 出场：抽 300 个信号，用最直白的循环另算一遍净收益。
3. 截短数据：截到一天的一半，之前的信号不变。"""
import os, sys, types, json
import numpy as np, pandas as pd
for m in ("tkinter", "tkinter.ttk", "tkinter.scrolledtext", "tkinter.messagebox"):      # 原程序在顶部 import tkinter，这里不需要界面
    sys.modules[m] = types.ModuleType(m)
sys.modules["tkinter"].ttk = sys.modules["tkinter.ttk"]; sys.modules["tkinter"].scrolledtext = sys.modules["tkinter.scrolledtext"]; sys.modules["tkinter"].messagebox = sys.modules["tkinter.messagebox"]
class _Any:
    def __getattr__(self, k): return object
for _m in ("tkinter", "tkinter.ttk", "tkinter.scrolledtext", "tkinter.messagebox"):
    sys.modules[_m].__getattr__ = lambda k: object          # 界面用到的名字都给一个占位
try:
    import original_main as O            # 用户给的原程序；仓库里没有，自己放一份在同一个文件夹才会做第 1 项
except ImportError:
    O = None
import day68 as D, engine68 as G
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("通过 " if cond else "不通过 ") + name, flush=True)
class Clock:
    now = 0.0
    def time(self): return Clock.now
O.time = types.SimpleNamespace(time=lambda: Clock.now)          # 原程序里所有 time.time() 都换成回放时钟

def original(sym, d, n):
    (t, p, q, s), (ot, bid, ask, bv, av) = D.load(sym, d)
    vp, of, cv, rs, tf, bk, gen = O.VPINCalculator(), O.OFICalculator(), O.CVDCalculator(), O.RSICalculator(), O.TrendFilter(), O.OrderBook(), O.SetupGenerator()
    fund = O.FundingFetcher(sym); fund._last = 1e18                # 不联网
    ready = False; last_status = 0.0; j = 0; out = []
    for i in range(n):
        Clock.now = t[i] / 1000.0
        while j < len(ot) and ot[j] <= t[i]:
            bk.update([[bid[j], bv[j]]], [[ask[j], av[j]]]); j += 1
        side = "Buy" if s[i] > 0 else "Sell"; pi, qi = float(p[i]), float(q[i])
        vp.add_trade(qi, side); of.add_trade(int(t[i]), qi, side, pi * qi); cv.add_trade(qi, side, pi); rs.update(pi, int(t[i])); tf.update(pi)
        if not ready:
            if vp.is_ready() and rs.is_ready(): ready = True
        else:
            st = gen.check(pi, vp, of, cv, rs, tf, bk, fund)
            if st:
                out.append((i, 1 if st.direction == O.Direction.LONG else -1, {"CVD Divergence": 1, "Recovery": 2, "Momentum": 3, "Reversal": 4}[st.setup_type.value], st.score))
        if ready and Clock.now - last_status >= O.STATUS_INTERVAL:
            cv.detect_divergence(); tf.get_trend(); last_status = Clock.now
    return out

if O is not None:
    for sym, d, n in (("BTCUSDT", "2026-01-10", 250000), ("ETHUSDT", "2026-05-10", 250000)):
        ref = original(sym, d, n)
        (t, p, q, s), (ot, bid, ask, bv, av) = D.load(sym, d)
        i, dd, k, sc = G.run(t[:n], p[:n], q[:n], s[:n], ot, bid, ask, bv, av)
        mine = list(zip(i.tolist(), dd.tolist(), k.tolist(), sc.tolist()))
        check("%s %s 前 %d 笔：原程序出了 %d 个信号，回放引擎 %d 个，逐个（时刻、方向、类型、分数）一致" % (sym, d, n, len(ref), len(mine)), ref == mine)


else:
    print("跳过第 1 项：没有 original_main.py")
# 2. 出场另算
import r68 as R
df = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "trades68.csv")); bad = 0
for r in df.sample(300, random_state=68).itertuples():
    T, P, n0 = D.two_days(r.sym, r.day); e = r.i + 1; E = P[e]; d = r.d; got1 = False; g = 0.0; c = 0.00055
    for kk in range(e + 1, len(T)):
        x = P[kk]
        if T[kk] - T[e] > 86400000: rem = 0.5 if got1 else 1.0; g += rem * d * (x / E - 1); c += rem * 0.00055; break
        if (x <= E * 0.99) if d > 0 else (x >= E * 1.01): rem = 0.5 if got1 else 1.0; g += rem * d * (x / E - 1); c += rem * 0.00055; break
        if not got1 and ((x >= E * 1.015) if d > 0 else (x <= E * 0.985)): got1 = True; g += 0.5 * 0.015; c += 0.5 * 0.0002
        if got1 and ((x >= E * 1.03) if d > 0 else (x <= E * 0.97)): g += 0.5 * 0.03; c += 0.5 * 0.0002; break
    bad += abs((g - c) - r.net) > 1e-12
check("出场：抽 300 个信号用循环另算净收益，不一致 %d 个" % bad, bad == 0)
# 3. 截短
for sym, d in (("BTCUSDT", "2025-11-10"), ("ETHUSDT", "2026-08-10")):
    (t, p, q, s), (ot, bid, ask, bv, av) = D.load(sym, d); h = len(t) // 2
    a = G.run(t, p, q, s, ot, bid, ask, bv, av); b = G.run(t[:h], p[:h], q[:h], s[:h], ot[ot <= t[h - 1]], bid[ot <= t[h - 1]], ask[ot <= t[h - 1]], bv[ot <= t[h - 1]], av[ot <= t[h - 1]])
    m = a[0] < h
    check("%s %s 截到一半：之前的 %d 个信号不变" % (sym, d, int(m.sum())), all(np.array_equal(x[m], y) for x, y in zip(a, b)))
print("全部通过" if ok_all else "有不通过的")
