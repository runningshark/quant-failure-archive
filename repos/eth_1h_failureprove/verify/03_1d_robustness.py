# -*- coding: utf-8 -*-
"""03 · 1d 分支的稳健性：+2331% 到底是 edge 还是一次方向押注

  py verify/03_1d_robustness.py

做三件事：
  1. 216 组参数全部跑训练区间和样本外，看训练排名和样本外表现有没有关系；
  2. 把最佳参数的收益按多/空拆开，看钱是哪条腿赚的；
  3. 1h 同样拆一次，确认多头和空头都在亏。
"""
import os
import sys
from itertools import product

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eth_strategy as es  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

BEST_1H = dict(fast=48, slow=240, mom=168, enter=0.6, stop_atr=3.0, trail_atr=5.0)
BEST_1D = dict(fast=12, slow=40, mom=24, enter=0.6, stop_atr=2.0, trail_atr=4.0)


def split_metrics(eq, train_end, ppy):
    tr = eq[eq.index <= pd.Timestamp(train_end)]
    te = eq[eq.index > pd.Timestamp(train_end)]
    if len(tr) > 2:
        tr = tr / tr.iloc[0]
    if len(te) > 2:
        te = te / te.iloc[0]
    return es.compute_metrics(tr, ppy), es.compute_metrics(te, ppy)


def main():
    df1d = es.load_data("1d", "2019-01-01", "2026-10-31")
    rows = []
    for combo in product(*es.GRID_1D.values()):
        p = dict(zip(es.GRID_1D.keys(), combo))
        eq, _ = es.backtest(df1d, p)
        a, b = split_metrics(eq, "2024-12-31", 365)
        rows.append(dict(params=p, train=a["total_return"], oos=b["total_return"],
                         train_sharpe=a["sharpe"], oos_sharpe=b["sharpe"],
                         oos_dd=b["max_dd"]))
    g = pd.DataFrame(rows)
    print("=== 1d 216 组参数：训练 vs 样本外 ===")
    print("  样本外为正: %d/%d = %.0f%%" % ((g["oos"] > 0).sum(), len(g),
                                           (g["oos"] > 0).mean() * 100))
    print("  样本外收益中位数 %+.1f%%，最差 %+.1f%%，最好 %+.1f%%" % (
        g["oos"].median() * 100, g["oos"].min() * 100, g["oos"].max() * 100))
    print("  训练/样本外 收益秩相关: %.2f" % g["train"].corr(g["oos"], method="spearman"))
    print("  训练正收益的 %d 组里，样本外仍为正 %d 组" % (
        (g["train"] > 0).sum(), ((g["train"] > 0) & (g["oos"] > 0)).sum()))

    # 按训练排名取前 10，看样本外
    top = g.sort_values("train_sharpe", ascending=False).head(10)
    print("  训练夏普前 10 组的样本外收益: %s" % ", ".join("%+.0f%%" % (x * 100) for x in top["oos"]))
    print()

    for tag, df, p, ppy in [("1d", df1d, BEST_1D, 365)]:
        eq, trades = es.backtest(df, p)
        m = es.compute_metrics(eq, ppy)
        longs = [t for t in trades if t["dir"] == "long"]
        shorts = [t for t in trades if t["dir"] == "short"]
        print("=== %s 最佳参数：多空拆解 ===" % tag)
        print("  总收益 %+.1f%%，交易 %d 笔（多 %d / 空 %d）" % (
            m["total_return"] * 100, len(trades), len(longs), len(shorts)))
        for name, ts in (("多", longs), ("空", shorts)):
            if ts:
                r = np.array([t["ret"] for t in ts])
                print("  %s头: 笔数 %3d, 平均 %+.2f%%, 胜率 %.0f%%, 合计复利 %+.1f%%" % (
                    name, len(ts), r.mean() * 100, (r > 0).mean() * 100,
                    (np.prod(1 + r) - 1) * 100))
        print("  平均持仓 %.1f 根 K 线" % np.mean([t["bars"] for t in trades]))
        print()

    df1h = es.load_data("1h", "2024-01-01", "2026-10-31")
    eq, trades = es.backtest(df1h, BEST_1H)
    print("=== 1h 默认参数：多空拆解 ===")
    for name, d in (("多", "long"), ("空", "short")):
        ts = [t for t in trades if t["dir"] == d]
        r = np.array([t["ret"] for t in ts])
        print("  %s头: 笔数 %3d, 平均 %+.3f%%, 胜率 %.0f%%, 合计复利 %+.1f%%" % (
            name, len(ts), r.mean() * 100, (r > 0).mean() * 100,
            (np.prod(1 + r) - 1) * 100))
    print("  平均持仓 %.1f 根 K 线" % np.mean([t["bars"] for t in trades]))


if __name__ == "__main__":
    main()
