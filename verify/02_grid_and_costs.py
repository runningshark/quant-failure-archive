# -*- coding: utf-8 -*-
"""02 · 参数面 + 成本阶梯 + 样本外基准

回答三个问题：
  1. 1h 的「参数寻优」到底选出了什么？（训练区间 64 组里有几组是正的）
  2. 亏掉的钱里，有多少是手续费，有多少是信号本身？
  3. 1d 那个 +2331% 相对买入持有，样本外还剩多少？

    py verify/02_grid_and_costs.py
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


def grid_all(df, train_end, ppy, spec):
    train = df[df["ts"] <= pd.Timestamp(train_end)]
    rows = []
    for combo in product(*spec.values()):
        p = dict(zip(spec.keys(), combo))
        eq, trades = es.backtest(train, p)
        m = es.compute_metrics(eq, ppy)
        m["params"] = p
        m["n_trades"] = len(trades)
        rows.append(m)
    return pd.DataFrame(rows)


def main():
    df1h = es.load_data("1h", "2024-01-01", "2026-10-31")
    df1d = es.load_data("1d", "2019-01-01", "2026-10-31")

    # ---------- 1. 1h 参数面 ----------
    g1h = grid_all(df1h, "2025-12-31", 24 * 365, es.GRID_1H)
    n_valid = int(((g1h["total_return"] > 0) & (g1h["sharpe"] > 0)).sum())
    print("=== 1h 训练区间参数面（2024-01-01 .. 2025-12-31，10bp/边）===")
    print("  组合数 %d，正收益且正夏普 %d 组" % (len(g1h), n_valid))
    print("  训练区间收益中位数 %+.1f%%，最好 %+.1f%%，最差 %+.1f%%" % (
        g1h["total_return"].median() * 100,
        g1h["total_return"].max() * 100,
        g1h["total_return"].min() * 100))
    print("  → 报告里的「最佳参数」其实是 DEFAULT_PARAMS（寻优没找到任何正解）")
    print()

    # ---------- 2. 1h 成本阶梯 ----------
    print("=== 1h 成本阶梯（%s，全区间）===" % BEST_1H)
    print("  单边成本   总收益     CAGR     Sharpe   MDD      交易数")
    for cost in (0.0, 0.0005, 0.0010, 0.0025, 0.0050):
        eq, tr = es.backtest(df1h, BEST_1H, cost=cost)
        m = es.compute_metrics(eq, 24 * 365)
        print("  %5.1fbp   %+8.1f%%  %+7.1f%%  %6.2f  %6.1f%%  %5d" % (
            cost * 1e4, m["total_return"] * 100, m["cagr"] * 100,
            m["sharpe"], m["max_dd"] * 100, len(tr)))
    eq0, tr0 = es.backtest(df1h, BEST_1H, cost=0.0)
    avg = np.mean([t["ret"] for t in tr0])
    print("  零成本下平均每笔 %+.3f%%，%d 笔 → 信号本身也不是正的" % (avg * 100, len(tr0)))
    print()

    # ---------- 3. 1d 相对基准 ----------
    print("=== 1d 最佳参数 vs 买入持有 ===")
    eq, tr = es.backtest(df1d, BEST_1D)
    m = es.compute_metrics(eq, 365)
    close = df1d.set_index("ts")["close"]
    bh = (close / close.iloc[0]).reindex(eq.index)
    mbh = es.compute_metrics(bh, 365)
    print("  全区间  策略 %+.1f%% (CAGR %+.1f%%, MDD %.1f%%) | 买入持有 %+.1f%% (MDD %.1f%%)" % (
        m["total_return"] * 100, m["cagr"] * 100, m["max_dd"] * 100,
        mbh["total_return"] * 100, mbh["max_dd"] * 100))

    test = eq.index > pd.Timestamp("2024-12-31")
    eq_t = eq[test] / eq[test].iloc[0]
    bh_t = close.reindex(eq_t.index) / close.reindex(eq_t.index).iloc[0]
    mt = es.compute_metrics(eq_t, 365)
    mbt = es.compute_metrics(bh_t, 365)
    print("  样本外  策略 %+.1f%% (MDD %.1f%%, Sharpe %.2f) | 买入持有 %+.1f%% (MDD %.1f%%)" % (
        mt["total_return"] * 100, mt["max_dd"] * 100, mt["sharpe"],
        mbt["total_return"] * 100, mbt["max_dd"] * 100))
    print("  样本外超额 %+.1f 个百分点" % ((mt["total_return"] - mbt["total_return"]) * 100))
    print()

    # ---------- 4. 1d 参数面（过拟合检查）----------
    g1d = grid_all(df1d, "2024-12-31", 365, es.GRID_1D)
    n_valid_1d = int(((g1d["total_return"] > 0) & (g1d["sharpe"] > 0)).sum())
    print("=== 1d 训练区间参数面 ===")
    print("  组合数 %d，正收益且正夏普 %d 组，训练收益中位数 %+.1f%%" % (
        len(g1d), n_valid_1d, g1d["total_return"].median() * 100))


if __name__ == "__main__":
    main()
