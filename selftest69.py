# -*- coding: utf-8 -*-
"""第六十九轮的自检。用法：py selftest69.py"""
import os
import numpy as np, pandas as pd
import sig69 as S
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("通过 " if cond else "不通过 ") + name, flush=True)
for sym, d in (("BTCUSDT", "2026-02-10"), ("ETHUSDT", "2026-09-10")):
    a = np.load(os.path.join(S.NPZ, "tr_%s_%s.npz" % (sym, d))); b = np.load(os.path.join(S.NPZ, "ob_%s_%s.npz" % (sym, d)))
    tr = pd.DataFrame(dict(p=a["p"], buy=a["q"] * (a["s"] > 0), sell=a["q"] * (a["s"] < 0)), index=pd.to_datetime(a["t"], unit="ms"))
    g = tr.resample("1min").agg(dict(p="last", buy="sum", sell="sum")).reindex(pd.date_range(d, periods=1440, freq="1min")); g["p"] = g.p.ffill(); g[["buy", "sell"]] = g[["buy", "sell"]].fillna(0)
    ob = pd.Series((b["bv"] - b["av"]) / (b["bv"] + b["av"]), index=pd.to_datetime(b["t"], unit="ms")).resample("1min").mean().reindex(g.index)
    r = (g.buy.rolling(15).sum() - g.sell.rolling(15).sum()) / (g.buy.rolling(15).sum() + g.sell.rolling(15).sum())
    exp = np.where((r >= 0.10) & (ob >= 0.20), 1, np.where((r <= -0.10) & (ob <= -0.20), -1, 0)); exp[:59] = 0
    M = S.minutes(sym, d); got = S.sig_agree(M)
    check("%s %s O1：用 pandas 按分钟另算，1440 分钟的信号一致（%d 个）" % (sym, d, int((got != 0).sum())), np.array_equal(exp, got))
    cvd = (g.buy - g.sell).cumsum().values; c = g.p.values; e2 = np.zeros(1440, int)
    for k in range(60, 1440):
        w = list(range(k - 60, k - 4)); j = max(w, key=lambda i: (c[i], -i)); i_ = min(w, key=lambda i: (c[i], i)); dd = 0
        if c[k] > c[j] and cvd[k] < cvd[j]: dd = -1
        elif c[k] < c[i_] and cvd[k] > cvd[i_]: dd = 1
        if dd and not (dd * ob.values[k] >= 0.20): dd = 0
        e2[k] = dd
    check("%s %s O2：用循环另算，信号一致（%d 个）" % (sym, d, int((e2 != 0).sum())), np.array_equal(e2, S.sig_div(M)))
    # 截短：只留前 600 分钟的数据，前 600 分钟的信号不变
    cut = {k: (v[:600] if isinstance(v, np.ndarray) else v) for k, v in M.items()}
    def pad(f):
        buy = np.zeros(1440); sell = np.zeros(1440); buy[:600] = M["buy"][:600]; sell[:600] = M["sell"][:600]; obi = np.full(1440, np.nan); obi[:600] = M["obi"][:600]; c2 = np.full(1440, np.nan); c2[:600] = M["c"][:600]
        return f(dict(t0=M["t0"], buy=buy, sell=sell, c=c2, cvd=np.cumsum(buy - sell), obi=obi))[:600]
    check("%s %s 截掉第 600 分钟以后的数据，之前的信号不变" % (sym, d), np.array_equal(pad(S.sig_agree), got[:600]) and np.array_equal(pad(S.sig_div), S.sig_div(M)[:600]))
    # 交易另算
    T, P = S.two_days(sym, d); df = S.trades(sym, d, got); bad = 0; t0 = pd.Timestamp(d).value // 10 ** 6
    for r_ in df.sample(min(60, len(df)), random_state=1).itertuples():
        te = t0 + (r_.k + 1) * 60000; e = next(i for i in range(np.searchsorted(T, te - 1), len(T)) if T[i] >= te); x = next(i for i in range(e, len(T)) if T[i] >= te + 900000)
        bad += abs(r_.d * (P[x] / P[e] - 1) - 0.0011 - r_.net) > 1e-12
    check("%s %s 抽最多 60 笔交易另算净收益，不一致 %d 笔" % (sym, d, bad), bad == 0)
print("全部通过" if ok_all else "有不通过的")
