# -*- coding: utf-8 -*-
"""04 · 2026-11 的补充证据：把 1d 分支从「值得再验」推到「确认失败」

  py verify/04_aftermath_202611.py

01–03 用的是 2026-10-31 冻结的代码与数字。之后作者又做了三组实验，本脚本
用同一份冻结数据和同一套函数把它们重跑一遍：

  1. 固定止盈目标（target_atr）：目标越紧胜率越高，收益崩得越快；
     0.15 ATR 能把胜率抬到 95% 以上，总收益却是负的。
  2. 1.1 ATR 接进完整主策略（追踪止盈 + 反手 + 成本）：样本内看起来还行，
     风险调整后比原版差，样本外没有优势。
  3. 计资金费：1d 的样本外利润有多少是「没付资金费」的错觉。

三个数字都可以从 data/ETHUSDT_1d.csv 独立重算，不联网。
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import eth_strategy as es  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

P = dict(fast=12, slow=40, mom=24, enter=0.6, stop_atr=2.0, trail_atr=4.0)
TRAIN_END = "2024-12-31"
OOS_START = "2025-01-01"
PPY = 365
FUNDING_PER_DAY = 0.0003          # 3 bp/天 ≈ 1 bp/8h，永续资金费的中性估计


# ---------------------------------------------------------------------------
# 工具
# ---------------------------------------------------------------------------
def split(eq, train_end=TRAIN_END):
    tr = eq[eq.index <= pd.Timestamp(train_end)]
    te = eq[eq.index > pd.Timestamp(train_end)]
    if len(tr) > 2:
        tr = tr / tr.iloc[0]
    if len(te) > 2:
        te = te / te.iloc[0]
    return tr, te


def run_target(df, p, stop_atr, target_atr):
    """固定止损 + 固定止盈，只开仓不平反，用来隔离「止盈目标」这一个变量。

    与主策略共用入场信号（score 滞回阈值），但不含追踪止盈和反手。
    """
    close = df["close"].to_numpy(float)
    high = df["high"].to_numpy(float)
    low = df["low"].to_numpy(float)
    open_ = df["open"].to_numpy(float)
    score_s, atr_s = es.compute_features(df, p["fast"], p["slow"], p["mom"])
    score = score_s.to_numpy(float)
    atr = atr_s.to_numpy(float)
    enter = p["enter"]

    start = 0
    for i in range(len(score)):
        if not (np.isnan(score[i]) or np.isnan(atr[i])):
            start = i
            break

    equity = 1.0
    eq = []
    state = 0
    entry_price = entry_atr = 0.0
    rets = []
    for i in range(start, len(close)):
        if state != 0:
            stop = entry_price - stop_atr * entry_atr if state == 1 \
                else entry_price + stop_atr * entry_atr
            target = entry_price + target_atr * entry_atr if state == 1 \
                else entry_price - target_atr * entry_atr
            exit_p = None
            if state == 1:
                if low[i] <= stop:
                    exit_p = open_[i] if open_[i] < stop else stop
                elif high[i] >= target:
                    exit_p = open_[i] if open_[i] > target else target
            else:
                if high[i] >= stop:
                    exit_p = open_[i] if open_[i] > stop else stop
                elif low[i] <= target:
                    exit_p = open_[i] if open_[i] < target else target
            if exit_p is not None:
                ret = (exit_p / entry_price - 1.0) if state == 1 \
                    else (entry_price / exit_p - 1.0)
                equity *= (1.0 + ret) * (1.0 - es.COST_PER_SIDE)
                rets.append(ret)
                state = 0
        if state == 0:
            s = score[i]
            if s > enter:
                equity *= (1.0 - es.COST_PER_SIDE)
                entry_price, entry_atr, state = close[i], atr[i], 1
            elif s < -enter:
                equity *= (1.0 - es.COST_PER_SIDE)
                entry_price, entry_atr, state = close[i], atr[i], -1
        eq.append(equity)

    eq = pd.Series(eq)
    rets = np.array(rets)
    if len(rets) == 0:
        return dict(target=target_atr, win_rate=0.0, n=0, ret=0.0, pf=0.0, mdd=0.0)
    wins, losses = rets[rets > 0], rets[rets <= 0]
    return dict(
        target=target_atr,
        win_rate=len(wins) / len(rets),
        n=len(rets),
        ret=eq.iloc[-1] / eq.iloc[0] - 1.0,
        pf=wins.sum() / abs(losses.sum()) if abs(losses.sum()) > 0 else float("inf"),
        mdd=(eq / eq.cummax() - 1.0).min(),
    )


def funding_days(trades, start, end):
    """统计区间内在场的天数（含最后未平仓那段由 backtest 补的 close 腿）。"""
    days = 0
    for t in trades:
        ts = pd.Timestamp(t["entry_t"])
        te = pd.Timestamp(t["exit_t"])
        if te < pd.Timestamp(start) or ts > pd.Timestamp(end):
            continue
        days += max((min(te, pd.Timestamp(end)) - max(ts, pd.Timestamp(start))).days, 0)
    return days


def main():
    df = es.load_data("1d", "2019-01-01", "2026-10-31")
    lines = []

    def out(s=""):
        print(s)
        lines.append(s)

    out("=" * 78)
    out("04 · 2026-11 补充证据（数据：data/ETHUSDT_1d.csv，冻结至 2026-10-31）")
    out("=" * 78)

    # ---- A. 1.1 ATR 接进完整主策略 -------------------------------------
    out("\n[A] 固定止盈目标接进完整主策略（追踪止盈 + 反手 + 10bp/边）")
    out(f"{'目标':>10} | {'样本内 2019-2024':^34} | {'样本外 2025-2026':^34}")
    out(f"{'':>10} | {'收益':>8} {'夏普':>5} {'卡玛':>5} {'回撤':>7} | "
        f"{'收益':>8} {'夏普':>5} {'卡玛':>5} {'回撤':>7}")
    out("-" * 78)

    rows = {}
    for t in (None, 1.0, 1.1, 1.2):
        eq, tr = es.backtest(df, P, target_atr=t)
        tr_eq, te_eq = split(eq)
        a = es.compute_metrics(tr_eq, PPY)
        b = es.compute_metrics(te_eq, PPY)
        m = es.compute_metrics(eq, PPY)
        rows[t] = dict(full=m, train=a, oos=b)
        label = "无(纯追踪)" if t is None else f"{t:.1f} ATR"
        out(f"{label:>10} | {a['total_return']*100:>+7.1f}% {a['sharpe']:>5.2f} "
            f"{a['calmar']:>5.2f} {a['max_dd']*100:>6.1f}% | "
            f"{b['total_return']*100:>+7.1f}% {b['sharpe']:>5.2f} {b['calmar']:>5.2f} "
            f"{b['max_dd']*100:>6.1f}%")

    base, t11 = rows[None]["full"], rows[1.1]["full"]
    b_in, t_in = rows[None]["train"], rows[1.1]["train"]
    b_out, t_out = rows[None]["oos"], rows[1.1]["oos"]
    out(f"\n  样本内(2019-2024)：原版 {b_in['total_return']*100:+.1f}% → 1.1ATR "
        f"{t_in['total_return']*100:+.1f}%（+355.6% 说的是这一段，不是全区间）")
    out(f"  全区间：原版 {base['total_return']*100:+.1f}%（卡玛 {base['calmar']:.2f}，"
        f"回撤 {base['max_dd']*100:.1f}%）→ 1.1ATR {t11['total_return']*100:+.1f}%"
        f"（卡玛 {t11['calmar']:.2f}，回撤 {t11['max_dd']*100:.1f}%）")
    out(f"  全区间收益只有原版的 {t11['total_return']/base['total_return']*100:.0f}%，"
        f"卡玛更低、回撤更大。")
    out(f"  样本外：原版 {b_out['total_return']*100:+.1f}% / 卡玛 {b_out['calmar']:.2f} / "
        f"回撤 {b_out['max_dd']*100:.1f}% → 1.1ATR {t_out['total_return']*100:+.1f}% / "
        f"卡玛 {t_out['calmar']:.2f} / 回撤 {t_out['max_dd']*100:.1f}%")
    out("  换句话说：1.1ATR 在样本外把收益换成了更大的回撤，风险调整后是退步。")

    # ---- B. 胜率阶梯 ----------------------------------------------------
    out("\n[B] 只改止盈目标：胜率可以抬到 95%，收益同时崩掉（固定 3 ATR 止损）")
    out(f"{'止盈(ATR)':>9} {'胜率':>7} {'笔数':>5} {'总收益':>10} {'盈亏比':>7} {'最大回撤':>8}")
    out("-" * 78)
    ladder = {}
    for t in (1.2, 1.0, 0.8, 0.5, 0.3, 0.25, 0.2, 0.15):
        r = run_target(df, P, stop_atr=3.0, target_atr=t)
        ladder[t] = r
        out(f"{t:>9.2f} {r['win_rate']*100:>6.1f}% {r['n']:>5} "
            f"{r['ret']*100:>+9.1f}% {r['pf']:>7.2f} {r['mdd']*100:>7.1f}%")

    best_wr = max(ladder.values(), key=lambda r: r["win_rate"])
    out(f"\n  胜率最高的一档：{best_wr['target']:.2f} ATR → 胜率 {best_wr['win_rate']*100:.1f}%，"
        f"总收益 {best_wr['ret']*100:+.1f}%，盈亏比 {best_wr['pf']:.2f}")
    out("  胜率是赔率换来的：止盈越紧，赢的时候赚得越少、输的时候一分不少。")
    out("  而且收益这一列本身就是非单调的（1.0 ATR +6134% 而 0.8 ATR +1106%），"
        "这正是「参数面满是噪声、右尾由几笔交易决定」的样子。")

    # ---- C. 资金费 ------------------------------------------------------
    out("\n[C] 计资金费：1d 样本外的 +283% 里有多少是「没付资金费」的错觉")
    eq, trades = es.backtest(df, P)
    oos_eq = eq[eq.index >= pd.Timestamp(OOS_START)]
    gross = float(oos_eq.iloc[-1] / oos_eq.iloc[0] - 1.0)
    days = funding_days(trades, OOS_START, "2026-10-31")
    drag = days * FUNDING_PER_DAY
    net = (1.0 + gross) * (1.0 - drag) - 1.0
    out(f"  样本外区间：{OOS_START} → 2026-10-31")
    out(f"  在场天数（多空合计）：{days} 天，占区间 {days/668*100:.0f}%")
    out(f"  资金费假设：{FUNDING_PER_DAY*1e4:.1f} bp/天（≈1 bp/8h，多空同价计成本）")
    out(f"  毛收益 {gross*100:+.1f}%  →  扣资金费 {drag*100:.2f}%  →  净收益 {net*100:+.1f}%")
    out("  结论不变（仍然为正），但「+283%」这个数字本身高估了约 14 个百分点，"
        "而它已经是全篇唯一看起来像 edge 的数字。")

    # ---- D. 结论 --------------------------------------------------------
    out("\n[D] 判定")
    out("  1. 没有任何一档止盈目标能把 1d 分支从「顺风趋势」变成「稳定优势」；")
    out("  2. 提高胜率的代价是收益转负，高胜率不是 edge 的证据；")
    out("  3. 扣资金费后样本外仍为正，但只有一段样本外、单品种、单方向顺风；")
    out("  4. 该策略 2026-11 已从作者主系统下线，纸面/实盘账户从未成交过一笔。")
    out("  维持原判定：1h 确认失败，1d 不足以证明 edge。")

    os.makedirs("results", exist_ok=True)
    with open(os.path.join("results", "aftermath_202611.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n已写入 results/aftermath_202611.txt")

    # ---- 断言 ----------------------------------------------------------
    assert abs(best_wr["win_rate"] - 0.957) < 0.02, best_wr
    assert best_wr["ret"] < -0.5, best_wr
    assert abs(t_in["total_return"] - 3.556) < 0.03, t_in
    assert t11["calmar"] < base["calmar"], (t11["calmar"], base["calmar"])
    assert abs(drag - 0.1419) < 0.002, drag
    assert net > 0
    print("04 · 全部断言通过")


if __name__ == "__main__":
    main()
