# -*- coding: utf-8 -*-
"""01 · 逐位复现报告里的数字

    py verify/01_reproduce.py

不依赖任何网络：数据在 data/ 里。断言失败会直接报错，说明仓库里的代码和数据
和 FAILURE_REPORT.md 对不上。
"""
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eth_strategy as es  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

BEST_1H = dict(fast=48, slow=240, mom=168, enter=0.6, stop_atr=3.0, trail_atr=5.0)
BEST_1D = dict(fast=12, slow=40, mom=24, enter=0.6, stop_atr=2.0, trail_atr=4.0)

checks = []


def check(name, ok, detail):
    checks.append(ok)
    print("%s %-34s %s" % ("PASS" if ok else "FAIL", name, detail))


def split(eq, train_end, ppy):
    a = eq[eq.index <= pd.Timestamp(train_end)]
    b = eq[eq.index > pd.Timestamp(train_end)]
    a = a / a.iloc[0]
    b = b / b.iloc[0]
    return es.compute_metrics(a, ppy), es.compute_metrics(b, ppy)


def main():
    df1h = es.load_data("1h", "2024-01-01", "2026-10-31")
    eq, trades = es.backtest(df1h, BEST_1H)
    m = es.compute_metrics(eq, 24 * 365)
    ts = es.trade_stats(trades)
    tr, te = split(eq, "2025-12-31", 24 * 365)

    print("=== 1h · %s ===" % BEST_1H)
    print("  全区间 %+.1f%%, CAGR %+.1f%%, Sharpe %.2f, MDD %.1f%%, 交易 %d 笔, 胜率 %.1f%%, PF %.2f" % (
        m["total_return"] * 100, m["cagr"] * 100, m["sharpe"], m["max_dd"] * 100,
        ts["n"], ts["win_rate"] * 100, ts["profit_factor"]))
    print("  训练区间(2024-01 .. 2025-12) %+.1f%%   |   样本外(2026) %+.1f%% (MDD %.1f%%)" % (
        tr["total_return"] * 100, te["total_return"] * 100, te["max_dd"] * 100))

    check("1h 全区间收益", -0.87 < m["total_return"] < -0.84, "%+.1f%%" % (m["total_return"] * 100))
    check("1h 最大回撤", -0.92 < m["max_dd"] < -0.89, "%.1f%%" % (m["max_dd"] * 100))
    check("1h 交易笔数", ts["n"] == 612, "%d" % ts["n"])
    check("1h 训练区间也是负的", tr["total_return"] < -0.70, "%+.1f%%" % (tr["total_return"] * 100))
    check("1h 样本外", -0.50 < te["total_return"] < -0.44, "%+.1f%%" % (te["total_return"] * 100))

    eq0, tr0 = es.backtest(df1h, BEST_1H, cost=0.0)
    m0 = es.compute_metrics(eq0, 24 * 365)
    check("1h 零成本仍亏损", m0["total_return"] < -0.45, "%+.1f%%" % (m0["total_return"] * 100))

    df1d = es.load_data("1d", "2019-01-01", "2026-10-31")
    eq1, trades1 = es.backtest(df1d, BEST_1D)
    m1 = es.compute_metrics(eq1, 365)
    tr1, te1 = split(eq1, "2024-12-31", 365)
    print()
    print("=== 1d · %s ===" % BEST_1D)
    print("  全区间 %+.1f%%, CAGR %+.1f%%, Sharpe %.2f, MDD %.1f%%, 交易 %d 笔" % (
        m1["total_return"] * 100, m1["cagr"] * 100, m1["sharpe"], m1["max_dd"] * 100, len(trades1)))
    print("  训练区间 %+.1f%%   |   样本外 %+.1f%% (MDD %.1f%%)" % (
        tr1["total_return"] * 100, te1["total_return"] * 100, te1["max_dd"] * 100))

    check("1d 全区间收益", 22.0 < m1["total_return"] < 24.5, "%+.1f%%" % (m1["total_return"] * 100))
    check("1d 样本外收益", 2.7 < te1["total_return"] < 3.0, "%+.1f%%" % (te1["total_return"] * 100))

    print()
    print("%d/%d 项通过" % (sum(checks), len(checks)))
    return 0 if all(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
