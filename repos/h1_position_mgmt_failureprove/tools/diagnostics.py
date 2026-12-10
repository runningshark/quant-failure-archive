# -*- coding: utf-8 -*-
"""
登记之外的诊断（不参与判定）。用法：  py tools/diagnostics.py      结果写到 results/diagnostics.txt 和 results/diagnostics.json
1. 只翻转每根 K 线的方向、位置不动（保留波动聚集）：E3 的毛 R、E6 不扣成本的改进，在这种对照上是多少。
2. E1、E2：按“这个币这个季度涨跌了多少”分开看每个机器人的盈亏；E1 如果亏到本金就爆仓（每个季度最多亏 100%）会怎样。
3. E1、E2 的“超出打乱”按季度加总再算 t（日度的 t 偏保守，见 selftest.py 的第 4 项）。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np        # noqa: E402
import pandas as pd       # noqa: E402

import pa_engine as G     # noqa: E402
import sim as Z           # noqa: E402
import specs as X         # noqa: E402

OUT = {}
LINES = []


def say(s):
    print(s, flush=True)
    LINES.append(s)


def flipped(S, k):
    """每根 K 线以一半的概率上下翻转（开盘 ÷ 上一根收盘、收盘 ÷ 开盘取倒数，最高和最低对调），位置不动。"""
    rng = np.random.default_rng(Z._key("flip", k, S.sym, int(S.t[0])))
    o, h, l, c = S.o, S.h, S.l, S.c
    gap = np.ones(S.n)
    gap[1:] = o[1:] / c[:-1]
    hr, lr, cr = h / o, l / o, c / o
    f = rng.random(S.n) < 0.5
    g2, h2, l2, c2 = (np.where(f, 1 / gap, gap).tolist(), np.where(f, 1 / lr, hr).tolist(), np.where(f, 1 / hr, lr).tolist(), np.where(f, 1 / cr, cr).tolist())
    O, H, L, C = np.empty(S.n), np.empty(S.n), np.empty(S.n), np.empty(S.n)
    prev = float(o[0])
    for i in range(S.n):
        Oi = prev * g2[i]
        O[i], H[i], L[i] = Oi, Oi * h2[i], Oi * l2[i]
        prev = Oi * c2[i]
        C[i] = prev
    Y = Z.Shuf()
    Y.sym, Y.t, Y.inu, Y.fh, Y.n, Y.id = S.sym, S.t, S.inu, S.fh, S.n, S.id
    Y.o, Y.h, Y.l, Y.c = O, H, L, C
    Y.atr = G.wilder_atr(Y.h, Y.l, Y.c)
    return Y


# 1. 翻转方向的对照
spec3 = X.BY_ID["E3"]
real3 = X.run_entries(spec3)
fl = [X.run_entries(spec3, series=[flipped(S, k) for S in X.SERIES]) for k in range(10)]
cm = np.mean([x.R_gross.values for x in fl], axis=0)
e3 = X.pair_stats(real3.R_gross.values - cm, real3.t_e.values)
OUT["E3_flip"] = dict(real=float(real3.R_gross.mean()), flip=float(cm.mean()), each=[float(x.R_gross.mean()) for x in fl], edge=e3["mean"], t=e3["t"])
say("E3：真实的毛 R %+.3f；只翻转方向（10 次）的毛 R %+.3f；超出 %+.3f，t %.2f" % (OUT["E3_flip"]["real"], OUT["E3_flip"]["flip"], e3["mean"], e3["t"]))
spec6 = X.BY_ID["E6"]
r6, b6 = X.run_entries(spec6), X.run_entries(spec6, base=True)
imp_real = float((r6.R_gross - b6.R_gross).mean())
imp_f = []
for k in range(10):
    ser = [flipped(S, 100 + k) for S in X.SERIES]
    imp_f.append(float((X.run_entries(spec6, series=ser).R_gross.values - X.run_entries(spec6, series=ser, base=True).R_gross.values).mean()))
OUT["E6_flip"] = dict(real=imp_real, flip=float(np.mean(imp_f)), each=imp_f)
say("E6：不扣成本的改进，真实 %+.3f；只翻转方向（10 次）平均 %+.3f（%s）" % (imp_real, np.mean(imp_f), " ".join("%+.3f" % x for x in imp_f)))

# 2. 机器人按季度涨跌分开看
for sid in ("E1", "E2"):
    kind = X.BY_ID[sid]["kind"]
    st = []
    X.run_bot(kind, stats=st)
    q = pd.DataFrame(st)
    ret = {}
    for S in X.SERIES:
        for a, b in Z.bot_blocks(S):
            ret[(S.sym, int(S.t[a]))] = S.c[b - 1] / S.o[a] - 1
    q["qret"] = [ret[(s, a)] for s, a in zip(q.sym, q.a)]
    q["quarter"] = pd.to_datetime(q.a, unit="ms").dt.to_period("Q")
    inside = q.qret.abs() <= 0.10
    d = dict(n=int(len(q)), inside=float(inside.mean()), inside_median=float(q.pnl[inside].median()), inside_mean=float(q.pnl[inside].mean()),
             outside_median=float(q.pnl[~inside].median()), outside_mean=float(q.pnl[~inside].mean()),
             up50_n=int((q.qret > 0.5).sum()), up50_mean=float(q.pnl[q.qret > 0.5].mean()), dn30_n=int((q.qret < -0.3).sum()), dn30_mean=float(q.pnl[q.qret < -0.3].mean()),
             corr=float(np.corrcoef(q.pnl, q.qret)[0, 1]), worst=[(s, str(p), float(x), float(y)) for s, p, x, y in q.sort_values("pnl").head(3)[["sym", "quarter", "pnl", "qret"]].values])
    if sid == "E1":
        cap = q.assign(pc=q.pnl.clip(lower=-1.0)).groupby("quarter").pc.mean()
        raw = q.groupby("quarter").pnl.mean()
        d.update(per_q=float(raw.mean()), per_q_capped=float(cap.mean()), over_capital=int((q.pnl < -1).sum()))
    OUT[sid + "_quarters"] = d
    say("%s：%d 个机器人；季度末还在 ±10%% 以内的 %.0f%%（中位数 %+.1f%%），走出去的中位数 %+.1f%%；涨超过 50%% 的 %d 个平均 %+.0f%%，跌超过 30%% 的 %d 个平均 %+.0f%%；和币的季度涨跌的相关 %.2f" % (
        sid, d["n"], 100 * d["inside"], 100 * d["inside_median"], 100 * d["outside_median"], d["up50_n"], 100 * d["up50_mean"], d["dn30_n"], 100 * d["dn30_mean"], d["corr"]))
    if sid == "E1":
        say("E1：平均每个季度 %+.1f%%；亏到本金就爆仓（每个季度最多亏 100%%）时 %+.1f%%；亏超过本金的网格 %d 个" % (100 * d["per_q"], 100 * d["per_q_capped"], d["over_capital"]))

# 3. 按季度加总的 t
for sid in ("E1", "E2"):
    kind = X.BY_ID[sid]["kind"]
    real = X.run_bot(kind)
    ctrl = pd.concat([X.run_bot(kind, series=X.shuf_series(k)) for k in range(X.K_SHUF)], axis=1).mean(axis=1)
    ed = real - ctrl
    qs = ed.groupby(ed.index.to_period("Q")).sum()
    tq = float(qs.mean() / (qs.std(ddof=1) / np.sqrt(len(qs))))
    OUT[sid + "_edge_quarterly"] = dict(quarters=int(len(qs)), mean=float(qs.mean()), t=tq)
    say("%s：超出打乱，按季度加总：%d 个季度，平均每季度 %+.2f%%，t %.2f" % (sid, len(qs), 100 * qs.mean(), tq))

res = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
open(os.path.join(res, "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(LINES) + "\n")
json.dump(OUT, open(os.path.join(res, "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
